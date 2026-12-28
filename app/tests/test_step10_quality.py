"""Quality (QA01 to QA07) and what SHP does, counted a second way from the raw files where there's something to count (HH-669, HH-686, HH-724, D150).
Medicare's published numbers are read here straight from its own files, byte for byte, and never through the page that shows them.
# last: projects and reports are written down, and FAITH never takes a record back"""
import ast, csv, glob, hashlib, html, io, json, os, re, sys
from collections import Counter
from datetime import date, datetime, timedelta
from fractions import Fraction
from math import comb
import pytest
sys.path.insert(0, os.path.dirname(__file__))
from conftest import Person
from test_every_button import walk
from test_step8_family import home, mia, odessa          # the patient's own door, for the words a patient can be sent
from test_step9_growth import as_, at, every, main_, page, raw, rows, text, told
from faith import access, db, engine, store, web
from faith.areas import quality as q
from faith.engine.measures import LIVE
DAY = datetime(2026, 6, 16, 10, 30); TODAY = DAY.date(); BRANCHES = ("North", "South", "East", "West"); HERE = os.path.dirname(os.path.abspath(q.__file__)); RULES = os.path.join(HERE, "..", "rules"); FILES = os.path.join(RULES, "medicare", "published")
PAGES = {"QA01": "/quality/programs", "QA02": "/quality/submissions/2026-Q2", "QA03": "/quality/previews", "QA04": "/quality/surveys/2026-05", "QA05": "/quality/benchmarks", "QA06": "/quality/projects/all", "QA07": "/quality/reports/new", "QBH": "/quality/behind?measure=OM-01T", "SHP": "/quality/shp"}

@pytest.fixture(scope="module", autouse=True)
def june(a):
    top = rows(a, "select max(batch_id) b from batch")[0]["b"]; was = rows(a, "select now_at from agency_clock")[0]["now_at"]; at(a, DAY); yield
    rows(a, "update agency_clock set now_at = %s, chart_stopped = null", was); rows(a, "delete from part where batch_id > %s", top); rows(a, "update worked_state set version = 'none'")
@pytest.fixture(scope="module")
def lead(a): return as_(a, "Quality lead")
def add_part(a, source, key, body, patient=None):
    with db.as_person(a, "FAITH-ENGINE") as c: store.put(c, source, key, body, patient, why="A test")
def total(t, what="data-total"): return int(re.search(rf'{what}="(\d+)"', t)[1])
def cells(t, id): return [[text(x).strip() for x in re.findall(r"<td.*?</td>", r, re.S)] for r in re.findall(r"<tr.*?</tr>", re.search(rf'data-row="{id}".*?</table>', t, re.S)[0], re.S)]
def the_rows(t): return {m[1]: [text(x).strip() for x in re.findall(r"<td.*?</td>", m[0], re.S)] for m in re.finditer(r'<tr[^>]*data-row="([^"]+)".*?</tr>', t, re.S)}
def hidden(t): return html.unescape(t)

# ---- What Medicare said about each assessment (QA01, QA02)

def by_hand(quarter=None, branch=None):
    """Finished and sent by yesterday, from the raw files. A day's paper is known at the end of that day."""
    where = {p["patient_id"]: p["branch"] for p in every("patients")}; last = (TODAY - timedelta(1)).isoformat(); of = lambda t: f"{t[:4]}-Q{(int(t[5:7]) + 2) // 3}"
    l = [x for x in every("assessments") if x["completed"] and x["completed"] <= last and (not quarter or of(x["completed"]) == quarter) and (not branch or where[x["patient_id"]] == branch)]
    sent = [x for x in l if x["sent_to_medicare"] and x["sent_to_medicare"] <= last]; return dict(done=len(l), sent=len(sent), yes=sum(x["medicare_reply"] == "Accepted" for x in sent), left=len(l) - len(sent))
def test_what_medicare_took_is_the_same_counted_from_the_raw_files(a, lead):
    for quarter, b in (("2026-Q2", ""), ("2026-Q1", ""), ("2026-Q2", "West")):
        x, whole = by_hand(quarter, b), by_hand(None, b); t = text(main_(lead, f"/quality/programs?quarter={quarter}&branch={b}")); assert x["sent"] > 100
        assert f"Medicare accepted {x['yes']:,} / {x['sent']:,} 0 turned down • 0 with no answer" in t and f"Still to send {whole['left']}" in t, (quarter, b, x, whole)
        for show, n in (("all", x["sent"]), ("accepted", x["yes"]), ("send", x["left"]), ("needs", 0)): assert total(main_(lead, f"/quality/submissions/{quarter}?show={show}&branch={b}")) == n, (quarter, b, show)
    assert by_hand()["left"] == 199 and "The first is due Jun 27" in text(main_(lead, PAGES["QA01"]))
def test_the_list_behind_a_count_holds_every_assessment_once(a, lead):
    n = by_hand("2026-Q2")["left"]; seen = []
    for p in range(1, -(-n // q.SIZE) + 1): seen += re.findall(r"for=(MU-\d+-A\d+)", " ".join(re.findall(r'<a href="([^"]+)"><div', main_(lead, f"/quality/submissions/2026-Q2?show=send&p={p}"))))
    if not seen: pytest.fail("no rows were found")
    last = (TODAY - timedelta(1)).isoformat(); want = {x["assessment_id"] for x in every("assessments") if x["completed"] and "2026-04-01" <= x["completed"] <= last and not (x["sent_to_medicare"] and x["sent_to_medicare"] <= last)}; assert set(seen) == want and len(seen) == n

def test_upcoming_and_overdue_submissions_open_the_exact_deadline(lead, monkeypatch):
    original = q.receipts
    def overdue(c, today, branch=""):
        values = original(c, today, branch)
        next(x for x in values if x["state"] == "send").update(due="2026-06-12", state="late", late=True)
        return values
    monkeypatch.setattr(q, "receipts", overdue)
    all_pending = "/quality/submissions/all?show=send"
    deadline = all_pending + "&due=2026-06-12"
    assert deadline in hidden(page(lead, PAGES["QA01"]))
    assert total(main_(lead, all_pending)) == by_hand()["left"]
    view = main_(lead, deadline)
    assert total(view) == 1 and "Show all deadlines" in view and "Due Jun 12, 2026" in view
def test_one_that_isnt_finished_yet_isnt_waiting_to_go(a, lead):
    with db.as_person(a, lead.id) as c: was = len(q.receipts(c, TODAY))
    add_part(a, "assessments", "MU-0001-A99", dict(started="2026-06-15", reason_name="Recertification"), "MU-0001")
    try:
        with db.as_person(a, lead.id) as c: assert len(q.receipts(c, TODAY)) == was
    finally: rows(a, "delete from part where record_key = 'MU-0001-A99'"); rows(a, "update worked_state set version = 'none'"); engine.ensure(a, whole=True)
def test_a_share_never_rounds_up_to_all_of_them():
    assert [q.share(*x) for x in ((9999, 10000), (1, 100000), (20, 20), (0, 40), (19, 19), (3, 7), (956, 961))] == ["99.9%", "0.1%", "100%", "0%", "19 of 19", "3 of 7", "99.5%"]
@pytest.fixture(scope="module")
def bad(a):
    """Five that didn't go the way they should, and one old no that a newer yes already answered."""
    last = (TODAY - timedelta(1)).isoformat(); l = sorted((x for x in every("assessments") if x["sent_to_medicare"] and "2026-06-10" <= x["sent_to_medicare"] <= last), key=lambda x: x["assessment_id"])[:6]; keys = [x["assessment_id"] for x in l]
    for x, (on, reply) in zip(l, (("2026-06-16", "Rejected: the birth date doesn't match"), ("2026-06-16", "Rejected"), ("2026-06-16", None), ("2026-06-16", "Held for review"), ("2026-06-16", "ACCEPTED"), ("2026-06-01", "Rejected: old form"))): add_part(a, "assessments", x["assessment_id"], dict(sent_to_medicare=on, **({"medicare_reply": reply} if reply else {})), x["patient_id"])
    yield l
    rows(a, "delete from part where source = 'assessments' and record_key = any(%s) and known_at = %s", keys, DAY); rows(a, "update worked_state set version = 'none'"); engine.ensure(a, whole=True)
def test_one_that_was_turned_down_says_why_and_who_fixes_it(a, lead, bad):
    x = bad[0]; t = main_(lead, f"/quality/submissions/all?show=needs&for={x['assessment_id']}"); s = text(t); assert total(t) == 4
    assert "Medicare turned it down: the birth date doesn't match" in s and "The patient care manager asks whoever did the assessment to correct it" in s and f'href="/assessments/{x["assessment_id"]}/review"' in t and f'href="/patients/{x["patient_id"]}"' in t
    assert "Prepare correction" in s and "Accepted" in s and "Sent again" in s          # the first answer stays where it was
    s = text(main_(lead, f"/quality/submissions/all?show=needs&for={bad[1]['assessment_id']}")); assert "The record doesn't say why" in s
def test_nothing_is_called_accepted_without_an_answer_that_says_so(a, lead, bad):
    n = by_hand("2026-Q2"); t = text(main_(lead, PAGES["QA01"])); assert f"Medicare accepted {n['yes'] - 4} / {n['sent']} 2 turned down • 2 with no answer" in t and "2 records need a correction" in t and "2 records went and have no yes or no yet" in t
    for i, word, more in ((2, "No answer yet", "Find out what happened to this one before anybody sends another"), (3, "Can't tell", "Medicare's answer was “Held for review”")):
        s = text(main_(lead, f"/quality/submissions/all?show=needs&for={bad[i]['assessment_id']}")); assert more in s and f"Medicare's answer {word}" in s, i
def test_a_late_no_to_an_old_sending_cant_undo_a_newer_yes(a, lead, bad):
    ok = hidden(main_(lead, f"/quality/submissions/all?show=accepted&for={bad[5]['assessment_id']}")); s = text(ok); assert "Medicare has it" in s and "2 times sent" in s and "Turned down" in s
    with db.as_person(a, lead.id) as c: st = {x["key"]: x["state"] for x in q.receipts(c, TODAY)}
    assert [st[x["assessment_id"]] for x in bad] == ["rejected", "rejected", "waiting", "unclear", "accepted", "accepted"]
def test_when_the_chart_stops_there_is_no_share(a, lead):
    rows(a, "update agency_clock set chart_stopped = %s", datetime(2026, 6, 10, 8, 0))
    try: t = text(main_(lead, PAGES["QA01"])); s = text(main_(lead, PAGES["QA02"]))
    finally: rows(a, "update agency_clock set chart_stopped = null"); engine.ensure(a, whole=True)
    assert "Nothing sent or answered after Jun 10 · 8:00 AM is here" in t and "Nothing sent or answered after" in s and not re.search(r"\d% [\d,]+ accepted", t)
def test_opening_a_receipt_is_written_down_with_the_patient(a, lead):
    x = next(x for x in every("assessments") if x["sent_to_medicare"] == "2026-06-10"); n = "select count(*) n from log where person_id = %s and patient_id = %s and what = 'What Medicare said about an assessment'"; before = rows(a, n, lead.id, x["patient_id"])[0]["n"]
    page(lead, f"/quality/submissions/all?show=all&for={x['assessment_id']}"); assert rows(a, n, lead.id, x["patient_id"])[0]["n"] == before + 1

# ---- Medicare's numbers, exactly (QA03, QA05, HH-669)

def published(name): return list(csv.DictReader(io.StringIO(open(os.path.join(FILES, name), "rb").read().decode("utf-8-sig"))))
def shown(t): return {(html.unescape(m[1]), m[2]): html.unescape(m[3]) for m in re.finditer(r'data-medicare="([^"]+)" data-place="([^"]+)">([^<]*)<', t)}
def test_HH_669_the_files_are_the_ones_medicare_put_out():
    want = {"HH_National_Oct2026.csv": "6678b975b4a35c790d7f6ffaef7bafc786f4d3051cbf1f5f8d07137db51b3a45", "HH_State_Oct2026.csv": "429164972e7aa65b16a7a19928b3a2c8d4975c7081d514711f7d3bfa7ffb2d69", "HHCAHPS_National_Oct2026.csv": "defd760396df67cbc64c63a36d968219635020b20c8ee457ceed2e4fffcf8400"}
    assert {n: hashlib.sha256(open(os.path.join(FILES, n), "rb").read()).hexdigest() for n in want} == want
    about = json.load(open(os.path.join(FILES, "about.json"), encoding="utf-8")); assert {x["file"] for x in about["files"]} == set(want) and all(x["released"] == "2026-10-21" and x["address"].startswith("https://data.cms.gov/") for x in about["files"]); assert {x["column"] for x in about["columns"]} >= set(published("HH_National_Oct2026.csv")[0]) - {"Country"}
def test_HH_669_ten_numbers_match_medicares_file_to_the_last_character(lead):
    nation, survey, state = published("HH_National_Oct2026.csv")[0], published("HHCAHPS_National_Oct2026.csv")[0], {r["State"]: r for r in published("HH_State_Oct2026.csv")}
    ten = ["How often the home health team began their patients' care in a timely manner", "Discharge Function Score", "DTC National Observed Rate", "PPH National Observed Rate", "PPR National Observed Rate", "Star Rating 4.5 Percentage", "Quality of Patient Care Star Rating"]
    for st in ("TX", "WY", "GU"):
        t = shown(main_(lead, f"/quality/benchmarks?state={st}")); assert all(t[(c, "Nation")] == nation[c] for c in ten) and t[(ten[0], st)] == state[st][ten[0]] and t[(ten[1], st)] == state[st][ten[1]]
        assert {c for c, p in t if p == "Nation"} == (set(nation) | set(survey)) - {"Country"}, "a number Medicare published isn't on the page"
        for (c, p), v in t.items():
            if p == "Nation": assert v == {**survey, **nation}[c], (c, v)
            else: assert v in (state[st].get(c), *[x for k, x in state[st].items() if "spends" in k.lower()]), (c, p, v)
    assert t[("Star Rating 4.5 Percentage", "Nation")] == "9.00" and shown(main_(lead, "/quality/previews?state=TX"))[("Star Rating 4.5 Percentage", "Nation")] == "9.00"          # the zeros stay
@pytest.mark.parametrize("u", ["/quality/benchmarks?state=TX&measure=OM-01T", "/quality/benchmarks?state=TX&measure=M03.02", "/quality/benchmarks?state=TX&measure=M03.10", "/quality/benchmarks?state=TX&measure=OM-DTC", "/quality/previews?state=TX&for=score"])
def test_HH_669_no_figure_on_the_page_uses_both(lead, monkeypatch, u):
    """Change every number Medicare published and look again. Only Medicare's own places may move, so nothing else was made from them. Then the other way round."""
    bare = lambda t: re.sub(r'(<(\w+)[^>]*data-medicare="[^"]+" data-place="[^"]+">)[^<]*', r"\1", re.sub(r'width:[\d.]+%" aria-hidden="true"></i><b', "<b", t)); was = main_(lead, u); real = q.published(); turn = lambda v: re.sub(r"\d", lambda m: str((int(m[0]) + 3) % 10), v)
    fake = {**real, "nation": {k: (turn(v), x) for k, (v, x) in real["nation"].items()}, "states": {s: {k: v if k == "State" else turn(v) for k, v in r.items()} for s, r in real["states"].items()}}
    monkeypatch.setattr(q, "published", lambda: fake); now = main_(lead, u); assert shown(now) != shown(was) and bare(now) == bare(was)
    monkeypatch.setattr(q, "published", lambda: real); counts = q.counts
    monkeypatch.setattr(q, "counts", lambda c, ids=None: {i: {b: {**x, "hits": x["hits"] // 2} for b, x in by.items()} for i, by in counts(c, ids).items()}); assert shown(main_(lead, u)) == shown(was)
def test_HH_669_the_dates_and_what_the_file_leaves_out_are_said(lead):
    t = text(main_(lead, "/quality/benchmarks?measure=OM-01T")); assert "Published Oct 21, 2026. The file doesn't say which months it covers." in t and "That's after this agency's own day, Jun 16, 2026" in t and "April 2025 to March 2026" in t
    for i, m in LIVE.items():
        if m["cms"]: assert "Why they aren't the same number " + m["cms"][1] in text(main_(lead, f"/quality/benchmarks?measure={i}")), i
    assert "https://data.cms.gov/" in page(lead, "/quality/benchmarks")
def test_no_state_is_picked_for_anybody(lead):
    for u in ("/quality/benchmarks", "/quality/previews", "/quality/benchmarks?state=ZZ"): t = main_(lead, u); assert not {p for _, p in shown(t)} - {"Nation"} and '<option value="" selected' in t.replace('selected=""', "selected"), u
def test_our_own_numbers_are_the_engines_and_open_to_their_patients(a, lead):
    for i in (i for i, m in LIVE.items() if m["cms"]):
        by = {r["b"]["branch"]: r["b"] for r in rows(a, "select body b from worked_out where source = 'measure' and body->>'measure' = %s", i)}; n, of = sum(x["hits"] for x in by.values()), sum(x["of"] for x in by.values()); t = main_(lead, f"/quality/benchmarks?measure={i}"); s = text(t)
        assert f"{n:,} of {of:,} {LIVE[i]['unit']}s" in s and all(f"{x['hits']:,}/{x['of']:,}" in s for x in by.values()); assert re.search(rf'href="/measures/{i}/patients\??"', t) and page(lead, f"/measures/{i}/patients")
        assert ("by more than luck explains" in s) == any(x["stands_out"] for x in by.values())
def test_the_agencys_own_made_up_reports_show_as_they_came(lead):
    t = hidden(main_(lead, "/quality/previews")); got = {(m[1], m[2]): m[3] for m in re.finditer(r'data-report="([^"]+)" data-period="([^"]+)">([^<]*)<', t)}; want = {(r["measure"], r["period"]): str(r["agency_percent"]) for r in raw("medicare-reports")}; assert got == want and len(got) == 20
def test_no_star_or_score_is_ever_guessed(lead):
    need = list(csv.DictReader(open(os.path.join(RULES, "quality", "rating-inputs.csv"), encoding="utf-8"))); assert not any(r["state"] == "here" for r in need); reg = {r["measure_id"]: r for r in csv.DictReader(open(os.path.join(HERE, "..", "..", "..", "registers", "MEASURES-ADDED.csv"), encoding="utf-8"))}
    assert all((r["weight_larger"], r["weight_smaller"]) == (reg[r["input_id"]]["vbp_weight_larger"], reg[r["input_id"]]["vbp_weight_smaller"]) for r in need if r["input_id"] in reg)
    for u, on, n in (("/quality/previews", "stars", 8), ("/quality/previews?for=score", "value_based", 12)):
        t = main_(lead, u); s = text(t); l = [r for r in need if r[on] == "yes"]; assert len(l) == n and f"0 of {n} inputs are here" in s and s.count("Can't be worked out") == 3 and "Our estimate Held back" in s
        assert all(r["name"] in s and r["here"] in s and r["takes"] in s for r in l); assert re.findall(r"(\S+) out of 5", s) == [published("HH_National_Oct2026.csv")[0]["Quality of Patient Care Star Rating"]]

# ---- The patient survey (QA04, HH-686)

def test_HH_686_the_months_are_the_companys_and_a_small_one_has_no_percent(lead):
    for r in raw("patient-survey-by-month"):
        u = f"/quality/surveys/{r['month']}"
        if r["month"] > "2026-05": assert lead.get(u).status_code == 404, u; continue
        t = main_(lead, u); s = text(t); body = s.split("Month by month")[0]; assert f"Sent {r['sent']}" in s and f"Answered {r['answered']}" in s and all(html.escape(c, quote=False) in hidden(t) or c in hidden(t) for c in r["comments"])
        if r["answered"] < 20: assert "%" not in body and "Under 20 there's no percent" in body, u
        else: assert all(f"{r[k]}%" in body for k in ("care_percent", "communication_percent", "would_recommend_percent"))
    row = re.search(r"<tr[^>]*>(?:(?!</tr>).)*March 2026.*?</tr>", main_(lead, "/quality/surveys/2026-05"), re.S)[0]; assert "%" not in row and row.count("Too few") == 3; assert lead.get("/quality/surveys/2099-01").status_code == 404 and lead.get("/quality/surveys/nonsense").status_code == 404
def test_HH_686_nobody_who_works_here_is_named_on_it(a, lead):
    team = [r["name"] for r in rows(a, "select name from person where kind = 'person'")]; months = [f"/quality/surveys/2026-0{m}" for m in range(1, 6)]
    for u in months: s = text(main_(lead, u)); assert not [n for n in team if n in s], u
    nurse = rows(a, "select name from person where role = 'RN' order by person_id limit 1")[0]["name"].split()[0]
    add_part(a, "patient-survey-by-month", rows(a, "select record_key k from part where source = 'patient-survey-by-month' and body->>'month' = '2026-04'")[0]["k"], dict(comments=[f"{nurse} was late twice", "Kind people"])); s = text(main_(lead, "/quality/surveys/2026-04")); assert nurse not in s and "Kind people" in s and "1 comment names somebody" in s

def test_the_two_front_doors_dont_know_the_survey_exists(): assert not [r for r, d in access.FAMILY.items() for s in d if "survey" in s or "measure" in s or "medicare" in s]

# ---- One change, and whether it worked (QA06)

def luck_by_hand(x, n, y, m, low):
    """The chance of this few (or this many) since, if the change made no difference: every way the same bad ones could have fallen."""
    k, all_ = x + y, n + m; return float(sum(Fraction(comb(m, i) * comb(n, k - i), comb(all_, k)) for i in range(max(0, k - n), min(k, m) + 1) if (i <= y if low else i >= y)))
@pytest.mark.parametrize("then, since", [((13, 136), (0, 22)), ((40, 200), (12, 180)), ((40, 200), (38, 190)), ((5, 100), (22, 110)), ((1, 5), (0, 5)), ((10, 100), (10, 100))])
def test_a_change_is_only_called_better_when_luck_wouldnt_explain_it(then, since):
    state, line = q.judge("OM-01T", then, since, (90, 30)); a_, b_ = then[0] * since[1], since[0] * then[1]
    want = "same" if a_ == b_ else ("better" if luck_by_hand(*then, *since, True) <= .05 else "maybe") if b_ < a_ else ("worse" if luck_by_hand(*then, *since, False) <= .05 else "maybe worse"); assert state == want, (state, want); assert ("luck" in line) == (state != "same")
def test_a_plain_count_is_judged_by_how_many_days_it_had():
    assert q.judge("M03.06", (8, 8), (2, 2), (90, 30))[0] == "maybe" and q.judge("M03.06", (9, 9), (2, 2), (90, 30))[0] == "maybe" and q.judge("M03.06", (60, 60), (3, 3), (90, 30))[0] == "better" and q.judge("M03.06", (9, 9), (3, 3), (90, 30))[0] == "same" and q.judge("M03.06", (3, 3), (12, 12), (90, 30))[0] == "worse" and q.judge("OM-01T", (3, 40), (0, 0), (90, 0))[0] == "waiting"
MADE = dict(measure="OM-01T", branch="North", change="Intake calls the family the hour a referral is accepted", why="Most late starts wait a day for a time", who1="Intake coordinator", min1="120", who2="Scheduler", min2="46")
@pytest.fixture(scope="module")
def going(a, lead):
    """One project, started from what the board decided in May."""
    t = main_(lead, "/quality/projects/all"); key = next(r["k"] for r in rows(a, "select record_key k, body b from part where source = 'quality-and-board-meetings'") if (r["k"].endswith("2"))); assert f"from={key}#begin" in t
    f = main_(lead, f"/quality/projects/all?from={key}"); assert re.search(r'value="OM-01T" selected', f) and re.search(r'value="North" selected', f) and re.search(rf'value="{lead.id}" selected', f)
    r = lead.post("/quality/projects", **MADE, owner=lead.id, meeting=key, again="2026-07-16"); x = r.headers["Location"].rsplit("/", 1)[1]; assert x.startswith("improvement-"); return x
def body(a, key): return rows(a, "select merged(body order by known_at, part_id) b from part where record_key = %s", key)[0]["b"]
def test_a_project_starts_with_the_count_frozen_and_somebodys_name_on_it(a, lead, going):
    b = body(a, going); l = rows(a, "select body b from worked_out where source = 'measure-rows' and record_key = 'OM-01T:North'")[0]["b"]["rows"]; late = [r for r in l if not r[1]]
    assert b["start"]["bad"] == len(late) and b["start"]["of"] == len(l) and {r[1] for r in b["start"]["rows"]} == {r[0] for r in late}; t = main_(lead, f"/quality/projects/{going}"); s = text(t); assert f"{len(late)} of {len(l)} went wrong in the" in s and lead.name in s and "Nothing has come up to count since it began" in s and "120 min" in s
    assert total(main_(lead, f"/quality/behind?project={going}&side=start")) == len(late) and "Open the project" in s and "Next look Jul 16" in text(main_(lead, PAGES["QA01"]))
@pytest.mark.parametrize("change, says", [(dict(measure=""), "Pick what should get better"), (dict(measure="M03.02"), "Pick what should get better"), (dict(measure="M04.05"), "Pick what should get better"), (dict(branch="Nowhere"), "Pick what should get better"), (dict(change="Try"), "Say what changes"), (dict(why=""), "Say what changes"), (dict(min1="lots"), "Minutes have to be a number"), (dict(again="2026-06-16"), "Pick a day"), (dict(again="2027-06-16"), "Pick a day"), (dict(again="soon"), "Pick a day"), (dict(owner="EMP-001"), "Pick who has it"), (dict(owner="nobody"), "Pick who has it"), (dict(), "already an open project")])
def test_a_project_that_doesnt_say_enough_isnt_started(a, lead, going, change, says):
    n = rows(a, "select count(*) n from part where source = 'improvement'")[0]["n"]; assert says in told(lead, "/quality/projects", **{**MADE, "owner": lead.id, "again": "2026-07-16", **change}) and rows(a, "select count(*) n from part where source = 'improvement'")[0]["n"] == n
def test_an_owner_has_to_be_able_to_open_what_they_have(a, lead, going):
    south = as_(a, "Branch manager", "South"); assert "Pick who has it" in told(lead, "/quality/projects", **{**MADE, "measure": "WM-PKT", "owner": south.id, "again": "2026-07-16"}) and "Pick who has it" in told(lead, "/quality/projects", **{**MADE, "measure": "WM-PKT", "branch": "All", "owner": south.id, "again": "2026-07-16"})
    for p, code in ((as_(a, "Branch manager", "North"), 200), (south, 404), (as_(a, "Patient care manager", "North"), 200)): assert p.get(f"/quality/projects/{going}").status_code == code, p.name
    t = main_(south, "/quality/projects/all"); assert "Intake calls the family" not in t and 'value="All"' not in t and as_(a, "Branch manager", "North").name not in t
def test_the_look_after_says_what_changed_and_what_it_cost(a, lead, going):
    other = lead.post("/quality/projects", **{**MADE, "measure": "M04.02", "branch": "South"}, owner=lead.id, again="2026-07-16").headers["Location"]; at(a, datetime(2026, 7, 20, 10, 30))
    try:
        l = [r for r in rows(a, "select body b from worked_out where source = 'measure-rows' and record_key = 'M04.02:South'")[0]["b"]["rows"] if r[5][:10] >= "2026-06-16"]; day_one = [r for r in l if r[5][:10] == "2026-06-16"]; assert day_one and f"{sum(not r[1] for r in l) - sum(not r[1] for r in day_one):,} of {len(l) - len(day_one):,}" in text(main_(lead, other)), "the day it began isn't after"
        l = [r for r in rows(a, "select body b from worked_out where source = 'measure-rows' and record_key = 'OM-01T:North'")[0]["b"]["rows"] if r[5] > "2026-06-16"]; bad, of = sum(not r[1] for r in l), len(l); assert of >= 20
        t = main_(lead, f"/quality/projects/{going}"); s = text(t); was = body(a, going)["start"]; state = q.judge("OM-01T", [was["bad"], was["of"]], [bad, of], (91, 34))
        assert state[1] in s and f"{bad} of {of}" in s and "Some of each" in s and ("Better" in s) == (state[0] == "better") and total(main_(lead, f"/quality/behind?project={going}&side=since")) == bad
        assert "Say what happens next" in told(lead, f"/quality/projects/{going}/look", step="", decided="go", again="2026-08-20") and "Pick a day" in told(lead, f"/quality/projects/{going}/look", step="Go on", decided="go", again="2026-07-01") and "Minutes have to be a number" in told(lead, f"/quality/projects/{going}/look", step="Go on", decided="go", again="2026-08-20", now0="-5"); assert not body(a, going)["looks"]
        assert "We look again Aug 20" in told(lead, f"/quality/projects/{going}/look", step="Sample 10 records", decided="go", again="2026-08-20", now0="95", now1="81"); s = text(main_(lead, f"/quality/projects/{going}"))
        assert all(x in s for x in ("−25 min", "+35 min", "+10 min", "It takes 10 more minutes a week overall", "It went up for Scheduler", "Sample 10 records", "Look 2")); b = body(a, going); assert b["why"] == MADE["why"] and b["start"] == was and b["looks"][0]["bad"] == bad
        assert "This project is finished" in told(lead, f"/quality/projects/{going}/look", step="Teach the other branches", decided="keep") and "This one is finished" in told(lead, f"/quality/projects/{going}/look", step="Again", decided="go", again="2026-08-20"); s = text(main_(lead, f"/quality/projects/{going}")); assert "Make it the way we work" in s and "Record reassessment" not in s and len(body(a, going)["looks"]) == 2
        # Moving the practice clock cannot change the result behind a finished decision.
        saved = body(a, going)["looks"][-1]
        assert len(saved["rows"]) == bad and sum(r[2] for r in saved["months"]) == of
        at(a, datetime(2026, 8, 3, 10, 30))
        finished = text(main_(lead, f"/quality/projects/{going}"))
        assert f"{bad} of {of}" in finished and "The final result was saved on Jul 20, 2026" in finished
        assert total(main_(lead, f"/quality/behind?project={going}&side=since")) == bad
    finally: at(a, DAY)
def test_a_count_with_no_day_on_its_rows_cant_be_a_before_and_after(a, lead):
    none = {r["m"] for r in rows(a, "select distinct split_part(record_key, ':', 1) m from worked_out, jsonb_array_elements(body->'rows') r where source = 'measure-rows' and r->>5 is null")}; assert {i for i in none if not LIVE[i]["today"]} == set(q.WHOLE)
    f = re.search(r'<select[^>]*name="measure".*?</select>', main_(lead, "/quality/projects/all"), re.S)[0]; assert "OM-01T" in f and not any(f'"{i}"' in f for i in q.WHOLE)
def test_only_what_the_board_has_decided_by_now_is_shown(a, lead):
    said = raw("quality-and-board-meetings"); late = [r for r in said if r["date"] > TODAY.isoformat()]; assert late and len(late) < len(said); s = text(main_(lead, "/quality/projects/all"))
    assert all((r["decided"] in s) == (r["date"] <= TODAY.isoformat()) for r in said); assert "What the board decided" not in main_(as_(a, "Compliance lead"), "/quality/projects/all")          # their job doesn't open the board's papers
    add_part(a, "quality-and-board-meetings", "planned-next", dict(date="2026-06-30", meeting=said[0]["meeting"], looked_at="Hand washing", decided="One change for hand washing", owner="Quality lead"))          # written down today for a meeting nobody has held yet
    try: assert "hand washing" not in text(main_(lead, "/quality/projects/all")).lower()
    finally: rows(a, "delete from part where record_key = 'planned-next'")

# ---- A report somebody can hand over (QA07)

def test_a_report_says_what_the_engine_counted_for_every_measure(a, lead):
    ids = [i for i, m in LIVE.items() if not m["today"]]; got = the_rows(main_(lead, "/quality/reports/new?" + "&".join(f"m={i}" for i in ids))); num = lambda t: int(t.replace(",", ""))
    want = {(r["b"]["measure"], r["b"]["branch"]): (r["b"]["hits"], r["b"]["of"]) for r in rows(a, "select body b from worked_out where source = 'measure'")}
    for i in ids:
        for b in (*BRANCHES, "Together"):
            hit, of = want.get((i, b), (0, 0)) if b != "Together" else map(sum, zip(*[want.get((i, x), (0, 0)) for x in BRANCHES])); c = [x for x in got[f"{i}:{b}"] if x]
            if LIVE[i]["way"] == "count": assert num(c[1]) == hit, (i, b)
            else: assert (num(c[2]), num(c[1])) == (hit, of), (i, b, c); assert not of or (c[3] == "Under 20") == (of < 20), (i, b, c)
def test_a_month_in_a_report_is_that_month_and_no_more(a, lead):
    got = the_rows(main_(lead, "/quality/reports/new?m=OM-01T&m=M03.02&period=2026-05")); l = {b: [r for r in rows(a, "select body b from worked_out where source = 'measure-rows' and record_key = %s", f"OM-01T:{b}")[0]["b"]["rows"] if r[5].startswith("2026-05")] for b in BRANCHES}
    for b, x in l.items(): assert got[f"OM-01T:{b}"][1:3] == [str(len(x)), str(sum(r[1] for r in x))]; assert total(main_(lead, f"/quality/behind?measure=OM-01T&branch={b}&from=2026-05-01&to=2026-05-31&only=in")) == sum(r[1] for r in x)
    assert all(got[f"M03.02:{b}"][1:] == ["", "", "Only over 90 days"] for b in (*BRANCHES, "Together"))
def test_every_number_in_a_report_opens_to_that_many(lead):
    t = hidden(main_(lead, "/quality/reports/new?m=M04.04&m=M03.06&m=M03.02&period=90")); links = re.findall(r'<a href="(/quality/behind\?[^"]+)"[^>]*>([\d,]+)</a>', t); assert len(links) > 10
    for u, n in links: assert total(main_(lead, u)) == int(n.replace(",", "")), u

def test_hospital_stay_denominator_keeps_people_who_did_not_go_to_the_hospital(a, lead):
    b = rows(a, "select body b from worked_out where source = 'measure' and record_key = 'M03.02:North'")[0]["b"]
    assert b["of"] > b["hits"] and b["months"] == []
    url = "/quality/behind?measure=M03.02&branch=North"
    assert total(main_(lead, url)) == b["of"]
    assert total(main_(lead, url + "&only=in")) == b["hits"]
    assert lead.get(url + "&from=2026-05-01&to=2026-05-31").status_code == 404

def sheet(p, u): r = p.get(u); assert r.status_code == 200 and r.headers["Content-Type"].startswith("text/csv") and "attachment" in r.headers["Content-Disposition"] and r.headers["Cache-Control"], u; return list(csv.DictReader(io.StringIO(r.get_data().decode("utf-8-sig"))))
def test_the_file_holds_the_pages_numbers_and_nobodys_name(a, lead):
    ids = [i for i, m in LIVE.items() if not m["today"]]; ask = "&".join(f"m={i}" for i in ids); got = the_rows(main_(lead, "/quality/reports/new?" + ask)); l = sheet(lead, "/quality/reports/new/download?" + ask); assert len(l) == len(got) == 5 * len(ids)
    for r in l: i = next(i for i in ids if LIVE[i]["name"] == r["Count"]); c = [x.replace(",", "") for x in got[f"{i}:{r['Branch']}"] if x]; assert [x for x in (r["Branch"], r["Out of how many"], r["In the count"], r["Share"]) if x] == c, (r, c)
    whole = lead.get("/quality/reports/new/download?" + ask).get_data(as_text=True); names = {r["name"] for r in rows(a, "select name from person where kind = 'person'")} | {f"{p['first']} {p['last']}" for p in every("patients")}; assert len(names) > 900 and not [n for n in names if n in whole] and not re.search(r"MU-\d|EMP-\d", whole) and "made up" in whole
    assert rows(a, "select count(*) n from log where person_id = %s and what = 'Downloaded a report'", lead.id)[0]["n"] >= 2
def test_a_draft_keeps_its_numbers_and_every_version(a, lead):
    r = lead.post("/quality/reports/new/save", name="First visits by branch", m="OM-01T,M03.06", period="90", branch=""); u = r.headers["Location"]; assert u.startswith("/quality/reports/report-"); t = main_(lead, u); s = text(t); was = the_rows(t); assert "First visits by branch, as it was saved" in s and "These numbers don't move" in s and "It never leaves FAITH by itself" in s
    try: at(a, datetime(2026, 6, 25, 9, 0)); assert the_rows(main_(lead, u)) == was and the_rows(main_(lead, u + "?m=OM-01T&period=90")) != was and "Saved as a draft" in told(lead, u + "/save", name="First visits by branch", m="OM-01T", period="90"); new_ = the_rows(main_(lead, u)); assert len(new_) == 5 and the_rows(main_(lead, u + "?v=1")) == was
    finally: at(a, DAY)
    assert [x["In the count"] for x in sheet(lead, u + "/download?v=1")][:5] == [was[f"OM-01T:{b}"][2] for b in (*BRANCHES, "Together")]
def test_a_report_cant_carry_a_persons_name(a, lead):
    p = next(x for x in every("patients") if x["patient_id"] == "MU-0001"); n = lambda: rows(a, "select count(*) n from part where source = 'report'")[0]["n"]; was = n()
    for name in (f"Falls for {p['first']} {p['last']}", f"{p['first'].upper()}  {p['last']}'s visits", "Report on MU-0001", f"Late visits, {lead.name}"): assert "Take the person out of the name" in told(lead, "/quality/reports/new/save", name=name, m="OM-01T", period="90"), name
    assert "Give it a name" in told(lead, "/quality/reports/new/save", name="", m="OM-01T") and "Give it a name" in told(lead, "/quality/reports/new/save", name="No counts", m="") and n() == was
    u = lead.post("/quality/reports/new/save", name="=2+5", m="OM-01T", period="90").headers["Location"]; assert {r["Report"] for r in sheet(lead, u + "/download")} == {"'=2+5"}          # a spreadsheet would work it out otherwise
def test_a_branch_leader_reports_on_their_branch_and_nobody_elses(a, lead):
    north = as_(a, "Branch manager", "North"); assert set(the_rows(main_(north, "/quality/reports/new?m=OM-01T&branch=South"))) == {"OM-01T:North"} and {r["Branch"] for r in sheet(north, "/quality/reports/new/download?m=OM-01T&branch=West")} == {"North"}
    u = lead.post("/quality/reports/new/save", name="The whole agency", m="OM-01T", period="90", branch="").headers["Location"]; assert north.get(u).status_code == north.get(u + "/download").status_code == 404
    u = north.post("/quality/reports/new/save", name="North only", m="OM-01T", period="90", branch="South").headers["Location"]; assert set(the_rows(main_(north, u))) == {"OM-01T:North"} and lead.get(u).status_code == 200 and as_(a, "Branch manager", "South").get(u).status_code == 404

# ---- What SHP does

def test_all_80_are_listed_and_every_link_opens(a, lead):
    reg = {r["shp_id"]: r for r in csv.DictReader(open(os.path.join(HERE, "..", "..", "..", "registers", "SHP-REPLACEMENT.csv"), encoding="utf-8-sig"))}; l = list(csv.DictReader(open(os.path.join(RULES, "quality", "shp.csv"), encoding="utf-8")))
    assert [r["shp_id"] for r in l] == list(reg) and len(l) == 80 and all((r["item"], r["area"], r["what"]) == tuple(reg[r["shp_id"]][k] for k in ("shp_item", "area", "what_shp_does")) for r in l)
    assert all(r["state"] in ("works", "partly", "not") and len(r["says"]) > 20 for r in l) and all(r["page"] for r in l if r["state"] != "not")
    boss = as_(a, "Administrator"); t = hidden(main_(boss, "/quality/shp")); links = re.findall(r'<a[^>]*href="([^"]+)"[^>]*aria-label="(?:Open it|What is close): ', t) or re.findall(r'href="([^"]+)"', t); assert len(links) == sum(bool(r["page"]) for r in l)
    for u in sorted(set(links)): assert boss.c.get(u.split("#")[0], follow_redirects=True).status_code == 200, u
    n = Counter(r["state"] for r in l); s = text(t); assert f"Works here {n['works']}" in s and f"Partly {n['partly']}" in s and f"Not here {n['not']}" in s
    for k, v in n.items(): assert text(main_(boss, f"/quality/shp?show={k}")).count("Open it") + text(main_(boss, f"/quality/shp?show={k}")).count("What's close") == sum(bool(r["page"]) for r in l if r["state"] == k)
def test_the_one_that_works_here_works(lead):
    p = next(x for x in every("patients") if x["patient_id"] == "MU-0001"); t = main_(lead, f"/patients?q={p['last']}"); assert f"{p['first']} {p['last']}" in text(t) and "/patients/MU-0001" in t and p["last"] in main_(lead, "/patients/MU-0001") and f"{p['first']} {p['last']}" in text(main_(lead, "/patients?q=MU-0001"))

# ---- Who may open what

def test_every_page_as_every_job(a, going):
    roles = [r["role"] for r in rows(a, "select distinct role from person where active and kind = 'person'")]; app = web.make(a["slug"]); live = app.k.live; seen = Counter()
    for role in roles:
        p = Person(a, "cody", a["founder_password"]) if role == "Founder" else as_(a, role)
        for sid, u in {**PAGES, "QA06+": f"/quality/projects/{going}"}.items():
            sid = sid.strip("+"); r = p.get(u); may = live.may(sid, role); assert r.status_code == (200 if may else 403) or may and sid == "QA06" and p.get(u).status_code == 404 and "projects/improvement" in u, (role, u, r.status_code); seen[role] += r.status_code == 200
            if r.status_code == 200: t = r.get_data(as_text=True); assert not re.search(r"\$\d|—|\bNone\b(?! (of|open|yet|planned))|Traceback|nan%", text(main_(p, u))), (role, u)
    assert {r for r in roles if seen[r]} == {"Founder", "Administrator", "Director of nursing", "Quality lead", "Compliance lead", "Branch manager", "Patient care manager"} and not live.may("QA04", "Compliance lead") and not live.may("QA04", "Patient care manager")
def test_every_button_on_every_page_here_does_something(a, going, lead):
    """The walk over every job in test_every_button leaves the quality lead out, and opens one tab for all of them. So this starts it on each page here, and follows what that page leads to."""
    kept = lead.post("/quality/reports/new/save", name="For the walk", m="OM-01T,M03.06", period="90").headers["Location"]; presses = 0
    for u in (*PAGES.values(), f"/quality/projects/{going}", f"/quality/behind?project={going}&side=start", kept, "/quality/submissions/all?show=send", "/quality/previews?for=score&state=TX"):
        p = as_(a, "Quality lead"); get = p.get; opened = []; p.get = lambda x, u=u: (opened.append(x), get(u if x == "/" else x))[1]; bad, pages, n = walk(p, most=25); presses += n; assert not bad and pages > 5, (u, sorted(set(bad))[:20])
    assert presses > 500
def test_nobody_else_can_change_anything_here(a, going):
    for role in ("RN", "Finance lead", "Billing lead", "Scheduler", "Business development"):
        p = as_(a, role); n = rows(a, "select count(*) n from part where source in ('improvement', 'report')")[0]["n"]
        for u, d in (("/quality/projects", {**MADE, "owner": p.id, "again": "2026-07-16", "measure": "WM-PKT"}), (f"/quality/projects/{going}/look", dict(step="x", decided="stop")), ("/quality/reports/new/save", dict(name="Something", m="OM-01T"))): assert p.post(u, **d).status_code == 403, (role, u)
        assert p.get("/quality/reports/new/download?m=OM-01T").status_code == 403 and rows(a, "select count(*) n from part where source in ('improvement', 'report')")[0]["n"] == n
def test_no_staff_name_on_these_pages_but_whoever_took_the_project(a, going, lead):
    team = {r["name"] for r in rows(a, "select name from person where kind = 'person'")}
    for sid, u in {**PAGES, "QA06+": f"/quality/projects/{going}"}.items():
        s = text(main_(lead, u).split("<form")[0] if sid == "QA06" else main_(lead, u)); patients = {f"{p['first']} {p['last']}" for p in every("patients")}; got = {n for n in team - patients if n in s}; assert got <= ({lead.name} if sid == "QA06+" else set()), (u, got)

# ---- The words a patient can be sent (HH-686). This one goes last, because the patient's own door opens on a day in May

SURVEY = re.compile(r"\b(surveys?|ratings?|rate (us|your|our)|scores?|stars?|HHCAHPS|CAHPS|recommend(ing)? (us|our)|how (did|are) we do(ing)?|review us)\b", re.I)
def strings(path):
    """Every piece of text in a file of code, leaving out what's said about the code."""
    tree = ast.parse(open(path, encoding="utf-8").read()); docs = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
    return [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs]
def test_HH_686_no_message_faith_can_send_mentions_a_score_a_rating_or_the_survey(a, lead, home, odessa, mia):
    app = os.path.join(HERE, ".."); kinds = list(csv.DictReader(open(os.path.join(RULES, "messages.csv"), encoding="utf-8"))); assert len(kinds) > 10 and all(len(r["words"]) > 10 for r in kinds)
    said = [("messages.csv", w) for r in kinds for w in r.values() if w] + [(f, w) for f in ("messages.py", "line.py", "cover.py", "follow.py", os.path.join("areas", "family.py"), os.path.join("areas", "inbox.py"), os.path.join("areas", "visit_yes.py"), os.path.join("engine", "messages.py")) for w in strings(os.path.join(app, f))]
    for f in glob.glob(os.path.join(RULES, "*.csv")):
        if os.path.basename(f).startswith(("message", "reply", "concern")): said += [(os.path.basename(f), w) for r in csv.reader(open(f, encoding="utf-8")) for w in r]
    from test_step8_family import MINE
    said += [(u, odessa.text(u)) for u in MINE] + [("/family/helping", mia.text("/family/helping")), ("/family/sign-in", text(home.app.test_client().get("/family/sign-in").get_data(as_text=True)))]
    said += [("sent", r["w"]) for r in rows(a, "select body->>'words' w from part where source = 'conversation' and body->'from_whom'->>'who' = 'FAITH' and body ? 'words'")]; assert len(said) > 500 and SURVEY.search("Please rate our care") and SURVEY.search("a survey") and not SURVEY.search("Start of care")
    assert not [(f, w[:90]) for f, w in said if SURVEY.search(w)]
