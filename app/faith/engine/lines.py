"""One list for each patient of everything that's needed (HH-662), and what FAITH can't tell (HH-663).

It reads the clocks, the skilled needs, the orders, the plan, the referral and the visits after they've been worked out, and never
decides anything itself. A line has six things: what, why, by when, from whom, what's in the way and what closes it. A line goes
away when the record shows it's done, and not because somebody ticked it. Three kinds of line are worked out here:

    usual       a nurse or therapist says no help and the aide has helped by hand visit after visit (HH-654)
    standing    whether the reason each discipline is coming is still true, ending or ended (HH-659)
    goal        what counts as success for this patient, set at the start and locked (HH-667)

Nothing here ever gives a lack of improvement as a reason to end care (HH-660)."""
import functools, re
from datetime import date, datetime, timedelta
from . import works, bookings
from .flags import mark, of_clock, quiet
from .needs import WHO, lines as sentences
from .visits import ITEM, helped, made, papers, readings
from .windows import Book, unbilled, unsigned, visit_words
from .. import expected
from ..rules.dates import day, episode_day
from ..rules.library import NoRule
from ..words import clock_time, DISCIPLINE, LICENSE, VISIT, a, short_day

CHART, PLAN, SCHEDULE, REFERRAL = "The chart", "The plan", "The schedule", "The referral"
OPEN = ("overdue", "due soon", "open", "can't tell")
STEP = {**{k: "start" for k in "first-visit full-assessment face-to-face".split()}, **{k: "orders" for k in "certification-period order-sent order-late order-reminder-1 order-reminder-2 as-needed-orders".split()}, **{k: "claim" for k in "notice-of-admission notice-sent-again send-assessment".split()},
        **{k: "discharge" for k in "discharge-assessment discharge-summary transfer-record transfer-summary transfer-stay death-record".split()}, "call-after-discharge": "after"}          # the rest belong to the visits
CLOSES = {"first-visit": "The first visit is made", "full-assessment": "The assessment is finished", "face-to-face": "A visit note about the reason for home health, dated inside the window", "recertification": "The assessment done inside the window and an order to go on, or a discharge",
          "certification-period": "The doctor's order to go on", "resumption": "The visit after the hospital stay", "major-change": "The follow-up assessment", "transfer-record": "The transfer record", "transfer-summary": "The summary sent to the facility", "transfer-stay": "A clinician says whether it's a transfer",
          "death-record": "The record of the death", "discharge-assessment": "The discharge assessment", "discharge-summary": "The summary sent to the doctor", "send-assessment": "Medicare accepts it", "notice-of-admission": "Medicare accepts the notice", "notice-sent-again": "Medicare accepts the corrected notice",
          "therapy-reassessment": "The therapist's own visit, with the measures written down", "aide-supervision-skilled": "The aide checked against the plan and written up", "aide-supervision-unskilled": "The aide checked against the plan and written up", "order-sent": "The order goes out for signature",
          "order-late": "The doctor's signature", "missed-visit-note": "The reason written down and the doctor told", "call-after-discharge": "The call, written down", "as-needed-orders": "An order that says what for and how many"}
MANAGES = {"Patient care manager", "Branch manager", "Director of nursing", "Administrator", "Founder", "Quality lead", "Compliance lead"}          # they see every line. Everyone else sees the ones their job can do something about
TODAY = {"SN": "nurse", "PT": "physical therapist", "OT": "occupational therapist", "ST": "speech therapist"}
COUNT = dict(zip("no none one two three four five six seven eight nine ten".split(), (0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10)))
AT_TIMES = re.compile(r"\b(morning|mornings|night|nights|nighttime|evening|evenings|afternoon|afternoons|daytime|during the day)\b", re.I)
HEALED = re.compile(r"[^.;\n]*\b(?:wound|incision|ulcer|sore)\b(?:(?!\bnot\b|n't\b)[^.;\n])*\b(?:healed|closed)\b[^.;\n]*", re.I)
WRONG = re.compile(r"swollen|fever|\bpus\b|odor|\bwarm|redness|worse|getting larger|opened|new order|called the (?:surgeon|doctor|md)|sent to the", re.I)
BACK = re.compile(r"say back (\w+) of (\w+) points", re.I)
REACH, HOLD, COMFORT = "Reach the function Medicare's formula expects", "Hold the function they have", "The comfort and safety goals they chose"
GOALS = [REACH, HOLD, COMFORT]
RESULT_DAY, SHOWN_DONE = 31, 14          # days after discharge before there's a result, and how long a finished line stays on the list
WANTS = re.compile(r"\b(?:he|she|patient|pt|" + r"mr\.? \w+|mrs\.? \w+) (?:still )?(?:wants|would like|hopes) to (?!stop|die)([^.;]{6,90})", re.I)

def many(n, w): return f"{n} {w}" + ("" if n == 1 else "s")
def lower(s): return s if s[1:2].isupper() else s[:1].lower() + s[1:]          # IV and MRI stay as they are
def text(v): return v.isoformat(timespec="minutes") if isinstance(v, datetime) else v.isoformat() if isinstance(v, date) else v
def shift(d, n): return d + timedelta(days=n)

# ---- Who has it

def working(ag): return [s for s in ag.all("staff") if not s.get("left_on")]          # A: somebody who left keeps their name on what they did, and gets nothing new
def person(ag, pid):
    s = pid and ag.get("staff", pid); return dict(person=pid, name=f"{s['first']} {s['last']}", role=s["role"]) if s else None
def desk(ag, role, branch):
    """Whoever does that job in this branch, or for the whole agency when no branch has its own."""
    # A snapshot has one roster. Build the branch and agency choices once, in
    # staff number order, instead of sorting the roster for every claim check.
    if not hasattr(ag, "desks"):
        ag.desks = {}
        for s in sorted(working(ag), key=lambda r: r.key):
            ag.desks.setdefault((s["role"], s["branch"]), s)
            ag.desks.setdefault(s["role"], s)
    s = ag.desks.get((role, branch)) or ag.desks.get(role)
    return dict(person=s.key, name=f"{s['first']} {s['last']}", role=role) if s else dict(person=None, name=role, role=role)
def clinician(p, ag, disc, may_assess=True):
    """The nurse or therapist who has this patient: the last one who may assess, and not an assistant."""
    l = made(p, disc); full = [v for v in l if v["role"] not in ("LPN", "PTA", "COTA")] if may_assess else l
    if not l: return None
    who = (full or l)[-1]["staff_id"]; s = ag.get("staff", who); return desk(ag, "Patient care manager", p.branch) if s and (s.get("left_on") or s["role"] not in LICENSE) else person(ag, who)          # A: when they've left, or have another job now, the care manager hands their patients out
def said_by(w): return f"{w['name']}, {w['role']}" if w and w.get("role") and w["role"] != w["name"] else (w or {}).get("name") or "Nobody yet"
def ahead(p, disc=None, kinds=(), roles=()):
    """The next visit on the schedule that isn't made yet, or None. FAITH knows only what's been scheduled by today."""
    today = p.today.isoformat(); l = sorted((v for v in p.all("visits") if v["status"] == "scheduled" and v["date"] >= today and (not disc or v["discipline"] == disc) and (not kinds or v["visit_type"] in kinds) and (not roles or v["role"] in roles)), key=lambda v: v["date"])
    return l[0] if l else None

# ---- What was checked, and when

FROM = {CHART: "chart", PLAN: "payer", SCHEDULE: "schedule", REFERRAL: "referral"}
def feeds(ag):
    """When each source was last read: {name: (time, whether it's answering)}. The agency's clock says when the chart has stopped."""
    out = {n: (ag.now, True) for n in FROM}
    if ag.chart_stopped: out.update({n: (ag.chart_stopped, False) for n in (CHART, SCHEDULE)})          # the schedule comes out of the chart
    return out

# ---- Usual help, seen from two sides (HH-654)

def usual(p, ag):
    """Where a nurse or therapist says no help is needed and the aide has helped by hand on at least two visits in a row just before.
    Medicare scores what's usual, so both can't be. Words about one time of day don't disagree with words about another."""
    said, told = papers(p), []
    for v in made(p) + [v for v in p.all("visits") if v["status"] == "scheduled" and v["arrived"]]:
        lines = [(e["entered_at"], e["words"]) for e in sorted(p.all("visit-entry"), key=lambda e: e["entered_at"] or "") if e["visit"] == v.key] or ([(v["start"] or v["date"], l) for l in sentences(said[v.key][0])] if v.key in said else [])
        for at, l in lines:
            for s in sentences(l):
                for item, how, lo, hi in helped(s): told.append(dict(item=item, how=how, low=lo, high=hi, words=s.rstrip("."), at=str(at)[:16], date=v["date"], visit=v.key, aide=v["discipline"] == "AIDE", who=v["staff_id"], role=v["role"], part=bool(AT_TIMES.search(s))))
    for item in {t["item"] for t in told}:
        mine = sorted((t for t in told if t["item"] == item), key=lambda t: t["at"]); clin = [t for t in mine if not t["aide"]]
        if not clin or clin[-1]["low"] < 5 or clin[-1]["part"]: continue
        last = clin[-1]; run = []
        for t in reversed([t for t in mine if t["aide"] and t["at"] <= last["at"] and (date.fromisoformat(last["date"]) - date.fromisoformat(t["date"])).days <= 21]):
            if t["high"] > 3: break
            if not run or run[-1]["visit"] != t["visit"]: run.append(t)
        if len(run) >= 2: yield item, last, run[::-1]

# ---- Whether the reason for coming is still true (HH-659)

def closing(p, need, disc, note, first, wounds):
    """What in the latest note points to the end of one need, or None. Only what a nurse would count: a wound that's nearly closed, teaching
    she can nearly say back, or about three weeks of watching with nothing new. How well somebody walks is never on this list."""
    if need == "wound_care" or need == "observation" and wounds:
        if shut := HEALED.search(note["text"]): return None if WRONG.search(note["text"]) and need == "observation" else shut[0].split(": ")[-1].strip()
        w = [x for l in wounds.values() for x in [(l[0], l[-1])] if x[1]["date"] == note["date"]]
        near = [(f, l) for f, l in w if float(l["length"]) <= .6 * float(f["length"])]
        if not w or len(near) < len(w): return None
        say = "; ".join(f"{l['site']} {l['length']} cm, from {f['length']}" + (f", {l['says'].split(', ')[-1]}" if l["says"] else "") for f, l in near)
        if need == "wound_care": return say
    if need == "observation":
        if WRONG.search(note["text"]) or (date.fromisoformat(note["date"]) - first).days < 20: return None          # Medicare's manual: about three weeks, while the risk remains
        return say if wounds else "Three weeks of watching and nothing new at the last visit"
    if need == "teaching":
        m = BACK.findall(note["text"]); got = [(COUNT.get(x.lower()), COUNT.get(y.lower())) for x, y in m]
        if got and all(x is not None and y for x, y in got) and all(3 * x >= 2 * y for x, y in got): x, y = got[-1]; return f"{x} of {y} teaching points said back"
    return None

@works("need-standing")
def standing(p, ag):
    """Each skilled need as true, ending or ended, with the finding behind it, and what one reviewer or clinician decided."""
    said = papers(p); wounds = {}
    for r in p.made["wound"]:
        if not r.body["site"].lower().startswith("pressure"): wounds.setdefault(r.body["site"].lower(), []).append(r.body)
    for l in wounds.values(): l.sort(key=lambda b: b["date"])
    for r in p.made["skilled-need-on-a-patient"]:
        b = r.body; ds = [d for d, n in WHO.items() if n.lower() in b["discipline"].lower()]; notes = [dict(date=v["date"], visit=v.key, text=said[v.key][0], who=v["staff_id"]) for d in ds for v in made(p, d) if v.key in said and v["visit_type"] != "AIDE_SUP"]; notes.sort(key=lambda n: n["date"])
        last = notes[-1] if notes else None; f = b["findings"][-1] if b["findings"] else None; words = f and f["words"]; choice = p.get("skilled-need-on-a-patient", r.key); chose = choice and choice["decided_by"]; said_on = chose and str(chose.get("date"))[:10]
        stands = {"Active": "True", "Ended": "Ended", "Waiting for a reviewer": "Fits nothing"}.get(b["state"]) or ("Not confirmed" if b["state"] == "Not shown lately" else b["state"])
        if stands == "True" and last and (end := closing(p, b["kind"], ds[0], last, date.fromisoformat(notes[0]["date"]), wounds)): stands, words = "Ending", end
        if choice and choice["state"] and (b["kind"] == "fits_nothing" or not last or last["date"] <= said_on): stands, words = choice["state"], (choice["findings"] or [{}])[-1].get("words") or words
        yield r.key, dict(need_id=r.key, patient=p.id, kind=b["kind"], discipline=b["discipline"], by=ds, stands=stands, words=words, last_date=last and last["date"], last_visit=last and last["visit"], ends_when=b["ends_when"], decided=chose, claim_waits=stands == "Fits nothing")

# ---- What counts as success (HH-667)

@works("episode-goal")
def goals(p, ag):
    """One for each stretch of care: the goal from the plan the clinician who started care wrote, or the one a clinician set. Changing it keeps every
    one before. No result at all until 31 days after discharge."""
    if p.bad: return          # the chart already says it couldn't be worked out
    b = book(p, ag); kinds = {r.body["kind"] for r in p.made["skilled-need-on-a-patient"]}
    for n, ep in enumerate(b.eps, 1):
        key = f"{p.id}-E{n}"; mine = p.get("episode-goal", key); o = next((o for o in b.orders if o["kind"] == "Plan of care" and day(o["taken"]) >= ep.soc and "Goals:" in (o["text"] or "")), None); m = o and re.search(r"Goals: ([^.]+)\.", o["text"]); words = [x.strip()[:1].upper() + x.strip()[1:] for x in m[1].split(";")] if m else []
        first = dict(goal=HOLD if "maintenance_therapy" in kinds else REACH, words=words, by=o and o["taken_by"], at=o and o["taken"], why="Read from the plan of care" + (". It takes a therapist to keep function safe" if "maintenance_therapy" in kinds else ""), record=["orders", o.key] if o else None)
        kept = [first] if o else []; kept += [dict({"goal": x["goal"], "words": x.get("words") or words, "by": x["by"], "at": x["at"], "why": x["why"], "record": None}) for _, x in (mine.parts if mine else ())]
        now = kept[-1] if kept else None; body = dict(patient=p.id, episode=n, started=text(ep.soc), ended=text(ep.end), goal=now and now["goal"], words=now["words"] if now else [], set_by=now and now["by"], set_at=now and now["at"], locked=bool(now), kept=kept, result=None, result_day=None)
        body["so_far"] = so_far(p, ag, b) if ep is b.eps[-1] and not ep.end else []; body["said"] = wants(p, ag, ep)
        if ep.end: body.update(ending=ep.why, **outcome(p, b, ep, now))
        yield key, body

def outcome(p, b, ep, goal):
    """How it went, each thing by itself, and only once the 31 days are over."""
    opens = shift(ep.end, RESULT_DAY)
    if ep.why != "the patient was discharged": return dict(result_day=None, result=dict(says=f"There's no result, because {ep.why}", parts=[]))
    if p.today < opens: return dict(result_day=text(opens), result=None)
    after = next((r for r in p.all("after-discharge") if day(r["discharged"]) == ep.end), None); f = function(p, b, ep); s, e, x = f["start"], f["end"], f["expected"]; g = goal and goal["goal"]
    if g == HOLD: met = None if not s or not e else e["total"] >= s["total"]; say = "Nobody scored function at both ends" if met is None else f"Function was {s['total']} at the start and {e['total']} at the end"
    elif g == REACH: met = None if not e or x["score"] is None else e["total"] >= x["score"]; say = "Nobody scored function at discharge" if not e else f"Function was {e['total']} at discharge, and FAITH can't work out what was expected" if x["score"] is None else f"Function was {e['total']} at discharge, against {x['score']:g} expected"
    else: met, say = None, "Whether the comfort and safety goals were kept is for the family and the team to say"
    stay = after and after["unplanned_hospital_stay"]; stays = [s_ for s_ in ep.stays]; weeks = [r.body for r in p.made["clock"] if r.body.get("ordered") and text(ep.soc) <= r.body["opened_at"][:10] <= text(ep.end)]; short = sum(max(0, int(w["ordered"]) - int(w["made"])) for w in weeks)
    left = [r.body for r in p.made["need-standing"] if r.body["stands"] == "Fits nothing"]
    return dict(result_day=text(opens), result=dict(met=met, says=say, parts=[
        dict(name="Hospital stays", says=(f"{many(len(stays), 'stay')} during care. " if stays else "None during care. ") + (f"An unplanned stay on {short_day(stay)}, after discharge." if stay else "None in the 31 days after." if after else "Nobody recorded the 31 days after."), good=not stays and not stay if after else None),
        dict(name="Ordered visits", says=f"{sum(int(w['made']) for w in weeks)} of {sum(int(w['ordered']) for w in weeks)} ordered visits were made" if weeks else "No order gives a number of visits", good=not short if weeks else None),
        dict(name="Skilled needs", says="One was never settled by a reviewer" if left else "Each one was ended or answered", good=not left)]))

def function(p, b, ep):
    """The ten items at the start, the latest and the end, and what Medicare's formula expects. Only what a clinician scored is ever here."""
    tests = [t for t in b.tests if t["function_scores"] and ep.soc <= day(t["completed"]) and (not ep.next or day(t["completed"]) < ep.next)]; one = lambda t: t and dict(assessment=t.key, date=t["completed"], reason=t["reason_name"], by=t["staff_id"], items=t["function_scores"], total=expected.total(t["function_scores"]))
    first = next((t for t in tests if t["reason"] in (1, 3)), None); end = next((t for t in reversed(tests) if t["reason"] == 9), None); extra = p.get("function-answers", f"{p.id}-E{b.eps.index(ep) + 1}")
    if not first: return dict(start=None, latest=one(tests[-1]) if tests else None, end=one(end), expected=dict(score=None, source=None, missing=["The ten scores at the start"], terms=[]), all=[one(t) for t in tests])
    born = p.info["birth_date"]; soc = ep.soc; age = soc.year - int(born[:4]) - ((soc.month, soc.day) < (int(born[5:7]), int(born[8:10]))) if born else None
    known = dict(extra.body["answers"], age=age) if extra else dict(age=age); r = expected.expected(known, first["function_scores"]); chart = first["expected_function_at_discharge"]
    x = dict(score=float(r.score), source="formula", terms=r.terms, missing=[], version=r.version, chart=chart) if r.score is not None else dict(score=chart, source="chart" if chart is not None else None, terms=[], missing=r.missing, version=r.version, chart=chart)
    return dict(start=one(first), latest=one(tests[-1]), end=one(end), expected=x, all=[one(t) for t in tests])

@works("function")
def functions(p, ag):
    if p.bad: return
    b = book(p, ag)
    for n, ep in enumerate(b.eps, 1):
        f = function(p, b, ep); last = next((t["reason"] for t in reversed(b.tests) if ep.end and ep.soc <= day(t["completed"])), None)
        f["left_out"] = expected.left_out(last, (ep.end - ep.soc).days if ep.end else None, codes=[d["code"] for o in b.orders for d in o["diagnoses"] or ()]) if ep.end else None
        yield f"{p.id}-E{n}", dict(patient=p.id, episode=n, started=text(ep.soc), ended=text(ep.end), **f)

def book(p, ag):
    """The same book the clocks used, made once for each patient."""
    b = getattr(p, "book", None)
    if b is None: b = p.book = Book(p, ag)
    return b

# ---- Walking, against the plan's own goal

def walking(p, ag, b):
    """Each measured walk and the goal in the plan: (goal, [(date, feet, who, visit)])."""
    ep = b.eps[-1]; o = next((o for o in reversed(b.orders) if re.search(r"walk (\d+) feet", o["text"] or "") and day(o["taken"]) >= ep.soc), None); goal = o and int(re.search(r"walk (\d+) feet", o["text"])[1])
    return goal, sorted((r.body["date"], int(r.body["values"]["walked"]), r.body["who"], r.body["visit"]) for r in p.made["reading"] if r.body["values"].get("walked") and r.body["date"] >= text(ep.soc))

# ---- The list

def row(p, ag, checked, key, what, why, by, whom, way, closes, step, *, words=None, jobs=(), state="open", record=None, started=None, sources=(CHART,), sort=None, kind=None, counted=None, did=None, **more):
    """One line. by: when it's due, as a time or a day, or None. words: how a person says when."""
    k = f"{p.id}:need:{key}"; mine = p.get("need-line", k); late = state == "overdue"
    if mine: whom, way = mine["from_whom"] or whom, mine["whats_in_the_way"] or way
    n = lambda d: short_day(text(d)); when = words or ("No date is set for it" if not by else f"Was due {n(by)}" if late else f"By {n(by)}")
    return k, dict(line_id=k, patient=p.id, what=what, why=why, by_when=dict(at=text(by), words=when, counted=counted), from_whom=whom, whats_in_the_way=way, closed_by=dict(needs=closes, did=did), step=step, started_at=started or dict(step=step, who=None), source_checked={s: dict(at=text(checked[s][0]), answering=checked[s][1]) for s in sources},
        state=state, record=record, jobs=sorted(set(jobs)), sort=sort or text(by) or "9999", kind=kind or key.split(":")[0], **more)

def past(iso, now): return iso and iso <= text(now)

def unread(p, ag):
    """A record that doesn't read right. An empty list would look like nothing is needed, so one line says what happened (HH-663)."""
    yield row(p, ag, feeds(ag), "unread", "Fix a record FAITH can't read", "One of this patient's records doesn't read right, so FAITH can't work out the rest of this list.", None, desk(ag, "Patient care manager", p.branch), "A record with something missing or out of place", "The record is corrected in the chart", "visits", words="Today", state="can't tell", jobs=["Patient care manager", "Information systems lead"], sort="0", kind="feed")

@works("need-line")
def needs(p, ag):
    """Every line on this patient's list, the late ones first, then by the day they're due."""
    ck = feeds(ag); out = []
    if p.bad: yield from unread(p, ag); return
    b = book(p, ag); status = p.made["patient-day"][0].body["status"] if p.made["patient-day"] else ""; manager = person(ag, b.manager) or desk(ag, "Patient care manager", p.branch); add = lambda *a, **k: out.append(row(p, ag, ck, *a, **k)); here = status in ("On service", "In the hospital", "Starting")
    active = b.eps and not b.eps[-1].end

    if not ck[CHART][1]:          # nothing below can be trusted to be whole, so the first line says so and every other one carries it
        t = ck[CHART][0]; add("chart", "Find out what's changed since the chart stopped answering", f"FAITH last read the chart {short_day(t)} at {clock_time(t)}. Anything done since then isn't on this list.", None, desk(ag, "Information systems lead", p.branch), "The chart isn't answering", "The chart answers and FAITH reads what it missed", "visits", words="As soon as the chart answers", state="can't tell", jobs=["Information systems lead"], sort="0", kind="feed")

    for page, deadline, detail in bookings.unresolved(p):
        add(f"booking:{page.key}", "Confirm the visit time", f"The times differ. {detail}.",
            deadline.isoformat(timespec="minutes"), desk(ag, "Scheduler", p.branch),
            "The three times do not match", "The patient, clinician and calendar agree on the same visit time",
            "visits", jobs=["Scheduler"], record=["documents", page.key], sources=(SCHEDULE, CHART),
            state="overdue" if deadline <= p.now else "open", kind="booking", opened_at=text(page.first_known))

    # Two accounts of what's usual
    for item, clin, run in usual(p, ag):
        aide = person(ag, run[-1]["who"]); me = person(ag, clin["who"]); today = clin["date"] == p.today.isoformat(); v = p.get("visits", clin["visit"]); there = today and v and v["status"] != "done"
        add(f"usual:{item}:{clin['visit']}", f"Settle how much help is usual with {lower(ITEM[item])}", f"{me['name']} wrote “{clin['words']}”. {aide['name'] if aide else 'The aide'} has helped by hand on {len(run)} visits in a row, last on {short_day(run[-1]['date'])}. Medicare scores what's usual, not the best day.", p.today if today else clin["date"], me, "Two accounts disagree",
            "What's usual in each part of the day, written by a clinician", "visits", words=f"Before the {TODAY.get(v['discipline'], 'clinician')} leaves today" if there else None, state="due soon" if today else "overdue", record=["visits", clin["visit"]], jobs=[me["role"]], kind="usual", sort=text(p.today) + "T00", voices=dict(
                documentation=dict(says=f"The aide has helped by hand on {len(run)} visits in a row", at=run[-1]["at"], **{"from": aide and aide["name"]}), order=orders_say(p, "AIDE"), clinician=dict(says=clin["words"], at=clin["at"], **{"from": me["name"]}), twins=dict(says="Medicare scores what's usual, not the best day. These two can't both describe the usual.", at=None, **{"from": "Medicare's twin"})), against=[dict(date=t["date"], words=t["words"], visit=t["visit"]) for t in run], item=item)

    # What the clocks say is open. A question for the whole agency isn't about this patient, so it isn't here
    short = {}
    for r in p.made["clock"]:
        c = r.body
        if c["state"] in ("done on time", "done late") and c["done_at"] and c.get("ordered") is None and 0 <= (p.today - day(c["done_at"])).days <= SHOWN_DONE:          # what closed it stays in sight for two weeks
            a_, m_ = clock(p, ag, b, r.key, c, manager), dict(clock_more(p, ag, b, c), **of_clock(c, r.key)); add(*a_, **dict(m_, state="done", did=f"{a_[6]}, {short_day(c['done_at'])}" + (f". It was {c['late_by']} late" if c["late_by"] else ""), words=short_day(c["done_at"]), sort=c["done_at"], choices=[])); continue
        if c["state"] not in OPEN or c.get("asks") and not c.get("confirm") or c["limit"] in ("order-reminder-1", "order-reminder-2"): continue
        if c.get("ordered") is not None:          # a week of visits
            short.setdefault(c["name"].split(",")[0], []).append((r.key, c)); continue
        add(*clock(p, ag, b, r.key, c, manager), **clock_more(p, ag, b, c), **of_clock(c, r.key))
    for name, l in short.items(): out += weeks(p, ag, ck, b, name, l)

    # Is each discipline still needed, asked only when nothing else would keep it coming
    by = {}
    for r in p.made["need-standing"]:
        for d in r.body["by"][:1]: by.setdefault(d, []).append(r.body)
        if r.body["stands"] == "Fits nothing" and here:
            add("fits-nothing", "A reviewer decides on care that matches no known skilled need", f"The record says: “{(r.body['words'] or '').rstrip('.')}”. That isn't the same as not covered.", None, desk(ag, "Director of nursing", p.branch), "Nobody has reviewed it yet. The claim waits and care goes on.", "The reviewer's answer to Medicare's own questions", "claim", words="Before the next claim", state="open", jobs=["Director of nursing", "Quality lead"], record=["skilled-need-on-a-patient", r.body["need_id"]], kind="fits", sort=text(p.today) + "T99", started=dict(step="claim", who=None))
    if active and status == "On service":
        for d, l in by.items():
            if made(p, d) and made(p, d)[-1]["visit_type"] == "DISC_DC" and not ahead(p, d): continue          # that discipline said goodbye, so there's nothing left to ask
            if d in ("SN", "PT", "OT", "ST") and all(n["stands"] in ("Ending", "Ended") and not decided(n) for n in l): add(*still(p, ag, d, l, manager), **still_more(p, ag, d, l))

    # The plan, the referral, and parts of the record that don't match
    for r in p.made["plan-answer"]:
        c = r.body; due = c.get("ask_by") or (c.get("waiting") or {}).get("due")
        if c["pays"] == "first" and here and c["state"] in ("ask now", "waiting for an answer", "approval ran out", "visits past approval", "not known") and (active or status == "Starting"):
            wait = c.get("waiting") or {}; visit = wait.get("before_visit")
            by_visit = visit and (not due or visit[:10] <= due[:10])
            if by_visit: due = visit
            late = c["state"] in ("approval ran out", "visits past approval") or past(due, p.now if due and "T" in due else p.today - timedelta(1))
            record = ["documents", wait["document"]] if wait.get("document") else ["authorizations", c["auth_id"]] if c.get("auth_id") else None
            add(f"plan:{c['payer_id']}", {"waiting for an answer": "The plan's answer on more visits", "not known": "Find out what the plan needs"}.get(c["state"], "The plan's approval for more visits"), c["next"], due, desk(ag, "Authorization clerk", p.branch), "Waiting on the plan" if wait else "Nobody has asked the plan yet", "The plan's written approval", "claim", state="overdue" if late else "open", jobs=["Authorization clerk"], sources=(PLAN,), record=record, kind="plan", words="Before the next visit" if by_visit or not due else None, **(mark("visits_past_approval", f"{r.key}-visits_past_approval") if c["over"] else {}))
    if status in ("Referred", "Accepted", "Starting", "Waiting"):
        for r in p.made["mismatch-referral"]:
            c = r.body
            if c["state"] == "open": add(f"referral:{r.key}", "Settle a mismatch in the referral", c["sentence"], c.get("due") and str(c["due"])[:16], desk(ag, "Intake nurse", p.branch), "Two pages don't agree", c["closes_with"], "referral", state="overdue" if past(c.get("due"), p.now) else "open", jobs=["Intake nurse", "Intake coordinator"], sources=(REFERRAL,), record=["referrals", r.key.rsplit("-", 1)[0]], words=None if c.get("due") else "Before the first visit", kind="referral", started=dict(step="referral", who=c.get("side")), **mark(c["flag"], r.key))
    for r in p.made["referral-step"]:          # The agency's own steps in intake
        c = r.body
        if c["state"] in ("open", "late", "asked again", "can't tell"): add(f"own:{r.key}", c["name"], f"{c['asks'].rstrip('.')}. {c['why']}", c["due"], c["who"], "Nobody could tell yet" if c["state"] == "can't tell" else "Nobody has done it yet", c["closes"], "referral", state="overdue" if c["state"] == "late" or c["late"] else "can't tell" if c["state"] == "can't tell" else "open", jobs=[c["owner"], c["backup"]], sources=(REFERRAL,), record=["referrals", c["referral"]], words=None if c["due"] else "When somebody says yes" if c["with_"] else "No time set", kind="referral", started=dict(step="referral", who=None))
    if here:
        for r in p.made["mismatch-visit"]:
            c = r.body
            if c["state"] == "open": who = next((x for x in (clinician(p, ag, d) for d in WHO) if x and x["name"] == c["who"]), None) or (manager if c["who"] == "Patient care manager" else dict(person=None, name=c["who"], role=None)); add(f"mismatch:{r.key}", {"scores_contradict": "Settle a score that doesn't match the notes", "note_copied_forward": "Check vital signs that repeat exactly", "wrong_person_did_assessment": "An assessment by someone who may do it", "need_ended_visits_went_on": "Name the skilled need, or end the visits"}.get(c["flag"], "Settle a mismatch in the notes"), c["sentence"], None, who, "Two parts of the record don't agree", c["closes_with"], "visits", words="Before the claim", state="open", jobs=[x for x in [who["role"]] if x], record=["visits", c["visit"]] if c["visit"] else None, kind="mismatch", sort=c["opened_at"][:10], **mark(c["flag"], r.key))
    if here: between(p, ag, b, manager, add)
    for r in p.made["mismatch-claim"]:          # these stay after care ends, because the record still has a hole in it. Nothing here says what it's worth
        c = r.body
        if c["state"] != "open": continue
        if c["flag"] == "unsigned_note_on_claim": v = p.get("visits", c["visit"]); add(f"unsigned:{r.key}", f"Settle the unsigned note from {short_day(v['date'])}", f"{c['sentence'].split(' is on a claim')[0]} has {'a note nobody signed' if 'signed' in c['sentence'] else 'no note in the chart'}.", v["date"], person(ag, c["person"]) or manager, "The note was never signed", "The person who wrote it signs a statement that it's theirs, or the visit comes off the claim", "visits", state="overdue", record=["visits", c["visit"]], jobs=[(person(ag, c["person"]) or manager)["role"]], kind="note", sort=v["date"], visit=c["visit"], **mark(c["flag"], r.key))
        else: add(f"code:{r.key}", "Find a provider's words for a diagnosis on the plan", c["sentence"], None, desk(ag, "Coder", p.branch), "No provider wrote it", c["closes_with"], "claim", words="Before the claim", jobs=["Coder"], record=["orders", c["order"]], kind="mismatch", sort=c["opened_at"][:10], code=c["code"], **mark(c["flag"], r.key))
    for r in p.made["way-out"]:          # Medicare says the patient gets this notice, on paper, at least 2 days before everything ends
        c = r.body
        if c["planned"] and c.get("notice_by"): v = c["on_the_way"] and p.get("visits", c["on_the_way"]); add(f"ending-notice:{r.key}", "Give the notice that care is ending", f"The last visit is {short_day(c['end'])}. The patient gets the notice and signs it by {short_day(c['notice_by'])}, so there's time to ask for a review.", c["notice_by"], clinician(p, ag, "SN") or clinician(p, ag, "PT") or manager, "Nobody has given it yet", "The signed notice, on file", "discharge", state="overdue" if c["notice_by"] < text(p.today) else "open", jobs=["RN", "PT", "OT", "ST", "Patient care manager"], record=v and ["visits", v.key], kind="coverage-ending-notice", sort=c["notice_by"])
    if not p.bad:          # a visit that was made and has no signed note by the end of the next day. Once it's on a claim the line above has it
        on_claim = {i for c in p.all("claims") for i in c["visit_ids"] or ()}
        for v, d in unsigned(p, [v.key for v in b.done if v["visit_type"] != "NOT_ADMITTED" and v.key not in on_claim and day(v["date"]) < p.today]):
            w = person(ag, v["staff_id"]) or manager; due = shift(day(v["date"]), 1)
            add(f"unwritten:{v.key}", f"Finish the note from {short_day(v['date'])}", f"The {visit_words(v)} was made and {'its note isn' + chr(39) + 't signed' if d else 'there' + chr(39) + 's no note in the chart'}.", text(due), w, "The note isn't signed", "The person who made the visit signs its note", "visits", state="overdue" if p.today > due else "open", record=["visits", v.key], jobs=[w["role"]], kind="note", sort=v["date"], visit=v.key)
    still_ = quiet(ag); real = {(b["flag"], b["row"]) for b in p.all("flag-judgment") if b["real"]}; p.hushed = [x for x in out if x[1].get("flag") in still_ and x[1]["state"] != "done" and (x[1]["flag"], x[1]["flag_row"]) not in real]; out = [x for x in out if x not in p.hushed]          # a kind that's wrong too often stops taking anybody's time, and waits on the quiet list, except for one somebody said matters (HH-671, HH-363)
    yield from sorted(out, key=lambda x: (x[1]["kind"] != "feed", x[1]["state"] != "overdue", x[1]["sort"], x[0]))

def apart_says(m, on, off):
    """Where a medicine is and isn't. When it's everywhere and the dose isn't the same, what each place says."""
    if m.get("report"): return m["report"]["words"]
    home, quote = m["home"] or {}, lambda l: " and ".join(f"“{w.rstrip('.')}”" for w in l); says = [(n, l) for n, l in (("the hospital's list", [(m["hospital"] or {}).get("words")]), ("the office's list", [(m["office"] or {}).get("words")]), ("the bottle in the home", home.get("words") or [])) if any(l)]
    if home.get("apart") and m["stopped"]: return f"It was stopped {short_day(m['stopped'])}, and it's in the home{': ' + quote(home['words']) if home.get('words') else ''}."
    if says and (home.get("apart") or not off): t = " and ".join(f"{n} says {quote(l)}" for n, l in says); t = f"it should be {quote([m['now'] or m['medicine']])}, and {t}" if len(says) == 1 and home.get("apart") else t; return t[0].upper() + t[1:] + "."
    return f"It's {' and '.join(('on ' if x.startswith('the') else '') + x for x in on) or 'on no list'}" + (f" and not {' or '.join(('on ' if x.startswith('the') else '') + x for x in off)}." if off else ".")

def between(p, ag, b, manager, add):
    """What came up between the visits: a hold nobody confirmed, medicines that don't agree, supplies that aren't there, a plan that changed, and what somebody noticed."""
    nurse = clinician(p, ag, "SN", False) or clinician(p, ag, b.eps[-1].first["discipline"] if b.eps else "SN") or manager; today = text(p.today); late = lambda d: "overdue" if d and d[:10] < today else "open"
    for r in p.made["hospital-path"]:
        s = r.body
        if s["hold"] == "ask": add(f"hold:{r.key}", f"Hold {many(len(s['visits']), 'visit')} while they're in the hospital", f"FAITH heard {short_day(s['learned'])} that they were admitted {short_day(s['start'])}. {'It' if len(s['visits']) == 1 else 'They'} would be made to an empty house.", today, desk(ag, "Scheduler", p.branch), "Nobody has confirmed the hold", "A person confirms the hold, or says why the visits stand", "visits", state="due soon", jobs=["Scheduler", "Patient care manager"], record=["hospital-stays", r.key], kind="hold", sort=today + "T00")
    apart = [r for r in p.made["medicine-line"] if r.body["state"] in ("open", "asked")]; two = next((r.key for r in p.made["mismatch-referral"] if r.body["flag"] == "medicine_lists_disagree"), None)
    # An imported chart can contain the source pages before it has individual medicine records.
    # Keep the task visible after intake. Once those rows arrive they carry their own tasks.
    for r in p.made["mismatch-referral"]:
        c = r.body
        if not c.get("reports") or c["state"] != "open" or p.made["patient-day"][0].body["status"] == "Starting": continue
        for drug, report in c["reports"].items():
            if any(m.body["name"] == drug for m in apart): continue
            due = report["at"][:10]
            add(f"medicine-report:{r.key}:{drug}", f"Check {drug} with the prescriber", report["words"], due, nurse, "The sources differ", c["closes_with"], "referral", state=late(due) if due != today else "due soon", jobs=["RN", "Patient care manager"], record=["documents", report["pages"][0]["doc_id"]], kind="medicine-report", sources=(REFERRAL, CHART), **mark(c["flag"], r.key))
    for r in sorted(apart, key=lambda r: not r.body["high_risk"]):
        m = r.body; on = [n for n, k in (("the hospital's list", "hospital"), ("the office's list", "office"), ("in the home", "home")) if m[k] and m[k]["on"]]; off = [n for n, k in (("the hospital's list", "hospital"), ("the office's list", "office"), ("in the home", "home")) if m[k] and not m[k]["on"]]; due = m["opened_at"][:10]
        add(f"medicine:{r.key}", f"Settle {m['name']} with the doctor", apart_says(m, on, off) + (f" It's a {m['group']}, and taking it twice or not at all can do harm." if m["high_risk"] else ""), due, nurse, f"Asked {short_day(m['asked']['at'])}, no answer yet" if m["asked"] else "Nobody has asked the doctor", "The prescriber's answer, written down", "referral", state=late(due) if due != today else "due soon", jobs=["RN", "LPN", "PT", "Patient care manager"], record=["medicines", r.key], kind="medicine", sources=(REFERRAL, CHART), **(mark("medicine_lists_disagree", two) if two and m["hospital"] and m["office"] and m["hospital"]["on"] != m["office"]["on"] else {}))
    for r in p.made["supply-need"]:
        s = r.body
        if s["state"] == "asked": add(f"supply:{r.key}", f"Order the {lower(s['item'])}", f"{ag.name(s['asked_by']) or 'Somebody'} asked {short_day(s['asked'])}, and it's needed by {short_day(s['needed_by'])}.", s["needed_by"], desk(ag, "Supply clerk", p.branch), "Nobody has ordered it", "The order, or why it isn't needed", "visits", state=late(s["needed_by"]) if s["needed_by"] < today else "due soon", record=["supplies", r.key], jobs=["Supply clerk"], kind="supply", sources=(PLAN,))
        if s["state"] == "missing": add(f"supply:{r.key}", f"Get the {lower(s['item'])} to the home", f"{s['supplier'] or 'The supplier'} was asked {short_day(s['ordered'])} for {short_day(s['needed_by'])}, and nothing says it came." + (f" The visit on {short_day(s['visit_date'])} needs it." if s["visit_date"] and s["visit_date"] >= today else ""), s["needed_by"], desk(ag, "Supply clerk", p.branch), "It hasn't arrived", "The day it came", "visits", state=late(s["needed_by"]) if s["needed_by"] < today else "due soon", jobs=["Supply clerk", "RN", "Scheduler"], record=["supplies", r.key], kind="supply")
    for soc, first, last, vs in unbilled(p, book(p, ag)) if not p.bad else ():
        add(f"claim:{text(first)}", f"Make the claim for {short_day(first)} to {short_day(last)}", f"The {many((last - first).days + 1, 'day')} ended {short_day(last)} with {many(len(vs), 'visit')} made, and no claim is on file.", text(shift(last, 1)), desk(ag, "Biller", p.branch), "Nobody has made it", "A claim on file for these dates", "claim", jobs=["Biller", "Billing lead"], record=["patients", p.id])
    for r in p.made["coverage-check"]:
        for c in r.body["untold"]: add(f"coverage:{c['check']}", "Tell billing the coverage changed", c["words"], str(c["at"])[:10], desk(ag, "Authorization clerk", p.branch), "Billing hasn't heard", "Billing says it has the change", "claim", state=late(str(c["at"])) if str(c["at"])[:10] < today else "due soon", jobs=["Authorization clerk", "Biller", "Billing lead"], record=["eligibility-checks", c["check"]], kind="coverage", sources=(PLAN,))
    for r in p.made["concern"]:
        c = r.body
        if alert := c.get("chart_alert"):
            if c["state"] != "closed":
                add(f"concern:{r.key}", alert["title"], alert["sentence"], c["due"], c["owner"] or manager,
                    "Waiting for the nurse's findings", alert["closes"], "visits",
                    state="overdue" if c["state"] == "overdue" else "due soon" if c["urgent"] else "open",
                    jobs=["RN", "Patient care manager"], record=["concern", r.key], kind="concern",
                    words="Now" if alert["kind"] == "chart-emergency" else "By " + c["due"].replace("T", " "))
            continue
        if c["state"] in ("open", "overdue"): add(f"concern:{r.key}", (f"Look into the {lower(c['where'])}" if c["where"] else f"Answer a concern about {c['what'][0]}" if c["what"] else "Answer a concern"), f"“{c['words'].rstrip('.')}.” {many(len(c['reports']), 'report')}" + (f", the last on {short_day(c['last_at'][:10])}." if len(c["reports"]) > 1 else f", {short_day(c['opened_at'][:10])}."), c["due"] and c["due"][:10], c["owner"] or manager, "They have it" if c["accepted"] else "Nobody has answered it yet", "What was found and what was done", "visits", state="overdue" if c["state"] == "overdue" else "due soon" if c["urgent"] else "open", jobs=[x for x in [(c["owner"] or {}).get("role"), "Patient care manager"] if x], record=["concern", r.key], kind="concern")
    for r in p.made["mismatch-between"]:
        c = r.body
        if c["flag"] == "goal_said_met_and_not_met" and c["state"] == "open": add(f"mismatch:{r.key}", "Settle whether the walking goal was met", c["sentence"], None, manager, "Two notes don't agree", c["closes_with"], "visits", words="Before the claim", jobs=["Patient care manager"], record=["visits", c["visit"]] if c["visit"] else None, kind="mismatch", sort=c["opened_at"][:10], **mark(c["flag"], r.key))

def decided(n):
    """A clinician already answered since the last visit."""
    return bool(n["decided"]) and (not n["last_date"] or str(n["decided"].get("date"))[:10] >= n["last_date"])

def orders_say(p, disc):
    o = next((o for o in sorted(p.all("orders"), key=lambda o: o["taken"] or "", reverse=True) if any(f["discipline"] == disc for f in o["frequencies"] or ())), None)
    m = o and re.search(rf"{DISCIPLINE[disc]} ([^;.]+)", o["text"] or ""); return dict(says=f"{DISCIPLINE[disc]} {m[1]}", at=o["taken"], **{"from": o["kind"]}) if m else dict(blank="No order says how much help")

def clock(p, ag, b, key, c, manager):
    """The words for one open date."""
    lim, role = c["limit"], next(iter(c["who"] or ()), None); disc = {"PT": "PT", "OT": "OT", "ST": "ST"}.get(role); owner = person(ag, c["owner"])
    if lim == "recertification": what, whom = "Decide on recertification or discharge", dict(owner or manager, also="the therapist and the doctor")
    elif lim in ("order-sent", "order-late"):
        o = p.get("orders", key.rsplit(":", 1)[1]); what, whom = signature(p, ag, o, lim), desk(ag, "Orders clerk", p.branch) if lim == "order-sent" else dict(doctor(ag, o), also=f"asked by {ag.name(o['taken_by'])}")
    elif lim == "face-to-face": what, whom = "A doctor's visit about the reason for home health", dict(desk(ag, "Intake nurse", p.branch), also="asks the doctor's office")
    elif lim == "certification-period": what, whom = "The order to go on past day 60", owner or manager
    elif lim == "notice-of-admission": what, whom = "Medicare's notice that care started", desk(ag, "Biller", p.branch)
    elif ":plan-written:" in f":{key}": what, whom = "Write down the plan of care the doctor ordered", owner or manager
    elif lim == "call-after-discharge": what, whom = "The call after discharge", clinician(p, ag, "SN") or owner
    else: what, whom = c["name"], (clinician(p, ag, disc) if disc else None) or owner or (manager if role == "Patient care manager" else dict(person=None, name=role or "The care team", role=role))
    due = c["due"] and (c["due"][:10] if c["due"][11:16] in ("23:59", "00:00", "") else c["due"][:16])
    closes = ("The completed visit note or a documented missed visit with the doctor notified" if c.get("verify_visit") else
              CLOSES.get(lim, "The visit, written up" if c.get("visit_type") else "The record of it in the chart"))
    return f"clock:{key}", what, c["why"], due, whom, way(p, c, disc), closes, STEP.get(lim, "visits")

def clock_more(p, ag, b, c):
    n = c["opens_on"]; day56 = c["limit"] == "recertification" and c["state"] == "open"; rec = c["based_on"][0] if c["based_on"] else None
    runs = c["limit"] == "order-late" and c["state"] in ("open", "due soon") and rec and before_they_run_out(p, b, p.get("orders", rec[1]))
    return dict(state=c["state"], record=rec, jobs=["Orders clerk", "Patient care manager"] if c["limit"].startswith("order") else c["who"] or [], kind=c["limit"] or "clock", counted=c["opened_by"] and f"Counted from {short_day(c['opened_at'])}: {lower(c['opened_by'])}", words=f"Before day {episode_day(b.eps[-1].soc, day(n))}, {short_day(n)}" if day56 and b.eps and n else f"{runs}, and by {short_day(c['due'][:10])} at the latest" if runs else None, choices=c.get("choices") or [], clock=c["name"], sources=(CHART,) if c["limit"] != "face-to-face" else (REFERRAL, CHART))

def doctor(ag, o): d = o and ag.get("practitioners", o["prescriber"]); return dict(person=o and o["prescriber"], name=d["name"] if d else "The doctor", role=None)
def more_of(o):
    """The discipline an order asks for more of, as its code, or None."""
    t = (o and o["text"] or "").strip(); d = next((k for k, n in DISCIPLINE.items() if t.lower().startswith(n.lower())), None); return d if d and re.search(r"\bmore\b|\bextend|continue", t, re.I) else None

def before_they_run_out(p, b, o):
    """An order for more visits is needed before the visits already ordered are used up, and that's often sooner than the 30 days."""
    d = more_of(o)
    if not d or not b.eps: return None
    ep = b.eps[-1]; n = sum(w[1] for w in b.plan(ep, but=o).get(d, ())); left = n - sum(v["discipline"] == d for v in ep.done)
    return None if not n else f"Before the last of the {left} visits left" if left > 1 else "Before the one visit left" if left == 1 else "Now. No visits are left on the order before it"

def signature(p, ag, o, lim):
    """An order, named by what it asks for."""
    more = more_of(o); d = DISCIPLINE.get(more)
    return ("Order for more " + lower(d) + " visits" if more else f"Signature on the {lower(o['kind'])} of {short_day(o['taken'])}" if o else "Signature on an order") if lim == "order-late" else f"Send the {lower(o['kind'])} of {short_day(o['taken'])} for signature"

def way(p, c, disc):
    lim = c["limit"]
    if c["state"] == "can't tell": return "The record doesn't settle it"
    if lim == "order-late": return "Waiting on a signature"
    if lim == "order-sent": return "It hasn't gone out yet"
    if lim == "recertification": return "Nothing. It isn't due yet" if c["state"] == "open" and c["opens_on"] and c["opens_on"] > p.today.isoformat() else "The assessment isn't done"
    if lim == "send-assessment": return "Medicare sent it back" if c.get("reply") == "Rejected" else "Nothing. It goes with the next batch" if c["state"] == "open" else "It hasn't gone"
    if lim == "face-to-face": return "No visit note in the record falls inside the window"
    if lim == "missed-visit-note":
        if c["state"] in ("done on time", "done late", "closed"): return "Nothing"
        if c.get("verify_visit"): return "No visit note has reached the chart yet"
        return "Check the reason and whether the doctor was notified"
    if c["visit_type"] or lim == "aide-supervision-skilled":
        v = ahead(p, disc or ("SN" if lim.startswith("aide-supervision") else None), roles=("PT", "OT", "ST", "RN"))
        if v and (not c["due"] or v["date"] <= c["due"][:10]): return f"Nothing. {'It can be done' if lim.startswith('aide') else 'A visit is set'} {'today' if v['date'] == p.today.isoformat() else short_day(v['date'])}"
        return "Nobody has scheduled it" if c["state"] != "open" else "Nothing yet. No visit is scheduled for it"
    return "Nobody has done it yet" if c["state"] != "open" else "Nothing"

def weeks(p, ag, ck, b, name, l):
    """Weeks of ordered visits, one line for each discipline: the ones past with no reason, and this week's when nothing is scheduled to meet it."""
    old = [(k, c) for k, c in l if c["state"] == "overdue"]; ask = [(k, c) for k, c in l if c.get("confirm")]; now = [(k, c) for k, c in l if c["state"] in ("due soon", "open") and c["opens_on"] <= p.today.isoformat()]; disc = l[0][0].split(":")[2]; svc = name.replace(" visits", "").lower()
    if old:
        n = sum(int(c["ordered"]) - int(c["made"]) - int(c["missed"]) for _, c in old); w = [short_day(c["opens_on"]) for _, c in old]
        yield row(p, ag, ck, f"missed:{disc}", f"Say why {many(n, svc + ' visit')} {'was' if n == 1 else 'were'}n't made", (old[0][1]["why"] if len(old) == 1 else f"{len(old)} weeks came up short, starting {', '.join(w[:-1])} and {w[-1]}, and nothing says why."), old[0][1]["due"][:10], clinician(p, ag, disc, False) or desk(ag, "Scheduler", p.branch), "No reason in the chart", "A missed-visit note with the reason, and word to the doctor", "visits", state="overdue", jobs=["Scheduler", *old[0][1]["who"]], record=["orders", old[0][1]["based_on"][0][1]], kind="missed", started=dict(step="visits", who=None), **mark("ordered_visit_not_made", f"{old[0][0].replace(':visits:', ':')}-ordered_visit_not_made"))
    for k, c in ask:
        extra = c["limit"] == "as-needed-orders"; what = f"Decide what covers the as-needed visit of {short_day(c['opened_at'])}" if extra else f"Decide how to count {svc} visits in the week of {short_day(c['opens_on'])}"
        yield row(p, ag, ck, f"week:{k}", what, c["why"], None, person(ag, b.manager) or desk(ag, "Patient care manager", p.branch), ("It's past what the order allows" if "outside the order" in c["why"] else "No order on file allows it") if extra else "The order doesn't say if a part week counts in full", "A clinician's choice, or an order" if extra else "A clinician's choice", "orders", words="At the next look at the plan", state="can't tell", jobs=["Patient care manager", "RN"], record=c["based_on"][0] if c["based_on"] else None, kind="as-needed" if extra else "week", choices=c["choices"], clock=c["name"])
    for k, c in now:
        left = int(c["ordered"]) - int(c["made"]) - int(c.get("missed") or 0); set_ = [v for v in p.all("visits") if v["status"] == "scheduled" and v["discipline"] == disc and p.today.isoformat() <= v["date"] <= c["due"][:10]]
        if left > len(set_) and c["state"] == "due soon" and ck[CHART][1]: yield row(p, ag, ck, f"week:{k}", f"{many(left - len(set_), svc + ' visit')} still to schedule this week", c["why"], c["due"][:10], desk(ag, "Scheduler", p.branch), "Nobody has scheduled it", "The visit is made", "visits", state="due soon", jobs=["Scheduler", *c["who"]], record=c["based_on"][0], kind="week")

def still(p, ag, d, l, manager):
    v = ahead(p, d); who = clinician(p, ag, d) or manager; soft = [n for n in l if n["stands"] == "Ending"]; kinds = "nurse" if d == "SN" else TODAY[d]
    found = "; ".join(dict.fromkeys(n["words"].rstrip(".") for n in (soft or l) if n["words"]))
    return f"still:{d}", f"Is a {kinds} still needed?", "At every visit FAITH asks if the reason for coming is still true. " + ("Every one is ended." if not soft else "What's left is close to done."), v and v["date"], who, found[:1].upper() + found[1:], "What still takes a nurse to do, or the end of nursing" if d == "SN" else "What still takes a therapist to do, or the end of therapy", "visits"
def still_more(p, ag, d, l):
    v = ahead(p, d); return dict(words=f"At the next {'nursing' if d == 'SN' else DISCIPLINE[d].lower()} visit" + (f", {'today' if v['date'] == p.today.isoformat() else short_day(v['date'])}" if v else ""), state="open", jobs=["RN"] if d == "SN" else [d], record=["visits", l[0]["last_visit"]] if l[0]["last_visit"] else None, kind="still", sort=v["date"] if v else text(shift(p.today, 7)), needs=[n["need_id"] for n in l])
needs.instead = unread          # when the list itself can't be worked out
needs.last = True

@works("quiet-line")
def kept_quiet(p, ag):
    """The lines of a kind that's quiet now, whole, so whoever would have had one can still find it and say it matters (HH-363, HH-671)."""
    for k, b in getattr(p, "hushed", ()): yield k.replace(":need:", ":quiet:"), b
kept_quiet.last = True

@works("needs-list")
def summary(p, ag):
    """What the top of the list says: how many are open, and when each source was last read. Nothing clinical is in it."""
    ck = feeds(ag); l = [r.body for r in p.made["need-line"] if r.body["state"] != "done"]
    yield p.id, dict(patient=p.id, open=len(l), late=sum(x["state"] == "overdue" for x in l), can_tell=not p.bad and all(ok for _, ok in ck.values()), unread=bool(p.bad), missing=[n for n, (_, ok) in ck.items() if not ok], checked={n: dict(at=text(t), answering=ok) for n, (t, ok) in ck.items()})
summary.last = True

def wants(p, ag, ep):
    """The last thing a clinician wrote down about what the patient wants, word for word. FAITH never turns it into a quote from the patient."""
    for v in reversed(made(p)):
        if day(v["date"]) < ep.soc or v.key not in (said := papers(p)): continue
        for s in sentences(said[v.key][0]):
            if WANTS.search(s): return dict(words=s.rstrip("."), at=v["date"], who=ag.name(v["staff_id"]), visit=v.key)
    return None

def so_far(p, ag, b):
    """How far along they are, in the plan's own numbers: the walk against its goal, and the therapy left on the order."""
    goal, w = walking(p, ag, b); say = []
    if goal and w: say.append(f"Walked {w[-1][1]} of the {goal} feet in the plan on {short_day(w[-1][0])}" + (f", up from {w[0][1]}" if len(w) > 1 and w[-1][1] > w[0][1] else ""))
    for d in ("PT", "OT", "ST"):
        n = sum(x[1] for x in b.eps[-1].plan.get(d) or []); done = sum(v["discipline"] == d for v in b.eps[-1].done)
        if n: say.append(f"{DISCIPLINE[d]} has {max(0, n - done)} of {n} visits left on the order")
    return say

# The office works the same list, and the database decides who sees which part. A scheduler, an orders clerk and an authorization clerk may
# read the lines their desk can close and none of the clinical ones. Intake reads what's open on the referral. The words are the same words.
OFFICE, FRONT = {"Scheduler", "Orders clerk", "Authorization clerk"}, {"Intake nurse", "Intake coordinator"}
def for_desk(p, kind, jobs):
    for r in p.made["need-line"]:
        if jobs & set(r.body["jobs"]) and r.body["state"] != "done": yield r.key.replace(":need:", f":{kind}:"), {k: v for k, v in r.body.items() if k not in ("voices", "against", "item")}
@works("work-line")
def for_office(p, ag): return for_desk(p, "work", OFFICE)
@works("intake-line")
def for_intake(p, ag): return for_desk(p, "intake", FRONT)
for_office.last = for_intake.last = True          # they copy from the finished list
