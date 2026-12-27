"""HH-717: Ruth, from two weeks before anyone knew her to the day her page can close, with no hands on the database.

Only the clock moves. Each step in specs/21 is looked for on its own day, on the screen of the person who'd see it. Her record is the one in the made-up
agency. In three places it doesn't follow the walk-through, and the tests here say what the record shows. Step 5's tests act out the walk-through's own day 21."""
import re
import pytest
from conftest import A, Person
from faith import db, settings
import test_step3_desk as D

PID, RID, E1 = "MU-0001", "RFL-MU-0001", "MU-0001-E1"
REP, INTAKE, DANA, LEADER, BILLER, BOSS = "EMP-130", "EMP-093", "EMP-001", "EMP-091", "EMP-122", "EMP-080"

@pytest.fixture(scope="module")
def ruth():
    """Every page the tests read, opened on its day by the person named. Nobody presses anything but the clock."""
    s = settings.load(A); boss = Person(s, "cody", s["founder_password"]); in_, seen = {}, {}
    def ask(q, *v):
        with db.connect(s, "owner") as c: return c.execute(q, v).fetchall()
    def look(when, who, url, name):
        if seen.get("clock") != when: D.clock(boss, *when.split()); seen["clock"] = when
        if who not in in_: in_[who] = Person(s, ask("select login from person where person_id = %s", who)[0]["login"], s["staff_password"])
        r = in_[who].get(url); h = r.get_data(as_text=True); m = re.search(r"<main.*?</main>", h, re.S); seen[name] = (r.status_code, D.text(m[0] if m else h))
    def lines(name): boss.get("/more"); seen[name] = {b["b"]["what"]: b["b"] for b in ask("select body b from worked_out where source = 'need-line' and patient_id = %s", PID)}
    before = ask("select count(*) n from part where patient_id = %s", PID)[0]["n"]
    look("2026-04-20 10:00", REP, "/partners/REF-01", "partner"); look("2026-04-20 10:00", DANA, f"/patients/{PID}", "nobody knows her"); look("2026-04-20 10:00", INTAKE, f"/operations/referrals/{RID}", "no referral")
    look("2026-05-04 16:30", INTAKE, f"/operations/referrals/{RID}", "the packet"); look("2026-05-04 16:30", REP, "/partners/openings", "openings"); lines("the first day")
    look("2026-05-05 10:00", INTAKE, f"/operations/referrals/{RID}", "the answers"); look("2026-05-05 14:00", LEADER, f"/patients/{PID}", "started"); lines("day 1")
    look("2026-05-06 08:00", LEADER, f"/patients/{PID}/function?measure=score", "first score")
    look("2026-05-13 08:00", LEADER, f"/patients/{PID}/needs", "day 9"); lines("signed")
    look("2026-05-16 12:00", DANA, f"/patients/{PID}/timeline", "before the scan"); look("2026-05-16 17:00", DANA, f"/patients/{PID}/timeline", "the scan")
    look("2026-05-25 09:30", DANA, f"/patients/{PID}/needs", "day 21"); look("2026-05-25 09:30", LEADER, f"/patients/{PID}/function?measure=help", "help"); lines("day 21 lines")
    look("2026-06-03 17:00", LEADER, f"/patients/{PID}/needs", "day 30"); lines("day 30 lines"); look("2026-06-04 09:00", BILLER, f"/revenue/claims/{PID}-C01", "the claim")
    look("2026-06-18 16:00", LEADER, f"/episodes/{E1}/transition", "the notice"); look("2026-06-22 09:00", LEADER, f"/patients/{PID}/function?measure=score", "last score"); look("2026-06-22 09:00", LEADER, f"/episodes/{E1}/transition", "day 49"); lines("day 49 lines")
    look("2026-07-11 09:00", LEADER, f"/episodes/{E1}/transition", "day 68"); look("2026-07-22 12:00", LEADER, f"/episodes/{E1}/transition", "day 79"); look("2026-07-23 09:00", LEADER, f"/episodes/{E1}/transition", "after"); look("2026-07-23 09:00", BOSS, "/leadership/overview", "the leader")
    assert ask("select count(*) n from part where patient_id = %s", PID)[0]["n"] == before          # no hands: nothing about her was written by anyone
    return seen

def alone():
    """A new agency's copy has nobody but her, so no office has a history yet (step 12)."""
    with db.connect(settings.load(A), "owner") as c: return c.execute("select count(distinct patient_id) n from part").fetchone()["n"] == 1

def test_faith_knows_nothing_about_her_before_the_referral(ruth):
    assert ruth["nobody knows her"][0] == ruth["no referral"][0] == 404; code, t = ruth["partner"]; assert code == 200 and "Hathermoor Hospital" in t and ("Could you send one medicine list" in t or alone()) and "Really open this week" in t and "One thing to ask for" in t and "Ruth" not in t and "Ellingsworth" not in t

def test_the_packet_opens_three_items_and_therapy_is_tight(ruth):
    t = ruth["the packet"][1]; assert "7 documents, 34 pages" in t and "5 of 10 met" in t and len(re.findall(r"(?<!\w)Not met", t.split("Ten checks")[1])) == 3
    for x in ("Face-to-face visit Holds the claim, not the visit Not met", "The order Holds the claim, not the visit Not met", "Medicines A nurse, now Not met"): assert x in t, x
    assert "The hospital's list has apixaban 2.5 mg twice a day and the office's doesn't" in t; o = ruth["openings"][1]; assert "Nurse 17" in o and "Physical therapist 1" in o; assert "First visit" in ruth["the first day"]

def test_the_answers_close_them_the_next_day_and_dana_starts_on_time(ruth):
    t = ruth["the answers"][1]; assert "9 of 10 met" in t and "First visit Dana Greyling, RN · May 5, 2026" in t; t = ruth["started"][1]; assert "Day 1" in t and "On service" in t
    l = ruth["day 1"]; assert l["First visit"]["state"] == "done"; n = l["Medicare's notice that care started"]; assert n["by_when"]["at"][:10] == "2026-05-10" and n["state"] == "open" and n["from_whom"]["name"] == "Ursula Larkspurry"
    t = ruth["first score"][1]; assert "Total, of 60 34" in t and "45.2" in t and "FAITH can't check it" in t          # the chart's own number, and the page says so

def test_the_plan_is_signed_on_day_8_and_closes(ruth):
    b = next(b for w, b in ruth["signed"].items() if w.startswith("Signature on the plan of care")); assert b["state"] == "done" and "May 12" in ruth["day 9"][1]; assert ruth["signed"]["Medicare's notice that care started"]["state"] == "done"

def test_day_12s_scan_shows_only_once_the_result_is_in_the_chart(ruth):
    assert "Ultrasound" not in ruth["before the scan"][1] and "Ultrasound of the right leg" in ruth["the scan"][1] and "No clot" in ruth["the scan"][1]

def test_day_21_shows_the_help_she_gets_and_whats_left_on_the_therapy_order(ruth):
    t = ruth["day 21"][1]; assert "Day 21" in t and "Physical therapy has 9 of 14 visits left on the order" in t and "Helped by hand with the toilet" in ruth["help"][1]
    assert not [w for w in ruth["day 21 lines"] if w.startswith("Settle how much help")]          # in her record nobody wrote that she manages alone, so there's nothing to settle. In the walk-through somebody did

def test_day_30_waits_on_one_signature_and_then_the_claim_waits_on_a_person(ruth):
    b = next(b for w, b in ruth["day 30 lines"].items() if w == "Order for more physical therapy visits"); assert b["whats_in_the_way"] == "Waiting on a signature" and b["state"] == "open"
    t = ruth["the claim"][1]; assert "Every check is met. Nothing goes until somebody looks at it and says yes" in t and "Yes from Nobody yet" in t and "21 visits, every note signed" in t

def test_day_48_ends_with_the_notice_in_time_and_49_of_60(ruth):
    assert "Signed Jun 18, 3 days before Verified" in ruth["the notice"][1] and "The plan is to end care Jun 21, day 48" in ruth["the notice"][1]; t = ruth["last score"][1]; assert re.search(r"Total, of 60 34 49", t) and "45.2" in t, t[:900]

def test_days_49_to_79_each_thing_stays_open_until_it_closes(ruth):
    t = ruth["day 49"][1]; assert "Day 1 of 31" in t and "5 things" in t and all(x in t for x in ("Summary to the doctor", "The call after discharge", "The 31 days", "Claim for May 5 to Jun 3", "Claim for Jun 4 to Jun 21")); assert {"The call after discharge", "Discharge summary to the doctor", "Send to Medicare: discharge"} <= {w for w, b in ruth["day 49 lines"].items() if b["state"] != "done"}
    t = ruth["day 68"][1]; assert "Day 20 of 31" in t and "1 thing" in t and "Summary to the doctor Sent Jun 24" in t; t = ruth["day 79"][1]; assert "Day 31 of 31" in t and "1 thing" in t and "Ready to close" not in t; t = ruth["after"][1]; assert "Ready to close" in t and "0 things" in t and "Still home on day 31 Written down Yes" in t

def test_a_leader_sees_no_story_about_her(ruth):
    code, t = ruth["the leader"]; assert code == 200 and "Ruth" not in t and "Ellingsworth" not in t and PID not in t and "Every number opens to the visits or the patients that make it" in t
