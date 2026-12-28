"""Companion documents, independent negative controls and operator actions."""
import pytest
from exam import cases, exam, practice, sources
from faith.reading import packet

DAY = "2026-03-02"
AT = DAY + "T09:00"
SHEET = "full name Echo Example, dob 1952-05-09, allergies agent latex, reaction rash, advance directive on file"
PROFILE = dict(id="person", patient_id="p", type="profile", available_at=AT, data={"full_name": "Echo Example", "dob": "1952-05-09"})
SUMMARY = dict(id="summary", patient_id="p", type="hospital_summary", available_at=AT, data={
    "primary_home_diagnosis": {"code": "I10", "label": "Essential hypertension"},
    "secondary": [], "prior_function": "Independent with shopping"})
REVIEW = dict(id="request", patient_id="p", type="review", available_at=DAY + "T12:00", data={})


def ask(*more):
    return dict(case_id="PRACTICE-12", written_by_license="SYNTHETIC", patient_story="She is 73 years old. Medicare.",
                visit_type_or_stage="NURSE", as_of=DAY, records="\n".join([
                    f"{DAY} 09:00 | Referral | Skilled nursing. Accepted {DAY}.",
                    f"{DAY} 09:00 | Page, Face sheet | {SHEET}",
                    f"{DAY} 09:00 | Hospital discharge summary | Home today. Independent with shopping.", *more]))


def test_source_pairing_is_one_to_one_and_keeps_the_hospital_words():
    pid, q = next(practice.pair([ask()], [PROFILE, SUMMARY, REVIEW]))
    assert pid == "p"
    doc = next(x for x in cases.chart(q, cases.Staff())["documents"] if x["kind"] == "Hospital discharge summary")
    assert doc["source_ids"] == ["summary"] and doc["source_text"] == "Home today. Independent with shopping."
    assert "I10 Essential hypertension" in doc["text"] and "Prior function" in doc["text"]
    assert "I10" not in q["records"]
    assert list(sources.allergy_updates(cases.chart(ask(), cases.Staff())["documents"]))[0][1]["allergies"] == "agent latex, reaction rash"


@pytest.mark.parametrize("row,events", [
    (dict(ask(), written_by_license="RN"), [PROFILE, REVIEW]),
    (dict(ask(), what_is_wrong="an answer"), [PROFILE, REVIEW]),
    (ask(), [PROFILE, dict(SUMMARY, patient_id="q"), REVIEW]),
    (ask(), [PROFILE, SUMMARY, SUMMARY, REVIEW]),
    (ask(), [PROFILE, REVIEW, dict(SUMMARY, available_at=DAY + "T15:00")]),
    (ask(), [dict(PROFILE, data=dict(PROFILE["data"], dob="1952-05-08")), REVIEW]),
])
def test_reject_unpaired_duplicate_answered_or_future_charts(row, events):
    with pytest.raises(cases.Wrong): list(practice.pair([row], events))


def test_no_diagnosis_from_an_order_or_a_future_summary():
    record = dict(SUMMARY, available_at=DAY + "T15:00")
    plan = dict(id="plan", patient_id="p", type="order", available_at=AT,
                data=dict(kind="Plan of care", sent_at=AT, diagnoses=[dict(code="I10", label="Essential hypertension")]))
    q = sources.snapshot(ask(), "p", [PROFILE, plan, record], REVIEW["available_at"])
    assert all("Essential hypertension" not in doc["text"] for doc in cases.chart(q, cases.Staff())["documents"])


@pytest.mark.parametrize("words,out", [
    ("Independent with dressing, uses a walker outside.", False),
    ("Independent indoors but now drives herself to work.", True),
    ("Before admission she drove herself to work.", False),
    ("Previously drove herself to work but now drives herself to the store.", True),
    ("Independent outdoors.", True),
    ("Patient leaves home every day.", True),
])
def test_outdoor_independence_must_be_current_and_about_leaving(words, out):
    assert any("out" in d["says"] for d in packet.leaving(words)) == out


def test_booking_needs_the_right_confirmation_and_does_not_change_any_time():
    def entry(minute, patient, slot):
        return f"{DAY} 11:{minute} | Page, Confirmation | patient {DAY}T{patient}, calendar {DAY}T{slot}, clinician {DAY}T{slot}"
    wrong = entry("01", "16:00", "17:00")
    other = entry("02", "18:00", "18:00")
    right = entry("03", "17:00", "17:00")
    answers = exam.answer([ask(wrong, other), ask(wrong, other, right)])
    booking, = [x for x in answers[0]["says"] if x["kind"] == "booking"]
    assert booking["who"] == "Scheduler" and booking["due"] == DAY + "T16:00"
    assert not any(x["kind"] == "booking" for x in answers[1]["says"])


def test_only_matching_payment_can_settle_a_denial_and_a_receipt_is_not_payment():
    def page(time, kind, claim, extra):
        return dict(known_at=DAY + "T" + time, kind=kind, text=f"claim id {claim}, {extra}")
    chart = dict(claims=[{"external_claim": "A"}], documents=[
        page("09:00", "Remittance", "A", "status denied"),
        page("10:00", "Appeal", "A", "receipt received"),
        page("11:00", "Remittance", "B", "status paid"),
        page("12:00", "Remittance", "A", "status paid")])
    assert list(sources.denial_changes(chart, {"denied": DAY})) == [
        (DAY + "T10:00", {"appealed": DAY}), (DAY + "T12:00", {"outcome": "Paid"})]
