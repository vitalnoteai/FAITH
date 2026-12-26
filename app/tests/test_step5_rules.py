"""HH-659, 660, 661, 662, 663, 667 and 668: what the needs list says, worked out from the record and from nothing else.
# parallel: 2
The patients and the days come from the records FAITH may read. Nothing here opens the answer key."""
import csv, json, os, re, sys
from datetime import date, timedelta
from decimal import Decimal
import pytest
sys.path.insert(0, os.path.dirname(__file__))
from conftest import Person
from replay import Replay
from faith import db, engine, expected
from faith.engine import visits as V

RUTH, SIX = "MU-0001", ("what", "why", "by_when", "from_whom", "whats_in_the_way", "closed_by")
def rows(a, sql, *v):
    with db.connect(a, "owner") as c: return c.execute(sql, v).fetchall()
def record(a, source): return {r["k"]: dict(r["b"], pid=r["pid"]) for r in rows(a, "select record_key k, patient_id pid, merged(body order by known_at, part_id) b from part where source = %s and part_id not in (select part_id from set_aside) group by 1, 2", source)}
def shift(d, n): return (date.fromisoformat(d[:10]) + timedelta(n)).isoformat()
@pytest.fixture(scope="module")
def film(a): return Replay(a)
def lines(made, *kinds): return [b for b in made["need-line"].values() if b["state"] != "done" and (not kinds or b["kind"] in kinds)]
@pytest.fixture
def year_end(cody, a):
    last = rows(a, "select max(known_at)::date::text d from part")[0]["d"]; cody.post("/clock", day=last, time="23:59"); engine.ensure(a); yield last
def worked(a, source): return {r["k"]: r["b"] for r in rows(a, "select record_key k, body b from worked_out where source = %s", source)}

# ---- HH-659, one line for each need

def closed_wounds(a):
    """Everyone whose nurse wrote that the wound is fully closed: {patient: (that day, its visit, whether new teaching was ordered)}."""
    out = {}
    for r in rows(a, "select patient_id p, body b from part where source = 'documents' and body->>'text' like '%%wound is fully closed%%' order by known_at"): out.setdefault(r["p"], (r["b"]["dated"], r["b"]["visit_id"], "Taught the new" in r["b"]["text"]))
    return out

def known(film, p, vid):
    """The evening the office had both the visit and its note. Some notes sync a day or two late."""
    return max(r[0] for r in film.of(p) if r[3] == vid and r[2] == "visits" and r[6].get("status") == "done" or r[2] == "documents" and r[6].get("visit_id") == vid).date().isoformat()

def test_a_closed_wound_asks_unless_new_teaching_was_ordered(a, film):
    all_ = closed_wounds(a); more = {p: x for p, x in all_.items() if x[2]}; done = {p: x for p, x in all_.items() if not x[2]}; assert len(more) >= 8 and len(done) >= 15
    for p, (d, vid, _) in more.items():
        m = film.at(p, known(film, p, vid) + "T23:59"); assert not [b for b in lines(m, "still") if "nurse" in b["what"]], p; assert any(b["kind"] == "teaching" and b["stands"] == "True" for b in m["need-standing"].values()), p
    for p, (d, vid, _) in done.items():
        m = film.at(p, known(film, p, vid) + "T23:59"); l = [b for b in lines(m, "still") if "nurse" in b["what"]]; assert len(l) == 1, p
        assert l[0]["what"] == "Is a nurse still needed?" and l[0]["by_when"]["words"].startswith("At the next nursing visit") and re.search("closed|nothing left to teach", l[0]["whats_in_the_way"]), l[0]
        for b in m["need-standing"].values(): assert b["stands"] in ("True", "Ending", "Ended", "Not confirmed") and (b["words"] or b["stands"] == "Not confirmed"), b          # each need by itself, with its finding

def test_the_end_of_one_need_does_not_end_care(a, film):
    """When the wound closes and therapy still has skilled work, only the nurse's line asks. No line says care is over."""
    hit = 0
    for p, (d, vid, more) in closed_wounds(a).items():
        m = film.at(p, known(film, p, vid) + "T23:59"); stand = {b["kind"]: b for b in m["need-standing"].values()}; t = [b for b in stand.values() if b["by"][0] in ("PT", "OT", "ST") and b["stands"] == "True"]
        if t and not more: hit += 1; asked = [b["what"] for b in lines(m, "still")]; assert asked == ["Is a nurse still needed?"], (p, asked); assert not any(re.search("discharge the patient|end care|close the case", json.dumps(b), re.I) for b in lines(m)), p
    assert hit >= 3

def test_a_wound_that_says_it_is_healed_counts_without_a_measurement(film):
    from faith.engine.lines import HEALED
    assert HEALED.search("Right hip incision healed, closed and dry.") and HEALED.search("The wound is now closed") and not HEALED.search("The wound is not healed") and not HEALED.search("The incision hasn't closed") and not HEALED.search("Edges closed")

# ---- HH-660, lack of improvement is never the reason

def test_not_improving_is_never_a_reason_to_stop(a, cody, film):
    cody.post("/clock", day="2026-06-15", time="23:59"); engine.ensure(a); who = sorted({b["patient"] for b in worked(a, "skilled-need-on-a-patient").values() if b["kind"] == "maintenance_therapy"}); assert len(who) >= 20, len(who); looked = 0
    for p in who:
        therapy = sorted(v["date"] for v in record_of(film, p, "visits") if v.get("status") == "done" and v.get("discipline") in ("PT", "OT", "ST") and v.get("date"))
        for d in dict.fromkeys(therapy[i] for i in (len(therapy) // 3, 2 * len(therapy) // 3) if therapy):
            m = film.at(p, d + "T23:59"); looked += 1
            for b in lines(m): assert not re.search(r"improv|plateau|not getting better|no progress|isn't progressing", " ".join((b["what"], b["why"], b["whats_in_the_way"], b["closed_by"]["needs"])), re.I), (p, d, b)
            assert not [b for b in lines(m, "still") if "therapist" in b["what"]], (p, d)
    assert looked >= 40

def record_of(film, pid, source):
    out = {}
    for r in film.of(pid):
        if r[2] == source: out.setdefault(r[3], {}).update(r[6])
    return list(out.values())

# ---- HH-661, a case that fits nothing known

def test_the_32_who_fit_nothing_are_named_so(a, year_end):
    needs = {}
    for b in worked(a, "skilled-need-on-a-patient").values(): needs.setdefault(b["patient_id"] if "patient_id" in b else b["patient"], []).append(b)
    none = {p: l for p, l in needs.items() if any(b["kind"] == "fits_nothing" for b in l)}; assert len(none) == 32
    assert all(len(l) == 1 for l in none.values())          # nobody was matched to a need as well
    for b in worked(a, "need-standing").values():
        if b["kind"] == "fits_nothing": assert b["stands"] == "Fits nothing" and b["claim_waits"]
    assert rows(a, "select count(*) n from part p join batch b using (batch_id) where p.source = 'visits' and b.added_by <> 'FAITH-LOADER' and p.body->>'status' in ('canceled', 'cancelled', 'missed')")[0]["n"] == 0

# ---- HH-662, Ruth's list on day 21

def order(extra=()): return [("2026-05-22T15:00", "orders", f"{RUTH}-O09", dict(order_id=f"{RUTH}-O09", patient_id=RUTH, kind="Change of plan", text="Physical therapy 2 a week for 4 more weeks. Reason: walking is behind where it should be.", taken="2026-05-22", taken_by="EMP-092", prescriber="DOC-008", episode=1, route="Chart", frequencies=[dict(weeks=4, discipline="PT", visits_a_week=2)], diagnoses=None)), ("2026-05-23T15:00", "orders", f"{RUTH}-O09", dict(sent="2026-05-23")), *extra]
# The document's day 21 in the words a nurse would type. Her own record on file has the incision still open at 5 cm that day, so this is the document's story and not her record.
STORY = [("2026-05-16T09:00", "documents", f"{RUTH}-D17", dict(text="Vital signs: Blood pressure 139/64, pulse 74.\nSkin: Right hip incision healed, closed and dry.\nInterventions: Reviewed signs of bleeding and when to call.\nPatient response: She could say back two of three points.")),
         ("2026-05-25T09:00", "visits", f"{RUTH}-V16", dict(arrived="2026-05-25T09:00:00")), ("2026-05-25T09:20", "visit-entry", "story-1", dict(entry_id="story-1", visit=f"{RUTH}-V16", patient=RUTH, entered_by="EMP-001", entered_at="2026-05-25T09:20", words="She uses the toilet with no help"))]
AT = "2026-05-25T09:30"
def said(b): return b["what"], b["by_when"]["words"], b["from_whom"]["name"], b["whats_in_the_way"]

def test_ruths_list_on_day_21_has_the_six_lines_in_the_document(film):
    m = film.at(RUTH, AT, STORY + order()); l = {b["kind"]: b for b in lines(m)}
    assert said(l["usual"]) == ("Settle how much help is usual with toileting", "Before the nurse leaves today", "Dana Greyling", "Two accounts disagree")
    w = said(l["order-late"]); assert w[0] == "Order for more physical therapy visits" and w[1].startswith("Before the last of the ") and w[3] == "Waiting on a signature" and l["order-late"]["from_whom"]["also"].startswith("asked by ")
    assert said(l["therapy-reassessment"])[:3] == ("Physical therapy reassessment", "By Jun 6", "Buford Ballinore")          # the 30th day after therapy first saw her
    assert said(l["aide-supervision-skilled"])[:3] == ("Aide supervision", "By May 30", "Dana Greyling")          # 14 days after May 16
    s = l["still"]; assert s["what"] == "Is a nurse still needed?" and s["by_when"]["words"].startswith("At the next nursing visit") and s["whats_in_the_way"] == "Right hip incision healed, closed and dry; 2 of 3 teaching points said back"
    assert said(l["recertification"])[:2] == ("Decide on recertification or discharge", "Before day 56, Jun 29") and "isn't due yet" in l["recertification"]["whats_in_the_way"] and l["recertification"]["from_whom"]["also"] == "the therapist and the doctor"
    assert set(l) - {"usual", "order-late", "therapy-reassessment", "aide-supervision-skilled", "still", "recertification"} == {"week"}          # one more, and it's real: a part week the order doesn't settle
    t = [b for k, b in m["clock"].items() if ":visits:PT:" in k and b["state"] == "can't tell"]; assert t and all("Sunday to Saturday" in json.dumps(b) for b in t)          # step 6: her therapy week is short from the day care started and whole on the calendar, so FAITH asks the agency once and doesn't call it missed
    v = l["usual"]["voices"]; assert v["documentation"]["says"] == "The aide has helped by hand on 6 visits in a row" and v["clinician"]["says"] == "She uses the toilet with no help" and v["order"]["says"].startswith("Home health aide 2 a week") and "usual" in v["twins"]["says"]

def test_one_new_order_changes_the_right_line_and_nothing_else(film):
    key = lambda m: {k: b for k, b in m["need-line"].items()}; before, after = key(film.at(RUTH, AT, STORY)), key(film.at(RUTH, AT, STORY + order()))
    new = {k: after[k] for k in set(after) - set(before)}; assert all(k.endswith("O09") for k in new) and [b["what"] for b in new.values() if b["state"] != "done"] == ["Order for more physical therapy visits"]; assert {k: after[k] for k in before} == before
    signed = key(film.at(RUTH, AT, STORY + order([("2026-05-25T09:10", "orders", f"{RUTH}-O09", dict(signed="2026-05-25"))]))); other = {k for k in after if signed.get(k) != after[k]}; assert len(other) == 1; b = signed[other.pop()]; assert b["state"] == "done" and "signature" in b["closed_by"]["did"]

def test_settling_the_toilet_closes_its_line(film):
    """She shows the nurse, and the note says what each part of the day is like. Two parts of a day don't disagree."""
    fixed = STORY[:-1] + [("2026-05-25T09:20", "visit-entry", "story-1", dict(entry_id="story-1", visit=f"{RUTH}-V16", patient=RUTH, entered_by="EMP-001", entered_at="2026-05-25T09:20", words="She uses the toilet with no help in the morning")), ("2026-05-25T09:21", "visit-entry", "story-2", dict(entry_id="story-2", visit=f"{RUTH}-V16", patient=RUTH, entered_by="EMP-001", entered_at="2026-05-25T09:21", words="At night she needs a hand with the toilet"))]
    assert not lines(film.at(RUTH, AT, fixed), "usual") and lines(film.at(RUTH, AT, STORY), "usual")

def test_every_line_on_every_list_has_all_six(a, cody):
    engine.ensure(a); l = worked(a, "need-line"); assert len(l) > 800
    for k, b in l.items():
        assert all(b[x] for x in SIX) and b["by_when"]["words"] and b["from_whom"]["name"] and b["closed_by"]["needs"], (k, b)
        assert not re.search(r"\bNone\b|\bnan\b|\{|\}|  ", " ".join((b["what"], b["why"], b["by_when"]["words"], b["whats_in_the_way"], b["closed_by"]["needs"]))), b
    heads = worked(a, "needs-list")
    for p, h in heads.items(): assert h["open"] == sum(b["patient"] == p and b["state"] != "done" for b in l.values())

def test_a_timed_walk_after_a_long_one_keeps_the_long_one():
    assert V.numbers("Walked 200 feet with a walker, then walked 10 feet and came back in 21 seconds")["walked"] == "200" and V.numbers("Oxygen 91%. Oxygen level 95% after suction")["oxygen"] == "95" and V.numbers("Oxygen 91%. Oxygen level 95% after suction", 0)["oxygen"] == "91"

# ---- HH-667, what success is

THREE = {"Reach the function Medicare's formula expects", "Hold function where it is", "The comfort and safety goals the family chose"}
def test_a_goal_is_set_at_the_start_and_no_result_shows_before_day_31(a, film):
    """Every episode that has ended by June 15, on day 30 and on day 31 after. The goal is the one from the start both times."""
    from faith.areas.needs import GOALS
    engine.ensure(a); ended = {k: b for k, b in worked(a, "episode-goal").items() if b["ended"]}; assert len(ended) >= 100 and set(GOALS) >= {b["goal"] for b in ended.values() if b["goal"]}
    for k, b in ended.items(): assert (b["result"] is None) or b["result_day"] is None or b["result_day"] <= "2026-06-15", k
    pick = [k for k, b in sorted(ended.items()) if b["result_day"] and b["goal"]][:30]; assert len(pick) == 30
    for k in pick:
        b = ended[k]; p = b["patient"]; first = next(g[k] for n in range(1, 15) if k in (g := film.at(p, shift(b["started"], n) + "T23:59").get("episode-goal", {}))); early = film.at(p, shift(b["ended"], 30) + "T23:59")["episode-goal"][k]; late = film.at(p, shift(b["ended"], 31) + "T23:59")["episode-goal"][k]
        assert early["result"] is None and early["result_day"] == shift(b["ended"], 31), k
        assert late["result"]["says"] and [x["name"] for x in late["result"]["parts"]] == ["Hospital stays", "Ordered visits", "Skilled needs"], k          # each by itself
        assert (first["goal"], first["words"]) == (late["goal"], late["words"]) and late["locked"] and late["set_at"][:10] <= shift(b["started"], 5), k

# ---- HH-668, what Medicare's formula expects

def test_all_20_examples_worked_out_by_hand_match():
    """tests/expected-function-by-hand.csv was worked from Medicare's own spreadsheet by a separate program that names Medicare's rows by hand and knows nothing of FAITH. Every term has to match and not only the total."""
    with open(os.path.join(os.path.dirname(__file__), "expected-function-by-hand.csv"), encoding="utf-8", newline="") as h: by = {}; [by.setdefault(r["case"], []).append(r) for r in csv.DictReader(h)]
    assert len(by) == 20; same = lambda s: re.sub(r"\W+", " ", s).strip().lower()
    for n, l in by.items():
        f = l[0]; r = expected.expected(json.loads(f["answers"]), json.loads(f["scores"])); assert str(r.score) == f["expected"], (n, f["what"], r.score)
        assert sorted((Decimal(t["number"]), Decimal(t["times"]), Decimal(t["adds"])) for t in r.terms) == sorted((Decimal(x["number"]), Decimal(x["times"]), Decimal(x["adds"])) for x in l), n
        assert {same(t["name"]) for t in r.terms[3:]} == {same(x["medicares_row"]) for x in l[3:]}, n
        assert sorted(r.filled.values()) == sorted(json.loads(f["filled_in"] or "{}").values()), n
        assert min(Decimal(60), sum(Decimal(t["number"]) * Decimal(t["times"]) for t in r.terms).quantize(Decimal("0.0001"))) == r.score

def test_one_answer_missing_means_no_score_and_its_name():
    with open(os.path.join(os.path.dirname(__file__), "expected-function-by-hand.csv"), encoding="utf-8", newline="") as h: f = next(csv.DictReader(h))
    ans, sc = json.loads(f["answers"]), json.loads(f["scores"])
    for q in ans:
        r = expected.expected({k: v for k, v in ans.items() if k != q}, sc); assert r.score is None and len(r.missing) == 1 and r.missing[0], q
    r = expected.expected(ans, {k: v for k, v in sc.items() if k != "eating"}); assert r.score is None and r.missing == ["A score for eating"]

def test_function_shows_only_after_a_clinician_scored(a, film):
    engine.ensure(a); tests = record(a, "assessments"); n = 0
    for k, b in sorted(worked(a, "function").items()):
        if not b["start"] or n >= 25: continue
        x = tests[b["start"]["assessment"]]; s = x["function_scores"]; assert b["start"]["total"] == sum(s[i] for i in expected.ITEMS) and 10 <= b["start"]["total"] <= 60
        early = film.at(b["patient"], shift(x["completed"], -1) + "T23:59").get("function", {}).get(k); assert early is None or early["start"] is None and early["expected"]["score"] is None, k; n += 1
        assert b["expected"]["source"] != "formula" and b["expected"]["missing"] and b["expected"]["score"] == x.get("expected_function_at_discharge")          # nobody has answered the rest, so FAITH's own number stays blank and the chart's is named as the chart's
    assert n == 25
