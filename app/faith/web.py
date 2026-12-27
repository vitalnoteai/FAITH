"""Puts the app together: who's signed in, the areas of the product, and what happens when a page isn't there.
Each area in areas/ registers its own screens. Nothing here decides what a person may see. The database does."""
import hashlib, importlib, os, secrets
from flask import Flask, request, redirect, abort, g
from . import settings, db, access
from .kernel import Kernel

AREAS = ["base", "today", "patients", "rules", "field", "visit", "account", "intake", "referral_review", "needs", "twin", "plans", "orders", "episodes", "schedule", "concerns", "coverage", "claims", "denials", "money", "gaps", "following", "alerts", "rights", "practice", "visit_yes", "inbox", "family", "office", "partners", "growth", "availability", "paper", "stuck", "measures", "mywork", "leaders", "library", "planning", "quality"]        # each step adds the areas it builds
from .areas.base import fails    # tests clear this between sign-ins

def make(slug=None):
    s = settings.load(slug); app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 40 * 1024 * 1024       # a faxed packet is the biggest thing anyone sends
    app.digest = lambda t: hashlib.sha256((s["session_key"] + t).encode()).hexdigest()
    k = app.k = Kernel(app, s)
    app.open_to_all = {"static", "sign_in"}

    @app.before_request
    def who():
        g.me = g.sid = None; g.ctx = {}
        t = request.cookies.get("faith_session")
        if t:
            with db.connect(s) as c:
                g.me = c.execute("""select x.token_hash, x.csrf, x.last_patient, x.locked, x.person_id signed_in, p.person_id, p.name, p.role, p.branch, r.name real_name, r.role real_role
                    from session x join person p on p.person_id = coalesce(x.acts_as, x.person_id) join person r on r.person_id = x.person_id
                    where x.token_hash = %s and x.ends > now() and p.active and r.active""", (app.digest(t),)).fetchone()
                if g.me: c.execute("update session set last_used = now() where token_hash = %s and last_used < now() - interval '1 minute'", (g.me["token_hash"],))
        if request.endpoint in app.open_to_all: return
        if not g.me: return redirect("/sign-in")
        if g.me["locked"] and request.endpoint not in ("AC05", "sign_out", "unlock"): return redirect("/session/recover") if request.method == "GET" else abort(403)
        if request.method != "GET" and not secrets.compare_digest(request.form.get("csrf") or request.headers.get("X-Csrf", ""), g.me["csrf"]): abort(403)
        if any("\0" in v for v in request.form.values()): abort(400)          # no keyboard types this, and the database can't hold it

    for a in AREAS: importlib.import_module(f"{__package__}.areas.{a}").routes(app, k)

    @app.errorhandler(404)
    def missing(e):
        return k.refuse("A page that isn't here: " + request.path[:120], code=404) if g.get("me") else redirect("/sign-in")
    return app
