"""What a clinician needs before the door, and where the record of the visits doesn't agree with itself (HH-626, 629, 633, 641, 647, 648, 652).

    brief             one for each visit today: why home health, what changed, today's order, the last plan and the open question
    aide-tasks        the tasks on the aide's plan, or the ones on the last aide visit, with their date
    reading           the numbers taken on one visit, in the clinician's own words
    mismatch-visit    one item for one thing that doesn't match, in the same shape as mismatch-referral
rules/help-words.csv holds how people say how much help somebody needed, so a clinician can read and correct it."""
import csv, functools, os, re
from datetime import date, timedelta
from . import works, needs
from .. import adapt
from ..rules.dates import day
from ..rules.library import HERE, NoRule
from ..words import DISCIPLINE, SCORES, VISIT, short_day, a

ASSESSORS = {"RN", "PT", "OT", "ST"}
ITEM = dict(SCORES); SCORE = {6: "no help", 5: "only things set out", 4: "someone standing by or a steadying hand", 3: "less than half the work done by a helper", 2: "more than half the work done by a helper", 1: "all of it done for them"}
MEASURES = [("bp", "Blood pressure", r"blood pressure (\d+/\d+)", ""), ("pulse", "Pulse", r"\bpulse (\d+)", ""), ("breathing", "Breathing", r"\bbreathing (\d+)", "a minute"), ("temperature", "Temperature", r"\btemperature ([\d.]+)", "°F"), ("oxygen", "Oxygen", r"\boxygen (?:level |saturation )?(\d+)%?", "%"),
            ("weight", "Weight", r"\bweight ([\d.]+)", "pounds"), ("sugar", "Sugar", r"\bsugar ([\d.]+)", ""), ("pain", "Pain", r"\bpain (\d+)", "of 10"), ("walked", "Walked", r"\bwalked (\d+) (?:feet|ft)\b(?! and (?:came|walked) back)", "feet")]

@functools.lru_cache
def _words():
    with open(os.path.join(HERE, "help-words.csv"), encoding="utf-8", newline="") as h: rows = list(csv.DictReader(h))
    return [(r["name"], adapt.rx(adapt.cue(r["words"]))) for r in rows if r["kind"] == "item"], [(r["name"], adapt.rx(adapt.cue(r["words"])), int(r["low"]), int(r["high"])) for r in rows if r["kind"] == "help"]

@functools.lru_cache(100_000)
def helped(line):
    """What one line says about how much help somebody needed: [(item, words for the help, lowest score, highest score)]."""
    items, levels = _words(); t = adapt.plain(line); level = next(((n, lo, hi) for n, p, lo, hi in levels if p.search(t)), None)
    return [(i, *level) for i in dict.fromkeys(i for i, p in items if p.search(t))] if level else []

@functools.lru_cache(maxsize=32768)
def _numbers(text, which):
    t = adapt.plain(text)
    return tuple((name, m[which]) for name, _, p, _ in MEASURES if (m := adapt.rx(p).findall(t)))

def numbers(text, which=-1):
    """The measurements in some words, by plain code: {name: value}. The last one said counts, because people correct themselves. which=0 gives
    the first, the set taken at the start of the visit and not the oxygen after a treatment."""
    # Only the words and which reading was requested affect these values.
    # Never share a mutable result, or keep arbitrarily large documents.
    return dict((_numbers if len(text or "") <= 4096 else _numbers.__wrapped__)(text, which))

def made(p, discipline=None):
    """Visits that were done, oldest first."""
    return sorted((v for v in p.all("visits") if v["status"] == "done" and (discipline is None or v["discipline"] == discipline)), key=lambda v: (v["date"], v["start"] or "", v.key))
def papers(p):
    """Each visit's note, or its entries when the note isn't in yet: {visit: (words, record, how the record is known)}."""
    if hasattr(p, "_papers"): return p._papers
    out = {}
    for e in p.all("visit-entries"): out[e["visit_id"]] = ("\n".join(x["text"] for x in e["entries"] or ()), e, "What was entered")
    for d in sorted(p.all("documents"), key=lambda d: d["known_at"] or ""):
        if d["visit_id"] and (d["kind"] or "").startswith("Visit note"): out[d["visit_id"]] = (d["text"] or "", d, d["kind"])
    p._papers = out
    return out
def fact(words, frm, at, rec=None): return dict(words=words, at=str(at or "")[:16], record=[rec.source, rec.key] if rec else None, **{"from": frm})
def unknown(why): return dict(words=None, why=why)

# ---- Before the door

def purpose(p):
    """Why home health, in the words of the newest order that says so, or the referral's."""
    for o in sorted(p.all("orders"), key=lambda o: o["taken"] or "", reverse=True):
        if m := re.search(r"(?:Purpose|Continue for): ([^.]+\.)", o["text"] or ""): return fact(m[1][0].upper() + m[1][1:], o["kind"], o["taken"], o), o
    r = p.one("referrals"); return (fact(r["reason"], "The referral", r["received_at"], r) if r and r["reason"] else unknown("Neither the referral nor an order says why.")), None

def what_changed(p, ag, since):
    """What's new in the chart since that day, newest first, from everyone else."""
    out = []; new = lambda x: x and str(x)[:10] >= since
    for s in p.all("hospital-stays"):
        if new(s["agency_learned"]): out.append(fact(f"{'Home from' if s['to'] else 'Went to'} the hospital: {s['why']}.", s["kind"], s["to"] or s["from"], s))
    for o in p.all("orders"):
        if new(o["taken"]) and o["kind"] not in ("Plan of care",): out.append(fact(f"New order. {needs.passage(o['text'] or '', 0, 160)}", (x := ag.get("practitioners", o["prescriber"])) and x["name"] or "An order", o["taken"], o))
    for l in p.all("lab-and-imaging"):
        if new(l["in_chart_at"]) and l["result"] != "In range": out.append(fact(f"{l['test']}: {l['result']}.", "Lab result", l["in_chart_at"], l))
    for c in p.all("after-hours-calls"):
        if new(c["at"]): out.append(fact(f"Called after hours: {c['about']}.", c["outcome"] or "After-hours call", c["at"], c))
    for c in p.all("incidents") + p.all("infections"):
        if new(c["opened"]): out.append(fact(f"{c['what']}.", "Incident" if c.source == "incidents" else "Infection", c["date"], c))
    said = papers(p)
    for v in made(p):
        if new(v["date"]) and v.key in said:
            for line in needs.lines(said[v.key][0]):
                if re.match(r"(?:Told|Called) (?:the )?(?:nurse|office|doctor)", line, re.I): out.append(fact(line, ag.name(v["staff_id"]), v["date"], v))
    return sorted(out, key=lambda f: f["at"], reverse=True)

def tasks(p, ag):
    """The aide's tasks: the plan a nurse or therapist wrote, or else the ones on the last aide visit."""
    plan = max(p.all("aide-plan"), key=lambda x: x["written_at"] or "", default=None)
    if plan: return dict(tasks=plan["tasks"], **{"from": ag.name(plan["written_by"])}, at=plan["written_at"], written=True)
    said = papers(p)
    for v in reversed(made(p, "AIDE")):
        got = re.findall(r"(?:^|(?<=[.\n;] ))(?:Interventions: )?([A-Z][\w ]+): (?:done|not done)", said.get(v.key, ("",))[0].replace("\n", "\n "))
        if got: return dict(tasks=list(dict.fromkeys(got)), **{"from": f"The aide visit on {short_day(v['date'])}"}, at=v["date"], written=False)
    return dict(tasks=[], **{"from": None}, at=None, written=False)

@works("aide-tasks")
def aide(p, ag):
    if any(v["discipline"] == "AIDE" for v in p.all("visits")) or p.all("aide-plan"): yield p.id, tasks(p, ag)

@works("brief")
def brief(p, ag):
    today = p.today.isoformat(); visits = [v for v in p.all("visits") if v["date"] == today]
    if not visits: return
    from .between import in_the_home, new_since
    said = papers(p); why, order = purpose(p); before = [v for v in made(p) if v["date"] < today or v["start"] and v["start"] <= p.now.isoformat()]
    late = sorted((v for v in p.all("visits") if v["status"] == "scheduled" and v["date"] < today), key=lambda v: v["date"])
    for v in visits:
        mine = [x for x in before if x["discipline"] == v["discipline"] and x.key != v.key and x["visit_type"] != "AIDE_SUP"]; last = mine[-1] if mine else None; other = [x for x in before if x.key != v.key]; missing = [f"{ag.name(x['staff_id'])}'s visit on {short_day(x['date'])} hasn't come in yet, so anything from it isn't here." for x in late]
        since = last["date"] if last else (r := p.one("referrals")) and r["received_at"][:10] or today; new = what_changed(p, ag, since) if last or other else []
        plans = [o for o in sorted(p.all("orders"), key=lambda o: o["taken"] or "") if any(f["discipline"] == v["discipline"] for f in o["frequencies"] or ())]; now = unknown(f"No order in the chart names {DISCIPLINE.get(v['discipline'], 'this service').lower()}.")
        if plans:
            o = plans[-1]; m = re.search(rf"{DISCIPLINE[v['discipline']]} ([^;.]+)", o["text"] or ""); goals = re.search(r"Goals: [^.]+\.", o["text"] or ""); now = fact((f"{DISCIPLINE[v['discipline']]} {m[1]}." if m else needs.passage(o["text"] or "", 0, 160)) + (f" {goals[0]}" if goals else ""), o["kind"], o["taken"], o)
        elif v["visit_type"] in ("SOC", "NOT_ADMITTED") and (r := p.one("referrals")): now = fact(f"Start care for {r['reason']}: {', '.join(DISCIPLINE.get(d, d).lower() for d in r['disciplines'] or ()) or 'the services ordered'}.", "The referral", r["received_at"], r)
        plan = unknown("This is the first visit." if not other else f"No {DISCIPLINE.get(v['discipline'], '').lower()} visit has been made yet."); src = last if last and last.key in said else other[-1] if not last and other and other[-1].key in said else None
        if last and not src: plan = unknown(f"The note from {short_day(last['date'])} isn't in the chart yet.")
        if src:
            nxt = [l for l in re.split(r"(?<=[.!?;])\s+|\n", said[src.key][0]) if re.match(r"(?:Narrative: )?(?:Next|Plan for|Will )", l)]
            plan = fact(" ".join(l.removeprefix("Narrative: ") for l in nxt), ag.name(src["staff_id"]), src["date"], src) if nxt else unknown(f"{ag.name(src['staff_id'])}'s note from {short_day(src['date'])} doesn't say what comes next.")
        yield v.key, dict(visit=v.key, patient=p.id, plan=plan_says(p, ag), why=why, changed=new[:4] or [unknown(f"Nothing new in the chart since {short_day(since)}." if other else "This is the first visit.")], more=max(0, len(new) - 4), order=now, last_plan=plan, questions=waiting(p, ag)[:3] or [unknown("No question is open from intake.")], missing=missing, supplies=in_the_home(p, v["date"]), raised=new_since(p, since, ag), hold=next((r.body["stay"] for r in p.made["hospital-path"] if v.key in (*r.body["visits"], *r.body["held"])), None))
brief.last = True          # it reads what the others found

def plan_says(p, ag):
    """What this patient's plan asks for, for a clinician. How many visits it approved and what it looks at, and never a word about money (HH-631)."""
    r = next((r.body for r in p.made["plan-answer"] if r.body["pays"] == "first"), None) if hasattr(p, "made") else None
    if not r or not r.get("payer_id"): return dict(payer=None, low=False, words="FAITH doesn't know which plan pays, so it can't say what the plan asks for.")
    try: rule = ag.rules.payer(r["payer_id"], p.today)
    except NoRule: return dict(payer=r["payer_id"], low=False, words=f"{(r.get('payer') or 'This plan')}: FAITH doesn't have its rules, so what it asks for isn't known.")
    name = rule.name.replace(" (made up)", ""); n = lambda k, w: f"{k} {w}{'' if k == 1 else 's'}"; w = r.get("waiting"); low = bool(r.get("approved")) and (r.get("left_in_all") or 0) <= (rule.data.get("ask_again_when_left") or 0)
    if r["approved"]: say = f"{name} approved {n(r['approved'], 'visit')} through {short_day(r['last_day'])}, and {r['left'] or 0} {'is' if r['left'] == 1 else 'are'} left." + (" It looks at progress before it approves more." if low else "")
    elif rule.data.get("approval_when") == "none": say = f"{name} needs no approval."
    else: say = f"{name}: approval is needed {rule.data['approval'][0].lower() + rule.data['approval'][1:]}." if not rule.data["approval"].startswith("None") else f"{name} needs no approval for the first {n(rule.data.get('approval_days') or 0, 'day')}."
    if w: say += f" It was asked {short_day(w['asked'])} and hasn't answered." if w["asked"] else f" An extension was pending on {short_day(w['reported'])}."
    return dict(payer=r["payer_id"], low=low, words=say, by=r.get("ask_by"), rule=dict(version=rule.version, source=rule.source, where=rule.where_in_source))

def waiting(p, ag):
    """What intake couldn't settle, for whoever goes first."""
    try: from .referral import brief as intake
    except ImportError: return []
    if any(v["discipline"] != "AIDE" for v in made(p)): return []
    return [dict(fact(q["words"], q["from"], q["at"]), record=["referrals", rid]) for rid, b in intake(p, ag) for q in b["open_questions"]]          # what a packet doesn't say has no page of its own, so it points at the referral

# ---- What was measured

@works("reading")
def readings(p, ag):
    said = papers(p); entered = {e["visit_id"]: e for e in p.all("visit-entries")}
    for v in made(p):
        words = "\n".join(x["text"] for x in (entered[v.key]["entries"] or ())) if v.key in entered else said.get(v.key, ("",))[0]
        if v["discipline"] != "AIDE" and (got := numbers(words)): yield v.key, dict(visit=v.key, patient=p.id, date=v["date"], who=ag.name(v["staff_id"]), values=got, record=["visit-entries", v.key])

# ---- Where the record of the visits doesn't agree with itself

WOUND = re.compile(r"([A-Z][a-z]+(?: [a-z]+)* (?:wound|ulcer|incision))(?: open)? (\d+(?:\.\d+)?)(?: x (\d+(?:\.\d+)?))? cm(?:, (\d+(?:\.\d+)?) cm deep)?(?:, ([^.;\n]+))?")
@works("wound")
def wounds(p, ag):
    """Every wound measurement in the notes, with its day and the note it's in. A visit that didn't measure leaves a gap, and nothing fills it."""
    for vid, (said, rec, kind) in papers(p).items():
        v = p.get("visits", vid)
        for i, m in enumerate(WOUND.finditer(said)): yield f"{vid}-{i + 1}", dict(patient=p.id, site=m[1], date=v["date"] if v else rec["dated"], length=m[2], width=m[3], depth=m[4], says=m[5], words=m[0], who=rec["author"] or "", visit=vid, record=[rec.source, rec.key])

def voice(says, frm, at): return dict(says=says, at=str(at or "")[:16], **{"from": frm})
def item(p, flag, sentence, voices, who, closes, opened, visit=None, fixed=None, **more):
    return f"{more.pop('key')}-{flag}", dict(flag=flag, stage="visit", patient=p.id, visit=visit, sentence=sentence, four_voices={**{k: dict(blank="Nothing in the chart speaks to this") for k in ("documentation", "order", "clinician", "twins")}, **voices}, family=None, who=who, also=[], interrupts=False, opened_at=str(opened)[:16], due=None, closes_with=closes, state="closed" if fixed else "open", closed_at=fixed and str(fixed.last_known)[:16], closed_by=fixed and dict(what="A corrected note", record=[fixed.source, fixed.key]), check=None, pages=[], **more)

def differs(name, score, words):
    """Whether what somebody wrote about one of the ten items can't go with the score. A level apart is judgment. Two is worth a look."""
    for line in needs.lines(words):
        for i, help_, lo, hi in helped(line):
            if i == name and (score - hi >= 2 or lo - score >= 2): return dict(line=line, help=help_, low=lo, high=hi)
    return None

NUMBERED = {n: re.compile(rf"\b{n.replace('_', ' ')}\s*[:=]?\s*0?([1-6])\b", re.I) for n in ITEM}
def numbered(words):
    """Function scores somebody wrote as numbers in a visit note: {item: (score, the words)}. "Function scores" has to be on the line, so walking 50 feet is never a score of 5."""
    return {n: (int(m[1]), m[0]) for l in words.split("\n") if re.search(r"\bfunction(?:al)? scores?\b", l, re.I) for n, r in NUMBERED.items() if (m := r.search(l))}

def against(p, ag, scores, when, by, before_only=False):
    """What other disciplines wrote about the same ten things in the seven days around the scoring: {item: [who, when, their words]}."""
    out = {}; said = papers(p); d0 = date.fromisoformat(str(when)[:10])
    for v in made(p):
        gap = (date.fromisoformat(v["date"]) - d0).days
        if v["discipline"] == by or not -7 <= gap <= (0 if before_only else 7) or v.key not in said: continue
        for name, score in scores.items():
            if name in ITEM and isinstance(score, int) and (x := differs(name, score, said[v.key][0])): out.setdefault(name, []).append(dict(x, visit=v.key, who=ag.name(v["staff_id"]), role=DISCIPLINE.get(v["discipline"], ""), date=v["date"]))
        theirs = {} if v["assessment_id"] else numbered(said[v.key][0])          # a score in somebody else's visit note. Another assessment is its own point in time
        for name, score in scores.items():
            if name in theirs and isinstance(score, int) and abs(theirs[name][0] - score) >= 2: out.setdefault(name, []).insert(0, dict(line=theirs[name][1], help=SCORE[theirs[name][0]], low=theirs[name][0], high=theirs[name][0], scored=True, visit=v.key, who=ag.name(v["staff_id"]), role=DISCIPLINE.get(v["discipline"], ""), date=v["date"]))
    return out

@works("mismatch-visit")
def mismatches(p, ag):
    said = papers(p); fixed = {d["visit_id"]: d for d in p.all("documents") if d["replaces"] and d["visit_id"]}; settled = {c["assessment"] for c in p.all("function-comparison") if c["settled"]}
    for x in p.all("assessments"):
        who, v = ag.name(x["staff_id"]), next((v for v in p.all("visits") if v["assessment_id"] == x.key), None); disc = v["discipline"] if v else {"RN": "SN", "LPN": "SN"}.get(x["role"], x["role"])
        if x["role"] and x["role"] not in ASSESSORS:
            yield item(p, "wrong_person_did_assessment", f"{who}, {a(x['role'])}, completed the {x['reason_name'].lower()} assessment, and that license can't.", dict(clinician=voice(f"Completed by {who}, {x['role']}", x["reason_name"], x["completed"]), twins=voice("Only a registered nurse or a physical, occupational or speech therapist can complete it.", "Medicare's twin", x["completed"])),
                       "Patient care manager", "The assessment done by someone who may do it", x["completed"], v and v.key, key=x.key, fixed=next((y for y in p.all("assessments") if y["role"] in ASSESSORS and y["reason"] == x["reason"] and y["episode"] == x["episode"] and y["completed"] > x["completed"]), None))
        scores = x["function_scores"] or {}
        for name, l in against(p, ag, {k: s for k, s in scores.items() if k in ITEM}, x["completed"], disc).items():
            if all(y["role"] == DISCIPLINE["AIDE"] for y in l) or len(l) > 1 or l[0].get("scored"):          # a score against a score is enough on its own
                n = len({y["visit"] for y in l}); yield item(p, "scores_contradict", f"{ITEM[name]} is scored {scores[name]}, {SCORE[scores[name]]}. {l[0]['who']} wrote “{l[0]['line'].rstrip('.')}” on {n} visit{'s' * (n > 1)} the same week.",
                    dict(clinician=voice(f"{ITEM[name]}: {scores[name]}, {SCORE[scores[name]]}", who, x["completed"]), documentation=voice(l[0]["line"], f"{l[0]['who']}, {l[0]['role'].lower()}", l[0]["date"])), who or "The clinician who scored it", "A corrected score, or a note on why both are right", max(x["completed"], min(y["date"] for y in l)), v and v.key, key=f"{x.key}-{name}", item=name, score=scores[name], against=l[:6], **(dict(fixed=next(c for c in p.all("function-comparison") if c["assessment"] == x.key)) if x.key in settled else {}))
    nursing = [v for v in made(p, "SN") if v["visit_type"] not in ("AIDE_SUP",)]; signs = []
    for v in nursing:          # the same five numbers three visits running
        got = numbers(said.get(v.key, ("",))[0], 0); mark = tuple(got.get(k) for k in ("bp", "pulse", "breathing", "temperature", "oxygen")); signs.append((v, mark if sum(m is not None for m in mark) >= 4 else None))
    run = []
    for v, mark in signs + [(None, None)]:
        if run and mark and mark == run[-1][1]: run.append((v, mark)); continue
        if len(run) >= 3:
            first, last = run[0][0], run[-1][0]; line = next((l for l in needs.lines(said[last.key][0]) if "lood pressure" in l or numbers(l).get("bp")), "")
            yield item(p, "note_copied_forward", f"{len(run)} nursing visits in a row have exactly the same vital signs, from {short_day(first['date'])} to {short_day(last['date'])}.", dict(clinician=voice(line, ag.name(last["staff_id"]), last["date"]), documentation=voice(line, ag.name(first["staff_id"]), first["date"])),
                       ag.name(last["staff_id"]) or "The nurse", "A corrected entry, or a note that the numbers are right", run[2][0]["date"], last.key, key=first.key, visits=[x.key for x, _ in run], fixed=next((fixed[x.key] for x, _ in run if x.key in fixed), None))
        run = [(v, mark)] if mark else []
    over = None; empty = []
    for v in nursing:          # the need ended, and the visits went on
        if v.key not in said: continue
        found = [(m, l) for l in needs.lines(said[v.key][0]) for m in needs.matches("note", "SN", re.sub(r"\d", "0", l.lower()))]; end = next((l for m, l in found if m[1] == "ends"), None); shows = any(m[1] == "shows" for m, _ in found)
        if end and not shows: over, empty = (v, end), []
        elif shows: over, empty = None, []
        elif over and v["visit_type"] == "NURSE": empty.append(v)
        if over and v is nursing[-1] and empty: yield ended(p, ag, over, empty, said, fixed)

def ended(p, ag, over, empty, said, fixed):
    v, line = over; n = len(empty)
    return item(p, "need_ended_visits_went_on", f"On {short_day(v['date'])} the nurse wrote “{line.rstrip('.')}”. {n} nursing visit{'s' * (n > 1)} after that name{'s' * (n == 1)} no skilled need.", dict(clinician=voice(line, ag.name(v["staff_id"]), v["date"]), twins=voice("A visit has to show what took a nurse to do.", "Medicare's twin", empty[0]["date"])),
                ag.name(empty[-1]["staff_id"]) or "The nurse", "A note naming the skilled need, or nursing ends", empty[0]["date"], empty[0].key, key=v.key, visits=[x.key for x in empty], fixed=next((fixed[x.key] for x in empty if x.key in fixed), None))
