"""Separate checks on visit evidence and controlled office referrals."""
from collections import Counter
from datetime import datetime

import pytest

from faith.engine import flags
from faith.areas.assurance import record_check
from scorer import first_visit_audit as audit
from scorer.office_replay import assign
from scorer.office_trial import trial


def test_reference_clock_includes_return_time_and_ordered_day():
    ref = dict(received_at="2026-02-10T09:30")
    assert audit.deadline(ref) == datetime(2026, 2, 12, 9, 30)
    assert audit.deadline(dict(ref, home_on="2026-02-10T14:00")) == datetime(2026, 2, 12, 14)
    assert audit.deadline(dict(ref, home_on="2026-02-12")) == datetime(2026, 2, 14, 23, 59)
    assert audit.deadline(dict(ref, ordered_start="2026-02-17")) == datetime(2026, 2, 17, 23, 59)


def test_reference_finds_missing_and_wrong_alerts_even_when_totals_match():
    refs = [dict(patient_id=p, received_at="2026-02-10T09:30", decision="Accepted") for p in "ABCD"]
    refs[3]["decision"] = "Declined"
    def seen(p, time, kind="SOC", status="done"):
        return dict(patient_id=p, start="2026-02-12T" + time, visit_type=kind, status=status)
    visits = [seen("A", "09:31", "NOT_ADMITTED"), seen("A", "09:25", "NURSE"),
              seen("B", "10:30"), seen("B", "09:30"), seen("C", "09:00", status="scheduled")]
    last = datetime(2026, 2, 15)
    a = audit.compare(refs, visits, {"B", "C"}, last)
    assert a["declined"] == 1
    assert a["counts"] == dict(kind="first_visit_late", planted=2, caught=1, missed=1, false=1)
    assert audit.compare(refs, visits, set(), last)["counts"]["missed"] == 2
    with pytest.raises(ValueError):
        audit.compare(refs + refs, visits, set(), last)
    with pytest.raises(ValueError, match="lacks its time"):
        audit.compare(refs, [dict(visits[0], start=None)], set(), last)
    prior = dict(visits[0], start="2026-02-09T10:00")
    assert audit.compare(refs[:1], [prior, *visits], {"A"}, last)["counts"]["caught"] == 1
    early = dict(visits[0], start="2026-02-10T08:00")
    assert audit.compare(refs[:1], [early], set(), last)["conflicting_times"] == 1


def test_an_audit_cannot_replace_key_counts_or_attach_to_the_wrong_run(tmp_path, monkeypatch):
    path = tmp_path / "scores.csv"
    path.write_text(
        "at,after_commit,what,note,kind,planted,caught,missed,false\n"
        "1,a,flags,earlier,first_visit_late,10,10,0,10\n"
        "1,a,record audit,earlier,first_visit_late,20,19,1,1\n"
        "1,a,record audit,earlier,missed_with_a_reason,15,14,1,\n"
        "2,b,flags,later,first_visit_late,10,9,1,11\n"
        "3,c,record audit,orphan,first_visit_late,20,20,0,0\n", encoding="utf-8")
    monkeypatch.setattr(flags, "RESULTS", str(path))
    first, last = flags.runs()
    assert "confirmed 19 of 20" in record_check(first, "first_visit_late")
    assert "14 of 15 patients" in record_check(first, "ordered_visit_not_made")
    assert not record_check(last, "first_visit_late")
    score = flags.last_scores()["first_visit_late"]
    assert score["caught"] == 9 and score["false"] == 11
    assert flags.state("first_visit_late", score, [])["low"] == ["the key"]


@pytest.mark.parametrize("seed", [23, 401])
@pytest.mark.parametrize("null", [True, False])
def test_controlled_offices_detect_both_patterns_independently(seed, null):
    counts = trial(seed, null=null)
    assert counts["packets_caught"] == (0 if null else 4)
    assert counts["acuity_caught"] == (0 if null else 3)
    assert not any(counts[k] for k in ("packets_missed", "packets_false", "acuity_missed", "acuity_false",
                                       "acuity_called_poor", "poor_called_sicker"))


def test_replay_preserves_volume_and_branch_without_using_measured_outcomes():
    records = [dict(branch=b, patient_id=f"{b}-{i}", office_id=f"{b}-{i // 20}",
                    reason="several unstable conditions" if i < 16 else "other")
               for b in "ABCD" for i in range(80)]
    route, targets = assign(records, 9)
    assert len(targets) == 3
    assert Counter(route.values()) == Counter(r["office_id"] for r in records)
    assert all(route[r["patient_id"]].startswith(r["branch"]) for r in records)
    high = Counter(route[r["patient_id"]] for r in records if r["reason"] != "other")
    assert all(high[t] == 14 for t in targets)
    assert assign([dict(r, outcome="changed") for r in records], 9) == (route, targets)
    assert not assign(records, 9, control=True)[1]
