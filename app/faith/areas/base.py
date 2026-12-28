"""Getting in, setting the day, being someone else, the log, AI cost, and finding things."""
import os, secrets, threading, time
from datetime import datetime, timedelta
from urllib.parse import urlencode
from flask import request, redirect, abort, g, jsonify
from werkzeug.security import check_password_hash
from .. import db, access, outage, people, store, words, navigation
from ..day_refresh import DayRefresh
from ..kernel import SAFE
from ..ui import desk as d
from ..ui.html import j, el, post, hidden

fails = {}
_login_locks = [threading.Lock() for _ in range(64)]
CHART_FEED = "the-chart"          # the one connection the made-up agency has: reading its chart

def help_sheet():
    return d.dialog("help", "Sign-in help", d.stack(el("p", "Your sign-in name is the one your agency gave you. For staff it's the employee number in small letters."), el("p", "Can't get in? Ask your agency's administrator. Nobody at FAITH will ever ask for your password."), el("p", "Every patient in here is made up.", cls="muted")))

def routes(app, k):
    s = k.s; NONE = "scrypt:32768:8:1$x$" + "0" * 128
    refresh = DayRefresh(s) if s.get("shape") else None

    def matches(c, who_, password):
        """The person, if the name and password go together. Five wrong tries lock that name for five minutes."""
        if "\0" in who_ or len(password) > 1024 or "\0" in password:
            return None, "That didn't match. Check the name and password."
        key = (s["slug"], who_)
        with _login_locks[hash(key) % len(_login_locks)]:
            now = time.monotonic()
            recent = [t for t in fails.get(key, []) if now - t < 300]
            p = c.execute("select * from person where login = %s and active and kind = 'person'", (who_,)).fetchone()
            if len(recent) >= 5:
                db.log(c, p["person_id"] if p else "nobody", "refused", "Sign-in, locked for five minutes")
                return None, "Too many tries. Wait five minutes."
            if check_password_hash((p or {}).get("password_hash") or NONE, password) and p:
                fails.pop(key, None)
                if p["first_until"] and c.execute("select %s <= clock_timestamp() late", (p["first_until"],)).fetchone()["late"]:
                    return None, "That first password ran out. Ask whoever gave it to you for a new one."
                return p, None
            if len(fails) > 5000:          # names nobody has can be tried without end, so the old ones go
                for x in [x for x, l in list(fails.items()) if now - l[-1] >= 300]: fails.pop(x, None)
            fails[key] = recent + [now]          # a name nobody has locks the same way, or the answer would say which names are real
            db.log(c, p["person_id"] if p else "nobody", "refused", "Sign-in")
            return None, "That didn't match. Check the name and password."
    k.matches = matches

    def signed_in(c, p):
        """The page they land on, with a session of their own."""
        t = secrets.token_urlsafe(32); device = "Phone or tablet" if any(x in request.headers.get("User-Agent", "") for x in ("Mobile", "Android", "iPad")) else "Computer"
        c.execute("insert into session(token_hash, person_id, csrf, device, ends) values (%s,%s,%s,%s, now() + interval '12 hours')", (app.digest(t), p["person_id"], secrets.token_urlsafe(18), device)); db.log(c, p["person_id"], "signed in", "Signed in")
        r = redirect("/"); r.set_cookie("faith_session", t, httponly=True, samesite="Strict", secure=os.environ.get("FAITH_HTTP") != "1", max_age=43200); k.dress(r, p["person_id"]); return r
    k.signed_in = signed_in

    # AC01
    @app.route("/sign-in", methods=["GET", "POST"])
    def sign_in():
        wrong = None
        if request.method == "POST":
            with db.connect(s, "owner") as c:
                p, wrong = matches(c, request.form.get("login", "").strip().lower()[:60], request.form.get("password", ""))
                # Lock after the expensive check. A concurrent reset or departure must
                # either see and revoke this session or prevent it from being made.
                if p:
                    if c.execute("""select 1 from person where person_id = %s and active and password_hash = %s
                                    and (first_until is null or first_until > clock_timestamp()) for update""",
                                 (p["person_id"], p["password_hash"])).fetchone():
                        return signed_in(c, p)
                    wrong = "Your sign-in changed. Try again."
        body = d.stack(d.txt("Practice workspace · Fictional patients only", "muted"), d.field("Agency", s["name"]), d.note(wrong, "", "warn") if wrong else "",
            el("form", d.stack(d.say("login", "Username", autocomplete="username", autofocus=True, need=True, autocapitalize="none"), d.say("password", "Password", "password", autocomplete="current-password", need=True), el("button", "Sign in", cls="btn primary")), method="post", action="/sign-in"),
            d.btn("Email the owner a password link", "/owner/request") if s.get("owner_email_enabled") else "",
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
            d.sheet_link("The log", "/log", "shield") if me["role"] in access.SEES_LOG else "", d.sheet_link("AI cost", "/ai", "chart") if me["role"] == "Founder" else "", d.sheet_link("The practice agency", "/practice", "message") if me["role"] == "Founder" and k.may_open("PRC") else "", d.sheet_link("Agency rules", k.url("AD07"), "file") if k.may_open("AD07") else "", d.sheet_link("My profile and preferences", k.url("AC04"), "user") if k.may_open("AC04") else "",
            post("/sign-out", el("button", d.icon("lock", 22), "Sign out", cls="sheetButton"))))
        if not boss: return k.desk(None, d.cols(1, 1, who, ""), title="More", area="FAITH")
        jump = lambda label, add, tone="": d.do(label, "/clock", tone, day=now.date().isoformat(), time=f"{now:%H:%M}", add=add)
        progress = ""
        if refresh and request.args.get("day") == "changed":
            progress = d.stack(el("div", "Updating the lists. You can pick another day while you wait.",
                                  role="status", data_clock=now.isoformat()), d.btn("Open My day", "/"))
        day = d.panel("Practice date and time", d.stack(el("div", f"{now:%A, %B %-d, %Y}", cls="big"), el("div", f"{now:%-I:%M %p}", cls="cyan strong"), progress, d.flex(jump("Next day", 1, "primary"), jump("Next week", 7), jump("Day before", -1), style="flex-wrap:wrap"),
            d.form("/clock", d.wrap("pair", d.say("day", "Go to a day", "date", now.date().isoformat(), min="2026-01-01", max="2027-12-31", need=True), d.say("time", "Time", "time", f"{now:%H:%M}")), save="Go", tone=""), d.txt("FAITH only knows what the agency knew by then.")))
        with k.seen() as c: off = stopped(c); spots = c.execute("select place_id, name, clock_at, saved_by from place where name not like 'Before the scene: %%' order by place_id desc limit 12").fetchall()
        saved = d.panel("Saved checkpoints", d.stack(d.txt("Save where you are, try something, and come back. Going back sets aside everything written since. Nothing is deleted, and the log keeps all of it."),
            d.form("/place", d.say("name", "Checkpoint name", need=True, maxlength=60, hint="Like: Virgil, the day before his discharge"), save="Save checkpoint"),
            *[d.row(d.sub(x["name"], f"{x['clock_at']:%A, %b %-d, %-I:%M %p}"), d.btn("Start over" if x["saved_by"] == "FAITH-LOADER" else "Go back", open=f"place-{x['place_id']}")) for x in spots]))
        sure = [d.dialog(f"place-{x['place_id']}", "Start over?" if x["saved_by"] == "FAITH-LOADER" else f"Go back to {x['name']}?", d.form(f"/place/{x['place_id']}/back", d.txt(f"It will be {x['clock_at']:%A, %B %-d, %-I:%M %p} again. Everything anybody wrote in this practice agency since then is set aside, for every patient. If you may want it, save this place first."), save="Start over" if x["saved_by"] == "FAITH-LOADER" else "Go back")) for x in spots]
        down = bool(off); cut = d.panel("The chart", d.stack(d.txt(f"The chart stopped answering {off or now:%b %-d at %-I:%M %p}. Nothing from it has come in since, and every list says so." if down else "The chart is answering. Stop it to see what every list says when FAITH can't read it."),
            d.do("Start the chart again" if down else "Stop the chart", "/chart-feed", "primary" if down else "", on="yes" if down else "")))
        be = d.panel("Switch staff role", d.form("/be", el("label", el("span", "Person"), el("select", (el("optgroup", (el("option", f"{p['name']}{', ' + p['branch'] if p['branch'] else ''} ({r})", value=p["person_id"], selected=p["person_id"] == me["person_id"]) for p in ps), label=r) for r, ps in roles.items()), name="person"), cls="ask"),
            d.txt("You'll see only what that person sees. The log keeps both names."), save="Switch role"), id="staff-role")
        return k.desk(None, d.cols(1.2, 1, j(day, be, saved), j(who, cut)), dialogs=sure, title="Practice date and staff roles", area="FAITH")

    @app.post("/clock")
    def clock():
        try: t = datetime.fromisoformat(request.form["day"] + "T" + (request.form.get("time") or "23:59")) + timedelta(days=int(request.form.get("add", "0")))
        except (KeyError, ValueError, OverflowError): abort(400)
        if g.me["real_role"] != "Founder": return k.refuse("Move the clock")
        if t.tzinfo is not None or not 2026 <= t.year <= 2027: abort(400)
        with db.as_person(s, g.me["signed_in"]) as c:
            c.execute("select pg_advisory_xact_lock(72701)")
            old = k.now(c); c.execute("select set_clock(%s)", (t,)); k.note(c, "changed", "The clock", was=old.isoformat(), now=t.isoformat())
        if refresh: refresh.request()
        return k.back(f"It's now {t:%A, %B %-d, %Y, %-I:%M %p}", to="/more?day=changed" if refresh else "/")

    @app.get("/clock/status")
    def clock_status():
        if g.me["real_role"] != "Founder" or not refresh: abort(403)
        state = refresh.state()          # asked before the row, or work that ends in between looks like work that stopped
        with db.as_person(s, g.me["signed_in"]) as c:
            row = c.execute("select now_at, at_clock from agency_clock cross join worked_state").fetchone()
        if state == "idle":
            state = "ready" if row["at_clock"] == row["now_at"] else "unavailable"
        r = jsonify(day=row["now_at"].isoformat(), state=state)
        r.headers["Cache-Control"] = "no-store"
        return r

    @app.post("/place")
    def save_a_place():
        """HH-727. He can save his place, go back to it, or start over."""
        name = " ".join(request.form.get("name", "").split())[:60]
        if g.me["real_role"] != "Founder": return k.refuse("Save a place")
        if not name: return k.back("Give the place a name, so you know it later.", to="/more", again=True)
        with db.as_person(s, g.me["signed_in"]) as c: n = c.execute("select save_place(%s) n", (name,)).fetchone()["n"]; k.note(c, "changed", "Saved a place", None, place=n, called=name)
        return k.back(f"Saved as {name}. You can come back to it from here.", to="/more")

    @app.post("/place/<int:place>/back")
    def go_back_to_a_place(place):
        if g.me["real_role"] != "Founder": return k.refuse("Go back to a place")
        with db.as_person(s, g.me["signed_in"]) as c:
            c.execute("select pg_advisory_xact_lock(727)"); n = c.execute("select go_to_place(%s) n", (place,)).fetchone()["n"]
            if n is None: return k.refuse("A saved place", None, 404)
            now = k.now(c); k.note(c, "changed", "Went back to a saved place", None, place=place, set_aside=n)
        return k.back(f"It's {now:%A, %B %-d, %-I:%M %p} again. {n:,} {'thing' if n == 1 else 'things'} written since {'is' if n == 1 else 'are'} set aside.", to="/more")

    @app.post("/chart-feed")
    def chart_feed():
        """The made-up chart stops answering, or starts again. What it learns while it's stopped comes in when it starts (HH-663)."""
        if g.me["real_role"] != "Founder": return k.refuse("Stop or start the chart")
        on = request.form.get("on") == "yes"
        with db.as_person(s, g.me["signed_in"]) as c:
            if bool(stopped(c)) != on: return k.back("The chart is already answering" if on else "The chart is already stopped")
            got = outage.start(k, c, g.me["signed_in"]) if on else outage.stop(c, g.me["signed_in"]); now = k.now(c)          # what was written here meanwhile is matched, and the notes that waited go (HH-691)
            store.put(c, "connection", CHART_FEED, dict(connection_id=CHART_FEED, system="The chart", ability="Read", state="Working" if on else "Not answering", last_arrival=now.isoformat(timespec="minutes")), why="The made-up chart " + ("answers again" if on else "stopped answering")); k.note(c, "changed", "The chart " + ("answers again" if on else "stopped answering"))
        if on and got["open"]: return k.back(f"The chart is answering again, and FAITH read what it missed. {got['open']} {'visit says' if got['open'] == 1 else 'visits say'} two different things, so somebody has to say which is right.", to=k.url("DWN"))
        return k.back("The chart is answering again, and FAITH read what it missed" if on else "The chart has stopped answering", to=k.url("DWN") if request.form.get("there") == "DWN" else None)

    @app.post("/be")
    def be():
        if g.me["real_role"] != "Founder": return k.refuse("Work as someone else")
        want = request.form.get("person", "")
        with db.as_person(s, g.me["signed_in"]) as c:
            p = c.execute("select name, role from person where person_id = %s and kind = 'person' and active", (want,)).fetchone()
            if not p: abort(400)
            c.execute("update session set acts_as = %s, last_patient = null where token_hash = %s", (None if want == g.me["signed_in"] else want, g.me["token_hash"])); k.note(c, "changed", f"Now working as {p['name']}, {p['role']}")
        return k.back(f"You're now {p['name']}, {p['role']}", to="/field" if request.form.get("there") == "phone" else "/")

    @app.get("/log")
    def the_log():
        if g.me["role"] not in access.SEES_LOG: return k.refuse("The log")
        with k.seen() as c: rows = c.execute("select l.*, p.name, a.name acting from log l left join person p using (person_id) left join person a on a.person_id = l.acts_as where " + access.LOG_OPEN + " order by log_id desc limit 200").fetchall()
        tone = {"refused": "red", "changed": "warn", "read": "cyan"}
        def what(r):
            m = r["detail"] or {}; return d.sub(r["what"] + (f", {r['patient_id']}" if r["patient_id"] else ""), f"{m['was']} to {m['now']}" if "was" in m and "now" in m else "")
        t = d.table(["When", "Who", "What", "Did"], [[f"{r['at']:%b %-d, %-I:%M:%S %p}", (r["name"] or r["person_id"]) + (f" as {r['acting']}" if r["acting"] else ""), what(r), d.tag(r["did"].capitalize(), tone.get(r["did"], "mint"))] for r in rows], id="log")
        return k.desk(None, d.flush("The last 200", j(d.wrap("between", d.search_box("#log", "A name, a patient or a page"), style="padding:13px 16px"), t), "Saved activity cannot be edited or deleted"), title="The log", area="FAITH")

    @app.get("/ai")
    def ai_page():
        if g.me["role"] != "Founder": return k.refuse("AI cost")
        with k.seen() as c:
            lim = c.execute("select * from ai_limit").fetchone(); use = c.execute("select month, sum(cost) filter (where result='made') cost, count(*) filter (where result='made') made, count(*) filter (where result='stopped') stopped from ai_use where month not like 'scene %' group by month order by month desc").fetchall()
            month = c.execute("select coalesce(sum(cost),0) n from ai_use where result='made' and month=to_char(now(),'YYYY-MM')").fetchone()["n"]
        limit = lim["stop_at"]
        remaining = max(0, limit - month)
        rate = float(100 * month / limit) if limit else None
        tone = "red" if not remaining else "warn" if month >= lim["tell_at"] else "mint"
        dial = d.ring(rate, d.rate_label(rate), tone) if rate is not None else ""
        now_ = d.panel("This month", d.flex(dial, d.stack(
            el("b", f"${remaining:.2f} remaining" if remaining else "Spending limit reached", cls="big"),
            d.txt(f"${month:.2f} spent of ${limit:g}"),
            d.txt(f"You hear at ${lim['tell_at']:g}. Practice runs stop at ${limit:g}."))))
        past = d.flush("Month by month", d.table(["Month", "Calls", "Stopped", "Cost"], [[u["month"], u["made"], u["stopped"], f"${u['cost'] or 0:.2f}"] for u in use], empty="No AI has been used yet. Nothing built so far needs any."))
        return k.desk(None, d.cols(1, 1.2, now_, past), title="AI cost", area="FAITH")

    @app.get("/tools")
    def tools():
        panels = []
        for group, links in navigation.groups(k):
            choices = [el("a", d.icon(ico, 20), el("span", label), d.icon("chevron", 17),
                          href=url, data_row=True, data_terms=words, cls="tool-link")
                       for _, label, ico, words, url in links]
            panels.append(el("section", el("h2", group), choices, cls="tool-group"))
        with k.seen() as c: k.note(c, "read", "Browse tools")
        search = d.search_box("#tool-groups", "Search tools or tasks")
        return k.desk(None, j(search, d.wrap("tool-grid", panels, id="tool-groups")),
                      title="Browse tools", area=g.me["role"], tabset=False)

    # The finder
    @app.get("/find")
    def find():
        q = request.args.get("q", "").strip().lower()[:80]; out = []; more = False
        if k.may("patients"):
            with k.seen() as c:
                for r in c.execute("""select record_key id, body->>'first' f, body->>'last' l, body->>'birth_date' born, branch from record where source='patients'
                    and (%s = '' or lower(concat_ws(' ', body->>'first', body->>'last', body->>'first', record_key, body->>'birth_date')) like '%%' || %s || '%%') order by record_key <> coalesce(%s, ''), 3, 2 limit 9""", (q, q.replace("%", "").replace(",", ""), g.me["last_patient"])):
                    if len(out) == 8: more = bool(q); break
                    out.append(dict(group="Patients", kind="Patient", name=f"{r['f']} {r['l']}", under=f"Born {words.nice_day(r['born'])}, {r['branch']}", href=f"/patients/{r['id']}"))
                if q and k.may("visits") and out:          # their next visits, for the patients who matched
                    now = k.now(c); who = {x["href"].rsplit("/", 1)[1]: x["name"] for x in out}
                    for r in c.execute("select record_key id, patient_id pid, body from record where source = 'visits' and patient_id = any(%s) and body->>'date' between %s and %s and body->>'status' = 'scheduled' order by body->>'date', coalesce(body->>'planned_start', body->>'start', '9'), record_key limit 6", (list(who), now.date().isoformat(), (now.date() + timedelta(7)).isoformat())):
                        b = r["body"]; at = b.get("start") or b.get("planned_start"); out.append(dict(group="Visits", kind="Visit", name=f"{who[r['pid']]}, {words.VISIT.get(b['visit_type'], 'visit').lower()}", under=words.short_day(b["date"]) + (f", {datetime.fromisoformat(at):%-I:%M %p}" if at else ", no time yet"), href=k.url("CM05", id=r["id"]) or f"/patients/{r['pid']}/timeline"))
        terms = q.split()
        listed = {"/"}
        for group, items in navigation.groups(k):
            for key, label, _, words_, url in items:
                if all(t in f"{label} {words_} {group}".lower() for t in terms):
                    out.append(dict(group="Screens", kind="Page", name=label, under=group, href=url))
                    listed.add(url)
        for m in k.everything():
            # A staffing comparison only makes sense from a selected chart.
            if m["id"] == "IN01": continue
            if all(t in " ".join([m["id"], m.get("title", ""), m.get("area", ""), m.get("purpose", "")]).lower() for t in terms):
                url = navigation.destination(k, m["id"])
                if url and url not in listed:
                    out.append(dict(group="Screens", kind="Screen", name=m["title"], under=m.get("area", ""), href=url))
                    listed.add(url)
        out += [dict(group="Commands", kind="Command", name=name, under=under, does=does) for name, under, does in (("Change text size", "Larger or standard text on every page", "text"), ("Print this page", "On paper, the way it looks now", "print"), ("Read the guide to this page", "What it's for and how it behaves", "guide"), ("Lock this screen", "Your password opens it again", "lock")) if q and all(t in f"{name} {under}".lower() for t in terms)]
        r = jsonify(out); r.headers.update(SAFE); r.headers["X-More"] = "yes" if more else "no"; return r

    @app.get("/still")
    def still():
        """Whether the page somebody has open is still theirs to see: the same person, job and branch it was made for, and the same patient open to them (ST03). It says yes or no and never why, and asking doesn't count as using the session."""
        pid = request.args.get("patient", "")[:40]; ok = request.args.get("mark") == k.mark() and not g.me["locked"]
        if ok and pid and k.may("patients"):
            with k.seen() as c: ok = c.execute("select 1 from part where source = 'patients' and patient_id = %s limit 1", (pid,)).fetchone() is not None
        r = jsonify(dict(ok=ok)); r.headers.update(SAFE); return r

    @app.get("/go/<sid>")
    def go(sid):
        """Takes a menu or a tab to the right record when the address alone can't say which one."""
        m = k.live.get(sid)
        if not m: return k.refuse("A page that isn't here", code=404)
        if not k.may_open(sid): return k.refuse(m.get("title", sid))
        ctx = {x: v for x, v in request.args.items()}
        if sid == "CM02" and not ctx.get("patientId"): return redirect(navigation.destination(k, "CM02"))
        if sid == "ME02": return redirect("/measures")
        if sid in navigation.NOTE_SCREENS and not ctx.get("visitId"):
            return redirect("/my/visit-notes" + ("?" + urlencode({"patient": ctx["patientId"]}) if ctx.get("patientId") else ""))
        if sid in ("IN01", "IN02") and not ctx.get("patientId") and k.may_open("OP09"):
            return redirect(navigation.destination(k, sid))
        if m.get("find"):
            k.fresh()          # the record is picked from what was worked out, so it has to be for the day it says
            with k.seen() as c: more = m["find"](c, ctx)
            if more: ctx.update(more)
        u = k.live.url(sid, **ctx)
        if not u.startswith("/go/"): return redirect(u)
        if "patientId" in m["path"]: return redirect("/patients?" + urlencode({"for": sid}))
        return k.desk(sid, d.panel("Nothing to open yet", d.stack(el("p", f"There's no record for {m['title'].lower()} right now."), d.flex(d.btn("Back to today", "/", "primary")))), tabset=False)
