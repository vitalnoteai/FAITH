"""HH-627, 628, 629, 632, 634, 641, 645, 646: what a clinician enters is sorted, asked about and checked, by plain code, the same on the server and on the device.
# parallel: 4
The finished notes in the made-up chart are what each entry is compared with here. The answer key isn't: only scorer/score.py opens it."""
import csv, functools, json, os, random, re, subprocess, sys
from collections import Counter, defaultdict
import pytest
from faith import adapt
from faith.adapt.check import check, whole

HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "..", "..", "data", "made-up-agency", "patients"); JS = os.path.join(HERE, "..", "faith", "static", "field", "adapt.js")
WHO = {"RN": "SN", "LPN": "SN", "PT": "PT", "PTA": "PT", "OT": "OT", "COTA": "OT", "ST": "ST", "MSW": "MSW", "AIDE": "AIDE"}
NAMES = {"Plan of care": "plan_of_care", "Vital signs": "vital_signs", "Aide plan": "aide_plan"}
norm = lambda s: re.sub(r"[^a-z0-9#%./\"']+", " ", adapt.plain(s)).strip(" .")
bag = lambda t: Counter(re.findall(r"[a-z0-9']+", t.lower()))
need = {r["visit_type"]: r["sections_adapt_needs"].split() for r in csv.DictReader(open(os.path.join(HERE, "..", "..", "registers", "VISIT-TYPES.csv"), encoding="utf-8"))}

@functools.lru_cache(4)
def visits(branch):
    dx = defaultdict(list)
    for l in open(os.path.join(DATA, f"{branch}-orders.jsonl"), encoding="utf-8"):
        o = json.loads(l); dx[o["patient_id"]] += [x["words"] for x in o.get("diagnoses") or []]
    return [dict(id=r["visit_id"], patient=r["patient_id"], entries=r["entries"], visit=dict(type=r["visit_type"], discipline=WHO[r["role"]], sections=need[r["visit_type"]], diagnoses=dx[r["patient_id"]])) for r in map(json.loads, open(os.path.join(DATA, f"{branch}-visit-entries.jsonl"), encoding="utf-8"))]
def nurse(text, kind="NURSE", who="SN", **v): return adapt.sort([dict(n=1, text=text)], dict(type=kind, discipline=who, sections=need[kind], **v)), dict(type=kind, discipline=who, sections=need[kind], **v)

def said(r, i):
    """Something a clinician could have done with this note, different for each visit: placed a fact, thrown one out, picked a number, said a section wasn't done, opened some and struck an entry."""
    got = adapt.sort(r["entries"], r["visit"]); spot = [f"{l['n'][0]}:{l['from']}" for l in got["lines"]]; loose = [f"{u['n']}:{u['from']}" for u in got["unsorted"]]; secs = r["visit"]["sections"]; last = max((e.get("at") or "" for e in r["entries"]), default="")
    return dict(placed={**{k: adapt.SECTIONS[(i + j) % 10] for j, k in enumerate(spot[i % 5::7])}, **{k: "out" if (i + j) % 3 else "narrative" for j, k in enumerate(loose)}, **({spot[-1]: "out"} if i % 4 == 1 and spot else {})}, picked={k: y for q in got["two"][: i % 3] for k, y in ((q["key"], q["values"][i % 2]), (q["key"] + " as of", q["about"]))},
        not_done={secs[i % len(secs)]: "She asked to stop"} if i % 6 == 2 and secs else {}, opened={s: last if (i + j) % 5 else "" for j, s in enumerate(secs[: i % 11])}, struck=[r["entries"][0]["n"]] if i % 9 == 4 else [])

def every_visit(branch, tmp):
    """Sorted on the server and on the device, and the two are the same down to the letter. No word goes missing, and each fact is where the finished note has it."""
    rows = visits(branch); words = tmp / "words.json"; words.write_text(json.dumps(adapt.lists()))
    did = [None if i % 3 else said(r, i // 3) for i, r in enumerate(rows)]          # the note as a clinician would leave it, on every third visit
    p = subprocess.run(["node", os.path.join(HERE, "adapt", "run.mjs"), os.path.abspath(JS), str(words)], input="\n".join(json.dumps(dict(entries=r["entries"], visit=r["visit"], say=did[i])) for i, r in enumerate(rows)), capture_output=True, text=True); assert p.returncode == 0, p.stderr[-800:]
    device = p.stdout.splitlines(); assert len(device) == len(rows)
    note = {d["visit_id"]: d["text"] for d in map(json.loads, open(os.path.join(DATA, f"{branch}-documents.jsonl"), encoding="utf-8")) if d["kind"].startswith("Visit note, ")}; right = total = 0
    small = bag("um uh okay so alright let me see and then also no wait")
    for r, d, say in zip(rows, device, did):
        got = adapt.sort(r["entries"], r["visit"]); note_ = say and adapt.draft(r["entries"], say, r["visit"]); assert json.loads(json.dumps([got, adapt.ask(got, r["visit"])] + [note_] * bool(say))) == json.loads(d), r["id"]
        assert not say or not {(l["n"][0], l["from"]) for l in note_["lines"]} & {(int(k.split(":")[0]), int(k.split(":")[1])) for k, s in say["placed"].items() if s == "out"} and not [l for l in note_["lines"] if l["n"][0] in say["struck"]], r["id"]
        out = got["lines"] + [l for q in got["two"] for l in q["lines"]] + got["unsorted"]; lost = bag(" ".join(e["text"] for e in r["entries"])) - bag(" ".join(l["text"] for l in out)) - bag(" ".join(x["words"] for x in got["dropped"]))
        assert not set(lost) - set(small), (r["id"], lost)
        for l in got["lines"]: assert l["origin"] in ("seen", "measured", "done", "told", "carried", "unknown") and (l["origin"] != "carried" or l["first_dated"]) and l["n"], (r["id"], l)
        have = defaultdict(set); [have[l["section"]].add(norm(l["text"])) for l in got["lines"]]
        for line in note[r["id"]].split("\n"):
            s, _, t = line.partition(": "); s = NAMES.get(s, s.lower())
            if s not in adapt.SECTIONS: continue
            for f in (norm(x) for x in re.split(r"(?<=[.;])\s+", t)):
                if f: total += 1; right += any(f in h for h in have[s])
    assert right / total > .985, (branch, right, total)
def test_north_is_the_same_on_the_server_and_the_device_and_loses_nothing(tmp_path): every_visit("north", tmp_path)
def test_south_is_the_same_on_the_server_and_the_device_and_loses_nothing(tmp_path): every_visit("south", tmp_path)
def test_east_is_the_same_on_the_server_and_the_device_and_loses_nothing(tmp_path): every_visit("east", tmp_path)
def test_west_is_the_same_on_the_server_and_the_device_and_loses_nothing(tmp_path): every_visit("west", tmp_path)

def test_every_alphabet_is_the_same_on_the_server_and_the_device(tmp_path):
    """Names with accents, small numbers, and words in Cyrillic, Greek, Arabic, Hindi and Chinese, mixed in with what nurses really write. Nothing goes missing, whichever alphabet it's in."""
    pick = random.Random(12); words = tmp_path / "words.json"; words.write_text(json.dumps(adapt.lists())); real = [e["text"] for r in visits("north")[:400] for e in r["entries"]]
    odd = ["Ra\u00fal", "\u00c9sta", "Nu\u00f1ez", "\u041d\u043e\u0433\u0430 \u0431\u043e\u043b\u0438\u0442", "\u042f \u0443\u043f\u0430\u043b\u0430", "\u5979\u7684\u817f\u5f88\u75db", "\u3002", "O\u2082 sat 91%", "SpO\u2082 88%", "\u201c\u00c9sta pierna me duele\u201d", "\"\u041d\u0435\u0442\"", "\u03c0\u03cc\u03bd\u03bf\u03c2", "\u0130stanbul", "stra\u00dfe", "\u0627\u0644\u0645", "\u0926\u0930\u094d\u0926", "\u0669\u0665", "98\u00b0F", "\u00bd cup", "3\u00d74 cm", "\u2264 2 L", "Nguy\u1ec5n Th\u1ecb", "na\u00efve", "caf\u00e9", "\U0001f44d", "O\u2019Brien", "\u212b", "\ufb01rst", "1\u20442", "\u1e9e", "5\u20137", "\u00b5g", "x\u00b2"]
    texts = []
    for _ in range(2500):
        t = pick.choice(real).split(" "); [t.insert(pick.randrange(len(t) + 1), pick.choice(odd)) for _ in range(pick.randint(1, 5))]; texts.append("".join(w + pick.choice([" "] * 12 + [". ", ", ", "; ", "\n", "\u00a0", " and then "]) for w in t).strip())
    texts += odd + [f"{o} {o}" for o in odd]; asked = dict(type="SOC", discipline="SN", sections=need["SOC"]); p = subprocess.run(["node", os.path.join(HERE, "adapt", "run.mjs"), os.path.abspath(JS), str(words)], input="\n".join(json.dumps(dict(entries=[dict(n=1, text=t)], visit=asked, say=None)) for t in texts), capture_output=True, text=True); assert p.returncode == 0, p.stderr[-800:]
    letters = lambda s: Counter(c for c in s if c.isalpha() and ord(c) > 127)
    for t, d in zip(texts, p.stdout.splitlines(), strict=True):
        got = adapt.sort([dict(n=1, text=t)], asked); far = lambda x: len(t[:x].encode("utf-16-le")) // 2          # a browser counts a picture character as two
        same = lambda x: {k: far(v) if k in ("from", "to") else [[far(a), far(b)] for a, b in v] if k == "parts" else same(v) for k, v in x.items()} if isinstance(x, dict) else [same(y) for y in x] if isinstance(x, (list, tuple)) else x
        assert same([got, adapt.ask(got, asked)]) == json.loads(d), t
        out = got["lines"] + [l for q in got["two"] for l in q["lines"]] + got["unsorted"] + [dict(text=x["words"]) for x in got["dropped"]]; assert not letters(t.upper()) - letters(" ".join(l["text"] for l in out).upper()), t
    for t in ("\u00b5g 50 of thyroid medicine taken today", "\u03bcg 50 of thyroid medicine taken today", "mg 5 of morphine taken", "mL 30 drained from the wound"): assert [l["text"] for g in [adapt.sort([dict(n=1, text=t)], asked)] for l in g["lines"] + g["unsorted"]] == [t]
    # and placed in Medicines by hand, on both sides. A capital \u00b5 is drawn like an M, and that's a thousand times the dose
    units = ["\u00b5g 50 taken today", "\u03bcg 50 taken today", "mg 5 taken"]; say = dict(placed={"1:0": "medicines"}); p = subprocess.run(["node", os.path.join(HERE, "adapt", "run.mjs"), os.path.abspath(JS), str(words)], input="\n".join(json.dumps(dict(entries=[dict(n=1, text=t)], visit=asked, say=say)) for t in units), capture_output=True, text=True); assert p.returncode == 0, p.stderr[-800:]
    for t, d in zip(units, p.stdout.splitlines(), strict=True): assert [[l["section"], l["text"]] for l in adapt.draft([dict(n=1, text=t)], say, asked)["lines"]] == [[l["section"], l["text"]] for l in json.loads(d)[2]["lines"]] == [["medicines", t]]

def test_every_section_left_out_the_first_time_is_asked_about_and_nothing_is_written_in_it():
    asked = missed = 0
    for b in ("north", "south", "east", "west"):
        for r in visits(b):
            late = [e for e in r["entries"] if e.get("after_adapt_asked")]
            if not late: continue
            first = adapt.sort([e for e in r["entries"] if not e.get("after_adapt_asked")], r["visit"]); q = adapt.ask(first, r["visit"]); have = {l["section"] for l in first["lines"]}
            for s in {adapt.sort([e], r["visit"])["lines"][0]["section"] for e in late if adapt.sort([e], r["visit"])["lines"]} & set(need[r["visit"]["type"]]):
                if s in {x["section"] for x in q if x["kind"] == "empty"}: asked += 1; assert s not in have or s == "vital_signs" or next(x for x in q if x["section"] == s)["why"].startswith("Only "), r["id"]
                elif s not in have: missed += 1
    assert asked > 2500 and missed == 0, (asked, missed)

def test_a_section_with_only_leaving_home_or_only_a_reading_still_gets_its_question():
    q = lambda t: {x["section"]: x for x in adapt.ask(*nurse(t)) if x["kind"] == "empty"}
    a = q("Leaving home takes two people and a wheelchair, and she slept the rest of the day. BP 120/70, pulse 70, breathing 16"); assert "leave home" in a["assessment"]["why"]
    a = q("Lungs clear in all fields. Leaving home takes two people and a wheelchair"); assert "assessment" not in a
    a = q("Checked oxygen level 91% on 2 liters at rest"); assert "Only a reading" in a["interventions"]["why"]
    a = q("Checked oxygen level 91% on 2 liters at rest. Taught her pursed lip breathing and she did it back"); assert "interventions" not in a

def test_no_question_leads_or_names_a_score_a_code_or_money():
    said = {r["question"] for r in adapt.read("adapt-asks.csv")}; assert len(said) > 20
    for q in said: assert q.endswith("?") and not re.search(r"\$|\bscore|\bcode\b|\bpay|\bpaid|\bbill|\bcover|reimburs|\bplan will|\bM\d{4}\b|\bGG\d|didn't the|wasn't the|isn't it|would you say|\bshould (?:say|show|be)\b|skilled", q, re.I), q

def test_a_stock_phrase_isnt_the_whole_story():
    said = ["Patient tolerated treatment well", "pt tol tx well", "Did well today", "No change", "Continue plan of care", "Vital signs within normal limits, doing well", "Tolerated well, no issues", "Doing fine", "Stable", "Tolerated procedure well"]
    for t in said:
        got, v = nurse(t); assert [q for q in adapt.ask(got, v) if q["section"] in ("interventions", "assessment", "narrative")], t
    got, v = nurse("Taught him to check his weight every morning and call for a gain of 3 pounds. He could say it back. Tolerated well. Wound smaller than last week, 2 x 1 cm. Next visit measure again. Heel wound clean, no odor. BP 120/70, pulse 70, breathing 16. Patient signed. Pain 2 of 10")
    assert not [q for q in adapt.ask(got, v) if q["kind"] == "stock"], adapt.ask(got, v)

def test_when_no_skilled_need_shows_it_says_so_and_no_note_gains_one():
    got, v = nurse("Checked vital signs. No change since last visit. Will continue visits as ordered"); q = adapt.ask(got, v)
    assert [x for x in q if x["kind"] in ("need", "empty") and x["section"] == "interventions"]; assert " ".join(l["text"] for l in got["lines"]).lower() == "checked vital signs no change since last visit will continue visits as ordered"
    v["not_done"] = {"interventions": "There wasn't one"}; assert not [x for x in adapt.ask(got, v) if x["section"] == "interventions"]

CORRECTED = [("BP one forty no sorry one thirty eight over seventy six", "138/76", "one forty"), ("weight 165 no wait 156 pounds", "156", "165"), ("wound on the left, no wait, right heel", "right", "left"), ("walked 50 make that 60 feet", "60", "50"), ("sugar was 210 scratch that 201", "201", "210"), ("the visit is Tuesday I mean Thursday", "thursday", "tuesday"),
             ("pain is a five no four out of ten", "four", "five"), ("temp 98.6 correction 99.6", "99.6", "98.6"), ("Keflex two fifty scratch that five hundred four times a day", "500 four times", "two fifty")]
def test_a_number_taken_back_out_loud_is_dropped_and_shown():
    for t, kept, gone in CORRECTED:
        got = adapt.sort([dict(n=1, text=t)]); said = adapt.plain(" ".join(l["text"] for l in got["lines"] + got["unsorted"])); assert kept in said and re.search(rf"(?<![\d.]){re.escape(gone)}(?![\d.])", said) is None, (t, said)
        assert [d for d in got["dropped"] if d["said"].lower().startswith(gone) and d["n"] == 1], t
    n = 0
    for r in visits("north"):
        for d in adapt.sort(r["entries"], r["visit"])["dropped"]: n += 1; assert d["said"] != d["kept"] and d["words"]
    assert n > 60

def test_two_numbers_and_no_correction_is_a_question_and_neither_goes_in():
    got, v = nurse("Weight 165 pounds. Taught low salt meals. Weight 156 pounds"); q = [x for x in adapt.ask(got, v) if x["kind"] == "two"]
    assert q and q[0]["values"] == ["165", "156"] and not [l for l in got["lines"] if "eight 1" in l["text"]] and len(got["two"][0]["lines"]) == 2
    for fine in ("BP 138/76 sitting. BP 120/70 standing", "Pain 5 before the walk. Pain 3 after the walk", "Oxygen 95% on room air. Oxygen 88% after walking"): assert not nurse(fine)[0]["two"], fine

def test_what_the_clinician_does_with_the_note_stands_and_nothing_can_be_signed_unseen():
    at = lambda m: f"2026-06-15T10:{m:02}"; v = dict(type="NURSE", discipline="SN", sections=need["NURSE"]); e = [dict(n=1, at=at(1), text="BP 138/76 pulse 80. Weight 165 pounds"), dict(n=2, at=at(2), text="Weight 156 pounds"), dict(n=3, at=at(3), text="Zebra on the porch"), dict(n=4, at=at(4), text="Taught low salt meals")]
    d = adapt.draft(e, {}, v); kinds = lambda d: Counter(x["kind"] for x in d["left"]); assert kinds(d)["two"] == 1 and kinds(d)["unsorted"] == 1 and kinds(d)["open"] == len(d["sections"]) and not any("Weight" in l["text"] for l in d["lines"])
    u = d["unsorted"][0]; d = adapt.draft(e, dict(picked={"weight": "156"}, placed={f"{u['n']}:{u['from']}": "narrative"}), v)
    assert [l["text"] for l in d["lines"] if "eight 1" in l["text"]] == ["Weight 156 pounds"] and [x["said"] for x in d["dropped"]] == ["165"] and [l["origin"] for l in d["lines"] if l["section"] == "narrative" and "Zebra" in l["text"]] == ["unknown"] and not kinds(d)["two"] and not kinds(d)["unsorted"]
    empty = [s["section"] for s in d["sections"] if not s["n"]] + ["narrative"]; say = dict(picked={"weight": "156"}, placed={f"{u['n']}:{u['from']}": "out"}, not_done={s: "Not needed today" for s in empty}, opened={s: at(5) for s in adapt.SECTIONS}); d = adapt.draft(e, say, v)
    assert not d["left"] and "Zebra on the porch" in [x["words"] for x in d["dropped"]], d["left"]
    d = adapt.draft(e + [dict(n=5, at=at(6), text="Breathing 18")], say, v); assert [x for x in d["left"]] == [dict(kind="open", section="vital_signs", n=1)]          # added after they looked, so that section has to be looked at again
    d = adapt.draft(e, dict(say, struck=[4]), v); assert not [l for l in d["lines"] if "salt" in l["text"]]

def test_real_speech_lands_where_a_clinician_would_put_it():
    """Written by someone who couldn't see the lists, and used to improve them since. The honest first scores are in scorer/results.csv."""
    good = Counter(); all_ = Counter()
    for f in sorted(x for x in os.listdir(os.path.join(HERE, "adapt")) if x.startswith("speech")):
        for r in csv.DictReader(open(os.path.join(HERE, "adapt", f), encoding="utf-8")):
            got = adapt.sort([dict(n=1, text=r["text"])], dict(discipline=WHO[r["who"]])); lines = got["lines"] + [l for q in got["two"] for l in q["lines"]] + [dict(u, section="unsorted") for u in got["unsorted"]]
            for x in json.loads(r["facts"]):
                w = set(bag(x["words"])); best = max(lines, key=lambda l: len(w & set(bag(l["text"]))), default=dict(section="none")); all_[f] += 1; good[f] += best["section"] in x["section"].split("/")
    assert all(good[f] / all_[f] > (.84 if f < "speech3" else .6) for f in all_), {f: round(good[f] / all_[f], 3) for f in all_}

def changed(t):
    if m := re.search(r"\d+", t): yield "number", t[:m.end() - 1] + str((int(m[0][-1]) + 3) % 10) + t[m.end():]
    if m := re.search(r"\b(left|right)\b", t): yield "side", t[:m.start()] + ("right" if m[0] == "left" else "left") + t[m.end():]
    if m := re.search(r"\b(no|not|without) ", t, re.I): yield "no", t[:m.start()] + t[m.end():]
    else: yield "no", "No " + t[0].lower() + t[1:]
    if m := re.search(r"\bmg\b", t): yield "dose", t[:m.start()] + "mcg" + t[m.end():]
    yield "word", t + " with the surgeon present"
def test_the_second_reader_blocks_what_nobody_said():
    pick = random.Random(4); rows = pick.sample(visits("west"), 500); through = Counter(); tried = Counter(); held = 0
    for r in rows:
        by = {e["n"]: e["text"] for e in r["entries"]}; got = adapt.sort(r["entries"], r["visit"]); gone = [d["said"] for d in got["dropped"]]
        for l in got["lines"]:
            under = [" . ".join(by[l["n"][0]][a:z] for a, z in l["parts"])]; tried["true"] += 1; held += not check(l["text"], under, gone)["ok"]; assert whole(l["text"], adapt.clean(under[0]))["ok"], l
            for kind, t in changed(l["text"]): tried[kind] += 1; through[kind] += check(t, under, gone)["ok"]
    assert tried["number"] > 900 and not through["number"] and not through["side"] and not through["dose"] and not through["word"] and through["no"] <= tried["no"] / 1000, (tried, through)
    assert held <= tried["true"] / 500, (held, tried["true"])          # a true line held back shows as the clinician's own words, and it should be rare
INVENTED = ["Denies any falls at home", "Wound measures 4 x 3 cm", "Lisinopril 10 mg once a day", "Left calf swollen and warm", "She walked 200 feet", "Doctor Hale ordered a scan", "Daughter gives the insulin", "Oxygen 88% on room air", "Skin torn on the left forearm", "Pain 9 of 10"]
def test_a_hundred_invented_facts_are_all_blocked():
    rows = random.Random(9).sample(visits("east"), 10)
    for r in rows:
        said = [e["text"] for e in r["entries"]]
        for t in INVENTED: assert t.lower() in " ".join(said).lower() or not check(t, said)["ok"], (r["id"], t)

def test_the_device_and_the_checker_bring_nothing_in():
    js = open(JS, encoding="utf-8").read(); assert not re.search(r"\bimport\b|\bfetch\(|XMLHttp|https?://", js)
    src = open(os.path.join(HERE, "..", "faith", "adapt", "check.py"), encoding="utf-8").read(); assert re.findall(r"^\s*(?:from|import) .*", src, re.M) == ["import re"]          # HH-646: it's something other than what wrote the line
