"""What Medicare's published formula expects a patient's function to be at discharge (HH-668), worked out the way its report says.

The numbers are Medicare's own, copied as text into rules/medicare-function-2026.csv from the file it publishes for episodes that end
on or after January 1, 2026. This is plain arithmetic, and every term is given back, so a person with a calculator can check it:

    expected = the starting number + 0.8957 x her score at the start - 0.0088 x that score squared + one number for each answer that's true of her

An item nobody could do gets a value from a second formula in the same file, never a 1. When an answer the formula needs isn't in the
record there is no expected score. FAITH says which answers are missing and never fills one in."""
import csv, functools, math, os
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from types import SimpleNamespace as Box

HERE = os.path.dirname(os.path.abspath(__file__)); FROM = date(2026, 1, 1)
VERSION = "Medicare's numbers for episodes that end on or after January 1, 2026"
SOURCE = "https://www.cms.gov/files/document/dc-function-imputation-risk-adjustment-appendix-hh-2024-1-xlsx.xlsx"
ITEMS = {"eating": "GG0130A", "oral_hygiene": "GG0130B", "toileting_hygiene": "GG0130C", "roll_left_right": "GG0170A", "lying_to_sitting": "GG0170C", "sit_to_stand": "GG0170D",
         "chair_transfer": "GG0170E", "toilet_transfer": "GG0170F", "walk_10_feet": "GG0170I", "walk_50_feet": "GG0170J"}
WALK, WHEEL = ("GG0170I", "GG0170J"), "GG0170R"
MORE = {"GG0130E": "Shower or bathe", "GG0130F": "Upper body dressing", "GG0130G": "Lower body dressing", "GG0130H": "Putting on and taking off shoes", "GG0170B": "Sitting to lying", "GG0170G": "Car transfer",
        "GG0170K": "Walk 150 feet", "GG0170L": "Walk on uneven ground", "GG0170M": "One step", "GG0170N": "Four steps", "GG0170O": "Twelve steps", "GG0170P": "Picking up an object"}
NOT_DONE, SKIPPED = {"07", "09", "10", "88", "-"}, "^"

# Every answer the formula needs besides her scores: what to ask, the answers, and Medicare's own item. An answer with no number of its own is listed too, because "no" is an answer.
ASK = {
    "surgery": ("Is this care after surgery?", [("yes", "Yes"), ("no", "No")], "M1021 and M1023"),
    "before_self_care": ("Before this, how much help was needed with bathing, dressing, eating and the toilet?", [("independent", "None"), ("some-help", "Some"), ("dependent", "All of it was done for her")], "GG0100A"),
    "before_walking": ("Before this, how much help was needed to get around indoors?", [("independent", "None"), ("some-help", "Some"), ("dependent", "All of it was done for her")], "GG0100B"),
    "before_stairs": ("Before this, how much help was needed on stairs?", [("independent", "None"), ("some-help", "Some"), ("dependent", "All of it was done for her")], "GG0100C"),
    "before_thinking": ("Before this, how much help was needed to plan the day, shop and remember medicines?", [("independent", "None"), ("some-help", "Some"), ("dependent", "All of it was done for her")], "GG0100D"),
    "device": ("What was used to get around before this?", [("walker", "Walker"), ("wheelchair", "Wheelchair or scooter"), ("lift", "Mechanical lift"), ("brace-or-limb", "Brace or artificial limb")], "GG0110"),
    "sore_2": ("Is there a stage 2 pressure sore?", [("yes", "Yes"), ("no", "No")], "M1311A1"),
    "sore_3": ("Is there a stage 3, stage 4 or unstageable pressure sore?", [("yes", "Yes"), ("no", "No")], "M1311B1 to F1"),
    "thinking": ("How is their thinking today?", [("ok", "Alert, or needs a prompt now and then"), ("moderate", "Needs help in some situations"), ("severe", "Needs a lot of help, or is confused all the time")], "M1700"),
    "bladder": ("Any trouble holding urine?", [("continent", "No"), ("incontinent", "Yes"), ("catheter", "There's a catheter")], "M1610"),
    "bowel": ("Any trouble holding stool?", [("continent", "No, or almost never"), ("less-than-daily", "At times"), ("always", "All the time")], "M1620"),
    "help_when": ("When is someone there to help?", [("none", "Never, or now and then"), ("nights", "Every night"), ("days", "Every day in the daytime"), ("around-the-clock", "Around the clock")], "M1100"),
    "lives": ("Who do they live with?", [("alone", "Alone"), ("with-someone", "With someone"), ("congregate", "In a place with other residents")], "M1100"),
    "came_from": ("Where were they in the 14 days before this?", [("facility", "In a hospital or facility, and care is just starting"), ("home", "At home, and care is just starting"), ("inpatient-return", "In a hospital, and coming back to our care")], "M0100 and M1000"),
    "weight": ("Body mass index", [("low", "12 to 19"), ("ordinary", "Over 19, up to 50"), ("high", "Over 50")], "M1060"),
    "risk": ("What could put them back in the hospital?", [("falls", "Falls in the last year"), ("hospital-stays", "More than one hospital stay"), ("er-visits", "More than one emergency visit"), ("decline", "A drop in mood, thinking or behavior"), ("not-following", "Trouble following instructions"), ("five-medicines", "Five or more medicines")], "M1033"),
    "confusion": ("How often were they confused in the last 14 days?", [("none", "Never, or only in new situations"), ("moderate", "On waking, at night, or in the day and evening but not always"), ("severe", "All the time")], "M1710"),
    "oral_medicines": ("Can they take their own pills safely?", [("ok", "Yes, or with them set up"), ("needs-help", "No, somebody has to give them")], "M2020"),
    "safety": ("Who keeps them safe when we aren't there?", [("none-needed", "Nobody needs to"), ("gives-help", "Somebody already does"), ("needs-training", "Somebody would, with teaching"), ("not-likely", "Somebody could, and isn't likely to"), ("nobody", "Someone is needed and there's nobody")], "M2102f"),
}
SEVERAL = {"device", "risk"}          # more than one can be true, and none is an answer
CONDITIONS = "Medicare's condition groups for the diagnoses"

@functools.lru_cache
def numbers():
    with open(os.path.join(HERE, "rules", "medicare-function-2026.csv"), encoding="utf-8", newline="") as h: return {r["what"]: r for r in csv.DictReader(h)}
def four(x): return Decimal(x).quantize(Decimal("0.0001"), ROUND_HALF_UP)
def age_group(age): return next(k for top, k in ((34, "under-35"), (44, "35-44"), (54, "45-54"), (64, "55-64"), (74, None), (84, "75-84"), (90, "85-90"), (999, "over-90")) if age <= top)
def total(scores): return sum(scores[i] for i in ITEMS) if scores and all(isinstance(scores.get(i), int) and 1 <= scores[i] <= 6 for i in ITEMS) else None

def true_of(answers):
    """The rows of Medicare's table that are true of her."""
    out = []
    if g := age_group(answers["age"]): out.append("age:" + g)
    for q in ASK:
        v = answers[q]; out += [f"{q}:{x}" for x in (v if q in SEVERAL else [v]) if f"{q}:{x}" in numbers()]
    if answers.get("wheels"): out.append("wheels:yes")
    return out + [c for c in ("condition:" + x for x in answers["conditions"]) if c in numbers()]

def missing(answers, scores):
    """Every answer the formula needs that the record doesn't have, in plain words."""
    out = [] if isinstance(answers.get("age"), int) else ["Age"]
    out += [f"{words} ({item})" for q, (words, _, item) in ASK.items() if answers.get(q) is None]
    if answers.get("conditions") is None: out.append(CONDITIONS)
    codes = by_code(scores); gaps = [i for i, c in ITEMS.items() if codes.get(c) is None]
    out += [f"A score for {i.replace('_', ' ')}" for i in gaps]
    if not gaps and any(str(codes[c]) in NOT_DONE | {SKIPPED} for c in ITEMS.values()): out += [f"{w} ({c})" for c, w in MORE.items() if codes.get(c) is None]          # only filling in for an item nobody did takes the others
    return out

def by_code(scores):
    """Scores by Medicare's item number, whichever way they were named."""
    return {ITEMS.get(k, k): v for k, v in (scores or {}).items()}

def wheeler(codes): return str(codes.get("GG0170I")) in NOT_DONE and any(isinstance(codes.get(c), int) for c in (WHEEL, "GG0170S"))
def normal(z): return (1 + math.erf(z / math.sqrt(2))) / 2

def estimated(item, codes, rows, when="start"):
    """Medicare's value for an item nobody could do, from everything else about her. Six chances weighed together, to four decimals."""
    n, col, wheels = numbers(), f"{when}_{item}", wheeler(codes); z = 0.0; used = []
    places = {"GG0170I": WHEEL if wheels else "GG0170I", "GG0170J": WHEEL if wheels else "GG0170J", "GG0170K": "GG0170S" if wheels else "GG0170K", "GG0170L": "GG0170S" if wheels else "GG0170L"}
    for r in rows: b = float(n[r][col] or 0); z += b; used.append((r, b, 1))
    for r in n:
        if not r.startswith("score:"): continue
        _, code, kind = r.split(":"); v = codes.get(places.get(code, code)); b = float(n[r][col] or 0)
        x = v if kind == "score" and isinstance(v, int) else 1 if kind == "not-done" and str(v) in NOT_DONE else 1 if kind == "skipped" and v == SKIPPED else 0
        if x and b: z += b * x; used.append((r, b, x))
    cuts = [normal(float(n[f"threshold:{i}"][col]) - z) for i in range(1, 6)]; chances = [cuts[0], *(b - a for a, b in zip(cuts, cuts[1:])), 1 - cuts[4]]
    return four(repr(sum((i + 1) * c for i, c in enumerate(chances)))), dict(z=z, chances=chances, used=used)

def start_total(answers, scores, rows):
    """Her score at the start, 10 to 60, with an estimate for each item nobody could do. A person who only uses a wheelchair is scored on it twice, in place of the two walks."""
    codes = by_code(scores); wheels = wheeler(codes); filled = {}; t = Decimal(0)
    for c in ITEMS.values():
        use, twice = (WHEEL, False) if wheels and c in WALK else (c, False); v = codes.get(use)
        if not isinstance(v, int): v = filled[use] = filled.get(use) or estimated(use, codes, rows)[0]
        t += v
    return four(t), filled

def expected(answers, scores):
    """Box(score, terms, filled, missing). score is None when something is missing. terms adds up to it, one line for each number used."""
    gone = missing(answers, scores)
    if gone: return Box(score=None, terms=[], filled={}, missing=gone, version=VERSION)
    n = numbers(); rows = true_of(dict(answers, wheels=wheeler(by_code(scores)))); start, filled = start_total(answers, scores, rows); num = lambda k: Decimal(n[k]["expected_at_discharge"])
    terms = [("The number everyone starts from", num("always"), Decimal(1)), ("The score at the start", num("start:total"), start), ("The score at the start, squared", num("start:squared"), start * start)]
    terms += [(n[r]["medicares_name"], num(r), Decimal(1)) for r in rows if n[r]["expected_at_discharge"]]
    s = four(sum(b * x for _, b, x in terms))
    return Box(score=min(s, Decimal(60).quantize(Decimal("0.0001"))), terms=[dict(name=a, number=str(b), times=str(x), adds=str(four(b * x))) for a, b, x in terms], filled={k: str(v) for k, v in filled.items()}, missing=[], version=VERSION)

SILENT = ("R40.2", "R40.3", "G97.82", "G93.9", "G82.51", "G82.53", "S14.11", "G83.5", "G93.1", "G93.5", "G93.6")          # the diagnoses in the report's first exhibit
def left_out(reason, days, age=None, to_hospice=False, codes=(), thinking=None):
    """Why Medicare leaves this episode out of the measure, or None when it counts. reason is the last assessment's own number."""
    if reason in (6, 7): return "It ended in a transfer to a hospital or facility"
    if reason == 8: return "The patient died at home"
    if days is not None and days < 3: return "It lasted less than 3 days"
    if to_hospice: return "The patient was discharged to hospice"
    if age is not None and age < 18: return "The patient is under 18"
    if thinking == "severe" and any(str(c).startswith(SILENT) for c in codes): return "The patient can't respond, by Medicare's list of diagnoses"
    return None
