"""What the phone, the tablet and the desk ask the server for on a visit. Everything here is JSON, and every answer is only what this person may see."""
import glob, hashlib, json, os
from flask import g, make_response, request
from .. import adapt, engine, field, line, store
from ..kernel import SAFE

def routes(app, k):
    def say(body, code=200): r = make_response(json.dumps(body, default=str), code); r.headers.update({**SAFE, "Content-Type": "application/json"}); return r
    def clinician(): return g.me["role"] in field.DISC

    here = os.path.join(app.static_folder, "field"); fonts = ["inter-400.woff2", "inter-700.woff2", "manrope-400.woff2", "manrope-700.woff2", "horizontal.svg", "symbol.svg"]
    files = sorted(f"/static/field/{os.path.basename(f)}" for f in glob.glob(os.path.join(here, "*")) if not f.endswith("sw.js")) + [f"/static/{f}" for f in fonts if os.path.exists(os.path.join(app.static_folder, f))]
    def text(body, kind): r = make_response(body); r.headers.update({**SAFE, "Content-Type": kind + "; charset=utf-8", "Cache-Control": "no-cache"}); return r

    @app.before_request
    def field_whose():
        """A page left open from another agency's copy, or from a trial that was cleared, asks for its own copy. It gets nothing from this one and leaves nothing here."""
        was = request.headers.get("X-Faith-Copy")
        if was and request.path.startswith("/field/api/") and was != k.s.get("copy"): return say(dict(why=f"{k.s['name']} answers at this address now, and this was written for another agency. Nothing was sent."), 409)

    app.open_to_all |= {"field_app", "field_worker", "field_manifest", "field_copy"}          # the empty app. It holds no patient, and it has to open where there's no signal to sign in with
    @app.get("/field/api/copy")
    def field_copy():
        """A phone asks if the copy of FAITH it was set up with was cleared for good. It asks with that copy's own number, so nobody else learns anything, and no sign-in is needed because everybody's stopped working."""
        return say(dict(cleared=request.args.get("was", "")[:40] in k.s.get("cleared_copies", [])))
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
    def field_me(): return say(dict(id=g.me["person_id"], name=g.me["name"], role=g.me["role"], csrf=g.me["csrf"], clinician=clinician(), agency=k.s["name"], copy=k.s.get("copy"), made_up=True))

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

    @app.post("/field/api/visit/<vid>/call")
    def field_call(vid):
        """The agency's number calls the patient, from the phone. The patient never sees the clinician's own number."""
        return about(vid, lambda c, v, me: called(c, v, me, line.calls(k.s, vid) + 1))
    def called(c, v, me, n):
        up, said = line.ring(k.s, c, me, g.me["signed_in"], v["patient_id"], f"CALL-{v['id']}-{n}", dict(visit=v["id"], version=v["version"])); k.note(c, "changed", "Called a patient", v["patient_id"], visit=v["id"], picked_up=up); return dict(up=up, says=said, may_answer=v["status"] == "scheduled" and bool(v["window"]), window=v["window"])

    @app.post("/field/api/visit/<vid>/late")
    def field_late(vid):
        """One text that says who's late and by how much. When it can't go, the clinician is told to call."""
        n = (request.get_json(silent=True) or {}).get("minutes"); box = {}
        def wrote_late(c, v, me): key, new = line.late(k.s, c, me, vid, n); box["key"] = key; k.note(c, "changed", "Told a patient somebody is late", v["patient_id"], visit=vid); return {}
        r = about(vid, wrote_late, live=True)
        if r.status_code != 200: return r
        with line.as_line(k.s, g.me["signed_in"]) as c: did, why = line.go(k.s, c, box["key"], g.me["person_id"]); b = store.get(c, "conversation", box["key"])
        return say(dict(sent=did == "sent" and bool(b.get("reached_phone_at")), says="They know. It reached their phone." if did == "sent" and b.get("reached_phone_at") else "It went, and it never got there. Call them." if did == "sent" else f"It didn't go. {why}. Call them."))

    @app.post("/field/api/visit/<vid>/answer")
    def field_answer(vid):
        """What the patient said about this visit, written down by the person who heard it (HH-555)."""
        said = (request.get_json(silent=True) or {}).get("said")
        if said not in line.SAID: return say(dict(why="Pick what they said."), 400)
        return about(vid, lambda c, v, me: wrote(c, v, me, said), live=True)
    def wrote(c, v, me, said):
        mine, _ = line.heard(k.s, c, me, v, said); k.note(c, "changed", "An answer about a visit", v["patient_id"], visit=v["id"], said=said)
        return dict(says={"yes": "That yes is already on file. It counts once." if mine is None else "Written down. You're both set.", "another time": "Written down. The office offers a time that fits.", "can't": "Written down. This visit is off, and the office finds another day if the care is still owed.", "no": "Written down. A no to care goes to their clinician."}[said])
    def about(vid, do, live=False):
        if not clinician(): return say(dict(why="Only a clinician or an aide has visits."), 403)
        k.fresh()
        try:
            with k.seen() as c:
                line.lock(c, "visit", vid); r = store.get(c, "visits", vid)
                if not r or r["staff_id"] != g.me["person_id"]: k.note(c, "refused", "Somebody else's visit"); return say(dict(why="This visit isn't one of yours."), 404)
                v = line.visit_facts(c, vid, r["patient_id"])
                if live and v["status"] != "scheduled": raise line.Not("That visit was already made or taken off the schedule. Nothing was saved.")
                out = do(c, v, dict(person_id=g.me["person_id"], name=g.me["name"], role=g.me["role"]))
        except line.Not as x: return say(dict(why=str(x)), 409)
        return say(out)

    @app.post("/field/api/sync")
    def field_sync():
        b = request.get_json(silent=True) or {}
        if not clinician() or not isinstance(b.get("batch"), list): return say(dict(why="Nothing here to keep."), 400)
        got = field.take(k, b.get("device"), b["batch"][:400]); return say(dict(got=got, more=max(0, len(b["batch"]) - 400)))
