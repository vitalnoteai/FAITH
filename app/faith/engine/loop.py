"""What a finished episode taught, sent back to where it started (HH-712): one change for the office that referred, whether the promise held,
and one question for the next patient who comes for the same reason.

FAITH only gets each one ready. A clinical lead reads it and approves it, and until then nobody else sees it. The words never carry a name,
a date of birth or a patient's number, and what goes to an office goes only to the office that sent that patient."""
from collections import Counter, defaultdict
from datetime import timedelta
from . import works_agency
from .lines import day, many, text
from .paper import went
from .partners import ASK, OWED, book
from ..words import short_day

WHOLE = "Nothing to change. The packet had everything on the day it came."
def low(s): return s[:1].lower() + s[1:]
def reason(x): t = (x["referral"]["reason"] or "the same reason").rstrip("."); return t if t.split()[0].endswith("'s") else low(t)          # a disease named after a person keeps its capital

def ask_next(p, x, held):
    """One question for the next patient like this one, from the first thing on this list that really happened."""
    why = reason(x); stays = [s for s in p.all("hospital-stays") if s["kind"] != "Observation" and s["from"] <= text(day(x["ended"]) + timedelta(31))]; short = x["referral"]["short"]
    if x["bad"] and stays: return f"A patient here for {why} went back to the hospital for {low(stays[-1]['why'] or 'a reason nobody wrote down')}. Who's watching for that this time, and who do they call first?", "An unplanned hospital stay"
    if "died" in x["ending"]: return f"A patient here for {why} died while in care. Were the wishes for the end of life asked about at the first visit?", "A death in care"
    if x["left_whole"] is False: return f"A patient here for {why} left with a need nobody had matched to a reason for skilled care. What will still be needed at the end, and who has it?", "A need nobody could place"
    if x["ordered"] and x["made"] < x["ordered"] * .9: return f"A patient here for {why} got {x['made']} of {x['ordered']} visits ordered. Which visits will be hardest to staff this time?", "Visits that weren't made"
    if x["change"] is not None and x["referral"]["outlook"][0] is not None and x["change"] < x["referral"]["outlook"][0] - 3: return f"A patient here for {why} gained less than usual. What should this one be able to do by the second week, and who checks?", "Less gained than usual"
    if short: return f"The packet for a patient here for {why} came without {OWED[short[0]]}. Is it in this one?", "A page that was missing"
    done = sorted((v["date"] for v in p.all("visits") if v["status"] == "done")); first = sum(d <= text(day(done[0]) + timedelta(6)) for d in done) if done else 0
    return f"This went well for a patient here for {why}, with {many(first, 'visit')} in the first week. Can this one start the same way?", "It went well"

def facts(p, x, good):
    """What was true of one finished episode, for asking whether a thing made a difference (IN05). Each was known before how it ended: at the start, by the end of the first week, or by the third visit. Whoever went to the hospital or finished sooner than that has no answer, because the end would have set it."""
    r = x["referral"]; done = sorted((v["date"], v["discipline"], v["staff_id"]) for v in p.all("visits") if v["status"] == "done"); first = done and day(done[0][0]); week = [v for v in done if day(v[0]) <= first + timedelta(6)] if done else []; same = [v for v in done if v[1] == done[0][1]][:3] if done else []
    before = lambda t: day(x["ended"]) <= t or any(s["kind"] != "Observation" and first <= day(s["from"]) <= t for s in p.all("hospital-stays")); short = bool(done) and before(first + timedelta(6)); due = (r["body"]["first_visit_due"] or {}).get("state")
    return dict(start=x["start"], home=not x["bad"], usual=good, on_time=due == "done on time" if due in ("done on time", "done late") else None, whole=not r["short"], three=len(week) >= 3 if done and not short else None, therapy=any(v[1] in ("PT", "OT", "ST") for v in week) if done and not short else None, same=len({v[2] for v in same}) == 1 if len(same) == 3 and not before(day(same[2][0])) else None)

SOON = 14          # days a patient counts as new. My number, for a clinical lead to change
def lessons(ag): return [r for p in ag.patients.values() for r in p.all("loop-lesson")]          # each is kept with the patient it came from, so only that patient's people can open it

@works_agency("loop-line")
def closing(ag, made):
    """One line for each finished episode, waiting for a clinical lead or already decided."""
    b = book(ag, made); lines = {r["id"]: r for r in b["refs"].values()}; said = {r["episode_key"]: r for r in lessons(ag)}; like = defaultdict(list)
    for x in b["ends"].values(): like[x["referral"]["reason"]].append(x)
    for x in sorted(b["ends"].values(), key=lambda x: (x["ended"], x["id"]), reverse=True):
        r = x["referral"]; p = ag.patients[x["patient"]]; pr = r["body"]["promised"]; seen = (r["body"]["first_visit_due"] or {}).get("done_at"); d = said.get(x["id"]); good, why = went(x, like[r["reason"]])
        late = pr and seen and (day(seen) - day(pr["start"])).days; held = None if not pr else bool(seen) and late <= 0
        promise = "No start was promised" if not pr else f"Promised {short_day(pr['start'])} and started {short_day(seen)}" + (f", {many(late, 'day')} late" if late > 0 else "") if seen else f"Promised {short_day(pr['start'])} and never started"
        q, because = ask_next(p, x, held); first = r["short"][0] if r["short"] else None; change = ASK[r["what"][first]] if first else WHOLE
        yield x["id"], x["patient"], r["branch"], dict(episode=x["id"], patient=x["patient"], office=r["office"], office_name=(r["body"]["came_from"]["office"] or {}).get("name"), reason=r["reason"], ended=x["ended"], change=d["change"] if d else change, nothing_to_change=(d["change"] if d else change) == WHOLE, held=held, promise=promise, question=d["question"] if d else q, because=because, result=why, state=d["state"] if d else "waiting", by=d and d["by_name"], at=d and d["at"], facts=facts(p, x, good))

@works_agency("taught")
def taught(ag, made):
    """The approved question, waiting with the next patients who came for the same reason. It holds the question and nothing about whose it was."""
    out, n = {}, Counter()
    for r in sorted(lessons(ag), key=lambda r: r["at"] or ""):
        if r["state"] == "approved": out[r["reason"]] = r; n[r["reason"]] += 1
    for r in book(ag, made)["refs"].values():
        x = out.get(r["reason"]); p = ag.patients[r["patient"]]; first = (r["body"]["first_visit_due"] or {}).get("done_at")
        if x and x["patient"] != p.id and r["body"]["status"] in ("accepted", "admitted", "accepted, not admitted") and (not first or (ag.now.date() - day(first)).days <= SOON) and not any(y["referral"] is r for y in book(ag, made)["ends"].values()): yield p.id, p.id, r["branch"], dict(patient=p.id, reason=r["reason"], question=x["question"], approved=n[r["reason"]], at=x["at"])
