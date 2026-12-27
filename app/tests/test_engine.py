"""Working out only what changed has to give the same answer as working out everything, and it has to be quick."""
# parallel: 4
import json, time
from faith import db, engine, store

def everything(a):
    with db.connect(a, "owner") as c: return {(r["source"], r["record_key"]): (r["patient_id"], r["branch"], json.dumps(r["body"], sort_keys=True)) for r in c.execute("select source, record_key, patient_id, branch, body from worked_out").fetchall()}

def test_one_change_reworks_one_patient_and_matches_a_full_run(a):
    engine.ensure(a); was = everything(a); took = []
    with db.connect(a, "owner") as c:
        stays = c.execute("select patient_id p, record_key k from record where source='hospital-stays' and first_known <= '2026-06-15 23:59' order by record_key limit 3").fetchall()
        orders = c.execute("select patient_id p, record_key k from record where source='orders' and body->>'signed' is null and first_known <= '2026-06-15 23:59' order by record_key limit 3").fetchall()
    for src, r, body in [("hospital-stays", r, {"to": "2026-06-14", "expected_back": True}) for r in stays] + [("orders", r, {"signed": "2026-06-15"}) for r in orders]:
        with db.as_person(a, "FAITH-ENGINE") as c: store.put(c, src, r["k"], body, r["p"], why="A test")
        t = time.time(); done = engine.ensure(a); took.append(time.time() - t); assert done["only"] == {r["p"]}
    engine.ensure(a, whole=True); quick = everything(a); assert quick != was          # the whole-agency counts too, so it doesn't matter whether another test had asked for them
    with db.connect(a, "owner") as c: c.execute("update worked_state set version = 'old'")
    engine._kept.clear(); engine.ensure(a, whole=True); assert everything(a) == quick
    print([round(x, 2) for x in took]); assert sorted(took)[len(took) // 2] < 0.6

def test_a_change_to_the_agency_reworks_everyone_only_when_a_worker_reads_it(a):
    engine.ensure(a); engine._kept.clear()
    with db.connect(a, "owner") as c: c.execute("update worked_state set version = 'old'")
    engine.ensure(a)
    with db.as_person(a, "FAITH-ENGINE") as c: store.put(c, "vendor-notices", "T1", {"note": "nothing reads this"}, why="A test")
    assert engine.ensure(a)["only"] == set()
    with db.as_person(a, "FAITH-ENGINE") as c: store.put(c, "payers", "PAY-1", {"name": "Medicare"}, why="A test")
    assert engine.ensure(a)["only"] is None

def test_one_bad_record_never_stops_anyone_else(a, cody):
    """A stay with no day it began. That patient's chart says so, and everyone else's dates are where they were."""
    engine.ensure(a); was = everything(a); assert not [k for k in was if k[0] == engine.TROUBLE]
    with db.connect(a, "owner") as c: pid = c.execute("select patient_id p from record where source='visits' and body->>'visit_type'='SOC' and first_known < '2026-06-01' order by record_key limit 1").fetchone()["p"]
    with db.as_person(a, "FAITH-ENGINE") as c: store.put(c, "hospital-stays", "BAD-1", {"kind": "Inpatient"}, pid, why="A test")
    engine.ensure(a); now = everything(a); assert [k for k in now if k[0] == engine.TROUBLE] == [(engine.TROUBLE, f"{pid}:clock")]
    assert {k: v for k, v in was.items() if v[0] != pid} == {k: v for k, v in now.items() if v[0] != pid} and "couldn't work out part of this chart" in cody.text(f"/patients/{pid}").replace("&#39;", "'")
    page = cody.text(f"/patients/{pid}/needs").replace("&#39;", "'"); assert "Fix a record FAITH can't read" in page and "FAITH can't read part of this chart" in page          # an unreadable chart never looks like an empty list (HH-663)
    with db.as_person(a, "FAITH-ENGINE") as c: store.put(c, "hospital-stays", "BAD-1", {"from": "2026-06-10", "to": "2026-06-12"}, pid, why="A test")
    engine.ensure(a); assert not [k for k in everything(a) if k[0] == engine.TROUBLE]

def test_counts_wait_until_asked(a, monkeypatch):
    engine.load(); ran = []
    def count(ag, made): ran.append(1); yield "all", None, None, {"clocks": len(made["clock"]), "patients": len(ag.patients)}
    monkeypatch.setattr(engine, "AGENCY", [("patient-day-count", count)]); engine.ensure(a); assert not ran
    engine.ensure(a, whole=True); engine.ensure(a, whole=True); assert len(ran) == 1
    with db.connect(a, "owner") as c: b = c.execute("select body from worked_out where source = 'patient-day-count'").fetchone()["body"]; n = c.execute("select count(*) n from worked_out where source = 'clock'").fetchone()["n"]; c.execute("delete from worked_out where source = 'patient-day-count'")
    assert b == {"clocks": n, "patients": 1000} or b["clocks"] == n and b["patients"] > 900
    with db.connect(a, "owner") as c: c.execute("update worked_state set version = 'old'")          # none of the real counts were made here, and the pages after this need them

def test_the_clock_going_back_and_forward_loses_nothing(a, cody):
    """Something is written, and the clock goes back before FAITH reads it. It used to be left out from then on."""
    key = (a["db"], "a test", None); had = 0
    def held():
        with db.as_person(a, "FAITH-ENGINE") as c: now = c.execute("select now_at from agency_clock").fetchone()["now_at"]; return {r[3] for r in engine._parts(c, key, now, had).get("MU-0001", ()) if r[3].startswith("BACK-")}
    def write(k):
        with db.as_person(a, "FAITH-ENGINE") as c: store.put(c, "hospital-stays", k, {"from": "2020-01-10", "to": "2020-01-12"}, "MU-0001", why="A test")
    try:
        cody.post("/clock", day="2026-07-01", time="09:00"); held(); write("BACK-1"); cody.post("/clock", day="2026-06-19", time="14:00"); write("BACK-2"); assert held() == {"BACK-2"}
        cody.post("/clock", day="2026-07-02", time="09:00"); assert held() == {"BACK-1", "BACK-2"}
        cody.post("/clock", day="2026-06-19", time="15:00"); held(); cody.post("/clock", day="2026-07-02", time="09:00"); assert held() == {"BACK-1", "BACK-2"}
    finally: engine._kept.pop(key, None)

def test_a_list_that_fails_is_never_an_empty_list(a, monkeypatch):
    """HH-663: when the needs list itself can't be worked out for someone, their list holds one line that says so, and the chart is told."""
    engine.ensure(a); real = dict(engine.PATIENT)["need-line"]; pid = next(v[0] for k, v in sorted(everything(a).items()) if k[0] == "need-line")
    def fails(p, ag):
        if p.id == pid: raise ValueError("A made-up fault")
        yield from real(p, ag)
    def touch():
        with db.as_person(a, "FAITH-ENGINE") as c: store.put(c, "hospital-stays", "OLD-1", {"from": "2020-01-10", "to": "2020-01-12"}, pid, why="A test")
        engine.ensure(a)
        with db.connect(a, "owner") as c: return {s: [r["b"] for r in c.execute("select body b from worked_out where source = %s and patient_id = %s", (s, pid))] for s in ("need-line", "needs-list", engine.TROUBLE)}
    fails.instead = real.instead
    with monkeypatch.context() as m: m.setattr(engine, "PATIENT", [(k, fails if k == "need-line" else f) for k, f in engine.PATIENT]); got = touch()
    assert [b["what"] for b in got["need-line"]] == ["Fix a record FAITH can't read"] and got["needs-list"][0]["open"] == 1 and got["needs-list"][0]["unread"] and not got["needs-list"][0]["can_tell"] and len(got[engine.TROUBLE]) == 1
    got = touch(); assert not got[engine.TROUBLE] and got["needs-list"][0]["can_tell"]
