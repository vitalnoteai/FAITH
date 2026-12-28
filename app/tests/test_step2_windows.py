"""HH-655, HH-656, HH-657: every window, on both sides of its limit, for all 1,000 patients, with no AI running.
# parallel: 8
The dates here are counted a second time, straight from the records and from registers/VISIT-TYPES.csv, with none of the engine's
date code. So the two can only agree when both are right."""
import functools, re
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
import pytest
from faith import db, engine, store
from faith.engine import windows as W
from faith.rules import library

AFTER = datetime(2027, 3, 1); MINUTE = timedelta(minutes=1)
D = lambda v: date.fromisoformat(str(v)[:10]); T = lambda v: datetime.fromisoformat(str(v)); end = lambda d: datetime(d.year, d.month, d.day, 23, 59); after = lambda v, n: end(D(v) + timedelta(n))
def weekdays(v, n):
    d = D(v)
    while n: d += timedelta(1); n -= d.isoweekday() < 6
    return end(d)
def hours48(v): return T(v) + timedelta(hours=48) if "T" in v else after(v, 2)

@pytest.fixture(scope="module")
def parts(a):
    """The records as they were loaded, so other tests can't change them: {patient: [part]}, and the ones about no patient."""
    with db.connect(a, "owner") as c: rows = c.execute("select part_id, source, record_key, patient_id, branch, known_at, body from part where batch_id = 1 and source <> 'chart-activity' order by known_at, part_id").fetchall()
    by = defaultdict(list)
    for r in rows: by[r["patient_id"]].append((r["known_at"], r["part_id"], r["source"], r["record_key"], r["patient_id"], r["branch"], r["body"]))
    assert len(by) == 1001; return by
@pytest.fixture(scope="module")
def ag(parts): return engine.build(parts[None], AFTER, library.starting())
def patient(rows, now):
    p = engine.Patient(rows[0][4], now)
    for at, _, source, key, _, branch, body in rows:
        if at > now: break
        p.add(source, key, branch, at, body)
    return p
def clocks(rows, now, ag): return {k.split(":", 1)[1]: b for k, b in W.clocks(patient(rows, now), ag)}
@pytest.fixture(scope="module")
def final(parts, ag): return {pid: clocks(rows, AFTER, ag) for pid, rows in parts.items() if pid}

def by_hand(p, ag):
    """{window: the last moment on time}, counted from the records alone."""
    out = {}; vs = sorted((v.body for v in p.all("visits")), key=lambda v: (v["date"], v.get("start") or "")); done = [v for v in vs if v["status"] == "done"]; ref = p.one("referrals")
    medicare = ag.get("payers", p.info["payer_id"])["kind"] == "Medicare"; starts = [D(v["date"]) for v in done if v["visit_type"] == "SOC"]; stays = [s.body for s in p.all("hospital-stays")]; gone = [r.body for r in p.all("after-discharge")]
    if ref and ref["received_at"]: r = ref.body; out["first-visit"] = end(D(r["ordered_start"])) if r["ordered_start"] else hours48(r["home_on"] if r["home_on"] and D(r["home_on"]) > D(r["received_at"]) else r["received_at"])
    for s in starts:
        out[f"full-assessment:{s}"] = after(s, 5); out[f"face-to-face:{s}"] = after(s, 30)
        if medicare: out[f"notice-of-admission:{s}"] = after(s, 5)
    for r in gone: d = r["discharged"]; out[f"discharge:{d}"] = after(d, 2); out[f"discharge-summary:{d}"] = weekdays(d, 5); out[f"call-after-discharge:{d}"] = weekdays(d, 2)
    for d in p.all("documents"):
        if d["kind"].startswith("Death"): out["death"] = after(d["dated"], 2)
        if d["kind"].startswith("Visit note") and "Major change: " in d["text"]: out[f"major-change:{d['dated'][:10]}"] = after(d["dated"], 2)
    for o in p.all("orders"):
        out[f"order-sent:{o.key}"] = after(o["taken"], 1)
        if o["sent"]: out[f"order-signed:{o.key}"] = after(o["sent"], 30)
    for a in p.all("assessments"):
        if a["completed"]: out[f"send:{a.key}"] = after(a["completed"], 30)
    for v in p.all("visits"):
        if v["status"] == "missed": out[f"missed:{v.key}"] = after(v["date"], 0)
        if v["visit_type"] == "NOT_ADMITTED" and v["status"] == "done": out[f"not-admitted:{v.key}"] = after(v["date"], 0)
    for v in done:
        if v["role"] in ("PT", "OT", "ST") and v["discipline"] == v["role"] and v["visit_type"] not in ("AIDE_SUP", "DC", "DISC_DC", "NOT_ADMITTED"): out[f"therapy-reassessment:{v['role']}:{v['date'][:10]}"] = after(v["date"], 30)
    return out

def test_every_limit_matches_a_second_count(parts, ag, final):
    """All 1,000. Each date FAITH shows is the one counted by hand, and nothing counted by hand is missing."""
    same, wrong, missing = Counter(), [], []
    for pid, got in final.items():
        for k, due in by_hand(patient(parts[pid], AFTER), ag).items():
            b = got.get(k); kind = k.split(":")[0]
            if b is None: missing.append((pid, k)) if kind != "major-change" else None
            elif b["due"] != due.isoformat(timespec="minutes"): wrong.append((pid, k, b["due"], due))
            else: same[kind] += 1
    print(); [print(f"{n:6,} {k}") for k, n in same.most_common()]
    assert len(final) == 1000 and not wrong and not missing, (wrong[:5], missing[:5]); assert min(same.values()) >= 30 and sum(same.values()) > 13000

def test_recertification_is_always_days_56_to_60_of_the_first_start(parts, final):
    n = Counter(); back = 0
    for pid, got in final.items():
        p = patient(parts[pid], AFTER); starts = sorted(D(v["date"]) for v in p.all("visits") if v["visit_type"] == "SOC" and v["status"] == "done"); stays = [s for s in p.all("hospital-stays") if s["to"]]
        for k, b in got.items():
            if not k.startswith("recertification:"): continue
            first, last = D(b["opens_on"]), D(b["due"]); soc = max(s for s in starts if s <= first); day = (last - soc).days + 1
            assert day % 60 == 0 and (last - first).days == 4, (pid, b["why"]); n[day] += 1; back += any(soc < D(s["to"]) < last for s in stays)
            assert (day == 60) == (f"day 56 is " in b["why"]), b["why"]
    print(dict(n), back, "of them after a hospital stay"); assert n[60] >= 500 and n[120] >= 30 and back >= 30

SLICES = 4
def both_sides(parts, ag, final, i):
    """At the last minute nothing is late. One minute on, everything undone is, unless the record says why it isn't needed."""
    n = Counter()
    for pid in sorted(final)[i::SLICES]:
        dues = defaultdict(set)
        for k, b in final[pid].items():
            if b["due"]: dues[T(b["due"])].add(k)
        for due, keys in dues.items():
            at, past = clocks(parts[pid], due, ag), clocks(parts[pid], due + MINUTE, ag)
            for k in keys:
                a_, b = at.get(k), past.get(k); kind = k.split(":")[0]
                if a_ and a_["due"] == due.isoformat(timespec="minutes"): assert a_["state"] not in ("overdue", "done late"), (pid, k, a_["why"]); n["on time side"] += 1; n[a_["state"]] += 1
                if b and b["due"] == due.isoformat(timespec="minutes"):
                    assert b["state"] not in ("open", "due soon", "done late"), (pid, k, b["why"]); n["late side"] += 1; n[kind] += b["state"] == "overdue"
                    if b["state"] == "overdue" and a_: assert a_["state"] == "due soon" or a_["state"] == "can't tell", (pid, k, a_["state"], a_["why"])
    print(); print(dict(n)); assert n["on time side"] > 5000 and n["late side"] > 5000
def test_both_sides_first_quarter(parts, ag, final): both_sides(parts, ag, final, 0)
def test_both_sides_second_quarter(parts, ag, final): both_sides(parts, ag, final, 1)
def test_both_sides_third_quarter(parts, ag, final): both_sides(parts, ag, final, 2)
def test_both_sides_last_quarter(parts, ag, final): both_sides(parts, ag, final, 3)

def test_at_least_30_of_every_point_and_every_kind(final):
    """HH-655 and HH-657. Medicare's points are 1, 3, 4, 5, 6, 7, 8 and 9. There's no 2."""
    point, kind = defaultdict(set), defaultdict(set)
    for pid, got in final.items():
        for b in got.values():
            if b["point"]: point[b["point"]].add(pid)
            kind[b["visit_type"]].add(pid)
    print(); print({k: len(v) for k, v in sorted(point.items())}); print({k: len(v) for k, v in kind.items()})
    assert sorted(point) == list("13456789") and min(map(len, point.values())) >= 30
    assert {v.item_id for v in library.starting().all("visit type", "2026-06-15")} - {"ASSIST"} <= set(kind) and min(len(v) for v in kind.values()) >= 30          # an assistant's visits count toward the therapy ordered each week

# Hospital stays and returns (HH-656)
def story(*recs, now="2026-06-30T12:00"):
    """A made-up patient made of only these records: (source, key, fields)."""
    p = engine.Patient("X", datetime.fromisoformat(now)); add = lambda s, k, b: p.add(s, k, "North", datetime(2026, 1, 1), b); add("patients", "X", dict(first="Ann", last="Bell", payer_id="PAY-1", status=None))
    for s, k, b in recs: add(s, k, b)
    ag = engine.Agency(p.now, library.starting()); ag.loose.add("payers", "PAY-1", None, datetime(2026, 1, 1), dict(name="Medicare", kind="Medicare")); return {k.split(":", 1)[1]: b for k, b in W.clocks(p, ag)}
SOC = "2026-04-01"          # day 56 is May 26 and day 60 is May 30
start = ("visits", "V1", dict(date=SOC, start=SOC + "T09:00", visit_type="SOC", status="done", discipline="SN", role="RN", staff_id="E1"))
day = lambda n: (date.fromisoformat(SOC) + timedelta(n - 1)).isoformat()
stay = lambda a, z, **k: ("hospital-stays", "S1", {"from": a, "to": z, "kind": "Inpatient", "why": "pneumonia", "expected_back": True, "agency_learned": a, **k})

@pytest.mark.parametrize("n", range(50, 64))
def test_a_return_on_each_day(n):
    """Home on day n. Before day 54 it's a resumption alone. On 54 and 55 both are due. On 56 to 60 one visit can be both. After 60 it's a new start."""
    b = story(start, stay(day(n - 3), day(n)), now=day(n) + "T18:00"); r, new = b.get("resumption:S1"), b.get("first-visit:S1")
    if n > 60: assert new and not r and new["pick"] == W.AGAIN[0] and new["confirm"] and new["due"][:10] == day(n + 2) and "start over" not in new["why"]; return
    assert not new and r["due"][:10] == day(n + 2) and r["state"] == "open"
    assert (r["pick"], r["confirm"]) == ((W.BOTH[0], True) if n >= 56 else (W.BOTH[1], True) if n >= 54 else (None, False))
    w = b[f"recertification:{day(60)}"] if f"recertification:{day(60)}" in b else None
    assert w is None or (w["opens_on"], w["due"][:10]) == (day(56), day(60))

def test_the_returns_in_the_made_up_agency(parts, ag):
    """Every real return in the made-up year, on the evening the patient came home. Days 55 to 61 are all there."""
    seen = Counter()
    for pid, rows in parts.items():
        if not pid: continue
        p = patient(rows, AFTER); starts = sorted(D(v["date"]) for v in p.all("visits") if v["visit_type"] == "SOC" and v["status"] == "done")
        for s in p.all("hospital-stays"):
            if not s["to"] or not starts or s["kind"].lower().startswith("observ"): continue
            soc = max((x for x in starts if x <= D(s["from"])), default=None)
            if not soc: continue
            n = (D(s["to"]) - soc).days + 1; into = (D(s["from"]) - soc).days // 60 * 60; b = clocks(rows, max(s.known("to"), end(D(s["to"]))), ag); r, new = b.get(f"resumption:{s.key}"), b.get(f"first-visit:{s.key}"); k = n - into
            if s["expected_back"] is False or (not r and not new): continue
            assert (new is not None) == (k > 60), (pid, n); seen[k] += 1
            if k > 60: assert new["pick"] == W.AGAIN[0]; continue
            opens = soc + timedelta(into + 55); due = T(r["due"]).date(); assert r["pick"] == (W.BOTH[0] if k >= 56 else W.BOTH[1] if due >= opens else None), (pid, n, r["why"])
            if r["pick"] and r["state"] in ("open", "due soon"): assert r["confirm"], (pid, r["why"])
    near = {n: seen[n] for n in range(53, 65)}; print(near, sum(seen.values())); assert all(seen[n] for n in range(55, 62)) and sum(seen.values()) >= 60

def test_observation_is_never_a_transfer(parts, ag, final):
    n = 0
    for pid, rows in parts.items():
        for s in patient(rows, AFTER).all("hospital-stays") if pid else ():
            if s["kind"].lower().startswith("observ"): b = final[pid]; n += 1; assert b[f"hospital:{s.key}"]["pick"] == W.STAY[0] and f"transfer:{s.key}" not in b and f"resumption:{s.key}" not in b
    print(n); assert n >= 24
    for a, z, why, counts in [("2026-04-10T08:00", "2026-04-11T07:59", "pneumonia", False), ("2026-04-10T08:00", "2026-04-11T08:00", "pneumonia", True), ("2026-04-10", "2026-04-13", "pneumonia", True), ("2026-04-10", "2026-04-11", "pneumonia", None), ("2026-04-10", "2026-04-13", "planned tests", None)]:
        b = story(start, stay(a, z, why=why), now="2026-04-13T12:00"); assert ("transfer:S1" in b) == (counts is True), (a, z)
        if counts is None: assert b["hospital:S1"]["state"] == "can't tell" and b["hospital:S1"]["pick"] is None and b["hospital:S1"]["confirm"] and len(b["hospital:S1"]["choices"]) == 2
        if counts is False: assert b["hospital:S1"]["pick"] == W.STAY[0]

def test_the_clocks_follow_what_a_clinician_decides():
    unsure = lambda *c: story(start, stay("2026-04-10", "2026-04-11", confirmed=list(c)), now="2026-04-12T12:00"); yes, no = W.STAY[1], W.STAY[0]
    b = unsure(yes); assert {"transfer:S1", "resumption:S1"} <= set(b) and not b["hospital:S1"]["confirm"] and b["hospital:S1"]["pick"] == yes
    b = unsure(no); assert "transfer:S1" not in b and b["hospital:S1"]["state"] == "closed" and not b["hospital:S1"]["confirm"]
    b = unsure(yes, no); assert "transfer:S1" not in b and b["hospital:S1"]["pick"] == no          # they changed their mind, and the last answer counts
    b = story(start, stay(day(50), day(57), confirmed=[W.BOTH[0]]), ("assessments", "A1", dict(reason=3, reason_name="Resumption", started=day(58), completed=day(58), role="RN", staff_id="E1")), now=day(59) + "T12:00")
    assert b[f"recertification:{day(60)}"]["state"] == "done on time" and not b["resumption:S1"]["confirm"]
    b = story(start, stay(day(50), day(57), confirmed=[W.BOTH[1]]), ("assessments", "A1", dict(reason=3, reason_name="Resumption", started=day(58), completed=day(58), role="RN", staff_id="E1")), now=day(59) + "T12:00")
    assert b[f"recertification:{day(60)}"]["state"] in ("open", "due soon") and b["resumption:S1"]["state"] == "done on time"
    b = story(start, stay(day(50), day(63), confirmed=[W.AGAIN[1]]), now=day(63) + "T12:00"); assert b["first-visit:S1"]["state"] == "can't tell" and "has to settle it" in b["first-visit:S1"]["why"]

# Each kind of visit's own limit, done in the last minute and a minute or a day too late (HH-657)
aide = lambda d: ("visits", "A" + d, dict(date=d, visit_type="AIDE", status="done", discipline="AIDE", role="AIDE", staff_id="E3")); nurse = lambda d, *also: ("visits", "N" + d, dict(date=d, visit_type="AIDE_SUP" if also else "NURSE", also=[], status="done", discipline="SN", role="RN", staff_id="E1")); pt = lambda d, role="PT": ("visits", "P" + d, dict(date=d, visit_type="THERAPY" if role == "PT" else "ASSIST", status="done", discipline="PT", role=role, staff_id="E2"))
looked = lambda reason, d: ("assessments", f"T{reason}", dict(reason=reason, reason_name="x", started=d, completed=d, role="RN", staff_id="E1")); left = ("after-discharge", "L", dict(discharged="2026-05-07")); paper = lambda kind, d, **k: ("documents", kind + d, dict(kind=kind, dated=d, text="", **k))
order = lambda **k: ("orders", "O1", dict(kind="Plan of care", taken="2026-04-01T10:00", text="", taken_by="E1", **k))
EDGES = {"full-assessment:2026-04-01": ([start], lambda d: looked(1, d), "2026-04-06"), "discharge:2026-05-07": ([start, left], lambda d: looked(9, d), "2026-05-09"),
         "discharge-summary:2026-05-07": ([start, left], lambda d: paper("Discharge summary", d), "2026-05-14"), "transfer:S1": ([start, stay("2026-04-10", None)], lambda d: looked(6, d), "2026-04-12"), "transfer-summary:S1": ([start, stay("2026-04-10", None)], lambda d: paper("Transfer summary", d), "2026-04-14"),
         "resumption:S1": ([start, stay("2026-04-10", "2026-04-15")], lambda d: looked(3, d), "2026-04-17"), "major-change:2026-04-20": ([start, ("documents", "M", dict(kind="Visit note, skilled nursing", dated="2026-04-20", text="Major change: a fall."))], lambda d: looked(5, d), "2026-04-22"),
         "death": ([start, paper("Death record", "2026-04-20")], lambda d: looked(8, d), "2026-04-22"), "notice-of-admission:2026-04-01": ([start], lambda d: ("admission-notices", "NOA", dict(start_of_care=SOC, sent=d, reply="Accepted")), "2026-04-06"),
         "therapy-reassessment:PT:2026-04-02": ([start, pt("2026-04-02")], pt, "2026-05-02"), "aide-supervision:2026-04-03": ([start, nurse("2026-04-30"), aide("2026-04-03"), aide("2026-04-24")], lambda d: nurse(d, "check"), "2026-04-17"),
         "order-signed:O1": ([start], lambda d: order(sent="2026-04-01T11:00", signed=d), "2026-05-01")}
@pytest.mark.parametrize("key", EDGES)
def test_done_on_the_last_day_and_the_day_after(key):
    recs, finish, last = EDGES[key]; late = (date.fromisoformat(last) + timedelta(1)).isoformat(); far = "2026-05-20T12:00"
    b = story(*recs, finish(last), now=far)[key]; assert b["due"] == last + "T23:59" and b["state"] == "done on time", b["why"]
    b = story(*recs, finish(late), now=far)[key]; assert b["state"] in ("done late", "overdue"), b["why"]
    if key == "order-signed:O1": recs = [*recs, order(sent="2026-04-01T11:00")]
    assert story(*recs, now=last + "T23:59")[key]["state"] == "due soon" and story(*recs, now=late + "T00:00")[key]["state"] == "overdue"

def test_48_hours_run_by_the_clock():
    r = lambda **k: ("referrals", "R", dict(received_at="2026-04-01T10:30", home_on=None, ordered_start=None, decided_by="E9", **k)); v = lambda t: ("visits", "V", dict(date=t[:10], start=t, visit_type="SOC", status="done", discipline="SN", role="RN", staff_id="E1"))
    assert story(r(), v("2026-04-03T10:30"))["first-visit"]["state"] == "done on time" and story(r(), v("2026-04-03T10:31"))["first-visit"]["late_by"] == "1 minute"
    o = ("referrals", "R", dict(received_at="2026-04-01T10:30", home_on=None, ordered_start="2026-04-08", decided_by="E9")); assert story(o, v("2026-04-08T16:00"))["first-visit"]["state"] == "done on time" and story(o, v("2026-04-09T08:00"))["first-visit"]["state"] == "done late"

def test_initial_assessment_uses_the_return_time_and_ignores_unrelated_visits():
    referral = ("referrals", "R", dict(received_at="2026-04-01T10:30", home_on="2026-04-01T14:30"))
    visit = lambda key, kind, when: ("visits", key, dict(visit_type=kind, start=when, date=when[:10],
                                                        status="done", discipline="SN", role="RN", staff_id="E1"))
    before = visit("Old", "SOC", "2026-03-31T11:00")
    other = visit("Routine", "NURSE", "2026-04-02T09:00")
    at = visit("Initial", "NOT_ADMITTED", "2026-04-03T14:31")
    b = story(referral, before, other, at)["first-visit"]
    assert b["due"] == "2026-04-03T14:30" and b["late_by"] == "1 minute"
    assert story(referral, other)["first-visit"]["state"] == "overdue"

def test_who_counts_and_who_does_not():
    """An assistant's visit never restarts the therapist's clock. A check by the aide's own helper isn't supervision."""
    b = story(start, pt("2026-04-02"), pt("2026-04-20", "PTA"), pt("2026-05-04", "PTA"), now="2026-05-05T12:00"); assert b["therapy-reassessment:PT:2026-04-02"]["state"] == "overdue" and "1 visit came after the limit" in b["therapy-reassessment:PT:2026-04-02"]["why"] and "therapy-reassessment:PT:2026-04-20" not in b
    lpn = ("visits", "L1", dict(date="2026-04-10", visit_type="AIDE_SUP", also=[], status="done", discipline="SN", role="LPN", staff_id="E5"))
    assert story(start, nurse("2026-04-30"), aide("2026-04-03"), aide("2026-04-24"), lpn, now="2026-04-25T12:00")["aide-supervision:2026-04-03"]["state"] == "overdue"

def test_no_version_no_guess():
    """A limit with nothing in force that day says it can't tell."""
    old = lambda d: tuple(start[:2]) + ({**start[2], "date": d, "start": d + "T09:00"},); p = engine.Patient("X", datetime(2017, 3, 1)); p.add("patients", "X", "North", datetime(2017, 1, 1), dict(payer_id="PAY-1", status=None)); p.add("visits", "V1", "North", datetime(2017, 1, 1), old("2017-01-05")[2])
    b = {k.split(":", 1)[1]: x for k, x in W.clocks(p, engine.Agency(p.now, library.starting()))}; assert b["face-to-face:2017-01-05"]["state"] == "can't tell" and b["face-to-face:2017-01-05"]["due"] is None and "FAITH can't tell" in b["face-to-face:2017-01-05"]["why"]

def test_a_new_version_leaves_older_clocks_alone():
    lib = library.Library([*library.starting().items]); was = lib.at("limit", "transfer-record", "2026-06-01"); assert was.version == 2 and lib.at("limit", "transfer-record", "2026-03-31").version == 1

def test_no_ai_ran(a):
    """All 1,000 worked out again from nothing, and the count of AI calls doesn't move. Other tests may have added to it before."""
    with db.connect(a, "owner") as c: was = c.execute("select count(*) n from ai_use").fetchone()["n"]; c.execute("update worked_state set version = 'none'"); c.execute("delete from worked_out")
    engine.ensure(a)
    with db.connect(a, "owner") as c: assert c.execute("select count(*) n from ai_use").fetchone()["n"] == was and c.execute("select count(distinct patient_id) n from worked_out").fetchone()["n"] > 900
    import ast, os
    here = os.path.dirname(W.__file__)
    for d in (here, os.path.join(os.path.dirname(here), "rules")):
        for f in os.listdir(d):
            if f.endswith(".py"):
                names = {n.name.split(".")[0] for x in ast.walk(ast.parse(open(os.path.join(d, f)).read())) if isinstance(x, ast.Import) for n in x.names} | {(x.module or "").split(".")[0] for x in ast.walk(ast.parse(open(os.path.join(d, f)).read())) if isinstance(x, ast.ImportFrom) and not x.level}
                assert not names & {"requests", "urllib", "http", "socket", "anthropic", "openai", "subprocess"}, (f, names)
