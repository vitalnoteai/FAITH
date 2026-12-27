"""Step 11's pages were built side by side. These are the places where one leans on another."""
import re
import pytest
from conftest import Person
from faith import db
from test_step11_admin import N, person, one, rows
from test_step11_adding import LINES

def test_somebody_added_from_a_file_can_get_a_first_password_and_sign_in(a, cody):
    """Adding makes the person (HH-728). The people page gives them a way in (AD02). Neither one leaves them stuck."""
    last = f"Joinwell{next(N)}"; cody.post("/practice/add/staff", **{**LINES["staff"], "last": last, "made_up": "yes"}); who = rows(a, "select person_id p from person where name = %s", f"Nora {last}")[0]["p"]; hr = person(a, one(a, "Human resources lead"))
    assert "None until they get a first password" in hr.text(f"/admin/people/{who}")
    r = hr.post(f"/admin/people/{who}/password"); m = re.search(r'class="firstword">([^<]+)<', r.get_data(as_text=True)); assert m, r.status_code
    p = Person(a, who, m[1]); assert "/first-password" in p.get("/").headers["Location"]
    p.csrf = re.search(r"name=\"csrf\" value=\"([^\"]+)\"", p.text("/first-password"))[1]; assert p.post("/first-password", password="four quiet herons", again="four quiet herons").status_code == 302
    assert Person(a, who, "four quiet herons").get("/more").status_code == 200

def test_every_settings_page_shows_the_same_tabs(cody):
    """Six pages, three builders, one row of tabs."""
    rows_of = {}
    for sid in ("AD01", "AD02", "AD10"):
        nav = re.search(r'<nav class="routeTabs".*?</nav>', cody.text(cody.get(f"/go/{sid}").headers["Location"]), re.S)[0]; rows_of[sid] = re.findall(r">([^<]+)</a>", nav)
    assert rows_of["AD01"] == rows_of["AD02"] == rows_of["AD10"] == ["Organization", "Delegation", "Sources", "Permissions", "Support"], rows_of

def test_records_that_havent_gone_live_are_in_no_count(a):
    """An agency being moved in waits for a yes. The counts of what came from where wait with it."""
    import inspect; from faith import schema
    text = inspect.getsource(schema); made = {m[1]: m[2] for m in re.finditer(r"create function (\w+)\(.*?\$\$(.*?)\$\$", text, re.S)}
    for f in ("came", "pipes", "still_has"): assert "not_live()" in made[f], f

def test_the_side_menu_leads_to_a_patient_from_every_page_that_calls_something_a_case(a, cody):
    """The page that follows one problem calls the problem a case, and so does the patient twin, about a patient. The menu mixed them up and led nowhere."""
    from faith.screens import Live
    k = cody.c.application.k
    assert k.live.url("IN01", case="promise-7", patientId="MU-0001") == "/intelligence/MU-0001/twin" and k.live.url("IN02", patientId="MU-0002") == "/intelligence/MU-0002/evidence" and k.live.url("IN01", case="promise-7") == "/go/IN01"

def test_a_page_never_hands_its_own_id_to_a_page_where_it_means_something_else(a, cody, staff):
    """An incident's number went along to the rule page, which has rules by that name and no such incident. The four pages about one workflow do share theirs."""
    k = cody.c.application.k; g_ = {"id": "INC-043", "patientId": "MU-0001"}; at = lambda here, to: k.live.url(to, **k.its(here, to, g_))
    assert at("AD11", "AD07") == "/go/AD07?patientId=MU-0001" and at("WF02", "WF03") == "/workflows/INC-043/design" and at("AD11", "AD11") == "/administration/incidents/INC-043"
    lead = staff("Quality lead"); r = lead.get("/go/AD11"); u = r.headers.get("Location")
    if u: t = lead.text(u); bad = [x for x in re.findall(r'<a href="([^"]+)"', t.split('class="routeTabs"')[1].split("</nav>")[0]) if lead.get(x).status_code >= 400]; assert not bad, bad
