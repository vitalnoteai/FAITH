"""A referring office signs in and sees its own patients, and never another office's (HH-705's second half).
# last: sign-ins are written down, and FAITH never takes a record back"""
import json, os, re, sys
import pytest
sys.path.insert(0, os.path.dirname(__file__))
from conftest import Person
from faith import access, db, engine, store, web
from test_step9_growth import DATA, SUMMER, as_, at, raw, rows, text, told
ONE, OTHER = "555-201-7734", "555-201-8845"
def names(): return {p["patient_id"]: f"{p['first']} {p['last']}" for p in (json.loads(l) for f in sorted(os.listdir(f"{DATA}/patients")) if f.endswith("-patients.jsonl") for l in open(f"{DATA}/patients/{f}"))}

class Office:
    """One browser at the office's door."""
    def __init__(self, a, app): self.a, self.app, self.c = a, app, app.test_client()
    def get(self, u): return self.c.get(u)
    def page(self, u="/office"): r = self.get(u); assert r.status_code == 200, (u, r.status_code); t = r.get_data(as_text=True); self.csrf = re.search(r'name="csrf" value="([^"]+)"', t); return t
    def post(self, u, **d): t = self.c.get("/office", follow_redirects=True).get_data(as_text=True); return self.c.post(u, data=dict(d, csrf=re.search(r'name="csrf" value="([^"]*)"', t)[1]))          # the first one in the form, the way a browser sends it
    def code(self): i = self.c.get_cookie("faith_office_try", path="/office").value; return f"{int(self.app.digest('office code ' + i), 16) % 10**6:06d}"
    def cookie(self): x = self.c.get_cookie("faith_office", path="/office"); return x and x.value
    def come_in(self, number): self.post("/office/code", number=number); self.post("/office/code/check", code=self.code()); return self

@pytest.fixture(scope="module", autouse=True)
def summer(a):
    was = rows(a, "select now_at from agency_clock")[0]["now_at"]; at(a, SUMMER); yield
    for x in ("delete from family_session", "delete from family_try", "update person set active = false where kind = 'office'"): rows(a, x)
    rows(a, "update agency_clock set now_at = %s", was); rows(a, "update worked_state set version = 'none'")
@pytest.fixture(scope="module")
def app(a): return web.make(a["slug"])
@pytest.fixture(scope="module")
def two(a, app):
    """Two offices in one branch, each with one person signed in."""
    sent = {}; [sent.setdefault(r["office_id"], []).append(r["patient_id"]) for r in raw("referrals") if r["received_at"] <= SUMMER.isoformat() and r["branch"] == "North"]; x, y = sorted(sent, key=lambda o: -len(sent[o]))[:2]; rep = as_(a, "Business development", "North"); boss = as_(a, "Administrator")
    assert "can sign in now" in told(rep, f"/partners/{x}/seats", name="Wilhelmina Dray", number=ONE) and "can sign in now" in told(boss, f"/partners/{y}/seats", name="Corwin Ashby", number=OTHER)
    assert "already signs in with that number" in told(boss, f"/partners/{y}/seats", name="Somebody Else", number="+1 " + ONE)
    return dict(x=x, y=y, sent={o: set(sent[o]) for o in (x, y)}, rep=rep, a=Office(a, app).come_in(ONE), b=Office(a, app).come_in(OTHER))

def test_HH_705_an_office_sees_every_patient_it_sent_and_none_of_another_offices(a, two):
    who = names(); every = set(who); shared = lambda t, o: {who[p] for p in every - two["sent"][o] if who[p] in t} - {who[p] for p in two["sent"][o]}
    for door, o in ((two["a"], two["x"]), (two["b"], two["y"])):
        t = text(door.page("/office?all=1")); assert all(who[p] in t for p in two["sent"][o]) and not shared(t, o), (o, sorted(shared(t, o))[:3])
    ids = {o: rows(a, "select person_id p from person where office = %s and active", o)[0]["p"] for o in (two["x"], two["y"])}
    for o in ids:          # the database gives the same answer with no page in the way
        with db.as_person(a, ids[o]) as c: got = {r["patient"] for s in access.FAMILY["Office"] for r in c.execute("select * from office(%s)", (s,))}
        assert got == two["sent"][o]
def test_the_page_says_where_each_one_stands_and_never_how_they_did(a, two):
    t = text(two["a"].page("/office?all=1")); l = [r for r in raw("referrals") if r["patient_id"] in two["sent"][two["x"]]]; no = [r for r in l if r["decision"] == "Declined" and r["decided_at"] <= SUMMER.isoformat()]
    assert t.count("Not taken") == len(no) and all(r["decline_reason"] in t for r in no); assert not re.search(r"hospital stay|function|died|death|\d+%|paid|claim|\$", t, re.I)
    assert set(access.FAMILY["Office"]) == {"referral-line", "patients", "outside-request"}
def test_somebody_from_an_office_can_read_and_write_nothing_else(a, two):
    p = rows(a, "select person_id p from person where office = %s and active", two["x"])[0]["p"]
    with db.as_person(a, p) as c:
        tables = [r["t"] for r in c.execute("select c.relname t from pg_class c join pg_namespace n on n.oid = c.relnamespace where n.nspname = 'public' and c.relkind in ('r', 'v') and has_table_privilege(c.oid, 'select')")]
        seen = {t for t in tables if c.execute(f'select 1 from "{t}" limit 1').fetchone()} - {"access_rule", "write_rule", "family_rule", "agency_clock", "library", "worked_state"}; assert seen <= {"person", "family_session"}, seen
        assert not any(c.execute("select 1 from family(%s)", (s,)).fetchone() for s in access.KINDS)
    for sql in ("select invite_office('" + two["x"] + "', 'A friend')", "select end_office('" + p + "')", "update person set office = '" + two["y"] + "' where person_id = '" + p + "'", "insert into part(batch_id, source, record_key, known_at, body) values (1, 'referrals', 'X', (select now_at from agency_clock), '{}')"):
        try:
            with db.as_person(a, p) as c: n = c.execute(sql).rowcount
        except Exception: continue
        assert sql.startswith("update") and not n, sql
def test_HH_712_an_approved_change_reaches_the_office_that_sent_the_patient_and_no_other(a, two):
    """What a clinical lead approved shows on that office's page here, and on the page the office opens. What was dropped never shows, and neither names the patient."""
    who, boss = names(), as_(a, "Patient care manager", "North"); L = {r["k"]: r["b"] for r in rows(a, "select record_key k, body b from worked_out where source = 'loop-line' and branch = 'North'")}; of = lambda o: sorted((k for k in L if L[k]["office"] == o and L[k]["state"] == "waiting"), key=lambda k: L[k]["ended"], reverse=True)
    yes, no, theirs = (x := of(two["x"]))[0], x[1], of(two["y"])[0]; say = {yes: "Could the page with the oxygen order come first in the packet?", no: "Could the packet come before noon?", theirs: "Could the wound photo page come with its date showing?"}
    ours_taught = lambda: rows(a, "select body b from worked_out where source = 'partner' and record_key = %s", two["x"])[0]["b"]["taught"]; before = ours_taught()          # another file may have approved something for this office already
    for k, w in say.items(): assert ("Dropped" if k == no else "Approved") in told(boss, f"/quality/taught/{k}" + ("/drop" if k == no else ""), change=w, question=L[k]["question"])
    engine.ensure(a, whole=True); ours = {o: text(two["rep"].get(f"/partners/{o}").get_data(as_text=True)) for o in (two["x"], two["y"])}; out = {two["x"]: text(two["a"].page("/office")), two["y"]: text(two["b"].page("/office"))}
    for pages in (ours, out): assert say[yes] in pages[two["x"]] and say[theirs] in pages[two["y"]] and say[yes] not in pages[two["y"]] and say[theirs] not in pages[two["x"]] and say[no] not in pages[two["x"]] + pages[two["y"]]
    b = ours_taught(); assert [x["change"] for x in b if x not in before] == [say[yes]] and (len(before) > 2 or all(x in b for x in before)) and all(set(x) == {"change", "at"} for x in b) and not any(p in json.dumps(b) or n in json.dumps(b) for p, n in who.items())
def test_the_two_doors_are_strangers_to_each_other(a, app, two):
    x = two["a"].cookie(); s = Office(a, app); s.c.set_cookie("faith_session", x); s.c.set_cookie("faith_family", x, path="/family")
    assert "/sign-in" in s.get(f"/partners/{two['x']}").headers["Location"] and "/family/sign-in" in s.get("/family/visits").headers["Location"]
    assert s.get("/office").status_code == 302 and two["a"].get("/partners/days").status_code == 302 and two["a"].get(f"/office/{two['y']}").headers["Location"].endswith("/office")
    r = two["a"].get("/office"); assert "no-store" in r.headers["Cache-Control"]; two["a"].c.post("/office/sign-out", data=dict(csrf="wrong")); assert two["a"].get("/office").status_code == 200          # a page that isn't ours can't sign anyone out
def test_a_code_works_once_and_a_stranger_learns_nothing(a, app, two):
    s, t = Office(a, app), Office(a, app); r1 = s.post("/office/code", number="555-000-0000"); r2 = t.post("/office/code", number=ONE); assert r1.status_code == r2.status_code and r1.headers["Location"] == r2.headers["Location"] and s.page("/office/sign-in?code=1").count("The six numbers") == t.page("/office/sign-in?code=1").count("The six numbers") == 1
    s.post("/office/code/check", code=s.code()); assert not s.cookie(); good = t.code(); wrong = f"{(int(good) + 1) % 10**6:06d}"; t.post("/office/code/check", code=wrong); assert not t.cookie(); t.post("/office/code/check", code=good); assert t.cookie()
    u = Office(a, app); u.post("/office/code", number=ONE); [u.post("/office/code/check", code=wrong if wrong != u.code() else "000000") for _ in range(5)]; u.post("/office/code/check", code=u.code()); assert not u.cookie()
def test_only_the_offices_own_people_here_open_and_close_it(a, app, two):
    south = as_(a, "Business development", "South"); nurse = as_(a, "RN", "North"); before = rows(a, "select count(*) n from person where kind = 'office'")[0]["n"]
    for p in (south, nurse): r = p.post(f"/partners/{two['x']}/seats", name="A stranger", number="555-444-3333"); assert r.status_code in (403, 404)
    assert rows(a, "select count(*) n from person where kind = 'office'")[0]["n"] == before
    key = rows(a, "select person_id p from person where office = %s and active", two["y"])[0]["p"]; assert two["b"].get("/office").status_code == 200; assert "Closed" in told(two["rep"], f"/partners/{two['y']}/seats/{key}/close"); assert two["b"].get("/office").status_code == 302          # any page they had open closes too
    s = Office(a, app); s.post("/office/code", number=OTHER); s.post("/office/code/check", code=s.code()); assert not s.cookie()
    seen = text(two["rep"].get(f"/partners/{two['x']}").get_data(as_text=True)); assert "ending in 7734" in seen and ONE not in seen
