"""HH-658 and HH-661: which kinds of skilled need each record supports, with the words behind each one. And HH-659, HH-660: each ends by itself."""
import csv, functools, json, os, re
from collections import Counter, defaultdict
from datetime import datetime
import pytest
from faith import db, engine, schema, store
from faith.engine import needs as N
from faith.rules import library

KIND = "skilled-need-on-a-patient"
REAL = {r["need"] for r in csv.DictReader(open(os.path.join(schema.ROOT, "registers", "SKILLED-NEEDS.csv"), encoding="utf-8"))} - {"fits_nothing"}
AFTER, MIDDLE = "2027-03-01T00:00", "2026-06-16T10:30"
READS = "patients referrals documents visits visit-entries orders supplies staff practitioners".split()

@pytest.fixture(scope="module")
def at(a):
    """Every patient's needs at one moment, worked out from the records as they were loaded, so other tests can't change them."""
    with db.connect(a, "owner") as c:
        rows = c.execute("select part_id, source, record_key, patient_id, branch, known_at, body from part where batch_id = 1 and source = any(%s) order by known_at, part_id", (READS,)).fetchall()
    rows = [(r["known_at"], r["part_id"], r["source"], r["record_key"], r["patient_id"], r["branch"], r["body"]) for r in rows]
    @functools.lru_cache
    def go(now):
        ag = engine.build(rows, datetime.fromisoformat(now), library.starting())
        return ag, {p.id: [b for _, b in N.needs(p, ag)] for p in ag.patients.values()}
    return go

def test_each_of_the_17_kinds_is_found(at):
    ag, got = at(AFTER); n = Counter(b["kind"] for v in got.values() for b in v)
    print(); [print(f"{c:5} {k}") for k, c in n.most_common()]
    assert len(got) == 1000 and all(got.values()) and len(REAL) == 17
    assert set(n) == REAL | {"fits_nothing"} and min(n.values()) >= 30

def test_every_need_has_the_contracts_fields_and_is_in_the_library(at):
    lib = library.starting()
    for now in (MIDDLE, AFTER):
        ag, got = at(now); keys = [b["need_id"] for v in got.values() for b in v]
        assert len(keys) == len(set(keys))
        for p, v in got.items():
            for b in v:
                assert set(b) == store.FIELDS[KIND] and b["patient"] == p
                assert b["ends_when"] == lib.need(b["kind"], ag.today).data["stops"]
                assert b["discipline"] and (b["last_shown"] is None or ag.patients[p].get("visits", b["last_shown"])["status"] == "done")
    assert {n for n, *_ in N.WORDS} == REAL | {"any"}

def test_the_words_are_in_the_record_and_the_clock_hides_the_rest(at):
    """Every passage is really there, in what was known that morning, and nothing comes from later."""
    for now in ("2026-02-20T09:00", "2026-04-10T12:00", MIDDLE, AFTER):
        ag, got = at(now); seen = 0
        for p, v in got.items():
            for b in v:
                assert b["findings"], b["need_id"]; real = 0
                for f in b["findings"]:
                    r = ag.patients[p].get(f["source"], f["key"]); assert r and r.first_known <= ag.now and f["date"] <= now[:10], (b["need_id"], f)
                    if f["words"] == N.VISIT["DISC_DC"]: assert r["visit_type"] == "DISC_DC"; continue
                    body = json.dumps(r.body, ensure_ascii=False); assert json.dumps(f["words"], ensure_ascii=False)[1:-1] in body, (b["need_id"], f); real += 1
                assert real; seen += real
        print(now, len(got), "patients,", seen, "passages checked")
    early, late = at("2026-02-20T09:00")[1], at(AFTER)[1]
    assert 0 < len(early) < 300 and len(late) == 1000

def test_needs_end_when_the_record_says_so(at):
    ag, got = at(AFTER)
    assert all(b["state"] == ("Waiting for a reviewer" if b["kind"] == "fits_nothing" else "Ended") for v in got.values() for b in v)     # everyone has left by then
    n = Counter()
    for now, p, v in ((now, p, v) for now in ("2026-04-10T12:00", MIDDLE, "2026-07-01T12:00", "2026-07-20T12:00") for p, v in at(now)[1].items()):
        pt = at(now)[0].patients[p]; b = {x["kind"]: x for x in v}
        if pt.info["status"]: continue          # still on service, so only the record can end a need
        notes = [d["text"] for d in sorted(pt.all("documents"), key=lambda d: (d["dated"], d.key)) if (d["kind"] or "").startswith("Visit note, skilled")]
        closed, last = any("wound is fully closed" in x for x in notes), notes[-1] if notes else ""
        if closed and "wound_care" in b: n["wound closed"] += 1; assert b["wound_care"]["state"] == "Ended" and "closed" in b["wound_care"]["findings"][-1]["words"], p
        if closed and "Taught" in last: n["and new teaching goes on"] += 1; assert b["teaching"]["state"] == "Active", p
        if any("nothing left to teach" in x for x in notes): n["nursing goals met"] += 1; assert all(x["state"] == "Ended" for x in v if x["discipline"] == "Nurse"), p
        if "Cleaned, packed and dressed the wound" in last: n["wound still open"] += 1; assert b["wound_care"]["state"] == "Active", p
        for d in {x["discipline"] for x in pt.all("visits") if x["visit_type"] == "DISC_DC" and x["status"] == "done"} & {d for d, k in N.THERAPY.items() if k in b}: n["therapist finished"] += 1; assert b[N.THERAPY[d]]["state"] == "Ended", p
    print(dict(n)); assert len(n) == 5

def test_no_improvement_never_ends_a_need(at):
    """HH-660. Notes that say she's losing ground or holding steady leave the need where it was."""
    ag, got = at(MIDDLE); n = 0
    for p, v in got.items():
        pt = ag.patients[p]; b = {x["kind"]: x for x in v}
        flat = [d for d in pt.all("documents") if d["visit_id"] and re.search("slowly losing ground|holding steady|Keeping function is the goal", d["text"])]
        if not pt.info["status"] and flat and "fits_nothing" not in b: n += 1; assert any(x["state"] == "Active" for x in v), p
    assert n > 50

def test_what_fits_nothing_goes_to_a_person(at):
    """HH-661. All 32 are named that way, none is matched to a need, and each shows what the visits are for."""
    ag, got = at(AFTER); odd = {p: v for p, v in got.items() if any(b["kind"] == "fits_nothing" for b in v)}
    assert len(odd) == 32 and all(len(v) == 1 and v[0]["decided_by"] is None for v in odd.values())
    assert all(any("Purpose:" in f["words"] for f in v[0]["findings"]) for v in odd.values())
    for now in ("2026-02-20T09:00", "2026-04-10T12:00", MIDDLE):          # and it's never a passing answer on the way to a real one
        assert all((b["kind"] == "fits_nothing") == (p in odd) for p, v in at(now)[1].items() for b in v)

# A nurse writes it her own way. None of these lines is in the made-up agency
SAYS = """order|observation|SN for skilled observation and assessment of cardiac status.
note|observation|Notified Dr. Cole of new leg swelling and shortness of breath.
note|observation|Pulse 118 and irregular, above the ordered call limit.
order|observation|Begin a new heart medicine and watch her response.
order|teaching|Instruct patient and daughter in low salt diet.
note|teaching|Showed her how to use the inhaler with a spacer.
order|managing_plan|RN management and evaluation of the plan of care.
note|managing_plan|Changed the aide plan after two skipped meals and a new skin tear.
order|injection_iv|Administer vancomycin 1 g IV every 12 hours via PICC line.
note|injection_iv|Heparin 5000 units given under the skin of the abdomen.
order|oral_medicines|Nurse to watch for side effects of eleven medicines after kidney injury.
note|wound_care|Sacral wound measures 3.2 x 2.1 x 0.8 cm with yellow slough.
order|wound_care|Cleanse sacral pressure ulcer with saline and pack with gauze.
order|catheter|Replace Foley catheter every 30 days and as needed.
note|catheter|Changed the suprapubic catheter without trouble.
note|ostomy|Changed the ileostomy appliance, skin intact.
order|tube_airway|Tracheostomy care and suctioning as needed.
note|tube_airway|Checked PEG tube placement and residual before the feeding.
order|oxygen|Begin oxygen at 2 liters by nasal cannula.
order|heat_treatment|Warm moist heat to left forearm four times a day.
note|rehab_nursing|Bladder training, voided every 3 hours on schedule.
order|psychiatric_nursing|Mental health nurse twice a week for bipolar illness.
order|physical_therapy|PT to evaluate and treat for gait and balance.
order|occupational_therapy|OT evaluate and treat for bathing and dressing.
order|speech_therapy|Speech-language pathology evaluation for aphasia.
order|maintenance_therapy|PT to carry out a maintenance program to slow decline in multiple sclerosis.
order|injection_iv -catheter|Change the dressing on the central line catheter every week, IV therapy daily.
note|-wound_care|Hip incision 6 x 1 cm, edges together.
note|-teaching|She was not taught anything new today.
order||Moist heat for comfort at bedtime.
note||Skin whole, no open areas.
note||Filled the pill box for the week.
note||The wound is not healed.
note||The aide follows the plan.
note||Dressing dry and in place.
order||Weekly blood draws and nothing else.
order||The family was already trained on dialysis at the center.
order||Home health aide for bathing twice a week."""
@pytest.mark.parametrize("line", SAYS.split("\n"))
def test_other_ways_of_saying_it(line):
    look, need, s = line.split("|"); got = {n for n, m, *_ in N.matches(look, None, re.sub(r"\d", "0", s.lower())) if m != "backs up"}
    yes = {n for n in need.split() if n[0] != "-"}; no = {n[1:] for n in need.split() if n[0] == "-"}
    assert yes <= got and not no & got if need else not got

def made_up(visits, order="Skilled nursing 2 a week. Purpose: pack the open wound and teach the diet."):
    """One patient with one order and these visits: (day, discipline, note)."""
    now = datetime(2026, 6, 16, 10); p = engine.Patient("X", now); add = lambda s, k, **b: p.add(s, k, "North", now, b)
    add("patients", "X", first="Ann", last="Bell", status=None); add("orders", "O1", kind="Plan of care", taken="2026-06-01", text=order)
    for i, (d, who, text) in enumerate(visits):
        add("visits", f"V{i}", date=d, discipline=who, visit_type="NURSE", status="done"); add("documents", f"D{i}", visit_id=f"V{i}", kind="Visit note", dated=d, text=text)
    return {b["kind"]: b for _, b in N.needs(p, engine.Agency(now, library.starting()))}

def test_each_need_is_followed_by_itself():
    """HH-659."""
    b = made_up([]); assert {k: x["state"] for k, x in b.items()} == {"wound_care": "Waiting for the first visit", "teaching": "Waiting for the first visit"} and b["teaching"]["last_shown"] is None
    b = made_up([("2026-06-02", "SN", "Packed the wound. Taught the low salt diet."), ("2026-06-05", "SN", "Packed the wound.")])
    assert (b["wound_care"]["state"], b["wound_care"]["last_shown"], b["teaching"]["state"], b["teaching"]["last_shown"]) == ("Active", "V1", "Not shown lately", "V0")
    b = made_up([("2026-06-02", "SN", "Packed the wound."), ("2026-06-05", "SN", "The wound is closed. Taught the low salt diet.")]); assert (b["wound_care"]["state"], b["teaching"]["state"]) == ("Ended", "Active")
    b = made_up([("2026-06-02", "SN", "The wound is closed."), ("2026-06-05", "SN", "It opened again. Packed the wound.")]); assert b["wound_care"]["state"] == "Active"
    b = made_up([("2026-06-02", "SN", "Wound 2 x 3 cm, not closed. Next: pack the wound.")]); assert b["wound_care"]["state"] == "Active"
    b = made_up([("2026-06-02", "SN", "Packed the wound."), ("2026-06-05", "SN", "Checked vital signs. Next: wound packed again Friday.")]); assert b["wound_care"]["state"] == "Not shown lately"
    b = made_up([("2026-06-02", "SN", "Sat with him.")], "Purpose: a nurse to sit with him while the family works."); assert list(b) == ["fits_nothing"] and b["fits_nothing"]["state"] == "Waiting for a reviewer"

def test_a_need_nobody_is_ordered_for_says_so():
    """An order that asks for nursing work and sends only a therapist. It isn't waiting for a visit, because none is coming."""
    now = datetime(2026, 6, 16, 10); p = engine.Patient("X", now); add = lambda s, k, **b: p.add(s, k, "North", now, b)
    add("patients", "X", first="Ann", last="Bell", status=None); add("referrals", "R", received_at="2026-06-01T09:00", reason="hip fracture repair", disciplines=["PT"])
    add("orders", "O1", kind="Plan of care", taken="2026-06-02", text="PT to evaluate and treat. Purpose: check the incision and teach the new blood thinner.", frequencies=[dict(discipline="PT", visits_a_week=2, weeks=4)])
    go = lambda: {b["kind"]: b["state"] for _, b in N.needs(p, engine.Agency(now, library.starting()))}
    assert go() == {"observation": N.NOBODY, "teaching": N.NOBODY, "physical_therapy": "Waiting for the first visit"}
    add("orders", "O2", kind="Change of plan", taken="2026-06-03", text="Add nursing.", frequencies=[dict(discipline="SN", visits_a_week=1, weeks=2)]); assert go()["teaching"] == "Waiting for the first visit"

def test_a_nurse_sees_her_patients_and_a_scheduler_sees_none(a, staff):
    engine.ensure(a); nurse, desk = staff("RN").row, staff("Scheduler").row
    with db.as_person(a, nurse["person_id"]) as c: rows = store.worked(c, KIND); mine = {r["patient_id"] for r in c.execute("select distinct patient_id from record where source = 'visits'")}
    assert rows and all(set(r["body"]) == store.FIELDS[KIND] for r in rows) and {r["patient"] for r in rows} <= mine and len(mine) < 1000
    with db.as_person(a, desk["person_id"]) as c: assert not store.worked(c, KIND)
