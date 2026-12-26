"""Scores ADAPT against the key, for score.py. It gives ADAPT each visit's entries the way they came in, and only then opens the key.
It prints counts, kinds and ADAPT's own words. It doesn't print the key's."""
import csv, json, os, re
from collections import Counter, defaultdict
from multiprocessing import Pool
from faith import adapt
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); DATA = os.path.join(ROOT, "data", "made-up-agency")
WHO = {"RN": "SN", "LPN": "SN", "PT": "PT", "PTA": "PT", "OT": "OT", "COTA": "OT", "ST": "ST", "MSW": "MSW", "AIDE": "AIDE"}
facts = lambda s: [x for x in (norm(p) for p in re.split(r"(?<=[.;!?])\s+", s)) if x]          # the key keeps an entry's facts in one line, and ADAPT keeps each one apart
norm = lambda s: re.sub(r"[^a-z0-9#%./\"']+", " ", adapt.plain(s)).strip(" .")
rows = lambda *p: [json.loads(l) for l in open(os.path.join(DATA, *p), encoding="utf-8")]

def visits():
    need = {r["visit_type"]: r["sections_adapt_needs"].split() for r in csv.DictReader(open(os.path.join(ROOT, "registers", "VISIT-TYPES.csv"), encoding="utf-8"))}
    for b in ("north", "south", "east", "west"):
        dx = defaultdict(list)
        for o in rows("patients", f"{b}-orders.jsonl"): dx[o["patient_id"]] += [x["words"] for x in o.get("diagnoses") or []]
        for r in rows("patients", f"{b}-visit-entries.jsonl"): yield r["visit_id"], r["entries"], dict(type=r["visit_type"], discipline=WHO[r["role"]], sections=need[r["visit_type"]], diagnoses=dx[r["patient_id"]])

def one(a):
    vid, entries, v = a; first = adapt.sort([e for e in entries if not e.get("after_adapt_asked")], v); every = adapt.sort(entries, v)
    return vid, v["type"], every, adapt.ask(first, v), {e["n"]: e["text"] for e in entries}

def score(show=False):
    with Pool(3) as p: mine = p.map(one, list(visits()), chunksize=100)
    key = {k["visit_id"]: k for k in rows("answer-key", "adapt-expected.jsonl")}; sec, org, ask, fix, wrong = Counter(), Counter(), Counter(), Counter(), Counter()
    for vid, kind, got, asked, entries in mine:
        k = key.get(vid)
        if not k: continue
        have = [(norm(l["text"]), l["section"], l["origin"]) for l in got["lines"]] + [(norm(l["text"]), "asked which is right", "") for q in got["two"] for l in q["lines"]] + [(norm(u["text"]), "not sorted yet", "") for u in got["unsorted"]]
        where = {i: s for s, ids in k["sections"].items() for i in ids}
        for i, w in ((i, w) for i, text in k["lines"].items() for w in facts(text)):
            s = where.get(i, "none"); hits = [h for h in have if w and w in h[0]]; hit = next((h for h in hits if h[1] == s), hits[0] if hits else None)
            sec[(s, "right" if hit and hit[1] == s else "lost" if not hit else "elsewhere")] += 1
            if hit and hit[1] != s: wrong[(s, hit[1], re.sub(r"\d[\d./]*", "#", hit[0])[:80])] += 1
            if not hit: wrong[(s, "lost", re.sub(r"\d[\d./]*", "#", " ".join(h[0] for h in have if set(h[0].split()) & set(w.split()[:3])))[:80])] += 1
            if hit: org[(k["where_each_line_came_from"].get(i), hit[2])] += 1
        for e in k.get("clinician_corrected_a_number_in") or ():
            ids = [i for i in k["lines"] if i == str(e) or i.startswith(f"{e}.")]; ok = all(any(w in h[0] for h in have) for i in ids for w in facts(k["lines"][i])) and any(str(d["n"]) == str(e) for d in got["dropped"]); fix[ok] += 1
        want, said = {q["section"] for q in k.get("should_ask") or ()}, {q["section"] for q in asked if q["kind"] == "empty"}
        own = said | {q["section"] for q in asked if q["kind"] == "stock"}          # a stock phrase standing alone gets the same question, worded the same, as an empty section
        for s in want: ask[(s, "asked" if s in own else "not asked")] += 1
        for s in said - want: ask[(s, "extra")] += 1
        ask["other questions"] += sum(1 for q in asked if q["kind"] != "empty")
    table = [dict(kind=s, planted=sum(sec[(s, x)] for x in ("right", "elsewhere", "lost")), caught=sec[(s, "right")], missed=sec[(s, "lost")], false=sec[(s, "elsewhere")]) for s in sorted({s for s, _ in sec})]
    gaps = [dict(kind="gap: " + s, planted=ask[(s, "asked")] + ask[(s, "not asked")], caught=ask[(s, "asked")], missed=ask[(s, "not asked")], false=ask[(s, "extra")]) for s in sorted({x[0] for x in ask if isinstance(x, tuple)})]
    fixed = [dict(kind="number taken back", planted=sum(fix.values()), caught=fix[True], missed=fix[False], false=0)]
    print("how each line is known (the key's word, ADAPT's word):", dict(org.most_common(20))); print("questions besides empty sections:", ask["other questions"])
    if show: [print(n, *w) for w, n in wrong.most_common(40)]
    return table + gaps + fixed
