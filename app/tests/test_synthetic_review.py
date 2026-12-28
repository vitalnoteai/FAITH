"""The same source-backed rehearsal is accessible from the founder's practice desk."""
from datetime import datetime
import csv
import io
import json

import pytest

from casework import cases, checkpoints, review
from faith.areas import chart_review
from faith import words
from test_chart_sources import PROFILE, SUMMARY, REVIEW, ask


def table(rows, delimiter=","):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), delimiter=delimiter)
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8-sig")


def source():
    return [PROFILE, SUMMARY, REVIEW]


def test_paired_or_self_contained_table_yields_same_review():
    data = json.dumps(source())
    simple = chart_review.batch(table([ask()]), data.encode())
    packed = chart_review.batch(table([dict(ask(), source_events=data)], "\t"), b"")
    assert simple == packed
    assert simple[0]["patient_id"] == "p" and not simple[0]["couldnt"]
    assert simple[0]["says"] == review.answer([checkpoints.read(table([ask()]), data.encode())[0][1]])[0]["says"]


def test_equivalent_provider_export_is_preserved():
    data = dict(SUMMARY["data"])
    dx = data.pop("primary_home_diagnosis")
    data["diagnoses"] = [dx]
    row = ask()
    row["records"] = row["records"].replace("full name Echo Example, dob", "Full name: Echo  Example, DOB:")
    pid, chart = next(checkpoints.pair([row], [PROFILE, dict(SUMMARY, data=data), REVIEW]))
    summary = next(x for x in cases.chart(chart, cases.Staff())["documents"] if x["kind"] == "Hospital discharge summary")
    assert pid == "p" and summary["provider_diagnoses"] == [dx]


@pytest.mark.parametrize("files", [
    (table([ask()]), b""),
    (table([ask()]), b"[]"),
    (table([ask()]), b"{bad"),
    (table([ask()]), b"[null]"),
    (table([dict(ask(), written_by_license="RN")]), json.dumps(source()).encode()),
    (table([dict(ask(), what_is_wrong="hidden")]), json.dumps(source()).encode()),
    (table([dict(ask(), source_events=json.dumps(source()))]), json.dumps(source()).encode()),
    (table([dict(ask(), source_events=json.dumps(source()))] * 2), b""),
    (table([ask()]), json.dumps([PROFILE, SUMMARY, dict(REVIEW, available_at="2026-03-02T08:59")]).encode()),
])
def test_no_partial_or_ambiguous_batch(files):
    with pytest.raises(cases.Wrong):
        chart_review.batch(*files)


def test_hours_render_on_the_review_machine():
    assert words.nice_day("2026-01-05") == "Jan 5, 2026"
    for hour, label in ((0, "12:05 AM"), (9, "9:05 AM"), (12, "12:05 PM"), (17, "5:05 PM")):
        assert words.clock_time(datetime(2026, 1, 5, hour, 5)) == label


def test_rehearsal_is_founder_only_and_never_saved(cody, staff):
    path = chart_review.HERE
    p = staff("Biller")
    assert p.get(path).status_code == 403 and p.post(path, synthetic="yes").status_code == 403
    assert cody.get(path).status_code == 200
    assert cody.c.post(path, data={"synthetic": "yes"}).status_code == 403
    assert cody.post(path, synthetic="yes").status_code == 400
    response = cody.post(path, charts=(io.BytesIO(table([ask()])), "practice.csv"),
                         events=(io.BytesIO(json.dumps(source()).encode()), "checkpoint.json"), synthetic="yes")
    assert response.status_code == 200 and "no-store" in response.headers["Cache-Control"]
    assert b"1 reviewed" in response.data and b"0 incomplete" in response.data
    assert b"PRACTICE-12" not in cody.get(path).data


@pytest.mark.parametrize("kind,data,task", [
    ("call", {"text": "I cannot breathe."}, "chart-emergency"),
    ("coordination", {"text": "I cannot breathe."}, "chart-emergency"),
    ("weight_check", {"prior_lb": 150, "current_lb": 154, "edema": True}, "chart-weight"),
    ("wound_check", {"prior_area_cm2": 3, "area_cm2": 5, "redness": True, "drainage": "new"}, "chart-wound"),
])
def test_source_observation_survives_a_missing_spreadsheet_page(kind, data, task):
    note = dict(PROFILE, id="observation", type=kind, data=data)
    result, = chart_review.batch(table([ask()]), json.dumps(source() + [note]).encode())
    item, = [i for i in result["says"] if i["kind"] == task]
    assert item["sources"] == ["observation"] and not result["couldnt"]


def test_same_day_future_note_is_rejected_but_future_schedule_is_allowed():
    events = json.dumps(source()).encode()
    with pytest.raises(cases.Wrong, match="after the source review"):
        chart_review.batch(table([ask("2026-03-02 12:01 | Coordination note | I cannot breathe.")]), events)
    result, = chart_review.batch(table([ask("2026-03-02 12:01 | Planned visit, RN |")]), events)
    assert not result["couldnt"]


def test_repeated_chart_text_links_the_original_instead_of_adding_a_second_task():
    words = "I cannot breathe."
    note = dict(PROFILE, id="observation", type="call", data={"text": words})
    question = ask("2026-03-02 09:00 | Coordination note | " + words)
    _, row = next(checkpoints.pair([question], source() + [note]))
    docs = [d for d in cases.chart(row, cases.Staff())["documents"] if d["kind"] == "Coordination note"]
    assert len(docs) == 1 and docs[0]["source_ids"] == ["observation"]
