"""ADAPT's plain-code core. It splits what a clinician tapped, typed or said into single facts, puts each in its section in their own
words, and asks about what's missing (HH-627 to HH-632, HH-639 to HH-641, HH-645). It never writes a word of its own.

static/field/adapt.js does exactly the same on the device, from the same lists, so a visit works with no signal. rules/adapt-*.csv holds
the words, and a nurse can read and correct them. In them a/b is either word, * is any ending, # is any number, ... is up to eight
words that don't say no, and ^ means the fact starts that way. A test runs both over every made-up visit and finds no difference.

    sort(entries, visit)            their facts in sections: lines, unsorted, dropped and two
    ask(sorted, visit)              the questions
    draft(entries, say, visit)      the note as it stands, with what the clinician placed, picked, answered and opened, and what's left before a signature"""
import csv, functools, hashlib, json, os, re, unicodedata
from ..rules.library import HERE

SECTIONS = ("vital_signs", "assessment", "skin", "diagnoses", "medicines", "interventions", "plan_of_care", "orders", "narrative", "signatures", "aide_plan", "coordination", "supplies", "incidents")
SKILLED = ("SOC", "ROC", "RECERT", "FOLLOWUP", "EVAL", "NURSE", "THERAPY", "ASSIST", "PRN", "REASSESS")
SAY, NOT = r"(?:(?:was|is|of|at|reads?|now|today|came back|measured|taken) ){0,2}", r"(?![\d.]*\d)(?! ?(?:liters?|days?|weeks?|months?|hours?|minutes?|times|visits?)\b)"          # "pulse was 88" is a pulse. "oxygen at 2 liters" isn't a reading
THINGS = tuple((name, rf"{p}{SAY}({n}){NOT}") for name, p, n in (("blood pressure", r"\bblood pressure ", r"\d+/\d+"), ("pulse", r"\bpulse ", r"\d+"), ("breathing", r"\bbreathing ", r"\d+"), ("temperature", r"\btemperature ", r"\d[\d.]*"), ("oxygen", r"\boxygen (?:level |saturation )?", r"\d+"),
          ("weight", r"\bweight ", r"\d[\d.]*"), ("sugar", r"\bsugar ", r"\d[\d.]*"), ("pain", r"\bpain (?:level |score )?", r"\d+")))
WHEN = r"\b(?:sitting|standing|lying|at rest|after \w+|before \w+|during|after|on \w+ liters?|on \d+ liters?|on room air|left arm|right arm|with \w+|this morning|yesterday|last \w+|uneven|apical|again|recheck\w*|repeat\w*)"
NEXT = r"[.;]|, (?=blood|pulse|breathing|temp|oxygen|weight|sugar|pain)"
CLOSE = 2          # another section within this much is offered as one tap
SURE, LONG = 9, 16          # with less behind it than this, or more words, ADAPT says it isn't sure where the line goes. Chosen on speech set 3, where it marks 76 of 104 wrong lines and 73 of 186 right ones, so expect a little worse on speech it hasn't met
ENOUGH, SPLIT = 4, 5          # a fact needs this much behind it to be placed, and a cut has to add more than this
FIRST = r"^(?:(?:i|we|she|he|they|rn|nurse|patient|therapist|aide|then|and|but|so|just|have|has|had|also|today|was|were|again)[^\w]+){0,3}"
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(); TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
NUM = "(?:" + "|".join(sorted(ONES + TENS + ["hundred", "thousand", "point", "oh"], key=len, reverse=True)) + ")"; RUN = rf"(?:{'|'.join(sorted(ONES + TENS, key=len, reverse=True))})(?:[\s-]+(?:and[\s]+)?{NUM}(?![\w'])(?![\s]+times\b))*"
DAYS = "monday|tuesday|wednesday|thursday|friday|saturday|sunday"; NTH = "first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|thirteenth|fourteenth|fifteenth|sixteenth|seventeenth|eighteenth|nineteenth|twentieth|thirtieth"
UNITS = r"(?:[a-z%]+[^\w]+){0,2}?"; VALUE = rf"(?:\d[\d./,]*\d|\d|left|right|{RUN}|{DAYS}|{NTH})(?:[\s]+over[\s]+(?:{RUN}|\d+))?"
TITLE = r"(?:\b(?:dr|mr|mrs|ms|st|vs|approx|jr|sr)|\b[a-z])$"

ANY = r"(?:\d[\d.,/]*|" + "|".join(sorted(ONES + TENS, key=len, reverse=True)) + ")"

def cue(words):
    """One row of a list as a pattern both languages read the same way."""
    first = words.startswith("^"); out = ""
    word = lambda w: "(?:" + "|".join(re.sub(r"([.+?()\[\]{}|\\$^])", r"\\\1", x).replace("*", r"\w*").replace("#", ANY).replace("&", r"\d+/\d+") for x in w.split("/")) + ")"
    for w in words.lstrip("^").lower().split(): out += r"(?:(?!no\b|not\b|never\b|until\b)[\w.,'/-]+[^\w]+){0,8}?" if w == "..." else word(w) + r"[^\w]+"
    return (FIRST if first else r"(?<![\w])") + out.removesuffix(r"[^\w]+") + r"(?![\w])"

def read(name):
    with open(os.path.join(HERE, name), encoding="utf-8", newline="") as h: return list(csv.DictReader(h))

def patterns(join, hes, fix, hold, end, kin):
    """The longer patterns, put together once here so the device never has to build its own."""
    any_of = lambda l: "|".join(sorted((w.replace(" ", r"[\s,]+") for w in l), key=len, reverse=True)); j, h, f = any_of(join + hes), any_of(hes), any_of(fix); small = r"(?:the|a|an|it's|its|like|about)?[\s]*"
    return dict(gap=rf"(?:[\s]*,[\s]*|[\s]+)(?:(?:{j})(?![\w'])[\s,]*)*", lead=rf"^[\s,;]*(?:(?:{j})(?![\w'])[\s,]*)*", um=rf"(?<![\w'])(?:{h})(?![\w'])[\s,]*", only_um=rf"^(?:(?:{h}) ?)+$",
                holds=rf"(?:(?<![\w'])(?:{'|'.join(hold)})|^\s*(?:his|her|the|their|my) (?:{'|'.join(kin)}))$", ends=rf"(?<![\w'])(?:{'|'.join(end)})$", spoken=rf"(?<![\w']){RUN}(?![\w'])", fixed=rf"(?<!\w)(?:no|{f})(?!\w)", value=rf"{VALUE}(?![\w])", day=rf"^(?:{DAYS})$", nth=rf"^(?:{NTH})$", mine=r"(?:i|we|i'm|we're|i've|we've|i'll|we'll|i'd|we'd)(?![\w'])",
                fix=rf"(?<![\w.]){VALUE}(?![\w])(?:(?:[^\w.]+{UNITS})?[^\w]*(?:{h}|[^\w])*(?:{f})[^\w]+|[^\w.]+(?:(?:{h})[^\w]+)*no[^\w]+){small}(?={VALUE}(?![\w]))")

@functools.lru_cache(1)
def lists():
    """Everything both languages need, as plain data. The version is a checksum, so a device can tell when its copy is old."""
    phrases = read("adapt-phrases.csv"); of = lambda k: [r["words"] for r in phrases if r["kind"] == k]
    out = dict(sections=list(SECTIONS), title=TITLE, enough=ENOUGH, split=SPLIT, close=CLOSE, sure=SURE, long=LONG,
               words=[[r["section"], cue(r["words"]), int(r["weight"]), r["origin"], r["words"]] for r in read("adapt-words.csv") if int(r["weight"]) > 0],
               **{"not": [[r["section"], cue(r["words"]), int(r["weight"])] for r in read("adapt-words.csv") if int(r["weight"]) < 0]},
               short={r["short"]: r["full"] for r in read("adapt-short.csv")},
               shorts=r"(?<![\w/])(?:" + "|".join(re.sub(r"([.+?()\[\]{}|\\$^&])", r"\\\1", r["short"]).replace(" ", r"\s+") for r in sorted(read("adapt-short.csv"), key=lambda r: (-len(r["short"]), r["short"]))) + r")(?![\w/])",
               phrases={k: [cue(w) for w in of(k)] for k in ("stock", "did", "response", "told", "carried", "attach", "homebound")},
               opens="(?:" + "|".join(cue(w) for w in of("open")) + ")[^\\w]+[\\w]", asks=read("adapt-asks.csv"), things=THINGS, when=WHEN, next=NEXT, ones=ONES, tens=TENS, skilled=SKILLED,
               **patterns(of("join"), of("hesitation"), of("fix"), *(sorted({x for w in of(k) for x in w.split("/")}, key=lambda x: (-len(x), x)) for k in ("hold", "end", "who"))),
               needs=[[r["need"], cue(r["words"]), r["discipline"].split()] for r in read("need-words.csv") if r["look_in"] == "note" and r["means"] == "shows"])
    out["version"] = hashlib.sha256(json.dumps(out, sort_keys=True).encode()).hexdigest()[:12]; return out

@functools.lru_cache(None)
def rx(p, small=True): return re.compile(p, re.A | (re.I if small else 0))

def number(words):
    """Numbers said aloud, as digits: "one thirty eight" is 138, "one oh four" is 104, "ninety eight six" is 98.6. A small one alone stays a word."""
    w = [x for x in re.split(r"[\s-]+", words.lower()) if x != "and"]; got, i = [], 0
    if len(w) == 1 and w[0] in ONES[:13]: return words
    while i < len(w):
        x = w[i]; i += 1
        if x in TENS:
            n = 10 * (TENS.index(x) + 2)
            if i < len(w) and w[i] in ONES[1:10]: n += ONES.index(w[i]); i += 1
            got.append(["n", n])
        elif x in ONES: got.append(["n", ONES.index(x)])
        else: got.append([x, 0])
    out = []; k = 0
    while k < len(got):
        kind, n = got[k]; k += 1
        if kind in ("hundred", "thousand"):
            size = 100 if kind == "hundred" else 1000; n = (float(out.pop()) if out else 1) * size
            if k < len(got) and got[k][0] == "n" and got[k][1] < size: n += got[k][1]; k += 1
            out.append(f"{n:g}" if n < 100000 else str(int(n)))
        elif kind == "point":
            tail = ""
            while k < len(got) and got[k][0] == "n" and got[k][1] < 10: tail += str(got[k][1]); k += 1
            if tail: out.append((out.pop() if out and "." not in out[-1] else "0") + "." + tail)
        elif kind == "oh":
            if out and k < len(got) and got[k][0] == "n" and got[k][1] < 10 and len(out[-1]) == 1: out[-1] += "0" + str(got[k][1]); k += 1
        elif out and len(out[-1]) == 1 and out[-1] != "0" and 10 <= n < 100 and got[k - 2][0] == "n": out[-1] += str(n)
        elif out and out[-1].isdigit() and 90 <= int(out[-1]) < 110 and n < 10 and got[k - 2][0] == "n": out[-1] += "." + str(n)
        else: out.append(str(n))
    return " ".join(out)

@functools.lru_cache(200_000)
def fold(t):
    """The same letters without their accents, so a name like Ra\u00fal is one word and not two. Only for finding things. What was written stays the way it was written."""
    return t if t.isascii() else re.sub("[\u2080-\u2089]", lambda m: str(ord(m[0]) - 0x2080), re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFD", t)))

def upper(t):
    """A line starts with a capital, unless it starts with a unit. A capital \u00b5 looks just like an M, and \u00b5g must never read as Mg. Only letters that every phone makes a capital of the same way."""
    return t[0].upper() + t[1:] if re.match("(?!\u03bc|[a-z][A-Z]|mg\\b)[a-z\u00e0-\u00f6\u00f8-\u00fe\u0100-\u017f\u03b1-\u03c9\u0430-\u045f]", t, re.A) else t

def plain(text):
    """The words as they'd be read aloud, for looking things up. What the clinician sees keeps its own abbreviations."""
    l = lists(); text = rx(l["shorts"], False).sub(lambda m: l["short"][re.sub(r"\s+", " ", m[0])], fold(text))
    text = rx(l["spoken"]).sub(lambda m: number(m[0]), text.replace("\u2019", "'").lower())
    return re.sub(r"(\d) over (\d)", r"\1/\2", text, flags=re.A)

def matches(kind, text): return any(rx(p).search(text) for p in lists()["phrases"][kind])

def starts(words):
    """The first three letters each choice for the first word can have, so only the cues that could match are tried. Empty means always try it."""
    out = []
    for w in words.lstrip("^").lower().split()[0].split("/"):
        m = re.match(r"\w{1,3}", w)
        if "#" in w or "&" in w or not m or len(m[0]) < 3 and w[len(m[0]):len(m[0]) + 1] == "*": return []
        out.append(m[0])
    return sorted(set(out))

@functools.lru_cache(1)
def index():
    by, always = {}, []
    for i, (*_, words) in enumerate(lists()["words"]):
        keys = starts(words)
        if not keys: always.append(i)
        for k in keys: by.setdefault(k, []).append(i)
    return by, always

@functools.lru_cache(200_000)
def place(text):
    """Where one fact belongs: (section, how much is behind it, how it's known, the words that decided, another place it could go). Section is None when nothing speaks for one."""
    t = plain(text); best = {}
    by, always = index(); rows = lists()["words"]
    for i in sorted(set(always).union(*(by.get(k, ()) for k in re.findall(r"(?<!\w)\w{1,3}", t, re.A)))):
        section, p, w, origin, words = rows[i]
        if rx(p).search(t):
            was = best.get(section); best[section] = (w, origin, words, 0) if not was else (max(was[0], w), *((origin, words) if w > was[0] else was[1:3]), min(3, was[3] + 1))
    for section, p, w in lists()["not"]:
        if section in best and rx(p).search(t): best[section] = (best[section][0] + w, *best[section][1:])
    if not best: return None, 0, "unknown", "", None
    s = min(best, key=lambda s: (-(best[s][0] + best[s][3]), SECTIONS.index(s))); w, origin, words, more = best[s]
    rest = sorted((-(b[0] + b[3]), SECTIONS.index(x)) for x, b in best.items() if x != s)
    return s, w + more, origin, words, SECTIONS[rest[0][1]] if rest and w + more + rest[0][0] <= CLOSE else None

def fixes(text):
    """A number, a side or a day said and then corrected out loud: [(from, to, what was said first, what replaced it)]. The last one counts (HH-645)."""
    l = lists(); out = []; at = 0
    if not rx(l["fixed"]).search(text): return out
    p = rx(l["fix"]); kind = lambda x: "side" if x.lower() in ("left", "right") else "day" if rx(l["day"]).search(x) else "nth" if rx(l["nth"]).search(x) else "number"
    while True:
        m = p.search(text, at)
        if not m: return out
        a, b = (rx(l["value"]).match(x)[0] for x in (m[0], text[m.end():]))
        if kind(a) == kind(b) and a.lower() != b.lower(): out.append((m.start(), m.end(), a, b)); at = m.end()
        else: at = m.start() + len(a)

def gap_at(text):
    """Where the first comma or colon is, so a list can be told from separate facts."""
    i = min((x for x in (text.find(","), text.find(":")) if x > 0), default=len(text)); return i

def quoted(text):
    """Where someone's own words are quoted. A quote stays whole, so half of what a patient said never lands somewhere else."""
    return [m.span() for m in re.finditer(r'(?<![^\s(])["\u201c](?=\w)[^"\u201d\n]*["\u201d]', text)]

def pieces(text, stops=False):
    """Speech has no full stops. Each place a new fact could start is tried, and it's cut where the two sides speak for different sections."""
    l = lists(); at, extra, joins = [(0, 0)], [0], [False]
    taken = [(a, b) for a, b, *_ in fixes(text)] + quoted(text); listing = place(clean(text[:gap_at(text)]))[1] >= 10
    for m in rx(l["gap"]).finditer(text):
        if m.end() >= len(text) or m.start() <= at[-1][1] or any(a < m.end() <= b for a, b in taken): continue
        said = re.sub(r"[\s,]+", " ", m[0]).strip().lower(); joined, opens = bool(said) and said not in ("and", "so"), bool(rx(l["opens"]).match(text, m.end()))
        before = text[at[-1][1]:m.start()]
        if not (joined or "," in m[0] or opens) or rx(l["holds"]).search(before) and not (joined and rx(l["ends"]).search(before)): continue
        strong = joined and not rx(l["only_um"]).search(said); at.append((m.start(), m.end())); joins.append(joined)
        extra.append(-3 if strong else -3 if opens and rx(l["mine"]).match(text, m.end()) else 0 if joined else 6 if opens and listing and ":" in text else 3 if opens and stops else 0 if opens else 6 if listing else 3)          # a comma alone is often a list, "and then" is nearly always a new fact, and so is "I" or "we" with a verb
    if len(at) == 1: return [(0, len(text))]
    at = at[:40]; cost = SPLIT if len(text.split()) > 12 else 8; best = [(0, None, None)] + [None] * len(at); ends = [a for a, _ in at[1:]] + [len(text)]
    for j in range(1, len(at) + 1):
        for i in range(max(0, j - 12), j):
            if best[i] is None: continue
            here = clean(text[at[i][1]:ends[j - 1]]); s, w, *_ = place(here); s = s if w >= ENOUGH else None
            if not i and j < len(at) and joins[j] and len(here.split()) <= 5 and matches("attach", plain(here)): s, w = "attach", 9          # "None seen" belongs to the fact before it
            v = best[i][0] + (0 if s is None else min(w, 12) if s != best[i][2] else 3) - (cost + extra[i] if i else 0)
            if best[j] is None or v > best[j][0]: best[j] = (v, i, s)
    out, j = [], len(at)
    while j: i = best[j][1]; out.append((at[i][1], ends[j - 1])); j = i
    return out[::-1]

def split(text):
    """[(from, to)]: where each single fact starts and ends in the clinician's own words."""
    l = lists(); lead = rx(l["lead"]); hard, at, said = [], 0, quoted(text)
    for m in re.finditer(r'[.!?](?=\s|$)|[;\n]|(?<=[.!?])["\u201d](?=\s|$)', text):
        if any(a < m.start() < b - 1 for a, b in said) or m[0] == "." and rx(l["title"]).search(text[at:m.start()]): continue
        hard.append((at, m.end() if m[0] in '"\u201d' else m.start())); at = m.end()
    hard.append((at, len(text)))
    trim = lambda a, b: (a + len(lead.match(text[a:b])[0]), b - len(re.search(r"[\s,;]*$", text[a:b])[0]))
    out = [trim(a + i, a + j) for a, b in (trim(a, b) for a, b in hard) if a < b for i, j in pieces(text[a:b], len(hard) > 2)]
    return [(a, b) for a, b in out if a < b and re.search(r"[^\W_]", text[a:b])]          # a letter in any alphabet

@functools.lru_cache(200_000)
def clean(text):
    """Their words without the hesitations, and without a number they took back."""
    for a, b, *_ in reversed(fixes(text)): text = text[:a] + text[b:]
    return re.sub(r"\s+([,.;:])", r"\1", re.sub(r"\s+", " ", rx(lists()["um"]).sub("", text))).strip(" ,;")

def known(section, origin, text):
    """How it's known: seen, measured, done, told by the patient, or carried forward."""
    t = plain(text)
    if matches("told", t) and section not in ("orders", "coordination", "signatures", "interventions"): return "told"
    if matches("carried", t) and section in ("assessment", "skin", "diagnoses", "medicines"): return "carried"
    return "measured" if origin == "seen" and section in ("assessment", "skin") and re.search(r"\d", t, re.A) else origin

def sort(entries, visit=None):
    """Every entry's facts in their sections. Nothing is lost: what can't be placed comes back in unsorted, and what was taken back in dropped."""
    visit = visit or {}; entries = [dict(e, text=re.sub("[\u00a0\u2000-\u200a\u202f\u3000]", " ", e["text"])) for e in entries]; lines, unsorted, dropped = [], [], []; listed = {plain(d).strip(" .") for d in visit.get("diagnoses") or ()}
    for e in entries:
        text, last = e["text"], None
        for a, b in split(text):
            raw = text[a:b]; words = clean(raw); dropped += [dict(n=e["n"], said=x, kept=y, words=raw[i:j].strip()) for i, j, x, y in fixes(raw)]
            if not words: continue
            section, score, origin, why, maybe = place(words)
            if e.get("section"): section, score, why, maybe = e["section"], 99, "entered there", None
            elif plain(words).strip(" .") in listed: section, score, origin, why, maybe = "diagnoses", 99, "carried", "on the diagnosis list", None
            few = len(words.split()) <= 5
            if last and not e.get("section") and (score < ENOUGH or few and matches("attach", plain(words)) and score < 9 or few and score == 4):
                last["text"] += ". " + upper(words); last["to"] = b; last["parts"].append([a, b]); continue
            if score < ENOUGH: unsorted.append(dict(n=e["n"], **{"from": a, "to": b}, text=words)); last = None; continue
            last = dict(section=section, text=upper(words), n=[e["n"]], origin=known(section, origin, words), why=why, maybe=maybe, sure=score >= SURE and not maybe and len(words.split()) <= LONG, parts=[[a, b]], **{"from": a, "to": b}); lines.append(last)
            if last["origin"] == "carried": last["first_dated"] = (re.search(r"\d{4}-\d\d-\d\d", words, re.A) or [visit.get("listed_on")])[0]
            if last["origin"] == "carried" and not last["first_dated"]: last["origin"] = "unknown"          # a carried line with no date can't stand (HH-629)
    two = twice(lines); held = {id(l) for q in two for l in q["lines"]}
    return dict(lines=[l for l in lines if id(l) not in held], unsorted=unsorted, dropped=dropped, two=[dict(q, lines=[dict(l) for l in q["lines"]]) for q in two])

def readings(text):
    """Every number in it that has a name: what it is, when it was taken (sitting, after walking), and the number."""
    t, out = plain(text), []
    for name, p in THINGS:
        M, cut, lead = list(rx(p).finditer(t)), 0, ""
        for m, z in zip(M, [*(y.start() for y in M[1:]), None]):          # "142/80 sitting and 120/70 standing" is one of each, so a word goes with the number it's beside
            before = lead or t[max(cut, m.start() - 12):m.start()]; rest = re.split(NEXT, t[m.end():])[0][:None if z is None else z - m.end()]; k = z and m.end() + len(rest) == z and rx(rf"(?:,|\b(?:and|then|but)\b)\s*((?:{WHEN}\s*)+)$").search(rest); lead = k[1] if k else ""
            rest = rest[:len(rest) - len(lead)]; cut = m.end() + len(rest); out.append((name, " ".join(rx(WHEN).findall(before + rest)), m[1]))
    return out

def twice(lines):
    """The same thing with two values and nothing to say which one counts. Both are asked about and neither goes in the note (HH-645)."""
    got = {}
    for l in lines:
        for name, when, v in readings(l["text"]): got.setdefault((name, when), []).append((v, l))
    out = []
    for (name, when), l in got.items():
        values = list(dict.fromkeys(v for v, _ in l))
        if len(values) > 1: out.append(dict(what=name, when=when, key=f"{name}|{when}", values=values, lines=list({id(x): x for _, x in l}.values()), about=sorted({x["n"][0] for _, x in l})))
    return out

def needed(visit):
    """The sections this kind of visit has to have. The rule library says which, by the visit's date."""
    return [s for s in SECTIONS if s in (visit.get("sections") or ())]

def _ask(kind, section, visit):
    for r in lists()["asks"]:
        if r["kind"] == kind and (not r["section"] or r["section"] == section) and (r["visits"] == "*" or visit["type"] in r["visits"].split()) and (r["who"] == "*" or visit.get("discipline") in r["who"].split()): return r
    return None

def ask(got, visit):
    """One plain question for each thing that's missing. visit has type, discipline, sections, not_done {section: reason} and rules.
    A reason under "need" says what was done took nobody skilled. That isn't the same as nothing being done."""
    lines, no, out = got["lines"], visit.get("not_done") or {}, []; every = lines + [l for q in got["two"] for l in q["lines"]]; full = {l["section"] for l in every}
    thinly = {"assessment": (lambda l: matches("homebound", plain(l["text"])), "Only how hard it is to leave home is here, and nothing about what was found."), "interventions": (lambda l: any(rx(p).search(plain(l["text"])) for _, p in THINGS), "Only a reading is here, and nothing about what was done.")}
    bare = {s: why for s, (f, why) in thinly.items() if s in full and all(f(l) for l in every if l["section"] == s)}; full -= set(bare)          # something's there, and it doesn't answer what the section asks
    if visit["type"] == "AIDE_SUP" and "aide_plan" in full: full.add("narrative")          # watching the aide is what this visit is for
    def add(kind, section, why, row=None, **more):
        r = row or _ask(kind, section, visit)
        if r: out.append(dict(kind=kind, section=section, question=r["question"], why=why, order=int(r["order"]), **more))
    for q in got["two"]: *V, z = q["values"]; add("two", q["lines"][0]["section"], f"{'Both ' if len(V) < 2 else ''}{', '.join(V)} and {z} were {'all ' if len(V) > 1 else ''}given for {q['what']}{', ' + q['when'] if q['when'] else ''}.", values=q["values"], what=q["what"], when=q["when"], key=q["key"], about=q["about"])
    signs = " ".join(plain(l["text"]) for l in lines if l["section"] == "vital_signs"); thin = "vital_signs" in full and not got["two"] and not re.search(r"\d/\d", signs, re.A) and len(re.findall(r"\d+(?:\.\d+)?", signs, re.A)) < 3
    if thin and "vital_signs" in needed(visit) and "vital_signs" not in no: add("empty", "vital_signs", "Only part of the vital signs was entered.")
    for s in needed(visit):
        if s not in full and s not in no: add("empty", s, bare.get(s) or "This kind of visit needs it, and nothing was entered.")
    if visit["type"] in SKILLED and not {"interventions", "need"} & set(no):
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

MUST = ("two", "empty", "need")          # these need an answer before a signature. The other questions can stand, and the section shows as thin

def counted(text, n):
    """Where the browser's n lands here. It counts a picture character as two, and Python counts it as one."""
    return n if text.isascii() else len(text.encode("utf-16-le", "surrogatepass")[:2 * n].decode("utf-16-le", "ignore"))

def beside(text, off):
    """What a line says beside the number that was the wrong one, and the words that number was in, a run at a time. off is [(the thing, when it was taken, its wrong values)]. Nothing back when the two can't be told apart."""
    fine = {r for r in readings(text) if not any(r[:2] == (what, when) and r[2] in v for what, when, v in off)}; said = lambda s: any(r[0] == what and r[2] in v and r not in fine for r in readings(s) for what, _, v in off)          # one number can be wrong sitting and right standing
    bits = re.split(r"([,;.] | and )", text, flags=re.I); keep = [i for i in range(0, len(bits), 2) if not said(bits[i])]; left = "".join((bits[i - 1] if n else "") + bits[i] for n, i in enumerate(keep))
    if len(keep) * 2 > len(bits) or said(left) or not {(a, v) for a, _, v in fine} <= {(a, v) for a, _, v in readings(left)}: return None
    if not left or re.fullmatch(r"taken at \d+:\d\d [AP]M", left, re.A): return "", [text]
    gone = []
    for i in range(0, len(bits), 2):
        if i in keep: continue
        if gone and i - 2 not in keep: gone[-1] += bits[i - 1] + bits[i]
        else: gone.append(bits[i])
    return left, gone

def draft(entries, say=None, visit=None):
    """The note as it stands. say is what the clinician did with it, and nothing in it is a word for the note:
    placed {"3:0": a section, or "out"} by entry number and where the fact starts, picked {"pulse|sitting": the value, or a list when more than one is right} with {"pulse|sitting as of": the entries the question was about}, not_done {section: reason}, opened {section: time}, struck [entry numbers]."""
    say, visit = say or {}, dict(visit or {}, not_done=(say or {}).get("not_done") or {}); placed, picked, opened, struck = (say.get(k) or {} for k in ("placed", "picked", "opened", "struck"))
    text = {str(e["n"]): e["text"] for e in entries}; placed = {f"{n}:{counted(text[n], int(at))}" if n in text and at.isdigit() else k: v for k, v in placed.items() for n, _, at in [k.partition(":")]}
    kept = [e for e in entries if e["n"] not in struck]; got = sort(kept, visit); lines, dropped, two, rest = [], got["dropped"], [], got["unsorted"]; when = {e["n"]: e.get("at") or "" for e in kept}
    num = lambda l: l["n"][0] if isinstance(l["n"], list) else l["n"]; every = {(num(l), l["from"]): l for q in got["two"] for l in q["lines"]}; is_ = {k: {} for k in every}          # is_: what each question makes of a line. in, off, both, loose, or still asked
    said = lambda l, what, when: {v for a, b, v in readings(l["text"]) if (a, b) == (what, when)}; was = lambda at, l: (n := picked.get(at + " as of")) is None or (num(l) in n if isinstance(n, list) else num(l) <= n)          # was: whether this line was on the page when they answered
    def right(at, L, has):
        """The numbers they said are right, and the lines they weren't asked about."""
        new = [l for l in L if not was(at, l)]; return {v for l in L if l not in new for v in has(l)} if picked[at] == "both" else {picked[at]} if isinstance(picked[at], str) else set(picked[at]), new
    def alone(at, L, has):
        """The number they picked is gone, and only one they said was wrong is left. It doesn't slip back in. They say where it goes."""
        yes, new = right(at, L, has); return isinstance(picked.get(at + " as of"), list) and not new and not any(has(l) & yes for l in L)
    for q in got["two"]:
        has = lambda l: said(l, q["what"], q["when"]); vals = lambda L: [v for v in q["values"] if any(v in has(l) for l in L)]
        def say_(L, what, **more):
            for l in L: is_[num(l), l["from"]][what] = more or True
        L = [l for l in q["lines"] if placed.get(f"{num(l)}:{l['from']}") != "out"]; about = sorted({num(l) for l in L})          # one they left out isn't one of the two any more
        at = next((k for k in (q["key"], q["what"]) if k in picked and (k == q["key"] or picked[k] == "both" or picked[k] in q["values"])), None)          # an answer from before step 12 didn't say when, so it counts where that number was asked about
        if at is None:
            if len(vals(L)) > 1: two.append(dict(q, values=vals(L), lines=L, about=about)); say_(L, "asked")
            continue
        yes, new = right(at, L, has); fresh = [l for l in new if has(l) - yes]; keep = [l for l in L if has(l) <= yes]          # an answer is about what was on the page when it was given. A reading that wasn't there is asked about again
        if len(vals(L)) < 2:
            if alone(at, L, has): say_(L, "loose")
            continue
        if fresh and len(vals(keep + fresh)) > 1: again = [l for l in L if l in fresh or l in keep]; two.append(dict(q, values=vals(again), lines=again, about=about)); say_(again, "asked")
        for l in L:
            if l in fresh or l in keep: say_([l], "in")
            elif has(l) & yes: say_([l], "both")
            else: is_[num(l), l["from"]].setdefault("off", []).append((q["what"], q["when"], sorted(has(l)), " and ".join([v for v in q["values"] if v in yes] or vals(keep + fresh) or sorted(yes))))
    for at in [k for k in picked if "|" in k and k + " as of" in picked and not any(q["key"] == k for q in got["two"])]:
        has = lambda l: said(l, *at.split("|", 1)); L = [l for l in got["lines"] if has(l)]
        if alone(at, L, has): rest += [dict(n=num(l), **{"from": l["from"], "to": l["to"]}, text=l["text"]) for l in L]; got["lines"] = [l for l in got["lines"] if l not in L]
    for k, l in every.items():
        a = is_[k]
        if "asked" in a: continue
        at = {"from": l["from"], "to": l["to"]}; two_ = None if "both" in a or "loose" in a else beside(l["text"], [o[:3] for o in a["off"]]) if "off" in a else ("", [])
        if two_ is None or "in" in a and "off" in a and not two_[0]: rest.append(dict(n=k[0], **at, text=l["text"])); continue          # a number they picked and one they didn't, in one breath. They say it again, or place it
        left, gone = two_; dropped += [dict(n=k[0], said=", ".join(v), kept=want, words=", ".join(gone), cut=gone) for *_, v, want in a.get("off", ())]
        if "off" not in a: got["lines"].append(l)
        elif any(rx(p).search(plain(left)) for _, p in THINGS): got["lines"].append(dict(l, text=upper(left)))          # the other readings in that line still stand
        elif left: rest.append(dict(n=k[0], **at, text=left))          # words that may have been about the wrong number. They say where those go
    for l in got["lines"] + rest:
        to = placed.get(f"{l['n'][0] if isinstance(l['n'], list) else l['n']}:{l['from']}")
        if to == "out": dropped.append(dict(n=l["n"][0] if isinstance(l["n"], list) else l["n"], said=l["text"], kept="", words=l["text"]))
        elif to in SECTIONS and "section" not in l: lines.append(dict(section=to, text=upper(l["text"]), n=[l["n"]], origin="unknown", why="placed by the clinician", maybe=None, sure=True, parts=[[l["from"], l["to"]]], **{"from": l["from"], "to": l["to"]}, moved=True))
        elif to in SECTIONS: lines.append(dict(l, section=to, why="placed by the clinician", maybe=None, sure=True, moved=True))
        elif "section" in l: lines.append(l)
    rest = [u for u in rest if f"{u['n']}:{u['from']}" not in placed]
    lines.sort(key=lambda l: (SECTIONS.index(l["section"]), l["n"][0], l["from"])); note = dict(lines=lines, unsorted=rest, dropped=dropped, two=two); note["questions"] = ask(note, visit)
    show = [s for s in SECTIONS if s in needed(visit) or any(l["section"] == s for l in lines) or any(l["section"] == s for q in two for l in q["lines"])]
    seen = lambda s: bool(opened.get(s)) and all(opened[s] >= when[l["n"][0]] for l in lines if l["section"] == s)          # a line added after they looked has to be looked at too
    many = {s: sum(l["section"] == s for l in lines) for s in show}; need = {s: s == "interventions" and many[s] > 0 and visit["not_done"].get("need") or "" for s in show}
    note["sections"] = [dict(section=s, n=many[s], opened=seen(s), answer=need[s] or visit["not_done"].get(s) or "", no_need=bool(need[s]), asks=sum(q["section"] == s for q in note["questions"])) for s in show]
    note["left"] = ([dict(kind="unsorted", section="", n=len(rest))] if rest else []) + [dict(kind=q["kind"], section=q["section"], n=1) for q in note["questions"] if q["kind"] in MUST] + [dict(kind="open", section=s["section"], n=1) for s in note["sections"] if not s["opened"]]
    return note
