"""The hosted practice agency's owner. Only a server setting can choose the mailbox.

This small, additive migration is separate from the agency's clinical tables.
Only the database owner can read the address or redeem a link.
"""
import hashlib
import http.client
import json
import logging
import os
import re
import secrets
import threading
from flask import request
from werkzeug.security import check_password_hash, generate_password_hash
from . import db, settings
from .passwords import why_not
from .ui import desk as d
from .ui.html import el, hidden

log = logging.getLogger(__name__)
MAILBOX = re.compile(r"[A-Za-z0-9_+.-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
TOKEN = re.compile(r"[a-zA-Z0-9_-]{43}")


def configuration():
    email = os.environ.get("FAITH_OWNER_EMAIL", "").strip().lower()
    if not email:
        return None
    sender = os.environ.get("FAITH_MAIL_FROM", "").strip()
    origin = os.environ.get("FAITH_PUBLIC_URL", "").rstrip("/")
    if not all(MAILBOX.fullmatch(x) and len(x) <= 254 and ".." not in x for x in (email, sender)):
        raise SystemExit("Set FAITH_OWNER_EMAIL and FAITH_MAIL_FROM to single email addresses.")
    if not re.fullmatch(r"https://[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", origin):
        raise SystemExit("Set FAITH_PUBLIC_URL to the public HTTPS origin without a path.")
    if not os.environ.get("RESEND_API_KEY", "").strip():
        raise SystemExit("Set RESEND_API_KEY for owner email.")
    return email, sender, origin


def configure(s, email):
    with db.connect(s, "owner") as c:
        c.execute("select pg_advisory_xact_lock(71801)")
        c.execute("""
            create table if not exists owner_mailbox (
                person_id text primary key references person check(person_id='CODY'),
                address text not null, confirmed_at timestamptz,
                pending boolean not null default true, attempted_at timestamptz,
                attempts int not null default 0, outcome text);
            create table if not exists owner_link (
                digest text primary key, credential text not null, expires timestamptz not null);
            revoke all on owner_mailbox, owner_link from public
        """)
        saved = c.execute("select address from owner_mailbox").fetchone()
        if saved and saved["address"] != email:
            raise SystemExit("Owner address differs from the saved address. No change was made.")
        if not saved:
            c.execute("insert into owner_mailbox(person_id, address) values ('CODY', %s)", (email,))
            # Revoke bootstrap credentials immediately, even if mail is unavailable.
            # Keep an already chosen password valid until the owner redeems the link.
            c.execute("""update person set password_hash = null, first_until = null
                         where person_id = 'CODY' and (first_until is not null or %s)""", (not s.get("first_given"),))
            c.execute("delete from session where person_id = 'CODY'")
            # The synthetic data loader assigns the same random credential to
            # every example employee. Retire just that credential, retaining
            # individual staff passwords, roles and the owner's role switcher.
            if s.get("staff_password"):
                hashes = c.execute("""select distinct password_hash from person
                                      where kind = 'person' and password_hash is not null
                                      and person_id <> 'CODY' and password_at is null""")
                for row in hashes.fetchall():
                    if check_password_hash(row["password_hash"], s["staff_password"]):
                        c.execute("""with retired as (
                                         update person set password_hash = null where kind = 'person'
                                         and person_id <> 'CODY' and password_at is null and password_hash = %s
                                         returning person_id)
                                     delete from session where person_id in (select person_id from retired)""",
                                  (row["password_hash"],))
            db.log(c, "FAITH-LOADER", "changed", "Enabled owner email and retired bootstrap sign-ins")
    if not s.get("owner_email_enabled"):
        # Older host versions use a truthy founder_password as a build marker.
        # Never leave the bootstrap passwords themselves in the volume.
        s.update(owner_email_enabled=True, founder_password=True)
        s.pop("staff_password", None)
        settings.save(s)


def profile(s, me):
    if not s.get("owner_email_enabled") or me["person_id"] != "CODY" or me["signed_in"] != "CODY":
        return None
    with db.connect(s, "owner") as c:
        return c.execute("select address, confirmed_at from owner_mailbox where person_id = 'CODY'").fetchone()


def send(email, sender, origin, token):
    """POST to a fixed TLS endpoint. Never log the request, key, response body or URL."""
    message = {
        "from": f"FAITH Home Health <{sender}>", "to": [email],
        "subject": "Set your FAITH owner password",
        "text": f"""Your sign-in name is cody.

Confirm this email address and set your password using the link below. Choose at least 12 characters.

{origin}/owner/password#{token}

The link works once and expires in 30 minutes. Do not forward it.
If you didn't request this email, ignore it. Your password won't change.
"""
    }
    conn = http.client.HTTPSConnection("api.resend.com", timeout=10)
    try:
        conn.request("POST", "/emails", json.dumps(message), {
            "Authorization": "Bearer " + os.environ["RESEND_API_KEY"],
            "Content-Type": "application/json", "User-Agent": "FAITH/1"})
        response = conn.getresponse()
        if response.status not in (200, 201):
            log.error("Owner mail refused (HTTP %d)", response.status)
            return False
        return bool(json.loads(response.read(8192)).get("id"))
    finally:
        conn.close()


def digest(value):
    return hashlib.sha256((value or "").encode()).hexdigest()


def deliver(s):
    """One pending request per agency. Reload after a crash without saving a raw token."""
    email, sender, origin = configuration()
    with db.connect(s, "owner") as c:
        job = c.execute("""update owner_mailbox set attempted_at = clock_timestamp(), attempts = attempts + 1,
                           outcome = 'sending' where address = %s and pending and attempts < 3
                           and (attempted_at is null or attempted_at < now() - interval '2 minutes')
                           returning attempts""", (email,)).fetchone()
        if not job:
            return
        row = c.execute("select password_hash from person where person_id = 'CODY' and active").fetchone()
        if not row:
            c.execute("update owner_mailbox set pending = false, outcome = 'inactive'")
            return
        token = secrets.token_urlsafe(32)
        c.execute("delete from owner_link where expires <= now()")
        c.execute("insert into owner_link values (%s, %s, now() + interval '30 minutes')",
                  (digest(token), digest(row["password_hash"])))
    try:
        accepted = send(email, sender, origin, token)
    except (OSError, http.client.HTTPException, ValueError, AttributeError):
        accepted = False
    if not accepted:
        log.error("Owner mail was not accepted. Check the sending domain and Resend settings.")
    with db.connect(s, "owner") as c:
        # The owner could already have redeemed this or an earlier link.
        c.execute("""update owner_mailbox set pending = %s, outcome = %s
                     where pending and attempts = %s and outcome = 'sending'""",
                  (not accepted and job["attempts"] < 3, "accepted" if accepted else "failed", job["attempts"]))
        if not accepted:
            c.execute("delete from owner_link where digest = %s", (digest(token),))


def worker(s):
    while True:
        try:
            deliver(s)
        except Exception:
            log.error("Owner mail worker could not process the queue. Check database availability.")
        wake.wait(30)
        wake.clear()


wake = threading.Event()


def start(s):
    threading.Thread(target=worker, args=(s,), name="owner-mail", daemon=True).start()


def routes(app, k):
    if not k.s.get("owner_email_enabled"):
        return
    app.open_to_all.update(("owner_request", "owner_link"))

    @app.route("/owner/request", methods=["GET", "POST"])
    def owner_request():
        if request.method == "POST":
            address = request.form.get("email", "").strip().lower()
            if MAILBOX.fullmatch(address):
                with db.connect(k.s, "owner") as c:
                    c.execute("""update owner_mailbox set pending = true, attempts = 0
                                 where address = %s and (not pending or attempts >= 3)
                                 and attempted_at < now() - interval '5 minutes'""", (address,))
                wake.set()
            body = d.txt("If the address matches, check your inbox and spam folder. Wait five minutes before requesting another link.")
        else:
            body = el("form", d.stack(
                d.say("email", "Owner email address", "email", autocomplete="email", need=True),
                el("button", "Send password link", cls="btn primary")), method="post", action="/owner/request")
        return k.cover("AC01", "Owner access", "FAITH Home Health",
                       d.stack(body, d.btn("Back to sign-in", "/sign-in")))

    def expired():
        return k.cover("AC01", "This link is no longer valid", "FAITH Home Health",
                       d.btn("Request another link", "/owner/request", "primary"), code=410)

    @app.route("/owner/password", methods=["GET", "POST"])
    def owner_link():
        token, wrong = "", None
        if request.method == "POST":
            token = request.form.get("token", "")
            if not TOKEN.fullmatch(token):
                return expired()
            with db.connect(k.s, "owner") as c:
                c.execute("select person_id from owner_mailbox for update")
                link = c.execute("select credential from owner_link where digest = %s and expires > clock_timestamp()",
                                 (digest(token),)).fetchone()
                if not link:
                    return expired()
                person = c.execute("""select * from person where person_id = 'CODY' and active
                                      and role = 'Founder' for update""").fetchone()
                if not person or digest(person["password_hash"]) != link["credential"]:
                    return expired()
                password = request.form.get("password", "")
                wrong = why_not(person, password, request.form.get("again", ""))
                if password == token:
                    wrong = "Choose a password of your own."
                if not wrong:
                    replacement = generate_password_hash(password)
                    if not c.execute("delete from owner_link where digest = %s and expires > clock_timestamp()",
                                     (digest(token),)).rowcount:
                        return expired()
                    c.execute("delete from owner_link")
                    c.execute("""update owner_mailbox set confirmed_at = clock_timestamp(), pending = false,
                                 outcome = 'confirmed'""")
                    c.execute("""update person set password_hash = %s, first_until = null, password_at = now()
                                 where person_id = 'CODY'""", (replacement,))
                    c.execute("delete from session where person_id = 'CODY'")
                    db.log(c, "CODY", "changed", "Confirmed owner email and set password")
                    from .areas.base import fails
                    fails.pop((k.s["slug"], person["login"]), None)
                    return k.signed_in(c, person)
        form = el("form", hidden(token=token), d.stack(
            d.txt("Your sign-in name is cody. Saving your password confirms your email and signs out other devices."),
            d.note(wrong, "", "warn") if wrong else "",
            d.say("password", "New password", "password", autocomplete="new-password", need=True,
                  minlength=12, maxlength=1024, hint="At least 12 characters"),
            d.say("again", "Repeat password", "password", autocomplete="new-password", need=True),
            el("button", "Confirm email and sign in", cls="btn primary")),
            method="post", action="/owner/password", id="owner-password")
        return k.cover("AC01", "Set your password", "FAITH Home Health",
                       d.stack(form, el("noscript", "Enable JavaScript to open the link in your email."),
                               d.btn("Request another link", "/owner/request"),
                               el("script", src="/static/owner.js")), code=400 if wrong else 200)
