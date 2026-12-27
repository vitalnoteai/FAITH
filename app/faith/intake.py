"""The referral desk's work, behind areas/intake.py: a packet comes in, a person says yes or no, the office hears, the first visit
is made and the patient is registered. Everything is written through store.put at the agency's own time.

No AI and no outside service runs here. A dropped PDF stands in for the fax line, so the packet is written as the stand-in, with the
name of whoever dropped it. A file that isn't marked MADE UP on every page is never read past that check and never kept (HH-727)."""
import hashlib, re
from datetime import date, datetime, timedelta
from . import db, drafts, medicines, store
from .rules import library
from .rules.dates import day, day_end, moment
from .reading import packet, pdf

BYTES, PAGES = 20 * 1024 * 1024, 120          # the most one packet can hold
MARK = re.compile(r"\bMADE\s+UP\b"); STAMP = re.compile(r"\bMADE\s+UP\b[^.\n]*\.?(?:\s*NOT A REAL PATIENT\.?)?|\bpage \d+ of \d+\b", re.I)          # what's on a page that has nothing else on it
FAX, OWN = "FAITH-STAND-IN", "FAITH-WEB"
TURNED_AWAY, NOT_ADMITTED = "Declined at referral", "Not admitted after the first visit"          # the words the loaded patients carry
LINES = ["SN", "PT", "OT", "ST", "AIDE", "MSW"]
LEAD = {"SN": "RN", "PT": "PT", "ST": "ST", "OT": "OT"}
from .words import LICENSE          # A: one list, the same as license_for() in the database

class Held(ValueError):
    """The packet wasn't taken in, and nothing of it was kept. The words say why."""
class Gone(ValueError):
    """Something changed since the page was opened, so nothing was saved. box: the box on the form it's about, when there is one."""
    def __init__(self, words, box=None): super().__init__(words); self.box = box

# ---- what the cover sheet says about who this is ----
LABEL = dict(name=r"patient(?:'s)?(?: name)?|name|re", born=r"born|date of birth|birth ?date|d\.?o\.?b\.?", sex="sex|gender", address="(?:home |street )?address", phone="(?:home |cell |mobile )?(?:phone|telephone|tel)(?: number)?",
    plan="insurance(?: plan)?|payer|primary insurance|plan", member="member(?: number| id| #)?|policy(?: number)?|medicare number", helper="contact|helper|caregiver|emergency contact|next of kin|family", home="going home|home on|discharge date|discharged(?: home)?(?: on)?",
    start="start of care|requested start|please start|start", language="(?:preferred |speaks )?language", asker="from|sent by|referred by", why="reason(?: for (?:home health|referral|care|visit))?|main reason|primary diagnosis|diagnosis", regular="regular doctor|primary care(?: doctor| provider)?|pcp|family doctor")
KIN = "daughter|son|wife|husband|spouse|sister|brother|mother|father|niece|nephew|granddaughter|grandson|neighbor|friend|partner|caregiver"
PHONE = re.compile(r"(?:\(\d{3}\) ?|\d{3}[-. ])?\d{3}[-. ]\d{4}\b"); NUMBER = re.compile(r"\b(?=[A-Z0-9-]*\d{3})[A-Z0-9][A-Z0-9-]{5,}\b")
DAY = re.compile(r"\b(\d{4}-\d\d-\d\d|\d{1,2}[/-]\d{1,2}[/-]\d{4}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? \d{1,2},? \d{4})\b", re.I)

def days_in(text):
    """Every day written out in full, in order. A day that isn't on the calendar is left out."""
    out = []
    for w in DAY.findall(str(text or "")):
        w = re.sub(r"(?i)^([a-z]{3})[a-z]*\.?", lambda m: m[1].title(), w.replace(",", "")).replace("/", "-")
        for f in ("%Y-%m-%d", "%m-%d-%Y", "%b %d %Y"):
            try: out.append(datetime.strptime(w, f).date().isoformat()); break
            except ValueError: pass
    return out

def said(text, what):
    """What stands after a label, on a form ("Phone    555-0100"), after a colon, or inside a sentence ("Phone 555-0100.")."""
    for sep in (r"\s*:\s*|[ \t]{2,}", r"[ \t]+"):
        m = re.search(rf"(?im)(?:^|(?<=[.;,]))[ \t]*(?:{LABEL[what]})(?:{sep})(\S.*?)[ \t]*(?=$|\.(?:\s|$))", text)
        if m: return m[1]
    return ""

def person(words):
    """First and last name, written either way round, and HOLLOWELL as Hollowell."""
    words = " ".join(w.title() if len(w) > 2 and w.isupper() else w for w in (words or "").split(" "))
    words = re.sub(r"\(.*?\)|\b(?:mr|mrs|ms|miss)\b\.?", "", words or "", flags=re.I); a, _, b = words.partition(","); NAME = r"[A-Z][\w'.-]*(?: [A-Z][\w'.-]*)*"
    a, b = re.split(r"\s{2,}|\s+(?=\d|born\b|age\b|dob\b)", a.strip(), flags=re.I)[0], re.split(r"\s{2,}|,|\s+(?=\d|born\b|age\b|dob\b)", b.strip(), flags=re.I)[0]
    if re.fullmatch(NAME, a) and " " not in a and re.fullmatch(NAME, b) and not re.match(r"(?i)born|age|dob|male|female", b): return b, a
    p = a.split(); return (" ".join(p[:-1]), p[-1]) if len(p) > 1 and re.fullmatch(NAME, a) else ("", "")

def plain(name): return re.sub(r"\s*\(made up\)", "", name or "", flags=re.I).strip()
def named(text, rows):
    """The one of these offices, plans or doctors this text names first, or None."""
    found = [(m.start(), -len(plain(n)), key) for key, n in rows if plain(n) and (m := re.search(r"\b" + r"\s+".join(map(re.escape, plain(n).split())) + r"\b", text, re.I))]
    return min(found)[2] if found else None

def who(docs, lists):
    """The registration facts, off the cover sheet first and then off whatever else says them. A fact nobody wrote is None."""
    order = sorted(docs, key=lambda d: "cover" not in (d["kind"] + d["text"][:400]).lower()); cover, whole = order[0]["text"], "\n".join(d["text"] for d in order)
    def first(what, find):
        for t in (cover, whole):
            if (w := said(t, what)) and (v := find(w)): return v
    look = lambda rx: lambda w: (m := rx.search(w)) and m[0]
    line = said(cover, "name") or said(whole, "name"); f, l = person(line); born = first("born", lambda w: days_in(w)[:1]) or (days_in(line)[:1] if re.search(r"(?i)born|dob|birth", line) else None)
    if not born and (m := re.search(r"(?i)\bborn\W{0,3}(\S+(?: \d{1,2},? \d{4})?)", whole)): born = days_in(m[1])[:1]
    sex = re.search(r"(?i)\b(female|woman|male|man)\b", line + " " + said(whole, "sex")) or re.search(r"\b([FM])\b", said(whole, "sex"))
    kin = first("helper", lambda w: w) or ""; tie = re.search(rf"(?i)\b({KIN})\b", kin); lives = re.search(r"(?i)\blives (alone|with (?:an? |his |her |their |the )?\w+)", whole)
    plan = first("plan", lambda w: w) or ""; home = first("home", lambda w: days_in(w)[:1]) or (days_in(cover)[:1] if re.search(r"(?i)\b(today|this afternoon|this evening)\b", said(cover, "home")) else None)
    if not home and (m := re.search(r"(?i)in (?:the )?hospital (?:from )?\S+(?: \S+ \S+)? to (.{6,20})", whole)): home = days_in(m[1])[:1]
    tongue = first("language", lambda w: w.split(",")[0].strip().title()) or next((x for x in ("Spanish", "Vietnamese") if re.search(rf"\bspeaks (?:only )?{x}\b", whole, re.I)), None)
    asker = person(re.split(r",| - ", said(cover, "asker"))[0]) if not named(said(cover, "asker"), lists["office"]) else ("", "")
    return dict(first=f, last=l, birth_date=(born or [None])[0], sex=sex and {"f": "F", "w": "F"}.get(sex[1][0].lower(), "M"), address=first("address", lambda w: w), phone=first("phone", look(PHONE)), language=tongue,
        payer_id=named(plan, lists["payer"]) or (named(cover, lists["payer"]) if not plan else None), plan_words=plan or None, member_number=first("member", look(NUMBER)) or (m[0] if (m := NUMBER.search(plan)) else None),
        helper=tie and tie[1].capitalize(), helper_name=" ".join(person(re.sub(rf"(?i)\b({KIN})\b[,:]?|\(.*?\)", "", PHONE.sub("", kin)).strip(" ,"))).strip() or None, helper_phone=(m[0] if (m := PHONE.search(kin)) else None), lives=lives and lives[1].lower(),
        home_on=(home or [None])[0], asked_start=said(cover, "start") or None, asked_by=" ".join(asker).strip() or None, office_id=named(cover, lists["office"]) or named(whole, lists["office"]),
        regular=named(said(whole, "regular"), lists["doctor"]))

# ---- a packet comes in ----
def opened(data):
    """The pages of a made-up packet as text. Anything else is refused here, before a word of it is read or kept."""
    if len(data) > BYTES: raise Held(f"That file is too big. A packet can be up to {BYTES >> 20} MB. Nothing was kept.")
    if b"%PDF-" not in data[:1024]: raise Held("That isn't a PDF. Save or scan the packet as a PDF and drop it again. Nothing was kept.")
    try: pages = pdf.pages(data)
    except Exception: raise Held("FAITH couldn't open that PDF. It may be damaged, or locked with a password. Nothing was kept.") from None
    if not pages: raise Held("That PDF has no pages. Nothing was kept.")
    if len(pages) > PAGES: raise Held(f"That packet has {len(pages)} pages. FAITH takes up to {PAGES} at a time. Nothing was kept.")
    bare = sum(not MARK.search(t) for t in pages)
    if bare: raise Held(f"Every page has to say MADE UP, and {'none of them does' if bare == len(pages) else f'{bare} of {len(pages)} pages ' + ('does' if bare == 1 else 'do') + "n't"}. FAITH held the file unread and deleted it, in case it's about a real person.")
    return pages

UNNAMED = {None, packet.OTHER, packet.BLANK}
def documents(pages):
    """The packet as documents. A page with no title of its own, or one more page of the same thing, belongs with the page before it."""
    out = []
    for n, text in enumerate(pages, 1):
        words_ = STAMP.sub("", text); r = packet.read(text if re.search(r"\w", words_) else ""); last = out[-1] if out else None
        same = last and r["dated"] in (None, last["dated"]) and r["author"] in (None, last["author"]) and re.search(r"\w", words_)
        if same and (r["kind"] in UNNAMED and not r["title"] or r["kind"] == last["kind"]): last.update(text=last["text"] + "\n\f" + text.rstrip(), page_to=n, signed=last["signed"] or r["signed"], author=last["author"] or r["author"])
        else: out.append(dict(kind=r["kind"] or packet.OTHER, dated=r["dated"], author=r["author"], signed=r["signed"], text=text.strip("\n").rstrip(), page_from=n, page_to=n))
    for d in out: d["read"] = packet.read(d["text"], d["kind"]) if d["page_to"] > d["page_from"] else packet.read(d["text"])
    return out

def branch_of(address, office, places, offices):
    """The branch that covers the town. When the address doesn't say, the office's own branch."""
    for b, towns in places.items():
        if any(re.search(rf"\b{re.escape(t.strip())}\b", address or "", re.I) for t in towns.split(";")): return b
    return offices.get(office, {}).get("branch")

def take_in(s, typed_by, data, told=None, via="Dropped in"):
    """Turns one PDF into a referral, and a patient when the person is new here. told: what the person typed because the packet doesn't say it. via: how it came.
    Returns what happened. Raises Held when nothing was kept."""
    pages = opened(data); told = {k: v.strip() for k, v in (told or {}).items() if v and v.strip()}; told.update({k: (days_in(v) or [""])[0] for k, v in told.items() if k == "birth_date"}); mark = hashlib.sha256(data).hexdigest()
    with db.as_person(s, FAX, typed_by) as c:
        c.execute("select pg_advisory_xact_lock(695)")          # one packet at a time, so two never get the same number
        now = c.execute("select now_at from agency_clock").fetchone()["now_at"]; at = now.isoformat(timespec="minutes"); every = lambda src: {r["key"]: r["body"] for r in store.find(c, src)}
        same = c.execute("select patient_id, body from record where source = 'faxes' and body->>'digest' = %s limit 1", (mark,)).fetchone()
        if same: return dict(same=True, patient=same["patient_id"], referral=same["body"]["referral_id"], branch=same["body"]["branch"], name=name_of(c, same["patient_id"]))
        offices, payers, doctors, places = every("referral-offices"), every("payers"), every("practitioners"), {k: v["towns"] for k, v in every("branches").items()}
        docs = documents(pages); f = who(docs, dict(office=[(k, v["name"]) for k, v in offices.items()], payer=[(k, v["name"]) for k, v in payers.items()], doctor=[(k, v["name"]) for k, v in doctors.items()])); same_ = lambda k: (f[k] or "").lower().split()[:1] == told[k].lower().split()[:1]
        if (f["first"] and f["last"] and any(k in told and not same_(k) for k in ("first", "last"))) or f["birth_date"] and told.get("birth_date", f["birth_date"]) != f["birth_date"]: raise Held("What you typed isn't what the packet says about who this is. Check that it's the right packet, clear the name and birth date below, then drop it again. A name can be corrected on the registration page. Nothing was kept.")
        f.update({k: v for k, v in told.items() if k in ("first", "last", "birth_date") and not (f["first"] and f["last"] and k != "birth_date")})          # what's typed fills in what the packet leaves out, and never changes who it's about
        if not (f["first"] and f["last"]): raise Held("FAITH couldn't find the patient's name in that packet. Type it below, then drop the file again. Nothing was kept.")
        if not f["birth_date"] or not "1900-01-01" < f["birth_date"] <= at[:10]: raise Held("FAITH couldn't find a birth date in that packet. Type it below, then drop the file again. Nothing was kept.")
        branch = told.get("branch") if told.get("branch") in places else branch_of(f["address"], f["office_id"], places, offices)
        if not branch: raise Held("FAITH can't tell which branch covers this address. Choose it below, then drop the file again. Nothing was kept.")
        one = lambda k: next((d["read"][k] for d in docs if d["read"].get(k)), None); orders = [d for d in docs if "order" in d["kind"].lower() and d["kind"] != "Visit note from the ordering office"]; order = next((d for d in orders if d["read"]["services"]), orders[0] if orders else None)
        doctor = [(k, v["name"]) for k, v in doctors.items()]; signer = order and (named(order["author"] or "", doctor) or (named(order["text"], doctor) if order["signed"] else None))
        old = [r for r in c.execute("select record_key k, branch, body from record where source = 'patients' and lower(body->>'last') = lower(%s) and body->>'birth_date' = %s", (f["last"], f["birth_date"])).fetchall() if r["body"]["first"].split()[0].lower() == f["first"].split()[0].lower()]
        pid, new = (old[0]["k"], False) if old else (c.execute("select next_patient() n").fetchone()["n"], True)
        refs = store.find(c, "referrals", pid); been = any(v["body"].get("status") == "done" for v in store.find(c, "visits", pid)); open_ = next((r for r in refs if waiting(r["body"]) or r["body"]["decision"] == "Accepted" and not been), None); put = lambda src, key, body: store.put(c, src, key, body, pid, branch, why="A referral packet arrived", batch=batch); batch = None
        if old: branch = old[0]["branch"]
        if refs and not open_ and been: raise Held("This person has been a patient here before. FAITH can't take in a second referral for someone who's been on service yet. Nothing was kept.")
        rid = open_["key"] if open_ else f"RFL-{pid}" + (f"-{len(refs) + 1}" if refs else ""); nth = len(store.find(c, "faxes", pid)) + 1; ids = [f"{pid}-{'' if new else f'F{nth}'}D{i:02d}" for i in range(1, len(docs) + 1)]          # a later packet's pages get numbers of their own
        batch = c.execute("insert into batch(name, added_by, typed_by, records, parts) values ('A referral packet', %s, %s, %s, %s) returning batch_id", (FAX, typed_by, len(docs) + 3, len(docs) + 3)).fetchone()["batch_id"]
        if new:
            cell = f["helper_phone"] and f["phone"] == f["helper_phone"]
            put("patients", pid, dict(patient_id=pid, first=f["first"], last=f["last"], sex=f["sex"], birth_date=f["birth_date"], age=age(f["birth_date"], now), branch=branch, address=f["address"], phone=f["phone"], phone_kind="Family member's mobile" if cell else None, texting=None, language=f["language"], needs_interpreter=(f["language"] != "English") if f["language"] else None,
                lives=f["lives"], helper=f["helper"], helper_name=f["helper_name"], helper_phone=f["helper_phone"], payer_id=f["payer_id"], member_number=f["member_number"], second_payer="", home_hazards=words_of([z for d in docs for z in d["read"].get("hazards") or [] if not (f["lives"] and str(z.get("words") if isinstance(z, dict) else z).lower().startswith("lives "))]), advance_directive=None, allergies=words_of(one("allergies")), made_up=True))
        elif not open_: put("patients", pid, {"status": None})
        for i, d in zip(ids, docs):
            put("documents", i, dict(doc_id=i, patient_id=pid, kind=d["kind"], dated=d["dated"], known_at=at, author=d["author"], signed_at=(days_in(d["signed"]) or [d["dated"]])[0] if d["signed"] else None, text=d["text"], page_from=d["page_from"], page_to=d["page_to"], made_up=True))
        fax = f"FAX-{pid}" + (f"-{nth}" if not new else "")
        put("faxes", fax, dict(fax_id=fax, direction="In", from_office=f["office_id"], patient_id=pid, referral_id=rid, branch=branch, pages=len(pages), at=at, route=via, result="Received", documents=ids, digest=mark, made_up=True))
        services = [x["discipline"] for d in ([order] if order else docs) for x in d["read"]["services"]]; found_ = next((d["read"]["diagnoses"][0]["words"] for d in docs if d["read"]["diagnoses"]), None)
        if not open_: put("referrals", rid, dict(referral_id=rid, patient_id=pid, branch=branch, office_id=f["office_id"], ordering_practitioner=signer, following_practitioner=following(docs, doctors), received_at=at, via=via, reason=order and said(order["text"], "why") or found_, disciplines=[x for x in LINES if x in services],
            ordered_start=order and order["read"]["start_date"], home_on=f["home_on"], asked_start=f["asked_start"], asked_by=f["asked_by"], payer_id=f["payer_id"], rep=offices.get(f["office_id"], {}).get("rep"), made_up=True))
        return dict(same=False, patient=pid, referral=rid, branch=branch, name=f"{f['first']} {f['last']}", new=new, more=bool(open_), documents=len(docs), pages=len(pages))

def words_of(v): return "; ".join(dict.fromkeys(str(x.get("words") or x.get("is")).rstrip(".") if isinstance(x, dict) else str(x) for x in v)) if isinstance(v, (list, tuple)) and v else v if isinstance(v, str) else None
def following(docs, doctors):
    """Who agreed to follow the patient, when a page names one. A blank line on the form is nobody."""
    names = [(k, v["name"]) for k, v in doctors.items()]
    for d in docs:
        if (f := d["read"].get("follows")) and (k := named(str(f), names)): return k
def age(born, now): b, t = day(born), day(now); return t.year - b.year - ((t.month, t.day) < (b.month, b.day))
def name_of(c, pid): b = store.get(c, "patients", pid) or {}; return f"{b.get('first', '')} {b.get('last', '')}".strip()
def waiting(b): return not b.get("decision")

# ---- who can go ----
def openings(k, typed_by, branch, disciplines, days):
    """Who could make the first visit on each of these days: [{staff_id, name, role, skills, languages, towns, day, visits, patients, license}].
    license is "" when it's good that day. When it isn't it says why, and they can't be sent.
    The desk isn't shown staff records or anyone's schedule, so this reads them for it and hands back only what choosing takes."""
    lead = next((LEAD[x] for x in ("SN", "PT", "ST", "OT") if x in (disciplines or ())), "RN")
    with db.as_person(k.s, OWN, typed_by) as c:
        folk = [r for r in store.find(c, "staff", role=lead) if r["body"]["branch"] == branch]; ids = [r["key"] for r in folk]; days = [d.isoformat() for d in days]
        off = {(r["body"]["staff_id"], d) for r in store.find(c, "time-off") for d in days if r["body"].get("staff_id") in ids and r["body"]["from"] <= d <= (r["body"].get("to") or r["body"]["from"])}
        gone = {r["person_id"] for r in c.execute("select person_id from person where not active and person_id = any(%s)", (ids,))}
        held = {}
        for r in store.find(c, "credentials"):
            if r["body"].get("credential") == LICENSE[lead] and r["body"].get("staff_id") in ids: held.setdefault(r["body"]["staff_id"], []).append(r["body"])
        busy = {}; seen = {}
        for r in c.execute("select record_key, patient_id p, merged(body order by known_at, part_id) b from part where source = 'visits' and day >= %s and record_key in (select record_key from part where source = 'visits' and body->>'staff_id' = any(%s) and day >= %s) group by 1, 2", ((day(days[0]) - timedelta(14)).isoformat(), ids, (day(days[0]) - timedelta(14)).isoformat())):
            b = r["b"]; busy[(b.get("staff_id"), b.get("date"))] = busy.get((b.get("staff_id"), b.get("date")), 0) + (b.get("status") != "missed"); seen.setdefault(b.get("staff_id"), set()).add(r["p"])
    def license(s, d):
        x = max(held.get(s, ()), key=lambda y: y.get("expires") or "", default=None)
        return "there's no license on file" if not x else "the license on file isn't clear" if x.get("result") != "Clear" else "" if (x.get("expires") or "") >= d else f"the license on file {'ran' if x['expires'] < days[0] else 'runs'} out {day(x['expires']):%b} {day(x['expires']).day}"
    return [dict(staff_id=r["key"], license=license(r["key"], d), name=f"{r['body']['first']} {r['body']['last']}", role=lead, skills=[x for x in (r["body"].get("skills") or "").split("; ") if x], languages=r["body"].get("languages") or "", town=r["body"].get("territory") or "", day=d, visits=busy.get((r["key"], d), 0), patients=len(seen.get(r["key"], ()))) for d in days for r in folk if (r["key"], d) not in off and r["key"] not in gone]

def room(c, branch, on):
    """The branch's own list of openings for that week, by discipline, with how many referrals it said yes to since. Empty when no list covers the day."""
    monday = (day(on) - timedelta(day(on).weekday())).isoformat(); yes = [r["body"].get("disciplines") or [] for r in store.find(c, "referrals", branch=branch) if r["body"].get("decision") == "Accepted" and monday <= r["body"]["decided_at"][:10]]
    return {r["body"]["discipline"]: dict(open=r["body"]["openings_for_new_patients"], taken=sum(r["body"]["discipline"] in y for y in yes), booked=r["body"]["booked_visits"], week=monday) for r in store.find(c, "open-capacity", branch=branch, week_of=monday)}

def first_visits(k, typed_by, pids):
    """{patient: the day, the clinician and where the first visit stands}. The desk may know this much of the schedule and no more."""
    out = {}
    with db.as_person(k.s, OWN, typed_by) as c:
        rows = sorted((r["body"] for r in c.execute("select merged(body order by known_at, part_id) body from part where source = 'visits' and patient_id = any(%s) group by record_key", (list(pids),)) if r["body"].get("visit_type") in ("SOC", "NOT_ADMITTED")), key=lambda b: (b["status"] != "missed", b["date"]))
        folk = {r["person_id"]: r for r in c.execute("select person_id, name, role from person where person_id = any(%s)", ([b.get("staff_id") for b in rows],))}
    for b in rows: x = folk.get(b.get("staff_id")) or {}; out[b["patient_id"]] = dict(visit_id=b.get("visit_id"), date=b["date"], status=b["status"], start=b.get("start"), staff_id=b.get("staff_id"), name=x.get("name") or "Someone who has left", role=x.get("role") or b.get("role") or "")          # the latest one that wasn't missed wins
    return out

def admission(k, typed_by, rid):
    """What the clinician decided at the first visit. The desk isn't shown clinical findings, only whether the patient was admitted."""
    with db.as_person(k.s, OWN, typed_by) as c: b = store.get(c, "fact", f"fact-{rid}-admission"); return b and dict(says=b["says"], author=b["author"], written_at=b["written_at"])

# ---- yes, no and what follows. c is a connection from k.seen(), so the database checks the person ----
def _held(c, rid):
    c.execute("select pg_advisory_xact_lock(hashtext(%s))", (rid,)); b = store.get(c, "referrals", rid)
    if not b: raise Gone("That referral isn't here.")
    return b, c.execute("select now_at from agency_clock").fetchone()["now_at"]

def make_visit(k, c, me, typed_by, rid, b, slot, now):
    """Puts the first visit on the schedule, after checking the clinician is still open that day."""
    staff, _, on = slot.partition("|")
    try: d = day(on)
    except ValueError: raise Gone("Choose who goes first, and the day.", "day") from None
    if d < now.date(): raise Gone("That day has passed. Choose another one.", "day")
    pid = b["patient_id"]; was = first_visits(k, typed_by, [pid]).get(pid)
    if was and was["status"] != "missed": raise Gone(f"The first visit is already on the schedule for {d:%B} {d.day}." if was["date"] == d.isoformat() else "The first visit is already on the schedule.")
    who_ = next((o for o in openings(k, typed_by, b["branch"], b.get("disciplines"), [d]) if o["staff_id"] == staff), None)
    if not who_: raise Gone("That clinician isn't open that day any more, so nothing was saved. Choose another one.")
    if who_["license"]: raise Gone(f"{who_['name']} can't be sent: {who_['license']}. Nothing was saved. Choose another one.")
    vid = f"{pid}-V01" if not was else store.new_key("visit", pid)
    store.put(c, "visits", vid, dict(visit_id=vid, patient_id=pid, episode=1, day=1, visit_type="SOC", also=[], discipline={r: x for x, r in LEAD.items()}[who_["role"]], role=who_["role"], staff_id=staff, date=d.isoformat(), status="scheduled", made_up=True), pid, b["branch"], why="The first visit was made")
    c.execute("select join_team(%s, %s)", (staff, pid)); return vid

def send_first(k, c, me, typed_by, rid, slot):
    """The first visit, for a referral that was accepted before anyone was found to go."""
    b, now = _held(c, rid)
    if b.get("decision") != "Accepted": raise Gone("Accept the referral first.")
    vid = make_visit(k, c, me, typed_by, rid, b, slot, now); store.put(c, "referrals", rid, dict(first_visit_id=vid), b["patient_id"], b["branch"], why="The first visit was made"); return vid

def accept(k, c, me, typed_by, rid, slot=None):
    """Yes. An open gap never stops it (HH-698). slot is 'staff|day', or None when someone else finds the clinician."""
    b, now = _held(c, rid)
    if b.get("decision"): raise Gone("That referral is already accepted." if b["decision"].startswith("Accepted") else "Somebody has already said no to this one, so nothing was saved.")
    vid = make_visit(k, c, me, typed_by, rid, b, slot, now) if slot else None
    store.put(c, "referrals", rid, dict(decision="Accepted", decided_at=now.isoformat(timespec="minutes"), decided_by=me, decline_reason="", **({"first_visit_id": vid} if vid else {})), b["patient_id"], b["branch"], why="Accepted the referral")
    medicines.from_packet(k.s, b["patient_id"], typed_by); return vid

REASONS = ["Doesn't need skilled care now", "Needs more hours than we give", "Leaves home without trouble", "Has another agency already", "Nobody is open there this week", "Nobody here has the skill it takes", "Outside the area we serve",
           "The plan is out of network", "They chose another agency", "The patient said no", "Something else"]          # the agency's policy asks the same four things every time: needs, caseload, staffing and staff skills

def decline(c, me, rid, reason, more=""):
    """No, with the reason. It isn't finished until the office has been told (HH-701)."""
    b, now = _held(c, rid)
    if b.get("decision"): raise Gone("Somebody has already decided this one.")
    if reason not in REASONS or reason == REASONS[-1] and not more.strip(): raise Gone("Write down the reason. Every no keeps one.", "reason")
    store.put(c, "referrals", rid, dict(decision="Declined", decided_at=now.isoformat(timespec="minutes"), decided_by=me, decline_reason=more.strip() if reason == REASONS[-1] else reason, decline_words=more.strip() or None), b["patient_id"], b["branch"], why="Declined the referral")
    store.put(c, "patients", b["patient_id"], {"status": TURNED_AWAY}, b["patient_id"], b["branch"])

HOW = ["Phone", "Fax", "Referral platform", "Secure email"]
def tell_office(c, me, rid, how, who_, said_=""):
    b, now = _held(c, rid)
    if not b.get("decision"): raise Gone("Nobody has decided this one yet, so there's nothing to tell the office.")
    if b.get("office_told_at"): raise Gone("Somebody already wrote down that the office was told.")
    if how not in HOW or not who_.strip(): raise Gone("Say how the office was told, and who heard it.")
    store.put(c, "referrals", rid, dict(office_told_at=now.isoformat(timespec="minutes"), office_told_how=how, office_told_who=who_.strip()[:80], office_told_by=me, office_told_words=said_.strip()[:400] or None), b["patient_id"], b["branch"], why="Told the office")
def told_late(b):
    """The office hears the same day. True when it didn't, or when nobody wrote it down and the day is over."""
    return bool(b.get("office_told_at")) and moment(b["office_told_at"]) > day_end(b.get("closed_at") or b["decided_at"])

def not_admitted(c, me, rid, reason):
    """The clinician saw the patient and didn't admit. Intake closes the referral with what the clinician wrote. The office heard a yes, so it has to hear this too."""
    b, now = _held(c, rid)
    if b.get("decision") != "Accepted": raise Gone("Only an accepted referral can be closed this way.")
    store.put(c, "referrals", rid, dict(decision="Accepted, not admitted", decline_reason=reason, closed_at=now.isoformat(timespec="minutes"), closed_by=me, **dict.fromkeys(("office_told_at", "office_told_how", "office_told_who", "office_told_by"))), b["patient_id"], b["branch"], why="Closed the referral as not admitted")
    store.put(c, "patients", b["patient_id"], {"status": NOT_ADMITTED}, b["patient_id"], b["branch"])

def team(c, branch):
    """The people at this branch a referral can be handed to."""
    return c.execute("select person_id, name, role from person where kind = 'person' and active and role = any(%s) and (branch = %s or role = 'Director of nursing') order by role, name", (["Intake nurse", "Intake coordinator", "Patient care manager", "Branch manager", "Director of nursing"], branch)).fetchall()

def on_page(b): t = b.get("follow_up_at") or ""; return dict(owner=b.get("owner"), on=t[:10], at=t[11:16], why=b.get("waiting_reason"))          # what the progress form shows, by the name of each box
def progress(c, me, rid, f, seen=None):
    """What's been done so far on a referral nobody has decided, and who has it next. A box that's emptied is emptied here too."""
    b, now = _held(c, rid); new = {}; f = {k: v for k, v in f.items()}
    if b.get("decision"): raise Gone("Somebody has already decided this one.")
    f, late = drafts.touched(seen, on_page(b), f)
    if late: raise Gone("Somebody else changed this after you opened the page, and theirs is newer. Look at it, then save yours again if it's right.", late)
    if "owner" in f:
        if f["owner"] and f["owner"] != b.get("owner") and f["owner"] not in {p["person_id"] for p in team(c, b["branch"])}: raise Gone("Choose someone at this branch.")
        new["owner"] = f["owner"] or None
    if f.get("at") and not f.get("on"): raise Gone("Choose the day to follow up too.", "on")
    if "on" in f and not f["on"]: new["follow_up_at"] = None
    if f.get("on"):
        try: t = datetime.fromisoformat(f"{f['on']}T{f.get('at') or '09:00'}")
        except ValueError: raise Gone("That follow-up time isn't on the calendar.") from None
        new["follow_up_at"] = t.isoformat(timespec="minutes")
        if t < now and new["follow_up_at"] != b.get("follow_up_at"): raise Gone("That follow-up time has passed. Choose a later one.", "on")
    if "why" in f: new["waiting_reason"] = f["why"].strip()[:200] or None
    if f.get("contact") and not b.get("contact_verified_at"): new.update(contact_verified_at=now.isoformat(timespec="minutes"), contact_verified_by=me)
    new = {x: v for x, v in new.items() if (b.get(x) or None) != v}
    if new: store.put(c, "referrals", rid, new, b["patient_id"], b["branch"], why="Saved progress on the referral")
    return new

# ---- registration ----
ASKED = [("first", "First name"), ("last", "Last name"), ("birth_date", "Birth date"), ("language", "Preferred language"), ("phone", "Phone"), ("phone_kind", "Kind of phone"), ("address", "Address"), ("lives", "Who they live with"), ("helper", "Helper"), ("helper_name", "Helper's name"), ("helper_phone", "Helper's phone"),
         ("payer_id", "Insurance"), ("member_number", "Member number"), ("allergies", "Allergies"), ("home_hazards", "What to know about the home"), ("advance_directive", "Advance directive"), ("texting", "What the patient said about texts")]
LISTS = dict(language=["English", "Spanish", "Vietnamese"], phone_kind=["Mobile", "Landline", "Family member's mobile"], advance_directive=["On file", "Offered and declined"], texting=["Yes", "No"]); LONG = 600          # the most one answer can hold
MUST = ("first", "last", "birth_date", "phone", "address", "language", "payer_id")          # registration isn't finished without these

def steps_left(c, pid, what):
    """The agency's own steps on this patient's referrals that hold this and aren't done (HH-728)."""
    from .engine import own
    return [b for r in store.find(c, "referrals", pid) for b in own.read(c, r["key"]).values() if b["holds"] == what and b["state"] not in own.SHUT]
def register(c, pid, f, finish=False, me=None, seen=None):
    """Saves what changed, and nothing else. What the packet already said stays, so nobody types it twice (HH-695)."""
    b = store.get(c, "patients", pid)
    if not b: raise Gone("That patient isn't here.")
    now = c.execute("select now_at from agency_clock").fetchone()["now_at"]; f = {k: v.replace("\r\n", "\n").strip() if k != "address" else " ".join(v.split()) for k, v in f.items() if k in dict(ASKED)}; f, late = drafts.touched(seen, b, f)
    if late: raise Gone(f"{dict(ASKED)[late]} changed after you opened this page, and it's newer. Look at it, then save yours again if it's right.", late)
    if f.get("birth_date"):
        if (days_in(f["birth_date"]) or ["9999"])[0] > now.date().isoformat(): raise Gone("That birth date isn't a day on the calendar yet.", "birth_date")
        f["birth_date"] = days_in(f["birth_date"])[0]
    if any(k in f and not f[k] for k in ("first", "last", "birth_date")): raise Gone("A patient needs a name and a birth date.")
    new = {k: v or None for k, v in f.items() if (v or None) != ((b.get(k) or "").strip() or None)}
    if any(v and len(v) > LONG for v in new.values()): raise Gone(f"One answer is too long. Each one can hold up to {LONG} letters.")
    if bad := next((k for k, v in new.items() if v and (k in LISTS and v not in LISTS[k] or k == "payer_id" and not store.get(c, "payers", v))), None): raise Gone(f"Choose one from the list for {dict(ASKED)[bad].lower()}.")
    if "texting" in new and b.get("texting") == "Asked to stop": raise Gone("They asked us to stop texting. Only they can turn it back on.")
    if "birth_date" in new: new["age"] = age(new["birth_date"], now)
    if new.get("language"): new["needs_interpreter"] = new["language"] != "English"
    if finish:
        blank = [dict(ASKED)[k].lower() for k in MUST if not {**b, **new}.get(k)]
        if blank: raise Gone("Still needed before this is finished: " + ", ".join(blank) + ". Nothing was saved.")
        if left := [b["name"] for b in steps_left(c, pid, "registration")]: raise Gone("A step of ours holds this, and it isn't done yet: " + ", ".join(left) + ". Nothing was saved.")
        if not b.get("registered_at"): new.update(registered_at=now.isoformat(timespec="minutes"), registered_by=me)
    if new: store.put(c, "patients", pid, new, pid, b["branch"], why="Registration")
    return new

def check_plan(c, me, pid, active, other_agency, hospice):
    """What the plan's own line said, typed in by the person who asked. FAITH doesn't ask the plan: that line isn't connected."""
    b = store.get(c, "patients", pid)
    if not b: raise Gone("That patient isn't here.")
    if not b.get("payer_id"): raise Gone("Write down the insurance first.")
    if not all(v in ("yes", "no") for v in (active, other_agency, hospice)): raise Gone("Answer all three questions.")
    now = c.execute("select now_at from agency_clock").fetchone()["now_at"]
    store.put(c, "eligibility-checks", store.new_key("eligibility", pid), dict(patient_id=pid, payer_id=b["payer_id"], checked_at=now.isoformat(timespec="minutes"), why="Referral", active=active == "yes", other_agency_open=other_agency == "yes", hospice=hospice == "yes", checked_by=me), pid, b["branch"], why="Checked the coverage")

HEARS = {"Nothing yet": [], "Visit times only": ["visits"], "Visit times and how it's going": ["visits", "how it's going"], "Everything the patient hears": ["everything"]}          # what each choice opens. The line, the family pages and the database's own rules read this list
def scope_words(l): return next((w for w, x in HEARS.items() if x and x == list(l or [])), None)
def helper(c, me, pid, name, tie, phone, scope, asked):
    """The person who helps, and what the patient says they may hear."""
    b = store.get(c, "patients", pid); now = c.execute("select now_at from agency_clock").fetchone()["now_at"].isoformat(timespec="minutes")
    if not b: raise Gone("That patient isn't here.")
    if not name.strip() or not tie.strip(): raise Gone("Write down who the helper is, and how they know the patient.")
    if scope != "Nothing yet" and not asked: raise Gone("Only the patient can say what a helper may hear. Ask first, then check the box.")
    store.put(c, "patients", pid, {k: v for k, v in dict(helper=tie.strip()[:40], helper_name=name.strip()[:80], helper_phone=phone.strip()[:30] or None).items() if v != b.get(k)}, pid, b["branch"], why="Registration")
    return store.put(c, "contact", f"contact-{pid}-helper", dict(contact_id=f"contact-{pid}-helper", reaches=f"{name.strip()[:80]}, {tie.strip()[:40].lower()}", number=phone.strip()[:30] or None, came_from=f"Registration, {now}", confirmed_at=now if asked else None, may_hear_about=HEARS[scope], state="on" if scope != "Nothing yet" else "not asked"), pid, b["branch"], why="What a helper may hear")

# ---- the first visit, held against the referral ----
FOUND = [("priority", "Patient's priority", "stated"), ("mobility", "Observed mobility", "observed"), ("evidence", "Evidence source", "observed"), ("help", "Help available at home", "stated"), ("medicines", "Medicines in the home", "observed"), ("home", "What the home is like", "observed")]
EVIDENCE = ["Seen by the clinician", "The patient said it", "The helper said it", "Read in the packet"]

def findings(c, pid, rid):
    """{field: the fact, with how many times it's been written}. Every earlier version is still there."""
    return {r["key"].removeprefix(f"fact-{rid}-"): r["body"] for r in store.find(c, "fact", pid) if r["key"].startswith(f"fact-{rid}-")}

def found(c, me, rid, said_, visit=None):
    """Saves what the clinician found. Only what changed is written, each as its own fact with who wrote it and when."""
    b, now = _held(c, rid); at = now.isoformat(timespec="minutes"); was = findings(c, b["patient_id"], rid); n = 0; kinds = {k: kind for k, _, kind in FOUND}
    if next((x for x, w in said_.items() if x in kinds and not w.strip() and was.get(x)), None): raise Gone("What's written can't be taken back to blank. Write what's right instead. The earlier words stay on file.")
    for key, words_ in said_.items():
        words_ = words_.replace("\r\n", "\n").strip()[:LONG]
        if not words_ or key not in kinds and key != "admission" or was.get(key, {}).get("says") == words_: continue
        k = f"fact-{rid}-{key}"; n += 1
        store.put(c, "fact", k, dict(fact_id=k, about=b["patient_id"], says=words_, kind=kinds.get(key, "verified"), source=f"First visit, {visit or rid}", author=me, happened_at=at, written_at=at, arrived_at=at, status="Verified", context=rid, made_by="A person", proof=said_.get("evidence") or was.get("evidence", {}).get("says")), b["patient_id"], b["branch"], why="First visit findings")
    return n

def decide_admission(c, me, rid, admit, why, visit=None):
    """The clinician's own decision, kept apart from the referral's yes. Intake closes the referral when it's a no."""
    if admit not in ("yes", "no"): raise Gone("Choose whether you're admitting.", "admit")
    if admit == "no" and not why.strip(): raise Gone("Write down why you aren't admitting. Every no keeps its reason.", "why")
    if not findings(c, _held(c, rid)[0]["patient_id"], rid): raise Gone("Save what you found first.")
    return found(c, me, rid, dict(admission="Admitted" if admit == "yes" else "Not admitted: " + why.strip()), visit)
