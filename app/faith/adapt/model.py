"""The one place AI drafting plugs in (HH-646, HH-650). It's off, so ADAPT sorts the clinician's own words and costs nothing.

When an agency turns it on, a model may only split and shorten what was entered. Everything it writes comes back through here: a
sentence has to say which entries it came from, and a separate reader has to find every word of it there. One that fails goes back
once. If it fails again, the clinician's own words stay. Turning it off in the middle of a visit changes nothing already on the page."""
import re
from . import check

SAYS = {False: "AI drafting is off. FAITH sorts your own words, and every check still runs.", True: "AI drafting is on. Every sentence is checked against what you entered."}

SPARE = re.compile(r"\b(?:the|a|an|she|he|her|his) (?=\w)", re.I)
def drafter(c):
    """Who shortens lines right now. FAITH has no AI drafter, so on a real day this is nobody. A practice scene can put a stand-in here, plain code that drops a few small words, so there's something to stop (HH-650)."""
    on = (c.execute("select body->>'drafter' d from practice").fetchone() or {}).get("d")
    def trim(lines): return [dict(line=l["line"], text=(t := SPARE.sub("", l["text"]))[:1].upper() + t[1:], n=l["n"]) for l in lines]
    def gone(lines): raise ConnectionError("The drafter stopped answering")
    return trim if on == "on" else gone if on == "stopped" else None

def short(ver): return ((ver or {}).get("lines") or {}).get("short") or None          # kept with the version's own lines
def kept(ver):
    """The lines a version already had shortened, given back the way a drafter would. So nothing on the page changes when the drafter stops."""
    had = short(ver); return had and (lambda lines: [x for x in had if x["line"] in {l["line"] for l in lines}])

def shorten(plain, entries, before, was, ask):
    """What goes with a new version: every line the last version had shortened that still says the same, and whatever the drafter makes of the rest."""
    had = {(before["lines"][x["line"]]["text"], tuple(x["n"])): x["text"] for x in short(was) or ()} if before else {}
    keep = {i: dict(line=i, text=had[t], n=l["n"]) for i, l in enumerate(plain["lines"]) if (t := (l["text"], tuple(l["n"]))) in had}
    def both(lines):
        mine, rest = [keep[l["line"]] for l in lines if l["line"] in keep], [l for l in lines if l["line"] not in keep]
        try: return mine + list(ask(rest) if ask and rest else [])
        except Exception: return mine          # it stopped. What it did before stays, and the rest is the clinician's own words
    return [dict(line=i, text=l["text"], n=l["n"]) for i, l in enumerate(tidy(plain, entries, both)["lines"]) if l["text"] != plain["lines"][i]["text"]] or None if keep or ask else None

def tidy(note, entries, model=None):
    """The note with each line shortened by the model where that held up. model(lines) gives back [{line, text, n}]. No model means nothing changes."""
    if not model: return note
    by, gone, out, held = {e["n"]: e["text"] for e in entries}, [d["said"] for d in note["dropped"] if d.get("said")], list(note["lines"]), []; left = list(range(len(out)))
    for go in (1, 2):
        try: said = model([dict(line=i, section=out[i]["section"], text=out[i]["text"], n=out[i]["n"]) for i in left])
        except Exception: break          # the model is down. Their own words stay
        for x in said or ():
            i, n = x.get("line"), [m for m in x.get("n") or () if m in by]
            if i in left and x.get("text") and n and set(n) <= set(out[i]["n"]) and check.check(x["text"], [by[m] for m in n], gone)["ok"] and check.whole(x["text"], out[i]["text"])["ok"]: out[i] = dict(out[i], text=x["text"], drafted=True); left.remove(i)
            elif go == 2: held.append(dict(text=x.get("text"), n=n))
        if not left: break
    return dict(note, lines=out, held=held)
