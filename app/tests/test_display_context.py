"""What an operator can tell before and after tapping a number."""
from html import unescape
import re

from flask import Flask, g
import pytest

from faith.areas import leaders, measures, today
from faith.engine.measures import LIVE


def words(markup):
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", str(markup))).split())


def test_visits_pending_and_missed_are_different():
    with Flask(__name__).app_context():
        visits = [{"body": {"status": s}} for s in ("done", "done", "scheduled", "missed")]
        card = words(today.visit_meter(visits))
        assert "2 of 4" in card and "1 still to do" in card and "1 marked missed" in card
        assert "50%" in card
        empty = words(today.visit_meter([]))
        assert "No visits scheduled" in empty and "%" not in empty and "0 of 0" not in empty
        g.lost = {"incomplete-visit": True}
        missing = words(today.visit_meter(visits))
        assert "Incomplete records" in missing and "%" not in missing and "still to do" not in missing


def test_cards_do_not_round_away_an_unsigned_order_or_average_conflicting_times():
    with Flask(__name__).app_context():
        order = words(today.order_meter(dict(n=500, s=499, aged=1)))
        assert ">99%" in order and "1 needs a signature" in order and "1 unsigned for over 14 days" in order
        times = [dict(timing=dict(state=s, time_conflict=c)) for s, c in
                 [("done on time", False), ("done late", False), ("done on time", True)]]
        first = words(today.first_meter(times))
        assert "1 of 2" in first and "1 completed late" in first and "1 excluded for conflicting times" in first
        assert "%" not in words(today.first_meter(times[-1:]))
        assert leaders.hours(95) == "1 h 35 min"


def sample(hits, total):
    return dict(hits=hits, of=total, since="2026-03-18", at="2026-06-16T10:30", months=[])


@pytest.mark.parametrize("key", sorted(LIVE))
def test_measure_has_time_scope_units_and_an_honest_destination(key):
    metric = LIVE[key]
    rate = metric["way"] == "gauge"
    hits = 37 if rate else 40
    card = str(measures.gauge(key, sample(hits, 40), "North"))
    line = words(card)
    assert "branch=North" in card and "Jun 16" in line
    assert ("Mar 18" in line) == (not metric["today"])
    assert measures.OPEN[key] in line
    assert "only=wrong" in card if rate else "only=wrong" not in card
    if rate:
        assert "37 of 40" in line
        assert f"{3 if metric['better'] == 'higher' else 37} {measures.REVIEW[key]}" in line
        assert "%" not in words(measures.gauge(key, sample(1, 3)))
        empty = words(measures.gauge(key, sample(0, 0)))
        assert "No eligible records" in empty and "%" not in empty
        no_issues = 40 if metric["better"] == "higher" else 0
        assert "only=wrong" not in str(measures.gauge(key, sample(no_issues, 40)))
    else:
        assert "%" not in line and "40 " in line
    with Flask(__name__).app_context():
        g.short = True
        partial = words(measures.gauge(key, sample(hits, 40)))
        assert "Can't tell" in partial and "%" not in partial


def test_visit_filters_and_signature_backlog_agree_with_the_handoff(cody):
    home = cody.text("/")
    cards = {url: words(body) for url, body in re.findall(
        r'<a [^>]*class="fh-panel fh-metric" href="([^"]+)"[^>]*>(.*?)</a>', home, re.S)}
    visits = cards["/list/visits"]
    done, total = (int(x.replace(",", "")) for x in re.search(r"([\d,]+) of ([\d,]+)", visits).groups())
    remaining = int(re.search(r"(\d+) still to do", visits)[1]) if "still to do" in visits else 0
    missed = int(re.search(r"(\d+) marked missed", visits)[1])
    assert done + missed + remaining == total and total > 0
    for state, expected in (("All", total), ("Done", done), ("To+do", remaining), ("Missed", missed)):
        assert cody.text("/list/visits?show=" + state).count('class="item"') == expected
    late = int(re.search(r"(\d+) completed late", cards["/list/late"])[1])
    assert cody.text("/list/late").count('class="item"') == late
    aged = int(re.search(r"(\d+) unsigned for over 14 days", cards["/list/orders"])[1])
    assert sum(int(d) > 14 for d in re.findall(r">(\d+) days<", cody.text("/list/orders"))) == aged
