"""The patient's and the family's own pages, PF01 to PF08 (HH-543, 544, 549, 551, 578, 581, 614, 615). It's a second front door for people outside the
agency, so most of this is about walls. Each wall is tried through the pages and again straight at the database as that person, because a page
that forgets to ask still has to be refused. Odessa's daughter Mia is her helper. Gloria is somebody else's patient.
# last: it opens sign-ins, sends messages and opens jobs, and FAITH never takes a record back"""
import hashlib, html, json, os, re, secrets, socket, subprocess, sys, threading, time
from urllib.parse import unquote
import psycopg, pytest
sys.path.insert(0, os.path.dirname(__file__))
from conftest import Person
from test_every_button import Page
from faith import access, db, engine, line, passkeys, store, web

ME, OTHER, CLOCK = "MU-0783", "MU-0535", "2026-05-25T09:40"
MIA = "555-0199"; PATIENT, HELPER = f"FAM-{ME}", f"FAM-{ME}-H1"
MINE = ["/family/visits", "/family/messages", "/family/plan", "/family/requests", "/family/costs", "/family/account"]
OPEN_TO_ALL = {"access_rule", "write_rule", "family_rule", "agency_clock", "library", "worked_state"}          # rules, the clock and the published sources. Nothing about anybody

def own(a, sql, *v):
    with db.connect(a, "owner") as c: r = c.execute(sql, v); return r.fetchall() if r.description else None
def said(r): m = re.search(r"faith_said=([^;]*)", " ".join(r.headers.getlist("Set-Cookie"))); return unquote(m[1]) if m else ""
def plain(t): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<(script|style).*?</\1>|<[^>]+>", " ", t, flags=re.S)))
def written(a, source, pid=ME): return [r["b"] | {"key": r["k"]} for r in own(a, "select record_key k, merged(body order by known_at, part_id) b from part where source = %s and patient_id = %s group by 1 order by min(part_id)", source, pid)]
def jobs(a, kind): return [p for p in written(a, "promise") if (p.get("problem") or {}).get("kind") == kind]
def parts(a): return own(a, "select count(*) n from part")[0]["n"]
def staff(a, role, branch=None): x = own(a, "select login, name from person where role = %s and active and (%s::text is null or branch = %s) order by person_id limit 1", role, branch, branch)[0]; p = Person(a, x["login"], a["staff_password"]); p.name = x["name"]; return p
def both(*go):
    out = [None] * len(go); ts = [threading.Thread(target=lambda i=i, f=f: out.__setitem__(i, f())) for i, f in enumerate(go)]; [t.start() for t in ts]; [t.join() for t in ts]; return out

class Door:
    """One browser at the family's door."""
    def __init__(self, a, app): self.a, self.app, self.c, self.csrf = a, app, app.test_client(), ""
    def get(self, u): r = self.c.get(u); t = r.get_data(as_text=True); m = re.search(r'name="csrf" value="([^"]+)"', t); self.csrf = m[1] if m else self.csrf; return r
    def text(self, u): r = self.get(u); assert r.status_code == 200, (u, r.status_code, r.headers.get("Location")); return plain(r.get_data(as_text=True))
    def post(self, u, headers=None, **d): return self.c.post(u, data={"csrf": self.csrf, **d}, headers=headers or {})
    def tell(self, u, **d): r = self.post(u, **d); assert r.status_code == 302, (u, r.status_code, plain(r.get_data(as_text=True))[-300:]); self.at = r.headers["Location"]; return said(r)
    def cookie(self, n="faith_family"): x = self.c.get_cookie(n, path="/family"); return x and x.value
    def code(self): return f"{int(self.app.digest('code ' + self.cookie('faith_try')), 16) % 10**6:06d}"
    def ask(self, who, number, born): own(self.a, "delete from family_try where kind = 'code'"); self.get("/family/sign-in"); return self.post("/family/code", who=who, number=number, born=born)
    def come_in(self, who, number, born): self.ask(who, number, born); r = self.post("/family/code/check", code=self.code()); assert self.cookie(), said(r); self.get("/family/visits" if who == "Patient" else "/family/helping"); return self

@pytest.fixture(scope="module")
def home(a):
    """Odessa and Mia, invited by the scheduler on Odessa's own branch. Nothing here signs anybody in."""
    was = own(a, "select now_at from agency_clock")[0]["now_at"]; own(a, "update agency_clock set now_at = %s", CLOCK); engine.ensure(a)
    p = {r["k"]: r["b"] for r in own(a, "select record_key k, merged(body order by known_at, part_id) b from part where source = 'patients' and record_key in (%s, %s) group by 1", ME, OTHER)}
    x = type("Home", (), {})(); x.app = web.make(a["slug"]); x.p, x.other = p[ME], p[OTHER]; x.desk = staff(a, "Scheduler", x.p["branch"]); x.desk2 = staff(a, "Scheduler", x.other["branch"])
    x.first = said(x.desk.post(f"/patients/{ME}/invite", who="Patient")); assert "went out by text" in x.first, x.first
    assert "Set up" in said(x.desk.post(f"/patients/{ME}/invite", who="Helper", name="Mia Brooks", tie="Daughter", number=MIA, asked="yes"))
    assert said(x.desk2.post(f"/patients/{OTHER}/invite", who="Patient"))
    with line.as_line(a) as c:
        x.visits = {r["key"]: r["body"] for r in store.find(c, "visits", ME) if r["body"]["status"] == "scheduled" and CLOCK[:10] < r["body"]["date"] <= "2026-06-01"}; x.ids = sorted(x.visits)
        x.theirs = next(r["key"] for r in store.find(c, "visits", OTHER) if r["body"]["status"] == "scheduled" and r["body"]["date"] > CLOCK[:10])
        for i, v in enumerate(x.ids): line.set_window(c, v, f"{x.visits[v]['date']}T{9 + i:02d}:00", f"{x.visits[v]['date']}T{10 + i:02d}:00")
        line.set_window(c, x.theirs, store.get(c, "visits", x.theirs)["date"] + "T09:00", store.get(c, "visits", x.theirs)["date"] + "T10:00")
    engine.ensure(a); x.odessa = lambda: Door(a, x.app).come_in("Patient", x.p["phone"], x.p["birth_date"]); x.mia = lambda: Door(a, x.app).come_in("Helper", MIA, x.p["birth_date"])
    yield x
    own(a, "delete from family_session"); own(a, "delete from family_try"); own(a, "delete from passkey"); own(a, "delete from care_team where staff_id like 'FAM-%%'"); own(a, "update person set active = false where kind = 'family'"); own(a, "update agency_clock set now_at = %s", was)
@pytest.fixture(scope="module")
def odessa(home): return home.odessa()
@pytest.fixture(scope="module")
def mia(home): return home.mia()

# ---- The walls, straight at the database

def relations(a): return [r["n"] for r in own(a, "select c.relname n from pg_class c join pg_namespace s on s.oid = c.relnamespace where s.nspname = 'public' and c.relkind in ('r', 'v', 'm')")]
def counts(a, who):
    out = {}
    for t in relations(a):
        with db.as_person(a, who) as c: out[t] = c.execute(f"select count(*) n from {t}").fetchone()["n"]
    return {t for t, n in out.items() if n} - OPEN_TO_ALL, out

@pytest.mark.parametrize("who", [PATIENT, HELPER])
def test_no_table_holds_anything_for_them_but_their_own_line(a, home, odessa, mia, who):
    seen, out = counts(a, who); assert seen <= {"person", "care_team", "family_session", "passkey"} and out["person"] == out["care_team"] == 1 and out["part"] == out["record"] == out["worked_out"] == out["session"] == out["log"] == 0
    with db.as_person(a, who) as c: assert {r["person_id"] for t in ("person", "family_session", "passkey") for r in c.execute(f"select person_id from {t}")} == {who} and c.execute("select patient_id p from care_team").fetchone()["p"] == ME
def test_somebody_whose_access_ended_and_somebody_unknown_read_no_record(a, home):
    own(a, "insert into person(person_id, name, role, kind, active) values ('FAM-X', 'Gone', 'Helper', 'family', false) on conflict do nothing")
    for who in ("FAM-X", "NOBODY"): _, out = counts(a, who); assert not {t for t in ("part", "record", "worked_out") if out[t]} and not any(n for t, n in out.items() if t.startswith("rec_")), who
    assert counts(a, "FAM-X")[0] == set()

def test_a_patient_gets_the_listed_fields_of_their_own_record_and_no_others(a, home):
    def inside(b, want, at=""):          # every field that came back has to be on the list, or on the way to one that is
        for k, v in b.items() if isinstance(b, dict) else [y for x in b for y in x.items()] if isinstance(b, list) else []:
            here = at + k
            if here not in want: assert any(w.startswith(here + ".") for w in want), here; inside(v, want, here + ".")
    keys = {s: {r["record_key"] for r in own(a, "select record_key from part where source = %s and patient_id = %s union select record_key from worked_out where source = %s and patient_id = %s", s, ME, s, ME)} for s in access.FAMILY["Patient"]}
    for who, role in ((PATIENT, "Patient"), (HELPER, "Helper")):
        with db.as_person(a, who) as c:
            for s in set(access.FAMILY["Patient"]) | {"claims", "assessments", "visit-entry", "note-version", "message", "incidents", "clock"}:
                l = c.execute("select * from family(%s)", (s,)).fetchall(); want = access.FAMILY[role].get(s)
                if want is None: assert not l, (role, s); continue
                assert {r["key"] for r in l} <= keys[s]; [inside(r["body"], set(want)) for r in l]
            assert len(c.execute("select * from family('visit-yes')").fetchall()) >= 5
    with db.as_person(a, PATIENT) as c: assert not any("planned_start" in r["body"] or "staff_id" in r["body"] for r in c.execute("select * from family('visits')"))

def test_a_helper_gets_scheduling_and_nothing_else(a, home):
    with db.as_person(a, HELPER) as c:
        got = {s: [r["body"] for r in c.execute("select * from family(%s)", (s,))] for s in access.KINDS}; assert {s for s, l in got.items() if l} == {"patients", "contact", "visit-yes", "visits"} and got["patients"] == [{"first": "Odessa"}]
        assert not c.execute("select * from family('orders', 'Patient')").fetchall() and not c.execute("select * from family('visits', 'Patient')").fetchall()          # asking as the patient gets nothing
        assert not any((v.get("patient_yes") or {}).get("words") for v in got["visit-yes"]) and set().union(*(v for v in got["visits"])) <= {"arrived", "left"}
    with db.as_person(a, PATIENT) as c: assert c.execute("select count(*) n from family('visit-yes', 'Helper')").fetchone()["n"] and not c.execute("select * from family('visits', 'Founder')").fetchall()

@pytest.mark.parametrize("who", [PATIENT, HELPER])
def test_the_database_refuses_everything_they_might_try_to_write_or_run(a, home, who):
    before = parts(a); body = '{"patient_id": "MU-0783", "date": "2026-05-26"}'
    tries = ["insert into part(batch_id, source, record_key, patient_id, known_at, body) values (1, %s, 'X-1', 'MU-0783', (select now_at from agency_clock), '" + body + "')", "select invite_family('MU-0535', 'Patient', 'X')", "select invite_family('MU-0783', 'Helper', 'X')", "select end_family('FAM-MU-0535')", "select outside_once('phone company A', 'k', '{}')", "select ai_spend('x', 'y', 1, 'z')", "select set_clock('2030-01-01')", "select stop_chart(true)",
        "select set_practice('{}')", "select add_rule('a', 'b', '2026-01-01', 'c', '{}', 'd', 'e', 'f', 'g')", "insert into session(token_hash, person_id, csrf) values ('x', 'cody', 'y')", "insert into care_team select 'FAM-MU-0783', 'MU-0535', now_at from agency_clock", "insert into family_session(token_hash, person_id, csrf, how, ends) values ('x', 'FAM-MU-0535', 'y', 'z', now() + interval '1 hour')", "insert into passkey(credential_id, person_id, x, y, uses) values ('x', 'FAM-MU-0535', '1', '1', 0)"]
    for q in tries:
        for s in ("contact", "visits", "confirmation", "conversation", "balance-work") if "%s" in q else (None,):
            with pytest.raises(psycopg.Error, match=r"row-level|Only|yours|founder|spends|permission|null value|FAITH|violates"):
                with db.as_person(a, who) as c: c.execute(q, (s,) if s else ())
    for q in ("update person set role = 'Founder' where person_id = '" + who + "'", "update family_session set person_id = 'FAM-MU-0535'", "update family_try set used = false", "update passkey set person_id = 'FAM-MU-0535'", "delete from family_session where person_id <> '" + who + "'", "update agency_clock set now_at = '2030-01-01'", "delete from part"):
        try:
            with db.as_person(a, who) as c: assert c.execute(q).rowcount == 0, q
        except psycopg.Error: pass
    with db.as_person(a, who) as c: assert not c.execute("select next_patient() n").fetchone()["n"] and not c.execute("select order_number('MU-0535', 'a', 'b') n").fetchone()["n"] and not c.execute("select * from my_notes()").fetchall() and not c.execute("select writes_for('contact', 'MU-0783') y").fetchone()["y"]
    if who == HELPER:
        with db.as_person(a, who) as c: assert c.execute("select end_helpers() n").fetchone()["n"] == 0
    assert parts(a) == before and own(a, "select count(*) n from person where kind = 'family' and active")[0]["n"] == 3

# ---- The walls, through the pages

def test_the_two_doors_dont_open_each_other(a, home, odessa):
    s = home.app.test_client(); s.set_cookie("faith_session", odessa.cookie())          # their cookie at the staff's door
    for u in ("/", "/patients", f"/patients/{ME}", "/more"): r = s.get(u); assert r.status_code == 302 and "/sign-in" in r.headers["Location"], u
    f = Door(a, home.app); f.c.set_cookie("faith_family", home.desk.c.get_cookie("faith_session").value, path="/family"); f.c.set_cookie("faith_session", home.desk.c.get_cookie("faith_session").value)          # the staff's cookie at theirs
    for u in MINE + ["/family/helping"]: assert "/family/sign-in" in f.c.get(u).headers["Location"], u
    r = odessa.c.get(f"/patients/{ME}"); assert r.status_code == 302 and r.headers["Location"].endswith("/sign-in") and "/family" not in r.headers["Location"]          # signed in at theirs, a stranger at the staff's
    for x in odessa.c.get("/family/visits"), odessa.post("/family/code"), odessa.post("/family/passkey/new/ask"): assert "no-store" in x.headers.get("Cache-Control", "") and x.headers["X-Frame-Options"] == "DENY"
def test_their_cookie_cant_be_read_by_a_script_or_sent_from_another_site(a, home, monkeypatch):
    monkeypatch.setenv("FAITH_HTTP", "0"); app = web.make(a["slug"]); d = Door(a, app); r = d.c.get("/family/sign-in"); c = " ".join(r.headers.getlist("Set-Cookie")); assert "faith_door=" in c and "HttpOnly" in c and "SameSite=Strict" in c and "Secure" in c and "Path=/family" in c

def test_a_helper_is_turned_away_from_every_other_page_and_button(a, home, mia):
    before = parts(a)
    for u in MINE: r = mia.get(u); assert r.status_code == 404 and home.p["last"] not in r.get_data(as_text=True), u
    for u, d in ((f"/family/visits/{home.ids[0]}/yes", dict(version="1")), ("/family/messages/send", dict(words="hi")), ("/family/plan/goal", dict(words="x")), ("/family/requests/supplies", dict(words="gauze")), ("/family/requests/refill", dict(medicine="acetaminophen 650 mg as needed")), ("/family/costs/question", dict(amount="20", words="x", statement_day="2026-05-01")), ("/family/account/texts", dict(want="stop")), ("/family/account/remove", {}), ("/family/account/share", dict(name="A", number="555-0000000")), ("/family/account/correction", dict(words="x"))): assert mia.post(u, **d).status_code == 404, u
    assert parts(a) == before; r = mia.get("/family/helping"); t = r.get_data(as_text=True)
    with line.as_line(a) as c: meds = [r["body"]["medicine"] for r in store.find(c, "medicines", ME)]; goals = [w for r in own(a, "select body b from worked_out where source = 'episode-goal' and patient_id = %s", ME) for w in r["b"].get("words") or []]
    assert meds and goals and not [x for x in [home.p["last"], home.p["phone"], home.p["phone"][-4:], home.p["birth_date"], ME + '"', *meds, *goals] if x in t]
    assert "Odessa" in t and "Does this time work for Odessa?" in plain(t)

def test_a_swapped_number_never_opens_somebody_elses_visit(a, home, odessa, mia):
    before = parts(a)
    for d, base in ((odessa, "/family/visits"), (mia, "/family/helping")):
        for act in ("yes", "change"): assert d.post(f"{base}/{home.theirs}/{act}", version="2", choice="later").status_code == 404
        page = d.get(f"{base}?visit={home.theirs}"); t = page.get_data(as_text=True)
        assert page.status_code == 200 and home.other["first"] not in plain(t) and home.other["last"] not in plain(t)
        assert "This visit is unavailable" in t and not any(f["action"].startswith(base + "/") for f in Page(t).forms)
    assert odessa.get(f"/family/visits/{home.theirs}").status_code == 404 and odessa.get(f"/family/{OTHER}").status_code == 404 and parts(a) == before and own(a, "select count(*) n from log where person_id = %s and did = 'refused'", PATIENT)[0]["n"] >= 2

def test_a_post_from_another_site_or_without_the_token_does_nothing(a, home, odessa):
    before = parts(a); u, d = "/family/messages/send", dict(words="Please call me")
    for h in ({"Origin": "https://evil.example"}, {"Origin": "null"}, {"Sec-Fetch-Site": "cross-site"}, {"Sec-Fetch-Site": "same-site"}, {"Origin": "http://localhost.evil.example"}): r = odessa.post(u, headers=h, **d); assert r.status_code == 403 and "nothing was changed" in r.get_data(as_text=True).lower(), h
    for t in ("", "x", home.desk.csrf): assert odessa.c.post(u, data=dict(d, csrf=t)).status_code == 403
    for p in ("/family/code", "/family/wrong-number", "/family/code/check", "/family/passkey/sign-in"): assert Door(a, home.app).c.post(p, data=dict(number=home.p["phone"])).status_code == 403          # before signing in, too
    assert parts(a) == before and odessa.c.get(u).status_code == 404

def test_every_page_they_open_is_written_down(a, home, odessa):
    odessa.text("/family/plan"); r = own(a, "select what, patient_id p from log where person_id = %s and did = 'read' order by log_id desc limit 1", PATIENT)[0]; assert "PF04" in r["what"] and r["p"] == ME

# ---- Signing in

def test_a_code_works_once_for_ten_minutes_in_the_browser_that_asked(a, home):
    d = Door(a, home.app); d.ask("Patient", home.p["phone"], home.p["birth_date"]); code, try_ = d.code(), d.cookie("faith_try")
    t = own(a, "select extract(epoch from ends - made) s, person_id, row_to_json(family_try)::text j from family_try where id = %s", try_)[0]; assert 590 < t["s"] <= 601 and t["person_id"] == PATIENT and code not in t["j"]
    assert not own(a, "select 1 from outside where body::text like %s", f"%{code}%") and not own(a, "select 1 from log where what like %s", f"%{code}%")          # it's worked out when it's needed, and never written down
    e = Door(a, home.app); e.get("/family/sign-in"); assert not e.tell("/family/code/check", code=code).startswith("0") and not e.cookie()          # somebody else's browser, with the right numbers
    d.get("/family/sign-in?code=1"); d.tell("/family/code/check", code=code); assert d.cookie() and d.text("/family/visits")
    d.c.delete_cookie("faith_family", path="/family"); d.c.set_cookie("faith_try", try_, path="/family"); d.get("/family/sign-in"); assert "can't be used" in d.tell("/family/code/check", code=code) and not d.cookie()
    d.ask("Patient", home.p["phone"], home.p["birth_date"]); own(a, "update family_try set ends = now() - interval '1 second' where id = %s", d.cookie("faith_try")); assert "can't be used" in d.tell("/family/code/check", code=d.code()) and not d.cookie()

def test_five_wrong_tries_end_a_code_even_if_the_sixth_is_right(a, home):
    d = Door(a, home.app); d.ask("Patient", home.p["phone"], home.p["birth_date"]); good = d.code(); bad = f"{(int(good) + 1) % 10**6:06d}"; left = [d.tell("/family/code/check", code=bad) for _ in range(5)]
    assert [re.search(r"(\d) (?:try|tries) left", x)[1] for x in left[:4]] == list("4321") and "can't be used" in left[4] and "can't be used" in d.tell("/family/code/check", code=good) and not d.cookie()

def test_nobody_learns_whether_a_name_or_number_is_on_file(a, home):
    def go(*v): d = Door(a, home.app); r = d.ask(*v); t = d.text("/family/sign-in?code=1"); w = d.tell("/family/code/check", code="000000" if d.code() != "000000" else "000001"); return r.status_code, r.headers["Location"], t, w, bool(d.cookie())
    real = go("Patient", home.p["phone"], home.p["birth_date"]); fakes = [go("Patient", "555-0000000", "1940-01-01"), go("Patient", home.p["phone"], "1941-01-01"), go("Helper", home.p["phone"], home.p["birth_date"]), go("Patient", MIA, home.p["birth_date"]), go("Patient", "", "")]; assert all(f == real for f in fakes) and "If that number and birth date are on file" in real[2]
    d = Door(a, home.app); d.ask("Patient", home.p["phone"], "1941-01-01"); assert own(a, "select person_id from family_try where id = %s", d.cookie("faith_try"))[0]["person_id"] is None and "didn't work" in d.tell("/family/code/check", code=d.code()) and not d.cookie()          # even the very numbers it would have been

def test_only_three_codes_go_out_in_an_hour(a, home):
    d = Door(a, home.app); d.ask("Patient", home.p["phone"], home.p["birth_date"]); went = lambda: own(a, "select count(*) n from family_try where kind = 'code' and person_id = %s", PATIENT)[0]["n"]
    for _ in range(4): d.post("/family/code", who="Patient", number=home.p["phone"], born=home.p["birth_date"])
    assert went() == 3; d.tell("/family/code/check", code=d.code()); assert not d.cookie(); own(a, "delete from family_try where kind = 'code'")

def test_a_sign_in_ends_after_sitting_and_after_signing_out(a, home):
    d = home.odessa(); h = home.app.digest("family " + d.cookie()); own(a, "update family_session set last_used = now() - interval '31 minutes' where token_hash = %s", h); assert "sign-in" in d.c.get("/family/visits").headers["Location"]
    d = home.odessa(); t = d.cookie(); own(a, "update family_session set ends = now() - interval '1 second' where token_hash = %s", home.app.digest("family " + t)); assert "sign-in" in d.c.get("/family/visits").headers["Location"]
    d = home.odessa(); t = d.cookie(); d.post("/family/sign-out"); d.c.set_cookie("faith_family", t, path="/family"); assert "sign-in" in d.c.get("/family/visits").headers["Location"] and not own(a, "select 1 from family_session where token_hash = %s", home.app.digest("family " + t))

class Phone:
    """A phone with one passkey in it. It signs the way a real one does, from the same published steps."""
    def __init__(self, rp="localhost", origin="http://localhost"): self.rp, self.origin, self.d, self.uses, self.id = rp, origin, secrets.randbelow(passkeys.N - 1) + 1, 0, secrets.token_bytes(32); self.x, self.y = passkeys.times(self.d, passkeys.G)
    def client(self, kind, challenge, **over): return json.dumps({"type": kind, "challenge": challenge, "origin": self.origin, "crossOrigin": False} | over).encode()
    def data(self, flags=5): self.uses += 1; return hashlib.sha256(self.rp.encode()).digest() + bytes([flags]) + self.uses.to_bytes(4)
    def make(self, challenge, **over):
        key = b"\xa5\x01\x02\x03\x26\x20\x01\x21\x58\x20" + self.x.to_bytes(32) + b"\x22\x58\x20" + self.y.to_bytes(32); d = self.data(0x45) + bytes(16) + len(self.id).to_bytes(2) + self.id + key
        return dict(client=passkeys.b64(self.client("webauthn.create", challenge, **over)), attestation=passkeys.b64(b"\xa3\x63fmt\x64none\x67attStmt\xa0\x68authData\x59" + len(d).to_bytes(2) + d))
    def sign(self, challenge, data=None, **over):
        c, d = self.client("webauthn.get", challenge, **over), data or self.data(); e = int.from_bytes(hashlib.sha256(d + hashlib.sha256(c).digest()).digest()); k = secrets.randbelow(passkeys.N - 1) + 1; r = passkeys.times(k, passkeys.G)[0] % passkeys.N; s = pow(k, -1, passkeys.N) * (e + r * self.d) % passkeys.N
        n = lambda v: (lambda b: b"\x02" + bytes([len(b)]) + b)(v.to_bytes((v.bit_length() + 8) // 8)); q = n(r) + n(s); return dict(id=passkeys.b64(self.id), client=passkeys.b64(c), data=passkeys.b64(d), signature=passkeys.b64(b"\x30" + bytes([len(q)]) + q))
def add_key(d, phone, **over): j = d.c.post("/family/passkey/new/ask", headers={"X-Csrf": d.csrf}).get_json(); return j, d.tell("/family/passkey/new", name="My phone", **phone.make(j["challenge"], **over))
def door(a, home): d = Door(a, home.app); d.get("/family/sign-in"); d.ch = lambda: d.c.post("/family/passkey/ask", headers={"X-Csrf": d.csrf}).get_json()["challenge"]; return d

def test_a_passkey_opens_only_its_own_persons_pages(a, home, odessa):
    ph = Phone(); j, w = add_key(odessa, ph); assert "Saved" in w and j["authenticatorSelection"]["userVerification"] == "required" and j["rp"]["id"] == "localhost"
    d = door(a, home); d.tell("/family/passkey/sign-in", **ph.sign(d.ch())); assert d.cookie() and "Odessa" in d.text("/family/visits") and own(a, "select uses from passkey where credential_id = %s", passkeys.b64(ph.id))[0]["uses"] == ph.uses
    ask = lambda: (lambda x: (x, x.ch()))(door(a, home)); no = lambda x, f: (x.tell("/family/passkey/sign-in", **f), x.cookie())
    x, c = ask(); t = x.c.get_cookie("faith_door", path="/family").value; good = ph.sign(c); x.tell("/family/passkey/sign-in", **good); assert x.cookie(); y = door(a, home); y.c.set_cookie("faith_door", t, path="/family"); y.csrf = home.app.digest("door " + t); good["data"], good["signature"] = (z := ph.sign(c))["data"], z["signature"]; assert no(y, good)[1] is None          # the same browser, a new signature, and a challenge that's been used
    tries = {}
    x, c = ask(); tries["signed on another site"] = no(x, ph.sign(c, origin="https://evil.example"))
    x, c = ask(); tries["inside another site"] = no(x, ph.sign(c, crossOrigin=True))
    x, c = ask(); far = Phone(rp="evil.example"); far.id, far.d, far.uses = ph.id, ph.d, 900; tries["another site's key"] = no(x, far.sign(c))
    x, c = ask(); tries["nobody was checked"] = no(x, ph.sign(c, data=ph.data(1)))
    x, c = ask(); f = ph.sign(c); f["signature"] = Phone().sign(c, data=passkeys.raw(f["data"]))["signature"]; tries["another key's signature"] = no(x, f)
    x, c = ask(); z, _ = ask(); tries["another browser's challenge"] = no(z, ph.sign(c))
    x, c = ask(); own(a, "update family_try set ends = now() - interval '1 second' where kind = 'passkey'"); tries["an old challenge"] = no(x, ph.sign(c))
    x, c = ask(); tries["a made-up challenge"] = no(x, ph.sign("AAAA")); x, c = ask(); f = ph.sign(c); f["client"] = "%%%"; tries["not a passkey"] = no(x, f)
    x, c = ask(); tries["somebody else's key"] = no(x, Phone().sign(c))
    keep, ph.uses = ph.uses, 0; x, c = ask(); tries["a copied key"] = no(x, ph.sign(c)); ph.uses = keep
    assert not {k: v for k, v in tries.items() if v[1]} and {v[0] for v in tries.values()} == {"That passkey didn't open anything. Try again, or use a code."}          # and the words never say which part was wrong
    own(a, "update passkey set ended = now() where credential_id = %s", passkeys.b64(ph.id)); x, c = ask(); assert no(x, ph.sign(c))[1] is None
def test_a_new_passkey_needs_this_sign_in_and_this_page(a, home):
    d, e = home.odessa(), home.mia(); n = lambda: own(a, "select count(*) n from passkey")[0]["n"]; was = n(); assert "didn't save" in add_key(d, Phone(), origin="https://evil.example")[1]
    j = e.c.post("/family/passkey/new/ask", headers={"X-Csrf": e.csrf}).get_json(); assert "didn't save" in d.tell("/family/passkey/new", **Phone().make(j["challenge"]))          # Mia's challenge on Odessa's page
    j, w = add_key(d, ph := Phone()); assert "Saved" in w and "didn't save" in d.tell("/family/passkey/new", **ph.make(j["challenge"])) and n() == was + 1 and e.post("/family/passkey/remove", id=passkeys.b64(ph.id)) and own(a, "select ended from passkey where credential_id = %s", passkeys.b64(ph.id))[0]["ended"] is None          # and Mia can't take Odessa's away
    assert "Removed" in d.tell("/family/passkey/remove", id=passkeys.b64(ph.id)) and own(a, "select ended from passkey where credential_id = %s", passkeys.b64(ph.id))[0]["ended"]

def test_a_real_browser_makes_a_passkey_and_every_page_holds_at_twice_the_size(a, home):
    with socket.socket() as s: s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
    here = os.path.dirname(os.path.abspath(__file__)); srv = subprocess.Popen([sys.executable, "-m", "faith.serve"], cwd=os.path.join(here, ".."), env=dict(os.environ, FAITH_AGENCY=a["slug"], PORT=str(port), FAITH_HTTP="1"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try: socket.create_connection(("127.0.0.1", port), 1).close(); break
            except OSError: time.sleep(.2)
        root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip(); r = subprocess.run(["node", os.path.join(here, "family", "door.cjs"), str(port), home.odessa().cookie()], capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=os.environ.get("NODE_PATH") or root)); x = json.loads(r.stdout.strip().splitlines()[-1])
    finally: srv.terminate(); srv.wait(10)
    assert "stopped" not in x, x; assert "Saved" in x["saved"] and x["left"] == 0 and x["outside"] == "/family/sign-in" and "Odessa" in x["back"]; assert not (x["errors"] or x["wide"] or x["small"] or x["unnamed"]), x
    assert "didn't open anything" in x["unchecked"][0] and x["unchecked"][1] == "/family/sign-in", x

# ---- What the pages do

def test_no_app_no_password_and_one_number(a, home, odessa, mia):
    """HH-543 and 544. Nobody's asked to download, register or make a password, and the only number on any page is the one they know."""
    d = Door(a, home.app)
    for x, u in [(d, "/family/sign-in"), (d, "/family/sign-in?code=1"), (mia, "/family/helping")] + [(odessa, u) for u in MINE]:
        r = x.get(u); t = r.get_data(as_text=True); assert 'type="password"' not in t and not re.search(r"download|register|create (an )?account|app store", plain(t), re.I), u
        assert set(re.findall(r"\b\d{3}[-\u2010\u2011]\d{4}\b", plain(re.sub(r"<div class=\"pf-bubble.*?</div>", "", t)))) <= {line.PHONE, line.PHONE.replace("-", "\u2011")}, u
    assert "There's no password" in d.text("/family/sign-in") and "ending in " + home.p["phone"][-4:] in odessa.text("/family/account").replace("\u2011", "-")
def test_every_button_does_something(a, home, odessa, mia):
    urls = home.app.url_map.bind("localhost"); wrong = []; d = Door(a, home.app)
    for x, us in ((odessa, MINE + ["/family/helping"]), (mia, ["/family/helping"]), (d, ["/family/sign-in", "/family/sign-in?code=1"])):
        for u in us:
            p = Page(x.get(u).get_data(as_text=True)); wrong += [(u, t) for t in p.dead] + [(u, "no sheet", o) for o in p.opens - p.ids] + [(u, "no token", f["action"]) for f in p.forms if "csrf" not in f["names"]]
            for f in p.forms: urls.match(f["action"], method=f["method"].upper())
            wrong += [(u, l) for l in p.links if not l.startswith(("#", "tel:")) and x.get(l).status_code not in (200, 302)] + [(u, l, "leads to the staff's door") for l in p.links if l.startswith("/") and not l.startswith("/family")]
    assert not wrong, wrong

def yes_(a, vid): engine.ensure(a); return own(a, "select body b from worked_out where source = 'visit-yes' and record_key = %s", vid)[0]["b"]
def ver(a, vid): return str(yes_(a, vid)["version"]["n"] if isinstance(yes_(a, vid)["version"], dict) else yes_(a, vid)["version"])
def test_confirmed_takes_all_three(a, home, odessa):
    """HH-551. Odessa's yes by itself is only a reply. It says Confirmed when the clinician and the schedule agree, and stops when the time moves."""
    v = home.ids[0]; at = f"/family/visits?visit={v}"
    def card():
        # The selected visit can be later than the next visit. Check that exact visit's status and reply destination.
        page = odessa.get(at); t = page.get_data(as_text=True)
        assert page.status_code == 200 and f'action="/family/visits/{v}/change"' in t
        selected, = re.findall(r'<div class="pf-appointment">(.*?)</section>', t, re.S)
        return plain(selected)
    assert "Please reply" in card() and "Your yes is saved" in odessa.tell(f"/family/visits/{v}/yes", version=ver(a, v)); t = card(); assert "Reply received" in t and "Confirmed" not in t and "still has to check with" in t
    n = len(written(a, "confirmation")); assert "already" in odessa.tell(f"/family/visits/{v}/yes", version=ver(a, v)).lower() and len(written(a, "confirmation")) == n
    with line.as_line(a) as c: line.say_yes(c, ME, v, None, "clinician", "The clinician", "OK", "In FAITH")
    t = card(); assert "Confirmed" in t and "and the schedule agree" in t
    with line.as_line(a) as c: d = home.visits[v]["date"]; line.set_window(c, v, d + "T15:00", d + "T16:00")
    t = card(); assert "Confirmed" not in t and "This visit changed after you answered" in t and "3:00" in t

def test_five_answers_go_five_places_and_none_is_lost(a, home, odessa):
    """HH-549, on one visit question: yes, a change, what doesn't work, a call, and something nobody asked about."""
    v = home.ids[1]; got = {}; post = lambda act, **d: odessa.tell(f"/family/visits/{v}/{act}", version=ver(a, v), **d)
    assert "Your yes is saved" in post("yes") and yes_(a, v)["patient_yes"]["good"] == "yes"
    for name, d in dict(change=dict(choice="later", words="After lunch"), cancel=dict(choice="cancel", words="Seeing my sister"), no=dict(choice="no"), call=dict(choice="call"), extra=dict(choice="day", words="Also I got a bill I don't understand")).items():
        before = {p["key"] for p in written(a, "promise")}; w = post("change", **d); assert "until they answer" in w, w
        m = [x for x in written(a, "conversation") if x["about"]["direction"] == "In"][-1]; new = [p for p in written(a, "promise") if p["key"] not in before]; assert m["from_whom"]["name"] == "Odessa Hathermoor" and d.get("words", "") in m["words"] and new and all(p["came_from"]["entry"] == m["key"] and p["has_it"]["seat"] for p in new), name; got[name] = {p["problem"]["kind"] for p in new}
    assert [len(got[n]) for n in ("change", "cancel", "no", "call")] == [1] * 4 and len(set().union(*(got[n] for n in ("change", "no", "call")), got["extra"])) >= 4 and got["extra"] > got["change"], got          # with the yes, five places
    assert "bill" in got["extra"] and yes_(a, v)["patient_yes"]["said"] != "yes" and "Change requested" in odessa.text(f"/family/visits?visit={v}")
    assert home.visits[v]["date"] == yes_(a, v)["date"]          # asking moves nothing
    n = len(written(a, "promise")); assert "nurse is asked to call within the hour" in post("change", choice="earlier", words="my leg looks funny"); assert {p["has_it"]["seat"] for p in written(a, "promise")[n:]} == {"Scheduler", "Nurse"}          # words about the body go to a nurse, wherever they're written (HH-581)

def test_a_visit_that_moved_while_they_looked_isnt_answered(a, home, odessa, mia):
    v = home.ids[2]; old = ver(a, v); d = home.visits[v]["date"]
    with line.as_line(a) as c: line.set_window(c, v, d + "T16:00", d + "T17:00")
    n = len(written(a, "confirmation"))
    for x, base in ((odessa, "/family/visits"), (mia, "/family/helping")):
        for act in ("yes", "change"): assert "changed while you were looking" in x.tell(f"{base}/{v}/{act}", version=old, choice="later")
    assert len(written(a, "confirmation")) == n

def test_two_presses_at_once_count_once(a, home, odessa, mia):
    v = home.ids[3]; n = ver(a, v); was = len(written(a, "confirmation")); r = both(lambda: said(odessa.c.post(f"/family/visits/{v}/yes", data=dict(csrf=odessa.csrf, version=n))), lambda: said(mia.c.post(f"/family/helping/{v}/yes", data=dict(csrf=mia.csrf, version=n))))
    assert len(written(a, "confirmation")) == was + 1 and sorted("already" in x.lower() for x in r) == [False, True], r
    y = yes_(a, v)["patient_yes"]; assert y["who"] in ("Odessa Hathermoor", "Mia Brooks") and y["good"] == "yes" and ("said this time works" in odessa.text(f"/family/visits?visit={v}"))
    e = home.odessa(); r = both(*[lambda x=x: said(x.c.post("/family/requests/supplies", data=dict(csrf=x.csrf, words="Gauze pads", left="Out"))) for x in (odessa, e)]); assert len(jobs(a, "supplies")) == 1 and sorted("already has" in x for x in r) == [False, True]
    n = len(written(a, "conversation")); r = both(*[lambda x=x: said(x.c.post("/family/messages/send", data=dict(csrf=x.csrf, words="When is my next bath?"))) for x in (odessa, e)]); assert len([x for x in written(a, "conversation")[n:] if x["about"]["direction"] == "In"]) == 1 and sorted("already sent" in x for x in r) == [False, True]

def test_one_message_splits_into_its_own_jobs(a, home, odessa):
    """HH-578, in the requirement's own words. The dizziness goes first, each piece gets its own person, and the page shows who has which."""
    w = odessa.tell("/family/messages/send", words="The nurse can come, therapy needs Friday, wound supplies are low and the new medicine makes me dizzy", reply_by="A message"); assert "nurse is asked to call within the hour" in w and "911" in w
    m = [x for x in written(a, "conversation") if x["about"]["direction"] == "In"][-1]; mine = [p for p in written(a, "promise") if p["came_from"].get("entry") == m["key"]]; assert m["about"]["reply_by"] == "A message" and {p["problem"]["kind"]: p["has_it"]["seat"] for p in mine} == {"worry": "Nurse", "another time": "Scheduler", "supplies": "Supply clerk"} and len({p["due"]["by"] for p in mine}) >= 2
    t = odessa.text("/family/messages"); assert all(p["came_from"]["words"] in t for p in mine) and "Nobody there has taken it yet" in t and "hasn't said they have it yet" in t

def test_delivered_read_and_answered_are_three_facts(a, home, odessa):
    """Each step waits for its own proof. A text that goes out by itself answers nothing."""
    odessa.tell("/family/messages/send", words="Could somebody explain my walking exercises?"); m = [x for x in written(a, "conversation") if x["about"]["direction"] == "In"][-1]; dana = staff(a, "RN", home.p["branch"])
    def lit(): t = odessa.text("/family/messages").split("Message status")[1].split("When to expect")[0]; return [bool(re.search(f"Done: {s}", t)) for s in ("Delivered", "Read", "Answered")]
    assert lit() == [True, False, False]
    out = lambda k, **ab: store.put(c, "conversation", k, dict(entry_id=k, patient=ME, from_whom=dict(who="clinician", name="Dana Greyling"), words="Yes. We'll go over them Tuesday.", about=dict(direction="Out", way="text", **ab), sent_at=CLOCK + ":30"), ME)
    with line.as_line(a) as c: out("OUT-T1", group="Emergency", answers=m["key"]); out("OUT-T2", group="Routine")
    assert lit() == [True, False, False]
    with line.as_line(a) as c: line.event(c, m["key"], "acknowledged", dict(says="Opened it"), ME, who="Dana Greyling", at=line.now_of(c))
    assert lit() == [True, True, False]
    with line.as_line(a) as c: out("OUT-T3", group="Answer", kind="own words", answers=m["key"])
    assert lit() == [True, True, True] and "Dana Greyling wrote back" in odessa.text("/family/messages")
    with line.as_line(a) as c: store.put(c, "conversation", "OUT-T4", dict(entry_id="OUT-T4", patient=ME, from_whom=dict(who="clinician", name="Dana Greyling"), words="A note nobody has sent", about=dict(direction="Out", way="text"), sent_at=None), ME)
    assert "A note nobody has sent" not in odessa.text("/family/messages?all=1")

def test_a_step_on_supplies_is_marked_only_when_the_record_shows_it(a, home, odessa):
    assert "already has a request" in odessa.tell("/family/requests/supplies", words="Tape") and len(jobs(a, "supplies")) == 2; p = next(p for p in jobs(a, "supplies") if "wound supplies are low" in p["came_from"]["words"])          # both came in the same second, and the page still knows which was last
    def steps(): t = odessa.text("/family/requests").split("Medication refill")[0]; return [bool(re.search(f"Done: {s}", t)) for s in ("Office received", "Team review", "Order placed", "Delivery")], t
    s, t = steps(); assert s == [True, False, False, False] and "Also asked for" in t and "Gauze pads" in t and "Nobody there has taken it yet" in t and "Ordered" not in t and "Nothing in the record yet" in t
    with line.as_line(a) as c: line.upd(c, "promise", p["key"], dict(state="accepted", has_it={**p["has_it"], "name": "Selma Whitlock", "at": CLOCK + ":00"}), "Took it")
    s, t = steps(); assert s == [True, True, False, False] and "Selma Whitlock has it" in t
    with line.as_line(a) as c: store.put(c, "supplies", "supplies-t1", dict(patient_id=ME, item="Gauze pads", ordered="2026-05-25", arrived=None), ME)
    s, t = steps(); assert s == [True, True, True, False] and "Nobody has written that it came" in t
    with line.as_line(a) as c: store.put(c, "supplies", "supplies-t1", dict(arrived="2026-05-25"), ME)
    assert steps()[0] == [True] * 4

def test_a_refill_is_a_request_for_a_medicine_on_the_list(a, home, odessa):
    was = len(jobs(a, "refill"))
    with line.as_line(a) as c: med = store.find(c, "medicines", ME)[0]["body"]["medicine"]; texts = len([x for x in store.find(c, "conversation", ME) if x["body"]["about"]["direction"] == "Out"])
    assert "Pick a medicine from your list" in odessa.tell("/family/requests/refill", medicine="oxycodone 80 mg") and len(jobs(a, "refill")) == was
    w = odessa.tell("/family/requests/refill", medicine=med, pharmacy="Elm Street"); assert "No refill is approved yet" in w and len(jobs(a, "refill")) == was + 1 and "already asked" in odessa.tell("/family/requests/refill", medicine=med) and len(jobs(a, "refill")) == was + 1; assert "No refill has been approved" in odessa.text("/family/requests")
    out = [x["words"] or "" for x in written(a, "conversation") if x["about"]["direction"] == "Out"]; assert not [w for w in out[texts:] if med.split()[0].lower() in w.lower()]          # HH-615: no text names it

def test_costs_never_make_up_an_amount_and_a_question_reaches_billing(a, home, odessa):
    t = odessa.text("/family/costs"); assert "No statement on file" in t and "FAITH doesn't send bills to patients" in t and "$" not in t
    ask = lambda **d: odessa.tell("/family/costs/question", **{**dict(amount="1,020.50", statement_day="2026-05-20", words="I already paid this"), **d}); was = len(written(a, "balance-work"))
    assert "like 120.00" in ask(amount="lots") and "can't be after today" in ask(statement_day="2026-05-26") and "after today" in ask(statement_day="soon") and "what looks wrong" in ask(words=" ") and len(written(a, "balance-work")) == was
    assert "Nobody can collect" in ask(); l = written(a, "balance-work"); assert [x["step"] for x in l[was:]] == ["opened", "hold"] and l[was]["said_cents"] == 102050 and l[was]["name"] == "Odessa Hathermoor"; assert "already has that one" in ask() and len(written(a, "balance-work")) == was + 2
    b = staff(a, "Billing lead"); r = b.get("/revenue/disputes/" + l[was]["dispute"]); t = plain(r.get_data(as_text=True)); assert r.status_code == 200 and "$1,020.50" in t and "I already paid this" in t and "The patient's page" in t
    t = odessa.text("/family/costs"); assert "On hold" in t and "$1,020.50" in t

def test_the_plan_says_whose_words_it_uses_and_changes_nothing(a, home, odessa):
    t = odessa.text("/family/plan"); assert "Dana Greyling, your nurse, wrote this" in t and "Twice a week for 2 weeks, then once a week for 11 weeks" in t and "Physical therapy" not in t.split("What my plan is for")[1].split("My next steps")[0]
    with line.as_line(a) as c: before = [r["body"] for r in store.find(c, "episode-goal", ME)]
    assert "Your nurse has your words" in odessa.tell("/family/plan/goal", words="I want to walk to my garden"); t = odessa.text("/family/plan"); assert "My words" in t and "I want to walk to my garden" in t and "Awaiting review" in t and "I want to walk to my garden" in odessa.text("/family/visits") and len(jobs(a, "goal")) == 1
    with line.as_line(a) as c: assert [r["body"] for r in store.find(c, "episode-goal", ME)] == before

def test_stopping_texts_and_every_request_lands_with_somebody(a, home, odessa):
    st = lambda: line.as_faith(a, ME)["state"]; was = st(); assert was == "on" and "Stopped" in odessa.tell("/family/account/texts", want="stop") and st() == "stopped" and "already off" in odessa.tell("/family/account/texts", want="stop") and "Off. You stopped them" in odessa.text("/family/account")
    assert "On." in odessa.tell("/family/account/texts", want="on") and st() == "on"; c_ = next(x for x in written(a, "contact") if x["key"] == f"contact-{ME}"); assert c_["how_they_agreed"]["way"] == "Their own page"
    assert "Saved" in odessa.tell("/family/account/choices", print="Large print", language="Spanish") and len(jobs(a, "reach me")) == 1 and "Nothing changed" in odessa.tell("/family/account/choices", print="Large print", language="Spanish") and next(x for x in written(a, "contact") if x["key"] == f"contact-{ME}")["language_and_form"]["print"] == "Large print"
    assert "no translator behind it" in odessa.text("/family/account"); before = written(a, "patients")[0]
    assert "What was signed stays" in odessa.tell("/family/account/correction", words="My street number is wrong") and jobs(a, "record correction")[0]["has_it"]["seat"] == "Privacy officer" and "Correction request pending" in odessa.text("/family/account") and written(a, "patients")[0] == before

def test_the_office_opens_the_door_and_only_for_its_own_patients(a, home):
    for p, u in ((staff(a, "Biller"), ME), (staff(a, "AIDE", home.p["branch"]), ME), (staff(a, "Scheduler", "South" if home.p["branch"] != "South" else "East"), ME)):
        n = parts(a); r = p.post(f"/patients/{u}/invite", who="Patient"); assert (r.status_code in (403, 404) or "can't" in said(r) or "isn't" in said(r)) and parts(a) == n, (r.status_code, said(r))
        assert 'action="/patients/%s/invite"' % u not in p.text(f"/patients/{u}")
    t = home.desk.text(f"/patients/{ME}"); assert f'action="/patients/{ME}/invite"' in t and "Nobody has approved these words yet" in html.unescape(t) and MIA not in t
    n = parts(a); assert "Ask the patient first" in said(home.desk.post(f"/patients/{ME}/invite", who="Helper", name="Pat Doe", number="555-0111")) and parts(a) == n and "already got an invitation" in said(home.desk.post(f"/patients/{ME}/invite", who="Patient"))
    d = Door(a, home.app); d.ask("Patient", home.p["phone"], home.p["birth_date"]); code = d.code(); cody = Person(a, "cody", a["founder_password"]); assert code in cody.text(f"/patients/{ME}") and code not in home.desk.text(f"/patients/{ME}")          # only the founder sees the made-up phone

def test_a_wrong_number_closes_an_unused_invitation_and_never_a_used_one(a, home, odessa):
    d = Door(a, home.app); d.get("/family/sign-in"); same = d.tell("/family/wrong-number", number=home.p["phone"]); assert odessa.text("/family/visits") and line.as_faith(a, ME)["state"] == "on"          # Odessa signed in with hers, so a stranger can't shut her out
    assert d.tell("/family/wrong-number", number="555-9999999") == same and d.tell("/family/wrong-number", number="") == same and d.tell("/family/wrong-number", i="nope") == same
    assert line.as_faith(a, OTHER)["state"] != "wrong number" and own(a, "select active from person where person_id = %s", f"FAM-{OTHER}")[0]["active"]
    m = next(x for x in written(a, "conversation", OTHER) if "family?i=" in (x["words"] or "")); i = re.search(r"i=([\w-]+)", m["words"])[1]; assert f'value="{i}"' in d.get(f"/family/sign-in?i={i}").get_data(as_text=True)
    assert d.tell("/family/wrong-number", i=i) == same and line.as_faith(a, OTHER)["state"] == "wrong number" and not own(a, "select active from person where person_id = %s", f"FAM-{OTHER}")[0]["active"]
    d.ask("Patient", home.other["phone"], home.other["birth_date"]); d.tell("/family/code/check", code=d.code()); assert not d.cookie()

def test_danger_comes_first_wherever_its_written(a, home, odessa, mia):
    """HH-581. In a note about a visit time, from the helper. The words to call 911 stay, with who has it, and nobody says help is coming."""
    v = home.ids[4 % len(home.ids)]; w = mia.tell(f"/family/helping/{v}/change", version=ver(a, v), choice="later", words="She can't breathe right now"); assert w == "Call 911 now. Don't wait for us."; t = mia.text("/family/helping"); assert "call 911 now" in t and "nobody has said yet that they have what you wrote" in t
    e = written(a, "emergency"); assert len(e) == 1
    for u in MINE: t = odessa.text(u); assert "This could be an emergency. Call 911 now." in t, u; assert not re.search(r"help is (on|coming)|on (the|their|its) way|ambulance (is|was)|dispatched", t, re.I)
    assert "nobody at the agency has said yet that they have Mia Brooks's message" in odessa.text("/family/messages")
    own(a, "update agency_clock set now_at = %s", "2026-05-26T08:00"); assert "This could be an emergency. Call 911 now." in odessa.text("/family/visits") and "could be having an emergency, call 911 now" in mia.text("/family/helping"); own(a, "update agency_clock set now_at = %s", CLOCK)          # midnight ends nothing
    with line.as_line(a) as c: line.upd(c, "emergency", e[0]["key"], dict(has_her=dict(name="Dana Greyling", at=CLOCK + ":40")), "Took it")
    assert "Dana Greyling at the agency has Mia Brooks's message" in odessa.text("/family/messages") and "Dana Greyling at the agency has what you wrote" in mia.text("/family/helping")
    with line.as_line(a) as c: line.upd(c, "emergency", e[0]["key"], dict(ended=dict(at=CLOCK + ":50")), "Over")
    assert "911 now" not in mia.text("/family/helping").split("Private to Odessa")[0] and "This could be an emergency" not in odessa.text("/family/messages").split("If this can't wait")[0].split("My care team")[1][:200]
    odessa.tell("/family/messages/send", words="My chest hurts badly"); assert "nobody at the agency has said yet that they have your message" in odessa.text("/family/messages") and "911 now" not in mia.text("/family/helping").split("Private to Odessa")[0]          # what Odessa writes stays Odessa's

def test_removing_a_helper_works_at_once(a, home, odessa):
    d = home.mia(); ph = Phone(); assert "Saved" in add_key(d, ph)[1]; v = home.ids[0]; n = ver(a, v); was = len(written(a, "confirmation")); open_ = Door(a, home.app); open_.ask("Helper", MIA, home.p["birth_date"])
    assert "Removed" in odessa.tell("/family/account/remove"); r = d.post(f"/family/helping/{v}/yes", version=n); assert r.status_code != 200 and not "saved" in said(r) and len(written(a, "confirmation")) == was          # the page Mia already had open
    assert "sign-in" in d.c.get("/family/helping").headers["Location"] and not own(a, "select 1 from family_session where person_id = %s", HELPER)
    open_.tell("/family/code/check", code=open_.code()); assert not open_.cookie()          # a code already on its way
    x = door(a, home); x.tell("/family/passkey/sign-in", **ph.sign(x.ch())); assert not x.cookie(); x.ask("Helper", MIA, home.p["birth_date"]); x.tell("/family/code/check", code=x.code()); assert not x.cookie()
    assert counts(a, HELPER)[0] == set()
    with db.as_person(a, HELPER) as c: assert not c.execute("select * from family('visit-yes')").fetchall()
    assert "Access removed" in odessa.text("/family/account") and "Mia Brooks" in str(written(a, "confirmation")) + str(written(a, "conversation"))          # what Mia said stays
    assert "before anything opens" in odessa.tell("/family/account/share", name="Mia Brooks", tie="Daughter", number=MIA) and len(jobs(a, "sharing")) == 1 and not own(a, "select 1 from person where role = 'Helper' and active and person_id like %s", PATIENT + "%")
def test_the_record_alone_shuts_a_helper_out(a, home):
    """Even if a sign-in were left open, the helper's own contact record decides."""
    assert "Set up" in said(home.desk.post(f"/patients/{ME}/invite", who="Helper", name="Rae Brooks", tie="Son", number="555-0188", asked="yes")); who = own(a, "select person_id p from person where name = 'Rae Brooks'")[0]["p"]
    def sees():
        with db.as_person(a, who) as c: return c.execute("select count(*) n from family('visit-yes')").fetchone()["n"]
    assert sees()
    with line.as_line(a) as c: line.upd(c, "contact", f"contact-{ME}-helper", dict(may_hear_about=[]), "Changed")
    assert not sees()
    with line.as_line(a) as c: line.upd(c, "contact", f"contact-{ME}-helper", dict(may_hear_about=["visits"], state="wrong number"), "Changed")
    assert not sees()
def test_a_closed_chart_shuts_the_door(a, home):
    d = home.odessa()
    with line.as_line(a) as c: line.upd(c, "patients", ME, dict(status="Died 2026-05-25"), "Closed")
    r = d.c.get("/family/visits"); assert r.status_code == 403 and "These pages are closed" in r.get_data(as_text=True) and "Bettie" not in r.get_data(as_text=True)
    with db.as_person(a, PATIENT) as c: assert not c.execute("select * from family('patients')").fetchall()
    x = Door(a, home.app); x.ask("Patient", home.p["phone"], home.p["birth_date"]); x.tell("/family/code/check", code=x.code()); assert not x.cookie()
