"""Medicare's own payment grouper, in plain code (HH-683, HH-157). The tables are Medicare's own, in rules/medicare, and they're read by the last day on the claim.

A payment group is five characters. The first is where she came from and whether this is the first 30 days. The second is the kind of illness,
from the main diagnosis. The third is how much help she needs. The fourth is whether her other diagnoses add to the work. The last is always 1.

FAITH never picks a diagnosis and never offers one. It says what the codes on the claim come to, and what it can't work out."""
import csv, functools, gzip, os
from collections import namedtuple
HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "rules", "medicare")
Group = namedtuple("Group", "hipps where why")          # hipps: the five characters, with ? for one that can't be worked out. where: each part in words. why: what's wrong or missing
WHERE = {"1": "from the community, first 30 days", "2": "from a hospital or facility, first 30 days", "3": "from the community, later on", "4": "from a hospital or facility, later on"}
LEVEL, ADDED = {"A": "low", "B": "medium", "C": "high"}, {"1": "nothing added", "2": "a low addition for other diagnoses", "3": "a high addition for other diagnoses"}
ANSWERS = ("M1800", "M1810", "M1820", "M1830", "M1840", "M1850", "M1860")

def _rows(name):
    p = os.path.join(HERE, name)
    with (gzip.open(p, "rt", encoding="utf-8") if name.endswith(".gz") else open(p, encoding="utf-8")) as f: return list(csv.DictReader(f))
@functools.lru_cache
def _codes():
    out = {}
    for r in _rows("diagnosis-codes.csv.gz"): out.setdefault(r["code"], []).append(r)
    return out
@functools.lru_cache
def _table(name): return _rows(name)
def _on(l, day): return next((r for r in l if r["from"] <= day and (not r["to"] or day <= r["to"])), None)
def _all(name, day): return [r for r in _table(name) if r["from"] <= day and (not r["to"] or day <= r["to"])]
def bare(code): return (code or "").replace(".", "").strip().upper()
def code(c, day): return _on(_codes().get(bare(c), ()), str(day)[:10])
def main_problem(r):
    """Why Medicare won't take this code as the main diagnosis, or None."""
    if r is None: return "isn't a code Medicare knows on that date"
    if r["external_cause"] == "1": return "says how something happened, so it can't be the main diagnosis"
    if r["manifestation"] == "1": return "is a result of another illness, so it can't be the main diagnosis"
    if r["unacceptable_main"] == "1": return "can't be a main diagnosis"
    if r["group"] in ("NA", ""): return "isn't in any of Medicare's payment groups as a main diagnosis"
    return None

def added(main, others, day):
    """1, 2 or 3: what the other diagnoses add. One in the same chapter as the main one doesn't count."""
    count = [r for r in others if r and r["comorbidity"].lower() != "no_group" and (not main or r["chapter"] != main["chapter"])]; have = {r["comorbidity"] for r in count}
    if any(p["group1"] in have and p["group2"] in have for p in _all("comorbidity-pairs.csv", day)): return "3"
    return "2" if have & {g["name"] for g in _all("comorbidity-groups.csv", day) if g["low_comorbidity"] == "1"} else "1"

def points(answers, risks, day):
    """The points for the seven answers and the hospital risks, by Medicare's table. None when one of the seven is missing."""
    t = {(r["field"], r["response"]): int(r["response_category_point"]) for r in _all("function-answers.csv", day)}; risk = next(r for r in _all("function-answers.csv", day) if r["field"] == "M1033")
    try: n = sum(t[k, str(int(answers[k]))] for k in ANSWERS)
    except (KeyError, TypeError, ValueError): return None
    return n + (int(risk["response_category_point"]) if risks >= int(risk["response_limit"]) else 0)

def level(group, n, day):
    g = next(r for r in _all("clinical-groups.csv", day) if r["id"] == group); return "A" if n <= int(g["low_point"]) else "C" if n >= int(g["high_point"]) else "B"

def group(codes, day, early, facility, answers=None, risks=0):
    """codes: the main diagnosis first. day: the last day on the claim. answers: the seven function answers, when the record has them."""
    day = str(day)[:10]; l = [code(c, day) for c in codes]
    if not l: return Group(None, {}, "There's no diagnosis on it")
    main, rest = l[0], l[1:]; bad = main_problem(main)
    if bad: return Group(None, {}, f"{codes[0]} {bad}")
    if rest and rest[0] and rest[0]["awards"] == "1" and not main_problem(rest[0]): main, rest = rest[0], rest[1:]          # Medicare puts a few second codes in the first one's place
    n = points(answers or {}, risks, day); a, b, c, d = ("2" if facility else "1") if early else ("4" if facility else "3"), main["group"], "?" if n is None else level(main["group"], n, day), added(main, rest, day)
    name = next(r["description"] for r in _all("clinical-groups.csv", day) if r["id"] == b)
    return Group(a + b + c + d + "1", dict(source=WHERE[a], illness=name, function=LEVEL.get(c), added=ADDED[d]), None if n is not None else "The seven function answers Medicare uses aren't in the record")

def weights(hipps, day):
    """The weight for a group on that day, or the lowest and highest it could be when one part isn't known. Medicare's rate times this is the price before the local wage adjustment."""
    l = [r["weight"] for r in _all("weights.csv", str(day)[:10]) if all(x in (y, "?") for x, y in zip(hipps or "", r["hipps"])) and hipps]
    return (min(l, key=float), max(l, key=float)) if l else None
