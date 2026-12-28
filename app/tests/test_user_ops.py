"""Staff account changes, permissions and retries on the practice agency.
# last: These tests hire temporary staff and change their access.
"""
import re
import secrets

import pytest
from conftest import Person
from faith import cli, db, host, hosted_access
from faith.areas import base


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


@pytest.fixture(scope="module")
def hosted():
    s = cli.make("staff_" + secrets.token_hex(6), "Practice staff")
    try:
        password = secrets.token_hex(16)
        with db.connect(s, "owner") as c:
            cli.start(c, "2026-06-16", password)
        s["shape"] = host.shape(s)
        cli.finish(s, password)
        hosted_access.install(s)
        hosted_access.install(s)  # a restart is safe
        yield s
    finally:
        cli.drop(s["slug"])


def test_hosted_reactivation_cannot_restore_a_revoked_password(hosted):
    a = hosted
    admin = Person(a, "cody", a["founder_password"])
    who, first = new_staff(admin)
    url = "/admin/people/" + who
    worker = Person(a, who, first)
    worker.csrf = re.search(r'name="csrf" value="([^"]+)"', worker.text("/first-password"))[1]
    own = secrets.token_hex(16)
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


def test_restoring_a_day_cannot_revive_a_disabled_login(hosted):
    admin = Person(hosted, "cody", hosted["founder_password"])
    who, first = new_staff(admin)
    other, other_password = new_staff(admin)
    url = "/admin/people/" + who
    assert admin.post("/place", name="Before staff changes").status_code == 302
    with db.connect(hosted) as c:
        place = c.execute("select max(place_id) n from place").fetchone()["n"]
    assert admin.post(url + "/off").status_code == 302
    assert admin.post(f"/place/{place}/back").status_code == 302
    assert Person(hosted, who, first).r.status_code == 401
    assert "No password" in admin.text(url)
    assert Person(hosted, other, other_password).r.status_code == 302
    replacement = credential(admin.post(url + "/password"))
    assert Person(hosted, who, replacement).r.status_code == 302


def test_expired_credentials_are_visible_in_people(a, staff):
    admin = staff("Human resources lead")
    who, _ = new_staff(admin)
    with db.connect(a, "owner") as c:
        c.execute("update person set first_until = now() where person_id = %s", (who,))
    assert "Expired" in admin.text("/admin/people/" + who)
    assert "Expired" in admin.text("/admin/people?show=all&q=Tess")


def established_staff(a, staff):
    who, first = new_staff(staff("Human resources lead"))
    worker = Person(a, who, first)
    worker.csrf = re.search(r'name="csrf" value="([^"]+)"', worker.text("/first-password"))[1]
    own = secrets.token_hex(16)
    assert worker.post("/first-password", password=own, again=own).status_code == 302
    return who, own


def test_password_change_requires_current_secret_and_ends_all_sessions(a, staff):
    who, old = established_staff(a, staff)
    worker, second = Person(a, who, old), Person(a, who, old)
    assert 'action="/account/password"' in worker.text("/account/preferences")
    new = secrets.token_hex(16)
    for current, proposed, repeat in (("wrong", new, new), (old, new, "other"), (old, old, old),
                                      (old, "short", "short"), (old, " " * 14, " " * 14)):
        r = worker.post("/account/password", password=current, new_password=proposed, again=repeat)
        assert r.location == "/account/preferences"
        assert second.get("/more").status_code == 200
    assert worker.c.post("/account/password", data=dict(password=old, new_password=new, again=new)).status_code == 403
    r = worker.post("/account/password", password=old, new_password=new, again=new)
    assert r.location == "/sign-in"
    assert worker.get("/more").location == second.get("/more").location == "/sign-in"
    assert Person(a, who, old).r.status_code == 401
    assert Person(a, who, new).r.status_code == 302
    with db.connect(a, "owner") as c:
        events = str(c.execute("select * from log where person_id = %s", (who,)).fetchall())
        assert "Changed own password" in events and old not in events and new not in events


def test_a_session_closing_during_password_change_wins(a, staff, monkeypatch):
    from faith.areas import account
    who, old = established_staff(a, staff)
    worker = Person(a, who, old)
    new = secrets.token_hex(16)
    real_hash = account.generate_password_hash

    def revoke(value):
        with db.connect(a, "owner") as c:
            c.execute("delete from session where person_id = %s", (who,))
        return real_hash(value)

    monkeypatch.setattr(account, "generate_password_hash", revoke)
    r = worker.post("/account/password", password=old, new_password=new, again=new)
    assert r.location == "/sign-in"
    assert Person(a, who, old).r.status_code == 302
    assert Person(a, who, new).r.status_code == 401


def test_the_founder_cannot_change_passwords_while_acting_as_staff(a):
    founder = Person(a, "cody", a["founder_password"])
    assert founder.post("/be", person="EMP-001").status_code == 302
    assert 'action="/account/password"' not in founder.text("/account/preferences")
    assert founder.post("/account/password", password=a["founder_password"]).status_code == 403


def test_verification_resumes_the_original_form_without_forwarding_password(a, staff):
    admin = staff("Human resources lead")
    once = secrets.token_urlsafe(12)
    with db.connect(a, "owner") as c:
        c.execute("update session set verified_at = now() - interval '1 hour' where person_id = %s", (admin.row["person_id"],))
    data = dict(first="Holly", last="Practice", role="Scheduler", branch="North")
    url = "/admin/people/start"
    page = admin.post(url, **data, once=once)
    assert f'name="held_once" value="{once}"' in page.get_data(as_text=True)
    r = admin.post("/verify", password=a["staff_password"], to=url, held="yes", held_once=once,
                   once=secrets.token_urlsafe(12), **data)
    assert r.status_code == 200 and not r.location
    html = r.get_data(as_text=True)
    assert f'action="{url}"' in html and a["staff_password"] not in html
    assert 'name="password"' not in html and f'name="once" value="{once}"' in html
    credential(admin.post(url, **data, once=once))
    assert admin.post(url, **data, once=once).status_code == 302
    assert admin.post("/verify", password=a["staff_password"], to="/\t/invalid.test").location == "/"


def test_a_change_turned_down_after_the_password_goes_back_to_its_own_page(a, staff):
    """It went to a second Verify it's you page, and what was typed was gone."""
    admin = staff("Human resources lead")
    with db.connect(a, "owner") as c:
        c.execute("update session set verified_at = now() - interval '1 hour' where person_id = %s", (admin.row["person_id"],))
    data = dict(first="Tess", last="Practice", role="RN")          # a nurse needs a branch
    admin.post("/admin/people/start", **data, back="/admin/people")
    asked = admin.post("/verify", password=a["staff_password"], to="/admin/people/start", back="/admin/people", held="yes",
                       held_once=secrets.token_urlsafe(12), **data)
    page = asked.get_data(as_text=True)
    kept = dict(re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)"', page))
    assert kept["back"] == "/admin/people" and kept["first"] == "Tess"
    assert admin.post("/admin/people/start", **{x: v for x, v in kept.items() if x != "csrf"}).location == "/admin/people"


def test_a_stranger_cant_tell_which_sign_in_names_are_real(a, staff):
    """A name nobody has locks after five wrong tries, the way a real one does. A form that's far too big is turned down without an error."""
    app = staff("Quality lead").c.application
    real = staff("Finance lead").row["login"]
    base.fails.clear()
    said = []
    for name in (real, "nobody-here"):
        c = app.test_client()
        said.append(["Too many tries" in c.post("/sign-in", data=dict(login=name, password="wrong")).get_data(as_text=True) for _ in range(6)])
    base.fails.clear()
    assert said[0] == said[1] == [False] * 5 + [True]
    assert app.test_client().post("/sign-in", data=dict(login="x" * 40_000, password="x")).status_code == 413
