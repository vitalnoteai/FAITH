"""Getting in, setting the day, being someone else, the log, AI cost, and finding things."""
import os, secrets, time
from datetime import datetime, timedelta
from urllib.parse import urlencode
from flask import request, redirect, abort, g, jsonify
from werkzeug.security import check_password_hash
from .. import db, access, people, store, words
from ..kernel import SAFE
from ..ui import desk as d
from ..ui.html import j, el, post, hidden

fails = {}
CHART_FEED = "the-chart"          # the one connection the made-up agency has: reading its chart

def help_sheet():
    return d.dialog("help", "Sign-in help", d.stack(el("p", "Your sign-in name is the one your agency gave you. For staff it's the employee number in small letters."), el("p", "Can't get in? Ask your agency's administrator. Nobody at FAITH will ever ask for your password."), el("p", "Every patient in here is made up.", cls="muted")))

def routes(app, k):
    s = k.s; NONE = "scrypt:32768:8:1$x$" + "0" * 128

    def matches(c, who_, password):
        """The person, if the name and password go together. Five wrong tries lock that name for five minutes."""
        now = time.time(); recent = [t for t in fails.get(who_, []) if now - t < 300]
        p = c.execute("select * from person where login = %s and active", (who_,)).fetchone()
        if len(recent) < 5 and check_password_hash((p or {}).get("password_hash") or NONE, password) and p:
            fails.pop(who_, None); return p, None
        fails[who_] = recent + [now]; db.log(c, p["person_id"] if p else "nobody", "refused", "Sign-in" if len(recent) < 5 else "Sign-in, locked for five minutes")
        return None, "That didn't match. Check the name and password." if len(recent) < 5 else "Too many tries. Wait five minutes."
    k.matches = matches

    # AC01
    @app.route("/sign-in", methods=["GET", "POST"])
    def sign_in():
        wrong = None
        if request.method == "POST":
            with db.connect(s) as c:
                p, wrong = matches(c, request.form.get("login", "").strip().lower()[:60], request.form.get("password", ""))
                if p:
                    t = secrets.token_urlsafe(32); device = "Phone or tablet" if any(x in request.headers.get("User-Agent", "") for x in ("Mobile", "Android", "iPad")) else "Computer"
                    c.execute("insert into session(token_hash, person_id, csrf, device, ends) values (%s,%s,%s,%s, now() + interval '12 hours')", (app.digest(t), p["person_id"], secrets.token_urlsafe(18), device)); db.log(c, p["person_id"], "signed in", "Signed in")
                    r = redirect("/"); r.set_cookie("faith_session", t, httponly=True, samesite="Strict", secure=os.environ.get("FAITH_HTTP") != "1", max_age=43200); k.dress(r, p["person_id"]); return r
        body = d.stack(d.txt("Sign in to your agency workspace.", "muted"), d.field("Agency", s["name"]), d.note(wrong, "", "warn") if wrong else "",
            el("form", d.stack(d.say("login", "Your sign-in name", autocomplete="username", autofocus=True, need=True, autocapitalize="none"), d.say("password", "Password", "password", autocomplete="current-password", need=True), el("button", "Continue", cls="btn primary")), method="post", action="/sign-in"),
            d.btn("Sign-in help", open="help"))
        return k.cover("AC01", "Welcome back", "FAITH Home Health", body, extra=[help_sheet()], code=401 if wrong else 200)

    @app.post("/sign-out")
    def sign_out():
        with k.seen() as c: k.note(c, "signed out", "Signed out"); c.execute("delete from session where token_hash = %s", (g.me["token_hash"],))
        r = redirect("/sign-in"); r.delete_cookie("faith_session"); return r

    def stopped(c):
        """When the chart last answered, if it's stopped as of the day it is now."""
        return c.execute("select case when chart_stopped <= now_at then chart_stopped end t from agency_clock").fetchone()["t"]

    # The clock and being someone else
    @app.get("/more")
    def more():
        boss = g.me["real_role"] == "Founder"
        with k.seen() as c:
            now = k.now(c); folk = c.execute("select person_id, name, role, branch from person where kind = 'person' and active order by role = 'Founder' desc, role, branch, name").fetchall() if boss else []
        me = g.me; roles = {}
        for p in folk: roles.setdefault(p["role"], []).append(p)
        who = d.panel("You", d.stack(d.sub(me["name"], f"{me['role']}{', ' + me['branch'] + ' branch' if me['branch'] and me['branch'] != 'All' else ''}"),
            d.do(f"Go back to being {me['real_name']}", "/be", person=me["signed_in"]) if me["person_id"] != me["signed_in"] else "",
            d.sheet_link("The log", "/log", "shield") if me["role"] in access.SEES_LOG else "", d.sheet_link("AI cost", "/ai", "chart") if me["role"] == "Founder" else "", d.sheet_link("The practice agency", "/practice", "message") if me["role"] == "Founder" and k.may_open("PRC") else "", d.sheet_link("The rules FAITH goes by", k.url("AD07"), "file") if k.may_open("AD07") else "", d.sheet_link("My profile and preferences", k.url("AC04"), "user") if k.may_open("AC04") else "",
            post("/sign-out", el("button", d.icon("lock", 22), "Sign out", cls="sheetButton"))))
        if not boss: return k.desk(None, d.cols(1, 1, who, ""), title="More", area="FAITH")
        jump = lambda label, add, tone="": d.do(label, "/clock", tone, day=now.date().isoformat(), time=f"{now:%H:%M}", add=add)
        day = d.panel("What day it is", d.stack(el("div", f"{now:%A, %B %-d, %Y}", cls="big"), el("div", f"{now:%-I:%M %p}", cls="cyan strong"), d.flex(jump("Next day", 1, "primary"), jump("Next week", 7), jump("Day before", -1), style="flex-wrap:wrap"),
            d.form("/clock", d.wrap("pair", d.say("day", "Go to a day", "date", now.date().isoformat(), min="2026-01-01", max="2027-12-31", need=True), d.say("time", "Time", "time", f"{now:%H:%M}")), save="Go", tone=""), d.txt("FAITH only knows what the agency knew by then.")))
        with k.seen() as c: off = stopped(c)
        down = bool(off); cut = d.panel("The chart", d.stack(d.txt(f"The chart stopped answering {off or now:%b %-d at %-I:%M %p}. Nothing from it has come in since, and every list says so." if down else "The chart is answering. Stop it to see what every list says when FAITH can't read it."),
            d.do("Start the chart again" if down else "Stop the chart", "/chart-feed", "primary" if down else "", on="yes" if down else "")))
        be = d.panel("Work as someone else", d.form("/be", el("label", el("span", "Person"), el("select", (el("optgroup", (el("option", f"{p['name']}{', ' + p['branch'] if p['branch'] else ''} ({r})", value=p["person_id"], selected=p["person_id"] == me["person_id"]) for p in ps), label=r) for r, ps in roles.items()), name="person"), cls="ask"),
            d.txt("You'll see only what that person sees. The log keeps both names."), save="Switch"))
        return k.desk(None, d.cols(1.2, 1, j(day, be), j(who, cut)), title="Day & people", area="FAITH")

    @app.post("/clock")
    def clock():
        try: t = datetime.fromisoformat(request.form["day"] + "T" + (request.form.get("time") or "23:59")) + timedelta(days=int(request.form.get("add", "0")))
        except (KeyError, ValueError, OverflowError): abort(400)
        if g.me["real_role"] != "Founder": return k.refuse("Move the clock")
        with db.as_person(s, g.me["signed_in"]) as c:
            old = k.now(c); c.execute("select set_clock(%s)", (t,)); k.note(c, "changed", "The clock", was=old.isoformat(), now=t.isoformat())
        return k.back(f"It's now {t:%A, %B %-d, %Y, %-I:%M %p}", to="/")

    @app.post("/chart-feed")
    def chart_feed():
        """The made-up chart stops answering, or starts again. What it learns while it's stopped comes in when it starts (HH-663)."""
        if g.me["real_role"] != "Founder": return k.refuse("Stop or start the chart")
        on = request.form.get("on") == "yes"
        with db.as_person(s, g.me["signed_in"]) as c:
            if bool(stopped(c)) != on: return k.back("The chart is already answering" if on else "The chart is already stopped")
            c.execute("select stop_chart(%s)", (not on,)); now = k.now(c)
            store.put(c, "connection", CHART_FEED, dict(connection_id=CHART_FEED, system="The chart", ability="Read", state="Working" if on else "Not answering", last_arrival=now.isoformat(timespec="minutes")), why="The made-up chart " + ("answers again" if on else "stopped answering")); k.note(c, "changed", "The chart " + ("answers again" if on else "stopped answering"))
        return k.back("The chart is answering again, and FAITH read what it missed" if on else "The chart has stopped answering")

    @app.post("/be")
    def be():
        if g.me["real_role"] != "Founder": return k.refuse("Work as someone else")
        want = request.form.get("person", "")
        with db.as_person(s, g.me["signed_in"]) as c:
            p = c.execute("select name, role from person where person_id = %s and kind = 'person' and active", (want,)).fetchone()
            if not p: abort(400)
            c.execute("update session set acts_as = %s, last_patient = null where token_hash = %s", (None if want == g.me["signed_in"] else want, g.me["token_hash"])); k.note(c, "changed", f"Now working as {p['name']}, {p['role']}")
        return k.back(f"You're now {p['name']}, {p['role']}", to="/")

    @app.get("/log")
    def the_log():
        if g.me["role"] not in access.SEES_LOG: return k.refuse("The log")
        with k.seen() as c: rows = c.execute("select l.*, p.name, a.name acting from log l left join person p using (person_id) left join person a on a.person_id = l.acts_as order by log_id desc limit 200").fetchall()
        tone = {"refused": "red", "changed": "warn", "read": "cyan"}
        def what(r):
            m = r["detail"] or {}; return d.sub(r["what"] + (f", {r['patient_id']}" if r["patient_id"] else ""), f"{m['was']} to {m['now']}" if "was" in m and "now" in m else "")
        t = d.table(["When", "Who", "What", "Did"], [[f"{r['at']:%b %-d, %-I:%M:%S %p}", (r["name"] or r["person_id"]) + (f" as {r['acting']}" if r["acting"] else ""), what(r), d.tag(r["did"].capitalize(), tone.get(r["did"], "mint"))] for r in rows], id="log")
        return k.desk(None, d.flush("The last 200", j(d.wrap("between", d.search_box("#log", "A name, a patient or a page"), style="padding:13px 16px"), t), "Nobody can edit or remove a line"), title="The log", area="FAITH")

    @app.get("/ai")
    def ai_page():
        if g.me["role"] != "Founder": return k.refuse("AI cost")
        with k.seen() as c:
            lim = c.execute("select * from ai_limit").fetchone(); use = c.execute("select month, sum(cost) filter (where result='made') cost, count(*) filter (where result='made') made, count(*) filter (where result='stopped') stopped from ai_use group by month order by month desc").fetchall()
            month = c.execute("select coalesce(sum(cost),0) n from ai_use where result='made' and month=to_char(now(),'YYYY-MM')").fetchone()["n"]
        p = min(100, round(100 * month / lim["stop_at"])) if lim["stop_at"] else 0; tone = "red" if month >= lim["stop_at"] else "warn" if month >= lim["tell_at"] else "mint"
        now_ = d.panel("This month", d.flex(d.ring(p, f"{p}%", tone), d.stack(el("div", f"${month:.2f}", el("span", f" of ${lim['stop_at']:g}", cls="muted"), cls="big"), d.txt(f"You hear at ${lim['tell_at']:g}. Practice runs stop at ${lim['stop_at']:g}."))))
        past = d.flush("Month by month", d.table(["Month", "Calls", "Stopped", "Cost"], [[u["month"], u["made"], u["stopped"], f"${u['cost'] or 0:.2f}"] for u in use], empty="No AI has been used yet. Nothing built so far needs any."))
        return k.desk(None, d.cols(1, 1.2, now_, past), title="AI cost", area="FAITH")

    # The finder
    @app.get("/find")
    def find():
        q = request.args.get("q", "").strip().lower()[:80]; out = []
        if k.may("patients"):
            with k.seen() as c:
                for r in c.execute("""select record_key id, body->>'first' f, body->>'last' l, body->>'birth_date' born, branch from record where source='patients'
                    and (%s = '' or lower(concat_ws(' ', body->>'first', body->>'last', body->>'first', record_key, body->>'birth_date')) like '%%' || %s || '%%') order by record_key <> coalesce(%s, ''), 3, 2 limit 8""", (q, q.replace("%", "").replace(",", ""), g.me["last_patient"])):
                    out.append(dict(kind="Patient", name=f"{r['f']} {r['l']}", under=f"Born {words.nice_day(r['born'])}, {r['branch']}", href=f"/patients/{r['id']}"))
        terms = q.split()
        for m in k.everything():
            if all(t in " ".join([m["id"], m.get("title", ""), m.get("area", ""), m.get("role", ""), m.get("purpose", "")]).lower() for t in terms):
                out.append(dict(kind="Screen", name=m["title"], under=m.get("area", ""), href=k.url(m["id"])))
        for name, href in (("New today", "/new"), ("Day & people", "/more"), ("The log", "/log"), ("AI cost", "/ai")):
            if q in name.lower() and (href == "/new" or g.me["real_role"] == "Founder" or (href == "/log" and g.me["role"] in access.SEES_LOG)): out.append(dict(kind="Page", name=name, under="", href=href))
        r = jsonify(out[:60]); r.headers.update(SAFE); return r

    @app.get("/go/<sid>")
    def go(sid):
        """Takes a menu or a tab to the right record when the address alone can't say which one."""
        m = k.live.get(sid)
        if not m: return k.refuse("A page that isn't here", code=404)
        if not k.may_open(sid): return k.refuse(m.get("title", sid))
        ctx = {x: v for x, v in request.args.items()}
        if m.get("find"):
            with k.seen() as c: more = m["find"](c, ctx)
            if more: ctx.update(more)
        u = k.live.url(sid, **ctx)
        if not u.startswith("/go/"): return redirect(u)
        if "patientId" in m["path"]: return redirect("/patients?" + urlencode({"for": sid}))
        return k.desk(sid, d.panel("Nothing to open yet", d.stack(el("p", f"There's no record for {m['title'].lower()} right now."), d.flex(d.btn("Back to today", "/", "primary")))), tabset=False)
