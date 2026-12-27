"""Running the agency: people and their licenses, sign-ins, who may see what, setup, protections and the connections (AD01 to AD06, AC06, IN07 and three pages nobody drew).
Requirements HH-310, HH-483, HH-484, HH-664, HH-671, HH-722.
# last: people start, move and leave, and licenses and settings change, so nothing else should run on this agency beside it"""
import json, os, re, sys
from datetime import date, datetime, timedelta
from urllib.parse import unquote
import psycopg, pytest
sys.path.insert(0, os.path.dirname(__file__))
from conftest import Person
from device import Device
from faith import access, cover, db, engine, line, phones, store, web, words
from faith.areas import admin, connections as con

HERE, NOW = os.path.dirname(__file__), "2026-06-16T10:30"; TODAY = NOW[:10]; LOOK = admin.LOOKED[0]
CHART, REAL = "MU-0041:MU-0042", ("RN", "LPN", "PT", "PTA", "OT", "COTA", "ST", "MSW", "AIDE")
def rows(a, sql, *v):
    with db.connect(a, "owner") as c: r = c.execute(sql, v or None); return r.fetchall() if r.description else None
def now(a, sql, *v):
    """The same, as of the agency's own clock. The owner sees next month too."""
    with line.as_line(a) as c: return c.execute(sql, v or None).fetchall()
def as_(a, who, sql, *v, typed=None):
    with db.as_person(a, who, typed or who) as c: return c.execute(sql, v or None).fetchall()
def put(a, who, source, key, body, branch=None, patient=None, typed=None):
    with db.as_person(a, who, typed or who) as c: return store.put(c, source, key, body, patient, branch, why="A test")
def get(a, source, key):
    with line.as_line(a) as c: return store.get(c, source, key)
def one(a, role, branch=None, skip=0): return rows(a, "select person_id p from person where role = %s and active and kind = 'person' and (%s::text is null or branch = %s) order by person_id offset %s limit 1", role, branch, branch, skip)[0]["p"]
def person(a, who, pw=None): x = rows(a, "select login, name from person where person_id = %s", who)[0]; p = Person(a, x["login"], pw or a["founder_password" if who == "CODY" else "staff_password"]); p.id, p.name = who, x["name"]; return p
def told(p, u, **f): r = p.post(u, **f); x = re.search(r"faith_said=([^;]*)", " ".join(r.headers.getlist("Set-Cookie"))); return r.status_code, unquote(x[1]) if x else ""
def main(p, u): r = p.get(u); t = r.get_data(as_text=True); assert r.status_code == 200, (u, r.status_code); return t.split("<main", 1)[-1].replace("&#39;", "'")
def words_in(t): return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style|svg)[\s\S]*?</\1>", "", t)))
def license_of(a, who): return now(a, "select record_key k, body->>'expires' e, body->>'credential' w from record where source = 'credentials' and body->>'staff_id' = %s and body->>'credential' = license_for((select role from person where person_id = %s))", who, who)[0]
def lapsed(a, day=TODAY): return {r["staff_id"]: r["expires"] for r in rows(a, "select * from lapsed(%s)", day)}

@pytest.fixture(scope="module", autouse=True)
def put_back(a):
    top = rows(a, "select max(batch_id) b from batch")[0]["b"]; was = rows(a, "select now_at from agency_clock")[0]["now_at"]; folk = rows(a, "select person_id, role, branch, active, password_hash, first_until from person"); rows(a, "update agency_clock set now_at = %s", NOW); engine.ensure(a); yield
    for r in folk: rows(a, "update person set role = %s, branch = %s, active = %s, password_hash = %s, first_until = %s where person_id = %s and (role, branch, active, password_hash) is distinct from (%s, %s, %s, %s)", *[r[x] for x in ("role", "branch", "active", "password_hash", "first_until", "person_id", "role", "branch", "active", "password_hash")])
    new = [r["person_id"] for r in rows(a, "select person_id from person") if r["person_id"] not in {x["person_id"] for x in folk}]; rows(a, "delete from session where person_id = any(%s)", new)
    rows(a, "delete from part where batch_id > %s", top); rows(a, "delete from batch where batch_id > %s and typed_by = any(%s)", top, new); rows(a, "update person set active = false, first_until = null where person_id = any(%s)", new)
    rows(a, "update practice set body = '{}'"); rows(a, "delete from outside"); rows(a, "update agency_clock set now_at = %s, chart_stopped = null", was); rows(a, "update worked_state set version = 'none'"); engine._kept.clear()
@pytest.fixture(scope="module")
def hr(a): return person(a, one(a, "Human resources lead"))
@pytest.fixture(scope="module")
def boss(a): return person(a, one(a, "Administrator"))
@pytest.fixture(scope="module")
def systems(a): return person(a, one(a, "Information systems lead"))
N = iter(range(int(datetime.now().timestamp()), 10 ** 12))          # new each run, so an agency can be tried twice
def start(p, role="RN", branch="North", **f):
    """Starts somebody on the page, and gives back (their number, their first password). The password shows on that one page and nowhere after."""
    n = next(N); r = p.post("/admin/people/start", **{**dict(first="Wren", last=f"Applegarth{n}", role=role, branch=branch, number=f"MADEUP-{n}", expires="2028-05-01", looked=LOOK, once=f"once-{n}"), **f}); m = re.search(r'class="firstword">([^<]+)<', r.get_data(as_text=True))
    x = rows(p.s, "select person_id p from person where name = %s", f"Wren Applegarth{n}"); return (x[0]["p"] if x else None), m and m[1], r

# ---- Licenses. Somebody whose job it is writes the new one down, and everything follows the same minute

def test_the_license_each_job_takes_is_one_list(a):
    """words.LICENSE is what people read, and license_for() is what the database refuses by. They can't come apart."""
    got = {r["role"]: r["x"] for r in rows(a, "select role, license_for(role) x from (select distinct role from access_rule) y")}
    assert {r: x for r, x in got.items() if x} == words.LICENSE and set(words.LICENSE) == set(REAL)

def test_a_renewal_reaches_scheduling_the_phone_and_the_offer_at_once(a, hr):
    who = next(r["p"] for r in now(a, "select p.person_id p from person p join lapsed(%s) l on l.staff_id = p.person_id where role = 'RN' and branch = 'North' and exists (select 1 from record v where v.source = 'visits' and v.body->>'staff_id' = p.person_id and v.body->>'date' = %s) order by 1", TODAY, TODAY)); lic = license_of(a, who); name = rows(a, "select name from person where person_id = %s", who)[0]["name"]; first = name.split()[0]; tomorrow = "2026-06-18"
    pt = now(a, "select patient_id p from record where source = 'visits' and branch = 'North' and body->>'status' = 'scheduled' and body->>'discipline' = 'RN' and body->>'date' > %s and body->>'staff_id' <> %s limit 1", TODAY, who); pt = pt[0]["p"] if pt else now(a, "select patient_id p from record where source = 'patients' and branch = 'North' limit 1")[0]["p"]
    def able():
        with line.as_line(a) as c: return next(p for p in cover.Day(c, tomorrow).able(dict(patient=pt, branch="North", role="RN", visit_type="NURSE", start=f"{tomorrow}T17:00", end=f"{tomorrow}T17:30")) if p["id"] == who)["result"][0]
    def offer(key): return rows(a, "select take_offer(%s) w", key)
    nurse = person(a, who); pack = Device(nurse).pack
    assert able() == "License ended" and pack["license"] == dict(what=words.low(lic["w"]), ends=lic["e"]) and "can't be sent on a visit" in main(hr, f"/admin/people/{who}") and first in words_in(main(hr, "/admin/people?only=work"))
    put(a, one(a, "Scheduler", "North"), "visit-offer", "OFR-A1", dict(to=who, day=tomorrow, patient=pt, visit_type="NURSE", discipline="RN", state="offered", expires="2026-06-17T10:00", at=f"{TODAY}T10:00", sent_by=one(a, "Scheduler", "South"), start=f"{tomorrow}T17:00", end=f"{tomorrow}T17:30", gap="test", slot="test", branch="North"), "North", pt)
    with db.as_person(a, who, who) as c: assert c.execute("select take_offer('OFR-A1') w").fetchone()["w"] == "license"
    code, says = told(hr, f"/admin/people/{who}/card", card=lic["k"], found="good", expires="2028-03-08", number="MADEUP-NEW", looked=LOOK); assert code == 302 and says == f"Written down. {first} can be sent on visits through Mar 8, 2028."
    b = get(a, "credentials", lic["k"]); assert (b["expires"], b["looked_at"], b["checked_by"]["by"], b["last_checked"], b["number"]) == ("2028-03-08", LOOK, hr.id, TODAY, "MADEUP-NEW")
    assert able() != "License ended" and Device(nurse).pack["license"] is None and who not in lapsed(a) and "can't be sent on a visit" not in main(hr, f"/admin/people/{who}")
    with db.as_person(a, who, who) as c: assert c.execute("select take_offer('OFR-A1') w").fetchone()["w"] is None
    t = words_in(main(hr, f"/admin/people/{who}?card={lic['k']}")); assert f"ends {words.short_day(lic['e'])}" in t and "ends Mar 8" in t and LOOK in t          # the one before stays on file

def test_dana_can_go_on_july_21_once_somebody_writes_it_down(a, hr):
    """The one this step was asked for: her license ends July 20."""
    lic = license_of(a, "EMP-001"); assert lic["e"] == "2026-07-20" and "EMP-001" in lapsed(a, "2026-07-21") and "EMP-001" not in lapsed(a, "2026-07-20")
    assert told(hr, "/admin/people/EMP-001/card", card=lic["k"], found="good", expires="2028-07-20", number="MADEUP-D", looked=LOOK)[1].startswith("Written down.") and "EMP-001" not in lapsed(a, "2026-07-21") and "EMP-001" in lapsed(a, "2028-07-21")

def test_nobody_writes_down_their_own_license(a, hr):
    """Not on the page, not in the database, and not by signing in as somebody else first."""
    who = one(a, "RN", "North"); lic = license_of(a, who); f = dict(card=lic["k"], found="good", expires="2029-01-01", number="X", looked=LOOK); n = person(a, who)
    assert n.post(f"/admin/people/{who}/card", **f).status_code == 403
    for me, typed in ((hr.id, hr.id), ("CODY", hr.id), (one(a, "Administrator"), hr.id)):
        with pytest.raises(psycopg.errors.InsufficientPrivilege): put(a, me, "credentials", None, dict(staff_id=hr.id, credential="CPR card", number="1", expires="2029-01-01"), typed=typed)
    code, says = told(hr, f"/admin/people/{hr.id}/card", kind="CPR card", expires="2029-01-01", number="1", looked=LOOK); assert "Somebody else has to" in says
    for role in ("RN", "Scheduler", "Patient care manager", "Branch manager", "Information systems lead", "Biller"):
        with pytest.raises(psycopg.errors.InsufficientPrivilege): put(a, one(a, role), "credentials", lic["k"], dict(staff_id=who, expires="2029-01-01"))

@pytest.mark.parametrize("f,why", [(dict(looked=""), "Say what you looked at"), (dict(expires="2026-06-15"), "That day has passed"), (dict(expires="2026-07-20"), "already ends"), (dict(expires="2040-01-01"), "more than 10 years away"), (dict(expires="soon"), "have to be there"), (dict(number=""), "have to be there"), (dict(found="ended", expires="2026-06-20"), "still good")])
def test_a_slip_of_the_finger_saves_nothing(a, hr, f, why):
    who = one(a, "PT", "North"); k = license_of(a, who); put(a, hr.id, "credentials", k["k"], dict(expires="2026-07-20"), "North"); n = rows(a, "select count(*) n from part where source = 'credentials'")[0]["n"]
    assert why in told(hr, f"/admin/people/{who}/card", **{**dict(card=k["k"], found="good", expires="2028-01-01", number="M-1", looked=LOOK), **f})[1] and rows(a, "select count(*) n from part where source = 'credentials'")[0]["n"] == n

def test_a_license_taken_away_early_stops_visits_that_minute(a, hr):
    who = one(a, "OT", "East"); k = license_of(a, who); told(hr, f"/admin/people/{who}/card", card=k["k"], found="good", expires="2028-01-01", number="M", looked=LOOK); assert who not in lapsed(a)
    assert "can't be sent" in told(hr, f"/admin/people/{who}/card", card=k["k"], found="ended", expires="2026-06-15", number="M", looked=LOOK)[1] and lapsed(a)[who] == "2026-06-15" and get(a, "credentials", k["k"])["result"] == "Ended early"

def test_the_people_page_adds_up(a, hr):
    """Every number opens to its own rows, and there are as many rows as it says."""
    t = words_in(main(hr, "/admin/people")); say = lambda w: int(re.search(rf"{w} (\d+)", t)[1])
    def n(u): return len(re.findall(r"<tr", main(hr, u).split("<tbody>")[1].split("</tbody>")[0]))
    folk = rows(a, "select count(*) n from person where active and kind = 'person' and person_id <> 'CODY'")[0]["n"]
    assert say("Work here") == folk and say("Can't be sent") == len(lapsed(a)) == n("/admin/people?only=work") and say("Cards ended") == n("/admin/people?only=ended") and say("End in 30 days") == n("/admin/people?only=soon") and n("/admin/people") == say("Cards ended") + say("End in 30 days")

# ---- Starting. A first password shows once, opens one page, and is gone when they pick their own

def test_somebody_starts(a, hr):
    who, pw, r = start(hr); x = rows(a, "select * from person where person_id = %s", who)[0]
    assert re.fullmatch(r"([a-z2-9]{4}-){3}[a-z2-9]{4}", pw) and x["role"] == "RN" and x["branch"] == "North" and timedelta(days=6, hours=23) < x["first_until"] - rows(a, "select now() n")[0]["n"] <= timedelta(days=7) and pw not in x["password_hash"]
    assert get(a, "staff", who)["hired"] == TODAY and license_of(a, who)["e"] == "2028-05-01" and who not in lapsed(a)
    for u in (f"/admin/people/{who}", "/admin/people?show=all", "/admin/people"): assert pw not in main(hr, u)          # it shows once
    everything = " ".join(str(r) for t in ("log", "part", "person", "batch") for r in rows(a, f"select * from {t} where {'known_at' if t == 'part' else 'person_id' if t == 'person' else 'at' if t == 'log' else 'added_at'}::text <> '' order by 1 desc limit 400")); assert pw not in everything
    again = hr.post("/admin/people/start", first="Wren", last="Again", role="RN", branch="North", number="1", expires="2028-05-01", looked=LOOK, once=get(a, "staff", who)["once"]); assert again.status_code == 302 and not rows(a, "select 1 from person where name = 'Wren Again'")          # pressed twice, one person

def test_a_first_password_opens_one_page(a, hr):
    who, pw, _ = start(hr); p = person(a, who, pw); can = lambda: as_(a, one(a, "Administrator"), "select would(%s, 'visits', null, false) y", who)[0]["y"]; assert can() == "off"          # AD02 says so too
    for u in ("/", "/workspace", "/patients", "/field/api/pack", "/admin/people", "/more"): r = p.get(u); assert r.status_code == 302 and r.headers["Location"].endswith("/first-password"), u
    p.csrf = re.search(r'name="csrf" value="([^"]+)"', p.text("/first-password"))[1]; ok = "three quiet herons"
    for x, y, why in ((pw, pw, "the first password"), ("short", "short", "at least 12"), (f"{who.lower()}-long-one", f"{who.lower()}-long-one", "your sign-in name"), ("a long made up one", "a long made up two", "don't match")): r = p.post("/first-password", password=x, again=y); assert r.status_code == 400 and why in r.get_data(as_text=True).replace("&#39;", "'"), why
    assert p.post("/first-password", password=ok, again=ok).status_code == 302 and p.get("/more").status_code == 200 and p.get("/first-password").status_code == 302 and rows(a, "select first_until f from person where person_id = %s", who)[0]["f"] is None and can() == "mine"
    assert person(a, who, pw).r.status_code == 401 and person(a, who, ok).r.status_code == 302          # the one the office saw is dead
    assert as_(a, who, "select count(*) n from record where source = 'agency-setting'")[0]["n"] == 0
    with db.as_person(a, who, who) as c: c.execute("select my_password('x')")          # without a first password there's nothing this can change
    assert person(a, who, ok).r.status_code == 302

def test_a_first_password_runs_out(a, hr):
    who, pw, _ = start(hr); rows(a, "update person set first_until = now() - interval '1 minute' where person_id = %s", who); assert person(a, who, pw).r.status_code == 401
    assert "ran out" in main(hr, f"/admin/people/{who}"); r = hr.post(f"/admin/people/{who}/password"); new = re.search(r'class="firstword">([^<]+)<', r.get_data(as_text=True))[1]; assert new != pw and person(a, who, new).r.status_code == 302

@pytest.mark.parametrize("f,why", [(dict(first=""), "name and their job"), (dict(role="Founder"), "name and their job"), (dict(branch="Nowhere"), "works in one branch"), (dict(number=""), "on file first"), (dict(looked=""), "on file first"), (dict(expires="2026-06-15"), "can't be right"), (dict(expires="2050-01-01"), "can't be right"), (dict(role="Quality lead"), "")])
def test_starting_needs_all_of_it(a, hr, f, why):
    n = rows(a, "select count(*) n from person")[0]["n"]; who, pw, r = start(hr, **f); x = re.search(r"faith_said=([^;]*)", " ".join(r.headers.getlist("Set-Cookie"))); assert pw is None and (why in unquote(x[1]) if x else r.status_code == 403) and rows(a, "select count(*) n from person")[0]["n"] == n

# ---- Who may do it. Nobody hands out more than they have

def test_who_may_hand_out_which_job(a):
    # Compliance and quality open private cases and the administrator doesn't, so only the founder hands those two out
    jobs = [r for r in access.RULES if r not in ("Founder", "Part of FAITH")]; leads = {"Administrator", "Director of nursing", "Quality lead", "Compliance lead", "Privacy officer", "Finance lead", "Billing lead", "Human resources lead", "Information systems lead"}
    for role in jobs + ["Founder"]:
        who = "CODY" if role == "Founder" else (rows(a, "select person_id p from person where role = %s and active limit 1", role) or [{"p": None}])[0]["p"]
        if not who: continue
        can = {r for r in jobs + ["Founder", "Part of FAITH"] if as_(a, who, "select may_give(%s) y", r)[0]["y"]}
        if role in ("Administrator", "Human resources lead"): assert can == {r for r in jobs if role.lower().replace(" lead", "") in admin.who_can(r).split(", because")[0].lower()}, role          # the page names the ones who can
        assert can == (set(jobs) if role == "Founder" else set(jobs) - {"Administrator", "Compliance lead", "Quality lead"} if role == "Administrator" else set(jobs) - leads if role == "Human resources lead" else set()), role
    for who in (one(a, "Information systems lead"), one(a, "Branch manager"), one(a, "RN")):
        with pytest.raises(psycopg.errors.RaiseException): as_(a, who, "select start_person('X', 'RN', 'North', 'h')")
    with pytest.raises(psycopg.errors.InsufficientPrivilege): as_(a, one(a, "Administrator"), "update person set role = 'Founder'")

# ---- Changing jobs, and leaving. What they see changes that minute, and nothing they had moves

def test_a_new_job_changes_what_they_see_that_minute(a, hr):
    """AD02's own test, the way FAITH has it: a sign-in that's already open loses what the old job had, with nothing left queued or kept."""
    who, pw, _ = start(hr, "Patient care manager"); ok = "three quiet herons"; p = person(a, who, pw); p.csrf = re.search(r'name="csrf" value="([^"]+)"', p.text("/first-password"))[1]; p.post("/first-password", password=ok, again=ok)
    sees = lambda: {r["source"] for r in as_(a, who, "select distinct source from record")}; branches = lambda: {r["branch"] for r in as_(a, who, "select distinct branch from record where source = 'patients'")}
    pt = now(a, "select patient_id p from record where source = 'patients' and branch = 'North' order by 1 limit 1")[0]["p"]; assert "medicines" in sees() and p.get(f"/patients/{pt}").status_code == 200 and branches() == {"North"}
    code, says = told(hr, f"/admin/people/{who}/job", role="Scheduler", branch="South"); assert says.startswith("Saved. Wren sees what that job sees") and "medicines" not in sees() and branches() == {"South"}
    assert p.get(f"/patients/{pt}").status_code in (403, 404)          # the same open sign-in
    m = get(a, "staff", who)["moves"]; assert [x["did"] for x in m] == ["Started", "Changed"] and m[1]["was"] == dict(role="Patient care manager", branch="North") and m[1]["by"] == hr.id
    for f, why in ((dict(role="PT", branch="South"), "physical therapist license"), (dict(role="Scheduler", branch="South"), "what they do now"), (dict(role="Quality lead", branch="All"), "can't move somebody"), (dict(role="Biller", branch=""), "") ): c, s = told(hr, f"/admin/people/{who}/job", **f); assert why in s
    assert "for yourself" in told(hr, f"/admin/people/{hr.id}/job", role="Scheduler", branch="South")[1]

def test_a_patient_list_follows_the_branch(a, hr):
    """Whoever moves branch reads the new one. Their own license goes with them, so the manager they have now can see it."""
    who, _, _ = start(hr, "PT", "East"); told(hr, f"/admin/people/{who}/job", role="PT", branch="West"); lic = license_of(a, who); pcm = one(a, "Patient care manager", "West"); old = one(a, "Patient care manager", "East")
    see = lambda m: as_(a, m, "select body->>'expires' e, count(*) over () n from record where source = 'credentials' and record_key = %s", lic["k"]); assert access.RULES["Patient care manager"].get("credentials") != "branch" or see(pcm) and see(pcm)[0]["e"] == lic["e"]
    assert rows(a, "select branch from person where person_id = %s", who)[0]["branch"] == "West" and who not in lapsed(a)

def test_somebody_leaves_and_nothing_moves_by_itself(a, hr):
    who = now(a, "select body->>'staff_id' s from record where source = 'visits' and branch = 'South' and body->>'role' = 'RN' and body->>'status' = 'scheduled' and body->>'date' >= %s and body->>'staff_id' in (select person_id from person where role = 'RN' and branch = 'South') group by 1 order by count(*) desc, 1 limit 1", TODAY)[0]["s"]
    p = person(a, who); mine = lambda: {(r["k"], r["s"]) for r in now(a, "select record_key k, body->>'staff_id' s from record where source = 'visits' and body->>'staff_id' = %s and body->>'status' = 'scheduled' and body->>'date' >= %s", who, TODAY)}; had = mine(); still = as_(a, hr.id, "select * from still_has(%s)", who); assert {r["kind"] for r in still} >= {"visit"} and sum(r["kind"] == "visit" for r in still) == len(had)
    code, says = told(hr, f"/admin/people/{who}/leave"); first = p.name.split()[0]; assert says.startswith(f"{first}'s sign-in is off. {len(still)} things still need somebody")
    assert p.get("/more").status_code == 302 and person(a, who).r.status_code == 401 and mine() == had and get(a, "staff", who)["left_on"] == TODAY          # off everywhere, and every visit is where it was
    t = words_in(main(hr, f"/admin/people/{who}")); assert "Nothing here moves by itself" in t and f"Visits ahead: {len(had)}" in t and f"{len(still)} things" in t
    tell = now(a, "select body->'to'->>'person' p, body->>'words' w from record where record_key like %s", f"LEFT-{who}-%"); sch = one(a, "Scheduler", "South"); assert any(r["p"] == sch and f"{len(had)} visits still have {first}'s name" in r["w"] for r in tell)
    engine.ensure(a); sch = person(a, sch); far = max(now(a, "select max(body->>'date') d from record where source = 'visits' and record_key = any(%s)", [k for k, _ in had])[0]["d"], TODAY); soon = min(now(a, "select min(body->>'date') d from record where source = 'visits' and record_key = any(%s)", [k for k, _ in had])[0]["d"], far)
    assert "doesn't work here now" in main(sch, f"/operations/schedule?day={soon}")          # the board still shows their visits, in red
    with line.as_line(a) as c: d_ = cover.Day(c, soon); assert who not in {x["id"] for x in d_.folk} and who in d_.left
    assert "On." in told(hr, f"/admin/people/{who}/on")[1] and person(a, who).r.status_code == 302 and get(a, "staff", who).get("left_on") is None and [m["did"] for m in get(a, "staff", who)["moves"]][-2:] == ["Left", "Came back"]

def test_an_offer_to_somebody_who_left_cant_be_taken(a, hr):
    who, _, _ = start(hr, "LPN", "South"); pt = now(a, "select patient_id p from record where source = 'patients' and branch = 'South' limit 1")[0]["p"]
    put(a, one(a, "Scheduler", "South"), "visit-offer", "OFR-A2", dict(to=who, day="2026-06-18", patient=pt, visit_type="NURSE", discipline="RN", state="offered", expires="2026-06-17T10:00", at=f"{TODAY}T10:00", sent_by=one(a, "Scheduler", "South"), gap="test", slot="test", branch="South"), "South", pt); told(hr, f"/admin/people/{who}/leave")
    with db.connect(a, "owner") as c: c.execute("select set_config('faith.person', %s, true)", (who,)); assert c.execute("select take_offer('OFR-A2') w").fetchone()["w"] in ("left", "not yours")

# ---- Sign-ins

def test_a_lost_phone(a, hr, systems, boss):
    """The information systems lead can turn one off, at once and everywhere. Turning it back on takes somebody who could give them the job."""
    who = one(a, "RN", "West"); x, y = person(a, who), person(a, who); assert "Signed out of 2 places" in told(systems, f"/admin/people/{who}/off")[1] and x.get("/more").status_code == y.get("/more").status_code == 302 and person(a, who).r.status_code == 401
    assert systems.post(f"/admin/people/{who}/on").status_code == 403 and person(a, who).r.status_code == 401 and told(hr, f"/admin/people/{who}/on")[1].startswith("On.") and person(a, who).r.status_code == 302
    for p, who in ((systems, boss.id), (hr, boss.id), (hr, hr.id), (boss, boss.id), (systems, systems.id)): c, s = told(p, f"/admin/people/{who}/off"); assert "Nothing was changed" in s and rows(a, "select active from person where person_id = %s", who)[0]["active"], (p.id, who)
    assert hr.post("/admin/people/CODY/off").status_code == 404 and rows(a, "select active from person where person_id = 'CODY'")[0]["active"]

def test_a_password_in_use_never_shows(a, hr, systems):
    who = one(a, "Biller"); h = rows(a, "select password_hash h from person where person_id = %s", who)[0]["h"]; t = main(hr, f"/admin/people/{who}"); assert h not in t and a["staff_password"] not in t and "firstword" not in t
    p = person(a, who); r = hr.post(f"/admin/people/{who}/password"); new = re.search(r'class="firstword">([^<]+)<', r.get_data(as_text=True))[1]; assert p.get("/more").status_code == 302 and person(a, who).r.status_code == 401 and new not in main(hr, f"/admin/people/{who}")
    assert systems.post(f"/admin/people/{who}/password").status_code == 403 and hr.post(f"/admin/people/{hr.id}/password").status_code == 302 and "firstword" not in hr.post(f"/admin/people/{hr.id}/password").get_data(as_text=True)
    rows(a, "update person set password_hash = %s, first_until = null where person_id = %s", h, who)

# ---- AD01. A branch's setup, and who the patient line goes to

def test_saving_a_branch_opens_nothing_to_anybody(a, boss):
    """The design's own test: change a branch's setup, and what each person can read is the same as before."""
    one_each = [r["p"] for r in rows(a, "select min(person_id) p from person where active and kind = 'person' group by role, branch")]; sees = lambda: {p: tuple((r["source"], r["n"]) for r in as_(a, p, "select source, count(*) n from record where source <> 'agency-setting' group by 1 order by 1")) for p in one_each[::3]}; rules = lambda: rows(a, "select md5(string_agg(x::text, '' order by x::text)) m from (select * from access_rule union all select * from write_rule) x")
    was, r = sees(), rules(); t = main(boss, "/admin/organization?branch=North&view=review&site=north%2001&zone=America/Chicago"); assert "NORTH01" in t and "Central time" in t and rows(a, "select count(*) n from part where source = 'agency-setting'")[0]["n"] == 0          # looking saves nothing
    assert told(boss, "/admin/organization/save", branch="North", site="north 01", zone="America/Chicago")[1].startswith("Saved.") and get(a, "agency-setting", "branch:North")["site"] == "NORTH01" and sees() == was and rules() == r
    assert "Another branch has that" in told(boss, "/admin/organization/save", branch="South", site="NORTH01", zone="America/Chicago")[1] and "needs a site code" in told(boss, "/admin/organization/save", branch="South", site="S1", zone="Mars/Base")[1] and not get(a, "agency-setting", "branch:South")
    assert "NORTH01" in main(boss, "/admin/organization?branch=North&view=history") and "Central time" in main(boss, "/admin/organization?view=map")

def test_the_line_goes_to_whoever_was_picked(a, boss):
    """A missing backup, or the same person twice, saves nothing, and the last good list stands."""
    who = lambda at: line_to(a, "North", at); a1, a2 = one(a, "Patient care manager", "North"), one(a, "Branch manager", "North"); n1, n2 = one(a, "Director of nursing"), one(a, "Administrator"); f = {"branch": "North", "day-first": a2, "day-backup": a1, "top-first": n2, "top-backup": n1}
    assert who("2026-06-16T10:30")["nurse"] == a1; assert "Saved." in told(boss, "/admin/organization/chain", **f)[1]; r = who("2026-06-16T10:30"); assert (r["nurse"], r["backup"], r["top"]) == (a2, a1, n2)
    for bad, why in (({"day-backup": ""}, "needs a first person and a backup"), ({"day-backup": a2}, "the same person twice"), ({"day-first": one(a, "RN", "North")}, "does another job now")): assert why in told(boss, "/admin/organization/chain", **{**f, **bad})[1] and who("2026-06-16T10:30")["nurse"] == a2, why
    rows(a, "update person set active = false where person_id = %s", a2)
    try: assert who("2026-06-16T10:30")["nurse"] == a1 and "Has left. Pick somebody else" in main(boss, "/admin/organization?branch=North")          # somebody who left never gets the line
    finally: rows(a, "update person set active = true where person_id = %s", a2)
def line_to(a, b, at):
    with line.as_line(a) as c: return line.covered(c, b, datetime.fromisoformat(at))["route"]

# ---- AD02. The matrix is the database's own answer

def test_what_the_page_says_is_what_the_database_does(a):
    """would() against the real thing: every job, every kind of record on the page, a patient of theirs and one that isn't."""
    seen = 0; boss_ = one(a, "Administrator"); near, far = (now(a, "select patient_id p from record where source = 'patients' and branch = %s order by 1 limit 1", b)[0]["p"] for b in ("North", "East"))
    kinds_ = [s for _, s, _ in admin.THINGS if s in ("patients", "visits", "documents", "orders", "authorizations", "claims", "conversation")]
    for r in rows(a, "select min(person_id) p, role from person where active and kind = 'person' and first_until is null and person_id <> 'CODY' and (branch = 'North' or branch is null or branch = 'All') group by role"):
        theirs = rows(a, "select patient_id p from care_team where staff_id = %s limit 1", r["p"])
        for pt in {near, far, *(x["p"] for x in theirs)}:
            with db.as_person(a, r["p"], r["p"]) as c: real = {x["source"] for x in c.execute("select distinct source from record where patient_id = %s and source = any(%s)", (pt, kinds_)).fetchall()}
            has = {x["source"] for x in now(a, "select distinct source from record where patient_id = %s and source = any(%s)", pt, kinds_)}
            for s in has: says = as_(a, boss_, "select would(%s, %s, %s, false) y", r["p"], s, pt)[0]["y"]; seen += 1; assert (says in ("all", "branch", "mine")) == (s in real), (r["role"], s, pt, says)
    assert seen > 300

def test_who_may_write_each_of_these_is_a_short_list(a):
    """The database's own list, and it's the one in access.py. Anybody added to it has to be added here on purpose."""
    want = {"credentials": "Administrator, Human resources lead", "staff": "Administrator, Human resources lead", "agency-setting": "Administrator", "translation": "Information systems lead", "effect-check": "Administrator, Information systems lead",
        "match": "Compliance lead, Director of nursing, Information systems lead, Privacy officer", "looked-at": "Administrator, Compliance lead, Director of nursing, Information systems lead, Privacy officer, Quality lead", "protection": "Compliance lead, Privacy officer, Quality lead"}
    for s, l in want.items():
        got = {x["role"] for x in rows(a, "select role from write_rule where source = %s", s)} - {"Founder", "Part of FAITH"}; assert ", ".join(sorted(got)) == l, s; assert got == {x for x in access.WRITES if s in access.WRITES[x]} - {"Founder", "Part of FAITH"}, s

def test_the_page_never_claims_more_than_a_real_save(a):
    """The same for writing: what would() allows goes in, and what it doesn't is refused."""
    boss_ = one(a, "Administrator"); pt = now(a, "select patient_id p from record where source = 'patients' and branch = 'North' order by 1 limit 1")[0]["p"]; tried = 0
    for r in rows(a, "select min(person_id) p, role from person where active and kind = 'person' and person_id <> 'CODY' and (branch = 'North' or branch is null or branch = 'All') group by role"):
        for s in ("authorizations", "claims", "orders", "documents", "outside-request"):
            says = as_(a, boss_, "select would(%s, %s, %s, true) y", r["p"], s, pt)[0]["y"] in ("all", "branch", "mine"); tried += 1
            with db.connect(a) as c:
                try: c.execute("select set_config('faith.person', %s, true), set_config('faith.typed_by', %s, true)", (r["p"], r["p"])); c.execute("insert into part(source, record_key, patient_id, branch, known_at, body, batch_id) select %s, 'TRY-1', %s, 'North', now_at, '{}', (select max(batch_id) from batch) from agency_clock", (s, pt)); did = True
                except psycopg.errors.InsufficientPrivilege: did = False
                except psycopg.Error as e: did = None
                c.rollback()
            assert did is None or did == says, (r["role"], s, says, did)
    assert tried > 100

def test_trying_changes_nothing_and_says_why(a, boss, systems):
    n = rows(a, "select count(*) n from part")[0]["n"]; sch = one(a, "Scheduler", "North"); far = now(a, "select patient_id p from record where source = 'patients' and branch = 'East' order by 1 limit 1")[0]["p"]; near = now(a, "select patient_id p from record where source = 'patients' and branch = 'North' order by 1 limit 1")[0]["p"]; Q = "/admin/access/scheduler?who=%s&patient=%s&what=%s&act=%s"
    for pt, what, act, why in ((near, "visits", "read", "The patient is in their branch."), (far, "visits", "read", "That patient isn't in their branch."), (near, "documents", "read", "It stays out of lists, searches, counts and files too."), (near, "documents", "send", "A job like theirs doesn't include it."), ("MU-9999", "visits", "read", "No patient has that number"), ("", "visits", "read", "Their branch, and nobody else's.")): assert why in main(boss, Q % (sch, pt, what, act)), why
    assert rows(a, "select count(*) n from part")[0]["n"] == n and "Patient number" not in words_in(main(systems, "/admin/access/scheduler")) and near not in words_in(main(systems, Q % (sch, near, "visits", "read")).split("What would happen")[1])
    assert main(boss, "/admin/access/scheduler?view=history") and boss.get("/admin/access/founder").status_code == 404

def test_a_job_somebody_looked_at_says_when_it_changed(a, boss):
    assert told(boss, "/admin/access/scheduler/looked")[1].startswith("Written down.") and "Changed since then No" in words_in(main(boss, "/admin/access/scheduler")); rows(a, "insert into access_rule(role, source, scope) values ('Scheduler', 'claims', 'branch')")
    try: assert "Changed since then Yes" in words_in(main(boss, "/admin/access/scheduler"))
    finally: rows(a, "delete from access_rule where role = 'Scheduler' and source = 'claims'")

# ---- The 42 protections

def test_no_page_turns_a_protection_off(a, boss):
    """HH-483, HH-484: 42 of them, all on, with no switch anywhere on the page and nowhere to post one."""
    t = main(boss, "/admin/protections"); assert len(re.findall(r'data-href="/admin/protections\?', t)) == 42 and "42 protections" in t and not re.search(r"<(form|input|select)\b", t.split("<dialog")[0].split("</header>")[-1]) and "Nobody, on any page" in t
    app = web.make(a["slug"]); assert not [r.rule for r in app.url_map.iter_rules() if "protection" in r.rule and "POST" in r.methods]
    for who in (boss.id, one(a, "Branch manager"), one(a, "Information systems lead")):
        with pytest.raises(psycopg.errors.InsufficientPrivilege): as_(a, who, "insert into part(source, record_key, known_at, body, batch_id) select 'protection', 'PRO-01', now_at, '{}', (select max(batch_id) from batch) from agency_clock returning part_id")
    assert not re.search(r"\b(HH|PRO|CAP|SDQ)-\d", words_in(main(boss, "/admin/protections?pick=01")))

# ---- AC06. A change reopens only what rests on it

def reviewer(a, i): return person(a, one(a, rows(a, "select reviews(%s) r", f"setup:{i}")[0]["r"]))
def steps(p): return dict(re.findall(r"\b0(\d)\b.*?(Reviewed|In progress|Waiting|Blocked|Changed since|No reviewer)", words_in(main(p, "/setup")).split("What's left to do")[1].split("Try a connection")[0]))
def test_a_mapping_change_reopens_only_what_rests_on_it(a, boss, systems, hr):
    zones = {"North": "NORTH01", "South": "S01", "East": "E01", "West": "W01"}
    for b, s in zones.items():
        told(boss, "/admin/organization/save", branch=b, site=s, zone="America/Chicago"); p1, p2 = one(a, "Patient care manager", b), one(a, "Branch manager", b); told(boss, "/admin/organization/chain", **{"branch": b, "day-first": p1, "day-backup": p2, "top-first": one(a, "Director of nursing"), "top-backup": boss.id})
    assert "isn't finished yet" in told(reviewer(a, 2), "/setup/reviewed", step=2, words="Looked at every job")[1]
    for r in admin.JOBS: told(boss, f"/admin/access/{admin.slug(r)}/looked")
    rows(a, "insert into log(person_id, did, what) select min(person_id), 'signed in', 'A test' from person where active and kind = 'person' and person_id <> 'CODY' group by role"); told(systems, "/admin/connections/chart/try", rows=con.sample("America/Chicago"), patients="P-1, P-2")
    assert "The privacy officer reviews that one" in told(boss, "/setup/reviewed", step=2, words="Looked at every job")[1] and "Say what you looked at" in told(boss, "/setup/reviewed", step=1, words="")[1]
    with pytest.raises(psycopg.errors.InsufficientPrivilege): put(a, boss.id, "looked-at", "setup:4", dict(words="mine"))          # the page isn't what stops them
    for i in range(1, 7): assert told(reviewer(a, i), "/setup/reviewed", step=i, words="Read the page and checked it")[1].startswith("Reviewed"), i
    assert set(steps(boss).values()) == {"Reviewed"} and "6 of 6 reviewed" in main(boss, "/setup")
    assert told(systems, "/admin/connections/chart/map", **{"from": "bp_sys", "to": "A reading", "rule": "unit", "match": "Same", "good": "120 mmHg", "bad": "120"})[1].startswith("Added."); s = steps(boss)
    assert s == {"1": "Reviewed", "2": "Reviewed", "3": "Changed since", "4": "Changed since", "5": "Reviewed", "6": "Blocked"} and "The earlier review stays on file" in main(boss, "/setup?step=3")
    assert told(systems, "/admin/connections/chart/out", field="bp_sys")[1].startswith("bp_sys is out.") and told(boss, "/setup/note", words="Ask the systems lead about bp_sys")[1].startswith("Saved") and "Ask the systems lead about bp_sys" in main(boss, "/setup")

def test_a_step_with_nobody_to_review_it_waits(a, boss):
    who = one(a, "Quality lead"); rows(a, "update person set active = false where role = 'Quality lead'")
    try: t = words_in(main(boss, "/setup?step=5")); assert steps(boss)["5"] in ("No reviewer", "Reviewed"); rows(a, "delete from part where source = 'looked-at' and record_key = 'setup:5'"); assert steps(boss)["5"] == "No reviewer" and "quality lead" in words_in(main(boss, "/setup"))
    finally: rows(a, "update person set active = true where person_id = %s", who)

# ---- AD03, IN07. Everything answers, and something is still missing

def hide(a, source, where, *v): return [r["part_id"] for r in rows(a, f"insert into set_aside(part_id, visit, at, person_id) select part_id, 'A test', known_at, 'CODY' from part where source = %s and {where} on conflict do nothing returning part_id", source, *v)]
def bring_back(a, l): rows(a, "delete from set_aside where part_id = any(%s)", l)
def test_a_missing_patient_shows_while_every_connection_answers(a, boss, systems):
    """The design's own test. Whoever looks after connections gets the count. A patient's number goes only to a job that reads patients."""
    n = as_(a, systems.id, "select * from census(null)")[0]; assert n["expected"] == n["matched"] > 900; pt = rows(a, "select patient_id p from part where source = 'referrals' order by 1 limit 1")[0]["p"]; l = hide(a, "patients", "patient_id = %s", pt)
    try:
        t, s = main(boss, "/admin/connections?view=missing"), main(systems, "/admin/connections?view=missing"); assert "1 patient is missing" in t and "1 patient is missing" in s and pt in t and pt not in s and "Somebody whose job reads patients can see who" in s
        assert "Stopped" not in t and "All stand-ins" in t and "1 patient to look into" in told(systems, "/admin/connections/check", branch="")[1]
    finally: bring_back(a, l)
    assert "Nobody is missing" in told(systems, "/admin/connections/check", branch="")[1] and "Nobody has written it down yet" not in main(systems, "/admin/connections") and [h["body"]["missing"] for h in hist(a, "looked-at", "sources")][-2:] == [1, 0]
def hist(a, source, key):
    with line.as_line(a) as c: return store.history(c, source, key)

def test_a_missing_visit_is_a_gap_and_never_missed_care(a, systems):
    was = {r["what"]: (sum(int(x["expected"]) for x in as_(a, systems.id, "select * from tie(null)") if x["what"] == r["what"]), 0) for r in as_(a, systems.id, "select * from tie(null)")}; assert set(was) == {"visits", "notes", "state", "nights", "faxes"}
    v = now(a, "select record_key k, patient_id p from record where source = 'visits' and body->>'status' = 'done' and body->>'date' = '2026-06-10' order by 1 limit 1")[0]; l = hide(a, "visits", "record_key = %s", v["k"])
    try: t = words_in(main(systems, "/intelligence/environment")); assert "Not a missed visit" in t and "1 fewer here than payroll's count for the week" in t and "Nobody says a visit was missed" in t and v["p"] not in t and v["k"] not in t and "The connection Answering" in t
    finally: bring_back(a, l)
    t = words_in(main(systems, "/intelligence/environment?row=visits")); assert "Every visit is in both" in t and t.count("Can't tell") >= 3 and "Unknown" in t
    names = {w for r in rows(a, "select name from person where kind = 'person'") for w in [r["name"]]} - {systems.name}; assert not [n for n in names if n in t]

def test_somebody_who_may_not_ask_gets_nothing(a):
    for who in (one(a, "RN"), one(a, "Scheduler")):
        assert as_(a, who, "select * from pipes()") == [] and as_(a, who, "select * from sent_out()") == [] and as_(a, who, "select expected from census(null)")[0]["expected"] == 0 and as_(a, who, "select * from tie(null)") == []
        with pytest.raises(psycopg.errors.InsufficientPrivilege): as_(a, who, "select * from came('patients')")

def test_a_stand_in_that_fails_says_so_everywhere(a, boss, systems):
    """What /practice breaks shows on the connections, one connection, setup and the branch page, as it is."""
    try:
        rows(a, "update practice set body = %s::jsonb", json.dumps(dict(down=[phones.COMPANIES[0]]))); assert "One is down" in main(systems, "/admin/connections") and "The other one carries everything" in main(systems, "/admin/connections/phone")
        rows(a, "update practice set body = %s::jsonb", json.dumps(dict(down=list(phones.COMPANIES)))); assert "Both phone companies are down" in main(systems, "/admin/connections/phone") and re.search(r"Texts and calls\s+Down", words_in(main(boss, "/admin/organization"))) and "Both phone companies are down" in main(boss, "/setup?source=phone")
        rows(a, "update agency_clock set chart_stopped = '2026-06-16T07:00'"); engine._kept.clear(); t = words_in(main(systems, "/admin/connections/chart")); assert "It hasn't answered since Jun 16 · 7:00 AM" in t and "nobody should read it as nothing happened" in t and "Stopped" in main(systems, "/admin/connections") and "It's stopped" in main(systems, "/intelligence/environment") and "It hasn't answered since" in main(boss, "/setup") and "How it is now Stopped" in words_in(main(boss, "/setup"))
    finally: rows(a, "update practice set body = '{}'"); rows(a, "update agency_clock set chart_stopped = null"); engine._kept.clear()

def test_every_connection_says_what_it_is_and_what_it_would_take(a, systems):
    for i, p in con.PIPES.items(): t = words_in(main(systems, f"/admin/connections/{i}")); assert "Stand-in" in t and "Reaches the real company Never" in t and "Signed agreement None" in t and p["real"] in t, i
    t = words_in(main(systems, "/admin/connections/chart?view=real")); assert all(p["real"] in t for p in con.PIPES.values()) and {"phone", "fax", "medicare", "claims", "state", "plans"} <= set(con.PIPES) and systems.get("/admin/connections/nothing").status_code == 404

# ---- AD04. Made-up rows

MAPS = con.START["chart"]
def test_the_same_local_time_with_two_offsets_keeps_both_in_the_order_they_happened():
    """The design's own test. The night the clocks go back has two 1:30s."""
    took, held, _ = con.fixture("visit_key,pat_id,v_time,kind,rev\nB,P-1,2026-11-01T01:30-06:00,RNV,1\nA,P-1,2026-11-01T01:30-05:00,RNV,1", [(f, t, r) for f, t, r in MAPS], "America/Chicago", {"P-1"}, set(words.VISIT) | {"RNV"}); assert [x["key"] for x in took] == ["A", "B"] and [x["at"] for x in took] == ["2026-11-01T01:30-05:00", "2026-11-01T01:30-06:00"] and not held
@pytest.mark.parametrize("row,field,why", [("A,P-1,2026-11-01T01:30,NURSE,1", "v_time", "two 1:30s that night"), ("A,P-1,2026-11-03T01:30,NURSE,1", "v_time", "which time zone"), ("A,P-1,2026-11-03T01:30-05:00,NURSE,1", "v_time", "isn't in that time zone"), ("A,P-1,yesterday,NURSE,1", "v_time", "isn't a date"), ("A,P-7,2026-11-03T01:30-06:00,NURSE,1", "pat_id", "Nobody on the patient list"), ("A,P-1,2026-11-03T01:30-06:00,ZZZ,1", "kind", "that visit type"), ("A,P-1,2026-11-03T01:30-06:00,NURSE,x", "rev", "has to be a number"), (",P-1,2026-11-03T01:30-06:00,NURSE,1", "visit_key", "blank")])
def test_a_row_that_doesnt_fit_is_held_with_its_reason(row, field, why):
    took, held, _ = con.fixture("visit_key,pat_id,v_time,kind,rev\n" + row, MAPS, "America/Chicago", {"P-1"}, set(words.VISIT)); assert not took and held[0]["field"] == field and why in held[0]["why"]
def test_versions_come_in_order():
    head = "visit_key,pat_id,v_time,kind,rev\n"; r = lambda n: f"A,P-1,2026-11-03T01:30-06:00,NURSE,{n}\n"; go = lambda *l: con.fixture(head + "".join(map(r, l)), MAPS, None, {"P-1"}, set(words.VISIT))
    assert len(go(1, 2)[0]) == 2 and "older version came after" in go(2, 1)[1][0]["why"] and "here twice" in go(1, 1)[1][0]["why"]

def test_trying_rows_puts_nothing_in_a_chart(a, systems, boss):
    n = rows(a, "select count(*) n from part where source in ('visits', 'patients')")[0]["n"]; code, says = told(systems, "/admin/connections/chart/try", rows=con.sample("America/Chicago"), patients="P-1, P-2"); took, held, _ = con.fixture(con.sample("America/Chicago"), MAPS, "America/Chicago", {"P-1", "P-2"}, set(words.VISIT))
    assert says == f"{len(took)} taken and {len(held)} held. Nothing went into a chart." and rows(a, "select count(*) n from part where source in ('visits', 'patients')")[0]["n"] == n and "The last try" in main(systems, "/admin/connections/chart") and "Tried 7 rows" in main(systems, "/admin/connections/chart?view=log")
    assert "Nothing was tried" in told(systems, "/admin/connections/chart/try", rows="", patients="P-1")[1] and "None of those columns" in told(systems, "/admin/connections/chart/try", rows="x,y\n1,2", patients="P-1")[1] and "between 1 and 40" in told(systems, "/admin/connections/chart/try", rows="visit_key\n" + "\n".join(map(str, range(41))), patients="P-1")[1]
def test_a_word_needs_one_it_takes_and_one_it_holds(a, systems, boss):
    f = {"from": "seen_at", "to": "When it happened", "rule": "time", "match": "Same", "good": "2026-06-01T09:00-05:00", "bad": "9 AM"}; url = "/admin/connections/chart/map"
    assert "one it has to take" in told(systems, url, **{**f, "good": "9 AM"})[1] and "one it has to hold back" in told(systems, url, **{**f, "bad": f["good"]})[1] and "all have to be there" in told(systems, url, **{**f, "to": "Anything"})[1] and not get(a, "translation", "chart:seen_at")
    assert told(systems, url, **f)[1].startswith("Added.") and "seen_at" in main(systems, "/admin/connections/chart") and boss.post(url, **f).status_code == 403 and told(systems, "/admin/connections/chart/out", field="seen_at")[1].startswith("seen_at is out") and get(a, "translation", "chart:seen_at")["ends_on"] == TODAY and "seen_at was taken out" in main(systems, "/admin/connections/chart?view=log")

# ---- AD05. Two charts that could be mixed up. Two people look, and the database holds them to it

@pytest.fixture
def pair(a): rows(a, "delete from part where source = 'match'"); yield CHART; rows(a, "delete from part where source = 'match'")
def test_two_people_have_to_say_the_same_thing(a, pair):
    dn, pr, co = (person(a, one(a, r)) for r in ("Director of nursing", "Privacy officer", "Compliance lead")); u = f"/admin/identity/{pair}"; t = words_in(main(dn, u)); assert "Birth date" in t and "Different" in t and "Nobody has looked" in t
    assert all("say what you checked" in told(dn, u + "/look", said=x, checked=y)[1] for x, y in (("two people", "yes"), ("", "Called both of them"))) and told(dn, u + "/look", said="two people", checked="Called both of them and asked for the card")[1].startswith("Written down. Now somebody else") and "One look so far" in main(dn, u)
    assert "somebody else takes the second" in told(dn, u + "/look", said="two people", checked="Looked again at both cards")[1] and told(dn, u + "/ask", who=pr.id)[1] == f"{pr.name} was asked, inside FAITH." and "Pick somebody who" in told(dn, u + "/ask", who=dn.id)[1] and now(a, "select count(*) n from record where record_key like %s", f"PAIR-{pair}-%")[0]["n"] == 1
    assert "so it's settled" in told(pr, u + "/look", said="two people", checked="Two Medicare cards, two numbers")[1] and "Two people" in words_in(main(dn, u)) and "already looked" in told(co, u + "/look", said="one person", checked="Looked at both charts")[1]
    assert told(co, u + "/undo", why="A new card came in")[1].startswith("Started over") and "Nobody has looked" in main(dn, u) and "Started over: A new card came in" in main(dn, u + "?view=log") and len(hist(a, "match", pair)) == 4          # nothing they wrote is gone
def test_a_split_answer_stays_open(a, pair):
    dn, pr = (person(a, one(a, r)) for r in ("Director of nursing", "Privacy officer")); u = f"/admin/identity/{pair}"; told(dn, u + "/look", said="two people", checked="Called both of them"); assert "don't agree, so it stays open" in told(pr, u + "/look", said="one person", checked="The same card on both")[1] and "The two don't agree" in main(dn, u)
def test_two_who_cant_tell_agree_on_nothing(a, pair):
    dn, pr = (person(a, one(a, r)) for r in ("Director of nursing", "Privacy officer")); u = f"/admin/identity/{pair}"; told(dn, u + "/look", said="can't tell", checked="Nobody answered the phone"); said = told(pr, u + "/look", said="can't tell", checked="The cards aren't on file")[1]
    assert said == "Written down. Neither of you can tell, so it stays open." and "Neither can tell" in main(dn, u) and "Settled" not in words_in(main(dn, u)) and "Look again" in main(dn, u)
def test_the_database_wants_two_people(a, pair):
    dn, pr = one(a, "Director of nursing"), one(a, "Privacy officer"); look = lambda p: dict(person=p, typed_by=p, said="two people", at=NOW, checked="x"); m = dict(match_id=pair, kind="Patient", records=pair.split(":"))
    for who, by, typed in ((dn, dict(first=look(pr)), dn), (dn, dict(first=look(dn), second=look(pr)), dn)):
        with pytest.raises(psycopg.errors.InsufficientPrivilege): put(a, who, "match", pair, dict(m, decided_by=by), typed=typed)          # nobody writes a look for somebody else
    put(a, dn, "match", pair, dict(m, decided_by=dict(first=look(dn))))
    for who, by, typed in ((dn, dict(first=look(dn), second=look(dn)), dn), (pr, dict(first=dict(look(dn), said="one person"), second=look(pr)), pr), (pr, dict(first=look(dn), second=look(pr)), dn)):
        with pytest.raises(psycopg.errors.InsufficientPrivilege): put(a, who, "match", pair, dict(decided_by=by), typed=typed)          # not twice, not over the first one, not by signing in as somebody else
    put(a, pr, "match", pair, dict(decided_by=dict(first=look(dn), second=look(pr))))
def test_every_pair_really_shares_something(a):
    with line.as_line(a) as c: l = con.alike(c); P = {r["key"]: r["body"] for r in store.find(c, "patients")}
    assert CHART in l and all(sum(P[x][f] == P[y][f] for f in ("first", "last", "birth_date")) >= 2 for p in l for x, y in [p.split(":")]); u = {(p["first"], p["last"]) for p in P.values()}; assert len(P) - len(u) <= len(l)

# ---- AD06. Did it get there? Asking never sends again

def sheet(a, **f): rows(a, "update practice set body = %s::jsonb", json.dumps(f))
def outs(a): return rows(a, "select service, key from outside order by 1, 2")
def text_to(a, branch, **trouble):
    """A person's reply to a made-up patient, sent while something's wrong. Gives back (the patient, the message's own key)."""
    pt = now(a, "select p.record_key k from record p join worked_out l on l.source = 'line-now' and l.record_key = p.record_key where p.source = 'patients' and p.branch = %s and l.body->>'state' = 'on' and l.body->>'kind' = 'Mobile' and not exists (select 1 from record c where c.source = 'conversation' and c.patient_id = p.record_key) order by 1 limit 1", branch)[0]["k"]
    sheet(a, **{x: [pt] if v == "them" else v for x, v in trouble.items()}); line.take_in(a, pt, "Can somebody tell me what time the nurse is coming tomorrow"); key = now(a, "select record_key k from record where source = 'conversation' and patient_id = %s and body->'about'->>'direction' = 'Out'", pt)[0]["k"]
    with line.as_line(a) as c: line.go(a, c, key)
    return pt, key
def of(a, p, key): return next(r for r in as_(a, p.id, "select * from sent_out()") if r["id"] == rows(a, "select 'N-' || left(md5(service || key), 10) i from outside where key = %s", key)[0]["i"])
def test_a_yes_that_comes_late_goes_on_the_first_one(a, systems, boss):
    """The design's own test: they took it, no word came, somebody asked twice, and it landed once under its own number."""
    try:
        pt, key = text_to(a, "North", off="them"); x = of(a, systems, key); u = f"/admin/effects/{x['id']}"; n = outs(a); assert x["taken"] and not x["reached"] and not x["never"] and (x["key"], x["patient"]) == (None, None) and of(a, boss, key)["patient"] == pt
        t = words_in(main(systems, u)); assert pt not in t and "They took it, and no word since" in t and "Don't send it again" in t and "your job doesn't open them" in t and "The first one can't still turn up Not known" in t and not re.search(r"Send (it )?again\b|Resend", re.sub("Don't send it again", "", t)) and pt in main(boss, u)
        assert "No word that it reached anybody. Nothing was sent again." in told(systems, u + "/check")[1] and outs(a) == n and "Times asked 1" in words_in(main(systems, u)); sheet(a)          # their phone comes back on
        assert told(systems, u + "/check")[1] == "It got there. Nothing was sent again." and told(systems, u + "/check")[1].startswith("It got there") and outs(a) == n and of(a, systems, key)["reached"] and now(a, "select count(*) n from record where source = 'communication-event' and body->>'thread' = %s and body->>'stage' = 'delivered'", key)[0]["n"] == 1 and rows(a, "select count(*) n from part where source = 'conversation' and record_key = %s and body->>'reached_phone_at' is not null", key)[0]["n"] == 1
        assert "Sending it again would reach them twice" in main(systems, u) and get(a, "conversation", key)["words"].startswith("Automated, ")
    finally: sheet(a)
def test_finding_nothing_isnt_a_yes_to_send(a, systems):
    """The company went down after it took one. Nobody can say where it is, and the page doesn't offer to send it again."""
    try:
        pt, key = text_to(a, "South", off="them"); u = f"/admin/effects/{of(a, systems, key)['id']}"; sheet(a, down=list(phones.COMPANIES)); n = outs(a); assert "is down, so nobody answered. Nothing was sent again." in told(systems, u + "/check")[1] and outs(a) == n and not of(a, systems, key)["reached"] and "Finding nothing under its number isn't proof it's lost" in main(systems, u)
        assert systems.post("/admin/effects/N-nothing/check").status_code == 404 and systems.get("/admin/effects/N-nothing").status_code == 404
    finally: sheet(a)
def test_what_never_got_there_says_a_person_calls(a, systems):
    pt = now(a, "select p.record_key k from record p join worked_out l on l.source = 'line-now' and l.record_key = p.record_key where p.source = 'patients' and l.body->>'state' = 'on' and l.body->>'kind' = 'Landline' order by 1 limit 1")
    if not pt: pytest.skip("nobody with a landline has the line on")
    line.take_in(a, pt[0]["k"], "cheast feels tight cant breth"); l = [r for r in as_(a, systems.id, "select * from sent_out()") if r["never"]]; assert l and "It never got there" in main(systems, f"/admin/effects/{l[0]['id']}") and "A person calls instead" in main(systems, f"/admin/effects/{l[0]['id']}")

# ---- Every page, by everybody

PAGES = [("AD01", "/admin/organization", ("agency-setting", "branches")), ("AD02", "/admin/access/scheduler", ("permission",)), ("AD03", "/admin/connections", ("connection",)), ("AD04", "/admin/connections/chart", ("connection",)), ("AD05", f"/admin/identity/{CHART}", ("patients", "match", "documents")), ("AD06", "/admin/effects/none", ("connection", "effect-check")), ("AC06", "/setup", ("looked-at", "agency-setting")), ("IN07", "/intelligence/environment", ("connection",)), ("PRT", "/admin/protections", ("protection",))]
SEES = {"Founder", "Administrator", "Human resources lead", "Information systems lead", "Director of nursing", "Compliance lead", "Branch manager", "Patient care manager"}
def test_every_page_as_every_job(a):
    """Each page opens for the jobs the database gives it to and for nobody else, and nothing on one says what it shouldn't."""
    secret = [r["h"] for r in rows(a, "select password_hash h from person where kind = 'person'")]; opened = {}
    for r in rows(a, "select min(person_id) p, role, branch from person where active and kind = 'person' and first_until is null group by role, branch order by 2"):
        if r["branch"] not in (None, "All", "North"): continue
        p = person(a, r["p"]); rules = access.RULES[r["role"]]
        for sid, u, needs in PAGES + [("PPL", "/admin/people", None), ("PSN", f"/admin/people/{one(a, 'RN', 'North')}", None)]:
            x = p.get(u); may = r["role"] in SEES if needs is None else all(n in rules for n in needs); assert x.status_code == (200 if may else 403), (r["role"], sid, x.status_code)
            if not may: continue
            opened.setdefault(sid, set()).add(r["role"]); t = x.get_data(as_text=True); assert not any(h in t for h in secret) and a["staff_password"] not in t and "scrypt:" not in t and not re.search(r"saves? (time|money)|outcomes|\u2014", words_in(t.split("<main", 1)[1])), (r["role"], sid)
            if r["role"] in ("Information systems lead", "Human resources lead") and sid not in ("PPL", "PSN"): assert not re.search(r"MU-\d{4}", words_in(t.split("<main", 1)[1]).replace("MU-0001", "")), (r["role"], sid)
    print({s: sorted(v) for s, v in opened.items()}); assert set(opened) == {s for s, *_ in PAGES} | {"PPL", "PSN"} and all(len(v) >= 2 for v in opened.values()) and "RN" not in set().union(*opened.values())

def test_nothing_on_file_opens_and_never_reads_as_fine(a):
    """A new agency starts empty: no visits, no faxes, no payroll, nobody's staff record. Set back to before the first record, every page still opens, and a count of nothing is "can't tell"."""
    was = rows(a, "select now_at t from agency_clock")[0]["t"]; boss_ = person(a, one(a, "Administrator")); cody = Person(a, "cody", a["founder_password"])
    try:
        rows(a, "update agency_clock set now_at = '1990-01-01T09:00'"); engine._kept.clear(); assert now(a, "select count(*) n from record")[0]["n"] == 0
        for p in (cody, boss_):
            for u in ["/admin/organization", "/admin/organization?view=map", "/admin/organization?view=history", "/admin/access/scheduler?view=try", "/admin/connections?view=missing", "/admin/connections/chart?view=real", "/admin/connections/phone?view=shape", "/admin/identity/none", "/admin/effects/none?view=all", "/intelligence/environment", "/intelligence/environment?row=visits&branch=North", "/admin/people", "/admin/people?show=all", f"/admin/people/{one(a, 'RN', 'North')}", "/admin/protections"] + [f"/setup?step={i}" for i in range(1, 7)]: assert p.get(u).status_code == 200, u
        t = words_in(main(boss_, "/admin/connections")); assert "Nothing to compare yet" in t and "Matched" not in t and "Everybody named is on the list" not in t and "no count to write down" in told(boss_, "/admin/connections/check")[1]
        t = words_in(main(boss_, "/intelligence/environment")); assert "Nothing to compare yet" in t and "Matched" not in t and "Nothing's missing" not in t and t.count("Unknown") == 8; assert "there's nothing to compare the patient list with" in main(boss_, "/setup?step=4") and "Nobody to compare" in main(boss_, "/admin/identity/none")
    finally: rows(a, "update agency_clock set now_at = %s", was); engine._kept.clear()

def test_a_manager_sees_their_own_branch(a):
    m = person(a, one(a, "Branch manager", "North")); assert m.get(f"/admin/people/{one(a, 'RN', 'North')}").status_code == 200 and m.get(f"/admin/people/{one(a, 'RN', 'South')}").status_code == 404
    t = main(m, "/admin/people?show=all"); names = lambda b: [r["name"] for r in rows(a, "select name from person where branch = %s and active and role = 'RN' and kind = 'person'", b)]; assert all(n in t for n in names("North")) and not any(n in t for n in names("South")) and m.post("/admin/people/start", first="A", last="B", role="RN").status_code == 403

BUTTONS = [("/admin/people/start", {}), ("/admin/people/EMP-002/card", {}), ("/admin/people/EMP-002/job", {}), ("/admin/people/EMP-002/leave", {}), ("/admin/people/EMP-002/off", {}), ("/admin/people/EMP-002/on", {}), ("/admin/people/EMP-002/password", {}), ("/admin/organization/save", {}), ("/admin/organization/chain", {}), ("/admin/access/scheduler/looked", {}), ("/setup/reviewed", {}), ("/setup/note", dict(words="x")), ("/admin/connections/check", {}), ("/admin/connections/chart/try", {}), ("/admin/connections/chart/map", {}), ("/admin/connections/chart/out", {}), (f"/admin/identity/{CHART}/look", {}), (f"/admin/identity/{CHART}/ask", {}), (f"/admin/identity/{CHART}/undo", {}), ("/admin/effects/N-0/check", {})]
def test_every_button_refuses_everybody_else(a):
    n = rows(a, "select count(*) n, (select count(*) from person where active) p from part")
    for role in ("RN", "Scheduler", "Biller", "AIDE", "Intake coordinator", "Supply clerk"):
        p = person(a, one(a, role))
        for u, f in BUTTONS: assert p.post(u, **f).status_code == 403, (role, u)
    assert rows(a, "select count(*) n, (select count(*) from person where active) p from part") == n

def test_what_opened_is_on_the_log(a, hr, boss):
    who = one(a, "RN", "West", 1); was = rows(a, "select now() t")[0]["t"]; main(hr, f"/admin/people/{who}"); main(boss, f"/admin/identity/{CHART}"); l = rows(a, "select * from log where at >= %s", was); s = " ".join(map(str, l)); assert "One person" in s and who in s and "Two charts side by side" in s and "MU-0041" in s and "MU-0042" in s

def test_the_sign_in_page_says_who_helps(a):
    t = web.make(a["slug"]).test_client().get("/sign-in").get_data(as_text=True); assert "administrator" in t and "Every patient in here is made up" in t
