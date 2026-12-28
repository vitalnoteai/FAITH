"""Check the office benchmark design independently of FAITH's predictions."""
import runpy
import subprocess
import sys
from collections import Counter
from copy import deepcopy
from types import SimpleNamespace

import pytest

from scorer import referral_benchmark as bench
from scorer import score


@pytest.fixture
def plan(monkeypatch):
    # Only the generator's public recipe. Keep its short import names local.
    bank = SimpleNamespace(**runpy.run_path(str(bench.BUILD / "bank.py")))
    monkeypatch.setitem(sys.modules, "bank", bank)
    a = runpy.run_path(str(bench.BUILD / "agency.py"))
    return a["PL"], a["OFF"], a["TPL"]


def test_assignment_is_reproducible_and_independent_of_packet_faults(plan):
    patients, offices, templates = plan
    before = deepcopy(patients)
    route, report = bench.routes(*plan)
    assert patients == before
    assert (route, report) == bench.routes([dict(p, plants=set()) for p in patients], offices, templates)
    assert route != bench.routes(*plan, seed=bench.SEED + 1)[0]
    assert report["rerouted"] == sum(route[p["id"]] != p["office"] for p in patients)
    assert report["version"] == "referrals-v2"


@pytest.mark.parametrize("seed", [bench.SEED, 0, 1])
def test_exposure_is_present_before_intake_without_changing_poor_senders(plan, seed):
    patients, offices, templates = plan
    route, report = bench.routes(*plan, seed=seed)
    totals = Counter(route.values())
    falling = Counter(route[p["id"]] for p in patients if templates[p["tpl"]]["traj"] == "decline")
    assert set(totals) == set(offices) and len(totals) == 25
    assert len(route) == report["referrals"] == 1000
    assert sum(falling.values()) == report["decline"] == 104
    for k, o in offices.items():
        if o["patients"] == "Sicker than most":
            assert (falling[k], totals[k]) == (17, 25)
        else:
            assert falling[k] / totals[k] < 17 / 25
    for p in patients:
        before, after = offices[p["office"]], offices[route[p["id"]]]
        assert after["branch"] == p["branch"]
        if templates[p["tpl"]]["hosp"]:
            assert after["kind"] in {"Hospital", "Surgeon office", "Rehab center"}
        if p["event"] == "story" or "Poor" in (before["packets"], after["packets"]):
            assert p["office"] == route[p["id"]]


def test_insufficient_exposure_fails_instead_of_changing_the_design(plan):
    patients, offices, templates = plan
    no_decline = {k: dict(v, traj="stable") for k, v in templates.items()}
    with pytest.raises(ValueError, match="Insufficient eligible"):
        bench.routes(patients, offices, no_decline)


def test_scoring_rechecks_the_loaded_mix_even_when_global_counts_match(plan):
    patients, offices, templates = plan
    route, _ = bench.routes(*plan)
    high = {k for k, o in offices.items() if o["patients"] == "Sicker than most"}
    referrals = [dict(patient_id=p["id"], referral_id=f"r{p['id']}", office_id=route[p["id"]],
                      reason=templates[p["tpl"]]["label"]) for p in patients]
    assert score.validate_mix(referrals, set(offices), high) == Counter(route.values())
    with pytest.raises(ValueError, match="distinct"):
        score.validate_mix(referrals[:-1] + [referrals[0]], set(offices), high)
    falling = next(r for r in referrals if r["office_id"] in high and r["reason"] in
                   ("airway tube needing suction", "several unstable conditions", "advanced dementia with weight loss"))
    other = next(r for r in referrals if r["office_id"] not in high and r["reason"] == "hip fracture repair")
    falling["reason"], other["reason"] = other["reason"], falling["reason"]
    with pytest.raises(ValueError, match="17 declining"):
        score.validate_mix(referrals, set(offices), high)


def test_matching_totals_cannot_hide_a_swap_between_the_two_groups():
    packet, acuity = {"a", "b", "c", "d"}, {"e", "f", "g"}
    got = {k: dict(packet=dict(stands_out=k in packet), episodes=dict(
        finished=8, shown=False, sicker=k in acuity)) for k in "abcdefgh"}
    assert all(not row["missed"] and not row["false"] for row in score.count_offices(got, packet, acuity))
    got["a"], got["e"] = got["e"], got["a"]
    rows = score.count_offices(got, packet, acuity)
    assert [(r["missed"], r["false"]) for r in rows[:2]] == [(1, 1), (1, 1)]
    assert rows[2]["missed"] == 1
    got["h"]["episodes"]["shown"] = True
    assert score.count_offices(got, packet, acuity)[3]["missed"] == 1


def test_output_never_overwrites_or_extends_the_original(tmp_path):
    for path in (tmp_path, bench.BUILD.parent / "another-year"):
        result = subprocess.run([sys.executable, "-I", bench.__file__, str(path)], capture_output=True, text=True)
        assert result.returncode == 2 and "new directory outside" in result.stderr


def test_mismatched_documents_or_representatives_prevent_publication():
    refs, faxes, promises = ("operations/" + name + ".jsonl" for name in ("referrals", "faxes", "promises"))
    rows = {refs: [dict(patient_id="p", office_id="o", ordering_practitioner="d",
                        following_practitioner="d", rep="representative")],
            faxes: [dict(patient_id="p", direction="In", from_office="o", route="fax")],
            promises: [dict(patient_id="p", rep="representative")]}
    a = SimpleNamespace(W=SimpleNamespace(rows=rows), OFF={"o": dict(kind="Clinic", rep="representative", route="fax")},
                        DOCS=[dict(practitioner_id="d", office_id="o"), dict(practitioner_id="other", office_id="z")])
    bench.check_links(a, {"p": "o"})
    for table, field in ((refs, "ordering_practitioner"), (refs, "rep"), (faxes, "from_office"), (promises, "rep")):
        bad = deepcopy(a)
        bad.W.rows[table][0][field] = "other"
        with pytest.raises(ValueError):
            bench.check_links(bad, {"p": "o"})
