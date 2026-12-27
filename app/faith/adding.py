"""Adding to the agency without code (HH-728): one patient, visit, order or person typed in, fifty from a file, a new visit type or payer rule, and one batch taken back out.

What a line may hold is SHEETS below, so the form, the template and the check all come from one place. Every line is checked before anything is saved,
and one bad line means nothing is. What goes in goes in as one batch with a name on it. Taking it out sets it aside and deletes nothing."""
import csv, hashlib, io, json, os, re
from collections import Counter, defaultdict
from datetime import date
from types import SimpleNamespace as Box
from psycopg.types.json import Jsonb
from . import access, settings, store, words
from .intake import age, branch_of, waiting
from .rules import library
from .schema import ROOT

MOST = 500          # lines in one file
FIRST = "FAITH-LOADER"          # who brought in the first patients
ROLE = {"RN": "SN", "LPN": "SN", "PT": "PT", "PTA": "PT", "OT": "OT", "COTA": "OT", "ST": "ST", "MSW": "MSW", "AIDE": "AIDE"}
JOBS = [r for r in access.RULES if r not in ("Founder", "Part of FAITH")]
SECTIONS = ["vital_signs", "assessment", "interventions", "narrative", "signatures"]
WHEN = [("none", "None needed"), ("before-first-visit", "Before the first visit"), ("before-second-visit", "Before the second visit"), ("within-days-after-start", "Within some days after the start"), ("none-for-first-days", "None needed for the first days")]

class Bad(ValueError):
    """What's wrong with one thing somebody typed, in words."""

# ---- What each thing somebody types may be

def text(v, x): return v
def long(v, x): return v
def day(v, x):
    """2026-06-16, or 6/16/2026 the way a spreadsheet writes it. A year of two digits could be either century, so it's turned back."""
    m = re.fullmatch(r"(\d{4})-(\d\d?)-(\d\d?)", v); u = re.fullmatch(r"(\d\d?)/(\d\d?)/(\d{4})", v)
    try: return date(*map(int, m.groups())).isoformat() if m else date(int(u[3]), int(u[1]), int(u[2])).isoformat()
    except (ValueError, TypeError): raise Bad(f"“{v}” isn't a day FAITH can read. Write it like 2026-06-16")
def past(v, x):
    d = day(v, x)
    if d > x.today: raise Bad(f"{words.nice_day(d)} hasn't come yet")
    return d
def birth(v, x):
    d = past(v, x)
    if d < "1900-01-02": raise Bad(f"{words.nice_day(d)} can't be a birth date")
    return d
def moment(v, x):
    d, _, t = v.replace("T", " ").partition(" "); m = re.fullmatch(r"(\d\d?):(\d\d)(?::\d\d)?\s*([AaPp][Mm])?", t.strip()); h = m and int(m[1]) % 12 + 12 * (m[3].lower() == "pm") if m and m[3] else m and int(m[1])
    if not m or h > 23 or int(m[2]) > 59: raise Bad(f"“{v}” needs a day and a time. Write it like 2026-06-16 09:30")
    at = f"{day(d, x)}T{h:02d}:{m[2]}"
    if at > x.at: raise Bad(f"{at.replace('T', ' ')} hasn't come yet")
    return at
def clock(v, x):
    m = re.fullmatch(r"(\d\d?):(\d\d)(?::\d\d)?\s*([AaPp][Mm])?", v); h = m and (int(m[1]) % 12 + 12 * (m[3].lower() == "pm") if m[3] else int(m[1]))
    if not m or h > 23 or int(m[2]) > 59: raise Bad(f"“{v}” isn't a time. Write it like 09:30")
    return f"{h:02d}:{m[2]}"
def number(v, x):
    if not re.fullmatch(r"\d{1,5}", v): raise Bad(f"“{v}” isn't a whole number")
    return v
def phone(v, x):
    if not re.fullmatch(r"(\d{3}[-. ])?\(?\d{3}\)?[-. ]?\d{4}", v): raise Bad(f"“{v}” isn't a phone number. Write it like 555-0134")
    return v
def one_of(*l):
    def pick(v, x):
        got = next((y for y in l if y.lower() == v.lower()), None)
        if got is None: raise Bad(f"“{v}” isn't one of these: {', '.join(l)}")
        return got
    pick.options = l; return pick
def of(source, what):
    """A number or a name that's already here. Two with the same name is a question for a person and never a guess."""
    def find(v, x):
        l = x.known(source); hit = [k for k in l if k.lower() == v.lower()] or [k for k, n in l.items() if words_(n) == words_(v)]
        if len(hit) != 1: raise Bad(f"There's no {what} here called “{v}”" if not hit else f"{len(hit)} here are called “{v}”. Use the number")
        return hit[0]
    find.source = source; return find
def disciplines(v, x):
    got = [p.strip().upper() for p in re.split(r"[;,/]|\s+", v) if p.strip()]; bad = [p for p in got if p not in words.DISCIPLINE]
    if bad: raise Bad(f"“{bad[0]}” isn't one of these: {', '.join(words.DISCIPLINE)}")
    return list(dict.fromkeys(got))
def often(v, x):
    out = []
    for p in filter(None, map(str.strip, v.split(";"))):
        m = re.fullmatch(r"(\w+)\s+(\d\d?)\s*(?:x|times?)?\s*a week for (\d\d?) weeks?", p, re.I)
        if not m or m[1].upper() not in words.DISCIPLINE: raise Bad(f"“{p}” isn't how often. Write it like SN 2 a week for 4 weeks; PT 1 a week for 3 weeks")
        out.append(dict(discipline=m[1].upper(), visits_a_week=int(m[2]), weeks=int(m[3])))
    return out
def kind_of_visit(v, x):
    hit = [i.item_id for i in x.lib.items if i.kind == "visit type" and v.lower() in (i.item_id.lower(), i.name.lower())]
    if not hit: raise Bad(f"There's no visit type called “{v}”")
    return hit[0]
def who_goes(v, x):
    if v.upper() in ROLE: raise Bad("Name the person who goes. If nobody is picked yet, add the order instead. The schedule lists the visits it calls for this week under Visits that need somebody")
    k = STAFF(v, x)
    if x.role[k] not in ROLE: raise Bad(f"{v} works in the office and doesn't make visits")
    return dict(role=x.role[k], staff=k)
def made_up(v, x):
    if v.lower() not in ("yes", "y", "true"): raise Bad("It's still the example. Delete that line" if v.lower().startswith("example") else "FAITH only takes made-up people. Say yes in made_up, or leave the line out")
    return True

words_ = lambda v: " ".join(re.sub(r"\(made up\)", "", v.lower()).split())
OFFICE, DOCTOR, PAYER, STAFF, PATIENT, BRANCH = of("referral-offices", "office"), of("practitioners", "doctor"), of("payers", "plan"), of("staff", "staff member"), of("patients", "patient"), of("branches", "branch")

# ---- One sheet for each thing. (column, what it's called, how it's read, whether it's needed, an example)
REFERRAL = [("office", "The office that sent it", OFFICE, True, "REF-01"), ("reason", "Why home health", text, True, "heart failure"), ("disciplines", "Services asked for", disciplines, True, "SN PT"), ("received_at", "When it came in", moment, False, ""), ("ordered_start", "Ordered start, when the order gives one", day, False, ""), ("home_on", "Home on", day, False, ""),
            ("ordering_doctor", "Who ordered it", DOCTOR, False, "DOC-001"), ("following_doctor", "Who'll follow them at home", DOCTOR, False, "")]
MADE = ("made_up", "This is made up", made_up, True, "example, delete this line")
SHEETS = {
    "patients": Box(name="Patients", one="patient", under="A person and the referral that came with them", writes=["patients", "referrals"], fields=[("first", "First name", text, True, "Lena"), ("last", "Last name", text, True, "Harrowby"), ("birth_date", "Birth date", birth, True, "1948-03-09"), ("sex", "Sex", one_of("F", "M"), True, "F"), ("address", "Address", text, True, "12 Ferry Bend, Pinfield, Marlow (made up)"),
        ("phone", "Phone", phone, True, "555-0134"), ("language", "Language", text, False, "English"), ("payer", "The plan that pays", PAYER, True, "PAY-1"), ("member_number", "Member number", text, False, "MADEUP00001"), ("branch", "Branch, when the town doesn't say", BRANCH, False, ""), ("lives", "Lives", text, False, "alone"), ("helper", "Who helps", text, False, "Daughter"), ("allergies", "Allergies", text, False, "None known"), *REFERRAL, MADE]),
    "referrals": Box(name="Referrals", one="referral", under="For somebody who's already here", writes=["referrals"], fields=[("patient", "Patient number", PATIENT, True, "MU-0001"), *REFERRAL, MADE]),
    "visits": Box(name="Visits", one="visit", under="Planned, made or missed", writes=["visits"], fields=[("patient", "Patient number", PATIENT, True, "MU-0001"), ("visit_type", "Kind of visit", kind_of_visit, True, "NURSE"), ("who", "Who goes", who_goes, True, "EMP-001"), ("date", "Day", day, True, "2026-06-18"), ("status", "Where it stands", one_of("scheduled", "done", "missed"), True, "scheduled"),
        ("start", "Start", clock, False, "09:30"), ("end", "End", clock, False, "10:15"), ("missed_reason", "Why it was missed", text, False, ""), MADE]),
    "orders": Box(name="Orders", one="order", under="What a doctor asked for", writes=["orders"], fields=[("patient", "Patient number", PATIENT, True, "MU-0001"), ("kind", "Kind of order", one_of("Plan of care", "Recertification", "Resume care", "Change of plan"), True, "Change of plan"), ("doctor", "Who ordered it", DOCTOR, True, "DOC-001"), ("taken", "Day it was taken", past, True, "2026-06-15"),
        ("text", "What the order says", long, True, "Skilled nursing 2 a week for 4 weeks for wound care."), ("how_often", "How often", often, False, "SN 2 a week for 4 weeks"), ("sent", "Sent for signature", past, False, ""), ("signed", "Signed", past, False, ""), ("route", "How it went", one_of("Fax", "Portal", "Chart"), False, "Fax"), MADE]),
    "documents": Box(name="Documents", one="document", under="A note, a letter or a list, in words", writes=["documents"], fields=[("patient", "Patient number", PATIENT, True, "MU-0001"), ("kind", "Kind of document", text, True, "Hospital discharge summary"), ("dated", "Its own date", past, True, "2026-06-15"), ("author", "Who wrote it", text, True, "Otis Vantrell"), ("text", "What it says", long, True, "Made up. Home after three days for heart failure."), ("signed", "Signed", past, False, ""), MADE]),
    "staff": Box(name="Staff", one="staff member", under="A person who works here", writes=["staff"], fields=[("first", "First name", text, True, "Nora"), ("last", "Last name", text, True, "Ashbridge"), ("job", "Job", one_of(*JOBS), True, "RN"), ("branch", "Branch", BRANCH, True, "North"), ("hired", "Hired", past, False, "2026-06-01"), ("employment", "Full or part time", one_of("Full time", "Part time"), False, "Full time"), ("languages", "Languages", text, False, "English"), ("territory", "Town they cover", text, False, "Pinfield"),
        ("skills", "Skills", text, False, "wound care; diabetes teaching"), ("phone", "Phone", phone, False, "555-0199"), MADE]),
    "referral-offices": Box(name="Offices", one="office", under="Somebody who sends patients", writes=["referral-offices"], fields=[("name", "Name", text, True, "Larkfield Clinic (made up)"), ("kind", "Kind", one_of("Hospital", "Clinic", "Rehab center", "Surgeon office", "Wound center", "Cancer center"), True, "Clinic"), ("branch", "Branch", BRANCH, True, "North"), ("contact", "Who to ask for", text, False, "Harriet Brackenby"), ("route", "How they send", one_of("Fax", "Referral platform", "Secure email"), False, "Fax"), ("rep", "Who visits them for us", STAFF, False, ""), MADE]),
    "practitioners": Box(name="Doctors", one="doctor", under="Somebody who signs orders", writes=["practitioners"], fields=[("name", "Name", text, True, "Norma Eversole"), ("title", "Title", one_of("MD", "DO", "NP", "PA"), True, "MD"), ("office", "Office", OFFICE, True, "REF-01"), ("signs_through", "How they sign", one_of("Fax", "Portal", "Chart"), False, "Fax"), ("usual_days_to_sign", "Days they usually take", number, False, "3"), MADE]),
    "payers": Box(name="Payers", one="payer", under="A plan. Its rules go in the library", writes=["payers"], fields=[("name", "Name", text, True, "Larkspur Advantage (made up)"), ("kind", "Kind", one_of("Medicare", "Medicare Advantage", "Medicaid", "Commercial"), True, "Medicare Advantage"), ("network", "Network", one_of("Any", "In network", "Out of network"), False, "In network"), MADE])}
PREFIX = {"staff": "EMP-", "referral-offices": "REF-", "practitioners": "DOC-", "payers": "PAY-"}; KEY = {"staff": "staff_id", "referral-offices": "office_id", "practitioners": "practitioner_id", "payers": "payer_id"}

class Here:
    """What's in the agency already, read once for a whole file."""
    def __init__(x, c): x.c, x.now = c, c.execute("select now_at from agency_clock").fetchone()["now_at"]; x.at, x.today, x.lib, x._ = x.now.isoformat(timespec="minutes"), x.now.date().isoformat(), library.read(c), {}
    def rows(x, source):
        if source not in x._: x._[source] = {r["k"]: r["b"] for r in x.c.execute("select record_key k, body b from record where source = %s", (source,))}
        return x._[source]
    def known(x, source): return {k: b.get("name") or f"{b.get('first', '')} {b.get('last', '')}".strip() or k for k, b in x.rows(source).items()}
    @property
    def role(x): return {k: b["role"] for k, b in x.rows("staff").items()}

def read_line(kind, line, x):
    """One line, read. Gives back (what it says, [(column, what's wrong)])."""
    out, wrong = {}, []
    for name, label, how, need, _ in SHEETS[kind].fields:
        v = str(line.get(name) or "").strip(); v = v if how is long else " ".join(v.split())
        if not v and need: wrong.append((name, "It's empty")); continue
        try: out[name] = how(v, x) if v else None
        except Bad as e: wrong.append((name, str(e)))
    if not wrong:
        try: MAKE[kind](out, x)
        except Bad as e: wrong.append((e.args[1] if len(e.args) > 1 else "", e.args[0]))
    return out, wrong

def sheet(data, kind):
    """The file as lines, with the number each one has in a spreadsheet. Raises Bad when it can't be read at all."""
    try: t = words.digits(data.decode("utf-8-sig"))
    except UnicodeDecodeError: raise Bad("FAITH can't read that file. Save it as a CSV (UTF-8) and try again")
    if "\0" in t: raise Bad("FAITH can't read that file. Save it as a CSV (UTF-8) and try again")
    want = [f[0] for f in SHEETS[kind].fields]; need = [f[0] for f in SHEETS[kind].fields if f[3]]; r = csv.reader(io.StringIO(t, newline=""), strict=True); out = []
    try:
        head = [h.strip().lower() for h in next(r, [])]; missing = [n for n in need if n not in head]; extra = [h or "a column with no name" for h in head if h not in want]; twice = [h for h, n in Counter(head).items() if n > 1]
        if missing or extra or twice: raise Bad("; ".join(p for p in (f"The first line has no {', '.join(missing)}" if missing else "", f"FAITH doesn't know the column {', '.join(extra)}" if extra else "", f"{', '.join(twice)} is there twice" if twice else "") if p) + ". Start from the template")
        for row in r:
            if not any(v.strip() for v in row): continue
            if len(row) != len(head): out.append((r.line_num, None, f"It has {len(row)} columns and the first line has {len(head)}")); continue
            out.append((r.line_num, dict(zip(head, row)), None))
    except csv.Error as e: raise Bad(f"Line {r.line_num} isn't a line a spreadsheet wrote: {e}")
    if not out: raise Bad("There's nothing under the first line")
    if len(out) > MOST: raise Bad(f"It has {len(out)} lines. Send {MOST} at a time")
    return out

def check(c, kind, lines):
    """Every line, before anything is saved: ([(line, what it says)], [(line, column, why)], what's here)."""
    x = Here(c); good, bad, seen = [], [], {}
    for n, line, why in lines:
        if why: bad.append((n, "", why)); continue
        out, wrong = read_line(kind, line, x); bad += [(n, k, w) for k, w in wrong]
        if wrong: continue
        same = SAME.get(kind, lambda o: json.dumps(o, sort_keys=True, default=str))(out)
        if same in seen: bad.append((n, "", f"It's the same as line {seen[same]}")); continue
        seen[same] = n; good.append((n, out))
    return good, bad, x

def template(kind):
    """The file to fill in: the names on top, and one example that FAITH won't take until it's changed or deleted."""
    f = io.StringIO(); w = csv.writer(f, lineterminator="\r\n"); w.writerow([x[0] for x in SHEETS[kind].fields]); w.writerow([x[4] for x in SHEETS[kind].fields]); return "\ufeff" + f.getvalue()

# ---- What each line becomes. Each one says what's wrong with a line that reads fine and still can't be true.

def person_key(o): return (o["first"].lower(), o["last"].lower(), o["birth_date"])
def for_patient(o, x):
    p = x.rows("patients")[o["patient"]]
    if str(p.get("status") or "").startswith("Died"): raise Bad(f"{o['patient']} has died, so nothing new goes in this way", "patient")
    return p
def times(o, x):
    if o.get("received_at") and o.get("ordered_start") and o["ordered_start"] < o["received_at"][:10]: raise Bad("The ordered start is before it came in", "ordered_start")
def a_patient(o, x):
    times(o, x); twin = next((k for k, b in x.rows("patients").items() if b.get("birth_date") == o["birth_date"] and person_key(b) == person_key(o)), None)
    if twin: raise Bad(f"Somebody with this name and birth date is already here: {twin}", "last")
    o["branch"] = o["branch"] or branch_of(o["address"], o["office"], {k: b["towns"] for k, b in x.rows("branches").items()}, x.rows("referral-offices"))
    if not o["branch"]: raise Bad("FAITH can't tell which branch covers this address", "branch")
def a_referral(o, x):
    times(o, x); for_patient(o, x); refs = store.find(x.c, "referrals", o["patient"])
    if any(waiting(r["body"]) for r in refs): raise Bad("They already have a referral that's waiting for an answer", "patient")
    if any(r["body"].get("status") == "done" for r in store.find(x.c, "visits", o["patient"])): raise Bad("They've been on service here. FAITH can't take in a second referral for somebody who has", "patient")
def a_visit(o, x):
    p, s, who = for_patient(o, x), o["status"], o["who"]
    try: t = x.lib.visit_type(o["visit_type"], o["date"])
    except library.NoRule: raise Bad(f"That kind of visit wasn't in force on {words.nice_day(o['date'])}", "visit_type")
    if t.data.get("who") and who["role"] not in t.data["who"]: raise Bad(f"{words.a(who['role'])[0].upper()}{words.a(who['role'])[1:]} doesn't make this kind of visit. {t.data.get('who_words') or ', '.join(t.data['who'])} may", "who")
    if s == "scheduled" and p.get("status") == "Discharged": raise Bad(f"{o['patient']} was discharged, so there's nobody to visit", "patient")
    if s == "scheduled" and o["date"] < x.today: raise Bad(f"{words.nice_day(o['date'])} has gone. A visit from the past is done or missed", "date")
    if s != "scheduled" and o["date"] > x.today: raise Bad(f"{words.nice_day(o['date'])} hasn't come, so it can't be {s}", "date")
    if s == "scheduled" and (no := x.c.execute("select expires from lapsed(%s) where staff_id = %s", (o["date"], who["staff"])).fetchone()): raise Bad(f"{who['staff']} can't be sent then. {'The license on file ended ' + words.nice_day(no['expires']) if no['expires'] else 'There is no license on file for them'}", "who")
    if s == "missed" and not o["missed_reason"]: raise Bad("Say why it was missed", "missed_reason")
    if s == "done" and not (o["start"] and o["end"]): raise Bad("A visit that was made needs a start and an end", "start")
    if o["start"] and o["end"] and o["end"] <= o["start"]: raise Bad("The end is before the start", "end")
    if s == "done" and f"{o['date']}T{o['end']}" > x.at: raise Bad("It ends after the day FAITH is on right now", "end")
def an_order(o, x):
    for_patient(o, x)
    if o["sent"] and o["sent"] < o["taken"] or o["signed"] and o["signed"] < (o["sent"] or o["taken"]): raise Bad("The order is taken, then sent, then signed. These days go backward", "signed" if o["signed"] else "sent")
def a_document(o, x):
    for_patient(o, x)
    if o["signed"] and o["signed"] < o["dated"]: raise Bad("It was signed before it was written", "signed")
def named(source):
    def go(o, x):
        n = words_(o.get("name") or f"{o['first']} {o['last']}")
        if n in {words_(v) for v in x.known(source).values()}: raise Bad("Somebody or something by that name is already here", "name" if "name" in o else "last")
    return go
MAKE = {"patients": a_patient, "referrals": a_referral, "visits": a_visit, "orders": an_order, "documents": a_document, **{s: named(s) for s in PREFIX}}
SAME = {"patients": person_key, "referrals": lambda o: o["patient"], **{s: lambda o: words_(o.get("name") or f"{o['first']} {o['last']}") for s in PREFIX}}

def open_batch(c, me, typed, name, kind, how, lines, records, file=None, before=None):
    b = c.execute("insert into batch(name, added_by, typed_by, records, parts) values (%s, %s, %s, %s, %s) returning batch_id", (name[:200], me, typed, records, records)).fetchone()["batch_id"]
    c.execute("insert into addition(batch_id, kind, how, file_name, lines, clock_at, before) select %s, %s, %s, %s, %s, now_at, %s from agency_clock", (b, kind, how, file, lines, Jsonb(before) if before else None)); return b

def save(c, me, typed, kind, good, x, how="typed", file=None, before=None):
    """All of it, or none: the caller's one transaction ends when this is done. Gives back the batch."""
    s = SHEETS[kind]; n = len(good); b = open_batch(c, me, typed, f"{n} {s.name.lower()} from a file" if how == "file" else f"{words.a(s.one)[0].upper()}{words.a(s.one)[1:]} typed in", kind, how, n, n * len(s.writes), file, before)
    put = lambda src, key, body, pid=None, br=None: store.put(c, src, key, {k: v for k, v in body.items() if v is not None} | {"made_up": True}, pid, br, batch=b)
    def referral(o, pid, br, n=1):
        rid = f"RFL-{pid}" + (f"-{n}" if n > 1 else ""); put("referrals", rid, dict(referral_id=rid, patient_id=pid, branch=br, office_id=o["office"], ordering_practitioner=o["ordering_doctor"], following_practitioner=o["following_doctor"], received_at=o["received_at"] or x.at, via="Uploaded" if how == "file" else "Typed in", reason=o["reason"], disciplines=o["disciplines"], ordered_start=o["ordered_start"], home_on=o["home_on"], payer_id=o.get("payer") or x.rows("patients").get(pid, {}).get("payer_id"), rep=x.rows("referral-offices")[o["office"]].get("rep")), pid, br)
    for _, o in good:
        pid = o.get("patient"); br = pid and x.rows("patients")[pid]["branch"]
        if kind == "patients":
            pid = c.execute("select next_patient() n").fetchone()["n"]; put("patients", pid, dict(patient_id=pid, first=o["first"], last=o["last"], sex=o["sex"], birth_date=o["birth_date"], age=age(o["birth_date"], x.now), branch=o["branch"], address=o["address"], phone=o["phone"], language=o["language"], needs_interpreter=(o["language"] != "English") if o["language"] else None, lives=o["lives"], helper=o["helper"], payer_id=o["payer"], member_number=o["member_number"], second_payer="", allergies=o["allergies"]), pid, o["branch"]); referral(o, pid, o["branch"])
        elif kind == "referrals": referral(o, pid, br, len(store.find(c, "referrals", pid)) + 1)
        elif kind == "visits":
            w = o["who"]; at = lambda t: t and f"{o['date']}T{t}"; last = c.execute("select body from record where source = 'visits' and patient_id = %s and body->>'date' <= %s order by body->>'date' desc, record_key desc limit 1", (pid, o["date"])).fetchone(); l = last and last["body"] or {}
            vid = store.new_key("visit", pid); real = o["status"] == "done"; put("visits", vid, dict(visit_id=vid, patient_id=pid, episode=l.get("episode") or 1, day=(date.fromisoformat(o["date"]) - date.fromisoformat(l["date"])).days + int(l["day"]) if l.get("day") else 1, visit_type=o["visit_type"], also=[], discipline=ROLE[w["role"]], role=w["role"], staff_id=w["staff"], date=o["date"], status=o["status"], missed_reason=o["missed_reason"],
                **({"start": at(o["start"]), "end": at(o["end"]), "synced_at": x.at} if real else {"planned_start": at(o["start"]), "planned_end": at(o["end"])})), pid, br)
            c.execute("select add_team(%s, %s, %s)", (b, w["staff"], pid))
        elif kind == "orders": k = store.new_key("order", pid); put("orders", k, dict(order_id=k, patient_id=pid, episode=1, kind=o["kind"], taken=o["taken"], taken_by=me, prescriber=o["doctor"], text=o["text"], frequencies=o["how_often"] or [], sent=o["sent"], signed=o["signed"], route=o["route"]), pid, br)
        elif kind == "documents": k = store.new_key("document", pid); put("documents", k, dict(doc_id=k, patient_id=pid, kind=o["kind"], dated=o["dated"], known_at=x.at, author=o["author"], signed_at=o["signed"], text=o["text"]), pid, br)
        else:
            k = f"{PREFIX[kind]}{c.execute('select next_number(%s) n', (PREFIX[kind],)).fetchone()['n']:0{3 if kind in ('staff', 'practitioners') else 2 if kind == 'referral-offices' else 1}d}"; body = {("role" if n == "job" else "office_id" if n == "office" else n): v for n, v in o.items() if n != "made_up"}
            if kind == "staff": body["kind"] = "Field" if o["job"] in ROLE else "Office"; c.execute("select add_person(%s, %s, %s, %s)", (k, f"{o['first']} {o['last']}", o["job"], o["branch"]))
            if kind == "practitioners": body["npi"] = "MADEUP"
            put(kind, k, {KEY[kind]: k, **body}, None, body.get("branch"))
    return b

# ---- A new visit type and a new payer's rules, as lines in the library with a first day

def visit_type(f, x):
    """(code, name, what it says, data, first day), or Bad."""
    name = " ".join(f.get("name", "").split())[:60]; code = re.sub(r"[^A-Z0-9]+", "_", name.upper()).strip("_")[:24]; who = [r for r in f.getlist("who") if r in ROLE]
    if len(name) < 3 or not code: raise Bad("Give it a name")
    if code in {i.item_id for i in x.lib.items if i.kind == "visit type"} or name.lower() in {i.name.lower() for i in x.lib.items if i.kind == "visit type"}: raise Bad(f"There's already a visit type called {name}")
    if not who: raise Bad("Say who may make this visit")
    secs = [s for s in f.getlist("sections") if s in {i.item_id for i in x.lib.all("chart section", x.today)}]
    if not secs: raise Bad("Say what gets charted on it")
    return code, name, text_(f, "says", "Say what it's for"), dict(who=who, who_words=", ".join(who[:-1]) + (" or " if who[1:] else "") + who[-1], sets_off=text_(f, "sets_off", "Say what sets it off"), window_words=text_(f, "window_words", "Say when it's due"), limits=[], must_have=text_(f, "must_have", "Say what it has to have"), changes=f.get("changes", "").strip() or "Nothing else in FAITH", if_late=f.get("if_late", "").strip() or "Nobody has said yet", sections=secs, added=True), first_day(f)
def text_(f, n, why):
    v = " ".join(f.get(n, "").split())
    if not v: raise Bad(why)
    return v
def first_day(f):
    try: d = date.fromisoformat(f.get("starts", ""))
    except ValueError: raise Bad("Choose the first day it counts")
    if not 2000 <= d.year <= 2100: raise Bad("Choose a day between 2000 and 2100")
    return d
def payer_rule(f, x):
    """The same five things the library holds for every plan. (plan's number or None when it's new, name, what it says, data, first day)."""
    pid = f.get("payer", ""); new = pid == "new"; plan = None if new else x.rows("payers").get(pid)
    if not new and not plan: raise Bad("Choose the plan")
    if not new and any(i.kind == "payer rule" and i.item_id == pid for i in x.lib.items): raise Bad("That plan has rules already. Add a new version of them in the rule library")
    name = text_(f, "name", "Give the plan a name") if new else plan["name"]; kind = f.get("kind") if new else plan["kind"]
    if new and words_(name) in {words_(n) for n in x.known("payers").values()}: raise Bad(f"{name} is already here. Choose it from the list")
    if kind not in ("Medicare", "Medicare Advantage", "Medicaid", "Commercial"): raise Bad("Choose what kind of plan it is")
    when = dict(WHEN).get(f.get("approval_when")); d = dict(kind=kind, approval_when=f.get("approval_when"), network=f.get("network") if f.get("network") in ("Any", "In network", "Out of network") else "Any"); says = []
    if not when: raise Bad("Say when an approval is needed")
    def num(n, label, need=True):
        v = f.get(n, "").strip()
        if not v and not need: return None
        if not re.fullmatch(r"\d{1,4}", v) or not int(v): raise Bad(f"{label} has to be a whole number above zero")
        d[n] = int(v); return int(v)
    if "days" in when: n = num("approval_days", "The number of days"); d["approval"] = {"within-days-after-start": f"Within {n} days after start", "none-for-first-days": f"None needed for the first {n} days"}[d["approval_when"]]
    else: d["approval"] = when
    says.append({"none": "No approval is needed", "before-first-visit": "Approval is needed before the first visit", "before-second-visit": "Approval is needed before the second visit", "within-days-after-start": f"Approval has to be asked for within {d.get('approval_days')} days after the start", "none-for-first-days": f"No approval is needed for the first {d.get('approval_days')} days"}[d["approval_when"]])
    if d["approval_when"] != "none":
        first, left = num("first_block", "How many visits the first approval covers"), num("ask_again_when_left", "How many are left when FAITH asks again"); says += [f"The first approval covers {first} visits", f"FAITH asks again when {left} are left"]
        if left >= first: raise Bad("FAITH would ask again before the first visit. The number left has to be smaller than the number approved")
        if n := num("decision_days", "The days the plan has to decide", False): says.append(f"The plan has {n} days to decide")
    says.append(f"A denial can be appealed for {num('appeal_days', 'The days to appeal')} days"); return None if new else pid, name, ". ".join(says) + ".", d, first_day(f)

# ---- The flags on the first patients, before and after somebody adds something

DATES = {"first-visit": "first_visit_late", "resumption": "late_resumption", "transfer-record": "transfer_recorded_late", "recertification": "recertification_outside_window", "discharge-summary": "discharge_summary_late", "notice-of-admission": "notice_late", "therapy-reassessment": "therapy_check_late", "aide-supervision-skilled": "aide_supervision_late", "order-late": "order_never_signed"}          # which missed date is which kind of flag
CAME = "(b.added_by = 'FAITH-LOADER' or b.batch_id in (select batch_id from import_run))"          # who the agency came with, made up here or brought in from another system. Nobody added them by hand
def called(kind): return kind.replace("_", " ").capitalize()
def flag_names():
    """What each kind of flag is called, and one thing it can look like."""
    with open(os.path.join(ROOT, "registers", "FLAGS.csv"), encoding="utf-8") as h: return {r["kind"]: f"{called(r['kind'])}. Like: {r['what_it_looks_like'].split('. ')[0].rstrip('.')}" for r in csv.DictReader(h) if r["on_purpose"] == "Planted mistake"}
def flags(c, pids=None):
    """{kind: {patient}} FAITH shows right now, open or settled. pids: only these patients. Otherwise only the ones the agency started with."""
    out = defaultdict(set); first = f"patient_id in (select p.patient_id from part p join batch b using (batch_id) where p.source = 'patients' and {CAME})"
    for r in c.execute(f"select source, patient_id p, body->>'flag' f, body->>'limit' l from worked_out where (source like 'mismatch-%%' or source = 'clock' and body->>'state' in ('done late', 'overdue')) and {'patient_id = any(%s)' if pids is not None else first}", (list(pids),) if pids is not None else ()):
        if k := r["f"] if r["source"] != "clock" else DATES.get(r["l"]): out[k].add(r["p"])
    return out
def standing(c):
    """The count and a mark for each kind of flag on the first patients, and the moment it was true."""
    f = flags(c); return dict(at=c.execute("select now_at from agency_clock").fetchone()["now_at"].isoformat(timespec="minutes"), kinds={k: [len(v), hashlib.sha256(",".join(sorted(v)).encode()).hexdigest()[:16]] for k, v in sorted(f.items())}, patients=len(set().union(*f.values())) if f else 0)
def compared(was, now):
    """What's different, or None when the day moved in between, because a new day changes flags by itself."""
    if not was or was["at"] != now["at"]: return None
    return {k: [(was["kinds"].get(k) or [0])[0], (now["kinds"].get(k) or [0])[0]] for k in {*was["kinds"], *now["kinds"]} if was["kinds"].get(k) != now["kinds"].get(k)}

def run_again(kind):
    """Which earlier checks cover this kind of change, and what each said the last time somebody ran it. The scorer isn't part of FAITH, so its counts are read from what it wrote down and nothing here opens its answers."""
    with open(os.path.join(os.path.dirname(__file__), "run-again.csv"), encoding="utf-8") as h: want = [r for r in csv.DictReader(h) if kind in r["after"].split()]
    last = defaultdict(list); p = os.path.join(ROOT, "app", "scorer", "results.csv")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as h:
            for r in csv.DictReader(h):
                if r["what"] in ("flags", "skilled needs"): last[(r["what"], r["kind"])].append(r)
    for w in want:
        got = [last[(w["scored"], k)][-1] for k in w["kinds"].split() if last.get((w["scored"], k))] if w["scored"] else []
        w["last"] = got and dict(at=max(r["at"] for r in got), **{n: sum(int(r[n] or 0) for r in got) for n in ("planted", "caught", "missed", "false")})
    return want

def test_results():
    """What each test file said the last time tests/run.py finished on this machine. {file: {passed, failed, at}}"""
    try:
        with open(os.path.join(settings.HOME, "last-tests.json"), encoding="utf-8") as h: return json.load(h)
    except (OSError, ValueError): return {}

# ---- What Cody says FAITH should catch, scored by itself

def score(expected, said):
    """expected: [(patient, kind, 'catch' or 'quiet')]. said: {kind: {patient}}. Counts for these patients and nobody else."""
    rows = [(p, k, w, p in said.get(k, ())) for p, k, w in expected]; asked = {(p, k) for p, k, _ in expected}; people_ = {p for p, _, _ in expected}
    return dict(rows=rows, caught=sum(w == "catch" and y for _, _, w, y in rows), missed=sum(w == "catch" and not y for _, _, w, y in rows), quiet=sum(w == "quiet" and not y for _, _, w, y in rows), loud=sum(w == "quiet" and y for _, _, w, y in rows), more=sorted((p, k) for k, l in said.items() for p in l if p in people_ and (p, k) not in asked))
