"""Charted reports enter a human workflow. Only the source chart is used."""
import csv
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from exam import cases, exam
from faith import engine
from faith.engine.chart_alerts import alerts, call_kind, change, handoff_key
from faith.rules import library


@pytest.mark.parametrize("words", [
    "We discussed a history of falls. No new pain.",
    "She fell last month. No new falls or weakness.",
    "No chest pain or shortness of breath.",
    "There is no current weakness.",
    "The bleeding has stopped.",
    "The fever is gone.",
    "The nurse documented the poison control center's advice.",
    "Clinician reviewed follow-up weight down 1.5 pounds and decreased edema.",
    "The transfer helper is absent. A substitute is here for the whole day.",
])
def test_chart_context_alone_does_not_trigger_alarm(words):
    assert call_kind(words) is None


def test_a_second_report_in_the_same_note_can_still_be_urgent():
    assert call_kind("Denies recent falls. I cannot get up alone.") == "chart-urgent"
    assert call_kind("Discussed last year's fall. Now she can't breathe.") == "chart-emergency"


@pytest.mark.parametrize("kind, record, expected", [
    ("weight check", "prior lb 190, current lb 191, edema true", "chart-weight"),
    ("weight check", "prior_lb=190, current_lb=189, edema yes", None),
    ("weight check", "prior lb 190, current lb 192, edema false", None),
    ("weight check", "prior lb 190, current lb 192, edema true, edema false", None),
    ("wound check", "prior area cm2 4, area cm2 6.25, redness yes, drainage new", "chart-wound"),
    ("wound check", "prior area cm2 7, area cm2 6, redness yes, drainage new", None),
    ("wound check", "area cm2 6, redness yes, drainage new", None),
    ("wound check", "prior area cm2 4, area cm2 6.25, redness no, drainage new", None),
])
def test_compare_like_units_with_explicit_observations(kind, record, expected):
    assert change(kind, record) == expected


AT = datetime(2026, 6, 5, 23, 41)


def note(key, words, when=AT):
    return when, key, "documents", key, "TEST", "East", dict(kind="Coordination note", text=words)


def checked(parts, now=AT):
    ag = engine.build(parts, now, library.starting())
    return list(alerts(ag.patients["TEST"], ag))


def test_a_duplicate_import_and_later_similar_call_are_different():
    words = "I fell getting out of bed."
    later = AT + timedelta(hours=2)
    parts = [note("D1", words), note("D2", words), note("D3", words, later)]
    (key, first), = checked(parts)
    assert first["chart_alert"]["document"] == "D1" and first["due"] == "2026-06-06T00:41"
    [(same, old), (_, new)] = checked(parts, later)
    assert key == same and old["state"] == "overdue" and new["state"] == "open"


def test_distinct_calls_within_a_minute_and_a_neutral_revision():
    first = AT + timedelta(seconds=10)
    later = AT + timedelta(seconds=40)
    words = "I cannot breathe."
    rows = checked([note("D1", words, first), note("D2", words, later),
                    note("D1", "I changed my number.", later)], later)
    assert [b["opened_at"] for _, b in rows] == [first.isoformat(), later.isoformat()]
    assert [b["state"] for _, b in rows] == ["overdue", "open"]


def test_an_existing_line_emergency_needs_no_duplicate_chart_alert():
    words = "I cannot breathe."
    handled = (AT, "E1", "emergency", "E1", "TEST", "East",
               dict(recognized_at=dict(came=AT.isoformat()), what_she_said=words))
    assert checked([handled, note("D1", words)]) == []


def test_an_emergency_handoff_stays_open_until_the_emergency_is_closed():
    first = note("D1", "She cannot breathe.")
    (key, row), = checked([first])
    assert row["chart_alert"]["owner"] == "Patient care manager"
    link = "EMG-" + handoff_key(key)
    record = dict(what_she_said=first[-1]["text"], recognized_at=dict(came=AT.isoformat()))
    parts = [first, (AT, "E1", "emergency", link, "TEST", "East", record)]
    (same, open_), = checked(parts)
    assert same == key and open_["state"] == "open" and open_["chart_alert"]["emergency"] == link
    record["ended"] = dict(at=AT.isoformat(), by="Test Nurse", words="Crew confirmed at the home.")
    assert checked(parts)[0][1]["state"] == "closed"


def test_only_evidence_about_this_version_can_close_a_chart_emergency():
    parts = [note("D1", "I can't breathe.")]
    (key, b), = checked(parts)
    assert b["chart_alert"]["kind"] == "chart-emergency" and b["opened_at"] == b["due"]
    t = AT + timedelta(minutes=3)
    review = dict(closed_at=t.isoformat(), closed_by="A", did="I called.", chart_review=dict(role="RN", document="D1"))
    parts.append((t, "W", "concern-work", key, "TEST", "East", review))
    assert checked(parts, t)[0][1]["state"] == "overdue"
    review["chart_review"]["outcome"] = "there"
    review["did"] = "Family confirmed that the crew was there."
    assert checked(parts, t)[0][1]["state"] == "closed"
    assert [b["state"] for _, b in checked(parts + [note("D1", "She cannot breathe again.", t)], t)] == ["closed", "open"]


def test_charted_call_survives_the_operator_interface_with_owner_and_due_time():
    with Path(cases.__file__).with_name("practice-cases.csv").open(encoding="utf8") as f:
        r = next(csv.DictReader(f))
    r["records"] += f"\n{r['as_of']} 09:13 | Coordination note | I cannot breathe."
    response, = exam.answer([r])
    assert not response["couldnt"]
    line, = [s for s in response["says"] if s["kind"] == "chart-emergency"]
    assert line["due"] == r["as_of"] + "T09:13" and line["who"] and line["closes"]
    assert line["sources"] and "I cannot breathe." in line["what"]
