# parallel: 8
import csv, filecmp, glob, json, os, re, subprocess, sys
from datetime import datetime, timedelta
import psycopg, pytest
from faith import settings, db, web, loader, timing, ai, access, schema
from conftest import Person

DATA = os.path.join(schema.ROOT, "data", "made-up-agency"); APP = os.path.join(os.path.dirname(__file__), "..")
def q(s, sql, *v, who="owner"):
    with db.connect(s, who) as c: return c.execute(sql, v).fetchall()
def dates(x): return re.findall(r"\d{4}-\d\d-\d\d", x)

# 1. The same agency every time
def test_same_data_every_time(tmp_path):
    out = [str(tmp_path / x) for x in "ab"]
    for o in out: subprocess.run([sys.executable, "-I", DATA + "/build/generate.py", o], check=True, capture_output=True)
    names = [os.path.relpath(os.path.join(d, f), out[0]) for d, _, fs in os.walk(out[0]) for f in fs]
    assert len(names) > 60 and not [n for n in names if not filecmp.cmp(f"{out[0]}/{n}", f"{out[1]}/{n}", False) or not filecmp.cmp(f"{out[0]}/{n}", f"{DATA}/{n}", False)]
    assert subprocess.run([sys.executable, "-I", DATA + "/build/verify.py", out[0]], capture_output=True).returncode == 0

# 2. Everything is loaded
def test_every_record_is_there(a):
    want = {}
    for d in loader.MAY_READ:
        for p in glob.glob(f"{DATA}/{d}/*"):
            n = os.path.basename(p).rsplit(".", 1)[0]; n = n.split("-", 1)[1] if d == "patients" else n
            with open(p, newline="") as h: want[n] = want.get(n, 0) + (sum(1 for _ in csv.DictReader(h)) if p.endswith("csv") else sum(1 for _ in h))
    got = {r["source"]: r["n"] for r in q(a, "select source, count(distinct record_key) n from part where batch_id = 1 group by source")}
    assert got == want and sum(got.values()) == 132346 and got["patients"] == 1000
    assert q(a, "select count(*) n from record where source='visits' and body->>'status'='done'")[0]["n"] == 21676

def test_no_fact_changed_on_the_way_in(a):
    """Put every record back together at the end of time and compare it with its file, field by field."""
    now = {(r["source"], r["record_key"]): r["body"] for r in q(a, "select source, record_key, merged(body order by known_at, part_id) body from part where batch_id = 1 group by 1, 2")}
    bad = n = 0
    for src, pat in (("visits", "patients/*-visits.jsonl"), ("orders", "patients/*-orders.jsonl"), ("documents", "patients/*-documents.jsonl"), ("patients", "patients/*-patients.jsonl"), ("assessments", "patients/*-assessments.jsonl"),
                     ("claims", "operations/claims.jsonl"), ("referrals", "operations/referrals.jsonl"), ("authorizations", "operations/authorizations.jsonl"), ("hospital-stays", "operations/hospital-stays.jsonl")):
        for f in glob.glob(f"{DATA}/{pat}"):
            for l in open(f):
                r = json.loads(l); r.pop("made_up"); g = now[(src, r[loader.KEYS[src]])]; n += 1
                bad += any(g.get(k) != v for k, v in r.items())
    assert n > 55000 and bad == 0

def test_the_35_shared_records(a):
    want = {schema.table(k): {f["field"] for f in v} for k, v in schema.contracts().items()}; got = {}
    for r in q(a, "select table_name t, column_name c from information_schema.columns where table_name like 'rec\\_%%'"): got.setdefault(r["t"], set()).add(r["c"])
    assert len(want) == 35 and {k: v - {"row_id", "known_at"} for k, v in got.items()} == want

# 3. The clock
@pytest.mark.parametrize("day", ["2026-02-02", "2026-03-10", "2026-06-15", "2026-09-30"])
def test_nothing_later_shows(cody, a, day):
    cody.post("/clock", day=day, time="23:59")
    with db.as_person(a, "CODY") as c:
        rows = c.execute("select source, record_key, known_at, body from part").fetchall()
        merged = c.execute("select count(*) n from record").fetchone()["n"]
    now = datetime.fromisoformat(day + "T23:59:00"); assert rows and merged and all(r["known_at"] <= now for r in rows)
    assert not [x for r in rows for x in timing.leaks(r["source"], max(r["known_at"], timing.ALWAYS + timedelta(1)) if r["known_at"] != timing.ALWAYS else now, r["body"])]
    truth = {d["doc_id"] for f in glob.glob(DATA + "/patients/*-documents.jsonl") for l in open(f) if (d := json.loads(l))["known_at"][:10] <= day}
    assert truth <= {r["record_key"] for r in rows if r["source"] == "documents"}
    later = {d["doc_id"] for f in glob.glob(DATA + "/patients/*-documents.jsonl") for l in open(f) if (d := json.loads(l))["known_at"][:10] > day}; assert not later & {r["record_key"] for r in rows}

def test_june_16_brings_its_own_news(cody, a):
    see = lambda: {(r["source"], r["record_key"], r["known_at"]) for r in q_as(a, "CODY", "select source, record_key, known_at from part")}
    before = see(); cody.post("/clock", day="2026-06-16", time="23:59"); after = see()
    new = after - before; assert new and not before - after and all(x[2].date().isoformat() == "2026-06-16" for x in new)

def test_a_decision_does_not_show_before_it_is_made(cody, a):
    r = next(json.loads(l) for l in open(DATA + "/operations/referrals.jsonl") if json.loads(l)["decision"] == "Declined")
    t = datetime.fromisoformat(r["received_at"]) + timedelta(minutes=1); cody.post("/clock", day=t.date().isoformat(), time=t.strftime("%H:%M"))
    page = cody.text("/patients/" + r["patient_id"]) + cody.text(f"/patients/{r['patient_id']}?tab=records&show=referrals"); assert "Waiting" in page and r["referral_id"] and "Declined" not in page and r["decline_reason"] not in page
    d = datetime.fromisoformat(r["decided_at"]) + timedelta(minutes=1); cody.post("/clock", day=d.date().isoformat(), time=d.strftime("%H:%M"))
    assert r["decline_reason"] in cody.text(f"/patients/{r['patient_id']}?tab=records&show=referrals").replace("&#39;", "'")

def q_as(s, person, sql, *v):
    with db.as_person(s, person) as c: return c.execute(sql, v).fetchall()

# 4. Two agencies, one codebase
def test_neither_agency_can_reach_the_other(a, b, cody):
    for x, y in ((a, b), (b, a)):
        for who in ("app", "owner"):
            with pytest.raises(psycopg.OperationalError): psycopg.connect(host=y["host"], port=y["port"], dbname=y["db"], user=x[who], password=x[who + "_password"])
            with pytest.raises(psycopg.OperationalError): psycopg.connect(host=y["host"], port=y["port"], dbname=y["db"], user=y[who], password=x[who + "_password"])
    for sql in ("create extension dblink", "create extension postgres_fdw", "copy part to program 'cat'", "copy part from '/etc/passwd'", f"select * from {b['db']}.public.part", f"set role {b['app']}", "select pg_read_file('/etc/passwd')"):
        for who in ("app", "owner"):
            with pytest.raises(psycopg.Error):
                with db.connect(a, who) as c: c.execute(sql)
    assert a["session_key"] != b["session_key"] and a["app_password"] != b["app_password"]

def test_a_sign_in_from_one_is_nothing_in_the_other(a, b, cody):
    other = web.make(b["slug"]).test_client(); other.set_cookie("faith_session", cody.c.get_cookie("faith_session").value)
    assert other.get("/patients/MU-0022").headers["Location"] == "/sign-in"
    assert Person(b, "cody", a["founder_password"]).r.status_code == 401

def test_same_number_different_person(a, b):
    n = lambda s: {r["record_key"]: (r["l"], r["f"]) for r in q(s, "select record_key, body->>'last' l, body->>'first' f from part where source='patients' and body ? 'last'")}
    x, y = n(a), n(b); both = [k for k in x if k in y and k != "MU-0001"]
    assert len(both) > 900 and sum(x[k] != y[k] for k in both) > 900
    assert a["db"] != b["db"] and not q(a, "select 1 from part where body::text like %s limit 1", "%" + " ".join(reversed(y[next(k for k in both if x[k] != y[k] and y[k] not in x.values())])) + "%")

# 5. The answer key
def test_the_answer_key_is_refused(a, cody):
    for p in ("answer-key/planted-mistakes.jsonl", "agency/../answer-key/noise.jsonl", "exam/case-form.csv", "../../registers/INVENTIONS.csv", "/etc/passwd"):
        with pytest.raises(loader.Refused): loader.safe(DATA, p)
    for u in ("/static/../../../data/made-up-agency/answer-key/noise.jsonl", "/static/%2e%2e/%2e%2e/%2e%2e/data/made-up-agency/answer-key/noise.jsonl", "/answer-key", "/data/made-up-agency/answer-key/noise.jsonl"):
        assert cody.get(u).status_code == 404
    keys = {json.loads(l)["what_is_wrong"] for l in open(DATA + "/answer-key/planted-mistakes.jsonl")}
    held = " ".join(r["t"] for r in q(a, "select body::text t from part")); assert len(keys) > 10 and not [k for k in keys if k in held]

def test_no_part_of_faith_opens_it():
    for f in glob.glob(APP + "/faith/**/*.py", recursive=True):
        t = open(f).read(); assert "answer-key" not in t and "answer_key" not in t, f

def test_a_link_to_the_key_is_refused(tmp_path):
    (tmp_path / "agency").mkdir(); os.symlink(DATA + "/answer-key/noise.jsonl", tmp_path / "agency" / "staff.csv")
    with pytest.raises(loader.Refused): loader.safe(str(tmp_path), "agency/staff.csv")

# 6. The log
def test_read_change_and_refusal_are_logged(a, staff):
    n = q(a, "select coalesce(max(log_id),0) n from log")[0]["n"]; i = staff("Intake nurse", "North")
    pid = q_as(a, i.row["person_id"], "select record_key k from record where source='patients' order by 1 limit 1")[0]["k"]
    assert i.get("/patients/" + pid).status_code == 200
    assert i.post(f"/patients/{pid}/change", field="phone", value="555-0199").status_code == 302 and "555-0199" in i.text("/patients/" + pid)
    assert i.get("/log").status_code == 403 and i.post("/clock", day="2026-07-01").status_code == 403
    got = [(r["did"], r["patient_id"], r["person_id"]) for r in q(a, "select * from log where log_id > %s and at is not null and clock_at is not null", n)]
    for want in (("read", pid), ("changed", pid), ("refused", None)): assert (*want, i.row["person_id"]) in got

def test_the_log_and_the_records_cannot_be_rewritten(a):
    for who in ("app", "owner"):
        for sql in ("update log set what='x'", "delete from log", "update part set body='{}'"):
            with pytest.raises(psycopg.Error):
                with db.connect(a, who) as c: c.execute(sql)
    with pytest.raises(psycopg.Error):
        with db.connect(a) as c: c.execute("delete from part")

# 7. AI cost
def test_ai_tells_then_stops_at_the_right_call(a, cody):
    with db.as_person(a, "CODY") as c: c.execute("select ai_set_limits(1, 2)")
    made = []; m = "test-" + os.urandom(4).hex()
    told = lambda: len(q(a, "select 1 from notice where words like %s and words like 'AI use%%'", f"%{m}%"))
    try:
        for i in range(1, 11):
            if i <= 8:
                ai.call(a, "CODY", "test", "none", 0.25, lambda: made.append(i), month=m); assert told() == (i >= 4)
            else:
                with pytest.raises(ai.Stopped): ai.call(a, "CODY", "test", "none", 0.25, lambda: made.append(i), month=m)
        assert made == list(range(1, 9)) and "$2.00" in cody.text("/ai")
    finally:
        with db.as_person(a, "CODY") as c: c.execute("select ai_set_limits(75, 90)")
    with pytest.raises(psycopg.Error): q_as(a, "EMP-001", "select ai_set_limits(1000, 1000)")

def test_ai_limit_holds_when_calls_come_at_once(a):
    from concurrent.futures import ThreadPoolExecutor
    m = "rush-" + os.urandom(4).hex()
    def go(_):
        try: ai.call(a, "CODY", "rush", "none", 20, lambda: 1, month=m); return 1
        except ai.Stopped: return 0
    with ThreadPoolExecutor(12) as p: assert sum(p.map(go, range(12))) == 4

# Who can see what
def test_a_nurse_sees_only_her_patients_and_no_money(a, staff, cody):
    n = staff("RN", "North"); mine = {r["patient_id"] for r in q_as(a, n.row["person_id"], "select distinct patient_id from part where patient_id is not null")}
    team = {r["patient_id"] for r in q(a, "select patient_id from care_team where staff_id=%s and from_at <= '2026-06-15 23:59'", n.row["person_id"])}
    assert mine and mine <= team
    other = q(a, "select patient_id from care_team where patient_id <> all(%s) limit 1", list(team))[0]["patient_id"]; assert n.get("/patients/" + other).status_code == 404
    for p in sorted(mine)[:15]: assert not re.search(r"cents|Claims \(", n.text("/patients/" + p), re.I)
    assert not q_as(a, n.row["person_id"], "select 1 from part where source in ('claims','ledger','payroll-weeks','staff')")

def test_every_role_sees_only_what_it_should(a, cody):
    with db.connect(a, "owner") as c: people = c.execute("select distinct on (role) person_id, role, branch from person where kind='person' order by role, person_id").fetchall()
    assert len(people) == 30
    for p in people:
        got = q_as(a, p["person_id"], "select source, array_agg(distinct branch) b from part group by source"); rules = access.RULES[p["role"]]
        assert {r["source"] for r in got} <= set(rules)
        for r in got:
            if rules[r["source"]] == "branch": assert r["b"] == [p["branch"]], (p["role"], r)
    assert not q_as(a, "NOBODY", "select 1 from part") and not q(a, "select 1 from part", who="app")

def test_sign_in_and_forms_hold(a, staff):
    web.fails.clear(); c = web.make(a["slug"]).test_client()
    assert c.get("/patients").headers["Location"] == "/sign-in"
    for i in range(5): assert c.post("/sign-in", data=dict(login="cody", password="no")).status_code == 401
    assert c.post("/sign-in", data=dict(login="cody", password=a["founder_password"])).status_code == 401; web.fails.clear()
    n = staff("RN"); assert n.c.post("/sign-out", data={}).status_code == 403 and n.post("/be", person="CODY").status_code == 403
    assert n.get("/patients?q=%27%3B+drop+table+part%3B--").status_code == 200 and "<script>" not in n.text("/patients?q=<script>")

def test_working_as_someone_else(cody, a):
    r = q(a, "select person_id, name from person where role='AIDE' order by 1 limit 1")[0]; cody.post("/be", person=r["person_id"])
    t = cody.text("/more"); assert r["name"] in t and "Go back to being Cody Burgamy" in t and cody.get("/log").status_code == 403
    cody.post("/be", person="CODY"); assert cody.get("/log").status_code == 200

# The screens
def test_every_screen_opens_for_every_role(a, cody):
    with db.connect(a, "owner") as c: people = c.execute("select distinct on (role) person_id, role from person where kind='person' order by role, person_id").fetchall()
    for p in people:
        cody.post("/be", person=p["person_id"]); own = q_as(a, p["person_id"], "select min(patient_id) k from part where source='patients'")[0]["k"]
        for u in ["/", "/patients", "/new", "/more"] + ([f"/patients/{own}", f"/patients/{own}?tab=timeline"] if own else []):
            r = cody.get(u); assert r.status_code == 200, (p["role"], u)
            assert p["role"] in access.SEES_MONEY or "$" not in r.get_data(as_text=True), (p["role"], u)
    cody.post("/be", person="CODY")

def test_every_kind_of_record_opens(cody):
    cody.post("/clock", day="2026-11-30", time="23:59")
    for pid in ("MU-0001", "MU-0022", "MU-0931"):
        for s in set(re.findall(r"show=([a-z-]+)", cody.text("/patients/" + pid))):
            r = cody.get(f"/patients/{pid}?tab=records&show={s}"); assert r.status_code == 200, (pid, s)

def test_a_gauge_opens_its_patients(cody):
    for u in ("/list/visits", "/list/orders", "/list/late"):
        t = cody.text(u); assert cody.get(u).status_code == 200 and "/patients/MU-" in t
    n = int(re.search(r"(\d+) need a signature", cody.text("/")).group(1)); assert cody.text("/list/orders").count('class="item"') == n

def test_the_morning_schedule_gives_nothing_away(cody, a):
    cody.post("/clock", day="2026-06-16", time="06:00")
    rows = q_as(a, "CODY", "select body from part where source='visits' and body->>'date'='2026-06-16'"); assert len(rows) > 100
    assert all(r["body"]["status"] == "scheduled" and not r["body"].get("start") and not r["body"].get("missed_reason") and r["body"]["visit_type"] not in timing.UNPLANNED | {"NOT_ADMITTED"} for r in rows)
