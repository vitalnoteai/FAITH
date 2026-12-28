"""HH-727's last part: a second packet in another office's style comes in by fax, and one from a number nobody listed is turned away unread.

The number is a stand-in on the practice agency's page, because a real one costs money. Cody hasn't faxed a packet of their own yet. This one was made up here."""
import io, json
import pytest
from conftest import A, Person
from faith import db, intake, settings
import test_step3_desk as D

LISTED, STRANGER, LAST = "555-0186", "555-0199", "Tidemark"
NEW = [x.replace("HOLLOWELL, Marguerite", f"{LAST.upper()}, Odessa").replace("July 9, 1941", "April 11, 1939").replace("Marguerite Hollowell", f"Odessa {LAST}").replace("07/09/1941", "04/11/1939").replace("Dale Hollowell", f"Dale {LAST}").replace("MADEUP90002", "MADEUP90077").replace("555-0188", "555-0177") for x in D.OTHER]

@pytest.fixture(scope="module")
def s(): return settings.load(A)
@pytest.fixture(scope="module")
def cody_(s): p = Person(s, "cody", s["founder_password"]); D.clock(p, "2026-06-02", "13:05"); return p
def fax(p, data, number): r = p.c.post("/practice/fax", data={"csrf": p.csrf, "from": number, "packet": (io.BytesIO(data), "packet.pdf")}, content_type="multipart/form-data"); return D.said(r), r
def count(s): return D.count(s, "select count(*) n from part")
def held(s):
    with db.as_person(s, "FAITH-ENGINE") as c: return c.execute("select practice() p").fetchone()["p"]

def test_a_fax_from_a_number_nobody_listed_is_deleted_without_being_opened(s, cody_, monkeypatch):
    n = count(s); opened = []; real = intake.take_in; monkeypatch.setattr(intake, "take_in", lambda *a, **k: opened.append(1) or real(*a, **k)); words, _ = fax(cody_, D.pdf(NEW), STRANGER)
    assert STRANGER in words and "isn't on the list, so it was deleted unread" in words and not opened and count(s) == n
    t = D.text(cody_.get("/practice")); assert "Turned away" in t and f"A fax from {STRANGER}" in t and LAST not in t
    with db.connect(s, "owner") as c: log = c.execute("select what, detail from log order by log_id desc limit 12").fetchall()
    l = next(r for r in log if r["what"] == "Turned a fax away"); assert l["detail"]["came_from"] == "0199" and LAST not in json.dumps([r["detail"] for r in log])          # nothing in the file was kept anywhere

def test_a_listed_number_brings_a_packet_to_the_right_desk_and_only_once(s, cody_):
    r = cody_.post("/practice/fax-list", number=LISTED); assert "may fax this number now" in D.said(r); words, sent = fax(cody_, D.pdf(NEW), LISTED); assert f"{LAST}" in words and "referral desk as MU-" in words, words
    pid = words.split(" as ")[1].strip("."); ref, p = D.one(s, "referrals", f"RFL-{pid}"), D.one(s, "patients", pid); assert p["last"] == LAST and p["birth_date"] == "1939-04-11" and ref["branch"] == p["branch"] and ref["patient_id"] == pid
    desk = Person(s, next(x["login"] for x in D_rows(s, "select login from person where role = 'Intake nurse' and branch = %s", ref["branch"])), s["staff_password"]); t = D.text(desk.get(f"/operations/referrals/RFL-{pid}")); assert LAST in t and "By fax" in t and "left lower leg" in t
    other = Person(s, next(x["login"] for x in D_rows(s, "select login from person where role = 'Intake nurse' and branch <> %s order by login", ref["branch"])), s["staff_password"]); assert other.get(f"/operations/referrals/RFL-{pid}").status_code in (403, 404)
    n = count(s); again, duplicate = fax(cody_, D.pdf(NEW), LISTED); assert "already here" in again and count(s) == n
    assert sent.location == duplicate.location == f"/practice?patient={pid}"
    page = cody_.text(sent.location)
    assert "Follow one patient" in page and f'href="/operations/referrals/RFL-{pid}"' in page
    assert f'href="/patients/{pid}/needs"' in page and f'href="/revenue/claims/{pid}' not in page
def D_rows(s, sql, *v):
    with db.connect(s, "owner") as c: return c.execute(sql, v).fetchall()

def test_a_page_that_doesnt_say_made_up_stops_the_whole_fax(s, cody_):
    n = count(s); words, _ = fax(cody_, D.pdf([NEW[0].replace("Odessa", "Zephyrine"), NEW[1].replace(D.MARK, "Page 2")]), LISTED); assert "1 of 2 pages doesn't" in words and count(s) == n; assert "Zephyrine" not in D.text(cody_.get("/practice"))
    assert "isn't a whole fax number" in D.said(cody_.post("/practice/fax-list", number="12")) and "Say which number" in fax(cody_, D.pdf(NEW), "")[0]
    assert "is off the list" in D.said(cody_.post("/practice/fax-list", number=LISTED)) and "deleted unread" in fax(cody_, D.pdf(NEW), LISTED)[0]

def test_nobody_but_cody_can_reach_the_practice_fax(s):
    p = Person(s, "emp-093", s["staff_password"]); assert p.get("/practice").status_code in (403, 404); n = count(s); r = fax(p, D.pdf(NEW), LISTED)[1]; assert r.status_code in (403, 404) and count(s) == n
