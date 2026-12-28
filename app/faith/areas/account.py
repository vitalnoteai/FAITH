"""A person's own account: giving the password again, their workspace, what they prefer, and locking the screen. AC02 to AC05,
ported from docs/design/faith/1.3/desktop/operations.js. There are no passkeys and no phone sign-in, so nothing here offers one."""
import re, secrets
from urllib.parse import urlencode
from flask import request, redirect, g
from psycopg.types.json import Jsonb
from werkzeug.security import generate_password_hash
from .. import db
from ..passwords import why_not
from ..ui import desk as d
from ..ui.html import j, el, post, hidden
from .base import help_sheet

FRESH = "15 minutes"          # how long a password counts before something sensitive asks for it again
ALERTS = [("changes", "Changes to my schedule or patients", [("now", "Right away"), ("day", "In my daily summary")]), ("due", "A date coming up on my work", [("now", "Right away"), ("day", "In my daily summary"), ("no", "Don't tell me")]),
          ("summary", "My daily summary", [("start", "Start of the day"), ("end", "End of the day"), ("no", "Don't send one")])]
def here(to):
    """A page in this app. Browsers strip tabs and newlines before interpreting a URL."""
    if not to or not to.startswith("/") or to.startswith("//") or re.search(r"[\\\x00-\x1f\x7f]", to):
        return "/"
    return to

def ago(mins):
    n, word = (mins, "minute") if mins < 60 else (mins // 60, "hour")
    return "Just now" if mins < 2 else f"{n} {word}{'' if n == 1 else 's'} ago"

def routes(app, k):
    s = k.s
    branch = lambda: f"{g.me['branch']} branch" if g.me["branch"] and g.me["branch"] != "All" else "All branches"
    out = lambda text: post("/sign-out", el("button", text, cls="cyan plainlink"), cls="inline")
    word = lambda wrong: [d.note(wrong, "", "warn") if wrong else "", d.say("password", f"Password for {g.me['real_name']}", "password", autocomplete="current-password", need=True, autofocus=True)]

    def right_password():
        """None when the password matches the one who signed in, and says so on the session. Otherwise what to tell them."""
        with db.connect(s) as c:
            who = c.execute("select login from person where person_id = %s", (g.me["signed_in"],)).fetchone()["login"]
            p, wrong = k.matches(c, who, request.form.get("password", ""))
            if p:
                changed = c.execute("""update session set verified_at = clock_timestamp(), locked = false
                    where token_hash = %s and person_id = %s and locked = %s and ends > clock_timestamp()
                    and exists (select 1 from person where person_id = %s and active and password_hash = %s)""",
                    (g.me["token_hash"], p["person_id"], g.me["locked"], p["person_id"], p["password_hash"]))
                if not changed.rowcount: return "This sign-in has changed. Sign in again."
        return wrong

    def typed():
        reserved = {"csrf", "password", "new_password", "current_password", "again", "key", "token", "to", "back", "held", "once", "once_words"}
        return {n: v for n, v in request.form.items() if n not in reserved}

    # AC02
    def ask(to, back="/", wrong=None, held=None):
        """back: where to go instead. held: a form they'd already filled in. It waits here, and goes on its way once the password is right."""
        keep = j(hidden(to=to, back=back), hidden(held="yes", **held) if held is not None else "")
        return k.cover("AC02", "Verify it's you", "Secure access", d.stack(d.txt(f"{s['name']} · staff access"),
            post("/verify", keep, d.stack(d.well(d.row(d.sub("Use your password", "FAITH doesn't have passkeys yet."), d.icon("lock", 24))), *word(wrong), el("button", "Continue", cls="btn primary"))),
            d.btn("Go back without it", back), d.note("Can't remember it?", "Ask your agency's administrator. No patient information is needed."), out("Cancel and return to sign-in")), code=401 if wrong else 200)
    def sure(back="/"):
        """Call this before something sensitive. None when the password was given lately. Otherwise the page to send back."""
        with k.seen() as c:
            session = c.execute("select verified_at > now() - %s::interval ok from session where token_hash = %s", (FRESH, g.me["token_hash"])).fetchone()
        if not session: return redirect("/sign-in")
        if session["ok"]: return None
        if request.method == "GET":
            return redirect("/verify?" + urlencode({"to": request.full_path.rstrip("?"), "back": back}))
        return ask(request.path, back, held=dict(typed(), held_once=request.form.get("once", "")))
    k.sure = sure

    @k.screen("AC02")
    def verify(): return ask(here(request.args.get("to")), here(request.args.get("back")))

    @k.change("/verify")
    def verified():
        f = request.form; to, held = here(f.get("to")), typed() if f.get("held") else None
        wrong = right_password()
        if wrong: return ask(to, here(f.get("back")), wrong, held)
        with k.seen() as c: k.note(c, "changed", "Gave the password again")
        if held is None: return redirect(to, 303)
        # A 307 would post the password itself to the next page. Send only the
        # original fields and the original receipt key to the intended form.
        if not to.startswith(("/admin/people/", "/admin/obligations/")): return k.refuse("Resume a form")
        key = held.pop("held_once", "") or secrets.token_urlsafe(12)
        return k.cover("AC02", "Identity verified", "Secure access", d.stack(
            d.txt("Your changes haven't been saved yet. Continue to submit them.", "muted"),
            el("form", hidden(csrf=g.me["csrf"], once=key, back=here(f.get("back")), **held),          # so a change that's turned down goes back to its own page, with what was typed
               el("button", "Submit changes", cls="btn primary"), method="post", action=to),
            d.btn("Go back without saving", here(f.get("back")))))

    # AC03
    @k.screen("AC03")
    def workspace():
        me, other = g.me, g.me["person_id"] != g.me["signed_in"]; boss = me["real_role"] == "Founder"
        body = d.stack(d.sub(me["real_name"], s["name"]), d.well(d.between(d.sub(me["role"], f"{branch()} · as {me['name']}" if other else branch()), d.tag("Selected", "mint"))),
            el("a", d.well(d.between(d.sub("Work as someone else", "Anyone, at any branch"), d.tag("Founder only", "warn"))), href="/more", cls="welllink") if boss else "",
            d.note("One role at a time", "Working as someone else reloads your lists and what you're allowed to see. The log keeps both names." if boss else "You have one job here, and it decides what you see. An administrator can change it."),
            d.btn(f"Open {branch() if branch() != 'All branches' else 'all branches'}", "/", "primary"), out("Sign out"))
        return k.cover("AC03", "Choose your workspace", "1 active assignment", body)

    # AC04
    @k.screen("AC04")
    def profile():
        with k.seen() as c:
            p = (c.execute("select body from preference where person_id = %s", (g.me["person_id"],)).fetchone() or {"body": {}})["body"]; now = k.now(c)
            login = c.execute("select login from person where person_id = %s", (g.me["person_id"],)).fetchone()["login"]
            open_ = c.execute("select md5(token_hash) id, token_hash = %s here, device, locked, extract(epoch from now() - last_used)::int / 60 mins, extract(epoch from now() - started)::int / 60 since from session where person_id = %s and ends > now() order by token_hash <> %s, last_used desc", (g.me["token_hash"], g.me["signed_in"], g.me["token_hash"])).fetchall()
            k.note(c, "read", "Own profile and preferences")
        name = lambda x: "This computer" if x["here"] and x["device"] == "Computer" else "This phone or tablet" if x["here"] else x["device"] or "A device"
        said = lambda x: d.tag("Current", "mint") if x["here"] else f"{'Locked, last' if x['locked'] else 'Last'} used {ago(x['mins']).lower()}"
        big = p.get("text", request.cookies.get("faith_text", "normal")); pick = lambda n, options, v: el("select", (el("option", t, value=o, selected=o == v) for o, t in options), name=n, cls="say", id=n)
        mine = g.me["person_id"] == g.me["signed_in"]
        mailbox = ""
        if mine and g.me["signed_in"] == "CODY" and s.get("owner_email_enabled"):
            from .. import owner
            contact = owner.profile(s, g.me)
            if contact:
                status = d.tag("Confirmed", "mint") if contact["confirmed_at"] else d.tag("Awaiting confirmation", "warn")
                mailbox = d.stack(d.row("Owner email", status),
                                  el("span", contact["address"], style="overflow-wrap:anywhere"))
        account = d.panel("Account", d.stack(
            d.between(d.sub(g.me["name"], f"{g.me['role']} · {branch()}"),
                      d.wrap("avatar", "".join(x[0] for x in g.me["name"].split()[:2]).upper())),
            d.row("Sign-in name", login), mailbox, d.row("Local time", f"{now:%-I:%M %p, %b %-d}"),
            d.row("Delegated roles", "None"), d.btn("Switch workspace", k.url("AC03")),
            d.btn("Your work, and what FAITH holds about it", k.url("MYW"))))
        password = d.dialog("password", "Change your password", d.form("/account/password",
            d.say("password", "Current password", "password", need=True, autocomplete="current-password"),
            d.say("new_password", "New password", "password", need=True, autocomplete="new-password", minlength=12, hint="At least 12 characters"),
            d.say("again", "Repeat the new password", "password", need=True, autocomplete="new-password"),
            d.txt("Every device will be signed out, including this one. Sign in again with your new password."),
            save="Change password")) if mine else ""
        sessions = d.panel("Active sessions", d.stack(*[d.row(name(x), said(x)) for x in open_[:4]], d.btn("Review devices", open="devices"), d.btn("Change password", open="password") if mine else ""))
        look = d.panel("Display & language", d.stack(d.grid(2, d.field("Language", "English (US)"), d.say("text", "Text size", options=[("normal", "Standard"), ("large", "Large · 113%")], value=big)), d.row("High contrast", d.tag("Always on", "mint")), d.row("Reduce motion", "Follows your device"), d.row("Table rows", "Comfortable")))
        tell = d.panel("Notifications", d.stack(*[d.row(el("label", label, for_=n), pick(n, options, p.get("alerts", {}).get(n, options[0][0]))) for n, label, options in ALERTS],
            d.note("Required alerts stay on", "Danger to a patient, and anything already late, goes to whoever's on duty. Nothing you choose here turns that off. FAITH isn't sending alerts yet, so your choices are kept for when it does.", "warn")))
        def device(x): return d.well(d.between(d.sub(name(x), f"Signed in {ago(x['since']).lower()}. Last used {ago(x['mins']).lower()}{', and locked' if x['locked'] else ''}"), d.tag("Current", "mint") if x["here"] else d.do("End it", "/account/sessions/end", session=x["id"])))
        devices = d.dialog("devices", "Where you're signed in", d.stack(*map(device, open_), d.txt("Ending one signs that device out the next time it's touched. Every sign-in ends by itself after 12 hours."), post("/lock", hidden(back="/account/preferences"), el("button", d.icon("lock", 22), "Lock this screen", cls="sheetButton"))))
        body = post("/account/preferences", d.cols(1, 1.45, j(account, sessions), j(look, tell)), id="prefs")
        return k.desk("AC04", body, actions=[el("button", "Undo edits", cls="btn", type="reset", form="prefs"), el("button", "Save preferences", cls="btn primary", form="prefs")], dialogs=[devices, password])

    @k.change("/account/password")
    def change_password():
        """Only the signed-in person can change their own password."""
        who = g.me["signed_in"]
        if who != g.me["person_id"]: return k.refuse("Change a password while working as somebody else")
        f = request.form
        pw = f.get("new_password", "")
        with db.connect(s) as c:
            login = c.execute("select login from person where person_id = %s", (who,)).fetchone()["login"]
            person, wrong = k.matches(c, login, f.get("password", ""))
        if not person: return k.back(wrong, to="/account/preferences", box="password")
        if person["first_until"] or person["person_id"] != who: return k.refuse("Change password")
        reason = why_not(person, pw, f.get("again", ""))
        if reason: return k.back(reason, to="/account/preferences", box="new_password")
        new_hash = generate_password_hash(pw)
        # Recheck after hashing. A reset or lock on a different device wins, even
        # when it happened while the current password was being checked.
        with db.connect(s, "owner") as c:
            unchanged = c.execute("""select 1 from person where person_id = %s and kind = 'person'
                and active and first_until is null and password_hash = %s for update""",
                (who, person["password_hash"])).fetchone()
            current = unchanged and c.execute("""select 1 from session where token_hash = %s and person_id = %s
                and acts_as is null and not locked and ends > clock_timestamp() for update""",
                (g.me["token_hash"], who)).fetchone()
            if not current:
                k.note(c, "refused", "Password change after sign-in changed")
                return redirect("/sign-in")
            c.execute("update person set password_hash = %s where person_id = %s", (new_hash, who))
            c.execute("delete from session where person_id = %s or acts_as = %s", (who, who))
            k.note(c, "changed", "Changed own password and ended all sign-ins")
        response = k.back("Password changed. Sign in again with your new password.", to="/sign-in")
        response.delete_cookie("faith_session")
        return response

    @k.change("/account/preferences")
    def preferences():
        f = request.form; body = {"text": "large" if f.get("text") == "large" else "normal", "alerts": {n: f[n] if f.get(n) in dict(options) else options[0][0] for n, _, options in ALERTS}}
        with k.seen() as c:
            c.execute("insert into preference(person_id, body) values (%s, %s) on conflict (person_id) do update set body = preference.body || excluded.body, changed_at = now()", (g.me["person_id"], Jsonb(body))); k.note(c, "changed", "Own preferences", now=body)
        return size(k.back("Your preferences are saved", to="/account/preferences"), body)
    def size(r, body): r.set_cookie("faith_text", body.get("text", "normal"), max_age=31536000, samesite="Strict"); return r
    def dress(r, person):
        """At sign-in: this person's own text size, whatever the last person here used."""
        with db.as_person(s, person) as c: p = c.execute("select body from preference where person_id = %s", (person,)).fetchone()
        return size(r, p["body"] if p else {})
    k.dress = dress

    @k.change("/account/sessions/end")
    def end_session():
        with k.seen() as c:
            n = c.execute("delete from session where md5(token_hash) = %s and person_id = %s and token_hash <> %s", (request.form.get("session", ""), g.me["signed_in"], g.me["token_hash"])).rowcount
            if n: k.note(c, "changed", "Ended another of their own sign-ins")
        return k.back("That device is signed out" if n else "That sign-in had already ended", to="/account/preferences")

    # AC05
    def locked(wrong=None):
        if not g.me["locked"]:
            return k.cover("AC05", "Lock this screen", "Session open", d.stack(d.txt("Patient information hides until you give your password again. Use it when you step away from a shared computer.", ""),
                d.well(d.stack(d.between(d.sub("Signed in", f"{g.me['real_name']}, {g.me['real_role']}"), d.icon("lock", 24)), post("/lock", hidden(back="/account/preferences"), d.stack(el("button", "Lock it now", cls="btn primary"))))), d.btn("Back to my profile", k.url("AC04")), d.note("Nothing is lost", "You'll come back to the page you were on. What you'd typed and hadn't saved won't be there.")))
        return k.cover("AC05", "Workspace locked", "Session paused", d.stack(d.txt("Sign in again to continue. Patient information is hidden while this workspace is locked.", ""),
            d.well(post("/unlock", d.stack(d.between(d.sub("Agency sign-in", "Use the password your agency gave you."), d.icon("lock", 24)), *word(wrong), el("button", "Verify identity", cls="btn primary")))),
            post("/sign-out", d.stack(el("button", "Sign in as another user", cls="btn"))), d.note("Returning to your work", "You'll go back to the page you were on. FAITH checks what you're allowed to see and opens the latest record."), el("button", "Need help signing in?", cls="cyan plainlink", type="button", data_open="help")), extra=[help_sheet()], code=401 if wrong else 200)

    @k.screen("AC05")
    def recover(): return locked()

    @k.change("/lock")
    def lock():
        at = here(request.form.get("back"))
        with k.seen() as c: c.execute("update session set locked = true, left_at = %s where token_hash = %s", (at, g.me["token_hash"])); k.note(c, "changed", "Locked the screen")
        return redirect("/session/recover", 303)

    @app.post("/unlock")
    def unlock():
        wrong = right_password()
        if wrong: return locked(wrong)
        with k.seen() as c:
            session = c.execute("select left_at from session where token_hash = %s", (g.me["token_hash"],)).fetchone()
            if not session: return redirect("/sign-in", 303)
            k.note(c, "changed", "Unlocked the screen")
        return redirect(here(session["left_at"]), 303)
