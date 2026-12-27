# parallel: 3
"""HH-642, HH-643, HH-645, HH-650, HH-706. What she signs is what she read, everything she wrote is in it, and it stays signed.

A seventh reviewer read the phone the way a nurse does: a word still in its box when she signs, a line from her tablet that comes down while the question is open, a correction the signed note never mentioned, a bottle whose dose isn't the list's. Each fault they found is done here to a real browser, and the office's half to the office. The browser's side is states/signed_phone.cjs."""
import json, re
import pytest
from conftest import Person
from device import Device
from faith import adapt, db, field, medicines as M, settings
from faith.engine import referral
from faith.field import parts_of
from faith.reading import packet
from test_step12_phone import FIRST, office, phone, trial
from test_step12_refused import move, office_has
from test_step12_words import dana, later, owner

PID, VISIT = "MU-0001", "MU-0001-V01"
def one(sql, *a): return (owner(sql, *a) or [{}])[0]
def kept(source, key):
    """One record the way FAITH has it now: nothing from later in the made-up year, and nothing a real visit has taken the place of."""
    return one("select merged(p.body order by p.known_at, p.part_id) b from part p, agency_clock where p.source = %s and p.record_key = %s and p.known_at <= now_at and not exists (select from set_aside s where s.part_id = p.part_id)", source, key).get("b") or {}
def all_(source): return [r["b"] for r in owner("select merged(body order by known_at, part_id) b, min(part_id) o from part where source = %s group by record_key order by 2", source)]
def docs(): return [b for b in all_("documents") if str(b.get("doc_id", "")).startswith(VISIT + "-") and b.get("text")]
def add(source, key, body): owner("with b as (insert into batch(name, added_by) values ('Made for a test', 'CODY') returning batch_id) insert into part (source, record_key, patient_id, branch, known_at, body, batch_id) select %s, %s, 'MU-0001', 'North', now_at, %s::jsonb, batch_id from agency_clock, b", source, key, json.dumps(body))
def handoffs(): return [r["k"] for r in owner("select record_key k, merged(body order by known_at, part_id) b, min(part_id) o from part where source = 'message' group by 1 order by 3") if (r["b"].get("about") or {}).get("kind") == "Handoff" and not r["b"].get("acknowledged_at")]
def taken(first=0): [owner("with b as (insert into batch(name, added_by) values ('Took it', 'CODY') returning batch_id) insert into part (source, record_key, patient_id, branch, known_at, body, batch_id) select 'message', %s, 'MU-0001', 'North', now_at, jsonb_build_object('acknowledged_at', to_char(now_at, 'YYYY-MM-DD\"T\"HH24:MI:SS')), batch_id from agency_clock, b", k) for k in handoffs()[first:]]
def cant(n=None): [add("message", k + "-no", dict(key=k + "-no", about=dict(kind="Can't take it", answers=k, sent_by="EMP-002"), words="I'm in Fairview all day", to="Dana Greyling")) for k in handoffs()[:n]]
def no_nurse():
    """An aide's visit, and nobody else on the case is a nurse."""
    owner("update person set role = 'AIDE' where person_id = 'EMP-001'")
    for r in owner("select record_key k from record where source = 'visits' and patient_id = 'MU-0001' and body->>'role' = 'RN'"): add("visits", r["k"], dict(role="AIDE", discipline="AIDE", visit_type="AIDE") if r["k"] == VISIT else dict(status="cancelled"))
def nurse():
    s = settings.load(FIRST); return Person(s, "emp-001", s["staff_password"])
def settled(what="keep", key="medicines-01788", **f):
    p = nurse(); p.get(f"/patients/{PID}/medications/reconcile"); r = p.post(f"/medicines/{key}/settle", who="Dr. Tarrow", words="Keep her on what's on the list", day=one("select now_at::date::text d from agency_clock")["d"], what=what, **f); assert r.status_code == 302 and kept("medicines", key).get("settled"), r.headers.getlist("Set-Cookie")
def go(office, tmp_path, step):
    login = trial(FIRST); office.up(FIRST); return phone(tmp_path, office, step, {"away": move("EMP-002"), "back": move("EMP-001"), "a day": lambda: later(24), "office": office_has, "docs": lambda: dict(docs=[[d["doc_id"], d.get("replaces"), d["text"]] for d in docs()]), "concerns": lambda: one("select count(*) n from part where source = 'concern-report'"),
        "answers": lambda: dict(a=[b for b in all_("concern-work") if b.get("did") or b.get("notes")]), "scored": lambda: dict(hers=(f := kept("function-comparison", VISIT + "-FC"))["total"], filed=[kept("assessments", f["assessment"])["function_total"]]), "messages": lambda: dict(m=[[b.get("to"), b.get("words")] for b in all_("message")]),
        "no nurse": no_nurse, "taken": taken, "cant": cant, "cant first": lambda: cant(1), "a therapist": lambda: add("visits", VISIT[:-2] + "90", dict(visit_id=VISIT[:-2] + "90", patient_id=PID, date="2026-05-04", staff_id="EMP-091", role="PT", discipline="PT", visit_type="PT", status="done")), "taken rest": lambda: taken(1), "settled": settled, "medicine": lambda: kept("medicines", "medicines-01788"), "drafter": lambda: owner("""update practice set body = '{"drafter": "on"}'""")}, "signed_phone", trial=login)
HEEL, WEAK, FELL, LUNGS = "Left heel wound is 3 cm", "She was too weak to stand alone", "She fell on Tuesday and told nobody", "Lungs clear"

# ---- She signs everything she wrote, and only what she's read
def test_she_cant_sign_while_her_words_are_still_in_a_box(office, tmp_path):
    x = go(office, tmp_path, "unsaved"); why = "Not saved yet, visit note: “Called Dr. Tarrow about the black edge”"; assert x["typing"] == "Not saved yet" and "1 thing before you can sign" in x["review"] and why in x["sign"] and x["asked"] == ["", None] and x["there"][0].startswith("#CL08/") and "black edge" in x["there"][1]
    assert x["then"]["signed"]["signed"] and x["then"]["box"].get("note", "") == "" and len(x["docs"]) == 1 and "Called Dr. Tarrow about the black edge" in x["docs"][0][2]

def test_words_that_came_down_while_she_was_reading_are_read_before_theyre_signed(office, tmp_path):
    x = go(office, tmp_path, "readfirst"); assert "Sign this version" in x["asked"] and x["no"][1] is None and "isn't signed" in x["no"][0] and "The note changed while this page was open" in x["no"][2] and FELL in x["no"][2] and "Changed" in x["no"][2]; assert "Sign this version" not in x["still"][1]
    assert "The note changed" not in x["read"] and FELL in x["read"] and x["then"]["signed"]["signed"] and len(x["docs"]) == 1 and FELL in x["docs"][0][2]

# ---- A correction
def test_a_corrected_note_says_what_it_says_now(office, tmp_path):
    x = go(office, tmp_path, "corrected"); right = "RIGHT heel wound is 3 cm"
    assert all(right in t and HEEL not in t and "Wrong side" in t and "waiting to go" in t for t in x["dark"][:1]) and "Once the office has your correction" in x["dark"][1] and right in x["note"] and right in x["place"] and HEEL not in x["place"]; assert len(x["first"]) == 2 and right in x["first"][1][2]
    assert "takes the place of that correction" in x["sign"] and "The correction says this, and this note doesn't " + right in x["sign"] and "The correction took this out, and this note still says it " + HEEL in x["sign"] and "still says it" not in x["out"] and right in x["box"] and x["then"]["signed"]["signed"] and "You corrected this" not in x["after"]; last = x["docs"][-1]; assert len(x["docs"]) == 3 and last[1] == x["docs"][1][0] and right in last[2] and LUNGS in last[2] and HEEL not in last[2]

def test_the_office_answering_while_shes_asked_doesnt_undo_her_yes(office, tmp_path):
    x = go(office, tmp_path, "meanwhile"); assert "Sign this version" in x["asked"] and "Sign this version" in x["still"] and x["waiting"] == [] and x["toast"].startswith("Signed") and x["then"]["signed"] and len(x["docs"]) == 1 and HEEL in x["docs"][0][2]
def test_her_desk_says_what_changed_and_what_was_corrected(office, tmp_path):
    x = go(office, tmp_path, "desk_signed"); right = "RIGHT heel wound is 3 cm"; assert right in x["read"] and HEEL not in x["read"] and "Wrong side" in x["read"] and "It took this out, and this note still says it" in x["open"] and HEEL in x["open"] and right in x["box"] and "Everything in the correction is in this note" in x["before"]
    assert HEEL in x["card"] and right not in x["card"] and "It's in the chart" not in x["card"] and "Open to change" in x["open"]; page, note = x["back"]; assert right in note and HEEL not in note and "Not in the chart yet" in note and "Change something" in page and "Open to change" not in page          # what's beside the correction is what she'd be signing
    assert "The note changed while this page was open" not in x["before"] and "The note changed while this page was open" in x["came"] and "Sign this version" not in x["no"][1] and "Read what's marked" in x["no"][0] and x["toast"] == "Signed."; last = x["docs"][-1][2]; assert right in last and FELL in last and HEEL not in last and x["late"] == "signed"

def test_a_correction_half_written_isnt_lost_when_the_note_is_signed_again(office, tmp_path):
    x = go(office, tmp_path, "halfway"); assert x["at"].startswith("#CL10/") and "You started a correction before this one was signed" in x["page"] and "I mixed them up" in x["page"] and "I mixed them up" in x["box"]

def test_why_something_wasnt_done_is_part_of_a_correction_too(office, tmp_path):
    x = go(office, tmp_path, "reasons"); new, old = "The cuff was broken. I told the office", "Not today, she was too tired"; assert all("The correction gives another reason" in " ".join(x[k].split()) or "correction gives another reason" in x[k] for k in ("sign", "desk")) and all(new in x[k] and f"This note says: {old}" in x[k] and "Everything in the correction is in this note" not in x[k] for k in ("sign", "desk"))
    assert "gives another reason" not in x["used"] and x["there"] == new and "gives another reason" not in x["after"] and x["here"] == new
def test_a_reason_a_correction_took_out_is_offered_to_come_out(office, tmp_path):
    x = go(office, tmp_path, "wasdone"); assert "took this reason out" in x["sign"] and "Blood pressure 138/76" in x["sign"] and "took this reason out" not in x["out"] and x["why"] is None
def test_words_above_every_part_go_in_the_chart_with_the_first_one(office, tmp_path):
    x = go(office, tmp_path, "topline"); assert "To place It was the RIGHT heel and not the left." in x["place"] and x["place"].count("To place") == 1 and x["waiting"]["state"] == "waiting" and x["then"]["state"] == "arrived" and "No departure yet" in x["done"] and "The time you left isn't recorded" in x["done"] and "This visit is finished" not in x["done"]
def test_a_correction_with_no_signal_isnt_in_the_chart_yet(office, tmp_path):
    x = go(office, tmp_path, "darkfix"); assert "Your correction isn't in the chart yet" in x["place"] and "Every part is placed" not in x["place"] and "To place" in x["card"] and "Once the office has your correction" in x["card"] and x["place"].count("To place") == 1 and "Your correction isn't in the chart yet" in x["review"] and "Correct this note" in x["note"] and "Change something" not in x["note"]
    assert "It's in the chart" in x["after"] and x["then"]["state"] == "arrived"
def test_a_reason_alone_can_be_read_and_used_or_thrown_away(office, tmp_path):
    x = go(office, tmp_path, "because"); words = "I wrote the left heel and it was the right one"; assert x["there"][0].startswith("#CL10/") and "You started a correction before this one was signed" in x["there"][1] and words in x["there"][1] and x["box"] == words and words not in x["sync"]

def test_a_signed_note_is_cut_into_its_parts_the_same_way_everywhere():
    t = "RN visit, May 5\nAssessment: Left heel wound is 3 cm\nIt smells\nVital signs: 120/80\nNarrative: She said: no"; p = parts_of(t, "assessment"); assert p["assessment"].endswith("It smells") and p["vital_signs"] == "120/80" and p["narrative"] == "She said: no"

@pytest.fixture
def phone_(): trial(FIRST); return Device(nurse())
SAYS = ["Left heel wound is 3 cm. She was too weak to stand alone.", "Lungs clear."]
def signs(d, lines=SAYS, entries=(), base=None, m=0):
    """She finishes the visit's note and signs it, the way her phone does."""
    v = d.v[VISIT]; e = [*entries, *[dict(x, n=x["n"] + len(entries)) for x in d.text(VISIT, *lines, m=m + 1)]]
    if not v["arrived"] and not base: d.add("arrive", VISIT, 0, identified=True); d.add("scores", VISIT, 2, items={k: 5 for k in v["scale"]["items"]})
    ask = v["ask"]; first = adapt.draft(e, {}, ask); n = d.note(VISIT, e, base=base, m=m + 20, not_done={**{x["section"]: "Not today" for x in first["left"] if x["kind"] == "empty"}, "need": "Teaching only"}, placed={f"{x['n']}:{x['from']}": "narrative" for x in first["unsorted"]}); s = d.sign(VISIT, *n, m=m + 30); d.sync(); return e, n, d.last[s]
def test_a_signature_never_covers_a_correction_nobody_showed_her(phone_):
    d = phone_; e, (u, _), s = signs(d); assert s["state"] == "kept", s; first = docs()[-1]; fix = d.add("amend", PID, 35, document=first["doc_id"], text=first["text"].replace("Left heel", "RIGHT heel"), why="Wrong side"); d.sync(); fixed = d.last[fix]["document"]; v = d.refresh().v[VISIT]; assert v["corrected"]["doc"] == fixed and v["corrected"]["why"] == "Wrong side" and "RIGHT heel" in v["corrected"]["text"]
    _, two, s = signs(d, ["Her daughter was there."], e, u, 40); assert s["state"] == "refused" and "correct" in s["why"].lower(), s
    again = d.sign(VISIT, *two, m=80); d.out[-1]["body"]["over"] = fixed; d.sync(); assert d.last[again]["state"] == "kept", d.last[again]; assert docs()[-1]["replaces"] == fixed and d.refresh().v[VISIT]["corrected"] is None

def test_a_tick_in_the_chart_doesnt_stand_for_words_that_changed_since(phone_):
    d = phone_; _, (u, _), s = signs(d); ver = lambda: next(x for x in d.refresh().v[VISIT]["versions"] if x["id"] == u); ticked = lambda: (kept("note-version", u).get("proof_of_arrival") or {}).get("placed") or {}; P = parts_of(docs()[-1]["text"]); [d.add("placed", VISIT, 36, version=u, section=k) for k in P]; d.sync(); assert ver()["chart_state"] == "arrived" and set(ticked()) == set(P), ver()
    d.add("amend", PID, 37, document=docs()[-1]["doc_id"], text=docs()[-1]["text"].replace("Left heel", "RIGHT heel"), why="Wrong side"); d.sync(); changed = {k for k, t in parts_of(docs()[-1]["text"]).items() if t != P[k]}; assert len(changed) == 1 and ver()["chart_state"] == "waiting" and set(P) - {k for k, x in ticked().items() if x} == changed; [d.add("placed", VISIT, 45, version=u, section=k) for k in changed]; d.sync(); assert ver()["chart_state"] == "arrived"

def test_a_tick_from_before_a_correction_is_about_the_words_from_before(phone_):
    """She ticks every part with no signal. The correction was made on her tablet after that, and it got to the office first."""
    d = phone_; _, (u, _), s = signs(d); first = docs()[-1]; P = parts_of(first["text"]); t = Device(d.p, "tablet"); t.add("amend", PID, 50, document=first["doc_id"], text=first["text"].replace("Left heel", "RIGHT heel"), why="Wrong side"); t.sync(); new = {k for k, x in parts_of(docs()[-1]["text"]).items() if x != P[k]}
    L = {d.add("placed", VISIT, 42, version=u, section=k): k for k in P}; d.sync(); assert {d.last[i]["state"] for i in L} == {"kept"} and {L[i] for i in L if d.last[i].get("old")} == new and len(new) == 1; w = kept("note-version", u); assert w["chart_state"] == "waiting" and set(P) - set(w["proof_of_arrival"]["placed"]) == new
    d.add("placed", VISIT, 55, version=u, section=[*new][0]); d.sync(); assert kept("note-version", u)["chart_state"] == "arrived"

def busy(monkeypatch, where, kind):
    """The office's database is busy the first time one of these comes in."""
    was, n = where[kind], [1]
    def one_(x, *a):
        if n[0]: n[0] = 0; raise db.psycopg.errors.DeadlockDetected("made up")
        return was(x, *a)
    monkeypatch.setitem(where, kind, one_)
@pytest.mark.parametrize("kind", ["arrive", "scores", "sign"])
def test_what_she_signed_first_is_signed_when_the_office_was_busy(phone_, monkeypatch, kind):
    """Two versions and two signatures in one go, and something in the middle has to wait for the next try."""
    d = phone_; v = d.v[VISIT]; busy(monkeypatch, field.DO, kind); d.sync_, d.sync = d.sync, lambda again=False: setattr(d, "last", dict.fromkeys([e["uid"] for e in d.out])) or []
    e, (one_, _), _ = signs(d); signs(d, ["Her daughter was there."], e, one_, 40); d.sync = d.sync_; S_ = [x["uid"] for x in d.out if x["kind"] == "sign"]; d.sync(); assert "later" in {x["state"] for x in d.last.values()} and "refused" not in {x["state"] for x in d.last.values()}, d.last
    d.sync(); assert [d.last[s]["state"] if s in d.last else "kept" for s in S_] == ["kept", "kept"], d.last; assert [bool(x.get("replaces")) for x in docs()] == [False, True] and "Her daughter was there" not in docs()[0]["text"] and "Her daughter was there" in docs()[1]["text"]
def test_a_correction_waits_its_turn_too(phone_, monkeypatch):
    d = phone_; e, (u, _), _ = signs(d); first = docs()[-1]; busy(monkeypatch, field.ABOUT, "amend"); fix = d.add("amend", PID, 41, document=first["doc_id"], text=first["text"].replace("Left heel", "RIGHT heel"), why="Wrong side"); keep = d.sync; d.sync = lambda again=False: setattr(d, "last", dict.fromkeys([x["uid"] for x in d.out])) or []; signs(d, ["Her daughter was there."], e, u, 45); d.sync = keep; s = d.out[-1]; s["body"]["over"] = field.corrects(dict(document=first["doc_id"]), fix)
    d.sync(); assert d.last[fix]["state"] == d.last[s["uid"]]["state"] == "later"; d.sync(); assert d.last[fix]["state"] == d.last[s["uid"]]["state"] == "kept" and len(docs()) == 3 and docs()[2]["replaces"] == docs()[1]["doc_id"] and "RIGHT heel" in docs()[1]["text"]

# ---- Two answers, two times, and what's already in the chart
def test_leaving_twice_keeps_the_first_time_and_a_made_visit_is_never_missed(phone_):
    d = phone_; d.add("arrive", VISIT, 0, identified=True); d.add("leave", VISIT, 45); d.sync(); first = kept("visits", VISIT)["left"]; late = d.add("leave", VISIT, 90); no = d.add("missed", VISIT, 91, why="Nobody home", told="The office", at_the_door=True); d.sync(); assert d.last[late]["state"] == "kept" and kept("visits", VISIT)["left"] == first and d.last[no]["state"] == "refused" and "in the chart as made" in d.last[no]["why"] and kept("visits", VISIT)["status"] == "done"
def test_a_visit_marked_missed_and_then_made_isnt_missed_any_more(phone_):
    d = phone_; d.add("missed", VISIT, 0, why="Nobody home", told="The office"); d.sync(); assert kept("visits", VISIT)["status"] == "missed"; d.add("arrive", VISIT, 30, identified=True); d.text(VISIT, "She was in the garden.", m=31); d.add("leave", VISIT, 60); d.sync(); v = kept("visits", VISIT); assert v["status"] == "done" and not v.get("missed_reason") and not v.get("told")
def test_a_score_changed_after_signing_changes_the_assessment_too(phone_):
    d = phone_; signs(d); key = kept("function-comparison", VISIT + "-FC")["assessment"]; assert kept("assessments", key)["function_total"] == 50; d.add("settle", VISIT, 50, items={"eating": dict(did="changed", score=3)}); d.sync(); a = kept("assessments", key); assert a["function_scores"]["eating"] == 3 and a["function_total"] == 48
    add("assessments", key, dict(sent_to_medicare="2026-05-05")); no = d.add("settle", VISIT, 55, items={"eating": dict(did="changed", score=2)}); d.sync(); assert d.last[no]["state"] == "refused" and "went to Medicare" in d.last[no]["why"] and kept("assessments", key)["function_scores"]["eating"] == 3

def test_when_two_people_answer_one_worry_it_opens_again_with_both(phone_):
    d = phone_; d.add("arrive", VISIT, 0, identified=True); d.add("report", VISIT, 1, text="The calf is swollen", said_by="Family or a caregiver"); d.sync(); key = d.refresh().v[VISIT]["brief"]["raised"][0]["concern"]; add("concern-work", key, dict(closed_at="2026-05-05T07:30:00", closed_by="EMP-091", did="Called the daughter, it went down")); w = lambda: kept("concern-work", key)
    d.add("looked", VISIT, 5, concern=key, text="Calf is 4 cm bigger and hot"); d.sync(); assert w()["closed_at"] is None and [n["words"] for n in w()["notes"]] == ["Called the daughter, it went down", "Calf is 4 cm bigger and hot"]; r = d.refresh().v[VISIT]["brief"]["raised"][0]; assert not r.get("answer") and [n["words"] for n in r["notes"]] == [n["words"] for n in w()["notes"]] and "Dana Greyling" in r["notes"][1]["by"] and "EMP" not in str([n["by"] for n in r["notes"]])
def test_an_answer_from_before_doesnt_close_what_was_opened_since(phone_):
    d = phone_; d.add("arrive", VISIT, 0, identified=True); d.add("report", VISIT, 1, text="The calf is swollen", said_by="Family or a caregiver"); d.sync(); key = d.refresh().v[VISIT]["brief"]["raised"][0]["concern"]; w = lambda: kept("concern-work", key); add("concern-work", key, dict(notes=[dict(at="2026-05-05T09:20:00", by="EMP-091", words="4 cm bigger, sent her for a scan"), dict(at="2026-05-05T09:25:00", by="EMP-002", words="No scan yet")], closed_at=None, closed_by=None, did=None))
    t = Device(d.p, "tablet"); t.add("looked", VISIT, 4, concern=key, text="Calf looks fine to me"); t.sync(); assert not w().get("closed_at") and [n["words"] for n in w()["notes"]] == ["Calf looks fine to me", "4 cm bigger, sent her for a scan", "No scan yet"]
    d.add("looked", VISIT, 40, concern=key, text="Scan was clear"); d.sync(); assert w()["closed_at"] and w()["did"] == "Scan was clear"
def test_an_answer_to_something_faith_sent_goes_to_somebody(phone_):
    add("message", "MSG-MADEUP-1", dict(message_id="MSG-MADEUP-1", to=dict(person="EMP-001", name="Dana Greyling"), about=dict(patient=PID, visit=VISIT), words="Weight is up 4 pounds since Friday", made_at="2026-05-05T07:00:00")); d = phone_; d.add("got", PID, 1, message="MSG-MADEUP-1", did="can't", words="I'm at another visit until noon"); d.sync(); b = [m for m in all_("message") if (m.get("about") or {}).get("answers") == "MSG-MADEUP-1"]; assert len(b) == 1 and b[0]["to"] == dict(person=None, seat="Patient care manager") and b[0]["words"] == "I'm at another visit until noon"

# ---- What's in the home
def test_what_a_bottle_says_is_shown_in_her_words_and_a_new_dose_opens_the_line(office, tmp_path):
    said, later_ = "Lisinopril 40 mg twice a day, from her old doctor, filled in April", "Lisinopril 20 mg daily, new bottle"; x = go(office, tmp_path, "bottle")
    assert said in x["dark"] and "with the next sync" in x["dark"] and x["out"] == [] and said in x["page"] and "Doesn't match" in x["page"].split(said)[0] and x["office"]["home_words"] == [said] and x["office"]["home_apart"] is True and x["office"]["medicine"] == "lisinopril 10 mg daily"
    assert said not in x["settled"].split("Doesn't match", 1)[-1].split("Somebody settled", 1)[0] or "Somebody settled" not in x["settled"]; assert later_ in x["again"] and said not in x["again"] and "the bottle says something else" in x["again"]
def test_the_same_bottle_said_two_ways_is_one_and_a_different_dose_is_different():
    same, not_ = [("lisinopril 10 mg daily", "Lisinopril 10mg once a day"), ("Zestril 10 mg daily", "lisinopril 10 mg daily"), ("levothyroxine 50 \u00b5g daily", "levothyroxine 50 mcg daily"), ("apixaban", "apixaban 2.5 mg twice a day"), ("digoxin 0.125 mg daily", "Digoxin 125 mcg daily"), ("Digoxin .125 mg", "digoxin 125 mcg"), ("metformin 1 g twice a day", "Metformin 1,000 mg twice a day"), ("Percocet 5-325", "oxycodone and acetaminophen 5/325 mg"), ("metoprolol 25 mg", "metoprolol succinate 25 mg"), ("lisinopril 10 mg, filled 4/26", "lisinopril 10 mg")], [("warfarin 5 mg daily", "warfarin 2 mg daily"), ("levothyroxine 50 mcg daily", "levothyroxine 50 mg daily"), ("lisinopril 10 mg, one tablet daily", "lisinopril 10 mg, 2 tablets daily"), ("apixaban 2.5 mg daily", "apixaban 2.5 mg twice a day"), ("Percocet 5-325", "Percocet 10-325"), ("hydrocodone 5/325 mg", "hydrocodone 10/325 mg"), ("Advair 250/50 twice a day", "Advair 500/50 twice a day"), ("metoprolol tartrate 25 mg twice a day", "metoprolol succinate 25 mg twice a day"), ("digoxin .125 mg", "digoxin 125 mg")]
    assert [M.same(*x) for x in same] == [True] * 10 and [M.same(*x) for x in not_] == [False] * 9; assert packet.medicine("Digoxin .125 mg daily", True, None)["dose"] == "0.125 mg" and referral.same_dose(*[packet.medicine(w, True, None) for w in ("digoxin 0.125 mg daily", "digoxin 125 mcg daily")])
    assert M.bottles("metoprolol 25 mg twice a day and lisinopril 10 mg daily") == ["metoprolol 25 mg twice a day", "lisinopril 10 mg daily"] and M.bottles("warfarin 5 mg daily, label says 2 mg") == ["warfarin 5 mg daily, label says 2 mg"]
def test_what_was_settled_isnt_opened_again_by_what_was_said_before_it(phone_):
    d, key = phone_, "medicines-01788"; d.add("arrive", VISIT, 0, identified=True); d.add("medicine", VISIT, 1, text="Lisinopril 40 mg twice a day"); d.sync(); nurse().get(f"/patients/{PID}/medications/reconcile"); assert kept("medicines", key)["home_apart"]; settled("change", now="lisinopril 20 mg daily"); later(1)
    d.add("medicine", VISIT, 70, text="Lisinopril 20 mg daily"); d.sync(); m = kept("medicines", key); assert m["home_words"] == ["Lisinopril 20 mg daily"] and not m["home_apart"]; d.add("medicine", VISIT, 71, key=key, there=True); d.sync(); assert not kept("medicines", key)["home_apart"]
    d.add("medicine", VISIT, 72, text="Lisinopril 40 mg daily"); d.sync(); assert kept("medicines", key)["home_apart"]; settled("stop"); d.add("medicine", VISIT, 73, key=key, there=True); d.sync(); p = nurse(); t = re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", p.get(f"/patients/{PID}/medications/reconcile?m={key}").get_data(as_text=True))); assert "was stopped on" in t and "Record the answer" in t

# ---- Two people, two devices, and the time on the clock
def test_two_answers_to_one_worry_both_stand(office, tmp_path):
    x = go(office, tmp_path, "lookedtwice"); w = json.dumps(x["office"]); assert x["out"] == [] and "4 cm bigger" in w and "No swelling today" in w and "4 cm bigger" in x["sheet"] and "No swelling today" in x["sheet"]

def test_the_time_in_the_box_is_the_time_written_down(office, tmp_path):
    x = go(office, tmp_path, "clock"); a, m, l = x["arrived"], x["measured"], x["left"]; assert a[0] < a[1] == a[2][11:16] and m[0] < m[1] and f"taken at {int(m[1][:2])}:{m[1][3:]} AM" in m[2] and l[1][11:16] == l[0], x

def test_a_visit_that_runs_past_midnight_ends_the_next_day(office, tmp_path):
    x = go(office, tmp_path, "midnight"); t = x["at"]; day_, nxt = t["date"], (__import__("datetime").date.fromisoformat(t["date"]) + __import__("datetime").timedelta(1)).isoformat()
    assert t["plain"] == [day_ + "T07:00:00", day_ + "T23:50:00"] and t["morning"] == day_ + "T00:20:00" and t["evening"] == t["noon"] == nxt + "T00:20:00" and t["late"] == nxt + "T08:10:00" and t["wrong"] == day_ + "T06:10:00" and t["early"] == day_ + "T11:00:00"
    assert x["box"] < "06:00" and x["left"][1] == f"{nxt}T{x['box']}:00" and x["after"][0].startswith(nxt) and x["after"][1] == nxt + "T00:05:00" and x["after"][2] == day_ + "T07:00:00"

def test_am_picked_for_pm_isnt_a_thirteen_hour_visit(office, tmp_path):
    x = go(office, tmp_path, "slip"); t = x["at"]; nxt = (__import__("datetime").date.fromisoformat(t["date"]) + __import__("datetime").timedelta(1)).isoformat(); assert t["slip"] == t["date"] + "T02:15:00" and t["slip2"] == t["date"] + "T08:15:00" and t["night"] == nxt + "T00:10:00" and t["long"] == nxt + "T06:30:00" and x["said"] == "Departure must follow the arrival time." and x["left"] is None

# ---- What goes to whom
def test_with_no_nurse_on_the_case_the_care_manager_is_who_it_says(office, tmp_path):
    x = go(office, tmp_path, "nonurse"); said = " ".join([x["visit0"], x["page"], x["toast"], x["visit"], x["report"], *x["note"]]).lower(); assert "the nurse has it" not in said and "told the nurse" not in said and "tell the nurse" not in said and "Call the care manager before you start" in x["empty"] and "tell the care manager" in x["page"].lower() and "patient care manager has it" in x["toast"].lower() and "patient care manager has it" in x["visit"].lower() and any("Told the care manager" in l for l in x["note"])
    assert any("calf" in (w or "") and "manager" in json.dumps(to).lower() for to, w in x["went"]) and "Not done She said: not today, her daughter is coming at 2:00" in x["task"]

def test_a_handoff_says_the_same_thing_on_every_page(office, tmp_path):
    x = go(office, tmp_path, "handoffs"); on = lambda k, w: [s for s in ("VISIT", "REVIEW", "DONE", "CL12") if w not in x[k][s]]; assert not [s for s in ("REVIEW", "DONE") if "Nothing handed over" not in x["question"][s]] and "Hand something over" in x["question"]["VISIT"]
    assert on("one", "Waiting") == ["CL12"] and "It's still yours until they take it" in x["one"]["CL12"] and not on("took", "has it") and not [s for s in ("VISIT", "REVIEW", "DONE") if "1 of 2 taken. Waiting on" not in x["two"][s]] and not on("cant", "can't take it") and not [s for s in x["cant"] if "still yours" not in x["cant"][s]]
def test_a_handoff_somebody_else_took_isnt_still_hers(office, tmp_path):
    x = go(office, tmp_path, "rehand"); assert not [s for s, t in x["cant"].items() if "can't take it" not in t] and "Pick who it goes to" in x["toast"] and x["filled"] == "Please check her heel on Thursday" and "Receiving clinician" in x["to"]; a = [m for m in x["messages"] if m[1] in ("Please check her heel on Thursday", "Dana here. Please look at the left heel on Thursday")]; assert len(a) == 2 and a[0][0]["person"] != a[1][0]["person"]
    assert not [s for s, t in x["sent"].items() if "can't take it" in t] and "Waiting on" in x["sent"]["VISIT"] and not [s for s, t in x["took"].items() if "can't take it" in t] and "All 2 were taken" in x["took"]["VISIT"]

# ---- A new code, and four days in a drawer
def test_what_she_decided_before_a_new_code_comes_back_with_the_old_one(office, tmp_path):
    x = go(office, tmp_path, "oldwork"); why = {"vital_signs": "The cuff hurts her arm since the stroke"}; assert x["had"]["say"]["not_done"] == why and sorted(x["fresh"]["lines"]) == sorted([HEEL, LUNGS]); n = x["now"]; assert sorted(n["lines"]) == sorted([HEEL, "Called Dr. Tarrow", LUNGS]) and n["say"]["not_done"] == why and n["arrived"] == x["fresh"]["arrived"] and set(n["scores"].values()) == {3}
    t, o = x["then"], x["office"]; assert t["out"] == [] and t["heads"] == 1 and sorted(t["lines"]) == sorted(o["lines"]) == sorted(n["lines"]) and o["reasons"] == why and o["loose"] == [] and not [d for d in x["drawers"] if d.startswith("faith-EMP")]
def test_a_note_signed_before_a_new_code_stays_signed(office, tmp_path):
    x = go(office, tmp_path, "oldsigned"); assert x["had"]["signed"] and x["now"]["signed"]["signed"] == x["had"]["signed"] and x["then"]["signed"]["signed"] == x["had"]["signed"] and x["then"]["out"] == [] and x["then"]["heads"] == 1 and x["office"]["signed"] and sorted(x["office"]["lines"]) == sorted([HEEL, WEAK])
def test_what_she_wrote_twice_is_in_the_note_once_and_words_beat_a_reason(office, tmp_path):
    x = go(office, tmp_path, "oldagain"); t = x["then"]; assert sorted(t["lines"]) == sorted([HEEL, WEAK, WEAK + ". Her son was there", LUNGS, "Called Dr. Tarrow"]) and "skin" not in (t["say"].get("not_done") or {}) and t["over"]["skin"] == "She would not let me take the dressing off" and "You'd said this wasn't done" in x["skin"] and HEEL in x["skin"]; skin = parts_of(x["docs"][-1][2])["skin"]; assert HEEL in skin and "Not done" not in skin and x["docs"][-1][2].count(LUNGS) == 1 and "Her son was there" in x["docs"][-1][2] and x["then"]["heads"] == 1
def test_an_old_drawer_never_opens_a_note_the_chart_has(office, tmp_path):
    x = go(office, tmp_path, "oldinchart"); assert x["placed"]["state"] == "arrived" and x["then"]["signed"]["signed"] == x["placed"]["signed"] and x["then"]["signed"]["state"] == "arrived" and x["then"]["heads"] == 2 and FELL in x["pick"] and HEEL in x["pick"] and len(x["docs"]) == 1
def test_words_left_in_a_box_for_four_days_still_say_whose_they_are(office, tmp_path):
    x = go(office, tmp_path, "longaway"); assert "Ruth Ellingsworth" in x["sync"] and "Her heel smells" in x["sync"] and x["charts"] == 0

# ---- Signed stays signed
def test_one_tap_on_another_page_doesnt_undo_a_signature(office, tmp_path):
    x = go(office, tmp_path, "taps"); assert x["before"]["signed"] and "Change a signed note?" in x["asked"] and x["cancelled"] == x["before"] and x["changed"]["signed"]["signed"] is None and any("bottles" in l for l in x["changed"]["lines"])
def test_a_note_thats_in_the_chart_is_corrected_and_what_changed_since_is_still_told(office, tmp_path):
    x = go(office, tmp_path, "inchart"); assert x["placed"]["state"] == "arrived" and "This note is in the chart" in x["inchart"] and x["there"].startswith("#CL10/") and x["still"] == x["placed"] and "short of breath" in x["report"] and x["concerns"] == 1
def test_what_changed_after_she_signed_is_never_lost_on_a_full_phone(office, tmp_path):
    x = go(office, tmp_path, "fullreport"); words = "Left calf is 4 cm bigger than the right and it hurts her"; assert "out of room" in x["sheet"] and x["at"][0].startswith("#REPORT/") and x["at"][1] == words and words in x["report"] and "noticed" not in x["box"] and x["still"] and x["concerns"] == 1
def test_a_signed_note_she_opened_and_left_alone_is_closed_again(office, tmp_path):
    x = go(office, tmp_path, "opened"); assert "isn't in the chart yet" not in x["open"] and "open" not in x["box"] and "Change a signed note?" in x["asked"] and "Signed" in x["typed"] and "Her son called about the bed rail" in x["typed"] and "signed without this" in x["sheet"] and x["back"][0].startswith("#CL08/") and x["back"][1] == "Her son called about the bed rail"
    assert x["placed"]["signed"]["state"] == "arrived" and "open" not in x["placed"]["box"] and "This note is in the chart" in x["inchart"] and x["still"] == x["placed"]["signed"]
def test_the_scores_she_picks_are_the_ones_on_the_assessment(office, tmp_path):
    x = go(office, tmp_path, "rescored"); assert x["out"] == [] and x["signed"] and x["scores"] == dict(hers=30, filed=[30]) and "of ten scored" not in x["sync"] and "Nothing" in x["sync"]
def test_with_a_drafter_on_she_signs_the_words_on_the_page(office, tmp_path):
    x = go(office, tmp_path, "drafter"); body = x["docs"][-1][2]; assert x["then"]["signed"]["signed"] and x["then"]["out"] == []; assert all(t in x["read"] and t in x["note"] for t in parts_of(body).values() if len(t) < 200), body
def test_words_typed_on_a_page_thats_gone_can_still_be_used(office, tmp_path):
    x = go(office, tmp_path, "nowhere"); assert all(w in x["sync"] for w in ("The cuff is broken", "It smells like it did in March", "The calf is 4 cm bigger", "She used the walker")) and "things before you can sign" in x["review"] and x["cuff"][0].startswith("#SECT/") and "isn't here any more" in x["smell"] and x["there"][0].startswith("#CL08/") and "It smells like it did in March" in x["there"][1] and "isn't here any more" in x["calf"] and sorted(x["then"]) == ["cmp:gait", "note", "skip:vital_signs"]
def test_an_agency_made_again_under_the_same_name_doesnt_show_the_first_ones_work():
    """The office stays open while the trial is taken down and made again."""
    line = lambda: one("select body from worked_out where source = 'medicine-line' and record_key = 'medicines-01788'")["body"]["home"]
    for n in range(2): trial(FIRST); d = Device(nurse()); d.add("arrive", VISIT, 0, identified=True); d.add("medicine", VISIT, 1, text=f"Lisinopril {20 + n * 20} mg daily"); d.sync(); assert nurse().get(f"/patients/{PID}/medications/reconcile").status_code == 200 and line()["words"] == [f"Lisinopril {20 + n * 20} mg daily"]
