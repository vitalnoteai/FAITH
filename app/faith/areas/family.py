"""The patient's and the family's own pages, PF01 to PF08. It's a second front door, and nothing about it is shared with the staff's: its own sign-in, its own cookie and its own
sessions, so a sign-in at one door is a stranger at the other. Nobody types an address to say whose pages these are. The database knows, and family() in schema.py hands over the
few fields access.FAMILY lists about that one patient. A helper gets the visits and nothing else.

Whatever somebody does here goes the way a text does, through line.py: written down first, checked for danger, then put with whoever has to act. HH-543, 544, 549, 551, 578, 581, 614, 615."""
import functools, hmac, os, re, secrets, time
from datetime import date, datetime
from urllib.parse import quote, urlsplit
from flask import g, jsonify, redirect, request
from .. import db, engine, line, messages as m, passkeys, phones, store
from ..kernel import SAFE
from ..rules import library
from ..ui import desk, family as u, flow
from ..ui.html import el, hidden, j, post
from ..words import dollars, short_day
from .denials import later
from .gaps import cents

COOKIE, DOOR, TRY = "faith_family", "faith_door", "faith_try"
IDLE, GOOD_FOR, TRIES, AN_HOUR, A_DAY, INVITED = 30, 10, 5, 3, 10, 7          # minutes a page may sit, minutes a code lasts, tries on one code, codes in an hour and in a day, days an invitation stands
HOME = {"Patient": "/family/visits", "Helper": "/family/helping"}
VISIT = {"SN": "Nursing visit", "PT": "Physical therapy visit", "OT": "Occupational therapy visit", "ST": "Speech therapy visit", "AIDE": "Aide visit", "MSW": "Social work visit"}
WHO = {"RN": "Your visiting nurse", "LPN": "Your visiting nurse", "PT": "Your physical therapist", "PTA": "Your physical therapy assistant", "OT": "Your occupational therapist", "COTA": "Your occupational therapy assistant", "ST": "Your speech therapist", "AIDE": "Your home health aide", "MSW": "Your social worker"}
COMES = {"SN": "A nurse", "PT": "A physical therapist", "OT": "An occupational therapist", "ST": "A speech therapist", "AIDE": "A home health aide", "MSW": "A social worker"}
DESK = {"Scheduler": "the scheduling desk", "Supply clerk": "the supply desk", "Billing lead": "the billing office", "Patient care manager": "a patient care manager", "Nurse": "a nurse", "Intake coordinator": "the intake desk", "Privacy officer": "the privacy officer"}
CHANGES = {"later": ("Later the same day", "another time"), "earlier": ("Earlier the same day", "another time"), "day": ("Another day this week", "another time"), "cancel": ("I can't make this one", "cancel"), "no": ("I don't want this visit", "no visit"), "call": ("Please call me about it", "call me")}          # five ways to answer, and each goes somewhere different (HH-549)
OPEN = ("open", "accepted", "doing", "reopened"); PRINT = ("Standard print", "Large print", "High contrast"); SPEAK = ("English", "Spanish", "Vietnamese", "Another language"); TIES = ("Daughter", "Son", "Spouse", "Neighbor", "Friend", "Someone else")
GUIDE = {"PF01": ("Your visits, one at a time. Say whether a time works, or ask for another.", "You, and a helper you named. A visit says Confirmed only after you, the clinician and the schedule all agree."), "PF02": ("The visits of the person you help. You can answer for them.", "They can see what you answered. You can't see their notes, messages or bills."), "PF03": ("Write to the people who take care of you, and see how far each message got.", "You and the agency. A helper can't open this."),
    "PF04": ("What your care is for, in plain words, from the plan your doctor signed.", "You and the agency. A helper can't open this."), "PF05": ("Ask for supplies or a refill, and see how far it got.", "You and the agency. A step is marked done only when the record shows it."), "PF06": ("Ask about a bill or about help paying.", "You and the agency. A helper can't open this."), "PF07": ("Who can see your visits, how you're reached, and how you sign in.", "Only you."), "PF08": ("Sign in to see your visits, or say you got an invitation by mistake.", "Nobody's name shows here.")}
PHONE = line.PHONE.replace("-", "\u2011")          # the same number, and it never breaks across two lines
digits = lambda t: "".join(x for x in str(t or "") if x.isdigit())[-10:]
one = lambda name, most=450: " ".join(request.form.get(name, "").split())[:most]
def ends(number): n = digits(number); return f"ending in {n[-4:]}" if len(n) >= 4 else "not on file"
def flat(b, *p):
    for x in p: b = (b or {}).get(x)
    return b

# ---- What the record says, through their own eyes

def mine(c, source, as_=None): return [dict(r["body"], key=r["key"], first_known=r["first_known"], last_known=r["last_known"]) for r in c.execute("select * from family(%s, %s)", (source, as_))]
def talk(c): return sorted(mine(c, "conversation"), key=lambda x: (str(x.get("sent_at") or x["first_known"]), x["about"].get("seq") or 0, x["first_known"]))
def requests(c):
    """Their requests, in the order they asked. Two can land in the same second, and then the message each came from says which was first."""
    n = {x["key"]: i for i, x in enumerate(talk(c))}; return sorted(mine(c, "promise"), key=lambda p: (p["first_known"], n.get(flat(p, "came_from", "entry"), -1)))
def visits(c, now, as_=None):
    """Yesterday to eight days out. Each says where it stands, from the three yeses and nothing else (HH-551)."""
    went = {v["key"]: v for v in mine(c, "visits", as_)}; out = []
    for v in mine(c, "visit-yes", as_): v.update(arrived=went.get(v["key"], {}).get("arrived"), left=went.get(v["key"], {}).get("left")); v["says"], v["tone"], v["may"] = stands(v, now); out.append(v)
    return sorted(out, key=lambda v: (v["date"], (v["window"] or ["9"])[0], v["key"]))
def stands(v, now):
    """(what the pill says, its color, what they may still do about it: yes, change or nothing)."""
    y = v["patient_yes"] or {}; at = now.isoformat(); past = v["date"] < at[:10] or bool(v["window"]) and v["window"][1] < at[:16]
    if v["status"] == "done" or v["left"]: return "Done", "mint", ()
    if v["arrived"]: return "In progress", "mint", ()
    if v["status"] != "scheduled": return "Didn't happen", "muted", ()
    if past: return "Time has passed", "warn", ()
    if y.get("said") in ("another time", "can't", "no"): return "Change requested", "cyan", ("change",)
    if flat(v, "facts", "confirmed"): return "Confirmed", "mint", ("change",)
    if y.get("said") == "yes" and y.get("good") == "yes": return "Reply received", "cyan", ("change",)
    return ("Please reply", "warn", ("yes", "change")) if v["window"] else ("No time yet", "muted", ("change",))
def person_has(p, now):
    """Who has something they asked for. A name with no yes behind it says so."""
    who, at = flat(p, "has_it", "name"), flat(p, "has_it", "at"); seat = DESK.get(flat(p, "has_it", "seat"), "the office")
    return f"{who} has it." if who and (at or p["state"] in ("accepted", "doing")) else f"It's with {who}, who hasn't said they have it yet." if who else f"It's with {seat}. Nobody there has taken it yet."
def answer_by(p, now): return f"An answer is due by {u.due(p['due']['by'], now)}." if flat(p, "due", "by") else ""
def written_by(p, now):
    """A correction has two days on it: when somebody talks with them, and the last day the rule gives the office to say yes or no in writing (45 CFR 164.526)."""
    came = p.get("first_known") or now.isoformat(); d = library.starting().due("record-correction", datetime.fromisoformat(str(came)[:19]).date()); d = getattr(d, "date", lambda: d)()
    return (f"Somebody talks with you by {u.due(p['due']['by'], now)}. " if flat(p, "due", "by") else "") + f"The yes or no in writing is due by {d:%B} {d.day}."
def may_see(h): return bool(h) and h.get("state") not in ("ended", "wrong number") and bool({"visits", "everything"} & set(h.get("may_hear_about") or []))
def goal(c):
    """(what matters to them, whose words those are). Their own words first. What a nurse wrote about them says so."""
    own = next((x for x in reversed(talk(c)) if flat(x, "about", "direction") == "In" and flat(x, "about", "goal")), None); g_ = next((x for x in reversed(mine(c, "episode-goal")) if not x.get("ended")), None) or {}; said = g_.get("said")
    if own: return own["words"], f"Your words, {short_day(own['sent_at'])}"
    if said: w = re.sub(r"^(She|He|They) wants? to ", "", said["words"]); return w[0].upper() + w[1:], f"The way your nurse, {said['who']}, wrote it {short_day(said['at'])}"
    return (g_["words"][0], f"From your plan of care, {short_day(g_['started'])}") if g_.get("words") else (None, None)
def urgent(c, now):
    """The words to call 911 stay on every page until somebody closes it, past midnight too, with who has it (HH-581). Nothing here ever says help is on the way."""
    e = next((e for e in reversed(mine(c, "emergency")) if not e.get("ended")), None)
    if not e or flat(e, "tried_and_left", "hush"): return ""          # a red box on this phone would tell whoever picks it up
    x = next((x for x in talk(c) if x["key"] == flat(e, "tried_and_left", "entry")), {}); what = f"{x['from_whom']['name']}'s message" if flat(x, "from_whom", "who") == "helper" else "your message"
    who = flat(e, "has_her", "name"); return flow.wrap("note warn pf-urgent", el("strong", "This could be an emergency. Call 911 now."), el("p", f"Don't wait for us. {who} at the agency has {what}." if who else f"Don't wait for us. We're calling you too, and nobody at the agency has said yet that they have {what}."), u.button("Call 911", "tel:911", "danger", "phone"), role="alert")

def routes(app, k):
    s = k.s; agency = line.agency(s); secure = os.environ.get("FAITH_HTTP") != "1"
    code_of = lambda id_: f"{int(app.digest('code ' + id_), 16) % 10**6:06d}"          # worked out from the key only this server has, so a code is never written down anywhere
    def cookie(r, name, value, age=None): r.set_cookie(name, value, httponly=True, samesite="Strict", secure=secure, max_age=age, path="/family")
    def eyes(): return db.as_person(s, g.me["person_id"])
    def note(c, did, what, patient=None, **d): db.log(c, g.me["person_id"], did, what, patient or g.me.get("patient"), **d)

    # ---- The door

    @app.after_request
    def leaves_nothing_behind(r):
        """No browser keeps a copy of anything from this door, so the back button on a shared phone shows nothing after they sign out."""
        if request.path == "/family" or request.path.startswith("/family/"): [r.headers.setdefault(a, b) for a, b in SAFE.items()]
        return r
    def come_in():
        """Who's here. Only this door's own cookie counts."""
        g.me = g.sid = None; t = request.cookies.get(COOKIE)
        if not t: return
        with db.connect(s) as c:
            g.me = c.execute("""select f.token_hash, f.csrf, p.person_id, p.person_id signed_in, p.name, p.role, p.branch from family_session f join person p using (person_id)
                where f.token_hash = %s and f.ends > now() and f.last_used > now() - %s * interval '1 minute' and p.active and p.kind = 'family'""", (app.digest("family " + t), IDLE)).fetchone()
            if g.me: c.execute("update family_session set last_used = now() where token_hash = %s and last_used < now() - interval '1 minute'", (g.me["token_hash"],))
    def door_key(): t = request.cookies.get(DOOR); return t and app.digest("door " + t)
    def ours():
        """A post has to come from a page of ours. Another site's page can't pass this, whatever cookies the browser would send with it."""
        o = request.headers.get("Origin"); return (not o or urlsplit(o).netloc == request.host) and request.headers.get("Sec-Fetch-Site") in (None, "same-origin")
    def plain(title, *body, code=200, sid=None, right=""): return send(sid, title, j(u.heading(title, agency, right), u.card("", u.stack(*body))), code=code)
    def send(sid, title, body, dialogs=(), code=200): return k.send(u.shell(sid, title, body, g.me if g.me and g.me.get("role") else None, agency, dialogs, guide=[(a, b) for a, b in zip(("What it's for", "Who can see it"), GUIDE.get(sid, ()))], phone=PHONE), code)
    def lost(): return plain("Nothing here", el("p", "There's no page here that's yours to open."), u.actions(u.button("Go to my first page", HOME[g.me["role"]] if g.me else "/family/sign-in", "primary"), u.office()), code=404)
    def shut():
        """Their access ended while they were signed in, or the patient's record closed."""
        return send(None, "Family access", j(u.heading("Family access" if g.me["role"] == "Helper" else "My pages", g.me["name"], ""), u.note("Scheduling access ended" if g.me["role"] == "Helper" else "These pages are closed", "This sign-in can't open any visits now. Call the office if you need help.", "warn"), u.actions(u.office(), post("/family/sign-out", el("button", "Sign out", cls="action secondary"), cls="inline"))), code=403)

    def page(path, sid, *roles):
        """One of their pages. The patient comes from the database, and never from the address."""
        def keep(f):
            @functools.wraps(f)
            def go(**v):
                come_in()
                if not g.me: r = redirect("/family/sign-in" + ("?out=1" if request.cookies.get(COOKIE) else "")); r.delete_cookie(COOKIE, path="/family"); return r
                g.sid = sid; k.fresh()
                with eyes() as c:
                    pid = g.me["patient"] = c.execute("select my_patient() p").fetchone()["p"]
                    if not pid: return shut()
                    if g.me["role"] not in roles: note(c, "refused", f"{sid}, their own pages"); return lost()
                    now = k.now(c); note(c, "read", f"{sid}, their own pages"); out = f(c, now, **v)
                return out if hasattr(out, "headers") else send(sid, *out)
            app.add_url_rule(path, endpoint=sid, view_func=go, methods=["GET"]); app.open_to_all.add(sid); return f
        return keep
    def tap(path, *roles, door=False):
        """Something they press. door: before anybody's signed in."""
        def keep(f):
            @functools.wraps(f)
            def go(**v):
                come_in(); want = door_key() if door and not g.me else g.me and g.me["csrf"]; got = request.form.get("csrf") or request.headers.get("X-Csrf") or ""
                if not ours() or not want or not hmac.compare_digest(got.encode(), want.encode()): return (plain("That didn't go through", el("p", "The page was open too long, or it wasn't one of ours. Nothing was changed. Open it again and try once more."), u.actions(u.button("Start again", "/family", "primary"), u.office()), code=403)) if ours() else ("That didn't come from one of our pages, so nothing was changed.", 403, {"Content-Type": "text/plain; charset=utf-8"})
                if any("\0" in x for x in request.form.values()): return lost()
                if door: return f(**v)
                with eyes() as c:
                    pid = g.me["patient"] = c.execute("select my_patient() p").fetchone()["p"]
                    if not pid: return shut()
                    if g.me["role"] not in roles: note(c, "refused", f"{f.__name__.replace('_', ' ')}, their own pages"); return lost()
                try: return f(**v)
                except (line.Not, m.NotApproved) as e: return back(str(e), again=True)
            name = "family " + path; app.add_url_rule(path, endpoint=name, view_func=go, methods=["POST"]); app.open_to_all.add(name); return f
        return keep
    def back(said, to=None, again=False): return k.back(said, to=to or HOME[g.me["role"]], again=again)

    @app.route("/family", methods=["GET"])
    def family_first(): come_in(); i = request.args.get("i"); return redirect(HOME[g.me["role"]] if g.me and not i else "/family/sign-in" + (f"?i={quote(i[:40])}" if i else ""))
    @app.route("/family/<path:rest>", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
    def family_nowhere(rest): come_in(); return lost() if g.me else redirect("/family/sign-in")
    app.open_to_all |= {"family_first", "family_nowhere", "PF08"}

    # ---- PF08, signing in. Nothing here says whether a name or a number is on file

    @app.get("/family/sign-in", endpoint="PF08")
    def sign_in():
        come_in(); a = request.args
        if g.me: return redirect(HOME[g.me["role"]])
        t = request.cookies.get(DOOR) or secrets.token_urlsafe(24); g.me = dict(csrf=app.digest("door " + t)); waiting = "code" in a and request.cookies.get(TRY); invite = (a.get("i") or "")[:40]
        ask = u.sheet("code", "Get a code", u.post("/family/code", u.stack(u.field("who", "Who's signing in?", options=[("Patient", "I'm the patient"), ("Helper", "I help the patient")], value="Patient"), u.field("number", "Your phone number", kind="tel", autocomplete="tel", required=True, hint="The one the office has for you"), u.field("born", "The patient's birth date", kind="date", required=True, max=date.today().isoformat()),
            u.actions(el("button", "Send me a code", cls="action primary"), el("button", "Cancel", cls="action secondary", type="button", data_close=True))), cls="pf-form"), u.dim(f"Your code works once for {GOOD_FOR} minutes. This practice site does not send real texts or calls."))
        typed = u.well(u.detail("Use the six-digit code", f"If that number and birth date are on file, the code works once for {GOOD_FOR} minutes. This practice site does not send real texts or calls."), u.post("/family/code/check", u.stack(el("div", u.field("code", "Sign-in code", inputmode="numeric", autocomplete="one-time-code", maxlength=6, pattern="[0-9]{6}", required=True, autofocus=True), cls="pf-code"), u.actions(el("button", "Sign in", cls="action primary"), u.button("Send another", open="code"))), cls="pf-form")) if waiting else ""
        key = el("form", hidden(csrf=g.me["csrf"], id="", client="", data="", signature=""), el("button", flow.icon("lock", 20), "Continue with a passkey", cls="action secondary"), el("p", role="status", hidden=True, cls="muted small"), method="post", action="/family/passkey/sign-in", cls="pf-form pf-wide", data_passkey="/family/passkey/ask", data_no="That passkey didn't open anything. Try again, or use a code.")
        out = u.note("You're signed out", "The page sat too long, or this access ended. Sign in again, or call the office.", "warn") if a.get("out") else ""
        first = typed or u.stack(u.detail("First time here?", "Use your own phone number and the patient’s birth date. Family members sign in separately."), u.button("Get a sign-in code", tone="primary", ico="message", open="code"))
        body = j(u.heading("Patient and family sign-in", agency, ""), out, u.split(u.card("", u.stack(first, u.detail("Already have a passkey?", "Use the passkey on this phone or computer. There's no password."), key,
                u.well(u.detail("Need help signing in?", f"Call the office at {PHONE}. Somebody can walk you through it."), u.button("Get language help", ico="globe", open="language"))), foot=u.office()),
            u.stack(u.card("Text reminders", u.stack(u.detail("You don't need these pages", "Texts and calls work without them. Answer a text about a visit, or call."), u.detail("Stop or get help", f"Reply STOP to any text to end them. Call {PHONE} for help."), u.dim("Saying yes to texts doesn't open these pages, and signing in here doesn't turn on texts."))),
                u.card("Wrong number?", u.dim("If you got an invitation by mistake, say so here. You don't have to sign in."), foot=u.button("Report wrong number", ico="phone", open="wrong")))))
        wrong = u.sheet("wrong", "Report this number?", u.dim("The invitation closes and the texts to that number stop. The office checks the number."), u.post("/family/wrong-number", hidden(i=invite) if invite else u.field("number", "The number that got the text", kind="tel", autocomplete="tel", required=True), u.actions(el("button", "Report number", cls="action primary"), el("button", "Cancel", cls="action secondary", type="button", data_close=True)), cls="pf-form stack"))
        r = send("PF08", "Sign in", body, [ask, wrong]); cookie(r, DOOR, t); return r

    def find(c, who, number, born):
        """The one sign-in this number and birth date belong to, or nothing. Two people it could be is nothing too."""
        if len(number) < 7 or not born: return None
        l = c.execute("""select x.person_id, t.patient_id pid from person x join care_team t on t.staff_id = x.person_id join record r on r.source = 'patients' and r.record_key = t.patient_id and r.body->>'birth_date' = %s
            where x.kind = 'family' and x.active and x.role = %s""", (born, who)).fetchall(); out = []
        for x in l:
            st = line.standing(c, x["pid"])
            if st["state"] == "ended": continue
            if digits(st["number"] if who == "Patient" else flat(st["helper"], "number", "number")) == number and not (who == "Patient" and st["state"] == "wrong number"): out.append(dict(x, way="voice" if who == "Patient" and (st["kind"] == "Landline" or st["state"] == "stopped") else "text"))
        return out[0] if len(out) == 1 else None

    @tap("/family/code", door=True)
    def ask_for_a_code():
        began = time.monotonic(); id_ = secrets.token_urlsafe(24); born = one("born", 10); who = "Helper" if one("who", 10) == "Helper" else "Patient"
        with line.as_line(s) as c:
            x = find(c, who, digits(one("number", 30)), born)
            if x:
                line.lock(c, "code " + x["person_id"]); n = c.execute("select count(*) filter (where made > now() - interval '1 hour') h, count(*) d from family_try where person_id = %s and kind = 'code' and made > now() - interval '1 day'", (x["person_id"],)).fetchone()
                if n["h"] >= AN_HOUR or n["d"] >= A_DAY: x = None
            c.execute("insert into family_try(id, kind, person_id, ends) values (%s, 'code', %s, now() + %s * interval '1 minute')", (id_, x and x["person_id"], GOOD_FOR))
            if x: m.say("code", agency=agency, code=code_of(id_)); phones.send(c, "CODE-" + app.digest(id_)[:20], x["way"], x["pid"] if who == "Patient" else None); db.log(c, x["person_id"], "changed", "Sent a sign-in code", x["pid"])
        time.sleep(max(0, .4 - (time.monotonic() - began)))          # it takes as long either way, so the wait says nothing
        r = redirect("/family/sign-in?code=1"); cookie(r, TRY, id_, GOOD_FOR * 60); return r

    def let_in(c, who, how):
        t = secrets.token_urlsafe(32); c.execute("insert into family_session(token_hash, person_id, csrf, how, ends) values (%s, %s, %s, %s, now() + interval '12 hours')", (app.digest("family " + t), who, secrets.token_urlsafe(18), how)); c.execute("update family_try set used = true where person_id = %s and kind = 'invite'", (who,)); db.log(c, who, "signed in", f"Signed in with a {how}")
        r = k.back("", to="/family"); cookie(r, COOKIE, t, 43200); r.delete_cookie(TRY, path="/family"); r.delete_cookie(DOOR, path="/family"); return r

    @tap("/family/code/check", door=True)
    def type_a_code():
        id_, typed = request.cookies.get(TRY) or "", digits(one("code", 20))
        with db.connect(s) as c:
            x = c.execute("update family_try set tries = tries + 1 where id = %s and kind = 'code' and not used and ends > now() and tries < %s returning person_id, tries", (id_, TRIES)).fetchone()
            if x and hmac.compare_digest(typed, code_of(id_)) and x["person_id"] and c.execute("select 1 from person where person_id = %s and active and kind = 'family'", (x["person_id"],)).fetchone(): c.execute("update family_try set used = true where id = %s", (id_,)); return let_in(c, x["person_id"], "code")
            if x and x["person_id"]: db.log(c, x["person_id"], "refused", "A wrong sign-in code")
        left = TRIES - x["tries"] if x else 0; return k.back(f"That code didn't work. {left} {'try' if left == 1 else 'tries'} left." if left else "That code can't be used any more. Ask for another one, or call the office.", to="/family/sign-in?code=1" if left else "/family/sign-in")

    # ---- Passkeys. The challenge works once, for five minutes, in the browser that asked for it

    def place(): h = urlsplit("//" + request.host).hostname or ""; return ("http" if h == "localhost" else "https") + "://" + request.host, h
    def challenge(kind, holder, person=None):
        t = secrets.token_urlsafe(32)
        with db.connect(s) as c: c.execute("insert into family_try(id, kind, person_id, secret, ends) values (%s, %s, %s, %s, now() + interval '5 minutes')", (app.digest("challenge " + t), kind, person, holder))
        return t
    def spend(c, kind, client, holder): return c.execute("update family_try set used = true where id = %s and kind = %s and secret = %s and not used and ends > now() returning person_id", (app.digest("challenge " + passkeys.challenge_in(client)), kind, holder)).fetchone()

    @tap("/family/passkey/ask", door=True)
    def a_passkey_challenge(): return jsonify(challenge=challenge("passkey", door_key()), rpId=place()[1], userVerification="required", timeout=120000, allowCredentials=[]) if not (g.me and g.me.get("role")) else (jsonify({}), 409)
    @tap("/family/passkey/sign-in", door=True)
    def use_a_passkey():
        f = request.form; no = lambda: k.back("That passkey didn't open anything. Try again, or use a code.", to="/family/sign-in")
        try: client, data, sig = (passkeys.raw(f.get(x, "")) for x in ("client", "data", "signature")); origin, rp = place()
        except passkeys.Bad: return no()
        with db.connect(s) as c:
            try:
                if not spend(c, "passkey", client, door_key()): return no()
                x = c.execute("select q.* from passkey q join person p using (person_id) where q.credential_id = %s and q.ended is null and p.active and p.kind = 'family' for update of q", (f.get("id", ""),)).fetchone()
                if not x: return no()
                uses = passkeys.signed(client, data, sig, origin, rp, x["x"], x["y"], x["uses"])
            except passkeys.Bad: return no()
            c.execute("update passkey set uses = %s, last_used = now() where credential_id = %s", (uses, x["credential_id"])); return let_in(c, x["person_id"], "passkey")

    @tap("/family/passkey/new/ask", "Patient", "Helper")
    def a_new_passkey_challenge():
        me = g.me; origin, rp = place()
        with eyes() as c: has = [r["credential_id"] for r in c.execute("select credential_id from passkey where ended is null")]
        return jsonify(challenge=challenge("new passkey", me["token_hash"], me["person_id"]), rp=dict(id=rp, name=agency), user=dict(id=passkeys.b64(bytes.fromhex(app.digest("handle " + me["person_id"]))), name=me["name"], displayName=me["name"]), pubKeyCredParams=[dict(type="public-key", alg=-7)], authenticatorSelection=dict(residentKey="required", requireResidentKey=True, userVerification="required"), attestation="none", timeout=120000, excludeCredentials=[dict(type="public-key", id=i) for i in has])
    @tap("/family/passkey/new", "Patient", "Helper")
    def add_a_passkey():
        there = "/family/account" if g.me["role"] == "Patient" else "/family/helping"; origin, rp = place()
        with db.connect(s) as c:
            try:
                client = passkeys.raw(request.form.get("client", "")); x = spend(c, "new passkey", client, g.me["token_hash"])
                if not x or x["person_id"] != g.me["person_id"]: raise passkeys.Bad("an old challenge")
                i, px, py, uses = passkeys.made(client, passkeys.raw(request.form.get("attestation", "")), origin, rp)
            except passkeys.Bad: return back("That passkey didn't save. Try once more, or keep using a code.", there)
            new = c.execute("insert into passkey(credential_id, person_id, x, y, uses, name) values (%s, %s, %s, %s, %s, %s) on conflict do nothing returning 1", (i, g.me["person_id"], px, py, uses, one("name", 60) or "My phone")).fetchone(); note(c, "changed", "Added a passkey")
        return back("Saved. Next time, press Continue with a passkey." if new else "That passkey is already saved.", there)
    @tap("/family/passkey/remove", "Patient", "Helper")
    def remove_a_passkey():
        with db.connect(s) as c: n = c.execute("update passkey set ended = now() where credential_id = %s and person_id = %s and ended is null returning 1", (one("id", 2000), g.me["person_id"])).fetchone(); note(c, "changed", "Removed a passkey")
        return back("Removed. It can't sign in any more." if n else "That one was already gone.", "/family/account" if g.me["role"] == "Patient" else "/family/helping")

    @tap("/family/sign-out", door=True)
    def leave_the_pages():
        if g.me and g.me.get("person_id"):
            with db.connect(s) as c: c.execute("delete from family_session where token_hash = %s", (g.me["token_hash"],)); note(c, "signed out", "Signed out")
        r = redirect("/family/sign-in"); r.delete_cookie(COOKIE, path="/family"); return r

    @tap("/family/wrong-number", door=True)
    def wrong_number():
        """Anybody can say this without signing in, so it only closes an invitation nobody has used. It answers the same whatever it found."""
        i, n = one("i", 60), digits(one("number", 30))
        with line.as_line(s) as c:
            l = c.execute("select v.id, v.person_id, x.role, t.patient_id pid from family_try v join person x using (person_id) join care_team t on t.staff_id = x.person_id where v.kind = 'invite' and not v.used and v.ends > now() and (v.id = %s or v.secret = %s) for update of v", (app.digest("invite " + i) if i else "", app.digest("number " + n) if len(n) > 6 else "")).fetchall()
            for x in l:
                c.execute("select end_family(%s)", (x["person_id"],))
                if x["role"] == "Helper": line.upd(c, "contact", f"contact-{x['pid']}-helper", dict(state="wrong number", may_hear_about=[]), "Somebody said the number is wrong")
        for p in {x["pid"] for x in l if x["role"] == "Patient"}: line.take_in(s, p, "Wrong number. Said on the sign-in page.", way="page", who="Whoever has this number", means="wrong number")
        return k.back("Reported. If an invitation went to that number, it's closed and the texts to it have stopped.", to="/family/sign-in")

    # ---- The visits, PF01 and PF02

    def history(v, now, id_="history"):
        """Every version of the time and every answer to it, oldest first."""
        l = [(x["at"], "The office set the time" if x.get("planned_start") else "The visit went on the schedule", f"{u.day(x['date'], now, True)}{', ' + u.span([x['planned_start'], x['planned_end']]) if x.get('planned_start') and x.get('planned_end') else ', no time yet'}", "mint") for x in v["versions"]]
        l += [(a["at"], f"{a['who'] if a['side'] == 'clinician' else name(a['who'])} {'said yes' if a['said'] == 'yes' else 'asked for another time' if a['said'] == 'another time' else 'said no'}", "" if a["version"] == v["version"] else "That was before the visit changed", "mint" if a["version"] == v["version"] else "muted") for a in v["answers"] if a["said"] != "no answer" and a["at"]]
        if v["arrived"]: l.append((v["arrived"], f"{v['staff_name']} arrived", "", "mint"))
        return u.sheet(id_, "Time history", u.detail(VISIT.get(v["discipline"], "Visit"), u.day(v["date"], now)), u.trail([(t, " · ".join(x for x in (u.stamp(at, now), more) if x), tone) for at, t, more, tone in sorted(l, key=lambda x: str(x[0]))]), u.dim("This is about this one visit."))
    def name(who): return "You" if who == g.me["name"] else who
    def answered(v, now):
        """What was said, in one sentence, and what has to happen next."""
        y = v["patient_yes"]; who = name(y["who"]); said = {"yes": "said this time works", "another time": "asked for another time"}.get(y["said"], "said this one doesn't work"); at = u.low(u.stamp(y["at"], now)).replace(", ", " at ", 1) if u.day(y["at"], now, True) in ("Today", "Yesterday") else u.stamp(y["at"], now)
        if flat(v, "facts", "confirmed"): return f"{who} said yes. {v['staff_name']} and the schedule agree."
        return f"{who} {said} {at}. " + (f"The office still has to check with {v['staff_name']} and the schedule." if y["said"] == "yes" else "The visit time hasn't changed. The office will call or write.")
    def visit_card(v, now, helping=None, off=None, base=""):
        """The visit they can answer, the way the design draws it."""
        if not v:
            if "visit" in request.args:
                return u.stack(u.detail("This visit is unavailable", "Open the schedule to choose a visit. No reply has been sent."), u.button("Open schedule", base, "primary", "calendar")), []
            return u.detail("No visits scheduled", "No visits are listed from yesterday through next week. Call the office if you expected a visit."), []
        them = helping or "you"; y = v["patient_yes"] or {}; label = v["says"]; q = ""
        if "yes" in v["may"]: q = f"This visit changed after {name(y['who']).replace('You', 'you')} answered. Does the new time work for {them}?" if y.get("said") == "yes" else f"Does this time work for {them}?"
        elif label == "No time yet": q = "The office hasn't set a time yet. You'll be asked once it does."
        elif label == "Time has passed": q = "Nobody has marked this visit yet. If nobody came, call the office."
        elif y and v["may"]: q = answered(v, now)
        elif label == "In progress": q = f"{v['staff_name']} arrived at {u.clock(v['arrived'])}."
        elif label == "Didn't happen": q = "This visit didn't happen. Call the office if you have a question about it."
        there = f"{base}/{v['key']}"; ask = []
        if "yes" in v["may"]: ask.append(u.button("Yes, this works", tone="primary", ico="check", open=None if off else "yes", off=off))
        if "change" in v["may"]: ask.append(u.button("Request a change" if not y.get("said") or "yes" in v["may"] else "Change my answer", ico="clock", open=None if off else "change", off=off))
        window = u.span(v["window"]) if v["window"] else "No time yet"; body = flow.wrap("pf-appointment", u.between(u.pill(label, v["tone"]), el("span", u.day(v["date"], now, True), cls="muted small")), u.when(v["date"], window, VISIT.get(v["discipline"], "Visit").replace(" visit", "").replace("Aide", "Home health aide"), f"{v['staff_name']} · Home visit"), el("p", q) if q else "", u.actions(*ask) if ask else "")
        sheets = [] if off else [u.sheet("yes", "Review your reply", u.detail(VISIT.get(v["discipline"], "Visit") + " · " + u.day(v["date"], now, True), f"{window} · {v['staff_name']}"), u.dim(f"Replying as {g.me['name']}{' for ' + helping if helping else ''}. Only this visit is answered."), u.form(f"{there}/yes", save="Send my reply", version=v["version"])) if "yes" in v["may"] else "",
            u.sheet("change", "Request a change", u.detail(VISIT.get(v["discipline"], "Visit") + " · " + u.day(v["date"], now, True), f"{window} · {v['staff_name']}"), u.form(f"{there}/change", u.field("choice", "What would work better?", options=[(a, b[0]) for a, b in CHANGES.items()], value="later"), u.field("words", "Anything the office should know?", rows=3, hint="You can leave this blank"), u.dim(f"Replying as {g.me['name']}{' for ' + helping if helping else ''}. The time stays as it is until the office answers."), save="Send my request", version=v["version"])) if "change" in v["may"] else ""]
        return u.stack(body, u.actions(u.button("View time history", tone="ghost", ico="clock", open="history"))), [history(v, now), *[x for x in sheets if x]]
    def pick(l, now):
        """The visit to show first: the one they asked for, then the first one waiting on them, then the next one. And one more beside it."""
        # A link to an unavailable visit must never open a reply form for a different visit.
        chosen = request.args.get("visit")
        first = next((v for v in l if v["key"] == chosen), None)
        if chosen is not None and not first: return None, None
        def priority(rows):
            return (next((v for v in rows if "yes" in v["may"]), None)
                    or next((v for v in rows if v["says"] == "In progress"), None)
                    or next((v for v in rows if v["may"]), None)
                    or (rows[-1] if rows else None))
        first = first or priority(l)
        return first, priority([v for v in l if v is not first])
    def all_visits(l):
        return u.button("All visits", tone="ghost", ico="calendar", open="all") if l else ""
    def other(v, now, base, preview=False):
        """The second visit, with each step proved from the record."""
        what = {"SN": "Nurse", "AIDE": "Aide", "MSW": "Social worker"}.get(v["discipline"], "Therapist")
        y = v["patient_yes"]; done = flat(v, "facts", "confirmed") or v["arrived"] and y and y["good"] == "yes"
        if "yes" in v["may"]:
            steps = [("Reply needed", "The time changed. Please review it again." if y else "The office needs to know if this time works.", "cyan")]
        else:
            steps = [("Time agreed" if done else "Visit time", answered(v, now) if y else "The office hasn't set a time yet" if not v["window"] else "No reply on file", "mint" if done else "cyan" if y else "muted")]
        steps.append((f"{what} arrived", u.stamp(v["arrived"], now) if v["arrived"] else "Not yet" if v["says"] != "Done" else "The time isn't on file", "mint" if v["arrived"] else "muted"))
        if v["says"] in ("Done", "Didn't happen", "Time has passed"): steps = [s_ for s_ in steps if s_[2] == "mint"] or [("Done" if v["says"] == "Done" else v["says"], u.day(v["date"], now, True), "mint" if v["says"] == "Done" else "muted")]
        label = "Review and reply" if "yes" in v["may"] and not preview else "View this visit"
        return u.card(VISIT.get(v["discipline"], "Visit"), u.stack(u.line("calendar", f"{u.day(v['date'], now, True)}, {u.span(v['window'])}" if v["window"] else u.day(v["date"], now, True), f"{v['staff_name']} · At home", "mint"), u.trail(steps)), u.pill(v["says"], v["tone"]), u.button(label, f"{base}?visit={quote(v['key'])}", ico="arrow"))
    def every(l, now, base, on=None): return u.sheet("all", "Every visit from yesterday to next week", el("ul", (el("li", el("a", u.detail(VISIT.get(v["discipline"], "Visit"), f"{u.day(v['date'], now, True)}, {u.span(v['window']) if v['window'] else 'no time yet'} · {v['staff_name']}"), u.pill(v["says"], v["tone"]), href=f"{base}?visit={quote(v['key'])}", aria_current="true" if v is on else None)) for v in l), cls="pf-list"))
    def practice(): return u.dim("A practice line. What you send here stays in FAITH, and no real phone rings.")

    @page("/family/visits", "PF01", "Patient")
    def my_visits(c, now):
        p = mine(c, "patients")[0]; l = visits(c, now); first, second = pick(l, now); words_, by = goal(c); team = {v["staff_name"]: v["role"] for v in sorted(l, key=lambda v: v["role"] not in ("RN", "LPN"))}
        body, sheets = visit_card(first, now, base="/family/visits")
        upcoming = next((v for v in l if v["may"] and v["window"]), None)
        title = "Visit schedule" if not first else "Your next visit" if first is upcoming else "Visit details"
        cards = u.stack(u.card(title, body, all_visits(l), foot=u.between(u.detail("Questions about your schedule?", f"{agency} · Scheduling"), u.office())),
            u.card("What matters to you", u.line("heart", words_ or "No goal on file", by or "Open your care plan to tell your nurse what matters to you.", "mint"), foot=u.button("Open my plan", "/family/plan", "ghost", "arrow")))
        side = u.stack(other(second, now, "/family/visits") if second else "", u.card("Your care team", u.stack([u.line("user" if r in ("RN", "LPN") else "activity", n, WHO.get(r, "On your care team")) for n, r in team.items()] or [u.dim("Nobody is on the schedule this week.")]), foot=u.button("Message the team", "/family/messages", "ghost", "message")))
        return "My visits", j(u.heading(f"{p['first']}’s visits", f"{now:%A, %B} {now.day}"), u.tabs("PF01"), urgent(c, now), u.split(cards, side) if first or second else j(cards, side), practice()), [*sheets, every(l, now, "/family/visits", first) if l else ""]

    def wrote_danger(now):
        """When a helper wrote something that sounded like danger, who has it. It's about their own words, so it's the one thing they learn beyond the visits, and it stays until somebody closes it (HH-581)."""
        with line.as_line(s) as c:
            pid = g.me["patient"]; own = {x["key"] for x in line.talk(c, pid) if flat(x, "from_whom", "who") == "helper" and flat(x, "from_whom", "name") == g.me["name"]}
            e = next((r["body"] for r in reversed(store.find(c, "emergency", pid)) if flat(r["body"], "tried_and_left", "entry") in own and not r["body"].get("ended")), None); p = next((r["body"] for r in store.find(c, "promise", pid) if flat(r["body"], "came_from", "entry") in own and not flat(r["body"], "problem", "hush") and flat(r["body"], "problem", "kind") in ("worry", "a fall") and r["body"]["state"] in OPEN), None)
        if e and flat(e, "tried_and_left", "hush"): return ""
        if e: return f"{flat(e, 'has_her', 'name')} at the agency has what you wrote." if flat(e, "has_her", "name") else "We're calling people at the agency, and nobody has said yet that they have what you wrote."
        return f"A nurse is asked to call within the hour. {person_has(p, now)}" if p else ""

    @page("/family/helping", "PF02", "Helper", "Patient")
    def helping(c, now):
        look = g.me["role"] == "Patient"; as_ = "Helper" if look else None; h = next(iter(mine(c, "contact", as_)), None)
        if look and not (h and may_see(h)): return back("Nobody else can see your visits, so there's nothing to look at.", "/family/account")
        first_ = mine(c, "patients", as_)[0]["first"]; who = str(flat(h, "reaches") or "Your helper").split(",")[0] if look else g.me["name"]; l = visits(c, now, as_); first, second = pick(l, now); off = f"This is what {who} sees. Only {who} can answer from it" if look else None
        body, sheets = visit_card(first, now, first_, off, "/family/helping")
        has = "" if look else wrote_danger(now); danger = flow.wrap("note warn pf-urgent", el("strong", f"If {first_} could be having an emergency, call 911 now."), el("p", f"Don't wait for us. {has}"), u.button("Call 911", "tel:911", "danger", "phone"), role="alert") if has else ""
        side = u.stack(other(second, now, "/family/helping", look) if second else "", u.card("Your access", u.stack(u.line("calendar", "Visits and scheduling", f"See times and reply for {first_}.", "mint"), u.line("lock", f"Private to {first_}", "Care notes, messages and bills stay private.", "violet")), foot=j(u.office(), *([] if look else [key_button(c)]))))
        head = u.heading(f"{first_}’s visits", f"{who} · Helping {first_}", u.pill("Scheduling only", "violet"))
        return f"{first_}’s visits", j(head, u.note(f"You're looking at {who}'s page", "This is a preview. Only your helper can reply from their account.", "cyan") if look else "", danger, u.split(u.card(VISIT.get(first["discipline"], "Visit") if first else "Visit schedule", body, all_visits(l), foot=u.dim(f"{first_} can see your reply and your name.") if first and not look else ""), side), u.actions(u.button("Back to my account", "/family/account", ico="arrow")) if look else practice()), [*sheets, every(l, now, "/family/helping", first) if l else "", "" if look else keys(c, now)]

    def tell(text, means=None, **more):
        """The same road as a text: written down, checked for danger, and put with somebody. Returns what became of it."""
        me = g.me; h = me["role"] == "Helper"; return line.take_in(s, me["patient"], text, way="page", who=me["name"], helper=h, by=me["person_id"], means=means, **more)
    def heard(out, said, to=None):
        """The one line they see next. Danger comes before whatever they asked for."""
        kinds = {p["kind"] for p in out}; h = g.me["role"] == "Helper"
        if any(set(p.get("about") or ()) & m.HUSH for p in out): return back("Sent. The office will be in touch.", "/family/helping" if h else "/family/messages")
        if "emergency" in kinds: return back("Call 911 now. Don't wait for us.", "/family/helping" if h else "/family/messages")
        if kinds & {"worry", "a fall", "body words"}: return back("We got it, and a nurse is asked to call within the hour. If it could be an emergency, call 911 now.", "/family/helping" if h else "/family/messages")
        return back(said, to or HOME[g.me["role"]])

    def answer(vid, act, go):
        """One answer to one visit. It's looked at again under a lock, so the second of two presses is told and nothing doubles."""
        k.fresh(); f = request.form; pid = g.me["patient"]; page_ = HOME[g.me["role"]]
        with eyes() as c: v = next((v for v in visits(c, k.now(c)) if v["key"] == vid), None); (None if v else note(c, "refused", "A visit that isn't theirs"))
        if not v: return lost()
        with line.as_line(s) as c:
            line.lock(c, "answer " + vid); now = line.visit_versions(c, vid, pid)[-1]["n"]; last = next((y for y in reversed(line.yeses(c, vid)) if y["side"] == "patient"), None); there = f"{page_}?visit={vid}"
            if str(now) != one("version", 9): return back("This visit changed while you were looking. Here's how it stands now.", there)
            if act not in v["may"]: return back("That visit can't be answered any more. Here's how it stands now." if not v["may"] else "This one is already answered. Here's how it stands now.", there)
            return go(vid, now, last, there)
    @tap("/family/visits/<vid>/yes", "Patient")
    @tap("/family/helping/<vid>/yes", "Helper")
    def yes(vid):
        def go(vid, n, last, there):
            if last and last["said"] == "yes" and last["version"] == n: return back("That's already answered.", there)
            _, out = tell("Yes, this works.", "yes", visit=vid, version=n); return back("Your yes is saved. The office still has to check with the clinician and the schedule.", there)
        return answer(vid, "yes", go)
    @tap("/family/visits/<vid>/change", "Patient")
    @tap("/family/helping/<vid>/change", "Helper")
    def change(vid):
        what, kind = CHANGES.get(one("choice", 10), CHANGES["later"]); words_ = ". ".join(x for x in (what, one("words")) if x)
        def go(vid, n, last, there):
            if last and last["version"] == n and last["words"] == words_: return back("The office already has that. Nothing was sent twice.", there)
            _, out = tell(words_, kind, visit=vid, version=n, beside=one("words")); return heard(out, "The office received your request. The original visit time stays in place until they answer.", there)
        return answer(vid, "change", go)

    # ---- PF03, messages

    AUTO = ("Emergency", "Stop")          # words that go out by themselves never count as an answer
    def follow(c, l):
        """What happened to each thing they sent. Delivered, read and answered are three facts, each from its own record, and none stands in for another (HH-596)."""
        ev = {}; [ev.setdefault(e["thread"], {}).setdefault(e["stage"], e) for e in mine(c, "communication-event")]; sos = {flat(e, "tried_and_left", "entry"): e for e in mine(c, "emergency")}; jobs = {}; [jobs.setdefault(flat(p, "came_from", "entry"), []).append(p) for p in requests(c)]; done = {x["key"]: x for x in mine(c, "follow-line")}; out = {}
        for x in l:
            if x["about"]["direction"] != "In": continue
            e = ev.get(x["key"], {}); own = jobs.get(x["key"], []); back_ = next((y for y in l if y["about"]["direction"] == "Out" and y["about"].get("group") not in AUTO and (y["about"].get("answers") == x["key"] or y["about"].get("job") in {p["key"] for p in own})), None)
            out[x["key"]] = dict(delivered=flat(e.get("received"), "happened_at"), read=flat(e.get("acknowledged"), "happened_at"), answered=back_ and dict(at=back_["sent_at"], who=said_by(back_), how="called" if back_["about"].get("way") == "voice" else "wrote back"), sos=sos.get(x["key"]), jobs=own, open=[p for p in own if p["state"] in OPEN and not flat(done.get(p["key"], {}), "ending", "resolved", "at")])
        return out
    def said_by(x): w = x["from_whom"] or {}; return w.get("name") if w.get("who") == "clinician" and x["about"].get("kind") not in m.approved_words() else agency          # words from the list are the agency's, whoever tapped them

    @page("/family/messages", "PF03", "Patient")
    def messages_(c, now):
        l = talk(c); far = follow(c, l); sent = [x for x in l if x["about"]["direction"] == "In" and flat(x, "from_whom", "who") != "helper"]; last = sent[-1] if sent else None; f = far[last["key"]] if last else None; shown = l if "all" in request.args else l[-8:]; shut_ = line.after_hours(now)
        with line.as_line(s) as x: today, soon = line.due_by(x, "reply-today", now), line.covered(x, g.me["branch"], now)
        def one_(x):
            me_in = x["about"]["direction"] == "In"; at = u.stamp(x["sent_at"], now); q = far.get(x["key"])
            if not me_in: return u.bubble(said_by(x), x["words"] if x["about"].get("way") != "voice" or x["about"].get("group") == "Emergency" else "Called you", " · ".join([at, {"text": "Sent by text", "voice": "By phone"}.get(x["about"].get("way"), "Sent here")]))
            who = flat(x, "from_whom", "name"); return u.bubble("You" if who == g.me["name"] else who or "You", x["words"], " · ".join(y for y in (at, "Delivered" if q["delivered"] else "Not delivered yet", f"Read {u.low(u.stamp(q['read'], now))}" if q["read"] else "", f"Answered {u.low(u.stamp(q['answered']['at'], now))}" if q["answered"] else "") if y), mine=True)
        thread = [one_(x) for x in shown] or [u.dim("Nothing yet. What you write here goes to the people who take care of you.")]
        write = u.form("/family/messages/send", u.field("words", "Message to the nursing team", rows=3, required=True, id="message-text", placeholder="Write your message"), u.field("reply_by", "How should we reply?", options=[("A call", "Private call"), ("A message", "Private message")]), save="", id="write")
        trail = [("Delivered", f"FAITH wrote it down {u.low(u.stamp(f['delivered'], now))}" if f["delivered"] else "No receipt yet", "mint" if f["delivered"] else "cyan"), ("Read", u.stamp(f["read"], now) if f["read"] else "Nobody has opened it yet, as far as FAITH can tell", "mint" if f["read"] else "muted"), ("Answered", f"{f['answered']['who']} {f['answered']['how']} {u.low(u.stamp(f['answered']['at'], now))}" if f["answered"] else (f"{flat(f['sos'], 'has_her', 'name')} has it" if flat(f["sos"], "has_her", "name") else "Nobody has said they have it yet. Call 911 now") if f["sos"] else "Waiting for the team" if f["jobs"] else "It didn't ask for an answer", "mint" if f["answered"] else "cyan" if f["sos"] else "muted")] if f else []
        side = u.stack(u.card("Message status", u.stack(u.trail(trail), *[u.dim(f"“{p['came_from']['words']}”. {person_has(p, now)} {answer_by(p, now)}") for p in f["open"]]) if f else u.dim("You haven't sent anything yet."), u.pill(u.day(last["sent_at"], now, True) if last else "Nothing sent")),
            u.card("When to expect a reply", u.stack(u.detail("Office hours", "Weekdays, 8 AM to 5 PM"), u.dim(f"Write now and a person answers by {u.due(today.isoformat(), now)}." + (" Nobody reads messages while the office is closed. Yours will be waiting for them." if shut_ else "")), u.note("If this can't wait", f"Call {PHONE}. " + ("A nurse is on call. " if shut_ and soon["state"].startswith("Covered") else "") + "If it could be an emergency, call 911 now.", "warn")), foot=u.office()))
        more = u.actions(u.button("Write a message", "#message-text", "ghost", "message") if shown else "",
            u.button("Earlier messages", "/family/messages?all=1", "ghost", "clock") if len(shown) < len(l) else u.button("Latest messages", "/family/messages", "ghost", "clock") if len(l) > 8 else "")
        return "Messages", j(u.heading("My care team", f"Private messages · {g.me['name']}"), u.tabs("PF03"), urgent(c, now), u.split(u.card("Nursing team", u.stack(more, *thread, write), u.pill("After hours", "warn") if shut_ else u.pill("Office open", "mint"), u.actions(u.sends("Send message", "write", "send"), u.office())), side), practice()), []

    def twice(c, words_, means=None):
        """The same words from the same person a moment ago are the same message."""
        l = [x for x in line.talk(c, g.me["patient"]) if x["about"]["direction"] == "In" and flat(x, "from_whom", "name") == g.me["name"]]; now = line.now_of(c); return bool(l) and l[-1]["words"] == words_ and (now - datetime.fromisoformat(l[-1]["sent_at"])).total_seconds() < 120 and l[-1]["about"].get("means") == means
    def asks(kind, words_, to, said, again="You already asked. Somebody at the office has it.", only=None, **more):
        """Something they asked for becomes one job. The same thing asked again while it's still open doesn't make another. only: how to tell it's the same thing."""
        k.fresh(); there = to
        with line.as_line(s) as c:
            line.lock(c, "asks " + g.me["patient"])
            with eyes() as e: open_ = [p for p in mine(e, "promise") if p["state"] in OPEN and flat(p, "problem", "kind") == kind and p["key"] not in settled(e)]; talk_ = {x["key"]: x for x in mine(e, "conversation")}
            if any(only is None or only(talk_.get(flat(p, "came_from", "entry"), {})) for p in open_): return back(again, there)
            _, out = tell(words_, kind, tapped=kind, **more)
        if {p["kind"] for p in out} & {"emergency", "worry", "a fall"}: return heard(out, said)
        return back(said, there)
    def settled(c): return {x["key"] for x in mine(c, "follow-line") if flat(x, "ending", "resolved", "at") or flat(x, "ending", "done", "at")}

    @tap("/family/messages/send", "Patient")
    def send_a_message():
        words_ = " ".join(request.form.get("words", "").split(" ")).strip()[:450]; reply = "A message" if one("reply_by", 12) == "A message" else "A call"
        if not words_: return back("Write a message first.", "/family/messages", True)
        with line.as_line(s) as c:
            line.lock(c, "asks " + g.me["patient"])
            if twice(c, words_): return back("That's already sent. Nothing went twice.", "/family/messages")
            _, out = tell(words_, reply_by=reply)
        return heard(out, "Sent. It says below who has it.") if {p["kind"] for p in out} & {"emergency", "worry", "a fall"} else back("Sent. It says here who has it and when to expect an answer.", "/family/messages")

    # ---- PF04, the plan in plain words

    def frequency(orders):
        """Who comes and how often, from the newest order the doctor signed for each kind of visit. The same number of visits twice in a row is said once."""
        out = {}
        for o in orders:
            new = {}
            for f in o.get("frequencies") or []:
                l = new.setdefault(f["discipline"], [])
                if l and l[-1][0] == f["visits_a_week"]: l[-1][1] += f["weeks"]
                else: l.append([f["visits_a_week"], f["weeks"]])
            out.update(new)
        return [(COMES.get(x, "Somebody from the agency"), ", then ".join(f"{ {1: 'once', 2: 'twice'}.get(n, f'{n} times')} a week for {w} week{'s' * (w != 1)}" for n, w in l)) for x, l in out.items()]

    @page("/family/plan", "PF04", "Patient")
    def plan(c, now):
        orders = sorted(mine(c, "orders"), key=lambda o: o["taken"]); base = next((o for o in reversed(orders) if o["kind"] in ("Plan of care", "Recertification", "Resume care")), None); g_ = next((x for x in reversed(mine(c, "episode-goal")) if not x.get("ended")), None) or {}; words_, by = goal(c); talk_ = mine(c, "conversation"); own = [x for x in talk_ if flat(x, "about", "goal")]; done = settled(c); jobs = requests(c)
        l = visits(c, now); ahead = [v for v in l if v["says"] not in ("Done", "Didn't happen", "Time has passed")]; nurse = next((v for v in ahead if v["role"] in ("RN", "LPN")), None); therapist = next((v for v in ahead if v["discipline"] in ("PT", "OT", "ST")), None); helper = next((x for x in mine(c, "contact") if x["key"].endswith("-helper") and may_see(x)), None)
        job = next((p for p in reversed(jobs) if flat(p, "problem", "kind") == "explain"), None); told = job and job["key"] in done; mine_said = g_.get("said"); waiting = own and not any(p["key"] in done for p in jobs if flat(p, "came_from", "entry") == own[-1]["key"])
        first = u.card("My goal", u.stack(u.quote(mine_said["words"] if mine_said else words_ if words_ and not own else (g_.get("words") or ["Nobody has written this down yet"])[0]), u.dim(f"{mine_said['who']}, your nurse, wrote this {short_day(mine_said['at'])}. If you'd say it another way, tell us." if mine_said else by if words_ and not own else "Tell us in your own words, and your nurse will talk it over with you."), u.line("user", "Next conversation", f"Talk it over with {nurse['staff_name']} {u.low(u.day(nurse['date'], now, True))}." if nurse else "Your nurse will talk it over at the next visit."),
            u.well(u.pill("Awaiting review" if waiting else "Your nurse has this", "cyan" if waiting else "mint"), u.detail(f"My words · {short_day(own[-1]['sent_at'])}", own[-1]["words"])) if own else ""), u.pill("For discussion"), u.button("Say it in my words" if not own else "Change my words", tone="primary", ico="edit", open="goal"))
        shows = u.card("What my plan is for", u.stack(u.line("activity", "What we're working on", ". ".join(x.rstrip(".") for x in g_.get("words") or []) + "." if g_.get("words") else "No goals are written in the plan yet.", "mint"), *[u.line("calendar", who, how[0].upper() + how[1:] + ".") for who, how in frequency(orders)] or [u.dim("No signed plan is on file yet. The office can tell you what's waiting.")],
            u.line("calendar", "Next therapy visit", f"{therapist['staff_name']} · {u.day(therapist['date'], now, True)}{', ' + u.span(therapist['window']) if therapist['window'] else ', no time yet'}.") if therapist else ""), foot=u.button("Review my visits", "/family/visits", "ghost", "calendar"))
        steps = [("Choose a contact", f"{str(helper['reaches']).split(',')[0]} can see your visits" if helper else "Nobody can see your visits but you. That's fine too", "mint" if helper else "muted"), ("Go over my plan with my nurse", f"Done {short_day(job['last_known'])}" if told else f"You asked {short_day(job['first_known'])}. Still open" if job else "Ask any time", "mint" if told else "cyan")]; n = sum(t == "mint" for *_, t in steps)
        # Each segment belongs to its own step. The nurse can explain the plan before a helper is chosen.
        progress = flow.wrap("pf-progress", [el("i", cls="on" if tone == "mint" else None) for _, _, tone in steps], aria_hidden="true")
        next_ = u.card("My next steps", u.stack(progress, u.trail(steps), u.dim(f"{person_has(job, now)} {answer_by(job, now)}") if job and not told else ""),
            u.pill(f"{n} of {len(steps)} optional steps done", "mint" if n == len(steps) else "cyan"),
            u.actions(u.pill("Waiting for my nurse", "warn") if job and not told else u.button("Ask for an explanation", ico="message", open="explain"),
                      u.button("Manage sharing", "/family/account", "ghost", "users") if not helper else ""))
        team = u.card("My contacts", u.stack(*[u.detail(f"{v['staff_name']}, {v['role']}", what) for v, what in ((nurse, "Nursing questions"), (therapist, "Therapy and getting around")) if v] or [u.dim("Nobody is on the schedule this week. Call the office.")]), foot=u.button("Contact my team", "/family/messages", "ghost", "message"))
        sheets = [u.sheet("goal", "Say it in my words", u.form("/family/plan/goal", u.field("words", "What do you want to be able to do?", rows=3, required=True, value=own[-1]["words"] if own and waiting else ""), u.dim("Your nurse talks it over with you. Your plan stays as it is until then."), save="Send to my nurse")), u.sheet("explain", "Ask my nurse", u.form("/family/plan/explain", u.field("words", "What would you like explained?", rows=3, hint="You can leave this blank"), u.dim("Your nurse goes over it with you, by phone or at the next visit."), save="Send question"))]
        return "My care plan", j(u.heading("My care plan", f"{g.me['name']} · " + (f"Signed {short_day(base['signed'])}" if base else "No signed plan yet")), u.tabs("PF04"), urgent(c, now), u.split(u.stack(first, shows), u.stack(next_, team)), practice()), sheets
    @tap("/family/plan/goal", "Patient")
    def my_goal():
        w = one("words")
        if not w: return back("Write it in your own words first.", "/family/plan", True)
        return asks("goal", w, "/family/plan", "Your nurse has your words. The plan stays as it is until you've talked.", "Your nurse already has these words.", lambda x: x.get("words") == w, goal=True)
    @tap("/family/plan/explain", "Patient")
    def explain(): return asks("explain", one("words") or "Please go over my plan with me", "/family/plan", "Your nurse has your question.")

    # ---- PF05, supplies and refills

    @page("/family/requests", "PF05", "Patient")
    def requests_(c, now):
        jobs = requests(c); of = lambda kind: [p for p in jobs if flat(p, "problem", "kind") == kind]; have = sorted((x for x in mine(c, "supplies") if x.get("ordered")), key=lambda x: x["ordered"]); done = settled(c); talk_ = {x["key"]: x for x in mine(c, "conversation")}; meds = sorted((x for x in mine(c, "medicines") if not x.get("stopped")), key=lambda x: x["medicine"]); sup = of("supplies"); last = sup[-1] if sup else None; ask2 = [p for p in of("update") if p["state"] in OPEN and last and p["first_known"] >= last["first_known"]]
        more = [q for q in sup[:-1] if q["state"] in OPEN and q["key"] not in done]
        got = next((x for x in have if last and (x["ordered"] or "") >= str(last["first_known"])[:10]), None) if last else have[-1] if have else None; took = last and (flat(last, "has_it", "at") or last["state"] in ("accepted", "doing", "done", "proved"))
        steps = [("Office received", u.stamp(last["first_known"].isoformat(), now), "mint"), ("Team review", f"{flat(last, 'has_it', 'name') or 'The supply desk'} has it" if took else f"{person_has(last, now)} {answer_by(last, now)}", "mint" if took else "cyan")] if last else []
        if last or got: steps += [("Order placed", f"{got['item']} · {u.day(got['ordered'], now, True)}" if got else "Nothing in the record yet", "mint" if got else "muted"), ("Delivery", f"Came {u.low(u.day(got['arrived'], now, True))}" if got and got["arrived"] else "Not on record. Nobody has written that it came" if got else "Not scheduled", "mint" if got and got["arrived"] else "muted")]
        where = ("Delivered", "mint") if got and got["arrived"] else ("Ordered", "cyan") if got else ("In review", "cyan") if last else ("No requests", "muted")
        kit = u.card("Supplies", u.stack(u.line("clipboard", f"You asked {u.low(u.stamp(last['first_known'].isoformat(), now))}" if last else "Your last order" if got else "Running low?", f"“{last['came_from']['words']}”" if last else got["item"] if got else "Tell the supply team what you need and how much you have left."), u.trail(steps) if steps else "", u.dim("Also asked for: " + ", ".join(f"“{q['came_from']['words']}”" for q in more)) if more else "", u.note("Question received", f"The office knows you're waiting. {person_has(ask2[-1], now)}", "cyan") if ask2 else ""), u.pill(*where),
            u.actions(*([u.office()] if ask2 else [u.button("Ask for an update", ico="message", open="update")] if last and not (got and got["arrived"]) else [u.button("Ask for supplies", tone="primary", ico="arrow", open="supplies")])))
        fills = [p for p in of("refill") if p["key"] not in done and p["state"] in OPEN]; item = lambda p: flat(talk_.get(flat(p, "came_from", "entry"), {}), "about", "medicine") or flat(p, "came_from", "words"); p = fills[-1] if fills else None; left = [x for x in meds if x["medicine"] not in {item(q) for q in fills}]
        pending = u.stack(u.line("file", item(p), f"Requested {u.low(u.stamp(p['first_known'].isoformat(), now))}", "violet"),
            u.dim("Also requested: " + ", ".join(item(q) for q in fills[:-1])) if fills[1:] else "",
            u.note("Request received", f"No refill has been approved. {person_has(p, now)} {answer_by(p, now)}", "cyan")) if p else ""
        next_step = ("Choose a medicine. You can include your pharmacy. Your nurse will review the request and call you." if left else
                     "You already requested a refill for every medicine on your list." if meds else
                     "No current medicines are listed. Call the office to check your list or ask about a refill.")
        fill = u.card("Medication refill", u.stack(pending, u.dim(next_step)), u.pill("Requested") if p else "",
            u.actions(u.button("Request another refill" if p else "Request a refill", tone="secondary" if p else "primary", ico="arrow", open="refill") if left else "", u.office() if p or not left else ""))
        items = list(dict.fromkeys(x["item"] for x in reversed(have))); sheets = [u.sheet("supplies", "Ask for supplies", u.form("/family/requests/supplies", u.field("item", "What do you need?", options=[(x, x) for x in items] + [("", "Something else")]) if items else "", u.field("left", "How much is left?", options=[(x, x) for x in ("Running low", "Out", "Enough for a week")]), u.field("words", "Supply details" if items else "What do you need?", rows=2, required=not items, hint="If you chose Something else, tell us what you need here." if items else None), u.dim("The supply desk checks it. Nothing is ordered until they do."), save="Send request")),
            u.sheet("update", "Ask for an update", u.detail("To the supply desk", "When should I expect my supplies?"), u.form("/family/requests/update", save="Send question")), u.sheet("refill", "Request a refill", u.form("/family/requests/refill", u.field("medicine", "Which medicine?", options=[("", "Choose a medicine")] + [(x["medicine"], x["medicine"]) for x in left], required=True), u.field("pharmacy", "Which pharmacy?", hint="You can leave this blank"), u.dim("Your nurse checks it and calls you. If something on the list looks wrong, call the office instead."), save="Send to my team")) if left else ""]
        return "Supplies and refills", j(u.heading("Supplies and refills", g.me["name"]), u.tabs("PF05"), urgent(c, now), u.halves(kit, fill), u.card("Other questions", u.between(u.button("Costs and help", "/family/costs", ico="file"), u.office())), practice()), sheets
    @tap("/family/requests/supplies", "Patient")
    def supplies():
        with eyes() as c: items = {x["item"] for x in mine(c, "supplies") if x.get("ordered")}
        item = one("item", 120); w = ". ".join(x for x in (item if item in items else "", one("left", 20) if one("left", 20) in ("Running low", "Out", "Enough for a week") else "", one("words")) if x)
        if not (item in items or one("words")): return back("Say what you need first.", "/family/requests", True)
        return asks("supplies", w, "/family/requests", "The supply desk has your request. Nothing is ordered yet.", "The supply desk already has a request from you. Ask for an update on it instead.")
    @tap("/family/requests/update", "Patient")
    def update(): return asks("update", "When should I expect my supplies?", "/family/requests", "The supply desk has your question.", "The supply desk already has your question.")
    @tap("/family/requests/refill", "Patient")
    def refill():
        name_ = one("medicine", 200)
        with eyes() as c: on = {x["medicine"] for x in mine(c, "medicines") if not x.get("stopped")}
        if name_ not in on: return back("Pick a medicine from your list, or call the office.", "/family/requests", True)
        return asks("refill", f"A refill of {name_}" + (f". Pharmacy: {one('pharmacy', 120)}" if one("pharmacy", 120) else ""), "/family/requests", "Your nurse has your request. No refill is approved yet.", "You already asked for that one. Your nurse has it.", lambda x: flat(x, "about", "medicine") == name_, medicine=name_)

    # ---- PF06, costs. FAITH bills no patient, and nothing here makes up an amount

    def bills(c):
        by = {}; [by.setdefault(x["dispute"], []).append(x) for x in mine(c, "balance-work")]; return [(i, next(x for x in l if x["step"] == "opened"), next((x for x in l if x["step"] == "lifted"), None)) for i, l in by.items() if any(x["step"] == "opened" for x in l)]
    @page("/family/costs", "PF06", "Patient")
    def costs(c, now):
        l = bills(c); jobs = [p for p in requests(c) if flat(p, "problem", "kind") in ("money help", "bill") and p["state"] in OPEN and p["key"] not in settled(c)]; near = [v for v in visits(c, now) if v["says"] not in ("Didn't happen",)]; v = next((v for v in near if v["date"] == now.date().isoformat()), None) or (near or [None])[0]
        rows = [flow.row(el("div", el("strong", f"Statement dated {short_day(o['statement_day'])}"), u.dim("You said it asks for " + dollars(o["said_cents"]))), u.pill(f"Settled, you owe {dollars(done['owes_cents'] or 0)}" if done else "On hold", "mint" if done else "cyan")) for _, o, done in l]
        first = u.card("What you owe", u.stack(u.detail("No statement on file", "FAITH doesn't send bills to patients") if not l else j(*rows), u.dim("If you got a bill from anyone for this care, tell us before you pay it. The billing office checks it, and your care doesn't change while they do."), *[u.note("The billing office has your question", f"{person_has(p, now)} {answer_by(p, now)}", "cyan") for p in jobs],
            *[u.note("On hold", f"Nobody collects on the statement dated {short_day(o['statement_day'])} while it's checked. The billing office calls you by {short_day(o['next_day'])}.", "cyan") for _, o, done in l if not done]), u.pill("Nothing billed", "mint") if not l else u.pill(f"{len(l)} question{'s' * (len(l) != 1)}"), u.actions(u.button("Question the amount", tone="primary", ico="message", open="dispute"), u.button("Financial help", ico="user", open="help")))
        day_ = "Today’s" if v and v["date"] == now.date().isoformat() else "Your next"; second = u.card(f"{day_} {VISIT.get(v['discipline'], 'visit')[0].lower() + VISIT.get(v['discipline'], 'visit')[1:]}" if v else "Your next visit", u.stack(u.line("clock", "No amount on file", f"{u.day(v['date'], now)} · No estimate" if v else "No visit on the schedule", "warn"), u.dim("FAITH has no amount for this visit, so it doesn't show one. Ask the billing office what your plan covers.")))
        sheets = [u.sheet("dispute", "Question the amount", u.form("/family/costs/question", u.field("amount", "What does the statement say you owe?", inputmode="decimal", required=True, placeholder="120.00"), u.field("statement_day", "The date on the statement", kind="date", required=True, max=now.date().isoformat()), u.field("words", "What looks wrong?", rows=3, required=True), u.dim("Nobody can collect on it while the billing office checks."), save="Send to the billing office")), u.sheet("help", "Financial help", u.form("/family/costs/help", u.field("words", "What would help?", rows=3, hint="You can leave this blank"), u.dim("Somebody from the billing office calls you privately."), save="Ask for a call"))]
        return "Costs and help", j(u.heading("Costs and help", f"{g.me['name']} · Billing office", u.button("Back to visits", "/family/visits", ico="calendar")), urgent(c, now), u.split(first, u.stack(second, u.card("Speak with someone", u.detail(agency, "Ask for the billing office."), foot=u.office()))), practice()), sheets
    @tap("/family/costs/help", "Patient")
    def money_help(): return asks("money help", one("words") or "I'd like to ask about help with costs", "/family/costs", "The billing office has it, and somebody will call you.", "The billing office already has your question.")
    @tap("/family/costs/question", "Patient")
    def question_a_bill():
        """The same two steps the billing office writes when somebody calls about a bill, so it lands in their list and the bill goes on hold (RV11)."""
        f, there = request.form, "/family/costs"; pid = g.me["patient"]; owed = cents(one("amount", 20)); w = one("words")
        try: day = date.fromisoformat(one("statement_day", 10))
        except ValueError: day = None
        if not owed: return back("Type what the statement says you owe, like 120.00.", there, True)
        with line.as_line(s, g.me["person_id"]) as c:
            line.lock(c, "disputes"); now = line.now_of(c)
            if not day or day > now.date(): return back("Pick the date on the statement. It can't be after today.", there, True)
            if not w: return back("Say what looks wrong first.", there, True)
            every = {}; [every.setdefault(r["body"]["dispute"], []).append(r) for r in store.find(c, "balance-work")]
            if any(r["patient"] == pid and r["body"].get("statement_day") == day.isoformat() and r["body"].get("said_cents") == owed and not any(x["body"]["step"] == "lifted" for x in l) for l in every.values() for r in l if r["body"]["step"] == "opened"): return back("The billing office already has that one, and it's on hold.", there)
            id_, at = f"D-{len(every) + 1}", now.isoformat()[:19]; put = lambda step, at, **b: store.put(c, "balance-work", store.new_key("balancestep"), dict(dispute=id_, step=step, by=g.me["person_id"], name=g.me["name"], at=at, note=None, answer=None) | b, pid, why="A bill somebody questions")
            put("opened", at, note=w, caller=f"{g.me['name']}, the patient", how="The patient's page", said_cents=owed, statement_day=day.isoformat(), statement=None, paid_cents=None, next_day=line.due_by(c, "reply-today", now).date().isoformat()); put("hold", later(now, [dict(at=at)]), answer="asked", note="The billing company was asked to pull it back. A stand-in, so nothing left FAITH"); note(c, "changed", "Questioned a bill", dispute=id_)
        found = m.danger(w)
        if found["emergency"] or found["worry"]: _, out = tell(w); return heard(out, "")
        return back("The billing office has it. Nobody can collect on that statement while they check.", there)

    # ---- PF07, sharing, contact and how they sign in

    def keys(c, now):
        l = c.execute("select credential_id id, name, made, last_used from passkey where ended is null order by made").fetchall()
        add = el("form", hidden(csrf=g.me["csrf"], client="", attestation=""), u.field("name", "What should we call this one?", value="My phone", maxlength=60), el("button", flow.icon("lock", 20), "Add a passkey on this device", cls="action primary"), el("p", role="status", hidden=True, cls="muted small"), method="post", action="/family/passkey/new", cls="pf-form pf-wide stack", data_passkey="/family/passkey/new/ask", data_no="That passkey didn't save. Try once more, or keep using a code.")
        return u.sheet("keys", "Passkeys", u.dim("A passkey signs you in with your finger, your face or your phone's own code. There's no password, and it never leaves your device."), *[u.between(u.detail(r["name"], "You've signed in with it" if r["last_used"] else "Not used yet"), u.tap("Remove", "/family/passkey/remove", id=r["id"])) for r in l], add)
    def key_button(c): n = c.execute("select count(*) n from passkey where ended is null").fetchone()["n"]; return u.button(f"Passkeys ({n})" if n else "Set up a passkey", ico="lock", open="keys")

    @page("/family/account", "PF07", "Patient")
    def account(c, now):
        p = mine(c, "patients")[0]; has = {x["key"].endswith("-helper"): x for x in mine(c, "contact")}; h, own = has.get(True), has.get(False) or {}; sees = may_see(h); full = str(flat(h, "reaches") or ""); who, _, tie = full.partition(","); who, tie = who.strip(), tie.strip(); said = own.get("language_and_form") or {}; jobs = [x for x in requests(c) if x["state"] in OPEN and x["key"] not in settled(c)]; of = lambda kind: next((x for x in reversed(jobs) if flat(x, "problem", "kind") == kind), None)
        with line.as_line(s) as x: st = line.standing(x, g.me["patient"], now)
        on = st["state"] == "on"; listed = p.get("helper") if p.get("helper") not in (None, "", "None") else None; cant = "Your phone is a landline, so it can't get texts" if st["kind"] == "Landline" else "Texts are paused while you're in the hospital" if st["state"] == "paused" else "The office has to check your number first. Call them" if st["state"] == "wrong number" else None
        family = u.card("Family access", u.stack(u.line("users", f"{who}{' · ' + tie if tie else ''}" if h else "Nobody", "Can see your visits and reply" if sees else "Access removed" if h else f"Your {listed.lower()} is listed as family, and can't see anything here" if listed else "Only you can see these pages", "violet"),
            el("div", *[flow.row(a, u.pill("Allowed" if ok else "Private", "mint" if ok else "muted")) for a, ok in (("Visits and scheduling", sees), ("Care notes", False), ("Private messages", False), ("Bills and estimates", False))]), u.dim(f"{who.split()[0]} signs in separately. Removing access keeps the answers already given." if sees else "The office sets it up after you say yes, and you can stop it any time."), u.note("The office has your request", f"{person_has(q, now)} {answer_by(q, now)}", "cyan") if (q := of("sharing")) else ""), u.pill("Scheduling only" if sees else "Off", "violet" if sees else "muted"),
            u.actions(u.button(f"Preview {who.split()[0]}’s view", "/family/helping", ico="calendar"), u.button("Remove access", tone="danger", ico="lock", open="remove")) if sees else u.actions(u.office() if of("sharing") else u.button("Share my visits with someone", tone="primary", ico="users", open="share")))
        contact = u.card("Private contact", u.stack(u.line("phone", "Phone", f"Your number {ends(p.get('phone'))}"), u.detail("Text reminders", "On. They never say why a visit is needed, or name a medicine" if on else {"stopped": "Off. You stopped them. Calls still work", "paused": "Paused while you're in the hospital", "wrong number": "Off until the office checks your number"}.get(st["state"], "Off. Nobody has turned them on"))), foot=u.button("Stop texts", ico="message", open="texts") if on else u.button("Turn on texts", ico="message", open=None if cant else "texts", off=cant))
        talks = said.get("language") or p.get("language") or "English"; talks_ = talks if talks in SPEAK else "Another language"
        easy = u.card("Accessible communication", u.post("/family/account/choices", u.stack(u.field("print", "Printed instructions", options=[(x, x) for x in PRINT], value=said.get("print") or PRINT[0]), u.field("language", "Preferred spoken language", options=[(x, x) for x in SPEAK], value=talks_), el("button", flow.icon("settings", 20), "Change text size", cls="action secondary", type="button", data_text_size=True), u.dim("The office arranges an interpreter, or your plan in larger print. These pages are in English for now, because FAITH has no translator behind it yet."), u.note("The office has your choices", f"{person_has(q, now)} {answer_by(q, now)}", "cyan") if (q := of("reach me")) else "", ""), cls="pf-form", id="choices"), foot=u.actions(u.sends("Save choices", "choices", "check"), u.button("Language help", tone="ghost", ico="globe", open="language")))
        more = u.card("More options", u.stack(u.button("Costs and assistance", "/family/costs", ico="file"), u.stack(u.pill("Correction request pending"), u.dim(f"{person_has(q, now)} {written_by(q, now)}")) if (q := of("record correction")) else u.button("Ask for a record correction", ico="edit", open="fix"), key_button(c), post("/family/sign-out", el("button", flow.icon("lock", 20), "Sign out", cls="action secondary"), cls="pf-form pf-wide")))
        close = el("button", "Keep access", cls="action secondary", type="button", data_close=True); sheets = [keys(c, now)]
        if sees: sheets.append(u.sheet("remove", f"Remove {who.split()[0]}’s access?", u.note("Your visits stay in place", f"{who} is signed out right away and can't open your visits again. The answers already given stay in your history.", "warn"), u.post("/family/account/remove", hidden(id=h["key"]), u.actions(el("button", "Remove access", cls="action danger"), close), cls="pf-form")))
        else: sheets.append(u.sheet("share", "Share my visits with someone", u.form("/family/account/share", u.field("name", "Their name", required=True, maxlength=80), u.field("tie", "Who are they to you?", options=[(x, x) for x in TIES], value=listed if listed in TIES else TIES[0]), u.field("number", "Their phone number", kind="tel", required=True), u.dim("They'd see your visit times and could answer for you. They'd never see notes, messages or bills. The office calls you to check before anything opens."), save="Send to the office")))
        sheets.append(u.sheet("texts", "Stop text reminders?" if on else "Get text reminders?", u.dim("Your visits stay in place. You can still sign in here and take calls." if on else f"{agency} sends optional reminders about visits, supplies and refills. Message rates may apply. Reply STOP to any of them to end them."), u.form("/family/account/texts", save="Stop reminders" if on else "I agree to reminders", want="stop" if on else "on")))
        sheets.append(u.sheet("fix", "Ask for a record correction", u.form("/family/account/correction", u.field("words", "What's wrong, and what should it say?", rows=4, required=True), u.dim("What was signed stays as it is while the office looks at it with you."), save="Send for review")))
        return "Account and sharing", j(u.heading("Account and sharing", f"{g.me['name']} · Personal settings", u.button("My visits", "/family/visits", ico="calendar")), urgent(c, now), u.halves(u.stack(family, contact), u.stack(easy, more)), practice()), sheets

    @tap("/family/account/remove", "Patient")
    def remove():
        """At once. Their open pages stop with the next thing they press, and their passkeys and codes stop working."""
        pid = g.me["patient"]
        with eyes() as c: n = c.execute("select end_helpers() n").fetchone()["n"]; note(c, "changed", "Removed a helper's access", ended=n)
        with line.as_line(s, g.me["person_id"]) as c:
            h = store.get(c, "contact", f"contact-{pid}-helper")
            if h and may_see(h): line.upd(c, "contact", f"contact-{pid}-helper", dict(may_hear_about=[], state="ended", stopped=dict(at=line.iso(line.now_of(c)), words=f"{g.me['name']} removed it", kinds=["everything"])), "The patient removed a helper's access")
        return back("Removed. They can't open your visits any more.", "/family/account")
    @tap("/family/account/share", "Patient")
    def share():
        n, number, tie = one("name", 80), one("number", 30), one("tie", 20); tie = tie if tie in TIES else TIES[-1]
        if not n or len(digits(number)) < 7: return back("Type their name and their phone number.", "/family/account", True)
        return asks("sharing", f"Please let {n} see my visits. {tie}, {number}", "/family/account", "The office has it. They'll call you to check before anything opens.", "The office already has a request from you.")
    @tap("/family/account/texts", "Patient")
    def texts():
        pid, want = g.me["patient"], one("want", 5); there = "/family/account"
        with line.as_line(s) as c: line.lock(c, "asks " + pid); st = line.standing(c, pid); now = line.now_of(c); done = st["state"] == ("stopped" if want == "stop" else "on"); tell("Stop the texts", "stop") if want == "stop" and not done else None
        if done: return back("Texts are already off." if want == "stop" else "Texts are already on.", there)
        if want == "stop": return back("Stopped. You won't get any more automated texts. Calls still work.", there)
        if st["kind"] == "Landline" or st["state"] not in ("stopped", "asked", "not asked"): return back("Texts can't go to this number yet. Call the office and they'll check it.", there)
        with line.as_line(s, g.me["person_id"]) as c: store.put(c, "contact", f"contact-{pid}", dict(contact_id=f"contact-{pid}", reaches=g.me["name"], number=dict(number=st["number"], kind=st["kind"]), state="on", confirmed_at=dict(at=line.iso(now), how="Signed in to their own page and said yes"), agreed_to=[dict(kind=x, at=line.iso(now)) for x in ("visits", "supplies", "refills")], how_they_agreed=dict(told="Optional reminders about visits, supplies and refills. Message rates may apply. Reply STOP to end them", said="I agree to reminders", way="Their own page")), pid, why="Said yes to texts on their own page")
        return back("On. Reply STOP to any text to end them.", there)
    @tap("/family/account/choices", "Patient")
    def choices():
        a, b = one("print", 20), one("language", 20); a, b = a if a in PRINT else PRINT[0], b if b in SPEAK else SPEAK[0]; pid = g.me["patient"]
        with line.as_line(s, g.me["person_id"]) as c:
            line.lock(c, "asks " + pid); was = (store.get(c, "contact", f"contact-{pid}") or {}).get("language_and_form") or {}; p = store.get(c, "patients", pid); same = (was.get("print") or PRINT[0], was.get("language") or p.get("language") or "English") == (a, b)
            if same: return back("Nothing changed.", "/family/account")
            store.put(c, "contact", f"contact-{pid}", dict(contact_id=f"contact-{pid}", language_and_form={**was, "print": a, "language": b, "at": line.iso(line.now_of(c)), "by": g.me["name"]}), pid, why="How the patient wants to be reached")
        return asks("reach me", f"I'd like my instructions in {a.lower()}, and to speak {b if b != 'Another language' else 'another language'}", "/family/account", "Saved. The office arranges it and tells you.", "Saved.")
    @tap("/family/account/correction", "Patient")
    def correction():
        w = one("words")
        return asks("record correction", w, "/family/account", "The office has it. What was signed stays as it is while they look.", "The office already has a correction from you. Call them to add to it.") if w else back("Say what's wrong first.", "/family/account", True)

    # ---- The office opens the door, from the chart

    @k.change("/patients/<pid>/invite", writes="contact")
    def invite(pid):
        """Sets up a sign-in for the patient, or for the one helper the patient named. The invitation is a routine text, so it goes only where a text may go. Everyone else hears it by phone."""
        there, now, f = f"/patients/{pid}", None, request.form; helper = f.get("who") == "Helper"; me = g.me; tell_by_phone = f"Tell them by phone: go to {request.host}/family and press Send me a code instead."
        with k.seen() as c:
            p = store.get(c, "patients", pid); allowed = p and c.execute("select writes_for('contact', %s) y", (pid,)).fetchone()["y"]; now = k.now(c)
            if not allowed: return k.refuse("Invite somebody to their own pages", pid)
            st = line.as_faith(s, pid)
            if st["state"] == "ended": return k.back("The chart is closed, so there's nobody to invite.", to=there)
            if not helper and st["state"] == "wrong number": return k.back("That number may be somebody else's. Check it with the patient first.", to=there)
            line.lock(c, "invite " + pid)
            if helper:
                name_, number, tie = desk_word("name", 80), digits(f.get("number")), f.get("tie") if f.get("tie") in TIES else TIES[-1]
                old = store.get(c, "contact", f"contact-{pid}-helper") or {}; full = f.get("number", "").strip()[:30]
                if not number and may_see(old) and str(old.get("reaches") or "").partition(",")[0] == name_: full = flat(old, "number", "number") or ""; number = digits(full)
                if not name_ or len(number) < 7: return k.back("Type the helper's name and phone number.", to=there, again=True)
                if f.get("asked") != "yes": return k.back("Ask the patient first. Only the patient can let somebody see their visits.", to=there, again=True)
                store.put(c, "contact", f"contact-{pid}-helper", dict(contact_id=f"contact-{pid}-helper", reaches=f"{name_}, {tie}", number=dict(number=full, kind=None), came_from=dict(by=me["name"], at=line.iso(now), how="The patient said so"), may_hear_about=["visits"], state="on"), pid, why="The patient named a helper")
            else: name_ = f"{p['first']} {p['last']}"
            who = c.execute("select invite_family(%s, %s, %s) x", (pid, "Helper" if helper else "Patient", name_)).fetchone()["x"]; k.note(c, "changed", "Opened the family pages", pid, who=who)
            if helper: return k.back(f"Set up. {tell_by_phone} The code goes to {name_.split()[0]}'s own number, with the patient's birth date.", to=there)
            if "A text" not in m.ways(st["state"], st["kind"], st["language"], st["interpreter"]): return k.back(f"Set up. {tell_by_phone}", to=there)
            t = secrets.token_urlsafe(6); w, about = line.compose(s, st, "invite", now, link=f"{request.host}/family?i={t}"); key, new = line.queue(s, c, pid, "invite", w, about, me["person_id"], me["name"])
            if new: c.execute("insert into family_try(id, kind, person_id, secret, ends) values (%s, 'invite', %s, %s, now() + %s * interval '1 day')", (app.digest("invite " + t), who, app.digest("number " + digits(st["number"])), INVITED))
            did, why = line.go(s, c, key, me["person_id"])
        return k.back("The invitation went out by text." if did == "sent" and new else "They already got an invitation today." if did == "sent" else f"Set up, and the text didn't go. {why} {tell_by_phone}", to=there)
    @k.change("/patients/<pid>/invite/close", writes="contact")
    def close_the_pages(pid):
        with k.seen() as c:
            if not c.execute("select writes_for('contact', %s) y", (pid,)).fetchone()["y"]: return k.refuse("Close the family pages", pid)
            n = c.execute("select count(*) filter (where end_family(person_id)) n from (select person_id from person join care_team on staff_id = person_id where patient_id = %s and kind = 'family' and active and (%s = '' or role = %s)) x", (pid, one("who", 10), one("who", 10))).fetchone()["n"]; k.note(c, "changed", "Closed the family pages", pid, closed=n)
        return k.back("Closed. Nobody can sign in with it now." if n else "There was nothing open.", to=f"/patients/{pid}")
    k.family_pages = lambda pid: invite_sheet(k, code_of, agency, pid)          # the chart puts this where it says how the patient is reached

def desk_word(name, most): return " ".join(request.form.get(name, "").split())[:most]

def invite_sheet(k, code_of, agency, pid):
    """On the chart, next to how the patient is reached: who has their own pages, and the sheet that opens and closes them. Returns (the row, the sheet)."""
    d = desk
    with k.seen() as c:
        p = store.get(c, "patients", pid); mine_ = c.execute("select writes_for('contact', %s) y", (pid,)).fetchone()["y"] and k.may_write("contact"); h = store.get(c, "contact", f"contact-{pid}-helper") if k.may("contact") else None; now = k.now(c)
        l = {r["role"]: r for r in c.execute("select person_id, name, role, exists (select 1 from log where log.person_id = person.person_id and did = 'signed in') used from person join care_team on staff_id = person_id where patient_id = %s and kind = 'family' and active", (pid,))}
        codes = c.execute("select id, role, to_char(ends - now(), 'MI') left_ from family_try join person using (person_id) join care_team on staff_id = person_id where patient_id = %s and family_try.kind = 'code' and not used and ends > now() and tries < %s order by made desc", (pid, TRIES)).fetchall() if g.me["real_role"] == "Founder" else []
    st = line.as_faith(k.s, pid); by_text = "A text" in m.ways(st["state"], st["kind"], st["language"], st["interpreter"]); has = lambda r: r and f"{r['name']}, {'signed in before' if r['used'] else 'not signed in yet'}"
    row = d.row("Their own pages", j(" and ".join(r["name"].split()[0] for r in l.values()) or "Nobody's invited", " ", d.btn("Invite" if len(l) < 2 else "Change", open="invite") if mine_ else ""))
    if not mine_: return row, ""
    words_ = m.say("invite", agency=agency, link=f"{request.host}/family", phone=line.PHONE); shut = "The chart is closed" if st["state"] == "ended" else "Check the number first. It may be somebody else's" if st["state"] == "wrong number" else None; url = f"/patients/{pid}/invite"; name_, _, tie = str((h or {}).get("reaches") or "").partition(","); helps = may_see(h); have = flat(h, "number", "number") if helps else None
    me_ = d.stack(d.sub("The patient", has(l.get("Patient")) or f"{p['first']} can see visits, messages, the plan, requests and costs"), d.well(d.stack(el("p", words_), d.txt("Nobody has approved these words yet. It's a practice line, so no real phone gets it.", "small muted"))) if by_text and not shut else d.txt(shut or f"{p['first']} can't get this by text, so you tell {p['first']} by phone. A sign-in code comes by an automated call."), d.flex(d.do(("Send it again" if l.get("Patient") else "Send the invitation") if by_text else "Set it up", url, "primary", who="Patient") if not shut else d.btn("Set it up", off=shut), d.do("Turn off sign-in", url + "/close", "danger", ask=f"Turn off {p['first']}'s sign-in? It stops now, on every phone.", who="Patient") if l.get("Patient") else ""))
    help_ = d.stack(d.sub("One helper", has(l.get("Helper")) or "Somebody the patient names. They see visit times and can answer. Nothing else"), d.form(url, d.wrap("pair", d.say("name", "Their name", value=name_.strip() if helps else "", need=True), d.say("tie", "Who they are", options=list(TIES), value=tie.strip() or p.get("helper"))), d.say("number", f"Their own phone number. Leave it blank to keep the one {ends(have)}" if have else "Their own phone number", "tel", need=not have), d.say("asked", f"{p['first']} told us this person may see the visits", "checkbox"), save="Set up the helper", tone="", who="Helper"), d.do("Turn off the helper's sign-in", url + "/close", "danger", ask="Turn off the helper's sign-in? It stops now, on every phone.", who="Helper") if l.get("Helper") else "") if not shut else ""
    seen = d.note("On the made-up phone", ". ".join(f"{r['role']}: {code_of(r['id'])}" for r in codes[:3]) + ". This is practice, so only the founder sees the text here.", "cyan") if codes else ""
    return row, d.dialog("invite", f"{p['first']}'s own pages", d.stack(seen, me_, help_))
