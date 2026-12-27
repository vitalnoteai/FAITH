"""The pieces Cody needs to work a patient by hand (HH-727): his place in the practice agency, and what each new page lets each job do.
The long story of one patient is in test_step11_packet.py. These are the rules under it, one at a time."""
import html, re
from urllib.parse import unquote
import pytest
from conftest import Person
from faith import db, engine, store
from test_step3_desk import text
from test_step11_adding import LINES, TYPE, as_, last_batch, mark, patients, rows, send, team

def said(r): return unquote(r.headers.get("Set-Cookie", ""))
def by(a, pid): return Person(a, rows(a, "select login from person where person_id = %s", pid)[0]["login"], a["staff_password"])
def clock(a): return rows(a, "select now_at from agency_clock")[0]["now_at"]
def working(a): return rows(a, "select person_id, role, branch from person where active order by 1")

def test_going_back_to_a_saved_place_puts_everything_where_it_was(a, cody):
    """Records, rules, batches and people. Each one is changed after the place is saved, and one batch from before it is taken out."""
    from psycopg.types.json import Jsonb
    assert send(cody, "patients", patients(2, "Earlybird")).status_code == 302; early = last_batch(a); was, crew, folk, t0 = mark(a), team(a), working(a), clock(a)
    assert "Give the place a name" in said(cody.post("/place", name="  ")); assert "Saved as Before the storm" in said(cody.post("/place", name="Before the storm")); n = rows(a, "select max(place_id) n from place")[0]["n"]; assert "Before the storm" in cody.text("/more")
    assert send(cody, "patients", patients(3, "Latecomer")).status_code == 302; late = last_batch(a); assert cody.post("/practice/add/staff", **{**LINES["staff"], "last": "Stormborn", "made_up": "yes"}).status_code == 302; assert cody.post("/practice/add/visit-type/save", **{**TYPE, "name": "Storm check"}).status_code == 302
    with db.as_person(a, "CODY") as c: l = c.execute("select * from library where kind = 'payer rule' and item_id = 'PAY-2'").fetchone(); c.execute("select add_rule('payer rule', 'PAY-2', '2026-05-01', 'Approval is needed before the second visit, and it covers 2.', %s, 'Made-up contract', null, null, 'It changed')", (Jsonb({**l["data"], "first_block": 2}),))
    assert cody.post(f"/practice/batches/{early}/out", why="Only trying it").status_code == 302; cody.post("/clock", day="2026-06-20", time="12:00"); assert mark(a) != was and working(a) != folk
    r = cody.post(f"/place/{n}/back"); assert r.status_code == 302 and "set aside" in said(r); assert clock(a) == t0 and mark(a) == was and team(a) == crew and working(a) == folk
    assert "Take this batch out" in cody.text(f"/practice/batches/{early}") and "went back to a place saved before it" in text(cody.get(f"/practice/batches/{late}")) and "Storm check" not in cody.text("/practice/add/visits"); assert rows(a, "select count(*) n from part where batch_id = %s", late)[0]["n"] >= 6          # nothing was deleted
    again = rows(a, "select count(*) n from set_aside")[0]["n"]; cody.post(f"/place/{n}/back"); assert mark(a) == was and rows(a, "select count(*) n from set_aside")[0]["n"] == again

def test_a_second_place_later_than_the_first_still_opens(a, cody):
    """Going back to the early place and then on to the later one brings the later work back, because it was only set aside."""
    cody.post("/place", name="First"); one = rows(a, "select max(place_id) n from place")[0]["n"]; assert send(cody, "patients", patients(1, "Betwixt")).status_code == 302; b = last_batch(a); then = mark(a); cody.post("/place", name="Second"); two = one + 1
    cody.post(f"/place/{one}/back"); assert mark(a) != then and not as_(a, "CODY", "select 1 from record where source = 'patients' and starts_with(body->>'last', 'Betwixt')"); cody.post(f"/place/{two}/back"); assert mark(a) == then and "Take this batch out" in cody.text(f"/practice/batches/{b}")

def test_only_cody_saves_or_goes_back(a, cody, staff):
    n = rows(a, "select max(place_id) n from place")[0]["n"]
    for role in ("Administrator", "Director of nursing", "RN"):
        p = staff(role); assert "Your place" not in p.text("/more") and p.post("/place", name="Mine").status_code == 403 and p.post(f"/place/{n}/back").status_code == 403
        for sql in ("select save_place('x')", f"select go_to_place({n})", "select back_to('{}')"):
            with pytest.raises(Exception), db.as_person(a, p.row["person_id"]) as c: c.execute(sql)
    assert rows(a, "select max(place_id) n from place")[0]["n"] == n and cody.post("/place/999999/back").status_code == 404

def test_a_clinician_who_wrote_the_last_visit_up_another_way_says_so_and_the_line_closes(a, cody):
    """Therapy's ordered weeks ended, nursing went on, and nobody made a discharge visit. The therapist picks what happened."""
    engine.ensure(a); r = rows(a, "select patient_id p, record_key k, body b from worked_out where source = 'clock' and record_key like '%%:discipline-discharge:%%' and body->>'state' = 'overdue' and jsonb_array_length(body->'choices') = 3 and (select p.role from person p where p.person_id = body->>'owner') in ('RN', 'PT', 'OT', 'ST') order by 2 limit 1")[0]; b = r["b"]; who = by(a, b["owner"])          # an assistant can't settle it
    home = f"/patients/{r['p']}/needs"; h = who.text(home + "?line=" + r["k"].split(":", 1)[1]); m = re.search(r'name="call" value="([^"]+)"', h)
    if not m:          # the list opens on its first line, so pick ours the way a person does
        for u in dict.fromkeys(html.unescape(x) for x in re.findall(r'href="([^"]*/needs\?[^"]*line=[^"]+)"', h)):
            h = who.text(u)
            if m := re.search(r'name="call" value="([^"]+)"', h): break
    assert m and 'value="It was written up without a last visit"' in h, text(who.get(home))[:1500]
    assert "Pick one of the choices" in said(who.post(f"/patients/{r['p']}/close-call", call=html.unescape(m[1]), name=b["name"], choice="Something else"))
    x = who.post(f"/patients/{r['p']}/close-call", call=html.unescape(m[1]), name=b["name"], choice="It was written up without a last visit", why="It's in my last note"); assert x.status_code == 302, said(x); engine.ensure(a)
    now = rows(a, "select body b from worked_out where source = 'clock' and record_key = %s", r["k"])[0]["b"]; assert now["state"] == "closed" and now["pick"] == "It was written up without a last visit" and "Decided: it was written up without a last visit" in now["why"]

def test_a_claim_sent_from_FAITH_counts_as_money_on_its_way(a, cody, staff):
    f = staff("Finance lead"); cody.post("/clock", day="2026-06-16", time="10:30"); n = lambda: int(re.search(r"Claims sent and not paid ([\d,]+) claims", text(f.get("/leadership/forecast")))[1].replace(",", "")); was = n()
    c_ = as_(a, "CODY", "select record_key k, patient_id p from record where source = 'claims' and body->>'status' = 'On hold' and body->>'sent' is null and (body->>'expected_cents')::int > 0 order by 1 limit 1")[0]
    with db.as_person(a, "FAITH-ENGINE") as c: store.put(c, "claim-work", store.new_key("step"), dict(claim_id=c_["k"], step="sent", by="EMP-122", name="Ursula Larkspurry", at="2026-06-16T10:00:00"), c_["p"], why="A test")
    assert n() == was + 1

# What each page is for, who opens it, and who doesn't
PAGES = {"WOR": ("/patients/{p}/orders/write", ("RN", "Patient care manager"), ("Scheduler", "Biller", "AIDE")), "WKS": ("/patients/{p}/weeks", ("Scheduler", "Patient care manager"), ("Biller", "AIDE")),
         "SPL": ("/operations/supplies", ("Supply clerk", "RN", "AIDE"), ("Biller", "Coder")), "MCR": ("/revenue/medicare", ("Biller", "Patient care manager"), ("Scheduler", "AIDE")), "CLM": ("/revenue/claims", ("Biller", "Billing lead"), ("Scheduler", "RN"))}
@pytest.mark.parametrize("sid", list(PAGES))
def test_each_page_opens_for_the_jobs_that_need_it_and_for_nobody_else(a, cody, staff, sid):
    url, yes, no = PAGES[sid]; pid = next(x["p"] for x in rows(a, "select patient_id p from care_team where staff_id = (select min(person_id) from person where role = 'RN') order by 1") if as_(a, "FAITH-ENGINE", "select 1 from worked_out where source = 'patient-day' and patient_id = %s and body->>'status' = 'On service'", x["p"]))
    for role in yes: assert staff(role, None if role in ("Biller", "Billing lead", "Supply clerk") else "North" if role not in ("RN", "AIDE") else None).get(url.format(p=pid)).status_code == 200, role
    for role in no: assert staff(role).get(url.format(p=pid)).status_code in (403, 404), role
