"""How often each kind of flag is right and which may interrupt (HH-671), what the scored run says (HH-715), and the pages for an outage, the log, a release,
a complaint, an incident and a support case. The scored counts are read from app/scorer/results.csv, and nothing here opens the key.
# parallel: 2
# last: what people said about a flag, drills, reviews and cases are written down, and FAITH never takes a record back"""
import csv, html, os, re, sys
from datetime import datetime
import pytest
sys.path.insert(0, os.path.dirname(__file__))
from conftest import Person
from device import Device
from faith import db, engine, line, schema, store
from faith.engine import flags as F
from test_step9_growth import as_, made, main_, page, rows, text, told
NOW = datetime(2026, 6, 16, 10, 30); QUIET = "diagnosis_not_in_doctors_record"; LOUD = "order_never_signed"
OPENS = {"AS02": "/assurance/runs/{run}", "FLK": "/assurance/flags/scores_contradict", "AS03": "/assurance/incidents/now", "AS05": "/assurance/releases/this", "AD10": "/admin/support/new"}
SEVEN = {"Founder", "Administrator", "Compliance lead", "Privacy officer", "Director of nursing", "Quality lead", "Information systems lead"}

@pytest.fixture(scope="module", autouse=True)
def morning(a):
    top = rows(a, "select max(batch_id) b from batch")[0]["b"]; was = rows(a, "select now_at from agency_clock")[0]["now_at"]; rows(a, "update agency_clock set now_at = %s", NOW); engine.ensure(a, whole=True); yield
    rows(a, "update agency_clock set now_at = %s", was); rows(a, "delete from part where batch_id > %s", top); rows(a, "update worked_state set version = 'none'")
@pytest.fixture(scope="module")
def who(a):
    p = {n: as_(a, r) for n, r in dict(quality="Quality lead", comply="Compliance lead", admin="Administrator", don="Director of nursing", privacy="Privacy officer", it="Information systems lead", sched="Scheduler", biller="Biller", aide="AIDE").items()}; return p
@pytest.fixture
def score(tmp_path, monkeypatch):
    """Puts another scored run after the real ones, for this test only."""
    def go(**kinds):
        l = open(F.RESULTS, encoding="utf-8", newline="").read(); new = tmp_path / "results.csv"
        new.write_text(l.rstrip("\n") + "\n" + "\n".join(f"2027-01-0{go.n} 01:00,test{go.n},flags,A test run,{x},{c + m},{c},{m},{f}" for x, (c, m, f) in kinds.items()) + "\n", encoding="utf-8"); go.n += 1; monkeypatch.setattr(F, "RESULTS", str(new)); engine.version.cache_clear()
    go.n = 1; yield go
    monkeypatch.undo(); engine.version.cache_clear()
def put(a, source, key, body, pid=None, by="EMP-083"):
    with db.as_person(a, by) as c: return store.put(c, source, key, body, pid, why="A test")
def rec(a, source, key): r = rows(a, "select body from record where source = %s and record_key = %s", source, key); return r[0]["body"] if r else None
def last(a, **v): r = rows(a, "select * from log order by log_id desc limit 1")[0]; return r
def flagged(a, source, kind): return {r["k"]: r["b"] for r in rows(a, "select record_key k, body b from worked_out where source = %s and body->>'flag' = %s", source, kind)}
def results(): return list(csv.DictReader(open(F.RESULTS, encoding="utf-8", newline="")))
def newest(what="flags"): l = [r for r in results() if r["what"] == what]; run = lambda r: (r["at"], r["after_commit"], r["note"]); return {r["kind"]: r for r in l if run(r) == run(l[-1])}

# ---- HH-671, the counting itself

def test_every_kind_has_a_place_and_a_reason():
    k = F.kinds(); assert set(k) == set(newest()) and len(k) == 24
    pro = {r[next(iter(r))] for r in csv.DictReader(open(os.path.join(schema.ROOT, "registers", "PROTECTIONS.csv"), encoding="utf-8", newline=""))}
    for x, r in k.items():
        assert r["why"] and r["may_go_quiet"] in ("yes", "no")
        if not r["may"]: assert r["protects"] and all(p.strip() in pro for p in r["protects"].split(",")), x
    assert {x for x, r in k.items() if r["may"]} == {"diagnosis_not_in_doctors_record", "goal_said_met_and_not_met", "promise_without_staff", "scores_contradict"}
    assert not {r["found_in"] for r in k.values() if r["may"]} & {"clock", "mismatch-referral"}          # a date a rule sets, or a referral's own checks, never go quiet

def test_a_count_needs_twenty_and_the_two_are_never_added():
    s = lambda c, f: dict(caught=c, false=f, run="R-1"); w = lambda real, no: [dict(real=i < real, order=(NOW, 1000 - i)) for i in range(real + no)]; q = lambda kind, sc, l, since=None: F.state(kind, sc, l, since)
    assert q(QUIET, s(15, 5), [])["quiet"] and not q(QUIET, s(16, 4), [])["quiet"]          # 15 of 20 is below 8 of 10, and 16 is not
    assert not q(QUIET, s(5, 14), [])["quiet"]          # nineteen aren't enough to say
    x = q(QUIET, s(33, 0), w(15, 5)); assert x["quiet"] and x["low"] == ["people here"]          # 48 of 53 together would have hidden it
    assert not q(QUIET, s(33, 0), w(15, 4))["quiet"] and not q(QUIET, None, [])["quiet"]
    old = [dict(real=True, order=(NOW, 900 + i)) for i in range(20)] + [dict(real=False, order=(NOW, i)) for i in range(200)]; assert not q(QUIET, None, old)["quiet"]          # the last twenty, and not every answer there ever was
    assert not q(QUIET, None, w(0, 40), since=5000)["quiet"]          # what was said before somebody fixed it doesn't count against it
    for kind in F.kinds():
        z = q(kind, s(1, 99), w(0, 40)); assert z["low"] == ["the key", "people here"] and z["quiet"] == (kind in {"diagnosis_not_in_doctors_record", "goal_said_met_and_not_met", "promise_without_staff", "scores_contradict"}), kind
    assert not F.state("a_kind_nobody_listed", s(1, 99), [])["quiet"]

def test_below_eight_of_ten_it_stops_interrupting_and_a_protection_does_not(a, who, score):
    was, loud = flagged(a, "need-line", QUIET), flagged(a, "need-line", LOUD); work = flagged(a, "work-line", LOUD); assert len(was) > 5 and len(loud) > 5 and work and not made(a, "quiet-line")
    every = set(made(a, "need-line")); pid = rows(a, "select patient_id p from worked_out where source = 'need-line' and record_key = %s", next(iter(was)))[0]["p"]
    score(**{QUIET: (15, 0, 5), LOUD: (10, 23, 90)}); engine.ensure(a, whole=True)
    assert not flagged(a, "need-line", QUIET) and not flagged(a, "work-line", QUIET) and set(flagged(a, "need-line", LOUD)) == set(loud) and set(flagged(a, "work-line", LOUD)) == set(work)
    hush = flagged(a, "quiet-line", QUIET); assert {b["line_id"] for b in hush.values()} == set(was) and set(made(a, "need-line")) == every - set(was)          # every one still shows, on the quiet list, and nothing else moved
    k = rec(a, "flag-kind", QUIET); assert k["quiet"] and k["key"] == dict(real=15, judged=20) and "15 of 20" in k["why"] and not rec(a, "flag-kind", LOUD)
    e = rows(a, "select * from log where what = 'A kind of flag went quiet' order by log_id desc limit 1")[0]; assert e["person_id"] == "FAITH-ENGINE" and e["detail"]["kind"] == QUIET
    t = text(main_(who["quality"], f"/assurance/flags/{QUIET}")); assert "Quiet since" in t and "15 of 20 were real" in t and "What brings it back" in t
    t = text(main_(who["quality"], f"/assurance/flags/{LOUD}")); assert "Below 8 of 10, and it stays loud" in t and "PRO-20" in t
    t = text(main_(who["quality"], "/quiet")); assert many_(len(was)) in t and "Why it's quiet" in t
    n = rows(a, "select count(*) n from worked_out where source = 'quiet-line' and patient_id = %s", pid)[0]["n"]; assert f"{n} kept quiet" in page(who["don"], f"/patients/{pid}/needs") and f"/quiet?patient={pid}" in page(who["don"], f"/patients/{pid}/needs")
    score(**{QUIET: (33, 0, 0), LOUD: (33, 0, 0)}); engine.ensure(a, whole=True)          # the next run is back at 8 of 10, so it interrupts again
    assert set(flagged(a, "need-line", QUIET)) == set(was) and not made(a, "quiet-line") and rec(a, "flag-kind", QUIET)["quiet"] is False
    assert rows(a, "select count(*) n from log where what = 'A kind of flag may interrupt again'")[0]["n"] >= 1; h = text(main_(who["quality"], f"/assurance/flags/{QUIET}?show=kept")); assert "Went quiet" in h and "May interrupt again" in h
def many_(n): return f"{n} line" + ("" if n == 1 else "s")

def test_a_nurses_phone_drops_a_quiet_kind(a, monkeypatch):
    """The device's list reads the finding itself, and not the need line, so it has its own check."""
    r = rows(a, "select w.record_key k, p.login from worked_out w join person p on p.name = w.body->>'who' where w.source = 'mismatch-visit' and w.body->>'flag' = 'scores_contradict' and w.body->>'state' = 'open' and p.active limit 1")[0]
    got = lambda: {i["id"] for i in Device(Person(a, r["login"], a["staff_password"])).pack["inbox"] if i["kind"] == "mismatch"}; assert r["k"] in got(), "the nurse's phone should show it while it's loud"
    monkeypatch.setattr(F, "settle", lambda *v: None); put(a, "flag-kind", "scores_contradict", dict(kind="scores_contradict", quiet=True, since="2026-06-16T10:30:00", why="A test")); l = got(); assert r["k"] not in l
    put(a, "flag-kind", "scores_contradict", dict(quiet=False)); assert r["k"] in got()

def test_what_people_say_can_quiet_a_kind_and_somebody_can_say_its_fixed(a, who):
    l = sorted(flagged(a, "mismatch-claim", QUIET)); q = who["quality"]; assert len(l) >= 20
    assert "say what shows that" in told(q, "/flags/judge", flag=QUIET, row=l[0], real="no")          # a flag that wasn't real needs a reason, so somebody can fix it
    for row in l[:15]: put(a, "flag-judgment", f"{QUIET}|{row}", dict(flag=QUIET, row=row, real=True, why=None, by=q.id, role="Quality lead", at="2026-06-16T10:30:00"), rows(a, "select patient_id p from worked_out where source = 'mismatch-claim' and record_key = %s", row)[0]["p"])
    for n, row in list(enumerate(l[:20]))[15:]: said = told(q, "/flags/judge", flag=QUIET, row=row, real="no", why="The doctor's letter has it on page 2"); assert ("quiet now" in said) == (n == 19), (n, said)
    b = rec(a, "flag-judgment", f"{QUIET}|{l[0]}"); assert b["real"] and b["by"] == q.id and b["role"] == "Quality lead"
    said_real = set(l[:15]); up, hush = flagged(a, "need-line", QUIET), flagged(a, "quiet-line", QUIET); assert rec(a, "flag-kind", QUIET)["quiet"] and {b["flag_row"] for b in up.values()} <= said_real and hush and not {b["flag_row"] for b in hush.values()} & said_real          # what somebody said matters stays up, and the rest wait
    wait = next(b["flag_row"] for b in hush.values() if b["flag_row"] not in l[:20]); assert "back on the needs list" in told(q, "/flags/judge", flag=QUIET, row=wait, real="yes"); assert rec(a, "flag-kind", QUIET)["quiet"] and wait in {b["flag_row"] for b in flagged(a, "need-line", QUIET).values()} and wait not in {b["flag_row"] for b in flagged(a, "quiet-line", QUIET).values()}
    t = text(main_(q, f"/assurance/flags/{QUIET}")); assert "16 Real, of 21 they looked at" in t and "people here said 15 of the last 20 were real" in t.lower() and "33 Real, of 33 raised" in t          # both counts, apart
    assert "15 of the last 20" in text(main_(q, f"/assurance/flags/{QUIET}?show=said")) and "page 2" in text(main_(q, f"/assurance/flags/{QUIET}?show=said"))
    told(q, "/flags/judge", flag=QUIET, row=l[15], real="yes"); assert not rec(a, "flag-kind", QUIET)["quiet"]          # 16 of 20 is 8 of 10
    told(q, "/flags/judge", flag=QUIET, row=l[15], real="no", why="It was on page 2 after all"); assert rec(a, "flag-kind", QUIET)["quiet"]
    assert who["sched"].post(f"/assurance/flags/{QUIET}/fixed", words="Fixed").status_code == 403 and rec(a, "flag-kind", QUIET)["quiet"]
    assert "Say what was fixed" in told(q, f"/assurance/flags/{QUIET}/fixed", words=""); assert "afresh" in told(q, f"/assurance/flags/{QUIET}/fixed", words="It reads page 2 now"); assert rec(a, "flag-kind", QUIET)["quiet"] is False and flagged(a, "need-line", QUIET)
    assert rows(a, "select count(*) n from record where source = 'flag-judgment' and body->>'flag' = %s", QUIET)[0]["n"] == 21          # what they said is still on file

def test_who_may_say_a_flag_was_real(a, who):
    r = rows(a, "select w.record_key k, w.patient_id p, t.staff_id s from worked_out w join care_team t using (patient_id) join person p on p.person_id = t.staff_id where w.source = 'mismatch-visit' and w.body->>'flag' = 'note_copied_forward' and p.role = 'RN' and p.active and t.from_at <= %s limit 1", NOW)[0]
    login = rows(a, "select login from person where person_id = %s", r["s"])[0]["login"]; mine = Person(a, login, a["staff_password"]); other = rows(a, "select login from person where role = 'RN' and active and person_id not in (select staff_id from care_team where patient_id = %s) limit 1", r["p"])[0]["login"]
    url = dict(flag="note_copied_forward", row=r["k"], real="yes"); assert "Saved" in told(mine, "/flags/judge", **url); assert Person(a, other, a["staff_password"]).post("/flags/judge", **url).status_code == 404
    for n in ("sched", "aide"): assert who[n].post("/flags/judge", **url).status_code == 403, n
    assert who["quality"].post("/flags/judge", flag="note_copied_forward", row="VN-nothing", real="yes").status_code == 404 and who["quality"].post("/flags/judge", flag="made_up", row=r["k"], real="yes").status_code == 404
    line_ = rows(a, "select w.body b, w.patient_id p from worked_out w where w.source = 'need-line' and w.body->>'flag' = %s and not exists (select 1 from record j where j.source = 'flag-judgment' and j.body->>'row' = w.body->>'flag_row') limit 1", QUIET)[0]; t = page(who["don"], f"/patients/{line_['p']}/needs?line={line_['b']['line_id']}"); assert "Was it real?" in t and 'action="/flags/judge"' in t
    told(who["don"], "/flags/judge", flag=QUIET, row=line_["b"]["flag_row"], real="yes"); t = text(page(who["don"], f"/patients/{line_['p']}/needs?line={line_['b']['line_id']}")); assert "Real, said the director of nursing" in t          # it closes nothing: the line is still there
    assert rows(a, "select 1 from worked_out where source = 'need-line' and record_key = %s", line_["b"]["line_id"])

def test_first_visit_late_says_both_counts_and_keeps_the_rules_hours(a, who):
    l = flagged(a, "mismatch-referral", "first_visit_late"); same = [b for b in l.values() if b["four_voices"]["clinician"].get("at", "9999")[:10] <= b["due"][:10]]; t = text(main_(who["quality"], "/assurance/flags/first_visit_late")); n = newest()["first_visit_late"]
    assert (n["caught"], n["false"]) == ("33", "27") and "33 Real, of 60 raised" in t and f"Of {len(l)} late first visits here today, {len(same)} went past 48 hours on the very day" in t and "Never goes quiet · PRO-05, PRO-10" in t
    assert all(not b["interrupts"] for b in same) and all(b["interrupts"] for x, b in l.items() if b not in same) and not F.kinds()["first_visit_late"]["may"]

def test_with_no_scored_run_the_page_says_so(a, who, monkeypatch, tmp_path):
    monkeypatch.setattr(F, "RESULTS", str(tmp_path / "gone.csv")); engine.version.cache_clear()
    try: assert F.runs() == [] and "No score" in text(main_(who["quality"], "/assurance/flags/scores_contradict")) and who["quality"].get("/assurance/runs/R-1").status_code == 404
    finally: monkeypatch.undo(); engine.version.cache_clear(); engine.ensure(a, whole=True)

# ---- HH-715, the scored run on the page

def test_the_run_has_a_line_for_each_kind_that_adds_up(who):
    run = F.runs()[-1]["run"]; t = page(who["quality"], f"/assurance/runs/{run}?show=all"); body = re.search(r"Every kind of flag.*?</table>", t, re.S)[0]; got = {}
    for tr in re.findall(r"<tr.*?</tr>", body, re.S)[1:]: c = [text(x).strip() for x in re.findall(r"<td.*?</td>", tr, re.S)]; got[c[0]] = c[1:7]
    for kind, r in newest().items(): assert got[F.kinds()[kind]["name"]][:4] == [r["planted"], r["caught"], r["missed"], r["false"]] and got[F.kinds()[kind]["name"]][5] == run, kind
    tot = [sum(int(r[f]) for r in newest().values()) for f in ("planted", "caught", "missed", "false")]; assert got["All 24"][:4] == [f"{x:,}" for x in tot]
    assert "The score says how FAITH does on made-up patients and nothing more." in html.unescape(t)
    clean = list(newest("only looks wrong").values()); t = text(main_(who["quality"], f"/assurance/runs/{run}?show=clean")); assert f"{sum(int(r['missed']) for r in clean)} of {sum(int(r['planted']) for r in clean)} flagged by mistake" in t
    first = F.runs()[0]["run"]; t = text(main_(who["quality"], f"/assurance/runs/{run}?with={first}&show=all")); assert f"{run} beside {first}" in t and "kinds differ" in t; assert "isn't the newest run" in text(main_(who["quality"], f"/assurance/runs/{first}"))
    assert who["quality"].get("/assurance/runs/R-999").status_code == 404

def test_each_miss_is_looked_at_by_a_person(a, who):
    run = F.runs()[-1]["run"]; u = f"/assurance/runs/{run}?show=missed"; q = who["quality"]; miss = [(k, x["run"], i + 1) for k, x in F.last_scores().items() for i in range(x["missed"])]; assert miss; key = f"{miss[0][1]}|{miss[0][0]}|{miss[0][2]}"
    assert text(main_(q, u)).count("Nobody has looked yet") == len(miss) and "never reads the answer key" in text(main_(q, u))
    assert "Say what you found" in told(q, "/assurance/misses", miss=key, found="", unsafe="no") and "Say what you found" in told(q, "/assurance/misses", miss=key, found="The two scores were a day apart", unsafe=""); assert not rec(a, "miss-review", key); assert "Saved" in told(q, "/assurance/misses", miss=key, found="The two scores were a day apart", unsafe="no")
    b = rec(a, "miss-review", key); assert b["name"] == q.name and b["at"][:10] == "2026-06-16" and b["unsafe"] == "no"; t = text(main_(who["comply"], u)); assert "a day apart" in t and q.name in t and "Not unsafe" in t
    told(q, "/assurance/misses", miss=key, found="Looked again. It could hide a decline", unsafe="yes"); assert len(rows(a, "select 1 from part where source = 'miss-review' and record_key = %s", key)) == 2 and "Unsafe" in text(main_(q, u))
    assert q.post("/assurance/misses", miss="R-1|nothing|9", found="Something here", unsafe="no").status_code == 404
    for n in ("sched", "it", "privacy"): assert who[n].post("/assurance/misses", miss=key, found="Not mine to say", unsafe="no").status_code == 403

# ---- AS03, coming back from an outage

def stop_all(a):
    for r in rows(a, "select record_key k from record where source = 'recovery' and body->>'ended' is null"): put(a, "recovery", r["k"], dict(ended="2026-06-16T10:30:00"), by="EMP-080")
def key_of(r): return r.headers["Location"].rsplit("/", 1)[1]

def test_the_checks_count_the_same_as_the_records(a, who):
    t = text(main_(who["it"], "/assurance/incidents/now")); n = rows(a, "select count(distinct patient_id) n from part where source = 'patients' and known_at <= %s", NOW)[0]["n"]
    assert f"Patients on file {n} {n} Matched" in t and "Nothing to compare" in t and "Everything matches" in t
    said = sum(1 for r in rows(a, "select distinct on (record_key) record_key, body->>'texting' x from part where source = 'patients' and known_at <= %s and body ? 'texting' order by record_key, known_at desc, part_id desc", NOW) if r["x"] == "Asked to stop"); assert f"Asked us to stop {said} {said} Matched" in t
    r = text(main_(who["don"], "/assurance/incidents/now?check=stop")); assert f"1 to 20 of {said}" in r and "FAITH won't text them" in r

def test_a_drill_takes_two_people_and_stops_nothing(a, who):
    it, adm = who["it"], who["admin"]; stop_all(a); assert "Say what it is" in told(it, "/assurance/incidents", kind="drill", what="", owner=""); r = it.post("/assurance/incidents", kind="drill", what="We practice a lost server", owner="The on-call supervisor"); k = key_of(r); u = f"/assurance/incidents/{k}"
    assert "already one going on" in told(adm, "/assurance/incidents", kind="outage", what="Another one", owner="Somebody") and "isn't next" in told(it, u + "/step", step="yes", words="Fine") and "isn't next" in told(it, u + "/step", step="check")
    assert "Written down" in told(it, u + "/step", step="back", words="Started it again"); assert "Checked" in told(it, u + "/step", step="check"); assert "somebody else has to say" in told(it, u + "/step", step="yes", words="It's fine") and not rec(a, "recovery", k)["ended"]
    assert "landed once" in told(it, u + "/twice"); b = rec(a, "recovery", k); assert b["twice"]["once"] and rows(a, "select count(*) n from outside where key = %s", f"recovery-{k}")[0]["n"] == 1
    assert who["quality"].post(u + "/step", step="yes", words="It's fine").status_code == 403; t = page(adm, u); assert "Say it's safe" in html.unescape(t) and 'id="safe"' in t
    assert "over" in told(adm, u + "/step", step="yes", words="I looked at every row"); b = rec(a, "recovery", k); assert b["approved"]["name"] == adm.name and [s["step"] for s in b["steps"]] == ["stop", "back", "check", "yes", "go"] and len(b["looks"]) == 2
    t = text(main_(who["privacy"], u)); assert "I looked at every row" in t and adm.name in t; assert "That one is over" in told(adm, u + "/step", step="check")

def test_a_real_outage_holds_routine_texts_until_the_second_person(a, who):
    it, adm = who["it"], who["admin"]; stop_all(a); can = (r["k"] for r in rows(a, "select record_key k from record where source = 'patients' and body->>'texting' = 'Yes' and body->>'language' = 'English' and body->>'needs_interpreter' = 'false' and body->>'phone_kind' = 'Mobile' and body->>'status' = 'Discharged' order by 1") if can_text(a, r["k"])); pid, two = next(can), next(can)
    k = key_of(it.post("/assurance/incidents", kind="outage", what="The server is gone", owner="The on-call supervisor")); u = f"/assurance/incidents/{k}"; msg = f"OUT-{pid}-test"
    def text_to(pid):
        with line.as_line(a) as c: line.queue(a, c, pid, "test", "A made-up reminder", dict(direction="Out", kind="test", group="Routine", key=f"OUT-{pid}-test", way="text"), "EMP-080", "A test")
        with line.as_line(a) as c: return line.go(a, c, f"OUT-{pid}-test")
    did, why = text_to(pid)
    assert did == "hold" and "second person" in why and not rec(a, "conversation", msg)["sent_at"]; t = text(main_(it, u)); assert "Routine texts are held" in t and "Texts still waiting Written 1 0 Look at these" in t; assert "Still waiting. FAITH is coming back" in text(main_(adm, u + "?check=held")) and "1 more that your job can't open" in text(main_(it, u + "?check=held"))
    told(it, u + "/step", step="back", words="A new server"); told(it, u + "/step", step="check")
    stop = f"contact-{pid}"; put(a, "contact", stop, dict(state="stopped", stopped="2026-06-16T10:30:00"), pid, by="FAITH-LINE"); assert "held text" in told(adm, u + "/step", step="yes", words="One text was waiting"); b = rec(a, "conversation", msg); assert not b["sent_at"] and b["about"]["held"]["did"] == "drop"          # the patient stopped the texts meanwhile, so it never goes
    assert rec(a, "recovery", k)["ended"]; key_of(it.post("/assurance/incidents", kind="drill", what="We practice it", owner="The on-call supervisor")); assert text_to(two)[0] == "sent"; stop_all(a)          # a drill holds nothing
def can_text(a, pid):
    with line.as_line(a) as c: st = line.standing(c, pid, NOW)
    return st["state"] == "on" and not st["status"].startswith(("Died", "Disch", "Decl", "Not"))

def test_nobody_can_approve_past_somebody_who_said_stop(a, who, monkeypatch):
    it, adm = who["it"], who["admin"]; stop_all(a); k = key_of(it.post("/assurance/incidents", kind="drill", what="Another drill", owner="The supervisor")); u = f"/assurance/incidents/{k}"; told(it, u + "/step", step="back", words="It's up"); told(it, u + "/step", step="check")
    real = line.m.contact_state; monkeypatch.setattr(line.m, "contact_state", lambda *v: "on"); assert "Gap" in text(main_(adm, u)); assert "Nobody can approve past it" in told(adm, u + "/step", step="yes", words="It looks fine") and not rec(a, "recovery", k)["ended"]
    monkeypatch.setattr(line.m, "contact_state", real); assert "over" in told(adm, u + "/step", step="yes", words="Fixed and looked at")

# ---- AS04, the log

def test_the_log_shows_a_job_and_one_name_and_never_a_private_case(a, who):
    com, adm = who["comply"], who["admin"]; page(com, "/quality/reviews/COM-003"); e = rows(a, "select max(log_id) i from log where what = 'A private case'")[0]["i"]
    assert com.get(f"/assurance/audit/{e}").status_code == 200 and adm.get(f"/assurance/audit/{e}").status_code == 404          # an administrator can't open the case, so its log line isn't there either
    page(adm, "/operations/cases"); t = text(main_(adm, "/assurance/audit/1?what=private")); assert "0 to 0 of 0" in t and "aren't listed" in t; assert "0 to 0 of 0" not in text(main_(com, "/assurance/audit/1?what=private"))
    page(who["quality"], "/quiet"); i = rows(a, "select max(log_id) i from log where what = 'The quiet list'")[0]["i"]; t = main_(adm, f"/assurance/audit/{i}"); one, rest = t.split(f"Event {i}</h3>", 1)[1], t.split(f"Event {i}</h3>", 1)[0]; assert who["quality"].name in one and who["quality"].name not in rest and "Quality lead" in rest and "Not written down" in one
    assert last(a)["what"] == "The log, one event" and last(a)["person_id"] == adm.id          # looking at the log is in the log
    for n in ("quality", "don", "it", "sched"): assert who[n].get(f"/assurance/audit/{i}").status_code == 403

def test_an_event_keeps_back_anybodys_words(a, who):
    rows(a, "insert into log(clock_at, person_id, did, what, detail) values (%s, 'EMP-090', 'changed', 'A test event', '{\"n\": 4, \"visit\": \"V-1\", \"said\": \"Her son drinks\", \"called\": \"555-0150\"}')", NOW)
    t = text(main_(who["admin"], f"/assurance/audit/{last(a)['log_id']}")); assert "Her son drinks" not in t and "555-0150" not in t and t.count("Kept back") == 2 and "V-1" in t

def test_filters_and_the_copy(a, who):
    adm = who["admin"]; page(adm, "/patients/MU-0001"); n = rows(a, "select count(*) n from log where patient_id = 'MU-0001'")[0]["n"]; assert f"of {n}, newest first" in text(main_(adm, "/assurance/audit/1?patient=mu-0001"))
    r = adm.get("/assurance/audit/copy?patient=MU-0001"); l = list(csv.reader(r.get_data(as_text=True).splitlines())); assert r.status_code == 200 and "attachment" in r.headers["Content-Disposition"] and len(l) == n + 1 and all(x[7] == "MU-0001" for x in l[1:]) and adm.name not in r.get_data(as_text=True)
    assert last(a)["what"] == "Took a copy of the log" and last(a)["detail"]["events"] == n; assert who["quality"].get("/assurance/audit/copy").status_code == 403
    t = page(adm, "/assurance/audit/1?patient=MU-9999"); assert re.search(r'<button[^>]*disabled[^>]*title="There&#39;s a patient[^>]*>Take a copy|<button[^>]*title="There&#39;s a patient[^>]*disabled[^>]*>Take a copy', t); assert adm.get("/assurance/audit/copy?patient=MU-9999").status_code == 403
    rows(a, "insert into log(clock_at, person_id, did, what) values (%s, 'EMP-090', 'changed', '=2+3')", NOW); assert ",'=2+3," in adm.get("/assurance/audit/copy?what=2%2B3").get_data(as_text=True)          # a spreadsheet shows it and never runs it
    assert adm.get("/assurance/audit/1?did=' or 1=1").status_code == 200 and adm.get("/assurance/audit/x").status_code == 404

def test_somebody_else_reviews_an_event(a, who):
    adm, com = who["admin"], who["comply"]; page(who["don"], "/patients/MU-0001"); i = last(a)["log_id"]; assert "Say what you found" in told(com, f"/assurance/audit/{i}", found="fine", words=""); assert "Saved" in told(com, f"/assurance/audit/{i}", found="ask", words="She isn't on this patient's care")
    b = rec(a, "audit-review", f"log-{i}"); assert b["found"] == "ask" and b["name"] == com.name; t = text(main_(adm, f"/assurance/audit/{i}")); assert "Ask about it" in t and "on this patient's care" in t
    page(com, "/patients/MU-0001"); mine = last(a)["log_id"]; assert "That one was you" in told(com, f"/assurance/audit/{mine}", found="fine", words="It was me") and not rec(a, "audit-review", f"log-{mine}"); assert who["it"].post(f"/assurance/audit/{i}", found="fine", words="Not mine").status_code == 403

# ---- AS05, what stands between this build and wider use

def test_a_proof_counts_for_one_build_use_and_place(a, who, monkeypatch):
    from faith.areas import assurance
    p, u = who["privacy"], "/assurance/releases/this"; t = text(main_(p, u)); assert "0 of 150 approved" in t and "Nothing here turns anything on" in t; n = lambda: int(re.search(r"Held · (\d) of 9 shown", text(main_(p, u)))[1]); was = n()
    assert "who saw it" in told(p, u + "/proof", what="privacy", words="ok"); assert p.post(u + "/proof", what="rules", words="I read them all myself").status_code == 404 and p.post(u + "/proof", what="right", words="They look right to me").status_code == 404          # what FAITH can count, nobody can wave through
    assert who["don"].post(u + "/proof", what="privacy", words="I looked at it myself").status_code == 403 and "show-privacy" not in page(who["don"], u) and "show-work" in page(who["don"], u) and "show-privacy" in page(p, u) and "show-work" not in page(p, u)          # each one is shown by the job that answers for it
    told(p, u + "/proof", what="privacy", words="An outside firm looked for two days"); assert n() == was + 1; told(p, u, way="hold", words="The nurses haven't tried it"); assert "Hold, " + p.name in text(main_(p, u))
    monkeypatch.setattr(assurance, "build", lambda: "another00x"); t = text(main_(p, u)); assert n() == 0 and "Shown for something else, so it doesn't count" in t and "The last decision doesn't count here" in t; monkeypatch.undo(); assert n() == was + 1
    told(p, u + "/scope", use="Every page, on made-up patients", setting="North branch"); assert n() == was; told(p, u + "/scope", use="Visit notes", setting="The practice agency"); assert n() == was
    assert "Changed" in told(p, u + "/scope", use="Visit notes", setting="North branch"); assert n() == was and "doesn't count now" in text(page(p, u)) and "An outside firm" in text(page(p, u))          # it stays on file
    told(p, u + "/scope", use="Every page, on made-up patients", setting="The practice agency"); assert n() == was + 1
    assert "Pick one" in told(p, u, way="go", words="Let's go") and "go" not in {x["way"] for x in rec(a, "release", "REL-this")["decisions"]}          # there is no yes to press
    for x in ("sched", "biller"): assert who[x].post(u, way="hold", words="Not mine").status_code == 403

# ---- QA08, a complaint

def test_a_complaint_is_looked_into_and_only_the_job_leaves(a, who):
    com = who["comply"]; cid = "COM-003"; u = f"/quality/reviews/{cid}"; x = rec(a, "complaints", cid); pid = x["patient_id"]; t = text(main_(com, u)); assert "4 places nobody has looked yet" in t and "Answer by May 1" in t
    v = rows(a, "select count(*) n from record where source = 'visits' and patient_id = %s and (body->>'date')::date between %s::date - 3 and %s::date + 3 and exists (select 1 from part q where q.source = 'visits' and q.record_key = record.record_key and q.known_at <= %s)", pid, x["date"], x["date"], NOW)[0]["n"]; got = re.search(r"Visits near that day (\d+) record", t); assert got and int(got[1]) == v or v < 2
    assert "Pick what it shows" in told(com, u + "/check", item="visits", stands="ok", words=""); told(com, u + "/check", item="visits", stands="other", words="The visit began two hours late"); b = rec(a, "complaints", cid); assert b["checks"]["visits"]["name"] == com.name and "3 places nobody has looked yet" in text(main_(com, u))
    assert "doesn't mention a complaint" in told(com, u + "/job", ask="call", seat="Scheduler", limit="reply-today"); job = rec(a, "complaints", cid)["jobs"][0]["key"]; p = rec(a, "promise", job); engine.ensure(a, whole=True)
    branch = rows(a, "select body->>'branch' b from record where source = 'patients' and record_key = %s", pid)[0]["b"]; sched = as_(a, "Scheduler", branch); assert p["has_it"]["seat"] == "Scheduler" and not re.search(r"complain|COM-|late|Clinician", str({**p, "limit": "", "due": ""}), re.I), p
    assert sched.get(u).status_code == 403 and sched.get(f"/operations/cases/{cid}").status_code == 403; s = text(page(sched, f"/communications/requests?pick={job}")); assert "Call the patient back" in s and "The office said it would call" in s and not re.search(r"two hours late|COM-0|complain", s, re.I)
    for n in ("quality", "admin", "don", "privacy", "biller", "aide"): assert who[n].get(u).status_code == 403, n
    assert "Pick a day" in told(com, u + "/who", to="", due="2026-06-01", backup=""); told(com, u + "/who", to="", due="2026-06-20", backup="The director of nursing"); b = rec(a, "complaints", cid); assert b["due"] == "2026-06-20" and b["backup"] == "The director of nursing"
    assert "how you heard" in told(com, u + "/back", words="She's glad somebody called", how=""); assert "Waiting for it" in text(main_(com, u)); told(com, u + "/back", words="She's glad somebody called", how="By phone"); assert "Waiting for it" not in text(main_(com, u)) and "glad somebody called" in text(page(com, u))
    told(com, f"/operations/cases/{cid}/close", words="We changed the route", told="Yes, by phone"); assert "That case is closed" in told(com, u + "/check", item="visits", stands="ok", words="Again") and "/check" not in main_(com, u)

# ---- AD11, an incident

def test_a_new_list_of_patients_asks_the_later_answers_again(a, who):
    q = who["quality"]; i = "INC-001"; u = f"/administration/incidents/{i}"; x = rec(a, "incidents", i); assert "who it touches first" in told(q, u + "/content", words="The dose was wrong"); assert "can't find MU-99999" in told(q, u + "/scope", patients="MU-99999", words="I looked")
    told(q, u + "/scope", patients=x["patient_id"], words="Only one dose was given"); told(q, u + "/content", words="The bottle was checked"); assert "Nobody was told by FAITH" in told(q, u + "/tell", who="doctor", words="The nurse calls today"); t = text(main_(q, u)); assert "Every question has an answer" in t and "1 answer" in t
    assert "same list" in told(q, u + "/scope", patients=x["patient_id"], words="Again"); told(q, u + "/scope", patients=f"{x['patient_id']} MU-0001", words="A second bottle was found"); t = text(main_(q, u)); assert "Some of it has to be done again" in t and "2 answers from before don't count now" in t and "2 patients" in t and "Not decided" in t
    b = rec(a, "incidents", i); assert b["opened"] == x["opened"] and b["date"] == x["date"] and len(b["scopes"]) == 2 and b["tell"][0]["scope"] == 1 and "The bottle was checked" in t          # the first answers and the day it was found are all still there
    told(q, u + "/tell", who="patient", words="Their nurse tells them"); told(q, u + "/content", words="Both bottles were checked"); assert "Every question has an answer" in text(main_(q, u)); told(q, u + "/who", to="", next_look="2026-06-18"); assert "Next look Jun 18" in text(main_(q, u)); assert "Pick somebody" in told(q, u + "/who", to="EMP-001", next_look="")
    for n in ("admin", "don", "privacy", "sched", "biller"): assert who[n].get(u).status_code == 403 and who[n].post(u + "/tell", who="doctor", words="Not mine to say").status_code in (403,), n

# ---- AD10, asking for help with FAITH

def test_a_support_case_never_carries_a_patient(a, who):
    it, adm = who["it"], who["admin"]; p = rows(a, "select body b from record where source = 'patients' and record_key = 'MU-0001'")[0]["b"]; good = dict(category="Something is slow", impact="One branch is stuck", owner="Whoever runs FAITH", summary="The list takes a minute to open", steps="Open the list and wait", callback="The office line")
    y, m, dd = p["birth_date"].split("-"); assert "Fill in every box" in told(it, "/admin/support/new", **{**good, "steps": ""})
    for bad, kind in ((f"It broke for {p['first']} {p['last']}", "last name"), (f"Mrs. {p['last']} can't see it", "last name"), ("It broke for MU-0001", "patient number"), (f"Her phone is {p['phone']}", "phone number"), (f"Call {p['phone'].replace('-', ' ')} back", "phone number"), (f"Born {int(m)}/{int(dd)}/{y}", "birth date"), (f"Member {p['member_number']}", "member number"), (f"At {p['address'].split(',')[0]}", "address")):
        r = it.post("/admin/support/new", **{**good, "summary": bad}); k = key_of(r); b = rec(a, "support-case", k); assert any(kind in x for x in b["private"]["summary"]) and b["summary"] == bad, (bad, b["private"]); t = page(adm, f"/admin/support/{k}"); assert "Take out a" in text(t) and "sp-flag" in t; assert "still" in text(t); t = page(it, f"/admin/support/{k}"); assert "Take out a" not in text(t) and "sp-flag" not in t          # the job that wrote it can't see who's a patient, so it isn't told
        assert "points to a patient" in told(adm, f"/admin/support/{k}/send") and not rec(a, "support-case", k)["sent"]          # what they typed is kept, and it can't go
    told(it, f"/admin/support/{k}", **good); assert not rec(a, "support-case", k)["private"]; assert "Somebody whose job opens patients reads it" in told(it, f"/admin/support/{k}/send"); assert who["sched"].post(f"/admin/support/{k}/send").status_code == 403
    assert "No real company" in told(adm, f"/admin/support/{k}/send"); o = rows(a, "select body from outside where key = %s", k); assert len(o) == 1 and set(o[0]["body"]["packet"]) == {"Case", "Build", "What kind", "Who's stuck", "What's wrong", "What you saw", "Who handles it", "Call back", "Things FAITH wrote down that day"}; assert "already went" in told(adm, f"/admin/support/{k}/send") and "already went" in told(it, f"/admin/support/{k}", **good)
    assert "isn't next" in told(it, f"/admin/support/{k}/stage", stage="fixed", words="Too soon"); assert "Take out" in told(adm, f"/admin/support/{k}/stage", stage="sorted", words="It was MU-0001")
    for s in ("sorted", "update", "fixed", "checked"): told(it, f"/admin/support/{k}/stage", stage=s, words="Done today")
    assert rec(a, "support-case", k)["ended"]

# ---- Who may open what

def test_every_page_for_every_job(a, cody):
    run = F.runs()[-1]["run"]; jobs = [r["role"] for r in rows(a, "select distinct role from person where kind = 'person' and active order by 1")]; assert len(jobs) > 20
    lines = {r["role"] for r in rows(a, "select role from access_rule where source = 'quiet-line'")}; assert "Scheduler" not in lines and "RN" in lines
    rows(a, "update agency_clock set now_at = %s", NOW)
    for r in jobs:
        p = cody if r == "Founder" else as_(a, r); ok = lambda u: p.get(u).status_code
        for s, u in OPENS.items(): assert ok(u.format(run=run)) == (200 if r in SEVEN else 403), (r, s)
        assert ok("/quiet") == (200 if r in lines else 403), r; assert ok("/go/AS04") in ((302, 303) if r in ("Founder", "Privacy officer", "Compliance lead", "Administrator") else (302, 303, 403, 404)), r
        i = rows(a, "select max(log_id) i from log where what = 'Signed in'")[0]["i"]; assert ok(f"/assurance/audit/{i}") == (200 if r in ("Founder", "Privacy officer", "Compliance lead", "Administrator") else 403), r
        assert ok("/quality/reviews/COM-010") == (200 if r == "Compliance lead" else 403), r; assert ok("/administration/incidents/INC-001") == (200 if r in ("Compliance lead", "Quality lead") else 403), r
    assert cody.get("/quality/reviews/COM-010").status_code == 403
