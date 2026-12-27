"""The agency's own steps in intake, added with no code (HH-728).

    referral-step   one for each step of ours on each referral: who has it, when it's due, whether it's done and what it holds

A step is a line in the rule library, of the kind "intake step". Its row says which job does it, who gets it when nobody can tell or it's late,
how long there is, what it holds and what closes it. A referral follows the version that had started when it came in, so a case that's running
never changes under anybody. A step is kept under the referral's number and its own, so the same packet twice still makes one.

A step can hold the claim, or the end of registration. It never holds the yes or the first visit (HH-698)."""
from datetime import datetime
from . import works
from .lines import desk
from ..rules.dates import add, day, day_end, moment
from ..words import short_day

KIND, WORK = "intake step", "step-work"
HOLDS = {"nothing": "Holds nothing", "registration": "Holds the end of registration", "claim": "Holds the claim"}
UNITS, STARTS = ("hours", "days", "business days"), {"referral": "the referral came in", "yes": "somebody said yes"}
DONE, UNSURE = "done", "can't tell"
SHUT = ("done", "not needed")

def text(t): return t.isoformat(timespec="minutes") if isinstance(t, datetime) else t
def began(r):
    """The moment a version starts counting: its first day, or when it was added if that was later the same day."""
    return max(moment(r.starts_on), moment(r.data.get("since") or r.starts_on))
def first_moment(got):
    """When a referral came in. One with a day and no time came in some time that day, so what started that day counts for it."""
    return moment(got) if "T" in str(got) or isinstance(got, datetime) and got.time() != datetime.min.time() else day_end(got)
def on(rows, got, branch, rid=None):
    """The steps this referral has: for each one the last version that had started when it came in, unless that version took the step out or it's for another branch.
    A version keeps the numbers of the referrals that were already here the minute it was added, so one that came in that same minute stays on what it had."""
    at, last = first_moment(got), {}
    for r in sorted(rows, key=lambda r: (began(r), r.version)):
        if began(r) <= at and rid not in (r.data.get("already") or []): last[r.item_id] = r
    return sorted((r for r in last.values() if not r.data.get("out") and r.data.get("branch") in (None, "", branch)), key=lambda r: (r.data.get("order") or 0, r.item_id))
def ours(rules):
    """Every version of every step of ours in the library, found once."""
    if not hasattr(rules, "own_steps"): rules.own_steps = [r for (k, _), v in rules.by.items() if k == KIND for r in v]
    return rules.own_steps

def standing(r, now, *, got, yes=None, said=None, pages=(), over=None):
    """Where one step stands. r: its version. said: what somebody last wrote about it. pages: when anything came in for this referral. over: what ended the referral."""
    s = r.data; start = yes if s.get("start") == "yes" else got; due = add(start, s["amount"], s["unit"]) if start and s.get("amount") is not None and s.get("unit") in UNITS else None
    ans, at = (said or {}).get("answer"), (said or {}).get("at"); fresh = [p for p in pages if at and moment(p) > moment(at)]; again = ans == DONE and s.get("again") and fresh
    late = bool(due and now > due); state = "not needed" if over and ans != DONE else "done" if ans == DONE and not again else UNSURE if ans == UNSURE else "asked again" if again else "late" if late else "open"
    unit = s.get("unit") or ""; long_ = f"{s['amount']} {unit.removesuffix('s') if s['amount'] == 1 else unit}" if s.get("amount") else None; from_ = STARTS.get(s.get("start"), STARTS["referral"])
    why = {"done": f"{(said or {}).get('name')} wrote it down {short_day(at)}." if at else "", "not needed": f"{over}, so nobody has to do it.", UNSURE: f"{(said or {}).get('name')} couldn't tell, so it's with the {(s.get('backup') or 'nobody').lower()}.", "asked again": f"New pages came in {short_day(max(fresh))}, after it was done, so it's open again." if again else "",
           "late": f"It was due {short_day(due)}, so the {(s.get('backup') or 'nobody').lower()} has it too." if late else "", "open": (f"There's {long_} from when {from_}." if long_ else f"It's for the same day {from_}.") if due else "The time starts when somebody says yes to the referral." if s.get("start") == "yes" and not yes else "Nobody has said how long there is."}[state]
    return dict(step=r.item_id, name=r.name, asks=r.says, closes=s.get("closes"), owner=s.get("owner"), backup=s.get("backup"), holds=s.get("holds") or "nothing", version=r.version, source=r.source, starts=str(r.starts_on), due=text(due), late=late and state not in SHUT, state=state, why=why, order=s.get("order") or 0,
        with_=s.get("backup") if state == UNSURE else s.get("owner"), answer=said and dict(answer=ans, words=said.get("words"), by=said.get("by"), name=said.get("name"), at=at))

def ended(decision):
    return "The referral was declined" if (decision or "").startswith("Declined") else "The patient wasn't admitted" if "not admitted" in (decision or "") else None
def for_referral(rows, rid, ref, said, pages, now):
    """[(key, where it stands)] for one referral. said: {the step: what was written about it}."""
    if not ref.get("received_at"): return []
    return [(f"{rid}:{r.item_id}", dict(standing(r, now, got=ref["received_at"], yes=ref.get("decided_at") if (ref.get("decision") or "").startswith("Accepted") else None, said=said.get(r.item_id), pages=pages, over=ended(ref.get("decision"))), referral=rid)) for r in on(rows, ref["received_at"], ref.get("branch"), rid)]

@works("referral-step")
def own_steps(p, ag):
    rows = ours(ag.rules)
    if not rows: return
    pages = [text(f.first_known) for f in p.all("faxes") if f["direction"] == "In"] + [text(q.known("answer")) for q in p.all("outside-request") if q["answer"]]; said = {w.key: dict(w.body) for w in p.all(WORK)}
    for r in p.all("referrals"):
        for key, b in for_referral(rows, r.key, r.body, {k.rpartition(":")[2]: w for k, w in said.items() if k.startswith(r.key + ":")}, pages, p.now): yield key, dict(b, patient=p.id, who=desk(ag, b["with_"], p.branch) if b["with_"] else None)

def holding(p, what):
    """The steps that hold this right now."""
    return [r.body for r in p.made["referral-step"] if r.body["holds"] == what and r.body["state"] not in SHUT]

def read(c, rid):
    """The same steps, read from the records right now and not from what was last worked out, for the moment somebody presses a button."""
    from .. import store
    from ..rules import library
    ref = store.get(c, "referrals", rid)
    if not ref: return {}
    pid = ref["patient_id"]; pages = [text(r["first_known"]) for r in store.find(c, "faxes", pid, direction="In")]; lib = library.read(c)
    for r in store.find(c, "outside-request", pid): pages += [text(h["known_at"]) for h in store.history(c, "outside-request", r["key"]) if h["body"].get("answer")][:1]
    said = {r["key"].rpartition(":")[2]: r["body"] for r in store.find(c, WORK, pid) if r["key"].startswith(rid + ":")}
    return {b["step"]: b for _, b in for_referral(ours(lib), rid, ref, said, pages, c.execute("select now_at from agency_clock").fetchone()["now_at"])}
