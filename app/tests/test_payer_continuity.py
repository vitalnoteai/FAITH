"""HH-670 and HH-673. An active chart stays open and an extension is requested only once."""
from datetime import datetime

import pytest

from exam import cases
from faith import engine
from faith.engine.visits import plan_says
from faith.rules import library
from test_step2_payers import twin


@pytest.mark.parametrize("status", ["On service", "Starting", "In the hospital", "Unknown"])
def test_a_status_is_not_a_discharge(status):
    row = twin("2026-06-02", status=(status, "2026-06-02"), made=["2026-06-02"],
               approved=[(1, "2026-06-02", "2026-06-30")])["PAY-5"]
    assert (row["state"], row["used"], row["left"]) == ("approval ran out", 1, 0)
    assert "Care has ended" not in row["next"]


@pytest.mark.parametrize("status", ["Discharged", "Discharged to a hospital", "Died at home"])
def test_explicit_end_closes_the_watch(status):
    row = twin("2026-06-02", status=(status, "2026-06-02"), made=["2026-06-02"],
               approved=[(1, "2026-06-02", "2026-06-30")])["PAY-5"]
    assert row["state"] == "fine" and row["next"].startswith("Care has ended")


def test_a_new_visit_after_discharge_reopens_the_watch():
    row = twin("2026-06-06", status=("Discharged", "2026-06-03"),
               made=["2026-06-02", "2026-06-06"], approved=[(2, "2026-06-02", "2026-06-30")])["PAY-5"]
    assert row["state"] == "approval ran out"


def test_switching_insurers_does_not_end_care():
    plans = twin("2026-06-07", made=["2026-06-02"], approved=[(1, "2026-06-02", "2026-06-30")],
                 checks=[("2026-06-07T08:00", "PAY-3", True)])
    assert plans["PAY-5"]["pays"] == "before" and "no longer pays first" in plans["PAY-5"]["next"]
    assert plans["PAY-3"]["state"] == "ask now"


REPORT = "Remaining 0, requested True, extension pending, next visit 2026-06-04T15:30, used 1"


def review(at="2026-06-02T23:59", report=REPORT, other=""):
    row = dict(case_id="PRACTICE-11", patient_story="A 72-year-old woman on Heron Advantage.",
               as_of=at[:10], visit_type_or_stage="NURSE", records=f"""2026-06-01 09:30 | Referral | Weakness. Skilled nursing. Accepted 2026-06-01.
2026-06-01 10:00 | Approval | 1 visit approved, 2026-06-02 to 2026-07-05.
2026-06-02 09:00 | Visit, RN, first visit | Assisted with transfers.
2026-06-02 11:10 | Page, Utilization | {report}
{other}""")
    staff = cases.Staff()
    inputs = sorted(cases.agency_parts(staff) + cases.parts(row, staff), key=lambda x: x[0])
    agency = engine.build([(when, i, *fields) for i, (when, *fields) in enumerate(inputs, 1)], datetime.fromisoformat(at), library.starting())
    engine.work(agency)
    patient = agency.patients[row["case_id"]]
    assert not patient.bad
    tasks = [item.body for item in patient.made["need-line"] if item.body["kind"] == "plan"]
    requests = [item.body for item in patient.made["approval-request"]]
    return patient.made["plan-answer"][0].body, tasks, requests, plan_says(patient, agency)["words"]


def test_pending_extension_keeps_a_named_owner_and_prevents_duplicate_requests():
    plan, (task,), (request,), brief = review()
    assert plan["state"] == "waiting for an answer" and plan["left"] == 0
    waiting = plan["waiting"]
    assert waiting["reported"] == "2026-06-02" and waiting["asked"] is None and waiting["due"] is None
    assert "existing request" in plan["next"] and "Jun 4" in plan["next"] and "Ask " not in plan["next"]
    assert any(b["source"] == "documents" and b["key"] == waiting["document"] for b in plan["based_on"])
    assert task["record"] == ["documents", waiting["document"]]
    assert task["from_whom"]["role"] == "Authorization clerk" and task["from_whom"]["person"]
    assert task["by_when"]["at"] == "2026-06-04T15:30" and task["state"] == "open"
    assert task["closed_by"]["needs"] == "The plan's written approval"
    assert request["state"] == "sent" and request["sent"] is None
    assert "pending on Jun 2" in brief and "None" not in brief
    assert review("2026-06-04T15:29")[1][0]["state"] == "open"
    assert review("2026-06-04T15:30")[1][0]["state"] == "overdue"


@pytest.mark.parametrize("report", ["Requested false, extension pending", "Requested true, extension not required",
                                     "Requested true, no extension pending", REPORT + ", payer id PAY-6",
                                     REPORT + ", requested false", REPORT.replace("used 1", "used 4")])
def test_ambiguous_or_unrelated_page_cannot_mark_request_sent(report):
    plan, (task,), (request,), _ = review(report=report)
    assert plan["state"] == "approval ran out" and plan["waiting"] is None
    assert task["record"][0] == "authorizations" and request["state"] == "ready"


def test_later_grant_or_discharge_retires_the_pending_extension():
    for record in ("Approval | 14 visits approved, 2026-06-04 to 2026-07-05.", "Discharge from care | "):
        plan, tasks, requests, _ = review("2026-06-03T23:59", other="2026-06-03 14:20 | " + record)
        assert plan["state"] == "fine" and not plan["waiting"] and not tasks and not requests


def test_a_later_denial_takes_precedence_over_earlier_pending_text():
    plan, (task,), _, _ = review("2026-06-03T23:59", other="2026-06-03 16:30 | Approval | Denied.")
    assert plan["state"] == "approval ran out" and plan["waiting"] is None
    assert "Denied" in task["why"] and "pending" not in task["why"]


def test_structured_request_keeps_its_own_due_date_and_earlier_visit_deadline():
    plan, (task,), (request,), _ = review(other="2026-06-02 10:30 | Approval | Still pending.")
    assert plan["waiting"]["asked"] == "2026-06-02" and plan["waiting"]["due"] == "2026-06-05"
    assert task["by_when"]["at"] == "2026-06-04T15:30" and request["state"] == "sent"
