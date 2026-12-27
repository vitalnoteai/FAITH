"""A doctor's office or a hospital looks at what it sent (HH-705). It's a third front door: its own sign-in, its own cookie, and one page. The database knows which office somebody is
from, and office() in schema.py hands over the few fields access.FAMILY lists about the patients that office sent. Another office's sign-in finds none of them.

The page says what arrived, where it stands, and what this office still owes an answer to. It never says how a patient did, because what may be shared about results is for counsel (O13)."""
import functools, hmac, os, secrets, time
from datetime import timedelta
from urllib.parse import urlsplit
from flask import g, redirect, request
from .. import db, line, messages as m, phones, store
from ..engine.lines import many
from ..engine.partners import lately_taught
from ..ui import family as u, flow as f
from ..ui.html import Markup, el, j
from ..words import short_day
from .family import A_DAY, AN_HOUR, GOOD_FOR, IDLE, SAFE, TRIES, digits

COOKIE, DOOR, TRY, HOME, LATELY = "faith_office", "faith_office_door", "faith_office_try", "/office", 30
def seats(c, office): return [dict(r["body"], key=r["key"]) for r in store.find(c, "partner-seat", office=office)]
def stands(r):
    """Where one referral is, the way the office would ask about it."""
    if r["started"]: return "Care started", short_day(r["started"][:10]), "mint"
    if r["status"].startswith("declined"): return "Not taken", f"{r['why']}. Decided {short_day(r['decided_at'][:10])}", "warn"
    if "not admitted" in r["status"]: return "Seen, and not admitted", r["why"], "warn"
    return ("Taken", "The first visit hasn't happened yet", "cyan") if r["status"] == "accepted" else ("With our intake nurse", "Nobody has decided yet", "cyan")

def routes(app, k):
    s = k.s; agency = line.agency(s); secure = os.environ.get("FAITH_HTTP") != "1"; code_of = lambda i: f"{int(app.digest('office code ' + i), 16) % 10**6:06d}"
    def cookie(r, name, value, age=None): r.set_cookie(name, value, httponly=True, samesite="Strict", secure=secure, max_age=age, path=HOME)
    def come_in():
        g.me = g.sid = None; t = request.cookies.get(COOKIE)
        if not t: return
        with db.connect(s) as c:
            g.me = c.execute("""select f.token_hash, f.csrf, p.person_id, p.person_id signed_in, p.name, p.role, p.branch, p.office from family_session f join person p using (person_id)
                where f.token_hash = %s and f.ends > now() and f.last_used > now() - %s * interval '1 minute' and p.active and p.kind = 'office'""", (app.digest("office " + t), IDLE)).fetchone()
            if g.me: c.execute("update family_session set last_used = now() where token_hash = %s and last_used < now() - interval '1 minute'", (g.me["token_hash"],))
    @app.after_request
    def leaves_nothing(r):
        if request.path == HOME or request.path.startswith(HOME + "/"): [r.headers.setdefault(a, b) for a, b in SAFE.items()]
        return r
    def shell(title, body, csrf, name=None, dialogs=()):
        leave = u.post("/office/sign-out", el("button", f.icon("lock", 20), "Sign out", cls="action secondary"), cls="inline") if name else ""; said = u.unquote(request.cookies.get("faith_said", ""))
        top = el("header", el("a", el("img", src="/static/horizontal.svg", alt="FAITH"), href=HOME, cls="logoBtn", aria_label="FAITH, first page"), el("strong", agency, cls="org"), leave, cls="topline")
        return k.send(j(Markup("<!doctype html>"), el("html", el("head", el("meta", charset="utf-8"), el("meta", name="viewport", content="width=device-width,initial-scale=1"), el("title", f"{title} · {agency}"), el("link", rel="icon", href="/static/symbol.svg"), (el("link", rel="stylesheet", href=f"/static/{x}.css") for x in ("flow", "flow-more", "family")), el("script", "", src="/static/ui.js", defer=True)),
            el("body", el("a", "Skip to the page", href="#page", cls="skip"), el("div", top, el("main", f.wrap("pf-page stack", body), cls="workArea", id="page", tabindex="-1"), id="mainFrame", cls="oneDoor"), u.call(agency, line.PHONE), *dialogs, el("div", said, id="snack", role="status"), data_csrf=csrf), lang="en")))
    def ours(want):
        o = request.headers.get("Origin"); got = request.form.get("csrf") or ""
        return (not o or urlsplit(o).netloc == request.host) and request.headers.get("Sec-Fetch-Site") in (None, "same-origin") and want and hmac.compare_digest(got.encode(), want.encode())
    def post(path, inside=False):
        def keep(fn):
            @functools.wraps(fn)
            def go():
                come_in(); t = request.cookies.get(DOOR); want = g.me["csrf"] if g.me else None if inside else t and app.digest("office door " + t)
                return fn() if ours(want) else k.back("The page was open too long, or it wasn't one of ours. Nothing was changed.", to="/office/sign-in", again=True)
            name = "office " + path; app.add_url_rule(path, endpoint=name, view_func=go, methods=["POST"]); app.open_to_all.add(name); return fn
        return keep
    app.open_to_all |= {"office_page", "office_sign_in", "office_nowhere"}

    @app.get("/office/<path:rest>")
    def office_nowhere(rest): come_in(); return redirect(HOME if g.me else "/office/sign-in")
    @app.get("/office/sign-in")
    def office_sign_in():
        come_in()
        if g.me: return redirect(HOME)
        t = request.cookies.get(DOOR) or secrets.token_urlsafe(24); csrf = app.digest("office door " + t); g.me = dict(csrf=csrf); waiting = "code" in request.args and request.cookies.get(TRY)
        ask = u.post("/office/code", f.stack(u.field("number", "Your phone number", kind="tel", autocomplete="tel", required=True, hint="The one you gave us"), u.actions(el("button", "Send me a code", cls="action " + ("secondary" if waiting else "primary")))), cls="pf-form")
        typed = u.well(f.detail("Type the code", f"If somebody here set you up with that number, a code is on its way. It works once, for {GOOD_FOR} minutes."), u.post("/office/code/check", f.stack(el("div", u.field("code", "The six numbers", inputmode="numeric", autocomplete="one-time-code", maxlength=6, pattern="[0-9]{6}", required=True, autofocus=True), cls="pf-code"), u.actions(el("button", "Sign in", cls="action primary"))), cls="pf-form")) if waiting else ""
        body = j(f.heading("What your office sent", f"{agency} · For referring offices", ""), f.note("You're signed out", "The page sat too long, or this sign-in was closed.", "warn") if request.args.get("out") else "", f.split(f.card("Sign in", f.stack(typed, ask), foot=u.office()), f.card("Whose page this is", f.stack(f.detail("Your own sign-in", "Each person at your office signs in with their own phone. You see the patients your office sent us, and nobody else's."), f.detail("Not set up yet?", f"Call {line.PHONE} and ask for your office's page.")))))
        r = shell("Sign in", body, csrf); cookie(r, DOOR, t); return r

    @post("/office/code")
    def office_code():
        began = time.monotonic(); i = secrets.token_urlsafe(24); n = digits(request.form.get("number", "")[:30])
        with line.as_line(s) as c:
            who = [x["key"] for x in (dict(r["body"], key=r["key"]) for r in store.find(c, "partner-seat")) if len(n) >= 7 and x["number"] == n[-10:] and not x.get("ended_at")]; who = who[0] if len(who) == 1 else None
            if who:
                line.lock(c, "code " + who); had = c.execute("select count(*) filter (where made > now() - interval '1 hour') h, count(*) d from family_try where person_id = %s and kind = 'code' and made > now() - interval '1 day'", (who,)).fetchone()
                if had["h"] >= AN_HOUR or had["d"] >= A_DAY: who = None
            c.execute("insert into family_try(id, kind, person_id, ends) values (%s, 'code', %s, now() + %s * interval '1 minute')", (i, who, GOOD_FOR))
            if who: m.say("code", agency=agency, code=code_of(i)); phones.send(c, "CODE-" + app.digest(i)[:20], "text"); db.log(c, who, "changed", "Sent a sign-in code")
        time.sleep(max(0, .4 - (time.monotonic() - began))); r = redirect("/office/sign-in?code=1"); cookie(r, TRY, i, GOOD_FOR * 60); return r
    @post("/office/code/check")
    def office_code_check():
        i, typed = request.cookies.get(TRY) or "", digits(request.form.get("code", "")[:20])
        with db.connect(s) as c:
            x = c.execute("update family_try set tries = tries + 1 where id = %s and kind = 'code' and not used and ends > now() and tries < %s returning person_id, tries", (i, TRIES)).fetchone()
            if x and hmac.compare_digest(typed, code_of(i)) and x["person_id"] and c.execute("select 1 from person where person_id = %s and active and kind = 'office'", (x["person_id"],)).fetchone():
                t = secrets.token_urlsafe(32); c.execute("update family_try set used = true where id = %s", (i,)); c.execute("insert into family_session(token_hash, person_id, csrf, how, ends) values (%s, %s, %s, 'code', now() + interval '12 hours')", (app.digest("office " + t), x["person_id"], secrets.token_urlsafe(18))); db.log(c, x["person_id"], "signed in", "Signed in with a code")
                r = redirect(HOME); cookie(r, COOKIE, t, 43200); r.delete_cookie(TRY, path=HOME); r.delete_cookie(DOOR, path=HOME); return r
            if x and x["person_id"]: db.log(c, x["person_id"], "refused", "A wrong sign-in code")
        left = TRIES - x["tries"] if x else 0; return k.back(f"That code didn't work. {many(left, 'try')} left." if left else "That code can't be used any more. Ask for another one.", to="/office/sign-in?code=1" if left else "/office/sign-in", again=True)
    @post("/office/sign-out", inside=True)
    def office_out():
        with db.connect(s) as c: c.execute("delete from family_session where token_hash = %s", (g.me["token_hash"],)); db.log(c, g.me["person_id"], "signed out", "Signed out")
        r = redirect("/office/sign-in"); r.delete_cookie(COOKIE, path=HOME); return r

    @app.get("/office")
    def office_page():
        come_in()
        if not g.me: r = redirect("/office/sign-in" + ("?out=1" if request.cookies.get(COOKIE) else "")); r.delete_cookie(COOKIE, path=HOME); return r
        k.fresh(); every = request.args.get("all") == "1"
        with db.as_person(s, g.me["person_id"]) as c:
            get = lambda source: [dict(r["body"], key=r["key"], patient=r["patient"]) for r in c.execute("select * from office(%s)", (source,))]; now = k.now(c)
            refs, names, asked = sorted(get("referral-line"), key=lambda r: r["came"], reverse=True), {x["patient"]: f"{x['first']} {x['last']}" for x in get("patients")}, sorted((q for q in get("outside-request") if not q.get("answered_at")), key=lambda q: q["sent_at"]); db.log(c, g.me["person_id"], "read", "What their office sent")
        with line.as_line(s) as c: o = store.get(c, "referral-offices", g.me["office"]); rep = k.names(c).get(o["rep"], "the office"); taught = lately_taught([r["body"] for r in store.find(c, "loop-lesson", office=g.me["office"])], g.me["office"])
        since = (now - timedelta(LATELY)).isoformat(); late = [r for r in refs if r["came"] >= since]; shown = refs if every else late; wait = [r for r in refs if stands(r)[2] == "cyan"]; name = o["name"].replace(" (made up)", "")
        def one(r): t, under, tone = stands(r); return el("li", el("div", f.detail(names.get(r["patient"], "A patient"), f"You sent this {short_day(r['came'][:10])}"), f.wrap("detail", f.pill(t, tone), f.wrap("small muted", under)), cls="of-row"))
        ask = f.stack(*[f.wrap("well", f.stack(f.detail(names.get(q["patient"], "A patient"), f"Asked {short_day(q['sent_at'][:10])} by {(q.get('our_owner') or {}).get('name', 'our intake desk')}"), el("p", q["words"], cls="of-ask"))) for q in asked], u.dim("Answer on your own letterhead, the way you usually send us pages. This page can't take a signature.")) if asked else f.detail("Nothing", "You don't owe us an answer today.")
        body = j(f.heading(name, f"Signed in as {g.me['name']} · {now:%b} {now.day}, {now:%-I:%M %p}", u.office()), f.wrap("stack", f.split(
            f.card("Your patients" if every else f"Sent in the last {LATELY} days", el("ul", (one(r) for r in shown), cls="pf-list of-list") if shown else f.detail("Nothing in the last month", "Older ones are one press away."), foot=f.button(f"Only the last {LATELY} days" if every else f"All {len(refs)} you've sent", "/office" if every else "/office?all=1", ico="users") if len(refs) != len(late) else None),
            f.stack(f.card("We're waiting on you", ask), f.card("Still with us", f.stack(f.detail(many(len(wait), "patient"), "Sent, and care hasn't started yet") if wait else f.detail("Nobody", "Everyone you sent has started, or you've had an answer."))), f.card("About the pages you send", f.stack(*[f.detail(x["change"], f"From our clinical lead, {short_day(x['at'])}") for x in taught])) if taught else "", f.card("Who to call", f.stack(f.detail(rep, "Looks after your office"), u.dim("This page shows what you sent and where it stands. It doesn't show how anyone's care is going. Ask the nurse for that.")))))))
        return shell(name, body, g.me["csrf"], g.me["name"])
