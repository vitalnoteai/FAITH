"""Needs two agencies built only for testing: FAITH_A and FAITH_B name them, FAITH_HOME holds their settings.
Never point these at the agency people are using. The tests move its clock."""
import contextlib, fcntl, os, re, sys
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FAITH_HTTP", "1")
from faith import settings, db, web
from datetime import datetime

A, B = os.environ.get("FAITH_A", "test_a"), os.environ.get("FAITH_B", "test_b")

class Person:
    def __init__(self, s, login, password):
        web.fails.clear()
        self.s = s; self.c = web.make(s["slug"]).test_client()
        self.r = self.c.post("/sign-in", data=dict(login=login, password=password))
        t = self.c.get("/more").get_data(as_text=True); m = re.search(r'name="csrf" value="([^"]+)"', t); self.csrf = m.group(1) if m else ""
    def get(self, u): return self.c.get(u)
    def text(self, u): return self.c.get(u).get_data(as_text=True)
    def post(self, u, **d): return self.c.post(u, data=dict(d, csrf=self.csrf))

@pytest.fixture(scope="session")
def a(): return settings.load(A)
@pytest.fixture(scope="session")
def b(): return settings.load(B)
@pytest.fixture
def cody(a):
    p = Person(a, "cody", a["founder_password"]); p.post("/clock", day="2026-06-15", time="23:59"); yield p; p.post("/clock", day="2026-06-15", time="23:59")
@pytest.fixture
def staff(a):
    def go(role, branch=None):
        with db.connect(a, "owner") as c:
            x = c.execute("select * from person where role = %s and (%s::text is null or branch = %s) order by person_id limit 1", (role, branch, branch)).fetchone()
        p = Person(a, x["login"], a["staff_password"]); p.row = x; return p
    return go

@contextlib.contextmanager
def turn():
    """FAITH runs one setup command at a time on a machine, and says so to the second one. Test files that open agencies side by side wait for each other here instead."""
    with open(os.path.join(settings.HOME, ".test-turn"), "w") as h: fcntl.flock(h, fcntl.LOCK_EX); yield

@pytest.fixture(scope="module", autouse=True)
def tidy():
    """Takes out what a file added, so the next file on this agency finds the 1,000 patients it expects."""
    s = settings.load(A)
    with db.connect(s, "owner") as c: rule = c.execute("select max(library_id) n from library").fetchone()["n"]; ends = c.execute("select library_id i, ends_on e from library").fetchall(); folk = [r["person_id"] for r in c.execute("select person_id from person")]; top = c.execute("select max(batch_id) b from batch").fetchone()["b"]; out = c.execute("select count(*) n from outside").fetchone()["n"]; team = {(r["staff_id"], r["patient_id"]) for r in c.execute("select staff_id, patient_id from care_team")}; aside = [r["part_id"] for r in c.execute("select part_id from set_aside")]
    yield
    with db.connect(s, "owner") as c:
        c.execute("delete from device_sent where visit in (select record_key from part where batch_id > %s and source = 'visits')", (top,))
        back = c.execute("delete from set_aside where not part_id = any(%s)", (aside,)).rowcount          # charting a visit sets the agency's own later version of it aside
        if c.execute("delete from part where batch_id > %s", (top,)).rowcount or back: c.execute("update worked_state set version = 'none'")
        if not out: c.execute("delete from outside")
        if c.execute("select max(library_id) n from library").fetchone()["n"] > rule:          # a rule somebody added without code, and the version it cut short
            c.execute("delete from library_aside"); c.execute("alter table library disable trigger user"); c.execute("delete from library where library_id > %s", (rule,)); [c.execute("update library set ends_on = %s where library_id = %s and ends_on is distinct from %s", (x["e"], x["i"], x["e"])) for x in ends]; c.execute("alter table library enable trigger user"); c.execute("update worked_state set version = 'none'")
        c.execute("update person set active = false, first_until = null where kind = 'person' and login is not null and not person_id = any(%s)", (folk,))          # somebody a test hired and signed in. What they did keeps their number, so they stay on file and work here no more
        c.execute("delete from session"); c.execute("delete from family_session")          # everybody the file signed in, and whoever it let go
        c.execute("delete from person where kind = 'person' and login is null and not person_id = any(%s) and person_id not in (select staff_id from care_team)", (folk,)); c.execute("delete from addition where batch_id > %s", (top,)); c.execute("delete from place where place_id > 1")
        for r in c.execute("select staff_id, patient_id from care_team").fetchall():
            if (r["staff_id"], r["patient_id"]) not in team: c.execute("delete from care_team where staff_id = %s and patient_id = %s", (r["staff_id"], r["patient_id"]))
