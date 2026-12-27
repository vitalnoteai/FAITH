"""Step 8's own test: Ruth's day 12 runs from the calf to the closed item, with every stage proved apart (specs/25, HH-539, HH-571, HH-595, HH-596, HH-616).
Dana finds the calf, calls the surgeon, writes the order down and tells the therapist. Each of the eleven stages then has to rest on its own proof, so
each proof is taken away in turn, and only that one stage may go blank.
# parallel: 2
# last: an item, an order and a hold are written into Ruth's record, and FAITH never takes a record back"""
import pytest
from faith import db, engine, follow, store
from faith.line import Not

RUTH, VISIT, DANA, HARRIET = "MU-0001", "MU-0001-V10", "EMP-001", "EMP-040"
STAGES = "made sent delivered received understood acknowledged accepted done resolved verified holding".split()

def me(c, who): return dict(c.execute("select person_id, name, role, branch from person where person_id = %s", (who,)).fetchone())
def owner(a, sql, *v):
    with db.connect(a, "owner") as c: r = c.execute(sql, v); return r.fetchall() if r.description else None
def does(a, who, at, f):
    owner(a, "update agency_clock set now_at = %s", at)
    with db.as_person(a, who) as c: return f(c, me(c, who))
def line_(a):
    engine.ensure(a); return [r["b"] for r in owner(a, "select body b from worked_out where source = 'follow-line' and record_key like 'ITEM-%%' and patient_id = %s", RUTH)]
def ladder(a, at=None):
    if at: owner(a, "update agency_clock set now_at = %s", at)
    l = line_(a); assert len(l) == 1; return {s["stage"]: s["got"] for s in l[0]["threads"][0]["stages"]}
def lit(a, at=None): return [s for s, got in ladder(a, at).items() if got]
def duty(b, name): return next(d for d in b["duties"] if d["name"].startswith(name))

@pytest.fixture(scope="module")
def day(a):
    """The day itself, one person and one minute at a time. What was lit after each step is kept, and the tests read it."""
    owner(a, "update agency_clock set now_at = '2026-05-16T08:30'"); out = dict(lit={})
    with db.as_person(a, DANA) as c:
        d = me(c, DANA); out["key"], new = follow.start(c, d, RUTH, VISIT, "Right calf is swollen and sore, larger than the left"); assert new; out["call"] = follow.summary(c, out["key"])
    key = out["key"]; doctor = out["call"]["doctor"]
    with pytest.raises(Not, match="answered"): does(a, DANA, "2026-05-16T08:31", lambda c, d: follow.ordered(c, d, key, "Scan of the right leg today.", doctor, True))          # no call yet, so no order from it
    does(a, DANA, "2026-05-16T08:36", lambda c, d: follow.called(c, d, key, out["call"]["doctor_name"], True, 4, out["call"]["doctor_name"]))
    with pytest.raises(Not, match="Read it back"): does(a, DANA, "2026-05-16T08:37", lambda c, d: follow.ordered(c, d, key, "Scan of the right leg today.", doctor, False))
    out["order"] = does(a, DANA, "2026-05-16T08:38", lambda c, d: follow.ordered(c, d, key, "Scan of the right leg today.", doctor, True)); out["msg"] = k = does(a, DANA, "2026-05-16T08:40", lambda c, d: follow.tell(c, d, key, HARRIET, follow.draft(c, key)))
    step = lambda name, at=None: out["lit"].__setitem__(name, lit(a, at))
    step("made"); follow.push(a, k); step("sent")
    for name, at, f in (("opened", "08:52", lambda c, h: follow.opened(c, h, k)), ("said back", "08:53", lambda c, h: follow.said_back(c, h, k, "No walking or stairs with her until I hear the scan is clear")), ("tapped", "08:54", lambda c, h: follow.tapped(c, h, k)),
                        ("accepted", "08:55", lambda c, h: follow.accepted(c, h, k, "I'll take next week's visit off until you call me", "2026-05-16T12:00")), ("held", "09:05", lambda c, h: follow.hold(c, h, k, "Waiting on the scan"))): does(a, HARRIET, "2026-05-16T" + at, f); step(name)
    out["before"] = line_(a)[0]; step("scan in", "2026-05-16T16:45"); out["waiting"] = line_(a)[0]
    with db.as_person(a, DANA) as c: found = follow.results(c, key)
    out["found"] = found; does(a, DANA, "2026-05-16T16:55", lambda c, d: follow.read_result(c, d, key, found[0]["key"], "No clot. The calf is sore from the surgery", True, "2026-05-23")); step("read"); out["closed"] = line_(a)[0]
    step("next visit", "2026-05-25T10:30"); out["end"] = line_(a)[0]; return out

def test_the_day_runs_from_the_calf_to_the_closed_item(a, day):
    assert day["before"]["state"] == "waiting" and duty(day["before"], "Get the result")["state"] == "waiting" and not day["before"]["ending"]["resolved"]
    assert day["waiting"]["state"] != "closed" and duty(day["waiting"], "Read the result")["state"] == "ready"          # the scan being in the chart closes nothing by itself
    assert day["closed"]["state"] == "closed" and "No clot" in day["closed"]["ending"]["resolved"]["says"] and day["end"]["state"] == "closed" and "no swelling" in day["end"]["ending"]["holding"]["says"]
    assert "right leg" in day["found"][0]["test"].lower() and all(d["proof"] for d in day["end"]["duties"])

def test_each_step_lights_its_own_stage_and_nothing_past_it(day):
    want = {"made": 1, "sent": 3, "opened": 4, "said back": 5, "tapped": 6, "accepted": 7, "held": 8}
    for name, n in want.items(): assert day["lit"][name] == STAGES[:n], name
    assert day["lit"]["scan in"] == STAGES[:8] + ["verified"] and day["lit"]["read"] == STAGES[:10] and day["lit"]["next visit"] == STAGES          # the lab's own record is there before a nurse reads it, and says only that the scan was done

TAKE = {**{s: ("communication-event", "%(msg)s", s) for s in STAGES[1:7]}, "done": ("visit-hold", None, None), "resolved": ("communication-event", "%(key)s", "resolved")}
@pytest.mark.parametrize("stage", STAGES)
def test_take_one_proof_away_and_only_its_stage_goes_blank(a, day, stage):
    owner(a, "update agency_clock set now_at = '2026-05-25T10:30'"); top = owner(a, "select max(part_id) p from part")[0]["p"]; add = lambda src, key, body: owner(a, "insert into part (source, record_key, patient_id, branch, known_at, body, batch_id) select source, record_key, patient_id, branch, now_at, %s::jsonb, batch_id from part, agency_clock where source = %s and record_key = %s order by part_id desc limit 1", body, src, key)
    if stage in TAKE:
        src, th, st = TAKE[stage]; gone = [r["part_id"] for r in owner(a, "select part_id from part where source = %s and patient_id = %s" + (" and body->>'thread' = %s and body->>'stage' = %s" if th else ""), src, RUTH, *([th % day, st] if th else []))]
    elif stage == "holding": gone = [r["part_id"] for r in owner(a, "select part_id from part where source = 'documents' and patient_id = %s and known_at > '2026-05-23' and body->>'text' like '%%Calves soft%%'", RUTH)]
    else: gone = []; add(*dict(made=("message", day["msg"], '{"words": null}'), verified=("lab-and-imaging", day["found"][0]["key"], '{"ordered_by": "DOC-001"}'))[stage])          # nobody wrote the words down, or it's some other doctor's scan
    assert gone or stage in ("made", "verified")
    for p in gone: owner(a, "insert into set_aside select %s, 'a test', now_at, 'EMP-001' from agency_clock", p)
    owner(a, "insert into part (source, record_key, patient_id, branch, known_at, body, batch_id) select 'line-test', 'x', patient_id, branch, now_at, '{}', batch_id from part, agency_clock where patient_id = %s order by part_id desc limit 1", RUTH)
    try: assert lit(a) == [s for s in STAGES if s != stage]
    finally:
        owner(a, "delete from set_aside where part_id = any(%s)", gone); owner(a, "delete from part where part_id > %s", top); owner(a, "update worked_state set version = 'none'"); engine._kept.clear()

def test_a_thumbs_up_proves_nothing_past_itself(a, day):
    """A tap from somebody who never opened it shows as a tap, and stops there (HH-596)."""
    k = does(a, DANA, "2026-05-16T17:05", lambda c, d: follow.tell(c, d, day["key"], HARRIET, "Therapy can go on Wednesday. Watch the right calf.", hold=False)); does(a, HARRIET, "2026-05-16T17:06", lambda c, h: follow.tapped(c, h, k))
    t = next(t for t in line_(a)[0]["threads"] if t["key"] == k); assert [s["stage"] for s in t["stages"] if s["got"]] == ["made", "acknowledged"]

def test_words_copied_back_arent_understanding(a, day):
    copy = lambda c, h: follow.said_back(c, h, day["msg"], "hold the next therapy visit until the result is in the chart")
    with pytest.raises(Not, match="your own"): does(a, HARRIET, "2026-05-16T17:07", copy)
    with pytest.raises(Not, match="wasn't sent to you"): does(a, DANA, "2026-05-16T17:07", lambda c, d: follow.said_back(c, d, day["msg"], "I know that she cannot walk"))

def test_the_order_is_the_nurses_until_the_doctor_signs(a, day):
    o = owner(a, "select merged(body order by known_at, part_id) b from part where source = 'orders' and record_key = %s and known_at <= '2026-05-16T12:00'", day["order"])[0]["b"]
    assert o["read_back"]["name"] == o["nurse_signed"]["name"].split(",")[0] and not o.get("signed") and o["prescriber"] == day["call"]["doctor"]
    for who in (HARRIET, "EMP-076"):
        with pytest.raises((Not, Exception)): does(a, who, "2026-05-16T17:08", lambda c, d: follow.ordered(c, d, day["key"], "Walk her twice a day", day["call"]["doctor"], True))

def test_the_call_leaves_facts_and_no_words_that_were_said(a, day):
    e = [r["b"] for r in owner(a, "select body b from part where source = 'communication-event' and body->>'thread' like %s order by part_id", day["key"] + "-call-%")]
    assert [x["stage"] for x in e] == ["sent", "received"] and set(e[1]["proof"]) == {"says", "who", "minutes"} and e[1]["proof"]["minutes"] == 4          # who, when, how long and whether they picked up (HH-623)
