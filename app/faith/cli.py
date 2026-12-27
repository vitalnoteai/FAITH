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

def create(slug, name, data, start="2026-06-16T10:30"):
    s = settings.create(slug, name)
    with psycopg.connect(ADMIN, autocommit=True) as a:
        for r in ("owner", "app"):
            a.execute(sql.SQL("create role {} login password {} nosuperuser nocreatedb nocreaterole").format(sql.Identifier(s[r]), sql.Literal(s[r + "_password"])))
        a.execute(sql.SQL("create database {} owner {}").format(sql.Identifier(s["db"]), sql.Identifier(s["owner"])))
        a.execute(sql.SQL("revoke all on database {} from public").format(sql.Identifier(s["db"])))
        a.execute(sql.SQL("grant connect on database {} to {}").format(sql.Identifier(s["db"]), sql.Identifier(s["app"])))
    t = time.time(); pw, founder = secrets.token_urlsafe(9), secrets.token_urlsafe(9)
    with db.connect(s, "owner") as c:
        c.execute(schema.BASE); c.execute(schema.shared_records()); c.execute(schema.grants(s["app"]))
        c.execute("insert into agency_clock(now_at) values (%s)", (start,)); c.execute("insert into ai_limit(tell_at, stop_at) values (75, 90)")
        c.execute("insert into person(person_id,name,role,kind,login,password_hash) values ('CODY','Cody Burgamy','Founder','person','cody',%s)", (generate_password_hash(founder),))
        c.cursor().executemany("insert into person(person_id,name,role,kind) values (%s,%s,'Part of FAITH','part of FAITH')", PARTS)
        loader.people(c, data, pw); loader.access_rules(c); loader.rule_library(c)
        got = loader.load(c, data, "FAITH-LOADER", "The made-up agency")
        db.log(c, "FAITH-LOADER", "changed", "Loaded the made-up agency", records=got["records"], parts=got["parts"])
        if got["leaks"]:
            raise SystemExit(f"{len(got['leaks'])} facts would show before they happened, so nothing was loaded: {sorted({x[:2] for x in got['leaks']})}")
    with db.connect(s, "owner", autocommit=True) as c:
        c.execute("analyze")
    s.update(founder_password=founder, staff_password=pw); settings.save(s)
    print(f"{name}: {got['records']:,} records in {got['parts']:,} parts, {time.time() - t:.0f} seconds. Sign-ins are in {settings.path(slug)}")
    return s

def drop(slug):
    s = settings.load(slug)
    with psycopg.connect(ADMIN, autocommit=True) as a:
        a.execute(sql.SQL("drop database if exists {} with (force)").format(sql.Identifier(s["db"])))
        for r in ("owner", "app"):
            a.execute(sql.SQL("drop role if exists {}").format(sql.Identifier(s[r])))
    os.remove(settings.path(slug))

if __name__ == "__main__":
    {"create": create, "drop": drop}[sys.argv[1]](*sys.argv[2:])
