"""The patient line, in plain code (specs/17 to 20). No AI runs here. Nothing in this file sends anything: phones.py does that, through
stand-ins, and only after last_check() says it's still true.

    danger(text)              the first thing asked about every message that comes in, before anything else is sorted
    pieces(text, asked)       what one message says, piece by piece, and whose desk each piece goes to
    say(kind, ...)            the words that can go out, from rules/messages.csv, in 160 letters or fewer
    may_go(words, way)        whether what it says may go that way (HH-615)
    last_check(entry, now)    asked right before anything leaves, and again for everything an outage held (HH-613)
    stages(events)            how far one message really got. Eleven stages, each with its own proof, and none proves the next (HH-596)
    wide(minutes, people)     one at a time, or side by side (HH-590)

The words nobody has approved stay marked that way. The word lists are short on purpose, so a nurse or an interpreter can read and correct them."""
import csv, functools, os, re, unicodedata
from datetime import datetime, timedelta
from .rules import library

NOT_YET = {f"ACT-{n}" for n in range(61, 72)}          # the eleven texting actions. None is approved for a real patient until each one has been looked at by itself (HH-621)
ALONE = {"ACT-69", "ACT-71", "ACT-72", "ACT-73", "ACT-74", "ACT-75", "ACT-76"}          # these run by themselves for made-up patients (answer 3). Every other one waits for a person's tap
LONGEST = 160
class NotApproved(Exception): pass

def table(name):
    with open(os.path.join(library.HERE, name), encoding="utf-8", newline="") as h: return list(csv.DictReader(h))

# ---- The words that go out

@functools.lru_cache
def approved_words():
    """Every message FAITH may use. A row that says somebody approved one of the eleven texting actions is refused, because nobody has."""
    out = {r["kind"]: r for r in table("messages.csv")}
    for r in out.values(): refuse_yes(r["action"], r["approved_by"])
    return out

def refuse_yes(action, who=None):
    """Turning on something nobody has evaluated is refused, whoever asks (HH-621)."""
    if who and action in NOT_YET | {"ACT-72", "ACT-73"}: raise NotApproved(f"{action} can't be marked approved. Its words and its limits haven't been looked at by a clinician, a lawyer and patients yet.")
    if action in ("patients change visits without limits", "clinical conversations by itself", "added professional authority"): raise NotApproved(f"Nobody has approved this: {action}.")

def say(kind, **fill):
    """The exact words. Every blank has to be filled, and it has to fit in one text."""
    r = approved_words()[kind]; t = r["words"].format_map(fill)
    if len(t) > LONGEST and fill.get("who") and " " in fill["who"]: t = r["words"].format_map({**fill, "who": fill["who"].split()[0]})
    return t

def letters(t):
    """How many texts it takes. Letters outside the phone company's basic set make each text hold 70."""
    basic = all(ch in "@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞÆæßÉ !\"#¤%&'()*+,-./0123456789:;<=>?¡ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà" for ch in t); one, more = (160, 153) if basic else (70, 67)
    return 1 if len(t) <= one else -(-len(t) // more)

# ---- Reading words people really type

def plain(t):
    t = unicodedata.normalize("NFD", str(t or "").replace("’", "'").replace("‘", "'").replace("đ", "d").replace("Đ", "D")); t = "".join(ch for ch in t if not unicodedata.combining(ch)).lower().replace("'", "")
    return " ".join(re.sub(r"(.)\1{2,}", r"\1\1", re.sub(r"[^\w\s$.%-]", " ", t)).split())
NOT_ = {"can": "cannot", "could": "couldnt", "will": "wont", "do": "dont", "does": "doesnt"}
def tokens(t): return re.findall(r"\$?\d+(?:\.\d+)?|[^\W\d_]+(?:-[^\W\d_]+)*", re.sub(r"\b(can|could|will|do|does) not\b", lambda m_: NOT_[m_[1]], plain(t)))

@functools.lru_cache
def real_words():
    with open(os.path.join(library.HERE, "english-words.txt"), encoding="utf-8") as h: return frozenset(h.read().split())
@functools.lru_cache(maxsize=60_000)
def near(said, word):
    """The same word, or that word with a slip or two in it. A short word has to be exact, because one letter makes it another word."""
    if said == word: return True
    n = len(word)
    if n < 5 or said[:1] != word[:1] and n < 7 or abs(len(said) - n) > 2: return False
    if (said, word) in OTHER_WORDS: return False
    if said in real_words(): long, short = (said, word) if len(said) > n else (word, said); return long.startswith(short) and long[len(short):] in ("s", "es", "d", "ed", "ing")          # "hear" is a word, so it's never a slip of "heart"
    a, b, most = said, word, 1 if n < 8 else 2; rows = [list(range(len(b) + 1))]
    for i, x in enumerate(a, 1):
        row = [i]
        for k, y in enumerate(b, 1):
            v = min(rows[-1][k] + 1, row[-1] + 1, rows[-1][k - 1] + (x != y))
            if i > 1 and k > 1 and x == b[k - 2] and a[i - 2] == y: v = min(v, rows[-2][k - 2] + 1)          # two letters the wrong way round is one slip
            row.append(v)
        rows.append(row)
    return rows[-1][-1] <= most
OTHER_WORDS = {tuple(l.split()) for l in ("chess chest", "heard heart", "hearth heart", "bread breath", "breast breath", "breed bleed", "blend bleed", "feeling feeding", "falling failing", "calling falling", "filling falling", "selling swelling", "smelling swelling", "spelling swelling", "dwelling swelling", "supplied supplies", "supplier supplies",
    "visor visit", "later later", "better better", "letter later", "stopped stopper", "though tough", "night night", "might night", "right night", "light night", "sight night", "eight night", "world would", "could would", "nurse purse", "moved loved", "change chance", "taking talking", "walking talking", "where there", "these there", "dying drying", "crying drying", "stroke strike", "broke broken")}

class NumberIn(tuple):
    """A step that's met by a number, like an oxygen reading between 60 and 87."""
    def __new__(cls, low, high): t = super().__new__(cls, (f"#{low}-{high}",)); t.low, t.high = low, high; return t
    def met(self, w): return w.replace(".", "", 1).isdigit() and self.low <= float(w) <= self.high
@functools.lru_cache
def patterns(name):
    """The rows of a word list, ready to look with: each is (row, steps), a step is a set of words, None is a short gap (...) and False a long one (......). #60-87 is any number between those two, # any number at all and $# any amount of money."""
    out = []
    for r in table(name):
        steps = [None if w == "..." else False if w == "......" else NumberIn(*map(int, w[1:].split("-"))) if re.match(r"#\d", w) else tuple(x if x in ("#", "$#") else plain(x) if x.isascii() or not re.search(r"[\u4e00-\u9fff]", x) else x for x in w.split("/")) for w in r["words"].replace("'", "").split()]
        out.append((r, steps))
    return out

@functools.lru_cache
def vocabulary(name): return frozenset(w for _, steps in patterns(name) for s in steps if s and not isinstance(s, NumberIn) for w in s)
@functools.lru_cache(maxsize=20_000)
def same_as(said, name):
    """Every word on a list that this word is, or is a slip of. Looked up once, so a long list costs a message almost nothing."""
    return frozenset(w for w in vocabulary(name) if near(said, w))

STOPS = {"no", "not", "without", "never", "denies", "isnt", "doesnt", "dont", "didnt", "wasnt", "arent", "havent", "hasnt", "nothing", "sin", "ningun", "ninguna", "nunca", "tampoco"}
FILL = {"any", "a", "an", "have", "having", "had", "has", "more", "the", "my", "real", "bad", "feeling", "been", "really", "much", "of", "is", "are", "was", "it", "in", "getting", "get", "feel", "tengo", "tiene", "tenido", "ha", "he", "de", "el", "la", "siento", "siente", "hay", "un", "una", "mas", "me", "le", "mucho", "mucha"}
def spans(words, steps, exact=False, name=None):
    """Every place these steps are in the words, as (start, end). exact: no slips allowed, for words the agency's own people wrote."""
    is_ = (lambda w, step: w in step or re.sub(r"[\d.]+", "#", w) in step) if exact else (lambda w, step: not same_as(w, name).isdisjoint(step)) if name else (lambda w, step: any(near(w, x) for x in step))
    def go(i, k):
        if k == len(steps): return i
        if steps[k] is None or steps[k] is False:
            for skip in range(0, 5 if steps[k] is None else 11):
                if i + skip > len(words) or any(w in STOPS for w in words[i:i + skip]): break
                if (e := go(i + skip, k + 1)) is not None: return e
            return None
        if isinstance(steps[k], NumberIn): return go(i + 1, k + 1) if i < len(words) and steps[k].met(words[i]) else None
        if i < len(words) and is_(words[i], steps[k]): return go(i + 1, k + 1)
        return None
    for i in range(len(words)):
        if (e := go(i, 0)) is not None: yield i, e

def governed(words, i, steps):
    """Whether somebody said no to it: 'no chest pain', 'I don't have any chest pain'. 'I'm not kidding, my chest hurts' isn't one."""
    if steps[0] and set(steps[0]) & STOPS: return False
    k = i - 1
    while k >= 0 and words[k] in FILL: k -= 1
    return k >= 0 and words[k] in STOPS

def finds(name, text, kinds=None, exact=False):
    """[(row, the words that matched)] for one stretch of text."""
    words = tokens(text); raw = str(text or ""); out = []; gone = set()
    for r, steps in patterns(name):
        if r["kind"] == "not":
            for i, e in spans(words, steps, name=name): gone |= set(range(i, e))
    kept = [w if i not in gone else "·" for i, w in enumerate(words)]
    for r, steps in patterns(name):
        if r["kind"] == "not" or kinds and r["kind"] not in kinds: continue
        if len(steps) == 1 and steps[0] and re.search(r"[\u4e00-\u9fff]", steps[0][0]):
            hit = next((w for w in steps[0] if w in raw), None)
            if hit: out.append((r, hit))
            continue
        hit = next(((i, e) for i, e in spans(kept, steps, exact, name) if not governed(words, i, steps)), None)
        if hit: out.append((r, " ".join(words[hit[0]:hit[1]])))
    return out

def danger(text):
    """Danger comes first, whatever the conversation was about (HH-581). It never says what's wrong with somebody. It says a person has to look now."""
    out = dict(emergency=[], worry=[], words=[]); whole = [text, *(c for c in clauses(text))]
    for part in whole:
        for r, hit in finds("danger-words.csv", part, ("emergency", "worry")):
            if r["name"] not in out[r["kind"]]: out[r["kind"]].append(r["name"]); out["words"].append(hit)
    return out

HUSH = {"hurt at home", "in danger at home"}
def hush(found): return bool(HUSH & {*found["emergency"], *found["worry"]})          # whoever holds the phone may be the one hurting them, so nothing that goes back may give away what they wrote (specs/17, specs/19)
CAREFUL = "Whoever answers this phone may be the one hurting them. Say you're calling about a visit until you know they're alone, ask only what a yes or a no can answer, and never leave a message about it."

# ---- What one message says, piece by piece

SPLIT = re.compile(r"(?<=[.!?;])\s+|\n+|,?\s+\bbut\b\s+|,\s+(?:and\s+|so\s+)?|\s+and\s+(?=(?:i|im|i'm|my|the|she|he|they|can|could|also|please|we|when|what|do|does|is|are|will|there)\b)|\s+(?:also|plus)\s+", re.I)
SMALL = set("a an and are at be but by for from i im in is it its me my of on or so that the this to too u ur was we were will with you your please thanks thank hi hello hey just also ok okay yes no not do does did have has had if as he she they her him his them our there here then than what when who how can could would should one up out all any day today tomorrow time".split())          # words that say nothing by themselves
def clauses(text): return [c.strip(" ,.;") for c in SPLIT.split(str(text or "")) if c and c.strip(" ,.;!?")]
def about_the_body(c, stuff=False):
    """Whether words nobody listed may be about how somebody feels. Praise and plain reports aren't, and neither is an order for bandages."""
    l = [r for r, _ in finds("danger-words.csv", c, ("body",))]; return bool(l) and not finds("danger-words.csv", c, ("soft",)) and not (stuff and len(l) < 2) and (stuff or any(r["name"] != "medicine by name" for r in l) or not finds("reply-words.csv", c))
FILLER = {"one more thing", "one other thing", "another thing", "just one more thing", "and one more thing", "oh and one more thing", "by the way", "btw", "quick question", "one question", "i have a question", "i have a quick question", "one more question", "una cosa mas", "otra cosa", "una pregunta"}          # how somebody leads up to the thing they say next
FIRST = ("death", "stop", "wrong number", "hospital")
GOES_ON = {"i", "im", "she", "he", "we", "they", "thanks", "thank", "please", "not", "that", "sorry", "dont", "cant", "it", "thats"}
WEAK = ("yes", "no", "fine", "thanks", "nothing new")          # these count only when they're all of what was said, or how it started

@functools.lru_cache
def means(): return {(r["asked"], plain(r["said"])): r for r in table("reply-means.csv")}
@functools.lru_cache
def desks(): return {r["kind"]: r for r in reversed(table("reply-words.csv"))}
EXTRA = {"agrees": ("Said yes to texts", None, None, "Everything the patient agreed to turns on"), "enough": ("Has enough supplies", None, None, "Nothing. It's kept"), "has it": ("Has the refill", None, None, "Nothing. It's kept"),
    "told to stop": ("Was told to stop a medicine", "Nurse", "reply-today", "The nurse on the case checks it against the list in the chart"), "none of these": ("None of those times work", "Scheduler", "reply-today", "The scheduler calls"),
    "a fall": ("A fall", "Nurse", "reply-now", "The nurse calls the same hour"), "worry": ("Something changed", "Nurse", "reply-now", "The nurse calls the same hour"), "emergency": ("Could be an emergency", "Nurse on call", None, "The words to call 911 go out and people are called at once"),
    "can't tell": ("A person has to read it", "Patient care manager", "reply-today", "A person reads it and answers"),
    "unread": ("FAITH can't read all of this", "Patient care manager", "reply-now", "A person reads it within the hour, day or night"), "body words": ("Could be about how they feel", "Nurse", "reply-now", "A nurse calls the same hour, and the words about calling 911 go back"),
    "goal": ("Has something to add about their goal", "Nurse", "reply-today", "The nurse talks it over with them. The plan stays as it is until then"), "update": ("Asks when their supplies are coming", "Supply clerk", "reply-today", "The supply desk looks it up and answers"), "explain": ("Wants something explained", "Nurse", "reply-today", "The nurse goes over it with them"), "money help": ("Asks about help with costs", "Billing lead", "reply-today", "The billing office calls. Money never goes in a text"),
    "record correction": ("Says something in the record is wrong", "Privacy officer", "reply-today", "The office looks at it with them. What was signed stays as it is"), "sharing": ("Wants somebody else to see their visits", "Scheduler", "reply-today", "The office checks with the patient and sets it up"), "reach me": ("How they'd like to be reached", "Scheduler", "reply-today", "The office arranges it and tells them")}          # from their own pages

WHOSE = {"SN": {"nurse", "nursing", "nurses", "rn"}, "PT": {"therapy", "therapist", "physical", "pt"}, "OT": {"occupational", "ot"}, "ST": {"speech"}, "AIDE": {"aide", "aid", "bath", "shower"}}
def meant(words):
    """Which kind of visit these words name, or None. 'Therapy' alone is the physical therapist unless they say otherwise."""
    t = set(tokens(words)); l = [d for d in ("OT", "ST", "PT", "SN", "AIDE") if t & WHOSE[d]]; return l[0] if l else None

def piece(kind, words, sure=True, **more):
    r = desks().get(kind); name, seat, limit, happens = (r["name"], r["seat"] or None, r["limit"] or None, r["what_happens"]) if r and kind not in EXTRA else EXTRA[kind]
    return dict(kind=kind, name=name, words=words.strip(), seat=seat, limit=limit, happens=happens, sure=sure, **more)

IF = re.compile(r"\b(but|only|unless|except|if|not|dont|cant|wont|better|rather|instead|before|after|until|till|long as|later|earlier|pero|solo|solamente|excepto|menos|antes|despues|mejor|no antes|si no)\b"); PLAIN_YES = re.compile(r"\b(not a (?:problem|worry)|no problem|dont worry|if i dont (?:answer|hear)[^.]*(?:come|knock|ring)\w*|see you[^.]*(?:later|before|after)|not bad)\b")
WHEN = re.compile(r"\b(\d{1,2}|am|pm|noon|lunch|breakfast|dinner|supper|almuerzo|morning|afternoon|evening|day|days|time|week|early|late|earlier|later|(?:mon|tues|wednes|thurs|fri|satur|sun)day|mon|tue|tues|wed|thu|thur|thurs|fri|sat|sun|lunes|martes|miercoles|jueves|viernes|sabado|domingo|manana|tarde|hora|dia)\b")
def with_a_condition(out):
    """A yes with a condition on it isn't a yes to the time that was offered. 'Yes but not before 10' asks for another time, and what can't be read that way goes to a person (HH-582)."""
    if not any(p["kind"] in ("yes", "agrees") for p in out): return out
    new = []
    for p in out:
        w = PLAIN_YES.sub(" ", plain(p["words"]))
        if p["kind"] not in ("yes", "agrees") or not IF.search(w): new.append(p); continue
        if not any(x["kind"] in ("another time", "cancel", "no visit") for x in out): new.append(piece("another time", p["words"], False, why="It's a yes with a condition on it") if WHEN.search(w) else piece("can't tell", p["words"], False, why="It's a yes with a condition on it"))
    return new

ABOUT_A_VISIT = ("yes", "another time", "cancel", "no visit", "no")
def named_in(words, visits):
    """Which of these visits the words name, by the kind of visit or by who's coming."""
    t = plain(words); out = {v["letter"] for v in visits if v["who"] and plain(v["who"]) in tokens(words)}
    for d, r in (("OT", r"occupational( therap\w*)?"), ("ST", r"speech( therap\w*)?"), ("PT", r"physical( therap\w*)?")):
        if re.search(r, t): out |= {v["letter"] for v in visits if v["discipline"] == d}; t = re.sub(r, " ", t)
    return out | {v["letter"] for v in visits if set(t.split()) & WHOSE.get(v["discipline"], set())}
def by_visit(text, parts, visits):
    """One message about several visits on one day, and an answer for each one by itself (HH-554). Each piece says which visits it's for. A visit nobody could match to an answer gets none, and a person reads the words."""
    for_ = lambda p, l: dict(p, visits=[dict(visit=v["visit"], version=v["version"]) for v in visits if v["letter"] in l]); every = {v["letter"] for v in visits}; keep = [p for p in parts if p["kind"] not in ABOUT_A_VISIT]; pick = next((p for p in parts if p.get("letters")), None)
    if pick: l = set(pick["letters"]) & every; return keep + ([for_(pick, l)] + ([for_(piece("yes", pick["words"], why="They named the ones that don't work, and not this one"), every - l)] if every - l else []) if l else [piece("can't tell", pick["words"], False, why="There's no visit with that letter")])
    groups = []; private = " ".join(p["words"] for p in parts if p["kind"] == "complaint")
    for c in [c for c in clauses(text) if not private or c not in private] or ([] if private else [text]):
        n = named_in(c, visits)
        if n or not groups or re.search(r"\b(others?|rest)\b", plain(c)): groups.append([n, [c]])
        else: groups[-1][1].append(c)
    out, unclear = [], []; said = set().union(*[n for n, _ in groups])
    for n, l in groups:
        w = ", ".join(l); ps = [p for p in pieces(w, "visit") if p["kind"] in ABOUT_A_VISIT]; p = next((p for p in ps if p["kind"] != "yes"), None) or next((p for p in ps if p["sure"]), None)
        if not p: unclear += [w] if n else []; continue
        if n: out.append(for_(dict(p, words=w), n))
        elif p["kind"] == "yes": out.append(for_(p, every - said))
        elif len(every) > 1: out.append(for_(dict(p, sure=False, why="It didn't say which visit"), ()))          # a person asks which one
    if unclear and not any(p["kind"] in ("unread", "body words", "can't tell") for p in keep): keep.append(piece("can't tell", ", ".join(unclear), False, why="It names a visit and doesn't plainly say yes or no to it"))
    return [p for p in keep if p["kind"] != "fine" or not out] + out

def apart(out, missed):
    """When somebody complains, whatever FAITH couldn't place goes with the complaint to whoever handles it, and never along with the gauze to the person it may be about (HH-562). Words nobody listed are still read within the hour."""
    c = next((p for p in out if p["kind"] == "complaint"), None); loose = []
    for p in out:
        led, own, glued = p.pop("led", ""), p.pop("own", None), p.pop("glued", [])
        if c and p["kind"] != "complaint" and own and (led or glued): p["words"] = own; loose += [x for x in (led.strip(", "), *glued) if x]
    if not c: return out
    loose += [p["words"] for p in out if p["kind"] in ("unread", "body words", "can't tell")]; c["words"] = ", ".join([c["words"]] + [x for x in dict.fromkeys(loose) if x not in c["words"]])
    if missed: c["limit"] = "reply-now"
    if any(about_the_body(x) for x in missed): c["body"] = True
    for p in out:          # "she hurt my arm when she pulled me up" isn't for the same nurse to call back about. The care manager is a nurse too, and has the same hour
        if p["seat"] == "Nurse" and p["kind"] != "emergency": p.update(seat="Patient care manager", apart=True, happens="The patient care manager looks at it, because there's a complaint in the same message")
    return [p for p in out if p["kind"] not in ("unread", "body words", "can't tell")]

def pieces(text, asked=None, times=()):
    """What a message says, with every yes that has a condition on it taken back out."""
    return with_a_condition(read(text, asked, times))
def read(text, asked=None, times=()):
    """What a message says. Danger is always first in the list, and nothing is dropped: what can't be read goes to a person (HH-582)."""
    t = str(text or "").strip(); short = plain(t); d = danger(t); out = []
    if short in ("stop", "stop all", "stopall", "unsubscribe", "quit", "end", "alto", "parar", "arret", "revoke", "opt out", "optout"): return [piece("stop", t)]
    if asked == "times" and re.fullmatch(r"[a-e]", short):
        n = ord(short) - 97; return [piece("yes", t, picked=n)] if n < len(times) else [piece("none of these", t)] if n == len(times) else [piece("can't tell", t, False, why="There's no time with that letter")]
    if asked == "visits" and re.fullmatch(r"(?:(?:not|no|all but|all except) )?[a-h](?:(?: and | or |[ ])[a-h])*", re.sub(r"\s*[,&+]\s*", " ", short)): return [piece("another time", t, letters=re.findall(r"\b[a-h]\b", re.sub(r"^(?:not|no|all but|all except) ", "", short)))]
    if not d["emergency"] and (asked, short) in means():
        m = means()[(asked, short)]; return [piece(m["means"], t)] if m["means"] else [piece("can't tell", t, False, why=m["note"])]
    if re.fullmatch(r"[^\w\s]+", t): return [piece("can't tell", t, False, why="A picture by itself can mean more than one thing" if not asked or asked in ("times", "refill", "anything-new") else "A thumbs up isn't a plain yes")]
    if short in ("fine", "alright", "whatever", "k", "?", "hi", "hello"): return [piece("can't tell", t, False, why="It could mean more than one thing")]
    before = ""; missed = []
    for c in [c for c in clauses(t) if plain(c) not in FILLER] or clauses(t) or [t]:
        m = means().get((asked, plain(c)))
        if m and m["means"]: out.append(piece(m["means"], before + c, led=before, own=c)); before = ""; continue
        x = danger(c); words = tokens(c); got = []
        if x["emergency"]: got.append(piece("emergency", c, about=x["emergency"]))
        elif x["worry"]: got.append(piece("worry", c, about=x["worry"]))
        hits = list(dict.fromkeys(r["kind"] for r, _ in finds("reply-words.csv", c))); strong = [h for h in hits if h not in WEAK]
        if "no visit" in strong: strong = [h for h in strong if h not in ("cancel", "another time")]          # a no is never filed as a schedule change
        if "explain" in strong: strong = [h for h in strong if h not in ("supplies", "another time")]          # "when do I change the dressing" isn't an order for dressings
        if "supplies" in strong or "refill" in strong: strong = [h for h in strong if h != "another time"]
        if x["worry"] or x["emergency"]: also = [h for h in strong if h == "new medicine"]; got[0]["also"] = also; strong = [h for h in strong if h in ("hospital", "death", "stop")]          # one trouble, told once, to one nurse
        got += [piece(h, c) for h in strong]
        if got and not x["worry"] and not x["emergency"] and not set(strong) & {"death", "hospital"} and about_the_body(c, bool(set(strong) & {"refill", "supplies", "equipment", "bill", "explain"})): missed.append(c)          # "I gave her ten times the insulin" is also a medicine question, and that can't wait for one
        lead = next((h for h in ("yes", "no", "thanks", "nothing new", "fine") if h in hits), None)
        if lead and not strong and not x["emergency"] and not x["worry"]:
            r = next(r for r, _ in finds("reply-words.csv", c) if r["kind"] == lead); first = words and any(near(words[0], plain(w)) for w in r["words"].split()[0].split("/"))
            if len(words) <= (2 if lead == "no" else 4) or first and (lead == "yes" or lead == "no" and words[1] in GOES_ON): got.append(piece(lead, c, lead != "fine"))
        if got:
            for p in got: p["own"] = c
            got[0]["words"] = before + got[0]["words"]; got[0]["led"] = before; before = ""; out += got
        else:
            if len([w for w in words if w not in SMALL and not w[0].isdigit()]) > 1 or about_the_body(c): missed.append(c)
            if out and out[-1]["kind"] not in ("thanks",): out[-1]["words"] += f", {c}"; out[-1].setdefault("glued", []).append(c)          # the rest of the same thought
            else: before += f"{c}, "          # it belongs with whatever comes next
    if before and not missed: out.append(piece("can't tell", before.strip(", "), False, why="Nothing on the lists fits these words"))
    if missed and not d["emergency"] and not any(p["kind"] in ("worry", "a fall") for p in out):          # somebody may be hurt in words nobody thought to list, so a person looks now and not by the end of the day
        body = any(about_the_body(c) for c in missed); w = before.strip(", ") or ", ".join(missed); out.append(piece("body words" if body else "unread", w, False, why="Nothing on the lists fits these words" + (", and they may be about how somebody feels" if body else "")))
    if d["emergency"] and not any(p["kind"] == "emergency" for p in out): out.insert(0, piece("emergency", t, about=d["emergency"]))          # danger that only shows when the whole message is read together
    seen, kept, out = set(), [], apart(out, missed)
    for p in out:
        if p["kind"] in seen and p["kind"] not in ("can't tell",): prev = next(q for q in kept if q["kind"] == p["kind"]); prev["words"] += "" if p["words"] in prev["words"] else f", {p['words']}"; prev.setdefault("about", []) if "about" in p else None; prev["about"] = list(dict.fromkeys(prev.get("about", []) + p["about"])) if "about" in p else prev.get("about"); continue
        seen.add(p["kind"]); kept.append(p)
    if len(kept) > 1: kept = [p for p in kept if p["kind"] not in ("thanks",)] or kept
    order = ("emergency", "death", "stop", "wrong number", "hospital", "worry", "a fall", "body words", "unread"); return sorted(kept, key=lambda p: order.index(p["kind"]) if p["kind"] in order else 9)

# ---- What may go which way (HH-615)

WAYS = {"text": "An ordinary text", "link": "A secure link", "voice": "A person's voice"}
@functools.lru_cache
def medicine_names():
    with open(os.path.join(library.HERE, "medicine-words.csv"), encoding="utf-8", newline="") as h: r = list(csv.DictReader(h))
    k = "words" if "words" in r[0] else list(r[0])[0]; return {plain(w) for x in r for w in re.split(r"[/;,]", x[k]) if len(w.strip()) > 4 and " " not in w.strip()}
def carries(words, more=()):
    """What kinds of private information are in these words."""
    out = {r["kind"]: r for r, _ in finds("message-info.csv", words, exact=True)}; t = set(tokens(words)); names = medicine_names() | {plain(m).split()[0] for m in more if m}
    if t & names: out.setdefault("medicine", next(r for r in table("message-info.csv") if r["kind"] == "medicine"))
    return list(out.values())
def may_go(words, way="text", asked_for=False, medicines=()):
    """(yes or no, what it is, why, the way it should go instead)."""
    for r in sorted(carries(words, medicines), key=lambda r: ("never", "no").index(r[way]) if r[way] in ("never", "no") else 5):
        rule = r[way]
        if rule == "yes" or rule.startswith("if they asked") and asked_for or way == "voice": continue
        return False, r["name"], r["why"], "link" if way == "text" and r["link"] in ("yes",) else "voice"
    return True, None, None, None

# ---- Right before it goes

GONE = ("Died", "Discharged", "Declined", "Not admitted")
STATE = {"ended": ("Ended", "The patient isn't ours any more, or they died", "red"), "wrong number": ("Wrong number", "This number may be somebody else's now", "red"), "stopped": ("Stopped", "The patient stopped the texts", "red"), "paused": ("Paused", "The patient is in the hospital", "warn"),
    "on": ("On", "The patient said yes to texts", "mint"), "asked": ("Asked", "Waiting for a yes", "cyan"), "not asked": ("Not asked", "Nobody has asked the patient about texts", "")}
def contact_state(status, mine, texting, moved, away):
    """Where one patient's texts stand. The strongest reason not to text wins, whatever else is true."""
    mine = mine or {}; status = str(status or "")
    if status.startswith(GONE) or mine.get("state") == "ended": return "ended"
    if moved and not mine.get("confirmed_at") or mine.get("state") == "wrong number": return "wrong number"
    if mine.get("state") == "stopped" or not mine.get("state") and texting == "Asked to stop": return "stopped"
    if away: return "paused"
    return mine["state"] if mine.get("state") not in (None, "paused") else "on" if texting == "Yes" else "not asked"
def ways(state, kind, language, interpreter):
    """How this patient can be asked, best first. Nobody is asked in a way they can't use (HH-548)."""
    if state in ("ended",): return []
    call = "A call with an interpreter" if interpreter or language != "English" else "A call"
    return ([] if state != "on" or kind == "Landline" or interpreter or language != "English" else ["A text"]) + ([] if state == "wrong number" else [call])
def at(v): return v if isinstance(v, datetime) else datetime.fromisoformat(str(v)) if v else None
def last_check(e, now, f):
    """Asked in the second before anything leaves, and for each message an outage held. e: what's going. f: how things stand now.
    Returns (what to do, why): go, drop, change or a person."""
    emergency = e.get("group") == "Emergency"
    if e.get("worth_until") and now >= at(e["worth_until"]): return ("person", "It's too old to send, and somebody has to make sure the patient isn't still waiting") if e["kind"] in ("late", "changed") else ("drop", "It stopped being worth sending")
    if f.get("status", "").startswith("Died"): return "drop", "The patient died"
    if f.get("state") == "wrong number": return "person", "This number may be somebody else's now"
    if emergency: return "go", "The emergency words don't wait for anything"
    if f.get("status", "").startswith(GONE[1:]) and e["kind"] != "stopped": return "drop", "The patient isn't ours any more"
    if f.get("hospital") and e["kind"] not in ("stopped",): return "drop", "The patient is in the hospital"
    if e.get("group") == "Routine" and e["kind"] != "sign-up" and f.get("state") != "on" and e.get("way") == "text": return "drop", {"stopped": "The patient stopped the texts", "asked": "The patient hasn't said yes to texts yet", "paused": "Texts are paused"}.get(f.get("state"), "The patient hasn't been asked about texts")
    if e.get("group") == "Answer" and f.get("state") == "stopped" and e.get("way") == "text": return "person", "The patient stopped the texts, so somebody calls"
    if e.get("visit") and "version" in e:
        v = f.get("visit") or {}
        if v.get("status") in ("done",): return "drop", "The visit already happened"
        if v.get("status") not in ("scheduled", None): return "drop", "The visit isn't on any more"
        if e["kind"] == "late" and v.get("there"): return "drop", "They're already there"
        if v.get("version") != e["version"]: return "change", "The visit changed after this was written"
        if f.get("answered"): return "drop", "They already answered about this visit"
    if e.get("visits"):          # one message about a day's visits is only as good as every one of them
        l = f.get("visits") or []
        if l and all(v["status"] == "done" or v["answered"] for v in l): return "drop", "They already answered about these visits"
        if len(l) != len(e["visits"]) or any(v["status"] != "scheduled" or v["version"] != x["version"] or v["answered"] for v, x in zip(l, e["visits"])): return "change", "One of those visits changed after this was written"
    if e["kind"] == "times" and f.get("times_gone"): return "change", "One of those times isn't open any more"
    if e["kind"] == "supplies" and f.get("on_the_way"): return "drop", "The supplies are already on their way"
    if e["kind"] == "supplies-coming" and f.get("ships") and f["ships"] != e.get("about_day"): return "change", "The day they ship moved"
    if e["kind"] == "refill" and e.get("medicine") and f.get("medicines") is not None and e["medicine"] not in f["medicines"]: return "drop", "The medicine isn't on the list any more"
    if e.get("asks") and not f.get("covered", True): return "hold", "It asks for an answer, and nobody is there to read one"
    if e.get("asks") and e.get("group") == "Routine" and f.get("waiting_on"): return "hold", "FAITH is still waiting for an answer to the question before it"
    if e.get("group") == "Routine" and f.get("started_today") and e["kind"] != "sign-up" and not e.get("today"): return "hold", "FAITH already started one conversation with this patient today"
    return "go", None

# ---- How far one message really got (HH-596)

@functools.lru_cache
def ladder():
    with open(os.path.join(library.HERE, "message-stages.csv"), encoding="utf-8", newline="") as h: return list(csv.DictReader(h))
def stages(events):
    """The eleven stages in order. Each has its own proof or it's blank. A later one never fills in an earlier one, and an earlier one never promises a later one."""
    by = {}
    for e in sorted(events, key=lambda e: str(e.get("happened_at"))):
        if e.get("proof") and e["proof"] != "none": by.setdefault(e["stage"], e)
    return [dict(r, got=by.get(r["stage"])) for r in ladder() if r["kind"] == "Stage"]
def roads(events): return [dict(next(r for r in ladder() if r["stage"] == e["stage"]), got=e) for e in events if any(r["stage"] == e["stage"] and r["kind"] != "Stage" for r in ladder())]

# ---- Finding a person (specs/19)

EACH = 10          # minutes one person gets before the next is worth trying
def wide(left, people):
    """One at a time only while there'd still be time if every one of them failed."""
    return "side by side" if left is None or left <= 0 or people * EACH > left else "one at a time"

RING = 60          # seconds a phone rings
ORDER = [("nurse", 0), ("backup", 0), ("manager", 40), ("top", 80)]          # who starts ringing, and how many seconds after the message came in. Each one starts before the last stops
def ringing(first, now, route, answers):
    """Who's being called at this moment, who said no or didn't answer, and who has it. route: {seat: person}. answers: {person: dict(did, at)}."""
    past = (at(now) - at(first)).total_seconds(); has = next((p for p, a in sorted(answers.items(), key=lambda x: str(x[1]["at"])) if a["did"] == "has it"), None); out = []
    for seat, start in ORDER:
        p = route.get(seat)
        if not p or any(o["person"] == p for o in out): continue
        a = answers.get(p); state = "has it" if p == has else "told it's handled" if has else a["did"] if a else "not yet" if past < start else "ringing" if past < start + RING else "didn't answer"
        out.append(dict(seat=seat, person=p, starts=start, state=state, at=a and a["at"]))
    return out, has

PROOFS = {"crew": "The patient says a crew is with them", "there": "Someone who's there says so", "dispatch": "Dispatch confirmed it to a person", "hospital": "The hospital has them"}
def help_has(answers):
    """Only four things count as knowing help is there (HH-587). 'OK' isn't one, and neither is 'I called'."""
    return next((dict(a, says=PROOFS[a["proof"]]) for a in answers if a.get("proof") in PROOFS), None)

# ---- Yes, to which version of the visit (HH-551, 552)

FACTS = ("staff_id", "date", "planned_start", "planned_end", "visit_type", "address")
def versions(parts):
    """Each version of one visit, oldest first: when it began, and the five facts it stands for. parts: [(when, body)]."""
    now, out = {}, []
    for when, b in parts:
        if not any(k in b for k in FACTS): continue
        new = {**now, **{k: b[k] for k in FACTS if k in b}}
        if {k: new.get(k) for k in FACTS} != {k: now.get(k) for k in FACTS} or not out:
            if out and not out[-1]["date"]: out[-1].update(at=when, **{k: new.get(k) for k in FACTS})          # the address was on file before the visit was
            else: out.append(dict(n=len(out) + 1, at=when, **{k: new.get(k) for k in FACTS}))
        now = new
    return out

def window(v): return (v.get("planned_start") or v.get("start"), v.get("planned_end") or v.get("end"))
def still_good(old, new, asked_for=None):
    """Whether a yes to one version covers another (PRP-25). Returns (yes, ask again or no; what changed; who has it next)."""
    if not old or not new: return "no", "Nobody can say which visit it was for", "Scheduler"
    if old["visit_type"] != new["visit_type"]: return "no", "It's another kind of visit", "Scheduler"
    if (old.get("address") or None) != (new.get("address") or None): return "ask again", "The address changed", "Patient care manager"
    if old["date"] != new["date"]: return "ask again", "The day changed", "Scheduler"
    a, b = window(old), window(new)
    if a[0] and b[0] and not (a[0] <= b[0] and (not b[1] or not a[1] or b[1] <= a[1])): return "ask again", "The time moved outside the one that was agreed", "Scheduler"
    if not a[0] and b[0]: return "ask again", "It has a time now, and nobody has asked about it", "Scheduler"
    if old["staff_id"] != new["staff_id"]: return ("ask again", "Someone else is coming, and this patient asked for a certain person", "Patient care manager") if asked_for and asked_for == old["staff_id"] else ("tell", "Someone else is coming, and the patient has to hear who before anyone goes", "Patient care manager")
    return "yes", None, None

def confirmed(yeses, versions_, chart):
    """All three sides, on the version that stands now. chart: whether the schedule could be read back and shows it."""
    now = versions_[-1] if versions_ else None; sides = {}
    for side in ("patient", "clinician"):
        l = [y for y in yeses if side == ("clinician" if y["side"] == "clinician" else "patient")]; y = l[-1] if l else None
        if not y: sides[side] = None; continue
        old = next((v for v in versions_ if v["n"] == y["version"]), None); good = still_good(old, now) if y["said"] == "yes" else ("no", None, None)
        if side == "clinician" and old and now and old["staff_id"] != now["staff_id"]: good = ("no", "It was somebody else's visit then", "Scheduler")
        if side == "patient" and y.get("may") == "no": good = ("no", "Whoever answered isn't allowed to speak for the patient", "Nurse")
        sides[side] = dict(y, good=good[0], why=good[1], next=good[2])
    sides["schedule"] = dict(good="yes") if chart else None
    return all(sides[s] and sides[s]["good"] in ("yes",) for s in ("patient", "clinician", "schedule")), sides

# ---- Following something to its end

def answered(recipe, orders):
    """When what closes an item is the doctor's answer, the order the doctor gave is that answer."""
    return [dict(key=k, test="The doctor's answer", result=o["text"], date=o["taken"], in_chart_at=(o.get("nurse_signed") or {}).get("at") or o["taken"], ordered_by=o["prescriber"], signed=o.get("signed")) for k, o in orders if o] if recipe["closes"].startswith("The doctor") else []
def spotted(text):
    """The kinds of trouble these words name, with the words themselves. It's a word list, not a diagnosis."""
    out = {}; text = re.sub(r"\b(fell|fall|falling)\s+(through|behind|asleep|apart|short of)\b", " ", str(text or ""), flags=re.I)
    for part in clauses(text):
        for r, hit in finds("problems.csv", part, exact=True): out.setdefault(r["kind"], next((x.strip().rstrip(".") for x in re.split(r"(?<=[.!?])\s+|\n", str(text)) if part.strip() in x), part.strip()))
    return out
