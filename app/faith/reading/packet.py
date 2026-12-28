"""Turns one document's text into facts, each with the exact words behind it. Plain code and no AI.

    read(text)            a document from a packet. FAITH works out what kind it is
    read(text, kind)      the same, when the kind is already known
    said(text, "leaving") only one or two kinds of fact, for our own visit notes

The words it looks for are in rules/packet-words.csv, condition-words.csv and medicine-words.csv, so a nurse can read and correct
them. In packet-words.csv a/b is either word, * is any ending, # is any number, ... is up to eight words that don't say no, words in
capitals only count in capitals, and = in front means the whole line. means says what was found.

Words are copied as they're written, with runs of spaces and line ends made one space. holds(text, words) finds them again.
When a page doesn't say something the answer is None or an empty list. Nothing is guessed."""
import csv, functools, os, re
from collections import defaultdict, namedtuple
from datetime import date
from ..rules.library import HERE

OFFICE = "Visit note from the ordering office"
BLANK, OTHER = "Page FAITH couldn't read", "Page FAITH can't name"
S = namedtuple("S", "section text")          # one sentence, line or item, and what it's listed under
NEG = r"(?:\b(?:no|not|never|denies|denied|denying|declined|declines|without|unable|cannot|nor|neither|nobody|no one|free of|negative for|absence of)\b|n't\b)"
MORE = r"(?:(?!but\b|and\b|however\b|only\b|except\b)[\w'/-]+"          # one more word the no still covers
ANY_NO = re.compile(NEG, re.I); NO_WORDS = {*re.findall(r"[a-z]{2,}", NEG), "t"}          # doesn't is two words here
NO = re.compile(NEG + r"[^\w.,;!?]+(?:(?:(?:evidence|signs?|need|complaints?|mention)\s+(?:of|for)|any|longer|further)\s+){0,3}" + MORE + r"[^\w.,;!?]+){0,2}(?:any\s+)?$", re.I)
OR = re.compile(NEG + r"[^\w.;!?]+" + MORE + r"[^\w.;!?]+){1,10}(?:(?<=\bor\s)|(?<=\bnor\s))(?:[\w'-]+\s+)?$", re.I)
LIST = re.compile(NEG + r"([^\w.;!?]+" + MORE + r"[^\w.;!?]+){1,10})$", re.I)
GOES_ON = re.compile(r"\W*$|\s*(?:,|or\b|nor\b)", re.I); DOING = re.compile(r"\b(?:is|was|are|were|has|have|lives?|living|uses|needs?|open|infected|drain(?:ing|s|ed)|oozing|weeping|seeping|chang\w+)\b", re.I)
TWICE = re.compile(r"(?:\b(?:not|never|unable|cannot|nor)\b|n't\b)[^.;!?]*\bwithout\b[^.;!?]*$", re.I)          # can't walk without a cane: there's a cane
def denied(s, a, b):
    """Whether the sentence says no to these words: "no drainage" or "no redness, swelling or drainage", and not "no fever, incision draining"."""
    if NO_WORDS.isdisjoint(tokens(s)): return False
    before = s[:a]
    if not ANY_NO.search(before) or TWICE.search(before): return False
    if NO.search(before) or OR.search(before): return True
    return before.rstrip().endswith(",") and bool(GOES_ON.match(s[b:])) and not DOING.search(s[a:b]) and bool(m := LIST.search(before)) and all(len(x.split()) <= 3 for x in m[1].split(","))

# ---- The words

def flat(t): return " ".join((t or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').split())
def holds(text, words): return flat(words) in flat(text)
def pattern(words):
    whole = words.startswith("="); out = ""
    def word(w):
        one = lambda x: re.escape(x).replace(r"\*", r"[\w'-]*").replace(r"\#", r"\d[\d.,/-]*")
        return "(?:" + "|".join(f"(?-i:{one(x)})" if re.search("[A-Z]", x) else one(x) for x in w.split("/")) + ")"
    for w in words.lstrip("=").split(): out += r"(?:(?!no\b|not\b|never\b|without\b|until\b|denies\b|stopped\b|negative\b|free\b|neither\b|nor\b)[\w.,'/%&()-]+\W+){0,8}?" if w == "..." else word(w) + r"\W+"
    out = out.removesuffix(r"\W+"); return re.compile(rf"^\W*{out}\W*$" if whole else rf"(?<!\w){out}(?!\w)", re.I)
def rows(name):
    with open(os.path.join(HERE, name + ".csv"), encoding="utf-8", newline="") as h: return list(csv.DictReader(h))

def needs(words):
    """One of each set has to be in a sentence before it's worth a closer look. It only makes the search quicker."""
    return [{re.findall(r"\w+", x.lower())[0] for x in w.split("/") if re.search(r"\w", x)} for w in words.lstrip("=").split() if w != "..." and not re.search(r"[*#]", w)]
WORDS = defaultdict(list)
for r in rows("packet-words"): WORDS[r["fact"]].append((needs(r["words"]), pattern(r["words"]), r["means"]))
EVERYDAY = set("a an and any are as at be by can does for from get gets has have he her his home in is it no not of on or out she that the they to up use uses was will with without you".split())
def starts(l):
    """Which rows are worth trying for a sentence, by the rarest word each one has to have. Rows without one are always tried."""
    by = defaultdict(set); [by[w].add(i) for i, (need, *_) in enumerate(l) if need for w in min(need, key=lambda n: (len(n & EVERYDAY), len(n)))]; return {i for i, (need, *_) in enumerate(l) if not need}, by
START = defaultdict(lambda: (set(), {}), {k: starts(l) for k, l in WORDS.items()})
CONDITIONS = [(r["condition"], r["family"], [(needs(x), pattern(x)) for x in r["words"].split(";")], r["vague"] == "true") for r in rows("condition-words")]
MEDICINES = {n.strip(): r for r in rows("medicine-words") for n in [r["medicine"], *r["other_names"].split(";")] if n.strip()}
MEDWORDS = {re.findall(r"\w+", n.lower())[0] for n in MEDICINES}
KNOWN = re.compile(r"(?<![\w/-])(" + "|".join(sorted((re.escape(n) for n in MEDICINES), key=len, reverse=True)) + r")(?![\w/]|\s+(?:alginate|channel|score|level))", re.I)

@functools.lru_cache(maxsize=50_000)
def tokens(s): return frozenset(re.findall(r"\w+", s.lower()))
def known(s): return None if MEDWORDS.isdisjoint(tokens(s)) else KNOWN.search(s)
def has(need, there):
    for n in need:
        if n.isdisjoint(there): return False
    return True
@functools.lru_cache(maxsize=200_000)
def hits(fact, s):
    """[(what it means, start, end, whether the sentence says no to it)] for one sentence. The last is PAST when it says it's over."""
    there = tokens(s); any_, by = START[fact]; near = {i for w in there & by.keys() for i in by[w]}; out = []
    for i in sorted(near | any_):
        need, rx, means = WORDS[fact][i]
        if not has(need, there) or not (m := rx.search(s)): continue
        no = said_no(fact, means, s, m.start(), m.end())
        while no and (n := rx.search(s, m.end())):          # "no drainage on the left, the right incision is draining"
            m = n; no = said_no(fact, means, s, m.start(), m.end())
        out.append((means, m.start(), m.end(), no))
    return out
PAST = 2; ENDS = {"nurse", "supply", "care", "service", "hazard"}          # what a page can say is over
LINK = re.compile(r"(?:\W+(?:his|her|their|the|a|an|all|line|catheter|tube|site|course|treatment|therapy|care|on|in|of|day|hospital|it|he|she|they|was|were|is|are|has|have|had|been|which|that|and|then|now|later|agency|\d[\d/]*)\b){0,7}\W+", re.I)
REPLY = re.compile(r"\W*[:?=–-]\W*(?:no|none|n/?a|negative|denie[sd]|declined)\b\s*(?:$|[.,;)]|(?-i:[A-Z]))", re.I)          # Hospice: no
BEFORE_NOW = re.compile(r"\b(?:was|were|had|previous\w*|former\w*)\b.*\b(?:discharged|ended|closed|finished|completed|until|ago|last (?:spring|summer|fall|autumn|winter|year|month)|in (?:19|20)\d\d)\b", re.I)
def said_no(fact, means, s, a, b):
    """True when the sentence says no to the words between a and b, PAST when it says that's over, or False."""
    if denied(s, a, b): return True
    if fact not in ENDS: return False
    there = tokens(s); near = lambda k: [rx for need, rx, kind in WORDS[k] if has(need, there) and not (kind == "done" and means == "wound_care" or kind == "past" and fact == "hazard")]
    after = lambda rx: (m := rx.search(s, b)) and (m.start() == b or LINK.fullmatch(s, b, m.start()))
    inside = lambda rx: (m := rx.search(s, a, b)) and re.search(r"\b(?:was|were|been|already)\W+$", s[a:m.start()])
    before = lambda rx: (m := next((m for m in rx.finditer(s) if m.end() <= a and LINK.fullmatch(s, m.end(), a)), None))
    if fact == "care" and (theirs(s, a, b) or BEFORE_NOW.search(s) and not re.search(r"\b(?:still|currently|now|is|remains|since)\b", s, re.I)): return PAST          # his wife's hospice, or an agency that has let her go
    if fact == "hazard" and means == "steps" and re.search(r"\b(?:after|every|within|for|walks?|walked|walking|about|takes?|took)\s+(?:only\s+|a\s+)?$", s[:a], re.I): return PAST          # tired after 10 steps
    if REPLY.match(s, b) or any(after(rx) for rx in near("not so")): return True
    return PAST if any(after(rx) or inside(rx) for rx in near("over")) or any(before(rx) for rx in near("over first")) else False
def yes(fact, s): return [h for h in hits(fact, s) if not h[3]]

# ---- Days and names

MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
MON = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?"
DATE = re.compile(rf"(?<!\d)(\d{{4}})-(\d\d)-(\d\d)(?!\d)|(?<![\d/-])(\d{{1,2}})[/-](\d{{1,2}})[/-](\d{{4}}|\d\d)(?![\d/-])|\b({MON})\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})|(?<!\d)(\d{{1,2}})\s+({MON}),?\s+(\d{{4}})", re.I)
@functools.lru_cache(maxsize=20_000)
def days(s):
    """[(YYYY-MM-DD, start, end)]. Month first when it's all numbers, the way it's written here."""
    out = []
    for m in DATE.finditer(s):
        g = m.groups(); y, mo, d = (g[0], g[1], g[2]) if g[0] else (g[5], g[3], g[4]) if g[3] else (g[8], MONTHS[g[6][:3].lower()], g[7]) if g[6] else (g[11], MONTHS[g[10][:3].lower()], g[9])
        try: out.append((date(int(y) + (2000 if int(y) < 100 else 0), int(mo), int(d)).isoformat(), m.start(), m.end()))
        except ValueError: pass
    return out
CRED = "|".join(sorted({re.escape(x) for rx in rows("packet-words") if rx["fact"] == "who" for x in rx["words"].split("/") if re.search("[A-Z]", x)}, key=len, reverse=True))
NAME = re.compile(rf"(?:Dr\.?\s+)?[A-Z][a-zA-Z'-]+(?:\s+[A-Z]\.?(?=\s))?(?:\s+(?:de|van|von|la|del))?(?:\s+[A-Z][a-zA-Z'-]+){{1,2}}(?:,?\s+(?:{CRED})(?![\w]))*|(?:[A-Z]\.\s+){{1,2}}[A-Z][a-zA-Z'-]+(?:,?\s+(?:{CRED})(?!\w))+|Dr\.?\s+[A-Z][a-zA-Z'-]+")
@functools.lru_cache(maxsize=10_000)
def title(name):
    """What the letters after a name mean, in the rule library's words, or None."""
    return next((h[0] for h in hits("who", name)), "physician" if re.match(r"Dr\b", name or "") else None)
def plain_name(n): return re.sub(rf"^Dr\.?\s+|,?\s+(?:{CRED})(?!\w)", "", n or "").strip(" ,.")

# ---- A page into sentences, each under its heading

BOX = re.compile(r"\[\s*[xX✓✔]\s*\]|\(\s*[xX✓✔]\s*\)|[☒☑✓✔]|(?P<off>\[\s*\]|\(\s{1,3}\)|[☐□]|_{3,}(?=\s*[A-Z]))")
BULLET = re.compile(r"^\s*(?:[-•*▪◦·●○►]|\d{1,2}[.)](?=\s)|[a-z]\)(?=\s))\s*")
SPLIT = re.compile(r"(?<!\bDr\.)(?<!\bMr\.)(?<!\bMs\.)(?<!\bMrs\.)(?<!\bSt\.)(?<!\bvs\.)(?<!\bNo\.)(?<!\bapprox\.)(?<=[.!?;])(?:(?<!\b[A-Z]\.)|(?!\s+[A-Z][\w'-]+,?\s+(?:" + CRED + r")(?!\w)))\s+(?![a-z]\w*\.?\s*$)")          # "M. Osei, MD" is one name
LABEL = re.compile(r"^([A-Za-z](?:[\w /&'()-]|\.(?!\s)){1,48}?)\s*(?:[:#]\s+|\u2003)(?=\S)|^([A-Za-z](?:[\w /&'()-]|\.(?!\s)){1,48}?)\s*:$")
LISTS = ("diagnoses", "medicines", "history")
TALK = re.compile(r"(?:she|he|they|the|this|patient|pt|mr|mrs|ms|we|i|there)\b[\w' ]*\b(?:is|was|are|were|has|had|have|will|does|did|do|can|needs?|gets|lives|reports|states|says|denies)\b", re.I)

GAP = "\u2003"          # stands for a wide gap between a label and what goes with it. flat() makes it a space again
def names_it(l):
    """Whether a short cell is a label, so what's across from it belongs to it."""
    return len(l.split()) <= 6 and not re.search(r"\d|[.;,]", l) and any(yes(f, l) for f in ("label", "take", "heading", "dated", "birth", "home", "start", "by", "service", "leaving"))
def heading(s):
    """The section a heading or label starts, or None. The longest match wins, so 'discharge medicines' beats 'medicines'."""
    if len(s.split()) > 8: return None
    h = max(yes("heading", s), key=lambda h: (h[2] - h[1], ":" in h[0]), default=None); return h and h[0]

def lines(text):
    """Printed lines, with side by side labels taken apart and wrapped sentences put back together."""
    if "\n" not in text and not re.search(r"\s{3}", text): return [flat(text)]
    raw = [l.rstrip() for l in text.replace("’", "'").replace("‘", "'").split("\n")]; wide = max((len(l) for l in raw), default=0); out = []
    table = lambda l: bool(re.search(r"\S\s{3,}\S", l) or BOX.search(l))          # columns or boxes, so it isn't a sentence that ran on
    for k, l in enumerate(raw):
        if not l.strip(): out.append(""); continue
        cells = re.split(r"\s{3,}(?=[A-Z][\w /'()#.-]{1,30}:\s|(?:Printed |Page )?\d[\d/-]+(?: of \d+)?$)", l.strip()) if re.search(r"\S\s{3,}\S", l) else [l.strip()]
        for i, c in enumerate(cells):
            prev = out[-1] if out else ""; full = len(raw[k - 1]) > .7 * wide and not table(raw[k - 1]) and not table(l) if out else False
            if i == 0 and prev and not (MED.match(c) and MED.match(prev)) and not BULLET.match(c) and not BOX.match(c) and not LABEL.match(c) and not re.search(r"[.:!?]$", prev) and (re.match(r"[a-z(\d]", c) and not re.match(r"\d+[.)]\s", c) and full or full and wide >= 60 and len(raw[k - 1]) + len(c.split()[0]) >= .95 * wide and len(prev.split()) > 6 and heading(c) is None and not c.isupper()) and heading(prev) is None: out[-1] = prev + " " + c
            else: out.append(c)
    for k, l in enumerate(out):
        two = re.match(r"(\S.*?)\s{3,}(\S.*)$", l); out[k] = flat(two[1]) + GAP + flat(two[2]) if two and names_it(two[1]) else flat(l)
    return out

def ticks(l):
    """A line with boxes: only what's ticked, each choice with the label in front of the boxes."""
    marks = list(BOX.finditer(l)); head = flat(l[:marks[0].start()]); out = []
    for m, n in zip(marks, [*marks[1:], None]):
        if not m["off"]: out.append((head, flat(l[m.end():n.start() if n else len(l)])))
    return out

@functools.lru_cache(maxsize=60_000)
def sentences(text):
    out, section, inline, numbered = [], "", False, False
    for l in lines(text):
        if not l:
            if inline: section, inline = "", False
            continue
        if BOX.search(l) and not re.search(r"_{3,}", l):
            for head, choice in ticks(l): out.append(S(heading(head) or section, f"{choice}")); head and out.append(S("tick", f"{head} {choice}"))
            continue
        bare = BULLET.sub("", l); m = LABEL.match(bare); found = heading((m[1] or m[2]) if m else bare)
        if found is not None and (m and m[2] or not m and len(bare.split()) <= 6 and not re.search(r"\d|[.;,]", bare) and (bare.isupper() or bare.istitle() or bare[0].isupper() and len(bare.split()) <= 4)): section, inline = found, False; out.append(S("heading", bare)); continue
        if not m and bare.isupper() and len(bare.split()) <= 6 and not re.search(r"\d", bare): section, inline = "", False; out.append(S("heading", bare)); continue
        block = section if not inline else ""          # a label with its value beside it is only about that line
        if found is not None and m: section, inline = found, True
        numbered = numbered and bool(out) and out[-1].section == section or bool(BULLET.match(l))
        if section.split(":")[0] in LISTS and found is None and not BULLET.match(l) and (numbered or TALK.match(bare)): section, inline, numbered = "", False, False          # the list is over and the sentences start
        parts = SPLIT.split(bare)
        for i in range(len(parts) - 1, 0, -1):
            if parts[i - 1].endswith("?") and re.match(r"(?:yes|no|none)\b", parts[i], re.I): parts[i - 1:i + 1] = [f"{parts[i - 1]} {parts[i]}"]          # a question goes with its answer
        for i in range(len(parts) - 1, 0, -1):
            if len(parts[i].split()) <= 2 and yes("mark", parts[i]) and section.split(":")[0] == "medicines": parts[i - 1:i + 1] = [f"{parts[i - 1]} {parts[i]}"]          # a mark by itself goes with the medicine in front of it
        for part in parts:
            label = LABEL.match(part)
            if label and label[1] and (h := heading(label[1])) is not None: section, inline = h, True
            for x in (re.split(r"\s+(?=\d{1,2}[.)]\s+[A-Z])", part) if section.split(":")[0] in LISTS else [part]):
                if x.strip(): out.append(S(section, x.strip()))
            if inline and part.endswith("."): section, inline = "", False
        if inline and section.split(":")[0] not in LISTS: section, inline = block, False
    return out

# ---- What the sentences say

def cut(s, a, b):
    """The sentence, or the part around the words when it runs long. Always as it's written."""
    return s if len(s) <= 220 else s[s.rfind(" ", 0, max(a - 80, 1)) + 1:b + 100].rsplit(" ", 1)[0]
def tidy(v): return v.strip(" .:;,-").strip()
def after(s, end):
    """What follows a label or a phrase, up to the end of that thought."""
    return tidy(re.split(r"\.\s|;|\s{2,}|\s(?=[A-Z][\w ]{2,24}:\s)", s[end:].lstrip(" .:;,-#" + GAP))[0])

@functools.lru_cache(maxsize=20_000)
def conditions(s):
    """{condition: family} named in these words, without the ones they say no to."""
    there = tokens(s); return {name: family for name, family, l, _ in CONDITIONS if any(has(need, there) and (m := rx.search(s)) and not NO.search(s[:m.start()]) for need, rx in l)}
VAGUE = {c for c, _, _, v in CONDITIONS if v}

NUM = {w: n for n, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())} | {"once": 1, "twice": 2, "a": 1}
N = r"(\d{1,2}|once|twice|one|two|three|four|five|six|seven|eight|nine|ten)"
OFTEN = re.compile(rf"\b(\d)(?:\s?w\s?|wk)(\d{{1,2}})\b|\b{N}(?:\s+to\s+\w+|\s*-\s*\d)?\s*(?:x|times?|visits?)?\s*(?:/|per|a|each|every)?\s*(?:week|wk)(?:ly)?\b(?:\s*(?:for|x|×|\*)\s*(?:the\s+first\s+)?{N}\s*(?:more\s+)?(?:weeks?|wks?))?|\b(daily|every day|every other day|qod|weekly|monthly|{N}\s*(?:x|times?|visits?)?\s*(?:/|per|a|each|every)\s*month|every\s+{N}\s+(?:weeks?|days?|months?))\b(?:\s*(?:for|x|×)\s*{N}\s*(?:weeks?|wks?|days?|months?)|\s*[x×]\s*\d{{1,2}}\b)?", re.I)
def number(w): return int(w) if w and w.isdigit() else NUM.get((w or "").lower())
def often(s):
    out = []
    for m in OFTEN.finditer(s):
        if re.fullmatch(r"\w+\s*(?:week|wk)", m[0], re.I) and re.search(r"\b(?:for|in|over|past|last|next|after|within)\s*$", s[:m.start()], re.I): continue          # for 1 week is how long
        a, b, c, d, e, _, _, f = m.groups(); span = c and re.match(r"\w+\s*(?:-|to\s)\s*\w", m[0], re.I)          # 2 to 3 a week isn't 2, so there's no one number and the words stand
        out.append(dict(words=flat(m[0]), visits_a_week=int(a) if a else None if span else number(c) if c else {"daily": 7, "every day": 7, "weekly": 1}.get((e or "").lower()), weeks=int(b) if b else number(d) if c else number(f) if f and re.search("w", m[0][m.start(8) - m.start():]) else None))
    return out

def services(s):
    """What's ordered in one sentence: [{discipline, often, words}], and what it says isn't wanted."""
    pt = lambda d, a, b: (a + m.start(), -a - m.end(), d) if d == "PT" and (m := re.search(r"\bPT\b", s[a:b])) else (a, -b, d)          # only PT itself, so "nursing and PT" is two services
    spans = sorted(pt(d, a, b) for d, a, b, no in hits("service", s) if not no); got = []
    for a, b, d in spans:
        if not any(x["discipline"] == d for x in got) and not any(a < x["b"] for x in got): got.append(dict(discipline=d, a=a, b=-b))
    for x, y in zip(got, [*got[1:], None]): x["often"] = often(s[x["a"]:y["a"] if y else len(s)]) or (often(s[:x["a"]])[-1:] if x is got[0] and not y else [])
    for x, y in reversed(list(zip(got, got[1:]))):
        if not x["often"] and re.fullmatch(r"\W*(?:and|&|/|,|plus)?\W*", s[x["b"]:y["a"]], re.I): x["often"] = y["often"]
    refused = {d for d, *_ in hits("not wanted", s)} | {d for d, _, _, no in hits("service", s) if no is True} - {x["discipline"] for x in got}
    return [dict(discipline=x["discipline"], often=x["often"], words=s) for x in got if x["discipline"] not in refused], [dict(discipline=d, words=s) for d in refused]

# A number in a known name (such as insulin 70/30) precedes the actual dose.
NUMBERED = "|".join(re.escape(n) for n in MEDICINES if re.search(r"\s\d", n))
MED = re.compile(r"^(?P<name>" + NUMBERED + r"|[A-Za-z][A-Za-z0-9'/-]*(?:\s+(?!\d)[A-Za-z0-9/-]+){0,3}?)\s*(?:\((?P<other>[^)]*)\))?[\s,:]*(?P<dose>(?:\d[\d,.]*|\.\d+)(?:\s*[-/]\s*\d[\d,.]*)*\s*(?:mg|mcg|g|gm|gram|grams|units?|iu|ml|meq|%|puffs?|tabs?|tablets?|caps?|capsules?|drops?|patch(?:es)?|sprays?)(?:/(?:ml|hr|hour|\d+ ?ml|actuation))?)(?![\w])\s*(?P<often>.*)$", re.I)
LEAD = re.compile(r"^(?:(?:new|start(?:ed|ing)?|begin|stop(?:ped)?|hold|held|continued?|changed?|increased?|decreased?|take|added|resume|discontinued?|d/c|both|prescribed|given|on)\b[\s:.*-]*|\*+\s*)+", re.I)
def medicine(s, listed, mark):
    """One medicine from one line, or None. listed: the line sits in a list of medicines, so a known name is enough."""
    body = re.sub(r"^[^:]{0,60}:\s+", "", s) if re.match(r"^[^:;]{0,60}:\s+\S", s) and not re.match(r"^\w+\s*:\s*\d", s) else s; m = MED.match(LEAD.sub("", body)); k = known(body)
    if m and not k and not listed: m = None
    if not m and k: tail = body[k.end():]; m = MED.match(body[k.start():]) or dict(name=k[0], other=None, dose="", often=tail if listed else "")
    if not m or not listed and not k: return None
    name = flat(m["name"]); k = known(f"{name} {m['other'] or ''}") or k; r = MEDICINES[k[1].lower()] if k else {}
    if not k and (len(name.split()) > 3 or re.search(r"\b(weight|pressure|pulse|rest|walk|feet|sugar|loss|age|total)\b", name, re.I)): return None
    tail = flat(m["often"]); tone = [h[0] for h in yes("mark", s)]
    if last := next((h for h in yes("mark", tail) if not tail[h[2]:].strip(" .)*")), None): tail = tail[:last[1]].rstrip(" (*-")
    return dict(name=name, medicine=r.get("medicine") or name.lower(), group=r.get("group") or "", high_risk=r.get("high_risk") == "true", dose=re.sub(r"^\.(?=\d)", "0.", flat(m["dose"])), often=tidy(tail), a_day=next((h[0] for h in sorted(hits("often", tail), key=lambda h: h[1])), None), mark="STOP" if "STOP" in tone else tone[0] if tone else mark, words=s)

NEXT = re.compile(r"(?:,|\band\b|\bbut\b|\+)\s+(?:and\s+)?((?:(?:she|he|we|patient)\s+)?(?:(?:was|is|now|new|on|to|start\w*|stop\w*|beg[ia]n\w*|continu\w*|hold|resum\w*|tak\w+)\s+){0,3})$", re.I)
DOSED = re.compile(r"[A-Za-z][A-Za-z-]{3,}(?:\s+[A-Za-z-]+)?\s+\d[\d,.]*\s*(?:mg|mcg|g|units?|ml|meq)\b", re.I)
def one_each(s):
    """A line that names several medicines, cut in front of each one: "apixaban 5 mg twice a day, furosemide 40 mg daily and aspirin 81 mg"."""
    if not re.search(r",|\+|\band\b|\bbut\b", s) or not re.search(r"\d", s) and MEDWORDS.isdisjoint(tokens(s)): return [s.strip(" ,")] if s.strip(" ,") else []
    at = sorted({m.start() - len(x[1]) for rx in (KNOWN, DOSED) for m in rx.finditer(s) if m.start() and (x := NEXT.search(s[:m.start()]))}); return [p.strip(" ,") for a, b in zip([0, *at], [*at, len(s)]) if (p := re.sub(r"[\s,]+(?:and|but|\+)\s*$", "", s[a:b], flags=re.I)).strip(" ,")]

PATIENT_LIST, PHARMACY = "Patient medicine list", "Pharmacy profile"
LIST_STATUS = re.compile(r"\.\s+(active|unavailable|stopped|discontinued|dispensed|unknown)\s*(?:\.|$)", re.I)
def list_status(text, entries):
    """On a line-item list, keep the status and source quote with that row only.
    The sentence reader can split off 'stopped.' or count 'active.' as frequency."""
    for raw in text.splitlines():
        line = flat(raw)
        if not (status := LIST_STATUS.search(line)): continue
        start = line[:status.start()]
        for m in entries:
            if m["words"] != start and not m["words"].startswith(start + ". "): continue
            m["reported"] = status[1].lower()
            m["words"] = line
            if m["reported"] in ("stopped", "discontinued"): m["mark"] = "STOP"
            m["often"] = tidy(LIST_STATUS.split(m["often"], 1)[0])
            break

def teller(s, before=None):
    """Whose words these are: the family, the patient, or nobody. "She says" means the person named just before."""
    who = next((h[0] for h in hits("told", s)), None); return (before or "patient") if who == "same" else who

KIN = "daughter|son|wife|husband|spouse|sister|brother|niece|nephew|mother|father|granddaughter|grandson|friend|neighbor|roommate|partner|caregiver|aide|nurse|therapist|surgeon|driver|family"
WHO = re.compile(rf"\b(?:(?P<me>patient|pt|client|resident|she|he|mrs?|ms|i)|(?P<them>(?:{KIN})(?:-in-law|s)?))\b(?P<who>,?\s+(?:who|that)\b)?", re.I)
WITH = re.compile(r"\b(?:with|by|from|to|for|and|or|of|per|at|near|without|sees?|visits?|helps?|takes?|needs?|calls?|has|have|had|after|like|than)\s+(?:(?:his|her|their|the|a|an|one|another|old|older|other)\s+)*$", re.I)
def theirs(s, a, b, before=None):
    """Who else these words are about, or None for the patient. "Her son works nights" is about the son. "Her son says she works nights" and "lives with her son and works nights" are about her."""
    other = before
    for m in WHO.finditer(s, 0, b):
        if m["me"]: other = before if before and m[0].lower() == HE_OR_SHE.get(before) and m.start() == 0 else None
        elif m.start() > a: break
        elif m["who"] or not WITH.search(s[:m.start()]): other = None if any(h[1] == 0 for h in hits("told", s[m.start():])) else re.split(r"\W|s$", m["them"].lower())[0]
    return other
HE_OR_SHE = dict(daughter="she", wife="she", sister="she", niece="she", mother="she", granddaughter="she", son="he", husband="he", brother="he", nephew="he", father="he", grandson="he")
def not_yet(s, a): return any(not re.search(r"[;.]|\b(?:but|now|still)\b", s[h[2]:a], re.I) for h in hits("not now", s) if h[2] <= a + 1)

def said(text, *facts):
    """[{means, words, no, told}] for one kind of fact or more, for every sentence that has one."""
    out, told = [], None
    for section, s in sentences(text or ""):
        if section == "heading": continue
        told = teller(s, told)
        for f in facts: out += [dict(fact=f, means=m, words=cut(s, a, b), no=no, told=told, a=a) for m, a, b, no in hits(f, s)]
    return out

JOB = re.compile(r"\bwork|\bjob|employ|shift", re.I)
GOES = re.compile(r"\b(?:went|goes|going|go|leaves?|leaving|left|out|attend\w*|travels?|rides?|trips?|outings?|absences?)\b", re.I)
# "Independent indoors, uses a cane outside" says nothing about going out
# independently. Keep genuine statements such as "independent outdoors".
OTHER_ACTIVITY = re.compile(r"\bindependent\w*\b.*(?:[,;]|\b(?:indoors|inside|transfers?|bathing|dressing|shower|bed mobility)\b)", re.I)
PRIOR_ABILITY = re.compile(r"\b(?:prior (?:level of )?function|before (?:the )?(?:admission|hospitalization|injury)|previously|used to)\b", re.I)

def describes_past_or_other_activity(s, a, b):
    if OTHER_ACTIVITY.search(s[a:b]): return True
    before = re.split(r"[;.]|\b(?:but|today|now|currently|still)\b", s[:a], flags=re.I)[-1]
    return bool(PRIOR_ABILITY.search(before))

@functools.lru_cache(maxsize=50_000)
def leaving(text):
    """What a text says about leaving home, sentence by sentence: help, effort, rarely, homebound, out, good reason and not out."""
    out, told, last = [], None, None
    if "\n" not in text and not hits("leaving", text): return out          # most lines of a visit note
    # Recognition keeps one match per pattern. A past occurrence must not
    # swallow a second, current occurrence in the same sentence.
    if PRIOR_ABILITY.search(text):
        text = re.sub(r"\s+(?:but\s+)?(?=now\b|currently\b|today\b)", ". ", text, flags=re.I)
    for section, s in sentences(text):
        if section == "heading": continue
        told = teller(s, told); by = {}
        for means, a, b, no in hits("leaving", s):
            if means == "out" and describes_past_or_other_activity(s, a, b): continue
            if means == "out" and (theirs(s, a, b, last if JOB.search(s[a:b]) else None) or not_yet(s, a)): continue          # someone else's job, or what she hopes to do
            by.setdefault(cut(s, a, b), set()).add((means, no))
        last = theirs(s, len(s), len(s))
        for words, found in by.items():
            says = {m for m, no in found if not no}; refused = {m for m, no in found if no} - says; moves = re.search(r"driv|drove|\bwork|\bjob", words, re.I)
            if "out" in refused and moves: says.add("not out")
            if refused & {"help", "homebound"} and not says & {"help"}: says.add("out")
            if says & {"not out", "not hers"}: says -= {"out", "not hers"}
            if "good reason" in says: says.discard("out" if not moves and GOES.search(words) else "good reason")          # a trip that's allowed isn't a contradiction
            if says: out.append(dict(words=words, told=told, says=sorted(says)))
    return out

@functools.lru_cache(maxsize=30_000)
def read(text, kind=None):
    text = text or ""; ss = sentences(text); w = {}
    f = dict(kind=kind, title=None, dated=None, author=None, author_is=None, signed=None, unsigned=None, reason=None, why_home=None, purpose=None, stay=None, seen=None, diagnoses=[], services=[], refused=[], only=None, treatments=[], nurse=[], closed=[], medicines=[], allergies=None,
             leaving=[], told=[], helper=None, address=None, phone=None, language=None, hazards=[], equipment=[], supplier=None, follows=None, wont_follow=None, start_date=None, home_on=None, born=None, care=[], lacks=[], supplies=[], follows_blank=None, words=w)
    if not text.strip(): return dict(f, kind=kind or BLANK)
    def put(k, v, s):
        if v and not f[k]: f[k], w[k] = v, s

    top = [flat(l) for l in text.split("\n") if l.strip()][:14]
    for l in top:
        h = max(hits("title", l), key=lambda h: h[2] - h[1], default=None) if len(l.split()) <= 14 else None
        if h: f["title"] = l; f["kind"] = kind or h[0]; break
    # Days
    other_day = lambda s, a: re.search(r"\b(?:born|birth\w*|DOB|start\w*|SOC|begin|requested|first visit)\b", s[max(0, a - 28):a], re.I)          # a day that isn't the page's own
    leaves = [r for r in WORDS["dated"] if "ischarge" in r[1].pattern]; stay = (f["kind"] or "Hospital").startswith("Hospital")          # the day of discharge dates a hospital's page, and only that
    dated = [(s, l) for _, s in ss if (l := days(s))]
    for _, rx, _ in (leaves if stay else []) + [r for r in WORDS["dated"] if r not in leaves] + ([] if stay else leaves):
        for s, l in dated:
            if not f["dated"] and (m := rx.search(s)) and (d := next((d for d in l if 0 <= d[1] - m.end() <= 30 and not other_day(s, d[1])), None)): put("dated", d[0], s)
    near = lambda fact, s: next((d[0] for _, a, b, no in hits(fact, s) if not no for d in days(s) if 0 <= d[1] - b <= 25), None)
    for sec, s in ss:
        if sec == "heading" or not days(s): continue
        for k, fact in (("born", "birth"), ("start_date", "start"), ("home_on", "home")): put(k, near(fact, s), s)
    if m := next((m for _, s in ss for m in [STAY.search(s)] if m), None):
        both = days(m[0])
        if len(both) == 2: put("home_on", both[1][0], m.string); (f["kind"] or "").startswith("Hospital") and put("dated", both[1][0], m.string)
    if not f["dated"] and (d := next((d for _, s in ss for d in days(s) if d[0] not in (f["born"], f["start_date"]) and not other_day(s, d[1])), None)): put("dated", d[0], next(s for _, s in ss if s and d in days(s)))
    # Who wrote it, and whether it's signed
    for i, (sec, s) in enumerate(ss):
        if x := yes("unsigned", s): put("unsigned", s, s)
        for _, a, b, no in sorted(hits("by", s), key=lambda h: h[1] - h[2]):
            m = NAME.match(s[b:].lstrip(" :/.-_*"))
            if m and not no and not hits("title", m[0]):          # "Hospitalist progress note" names nobody
                beside = ss[i + 1].text if i + 1 < len(ss) and re.match(r"(?:date|on|dated|signed)\b", ss[i + 1].text, re.I) else ""          # a date across from the signature is on its own line by now
                sign = re.search(r"sign|sincerely|authenticat", s[a:b], re.I)
                if sign or not f["author"]: f["author"], w["author"] = flat(m[0]), s
                if sign and not f["unsigned"]: put("signed", next((d[0] for d in days(s) if d[1] > a), None) or next((d[0] for d in days(beside)), None) or f["dated"] or "yes", s)
        if (m := re.search(r"\bsigned\b[^.]{0,20}$", s, re.I) or re.search(r"\bsigned\b\W+(?=\d)", s, re.I)) and not f["unsigned"] and (d := next((d[0] for d in days(s[m.start():])), None)): put("signed", d, s)
        if m := re.search(r"/s/\s*", s): n = NAME.match(s[m.end():]); n and (put("author", flat(n[0]), s), put("signed", next((d[0] for d in days(s)), None) or f["dated"] or "yes", s))
    if not f["author"]:
        for sec, s in reversed(ss):
            if (m := next((m for m in NAME.finditer(s) if title(m[0]) and re.search(rf"(?:{CRED})$", m[0])), None)): put("author", flat(m[0]), s); break
    told = None; f["author_is"] = title(f["author"] or ""); f["author"] = plain_name(f["author"]) or None
    if f["unsigned"]: f["signed"] = None

    order = f["kind"] in ("Home health referral order", "Referral cover sheet")
    for i, (sec, s) in enumerate(ss):
        below = next((x.text for x in ss[i + 1:i + 2] if x.section != "heading"), "")          # a label by itself is about the next line
        for h in sorted(hits("take", s), key=lambda h: (h[1], h[1] - h[2])):
            if not h[3] and (v := after(s, h[2])): put(h[0], v, s)
            elif not h[3] and below and h[1] == 0: put(h[0], after(below, 0), below)
        if (m := LABEL.match(s)) and m[1] and len(m[1].split()) == 1 and (h := yes("label", m[1])): put({"why": "why_home" if order else "reason"}.get(h[0][0], h[0][0]), after(s, m.end()), s)
        if sec == "heading" or s.endswith("?"): continue          # a question nobody answered says nothing
        base, _, mark = sec.partition(":"); told = teller(s, told)
        if h := next(iter(yes("seen", s)), None): (f["seen"] is None or h[0] == "by phone") and (f.update(seen=h[0]), w.update(seen=s))
        # Services, and what a nurse is needed for
        got, refused = services(s) if sec != "tick" else ([], [])
        for x in got:
            old = next((y for y in f["services"] if y["discipline"] == x["discipline"]), None)
            if old is None: f["services"].append(x)
            elif x["often"] and not old["often"]: old.update(often=x["often"], words=x["words"])
        f["refused"] += refused
        if h := yes("only", s): put("only", s, s)
        took = {h[0] for h in hits("take", s)}
        if "purpose" in took or sec in ("orders", "plan") and not got and len(s.split()) > 2 and not took and not any(hits(k, s) for k in ("birth", "by", "follows", "leaving", "label", "dated")): f["treatments"].append(dict(words=s))
        f["supplies"] += [dict(**{"is": x}, words=s) for x in dict.fromkeys(h[0] for h in yes("supply", s)) if x not in {y["is"] for y in f["supplies"]}]
        shut = yes("closed", s); f["closed"] += [dict(words=s)] if shut else []
        for need in dict.fromkeys(h[0] for h in yes("nurse", s)):
            if not (shut and need == "wound_care"): f["nurse"].append(dict(need=need, words=s))
        # Medicines
        if base != "allergies":
            for part in [y for x in re.split(r";\s*", s) for y in one_each(x)] if "allergies" not in took else ():
                m = medicine(part.strip(" ."), base == "medicines" or (f["kind"] or "").endswith("medicine list") or f["kind"] == PHARMACY, mark or None)
                if m and holds(text, m["words"]) and not any(x["medicine"] == m["medicine"] and x["dose"] == m["dose"] for x in f["medicines"]): f["medicines"].append(m)
        if base == "allergies" and not f["allergies"]: put("allergies", after(s, next((m.end() for m in [LABEL.match(s)] if m), 0)), s)
        if re.search(r"\bNKDA\b|\bno known (?:drug |medicine )?allerg", s, re.I): put("allergies", "None known", s)
        # Diagnoses
        if base == "diagnoses" and "purpose" not in took and (conditions(s) or not got and not yes("by", s) and not re.fullmatch(rf"(?:{NAME.pattern}|[\W\d]+)", s)):          # a signature or a service under the list isn't a problem
            v = tidy(BULLET.sub("", re.sub(r"^[^:]{0,40}:(?:\s+|$)", "", s)))
            many = re.split(r"[,;]\s+(?:(?:and|with)\s+)?", v)          # several on one line, when each is a problem by itself
            for v in many if all(conditions(x) for x in many) else [v]:
                if v and (conditions(v) or CODE.search(v) or len(v.split()) <= 12): f["diagnoses"].append(dict(words=v, code=(CODE.search(v) or [None])[0]))
        # Home
        if m := STREET.search(s): put("address", tidy(m[0]), s)
        if (m := PHONE.search(s)) and not re.search(r"\bfax\b", s[max(0, m.start() - 14):m.start()], re.I): put("phone", m[0].strip(), s)
        for k in ("hazard", "equipment"):
            for means, a, b, no in hits(k, s):
                if no and k == "equipment": means != "oxygen" and HAS.search(s) and f["lacks"].append(dict(**{"is": means}, words=cut(s, a, b)))          # "no walker is needed" isn't a missing walker
                elif (not no or means.startswith("no ")) and not any(x["is"] == means for x in f[k if k == "equipment" else "hazards"]): f[k if k == "equipment" else "hazards"].append(dict(**{"is": means}, words=cut(s, a, b)))
        f["care"] += [dict(**{"is": m}, words=cut(s, a, b), no=no) for m, a, b, no in hits("care", s)]
        if (h := next(iter(yes("follows", s)), None)) and (h[0] == "no" or MAY_FOLLOW.search(s) and not NOT_THEM.search(s[:h[2]])): put("follows_blank" if EMPTY.search(s[h[2]:]) else "follows" if h[0] == "yes" else "wont_follow", s, s)
        if told: f["told"].append(dict(by=told, words=s))
    f["leaving"] = leaving(text)
    if not f["helper"] and (s := next((s for sec, s in ss if sec != "heading" and yes("helps", s)), None)): put("helper", s, s)
    if order and not f["why_home"] and f["diagnoses"]: put("why_home", f["diagnoses"][0]["words"], f["diagnoses"][0]["words"])
    # A page with no title is named by what's on it, and only when that's plain
    if f["kind"] == "Home health referral order" and not kind and not f["services"] and not f["treatments"] and not f["why_home"] and (f["address"] or f["born"]): f["kind"] = "Referral cover sheet"          # "Referral to home health" is a title both kinds have
    if not f["kind"]:
        ordered = f["services"] and (f["treatments"] or any(x["often"] for x in f["services"]) or f["only"])
        f["kind"] = OFFICE if f["reason"] else "Home health referral order" if ordered else "Office medicine list" if len(f["medicines"]) > 1 and (len(f["medicines"]) >= len(ss) / 2 or any(x.section.startswith("medicines") for x in ss) and not f["nurse"]) else "Referral cover sheet" if f["born"] and (f["address"] or f["phone"]) else OTHER
    if not kind and f["kind"] in ("Office medicine list", OFFICE) and {h[0] for l in top[:3] for h in yes("place", l)} == {"hospital"}: f["kind"] = "Hospital doctor note" if f["kind"] == OFFICE else "Hospital medicine list"
    if (f["kind"] or "").endswith("medicine list") or f["kind"] == PHARMACY: list_status(text, f["medicines"])
    for x in (w, *(y for v in f.values() if isinstance(v, list) for y in v)):
        for k, v in x.items():
            if isinstance(v, str): x[k] = v.replace(GAP, " ")
    return f

MAY_FOLLOW = re.compile(rf"\b(?:I|we)\b(?!\.)|\bDr\b|(?i:\b(?:physician|practitioner|provider|doctor|pcp|surgeon|cardiolog\w+|internist|hospitalist|clinic|practice)\b)|\b(?:{CRED})\b")          # who could follow a patient and sign
NOT_THEM = re.compile(r"\b(?:patient|pt|she|he|nurse|therapist|family|daughter|son|wife|husband|aide|caregiver)\s+(?:will|to|should|is|has|have|agree\w*|must|can)\b", re.I)
HAS = re.compile(r"\b(?:has|have|had|own|owns|got|there|at home|in the (?:home|house))\b(?!.*\b(?:needed|required|necessary)\b)", re.I)
EMPTY = re.compile(r"_{3,}|:\s*$|\b(?:tbd|unknown|none|n/?a|not known|to be determined)\b", re.I)
STAY = re.compile(rf"\b(?:hospital\w*|admi\w+|inpatient|stay)\b[^.;]{{0,30}}?(?:{DATE.pattern})\s*(?:to|through|thru|until|and|-)\s*(?:discharged\s+)?(?:{DATE.pattern})", re.I)
CODE = re.compile(r"\b[A-TV-Z]\d[0-9A-Z](?:\.[0-9A-Z]{1,4})?\b")
STREET = re.compile(r"\b\d{1,6}\s+(?:[NSEW]\.?\s+)?[A-Z][\w.'-]*(?:\s+[A-Z][\w.'-]*){0,4}(?:,?\s+(?:Apt|Unit|Lot|#)\.?\s*\w+)?,\s+[A-Z][\w ]+(?:,\s*[A-Z][\w ]+)*(?:\s+\d{5})?")
PHONE = re.compile(r"(?<![\d-])(?:\(\d{3}\)\s*|\d{3}[-.\s])?\d{3}[-.]\d{4}(?![\d-])")
