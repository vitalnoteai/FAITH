"""Step 6, what comes up between the visits, worked out from the record: coverage (HH-672), approvals (HH-673), ordered visits that never
happened (HH-674), one list of concerns (HH-676, HH-688), blood thinners on one list only (HH-677), supplies that came late (HH-678), and
private cases with counts that name nobody (HH-687).
# parallel: 2
# last: these raise concerns, open cases and ask plans, and FAITH never takes a record back
What each test expects comes from the records FAITH may read. Nothing here opens the answer key."""
import html, json, os, re, sys
from collections import defaultdict
from datetime import date, datetime, timedelta
import pytest
sys.path.insert(0, os.path.dirname(__file__))
from conftest import Person
from device import Device
from replay import Replay
from faith import db, engine

NOW = "known_at <= (select now_at from agency_clock)"
def rows(a, sql, *v):
    with db.connect(a, "owner") as c: return c.execute(sql, v).fetchall()
def every(a, source, when=NOW): return {r["k"]: dict(r["b"], pid=r["p"], branch=r["br"]) for r in rows(a, f"select record_key k, max(patient_id) p, max(branch) br, merged(body order by known_at, part_id) b from part where source = %s and part_id not in (select part_id from set_aside) and {when} group by 1", source)}
def worked(a, source, pid=None): engine.ensure(a); return {r["k"]: r["b"] for r in rows(a, "select record_key k, body b from worked_out where source = %s and (%s::text is null or patient_id = %s)", source, pid, pid)}
def as_(a, pid): x = rows(a, "select login, role, name, branch from person where person_id = %s", pid)[0]; p = Person(a, x["login"], a["staff_password"]); p.id, p.role, p.name, p.branch = pid, x["role"], x["name"], x["branch"]; return p
def clean(t): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", "", t))))
def told(p, r): return clean(p.c.get(r.headers["Location"]).get_data(as_text=True)) if r.status_code in (302, 303) else clean(r.get_data(as_text=True))
def shift(d, n): return (date.fromisoformat(d[:10]) + timedelta(n)).isoformat()
def care(a, pid, *roles): return [r["i"] for r in rows(a, "select p.person_id i from care_team t join person p on p.person_id = t.staff_id where t.patient_id = %s and p.active and p.role = any(%s) and t.from_at <= (select now_at from agency_clock) order by 1", pid, list(roles))]
@pytest.fixture(scope="module")
def film(a): return Replay(a)

# ---- Every desk gets its lines

def test_every_line_an_office_desk_can_close_reaches_that_desk(a, cody, staff):
    cody.post("/clock", day="2026-05-25", time="09:40"); lines = [b for b in worked(a, "need-line").values() if b["state"] != "done"]
    for source, desks in (("work-line", {"Scheduler", "Orders clerk", "Authorization clerk"}), ("intake-line", {"Intake nurse", "Intake coordinator"})):
        want = {b["line_id"] for b in lines if desks & set(b["jobs"])}; assert want and {b["line_id"] for b in worked(a, source).values()} == want
    mine = every(a, "patients"); n = sum("Authorization clerk" in b["jobs"] and mine[b["patient"]]["branch"] == "North" for b in lines); assert n and f"{n} open" in clean(staff("Authorization clerk", "North").text("/operations/tasks?whose=desk"))

# ---- HH-672, coverage

def test_a_plan_that_changes_mid_episode_is_caught_at_the_next_check_and_billing_hears_that_day(a, cody, staff):
    cody.post("/clock", day="2026-06-01", time="09:00"); before = worked(a, "coverage-check"); clerk = staff("Authorization clerk", "North"); mine = every(a, "patients")
    late = [p for p, b in before.items() if b["late"] and b["payer_id"] == "PAY-1" and mine[p]["branch"] == "North" and b["late_why"] == "the month changed"]; p, quiet = late[0], late[1:]; assert quiet
    assert "Set" in told(cody, cody.post("/operations/coverage-checks/line", patient=p, payer_id="PAY-5", active="yes", other="no", hospice="no")); assert not worked(a, "coverage-check")[p]["changed"]          # nobody knows until it's asked
    assert "1 change found" in told(clerk, clerk.post("/operations/coverage-checks/run")); after = worked(a, "coverage-check")
    assert after[p]["payer_id"] == "PAY-5" and len(after[p]["untold"]) == 1 and "is now" in after[p]["untold"][0]["words"] and after[p]["checked_at"].startswith("2026-06-01") and not after[p]["late"]
    for q in quiet: assert not after[q]["late"] and not after[q]["changed"] and after[q]["next"]["at"] > "2026-06-01"
    biller = staff("Biller"); line = [b for b in worked(a, "need-line", p).values() if b["kind"] == "coverage"]; assert len(line) == 1 and "Biller" in line[0]["jobs"] and line[0]["state"] != "done"
    page = biller.text("/operations/coverage-checks"); assert "Billing has it" in page and mine[p]["first"] in page; check = re.search(r'name="check" value="([^"]+)"', page)[1]
    assert "off the list" in told(biller, biller.post("/operations/coverage-checks/told", check=check)); assert not worked(a, "coverage-check")[p]["untold"] and not [b for b in worked(a, "need-line", p).values() if b["kind"] == "coverage" and b["state"] != "done"]
    assert staff("RN").get("/operations/coverage-checks").status_code == 403 and staff("Authorization clerk").post("/operations/coverage-checks/line", patient=p, payer_id="PAY-1").status_code == 403

# ---- HH-673, approvals

def ran_past(a):
    """Everyone with a visit made that no approval had room for, straight from the approvals and the visits. Approvals overlap, so each visit uses the
    earliest one still open with room, whether or not it was meant for it. Gives back the approval that ran out, and the visits it covered."""
    visits, asks, out = defaultdict(list), defaultdict(list), {}
    for k, v in every(a, "visits", "true").items():
        if v.get("status") == "done" and v["visit_type"] not in ("NOT_ADMITTED", "AIDE_SUP"): visits[v["pid"]].append((v["date"], v.get("start") or "", k))
    for k, x in every(a, "authorizations", "true").items():
        if x.get("approved_visits") and x.get("first_day"): asks[x["pid"]].append(dict(x, key=k, on=[]))
    for p, l in asks.items():
        l.sort(key=lambda x: x["first_day"])
        for v in sorted(visits[p]):
            open_ = [x for x in l if x["first_day"] <= v[0] <= (x["last_day"] or "9")]; room = next((x for x in open_ if len(x["on"]) < x["approved_visits"]), None)
            if room: room["on"].append(v)
            elif open_ and p not in out: out[p] = (open_[-1], list(open_[-1]["on"]))
    return [(p, x, mine) for p, (x, mine) in sorted(out.items())]

def test_the_next_request_opens_before_the_last_approved_visit(a, film):
    past = list(ran_past(a)); people = {p for p, _, _ in past}; assert len(people) >= 33, len(people); looked = 0
    for p, x, mine in past:
        mark = film.lib.payer(x["payer_id"], x["first_day"]).data.get("ask_again_when_left")
        if mark is None: continue
        n = x["approved_visits"]; at = mine[max(n - int(mark), 1) - 1]; last = mine[n - 1]; came = max(r[0] for r in film.of(p) if r[2] == "visits" and r[3] in {v[2] for v in mine[:max(n - int(mark), 1)]} and r[6].get("status") == "done").replace(tzinfo=None).isoformat()
        m = film.at(p, max(came[:10], at[0]) + "T23:59")["approval-request"].get(f"{p}:{x['key']}"); looked += 1; assert m, (p, x["key"]); assert m["opened_at"] <= last[0] and (m["opened_at"] < last[0] or int(mark) == 0 or at[0] == last[0]), (p, m["opened_at"], last)
    assert looked >= 33

def test_only_signed_notes_go_to_a_plan(a, cody, staff):
    cody.post("/clock", day="2026-05-25", time="09:40"); docs = every(a, "documents"); got = worked(a, "approval-request"); assert got; mine = every(a, "patients")
    for b in got.values():
        assert all(docs[n["doc"]].get("signed_at") for n in b["notes"]) and all(not docs[n["doc"]].get("signed_at") for n in b["unsigned"] if n["doc"] in docs)
    key, b = next((k, b) for k, b in got.items() if b["state"] == "ready" and mine[b["patient"]]["branch"] == "South"); clerk = staff("Authorization clerk", "South"); page = clerk.text(f"/operations/approvals?for={key}"); assert mine[b["patient"]]["last"] in page
    assert "signed note" in told(clerk, clerk.post("/operations/approvals/send", **{"for": key}, visits="4", words="Still needs help on the stairs")); sent = every(a, "outside-request")[f"{b['patient']}:approval:{b['auth_id']}"]
    assert sent["about"]["documents"] == [n["doc"] for n in b["notes"]] and sent["ways_tried"][0]["proof"].startswith("A stand-in"); assert "already went" in told(clerk, clerk.post("/operations/approvals/send", **{"for": key}, visits="4", words="Again"))
    assert worked(a, "approval-request", b["patient"])[key]["state"] == "sent"; wait = [k for k, x in every(a, "authorizations").items() if x["pid"] == b["patient"] and not x.get("answered")]; assert len(wait) == 1
    assert "Written down" in told(clerk, clerk.post("/operations/approvals/answer", **{"for": key}, auth=wait[0], answer="Approved", visits="4", first="2026-05-25", last="2026-07-01")); assert every(a, "authorizations")[wait[0]]["approved_visits"] == 4
    assert staff("Scheduler").post("/operations/approvals/send", **{"for": key}, visits="4", words="x").status_code == 403

# ---- HH-674, ordered and never made

def test_an_ordered_visit_that_never_happened_shows_within_two_days(a, cody, film):
    cody.post("/clock", day="2026-06-15", time="23:59"); gaps = [b for b in worked(a, "visit-gap").values() if b["kind"] in ("no word", "short week")]; assert len(gaps) >= 25; late = 0
    for b in gaps:
        ends = b["date"] or b["week"][1]
        if ends > "2026-06-13": continue
        m = film.at(b["patient"], shift(ends, 2) + "T23:59")["visit-gap"]; late += 1; assert any(x["discipline"] == b["discipline"] and x["kind"] in ("no word", "short week") for x in m.values()), (b["patient"], b["what"])
    assert late >= 20

def test_a_missed_visit_with_a_written_reason_stays_quiet(a, cody):
    cody.post("/clock", day="2026-06-15", time="23:59"); docs = every(a, "documents"); wrote = {k: v for k, v in every(a, "visits").items() if v["status"] == "missed" and v.get("missed_reason") and v.get("note_id") in docs}; assert len(wrote) >= 40
    named = {b["visit"] for b in worked(a, "visit-gap").values() if b["visit"]}; assert not named & set(wrote)
    for b in worked(a, "visit-gap").values():          # a short week never counts a visit somebody already explained
        if b["kind"] == "short week": assert b["count"] <= b["ordered"] - b["made"] - b["missed"]

def test_one_explained_miss_and_one_unexplained_gap_in_the_same_week():
    """An order on a later admission must never supply the reason for the earlier short week."""
    from faith.engine import between, lines, windows
    from faith.rules import library
    now = datetime(2026, 2, 10)
    ag = engine.Agency(now, library.starting())
    p = engine.Patient("Example", now)
    p.made = defaultdict(list)
    def put(source, key, **body):
        p.add(source, key, "North", now, body)
    for start, key, count in (("2026-01-04", "First", 3), ("2026-01-25", "Second", 1)):
        put("orders", key, taken=start, text=f"{key} order", kind="Plan of care",
            frequencies=[dict(discipline="SN", visits_a_week=count, weeks=1)])
        put("visits", key + "-start", date=start, visit_type="SOC", status="done", discipline="SN", role="RN")
    put("visits", "Skipped", date="2026-01-06", visit_type="NURSE", status="missed", discipline="SN",
        missed_reason="Road closed", note_id="Note")
    put("documents", "Note", kind="Missed visit", dated="2026-01-06", text="Road closed. Doctor told.")
    b = p.book = windows.Book(p, ag)
    for ep in b.eps: b.weeks(ep)
    b.not_made()
    p.made["clock"] = [engine.Row(k, p.id, p.branch, body) for k, body in b.rows]
    p.made["visit-gap"] = [engine.Row(k, p.id, p.branch, body) for k, body in between.gaps(p, ag)]
    gap, = p.made["visit-gap"]
    assert gap.body["count"] == 1 and gap.body["missed_visits"] == ["Skipped"]
    (_, flag), = between.mismatches(p, ag)
    assert flag["order"] == "First" and flag["episode_start"] == "2026-01-04"
    assert flag["four_voices"]["order"]["says"] == "First order"
    (_, need), = lines.weeks(p, ag, lines.feeds(ag), b, "Skilled nursing visits", b.rows)
    assert "1 skilled nursing visit wasn't made" in need["what"]
    assert "1 was recorded as missed" in need["why"] and "1 visit is unexplained" in need["why"]

def test_missed_visit_audit_keeps_other_findings_and_rejects_unproven_exclusions():
    from scorer.visit_audit import compare
    case = dict(patient_id="P", evidence=["Note"])
    visit = dict(patient_id="P", visit_id="Skipped", note_id="Note", status="missed",
                 discipline="PT", date="2026-01-05", missed_reason="Snow")
    def audit(visits=(visit,), **gap):
        finding = dict(flag="ordered_visit_not_made", state="open", **gap)
        rows = [dict(source="mismatch-between", patient_id="P", body=finding)]
        result = compare(rows, [case], set(), visits)
        assert result["patient"]["stayed_quiet"] == 0
        return result["evidence"]["stayed_quiet"], result["unresolved"]
    assert audit(visit="Skipped") == (0, 0)
    assert audit(visit="Another") == (1, 0)
    assert audit(visits=(), visit="Another") == (0, 1)
    assert audit() == (0, 0)
    assert audit(discipline="PT", week=["2026-02-01", "2026-02-07"]) == (1, 0)
    same = dict(discipline="PT", week=["2026-01-04", "2026-01-10"], ordered=3, made=1, missed=1)
    assert audit(**same, count=1, missed_visits=["Skipped"]) == (1, 0)
    assert audit(**same, count=2, missed_visits=["Skipped"]) == (0, 0)
    assert audit(**same, count=1, missed_visits=["Another"]) == (0, 0)

# ---- HH-676 and HH-688, one list

HEEL = [("AIDE", "Her right heel is red"), ("RN", "Right heel red, skin whole"), ("PT", "Redness on the right heel when I took the shoe off")]
def test_three_people_who_see_one_red_heel_make_one_concern(a, cody):
    cody.post("/clock", day="2026-05-25", time="09:40"); p = next(x["p"] for x in rows(a, "select distinct patient_id p from care_team where from_at <= (select now_at from agency_clock) order by 1") if all(care(a, x["p"], r) for r, _ in HEEL) and worked(a, "patient-day", x["p"])[x["p"]]["status"] == "On service")
    for role, says in HEEL: q = as_(a, care(a, p, role)[0]); assert q.post("/operations/concerns", patient=p, said_by="I noticed it", how="In person", words=says).status_code == 302
    l = [b for b in worked(a, "concern", p).values() if b["where"] and "heel" in b["where"].lower() and b["state"] == "open"]; assert len(l) == 1 and [r["role"] for r in l[0]["reports"]][:3] == ["AIDE", "RN", "PT"] and [r["words"] for r in l[0]["reports"]][:3] == [w for _, w in HEEL]
    left = as_(a, care(a, p, "RN")[0]); left.post("/operations/concerns", patient=p, said_by="I noticed it", how="In person", words="Left heel is red too"); assert len([b for b in worked(a, "concern", p).values() if b["where"] and "heel" in b["where"].lower() and b["state"] == "open"]) == 2          # the other foot is another concern
    k = l[0]["concern"]; page = left.text(f"/operations/escalations/{k}"); assert "3 reports" in page and "Independent review" in page
    one = l[0]["reports"][2]["key"]; assert "its own" in told(left, left.post("/operations/concerns/apart", concern=k, report=one)); assert len(worked(a, "concern", p)[k]["reports"]) == 2; assert "one concern" in told(left, left.post("/operations/concerns/join", concern=k, report=one)); assert len(worked(a, "concern", p)[k]["reports"]) == 3          # a person's word wins over FAITH's guess

def test_ten_family_concerns_through_ten_people_each_reach_somebody_and_the_next_brief(a, cody, staff):
    cody.post("/clock", day="2026-05-26", time="09:00"); mine = every(a, "patients"); coming = defaultdict(list)
    for k, v in every(a, "visits").items():
        if v["status"] == "scheduled" and "2026-05-26" <= v["date"] <= "2026-05-29" and v["role"] != "AIDE": coming[v["pid"]].append(k)
    briefs = {b["visit"] for b in worked(a, "brief").values()}; free = sorted(p for p, l in coming.items() if set(l) & briefs); used, sent = set(), {}
    says = ["She fell asleep in the chair and won't eat", "He keeps scratching at his dressing", "Mom says the new pill makes her sick", "Nobody came on Friday", "Her ankles are puffy", "He was confused last night", "She can't get up the stairs now", "The bandage smells", "He is short of breath when he talks", "She says her hip hurts more"]
    who = [("RN", 1), ("PT", 1), ("OT", 1), ("LPN", 1), ("AIDE", 1), ("Scheduler", 0), ("Intake nurse", 0), ("Orders clerk", 0), ("Biller", 0), ("Patient care manager", 0)]
    for (role, clinic), w in zip(who, says):
        if clinic: p, i = next((p, care(a, p, role)[0]) for p in free if p not in used and care(a, p, role)); q = as_(a, i)
        else: q = staff(role); p = next(p for p in free if p not in used and q.row["branch"] in (mine[p]["branch"], "All"))
        used.add(p); r = q.post("/operations/concerns", patient=p, said_by="Family or a caregiver", how="Phone", words=w); assert r.status_code == 302, (role, r.status_code); assert "has it, and answers by" in told(q, r), role; sent[p] = (w, role)
    assert len(sent) == 10 and len({r for _, r in sent.values()}) == 10
    for p, (w, role) in sent.items():
        b = next(b for b in worked(a, "concern", p).values() if any(r["words"] == w for r in b["reports"])); assert b["owner"]["name"] and b["opened_at"].startswith("2026-05-26") and b["due"][:10] in ("2026-05-26", "2026-05-27"), (role, b)
        first = [x for k, x in sorted(worked(a, "brief", p).items()) if k in coming[p]]; assert first and any(any(w == r["words"] or r["concern"] == b["concern"] for r in x["raised"]) for x in first), (role, p)

def test_a_review_goes_to_a_named_person_and_then_to_their_backup(a, cody, staff):
    cody.post("/clock", day="2026-05-25", time="09:40"); boss = staff("Patient care manager", "North"); p = next(k for k, b in worked(a, "patient-day").items() if b["status"] == "On service" and every(a, "patients")[k]["branch"] == "North")
    boss.post("/operations/concerns", patient=p, said_by="The patient", how="Phone", words="The brace pinches"); k = next(b["concern"] for b in worked(a, "concern", p).values() if b["words"] == "The brace pinches"); u = f"/operations/escalations/{k}"; don, adm = staff("Director of nursing"), staff("Administrator")
    assert "has until" in told(boss, boss.post(u + "/review", to=don.row["person_id"], purpose="Does this wait until Thursday?", within="30")); page = don.text(u); key = re.search(r'name="review" value="([^"]+)"', page)[1]; say = dict(review=key, impact="Some harm", likely="Could happen", undo="Yes", decided="now", words="Send somebody today")
    assert 'name="review"' not in adm.text(u) and adm.post(u + "/decide", **say).status_code == 404          # the backup waits its turn
    cody.post("/clock", day="2026-05-25", time="10:20"); assert "No answer in time" in boss.text(u) and "Decisions waiting on you" in adm.text("/operations/tasks"); assert "sees what you decided" in told(adm, adm.post(u + "/decide", **say)); page = clean(boss.text(u)); assert "Step in now" in page and "Send somebody today" in page and "Some harm" in page
    assert "already decided" in told(don, don.post(u + "/decide", **say)); assert "Answered" in told(boss, boss.post(u + "/answer", words="Padded the brace. It doesn't pinch now.", told="The patient")); assert worked(a, "concern", p)[k]["state"] == "closed" and "already answered" in told(boss, boss.post(u + "/note", words="x"))

# ---- HH-677, a blood thinner on one list

THINNERS = re.compile(r"apixaban|warfarin|rivaroxaban|dabigatran|enoxaparin", re.I)
def test_a_blood_thinner_on_one_list_reaches_a_nurse_the_same_day(a, film, cody):
    cody.post("/clock", day="2026-06-15", time="23:59"); apart = {k: m for k, m in every(a, "medicines", "true").items() if THINNERS.search(m["medicine"]) and m.get("on_hospital_list") is not None and m.get("on_office_list") is not None and m["on_hospital_list"] != m["on_office_list"]}; assert len(apart) >= 20; loud = quiet = 0
    for k, m in apart.items():
        if not film.of(m["pid"]): continue
        came = min(r[0] for r in film.of(m["pid"]) if r[2] == "medicines" and r[3] == k); d = came.date().isoformat(); made = film.at(m["pid"], d + "T23:59"); b = made["medicine-line"].get(k)
        if not b: continue          # FAITH can't read that chart, and says so by itself
        line = [x for x in made["need-line"].values() if x["kind"] == "medicine" and x["record"][1] == k and x["state"] != "done"]
        if b["state"] == "settled": quiet += 1; assert not line, (m["pid"], line)
        elif made["patient-day"][m["pid"]]["status"] in ("On service", "Starting", "In the hospital"): loud += 1; assert len(line) == 1 and line[0]["from_whom"]["role"] in ("RN", "PT", "OT", "ST", "Intake nurse", "Patient care manager") and "blood thinner" in line[0]["why"], (m["pid"], b["state"])
    assert loud >= 10, (loud, quiet)

# ---- HH-678, supplies that came late

def test_a_supply_that_came_late_shows_missing_on_the_first_visit_it_affects(a, film):
    visits = defaultdict(list); looked = 0
    for k, v in every(a, "visits", "true").items():
        if v["status"] == "done": visits[v["pid"]].append((v["date"], k, v))
    for k, s in every(a, "supplies", "true").items():
        if not s.get("arrived") or not s.get("needed_by") or s["arrived"] <= s["needed_by"]: continue
        hit = next(((d, vid) for d, vid, v in sorted(visits[s["pid"]], key=lambda x: x[:2]) if s["needed_by"] <= d < s["arrived"] and v["role"] != "AIDE" and v["discipline"] != "MSW"), None)
        if not hit: continue          # it came before anybody went, so no visit went without
        b = film.at(s["pid"], hit[0] + "T06:00")["brief"].get(hit[1]); assert b, (s["pid"], hit); got = [x for x in b["supplies"] if x["supply"] == k]; assert got and got[0]["state"] == "missing" and "isn't here" in got[0]["words"], (s["pid"], hit, got); looked += 1
    assert looked >= 10, looked

# ---- HH-687, private cases

def test_only_its_owner_and_compliance_can_open_a_case(a, cody, staff):
    cody.post("/clock", day="2026-06-15", time="23:59"); cases = {s: every(a, s) for s in ("complaints", "incidents")}; assert len(cases["complaints"]) >= 10 and len(cases["incidents"]) >= 20; com, inc = sorted(cases["complaints"])[0], sorted(cases["incidents"])[0]
    five = [("Compliance lead", True, True), ("Quality lead", False, True), ("RN", False, False), ("Patient care manager", False, False), ("Administrator", False, False)]
    for role, c_, i_ in five:
        p = staff(role)
        for k, may in ((com, c_), (inc, i_)): r = p.get(f"/operations/cases/{k}"); assert (r.status_code == 200) == may, (role, k, r.status_code)
        text = clean(p.text("/operations/cases")); assert (com in text or not c_) and (com not in text or c_) and (inc not in text or i_), role
    assert cody.get(f"/operations/cases/{com}").status_code == 403
    with db.as_person(a, staff("Administrator").row["person_id"]) as c: assert c.execute("select count(*) n from record where source in ('complaints', 'incidents')").fetchone()["n"] == 0          # the database says so too, whatever a page does

def test_a_report_opens_a_case_its_reporter_cant_read_and_the_board_sees_counts(a, cody, staff):
    cody.post("/clock", day="2026-05-25", time="09:40"); p, nurse = next((x["p"], x["i"]) for x in rows(a, "select t.patient_id p, t.staff_id i from care_team t join person p on p.person_id = t.staff_id where p.role = 'RN' and p.active and t.from_at <= (select now_at from agency_clock) order by 1, 2")); q = as_(a, nurse); had = set(every(a, "complaints"))
    assert "has it" in told(q, q.post("/operations/cases", source="complaints", patient=p, date="2026-05-24", what="Nobody called back", words="Her son says he left two messages on Friday.")); key = (set(every(a, "complaints")) - had).pop(); b = every(a, "complaints")[key]
    assert b["owner"] == "Compliance lead" and b["due"] == "2026-06-08" and b["reported_by"] == nurse and q.get(f"/operations/cases/{key}").status_code == 403 and "Her son says" not in q.text(f"/patients/{p}") and "Her son says" not in staff("Administrator").text("/operations/cases")          # 10 business days
    lead = staff("Compliance lead"); boss = staff("Patient care manager", every(a, "patients")[p]["branch"]); assert boss.get(f"/operations/cases/{key}").status_code == 403; assert "has it now" in told(lead, lead.post(f"/operations/cases/{key}/owner", to=boss.row["person_id"])); assert boss.get(f"/operations/cases/{key}").status_code == 200          # its owner now
    adm = staff("Administrator"); page = clean(adm.text("/operations/cases")); assert "Nobody called back" in page and key not in page and "Counts only" in page
    assert "agenda" in told(adm, adm.post("/operations/cases/board", date="2026-06-18", looked_at="Callbacks that never came")); m = next(b for b in every(a, "quality-and-board-meetings").values() if b.get("looked_at") == "Callbacks that never came"); t = json.dumps(m["counts"]); assert m["counts"] and not re.search(r"MU-\d|COM-|INC-|EMP-", t)
    assert "stays on file" in told(lead, lead.post(f"/operations/cases/{key}/close", words="Called back and said sorry. Two people watch the voicemail now.", told="Yes, by phone")); assert "closed" in told(lead, lead.post(f"/operations/cases/{key}/note", words="more"))
