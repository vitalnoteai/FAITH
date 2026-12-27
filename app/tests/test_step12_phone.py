"""HH-718 on a phone. A phone that was in a trial forgets it once the trial is cleared, and nothing else on it is ever touched: not the new agency's work, not another agency's.

Every test keeps one browser open while the office behind it changes, because that's how the second reviewer lost a nurse's note four different ways. The browser's side is states/trial_phone.cjs."""
import json, os, re, socket, subprocess, sys, time
import pytest
from werkzeug.security import generate_password_hash
from conftest import Person, turn
from faith import cli, db, setup, settings, web

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FIRST, SECOND = [f"phn{os.getpid() % 10000}{x}" for x in "ab"]; NAMES = {FIRST: "Quillfeather Home Health", SECOND: "Marrowstone Home Health"}; NOTE = "Wound on her left heel is open again, 3 cm."
def a_port():
    with socket.socket() as x: x.bind(("127.0.0.1", 0)); return x.getsockname()[1]
class Office:
    """Whichever agency answers at one address right now."""
    def __init__(s): s.port, s.p = a_port(), None
    def up(s, slug):
        s.down(); s.p = subprocess.Popen([sys.executable, "-m", "faith.serve"], cwd=APP, env=dict(os.environ, FAITH_AGENCY=slug, PORT=str(s.port), FAITH_HTTP="1"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(200):
            try: socket.create_connection(("127.0.0.1", s.port), 1).close(); return
            except OSError: assert s.p.poll() is None, "it didn't start"; time.sleep(.1)
    def down(s):
        if s.p: s.p.terminate(); s.p.wait(20); s.p = None
def trial(slug):
    """A new copy with Ruth in it, on the morning of one of her nurse's visits."""
    if os.path.exists(settings.path(slug)): cli.drop(slug)
    with turn(): setup.open_(slug, NAMES[slug], ["North: Brayford"]); setup.try_(slug)
    s = settings.load(slug)
    with db.connect(s, "owner") as c: c.execute("update agency_clock set now_at = (select min(body->>'date') from record where source = 'visits' and patient_id = 'MU-0001' and body->>'staff_id' = 'EMP-001')::date + time '07:30'")
    return ["emp-001", s["staff_password"]]
def at_work(slug):
    """The agency's own first plan, office, doctor, nurse, patient and visit, from the founder's own screens. The nurse gets EMP-001 and the patient MU-0001, the numbers Dana and Ruth had."""
    s = settings.load(slug); b = Person(s, "cody", s["founder_password"])
    def add(what, **f): r = b.post("/practice/add/" + what, made_up="yes", **f); assert r.status_code == 302, (what, r.get_data(as_text=True)[-600:])
    with db.connect(s, "owner") as c: today = c.execute("select now_at::date d from agency_clock").fetchone()["d"].isoformat()
    add("payers", name="Larkspur Medicare", kind="Medicare", network="Any"); add("referral-offices", name="Larkfield Clinic", kind="Clinic", branch="North", contact="Hana Pell", route="Fax"); add("practitioners", name="Ione Tarrow", title="MD", office="REF-01", signs_through="Fax", usual_days_to_sign="3")
    add("staff", first="Nora", last="Ashbridge", job="RN", branch="North", hired="2020-01-05", employment="Full time", languages="English", territory="Brayford", skills="wound care", phone="555-0111")
    add("patients", first="Odell", last="Farnham", birth_date="1948-03-09", sex="F", address="12 Ferry Bend, Brayford", phone="555-0134", language="English", payer="PAY-1", member_number="MADEUP00001", branch="North", lives="alone", helper="Daughter", allergies="None known", office="REF-01", reason="heart failure", disciplines="SN PT", ordering_doctor="DOC-001")
    assert b.post("/admin/people/EMP-001/card", kind="Registered nurse license", number="MADEUP-1", expires="2028-01-31", looked="The state's own lookup").status_code == 302; add("visits", patient="MU-0001", visit_type="SOC", who="EMP-001", date=today, status="scheduled")
    with db.connect(s, "owner") as c: c.execute("update person set login = 'nora', password_hash = %s where person_id = 'EMP-001'", (generate_password_hash("made-up-pass-1"),)); v = c.execute("select record_key from part where source = 'visits'").fetchall(); assert len(v) == 1; return dict(nora=["nora", "made-up-pass-1"], visit=v[0]["record_key"])
def wipe(slug):
    with turn(): setup.clear(slug, NAMES[slug])
def clear(office, slug): office.down(); wipe(slug); more = at_work(slug); office.up(slug); return more
def sent(slug):
    with db.connect(settings.load(slug), "owner") as c: return [r["t"] for r in c.execute("select body->>'words' t from part where source = 'visit-entry' order by part_id").fetchall()]
def phone(tmp, office, step, cues, script="trial_phone", **f):
    """Runs one step in a browser, and does the office's part each time the phone gives its cue."""
    p = subprocess.Popen(["node", os.path.join(APP, "tests", "states", script + ".cjs"), json.dumps(dict(f, step=step, port=office.port, phone=str(tmp / step)))], env=dict(os.environ, NODE_PATH=subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()), stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        for l in p.stdout:
            x = json.loads(l)
            if x["cue"] == "done": print(json.dumps(x)); assert "stopped" not in x and not x["errors"], x; return x
            p.stdin.write(json.dumps(cues[x["cue"]]() or {}) + "\n"); p.stdin.flush()
        raise AssertionError("the browser went away")
    finally: p.kill(); p.wait()

@pytest.fixture
def office():
    o = Office(); yield o; o.down()
@pytest.fixture(scope="module", autouse=True)
def after():
    yield
    for x in (FIRST, SECOND):
        if os.path.exists(settings.path(x)): cli.drop(x)
RUTH = re.compile("Ruth|Ellingsworth")

def test_a_phone_from_the_trial_forgets_it(office, tmp_path):
    login = trial(FIRST); was = settings.load(FIRST)["copy"]; office.up(FIRST); x = phone(tmp_path, office, "forgets", dict(clear=lambda: clear(office, FIRST)), trial=login)
    assert RUTH.search(x["sees"]) and RUTH.search(x["dark"]) and not RUTH.search(x["says"] + x["again"] + x["hire"]) and x["kept"] == dict(drawers=[], whose=None, owners=[]) and "Everything the trial kept here is gone" in x["says"] and "Nora Ashbridge" in x["hire"]
    c = web.make(FIRST).test_client(); now = settings.load(FIRST)["copy"]; assert c.get("/field/api/copy?was=" + was).get_json() == {"cleared": True} and all(c.get("/field/api/copy?was=" + w).get_json() == {"cleared": False} for w in ("", now, "x" * 5000))

def test_a_tab_left_open_from_the_trial_cant_touch_the_new_nurses_note(office, tmp_path):
    login = trial(FIRST); office.up(FIRST); x = phone(tmp_path, office, "tabs", dict(clear=lambda: clear(office, FIRST)), trial=login); mine = [f"faith|{settings.load(FIRST)['copy']}|EMP-001"]
    assert json.loads(x["told"]) == {"cleared": True} and not RUTH.search(x["awake"]) and "still here" not in x["awake"] and x["kept"]["drawers"] == [] and x["wrote"] == [NOTE]
    assert "Nora Ashbridge" in x["slow"] and x["after"] == dict(drawers=mine, whose="Nora Ashbridge", owners=["Nora Ashbridge"]) and x["still"] == [NOTE] and x["sent"]["link"] == "online" and x["left"] == [] and sent(FIRST) == [NOTE]

def test_an_answer_that_got_lost_is_asked_for_again_and_the_trials_page_gets_nothing(office, tmp_path):
    login = trial(FIRST); old = settings.load(FIRST)["copy"]; office.up(FIRST); x = phone(tmp_path, office, "lost", dict(clear=lambda: clear(office, FIRST)), trial=login); new = settings.load(FIRST)["copy"]
    assert x["practice"] == x["stays"] == ["A practice note about Ruth Ellingsworth"] and x["open"]["link"] == "someone" and "answers at this address now" in x["open"]["why"] and x["refused"] == [409, 409, 200]
    assert x["both"]["drawers"] == sorted([f"faith|{old}|EMP-001", f"faith|{new}|EMP-001"]) and x["kept"] == dict(drawers=[f"faith|{new}|EMP-001"], whose="Nora Ashbridge", owners=["Nora Ashbridge"]) and "Dana Greyling" in x["asks"] and "1 thing" in x["asks"] and "Nora Ashbridge" in x["later"] and "Nora Ashbridge" in x["other"] and x["left"] == [] and sent(FIRST) == [NOTE]

def test_clearing_one_agencys_trial_leaves_another_agencys_nurse_her_note(office, tmp_path):
    if os.path.exists(settings.path(FIRST)): cli.drop(FIRST)
    with turn(): setup.open_(FIRST, NAMES[FIRST], ["North: Brayford"])
    w = at_work(FIRST); office.up(FIRST)
    def second(): office.down(); l = trial(SECOND); office.up(SECOND); return dict(trial=l)
    x = phone(tmp_path, office, "shared", {"second": second, "clear second": lambda: (office.down(), wipe(SECOND), office.up(SECOND)) and None, "first": lambda: office.up(FIRST)}, nora=w["nora"], visit=w["visit"])
    assert len(x["two"]["drawers"]) == 2 and x["two"]["whose"] == "Dana Greyling" and "Nora Ashbridge hasn't sent yet" in x["says"] and x["kept"] == dict(drawers=[f"faith|{settings.load(FIRST)['copy']}|EMP-001"], whose="Nora Ashbridge", owners=["Nora Ashbridge"]) and x["back"]["link"] == "online" and x["left"] == [] and sent(FIRST) == [NOTE] and sent(SECOND) == []

def test_a_second_code_cant_shut_out_the_first_and_a_tab_that_wont_let_go_is_said_out_loud(office, tmp_path):
    login = trial(FIRST); office.up(FIRST); x = phone(tmp_path, office, "codes", dict(clear=lambda: clear(office, FIRST)), trial=login)
    assert x["same"] and "Close your other FAITH tabs" in x["holds"] and "is gone" not in x["holds"] and x["kept"]["drawers"] == [] and "Close your other" not in x["then"]

def test_a_visit_left_open_at_a_desk_gets_nothing_from_the_new_agency(office, tmp_path):
    login = trial(FIRST); office.up(FIRST); x = phone(tmp_path, office, "desk", dict(clear=lambda: clear(office, FIRST)), trial=login)
    assert x["before"] == x["desk"]["visits"] and len(x["before"]) == 1 and x["desk"]["link"] == "someone" and "This visit can't open" not in x["shows"] and sent(FIRST) == []
