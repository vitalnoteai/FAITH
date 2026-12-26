"""The screens for step 1: sign in, set the day, look up a patient, read the log. Finished screens come in later steps."""
import hashlib, os, secrets, time
from datetime import datetime
from flask import Flask, request, redirect, render_template, abort, g, make_response
from werkzeug.security import check_password_hash
from psycopg.types.json import Jsonb
from . import settings, db, access

ORDER = ["referrals", "documents", "orders", "visits", "visit-entries", "assessments", "medicines", "claims", "authorizations"]
fails = {}

def make(slug=None):
    s = settings.load(slug); app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
    digest = lambda t: hashlib.sha256((s["session_key"] + t).encode()).hexdigest()
    label = lambda k: k.replace("_", " ").replace("-", " ").capitalize()
    app.jinja_env.filters.update(label=label, nice=lambda t: t.strftime("%b %-d, %Y, %-I:%M %p") if t else "", day=lambda t: t.strftime("%Y-%m-%d"), hm=lambda t: t.strftime("%H:%M"))
    app.jinja_env.globals.update(agency=s["name"])

    @app.before_request
    def who():
        g.me = None
        t = request.cookies.get("faith_session")
        if t:
            with db.connect(s) as c:
                g.me = c.execute("""select x.token_hash, x.csrf, x.person_id signed_in, p.person_id, p.name, p.role, p.branch, r.name real_name, r.role real_role
                    from session x join person p on p.person_id = coalesce(x.acts_as, x.person_id) join person r on r.person_id = x.person_id
                    where x.token_hash = %s and x.ends > now() and p.active and r.active""", (digest(t),)).fetchone()
        if request.endpoint in ("sign_in", "static"):
            return
        if not g.me:
            return redirect("/sign-in")
        if request.method == "POST" and not secrets.compare_digest(request.form.get("csrf", ""), g.me["csrf"]):
            abort(403)

    def seen():
        return db.as_person(s, g.me["person_id"])

    def note(c, did, what, patient=None, **d):
        acting = g.me["person_id"] if g.me["person_id"] != g.me["signed_in"] else None
        db.log(c, g.me["signed_in"], did, what, patient, acting, **d)

    def refuse(what, patient=None, code=403):
        with seen() as c:
            note(c, "refused", what, patient)
        return page("refused.html", code=code)

    def page(name, code=200, **kw):
        with seen() as c:
            clock = c.execute("select now_at from agency_clock").fetchone()["now_at"]
            notices = c.execute("select words from notice where to_whom = %s and once_key like concat('%% ', to_char(now(), 'YYYY-MM'), ' %%') order by notice_id desc limit 2", (g.me["role"],)).fetchall()
        r = make_response(render_template(name, me=g.me, clock=clock, notices=notices, sees_log=g.me["role"] in access.SEES_LOG, **kw), code)
        r.headers.update({"Cache-Control": "no-store", "X-Frame-Options": "DENY", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; form-action 'self'"})
        return r

    @app.route("/sign-in", methods=["GET", "POST"])
    def sign_in():
        wrong = None
        if request.method == "POST":
            who_, now = request.form.get("login", "").strip().lower()[:60], time.time()
            recent = [t for t in fails.get(who_, []) if now - t < 300]
            with db.connect(s) as c:
                p = c.execute("select * from person where login = %s and active", (who_,)).fetchone()
                ok = len(recent) < 5 and check_password_hash((p or {}).get("password_hash") or "scrypt:32768:8:1$x$" + "0" * 128, request.form.get("password", "")) and p
                if ok:
                    fails.pop(who_, None); t = secrets.token_urlsafe(32)
                    c.execute("insert into session(token_hash, person_id, csrf, ends) values (%s,%s,%s, now() + interval '12 hours')", (digest(t), p["person_id"], secrets.token_urlsafe(18)))
                    db.log(c, p["person_id"], "signed in", "Signed in")
                    r = redirect("/"); r.set_cookie("faith_session", t, httponly=True, samesite="Strict", secure=os.environ.get("FAITH_HTTP") != "1", max_age=43200)
                    return r
                fails[who_] = recent + [now]
                db.log(c, p["person_id"] if p else "nobody", "refused", "Sign-in" if len(recent) < 5 else "Sign-in, locked for five minutes")
            wrong = "That didn't match. Check the name and password." if len(recent) < 5 else "Too many tries. Wait five minutes."
        return render_template("sign_in.html", wrong=wrong), 401 if wrong else 200

    @app.post("/sign-out")
    def sign_out():
        with seen() as c:
            note(c, "signed out", "Signed out"); c.execute("delete from session where token_hash = %s", (g.me["token_hash"],))
        r = redirect("/sign-in"); r.delete_cookie("faith_session"); return r

    @app.get("/")
    def home():
        with seen() as c:
            counts = c.execute("""select count(*) filter (where source='patients') patients, count(*) filter (where source='visits' and body->>'status'='done') visits, count(*) filter (where source='documents') documents, count(*) filter (where source='orders' and body->>'signed' is null) unsigned from record where source in ('patients','visits','documents','orders')""").fetchone()
            news = c.execute("""select source, count(*) n from part, agency_clock where known_at > now_at::date and known_at > timestamp '2001-01-01' group by source order by n desc limit 12""").fetchall()
            people = c.execute("select person_id, name, role, branch from person where kind = 'person' and active order by role, name").fetchall() if g.me["real_role"] == "Founder" else []
            note(c, "read", "Home")
        return page("home.html", counts=counts, news=news, people=people)

    @app.post("/clock")
    def clock():
        try:
            t = datetime.fromisoformat(request.form["day"] + "T" + (request.form.get("time") or "23:59"))
        except (KeyError, ValueError):
            abort(400)
        if g.me["real_role"] != "Founder":
            return refuse("Move the clock")
        with db.as_person(s, g.me["signed_in"]) as c:
            old = c.execute("select now_at from agency_clock").fetchone()["now_at"]; c.execute("select set_clock(%s)", (t,))
            note(c, "changed", "The clock", was=old.isoformat(), now=t.isoformat())
        return redirect("/")

    @app.post("/be")
    def be():
        if g.me["real_role"] != "Founder":
            return refuse("Work as someone else")
        want = request.form.get("person", "")
        with db.as_person(s, g.me["signed_in"]) as c:
            p = c.execute("select name, role from person where person_id = %s and kind = 'person' and active", (want,)).fetchone()
            if not p:
                abort(400)
            c.execute("update session set acts_as = %s where token_hash = %s", (None if want == g.me["signed_in"] else want, g.me["token_hash"]))
            note(c, "changed", f"Now working as {p['name']}, {p['role']}")
        return redirect("/")

    @app.get("/patients")
    def patients():
        q = request.args.get("q", "").strip()[:80]
        with seen() as c:
            found = c.execute("""select record_key id, body->>'first' first, body->>'last' last, body->>'birth_date' born, branch, body->>'status' status from record where source = 'patients'
                and (record_key ilike %(q)s or concat(body->>'first',' ',body->>'last') ilike %(q)s or body->>'birth_date' like %(q)s) order by last, first limit 60""", {"q": f"%{q}%"}).fetchall()
            note(c, "read", "Patient list", search=q, found=len(found))
        return page("patients.html", q=q, found=found)

    @app.get("/patients/<pid>")
    def patient(pid):
        with seen() as c:
            rows = c.execute("select source, record_key, first_known, last_known, body from record where patient_id = %s order by first_known, record_key", (pid,)).fetchall()
            head = next((r["body"] for r in rows if r["source"] == "patients"), None)
            if head:
                note(c, "read", "Patient record", pid, records=len(rows))
        if not head:
            return refuse("Patient record", pid, 404)
        groups = {}
        for r in rows:
            if r["source"] != "patients":
                r["body"] = access.strip(g.me["role"], r["body"]); groups.setdefault(r["source"], []).append(r)
        groups = sorted(groups.items(), key=lambda x: (ORDER.index(x[0]) if x[0] in ORDER else 99, x[0]))
        return page("patient.html", pid=pid, head=access.strip(g.me["role"], head), groups=groups, may=sorted(access.MAY_CHANGE.get(g.me["role"], ())))

    @app.post("/patients/<pid>/change")
    def change(pid):
        field, value = request.form.get("field", ""), request.form.get("value", "").strip()[:200]
        if field not in access.MAY_CHANGE.get(g.me["role"], ()):
            return refuse("Change " + (field or "a record")[:40], pid)
        if not value:
            abort(400)
        with seen() as c:
            p = c.execute("select branch, body from record where source='patients' and record_key=%s", (pid,)).fetchone()
            if not p:
                abort(404)
            b = c.execute("insert into batch(name, added_by, records, parts) values (%s,%s,1,1) returning batch_id", (f"Changed {field} on {pid}", g.me["person_id"])).fetchone()["batch_id"]
            c.execute("insert into part(source, record_key, patient_id, branch, known_at, body, batch_id) select 'patients', %s, %s, %s, now_at, %s, %s from agency_clock", (pid, pid, p["branch"], Jsonb({field: value}), b))
            note(c, "changed", "Patient " + field, pid, was=p["body"].get(field), now=value)
        return redirect("/patients/" + pid)

    @app.get("/log")
    def the_log():
        if g.me["role"] not in access.SEES_LOG:
            return refuse("The log")
        with seen() as c:
            rows = c.execute("select l.*, p.name, a.name acting from log l left join person p using (person_id) left join person a on a.person_id = l.acts_as order by log_id desc limit 200").fetchall()
        return page("log.html", rows=rows)

    @app.get("/ai")
    def ai_page():
        if g.me["role"] != "Founder":
            return refuse("AI cost")
        with seen() as c:
            lim = c.execute("select * from ai_limit").fetchone()
            use = c.execute("select month, sum(cost) filter (where result='made') cost, count(*) filter (where result='made') made, count(*) filter (where result='stopped') stopped from ai_use group by month order by month desc").fetchall()
        return page("ai.html", lim=lim, use=use)

    @app.errorhandler(404)
    def missing(e):
        return refuse("A page that isn't here: " + request.path[:120], code=404) if g.get("me") else redirect("/sign-in")

    return app
