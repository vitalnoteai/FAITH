"""HH-726 and AD09: another system's export comes in through a mapping kept as data, and nobody sees a row of it until every count matches and somebody says yes.
The export here is a small one this file writes, from a system it made up. Juniper Shoals' own files stay out of the repository."""
import csv, hashlib, io, json, os, re
from urllib.parse import unquote
import psycopg, pytest
from faith import cli, connector, db, engine, settings, store, web, words
from conftest import A, Person
SLUG, REAL = f"{A}_pocket", connector.HERE
said = lambda r: unquote(r.headers.get("Set-Cookie", ""))

# ---- A small system with its own words for everything
THEIRS = {
    "places": ["id,place_name", "1,Upper Mill", "2,Lower Mill"],
    "workers": ["id,worker_name,job,place_id,badge_color", "1,Rosa Tinley,Nurse,1,red", "2,Owen Marsh Fields,Physio,2,blue", "3,Ada Quist,Driver,1,red"],
    "people": ["id,number,full_name,sex,born,home,phone,place_id,known,shoe_size", *[f"{i},PK-{i:03d},Tess{chr(96 + i)} Pocketson,{'F' if i % 2 else 'M'},194{i}0302,{i} Mill Lane,555-010{i},{1 + i % 2},2026-03-0{i}T09:00:00,{36 + i}" for i in range(1, 7)]],
    "asks": ["id,ask_key,person_id,reason,services,asked_at,learned_at", *[f"{i},ASK-{i},{i},A wound,\"N,P\",2026-03-0{i}T08:00:00,2026-03-0{i}T09:30:00" for i in range(1, 7)], "7,ASK-2,2,A wound,\"N,P\",2026-03-05T08:00:00,2026-03-05T09:30:00"],
    "trips": ["id,stay_id,person_id,worker_id,came,went,outcome,learned_at,mood", *[f"{i},{i},{i},1,2026-03-1{i}T10:00:00,2026-03-1{i}T10:45:00,made,2026-03-1{i}T18:00:00,fine" for i in range(1, 6)], "6,6,6,1,2026-03-16T10:00:00,2026-03-16T10:40:00,skipped,2026-03-16T18:00:00,", "7,1,1,2,2026-03-29T10:00:00,2026-03-29T10:40:00,made,2026-04-02T09:00:00,fine", "8,1,1,2,2026-03-20T10:00:00,2026-03-20T10:40:00,vanished,2026-03-20T19:00:00,odd", "9,2,2,1,2026-04-02T10:00:00,2026-04-02T10:40:00,made,2026-04-09T09:00:00,fine"],
    "moves": ["id,stay_id,person_id,what,at,learned_at", *[f"{i},{i},{i},IN,2026-03-1{i}T10:00:00,2026-03-1{i}T18:00:00" for i in range(1, 6)], "6,5,5,OUT,2026-03-25T10:00:00,2026-03-25T18:00:00"],
    "gadgets": ["id,note", "1,Nobody mapped this"], "parking": ["id,spot", "1,A4", "2,A5"]}
MAP = {"tables": "table,use,since,why\nplaces,read,,\nworkers,read,,\npeople,read,,\nasks,read,,\ntrips,read,,\nmoves,read,,\nparking,not read,,FAITH doesn't keep parking\n",
    "records": """part,record,table,only,key,patient,branch,known,repeat,blank,note
branches,branches,places,,{place_name},,place_name,,,,
staff,staff,workers,job=Nurse|Physio,W-{id},,place_id>places.place_name,,,,
patients,patients,people,,{number},number,place_id>places.place_name,known,,,
referrals,referrals,asks,,{ask_key},person_id>people.number,person_id>people.place_id>places.place_name,learned_at,,,
trips,visits,trips,outcome=made|vanished,T-{id},person_id>people.number,person_id>people.place_id>places.place_name,learned_at,,,
not-made,visits,trips,outcome=skipped,T-{id},person_id>people.number,person_id>people.place_id>places.place_name,learned_at,,,
first-trip,visits,moves,what=IN,T-{?trips(stay_id=stay_id&came=at).id},person_id>people.number,person_id>people.place_id>places.place_name,learned_at,,,
left,patients,moves,what=OUT,{person_id>people.number},person_id>people.number,person_id>people.place_id>places.place_name,learned_at,,,
""",
    "fields": """part,field,from,how
branches,branch,place_name,text
branches,made_up,true,always
staff,staff_id,W-{id},text
staff,first,worker_name,first
staff,last,worker_name,last
staff,role,job,words:jobs
staff,branch,place_id>places.place_name,text
staff,made_up,true,always
patients,patient_id,number,text
patients,first,full_name,first
patients,last,full_name,last
patients,sex,sex,text
patients,age,born,age
patients,birth_date,born,day
patients,branch,place_id>places.place_name,text
patients,address,"{home}, Millside",text
patients,phone,phone,text
patients,made_up,true,always
referrals,referral_id,ask_key,text
referrals,patient_id,person_id>people.number,text
referrals,received_at,asked_at,moment
referrals,reason,reason,text
referrals,disciplines,services,list:services
referrals,decision,"""+'"""Accepted"""'+""",always
trips,visit_id,T-{id},text
trips,patient_id,person_id>people.number,text
trips,visit_type,"""+'"""NURSE"""'+""",always
trips,discipline,worker_id>workers.job,words:services by job
trips,role,worker_id>workers.job,words:jobs
trips,staff_id,W-{worker_id},text
trips,date,came,day
trips,start,came,moment
trips,end,went,moment
trips,status,outcome,words:outcomes
not-made,visit_id,T-{id},text
not-made,patient_id,person_id>people.number,text
not-made,visit_type,"""+'"""NURSE"""'+""",always
not-made,discipline,worker_id>workers.job,words:services by job
not-made,role,worker_id>workers.job,words:jobs
not-made,staff_id,W-{worker_id},text
not-made,date,came,day
not-made,status,outcome,words:outcomes
first-trip,visit_type,"""+'"""SOC"""'+""",always
left,status,"""+'"""Discharged"""'+""",always
""",
    "words": "list,theirs,ours\njobs,Nurse,RN\njobs,Physio,PT\nservices,N,SN\nservices,P,PT\nservices by job,Nurse,SN\nservices by job,Physio,PT\noutcomes,made,done\noutcomes,skipped,missed\n", "unread": "table,field,why\n*,id,The old system's own number\npeople,shoe_size,FAITH doesn't keep shoe sizes\n"}
ABOUT = dict(name="Pocket Records", agency="Pocket Home Health (made up)", first_day="2026-01-01T00:00", clock="2026-04-03T23:59", branches=["Upper Mill", "Lower Mill"], on_service=dict(table="moves", group="stay_id", patient="person_id>people.number", when="at", known="learned_at", what="what", means=["IN"]), owners={"files": "Director of nursing"})
def write(folder, tables):
    os.makedirs(os.path.join(folder, "files"), exist_ok=True); inv = [["path", "data_rows", "sha256"]]; fld = [["table", "field"]]
    for t, l in tables.items():
        b = "\n".join(l).encode() + b"\n"; open(os.path.join(folder, "files", t + ".csv"), "wb").write(b); inv.append([f"files/{t}.csv", len(l) - 1, hashlib.sha256(b).hexdigest()]); fld += [[t, c] for c in l[0].split(",")]
    for n, l in (("Inventory", inv), ("Fields", fld)):
        with open(os.path.join(folder, n + ".csv"), "w", newline="") as h: csv.writer(h).writerows(l)
    return str(folder)
@pytest.fixture(scope="module")
def pocket(tmp_path_factory):
    home, was, before = tmp_path_factory.mktemp("pocket"), connector.HERE, list(words.BRANCHES); os.makedirs(home / "maps" / "pocket"); connector.HERE = str(home / "maps")
    for n, t in MAP.items(): (home / "maps" / "pocket" / f"{n}.csv").write_text(t)
    (home / "maps" / "pocket" / "about.json").write_text(json.dumps(ABOUT))
    if os.path.exists(settings.path(SLUG)): cli.drop(SLUG)
    m, x = connector.Mapping("pocket"), connector.Export(write(home / "export", THEIRS)); s = connector.agency(m, SLUG, "founder-pass"); s["founder_password"] = "founder-pass"
    yield dict(s=s, folder=home / "export", first=connector.bring(s, m, x, stop=3, log=lambda t: None), app=web.make(SLUG))
    cli.drop(SLUG); connector.HERE = was; words.BRANCHES[:] = before
def boss(p): return Person(p["s"], "cody", "founder-pass")
def rows(s, sql, *v):
    with db.connect(s, "owner") as c: return c.execute(sql, v).fetchall()
def as_(s, who, sql, *v):
    with db.as_person(s, who) as c: return c.execute(sql, v).fetchall()
def run(p): return rows(p["s"], "select * from import_run")[0]
def again(p): return connector.bring(p["s"], connector.Mapping("pocket"), connector.Export(str(p["folder"])), log=lambda t: None)

def test_part_of_an_export_cant_go_live(pocket):
    assert any(not x["ok"] for x in pocket["first"]["checks"]); p = boss(pocket); p.post("/admin/migrations/1/settle", owner="Director of nursing"); assert "can't go live yet" in said(p.post("/admin/migrations/1/live"))
    with pytest.raises(psycopg.errors.RaiseException, match="counts don't match"), db.as_person(pocket["s"], "CODY") as c: c.execute("select go_live(1)")
    rows(pocket["s"], "update import_run set settled = '{}' returning 1")

def test_running_it_again_adds_only_what_isnt_there_and_a_third_time_adds_nothing(pocket):
    was = pocket["first"]["new"]; two = again(pocket); three = again(pocket); s = pocket["s"]
    assert two["batch"] == three["batch"] == 1 and was > 0 and two["new"] > 0 and three["new"] == 0 and rows(s, "select count(*) n from import_run")[0]["n"] == 1
    n = {r["source"]: r["n"] for r in rows(s, "select source, count(distinct record_key) n from part group by 1")}; assert n == {"branches": 2, "staff": 2, "patients": 6, "referrals": 6, "visits": 8}
    assert rows(s, "select count(*) n from (select 1 from part group by source, record_key, known_at, body having count(*) > 1) x")[0]["n"] == 0 and all(x["ok"] for x in two["checks"]), [x for x in two["checks"] if not x["ok"]]
    v = rows(s, "select merged(body order by known_at, part_id) b from part where record_key = 'T-1'")[0]["b"]; assert v["visit_type"] == "SOC" and v["status"] == "done"          # the row in the other table that says which visit was the first
    assert rows(s, "select count(*) n from part where record_key = 'ASK-2'")[0]["n"] == 2          # the same referral twice is one referral with two entries

def test_what_it_couldnt_read_is_listed_by_table_and_field_and_nothing_is_guessed(pocket):
    l = {(x["table"], x["field"], x["what"]): x for x in run(pocket)["unread"]}; get = lambda t, f: next(x for k, x in l.items() if k[:2] == (t, f))
    assert get("gadgets", "Every field")["why"] == "Nobody has said what this table is yet" and get("parking", "Every field")["rows"] == 2 and get("people", "shoe_size")["why"] == "FAITH doesn't keep shoe sizes" and get("trips", "mood") and get("workers", "badge_color")
    odd = get("trips", "outcome"); assert "'vanished'" in odd["what"] and odd["rows"] == 1 and "status" not in rows(pocket["s"], "select merged(body order by part_id) b from part where record_key = 'T-8'")[0]["b"]
    assert l[("workers", "Every field", "Rows of a kind FAITH has no record for")]["rows"] == 1 and "Sign-ins, and what each person may see" in {x["field"] for x in l.values()} and any("1 rows for trips" in x["what"] and "last day" in x["why"] for x in l.values()) and all(x["owner"] == "Director of nursing" for x in l.values())

def test_nobody_sees_a_row_of_it_before_the_yes(pocket):
    s = pocket["s"]; ids = ["CODY", "FAITH-ENGINE"]
    for who in ids: assert as_(s, who, "select count(*) n from record")[0]["n"] == 0 and as_(s, who, "select count(*) n from part")[0]["n"] == 0
    p = boss(pocket); assert "PK-001" not in p.text("/patients") and p.get("/patients/PK-001").status_code in (403, 404); t = p.text("/admin/migrations/1"); assert "Nobody sees it yet" in t and "shoe_size" in t and "Upper Mill" not in t and "Every count matches" in t
    assert not rows(s, "select 1 from person where active and person_id like 'W-%%'")

def test_the_page_the_list_and_the_mapping_say_what_the_import_says(pocket):
    p = boss(pocket); r = run(pocket); t = p.text("/admin/migrations/1"); assert f"Held by {len(r['unread'])}" in t and t.count("Go ahead without it") >= len(r["unread"])
    l = list(csv.DictReader(io.StringIO(p.text("/admin/migrations/1/not-read.csv")))); assert {(x["table"], x["field"], x["why"], int(x["rows"])) for x in l} == {(x["table"], x["field"], x["why"], x["rows"]) for x in r["unread"]} and {x["answered"] for x in l} == {"no"}
    m = p.text("/admin/migrations/1/mapping"); assert "born" in m and "Physio" in m and "faith/mappings/pocket" in m; assert p.get("/admin/migrations/9").status_code == 404 and p.get("/admin/migrations/x").status_code == 404
    assert "Every count matches" in said(p.post("/admin/migrations/1/count")) and all(x["ok"] for x in run(pocket)["checks"])

def test_a_count_that_stopped_matching_stops_it(pocket):
    """One record short, and it says so before anybody can say yes."""
    s, p = pocket["s"], boss(pocket); gone = rows(s, "select * from part where record_key = 'T-3' order by part_id limit 1")[0]; whole = rows(s, "select * from part where record_key = 'T-3' order by part_id")
    def change(sql, *v):
        with db.connect(s, "owner") as c: c.execute("alter table part disable trigger user"); c.execute(sql, v); c.execute("alter table part enable trigger user")
    change("delete from part where record_key = 'T-3'"); assert "1 count off" in said(p.post("/admin/migrations/1/count")); t = p.text("/admin/migrations/1"); assert "7 / 8" in t and "1 count off" in t; assert "can't go live yet" in said(p.post("/admin/migrations/1/live"))
    from psycopg.types.json import Jsonb
    for r in whole: change("insert into part(part_id, source, record_key, patient_id, branch, known_at, body, batch_id) overriding system value values (%s, %s, %s, %s, %s, %s, %s, %s)", r["part_id"], r["source"], r["record_key"], r["patient_id"], r["branch"], r["known_at"], Jsonb(r["body"]), r["batch_id"])
    assert "Every count matches" in said(p.post("/admin/migrations/1/count"))

def test_every_one_needs_an_answer_and_then_somebody_says_yes(pocket):
    p, s = boss(pocket), pocket["s"]; u = run(pocket)["unread"]; one = u[0]["id"]; assert "1 thing settled" in said(p.post("/admin/migrations/1/settle", id=one)) and list(run(pocket)["settled"]) == [one] and run(pocket)["settled"][one]["by"] == "CODY"
    assert "can't go live yet" in said(p.post("/admin/migrations/1/live"))
    with pytest.raises(psycopg.errors.RaiseException, match="still waiting"), db.as_person(s, "CODY") as c: c.execute("select go_live(1)")
    with pytest.raises(psycopg.errors.RaiseException), db.as_person(s, "W-1") as c: c.execute("select go_live(1)")
    p.post("/admin/migrations/1/settle", owner="Director of nursing"); assert set(run(pocket)["settled"]) == {x["id"] for x in u} and "Make it live" in p.text("/admin/migrations/1")
    assert "live" in said(p.post("/admin/migrations/1/live")) and run(pocket)["live_by"] == "CODY"; assert "Somebody said yes" in p.text("/admin/migrations/1") and "can't go live yet" in said(p.post("/admin/migrations/1/live"))
    with pytest.raises(connector.No, match="nothing in it"): again(pocket)          # it's live, so another import doesn't go on top

def test_then_the_people_are_there_and_nobody_got_a_sign_in(pocket):
    p, s = boss(pocket), pocket["s"]; engine.ensure(s, whole=True); on = {r["k"] for r in as_(s, "FAITH-ENGINE", "select record_key k from worked_out where source = 'patient-status' and body->>'status' = 'On service'")} or {r["patient_id"] for r in as_(s, "FAITH-ENGINE", "select patient_id, body from worked_out") if (r["body"] or {}).get("status") == "On service"}
    assert on == {f"PK-00{i}" for i in range(1, 5)}, on          # five started, one left again, and one never did
    assert "Tessa Pocketson" in p.text("/patients/PK-001") and "Tessd Pocketson" in p.text("/patients")
    got = rows(s, "select person_id, login, password_hash, role, active from person where person_id like 'W-%%' order by 1"); assert [(x["person_id"], x["role"], x["active"]) for x in got] == [("W-1", "RN", True), ("W-2", "PT", True)] and not any(x["login"] or x["password_hash"] for x in got)
    assert not rows(s, "select 1 from worked_out where source = 'not-worked-out'")
    t = re.sub("<[^>]+>", " ", p.text("/practice/expected")); assert "Caught" not in t and "Missed" not in t and "Tessa" not in t; p.post("/practice/expected", patient="PK-001", kind="notice_late", should="catch"); assert not rows(s, "select 1 from part where source = 'expected-answer'")          # nobody wrote answers for this agency, so nothing here counts caught or missed
    b = None if p.post("/practice/add/referral-offices", name="Reed Street Clinic (made up)", kind="Clinic", branch="Upper Mill", route="Fax", made_up="yes").status_code != 302 else rows(s, "select max(batch_id) b from addition")[0]["b"]; t = p.text(f"/practice/batches/{b}"); assert b and "Earlier checks" in t and " caught" not in t and " false" not in re.sub("<[^>]+>", " ", t) and "says anything about this one" in t; p.post(f"/practice/batches/{b}/out", why="done looking")

def test_a_fact_shows_from_the_moment_it_was_known_and_no_sooner(pocket):
    """The visit of March 29 wasn't known until April 2, so before nine that morning nobody has it."""
    s = pocket["s"]; see = lambda: {r["k"] for r in as_(s, "FAITH-ENGINE", "select record_key k from record where source = 'visits'")}; n = 0
    for at in ("2026-03-02T00:00", "2026-03-12T17:59", "2026-03-12T18:00", "2026-03-31T23:59", "2026-04-02T08:59", "2026-04-02T09:00", "2026-04-03T23:59"):
        with db.connect(s, "owner") as c: c.execute("update agency_clock set now_at = %s", (at,))
        with db.connect(s, "owner") as c: want = {r["record_key"] for r in c.execute("select distinct record_key from part where source = 'visits' and known_at <= %s", (at,))}
        assert see() == want and not as_(s, "CODY", "select 1 from part where known_at > %s", at); n += "T-7" in want
    assert n == 2 and not rows(s, "select 1 from part where record_key = 'T-9'")          # and what was known after the export's last day never came in. It's on the list
    with db.connect(s, "owner") as c: c.execute("update agency_clock set now_at = '2026-04-03T23:59'")

def test_the_two_agencies_never_meet(pocket, a):
    s = pocket["s"]; ours, theirs = {r["k"] for r in rows(a, "select distinct patient_id k from part where patient_id is not null")}, {r["k"] for r in rows(s, "select distinct patient_id k from part where patient_id is not null")}
    assert s["db"] != a["db"] and not ours & theirs and Person(a, "cody", a["founder_password"]).get("/patients/PK-001").status_code in (403, 404) and boss(pocket).get("/patients/MU-0001").status_code in (403, 404)
    with pytest.raises(psycopg.OperationalError), psycopg.connect(host=a["host"], port=a["port"], dbname=a["db"], user=s["app"], password=s["app_password"]): pass          # one agency's login can't open the other's database

def test_only_the_founder_and_an_administrator_bring_records_in(a):
    for r in rows(a, "select distinct on (role) role, login from person where kind = 'person' and login is not null and role not in ('Founder', 'Administrator') order by role, person_id"):
        p = Person(a, r["login"], a["staff_password"]); assert [p.get("/admin/migrations/1").status_code, p.get("/admin/migrations/1/mapping").status_code, p.get("/admin/migrations/1/not-read.csv").status_code] == [403] * 3 and {p.post(f"/admin/migrations/1/{x}").status_code for x in ("settle", "count", "live")} == {403}, r["role"]

def test_a_file_that_isnt_what_its_own_list_says_stops_the_import(pocket, tmp_path):
    f = write(tmp_path / "bad", THEIRS); p = os.path.join(f, "files", "people.csv"); t = open(p).read().replace("Pocketson", "Somebody", 1); open(p, "w").write(t)
    with pytest.raises(connector.No, match="people"): connector.bring(pocket["s"], connector.Mapping("pocket"), connector.Export(f), log=lambda t: None)

def test_the_nurse_review_draws_once_and_says_nobody_has_done_it(pocket):
    p, s = boss(pocket), pocket["s"]; t = p.text("/admin/migrations/1/review"); assert "Nobody has done this yet" in t; p.post("/admin/migrations/1/review/draw"); l = as_(s, "CODY", "select body from record where source = 'flag-draw'")
    if not l: assert "no open flags" in said(p.post("/admin/migrations/1/review/draw")); return
    f = l[0]["body"]["flags"]; assert len({x["key"] for x in f}) == len(f) == min(100, l[0]["body"]["of"]); assert "drawn already" in said(p.post("/admin/migrations/1/review/draw")) and as_(s, "CODY", "select count(*) n from record where source = 'flag-draw'")[0]["n"] == 1
    assert "Nobody has done this yet" in p.text("/admin/migrations/1/review"); draw = as_(s, "CODY", "select record_key k from record where source = 'flag-draw'")[0]["k"]; o = dict(draw=draw, flag=f[0]["key"], name="A Test", license="RN", says="real", words="Only a test")
    assert "didn't build FAITH" in said(p.post("/admin/migrations/1/review/answer", **o)) and not as_(s, "CODY", "select 1 from record where source = 'flag-answer'")
    assert "Saved" in said(p.post("/admin/migrations/1/review/answer", **o, outside="1")); t = p.text("/admin/migrations/1/review"); assert f"1 of {len(f)} answered" in t and "A Test, RN" in t and not re.search(r"\b(caught|missed)\b.{0,20}\d", re.sub("<[^>]+>", " ", t), re.I)
    assert "isn't one of the ones drawn" in said(p.post("/admin/migrations/1/review/answer", **{**o, "flag": "made|up"}, outside="1"))

def test_juniper_shoals_mapping_holds_together_and_keeps_none_of_its_records():
    was, connector.HERE = connector.HERE, REAL; m = connector.Mapping("juniper-shoals"); connector.HERE = was; assert len(m.tables) == 69 and all(r["why"] for r in m.tables.values() if r["use"] != "read" or r["since"]); known = {**store.FIELDS}
    for r in m.records: assert not (extra := {f["field"] for f in m.fields[r["part"]]} - known.get(r["record"], {f["field"] for f in m.fields[r["part"]]})), extra
    here = os.path.join(connector.__file__.rsplit("/", 1)[0], "mappings", "juniper-shoals"); t = "".join(open(os.path.join(here, f), encoding="utf-8").read() for f in os.listdir(here)); assert len(t) < 60000 and not re.search(r"\b(JS|JUN)-?\d{3,}", t)
