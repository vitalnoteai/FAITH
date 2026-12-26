"""Needs two agencies built only for testing: FAITH_A and FAITH_B name them, FAITH_HOME holds their settings.
Never point these at the agency people are using. The tests move its clock."""
import os, re, sys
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
