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

def make(slug, name):
    """A new agency with nothing in it: its own database, its own two logins and its own settings. Gives back the settings."""
    s = settings.create(slug, name)
    with psycopg.connect(ADMIN, autocommit=True) as a:
        for r in ("owner", "app"):
            a.execute(sql.SQL("create role {} login password {} nosuperuser nocreatedb nocreaterole").format(sql.Identifier(s[r]), sql.Literal(s[r + "_password"])))
        a.execute(sql.SQL("create database {} owner {}").format(sql.Identifier(s["db"]), sql.Identifier(s["owner"])))
        a.execute(sql.SQL("revoke all on database {} from public").format(sql.Identifier(s["db"])))
        a.execute(sql.SQL("grant connect on database {} to {}").format(sql.Identifier(s["db"]), sql.Identifier(s["app"])))
    with db.connect(s, "owner") as c: c.execute(schema.BASE); c.execute(schema.shared_records()); c.execute(schema.grants(s["app"])); loader.access_rules(c)
    return s

def start(c, now, founder, but=()):
    """What every new agency begins with: its clock, the founder, FAITH's own parts and the rule library. but: kinds of rule that belong to the made-up agency and not to this one."""
    c.execute("insert into agency_clock(now_at) values (%s)", (now,)); c.execute("insert into ai_limit(tell_at, stop_at) values (75, 90)")
    c.execute("insert into person(person_id,name,role,kind,login,password_hash) values ('CODY','Cody Burgamy','Founder','person','cody',%s)", (generate_password_hash(founder),))
    c.cursor().executemany("insert into person(person_id,name,role,kind) values (%s,%s,'Part of FAITH','part of FAITH')", PARTS); loader.rule_library(c, but)

def finish(s, founder, staff=None):
    """The new passwords go in the settings, outside the repository. Postgres looks at how much there is of everything."""
    with db.connect(s, "owner", autocommit=True) as c: c.execute("analyze")
    s.update(founder_password=founder, **({"staff_password": staff} if staff else {})); settings.save(s)

def create(slug, name, data, start_at="2026-06-16T10:30"):
    t = time.time(); s = make(slug, name); pw, founder = secrets.token_urlsafe(9), secrets.token_urlsafe(9)
    with db.connect(s, "owner") as c:
        start(c, start_at, founder); loader.people(c, data, pw)
        got = loader.load(c, data, "FAITH-LOADER", "The made-up agency")
        db.log(c, "FAITH-LOADER", "changed", "Loaded the made-up agency", records=got["records"], parts=got["parts"])
        c.execute("insert into place (name, clock_at, part_id, aside, team, saved_by) select 'The day it was opened', now_at, (select coalesce(max(part_id), 0) from part), '{}', (select coalesce(jsonb_agg(t), '[]') from care_team t), 'FAITH-LOADER' from agency_clock")
        if got["leaks"]:
            raise SystemExit(f"{len(got['leaks'])} facts would show before they happened, so nothing was loaded: {sorted({x[:2] for x in got['leaks']})}")
    finish(s, founder, pw)
    print(f"{name}: {got['records']:,} records in {got['parts']:,} parts, {time.time() - t:.0f} seconds. Sign-ins are in {settings.path(slug)}")
    return s

def drop(slug, keep=False):
    """keep: the settings file stays, because an agency that left has its proof there."""
    s = settings.load(slug)
    with psycopg.connect(ADMIN, autocommit=True) as a:
        a.execute(sql.SQL("drop database if exists {} with (force)").format(sql.Identifier(s["db"])))
        for r in ("owner", "app"):
            a.execute(sql.SQL("drop role if exists {}").format(sql.Identifier(s[r])))
    keep or os.remove(settings.path(slug))

if __name__ == "__main__":
    {"create": create, "drop": drop}[sys.argv[1]](*sys.argv[2:])
