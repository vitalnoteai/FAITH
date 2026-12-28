"""HH-703 and HH-704. Invented referrals, independent of the agency and its scorer."""
from collections import defaultdict
from datetime import datetime

from faith.engine import Agency, Patient, Row, partners


def packets(conditions, branches=None):
    """Each office sends 30 packets. The condition gives the arrival and current checks."""
    ag = Agency(datetime(2026, 12, 1), None)
    made = defaultdict(list)
    for office, condition in conditions.items():
        branch = (branches or {}).get(office, "West")
        ag.loose.add("referral-offices", office, branch, ag.now, dict(name=office, branch=branch))
        for i in range(30):
            key = f"{office}-{i}"
            ag.patients[key] = Patient(key, ag.now)
            hospital, first, now = condition(i)
            pages = [dict(kind="Hospital medicine list")] if hospital else []
            at = ag.now.isoformat()
            made["referral"].append(Row(key, key, branch, dict(
                came_from=dict(office=dict(id=office), referring=None, will_sign=None),
                arrived=dict(landed=at, at=at), status="waiting", promised=None,
                why_home="Same reason", pages=pages)))
            check_id = key + "-medicines"
            made["referral-check"].append(Row(check_id, key, branch, dict(
                referral=key, check_id=check_id, at_arrival=first, result=now)))
    return {k: body["packet"] for k, _, _, body in partners.offices(ag, made)}


def test_all_arrival_gaps_stay_in_history_but_only_confirmed_unresolved_ones_stand_out():
    result = packets({
        "still": lambda _: (True, "not met", "not met"),
        "fixed": lambda _: (True, "not met", "met"),
        "uncertain": lambda _: (True, "can't tell", "can't tell"),
        "later": lambda _: (True, "met", "not met"),
        "clear": lambda _: (True, "met", "met"),
    })
    for office, p in result.items():
        assert p["arrived"] == 30
        assert p["complete"] == (30 if office in {"clear", "later"} else 0)
        assert p["unresolved"] == (30 if office == "still" else 0)
        assert p["stands_out"] == (office == "still")
    fixed = result["fixed"]["missing"][0]
    assert fixed["count"] == len(fixed["referrals"]) == 30 and fixed["unresolved"] == 0


def test_hospital_paperwork_is_compared_only_with_other_hospital_paperwork():
    def hospital(i):
        value = "not met" if i < 20 else "met"
        return True, value, value
    home = lambda _: (False, "met", "met")
    result = packets(dict(east=hospital, south=hospital, north=home, west=home))
    assert result["east"]["unresolved"] == 20
    assert not any(p["stands_out"] for p in result.values())


def test_a_branch_pattern_is_not_attributed_to_individual_offices():
    missing = lambda _: (False, "not met", "not met")
    clear = lambda _: (False, "met", "met")
    branches = {"one": "East", "two": "East"}
    sources = {"one": missing, "two": missing, "three": clear, "four": clear}
    same = packets(sources, branches)
    assert same["one"]["unresolved"] == same["two"]["unresolved"] == 30
    assert not any(p["stands_out"] for p in same.values())
    distinct = packets(dict(sources, two=clear), branches)
    assert {k for k, p in distinct.items() if p["stands_out"]} == {"one"}
    assert not packets(dict(sources, two=clear), {"one": "East"})["one"]["stands_out"]


def test_higher_risk_reasons_are_counted_once_and_rare_reasons_are_left_out():
    refs, ends = [], []
    for office in ("one", "two", "three", "four", "five", "six", "seven"):
        reasons = (["loss", "hospital", "both"] * 10 + ["gain"] * 5 if office == "one"
                   else ["loss", "hospital", "both"] + ["gain"] * 32)
        for reason in reasons + [office, None]:
            referral = dict(office=office, reason=reason)
            refs.append(referral)
            ends.append(dict(referral=referral, change=-5 if reason in {"loss", "both"} else 3,
                             bad=reason in {"hospital", "both"}))
    expected = {"one": dict(here=30, of=35, elsewhere=18, of_elsewhere=210)}
    assert partners.heavier(refs, ends) == expected
    # Changing this office's own results cannot make its case mix easier.
    for x in ends:
        if x["referral"]["office"] == "one": x.update(change=5, bad=False)
    assert partners.heavier(refs, ends) == expected
    assert partners.heavier(refs, []) == {}


def test_an_offices_own_adverse_outcomes_cannot_make_its_referrals_look_sicker():
    refs, ends = [], []
    for office in ("first", "second", "third"):
        for i in range(60):
            reason = "A" if office == "first" or i < 5 else "B"
            referral = dict(office=office, reason=reason)
            refs.append(referral)
            ends.append(dict(referral=referral, change=-10 if office == "first" else 4,
                             bad=office == "first"))
    assert partners.heavier(refs, ends) == {}
