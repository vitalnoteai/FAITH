"""HH-728: everything Cody adds without code, one batch at a time, and one batch taken back out. Nothing here writes to the answer key or reads it."""
import csv, hashlib, io, json, re
from datetime import date, timedelta
import psycopg, pytest
from faith import adding, db, engine, settings, store, web, words
from conftest import Person

def rows(s, sql, *v):
    with db.connect(s, "owner") as c: return c.execute(sql, v).fetchall()
def as_(s, who, sql, *v):
    with db.as_person(s, who) as c: return c.execute(sql, v).fetchall()
def mark(s, but=()):
    """Everything FAITH reads and everything it worked out, as one fingerprint."""
    engine.ensure(s, whole=True); h = hashlib.sha256()
    for sql in ("select source, record_key, patient_id, branch, body::text b from record where source <> all(%s) order by 1, 2", "select source, record_key, patient_id, branch, body::text b from worked_out order by 1, 2, 3, 5", "select library_id::text, item_id, version::text, name, ends_on::text from library order by 1"):
        for r in as_(s, "FAITH-ENGINE", sql, *([["expected-answer", *but]] if "%s" in sql else [])):
            h.update(repr(tuple(r.values())).encode())
    return h.hexdigest()
def team(s): return rows(s, "select staff_id, patient_id, from_at from care_team order by 1, 2")
def last_batch(s): return rows(s, "select max(batch_id) b from addition")[0]["b"]
def patients(n, family="Quillon", **change):
    """A file of made-up patients, the way the template lays it out."""
    f = io.StringIO(); w = csv.writer(f); head = [x[0] for x in adding.SHEETS["patients"].fields]; w.writerow(head)
    for i in range(1, n + 1):
        o = dict(first=f"Tess{'abcdefghij'[i % 10]}", last=f"{family}{''.join('abcdefghij'[int(x)] for x in str(i))}", birth_date="3/9/1948", sex="F" if i % 2 else "M", address=f"{i} Ferry Bend, Pinfield, Marlow (made up)", phone="555-0134", language="English", payer="PAY-1", reason="heart failure", disciplines="SN PT", office="REF-01", made_up="yes") | {k: v[1] for k, v in change.items() if v[0] == i}
        w.writerow([o.get(h, "") for h in head])
    return f.getvalue().encode()
def send(p, kind, data, name="fifty.csv"): return p.c.post(f"/practice/add/{kind}/file", data=dict(csrf=p.csrf, file=(io.BytesIO(data), name)), content_type="multipart/form-data")

ONE = dict(first="Wilma", last="Ashgrove", birth_date="1949-05-01", sex="F", address="4 Kiln Street, Pinfield, Marlow (made up)", phone="555-0177", payer="PAY-2", office="REF-01", reason="a wound on the heel", disciplines="SN", made_up="yes")

def test_one_patient_typed_in_is_on_the_referral_desk_with_a_batch_and_a_name(a, cody):
    r = cody.post("/practice/add/patients", **ONE); assert r.status_code == 302, r.get_data(as_text=True)[-3000:]
    b = last_batch(a); pid = rows(a, "select record_key k from part where batch_id = %s and source = 'patients'", b)[0]["k"]
    assert ONE["last"] in cody.text("/operations/referrals?branch=North") or ONE["last"] in cody.text(f"/patients/{pid}")
    x = rows(a, "select b.added_by, x.* from batch b join addition x using (batch_id) where batch_id = %s", b)[0]; assert x["added_by"] == "CODY" and x["how"] == "typed" and x["lines"] == 1
    t = cody.text(f"/practice/batches/{b}"); assert "Wilma Ashgrove" in t and "Cody Burgamy" in t and "Every line was read" in t and "Earlier checks to run again" in t
    assert rows(a, "select merged(body order by part_id) b from part where source = 'patients' and record_key = %s group by record_key", pid)[0]["b"]["branch"] == "North"          # the town said so

@pytest.mark.parametrize("change, says", [(dict(birth_date="2199-01-01"), "hasn&#39;t come yet"), (dict(birth_date="3/9/48"), "isn’t a day"), (dict(first=""), "It&#39;s empty"), (dict(payer="PAY-99"), "no plan here"), (dict(disciplines="SN CHIRO"), "isn’t one of these"), (dict(made_up=""), "empty"), (dict(received_at="2030-01-01T09:00"), "hasn&#39;t come yet"), (dict(address="Nowhere", office="REF-01", branch="Paris"), "no branch here")])
def test_a_wrong_answer_saves_nothing_and_says_which_one(a, cody, change, says):
    was = rows(a, "select count(*) n, max(batch_id) b from batch"); r = cody.post("/practice/add/patients", **{**ONE, "last": "Notsaved", **change}); t = r.get_data(as_text=True).replace("isn&#39;t", "isn’t")
    assert r.status_code == 400 and says in t and "Nothing was saved" in t and rows(a, "select count(*) n, max(batch_id) b from batch") == was

def test_fifty_from_a_file_go_in_together_and_the_first_thousand_say_the_same(a, cody):
    before = adding_flags(a); r = send(cody, "patients", patients(50)); assert r.status_code == 302, re.sub("<[^>]+>", " ", r.get_data(as_text=True))[-2500:]
    b = last_batch(a); got = rows(a, "select source, count(distinct record_key) n from part where batch_id = %s group by 1 order by 1", b); assert [(x["source"], x["n"]) for x in got] == [("patients", 50), ("referrals", 50)]
    assert len({x["k"] for x in rows(a, "select record_key k from part where batch_id = %s and source = 'patients'", b)}) == 50 and adding_flags(a) == before
    assert cody.post(f"/practice/batches/{b}/check").status_code == 302 and "The same" in cody.text(f"/practice/batches/{b}")
def adding_flags(s):
    engine.ensure(s, whole=True)
    with db.as_person(s, "CODY") as c: return {k: sorted(v) for k, v in adding.flags(c).items()}

def test_one_bad_line_in_fifty_and_none_go_in_and_it_says_which(a, cody):
    n = rows(a, "select count(*) n from part")[0]["n"]; r = send(cody, "patients", patients(50, "Brindle", birth_date=(7, "last Tuesday"), payer=(31, "Nobody"))); t = r.get_data(as_text=True)
    assert r.status_code == 400 and "50 lines and 2 have something wrong" in t and rows(a, "select count(*) n from part")[0]["n"] == n
    cells = re.findall(r"<tr><td[^>]*>(\d+)</td><td[^>]*>(\w+)</td>", t); assert ("8", "birth_date") in cells and ("32", "payer") in cells          # the line a spreadsheet shows, with the names on line 1

@pytest.mark.parametrize("data, says", [(b"first,last\nA,B\n", "first line has no"), (b"\xff\xfe\x00", "can&#39;t read that file"), (b"", "first line has no"), (patients(1).replace(b"made_up", b"made_up,favorite color", 1), "doesn&#39;t know the column"), (patients(3, "Twinly") + patients(1, "Twinly").split(b"\r\n", 1)[1], "same as line 2"), (adding.template("patients").encode(), "still the example"), (patients(501), "501 lines")])
def test_a_file_it_cant_take_is_turned_back_in_words(a, cody, data, says):
    n = rows(a, "select count(*) n from part")[0]["n"]; r = send(cody, "patients", data); t = r.get_data(as_text=True); assert r.status_code == 400 and says in t, re.sub("<[^>]+>", " ", t)[:3000]
    assert rows(a, "select count(*) n from part")[0]["n"] == n

def test_the_same_person_twice_is_turned_back(a, cody):
    cody.post("/practice/add/patients", **{**ONE, "last": "Twicely"}); r = cody.post("/practice/add/patients", **{**ONE, "last": "twicely"}); assert r.status_code == 400 and "is already here" in r.get_data(as_text=True)

LINES = {"visits": dict(patient="MU-0001", visit_type="NURSE", who="EMP-001", date="2026-06-20", status="scheduled", start="09:30", end="10:15"), "orders": dict(patient="MU-0001", kind="Change of plan", doctor="DOC-001", taken="2026-06-14", text="Made up. Nursing twice a week.", how_often="SN 2 a week for 4 weeks"), "documents": dict(patient="MU-0001", kind="Coordination note", dated="2026-06-14", author="Otis Vantrell", text="Made up. Called the daughter."),
         "staff": dict(first="Nora", last="Ashbridge", job="RN", branch="North", skills="wound care"), "referral-offices": dict(name="Larkfield Clinic (made up)", kind="Clinic", branch="North", route="Fax"), "practitioners": dict(name="Pia Larkmoor", title="MD", office="REF-01"), "payers": dict(name="Larkspur Advantage (made up)", kind="Medicare Advantage", network="In network")}
def on_service(s): return as_(s, "FAITH-ENGINE", "select r.record_key k from record r where source = 'patients' and body->>'status' is null and exists (select 1 from part v where v.source = 'visits' and v.patient_id = r.record_key and v.body->>'date' = '2026-06-15') and not exists (select 1 from record h where h.source = 'hospital-stays' and h.patient_id = r.record_key) order by 1 limit 1")[0]["k"]
@pytest.mark.parametrize("kind", list(LINES))
def test_every_other_record_goes_in_typed_and_by_file(a, cody, kind):
    o = {**LINES[kind], "made_up": "yes"}
    if "patient" in o: o["patient"] = on_service(a)
    r = cody.post(f"/practice/add/{kind}", **o); assert r.status_code == 302, re.sub("<[^>]+>", " ", r.get_data(as_text=True))[-1500:]
    b = last_batch(a); assert rows(a, "select count(*) n from part where batch_id = %s and source = %s", b, kind)[0]["n"] == 1 and cody.get(f"/practice/batches/{b}").status_code == 200
    f = io.StringIO(); w = csv.DictWriter(f, [x[0] for x in adding.SHEETS[kind].fields]); w.writeheader()
    for i in (1, 2): w.writerow({**o, **({"name": f"{o['name']} {i}"} if "name" in o else {"last": f"{o['last']}{i}"} if "last" in o else {"date": f"2026-06-2{i}"} if kind == "visits" else {"text": f"{o['text']} {i}"})})
    r = send(cody, kind, f.getvalue().encode()); assert r.status_code == 302, re.sub("<[^>]+>", " ", r.get_data(as_text=True))[-1500:]
    assert rows(a, "select count(distinct record_key) n from part where batch_id = %s", last_batch(a))[0]["n"] == 2

def test_a_visit_added_shows_on_the_schedule_and_the_wrong_license_doesnt_go_in(a, cody):
    pid = on_service(a); aide = rows(a, "select min(person_id) i from person where role = 'AIDE'")[0]["i"]; nurse = rows(a, "select p.person_id i, p.name n from person p join record r on r.source = 'patients' and r.record_key = %s where p.role = 'RN' and p.branch = r.body->>'branch' order by 1 limit 1", pid)[0]; br = rows(a, "select branch b from part where source = 'patients' and record_key = %s", pid)[0]["b"]
    o = {**LINES["visits"], "patient": pid, "who": nurse["i"], "date": "2026-06-16", "start": "13:05", "end": "13:50", "made_up": "yes"}; assert cody.post("/practice/add/visits", **o).status_code == 302
    v = rows(a, "select body from part where batch_id = %s", last_batch(a))[0]["body"]; assert v["discipline"] == "SN" and v["staff_id"] == nurse["i"] and v["planned_start"] == "2026-06-16T13:05"
    t = cody.text(f"/operations/schedule?day=2026-06-16&branch={br}&who={nurse['i']}"); assert "1:05 PM" in t
    for change, says in ((dict(who="AIDE"), "Name the person"), (dict(who=aide), "make this kind of visit"), (dict(who="EMP-080"), "works in the office"), (dict(date="2026-06-01"), "has gone"), (dict(status="done", start="", end="", date="2026-06-14"), "needs a start and an end"), (dict(status="missed", missed_reason="", date="2026-06-14"), "Say why"), (dict(start="11:00", end="10:00"), "before the start")):
        r = cody.post("/practice/add/visits", **{**o, **change}); assert r.status_code == 400 and says in r.get_data(as_text=True), says

def test_somebody_new_on_the_staff_cant_sign_in_and_nobody_is_made_the_founder(a, cody):
    cody.post("/practice/add/staff", **{**LINES["staff"], "last": "Fernhollow", "made_up": "yes"}); p = rows(a, "select * from person where name = 'Nora Fernhollow'")[0]; assert p["login"] is None and p["password_hash"] is None and p["role"] == "RN" and p["person_id"].startswith("EMP-")
    assert cody.post("/practice/add/staff", **{**LINES["staff"], "last": "Boss", "job": "Founder", "made_up": "yes"}).status_code == 400
    for job in ("Founder", "Part of FAITH", "Patient"):
        with pytest.raises(psycopg.errors.RaiseException), db.as_person(a, "CODY") as c: c.execute("select add_person('EMP-999', 'X', %s, 'North')", (job,))

TYPE = dict(name="Tele-check visit", starts="2026-06-15", says="A nurse calls by video.", who=["RN", "LPN"], sets_off="An order that asks for it", window_words="As ordered", must_have="What the patient said and the readings", sections=["vital_signs", "narrative"], source="Made-up policy, June 2026")
RULES = dict(payer="new", name="Larkspur Gold (made up)", kind="Medicare Advantage", approval_when="before-first-visit", first_block="8", ask_again_when_left="3", decision_days="4", appeal_days="45", network="In network", starts="2026-06-15", source="Made-up contract, June 2026")
def test_a_new_kind_of_visit_works_on_the_screens_with_no_code(a, cody):
    r = cody.post("/practice/add/visit-type/save", **TYPE); assert r.status_code == 302, re.sub("<[^>]+>", " ", r.get_data(as_text=True))[-1500:]
    b = last_batch(a); assert "Tele-check visit" in cody.text(f"/practice/batches/{b}") and "Tele-check visit" in cody.text("/admin/obligations?kind=visit+type&q=tele") and "Tele-check visit" in cody.text("/practice/add/visits")
    pid = on_service(a); pt = rows(a, "select min(person_id) i from person where role = 'PT'")[0]["i"]; assert cody.post("/practice/add/visits", **{**LINES["visits"], "patient": pid, "visit_type": "TELE_CHECK_VISIT", "date": "2026-06-16", "made_up": "yes"}).status_code == 302
    assert "Tele-check visit" in cody.text(f"/practice/batches/{last_batch(a)}") and "Tele-check visit" in cody.text(f"/operations/schedule?day=2026-06-16&branch={visit_branch(a, pid)}&who={LINES['visits']['who']}")
    r = cody.post("/practice/add/visits", **{**LINES["visits"], "patient": pid, "visit_type": "TELE_CHECK_VISIT", "who": pt, "made_up": "yes"}); assert r.status_code == 400 and "RN or LPN" in r.get_data(as_text=True)
    assert cody.post("/practice/add/visit-type/save", **TYPE).status_code == 400          # the same name twice
    cody.post(f"/practice/batches/{last_batch(a)}/out", why="done looking"); cody.post(f"/practice/batches/{b}/out", why="done looking"); assert "Tele-check visit" not in cody.text("/practice/add/visits")

def test_a_new_plans_rules_are_what_FAITH_goes_by_from_its_first_day(a, cody):
    r = cody.post("/practice/add/payer-rule/save", **RULES); assert r.status_code == 302, re.sub("<[^>]+>", " ", r.get_data(as_text=True))[-1500:]
    b = last_batch(a); p = rows(a, "select item_id i, data from library where batch_id = %s", b)[0]; assert p["data"]["first_block"] == 8 and p["data"]["approval"] == "Before the first visit"
    r = cody.post("/practice/add/patients", **{**ONE, "last": "Goldenrod", "payer": p["i"]}); assert r.status_code == 302; pid = rows(a, "select record_key k from part where batch_id = %s and source = 'patients'", last_batch(a))[0]["k"]
    engine.ensure(a); plan = as_(a, "FAITH-ENGINE", "select body from worked_out where source = 'plan-answer' and patient_id = %s", pid); assert plan and plan[0]["body"]["payer"] == RULES["name"] and plan[0]["body"]["needs_approval"] == "Before the first visit"
    for change, says in ((dict(first_block="3"), "smaller than"), (dict(appeal_days=""), "whole number"), (dict(payer="PAY-2"), "has rules already"), (dict(source=""), "where it comes from"), (dict(name="Heron Advantage"), "already here")):
        r = cody.post("/practice/add/payer-rule/save", **{**RULES, "name": "Another (made up)", **change}); assert r.status_code == 400 and says in r.get_data(as_text=True), says

def test_one_batch_out_and_the_agency_is_as_it_was(a, cody):
    was, people_, crew = mark(a), rows(a, "select person_id from person where active order by 1"), team(a); top = last_batch(a) or 0
    assert send(cody, "patients", patients(5, "Umberfield")).status_code == 302; b = last_batch(a); assert mark(a) != was
    pid = rows(a, "select min(record_key) k from part where batch_id = %s and source = 'patients'", b)[0]["k"]
    assert cody.post("/practice/add/visits", **{**LINES["visits"], "patient": pid, "who": "EMP-001", "made_up": "yes"}).status_code == 302; v = last_batch(a)          # somebody worked with one of them since
    t = cody.text(f"/practice/batches/{b}"); assert "Take this batch out" in t and "touched since" in t
    r = cody.post(f"/practice/batches/{b}/out", why="Only trying it"); assert r.status_code == 302 and mark(a) == was          # the visit somebody added since goes with it
    assert rows(a, "select count(*) n from part where batch_id in (%s, %s)", b, v)[0]["n"] == 11 and "Taken out" in cody.text(f"/practice/batches/{b}") and "Only trying it" in cody.text(f"/practice/batches/{b}")          # nothing was deleted
    t = cody.text(f"/practice/batches/{v}"); assert f"With batch {b}" in t and "Take this batch out" not in t and f"With batch {b}" in cody.text("/practice/batches")          # its one visit was to somebody that batch brought in
    cody.post(f"/practice/batches/{v}/out", why="It's empty now"); assert team(a) == crew and rows(a, "select person_id from person where active order by 1") == people_
    n = rows(a, "select count(*) n from set_aside")[0]["n"]; assert "already taken out" in said(cody.post(f"/practice/batches/{b}/out", why="again")) and rows(a, "select count(*) n from set_aside")[0]["n"] == n
def visit_branch(s, pid): return rows(s, "select branch b from part where source = 'patients' and record_key = %s limit 1", pid)[0]["b"]
def said(r): from urllib.parse import unquote; return unquote(r.headers.get("Set-Cookie", ""))

def test_a_faxed_referral_is_a_batch_too_and_comes_back_out(a, cody, staff):
    from test_step3_desk import drop, practice
    was = mark(a); r = drop(staff("Intake nurse", "North"), practice()); assert r.status_code == 302; rid = r.headers["Location"].split("/")[-1]; pid = rid.removeprefix("RFL-")
    b = rows(a, "select batch_id b from part where source = 'patients' and record_key = %s order by part_id limit 1", pid)[0]["b"]; assert mark(a) != was and "By fax" in cody.text("/practice/batches") and "Take this batch out" in cody.text(f"/practice/batches/{b}") and cody.get(f"/patients/{pid}").status_code == 200
    assert cody.post(f"/practice/batches/{b}/out", why="Only trying the fax").status_code == 302 and mark(a) == was and cody.get(f"/patients/{pid}").status_code == 404 and rows(a, "select count(*) n from part where batch_id = %s", b)[0]["n"] > 1

@pytest.mark.parametrize("kind", ["staff", "visit-type", "payer-rule", "rule"])
def test_people_and_rules_come_back_out_too(a, cody, kind):
    was, folk = mark(a), rows(a, "select person_id from person where active order by 1")
    if kind == "staff": r = cody.post("/practice/add/staff", **{**LINES["staff"], "last": "Gonesoon", "made_up": "yes"})
    if kind == "visit-type": r = cody.post("/practice/add/visit-type/save", **{**TYPE, "name": "Doorstep visit"})
    if kind == "payer-rule": r = cody.post("/practice/add/payer-rule/save", **{**RULES, "name": "Fernvale Plan (made up)"})
    if kind == "rule":
        from psycopg.types.json import Jsonb
        with db.as_person(a, "CODY") as c: l = c.execute("select * from library where kind = 'payer rule' and item_id = 'PAY-2'").fetchone(); c.execute("select add_rule('payer rule', 'PAY-2', '2026-05-01', 'Approval is needed before the second visit, and it covers 2.', %s, 'Made-up contract', null, null, 'It changed')", (Jsonb({**l["data"], "first_block": 2}),)); r = None
    assert r is None or r.status_code == 302, re.sub("<[^>]+>", " ", r.get_data(as_text=True))[-1200:]
    b = last_batch(a); assert mark(a) != was; cody.post(f"/practice/batches/{b}/out", why="Only trying it"); assert mark(a) == was and rows(a, "select person_id from person where active order by 1") == folk

def test_a_rule_with_a_later_version_waits_for_that_one_to_come_out_first(a, cody):
    from psycopg.types.json import Jsonb
    cody.post("/practice/add/payer-rule/save", **{**RULES, "name": "Stackway Plan (made up)"}); b = last_batch(a); r = rows(a, "select * from library where batch_id = %s", b)[0]
    with db.as_person(a, "CODY") as c: c.execute("select add_rule('payer rule', %s, '2026-08-01', 'New words. 9 visits.', %s, 'Made-up contract', null, null, 'It changed')", (r["item_id"], Jsonb({**r["data"], "first_block": 9})))
    later = last_batch(a); assert later != b and "later version" in said(cody.post(f"/practice/batches/{b}/out", why="out")); assert rows(a, "select ends_on::text e from library where batch_id = %s", b)[0]["e"] == "2026-07-31"
    cody.post(f"/practice/batches/{later}/out", why="out"); assert rows(a, "select ends_on e from library where batch_id = %s", b)[0]["e"] is None; cody.post(f"/practice/batches/{b}/out", why="out"); assert rows(a, "select out_at from addition where batch_id = %s", b)[0]["out_at"]

def test_what_the_agency_came_with_and_ordinary_work_cant_be_taken_out(a, cody):
    first = rows(a, "select min(batch_id) b from batch where added_by = 'FAITH-LOADER'")[0]["b"]; pid = on_service(a); 
    with db.as_person(a, "CODY") as c: store.put(c, "contact", None, dict(reaches="Made-up neighbor"), pid, why="Added contact")          # the way every ordinary page saves
    work = rows(a, "select max(batch_id) b from batch")[0]["b"]
    for b in (first, work, 10 ** 7): assert "can't be taken out" in said(cody.post(f"/practice/batches/{b}/out", why="out")) and not rows(a, "select 1 from set_aside where visit = %s", f"batch {b}")
    cody.post("/practice/add/referral-offices", **{**LINES["referral-offices"], "name": "Reed Lane Clinic (made up)", "made_up": "yes"}); b = last_batch(a); assert "Say why" in said(cody.post(f"/practice/batches/{b}/out", why="  "))

def test_the_database_itself_keeps_everybody_else_from_adding_or_taking_out(a, cody):
    b = last_batch(a)
    for who in [r["person_id"] for r in rows(a, "select distinct on (role) person_id, role from person where kind = 'person' and role not in ('Founder', 'Administrator') and login is not null order by role, person_id")]:
        for sql, v in (("select take_out(%s, 'no')", (b,)), ("select add_person('EMP-999', 'X', 'RN', 'North')", ()), ("select add_item(1, 'visit type', 'X', 'X', '2026-01-01', 'X', '{}', 'X', null)", ()), ("select add_team(1, 'EMP-001', 'MU-0001')", ())):
            with pytest.raises(psycopg.errors.RaiseException), db.as_person(a, who) as c: c.execute(sql, v)
        assert not as_(a, who, "select 1 from addition") and not as_(a, who, "select 1 from record where source = 'expected-answer'")

def test_what_Cody_expects_stays_with_the_patient_and_FAITHs_engine_cant_read_it(a, cody):
    cody.post("/practice/add/patients", **{**ONE, "last": "Latecomer", "received_at": "2026-06-10T09:00"}); pid = rows(a, "select record_key k from part where batch_id = %s and source = 'patients'", last_batch(a))[0]["k"]; was = mark(a)
    assert cody.post("/practice/expected", patient=pid, kind="first_visit_late", should="catch", words="Nobody went for five days").status_code == 302 and cody.post("/practice/expected", patient=pid, kind="notice_late", should="quiet").status_code == 302
    assert rows(a, "select count(*) n from part where source = 'expected-answer' and patient_id = %s", pid)[0]["n"] == 2 and not as_(a, "FAITH-ENGINE", "select 1 from part where source = 'expected-answer'") and mark(a) == was
    t = cody.text("/practice/expected"); assert "Nobody went for five days" in t and "Latecomer" in t and "Stayed quiet" in t
    cody.post("/practice/expected", patient="MU-0117", kind="notice_late", should="catch"); assert not rows(a, "select 1 from part where source = 'expected-answer' and patient_id = 'MU-0117'")          # the first 1,000 have a key, and it isn't here

def test_the_score_on_his_patients_is_counted_by_itself():
    got = adding.score([("A", "x", "catch"), ("A", "y", "catch"), ("B", "x", "quiet"), ("B", "y", "quiet")], {"x": {"A", "B", "MU-0001"}, "z": {"A", "MU-0002"}}); assert (got["caught"], got["missed"], got["quiet"], got["loud"], got["more"]) == (1, 1, 1, 1, [("A", "z")])

def test_the_flags_before_and_after_a_day_that_moved_cant_be_compared():
    x = dict(at="2026-06-16T10:30", kinds={"a": [2, "11"]}); assert adding.compared(x, dict(x)) == {} and adding.compared(x, dict(x, at="2026-06-17T10:30")) is None and adding.compared(x, dict(x, kinds={"a": [2, "12"], "b": [1, "9"]})) == {"a": [2, 2], "b": [0, 1]}

def test_which_checks_to_run_again_and_what_they_said_last(a, cody):
    for kind in [*adding.SHEETS, "visit-type", "payer-rule", "rule", "packet"]: assert adding.run_again(kind), kind
    import os; here = os.path.dirname(__file__); assert all(os.path.exists(os.path.join(here, w["file"])) for k in [*adding.SHEETS, "visit-type", "payer-rule", "rule", "packet"] for w in adding.run_again(k))
    assert any(w["last"] for w in adding.run_again("payer-rule")) and not any(w["last"] for w in adding.run_again("staff") if not w["scored"])

def test_every_page_opens_for_the_two_who_add_and_for_nobody_else(a, cody, staff):
    pages = ["/practice/add", "/practice/batches", f"/practice/batches/{last_batch(a)}", "/practice/add/visit-type", "/practice/add/payer-rule", *[f"/practice/add/{x}" for x in adding.SHEETS], *[f"/practice/add/{x}/template.csv" for x in adding.SHEETS]]
    for r in rows(a, "select distinct role from person where kind = 'person' and login is not null order by 1"):
        p = cody if r["role"] == "Founder" else staff(r["role"]); ok = r["role"] in ("Founder", "Administrator")
        for u in pages: assert p.get(u).status_code == (200 if ok else 403), (r["role"], u)
        assert p.get("/practice/expected").status_code == (200 if r["role"] == "Founder" else 403), r["role"]
        if not ok: assert p.post("/practice/add/patients", **ONE).status_code == 403 and p.post(f"/practice/batches/{last_batch(a)}/out", why="x").status_code == 403
    assert cody.get("/practice/add/nothing").status_code == 404 and cody.get("/practice/batches/99999999").status_code == 404
