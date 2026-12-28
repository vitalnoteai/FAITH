"""How a signed note gets to the agency's chart (HH-637). There are three ways, and each one here is a stand-in for the outside.

    side by side           the clinician places each section in the chart and ticks it. It needs nobody's yes, so the made-up agency runs this way
    approved connection    FAITH sends it by its own permission and key, and the chart answers with its own number for it
    files after the sync   a file goes out, and the chart's list of what it took comes back

A note is draft, waiting, sent, arrived or stuck. It's sent under its version's own number and the chart takes a number once, so a
second try can't make a second copy. There's nowhere here to put a clinician's password, and there never will be (HH-638)."""
import hashlib
from psycopg.types.json import Jsonb
from .. import outage, phones, store
from ..words import DISCIPLINE

ROUTES = {"side by side": "Place each section in the chart, then tick it here.", "approved connection": "FAITH sends it when you sign.", "files after the sync": "It goes in tonight's file, and the chart's list comes back."}
TROUBLE = {}          # {version: why}. A test plants a failure here, the way a chart that's down would fail

def route(s): return s.get("chart_route") if s.get("chart_route") in ROUTES else "side by side"

def put(x, ver, **b): x.put("note-version", ver, b, "On its way to the chart"); x.load(); return {k: v for k, v in b.items() if k in ("chart_state", "proof_of_arrival")}

def send(x, ver):
    """Sends one signed version, or sends it again. Nothing goes twice."""
    v = next((v for v in x.vs["all"] if v["id"] == ver), None)
    if not v or not v.get("signed_by"): from ..field import No; raise No("Only a signed note goes to the chart.")
    how = v.get("route") or route(x.k.s); fixed = x.corrected() if v is x.vs["signed"] else None          # a correction goes under its own number, with its own words
    if how == "side by side" and v is x.vs["signed"]: return settle(x, v, before(x, v))
    if v["chart_state"] == "arrived": return dict(chart_state="arrived", proof_of_arrival=v["proof_of_arrival"])
    if how == "side by side": return put(x, ver, chart_state="waiting", proof_of_arrival=v.get("proof_of_arrival") or dict(placed={}))
    if off := outage.down(x.c): return put(x, ver, chart_state="waiting", proof_of_arrival=dict(down=str(off)[:16].replace(" ", "T"), why="The chart isn't answering. It goes by itself when the chart is back.", tried=now(x)))          # HH-691
    return put(x, ver, **(land(x.c, how, fixed["doc"], x.id, hashlib.sha256(fixed["text"].encode()).hexdigest(), x.v["date"], now(x)) if fixed else land(x.c, how, ver, x.id, v["lines"]["checksum"], x.v["date"], now(x))))

# ---- Side by side. What's in the chart is what the clinician put there, part by part, and she says so with a tick. FAITH keeps the words she ticked
# (proof_of_arrival's there), so after a correction it knows what the chart still says, whichever paper that came from.

def one_line(t): return " ".join(str(t or "").split())
def alike(a, b): return one_line(a) == one_line(b)
def filled(x, v): return [s["section"] for s in x.note(v)["sections"] if s["n"] or s["answer"]] or ["narrative"]          # a line above every part's name goes with the first of these, on every page and here

def says(x, v, paper=None):
    """{part: words}. What this version's note says, or what a correction to it says. paper: {text}."""
    from ..field import parts_of, written
    return parts_of(paper["text"], filled(x, v)[0]) if paper else dict(written(x.note(v), x.ask()))
def says_now(x, v): return says(x, v, x.corrected() if v is x.vs["signed"] else None)

def rank(x, doc):
    """How many papers on this visit came before this one, by what each one says it replaces. Two clocks don't agree, so it's never by the time. -1 when this person can't read it."""
    n = -1
    while doc and n < 200 and (b := paper(x, doc)): n, doc = n + 1, b.get("replaces")
    return n
def paper(x, doc):
    b = store.get(x.c, "documents", str(doc)) or (dict(p) if (p := x.paper()[1]) and x.paper()[0] == doc else None); return b if b and b.get("visit_id") == x.id else None          # an aide's job opens only the newest one, and it's her own
def paper_of(x, v): return next((r["key"] for r in store.find(x.c, "documents", x.pid) if r["body"].get("version") == v["id"]), None) or (x.paper()[0] if (x.paper()[1] or {}).get("version") == v["id"] else None)

def before(x, v):
    """What's in the chart from the version that was signed before this one, when a note was opened and signed again."""
    if "there" in (v.get("proof_of_arrival") or {}): return v["proof_of_arrival"]["there"]
    old = next((y for y in reversed(x.vs["all"]) if y.get("signed_by") and y is not v), None); return there(x, old) if old else {}

def there(x, v, was=None):
    """{part: {at, words, doc}}: what she put in the chart. A tick from before FAITH kept the words was for what the note said then, and that's was, or what it says now."""
    p = v.get("proof_of_arrival") or {}
    if "there" in p: return dict(p["there"])
    t = was if was is not None else says_now(x, v); return {s: dict(at=at, words=t[s], doc=None) for s, at in (p.get("placed") or {}).items() if s in t}

def settle(x, v, have, how=None):
    """Works out where this note stands from what's in the chart. It has arrived when every part is there the way it reads now, and nothing's there that the note doesn't say any more."""
    need = says_now(x, v); done = {s: h["at"] for s, h in have.items() if s in need and alike(h["words"], need[s])}; left, out = [s for s in need if s not in done], [s for s in have if s not in need]; was = v.get("proof_of_arrival") or {}
    proof = dict(placed=done, there=have, **({} if left or out else {k: was[k] for k in ("at", "how", "by")} if v["chart_state"] == "arrived" and "at" in was else dict(at=how or now(x), how="side by side", by=x.me["name"])))
    return dict(put(x, v["id"], chart_state="waiting" if left or out else "arrived", proof_of_arrival=proof), version=v["id"], to_place=left, to_take_out=out)

def correct(x, v, was, now_):
    """A signed note was corrected. Any part that reads another way now isn't in the chart yet, whatever was ticked before."""
    from ..field import parts_of
    if (v.get("route") or route(x.k.s)) != "side by side": put(x, v["id"], chart_state="waiting", proof_of_arrival=None); return dict(send(x, v["id"]), version=v["id"])
    return settle(x, v, there(x, v, parts_of(was, filled(x, v)[0])))

def placed(x, b, at):
    """Side by side: one part placed and ticked, or one part taken out of the chart, because the note doesn't say it any more.

    over says which correction was on her page, or none, so the office knows which words she put in. Words that aren't the note's words now are still what's in the
    chart, so they're kept as that, and the new ones still have to get there."""
    from ..field import No
    v, cur, s = next((v for v in x.vs["all"] if v["id"] == b.get("version")), None), x.vs["signed"], str(b.get("section"))
    if not v or not v.get("signed_by"): raise No("Only a signed note goes to the chart.")
    doc = b["over"] or paper_of(x, v) if "over" in b else standing(x, at) or paper_of(x, v); src = paper(x, doc) if doc else None; words = one_line(b.get("words")) or None          # a correction she had, that this person can't open any more, is still the words she copied
    said = says(x, v, src if src and src.get("correction_reason") else None).get(s) if src or not b.get("over") else words; have, need = there(x, cur), says_now(x, cur)
    if said is not None and words and not alike(words, said): said = words          # what she copied is what's in the chart, whichever paper it's said to be from
    if said is None and not b.get("out") and s not in have: raise No("That section isn't in this note.")
    if outage.down(x.c): raise No("The chart isn't answering, so nothing can be placed in it yet. Your signed note is safe in FAITH.")
    if s in have and rank(x, doc) < rank(x, have[s]["doc"]): return dict(settle(x, cur, have), old=s)          # she has put newer words in since. This one was on its way for a while
    if b.get("out"): have.pop(s, None)
    elif said is not None: have[s] = dict(at=at, words=said, doc=doc)
    return dict(settle(x, cur, have, at), **({"old": s} if s in need and s in have and not alike(have[s]["words"], need[s]) else {}))

def standing(x, at):
    """The paper that stood when a phone from before this said it placed something. Those phones don't say which words were on the page."""
    L = sorted((r for r in store.find(x.c, "documents", x.pid) if r["body"].get("visit_id") == x.id and r["body"].get("signed_time")), key=lambda r: (rank(x, r["key"]), r["body"]["signed_time"])); return next((r["key"] for r in reversed(L) if r["body"]["signed_time"][:19] <= at[:19]), None)

def land(c, how, ver, visit, checksum, day, at):
    """Hands one signed version to the stand-in and says what came of it. outside_once keeps the first one, so a second try is the same one."""
    if why := TROUBLE.get(ver) or (phones.practice(c).get("route_down") and "The chart stopped taking notes"): return dict(chart_state="stuck", proof_of_arrival=dict(why=why, tried=at))          # a practice scene can close the way in (HH-637)
    got = c.execute("select * from outside_once(%s, %s, %s)", ("chart" if how == "approved connection" else "chart files", ver, Jsonb(dict(visit=visit, checksum=checksum)))).fetchone()
    if how == "files after the sync" and got["fresh"]: return dict(chart_state="sent", proof_of_arrival=dict(file=f"{day}-notes", sent=at))
    if got["got"]["checksum"] != checksum: return dict(chart_state="stuck", proof_of_arrival=dict(why="The chart has different words under this number.", tried=at))
    return dict(chart_state="arrived", proof_of_arrival=dict(chart_number=f"CHART-{ver[-8:]}", at=str(got["landed_at"])[:16].replace(" ", "T"), how=how))

def now(x): return str(x.k.now(x.c))[:16].replace(" ", "T")
