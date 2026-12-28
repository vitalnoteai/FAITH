"""FAITH_AGENCY=slug python3 -m faith.host    the practice agency at an address on the internet

The first start builds the made-up agency and works everything out before anybody can sign in, which takes about a minute. Every start after that opens the one that's there, with whatever people did in it.
FAITH_ADMIN is the address of a PostgreSQL login that can make databases, and FAITH_HOME is a folder that's kept when the program is replaced.
With FAITH_OWNER_EMAIL, set FAITH_PUBLIC_URL, FAITH_MAIL_FROM and RESEND_API_KEY for email setup. Otherwise FAITH_FIRST_PASSWORD is the founder's first password, at least 16 characters. It opens one page, where whoever has it picks their own, and then it's no good any more. Changing it and starting again gives the founder a new one.
A different FAITH_AGENCY builds a fresh copy next to the old one."""
import hashlib, os, sys, time
from datetime import timedelta
from werkzeug.security import check_password_hash, generate_password_hash
from . import cli, db, engine, hosted_access, owner, schema, settings
from .setup import DATA

NAME = "Marlow Home Health (made up)"
def shape(s): return hashlib.sha256((schema.BASE + schema.shared_records() + schema.grants(s["app"])).encode()).hexdigest()[:16]
def first(s, word):
    """The founder's first password, once for each one that's set. It's kept as a hash, and only so the same one isn't given twice."""
    if s.get("first_given") and check_password_hash(s["first_given"], word): return False
    h = generate_password_hash(word)
    with db.connect(s, "owner") as c:
        c.execute("update person set password_hash = %s, first_until = now() + %s, password_at = now() where person_id = 'CODY'", (h, timedelta(days=7))); c.execute("delete from session where person_id = 'CODY'"); db.log(c, "FAITH-LOADER", "changed", "A new first password", who="CODY")
    s["first_given"] = h; settings.save(s); return True

def ready(slug, word):
    """The agency, built if it isn't there yet. A build that was cut off left settings with no founder in them, so it's taken away and started over."""
    mail = owner.configuration()
    if not mail and len(word or "") < 16: raise SystemExit("FAITH_FIRST_PASSWORD has to be at least 16 characters.")
    if os.path.exists(settings.path(slug)):
        saved = settings.load(slug)
        if not saved.get("founder_password"):
            if saved.get("shape") or saved.get("setup") or saved.get("destroyed"):
                raise SystemExit("Incomplete agency settings. Restore the saved settings before starting.")
            print("The last build was cut off. Starting it over.", flush=True)
            cli.drop(slug)
    if not os.path.exists(settings.path(slug)):
        t = time.time(); print("Building the made-up agency.", flush=True); s = cli.create(slug, os.environ.get("FAITH_NAME") or NAME, DATA); s["shape"] = shape(s); settings.save(s); print(f"Built in {time.time() - t:.0f} seconds.", flush=True)
    s = settings.load(slug)
    if s.get("shape") != shape(s): raise SystemExit("This version of FAITH keeps things in a different shape than the copy that's here, so it wasn't opened and nothing in it changed. Put the old version back, or set FAITH_AGENCY to a new short name to build a fresh one.")
    hosted_access.install(s)
    if mail:
        owner.configure(s, mail[0])
    elif s.get("owner_email_enabled"):
        raise SystemExit("Restore the owner email settings. Temporary password setup is disabled.")
    elif first(s, word): print("The founder has a new first password. It's good for 7 days and opens one page.", flush=True)
    t = time.time(); engine.ensure(s, whole=True); print(f"Everything is worked out, in {time.time() - t:.0f} seconds.", flush=True)          # the first person in would have waited for this
    return s

if __name__ == "__main__":
    if not (slug := os.environ.get("FAITH_AGENCY")): sys.exit(__doc__)
    os.umask(0o077); agency = ready(slug, os.environ.get("FAITH_FIRST_PASSWORD"))
    if agency.get("owner_email_enabled"): owner.start(agency)
    from .serve import run
    run()
