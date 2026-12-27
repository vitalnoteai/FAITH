"""What a reviewer who didn't write step 11 got past, one test for each way in. Each one was done for real on a copy before it was closed.
Requirements HH-310, HH-687, HH-691, HH-692, HH-726, HH-728.
# last: people get passwords, a private case is opened and an export waits, so nothing else should run on this agency beside it"""
import html, io, re, zipfile
import psycopg, pytest
from conftest import Person
from faith import access, cover, db, engine, leave, store, words
from test_step11_admin import N, as_, get, main, now, one, person, put, rows, start, told
from test_step11_adding import LINES, ONE, last_batch, on_service

ADMIN, COMPLIANCE = "EMP-080", "EMP-082"
@pytest.fixture(scope="module", autouse=True)
def put_back(a):
    folk = rows(a, "select person_id, role, branch, active, password_hash, first_until from person"); yield
    for r in folk: rows(a, "update person set role = %s, branch = %s, active = %s, password_hash = %s, first_until = %s, password_at = null, job_at = null where person_id = %s", *[r[x] for x in ("role", "branch", "active", "password_hash", "first_until", "person_id")])
    rows(a, "update leaving set stopped_at = now() where stopped_at is null"); rows(a, "delete from import_run where source = 'A test'"); rows(a, "update worked_state set version = 'none'"); engine._kept.clear()
@pytest.fixture
def boss(a): return person(a, ADMIN)
@pytest.fixture(scope="module")
def compliance(a): return person(a, COMPLIANCE)
@pytest.fixture(scope="module")
def case(a): return now(a, "select record_key k, patient_id p from record where source = 'complaints' order by 1 limit 1")[0]
def letters(n): return "".join("abcdefghij"[int(x)] for x in str(n))          # a name has no numbers in it
@pytest.fixture
def founder(a): return person(a, "CODY")
def added(p, kind, **f): r = p.post(f"/practice/add/{kind}", **{**{**LINES, "patients": ONE}[kind], "made_up": "yes", **f}); return r.status_code, r.get_data(as_text=True).replace("&#39;", "'")

# ---- Private cases

def test_the_administrators_export_leaves_out_what_that_job_cant_open_and_the_compliance_lead_takes_it(a, cody, boss, compliance, case):
    assert "The export is made" in told(boss, "/practice/leaving/export")[1]
    try:
        private = [f"{d}/{n}.csv" for d in ("records", "history") for n in ("complaints", "incidents")] + ["agency/log.csv"]; url = "/practice/leaving/file/"
        for p in (boss, cody): assert [p.get(url + f).status_code for f in private] == [403] * 5 and p.get(url + "records/patients.csv").status_code == 200, p.name
        assert [compliance.get(url + f).status_code for f in private] == [200] * 5 and compliance.get(url + "records/patients.csv").status_code == 403 and compliance.get(url + "README.txt").status_code == 200 and case["k"] in compliance.text(url + "records/complaints.csv")
        names = lambda p: set(zipfile.ZipFile(io.BytesIO(p.get("/practice/leaving/all.zip").data)).namelist()); b, c = names(boss), names(compliance)
        assert not b & set(private) and set(private) <= c and "records/patients.csv" in b and b | c == {"README.txt", "manifest.csv"} | {r["file"] for r in leave.manifest(rows(a, "select folder f from leaving where stopped_at is null")[0]["f"])}
        assert "go to the compliance lead" in main(boss, "/practice/leaving") and "The compliance lead's" in main(boss, "/practice/leaving") and person(a, one(a, "RN")).get("/practice/leaving").status_code == 403
        # and nothing that writes past the rules writes while it waits
        with pytest.raises(psycopg.errors.InsufficientPrivilege): rows(a, "insert into set_aside select min(part_id), 'x', now(), 'CODY' from part")
        with pytest.raises(psycopg.errors.InsufficientPrivilege): rows(a, "delete from care_team where staff_id = 'EMP-001'")
    finally: told(cody, "/practice/leaving/off")
def test_the_log_doesnt_say_who_has_a_private_case(a, cody, boss, compliance, case):
    assert compliance.get(f"/quality/complaints/{case['k']}").status_code == 200 or compliance.get("/go/AD11").status_code in (200, 302)
    with db.as_person(a, COMPLIANCE) as c: db.log(c, COMPLIANCE, "read", "A private case", case["p"], None, case=case["k"])
    for p in (boss, cody, person(a, one(a, "Privacy officer"))): t = main(p, "/log"); assert "A private case" not in t and "Opened a private case" not in t, p.name
    assert "A private case" in main(compliance, "/log")
def test_nobody_makes_themselves_the_owner_of_a_case_they_cant_open(a, case):
    assert not as_(a, ADMIN, "select 1 from record where source = 'complaints' and record_key = %s", case["k"])
    with pytest.raises(psycopg.errors.InsufficientPrivilege): put(a, ADMIN, "complaints", case["k"], dict(owner_person=ADMIN), patient=case["p"])
    assert not as_(a, ADMIN, "select 1 from record where source = 'complaints' and record_key = %s", case["k"])
def test_a_case_that_went_out_with_its_batch_is_closed_to_everybody(a, boss, compliance):
    code, t = added(boss, "patients", last="Wickenby" + letters(next(N))); assert code == 303 or code == 302, t[:400]
    b = last_batch(a); pid = rows(a, "select patient_id p from part where batch_id = %s and source = 'patients'", b)[0]["p"]; put(a, "FAITH-ENGINE", "complaints", f"COM-T{b}", dict(patient_id=pid, owner_person=COMPLIANCE, opened="2026-06-16"), patient=pid)
    assert "Complaints" not in main(boss, f"/practice/batches/{b}") and as_(a, COMPLIANCE, "select 1 from record where record_key = %s", f"COM-T{b}")
    assert "is out" in told(boss, f"/practice/batches/{b}/out", why="A test")[1] and not as_(a, COMPLIANCE, "select 1 from record where record_key = %s", f"COM-T{b}")
def test_only_somebody_who_adds_can_ask_what_a_batch_holds(a):
    aide = one(a, "AIDE"); assert not as_(a, aide, "select * from goes_count(1)")
    for f in ("goes_with", "born_in"):
        with pytest.raises(psycopg.errors.InsufficientPrivilege): as_(a, aide, f"select * from {f}(1)")
def test_the_support_form_never_tells_a_job_with_no_patients_who_is_one(a, cody):
    p = person(a, one(a, "Information systems lead")); last = now(a, "select body->>'last' l from record where source = 'patients' and record_key = 'MU-0001'")[0]["l"]; f = dict(category="A page is wrong", impact="One person", owner="Whoever runs FAITH", steps="Opened the page", callback="The front desk"); t = p.text("/admin/support/new")
    pick = lambda n: re.findall(r"<option[^>]*>([^<]+)</option>", re.search(rf'<select[^>]*name="{n}".*?</select>', t, re.S)[0])[1]; pick_ = pick; pick = lambda n: html.unescape(pick_(n)); f |= dict(category=pick("category"), impact=pick("impact")); heard = []
    for words in (f"The page for {last} is blank", "The page for Zzyxt is blank"): r = p.post("/admin/support/new", **f, summary=words); u = r.headers["Location"]; heard.append((told(p, u + "/send")[1], re.sub(r"SUP-\d+|Zzyxt|" + last, "", main(p, u)))); case_ = u.split("/")[-1]
    assert heard[0][0] == heard[1][0] and "Take out" not in heard[0][1] and "Held" not in heard[0][1]
    first = f"SUP-{int(case_[4:]) - 1:03d}"; assert get(a, "support-case", first)["private"] and "Take out a patient&#39;s last name" in cody.text(f"/admin/support/{first}") and not get(a, "support-case", case_)["private"]

# ---- Sign-ins

def test_the_administrator_cant_hand_out_or_reset_a_job_that_opens_private_cases(a, boss, cody):
    assert "Nothing was changed" in told(boss, f"/admin/people/{COMPLIANCE}/password", sure="yes")[1] and not start(boss, "Compliance lead", "")[0] and start(boss, "RN")[0]
    with db.as_person(a, ADMIN) as c: able = {r["role"] for r in c.execute("select role from access_rule group by 1 having may_give(role)")}
    private = {r for r, v in access.RULES.items() if {"complaints", "incidents"} & set(v)}; assert not able & private and private - {"Part of FAITH"} and "RN" in able
def test_a_password_somebody_had_is_never_replaced_quietly(a):
    who = one(a, "RN", "South"); hr = person(a, one(a, "Human resources lead")); r = hr.post(f"/admin/people/{who}/password", sure="yes"); assert "This shows once" in r.get_data(as_text=True), r.status_code
    told_ = now(a, "select body->'to'->>'person' p, body::text b from record where source = 'message' and record_key like %s", f"%PASS-{who}-%"); name = rows(a, "select name from person where person_id = %s", who)[0]["name"]
    assert {r["p"] for r in told_} == {COMPLIANCE, one(a, "Privacy officer")} and all(name in r["b"] for r in told_)
def test_the_administrator_cant_add_another_administrator(a, boss):
    code, t = added(boss, "staff", first="Ilse", last="Vantongeren" + letters(next(N)), job="Administrator", branch="North"); assert code != 302 and not rows(a, "select 1 from person where name like 'Ilse Vantongeren%%'"), t[:300]

# ---- Two people means two people

def test_the_founder_working_as_somebody_else_isnt_a_second_person(a, cody, staff):
    cody.post("/be", person="EMP-088"); t = told(cody, "/assurance/incidents", what="A drill for the test", owner="The supervisor", kind="drill"); key = rows(a, "select max(record_key) k from part where source = 'recovery'")[0]["k"]
    try:
        assert "drill started" in t[1]; u = f"/assurance/incidents/{key}/step"; told(cody, u, step="back", words="Brought it back"); told(cody, u, step="check"); cody.post("/be", person="CODY")
        assert "somebody else has to say it's safe" in told(cody, u, step="yes", words="Looked at it all")[1] and get(a, "recovery", key)["ended"] is None
        cody.post("/be", person=COMPLIANCE); assert "somebody else has to say it's safe" in told(cody, u, step="yes", words="Looked at it all")[1]
    finally: cody.post("/be", person="CODY")
    assert "both names" in told(person(a, COMPLIANCE), u, step="yes", words="Looked at it all")[1]
def test_whoever_drafted_a_workflow_cant_say_yes_as_somebody_else(a):
    with db.as_person(a, "CODY") as c: c.execute("savepoint x"); store.put(c, "workflow-draft", "WFD-T1", dict(state="open", flow="intake")); assert c.execute("select workflow_authors('WFD-T1') x").fetchone()["x"] == ["CODY"]; c.rollback()
    with db.as_person(a, COMPLIANCE, "CODY") as c:
        store.put(c, "workflow-draft", "WFD-T2", dict(state="open", flow="intake")); assert set(c.execute("select workflow_authors('WFD-T2') x").fetchone()["x"]) == {"CODY", COMPLIANCE}
        assert c.execute("select typing() t").fetchone()["t"] == "CODY"; c.rollback()
def test_a_password_the_founder_just_made_doesnt_make_a_second_person_for_leaving(a, founder):
    cody = founder
    was = rows(a, "select password_hash h from person where person_id = %s", ADMIN)[0]["h"]; assert "The export is made" in told(cody, "/practice/leaving/export")[1]
    try:
        folder = rows(a, "select folder f from leaving where stopped_at is null")[0]["f"]; word = leave.word_in(folder); r = cody.post(f"/admin/people/{ADMIN}/password", sure="yes"); pw = re.search(r'class="firstword">([^<]+)<', r.get_data(as_text=True))[1]
        q = Person(a, "emp-080", pw); q.csrf = re.search(r'name="csrf" value="([^"]+)"', q.text("/first-password"))[1]; q.post("/first-password", password="four plain words here", again="four plain words here"); q = Person(a, "emp-080", "four plain words here")
        assert "Another administrator has to confirm it" in told(q, "/practice/leaving/opened", word=word)[1] and rows(a, "select opened_at o from leaving where stopped_at is null")[0]["o"] is None
        rows(a, "update person set password_at = now() - interval '8 days' where person_id = %s", ADMIN); rows(a, "update leaving set made_at = now() - interval '9 days' where stopped_at is null"); assert "after the export was made" in told(q, "/practice/leaving/opened", word=word)[1]
        rows(a, "update leaving set made_at = now() - interval '7 days' where stopped_at is null"); assert "Confirmed" in told(q, "/practice/leaving/opened", word=word)[1]
    finally: rows(a, "update person set password_hash = %s, first_until = null, password_at = null where person_id = %s", was, ADMIN); told(cody, "/practice/leaving/off")

# ---- Licenses, imports and what a batch leaves behind

def test_a_nurse_with_no_license_on_file_isnt_sent_anywhere(a, boss):
    pid = on_service(a); n = next(N); code, t = added(boss, "staff", first="Odile", last=(last := "Farnaby" + letters(n)), job="RN", branch="North"); who = rows(a, "select person_id p from person where name = %s", f"Odile {last}")[0]["p"]; assert code in (302, 303)
    assert {"staff_id": who, "credential": "Registered nurse license", "expires": None}.items() <= rows(a, "select * from lapsed('2026-06-20') where staff_id = %s", who)[0].items()
    code, t = added(boss, "visits", who=who, patient=pid, date="2026-06-20"); assert code == 400 and "no license on file" in t
    with db.as_person(a, one(a, "Scheduler", "North")) as c: p = next(x for x in cover.Day(c, "2026-06-20").able(dict(patient=pid, branch="North", role="RN", visit_type="NURSE")) if x["id"] == who); assert p["result"][0] == "No license" and cover.no_license(p["license"]) == "no license on file"
    ended = next(r for r in rows(a, "select * from lapsed('2026-06-20')") if r["expires"] and rows(a, "select 1 from person where person_id = %s and role in ('RN', 'LPN')", r["staff_id"])); code, t = added(boss, "visits", who=ended["staff_id"], patient=pid, date="2026-06-20"); assert code == 400 and "The license on file ended" in t
    # taken back out while she's signed in, she's gone from the list, she's signed out that minute, and she can't be switched back on with an old password
    rows(a, "update person set login = %s, password_hash = (select password_hash from person where person_id = 'EMP-001') where person_id = %s", who.lower(), who); her = person(a, who); assert her.get("/patients").status_code == 200
    b = next(r["batch_id"] for r in rows(a, "select batch_id from part where source = 'staff' and record_key = %s", who)); assert "is out" in told(boss, f"/practice/batches/{b}/out", why="A test")[1] and boss.get(f"/admin/people/{who}").status_code == 404 and "Nobody here" not in main(boss, "/admin/people?show=all")
    assert her.get("/patients").status_code == 302 and not rows(a, "select 1 from session where person_id = %s", who) and "They can't get in" in (t := main(person(a, "EMP-086"), "/assurance/incidents/now?check=shut")) and "Still signed in somewhere" not in t          # or no outage could ever be closed again
    with pytest.raises(psycopg.errors.RaiseException, match="isn't on file"): as_(a, ADMIN, "select sign_in_on(%s)", who)
def test_a_batch_says_what_it_leaves_behind_and_takes_a_charted_visit_whole(a, boss):
    pid = on_service(a); code, t = added(boss, "visits", patient=pid, who="EMP-001", date="2026-06-20"); b = last_batch(a); vid = rows(a, "select record_key k from part where batch_id = %s and source = 'visits'", b)[0]["k"]
    put(a, "EMP-001", "visit-entry", f"{vid}-E1", dict(entry_id=f"{vid}-E1", visit=vid, patient=pid, entered_by="EMP-001", how="typed", words="Blood pressure 210 over 118"), patient=pid); told(boss, f"/practice/batches/{b}/out", why="A test")
    assert not now(a, "select 1 from record where record_key = %s", f"{vid}-E1")
def test_nobody_in_an_import_shows_or_signs_in_before_the_yes(a, founder):
    cody = founder; boss = person(a, ADMIN)
    with db.connect(a, "owner") as c:
        b = c.execute("insert into batch(name, added_by, typed_by, records, parts) values ('An import', 'CODY', 'CODY', 1, 1) returning batch_id").fetchone()["batch_id"]; n = next(N); who = f"IMP-{n}"
        c.execute("insert into person(person_id, name, role, branch, kind, active) values (%s, %s, 'RN', 'North', 'person', false)", (who, f"Imported {n}")); c.execute("insert into part(source, record_key, branch, known_at, body, batch_id) select 'staff', %s, 'North', now_at, '{\"first\": \"Imported\"}', %s from agency_clock", (who, b))
        c.execute("insert into import_run(batch_id, source, mapping, brought, made, unread, checks) values (%s, 'A test', 'none', '[]', '[]', '[]', '[]')", (b,))
    hr = person(a, one(a, "Human resources lead"))
    try:
        for p in (cody, boss, hr): assert f"Imported {n}" not in main(p, "/admin/people?show=off") and p.get(f"/admin/people/{who}").status_code == 404
        for f in ("sign_in_on", "sign_in_off"):
            with pytest.raises(psycopg.errors.RaiseException, match="isn't on file"): as_(a, hr.id, f"select {f}(%s)", who)
        rows(a, "insert into person(person_id, name, role, branch, kind, active) values (%s, %s, 'RN', 'North', 'person', false)", who + "-L", f"Left already {n}"); rows(a, "insert into part(source, record_key, branch, known_at, body, batch_id) select 'staff', %s, 'North', now_at, '{\"first\": \"Left\", \"left_on\": \"2026-01-05\"}', %s from agency_clock", who + "-L", b)
        with db.connect(a, "owner") as c: leave.opened(c); assert not c.execute("select 1 from record_now where record_key = %s", (who,)).fetchone(); c.rollback()
        as_(a, "CODY", "select go_live(%s)", b); on = {r["person_id"]: r["active"] for r in rows(a, "select person_id, active from person where person_id like %s", who + "%")}; assert on == {who: True, who + "-L": False} and f"Left already {n}" in main(hr, "/admin/people?show=off")          # whoever the old system says has left stays off
    finally: rows(a, "delete from import_run where batch_id = %s", b); rows(a, "delete from part where batch_id = %s", b); rows(a, "delete from batch where batch_id = %s", b); rows(a, "delete from person where person_id like %s", who + "%")

# ---- What people type

def test_a_time_typed_in_another_keyboards_digits_is_the_same_time(a, boss):
    pid = on_service(a); code, t = added(boss, "visits", patient=pid, who="EMP-001", date="2026-06-２１", start="09:３０", end="10:15"); assert code in (302, 303), t[:300]; b = last_batch(a)
    v = rows(a, "select body from part where batch_id = %s and source = 'visits'", b)[0]["body"]; assert (v["date"], v["planned_start"]) == ("2026-06-21", "2026-06-21T09:30")
    assert words.digits("٠٩:３０ ² Ⅳ é") == "09:30 ² Ⅳ é"; told(boss, f"/practice/batches/{b}/out", why="A test")
