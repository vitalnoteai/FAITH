"""The medicine list a new patient's chart starts with, and what a clinician finds in the home (HH-677).

The packet brings one or two lists. FAITH copies each line into the chart with the page it came from, and says where the two differ. It never
says which one is right. What's really in the home is a third list, and only somebody standing there can write it."""
import re
from collections import defaultdict
from . import db, engine, store
from .engine import referral
from .reading import packet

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
    store.put(c, "medicines", key, dict(in_the_home=bool(there), home_at=at, home_by=me["person_id"], home_visit=visit, home_after=ended(m), **({"last_filled": filled} if filled else {}), **({} if not m.get("home_words") or there and still(m) else dict(home_words=None, home_apart=False))), pid, why="What's in the home"); return True

def ended(m): return (m.get("settled") or {}).get("at") or m.get("stopped")          # what somebody had already said about it. A bottle found after that is news again
def still(m): return m.get("home_after") == ended(m)          # whether what a bottle said is from before that, or after. What was settled isn't an argument any more
def plain(words): return re.sub(r"[\u00b5\u03bc]g\b|\bug\b", "mcg", words, flags=re.I)
def reads(words): return packet.medicine(plain(words), True, None)
def called(m): return m["medicine"] if m and m["medicine"] != m["group"] else None          # Zestril is lisinopril. "Insulin" is a family, not a medicine
N = r"(?:\d[\d,]*(?:\.\d+)?|\.\d+)"
def doses(words):
    """Every amount that's written, in one unit, so 0.125 mg and 125 mcg are the same. Two medicines in one pill are two amounts, and 5-325 means mg with or without saying so."""
    w = plain(words).lower(); got = [(n, u) for l, u in re.findall(rf"({N}(?:\s*[-/]\s*{N})*)\s*(mcg|mg|gm|gram|g|unit|iu|ml|meq|%)", w) for n in re.findall(N, l)] + [(n, "mg") for p in re.findall(r"(?<![\d./-])(?=\d[\d.]*[-/]\d{3}|\d{3}[-/]\d\d)(\d[\d.]*)[-/](\d{2,3})(?![\d./-]|\s*(?:mcg|mg|gm|gram|g|unit|iu|ml|meq|%))", w) for n in p]
    by = dict(mcg=("mcg", 1), mg=("mcg", 1000), g=("mcg", 1e6), gm=("mcg", 1e6), gram=("mcg", 1e6), iu=("unit", 1)); return {(round(float(n.replace(",", "")) * by.get(u, (u, 1))[1], 6), by.get(u, (u, 1))[0]) for n, u in got}
MANY = dict(one="1", two="2", three="3", four="4", half="1/2")
def pills(m): x = re.search(r"\b(\d+(?:/\d+)?|one|two|three|four|half)(?: an?)?\s+(?:tab|cap|pill|puff|patch|drop|spray)", m["often"], re.I); return MANY.get(x[1].lower(), x[1]) if x else "1"
def slow(words):
    """Whether it's the kind that lasts all day, when the words say. Metoprolol tartrate and metoprolol succinate are two different pills."""
    w = words.lower(); return True if re.search(r"\b(?:er|xr|xl|sr|cr)\b(?=[\s,]*\d)|extended|metoprolol succinate|\btoprol", w) else False if re.search(r"\bir\b(?=[\s,]*\d)|immediate|metoprolol tartrate|lopressor", w) else None
def same(a, b):
    """Whether two ways of saying one medicine give the same amount as often. What one of them doesn't say can't be told apart, and both are shown anyway."""
    (x, m), (y, n) = [(doses(w), reads(w)) for w in (a, b)]; return (not x or not y or x == y) and (None in (slow(a), slow(b)) or slow(a) == slow(b)) and (not m or not n or referral.same_dose(m, n) and pills(m) == pills(n))
def bottles(words):
    """Two bottles read out in one breath are two medicines. "Label says 2 mg" is still about the one before it."""
    out = []
    for p in packet.one_each(words):
        if out and not packet.known(p) and not re.match(r"(?!label|bottle|dose|dated|strength|pill)[a-z-]{5,}\s+\d", p, re.I): out[-1] = words[words.index(out[-1]):words.index(p) + len(p)]
        else: out.append(p)
    return out

def found(c, me, pid, words, at, visit=None):
    """What a bottle says, in the words of whoever read it. On a list already: her words go beside it, and it's marked when the dose isn't the same. On no list: a line of its own. Gives back the keys."""
    return [one_found(c, me, pid, w, at, visit) for w in bottles(" ".join(words.split()))]

def one_found(c, me, pid, words, at, visit):
    name = lambda s: re.split(r"\s+\d|,", s)[0].strip().lower(); l = store.find(c, "medicines", pid); mine, is_ = name(words), called(reads(words)); every = sorted(l, key=lambda x: bool(x["body"].get("stopped")))
    if hit := next((x for x in every if x["body"].get("name", name(x["body"]["medicine"])) == mine), None) or is_ and next((x for x in every if called(reads(x["body"]["medicine"])) == is_), None):
        m = hit["body"]; said = list(dict.fromkeys([*(m.get("home_words") or () if still(m) else ()), words])); on = [m["now"]] if m.get("now") else [w for f, w in (("on_hospital_list", m.get("hospital_words")), ("on_office_list", m.get("office_words"))) if m.get(f) and w] or [m["medicine"]]
        store.put(c, "medicines", hit["key"], dict(in_the_home=True, home_at=at, home_by=me["person_id"], home_visit=visit, home_after=ended(m), home_words=said, home_apart=any(not any(same(w, o) for o in on) for w in said)), pid, why="What a bottle in the home says"); return hit["key"]
    lists = {f: next((False for x in l if x["body"].get(f) is not None), None) for f in ("on_hospital_list", "on_office_list")}          # a list we have doesn't name it. A list we don't have says nothing
    key, had, n = f"medicines-{pid}-{slug(mine) or 'other'}", {x["key"] for x in l}, 1
    while key + (f"-{n}" if n > 1 else "") in had: n += 1          # two names can come down to the same letters, and neither one takes the other's place
    key += f"-{n}" if n > 1 else ""; store.put(c, "medicines", key, dict(patient_id=pid, medicine=words, name=mine, **lists, in_the_home=True, home_at=at, home_by=me["person_id"], home_visit=visit, home_words=[words], home_apart=False, last_filled=None, found_there=True, made_up=True), pid, why="Found in the home"); return key

def taking(c, pid):
    """What the patient takes now: (what they take, what was stopped and when, what nobody has settled, what was settled by an answer that doesn't say). A stopped medicine never lands on a list somebody goes home with."""
    takes, stopped, open_, vague = [], [], [], []
    for m in sorted((r["body"] for r in store.worked(c, "medicine-line", pid)), key=lambda m: m["name"]):
        if m["stopped"]: stopped.append((m["name"], m["stopped"]))
        elif m["state"] in ("open", "asked"): open_.append(m["name"])
        else: takes.append(m["now"] or m["medicine"]); m["state"] == "settled" and not m["settled"].get("what") and vague.append(m["name"])
    return takes, stopped, open_, vague
