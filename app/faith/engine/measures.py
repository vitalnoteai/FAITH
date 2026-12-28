"""Every number a leader sees, and the patients behind it (HH-724). One rule keeps the two together: a measure is a list of rows, the gauge is a count of those rows,
and the page that opens from the gauge shows the same rows. There's no second query that could disagree.

    row   one thing that was counted, such as one visit or one hospital stay: whose it is, whether it met the measure, what happened in a few words, and the record behind it

Rows hold no staff name. A leader's screens are drawn from these, so a name can't reach one (HH-666).

A measure looks back 90 days unless it's about today. That's long enough for one branch to have a count worth reading and short enough that a fix shows."""
import re
from collections import defaultdict
from datetime import timedelta
from statistics import median
from . import works_agency
from .lines import OPEN, day, text
from .partners import FAIR, luck, real
from .windows import moment
from ..words import DISCIPLINE, LICENSE, short_day

BACK = 90          # days. Claude's own number
WHOLE = ("M03.02",)          # A patient without a hospital stay has no stay date. Splitting this denominator by month would drop every non-event.
THERAPY = ("PT", "OT", "ST")
LIVE = {}          # id -> what it is
def measure(id, name, counts, among, act, seat, better="higher", out="", family="Care", cms=None, today=False, money=False, unit="", way="gauge"):
    """better: which way is good. A row "hits" when it's in the count, so on a "lower" measure a hit is the trouble. cms: Medicare's own column, and how it differs from this one."""
    def keep(f): LIVE[id] = dict(id=id, name=name, counts=counts, among=among, out=out, act=act, seat=seat, better=better, family=family, cms=cms, today=today, money=money, unit=unit, way=way, rows=f); return f
    return keep
def row(p, hit, words, source, key, at=None, note=None): return [getattr(p, "id", p), bool(hit), words, source, key, text(at) if at else None, note]
def here(made): return {r.patient for r in made["patient-day"] if r.body["status"] == "On service"}          # on service on the day the clock shows. The record's own status is the last one it ever had
OVER = ("done on time", "done late", "overdue")
class Book:
    """What the measures read, put together once."""
    def __init__(self, ag, made):
        self.ag, self.made, self.now, self.today, self.tomorrow = ag, made, ag.now, ag.today, ag.today + timedelta(1); self.since = ag.today - timedelta(BACK); self.clocks = defaultdict(list)
        for r in made["clock"]: self.clocks[r.key.split(":")[1]].append(r)
        self.stays = [(p, s) for p in ag.patients.values() for s in p.all("hospital-stays")]
        self.visits = [(p, v) for p in ag.patients.values() for v in p.all("visits")]
    def window(self, d): d = day(d); return d and self.since <= d <= self.today
    def clock(self, kind, what, bad="late"):
        """One row for each clock of this kind that ran out in the window, or was done in it."""
        for r in self.clocks[kind]:
            b = r.body
            if b["state"] not in OVER: continue
            # A late record belongs to the month the deadline passed, even if it
            # was completed later. Use that same date in the count and the list.
            counted = b["done_at"] if b["state"] == "done on time" else b["due"]
            if self.window(counted):
                yield row(r.patient, b["state"] == "done on time", f"{what}: {b['why']}", *((b["based_on"] or [["patients", r.patient]])[0]), at=counted[:10])

# ---- Referrals and admissions

@measure("M07.04", "Referrals accepted", "Referrals accepted for care", "All referrals with a decision", "Look at the reasons for a no, and which of them were ours", "Intake", family="Referrals and admissions", out="Referrals nobody has decided yet", unit="referral")
def accepted(x):
    from .partners import daily
    for _, pid, _, b in daily(x.ag, x.made):
        if x.window(b["came"]) and b["status"] != "waiting" and b["decided_at"]: yield row(pid, b["status"].startswith("accepted"), f"Came {short_day(b['came'])}. " + ("Taken" if b["status"].startswith("accepted") else b["why"]), "referrals", b["referral"], b["came"][:10])
@measure("OM-01T", "First visit on time", "First visits made within 48 hours, or on the day the doctor ordered", "Patients we took whose first visit was due", "Call the patients whose first visit is close to its limit, before noon", "Scheduling", family="Referrals and admissions", cms=("How often the home health team began their patients' care in a timely manner", "Medicare counts it from the assessment form, over a year. This one counts it from the referral, over 90 days."), unit="first visit")
def first(x): yield from x.clock("first-visit", "First visit")
@measure("WM-PKT", "Complete referrals at intake", "Referrals that came with everything we need", "Referrals that arrived", "Ask one office for the one thing it leaves out most", "Business development", family="Referrals and admissions", unit="referral")
def whole(x):
    from .partners import book
    for r in book(x.ag, x.made)["refs"].values():
        if r["landed"] and x.window(r["at"]): yield row(r["patient"], not r["short"], "Everything was there" if not r["short"] else f"{len(r['short'])} missing on arrival", "referrals", r["id"], r["at"][:10])
@measure("WM-OPEN", "Weeks with therapy openings", "Weeks when at least one opening was posted for a new physical, occupational or speech therapy patient", "Weeks posted for each kind of therapist", "Borrow a therapist from the branch with room, or stop promising starts that need one", "Branch lead", family="Referrals and admissions", unit="week")
def rooms(x):
    from .partners import rooms as posted
    for (branch, disc, week), (n, at, key) in sorted(posted(x.ag).items()):
        if disc in THERAPY and x.window(week): yield [None, n > 0, f"{DISCIPLINE.get(disc, disc).capitalize()}, week of {short_day(week)}: " + (f"{n} open" if n else "nobody open"), "open-capacity", key, week, branch]

# ---- Visits

class Roster:
    """Who's off and whose license has run out, on any day."""
    def __init__(self, x):
        self.off = [(s["staff_id"], day(s["from"]), day(s["to"])) for s in x.ag.all("time-off")]; self.ends = {}; staff = x.ag.all("staff"); role = {s["staff_id"]: s.get("role") for s in staff}
        self.gone = {s["staff_id"]: "The person on it has left" if s.get("left_on") else "The person on it has another job now" for s in staff if s.get("left_on") or s.get("role") and s["role"] not in LICENSE}          # A
        for c in x.ag.all("credentials"):          # the license or registry their job works under, the same as the schedule reads it. A driver license is another matter
            t = (c["credential"] or "").lower(); need = LICENSE.get(role.get(c["staff_id"]))
            if c["expires"] and (c["credential"] == need if need else ("license" in t or "registry" in t) and "driver" not in t): self.ends[c["staff_id"]] = max(self.ends.get(c["staff_id"], day(c["expires"])), day(c["expires"]))
    def why(self, v, on):
        if v["status"] == "done": return "Made"
        if v["status"] == "missed": return "Missed"
        if not v["staff_id"]: return "Nobody is on it"
        if v["staff_id"] in self.gone: return self.gone[v["staff_id"]]
        if any(i == v["staff_id"] and a <= on <= b for i, a, b in self.off): return "The person on it is off that day"
        return f"The license we have on file for the person on it ran out {short_day(self.ends[v['staff_id']])}" if v["staff_id"] in self.ends and self.ends[v["staff_id"]] < on else "Covered"
def visit_line(p, v, why, note=None, on=""): return row(p, why in ("Made", "Covered"), f"{DISCIPLINE.get(v['discipline'], v['discipline']).capitalize()} visit{on}. {why}", "visits", v.key, v["date"], note)
@measure("WM-HERE", "Patients on service", "Patients we're seeing now, and not counting anyone in the hospital or finished", "", "Open the list", "Everyone", better="lower", family="Referrals and admissions", today=True, unit="patient", way="count")
def census(x):
    on = here(x.made)
    for p in x.ag.patients.values():
        if p.id in on: yield row(p, True, "On service today", "patients", p.id, x.today)
@measure("M02.02", "Visits covered today", "Today's visits with somebody who can make them", "Every visit on today's schedule", "Offer the uncovered visits to somebody qualified, soonest first", "Scheduling", family="Visits", today=True, unit="visit", out="Driver licenses. A visit still counts as covered when one of those has run out")
def covered(x):
    r = Roster(x)
    for p, v in x.visits:
        if v["date"] == x.today.isoformat() and v["status"] in ("scheduled", "done", "missed"): yield visit_line(p, v, r.why(v, x.today))
@measure("WM-NEXT", "Visit coverage for the next 7 days", "Visits in the next seven days with somebody who can make them", "Every visit on the schedule for the next seven days", "Offer the uncovered ones now, while there's still a choice of who and when", "Scheduling", family="Visits", today=True, unit="visit", out="Visits the order calls for that nobody has put on the schedule yet")
def ahead(x):
    """Hours come with each row: how long this kind of visit has usually taken here, the middle one of all we made."""
    r = Roster(x); took = defaultdict(list); first, last = x.tomorrow.isoformat(), (x.today + timedelta(7)).isoformat()
    for p, v in x.visits:
        if v["status"] == "done" and v["start"] and v["end"]: took[v["visit_type"]].append((moment(v["end"]) - moment(v["start"])).seconds // 60)
    usual = {t: int(median(l)) for t, l in took.items() if len(l) >= 5}
    for p, v in x.visits:
        if v["status"] == "scheduled" and first <= v["date"] <= last: yield visit_line(p, v, r.why(v, day(v["date"])), usual.get(v["visit_type"], 45), f" {short_day(v['date'])}")
@measure("CM-YES", "Tomorrow's visits confirmed", "Visits the patient, the clinician and the schedule all agree on", "Every visit on tomorrow's schedule", "Call the patients nobody has heard from, this afternoon", "Scheduling", family="Visits", today=True, unit="visit")
def confirmed(x):
    for r in x.made["visit-yes"]:
        b = r.body
        if b["date"] == x.tomorrow.isoformat() and b["status"] == "scheduled": yield row(r.patient, b["facts"]["confirmed"], f"{DISCIPLINE.get(b['discipline'], b['discipline']).capitalize()} visit. {b['chip']}", "visits", r.key, b["date"])
@measure("M02.04", "Visits missed", "Visits that weren't made on their day", "Every visit that was due", "Review missed visits by reason and address recurring causes", "Scheduling", better="lower", family="Visits", unit="visit")
def missed(x):
    for p, v in x.visits:
        if v["status"] in ("done", "missed") and x.window(v["date"]): yield row(p, v["status"] == "missed", f"{DISCIPLINE.get(v['discipline'], v['discipline']).capitalize()} visit {short_day(v['date'])}. " + ("Made" if v["status"] == "done" else v["missed_reason"] or "No reason written"), "visits", v.key, v["date"], v["discipline"])
@measure("M28.NC", "Visits missed for lack of staff", "Visits missed because the clinician was out and nobody else was open", "Every visit that was due", "Name a backup for each day before the week starts", "Scheduling", better="lower", family="Visits", unit="visit")
def nobody(x):
    for r in missed(x): yield [*r[:1], r[1] and "no one else open" in r[2], *r[2:]]
@measure("M40.02", "Weeks with all visits completed or explained", "Finished weeks when every ordered visit was made or had a reason", "Finished weeks with visits on the order", "Write the reason down, or ask the doctor to change how often", "Scheduling", family="Visits", unit="week")
def weeks(x):
    for r in x.clocks["visits"]:
        b = r.body
        if b.get("ordered") and b["state"] in OVER and x.window(b["due"]): yield row(r.patient, b["state"] == "done on time", b["why"], *((b["based_on"] or [["patients", r.patient]])[0]), at=b["due"][:10], note=r.key.split(":")[2] if ":" in r.key else None)

# ---- The chart

@measure("M04.02", "Notes signed by the next day", "Visit notes signed the day of the visit or the day after", "Every visit made", "Ask the team what holds the note up. It's rarely the person", "Clinical lead", family="Documentation", unit="visit")
def signed(x):
    for p in x.ag.patients.values():
        notes = {d["visit_id"]: d for d in p.all("documents") if (d["kind"] or "").startswith("Visit note") and d["visit_id"]}
        for v in p.all("visits"):
            if v["status"] == "done" and x.window(v["date"]) and day(v["date"]) < x.today:
                n = notes.get(v.key); s = n and n["signed_at"]; late = s and (day(s) - day(v["date"])).days; yield row(p, s and late <= 1, f"{DISCIPLINE.get(v['discipline'], v['discipline']).capitalize()} visit {short_day(v['date'])}. " + ("No note" if not n else "Not signed" if not s else "Signed by the next day" if late <= 1 else f"Signed {late} days later"), "documents" if n else "visits", n.key if n else v.key, v["date"], v["discipline"])
@measure("M04.04", "Orders signed in 30 days", "Orders the doctor signed within 30 days of being sent", "Orders whose 30 days are up, or that came back signed", "Call the two offices that hold the most", "Orders desk", family="Documentation", unit="order")
def orders(x): yield from x.clock("order-signed", "Signature")
@measure("M04.05", "Unresolved chart conflicts", "Places where two parts of a chart disagree and nobody has settled it", "", "Settle the ones that change a visit or a claim first", "Clinical lead", better="lower", family="Documentation", today=True, way="count", unit="place")
def apart(x):
    for kind in ("mismatch-referral", "mismatch-visit", "mismatch-between", "mismatch-claim"):
        for r in x.made[kind]:
            if r.body["state"] == "open": yield row(r.patient, True, r.body["sentence"], "patients", r.patient, (r.body.get("opened_at") or "")[:10] or None)
@measure("M33.01", "Medication list discrepancies", "Medicines the home, the office and the hospital don't agree on, with nobody's answer yet", "", "A nurse settles each one with the prescriber, high-risk ones first", "Clinical lead", better="lower", family="Documentation", today=True, way="count", unit="medicine")
def medicines(x):
    on = here(x.made)
    for r in x.made["medicine-line"]:
        if r.body["state"] in ("open", "asked") and r.patient in on: yield row(r.patient, True, f"{r.body['name'].capitalize()}: {r.body['state']}", "medicines", r.key)

# ---- The hospital

@measure("WM-NEWS", "Hospital stays reported by the next day", "Hospital stays we heard about the same day or the day after", "Every hospital stay that began during care", "Ask the hospitals for a notice the same day, and call the family the first time nobody answers the door", "Intake", family="Hospital stays", unit="hospital stay")
def news(x):
    for p, s in x.stays:
        if x.window(s["agency_learned"]): n = (day(s["agency_learned"]) - day(s["from"])).days; yield row(p, n <= 1, f"In the hospital {short_day(s['from'])}. We heard " + ("the same day" if n <= 0 else "the next day" if n == 1 else f"{n} days later") + f". {s['how']}", "hospital-stays", s.key, s["agency_learned"][:10], s["how"])
@measure("M03.02", "Unplanned hospital stays", "Patients with an unplanned hospital stay during care", "Every patient we saw", "Look at the last visit before each stay, and what it already said", "Clinical lead", better="lower", family="Hospital stays", cms=("PPH National Observed Rate", "Medicare counts only stays it calls preventable, from claims, over three years. This one counts every unplanned stay in 90 days, so the two aren't the same thing."), unit="patient")
def stays(x):
    seen = {p.id for p, v in x.visits if v["status"] == "done" and x.window(v["date"])}; went = defaultdict(list)
    for p, s in x.stays:
        if x.window(s["from"]) and s["kind"] != "Observation": went[p.id].append(s)
    for pid in sorted(seen | set(went)): l = went[pid]; yield row(pid, bool(l), f"{len(l)} {'stay' if len(l) == 1 else 'stays'}, first {short_day(l[0]['from'])}: {l[0]['why']}" if l else "No stay", *(("hospital-stays", l[0].key) if l else ("patients", pid)), at=l[0]["from"] if l else None)
@measure("OM-RES", "Seen within 48 hours of coming home", "Patients seen again within 48 hours of leaving the hospital", "Every patient who came home from a stay", "Find out who comes home tomorrow, every afternoon", "Scheduling", family="Hospital stays", unit="return home")
def back(x): yield from x.clock("resumption", "Back home")
@measure("OM-TRF", "Transfer records on time", "Transfer records finished in time", "Every transfer record that was due", "It starts when we hear about the stay, so the news has to come sooner", "Clinical lead", family="Hospital stays", unit="transfer record")
def transfer(x): yield from x.clock("transfer", "Transfer record")

# ---- How patients did

@measure("M03.10", "Improved function at discharge", "Patients whose ten function answers added up higher at the end than at the start", "Finished episodes scored at both ends", "Look at what the therapist worked on in the last two weeks", "Clinical lead", family="Patient outcomes", cms=("Discharge Function Score", "Medicare compares each patient with the score its formula expects. This record doesn't hold every answer the formula needs, so this one only says who gained."), unit="patient")
def moved(x):
    from .partners import book
    for e in book(x.ag, x.made)["ends"].values():
        if e["change"] is not None and x.window(e["ended"]): yield row(e["patient"], e["change"] > 0, f"Ended {short_day(e['ended'])}. Function changed by {e['change']:+d}", "patients", e["patient"], e["ended"])
@measure("OM-DTC", "Home without an unplanned hospital stay at 31 days", "Patients discharged home with no unplanned hospital stay and alive 31 days later", "Finished episodes that are 31 days past", "Call each patient once in the first two days", "Clinical lead", family="Patient outcomes", cms=("DTC National Observed Rate", "Medicare counts it from claims over two years and adjusts for how sick people were. This one is the plain count."), unit="patient")
def home(x):
    from .partners import book
    for e in book(x.ag, x.made)["ends"].values():
        if x.window(e["ended"]) and (x.today - day(e["ended"])).days >= 31: yield row(e["patient"], not e["bad"], f"Ended {short_day(e['ended'])}. " + ("Home, and stayed there" if not e["bad"] else "Back in the hospital" if e["stay"] else "Didn't go home"), "patients", e["patient"], e["ended"])
@measure("M03.06", "Falls", "Falls somebody wrote down as an incident", "", "Look at the home, the shoes and the medicines at the next visit", "Quality", better="lower", family="Patient outcomes", way="count", unit="fall")
def falls(x):
    for r in _cases(x, "incidents"):
        if r["what"].startswith("Fall") and x.window(r["date"]): yield row(r["patient_id"], True, f"{r['what']}, {short_day(r['date'])}", "incidents", r.key, r["date"])
def _cases(x, source): return [*x.ag.all(source), *(r for p in x.ag.patients.values() for r in p.all(source))]

# ---- What the rules ask for

@measure("M02.11", "Renewals on time", "Renewal assessments done in the last five days of the 60", "Every renewal that was due", "Put the visit on the schedule the day the window opens", "Clinical lead", family="Required follow-up", unit="renewal")
def renewals(x): yield from x.clock("recertification", "Renewal")
@measure("M16.10", "Assessments sent in 30 days", "Assessments sent to Medicare within 30 days", "Every assessment that was due to go", "Send what's finished every Friday", "Quality", family="Required follow-up", unit="assessment")
def sent(x): yield from x.clock("send", "Sent to Medicare")
@measure("M17.02", "Admission notices on time", "Notices Medicare took within five days of the start of care", "Every notice that was due", "Send it the day the first visit is signed", "Billing", family="Required follow-up", unit="notice")
def notices(x): yield from x.clock("notice-of-admission", "Notice")
@measure("WM-AIDE", "Aide supervision completed on time", "Aide supervision visits made in time", "Every supervision visit that was due", "Join it to a visit that's already planned", "Clinical lead", family="Required follow-up", unit="aide visit")
def aides(x): yield from x.clock("aide-supervision", "Aide supervision")
@measure("WM-THER", "Therapy reassessments on time", "30-day therapy reassessments done in time", "Every therapy reassessment that was due", "Have the therapist book it at the first visit", "Clinical lead", family="Required follow-up", unit="reassessment")
def therapy(x): yield from x.clock("therapy-reassessment", "Therapy reassessment")
@measure("M01.09", "Calls after discharge made on time", "Patients called within two business days of care ending", "Every call that was due", "Give the calls to one nurse each day", "Clinical lead", family="Required follow-up", unit="call")
def calls(x): yield from x.clock("call-after-discharge", "Call after discharge")

# ---- What a visit needs

@measure("M28.04", "Supplies delivered on time", "Supplies that reached the home by the day they were needed", "Everything ordered for a home", "Order at the visit before, and check the list the night before", "Supplies", family="Supplies and tasks", unit="item")
def supplies(x):
    for r in x.made["supply-need"]:
        b = r.body
        if b["needed_by"] and x.window(b["needed_by"]): yield row(r.patient, not b["late"], f"{b['item']}, needed {short_day(b['needed_by'])}. " + ("There in time" if not b["late"] else f"Came {short_day(b['arrived'])}" if b["arrived"] else "Not there yet"), "supplies", r.key, b["needed_by"])
@measure("M25.01", "Overdue patient tasks", "Open patient tasks past their deadline", "", "Start with the ones a patient could be hurt by", "Everyone", better="lower", family="Supplies and tasks", today=True, way="count", unit="need")
def late(x):
    for r in x.made["need-line"]:
        if r.body["state"] == "overdue": yield row(r.patient, True, f"{r.body['what']}. {r.body['by_when']['words']}", *(r.body["record"] or ["patients", r.patient])[:2], at=(r.body["by_when"]["at"] or "")[:10] or None)

# ---- Listening

@measure("M05.05", "Complaints answered in 10 business days", "Complaints closed with the person told", "Every complaint whose 10 days are up", "The person who complained hears first, and the file is closed after", "Compliance", family="Complaints", out="The list stays with the compliance lead", unit="complaint")
def complaints(x):
    from ..rules.dates import add
    for r in _cases(x, "complaints"):
        if x.window(r["opened"]): last = day(add(day(r["opened"]), 10, "business days")); closed = r["closed"] and day(r["closed"]); (closed or last < x.today) and (yield row(r["patient_id"], closed and closed <= last, f"Opened {short_day(r['opened'])}. " + (f"Closed {short_day(r['closed'])}" if closed else "Still open"), "complaints", r.key, r["opened"]))

# ---- Counting

def tally(rows): return sum(r[1] for r in rows), len(rows)
@works_agency("measure")
def every(ag, made):
    x = Book(ag, made); branch = {p.id: p.branch for p in ag.patients.values()}; names = sorted({b["branch"] for b in ag.all("branches")}); table = {}
    for id, m in LIVE.items():
        by = defaultdict(list)
        for r in m["rows"](x): by[r[6] if r[0] is None else branch.get(r[0])].append(r)
        table[id] = {b: by[b] for b in names}
    ag.measures = table; ag.stands = stands_out(table)
    for id, by in table.items():
        m = LIVE[id]
        for b, l in by.items():
            months = defaultdict(lambda: [0, 0])
            for r in (() if id in WHOLE or m["today"] else l):
                if r[5]: t = months[r[5][:7]]; t[0] += r[1]; t[1] += 1
            hit, of = tally(l); yield f"{id}:{b}", None, b, dict(measure=id, branch=b, hits=hit, of=of, months=[[k, *v] for k, v in sorted(months.items())], stands_out=(b, id) in ag.stands, since=x.since.isoformat(), at=text(ag.now))
JOB = {**{r: "a nurse" for r in ("RN", "LPN")}, **{r: "a therapist" for r in ("PT", "PTA", "OT", "COTA", "ST")}, "AIDE": "an aide", "MSW": "a social worker"}
def unnamed(ag):
    """Takes every staff member's name and number out of a line and leaves their job, because these lines go to people who lead and a pattern about a person isn't theirs to read (HH-666).
    It runs over every line of every measure, so a new measure can't forget."""
    who = {}
    for x in ag.all("staff"): j = JOB.get(x["role"], f"the {(x['role'] or 'office').lower()}"); who.update({n: j for n in (f"{x['first']} {x['last']}", x.key)})
    if not who: return lambda t: t
    find = re.compile(r"(^|[.!?]\s+)?\b(" + "|".join(sorted(map(re.escape, who), key=len, reverse=True)) + r")\b(?:,? (?:RN|LPN|PTA|PT|COTA|OT|ST|MSW|AIDE|HHA)\b)?")
    return lambda t: t if not t else find.sub(lambda m: (m[1] or "") + (who[m[2]][:1].upper() + who[m[2]][1:] if m[1] is not None else who[m[2]]), t)

@works_agency("measure-rows")
def behind(ag, made):
    """The rows each count was made from, kept apart so a page of numbers doesn't have to load them. The ones that went wrong come first."""
    clean = unnamed(ag)
    for id, by in ag.measures.items():
        for b, l in by.items(): yield f"{id}:{b}", None, b, dict(measure=id, branch=b, rows=sorted(([*r[:2], clean(r[2]), *r[3:6], clean(r[6]) if isinstance(r[6], str) and r[0] else r[6]] for r in l), key=lambda r: (r[1] == (LIVE[id]["better"] == "higher"), "" if r[5] is None else r[5])))
def trouble(id, l): hit, of = tally(l); return hit if LIVE[id]["better"] == "lower" else of - hit
def stands_out(table):
    """The branches where something goes wrong more than luck explains, and by enough to matter. Each branch is held against the others by an exact chance, the same way as a referral office (engine/partners.py).
    A branch that already stands out doesn't set the standard for the rest. A plain count has nothing to be a share of, so it isn't judged this way."""
    out = set(); ids = [i for i in table if LIVE[i]["way"] == "gauge" and not LIVE[i]["today"]]
    while True:
        chances = {}
        for i in ids:
            for b, l in table[i].items():
                rest = [y for y in table[i] if y != b and (y, i) not in out]; bad, of, rb, ro = trouble(i, l), len(l), sum(trouble(i, table[i][y]) for y in rest), sum(len(table[i][y]) for y in rest)
                if of and ro: chances[(b, i)] = luck(bad, [(of, bad + rb, of + ro)]) if bad >= 5 and bad / of >= 1.5 * max(rb / ro, .001) else 1.0          # five of them, and half again as often as everywhere else. Claude's own numbers
        found = real(chances) | out
        if found == out: return out
        out = found
