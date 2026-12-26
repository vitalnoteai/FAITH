"""ADAPT's plain-code core. It splits what a clinician tapped, typed or said into single facts, puts each in its section in their own
words, and asks about what's missing (HH-627 to HH-632, HH-639 to HH-641, HH-645). It never writes a word of its own.

static/field/adapt.js does exactly the same on the device, from the same lists, so a visit works with no signal. rules/adapt-*.csv holds
the words, and a nurse can read and correct them. In them a/b is either word, * is any ending, # is any number, ... is up to eight
words that don't say no, and ^ means the fact starts that way. A test runs both over every made-up visit and finds no difference.

    lines, unsorted, dropped, two = the parts of sort(entries, visit)
    questions = ask(sorted, visit)"""
import csv, functools, hashlib, json, os, re
from ..rules.library import HERE

SECTIONS = ("vital_signs", "assessment", "skin", "diagnoses", "medicines", "interventions", "plan_of_care", "orders", "narrative", "signatures", "aide_plan", "coordination", "supplies", "incidents")
ENOUGH, SPLIT = 4, 5          # a fact needs this much behind it to be placed, and this much on each side to be cut in two
FIRST = r"^(?:(?:i|we|she|he|they|rn|nurse|patient|therapist|aide|then|and|just|have|has|had|also|today|was|were)[^\w]+){0,3}"
UNITS = r"(?:[a-z%]+[^\w]+){0,2}?"; VALUE = r"(?:\d[\d./,]*\d|\d|left|right|one|two|three|four|five|six|seven|eight|nine|ten)"
TITLE = r"(?:\b(?:dr|mr|mrs|ms|st|vs|approx|jr|sr)|\b[a-z])$"

def cue(words):
    """One row of a list as a pattern both languages read the same way."""
    first = words.startswith("^"); out = ""
    word = lambda w: "(?:" + "|".join(re.sub(r"([.+?()\[\]{}|\\$^])", r"\\\1", x).replace("*", r"\w*").replace("#", r"\d[\d.,/]*") for x in w.split("/")) + ")"
    for w in words.lstrip("^").lower().split(): out += r"(?:(?!no\b|not\b|never\b|until\b)[\w.,'/-]+[^\w]+){0,8}?" if w == "..." else word(w) + r"[^\w]+"
    return (FIRST if first else r"(?<![\w])") + out.removesuffix(r"[^\w]+") + r"(?![\w])"

def read(name):
    with open(os.path.join(HERE, name), encoding="utf-8", newline="") as h: return list(csv.DictReader(h))

@functools.lru_cache(1)
def lists():
    """Everything both languages need, as plain data. The version is a checksum, so a device can tell when its copy is old."""
    phrases = read("adapt-phrases.csv"); of = lambda k: [r["words"] for r in phrases if r["kind"] == k]
    out = dict(sections=list(SECTIONS), first=FIRST, value=VALUE, units=UNITS, title=TITLE, enough=ENOUGH, split=SPLIT,
               words=[[r["section"], cue(r["words"]), int(r["weight"]), r["origin"], r["words"]] for r in read("adapt-words.csv") if int(r["weight"]) > 0],
               **{"not": [[r["section"], cue(r["words"]), int(r["weight"])] for r in read("adapt-words.csv") if int(r["weight"]) < 0]},
               short=[[r"(?<![\w/])" + re.sub(r"([.+?()\[\]{}|\\$^])", r"\\\1", r["short"]) + r"(?![\w/])", r["full"]] for r in sorted(read("adapt-short.csv"), key=lambda r: -len(r["short"]))],
               phrases={k: [cue(w) for w in of(k)] for k in ("stock", "did", "response", "told", "carried", "attach")},
               hesitation=of("hesitation"), join=of("join"), fix=of("fix"), asks=read("adapt-asks.csv"),
               needs=[[r["need"], cue(r["words"]), r["discipline"].split()] for r in read("need-words.csv") if r["look_in"] == "note" and r["means"] == "shows"])
    out["version"] = hashlib.sha256(json.dumps(out, sort_keys=True).encode()).hexdigest()[:12]; return out

@functools.lru_cache(None)
def rx(p, small=True): return re.compile(p, re.A | (re.I if small else 0))

def plain(text):
    """The words as they'd be read aloud, for looking things up. What the clinician sees keeps its own abbreviations."""
    for short, full in lists()["short"]: text = rx(short, False).sub(full, text)
    return text.lower()

def matches(kind, text): return any(rx(p).search(text) for p in lists()["phrases"][kind])

@functools.lru_cache(200_000)
def place(text):
    """Where one fact belongs: (section, how much is behind it, how it's known, the words that decided). Section is None when nothing speaks for one."""
    t = plain(text); best = {}
    for section, p, w, origin, words in lists()["words"]:
        if rx(p).search(t):
            was = best.get(section); best[section] = (w, origin, words, 0) if not was else (max(was[0], w), *((origin, words) if w > was[0] else was[1:3]), min(3, was[3] + 1))
    for section, p, w in lists()["not"]:
        if section in best and rx(p).search(t): best[section] = (best[section][0] + w, *best[section][1:])
    if not best: return None, 0, "unknown", "", False
    s = min(best, key=lambda s: (-(best[s][0] + best[s][3]), SECTIONS.index(s))); w, origin, words, more = best[s]
    return s, w + more, origin, words, words.startswith("^")

def _join(l): return "|".join(sorted((re.sub(" ", r"[\\s,]+", w) for w in l), key=len, reverse=True))

def fixes(text):
    """A number or a side said and then corrected out loud: [(from, to, what was said first, what replaced it)]. The last one counts (HH-645)."""
    l = lists(); p = rx(rf"(?<![\w.]){l['value']}(?:[^\w.]+{l['units']})?[^\w]*(?:{_join(l['fix'])})[^\w]+(?={l['value']}(?![\w]))"); out = []
    for m in p.finditer(text):
        a = rx(l["value"]).match(m[0])[0]; b = rx(l["value"]).match(text[m.end():])[0]
        if bool(re.search(r"\d", a)) == bool(re.search(r"\d", b)): out.append((m.start(), m.end(), a, b))
    return out

def split(text):
    """[(from, to)]: where each single fact starts and ends in the clinician's own words."""
    l = lists(); hes, join = _join(l["hesitation"]), _join(l["join"] + l["hesitation"]); lead = rx(rf"^[\s,;]*(?:(?:{join})(?![\w'])[\s,]*)*"); hard, at = [], 0
    for m in re.finditer(r"[.!?](?=\s|$)|[;\n]", text):
        if m[0] == "." and rx(l["title"]).search(text[at:m.start()]): continue
        hard.append((at, m.start())); at = m.end()
    hard.append((at, len(text))); out = []
    trim = lambda a, b: (a + len(lead.match(text[a:b])[0]), b - len(re.search(r"[\s,;]*$", text[a:b])[0]))
    for a, b in hard:
        a, b = trim(a, b); at = a
        for m in rx(rf"[\s,]+(?:(?:{join})(?![\w'])[\s,]*)+").finditer(text, a, b):
            if m.start() <= at or m.end() >= b: continue
            left, right = text[at:m.start()], text[m.end():b]; x, y = place(clean(left)), place(clean(right.split(m[0].strip() + " ")[0] if m[0].strip() else right))
            only_and = m[0].strip(" ,").lower() == "and"
            alone = len(left.split()) <= 5 and matches("attach", plain(clean(left))) and y[1] >= SPLIT          # "None seen" belongs to the fact before it, so it's cut off here
            if alone or x[1] >= SPLIT and y[1] >= SPLIT and (not only_and or y[4] and y[1] >= 9 and x[0] != y[0]): out.append((at, m.start())); at = m.end()
        out.append((at, b))
    return [(a, b) for a, b in (trim(a, b) for a, b in out) if re.search(r"\w", text[a:b])]

def clean(text):
    """Their words without the hesitations, and without a number they took back."""
    for a, b, *_ in reversed(fixes(text)): text = text[:a] + text[b:]
    return re.sub(r"\s+([,.;:])", r"\1", re.sub(r"\s+", " ", rx(rf"(?<![\w'])(?:{_join(lists()['hesitation'])})(?![\w'])[\s,]*").sub("", text))).strip(" ,;")

def known(section, origin, text):
    """How it's known: seen, measured, done, told by the patient, or carried forward."""
    t = plain(text)
    if matches("told", t) and section not in ("orders", "coordination", "signatures", "interventions"): return "told"
    if matches("carried", t) and section in ("assessment", "skin", "diagnoses", "medicines"): return "carried"
    return "measured" if origin == "seen" and section in ("assessment", "skin") and re.search(r"\d", t) else origin

def sort(entries, visit=None):
    """Every entry's facts in their sections. Nothing is lost: what can't be placed comes back in unsorted, and what was taken back in dropped."""
    visit = visit or {}; lines, unsorted, dropped = [], [], []; listed = {plain(d).strip(" .") for d in visit.get("diagnoses") or ()}
    for e in entries:
        text, last = e["text"], None
        for a, b in split(text):
            raw = text[a:b]; words = clean(raw); dropped += [dict(n=e["n"], said=x, kept=y, words=raw[i:j].strip()) for i, j, x, y in fixes(raw)]
            if not words: continue
            section, score, origin, why, _ = place(words)
            if e.get("section"): section, score, why = e["section"], 99, "entered there"
            elif plain(words).strip(" .") in listed: section, score, origin, why = "diagnoses", 99, "carried", "on the diagnosis list"
            few = len(words.split()) <= 5
            if last and not e.get("section") and (score < ENOUGH or few and matches("attach", plain(words)) and score < 9 or few and score == 4):
                last["text"] += ". " + words[0].upper() + words[1:]; last["to"] = b; last["parts"].append([a, b]); continue
            if score < ENOUGH: unsorted.append(dict(n=e["n"], **{"from": a, "to": b}, text=words)); last = None; continue
            last = dict(section=section, text=words[0].upper() + words[1:], n=[e["n"]], origin=known(section, origin, words), why=why, parts=[[a, b]], **{"from": a, "to": b}); lines.append(last)
            if last["origin"] == "carried": last["first_dated"] = (re.search(r"\d{4}-\d\d-\d\d", words) or [visit.get("listed_on")])[0]
            if last["origin"] == "carried" and not last["first_dated"]: last["origin"] = "unknown"          # a carried line with no date can't stand (HH-629)
    two = twice(lines); held = {id(l) for q in two for l in q["lines"]}
    return dict(lines=[l for l in lines if id(l) not in held], unsorted=unsorted, dropped=dropped, two=[dict(what=q["what"], values=q["values"], lines=[{k: v for k, v in l.items()} for l in q["lines"]]) for q in two])

THINGS = (("blood pressure", r"blood pressure (\d+/\d+)"), ("pulse", r"\bpulse (\d+)"), ("breathing", r"\bbreathing (\d+)"), ("temperature", r"\btemperature ([\d.]+)"), ("oxygen", r"\boxygen (?:level |saturation )?(\d+)%?"),
          ("weight", r"\bweight ([\d.]+)"), ("sugar", r"\bsugar ([\d.]+)"), ("pain", r"\bpain (\d+)"))
WHEN = r"\b(?:sitting|standing|lying|at rest|after \w+|before \w+|during|after|on \w+ liters?|on \d+ liters?|on room air|left arm|right arm|with \w+|this morning|yesterday|last \w+|uneven|apical|again|recheck\w*|repeat\w*)"

def twice(lines):
    """The same thing with two values and nothing to say which one counts. Both are asked about and neither goes in the note (HH-645)."""
    got = {}
    for l in lines:
        t = plain(l["text"])
        for name, p in THINGS:
            for m in rx(p).finditer(t):
                rest = re.split(r"[.;]|, (?=blood|pulse|breathing|temp|oxygen|weight|sugar|pain)", t[m.end():])[0]; when = " ".join(rx(WHEN).findall(t[max(0, m.start() - 12):m.start()] + rest)); got.setdefault((name, when), []).append((m[1], l))
    out = []
    for (name, when), l in got.items():
        values = list(dict.fromkeys(v for v, _ in l))
        if len(values) > 1: out.append(dict(what=name, values=values, lines=list({id(x): x for _, x in l}.values())))
    return out

def needed(visit):
    """The sections this kind of visit has to have. The rule library says which, by the visit's date."""
    return [s for s in SECTIONS if s in (visit.get("sections") or ())]

def _ask(kind, section, visit):
    for r in lists()["asks"]:
        if r["kind"] == kind and (not r["section"] or r["section"] == section) and (r["visits"] == "*" or visit["type"] in r["visits"].split()) and (r["who"] == "*" or visit.get("discipline") in r["who"].split()): return r
    return None

def ask(got, visit):
    """One plain question for each thing that's missing. visit has type, discipline, sections, not_done {section: reason} and rules."""
    lines, no, out = got["lines"], visit.get("not_done") or {}, []; full = {l["section"] for l in lines} | {l["section"] for q in got["two"] for l in q["lines"]}
    if visit["type"] == "AIDE_SUP" and "aide_plan" in full: full.add("narrative")          # watching the aide is what this visit is for
    def add(kind, section, why, row=None, **more):
        r = row or _ask(kind, section, visit)
        if r: out.append(dict(kind=kind, section=section, question=r["question"], why=why, order=int(r["order"]), **more))
    for q in got["two"]: add("two", q["lines"][0]["section"], f"Both {' and '.join(q['values'])} were given for {q['what']}.", values=q["values"], what=q["what"])
    for s in needed(visit):
        if s not in full and s not in no: add("empty", s, "This kind of visit needs it, and nothing was entered.")
    if visit["type"] in SKILLED and "interventions" not in no:
        text = ". ".join(plain(l["text"]) for l in lines if l["section"] not in ("vital_signs", "diagnoses", "signatures"))
        if "interventions" in full and not any(rx(p).search(text) for _, p, who in lists()["needs"] if visit.get("discipline") in who): add("need", "interventions", "Nothing entered so far shows a skilled need.")
        phrase = "A common phrase stands alone here, and it doesn't say what happened."
        for s in needed(visit):          # HH-632: the phrase can stay when the real detail is beside it
            said = [plain(l["text"]) for l in lines if l["section"] == s]; more = [t for t in said if not matches("stock", t)]
            if not said or len(more) == len(said) or s in no or s == "vital_signs": continue
            if s == "interventions":
                missing = next((k for k in ("did", "response") if not any(matches(k, t) for t in more)), None)
                if missing and not any(q["kind"] == "need" for q in out): add("stock", s, phrase, row=_ask("stock", missing, visit))
            elif not more: add("stock", s, phrase, row=_ask("empty", s, visit))
    for r in visit.get("rules") or ():
        if r["section"] not in no and not (r.get("met") and any(rx(r["met"]).search(plain(l["text"])) for l in lines)): add("rule", r["section"], r["why"], row=r, rule=r.get("rule"))
    return sorted(out, key=lambda q: (q["order"], SECTIONS.index(q["section"]) if q["section"] in SECTIONS else 5))

SKILLED = ("SOC", "ROC", "RECERT", "FOLLOWUP", "EVAL", "NURSE", "THERAPY", "ASSIST", "PRN", "REASSESS")
