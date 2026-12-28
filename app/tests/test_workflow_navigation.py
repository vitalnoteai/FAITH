"""Starting a task should never pick a different record for the user."""
from html import unescape
import re
from urllib.parse import unquote

from faith import db


def main(p, url):
    result = p.get(url)
    assert result.status_code == 200
    return result.get_data(as_text=True).split("<main", 1)[1].split("</main>", 1)[0]


def test_daily_work_and_tools_respect_current_role(cody, staff):
    daily = main(cody, "/")
    assert daily.index("Patient tasks") < daily.index("Visits completed today")
    for path in ("/practice/review", "/practice/add/patients", "/operations/referrals?upload=1", "/more#staff-role"):
        assert path in daily and path in main(cody, "/tools")
    assert 'name="packet"' in main(cody, "/operations/referrals?upload=1")
    assert 'name="packet"' not in main(cody, "/operations/referrals")
    assert "/practice/scenes" in main(cody, "/tools")
    assert "/practice/scenes" not in main(staff("Quality lead"), "/tools")
    sales = staff("Business development")
    tools = main(sales, "/tools")
    for path in ("/practice/review", "/practice/add", "/patients", "/operations/referrals?upload=1", "/more"):
        assert path not in tools
    assert "/practice/review" not in sales.text("/find?q=upload")
    assert "/practice/review" in cody.text("/find?q=upload")
    assert cody.get("/go/CM02").location == "/communications/inbox"


def test_roster_requires_a_choice_even_after_a_previous_patient(cody):
    main(cody, "/patients/MU-0001")
    roster = main(cody, "/patients?for=CN01&q=MU-0002")
    assert "MU-0001" not in roster and "/patients/MU-0002/needs" in roster
    assert "Date of birth" in roster and "Open overview" not in roster
    assert "/patients?for=CN01" in main(cody, "/tools")
    assert not re.search(r'/patients/MU-[0-9]+', main(cody, "/patients?q=zzzznoname"))


def test_filter_opens_only_the_requested_task(cody):
    for status in ["overdue", "due+soon", "can%27t+tell"]:
        daily = main(cody, "/?status=" + status)
        for value in re.findall(r'data-state="(.*?)"', daily):
            assert unescape(value) == unquote(status.replace("+", " "))
    daily = main(cody, "/?status=overdue")
    pid, key = re.search(r'/patients/(MU-\d+)/needs\?line=([^"]+)', daily).groups()
    detail = main(cody, f"/patients/{pid}/needs?line={key}")
    assert "How to complete this task" in detail and pid in detail
    stale = main(cody, f"/patients/{pid}/needs?line=invalid")
    assert "This task is no longer available" in stale
    assert 'data-open="give"' not in stale and 'data-open="stuck"' not in stale


def test_aged_orders_open_the_matching_order_and_patient(cody, a):
    page = main(cody, "/list/orders?age=14")
    with db.as_person(a, "CODY") as c:
        expected = {r["record_key"]: r["patient_id"] for r in c.execute(
            """select record_key, patient_id from record, agency_clock where source='orders'
            and body->>'signed' is null and now_at::date - (body->>'taken')::date > 14""")}
    rows = re.findall(r'data-href="/orders/([^"]+)"[^>]*>.*?href="/patients/([^"]+)"', page)
    assert len(rows) == len(expected) > 0 and dict(rows) == expected
    assert rows[0][1] in main(cody, "/orders/" + rows[0][0])


def test_chart_counts_open_the_same_patient_and_status(cody, a):
    from urllib.parse import urlencode
    from faith.areas.needs import task_groups
    main(cody, "/")
    with db.as_person(a, "CODY") as c:
        pid = c.execute("""select patient_id from worked_out where source='need-line'
            group by patient_id having bool_or(body->>'state'='overdue') and bool_or(body->>'state'='done')
            order by count(*) desc limit 1""").fetchone()["patient_id"]
        tasks = [r["body"] for r in c.execute("select body from worked_out where source='need-line' and patient_id=%s", (pid,))]
    chart = unescape(main(cody, f"/patients/{pid}"))
    assert "Current care and tasks" in chart and "Digital Twin" not in chart
    assert not re.search(r">[^<]*\blines?\b[^<]*<", chart, re.I)
    for status, group in task_groups(tasks).items():
        url = f"/patients/{pid}/needs?" + urlencode(dict(status=status))
        assert re.search(re.escape(f'href="{url}"') + r'[^>]*>[^<]*<b>' + str(len(group)) + r'</b>', chart)
        detail = main(cody, url)
        assert detail.count('class="cnItem"') == len(group)
        for task in group:
            assert task["what"] in unescape(re.sub("<[^>]+>", "", detail))
    assert cody.get("/go/IN01").location == "/patients"
    assert "digital twin" not in cody.text("/find?q=twin").lower()


def test_clinician_chooses_the_visit_from_their_notes(a, cody):
    from conftest import Person
    main(cody, "/")
    with db.connect(a, "owner") as c:
        today = c.execute("""select p.login, r.record_key visit, r.patient_id pid from person p join record r
                on r.body->>'staff_id'=p.person_id where r.source='visits' and r.body->>'date'='2026-06-15'
                and r.body->>'status'='done' and p.role='RN' and p.active order by p.login, r.record_key""").fetchall()
    me = today[0]
    nurse = Person(a, me["login"], a["staff_password"])
    assert nurse.get("/go/ADP1").location == "/my/visit-notes"
    assert "/my/visit-notes" in nurse.text("/find?q=adapt")
    chart = main(nurse, "/my/visit-notes?patient=" + me["pid"])
    assert f"/visits/{me['visit']}/draft" in chart
    assert all(f"/visits/{r['visit']}/draft" not in chart for r in today if (r["pid"], r["login"]) != (me["pid"], me["login"]))
    assert nurse.get(f"/visits/{me['visit']}/draft").status_code in (200, 302)
    assert cody.get("/my/visit-notes").status_code in (403, 404)


def test_measure_topic_opens_only_current_results_for_that_branch(cody):
    from faith.engine.measures import LIVE
    page = main(cody, "/measures?topic=Visits&branch=North")
    assert set(re.findall(r'data-live="([^"]+)"', page)) == {k for k, m in LIVE.items() if m["family"] == "Visits"}
    assert "/measures/M02.04?branch=North" in page
    assert not re.search(r'<a [^>]*><a ', page)
    assert 'data-proposed=' not in page
    assert cody.get("/go/ME02").location == "/measures"
