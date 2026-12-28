"""Which kinds of flag may interrupt people, and which are kept on a quiet list (HH-671).

Eight of every ten flags of a kind have to be real. Two counts say how many are, and they're never added together: the last scored run against the
planted key (app/scorer/results.csv), and what people here said about each flag as they worked it. When either one is below, the kind goes quiet: its lines leave
every list, today page and phone, and wait on the quiet list instead. A kind that holds a notice a rule requires, or one of the 42 protections, never goes quiet,
whatever its count (HH-156, HH-487). rules/flag-kinds.csv says which those are, and a kind that isn't in that file is never quiet either.

It's plain counting. No AI and no person decides it. Each change is written down with the counts behind it."""
import csv, functools, os
from datetime import datetime
from .. import db, store

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(os.path.dirname(HERE), "scorer", "results.csv")          # only the scorer writes it, and it holds counts and no patient
ENOUGH = 20          # how many have to be judged before a count says anything. FAITH's own number, and the page says so
GOOD, OF = 8, 10

@functools.lru_cache
def kinds():
    """The 24 kinds: {kind: its row}."""
    with open(os.path.join(HERE, "rules", "flag-kinds.csv"), encoding="utf-8", newline="") as h: return {r["kind"]: dict(r, limits=r["limits"].split("|") if r["limits"] else [], may=r["may_go_quiet"] == "yes") for r in csv.DictReader(h)}
def by_limit(): return {l: k for k, r in kinds().items() for l in r["limits"]}

def runs():
    """Every scored run, oldest first, numbered in the order they were written: [{run, at, commit, note, flags: {kind: counts}, clean: {kind: counts}}]. [] when there's no file."""
    out = []
    try: h = open(RESULTS, encoding="utf-8", newline="")
    except FileNotFoundError: return out
    with h:
        for r in csv.DictReader(h):
            section = {"flags": "flags", "only looks wrong": "clean", "record audit": "audit"}.get(r["what"])
            if not section: continue
            if not out or (out[-1]["at"], out[-1]["commit"], out[-1]["note"]) != (r["at"], r["after_commit"], r["note"]):
                if section == "audit": continue  # never attach an orphan check to an unrelated run
                out.append(dict(run=f"R-{len(out) + 1}", at=r["at"], commit=r["after_commit"], note=r["note"], flags={}, clean={}, audit={}))
            n = lambda f: int(r[f]) if r[f] not in (None, "") else None
            out[-1][section][r["kind"]] = {f: n(f) for f in ("planted", "caught", "missed", "false")}
    return out
def last_scores(l=None):
    """The last run that scored each kind: {kind: its counts, with the run they came from}."""
    out = {}
    for r in runs() if l is None else l:
        for k, x in r["flags"].items(): out[k] = dict(x, run=r["run"], at=r["at"], commit=r["commit"], note=r["note"])
    return out

def below(real, judged): return judged >= ENOUGH and real * OF < judged * GOOD
def said(c):
    """What people said about each flag, their latest word on it, newest first: {kind: [{row, real, why, at, by, patient}]}."""
    out = {}
    for r in c.execute("select distinct on (record_key) record_key key, patient_id patient, body, known_at, part_id from part where source = 'flag-judgment' order by record_key, known_at desc, part_id desc").fetchall(): out.setdefault(r["body"]["flag"], []).append(dict(r["body"], patient=r["patient"], key=r["key"], order=(r["known_at"], r["part_id"])))
    for l in out.values(): l.sort(key=lambda b: b["order"], reverse=True)
    return out
def state(kind, score, words, since=None):
    """One kind, from the two counts. since: the part where somebody last said it was fixed, so what was said before that doesn't count against it."""
    row = kinds().get(kind); may = bool(row and row["may"]); late = [b for b in words if not since or b["order"][1] > since]; last = late[:ENOUGH]; key = dict(real=score["caught"], judged=score["caught"] + (score["false"] or 0)) if score else dict(real=0, judged=0)
    here = dict(real=sum(b["real"] for b in last), judged=len(last)); low = [n for n, x in (("the key", key), ("people here", here)) if below(x["real"], x["judged"])]
    return dict(kind=kind, may=may, key=key, here=here, all=dict(real=sum(b["real"] for b in words), judged=len(words)), low=low, quiet=may and bool(low), run=score and score["run"])
def because(s):
    """Why, in words, with both counts in it."""
    say = {"the key": f"{s['key']['real']} of {s['key']['judged']} were real in the last scored run", "people here": f"people here said {s['here']['real']} of the last {s['here']['judged']} were real"}; t = " and ".join(say[n] for n in s["low"]); return t[:1].upper() + t[1:] + f". It takes {GOOD} of every {OF}." if t else ""

def standing(c):
    """What was last written down about each kind: {kind: {quiet, since, why, fixed}}."""
    return {r["record_key"]: r["body"] for r in c.execute("select record_key, body from record where source = 'flag-kind'").fetchall()}
def table(c):
    """Every kind as it stands: both counts, and what was written down about it."""
    score, words, was = last_scores(), said(c), standing(c); again = {r["k"]: r["p"] for r in c.execute("select record_key k, max(part_id) p from part where source = 'flag-kind' and body ? 'fixed' group by 1").fetchall()}
    return {k: dict(state(k, score.get(k), words.get(k, []), again.get(k)), kept=was.get(k) or {}) for k in kinds()}
def settle(c, now):
    """Writes it down when a kind goes quiet or comes back. FAITH does this by itself, under the same lock as the working out."""
    for k, s in table(c).items():
        if s["quiet"] == bool(s["kept"].get("quiet")): continue
        why = because(s) if s["quiet"] else f"Both counts are at {GOOD} of {OF} or better, or have too few to say."; at = now.isoformat()[:19]
        store.put(c, "flag-kind", k, dict(kind=k, quiet=s["quiet"], since=at, why=why, key=s["key"], here=s["here"], run=s["run"]), why=f"{kinds()[k]['name']} {'went quiet' if s['quiet'] else 'may interrupt again'}")
        db.log(c, "FAITH-ENGINE", "changed", "A kind of flag went quiet" if s["quiet"] else "A kind of flag may interrupt again", None, None, kind=k, why=why)

def quiet(ag):
    """The kinds that don't interrupt anybody today. Asking for the record here is what makes every list be worked out again when one changes."""
    return {r["kind"] for r in ag.all("flag-kind") if r["quiet"]}
def mark(kind, row): return dict(flag=kind, flag_row=row) if kind in kinds() else {}
def of_clock(c, key):
    """The kind of flag a late date is, for the ones that are found by a date. A visit with no word is named by its gap, the way between.py names it."""
    if c["limit"] == "missed-visit-note": return mark("ordered_visit_not_made", f"{key.replace(':missed:', ':')}-ordered_visit_not_made") if c["state"] == "overdue" else {}
    return mark(by_limit().get(c["limit"]), key) if c["state"] in ("overdue", "done late") else {}
