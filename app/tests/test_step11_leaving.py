"""HH-692: an agency leaves with everything, another copy comes up from its export and matches, and only then is the first copy destroyed.
Everything here happens to a throwaway agency this file makes, and never to the one the other tests share."""
import csv, json, os, re, shutil, subprocess, sys
from urllib.parse import unquote
import psycopg, pytest
from faith import cli, db, engine, leave, settings, store, web
from conftest import A, Person
from test_step11_adding import ONE, mark
DATA = os.path.join(os.path.dirname(__file__), "..", "..", "data", "made-up-agency"); OLD, NEW, PLAIN = f"{A}_old", f"{A}_new", f"{A}_plain"; NAME = "Heronwood Home Health (made up)"
said = lambda r: unquote(r.headers.get("Set-Cookie", ""))
def gone(x):
    if os.path.exists(settings.path(x)):
        try: cli.drop(x)
        except KeyError: os.remove(settings.path(x))          # it was destroyed already, and only its proof is left

@pytest.fixture(scope="module")
def old():
    for x in (OLD, NEW, PLAIN): gone(x)
    shutil.rmtree(os.path.join(leave.HOME, OLD), ignore_errors=True); s = cli.create(OLD, NAME, DATA)
    p = Person(s, "cody", s["founder_password"]); p.post("/clock", day="2026-06-15", time="23:59")
    with db.connect(s, "owner") as c:          # the things that must never be in a file: a sign-in, a code, a passkey and an invitation's own code
        c.execute("insert into family_try(id, kind, person_id, secret, ends) values ('CODE-SECRET-1', 'code', 'CODY', 'SECRET-HOLDER', now())"); c.execute("insert into passkey(credential_id, person_id, x, y, uses) values ('KEY-SECRET-2', 'CODY', 'KEY-X-SECRET', 'KEY-Y-SECRET', 0)"); c.execute("insert into family_session(token_hash, person_id, csrf, how, ends) values ('TOKEN-SECRET-3', 'CODY', 'CSRF-SECRET-4', 'code', now())")
        c.execute("insert into outside(service, key, at_clock, body) values ('phones', 'x', now(), '{\"text\": \"Open https://x/family?i=INVITE-SECRET-5 now\"}')")
    with db.as_person(s, "CODY") as c: store.put(c, "conversation", "CNV-X", dict(words="Go to http://localhost/family?i=INVITE-SECRET-6"), "MU-0117", "East", why="a test"); db.log(c, "CODY", "changed", "Sent one", link="http://localhost/family?i=INVITE-SECRET-7")
    yield s
    for x in (OLD, NEW, PLAIN): gone(x)
    shutil.rmtree(os.path.join(leave.HOME, OLD), ignore_errors=True)
def boss(s): return Person(s, "cody", s["founder_password"])
def admin(s): return Person(s, "emp-080", s["staff_password"])
def now(s):
    with db.connect(s, "owner") as c: return leave.current(c)

def test_nothing_can_be_destroyed_before_an_export(old):
    assert "Nobody has made an export yet" in said(boss(old).post("/practice/leaving/destroy", name=NAME)) and "Nobody has made an export yet" in said(boss(old).post("/practice/leaving/destroy/for-good", name=NAME, password=old["founder_password"]))
    with pytest.raises(leave.No): leave.destroy(old, "CODY", NAME)
    assert db.connect(old).__enter__().execute("select 1 one").fetchone()["one"] == 1

def test_only_the_founder_and_the_administrator_open_it(old):
    with db.connect(old, "owner") as c: roles = c.execute("select distinct on (role) role, login from person where kind = 'person' and login is not null and role not in ('Founder', 'Administrator') order by role, person_id").fetchall()
    for r in roles:
        p = Person(old, r["login"], old["staff_password"]); assert [p.get("/practice/leaving").status_code, p.get("/practice/leaving/all.zip").status_code, p.get("/practice/leaving/file/README.txt").status_code, p.post("/practice/leaving/export").status_code, p.post("/practice/leaving/destroy", name=NAME).status_code, p.post("/practice/leaving/off").status_code] == ([200, 404, 404] if r["role"] == "Compliance lead" else [403] * 3) + [403] * 3, r["role"]          # the compliance lead takes the private files, and can't make, call off or destroy anything
    assert boss(old).get("/practice/leaving").status_code == 200 and admin(old).get("/practice/leaving").status_code == 200 and admin(old).post("/practice/leaving/destroy", name=NAME).status_code == 403

def test_the_export_has_a_file_for_every_kind_with_counts_and_checksums_that_hold(old):
    assert "The export is made" in said(boss(old).post("/practice/leaving/export")); f = now(old)["folder"]; l = leave.manifest(f); here = {os.path.relpath(os.path.join(d, n), f) for d, _, ns in os.walk(f) for n in ns}
    assert here == {r["file"] for r in l} | {"README.txt", "manifest.csv"} and not leave.intact(f)
    with db.connect(old, "owner") as c:
        kinds = {r["source"]: r["n"] for r in c.execute("select source, count(*) n from part group by 1")}; tables = {r["t"] for r in c.execute("select tablename t from pg_tables where schemaname = 'public'")}
        stand = {r["source"]: r["n"] for r in c.execute("select source, count(distinct record_key) n from part where known_at <= (select now_at from agency_clock) and part_id not in (select part_id from set_aside) group by 1")}
    assert {r["file"]: r["lines"] for r in l if r["file"].startswith("history/")} == {f"history/{k}.csv": n for k, n in kinds.items()} and {r["file"]: r["lines"] for r in l if r["file"].startswith("records/")} == {f"records/{k}.csv": n for k, n in stand.items()}
    assert tables == {"part", *leave.TABLES, *(t for t in leave.LEFT_OUT if t != "password_hash")}          # every table either goes or says why it doesn't
    for r in l:
        with open(os.path.join(f, r["file"]), encoding="utf-8", newline="") as h: csv.field_size_limit(10 ** 9); assert sum(1 for _ in csv.reader(h)) - 1 == r["lines"], r["file"]
    t = open(os.path.join(f, "README.txt"), encoding="utf-8").read(); assert NAME in t and f"{sum(kinds.values()):,}" in t and all(v in t for v in leave.LEFT_OUT.values()) and "—" not in t

def test_no_password_code_or_key_is_in_it(old):
    f = now(old)["folder"]; all_ = b"".join(open(os.path.join(d, n), "rb").read() for d, _, ns in os.walk(f) for n in ns)
    with db.connect(old, "owner") as c: never = [r["x"] for r in c.execute("select password_hash x from person where password_hash is not null union select token_hash from session union select csrf from session")]
    never += [old[k] for k in ("owner_password", "app_password", "session_key", "founder_password", "staff_password")] + [f"{a}-SECRET-{n}" for a, n in (("CODE", 1), ("KEY", 2), ("TOKEN", 3), ("CSRF", 4), ("INVITE", 5), ("INVITE", 6), ("INVITE", 7))] + ["SECRET-HOLDER", "KEY-X-SECRET", "KEY-Y-SECRET", "scrypt:", "password_hash"]
    assert len(never) > 20 and [x for x in never if x.encode() in all_] == [] and all_.count(b"?i=left-out") >= 3

def test_nobody_changes_a_record_while_it_waits(old):
    p = boss(old); before = now(old)["upto_part"]; r = p.post("/practice/add/patients", **ONE); assert r.status_code in (302, 423) and "Nothing was saved. An export of everything is waiting" in said(r) + r.get_data(as_text=True), said(r)
    with pytest.raises(psycopg.errors.InsufficientPrivilege), db.as_person(old, "CODY") as c: store.put(c, "conversation", "CNV-Y", dict(words="x"), "MU-0117", "East", why="a test")
    with db.connect(old, "owner") as c: assert c.execute("select max(part_id) m from part").fetchone()["m"] == before

def test_it_loads_into_an_empty_database_with_one_command_and_everything_matches(old):
    f = now(old)["folder"]; r = subprocess.run([sys.executable, "-m", "faith.leave", "load", f, NEW, "Heronwood, the new copy (made up)"], capture_output=True, text=True, cwd=os.path.join(os.path.dirname(__file__), "..")); assert r.returncode == 0 and "Every file is the same" in r.stdout and "DIFFERENT" not in r.stdout, r.stdout[-1500:] + r.stderr[-1500:]
    got = leave.compared(f); assert got["same"] and len(got["files"]) == len(leave.manifest(f)) and all(x["lines"] == x["theirs"] for x in got["files"]); new = settings.load(NEW)
    for s in (old, new):          # both worked out from the first entry, and not from what one of them happened to have in memory
        with db.connect(s, "owner") as c: c.execute("update worked_state set version = 'none'")
    engine._kept.clear(); assert mark(old, ["conversation"]) == mark(new, ["conversation"])          # one made-up text had an invitation code in it, and the copy has the code blanked. It isn't only the records: what FAITH says about them is the same too
    p = Person(new, "cody", new["founder_password"]); assert p.get("/patients/MU-0117").status_code == 200; assert Person(new, "emp-001", new["staff_password"]).get("/").status_code == 200 and p.post("/practice/add/patients", **ONE).status_code == 302 and "This is batch" in p.text("/practice/batches")          # nobody is waiting on that copy, so work goes on there
    t = boss(old).text("/practice/leaving"); assert "Every file matches" in t and "Heronwood, the new copy" in t

def test_a_file_somebody_changed_doesnt_load_and_leaves_nothing_behind(old):
    f = now(old)["folder"]; p = os.path.join(f, "history", "claims.csv"); was = open(p, "rb").read(); open(p, "wb").write(was.replace(b"Paid", b"Owed", 1))
    try:
        assert leave.intact(f) == ["history/claims.csv"]
        with pytest.raises(leave.No, match="history/claims.csv"): leave.load(f, PLAIN, "Nobody")
        assert not os.path.exists(settings.path(PLAIN)) and "isn't what it was" in leave.stands_in_the_way(old) or not now(old)["opened_at"]
    finally: open(p, "wb").write(was)
    with pytest.raises(leave.No, match="already an agency"): leave.load(f, NEW, "Nobody")          # and it never goes on top of one that's there

def test_a_difference_shows_as_one(old):
    new = settings.load(NEW); f = now(old)["folder"]
    with db.connect(new, "owner") as c: c.execute("alter table part disable trigger user"); c.execute("update part set body = body || '{\"phone\": \"555-0000\"}' where part_id = (select min(part_id) from part where source = 'patients')"); c.execute("alter table part enable trigger user")          # only its owner can, and the export still catches it
    bad = [r["file"] for r in leave.compare(new, f) if not r["same"]]; assert "history/patients.csv" in bad and "records/patients.csv" in bad and "history/claims.csv" not in bad and "records/claims.csv" not in bad

def test_somebody_at_the_agency_confirms_it_and_the_founder_cant_do_that_for_them(old):
    word = leave.word_in(now(old)["folder"]); assert boss(old).post("/practice/leaving/opened", word=word).status_code == 403
    q = admin(old); assert "That isn't the check word" in said(q.post("/practice/leaving/opened", word="one-two-three")) and not now(old)["opened_at"]; assert "Nobody at the agency has opened the export" in said(boss(old).post("/practice/leaving/destroy", name=NAME))
    assert "Confirmed" in said(q.post("/practice/leaving/opened", word=word.upper().replace("-", " "))) and now(old)["opened_by"] == "EMP-080"

def test_the_founder_working_as_the_administrator_cant_confirm_it(old):
    with db.connect(old, "owner") as c: c.execute("update leaving set opened_at = null, opened_by = null")
    p = boss(old)
    with db.connect(old, "owner") as c: c.execute("update session set acts_as = 'EMP-080' where person_id = 'CODY'")
    assert "signed in as themselves" in said(p.post("/practice/leaving/opened", word=leave.word_in(now(old)["folder"]))) and not now(old)["opened_at"]
    with db.connect(old, "owner") as c: c.execute("update session set acts_as = null")
    assert "Confirmed" in said(admin(old).post("/practice/leaving/opened", word=leave.word_in(now(old)["folder"])))          # and the administrator still can

def test_something_newer_than_the_export_stops_it(old):
    with db.connect(old, "owner") as c: b = c.execute("select max(batch_id) b from batch").fetchone()["b"]; n = c.execute("insert into part(source, record_key, known_at, body, batch_id) values ('policies', 'late', now(), '{}', %s) returning part_id", (b,)).fetchone()["part_id"]
    assert "Something was added after the export" in said(boss(old).post("/practice/leaving/destroy", name=NAME))
    with db.connect(old, "owner") as c: c.execute("delete from part where part_id = %s", (n,))

def test_a_rule_or_a_person_changed_since_stops_it_too(old):
    with db.connect(old, "owner") as c: c.execute("update person set name = 'Somebody Else' where person_id = 'EMP-001'")
    assert "A person, a rule or a batch changed" in said(boss(old).post("/practice/leaving/destroy", name=NAME))
    with open(os.path.join(now(old)["folder"], "agency", "person.csv"), encoding="utf-8", newline="") as h: was = next(r["name"] for r in csv.DictReader(h) if r["person_id"] == "EMP-001")
    with db.connect(old, "owner") as c: c.execute("update person set name = %s where person_id = 'EMP-001'", (was,))
    assert not leave.stands_in_the_way(old)

def test_it_asks_twice_and_the_wrong_answer_either_time_destroys_nothing(old):
    p = boss(old); assert "That isn't the agency's name" in said(p.post("/practice/leaving/destroy", name="Heronwood"))
    r = p.post("/practice/leaving/destroy", name=NAME); t = r.get_data(as_text=True); assert r.status_code == 200 and "This is the last question" in t and "/practice/leaving/destroy/for-good" in t and db.connect(old).__enter__()
    r = p.post("/practice/leaving/destroy/for-good", name=NAME, password="not it"); assert r.status_code == 400 and "Nothing was destroyed" in r.get_data(as_text=True); assert "Nothing was destroyed" in said(p.post("/practice/leaving/destroy/for-good", name="Heronwood", password=old["founder_password"]))
    assert p.get("/practice/leaving").status_code == 200

def test_then_its_gone_nothing_opens_and_theres_a_dated_proof(old):
    p, q, was = boss(old), admin(old), dict(old); folder = now(old)["folder"]; r = p.post("/practice/leaving/destroy/for-good", name=NAME, password=old["founder_password"]); t = r.get_data(as_text=True); assert r.status_code == 410 and t.startswith("<!doctype html>") and "This copy was destroyed" in t and NAME in t
    for who in ("owner", "app"):
        with pytest.raises(psycopg.OperationalError): db.connect(was, who).__enter__()
    with psycopg.connect(cli.ADMIN) as a: assert not a.execute("select 1 from pg_database where datname = %s", (was["db"],)).fetchone() and not a.execute("select 1 from pg_roles where rolname = any(%s)", ([was["owner"], was["app"]],)).fetchone()
    late = web.make(OLD).test_client()
    for c in (p.c, late):          # the copy that was running, and one started afterward
        for u in ("/", "/sign-in", "/patients/MU-0117", "/practice/leaving", "/practice/leaving/all.zip", "/family", "/static/../sign-in", "/static/nothing.js"): assert c.get(u).status_code in (410, 404) and "MU-0117" not in c.get(u).get_data(as_text=True), u
        assert c.post("/sign-in", data=dict(login="cody", password=was["founder_password"])).status_code == 410
    s = json.load(open(settings.path(OLD))); assert set(s) == {"slug", "name", "destroyed"} and s["destroyed"]["patients"] == 1000 and all(s["destroyed"]["checked"].values()) and not any(was[k] in json.dumps(s) for k in ("owner_password", "app_password", "session_key", "founder_password", "staff_password"))
    proof = open(os.path.join(folder, "PROOF.txt"), encoding="utf-8").read(); from datetime import datetime; assert datetime.now().strftime("%B %-d, %Y") in proof and "Cody Burgamy, Founder" in proof and "Administrator" in proof and s["destroyed"]["manifest_sha256"] in proof and "Cody" not in t
    assert "/static/desk.css" in t and late.get("/static/desk.css").status_code == 200 and p.c.get("/static/desk.css").status_code == 200; assert not leave.intact(folder) and os.path.exists(os.path.join(folder, "after", "log.csv"))          # the export is still whole

def test_the_other_copy_and_the_agency_next_door_never_noticed(old, a):
    for x in (settings.load(NEW), a):
        with db.connect(x) as c: assert c.execute("select 1 one").fetchone()["one"] == 1
