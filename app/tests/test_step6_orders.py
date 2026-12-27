"""Step 6, orders and questions: every unsigned order followed by age and by office with one reminder (HH-675), a doctor's questions in one
message with urgent ones alone (HH-689), a signature that covers only the words it was put on (HH-125), three medicine lists a nurse settles
with the prescriber (HH-677), and a duty that moves only when somebody takes it.
# parallel: 2
# last: these send reminders, sign orders and settle medicines, and FAITH never takes a record back"""
import html, os, re, sys, threading
from datetime import date, timedelta
import pytest
sys.path.insert(0, os.path.dirname(__file__))
from conftest import Person
from faith import db, engine, store

DAY = "2026-06-15"
def rows(a, sql, *v):
    with db.connect(a, "owner") as c: return c.execute(sql, v).fetchall()
def worked(a, source, pid=None): engine.ensure(a); return {r["k"]: r["b"] for r in rows(a, "select record_key k, body b from worked_out where source = %s and (%s::text is null or patient_id = %s)", source, pid, pid)}
NOW = "known_at <= (select now_at from agency_clock)"
def every(a, source): return {r["k"]: dict(r["b"], pid=r["p"], branch=r["br"]) for r in rows(a, f"select record_key k, max(patient_id) p, max(branch) br, merged(body order by known_at, part_id) b from part where source = %s and {NOW} group by 1", source)}
def as_(a, pid): x = rows(a, "select login, role, name from person where person_id = %s", pid)[0]; p = Person(a, x["login"], a["staff_password"]); p.id, p.role, p.name = pid, x["role"], x["name"]; return p
def clean(t): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
def words(p, u): r = p.get(u); assert r.status_code == 200, (u, r.status_code); return clean(r.get_data(as_text=True))
def told(p, r): return clean(p.c.get(r.headers["Location"]).get_data(as_text=True)) if r.status_code in (302, 303) else html.unescape(r.get_data(as_text=True))
def name(a, pid): b = every_patient(a)[pid]; return f"{b['first']} {b['last']}"
def every_patient(a): return every(a, "patients")
def office_of(a): d = every(a, "practitioners"); return lambda b: d[b["prescriber"]]["office_id"]
def owed(a, branch=None):
    """{office: {order: body}} for the orders that went out and never came back, straight from the records."""
    where, out = office_of(a), {}
    for k, b in every(a, "orders").items():
        if not b.get("signed") and b.get("sent") and branch in (None, b["branch"]): out.setdefault(where(b), {})[k] = b
    return out
def nurse_of(a, pid, role="RN"): return rows(a, "select p.person_id i from care_team t join person p on p.person_id = t.staff_id where t.patient_id = %s and p.role = %s and p.active and t.from_at <= (select now_at from agency_clock) order by 1 limit 1", pid, role)
def with_nurse(a, l, role="RN"): return next((x, nurse_of(a, x["patient"], role)[0]["i"]) for x in l if nurse_of(a, x["patient"], role))
def requests(a, **same): return {k: b for k, b in every(a, "outside-request").items() if all(b.get(n) == v for n, v in same.items())}
def together(*jobs):
    """Two people pressing at the same moment."""
    out = [None] * len(jobs); gate = threading.Barrier(len(jobs))
    def go(i): gate.wait(); out[i] = jobs[i]()
    t = [threading.Thread(target=go, args=(i,)) for i in range(len(jobs))]; [x.start() for x in t]; [x.join() for x in t]; return out
@pytest.fixture
def morning(cody): cody.post("/clock", day=DAY, time="09:30"); yield cody

# ---- Unsigned orders (HH-675)

def test_every_order_that_never_comes_back_shows_by_day_31(a, cody):
    """All 33, by the middle of September. Each is under its own office and its own doctor, and marked late once it's more than 30 days out. One that's newer isn't."""
    never = {r["k"] for r in rows(a, "select record_key k from part where source = 'orders' group by 1 having merged(body order by known_at, part_id)->>'signed' is null")}; assert len(never) == 33
    seen, late = set(), set()
    try:
        for day in ("2026-09-15", DAY):
            cody.post("/clock", day=day, time="09:30"); out = owed(a); engine.ensure(a)
            for office, l in out.items():
                t = cody.text(f"/orders/unsigned?office={office}&all=yes"); side = t[t.index('id="office"'):]; links = [x for x in re.findall(r'href="/orders/([^"?]+)"', side) if x in l or x.startswith("MU-")]
                for k, b in l.items():
                    row = next((x for x in side.split('class="row"') if f'/orders/{k}"' in x), None); assert row, (day, office, k); days = (date.fromisoformat(day) - date.fromisoformat(b["sent"][:10])).days
                    assert (", late" in clean(row)) == (days > 30), (day, k, days, clean(row)); seen.add(k); late |= {k} if days > 30 else set()
                assert links[0] in (min(l, key=lambda k: (l[k]["taken"], k)), *[k for k, b in every(a, "orders").items() if not b.get("sent")]), "The oldest comes first"
        assert never <= late, never - late; assert seen - late
    finally: cody.post("/clock", day=DAY, time="09:30")

def test_an_office_that_owes_three_gets_one_reminder_that_names_all_three(a, morning, staff):
    branch, office, l = next((br, o, l) for br in ("North", "East", "South", "West") for o, l in sorted(owed(a, br).items()) if len(l) == 3); p = staff("Orders clerk", branch); u = f"/orders/unsigned?office={office}"; t = words(p, u)
    for b in l.values(): assert name(a, b["pid"]) in t
    before = requests(a); assert "names all 3 orders" in told(p, p.post(f"/orders/office/{office}/remind")); new = {k: b for k, b in requests(a).items() if k not in before}; assert len(new) == 1; key, b = next(iter(new.items()))
    assert {s["doc_id"] for s in b["says"]} == set(l) and all(name(a, x["pid"]) in b["words"] for x in l.values()) and b["asked_of"]["office"] == office and "Nothing left FAITH" in b["ways_tried"][0]["proof"]
    assert "already reminded them today at 9:30 AM" in told(p, p.post(f"/orders/office/{office}/remind")) and len(requests(a)) == len(before) + 1; t = words(p, u); assert "Sent today" in t and "reminded Jun 15" in t
    try:
        morning.post("/clock", day="2026-06-16", time="09:30"); assert "reminder" in told(p, p.post(f"/orders/office/{office}/remind")) and len(requests(a)) == len(before) + 2          # the next day it can go again
    finally: morning.post("/clock", day=DAY, time="09:30")

def test_a_reminder_leaves_out_what_never_went_and_what_changed_stops_it(a, morning, staff):
    """An order the agency hasn't sent isn't the office's to sign. And a list that changed since the page opened isn't sent."""
    out = every(a, "orders"); where = office_of(a); k, b = next((k, b) for k, b in sorted(out.items()) if not b.get("sent") and owed(a, b["branch"]).get(where(b)) and not any(x.get("reminded") for x in owed(a, b["branch"])[where(b)].values())); office = where(b); p = staff("Orders clerk", b["branch"]); raw = p.text(f"/orders/unsigned?office={office}"); was = re.search(r'name="was" value="(\d+)"', raw)[1]; n = len(requests(a))
    assert "Sent to" in told(p, p.post(f"/orders/{k}/sent")); assert "changed since you opened the page" in told(p, p.post(f"/orders/office/{office}/remind", was=was)); assert len(requests(a, what="Signature")) and len(requests(a)) == n + 1
    assert "One reminder" in told(p, p.post(f"/orders/office/{office}/remind")); assert k in {s["doc_id"] for s in max((b for b in requests(a).values() if b["about"].startswith("Reminder")), key=lambda b: len(b["says"]) if b["asked_of"]["office"] == office else -1)["says"]}

def test_two_people_pressing_at_once_send_one_reminder(a, morning, staff):
    branch, office = next((br, o) for br in ("West", "South", "East", "North") for o, l in sorted(owed(a, br).items(), reverse=True) if not any(b.get("reminded") for b in l.values())); boss, clerk = staff("Patient care manager", branch), staff("Orders clerk", branch); n = len(requests(a)); u = f"/orders/office/{office}/remind"
    r = together(lambda: boss.post(u), lambda: clerk.post(u)); assert len(requests(a)) == n + 1; said = [told(p, x) for p, x in zip((boss, clerk), r)]; assert sum("already reminded them" in t for t in said) == 1, said

def test_only_the_desk_reminds_and_readers_see_no_form(a, morning, staff):
    office, l = next(iter(sorted(owed(a).items()))); k, b = next(iter(l.items())); n = len(requests(a)); quality = staff("Quality lead"); assert "method=\"post\"" not in quality.text(f"/orders/{k}").split("<main")[1].split("</main>")[0]
    assert quality.post(f"/orders/office/{office}/remind").status_code == 403 and quality.post(f"/orders/{k}/signed", who="x", day=DAY).status_code == 403; rn = staff("RN"); assert rn.post(f"/orders/office/{office}/remind").status_code == 403
    assert staff("AIDE").get(f"/orders/{k}").status_code == 403 and staff("Scheduler").get("/orders/unsigned").status_code == 403; other = next(x for x in ("North", "East") if x != b["branch"]); far = staff("Orders clerk", other); assert far.get(f"/orders/{k}").status_code == 404 and far.post(f"/orders/{k}/signed", who="x", day=DAY).status_code == 404; assert len(requests(a)) == n

# ---- One order (HH-125)

def test_the_signed_copy_has_a_day_that_could_be_true(a, morning, staff):
    """Never before the order was taken, never after today, and never twice."""
    k, b = next((k, b) for k, b in sorted(every(a, "orders").items()) if not b.get("sent")); pid = b["pid"]; p = staff("Orders clerk", b["branch"]); u = f"/orders/{k}"; n = len(requests(a)); t = words(p, u); assert "Not sent yet" in t and "The record doesn't say" in t
    assert "hasn't gone out" in told(p, p.post(u + "/signed", who="Dr. Someone", day=DAY)); assert "Nothing left FAITH" in told(p, p.post(u + "/sent")); assert "didn't go twice" in told(p, p.post(u + "/sent")); new = requests(a, patient=pid, what="Signature"); assert len(requests(a)) == n + 1 and any(b["text"] in s["words"] for r in new.values() for s in r["says"]); assert every(a, "orders")[k]["sent"] == DAY
    clock = worked(a, "clock", pid); assert clock[f"{pid}:order-sent:{k}"]["done_at"] and clock[f"{pid}:order-signed:{k}"]["state"] in ("open", "due soon")
    early = (date.fromisoformat(b["taken"][:10]) - timedelta(1)).isoformat(); send = lambda **d: told(p, p.post(u + "/signed", **d))
    assert "nobody could sign it before that" in send(who="A. Doctor", day=early) and "hasn't come yet" in send(who="A. Doctor", day="2026-06-16") and "Pick the day" in send(who="A. Doctor", day="") and "Say who signed" in send(who=" ", day=DAY); assert not every(a, "orders")[k].get("signed")
    assert "on file" in send(who="A. Doctor", day=DAY); assert "already on file" in send(who="B. Doctor", day=DAY); o = every(a, "orders")[k]; assert (o["signed"], o["signed_by"]) == (DAY, "A. Doctor"); assert next(r for r in requests(a, patient=pid, what="Signature").values() if r["says"][0]["doc_id"] == k)["answered_at"]
    assert worked(a, "clock", pid)[f"{pid}:order-signed:{k}"]["done_at"] and k not in p.text("/orders/unsigned?all=yes"); assert "A. Doctor signed it" in words(p, u)

def test_an_old_signature_never_covers_new_words(a, morning, staff):
    l = [(k, b) for o in owed(a).values() for k, b in o.items() if not b.get("reminded")]; k, b = sorted(l)[0]; p = staff("Orders clerk", b["branch"]); was = re.search(r'id="signed".*?name="was" value="(\d+)"', p.text(f"/orders/{k}"), re.S)[1]
    with db.as_person(a, p.row["person_id"]) as c: store.put(c, "orders", k, dict(text=b["text"] + " Call if the weight goes up."), b["pid"], why="The doctor changed the order")
    assert "Changed after it went out" in words(p, f"/orders/{k}"); assert "doesn't cover them" in told(p, p.post(f"/orders/{k}/signed", who="A. Doctor", day=DAY, was=was)); assert not every(a, "orders")[k].get("signed")
    assert "Nothing left FAITH" in told(p, p.post(f"/orders/{k}/sent")); assert "opened it" in told(p, p.post(f"/orders/{k}/signed", who="A. Doctor", day=DAY, was=was)); assert "on file" in told(p, p.post(f"/orders/{k}/signed", who="A. Doctor", day=DAY))

# ---- Questions to a doctor (HH-689)

def test_five_questions_and_an_urgent_one_make_two_messages(a, morning, staff):
    b = next(b for _, b in sorted(every(a, "orders").items()) if b.get("signed") and nurse_of(a, b["pid"])); pid, i = b["pid"], b["prescriber"]; p = as_(a, nurse_of(a, pid)[0]["i"]); u = f"/patients/{pid}/questions"; ask = lambda w, **d: told(p, p.post(u, prescriber=i, words=w, **d))
    five = [f"Question {n}: may the {w} be changed?" for n, w in enumerate(("dressing", "visit day", "walker", "cuff size", "call number"), 1)]; before = requests(a)
    for w in five[:3]: assert "It's on the list" in ask(w)
    assert "already on the list" in ask(five[0]) and "Write the question first" in ask(" ") and "one of this patient's doctors" in told(p, p.post(u, prescriber="DOC-999", words="x")); assert requests(a) == before          # nothing has gone yet
    assert "by itself" in ask("Short of breath at rest since noon", urgent="yes"); assert len(requests(a)) == len(before) + 1
    for w in five[3:]: ask(w)
    r = together(lambda: p.post(u + "/send", prescriber=i), lambda: staff("Orders clerk", b["branch"]).post(u + "/send", prescriber=i)); new = {k: x for k, x in requests(a).items() if k not in before}; assert len(new) == 2, [x["words"] for x in new.values()]
    alone, whole = sorted(new.values(), key=lambda x: len(x["says"])); assert len(alone["says"]) == 1 and "Short of breath" in alone["words"] and not any(w in alone["words"] for w in five); assert len(whole["says"]) == 5 and all(w in whole["words"] for w in five) and "Short of breath" not in whole["words"]
    qs = {k: q for k, q in every(a, "doctor-question").items() if q["patient"] == pid}; assert len(qs) == 6 and all(q["sent_at"] and q["request"] in new for q in qs.values())
    key = next(k for k, x in new.items() if x is whole); mine = [k for k, q in qs.items() if q["request"] == key]; assert "Write who answered" in told(p, p.post(f"/questions/{mine[0]}/answer", who="", words="Yes"))
    for n, q in enumerate(mine): assert not requests(a)[key].get("answered_at"); assert "Saved in their words" in told(p, p.post(f"/questions/{q}/answer", who="The doctor", words=f"Answer {n}"))
    assert requests(a)[key]["answered_at"] and requests(a)[key]["still_owed"] == "Nothing"; assert "already wrote down the answer" in told(p, p.post(f"/questions/{mine[0]}/answer", who="Someone", words="No")); assert every(a, "doctor-question")[mine[0]]["answer"] == "Answer 0"
    clerk = words(staff("Orders clerk", b["branch"]), "/orders/unsigned"); assert "Short of breath at rest since noon" in clerk and "Record the answer" in clerk
    assert staff("Scheduler", b["branch"]).post(u, prescriber=i, words="x").status_code == 403; other = next(r["i"] for r in rows(a, "select person_id i from person where role = 'RN' and active and person_id not in (select staff_id from care_team where patient_id = %s) order by 1", pid)); assert as_(a, other).post(u, prescriber=i, words="x").status_code == 404

# ---- Three medicine lists (HH-677)

def test_a_blood_thinner_on_one_list_opens_a_line_that_day_and_settled_ones_are_quiet(a, morning):
    m = worked(a, "medicine-line"); lines = {k.split(":medicine:", 1)[1]: b for k, b in worked(a, "need-line").items() if b["kind"] == "medicine" and b["state"] != "done"}; thin = {k: b for k, b in m.items() if b["group"] == "blood thinner" and b["hospital"] and b["hospital"]["on"] != b["office"]["on"]}; assert len(thin) > 50 and {b["state"] for b in thin.values()} == {"open", "settled"}
    here = {p for p, b in worked(a, "patient-day").items() if b["status"] in ("On service", "Starting", "In the hospital")}; care = {k: b for k, b in thin.items() if b["patient"] in here}; assert {b["state"] for b in care.values()} == {"open", "settled"}
    for k, b in care.items(): assert (k in lines) == (b["state"] == "open"), (k, b["state"])
    for k, b in lines.items(): assert b["by_when"]["at"][:10] == m[k]["opened_at"][:10] and ("Nobody has asked the doctor" in b["whats_in_the_way"] or m[k]["asked"]) and b["from_whom"]["name"], (k, b)

def test_a_nurse_settles_a_medicine_with_the_doctors_own_words(a, morning, staff):
    m, i = with_nurse(a, [dict(b, key=k) for k, b in sorted(worked(a, "medicine-line").items()) if b["state"] == "open"]); pid, key = m["patient"], m["key"]; p = as_(a, i); u = f"/patients/{pid}/medications/reconcile"; raw = p.text(u + f"?m={key}"); t = clean(raw)
    assert m["hospital"]["words"] in t and "high risk" in t and f"#{m['hospital']['doc']}" in raw and f"#{m['office']['doc']}" in raw; first = [x for x in re.findall(r'href="\?m=([^"]+)"', raw)]; assert first[0] == key or worked(a, "medicine-line")[first[0]]["state"] == "open"
    q = html.unescape(re.search(r'<textarea[^>]*name="words"[^>]*>(.*?)</textarea>', raw, re.S)[1]); assert m["hospital"]["words"] in q and "or is it something else?" in q and not re.search(r"\b(should|stop|start|recommend|continue)\b", q)          # the facts and one open question
    doc = re.search(r'name="prescriber"[^>]*value="(DOC-\d+)"', raw) or re.search(r'value="(DOC-\d+)"', raw); assert "on the list" in told(p, p.post(f"/patients/{pid}/questions", prescriber=doc[1], words=q, about=key)); assert worked(a, "medicine-line", pid)[key]["state"] == "open"          # a question nobody sent isn't asked
    assert "Nothing left FAITH" in told(p, p.post(f"/patients/{pid}/questions/send", prescriber=doc[1])); assert worked(a, "medicine-line", pid)[key]["state"] == "asked"
    lists = [every(a, "medicines")[key].get(f) for f in ("on_hospital_list", "on_office_list", "in_the_home", "medicine")]; send = lambda s=p, **d: told(s, s.post(f"/medicines/{key}/settle", **(dict(what="keep") | d)))
    assert "hasn't come yet" in send(who="Dr. A", words="Keep it", day="2026-06-16") and "can't be from before" in send(who="Dr. A", words="Keep it", day="2025-01-01") and "Write who said it" in send(who="", words="Keep it", day=DAY)
    assert "Say what the patient does now" in send(who="Dr. A", words="Keep it", day=DAY, what="") and "Write how they take it now" in send(who="Dr. A", words="Half of it", day=DAY, what="change")
    branch = every(a, "medicines")[key]["branch"]; boss = staff("Patient care manager", branch); r = together(lambda: p.post(f"/medicines/{key}/settle", who="Dr. A", words="Keep taking it twice a day", day=DAY, what="keep"), lambda: boss.post(f"/medicines/{key}/settle", who="Dr. A", words="Something else", day=DAY, what="keep")); said = [told(x, y) for x, y in zip((p, boss), r)]; assert sum("already settled it" in x for x in said) == 1 and sum("Saved in their words" in x for x in said) == 1, said
    s = every(a, "medicines")[key]; assert s["settled"]["who_said"] == "Dr. A" and lists == [s.get(f) for f in ("on_hospital_list", "on_office_list", "in_the_home", "medicine")]; assert worked(a, "medicine-line", pid)[key]["state"] == "settled" and not [b for k, b in worked(a, "need-line", pid).items() if k.endswith(key) and b["state"] != "done"]
    assert next(q for q in every(a, "doctor-question").values() if q.get("about") == key)["answer"] == s["settled"]["words"]; t = words(p, u + f"?m={key}"); assert s["settled"]["words"] in t and s["settled"]["by"] in t

def test_only_a_nurse_settles_and_the_orders_desk_never_sees_the_list(a, morning, staff):
    m, i = with_nurse(a, [dict(b, key=k) for k, b in sorted(worked(a, "medicine-line").items())], "PT"); p = as_(a, i); u = f"/patients/{m['patient']}/medications/reconcile"; assert "/settle" not in p.text(u) and p.post(f"/medicines/{m['key']}/settle", who="x", words="y", day=DAY).status_code == 403
    clerk = staff("Orders clerk", every(a, "medicines")[m["key"]]["branch"]); assert clerk.get(u).status_code == 403 and clerk.post(f"/medicines/{m['key']}/settle", who="x", words="y", day=DAY).status_code == 403

# ---- A duty that changes hands

def test_asked_delivered_taken_and_checked_are_four_facts(a, morning, staff):
    """Each has its own time, and none of them stands for the next. It's the sender's until the other person takes it."""
    b, i = with_nurse(a, [b for _, b in sorted(worked(a, "need-line").items()) if b["kind"] == "recertification" and b["state"] != "done" and (b["from_whom"] or {}).get("role") == "RN"]); pid = b["patient"]; i = b["from_whom"]["person"]; p = as_(a, i); branch = every_patient(a)[pid]["branch"]; to = staff("Patient care manager", branch); them = to.row["person_id"]
    p.post(f"/patients/{pid}/hand-over", line=b["line_id"], to=them, words="She goes to dialysis on Mondays", due="16:00"); key = max(k for k, x in every(a, "message").items() if x["about"].get("line") == b["line_id"]); u = f"/duties/{key}/transfer"; fact = lambda: {k: every(a, "message")[key].get(k) for k in ("made_at", "delivered_at", "acknowledged_at")}; checked = lambda: [e for e in every(a, "communication-event").values() if e["thread"] == key and e["stage"] == "Verified"]
    t = words(p, u); assert "Delivered Not known yet" in t and "Accepted Not yet" in t and "Verified Not yet" in t and "Asking doesn't move it" in t; assert not fact()["delivered_at"]          # the sender opening it isn't the other person getting it
    assert "haven't taken it yet" in told(p, p.post(f"/duties/{key}/read-back", words="She has it")); assert not checked()
    morning.post("/clock", day=DAY, time="10:00"); t = words(to, u); assert "I have it" in t and "Accepted Not yet" in t; f = fact(); assert f["delivered_at"].startswith(DAY + "T10:00") and not f["acknowledged_at"]; assert worked(a, "need-line", pid)[b["line_id"]]["from_whom"]["person"] == i
    morning.post("/clock", day=DAY, time="10:20"); assert "yours now" in told(to, to.post(f"/handoffs/{key}/taken")); f = fact(); assert f["acknowledged_at"].startswith(DAY + "T10:20") and f["delivered_at"].startswith(DAY + "T10:00") and not checked(); assert worked(a, "need-line", pid)[b["line_id"]]["from_whom"]["person"] == them
    assert "Verified Not yet" in words(p, u); assert to.post(f"/duties/{key}/read-back", words="I have it").status_code == 403          # nobody checks their own
    morning.post("/clock", day=DAY, time="10:45"); assert "Write what they said" in told(p, p.post(f"/duties/{key}/read-back", words=" ")); assert "has checked" in told(p, p.post(f"/duties/{key}/read-back", words="I'll call the doctor by Friday")); assert "already recorded it" in told(p, p.post(f"/duties/{key}/read-back", words="Again")); e, = checked(); assert e["stage"] == "Verified" and e["happened_at"].startswith(DAY + "T10:45")
    t = words(p, u); assert "I'll call the doctor by Friday" in t and "Taken and checked" in t; clerk = staff("Orders clerk", branch); assert clerk.get(u).status_code == 403 and p.get("/duties/Hnothing/transfer").status_code == 404

def test_a_no_leaves_it_with_the_sender_and_says_so(a, morning, staff):
    b, _ = with_nurse(a, [b for _, b in sorted(worked(a, "need-line").items(), reverse=True) if b["kind"] == "recertification" and b["state"] != "done" and (b["from_whom"] or {}).get("role") == "RN"]); pid, i = b["patient"], b["from_whom"]["person"]; p = as_(a, i); to = staff("Patient care manager", every_patient(a)[pid]["branch"])
    p.post(f"/patients/{pid}/hand-over", line=b["line_id"], to=to.row["person_id"], words="Before Friday if you can"); key = next(k for k, x in every(a, "message").items() if x["about"].get("line") == b["line_id"] and x["words"] == "Before Friday if you can"); to.post(f"/handoffs/{key}/no"); t = words(p, f"/duties/{key}/transfer"); assert "Turned down" in t and "can't take it" in t and "Ask someone else" in t and "Accepted " + to.row["name"].split()[0] + " said no" in t; assert worked(a, "need-line", pid)[b["line_id"]]["from_whom"]["person"] == i
