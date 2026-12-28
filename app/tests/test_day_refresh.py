"""Changing the practice date must stay responsive and give an exact as-of view."""
import threading
import time
from datetime import datetime

import pytest

from conftest import Person
from faith import db, engine, settings
from faith.day_refresh import DayRefresh


@pytest.fixture
def hosted(a):
    with db.connect(a, "owner") as c:
        prior = c.execute("select now_at from agency_clock").fetchone()["now_at"]
    try:
        yield dict(a, shape="hosted")
    finally:
        with db.connect(a, "owner") as c:
            c.execute("update agency_clock set now_at = %s", (prior,))
        engine._written.pop(a["copy"], None)


def move(s, when):
    with db.connect(s, "owner") as c:
        c.execute("update agency_clock set now_at = %s", (when,))


def results(s):
    with db.connect(s, "owner") as c:
        return c.execute("""select source, record_key, patient_id, branch, body, at_clock
                            from worked_out order by source, record_key""").fetchall()


def test_dates_match_full_run_forward_and_backward(hosted):
    s = hosted
    early = datetime(2026, 2, 4, 10, 30)
    late = datetime(2026, 2, 6, 10, 30)
    move(s, early)
    engine.ensure(s, whole=True)
    first = results(s)
    assert first and {r["at_clock"] for r in first} == {early}
    move(s, late)
    engine.ensure(s, whole=True)
    later = results(s)
    assert len(later) > len(first) and {r["at_clock"] for r in later} == {late}
    move(s, early)
    engine.ensure(s, whole=True)
    assert results(s) == first
    # Force a fresh read and the original full write for comparison.
    with db.connect(s, "owner") as c:
        c.execute("update worked_state set version='old'")
    engine._kept.clear()
    move(s, late)
    engine.ensure(dict(s, shape=None), whole=True)
    assert results(s) == later


def test_superseded_results_never_publish(hosted, monkeypatch):
    s = hosted
    move(s, "2026-02-02T10:00")
    engine.ensure(s, whole=True)
    move(s, "2026-02-03T10:00")
    original = engine.work
    ran = []

    def move_midway(ag, cancelled):
        ran.append(ag.today.day)
        if len(ran) == 1:
            move(s, "2026-02-04T10:00")
        else:
            assert {r["at_clock"].day for r in results(s)} == {2}
        return original(ag, cancelled)

    monkeypatch.setattr(engine, "work", move_midway)
    engine.ensure(s, whole=True)
    assert ran == [3, 4]
    assert {r["at_clock"].day for r in results(s)} == {4}


def test_owner_can_move_again_while_working(hosted, monkeypatch, staff):
    entered, finish = threading.Event(), threading.Event()
    calls = []
    original = engine.ensure
    load = settings.load

    def pause(s, whole, cancelled):
        calls.append(threading.get_ident())
        if len(calls) == 1:
            entered.set()
            assert finish.wait(30)
            assert cancelled()
        return original(s, whole=whole, cancelled=cancelled)

    monkeypatch.setattr(engine, "ensure", pause)
    monkeypatch.setattr(settings, "load", lambda slug: hosted if slug == hosted["slug"] else load(slug))
    owner = Person(hosted, "cody", hosted["founder_password"])
    other = staff("RN")
    assert other.get("/clock/status").status_code == 403
    assert other.post("/clock", day="2026-02-05").status_code == 403
    assert owner.c.post("/clock", data=dict(day="2026-02-05")).status_code == 403
    assert owner.post("/clock", day="2027-12-31", add="1").status_code == 400
    assert owner.post("/clock", day="2026-02-05", time="07:00+02:00").status_code == 400
    assert calls == []
    try:
        moved = owner.post("/clock", day="2026-02-06")
        assert moved.location == "/more?day=changed" and entered.wait(10)
        assert 'data-clock="2026-02-06T23:59:00"' in owner.text(moved.location)
        assert owner.get("/clock/status").get_json()["state"] == "working"
        for n in [7, 8, 9]:
            assert owner.post("/clock", day=f"2026-02-0{n}").status_code == 302
        assert len(calls) == 1
    finally:
        finish.set()
    till = time.monotonic() + 60
    while time.monotonic() < till:
        status = owner.get("/clock/status")
        if status.get_json()["state"] != "working": break
        time.sleep(0.2)
    assert status.cache_control.no_store
    assert status.get_json() == dict(day="2026-02-09T23:59:00", state="ready")
    assert len(calls) == 2 and calls[0] == calls[1]
    assert {r["at_clock"].day for r in results(hosted)} == {9}


def test_refresh_failure_is_visible_and_can_retry(monkeypatch):
    job = DayRefresh({})
    def fail(*args, **kwargs): raise RuntimeError("test")
    for function, expected in [(fail, "failed"), (lambda *a, **k: None, "idle")]:
        monkeypatch.setattr(engine, "ensure", function)
        job.request()
        till = time.monotonic() + 5
        while job.state() == "working" and time.monotonic() < till:
            time.sleep(0.01)
        assert job.state() == expected


def test_failed_refresh_cannot_leave_an_uncommitted_flag_in_memory(hosted, monkeypatch):
    from faith import store
    from faith.engine import flags
    s = hosted
    move(s, "2026-02-12T10:00")

    def settle(c, now):
        store.put(c, "flag-kind", "refresh-rollback", {"quiet": True}, why="A test")

    def fail(*args):
        raise RuntimeError("Interrupted after reading the flags")

    monkeypatch.setattr(flags, "settle", settle)
    monkeypatch.setattr(engine, "work", fail)
    with pytest.raises(RuntimeError, match="Interrupted"):
        engine.ensure(s, whole=True)
    with db.connect(s, "owner") as c:
        assert not c.execute("select 1 from part where record_key='refresh-rollback'").fetchone()
    assert all(k[-1] != s["copy"] for k in engine._kept)


def test_no_page_shows_the_day_before_under_the_new_date(hosted, monkeypatch):
    """The lists are worked out behind the page after a move. A page that reads them waits for its own day, and never shows the last one's."""
    load = settings.load
    monkeypatch.setattr(settings, "load", lambda slug: hosted if slug == hosted["slug"] else load(slug))
    monkeypatch.setattr(DayRefresh, "request", lambda self: None)          # as if it hadn't got there yet
    owner = Person(hosted, "cody", hosted["founder_password"])
    for n, page in enumerate(("/go/RF01", "/communications/coverage", "/patterns/permissions")):
        day = f"2026-02-{10 + n % 2}"
        assert owner.post("/clock", day=day).status_code == 302
        found = owner.get(page)
        assert found.status_code in (200, 302), page
        if found.location: assert owner.get(found.location).status_code == 200, found.location
        assert {str(r["at_clock"].date()) for r in results(hosted)} == {day}, page


def test_work_that_ends_while_its_asked_about_isnt_called_stopped(hosted, monkeypatch):
    load = settings.load
    monkeypatch.setattr(settings, "load", lambda slug: hosted if slug == hosted["slug"] else load(slug))
    monkeypatch.setattr(DayRefresh, "request", lambda self: None)
    owner = Person(hosted, "cody", hosted["founder_password"])
    owner.post("/clock", day="2026-02-12")
    assert owner.get("/clock/status").get_json()["state"] == "unavailable"

    def ends_now(self):
        engine.ensure(hosted, whole=True)
        return "idle"
    monkeypatch.setattr(DayRefresh, "state", ends_now)
    assert owner.get("/clock/status").get_json()["state"] == "ready"
