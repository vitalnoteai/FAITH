"""Staff account changes, permissions and retries on the practice agency.
# last: These tests hire temporary staff and change their access.
"""
import re
import secrets

from conftest import Person
from faith import db


def hire(admin, branch="North"):
    return admin.post("/admin/people/start", first="Tess", last="Practice",
                      role="Scheduler", branch=branch, once=secrets.token_urlsafe(12))


def credential(page):
    assert page.status_code == 200 and "no-store" in page.headers["Cache-Control"]
    return re.search(r'class="firstword">([^<]+)<', page.get_data(as_text=True))[1]


def new_staff(admin):
    page = hire(admin)
    who = re.search(r'/admin/people/(EMP-\d+)', page.get_data(as_text=True))[1]
    return who, credential(page)


def test_branch_jobs_cannot_be_created_for_the_whole_agency(a, staff):
    admin = staff("Human resources lead")
    with db.connect(a) as c:
        count = "select count(*) n from person"
        before = c.execute(count).fetchone()
        assert hire(admin, "All").status_code == 302
        assert c.execute(count).fetchone() == before


def test_repeat_reset_preserves_the_credential_already_handed_over(a, staff):
    admin = staff("Human resources lead")
    who, old = new_staff(admin)
    url = "/admin/people/" + who
    key = secrets.token_urlsafe(12)
    new = credential(admin.post(url + "/password", once=key))
    again = admin.post(url + "/password", once=key)
    assert again.status_code == 302 and again.location == url
    receipt = admin.get("/receipt/" + key).get_json()
    assert receipt["state"] == "done" and old not in str(receipt) and new not in str(receipt)
    assert Person(a, who, old).r.status_code == 401
    assert Person(a, who, new).get("/more").location == "/first-password"


def test_hosted_reactivation_cannot_restore_a_revoked_password(a, staff):
    admin = staff("Human resources lead")
    admin.c.application.k.s["shape"] = "hosted"
    who, first = new_staff(admin)
    url = "/admin/people/" + who
    worker = Person(a, who, first)
    worker.csrf = re.search(r'name="csrf" value="([^"]+)"', worker.text("/first-password"))[1]
    own = secrets.token_urlsafe(20)
    assert worker.post("/first-password", password=own, again=own).status_code == 302
    assert worker.get("/more").status_code == 200
    assert admin.post(url + "/off").status_code == 302
    assert worker.get("/more").location == "/sign-in"
    assert admin.post(url + "/password").status_code == 302
    replacement = credential(admin.post(url + "/on"))
    assert worker.get("/more").location == "/sign-in"
    assert Person(a, who, own).r.status_code == 401
    assert Person(a, who, replacement).get("/more").location == "/first-password"
    assert admin.post(url + "/on").status_code == 302
    assert Person(a, who, replacement).r.status_code == 302


def test_expired_credentials_are_visible_in_people(a, staff):
    admin = staff("Human resources lead")
    who, _ = new_staff(admin)
    with db.connect(a, "owner") as c:
        c.execute("update person set first_until = now() where person_id = %s", (who,))
    assert "Expired" in admin.text("/admin/people/" + who)
    assert "Expired" in admin.text("/admin/people?show=all&q=Tess")
