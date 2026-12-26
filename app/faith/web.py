"""The screens for step 1: sign in, set the day, look up a patient, read the log. Finished screens come in later steps."""
import hashlib, os, secrets, time
from datetime import datetime, timedelta
from flask import Flask, request, redirect, render_template, abort, g, make_response
from markupsafe import Markup
from werkzeug.security import check_password_hash
from psycopg.types.json import Jsonb
from . import settings, db, access, words

ORDER = ["referrals", "documents", "orders", "visits", "visit-entries", "assessments", "medicines", "claims", "authorizations"]
fails = {}

def make(slug=None):
    s = settings.load(slug); app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
    digest = lambda t: hashlib.sha256((s["session_key"] + t).encode()).hexdigest()
    label = lambda k: k.replace("_", " ").replace("-", " ").capitalize()
    app.jinja_env.filters.update(label=label, nice=lambda t: t.strftime("%b %-d, %Y, %-I:%M %p") if t else "", day=lambda t: t.strftime("%Y-%m-%d"), hm=lambda t: t.strftime("%H:%M"))
    here = os.path.dirname(os.path.abspath(__file__))
    icons = {n[:-4]: open(os.path.join(here, "icons", n), encoding="utf-8").read() for n in os.listdir(os.path.join(here, "icons"))}
    app.jinja_env.globals.update(agency=s["name"], icon=lambda n, size=22: Markup(icons[n].replace('width="24" height="24"', f'width="{size}" height="{size}" aria-hidden="true"')),
                                 words=words, initials=lambda n: "".join(x[0] for x in n.split()[:2]).upper(), pct=lambda a, b: round(100 * a / b) if b else 0)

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
        r.headers.update({"Cache-Control": "no-store", "X-Frame-Options": "DENY", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; form-action 'self'"})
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

    # Who's where on this day, worked out once and joined, so the list stays quick
    WHERE = """away as materialized (select distinct patient_id from record where source='hospital-stays' and body->>'to' is null),
        serving as materialized (select distinct patient_id from part where source='visits' and body->>'status'='done'),
        yes as materialized (select distinct patient_id from part where source='referrals' and body->>'decision'='Accepted'),
        folk as materialized (select record_key id, branch, first_known, body from record where source='patients')"""
    STATUS = """case when f.body->>'status' is not null then f.body->>'status' when a.patient_id is not null then 'In the hospital' when v.patient_id is not null then 'On service' when y.patient_id is not null then 'Starting' else 'New referral' end"""
    JOIN = "folk f left join away a on a.patient_id=f.id left join serving v on v.patient_id=f.id left join yes y on y.patient_id=f.id"
    TONE = {"On service": "mint", "Starting": "cyan", "New referral": "cyan", "In the hospital": "red"}

    def staff_names(c):
        return {r["person_id"]: r["name"] for r in c.execute("select person_id, name from person where kind = 'person'")}

    def on_day(c, day, staff=None):
        """Everyone's visits for one day, or one person's."""
        keys = [r["record_key"] for r in c.execute("select record_key from part where source='visits' and body->>'date' = %s", (day,))]
        rows = [r for r in c.execute("select record_key, patient_id, body from record where source='visits' and record_key = any(%s)", (keys,)) if staff in (None, r["body"].get("staff_id"))]
        folk = {r["record_key"]: r["body"] for r in c.execute("select record_key, body from record where source='patients' and record_key = any(%s)", ([r["patient_id"] for r in rows],))}
        rows = [dict(r, first=folk[r["patient_id"]]["first"], last=folk[r["patient_id"]]["last"], address=folk[r["patient_id"]].get("address")) for r in rows if r["patient_id"] in folk]
        return sorted(rows, key=lambda r: (r["body"].get("start") is None, r["body"].get("start") or "", r["record_key"]))

    def may(source):
        return source in access.RULES.get(g.me["role"], {})

    def new_today(c):
        rows = c.execute("""select source, count(distinct record_key) n from part, agency_clock where known_at >= now_at::date and source not in ('visits','visit-entries','chart-activity','electronic-visit-verification') group by source order by n desc limit 8""").fetchall()
        return [(words.source(r["source"]), r["n"]) for r in rows]

    @app.get("/")
    def home():
        with seen() as c:
            now = c.execute("select now_at from agency_clock").fetchone()["now_at"]; day = now.date().isoformat(); names = staff_names(c); note(c, "read", "Home")
            if access.RULES.get(g.me["role"], {}).get("visits") == "mine":
                mine = on_day(c, day, g.me["person_id"])
                rows = [dict(r, w=words.visit(r["body"])) for r in mine]; left = [r for r in rows if r["w"][2] == "To do"]
                return page("day.html", tab="home", rows=rows, left=left, done=len(rows) - len(left), names=names)
            gauges, look = [], []
            if may("visits"):
                v = on_day(c, day); d = sum(r["body"]["status"] == "done" for r in v); gauges.append(("Visits today", d, len(v), f"{len(v) - d} still to do", "cyan", "/list/visits"))
            if may("orders"):
                o = c.execute("select count(*) n, count(*) filter (where body->>'signed' is not null) s from record where source='orders'").fetchone(); gauges.append(("Orders signed", o["s"], o["n"], f"{o['n'] - o['s']} need a signature", "mint", "/list/orders"))
                look = c.execute("""with o as materialized (select patient_id, record_key, body from record where source='orders' and body->>'signed' is null order by body->>'taken' limit 7),
                    p as materialized (select record_key, body from record where source='patients' and record_key in (select patient_id from o)), d as materialized (select record_key, body from record where source='practitioners')
                    select o.patient_id, o.body->>'kind' kind, o.body->>'prescriber' doctor, (%s::date - (o.body->>'taken')::date) days, p.body->>'first' first, p.body->>'last' last, d.body->>'name' dr
                    from o join p on p.record_key=o.patient_id left join d on d.record_key=o.body->>'prescriber' order by o.body->>'taken', o.record_key""", (day,)).fetchall()
            if may("referrals"):
                r = c.execute("""select count(*) n, count(*) filter (where (body->>'first_visit')::date <= ((body->>'received_at')::timestamp + interval '48 hours')::date) s from record where source='referrals' and body->>'first_visit' is not null and (body->>'received_at')::timestamp > %s - interval '30 days'""", (now,)).fetchone()
                gauges.append(("Started in 48 hours", r["s"], r["n"], "Referrals from the last 30 days", "amber", "/list/late"))
            return page("handoff.html", tab="home", gauges=gauges, look=look, fresh=new_today(c))

    @app.get("/list/<which>")
    def behind(which):
        """The patients behind a gauge (HH-724)."""
        need = {"visits": "visits", "orders": "orders", "late": "referrals"}.get(which)
        if not need or not may(need):
            return refuse("A list: " + which[:30], code=404)
        with seen() as c:
            now = c.execute("select now_at from agency_clock").fetchone()["now_at"]; day = now.date().isoformat(); names = staff_names(c); rows = []
            if which == "visits":
                title, about = "Today's visits", "Everyone on the schedule today"
                for r in on_day(c, day): t, d, tag, tone = words.visit(r["body"]); rows.append((r["patient_id"], f"{r['first']} {r['last']}", f"{t} · {names.get(r['body']['staff_id'], d)}", tag, tone))
                rows.sort(key=lambda x: ("To do", "Missed", "Done").index(x[3]))
            elif which == "orders":
                title, about = "Orders that need a signature", "Longest wait first"
                for r in c.execute("""select o.patient_id, o.body->>'kind' kind, (%s::date - (o.body->>'taken')::date) days, p.body->>'first' first, p.body->>'last' last from record o join record p on p.source='patients' and p.record_key=o.patient_id where o.source='orders' and o.body->>'signed' is null order by o.body->>'taken'""", (day,)):
                    rows.append((r["patient_id"], f"{r['first']} {r['last']}", r["kind"], f"{r['days']} days", "red" if r["days"] > 14 else "amber"))
            else:
                title, about = "Started after 48 hours", "Referrals from the last 30 days"
                for r in c.execute("""select r.patient_id, (r.body->>'first_visit')::date - (r.body->>'received_at')::date days, r.body->>'received_at' got, p.body->>'first' first, p.body->>'last' last from record r join record p on p.source='patients' and p.record_key=r.patient_id where r.source='referrals' and r.body->>'first_visit' is not null
                    and (r.body->>'first_visit')::date > ((r.body->>'received_at')::timestamp + interval '48 hours')::date and (r.body->>'received_at')::timestamp > %s - interval '30 days' order by days desc""", (now,)):
                    rows.append((r["patient_id"], f"{r['first']} {r['last']}", "Referred " + words.nice_day(r["got"]), f"{r['days']} days", "red" if r["days"] > 4 else "amber"))
            note(c, "read", title, found=len(rows))
        return page("list.html", tab="home", title=title, about=about, rows=rows)

    @app.get("/new")
    def new():
        with seen() as c:
            names = staff_names(c); out = []
            rows = c.execute("""select x.source, x.record_key, x.patient_id, x.known_at, x.body, p.body->>'first' first, p.body->>'last' last, not exists (select 1 from part e where e.source=x.source and e.record_key=x.record_key and (e.known_at, e.part_id) < (x.known_at, x.part_id)) is_first
                from part x join record p on p.source='patients' and p.record_key=x.patient_id, agency_clock where x.known_at >= now_at::date and x.source not in ('visit-entries','chart-activity') order by x.known_at desc, x.part_id desc limit 90""").fetchall()
            whole = {(r["source"], r["record_key"]): r["body"] for r in c.execute("select source, record_key, body from record where record_key = any(%s)", ([r["record_key"] for r in rows],))}
            for r in rows:
                e = words.event(r["source"], r["is_first"], r["body"], whole[(r["source"], r["record_key"])], names)
                if e: out.append((r["known_at"], e, r["patient_id"], f"{r['first']} {r['last']}"))
            note(c, "read", "New today")
        return page("new.html", tab="new", out=out)

    @app.get("/more")
    def more():
        with seen() as c:
            people = c.execute("select person_id, name, role, branch from person where kind = 'person' and active order by role = 'Founder' desc, role, branch, name").fetchall() if g.me["real_role"] == "Founder" else []
        return page("more.html", tab="more", people=people)

    @app.post("/clock")
    def clock():
        try:
            t = datetime.fromisoformat(request.form["day"] + "T" + (request.form.get("time") or "23:59")) + timedelta(days=int(request.form.get("add", "0")))
        except (KeyError, ValueError, OverflowError):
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
            every = c.execute(f"with {WHERE} select f.id, f.body->>'first' first, f.body->>'last' last, f.body->>'birth_date' born, f.branch, f.first_known > (select now_at from agency_clock) - interval '7 days' week, {STATUS} status from {JOIN} order by last, first, id").fetchall()
            k = q.lower(); found = [r for r in sorted(every, key=lambda r: r["status"] not in ("On service", "In the hospital", "Starting", "New referral")) if k in f"{r['first']} {r['last']} {r['last']}, {r['first']} {r['id']} {r['born']}".lower()]
            n = dict(known=len(every), serving=sum(r["status"] in ("On service", "In the hospital") for r in every), week=sum(r["week"] for r in every))
            away = sum(r["status"] == "In the hospital" for r in every) if may("hospital-stays") else None
            note(c, "read", "Patient list", search=q, found=len(found))
        return page("patients.html", tab="patients", q=q, found=found[:60], n=n, away=away, tone=TONE)

    @app.get("/patients/<pid>")
    def patient(pid):
        tab = request.args.get("tab", "overview"); show = request.args.get("show", "")
        with seen() as c:
            rows = c.execute("select source, record_key, min(known_at) first_known, max(known_at) last_known, merged(body order by known_at, part_id) body from part where patient_id = %s group by source, record_key order by first_known desc, record_key desc", (pid,)).fetchall()
            head = next((r["body"] for r in rows if r["source"] == "patients"), None)
            if head:
                names = staff_names(c); names.update({r["record_key"]: r["n"] for r in c.execute("select record_key, coalesce(body->>'name', body->>'branch') n from record where source in ('practitioners','payers','referral-offices')")})
                status = head.get("status") or ("In the hospital" if any(r["source"] == "hospital-stays" and not r["body"].get("to") for r in rows) else "On service" if any(r["source"] == "visits" and r["body"].get("status") == "done" for r in rows)
                    else "Starting" if any(r["source"] == "referrals" and r["body"].get("decision") == "Accepted" for r in rows) else "New referral")
                parts = c.execute("select part_id, source, record_key, known_at, body from part where patient_id=%s order by known_at, part_id", (pid,)).fetchall() if tab == "timeline" else []
                note(c, "read", "Patient record", pid, records=len(rows), part=tab)
        if not head:
            return refuse("Patient record", pid, 404)
        for r in rows:
            r["body"] = access.strip(g.me["role"], r["body"])
        groups = {}
        for r in rows:
            if r["source"] not in ("patients", "chart-activity"): groups.setdefault(r["source"], []).append(r)
        groups["visits"] = sorted(groups.get("visits", []), key=lambda r: r["body"].get("date", ""), reverse=True)
        if not groups["visits"]: groups.pop("visits")
        order = [k for k in words.CARE if k in groups] + sorted(k for k in groups if k not in words.CARE)
        kw = dict(tab="patients", pid=pid, head=access.strip(g.me["role"], head), status=status, tone=TONE, names=names, groups=groups, order=order, view=tab, may=sorted(access.MAY_CHANGE.get(g.me["role"], ())))
        if tab == "timeline":
            whole = {(r["source"], r["record_key"]): r["body"] for r in rows}; seen_, days = set(), {}
            for r in parts:
                k = (r["source"], r["record_key"]); e = words.event(r["source"], k not in seen_, access.strip(g.me["role"], r["body"]), whole.get(k, r["body"]), names); seen_.add(k)
                if e: days.setdefault(r["known_at"].date(), []).append((r["known_at"], e))
            return page("timeline.html", days=[(d, v[::-1]) for d, v in sorted(days.items(), reverse=True)], **kw)
        if tab == "records" and show in groups:
            return page("records.html", show=show, **kw)
        plan = next((r["body"] for r in groups.get("orders", []) if r["body"].get("diagnoses")), None); goals = ""
        if plan and "Goals:" in plan["text"]: goals = plan["text"].split("Goals:")[1].strip().rstrip(".")
        return page("chart.html", plan=plan, goals=[x.strip() for x in goals.split(";") if x.strip()], ass=(groups.get("assessments") or [None])[0],
                    unsigned=[r for r in groups.get("orders", []) if not r["body"].get("signed")], **kw)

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
        return page("log.html", tab="log", rows=rows)

    @app.get("/ai")
    def ai_page():
        if g.me["role"] != "Founder":
            return refuse("AI cost")
        with seen() as c:
            lim = c.execute("select * from ai_limit").fetchone()
            use = c.execute("select month, sum(cost) filter (where result='made') cost, count(*) filter (where result='made') made, count(*) filter (where result='stopped') stopped from ai_use group by month order by month desc").fetchall()
            month = c.execute("select coalesce(sum(cost),0) n from ai_use where result='made' and month=to_char(now(),'YYYY-MM')").fetchone()["n"]
        return page("ai.html", tab="ai", lim=lim, use=use, month=month)

    @app.errorhandler(404)
    def missing(e):
        return refuse("A page that isn't here: " + request.path[:120], code=404) if g.get("me") else redirect("/sign-in")

    return app
