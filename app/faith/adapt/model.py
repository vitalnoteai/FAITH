"""The one place AI drafting plugs in (HH-646, HH-650). It's off, so ADAPT sorts the clinician's own words and costs nothing.

When an agency turns it on, a model may only split and shorten what was entered. Everything it writes comes back through here: a
sentence has to say which entries it came from, and a separate reader has to find every word of it there. One that fails goes back
once. If it fails again, the clinician's own words stay. Turning it off in the middle of a visit changes nothing already on the page."""
from . import check

SAYS = {False: "AI drafting is off. ADAPT sorts your own words, and every check still runs.", True: "AI drafting is on. Every sentence is checked against what you entered."}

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
