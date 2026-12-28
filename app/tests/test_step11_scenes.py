"""Step 11, the eight points that need a staged scene (specs/25), and the page where Cody can start each one. HH-691 is the chart going down at seven in the morning.
HH-692 is staged in test_step11_leaving.py, HH-642 and HH-643 in test_step4_app.py and test_step4_field.py, HH-637 in test_step4_field.py, HH-719 in test_step1.py, and HH-705 in test_step9_office.py and test_step9_growth.py."""
import html, json, os, re
from urllib.parse import unquote
import pytest
from datetime import datetime, timedelta
from conftest import Person
from device import Device, GOOD
from faith import adapt, db, engine, field, scenes
from faith.adapt import chart, model
from faith.areas.scenes import ALL
from faith.engine import visits as V

DAY = "2026-04-22"
ROOT = os.path.join(os.path.dirname(__file__), "..", "..", "data", "made-up-agency")
START = {}
WORDS = dict(AIDE=["Bath: done", "Patient signed"], SN=GOOD["SN"])
def rows(a, q, *v):
    with db.connect(a, "owner") as c: return c.execute(q, v).fetchall()
def seen(a, q, *v):
    """The same question through FAITH's own eyes, so what the chart said while it wasn't answering, and what's set aside, stays out."""
    with db.as_person(a, rows(a, "select person_id from person where role = 'Founder'")[0]["person_id"]) as c: return c.execute(q, v).fetchall()
def person(a, pid): return Person(a, rows(a, "select login from person where person_id = %s", pid)[0]["login"], a["staff_password"])
def hours():
    """The hours the vendor gave, from its own notice."""
    n = next(x for x in map(json.loads, open(os.path.join(ROOT, "operations", "vendor-notices.jsonl"), encoding="utf-8")) if x["date"] == DAY); m = re.search(r"down (\d\d:\d\d) to (\d\d:\d\d)", n["notice"]); return m[1], m[2]
def whole(d, vid, start, end):
    """One visit from the door to the signature, by whoever has it, whatever kind it is. Gives back the signature's number."""
    v = d.v[vid]; at = lambda t: t + ":00"; put = lambda what, t, **b: d.out.append(dict(uid=f"{d.name}-{what}-{vid}-{next(d.n):04}", kind=what, visit=vid, at=at(t), body=b)) or d.out[-1]["uid"]
    put("arrive", start); e = [dict(n=i + 1, uid=put("entry", start, text=t, how="type"), at=at(start), text=t) for i, t in enumerate(WORDS.get(v["discipline"], GOOD["PT"]))]
    f = adapt.draft(e, {}, v["ask"]); two = {k: y for q in f["two"] for k, y in ((q["key"], q["values"][0]), (q["key"] + " as of", q["about"]))}; say = dict(picked=two, placed={f"{x['n']}:{x['from']}": "narrative" for x in f["unsorted"]}); f = adapt.draft(e, say, v["ask"]); have = {l["section"] for l in f["lines"]}
    say["not_done"] = {x["section"]: "Not needed today" for x in f["sections"] if x["section"] not in have or x["asks"]}; say["opened"] = {x["section"]: at(end) for x in adapt.draft(e, say, v["ask"])["sections"]}; f = adapt.draft(e, say, v["ask"]); assert not f["left"], (vid, v["type"], f["left"])
    if v["scored"]: put("scores", start, items=dict.fromkeys(V.ITEM, 4))
    u = put("version", end, entries=[dict(n=x["n"], uid=x["uid"]) for x in e], changes_from=None, decided=say); s = put("sign", end, version=u, checksum=field.checksum(f["lines"])); put("leave", end); return u, s

@pytest.fixture(scope="module")
def cody(a):
    p = Person(a, "cody", a["founder_password"]); p.post("/clock", day="2026-06-15", time="23:59")
    with db.as_person(a, "CODY") as c: START["place"] = c.execute("select save_place('Before these tests') n").fetchone()["n"]
    yield p; p.post("/chart-feed", on="yes"); p.post("/clock", day="2026-06-15", time="23:59")

def test_HH_691_the_chart_goes_down_at_seven_and_every_clinician_finishes_the_day(a, cody):
    off, back = hours(); cody.post("/clock", day=DAY, time=off); cody.post("/chart-feed", on=""); assert rows(a, "select chart_stopped t from agency_clock")[0]["t"].isoformat() == f"{DAY}T{off}:00"
    day = rows(a, "select record_key k, max(patient_id) pid, merged(body order by known_at, part_id) b from part where source = 'visits' and known_at <= %s group by 1 having merged(body order by known_at, part_id)->>'date' = %s and merged(body order by known_at, part_id)->>'status' = 'scheduled'", f"{DAY}T{off}", DAY); assert len(day) > 100
    says = {r["k"]: r["b"] for r in rows(a, "select record_key k, merged(body order by known_at, part_id) b from part where source = 'visits' and known_at <= %s group by 1", f"{DAY}T{back}")}; b0 = lambda k: says[k]
    folk = {r["k"]: r["b"] for r in rows(a, "select record_key k, merged(body order by known_at, part_id) b from part where source = 'patients' and known_at <= %s group by 1", f"{DAY}T{off}")}
    risky = {}
    for r in rows(a, "select patient_id pid, merged(body order by known_at, part_id) b from part where source = 'medicines' and known_at <= %s group by record_key, patient_id", f"{DAY}T{off}"):
        if not r["b"].get("stopped") and any(n in r["b"]["medicine"].lower() for n in ("apixaban", "warfarin", "insulin", "hydrocodone")): risky.setdefault(r["pid"], set()).add(r["b"]["medicine"])
    cody.post("/clock", day=DAY, time="15:20"); people = {}
    for v in day: people.setdefault(v["b"]["staff_id"], []).append(v)
    # every clinician's phone has the day, with each fact and its age, and nothing the chart learned since
    devices, made, blocked = {}, {}, {}
    for who, l in people.items():
        d = devices[who] = Device(person(a, who)); p = d.pack; assert p["chart"]["down"] == f"{DAY}T{off}" and p["chart"]["heard"] == f"{DAY}T{off}"; aide = p["me"]["role"] == "AIDE"
        assert {v["k"] for v in l} <= set(d.v), who
        for v in l:
            s = p["safety"][v["pid"]]; f = folk[v["pid"]]; assert s["allergies"] == f["allergies"] and s["address"] == f["address"] and s["allergies_at"] <= f"{DAY}T{off}" and s["address_at"] <= f"{DAY}T{off}" and d.v[v["k"]]["status"] == "scheduled"
            assert s["risky"] is None if aide else risky.get(v["pid"], set()) <= {m["words"] for m in s["risky"]} and all(m["at"] <= f"{DAY}T{off}" for m in s["risky"])
    # they make every visit that falls in those hours. Three go another way than the chart will say
    due = [v for v in day if b0(v["k"])["status"] == "done"]; odd = {}
    for v in due:
        d = devices[v["b"]["staff_id"]]; b = b0(v["k"]); start, end = b["start"], b["end"]
        if not d.v[v["k"]]["may_open"]: blocked[v["k"]] = d.v[v["k"]]["why_not"]; continue
        if len(odd) < 3 and d.pack["me"]["role"] in ("RN", "PT"): start = (datetime.fromisoformat(start) + timedelta(minutes=7)).isoformat(timespec="minutes"); odd[v["k"]] = (start, b["start"])
        made[v["k"]] = (d, *whole(d, v["k"], start, end))
    assert len(made) > 60 and all(blocked.values())
    for d in devices.values():
        if d.out: d.sync(); assert not d.out, [d.last[e["uid"]] for e in d.out][:2]
    note = lambda: seen(a, "select body->>'visit_id' v, count(*) n from record where source = 'documents' and body->>'kind' like 'Visit note%%' and body->>'visit_id' = any(%s) group by 1", [v["k"] for v in day])
    assert {r["v"]: r["n"] for r in note() if r["v"] in made} == dict.fromkeys(made, 1)
    # the chart comes back at the hour the vendor gave. What agrees is matched, and a person has the rest
    cody.post("/clock", day=DAY, time=back); cody.post("/chart-feed", on="yes"); o = rows(a, "select body b from record where source = 'outage' order by last_known desc limit 1")[0]["b"]; got = {r["b"]["visit"]: r["b"] for r in seen(a, "select body b from record where source = 'outage-match'")}
    assert (o["from"], o["to"]) == (f"{DAY}T{off}", f"{DAY}T{back}") and set(got) == set(made) and {k for k, b in got.items() if b["state"] == "open"} == set(odd) and all(got[k]["differs"] == ["start"] for k in odd) and sum(o["matched"].values()) == len(made)
    cody.post("/clock", day="2026-04-24", time="23:00"); engine.ensure(a)
    after = {r["k"]: r["b"] for r in seen(a, "select record_key k, body b from record where source = 'visits' and record_key = any(%s)", [v["k"] for v in day])}
    assert len(after) == len(day) and {b["status"] for b in after.values()} <= {"done", "missed"} and all(after[k]["status"] == "done" for k in made)          # nothing is missing
    assert all(r["n"] == 1 for r in note()) and {r["v"] for r in note()} >= {k for k, b in after.items() if b["status"] == "done" and k in made}          # and nothing is there twice
    twice = seen(a, "select body->>'visit_id' v, count(*) n from record where source = 'electronic-visit-verification' and body->>'visit_id' = any(%s) group by 1 having count(*) > 1", [v["k"] for v in day]); assert not twice

def matches(a): return {r["k"]: r["b"] for r in seen(a, "select record_key k, body b from record where source = 'outage-match'")}
def role(a, r, branch): return Person(a, rows(a, "select login from person where role = %s and branch = %s and active order by person_id limit 1", r, branch)[0]["login"], a["staff_password"])
def words_on(p, u): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style|template).*?</\1>", "", p.text(u)))))
def said(r): return next((unquote(v.split("=", 1)[1].split(";")[0]) for v in r.headers.getlist("Set-Cookie") if v.startswith("faith_said=")), "")

def test_HH_691_a_person_settles_what_doesnt_match_and_only_once(a, cody):
    """Whichever side is right, the other is set aside and nobody has to do it twice. Runs after the outage above."""
    open_ = {k: b for k, b in matches(a).items() if b["state"] == "open"}; assert len(open_) == 3
    branch = lambda b: rows(a, "select branch from part where patient_id = %s and branch is not null limit 1", b["patient"])[0]["branch"]
    (k1, b1), (k2, b2), (k3, b3) = open_.items(); m = role(a, "Patient care manager", branch(b1)); mine = [k for k, b in open_.items() if branch(b) == branch(b1)]
    assert f"{len(mine)} visit{'' if len(mine) == 1 else 's'} say{'s' if len(mine) == 1 else ''} two different things" in words_on(m, "/notifications"); page = words_on(m, "/operations/downtime"); assert f"{len(mine)} visit{'' if len(mine) == 1 else 's'} to settle" in page and "Differs: arrived." in page
    start = lambda b: seen(a, "select body b from record where source = 'visits' and record_key = %s", b["visit"])[0]["b"]["start"]; nurse = role(a, "RN", branch(b1)); r = nurse.post("/operations/downtime/settle", key=k1, keep="here"); assert r.status_code == 403 and matches(a)[k1]["state"] == "open"          # a nurse sees the day and settles nothing
    assert "1 visit settled" in said(m.post("/operations/downtime/settle", key=k1, keep="here", why="Asked her")) and start(b1) == b1["here"]["start"] != b1["chart"]["start"]
    m2 = role(a, "Patient care manager", branch(b2)); assert "1 visit settled" in said(m2.post("/operations/downtime/settle", key=k2, keep="chart")) and start(b2) == b2["chart"]["start"] != b2["here"]["start"]
    late = said(m2.post("/operations/downtime/settle", key=k2, keep="here")); assert "already settled that one" in late and "visit settled" not in late and start(b2) == b2["chart"]["start"] and matches(a)[k2]["kept"] == "chart"
    assert "Tick the visits" in said(m2.post("/operations/downtime/settle", keep="here")) and "Say which one" in said(m2.post("/operations/downtime/settle", key=k3)) and matches(a)[k3]["state"] == "open"
    notes = seen(a, "select count(*) n from record where source = 'documents' and body->>'visit_id' = any(%s) and body->>'kind' like 'Visit note%%'", [b1["visit"], b2["visit"]])[0]["n"]; assert notes == 2          # the signed note stays, whoever was right about the clock

def test_HH_691_each_job_sees_its_own_part_of_it(a, cody):
    """The aide has the allergies and never the medicines. Billing and the family have no page about it."""
    cody.post("/clock", day=DAY, time="07:10"); cody.post("/chart-feed", on=""); engine.ensure(a)
    one = {r: seen(a, "select body->>'staff_id' s from record join person p on p.person_id = body->>'staff_id' where source = 'visits' and body->>'date' = %s and p.role = %s limit 1", DAY, r)[0]["s"] for r in ("RN", "AIDE")}
    aide, nurse = words_on(person(a, one["AIDE"]), "/operations/downtime"), words_on(person(a, one["RN"]), "/operations/downtime"); assert "My visits today" in aide and "Your job doesn't open medicines" in aide and "Your job doesn't open medicines" not in nurse and "hasn't answered since" in aide and "hasn't answered since" in nurse
    boss = role(a, "Branch manager", "South"); page = words_on(boss, "/operations/downtime"); here = {r["n"] for r in seen(a, "select distinct p.body->>'last' n from record v join record p on p.source = 'patients' and p.record_key = v.patient_id where v.source = 'visits' and v.body->>'date' = %s and v.branch = 'South'", DAY)}; assert here and all(n in page for n in here)
    sched = words_on(role(a, "Scheduler", "North"), "/operations/downtime"); assert "Today's visits" in sched and "Your job doesn't open medicines" in sched
    bill = Person(a, rows(a, "select login from person where role = 'Billing lead' and active limit 1")[0]["login"], a["staff_password"]); assert bill.get("/operations/downtime").status_code in (200, 403)
    for path in ("/", "/list/visits", "/operations/schedule"): assert "The chart hasn't answered since Apr 22, 7:10 AM" in words_on(boss, path), path
    assert "Nothing here right now" not in page and "Nobody has a visit" not in page; cody.post("/chart-feed", on="yes")

def test_HH_691_a_note_signed_while_its_down_goes_once_when_its_back(a, cody, monkeypatch):
    """By an approved connection. It waits, says why, goes by itself, and a second outage never sends it again."""
    monkeypatch.setattr(chart, "route", lambda s: "approved connection"); cody.post("/clock", day="2026-06-16", time="07:45"); cody.post("/chart-feed", on="")
    v = next(v for v in coming(a, 40) if v["b"]["visit_type"] == "NURSE"); d = Device(person(a, v["b"]["staff_id"])); u, s = whole(d, v["id"], "2026-06-16T09:00", "2026-06-16T09:40"); d.sync(); assert d.last[s]["chart_state"] == "waiting" and "isn't answering" in d.last[s]["proof_of_arrival"]["why"]
    sent = lambda: rows(a, "select count(*) n from outside where service = 'chart' and key = %s", u)[0]["n"]; assert sent() == 0
    cody.post("/chart-feed", on="yes"); got = seen(a, "select body b from record where source = 'note-version' and record_key = %s", u)[0]["b"]; assert got["chart_state"] == "arrived" and got["proof_of_arrival"]["chart_number"] and sent() == 1
    cody.post("/chart-feed", on=""); cody.post("/chart-feed", on="yes"); d.out = [dict(uid="again-after-0001", kind="again", visit=v["id"], at="2026-06-16T10:00", body=dict(version=u))]; d.sync(); assert sent() == 1

# ---- HH-650, the drafter stops in the middle of twenty visits

def coming(a, n, day="2026-06-16"):
    """That day's visits nobody has started here."""
    return rows(a, "select record_key id, patient_id pid, merged(body order by known_at, part_id) b from part where source = 'visits' and known_at <= (select now_at from agency_clock) and patient_id in (select patient_id from part where source = 'visits' and day = %s) group by 1, 2 having merged(body order by known_at, part_id)->>'date' = %s and merged(body order by known_at, part_id)->>'status' = 'scheduled' and merged(body order by known_at, part_id)->>'visit_type' in ('NURSE','THERAPY','ASSIST','AIDE') and record_key not in (select visit from device_sent) order by 1 limit %s", day, day, n)
def practice(a, **what):
    with db.as_person(a, "CODY") as c: c.execute("select set_practice(%s)", (json.dumps(what),))
SAYS = dict(SN=["Blood pressure 138/76, pulse 82, breathing 18, temperature 98.2, oxygen 95%", "Lungs clear. No swelling in the legs. The pain is 2 of 10", "Taught the low salt meal plan. She could say back all three points", "Better than last visit. Next visit: check her weight again", "Patient signed"],
    PT=["Blood pressure 128/72, pulse 78, breathing 16, temperature 98.0, oxygen 97%", "Walked 120 feet with a walker and standby help, 90 feet last week", "Worked on the stairs with one rail and corrected the step pattern", "Progress toward the goal since the last visit. Next: add the porch step", "Patient signed"], AIDE=["Bath: done, and her hair too", "Skin care: done", "Patient signed"])
def asks(l): return sorted((x["kind"], x.get("section") or "") for x in l)

def test_HH_650_the_drafter_stops_in_the_middle_of_twenty_visits(a, cody):
    """All twenty finish and sign, what was already shortened stays, and everything missing is asked for the same as with no drafter at all."""
    cody.post("/clock", day="2026-06-16", time="07:45"); engine.ensure(a); practice(a, drafter="on"); going = []; todo = coming(a, 20); assert len(todo) == 20
    try:
        for i, v in enumerate(todo):
            d = Device(person(a, v["b"]["staff_id"]), f"phone{i}"); assert d.pack["drafting"]["on"] and "is on" in d.pack["drafting"]["says"]; vid = v["id"]; d.add("arrive", vid, 0); disc = d.v[vid]["discipline"]; l = SAYS.get(disc, SAYS["PT"]); e = d.text(vid, *l[:2]); u = d.add("version", vid, 5, entries=[dict(n=x["n"], uid=x["uid"]) for x in e], changes_from=None, decided={}); d.sync(); going.append((d, vid, l, e, u, d.last[u]))
        assert sum(len(g[5].get("short") or ()) for g in going) >= 20          # it really did shorten something before it stopped
        practice(a, drafter="stopped"); asked = 0
        for d, vid, l, e, u, first in going:
            ask = d.v[vid]["ask"]; more = [dict(n=len(e) + i + 1, uid=d.add("entry", vid, 10 + i, text=t, how="type"), at=d.at(10 + i), text=t) for i, t in enumerate(l[2:])]; every = e + more
            u2 = d.add("version", vid, 20, entries=[dict(n=x["n"], uid=x["uid"]) for x in every], changes_from=u, decided={}); d.sync(); got = d.last[u2]; plain = adapt.draft(every, {}, ask); assert asks(got["left"]) == asks(plain["left"]) and got["left"]; asked += 1; assert (got.get("short") or None) == (first.get("short") or None)
            none = {s["section"]: "Not needed today" for s in plain["sections"] if not s["n"]} | ({"interventions": "None today"} if any(x["kind"] == "need" for x in plain["left"]) else {}); u3, f = d.note(vid, every, base=u2, m=30, not_done=none); d.sync(); last = d.last[u3]; assert not last["left"]
            s = d.add("sign", vid, 40, version=u3, checksum=last["checksum"]); d.add("leave", vid, 45); d.sync(); assert d.last[s]["state"] == "kept", d.last[s]
            doc = seen(a, "select body b from record where source = 'documents' and body->>'visit_id' = %s", vid); text = doc[0]["b"]["text"]; assert len(doc) == 1 and all(x["text"] in text for x in first.get("short") or ()); d.refresh(); assert not d.pack["drafting"]["on"] and "is off" in d.pack["drafting"]["says"]
        assert asked == 20 and seen(a, "select count(*) n from record where source = 'note-version' and body->>'signed_by' is not null and body->>'visit' = any(%s)", [g[1] for g in going])[0]["n"] == 20
    finally: practice(a)

def test_HH_650_a_phone_that_showed_the_clinicians_own_words_signs_those(a, cody):
    """The note somebody read is the note they sign, whether or not a drafter shortened it at the office."""
    cody.post("/clock", day="2026-06-16", time="07:45"); practice(a, drafter="on")
    try:
        v = next(v for v in coming(a, 60) if v["b"]["visit_type"] == "NURSE" and v["b"]["role"] == "RN"); d = Device(person(a, v["b"]["staff_id"]), "own-words"); vid = v["id"]; d.add("arrive", vid, 0); e = d.text(vid, *SAYS["SN"]); u, n = d.note(vid, e); s = d.sign(vid, u, n); d.sync(); assert d.last[u]["short"] and d.last[s]["state"] == "kept", d.last[s]
        doc = seen(a, "select body b from record where source = 'documents' and body->>'visit_id' = %s", vid)[0]["b"]["text"]; assert "No swelling in the legs" in doc and "The pain is 2 of 10" in doc; ver = seen(a, "select body b from record where source = 'note-version' and record_key = %s", u)[0]["b"]; assert not ver["lines"].get("short")
        lines = {r["b"]["written_by"] for r in seen(a, "select body b from record where source = 'note-line' and record_key like %s", s + "-L%")}; assert lines == {"Clinician"}
        d2 = Device(d.p, "other"); assert not next(x for x in d2.v[vid]["versions"] if x["id"] == u).get("lines")
    finally: practice(a)
    wrong = d.add("sign", vid, 50, version=u, checksum="0" * 64); d.sync(); assert d.last[wrong]["state"] == "kept"          # it was signed already, and says so

# ---- The page where Cody starts each one

HERE = "/practice/scenes"
def sheet(a): return rows(a, "select body b from practice")[0]["b"]
def whole_agency(a):
    """Everything a scene could change, the way the agency sees it."""
    return dict(clock=rows(a, "select now_at, chart_stopped from agency_clock")[0], records=seen(a, "select source s, count(*) n, md5(string_agg(record_key || md5(body::text), '' order by record_key)) m from record group by 1 order by 1"), team=rows(a, "select count(*) n, md5(string_agg(staff_id || patient_id, '' order by staff_id, patient_id)) m from care_team"), people=rows(a, "select count(*) n from person where active"), sheet=sheet(a), limit=rows(a, "select tell_at, stop_at from ai_limit"))
@pytest.fixture(scope="module")
def as_it_was(a, cody):
    """What the tests above wrote is set aside, so each scene starts from the agency as Cody would find it."""
    with db.as_person(a, "CODY") as c: c.execute("select pg_advisory_xact_lock(727)"); c.execute("select go_to_place(%s)", (START["place"],))
@pytest.fixture
def tuesday(a, cody, as_it_was): cody.post("/clock", day="2026-06-16", time="07:30"); yield cody; "scene" in sheet(a) and cody.post(HERE + "/end")
def play(a, cody, key): r = cody.post(f"{HERE}/{key}/start"); assert r.status_code == 302 and r.headers["Location"].endswith(HERE), (r.status_code, said(r)); s = sheet(a).get("scene"); assert s and s["key"] == key, said(r); return s["got"]
def over(a, cody, was): r = cody.post(HERE + "/end"); assert "back where it was" in said(r); now = whole_agency(a); assert now == was, {k: (was[k], now[k]) for k in was if was[k] != now[k]}

def test_the_page_has_all_eight_and_names_a_test_that_exists(a, cody):
    spec = open(os.path.join(ROOT, "..", "..", "specs", "25-the-build-package.md"), encoding="utf-8").read().split("## Points that need a staged scene")[1].split("## ")[0]; want = re.findall(r"HH-\d+", spec); assert len(want) == 8 and {x[1] for x in ALL} == set(want)
    page = words_on(cody, HERE); here = os.path.dirname(__file__)
    for key, req, name, what, look, tests in ALL:
        assert name in page and what in page and all(l in page for l in look) and tests
        for t in tests: f, n = t.split(": "); assert f"def {n}(" in open(os.path.join(here, f), encoding="utf-8").read(), t; assert t in page
    assert HERE in cody.text("/practice")
def test_only_cody_opens_it_and_only_cody_starts_one(a, cody):
    for r in ("Administrator", "RN", "Scheduler", "Billing lead"):
        p = Person(a, rows(a, "select login from person where role = %s and active limit 1", r)[0]["login"], a["staff_password"]); assert p.get(HERE).status_code in (403, 404), r
        for u in ("/two/start", "/money/start", "/next", "/end"): assert p.post(HERE + u).status_code in (403, 404), (r, u)
    assert "scene" not in sheet(a) and "That isn't one of the scenes" in said(cody.post(HERE + "/nothing/start")) and "No scene is running" in said(cody.post(HERE + "/end")) and "no next part" in said(cody.post(HERE + "/next"))

def test_scene_two_devices(a, tuesday):
    was = whole_agency(a); got = play(a, tuesday, "two"); v = seen(a, "select body b from record where source = 'visits' and record_key = %s", got["visit"])[0]["b"]; heads = [r["b"] for r in seen(a, "select body b from record where source = 'note-version' and body->>'visit' = %s", got["visit"])]
    assert len(heads) == 2 and not any(h.get("signed_by") or h.get("picked_by") for h in heads) and "Two versions" in v["held"] and "two versions" in got["sign"] and "belongs to someone else" in got["pick"]; page = words_on(tuesday, HERE); assert got["pick"] in page and "Versions kept 2" in page and "Running" in page
    assert "already running" in said(tuesday.post(HERE + "/day/start")) and sheet(a)["scene"]["key"] == "two"          # one at a time
    d = Device(person(a, got["staff"])); d.add("pick", got["visit"], 71, version=got["versions"][1]); d.sync(); assert "Tablet" in words_on(tuesday, HERE); over(a, tuesday, was)

def test_scene_a_day_with_no_signal(a, tuesday):
    was = whole_agency(a); got = play(a, tuesday, "day"); assert len(got["visits"]) >= 2 and got["kept"] == got["sent"] == got["twice"] and not got["lost"]
    for vid, u in got["visits"]: assert seen(a, "select count(*) n from record where source = 'documents' and body->>'visit_id' = %s", vid)[0]["n"] == 1 and seen(a, "select body b from record where source = 'note-version' and record_key = %s", u)[0]["b"]["signed_by"]["person"] == got["staff"]
    who = rows(a, "select branch from person where person_id = %s", got["staff"])[0]["branch"]; page = words_on(tuesday, HERE); assert who == "West" and f"Signed and here {len(got['visits'])}" in page and "Nothing was written again" in page; over(a, tuesday, was)

def test_HH_637_the_way_in_fails_halfway_through_fifty_notes(a, tuesday):
    was = whole_agency(a); got = play(a, tuesday, "route"); keys = [n[0] for n in got["notes"]]; state = lambda: [seen(a, "select body b from record where source = 'note-version' and record_key = %s", k)[0]["b"] for k in keys]; copies = lambda: [r["n"] for r in rows(a, "select count(*) n from outside where service = 'chart' and key = any(%s) group by key", keys)]
    l = state(); assert len(set(keys)) == 50 and all(b["signed_by"] for b in l) and [b["chart_state"] for b in l] == ["arrived"] * 25 + ["stuck"] * 25 and all("stopped taking notes" in b["proof_of_arrival"]["why"] for b in l[25:]) and copies() == [1] * 25
    page = words_on(tuesday, HERE); assert "In the chart 25" in page and "Stuck 25" in page and "Copies the chart has 25" in page
    assert "Done" in said(tuesday.post(HERE + "/next")) and {b["chart_state"] for b in state()} == {"arrived"} and copies() == [1] * 50 and "route_down" not in sheet(a); assert "In the chart 50" in words_on(tuesday, HERE) and "no next part" in said(tuesday.post(HERE + "/next"))
    over(a, tuesday, was)

def test_scene_the_drafter_stops(a, tuesday):
    was = whole_agency(a); got = play(a, tuesday, "drafter"); assert len(got["visits"]) == 20 and all(v["asked"] and v["same"] and v["short"] == v["stays"] and not v["refused"] for v in got["visits"]) and sum(v["short"] for v in got["visits"]) >= 20 and "is on" in got["before"] and "is off" in got["after"]
    assert "Finished and signed 20" in words_on(tuesday, HERE) and sheet(a)["drafter"] == "stopped"; over(a, tuesday, was); assert "drafter" not in sheet(a)

def test_scene_ai_use_ends_by_itself_and_never_touches_the_real_month(a, tuesday):
    real = lambda: rows(a, "select coalesce(sum(cost), 0) n from ai_use where month = to_char(now(), 'YYYY-MM')")[0]["n"]; before, was = real(), whole_agency(a); got = play(a, tuesday, "money"); l = [(float(r["cost"]), r["result"]) for r in rows(a, "select cost, result from ai_use where month = %s order by use_id", got["month"])]
    assert [r for _, r in l] == ["made"] * 18 + ["stopped"] * 2 and sum(c for c, r in l if r == "made") == 90; told = [r["words"] for r in rows(a, "select words from notice where once_key like %s order by notice_id", f"%{got['month']}%")]; assert len(told) == 2 and "reached $75" in told[0] and "have stopped" in told[1]
    page = words_on(tuesday, HERE); assert "Calls made 18" in page and page.count("Made, and you're told") == 1 and real() == before and got["month"] not in tuesday.text("/ai") and got["own"] == got["lines"] > 0 and got["asks"]
    now = whole_agency(a); now["sheet"].pop("scene"); assert now == was; assert "Start it" in page and "End the scene" not in page          # nothing to end, so another can start
    with db.as_person(a, "CODY") as c: c.execute("select set_practice('{}')")

def test_scene_one_office_asks_for_anothers_patients(a, tuesday):
    was = whole_agency(a); got = play(a, tuesday, "office"); (_, n, found), *rest = got["tries"]; assert n == found > 5 and len(rest) == 4 and all(t[1] > 5 and t[2] == 0 for t in rest)
    with db.as_person(a, got["seats"][0]) as c: mine = {r["patient"] for r in c.execute("select * from office('referral-line')")}; assert mine and not mine & set(got["theirs"]) and not c.execute("select 1 from part limit 1").fetchone()
    page = words_on(tuesday, HERE); assert "Of the other office's patients it got 0" in page and "Ask for one there" in page
    door = tuesday.c.application.test_client(); t = door.get("/office/sign-in").get_data(as_text=True); csrf = re.search(r'name="csrf" value="([^"]+)"', t)[1]; door.post("/office/code", data=dict(csrf=csrf, number=scenes.SEATS[0][1])); code = re.search(r"The code on their made-up phone (\d{6})", words_on(tuesday, HERE))[1]; door.post("/office/code/check", data=dict(csrf=csrf, code=code)); inside = html.unescape(re.sub(r"<[^>]+>", " ", door.get("/office?all=1").get_data(as_text=True))); assert got["offices"][0][1] in inside
    names = {r["n"] for r in seen(a, "select (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients' and record_key = any(%s)", got["theirs"])} - {r["n"] for r in seen(a, "select (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients' and record_key = any(%s)", list(mine))}; assert names and not [n for n in names if n in inside]
    over(a, tuesday, was); assert door.get("/office").status_code == 302          # the sign-in went with the scene

def test_scene_the_chart_goes_down(a, tuesday):
    was = whole_agency(a); got = play(a, tuesday, "chart"); off, back = hours(); c = rows(a, "select now_at, chart_stopped from agency_clock")[0]; assert c["now_at"].isoformat() == c["chart_stopped"].isoformat() == f"{DAY}T{off}:00" and got["back"] == back and "Down" in words_on(tuesday, HERE) and "hasn't answered since" in words_on(tuesday, "/operations/downtime")
    assert "Done" in said(tuesday.post(HERE + "/next")); c = rows(a, "select now_at, chart_stopped from agency_clock")[0]; m = matches(a); mine = {k: b for k, b in m.items() if k.split("@")[0] in set(sheet(a)["scene"]["got"]["visits"])}; assert c["chart_stopped"] is None and c["now_at"].isoformat() == f"{DAY}T{back}:00" and len(mine) == 8 and sorted(b["state"] for b in mine.values()) == ["open"] * 2 + ["same"] * 6
    page = words_on(tuesday, HERE); assert "To settle 2" in page and "The same in both 6" in page; over(a, tuesday, was)

def test_a_scene_that_breaks_while_its_set_up_puts_everything_back(a, tuesday, monkeypatch):
    was = whole_agency(a)
    def half(k): scenes.write(k, drafter="on", route_down=True); r, who, n = scenes.ahead(k, 1)[0]; p = scenes.Phone(k, who, r["record_key"], n); p.make(r["record_key"]); p.send(); raise RuntimeError("the power went")
    monkeypatch.setitem(scenes.START, "two", half); tuesday.c.application.config["PROPAGATE_EXCEPTIONS"] = False; assert tuesday.post(HERE + "/two/start").status_code == 500; assert whole_agency(a) == was

def test_a_scene_leaves_codys_own_places_alone(a, tuesday):
    tuesday.post("/place", name="My own place"); play(a, tuesday, "two"); page = words_on(tuesday, "/more"); assert "My own place" in page and "Before the scene" not in page
    r = tuesday.post("/chart-feed", on=""); assert "already running" in said(tuesday.post(HERE + "/chart/start")); tuesday.post(HERE + "/end"); tuesday.post("/chart-feed", on=""); assert "already" in said(tuesday.post(HERE + "/two/start")) and "scene" not in sheet(a); tuesday.post("/chart-feed", on="yes")
