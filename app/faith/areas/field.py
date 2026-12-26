"""What the phone, the tablet and the desk ask the server for on a visit. Everything here is JSON, and every answer is only what this person may see."""
import json
from flask import g, jsonify, make_response, request, send_file
from .. import adapt, engine, field, store
from ..kernel import SAFE

def routes(app, k):
    def say(body, code=200): r = make_response(json.dumps(body, default=str), code); r.headers.update({**SAFE, "Content-Type": "application/json"}); return r
    def clinician(): return g.me["role"] in field.DISC

    @app.get("/field/words.json")
    def field_words():
        """The word lists, for sorting on the device. They hold no patient."""
        r = say(adapt.lists()); r.headers["Cache-Control"] = "private, max-age=0, must-revalidate"; r.set_etag(adapt.lists()["version"]); return r.make_conditional(request)

    @app.get("/field/api/pack")
    def field_pack():
        if not clinician(): return say(dict(why="Only a clinician or an aide has visits."), 403)
        k.fresh()
        with k.seen() as c: p = field.pack(k, c); k.note(c, "read", "The day, for a device", visits=len(p["visits"]), charts=len(p["charts"])); return say(dict(p, csrf=g.me["csrf"]))

    @app.get("/field/api/chart/<pid>")
    def field_chart(pid):
        k.fresh()
        with k.seen() as c:
            if not c.execute("select 1 from part where source = 'patients' and patient_id = %s limit 1", (pid,)).fetchone(): k.note(c, "refused", "A chart, for a device", pid); return say(dict(why="This patient isn't one of yours."), 404)
            k.note(c, "read", "A chart, for a device", pid); return say(dict(chart=field.facts(k, c, pid, k.names(c)), now=k.now(c).isoformat()[:19]))

    @app.get("/field/api/visit/<vid>")
    def field_visit(vid):
        k.fresh()
        with k.seen() as c:
            try: x = field.Visit(k, c, vid)
            except field.No as n: return say(dict(why=str(n)), 404)
            k.note(c, "read", "A visit, for a device", x.pid); return say(dict(visit=field.one(x, k.names(c)), chart=field.facts(k, c, x.pid, k.names(c)), now=k.now(c).isoformat()[:19]))

    @app.get("/field/api/compare/<vid>")
    def field_compare(vid):
        """HH-633. The server won't say what others wrote until this person's own scores are in."""
        with k.seen() as c:
            try: x = field.Visit(k, c, vid); got = field.compare(x); k.note(c, "read", "What others wrote about function", x.pid); return say(dict(comparison=got))
            except field.No as n: k.note(c, "refused", "What others wrote, before the scores"); return say(dict(why=str(n)), 403)

    @app.post("/field/api/sync")
    def field_sync():
        b = request.get_json(silent=True) or {}
        if not clinician() or not isinstance(b.get("batch"), list): return say(dict(why="Nothing here to keep."), 400)
        got = field.take(k, b.get("device"), b["batch"][:400]); return say(dict(got=got, more=max(0, len(b["batch"]) - 400)))
