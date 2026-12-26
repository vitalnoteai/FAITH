"""HH-670: the payer twin. What each plan needs next, how many visits are left, and every visit past its approval caught before the claim."""
import copy, csv, functools, json, os, re
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
import pytest
from faith import db, engine, schema, store
from faith.engine import payers as T
from faith.rules import library

DATA = os.path.join(schema.ROOT, "data", "made-up-agency"); BRANCHES = ("north", "south", "east", "west")
MA = ("PAY-2", "PAY-3", "PAY-4", "PAY-5"); DAYS = ("2026-02-20", "2026-03-31", "2026-05-04", "2026-06-15", "2026-07-17", "2026-08-31", "2026-11-30")
STATES = {"fine", "ask now", "waiting for an answer", "visits past approval", "approval ran out", "not needed", "not known"}
D, one = date.fromisoformat, timedelta(1)

def lines(name): return [json.loads(x) for x in open(os.path.join(DATA, name), encoding="utf-8")]
def by_patient(rows):
    out = defaultdict(list)
    for r in rows: out[r["patient_id"]].append(r)
    return out

@pytest.fixture(scope="module")
def files():
    """The data files themselves, with nothing of FAITH's in between."""
    class F: pass
    f = F(); f.payers = {r["payer_id"]: r for r in csv.DictReader(open(os.path.join(DATA, "agency", "payers.csv"), encoding="utf-8"))}
    f.patients = {p["patient_id"]: p for b in BRANCHES for p in lines(f"patients/{b}-patients.jsonl")}; f.visits = by_patient(v for b in BRANCHES for v in lines(f"patients/{b}-visits.jsonl"))
    f.auths = by_patient(lines("operations/authorizations.jsonl")); f.claims = by_patient(lines("operations/claims.jsonl")); f.denials = lines("operations/denials.jsonl")
    f.on_four = [i for i, p in f.patients.items() if p["payer_id"] in MA]; return f

@pytest.fixture(scope="module")
def at(a):
    """Every plan-answer at one moment, worked out from the records as they were loaded, so other tests can't change them."""
    with db.connect(a, "owner") as c:
        rows = c.execute("""select part_id, source, record_key, patient_id, branch, known_at, body from part where batch_id = 1 and source = any(%s) order by known_at, part_id""",
                         ("patients referrals visits orders authorizations eligibility-checks claims denials documents payers payer-visit-rates".split(),)).fetchall()
    rows = [(r["known_at"], r["part_id"], r["source"], r["record_key"], r["patient_id"], r["branch"], r["body"]) for r in rows]
    def go(now, only=None):
        ag = engine.build([r for r in rows if r[4] is None or r[4] in only] if only else rows, datetime.fromisoformat(now), library.starting())
        return {p.id: {b["payer_id"]: b for _, b in T.plans(p, ag)} for p in ag.patients.values()}
    everyone = functools.lru_cache(go); return lambda now, only=None: go(now, only) if only else everyone(now)

# ---- One made-up patient built by hand, to stand on each side of a limit

def twin(today, payer="PAY-5", made=(), booked=(), approved=(), asked=(), orders=(), denied=(), checks=(), second="", status=None, decision="Accepted", received="2026-06-01T09:00", lib=None, time="23:59", more=()):
    """approved: (visits, first day, last day). asked: (day, answered or None, answer). orders: (visits a week, weeks) from the first visit."""
    now = datetime.fromisoformat(f"{today}T{time}"); p = engine.Patient("X", now); ag = engine.Agency(now, lib or library.starting()); long_ago = datetime(2000, 1, 1)
    def rec(source, key, body, when=long_ago, to=p): to.add(source, key, "North", when, body)
    for r in csv.DictReader(open(os.path.join(DATA, "agency", "payers.csv"), encoding="utf-8")): rec("payers", r["payer_id"], r, to=ag.loose)
    rec("payers", "PAY-9", {"payer_id": "PAY-9", "name": "Osprey Choice (made up)"}, to=ag.loose)
    rec("patients", "X", dict(payer_id=payer, second_payer=second, first="A", last="B")); rec("referrals", "R", dict(received_at=received, decision=decision))
    if status: rec("patients", "X", {"status": status[0]}, datetime.fromisoformat(status[1] + "T23:59"))
    for n, (day, state) in enumerate([(d, "done") for d in made] + [(d, "scheduled") for d in booked], 1): rec("visits", f"V{n:02d}", dict(date=day, status=state, visit_type="SOC" if n == 1 else "NURSE", discipline="SN", start=f"{day}T09:{n:02d}" if state == "done" else None))
    for v in more: rec("visits", v["key"], v)
    for n, (visits, first, last) in enumerate(approved, 1): rec("authorizations", f"A{n}", dict(payer_id=payer, asked=first, answered=first, approved_visits=visits, first_day=first, last_day=last, answer="Approved"))
    for n, (day, back, answer) in enumerate(asked, 1): rec("authorizations", f"B{n}", dict(payer_id=payer, asked=day, answered=back, answer=answer))
    if orders: rec("orders", "O", dict(taken=(list(made) or [today])[0], frequencies=[dict(discipline="SN", visits_a_week=v, weeks=w) for v, w in orders]))
    for n, (day, sent) in enumerate(denied, 1): rec("denials", f"D{n}", dict(claim_id=f"C{n}", payer_id=payer, denied=day, reason="Records not received", appeal_due=None, appealed=sent, outcome="Open"))
    for n, (when, plan, active) in enumerate(checks, 1): rec("eligibility-checks", f"E{n}", dict(payer_id=plan, checked_at=when, active=active))
    out = {b["payer_id"]: b for _, b in T.plans(p, ag)}; return out
def run(start, n, step=1): return [(D(start) + timedelta(step * i)).isoformat() for i in range(n)]

# ---- Both sides of every number

@pytest.mark.parametrize("payer", MA)
def test_the_last_approved_visit_and_the_one_after(payer, files):
    n = int(files.payers[payer]["first_block"]); ok = (n, "2026-06-02", "2026-08-16"); days = run("2026-06-02", n + 1)
    last = twin(days[n - 1], payer, made=days[:n], approved=[ok])[payer]; assert (last["over"], last["used"], last["left"], last["state"]) == ([], n, 0, "approval ran out")
    after = twin(days[n], payer, made=days, approved=[ok])[payer]; assert after["over"] == [f"V{n + 1:02d}"] and after["state"] == "visits past approval" and after["why"] == {f"V{n + 1:02d}": T.PAST}
    # The morning it's on the schedule, before it's made
    ahead = twin(days[n], payer, made=days[:n], booked=days[n:], approved=[ok], time="07:00")[payer]; assert (ahead["over"], ahead["over_next"], ahead["state"]) == ([], [f"V{n + 1:02d}"], "visits past approval") and "Ask the plan before making it" in ahead["next"]
    more = twin(days[n], payer, made=days, approved=[ok, (n, days[n], "2026-09-01")])[payer]; assert (more["over"], more["used"], more["left"], more["block"][:15]) == ([], 1, n - 1, "Approval 2 of 2")

def test_the_last_day_and_the_day_after():
    ok = [(8, "2026-06-02", "2026-06-30")]; made = ["2026-06-02", "2026-06-09"]
    assert twin("2026-06-30", made=made + ["2026-06-30"], approved=ok)["PAY-5"]["over"] == []
    b = twin("2026-07-01", made=made + ["2026-07-01"], approved=ok)["PAY-5"]; assert b["over"] == ["V03"] and b["why"]["V03"] == T.LATE and "outside the dates Tanglewood Gold approved" in b["next"]
    assert twin("2026-06-30", made=made, approved=ok)["PAY-5"]["state"] == "fine" and twin("2026-06-30", made=made, approved=ok)["PAY-5"]["left"] == 6
    b = twin("2026-07-01", made=made, approved=ok)["PAY-5"]; assert (b["state"], b["left"]) == ("approval ran out", 0) and "ended Jun 30" in b["next"]
    assert twin("2026-06-02", made=["2026-06-02"], approved=[(8, "2026-06-03", "2026-06-30")])["PAY-5"]["why"] == {"V01": T.EARLY}
    gap = [(1, "2026-06-02", "2026-06-05"), (3, "2026-06-10", "2026-06-30"), (3, "2026-07-10", "2026-07-30")]; assert twin("2026-07-09", made=["2026-06-02", "2026-06-10", "2026-07-09"], approved=gap)["PAY-5"]["why"] == {"V03": T.BETWEEN}

@pytest.mark.parametrize("payer", MA)
@pytest.mark.parametrize("ordered", (True, False))
def test_when_to_ask_again(payer, ordered, files):
    """Exactly the number the plan says, and one more. One visit a week, so the plan's days to decide don't come first."""
    r = files.payers[payer]; n, mark = int(r["first_block"]), int(r["ask_again_when_left"]); weeks = run("2026-06-02", n, 7); long = [(n, "2026-06-02", "2027-06-02")]; plan = [(1, 40)] if ordered else ()
    before = twin(weeks[n - mark - 2], payer, made=weeks[:n - mark - 1], approved=long, orders=plan)[payer]; assert (before["left"], before["state"]) == (mark + 1, "fine")
    exact = twin(weeks[n - mark - 1], payer, made=weeks[:n - mark], approved=long, orders=plan)[payer]; assert (exact["left"], exact["state"]) == (mark, "ask now") and f"{mark} of {n} are left" in exact["next"]

@pytest.mark.parametrize("payer", MA)
def test_the_day_to_ask_counts_the_plans_days_to_decide(payer, files):
    """Five visits a week use the block up fast, so the day to ask comes from the calendar and not from the visits left."""
    r = files.payers[payer]; n, wait = int(r["first_block"]), int(r["decision_days"]); b = twin("2026-06-02", payer, made=["2026-06-02"], approved=[(n, "2026-06-02", "2026-08-16")], orders=[(5, 8)])[payer]
    need = D("2026-06-02") + timedelta(7 * (n // 5)); assert D(b["ask_by"]) == need - timedelta(wait)          # the week the first visit past the block falls in
    assert b["left"] == n - 1 > int(r["ask_again_when_left"]) and b["state"] == ("ask now" if b["ask_by"] <= "2026-06-02" else "fine")

def test_the_day_to_ask_when_the_dates_run_out():
    """Weekly visits, 99 approved through June 30. The first visit past it can be July 1, and the plan takes 7 days, so the day to ask is June 24."""
    ok = [(99, "2026-06-02", "2026-06-30")]
    before = twin("2026-06-23", made=run("2026-06-02", 4, 7), approved=ok, orders=[(1, 12)])["PAY-5"]; assert (before["ask_by"], before["state"]) == ("2026-06-24", "fine") and "Ask for more by Jun 24" in before["next"]
    on = twin("2026-06-24", made=run("2026-06-02", 4, 7), approved=ok, orders=[(1, 12)])["PAY-5"]; assert (on["ask_by"], on["state"]) == ("2026-06-24", "ask now") and "today" in on["next"]

def test_no_request_when_what_is_left_covers_what_is_ordered():
    """Four left is Tanglewood Gold's mark. Two more ordered and the discharge visit fit in four. Four more and a discharge visit don't."""
    ok = [(8, "2026-06-02", "2026-08-16")]; made = run("2026-06-02", 4, 7)
    b = twin(made[-1], made=made, approved=ok, orders=[(1, 6)])["PAY-5"]; assert (b["left"], b["state"], b["ask_by"]) == (4, "fine", None) and "covers the visits still ordered" in b["next"]
    assert twin(made[-1], made=made, approved=ok, orders=[(1, 7)])["PAY-5"]["state"] == "fine" and twin(made[-1], made=made, approved=ok, orders=[(1, 8)])["PAY-5"]["state"] == "ask now"

def test_waiting_for_an_answer_and_the_day_its_late():
    ok = [(8, "2026-06-02", "2026-08-16")]; go = lambda day, n: twin(day, made=run("2026-06-02", n), approved=ok, asked=[("2026-06-08", None, None)])["PAY-5"]
    b = go("2026-06-15", 5); assert b["state"] == "waiting for an answer" and b["waiting"] == {"auth_id": "B1", "asked": "2026-06-08", "due": "2026-06-15", "late": False} and b["ask_by"] is None and "should answer by Jun 15" in b["next"]
    b = go("2026-06-16", 5); assert b["waiting"]["late"] and "Call the plan today" in b["next"]
    b = go("2026-06-10", 9); assert b["state"] == "visits past approval" and "was asked Jun 8" in b["next"]
    b = twin("2026-06-16", made=run("2026-06-02", 8), approved=ok, asked=[("2026-06-08", "2026-06-12", "Denied")])["PAY-5"]; assert b["state"] == "approval ran out" and 'answered "Denied" on Jun 12' in b["next"] and b["waiting"] is None

def test_before_any_approval():
    """Each plan's own words: before the first visit, before the second, or asked for within 2 days after the start."""
    for payer in ("PAY-3", "PAY-5"):
        b = twin("2026-06-01", payer)[payer]; assert (b["state"], b["ask_by"], b["left"]) == ("ask now", "2026-06-01", None)
        assert twin("2026-06-02", payer, made=["2026-06-02"])[payer]["why"] == {"V01": T.NONE}
        assert "Hold the first visit" in twin("2026-06-01", payer, asked=[("2026-06-01", None, None)])[payer]["next"]
    b = twin("2026-06-02", "PAY-2", made=["2026-06-02"])["PAY-2"]; assert (b["over"], b["state"]) == ([], "ask now")
    assert twin("2026-06-03", "PAY-2", made=["2026-06-02", "2026-06-03"])["PAY-2"]["why"] == {"V02": T.NONE}
    start = lambda day, **k: twin(day, "PAY-4", made=["2026-06-02", "2026-06-03"], **k)["PAY-4"]
    b = start("2026-06-04"); assert (b["over"], b["state"], b["ask_by"]) == ([], "ask now", "2026-06-04") and "asked for within 2 days after start" in b["next"]
    assert start("2026-06-05")["over"] == ["V01", "V02"] and start("2026-06-05", asked=[("2026-06-04", None, None)])["over"] == [] and start("2026-06-05", asked=[("2026-06-05", None, None)])["over"] == ["V01", "V02"]
    b = twin("2026-06-01", decision=None)["PAY-5"]; assert b["state"] == "fine" and "isn't decided yet" in b["next"]
    assert twin("2026-06-01", decision="Declined")["PAY-5"]["state"] == "not needed"

@pytest.mark.parametrize("payer", ("PAY-1", *MA, "PAY-6"))
def test_the_last_day_to_appeal_and_the_day_after(payer, files):
    n = int(files.payers[payer]["appeal_days"]); due = D("2026-06-10") + timedelta(n); go = lambda d, sent=None: twin(d.isoformat(), payer, denied=[("2026-06-10", sent)])[payer]
    b = go(due); x = b["denial"]["open"][0]; assert b["denial"]["appeal_days"] == n and (x["appeal_due"], x["days_left"], x["state"]) == (due.isoformat(), 0, "Today is the last day to appeal") and "Appeal the claim denied Jun 10" in b["next"]
    b = go(due + one); assert b["denial"]["open"][0]["state"].startswith("The last day to appeal was") and "Appeal the claim" not in b["next"]
    b = go(due, "2026-06-20"); assert b["denial"]["open"][0]["state"].startswith("Appealed Jun 20") and "Appeal the claim" not in b["next"]

# ---- Plans that need nothing, or that FAITH doesn't know

def test_traditional_medicare_needs_none(at):
    b = twin("2026-09-30", "PAY-1", made=run("2026-06-02", 100), orders=[(7, 20)])["PAY-1"]; assert (b["state"], b["over"], b["left"], b["ask_by"], b["needs_approval"], b["forms"]) == ("not needed", [], None, None, "None needed", "None needed")
    for day in DAYS: assert {x["PAY-1"]["state"] for x in at(day + "T23:59").values() if "PAY-1" in x} == {"not needed"}

def test_medicaids_first_60_days():
    """June 2 is day 1, so July 31 is day 60 and August 1 is day 61. Its rules stop there, so FAITH says it can't tell and never calls the visit past approval."""
    go = lambda day, made, **k: twin(day, "PAY-6", made=["2026-06-02", *made], **k)["PAY-6"]
    b = go("2026-07-31", ["2026-07-31"]); assert (b["state"], b["cant_tell"]) == ("not needed", []) and "through Jul 31" in b["next"]
    b = go("2026-08-01", ["2026-07-31", "2026-08-01"]); assert (b["state"], b["over"], b["cant_tell"], b["why"]) == ("not known", [], ["V03"], {"V03": T.UNSAID}) and "authorization clerk" in b["next"]
    # Its days to decide aren't on file, so the asking starts when the recertification window opens on day 56
    b = go("2026-07-26", ["2026-07-21"], orders=[(1, 12)]); assert (b["state"], b["ask_by"]) == ("not needed", "2026-07-27") and "Ask by Jul 27" in b["next"]
    assert go("2026-07-27", ["2026-07-21"], orders=[(1, 12)])["state"] == "ask now" and go("2026-07-27", ["2026-07-21"], orders=[(1, 7)])["state"] == "not needed"
    b = go("2026-08-04", ["2026-08-04"], approved=[(5, "2026-08-01", "2026-09-30")]); assert (b["over"], b["cant_tell"], b["used"], b["left"]) == ([], [], 1, 4)

def test_a_plan_that_pays_second():
    b = twin("2026-06-15", "PAY-1", made=["2026-06-02"], second="PAY-6"); assert set(b) == {"PAY-1", "PAY-6"} and (b["PAY-6"]["pays"], b["PAY-6"]["state"]) == ("second", "not needed") and "Traditional Medicare pays first" in b["PAY-6"]["next"]

def test_a_plan_that_isnt_known_goes_to_a_person():
    for payer in ("PAY-9", "PAY-77", "", None):
        (b,) = twin("2026-06-15", payer, made=["2026-06-02"], denied=[("2026-06-10", None)]).values()
        assert (b["state"], b["needs_approval"], b["who"], b["left"], b["over"]) == ("not known", "Not known", "Authorization clerk", None, []) and "authorization clerk" in b["next"].lower() and "PAY-" not in b["next"]
    assert "Osprey Choice" in twin("2026-06-15", "PAY-9")["PAY-9"]["next"]
    # A rule nobody can read, and one that wasn't in force yet, are not known either
    for change in (dict(data={"approval_when": "ask nicely"}), dict(data={"approval_when": "within-days-after-start"}), dict(starts_on=date(2026, 7, 1))):
        assert twin("2026-06-15", lib=changed("PAY-5", **change), made=["2026-06-02"])["PAY-5"]["state"] == "not known"

def changed(payer, version=None, **new):
    """The library with one plan's rule replaced, or a newer version added beside it."""
    items = [copy.copy(i) for i in library.starting().items]; r = next(i for i in items if (i.kind, i.item_id) == ("payer rule", payer))
    if version: r = copy.copy(r); r.version = version; items.append(r)
    for k, v in new.items(): setattr(r, k, {**r.data, **v} if k == "data" and version else v)
    return library.Library(items)

def test_the_rule_in_force_that_day():
    """From June 15 the plan wants to be asked with 6 left, takes 10 days and gives 20 to appeal. What came before keeps the older rule."""
    lib = changed("PAY-5", version=2, starts_on=date(2026, 6, 15), data=dict(ask_again_when_left=6, decision_days=10, appeal_days=20)); go = lambda day, **k: twin(day, lib=lib, made=["2026-06-02", "2026-06-03"], approved=[(8, "2026-06-02", "2026-08-16")], **k)["PAY-5"]
    assert go("2026-06-14")["state"] == "fine" and go("2026-06-15")["state"] == "ask now"
    assert go("2026-06-14", asked=[("2026-06-14", None, None)])["waiting"]["due"] == "2026-06-21" and go("2026-06-15", asked=[("2026-06-15", None, None)])["waiting"]["due"] == "2026-06-25"
    assert [x["appeal_due"] for x in go("2026-06-20", denied=[("2026-06-14", None), ("2026-06-15", None)])["denial"]["open"]] == ["2026-07-05", "2026-08-13"]

def test_the_plan_changes_in_the_middle():
    """A check on June 10 finds a new plan. The visits before it stay with the old one, and the new one starts with nothing approved."""
    made = ["2026-06-02", "2026-06-09", "2026-06-10"]; ok = [(8, "2026-06-02", "2026-08-16")]; same = [("2026-06-01T12:00", "PAY-5", True)]
    before = twin("2026-06-09", made=made[:2], approved=ok, checks=same); assert set(before) == {"PAY-5"} and before["PAY-5"]["left"] == 6
    b = twin("2026-06-10", made=made, approved=ok, checks=same + [("2026-06-10T08:00", "PAY-3", True)]); old, new = b["PAY-5"], b["PAY-3"]
    assert (old["pays"], old["used"], old["over"], old["state"]) == ("before", 2, [], "fine") and (new["pays"], new["over"], new["state"]) == ("first", ["V03"], "visits past approval") and "no approval from Copperfield Senior Plan" in new["next"]
    b = twin("2026-06-10", made=made, approved=ok, checks=same + [("2026-06-10T08:00", "PAY-5", False)])["PAY-5"]; assert b["state"] == "not known" and "wasn't active when it was checked Jun 10" in b["next"] and b["why"] == {"V03": T.OVER}
    assert twin("2026-06-10", made=made, approved=ok, checks=same + [("2026-06-10T08:00", "PAY-6", True)], second="PAY-6")["PAY-5"]["pays"] == "first"

def test_what_counts_and_what_doesnt():
    """A missed visit, a check on an aide and a visit nobody closed use nothing up."""
    extra = [dict(key="W1", date="2026-06-03", status="missed", visit_type="NURSE", discipline="SN"), dict(key="W2", date="2026-06-03", status="done", visit_type="AIDE_SUP", discipline="SN", start="2026-06-03T10:00"), dict(key="W3", date="2026-06-03", status="scheduled", visit_type="NURSE", discipline="SN")]
    b = twin("2026-06-05", made=["2026-06-02", "2026-06-04", "2026-06-05"], approved=[(3, "2026-06-02", "2026-08-16")], more=extra)["PAY-5"]; assert (b["used"], b["left"], b["over"], b["over_next"]) == (3, 0, [], [])

# ---- The whole agency, counted again from the files

def test_the_files_show_which_visits_count(files):
    """Why the count is what it is. Every later approval starts on the day of the first visit past the ones before, and no claim has the kinds left out."""
    fit = Counter(); billed = {v for c in files.claims.values() for x in c for v in x["visit_ids"]}
    for i, auths in files.auths.items():
        ds = sorted(v["date"] for v in files.visits[i] if v["status"] == "done" and v["visit_type"] not in ("AIDE_SUP", "NOT_ADMITTED")); had = 0
        for n, x in enumerate(auths):
            if n: fit[len(ds) > had and ds[had] == x["first_day"]] += 1
            had += x["approved_visits"]
    assert fit == {True: 479}
    for v in (v for x in files.visits.values() for v in x): assert (v["visit_id"] in billed) == (v["status"] == "done" and v["visit_type"] not in T.NOT_COUNTED), v["visit_id"]

def recount(files, i, day):
    """Counted again from the files alone, a different way: go through the approvals one at a time and hand each its visits."""
    night = day + "T23:59"; made = sorted([v for v in files.visits[i] if v["visit_type"] not in ("AIDE_SUP", "NOT_ADMITTED") and v["status"] == "done" and (v["synced_at"] or v["date"] + "T23:59") <= night], key=lambda v: (v["date"], v["start"], v["visit_id"]))
    left_over, rows = [v["visit_id"] for v in made], []; when = {v["visit_id"]: v["date"] for v in made}
    for x in sorted((x for x in files.auths[i] if x["answered"] <= day), key=lambda x: (x["first_day"], x["answered"], x["auth_id"])):
        got = [v for v in left_over if x["first_day"] <= when[v] <= x["last_day"]][:x["approved_visits"]]; left_over = [v for v in left_over if v not in got]; rows.append((x, len(got)))
    usable = sum(x["approved_visits"] - n for x, n in rows if x["last_day"] >= day)
    return left_over, usable if rows else None, {x["auth_id"]: (x["approved_visits"], n, x["first_day"], x["last_day"]) for x, n in rows}

def test_every_count_matches_the_files_on_seven_days(at, files):
    past = Counter()
    for day in DAYS:
        got = at(day + "T23:59")
        for i in files.on_four:
            if i not in got: assert not any(x["asked"] <= day for x in files.auths[i]); continue
            b = got[i][files.patients[i]["payer_id"]]; over, usable, rows = recount(files, i, day)
            assert sorted(b["over"]) == sorted(over), (day, i); assert b["left_in_all"] == usable, (day, i); past[day] += bool(over)
            assert (b["auth_id"] is None and not rows) or (b["approved"], b["used"], b["first_day"], b["last_day"]) == rows[b["auth_id"]], (day, i)
            today = any(v["date"] <= day for v in files.visits[i] if v["visit_id"] in b["over_next"]); assert (b["state"] == "visits past approval") == bool(over or today), (day, i)          # one later this week is something to ask about and hasn't gone past yet
            assert not b["over_next"] or b["state"] in ("visits past approval", "ask now", "waiting for an answer"), (day, i)
    print("\nPatients with a visit past approval, by day:", dict(past)); assert past["2026-11-30"] == 40 and list(past.values()) == sorted(past.values())

def test_every_visit_past_its_approval_is_caught_that_day_and_before_the_claim(at, files):
    """HH-670 and HH-673. The 33 whose visits passed the number, and 7 more with a visit outside the approved dates, on all four plans."""
    end = at("2026-11-30T23:59"); mine = {i: end[i][files.patients[i]["payer_id"]] for i in files.on_four}; hurt = {i: recount(files, i, "2026-11-30")[0] for i in files.on_four}; hurt = {i: v for i, v in hurt.items() if v}
    number = {i for i in hurt if T.PAST in mine[i]["why"].values()}; plans = Counter(files.patients[i]["payer_id"] for i in hurt)
    assert len(number) == 33 and len(hurt) == 40 and set(plans) == set(MA)
    when = {v["visit_id"]: v for i in hurt for v in files.visits[i]}; days = defaultdict(list)
    for i, vs in hurt.items():
        for v in vs: days[when[v]["date"]].append((i, v))
    for day, xs in days.items():
        who = frozenset(i for i, _ in xs); night, morning = at(day + "T23:59", who), at(day + "T07:00", who)
        for i, v in xs:
            b = night[i][files.patients[i]["payer_id"]]; assert v in b["over"] + b["over_next"] and b["state"] == "visits past approval", (i, v)
            claims = [c for c in files.claims[i] if v in c["visit_ids"]]; assert claims and all(not c["sent"] or c["sent"] > day for c in claims), (i, v)
        # That morning's schedule has no times and somebody may still miss a visit, so FAITH knows at least how many are past it and not yet which
        for i in who: b = morning[i][files.patients[i]["payer_id"]]; assert len(b["over_next"]) >= sum(x == i for x, _ in xs) and b["state"] == "visits past approval", (day, i)
    print(f"\n{sum(map(len, hurt.values()))} visits past approval on {len(hurt)} patients {dict(sorted(plans.items()))}. Every one showed that morning, was caught that day and came before its claim")

def test_the_request_opens_before_the_last_approved_visit(at, files):
    """HH-673, on the 33. The day before the last visit that was covered, FAITH is already saying to ask."""
    end = at("2026-11-30T23:59"); n = 0
    for i in files.on_four:
        payer = files.patients[i]["payer_id"]; b = end[i][payer]
        if T.PAST not in b["why"].values(): continue
        last = max(D(v["date"]) for v in files.visits[i] if v["status"] == "done" and v["visit_type"] != "AIDE_SUP" and v["visit_id"] not in b["over"]); n += 1
        b = at((last - one).isoformat() + "T23:59", frozenset([i]))[i][payer]; assert b["state"] == "ask now" and b["ask_by"], (i, b["state"], b["next"])
    assert n == 33

def test_appeal_dates_match_the_plans_letters(at, files):
    """The 140 denials, each counted from the plan's rule and held against the date in its own letter."""
    got = at("2026-11-30T23:59"); n = 0
    for d in files.denials:
        assert D(d["denied"]) + timedelta(int(files.payers[d["payer_id"]]["appeal_days"])) == D(d["appeal_due"])
        x = [x for x in got[d["patient_id"]][d["payer_id"]]["denial"]["open"] if x["claim_id"] == d["claim_id"]]; assert bool(x) == (d["outcome"] == "Open")
        if x: n += 1; assert x[0]["appeal_due"] == d["appeal_due"] and not x[0]["dates_disagree"]
    assert n == sum(d["outcome"] == "Open" for d in files.denials) > 80

def test_every_patient_has_an_answer_in_plain_words(at, files):
    for day in DAYS:
        for i, rows in at(day + "T23:59").items():
            assert files.patients[i]["payer_id"] in rows
            for b in rows.values():
                t = json.dumps(b); assert b["state"] in STATES and b["next"].endswith(".") and b["who"] and b["based_on"] and b["how_it_pays"] != "Not known"
                assert not re.search(r"_cents|\$|\u2014", t) and not re.search(r"MU-|PAY-|None|_|  ", b["next"]), b["next"]
    end = at("2026-11-30T23:59"); known = {k for i, r in end.items() for k in r}; assert len(end) == 1000 and known == set(files.payers)

def test_only_the_right_people_see_it(a, staff):
    """It's in the database for the day the clock shows, by branch, and never for someone whose job doesn't have approvals."""
    engine.ensure(a); clerk, aide = staff("Authorization clerk").row, staff("AIDE").row
    with db.as_person(a, clerk["person_id"]) as c: rows = store.worked(c, "plan-answer")
    assert rows and {r["branch"] for r in rows} == {clerk["branch"]} and all(r["body"]["state"] in STATES for r in rows)
    with db.as_person(a, aide["person_id"]) as c: assert store.worked(c, "plan-answer") == []
