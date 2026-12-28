"""The hospital and home again, the five-day window, and the way out with its 31 days. Requirements HH-679, 680, 681, 682 and 694, and
the pages CL17, CL15 and CL13. The dates are counted a second time here, straight from the records, with none of the engine's date code.
# parallel: 2
# last: these hold visits, write orders and close a page, and FAITH never takes a record back"""
import html, os, re, sys, threading
from collections import defaultdict
from datetime import date, datetime, timedelta
import pytest
sys.path.insert(0, os.path.dirname(__file__))
from conftest import Person
from faith import db, engine
from faith.rules import library

AFTER = datetime(2027, 3, 1); MINUTE = timedelta(minutes=1); DAY = timedelta(days=1)
D = lambda v: date.fromisoformat(str(v)[:10]); end = lambda d: datetime(d.year, d.month, d.day, 23, 59)
def weekdays(v, n):
    d = D(v)
    while n: d += DAY; n -= d.isoweekday() < 6
    return d
def rows(a, sql, *v):
    with db.connect(a, "owner") as c: return c.execute(sql, v).fetchall()
def worked(a, source, pid=None): engine.ensure(a); return {r["k"]: r["b"] for r in rows(a, "select record_key k, body b from worked_out where source = %s and (%s::text is null or patient_id = %s)", source, pid, pid)}
def record(a, source, key): r = rows(a, "select merged(body order by known_at, part_id) b from part where source = %s and record_key = %s and known_at <= (select now_at from agency_clock) and part_id not in (select part_id from set_aside)", source, key); return r and r[0]["b"]
def count(a, where, *v): return rows(a, "select count(*) n from part where " + where, *v)[0]["n"]
def branch(a, pid): return rows(a, "select branch from part where patient_id = %s and branch is not null limit 1", pid)[0]["branch"]
def as_(a, pid): x = rows(a, "select login, role, name from person where person_id = %s", pid)[0]; p = Person(a, x["login"], a["staff_password"]); p.id, p.role, p.name = pid, x["role"], x["name"]; return p
def two(a, role, br): return [as_(a, r["person_id"]) for r in rows(a, "select person_id from person where role = %s and branch = %s and active order by person_id limit 2", role, br)]
def text(t): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
def words(p, u): r = p.get(u); assert r.status_code == 200, (u, r.status_code); return text(r.get_data(as_text=True))
def told(p, r): assert r.status_code in (302, 303), r.status_code; return text(p.c.get(r.headers["Location"]).get_data(as_text=True))
@pytest.fixture
def monday(cody): cody.post("/clock", day="2026-05-25", time="09:40"); yield cody

@pytest.fixture(scope="module")
def parts(a):
    """The records as they were loaded, so nothing written by a test is in them: {patient: [part]}."""
    by = defaultdict(list)
    for r in rows(a, "select part_id, source, record_key, patient_id, branch, known_at, body from part where batch_id = 1 and source <> 'chart-activity' order by known_at, part_id"): by[r["patient_id"]].append((r["known_at"], r["part_id"], r["source"], r["record_key"], r["patient_id"], r["branch"], r["body"]))
    return by
def at(parts, pid, now, but=lambda r: False):
    """Everything FAITH works out for one patient at one moment, with some records left out if the test says so."""
    return engine.work(engine.build([r for r in parts[None] + parts[pid] if not but(r)], now, library.starting()))
def one(made, kind, key): return next((r.body for r in made[kind] if r.key == key), None)
@pytest.fixture(scope="module")
def final(parts): return engine.work(engine.build([r for l in parts.values() for r in l], AFTER, library.starting()))
@pytest.fixture(scope="module")
def raw(parts):
    """{source: {key: record}} with each record's parts laid over each other."""
    out = defaultdict(dict)
    for l in parts.values():
        for known, _, source, key, pid, _, b in l: out[source].setdefault(key, dict(pid=pid, known=known)).update(b)
    return out

# ---- The hospital (HH-679, HH-680)

def test_every_late_transfer_record_is_caught_and_no_other(raw, final):
    """Each stay of the year. A transfer record is late when it's finished more than two days after the agency heard."""
    late, fine = set(), set()
    for k, s in raw["hospital-stays"].items():
        t = min((x["completed"] for x in raw["assessments"].values() if x["pid"] == s["pid"] and x["reason"] in (6, 7) and D(x["completed"]) >= D(s["from"]) and (not s.get("to") or D(x["completed"]) <= D(s["to"]) + 9 * DAY)), default=None)
        if t: (late if D(t) > D(s["agency_learned"]) + 2 * DAY else fine).add(k)
    got = {r.key: r.body["clocks"].get("transfer") for r in final["hospital-path"]}; assert len(late) >= 20 and len(fine) >= 60, (len(late), len(fine))
    assert {k for k, c in got.items() if c and c["state"] in ("done late", "overdue")} == late & set(got) and all(got[k]["state"] == "done on time" for k in fine if got.get(k))

def test_thirty_late_returns_show_at_hour_48_and_the_rest_stay_quiet(parts, raw, final):
    path = {r.key: r.body for r in final["hospital-path"]}; late, fine = [], []
    for k, s in raw["hospital-stays"].items():
        if not s.get("to") or path.get(k, {}).get("counts") is not True or "resumption" not in path[k]["clocks"]: continue
        seen = min((x["completed"] for x in raw["assessments"].values() if x["pid"] == s["pid"] and x["reason"] == 3 and D(x["completed"]) >= D(s["to"])), default=None)
        limit = datetime.fromisoformat(s["to"]) + timedelta(hours=48) if "T" in s["to"] else end(D(s["to"]) + 2 * DAY); (late if not seen or D(seen) > limit.date() else fine).append((k, s["pid"], max(limit, s["known"])))
    assert len(late) == 30 and len(fine) > 60, (len(late), len(fine))
    state = lambda pid, k, t: one(at(parts, pid, t), "hospital-path", k)["clocks"]["resumption"]
    for k, pid, limit in late: assert state(pid, k, limit)["state"] == "due soon" and state(pid, k, limit + MINUTE)["state"] == "overdue" and path[k]["clocks"]["resumption"]["state"] == "done late", k
    for k, pid, limit in fine: assert state(pid, k, limit + MINUTE)["state"] == "done on time" and not path[k]["clocks"]["resumption"]["late"], k

def test_the_return_page_says_late_only_when_it_is(a, monday, final):
    for state, says, not_ in (("done late", "past the limit", "inside the limit"), ("done on time", "inside the limit", "past the limit")):
        k, b = next((k, b) for k, b in sorted(worked(a, "hospital-path").items()) if (b["clocks"].get("resumption") or {}).get("state") == state); t = words(two(a, "Patient care manager", branch(a, b["patient"]))[0], f"/episodes/{k}/resumption"); assert says in t and not_ not in t
    k, b = next((k, b) for k, b in worked(a, "hospital-path").items() if (b["clocks"].get("resumption") or {}).get("state") == "overdue"); t = words(two(a, "Patient care manager", branch(a, b["patient"]))[0], f"/episodes/{k}/resumption"); assert "nobody has seen them yet" in t or "Service remains on hold" in t; assert f"It's {b['clocks']['resumption']['late']} late" in t

def booked(a, br=None, n=2, skip=()):
    """Somebody on service with visits ahead and no stay on file."""
    away = {b["patient"] for b in worked(a, "hospital-path").values()}
    for r in rows(a, "select pid, max(br) br, array_agg(k order by b->>'date') l from (select record_key k, patient_id pid, max(branch) br, merged(body order by known_at, part_id) b from part where source = 'visits' and known_at <= (select now_at from agency_clock) and part_id not in (select part_id from set_aside) group by 1, 2) x where b->>'status' = 'scheduled' and b->>'date' >= '2026-05-25' group by 1 having count(*) >= %s order by 1", n):
        if r["pid"] not in away and r["pid"] not in skip and (br is None or r["br"] == br) and not count(a, "patient_id = %s and batch_id in (select batch_id from batch where added_by not like 'FAITH%%')", r["pid"]): return r["pid"], r["br"], r["l"]
    raise AssertionError("Nobody has visits ahead")
IN = {"from": "2026-05-25", "kind": "Inpatient", "why": "Chest pain", "how": "Family called"}; HOLD, STAND = "Hold them. Nobody goes to an empty house", "Leave them on the schedule"
def admitted(a, p, pid): r = p.post(f"/patients/{pid}/hospital", **IN); return re.search(r"/episodes/([^/]+)/", r.headers["Location"])[1], told(p, r)

def test_a_hold_waits_for_a_person_and_then_nobody_drives_there(a, monday):
    """HH-679. FAITH shows the visits and asks. A person says yes, every one is held, and they go back only once somebody says the patient is home."""
    pid, br, l = booked(a); p, q = two(a, "Patient care manager", br); k, t = admitted(a, p, pid); u = f"/episodes/{k}"; hold = lambda x, **d: x.post(u + "/hold", **{"choice": HOLD, "seen": "|".join(sorted(l)), **d}); status = lambda: {v: (record(a, "visits", v) or {}).get("status") for v in l}
    assert f"{len(l)} visits fall in the stay" in t and "would go to an empty house" in t and set(status().values()) == {"scheduled"} and any(x["kind"] == "hold" for x in worked(a, "need-line", pid).values())
    assert "already down as in the hospital" in told(q, q.post(f"/patients/{pid}/hospital", **IN)) and count(a, "source = 'hospital-stays' and patient_id = %s", pid) == 1
    assert "schedule changed since you opened" in told(p, hold(p, seen=l[0])) and set(status().values()) == {"scheduled"}
    assert "on hold" in told(p, hold(p)) and set(status().values()) == {"held"} and not any(x["kind"] == "hold" and x["state"] != "done" for x in worked(a, "need-line", pid).values())
    assert f"{p.name} already answered" in told(q, hold(q)) and count(a, "source = 'visits' and record_key = any(%s) and body->>'status' = 'held'", l) == len(l)
    assert "home first" in told(p, p.post(u + "/resume", seen="|".join(sorted(l)))) and set(status().values()) == {"held"}
    monday.post("/clock", day="2026-05-27", time="08:00"); assert set(status().values()) == {"held"}          # the made-up year said some of these were made. A person's hold stands
    bad = lambda **d: told(p, p.post(u + "/home", **{"day": "2026-05-27", "how": "Family called", "was": "", **d})); assert "has to fall between" in bad(day="2026-05-24") and "has to fall between" in bad(day="2026-05-28") and "Say how you heard" in bad(how="")
    assert "48 hours for the return visit are running" in bad(time="07:30"); b = worked(a, "hospital-path", pid)[k]; assert b["back"] == "2026-05-27T07:30" and b["clocks"]["resumption"]["due"] == "2026-05-29T07:30"
    assert "already wrote down that they came home" in told(q, q.post(u + "/home", day="2026-05-26", how="Family called", was="")) and worked(a, "hospital-path", pid)[k]["back"] == "2026-05-27T07:30"
    past = [v for v in l if record(a, "visits", v)["date"] < "2026-05-27"]; told(p, p.post(u + "/resume", seen="|".join(sorted(l)))); s = status()
    assert all(s[v] == ("missed" if v in past else "scheduled") for v in l) and all(record(a, "visits", v)["missed_reason"] == "In the hospital" for v in past); assert "already went back" in told(q, q.post(u + "/resume", seen="|".join(sorted(l))))

def test_the_visits_can_stand_with_a_reason(a, monday):
    pid, br, l = booked(a); p, _ = two(a, "Patient care manager", br); k, _ = admitted(a, p, pid); u = f"/episodes/{k}"; say = lambda **d: told(p, p.post(u + "/hold", choice=STAND, seen="|".join(sorted(l)), **d))
    assert "Say why the visits stay" in say(words=" "); assert "with your reason" in say(words="He's back tonight, his wife says"); b = worked(a, "hospital-path", pid)[k]
    assert b["hold"] == "stands" and not b["visits"] and all(record(a, "visits", v)["status"] == "scheduled" for v in l) and not any(x["kind"] == "hold" and x["state"] != "done" for x in worked(a, "need-line", pid).values()) and "He's back tonight" in words(p, u + "/resumption")

def test_new_orders_are_asked_for_once(a, monday):
    k, b = next((k, b) for k, b in sorted(worked(a, "hospital-path").items()) if b["back"] and b["counts"] and b["step"] in (2, 3) and not b["asked"] and not b["after"]["order"] and b["before"]["order"] and not b["gone"]); p, q = two(a, "Patient care manager", branch(a, b["patient"])); u = f"/episodes/{k}"
    assert "Ask for new orders" in words(p, u + "/resumption"); assert "Nothing left FAITH" in told(p, p.post(u + "/ask-orders", words="Please send orders to resume")); assert "already asked" in told(q, q.post(u + "/ask-orders", words="Please send orders to resume"))
    assert count(a, "source = 'outside-request' and record_key = %s", f"{k}-orders") == 1 and worked(a, "hospital-path", b["patient"])[k]["asked"] and "Asked" in words(q, u + "/resumption")

# ---- The five-day window (HH-681)

def test_31_renewals_outside_the_window_are_caught_and_days_56_to_60_are_quiet(raw, final):
    clocks = {r.key: r.body for r in final["clock"] if ":recertification:" in r.key}; starts = defaultdict(list); out, inside = [], []
    for v in raw["visits"].values():
        if v["visit_type"] == "SOC" and v["status"] == "done": starts[v["pid"]].append(D(v["date"]))
    for k, x in raw["assessments"].items():
        if x["reason"] != 4: continue
        soc = max(s for s in starts[x["pid"]] if s <= D(x["completed"])); day = (D(x["completed"]) - soc).days + 1; (inside if 56 <= (day - 1) % 60 + 1 <= 60 else out).append((k, x["pid"], x["completed"]))
    assert len(out) == 31 and len(inside) > 200, (len(out), len(inside)); by = lambda pid, k: [b for n, b in clocks.items() if n.startswith(pid + ":") and ["assessments", k] in [list(i) for i in b["based_on"]]]
    for n, b in clocks.items(): pid, last = n.split(":")[0], D(n.rsplit(":", 1)[1]); first = last - 4 * DAY; assert (D(b["opens_on"]), b["due"][:10]) == (first, str(last)) and any((first - s).days % 60 == 55 for s in starts[pid]), n          # day 56 to day 60, from the first start of care
    for k, pid, day in out: assert any(b["state"] in ("done late", "overdue") for b in by(pid, k)), (k, day)
    for k, pid, day in inside: assert [b["state"] for b in by(pid, k)] == ["done on time"], (k, day)

def test_the_renewal_page_opens_while_the_doctor_hasnt_signed(a, monday, cody):
    """The next plan is written and waits for the doctor. The page broke then, for everyone in that spot, until step 10's last run opened one by chance."""
    waits = [(b["patient"], b["last"]) for _, b in sorted(worked(a, "renewal").items()) if b["order"] and not record(a, "orders", b["order"]).get("signed")]; assert waits
    for pid, last in waits: assert "Not signed yet" in words(cody, f"/patients/{pid}/plan/{last}/renewal"), pid

def test_the_renewal_page_counts_and_never_proposes(a, monday):
    l = worked(a, "renewal"); k, b = next((k, b) for k, b in sorted(l.items()) if b["state"] == "overdue"); p = two(a, "Patient care manager", branch(a, b["patient"]))[0]; t = words(p, f"/patients/{b['patient']}/plan/{b['last']}/renewal"); assert "This window was missed" in t and f"{b['late_by']} late" in t
    k, b = next((k, b) for k, b in sorted(l.items()) if b["open"] and not b["order"] and b["state"] != "overdue"); p = two(a, "Patient care manager", branch(a, b["patient"]))[0]; u = f"/patients/{b['patient']}/plan/{b['last']}/renewal"; raw_ = p.text(u); t = words(p, u)
    assert "window was missed" not in t and "Nobody has written it yet" in t and f"{sum(i['done'] for i in b['packet'])} / {len(b['packet'])}" in t and all(i["words"] in t for i in b["packet"]) and all(x in t for x in ("What the notes say", "What the order says", "What the clinician says", "What the rules count"))
    form = re.search(r'<dialog[^>]*id="order".*?</dialog>', raw_, re.S)[0]; assert not re.search(r'name="(times|weeks|more)"[^>]*value="\d', form) and "selected" not in form          # no number is filled in for the clinician
    for disc, w in b["weeks"].items(): assert re.search(r'id="weeks-%s".*?Ordered</b>(.*?)</div><div class="weeks"' % disc, raw_, re.S)[1].count('class="week"') == len(w)
    t = words(p, u + "?show=packet"); assert "Review packet" in t and "data-print" in p.text(u + "?show=packet") and all(n["words"] in t for n in b["needs"] if n["words"])

ORDER = dict(taken="2026-05-25", disc=["SN", "SN", ""], times=["2", "1", ""], weeks=["2", "6", ""], purpose="Teach the dressing until he can do it alone", more="5")
def test_the_next_order_is_written_by_a_clinician_once_and_not_signed(a, monday):
    l = worked(a, "renewal"); k, b = next((k, b) for k, b in sorted(l.items()) if b["open"] and not b["order"] and b["owner"]["person"]); pid = b["patient"]; p, q = two(a, "Patient care manager", branch(a, pid)); u = f"/patients/{pid}/plan/{b['last']}/order"; n = lambda: count(a, "source = 'orders' and patient_id = %s and batch_id <> 1", pid)
    assert "For each schedule, select a discipline" in told(p, p.post(u, **{**ORDER, "times": ["", "1", ""]})) and "runs past the end" in told(p, p.post(u, **{**ORDER, "weeks": ["2", "9", ""]})) and "has to fall between" in told(p, p.post(u, **{**ORDER, "taken": str(D(b["first"]) - DAY)})) and "how many more weeks" in told(p, p.post(u, **{**ORDER, "more": ""})) and n() == 0
    said = []; ts = [threading.Thread(target=lambda x: said.append(told(x, x.post(u, **ORDER))), args=(x,)) for x in (p, q)]; [t.start() for t in ts]; [t.join() for t in ts]          # both press at the same moment
    assert sorted("already here" in t for t in said) == [False, True] and n() == 1; o = rows(a, "select body b from part where source = 'orders' and patient_id = %s and batch_id <> 1", pid)[0]["b"]; first = D(b["last"]) + DAY
    assert o["signed"] is None and o["text"].startswith(f"Certification {first} to {first + 59 * DAY}. Skilled nursing 2 a week for 2 weeks, then 1 a week for 6 weeks.") and [f["visits_a_week"] for f in o["frequencies"]] == [2, 1] and "Not signed yet" in words(p, u.replace("/order", "/renewal"))
    k, b = next((k, b) for k, b in sorted(l.items()) if b["opens_in"] > 9 and branch(a, b["patient"]) == branch(a, pid)); assert "The window opens" in told(p, p.post(f"/patients/{b['patient']}/plan/{b['last']}/order", **ORDER)) and not count(a, "source = 'orders' and patient_id = %s and batch_id <> 1", b["patient"])

# ---- The way out (HH-682)

def test_a_late_summary_is_caught_on_the_sixth_business_day(parts, raw, final):
    gone = {(x["pid"], x["discharged"]) for x in raw["after-discharge"].values()}; sent = {(x["pid"], x["discharged"]): x["dated"] for x in raw["documents"].values() if x["kind"] == "Discharge summary"}; late = {(p, d) for (p, d), t in sent.items() if D(t) > weekdays(d, 5)}
    item = lambda b, n: next(i for i in b["before"] if i["name"] == n); way = {(r.patient, r.body["end"]): (r.key, r.body) for r in final["way-out"]}; assert gone == set(way) and len(late) >= 30 and len(sent) - len(late) > 800, (len(late), len(sent))
    assert {k for k, (_, b) in way.items() if item(b, "Summary to the doctor")["state"] == "late"} == late
    for pid, d in late:
        key = way[pid, d][0]; fifth = end(weekdays(d, 5)); b = one(at(parts, pid, fifth), "way-out", key); assert item(b, "Summary to the doctor")["state"] == "open"
        b = one(at(parts, pid, fifth + MINUTE), "way-out", key); assert item(b, "Summary to the doctor")["state"] == "late" and "Summary to the doctor" in [o["what"] for o in b["open"]], (pid, d)

def test_the_notice_is_due_two_days_ahead(parts, final):
    """Every notice in the year came in time. So one is taken away, and the page has to say so the day after it was due."""
    item = lambda b: next(i for i in b["before"] if i["name"] == "Notice that care is ending"); on = [r for r in final["way-out"] if item(r.body)["state"] != "not needed"]; assert len(on) > 700 and all(item(r.body)["state"] == "done" for r in on); tried = 0
    for r in on:
        d = D(r.body["end"]); b = one(at(parts, r.patient, end(d - 2 * DAY), lambda x: x[2] == "documents" and x[6].get("kind") == "Notice that care is ending"), "way-out", r.key)
        if not b or b["end"] != str(d): continue          # the last visit wasn't on the schedule that far ahead
        assert item(b)["state"] == "open" and "2 days before" in item(b)["words"]; b = one(at(parts, r.patient, end(d - 2 * DAY) + MINUTE, lambda x: x[2] == "documents" and x[6].get("kind") == "Notice that care is ending"), "way-out", r.key); assert item(b)["state"] == "late", r.key; tried += 1
        if tried == 30: break
    assert tried == 30

def test_the_summary_and_the_call_are_written_once(a, monday):
    k, b = next((k, b) for k, b in sorted(worked(a, "way-out").items()) if b["stage"] == "watching" and {"Summary to the doctor", "The call after discharge"} <= {o["what"] for o in b["open"]} and rows(a, "select 1 from care_team t join person p on p.person_id = t.staff_id where t.patient_id = %s and p.role = 'RN'", b["patient"])); pid, u = b["patient"], f"/episodes/{k}"
    n = as_(a, rows(a, "select staff_id s from care_team t join person p on p.person_id = t.staff_id where t.patient_id = %s and p.role = 'RN' order by 1 limit 1", pid)[0]["s"]); p, _ = two(a, "Patient care manager", branch(a, pid)); t = words(n, u + "/transition"); assert "Send the summary" in t and "Record the call" in t and "Add a lesson" not in t
    assert "Write what the doctor will read" in told(n, n.post(u + "/summary", words=" ")) and "Nothing left FAITH" in told(n, n.post(u + "/summary", words="Home health is over. She walks 150 feet.")) and "already went" in told(p, p.post(u + "/summary", words="Again"))
    assert count(a, "source = 'outside-request' and record_key = %s", f"{k}-summary") == 1 and count(a, "source = 'documents' and record_key = %s", f"{k}-SUMMARY") == 1
    call = lambda x, **d: told(x, x.post(u + "/call", **{"day": "2026-05-25", "with": "Her son", "words": "Doing well", **d})); assert "has to fall between" in call(n, day=str(D(b["end"]) - DAY)) and "Say who you talked to" in call(n, words="") and "The call is on file" in call(n) and "already written down" in call(p)
    b = worked(a, "way-out", pid)[k]; assert b["after"]["call"] == "2026-05-25" and next(i for i in b["before"] if i["name"] == "Summary to the doctor")["state"] == "done" and not {"Summary to the doctor", "The call after discharge"} & {o["what"] for o in b["open"]}

# ---- The 31 days after (HH-694)

RUTH = "MU-0001-E1"
def test_ruths_page_stays_open_until_day_79_and_until_the_claim_is_paid(parts):
    way = lambda t, but=lambda r: False: one(at(parts, "MU-0001", datetime.fromisoformat(t), but), "way-out", RUTH); open_ = lambda b: [o["what"].split(" for ")[0] for o in b["open"]]
    b = way("2026-06-22T09:00"); assert (b["end"], b["day"], b["after"]["last_day"], b["after"]["day31"], b["stage"]) == ("2026-06-21", 48, 79, "2026-07-22", "watching")
    b = way("2026-07-22T23:59"); assert b["stage"] == "watching" and open_(b) == ["The 31 days"]; b = way("2026-07-23T00:00"); assert b["stage"] == "closed" and not b["open"]
    last = max((r[6]["to"], r[3]) for r in parts["MU-0001"] if r[2] == "claims" and r[6].get("to"))[1]; unpaid = lambda r: r[2] == "claims" and r[3] == last and (r[6].get("paid_cents") is not None or str(r[6].get("status", "")).startswith("Paid"))          # as if the payer never paid it
    b = way("2026-09-30T12:00", unpaid); assert b["stage"] == "waiting" and open_(b) == ["Claim"], b["open"]

def test_ruths_page_closes_by_hand_only_when_nothing_is_open_and_three_lessons_wait_for_a_yes(a, cody):
    cody.post("/clock", day="2026-07-01", time="10:00"); p, q = two(a, "Patient care manager", "North"); u = f"/episodes/{RUTH}"; t = words(p, u + "/transition"); assert "Day 10 of 31" in t and "day 79" in t and "What keeps this page open" in t
    t = told(p, p.post(u + "/close")); assert "It can't close yet. Still open: the 31 days and claim for" in t and not record(a, "episode-close", RUTH) and "Nobody can know before it passes" in told(p, p.post(u + "/day31", home="yes", how="Called"))
    learn = lambda x, w, to="EMP-001": told(x, x.post(u + "/lesson", words=w, to=to)); mine = lambda: rows(a, "select record_key k, merged(body order by known_at, part_id) b from part where source = 'lesson' and patient_id = 'MU-0001' group by 1 order by 2"); mail = lambda: count(a, "source = 'message' and patient_id = 'MU-0001' and body->'about'->>'kind' = 'A lesson'")
    assert "Write the lesson first" in learn(p, " ") and "Pick who should hear it" in learn(p, "x", "EMP-119"); [learn(p, w) for w in ("Ask who helps at night on day 1", "Ask about the stairs", "Ask about the dog")]; assert "already here" in learn(q, "Ask about the dog") and "3 already" in learn(q, "A fourth"); assert len(mine()) == 3 and not mail()
    l = {r["b"]["words"]: r["k"] for r in mine()}; say = lambda x, w, s: told(x, x.post(f"{u}/lesson/{l[w]}", said=s)); assert "It went to Dana Greyling" in say(q, "Ask who helps at night on day 1", "approved") and mail() == 1; assert f"{q.name} already approved it" in say(p, "Ask who helps at night on day 1", "turned down") and mail() == 1
    assert "goes nowhere" in say(q, "Ask about the dog", "turned down") and mail() == 1 and "Saved" in learn(p, "Ask about the cat")
    cody.post("/clock", day="2026-07-23", time="09:00"); assert "Ready to close" in words(p, u + "/transition"); assert "Closed. Its whole history stays here" in told(p, p.post(u + "/close")); assert f"{p.name} already closed it" in told(q, q.post(u + "/close")) and count(a, "source = 'episode-close' and record_key = %s", RUTH) == 1 and "The page was closed" in words(q, u + "/transition")

# ---- Who may, and who may not

def test_a_reader_sees_no_form_and_others_see_nothing(a, monday, staff):
    stay, sick = next((k, b["patient"]) for k, b in sorted(worked(a, "hospital-path").items()) if not b["back"] and not b["gone"]); r = next(b for _, b in sorted(worked(a, "renewal").items()) if b["open"]); way = next(k for k, b in sorted(worked(a, "way-out").items()) if b["stage"] == "watching")
    pages = [f"/episodes/{stay}/resumption", f"/patients/{r['patient']}/plan/{r['last']}/renewal", f"/episodes/{way}/transition"]; posts = [f"/episodes/{stay}/home", f"/episodes/{stay}/hold", f"/patients/{r['patient']}/plan/{r['last']}/order", f"/episodes/{way}/summary", f"/episodes/{way}/call", f"/episodes/{way}/lesson", f"/episodes/{way}/close"]; n = count(a, "true")
    reader = staff("Privacy officer")
    for u in pages: raw_ = reader.text(u); assert reader.get(u).status_code == 200 and not re.search(r'action="/(episodes|patients)/', raw_), u
    for role in ("Scheduler", "Supply clerk", "Human resources lead"):
        for u in pages: assert staff(role).get(u).status_code == 403, (role, u)
    for x in (reader, staff("Scheduler"), staff("Biller")):
        for u in posts: assert x.post(u, words="x", choice=HOLD, day="2026-05-25").status_code == 403, u
    pid = r["patient"]; stranger = rows(a, "select person_id from person p where role = 'RN' and active and not exists (select 1 from care_team t where t.staff_id = p.person_id and t.patient_id = any(%s)) limit 1", [pid, sick, way.rsplit("-", 1)[0]])[0]["person_id"]; s = as_(a, stranger)
    for u in pages: assert s.get(u).status_code == 404, u
    assert count(a, "true") == n          # and none of them left a thing behind
