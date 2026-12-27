"""HH-719. What the outside exam's own reader showed FAITH was missing: ways an office writes how often, a score with a zero in front, and an approval the plan hasn't answered. No agency is needed."""
import pytest
from faith import timing
from faith.engine import visits
from faith.reading import packet

@pytest.mark.parametrize("line, often", [
    ("PT 1 time per week", [(1, None)]), ("OT 1wk9", [(1, 9)]), ("SN 3wk2 2wk3 1wk4", [(3, 2), (2, 3), (1, 4)]), ("PT 1 time a week for 6 weeks", [(1, 6)]), ("SN 2w4, 1w2", [(2, 4), (1, 2)]), ("PT 3x/wk x 4wks", [(3, 4)]), ("SN twice weekly for 3 weeks", [(2, 3)]), ("SN daily for 5 days", [(7, None)]),
    ("Walks with a walker", []), ("She has had this for 1 wk", []), ("PT for 1 week", []), ("PT 1 week", [(1, None)]), ("Seen 2 times last week", [])])
def test_how_often_an_office_wants_somebody_there(line, often): assert [(x["visits_a_week"], x["weeks"]) for x in packet.often(line)] == often
@pytest.mark.parametrize("line, words", [("SN 2 to 3 times a week for 4 weeks", "2 to 3 times a week for 4 weeks"), ("SN 2-3x/week x 4 weeks", "2-3x/week x 4 weeks"), ("SN QOD", "QOD"), ("SN every other day for 2 weeks", "every other day for 2 weeks"), ("SN once a month", "once a month"), ("SN 2 visits per month for 2 months", "2 visits per month for 2 months"), ("PT every 2 weeks", "every 2 weeks")])
def test_how_often_with_no_one_number_keeps_the_offices_own_words(line, words): got = packet.often(line); assert [(x["words"], x["visits_a_week"]) for x in got] == [(words, None)]
def test_days_are_kept_in_the_words(): assert [(x["words"], x["visits_a_week"], x["weeks"]) for l in ("SN daily for 5 days", "SN daily x 5", "SN daily x 2 weeks") for x in packet.often(l)] == [("daily for 5 days", 7, None), ("daily x 5", 7, None), ("daily x 2 weeks", 7, 2)]
@pytest.mark.parametrize("line, score", [("Function scores: walk 50 feet 04", 4), ("Function scores: walk 50 feet = 4", 4), ("Function scores: walk 50 feet: 4", 4), ("Function scores: walk 50 feet 10", None), ("Function scores: walk 50 feet 07", None), ("She walked 50 feet 04 times", None)])
def test_a_score_with_a_zero_in_front_is_the_same_score(line, score): assert (visits.numbered(line).get(next(k for k in visits.ITEM if "50" in k)) or (None,))[0] == score
def test_an_approval_nobody_has_answered_is_known_from_the_day_it_was_asked():
    r = dict(auth_id="A1", patient_id="MU-0001", payer_id="PAY-1", asked="2026-06-01", answered=None, answer=None, approved_visits=None, first_day=None, last_day=None); got = list(timing.parts("operations/authorizations.jsonl", r, timing.Context(lambda n: [])))
    assert [w.isoformat()[:10] for w, _ in got] == ["2026-06-01"] and got[0][1]["answered"] is None
    assert [w.isoformat()[:10] for w, _ in timing.parts("operations/authorizations.jsonl", dict(r, answered="2026-06-04", answer="Yes", approved_visits=6), timing.Context(lambda n: []))] == ["2026-06-01", "2026-06-04"]
def test_the_builders_command_says_what_it_wanted():
    import subprocess, sys
    run = lambda *a: subprocess.run([sys.executable, "-m", "faith.cli", *a], capture_output=True, text=True, cwd=__file__.rsplit("/tests/", 1)[0])
    for a in ((), ("drop",), ("nothing", "x")): r = run(*a); assert r.returncode == 1 and r.stderr.startswith("python3 -m faith.cli create SLUG"), a
    r = run("drop", "nobody_here"); assert r.returncode == 1 and r.stderr == "There's no agency with that short name.\n"
