"""What the phone, the tablet and the desk ask the server for on a visit. Everything here is JSON, and every answer is only what this person may see."""
import glob, hashlib, json, os
from flask import g, make_response, request
from .. import adapt, engine, field, store
from ..kernel import SAFE

def routes(app, k):
    def say(body, code=200): r = make_response(json.dumps(body, default=str), code); r.headers.update({**SAFE, "Content-Type": "application/json"}); return r
    def clinician(): return g.me["role"] in field.DISC

    here = os.path.join(app.static_folder, "field"); fonts = ["inter-400.woff2", "inter-700.woff2", "manrope-400.woff2", "manrope-700.woff2", "horizontal.svg", "symbol.svg"]
    files = sorted(f"/static/field/{os.path.basename(f)}" for f in glob.glob(os.path.join(here, "*")) if not f.endswith("sw.js")) + [f"/static/{f}" for f in fonts if os.path.exists(os.path.join(app.static_folder, f))]
    def text(body, kind): r = make_response(body); r.headers.update({**SAFE, "Content-Type": kind + "; charset=utf-8", "Cache-Control": "no-cache"}); return r

    app.open_to_all |= {"field_app", "field_worker", "field_manifest"}          # the empty app. It holds no patient, and it has to open where there's no signal to sign in with
    @app.get("/field")
    def field_app(): return text(open(os.path.join(here, "index.html"), encoding="utf-8").read(), "text/html")

    @app.get("/field/sw.js")
    def field_worker():
        """The part that lets the app open with no signal. Its version is made from the files it keeps, so a change to any of them is a new version."""
        h = hashlib.sha256()
        for f in files: h.update(open(os.path.join(app.static_folder, f.removeprefix("/static/")), "rb").read())
        r = text(open(os.path.join(here, "sw.js"), encoding="utf-8").read().replace("VERSION", h.hexdigest()[:12]).replace("[/*FILES*/]", json.dumps(files)), "text/javascript"); r.headers["Service-Worker-Allowed"] = "/field"; return r

    @app.get("/field/app.webmanifest")
    def field_manifest(): return text(json.dumps(dict(name="FAITH", short_name="FAITH", start_url="/field", scope="/field", display="standalone", background_color="#06121f", theme_color="#0a1b2b", icons=[dict(src="/static/symbol.svg", sizes="any", type="image/svg+xml")])), "application/manifest+json")

    @app.get("/field/api/me")
    def field_me(): return say(dict(id=g.me["person_id"], name=g.me["name"], role=g.me["role"], csrf=g.me["csrf"], clinician=clinician(), agency=k.s["name"], made_up=True))

    @app.get("/field/words.json")
    def field_words():
        """The word lists, for sorting on the device. They hold no patient."""
        r = say(adapt.lists()); r.headers["Cache-Control"] = "private, max-age=0, must-revalidate"; r.set_etag(adapt.lists()["version"]); return r.make_conditional(request)

    @app.get("/field/api/pack")
    def field_pack():
        if not clinician(): return say(dict(why="Only a clinician or an aide has visits."), 403)
        k.fresh()
        one = request.args.get("visit")
        with k.seen() as c: p = field.pack(k, c, one); k.note(c, "read", "One visit, at a desk" if one else "The day, for a device", p["visits"][0]["patient"] if one and p["visits"] else None, visits=len(p["visits"]), charts=len(p["charts"])); return say(dict(p, csrf=g.me["csrf"]))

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
