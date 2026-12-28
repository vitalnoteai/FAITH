"""HH-642, 643, 644, 721 and 435: the phone app itself, in a real browser, with an office that goes away and comes back.
# parallel: 3
The office here is a real running copy. It's stopped, and the browsers are killed where they stand, to see what's left."""
import json, os, shutil, socket, subprocess, sys, tempfile
import pytest
sys.path.insert(0, os.path.dirname(__file__))
from device import GOOD
from faith import db, field

HERE = os.path.dirname(os.path.abspath(__file__)); DAY = os.environ.get("FAITH_DAY", "2026-06-15"); DESIGN = os.path.join(HERE, "..", "..", "docs", "design", "faith", "1.1-clinician", "boards")
def rows(a, sql, *v):
    with db.connect(a, "owner") as c: return c.execute(sql, v).fetchall()
def kept(a, source):
    """Every record of one kind as the agency has it now. What the made-up agency would have done on a visit is set aside once a person makes that visit here."""
    return {x["id"]: x["b"] for x in rows(a, "select record_key id, merged(body order by known_at, part_id) b from part where source = %s and part_id not in (select part_id from set_aside) group by 1", source)}
def run(a, scenario, limit=1500, **more):
    with socket.socket() as s: s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
    out = tempfile.mkdtemp(prefix="faith-app-"); setup = os.path.join(out, "setup.json"); root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    json.dump(dict(app=os.path.join(HERE, ".."), python=sys.executable, agency=a["slug"], port=port, password=a["staff_password"], lines=GOOD, out=out, **more), open(setup, "w"))
    try:
        r = subprocess.run(["node", os.path.join(HERE, "field", "app.cjs"), scenario, setup], capture_output=True, text=True, timeout=limit, env=dict(os.environ, NODE_PATH=os.environ.get("NODE_PATH") or root)); f = os.path.join(out, "result.json"); x = json.load(open(f)) if os.path.exists(f) else pytest.fail(r.stderr[-1500:])
    finally: [shutil.copy(os.path.join(out, f), os.environ["FAITH_PICTURES"]) for f in os.listdir(out) if f.endswith(".png") and os.environ.get("FAITH_PICTURES")]; shutil.rmtree(out, ignore_errors=True)
    assert "failed" not in (x["result"] if isinstance(x["result"], dict) else {}), x["result"]["failed"]; assert not x["errors"], x["errors"]; assert not x["external"], x["external"]; return x["result"]
def who(a, sql, *v): return [r["login"] for r in rows(a, f"select distinct p.login from person p join record r on r.body->>'staff_id' = p.person_id where r.source = 'visits' and r.body->>'date' = '{DAY}' and coalesce(r.body->>'arrived', '') = '' and {sql} order by 1", *v)]
@pytest.fixture
def morning(cody):
    """A quarter to eight, with everybody already worked out for it. A jump of the clock works all 1,000 patients out again on the next page, and beside other tests that page has taken longer than the minute a phone waits here."""
    cody.post("/clock", day=DAY, time="07:45"); assert cody.get("/more").status_code == 200; from faith import engine; engine.ensure(cody.s, True); yield cody

def test_a_whole_day_in_the_west_with_no_signal_and_two_dead_batteries(a, morning):
    people = who(a, "p.branch = 'West' and p.role in ('RN','LPN','PT','PTA','OT','COTA','ST','MSW','AIDE')"); assert len(people) >= 12
    r = run(a, "offline", people=people); did = [v for d in r for v in d["did"] if "shut" not in v]; assert len(did) >= 45, len(did)
    for d in r: assert d["half"] and d["waited"]["link"] == "offline" and "Offline" in d["waited"]["says"] and d["waited"]["n"] >= sum(len(v["entries"]) + 4 for v in d["did"] if "shut" not in v) and not d["refused"], (d["login"], d["waited"], d["refused"])
    got = {}          # what the office has, straight from its own tables
    for x in rows(a, "select uid, count(*) over (partition by uid) n from device_sent"): got[x["uid"]] = x
    entries = {i: b["entries"] for i, b in kept(a, "visit-entries").items()}; raw = {}
    for x in rows(a, "select record_key uid, body->>'visit' v, count(*) n from part where source = 'visit-entry' group by 1, 2"): raw.setdefault(x["v"], {})[x["uid"]] = x["n"]; visits = kept(a, "visits")
    for v in did:
        assert [e["text"] for e in entries[v["id"]]] == [e["text"] for e in v["entries"]] and raw[v["id"]] == {e["uid"]: 1 for e in v["entries"]}, v["id"]          # every word, once, in order
        assert visits[v["id"]]["arrived"] == v["arrived"] and visits[v["id"]]["left"] == v["left"], v["id"]; assert all(got[e["uid"]]["n"] == 1 for e in v["entries"])
    signed = kept(a, "note-version")
    for v in did: assert signed[v["version"]]["signed_by"] and signed[v["version"]]["lines"]["checksum"] == field.checksum([dict(section=s, text=t) for s, t in v["lines"]]), v["id"]
    assert len({v["version"] for v in did}) == len(did) and len([1 for x in signed.values() if x["visit"] in {v["id"] for v in did} and x.get("signed_by")]) == len(did)

def test_two_devices_with_no_signal_and_the_clinician_picks(a, morning):
    r = run(a, "two", people=who(a, "p.branch = 'North' and p.role = 'RN'")[:1], other=["Pain 4 of 10. Lungs clear", "Blood pressure 122/70, pulse 80, breathing 16, temperature 98.0, oxygen 96%", "Taught the fall plan", "Next visit: check the call list"])
    assert "Pain 4 of 10" in r["shown"] and r["one"]["entries"][1]["text"].split(". ")[-1] in r["shown"]          # both are readable, side by side
    assert r["heads"] == [r["two"]["version"]] and "Pain 4 of 10" in r["after"] and {r["one"]["version"], r["two"]["version"]} <= set(r["all"])          # one is picked, neither is gone

def test_no_sound_is_taken_unless_the_clinician_asks(a, morning):
    r = run(a, "quiet", people=who(a, "p.branch = 'South' and p.role = 'RN'")[:1]); assert all(r["hour"][k] == 0 for k in ("mic", "recorder", "audio", "started")) and r["hour"]["minutes"] >= 60, r["hour"]
    assert r["on"]["live"] == 1 and r["on"]["on"] and "Microphone on" in r["on"]["says"]; assert r["off"]["live"] == 0 and not r["off"]["on"] and r["off"]["box"].strip() == "Lungs clear" and r["off"]["local"] == [True]
    assert r["left"] == 0 and r["off"]["mic"] == r["off"]["recorder"] == r["off"]["audio"] == 0          # leaving the page turns it off, and no sound is ever held

@pytest.mark.parametrize("size", [(390, 844), (820, 1180), (1180, 820)], ids=["phone", "tablet", "tablet-wide"])
def test_every_screen_opens_and_every_button_does_something(a, morning, size):
    r = run(a, "buttons", people=who(a, "p.branch = 'East' and p.role = 'RN' and r.body->>'discipline' = 'SN'")[{390: 0, 820: 1, 1180: 2}[size[0]]:][:1], size=size); boards = {f[:-4] for f in os.listdir(os.path.join(DESIGN, "Phone")) if f.endswith(".png")}
    assert boards <= set(r["screens"]), boards - set(r["screens"]); assert not r["dead"], r["dead"]; assert r["pressed"] > 250, r["pressed"]
    assert {u.rsplit("/", 1)[1] for u, _ in r["went"].values()} >= {"needs", "skilled-need", "function"}, r["went"]          # step 5's three pages open from the phone's chart
    assert "Already in your note" in r["boxes"] and "Lungs clear" in r["boxes"], r["boxes"][:300]

def test_an_aides_buttons(a, morning): r = run(a, "buttons", people=who(a, "p.role = 'AIDE'")[:1], size=(390, 844), type="AIDE", only=["VISIT", "TASKS", "REPORT", "SIGNED", "CL08", "SECT", "REVIEW", "SIGN", "CL12"]); assert not r["dead"], r["dead"]

def test_a_locked_device_shows_and_keeps_nothing_readable(a, morning):
    r = run(a, "locked", people=who(a, "p.branch = 'East' and p.role = 'PT'")[:1]); assert len(r["names"]) > 3
    for text in (r["page"], r["kept"], r["wrong"], r["again"]):
        assert not [n for n in r["names"] if n in text] and "Zebra words" not in text and "/field/api" not in text
    assert not r["disk"], r["disk"]; assert "didn't match" in r["wrong"]

def test_desk_documentation_names_the_next_step_for_each_state():
    from faith.areas.visit import note_step
    visit = dict(visit_type="SOC", arrived="2026-06-15T08:00:00")
    note = dict(unsorted=[], questions=[], left=[])
    def step(heads=(), doc=None, started=True, scores=None):
        return note_step(visit, dict(heads=heads), note, doc, started, scores)
    assert step(started=False)[-1] == "ADP1"
    assert step([{}, {}])[0] == "Multiple versions"
    assert step(doc={"text": "Visit"})[0] == "Unsigned chart note"
    assert step(doc={"text": "Visit", "attested": {"name": "Author"}})[0] == "Author attestation"
    note["unsorted"] = [{"text": "Unplaced"}]
    assert step()[-1] == "ADP3"
    note["unsorted"] = []
    note["questions"] = [dict(kind="rule", question="Optional detail"), dict(kind="need", question="Required detail")]
    assert step()[1] == "Required detail"
    note["questions"].pop()
    assert step()[-1] == "EV03"
    assert step(scores={"ten_items": {}})[-1] == "ADP4"
    signed = dict(signed_by={"name": "Author"}, route="side by side")
    assert step([{**signed, "chart_state": "waiting"}])[2] == "Transfer sections"
    assert step([{**signed, "chart_state": "stuck"}])[2] == "Review delivery"
    assert step([{**signed, "chart_state": "arrived"}])[-1] == "CL09"

def test_desk_follow_up_distinguishes_acknowledgement_decline_and_reply():
    from faith.areas.visit import sent_questions
    mine = dict(message_id="ask", about=dict(sent_by="a"))
    other = dict(message_id="another", about=dict(sent_by="b"))
    answer = dict(message_id="reply", about=dict(sent_by="b", answers="ask", kind="An answer"))
    assert list(sent_questions([mine, other], "a")) == [(mine, "Waiting for acknowledgement", None)]
    mine["acknowledged_at"] = "2026-06-15T08:03:00"
    assert list(sent_questions([mine, other], "a")) == [(mine, "Acknowledged", None)]
    assert list(sent_questions([mine, other, answer], "a")) == [(mine, "Replied", answer)]
    answer["about"]["kind"] = "Can't take it"
    assert list(sent_questions([mine, other, answer], "a")) == [(mine, "Declined", answer)]

def test_a_whole_visit_from_a_desk_and_every_button_there(a, morning):
    """EV01-05, ADP1-4, CL05, CL08, CL09 and CL10 in a real browser."""
    login = who(a, "p.branch = 'North' and p.role = 'RN' and r.body->>'visit_type' = 'NURSE'"); v = rows(a, "select r.record_key v, r.patient_id p from record r join person p on p.person_id = r.body->>'staff_id' where r.source = 'visits' and r.body->>'date' = %s and p.login = %s and r.body->>'visit_type' = 'NURSE' and coalesce(r.body->>'arrived', '') = '' order by 1 limit 1", DAY, login[0])[0]
    old = rows(a, "select record_key k from record where source = 'documents' and patient_id = %s and body->>'visit_id' is not null and body->>'signed_by' = (select person_id from person where login = %s) limit 1", v["p"], login[0]); oasis = rows(a, "select record_key k from record where source = 'assessments' and patient_id = %s limit 1", v["p"]); V = f"/encounters/{v['v']}"
    pages = [V + x for x in ("/overview", "/vitals", "/assessment", "/note", "/closeout", "/adapt/dictate", "/adapt/sections", "/adapt/questions", "/adapt/review")] + [f"/visits/{v['v']}/draft", f"/embed/encounters/{v['v']}"] + [f"/notes/{x['k']}/amendments/new" for x in old] + [f"/assessments/{x['k']}/review" for x in oasis]
    r = run(a, "desk", people=login[:1], visit=v["v"], pages=pages, whole=True, arrived="08:05", left="08:52", signs=dict(measured="08:12", sys="122", dia="76", pulse="74", spo="97", temp="98.1", rr="16", pain="2"), report="I made it to the porch. I want to walk to the garden again.", observed="Walked from the chair to the doorway with a walker. Lungs clear, no swelling in the feet",
            narrative="Taught the water pill and when to call. She could say back two of three points. Skilled nurse needed to judge the response to the new dose. Next visit check the weight log", said="Blood pressure 122/76", answer="Nothing new today")
    assert "Resume unsaved entry" in r["did"]["unsaved"] and "Sign this note" not in r["did"]["unsaved"] and r["did"]["resumed"] == "Blood pressure 122/76"
    did = r["did"]
    assert did["unsavedCopies"] == 0
    assert did["openedHere"] == [V + "/adapt/review", did["boxes"]] and did["boxes"] > 1
    assert "Sign this note" in did["ready"] and "Copy again" in did["ready"]
    vitals = did["draftCopy"]["shown"]
    assert "122/76" in vitals and "pulse 74" in vitals and "garden" not in vitals and "Copy" not in vitals
    for key in ("sectionCopy", "draftCopy", "signedCopy", "manualCopy"):
        copy = did[key]
        assert copy["shown"] == vitals and copy["signed"] == (key == "signedCopy") and not copy["placed"], key
        assert copy["writes"] == ([] if key == "manualCopy" else [vitals]), key
    assert did["manualCopy"]["selected"] == vitals
    assert "Signed 8:52 AM" in r["did"]["after"] and "Unsigned" in r["did"]["before"], r["did"]; assert r["did"]["stored"] == dict(local=r["did"]["stored"]["local"], bases=[], caches=[]) and not [x for x in r["did"]["stored"]["local"] if "MU-" in x], r["did"]["stored"]          # a desk keeps nothing on the computer
    assert not r["dead"], r["dead"]; assert r["pressed"] > 100 and all(r["ids"].values()), r["ids"]; e = kept(a, "visit-entries")[v["v"]]["entries"]; note = max((x for x in kept(a, "note-version").values() if x["visit"] == v["v"] and x.get("signed_by")), key=lambda x: x["signed_at"]); lines = kept(a, "note-line")
    assert '"I made it to the porch. I want to walk to the garden again."' in " ".join(lines[i]["sentence"] for i in note["lines"]["ids"]) and any("122/76" in x["text"] for x in e)

def test_saving_on_the_desk_comes_back_to_the_same_page_and_says_so(a, morning):
    """A save sends no address of its own here, so the browser has to be allowed to say where the person was."""
    page = "/operations/coverage-checks?show=ok"; r = run(a, "lands", people=["emp-097"], page=page, press='form[action="/operations/coverage-checks/run"] button'); assert r["at"] == page, r["at"]; assert "Checked " in r["text"]
    assert morning.get("/").headers["Referrer-Policy"] == "same-origin"          # FAITH's own pages can say where they came from, and no other site is ever told
