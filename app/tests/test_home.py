"""The handoff, agency questions and roster use the same clocks as the chart."""
import re
import time

from faith import db, people, store
from faith.areas import patients, today


def test_handoff_matches_dates_and_does_not_read_whole_histories(a, cody, staff, monkeypatch):
    def limited_read(c, kind, patient=None, key=None):
        assert kind != "clock" or patient or key, "A list fetched every clock history"
        return original(c, kind, patient, key)

    original = store.worked
    monkeypatch.setattr(store, "worked", limited_read)
    handoff = cody.text("/")
    assert "See all " in handoff and "Patient roster" in cody.text("/patients")

    manager = staff("Branch manager", "North")
    nurse = staff("RN", "North")
    assert "My clinical day" in nurse.text("/")
    with db.as_person(a, "CODY") as c:
        live = {r["id"] for r in people.roster(c) if r["status"] in people.HERE}
    for person, page in (("CODY", handoff), (manager.row["person_id"], manager.text("/")),
                         (nurse.row["person_id"], None)):
        # Intentionally pass the entire agency to exercise database row security.
        with db.as_person(a, person) as c:
            items, questions = today.cases(c, live, {})
            rows = c.execute("""select patient_id pid, body->>'name' name,
                                      body->>'state' state, body->>'asks' question
                                 from worked_out where source = 'clock' order by record_key""")
            expected, waiting = [], {}
            for r in rows:
                if r["pid"] not in live:
                    continue
                if r["question"]:
                    waiting.setdefault(r["question"], set()).add(r["pid"])
                elif r["state"] in patients.WORRY:
                    expected.append((r["pid"], r["name"], r["state"]))
        assert [(i["pid"], i["what"], i["state"]) for i in items] == expected
        assert questions == waiting
        if page:
            assert len(items) == int(re.search(r"See all (\d+)", page)[1])
            # Every row now links to the particular task or deadline within that patient's chart.
            from urllib.parse import unquote
            links = re.findall(r'<a href="/patients/([^/?"]+)(?:/needs)?\?(?:line|task)=([^"]+)" class="task-link"', page)
            assert {(i["pid"], i["clock_id"]) for i in items} == {
                (pid, unquote(key).removeprefix(pid + ":need:clock:")) for pid, key in links}


def test_handoff_rechecks_a_changed_clock_and_reads_one_snapshot(a, cody, monkeypatch):
    from faith import engine, lists
    ensure, short = engine.ensure, lists.short
    calls = []

    def changed(*args):
        state = ensure(*args)
        calls.append(state["revision"])
        if len(calls) == 1:
            # Simulate a move between ensure and the first read as Cody.
            with db.as_person(a, "CODY") as c:
                c.execute("select set_clock(now_at) from agency_clock")
        return state

    def moved_after_read(c):
        with db.as_person(a, "CODY") as other:
            other.execute("select set_clock(now_at + interval '1 day') from agency_clock")
        return short(c)

    monkeypatch.setattr(engine, "ensure", changed)
    monkeypatch.setattr(lists, "short", moved_after_read)
    try:
        page = cody.text("/")
        assert len(calls) == 2 and calls[0] != calls[1]
        assert "Monday, Jun 15, 2026" in page and "Jun 16" not in page.split("<main")[0]
    finally:
        with db.as_person(a, "CODY") as c:
            c.execute("select set_clock('2026-06-15 23:59')")


def test_markup_escapes_text_and_attribute_values_once():
    from faith.ui.html import el
    text = '''hello "there" <a> & 'bye' '''
    safe = 'hello &#34;there&#34; &lt;a&gt; &amp; &#39;bye&#39; '
    item = el("div", [text, el("br"), el("i", text)], data_text=text, hidden=True, title=False)
    assert item == f'<div data-text="{safe}" hidden>{safe}<br><i>{safe}</i></div>'


def test_first_visit_gauge_and_list_match_chart_clocks_by_role(a, cody, staff):
    manager = staff("Branch manager", "North")
    for who, person in [(cody, "CODY"), (manager, manager.row["person_id"])]:
        home = who.text("/")
        page = who.text("/list/late")
        with db.as_person(a, person) as c:
            clocks = c.execute("""
                select t.patient_id, t.body->>'state' state, t.body->>'done_at' done, t.body->>'due' due,
                       (t.body->>'done_at')::timestamp < (t.body->>'opened_at')::timestamp conflict
                  from worked_out t join record r on r.patient_id=t.patient_id and r.source='referrals'
                 where t.source='clock' and t.record_key=t.patient_id || ':first-visit'
                   and t.body->>'state' in ('done on time', 'done late')
                   and (r.body->>'received_at')::timestamp > (select now_at from agency_clock) - interval '30 days'
            """).fetchall()
        late = {r["patient_id"] for r in clocks if r["state"] == "done late"}
        assert clocks and late
        if person == "CODY":
            assert any(r["patient_id"] in late and r["done"][:10] == r["due"][:10] for r in clocks)
        assert set(re.findall(r'data-href="/patients/([^"]+)"', page)) == late
        excluded = sum(r["conflict"] for r in clocks)
        if excluded: assert f"{excluded} excluded for conflicting times" in home
        of = len(clocks) - excluded
        assert f"First visits on time</strong><span><b>{of - len(late)}</b> of {of}" in home


def test_new_today_opens_without_reading_the_whole_agency(cody, staff):
    """It took four seconds when the database asked who may see every record there has ever been before it looked at the date."""
    for who in (cody, staff("RN", "North"), staff("Biller")):
        who.get("/new")
        began = time.monotonic()
        assert who.get("/new").status_code == 200
        assert time.monotonic() - began < 2


def test_the_roster_opens_for_every_page_that_needs_a_patient(cody):
    """Two pages of FAITH's own aren't on the design's list, and asking for a patient for one of them was an error."""
    for page in ("WKS", "WOR"):
        assert cody.get(f"/patients?for={page}").status_code == 200, page
