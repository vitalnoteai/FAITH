"""Step 7, what each claim waits on and the person who says yes to it: one missing thing (HH-446), nine separate steps (HH-317), a yes that
ends when the claim changes (HH-374), a file that isn't a claim (HH-157), visit records with the state (HH-150), Indiana's law (HH-144),
the provider's own words beside each code (HH-683), and money that never touches care (HH-025, HH-604). Medicare's payment group is held
against Medicare's own test cases.
# parallel: 3
# last: these authorize and send claims, and FAITH never takes a record back
What each test expects is counted a second way from the records FAITH may read. Nothing here opens the answer key."""
import csv, html, os, re, sys
from collections import Counter, defaultdict
from datetime import date, timedelta
import pytest
sys.path.insert(0, os.path.dirname(__file__))
from conftest import A, Person
from faith import db, engine, store
from faith.engine import grouper

NOW = "known_at <= (select now_at from agency_clock)"; DAY = "2026-05-25"
def rows(a, sql, *v):
    with db.connect(a, "owner") as c: return c.execute(sql, v).fetchall()
def every(a, source): return {r["k"]: dict(r["b"], pid=r["p"]) for r in rows(a, f"select record_key k, max(patient_id) p, merged(body order by known_at, part_id) b from part where source = %s and {NOW} group by 1", source)}
def worked(a, source, pid=None): engine.ensure(a); return {r["k"]: r["b"] for r in rows(a, "select record_key k, body b from worked_out where source = %s and (%s::text is null or patient_id = %s)", source, pid, pid)}
def clean(t): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", "", t))))
def told(p, r): return clean(p.c.get(r.headers["Location"]).get_data(as_text=True)) if r.status_code in (302, 303) else clean(r.get_data(as_text=True))
def put(a, source, key, body, pid=None):
    with db.connect(a, "owner") as c: c.execute("begin"); who = c.execute("select person_id from person where login = 'cody'").fetchone()["person_id"]; c.execute("select set_config('faith.person', %s, true)", (who,)); store.put(c, source, key, body, pid, why="A test"); c.execute("commit")
def claim(a, key): return worked(a, "claim-check")[key]
def seen(p, key): t = p.text(f"/revenue/claims/{key}"); return (re.search(r'name="seen" value="([0-9a-f]+)"', t) or [0, ""])[1]
def at(cody, day=DAY, time="09:40"): cody.post("/clock", day=day, time=time)
def yes(p, key, **v): return p.post(f"/revenue/claims/{key}/yes", **{"seen": seen(p, key), "looked": "yes", **v})
def send(p, key): return p.post(f"/revenue/claims/{key}/send", seen=seen(p, key))
@pytest.fixture
def biller(a, cody, staff): at(cody); return staff("Biller")
def ready(a, kind="Medicare", skip=()): return [k for k, b in sorted(worked(a, "claim-check").items()) if b["stage"] == "ready for a person" and b["kind"] == kind and k not in skip]

# ---- Medicare's payment group

def test_the_group_is_the_one_medicares_own_program_gives():
    """Medicare's 211 published cases. 202 come out the same. The other nine test how their program turns away a bad date or a blank field, and FAITH reads those from its own records."""
    day = lambda x: f"{x[:4]}-{x[4:6]}-{x[6:]}"; same, other = 0, []
    for r in csv.DictReader(open(os.path.join(os.path.dirname(__file__), "outside", "medicare-grouper-cases.csv"), encoding="utf-8")):
        g = grouper.group(r["codes"].split(), day(r["last"]), r["timing"] == "1", r["source"] in ("61", "62"), dict(zip(grouper.ANSWERS, r["answers"].split(" "))), sum(int(x) for x in r["risks"] if x.strip())).hipps or "00000"
        g = "00000" if "?" in g else g; same += g == r["expected"]; other += [r] if g != r["expected"] else []
    assert same == 202 and all(r["expected"] == "00000" for r in other), other

# ---- One claim, one missing thing (HH-446)

@pytest.mark.parametrize("day", ["2026-03-20", DAY, "2026-09-30"])
def test_each_held_claim_names_one_missing_thing_and_who_has_it(a, cody, day):
    at(cody, day); l = worked(a, "claim-check"); held = {k: b for k, b in l.items() if b["held"]}; assert held; claims = every(a, "claims"); orders = defaultdict(list); visits = every(a, "visits"); docs = {d["visit_id"]: d for d in sorted(every(a, "documents").values(), key=lambda d: d["known_at"] or "") if d.get("visit_id") and d["kind"].startswith("Visit note")}
    for o in every(a, "orders").values(): orders[o["pid"]].append(o)
    for k, b in held.items(): assert b["one"]["what"] and b["one"]["says"] and b["one"]["who"]["name"] and b["one"]["id"] not in b["also"] and not b["sent"], k
    for k, b in l.items():          # a second count, straight from the orders and the notes
        c = claims[k]; first = min((o["taken"] for o in orders[c["pid"]] if o.get("diagnoses")), default=None); bad = []
        for o in orders[c["pid"]]:
            begins = re.search(r"Certification (\S+) to", o.get("text") or ""); begins = begins[1] if begins else o["taken"]
            if not o.get("signed") and o["taken"] <= c["to"] and begins <= c["to"] and (not o.get("diagnoses") or not any(x.get("diagnoses") and o["taken"] < x["taken"] <= c["from"] for x in orders[c["pid"]])): bad.append(o)
        notes = [i for i in c["visit_ids"] if not (docs.get(i) or {}).get("signed_at")]; states = {x["id"]: x["state"] for x in b["checks"]}
        assert (states["notes"] == "missing") == bool(notes), (k, notes); assert ("missing" in (states["plan"], states["orders"])) == bool(bad), (k, bad, first)
        if (bad or notes) and not b["sent"]: assert b["held"], k

def test_the_page_puts_the_one_thing_first_and_names_the_office_that_has_it(a, biller):
    k, b = next((k, b) for k, b in sorted(worked(a, "claim-check").items()) if b["held"] and b["one"]["id"] == "face" and b["kind"] == "Medicare"); t = clean(biller.text(f"/revenue/claims/{k}")); i = t.index("Held for one thing: " + b["one"]["what"])
    assert i < t.index("Billing period") and f"the piece comes from {b['one']['who']['holder']}" in t and f"{b['days_to_file']} days left to file" in t and b["one"]["who"]["name"] in t and "Nothing here asks for another visit" in t
    assert "Authorize" not in t[:i + 2000].split("Check Source")[0]; r = yes(biller, k); assert "can't be authorized yet" in told(biller, r) and claim(a, k)["yes"] is None

# ---- A yes, and what ends it (HH-317, HH-374, OD-11)

def test_a_changed_visit_ends_the_yes_and_a_line_break_does_not(a, biller):
    one, two = ready(a)[:2]
    for k in (one, two): assert "Authorized" in told(biller, yes(biller, k)); assert claim(a, k)["stage"] == "authorized"
    v = every(a, "claims")[one]["visit_ids"][0]; pid = one[:7]; put(a, "visits", v, {"date": every(a, "claims")[one]["from"], "visit_type": "PRN"} | ({"date": every(a, "claims")[one]["to"]} if every(a, "visits")[v]["date"] == every(a, "claims")[one]["from"] else {}), pid)
    d = next(k for k, x in every(a, "documents").items() if x.get("visit_id") == every(a, "claims")[two]["visit_ids"][0]); x = every(a, "documents")[d]; put(a, "documents", d, {"text": x["text"].replace(". ", ".\n", 1) + "\n"}, two[:7])
    b = claim(a, one); assert b["stage"] == "changed since the yes" and b["changed"] == ["the visits"]; assert claim(a, two)["stage"] == "authorized"
    t = told(biller, send(biller, one)); assert "Somebody has to look again" in t and claim(a, one)["sent"] is None
    assert "with a made-up receipt" in told(biller, send(biller, two)) and claim(a, two)["sent"] == DAY
    assert "Authorized" in told(biller, yes(biller, one)) and claim(a, one)["stage"] == "authorized", "a new yes covers what it says now"

@pytest.mark.parametrize("field, value, says", [("expected_cents", 100, "the amount"), ("payer_id", "PAY-2", "the payer"), ("to", None, "the dates")])
def test_every_material_part_of_a_claim_is_covered(a, biller, field, value, says):
    k = next(k for k in ready(a, "Medicare Advantage") if every(a, "claims")[k]["payer_id"] != value); assert "Authorized" in told(biller, yes(biller, k)); c = every(a, "claims")[k]
    put(a, "claims", k, {field: value or (date.fromisoformat(c["to"]) - timedelta(0)).isoformat() if field != "to" else (date.fromisoformat(c["from"]) - timedelta(1)).isoformat()} if field != "to" else {"from": (date.fromisoformat(c["from"]) - timedelta(1)).isoformat()}, k[:7])
    b = claim(a, k); assert says in b["changed"] and b["stage"] != "authorized"

def test_a_page_that_got_old_cant_be_used(a, biller):
    k = ready(a)[2]; old = seen(biller, k); put(a, "claims", k, {"expected_cents": every(a, "claims")[k]["expected_cents"] + 100}, k[:7]); assert "changed since you opened the page" in told(biller, yes(biller, k, seen=old)) and claim(a, k)["yes"] is None

def test_a_claim_goes_once_and_only_after_a_named_yes(a, biller, staff):
    k = ready(a)[3]; assert "Nobody has said yes" in told(biller, send(biller, k)); assert "Check the box" in told(biller, yes(biller, k, looked=""))
    assert "Authorized" in told(biller, yes(biller, k)); assert "already said yes" in told(biller, yes(biller, k)); s = seen(biller, k)
    r = [told(biller, biller.post(f"/revenue/claims/{k}/send", seen=s)) for _ in range(2)]; assert "made-up receipt" in r[0] and "bill for it twice" in r[1]
    b = claim(a, k); steps = [(w["step"], bool(w["name"])) for w in b["work"]]; assert steps == [("yes", True), ("sent", True)] and b["yes"]["name"] == rows(a, "select name from person where role = 'Biller' order by person_id limit 1")[0]["name"] and "Stand-in" in b["work"][1]["receipt"]
    for role, code in (("Coder", 403), ("Quality lead", 403), ("RN", 403), ("Orders clerk", 403)): p = staff(role); assert p.post(f"/revenue/claims/{k}/yes", looked="yes", seen=s).status_code == code, role
    for role in ("Quality lead", "RN", "Orders clerk", "Director of nursing", "Compliance lead"): p = staff(role); assert p.get(f"/revenue/claims/{k}").status_code == 403 and p.get("/revenue/claims").status_code == 403, role

def test_a_yes_can_be_taken_back(a, biller):
    k = ready(a)[4]; yes(biller, k); assert "Say why" in told(biller, biller.post(f"/revenue/claims/{k}/taken-back")); assert "taken back" in told(biller, biller.post(f"/revenue/claims/{k}/taken-back", note="Wrong patient's file was open")); assert claim(a, k)["stage"] == "ready for a person" and "Nobody has said yes" in told(biller, send(biller, k))

# ---- A file isn't a claim (HH-157)

def test_ten_claims_go_and_three_come_back(a, biller, cody):
    """The file is accepted for all ten. Three of the claims in it aren't. Seven wait on the payer, three wait on somebody here, and each has its own day count."""
    went = {r["k"]: r["s"] or "9" for r in rows(a, "select record_key k, max(body->>'sent') s from part where source = 'claims' group by 1")}; ten = sorted(ready(a, skip=ready(a)[:5]), key=lambda k: went[k], reverse=True)[:10]; assert len(ten) == 10 and went[ten[0]] > "2026-05-29"          # the made-up billing office sends its own later
    for k in ten: yes(biller, k); send(biller, k)
    for k in ten: assert "Written down" in told(biller, biller.post(f"/revenue/claims/{k}/reply", what="file accepted"))
    for k in ten: b = claim(a, k); assert b["stage"] == "sent", "a yes to the file isn't a yes to the claim"; assert "isn't a yes to the claim" in next(x["says"] for x in b["nine"] if x["name"] == "Acknowledged")
    assert "Write down what it said" in told(biller, biller.post(f"/revenue/claims/{ten[0]}/reply", what="claim rejected"))
    for i, k in enumerate(ten): biller.post(f"/revenue/claims/{k}/reply", what="claim rejected" if i < 3 else "claim accepted", note="The doctor's number doesn't match" if i < 3 else "")
    got = Counter(claim(a, k)["stage"] for k in ten); assert got == {"rejected": 3, "accepted": 7}; t = clean(biller.text("/revenue/claims?show=ready"))
    for k in ten[:3]:
        b = claim(a, k); left = (date.fromisoformat(b["last_day"]).replace(year=2027) - date.fromisoformat(DAY)).days; assert b["days_to_file"] == left and f"{left} days left" in t; assert "say yes again" in told(biller, send(biller, k))
        yes(biller, k); assert "made-up receipt" in told(biller, send(biller, k)) and claim(a, k)["stage"] == "sent"
    at(cody, "2026-05-29", "09:40"); assert claim(a, ten[0])["stage"] == "can't tell if it went" and claim(a, ten[5])["stage"] == "accepted"; at(cody)

# ---- The state's visit record (HH-150)

def test_a_medicaid_visit_the_state_turned_down_holds_its_claim(a, cody):
    at(cody, "2026-11-30", "23:59"); l = worked(a, "claim-check"); evv = {r["visit_id"]: r for r in every(a, "electronic-visit-verification").values()}; n = 0
    for k, b in l.items():
        x = next(c for c in b["checks"] if c["id"] == "evv")
        if b["kind"] != "Medicaid": assert x["state"] == "not needed"; continue
        bad = {i for i in b["visit_ids"] if evv[i]["state_reply"] != "Accepted"}; assert set(x["more"]) == bad and (x["state"] == "missing") == bool(bad), k; n += len(bad)
    assert n == 94; at(cody)

def test_a_visit_moved_after_the_clock_in_is_caught_before_billing(a, biller):
    k = ready(a, "Medicaid")[-1]; v = every(a, "claims")[k]["visit_ids"][0]; s = every(a, "visits")[v]["start"]; put(a, "visits", v, {"start": s[:11] + "05:15" + s[16:]}, k[:7])
    b = claim(a, k); assert b["held"] and b["one"]["id"] == "evv" and "start time" in b["one"]["says"] and b["one"]["what"].startswith("the state's yes")

# ---- Indiana (HH-144)

def test_indianas_law_covers_the_commercial_claim_and_not_the_medicaid_one(a, biller, cody):
    at(cody, "2026-07-06"); one = next(k for k in ready(a, "Medicare Advantage")); two = ready(a, "Medicaid")[0]; plan = every(a, "claims")[one]["payer_id"]; assert claim(a, one)["law"] is None; put(a, "agency-setting", "state", dict(value="Indiana"))
    for kind in ("Medicare Advantage", "Commercial"): put(a, "payers", plan, {"kind": kind}); assert claim(a, one)["law"]["source"] == "IC 27-1-52-9" and claim(a, one)["stage"] == "ready for a person" and claim(a, two)["law"] is None, kind          # no plan in the made-up agency is commercial, so this one is made one
    t = clean(biller.text(f"/revenue/claims/{one}")); assert "Indiana law asks for this" in t and "Indiana law" not in clean(biller.text(f"/revenue/claims/{two}"))
    for k in (one, two): yes(biller, k); b = claim(a, k); assert b["yes"]["name"] and b["yes"]["at"][:10] == "2026-07-06"
    at(cody, "2026-06-20"); put(a, "payers", plan, {"kind": "Commercial"}); assert claim(a, ready(a, "Commercial")[0])["law"] is None, "it starts July 1"; put(a, "agency-setting", "state", dict(value=None)); put(a, "payers", plan, {"kind": "Medicare Advantage"}); at(cody)

# ---- The provider's own words (HH-683)

def flat(t): return re.sub(r"\W+", " ", (t or "").lower()).strip()
def test_thirty_three_diagnoses_no_provider_wrote_show_none_and_no_other_code(a, cody, staff):
    at(cody, "2026-11-30", "23:59"); l = worked(a, "code-line"); docs = defaultdict(list); wrote = ("Hospital discharge summary", "Visit note from the ordering office", "Office problem list")
    for d in every(a, "documents").values():
        if d["kind"] in wrote: docs[d["pid"]].append(flat(d["text"]))
    want = {(o["pid"], x["code"]) for o in every(a, "orders").values() for x in o.get("diagnoses") or () if not any(flat(x["words"]) in t for t in docs[o["pid"]])}; got = {(b["patient"], b["code"]) for b in l.values() if b["provider_words"] == "none"}
    assert got == want and len(got) == 33; coder = staff("Coder"); mine = defaultdict(set)
    for b in l.values(): mine[b["patient"]].add(b["code"])
    for pid, code in sorted(got)[:12]:
        t = clean(coder.text(f"/patients/{pid}/codes?code={code}")); assert "The provider's words none" in t; assert set(re.findall(r"\b[A-TV-Z]\d[0-9A-Z](?:\.[0-9A-Z]{1,4})?\b", t)) <= mine[pid], "no code that isn't on the plan"
    at(cody)

def test_a_coder_decides_and_the_claim_hears_it(a, biller, staff):
    l = {k: b for k, b in worked(a, "code-line").items() if b["provider_words"] == "none" and b["looked"] and b["state"] == "none"}; cl = worked(a, "claim-check"); b = l[sorted(l)[0]]; pid, code = b["patient"], b["code"]; coder = staff("Coder"); u = f"/patients/{pid}/codes"; page = every(a, "documents")[b["looked"][0]["doc_id"]]
    assert "doesn't say those words" in told(coder, coder.post(f"{u}/found", code=code, doc=b["looked"][0]["doc_id"], words="severely malnourished since the spring")); assert "Asked." in told(coder, coder.post(f"{u}/ask", code=code)) and "already asked" in told(coder, coder.post(f"{u}/ask", code=code))
    sent = [r for r in every(a, "outside-request").values() if r.get("patient") == pid and (r.get("about") or {}).get("kind") == "code"]; assert len(sent) == 1 and "$" not in sent[0]["words"] and "Is it in your record?" in sent[0]["words"]; assert worked(a, "code-line", pid)[f"{pid}-{code}"]["state"] == "asked the office"
    assert staff("RN").post(f"{u}/off", code=code, words="x").status_code == 403; assert "Say why" in told(coder, coder.post(f"{u}/off", code=code)); assert "comes off" in told(coder, coder.post(f"{u}/off", code=code, words="The office says it was never diagnosed")).lower()
    after = worked(a, "code-line", pid)[f"{pid}-{code}"]; assert after["state"] == "comes off" and "already came off" in told(coder, coder.post(f"{u}/off", code=code, words="again"))
    for k, c in worked(a, "claim-check", pid).items(): assert code not in c["covers"]["codes"] and code not in next(x["more"] for x in c["checks"] if x["id"] == "diagnosis"), k
    b = l[sorted(l)[1]]; page = every(a, "documents")[b["looked"][0]["doc_id"]]; some = " ".join(page["text"].split()[3:8]); assert "with the page it's on" in told(coder, coder.post(f"/patients/{b['patient']}/codes/found", code=b["code"], doc=b["looked"][0]["doc_id"], words=some)); assert worked(a, "code-line", b["patient"])[f"{b['patient']}-{b['code']}"]["state"] == "a coder found the words"

def test_taking_a_code_off_ends_a_yes_that_covered_it(a, biller, staff):
    """A coder found the words, the claim got its yes, and then the coder took the code off. The yes covered it, so it's out."""
    k, b = next((k, b) for k, b in sorted(worked(a, "claim-check").items()) if b["held"] and b["one"]["id"] == "diagnosis" and not b["also"] and len(b["one"]["more"]) == 1); code = b["one"]["more"][0]; pid = k[:7]; coder = staff("Coder"); line = worked(a, "code-line", pid)[f"{pid}-{code}"]; doc = line["looked"][0]["doc_id"]
    coder.post(f"/patients/{pid}/codes/found", code=code, doc=doc, words=" ".join(every(a, "documents")[doc]["text"].split()[3:8])); assert claim(a, k)["stage"] == "ready for a person"; assert "Authorized" in told(biller, yes(biller, k)) and code in str(claim(a, k)["covers"])
    coder.post(f"/patients/{pid}/codes/off", code=code, words="The page was about somebody else"); b = claim(a, k); assert b["stage"] == "changed since the yes" and b["changed"] == ["a diagnosis"]; assert "Somebody has to look again" in told(biller, send(biller, k)) and claim(a, k)["sent"] is None

# ---- Money stays away from care (HH-025, HH-604)

def test_the_payment_effect_never_moves_a_clinical_line(a, cody):
    at(cody); k = next(k for k, b in sorted(worked(a, "claim-check").items()) if b["held"] and b["one"]["id"] == "plan"); pid = k[:7]; strip = lambda: {x: {f: v for f, v in b.items()} for x, b in worked(a, "need-line", pid).items()}; before = strip(); assert before; was = every(a, "claims")[k]["expected_cents"]
    for amount in (0, -50000, 9900000): put(a, "claims", k, {"expected_cents": amount}, pid); assert strip() == before, amount
    put(a, "claims", k, {"expected_cents": was}, pid)

def test_it_chases_the_unsigned_plan_and_never_mentions_the_number_of_visits(a, cody, staff):
    at(cody); l = worked(a, "claim-coming"); chase = [b for b in l.values() if any(x["id"] == "plan" for x in b["missing"])]; assert chase and all(b["one"]["who"]["role"] == "Orders clerk" for b in chase if b["one"]["id"] == "plan"); p = staff("Biller"); limit = every(a, "visits")
    bad = re.compile(r"threshold|LUPA|low.visit|visits? short|more visits? (would|to (reach|get|earn|pay|bill|make))|full payment", re.I); texts = [clean(p.text(u)) for u in ("/revenue/claims?show=coming", "/revenue/claims", "/revenue/claims?show=ready", *(f"/revenue/claims/{k}" for k in sorted(worked(a, "claim-check"))[:6]))]
    for t in texts: assert not bad.search(t), bad.search(t)
    for s in ("claim-check", "claim-coming", "gap-line", "need-line"): assert not (m := bad.search(" ".join(str(b) for b in worked(a, s).values()))), (s, m)
    for b in worked(a, "need-line").values(): assert "$" not in str(b), b["line_id"]

def test_an_unsigned_note_reaches_the_person_who_wrote_it(a, cody):
    at(cody, "2026-11-30", "23:59"); l = worked(a, "need-line"); vs = every(a, "visits"); signed = {d["visit_id"] for d in every(a, "documents").values() if d.get("visit_id") and d["kind"].startswith("Visit note") and d.get("signed_at")}
    bad = {i for c in every(a, "claims").values() for i in c["visit_ids"] if i not in signed}; lines = {b["record"][1]: b for b in l.values() if ":unsigned:" in b["line_id"] and b["state"] != "done"}; assert set(lines) == bad and len(bad) == 33
    here = {r["i"] for r in rows(a, "select person_id i from person where active")}
    for i, b in lines.items(): assert b["from_whom"].get("person") == vs[i]["staff_id"] or vs[i]["staff_id"] not in here, i
    at(cody)

def test_only_the_writer_can_say_an_unsigned_note_is_theirs_and_it_carries_todays_date(a, cody):
    at(cody); l = worked(a, "mismatch-claim"); vs = every(a, "visits"); here = {r["i"]: r["l"] for r in rows(a, "select person_id i, login l from person where active")}; note = lambda i: max(((k, x) for k, x in every(a, "documents").items() if x.get("visit_id") == i and x["kind"].startswith("Visit note")), key=lambda t: t[1]["known_at"])
    text = {x["visit_id"] for x in every(a, "documents").values() if x.get("visit_id") and x.get("text")}; mates = defaultdict(set)
    for r in rows(a, "select t.staff_id i, t.patient_id p from care_team t join person p on p.person_id = t.staff_id where p.active and p.role in ('RN', 'LPN', 'PT', 'PTA', 'OT', 'ST') and t.from_at <= (select now_at from agency_clock)"): mates[r["p"]].add(r["i"])
    i = next(v for _, b in sorted(l.items()) if b["flag"] == "unsigned_note_on_claim" and (v := b["visit"]) in text and (w := vs[v]["staff_id"]) in mates[v[:7]] and mates[v[:7]] - {w}); key, was = note(i); me = vs[i]["staff_id"]; p = Person(a, here[me], a["staff_password"]); other = Person(a, here[min(mates[i[:7]] - {me})], a["staff_password"])
    assert "Settle the unsigned note" in clean(p.text(f"/patients/{i[:7]}/needs")); form = dict(mine="yes", document=key)
    assert other.post(f"/visits/{i}/attest", **form).status_code == 403; assert "Check the box" in told(p, p.post(f"/visits/{i}/attest", document=key)); assert "today's date" in told(p, p.post(f"/visits/{i}/attest", **form)) and "already signed for" in told(p, p.post(f"/visits/{i}/attest", **form))
    now = note(i)[1]; assert now["signed_at"] is None and now["text"] == was["text"] and now["attested"]["at"][:10] == DAY and now["attested"]["by"] == me; assert not any(b["visit"] == i for b in worked(a, "mismatch-claim").values()) and not any(i in x["more"] for b in worked(a, "claim-check", i[:7]).values() for x in b["checks"] if x["id"] == "notes"); assert not any(":unsigned:" in b["line_id"] and b["record"][1] == i and b["state"] != "done" for b in worked(a, "need-line", i[:7]).values())

def test_an_aide_settles_their_own_note_and_so_does_somebody_who_left_the_team(a, cody):
    """An aide's job doesn't open the chart, and a nurse who left the team can't open it either. Each sees their own unsigned note and nothing else."""
    at(cody); lines = [b for b in worked(a, "need-line").values() if b["kind"] == "note" and b["state"] != "done"]; who = {r["i"]: r for r in rows(a, "select person_id i, login l, role r from person where active")}
    aide = next(b for b in lines if who.get(b["from_whom"].get("person"), {}).get("r") == "AIDE"); nurse = next(b for b in lines if b is not aide and who.get(b["from_whom"].get("person"), {}).get("r") == "RN" and b["patient"] != aide["patient"])
    with db.connect(a, "owner") as c: c.execute("delete from care_team where staff_id = %s and patient_id = %s", (nurse["from_whom"]["person"], nurse["patient"]))
    for b in (aide, nurse):
        v, p = b["record"][1], Person(a, who[b["from_whom"]["person"]]["l"], a["staff_password"]); link = f"/my/notes/{v}"; assert link in p.text("/") and "Not signed" in clean(p.text(link)); assert p.get(f"/patients/{b['patient']}/codes").status_code in (403, 404)
        doc = re.search(r'name="document" value="([^"]+)"', p.text(link))[1]; assert "today's date" in told(p, p.post(f"/visits/{v}/attest", mine="yes", document=doc)); assert link not in p.text("/") and "It's signed for" in clean(p.text(link)); assert not any(x["record"][1] == v and x["kind"] == "note" and x["state"] != "done" for x in worked(a, "need-line", b["patient"]).values())
    other = Person(a, who[next(i for i, r in who.items() if r["r"] == "RN" and i != nurse["from_whom"]["person"])]["l"], a["staff_password"]); v = nurse["record"][1]; assert other.get(f"/my/notes/{v}").status_code == 404 and other.post(f"/visits/{v}/attest", mine="yes", document="x").status_code == 403

def test_a_statement_goes_on_the_newest_version_of_a_note(a, cody):
    at(cody); who = {r["i"]: r["l"] for r in rows(a, "select person_id i, login l from person where active")}; b = next(b for b in worked(a, "need-line").values() if b["kind"] == "note" and b["state"] != "done" and b["from_whom"].get("person") in who); v = b["record"][1]; p = Person(a, who[b["from_whom"]["person"]], a["staff_password"]); old = re.search(r'name="document" value="([^"]+)"', p.text(f"/my/notes/{v}"))[1]
    x = every(a, "documents")[old]; put(a, "documents", old + "-B", {f: y for f, y in x.items() if f not in ("pid", "attested")} | {"text": x["text"] + " Added after."}, b["patient"]); assert "newer version" in told(p, p.post(f"/visits/{v}/attest", mine="yes", document=old)) and not every(a, "documents")[old].get("attested")
