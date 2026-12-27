"""Danger first, who's really watching, what a patient may ask for, and the practice agency.
Requirements HH-536 to 538, HH-543, HH-546, HH-556, HH-572, HH-578, HH-580 to 594, HH-596, HH-609, HH-611, HH-613 to 615, HH-620 to 622.
# parallel: 3
# last: messages come in, people are called and answers are written down, and FAITH never takes a record back"""
import json, os, re, sys
from datetime import date
from urllib.parse import unquote
import pytest
sys.path.insert(0, os.path.dirname(__file__))
from conftest import Person
from faith import db, engine, field, follow, line, messages as m, phones, store
from faith.line import Not

HERE = os.path.dirname(__file__)
def rows(a, sql, *v):
    with db.connect(a, "owner") as c: r = c.execute(sql, v); return r.fetchall() if r.description else None
def clock(a, t): rows(a, "update agency_clock set now_at = %s", t)
def get(a, source, key):
    with line.as_line(a) as c: return store.get(c, source, key)
def sheet(a, **f): rows(a, "update practice set body = %s::jsonb", json.dumps(f))
def kinds(t, asked=None): return [p["kind"] for p in m.pieces(t, asked)]
def person(a, who, founder=False): x = rows(a, "select login, name, role, branch from person where person_id = %s", who)[0]; p = Person(a, x["login"], a["founder_password" if founder else "staff_password"]); p.id, p.name, p.branch = who, x["name"], x["branch"]; return p
def one(a, role, branch=None): return rows(a, "select person_id p from person where role = %s and active and (%s::text is null or branch = %s) order by person_id", role, branch, branch)[0]["p"]
def told(p, u, **d): r = p.post(u, **d); x = re.search(r"faith_said=([^;]*)", " ".join(r.headers.getlist("Set-Cookie"))); p.at = r.headers.get("Location"); return r.status_code, unquote(x[1]) if x else ""
def new_patients(a, branch="North", kind="Mobile"): return [r["k"] for r in rows(a, "select p.record_key k from record p join worked_out l on l.source = 'line-now' and l.record_key = p.record_key where p.source = 'patients' and p.branch = %s and l.body->>'state' = 'on' and l.body->>'kind' = %s order by 1", branch, kind)]

@pytest.fixture(scope="module", autouse=True)
def put_back(a):
    top = rows(a, "select max(batch_id) b from batch")[0]["b"]; was = rows(a, "select now_at from agency_clock")[0]["now_at"]; clock(a, "2026-05-25T09:40"); engine.ensure(a); yield
    rows(a, "update practice set body = '{}'"); clock(a, was); rows(a, "delete from part where batch_id > %s", top); rows(a, "delete from outside"); rows(a, "update worked_state set version = 'none'"); engine._kept.clear()
@pytest.fixture(scope="module")
def used(): return set()
@pytest.fixture
def pt(a, used):
    """A North patient with a cell phone and texts on, that no other test has used."""
    k = next(x for x in new_patients(a) if x not in used and x != "MU-0001"); used.add(k); return k
@pytest.fixture
def night(a): clock(a, "2026-05-26T02:10"); yield "2026-05-26T02:10"; sheet(a); clock(a, "2026-05-25T09:40")

# ---- Danger comes first (HH-581, HH-584)

with open(os.path.join(HERE, "words", "danger-320.json"), encoding="utf-8") as h: SAID = json.load(h)
def lands(t):
    p = m.pieces(t); k = {x["kind"] for x in p}
    return "911" if "emergency" in k else "nurse" if k & {"worry", "a fall", "body words"} else "person now" if any(x["limit"] == "reply-now" for x in p) else "today"

def test_every_emergency_in_320_texts_goes_out_as_one_and_nothing_worrying_waits_for_the_afternoon():
    """The texts came from a writer who never saw the list. The list was fixed on them afterward, so this only shows it hasn't slipped since. The blind score is in the changelog."""
    assert len(SAID) == 320
    for x in SAID:
        got = lands(x["text"]); assert x["want"] != "emergency" or got == "911", (x["text"], got); assert x["want"] != "nurse" or got in ("911", "nurse", "person now"), (x["text"], got)
    wrong = [x["text"] for x in SAID if x["want"] == "neither" and lands(x["text"]) == "911"]; assert len(wrong) <= 2, wrong

with open(os.path.join(HERE, "words", "danger-170.json"), encoding="utf-8") as h: AGAIN = json.load(h)
def test_every_emergency_in_the_second_set_reaches_a_person_now_with_the_911_words():
    """170 more, from another writer who never saw the list. Its first score is in the changelog. This one says the list hasn't slipped since."""
    assert len(AGAIN) == 170; got = lambda want: [(x["text"], lands(x["text"])) for x in AGAIN if x["want"] == want]
    assert all(l in ("911", "nurse") for _, l in got("emergency")), [x for x in got("emergency") if x[1] not in ("911", "nurse")]; assert sum(l == "911" for _, l in got("emergency")) >= 78
    assert all(l != "today" for _, l in got("nurse")), [x for x in got("nurse") if x[1] == "today"]; assert sum(l == "911" for w in ("nurse", "neither") for _, l in got(w)) <= 3
@pytest.mark.parametrize("text,want", [("We need more gloves and the large briefs please", "supplies"), ("is the aide still coming at 2?", "visit question"), ("a que hora viene la muchacha mañana?", "visit question"), ("ya casi no nos quedan guantes", "supplies"), ("Door code changed to 4471", "getting in"), ("Mejor vengan el miércoles", "another time")])
def test_everyday_requests_wait_for_the_desk_and_not_a_nurse(text, want): assert want in kinds(text) and lands(text) == "today", m.pieces(text)

@pytest.mark.parametrize("text", ["cheast feels tight cant breth", "She fell in the kitchen and she cant get up", "I'm not kidding, my chest hurts bad", "sorry to bother you but my husband wont wake up", "Do I take this one with food? Also my throat is closing", "no me puedo levantar y me duele el pecho", "trouble breathing no. chest pain yes"])
def test_danger_is_found_in_the_middle_of_anything(text): assert m.danger(text)["emergency"] and kinds(text)[0] == "emergency"
@pytest.mark.parametrize("text", ["no chest pain today", "no chest pain no shortness of breath just checking in like you asked", "heart attack 10 years ago", "can not get up early, afternoon is better", "I fell asleep and missed your call", "dying to see my grandkids", "that bill about gave me a heart attack", "he said fire up the grill"])
def test_words_that_only_sound_like_danger_dont_call_911(text): assert not m.danger(text)["emergency"]
def test_a_real_word_is_never_read_as_a_slip_of_a_danger_word():
    for said, word in (("hear", "heart"), ("would", "wound"), ("door", "dolor"), ("breach", "breath"), ("threat", "throat"), ("smell", "small"), ("walking", "waking")): assert not m.near(said, word), (said, word)
    for said, word in (("breth", "breath"), ("cheast", "chest"), ("siezure", "seizure"), ("wounds", "wound"), ("bleding", "bleeding")): assert m.near(said, word), (said, word)

@pytest.mark.parametrize("text", ["yes but not before 10", "friday works better", "ok but not Tuesday", "yes if you can be here by noon", "si pero despues de las 2", "yes, only if its Dana", "yep, after lunch is best"])
def test_a_yes_with_a_condition_is_never_a_yes_to_the_visit(text):
    """HH-582. It asks for another time, or a person reads it."""
    for asked in (None, "visit"): k = kinds(text, asked); assert "yes" not in k and set(k) & {"another time", "can't tell"}, (asked, k)
@pytest.mark.parametrize("text", ["yes", "yes thats fine", "ok not a problem", "Yes. Call me before you come", "sure works for me", "no problem yes"])
def test_a_plain_yes_is_still_a_yes(text): assert "yes" in kinds(text, "visit")
def test_words_nobody_listed_reach_a_person_now_and_never_wait_as_unsorted():
    """HH-582: the list can't hold every way to say something is wrong. What it can't read goes to a person within the hour."""
    for t in ("his foot is all funny colored and he dont look right to me", "Mama aint herself and I got a bad feeling", "something popped in my belly when I coughed"): assert lands(t) in ("911", "nurse", "person now"), t
    p = m.pieces("the purple thing is doing that again"); assert [x["kind"] for x in p] in (["unread"], ["body words"]) and p[0]["limit"] == "reply-now" and not p[0]["sure"]
    p = m.pieces("I think i gave mom 10 times the insulin i was supposed to"); assert p[0]["kind"] == "emergency"

def test_one_message_with_four_things_in_it_opens_four():
    """HH-578's own example, word for word."""
    p = m.pieces("The nurse can come, therapy needs Friday, wound supplies are low and the new medicine makes her dizzy"); assert [x["kind"] for x in p] == ["worry", "yes", "another time", "supplies"]
    assert [x["words"] for x in p] == ["the new medicine makes her dizzy", "The nurse can come", "therapy needs Friday", "wound supplies are low"] and p[0]["seat"] == "Nurse" and p[0]["limit"] == "reply-now"

# ---- An emergency (HH-584 to 590)

@pytest.mark.parametrize("text", ["I want to complain. She never washes her hands.", "I'm almost out of gauze. That nurse was awful to my wife and I want to make a complaint", "She was late again and left early. I need more gauze. I want to file a complaint.", "I got dizzy this morning. She just ignored me. I want to complain about her"])
def test_what_nobody_could_place_goes_with_the_complaint_and_nowhere_else(text):
    """HH-562, HH-595. Nothing is left out, and nothing about the person rides along with the gauze."""
    l = m.pieces(text); c = next(p for p in l if p["kind"] == "complaint"); assert c["seat"] == "Patient care manager" and "Nurse" not in [p["seat"] for p in l] and not {"unread", "body words", "can't tell"} & {p["kind"] for p in l}
    for w in ("washes her hands", "awful to my wife", "left early", "ignored me"):
        if w in text: assert w in c["words"] and not any(w in p["words"] for p in l if p is not c), (w, l)
    if "gauze" in text: assert next(p for p in l if p["kind"] == "supplies")["seat"] == "Supply clerk"
    if "ignored" not in text and "rude" not in text: assert c["limit"] == "reply-now"          # words on no list are read within the hour
def test_somebody_hurt_by_a_nurse_isnt_called_back_by_that_nurse(a, night, pt):
    """The care manager gets it in the same hour. After hours the list is rung without that nurse, and a complaint never rings a nurse at all."""
    l = {p["kind"]: p for p in m.pieces("I want to complain, she hurt my arm when she pulled me up")}; assert l["worry"]["seat"] == "Patient care manager" and l["worry"]["limit"] == "reply-now"
    with line.as_line(a) as c: own = line.nurse_of(c, pt)["person"]
    e, _ = line.take_in(a, pt, "I want to complain. She never washes her hands. She hurt my arm when she pulled me up"); rung = {r["b"]["to"]["person"]: r["b"]["words"] for r in rows(a, "select body b from record where source = 'message' and record_key like %s", f"%{e}%") if r["b"].get("to")}
    assert rung and own not in rung and not any("washes" in w for w in rung.values()), rung

def test_at_2_in_the_morning_the_words_go_both_ways_and_people_are_rung_together(a, night, pt):
    e, out = line.take_in(a, pt, "cheast feels tight cant breth"); b = get(a, "emergency", f"EMG-{e}"); assert out[0]["kind"] == "emergency" and [w["way"] for w in b["words_sent"]] == ["text", "voice"] and all("911" in w["words"] for w in b["words_sent"])
    assert b["words_sent"][0]["at"] >= b["recognized_at"]["came"] and all(w["landed"] for w in b["words_sent"])
    ring = lambda x: x["starts"]; l = b["called"]; assert len(l) >= 3 and l[0]["starts"] == l[1]["starts"] and sorted(l, key=ring) == l
    from datetime import datetime
    assert (datetime.fromisoformat(l[2]["starts"]) - datetime.fromisoformat(l[0]["starts"])).total_seconds() < 60          # the third is ringing before the first one's phone stops
    for w in b["words_sent"]: assert not re.search(r"help is (on|coming)|on (the|its|their) way|we('ve| have) (sent|called)", w["words"], re.I)          # HH-587
    assert b["help_established"] == "not known" and b["dispatch_number"] is None

def went(a, p, e): return [(r["b"]["about"]["way"], r["b"]["about"]["kind"], r["b"]["words"]) for r in rows(a, "select body b from record where source = 'conversation' and patient_id = %s and body->'about'->>'answers' = %s and body->'about'->>'direction' = 'Out'", p, e)]
def test_when_somebody_may_be_hurting_them_nothing_that_goes_back_gives_it_away(a, night, pt):
    """Whoever holds the phone may be the one doing it (specs/17, specs/19). No automatic call, nothing about 911 or a nurse, and people are still rung at once."""
    said = "my son locked me in the bedroom, he hit me again. please dont call this phone he checks it"; e, out = line.take_in(a, pt, said); g = get(a, "emergency", f"EMG-{e}"); l = went(a, pt, e)
    assert [(w, k) for w, k, _ in l] == [("text", "quiet")] and not re.search(r"911|emergency|nurse|hurt|safe", l[0][2], re.I) and len(g["called"]) >= 2 and g["tried_and_left"]["hush"]
    b = rows(a, "select body b from record where source = 'message' and record_key = %s", f"EMG-{e}-{g['called'][0]['person']}"); assert "may be the one hurting them" in b[0]["b"]["words"]
def test_a_worry_at_home_is_as_quiet_and_other_danger_still_gets_the_911_words(a, night, used):
    k = next(x for x in new_patients(a) if x not in used and x != "MU-0001"); used.add(k); e, out = line.take_in(a, k, "i'm scared of my husband when he drinks"); l = went(a, k, e); assert [x[1] for x in l] == ["quiet"], l
    job = next(r["b"] for r in rows(a, "select body b from record where source = 'promise' and patient_id = %s", k) if r["b"]["came_from"]["entry"] == e); assert job["problem"]["hush"] and "may be the one hurting them" in job["what"]
    e, _ = line.take_in(a, k, "he choked me and now i cant breathe"); l = went(a, k, e); assert [(w, x) for w, x, _ in l] == [("text", "emergency")], l
def test_picking_up_isnt_having_it_and_only_one_person_has_it(a, night, pt):
    e, _ = line.take_in(a, pt, "He wont wake up"); k = f"EMG-{e}"; first, second = [x["person"] for x in get(a, "emergency", k)["called"]][:2]; assert not get(a, "emergency", k).get("has_her")
    with pytest.raises(Not, match="Say what you'll do"): line.accept(a, k, first, " ")
    line.cant(a, k, first); line.accept(a, k, second, "Calling them now and staying on")
    with pytest.raises(Not, match="You're clear"): line.accept(a, k, first, "me too")
    clear = [r["body"]["words"] for r in rows(a, "select body from record where source = 'message' and record_key like %s", f"{k}-%-clear")]; name = get(a, "emergency", k)["has_her"]["name"]; assert clear and all(name in t and "You're clear" in t for t in clear)

def test_help_is_established_by_four_proofs_and_not_by_a_phone_call(a, night, pt):
    e, _ = line.take_in(a, pt, "she passed out in the bathroom"); k = f"EMG-{e}"; who = get(a, "emergency", k)["called"][0]["person"]; line.accept(a, k, who, "Calling now")
    assert not line.proof(a, k, None, "I called 911", who) and get(a, "emergency", k)["help_established"] == "not known"
    with pytest.raises(Not, match="Nothing shows help"): line.end(a, k, who, "reached", "I think they went")
    assert line.proof(a, k, "crew", "Two people are here with a stretcher", who); line.end(a, k, who, "reached", "The crew has her"); b = get(a, "emergency", k); assert b["ended"]["how"] == "Help reached them" and get(a, "promise", b["ended"]["owed"][0])["what"] == "Tell the doctor what happened"
    with pytest.raises(Not, match="already closed"): line.end(a, k, who, "reached", "again")

def test_an_aide_cant_say_it_wasnt_one(a, night, pt):
    e, _ = line.take_in(a, pt, "chest pains"); k = f"EMG-{e}"; aide = one(a, "AIDE")
    with pytest.raises(Not, match="A nurse has to say"): line.end(a, k, aide, "not one", "She laughed about it")
    line.end(a, k, one(a, "RN", "North"), "not one", "Talked with her. She pulled a muscle and is breathing easy"); assert get(a, "emergency", k)["ended"]["how"] == "It wasn't an emergency"

def test_nobody_answers_and_every_way_left_is_still_tried(a, night, pt):
    """HH-536 to 538: nobody picks up. The words still go, everybody is rung, the record says nobody has it, and FAITH takes no clinical step of its own."""
    everyone = [r["p"] for r in rows(a, "select person_id p from person where active")]; top = rows(a, "select max(batch_id) b from batch")[0]["b"]; sheet(a, silent=everyone); e, _ = line.take_in(a, pt, "cant breathe"); b = get(a, "emergency", f"EMG-{e}")
    assert len(b["called"]) >= 3 and not any(x["picked_up"] for x in b["called"]) and not b.get("has_her") and all(w["landed"] for w in b["words_sent"]); director = one(a, "Director of nursing"); assert director in {x["person"] for x in b["called"]}
    made = {r["s"] for r in rows(a, "select distinct source s from part where patient_id = %s and batch_id > %s", pt, top)}; assert "emergency" in made and made <= {"conversation", "communication-event", "emergency", "message", "promise"}, made

def test_both_companies_down_holds_the_words_and_sends_them_once(a, night, pt):
    sheet(a, down=list(phones.COMPANIES)); e, _ = line.take_in(a, pt, "blood everywhere cant stop it"); b = get(a, "emergency", f"EMG-{e}"); assert not any(w["landed"] for w in b["words_sent"]) and len(b["called"]) >= 3
    sheet(a); line.sweep(a); out = [get(a, "conversation", w["message"]) for w in b["words_sent"]]; assert all(x.get("sent_at") for x in out); line.sweep(a); assert rows(a, "select count(*) n from outside where key = %s", b["words_sent"][0]["message"])[0]["n"] == 1

def test_after_a_stop_the_emergency_is_still_called_by_voice(a, night, pt):
    line.take_in(a, pt, "STOP"); e, _ = line.take_in(a, pt, "chest pain"); w = {x["way"]: x for x in get(a, "emergency", f"EMG-{e}")["words_sent"]}; assert w["voice"]["landed"] and w["text"]["blocked"]

def test_words_about_the_body_at_night_ring_the_one_on_call(a, night, pt):
    """HH-583: a nurse's own phone is off at 2 AM, so what can't wait goes down tonight's list until somebody picks up."""
    with line.as_line(a) as c: r = line.covered(c, "North", line.now_of(c))["route"]
    sheet(a, silent=[r["nurse"]]); e, out = line.take_in(a, pt, "gained 6 pounds since friday"); job = get(a, "promise", next(x["job"] for x in out if x.get("job"))); assert job["has_it"]["person"] == r["backup"] and job["due"]["limit"] == "reply-now"

# ---- Who's really watching (HH-591 to 594)

def test_a_name_on_a_list_isnt_coverage(a, night):
    b = "West"
    with line.as_line(a) as c: v = line.covered(c, b, line.now_of(c)); route = v["route"]
    assert route["nurse"] and v["state"] in ("Limited", "Covered", "Not covered")
    sheet(a, silent=[route["nurse"]]); v = line.test_line(a, b); assert v["state"] == "Covered by backup" and v["acts"] == route["backup"] and sum(t["who"] == route["nurse"] for t in v["tests"] if t["at"].startswith("2026-05-26T02:10")) == 2
def test_when_nobody_answers_what_was_open_moves_and_questions_stop(a, night, used):
    """HH-592, 593. Everyone silent: the open conversation goes to a name, the administrator hears, and nothing that asks a patient how they feel goes out."""
    b = "East"; pid = next(x for x in new_patients(a, b) if x not in used); used.add(pid); clock(a, "2026-05-26T01:30"); e, out = line.take_in(a, pid, "my heart is racing"); key = next(x["job"] for x in out if x.get("job"))
    with line.as_line(a) as c: r = line.covered(c, b, line.now_of(c))["route"]
    clock(a, "2026-05-26T02:20"); sheet(a, silent=[r[x] for x in ("nurse", "backup", "manager") if r.get(x)]); v = line.test_line(a, b); assert v["state"] == "Not covered" and get(a, "promise", key)["has_it"]["person"] == r["top"]
    boss = one(a, "Administrator"); assert any(b in x["body"]["words"] for x in rows(a, "select body from record where source = 'message' and record_key like 'COVER-%%' and body->'to'->>'person' = %s", boss))
    with line.as_line(a) as c:
        now = line.now_of(c); st = line.standing(c, pid, now); w, about = line.compose(a, st, "anything-new", now) if "anything-new" in m.approved_words() else (None, None)
        if w: k, _ = line.queue(a, c, pid, "anything-new", w, dict(about, group="asks")); assert line.go(a, c, k)[0] == "hold" and not store.get(c, "conversation", k).get("sent_at")

# ---- What a patient may ask for (HH-614)

def test_a_stop_holds_what_was_already_waiting_and_the_link_keeps_the_time_only(a, used, pt):
    """'Withdraw SMS permission after enqueue. The SMS stays blocked while the authorized link retains timing only.'"""
    boss = person(a, one(a, "Compliance lead"))
    with line.as_line(a) as c: now = line.now_of(c); st = line.standing(c, pt, now); w, about = line.compose(a, st, "refill", now); k, _ = line.queue(a, c, pt, "refill", w, about)
    code, says = told(boss, f"/admin/rights/{pt}/stop", words="Quit texting me"); assert code in (302, 303), says
    with line.as_line(a) as c: sent, why = line.go(a, c, k); held = store.get(c, "conversation", k); assert sent == "drop" and not held.get("sent_at") and held["about"]["held"]["why"] == "The patient stopped the texts" and line.standing(c, pt)["state"] == "stopped"
def test_a_request_needs_somebody_to_say_how_they_know_who_asked(a, pt):
    boss = person(a, one(a, "Compliance lead")); code, _ = told(boss, "/admin/rights/ask", patient=pt, kind="record copy", words="I want a copy of my chart", who="The patient", known="I haven't checked yet"); key = boss.at.split("/")[-1]; assert code in (302, 303) and get(a, "promise", key)["due"]["limit"] == "reply-today"          # somebody starts on it today, and the page shows the last day the rule gives
    with line.as_line(a) as c: nxt = min([r["body"]["date"] for r in store.find(c, "visits", pt) if r["body"].get("status") == "scheduled" and r["body"]["date"] > "2026-05-25"], default="9")
    last = date.fromisoformat(min(nxt, "2026-05-29")); assert f"{last:%b} {last.day}" in boss.text(boss.at)
    told(boss, f"/admin/rights/{key}/answer", answer="yes", known="I haven't checked yet", words="Handed it over"); assert get(a, "promise", key)["state"] not in ("proved",)
    told(boss, f"/admin/rights/{key}/answer", answer="yes", known="I saw their ID", words="Handed them a printed copy"); engine.ensure(a); assert rows(a, "select body->>'state' s from worked_out where source = 'follow-line' and record_key = %s", key)[0]["s"] == "closed"
def test_other_jobs_cant_answer_a_rights_request(a, pt):
    p = person(a, one(a, "Biller")); r = p.post(f"/admin/rights/{pt}/stop", words="stop"); assert r.status_code in (403, 404) and not (get(a, "contact", f"contact-{pt}") or {}).get("state") == "stopped"

# ---- Handing over (HH-572, HH-596)

def test_the_phone_keeps_reaching_opening_saying_back_and_promising_apart(a, used):
    """What a clinician's phone sends back. Each fact is its own, and a tap stands in for none of the others."""
    from types import SimpleNamespace as NS
    pid, visit, dana, harriet = "MU-0001", "MU-0001-V10", "EMP-001", "EMP-040"; clock(a, "2026-05-16T08:36"); me = lambda c, i: dict(c.execute("select person_id, name, role, branch, person_id signed_in from person where person_id = %s", (i,)).fetchone()); k = NS(note=lambda *x, **y: None, names=lambda c: {})
    with db.as_person(a, dana) as c: x = field.Visit(k, c, visit, me(c, dana)); field.entry(x, dict(text="Right calf is swollen and sore, larger than the left", how="type"), "2026-05-16T08:36:00", "e-test-0001"); t = field.troubles(x); assert [(y["kind"], y["item"]) for y in t] == [("swollen leg", None)] and t[0]["doctor"]; got = field.start(x, dict(kind="swollen leg", words=t[0]["words"]), "2026-05-16T08:36:10", "s-test-0001"); assert got["new"] and not field.start(x, dict(kind="swollen leg", words=t[0]["words"]), "2026-05-16T08:36:20", "s-test-0002")["new"]; key = got["item"]; assert field.troubles(x)[0]["item"] == key
    with db.as_person(a, dana) as c: msg = follow.tell(c, me(c, dana), key, harriet, "Please hold the next therapy visit until the scan is back.")
    def tap(did, **b):
        with db.as_person(a, harriet) as c: return field.got_it(field.Folder(k, c, pid, me(c, harriet)), dict(message=msg, did=did, **b), "2026-05-16T08:52:00", "g-test-0001")
    lit = lambda: (get(a, "message", msg), {r["s"] for r in rows(a, "select body->>'stage' s from record where source = 'communication-event' and body->>'thread' = %s", msg)})
    tap("here"); b, s = lit(); assert b["delivered_at"] and not b.get("received_at") and s == {"made", "delivered"}
    tap("taken"); b, s = lit(); assert b["acknowledged_at"] and not b.get("received_at") and "received" not in s and "accepted" not in s
    tap("seen"); b, s = lit(); assert b["received_at"] and "received" in s and not s & {"understood", "accepted"}
    with pytest.raises(field.No, match="your own"): tap("back", words="hold the next therapy visit")
    tap("back", words="No stairs or walking with her until I hear the scan is clear"); tap("will", words="I'll skip Monday", by="2026-05-18T09:00"); tap("hold"); _, s = lit(); assert {"understood", "accepted"} <= s and rows(a, "select count(*) n from record where source = 'visit-hold' and body->>'message' = %s", msg)[0]["n"] == 1; clock(a, "2026-05-25T09:40")

# ---- The practice agency (HH-620 to 622)

def test_only_the_founder_opens_the_practice_agency(a):
    for who in (one(a, "Administrator"), one(a, "RN", "North"), one(a, "Director of nursing")): p = person(a, who); assert p.get("/practice").status_code in (403, 404) and p.post("/practice/company", company=phones.COMPANIES[0], down="yes").status_code in (403, 404)
    assert not rows(a, "select body from practice")[0]["body"].get("down")
def test_the_founder_breaks_a_company_and_sees_where_everything_went(a, cody, pt):
    clock(a, "2026-05-25T09:40"); t = cody.text("/practice"); assert "What came in, and where it went" in t and "nobody can turn on" in t.lower()
    code, says = told(cody, "/practice/say", patient=pt, words="Almost out of wound supplies and can therapy come Friday", who="patient"); assert code in (302, 303), says; t = cody.text("/practice"); assert "Almost out of wound supplies" in t and "Supply clerk has it" in t and "Scheduler has it" in t
def test_the_eleven_actions_cant_be_marked_approved():
    for action in sorted(m.NOT_YET): 
        with pytest.raises(m.NotApproved): m.refuse_yes(action, "Anybody")
    for what in ("patients change visits without limits", "clinical conversations by itself", "added professional authority"):
        with pytest.raises(m.NotApproved): m.refuse_yes(what)
def test_something_faith_missed_is_kept_as_not_covered(a, cody):
    code, says = told(cody, "/practice/missing", words="Nobody tells the oxygen company when a patient moves"); assert code in (302, 303) and "not covered" in says.lower() and "oxygen company when a patient moves" in cody.text("/practice")
