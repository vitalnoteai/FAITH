"""Step 2 on the screen: the rule library (AD07), a clinician settling a close call (HH-656), and a person's own account (AC02 to AC05).
# parallel: 4
# last: one of these adds a 24-hour rule, and a rule can never be taken back out"""
import re
from datetime import date, datetime
import pytest
from faith import db, engine, store

def text(r): return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", r.get_data(as_text=True)))
RULE = "/admin/obligations/first-visit"
NEW = dict(starts="2026-06-01", amount="24", unit="hours", says="See the patient within 24 hours of the referral or the return home, or on the date the doctor ordered.", source="Agency policy, August 2026", where="Page 3", words="", why="The board asked for it")

def test_the_library_reads_like_the_design(cody, staff):
    p = cody.get("/admin/obligations"); t = text(p); assert p.status_code == 200
    for w in ("The rules FAITH goes by", "View source", "Change log", "Preview impact", "Version", "Where it comes from", "None approved yet", "Nobody qualified has approved this yet"): assert w in t, w
    t = text(cody.get("/admin/obligations?q=48+hours")); assert "First visit" in t
    t = text(cody.get("/admin/obligations?q=zebra")); assert "No rule has those words" in t
    assert "48 hours" in text(cody.get(RULE)) and cody.get("/admin/obligations/nothing-here").status_code == 404
    assert staff("RN").get("/admin/obligations").status_code == 403

def test_every_rule_opens_with_its_source(cody):
    from faith.areas.rules import slug
    from faith.rules import library
    ids = sorted({slug(r) for r in library.starting().items}); assert len(ids) == 125
    for i in ids:
        r = cody.get(f"/admin/obligations/{i}"); t = r.get_data(as_text=True); assert r.status_code == 200 and "Where it comes from" in t, i
        assert not re.search(r"\b[SDQ]\d{2,3}\b|registers/|>None<", t), i

def test_what_leans_on_a_rule_matches_a_count(cody, a):
    t = text(cody.get(RULE + "?view=impact")); engine.ensure(a)
    with db.connect(a, "owner") as c: n = c.execute("select count(*) n, count(distinct patient_id) p from worked_out where source='clock' and body->>'limit'='first-visit'").fetchone()
    assert f"{n['n']:,}" in t and f"{n['p']:,}" in t and "What leans on this rule" in t

def test_a_new_version_starts_on_its_day_and_never_reaches_back(a, cody, staff):
    """The old one ends the day before. Clocks that had already started keep it, and the ones after use the new one."""
    boss = staff("Administrator"); assert boss.get(RULE + "?view=new").status_code == 200
    for bad, says in ((dict(source=""), "Say where the new rule comes from"), (dict(starts="soon"), "isn't a day on the calendar"), (dict(amount="two"), "whole number"), (dict(why=""), "Say why it changed"), (dict(says=""), "Say what the rule is"), (dict(starts="2019-01-01"), "has to start after that")):
        r = boss.post(RULE + "/version", **{**NEW, **bad}); assert r.status_code == 400 and says in text(r).replace("&#39;", "'"), says
    said = "select count(*) n from log where what = 'The rule: First visit' and did = 'changed'"
    with db.connect(a, "owner") as c: before = c.execute(said).fetchone()["n"]
    boss.post(RULE + "/version", **NEW); t = text(boss.get(RULE + "?version=2")); assert "24 hours" in t and "Nobody qualified has approved this yet" in t
    with db.connect(a, "owner") as c:
        v = c.execute("select version, starts_on, ends_on, added_by, approved_by from library where kind='limit' and item_id='first-visit' order by version").fetchall()
        assert [x["ends_on"] for x in v] == [date(2026, 5, 31), None] and v[1]["added_by"] == boss.row["person_id"] and v[1]["approved_by"] is None
        assert c.execute(said).fetchone()["n"] == before + 1
    cody.post("/clock", day="2026-11-30", time="23:59"); engine.ensure(a); n = {24: 0, 48: 0}
    with db.connect(a, "owner") as c:
        for r in c.execute("select body from worked_out where source='clock' and body->>'limit'='first-visit'").fetchall():
            b = r["body"]
            if "the order names" in b["why"]: continue
            h = (datetime.fromisoformat(b["due"]) - datetime.fromisoformat(b["opened_at"])).total_seconds() / 3600
            if "T" in b["opened_at"]: n[int(h)] += 1; assert h == (24 if b["opened_at"] >= "2026-06-01" else 48), b["why"]
    print(n); assert n[24] and n[48]

def test_the_database_keeps_the_library_too(a, staff):
    nurse = staff("RN").row["person_id"]; import psycopg
    with db.as_person(a, nurse) as c:
        with pytest.raises(psycopg.errors.RaiseException, match="Only the founder"): c.execute("select add_rule('limit','first-visit','2027-01-01','x','{\"amount\":1}','x','','','x')")
    with db.connect(a, "owner") as c:
        with pytest.raises(psycopg.errors.RaiseException, match="never changes"): c.execute("update library set says = 'x' where item_id = 'resumption'")
    with db.as_person(a, nurse) as c:
        with pytest.raises(psycopg.errors.InsufficientPrivilege): c.execute("insert into library(kind, item_id, name, says, source) values ('limit','mine','x','x','x')")

# A close call, from the evening the patient comes home to the decision (HH-656)
def open_call(a, cody):
    """An evening in the made-up year when a patient has just come home on day 56 to 60 with nothing decided, and a nurse on that patient's team."""
    from faith.engine import windows as W; from faith.rules import library
    with db.connect(a, "owner") as c:
        for s in c.execute("select patient_id p, record_key k, body->>'to' home, last_known t from record where source = 'hospital-stays' and body->>'to' is not null order by record_key").fetchall():
            at = max(s["t"], datetime.fromisoformat(s["home"][:10] + "T23:00")); parts = c.execute("select known_at, source, record_key k, branch, body from part where patient_id = %s and known_at <= %s order by known_at, part_id", (s["p"], at)).fetchall(); p = engine.Patient(s["p"], at)
            for r in parts: p.add(r["source"], r["k"], r["branch"], r["known_at"], r["body"])
            b = dict(W.clocks(p, engine.Agency(at, library.starting()))).get(f"{s['p']}:resumption:{s['k']}")
            if not b or not b["confirm"] or b["pick"] != W.BOTH[0]: continue
            t = c.execute("select t.staff_id from care_team t join person p on p.person_id = t.staff_id where t.patient_id = %s and p.role = 'RN' and t.from_at <= %s limit 1", (s["p"], at)).fetchone()
            if t: cody.post("/clock", day=at.date().isoformat(), time=f"{at:%H:%M}"); return s["p"], s["k"], t["staff_id"]

def test_a_clinician_settles_a_close_call_and_can_change_it(a, cody, staff):
    pid, stay, nurse = open_call(a, cody); engine.ensure(a)
    def call():
        engine.ensure(a)
        with db.connect(a, "owner") as c: return next(r["body"] for r in store.worked(c, "clock", pid, f"{pid}:resumption:{stay}"))
    b = call(); assert b["confirm"] and b["pick"] == "One visit is both the resumption and the recertification" and len(b["choices"]) == 2
    with db.connect(a, "owner") as c: login = c.execute("select login from person where person_id = %s", (nurse,)).fetchone()["login"]
    from conftest import Person
    rn = Person(a, login, a["staff_password"]); page = rn.text(f"/patients/{pid}"); assert "Your call" in page and "What the rule points to" in page and page.count('type="radio"') >= 2
    name, key = re.search(r'name="name" value="([^"]+)"', page[page.index("/close-call"):])[1], "|".join(b["settles"])
    go = lambda who, choice: who.post(f"/patients/{pid}/close-call", call=key, name=name, choice=choice, why="Spoke with her this evening")
    assert "Pick one of the choices" in go(rn, "Something else").headers["Set-Cookie"].replace("%20", " ") and call()["confirm"]
    other = next(staff("RN", x) for x in ("North", "South", "East", "West") if staff("RN", x).row["branch"] != b.get("branch") and staff("RN", x).row["person_id"] != nurse and staff("RN", x).get(f"/patients/{pid}").status_code != 200)
    assert go(other, b["choices"][1]).status_code in (403, 404) and go(staff("Biller"), b["choices"][1]).status_code == 403 and call()["confirm"]
    assert go(rn, b["choices"][1]).status_code == 302 and (lambda x: (x["confirm"], x["pick"]) == (False, b["choices"][1]))(call())
    assert "Decided" in text(rn.get(f"/patients/{pid}")) and "Change the answer" in rn.text(f"/patients/{pid}")
    go(rn, b["choices"][0]); assert call()["pick"] == b["choices"][0]
    with db.connect(a, "owner") as c: assert c.execute("select count(*) n from log where what = 'Settled a close call' and patient_id = %s", (pid,)).fetchone()["n"] == 2 and store.get(c, "hospital-stays", stay)["confirmed"] == [b["choices"][1], b["choices"][0]]

# A person's own account
def test_a_sensitive_change_asks_for_the_password_again(a, staff):
    boss = staff("Administrator"); me = boss.row["person_id"]
    with db.connect(a, "owner") as c: c.execute("update session set verified_at = now() - interval '16 minutes' where person_id = %s", (me,))
    r = boss.get(RULE + "?view=new"); assert r.status_code == 302 and "/verify" in r.location
    r = boss.post("/admin/obligations/resumption/version", **dict(NEW, amount="1", unit="days", says="Within 1 day of coming home.")); assert "Verify it" in text(r) and 'name="held"' in r.get_data(as_text=True)          # what they typed waits
    with db.connect(a, "owner") as c: assert c.execute("select count(*) n from library where item_id='resumption'").fetchone()["n"] == 1
    assert boss.post("/verify", password="wrong", to="/").status_code == 401; r = boss.post("/verify", password=a["staff_password"], to=RULE); assert r.status_code == 303 and r.location.endswith(RULE)
    assert boss.get(RULE + "?view=new").status_code == 200
    r = boss.post("/verify", password=a["staff_password"], to="//evil.example"); assert r.location == "/"

def test_locking_hides_everything_until_the_password(a, staff):
    p = staff("Scheduler"); p.post("/lock", back="/patients"); r = p.get("/patients"); assert r.status_code == 302 and r.location.endswith("/session/recover") and p.post("/account/preferences", text="large").status_code == 403
    assert "Session paused" in text(p.get("/session/recover")); assert p.post("/unlock", password="no").status_code == 401 and p.get("/patients").status_code == 302
    r = p.post("/unlock", password=a["staff_password"]); assert r.location.endswith("/patients") and p.get("/patients").status_code == 200

def test_preferences_stay_with_the_person(a, staff):
    p = staff("Scheduler"); p.post("/account/preferences", text="large", changes="day", due="now", summary="no"); t = p.text("/account/preferences"); assert 'value="large" selected' in t and "Required alerts stay on" in t
    q = staff("Biller"); assert 'value="large" selected' not in q.text("/account/preferences")
    with db.as_person(a, q.row["person_id"]) as c: assert not c.execute("select 1 from preference where person_id = %s", (p.row["person_id"],)).fetchall()

def test_ending_another_sign_in(a, staff):
    old, now = staff("Scheduler"), staff("Scheduler"); page = now.text("/account/preferences"); ids = re.findall(r'name="session" value="([^"]+)"', page); assert ids
    for i in ids: now.post("/account/sessions/end", session=i)
    assert old.get("/patients").status_code == 302 and now.get("/patients").status_code == 200

def test_a_scheduler_only_joins_people_to_her_own_branch(a, staff):
    import psycopg
    me = staff("Scheduler", "North").row
    with db.connect(a, "owner") as c: w = {b: c.execute("select patient_id p from part where source='patients' and branch=%s limit 1", (b,)).fetchone()["p"] for b in ("North", "West")}
    with db.as_person(a, me["person_id"]) as c: c.execute("select join_team(%s, %s)", (me["person_id"], w["North"]))
    with db.as_person(a, me["person_id"]) as c:
        with pytest.raises(psycopg.errors.RaiseException, match="for this branch"): c.execute("select join_team(%s, %s)", (me["person_id"], w["West"]))

def test_a_question_for_the_agency_is_asked_once(a, cody):
    """One missing policy leaves hundreds of dates open. The home screen asks it once, with a count, and no list repeats it for each patient."""
    from faith import people
    from faith.engine.windows import ASKS
    engine.ensure(a); page = cody.get("/"); t = text(page).replace("&#39;", "'"); assert page.status_code == 200
    with db.connect(a, "owner") as c:
        rows = c.execute("select patient_id p, body->>'asks' q, body->>'name' n from worked_out where source='clock' and body->>'asks' is not null").fetchall(); live = {r["id"] for r in people.roster(c) if r["status"] in people.HERE}
    waiting = {q: {r["p"] for r in rows if r["q"] == q and r["p"] in live} for q in {r["q"] for r in rows}}; waiting = {q: p for q, p in waiting.items() if p}; assert waiting and set(waiting) <= set(ASKS.values())
    for q, p in waiting.items(): assert t.count(q) == 1 and f"{len(p)} patient" in t, q
    assert f"{len(waiting)} question{'' if len(waiting) == 1 else 's'} for the agency" in t
    for n in {r["n"] for r in rows if r["q"] in (ASKS["oversight"], ASKS["photo"])}: assert n not in t.split("Questions for the agency")[0], n

def test_the_chart_says_which_day_a_need_was_last_shown(cody):
    t = text(cody.get("/patients/MU-0001")); assert "Shown MU-" not in t and re.search(r"Shown (May|Jun) \d", t)
