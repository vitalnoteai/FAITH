"""Conversations (CM02), contact permissions (CM03) and callbacks and requests (CM04).
Requirements HH-542, HH-543, HH-545, HH-546, HH-547, HH-549, HH-562, HH-571, HH-572, HH-575, HH-578, HH-580, HH-582, HH-588, HH-595, HH-597, HH-614, HH-615, HH-616, HH-621 and HH-623.
What the pages say is checked against the records themselves, read here a second way.
# parallel: 3
# last: patients write in, texts go to the practice line and work changes hands, and FAITH never takes a record back"""
import html, itertools, json, os, re, sys, threading, time
from datetime import datetime
from urllib.parse import quote, unquote
import pytest
sys.path.insert(0, os.path.dirname(__file__))
from conftest import Person
from faith import db, engine, line, messages as m, store

NOW = datetime(2026, 5, 25, 9, 40); IN, OK, ASKS = "/communications/inbox/", "/communications/permissions/", "/communications/requests"
def rows(a, sql, *v):
    with db.connect(a, "owner") as c: r = c.execute(sql, v); return r.fetchall() if r.description else None
def stood(a, source, pid=None): return {r["k"]: r["b"] for r in rows(a, "select record_key k, merged(body order by known_at, part_id) b from part where source = %s and (%s::text is null or patient_id = %s) and known_at <= (select now_at from agency_clock) and part_id not in (select part_id from set_aside) group by 1", source, pid, pid)}
def text(t): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
def told(p, u, **d): r = p.post(u, **d); assert r.status_code in (302, 303), (u, r.status_code, text(r.get_data(as_text=True))[-300:]); x = re.search(r"faith_said=([^;]*)", " ".join(r.headers.getlist("Set-Cookie"))); return unquote(x[1]).strip('"') if x else ""
def page(p, u): r = p.get(u); assert r.status_code == 200, (u, r.status_code); return r.get_data(as_text=True).split("<main", 1)[1]
def said(p, u): return text(page(p, u))
def field(t, form, name): f = re.search(r'<form(?=[^>]*method="post")[^>]*action="' + re.escape(form) + r'".*?</form>', t, re.S)[0]; return html.unescape(re.search(rf'name="{name}" value="([^"]*)"', f)[1])
def person(a, who): x = rows(a, "select login, name, role, branch from person where person_id = %s", who)[0]; p = Person(a, x["login"], a["staff_password"]); p.id, p.name, p.role, p.branch = who, x["name"], x["role"], x["branch"]; return p
def as_(a, role, branch=None, nth=0): return person(a, rows(a, "select person_id from person where role = %s and kind = 'person' and active and (%s::text is null or branch = %s) order by person_id", role, branch, branch)[nth]["person_id"])
def both(*go): out = [None] * len(go); ts = [threading.Thread(target=lambda i=i, f=f: out.__setitem__(i, f())) for i, f in enumerate(go)]; [t.start() for t in ts]; [t.join() for t in ts]; return out
def together(a, key, *go):
    """Both presses get as far as the lock on this record before either one goes on."""
    out = [None] * len(go); ts = [threading.Thread(target=lambda i=i, f=f: out.__setitem__(i, f())) for i, f in enumerate(go)]
    with line.as_line(a) as c:
        line.lock(c, key); [t.start() for t in ts]
        for _ in range(300):
            if rows(a, "select count(*) n from pg_locks where locktype = 'advisory' and not granted and database = (select oid from pg_database where datname = current_database())")[0]["n"] == len(go): break
            time.sleep(0.1)
    [t.join() for t in ts]; return out
def write_in(a, pid, words, **k): return line.take_in(a, pid, words, **k)
def jobs(a, pid): return {k: b for k, b in stood(a, "promise", pid).items()}
def of(a, pid, kind): return next(k for k, b in jobs(a, pid).items() if (b.get("problem") or {}).get("kind") == kind)
def yeses(a, pid): return [b for b in stood(a, "confirmation", pid).values() if b["what_they_agreed_to"]["said"] == "yes"]
def outgoing(a, pid): return [b for b in stood(a, "conversation", pid).values() if b["about"]["direction"] == "Out"]
def pick(k): return f"{ASKS}?pick={quote(k)}"
def pane(p, k): t = page(p, pick(k)); return t[t.index("data-come-here"):]
def seen(p, k): return field(page(p, pick(k)), f"{ASKS}/{quote(k)}/give", "seen")
def work(p, k, did, **d): return told(p, f"{ASKS}/{quote(k)}/{did}", **{"seen": seen(p, k), **d})
def state(a, k): engine.ensure(a); return rows(a, "select body->>'state' s from worked_out where source = 'follow-line' and record_key = %s", k)[0]["s"]
def draft(p, pid, words, **d): t = page(p, IN + pid); r = p.post(IN + pid, words=words, to=d.pop("to", "patient"), job=d.pop("job", ""), seen=field(t, IN + pid, "seen")); assert r.status_code == 200; return r.get_data(as_text=True).split("<main", 1)[1]
def send(p, pid, words, to="patient", job="", token=None): return p.post(f"{IN}{pid}/send", words=words, to=to, job=job, seen=token or field(page(p, IN + pid), IN + pid, "seen"))
def put(a, source, key, body, pid):
    with line.as_line(a) as c: store.put(c, source, key, body, pid, why="A test")
def helper(a, pid, may=("visits",), number="555-0177"): put(a, "contact", f"contact-{pid}-helper", dict(contact_id=f"contact-{pid}-helper", reaches="Mia Example, daughter", number=dict(number=number, kind="Mobile"), may_hear_about=list(may), state="on" if may else "not asked", came_from=dict(by="A nurse", at="2026-05-25T09:00", how="The patient said so")), pid)

@pytest.fixture(scope="module", autouse=True)
def monday(a):
    """One Monday morning, 9:40. Each test takes patients no other test has used."""
    top = rows(a, "select max(batch_id) b from batch")[0]["b"]; was = rows(a, "select now_at from agency_clock")[0]["now_at"]; rows(a, "update agency_clock set now_at = %s, chart_stopped = null", NOW); engine.ensure(a); yield
    rows(a, "update person set active = true where person_id = any(%s)", OUT); rows(a, "update practice set body = '{}'"); rows(a, "update agency_clock set now_at = %s, chart_stopped = null", was); rows(a, "delete from part where batch_id > %s", top); rows(a, "delete from outside"); rows(a, "update worked_state set version = 'none'"); engine._kept.clear()
OUT = []          # the nurse whose job ends in one test
@pytest.fixture(scope="module")
def don(a): return as_(a, "Director of nursing")
@pytest.fixture(scope="module")
def desk(a): return as_(a, "Scheduler", "North")
@pytest.fixture(scope="module")
def boss(a): return as_(a, "Patient care manager", "North")
@pytest.fixture(scope="module")
def used(): return set()
@pytest.fixture
def take(a, used):
    """The next patients nobody has touched."""
    def go(n=1, state="on", branch=None, kinds=("Mobile", "Internet phone"), nurse=False):
        engine.ensure(a); out = []
        for r in rows(a, "select record_key k, body b, branch br from worked_out where source = 'line-now' order by 1"):
            b = r["b"]; k = r["k"]
            if k in used or b["state"] != state and (state or b["state"] in ("ended", "wrong number")) or b["kind"] not in (kinds if state else ("Mobile", "Internet phone", "Landline")) or state and b["language"] != "English" or b.get("moved") or branch and r["br"] != branch: continue
            if nurse:
                with line.as_line(a) as c: w = line.nurse_of(c, k)
                if not w or w["person"] in OUT or not rows(a, "select 1 from care_team t join person p on p.person_id = t.staff_id where t.patient_id = %s and t.staff_id = %s and p.active", k, w["person"]): continue
            used.add(k); out.append(k)
            if len(out) == n: return out if n > 1 else k
        raise AssertionError(f"only {len(out)} patients left like that")
    return go

# ---- What patients say, and where it goes

def test_one_message_with_four_things_has_four_owners_and_the_dizziness_goes_first(a, don, take):
    """HH-546, HH-578, HH-595. The nurse can come, therapy needs Friday, supplies are low and the new medicine makes them dizzy."""
    pid = take(); write_in(a, pid, "Yes, the nurse can come but I need therapy moved to Friday. I'm almost out of wound supplies, and my new medicine has been making me dizzy.")
    J = sorted(jobs(a, pid).items(), key=lambda x: x[1]["due"]["by"]); assert [b["problem"]["kind"] for _, b in J][0] == "worry" and {b["has_it"]["seat"] for _, b in J} == {"Nurse", "Scheduler", "Supply clerk"}
    t = said(don, IN + pid); link = t[t.index("Linked work"):]; assert t.count("almost out of wound supplies") >= 1 and "3 open" in link
    order = [link.index(b["problem"].get("name") or b["what"]) for _, b in J]; assert order == sorted(order), "the one that can't wait isn't first"
    said_ = t[t.index("Something changed"):]; worry = J[0][1]["has_it"]["name"]; assert (f"With {worry}" if worry else "a nurse's list") in said_ and "the scheduler's list" in said_ and "the supply clerk's list" in said_
    l = said(don, ASKS + "?all=1"); assert all(f"{b['problem'].get('name') or b['what']} ·" in l for _, b in J)

def test_five_answers_to_one_question_go_five_ways(a, don, desk, take):
    """HH-549. Yes, another time, what doesn't work, a call, and something nobody asked about."""
    ends = {}
    for words, kind in (("Yes that works", None), ("Can we do Thursday instead", "another time"), ("I won't be home", "cancel"), ("Please call me", "call me"), ("My wheelchair is broken", "equipment")):
        pid = take(); vid = asked(a, desk, pid); write_in(a, pid, words); J = jobs(a, pid); t = said(don, IN + pid)
        y = yeses(a, pid); ends[words] = "yes" if y else next(iter(J.values()))["problem"]["kind"]
        if kind is None: assert y and not J and "Yes to " in t and "version" in t
        else: assert not y and [b["problem"]["kind"] for b in J.values()] == [kind] and "Nobody has it yet" in t; assert "Yes to " not in t; assert (next(iter(J)) in html.unescape(unquote(page(don, ASKS + "?all=1"))))
    assert len(set(ends.values())) == 5

def asked(a, p, pid):
    """The next visit gets a time and the question goes out."""
    engine.ensure(a); vid = rows(a, "select record_key k from worked_out where source = 'visit-yes' and patient_id = %s and body->>'status' = 'scheduled' and body->>'date' > '2026-05-25' order by body->>'date', 1 limit 1", pid)
    if not vid: day = "2026-05-27"; vid = f"{pid}-VT1"; nurse = rows(a, "select person_id i from person where role = 'RN' and active order by 1 limit 1")[0]["i"]; put(a, "visits", vid, dict(visit_id=vid, patient_id=pid, staff_id=nurse, date=day, status="scheduled", discipline="SN", role="RN", visit_type="Routine"), pid)
    else: vid = vid[0]["k"]; day = stood(a, "visits", pid)[vid]["date"]
    with line.as_line(a) as c: line.set_window(c, vid, f"{day}T10:00", f"{day}T12:00")
    with line.as_line(a) as c: key, _ = line.ask(a, c, dict(person_id=p.id, name=p.name), vid)
    with line.as_line(a) as c: assert line.go(a, c, key, p.id)[0] == "sent"
    return vid

def test_fine_counts_only_where_it_can_mean_one_thing(a, don, desk, take):
    """HH-582. The same word after five different questions."""
    v, r, t_, n = take(4); s = take(state="not asked")
    asked(a, desk, v); write_in(a, v, "fine"); assert len(yeses(a, v)) == 1 and not jobs(a, v)          # one visit, one time
    assert send(don, r, "Do you want the morning or the afternoon?").status_code == 302; write_in(a, r, "fine"); k, b = next(iter(jobs(a, r).items())); assert b["has_it"]["person"] == don.id and not stood(a, "confirmation", r)          # it can't mean one of two, so whoever asked reads it
    assert "An answer to your question" in pane(don, k) and "“fine”" in text(pane(don, k))
    with line.as_line(a) as c: st = line.standing(c, s); words_, about = line.compose(a, st, "sign-up", NOW); key, _ = line.queue(a, c, s, "sign-up", words_, about, don.id, don.name)
    with line.as_line(a) as c: line.go(a, c, key, don.id)
    write_in(a, s, "fine"); assert (stood(a, "contact", s).get(f"contact-{s}") or {}).get("state") != "on" and jobs(a, s)          # a yes to texts has to be plain
    with line.as_line(a) as c: store.put(c, "conversation", f"OUT-{t_}-T", dict(entry_id=f"OUT-{t_}-T", patient=t_, from_whom=dict(who="clinician", person=desk.id, name=desk.name), words="Which works? A Tue, B Thu", about=dict(kind="times", asks=True, direction="Out", way="text", times=["Tue", "Thu"], times_key="none", seq=line.seq(c, t_)), sent_at="2026-05-25T09:30", reached_phone_at="2026-05-25T09:30"), t_, why="A test")
    write_in(a, t_, "fine"); assert not yeses(a, t_) and [b["has_it"]["seat"] for b in jobs(a, t_).values()] == ["Patient care manager"]          # there were two times to pick from
    write_in(a, n, "fine"); assert not stood(a, "confirmation", n)          # nobody asked anything
    for pid in (r, n): assert "Yes to " not in said(don, IN + pid)

def test_every_kind_of_thing_anybody_asks_ends_with_a_person_or_a_desk(a, don, take):
    """HH-546, HH-547, HH-580. One of each kind, three nobody listed, and a few written the way people really write."""
    say = ["Can we do Thursday instead", "I need a refill", "should I still take my water pill", "almost out of gauze", "my wheelchair is broken", "my ankles are swollen up more than yesterday", "I don't want the nurse to come anymore", "I want a different aide", "I was charged twice", "I want to complain, the aide was rude", "call me", "when is my visit", "is this really the agency", "I have a dr appointment at the clinic on Friday", "I'm staying with my son now", "can u move it 2 thurs pls", "need mor gauze",
        "the neighbor's dog keeps getting in the yard", "do you know anybody who fixes porches", "¿a qué hora viene la enfermera?"]
    got = {}
    for w in say: pid = take(); write_in(a, pid, w); got[w] = (pid, jobs(a, pid))
    t = page(don, ASKS + "?all=1"); lost = [w for w, (pid, J) in got.items() if not J]; assert not lost, lost
    for w, (pid, J) in got.items():
        for k, b in J.items(): assert b["has_it"]["person"] or b["has_it"]["seat"], w; assert b["due"]["by"] and quote(k) in t, w
    p = said(don, pick(next(iter(got[say[17]][1])))); assert "On the patient care manager" in p or "Route to" in p and "patient care manager" in p.lower()

def test_a_complaint_is_held_back_from_the_nurse_it_may_be_about(a, don, take):
    """HH-562. She sees the conversation and not the complaint. The manager sees both."""
    pid = take(nurse=True); words = "I want to complain about my nurse, she was rude to my wife"; write_in(a, pid, words); k = of(a, pid, "complaint")
    with line.as_line(a) as c: nurse = person(a, line.nurse_of(c, pid)["person"])
    assert "rude" not in page(nurse, IN + pid) and "Held back from you" in page(nurse, IN + pid); write_in(a, pid, "almost out of gauze")
    t = page(nurse, IN + pid); assert "rude" not in t and "A complaint" not in t and "held back from you" in t and "almost out of gauze" in t and re.search(r"Ask [A-Z]\w+ [A-Z]\w+ if you need to know", text(t))
    assert "rude" not in page(nurse, ASKS + "?all=1") and "complaint" not in page(nurse, pick(k)).lower(); assert nurse.post(f"{ASKS}/{quote(k)}/take", seen="").status_code == 404
    t = said(don, IN + pid); assert words in t and "A complaint" in t; assert words in text(pane(don, k))

def test_nobody_on_the_care_can_find_a_complaint_anywhere(a, don, desk, take):
    """HH-562. The database holds it back, so it isn't on the nurse's phone, in the chart's lists, among the things being followed or in any table. Everybody can still see that something is, and who to ask."""
    pid = take(nurse=True); q = f"I'm almost out of gauze. That nurse was Zebrarude{pid[3:]} to my wife and I want to make a complaint"; word = f"Zebrarude{pid[3:]}"; write_in(a, pid, q); engine.ensure(a); k = of(a, pid, "complaint")
    with line.as_line(a) as c: nurse = person(a, line.nurse_of(c, pid)["person"])
    look = [IN + pid, IN, ASKS + "?all=1", pick(k), "/workflows/runs", "/notifications", "/operations/tasks", f"/patients/{pid}", f"/patients/{pid}/needs", "/", "/clinical/day", "/field/api/pack", f"/field/api/chart/{pid}"] + [f"/patients/{pid}?tab=records&show={s}" for s in ("conversation", "promise", "follow-line", "communication-event")]
    for p in (nurse, desk):
        for u in look: assert word not in p.get(u).get_data(as_text=True), (p.name, u)
        assert p.get(f"/workflows/runs/{quote(k)}").status_code in (403, 404)
        with db.as_person(a, p.id) as c:
            for t in ("part", "record", "worked_out"): assert not c.execute(f"select 1 from {t} where body::text ilike %s", (f"%{word}%",)).fetchall(), (p.name, t)
    t = said(nurse, IN + pid); assert "held back from you" in t and "Held back from you" in t; assert word in said(don, IN + pid) and word in said(don, f"/workflows/runs/{quote(k)}")
    assert any((b.get("problem") or {}).get("kind") == "supplies" or "gauze" in str((b.get("came_from") or {}).get("words")) for b in jobs(a, pid).values()) and not rows(a, "select 1 from log where detail::text ilike %s", f"%{word}%")          # the gauze still went where gauze goes

def test_two_people_who_see_different_parts_of_a_line_can_each_call(a, don, take):
    """A nurse who isn't shown a complaint counts one message fewer than her manager. Their two calls still have two numbers, so both phones ring."""
    pid = take(nurse=True); write_in(a, pid, "I want to complain about my nurse, she was rude")
    with line.as_line(a) as c: nurse = person(a, line.nurse_of(c, pid)["person"])
    for p in (don, nurse): told(p, f"{IN}{pid}/call", n=field(page(p, IN + pid), f"{IN}{pid}/call", "n"))
    calls = [x for x in outgoing(a, pid) if x["about"]["way"] == "voice"]; assert len(calls) == 2 and {x["from_whom"]["person"] for x in calls} == {don.id, nurse.id}

# ---- Writing back

def test_a_reply_is_read_over_goes_once_and_shows_the_agencys_number(a, don, take):
    """HH-545. Two presses at once send one text, and nobody's own number shows anywhere."""
    pid = take(nurse=True); write_in(a, pid, "Will the therapist be here then too?"); k = next(iter(jobs(a, pid))); words = "The therapist comes on a different day. We'll write to you with the time."
    t = draft(don, pid, words, job=k); assert "Send it" in t and "from 555-0142" in t and "1 text" in text(t) or "2 texts" in text(t); assert not outgoing(a, pid), "checking it sent it"
    token = field(t, f"{IN}{pid}/send", "seen"); other = person(a, don.id); r = both(lambda: send(don, pid, words, job=k, token=token), lambda: send(other, pid, words, job=k, token=token)); assert sorted(x.status_code for x in r) == [302, 302]; assert send(don, pid, words, job=k, token=token).status_code == 302          # and again a minute later, from a page nobody closed
    l = outgoing(a, pid); assert len(l) == 1 and l[0]["words"] == words and l[0]["sent_at"] and l[0]["reached_phone_at"] and rows(a, "select count(*) n from outside where key = %s", l[0]["about"]["key"])[0]["n"] == 1
    assert state(a, k) == "closed"; assert k not in unquote(page(don, ASKS + "?all=1"))
    mine = {r["n"] for r in rows(a, "select body->>'phone' n from record where source = 'staff'") if r["n"]} - {line.PHONE}
    with line.as_line(a) as c: nurse = person(a, line.nurse_of(c, pid)["person"])
    assert told(nurse, f"{IN}{pid}/call", n=field(page(nurse, IN + pid), f"{IN}{pid}/call", "n")).endswith("picked up.")
    call = [b for b in outgoing(a, pid) if b["about"]["way"] == "voice"]; assert len(call) == 1 and call[0]["about"]["shows"] == line.PHONE
    pages = [page(don, u) for u in (IN + pid + "?all=1", OK + pid, pick(k))] + [page(nurse, IN + pid)]; assert not [n for n in mine for x in pages if n in x]; assert not [n for n in mine if n in json.dumps(l + call)]

@pytest.mark.parametrize("words,ok", [("Your blood sugar result was 260.", None), ("The nurse is coming between 10 and 12.", True), ("This is about your heart failure.", None), ("The door code is 4417.", None), ("We heard your husband passed away.", None),
    ("Call me on my cell, 555-0199.", None), ("Help is on the way.", None), ("That will be $40.", None), ("Take 10 units with breakfast.", None)])
def test_each_thing_goes_its_own_way(a, don, take, words, ok):
    """HH-615. A lab result, a visit time, a diagnosis, a door code and a death, and three more nobody should text."""
    pid = take(); t = text(draft(don, pid, words)); assert ("Send it" in t) == bool(ok), t[-600:]
    if ok: return
    assert words in t and ("call" in t.lower()); r = send(don, pid, words); assert r.status_code == 200 and "Send it" not in text(r.get_data(as_text=True)) and not outgoing(a, pid), "going around the check sent it"

def test_a_medicine_from_their_own_list_never_goes_in_a_text(a, don, take):
    """HH-615. The words are checked against this patient's own medicines."""
    pid = take(); w = "Did you get the Zorvexa?"; assert "Send it" in text(draft(don, pid, w)); put(a, "medicines", f"M-{pid}-T", dict(patient_id=pid, medicine="Zorvexa 5 mg", started="2026-05-01"), pid)          # a name no list has
    t = text(draft(don, pid, w)); assert "Send it" not in t and "can't carry" in t

def test_a_helper_hears_about_visits_and_nothing_else(a, don, take):
    """HH-562, HH-614. The patient said visits. Care and money go to the patient."""
    pid, bare = take(2); helper(a, pid); write_in(a, pid, "Will the therapist be here then too?", helper=True); t = said(don, IN + pid); assert "Mia Example Helper" in t and "Visits only" in t and "0177" in t
    for w in ("Her wound looks worse to us.", "Her supplies are ordered."): assert "nothing else" in text(draft(don, pid, w, to="helper")), w
    assert "Send it" in text(draft(don, pid, "The nurse comes Tuesday morning.", to="helper")); assert send(don, pid, "The nurse comes Tuesday morning.", to="helper").status_code == 302
    b = outgoing(a, pid)[0]; assert b["about"]["to"] == "helper" and b["reached_phone_at"]
    helper(a, bare, may=()); assert 'value="helper"' not in page(don, IN + bare); r = send(don, bare, "The nurse comes Tuesday morning.", to="helper"); assert r.status_code == 200 and "can't get this" in text(r.get_data(as_text=True)) and not outgoing(a, bare)

def test_a_helpers_text_goes_to_the_helpers_phone_when_the_patient_has_a_landline(a, don, take):
    """HH-595. What the phone company knows about the patient's line says nothing about the helper's."""
    pid = take(kinds=("Landline",)); helper(a, pid); t = draft(don, pid, "The nurse comes Tuesday morning."); assert "landline" in text(t) and "Send it" not in text(t)
    assert send(don, pid, "The nurse comes Tuesday morning.", to="helper").status_code == 302; assert outgoing(a, pid)[0]["reached_phone_at"]

def test_something_that_came_in_while_somebody_wrote_is_read_first(a, don, take):
    """HH-595. The words are still in the box, and nothing went."""
    pid = take(); write_in(a, pid, "Will the therapist be here then too?"); t = draft(don, pid, "Yes, at the same time."); token = field(t, f"{IN}{pid}/send", "seen"); write_in(a, pid, "never mind, I asked her")
    r = send(don, pid, "Yes, at the same time.", token=token); t = r.get_data(as_text=True); assert r.status_code == 200 and "wrote while this page was open" in t and "Yes, at the same time." in t and not outgoing(a, pid)

def test_a_doctors_text_is_a_message_and_a_question_and_never_an_order(a, don, take):
    """HH-616. Double the water pill."""
    pid = take(nurse=True); before = stood(a, "orders", pid); meds = stood(a, "medicines", pid); w = "Double the water pill starting tonight"; u = f"{IN}{pid}/doctor"; r = both(*[lambda: told(don, u, words=w, how="Text", who="")] * 2); assert sorted("already here" in x for x in r) == [False, True], r
    k = of(a, pid, "doctor wrote"); b = jobs(a, pid)[k]; assert b["has_it"]["seat"] == "Nurse" and len(jobs(a, pid)) == 1 and b["due"]["limit"] == "reply-now"
    assert stood(a, "orders", pid) == before and stood(a, "medicines", pid) == meds; t = said(don, IN + pid); assert w in t and "A message, not an order" in t; assert w not in page(don, f"/patients/{pid}")
    assert "no order on file since" in work(don, k, "settle", how="order") and state(a, k) != "closed"
    put(a, "orders", f"O-{pid}-T", dict(order_id=f"O-{pid}-T", patient_id=pid, text="Read back with the office", taken_at="2026-05-25T09:40", status="Waiting for a signature"), pid); assert work(don, k, "settle", how="order").startswith("Closed") and state(a, k) == "closed"

def test_a_call_keeps_who_and_when_and_never_what_was_said(a, don, take):
    """HH-545, HH-623. One call for two presses, and no box anywhere asks what was said."""
    pid, off, wrong = take(3); write_in(a, pid, "please call me"); k = next(iter(jobs(a, pid))); s, other = seen(don, k), person(a, don.id); r = both(lambda: told(don, f"{ASKS}/{quote(k)}/call", seen=s, n=0), lambda: told(other, f"{ASKS}/{quote(k)}/call", seen=s, n=0)); assert sum("picked up" in x for x in r) == 1 and sum("Somebody called" in x for x in r) == 1, r
    l = outgoing(a, pid); assert len(l) == 1 and l[0]["words"] is None and l[0]["about"]["job"] == k; assert not re.search(r"what (was|did they) sa(id|y)|transcript|recording", page(don, IN + pid) + page(don, pick(k)), re.I)
    assert state(a, k) != "closed", "a call isn't the end of it"; assert work(don, k, "settle", how="done").startswith("Closed") and state(a, k) == "closed"
    rows(a, "update practice set body = %s::jsonb", json.dumps(dict(off=[off]))); write_in(a, off, "please call me"); k = next(iter(jobs(a, off))); assert work(don, k, "call", n=0).startswith("Nobody picked up"); rows(a, "update practice set body = '{}'")
    assert "Nothing on file shows it yet" in work(don, k, "settle", how="done") and "Ask them first" in work(don, k, "settle", how="none") and state(a, k) != "closed"
    write_in(a, wrong, "who is this, wrong number"); k = next(iter(jobs(a, wrong))); assert "Nobody should call this number" in work(don, k, "call", n=0) and not [b for b in outgoing(a, wrong) if b["about"]["way"] == "voice"]

# ---- What each number is allowed

def test_thirty_registrations_show_whats_known_what_isnt_and_who_finds_out(a, don):
    """HH-542. Eight things for each patient, and a name on every gap."""
    engine.ensure(a); l = rows(a, "select record_key k, body b from worked_out where source = 'line-now' and body->>'state' <> 'ended' order by md5(record_key) limit 30"); gaps = 0
    for r in l:
        t = page(don, OK + r["k"]); tr = [text(x) for x in re.findall(r"<tr.*?</tr>", t[t.index("What has to be known"):t.index("</table>", t.index("What has to be known"))], re.S)][1:]; assert len(tr) == 8
        for x, row in zip(r["b"]["eight"], tr): assert x["name"] in row and ("Settled" in row if x["good"] else re.search(r"Not settled (For [A-Z]|[A-Z].* has it)", row)), (r["k"], row); gaps += not x["good"]
        assert r["b"]["number"] is None or r["b"]["number"] not in text(t).replace(line.PHONE, ""), "the whole number shows"
    assert gaps > 30

def test_whats_missing_goes_to_somebody_by_name_once(a, desk, take):
    """HH-542. Everything nobody has settled gets one owner and a time."""
    pid = take(branch="North"); u = f"{OK}{pid}/find-out"; r = both(lambda: told(desk, u), lambda: told(person(a, desk.id), u)); J = [b for b in jobs(a, pid).values() if b["problem"]["kind"] == "contact page"]; bad = {x["who"] for x in rows(a, "select body b from worked_out where source = 'line-now' and record_key = %s", pid)[0]["b"]["eight"] if not x["good"]}
    assert len(J) == len(bad) > 0 and all(b["due"]["by"] for b in J) and "Somebody already has all of it." in r; t = said(desk, OK + pid); assert "Not settled For" not in t and all(f"{b['has_it']['name']} has it" in t for b in J if b["has_it"]["name"])

def test_signing_up_is_one_text_and_one_word(a, desk, take):
    """HH-543. No app, no account, no password and no link. Nobody is asked twice."""
    pid, quiet = take(2, state="not asked", branch="North"); t = page(desk, OK + pid); assert "Nobody has approved these words yet" in text(t) and "Send it" in text(t); r = both(lambda: told(desk, f"{OK}{pid}/invite"), lambda: told(person(a, desk.id), f"{OK}{pid}/invite")); assert sum(x.startswith("Asked once") for x in r) == 1, r
    l = outgoing(a, pid); assert len(l) == 1 and l[0]["reached_phone_at"] and re.search(r"\bYES\b", l[0]["words"]) and re.search(r"\bSTOP\b", l[0]["words"]) and not re.search(r"http|www|\.com|app\b|download|account|password|register", l[0]["words"], re.I) and len(l[0]["words"]) <= 160
    assert "Asked" in said(desk, OK + pid); assert "Already asked" in told(desk, f"{OK}{pid}/invite")
    write_in(a, pid, "YES"); t = said(desk, OK + pid); assert "Yes to texts" in t and "“YES”" in t and stood(a, "contact", pid)[f"contact-{pid}"]["state"] == "on"; assert "already said yes" in told(desk, f"{OK}{pid}/invite"); assert len(outgoing(a, pid)) == 1
    assert not outgoing(a, quiet)

def test_a_stop_in_any_words_holds_and_only_the_patient_ends_it(a, desk, take):
    """HH-543, HH-614. Two stops, a wrong number and a landline. Nothing on the page turns texts back on."""
    x, y, z = take(3, branch="North"); land = take(state="not asked", kinds=("Landline",), branch="North"); write_in(a, x, "please quit texting me"); write_in(a, y, "STOP"); write_in(a, z, "you have the wrong person")
    for pid, words, why in ((x, "please quit texting me", "Only they can"), (y, "STOP", "Only they can"), (z, "you have the wrong person", None), (land, None, "landline")):
        t = page(desk, OK + pid); s = text(t); assert words is None or f"“{words}”" in s, pid; assert re.search(r'<button[^>]*disabled[^>]*>Send it', t) or not re.search(r">Send it<", t), pid; assert why is None or why in s
        n = len(outgoing(a, pid)); before = (stood(a, "contact", pid).get(f"contact-{pid}") or {}).get("state"); assert not told(desk, f"{OK}{pid}/invite").startswith("Asked once"); assert len(outgoing(a, pid)) == n and (stood(a, "contact", pid).get(f"contact-{pid}") or {}).get("state") == before != "on"
        forms = re.findall(r'action="([^"]+)"', t); assert not [f for f in forms if re.search(r"turn|resume|on$|start", f)]
    assert "Nothing goes to it" in said(desk, OK + z) and "This number may be somebody else's" in said(desk, OK + z); assert "can't go by text" in text(draft(desk, x, "The nurse is coming Tuesday.")) and send(desk, x, "The nurse is coming Tuesday.").status_code == 200

def test_the_eleven_texting_actions_show_as_not_approved_and_nothing_approves_them(a, desk, take):
    """HH-621. The page says so, and there's no button that changes it."""
    t = page(desk, OK + take(branch="North")); box = t[t.index('id="never"'):] if 'id="never"' in t else ""; box = box[:box.index("</dialog>")]; kinds = [r for r in m.approved_words().values() if r["action"]]
    assert box and {r["action"] for r in kinds} <= {f"ACT-{n}" for n in range(61, 72)} | {r["action"] for r in kinds if r["action"] not in {f"ACT-{n}" for n in range(61, 72)}}; assert all(html.escape(r["words"])[:25] in box or r["words"][:25] in html.unescape(box) for r in kinds if r["action"].startswith("ACT-6")); assert "<form" not in box and ">Yes<" not in box and box.count(">No<") >= 7
    assert 'data-open="never"' in t
    for n in range(61, 72):
        with pytest.raises(m.NotApproved): m.refuse_yes(f"ACT-{n}", "Somebody")

# ---- Who has what

def test_the_four_counts_are_the_records_own(a, don, take):
    """HH-595. Counted again here from the records."""
    for w in ("almost out of gauze", "I need a refill", "call me"): write_in(a, take(), w)
    engine.ensure(a); W = {r["k"]: r["b"] for r in rows(a, "select record_key k, body b from worked_out where source = 'follow-line'")}; here = {r["i"] for r in rows(a, "select person_id i from person where active")}; J = stood(a, "promise"); over = {k for k, b in J.items() if W.get(k, {}).get("state") == "closed" or b["state"] in ("proved", "let go")}; wait = {k for k in J if W.get(k, {}).get("state") == "waiting"} - over; left = {k: b for k, b in J.items() if k not in over | wait}
    has = {k for k, b in left.items() if b["has_it"].get("person") in here}; ext = [b for b in stood(a, "outside-request").values() if not b.get("answered_at") and not b.get("closed_by")]; boss_ = as_(a, "Administrator"); n = [int(x) for x in re.findall(r"(?:Unassigned|In progress|Waiting externally|Settled today) (\d+) ", said(boss_, ASKS))][:4]; done = [k for k in over if ((W.get(k, {}).get("ending") or {}).get("resolved") or {}).get("at", "")[:10] == "2026-05-25"]
    assert n == [len(left) - len(has), len(has), len(wait) + len(ext), len(done)]; assert len(left) - len(has) >= 3

def test_two_people_taking_one_thing_leaves_one_name_on_it(a, boss, take):
    """HH-572. The second one is told who has it."""
    pid = take(branch="North"); write_in(a, pid, "please call me"); k = next(iter(jobs(a, pid))); two = as_(a, "Patient care manager", "North", 1); s = seen(boss, k); r = both(lambda: told(boss, f"{ASKS}/{quote(k)}/take", seen=s), lambda: told(two, f"{ASKS}/{quote(k)}/take", seen=s))
    assert sum(x.startswith("You have it") for x in r) == 1 and sum("changed while this page was open" in x for x in r) == 1, r; b = jobs(a, pid)[k]; assert b["has_it"]["name"] in (boss.name, two.name) and len(b["handed_over"]) == 1 and b["state"] == "accepted"
    assert b["has_it"]["name"] in next(x for x in r if "changed" in x) and f"{b['has_it']['name']}, who said yes" in text(pane(boss, k)); assert state(a, k) != "closed"

def test_a_nurses_work_only_goes_to_a_nurse_and_carries_its_story(a, boss, desk, take):
    """HH-571, HH-572. Given, taken and called about, with every word and every hand still on it."""
    pid = take(branch="North", nurse=True); words = "my lab results never came back, should I still take my blood thinner"; write_in(a, pid, words); k = next(k for k, b in jobs(a, pid).items() if b["has_it"]["seat"] == "Nurse")
    t = pane(desk, k); assert "A nurse has to take this one." in t; assert "A nurse has to take" in work(desk, k, "take") and "A nurse has to close" in work(desk, k, "settle", how="done"); assert "Pick somebody" in work(boss, k, "give", to=desk.id, why="Because")
    with line.as_line(a) as c: nurse = person(a, line.nurse_of(c, pid)["person"])
    if jobs(a, pid)[k]["has_it"]["person"] == nurse.id: assert work(boss, k, "take").startswith("You have it")
    s = seen(boss, k); assert "has been asked" in work(boss, k, "give", to=nurse.id, why="You know her best", cost="She may miss a dose tonight"); assert "changed while" in told(boss, f"{ASKS}/{quote(k)}/take", seen=s)
    b = jobs(a, pid)[k]; assert b["has_it"]["person"] == nurse.id and b["has_it"]["at"] is None and b["came_from"]["words"] == words and b["what_waiting_costs"] == "She may miss a dose tonight"; note = [x for x in stood(a, "message", pid).values() if x["to"]["person"] == nurse.id]; assert len(note) == 1 and words in note[0]["words"]
    assert "asked and not taken yet" in text(pane(boss, k)); assert work(nurse, k, "take").startswith("You have it"); assert "picked up" in work(nurse, k, "call", n=0); assert work(nurse, k, "settle", how="done").startswith("Closed"); t = text(pane(boss, k)); assert "You know her best".lower() in t.lower() and words in t and f"{nurse.name} called, and they picked up" in t and "It's over" in t
    assert "Over." in said(boss, IN + pid)

def test_supplies_settle_in_the_record_and_nobody_says_so(a, don, take):
    """HH-597. The supplier's own record shows it came. It leaves the list, and nobody pressed anything."""
    pid = take(); write_in(a, pid, "almost out of gauze"); k = of(a, pid, "supplies"); assert "picked up" in work(don, k, "call", n=0); assert "The record closes this one" in work(don, k, "settle", how="done") and state(a, k) != "closed" and "closes by itself" in pane(don, k)
    put(a, "supplies", f"S-{pid}-T", dict(patient_id=pid, item="Gauze", supplier="Marlow Home Supply (made up)", ordered="2026-05-25", arrived=None), pid); assert state(a, k) == "waiting"; assert "Gauze" in text(pane(don, k))
    put(a, "supplies", f"S-{pid}-T", dict(arrived="2026-05-25"), pid); assert quote(k) not in page(don, ASKS + "?all=1") and state(a, k) == "closed"; assert quote(k) in page(don, ASKS + "?show=today&all=1") and "Gauze arrived" in text(pane(don, k))

def test_when_a_nurse_leaves_everything_she_had_goes_to_one_name(a, boss, take):
    """HH-572. Her job ends at noon. Nothing is lost, and no patient has to start over."""
    l = take(3, branch="North", nurse=True); K = []
    with line.as_line(a) as c: nurse = person(a, line.nurse_of(c, l[0])["person"])
    for pid, w in zip(l, ("I need a refill", "should I still take my water pill", "please call me")): write_in(a, pid, w); k = next(iter(jobs(a, pid))); K.append((pid, k, w)); line_hand(a, k, nurse)
    rows(a, "update person set active = false where person_id = %s", nurse.id); OUT.append(nurse.id); t = said(boss, ASKS + "?all=1"); assert f"{nurse.name} (left)" in t and all(k in unquote(page(boss, ASKS + "?show=unassigned&all=1")) for _, k, _ in K); assert "left. Give it to somebody" in text(pane(boss, K[0][1]))
    desk_, new = as_(a, "Scheduler", "North"), as_(a, "Patient care manager", "North", 1); r = told(boss, ASKS + "/move", who=nurse.id, to=desk_.id, why="She left"); assert "needs a nurse" in r or "need a nurse" in r; assert {jobs(a, p)[k]["has_it"]["person"] for p, k, _ in K[:2]} == {nurse.id}, "a nurse's work went to the scheduler"
    r = together(a, min(k for p, k, _ in K if jobs(a, p)[k]["has_it"]["person"] == nurse.id), lambda: told(boss, ASKS + "/move", who=nurse.id, to=new.id, why="She left"), lambda: told(person(a, boss.id), ASKS + "/move", who=nurse.id, to=new.id, why="She left")); assert sum("moved to" in x for x in r) == 1, r
    for pid, k, w in K: b = jobs(a, pid)[k]; assert b["has_it"]["person"] in (new.id, desk_.id) and b["came_from"]["words"] == w and b["handed_over"][-1]["was"]["name"] == nurse.name and not [x for x in outgoing(a, pid) if x["about"]["way"] == "text" and x["about"]["kind"] == "reply"]
    assert nurse.name + " (left)" not in said(boss, ASKS); assert nurse.get(ASKS).status_code in (302, 401, 403)
def line_hand(a, k, p):
    with line.as_line(a) as c: line.hand_job(c, k, p.id, p.name, "Her patient")

def test_twelve_offices_and_the_four_that_never_answered(a, boss, take):
    """HH-575. Which four, what each was sent, and which one matters first and why."""
    l = take(12, state=None, branch="North"); quiet = {2: "2026-05-28", 5: "2026-05-26", 7: "2026-05-29", 11: "2026-05-30"}
    for n, pid in enumerate(l): put(a, "outside-request", f"{pid}:sign:T", dict(what="The signed plan of care", about=f"Plan {n}", asked_of=dict(office_name=f"Office {n} (made up)"), ways_tried=[dict(way="Fax", to="555-0190", at="2026-05-20T10:00", proof="It went through")], still_owed="A signature", clock=dict(latest_useful=quiet.get(n, "2026-05-28")), next_try=dict(at="2026-05-25T14:00", way="Phone"), waiting_costs=f"Reason {n}", sent_at="2026-05-20T10:00", patient=pid, **({} if n in quiet else dict(answered_at="2026-05-22T09:00"))), pid)
    t = page(boss, ASKS + "?show=waiting&all=1"); assert {int(x) for x in re.findall(r"Office (\d+) \(made up\)", t)} == set(quiet); s = text(t); first = s[s.index("Which one matters first"):]; assert "Office 5 (made up). Reason 5. Needed by May 26" in first
    for n in quiet: p = text(page(boss, f"{ASKS}?show=waiting&pick={quote(l[n] + ':sign:T')}")); p = p[p.rindex("Waiting on another office"):]; assert f"Plan {n}" in p and f"Reason {n}" in p and "A signature" in p and re.search(r"Fax to ••• 0190, May 20", p) and "2:00 PM" in p and "555-0190" not in p
    assert "The signed plan of care" not in page(as_(a, "Scheduler", "North"), ASKS + "?show=waiting&all=1"), "a scheduler doesn't read what other offices were asked"

def test_twelve_orders_of_nobody_answering_each_leave_somebody_in_time(a, boss, take):
    """HH-588. Whoever has already been tried isn't named again while somebody else is left, and the time given still leaves room."""
    pid = take(state=None, branch="North"); write_in(a, pid, "my ankles are swollen up more than yesterday"); k = next(k for k, b in jobs(a, pid).items() if b["has_it"]["seat"] == "Nurse"); due = datetime.fromisoformat(jobs(a, pid)[k]["due"]["by"])
    with line.as_line(a) as c: r = line.covered(c, "North", NOW)["route"]
    every = list(dict.fromkeys(x for x in (r.get(s) for s in ("nurse", "backup", "manager", "top")) if x)); names = {x: rows(a, "select name from person where person_id = %s", x)[0]["name"] for x in every}; orders = list(itertools.islice(itertools.chain.from_iterable(itertools.permutations(every, n) for n in range(1, len(every) + 1)), 12)); assert len(every) > 1
    for o in orders:
        put(a, "promise", k, dict(has_it=dict(seat="Nurse", person=o[-1], name=names[o[-1]], at=None), handed_over=[dict(was=dict(seat="Nurse", person=x, name=names[x]), to=names[y], why="No answer", at="2026-05-25T09:40") for x, y in zip(o, o[1:])]), pid); t = html.unescape(re.search(r"If nobody answers.*?</div>\s*</div>|If nobody answers.*?<h", pane(boss, k), re.S)[0]); f = text(t); rest = [names[x] for x in every if x not in o]
        assert any(n in f for n in (rest or names.values())) and (not rest or not any(names[x] in f for x in o)), (o, f); by = re.search(r"by (\d+:?\d* [AP]M)", f); assert "now" in f or by and datetime.strptime(by[1], "%I:%M %p" if ":" in by[1] else "%I %p").time() <= due.time(), f

# ---- Who may open what

def test_who_may_read_and_who_may_only_read(a, take):
    """HH-614. The database decides. Somebody who may only read has nothing to press."""
    pid = take(state=None, branch="North"); write_in(a, pid, "please call me"); k = next(iter(jobs(a, pid))); q = as_(a, "Quality lead"); t = page(q, IN + pid); assert "please call me" in t and "/send" not in t and "Check recipient" not in t and "Call now" not in t; assert q.post(f"{IN}{pid}/send", words="Hello", to="patient", seen="1").status_code == 403 and q.post(f"{IN}{pid}/call", n="1").status_code == 403 and not outgoing(a, pid)
    clerk = as_(a, "Biller"); assert clerk.get(IN + pid).status_code == 403 and clerk.get(OK + pid).status_code == 200 and "disabled" in page(clerk, OK + pid) and clerk.post(f"{OK}{pid}/invite").status_code == 403; assert q.post(f"{OK}{pid}/find-out").status_code == 403 and "Your job can" in page(q, OK + pid)
    for role in ("AIDE", "Human resources lead"): assert as_(a, role).get(IN + pid).status_code == 403, role
    far = as_(a, "Scheduler", "South"); assert far.get(IN + pid).status_code in (403, 404) and far.get(OK + pid).status_code in (403, 404) and quote(k) not in page(far, ASKS + "?all=1") and far.post(f"{ASKS}/{quote(k)}/take", seen="").status_code in (403, 404); assert jobs(a, pid)[k]["has_it"]["person"] is None

def test_no_link_on_the_supply_clerks_pages_leads_nowhere(a):
    """A supply clerk sees the lines that are theirs. The page where somebody decides about a late one belongs to jobs that read the whole list. Three pages of each kind are opened."""
    clerk = as_(a, "Supply clerk"); seen, kinds, go = set(), {}, ["/", "/operations/tasks", "/notifications"]; kind = lambda u: re.sub(r"(?:MU|EMP|DOC|OFF)-[\w-]+|promise-[^/?]+|\d+", "#", unquote(u)).split("?")[0]
    while go:
        u = go.pop(0)
        if u in seen or kinds.get(kind(u), 0) >= 3: continue
        seen.add(u); kinds[kind(u)] = kinds.get(kind(u), 0) + 1; r = clerk.get(u); assert r.status_code in (200, 302, 303), (u, r.status_code)
        go += [html.unescape(x) for x in re.findall(r'href="(/[^"#]*)"', r.get_data(as_text=True)) if "/static" not in x and "sign-out" not in x]
    assert len(kinds) > 10 and any("needs" in u for u in kinds), sorted(kinds)

def test_inbox_search_keeps_messages_unread_until_a_conversation_is_chosen(a, don, take):
    pid = take(state=None, branch="North")
    entry, _ = write_in(a, pid, "please call me")
    def acknowledged():
        return any(b["thread"] == entry and b["stage"] == "acknowledged" for b in stood(a, "communication-event", pid).values())
    url = IN[:-1] + "?q=" + pid + "&show=open"
    assert not acknowledged()
    assert "Open conversation" in page(don, IN[:-1])
    listing = html.unescape(page(don, url))
    assert "Needs follow-up" in listing and "please call me" not in listing
    assert "No conversations match" in said(don, IN[:-1] + "?q=missing-patient")
    assert IN + pid not in page(as_(a, "Scheduler", "South"), url)
    assert as_(a, "Biller").get(IN[:-1]).status_code == 403
    assert not acknowledged()
    thread = re.search(r'href="(' + re.escape(IN + pid) + r'\?[^"]+)"', listing)[1]
    opened = html.unescape(page(don, thread))
    assert "please call me" in opened and "Back to inbox" in opened and f'href="{url}"' in opened
    assert acknowledged()
    work(don, next(iter(jobs(a, pid))), "take")
    assert IN + pid in page(don, IN[:-1] + "?q=" + pid + "&show=mine")

def test_inbox_keeps_an_open_emergency_visible_after_a_later_message(a, don, take):
    pid = take(state=None)
    entry, _ = write_in(a, pid, "cheast feels tight cant breth")
    write_in(a, pid, "please call me")
    listing = page(don, IN[:-1] + "?q=" + pid + "&show=urgent")
    assert "Possible emergency" in listing and f'/emergencies/EMG-{entry}' in listing
    assert not any(b["thread"] == entry and b["stage"] == "acknowledged" for b in stood(a, "communication-event", pid).values())
