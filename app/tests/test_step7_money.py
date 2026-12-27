"""The money ties out to the penny: claims, payment notices, the bank and the books, at three dates (step 7's "Done when"), with the pages
that show it (RV07, RV08, RV09, RV12 and the totals). Requirements HH-026, HH-317, HH-374 and TST-317's rule that a person does each step.
Every total is counted a second time here, straight from the loaded records, with none of the engine's code.
# parallel: 2
# last: these take money back and close balances, and FAITH never takes a record back"""
import html, os, random, re, sys, threading
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
import psycopg, pytest
sys.path.insert(0, os.path.dirname(__file__))
from conftest import Person
from faith import db, engine
from faith.areas import money
from faith.engine import claims as engine_claims

def rows(a, sql, *v):
    with db.connect(a, "owner") as c: return c.execute(sql, v).fetchall()
def worked(a, kind, whole=False): engine.ensure(a, whole); return {r["k"]: r["b"] for r in rows(a, "select record_key k, body b from worked_out where source = %s", kind)}
def text(t): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
def words(p, u): r = p.get(u); assert r.status_code == 200, (u, r.status_code); return text(r.get_data(as_text=True))
def told(p, u, **d): r = p.post(u, **d); assert r.status_code in (302, 303), (u, r.status_code); p.at = r.headers["Location"]; return text(p.c.get(p.at).get_data(as_text=True))
def token(p, u, form): t = p.text(u); return re.search(r'action="[^"]*/' + form + r'".*?name="saw" value="([^"]*)"', t, re.S)[1]
def usd(n): return f"{'-' if n < 0 else ''}${abs(n) // 100:,}.{abs(n) % 100:02d}"
def count(a, source, **same): return rows(a, "select count(*) n from part where source = %s" + "".join(f" and body->>'{k}' = '{v}'" for k, v in same.items()), source)[0]["n"]
def as_(a, role): x = rows(a, "select login, person_id, name from person where role = %s and active order by person_id limit 1", role)[0]; p = Person(a, x["login"], a["staff_password"]); p.id, p.name = x["person_id"], x["name"]; return p

@pytest.fixture
def monday(a, cody):
    """The busy Monday the pages were drawn on. What a test writes is taken out again after it."""
    top = rows(a, "select max(batch_id) b from batch")[0]["b"]; cody.post("/clock", day="2026-05-25", time="09:40"); yield cody
    with db.connect(a, "owner") as c: c.execute("delete from part where batch_id > %s", (top,)); c.execute("update worked_state set version = 'none'")
    engine._kept.clear()

@pytest.fixture(scope="module")
def loaded(a):
    """The money records as they came in: {source: [(when it was known, its key, what it said)]}."""
    out = defaultdict(list)
    for r in rows(a, "select source, record_key k, known_at t, body b from part where batch_id = 1 and source in ('claims', 'remittances', 'bank-deposits', 'ledger') order by known_at, part_id"): out[r["source"]].append((r["t"], r["k"], r["b"]))
    return out
def stood(loaded, source, now):
    """Each record of one kind as it stood at that moment."""
    out = {}
    for t, k, b in loaded[source]:
        if t <= now: out.setdefault(k, {}).update(b)
    return out
def by_month(l, day, amount):
    n = Counter()
    for r in l: n[r[day][:7]] += r[amount]
    return n

# ---- The done-when test

@pytest.mark.parametrize("day,hour,least", [("2026-04-30", "23:59", 7), ("2026-07-08", "12:00", 13), ("2026-11-30", "23:59", 23)])
def test_claims_notices_the_bank_and_the_books_agree_to_the_cent(a, cody, loaded, day, hour, least):
    cody.post("/clock", day=day, time=hour); now = datetime.fromisoformat(f"{day}T{hour}"); claims, notices, bank, books = (stood(loaded, s, now) for s in ("claims", "remittances", "bank-deposits", "ledger"))
    paid = sum(c["paid_cents"] or 0 for c in claims.values() if "paid_cents" in c); told_ = sum(r["paid_cents"] for r in notices.values()); banked = sum(d["amount_cents"] for d in bank.values()); assert paid == told_ == banked and paid > 0
    earned, came = by_month(claims.values(), "to", "expected_cents"), by_month(bank.values(), "date", "amount_cents"); ledger = {(r["month"], r["account"]): r["amount_cents"] for r in books.values()}; months = {m for m, _ in ledger}; assert months
    for m in months: assert ledger[m, "Revenue earned"] == earned[m] and ledger[m, "Cash received"] == came[m], m
    tie = worked(a, "money-tie", whole=True); want = {"paid": (paid, told_), "bank": (told_, banked)} | {f"earned-{m}": (earned[m], ledger[m, "Revenue earned"]) for m in months} | {f"cash-{m}": (came[m], ledger[m, "Cash received"]) for m in months}
    assert {k: (b["left_cents"], b["right_cents"]) for k, b in tie.items()} == want and all(b["ties"] and b["off_cents"] == 0 for b in tie.values())
    days = defaultdict(lambda: [0, 0, set()])          # each deposit against its own notices
    for r in notices.values(): x = days[f"{r['paid']}-{r['payer_id']}"]; x[0] += r["paid_cents"]; x[2].add(r["claim_id"])
    for d in bank.values(): days[f"{d['date']}-{d['payer_id']}"][1] += d["amount_cents"]
    got = worked(a, "deposit-match"); assert {k: [b["told_cents"], b["bank_cents"], set(b["claims"])] for k, b in got.items()} == dict(days) and all(b["state"] == "matched" for b in got.values())
    left = sum(c["expected_cents"] for c in claims.values()) - paid; p = as_(a, "Finance lead"); t = words(p, "/revenue/totals"); n = len(want) + 1; assert n >= least and f"{n} of {n}" in t and "Off by" not in t and t.count(usd(paid)) >= 3
    old = words(p, "/revenue/aging"); assert usd(left) in old and "Every deposit has its claims" in old

def test_one_cent_off_shows_as_one_cent_and_says_where(a, monday):
    key, d = next((r["record_key"], r["body"]) for r in rows(a, "select record_key, body from record where source = 'bank-deposits' order by record_key")); p = as_(a, "Finance lead"); b = f"{d['date']}-{d['payer_id']}"
    with db.as_person(a, p.id, p.id) as c: money.store.put(c, "bank-deposits", key, dict(amount_cents=d["amount_cents"] - 1))
    tie = worked(a, "money-tie", whole=True); assert {k for k, x in tie.items() if not x["ties"]} == {"bank", f"cash-{d['date'][:7]}"} and tie["bank"]["off_cents"] == 1
    t = words(p, "/revenue/totals"); assert "Off by $0.01" in t and f"/revenue/remittances/{b}" in p.text("/revenue/totals"); t = words(p, f"/revenue/remittances/{b}"); assert "Doesn't match" in t and "$0.01 doesn't match" in t and "The bank has less" in t
    assert p.get("/go/RV08").headers["Location"].endswith(b), "the menu opens the one that doesn't match"

def test_day_60_to_61_moves_one_balance_and_the_total_stays(a, cody, loaded):
    def open_(now):
        d = now.date(); return {k: (c["expected_cents"] - (c.get("paid_cents") or 0), (d - date.fromisoformat(c["to"])).days) for k, c in stood(loaded, "claims", now).items() if c["expected_cents"] != (c.get("paid_cents") or 0)}
    band = lambda age: 0 if age <= 30 else 1 if age <= 60 else 2 if age <= 90 else 3
    for i in range(150):          # a night when one balance, and only one, turns 61 days old
        night = datetime(2026, 5, 1, 23, 59) + timedelta(days=i); was, now = open_(night), open_(night + timedelta(minutes=1)); turned = [k for k, (_, age) in was.items() if age == 60]
        if len(turned) == 1 and was.keys() == now.keys(): break
    else: raise AssertionError("no such night")
    p = as_(a, "Biller"); seen = []
    for t, l in ((night, was), (night + timedelta(minutes=1), now)):
        cody.post("/clock", day=t.date().isoformat(), time=f"{t:%H:%M}"); page = p.text("/revenue/aging"); got = [int(re.sub(r"\D", "", x)) for x in re.findall(r"<b class=\"\w+\">(-?\$[\d,.]+)</b><i ", page)]; want = [sum(n for n, age in l.values() if band(age) == i) for i in range(4)]
        assert got == want, (t, got, want); assert usd(sum(want)) in text(page); seen.append((sum(got), {k: band(age) for k, (_, age) in l.items()}))
    (t0, b0), (t1, b1) = seen; assert t0 == t1; assert [k for k in b0 if b0[k] == 1 and b1[k] == 2] == turned and all(b1[k] - b0[k] in (0, 1) for k in b0)

# ---- One claim (RV07)

def short(a): return next(b for k, b in sorted(worked(a, "claim-check").items()) if b["stage"] == "paid short")
def test_every_figure_on_a_claim_comes_from_its_payment_and_its_deposit(a, monday, loaded):
    now = datetime(2026, 5, 25, 9, 40); notices = {r["claim_id"]: r for r in stood(loaded, "remittances", now).values()}; b = short(a); r = notices[b["claim_id"]]; p = as_(a, "Finance lead"); u = f"/revenue/settlement/{b['claim_id']}"; t = words(p, u); left = r["expected_cents"] - r["paid_cents"]
    for n in (r["expected_cents"], r["paid_cents"], left): assert usd(n) in t
    per = (r["paid_cents"] * 10000 * 2 + r["expected_cents"]) // (2 * r["expected_cents"]); assert usd(per) in t and "Compare the contract" in t and f"/revenue/remittances/{r['paid']}-{r['payer_id']}" in p.text(u)
    full = next(k for k, x in sorted(worked(a, "claim-check").items()) if x["stage"] == "paid"); t = words(p, f"/revenue/settlement/{full}"); assert "Nothing is left to review on this claim." in p.text(f"/revenue/settlement/{full}") and "$100.00" in t
    held = next(k for k, x in sorted(worked(a, "claim-check").items()) if x["stage"] == "held"); t = words(p, f"/revenue/settlement/{held}"); assert "It hasn't gone out" in t and "$0.00" in t

def test_closing_a_balance_never_erases_the_first_one(a, monday):
    b = short(a); u, left, exp = f"/revenue/settlement/{b['claim_id']}", b["open_cents"], b["expected_cents"]; p, bill = as_(a, "Finance lead"), as_(a, "Biller"); before = sum(x["open_cents"] for x in worked(a, "claim-check").values()); old = token(p, u, "close")
    t = told(bill, u + "/review", who=bill.id, next="2026-05-29", words="Look the rate up in the contract", saw=token(bill, u, "review")); assert "Next look May 29" in t and "Look the rate up in the contract" in t and bill.name in t
    assert "Somebody changed this" in told(p, u + "/close", why=money.CLOSE[0], words="The rate went down in April", saw=old) and short(a)["open_cents"] == left, "it changed since the page opened, so nothing is closed"
    assert "and what you found" in told(p, u + "/close", why=money.CLOSE[0], words=" ", saw=token(p, u, "close")).lower(); assert count(a, "claim-work", step="closed") == 0
    saw = token(p, u, "close"); t = told(p, u + "/close", why=money.CLOSE[0], words="The rate went down in April", saw=saw); assert "The first balance" in t and usd(exp) in t and "The rate went down in April" in t and p.name in t
    told(p, u + "/close", why=money.CLOSE[0], words="Again", saw=saw); assert count(a, "claim-work", step="closed") == 1; now = worked(a, "claim-check"); assert now[b["claim_id"]]["open_cents"] == 0 and sum(x["open_cents"] for x in now.values()) == before - left
    steps = [w for w in now[b["claim_id"]]["work"] if w["step"] in ("review", "closed")]; assert [w["step"] for w in steps] == ["review", "closed"] and steps[0]["at"] < steps[1]["at"], "the clock stood still between them, and the close still comes last"
    t = words(p, "/revenue/totals"); assert "Off by" not in t; assert usd(before - left) in words(p, "/revenue/aging")
    told(p, "/revenue/reversals/record", claim=b["claim_id"], amount="10.00", dated="2026-05-20", why=money.WHY[0], words="Paid in error", bank="no"); told(as_(a, "Administrator"), p.at + "/release"); assert worked(a, "claim-check")[b["claim_id"]]["open_cents"] == 1000, "money taken back after a close is open again, and only that much"

# ---- Money a plan takes back (RV09)

def paid_claims(a, payer, n=2): return [b for k, b in sorted(worked(a, "claim-check").items()) if b["stage"] == "paid" and b["payer_id"] == payer and b["paid_cents"] > 50000][:n]
def record(p, b, amount="400.00", **more): t = told(p, "/revenue/reversals/record", claim=b["claim_id"], amount=amount, dated="2026-05-20", why=money.WHY[0], words="They say it was paid twice", **{"bank": "no"} | more); return p.at, t

def test_only_that_claim_moves_and_a_second_person_releases_it(a, monday):
    b = paid_claims(a, "PAY-1")[0]; p, boss = as_(a, "Finance lead"), as_(a, "Administrator"); before = worked(a, "claim-check"); u, t = record(p, b); assert "Preview" in t and "$0.00 difference" in t and "Unchanged" in t and usd(40000) in t
    assert worked(a, "claim-check") == before and count(a, "remittances", reversal=u.split("/")[-1]) == 0, "recording it moves nothing"
    assert "somebody else" in p.text(u) and "somebody else has to release it" in told(p, u + "/release") and worked(a, "claim-check") == before
    t = told(boss, u + "/release"); assert boss.name in t and "stand-in number" in t; now = worked(a, "claim-check"); assert {k for k in now if now[k] != before[k]} == {b["claim_id"]}; x = now[b["claim_id"]]; assert (x["stage"], x["open_cents"], x["paid_cents"]) == ("taken back", 40000, b["paid_cents"] - 40000)
    tie = worked(a, "money-tie", whole=True); assert tie["paid"]["ties"] and tie["bank"]["off_cents"] == -40000; key = "2026-05-25-PAY-1"; t = words(p, f"/revenue/remittances/{key}"); assert "Not at the bank yet" in t and "hasn't taken it yet" in t and "Equal" in t
    t = told(p, u + "/bank", how="took", amount="400.00", on="2026-05-25", saw=token(p, u, "bank")); assert "The bank and the notice agree" in t; tie = worked(a, "money-tie", whole=True); assert tie["bank"]["ties"] and worked(a, "deposit-match")[key]["state"] == "matched" and "In balance" in words(p, f"/revenue/remittances/{key}")
    t = words(p, f"/revenue/settlement/{b['claim_id']}"); assert "Taken back by the plan" in t and usd(-40000) in t and usd(b["expected_cents"]) in t; per = (x["paid_cents"] * 10000 * 2 + b["expected_cents"]) // (2 * b["expected_cents"]); assert per % 100 and f"Cash per $100 {usd(per)}" in t, "to the cent, on a claim where it isn't a round number"

def test_whoever_recorded_it_can_never_release_it(a, monday):
    """Not the finance lead, not the administrator, not the founder, and not the founder working as two different people."""
    fin, boss, cody = as_(a, "Finance lead"), as_(a, "Administrator"), monday; b = paid_claims(a, "PAY-1", 4); moved = lambda: (count(a, "remittances", note=money.TAKEN), count(a, "money-work", step="reversal yes")); be = lambda who: told(cody, "/be", person=who)
    for p, claim in ((fin, b[0]), (boss, b[1]), (cody, b[2])):
        u, _ = record(p, claim); assert "somebody else has to release it" in told(p, u + "/release") and 'data-open="release"' not in p.text(u) and moved() == (0, 0), p.name
    be(fin.id); u, _ = record(cody, b[3])
    for who in (fin.id, boss.id, rows(a, "select person_id from person where login = 'cody'")[0]["person_id"]): be(who); assert "somebody else has to release it" in told(cody, u + "/release") and moved() == (0, 0), who          # one person at one keyboard, whoever they work as
    assert "somebody else has to release it" in told(fin, u + "/release"), "it's in her name, so it isn't hers to release either"
    t = told(boss, u + "/release"); assert "stand-in number" in t and moved() == (1, 1)

def test_the_director_of_nursing_writes_none_of_the_money_records(a, monday):
    """The administrator got these three to be the second person on a reversal. The database says no to the director of nursing, whatever a page would allow."""
    b = paid_claims(a, "PAY-1")[0]; don, boss = as_(a, "Director of nursing"), as_(a, "Administrator"); u, _ = record(as_(a, "Finance lead"), b); n = count(a, "money-work"); key = lambda s: b["claim_id"] if s == "claims" else f"{s}-try"
    bodies = {"claims": dict(paid_cents=0), "remittances": dict(claim_id=b["claim_id"], patient_id=b["patient"], payer_id="PAY-1", branch=b["branch"], paid="2026-05-25", expected_cents=0, paid_cents=-1), "bank-deposits": dict(date="2026-05-25", payer_id="PAY-1", amount_cents=-1)}
    for s, body in bodies.items():
        at = () if s == "bank-deposits" else (b["patient"], b["branch"]); was = count(a, s)
        with pytest.raises(psycopg.errors.InsufficientPrivilege, match='table "part"'):
            with db.as_person(a, don.id, don.id) as c: money.store.put(c, s, key(s), body, *at)
        assert count(a, s) == was, s
        with db.as_person(a, boss.id, boss.id) as c: money.store.put(c, s, key(s), body, *at)
        assert count(a, s) == was + 1, f"the same line from the administrator is taken, so it's the job that was refused: {s}"
    for x, d in (("/release", {}), ("/no", dict(words="x")), ("/bank", dict(how="took", amount="1.00", on="2026-05-25"))): assert don.post(u + x, **d).status_code == 403, x
    assert count(a, "money-work") == n

def test_a_reversal_that_does_not_fit_the_claim_is_not_recorded(a, monday):
    b, _ = paid_claims(a, "PAY-1"); p = as_(a, "Finance lead"); over = f"{b['paid_cents'] // 100 + 1}.00"; n = count(a, "money-work")
    for bad, says in ((dict(amount=over), "left on this claim to take back"), (dict(amount="4e2"), "dollars and cents"), (dict(amount="-5.00"), "dollars and cents"), (dict(dated="2026-06-20"), "after today"), (dict(bank="yes"), "what day the bank took it"), (dict(claim="MU-9999-C01"), "no claim with that number")):
        assert says in told(p, "/revenue/reversals/record", **{**dict(claim=b["claim_id"], amount="1.00", dated="2026-05-20", why=money.WHY[0], words="x", bank="no"), **bad}), bad
    assert count(a, "money-work") == n; u, _ = record(p, b); assert "already waiting for a release" in record(p, b)[1] and count(a, "money-work", step="reversal") == 1
    t = told(as_(a, "Administrator"), u + "/no", words="The letter is about another agency"); assert "Turned down" in t and "The letter is about another agency" in t and worked(a, "claim-check")[b["claim_id"]]["stage"] == "paid"

def test_a_second_collection_stops_refunds_until_somebody_looks(a, monday):
    one, two = paid_claims(a, "PAY-1"); p, boss = as_(a, "Finance lead"), as_(a, "Administrator"); urls = [record(p, b)[0] for b in (one, two)]; [told(boss, u + "/release") for u in urls]; u, other = urls
    assert "Written down" in told(p, u + "/refund", amount="400.00", words="Check 1182", saw=token(p, u, "refund")); assert "is owed back" in told(p, u + "/refund", amount="400.00", words="Check 1183", saw="2") and count(a, "money-work", step="refund") == 1
    before = token(p, other, "refund"); t = told(p, u + "/bank", how="took", amount="400.00", on="2026-05-25", saw=token(p, u, "bank")); assert "$400.00 too much" in t and "Collected twice" in t
    assert "are stopped" in told(p, other + "/refund", amount="400.00", words="Check 1184", saw=before) and count(a, "money-work", step="refund") == 1; assert 'title="Refunds to Traditional Medicare are stopped until somebody looks into the second collection"' in p.text(other)
    assert boss.name in told(p, u + "/hold", who=boss.id, next="2026-05-27", words="Call their finance desk"); assert "can go again" in told(boss, u + "/looked", words="They'll send the check back", saw=token(boss, u, "looked")).lower() or "They'll send the check back" in words(p, u)
    t = words(p, u); assert "The plan has extra" in t and "$800.00 went back" in t and "Done" not in t, "looking into it doesn't bring the money home"
    assert "Written down" in told(p, other + "/refund", amount="400.00", words="Check 1184", saw=token(p, other, "refund")); assert worked(a, "money-tie", whole=True)["bank"]["off_cents"] == 40000, "the bank is out by the extra 400, to the cent"
    told(p, u + "/bank", how="back", amount="400.00", on="2026-05-25", saw=token(p, u, "bank")); assert worked(a, "money-tie", whole=True)["bank"]["ties"]; assert "Done" in words(p, u)

def test_two_people_at_once_release_it_once(a, monday):
    b = paid_claims(a, "PAY-1")[0]; u, _ = record(as_(a, "Finance lead"), b); two = [as_(a, "Administrator"), monday]; out = []; go = lambda p: out.append(told(p, u + "/release")); ts = [threading.Thread(target=go, args=(p,)) for p in two]; [t.start() for t in ts]; [t.join() for t in ts]
    assert count(a, "remittances", reversal=u.split("/")[-1]) == 1 and count(a, "money-work", step="reversal yes") == 1 and sum("already released it" in t for t in out) == 1; assert worked(a, "claim-check")[b["claim_id"]]["open_cents"] == 40000

# ---- The bank (RV08) and the entries

def test_a_deposit_that_came_a_day_late_is_matched_by_a_person(a, monday):
    key, d = next((r["record_key"], r["body"]) for r in rows(a, "select record_key, body from record where source = 'bank-deposits' and body->>'payer_id' = 'PAY-2' and body->>'date' < '2026-05-24' order by record_key desc")); p = as_(a, "Finance lead"); late = "2026-05-24"; was, new = f"{d['date']}-PAY-2", f"{late}-PAY-2"; total = sum(x["open_cents"] for x in worked(a, "claim-check").values())
    with db.as_person(a, p.id, p.id) as c: money.store.put(c, "bank-deposits", key, dict(date=late))
    m = worked(a, "deposit-match", whole=True); assert (m[was]["state"], m[new]["state"]) == ("no deposit yet", "no payment notice"); t = words(p, "/revenue/aging"); assert "1 deposit has no claim match" in t and usd(d["amount_cents"]) in t and usd(total) in t, "it's outside the open balances"
    look = lambda x, **d: told(p, f"/revenue/remittances/{x}/review", **{**dict(who=p.id, next="2026-05-28", words="Call the bank about it"), **d}); boss = as_(a, "Administrator"); fine = next(k for k, x in sorted(m.items()) if x["state"] == "matched")
    assert "Pick who" in look(was, who="nobody") and "hasn't gone by" in look(was, next="2026-05-01") and "Say what" in look(was, words=" ") and "It matches now" in look(fine) and count(a, "money-work", step="review") == 0
    t = look(was, who=boss.id); assert f"{boss.name} looks at it May 28" in t and "Call the bank about it" in t and p.at.endswith(was) and count(a, "money-work", step="review") == 1; t = words(p, f"/revenue/remittances/{was}"); assert boss.name in t and "May 28" in t and "Call the bank about it" in t, "it's still there the next time anybody opens it"
    t = words(p, f"/revenue/remittances/{new}"); assert "Not matched to a claim" in t and "Equal" in t; assert "Matched to the notice" in told(p, f"/revenue/remittances/{new}/match", notice=was) and p.at.endswith(was)
    m = worked(a, "deposit-match", whole=True); assert m[was]["state"] == "matched" and new not in m and "May 24" in words(p, f"/revenue/remittances/{was}")

def test_both_sides_of_every_entry_are_equal():
    r = random.Random(7)
    for _ in range(4000):
        notices = [(f"C{i}", r.choice([1, 1, 1, -1]) * r.randint(1, 90000)) for i in range(r.randint(0, 6))]; told_ = sum(n for _, n in notices); bank = r.choice([[], [(told_, "Bank")] if told_ else [], [(r.randint(-90000, 90000) or 1, "Bank") for _ in range(r.randint(1, 3))]]); lines, t = money.journal(notices, bank); dr, cr = money.balance(lines)
        assert dr == cr and all(x[1] >= 0 and x[2] >= 0 for x in lines); cash = sum(x[1] - x[2] for x in lines if x[0] == "Cash"); assert cash == sum(n for n, _ in bank); own = {i: n for i, n in notices}
        assert {x[0][12:]: x[2] - x[1] for x in lines if x[0].startswith("Receivable")} == own, "each claim gets what its notice says and nothing else"
        if bank and sum(n for n, _ in bank) == told_ and len(bank) == 1 or not bank and not told_: assert t["way"] == t["owed"] == 0, (notices, bank)

def test_a_notice_that_pays_and_takes_back_the_same_expects_no_deposit():
    ag = engine.build([(datetime(2026, 5, 1), 0, "payers", "P", None, None, dict(name="Heron")), *[(datetime(2026, 5, 1), i, "remittances", f"r{i}", "MU-1", "North", dict(claim_id=f"C{i}", payer_id="P", paid="2026-05-01", paid_cents=n, expected_cents=100)) for i, n in ((1, 10000), (2, -10000))]], datetime(2026, 5, 2), None)
    (key, _, _, b), = engine_claims.deposits(ag, {}); assert b["state"] == "matched" and b["told_cents"] == 0 and b["bank_cents"] is None; lines, t = money.journal([("C1", 10000), ("C2", -10000)], []); assert money.balance(lines) == (30000, 30000) and not t["way"] and not t["owed"] and not any(x[0] == "Cash" for x in lines)

def test_amounts_are_read_as_whole_cents_or_not_at_all():
    for t, n in (("400.00", 40000), ("$1,250.05", 125005), ("7", 700), (" 0.10 ", 10), ("19.99", 1999)): assert money.cents(t) == n, t
    for t in ("", "0", "0.00", "4.5", "1,25.00", "-4.00", "1e3", "٤٠٠", "400.001", None): assert money.cents(t) is None, t

# ---- Who sees what

def test_billers_see_claims_and_no_bank_and_nobody_else_sees_money(a, monday):
    b = short(a); u = f"/revenue/settlement/{b['claim_id']}"; bill = as_(a, "Biller"); t = words(bill, u); assert usd(b["paid_cents"]) in t and "Finance has the bank's side" in t and "Matched cash" not in t and "/revenue/remittances" not in bill.text(u)
    t = words(bill, "/revenue/aging"); assert "The bank's side is finance's" in t and "deposits so far" not in t; pages = [u, "/revenue/aging", "/revenue/totals", "/revenue/remittances/2026-05-22-PAY-1", "/revenue/reversals/none"]
    for x in pages[2:]: assert bill.get(x).status_code == 403, x
    n = count(a, "money-work"); r = bill.post("/revenue/reversals/record", claim=b["claim_id"], amount="1.00", dated="2026-05-20", why=money.WHY[0], words="x", bank="no"); assert r.status_code == 403 and bill.post(u + "/close", why=money.CLOSE[0], words="x").status_code == 403 and count(a, "money-work") == n and count(a, "claim-work", step="closed") == 0
    for role in ("RN", "Patient care manager", "Branch manager", "Director of nursing", "Compliance lead", "Authorization clerk"):
        p = as_(a, role)
        for x in pages: r = p.get(x); assert r.status_code == 403 and "$" not in text(r.get_data(as_text=True)), (role, x)
    for role in ("Finance lead", "Administrator"):
        p = as_(a, role)
        for x in pages: assert p.get(x).status_code == 200, (role, x)
