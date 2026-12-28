"""Large operator queues must give the same answers as the complete signed-in records."""
from datetime import timedelta

from faith import cover, db, engine, lists, store
from faith.areas import claims, visit_yes


def test_claim_tabs_match_the_original_lists_and_role_scope(a, cody, staff):
    engine.ensure(a, "along")
    nurse = staff("RN", "North")
    for person in ("CODY", nurse.row["person_id"]):
        with db.as_person(a, person, snapshot=True) as c:
            checks = [r["body"] for r in store.worked(c, "claim-check")]
            tabs = {k: [b for b in checks if b["stage"] in claims.VIEWS[k][1]]
                    for k in ("held", "ready", "out")}
            tabs["back"] = [b for b in checks if b["look_back"]]
            tabs["codes"] = [r["body"] for r in store.worked(c, "code-line")
                             if not r["body"]["hits"] and r["body"]["state"] in ("none", "asked the office")]
            tabs["due"] = [dict(r["body"], key=r["key"]) for r in store.worked(c, "claim-due")]
            tabs["coming"] = [r["body"] for r in store.worked(c, "claim-coming")]
            if person == "CODY":
                assert tabs["held"] and tabs["ready"]
            for name in claims.VIEWS:
                counts, items = claims.claim_queue(c, name)
                assert counts == {k: len(rows) for k, rows in tabs.items()}
                assert items == tabs[name]


def test_each_list_filters_before_looking_up_names_without_losing_work(a, cody, staff):
    engine.ensure(a, "along")
    nurse = staff("RN", "North")
    for person in ("CODY", nurse.row["person_id"]):
        with db.as_person(a, person, snapshot=True) as c:
            now = c.execute("select now_at from agency_clock").fetchone()["now_at"]
            cutoff = (now.date() + timedelta(days=2)).isoformat()
            keep = {
                "visit-yes": lambda b: b["state"] in ("no word", "not asked", "no cover", "no door", "changed") and b["date"] <= cutoff,
                "visit-gap": lambda b: True,
                "need-line": lambda b: b["state"] in ("overdue", "due soon", "can't tell"),
                "claim-check": lambda b: b["stage"] in ("held", "ready for a person", "rejected"),
                "concern": lambda b: b["state"] != "closed",
                "denial-line": lambda b: b["state"] in ("decide", "appeal it", "waiting for an answer"),
            }
            for kind, wanted in keep.items():
                all_items = store.worked(c, kind)
                assert lists._queue_items(c, kind, now) == [
                    dict(r["body"], key=r["key"], pid=r["patient"]) for r in all_items if wanted(r["body"])
                ]


def test_visit_keys_keep_history_and_hide_future_edits(a, cody, staff):
    """A move updates the date. The original day must still reconstruct at an earlier time."""
    with db.as_person(a, "CODY") as c, c.transaction(force_rollback=True):
        clock = c.execute("select now_at from agency_clock").fetchone()["now_at"]
        old_day = clock.date().isoformat()
        new_day = (clock.date() + timedelta(days=1)).isoformat()
        earlier = clock - timedelta(microseconds=1)
        before = cover.schedule(c, old_day, old_day, asof=earlier)
        current = cover.schedule(c, old_day, old_day)
        moved = next(v for v in before if v in current)
        vid, pid = moved["visit_id"], moved["patient_id"]
        store.put(c, "visits", vid, {"date": new_day}, pid)
        assert vid not in {v["visit_id"] for v in cover.schedule(c, old_day, old_day)}
        assert dict(moved, date=new_day) in cover.schedule(c, new_day, new_day)
        snapshot = cover.schedule(c, old_day, old_day, asof=earlier)
        assert moved in snapshot
    nurse = staff("RN", "North")
    for person in ("CODY", nurse.row["person_id"]):
        with db.as_person(a, person, snapshot=True) as c:
            expected = c.execute("""
                select record_key key, patient_id patient, branch, first_known, last_known, body
                  from record where source='visits' and patient_id=%s order by first_known,record_key
            """, (pid,)).fetchall()
            assert store.find(c, "visits", pid) == expected


def test_scheduling_reuses_durations_within_one_search_only(a, cody, monkeypatch):
    engine.ensure(a, "along")
    with db.as_person(a, "CODY") as c:
        now = c.execute("select now_at from agency_clock").fetchone()["now_at"]
        every = visit_yes.visits(c, now)
        v = next(x for x in every if x["status"] == "scheduled" and x["staff"])
        assert visit_yes.one(c, v["visit"], now) == v
        assert visit_yes.visits(c, now, patient=v["patient"]) == [x for x in every if x["patient"] == v["patient"]]
        calls = []
        original = cover.usual

        def count(conn):
            calls.append(conn)
            return original(conn)

        monkeypatch.setattr(cover, "usual", count)
        monkeypatch.setattr(visit_yes, "deadline", lambda *args: (None, None, None))
        # A full search visits seven days but reuses one set of duration estimates.
        all_times = visit_yes.fits(c, a, v, None, now, most=100)
        assert len(calls) == 1
        by_day = {}
        for slot in all_times:
            by_day.setdefault(slot["start"][:10], []).append(slot)
        expected = []
        while len(expected) < 3 and any(by_day.values()):
            expected.extend([slots.pop(0) for slots in by_day.values() if slots][:3 - len(expected)])
        assert visit_yes.fits(c, a, v, None, now) == sorted(expected, key=lambda x: x["start"])
        assert len(calls) == 2


def test_referral_screen_reads_referrals_once(cody, monkeypatch):
    original = store.find
    calls = []

    def checked(c, source, *args, **kwargs):
        if source == "referrals":
            calls.append(source)
        return original(c, source, *args, **kwargs)

    monkeypatch.setattr(store, "find", checked)
    assert cody.get("/operations/referrals").status_code == 200
    assert calls == ["referrals"]
