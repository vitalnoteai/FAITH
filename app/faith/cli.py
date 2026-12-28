"""python3 -m faith.cli create SLUG "Agency name" DATA_FOLDER    builds one agency
python3 -m faith.cli drop SLUG                                  removes it
FAITH_ADMIN is the address of a PostgreSQL login that can make databases."""
import os, sys, time, secrets
import psycopg
from psycopg import sql
from werkzeug.security import generate_password_hash
from . import settings, schema, loader, db

ADMIN = os.environ.get("FAITH_ADMIN", "host=/var/run/postgresql user=postgres dbname=postgres")
PARTS = [("FAITH-LOADER", "Loader"), ("FAITH-CLOCK", "Clock"), ("FAITH-PERMISSION", "Permission"), ("FAITH-AI", "AI counter"), ("FAITH-WEB", "Screens"), ("FAITH-ENGINE", "Dates and checks"), ("FAITH-LINE", "The patient line"), ("FAITH-STAND-IN", "Stand-ins for the people outside")]

class Taken(Exception): """Something by that name is already there, and these settings didn't make it."""
def mark(s): return f"FAITH copy {s['copy']}"          # written on each login the moment it exists, so a later command can tell whose it is
def roles(a, s):
    with a.transaction():
        for r in ("owner", "app"):
            a.execute(sql.SQL("create role {} login password {} nosuperuser nocreatedb nocreaterole").format(sql.Identifier(s[r]), sql.Literal(s[r + "_password"]))); a.execute(sql.SQL("comment on role {} is {}").format(sql.Identifier(s[r]), sql.Literal(mark(s))))
def make(slug, name, **more):
    """A new agency with nothing in it: its own database, its own two logins and its own settings. Gives back the settings.
    It looks first, before anything is written down. Two people can pick the same short name on two machines that share a database, and the second one's settings must never come to stand for the first one's agency."""
    with psycopg.connect(ADMIN, autocommit=True) as a:
        if a.execute("select 1 from pg_database where datname = %s union all select 1 from pg_roles where rolname = any(%s)", (f"faith_{slug}", [f"faith_{slug}_owner", f"faith_{slug}_app"])).fetchone(): raise Taken(f"There's already a database or a login called faith_{slug}. Nothing was changed")
        s = settings.create(slug, name, **({"host": a.info.host, "port": a.info.port} if not a.info.host.startswith("/") else {}), **more)          # its database is wherever FAITH_ADMIN's is, on this machine or another one
        try: roles(a, s)
        except (psycopg.errors.DuplicateObject, psycopg.errors.UniqueViolation): os.remove(settings.path(slug)); raise Taken(f"Somebody else just made a database called faith_{slug}. Nothing was changed") from None          # at the same moment, on another machine
        a.execute(sql.SQL("create database {} owner {}").format(sql.Identifier(s["db"]), sql.Identifier(s["owner"])))
        a.execute(sql.SQL("revoke all on database {} from public").format(sql.Identifier(s["db"])))
        a.execute(sql.SQL("grant connect on database {} to {}").format(sql.Identifier(s["db"]), sql.Identifier(s["app"])))
    with db.connect(s, "owner") as c: c.execute(schema.BASE); c.execute(schema.shared_records()); c.execute(schema.grants(s["app"])); loader.access_rules(c)
    return s

def start(c, now, founder, but=(), new=False):
    """What every new agency begins with: its clock, the founder, FAITH's own parts and the rule library. but: kinds of rule that belong to the made-up agency and not to this one. new: it hasn't written policies of its own yet."""
    c.execute("insert into agency_clock(now_at) values (%s)", (now,)); c.execute("insert into ai_limit(tell_at, stop_at) values (75, 90)")
    c.execute("insert into person(person_id,name,role,kind,login,password_hash) values ('CODY','Cody Burgamy','Founder','person','cody',%s)", (generate_password_hash(founder),))
    c.cursor().executemany("insert into person(person_id,name,role,kind) values (%s,%s,'Part of FAITH','part of FAITH')", PARTS); loader.rule_library(c, but, new)

def finish(s, founder, staff=None):
    """The new passwords go in the settings, outside the repository. Postgres looks at how much there is of everything."""
    with db.connect(s, "owner", autocommit=True) as c: c.execute("analyze")
    s.update(founder_password=founder, **({"staff_password": staff} if staff else {})); settings.save(s)

def first_place(c):
    """The day the practice clock can always go back to."""
    c.execute("insert into place (name, clock_at, part_id, aside, team, saved_by) select 'The day it was opened', now_at, (select coalesce(max(part_id), 0) from part), '{}', (select coalesce(jsonb_agg(t), '[]') from care_team t), 'FAITH-LOADER' from agency_clock")

def create(slug, name, data, start_at="2026-06-16T10:30"):
    t = time.time(); s = make(slug, name); pw, founder = secrets.token_urlsafe(9), secrets.token_urlsafe(9)
    with db.connect(s, "owner") as c:
        start(c, start_at, founder); loader.people(c, data, pw)
        got = loader.load(c, data, "FAITH-LOADER", "The made-up agency")
        db.log(c, "FAITH-LOADER", "changed", "Loaded the made-up agency", records=got["records"], parts=got["parts"])
        first_place(c)
        if got["leaks"]:
            raise SystemExit(f"{len(got['leaks'])} facts would show before they happened, so nothing was loaded: {sorted({x[:2] for x in got['leaks']})}")
    finish(s, founder, pw)
    print(f"{name}: {got['records']:,} records in {got['parts']:,} parts, {time.time() - t:.0f} seconds. Sign-ins are in {settings.path(slug)}")
    return s

def drop(slug, keep=False):
    """keep: the settings file stays, because an agency that left has its proof there."""
    s = settings.load(slug)
    with psycopg.connect(ADMIN, autocommit=True) as a:
        if any(r[0] not in (None, mark(s) if s.get("copy") else None) for r in a.execute("select shobj_description(oid, 'pg_authid') from pg_roles where rolname = any(%s)", ([s["owner"], s["app"]],)).fetchall()): raise Taken(f"The database faith_{slug} belongs to another copy of FAITH, so it was left alone. These settings are for one that isn't there any more")
        a.execute(sql.SQL("drop database if exists {} with (force)").format(sql.Identifier(s["db"])))
        for r in ("owner", "app"):
            a.execute(sql.SQL("drop role if exists {}").format(sql.Identifier(s[r])))
    keep or os.remove(settings.path(slug))

if __name__ == "__main__":
    what, *rest = sys.argv[1:] or [""]
    if (what, len(rest)) not in (("create", 3), ("create", 4), ("drop", 1)): sys.exit(__doc__)          # anything else that goes wrong in there is a real fault and shows as one
    if what == "drop" and not os.path.exists(settings.path(rest[0])): sys.exit("There's no agency with that short name.")
    try: {"create": create, "drop": drop}[what](*rest)
    except Taken as e: sys.exit(f"{e}.")
