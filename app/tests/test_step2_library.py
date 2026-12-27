"""The rule library as it ships: every rule has a source, its dates have no holes or overlaps, and each day gets the version in force that day."""
import csv, os, re
from datetime import date, timedelta
import pytest
from faith.rules import library
from faith.rules.dates import day
from faith.schema import ROOT

LIB, ROWS, DAY = library.starting(), library.seed(), timedelta(1)
FIRST, LAST = date(2026, 1, 1), date(2027, 12, 31)
STARTS_LATER = {("limit", "palliative-care"): date(2027, 3, 23)}
PEOPLE = set("RN LPN PT PTA OT COTA ST MSW AIDE".split())
def table(path, key):
    with open(os.path.join(ROOT, path), encoding="utf-8", newline="") as h: return {r[key]: r for r in csv.DictReader(h)}
def name(i): return f"{i.kind} {i.item_id} version {i.version}"
def items(kind): return [i for i in LIB.items if i.kind == kind]

def test_nothing_is_missing():
    count = {k: len({i.item_id for i in items(k)}) for k in library.KINDS.values()}
    assert count == {"limit": 65, "visit type": 21, "skilled need": 18, "chart section": 15, "payer rule": 6}
    assert {i.item_id for i in items("visit type")} == set(table("registers/VISIT-TYPES.csv", "visit_type"))
    assert {i.item_id for i in items("skilled need")} == set(table("registers/SKILLED-NEEDS.csv", "need"))
    assert {i.data["number"] for i in items("chart section")} == set(table("registers/CHART-SECTIONS.csv", "section_id"))
    assert {i.item_id for i in items("payer rule")} == set(table("data/made-up-agency/agency/payers.csv", "payer_id"))

def test_every_rule_says_where_it_came_from():
    for i in LIB.items:
        assert i.name and i.says and i.source and i.where_in_source and i.read_by, name(i)
        assert not re.search("[—–]", " ".join(str(v) for k, v in [("name", i.name), ("says", i.says), ("read_by", i.read_by), *i.data.items()] if k != "manual_words")), name(i)
    known = table("registers/SOURCES.csv", "source_id")
    assert not {s for i in LIB.items for s in re.findall(r"\bS\d+\b", i.source)} - set(known)

def test_the_exact_words_are_there_whenever_it_was_read():
    for i in LIB.items:
        read = i.read_by.startswith("Read ")
        assert bool(i.exact_words) == read == bool(i.read_on), name(i)
        assert read or i.read_by.startswith("Not from an outside text"), name(i)
    policies = {r["says"] for r in table("data/made-up-agency/agency/policies.csv", "policy").values()}
    ours = [i for i in LIB.items if i.source.startswith("Agency policy")]
    assert len(ours) == 8 and all(i.exact_words in policies for i in ours)

def test_nobody_has_approved_anything_yet():
    assert not [name(i) for i in LIB.items if i.approved_by]

def test_versions_never_overlap_and_leave_no_holes():
    for (kind, item), v in LIB.by.items():
        assert [i.version for i in v] == list(range(1, len(v) + 1)), item
        for old, new in zip(v, v[1:]): assert old.ends_on and new.starts_on == old.ends_on + DAY, name(new)
        assert (v[0].starts_on or date.min) <= STARTS_LATER.get((kind, item), FIRST) and (v[-1].ends_on or date.max) >= LAST, item

def test_each_change_date_is_right_on_both_sides():
    n = 0
    for (kind, item), v in LIB.by.items():
        for old, new in zip(v, v[1:]):
            assert LIB.at(kind, item, old.ends_on) is old and LIB.at(kind, item, new.starts_on) is new, name(new); n += 1
    assert n == len(ROWS) - len(LIB.by)

@pytest.mark.parametrize("item, change, field, before, after", [
    ("face-to-face", "2026-01-01", "same_as_certifier", True, False),
    ("transfer-stay", "2026-04-01", "not_counted", ["observation"], ["observation", "emergency room"]),
    ("quarterly-cutoff", "2027-01-01", "months_after", 5, 2),
    ("every-payer-counts", "2027-01-01", "counts", ["Medicare", "Medicare Advantage", "Medicaid"], ["every payer"]),
    ("payment-rates", "2027-01-01", "period_rate_cents", 203822, 209269),
    ("payment-rates", "2027-01-01", "period_rate_no_quality_cents", 199841, 205170),
    ("community-discharge-measure", "2027-01-01", "counts", ["Medicare"], ["Medicare", "Medicare Advantage"])])
def test_what_changed_and_when(item, change, field, before, after):
    assert LIB.limit(item, day(change) - DAY).data[field] == before and LIB.limit(item, change).data[field] == after

def test_palliative_words_start_on_march_23_2027():
    with pytest.raises(library.NoRule): LIB.limit("palliative-care", "2027-03-22")
    assert LIB.limit("palliative-care", "2027-03-23")
    for code in LIB.limit("palliative-care", LAST).data["visit_types"]:
        assert "palliative-care" not in LIB.visit_type(code, "2027-03-22").data["limits"] and "palliative-care" in LIB.visit_type(code, "2027-03-23").data["limits"]

NUMBERS = {"first-visit": (48, "hours"), "full-assessment": (5, "days"), "resumption": (48, "hours"), "major-change": (2, "days"), "transfer-record": (2, "days"), "death-record": (2, "days"), "discharge-assessment": (2, "days"),
    "send-assessment": (30, "days"), "transfer-stay": (24, "hours"), "notice-of-admission": (5, "days"), "notice-sent-again": (2, "business days"), "certification-period": (60, "days"), "plan-review": (60, "days"),
    "therapy-reassessment": (30, "days"), "aide-supervision-skilled": (14, "days"), "aide-supervision-unskilled": (60, "days"), "discharge-summary": (5, "business days"), "transfer-summary": (2, "business days"),
    "record-copy": (4, "business days"), "rights-to-representative": (4, "business days"), "coverage-ending-notice": (2, "days"), "watching-a-risk": (21, "days"), "b12": (30, "days"), "catheter-change": (30, "days"),
    "order-sent": (1, "days"), "order-reminder-1": (7, "days"), "order-reminder-2": (14, "days"), "order-late": (30, "days"), "missed-visit-note": (0, "days"), "not-admitted-note": (0, "days"),
    "call-after-discharge": (2, "business days"), "wound-photo": (7, "days"), "days-after-discharge": (31, "days"), "concern-answer": (1, "business days"), "concern-urgent": (0, "days"), "case-answer": (10, "business days"),
    "claim-filing": (1, "years"), "claim-receipt": (2, "business days"), "claim-decision": (30, "days"), "filing-near": (60, "days"), "packet-ready": (7, "days"),
    "reply-now": (60, "minutes"), "reply-today": (1, "business days"), "record-correction": (60, "days")}
def test_the_numbers_code_counts_with():
    got = {(i.item_id, i.data["amount"], i.data["unit"]) for i in items("limit") if "amount" in i.data}
    assert got == {(k, *v) for k, v in NUMBERS.items()}
    more = {"recertification": dict(first_day=56, last_day=60, period_days=60), "resumption": dict(manual_days=2), "discharge-assessment": dict(look_back_days=5), "face-to-face": dict(days_before=90, days_after=30), "catheter-change": dict(silicone_from=60, silicone_to=90),
            "ninety-percent": dict(percent=90, points_lost=2), "record-kept": dict(years=5), "low-visit-period": dict(least_visits=2, most_visits=5), "partial-period": dict(period_days=30), "function-score": dict(lowest=10, highest=60, decimals=4)}
    for k, want in more.items():
        for i in LIB.by[("limit", k)]: assert {f: i.data.get(f) for f in want} == want, name(i)

def test_visit_types_only_name_rules_and_sections_that_exist_every_day_they_run():
    for i in items("visit type"):
        d = i.data; at = [max(i.starts_on or FIRST, FIRST), min(i.ends_on or LAST, LAST)]
        assert set(d["who"]) and set(d["who"]) <= PEOPLE and d["window_words"] and all(d[k] for k in ("sets_off", "must_have", "changes", "if_late")), name(i)
        for on in at:
            for x in d["limits"]: assert LIB.limit(x, on), (name(i), x)
            for x in d["sections"]: assert LIB.section(x, on), (name(i), x)
    assert {i.item_id for i in items("visit type") if not i.data["sections"]} == {"TRANSFER", "TRANSFER_DC", "DEATH", "MISSED"}     # no home visit, so no chart sections
    assert {i.item_id for i in items("visit type") if i.data["added"]} == {"OVERSIGHT", "NOT_ADMITTED", "MISSED"}
    assert sorted({i.data["point"] for i in items("visit type") if "point" in i.data}) == [1, 3, 4, 5, 6, 7, 8, 9]
    assessed = [i for i in items("visit type") if "point" in i.data]
    assert not [name(i) for i in assessed if set(i.data["who"]) & set("LPN PTA COTA MSW AIDE".split())]     # Medicare lets none of these complete the assessment

def test_needs_and_payers_carry_what_code_reads():
    for i in items("skilled need"):
        assert set(i.data["disciplines"]) <= PEOPLE and bool(i.data["disciplines"]) == (i.item_id != "fits_nothing"), name(i)
        assert all(i.data[k] for k in ("what_makes_it_skilled", "must_show", "stops", "confused_with")), name(i)
    listed = table("data/made-up-agency/agency/payers.csv", "payer_id")
    for i in items("payer rule"):
        d, r = i.data, listed[i.item_id]
        assert (i.name, d["kind"], d["approval"], d["network"]) == (r["name"], r["kind"], r["approval"], r["network"])
        for k in ("first_block", "ask_again_when_left", "decision_days", "appeal_days"): assert d.get(k) == (int(r[k]) if r[k] else None), (name(i), k)
    assert {i.item_id: (i.data["approval_when"], i.data.get("approval_days")) for i in items("payer rule")} == {"PAY-1": ("none", None), "PAY-2": ("before-second-visit", None), "PAY-3": ("before-first-visit", None),
        "PAY-4": ("within-days-after-start", 2), "PAY-5": ("before-first-visit", None), "PAY-6": ("none-for-first-days", 60)}

def test_the_2027_cutoff_dates_match_medicares_list():
    """The 15th of the second month after the quarter. A Friday, a weekend or a holiday would move it to the next business day."""
    d = LIB.limit("quarterly-cutoff", "2027-03-31").data
    want = table("data/medicare/2027/quality-data-deadlines.csv", "due")
    assert [(x["from"], x["through"], x["due"]) for x in d["dates"]] == [(r["data_from"], r["data_through"], r["due"]) for r in want.values()]
    for x in d["dates"]:
        q = day(x["through"]); m = q.month + d["months_after"]; plain = date(q.year + (m > 12), (m - 1) % 12 + 1, d["due_day"]); due = day(x["due"])
        assert plain <= due <= plain + 3 * DAY and due.weekday() < 5 and (plain.strftime("%A") in d["moves_past"]) == (due != plain), x
