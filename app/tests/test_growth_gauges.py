"""Business development handoff. The first tap should show exactly what was counted."""
from datetime import date, timedelta
import html
import re

from faith import db, store
from faith.areas.growth import rep_gauges


def test_promises_use_thirty_finished_days_and_visits_include_today():
    day = date(2026, 6, 15)
    def ago(n): return (day - timedelta(days=n)).isoformat()
    promises = [dict(promised={"start": ago(i)}, started=ago(i), no_staff=i == 2) for i in (31, 30, 2, 1, 0)]
    promises.append(dict(promised={"start": ago(6)}, started=None, no_staff=False))
    referrals = [dict(day=ago(i), started=ago(i), late=i in (1, 2), time_conflict=i == 2) for i in (30, 29, 2, 1, 0)]
    referrals.append(dict(day=ago(3), started=None))
    measures = rep_gauges(day, promises, referrals, [])
    rows, gauge = measures["starts"]
    assert rows == promises[1:4] + promises[-1:]
    assert (gauge["n"], gauge["of"], gauge["outcome"]) == (2, 4, "2 starts to review")
    rows, gauge = measures["visits"]
    assert rows == referrals[1:5]
    assert (gauge["n"], gauge["of"], gauge["outcome"]) == (2, 3, "1 late")
    assert gauge["breakdown"] == ("1 excluded for conflicting times",)


def test_arrival_counts_are_distinct_from_remaining_gaps():
    offices = [dict(packet=dict(complete=3, arrived=5, unresolved=1)),
               dict(packet=dict(complete=4, arrived=4, unresolved=0)),
               dict(packet=dict(complete=0, arrived=0, unresolved=0))]
    rows, gauge = rep_gauges(date(2026, 6, 15), [], [], offices)["packets"]
    assert rows == offices[:2]
    assert (gauge["n"], gauge["of"], gauge["outcome"]) == (7, 9, "2 incomplete on arrival")
    assert gauge["breakdown"] == ("1 with gaps still open",)
    empty = rep_gauges(date(2026, 6, 15), [], [], [])
    assert all(not rows and not gauge["of"] for rows, gauge in empty.values())


def test_rep_can_open_the_counted_records_in_their_branch(a, cody, staff):
    rep = staff("Business development", "North")
    def main(path):
        response = rep.get(path)
        assert response.status_code == 200
        return response.get_data(as_text=True).split("<main", 1)[1].split("</main>", 1)[0]
    home = main("/")
    with db.as_person(a, rep.row["person_id"]) as c:
        day = c.execute("select now_at from agency_clock").fetchone()["now_at"].date()
        promises = [r["body"] for r in store.worked(c, "promise-line")]
        visits = [r["body"] for r in store.worked(c, "referral-line")]
        offices = [r for r in store.worked(c, "partner") if r["body"]["packet"]["arrived"]]
    since = day - timedelta(days=30)
    expected = {
        "starts": {x["referral"] for x in promises if x["promised"] and since <= date.fromisoformat(x["promised"]["start"]) < day},
        "visits": {x["referral"] for x in visits if x["started"] and since < date.fromisoformat(x["day"]) <= day},
        "packets": {o["key"] for o in offices},
    }
    assert all(expected.values())
    for key, records in expected.items():
        path = f"/?review={key}"
        assert f'href="{path}"' in home
        shown = main(path)
        assert "Back to handoff" in shown and "/patients/" not in shown
        assert len(re.findall(r"<tr\b", shown)) == len(records) + 1
        assert all(record in shown for record in records)
        first = re.search(r'data-href="([^"]+)"', shown)
        assert first and rep.get(html.unescape(first[1])).status_code == 200
    assert "Back to handoff" not in cody.text("/?review=starts")
