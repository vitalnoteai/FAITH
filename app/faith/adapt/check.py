"""The second reader. Before a line can go in the note, this looks for every one of its numbers, sides, dates, doses, no's and words in
the entries under it, and blocks the line if one isn't there or was changed (HH-646). It shares no code with the part that sorts or
drafts, so one mistake can't hide in both.

    check(line_text, [entry_text, ...], taken_back=[...]) -> dict(ok, why, kind)"""
import re

SMALL = set("a an and are as at be been but by did do does for from had has have he her hers him his i in into is it its me my of on or our she so than that the their them then there they this to up us was we were will with you your also just about okay ok um uh er hmm".split())
NO = set("no not never none denies denied deny without refused refuses declined declines isn't aren't wasn't weren't don't doesn't didn't can't cannot couldn't won't wouldn't hasn't haven't hadn't nothing neither nor unable stopped".split())
ENDS = {"but", "however", "except", "although", "though", "then", "also", "okay", "ok", "uh", "um", "so", ";", "."}          # a no reaches this far and no farther
BACK = {"wait", "sorry", "scratch", "make", "actually", "correction", "it's", "its", "i"}
SIDE = {"left": "left", "lt": "left", "l": "left", "right": "right", "rt": "right", "r": "right", "both": "both", "bilateral": "both", "bilat": "both", "bilaterally": "both"}
WORDS = dict(zip("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(), range(20))) | dict(zip("twenty thirty forty fifty sixty seventy eighty ninety".split(), range(20, 100, 10)))
UNIT = {"mgs": "mg", "milligrams": "mg", "milligram": "mg", "mcgs": "mcg", "micrograms": "mcg", "microgram": "mcg", "ml": "ml", "mls": "ml", "milliliters": "ml", "u": "units", "unit": "units", "feet": "ft", "foot": "ft", "pounds": "lb", "pound": "lb", "lbs": "lb", "centimeters": "cm", "centimeter": "cm", "liters": "l", "liter": "l",
        "minutes": "min", "minute": "min", "mins": "min", "hours": "hr", "hour": "hr", "hrs": "hr", "days": "day", "weeks": "week", "wks": "week", "wk": "week", "times": "time", "x": "time", "percent": "%", "degrees": "degree", "tablets": "tablet", "tabs": "tablet", "tab": "tablet", "puffs": "puff"}
UNITS = set(UNIT.values()) | {"mm", "kg", "g", "grams"}

def tokens(text):
    """Words, numbers and stops, in order. A number keeps its decimal, its slash and its commas out."""
    text = re.sub(r"\bw/o\b", "without", text.lower().replace("\u2019", "'")).replace("w/", "with "); text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)
    return re.findall(r"\d{4}-\d\d-\d\d|\d{1,2}/\d{1,2}/\d{2,4}|\d+(?:\.\d+)?(?:/\d+(?:\.\d+)?)?|\.\d+|%|[a-z]+(?:'[a-z]+)?|[;.]", text)

def said(tok):
    """Numbers said aloud, each word as its own digits, so "one thirty eight" and "138" meet as 138."""
    out, i = [], 0
    while i < len(tok):
        j = i; digits = ""; ones = False
        while j < len(tok) and (tok[j] in WORDS or tok[j] == "oh" and digits):
            n = WORDS.get(tok[j], 0)
            if tok[j] == "oh": digits += "0"
            elif n < 10 and digits and digits[-1] == "0" and not ones and len(digits) > 1 and tok[j - 1] in WORDS and WORDS[tok[j - 1]] >= 20: digits = digits[:-1] + str(n); ones = True
            else: digits += str(n); ones = n < 10
            j += 1
        if j > i + 1: out.append(digits); i = j
        else: out.append(tok[i]); i += 1
    return out

def facts(text, line=False):
    """(numbers with what's beside them, sides with what they belong to, words, words under a no)."""
    tok = said(tokens(text)); numbers, sides, words, no = [], [], [], []; under = False
    for i, t in enumerate(tok):
        after = next((x for x in tok[i + 1:i + 4] if x not in SMALL), ""); before = next((x for x in reversed(tok[max(0, i - 4):i]) if x not in SMALL and x not in NO and x not in BACK and not re.match(r"[\d.]", x)), "")
        if not line and t == "no" and i + 1 < len(tok) and (tok[i + 1] in BACK or tok[i + 1] in SIDE or tok[i + 1] in WORDS or tok[i + 1][0].isdigit() or tok[i + 1] in ("the", "a") and i + 2 < len(tok) and tok[i + 2].endswith("th")): under = False; continue          # "no wait", a number taken back
        if t in ENDS: under = False; continue
        if t in NO: under = True; no.append(t); continue
        if re.match(r"[\d.]", t):
            unit = UNIT.get(after, after); numbers.append((t.lstrip("0") or "0", unit if unit in UNITS or unit == "%" else "", before)); continue
        if t in SIDE and (len(t) > 1 or after): sides.append((SIDE[t], stem(after)))
        if t in SMALL or t in UNIT or t in UNITS: continue
        if len(t) > 1: words.append((stem(t), under, words[-1][0] if words else ""))
    return numbers, sides, words, no

def stem(w): return re.sub(r"(?:'s|ies|es|s|ed|ing)$", "", w) if len(w) > 4 else w

def check(line, entries, taken_back=(), same=None):
    """same maps a word to the ones it may stand for, such as "bp" to "blood pressure". It's the word list a nurse keeps, not code."""
    grow = lambda t: re.sub(r"[A-Za-z&/']+", lambda m: f"{m[0]} {same[m[0]]}" if same and m[0] in same else m[0], t)
    ln, ls, lw, lno = facts(line, True); under = [facts(grow(e)) for e in entries]; en = [x for f in under for x in f[0]]; es = [x for f in under for x in f[1]]; ew = {}
    for f in under:
        for w, n, by in f[2]: ew.setdefault(w, set()).add((n, by))
    bad = lambda kind, why: dict(ok=False, kind=kind, why=why)
    if not entries: return bad("entry", "No entry is under this line.")
    gone = {str(x) for x in taken_back}
    for v, unit, before in ln:
        near = [x for x in en if x[0] == v]
        if not near and "/" in v and v.count("/") == 1 and all(any(x[0] == p for x in en) for p in v.split("/")): continue          # said aloud as one number over another
        if v in gone and not near[1:]: return bad("number", f"{v} was taken back.")
        if not near: return bad("date" if "-" in v or v.count("/") > 1 else "number", f"{v} isn't in what was entered.")
        if unit and not any(x[1] == unit for x in near): return bad("dose", f"{v} {unit} isn't how it was entered.")
        if before and not any(not x[2] or stem(x[2]) == stem(before) or x[1] and x[1] == unit for x in near) and before in {stem(x[2]) for x in en}: return bad("number", f"{v} goes with something else in what was entered.")
    for side, of in ls:
        if not any(s == side and (not of or o == of or not o) for s, o in es): return bad("side", f"{side.capitalize()} isn't what was entered.")
    for w, n, by in lw:
        if w not in ew: return bad("word", f"\u201c{w}\u201d isn't in what was entered.")
        beside = {x for x, b in ew[w] if b == by} or {x for x, _ in ew[w]}
        if n not in beside: return bad("no", f"What was entered says {'no ' if not n else 'yes to '}{w}, and this line says the opposite.")
    if lno and not any(f[3] for f in under): return bad("no", "This line says no and the entry doesn't.")
    return dict(ok=True, kind="", why="")

def whole(line, entry):
    """Every number in the words a line came from is still in the line. The checker reads both ways, so a number can't be left out quietly."""
    have = [x[0] for x in facts(line)[0]]
    for v, *_ in facts(entry)[0]:
        if v not in have: return dict(ok=False, kind="number", why=f"{v} was entered and isn't in this line.")
        have.remove(v)
    return dict(ok=True, kind="", why="")
