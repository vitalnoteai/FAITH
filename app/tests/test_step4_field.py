"""HH-435, 625, 626, 630, 631, 633, 635 to 643 and 646 to 650: a visit from the device to the signed note and the chart.
# parallel: 4
The visits are made up and so are the words. The device here sorts with the same core the phone runs."""
import csv, json, os, random, re, subprocess, sys
from datetime import date, datetime, timedelta
import pytest
sys.path.insert(0, os.path.dirname(__file__))
from conftest import Person
from device import Device, GOOD
from faith import adapt, db, engine, field, web
from faith.adapt import chart, model
from faith.engine import visits as V
from faith.rules import library

DAY, SITTERS = "2026-06-15", {"LPN", "PTA", "COTA", "AIDE", "MSW"}
def rows(a, sql, *v):
    with db.connect(a, "owner") as c: return c.execute(sql, v).fetchall()
def todays(a, day=DAY):
    """That day's visits nobody has started here. Tests share one agency, so each takes visits the others haven't."""
    return rows(a, "select record_key id, patient_id pid, merged(body order by known_at, part_id) b from part where source = 'visits' and known_at <= (select now_at from agency_clock) and patient_id in (select patient_id from part where source = 'visits' and day = %s) group by 1, 2 having merged(body order by known_at, part_id)->>'date' = %s and merged(body order by known_at, part_id)->>'status' = 'scheduled' and record_key not in (select visit from device_sent) order by 1", day, day)
def person(a, pid): x = rows(a, "select login from person where person_id = %s", pid)[0]["login"]; return Person(a, x, a["staff_password"])
@pytest.fixture
def morning(cody): cody.post("/clock", day=DAY, time="07:45"); yield cody
def nurse_visit(a, kind="NURSE", role="RN", skip=0): v = [r for r in todays(a) if r["b"]["visit_type"] == kind and r["b"]["role"] == role and not r["b"].get("arrived")][skip]; return v, Device(person(a, v["b"]["staff_id"]))
def finish(d, vid, lines=None, **say):
    e = d.text(vid, *(lines or GOOD[d.v[vid]["discipline"]])); d.add("arrive", vid, 0); u, n = d.note(vid, e, **say); s = d.sign(vid, u, n); d.sync(); return u, n, d.last[s]

def test_a_fact_entered_once_shows_everywhere(a, morning):
    v, d = nurse_visit(a); u, n, got = finish(d, v["id"], ["Blood pressure 171/93, pulse 82, breathing 18, temperature 98.2, oxygen 95%", "Pain 7 of 10. Lungs clear"] + GOOD["SN"][2:]); assert got["state"] == "kept" and got["chart_state"] == "waiting", got
    d.refresh(); r = [x for x in d.pack["charts"][v["pid"]]["reading"] if x["visit"] == v["id"]] ; assert r == [] or r[0]["values"]["pain"] == "7"          # a reading counts once the visit is made
    d.add("leave", v["id"], 60); d.sync(); d.refresh(); r = [x for x in d.pack["charts"][v["pid"]]["reading"] if x["visit"] == v["id"]][0]; assert r["values"]["pain"] == "7" and r["values"]["bp"] == "171/93" and r["record"] == ["visit-entries", v["id"]]
    doc = rows(a, "select body from record where source = 'documents' and record_key = %s", got["document"])[0]["body"]; assert "Pain 7 of 10" in doc["text"] and doc["author"].endswith(", RN") and doc["visit_id"] == v["id"]
    for who in ("Patient care manager", "Director of nursing"):
        with db.connect(a, "owner") as c: p = c.execute("select login from person where role = %s and (branch = (select branch from part where patient_id = %s and branch is not null limit 1) or branch = 'All' or branch is null) limit 1", (who, v["pid"])).fetchone()
        t = Person(a, p["login"], a["staff_password"]).text(f"/patients/{v['pid']}"); assert v["pid"] in t or doc["dated"] in t or "171/93" in t, who

def test_the_brief_matches_the_record_and_names_a_late_sync(a, morning):
    """Fifty briefs against the records they come from, read here a second way. The ones waiting on somebody's late visit say so."""
    recs = {}
    for r in rows(a, "select source, record_key k, patient_id pid, body b from record where known_at_ok"
                     if False else "select source, record_key k, patient_id pid, merged(body order by known_at, part_id) b from part where known_at <= (select now_at from agency_clock) and source in ('visits', 'orders', 'documents', 'hospital-stays') group by 1, 2, 3"): recs.setdefault(r["pid"], []).append(r)
    ids = [v for v in todays(a) if v["b"]["discipline"] != "AIDE"]; late = [v for v in ids if any(r["source"] == "visits" and r["b"]["status"] == "scheduled" and r["b"]["date"] < DAY for r in recs[v["pid"]])]; pick = random.Random(5).sample([v for v in ids if v not in late], 40) + late[:10]
    engine.ensure(a); briefs = {r["k"]: r["b"] for r in rows(a, "select record_key k, body b from worked_out where source = 'brief'")}; assert len(pick) >= 40
    for v in pick:
        b = briefs[v["id"]]; mine = recs[v["pid"]]; text = " ".join((r["b"].get("text") or "") for r in mine if r["source"] in ("orders", "documents"))
        assert all(k in b for k in ("why", "changed", "order", "last_plan", "questions"))
        for f in [b["why"], b["order"], b["last_plan"], *b["changed"], *b["questions"]]: assert (f["words"] and f["from"] and f["at"] and f["record"]) or f["why"], f          # every one has its source and its age, or says what it can't tell
        if b["last_plan"]["words"]: assert b["last_plan"]["words"].split(". ")[0].rstrip(".") in text, b["last_plan"]
        for x in (r for r in mine if r["source"] == "visits" and r["b"]["status"] == "scheduled" and r["b"]["date"] < DAY): assert any("hasn't come in yet" in m for m in b["missing"]), v["id"]
        if not any(r["source"] == "visits" and r["b"]["status"] == "scheduled" and r["b"]["date"] < DAY for r in mine): assert not b["missing"]

def test_the_rule_in_force_on_the_day_is_the_one_used():
    lib = library.starting(); one, two = (dict(visit_type="SOC", discipline="SN", role="RN", date=x) for x in ("2026-03-31", "2026-04-01"))
    assert field.instrument(one, lib)[0] == "OASIS-E1" and field.instrument(two, lib)[0] == "OASIS-E2" and field.instrument(one, lib)[1].version != field.instrument(two, lib)[1].version
    for r in field.asks(two, lib)["rules"]: assert r["rule"]["name"] and r["rule"]["version"] and r["rule"]["source"]

def test_each_plan_asks_for_its_own_thing_and_no_money_reaches_a_clinician(a, morning):
    k = web.make(a["slug"]).k; lib = library.starting(); said = {}
    engine.ensure(a)
    for r in rows(a, "select distinct on (body->'plan'->>'payer') body b from worked_out where source = 'brief' order by body->'plan'->>'payer', record_key"): said[r["b"]["plan"]["payer"]] = r["b"]["plan"]["words"]
    assert {f"PAY-{i}" for i in range(1, 7)} <= set(said) and len({said[f"PAY-{i}"] for i in range(1, 7)}) == 6, said
    for v in (dict(visit_type="THERAPY", discipline="PT", role="PT", date=DAY),):
        assert "plan-progress" in [r["rule"]["id"] for r in field.asks(v, lib, payer=lib.payer("PAY-3", DAY), low=True)["rules"]] and "plan-progress" not in [r["rule"]["id"] for r in field.asks(v, lib, payer=lib.payer("PAY-3", DAY), low=False)["rules"]]
    for role in ("RN", "LPN", "PT", "PTA", "OT", "ST", "MSW", "AIDE"):
        s = next((v["b"]["staff_id"] for v in todays(a) if v["b"]["role"] == role), None)
        if s: t = json.dumps(Device(person(a, s)).pack); assert "$" not in t and "_cents" not in t and "dollar" not in t, role

def test_scores_come_first_and_the_comparison_after(a, morning):
    """HH-633. The visits are real assessments in the made-up year where an aide helped by hand that week. The clinician scores no help."""
    found = 0
    for v in [r for r in todays(a) if r["b"]["visit_type"] in field.SCORED and r["b"]["role"] not in SITTERS]:
        hands = rows(a, "select 1 from record where source = 'documents' and patient_id = %s and body->>'text' like '%%Helped by hand with the toilet%%' and (body->>'dated')::date between %s::date - 7 and %s::date", v["pid"], DAY, DAY)
        if not hands: continue
        d = Device(person(a, v["b"]["staff_id"])); vid = v["id"]; assert "by hand" not in json.dumps({x: y for x, y in d.v[vid].items() if x not in ("brief",)}) and d.v[vid]["comparison"] is None
        r = d.p.c.get(f"/field/api/compare/{vid}"); assert r.status_code == 403 and "by hand" not in r.get_data(as_text=True)
        items = {n: 6 for n in V.ITEM}; d.add("arrive", vid, 0); s = d.add("scores", vid, 20, items=items); d.sync(); assert d.last[s]["state"] == "kept", d.last[s]; got = d.last[s]["comparison"]; row = next(x for x in got if x["item"] == "toileting_hygiene"); assert row["score"] == 6 and row["said"][0]["words"].startswith("Helped by hand") and row["said"][0]["date"] and row["said"][0]["who"]
        d.add("settle", vid, 21, items={"toileting_hygiene": dict(did="both right", why="")}); assert d.sync()[-1]["state"] == "refused"; d.out = []
        d.add("settle", vid, 22, items={"toileting_hygiene": dict(did="changed", score=3, why="She needed a hand today too")}); d.sync(); b = rows(a, "select body b from record where source = 'function-comparison' and record_key = %s", f"{vid}-FC")[0]["b"]
        assert b["ten_items"]["toileting_hygiene"] == 3 and b["settled"]["toileting_hygiene"]["was"] == 6 and b["shown_at"] >= b["scored_at"][:16] and b["total"] == 57; found += 1
        if found == 3: break
    assert found

def test_nothing_signs_until_every_section_is_opened(a, morning):
    kinds = {}
    for v in todays(a): kinds.setdefault(v["b"]["visit_type"], v)
    assert len(kinds) >= 8
    for kind, v in kinds.items():
        d = Device(person(a, v["b"]["staff_id"])); ask = d.v[v["id"]]["ask"]; e = d.text(v["id"], *(["Bath: done", "Patient signed"] if kind == "AIDE" else GOOD.get(ask["discipline"], GOOD["PT"]))); d.add("arrive", v["id"], 0)
        first = adapt.draft(e, {}, ask); empty = {s["section"]: "Not needed today" for s in first["sections"] if not s["n"]} | ({"interventions": "She asked to stop"} if any(x["kind"] == "need" for x in first["left"]) else {}); loose = {f"{x['n']}:{x['from']}": "narrative" for x in first["unsorted"]}
        whole = adapt.draft(e, dict(not_done=empty, placed=loose), ask)["sections"]
        for shut in [s["section"] for s in whole]:
            u, n = d.note(v["id"], e, base=None, not_done=empty, placed=loose, opened={s["section"]: d.at(30) for s in whole if s["section"] != shut}); d.add("sign", v["id"], 40, version=u, checksum=field.checksum(n["lines"])); d.sync(); got = d.last[d.out[-1]["uid"]]; assert got["state"] == "refused" and ("opened" in got["why"] or "two versions" in got["why"].lower()), (kind, shut, got); d.out = []
            break_ = shut
        assert not rows(a, "select 1 from part where source = 'documents' and body->>'visit_id' = %s and body ? 'version'", v["id"]), (kind, break_)

def test_a_signature_belongs_to_one_version(a, morning):
    v, d = nurse_visit(a, skip=1); vid = v["id"]; u, n, got = finish(d, vid); assert got["state"] == "kept", got
    d.refresh(); e = [dict(n=i["n"], uid=i["uid"], at=x["at"], text=x["text"]) for i in d.v[vid]["versions"][0]["entries"] for x in d.v[vid]["entries"] if x["uid"] == i["uid"]]; more = dict(d.text(vid, "Swelling in both ankles", m=50)[0], n=9); u2, n2 = d.note(vid, e + [more], base=u, m=55); d.sync(); d.refresh()
    one, two = d.v[vid]["versions"]; assert one["signed_by"] and not two["signed_by"] and d.v[vid]["heads"] == [u2] and two["changes_from"]["version"] == u and ["assessment", "Swelling in both ankles"] in two["changes_from"]["added"]
    d.sign(vid, u, n, 56); assert d.sync()[-1]["state"] == "refused"; d.out = []; s = d.sign(vid, u2, n2, 57); d.sync(); assert d.last[s]["state"] == "kept" and d.last[s]["document"].endswith("-N2"); r = rows(a, "select body b from record where source = 'documents' and record_key = %s", d.last[s]["document"])[0]["b"]; assert r["replaces"].endswith("-N1")
    d.sign(vid, u2, dict(lines=[dict(section="assessment", text="Something else")]), 58); assert d.sync()[-1]["state"] == "kept"          # signing the same one twice changes nothing
    assert len(rows(a, "select 1 from part where source = 'documents' and body->>'visit_id' = %s and body ? 'version'", vid)) == 2

def test_the_same_visit_on_two_devices_keeps_both_and_only_its_clinician_picks(a, morning):
    v, one = nurse_visit(a, skip=2); vid = v["id"]; two = Device(one.p, "tablet"); one.add("arrive", vid, 0); one.sync(); e1, e2 = one.text(vid, *GOOD["SN"]), two.text(vid, "Blood pressure 118/70, pulse 71, breathing 16, temperature 98.6, oxygen 97%", *GOOD["SN"][1:]); a1, _ = one.note(vid, e1); a2, n2 = two.note(vid, e2); one.sync(); assert two.sync()[-1]["two"]
    one.refresh(); assert len(one.v[vid]["heads"]) == 2 and "Two versions" in one.v[vid]["held"] and any(i["kind"] == "two versions" for i in one.pack["inbox"])
    s = two.sign(vid, a2, n2); two.sync(); assert two.last[s]["state"] == "refused" and "two versions" in two.last[s]["why"]; two.out = []
    boss = rows(a, "select login from person where role = 'Patient care manager' and branch = (select branch from part where patient_id = %s and branch is not null limit 1)", v["pid"])[0]["login"]; r = Person(a, boss, a["staff_password"]); x = r.c.post("/field/api/sync", json=dict(device="desk", batch=[dict(uid="boss-pick-0001", kind="pick", visit=vid, at=one.at(70), body=dict(version=a2))]), headers={"X-Csrf": r.csrf}); assert x.status_code == 400 or x.get_json()["got"][0]["state"] == "refused"
    two.add("pick", vid, 71, version=a2); two.sync(); one.refresh(); assert one.v[vid]["heads"] == [a2] and not one.v[vid]["held"]; lost = next(x for x in one.v[vid]["versions"] if x["id"] == a1); assert lost["entries"] and {x["text"] for x in one.v[vid]["entries"]} >= {GOOD["SN"][0]}          # the one not picked stays readable
    s = two.sign(vid, a2, n2, 72); two.sync(); assert two.last[s]["state"] == "kept"

def test_everything_sent_twice_lands_once(a, morning):
    v, d = nurse_visit(a, skip=3); vid = v["id"]; e = d.text(vid, *GOOD["SN"]); d.add("arrive", vid, 0); u, n = d.note(vid, e); d.sign(vid, u, n); d.add("leave", vid, 60); batch = list(d.out); d.sync(); count = lambda: rows(a, "select count(*) n from part where patient_id = %s", v["pid"])[0]["n"]; before = count()
    for _ in range(2): d.out = list(batch); r = d.sync(again=True); assert {x["state"] for x in r} == {"already here"}, r
    assert count() == before and [x for x in r if x.get("document")]
    d.out = [dict(batch[0], body=dict(text="Different words", how="type"))]; d.sync(); assert not rows(a, "select 1 from part where source = 'visit-entry' and body->>'words' = 'Different words'")

def test_a_part_that_fails_loses_nothing_else(a, morning):
    v, d = nurse_visit(a, skip=4); vid = v["id"]; good = d.add("entry", vid, 1, text="Lungs clear", how="type"); d.add("entry", vid, 2, text="", how="type"); d.add("entry", "MU-9999-V01", 3, text="Lungs clear", how="type"); d.out.append(dict(uid="x", kind="entry", visit=vid, at="soon", body={})); last = d.add("entry", vid, 4, text="Slept well", how="dictate"); r = d.sync(); assert [x["state"] for x in r] == ["kept", "refused", "refused", "refused", "kept"] and all(x.get("why") for x in r if x["state"] == "refused")

def test_only_the_right_license_opens_an_assessment(a, morning):
    lib = library.starting()
    for kind in ("SOC", "ROC", "RECERT", "FOLLOWUP", "DC", "TRANSFER", "TRANSFER_DC", "DEATH"):
        for role in SITTERS: ok, why = field.may_open(dict(visit_type=kind, date=DAY), role, lib, True); assert not ok and "may do it" in why, (kind, role)
        for role in ("RN",): assert field.may_open(dict(visit_type=kind, date=DAY), role, lib)[0]
    assert not field.may_open(dict(visit_type="SOC", date=DAY), "PT", lib, False)[0] and field.may_open(dict(visit_type="SOC", date=DAY), "PT", lib, True)[0] and not field.may_open(dict(visit_type="REASSESS", date=DAY), "PTA", lib)[0]
    v, d = nurse_visit(a, role="LPN")
    with db.as_person(a, "FAITH-WEB") as c: from faith import store; store.put(c, "visits", v["id"], dict(visit_type="RECERT"), v["pid"])          # the office assigns the practical nurse an assessment
    d.refresh(); assert not d.v[v["id"]]["may_open"] and "registered" in d.v[v["id"]]["why_not"].lower() or "RN" in d.v[v["id"]]["why_not"]; d.add("arrive", v["id"], 0); assert d.sync()[0]["state"] == "refused"

def test_an_aide_has_tasks_and_a_change_reaches_the_nurse_the_same_day(a, morning):
    aides = [v for v in todays(a) if v["b"]["visit_type"] == "AIDE"]; assert len(aides) >= 40; seen = 0
    for who in sorted({v["b"]["staff_id"] for v in aides}):
        d = Device(person(a, who))
        for v in d.v.values():
            assert v["ask"]["sections"] == ["interventions", "signatures"] and v["brief"] is None and not v["scored"] and v["tasks"] is not None and (not v["tasks"]["tasks"] or v["tasks"]["at"] and v["tasks"]["from"]); seen += v["id"] in {x["id"] for x in aides}
        papers = [b for c in d.pack["charts"].values() for b in c.get("documents", ())]; mine = {r["k"] for r in rows(a, "select record_key k from record where source = 'visits' and body->>'staff_id' = %s", who)}; assert all(b["visit_id"] in mine and b["author"].startswith(d.pack["me"]["name"]) for b in papers), papers          # only notes the aide signed, to read back and to correct
        assert not set(s for c in d.pack["charts"].values() for s in c) & {"assessments", "orders", "medicines", "reading", "skilled-need-on-a-patient", "lab-and-imaging"}
    assert seen == len(aides)
    v = aides[0]; d = Device(person(a, v["b"]["staff_id"])); vid = v["id"]; e = d.text(vid, "Bath: done", "Skin care: not done, patient said no", "Told the nurse: left calf looks bigger than the right", "Patient signed", how="tap"); d.add("arrive", vid, 0); r = d.add("report", vid, 5, text="Left calf looks bigger than the right"); u, n = d.note(vid, e); s = d.sign(vid, u, n); d.sync(); assert d.last[r]["state"] == d.last[s]["state"] == "kept", d.last
    m = rows(a, "select body b from record where source = 'message' and record_key = %s", r)[0]["b"]
    if m["to"]["person"]: p = Device(person(a, m["to"]["person"])); assert any(i["kind"] == "message" and "calf" in i["words"] for i in p.pack["inbox"]) and m["made_at"][:10] == DAY
    d.refresh(); assert d.v[vid]["versions"][0]["signed_by"] and d.v[vid]["entries"]          # an aide reads their own visit back

def send_all(a, cody, how, day):
    """HH-637: two hundred notes by one route with ten failures planted."""
    cody.post("/clock", day=day, time="07:45"); todo = [v for v in todays(a, day) if v["b"]["visit_type"] in ("NURSE", "THERAPY", "ASSIST", "AIDE")][:200]; assert len(todo) >= 180; devices, signed = {}, {}; slug = a["slug"]; path = os.path.join(os.environ.get("FAITH_HOME", os.path.expanduser("~/.faith")), slug + ".json"); keep = open(path).read()
    try:
        open(path, "w").write(json.dumps(dict(a, chart_route=how))); chart.TROUBLE.clear()
        for i, v in enumerate(todo):
            s = v["b"]["staff_id"]; d = devices.get(s) or devices.setdefault(s, Device(person(a, s))); disc = d.v[v["id"]]["discipline"]; lines = ["Bath: done", "Patient signed"] if disc == "AIDE" else GOOD["SN" if disc == "SN" else "PT"]; e = d.text(v["id"], *lines); d.add("arrive", v["id"], 0); ask = d.v[v["id"]]["ask"]; f = adapt.draft(e, {}, ask); empty = {x["section"]: "Not needed today" for x in f["sections"] if not x["n"]} | ({"interventions": "None today"} if any(x["kind"] == "need" for x in f["left"]) else {})
            u, n = d.note(v["id"], e, not_done=empty); signed[v["id"]] = (d, u, d.sign(v["id"], u, n))
            if i % 20 == 7: chart.TROUBLE[u] = "The chart didn't answer"
        assert len(chart.TROUBLE) in (9, 10); [d.sync() for d in devices.values()]; state = lambda: {v: rows(a, "select merged(body order by known_at, part_id) b from part where source = 'note-version' and record_key = %s", u)[0]["b"] for v, (d, u, s) in signed.items()}
        bad = [d.last[s] for d, u, s in signed.values() if d.last[s]["state"] != "kept"]; assert not bad, bad[:2]; now = state()
        if how == "side by side":
            assert {b["chart_state"] for b in now.values()} == {"waiting"} and not chart.TROUBLE.keys() - {u for _, u, _ in signed.values()}
            for v, (d, u, s) in list(signed.items())[:12]:
                need = [x["section"] for x in adapt.draft([dict(n=e["n"], at="", text=next(y["text"] for y in d.refresh().v[v]["entries"] if y["uid"] == e["uid"])) for e in now[v]["entries"]], now[v]["decided"], d.v[v]["ask"])["sections"]]
                for i, x in enumerate(need): p = d.add("placed", v, 70 + i, version=u, section=x); d.sync(); assert d.last[p]["chart_state"] == ("arrived" if i == len(need) - 1 else "waiting")
            return
        stuck = {v for v, b in now.items() if b["chart_state"] == "stuck"}; assert stuck == {v for v, (_, u, _) in signed.items() if u in chart.TROUBLE} and all(now[v]["proof_of_arrival"]["why"] for v in stuck); chart.TROUBLE.clear()
        for v, (d, u, s) in signed.items(): d.add("again", v, 80, version=u)
        [d.sync() for d in devices.values()]; now = state(); service = "chart" if how == "approved connection" else "chart files"; landed = rows(a, "select key, count(*) n from outside where service = %s group by 1", service)
        if how != "approved connection":
            for v, (d, u, s) in signed.items(): d.add("again", v, 90, version=u)
            [d.sync() for d in devices.values()]; now = state()          # the chart's list came back
        assert {b["chart_state"] for b in now.values()} == {"arrived"} and len([x for x in landed if x["key"] in {u for _, u, _ in signed.values()}]) == len(signed) and all(x["n"] == 1 for x in landed)
    finally: open(path, "w").write(keep); chart.TROUBLE.clear()
def test_two_hundred_notes_side_by_side(a, morning): send_all(a, morning, "side by side", "2026-06-29")
def test_two_hundred_notes_by_an_approved_connection(a, morning): send_all(a, morning, "approved connection", "2026-06-12")
def test_two_hundred_notes_in_files_after_the_sync(a, morning): send_all(a, morning, "files after the sync", "2026-05-29")

def test_a_visit_made_here_is_the_one_that_happened(a, morning):
    """The made-up year has its own ending for each visit. Once somebody makes the visit, that ending is set aside and nothing is deleted."""
    v, d = nurse_visit(a, skip=5); before = rows(a, "select count(*) n from part")[0]["n"]; u, n, got = finish(d, v["id"]); d.add("leave", v["id"], 60); d.sync(); morning.post("/clock", day="2026-06-16", time="09:00"); d.refresh()
    docs = [x for x in d.p.c.get(f"/field/api/chart/{v['pid']}").get_json()["chart"]["documents"] if x.get("visit_id") == v["id"]]; assert len(docs) == 1 and docs[0]["key"] == got["document"] and rows(a, "select count(*) n from part")[0]["n"] > before and rows(a, "select 1 from set_aside where visit = %s", v["id"])

def test_no_place_for_a_password_to_the_chart():
    root = os.path.join(os.path.dirname(__file__), "..", "faith")
    for d, _, fs in os.walk(root):
        for f in fs:
            if f.endswith((".py", ".js", ".html", ".csv")) and "__pycache__" not in d:
                t = open(os.path.join(d, f), encoding="utf-8").read(); assert not re.search(r"(chart|hchb|homecare homebase)[\w ]{0,20}password\s*=|password[\w ]{0,12}(for|to) (the )?chart\b(?! \()", t, re.I) or "nowhere here to put a clinician's password" in t, f

def test_a_model_can_shorten_and_never_add():
    """HH-646 and HH-650. AI drafting is off. When it's on, whatever it writes comes back through the second reader."""
    e = [dict(n=1, at="", text=GOOD["SN"][0]), dict(n=2, at="", text=GOOD["SN"][1]), dict(n=3, at="", text=GOOD["SN"][2])]; ask = dict(type="NURSE", discipline="SN", sections=["vital_signs", "assessment", "interventions"]); note = adapt.draft(e, {}, ask); assert model.tidy(note, e) == note
    lies = ["Denies any falls at home", "Lisinopril 10 mg once a day", "Left calf swollen and warm", "She walked 200 feet", "Doctor Hale ordered a scan", "Oxygen 88% on room air", "Skin torn on the left forearm", "Pain 9 of 10", "Changed the dressing on the left heel", "Swelling in the legs"]; planted = 0
    for t in lies * 10:
        got = model.tidy(note, e, lambda lines: [dict(line=l["line"], text=t, n=l["n"]) for l in lines]); planted += 1; assert [l["text"] for l in got["lines"]] == [l["text"] for l in note["lines"]] and all(h["text"] == t for h in got["held"])
    assert planted == 100
    down = model.tidy(note, e, lambda lines: 1 / 0); assert down["lines"] == note["lines"]          # turned off or broken in the middle, their own words stay
    short = model.tidy(note, e, lambda lines: [dict(line=l["line"], text=l["text"].replace("Lungs clear", "Lungs clear"), n=l["n"]) for l in lines]); assert all(l.get("drafted") for l in short["lines"]) and [l["text"] for l in short["lines"]] == [l["text"] for l in note["lines"]]
    assert "off" in model.SAYS[False]

def test_what_doesnt_match_in_the_visits_is_one_item_each_with_its_words(a, morning):
    engine.ensure(a); got = rows(a, "select record_key k, patient_id pid, body b from worked_out where source = 'mismatch-visit'"); kinds = {r["b"]["flag"] for r in got}; assert kinds == {"scores_contradict", "need_ended_visits_went_on", "note_copied_forward", "wrong_person_did_assessment"} and len(got) < 120
    text = {}
    for r in rows(a, "select patient_id pid, string_agg(body->>'text', ' ') t from part where source = 'documents' and known_at <= (select now_at from agency_clock) group by 1"): text[r["pid"]] = r["t"]
    for r in got:
        b = r["b"]; assert b["sentence"] and b["who"] and b["closes_with"] and set(b["four_voices"]) == {"documentation", "order", "clinician", "twins"} and all(v.get("blank") or v["says"] and v["from"] and v["at"] for v in b["four_voices"].values())
        for q in re.findall(r"“(.+?)”", b["sentence"]): assert q in text[r["pid"]], b["sentence"]          # their words are in the chart, letter for letter

def test_a_question_goes_to_one_person_and_stays_with_the_asker_until_its_taken(a, morning):
    v, d = nurse_visit(a); pid = v["pid"]; team = d.pack["charts"][pid]["team"]; m = next(x for x in team if x["id"] and x["id"] != v["b"]["staff_id"]); assert "$" not in json.dumps(team)
    u = d.add("ask", pid, 5, to=m["id"], words="Please check the stairs on Friday", kind="Handoff", due="4:00 PM, Jun 15", visit=v["id"]); no = d.add("ask", pid, 6, to="EMP-999", words="Anyone?"); d.sync(); assert d.last[u]["state"] == "kept" and d.last[no]["state"] == "refused" and "care" in d.last[no]["why"]
    d.refresh(); mine = next(x for x in d.pack["sent"] if x["id"] == u); assert mine["to"].startswith(m["name"]) and not mine["taken"] and not any(x["id"] == u for x in d.pack["inbox"])
    o = Device(person(a, m["id"]), "other"); got = next(x for x in o.pack["inbox"] if x["id"] == u); assert got["words"] == "Please check the stairs on Friday" and got["patient"] == pid and got["due"]
    o.add("got", pid, 7, message=u, did="taken", words="I have it. I'll go at noon"); o.sync(); d.refresh(); assert next(x for x in d.pack["sent"] if x["id"] == u)["taken"] and any("noon" in x["words"] for x in d.pack["inbox"])
    s = d.add("got", pid, 8, message=u, did="taken"); d.sync(); assert d.last[s]["state"] == "refused"          # it wasn't sent to the one who asked
    aide = next((x for vv in todays(a) for x in [next((m for m in Device(person(a, vv["b"]["staff_id"])).pack["charts"].get(vv["pid"], {}).get("team", ()) if m["role"] == "AIDE"), None)] if x and vv["b"]["role"] == "RN"), None); assert aide          # an aide can be asked too, and reads that one message and no other
    vv = next(vv for vv in todays(a) if vv["b"]["role"] == "RN" and any(m["id"] == aide["id"] for m in Device(person(a, vv["b"]["staff_id"])).pack["charts"].get(vv["pid"], {}).get("team", ()))); r = Device(person(a, vv["b"]["staff_id"]), "nurse"); w = r.add("ask", vv["pid"], 1, to=aide["id"], words="Skip the shower today", kind="Handoff"); r.add("ask", vv["pid"], 2, to=None, words="Between the nurse and the manager"); r.sync(); assert r.last[w]["state"] == "kept"
    h = Device(person(a, aide["id"]), "aide"); assert {x["words"] for x in h.pack["inbox"] if x["kind"] == "message" and x["patient"] == vv["pid"]} - {"Please check the stairs on Friday"} == {"Skip the shower today"}; h.add("got", vv["pid"], 3, message=w, did="taken"); h.sync(); r.refresh(); assert next(x for x in r.pack["sent"] if x["id"] == w)["taken"]
    stranger = next(r["login"] for r in rows(a, "select login, person_id from person where role = 'RN' order by person_id") if pid not in [p["id"] for p in Device(Person(a, r["login"], a["staff_password"])).pack["patients"]]); q = Device(Person(a, stranger, a["staff_password"]), "far"); z = q.add("ask", pid, 9, to=m["id"], words="Hello"); q.sync(); assert q.last[z]["state"] == "refused"

def test_a_correction_goes_beside_the_note_and_only_the_author_can_make_it(a, morning):
    v, d = nurse_visit(a); pid = v["pid"]; mine = next(x for x in d.pack["charts"][pid]["documents"] if x.get("visit_id") and x["author"].startswith(d.pack["me"]["name"] + ",")); other = [x for x in d.pack["charts"][pid]["documents"] if x.get("visit_id") and not x["author"].startswith(d.pack["me"]["name"] + ",")]
    was = rows(a, "select body from record where source = 'documents' and record_key = %s", mine["key"])[0]["body"]; text = mine["text"] + "\nThe heel is on the left."; bare = d.add("amend", pid, 1, document=mine["key"], text=text, why=""); same = d.add("amend", pid, 2, document=mine["key"], text=mine["text"], why="Checking"); ok = d.add("amend", pid, 3, document=mine["key"], text=text, why="Wrong side in the first note"); no = other and d.add("amend", pid, 4, document=other[0]["key"], text="Changed", why="Mine now"); d.sync()
    assert d.last[bare]["state"] == d.last[same]["state"] == "refused" and d.last[ok]["state"] == "kept" and (not no or d.last[no]["state"] == "refused" and "signed" in d.last[no]["why"])
    new = rows(a, "select body from record where source = 'documents' and record_key = %s", d.last[ok]["document"])[0]["body"]; assert new["replaces"] == mine["key"] and new["correction_reason"] and new["text"] == text and rows(a, "select body from record where source = 'documents' and record_key = %s", mine["key"])[0]["body"]["text"] == was["text"]

def test_the_sentences_the_app_writes_land_in_the_right_part():
    """The app turns a tapped test into a plain sentence. Each one has to sort to what was found, or a measurement would read like something the therapist did."""
    js = open(os.path.join(os.path.dirname(__file__), "..", "faith", "static", "field", "visit.js")).read(); help_, tests, says = re.search(r"const HELP = \[.*?\]", js)[0], *re.search(r"const TESTS = (\{.*?\n\})\nconst SENTENCE = (\{.*?\})\nexport", js, re.S).groups()
    code = help_ + ";const T=" + tests + ",S=" + says + """;const out=[];for(const [d,l] of Object.entries(T))for(const [k,,a] of l)for(const v of Array.isArray(a)?a:['7']){const g={walk:'120',[k]:v};out.push([d,(S[k]||S.walk)(g)])};console.log(JSON.stringify(out))"""
    said = json.loads(subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout); assert len(said) > 30; lib = library.starting()
    for d, s in said:
        n = adapt.draft([dict(n=1, at=DAY + "T09:00:00", how="tap", text=s)], {}, field.asks(dict(visit_type="THERAPY", discipline=d, role=d, date=DAY), lib)); assert [(x["section"], x["text"], x["origin"]) for x in n["lines"]] == [("assessment", s, "measured")] and not n["unsorted"], (s, n["lines"], n["unsorted"])

REG = os.path.join(os.path.dirname(__file__), "..", "..", "registers")
def register(name):
    with open(os.path.join(REG, name + ".csv"), encoding="utf-8", newline="") as h: return list(csv.DictReader(h))

def test_every_kind_of_visit_opens_with_its_own_parts(a, morning):
    """HH-640. Thirty of each kind, or every one there is, against the register."""
    seen = {}
    with db.connect(a, "owner") as c:
        lib = library.read(c)
        for t in register("VISIT-TYPES"):
            for r in c.execute("select body b from record where source = 'visits' and body->>'visit_type' = %s order by record_key limit 40", (t["visit_type"],)).fetchall():
                seen[t["visit_type"]] = seen.get(t["visit_type"], 0) + 1; assert field.asks(r["b"], lib)["sections"] == t["sections_adapt_needs"].split(), t["visit_type"]
        kinds = {r["t"]: r["n"] for r in c.execute("select body->>'visit_type' t, count(*) n from record where source = 'visits' group by 1").fetchall()}
    assert set(kinds) <= set(seen), set(kinds) - set(seen); assert all(seen[k] >= min(30, n) for k, n in kinds.items()), seen          # nothing the agency makes is missing from the register

def test_each_discipline_sees_its_own_parts_and_nobody_elses_visits(a, morning):
    """HH-639."""
    col = dict(SN="nursing", PT="therapy", OT="therapy", ST="therapy", MSW="social_work", AIDE="aide"); part = {x: r for r in register("CHART-SECTIONS") for x in re.findall(r"[a-z_]+", r["in_the_made_up_agency_as"])}; done = set()
    for v in todays(a):
        if v["b"]["discipline"] in done: continue
        d = Device(person(a, v["b"]["staff_id"])); done.add(v["b"]["discipline"]); own = {x["id"] for x in todays(a) if x["b"]["staff_id"] == v["b"]["staff_id"]}
        assert own <= set(d.v) and all(rows(a, "select body->>'staff_id' s from record where source = 'visits' and record_key = %s", i)[0]["s"] == v["b"]["staff_id"] for i in d.v)          # theirs, and nobody else's
        for x in d.pack["visits"]:
            for s in x["ask"]["sections"]: assert part.get(s, {}).get(col[x["discipline"]], "Yes") != "No" or (x["discipline"], s) == ("MSW", "assessment"), (x["discipline"], x["type"], s)          # a social worker's visit has an assessment of its own (VISIT-TYPES), and it isn't the physical one with scores
            assert not (x["discipline"] in ("MSW", "AIDE") and (x["scored"] or {"skin", "medicines", "vital_signs"} & set(x["ask"]["sections"]) and x["discipline"] == "MSW"))
        other = next(x for x in todays(a) if x["b"]["staff_id"] != v["b"]["staff_id"]); assert d.p.get(f"/field/api/pack?visit={other['id']}").get_json().get("visits") in (None, [])
        d.add("arrive", other["id"]); d.sync(); assert d.last[d.out[0]["uid"]]["state"] == "refused"
    assert done == set(col), done

def test_how_long_charting_takes_is_kept_for_every_visit(a, morning):
    """HH-649. The device counts it, and the note carries it."""
    v, d = nurse_visit(a); e = d.text(v["id"], *GOOD["SN"]); d.add("arrive", v["id"], 0); d.out.append(d.out.pop()); u, n = d.note(v["id"], e); d.out[-1]["body"]["seconds"] = 240; s = d.sign(v["id"], u, n); d.out[-1]["body"]["seconds"] = 65; d.sync(); assert d.last[s]["state"] == "kept", d.last[s]
    x = rows(a, "select body b from record where source = 'note-version' and record_key = %s", u)[0]["b"]; assert x["from_device"]["seconds"] == 305 and x["from_device"]["device"]          # both parts, added once
    d.sync(again=True) if d.out else None; assert [field.seconds(dict(seconds=y)) for y in (60, 0, -5, 99999, "60", True, None, 1.5)] == [60] + [None] * 7
    app = os.path.join(os.path.dirname(field.__file__))
    for root, _, files in os.walk(app):
        for f in files:
            if f.endswith((".py", ".js", ".html", ".csv", ".css", ".json")):
                t = open(os.path.join(root, f), encoding="utf-8").read()
                for m in re.finditer(r"\b(?:22|twenty-two)[ -]minutes?\b|\b40 (?:minutes )?(?:down )?to 22\b", t): assert "Cody's estimate, not tested yet" in t[max(0, m.start() - 200):m.end() + 200], (f, t[m.start() - 40:m.end() + 40])

def test_a_day_replayed_in_any_order_ends_the_same(a, morning):
    """HH-435. Nine hours with no signal while the office changes the plan. The same day goes in twice, once in order and once shuffled, into two fresh copies of the agency."""
    from faith import settings, store; made = [f"r{os.getpid()}{x}" for x in "ab"]; env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1"); here = os.path.join(os.path.dirname(__file__), ".."); cli = lambda *w: subprocess.Popen([sys.executable, "-m", "faith.cli", *w], cwd=here, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        for p in [cli("create", m, "Replay", "../data/made-up-agency") for m in made]: assert p.wait() == 0, p.stderr.read()[-800:]
        ends, day = [], None
        for turn, m in enumerate(made):
            s = settings.load(m); boss = Person(s, "cody", s["founder_password"]); boss.post("/clock", day=DAY, time="07:45"); mine = {}
            for v in todays(s): mine.setdefault(v["b"]["staff_id"], []).append(v)
            staff = [i for i in sorted(mine) if any(x["b"]["visit_type"] == "NURSE" and x["b"]["role"] == "RN" for x in mine[i])][:3] + [i for i in sorted(mine) if any(x["b"]["visit_type"] == "THERAPY" and x["b"]["role"] == "PT" for x in mine[i])][:2]; devs = {i: Device(person(s, i), name=f"tablet-{i}") for i in staff}
            for i, d in devs.items():
                n = -70          # from 7:50, before the made-up agency's own nurse gets to any of them
                for x in d.pack["visits"]:
                    if not x["may_open"] or x["scored"] or x["discipline"] not in GOOD or x["arrived"]: continue
                    e = d.text(x["id"], *GOOD[x["discipline"]], m=n + 2); d.add("arrive", x["id"], n); u, q = d.note(x["id"], e[:3], m=n + 20); u, q = d.note(x["id"], e, base=u, m=n + 25); d.sign(x["id"], u, q, m=n + 30); d.add("leave", x["id"], n + 32); n += 3
            visits = sorted({e["visit"] for d in devs.values() for e in d.out}); assert len(visits) >= 12; boss.post("/clock", day=DAY, time="17:05")          # nine hours and more
            with db.connect(s, "owner") as c:
                c.execute("select set_config('faith.person', (select person_id from person where role = 'Orders clerk' order by 1 limit 1), false)")
                for vid in visits[::3]:          # and in between, the office wrote new orders for some of them
                    pid = store.get(c, "visits", vid)["patient_id"]; store.put(c, "orders", f"{vid}-O", dict(order_id=f"{vid}-O", patient_id=pid, kind="Change in the plan", written=DAY, says="Weigh every day. Call for a gain of 3 pounds in a day.", signed=None), pid, None, why="Changed while the clinician was out")
            todo = [(d, e) for d in devs.values() for e in d.out]; tries, why = 0, []
            if turn: random.Random(435).shuffle(todo)
            while todo:          # what came before its turn is told to wait, or refused with a reason. Either way it stays on the device and goes again
                tries += 1; assert tries < 12, why[:9]; again = []
                for i in range(0, len(todo), 40):          # a few at a time, everybody's mixed together
                    for d in devs.values():
                        d.out = [e for x, e in todo[i:i + 40] if x is d]; sent = list(d.out)
                        if sent: d.sync(); no = [e for e in sent if d.last[e["uid"]]["state"] in ("refused", "later")]; again += [(d, e) for e in no]; why += [(tries, e["kind"], e["visit"], d.last[e["uid"]].get("why")) for e in no] if tries > 9 else []
                todo = again
            assert turn or tries == 1; keep = {}; pids = [x["pid"] for x in rows(s, "select distinct patient_id pid from part where source = 'visit-entry'")]
            for r in rows(s, "select source, record_key k, patient_id pid, merged(body order by known_at, part_id) b from part where part_id not in (select part_id from set_aside) and source in ('visits', 'visit-entries', 'visit-entry', 'note-version', 'note-line', 'note-section', 'documents', 'orders') and patient_id = any(%s) group by 1, 2, 3", pids):
                keep[r["source"], r["k"]] = r["b"]
            ends.append(keep); assert all(keep["visits", i]["left"] and keep["visits", i]["note_signed"] for i in visits) and all(("orders", f"{i}-O") in keep for i in visits[::3])
        same = {k for k in ends[0] if ends[0][k] == ends[1].get(k)}; assert set(ends[0]) == set(ends[1]), sorted(set(ends[0]) ^ set(ends[1]))[:6]; assert not set(ends[0]) - same, [(k, ends[0][k], ends[1][k]) for k in sorted(set(ends[0]) - same)[:2]]
    finally:
        for p in [cli("drop", m) for m in made]: p.wait()
