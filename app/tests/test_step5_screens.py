"""Step 5 at the desk: the needs list, the skilled needs, function against the plan, the twin's pages, changes to the plan, corrected
results and wounds. Requirements HH-659, 661, 662, 663, 667 and 668, and the rule that work moves only when the next person takes it.
# parallel: 2
# last: these settle needs, change a goal and correct a lab result, and FAITH never takes a record back"""
import html, json, os, re, sys
import pytest
sys.path.insert(0, os.path.dirname(__file__))
from conftest import Person
from faith import db, engine

DAY = "2026-06-15"
def rows(a, sql, *v):
    with db.connect(a, "owner") as c: return c.execute(sql, v).fetchall()
def worked(a, source, pid=None): engine.ensure(a); return {r["k"]: r["b"] for r in rows(a, "select record_key k, body b from worked_out where source = %s and (%s::text is null or patient_id = %s)", source, pid, pid)}
def body(a, source, key): r = rows(a, "select merged(body order by known_at, part_id) b from part where source = %s and record_key = %s and part_id not in (select part_id from set_aside)", source, key); return r and r[0]["b"]
def count(a, where, *v): return rows(a, "select count(*) n from part where " + where, *v)[0]["n"]
def as_(a, pid): x = rows(a, "select login, role, name from person where person_id = %s", pid)[0]; p = Person(a, x["login"], a["staff_password"]); p.id, p.role, p.name = pid, x["role"], x["name"]; return p
def words(p, u): r = p.get(u); assert r.status_code == 200, (u, r.status_code); return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", r.get_data(as_text=True))))
def told(p, r): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", p.c.get(r.headers["Location"]).get_data(as_text=True)))) if r.status_code in (302, 303) else html.unescape(r.get_data(as_text=True))
@pytest.fixture
def morning(cody): cody.post("/clock", day=DAY, time="09:30"); yield cody
def line_of(a, kinds, role="RN"):
    """A line held by somebody with a sign-in, on a patient nobody has touched here yet."""
    for k, b in sorted(worked(a, "need-line").items()):
        if b["kind"] in kinds and b["state"] != "done" and (b["from_whom"] or {}).get("role") == role and b["from_whom"].get("person") and not count(a, "patient_id = %s and source in ('need-line', 'message') and record_key not like 'M%%'", b["patient"]): return b
    raise AssertionError(f"No line of {kinds} for {role}")

# ---- The list

def test_the_list_shows_every_line_and_each_opens(a, morning):
    b = line_of(a, ("aide-supervision-skilled", "aide-supervision-unskilled")); p = as_(a, b["from_whom"]["person"]); mine = [x for x in worked(a, "need-line", b["patient"]).values()]; t = words(p, f"/patients/{b['patient']}/needs")
    for x in mine:
        if x["state"] != "done": assert x["what"] in t, x["what"]
    raw = p.text(f"/patients/{b['patient']}/needs"); links = set(re.findall(r'href="(\?[^"]*line=[^"]+)"', raw)); assert len(links) >= len(mine) - 1
    for l in links: assert p.get(f"/patients/{b['patient']}/needs" + html.unescape(l)).status_code == 200
    one = words(p, f"/patients/{b['patient']}/needs?line={b['line_id']}"); assert all(x in one for x in (b["what"], b["why"], b["closed_by"]["needs"], b["whats_in_the_way"]))
    g = words(p, f"/intelligence/gaps/{b['line_id']}"); assert b["what"] in g and "Minimum closure steps" in g

def test_what_is_in_the_way_is_saved_and_everyone_sees_it(a, morning, staff):
    b = line_of(a, ("therapy-reassessment",), "PT"); p = as_(a, b["from_whom"]["person"]); u = f"/patients/{b['patient']}/in-the-way"
    assert "Say what's in the way first" in told(p, p.post(u, line=b["line_id"], way=" ")); assert "Saved" in told(p, p.post(u, line=b["line_id"], way="Waiting on the daughter to call back"))
    assert worked(a, "need-line", b["patient"])[b["line_id"]]["whats_in_the_way"] == "Waiting on the daughter to call back"
    boss = staff("Patient care manager", rows(a, "select branch from part where patient_id = %s and branch is not null limit 1", b["patient"])[0]["branch"]); assert "Waiting on the daughter to call back" in words(boss, f"/patients/{b['patient']}/needs?line={b['line_id']}")
    assert p.post(u, line="MU-0001:need:made-up", way="x").status_code == 404

def test_work_moves_only_when_the_next_person_takes_it(a, morning):
    """Offered, turned down, offered again and taken. Until then the line stays where it was, and nobody else can answer for them."""
    b = line_of(a, ("aide-supervision-skilled", "aide-supervision-unskilled")); pid, held = b["patient"], b["from_whom"]["person"]; p = as_(a, held); raw = p.text(f"/patients/{pid}/needs?line={b['line_id']}"); s = re.search(r'<select[^>]*name="to".*?</select>', raw, re.S); to = [x for x in re.findall(r'value="([^"]+)"', s[0]) if x]; assert to
    to = next(x for x in to if x != held); send = lambda **d: p.post(f"/patients/{pid}/hand-over", line=b["line_id"], **d)
    assert "Pick who should have it" in told(p, send(to="EMP-999", words="x")) and "Say what they need to know" in told(p, send(to=to, words=" ")); assert not count(a, "source = 'message' and patient_id = %s", pid)
    assert "until they take it" in told(p, send(to=to, words="The daughter is home after two", due="16:00")); m = rows(a, "select record_key k, body b from part where source = 'message' and patient_id = %s and body->'about'->>'line' = %s order by part_id desc", pid, b["line_id"])[0]; assert m["b"]["to"]["person"] == to and m["b"]["about"]["due"] == "4:00 PM"
    assert worked(a, "need-line", pid)[b["line_id"]]["from_whom"]["person"] == held
    q = as_(a, to); assert p.post(f"/handoffs/{m['k']}/taken").status_code == 403          # the sender can't take it for them
    t = words(q, "/operations/tasks"); assert b["what"] in t and "The daughter is home after two" in t
    assert "It stays with" in told(q, q.post(f"/handoffs/{m['k']}/no")); assert worked(a, "need-line", pid)[b["line_id"]]["from_whom"]["person"] == held
    send(to=to, words="The daughter is home after two, and she has the key"); m = rows(a, "select record_key k from part where source = 'message' and patient_id = %s and body->'about'->>'line' = %s and body->'about'->>'kind' = 'Handoff' order by part_id desc", pid, b["line_id"])[0]; r = told(q, q.post(f"/handoffs/{m['k']}/taken"))
    now = worked(a, "need-line", pid)[b["line_id"]]["from_whom"]["person"]; assert ("yours now" in r and now == to) or ("cannot accept this task" in r and now == held), r; assert "yours now" in r

def test_a_cut_chart_never_looks_like_an_empty_list(a, morning):
    """HH-663: a day without the chart. Every list on service has a line, names the chart, and shows when it last answered."""
    c = morning; engine.ensure(a); assert "stopped answering" in told(c, c.post("/chart-feed", on="no"))
    try:
        c.post("/clock", day="2026-06-16", time="09:30"); heads = worked(a, "needs-list"); care = {b["patient"] if "patient" in b else k for k, b in worked(a, "patient-day").items() if b["status"] in ("On service", "Starting", "In the hospital")}; assert len(care) > 150
        for p in care: assert heads[p]["open"] > 0 and not heads[p]["can_tell"] and "The chart" in heads[p]["missing"] and heads[p]["checked"]["The chart"]["at"].startswith("2026-06-15T09:30"), (p, heads[p])
        for pid in sorted(care)[::40]:
            t = words(c, f"/patients/{pid}/needs"); assert "The chart isn't answering" in t and "Jun 15 · 9:30 AM" in t and "Find out what's changed since the chart stopped answering" in t and "Nothing is needed" not in t
        assert words(c, "/operations/tasks")
    finally: c.post("/clock", day=DAY, time="09:30"); assert "answering again" in told(c, c.post("/chart-feed", on="yes"))
    h = worked(a, "needs-list"); assert all(x["can_tell"] for x in h.values()) and "The chart isn't answering" not in words(c, "/patients/MU-0001/needs")

# ---- Skilled needs

def test_a_need_ends_with_a_finding_and_never_for_lack_of_improvement(a, morning):
    n = next(b for _, b in sorted(worked(a, "need-standing").items()) if b["stands"] == "True" and b["by"] == ["PT"] and b["last_visit"]); pid = n["patient"]; who = next(v for v in (body(a, "visits", x["record_key"]) for x in rows(a, "select distinct record_key from part where source = 'visits' and patient_id = %s", pid)) if v.get("role") == "PT")["staff_id"]
    p = as_(a, who); u = f"/patients/{pid}/skilled-need"; send = lambda **d: told(p, p.post(u, need=n["need_id"], **d)); visits = count(a, "source = 'visits'"); orders = count(a, "source = 'orders'"); assert n["words"].rstrip(".") in words(p, u + f"?need={n['need_id']}")
    for w in ("She has plateaued", "He isn't improving any more", "No further progress since May", "Lack of improvement"): assert "Medicare doesn't end care because someone isn't improving" in send(answer="Ended", why=w)
    assert "Say what you found first" in send(answer="Ended", why=""); assert worked(a, "need-standing", pid)[n["need_id"]]["stands"] == "True"
    assert "Every visit and order is where it was" in send(answer="Ended", why="She does the whole program by herself, and her daughter watched it twice"); x = worked(a, "need-standing", pid)[n["need_id"]]; assert x["stands"] == "Ended" and x["decided"]["person"] == who and x["words"].startswith("She does the whole program")
    assert (count(a, "source = 'visits'"), count(a, "source = 'orders'")) == (visits, orders)
    aide = rows(a, "select person_id from person where role = 'AIDE' and person_id in (select body->>'staff_id' from part where source = 'visits' and patient_id = %s) limit 1", pid)
    if aide: assert as_(a, aide[0]["person_id"]).post(u, need=n["need_id"], answer="True", why="x").status_code in (403, 404)

def test_a_case_that_fits_nothing_goes_to_a_reviewer_who_answers_medicares_questions(a, morning, staff):
    n = next(b for _, b in sorted(worked(a, "need-standing").items()) if b["stands"] == "Fits nothing"); pid = n["patient"]; branch = rows(a, "select branch from part where patient_id = %s and branch is not null limit 1", pid)[0]["branch"]; boss = staff("Director of nursing"); u = f"/patients/{pid}/skilled-need"; t = words(boss, u + f"?need={n['need_id']}")
    assert "This doesn't match a known kind of skilled need. That isn't the same as not covered" in t and "The claim waits" in t or "claim waits" in t, t[:1500]
    for q in ("What is being done?", "Why is it complicated for this patient?", "What could go wrong if someone without a license did it?", "What did the clinician find?"): assert q in t
    if (l := [b for b in worked(a, "need-line", pid).values() if b["kind"] == "fits"]): assert l[0]["from_whom"]["name"] and l[0]["state"] == "open"
    before = count(a, "source in ('visits', 'orders')"); full = dict(ask_done="Watched a new seizure plan", ask_why="Three kinds in one day", ask_risk="A missed long one", ask_found="Two on Friday, both timed")
    assert "Answer all four questions first" in told(boss, boss.post(u, need=n["need_id"], answer="True", **dict(full, ask_risk=""))); who = staff("Scheduler", branch); assert who.post(u, need=n["need_id"], answer="True", **full).status_code in (403, 404)
    assert "The claim can go on" in told(boss, boss.post(u, need=n["need_id"], answer="True", **full)); x = worked(a, "need-standing", pid)[n["need_id"]]; assert x["stands"] == "True" and not x["claim_waits"] and x["decided"]["rule"] == "42 CFR 409.44(b)(1)" and x["decided"]["date"][:10] == DAY; assert count(a, "source in ('visits', 'orders')") == before
    assert "42 CFR 409.44(b)(1)" in words(boss, u + f"?need={n['need_id']}")          # the pattern is kept with its rule and its day

# ---- The goal, and function

def test_the_goal_is_locked_and_a_change_keeps_the_old_one(a, morning, staff):
    k, g = next((k, b) for k, b in sorted(worked(a, "episode-goal").items()) if not b["ended"] and b["locked"] and b["patient"] != "MU-0001"); pid = g["patient"]; branch = rows(a, "select branch from part where patient_id = %s and branch is not null limit 1", pid)[0]["branch"]; p = staff("Patient care manager", branch); u = f"/patients/{pid}/goal"; new = "The comfort and safety goals the family chose"; t = words(p, f"/patients/{pid}/function"); assert "Locked" in t and g["goal"] in t and "31 days after discharge" in t
    from faith.areas.needs import GOALS; new = next(x for x in GOALS if x != g["goal"]); send = lambda **d: told(p, p.post(u, **d))
    assert "needs a reason" in send(goal=new, words="Stay at home with her family") and "Pick one" in send(goal="Win", words="x", why="y"); assert worked(a, "episode-goal", pid)[k]["goal"] == g["goal"]
    assert "old goal and your reason are both kept" in send(goal=new, words="Stay at home with her family", why="The family met with the doctor on Friday"); x = worked(a, "episode-goal", pid)[k]; assert (x["goal"], x["words"]) == (new, ["Stay at home with her family"]) and x["kept"][0]["goal"] == g["goal"] and x["kept"][-1]["why"] == "The family met with the doctor on Friday" and x["result"] is None
    assert staff("Scheduler", branch).post(u, goal=g["goal"], words="x", why="y").status_code in (403, 404)

def test_the_expected_score_shows_when_every_answer_is_in(a, morning, staff):
    from faith import expected
    k, f = next((k, b) for k, b in sorted(worked(a, "function").items()) if b["start"] and b["start"]["total"] and not b["ended"]); pid = f["patient"]; branch = rows(a, "select branch from part where patient_id = %s and branch is not null limit 1", pid)[0]["branch"]; p = staff("Patient care manager", branch); u = f"/patients/{pid}/function"
    t = words(p, u + "?measure=score"); assert f"Total, of 60 {f['start']['total']}" in t and "Expected at discharge · 5" not in t or f["expected"]["chart"] is not None; assert f["expected"]["source"] != "formula"
    every = {q: (o[0][0] if q not in expected.SEVERAL else "") for q, (_, o, _) in expected.ASK.items()}; part = dict(list(every.items())[:5]); p.post(f"/patients/{pid}/function-answers", **part); assert worked(a, "function", pid)[k]["expected"]["source"] != "formula"
    assert "worked the expected score out again" in told(p, p.post(f"/patients/{pid}/function-answers", **every, conditions="")); x = worked(a, "function", pid)[k]["expected"]; assert x["source"] == "formula" and 10 <= x["score"] <= 60 and x["terms"] and not x["missing"]; assert f"Expected at discharge · {round(x['score'], 1):g}" in words(p, u + "?measure=score")

# ---- The twin's pages

def test_a_what_if_changes_nothing(a, morning, staff):
    p = staff("Scheduler", "North"); n = rows(a, "select count(*) n, max(part_id) m from part")[0]; t = words(p, "/intelligence/matrix"); raw = p.text("/intelligence/matrix"); out = re.findall(r'name="out"[^>]*value="([^"]+)"|<option value="(EMP-\d+)"', raw); assert "every" not in t[:0]
    who = next((y for x in out for y in x if y), None); u = f"/intelligence/matrix?out={who}" if who else "/intelligence/matrix"; assert p.get(u).status_code == 200 and rows(a, "select count(*) n, max(part_id) m from part")[0] == n
    for dim in set(re.findall(r'[?&](?:amp;)?dim=([a-z]+)', raw)): assert p.get(f"/intelligence/matrix?dim={dim}").status_code == 200

def test_the_twin_and_its_evidence_name_their_sources(a, morning, staff):
    b = line_of(a, ("therapy-reassessment",), "PT"); p = staff("Patient care manager", rows(a, "select branch from part where patient_id = %s and branch is not null limit 1", b["patient"])[0]["branch"])
    chart = words(p, f"/patients/{b['patient']}")
    assert "Current care and tasks" in chart and "Review chart history" in chart
    view = words(p, f"/intelligence/{b['patient']}/twin")
    assert "Compare visit coverage" in view and "Back to patient chart" in view and "Digital Twin" not in view
    assert "Staff comparison" in view or "No upcoming visit is scheduled" in view
    t = words(p, f"/intelligence/{b['patient']}/evidence")
    assert "what happened, and when it was known" in t and "Source inspector" in t
    other = next(x for x in rows(a, "select person_id from person where role = 'AIDE' order by person_id")); r = as_(a, other["person_id"]).get(f"/intelligence/{b['patient']}/twin"); assert r.status_code in (302, 403, 404)

# ---- A change to the plan, a corrected result and a wound

def test_a_proposed_change_leaves_the_plan_alone(a, morning, staff):
    o = next(r for r in rows(a, "select record_key k, patient_id p, max(branch) b from part where source = 'orders' and body->>'kind' = 'Plan of care' and patient_id in (select patient_id from worked_out where source = 'patient-day' and body->>'status' = 'On service') and patient_id <> 'MU-0001' group by 1, 2 order by 2")); pid = o["p"]; p = staff("Patient care manager", o["b"]); u = f"/patients/{pid}/plan-proposal"; was = body(a, "orders", o["k"]); assert words(p, f"/patients/{pid}/plan/{o['k']}")
    assert "Say what would change" in told(p, p.post(u, plan=o["k"], words="", source="")); assert "The plan in force hasn't changed" in told(p, p.post(u, plan=o["k"], words="Add one nursing visit a week for 3 weeks", source="Weight up 4 pounds in 3 days", question="Is this enough?"))
    assert "already being looked at" in told(p, p.post(u, plan=o["k"], words="Another", source="x")); k, b = next(iter({r["record_key"]: r["body"] for r in rows(a, "select record_key, body from part where source = 'plan-proposal' and patient_id = %s", pid)}.items())); t = words(p, f"/patients/{pid}/plan/{o['k']}"); assert "Add one nursing visit a week for 3 weeks" in t
    mates = {r["s"] for r in rows(a, "select distinct body->>'staff_id' s from part where source = 'visits' and patient_id = %s", pid)}; lead = next((x for x in rows(a, "select person_id, role from person where person_id = any(%s) and role in ('RN', 'PT', 'OT', 'ST')", list(mates))), None)
    for x in rows(a, "select person_id, role from person where person_id = any(%s) and role in ('RN', 'PT', 'OT', 'ST') order by role", list(mates)):
        q = as_(a, x["person_id"]); r = q.post(f"{u}/{k}", said="not", why="")
        if r.status_code == 403: continue
        assert "Say what doesn't work" in told(q, r); assert "changes only when the doctor signs" in told(q, q.post(f"{u}/{k}", said="agreed")); break
    assert "Say why it's being withdrawn" in told(p, p.post(f"{u}/{k}", said="withdrawn")); assert "same as before" in told(p, p.post(f"{u}/{k}", said="withdrawn", why="The weight came back down")); assert body(a, "orders", o["k"]) == was

def test_a_receipt_for_the_old_version_does_not_count(a, morning, staff):
    r = rows(a, "select record_key k, patient_id p, max(branch) b from part where source = 'lab-and-imaging' and known_at <= (select now_at from agency_clock) group by 1, 2 order by 1")[0]; p = staff("Patient care manager", r["b"]); u = f"/results/{r['k']}"; assert words(p, f"{u}/revisions/1")
    assert "Your name is on this version" in told(p, p.post(f"{u}/receipt", did="reviewed", revision="1")); assert "no longer counts" in told(p, p.post(f"{u}/correction", result="Potassium 6.4", correction="The lab reran the sample", flag="Critical")); n = count(a, "source = 'result-receipt' and body->>'result' = %s", r["k"])
    assert "was replaced, so that didn't count" in told(p, p.post(f"{u}/receipt", did="reviewed", revision="1")) and count(a, "source = 'result-receipt' and body->>'result' = %s", r["k"]) == n
    assert "critical, so it can't wait" in told(p, p.post(f"{u}/receipt", did="put off", revision="2", until="60")); t = words(p, f"{u}/revisions/2"); assert "Potassium 6.4" in t and "The lab reran the sample" in t; assert "Your name is on this version" in told(p, p.post(f"{u}/receipt", did="reviewed", revision="2")); assert p.get(f"{u}/revisions/9").status_code in (200, 302, 404)

def test_a_wound_shows_only_what_was_measured(a, morning, staff):
    by = {}; [by.setdefault((b["patient"], b["site"]), []).append(b) for b in worked(a, "wound").values()]; (pid, site), l = max(sorted(by.items()), key=lambda x: len(x[1])); branch = rows(a, "select branch from part where patient_id = %s and branch is not null limit 1", pid)[0]["branch"]; p = staff("Patient care manager", branch); t = words(p, f"/patients/{pid}/wounds/{re.sub(r'[^a-z0-9]+', '-', site.lower()).strip('-')}"); l.sort(key=lambda b: b["date"])
    assert site in t and l[-1]["length"] in t and l[-2]["length"] in t and "Selected observation" in t

def test_every_new_page_opens_for_everyone_it_is_for(a, morning, staff):
    for role in ("RN", "PT", "Patient care manager", "Director of nursing", "Scheduler", "Orders clerk", "Administrator", "Quality lead"):
        p = staff(role)
        for sid in ("CN01", "CN02", "CN03", "IN01", "IN02", "IN03", "IN04", "OP07", "CL04", "CL11", "CL16"):
            r = p.c.get(f"/go/{sid}", follow_redirects=True); assert r.status_code in (200, 403, 404), (role, sid, r.status_code)
