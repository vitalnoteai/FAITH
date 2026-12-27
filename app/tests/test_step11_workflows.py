# parallel: 3
"""The last part of HH-728, a new step in intake with no code, and the four workflow pages (WF01 to WF04). Nothing here writes to the answer key or reads it."""
import datetime as dt, hashlib, io, json, re
import psycopg, pytest
from faith import access, db, engine, steps, store
from faith.engine import own
from faith.rules import library
from test_step3_desk import clock, count, drop, one, pdf, practice, said, sheet, slots, text
from test_step11_adding import adding_flags, as_, last_batch, mark, rows

D, FLOW = "/workflows/referral-intake", "referral-intake"
ALL = [c["id"] for c in steps.cases()[0]["cases"]]
STEP = dict(name="Call the pharmacy", asks="Call the pharmacy and ask what was filled last.", closes="The list they read out, on the referral.", owner="Intake nurse", backup="Intake coordinator", amount="1", unit="business days", start="referral", holds="nothing", again="yes", branch="", source="Cody Burgamy, June 2, 2026")
POLICY = "MADE UP\nIntake policy\n\n1. The intake coordinator shall send the welcome letter within 3 days of the referral.\n2. The intake nurse must call the pharmacy within 1 business day and write down what was filled last.\n3. The first visit must happen within 72 hours of the referral.\n4. Staff may skip the callback when the office is busy.\nWe review this page once a year."

@pytest.fixture(autouse=True)
def as_it_was(a, cody):
    """Each test starts at the end of June 15 with no step of ours and no draft, and what it put in comes back out. No test leans on the one before it."""
    clock(cody, "2026-06-15", "23:59"); yield
    for b in rows(a, "select batch_id b from addition where kind in ('intake-step', 'rule') and out_at is null order by batch_id desc"):
        with db.as_person(a, "CODY") as c: c.execute("select take_out(%s, 'The test is over')", (b["b"],))
    with db.connect(a, "owner") as c: c.execute("delete from set_aside where part_id in (select part_id from part where source like 'workflow-%')"); c.execute("delete from part where source like 'workflow-%'")

def put_in(p, day="2026-06-02", **change): return p.post("/practice/add/intake-step/save", **{**STEP, "starts": day, **change})
def mine(a, rid): return {r["body"]["step"]: r["body"] for r in rows(a, "select body from worked_out where source = 'referral-step' and body->>'referral' = %s", rid)}
def came(p, last="Quillby", first="Ada", **k): return drop(p, sheet(first, last, **k)).headers["Location"].split("/")[-1]
def panel(page): return text(page[page.index('id="own"'):].split("Can we take this patient")[0]) if 'id="own"' in page else ""
def before_(a): return rows(a, "select coalesce(max(version), 0) v from library where kind = 'intake step' and item_id = 'call-the-pharmacy'")[0]["v"]
def lib(a):
    with db.connect(a, "owner") as c: return library.read(c)
def drafted(p, **change):
    """A draft with one good step in it."""
    assert said(p.post("/workflows/draft", flow=FLOW, why="Ask sooner")).startswith("WFD-"); r = p.post(f"{D}/step", **{**STEP, **change}); assert "is in the draft" in said(r), said(r); return rows(a_(p), "select max(record_key) k from part where source = 'workflow-draft'")[0]["k"]
def a_(p): return p.s
def ran(p, pick=ALL): r = p.post(f"{D}/run", case=pick); return re.search(r"RUN-\d+", said(r))[0], said(r)
def published(q, boss, day="2026-06-02", **change):
    drafted(q, **change); run, _ = ran(q); assert "Your yes is on it" in said(boss.post(f"{D}/yes", run=run, note="Read all eight.")); r = boss.post(f"{D}/publish", starts=day); assert "It counts for referrals" in said(r), said(r); return last_batch(q.s)
def source(p, body=POLICY, name="Intake policy", kind="A policy", by="Cody Burgamy", yes="yes", **k):
    r = p.c.post(f"{D}/sources", data=dict(k, csrf=p.csrf, name=name, kind=kind, given_by=by, permission=yes, file=(io.BytesIO(body if isinstance(body, bytes) else body.encode()), "p.txt")), content_type="multipart/form-data"); return r, rows(p.s, "select max(record_key) k from part where source = 'workflow-source'")[0]["k"]
def is_(p, piece, what): return said(p.post(f"{D}/sources/{piece}/is", **{"class": what}))
def draft_steps(a): return {r["k"].split(":")[1]: r["b"] for r in rows(a, "select record_key k, body b from record where source = 'workflow-step'") }

# ---- HH-728, the last part: a new step in intake, with no code

def test_HH_728_a_new_step_in_intake_with_no_code(a, cody, staff):
    """Cody adds it on a page. The next referral has it on every referral page, somebody does it, the flags on the first 1,000 say the same, and the batch comes back out."""
    clock(cody, "2026-06-02", "13:05"); before = mark(a); flags = adding_flags(a); assert "A step in intake" in cody.text("/practice/add") and "What it holds until then" in cody.text("/practice/add/intake-step"); v0 = before_(a)
    r = put_in(cody); assert r.status_code == 302, text(r)[-2500:]; b = last_batch(a); page = text(cody.text(f"/practice/batches/{b}")); assert "Call the pharmacy" in page and f"A step in intake, version {v0 + 1}" in page and "Our own steps in intake" in page and "Cody Burgamy" in page
    assert adding_flags(a) == flags; cody.post(f"/practice/batches/{b}/check"); assert "The same" in cody.text(f"/practice/batches/{b}")
    clock(cody, "2026-06-03", "09:00"); rid = came(cody); pid = rid.removeprefix("RFL-"); nurse, helper = staff("Intake nurse", "North"), staff("Intake coordinator", "North")
    assert one(a, "referrals", rid)["branch"] == "North"
    p = panel(nurse.text(f"/operations/referrals/{rid}")); assert "Call the pharmacy" in p and "1 open" in p and "Due Jun 4" in p and "Intake nurse" in p and "It's done" in p and "Holds" not in p
    for u in (f"/referrals/{rid}/checks", f"/referrals/{rid}/clock"): assert "Call the pharmacy" in nurse.text(u), u
    assert "Steps we added" in text(nurse.text(f"/operations/referrals?sel={rid}"))
    got = mine(a, rid)["call-the-pharmacy"]; assert (got["due"], got["state"], got["owner"], got["with_"], got["version"], got["source"]) == ("2026-06-04T23:59", "open", "Intake nurse", "Intake nurse", v0 + 1, STEP["source"])
    line = rows(a, "select body from worked_out where source = 'intake-line' and patient_id = %s and body->>'what' = 'Call the pharmacy'", pid); assert len(line) == 1 and set(line[0]["body"]["jobs"]) == {"Intake nurse", "Intake coordinator"} and line[0]["body"]["by_when"]["at"] == "2026-06-04T23:59"
    u = f"/operations/referrals/{rid}/step/call-the-pharmacy"; assert "Say what you did" in said(nurse.post(u, answer="done", words=""))
    assert "with the intake coordinator now" in said(nurse.post(u, answer="can't tell", words="Nobody picks up.")); assert mine_now(a, rid)["with_"] == "Intake coordinator"; p = panel(helper.text(f"/operations/referrals/{rid}")); assert "Can't tell" in p and "Nobody picks up." in p
    assert "your name on it" in said(helper.post(u, answer="done", words="They read out nine.")); p = panel(nurse.text(f"/operations/referrals/{rid}")); assert "All done" in p and helper.row["name"] in p and "They read out nine." in p
    assert "open again" in said(nurse.post(u, answer="open", words="They rang back.")); assert mine_now(a, rid)["state"] == "open"
    said_ = said(cody.post(f"/practice/batches/{b}/out", why="Trying it out")); assert "is out" in said_, said_
    assert 'id="own"' not in nurse.text(f"/operations/referrals/{rid}") and nurse.get("/account/work").status_code == 200 and "Our own steps on a referral" not in text(nurse.text("/account/work")) and mine_now(a, rid, all=True) == {} and nurse.post(u, answer="done", words="x").status_code == 404
    assert not rows(a, "select 1 from record r where source = 'step-work' and not exists (select 1 from set_aside s join part p using (part_id) where p.record_key = r.record_key)")
    with db.connect(a, "owner") as c: c.execute("insert into set_aside select part_id, 'test', now(), 'CODY' from part where patient_id = %s on conflict do nothing", (pid,)); c.execute("delete from worked_out where patient_id = %s", (pid,))
    clock(cody, "2026-06-02", "13:05"); assert mark(a) == before
def mine_now(a, rid, all=False):
    engine.ensure(a, whole=True); return mine(a, rid) if all else mine(a, rid)["call-the-pharmacy"]

def test_HH_728_the_score_stays_the_same_even_for_patients_who_have_the_step(a, cody):
    """The step goes in in March and the clock goes to June, so some hundreds of the first 1,000 have it. No flag moves, and the claims it holds say so until it comes out."""
    clock(cody, "2026-06-15", "23:59"); before, flags = mark(a), adding_flags(a); clock(cody, "2026-03-02", "09:00"); r = put_in(cody, "2026-03-02", holds="claim"); assert r.status_code == 302, text(r)[-1500:]; b = last_batch(a)
    clock(cody, "2026-06-15", "23:59"); assert adding_flags(a) == flags
    n = rows(a, "select count(distinct patient_id) n from worked_out where source = 'referral-step'")[0]["n"]; assert n > 200, n
    held = [r["body"] for r in rows(a, "select body from worked_out where source = 'claim-check' and exists (select 1 from jsonb_array_elements(body->'checks') x where x->>'id' = 'own' and x->>'state' <> 'ok')")] or [r["body"] for r in rows(a, "select body from worked_out where source = 'claim-check' and body::text like '%Our own steps in intake%'")]
    assert held, "no claim is held"; early = rows(a, "select count(*) n from worked_out w join record r on r.source = 'referrals' and r.record_key = w.body->>'referral' where w.source = 'referral-step' and r.body->>'received_at' < '2026-03-02T09'")[0]["n"]; assert early == 0
    with db.as_person(a, "CODY") as c: c.execute("select take_out(%s, 'As it was')", (b,))
    assert mark(a) == before

@pytest.mark.parametrize("change, says", [(dict(owner=""), "Nobody has it"), (dict(backup=""), "late or nobody can tell"), (dict(backup="Intake nurse"), "stands behind it"), (dict(amount=""), "how long there is"), (dict(amount="1.5"), "whole number"), (dict(closes=""), "what closes it"), (dict(source=""), "where it comes from"), (dict(again=""), "new pages"),
    (dict(name="First visit skipped"), "around a step"), (dict(asks="Call MU-0001 back."), "about one patient"), (dict(name="The first visit"), "already a step"), (dict(owner="Scheduler"), "from the list"), (dict(holds="decision"), "from the list"), (dict(starts="2026-06-01"), ""), (dict(holds="registration", amount="3", unit="business days"), "Friday")])
def test_HH_728_a_step_that_cant_work_saves_nothing_and_says_why(a, cody, change, says):
    clock(cody, "2026-06-02", "13:05"); n = rows(a, "select count(*) n, max(batch_id) b from batch"); day = change.pop("starts", "2026-06-02") if "starts" in change else "2026-06-02"; r = put_in(cody, day, **change); t = text(r)
    assert r.status_code == 400 and "Nothing was saved" in t and says in t, t[:1500]; assert rows(a, "select count(*) n, max(batch_id) b from batch") == n

def test_HH_728_registration_waits_for_a_step_that_holds_it(a, cody, staff):
    clock(cody, "2026-06-02", "09:00"); assert put_in(cody, holds="registration", amount="1", unit="days").status_code == 302; rid = came(cody); pid = rid.removeprefix("RFL-"); desk = staff("Intake nurse", "North"); s = slots(desk.text(f"/operations/referrals/{rid}")); assert "first visit is made" in said(desk.post(f"/operations/referrals/{rid}/accept", slot=s[0]))          # it never holds the yes or the first visit (HH-698)
    e = f"/operations/enrollment/{rid}"; desk.post(e, language="English", phone_kind="Mobile"); page = desk.text(e); assert "Call the pharmacy" in page
    r = said(desk.post(e + "/finish")); assert "Call the pharmacy" in r and not one(a, "patients", pid).get("registered_at"), r
    desk.post(f"/operations/referrals/{rid}/step/call-the-pharmacy", answer="done", words="Nine medicines."); r = said(desk.post(e + "/finish")); assert "Call the pharmacy" not in r, r

def test_HH_728_only_the_founder_puts_one_straight_in_and_only_the_two_jobs_do_it(a, cody, staff):
    clock(cody, "2026-06-02", "09:00"); boss = staff("Administrator"); assert boss.get("/practice/add/intake-step").status_code == 403 and put_in(boss).status_code == 403 and "/workflows" in boss.text("/practice/add")
    with pytest.raises(psycopg.Error, match="Only the founder"):
        with db.as_person(a, boss.row["person_id"]) as c: c.execute("select add_own_step(%s, '2026-06-02', '')", (json.dumps(STEP),))
    for call in ("insert into library(kind, item_id, version, name, says, data) values ('intake step', 'x', 1, 'x', 'x', '{}')", "select add_rule('intake step', 'x', '2026-06-02', 'x', '{}', 'x', 'x', 'x', 'x')"):
        with pytest.raises(psycopg.Error):
            with db.as_person(a, "CODY") as c: c.execute(call)
    put_in(cody); rid = came(cody, "Tolland"); u = f"/operations/referrals/{rid}/step/call-the-pharmacy"; pid = rid.removeprefix("RFL-")
    assert staff("Patient care manager", "North").post(u, answer="done", words="x").status_code == 403 and staff("Scheduler", "North").post(u, answer="done", words="x").status_code == 403 and staff("Intake nurse", "South").post(u, answer="done", words="x").status_code == 404
    for who, step in ((staff("Patient care manager", "North").row["person_id"], "call-the-pharmacy"), (staff("Scheduler", "North").row["person_id"], "call-the-pharmacy"), (staff("Intake nurse", "North").row["person_id"], "not-a-step")):          # and the database says the same thing
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with db.as_person(a, who) as c: store.put(c, "step-work", f"{rid}:{step}", dict(step=step, version=1, answer="done"), pid)
    assert "Change it in Workflows" in cody.text("/admin/obligations/intake-step.call-the-pharmacy") and cody.post("/admin/obligations/intake-step.call-the-pharmacy/version", starts="2026-06-03", says="x").status_code in (302, 403)
    assert rows(a, "select count(*) n from library where kind = 'intake step' and item_id = 'call-the-pharmacy' and library_id not in (select library_id from library_aside)")[0]["n"] == 1

def test_the_due_time_is_counted_the_same_way_twice():
    """Every unit from every hour and day of two weeks, counted by the engine and by a second count that shares nothing with it."""
    for unit in own.UNITS:
        for n in (1, 2, 3, 5, 10):
            for h in range(0, 24 * 14, 7):
                t = dt.datetime(2026, 3, 1, 0, 5) + dt.timedelta(hours=h); r = steps.as_row(dict(step="x", amount=n, unit=unit, start="referral"), dt.date(2026, 1, 1)); got = own.standing(r, t, got=t.isoformat())["due"]; assert dt.datetime.fromisoformat(got) == steps.counted(t.isoformat(), n, unit).replace(second=0), (unit, n, t, got)

# ---- WF01. A new version, a running case, and a rule nobody loosens

def test_WF01_a_running_case_keeps_its_version_and_a_new_one_starts_on_a_day(a, cody, staff):
    clock(cody, "2026-06-02", "09:00"); v0 = before_(a); q, boss = staff("Quality lead"), staff("Compliance lead"); published(q, boss); one_ = came(cody, "Aldermoor"); assert "Version 1" in text(q.text("/workflows"))
    drafted_ = said(q.post("/workflows/draft", flow=FLOW, why="Two days is enough")); assert "WFD-" in drafted_; pid = q.post(f"{D}/step/call-the-pharmacy", **{**STEP, "amount": "2", "unit": "days", "seen": "0"}); assert "Saved in the draft" in said(pid)
    run, _ = ran(q); boss.post(f"{D}/yes", run=run, note="Read it."); assert "Jun 4" in said(boss.post(f"{D}/publish", starts="2026-06-04")); t = text(q.text("/workflows")); assert "Starts Jun 4" in t
    two = came(cody, "Birchfield"); clock(cody, "2026-06-04", "10:00"); three = came(cody, "Candlewick"); engine.ensure(a, whole=True); got = [mine(a, r)["call-the-pharmacy"] for r in (one_, two, three)]
    assert [(x["version"] - v0, x["due"]) for x in got] == [(1, "2026-06-03T23:59"), (1, "2026-06-03T23:59"), (2, "2026-06-06T23:59")]; assert "Version 2" in text(q.text("/workflows"))
    # taken out from June 5: who has it keeps it, and who comes after never gets it
    q.post("/workflows/draft", flow=FLOW, why="We don't need it"); q.post(f"{D}/step/call-the-pharmacy/out"); run, _ = ran(q); boss.post(f"{D}/yes", run=run, note="Read it."); boss.post(f"{D}/publish", starts="2026-06-05"); clock(cody, "2026-06-05", "10:00"); four = came(cody, "Dunmere"); engine.ensure(a, whole=True)
    assert mine(a, four) == {} and mine(a, three)["call-the-pharmacy"]["version"] == v0 + 2 and mine(a, one_)["call-the-pharmacy"]["version"] == v0 + 1

def test_WF01_a_referral_from_the_same_minute_keeps_what_it_had(a, cody, staff):
    """The agency's clock stands still, so a referral and a new version can carry the same minute. The one that was already here stays as it was."""
    clock(cody, "2026-06-02", "09:00"); v0 = before_(a); before = came(cody, "Elmhollow"); put_in(cody); after = came(cody, "Fernleigh"); assert mine_now(a, before, all=True) == {} and mine_now(a, after)["version"] == v0 + 1
    q, boss = staff("Quality lead"), staff("Compliance lead"); q.post("/workflows/draft", flow=FLOW, why="x"); q.post(f"{D}/step/call-the-pharmacy", **{**STEP, "amount": "2"}, seen="0"); run, _ = ran(q); boss.post(f"{D}/yes", run=run, note="ok"); assert "It counts" in said(boss.post(f"{D}/publish", starts="2026-06-02")); later = came(cody, "Gorsewick"); engine.ensure(a, whole=True)
    assert [mine(a, r).get("call-the-pharmacy", {}).get("version") for r in (before, after, later)] == [None, v0 + 1, v0 + 2]

def test_WF01_nobody_takes_out_or_loosens_a_step_that_comes_from_a_rule(a, cody, staff):
    """The board's own test: a mandatory step can't be removed by a local version."""
    q = staff("Quality lead"); drafted(q); ids = {s["id"] for s in steps.of_faith(FLOW, lib(a), dt.date(2026, 6, 15))}; assert {"first-visit", "face-to-face"} <= {s["rule"] for s in steps.of_faith(FLOW, lib(a), dt.date(2026, 6, 15))}
    n = count(a, "select count(*) n from part where source = 'workflow-step'"); step = next(s["id"] for s in steps.of_faith(FLOW, lib(a), dt.date(2026, 6, 15)) if s["rule"] == "first-visit")
    for i in (step, sorted(ids - {step})[0]):
        for u, f in ((f"{D}/step/{i}/out", {}), (f"{D}/step/{i}", {**STEP, "name": "Whenever", "amount": "9", "unit": "days"}), (f"{D}/step/{i}/owner", dict(owner="Intake nurse", backup="Intake coordinator")), (f"{D}/step/{i}/undo", {}), (f"{D}/step/{i}/in", {})): assert q.post(u, **f).status_code == 403, u
    assert count(a, "select count(*) n from part where source = 'workflow-step'") == n and rows(a, "select 1 from log where did = 'refused' and what = 'Changing a step that comes from a rule' limit 1")
    t = q.text(f"{D}/design?step={step}"); assert "Nobody takes this out here" in t and "48 hours" in t and f'action="{D}/step/{step}' not in t and "42 CFR 484.55" in t
    assert "already a step called" in said(q.post(f"{D}/step", **{**STEP, "name": "The first visit"}))

def test_WF01_every_workflow_is_one_FAITH_runs_and_says_where_each_step_comes_from(a, staff):
    q = staff("Quality lead"); l = lib(a); on = dt.date(2026, 6, 15); known = steps.decided(); t = text(q.text("/workflows"))
    for flow, (title, *_ ) in steps.FLOWS.items():
        assert title in t; got = steps.of_faith(flow, l, on); assert len(got) >= 5
        for s in got:
            assert not s.get("missing") and s["closes"] and s["owner"] and s["backup"] and s["owner"] != s["backup"], s; assert s["limit"] and s["source"] and s["version"] or s["rule"] in known, s
            assert s["owner"] in access.RULES and s["backup"] in access.RULES
        page = q.text(f"/workflows/{flow}/design?view=list"); assert all(s["name"] in text(page) for s in got), flow
    due = next(s for s in steps.of_faith(FLOW, l, on) if s["rule"] == "first-visit"); assert due["due"] == "48 hours" and due["version"] == l.limit("first-visit", on).version          # the number is the library's, not a page's

def test_WF01_what_a_new_rule_touches_and_the_draft_that_rested_on_the_old_one(a, cody, staff):
    q, boss = staff("Quality lead"), staff("Compliance lead"); key = drafted(q); run, _ = ran(q); assert "Your yes" in said(boss.post(f"{D}/yes", run=run, note="Read it.")); was = rows(a, "select workflow_mark(%s) m", key)
    boss.post(f"/admin/obligations/first-visit/version", starts="2026-06-15", amount="24", unit="hours", says="The first visit is within 24 hours of the referral.", source="Made up for a test", where="", words="", why="A test"); assert rows(a, "select workflow_mark(%s) m", key) != was
    t = text(q.text("/workflows")); assert "1 changed" in t; assert "Nobody has said yes to this draft as it is now" in said(boss.post(f"{D}/publish", starts="2026-06-15")) and "Out of date" in q.text(f"{D}/replay") and "24 hours" in text(q.text(f"{D}/design?view=list"))

def test_WF01_filters_and_a_draft_from_the_library(a, staff):
    q = staff("Quality lead"); assert "Say what you want to change" in said(q.post("/workflows/draft", flow=FLOW, why="  ")); assert q.post("/workflows/draft", flow="claim", why="x").status_code == 404
    assert "WFD-" in said(q.post("/workflows/draft", flow=FLOW, why="x")) and "already open" in said(q.post("/workflows/draft", flow=FLOW, why="y")); f = lambda qs: re.findall(r'data-href="/workflows\?flow=([\w-]+)"', q.text("/workflows?" + qs)); assert f("mode=draft") == [FLOW] and FLOW not in f("mode=place") and len(f("mode=place")) == 5 and f("rule=Cody's decisions") == ["messages", "visit-follow-up"] and len(f("")) == 6
    assert "Say why" in said(q.post(f"{D}/drop", why="")); assert "is closed" in said(q.post(f"{D}/drop", why="Not now")) and "No draft" in text(q.text("/workflows")) and count(a, "select count(*) n from part where source = 'workflow-draft'") == 2

# ---- WF02. What a source says

def test_WF02_a_policy_is_read_by_plain_code_and_a_person_says_what_each_line_is(a, staff):
    q = staff("Quality lead"); r, key = source(q); assert "4 lines that read like steps" in said(r); t = text(q.text(f"{D}/sources?source={key}")); assert "no recording, no video and no AI" in t
    for w in ("within 3 days of the referral", "Page 1, line 5", "The rule is stricter", "48 hours", "way around a step", "4 to look at"): assert w in t, w
    drafted(q); assert "isn't here, or nobody has said" in said(q.post(f"{D}/line/{key}:001")) and "isn't here" in said(q.post(f"{D}/line/{key}:099")); assert "Choose what it is" in is_(q, f"{key}:001", "whatever")
    assert "way around a step" in is_(q, f"{key}:004", "required") and "more time can't be" in is_(q, f"{key}:003", "required"); is_(q, f"{key}:004", "observed"); is_(q, f"{key}:003", "observed"); assert "way around a step" in said(q.post(f"{D}/line/{key}:004")) and "more time than the rule" in said(q.post(f"{D}/line/{key}:003"))
    is_(q, f"{key}:001", "required"); assert "exact words" in said(q.post(f"{D}/line/{key}:001")); s = draft_steps(a)["send-the-welcome-letter"]; assert (s["words"], s["owner"], s["amount"], s["unit"], s["source"], s["piece"]) == ("The intake coordinator shall send the welcome letter within 3 days of the referral.", "Intake coordinator", 3, "days", "Intake policy, page 1, line 4", f"{key}:001")
    assert "already" in said(q.post(f"{D}/line/{key}:001")); is_(q, f"{key}:002", "unknown"); assert "Nobody can tell" in said(q.post(f"{D}/line/{key}:002")); assert "nobody could tell about" in text(q.text(f"{D}/design"))

def test_WF02_a_pdf_a_process_map_and_typed_steps_and_which_branch(a, staff):
    q = staff("Quality lead"); r, key = source(q, pdf([POLICY]), name="The same, as a PDF"); assert "4 lines" in said(r), said(r)
    r = q.post(f"{D}/sources", name="A map", kind="A process map", given_by="Cody", permission="yes", text="Packet comes in -> Call the family -> Write it down"); assert "3 lines" in said(r)
    r = q.post(f"{D}/sources", name="How North does it", kind="Steps somebody typed", given_by="Cody", permission="yes", branch="North", text="Ring the pharmacy\n\nPut the list on the referral"); assert "2 lines" in said(r); key = rows(a, "select max(record_key) k from part where source = 'workflow-source'")[0]["k"]
    drafted(q); is_(q, f"{key}:001", "observed"); q.post(f"{D}/line/{key}:001"); assert draft_steps(a)["ring-the-pharmacy"]["branch"] == "North" and "North" in text(q.text(f"{D}/sources?source={key}"))
    assert "Read the whole thing" in q.text(f"{D}/sources?source={key}")

@pytest.mark.parametrize("body, says", [(b"", "empty"), (b"PK\x03\x04\xff\xfe", "can't read that file"), (b"%PDF-1.4 broken", "couldn't open that PDF"), (b"x" * (steps.BYTES + 1), "too big"), (b"<html>hi</html>", "can't read that file"), ("Call Ada Quill at noon. DOB: 03/04/1950", "about a patient"), (None, "about a patient")])
def test_WF02_what_it_cant_or_mustnt_read_is_kept_nowhere(a, staff, body, says):
    """A chart sent by mistake is held nowhere, and neither is its name in the log."""
    q = staff("Quality lead"); n = count(a); top = count(a, "select max(log_id) n from log"); r, _ = source(q, practice() if body is None else body); assert says in said(r), said(r); assert count(a) == n
    log = " ".join(str(dict(x)) for x in rows(a, "select * from log where log_id > %s", top)); assert "refused" in log and "Quill" not in log and "Stonebraker" not in log and "1950" not in log

def test_WF02_no_permission_or_no_words_holds_the_source_and_offers_to_type_it(a, staff):
    q = staff("Quality lead")
    for kw in (dict(yes=""), dict(by="")): r, key = source(q, **kw); assert "It's held" in said(r) and count(a, "select count(*) n from part where source in ('workflow-words', 'workflow-piece')") == 0; t = text(q.text(f"{D}/sources?source={key}")); assert "Held, no permission" in t and "Type the steps instead" in t
    r, key = source(q, pdf([""])); assert "found no words in it" in said(r) and "Held, no words" in text(q.text(f"{D}/sources?source={key}"))
    assert "Say what it is" in said(source(q, name="")[0])
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        with db.as_person(a, q.row["person_id"]) as c: k = c.execute("select max(record_key) k from record where source = 'workflow-source' and body->>'permission' = 'none'").fetchone()["k"]; store.put(c, "workflow-words", f"{k}:p1", dict(page=1, text="x"))

def test_WF02_permission_taken_back_and_nothing_from_it_reaches_the_map(a, staff):
    """The board's own test."""
    q = staff("Quality lead"); drafted(q); _, key = source(q); is_(q, f"{key}:001", "required"); is_(q, f"{key}:002", "required"); q.post(f"{D}/line/{key}:001"); assert "Send the welcome letter" in q.text(f"{D}/design")
    u = f"{D}/sources/{key}/back"; assert "why" in said(q.post(u, why="")).lower() and "Taken back" in said(q.post(u, why="They changed their mind"))
    for v in ("", "?view=list"): t = q.text(f"{D}/design{v}"); assert "welcome letter" not in t and "write down what was filled last" not in t and "Call the pharmacy" in t
    t = text(q.text(f"{D}/sources?source={key}")); assert "Permission was taken back" in t and "within 3 days" not in t; assert set(draft_steps_now(a, q)) == {"call-the-pharmacy"}
    assert q.post(f"{D}/line/{key}:002").status_code == 302 and "isn't here" in said(q.post(f"{D}/line/{key}:002")) and is_404(q, f"{D}/sources/{key}:002/is")
    for src, k, b in (("workflow-piece", f"{key}:050", dict(words="x")), ("workflow-words", f"{key}:p1", dict(text="x")), ("workflow-step", f"{rows(a, 'select max(record_key) k from part where source = %s', 'workflow-draft')[0]['k']}:sneaked", dict(step="sneaked", piece=f"{key}:001"))):          # and nobody gets around the page
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with db.as_person(a, q.row["person_id"]) as c: store.put(c, src, k, b)
    assert "no permission here" in said(q.post(u, why="again")) and rows(a, "select count(*) n from part where source = 'workflow-words'")[0]["n"] == 1          # set aside, and not deleted
def is_404(p, u): return p.post(u, **{"class": "out"}).status_code == 404
def draft_steps_now(a, p):
    with db.as_person(a, p.row["person_id"]) as c: return {r["key"].split(":")[1]: r["body"] for r in store.find(c, "workflow-step")}

def test_WF02_a_page_that_names_a_patient_here_is_never_kept(a, staff):
    q = staff("Quality lead"); x = rows(a, "select body->>'first' f, body->>'last' l from part where source = 'patients' and record_key = 'MU-0001' and body ? 'last'")[0]
    for t in (f"Ask {x['f']} {x['l']} for the key.", f"Call {x['l'].upper()}, {x['f']} at noon"): n = count(a); assert "about a patient" in said(source(q, t)[0]) and count(a) == n
    n = count(a); assert "about a patient" in said(source(q, name=f"{x['f']} {x['l']}")[0]) and count(a) == n; drafted(q); n = count(a); assert "about one patient" in said(q.post(f"{D}/step", **{**STEP, "name": "Call MU-0001"})) and count(a) == n
    for t in ("Pt is an 81 year old man. Call him.", "Born 03/14/1950. Call.", "RE: Pat Example\nCall the office."): assert steps.about_a_person([t]), t
    assert not steps.about_a_person([POLICY]) and not steps.about_a_person(["Referral: call the office within 2 days. Reborn 2 ideas: ask the family.", "Patients aged 65 or older get a call.", "Anyone 80 years old and up is seen first."])

def test_WF02_a_step_in_place_whose_source_was_taken_back_stops_the_next_draft_until_somebody_says(a, cody, staff):
    clock(cody, "2026-06-02", "09:00"); q, boss = staff("Quality lead"), staff("Compliance lead"); _, key = source(q); is_(q, f"{key}:002", "required"); [is_(q, f"{key}:{i}", "out") for i in ("001", "003", "004")]; q.post("/workflows/draft", flow=FLOW, why="x"); q.post(f"{D}/line/{key}:002"); i = "call-the-pharmacy"; seen = rows(a, "select max(part_id) m from part where source = 'workflow-step'")[0]["m"]
    q.post(f"{D}/step/{i}", **{**STEP, "source": "Intake policy, page 1, line 5"}, seen=seen); run, _ = ran(q); boss.post(f"{D}/yes", run=run, note="ok"); assert "It counts" in said(boss.post(f"{D}/publish", starts="2026-06-02")); q.post(f"{D}/sources/{key}/back", why="x"); q.post("/workflows/draft", flow=FLOW, why="y"); assert "was taken back" in text(q.text(f"{D}/design"))
    assert "Saved" in said(q.post(f"{D}/step/{i}", **{**STEP, "source": "Intake policy, page 1, line 5", "amount": "2"}, seen="0")) and "was taken back" in text(q.text(f"{D}/design")); seen = rows(a, "select max(part_id) m from part where source = 'workflow-step'")[0]["m"]          # a new number isn't a new reason
    q.post(f"{D}/step/{i}", **{**STEP, "source": "Marisol Greyling decided, June 2"}, seen=seen); assert "was taken back" not in text(q.text(f"{D}/design")) and not draft_steps(a)[i].get("words")
    q.post(f"{D}/step/{i}/undo"); assert "is out of the draft" in said(q.post(f"{D}/step/{i}/out")) and "Say where it comes from now" not in q.text(f"{D}/design")

def test_WF02_two_sources_that_dont_agree_stay_out_until_one_is_left_out(a, staff):
    q = staff("Quality lead"); drafted(q, name="Something else"); _, one_ = source(q); _, two = source(q, "MADE UP\nThe intake nurse must call the pharmacy within 3 days and write down what was filled last.", name="The old one"); is_(q, f"{one_}:002", "required"); is_(q, f"{two}:001", "required"); t = text(q.text(f"{D}/sources?source={one_}")); assert "Two sources don't agree" in t and "One says 1 business day and the other says 3 days" in t
    assert "don't agree" in said(q.post(f"{D}/line/{one_}:002")); is_(q, f"{two}:001", "out"); assert "exact words" in said(q.post(f"{D}/line/{one_}:002")); assert "Left out" in text(q.text(f"{D}/design"))

# ---- WF03. The map and the list

def test_WF03_no_owner_stops_it_in_the_map_and_in_the_list(a, staff):
    """The board's own test. A step with nobody behind it stops the draft on both, a run can't pass it, and nobody can say yes."""
    q, boss = staff("Quality lead"), staff("Compliance lead"); drafted(q); i = "call-the-pharmacy"; seen = lambda: rows(a, "select max(part_id) m from part where source = 'workflow-step'")[0]["m"]; ok = lambda v: "Publication blocked" not in q.text(f"{D}/design{v}")
    assert ok("") and ok("?view=list"); q.post(f"{D}/step/{i}", **{**STEP, "backup": ""}, seen=seen())
    for v in ("", "?view=list"): t = text(q.text(f"{D}/design{v}")); assert "Publication blocked" in t and "nobody has it when it's late or nobody can tell" in t.lower() and "Assign owner" in t, v
    run, s = ran(q); assert "0 of" in s or "of 8" in s; assert rows(a, "select body->>'result' r from part where record_key = %s", run)[0]["r"] == "unclear" and "isn't ready" in said(boss.post(f"{D}/yes", run=run, note="x"))
    for f, w in ((dict(owner="Intake nurse", backup=""), "Choose two jobs"), (dict(owner="Intake nurse", backup="Intake nurse"), "behind itself"), (dict(owner="Scheduler", backup="Intake nurse"), "Choose two jobs")): assert w in said(q.post(f"{D}/step/{i}/owner", **f))
    assert "is behind them" in said(q.post(f"{D}/step/{i}/owner", owner="Intake nurse", backup="Branch manager")) and ok("") and ok("?view=list")
    a1, a2 = (set(re.findall(r"step=([\w-]+)", q.text(f"{D}/design{v}"))) for v in ("?all=Ten+checks", "?view=list")); assert a1 == a2 and len(a1) == 18          # the same steps in both

def test_WF03_a_job_nobody_holds_in_a_branch_stops_it(a, staff):
    q = staff("Quality lead"); x = [dict(role="Intake nurse", branch=b) for b in ("North", "South", "East")]; s = {**STEP}; assert steps.nobody_there(s, x, ["North", "South", "East", "West"]) == ["West"] and steps.nobody_there({**s, "branch": "North"}, x, ["North", "West"]) == [] and steps.nobody_there(s, x + [dict(role="Intake coordinator", branch="All")], ["West"]) == []

def test_WF03_two_people_on_one_step_see_both_and_one_has_to_choose(a, staff):
    q, d_ = staff("Quality lead"), staff("Director of nursing"); boss = staff("Compliance lead"); drafted(q); i = "call-the-pharmacy"; seen = rows(a, "select max(part_id) m from part where source = 'workflow-step'")[0]["m"]
    q.post(f"{D}/step/{i}", **{**STEP, "amount": "2"}, seen=seen); r = said(d_.post(f"{D}/step/{i}", **{**STEP, "amount": "4"}, seen=seen)); assert "Both versions are here" in r and draft_steps(a)[i]["amount"] == 2
    for v in ("", "?view=list"): t = text(q.text(f"{D}/design{v}")); assert "Two people changed this" in t and "2 business days" in t and "4 business days" in t and "Publication blocked" in t
    assert "Choose which to keep first" in said(q.post(f"{D}/step/{i}", **STEP, seen=seen)); run, _ = ran(q); assert "isn't ready" in said(boss.post(f"{D}/yes", run=run, note="x"))
    key = rows(a, "select record_key k from part where source = 'workflow-clash'")[0]["k"]; assert q.post(f"{D}/clash/{key}", which="both").status_code == 404; assert "stays on file" in said(q.post(f"{D}/clash/{key}", which="mine")) and draft_steps(a)[i]["amount"] == 4 and "Two people changed this" not in q.text(f"{D}/design")
    assert count(a, "select count(*) n from part where source = 'workflow-clash'") == 2 and q.post(f"{D}/clash/{key}", which="mine").status_code == 404

def test_WF03_add_take_out_put_back_undo_and_compare(a, staff):
    q = staff("Quality lead"); drafted(q); i = "call-the-pharmacy"; assert "already a step called" in said(q.post(f"{D}/step", **STEP)) and "Give it a name" in said(q.post(f"{D}/step", **{**STEP, "name": ""}))
    seen = rows(a, "select max(part_id) m from part where source = 'workflow-step'")[0]["m"]; assert "Nothing had changed" in said(q.post(f"{D}/step/{i}", **STEP, seen=seen)); q.post(f"{D}/step/{i}", **{**STEP, "amount": "3"}, seen=seen); t = text(q.text(f"{D}/design")); assert "3 business days from when the referral came in" in t and "Not there" in t
    q.post(f"{D}/step/{i}/undo"); assert draft_steps(a)[i]["amount"] == 1; q.post(f"{D}/step/{i}/out"); assert f"step={i}" not in q.text(f"{D}/design") and "Nothing in it is different" in text(q.text(f"{D}/design"))
    assert q.post(f"{D}/step/nope", **STEP).status_code == 404 and q.post("/workflows/nope/step", **STEP).status_code == 404; q.post(f"{D}/drop", why="x"); assert "No draft is open" in said(q.post(f"{D}/step", **STEP))

# ---- WF04. The draft against the cases

def test_WF04_the_four_hard_cases_are_there_and_a_good_step_comes_out_right(a, staff):
    data, mark_ = steps.cases(); assert {"twice", "nobody", "late", "changed"} <= {c["kind"] for c in data["cases"]}; q = staff("Quality lead"); drafted(q); n = count(a); worked = rows(a, "select count(*) n from worked_out")
    run, s = ran(q); assert "8 of 8" in s and count(a) == n + 1 and rows(a, "select count(*) n from worked_out") == worked          # it wrote down the run and touched nothing else
    b = rows(a, "select body from part where record_key = %s", run)[0]["body"]; assert b["whole"] and b["result"] == "passed" and b["inputs"]["cases"] == mark_ and b["versions"]["first-visit"] and len(b["cases"]) == 8 and all(c["trace"] for c in b["cases"]); t = text(q.text(f"{D}/replay")); assert all(c["name"] in t for c in data["cases"]) and "8 / 8" in t

def test_WF04_the_same_trigger_twice_after_a_new_version_is_still_one(a, cody, staff):
    """The board's own test, on the frozen case and then on the agency itself: the same packet comes again after the version changed."""
    clock(cody, "2026-06-02", "09:00"); q, boss = staff("Quality lead"), staff("Compliance lead"); v0 = before_(a); published(q, boss); rid = drop(cody, practice()).headers["Location"].split("/")[-1]
    q.post("/workflows/draft", flow=FLOW, why="x"); q.post(f"{D}/step/call-the-pharmacy", **{**STEP, "amount": "3"}, seen="0"); run, _ = ran(q); c_ = next(c for c in rows(a, "select body from part where record_key = %s", run)[0]["body"]["cases"] if c["id"] == "RC-03"); assert c_["result"] == "passed" and any("keeps its version" in t["want"] for t in c_["trace"])
    boss.post(f"{D}/yes", run=run, note="ok"); assert "It counts" in said(boss.post(f"{D}/publish", starts="2026-06-03")); clock(cody, "2026-06-03", "11:00"); assert drop(cody, practice()).headers["Location"].endswith(rid); engine.ensure(a, whole=True)
    got = rows(a, "select record_key k, body->>'version' v from worked_out where source = 'referral-step' and body->>'referral' = %s", rid); assert got == [dict(k=f"{rid}:call-the-pharmacy", v=str(v0 + 1))]

@pytest.mark.parametrize("name, break_, case", [("a day too many", lambda m: m.setattr(own, "add", lambda t, n, u, _a=own.add: _a(t, n + 1, u)), "RC-01"), ("a duplicate", lambda m: m.setattr(own, "for_referral", lambda *x, _f=own.for_referral: _f(*x) + _f(*x)), "RC-03"), ("a name FAITH made up", lambda m: m.setattr(steps.intake, "who", lambda *x: dict(first="Pat", last="Example", birth_date="1950-01-01")), "RC-04"),
    ("counted from when it was typed", lambda m: m.setattr(own, "ended", lambda d: "It ended"), "RC-05"), ("done stays done", lambda m: m.setattr(own, "standing", lambda *x, _s=own.standing, **k: _s(*x, **{**k, "pages": ()})), "RC-06"), ("a running case moves", lambda m: m.setattr(own, "first_moment", lambda g: dt.datetime(2030, 1, 1)), "RC-07"), ("a no holds nothing", lambda m: m.setattr(own, "ended", lambda d: None), "RC-08")])
def test_WF04_each_case_catches_what_its_there_for(a, monkeypatch, name, break_, case):
    s = steps.clean(STEP); l = lib(a); old = [steps.as_row(steps.clean({**STEP, "amount": "2"}), dt.date(2026, 1, 5))]; assert all(r["result"] == "passed" for r in steps.replay([s], old, l)), [r for r in steps.replay([s], old, l) if r["result"] != "passed"]
    break_(monkeypatch); got = {r["id"]: r["result"] for r in steps.replay([s], old, l)}; assert got[case] == "failed", (name, got)

def test_WF04_some_cases_dont_count_failed_runs_stay_and_a_change_wants_a_fresh_run_and_a_fresh_yes(a, staff):
    q, boss = staff("Quality lead"), staff("Compliance lead"); drafted(q); run, s = ran(q, ALL[:3]); assert "every one" in s and "isn't ready" in said(boss.post(f"{D}/yes", run=run, note="x")); assert "Pick at least one" in said(q.post(f"{D}/run")); i = "call-the-pharmacy"; seen = lambda: rows(a, "select max(part_id) m from part where source = 'workflow-step'")[0]["m"]
    q.post(f"{D}/step/{i}", **{**STEP, "holds": "registration", "amount": "5"}, seen=seen()); bad, s = ran(q); assert "8 of 8" not in s; t = text(q.text(f"{D}/replay")); assert "It didn't" in t and "Fix this" in t and "Open the step" in t and "didn't pass" in t; assert "isn't ready" in said(boss.post(f"{D}/yes", run=bad, note="x"))
    q.post(f"{D}/step/{i}", **STEP, seen=seen()); good, _ = ran(q); assert "Say what you looked at" in said(boss.post(f"{D}/yes", run=good, note="")) and "Your yes is on it" in said(boss.post(f"{D}/yes", run=good, note="Read it.")); assert "said yes" in text(q.text(f"{D}/replay"))
    q.post(f"{D}/step/{i}", **{**STEP, "amount": "2"}, seen=seen()); assert "Nobody has said yes to this draft as it is now" in said(boss.post(f"{D}/publish", starts="2026-06-15")) and "Out of date" in q.text(f"{D}/replay")
    old = rows(a, "select body from part where record_key = %s", good)[0]["body"]
    with pytest.raises(psycopg.errors.InsufficientPrivilege):          # a yes to the draft as it was, once it's changed
        with db.as_person(a, boss.row["person_id"]) as c: store.put(c, "workflow-yes", "a-late-yes", dict(draft=old["draft"], run=good, mark=old["mark"]))
    with pytest.raises(psycopg.Error, match="Nobody has said yes"):
        with db.as_person(a, boss.row["person_id"]) as c: c.execute("select publish_steps((select max(record_key) from record where source = 'workflow-draft'), '2026-06-15', null)")
    t = text(q.text(f"{D}/replay")); assert all(r in t for r in (run, bad, good)) and "Compare runs" in t and count(a, "select count(*) n from part where source = 'workflow-run'") == 3; assert "Should be" in text(q.text(f"{D}/replay?run={bad}"))

def test_WF04_whoever_wrote_any_of_it_cant_say_yes_and_the_database_agrees(a, staff):
    q, boss, d_ = staff("Quality lead"), staff("Compliance lead"), staff("Director of nursing"); key = drafted(boss); run, _ = ran(q); m = rows(a, "select workflow_mark(%s) m", key)[0]["m"]; assert "You wrote part of this draft" in said(boss.post(f"{D}/yes", run=run, note="x")) and "somebody else says yes" in text(boss.text(f"{D}/replay"))
    assert q.post(f"{D}/yes", run=run, note="x").status_code == 403 and d_.post(f"{D}/yes", run=run, note="x").status_code == 403 and q.post(f"{D}/publish", starts="2026-06-15").status_code == 403; yes = lambda who, **k: dict(draft=key, run=run, mark=m, by=who, **k)
    for who, body in ((boss.row["person_id"], yes(boss.row["person_id"])), (q.row["person_id"], yes(q.row["person_id"])), (staff("Administrator").row["person_id"], dict(yes("x"), mark="made up")), (staff("Administrator").row["person_id"], dict(yes("x"), run="RUN-999"))):
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with db.as_person(a, who) as c: store.put(c, "workflow-yes", f"{run}:{who}", body)
    with pytest.raises(psycopg.errors.InsufficientPrivilege):          # a run is never written over, and never for a draft it wasn't
        with db.as_person(a, q.row["person_id"]) as c: store.put(c, "workflow-run", run, dict(draft=key, mark=m, result="passed", whole=True))
    boss2 = staff("Administrator"); assert "Your yes" in said(boss2.post(f"{D}/yes", run=run, note="Read it.")); assert "can't start before today" in said(boss2.post(f"{D}/publish", starts="2026-06-01")); r = boss2.post(f"{D}/publish", starts="2026-06-15"); assert "It counts" in said(r) and "/practice/batches/" in r.headers["Location"]
    b = last_batch(a); assert "The same" in (boss2.post(f"/practice/batches/{b}/check"), boss2.text(f"/practice/batches/{b}"))[1]; assert "is out" in said(boss2.post(f"/practice/batches/{b}/out", why="Not yet")); assert "draft WFD-" in text(q.text(f"{D}/design")) and not steps.in_force(lib_now(a), dt.datetime(2026, 6, 15, 23, 59))          # and the draft is open again, as it was
def lib_now(a):
    with db.as_person(a, "CODY") as c: return library.read(c)

# ---- Who may do what

PAGES = {"WF01": "/workflows", "WF02": f"{D}/sources", "WF03": f"{D}/design", "WF04": f"{D}/replay"}
def test_every_job_and_every_page(a, staff):
    for role in sorted(access.RULES):
        if role in ("Family", "Referral office") or not rows(a, "select 1 from person where role = %s and login is not null", role): continue
        p = staff(role) if role != "Founder" else None
        if not p or not p.csrf: continue
        may = role in access.DRAFTS
        for sid, u in PAGES.items(): assert p.get(u).status_code == (200 if may else 403), (role, sid)
        for u in ("/workflows/draft", f"{D}/step", f"{D}/run", f"{D}/drop"): assert (p.post(u, flow="x").status_code == 403) is not may, (role, u)
        for u in (f"{D}/yes", f"{D}/publish"): assert (p.post(u).status_code == 403) is (role not in access.APPROVES), (role, u)
    assert set(access.DRAFTS) == {"Founder", "Administrator", "Director of nursing", "Quality lead", "Compliance lead"} and set(access.APPROVES) < set(access.DRAFTS)

def test_every_workflow_opens_on_every_page_and_an_unknown_one_doesnt(a, cody):
    for flow in steps.FLOWS:
        for page in ("sources", "design", "design?view=list", "replay"): assert cody.get(f"/workflows/{flow}/{page}").status_code == 200, (flow, page)
    for page in ("sources", "design", "replay"): assert cody.get(f"/workflows/nope/{page}").status_code == 404
    assert cody.get("/workflows/runs").status_code in (200, 302, 403, 404)

def test_every_button_with_a_draft_open_and_a_step_on_a_referral(a, cody, staff):
    """test_every_button.py walks an agency with no draft in it. This one has a source with lines, a step in place, a step nobody owns, two versions to choose from, runs, and a yes: every link opens, every form has somewhere to go, and pressing any of them empty never breaks."""
    from test_every_button import Page, shape, urlsplit
    q, d_, boss, n = staff("Quality lead"), staff("Director of nursing"), staff("Compliance lead"), staff("Intake nurse", "North"); clock(cody, "2026-06-02", "09:00"); put_in(cody, holds="registration", unit="days"); rid = came(cody, "Harrowgate"); drafted(q, name="Ring the family"); i = "ring-the-family"; seen = lambda: rows(a, "select max(part_id) m from part where source = 'workflow-step'")[0]["m"]
    _, key = source(q); is_(q, f"{key}:001", "required"); q.post(f"{D}/line/{key}:001"); is_(q, f"{key}:002", "observed"); s0 = seen(); pages = ["/workflows", *[f"/workflows?flow={f}" for f in steps.FLOWS], f"{D}/sources?source={key}", f"{D}/design", f"{D}/design?view=list", f"{D}/design?step={i}", f"{D}/design?step=send-the-welcome-letter", f"{D}/design?step=call-the-pharmacy", f"{D}/replay"]; pressed, opened = set(), []
    def look(p, urls):
        urls_ = p.c.application.url_map.bind("localhost")
        for u in urls:
            t = p.text(u); x = Page(t); assert not x.dead and not x.opens - x.ids, (u, x.dead, x.opens - x.ids)
            for l in x.links:
                if l.startswith("#"): assert l[1:] in x.ids, (u, l); continue
                one_ = (p.row["person_id"], shape(l), l.split("#")[1:])
                if one_ in opened or not l.startswith("/") or l.startswith("/static"): continue
                opened.append(one_); r = p.get(l.split("#")[0]); assert r.status_code in (200, 301, 302), (u, l, r.status_code)
                if "#" in l and r.status_code == 200: assert f'id="{l.split("#")[1]}"' in r.get_data(as_text=True), (u, l)
            for f in x.forms: at = urlsplit(f["action"] or u).path; urls_.match(at, method=f["method"].upper()); assert f["method"] == "get" or "csrf" in f["names"], (u, at); pressed.add((p.row["person_id"], f["method"], at))
    look(q, pages); q.post(f"{D}/step/{i}", **{**STEP, "name": "Ring the family", "backup": ""}, seen=seen()); look(q, pages); q.post(f"{D}/step/{i}", **{**STEP, "name": "Ring the family"}, seen=seen()); d_.post(f"{D}/step/{i}", **{**STEP, "name": "Ring them", "amount": "4"}, seen=s0); look(q, pages)
    for r in rows(a, "select record_key k from part where source = 'workflow-clash'"): q.post(f"{D}/clash/{r['k']}", which="theirs")
    q.post(f"{D}/step/send-the-welcome-letter", **{**STEP, "name": "Send the welcome letter"}, seen=rows(a, "select max(part_id) m from part where record_key = (select max(record_key) from part where source = 'workflow-draft') || ':send-the-welcome-letter'")[0]["m"]); q.post(f"{D}/step/call-the-pharmacy/out"); ran(q, ALL[:2]); run, s = ran(q); assert "8 of 8" in s, s; look(boss, [f"{D}/replay"]); boss.post(f"{D}/yes", run=run, note="ok"); look(boss, [f"{D}/replay", *pages])
    look(n, [f"/operations/referrals/{rid}", f"/operations/enrollment/{rid}", f"/referrals/{rid}/checks", f"/referrals/{rid}/clock", f"/operations/referrals?sel={rid}"]); assert len(pressed) > 25, pressed
    who = {p.row["person_id"]: p for p in (q, boss, n)}
    for person, method, at in sorted(pressed):          # pressed with nothing filled in: it says why, and it never falls over
        if at.startswith(("/sign-out", "/clock", "/lens", "/text")): continue
        r = who[person].post(at) if method == "post" else who[person].get(at); assert r.status_code < 500, (at, r.status_code)
