"""How a signed note gets to the agency's chart (HH-637). There are three ways, and each one here is a stand-in for the outside.

    side by side           the clinician places each section in the chart and ticks it. It needs nobody's yes, so the made-up agency runs this way
    approved connection    FAITH sends it by its own permission and key, and the chart answers with its own number for it
    files after the sync   a file goes out, and the chart's list of what it took comes back

A note is draft, waiting, sent, arrived or stuck. It's sent under its version's own number and the chart takes a number once, so a
second try can't make a second copy. There's nowhere here to put a clinician's password, and there never will be (HH-638)."""
from psycopg.types.json import Jsonb
from .. import outage, phones
from ..words import DISCIPLINE

ROUTES = {"side by side": "Place each section in the chart, then tick it here.", "approved connection": "FAITH sends it when you sign.", "files after the sync": "It goes in tonight's file, and the chart's list comes back."}
TROUBLE = {}          # {version: why}. A test plants a failure here, the way a chart that's down would fail

def route(s): return s.get("chart_route") if s.get("chart_route") in ROUTES else "side by side"

def put(x, ver, **b): x.put("note-version", ver, b, "On its way to the chart"); x.load(); return {k: v for k, v in b.items() if k in ("chart_state", "proof_of_arrival")}

def send(x, ver):
    """Sends one signed version, or sends it again. Nothing goes twice."""
    v = next((v for v in x.vs["all"] if v["id"] == ver), None)
    if not v or not v.get("signed_by"): from ..field import No; raise No("Only a signed note goes to the chart.")
    if v["chart_state"] == "arrived": return dict(chart_state="arrived", proof_of_arrival=v["proof_of_arrival"])
    how = v.get("route") or route(x.k.s)
    if how == "side by side": return put(x, ver, chart_state="waiting", proof_of_arrival=v.get("proof_of_arrival") or dict(placed={}))
    if off := outage.down(x.c): return put(x, ver, chart_state="waiting", proof_of_arrival=dict(down=str(off)[:16].replace(" ", "T"), why="The chart isn't answering. It goes by itself when the chart is back.", tried=now(x)))          # HH-691
    return put(x, ver, **land(x.c, how, ver, x.id, v["lines"]["checksum"], x.v["date"], now(x)))

def land(c, how, ver, visit, checksum, day, at):
    """Hands one signed version to the stand-in and says what came of it. outside_once keeps the first one, so a second try is the same one."""
    if why := TROUBLE.get(ver) or (phones.practice(c).get("route_down") and "The chart stopped taking notes"): return dict(chart_state="stuck", proof_of_arrival=dict(why=why, tried=at))          # a practice scene can close the way in (HH-637)
    got = c.execute("select * from outside_once(%s, %s, %s)", ("chart" if how == "approved connection" else "chart files", ver, Jsonb(dict(visit=visit, checksum=checksum)))).fetchone()
    if how == "files after the sync" and got["fresh"]: return dict(chart_state="sent", proof_of_arrival=dict(file=f"{day}-notes", sent=at))
    if got["got"]["checksum"] != checksum: return dict(chart_state="stuck", proof_of_arrival=dict(why="The chart has different words under this number.", tried=at))
    return dict(chart_state="arrived", proof_of_arrival=dict(chart_number=f"CHART-{ver[-8:]}", at=str(got["landed_at"])[:16].replace(" ", "T"), how=how))

def placed(x, b, at):
    """Side by side: one section placed and ticked. The note has arrived when all of them have."""
    from ..field import No
    v = next((v for v in x.vs["all"] if v["id"] == b.get("version")), None)
    if not v or not v.get("signed_by"): raise No("Only a signed note goes to the chart.")
    need = [s["section"] for s in x.note(v)["sections"] if s["n"] or s["answer"]]; done = dict((v.get("proof_of_arrival") or {}).get("placed") or {})
    if b.get("section") not in need: raise No("That section isn't in this note.")
    if outage.down(x.c): raise No("The chart isn't answering, so nothing can be placed in it yet. Your signed note is safe in FAITH.")
    done[b["section"]] = at; left = [s for s in need if s not in done]
    return dict(put(x, v["id"], chart_state="waiting" if left else "arrived", proof_of_arrival=dict(placed=done, **({} if left else dict(at=at, how="side by side", by=x.me["name"])))), to_place=left)

def now(x): return str(x.k.now(x.c))[:16].replace(" ", "T")
