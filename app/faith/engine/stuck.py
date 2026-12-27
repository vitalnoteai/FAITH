"""Where the agency is stuck (HH-664), one sentence and one action for it (HH-665), and who hears about a pattern in one person's work (HH-666).

It works the way a charge nurse reads a board. First, what's waiting and past its time, added up by branch, step, discipline, office or payer and the job that has it. Then the
harder question: which branch has more trouble with one thing than luck would give it, and what that trouble leads to further down. A late transfer record looks like a slow
nurse until you see the branch heard about the hospital stay three days in. So when two things stand out and the first one causes the second, only the first is told as the cause.

Three things stay apart, because they're usually three different people: who has it, where it began and what's in the way.

A person's own pattern goes to that person first. Their manager sees it 2 business days later with the answer beside it, or at once when a patient could be harmed. Everybody above
that gets the branch, the step and the count. Nothing a leader opens here is made from a row that holds a name."""
from collections import defaultdict
from datetime import timedelta
from . import works_agency
from .lines import OPEN, day, many, text, working
from .measures import LIVE, here, tally, trouble
from .partners import book, luck, real
from .windows import moment
from ..rules.dates import add
from ..words import short_day

STEPS = dict(referral="Referral", start="First visit", visits="Visits", orders="Orders", claim="Claim", discharge="Discharge", after="After discharge")
JOBS = {"RN": "Nursing", "LPN": "Nursing", "PT": "Physical therapy", "PTA": "Physical therapy", "OT": "Occupational therapy", "COTA": "Occupational therapy", "ST": "Speech therapy", "AIDE": "Home health aide", "MSW": "Social work"}
SEAT = {"Intake": "Intake nurse", "Scheduling": "Scheduler", "Clinical lead": "Patient care manager", "Business development": "Business development", "Orders desk": "Orders clerk", "Billing": "Billing lead", "Supplies": "Supply clerk", "Quality": "Quality lead", "Compliance": "Compliance lead", "Branch lead": "Branch manager", "Everyone": "Branch manager"}
FEW, TIMES, DAYS, SHARP, AGAIN = 20, 4, 30, 2, 14          # patients before a rate shows, how often and inside how many days makes a pattern in one person's work, how often when a patient could be harmed, and how long before an action is looked at again. Claude's own numbers, except that the test in HH-666 is four times
LEADS_TO = {"WM-NEWS": ["OM-TRF", "OM-RES"], "WM-OPEN": ["M07.04", "OM-01T", "M28.NC", "M02.04", "M40.02", "WM-THER"], "M28.NC": ["M02.04", "M40.02"], "WM-PKT": ["OM-01T"], "M04.02": ["M17.02"], "M28.04": ["M02.04"]}
SAYS = {  # one plain sentence for each, said about a branch
    "M07.04": "{b} turns down more referrals than the other branches", "OM-01T": "{b} makes more of its first visits late", "WM-PKT": "{b} gets more referrals with something missing", "WM-OPEN": "{b} has too few therapists with room for a new patient",
    "M02.04": "{b} misses more visits", "M28.NC": "{b} misses more visits because nobody could cover", "M40.02": "{b} has more weeks with fewer visits than ordered and no reason written", "M04.02": "{b} signs more of its visit notes late", "M04.04": "{b} waits longer for doctors to sign",
    "WM-NEWS": "{b} hears about hospital stays late", "M03.02": "{b} has more patients who go into the hospital without a plan to", "OM-RES": "{b} sees more patients late after they come home from the hospital", "OM-TRF": "{b} finishes more transfer records late", "M03.10": "{b} has fewer patients who moved better at the end",
    "OM-DTC": "{b} has fewer patients who went home and stayed home", "M02.11": "{b} does more of its renewals late", "M16.10": "{b} sends more assessments late", "M17.02": "{b} sends more admission notices late", "WM-AIDE": "{b} looks in on its aides late more often", "WM-THER": "{b} does more therapy reassessments late",
    "M01.09": "{b} makes more of its calls after discharge late", "M28.04": "{b} has more supplies that weren't there on the day", "M05.05": "{b} answers more complaints late"}
BEGAN = {"face-to-face": "The referral office's papers", "medicine": "The referral papers", "order-late": "The doctor's office", "order-sent": "The orders desk", "week": "The order's own words", "as-needed": "The order's own words", "call-after-discharge": "The discharge", "notice-of-admission": "The billing desk",
         "missed": "The visit", "missed-visit-note": "The visit", "note": "The visit", "supply": "The supplier", "mismatch": "The chart", "concern": "What a patient or a clinician reported", "still": "The chart", "fits": "The chart"}          # anything not here began at the visit schedule

# ---- Every open or late line, five ways

def began(p, b):
    if b["kind"] in ("transfer-record", "resumption"):
        s = max(p.all("hospital-stays"), key=lambda s: s["from"], default=None); n = s and s["agency_learned"] and (day(s["agency_learned"]) - day(s["from"])).days
        if n and n > 1: return "News of the hospital stay"
    if b["kind"] == "plan": return "The health plan" if (b["whats_in_the_way"] or "").startswith("Waiting") else "The authorization desk"
    if b["kind"] == "week" and "still to schedule" in b["what"]: return "The visit schedule"
    return BEGAN.get(b["kind"], "The visit schedule")
def way(b): w = b["whats_in_the_way"] or "Nothing"; return "Somebody has to decide" if b["kind"] == "still" else "Nothing" if w.startswith("Nothing") else w.split(".")[0]
def has(b): return (b["from_whom"] or {}).get("role") or ("The doctor's office" if b["kind"] == "order-late" else "Nobody yet")

@works_agency("stuck")
def lines(ag, made):
    """One row for each branch: how many patients it has, and its open and late lines with no name on any of them."""
    offices = {r["patient"]: r["office"] for r in book(ag, made)["refs"].values()}; names = {o["office_id"]: o["name"] for o in ag.all("referral-offices")}; plans = {o["payer_id"]: o["name"] for o in ag.all("payers")}; by = defaultdict(list); now_ = here(made)
    for r in made["need-line"]:
        b = r.body
        if b["state"] not in OPEN: continue
        p = ag.patients[r.patient]; at = (b["by_when"] or {}).get("at"); role = has(b); jobs = sorted({JOBS[j] for j in b["jobs"] if j in JOBS})
        by[p.branch].append(dict(line=b["line_id"], patient=p.id, late=b["state"] == "overdue", state=b["state"], step=b["step"], discipline=JOBS.get(role) or (jobs[0] if len(jobs) == 1 else "The office" if not jobs else "Any clinician"), office=names.get(offices.get(p.id), "Not known"),
            payer=plans.get(p.info["payer_id"], "Not known"), role=role, began=began(p, b), way=way(b), what=b["what"], by=(b["by_when"] or {}).get("words"), at=at, record=(b["record"] or ["patients", p.id])[:2], days=(ag.today - day(at)).days if at and b["state"] == "overdue" else 0))
    unread = defaultdict(int); [unread.__setitem__(r.branch, unread[r.branch] + 1) for r in made.get("not-worked-out", [])]
    last = defaultdict(str); [last.__setitem__(p.branch, max(last[p.branch], v["date"])) for p in ag.patients.values() for v in p.all("visits") if v["status"] in ("done", "missed") and v["date"] <= ag.today.isoformat()]
    for b in sorted({x["branch"] for x in ag.all("branches")}):
        on = [p for p in ag.patients.values() if p.branch == b and p.id in now_]; l = by[b]
        yield b, None, b, dict(branch=b, at=text(ag.now), patients=len({x["patient"] for x in l} | {p.id for p in on}), on_service=len(on), last_visit=last[b] or None, lines=sorted(l, key=lambda x: (not x["late"], x["at"] or "9")), stopped=text(ag.chart_stopped) if ag.chart_stopped else None, not_counted=unread[b])

# ---- What stands out, and what it leads to

@works_agency("pattern")
def patterns(ag, made):
    """Each thing that stands out in one branch, the cause before what it causes, biggest first."""
    out = ag.stands; names = sorted({b for b, _ in out})
    for b in names:
        mine = {i for x, i in out if x == b}; under = {j for i in mine for j in LEADS_TO.get(i, []) if j in mine}; l = []
        for i in mine - under:
            t = ag.measures[i]; rest = [r for y in t if y != b and (y, i) not in out for r in t[y]]; bad, of, rb, ro = trouble(i, t[b]), len(t[b]), trouble(i, rest), len(rest)
            l.append(dict(measure=i, branch=b, says=SAYS[i].format(b=b), bad=bad, of=of, others_bad=rb, others_of=ro, more=round(bad - of * rb / ro, 1), act=LIVE[i]["act"], seat=LIVE[i]["seat"], role=SEAT[LIVE[i]["seat"]], leads=[dict(measure=j, says=SAYS[j].format(b=b), bad=trouble(j, ag.measures[j][b]), of=len(ag.measures[j][b])) for j in LEADS_TO.get(i, []) if j in mine]))
        for x in l: x["weight"] = round(x["more"] + sum(y["bad"] for y in x["leads"]), 1)          # what it costs beyond the usual, with what it leads to
        for n, x in enumerate(sorted(l, key=lambda x: -x["weight"])): yield f"{b}:{x['measure']}", None, b, dict(x, place=n, at=text(ag.now))

@works_agency("action-check")
def checks(ag, made):
    """The same count again, in the two weeks before somebody agreed to do something and in the days since. It says when luck could still explain it."""
    for a in ag.all("leader-action"):
        i, b = a["measure"], a["branch"]
        if i not in LIVE or b not in ag.measures[i]: continue
        on, due = day(a["agreed_at"]), day(a["again_on"]); rows = [r for r in ag.measures[i][b] if r[5]]; before = [r for r in rows if on - timedelta(AGAIN) < day(r[5]) <= on]; since = [r for r in rows if on < day(r[5]) <= max(due, on)]
        x, n, y, m = trouble(i, before), len(before), trouble(i, since), len(since); came = ag.today >= due
        if not came: state, words = "waiting", f"We count again {short_day(due)}."
        elif not m or not n: state, words = "can't tell", "Nothing came up to count" + (" in the two weeks before." if not n else " since.")
        elif y / m < x / n: sure = luck(x, [(n, x + y, n + m)]) <= .05; state, words = ("worked", "It came down, by more than luck would explain.") if sure else ("came down", "It came down. With counts this small it could still be luck, so look once more.")
        else: state, words = "didn't", "Try something different, or ask what's really in the way." if min(n, m) >= FEW else "With counts this small, look once more before you drop it."
        yield a.key, None, b, dict(action=a.key, measure=i, branch=b, state=state, words=words, before=[x, n], since=[y, m], now=[trouble(i, ag.measures[i][b]), len(ag.measures[i][b])], again_on=due.isoformat(), at=text(ag.now))

# ---- A pattern in one person's work

OWN = {"note": ("visits", "Visit notes signed later than the next day", "M04.02"), "aide-supervision": ("visits", "Aide visits looked in on late", "WM-AIDE"), "therapy-reassessment": ("visits", "Therapy reassessments done late", "WM-THER"), "recertification": ("visits", "Renewal assessments done late", "M02.11"),
       "full-assessment": ("start", "Full assessments finished late", None), "call-after-discharge": ("after", "Calls after discharge made late", "M01.09"), "order-sent": ("orders", "Orders sent to the doctor late", "M04.04"), "notice-of-admission": ("claim", "Admission notices sent late", "M17.02"), "urgent": ("visits", "Urgent concerns nobody took the same day", None)}
HARM = {"urgent"}
ABOVE = {**{r: ["Patient care manager"] for r in JOBS}, **{r: ["Branch manager"] for r in ("Patient care manager", "Scheduler", "Intake nurse", "Intake coordinator", "Orders clerk", "Authorization clerk", "Business development")}, **{r: ["Billing lead"] for r in ("Biller", "Coder")}, "Administrator": ["Founder"]}          # everyone else answers to the administrator
def above(ag, s):
    """Whoever this person answers to, in their own branch when it has one. Never the person."""
    l = [x for x in working(ag) if x["role"] in ABOVE.get(s["role"], ["Administrator"]) and x.key != s.key]; return [x.key for x in ([x for x in l if x["branch"] == s["branch"]] or l)]
def late_things(ag, made):
    """What was late, whose it was and the day it became late. (person, kind) -> [[day, patient, words, source, key]]"""
    out = defaultdict(list)
    for p in ag.patients.values():
        notes = {d["visit_id"]: d for d in p.all("documents") if (d["kind"] or "").startswith("Visit note") and d["visit_id"]}
        for v in p.all("visits"):
            if v["status"] != "done" or not v["staff_id"]: continue
            n = notes.get(v.key); s, on = n and n["signed_at"], day(v["date"]); late = on + timedelta(2)
            if late <= ag.today and (not s or day(s) >= late): out[(v["staff_id"], "note")].append([late.isoformat(), p.id, f"Visit {short_day(on)}. " + (f"Signed {(day(s) - on).days} days later" if s else "Not signed yet"), "documents" if n else "visits", n.key if n else v.key])
    for r in made["clock"]:
        k, b = r.key.split(":")[1], r.body
        if k in OWN and b["state"] in ("overdue", "done late") and b.get("owner"): out[(b["owner"], k)].append([(day(b["due"]) + timedelta(1)).isoformat(), r.patient, b["why"], *((b["based_on"] or [["patients", r.patient]])[0])])
    for r in made["concern"]:
        b = r.body; who = (b["owner"] or {}).get("person")
        if b["urgent"] and who and not b["accepted"] and day(b["opened_at"]) < ag.today and (not b["closed"] or day(b["closed"]["at"]) > day(b["opened_at"])): out[(who, "urgent")].append([(day(b["opened_at"]) + timedelta(1)).isoformat(), r.patient, f"Came {short_day(b['opened_at'])}. {b['words']}", "concern", b["concern"]])
    return out
@works_agency("own-pattern")
def own(ag, made):
    """One for each run of late work in one person's record. The person sees it as soon as it's one. told holds nobody until their manager may see it too."""
    counts = defaultdict(lambda: [0, 0]); answers = {a.key: a for a in ag.all("pattern-answer")}
    for (who, kind), l in sorted(late_things(ag, made).items()):
        s, need = ag.get("staff", who), SHARP if kind in HARM else TIMES; l = sorted(x for x in l if day(x[0]) <= ag.today); run = []
        if not s: continue
        for n, x in enumerate(l):
            run = [y for y in run if (day(x[0]) - day(y[0])).days < DAYS] + [x]
            if len(run) == need: start = x[0]          # the day it became a pattern. It stays one until a month goes by with fewer
        live = [y for y in run if (ag.today - day(y[0])).days < DAYS]
        if len(live) < need: continue
        step, words, measure = OWN[kind]; harm = kind in HARM; tell = day(start) if harm else day(add(day(start), 2, "business days")); told = above(ag, s) if ag.today >= tell else []; key = f"{who}:{kind}:{start}"; a = answers.get(key); t = counts[(s["branch"], step)]; t[0] += len(live); t[1] += 1
        yield key, None, s["branch"], dict(person=who, name=f"{s['first']} {s['last']}", role=s["role"], branch=s["branch"], kind=kind, step=step, what=words, count=len(live), began=start, manager_on=text(tell), told=told, harm=harm, shared=bool(measure and (s["branch"], measure) in ag.stands), items=live, answer=dict(words=a["words"], at=a["at"], help=a["help"]) if a else None)
    ag.own_counts = {k: v for k, v in counts.items()}
@works_agency("pattern-count")
def for_leaders(ag, made):
    """All a leader gets of the above: the branch, the step and how many."""
    for (b, step), (n, people) in sorted(ag.own_counts.items()): yield f"{b}:{step}", None, b, dict(branch=b, step=step, count=n, at=text(ag.now))
