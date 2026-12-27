"""Money that doesn't match its record (RV01), each claim priced again from its visits (RV04), how far one missing piece reaches (RV10) and
a bill a patient questions (RV11). Requirements HH-025, HH-027, HH-132, HH-150, HH-317, HH-374, HH-446 and HH-604.
Every amount is counted a second time here, straight from the records, with none of the engine's or the pages' own sums.
# parallel: 3
# last: these correct claims, save searches and open disputes, and FAITH never takes a record back"""
import html, os, re, sys, threading
from collections import Counter
from urllib.parse import unquote
import pytest
sys.path.insert(0, os.path.dirname(__file__))
from conftest import Person
from faith import access, db, engine

SEES = {"Founder", "Administrator", "Biller", "Coder", "Billing lead", "Finance lead"}
CHECKS = ("pays", "decided", "second", "limit", "help")
def rows(a, sql, *v):
    with db.connect(a, "owner") as c: return c.execute(sql, v).fetchall()
def worked(a, kind): engine.ensure(a); return {r["k"]: r["b"] for r in rows(a, "select record_key k, body b from worked_out where source = %s", kind)}
def stood(a, source): return {r["k"]: r["b"] for r in rows(a, "select record_key k, merged(body order by known_at, part_id) b from part where source = %s and known_at <= (select now_at from agency_clock) and part_id not in (select part_id from set_aside) group by 1", source)}
def text(t): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
def words(p, u): r = p.get(u); assert r.status_code == 200, (u, r.status_code); return text(r.get_data(as_text=True))
def told(p, u, **d): r = p.post(u, **d); assert r.status_code in (302, 303), (u, r.status_code); p.at = r.headers["Location"]; m = re.search(r"faith_said=([^;]*)", " ".join(r.headers.getlist("Set-Cookie"))); return unquote(m[1]) if m else ""          # the one line that says what happened
def seen(p, u, form): return re.search(r'action="[^"]*/' + form + r'".*?name="seen" value="([^"]*)"', p.text(u), re.S)[1]
def usd(n): return f"${n // 100:,}.{n % 100:02d}"
def count(a, **same): return rows(a, "select count(*) n from part where batch_id > 1 and source = any(%s)" + "".join(f" and body->>'{k}' = '{v}'" for k, v in same.items() if k != "source"), [same["source"]] if isinstance(same["source"], str) else same["source"])[0]["n"]
def as_(a, role, nth=0): x = rows(a, "select login, person_id, name from person where role = %s and active order by person_id", role)[nth]; p = Person(a, x["login"], a["staff_password"]); p.id, p.name = x["person_id"], x["name"]; return p
def both(*go):
    """Two presses at the same moment, and what each person was told."""
    out = [None] * len(go); ts = [threading.Thread(target=lambda i=i, f=f: out.__setitem__(i, f())) for i, f in enumerate(go)]; [t.start() for t in ts]; [t.join() for t in ts]; return out
def missing(b): return {x["id"] for x in b["checks"] if x["state"] == "missing"}

@pytest.fixture
def monday(a, cody):
    """The busy Monday the pages were drawn on. What a test writes is taken out again after it."""
    top = rows(a, "select max(batch_id) b from batch")[0]["b"]; cody.post("/clock", day="2026-05-25", time="09:40"); yield cody
    with db.connect(a, "owner") as c: c.execute("delete from part where batch_id > %s", (top,)); c.execute("update worked_state set version = 'none'")
    engine._kept.clear()
@pytest.fixture
def biller(a, monday): return as_(a, "Biller")
@pytest.fixture
def raw(a, monday): return {s: stood(a, s) for s in ("claims", "visits", "documents", "electronic-visit-verification", "remittances", "payers")} | {"rates": {(r["payer_id"], r["discipline"]): int(r["rate_cents"]) for r in stood(a, "payer-visit-rates").values()}}
def from_visits(raw, c): return sum(raw["rates"][c["payer_id"], raw["visits"][v]["discipline"]] for v in c["visit_ids"])
def unsigned(raw, c):
    last = {}
    for d in sorted((d for d in raw["documents"].values() if d["patient_id"] == c["patient_id"] and d.get("visit_id") and d["kind"].startswith("Visit note")), key=lambda d: d["known_at"] or ""): last[d["visit_id"]] = d
    return {v for v in c["visit_ids"] if not (last.get(v) or {}).get("signed_at")}
def turned_down(raw, c):
    """Medicaid visits the state has no matching, accepted record of (HH-150)."""
    if raw["payers"][c["payer_id"]]["kind"] != "Medicaid": return set()
    state = {r["visit_id"]: r for r in raw["electronic-visit-verification"].values()}; same = lambda v, r: r and r["state_reply"] == "Accepted" and all((r[x] or "")[:16] == (v[y] or "")[:16] for x, y in (("service", "discipline"), ("staff_id", "staff_id"), ("date", "date"), ("start", "start"), ("end", "end")))
    return {i for i in c["visit_ids"] if not same(raw["visits"][i], state.get(i))}

# ---- RV01

def test_each_gap_is_counted_a_second_way_from_the_records(a, raw):
    gaps, checks = worked(a, "gap-line"), worked(a, "claim-check"); kinds = Counter(); assert len(gaps) > 150
    for k, b in gaps.items():
        c = raw["claims"][k]; bad = missing(checks[k]); paid = sum(r["paid_cents"] for r in raw["remittances"].values() if r["claim_id"] == k); assert not (b["up_cents"] is not None and b["down_cents"] is not None), k
        if bad & {"diagnosis", "group"}: assert b["up_cents"] is b["down_cents"] is None and "coder" in b["why"], k; kinds["clinical"] += 1; continue          # no amount beside a question about a diagnosis (HH-025)
        if b["up_cents"] is not None:
            assert b["up_cents"] == c["expected_cents"] - paid > 0, k; assert {"Before the claim": not c.get("sent"), "Denied": c.get("status") == "Denied", "Paid": paid > 0}[b["stage"]], k; kinds["up " + b["stage"]] += 1
        elif b["down_cents"] is not None:
            assert c["sent"] and 0 < b["down_cents"] <= (paid or c["expected_cents"]), k
            if bad <= {"notes", "evv"}: assert raw["payers"][c["payer_id"]]["kind"] != "Medicare" and b["down_cents"] == sum(raw["rates"][c["payer_id"], raw["visits"][v]["discipline"]] for v in unsigned(raw, c) | turned_down(raw, c)), k; kinds["by the visit"] += 1
            elif bad & {"face", "plan", "assessment"}: assert b["down_cents"] == (paid or c["expected_cents"]), k; kinds["all of it"] += 1
        else: assert b["why"], k; kinds["no price"] += 1
    assert all(kinds[x] for x in ("clinical", "up Before the claim", "up Denied", "up Paid", "by the visit", "all of it", "no price")), kinds

def test_what_could_come_in_and_go_back_are_never_added_up(a, biller):
    gaps = list(worked(a, "gap-line").values()); plans = {b["payer_id"] for b in gaps}
    for u, l in [("/revenue/gaps", gaps), *((f"/revenue/gaps?plan={x}", [b for b in gaps if b["payer_id"] == x]) for x in sorted(plans)), ("/revenue/gaps?branch=North&stage=Paid", [b for b in gaps if b["branch"] == "North" and b["stage"] == "Paid"])]:
        up, down = (sum(b[x] or 0 for b in l) for x in ("up_cents", "down_cents")); t = words(biller, u); none = sum(not b["priced"] for b in l)
        assert f"Claims to look at {len(l)} " in t and f"Could still come in +{usd(up)}" in t and f"Could go back −{usd(down)}" in t and f"No price {none} " in t, u
        if up and down: assert usd(abs(up - down)) not in t and usd(up + down) not in t, u
    t = biller.text("/revenue/gaps?group=plan"); t = text(t[t.index('id="gapplans"'):t.index("Worked out at")])
    for x in plans: l = [b for b in gaps if b["payer_id"] == x]; assert f"{l[0]['payer']} {len(l)} +{usd(sum(b['up_cents'] or 0 for b in l))} −{usd(sum(b['down_cents'] or 0 for b in l))} {sum(not b['priced'] for b in l)}" in t

def test_a_gap_says_what_is_missing_and_who_has_it_and_never_asks_for_a_visit(a, biller, raw):
    gaps, checks = worked(a, "gap-line"), worked(a, "claim-check"); picks = {}
    for k, b in sorted(gaps.items()): picks.setdefault((b["stage"], tuple(b["checks"])[:1]), k)
    for k in picks.values():
        page = biller.text(f"/revenue/gaps?for={k}"); t = text(page); b = gaps[k]; assert f"{k} / {b['payer']}" in t and b["who"]["name"] in t and "The care doesn't change" in t, k
        for x in checks[k]["checks"]:
            if x["state"] == "missing" and b["stage"] != "Denied": assert x["what"][1:] in t, (k, x["id"])
        assert not re.search(r"more visits?\b|visits? short|threshold|add a visit|another diagnosis|\d+ or more", t, re.I), k
        if {"diagnosis", "group"} & missing(checks[k]): side = text(page[page.index("data-come-here"):page.index("The care doesn")]); assert "$" not in side, side

# ---- RV04

def test_every_claim_is_priced_again_from_its_own_visits(a, biller, raw):
    done = 0
    for p, payer in raw["payers"].items():
        mine = {k: c for k, c in raw["claims"].items() if c["payer_id"] == p}; t = words(biller, f"/revenue/pricing/{p}")
        if payer["kind"] == "Medicare": assert "made up" in t and "The amounts on the claims are invented" in t and "Before the local wage adjustment" in t; continue
        total = sum(from_visits(raw, c) for c in mine.values()); paid = sum(r["paid_cents"] for r in raw["remittances"].values() if r["claim_id"] in mine); assert f"From the visits {usd(total)}" in t and f"Paid {usd(paid)}" in t and "No shared limit on file" in t, p
        short = {k: from_visits(raw, c) - c["paid_cents"] for k, c in mine.items() if c.get("status") == "Paid" and c["paid_cents"] < from_visits(raw, c)}; assert f"Paid short {usd(sum(short.values()))}" in t, p
        for k, n in short.items(): s = words(biller, f"/revenue/pricing/{p}?claim={k}"); assert f"Paid {usd(n)} less than its visits come to" in s and f"{k} {usd(from_visits(raw, mine[k]))}" in s; done += 1
    assert done >= 3

def pick(a, raw, kind="Medicaid"):
    """A paid claim whose only gap is one visit the state turned down."""
    ck = worked(a, "claim-check"); return next(b | {"off": sorted(turned_down(raw, raw["claims"][k]))[0]} for k, b in sorted(ck.items()) if b["kind"] == kind and b["stage"] == "paid" and missing(b) == {"evv"} and len(turned_down(raw, raw["claims"][k])) == 1 and all(x["state"] != "can't tell" for x in b["checks"]))

def test_taking_a_visit_off_saves_nothing_until_it_is_sent_and_then_needs_a_new_yes(a, biller, raw):
    b = pick(a, raw); k, off = b["claim_id"], b["off"]; c = raw["claims"][k]; one = raw["rates"][c["payer_id"], raw["visits"][off]["discipline"]]; u = f"/revenue/pricing/{b['payer_id']}"; look = f"{u}?claim={k}&reprice=1&off={off}"; before = count(a, source=["claims", "claim-work"])
    t = words(biller, look); assert f"On the claim now {usd(c['expected_cents'])}" in t and f"With 1 visit off {usd(c['expected_cents'] - one)}" in t and "Nothing saved yet" in t and f"{usd(one)} of it may have to go back" in t and count(a, source=["claims", "claim-work"]) == before and stood(a, "claims")[k] == c
    s = seen(biller, look, "correct"); assert "Say why" in told(biller, u + "/correct", claim=k, seen=s, off=off, why="") and "At least one has to stay" in told(biller, u + "/correct", claim=k, seen=s, off=" ".join(c["visit_ids"]), why="x") and "Pick the visits" in told(biller, u + "/correct", claim=k, seen=s, off="MU-0001-V99", why="x"); assert count(a, source=["claims", "claim-work"]) == before
    t = told(biller, u + "/correct", claim=k, seen=s, off=off, why="The state turned the visit down"); assert "It waits for a new yes before it goes" in t
    n = stood(a, "claims")[k]; assert set(n["visit_ids"]) == set(c["visit_ids"]) - {off} and n["expected_cents"] == from_visits(raw, n) == c["expected_cents"] - one and n["charge_cents"] * c["expected_cents"] == c["charge_cents"] * n["expected_cents"] and sum(n["visits"].values()) == len(n["visit_ids"])
    now = worked(a, "claim-check")[k]; assert not now["sent"] and not now["yes"] and now["stage"] == "ready for a person"; g = worked(a, "gap-line")[k]; assert g["down_cents"] == one and g["up_cents"] is None          # a yes covers one version of a claim and no other (HH-317, HH-374)
    t = words(biller, f"{u}?claim={k}"); assert "Paid more than it comes to now" in t and "1 visit came off The state turned the visit down" in t
    claim = f"/revenue/claims/{k}"; assert "Nobody has said yes" in told(biller, f"{claim}/send", seen=seen(biller, claim, "yes")) and not worked(a, "claim-check")[k]["sent"]          # nobody said yes, so it can't go
    told(biller, f"{claim}/yes", looked="yes", seen=seen(biller, claim, "yes")); assert worked(a, "claim-check")[k]["yes"]["by"] == biller.id
    told(biller, f"{claim}/send", seen=seen(biller, claim, "send")); assert worked(a, "claim-check")[k]["sent"]

def test_two_people_correct_one_claim_at_once(a, biller, raw):
    b = pick(a, raw); u = f"/revenue/pricing/{b['payer_id']}"; look = f"{u}?claim={b['claim_id']}&reprice=1&off={b['off']}"; other = as_(a, "Billing lead"); d = dict(claim=b["claim_id"], off=b["off"], why="The state turned it down"); s1, s2 = seen(biller, look, "correct"), seen(other, look, "correct")
    out = both(lambda: told(biller, u + "/correct", seen=s1, **d), lambda: told(other, u + "/correct", seen=s2, **d)); assert sum("It waits for a new yes" in t for t in out) == 1 and sum("changed since you opened the page" in t for t in out) == 1 and count(a, source="claim-work", step="corrected") == 1

def test_medicare_is_never_priced_by_the_visit(a, biller, raw):
    k, b = next((k, b) for k, b in sorted(worked(a, "claim-check").items()) if b["kind"] == "Medicare" and b["stage"] == "paid" and b["price_low_cents"]); u = f"/revenue/pricing/{b['payer_id']}"; off = b["visit_ids"][0]; look = f"{u}?claim={k}&reprice=1&off={off}"; t = words(biller, look)
    assert "Medicare pays for each 30 days" in t and "A biller works it out" in t and not re.search(r"\d+ more visits?|visits? short|threshold|minimum", t, re.I); s = seen(biller, look, "correct"); d = dict(claim=k, off=off, why="Not at home", seen=s)
    assert "Type what the claim comes to now" in told(biller, u + "/correct", **d) and "Type what the claim comes to now" in told(biller, u + "/correct", total="twelve", **d) and not count(a, source="claim-work"); told(biller, u + "/correct", total="1,830.00", **d); assert stood(a, "claims")[k]["expected_cents"] == 183000
    blank = next(b for b in worked(a, "claim-check").values() if b["kind"] == "Medicare" and not b["price_low_cents"]); page = biller.text(f"{u}?claim={blank['claim_id']}"); t = text(page); assert "no amount shows beside" in t          # the 22 with no group wait for a coder

# ---- RV10

@pytest.mark.parametrize("case,rule", [("notes", unsigned), ("evv", turned_down)])
def test_every_claim_that_went_out_is_looked_at_again(a, biller, raw, case, rule):
    out = {k: c for k, c in raw["claims"].items() if c.get("sent") and (case != "evv" or raw["payers"][c["payer_id"]]["kind"] == "Medicaid")}; bad = {k for k, c in out.items() if rule(raw, c)}; t = words(biller, f"/revenue/corrections/{case}"); assert bad
    assert f"Went out {len(out)} " in t and f"Match {len(bad)} " in t and "Older claims Not here" in t and "Nobody can say this is all of them" in t; got = set()
    for p in range(1, -(-len(bad) // 6) + 1): got |= set(re.findall(r"/revenue/claims/(MU-\d+-C\d+)", biller.text(f"/revenue/corrections/{case}?p={p}")))
    assert got == bad

def test_what_faith_cant_tell_is_never_counted_as_fine(a, biller, raw):
    unsure = [b for b in worked(a, "claim-check").values() if b["sent"] and any(x["id"] == "approval" and x["state"] == "can't tell" for x in b["checks"])]; assert unsure; t = words(biller, "/revenue/corrections/approval"); assert f"Can't tell {len(unsure)} " in t and f"FAITH can't tell on {len(unsure)} claims" in t

def test_a_later_find_never_erases_the_first_search(a, biller, raw, monday):
    u = "/revenue/corrections/evv"; b = pick(a, raw); lead, books = as_(a, "Coder"), as_(a, "Finance lead"); assert "Saved" in told(biller, u + "/search", seen=seen(biller, u, "search")); first = rows(a, "select part_id, body from part where source = 'claim-work' and body->>'step' = 'look-back'"); assert len(first) == 1 and b["claim_id"] in first[0]["body"]["found"]
    p = f"/revenue/pricing/{b['payer_id']}"; look = f"{p}?claim={b['claim_id']}&reprice=1&off={b['off']}"; told(biller, p + "/correct", claim=b["claim_id"], off=b["off"], why="Turned down", seen=seen(biller, look, "correct"))
    n = len(first[0]["body"]["found"]); t = words(biller, u); assert f"Settled since the first search 1 of {n}" in t and f"Match {n - 1} " in t
    monday.post("/clock", day="2026-06-08", time="09:40"); t = words(biller, u); new = int(re.search(r"Found since the last search (\d+)", t)[1]); assert new > 0
    d = dict(person=lead.id, next_day="2026-06-10", note="Start with the paid ones"); s = seen(biller, u, "assign"); assert "Pick a day that hasn't passed" in told(biller, u + "/assign", seen=s, **d | {"next_day": "2026-06-07"}) and "Pick who looks into it" in told(biller, u + "/assign", seen=s, **d | {"person": "EMP-001"}) and "Pick who looks into it" in told(biller, u + "/assign", seen=s, **d | {"person": books.id})          # the finance lead has no list where it would show
    assert f"{lead.name} has it" in told(biller, u + "/assign", seen=s, **d); now = rows(a, "select part_id, body from part where source = 'claim-work' and body->>'step' = 'look-back' order by known_at, part_id"); assert now[0] == first[0] and len(now) == 2 and set(now[1]["body"]["found"]) - set(first[0]["body"]["found"])
    t = words(lead, u); assert f"{lead.name} / Coder" in t and f"First search, May 25" in t and f"{n - 1 + new}" in t and "Jun 10" in t

def test_two_people_assign_at_once(a, biller):
    u = "/revenue/corrections/face"; other = as_(a, "Biller", 1); go = lambda p, who: (lambda s: lambda: told(p, u + "/assign", seen=s, person=who, next_day="2026-05-27"))(seen(p, u, "assign")); out = both(go(biller, biller.id), go(other, other.id))
    assert sum("has it. The next look is May 27" in t for t in out) == 1 and sum("got there first" in t for t in out) == 1 and count(a, source="claim-work", step="look-back") == 1
    has = rows(a, "select body->>'person' p from part where source = 'claim-work' and body->>'step' = 'look-back'")[0]["p"]; one, none = (biller, other) if has == biller.id else (other, biller); line = re.search(r"No good face-to-face visit (\d+) claims that went out · from (.+?) · next look May 27", words(one, "/operations/tasks")); assert line and "Claims to look back at" not in words(none, "/operations/tasks")          # it's on their own Tasks page, and on nobody else's
    assert int(line[1]) == int(re.search(r"Match (\d+) ", words(one, u))[1]) and told(one, u + "/assign", seen=seen(one, u, "assign"), person=none.id, next_day="2026-05-28").startswith(none.name) and "Claims to look back at" not in words(one, "/operations/tasks") and "next look May 28" in words(none, "/operations/tasks")          # handing it on moves the line

# ---- RV11

ASK = dict(patient="MU-0044", caller="The patient's daughter", how="Letter", amount="$120.00", statement_day="2026-05-18", statement="S-81", paid="40", note="The second plan should pay this", next_day="2026-05-26")
def opened(p, **d): t = told(p, "/revenue/disputes/open", **ASK | d); at = p.at; return t + " " + words(p, at), at
def answer(p, u, *which):
    for x in which: assert "Saved." in told(p, u + "/check", check=x, note=f"Looked at it: {x}", seen=seen(p, u, "check"))

def test_an_open_dispute_holds_the_bill_and_lifts_only_when_every_check_is_answered(a, biller, monday):
    assert "No bill to protect yet" in words(biller, "/revenue/disputes/new") and biller.get("/go/RV11").headers["Location"].endswith("/new"); t, u = opened(biller); assert "Original statement $120.00" in t and "Collectible now $0.00" in t and "Hold active" in t and "Statement run Blocked" in t and "Payment reminders Paused" in t and u == "/revenue/disputes/D-1"
    assert biller.get("/go/RV11").headers["Location"].endswith(u) and biller.get("/revenue/disputes/new").headers["Location"].endswith(u)
    told(biller, u + "/reminder", day="2026-05-26", time="09:00", seen=seen(biller, u, "reminder")); assert "Set for May 26 · 9:00 AM. The hold stops it" in words(biller, u)
    answer(biller, u, *CHECKS[:4]); s = seen(biller, u, "check"); assert "The hold stays on" in told(biller, u + "/lift", owes="0", note="Fine", seen=s) and "Hold active" in words(biller, u)          # one is still open, whoever asks
    answer(biller, u, CHECKS[4]); s = seen(biller, u, "lift"); assert "can't owe more than the statement" in told(biller, u + "/lift", owes="120.01", note="x", seen=s) and "Type what they owe" in told(biller, u + "/lift", owes="some", note="x", seen=s) and "Say why" in told(biller, u + "/lift", owes="40", note="", seen=s)
    monday.post("/clock", day="2026-05-27", time="10:00"); assert "Stopped" in (t := words(biller, u)) and "The hold was on May 26 · 9:00 AM" in t; told(biller, u + "/reminder", day="2026-05-29", time="09:00", seen=seen(biller, u, "reminder"))
    assert "They owe $40.00" in told(biller, u + "/lift", owes="40.00", note="The second plan paid the rest", seen=seen(biller, u, "lift")) and "Collectible now $40.00" in (t := words(biller, u)) and "Hold lifted" in t and "The amount you owe is $40.00" in t
    monday.post("/clock", day="2026-06-01", time="10:00"); t = words(biller, u); assert "The hold was on May 26 · 9:00 AM" in t and "May 29 · 9:00 AM, as a stand-in" in t          # the one set for a day after the hold came off goes, and the first stays stopped

def test_nothing_reaches_a_patient_who_owes_nothing(a, biller, monday):
    _, u = opened(biller); answer(biller, u, *CHECKS); told(biller, u + "/reminder", day="2026-05-26", time="09:00", seen=seen(biller, u, "reminder")); told(biller, u + "/lift", owes="0", note="The plan pays all of it", seen=seen(biller, u, "lift")); monday.post("/clock", day="2026-05-27", time="10:00")
    t = words(biller, u); assert "Nothing was owed May 26 · 9:00 AM" in t and "you don't owe anything" in t and "Refund review Open" in t; assert "Nothing is owed" in told(biller, u + "/reminder", day="2026-05-28", time="09:00", seen=str(len(rows(a, "select 1 from part where source = 'balance-work'"))))

def test_a_reply_is_a_draft_until_a_person_sends_it_once(a, biller):
    _, u = opened(biller); t = words(biller, u); assert "Delivery Draft" in t and "You don't need to pay while we look into it" in t and not count(a, source="balance-work", step="reply"); s = seen(biller, u, "reply"); d = dict(way="Letter", words="We're looking into it. You don't need to pay now.", next_day="2026-05-28", seen=s)
    out = [told(biller, u + "/reply", **d), told(biller, u + "/reply", **d)]; assert "It's a stand-in, so nothing reached the patient" in out[0] and "after you opened it. Nothing was saved" in out[1] and count(a, source="balance-work", step="reply") == 1; r = rows(a, "select body b from part where source = 'balance-work' and body->>'step' = 'reply'")[0]["b"]; assert r["by"] == biller.id and r["receipt"].startswith("Stand-in")

def test_two_people_open_the_same_dispute_or_answer_it_at_once(a, biller):
    other = as_(a, "Billing lead"); out = both(lambda: opened(biller)[0], lambda: opened(other)[0]); assert sum("Open, and the bill is on hold" in t for t in out) == 1 and sum("already opened this one" in t for t in out) == 1 and count(a, source="balance-work", step="opened") == 1
    u = "/revenue/disputes/D-1"; s = seen(biller, u, "check"); out = both(*(lambda p=p: told(p, u + "/check", check="pays", note=f"{p.name} called", seen=s) for p in (biller, other))); assert sum("Nothing was saved" in t for t in out) == 1 and count(a, source="balance-work", step="check") == 1
    t, v = opened(biller, amount="95.00"); assert v == "/revenue/disputes/D-2" and "Every dispute" in t; assert all(x in told(biller, "/revenue/disputes/open", **ASK | d) for d, x in (({"patient": "MU-9999"}, "Pick the patient"), ({"amount": "lots"}, "Type what the statement says"), ({"statement_day": "2026-05-26"}, "can't be after today"), ({"next_day": "2026-05-24"}, "Pick the day we call"), ({"paid": "some"}, "Type what they've paid")))

# ---- Who sees any of it

def test_only_people_who_handle_the_money_see_it(a, monday, raw, monkeypatch):
    b = pick(a, raw); pages = ["/revenue/gaps", f"/revenue/pricing/{b['payer_id']}", "/revenue/corrections/evv", "/revenue/disputes/new"]; posts = [(f"/revenue/pricing/{b['payer_id']}/correct", dict(claim=b["claim_id"], off=b["off"], why="x", seen="x")), ("/revenue/corrections/evv/search", dict(seen="0")), ("/revenue/corrections/evv/assign", dict(seen="0", person="EMP-122", next_day="2026-05-27")), ("/revenue/disputes/open", ASK)]; kept = ["claims", "claim-work", "balance-work"]; before = count(a, source=kept)
    for role in sorted(r["role"] for r in rows(a, "select distinct role from person where active and kind = 'person' and login is not null")):
        if role in SEES: continue
        p = as_(a, role)
        for u in pages: r = p.get(u); t = r.get_data(as_text=True); assert r.status_code in (403, 404) and "$" not in text(t), (role, u, r.status_code)
        for u, d in posts: assert p.post(u, **d).status_code in (403, 404), (role, u)
    assert count(a, source=kept) == before
    for role in SEES - {"Founder"}: p = as_(a, role); [words(p, u) for u in pages]
    boss = as_(a, "Administrator"); look = f"{pages[1]}?claim={b['claim_id']}&reprice=1&off={b['off']}"; looks = [look, *pages[2:]]; assert all(re.search(r'<form[^>]*method="post"', boss.text(u).split("<main")[1]) for u in looks)
    monkeypatch.setitem(access.WRITES, "Administrator", {x: v for x, v in access.WRITES["Administrator"].items() if x not in kept})          # someone who may only read sees the same pages with no form on them, and a press that comes in anyway is refused
    for u in looks: t = boss.text(u); assert boss.get(u).status_code == 200 and not re.search(r'<form[^>]*method="post"[^>]*action="/revenue', t) and not re.search(r'<form[^>]*action="/revenue[^>]*method="post"', t), u
    assert "A biller sends corrections" in boss.text(look) and all(boss.post(u, **d).status_code == 403 for u, d in posts) and count(a, source=kept) == before
    money = as_(a, "Finance lead"); who = rows(a, "select body->>'last' n from record where source = 'patients' and record_key = 'MU-0044'"); t = opened(money)[0]; assert "MU-0044" in t and (not who or who[0]["n"] not in t)          # no patient's name for someone who can't open a chart

def test_no_claims_list_leads_the_finance_lead_to_a_chart_that_job_may_not_open(a):
    """The list of patients whose care is still running linked every line to a chart. The finance lead sees the money and not the chart, so each one was refused."""
    boss, bill = as_(a, "Finance lead"), as_(a, "Biller")
    for show in ("held", "ready", "out", "back", "codes", "due", "coming"):
        u = f"/revenue/claims?show={show}"; t = boss.text(u); assert 'href="/patients/' not in t and 'data-href="/patients/' not in t, show
    assert "/patients/MU-" in bill.text("/revenue/claims?show=coming") and boss.get("/patients/MU-0001").status_code == 403
