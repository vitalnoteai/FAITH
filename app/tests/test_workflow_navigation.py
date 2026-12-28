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
