"""Puts the app together: who's signed in, the areas of the product, and what happens when a page isn't there.
Each area in areas/ registers its own screens. Nothing here decides what a person may see. The database does."""
import hashlib, importlib, os, secrets
from flask import Flask, Request, request, redirect, abort, g
from werkzeug.datastructures import ImmutableMultiDict
from . import settings, db, access, words
from .kernel import Kernel

AREAS = ["base", "today", "patients", "rules", "field", "visit", "account", "intake", "referral_review", "needs", "twin", "plans", "orders", "episodes", "schedule", "concerns", "coverage", "claims", "denials", "money", "gaps", "following", "alerts", "rights", "practice", "chart_review", "visit_yes", "inbox", "family", "office", "partners", "growth", "availability", "paper", "stuck", "measures", "mywork", "leaders", "written", "supplies", "medicare_mail", "library", "planning", "quality"] + ["adding", "leave", "bring", "assurance", "cases"] + ["downtime", "states", "scenes", "admin", "connections", "workflows", "outside"]        # each step adds the areas it builds
from .areas.base import fails    # tests clear this between sign-ins

class Asked(Request):
    """What came in, with every number in the digits a date and a time are made of. One place does it, so no page has to remember."""
    def _load_form_data(self):
        if "form" in self.__dict__: return
        super()._load_form_data(); self.__dict__["form"] = ImmutableMultiDict([(k, v if k in {"password", "again", "new_password", "current_password", "key", "token"} else words.digits(v)) for k, v in self.__dict__["form"].items(multi=True)])
    def get_json(self, *a, **k):
        plain = lambda x: words.digits(x) if isinstance(x, str) else [plain(y) for y in x] if isinstance(x, list) else {y: plain(z) for y, z in x.items()} if isinstance(x, dict) else x
        return plain(super().get_json(*a, **k))

def make(slug=None):
    s = settings.load(slug)
    if s.get("destroyed"): from .areas.leave import ended; return ended(s)          # An agency that left has a proof and nothing else
    if w := (s.get("setup") or {}).get("working"): raise SystemExit(f"This copy was never finished being {dict(open='opened', clear='cleared').get(w, 'set up for a trial')}, so nobody can sign in to it yet. Run python3 -m faith.setup {w} {s['slug']} again.")
    words.BRANCHES[:] = s.get("branches") or ["North", "South", "East", "West"]
    app = Flask(__name__); app.request_class = Asked
    app.config["MAX_CONTENT_LENGTH"] = 40 * 1024 * 1024       # a faxed packet is the biggest thing anyone sends
    app.digest = lambda t: hashlib.sha256((s["session_key"] + t).encode()).hexdigest()
    k = app.k = Kernel(app, s)
    app.open_to_all = {"static", "sign_in", "health"}

    @app.get("/health")
    def health():
        # A deployment is ready only after startup has finished and its database answers.
        with db.connect(s, connect_timeout=3) as c:
            if not c.execute("select 1 from agency_clock").fetchone():
                return "", 503
        return "", 200

    @app.before_request
    def who():
        g.me = g.sid = None; g.ctx = {}
        if request.endpoint in ("static", "health"): return
        if request.endpoint in ("sign_in", "start_here", "first_password", "owner_link", "owner_request"):
            request.max_content_length = 32768
            if request.method == "POST" and request.headers.get("Sec-Fetch-Site") == "cross-site": abort(403)
        t = request.cookies.get("faith_session")
        if t:
            with db.connect(s) as c:
                g.me = c.execute("""select x.token_hash, x.csrf, x.last_patient, x.locked, x.person_id signed_in, p.person_id, p.name, p.role, p.branch, r.name real_name, r.role real_role, r.first_until is not null first_password, (select chart_stopped from agency_clock where chart_stopped <= now_at) chart_off
                    from session x join person p on p.person_id = coalesce(x.acts_as, x.person_id) join person r on r.person_id = x.person_id
                    where x.token_hash = %s and x.ends > now() and p.active and r.active and (r.first_until is null or r.first_until > now())""", (app.digest(t),)).fetchone()
                if g.me and request.endpoint != "still": c.execute("update session set last_used = now() where token_hash = %s and last_used < now() - interval '1 minute'", (g.me["token_hash"],))
        if request.endpoint in app.open_to_all: return
        if not g.me: return redirect("/sign-in")
        if g.me["locked"] and request.endpoint not in ("AC05", "sign_out", "unlock"): return redirect("/session/recover") if request.method == "GET" else abort(403)
        if g.me["first_password"] and request.endpoint not in ("first_password", "sign_out"): return redirect("/first-password") if request.method == "GET" else abort(403)          # A: nothing opens until they've picked a password nobody else has seen
        if request.method != "GET":
            csrf = request.form.get("csrf") or request.headers.get("X-Csrf", "")
            if not csrf.isascii() or not secrets.compare_digest(csrf, g.me["csrf"]): abort(403)
        if any("\0" in v for v in request.form.values()): abort(400)          # no keyboard types this, and the database can't hold it

    # Asked for first, so it runs last, after each door has said what it wants kept
    @app.after_request
    def as_sent(r):
        """What stands between FAITH and the browser hands every answer on as it was written, and keeps no copy. Nobody finds this through a search page."""
        if request.endpoint in ("start_here", "owner_link", "owner_request"):
            r.headers["Referrer-Policy"] = "no-referrer"
            r.headers["Cache-Control"] = "no-store"
        r.headers["X-Robots-Tag"] = "noindex, nofollow"; now = r.headers.get("Cache-Control", "")
        if "no-transform" not in now: r.headers["Cache-Control"] = ", ".join(x for x in (now, "no-transform", "" if "no-store" in now or "private" in now else "private") if x)
        return r

    for a in AREAS: importlib.import_module(f"{__package__}.areas.{a}").routes(app, k)

    from . import owner
    owner.routes(app, k)

    @app.errorhandler(404)
    def missing(e):
        if request.endpoint == "static": return "", 404
        return k.refuse("A page that isn't here: " + request.path[:120], code=404) if g.get("me") else redirect("/sign-in")
    return app
