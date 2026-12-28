"""Discharge checks need a record of this action, for this episode, visible at review time."""
import pytest
from exam import cases, exam, sources
from faith.engine.windows import documented_call, summary_for


def event(key, kind, at, **data):
    return dict(id=key, patient_id="person", type=kind, available_at=at, data=data)


PROFILE = event("face", "profile", "2026-03-02T09:00", full_name="Echo Example", dob="1952-05-09")
DC = event("dc", "discharge", "2026-03-04T11:00", follow_up="2026-03-11", signed_by="Example nurse")
SENT = event("receipt", "discharge_summary", "2026-03-12T10:00", discharge_id="dc", status="sent",
             sent_at="2026-03-05T14:00", sent_to="Example physician")
CALL = event("phone", "follow_up_call", "2026-03-12T14:00", discharge_id="dc", status="completed",
             called_at="2026-03-06T11:00", call_with="Patient", call_words="Reviewed the plan.")
SUMMARY_KEY, CALL_KEY = "discharge-summary", "call-after-discharge"


def chart(*events, through="2026-03-12T18:00", extra=""):
    row = dict(case_id="PRACTICE-95", written_by_license="SYNTHETIC", patient_story="She is 73 years old. Medicare.",
               visit_type_or_stage="Claim", as_of=through[:10], records="""2026-03-02 09:00 | Referral | Skilled nursing. Accepted 2026-03-02.
2026-03-02 09:00 | Page, Face sheet | full name Echo Example, dob 1952-05-09, allergies none.
2026-03-02 11:00 | Visit, RN, first visit | Admitted. Signed.
2026-03-04 09:00 | Visit, RN, discharge from the agency | Goals met. Signed.
2026-03-04 11:00 | Discharge from care | Care ended.
""" + extra)
    return sources.snapshot(row, "person", [PROFILE, DC, *events], through)


def findings(question):
    result, = exam.answer([question])
    assert not result["couldnt"]
    return {x["kind"]: x for x in result["says"] if x["kind"] in (SUMMARY_KEY, CALL_KEY)}


def test_appointment_outcome_and_unsigned_copy_never_settle_call_or_delivery():
    result = findings(chart(
        event("office", "follow_up", "2026-03-11T12:00", office_visit="2026-03-11", outcome="Plan reviewed"),
        event("review", "follow_up", "2026-04-03T12:00", readmission_30d=False, outcome="Home"),
        through="2026-04-04T11:00", extra="2026-03-05 | Discharge summary | Draft. Not sent."))
    assert set(result) == {SUMMARY_KEY, CALL_KEY}
    for item in result.values():
        assert item["evidence"] == "unverified" and "late" not in item["what"]
        assert item["sources"] and item["who"] and item["due"] and item["closes"]


@pytest.mark.parametrize("through,remaining", [
    ("2026-03-12T09:59", {SUMMARY_KEY, CALL_KEY}),
    ("2026-03-12T10:00", {CALL_KEY}),
    ("2026-03-12T14:00", set()),
])
def test_receipt_and_call_settle_only_their_own_check_when_known(through, remaining):
    assert set(findings(chart(SENT, CALL, through=through))) == remaining


def test_late_receipt_of_on_time_work_does_not_mean_late_work():
    parts = cases.parts(chart(SENT, CALL), cases.Staff())
    call, = [(at, b) for at, src, _, _, _, b in parts if src == "after-discharge" and b.get("follow_up_call")]
    assert call[0].isoformat() == "2026-03-12T14:00:00" and call[1]["call_source"] == "phone"
    doc, = [(at, b) for at, src, _, _, _, b in parts if src == "documents" and b.get("transmitted")]
    assert doc[0].isoformat() == "2026-03-12T10:00:00" and doc[1]["dated"] == "2026-03-05"
    assert doc[1]["source_ids"] == ["receipt"] and not doc[1]["signed_at"]


def test_confirmed_late_send_stays_visible_as_documented():
    late = dict(SENT, data=dict(SENT["data"], sent_at="2026-03-12T09:30"))
    result = findings(chart(late, CALL))
    assert set(result) == {SUMMARY_KEY}
    item = result[SUMMARY_KEY]
    assert item["evidence"] == "documented" and "receipt" in item["sources"] and "1 day late" in item["what"]


@pytest.mark.parametrize("record,fields", [
    (CALL, dict(discharge_id="wrong")),
    (CALL, dict(status="voicemail")),
    (CALL, dict(call_with=" ")),
    (CALL, dict(call_words="")),
    (CALL, dict(called_at="2026-03-04T09:30")),
    (CALL, dict(called_at="2026-03-12T14:01")),
    (SENT, dict(discharge_id="wrong")),
    (SENT, dict(status="failed")),
    (SENT, dict(sent_to=" ")),
    (SENT, dict(sent_at="2026-03-04T09:30")),
    (SENT, dict(sent_at="2026-03-12T10:01")),
])
def test_unrelated_incomplete_or_impossible_records_cannot_clear_a_check(record, fields):
    assert set(findings(chart(dict(record, data=dict(record["data"], **fields))))) == {SUMMARY_KEY, CALL_KEY}


def test_later_episode_cannot_satisfy_an_earlier_discharge():
    doc = dict(kind="Discharge summary", dated="2026-04-03", discharged="2026-04-01")
    assert not summary_for(doc, "2026-03-04", "2026-04-03")
    assert summary_for(doc, "2026-04-01", "2026-04-03")
    assert not summary_for(dict(doc, discharged=None), "2026-03-04", "2026-04-03", "2026-03-30")
    assert not summary_for(dict(doc, transmitted=False), "2026-04-01", "2026-04-03")
    assert not summary_for(doc, "2026-04-01", "2026-04-02")
    after = dict(discharged="2026-03-04", watch_ends="2026-04-04", follow_up_call="2026-03-03")
    assert not documented_call(after, "2026-04-06")
    assert not documented_call(dict(after, follow_up_call="2026-04-05"), "2026-04-06")
    assert documented_call(dict(after, follow_up_call="2026-04-04"), "2026-04-06") == "2026-04-04"
