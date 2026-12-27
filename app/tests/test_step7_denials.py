"""Asking a plan in time, a denial and its appeal, and Medicare's requests for records: RV02, RV03, RV06, the list of denials, the two record
request pages and the lesson at its desk. Requirements HH-684 (the 24 packets), HH-685 (every denial names its missing piece or its proof),
HH-025 (nobody blamed) and TST-317's rule that a person does each step. What the pages say is checked against the records as they were loaded.
# parallel: 2
# last: these ask, say yes and send, and FAITH never takes a record back"""
import html, os, re, sys, threading
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
import pytest
sys.path.insert(0, os.path.dirname(__file__))
from conftest import Person
from faith import db, engine, store
from faith.rules import library

AFTER = datetime(2027, 3, 1); FACE = "No timely face-to-face visit in the record"; NOT_SENT = "Records not received"; ABOVE = "Visits above the approved number"
def rows(a, sql, *v):
    with db.connect(a, "owner") as c: return c.execute(sql, v).fetchall()
def worked(a, kind): engine.ensure(a); return {r["k"]: r["b"] for r in rows(a, "select record_key k, body b from worked_out where source = %s", kind)}
def text(t): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
def words(p, u): r = p.get(u); assert r.status_code == 200, (u, r.status_code); return text(r.get_data(as_text=True))
def told(p, u, **d): r = p.post(u, **d); assert r.status_code in (302, 303), (u, r.status_code); return text(p.c.get(r.headers["Location"]).get_data(as_text=True))
def seen(p, u): return re.search(r'name="seen" value="([^"]+)"', p.text(u))[1]
def steps(a, source, **same): return [r["b"] for r in rows(a, "select body b from part where source = %s" + "".join(f" and body->>'{k}' = '{v}'" for k, v in same.items()) + " order by known_at, part_id", source)]
def as_(a, role, branch=None, n=0): x = rows(a, "select login, person_id, name from person where role = %s and active and (%s::text is null or branch = %s) order by person_id offset %s limit 1", role, branch, branch, n)[0]; p = Person(a, x["login"], a["staff_password"]); p.id, p.name = x["person_id"], x["name"]; return p
def rec(a, source, key): return rows(a, "select max(patient_id) pid, max(branch) branch, merged(body order by known_at, part_id) b from part where source = %s and record_key = %s", source, key)[0]
def today(a, source):
    """The records as they stand on the agency's clock."""
    with db.as_person(a, "FAITH-ENGINE") as c: return {r["key"]: r["body"] for r in store.find(c, source)}
def write(a, source, key, body, pid):
    with db.as_person(a, "FAITH-ENGINE") as c: store.put(c, source, key, body, pid, why="A test")
def box(t, id):
    """One panel of a page, from its first tag to the one that closes it."""
    i = t.rindex("<div", 0, t.index(f'id="{id}"') + 1); n = 0
    for m in re.finditer(r"<(/?)div\b", t[i:]):
        n += -1 if m[1] else 1
        if not n: return t[i:i + m.start()]
def both(*go):
    """Two people pressing at the same moment."""
    out = [None] * len(go); ts = [threading.Thread(target=lambda i=i, f=f: out.__setitem__(i, f())) for i, f in enumerate(go)]; [t.start() for t in ts]; [t.join() for t in ts]; return out

@pytest.fixture
def monday(a, cody):
    """The busy Monday the pages were drawn on. What a test writes is taken out again after it."""
    top = rows(a, "select max(batch_id) b from batch")[0]["b"]; cody.post("/clock", day="2026-05-25", time="09:40"); yield cody
    with db.connect(a, "owner") as c: c.execute("delete from part where batch_id > %s", (top,)); c.execute("update worked_state set version = 'none'")
    engine._kept.clear()

@pytest.fixture(scope="module")
def loaded(a):
    """The records as they came in, for everybody with a denial or a record request, and the agency's own."""
    return [(r["known_at"], r["part_id"], r["source"], r["record_key"], r["patient_id"], r["branch"], r["body"]) for r in rows(a, "select part_id, source, record_key, patient_id, branch, known_at, body from part where batch_id = 1 and source <> 'chart-activity' and (patient_id is null or patient_id in (select patient_id from part where source in ('denials', 'record-requests'))) order by known_at, part_id")]
@pytest.fixture(scope="module")
def raw(loaded):
    """{source: {key: record}} as it stands at the end, with each record's parts laid over each other."""
    out = defaultdict(dict)
    for _, _, source, key, pid, _, b in loaded: out[source].setdefault(key, dict(pid=pid)).update(b)
    return out
@pytest.fixture(scope="module")
def final(loaded): return {k: {r.key: r.body for r in v} for k, v in engine.work(engine.build(loaded, AFTER, library.starting())).items() if k in ("denial-line", "record-packet", "plan-answer")}

# ---- Medicare asks for the records (HH-684)

def test_each_of_the_24_packets_is_ready_a_week_early_and_none_is_sent_without_a_name(raw, loaded):
    """Each request is run as if nobody had sent it yet, on the day it has to be ready."""
    asks = raw["record-requests"]; assert len(asks) == 24; mine = defaultdict(list); [mine[r[4]].append(r) for r in loaded]; short = 0
    for key, r in asks.items():
        day = date.fromisoformat(r["due"]) - timedelta(7); l = [x if x[2] != "record-requests" else (*x[:6], {k: v for k, v in x[6].items() if k not in ("sent", "outcome")}) for x in mine[None] + mine[r["pid"]]]
        b = next(x.body for x in engine.work(engine.build(l, datetime(day.year, day.month, day.day, 8), library.starting()))["record-packet"] if x.key == key)
        assert str(b["ready_by"]) == str(day) and b["days_left"] == 7 and b["owner"]["role"] == "Compliance lead" and str(b["owner_since"])[:10] == r["asked"], key
        assert b["state"] in ("waiting for a yes", "a page is missing") and not b["sent"] and not b["yes"], (key, b["state"])          # never on its way with nobody's name on it
        visits = [v for v in next(c for c in raw["claims"].values() if c["claim_id"] == r["claim_id"])["visit_ids"]]; assert len([x for x in b["parts"] if x["name"].startswith("Note for the")]) == len(visits), key
        if b["short"]: short += 1; assert b["short"] == ["Face-to-face visit"] and any(x["state"] == "missing" and x["says"] for x in b["parts"]), key
        else: assert str(b["ready_since"])[:10] <= str(day), key
    assert short == 3          # the three whose visit note doesn't settle it, each named from the first day

def test_a_page_nobody_signed_is_named_and_the_packet_is_not_ready(raw, loaded, final):
    """The same request with one visit's note never signed, and then with the note never written."""
    key, b = next((k, b) for k, b in sorted(final["record-packet"].items()) if not b["short"]); pid = b["patient"]; page = next(x for x in b["parts"] if x["name"].startswith("Note for the")); doc = page["record"][1]; mine = [r for r in loaded if r[4] in (None, pid)]
    def run(change): return next(x.body for x in engine.work(engine.build([r for r in map(change, mine) if r], AFTER, library.starting()))["record-packet"] if x.key == key)
    bare = run(lambda r: (*r[:6], {k: v for k, v in r[6].items() if k not in ("signed_at", "attested")}) if r[3] == doc else r); none = run(lambda r: None if r[3] == doc or r[2] == "visit-entries" else r)          # what was typed at the visit is a note nobody signed, so both go
    for x, says in ((bare, "Not signed"), (none, "No note")): assert x["short"] == [page["name"]] and x["ready_since"] is None and next(y for y in x["parts"] if y["state"] == "missing")["says"] == says, (says, x["short"])

def test_a_packet_goes_only_after_a_named_yes_on_these_very_pages(a, monday):
    lead = as_(a, "Compliance lead"); every = worked(a, "record-packet"); open_ = {k: b for k, b in every.items() if not b["sent"]}; assert len(open_) == 5
    for k in open_: assert "Nobody has said yes" in told(lead, f"/revenue/record-requests/{k}/send")
    assert not steps(a, "packet-work")
    key = min((k for k in open_ if not open_[k]["short"]), key=lambda k: open_[k]["due"]); u = f"/revenue/record-requests/{key}"; s = seen(lead, u)
    assert "Check the box" in told(lead, u + "/yes", seen=s) and "changed since you opened" in told(lead, u + "/yes", seen="older", looked="yes") and not steps(a, "packet-work")
    assert "Yes is written down" in told(lead, u + "/yes", seen=s, looked="yes") and lead.name in words(lead, u) and "already said yes" in told(lead, u + "/yes", seen=s, looked="yes")
    page = next(x for x in open_[key]["parts"] if x["record"][0] == "documents"); write(a, "documents", page["record"][1], dict(text="Somebody wrote this note again."), open_[key]["patient"])
    t = words(lead, u); assert "Somebody has to look again" in t and page["name"] in t.split("Since then:")[1][:200] and "Required" in t          # the yes is out, and the page says what changed
    assert "Somebody has to look again" in told(lead, u + "/send", seen=seen(lead, u)) and not steps(a, "packet-work", step="sent")
    other = as_(a, "Privacy officer"); assert "Yes is written down" in told(other, u + "/yes", seen=seen(other, u), looked="yes"); s = seen(lead, u)
    got = both(lambda: told(lead, u + "/send", seen=s), lambda: told(other, u + "/send", seen=s)); sent = steps(a, "packet-work", step="sent")
    assert len(sent) == 1 and sent[0]["receipt"].startswith("Stand-in ") and sorted("It already went" in t for t in got) == [False, True] and any("nothing left FAITH" in t for t in got)
    assert "It already went" in told(lead, u + "/send", seen=s) and sent[0]["receipt"] in words(lead, u) and worked(a, "record-packet")[key]["state"] == "sent"
    assert "Pick what they said" in told(lead, u + "/answer") and "Written down" in told(lead, u + "/answer", answer="Paid") and worked(a, "record-packet")[key]["state"] == "answered"

def test_a_packet_that_misses_a_page_says_so_first_and_needs_a_reason_to_go(a, monday):
    lead = as_(a, "Compliance lead"); key, b = next((k, b) for k, b in worked(a, "record-packet").items() if not b["sent"] and b["short"]); u = f"/revenue/record-requests/{key}"; t = words(lead, u)
    top = lead.text(u).split('id="rvPages"')[1].split("<tbody>")[1].split("</tr>")[0]; assert "Face-to-face visit" in top and "Missing" in top          # the page nobody has is the first line, whatever its number
    assert t.index("Missing: face-to-face visit") < t.index("Plan of care") and "The intake nurse asks the office" in t and "Say why it should go" in told(lead, u + "/yes", seen=seen(lead, u), looked="yes")
    assert "It can go now" in told(lead, u + "/yes", seen=seen(lead, u), looked="yes", note="The office says it has no other note.") and worked(a, "record-packet")[key]["state"] == "ready to send"

def test_the_compliance_lead_owns_the_requests_and_sees_no_dollars(a, monday):
    lead = as_(a, "Compliance lead"); assert "$" not in lead.text("/revenue/record-requests").split("<main")[1] and lead.name in words(lead, "/revenue/record-requests")
    for k in worked(a, "record-packet"): t = lead.text(f"/revenue/record-requests/{k}").split("<main")[1]; assert "$" not in text(t), k
    assert lead.get("/revenue/appeals").status_code == 403 and lead.get("/revenue/appeals/denials-00001").status_code == 403
    for w in ("yes", "file", "stand", "answer", "note"): assert lead.post(f"/revenue/appeals/denials-00001/{w}").status_code == 403, w
    clerk = as_(a, "Authorization clerk"); assert clerk.get("/revenue/record-requests").status_code == 403 and clerk.get("/revenue/appeals").status_code == 403
    money = as_(a, "Finance lead"); k = next(k for k, b in worked(a, "record-packet").items() if b["short"] and not b["sent"]); t = words(money, f"/revenue/record-requests/{k}"); assert "blood pressure" not in t and "/yes" not in money.text(f"/revenue/record-requests/{k}")
    for p in (money, clerk):
        for w in ("took", "yes", "send", "answer", "note"): assert p.post(f"/revenue/record-requests/{k}/{w}", note="x", looked="yes").status_code == 403, w          # only the people whose job it is say yes or send
    assert not steps(a, "packet-work") and not steps(a, "appeal-work")

# ---- Every denial, right or wrong (HH-685)

def test_each_denial_names_the_missing_piece_and_who_had_it_or_proves_the_payer_wrong(raw, final):
    lines, denials = final["denial-line"], raw["denials"]; assert set(lines) == set(denials) and len(lines) == 140
    fax = defaultdict(list); [fax[f["pid"]].append((k, f)) for k, f in raw["faxes"].items() if f.get("to") == "payer" or "payer" in str(f.get("to", "")).lower() or f.get("claim_id")]
    for k, b in lines.items():
        x = denials[k]; days = date.fromisoformat(x["denied"]) + timedelta(int(raw["payers"][x["payer_id"]]["appeal_days"])); assert str(b["appeal_due"])[:10] == min(str(days), x["appeal_due"]), (k, b["appeal_due"])          # the plan's own rule and its letter, whichever is sooner
        if b["reason"] == NOT_SENT:
            assert b["right"] == "no" and len(b["proof"]) == 1 and b["proof"][0]["record"][0] == "faxes", k; f = raw["faxes"][b["proof"][0]["record"][1]]
            assert f["pid"] == b["patient"] and f["result"] == "Delivered" and f["at"][:10] < denials[k]["denied"] and f"{f['pages']} pages" in b["proof"][0]["what"], k
        elif b["reason"] == FACE:
            office = raw["referral-offices"][next(r for r in raw["referrals"].values() if r["pid"] == b["patient"])["office_id"]]["name"].replace(" (made up)", "")
            assert b["right"] == "yes" and b["piece"].startswith("a face-to-face visit") and b["holder"] == office and b["began"]["role"] == "Intake nurse", k
            start = date.fromisoformat(next(r for r in raw["referrals"].values() if r["pid"] == b["patient"])["first_visit"]); seen_on = [date.fromisoformat(d["dated"]) for d in raw["documents"].values() if d["pid"] == b["patient"] and d["kind"] == "Visit note from the ordering office"]
            assert ("inside the dates" in b["piece"]) == (not any(start - timedelta(90) <= d <= start + timedelta(30) for d in seen_on)), k          # the two kinds of trouble with that visit aren't mixed up
        elif b["right"] == "yes": assert re.fullmatch(r".+'s approval for \d+ visits?", b["piece"]) and b["holder"] and b["began"]["role"] == "Authorization clerk", k
        else:
            mine = next(c for c in raw["claims"].values() if c["claim_id"] == b["claim_id"]); auths = [raw["authorizations"][x["record"][1]] for x in b["proof"]]; days = [raw["visits"][v]["date"] for v in mine["visit_ids"]]
            assert b["right"] == "no" and all(x["pid"] == b["patient"] and x["answer"] == "Approved" for x in auths) and all(any(x["first_day"] <= d <= x["last_day"] for x in auths) for d in days), k          # each day the payer turned down is inside an approval
    n = Counter((b["reason"], b["right"]) for b in lines.values()); assert n == {(NOT_SENT, "no"): 53, (FACE, "yes"): 60, (ABOVE, "yes"): 15, (ABOVE, "no"): 12}

def test_a_fax_that_failed_is_not_proof(loaded, final):
    """The same denial with its one receipt changed to say the fax never got there: FAITH stops calling the payer wrong and names the piece."""
    key, b = next((k, b) for k, b in sorted(final["denial-line"].items()) if b["reason"] == NOT_SENT); fax = b["proof"][0]["record"][1]
    mine = [(*r[:6], r[6] | {"result": "Failed"}) if r[3] == fax and "result" in r[6] else r for r in loaded if r[4] in (None, b["patient"])]
    x = next(x.body for x in engine.work(engine.build(mine, AFTER, library.starting()))["denial-line"] if x.key == key); assert x["right"] == "can't tell" and x["piece"] == "proof the records were sent" and not x["proof"], x["right"]

def test_an_appeal_is_filed_once_and_only_on_a_yes_for_this_packet(a, monday):
    biller, lead = as_(a, "Biller"), as_(a, "Billing lead"); key = min(k for k, b in worked(a, "denial-line").items() if b["reason"] == NOT_SENT and b["state"] == "appeal it"); b = worked(a, "denial-line")[key]; u = f"/revenue/appeals/{key}"; t = words(biller, u)
    assert "The payer was wrong" in t and b["proof"][0]["what"] in t and "Nobody has said yes" in told(biller, u + "/file", seen=seen(biller, u)) and not steps(a, "appeal-work")
    assert "Check the box" in told(biller, u + "/yes", seen=seen(biller, u)) and "Yes is written down" in told(biller, u + "/yes", seen=seen(biller, u), looked="yes")
    write(a, "faxes", b["proof"][0]["record"][1], dict(pages=2), b["patient"]); t = words(biller, u); assert "Somebody has to look again" in t and "The fax receipt changed." in t.split("Since then:")[1] and "2 pages went by fax" in t          # the proof isn't what that person read
    assert "Somebody has to look again" in told(biller, u + "/file", seen=seen(biller, u)) and not steps(a, "appeal-work", step="filed")
    assert "Yes is written down" in told(lead, u + "/yes", seen=seen(lead, u), looked="yes"); s = seen(lead, u); got = both(lambda: told(lead, u + "/file", seen=s), lambda: told(biller, u + "/file", seen=s)); sent = steps(a, "appeal-work", step="filed")
    assert len(sent) == 1 and sum("already went" in t for t in got) == 1 and any("nothing left FAITH" in t for t in got) and worked(a, "denial-line")[key]["state"] == "waiting for an answer"
    t = words(biller, u); assert sent[0]["receipt"] in t and "Say yes to this appeal" not in t and "Written down" in told(biller, u + "/answer", answer="Paid on appeal", seen="x") and worked(a, "denial-line")[key]["state"] == "won"

def test_an_order_out_for_signature_leaves_the_denial_page_working_and_the_letter_says_only_what_the_payer_needs(a, monday):
    """An order sent to the doctor writes a request about the order, in words. The denial page once took every request to be about a denial, and broke."""
    biller = as_(a, "Biller"); said_no = {b["claim_id"] for b in today(a, "denials").values()}          # no payer in the made-up year is wrong about this visit, so three say so here
    for k, b in [(k, b) for k, b in sorted(today(a, "claims").items()) if b["payer_id"] == "PAY-1" and b.get("sent") and b["status"] == "Sent" and k not in said_no and k.endswith("C01")][:3]: write(a, "denials", f"D-TEST-{k}", dict(claim_id=k, patient_id=b["patient_id"], payer_id="PAY-1", denied="2026-05-22", reason=FACE, appeal_due="2026-09-19", appealed=None, outcome="Open"), b["patient_id"])
    l = {k: b for k, b in worked(a, "denial-line").items() if k.startswith("D-TEST-") and b["right"] == "no"}; key = min(l); b = l[key]; assert b["state"] == "appeal it"
    write(a, "outside-request", "R-TEST-SIGN", dict(what="Signature", patient=b["patient"], about="Signature: plan of care", words="Please sign this order."), b["patient"]); t = words(biller, f"/revenue/appeals/{key}"); assert "The payer was wrong" in t
    letter = t[t.index("We're appealing your denial"):t.index("Please review the claim again")]; assert "Our record shows this: - Care started" in letter and "separate check" not in letter and ".." not in letter
def test_nobody_can_appeal_without_the_missing_piece_and_letting_it_stand_takes_a_reason(a, monday):
    biller = as_(a, "Biller"); key, b = next((k, b) for k, b in sorted(worked(a, "denial-line").items()) if b["reason"] == FACE and b["state"] == "decide"); u = f"/revenue/appeals/{key}"; t = words(biller, u)
    assert f"Missing: {b['piece']}" in t and b["holder"] in t and "nothing to say yes to" in told(biller, u + "/yes", looked="yes", seen=seen(biller, u)) and "Nobody has said yes" in told(biller, u + "/file", seen=seen(biller, u))
    assert "Asked." in told(biller, u + "/ask", seen=seen(biller, u)) and "already asked" in told(biller, u + "/ask") and len([x for x in steps(a, "outside-request") if (x.get("about") or {}).get("denial") == key]) == 1
    assert "Say why" in told(biller, u + "/stand", seen=seen(biller, u)) and "It stands" in told(biller, u + "/stand", seen=seen(biller, u), note="The office has no other visit.") and worked(a, "denial-line")[key]["state"] == "let stand"
    assert "Open it again first" in told(biller, u + "/yes", looked="yes") and "open again" in told(biller, u + "/again", note="The office found one.") and worked(a, "denial-line")[key]["state"] == "decide"

def test_a_backup_for_an_appeal_has_to_say_yes_before_it_moves(a, monday):
    one, two = as_(a, "Biller"), as_(a, "Biller", n=1); key, b = next((k, b) for k, b in sorted(worked(a, "denial-line").items()) if b["state"] == "appeal it" and b["days_left"] > 10); u = f"/revenue/appeals/{key}"; own = b["owner"]["name"]; other = next(p for p in (one, two) if p.name != own)
    assert "still ahead" in told(one, u + "/backup", to=other.id, day="2026-05-20", time="09:00") and "Ask for an answer before that" in told(one, u + "/backup", to=other.id, day="2027-01-01", time="09:00")
    assert f"Asked {other.name}. It stays with {own}" in told(one, u + "/backup", to=other.id, day="2026-05-26", time="12:00") and re.search(rf"Has it\s+{own}", words(one, u)) and "already asked" in told(one, u + "/backup", to=other.id, day="2026-05-26", time="12:00")
    assert "Nobody asked you" in told(as_(a, "Billing lead"), u + "/took") and "It's yours now" in told(other, u + "/took") and re.search(rf"Has it\s+{other.name}", words(one, u)) and "already answered" in told(other, u + "/took")

def test_the_list_counts_every_denial_by_reason_and_who_was_right(a, monday):
    t = words(as_(a, "Biller"), "/revenue/appeals"); n = Counter((b["reason"], b["right"]) for b in worked(a, "denial-line").values())
    for r in (NOT_SENT, FACE, ABOVE): assert f"{r} {n[r, 'yes'] + n[r, 'no']} {n[r, 'yes']} {n[r, 'no']} 0 " in t, r

# ---- The lesson, at the desk where it began

@pytest.mark.parametrize("role, url, reason", [("Intake nurse", "/operations/referrals", FACE), ("Authorization clerk", "/operations/approvals", ABOVE)])
def test_the_lesson_shows_at_its_desk_with_no_money_and_nobody_blamed(a, monday, role, url, reason):
    p = as_(a, role); t = p.text(url); panel = text(box(t, "lessons")); mine = [b for b in worked(a, "denial-line").values() if b["reason"] == reason and b["right"] == "yes" and rows(a, "select 1 from person where person_id = %s and (branch is null or branch in ('All', %s))", p.id, b["branch"])]
    assert mine and sum(int(n) for n in re.findall(r"(\d+) denials?\b", panel)[1:]) == len(mine) == int(re.search(r"(\d+) denials?", panel)[1]), (panel, len(mine))
    assert "$" not in panel and not [r["name"] for r in rows(a, "select name from person where kind = 'person'") if r["name"] in panel]
    when = [datetime.strptime(d + " 2026", "%b %d %Y") for d in re.findall(r"Last one (\w+ \d+)", panel)]; assert when == sorted(when, reverse=True)

# ---- The plan's approvals (RV02 and RV03)

def test_no_approval_holds_more_than_it_granted_and_no_visit_is_held_twice(a, monday, final, raw):
    """Two visits can't both have the last one, and one visit can't sit under two approvals."""
    for made, auths in ((worked(a, "plan-answer"), None), (final["plan-answer"], raw["authorizations"])):
        n = 0; auths = auths or {r["k"]: r["b"] for r in rows(a, "select record_key k, merged(body order by known_at, part_id) b from part where source = 'authorizations' group by 1")}; day = {r["k"]: r["d"] for r in rows(a, "select record_key k, body->>'date' d from part where source = 'visits' and body ? 'date' order by known_at, part_id")}
        for k, b in made.items():
            uses = b["uses"] or {}; every = [v for l in uses.values() for v in l]; assert len(every) == len(set(every)), k; n += len(every)
            for i, l in uses.items(): x = auths[i]; assert len(l) <= x["approved_visits"] and all(x["first_day"] <= day[v][:10] <= x["last_day"] for v in l), (k, i)
            assert not set(every) & set(b["over"] or []) and not set(every) & set(b["over_next"] or []), k
        assert n > 500, n

def test_the_balance_adds_up_and_a_denied_claim_stays_its_own_thing(a, monday):
    clerk = {b: as_(a, "Authorization clerk", b) for b in ("North", "South", "East", "West")}; plans = [(k, b) for k, b in worked(a, "plan-answer").items() if b["auth_id"]]; some = [x for x in plans if x[1]["over"]][:4] + [x for x in plans if x[1]["over_next"]][:3] + [x for x in plans if (b := x[1]) and not b["over"] and b["uses"].get(b["auth_id"])][:4]; assert len(some) > 9
    for k, b in some:
        for i in list(b["uses"])[-2:]:
            x = rec(a, "authorizations", i); t = words(clerk[x["branch"]], f"/revenue/authorizations/{i}"); granted = x["b"]["approved_visits"]; used, held = int(re.search(r"Used (\d+)", t)[1]), int(re.search(r"Held (\d+)", t)[1])
            done = [v for v in b["uses"][i] if rows(a, "select 1 from part where source = 'visits' and record_key = %s and body->>'status' = 'done' and known_at <= '2026-05-25 09:40'", v)]
            assert used + held == len(b["uses"][i]) and used == len(done) and re.search(rf"Available {granted - used - held} visits?\b", t) and f"{granted} visit" in t, (i, used, held)
    k, b = next((k, b) for k, b in plans if (b["denial"] or {}).get("open")); i = b["auth_id"]; t = words(monday, f"/revenue/authorizations/{i}"); assert "A denied claim stays its own thing" in t and "doesn't answer it" in t

def test_a_backup_takes_a_request_only_when_they_say_so(a, monday):
    clerk = as_(a, "Authorization clerk", "North"); pcm = as_(a, "Patient care manager", "North"); boss = as_(a, "Branch manager", "North"); t = clerk.text("/revenue/authorizations"); key = re.search(r'action="/revenue/authorizations/([^/"]+)/backup"', t)[1]; u, page = f"/revenue/authorizations/{key}/backup", f"/revenue/authorizations?for={key}"
    assert "No backup is set" in words(clerk, page) and "Pick somebody" in told(clerk, u, to="EMP-001", day="2026-05-25", time="11:30") and "still ahead" in told(clerk, u, to=pcm.id, day="2026-05-25", time="08:00") and not steps(a, "authorizations", why="x")
    got = both(lambda: told(clerk, u, to=pcm.id, day="2026-05-25", time="11:30", words="I'm out at noon."), lambda: told(boss, u, to=pcm.id, day="2026-05-25", time="12:00")); assert sum("Yours wasn't sent" in t for t in got) == 1 and sum(f"It stays with {clerk.name}" in t for t in got) == 1
    t = words(clerk, page); assert re.search(rf"Has it now\s+{clerk.name}", t) and "Accept by 11:30 AM" in t or "Accept by 12:00 PM" in t; assert boss.post(u + "/taken").status_code == 403
    assert "Someone wants to hand you these" in words(pcm, "/revenue/authorizations"); monday.post("/clock", day="2026-05-25", time="12:30"); t = words(clerk, page); assert "Nobody accepted by" in t and f"still {clerk.name}'s" in t and f"{boss.name} decides" in t          # nobody said yes, so it hasn't moved
    assert "It's yours now" in told(pcm, u + "/taken") and "already answered" in told(pcm, u + "/no") and re.search(rf"Has it now\s+{pcm.name}", words(clerk, page)) and re.search(rf"Specialist\s+{pcm.name}", words(clerk, f"/revenue/authorizations/{key}"))
    assert f"It stays with {pcm.name}" in told(pcm, u, to=boss.id, day="2026-05-25", time="15:00") and f"stays with {pcm.name}" in told(boss, u + "/no") and f"{boss.name} can't take it" in words(clerk, page) and re.search(rf"Has it now\s+{pcm.name}", words(clerk, page)) and "Asked" in told(pcm, u, to=clerk.id, day="2026-05-25", time="16:00")          # a no leaves it where it was, and somebody else can be asked

def test_the_day_to_ask_the_visit_and_who_makes_it_stay_apart(a, monday):
    """A plan's answer never staffs a visit, and a staffed visit never means the plan was asked."""
    t = monday.text("/revenue/authorizations?show=ask"); body = t[t.index('id="rvAsks"'):].split("</table>")[0]; got = [[text(c).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)] for r in re.findall(r"<tr[^>]*>(.*?)</tr>", body, re.S)[1:]]; assert len(got) >= 8
    first = [r[3] for r in got]; assert all("ask" in x.lower() for x in first) and all(r[4] in ("Staffed", "Nobody on it", "No day yet") for r in got)
    days = [datetime.strptime(re.match(r"\w+ \d+", x)[0] + " 2026", "%b %d %Y") for x in first if re.match(r"\w+ \d+", x)]; assert days == sorted(days)
    out = rows(a, "select record_key from part where source = 'authorizations' and known_at <= '2026-05-25 09:40' group by 1 having not bool_or(body ? 'answered')"); assert len(out) > 10 and re.search(rf"Awaiting payer {len(out)} ", words(monday, "/revenue/authorizations"))          # every request with no answer on file, counted from the records

def test_the_finance_lead_sees_the_deadlines_without_the_visits(a, monday):
    t = words(as_(a, "Finance lead"), "/revenue/authorizations"); assert "Not shown to your job" in t and "Staffed" not in t and "Assign backup" in t and as_(a, "Finance lead").post(f"/revenue/authorizations/{next(b['auth_id'] for b in worked(a, 'plan-answer').values() if b['auth_id'])}/backup", to="x").status_code == 403
    assert as_(a, "Compliance lead").get("/revenue/authorizations").status_code == 403
