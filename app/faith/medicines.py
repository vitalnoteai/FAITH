"""The medicine list a new patient's chart starts with, and what a clinician finds in the home (HH-677).

The packet brings one or two lists. FAITH copies each line into the chart with the page it came from, and says where the two differ. It never
says which one is right. What's really in the home is a third list, and only somebody standing there can write it."""
import re
from collections import defaultdict
from . import db, engine, store
from .engine import referral

def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60]
def says(m): return " ".join(x for x in (m["name"], m["dose"], (m["often"] or "").lower()) if x).strip()

def from_packet(s, pid, typed_by=None):
    """Copies the lists on the pages into the chart, once each. A later page changes only what its own list says, and never what a nurse found or settled."""
    p, ag = engine.chart(s, pid); r = p.one("referrals")
    if not r or not r["received_at"]: return 0
    p.made = defaultdict(list); w = referral.Case(p, ag, r); (hospital, h), (office, o) = referral.lists(w, w.now); apart = {m["medicine"] for m, *_ in referral.differ(w, w.now)}; n = 0
    with db.as_person(s, engine.ME, typed_by) as c:
        c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("medicines " + pid,)); had = {x["key"]: x["body"] for x in store.find(c, "medicines", pid)}
        if had and not all(x.get("from_packet") or x.get("found_there") for x in had.values()): return 0          # the chart came with a list of its own
        for k in dict.fromkeys([*hospital, *office]):
            a, b = hospital.get(k), office.get(k); on = lambda y: y and y[1]["mark"] != "STOP"; m = (a if on(a) or not b else b)[1]; key = f"medicines-{pid}-{slug(k)}"
            body = dict(patient_id=pid, medicine=says(m), name=k, on_hospital_list=bool(on(a)) if h else None, on_office_list=bool(on(b)) if o else None, hospital_words=a and a[1]["words"], office_words=b and b[1]["words"], hospital_doc=h and h.key, office_doc=o and o.key, dose_apart=bool(on(a) and on(b) and k in apart), from_packet=r.key, made_up=True)
            if key not in had: body.update(in_the_home=None, last_filled=None)
            elif all(had[key].get(f) == v for f, v in body.items()): continue
            store.put(c, "medicines", key, body, pid, p.branch, why="Read from the referral's pages"); n += 1
    return n

def in_home(c, me, pid, key, there, at, filled=None, visit=None):
    """Whether one medicine on the list is in the home. False when it isn't on this patient's list."""
    m = next((x["body"] for x in store.find(c, "medicines", pid) if x["key"] == key), None)
    if not m: return False
    store.put(c, "medicines", key, dict(in_the_home=bool(there), home_at=at, home_by=me["person_id"], home_visit=visit, **({"last_filled": filled} if filled else {})), pid, why="What's in the home"); return True

def found(c, me, pid, words, at, visit=None):
    """Something in the home that no list has. Gives back its key."""
    words = " ".join(words.split())[:160]; from_words = re.split(r"\s+\d|,", words)[0].strip().lower(); l = store.find(c, "medicines", pid)
    if same := next((x for x in l if x["body"].get("name", re.split(r"\s+\d|,", x["body"]["medicine"])[0].strip().lower()) == from_words), None): in_home(c, me, pid, same["key"], True, at, visit=visit); return same["key"]
    lists = {f: next((False for x in l if x["body"].get(f) is not None), None) for f in ("on_hospital_list", "on_office_list")}          # a list we have doesn't name it. A list we don't have says nothing
    key = f"medicines-{pid}-{slug(from_words) or 'other'}"; store.put(c, "medicines", key, dict(patient_id=pid, medicine=words, name=from_words, **lists, in_the_home=True, home_at=at, home_by=me["person_id"], home_visit=visit, last_filled=None, found_there=True, made_up=True), pid, why="Found in the home"); return key

def taking(c, pid):
    """What the patient takes now: (what they take, what was stopped and when, what nobody has settled, what was settled by an answer that doesn't say). A stopped medicine never lands on a list somebody goes home with."""
    takes, stopped, open_, vague = [], [], [], []
    for m in sorted((r["body"] for r in store.worked(c, "medicine-line", pid)), key=lambda m: m["name"]):
        if m["stopped"]: stopped.append((m["name"], m["stopped"]))
        elif m["state"] in ("open", "asked"): open_.append(m["name"])
        else: takes.append(m["now"] or m["medicine"]); m["state"] == "settled" and not m["settled"].get("what") and vague.append(m["name"])
    return takes, stopped, open_, vague
