"""Visit confirmations (CM01), one visit that has to change (CM05) and the delivery queue (CM07).
Requirements HH-219, HH-545, HH-548, HH-550 to HH-555, HH-557, HH-558, HH-560, HH-561, HH-564, HH-605, HH-609, HH-612, HH-613 and HH-623.
What the pages say is checked against the records themselves, read here a second way.
# parallel: 3
# last: visits move, texts go to the practice line and answers are written down, and FAITH never takes a record back"""
import html, json, os, re, sys, threading
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from urllib.parse import unquote
import pytest
sys.path.insert(0, os.path.dirname(__file__))
from conftest import Person
from faith import db, engine, line, messages as m, store

NOW = datetime(2026, 5, 25, 9, 40); TODAY = "2026-05-25"; LIST = "/communications/visits"; OUTBOX = "/communications/delivery"
def rows(a, sql, *v):
    with db.connect(a, "owner") as c: r = c.execute(sql, v); return r.fetchall() if r.description else None
def stood(a, source, pid=None): return {r["k"]: r["b"] for r in rows(a, "select record_key k, merged(body order by known_at, part_id) b from part where source = %s and (%s::text is null or patient_id = %s) and known_at <= (select now_at from agency_clock) and part_id not in (select part_id from set_aside) group by 1", source, pid, pid)}
def every(a): engine.ensure(a); return {r["k"]: dict(r["b"], branch=r["br"]) for r in rows(a, "select record_key k, branch br, body b from worked_out where source = 'visit-yes'")}
def look(a, vid): engine.ensure(a); return rows(a, "select body b from worked_out where source = 'visit-yes' and record_key = %s", vid)[0]["b"]
def text(t): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
def told(p, u, **d): r = p.post(u, **d); assert r.status_code in (302, 303), (u, r.status_code); p.at = r.headers["Location"]; m = re.search(r"faith_said=([^;]*)", " ".join(r.headers.getlist("Set-Cookie"))); return unquote(m[1]) if m else ""
def page(p, u): r = p.get(u); assert r.status_code == 200, (u, r.status_code); return r.get_data(as_text=True)
def main_(p, u): return page(p, u).split("<main", 1)[1]
def receipt(p, vid): return text(re.search(r'class="sc-card sc-receipt".*?</section>', page(p, f"{LIST}?pick={vid}"), re.S)[0])
def row(p, vid, u=None): return text(re.search(r'<button[^>]*sc-entry[^>]*pick=' + vid + r'\b.*?</button>', page(p, u or f"{LIST}?pick={vid}"), re.S)[0])
def picks(t): return re.findall(r'<button[^>]*sc-entry[^>]*pick=([\w-]+)', html.unescape(t))
def why(a, key): return ((stood(a, "conversation")[key]["about"].get("held")) or {}).get("why")
def person(a, who): x = rows(a, "select login, name, role, branch from person where person_id = %s", who)[0]; p = Person(a, x["login"], a["staff_password"]); p.id, p.name, p.role, p.branch = who, x["name"], x["role"], x["branch"]; return p
def as_(a, role, branch=None, nth=0): return person(a, rows(a, "select person_id from person where role = %s and active and (%s::text is null or branch = %s) order by person_id", role, branch, branch)[nth]["person_id"])
def away(a, day): return {x["staff_id"] for x in stood(a, "time-off").values() if x["from"] <= day <= (x.get("to") or x["from"])}
def both(*go): out = [None] * len(go); ts = [threading.Thread(target=lambda i=i, f=f: out.__setitem__(i, f())) for i, f in enumerate(go)]; [t.start() for t in ts]; [t.join() for t in ts]; return out
def down(a, *l): rows(a, "update practice set body = body || %s::jsonb", json.dumps(dict(down=list(l))))
def talk(a, vid): return [r["b"] | {"key": r["k"]} for r in rows(a, "select record_key k, body b from record where source = 'conversation' and body->'about'->>'visit' = %s order by (body->'about'->>'seq')::int nulls last, record_key", vid)]
def yes(a, vid, side, v=None, said="yes", who=None):
    b = look(a, vid)
    with line.as_line(a) as c: return line.say_yes(c, b["patient"], vid, v or b["version"], side, who or ("The patient" if side == "patient" else b["staff_name"]), "Yes", "On the phone", said=said)
def put_time(p, a, vid, start, end): return told(p, f"{LIST}/{vid}/time", seen=look(a, vid)["version"], start=start, end=end)

@pytest.fixture(scope="module", autouse=True)
def monday(a):
    """One Monday morning, 9:40. Each test takes visits no other test has used."""
    top = rows(a, "select max(batch_id) b from batch")[0]["b"]; was = rows(a, "select now_at from agency_clock")[0]["now_at"]; rows(a, "update agency_clock set now_at = %s, chart_stopped = null", NOW); engine.ensure(a); yield
    rows(a, "update practice set body = '{}'"); rows(a, "update agency_clock set now_at = %s, chart_stopped = null", was); rows(a, "delete from part where batch_id > %s", top); rows(a, "delete from outside"); rows(a, "update worked_state set version = 'none'"); engine._kept.clear()
@pytest.fixture(scope="module")
def used(): return set()
@pytest.fixture(scope="module")
def desk(a): return as_(a, "Scheduler", "North")
@pytest.fixture
def take(a, used):
    """The next visits nobody has touched, one patient each."""
    def go(n=1, texts=None, branch="North", day=TODAY, **same):
        out = []
        for k, b in sorted(every(a).items()):
            if b["state"] != "not asked" or b["patient"] in used or branch and b["branch"] != branch or day and b["date"] != day or b["visit_type"] in ("SOC", "ROC") and "visit_type" not in same or any(b[x] != y for x, y in same.items()) or texts is not None and ("A text" in b["ways"]) != texts: continue
            if any(y.get("told") for y in b["answers"]): continue
            used.add(b["patient"]); out.append(k)
            if len(out) == n: return out if n > 1 else k
        raise AssertionError(f"only {len(out)} visits left like that")
    return go

# ---- The three yeses

def test_every_way_to_take_a_yes_away_leaves_it_unconfirmed(a, desk, take):
    """HH-551. All three, then the seven ways to be missing at least one."""
    full, no_patient, no_clinician, neither = l = take(4, day="2026-05-26", branch="North")
    for v in l: assert put_time(desk, a, v, "10:00", "12:00").startswith("Saved"), v
    for v in (full, no_clinician): yes(a, v, "patient")
    for v in (full, no_patient): yes(a, v, "clinician")
    sure = lambda: {v for v in l if v in picks(page(desk, f"{LIST}?day=2026-05-26&chip=Confirmed"))}; assert sure() == {full}; assert "All three agree" in receipt(desk, full)
    for v in (no_patient, no_clinician, neither): assert "All three agree" not in receipt(desk, v) and "Confirmed Not yet" in receipt(desk, v), v
    try:
        rows(a, "update agency_clock set chart_stopped = '2026-05-25T09:02'"); rows(a, "update worked_state set version = 'none'"); assert sure() == set()
        for v in l: t = receipt(desk, v); assert "All three agree" not in t and "Confirmed Not yet" in t, v
        assert "Can't check" in row(desk, full) and "9:02 AM" in text(main_(desk, LIST + "?day=2026-05-26"))          # the last good read, with its age on it
    finally: rows(a, "update agency_clock set chart_stopped = null"); rows(a, "update worked_state set version = 'none'")
    assert sure() == {full}

def test_an_old_yes_stays_on_record_and_doesnt_count_for_the_new_time(a, desk, take):
    """HH-552. Who, how, when and to which version, and an hour's move undoes it."""
    v = take(); put_time(desk, a, v, "13:00", "15:00"); b = look(a, v); st = stood(a, "patients")[b["patient"]]
    assert told(desk, f"{LIST}/{v}/answer", seen=b["version"], said="yes", who="patient", how="On the phone", start="13:00", end="15:00").startswith("Written down once"); told(desk, f"{LIST}/{v}/clinician", seen=b["version"], said="yes")
    t = receipt(desk, v); assert f"{st['first']} {st['last']} said yes On the phone, heard by {desk.name} · To version {b['version']}" in t and "All three agree" in t
    put_time(desk, a, v, "14:00", "16:00"); after = look(a, v); assert after["state"] != "confirmed" and after["version"] == b["version"] + 1 and not after["facts"]["confirmed"]
    t = receipt(desk, v); assert t.count("That version is gone") == 2 and "2 PM – 4 PM replaces 1 PM – 3 PM" in t and "Confirmed Not yet" in t
    kept = [x for x in stood(a, "confirmation", b["patient"]).values() if x["visit"] == v]; assert len(kept) == 2 and all(x["version"]["n"] == b["version"] and x["what_they_agreed_to"]["said"] == "yes" for x in kept)

def test_six_changes_all_show_in_order_with_what_each_had_been_told(a, desk, take):
    """HH-550."""
    v = take(texts=True, day="2026-05-28"); put_time(desk, a, v, "08:00", "10:00"); asked = look(a, v)["version"]; assert "reached the phone" in told(desk, f"{LIST}/{v}/ask", seen=asked)
    for s, e in (("09:00", "11:00"), ("10:00", "12:00"), ("11:00", "13:00"), ("13:00", "15:00"), ("14:00", "16:00")): assert put_time(desk, a, v, s, e).startswith("Saved")
    b = look(a, v); assert [x["n"] for x in b["versions"]] == list(range(asked - 1, asked + 6)); t = text(re.search(r'<dialog id="history".*?</dialog>', page(desk, f"{LIST}/{v}/change"), re.S)[0])
    want = ["8 AM – 10 AM", "9 AM – 11 AM replaces 8 AM – 10 AM", "10 AM – 12 PM replaces 9 AM – 11 AM", "11 AM – 1 PM replaces 10 AM – 12 PM", "1 PM – 3 PM replaces 11 AM – 1 PM", "2 PM – 4 PM replaces 1 PM – 3 PM"]; at = [t.index(w) for w in want]; assert at == sorted(at)
    assert b["state"] == "told old" and b["asked"][0]["version"] == asked and "Told by text" in text(main_(desk, f"{LIST}/{v}/change")) and f"No answer yet. Version {asked}" in text(main_(desk, f"{LIST}/{v}/change"))          # the patient still thinks it's the first time

def test_three_disciplines_on_one_day_are_three_separate_visits(a, take, used):
    """HH-554. Yes to two and another time for one: only that one moves, and nobody is on the doorstep together."""
    by = defaultdict(dict)
    for k, b in every(a).items():
        if b["state"] == "not asked" and b["patient"] not in used and b["visit_type"] not in ("SOC", "ROC") and b["date"] > TODAY: by[b["patient"], b["date"], b["branch"]].setdefault(b["discipline"], k)
    (pid, day, branch), three = next((k, list(v.values())[:3]) for k, v in sorted(by.items()) if len(v) >= 3); used.add(pid); p = as_(a, "Scheduler", branch); x, y, z = three
    assert put_time(p, a, x, "08:00", "10:00").startswith("Saved") and put_time(p, a, y, "10:00", "12:00").startswith("Saved")
    clash = put_time(p, a, z, "09:00", "11:00"); assert "same home" in clash and not look(a, z)["window"]; put_time(p, a, z, "13:00", "15:00")
    for v, said in ((x, "yes"), (y, "yes"), (z, "another time")): told(p, f"{LIST}/{v}/answer", seen=look(a, v)["version"], said=said, who="patient", how="On the phone"); told(p, f"{LIST}/{v}/clinician", seen=look(a, v)["version"], said="yes")
    before = {v: look(a, v)["version"] for v in three}; assert [look(a, v)["state"] for v in three] == ["confirmed", "confirmed", "another time"]
    assert "overlap" in told(p, f"{LIST}/{z}/move", seen=before[z], day=day, start="11:00", end="13:00", why="The patient asked"); told(p, f"{LIST}/{z}/move", seen=before[z], day=day, start="15:00", end="17:00", why="The patient asked")
    assert {v: look(a, v)["version"] for v in three} == before | {z: before[z] + 1} and [look(a, v)["state"] for v in (x, y)] == ["confirmed"] * 2 and look(a, z)["state"] != "confirmed"; assert "Other visits that day" in text(main_(p, f"{LIST}/{z}/change"))

def several_that_day(a, used, branch):
    """A patient who can be texted, with the most disciplines on one day nobody has asked about yet."""
    by = defaultdict(dict)
    for k, b in every(a).items():
        if b["state"] == "not asked" and b["patient"] not in used and b["branch"] == branch and "A text" in b["ways"] and b["visit_type"] not in ("SOC", "ROC") and b["date"] > TODAY and not any(y.get("told") for y in b["answers"]): by[b["patient"], b["date"]].setdefault(b["discipline"], k)
    (pid, day), v = min(by.items(), key=lambda x: (-len(x[1]), x[0])); used.add(pid); return pid, day, [v[d] for d in sorted(v)]

def test_a_day_with_several_visits_is_one_text_and_an_answer_for_each(a, used):
    """HH-554. She hears about them together. Yes to all but one, and only that one is left to move."""
    pid, day, v = several_that_day(a, used, "East"); assert len(v) >= 2; p = as_(a, "Scheduler", "East"); others = [k for k, b in every(a).items() if b["patient"] == pid and b["date"] == day and k not in v and b["status"] == "scheduled"]
    for i, x in enumerate(v): assert put_time(p, a, x, f"{8 + 3 * i:02d}:00", f"{10 + 3 * i:02d}:00").startswith("Saved")
    if others: assert "has no time yet" in told(p, f"{LIST}/{v[0]}/ask", seen=look(a, v[0])["version"], whole="yes")
    for i, x in enumerate(others): assert put_time(p, a, x, f"{8 + 3 * (len(v) + i):02d}:00", f"{9 + 3 * (len(v) + i):02d}:00").startswith("Saved")
    v += others; t = html.unescape(page(p, f"{LIST}?day=all&pick={v[0]}")); assert f"Ask about {'both' if len(v) == 2 else f'all {len(v)}'} that day" in t
    assert "reached the phone" in told(p, f"{LIST}/{v[0]}/ask", seen=look(a, v[0])["version"], whole="yes"); out = [x for x in stood(a, "conversation", pid).values() if x["about"]["direction"] == "Out"]; assert len(out) == 1 and [x["visit"] for x in out[0]["about"]["visits"]] == v and all(f"{chr(65 + i)}: " in out[0]["words"] for i in range(len(v)))
    assert all(look(a, x)["asked"] and look(a, x)["state"] == "asked" for x in v); assert "It went once" in told(p, f"{LIST}/{v[-1]}/ask", seen=look(a, v[-1])["version"], whole="yes")
    line.take_in(a, pid, "B"); st = [look(a, x)["state"] for x in v]; assert st[1] == "another time" and all(s in ("clinician", "confirmed") for i, s in enumerate(st) if i != 1), st
    jobs = [x for x in stood(a, "promise", pid).values() if x["state"] == "open"]; assert [x["problem"]["visit"] for x in jobs] == [v[1]] and jobs[0]["has_it"]["seat"] == "Scheduler"

def test_two_visits_at_the_same_time_are_settled_before_anybody_asks(a, used):
    """HH-554. Any clash is found first."""
    pid, day, v = several_that_day(a, used, "South"); v = [k for k, b in every(a).items() if b["patient"] == pid and b["date"] == day and b["status"] == "scheduled"]
    with line.as_line(a) as c:
        for x in v: c.execute("select own_visit(%s)", (x,)); line.set_window(c, x, f"{day}T09:00", f"{day}T11:00")
    p = as_(a, "Scheduler", "South"); assert "planned for the same time" in told(p, f"{LIST}/{v[0]}/ask", seen=look(a, v[0])["version"], whole="yes") and not stood(a, "conversation", pid)

@pytest.mark.parametrize("words, yes_, no_", [("1", "abc", ""), ("yes to the nurse and PT but can OT come Friday", "ab", "c"), ("B and C", "a", "bc"), ("Yes for Dana and Homer. Can Ana come Friday instead?", "ab", "c"), ("cancel homer. yes to the others", "ac", "b"), ("all but c", "ab", "c")])
def test_each_answer_lands_on_its_own_visit(words, yes_, no_):
    V = [dict(letter=l, visit=l, version=1, discipline=d, who=w) for l, d, w in (("a", "SN", "Dana"), ("b", "PT", "Homer"), ("c", "OT", "Ana"))]; got = defaultdict(set); [got[p["kind"] == "yes"].update(x["visit"] for x in p.get("visits") or []) for p in m.by_visit(words, m.pieces(words, "visits"), V)]; assert got[True] == set(yes_) and got[False] == set(no_)
@pytest.mark.parametrize("words", ["not the aide", "can we do friday instead", "The nurse is fine but not the therapist", "yes except occupational therapy"])
def test_an_answer_nobody_can_place_goes_to_a_person(words):
    V = [dict(letter=l, visit=l, version=1, discipline=d, who=w) for l, d, w in (("a", "SN", "Dana"), ("b", "PT", "Homer"), ("c", "OT", "Ana"))]; l = m.by_visit(words, m.pieces(words, "visits"), V); assert not any(p.get("visits") for p in l) and any(p["seat"] for p in l)

# ---- From the phone: a call from the agency's number, the answer, and running late

def phone(p, u, **d): r = p.c.post(u, json=d, headers={"X-Csrf": p.csrf}); return r.status_code, r.get_json()
def test_a_clinician_calls_from_the_phone_and_writes_down_the_yes_once(a, desk, take):
    """HH-555. Their own number never shows, the answer is written once, and an aide can do it too without being able to open the thread."""
    for role in ("RN", "AIDE"):
        v = take(role=role, day="2026-05-26"); b = every(a)[v]; w = person(a, b["staff"]); assert put_time(as_(a, "Scheduler", b["branch"]), a, v, "10:00", "12:00").startswith("Saved")
        code, r = phone(w, f"/field/api/visit/{v}/call"); assert code == 200, r; c_ = talk(a, v)[-1]; assert c_["about"]["shows"] == line.PHONE and c_["from_whom"]["person"] == b["staff"] and c_["words"] is None and r["up"] == bool(c_["reached_phone_at"])
        code, r = phone(w, f"/field/api/visit/{v}/answer", said="yes"); assert code == 200 and "both set" in r["says"] and look(a, v)["state"] == "confirmed"; code, r = phone(w, f"/field/api/visit/{v}/answer", said="yes"); assert "counts once" in r["says"] and len([x for x in stood(a, "confirmation", b["patient"]).values() if x["visit"] == v]) == 2
        if role == "AIDE": assert w.get(f"/communications/inbox/{b['patient']}").status_code == 403
        other = as_(a, role, "South" if b["branch"] != "South" else "East"); assert phone(other, f"/field/api/visit/{v}/call")[0] == 404 and phone(other, f"/field/api/visit/{v}/answer", said="no")[0] == 404 and look(a, v)["state"] == "confirmed"

def test_running_late_is_one_text_and_never_says_why(a, desk, take):
    """HH-589. It goes even after they said yes, and it's off once somebody is there."""
    v = take(texts=True, branch=None); b = every(a)[v]; desk = as_(a, "Scheduler", b["branch"]); put_time(desk, a, v, "13:00", "15:00"); [yes(a, v, s) for s in ("patient", "clinician")]; w = person(a, b["staff"]); code, r = phone(w, f"/field/api/visit/{v}/late", minutes=30); assert code == 200 and r["sent"], r
    x = talk(a, v)[-1]; assert x["about"]["kind"] == "late" and "about 30 minutes late" in x["words"] and w.name.split()[0] in x["words"]; phone(w, f"/field/api/visit/{v}/late", minutes=30); assert len(talk(a, v)) == 1 and look(a, v)["state"] == "confirmed"
    assert phone(w, f"/field/api/visit/{v}/late", minutes=7)[0] == 409; assert "Running late" in text(main_(desk, f"{LIST}?pick={v}")); other = take(texts=False, branch=None); o = every(a)[other]; assert "Call instead" in phone(person(a, o["staff"]), f"/field/api/visit/{other}/late", minutes=15)[1]["why"]
    with line.as_line(a) as c: c.execute("select own_visit(%s)", (v,)); store.put(c, "visits", v, dict(arrived=f"{TODAY}T09:30"), b["patient"], why="At the door")
    assert "already started" in told(desk, f"{LIST}/{v}/late", seen=look(a, v)["version"], minutes=45)

def test_a_complaint_is_held_back_from_the_nurse_and_says_who_to_ask(a, take):
    """HH-562. The nurse sees the visit and not the complaint. The clinical manager sees both."""
    v = take(role="RN", day=None); b = every(a)[v]; nurse, boss = person(a, b["staff"]), as_(a, "Patient care manager", b["branch"]); assert "held back" not in receipt(nurse, v)
    line.take_in(a, b["patient"], "I want to file a complaint. The nurse was rude to my husband"); t = receipt(nurse, v); assert "Something is held back" in t and boss.name in t and "rude" not in t; t = receipt(boss, v); assert "complained" in t and "rude to my husband" in t

# ---- One tap, one day, one person who can't come

def test_a_yes_from_the_last_visit_is_written_once_and_nobody_asks_again(a, desk, take):
    """HH-555. The nurse sets the time at the bedside. One press sets it, writes the patient's yes and gives the nurse's own."""
    v = take(texts=True, role="RN", day=None); b = look(a, v); nurse = person(a, b["staff"]); u = f"{LIST}/{v}/answer"; d = dict(seen=b["version"], said="yes", who="patient", how="In person, at a visit", start="10:00", end="12:00")
    assert "You're both set" in told(nurse, u, **d); assert look(a, v)["state"] == "confirmed"; d["seen"] = look(a, v)["version"]; assert "already written down" in told(nurse, u, **d)
    assert len([x for x in stood(a, "confirmation", b["patient"]).values() if x["visit"] == v]) == 2
    office = as_(a, "Scheduler", b["branch"]) if (b := every(a)[v])["branch"] != "North" else desk; assert "already said yes" in told(office, f"{LIST}/{v}/ask", seen=d["seen"]); told(office, f"{LIST}/ask-day", staff=b["staff"], day=b["date"]); assert not talk(a, v)

def test_one_step_asks_a_whole_day_and_names_who_needs_a_voice(a, used):
    """HH-548. Everyone on the day is asked by text or is named on the list to call."""
    days = defaultdict(list); [days[b["staff"], b["date"], b["branch"]].append(k) for k, b in every(a).items() if b["status"] == "scheduled" and b["date"] > TODAY]
    (who, day, br), l = next((k, v) for k, v in sorted(days.items(), key=lambda x: (-len(x[1]), x[0])) if len(v) >= 6 and not {look(a, x)["patient"] for x in v} & used and 2 <= sum("A text" in look(a, x)["ways"] for x in v) < len(v)); p = as_(a, "Scheduler", br); used |= {look(a, x)["patient"] for x in l}
    said = told(p, f"{LIST}/ask-day", staff=who, day=day); assert said == f"0 texts went. {len(l)} visits need a time first."
    with line.as_line(a) as c:
        for i, v in enumerate(l): c.execute("select own_visit(%s)", (v,)); line.set_window(c, v, f"{day}T{8 + i:02d}:00", f"{day}T{10 + i:02d}:00")
    said = told(p, f"{LIST}/ask-day", staff=who, day=day, back=LIST); folk = stood(a, "patients"); went = [v for v in l if talk(a, v) and talk(a, v)[-1].get("sent_at")]; assert went and said.startswith(f"{len(went)} text")
    for v in l:
        b = look(a, v); first = folk[b["patient"]]["first"]; assert (v in went) == ("A text" in b["ways"]) and (v in went or first in said.split("Call ")[1]), (v, said)
    again = told(p, f"{LIST}/ask-day", staff=who, day=day); assert again.startswith("0 texts") and all(len(talk(a, v)) == 1 for v in went)

def test_a_clinician_calls_out_and_the_whole_day_opens_in_order(a, used):
    """HH-553. Every visit left that day, soonest first, with who could take it."""
    days = defaultdict(list); [days[b["staff"], b["branch"], b["role"]].append(k) for k, b in every(a).items() if b["status"] == "scheduled" and b["date"] == TODAY]
    (who, br, role), l = next((k, v) for k, v in sorted(days.items(), key=lambda x: (-len(x[1]), x[0])) if len(v) >= 3 and k[2] in ("RN", "LPN", "AIDE") and not {look(a, x)["patient"] for x in v} & used); used |= {look(a, x)["patient"] for x in l}; p = as_(a, "Scheduler", br); nurse = person(a, who)
    for h, v in zip((15, 11, 13), l): put_time(p, a, v, f"{h}:00", f"{h + 2}:00")
    yes(a, l[0], "patient"); assert told(nurse, f"{LIST}/out", staff=who, day=TODAY).startswith(f"{len(l)} visits opened up"); assert {look(a, v)["state"] for v in l} == {"no cover"}; t = page(p, f"{LIST}?day={TODAY}&who={who}"); shown = [x for x in picks(t) if x in l]
    due = [look(a, v)["act_by"] for v in shown]; assert set(shown) == set(l) and due == sorted(due)
    roles = {r["name"]: r["role"] for r in rows(a, "select name, role from person where branch = %s", br)}; visits = stood(a, "visits")
    for v in shown:
        r = receipt(p, v); n = re.search(r"(\d+) could go", row(p, v)); names = [x for x in roles if x in (re.search(r"([\w ,]+?) could go\.", r) or ["", ""])[1]]; assert not {x["person_id"] for x in rows(a, "select person_id from person where name = any(%s) and branch = %s", names, br)} & away(a, TODAY) and (n or "Nobody is free" in row(p, v)) and "can't go" in r
        assert nurse.name not in names and all(roles[x] in ("RN", "LPN", "AIDE", role) for x in names)
        w = look(a, v)["window"]; busy = {rows(a, "select name from person where person_id = %s", z["staff_id"])[0]["name"] for z in visits.values() if w and z["date"] == TODAY and z.get("planned_start") and z["status"] == "scheduled" and z["planned_start"] == w[0] and z["planned_end"] <= f"{TODAY}T{int(w[0][11:13]) + 1:02d}"}; assert not busy & set(names)
    assert told(nurse, f"{LIST}/out", staff=who, day=TODAY) == "Every visit left that day was already open."
    other = as_(a, "RN", br, 3) if as_(a, "RN", br, 3).id != who else as_(a, "RN", br, 4); assert other.post(f"{LIST}/out", staff=who, day=TODAY).status_code == 403

# ---- The list

def test_the_list_matches_the_schedule_visit_for_visit(a):
    """HH-558. Five days, every page of them, against the agency's own schedule."""
    boss = as_(a, "Patient care manager", "North"); own = [(k, b) for k, b in stood(a, "visits").items()]; home = {r["patient_id"]: r["branch"] for r in rows(a, "select distinct on (patient_id) patient_id, branch from part where source = 'patients' order by patient_id, part_id desc")}
    for day in ("2026-05-24", TODAY, "2026-05-26", "2026-05-28", "2026-05-29"):
        want = sorted(k for k, b in own if b["date"] == day and home[b["patient_id"]] == "North"); got, n = [], 0
        while True:
            l = picks(page(boss, f"{LIST}?day={day}&at={n}")); got += l; n += 8
            if len(l) < 8: break
        assert sorted(got) == want and len(set(got)) == len(got), day

def test_filters_narrow_the_list_and_still_count_what_they_hide(a, desk, take):
    """HH-560. One therapist's unanswered visits in one town, and every urgent visit left out is still counted."""
    v = take(texts=False, day=TODAY, role="PTA"); put_time(desk, a, v, "11:00", "13:00"); l = {k: b for k, b in every(a).items() if b["branch"] == "North"}; b = l[v]; folk = stood(a, "patients"); town = lambda b: folk[b["patient"]]["address"].split(", ")[1]
    q = dict(who=b["staff"], disc=b["discipline"], town=town(b), state=b["state"]); t = page(desk, LIST + "?" + "&".join(f"{x}={y}" for x, y in q.items())); show = {k for k, x in l.items() if x["date"] == TODAY and x["staff"] == q["who"] and x["discipline"] == q["disc"] and town(x) == q["town"] and x["state"] == q["state"]}; assert v in show and set(picks(t)) == show
    red = {"conflict", "not delivered", "refused", "can't reach", "hospital", "somebody else", "no cover", "no door", "told old", "not safe", "order ended", "died", "no word"}; urgent = {k for k, x in l.items() if x["who"] and (x["state"] in red or x["act_by"] and datetime.fromisoformat(x["act_by"]) <= NOW + timedelta(hours=2))}
    n = len(urgent - show); assert n and re.search(rf"\b{n} urgent visits? (isn|aren)", text(t)), (n, re.findall(r"\d+ urgent[^.]{30}", text(t)))
    everyone = re.search(r'<a[^>]*href="([^"]*)"[^>]*>Show every urgent', t); assert everyone and "urgent=1" in everyone[1] and f"of {len(urgent)} visit" in text(page(desk, html.unescape(everyone[1])))
    one = text(page(desk, f"{LIST}?by=patient")); assert f"of {len({x['patient'] for x in l.values() if x['date'] == TODAY})} patients" in one

def test_fifty_visits_show_twelve_facts_that_match_their_records(a, desk, take):
    """HH-561. The records are read here again, straight from what's on file."""
    some = take(6, day=TODAY); [put_time(desk, a, v, f"{h}:{q}", f"{h + 2}:{q}") for v, h, q in zip(some, (11, 12, 13, 14, 15, 13), ("00", "00", "00", "00", "07", "23"))]
    for v, how in zip(some, ("On the phone", "In person, at a visit", "Through a caregiver")): told(desk, f"{LIST}/{v}/answer", seen=look(a, v)["version"], said="yes", who="patient", how=how)
    for v in some[:2]: told(desk, f"{LIST}/{v}/clinician", seen=look(a, v)["version"], said="yes")
    told(desk, f"{LIST}/{some[3]}/call", seen=look(a, some[3])["version"], n="0"); l = {k: b for k, b in every(a).items() if b["branch"] == "North"}; fifty = (some + [k for k in sorted(l) if k not in some])[:50]
    visits, folk, said, calls, old = (stood(a, x) for x in ("visits", "patients", "confirmation", "conversation", "patient-messages")); names = {r["person_id"]: r["name"] for r in rows(a, "select person_id, name from person")}; nice = lambda t: (lambda t: f"{t:%-I:%M %p}" if t.minute else f"{t:%-I %p}")(datetime.fromisoformat(t))
    for k in fifty:
        v = visits[k]; t = receipt(desk, k); r = row(desk, k); s, e = (v.get("planned_start"), v.get("planned_end")) if v["status"] == "scheduled" else (v.get("start"), v.get("end")); mine = [x for x in said.values() if x["visit"] == k and x["side"] != "clinician"]
        assert (f"{nice(s)} – {nice(e)}" if s else "No time yet") in r and names[v["staff_id"]] in t and f"{folk[v['patient_id']]['first']} {folk[v['patient_id']]['last']}" in t, k          # the appointment, the clinician and the patient
        for x in mine: assert f"{x['who_said_it']} said yes" in t and x["how"] in t and f"To version {x['version']['n']}" in t and nice(x["said_at"]) in t, k          # the answer, who gave it, how and when
        if mine: assert "Agreed" in r
        contact = [(c["sent_at"], c["about"].get("direction")) for c in calls.values() if c["patient"] == v["patient_id"] and c.get("sent_at")] + [(m["at"], m["direction"]) for m in old.values() if m["patient_id"] == v["patient_id"]]
        assert ("None on file" in t) if not contact else nice(max(contact)[0]) in t, k          # the last contact
        assert ("Moved" if any(y["version"] < l[k]["version"] for y in l[k]["answers"]) and l[k]["state"] == "told old" else "Match") in r if s else ("No time yet" in r), (k, r, v)          # whether the schedule agrees
        if v["status"] != "scheduled": assert "No deadline" in t; continue
        settled = l[k]["state"] in ("confirmed", "asked"); due = datetime.fromisoformat(s) - timedelta(hours=1) if s else datetime(2026, 5, 25, 8) if v["date"] == TODAY else None
        if settled: assert "No deadline" in t, k; continue
        if due: n = int((due - NOW).total_seconds() // 60); h, m = divmod(abs(n), 60); want = " ".join(x for x in (f"{h} h" if h else "", f"{m} min" if m else "") if x) or "0 min"; assert f"{want} {'left' if n >= 0 else 'late'}" in t, (k, want)          # how long is left, to the minute
        assert re.search(r"Who has it (?!Nobody)", t), k          # what's next and who has it

def test_the_five_facts_never_stand_in_for_one_another(a, desk):
    """HH-564. Confirmed, made, written up, verified and ready to bill, each from its own record."""
    l = {k: b for k, b in every(a).items() if b["branch"] == "North"}; visits = stood(a, "visits"); seen = Counter()
    for k, b in l.items():
        f, v = b["facts"], visits[k]; assert f["made"] == (v["status"] == "done") and f["written"] == (v["status"] == "done" and bool(v.get("note_id"))) and (not f["billable"] or f["made"] and f["written"]), k; seen[f["made"], f["written"]] += 1
    k = next(k for k, b in l.items() if b["facts"]["made"] and not b["facts"]["written"]) if seen[True, False] else next(k for k, b in l.items() if b["facts"]["made"]); t = receipt(desk, k); assert "Made Yes" in t and "Confirmed Not yet" in t and "Ready to bill Yes" not in t
    k = next(k for k, b in l.items() if b["status"] == "scheduled"); t = receipt(desk, k); assert "Made Not yet" in t and "Written up Not yet" in t and "Ready to bill Yes" not in t

def test_one_change_shows_on_the_board_on_the_clinicians_day_and_in_the_chart(a, desk, take):
    """HH-557."""
    v = next(v for v in iter(lambda: take(role="RN"), None) if sum(b["patient"] == every(a)[v]["patient"] and b["date"] == TODAY for b in every(a).values()) == 1); put_time(desk, a, v, "13:00", "15:00"); b = look(a, v); nurse = person(a, b["staff"]); board = lambda: text(re.search(r"<section[^>]*sc-details[^>]*>(?:(?!</section>).)*" + stood(a, "patients")[b["patient"]]["last"] + r"(?:(?!</section>).)*</section>", page(desk, f"/operations/schedule?who={b['staff']}"), re.S)[0])
    phone = lambda: next(x for x in nurse.get("/field/api/pack").get_json()["visits"] if x["id"] == v)["agreed"]["name"]          # what's in the clinician's hand
    def day(): t = main_(nurse, "/clinical/day"); return re.search(r"pick=" + v + r"\b[^>]*>([^<]*)<", t)[1] + " " + text(t).replace("Nobody has asked yet", "")          # this visit's own line, because her other visits that day have their own
    places = lambda: (board(), day(), text(main_(nurse, f"/patients/{b['patient']}")), receipt(desk, v))
    assert phone() == "Nobody has asked yet"
    for t in places(): assert "Nobody has asked yet" in t and "1 PM" in t.replace("1:00 PM", "1 PM")
    told(nurse, f"{LIST}/{v}/answer", seen=b["version"], said="yes", who="patient", how="In person, at a visit")
    assert phone() == "Confirmed"
    for t in places(): assert "Confirmed" in t and "Nobody has asked yet" not in t

# ---- One visit that has to change

def test_a_change_isnt_settled_until_every_side_says_yes_to_the_new_version(a, desk, take):
    """HH-554, HH-598. What each side thinks, side by side, and the four steps."""
    v = take(texts=True, day=TODAY, discipline="PT"); put_time(desk, a, v, "13:00", "15:00"); n = look(a, v)["version"]; yes(a, v, "patient"); yes(a, v, "clinician"); u = f"{LIST}/{v}/change"; assert "Settled" in text(main_(desk, u))
    said = told(desk, f"{LIST}/{v}/move", seen=n, day=TODAY, start="15:00", end="17:00", why="The clinician's day changed", tell="yes"); assert f"Saved as version {n + 1}" in said and "It went" in said
    t = text(main_(desk, u)); assert "Not settled" in t and t.count("1 PM – 3 PM") >= 2 and "3 PM – 5 PM" in t and f"Version {n}" in t; last = talk(a, v)[-1]; assert last["about"]["kind"] == "changed" and last["about"]["version"] == n + 1 and "between 3 and 5" in last["words"]
    ask = [r["b"] for r in rows(a, "select body b from record where source = 'message' and record_key = %s", f"YES-{v}-v{n + 1}")]; assert len(ask) == 1
    b = look(a, v); line.take_in(a, b["patient"], "1"); assert look(a, v)["patient_yes"]["version"] == n + 1 and look(a, v)["state"] != "confirmed" and "Not settled" in text(main_(desk, u))
    told(person(a, b["staff"]), f"{LIST}/{v}/clinician", seen=n + 1, said="yes"); assert look(a, v)["state"] == "confirmed" and "Settled" in text(main_(desk, u)) and "Not settled" not in text(main_(desk, u))

def test_offered_times_pass_every_test_and_a_pick_becomes_a_new_version(a, desk, take):
    """HH-219, HH-549. Same clinician, the order still met, no deadline touched. A pick isn't on the schedule until somebody writes it in."""
    v = take(texts=True, day=TODAY); put_time(desk, a, v, "14:00", "16:00"); told(desk, f"{LIST}/{v}/ask", seen=look(a, v)["version"]); b = look(a, v); line.take_in(a, b["patient"], "2"); assert look(a, v)["state"] == "another time"
    t = page(desk, f"{LIST}/{v}/change"); slots = html.unescape("\n".join(re.findall(r'name="t" value="([^"]+)"', t))).split("\n"); assert 1 <= len(slots) <= 3; p, ag = engine.chart(a, b["patient"])
    from faith.engine.lines import book
    ep = book(p, ag).eps[-1]; weeks = [w for w in ep.plan.get(b["discipline"], ()) if w[0].isoformat() <= TODAY <= (w[0] + timedelta(6)).isoformat()]
    for s in slots: x = s.split("/")[0]; assert datetime.fromisoformat(x) > NOW and (not weeks or weeks[0][0].isoformat() <= x[:10] <= (weeks[0][0] + timedelta(6)).isoformat()) and b["staff"] not in away(a, x[:10])
    assert "isn't open any more" in told(desk, f"{LIST}/{v}/offer", seen=b["version"], t="2026-06-09T08:00/2026-06-09T10:00", n="0"); assert not stood(a, "visit-time", b["patient"])
    assert "reached the phone" in desk_offer(desk, v, b["version"], slots); w = next(x for x in talk(a, v) if x["about"].get("kind") == "times")["words"]; assert "Reply A" in w and len(w) <= 160
    line.take_in(a, b["patient"], "A"); same = look(a, v); assert same["version"] == b["version"] and same["window"] == b["window"]; key = next(k for k in stood(a, "visit-time", b["patient"]) if k.startswith("TIMES")); assert "picked" in text(main_(desk, f"{LIST}/{v}/change"))
    assert "on the schedule" in told(desk, f"{LIST}/{v}/agreed", seen=b["version"], time=key); new = look(a, v); first = min(slots).split("/"); assert new["window"] == first and new["version"] > b["version"] and new["patient_yes"]["version"] == new["version"] and new["patient_yes"]["good"] == "yes" and new["state"] == "clinician"
    assert "already written in" in told(desk, f"{LIST}/{v}/agreed", seen=new["version"], time=key)
def desk_offer(p, v, seen, slots):
    r = p.c.post(f"{LIST}/{v}/offer", data=dict(csrf=p.csrf, seen=seen, n="0", t=slots)); return unquote(re.search(r"faith_said=([^;]*)", " ".join(r.headers.getlist("Set-Cookie")))[1])

def test_a_first_visit_a_new_clinician_or_the_next_hour_takes_a_persons_voice(a, desk, take, used):
    """HH-219, HH-553."""
    k, b = next((k, b) for k, b in sorted(every(a).items()) if b["visit_type"] in ("SOC", "ROC") and b["date"] == TODAY and b["patient"] not in used and b["status"] == "scheduled"); used.add(b["patient"]); p = as_(a, "Scheduler", b["branch"]); put_time(p, a, k, "13:00", "15:00"); assert "It's the first visit, so a person calls" in text(page(p, f"{LIST}/{k}/change")) and "first visit" in told(p, f"{LIST}/{k}/offer", seen=look(a, k)["version"], t="x/y")
    v = take(texts=True, day=None, role="RN"); day = look(a, v)["date"]; put_time(desk, a, v, "14:00", "16:00"); told(desk, f"{LIST}/{v}/ask", seen=look(a, v)["version"]); b = look(a, v); other = next(r["person_id"] for r in rows(a, "select person_id from person where role = 'RN' and branch = 'North' and active and person_id <> %s order by person_id", b["staff"]))
    with line.as_line(a) as c: c.execute("select own_visit(%s)", (v,)); store.put(c, "visits", v, dict(staff_id=other), b["patient"], why="Someone else is going")
    rows(a, "insert into care_team select %s, %s, now_at from agency_clock on conflict do nothing", other, b["patient"])          # taking an offered visit does this by itself
    said = told(desk, f"{LIST}/{v}/move", seen=look(a, v)["version"], day=day, start="15:00", end="17:00", why="The clinician's day changed", tell="yes"); assert "someone else is coming" in said and "Call" in said and not [x for x in talk(a, v) if x["about"]["version"] > b["version"]]
    v = take(texts=True, day=TODAY); put_time(desk, a, v, "13:00", "15:00"); told(desk, f"{LIST}/{v}/ask", seen=look(a, v)["version"]); assert "within the hour" in told(desk, f"{LIST}/{v}/move", seen=look(a, v)["version"], day=TODAY, start="10:30", end="12:30", why="The patient asked", tell="yes").lower()

def test_two_cancellations_get_four_answers_each_and_they_differ(a, desk, take):
    """HH-605. What's owed, whether it can move, the payment and the open time. The counts are taken again here from the visits."""
    from faith.engine.lines import book
    out = []; visits = stood(a, "visits")
    def week(v):
        b = look(a, v); p, ag = engine.chart(a, b["patient"]); w = next((w for w in book(p, ag).eps[-1].plan.get(b["discipline"], ()) if w[0].isoformat() <= TODAY <= (w[0] + timedelta(6)).isoformat() and w[1]), None)
        if not w: return None
        z = (w[0] + timedelta(6)).isoformat(); mine = [x for k, x in visits.items() if x["patient_id"] == b["patient"] and x["discipline"] == b["discipline"] and w[0].isoformat() <= x["date"] <= z and k != v]; made, ahead = (sum(x["status"] == s for x in mine) for s in ("done", "scheduled")); return w[1], made, ahead
    def another(disc): return next(v for v in iter(lambda: take(day=TODAY, discipline=disc), 0) if (week(v) or (0, 0, 0))[2])          # one with another visit still to come that week
    for v in (another("SN"), another("PT")):
        put_time(desk, a, v, "14:00", "16:00"); told(desk, f"{LIST}/{v}/answer", seen=look(a, v)["version"], said="can't", who="patient", how="On the phone"); b = look(a, v); assert b["state"] == "canceled"
        t = text(main_(desk, f"{LIST}/{v}/change")).split("If this visit is off")[1]; four = re.split(r"The care that's still owed|Whether it can move|Payment|The open time|Other visits that day|Find someone", t)[1:5]; assert len(four) == 4 and all(len(x) > 20 for x in four); out.append(four)
        want, made, ahead = week(v); owed = max(want - made - ahead, 0)
        assert f"asks for {want} " in four[0] and f"{made or 'None'} made, {ahead or 'no'} other" in four[0] and f"{owed or 'none'} {'is' if owed == 1 else 'are'} still owed" in four[0], (v, four[0])
        assert "$" not in t          # no amount is stated, because nobody on this page can prove one
    assert all(x != y for x, y in zip(*out)) or out[0][0] != out[1][0] and out[0][3] != out[1][3]

# ---- Sending

def test_when_one_company_is_down_the_other_carries_it_once(a, desk, take):
    """HH-609."""
    v = take(texts=True, day="2026-05-26"); put_time(desk, a, v, "10:00", "12:00")
    try: down(a, "Marlow Phone (made up)"); assert "It went" in told(desk, f"{LIST}/{v}/ask", seen=look(a, v)["version"])
    finally: down(a)
    key = talk(a, v)[0]["key"]; assert [r["service"] for r in rows(a, "select service from outside where key = %s", key)] == ["Second Line (made up)"]; told(desk, f"{LIST}/{v}/ask", seen=look(a, v)["version"]); assert len(rows(a, "select 1 from outside where key = %s", key)) == 1 and len(talk(a, v)) == 1

def test_two_hundred_messages_wait_out_four_hours_and_none_says_something_untrue(a, used):
    """HH-613. While they wait, visits move, patients answer by phone, stop the texts, go to the hospital, and time runs out."""
    boss = Person(a, "cody", a["founder_password"]); l = [(k, b) for k, b in sorted(every(a).items()) if b["status"] == "scheduled" and "A text" in b["ways"] and b["patient"] not in used and not b["asked"] and not b["answers"] and not b["window"]][:200]; assert len(l) == 200; keys = {}; hours = [("10:00", "12:00"), ("12:00", "14:00"), ("13:00", "15:00"), ("15:00", "17:00")]; old = {}
    try:
        down(a, "Marlow Phone (made up)", "Second Line (made up)")
        for i, (v, b) in enumerate(l):
            s, e = hours[i % 4]
            with line.as_line(a) as c: line.set_window(c, v, f"{b['date']}T{s}", f"{b['date']}T{e}"); keys[v], _ = line.ask(a, c, dict(person_id="EMP-095", name="Sylvia Tidewell", role="Scheduler"), v)
            with line.as_line(a) as c: did, _ = line.go(a, c, keys[v]); assert did in ("waiting", "hold"), did
        assert not rows(a, "select 1 from outside where key = any(%s)", list(keys.values()))
        gone = {}
        for i, (v, b) in enumerate(l):          # four hours of an ordinary Monday
            with line.as_line(a) as c:
                if i % 10 == 1: line.set_window(c, v, f"{b['date']}T16:00", f"{b['date']}T18:00"); gone[v] = "moved"
                elif i % 10 == 3: store.put(c, "visits", v, dict(status="missed", missed_reason="Patient asked to skip"), b["patient"], why="Taken off"); gone[v] = "off"
                elif i % 10 == 5: line.say_yes(c, b["patient"], v, line.visit_facts(c, v, b["patient"])["version"], "patient", "The patient", "Yes", "On the phone"); gone[v] = "answered"
                elif i % 10 == 7: store.put(c, "contact", f"contact-{b['patient']}", dict(state="stopped"), b["patient"], why="Stopped the texts"); gone[v] = "stopped"
        rows(a, "update agency_clock set now_at = %s", NOW + timedelta(hours=4)); down(a); said = told(boss, f"{OUTBOX}/again"); now = (NOW + timedelta(hours=4)).isoformat()
        made = {k: x for k, x in stood(a, "conversation").items() if k in keys.values()}; visits = stood(a, "visits"); went = [v for v in keys if made[keys[v]].get("sent_at")]; assert went and f"{len(went)} went" in said, said; stopped = {b["patient"] for v, b in l if gone.get(v) == "stopped"}
        for v, b in l:
            m, x = made[keys[v]], visits[v]
            if v not in went: assert (m["about"].get("held") or {}).get("why"), v; continue
            when = lambda t: str(int(t[11:13]) % 12 or 12); assert v not in gone and b["patient"] not in stopped and x["status"] == "scheduled" and x["planned_start"] > now and f"{when(x['planned_start'])} and {when(x['planned_end'])}" in m["words"], (v, gone.get(v), m["words"])
        assert len(rows(a, "select key from outside where key = any(%s)", list(keys.values()))) == len(went); assert Counter(made[keys[v]].get("sent_at") is None for v in gone) == {True: len(gone)}
        q = text(page(boss, f"{OUTBOX}?where=dropped&all=1")); assert {why(a, keys[v]) for v in gone if gone[v] == "answered" and visits[v]["planned_start"] > now and l[0]} & {"They already answered about this visit"} and "They already answered about this visit" in q and "The visit changed after this was written" in q; told(boss, f"{OUTBOX}/again"); assert len(rows(a, "select key from outside where key = any(%s)", list(keys.values()))) >= len(went)
    finally: down(a); rows(a, "update agency_clock set now_at = %s", NOW); used |= {b["patient"] for _, b in l}

def test_times_that_were_taken_while_a_text_waited_dont_go_out(a, desk, take):
    """HH-613. An offer is only true while its times are open."""
    v = take(texts=True, day=TODAY); put_time(desk, a, v, "14:00", "16:00"); b = look(a, v); slots = html.unescape("\n".join(re.findall(r'name="t" value="([^"]+)"', page(desk, f"{LIST}/{v}/change")))).split("\n")
    try:
        down(a, "Marlow Phone (made up)", "Second Line (made up)"); assert "companies are down" in desk_offer(desk, v, b["version"], slots); s, e = slots[0].split("/")
        with line.as_line(a) as c: store.put(c, "visits", f"{b['patient']}-X1", dict(visit_id=f"{b['patient']}-X1", patient_id=b["patient"], episode=1, day=1, visit_type="NURSE", also=[], discipline="SN", role=b["role"], staff_id=b["staff"], date=s[:10], status="scheduled", made_up=True, planned_start=s, planned_end=s[:11] + f"{int(s[11:13]) + 1:02d}:45"), b["patient"], "North", why="Something else came up")
        down(a); assert "isn't open any more" in told(desk, f"{OUTBOX}/{talk(a, v)[-1]['key']}/send"); assert not talk(a, v)[-1].get("sent_at") and "One of those times isn't open any more" in text(main_(desk, f"{OUTBOX}?pick={talk(a, v)[-1]['key']}"))
    finally: down(a)

def test_a_text_with_no_receipt_goes_another_way_once(a, desk, take):
    """HH-612. Delivered, picked up and answered stay apart, and calling instead ends the texts about it."""
    v = take(texts=True, day=TODAY); pid = look(a, v)["patient"]; put_time(desk, a, v, "14:00", "16:00")
    try: rows(a, "update practice set body = body || %s::jsonb", json.dumps(dict(off=[pid]))); assert "hasn't said it got there" in told(desk, f"{LIST}/{v}/ask", seen=look(a, v)["version"])
    finally: rows(a, "update practice set body = body - 'off'")
    key = talk(a, v)[0]["key"]; t = text(main_(desk, f"{OUTBOX}?pick={key}")); assert "Check receipt" in t and "Call instead" in t and "Reached the phone" not in t.split("1 attempt")[1] and look(a, v)["state"] != "asked"
    said = told(desk, f"{LIST}/{v}/call", seen=look(a, v)["version"], n="0", instead=key); assert "picked up" in said; t = text(main_(desk, f"{OUTBOX}?pick={key}")); assert "Called instead" in t and "Call instead" not in t, t; assert look(a, v)["state"] == "asked"          # somebody picked up. That still isn't an answer
    ladder = text(re.search(r'<dialog id="attempt".*?</dialog>', page(desk, f"{OUTBOX}?pick={key}"), re.S)[0]); assert re.search(r"Delivered Nothing on file Not proved", ladder) and re.search(r"Sent .*? 9:40 AM", ladder)

def test_ten_nurses_call_and_no_patient_sees_a_nurses_number(a, used):
    """HH-545 and HH-623. The agency's number shows on every call. What's kept is who called, when and whether anybody picked up."""
    by = defaultdict(list); [by[b["staff"]].append((k, b)) for k, b in sorted(every(a).items()) if b["role"] == "RN" and b["status"] == "scheduled" and "A text" in b["ways"]]; ten = sorted(by.items(), key=lambda x: (-len(x[1]), x[0]))[:10]; own = {k: x["phone"] for k, x in stood(a, "staff").items()}; n = 0; folk = stood(a, "patients")
    for who, l in ten:
        p = person(a, who)
        for v, b in l[:5]:
            t = page(p, f"{LIST}?pick={v}"); assert own[who] not in t and folk[b["patient"]]["phone"] not in t; said = told(p, f"{LIST}/{v}/call", seen=b["version"], n=str(sum(q["way"] == "voice" for q in b["asked"]))); assert "picked up" in said, (v, b, said); n += 1; c = [x for x in talk(a, v) if x["about"]["way"] == "voice"][-1]
            assert c["about"]["shows"] == line.PHONE != own[who] and own[who] not in json.dumps(c) and c["words"] is None; e = [r["b"] for r in rows(a, "select body b from record where source = 'communication-event' and body->>'thread' = %s", c["key"])]; assert e and all(set(x["proof"] or {}) <= {"says", "receipt", "company", "why"} for x in e)
    assert n >= 40, n
    for u in (LIST, f"{LIST}/{v}/change", OUTBOX): assert not re.search(r"<textarea|<audio|transcript|type=\"text\"", main_(p, u), re.I), u          # nowhere to write what was said on a call

def test_numbers_that_need_a_look_are_found_and_given_away_once(a, desk):
    """HH-612. A landline can't take a text and a number that changed hands isn't theirs any more."""
    b = every(a); near = {x["patient"] for x in b.values() if x["status"] == "scheduled" and x["branch"] == "North"}; folk, checks = stood(a, "patients"), {}
    for x in sorted(stood(a, "phone-number-checks").values(), key=lambda x: x["checked"]): checks[x["patient_id"]] = x
    want = {k for k in near if k in checks and (checks[k].get("changed_hands") or checks[k]["kind"] == "Landline" and folk[k].get("phone_kind") != "Landline")}; t = page(desk, f"{OUTBOX}?all=1"); got = set(re.findall(r"/communications/delivery/number/([\w-]+)", t)); assert want and got == want
    k = sorted(want)[0]; assert "has it now" in told(desk, f"{OUTBOX}/number/{k}") and "already has it" in told(desk, f"{OUTBOX}/number/{k}"); job = stood(a, "promise", k)[f"NUMBER-{k}"]; assert job["has_it"] and k not in re.findall(r"/communications/delivery/number/([\w-]+)", page(desk, f"{OUTBOX}?all=1"))

# ---- Two people, and who may do what

def test_two_people_pressing_at_once_never_double_anything(a, desk, take):
    x, y = desk, as_(a, "Patient care manager", "North"); v = take(texts=True, day=TODAY); n = look(a, v)["version"]
    said = both(lambda: told(x, f"{LIST}/{v}/time", seen=n, start="13:00", end="15:00"), lambda: told(y, f"{LIST}/{v}/time", seen=n, start="15:00", end="17:00")); assert sorted(s[:5] for s in said) == ["Saved", "This "] and look(a, v)["version"] == n + 1
    n += 1; said = both(lambda: told(x, f"{LIST}/{v}/ask", seen=n), lambda: told(y, f"{LIST}/{v}/ask", seen=n)); assert len(talk(a, v)) == 1 and len(rows(a, "select 1 from outside where key = %s", talk(a, v)[0]["key"])) == 1
    said = both(lambda: told(x, f"{LIST}/{v}/call", seen=n, n="0"), lambda: told(y, f"{LIST}/{v}/call", seen=n, n="0")); assert sorted("called while" in s for s in said) == [False, True] and sum(c["about"]["way"] == "voice" for c in talk(a, v)) == 1
    d = dict(seen=n, said="yes", who="patient", how="On the phone"); said = both(lambda: told(x, f"{LIST}/{v}/answer", **d), lambda: told(y, f"{LIST}/{v}/answer", **d)); assert sorted("already written down" in s for s in said) == [False, True] and len([c for c in stood(a, "confirmation").values() if c["visit"] == v]) == 1
    who = rows(a, "select person_id from person where role = 'Patient care manager' and branch = 'North' and active order by person_id")[1]["person_id"]; said = both(lambda: told(x, f"{LIST}/{v}/give", to=who, limit="reply-today"), lambda: told(y, f"{LIST}/{v}/give", to=who, limit="reply-today")); assert sorted("already has it" in s for s in said) == [False, True] and len([j for j in stood(a, "promise").values() if (j.get("problem") or {}).get("visit") == v]) == 1

def test_a_missed_visit_gets_a_call_and_nobody_calls_after_a_death(a, desk, take):
    def put(src, key, pid, **new):
        with line.as_line(a) as c: store.put(c, src, key, new, pid, why="A test")
    v, x = take(2, texts=True, day=TODAY); pid, pid2 = look(a, v)["patient"], look(a, x)["patient"]; put("visits", v, pid, status="missed", missed_reason="No answer at the door"); b = look(a, v); folk = stood(a, "patients"); assert b["state"] == "no door" and f"Call {folk[pid]['first']}" in receipt(desk, v)
    told(desk, f"{LIST}/{v}/call", seen=b["version"], n="0"); assert [c["about"]["way"] for c in talk(a, v)] == ["voice"]; assert "already made" in told(desk, f"{LIST}/{v}/ask", seen=b["version"])
    put_time(desk, a, x, "13:00", "15:00"); put("patients", pid2, pid2, status="Died 2026-05-24"); b = look(a, x); t = receipt(desk, x); assert b["state"] == "died" and f"Call {folk[pid2]['first']}" not in t and "Ask by text" not in page(desk, f"{LIST}?pick={x}")
    for w, d in (("ask", {}), ("call", dict(n="0"))): said = told(desk, f"{LIST}/{x}/{w}", seen=b["version"], **d); assert "died" in said, (w, said)
    with line.as_line(a) as c: k, _ = line.queue(a, c, pid2, "visit", "A test", dict(direction="Out", kind="visit", group="Routine", visit=x, version=b["version"]), None, "A test")
    with line.as_line(a) as c: line.go(a, c, k)
    assert why(a, k) == "The patient died" and not [c for c in talk(a, x) if c.get("sent_at")]; t = main_(desk, f"{OUTBOX}?where=dropped&pick={k}"); assert "The patient died" in text(t) and f"{x}/call" not in t

def test_who_may_see_it_and_who_may_change_it(a, desk, take):
    v = take(day=TODAY, role="RN"); b = look(a, v); bill = as_(a, "Biller"); t = page(bill, LIST); assert "Visit confirmations" in t and not re.search(r'<form[^>]*method="post"[^>]*communications', t); assert bill.get(OUTBOX).status_code == 403 and bill.post(f"{OUTBOX}/again").status_code == 403
    for w, d in (("time", dict(start="13:00", end="15:00")), ("ask", {}), ("call", {}), ("answer", dict(said="yes", who="patient", how="On the phone")), ("clinician", dict(said="yes")), ("nudge", {}), ("give", {}), ("move", {}), ("offer", {}), ("agreed", {})): assert bill.post(f"{LIST}/{v}/{w}", seen=b["version"], **d).status_code == 403, w
    south = as_(a, "Scheduler", "South"); folk = stood(a, "patients")[b["patient"]]; t = page(south, f"{LIST}?day=all&pick={v}"); assert v not in picks(t) and f"{folk['first']} {folk['last']}" not in t; assert "isn't one you can see" in told(south, f"{LIST}/{v}/time", seen=b["version"], start="13:00", end="15:00"); assert south.get(f"{LIST}/{v}/change").status_code == 404
    team = {r["staff_id"] for r in rows(a, "select staff_id from care_team where patient_id = %s", b["patient"])} - {b["staff"]}; mate = next((r["person_id"] for r in rows(a, "select person_id from person where role = any(%s) and person_id = any(%s) order by 1", ["RN", "LPN", "PT", "PTA"], list(team))), None)
    if mate: p = person(a, mate); assert p.post(f"{LIST}/{v}/time", seen=b["version"], start="13:00", end="15:00").status_code == 403 and p.post(f"{LIST}/{v}/clinician", seen=b["version"], said="yes").status_code == 403
    assert look(a, v)["version"] == b["version"] and not look(a, v)["answers"]
    assert "Saved" in told(person(a, b["staff"]), f"{LIST}/{v}/time", seen=b["version"], start="13:00", end="15:00")          # the clinician on it picks their own

def test_saving_the_days_times_keeps_a_window_and_two_windows_can_share_an_hour(a, desk, used):
    """The schedule and this list write the same visit, so one can't quietly undo the other."""
    days = defaultdict(list); [days[b["staff"]].append(k) for k, b in sorted(every(a).items()) if b["date"] == "2026-05-27" and b["branch"] == "North" and b["state"] == "not asked" and b["role"] == "AIDE" and not b["window"] and b["patient"] not in used]; who, (x, y, *_) = next((k, v) for k, v in days.items() if len(v) >= 2 and look(a, v[0])["patient"] != look(a, v[1])["patient"]); used |= {look(a, v)["patient"] for v in (x, y)}
    put_time(desk, a, x, "10:00", "12:00"); said = put_time(desk, a, y, "11:00", "13:00"); assert "planned for then" not in said; t = text(page(desk, f"/operations/schedule?day=2026-05-27&who={who}")); assert "Two visits at once" not in t; n = look(a, x)["version"]
    told(desk, "/operations/times", staff=who, day="2026-05-27", **{f"t_{x}": "10:00", f"t_{y}": "14:00"}); assert look(a, x)["version"] == n and look(a, x)["window"][1].endswith("12:00") and look(a, y)["window"][0].endswith("14:00")
    put_time(desk, a, x, "14:00", "14:45"); assert "Two visits at once" in text(page(desk, f"/operations/schedule?day=2026-05-27&who={who}"))
