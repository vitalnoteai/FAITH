"""The ways a writer says that something happened, that it didn't, and when (HH-714).

Nurses, therapists, coders and billers type the outside cases, so one thing comes in many wordings. One rule covers all of them: words are taken only when
they're written in a way that's listed here. Each way is used up as it's found. When what's left over still talks about the same thing, or has a no or a later
beside a yes, the line goes back to the writer with wordings that work. A line that's read wrong in silence is the worst that can happen, because FAITH is then graded on a case nobody wrote."""
import re
from collections import Counter
from datetime import date
from faith.engine import grouper, visits
from faith.reading import packet

class Wrong(ValueError):
    """What's wrong with a case, in words a writer can act on."""
q = lambda t: f"\u201c{t}\u201d"
def short(t, n=60): t = re.sub(r"(?<=\w\w)\.$", "", " ".join(t.split()).strip(" ,;:-")); return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "\u2026"
def nice(v): return f"{date.fromisoformat(v):%b} {int(v[8:])}, {v[:4]}"
def tidy(t): return t.translate({0x2019: "'", 0x2018: "'", 0x201c: '"', 0x201d: '"', 0x2010: "-", 0x2011: "-", 0x2013: "-", 0x2014: "-", 0x2212: "-", 0xa0: " ", 0x202f: " "})

# ---- Days

MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}; MON = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?"
DAY = rf"(?<![\d/.-])(?:\d{{4}}-\d\d?-\d\d?|\d\d?/\d\d?/(?:\d{{4}}|\d\d)|{MON} \d\d?(?:st|nd|rd|th)?,? \d{{4}})(?![\d/-]|\.\d)"; ISO = r"\d{4}-\d\d-\d\d"
WEEKDAY = r"(?:mon|tue|tues|wed|weds|thu|thur|thurs|fri|sat|sun)(?:day|sday|nesday|rsday|urday)?\.?"
def a_day(v):
    v = " ".join(v.split()).removesuffix(" 00:00:00").removesuffix(" 0:00"); m = re.fullmatch(r"(\d{4})-(\d\d?)-(\d\d?)", v); u = re.fullmatch(r"(\d\d?)/(\d\d?)/(\d{4}|\d\d)", v); w = re.fullmatch(rf"({MON}) (\d\d?)(?:st|nd|rd|th)?,? (\d{{4}})", v, re.I)
    try: d = date(*map(int, m.groups())) if m else date(int(u[3]) + (2000 if len(u[3]) == 2 else 0), int(u[1]), int(u[2])) if u else date(int(w[3]), MONTHS[w[1][:3].lower()], int(w[2]))
    except (ValueError, TypeError): raise Wrong(f"{q(v[:40])} isn't a day. Write it like 2026-06-16")
    if not 1900 <= d.year < 2099: raise Wrong(f"{q(v)} is too far off to be a day in a case")
    return d.isoformat()
def iso(t, soft=False):
    """The same words with every day in them written one way, so what follows only has one kind of day to look for. soft: a page's own words can hold numbers that only look like a day."""
    def one(m):
        try: return a_day(m[0])
        except Wrong:
            if soft: return m[0]
            raise
    return re.sub(DAY, one, t, flags=re.I)
def days_in(t, soft=False): return re.findall(ISO, iso(t, soft))
TILL = r" ?(?:to|through|thru|until|till|-) ?"
def spread(t):
    """A first day that borrows its year from the last one: "5/27 to 6/1/2026", "June 2 to June 30, 2026" and "June 2-30, 2026". Nobody could mean another year."""
    def slashes(m): a, b, mid, c, d, y = m.groups(); y = int(y) + (2000 if len(y) == 2 else 0); return f"{a}/{b}/{y - ((int(a), int(b)) > (int(c), int(d)))}{mid}{c}/{d}/{y}"
    def months(m): a, b, mid, c, d, y = m.groups(); c = c or a; y = int(y); k = lambda n: MONTHS[n[:3].lower()]; return f"{a} {b}, {y - ((k(a), int(b)) > (k(c), int(d)))}{mid}{c} {d}, {y}"
    t = re.sub(rf"((?<![\d/.-])(?:\d\d?/\d\d?/(?:\d{{4}}|\d\d)|\d{{4}}-\d\d-\d\d))-(?=\d\d?/\d\d?/\d\d|\d{{4}}-\d\d-\d\d)", r"\1 to ", t)          # 6/2/2026-7/31/2026, with nothing between
    t = re.sub(rf"(?<![\d/.-])(\d\d?)/(\d\d?)({TILL})(\d\d?)/(\d\d?)/(\d{{4}}|\d\d)(?![\d/-])", slashes, t, flags=re.I)
    return re.sub(rf"\b({MON}) (\d\d?)({TILL})(?:({MON}) )?(\d\d?),? (\d{{4}})(?!\d)", months, t, flags=re.I)
ODD = re.compile(rf"(?<![\d/.-])(?:0?[1-9]|1[0-2])[/-](?:0?[1-9]|[12]\d|3[01])(?![\d/%-])|\b{MON} \d\d?\b(?!,? \d{{4}})|\b{WEEKDAY}(?![\w'])|\b(?:yesterday|tomorrow|last (?:week|month|night)|the day (?:before|after)|(?:the )?(?:next|following|previous) (?:day|week|month|morning)|(?:\d+|one|two|three|a few|several) (?:days?|weeks?) (?:later|after|before|ago))\b", re.I)          # a day only the writer could name

# ---- A line's words, used up as they're understood

NT = r"(?:has|have|had|was|were|is|are|did|does|do|wo|ca|would|could|should)n't"
NO_WORD = re.compile(r"\b(?:not|never|no|none|nobody|neither|nor|without|cannot|unable|unsent|unsigned|fail(?:s|ed)?|refus\w+|declin\w+|deni\w+|reject\w*)\b|n't\b", re.I)
LATER = re.compile(r"\b(?:will|shall|should|would|could|(?-i:may)|might|must|going to|about to|to be|ready|due|until|till|before|unless|if|when|once|pending|await\w*|wait\w*|expect\w*|plan(?:s|ned|ning)? (?:to|for)|hop(?:e|es|ing)|soon|later|needs?|try|tries|tried|trying|ask(?:s|ed|ing)?|request\w*|supposed|almost|nearly|maybe|probably|not sure|unsure|unclear|unknown|\?)(?=\W|$)", re.I)
END = re.compile(r"(?<!\bDr)(?<!\bMr)(?<!\bMrs)(?<!\bMs)(?<!\bSt)(?<!\bvs)(?<!\bNo)(?<!\b[A-Z])[.;!](?=\s|$)|\?(?=\s|$)|\n")
FINE = re.compile(r"\b(?:no (?:changes?|edits?|corrections?|questions?|issues?|problems?|errors?|concerns?)|without (?:any )?(?:changes?|edits?|corrections?)|will follow(?: (?:the patient|this patient|her|him))?|on time)\b", re.I)          # a no or a later that changes nothing
class Words:
    """What's left of a line as each part of it is understood. What nobody took is asked about, or said back."""
    def __init__(x, t, soft=False): x.t = iso(spread(tidy(t)), soft); x.left = FINE.sub(lambda m: "~" * len(m[0]), x.t); x.cuts = [0, *(m.end() for m in END.finditer(x.t)), len(x.t)]
    def take(x, *ways):
        """Uses up every place one of these ways is found. The first way listed has first say. Gives the places back in the order they were written."""
        out = []
        for w in ways:
            if l := list(w.finditer(x.left)): x.left = w.sub(lambda m: "~" * len(m[0]), x.left); out += l
        return sorted(out, key=lambda m: m.start())
    def sentence(x, i): return next((a, b) for a, b in zip(x.cuts, x.cuts[1:]) if a <= i < b or b == x.cuts[-1])
    def near(x, m, n=70):
        """What nobody took from the same sentence, close by."""
        a, b = x.sentence(m.start()); return x.left[max(a, m.start() - n):m.start()] + " ~ " + x.left[m.end():max(min(b, m.end() + n), m.end())]
    def beside(x, m):
        """What nobody took from the same few words, between the commas."""
        a, b = x.sentence(m.start()); before, after = re.split(r"[,(]", x.left[a:m.start()])[-1], re.split(r"[,)]", x.left[m.end():max(b, m.end())])[0]; return re.sub(r"\b(?:it|the|this|she|he|they|was|were|is|has|have|had|been|be|and|but|then|also|order|plan|claim|notice|of|care)\b|[\W_]", " ", f"{before} {after}", flags=re.I).strip()
    def said(x, m): a, b = x.sentence(m.start()); return q(short(x.t[a:b].strip(" .;\n"), 90))
    def bit(x, m): return q(short(x.t[m.start():m.end()]))          # the writer's own words, since what was already used up is blotted out
    def rest(x, mind):
        """What nobody took and looks like it matters, in the sentence it's in."""
        out = []
        for a, b in zip(x.cuts, x.cuts[1:]):
            if l := list(dict.fromkeys(nice(m[0]) if re.fullmatch(ISO, m[0]) else m[0] for m in mind.finditer(x.left[a:b]))): out.append(f"{' and '.join(l)} in {q(short(x.t[a:b].strip(' .;' + chr(10))))}")
        return list(dict.fromkeys(out))
MIND = re.compile(rf"{ISO}|(?<![\d/.-])(?:0?[1-9]|1[0-2])/(?:0?[1-9]|[12]\d|3[01])(?![\d/%-]| ?(?:strength|tab|pill|cup))|\b{MON} \d\d?\b|\bwithin (?:\d+|one|two|three|five) (?:hours?|days?)\b", re.I)          # a day FAITH was given and did nothing with
def rx(*ways): return [re.compile(w, re.I) for w in ways]
ON = rf"(?:[ ,:(-]*(?:on|dated|date|and dated|this)?[ :]*(?P<day>{ISO})\)?)"; ASOF = rf"(?:,? (?:as of|on|by|since) (?:today|now|{ISO}))?"
DR = r"(?:dr\.? ?[a-z][\w'-]+(?: (?!sign|and|on|has|had|by|did|was|is|refus|declin|elect|return|never|finally|then|will|for|to\b|as\b)[a-z][\w'-]+)?|(?:(?:the|her|his|their|our|an?) )?(?:(?:ordering|attending|primary care|primary|family|following|referring|certifying|patient's) )?(?:doctors?|physicians?|provider|practitioner|pcp|(?-i:MD|DO|NP|PA|PA-C|CNP)|md|np|cardiologist|surgeon|hospitalist|specialist|medical director)(?:'s)?(?: office)?|(?:the |his |her |their )?office|[a-z][\w'-]+ [a-z][\w'-]+, ?(?-i:MD|DO|NP|PA|PA-C|CNP|M\.D\.|D\.O\.))"
STAFF = r"(?:(?:the|her|his|their|our|an?|admitting|visiting|field|case) )*(?:rn|r\.n\.|nurse|lpn|lvn|pt|pta|ot|cota|st|slp|msw|therapist|clinician|case manager|clinical manager|manager|supervisor|director of nursing|don|patient|client|family|daughter|son|wife|husband|spouse|caregiver)(?:'s)?"
def later_than(v, asof, what):
    if v and v > asof: raise Wrong(f"It says {what} on {nice(v)}, and FAITH looks on {nice(asof)}. Leave out what hasn't happened yet, or change one of the days")
    return v
def opening(t, n): return " ".join(END.split(tidy(t))[0].split())[:n]          # the first sentence, and Dr. doesn't end one
def odd(t): m = ODD.search(t); return m and m[0]
def unsure(x, m, about, how, bit=None):
    """The one way a line goes back: the writer's own words, what FAITH can't tell from them, and what to write."""
    w = bit or odd(x.near(m)); return Wrong(f"FAITH can't tell from {x.said(m)} {about}" + (f". {q(w)} isn't a whole day" if w and ODD.search(w) else "") + f". Write {how}")

# ---- Sent, and signed

IT = r"(?: (?:it|this|them|off|the (?:orders?|plan of care|plan|poc|485|cert(?:ification)?|recert(?:ification)?|claim|bill|notice|noa|form)))?"
BACK = r"(?:,? (?:and |then )*(?:dated(?: it)?|returned(?: it)?|sent(?: it)? back|faxed(?: it)? back|received back|came back|back))*"; SIGNED = r"(?:(?:electronically |digitally |e-?)?signed)"
NOT_SIGNING = rx(rf"vital signs?|signs? (?:and|&|or) symptoms|signs? of\b|warning signs?|s/s\b", rf"(?:(?:{STAFF} )?(?:has |have )?(?:signed|refused to sign|did(?:n't| not) sign) )?(?:(?:the|a|her|his|all|admission) )*(?:consents?|releases?|polst|molst|dnr|agreements?)(?: (?:forms?|was|were|is|are|signed|not|on file))*{ON}?")
SIGN_UNTIL = rx(rf"(?:not|never|{NT})(?: yet| been)* signed{IT}(?: by (?P<who>{DR}))? (?:until|till){ON}")
SIGN_NO = rx(rf"(?:(?P<who>{DR}) )?(?:sent|returned|faxed|mailed|gave)(?: it| them)? back (?:unsigned|not signed|without (?:a |his |her )?signature){ASOF}", rf"(?:(?P<who>{DR}|{STAFF}) (?:has |have |had |is |was |still |also )*)?(?:still |yet )?(?:not|never)(?: yet| been| ever)* signed{IT}(?: yet| back| at first| off)*(?: by (?P<who2>{DR}|{STAFF}))?{ASOF}",
    rf"(?:(?P<who>{DR}|{STAFF}) (?:still )?)?{NT}(?: yet| been| ever| still)* sign(?:ed)?{IT}(?: yet| at first)*(?: by (?P<who2>{DR}|{STAFF}))?{ASOF}", rf"(?:nobody|no one|no doctor)(?: has| had| ever)* signed{IT}(?: yet)?{ASOF}",
    rf"(?:(?P<who>{DR}|{STAFF}) (?:has |had |still )*)?(?:refus(?:ed|es|ing) to|declin(?:ed|es) to|unable to|would not|will not|cannot|can't) sign{IT}{ASOF}", rf"(?:still )?(?:wait(?:s|ing|ed)?|await(?:s|ing)?|pending|out)(?: (?:for|on))? (?:(?!until|then)[\w'.]+ ){{0,4}}(?:signature|sign)\b{IT}(?: back| yet)*{ASOF}",
    rf"(?:no|without(?: an?| the| any)?|missing(?: an?| the)?|lacks(?: an?| the)?|(?:still )?needs(?: an?| the)?) (?:(?:{DR}) )?signature(?: yet| on (?:it|file|the (?:orders?|plan of care|plan|485)))*{ASOF}",
    rf"signature(?: (?:page|line|box|block|is|was|came|still|returned|left|remains|back))* (?:blank|missing|empty|unsigned|pending|not (?:there|on file|back|obtained|received)(?: yet)?){ASOF}", rf"(?:came back |returned |still |remains |it's |is |was )*unsigned{ASOF}", r"(?:signed|signature) ?[:?] ?(?:no|none|not yet|pending|blank|missing|_+)(?!\w)")
SIGN_YES = rx(rf"(?P<who>{DR}|{STAFF})(?: has| had| finally| then| later| also| both)*(?: {SIGNED}){IT}{BACK}{ON}", rf"(?:was |were |is |has been |been |finally )*{SIGNED}{IT}{BACK}(?:,? by (?P<who>{DR}|{STAFF}))?{BACK}{ON}(?:,? by (?P<who2>{DR}|{STAFF}))?",
    rf"(?:^|[.;\n]) ?(?:on )?(?P<day>{ISO})[,:]? (?:it was |was )?(?:(?P<who>{DR}|{STAFF}) )?{SIGNED}{IT}(?: by (?P<who2>{DR}|{STAFF}))?", rf"/s/ ?(?:[a-z][\w.'-]* ?){{0,4}},?{ON}", rf"(?:(?P<who>{DR}|{STAFF})(?:'s)? )?(?:e-?)?signature(?: (?:dated|date|obtained|is dated))?{ON}")
SIGN_LEFT = re.compile(r"\b(?:e-?)?sign(?:ed|ing|ature|atures)\b|\b(?:to|will|can|must|should|may) sign\b|\bunsigned\b|/s/|\bauthenticated\b", re.I); BAD_HAND = re.compile(r"\b(?:wrong|another|different|other|illegible|stamp\w*|undated|not dated|no date|without a date|someone else|somebody else|covering|expired)\b", re.I)
SIGN_HOW = f"{q('Signed 2026-06-05')} or {q('Not signed')}"
def by(m): g = m.groupdict(); return g.get("who") or g.get("who2") or ""
def staff_only(m): return bool(by(m)) and re.fullmatch(STAFF, by(m).strip(), re.I) is not None and not re.fullmatch(DR, by(m).strip(), re.I)
def signature(x, asof, about="whether the doctor signed it, and on what day"):
    """The day the doctor signed, None when the words say nobody did or say nothing, and what was put aside. Only the doctor's signature counts, so a nurse's own is said back and left out."""
    yes = [(m, 0) for m in x.take(*SIGN_UNTIL)]; no = x.take(*SIGN_NO); yes += [(m, 1) for m in x.take(*SIGN_YES)]; put_by = [f"{by(m).strip()} signed {nice(m['day'])}, and only the doctor's signature counts" for m, _ in yes if staff_only(m)]; yes = [m for m, _ in yes if not staff_only(m)]; no = [m for m in no if not staff_only(m)]
    if m := SIGN_LEFT.search(x.left): raise unsure(x, m, about, SIGN_HOW)
    for m in yes:
        t = x.near(m)
        if BAD_HAND.search(t) or re.search(r"~ ?,? by \w", t): raise Wrong(f"FAITH can't tell from {x.said(m)} whether that signature counts. Write {SIGN_HOW}, and put the rest on a line of its own, like {q('Coordination note')}")
        if NO_WORD.search(t) or LATER.search(t) or odd(t): raise unsure(x, m, about, SIGN_HOW)
    for m in no:
        if re.search(r"\b(?:until|till|before|later|finally|eventually)\b", x.near(m), re.I): raise unsure(x, m, about, SIGN_HOW)
    if yes and no and max(m.start() for m in no) > min(m.start() for m in yes): raise unsure(x, no[-1], about, SIGN_HOW)          # not signed, and then signed, is one story. The other way round is two
    if len({m["day"] for m in yes}) > 1: raise Wrong(f"It has two days somebody signed, {' and '.join(nice(v) for v in dict.fromkeys(m['day'] for m in yes))}. Keep the doctor's, like {q('Signed ' + yes[-1]['day'])}")
    return later_than(yes[0]["day"] if yes else None, asof, "it was signed"), bool(no), put_by

VERBS = dict(order=r"sent|faxed|e-?mailed|mailed|submitted|transmitted|routed|(?:hand-?)?delivered", claim=r"sent|submitted|transmitted|billed|filed|e-?filed|faxed|mailed", notice=r"sent|submitted|transmitted|filed|e-?filed|faxed|mailed")
DO = r"(?:send|go out|go|submit|transmit|bill|fax|mail|file|release|drop)"; TO = rf"(?:,? (?:to|with|for) (?:{DR}(?:'s)?(?: signature| review)?|medicare|medicaid|cms|the (?:mac|clearinghouse|state|insurance(?: company)?|plan|payer)|(?:(?:his|her|their|the|an?) )?(?:signature|review|payment)))"
BY = r"(?: (?:by|via|through|over|on|using|in) (?:the |a |our )?(?:secure )?(?:fax|mail|e-?mail|portal|courier|hand|dde|clearinghouse|ehr|computer))"
def sending(kind):
    """The ways to say an order, a claim or a notice went, and the ways to say it didn't."""
    v = VERBS[kind]; went = "" if kind == "order" else rf"|went(?= ?(?:$|[.;,\n]|out|in\b|to (?:medicare|the|cms)|on|{ISO}))"
    late = rx(rf"(?:not|never|{NT})(?: yet| been| got)* (?:{v})(?: out)?{TO}*{BY}? (?:until|till){ON}"); it = r"(?: (?:it|this|out|over|off|in|electronically|late|first|the (?:orders?|plan of care|plan|poc|485|claim|bill|notice|noa)))*"
    no = rx(rf"(?:still |yet )?(?:not|never)(?: yet| been| gotten| got| ever| even)* (?:{v}|gone(?: out)?){it}(?: yet)?{TO}*{ASOF}", rf"{NT}(?: yet| been| gotten| got| ever| even)* (?:{v}|gone(?: out)?|{DO})\b{it}(?: yet)?{TO}*{ASOF}", rf"(?:nobody|no one)(?: has| had| ever)* (?:{v}|send){it}{TO}*{ASOF}", rf"\bunsent{ASOF}",
        rf"(?:still |is |it's |was )*(?:(?:waiting|waits|ready|has yet|have yet|yet) (?:to|for|on)|(?:we |i |you )?needs? to) (?:be )?(?:{v}|{DO})\b(?: out| yet)*{TO}*", rf"\b(?:{v}) ?[:?] ?(?:no|not yet)\b", rf"\bnot (?:yet )?out{TO}*(?: yet)?", rf"\b(?:still )?in (?:the )?drafts?\b")
    yes = rx(rf"(?:\bit |\bthey )?(?:\b(?:was|were|has been|been|is|got|both|first) )*\b(?:re-?)?(?:{v}{went})\b(?!(?: it| them)? back){it}(?:{TO}|{BY}|,? (?:the same day|same day|that same day|that day|today|again))*(?:{ON})?(?:{TO}|{BY}| late| on time|,? \d+ days? (?:late|early))*")
    return late, no, yes
def both(t):
    """"Sent and signed 2026-06-13" is one day for both."""
    v = VERBS["order"]; t = re.sub(rf"\b({v}) (?:and|&|/|,) (?:then )?signed (?:on )?({ISO})", r"\1 \2. Signed \2", t, flags=re.I); return re.sub(rf"\bsigned (?:and|&|/|,) (?:then )?({v})(?! back) (?:on )?({ISO})", r"Signed \2. \1 \2", t, flags=re.I)
SENDING = {k: sending(k) for k in VERBS}; CAME_BACK = rx(rf"(?:,? (?:and|then) )?(?:it )?(?:sent|faxed|mailed|came|returned) back(?! to| for)(?: signed)?{ON}")
def ways_forgot(kind): return rx(rf"\b(?:\w+ )?(?:forgot|failed|neglected) to (?:{VERBS[kind]}|{DO})\b(?: (?:it|this|out|in|the (?:claim|bill|notice|order|noa)))*{ASOF}")
def ways_sent(x, kind): late, no, yes = SENDING[kind]; ups = x.take(*late); no = x.take(*no, *ways_forgot(kind)); return ups + x.take(*yes), no
def sent(x, kind, d, asof, about, how, got=None):
    """The day it went, False when the words say it didn't, and None when they don't say. A yes with no day is the day of the line. got: the ways already found, when another part of the line had to be found between."""
    ups, no = got or ways_sent(x, kind)
    for m in ups:
        t = x.near(m)
        if NO_WORD.search(t) or LATER.search(t) or odd(t) or not m["day"] and x.beside(m): raise unsure(x, m, about, how)
    for m in no:
        if re.search(r"\b(?:until|till|before|later|finally|eventually|but|then)\b", x.near(m), re.I): raise unsure(x, m, about, how)
    if m := re.search(rf"\b(?:{VERBS[kind]}|unsent)\b(?!(?: it| them)? back)" + (rf"|\b(?:send|fax|e-?mail|mail|submit|transmit|route|deliver)(?:s|ing)? (?:it|this|them|out|over|the (?:order|plan|poc|485)|for (?:a )?signature|to (?:be signed|{DR}))\b" if kind == "order" else ""), x.left, re.I): raise unsure(x, m, about, how)
    if ups and no and max(m.start() for m in no) > min(m.start() for m in ups): raise unsure(x, no[-1], about, how)
    days = sorted(m["day"] or d for m in ups)
    return later_than(days[0], asof, "it was sent") if days else False if no else None

# ---- How often each service comes. The reading of services is FAITH's own, so what's written here is only put into words that reading is sure of

NUM = {w: n for n, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())} | {"once": 1, "twice": 2, "a": 1, "an": 1, "thirty": 30, "forty": 40}
def number(v): return int(v) if v.isdigit() else NUM[v.lower()]
N = r"(?:\d{1,2}|once|twice|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)"; X = r"(?: ?(?:x|times?|visits?|days))?"; WEEK = r"(?: ?/ ?| per | a | each | every | )(?:week|wk)\b\.?"; FOR = rf"(?:,? ?(?:for|x|times) ?(?:the (?:first|next|last) |another )?({N}) ?(?:more |full )?(weeks?|wks?|days?)\b)?"
SHORT = re.compile(r"\b(\d{1,2}) ?w(?:k|ks)? ?(\d{1,2})\b", re.I); LONG = re.compile(rf"\b(?:({N}){X}(?:{WEEK}| ?weekly\b)|weekly\b|(?:every|each|q\.?) ?(?:week|wk)\b){FOR}", re.I); DAILY = re.compile(rf"\b(?:once )?(?:a day|daily|every day|each day|qd|per day)\b{FOR}", re.I)
SPAN = re.compile(rf"\b{N} ?(?:to|-|or) ?{N}{X}(?:{WEEK}| ?weekly\b)|\b\d ?(?:-|to) ?\d ?w ?\d{{1,2}}\b", re.I); ANY = rf"(?:{N}{X}(?:{WEEK}| ?weekly)|weekly|daily|\d{{1,2}} ?w ?\d{{1,2}})(?:,? ?(?:for|x) ?{N} ?(?:weeks?|wks?|days?))?"
WAS = re.compile(rf"\bfrom {ANY}(?=,? to\b)|(?:\b(?:was|were|had been|previously|instead of|rather than|no longer|used to be) ){ANY}(?:,? (?:and )?(?:is |it's )?now\b)?", re.I)          # what it used to be isn't what's ordered now
CANT = re.compile(rf"\b(?:every other|every (?:second|third|\d+|two|three|four)|q ?\d+|bi-?) ?-?(?:weeks?|wks?|weekly|days?|months?|monthly|w|d|mo)\b|\bq\.?o\.?d\b|\b{N} (?:more )?(?:visits?|times) (?:over|in|within|during|for|across) (?:the (?:next|first) )?{N} ?(?:weeks?|wks?|months?)\b|\b(?:monthly|every month|once a month|{N}{X} ?(?:/|per|a|each) ?month)\b", re.I)
PLAIN = re.compile(r"\d[\d,.]* ?(?:mg|mcg|ml|meq|units?|iu|g|gm|%|tabs?|tablets?|caps?|capsules?|puffs?|drops?|liters?|l)\b[^,;]*|\b(?:weigh\w*|exercis\w*|walk\w*|ambulat\w*|check\w*|tak(?:e|es|ing)|log\w*|blood sugars?|glucose|inr|labs?|cbc|bmp|pt/inr|call\w*|shower\w*|leg lifts)(?: [\w']+){0,5} (?:daily|every day|a day|per day|weekly|(?:once|twice|\d+x?|\d+ times|two times|three times) (?:a|per|each) (?:day|week)|every week)|\bdaily (?:weights?|weigh-?ins?|walk\w*|exercis\w*|logs?|checks?|blood sugars?|glucose|calls?)", re.I)          # how often the patient does something, and no visit
def often(t):
    """[{discipline, visits a week, weeks}] and what was put aside. Every how often in the words is taken for a service or asked about, and none is dropped."""
    out, aside, seen = [], [], {}; how = f"{q('Skilled nursing 1 a week for 8 weeks')}"; t = tidy(t)
    for s in re.split(r"(?<=[A-Za-z0-9)])[.](?=\s|$)|\n", re.sub(rf";(?=,? ?(?:(?:and|then) )*(?:{N}\b|\d+ ?w ?\d|weekly|daily))", ",", t)):
        for s in s.split(";"):
            who, off = (packet.services(s)[0], packet.services(s)[1]); z = PLAIN.sub(lambda m: " ", s)
            if m := WAS.search(z): aside.append(q(short(m[0]))); z = WAS.sub(" ", z)
            if not who:
                if off and (LONG.search(z) or SHORT.search(z) or re.search(r"\b(?:hold|stop|discontinu\w*|d/?c)\b", z, re.I)): aside.append(f"{q(short(s))}, because FAITH can't take in a service that stops or waits")
                elif re.search(r"\b(?:hold|stop|discontinu\w*|d/?c)\b", z, re.I) and re.search(r"\b(?:PT|OT|ST|SN|therapy|nursing|aide|HHA|MSW)\b", z): aside.append(f"{q(short(s))}, because FAITH can't take in a service that stops or waits")
                elif m := SHORT.search(z) or LONG.search(z) or (DAILY.search(z) if re.search(r"\bvisits?\b", z, re.I) else None): raise Wrong(f"It says how often in {q(short(s))} and FAITH can't tell which service. Write it like {how}")
                continue
            if re.search(r"\b(?:stop|discontinu\w*|d/?c)\b", z, re.I) and len(who) == 1 and not SHORT.search(z) and not LONG.search(z): aside.append(f"{q(short(s))}, because FAITH can't take in a service that stops or waits"); continue
            if m := SPAN.search(z): raise Wrong(f"{q(short(m[0]))} is more than one number. Write the one that has to be met, like {how}")
            if m := CANT.search(z): raise Wrong(f"FAITH counts visits by the week, and {q(short(m[0]))} doesn't come to a number for each week. Write each stretch like {how}, or leave how often out of this case")
            says = []
            def put(n, weeks, unit, words):
                if n == 0: raise Wrong(f"{q(short(words))} comes to no visits. Leave it out, or write it like {how}")
                if not weeks: raise Wrong(f"It says how often in {q(short(s))} and not for how many weeks. Write it like {how}")
                k = number(weeks)
                if unit.lower().startswith("d"): raise Wrong(f"{q(short(words))} counts days. Write the weeks, like {how}")
                says.append((n, k)); return f" {n} a week for {k} weeks "
            def daily(m):
                if not m[1]: raise Wrong(f"It says how often in {q(short(s))} and not for how long. Write it like {q('Skilled nursing daily for 5 days')}")
                k = number(m[1])
                if not m[2].lower().startswith("d"): return put(7, m[1], m[2], m[0])
                if k > 7 and k % 7: raise Wrong(f"{q(short(m[0]))} isn't a number of whole weeks. Write each week, like {q('Skilled nursing 7 a week for 1 week, then 3 a week for 1 week')}")
                says.append((7, k // 7) if k >= 7 else (k, 1)); return f" {says[-1][0]} a week for {says[-1][1]} weeks "          # daily for 5 days is five visits in one week
            z = DAILY.sub(daily, z); z = SHORT.sub(lambda m: put(int(m[1]), m[2], "w", m[0]), z); done = re.compile(r" \d+ a week for \d+ weeks ")
            z = "".join(p if done.fullmatch(p) else LONG.sub(lambda m: put(number(m[1]) if m[1] else 1, m[2], m[3] or "", m[0]), p) for p in re.split(r"( \d+ a week for \d+ weeks )", z))
            got = packet.services(z)[0]; mine = [(x["discipline"], o["visits_a_week"], o["weeks"]) for x in got for o in x["often"]]; left = Counter(says) - Counter((n, k) for _, n, k in mine)
            if left: raise Wrong(f"FAITH can't tell which service each number in {q(short(s, 90))} goes with. Write the service first, like {how}, and put each service on its own line or after a semicolon")
            for who_, n, k in mine:
                if seen.setdefault(who_, s) is not s: raise Wrong(f"{NAMES[who_]} has how often in two places. Put all of it in one, like {q(NAMES[who_] + ' 2 a week for 2 weeks, then 1 a week for 6 weeks')}")
                out.append(dict(discipline=who_, visits_a_week=n, weeks=k))
            for x in got:
                if not x["often"] and x["discipline"] not in {o["discipline"] for o in out}: aside.append(f"{NAMES[x['discipline']].lower()}, because it doesn't say how often")
    if m := re.search(r"\b(?:prn|as[- ]needed)\b(?: visits?)?(?: ?x ?\d+| for [\w ]+)?|\b\d+ (?:prn|as[- ]needed)(?: visits?)?", t, re.I): aside.append(f"{q(short(m[0]))}, because an as-needed visit isn't counted ahead")
    have = {o["discipline"] for o in out}; return out, [a for a in dict.fromkeys(aside) if not any(a.startswith(NAMES[h].lower() + ",") for h in have)]
NAMES = {"SN": "Skilled nursing", "PT": "Physical therapy", "OT": "Occupational therapy", "ST": "Speech therapy", "AIDE": "Home health aide", "MSW": "Social work"}

# ---- Diagnosis codes. Medicare's own list says what's a code, so a vitamin and a bone in the back aren't

CODE = re.compile(r"(?<![\w.-])([A-Za-z]\d[0-9ABab](?:\.[0-9A-Za-z]{1,4})?)(?![\w-]|\.\w)"); BARE = re.compile(r"(?<![\w.-])([A-Z]\d[0-9AB][0-9A-Z]{1,4})(?![\w-])"); NOT_CODES = re.compile(r"(?:B12|B6|A1C|T1[0-2]|L[1-5]|D10|D50|K10|H20|O2)\b", re.I)
def codes(t):
    """[{code, words}] and what looked like a code and wasn't one. The words are the ones after a code, up to the next one."""
    out, aside = [], []; t = tidy(t); hits = []
    for m in CODE.finditer(t):
        c = m[1].upper(); known = grouper.bare(c) in grouper._codes()
        if "." in c or known and c[:1] == m[1][:1]: hits.append((m, c, known))
        elif NOT_CODES.fullmatch(c): aside.append(f"{q(m[1])}, which isn't a diagnosis code")
        elif m[1][:1].isupper(): raise Wrong(f"{q(m[1])} looks like a diagnosis code and isn't a whole one. Write all of it, like {q('I50.9 Heart failure')}, or write it another way if it isn't a diagnosis")
    for m in BARE.finditer(t):
        if m[1] in grouper._codes() and len(m[1]) > 3: raise Wrong(f"{q(m[1])} looks like a diagnosis code with its dot left out. Write it like {q(m[1][:3] + '.' + m[1][3:])}")
    for i, (m, c, known) in enumerate(hits):
        words = re.sub(r"[\s,;]*\(?\b\d{1,2}[.)]\s*$", "", t[m.end():hits[i + 1][0].start() if i + 1 < len(hits) else len(t)]); words = re.split(r"[;\n]|\.(?=\s|$)", words)[0]; words = re.sub(r"[\s,;:(-]+(?:and|with|secondary|primary|dx|diagnos[ie]s)?[\s:]*$", "", words.strip(" .,;:-)")).strip(" .,;:-("); out.append(dict(code=c, words=words))
        if not known: aside.append(f"{c} isn't a code Medicare knows, and FAITH takes it as it's written")
    if not out and (m := re.search(r"\b(?:diagnos[ie]s|dx)\b[^.;\n]*", t, re.I)): aside.append(f"{q(short(m[0]))}, because it has no diagnosis code")
    return out, aside

# ---- Function scores

SCORES = {"eating": r"eating", "oral hygiene": r"oral hygiene", "toileting hygiene": r"toileting hygiene", "roll left right": r"roll(?:ing)? left(?: and | & | to | or |/| )right", "lying to sitting": r"lying to sitting(?: on (?:the )?(?:side|edge) of (?:the )?bed)?", "sit to stand": r"sit to stand", "chair transfer": r"(?:chair(?:/bed)?(?:[- ]to[- ](?:bed|chair)(?:/chair)?)? transfers?|bed[- ]to[- ]chair transfers?|bed/chair transfers?)",
    "toilet transfer": r"toilet transfers?", "walk 10 feet": r"walk(?:ing)? 10 ?(?:feet|ft)\.?", "walk 50 feet": r"walk(?:ing)? 50 ?(?:feet|ft)\.?(?: with (?:two|2) turns)?"}
UNITS = r"(?! ?(?:%|percent|times\b|x\b|meals?\b|snacks?\b|reps?\b|repetitions?\b|sets?\b|feet\b|ft\b|minutes?\b|mins?\b|days?\b|hours?\b|weeks?\b|seconds?\b|a day\b|steps?\b|people\b|persons?\b|person\b|of\b|out of\b))"
def scores(t):
    """All ten function scores, or None when the words only talk about eating and walking. Some of ten, a number that isn't 1 to 6, or two numbers for one of them is a line to fix. None is ever dropped."""
    got, bad, t = {}, {}, tidy(t); says = r" ?(?:score|is|was|of|at|=|:|-)*[ (=:-]*"
    for n, w in SCORES.items():
        for m in re.finditer(rf"\b{w}(?![\w/])(?P<mid>{says})(?P<v>\d[\w./-]*|[xX]\d+|(?:one|two|three|four|five|six)\b)", t, re.I):
            v = m["v"].rstrip("./-"); after = t[m.start("v") + len(v):]
            if re.match(r"[xX]\d", v) or not re.match(UNITS, after, re.I) or re.fullmatch(r"\d+(?:x|ft|min)", v, re.I) or not m["mid"].strip(" ") and re.fullmatch(r"\d{3,}\w*", v): continue          # three meals, twice, 50 percent
            if re.fullmatch(r"0?[1-6]", v) and not re.match(r" ?(?:to|or|/|-) ?\d", after): got.setdefault(n, set()).add(int(v))
            else: bad[n] = short(m[0])
    head = re.search(r"\b(?:function(?:al)? (?:scores?|abilit\w+)|section gg|gg (?:scores?|codes?|items?))\b[^.\n]*\d", t, re.I); how = f"Write all ten with 1 to 6, like {q('eating 5, oral hygiene 5')}"
    if not got and not bad:
        if head: raise Wrong(f"FAITH can't read the function scores in {q(short(head[0]))}. {how}, and name each one the way the guide does")
        return None
    if bad: n, w = next(iter(bad.items())); raise Wrong(f"{q(w)} isn't a score FAITH can read. {how}. If one wasn't tried, leave the scores out and say so in the note")
    if two := next((n for n, v in got.items() if len(v) > 1), None): raise Wrong(f"The function scores have two numbers for {two}. Keep the one from this visit")
    if len(got) < len(SCORES): raise Wrong("The function scores leave out " + ", ".join(n for n in SCORES if n not in got) + f". {how}. If one wasn't tried, leave the scores out and say so in the note")
    if m := re.search(r"\bgoals?\b[^.\n]{0,20}\b0?[1-6]\b", t[head.start() if head else 0:], re.I): raise Wrong(f"The scores have a goal beside them, {q(short(m[0]))}. Keep only what the patient did at this visit")
    return {n.replace(" ", "_"): next(iter(got[n])) for n in SCORES}
def with_scores(t, sc):
    """The note with the ten scores on a line the way the app writes them, when they were typed another way. FAITH reads a therapist's scores out of the note, and it only looks for its own way."""
    return t if not sc or {k: v[0] for k, v in visits.numbered(t).items()} == sc else f"{t}\nFunction scores: " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in sc.items()) + "."

# ---- The patient story

def years(story):
    """How old the patient is: 78 years old, a 78-year-old, aged 78, she's 78, 78 F. A number that counts something else isn't an age, and two ages is a question."""
    t = tidy(story); y = r"(?:years?|yrs?)"; got = []
    for p in (rf"\b(\d{{1,3}})[- ]*(?:{y}[- .]*(?:old|of age)|y\.? ?/?o\b|y/o)", r"\bage[ds]?:? (?:of )?(\d{1,3})\b(?! ?(?:%|percent))", r"\b(\d{2,3}) ?(?:F|M|female|male|woman|man)\b", r"(?:\b(?:she|he|patient|pt|husband|wife|daughter|son|mother|father|mrs?\.? \w+|ms\.? \w+)(?:'s| is| was|,)|^\W*|(?<=\. )an?|^an?) (\d{2,3})(?= *(?:$|[.,;)]|and\b|with\b|who\b|now\b|lives?\b|home\b|had\b|has\b))", r"^\W*(\d{2,3})(?= *(?:$|[.,;)]))", r"\bturned (\d{2,3})\b"):
        got += [int(m[1]) for m in re.finditer(p, t, re.I) if 0 < int(m[1]) < 116]
    if not (got := list(dict.fromkeys(got))): raise Wrong(f"The patient story has to say how old the patient is, in numbers, like {q('78 years old')}")
    if len(got) > 1: raise Wrong(f"The patient story has more than one age, {' and '.join(map(str, got[:3]))}, and FAITH can't tell which is the patient's. Keep only the patient's")
    return got[0]
PAYER = {"PAY-1": "Traditional Medicare", "PAY-2": "Medicare Advantage", "PAY-6": "Medicaid"}
PLANS = r"(?:humana|aetna|cigna|united ?healthcare|uhc|united|aarp|anthem|elevance|blue cross(?: blue shield)?|bcbs|blue shield|kaiser(?: permanente)?|wellcare|well care|devoted(?: health)?|clover(?: health)?|molina|centene|scan health(?: plan)?|healthspring|health ?net|highmark|alignment|oscar|ambetter|optum|careplus|tricare|cash|commercial|private insurance)"
OVER = r"(?:supplement(?:al)?|medigap|medi-gap|secondary|part d|drug|prescription|pharmacy|dental|gap)"
PAYS = [(re.compile(p, re.I), k) for p, k in ((rf"\b(?:{PLANS} )?(?:medicare[- ](?:advantage|replacement|managed care|part c|hmo|ppo|pffs|snp|d-?snp)(?:[ /-]*(?:hmo|ppo|snp|plan))*|managed medicare|(?:hmo|ppo)[- ]medicare)(?: (?:plan )?(?:through|with|from|by|via) {PLANS})?", "PAY-2"), (rf"\bmedicare(?: plan)?,? ?\(?(?:is |an? )*(?:hmo|ppo)\b(?: (?:through|with|from|by|via) {PLANS})?", "PAY-2"), (rf"\b{PLANS}(?:'s)? medicare(?: plan)?(?! supplement| and\b| second)|\bmedicare(?: plan)? (?:through|from|by|via|with) (?:an? )?{PLANS}\b(?! ?{OVER})", "PAY-2"),
    (r"\b(?:traditional|original|straight|regular|fee[- ]for[- ]service|ffs) medicare\b(?: ffs)?", "PAY-1"), (r"\b(?:managed medicaid|medicaid(?: hmo| managed care)?)\b", "PAY-6"), (r"(?:\badvantage\b|\bmedicare part c\b)(?: plan)?", "PAY-2"), (r"\bmedicare\b(?:,? (?:parts? )?a(?:,| and| &|/)? ?b\b)?(?: ffs)?", "PAY-1"))]
NOT_HERS = r"\b(?:not|no|never|without|isn't|doesn't have|used to have|lost|losing|applied for|applying for|waiting (?:on|for)|dropped|doesn't|denied|had)\b(?: \w+){0,2} ?$"; ALSO = r"[ ,(]*(?:(?:is|as|comes|pays|an?|her|his|the|to pay|insurance) )*(?:second\b|2nd\b|secondary|backup|pending|appl(?:ied|ication)|ended|lapsed|expired|denied|in case)"
def who_pays(story):
    """The one that pays first. One they said the patient doesn't have, or that pays second, isn't it, and two left over is a question for the writer. A plan's name after Medicare means an Advantage plan."""
    t = tidy(story); left, first = {}, []; how = f"Say which one is second, like {q('Medicare, with Medicaid second')}"
    for p, k in PAYS:
        for m in list(p.finditer(t)):
            before, after = t[max(0, m.start() - 40):m.start()].lower(), t[m.end():m.end() + 40].lower(); t = t[:m.start()] + "~" * len(m[0]) + t[m.end():]
            if re.search(NOT_HERS, before) or re.match(ALSO, after) or re.search(r"\b(?:second|secondary)(?: payer| insurance)?(?: is)?[:,]? ?$", before): continue
            if re.match(r"[ ,(]*(?:(?:is|as|pays|the) )*(?:first\b|1st\b|primary)", after) or re.search(r"\b(?:first|primary)(?: payer| insurance)?(?: is)?[:,]? ?$", before): first.append(k)
            left.setdefault(k, m[0])
    if len(set(first)) == 1: return first[0]
    if not left:
        if m := re.search(rf"\b{PLANS}\b", t, re.I): raise Wrong(f"The exam takes Medicare, Medicare Advantage and Medicaid as the one that pays first, and the patient story says {m[0]}. Write {q('Medicare Advantage')} if it's one of those plans")
        raise Wrong("The patient story has to say who pays: Medicare, Medicare Advantage or Medicaid")
    if len(left) > 1: raise Wrong(f"The patient story names {' and '.join(left.values())}. {how}")
    if (m := re.search(rf"\b{PLANS}\b(?!(?: \w+)? ?{OVER})", t, re.I)) or (m := re.search(r"\b(?:HMO|PPO)\b", t)):
        if "PAY-2" not in left and not re.search(rf"{OVER}(?: \w+){{0,3}} ?$", t[:m.start()], re.I) and not re.search(NOT_HERS, t[:m.start()].lower()): raise Wrong(f"The patient story names {next(iter(left.values()))} and {m[0]}. If it's an Advantage plan, write {q('Medicare Advantage')}. If it pays second, say so, like {q('Medicare, with a ' + m[0] + ' supplement')}")
    return next(iter(left))
def she_or_he(story):
    """F or M, by the first word about the patient. His wife is about him."""
    m = re.search(r"\b(?:(she|her|woman|female|lady|mrs|ms|widow|F)|(he|his|him|man|male|gentleman|mr|widower|M))\b", re.sub(r"\b[fm]\b", " ", tidy(story)), re.I); return "F" if not m or m[1] else "M"

# ---- What a coverage check, an approval, a claim, a notice and a hospital stay say

RANGE = rx(rf"(?:\b(?:for|from|dates?|period|service|covers?|covering|of|dos|billing|good|valid|between|effective)[ :]+)*(?P<a>{ISO}) ?(?:to|through|thru|until|till|and|-) ?(?P<z>{ISO})", rf"\b(?:first(?: day)?|starts?|begins?|start date|effective)[ :]*(?P<a>{ISO})[,;.]? (?:and )?(?:last(?: day)?|ends?|end date|expires)[ :]*(?P<z>{ISO})")
def first_last(x, what):
    l = x.take(*RANGE); two = list(dict.fromkeys((m["a"], m["z"]) for m in l)); how = f"like {q('2026-06-02 to 2026-07-01')}"
    if len(two) > 1: raise Wrong(f"{what} has more than one first and last day. Put each on a line of its own, {how}")
    if not two: raise Wrong(f"{what} has to say its first and last day, {how}")
    (a, z), = two
    if z < a: raise Wrong(f"{what} ends on {z}, before it begins on {a}")
    return a, z
AGENCY_ = r"(?:(?:an?other|other|different|second|previous|prior|old|last|former) (?:home (?:health|care) )?(?:agency|hha|provider|company))"
NO_MORE = r"(?:inactive|not (?:\w+ )?active|not (?:currently |yet )?(?:covered|eligible|in effect|effective|enrolled)|no longer (?:active|covered|eligible|enrolled)|isn't (?:active|covered|eligible)|wasn't (?:active|covered|eligible)|ineligible|no (?:active )?coverage|ended|lapsed|terminated|termed|terminates|expired|cancel+ed|dropped|disenrolled)"
def coverage(t, d, pay):
    """What a coverage check found: (active, another agency has the case, hospice, who pays instead, what was put aside)."""
    x = Words(t); how = f"{q('Active. No other agency and no hospice')}, {q('Not active')}, {q('Another agency has her open')} or {q('On hospice')}"; asks = lambda m, w: Wrong(f"FAITH can't tell from {x.said(m)} {w}. Write {how}")
    if not x.t.strip(" ."): raise Wrong(f"A coverage check has to say what it found. Write {how}")
    x.take(*rx(r"\bnobody else (?:has|is in)[^.;\n]*", r"\bno (?:medicare advantage|advantage|ma|hmo|ppo|managed care)(?: (?:plan|coverage|enrollment))?\b"))
    both_no = x.take(*rx(rf"\b(?:no|not (?:on|with|in))(?: \w+)? (?:hospice|{AGENCY_})(?: (?:episode|case|open))*(?:,| or| and| nor)+ (?:no |not (?:on|with|in) )?(?:an? )?(?:hospice|{AGENCY_})(?: (?:episode|case|open))*")); agency_no = x.take(*rx(rf"\b(?:no|not (?:currently |now )?(?:open )?(?:with|to|at)|isn't (?:open )?with|never with|without) (?:an? )?{AGENCY_}(?: (?:episode|case|open|involved|on file))*", rf"\bno (?:other )?(?:open )?(?:home health |hha? |agency )?(?:episodes?|cases?)(?: (?:is |are )?(?:open|active|on file))?(?: (?:with|at) (?:an? )?{AGENCY_})?", rf"\b{AGENCY_} ?[:?] ?(?:no|none)\b", rf"\b(?:discharged|released|closed)(?: \w+)?(?: from| by| with| at)* (?:an? |the |her |his )?{AGENCY_}{ON}?", rf"\b(?:an? |the |her |his )?{AGENCY_}(?:'s)?(?: (?:has|had|is|was|her|him|case|episode))* (?:closed|discharged|ended|released)(?: (?:her|him|the case|it))?{ON}?", rf"\bopen with us\b"))
    agency = x.take(*rx(rf"\b(?:still |currently |now |has |is |an? |already )*(?:open|active)(?: (?:home health |hha? )?(?:episode|case|care))? (?:with|at|to|by|under) (?:an? |the |her |his )?{AGENCY_}(?: open)?{ON}?", rf"\b(?:an? |the |her |his )?{AGENCY_} (?:still |currently |already )*(?:has|is seeing|sees|is treating)(?: (?:her|him|them|the case|the patient|it|an? (?:episode|case)))*(?: (?:still )?(?:open|active|on service))?{ON}?", rf"\b(?:they|{AGENCY_}) (?:still )?(?:haven't|hasn't|have not|has not|never) (?:discharged|closed|released)(?: (?:her|him|them|it|the case))?(?: yet)?", rf"\b{AGENCY_} ?[:?] ?yes\b", rf"\b(?:open|on service)(?: (?:home health |hha? )?(?:episode|case))? with (?-i:[A-Z])[\w' ]+?(?:home health|home care|health|care|hha)\b", rf"\b(?:still |currently )?on service with (?:an? )?{AGENCY_}"))
    hospice_no = x.take(*rx(r"\b(?:no|not (?:currently |now |enrolled |open |active )?(?:on|in|with|under|to)|not|isn't (?:on|in)|never (?:on|in|elected)|off|without)(?: an?)?(?: active| open| current)? hospice(?: (?:election|benefit|episode|on file|care))*", r"\bhospice(?: (?:benefit|election|care))? ?[:?] ?(?:no|none)\b", rf"\bhospice(?: (?:benefit|election|care|was|has been|is))* (?:revoked|ended|stopped|discharged|cancel+ed|closed|terminated){ON}?", rf"\b(?:revoked|ended|left|stopped|discharged from|came off)(?: her| his| the)? hospice(?: (?:benefit|election|care))?{ON}?"))
    hospice = x.take(*rx(rf"\b(?:is |now |currently |already |still )*(?:on|in|elected|under|enrolled in|receiving|admitted to|started|signed up for|active with|active|open|open to|with) (?:an? |the )?hospice(?: (?:benefit|election|care|services|episode))*(?: since)?{ON}?", rf"\bhospice(?: (?:benefit|election|care))? ?[:?] ?yes\b", rf"\bhospice(?: (?:benefit|election|episode|care|is))*(?: (?:on |since )?{ISO})?,? (?:is |still )*(?:active|open|elected|in place|started)(?: since)?{ON}?"))
    if not agency and not agency_no and (m := re.search(r"\bopen (?:home health |hha? )?(?:episode|case)\b|\ban(?:other)? open episode\b", x.left, re.I)): raise asks(m, "whether another agency has the case open")
    other = who = None; past = x.take(*[rx(rf"(?:{p.pattern})(?: (?:plan|coverage|is|was|has|been))* (?:ended|lapsed|expired|terminated|termed|cancel+ed|stopped|closed|dropped){ON}?")[0] for p, k in PAYS if k != pay])          # another payer that's over says nothing about the one that pays
    if (m := re.search(rf"\b(?:msp|{PLANS}(?: \w+){{0,2}} (?:is |pays |as )*(?:primary|first)|(?:primary|first)(?: payer)?(?: is)?:? {PLANS})\b", x.left, re.I)) or (m := re.search(r"\bmedicare(?: \w+)? (?:is |as |pays )*(?:the )?(?:secondary|second)\b", x.left, re.I)): raise Wrong(f"FAITH can't tell from {x.said(m)} who pays first now. The exam takes Medicare, Medicare Advantage and Medicaid as the one that pays first")
    for p, k in PAYS:
        for m in list(p.finditer(x.left)):
            before = x.left[max(0, m.start() - 60):m.start()]; after = x.left[m.end():m.end() + 40]
            if re.search(r"\b(?:switched|changed|moved|went|enrolled|joined|signed up|now has|now have|has|is (?:now )?(?:in|on|with)|now (?:in|on|with)|found|shows?|it's|primary is(?: now)?|elected)\b(?: \w+){0,3} ?$", before, re.I) and k != pay and not NO_WORD.search(before) and not LATER.search(x.near(m)) and not re.match(rf"[^.;\n]*\b{NO_MORE}", after, re.I): other, who = k, m
            elif k != pay and not re.search(NOT_HERS, before.lower()) and not re.match(ALSO, after, re.I) and not re.search(r"\bfrom ?$", before): raise Wrong(f"FAITH can't tell from {x.said(m)} whether {PAYER[k]} pays now, when the patient story says {PAYER[pay]}. If it does, write {q('Switched to ' + PAYER[k])}. If it doesn't, leave it out")
            x.left = x.left[:m.start()] + "~" * len(m[0]) + x.left[m.end():]
    if who: x.take(*rx(rf"\b(?:switched|changed|moved|went|enrolled|joined|signed up|now has|now have|elected)\b[\w ~]{{0,40}}?{ON}|\b(?:switched|changed|moved|went|enrolled|joined|signed up|now has|now have|elected)\b(?: \w+){{0,3}} ?~+"))
    if m := re.search(rf"\bhospice\b", x.left, re.I): raise asks(m, "whether the patient is on hospice now")
    if m := re.search(rf"\b(?:{AGENCY_}|home health (?:agency|episode)|open (?:episode|case)|(?:still )?open (?:with|at|to))\b", x.left, re.I): raise asks(m, "whether another agency has the case open now")
    no = x.take(*rx(rf"\b(?:is |was |has |has been |it |coverage |plan |policy |part a |part b |benefits? )*{NO_MORE}(?: (?:coverage|on the date of service|for home health|at all)|[:]? ?{ON})*", rf"\blost (?:her |his |the )?(?:coverage|benefits|~+){ON}?")); yes = x.take(*rx(rf"\b(?:is |was |still |coverage |shows |both |verified )*(?:active|eligible|in effect|verified|confirmed|covered|current)\b(?: (?:coverage|and verified|on the date of service|since|as of|through))*{ON}?", rf"\bcoverage (?:is )?(?:good|fine|ok|extended(?: to| through)?){ON}?"))
    if no and yes: raise asks(no[0], "whether the coverage is active now")
    for m in yes:
        if NO_WORD.search(x.near(m, 30)) or LATER.search(x.near(m, 30)) or odd(x.near(m, 30)): raise asks(m, "whether the coverage is active now")
    for m in no:
        if LATER.search(x.near(m, 30)): raise asks(m, "whether the coverage has ended yet")
        if (v := m["day"] if "day" in m.groupdict() else None) and v > d: raise asks(m, f"whether it had ended when it was checked on {nice(d)}")
    if (m := NO_WORD.search(x.left)) or (m := re.search(r"\b(?:end(?:s|ing)?|termin\w+|laps\w+|cancel\w*|switch\w*|chang\w+|disenroll\w*|inactiv\w*|eligib\w*|activ\w*|open)\b", x.left, re.I)): raise asks(m, "what the check found")
    if not (yes or no or agency or agency_no or hospice or hospice_no or both_no or who): raise Wrong(f"FAITH can't tell from {q(short(x.t))} what the check found. Write {how}")
    if agency and (agency_no or both_no) or hospice and (hospice_no or both_no): raise Wrong(f"The coverage check says two things about {'another agency' if agency and (agency_no or both_no) else 'hospice'}. Keep the one that was true when it was checked")
    if who and no: raise asks(who, "who pays now")
    return not no, bool(agency), bool(hospice), other, x.rest(MIND) + [x.bit(m) for m in past]

COUNT = r"(\d{1,3}|" + "|".join(k for k in NUM if len(k) > 2 and k not in ("once", "twice", "zero")) + r")"
def approval(t, d, asof):
    """What the plan said: (Approved, Denied or None while it's waiting, the day it was asked, how many visits, first day, last day, what was put aside)."""
    x = Words(t)
    if m := re.search(r"\bno (?:prior )?(?:auth\w*|approval)(?: is| was)? (?:needed|required)\b|\bnot (?:needed|required)\b|\bdoesn't need (?:an? )?(?:auth\w*|approval)", x.t, re.I): raise Wrong(f"If the plan doesn't ask for an approval, leave this line out. It says {q(m[0])}")
    how = f"{q('12 visits approved, 2026-06-02 to 2026-07-30')}, {q('Denied')} or {q('Asked, no answer yet')}"; kind = r"(?: (?:skilled |home health )?[\w/]+){0,3}?"
    wait = x.take(*rx(r"\b(?:no (?:answer|reply|response|decision|word)|not (?:yet )?(?:answered|decided|approved yet)|not yet approved|hasn't (?:answered|decided|replied|approved(?: it)?|been (?:answered|approved|decided))|haven't heard|still (?:waiting|pending|in review)|waiting(?: (?:on|for)(?: an| the| their)? (?:answer|reply|decision|approval|plan|authorization|auth))?|awaiting (?:an )?(?:answer|reply|decision|approval)|pending|in review|under review)(?: yet| back| from (?:the )?(?:plan|humana|aetna|payer))*"))
    part = x.take(*rx(rf"\b(?:the plan )?(?:approved|authorized|gave|granted|ok'?d|okayed)(?: only| just)? {COUNT}(?:{kind} visits?)?,? (?:of|out of) (?:the )?{COUNT}(?:{kind} visits?)?(?: (?:asked for|requested|we asked for))?", rf"\b{COUNT} (?:of|out of) (?:the )?{COUNT}(?:{kind} visits?)?(?: (?:asked for|requested|we asked for))?,? (?:were |was )?(?:approved|authorized|granted)"))
    a_z = x.take(*RANGE); asked = x.take(*rx(rf"\b(?:we |was |were |first )*(?:asked|requested|submitted|sent|faxed|called)(?: (?:the plan|for it|it|in|the request|the plan for))*(?: for)?(?: {COUNT}{kind} visits?)?{ON}", rf"\b(?:we |was |were )*(?:asked|requested|submitted)(?: the plan)?(?: for)? {COUNT}(?:{kind} visits?)?", rf"\b{COUNT}{kind} visits? (?:were |was )?(?:asked for|requested|submitted)(?: on)?(?:{ON})?", rf"\b(?:we |was |were )*(?:asked|requested|submitted)(?: (?:for (?:it|them|more|visits|{COUNT})|the plan))?(?=[ ,.;]|$)"))
    used = x.take(*rx(rf"\b{COUNT}(?:{kind} visits?)? (?:used|left|remaining|made|done|to go)\b")); no = x.take(*rx(rf"\b(?:the plan |was |were |it |all |is )*(?:not (?:approved|authorized)|{NT} (?:approve|approved|authorize|authorized)(?: it)?|denied|turned (?:it |us )?down|declined|refused|rejected|said no)(?: it| by the plan| all of (?:it|them))*(?:{ON})?"))
    many = x.take(*rx(rf"(?:\b(?:the plan |was |were )*(?:approved|authorized|granted|good)(?: for)?(?: up to)?[ :,]*)?\b{COUNT}{kind} visits?(?: total| in all| each)?(?:,? (?:were |was |are )?(?:approved|authorized|granted))?(?:{ON})?", rf"\bvisits(?: approved| authorized)?[ :]+{COUNT}\b", rf"\b(?:the plan )?(?:only )?(?:approved|authorized|gave|granted)(?: only| just| for)? {COUNT}(?=[,.;]|$)")); yes = x.take(*rx(rf"\b(?:the plan |was |were |it |is |has been )*(?:approved|authorized|granted)(?: it| by the plan)*(?:{ON})?"))
    if (m := re.search(r"\b(?:approv|authoriz|den(?:y|ied|ial)|appeal|request|ask)\w*|\bvisits?\b", x.left, re.I)) and (NO_WORD.search(x.near(m)) or LATER.search(x.near(m)) or re.search(r"appeal|den(?:y|ial)|visits?\b", m[0], re.I)): raise Wrong(f"FAITH can't tell from {x.said(m)} what the plan said. Write {how}")
    if sum(map(bool, (wait, no, part or yes or many and not no and not wait and not asked))) > 1: raise Wrong(f"FAITH can't tell whether the plan said yes, said no or hasn't answered. Write {how}")
    when = next((m["day"] for m in asked if m.groupdict().get("day")), None); later_than(when, asof, "it was asked for")
    if no or wait or asked and not (part or yes or many): return "Denied" if no else None, when or d, None, None, None, x.rest(MIND) + [x.bit(m) for m in [*asked, *many, *a_z, *used] if m in a_z or re.search(rf"\b{COUNT}\b", re.sub(ISO, "", m[0]), re.I)]
    n = [number(next(g for g in m.groups() if g and not re.fullmatch(ISO, g))) for m in part or many]; says = list(dict.fromkeys(n))
    if not n: raise Wrong(f"An approval has to say how many visits, and its first and last day. Write {how}")
    if len(n) > 1 and (len(says) > 1 or not part): raise Wrong(f"It has more than one count of visits, {' and '.join(map(str, n[:3]))}. FAITH keeps one count for all services together, so write it like {q(f'{sum(n)} visits in all approved' + (f", {a_z[0]['a']} to {a_z[0]['z']}" if a_z else ''))} if that's what the plan gave")
    if LATER.search(x.near((part or many)[0], 40)) or NO_WORD.search(x.near((part or many)[0], 40)): raise Wrong(f"FAITH can't tell from {x.said((part or many)[0])} what the plan said. Write {how}")
    two = list(dict.fromkeys((m["a"], m["z"]) for m in a_z))
    if len(two) != 1: raise Wrong(f"An approval has to say how many visits, and its first and last day. Write it like {q('12 visits approved, 2026-06-02 to 2026-07-30')}")
    if two[0][1] < two[0][0]: raise Wrong(f"An approval ends on {two[0][1]}, before it begins on {two[0][0]}")
    return "Approved", when or d, n[0], *two[0], x.rest(MIND) + [x.bit(m) for m in used]

NO_REASON = "It doesn't say why"
def claim(t, d, asof):
    """A claim: (first day, last day, the day it went or None, whether it's on hold, (day, why) when it was denied, what was put aside)."""
    x = Words(t); how = f"{q('Sent 2026-07-02')}, {q('Not sent')} or {q('On hold')}"; about = "whether the claim went"; a, z = first_last(x, "A claim")
    x.take(*rx(rf"(?:not|never|{NT})(?: yet| been)* (?:paid|denied|rejected|answered|processed)(?: yet)?|no (?:payment|denial|remittance|remit|answer|reply|response)(?: yet| back)*", r"\b(?:final|30-day|first|second) claim\b"))
    off = x.take(*rx(r"\b(?:not|no longer|off|taken off|came off|released from)(?: on)? (?:bill(?:ing)? )?hold\b", rf"\bhold (?:was |has been )?(?:released|lifted|removed|over|ended){ON}?")); stop = r"(?!\b(?:then|sent|submitted|billed|released|filed)\b)"
    hold = x.take(*rx(rf"\b(?:is |was |still |put |placed |currently |on )*(?:on (?:bill(?:ing)? )?hold|held|holding(?: it)?|bill hold)\b(?:,? (?:for|until|because|pending|due to|since|while|waiting|as|by)(?:{stop}[^.;,\n])*)?")); back = x.take(*rx(rf"\b(?:was |and |then |it )*(?:denied|rejected|returned(?: to provider)?|rtp'?d?|kicked back|turned down)(?: by (?:medicare|the plan))?{ON}?(?:,? (?:for|because|due to|as)(?: of)? ?(?P<why>[^.;\n]+))?")); paid = x.take(*rx(rf"\b(?:was |and |then |it )*(?:partly |partially )?paid(?: in full| by (?:medicare|the plan))*{ON}?(?: in full)?"))
    went = sent(x, "claim", d, asof, about, how)
    if went and hold and not off: raise Wrong(f"It says the claim went and that it's on hold. Say where it stands on the day of the line: {how}")
    if (back or paid) and not went: raise Wrong(f"The claim came back, so it went first, and it doesn't say when. Write it like {q('Sent 2026-07-02. Denied 2026-07-20')}")
    if m := re.search(r"\b(?:hold|held|went|gone|go|goes|send|submit|ready|queue\w*|batch\w*|dropped|drop|release\w*|bill|den(?:y|ial)\w*)\b", x.left, re.I): raise unsure(x, m, about, how)
    no = back[-1] if back else None
    if no and not no["day"] and went == d: raise Wrong(f"It says the claim went and came back, and not what day it came back. Write it like {q('Sent 2026-07-02. Denied 2026-07-20')}")
    if (m := re.search(r"\bappeal\w*", x.left, re.I)) and not no: raise unsure(x, m, "whether the claim was denied", q("Sent 2026-07-02. Denied 2026-07-20"))
    return a, z, went or None, bool(hold) and not went, (later_than(no["day"] or d, asof, "it was denied"), (no["why"] or NO_REASON).strip()) if no else None, x.rest(MIND) + [x.said(m) for m in paid] + ([x.said(m)] if m else []) + ([x.bit(hold[0])] if hold and not went and len(hold[0][0].split()) > 2 else [])

def notice(t, d, asof):
    """The notice of admission: (the day it went or None, Medicare's answer, whether that's only the guide's rule, what was put aside). One that went and says nothing about an answer was accepted, the way the guide says."""
    x = Words(t); how = f"{q('Sent 2026-06-03, and Medicare accepted it')}, {q('Sent 2026-06-03, no answer yet')}, {q('Sent 2026-06-03, and Medicare rejected it')} or {q('Not sent')}"; about = "whether the notice went, or what Medicare said"; medicare = r"(?:medicare|cms|the mac|they)"
    if m := re.search(r"\bre-?(?:sent|submitted|filed)\b|\b(?:second|2nd) time\b|\bagain\b", x.t, re.I): raise Wrong(f"FAITH can't tell from {x.said(m)} how each one went. Put each time the notice was sent on a line of its own, like {q('Sent 2026-06-03, and Medicare rejected it')}")
    x.take(*rx(rf"\b(?:it )?(?:was |is )?due (?:on |by )?{ISO}", r"\b(?:within|inside|past|after|missed) (?:the )?(?:\w+ )?(?:5|five)(?:[- ]day)?(?: days?)?(?: (?:limit|deadline|window))?\b", r"\bmissed the deadline\b"))
    wait = x.take(*rx(rf"\b(?:no (?:answer|reply|response|word)|not (?:yet )?(?:answered|accepted yet)|not yet (?:accepted|answered)|(?:{medicare} )?hasn't (?:answered|accepted(?: it)?|replied|been (?:accepted|answered)|come back)|(?:still )?(?:waiting|pending)(?: (?:on|for)(?: an| the| medicare's| their)? (?:answer|reply|response|acceptance|medicare))?|awaiting (?:an )?(?:answer|reply|response|acceptance))(?: yet| back| from medicare)*"))
    bad = x.take(*rx(rf"(?:\b{medicare} )?(?:\b(?:was|and|then|it|has been) )*(?:not accepted|{NT} (?:accept|accepted|take)(?: it)?|rejected|denied|refused|turned down|kicked back|bounced|returned|rtp'?d?|sent back|came back (?:with (?:an? )?errors?|rejected|denied))(?: it)?(?: by medicare)?(?:{ON})?(?:,? (?:for|because|due to|as)(?: of)? [^.;\n]+)?")); good = x.take(*rx(rf"(?:\b{medicare} )?(?:\b(?:has|have|was|been|is|and|came back) )*(?:accepted|took|taken|processed|approved|acknowledged)(?: it| the notice| by (?:medicare|cms|the mac))*(?:{ON})?"))
    for m in good:
        if NO_WORD.search(x.near(m, 40)) or LATER.search(x.near(m, 40)): raise unsure(x, m, about, how)
    went = sent(x, "notice", d, asof, about, how)
    if m := re.search(r"\b(?:accept\w*|reject\w*|send|went|gone|came back|errors?)\b", x.left, re.I): raise unsure(x, m, about, how)
    if went is None or sum(map(bool, (wait, bad, good))) > 1 or went is False and (good or bad or wait): raise Wrong(f"FAITH can't tell from {q(short(x.t))} {about}. Write {how}" if x.t.strip(" .") else f"A notice of admission has to say whether it went. Write {how}")
    for m in [*good, *bad]: later_than(m["day"], asof, "Medicare answered")
    return went or None, "Waiting" if wait else "Rejected" if bad else "Accepted", not (wait or bad or good), x.rest(MIND) + [f"the day Medicare answered, {nice(m['day'])}" for m in [*good, *bad] if m["day"]]

def stay(t, d, asof):
    """A hospital stay: (first day, last day or None, observation or not, the day the agency learned of it, what was put aside)."""
    x = Words(t); how = f"{q('2026-05-27 to 2026-06-01 for heart failure')}, or {q('Admitted 2026-06-05 for pneumonia. Still there')}"; asks = lambda m, w: Wrong(f"FAITH can't tell from {x.said(m)} {w}. Write it like {how}")
    er_only = x.take(*rx(r"\b(?:not|never|wasn't)(?: \w+)? admitted\b")); heard = x.take(*rx(rf"\b(?:the )?(?:agency|office|we|nurse|rn|family|daughter|son)? ?(?:(?:only )?found out|learned(?: of it| about it)?|(?:was|were) told|heard(?: about it)?|(?:was|were) notified|called us|told us){ON}"))
    not_obs = x.take(*rx(r"\b(?:not|no|never|wasn't)(?: an?| under| in| for| just)* observation(?: (?:stay|only|status))?")); obs = x.take(*rx(r"\b(?:for |under |in |an? |kept for |only )*(?:observation|obs)\b(?: (?:stay|only|status|unit|care))*")); inp = x.take(*rx(r"\b(?:as an? |an? )?inpatient(?: (?:stay|status|only))*"))
    if obs and (inp or not_obs or re.search(r"\bthen admitted\b|\badmitted (?:from|after)|\b(?:changed|converted|switched|moved) (?:to|from)\b", x.left, re.I)): raise Wrong(f"It says observation and it says admitted, and only one of them is a hospital stay. Write {q('Observation only')} if it stayed that way. If the patient was admitted, write only the days as an inpatient")
    if (m := re.search(r"\b(?:emergency (?:room|department|dept)|ER|ED|E\.R\.)\b", x.left)) or (m := re.search(r"\bemergency (?:room|department)\b", x.left, re.I)):
        if er_only or not obs and not inp and not re.search(r"\badmit|\bovernight\b|\bhospitalized\b", x.left, re.I): raise Wrong(f"An emergency room visit with no admission isn't a hospital stay. Put it on a line like {q('Coordination note')}. If the patient was admitted, write it like {how}")
    if er_only: raise Wrong(f"It says the patient wasn't admitted, so it isn't a hospital stay. Put it on a line like {q('Coordination note')}")
    er = x.take(*rx(rf"\b(?:(?:she |he |was )*(?:went|taken|sent|seen|brought) )?(?:to |in |at )?(?:the )?(?:(?-i:ER|ED)|emergency (?:room|department))(?: visit)?{ON}")); was = x.take(*rx(r"\b(?:her |his |the |an? )?(?:last|previous|prior|earlier) (?:hospital )?(?:stay|admission)[^.;\n]*")); a_z = x.take(*RANGE); still = x.take(*rx(rf"\b(?:is |she's |he's |she is |he is |remains? )*(?:still (?:there|in|inpatient|admitted|hospitalized|in the hospital)|in the hospital (?:now|still)|(?:not|isn't) (?:home|back|out|discharged)(?: yet)?|hasn't (?:come home|been discharged|gone home)(?: yet)?|remains (?:in the hospital|there|inpatient|hospitalized)){ASOF}"))
    out = x.take(*rx(rf"\b(?:she |he |and |then |was |were |is |came |went |back |got |returned |sent |discharged |released |return(?:ed|ing)? )*(?:home|out|discharged|dc'?d|d/c'?d?|released|back home|discharge)(?: (?:to )?home| from (?:the )?hospital| to home| date)*(?:{ON})")); into = x.take(*rx(rf"\b(?:she |he |was |were |re-?|went |back |taken |sent |transferred )*(?:admitted|admission|in|hospitalized|inpatient|to the hospital|in the hospital|into the hospital|to (?:the )?\w+ (?:hospital|medical center)|since|from|began|started|stay began)(?: (?:to|at|into|through) (?:the )?(?:hospital|\w+ (?:hospital|medical center)|er|emergency room))?(?: from (?:the )?(?:er|emergency room|home))?(?: date)?(?:{ON})"))
    if len(a_z) > 1 or len({m["day"] for m in into}) > 1 or len({m["day"] for m in out}) > 1 or a_z and (into and into[0]["day"] != a_z[0]["a"] or out and out[0]["day"] != a_z[0]["z"]): raise Wrong(f"It has more days than one hospital stay needs. Put each stay on a line of its own, like {how}")
    for m in [*out, *a_z, *into]:
        t = x.near(m, 40)
        if LATER.search(t) or odd(t) or m not in a_z and NO_WORD.search(t): raise asks(m, "when the stay began and ended")
    a = a_z[0]["a"] if a_z else into[0]["day"] if into else None; z = a_z[0]["z"] if a_z else out[0]["day"] if out else None
    if z and still: raise Wrong(f"It says the patient went home on {nice(z)} and is still there. Keep one of them")
    left = x.left
    if odd(left) or not z and re.search(r"\b(?:home|discharged|released|sent home|came back|returned|out)\b", left, re.I) or re.search(ISO, left) and not (a and (z or still)): raise Wrong(f"FAITH can't tell from {q(short(x.t, 90))} when the stay began and ended. Write it like {how}")
    if not a:
        if z or not (still or re.search(r"\badmitted\b|\bhospitali[sz]ed\b|\b(?:went|taken|sent|transferred|back|in)(?: to| in| into)? (?:the )?hospital\b", left, re.I)): raise Wrong(f"A hospital stay has to say the day it began, and the day it ended or that the patient is still there. Write it like {how}")
        a = d
    if z and z < a: raise Wrong(f"A hospital stay ends on {z}, before it begins on {a}")
    if a > d: raise Wrong(f"The hospital stay begins on {a}, and its line is dated {d}. Date the line the day the agency learned of it, or later")
    learned = later_than(heard[-1]["day"] if heard else d, asof, "somebody found out")
    if learned < a: raise Wrong(f"It says somebody found out on {nice(learned)}, before the stay began on {nice(a)}")
    return a, later_than(z, asof, "the patient left the hospital"), bool(obs), learned, x.rest(MIND) + [x.bit(m) for m in [*was, *er]]

# ---- The referral, and the doctor's own visit

SERVICE = r"(?:(?:skilled )?nursing|home health|care|services|visits?|therapy|(?:physical|occupational|speech) therapy|pt|ot|st|sn|and|,)"
def referral(t, d, asof):
    """(the day the patient is home, the first day the order names, the day it was accepted or False when it hasn't been, the day it was turned down, what was put aside)."""
    x = Words(t)
    def later(l, what, how):
        if len({m["day"] for m in l}) > 1: raise Wrong(f"The referral has more than one day for {what}. Keep one, like {q(how)}")
        return l[0]["day"] if l else None
    x.take(*rx(rf"\binstead of {ISO}"))
    asks = x.take(*rx(rf"\b(?:family|patient|she|he|daughter|son|wife|husband|they)(?: \w+)? (?:asked|asks|wants?|wanted|requested|prefers?|preferred)\b[^.;\n]*{ISO}[^.;\n]*"))
    not_yet = x.take(*rx(r"\b(?:not (?:yet )?(?:been )?accepted(?: yet)?|hasn't been accepted(?: yet)?|waiting (?:on|for) (?:acceptance|a decision|intake)|not (?:yet )?decided(?: yet)?|no decision yet)"))
    home = x.take(*rx(rf"\b(?:not home until|(?:(?:is|was|be|been|went|going|goes|coming|came|back|got|get|gets|discharged|arrived|returned|returning|sent|released|will|to|expected) )*(?<!\bat )(?<!nursing )(?<!leaving )(?<!funeral )home)(?: (?:today|from (?:the )?[\w ]{{1,30}}?|with (?:her|his) \w+|since|by))?(?:{ON})", rf"\bdischarge(?:d)?(?: from (?:the )?[\w ]{{1,30}}?)? (?:to )?home(?: from (?:the )?[\w ]{{1,30}}?)?(?:{ON})"))
    start = x.take(*rx(rf"(?:\b(?:to|please|should|can|must|requested|ordered) )?\b(?:start(?: of care)?|begin|soc|first visit|starting|beginning)(?: date)?(?: {SERVICE})*(?: (?:is|was|as soon as possible))?,?(?: (?:by|on|no later than|not later than))?(?:{ON})", rf"\bno later than {ON}"))
    yes = x.take(*rx(rf"\b(?:we |was |it was |the referral was )?accepted(?: (?:the |this )?(?:referral|case|patient|her|him|it))?(?: by (?:us|the agency|intake))?(?:,? (?:the same day|same day|that day|that same day|today)|{ON})?"))
    no = x.take(*rx(rf"(?:^|(?<=[.;\n]) ?|\b(?:we|agency|intake|referral|the referral|it) (?:was |were )?)(?:declined|turned down|turned (?:it|her|him|them|this|this one|the \w+) down|refused|not taken)(?: (?:the |this )?(?:referral|case|patient|her|him|it))?(?: by (?:us|the agency|intake))?(?:{ON})?(?=[,.;\n]|$| because| no\b| for\b)"))
    say = f"{q('Accepted 2026-06-01')}, {q('Not accepted yet')} or {q('Declined 2026-06-01')}"
    for m in [*yes, *no]:
        t = x.near(m, 40)
        if LATER.search(t) or m in yes and NO_WORD.search(t) or odd(t) or m in yes and not m["day"] and x.beside(m): raise unsure(x, m, "whether the referral was accepted, and when", say)
    if sum(map(bool, (yes, no, not_yet))) > 1 or (m := re.search(r"\b(?:un)?accept\w*\b|\bturned\b[^.;\n]{0,20}\bdown\b|\b(?:can't|couldn't|cannot|could not|unable to|not able to|won't) (?:take|accept|staff)\b|\b(?:decid|decision)\w*\b", x.left, re.I)): raise unsure(x, (yes or no or not_yet or [m])[0], "whether the referral was accepted, and when", say)
    for l, how in ((home, "Home on 2026-06-01"), (start, "Start 2026-06-03")):
        for m in l:
            if re.search(r"\b(?:or|maybe|if|not|unless|asked|wants?|might|may)\b", x.near(m, 30), re.I) or odd(x.near(m, 30)): raise unsure(x, m, "which day it means", q(how))
    if m := re.search(rf"\b(?:home|start(?: of care)?|soc)\b(?: on| by| date|:)? (?={ODD.pattern})", x.left, re.I): raise unsure(x, m, "which day it means", q("Home on 2026-06-01") if m[0].lower().startswith("home") else q("Start 2026-06-03"), odd(x.left[m.end():]))
    if not home and (m := re.search(rf"\b(?:discharged?|released|left the hospital|out of the hospital)\b[^.;\n]*?{ISO}", x.left, re.I)): raise Wrong(f"FAITH can't tell from {x.said(m)} the day the patient is home. Write {q('Home on ' + re.findall(ISO, m[0])[-1])}, or leave the day out")
    return later(home, "getting home", "Home on 2026-06-01"), later(start, "the start", "Start 2026-06-03"), later_than(later(yes, "saying yes", "Accepted 2026-06-01") or yes and d or None, asof, "it was accepted") or (False if not_yet else None), later_than(later(no, "saying no", "Declined 2026-06-02") or no and d or None, asof, "it was turned down"), [x.bit(m) + ", because it isn't the order's own day" for m in asks] + x.rest(MIND)

SAW = rx(rf"\b(?:next|follow[- ]?up|return(?:s|ing)?|rtc|recheck|upcoming|scheduled|last|prior|previous|see (?:her|him|me|us) (?:again|back))(?: (?:visit|appointment|appt|seen|office visit|up|to (?:the )?(?:clinic|office)|on|in|with [\w. ]{{1,30}}?))*{ON}", rf"\b(?:dob|d\.o\.b\.|date of birth|born|birth ?date|birthday){ON}", rf"\b(?:hospital\w*|admi\w+|inpatient|stay|discharged?|surgery|surgical|operated|fell|fall|stroke|infarct|labs?|x-?ray|ct|mri|echo|ekg|since|started|began|onset|until|signed|dictated|faxed|sent|received|certif\w+|from|home|died|vaccin\w+|injection|cast|referred|ordered|start|procedure)\b[^.;\n]{{0,60}}?{ISO}(?: ?(?:to|through|-|and) ?{ISO})?")
SEEN = rx(rf"\b(?:was |were |i |we |has been |been |patient |she |he |last )*(?:seen|examined|evaluated|assessed)(?: (?:today|face[- ]to[- ]face|in person|by (?:{DR}|me|us)|in (?:the |my |our )?(?:office|clinic|hospital|ed|er)|at (?:the )?(?:office|clinic|hospital)|here|for [\w ]{{1,40}}?|again))*(?:{ON})", rf"\b(?:saw|examined|evaluated|assessed) (?:her|him|them|the patient|this patient|patient|pt|mrs?\.? \w+|ms\.? \w+)(?: (?:today|face[- ]to[- ]face|in person|in (?:the |my |our )?(?:office|clinic|hospital)|for [\w ]{{1,40}}?))*(?:{ON})",
    rf"\b(?:date of (?:the )?)?(?:office |in-person |face[- ]to[- ]face |clinic |this |hospital |telehealth |video |f2f |doctor's )*(?:visit|encounter|exam|appointment|appt|service|evaluation|face[- ]to[- ]face|f2f)(?: (?:date|was|took place|happened|done|completed|occurred|held))*(?:{ON})", rf"(?:^|(?<=[.;\n]) ?)(?:on )?(?P<day>{ISO})[:,]? (?:i |we |{DR} |she was |he was |patient |was )*(?:saw|seen|examined|evaluated|office visit|visit|in person)\b", rf"^ ?(?:date ?:? ?)?(?P<day>{ISO})(?=[.,;:\n ]|$)")
def doctor(t, d, asof):
    """The day the doctor saw the patient, and what was put aside. A birth date, the next appointment and a hospital stay aren't that day."""
    x = Words(t, soft=True); how = f"{q('Seen in person on 2026-06-01')}"
    if m := re.search(r"\b(?:not|never|hasn't|hasn't been|wasn't|no)(?: yet| been)* (?:done|seen|completed|scheduled|made|visit|face[- ]to[- ]face)\b", x.t, re.I): raise Wrong(f"FAITH can't tell from {x.said(m)} whether the doctor saw the patient. If that hasn't happened, leave this line out. If it has, write {how}")
    not_it = x.take(SAW[0], SAW[1]); seen = x.take(*SEEN); today = re.search(r"\btoday\b", x.left, re.I); not_it += x.take(SAW[2]); days = list(dict.fromkeys(m["day"] for m in seen))
    for m in seen:
        if NO_WORD.search(x.left[max(x.sentence(m.start())[0], m.start() - 25):m.start()]) or re.search(r"\b(?:will|to be|needs?|should|due|if)\b ?$", x.left[:m.start()][-20:], re.I): raise Wrong(f"FAITH can't tell from {x.said(m)} which day the doctor saw the patient. Write {how}")
    days += [d2 for m in seen if (z := re.match(rf" ?(?:and|&|,|or|then|to)? ?(?:on |again )*({ISO})", x.left[m.end():])) and (d2 := z[1]) not in days]
    if not days and not today and (m := next((m for m in not_it if re.search(r"\b(?:last|prior|previous)\b", m[0], re.I)), None)): raise Wrong(f"FAITH can't tell from {x.said(m)} which day this note is about. Write {how}")
    if len(days) > 1: raise Wrong(f"It has more than one day the doctor saw the patient, {' and '.join(nice(v) for v in days[:3])}. Keep the one this note is about, like {how}")
    if not days and not today and (m := re.search(ISO, x.left)): raise Wrong(f"FAITH can't tell from {x.said(m)} which day the doctor saw the patient. Write {how}")
    if days and today and days[0] != d: raise Wrong(f"It says today and it says {nice(days[0])}, and its line is dated {nice(d)}. Keep the day the doctor saw the patient, like {how}")
    if (days or [d])[0] > asof: raise Wrong(f"The doctor's visit is on {nice(days[0])}, and FAITH looks on {nice(asof)}. Only a planned visit can be later")
    return (days or [d])[0], [x.bit(m) for m in not_it if m.re is not SAW[2]] + x.rest(MIND)

def page_day(t, name, d):
    """The day a page is dated: the one it gives as its own, or the day a hospital's page says the patient left. Any other day in its words is about something else, so it's the day of the line."""
    t = tidy(iso(spread(t), soft=True)); m = re.search(rf"\b(?:dated|date of (?:this )?(?:page|note|list|summary)|written|updated|printed|reviewed|as of)[: ]+(?:on )?({ISO})|^\W*date[: ]+({ISO})", t, re.I); day = m and (m[1] or m[2])
    if not day and name.startswith("Hospital"): day = next((m["z"] for m in RANGE[0].finditer(t)), None) or next((m["day"] for m in re.finditer(rf"\bdischarged?\b[^.;\n]{{0,40}}?(?P<day>{ISO})", t, re.I)), None)
    return day if day and day <= d else d

# ---- Who signed a page or a note, when it's a page's own words

CLINICIAN = r"(?:nurse|therapist|assistant|rn|lpn|lvn|pta?|cota?|ot|st|slp|msw|social worker|aide|clinician)"
ELSE = re.compile(r"\b(?:consents?|orders?|plan of care|485|forms?|papers?|paperwork|release|polst|molst|dnr|poa|will|check|contract|agreement|doctor|physician|dr|md|patient|pt|client|family|daughter|son|wife|husband)\b", re.I)
def signed_page(t, d, ours=False):
    """The day a page or a visit note was signed, or None when it says nobody did. One that says nothing was signed the day it was written. ours: a visit note, where most words about signing are about some other paper."""
    x = Words(t, soft=True); x.take(*NOT_SIGNING); how = f"{q('Not signed')} or {q('Signed 2026-06-05')}, as a sentence of its own"
    note = r"(?:(?:the |this |my |her |his )?(?:visit )?(?:note|page|summary|chart note)(?: (?:is|was|has|has been|itself))* ?)?"
    if ours:
        no = x.take(*rx(rf"(?:^|(?<=[.;\n]) ?){note}(?:still )?(?:not (?:yet )?signed(?: yet)?|unsigned|never signed|{NT}(?: been)? signed(?: yet)?|nobody(?: has)? signed(?: it| the (?:visit )?note)?|no signature(?: on (?:it|the (?:visit )?note))?|(?:the )?{CLINICIAN} (?:still |has )*(?:never|has not|hasn't|didn't|did not|not|forgot to) sign(?:ed)?(?: yet)?(?: (?:it|(?:the|her|his|this) (?:visit )?note))?(?: yet)?){ASOF}(?=[.;\n]|$)")); yes = x.take(*rx(rf"(?:^|(?<=[.;\n]) ?)(?:late (?:entry|note)[,:]? (?:and )?)?{note}{SIGNED}(?: by (?:{STAFF}|me))?(?: (?:late|and locked))?(?:{ON})(?=[.;\n]|$)"))
        for m in SIGN_LEFT.finditer(x.left):
            a, b = x.sentence(m.start()); s = x.left[a:b]
            if (NO_WORD.search(s) or LATER.search(s) or re.search(rf"\bnote\b|{ISO}", s, re.I)) and not ELSE.search(s): raise Wrong(f"FAITH can't tell from {x.said(m)} whether this visit's note was signed. Write {how}")
    else:
        no = x.take(*SIGN_NO); yes = [m for m in x.take(*SIGN_YES) if not staff_only(m)]; no = [m for m in no if not staff_only(m)]
        if not no and packet.yes("unsigned", t): return None
        for m in SIGN_LEFT.finditer(x.left):
            a, b = x.sentence(m.start()); s = x.left[a:b]
            if (NO_WORD.search(s) or LATER.search(s)) and not re.search(r"\b(?:consents?|patient|family|release|check)\b", s, re.I): raise Wrong(f"FAITH can't tell from {x.said(m)} whether this page was signed. Write {how}")
    if no and yes and max(m.start() for m in no) > min(m.start() for m in yes): raise Wrong(f"FAITH can't tell from {x.said(no[0])} whether it was signed. Write {how}")
    days = [m["day"] for m in yes if m["day"]]
    if ours and days and max(days) < d: raise Wrong(f"The note was signed on {nice(max(days))}, before the visit on {nice(d)}. Fix the one that's wrong")
    return max(max(days), d) if days else None if no else d
