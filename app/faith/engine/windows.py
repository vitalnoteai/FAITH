"""Every date window for every patient (HH-655, HH-656, HH-657): what started the clock, the last moment on time, and where it stands.

It covers the eight points where Medicare wants an assessment or a record, and every other visit's own rule. Each limit comes from
the rule library in the version in force on the day the clock started, and rules/dates.py does the counting. No AI runs here.

One row for each thing that starts a clock. The words for where it stands:
    open          the clock is running. When the first day hasn't come yet, opens_on says when it does
    due soon      not done, and it's due today or tomorrow
    overdue       the limit passed and nothing in the record shows it was done
    done on time, done late
    closed        no longer needed, and why says what ended it
    can't tell    the record or the library doesn't settle it. choices holds the answers and FAITH marks none

A close call carries choices. pick is the one the rule points to, and confirm stays true until the record shows a person decided:
the next visit or note settles it, or a clinician picks. settles says which record holds the answer, in its confirmed field, and what to
write in front of it. The last answer given counts, so a person can change their mind. The clocks follow it.

asks is a question about how the agency works and not about this patient. One answer settles it for everyone, so a list of work shows the
question once, with how many patients wait on it, and never a line for each of them.

When only the day is known, hours are counted from that day and end with the last day they could reach."""
import re
from collections import defaultdict
from datetime import date, timedelta
from types import SimpleNamespace as Box
from . import works
from ..rules.dates import add, day, day_end, moment, episode_day
from ..rules.library import NoRule
from ..words import clock_time, VISIT, DISCIPLINE, short_day

SKILLED, THERAPY = ("SN", "PT", "OT", "ST"), ("PT", "OT", "ST")
ROUTINE = {"SN": ("NURSE", ["RN", "LPN"]), "PT": ("THERAPY", ["PT", "PTA"]), "OT": ("THERAPY", ["OT", "COTA"]), "ST": ("THERAPY", ["ST"]), "AIDE": ("AIDE", ["AIDE"]), "MSW": ("MSW", ["MSW"])}
ASKS = dict(calendar="Do the agency's ordered weeks run Sunday to Saturday, or from the day care started?", oversight="How often does someone have to check on an assistant's work?", photo="Where does the agency keep wound photos?", week="When a discipline starts partway through a week, does that week count in full?")
HELPERS = {"LPN": ("a practical nurse", "RN"), "PTA": ("a physical therapy assistant", "PT"), "COTA": ("an occupational therapy assistant", "OT")}
FACE = ("Visit note from the ordering office", "Hospital doctor note")
WORDS = {"SN": "nurs", "PT": "physical|therapy visit", "OT": "occupational|therapy visit", "ST": "speech|therapy visit", "AIDE": "aide", "MSW": "social"}
WOUND = re.compile(r"\b(wound|ulcer|incision)\b[^,;]*\bcm\b", re.I)
SKIN = re.compile(r"^Skin: (.*)", re.M)
CHANGE = re.compile(r"Major change: ([^.\n]+)")
CERTIFIED = re.compile(r"ertification (\d{4}-\d\d-\d\d) to")
AS_NEEDED = re.compile(r"up to (\w+) as-needed visits?(?: for ([^.;\n]+))?")
START_ON = re.compile(r"[Ss]tart on (\d{4}-\d\d-\d\d)")
NUMBER = {w: n for n, w in enumerate("zero one two three four five six seven eight nine ten".split())}

STAY = ("Not a transfer. Visits carry on", "A transfer. Open the transfer record")
LEFT = ("Transfer, not discharged. The patient is expected back, or nobody is sure", "Transfer, discharged. The patient isn't expected back")
BOTH = ("One visit is both the resumption and the recertification", "Two visits: resume now, and recertify in its own window")
AGAIN = ("A new start of care", "Resume the old care")

PART = ("Count it in full and write up what's short", "Count from the first visit, so nothing is short")
COVER = ("The order is somewhere else. Add it", "Ask the doctor's office for an order", "Keep the visit off the claim")
LAST = ("It was written up without a last visit", "The patient didn't want a last visit", "It was missed, and nothing can make it now")

def said(rec, choices, first=""): return next((c for x in reversed(rec["confirmed"] or ()) for c in choices if x == first + c), None)
def shift(d, n): return add(d, n, "days").date()
def timed(v): return not isinstance(v, str) or "T" in v
def many(n, word): return f"{n} {word}" + ("" if n == 1 else "s")
def says(v):
    """A day, with the time when there is one."""
    if v is None: return ""
    if isinstance(v, str) and "T" not in v or not isinstance(v, str) and not hasattr(v, "hour"): return short_day(v)
    m = moment(v); return short_day(m.date()) if (m.hour, m.minute) == (23, 59) else f"{short_day(m.date())} at {clock_time(m)}"
def text(v): return v.isoformat(timespec="minutes") if hasattr(v, "hour") else str(v) if v else None
def gap(due, then):
    """How late, in words. A limit that ends with the day is late by days."""
    if (due.hour, due.minute) == (23, 59): return many((then.date() - due.date()).days, "day")
    d = then - due; h = d // timedelta(hours=1)
    return many(d.days, "day") if d.days else many(h, "hour") if h else many(max(d // timedelta(minutes=1), 1), "minute")
def on(v): return day(v["date"])
def kinds(v): return {v["visit_type"], *(v["also"] or ())}
def src(*recs): return [[r.source, r.key] for r in recs if r is not None]

def summary_for(doc, discharged, through, next_start=None):
    """Only this agency's transmission for this episode can settle its clock.

    Older agency records use the dated summary as the send record. Without a
    discharge key, don't borrow one from a later stretch of care.
    """
    if doc.get("kind") != "Discharge summary" or doc.get("transmitted") is False:
        return False
    sent = doc.get("dated")
    if not sent or not discharged <= sent <= through:
        return False
    if doc.get("discharged"):
        return doc["discharged"] == discharged
    return not next_start or sent < next_start

def documented_call(after, through):
    """The actual call date, never the date of an office visit or an appointment."""
    if not after or not (called := after.get("follow_up_call")):
        return None
    if after["discharged"] <= called <= min(through, after.get("watch_ends") or through):
        return called

NEVER_BILLED = ("AIDE_SUP", "NOT_ADMITTED")          # a visit to check on an aide, and one where nobody was admitted
def unbilled(p, b):
    """Every 30 days of care that's over with a visit in it and no claim on file: [(start of care, first day, last day, visits)]. The last stretch ends the day the care does."""
    out = []; claims = p.all("claims"); on_one = {i for c in claims for i in c["visit_ids"] or ()}
    for ep in b.eps:
        end = min((x for x in (ep.end, ep.next and shift(ep.next, -1)) if x), default=None); first = ep.soc
        while first < p.today and not (end and first > end):
            last = min(shift(first, 29), end or shift(first, 29)); vs = [v for v in b.done if text(first) <= v["date"] <= text(last) and v["visit_type"] not in NEVER_BILLED and v.key not in on_one]
            if last < p.today and vs and not any(c["from"] <= text(last) and c["to"] >= text(first) for c in claims): out.append((ep.soc, first, last, vs))
            first = shift(first, 30)
    return out

def unsigned(p, ids):
    """Visits whose note isn't signed: [(visit, note or None)]. A dated statement from the writer that the note is theirs counts, whenever they sign it."""
    notes = {}
    for d in sorted(p.all("documents"), key=lambda d: d["known_at"] or ""):
        if d["visit_id"] and (d["kind"] or "").startswith("Visit note"): notes[d["visit_id"]] = d
    return [(v, notes.get(i)) for i in ids if (v := p.get("visits", i)) and not (notes.get(i) and (notes[i]["signed_at"] or notes[i]["attested"]))]
def visit_words(v): return f"{VISIT.get(v['visit_type'], 'visit').lower() if v['visit_type'] else 'visit'} of {short_day(v['date'])}"

class Book:
    """One patient's records, sorted the way the clocks need them, and the rows made so far."""
    def __init__(b, p, ag):
        b.p, b.rules, b.now, b.today, b.rows = p, ag.rules, p.now, p.today, []
        b.visits = sorted((v for v in p.all("visits") if v["date"]), key=lambda v: (v["date"], v["start"] or "", v.key))
        b.done = [v for v in b.visits if v["status"] == "done"]; b.papers = p.all("documents"); b.orders = sorted(p.all("orders"), key=lambda o: (o["taken"] or "", o.key))
        b.tests = sorted((a for a in p.all("assessments") if a["completed"]), key=lambda a: (a["completed"], a.key)); b.ref = p.one("referrals")
        b.manager = (b.orders[-1]["taken_by"] if b.orders else None) or (b.ref and b.ref["decided_by"])
        payer = p.info and ag.get("payers", p.info["payer_id"]); b.medicare = bool(payer and payer["kind"] == "Medicare")
        b.episodes(); b.hospital()

    # What the record holds
    def paper(b, *kind): return [d for d in b.papers if d["kind"] in kind]
    def tested(b, ep, *reasons): return [a for a in b.tests if a["reason"] in reasons and ep.soc <= day(a["completed"]) and (not ep.next or day(a["started"] or a["completed"]) < ep.next)]
    def rule(b, name, when):
        try: return b.rules.limit(name, when)
        except NoRule: return None
    def kind(b, code, when):
        """The visit's own rules: its name, who may do it and what happens when it's late."""
        try: r = b.rules.visit_type(code, when); return Box(name=r.name, who=r.data.get("who") or [], late=r.data.get("if_late"), missing="")
        except NoRule: return Box(name=VISIT.get(code, code), who=[], late=None, missing=" This visit's own rules aren't on file.")
    def due(b, name, start):
        r = b.rule(name, start)
        if not r: return None
        d = b.rules.due(name, start); return d if timed(start) or r.data["unit"] != "hours" else day_end(d)

    def episodes(b):
        """Each stretch of care starts with a start of care visit and runs until something ends it."""
        starts = [v for v in b.done if v["visit_type"] == "SOC"]; b.eps = []
        for i, v in enumerate(starts):
            nxt = on(starts[i + 1]) if i + 1 < len(starts) else None; mine = [x for x in b.visits if on(v) <= on(x) and (not nxt or on(x) < nxt)]
            b.eps.append(Box(soc=on(v), next=nxt, first=v, visits=mine, done=[x for x in mine if x["status"] == "done"], stays=[], end=None, why="", by=None))
        for ep in b.eps:
            r = b.rule("recertification", ep.soc); ep.rule = r and r.data; ep.plan = b.plan(ep)
            for v in ep.done:
                if v["visit_type"] == "DC": b.close(ep, on(v), "the patient was discharged", v)
            for r in b.p.all("after-discharge"):
                if ep.soc <= day(r["discharged"]) and (not ep.next or day(r["discharged"]) < ep.next): b.close(ep, day(r["discharged"]), "the patient was discharged", r)
        b.death = next((d for d in b.papers if (d["kind"] or "").startswith("Death")), None)
        if b.death and b.eps: b.close(b.eps[-1], day(b.death["dated"]), "the patient died", b.death)
    def close(b, ep, d, why, by):
        if ep.end is None or d < ep.end: ep.end, ep.why, ep.by = d, why, by
    def ended(b, ep): return f"{ep.why} {short_day(ep.end)}"
    def over(b, ep): return (ep.end, b.ended(ep)) if ep.end else None
    def plan(b, ep, but=None):
        """{discipline: [(first day of the week, visits ordered, the order)]}. Weeks run from the first day of the certification on the order. A later order replaces what it names from its own first day.
        but: one order to leave out, to see what stands without it."""
        out = defaultdict(list)
        for o in b.orders:
            if o is but or not o["frequencies"] or day(o["taken"]) < ep.soc or ep.next and day(o["taken"]) >= ep.next: continue
            m = CERTIFIED.search(o["text"] or ""); at = day(m[1] if m else o["taken"]); weeks = defaultdict(list)
            for f in o["frequencies"]: weeks[f["discipline"]] += [f["visits_a_week"]] * f["weeks"]
            for d, l in weeks.items(): out[d] = [w for w in out[d] if w[0] < at] + [(shift(at, 7 * i), n, o) for i, n in enumerate(l)]
        for x, o in b.extras(ep, but):          # a visit on top of the plan never moves the plan. It adds to the week it's wanted in
            l, by = out[x["discipline"]], day(x["by"]); i = next((i for i, w in enumerate(l) if w[0] <= by <= shift(w[0], 6)), None)
            if i is None: out[x["discipline"]] = sorted([*l, (day(o["taken"]), x["visits"], o)], key=lambda w: w[0])
            else: l[i] = (l[i][0], l[i][1] + x["visits"], l[i][2])
        return out
    def extras(b, ep, but=None): return [(x, o) for o in b.orders if o is not but and day(o["taken"]) >= ep.soc and not (ep.next and day(o["taken"]) >= ep.next) for x in o["extra"] or ()]
    def waits(b, ep, d, a, z):
        """Extra visits a doctor asked for by a day in this week that nobody has made or been given yet: the days they're wanted by."""
        return sorted(x["by"] for x, o in b.extras(ep) if x["discipline"] == d and a <= day(x["by"]) <= z and not any(v["discipline"] == d and v["status"] in ("done", "scheduled") and o["taken"] <= v["date"] <= x["by"] and (v["start"] or v["date"]) > text(o.first_known)[:len(v["start"] or v["date"])] for v in ep.visits))
    def last_ordered(b, ep, d):
        w = [x for x in ep.plan.get(d, ()) if x[1]]; return shift(w[-1][0], 6) if w else None
    def period(b, ep, d):
        """The recertification window and the last day of the period that holds this day, always from the first start of care."""
        r = ep.rule; n = (episode_day(ep.soc, d) - 1) // r["period_days"]; a = shift(ep.soc, n * r["period_days"])
        return Box(starts=a, first=shift(a, r["first_day"] - 1), last=shift(a, r["last_day"] - 1))

    def hospital(b):
        """Which stays count as a transfer: an inpatient for as long as the library says or longer, and not only for tests."""
        b.stays = []
        for r in sorted(b.p.all("hospital-stays"), key=lambda r: r["from"]):
            ep = next((e for e in reversed(b.eps) if e.soc <= day(r["from"])), None)
            if not ep or ep.end and ep.end < day(r["from"]): continue
            s = Box(rec=r, ep=ep, start=day(r["from"]), back=day(r["to"]) if r["to"] else None, knew=r["agency_learned"] or r["from"], rule=b.rule("transfer-stay", r["from"]), why="", over=False); s.counts = b.long_enough(s)
            s.record = next((a for a in b.tests if a["reason"] in (6, 7) and s.start <= day(a["completed"]) and not any(a is x.record for x in b.stays)), None)
            if s.counts is None and s.record: s.counts = True
            if s.counts and ep.rule:
                last = b.period(ep, s.start).last; s.over = (s.back or b.today) > last
                if s.over: b.close(ep, last, f"the patient was in the hospital past day {ep.rule['last_day']}, so that care ended", r)
            told = said(r, LEFT); s.gone = s.record["reason"] == 7 if s.record else told == LEFT[1] if told else r["expected_back"] is False
            if s.counts and s.gone: b.close(ep, s.start, "the patient went to the hospital and isn't expected back", r)
            b.stays.append(s); ep.stays.append(s)
    def long_enough(b, s):
        r = s.rule; kind = (s.rec["kind"] or "").lower(); told = said(s.rec, STAY)
        if told: s.why = "A clinician decided this stay"; return told == STAY[1]
        if not r: s.why = "No version of the rule covers that day"; return None
        if any(w in kind for w in r.data.get("not_counted") or ["observation"]): s.why = f"{s.rec['kind']}, however long,"; return False
        if re.search(r"\btests?\b", s.rec["why"] or "", re.I): s.why = "It may have been only for tests"; return None
        span = lambda v: (moment(v), moment(v) if timed(v) else day_end(v)); (a0, a1), (z0, z1) = span(s.rec["from"]), span(s.rec["to"]) if s.rec["to"] else (b.now, b.now); long = lambda t: add(t, r.data["amount"], r.data["unit"])
        if z0 >= long(a1): return True
        if s.rec["to"] and z1 < long(a0): s.why = f"A stay under {r.data['amount']} {r.data['unit']}"; return False
        s.why = "The record has the days and not the hours" if s.rec["to"] else f"It hasn't been {r.data['amount']} {r.data['unit']} for sure yet"; return None
    def held(b, ep, a, z):
        """The hospital stay that kept visits on hold for any part of these days."""
        for s in ep.stays:
            if s.counts and s.start <= z:
                back = next((on(v) for v in ep.done if s.back and on(v) >= s.back), None)
                if back is None or a <= back: return s

    # One row
    def row(b, key, limit, began, start, *, opened_by, name=None, code=None, point=None, due=0, opens=None, done=None, closed=None, state=None, who=None, owner=None, more="", based=(), choices=(), pick=None, confirm=False, late=None, did="it was done", why=None, settles=None, **extra):
        """began says what started the clock, in words that finish with a day. closed says what ended the need for it, or is
        (day, words), which counts only when that day came before the limit did."""
        r = b.rule(limit, start) if limit else None; k = b.kind(code, start) if code else None
        if due == 0: due = b.due(limit, start) if limit else None
        by = moment(done) if done else None; left = ""
        if isinstance(closed, tuple): closed = closed[1] if due is None or closed[0] <= due.date() else None
        if state is None:
            state = "can't tell" if due is None else ("done on time" if by <= due else "done late") if by else "closed" if closed else "overdue" if b.now > due else "due soon" if b.today >= shift(due, -1) else "open"
        if state in ("done late", "overdue") and due: left = gap(due, by or b.now)
        if not why:
            n = r and r.data.get("amount"); length = "it's due " + ("the same day" if n == 0 else says(due)) if not n else f"{n} {r.data['unit'] if n != 1 else r.data['unit'].rstrip('s')} {'ends' if n == 1 else 'end'} {says(due)}"
            tail = f"{did} {says(done)}" if done else closed if state == "closed" else "nothing shows it was done" if state == "overdue" else "it isn't done yet"
            why = f"{began}. No version of the rule covers that day, so FAITH can't tell when it's due." if limit and due is None else f"{began}, so {length}, and {tail}."
        b.rows.append((f"{b.p.id}:{key}", dict(limit=limit or "", visit_type=code, point=point, name=name or (k.name if k else r.name), opened_by=opened_by, opened_at=text(start), opens_on=text(opens), due=text(due), done_at=text(done), state=state, late_by=left,
            who=who if who is not None else (r and r.data.get("who")) or (k.who if k else []), owner=owner or "", if_late=late or (k and k.late) or (r.says if r else ""), why=why + (" " + more if more else "") + (k.missing if k else ""), based_on=src(*based), choices=list(choices), pick=pick, confirm=confirm, settles=[settles[0].source, settles[0].key, settles[1]] if settles and choices else None, **extra)))

    # The eight points
    def first_visit(b):
        r = b.ref
        if not r or not r["received_at"]: return
        got, home, ordered = r["received_at"], r["home_on"], r["ordered_start"]
        start, began = got, f"Referred {says(got)}"
        if home and moment(home) > moment(got): start, began = home, f"Referred {says(got)} and home {says(home)}"
        # A routine visit or an assessment from a prior day cannot close this clock.
        initial = [v for v in b.visits if v["visit_type"] in ("SOC", "NOT_ADMITTED") and on(v) >= day(start)]
        v = next((v for v in initial if v["status"] == "done" and v["start"]), None)
        next_up = next((x for x in initial if x["status"] == "scheduled"), None); extra = {}
        if ordered: extra = dict(opens=day(ordered), due=day_end(ordered), why=f"Referred {says(got)}, and the order names {short_day(ordered)} as the first day, so that's the day it's due" + (f", and it was done {says(v['start'])}." if v else ".") + (" That was before the day the order names." if v and on(v) < day(ordered) else ""))
        if v and moment(v["start"]) < moment(start):
            # Same-day records may be out of sequence. A later admission must
            # never substitute for this recorded assessment.
            extra.update(time_conflict=True, more="The assessment time precedes the recorded referral or return home. Check both times.")
        no = "the referral was declined" if (r["decision"] or "").startswith("Declined") else None
        if no: extra.pop("why", None)
        b.row("first-visit", "first-visit", began, start, opened_by="Referral received", name="First visit", code="SOC", point="1", done=v and v["start"], closed=no, owner=(v or next_up or r)["staff_id"] or r["decided_by"], based=[r, v], did="the first visit was", **extra)

    def start_of_care(b, ep):
        v = ep.first; a = next(iter(b.tested(ep, 1)), None); t = ep.soc.isoformat(); began = f"Care started {short_day(ep.soc)}"
        b.row(f"full-assessment:{t}", "full-assessment", began, ep.soc, opened_by="Start of care visit", name="Full assessment finished", code="SOC", point="1", done=a and a["completed"], closed=b.over(ep), owner=(a or v)["staff_id"], based=[v, a])
        if b.medicare:
            n = [x for x in b.p.all("admission-notices") if x["start_of_care"] == t]; ok = next((x for x in n if x["reply"] in ("Accepted", None)), None)
            b.row(f"notice-of-admission:{t}", "notice-of-admission", began, ep.soc, opened_by="Start of care visit", name="Notice of admission", code="SOC", done=ok and (ok["answered"] or ok["sent"]), who=["Biller"], based=[v, *n], did="Medicare had it", more="" if ok or not n else f"It went {short_day(n[-1]['sent'])}, and Medicare hasn't answered." if n[-1]["reply"] == "Waiting" else f"The one sent {short_day(n[-1]['sent'])} came back: {n[-1]['reply']}.")
        f = b.rule("face-to-face", ep.soc)
        if not f: return b.row(f"face-to-face:{t}", "face-to-face", began, ep.soc, opened_by="Start of care visit", name="Face-to-face visit", code="SOC", based=[v])
        a, z = shift(ep.soc, -f.data["days_before"]), shift(ep.soc, f.data["days_after"]); d = [x for x in b.paper(*FACE) if x["dated"]]; good = [x for x in d if a <= day(x["dated"]) <= z]
        hit = max((x for x in good if day(x["dated"]) <= ep.soc), key=lambda x: x["dated"], default=None) or min(good, key=lambda x: x["dated"], default=None); miss = max(d, key=lambda x: x["dated"], default=None)
        out = "" if hit or not miss else f" The visit on file was {short_day(miss['dated'])}, " + (many((a - day(miss["dated"])).days, "day") + " before that window opened." if day(miss["dated"]) < a else "after it closed.")
        b.row(f"face-to-face:{t}", "face-to-face", began, ep.soc, opened_by="Start of care visit", name="Face-to-face visit", code="SOC", opens=a, due=day_end(z), done=hit and hit["dated"], based=[v, hit or miss], owner=b.ref and b.ref["decided_by"],
              why=f"{began}, so the visit has to fall between {short_day(a)} and {short_day(z)}, and " + (f"it was {short_day(hit['dated'])}." if hit else "none in the record does.") + out + " This checks the date. Whether it was about the reason for home health is a separate check.")

    def stay(b, s):
        r, ep, k = s.rec, s.ep, s.rec.key; mine = (r, ""); learned = f"The agency learned {short_day(s.knew)} of a hospital stay that began {short_day(s.start)}"; away = "The patient went to the hospital"
        if s.counts and said(r, STAY): b.row(f"hospital:{k}", "transfer-stay", learned, s.start, opened_by="Hospital stay", name="Is this stay a transfer?", code=None, due=None, state="closed", who=["RN", "PT", "OT", "ST"], owner=b.manager, based=[r], choices=STAY, pick=STAY[1], settles=mine, why=f"In the hospital {short_day(s.start)}. A clinician decided it's a transfer.")
        if not s.counts:
            seen = next((d for d in b.paper("Coordination note") if day(d["dated"]) >= s.start and "observation" in (d["text"] or "")), None) if s.counts is False else None
            what = f"{s.why}. FAITH can't tell if it counts as a transfer." + (f" If it does, a resumption visit is due by {says(b.due('resumption', r['to']))}." if s.back else "") if s.counts is None else f"{s.why} isn't a transfer. No transfer record and no resumption visit is due."
            return b.row(f"hospital:{k}", "transfer-stay", learned, s.start, opened_by="Hospital stay", name="Is this stay a transfer?", code=None, due=None, state="closed" if s.counts is False else "can't tell", who=["RN", "PT", "OT", "ST"], owner=b.manager, based=[r, seen], confirm=not (seen or said(r, STAY)), choices=STAY, pick=None if s.counts is None else STAY[0], settles=mine,
                why=f"In the hospital {short_day(s.start)}" + (f" to {short_day(s.back)}" if s.back else " and not home yet") + ". " + what + (f" The nurse wrote it up {short_day(seen['dated'])}." if seen else ""))
        a, told = s.record, said(r, LEFT); open_ = not a and r["expected_back"] is None; code, point = ("TRANSFER_DC", "7") if s.gone else ("TRANSFER", "6")
        b.row(f"transfer:{k}", "transfer-record", learned, s.knew, opened_by=away, code=code, point=point, done=a and a["completed"], owner=(a and a["staff_id"]) or b.manager, based=[r, a], confirm=open_ and not told, choices=LEFT if open_ else (), pick=(told or LEFT[0]) if open_ else None, settles=mine)
        d = next((d for d in b.paper("Transfer summary") if day(d["dated"]) >= s.start), None)
        b.row(f"transfer-summary:{k}", "transfer-summary", learned, s.knew, opened_by=away, name="Transfer summary to the facility", code=code, done=d and d["dated"], owner=b.manager, based=[r, d], did="it was sent")
        if not s.back: return
        home = f"Home {short_day(s.back)}"; w = b.period(ep, s.start) if ep.rule else None
        if s.over or s.gone:
            v = next((e.first for e in b.eps if e.soc >= s.back), None); told = said(r, AGAIN)
            odd = dict(state="can't tell") if told == AGAIN[1] and not v else {}
            return b.row(f"first-visit:{k}", "first-visit", home, r["to"], opened_by="Home after that care had ended", name="New start of care", code="SOC", point="1", done=v and v["start"], owner=(v or ep.first)["staff_id"], based=[r, v], choices=AGAIN, pick=told or AGAIN[0], confirm=not (v or told), settles=mine, **odd,
                more=("A clinician chose to resume the old care, and the rule says it can't be. The patient care manager has to settle it. " if odd else "") + (f"The stay ran past {short_day(w.last)}, day {ep.rule['last_day']} of the period, counted from the start on {short_day(ep.soc)}" if s.over else "The patient wasn't expected back, so the transfer closed the old care") + ". This is a new start of care and not a resumption.")
        nxt = next((x for x in ep.stays if x.start > s.start and x.counts), None); late = day(s.knew) > s.back; start = s.knew if late else r["to"]
        a = next((a for a in b.tested(ep, 3) if day(a["completed"]) >= s.back and (not nxt or day(a["completed"]) <= nxt.start)), None); o = next((o for o in b.orders if o["kind"] == "Resume care" and day(o["taken"]) >= s.start and START_ON.search(o["text"] or "")), None)
        named = o and START_ON.search(o["text"])[1]; extra = dict(opens=day(named), due=day_end(named), why=f"{home}, and the order names {short_day(named)} to resume, " + (f"and it was done {short_day(a['completed'])}." if a else "so that's the day it's due.")) if named else {}
        over = (nxt.start, f"the patient went to the hospital again {short_day(nxt.start)}") if nxt else b.over(ep); due = extra.get("due") or b.due("resumption", start); more, pick, told = "", None, said(r, BOTH)
        if w:
            days = f"{short_day(w.first)} to {short_day(w.last)}"; more = f"A return never moves the recertification. It stays {days}, counted from {short_day(ep.soc)}."; n = episode_day(w.starts, s.back)
            if w.first <= s.back <= w.last: pick = BOTH[0]; more = f"Home on day {n}, so one visit can be both the resumption and the recertification. " + more
            elif due and s.back < w.first <= due.date(): pick = BOTH[1]; more = f"Home on day {n}, before the window opens, so both are due. " + more
        settled = told or a and (a["serves_as_recertification"] or pick == BOTH[1])
        b.row(f"resumption:{k}", "resumption", f"{home}, and the agency learned {short_day(s.knew)}" if late else home, start, opened_by="Home from the hospital", code="ROC", point="3", done=a and a["completed"], closed=over, owner=(a or ep.first)["staff_id"], based=[r, a, o if named else None], choices=BOTH if pick else (), pick=pick and (told or pick), confirm=bool(pick and not settled), settles=mine, more=more, **extra)

    def recertify(b, ep):
        """One window for each period while care goes on. An assessment outside the window either comes late or doesn't count."""
        if not ep.rule: return b.row(f"recertification:{ep.soc}", "recertification", f"Care started {short_day(ep.soc)}", ep.soc, opened_by="Start of care", code="RECERT", point="4", based=[ep.first])
        tests = b.tested(ep, 4, 3); told = next((t for s in ep.stays for t in [said(s.rec, BOTH)] if t), None); stay = next((s.rec for s in reversed(ep.stays) if s.counts), None); left = [a for a in tests if a["reason"] == 4 or a["serves_as_recertification"]]; orders = [o for o in b.orders if o["kind"] == "Recertification" and ep.soc <= day(o["taken"]) and (not ep.next or day(o["taken"]) < ep.next)]; d = ep.soc
        while d <= b.today and (ep.end is None or d <= ep.end):
            w = b.period(ep, d); after = shift(w.first, ep.rule["period_days"]); a = next((a for a in left if w.first <= day(a["completed"]) <= w.last), None) or next((a for a in left if w.last < day(a["completed"]) < after), None); early = next((a for a in left if w.starts <= day(a["completed"]) < w.first), None) if not a else None
            left = [x for x in left if x is not a and x is not early]
            over = b.ended(ep) if ep.end and ep.end <= w.last else None; more = "The count is always from the first start of care, and a hospital stay never moves it."; extra = {}
            near = next((x for x in tests if x["reason"] == 3 and w.first <= day(x["completed"]) <= w.last), None) if not a else None
            if near and told: a, near = near if told == BOTH[0] else None, None
            if near and not over: extra = dict(state="can't tell", choices=BOTH, confirm=True, settles=(stay, "") if stay else None); more = f"The resumption visit on {short_day(near['completed'])} fell inside the window and doesn't say if it's also the recertification."
            if early: more = f"The one done {short_day(early['completed'])} came {many((w.first - day(early['completed'])).days, 'day')} before the window opened, so it doesn't count. " + more
            may = b.kind("RECERT", w.last).who
            if a and may and a["role"] and a["role"] not in may: more = f"It was done by {HELPERS.get(a['role'], ('someone in the role ' + a['role'],))[0]}, who may not do it, so someone who may has to do it. " + more
            n = f"day {episode_day(ep.soc, w.first)} is {short_day(w.first)} and day {episode_day(ep.soc, w.last)} is {short_day(w.last)}"; tail = f"it was done {short_day(a['completed'])}" if a else over if over else "nothing shows it was done in time" if b.today > w.last else "it isn't done yet"
            b.row(f"recertification:{w.last}", "recertification", "", ep.soc, opened_by="Start of care", code="RECERT", point="4", opens=w.first, due=day_end(w.last), done=a and a["completed"], closed=over, owner=(a or ep.first)["staff_id"], based=[ep.first, a or near or early], why=f"Care started {short_day(ep.soc)}, so {n}, and {tail}.", more=more, **extra)
            rule = b.rule("certification-period", w.starts)
            if rule and w.first <= b.today and (ep.end is None or ep.end >= w.first):
                by = shift(w.starts, rule.data["amount"] - 1); o = next((o for o in orders if day(o["taken"]) >= (w.starts if d == ep.soc else w.first)), None)
                if o: orders.remove(o)
                b.row(f"recertification-order:{w.last}", "certification-period", "", w.starts, opened_by="The recertification window opened", name="Recertification order", code="RECERT", opens=w.first, due=day_end(by), done=o and o["taken"], closed=over, who=["Patient care manager"], owner=(o and o["taken_by"]) or b.manager, based=[ep.first, o],
                      why=f"This period runs {short_day(w.starts)} to {short_day(w.last)}, so the order to go on is due by {short_day(by)}, and " + (f"it was taken {short_day(o['taken'])}." if o else f"{over}." if over else "there isn't one yet."))
            d = shift(w.last, 1)

    def major_change(b, ep):
        """A note that says major change starts the clock. So does a follow-up assessment nobody explained."""
        by_note = {v["note_id"]: v for v in ep.done if v["note_id"]}; tests = b.tested(ep, 5); when = {}
        for d in b.papers:
            m = CHANGE.search(d["text"] or "") if (d["kind"] or "").startswith("Visit note") else None
            if m and ep.soc <= day(d["dated"]) and (not ep.next or day(d["dated"]) < ep.next): when.setdefault(day(d["dated"]), (m[1], d))
        for a in tests:
            if not any(x <= day(a["completed"]) for x in when): when[day(a["started"])] = ("", a)
        for d, (what, rec) in sorted(when.items()):
            a = next((a for a in tests if day(a["completed"]) >= d), None); v = by_note.get(rec.key)
            if a: tests.remove(a)
            b.row(f"major-change:{d}", "major-change", f"A major change was found {short_day(d)}" + (f" ({what})" if what else ""), d, opened_by=f"Major change: {what}" if what else "Follow-up assessment started", code="FOLLOWUP", point="5", done=a and a["completed"], closed=b.over(ep), owner=(a or v or ep.first)["staff_id"], based=[rec, a])

    def death_and_discharge(b):
        if b.death:
            d = b.death["dated"]; a = next((a for a in b.tests if a["reason"] == 8), None)
            b.row("death", "death-record", f"The patient died {short_day(d)}", d, opened_by="Death at home", code="DEATH", point="8", done=a and a["completed"], owner=(a and a["staff_id"]) or b.manager, based=[b.death, a])
        for ep in b.eps:
            if ep.why != "the patient was discharged": continue
            t = ep.end.isoformat(); began = f"Discharged {short_day(t)}"; v = next((v for v in ep.done if v["visit_type"] == "DC"), None); a = next(iter(b.tested(ep, 9)), None); owner = (a or v or ep.first)["staff_id"]; after = next((r for r in b.p.all("after-discharge") if r["discharged"] == t), None)
            b.row(f"discharge:{t}", "discharge-assessment", began, t, opened_by="Care ended", code="DC", point="9", done=a and a["completed"], owner=owner, based=[ep.by, a])
            through = text(b.today)
            d = min((d for d in b.paper("Discharge summary") if summary_for(d, t, through, text(ep.next))),
                    key=lambda d: (d["dated"], d.key), default=None)
            called = documented_call(after, through)
            # A documentation deadline still runs when the feed lacks a receipt.
            # Keep both checks open without alleging the work was never done.
            b.row(f"discharge-summary:{t}", "discharge-summary", began, t, opened_by="Care ended",
                  name="Discharge summary to the doctor", code="DC", done=d and d["dated"], owner=owner,
                  based=[ep.by, d], did="it was sent", evidence="documented" if d else "unverified",
                  why=None if d else f"{began}. No transmission record is linked. Check the outgoing log before sending the summary.")
            b.row(f"call-after-discharge:{t}", "call-after-discharge", began, t, opened_by="Care ended",
                  name="Call after discharge", done=called, who=["RN", "LPN"], owner=owner,
                  based=[ep.by, after], did="the call was", evidence="documented" if called else "unverified",
                  why=None if called else f"{began}. No agency call record is linked. Check the call log for this discharge.")
    def send(b):
        code = {1: "SOC", 3: "ROC", 4: "RECERT", 5: "FOLLOWUP", 6: "TRANSFER", 7: "TRANSFER_DC", 8: "DEATH", 9: "DC"}
        for a in b.tests:
            ok = a["medicare_reply"] in ("Accepted", None); r = b.rule("send-assessment", a["completed"])
            b.row(f"send:{a.key}", "send-assessment", f"The assessment was finished {short_day(a['completed'])}", a["completed"], opened_by="Assessment finished", name="Send to Medicare: " + (a["reason_name"] or "assessment").lower(), code=code.get(a["reason"]), done=a["sent_to_medicare"] if ok else None, who=["Patient care manager"], owner=b.manager, based=[a], did="it was sent",
                  late=r and r.says, more="" if ok else f"It went {short_day(a['sent_to_medicare'])}, and Medicare hasn't answered." if a["medicare_reply"] == "Waiting" else f"Medicare's reply was {a['medicare_reply']}.")

    # Every other visit's own rule
    def evaluations(b, ep):
        for d, weeks in ep.plan.items():
            w = next((w for w in weeks if w[1]), None)
            if not w or d in ("SN", "AIDE") or d == ep.first["discipline"]: continue
            v = next((v for v in ep.done if v["discipline"] == d and v["role"] == d), None); due = shift(w[0], 6); s = b.held(ep, w[0], due) if not v else None; over = ep.end and ep.end <= due and b.ended(ep) or s and f"the patient went to the hospital {short_day(s.start)}" or None
            code = "MSW" if d == "MSW" else "EVAL"; who = DISCIPLINE[d]; tail = f"it was done {says(v['start'] or v['date'])}" if v else over or ("nothing shows it was done" if b.today > due else "it isn't done yet")
            b.row(f"evaluation:{d}:{w[0]}", "", "", w[2]["taken"], opened_by=f"Order for {who.lower()}", name="First social work visit" if d == "MSW" else f"{who} evaluation", code=code, opens=w[0], due=day_end(due), done=v and (v["start"] or v["date"]), closed=over or None, who=[d], owner=(v or {"staff_id": None})["staff_id"], based=[w[2], v],
                  why=f"The order starts {who.lower()} in the week of {short_day(w[0])}, so the first visit is due by {short_day(due)}, and {tail}.")

    def reassess(b, ep):
        """The clock starts over at each visit where the therapist treats the patient. A visit only to check on an aide isn't one, and an assistant's never is."""
        for t in THERAPY:
            mine = [v for v in ep.done if v["discipline"] == t and v["visit_type"] not in ("AIDE_SUP", "NOT_ADMITTED")]; seen = {}
            for v in mine:
                if v["role"] == t: seen[on(v)] = v
            days = sorted(seen); end = b.last_ordered(ep, t)
            for i, d in enumerate(days):
                v, n = seen[d], seen[days[i + 1]] if i + 1 < len(days) else None
                if not n and v["visit_type"] in ("DC", "DISC_DC"): continue
                due = b.due("therapy-reassessment", d); last = due.date() if due else b.today; loose = [x for x in mine if last < on(x) and (not n or on(x) < on(n))]; s = b.held(ep, last, on(n) if n else last); home = bool(s and not n and s.back); s = None if home else s
                over = None if loose or n and on(n) <= last else f"the patient was in the hospital from {short_day(s.start)}, and no visit was made between" if s else None if n else b.ended(ep) if ep.end else f"the ordered weeks ended {short_day(end)}" if end and end < b.today and not loose else None
                late = bool(n and over); name = DISCIPLINE[t].lower()
                b.row(f"therapy-reassessment:{t}:{d}", "therapy-reassessment", f"The {name} clock started over {short_day(d)}" if i else f"{DISCIPLINE[t]} first saw the patient {short_day(d)}", d, opened_by=f"{VISIT.get(v['visit_type'], 'Visit')} by the therapist", name=f"{DISCIPLINE[t]} reassessment", code="REASSESS", done=None if late else n and (n["start"] or n["date"]),
                      closed=over, who=[t], owner=(n or v)["staff_id"], based=[v, n, *loose[:3]], did="the therapist measured again", more=f"{many(len(loose), 'visit')} came after the limit and before a reassessment." if loose else "It came due during the hospital stay, so the next visit has to be the therapist's." if home else f"The therapist measured again {short_day(on(n))}, at the first visit back." if late else "")

    def aide(b, ep):
        """While aide visits go on, someone checks the aide. A hospital stay stops the clock, and it starts again with the first aide visit after."""
        aide = sorted({on(v) for v in ep.done if v["role"] == "AIDE"}); checks = {}
        for v in ep.done:
            if "AIDE_SUP" in kinds(v) and v["role"] not in ("AIDE", *HELPERS): checks.setdefault(on(v), v)
        end = b.last_ordered(ep, "AIDE"); skilled = max([on(v) for v in ep.done if v["discipline"] in SKILLED] + [x for x in (b.last_ordered(ep, d) for d in SKILLED) if x], default=date.min)
        cuts = [s for s in ep.stays if s.counts]; parts = [(a and a.start, z and z.start, z) for a, z in zip([None, *cuts], [*cuts, None])]
        for a, z, s in parts:
            go = [d for d in aide if (not a or d > a) and (not z or d <= z)]
            if not go: continue
            opens = [go[0]] + [d for d in sorted(checks) if d > go[0] and (not z or d <= z)]
            for i, d in enumerate(opens):
                n = checks[opens[i + 1]] if i + 1 < len(opens) else None; name = "aide-supervision-skilled" if d <= skilled else "aide-supervision-unskilled"; due = b.due(name, d); last = due.date() if due else b.today
                loose = [x for x in go if last < x and (not n or x < on(n))]; stop = [(z, f"the patient went to the hospital {short_day(z)}") if z else None, (ep.end, b.ended(ep)) if ep.end else None, (end, f"the aide's ordered weeks ended {short_day(end)}") if end and end < b.today else None]
                over = None if n or loose else min((x for x in stop if x), default=(None, None))[1]; v = checks.get(d)
                b.row(f"aide-supervision:{d}", name, f"The aide was last checked {short_day(d)}" if d in checks else f"Aide visits began {short_day(d)}", d, opened_by="Aide supervision done" if d in checks else "First aide visit", code="AIDE_SUP", done=n and (n["start"] or n["date"]), closed=over, owner=(n or v or ep.first)["staff_id"], based=[v or next(x for x in ep.done if x["role"] == "AIDE" and on(x) == d), n],
                      did="the aide was checked", more=f"{many(len(loose), 'aide visit')} came after the limit with no check." if loose and not n else "")

    def oversight(b, ep):
        """State law and the agency's policy set how often. Neither is on file, so FAITH shows the last one and doesn't guess."""
        for role, (who, by) in HELPERS.items():
            v = next((v for v in ep.done if v["role"] == role), None)
            if not v: continue
            seen = [x for x in ep.done if "OVERSIGHT" in kinds(x) and x["role"] == by]; last = seen[-1] if seen else None
            b.row(f"oversight:{role}:{on(v)}", "", "", v["date"], opened_by=f"{who[0].upper() + who[1:]} made a visit", name=f"Oversight of {who}", code="OVERSIGHT", state="closed" if ep.end else "can't tell", asks=None if ep.end else ASKS["oversight"], who=[by], owner=(last or ep.first)["staff_id"], based=[v, last],
                  why=f"{who[0].upper() + who[1:]} has visited since {short_day(v['date'])}. " + (f"The last oversight on record was {short_day(last['date'])}. " if last else "No oversight visit is on record. ") + (f"It ended because {b.ended(ep)}." if ep.end else "How often it's due comes from state law and the agency's policy, and neither is on file, so FAITH can't tell."))

    def not_made(b):
        """A missed visit is written up the same day. A day that ended with neither a note nor a reason is overdue, not assumed missed."""
        note = {d.key: d for d in b.papers}
        for v in b.visits:
            if v["visit_type"] == "NOT_ADMITTED" and v["status"] == "done":
                d = note.get(v["note_id"]); b.row(f"not-admitted:{v.key}", "not-admitted-note", f"Not admitted {short_day(v['date'])}", v["date"], opened_by="Not admitted at the first visit", name="Not admitted written up", code="NOT_ADMITTED", done=d and d["dated"], owner=v["staff_id"], based=[v, d], did="it was written")
            if v["status"] == "missed" or v["status"] == "scheduled" and on(v) < b.today:
                d = note.get(v["note_id"]) if v["status"] == "missed" else None; ep = next((e for e in reversed(b.eps) if e.soc <= on(v)), None); s = ep and next((s for s in ep.stays if s.counts and s.start <= on(v) and (not s.back or on(v) <= s.back)), None); kind = VISIT.get(v["visit_type"], "Visit")
                over = None if d else f"the patient was in the hospital from {short_day(s.start)}" if s else b.ended(ep) if ep and ep.end and ep.end < on(v) else None
                check = v["status"] == "scheduled"
                done = d["dated"] if d else v["told"] and v["reason_at"]
                name = ("Visit no longer needed" if over and not done else "Missed visit documented" if done else
                        "Check whether the visit occurred" if check else "Document the missed visit")
                b.row(f"missed:{v.key}", "missed-visit-note", f"{kind} on {short_day(v['date'])} " + ("was scheduled but has no visit note" if check else "was missed"), v["date"],
                      opened_by="The day ended with no visit note" if check else "Visit missed", name=name, code="MISSED", done=done, closed=over, owner=v["staff_id"], based=[v, d],
                      did="the reason was written", verify_visit=check,
                      late="Check with the clinician and look for an unsynced note first." if check else None,
                      more=f"Reason: {v['missed_reason']}." if v["missed_reason"] else "The clinician may have a note waiting to sync." if check and not over else "")

    def weeks(b, ep):
        """Visits made against visits ordered, week by week and discipline by discipline."""
        for d, weeks in ep.plan.items():
            mine = [v for v in ep.visits if v["discipline"] == d and v["visit_type"] not in ("PRN", "NOT_ADMITTED")]; done = [v for v in mine if v["status"] == "done"]; left = next((on(v) for v in done if v["visit_type"] == "DISC_DC"), None); name = DISCIPLINE[d]; run = 0; first = True
            for a, n, o in weeks:
                z = shift(a, 6)
                if a > b.today or ep.end and ep.end < a or left and left < a: break
                if not n: continue
                got, wrote, loose = ([v for v in mine if v["status"] == s and a <= on(v) <= z] for s in ("done", "missed", "scheduled")); loose = [v for v in loose if on(v) < b.today]; short = n - len(got); run += len(got) + len(wrote) - n; over = b.today > z; state = closed = told = None; more, choices = "", []
                s = b.held(ep, a, z) if short > 0 else None
                if short <= 0: at = got[n - 1]["start"] or got[n - 1]["date"]
                else:
                    at = None
                    if s: closed = f"visits were on hold for the hospital stay that began {short_day(s.start)}"
                    elif ep.end and ep.end <= z: closed = b.ended(ep)
                    elif left and left <= z: closed = f"{name.lower()} ended {short_day(left)}"
                    elif len(wrote) >= short: closed = f"{len(wrote)} {'was' if len(wrote) == 1 else 'were'} missed and written up"
                    elif over and not loose and run >= 0: state = "done on time"; at = got[-1]["date"] if got else z.isoformat(); more = "The weeks before had more than ordered, so none is short since the order began."
                    elif over and not loose and first and got and on(got[0]) > a and d != ep.first["discipline"]:
                        choices = PART; told = said(o, PART, f"{d} {a}: "); more = f"{name} visits began partway through that week, on {short_day(on(got[0]))}, and the order doesn't say if a part week counts in full."
                        if told: more += " A clinician decided " + ("it counts in full." if told == PART[0] else "to count from the first visit.")
                        if told != PART[0]: state = "closed" if told else "can't tell"
                turn = bool(over and not at and not state and not closed and not loose and b.by_calendar(mine, weeks, a))
                if turn: state = "can't tell"; more = "Counted in calendar weeks, Sunday to Saturday, the visits match the order."
                for x in b.orders:
                    if x["kind"] == "Change of plan" and a <= day(x["taken"]) <= z and "visit" in x["text"] and (re.search(WORDS[d], x["text"].lower()) or d in SKILLED and not re.search("|".join(WORDS.values()), x["text"].lower())): more += f" An order on {short_day(x['taken'])} says: {x['text']} FAITH hasn't counted that in."
                if loose: more = f"The visit on {' and '.join(short_day(v['date']) for v in loose)} has no note and no reason. " + more
                tail = f"{len(got)} {'was' if len(got) == 1 else 'were'} made"
                if closed: tail += f", {closed}"
                elif over and not at and not state:
                    if wrote: tail += f", {len(wrote)} {'was' if len(wrote) == 1 else 'were'} recorded as missed"
                    tail += f", and {many(short - len(wrote), 'visit')} {'is' if short - len(wrote) == 1 else 'are'} unexplained"
                b.row(f"visits:{d}:{a}", "", "", a, opened_by=f"Order for {n} a week", name=f"{name} visits, week of {short_day(a)}", code=ROUTINE[d][0], who=ROUTINE[d][1], opens=a, due=day_end(z), done=at, closed=closed, state=state, owner=(got or mine or [ep.first])[-1]["staff_id"], based=[o, *got, *wrote, *loose], choices=choices, pick=told, confirm=bool(choices and not told), asks=ASKS["calendar"] if turn else ASKS["week"] if choices and not told else None, settles=(o, f"{d} {a}: "), more=more.strip(),
                      why=f"The order asks for {n} in the week of {short_day(a)} to {short_day(z)}, and {tail}.", ordered=str(n), made=str(len(got)), missed=str(len(wrote)), episode_start=text(ep.soc)); first = False
            end = b.last_ordered(ep, d); past = [v for v in done if end and on(v) > end]
            if past: b.row(f"visits:{d}:after-{end}", "", "", past[0]["date"], opened_by="The ordered weeks ran out", name=f"{name} visits after the ordered weeks", code=ROUTINE[d][0], who=ROUTINE[d][1], state="can't tell", owner=past[-1]["staff_id"], based=[weeks[-1][2], *past], why=f"The ordered weeks ended {short_day(end)}, and {many(len(past), 'visit')} came after. No order on file says how many a week from then on, so FAITH can't tell if they match.", ordered="", made=str(len(past)), missed="")

    def by_calendar(b, mine, weeks, a):
        """Whether a week that came up short is whole when the same order is counted Sunday to Saturday, the way many agencies do."""
        i = next(i for i, w in enumerate(weeks) if w[0] == a); start = shift(a, -(a.isoweekday() % 7))
        for j, n in ((0, weeks[i][1]), (1, weeks[i + 1][1] if i + 1 < len(weeks) else 0)):
            s = shift(start, 7 * j)
            if any(x.counts is not False and x.start <= shift(s, 6) and (not x.back or x.back >= s) for x in b.stays): continue          # part of that week was in the hospital
            if sum(v["status"] in ("done", "missed") and s <= on(v) <= shift(s, 6) for v in mine) < n: return False
        return True

    def as_needed(b, ep):
        orders = [(o, m) for o in b.orders if (m := AS_NEEDED.search(o["text"] or "")) and ep.soc <= day(o["taken"])]; used = defaultdict(int)
        for v in ep.done:
            if v["visit_type"] != "PRN": continue
            o, m = next(((o, m) for o, m in reversed(orders) if day(o["taken"]) <= on(v)), (None, None)); n = m and (int(m[1]) if m[1].isdigit() else NUMBER.get(m[1])); used[o and o.key] += 1; k = used[o and o.key]; ok = bool(n and k <= n); told = None if ok else said(v, COVER)
            b.row(f"as-needed:{v.key}", "as-needed-orders", "", v["date"], opened_by="As-needed visit made", code="PRN", due=None, done=v["start"] or v["date"], state="done on time" if ok else "closed" if told == COVER[2] else "can't tell", owner=v["staff_id"], based=[v, o], choices=[] if ok else COVER, pick=told, confirm=not ok and not told, settles=(v, ""), more=f"Decided: {told[0].lower() + told[1:]}." if told else "", ordered=str(n or ""), made=str(k), missed="",
                  why=f"The order of {short_day(o['taken'])} allows {n}" + (f" for {m[2]}" if m[2] else "") + f", and the one on {short_day(v['date'])} was number {k}" + ("." if ok else ", so it's outside the order.") if o else f"An as-needed visit was made {short_day(v['date'])}, and no order on file allows one, so FAITH can't tell what covers it.")

    def leaving(b, ep):
        """One discipline finishes while the others go on."""
        for d in SKILLED:
            done = [v for v in ep.done if v["discipline"] == d]; end = b.last_ordered(ep, d); v = next((v for v in done if v["visit_type"] == "DISC_DC"), None)
            if not end or not done or not v and (b.today <= end or ep.end and ep.end <= end or on(done[-1]) > end or done[-1]["visit_type"] == "DC"): continue
            name = DISCIPLINE[d]; told = None if v else said(done[-1], LAST, f"{name}: "); late = not v and b.now > day_end(end); b.row(f"discipline-discharge:{d}:{end}", "", "", ep.plan[d][-1][2]["taken"], opened_by=f"{name}'s ordered weeks", name=f"Discharge from {name.lower()}", code="DISC_DC", due=day_end(max(end, on(v)) if v else end), done=v and (v["start"] or v["date"]), who=["RN"] if d == "SN" else [d], owner=(v or done[-1])["staff_id"], based=[ep.plan[d][-1][2], v or done[-1]],
                closed=b.ended(ep) if ep.end and ep.end <= end else None, state="closed" if told else None, choices=LAST if told or late else [], pick=told, settles=(done[-1], f"{name}: ") if told or late else None, more=f"Decided: {told[0].lower() + told[1:]}." if told else "", why=f"{name}'s ordered weeks end {short_day(end)} and other care goes on, so its discharge visit is due by then, and " + (f"it was done {short_day(v['date'])}." if v else "nothing shows it was done."))

    def unwritten(b):
        """Care that started with no plan of care on file. Nothing after the first visit can be scheduled or billed without one, so somebody has to write it down. The agency's own policy is the next day, the same as for sending an order."""
        for ep in b.eps[-1:]:
            if ep.end or any(o["frequencies"] or o["diagnoses"] for o in b.orders if day(o["taken"]) >= ep.soc): continue
            due = b.due("order-sent", ep.soc)
            b.row(f"plan-written:{ep.soc}", "", f"Care started {short_day(ep.soc)}", ep.soc, opened_by="Start of care", name="Write the plan of care", due=due and day_end(due.date()), who=[ep.first["role"]] if ep.first["role"] else [], owner=ep.first["staff_id"], based=[ep.first], did="it was written",
                late="Nobody can schedule the other visits, and nothing can be billed.", why=f"Care started {short_day(ep.soc)} and no order says who comes or how often, so nobody can schedule the visits after the first one. The clinician who started care writes down what the doctor ordered.")

    def signatures(b):
        for o in b.orders:
            kind = (o["kind"] or "order").lower(); who = dict(who=["Orders clerk"], owner=o["taken_by"], based=[o])
            b.row(f"order-sent:{o.key}", "order-sent", f"Order taken {short_day(o['taken'])}", o["taken"], opened_by="Order taken", name=f"Send for signature: {kind}", done=o["sent"], did="it was sent", **who)
            if not o["sent"]: continue
            sent = f"Sent for signature {short_day(o['sent'])}"
            for i, limit in enumerate(("order-reminder-1", "order-reminder-2")):
                due = b.due(limit, o["sent"])
                if not o["signed"] and due and b.today >= due.date(): b.row(f"{limit}:{o.key}", limit, sent, o["sent"], opened_by="Order sent for signature", name=("First" if not i else "Second") + f" reminder: {kind}", done=o["reminded"][i]["at"] if len(o["reminded"] or []) > i else None, did="the office was reminded", **who)
            b.row(f"order-signed:{o.key}", "order-late", sent, o["sent"], opened_by="Order sent for signature", name=f"Signature: {kind}", done=o["signed"], did="it was signed", **who)

    def photos(b, ep):
        """The policy asks for a photo each week while a wound is open."""
        seen = [(day(d["dated"]), m[1], d) for d in b.papers if (d["kind"] or "").startswith("Visit note,") and (m := SKIN.search(d["text"] or "")) and ep.soc <= day(d["dated"]) and (not ep.next or day(d["dated"]) < ep.next)]; seen.sort(key=lambda x: x[0]); open_ = [x for x in seen if WOUND.search(x[1])]
        if not open_: return
        first, last = open_[0], open_[-1]; healed = next((x for x in seen if x[0] > last[0]), None); pics = sorted(day(d["dated"]) for d in b.paper("Wound photo") if ep.soc <= day(d["dated"]) and (not ep.next or day(d["dated"]) < ep.next)); name = "Wound photo"; stop = f"the wound had closed by {short_day(healed[0])}" if healed else b.ended(ep) if ep.end else None; who = dict(name=name, who=["RN", "PT"], owner=ep.first["staff_id"])
        if not pics: return b.row(f"wound-photo:{first[0]}", "wound-photo", "", first[0], opened_by="A wound in the visit note", due=None, state="closed" if stop else "can't tell", asks=None if stop else ASKS["photo"], based=[first[2], last[2]], why=f"The visit note of {short_day(first[0])} describes a wound, and the policy asks for a photo each week. " + (f"It ended because {stop}. " if stop else "") + "The record holds no photo of it, and FAITH can't see the work device, so it can't tell if they were taken.", **who)
        for i, d in enumerate([first[0]] + pics):
            nxt = next((x for x in pics if x > d or i == 0 and x >= d), None)
            b.row(f"wound-photo:{d}" + ("" if i else ":first"), "wound-photo", f"The last photo was {short_day(d)}" if i else f"A wound was first described {short_day(d)}", d, opened_by="Wound photo taken" if i else "A wound in the visit note", done=nxt, closed=(healed[0], stop) if healed else b.over(ep), based=[first[2] if not i else next(x for x in b.paper(name) if day(x["dated"]) == d)], **who)

@works("clock")
def clocks(p, ag):
    b = p.book = Book(p, ag); b.first_visit()
    for ep in b.eps:
        for part in (b.start_of_care, b.recertify, b.major_change, b.evaluations, b.reassess, b.aide, b.oversight, b.weeks, b.as_needed, b.leaving, b.photos): part(ep)
    for s in b.stays: b.stay(s)
    b.death_and_discharge(); b.not_made(); b.unwritten(); b.signatures(); b.send()
    if cut := ag.chart_stopped:          # something due since then may well be done. FAITH just can't see it (HH-663)
        for _, r in b.rows:
            if r["state"] == "overdue" and r["due"] and r["due"] >= text(cut)[:10]: r.update(state="can't tell", feed=True, late_by="", why=r["why"] + f" The chart stopped answering {says(cut)}, so FAITH can't see if it's done.")
    return b.rows
