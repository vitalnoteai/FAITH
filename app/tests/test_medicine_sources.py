"""Synthetic comparison of prescriber lists, patient reports, and pharmacy evidence."""
from datetime import datetime
import pytest
from faith import engine
from faith.reading import packet
from faith.rules import library
from test_step3_checks import Packet


@pytest.mark.parametrize("label, canonical, dose", [
    ("polyethylene glycol 3350", "polyethylene glycol", "17 g"),
    ("PEG 3350", "polyethylene glycol", "8.5 g"),
    ("insulin 70/30", "insulin 70/30", "10 units"),
    ("lisinopril", "lisinopril", "10 mg"),
])
def test_numbers_in_names_and_doses_are_preserved(label, canonical, dose):
    words = f"{label} {dose} daily. active."
    m, = packet.read(words, "Hospital medicine list")["medicines"]
    assert (m["name"], m["medicine"], m["dose"], m["often"], m["words"]) == (label, canonical, dose, "daily", words)


@pytest.mark.parametrize("kind", ["Patient medicine list", "Pharmacy profile"])
def test_reports_have_their_own_source_even_without_a_kind(kind):
    page = packet.read(kind + "\nlisinopril 10 mg daily. active.\naspirin 81 mg daily. unknown.")
    assert page["kind"] == kind
    assert [m["reported"] for m in page["medicines"]] == ["active", "unknown"]


PILL = "lisinopril 10 mg daily"
AT = "2026-06-02T11:11"


def sources(status="active"):
    w = Packet()
    for kind in ("Hospital medicine list", "Office medicine list"):
        w.page(kind, f"{PILL}. {status}.", dated="2026-06-02")
    return w.put("patients", "MU-9001", dict(status="On service"))


def work(w, now="2026-06-02T12:00"):
    ag = engine.build(sorted(w.rows), datetime.fromisoformat(now), library.starting())
    engine.work(ag)
    p = ag.patients["MU-9001"]
    assert not p.bad
    flags = [r.body for r in p.made["mismatch-referral"] if r.body["flag"] == "medicine_lists_disagree"]
    tasks = [r.body for r in p.made["need-line"] if r.body["kind"] in ("medicine", "medicine-report")]
    return flags, tasks, [r.body for r in p.made["medicine-line"]]


@pytest.mark.parametrize("status,source,report,phrase", [
    ("active", "Patient medicine list", "lisinopril 5 mg daily. active.", "patient reports lisinopril 5 mg"),
    ("active", "Patient medicine list", PILL + ". unavailable. None at home.", "no supply"),
    ("active", "Pharmacy profile", "lisinopril 20 mg daily. dispensed.", "pharmacy reports lisinopril 20 mg"),
    ("stopped", "Pharmacy profile", PILL + ". dispensed. Refill after stop.", "dispensing"),
    ("active", "Patient medicine list", PILL + ". stopped.", "as stopped"),
])
def test_differences_cite_source_and_have_a_single_owner(status, source, report, phrase):
    w = sources(status).page(source, report, dated=AT[:10], at=AT)
    assert work(w, "2026-06-02T11:10") == ([], [], [])
    (flag,), (task,), meds = work(w)
    assert flag["opened_at"] == AT and flag["who"] == "The nurse with the prescriber"
    assert phrase in task["why"] and task["record"] == ["documents", "D3"]
    assert flag["pages"][0]["words"] == report and flag["pages"][0]["kind"] == source
    assert task["closed_by"]["needs"] and "RN" in task["jobs"] and not meds


@pytest.mark.parametrize("provider,report", [
    ("active", "lisinopril 0.01 g every day. active."),
    ("active", PILL + ". unknown. Unsure if taken."),
    ("active", PILL + ". active. Refill on file."),
    ("stopped", PILL + ". unknown. Bag unopened."),
])
def test_a_refill_an_unknown_or_rewording_is_not_a_conflict(provider, report):
    w = sources(provider).page("Pharmacy profile", PILL + ". active. Refill on file.", dated=AT[:10], at=AT)
    w.page("Patient medicine list", report, dated=AT[:10], at=AT)
    assert work(w) == ([], [], [])


def test_older_history_cannot_override_current_evidence():
    w = sources().page("Patient medicine list", "lisinopril 5 mg daily. active.", dated="2026-06-01", at=AT)
    assert work(w) == ([], [], [])


@pytest.mark.parametrize("report", ["aspirin 81 mg daily. active.", PILL + ". unknown.", "lisinopril"])
def test_a_partial_or_indeterminate_update_cannot_close_a_discrepancy(report):
    w = sources().page("Patient medicine list", "lisinopril 5 mg daily. active.", dated=AT[:10], at=AT)
    w.page("Patient medicine list", report, dated=AT[:10], at="2026-06-02T11:30")
    (flag,), (task,), meds = work(w)
    assert flag["opened_at"] == AT and flag["closed_by"] is None
    assert task["record"] == ["documents", "D3"]
    w.page("Patient medicine list", PILL + ". active.", dated=AT[:10], at="2026-06-02T11:45")
    (flag,), tasks, _ = work(w)
    assert not tasks and flag["closed_by"]["doc_id"] == "D5"


@pytest.mark.parametrize("kind", ["Office medicine list", "Patient medicine list", "Pharmacy profile"])
def test_equal_number_with_different_dose_dimensions(kind):
    w = sources().page(kind, "lisinopril 10 ml daily. active.", dated=AT[:10], at=AT)
    (flag,), _, _ = work(w)
    assert "10 ml" in flag["sentence"] and "10 mg" in flag["sentence"]


@pytest.mark.parametrize("status", ["unknown", "unavailable", "stopped", "active"])
def test_report_only_high_risk_requires_affirmative_evidence_and_a_task(status):
    w = sources().page("Patient medicine list", f"warfarin 1 mg daily. {status}.", dated=AT[:10], at=AT)
    flags, tasks, meds = work(w)
    if status == "active":
        assert len(flags) == len(tasks) == 1 and "warfarin" in tasks[0]["why"]
        assert tasks[0]["record"] == ["documents", "D3"]
    else: assert not flags and not tasks


def test_settled_with_prescriber_then_a_new_report_reopens_once():
    w = sources().put("medicines", "L", dict(name="lisinopril", medicine=PILL, on_hospital_list=True, on_office_list=True))
    w.page("Patient medicine list", PILL + ". unavailable.", dated=AT[:10], at=AT)
    (flag,), (task,), (m,) = work(w)
    assert task["record"] == ["medicines", "L"] and m["opened_at"] == AT
    assert m["state"] == "open" and m["home"] is None and not m["dose"]
    assert m["hospital"]["on"] and m["office"]["on"] and m["report"]["pages"][0]["doc_id"] == "D3"
    at = "2026-06-02T11:30"
    w.put("medicines", "L", dict(settled=dict(at=at, who_said="Dr. Test", words="Supply confirmed", what="keep")), at=at)
    (flag,), tasks, (m,) = work(w)
    assert flag["closed_at"] == at and m["state"] == "settled" and not tasks
    later = "2026-06-02T11:45"
    w.page("Patient medicine list", "lisinopril 20 mg daily. active.", dated=later[:10], at=later)
    (flag,), (task,), (m,) = work(w)
    assert m["again"] == flag["opened_at"] == later
    assert m["state"] == "open" and "20 mg" in task["why"] and m["home"] is None
