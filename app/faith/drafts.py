"""What somebody typed for a visit before it was saved, and what happens when the visit changed under them (ST04, ST06).

A draft is on file under the version of the visit it was started from. It changes nothing by itself. When a newer version is there, the
newer one stands, the draft stays, and a person looks at both. A yes to the old version never counts for the new one."""
import hashlib, json
from flask import g
from . import line, store, words

class Old(line.Not):
    """The visit moved on after this page was opened."""
    def __init__(self, vid, seen, now): super().__init__(f"This visit changed after you opened it. It's on version {now} now, and yours was {seen}, so nothing was saved over it."); self.vid, self.seen, self.now = vid, seen, now

BOXES = ("day", "start", "end", "way", "why")
def key(vid, person): return f"DRAFT-{vid}-{person}"
def of(c, vid): b = store.get(c, "visit-draft", key(vid, g.me["person_id"])); return b if b and b["state"] in ("open", "checked") else None
def mine(c): return sorted((dict(r["body"], key=r["key"]) for r in store.find(c, "visit-draft") if r["body"]["person"] == g.me["person_id"] and r["body"]["state"] in ("open", "checked")), key=lambda b: b["saved_at"], reverse=True)

def keep(c, v, typed, base=None, state="open"):
    """Puts what was typed on file. v: the visit's facts now. base: the version the person was looking at, or the one they already had a draft from."""
    was = of(c, v["id"]); base = int(base) if str(base or "").isdigit() else was["base"] if was else v["version"]; old = next((x for x in v["versions"] if x["n"] == base), v["versions"][-1]); n = ((store.get(c, "visit-draft", key(v["id"], g.me["person_id"])) or {}).get("n") or 0) + 1
    return store.put(c, "visit-draft", key(v["id"], g.me["person_id"]), dict(visit=v["id"], person=g.me["person_id"], base=base, was=dict(date=old["date"], start=old["planned_start"], end=old["planned_end"], staff=old["staff_id"]), **{x: str(typed.get(x) or "")[:120] for x in BOXES}, n=n, state=state, saved_at=line.iso(line.now_of(c))[:16]), v["patient_id"], why="Kept what somebody typed")

def close(c, vid, how):
    """The draft is done with: it was saved on the schedule, or the person let it go. It stays on file."""
    if of(c, vid): store.put(c, "visit-draft", key(vid, g.me["person_id"]), dict(state=how, closed_at=line.iso(line.now_of(c))[:16]), store.get(c, "visits", vid)["patient_id"], why="Closed a draft")

def kept(k, e, f):
    """The answer to anybody who pressed save on an old version. The newer one stands, and what they typed is on file for them to look at beside it."""
    to = k.url("ST06")
    with k.seen() as c:
        r = store.get(c, "visits", e.vid); v = line.visit_facts(c, e.vid, r["patient_id"]); day = f.get("day") or (r["date"])
        if k.may_write("visit-draft"): keep(c, v, dict(day=day, start=f.get("start"), end=f.get("end"), why=f.get("why"), way="text" if f.get("tell") == "yes" else f.get("way") or "call"), base=e.seen); k.note(c, "changed", "Kept a draft on an old version", r["patient_id"], visit=e.vid, base=str(e.seen), now=e.now)
        else: to = None
    return k.back(f"{e} What you typed is kept." if to else str(e), again=True, to=f"{to}?visit={e.vid}" if to else None)

# ---- a page that's been open a while. It says what each box held when it was made, so an old page never puts an old value back over a newer one

def mark(v): return hashlib.sha256(" ".join(str(v or "").split()).encode()).hexdigest()[:10]
def marks(b, names): return json.dumps({n: mark(b.get(n)) for n in names}, separators=(",", ":"))
def shown(seen):
    try: x = json.loads(seen or "{}")
    except ValueError: x = {}
    return x if isinstance(x, dict) else {}
def touched(seen, b, f):
    """(what this person really changed, the first box somebody else changed since). seen: the marks the page came with. A box they left alone keeps the newer value."""
    old = shown(seen); out = dict(f)
    for n in f:
        if n not in old or mark(b.get(n)) == old[n]: continue
        if mark(f[n]) == old[n]: del out[n]
        elif mark(f[n]) != mark(b.get(n)): return out, n
    return out, None
