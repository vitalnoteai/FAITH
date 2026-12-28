"""HH-581 and HH-688. Follow a charted call from notification through documented closure."""
from conftest import Person
from faith import db, engine, line, store


def test_an_emergency_chart_entry_needs_its_own_evidence(a, cody, staff):
    cody.post("/clock", day="2026-06-15", time="11:05")
    nurse = staff("Patient care manager", "North")
    with db.as_person(a, nurse.row["person_id"]) as c:
        pid = store.find(c, "patients")[0]["key"]
        doc = f"{pid}-test-call"
        store.put(c, "documents", doc, dict(doc_id=doc, patient_id=pid, kind="Coordination note",
                  known_at="2026-06-15T11:05", dated="2026-06-15", signed_at="2026-06-15",
                  author="Test clinician", text="She says she cannot breathe."), pid, why="A simulated phone note")

    def current():
        engine.ensure(a)
        with db.as_person(a, nurse.row["person_id"]) as c:
            hits = [r["body"] for r in store.worked(c, "concern", pid)
                    if r["body"].get("chart_alert", {}).get("document") == doc]
        assert len(hits) == 1
        return hits[0]

    b = current()
    title = b["chart_alert"]["title"]
    assert b["chart_alert"]["kind"] == "chart-emergency"
    assert b["due"] == "2026-06-15T11:05"
    assert title in nurse.text("/notifications?for=concern:" + b["concern"])
    assert title not in staff("Patient care manager", "South").text("/notifications")
    url = "/operations/escalations/" + b["concern"]
    page = nurse.text(url)
    assert doc in page and title in page and "What establishes the outcome?" in page
    nurse.post(url + "/note", words="Waiting for confirmation.")
    nurse.post(url + "/answer", words="I called.", told="The patient")
    assert current()["state"] != "closed"
    nurse.post(url + "/answer", proof="crew", told="The doctor", words="She confirmed the crew was there.")
    result = current()
    assert result["state"] == "closed" and "crew" in result["closed"]["words"]
    assert title not in nurse.text("/notifications")


def test_being_on_call_grants_no_chart_access_and_only_confirmed_handoff_reaches_them(a, cody, staff):
    cody.post("/clock", day="2026-05-26", time="02:10")
    desk = staff("Patient care manager", "North")
    with line.as_line(a) as c:
        rn = line.covered(c, "North", line.now_of(c))["route"]["nurse"]
    with db.connect(a, "owner") as c:
        login = c.execute("select login from person where person_id = %s", (rn,)).fetchone()["login"]
        pid = c.execute("""select record_key id from record p where p.source = 'patients' and p.branch = 'North'
                           and not exists (select 1 from care_team t where t.patient_id = p.patient_id and t.staff_id = %s)
                           order by record_key limit 1""", (rn,)).fetchone()["id"]
    on_call = Person(a, login, a["staff_password"])
    doc = pid + "-night-call"
    words = "I cannot breathe. My neighbor is here."
    with db.as_person(a, desk.row["person_id"]) as c:
        store.put(c, "documents", doc, dict(doc_id=doc, patient_id=pid, kind="Coordination note",
                  known_at="2026-05-26T02:10", dated="2026-05-26", signed_at="2026-05-26",
                  author="Test clinician", text=words), pid, why="A simulated call at night")
    engine.ensure(a)
    with db.as_person(a, desk.row["person_id"]) as c:
        b, = [r["body"] for r in store.worked(c, "concern", pid) if r["body"].get("chart_alert", {}).get("document") == doc]
    assert b["chart_alert"]["owner"] == b["owner"]["role"] == "Patient care manager"
    url = "/operations/escalations/" + b["concern"]
    assert words not in on_call.text("/notifications")
    assert on_call.get(url).status_code == 404
    assert on_call.post(url + "/call-now", document=doc).status_code == 404
    assert "alert the on-call team" in desk.text(url)
    result = desk.post(url + "/call-now", document=doc)
    assert result.status_code in (302, 303)
    with line.as_line(a) as c:
        response, = [r for r in store.find(c, "emergency", pid) if r["body"]["what_she_said"] == words]
    assert rn in {x["person"] for x in response["body"]["called"]}
    assert words in on_call.text("/emergencies/" + response["key"])
    assert on_call.get(url).status_code == 404
    assert "Follow the emergency" in desk.text(url)
    desk.post(url + "/call-now", document=doc)
    with line.as_line(a) as c:
        assert len([r for r in store.find(c, "emergency", pid) if r["body"]["what_she_said"] == words]) == 1
