"""Where the agency is stuck, what's causing it, whether an action helped, and who hears about a pattern in one person's work (HH-664 to HH-666, HH-690, HH-724).
The counts are made again here from the raw records. Nothing in this file has seen the answer key.
# parallel: 3
# last: actions, late notes and answers are written down, and FAITH never takes a record back"""
import html, json, os, re, sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from types import SimpleNamespace as Fake
from urllib.parse import parse_qs, unquote, urlsplit
import pytest
sys.path.insert(0, os.path.dirname(__file__))
from conftest import Person
from test_step9_growth import as_, at, every, made, main_, page, raw, rows, t, text, told
from faith import db, engine, store
from faith.engine import measures, stuck
NOON = datetime(2026, 6, 16, 10, 30); BRANCHES = ("North", "South", "East", "West"); FAITH = "FAITH-ENGINE"
LEADERS = ("Founder", "Administrator", "Director of nursing", "Quality lead", "Compliance lead", "Branch manager", "Patient care manager")

@pytest.fixture(scope="module", autouse=True)
def june(a):
    was = rows(a, "select now_at from agency_clock")[0]["now_at"]; at(a, NOON); yield
    rows(a, "update agency_clock set now_at = %s", was); rows(a, "update worked_state set version = 'none'")
def leader(a, role):
    if role == "Founder": x = rows(a, "select person_id, name from person where role = 'Founder' and active limit 1")[0]; p = Person(a, "cody", a["founder_password"]); p.id, p.name = x["person_id"], x["name"]; return p
    return as_(a, role, "North" if role in ("Branch manager", "Patient care manager") else None)
@pytest.fixture(scope="module")
def boss(a): return as_(a, "Administrator")
def staff_names(a):
    """Everyone who works here, by name and number. A patient can have the same name as a nurse, so those few names are left to the number."""
    pats = {r["n"] for r in rows(a, "select (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients'")}; l = rows(a, "select person_id i, name n from person where kind in ('person', 'staff') and person_id <> 'FAITH-ENGINE'"); return {r["i"]: r["n"] for r in l}, {r["n"] for r in l} - pats
def branch_of(): return {p["patient_id"]: p["branch"] for p in every("patients")}

# ---- North's cause, from the counts (the step's own finish line)

def by_hand(now):
    """News of hospital stays and weeks with a therapist open, counted from the raw files: {branch: [[late, stays], [weeks with nobody open, weeks]]}"""
    where, since, out = branch_of(), now.date() - timedelta(90), {b: [[0, 0], [0, 0]] for b in BRANCHES}
    for s in raw("hospital-stays"):
        heard = date.fromisoformat(s["agency_learned"][:10])
        if since <= heard < now.date(): n = out[where[s["patient_id"]]][0]; n[1] += 1; n[0] += (heard - date.fromisoformat(s["from"])).days > 1          # the file has a day and no time, so FAITH knows it when that day is over
    for r in raw("open-capacity"):
        w = date.fromisoformat(r["week_of"])
        if r["discipline"] in ("PT", "OT", "ST") and since <= w <= now.date(): n = out[r["branch"]][1]; n[1] += 1; n[0] += r["openings_for_new_patients"] < 1
    return out
@pytest.mark.parametrize("day_", [10, 16, 23, 30])
def test_HH_664_norths_cause_is_found_from_the_counts_and_nobody_else_is_blamed_for_it(a, day_):
    now = datetime(2026, 6, day_, 18, 0); at(a, now); found = defaultdict(set); [found[b["branch"]].add(b["measure"]) for b in made(a, "pattern").values()]; n = made(a, "measure"); hand = by_hand(now)
    assert {"WM-NEWS", "WM-OPEN"} <= found["North"], found; assert not any({"WM-NEWS", "WM-OPEN"} & found[b] for b in BRANCHES if b != "North"), found
    for b in BRANCHES:
        for i, id in enumerate(("WM-NEWS", "WM-OPEN")): x = n.get(f"{id}:{b}") or dict(of=0, hits=0); assert [x["of"] - x["hits"], x["of"]] == hand[b][i], (day_, b, id, x["of"], x["hits"], hand[b][i])
    late = next(b for b in made(a, "pattern").values() if b["branch"] == "North" and b["measure"] == "WM-NEWS"); assert late["place"] in (0, 1) and all(x["measure"] not in found["North"] for x in late["leads"])          # what it leads to is told under it and never as a cause of its own
    print(day_, {b: hand[b] for b in BRANCHES}, {b: sorted(v) for b, v in found.items()})
def test_the_page_says_the_cause_in_words_and_every_way_of_adding_up_agrees(a, boss):
    at(a, NOON); s = text(main_(boss, "/flow/causes?branch=North")); assert "North hears about hospital stays late" in s and "North has too few therapists with room" in s; assert "Nothing stands out" in text(main_(boss, "/flow/causes?branch=South")) or "North" not in text(main_(boss, "/flow/causes?branch=South")).split("What stands out")[1].split("What's in the way")[0]
    l = [x for b in made(a, "stuck").values() for x in b["lines"]]; assert l
    for by in ("step", "branch", "discipline", "office", "payer", "role"):
        t_ = page(boss, f"/flow/bottlenecks?by={by}&all=1"); got = [int(x) for x in re.findall(r"<strong>(\d+)</strong>", t_)]; assert sum(got) == len(l), (by, sum(got), len(l))
    for w in ("Who has it", "Where it began", "What's in the way"): assert w in text(page(boss, "/flow/bottlenecks"))

def test_work_delays_opens_the_specific_task_across_branches(a, boss):
    """Oldest overdue task first, even when it is in a different branch."""
    at(a, NOON)
    board = main_(boss, "/flow/bottlenecks")
    assert "Review overdue tasks" in board and 'href="/flow/lines?late=1"' in board
    tasks = [x for b in made(a, "stuck").values() for x in b["lines"] if x["late"]]
    tasks.sort(key=lambda x: (x["at"] or "9", x["line"]))
    assert len(tasks) > 50
    for index, url in [(0, "/flow/lines?late=1"), (50, "/flow/lines?late=1&page=2")]:
        body = main_(boss, url)
        links = [html.unescape(u) for u in re.findall(r'href="(/patients/[^"]+/needs[?][^"]+)"', body)]
        assert len(links) == min(50, len(tasks) - index)
        for link, task in zip(links, tasks[index:index + 50]):
            destination = urlsplit(link)
            assert destination.path == f"/patients/{task['patient']}/needs"
            assert parse_qs(destination.query) == {"open": ["1"], "line": [task["line"]]}
        assert "data-come-here" in main_(boss, links[0])
    filtered = main_(boss, "/flow/lines?by=step&pick=visits&branch=North&late=1")
    assert 'href="/flow/lines?branch=North&amp;by=step&amp;pick=visits"' in filtered
    assert "Back to work delays" in filtered

# ---- A number opens to its rows (HH-724)

def gauges(t_): return [(m[1], int(m[2]), int(m[3])) for m in re.finditer(r'<a [^>]*?href="([^"]+)"[^>]*?data-hits="(\d+)"[^>]*?data-of="(\d+)"', t_)]

def test_monthly_links_preserve_the_branch_and_reproduce_the_engine_counts(a, boss):
    at(a, NOON)
    body = made(a, "measure")["M02.04:North"]
    detail = html.unescape(main_(boss, "/measures/M02.04?branch=North"))
    assert "Partial month" in detail and "Full month" in detail and "Lower is better" in detail
    assert "measure=M02.04&branch=North#begin" in detail
    for key, hit, of in body["months"]:
        url = f"/measures/M02.04/patients?branch=North&month={key}"
        assert url in detail
        records = html.unescape(main_(boss, url))
        assert f'data-total="{of}" data-hits="{hit}"' in records
        assert f"branch=North&only=wrong&month={key}" in records
    stay = main_(boss, "/measures/M03.02?branch=North")
    assert "no monthly rate" in stay and "month=2026-" not in stay
    assert boss.get("/measures/M03.02/patients?month=2026-05").status_code == 404

def test_each_problem_opens_its_own_action(a, boss):
    at(a, NOON)
    links = [parse_qs(urlsplit(html.unescape(href)).query) for href in re.findall(r'href="(/flow/causes\?[^"]+)"', main_(boss, "/leadership/overview?branch=North"))]
    for measure in ("WM-NEWS", "WM-OPEN"):
        assert any(q.get("branch") == ["North"] and q.get("pick") == ["North:" + measure] for q in links)

def test_change_needs_adjacent_full_months_with_enough_records():
    from faith.areas.measures import change, monthly
    metric = measures.LIVE["M02.04"]
    data = dict(since="2026-03-18", at="2026-06-16T10:30", of=100,
                months=[["2026-03", 8, 20], ["2026-04", 8, 40], ["2026-05", 3, 20], ["2026-06", 19, 20]])
    assert [m["full"] for m in monthly(metric, data)] == [False, True, True, False]
    assert change(metric, data) == "Apr to May · down 5 percentage points"
    assert change(measures.LIVE["M03.02"], data) == ""
    assert not change(metric, dict(data, of=99, months=[*data["months"][:2], ["2026-05", 3, 19], data["months"][-1]]))
    assert not change(metric, dict(data, of=80, months=[*data["months"][:2], data["months"][-1]]))

def test_deadline_and_record_are_in_the_same_month_even_if_signed_later():
    book = object.__new__(measures.Book)
    book.today, book.since = date(2026, 6, 16), date(2026, 3, 18)
    book.clocks = {"order-signed": [Fake(patient="A", body=dict(state="done late", due="2026-05-31", done_at="2026-06-03", why="Signed late", based_on=[]))]}
    assert list(book.clock("order-signed", "Signature"))[0][5] == "2026-05-31"

def test_HH_724_every_number_opens_to_a_list_that_adds_up_to_it(a, boss):
    at(a, NOON); mine = {r["k"] for r in rows(a, "select distinct patient_id k from record where source = 'patients'")}; behind = made(a, "measure-rows"); n = made(a, "measure"); assert len(n) >= 100
    for k, b in n.items():
        l = behind[k]["rows"]; assert (len(l), sum(bool(r[1]) for r in l)) == (b["of"], b["hits"]), k; assert {r[0] for r in l if r[0]} <= mine, k          # the same rows, and nobody from anywhere else
    seen = 0
    for u in ("/leadership/overview", "/leadership/overview?branch=North", "/leadership/overview?branch=East&when=week"):
        g = gauges(page(boss, u)); assert len(g) >= 2, u
        for href, hits, of in g:
            before = rows(a, "select count(*) n from log where person_id = %s and what = 'The patients behind a number'", boss.id)[0]["n"]; p = page(boss, html.unescape(href)); m = re.search(r'data-total="(\d+)" data-hits="(\d+)"', p); assert (int(m[1]), int(m[2])) == (of, hits), (href, m.groups(), of, hits)
            assert rows(a, "select count(*) n from log where person_id = %s and what = 'The patients behind a number'", boss.id)[0]["n"] == before + 1; seen += 1
    # turn every page of one list, and open patients from it
    names, at_, last = [], 1, None
    while True:
        p = main_(boss, f"/measures/WM-NEWS/patients?page={at_}"); part = re.findall(r'href="(/patients/[^"]+|/chart/[^"]+|/clinical/[^"]+)"', p); names += part
        if f"page={at_ + 1}" not in p: break
        at_ += 1
    want = sum(b["of"] for k, b in n.items() if k.startswith("WM-NEWS:")); assert len(names) >= want, (len(names), want)
    for u in sorted(set(names))[:12]: r = boss.get(html.unescape(u)); assert r.status_code == 200, u
    print(seen, "numbers opened")
def test_HH_724_every_measure_page_opens_and_no_share_shows_under_twenty(a, boss):
    n = made(a, "measure"); ids = sorted({b["measure"] for b in n.values()}); assert set(ids) == {i for i, m in measures.LIVE.items()} & set(ids) and len(ids) >= 28
    for id in ids:
        for b in BRANCHES:
            x = n.get(f"{id}:{b}")
            if not x or not 0 < x["of"] < 20 or measures.LIVE[id]["way"] != "gauge": continue
            s = text(main_(boss, f"/measures/{id}?branch={b}")).split("What it counts")[0].split("What went wrong")[0]; own = s.split("Each branch")[0]; assert "%" not in own, (id, b, own[:300]); break
        assert boss.get(f"/measures/{id}").status_code == 200, id
    small = [(b, st) for b in BRANCHES for st in [Counter(x["discipline"] for x in made(a, "stuck")[b]["lines"])]]; assert small
    for m in re.finditer(r"(\d+)% of ([\d,]+) patients", " ".join(text(page(boss, f"/flow/bottlenecks?by={by}&all=1")) for by in ("discipline", "office", "payer", "role"))): assert int(m[2].replace(",", "")) >= 20, m[0]
def test_a_nurse_opens_none_of_these_pages(a):
    n = as_(a, "RN", "North"); assert [n.get(u).status_code for u in ("/leadership/overview", "/flow/bottlenecks", "/flow/lines", "/flow/causes", "/flow/results", "/measures/WM-NEWS", "/measures/WM-NEWS/patients")] == [403] * 7
    m = as_(a, "Branch manager", "North"); s = text(main_(m, "/flow/lines?branch=South")); assert "South" not in s.split("Open")[0]; other = {p for p, b in branch_of().items() if b != "North"}
    with db.as_person(a, m.id) as c: assert {r["b"] for r in c.execute("select distinct branch b from worked_out where source in ('measure', 'measure-rows', 'stuck', 'pattern', 'pattern-count')")} == {"North"}
    assert not other & {x["patient"] for x in made(a, "stuck")["North"]["lines"]}

# ---- No staff name reaches a leader (the other half of the finish line)

PLACES = ["/leadership/overview", "/leadership/overview?when=week", "/flow/causes", "/flow/causes?branch=North", "/flow/results", *(f"/flow/bottlenecks?by={w}&all=1" for w in ("step", "discipline", "office", "payer", "role"))]
def test_no_staff_name_is_in_anything_a_leader_can_open(a):
    at(a, NOON); ids, names = staff_names(a); held = rows(a, "select source s, record_key k, body::text b from worked_out where source in ('measure', 'measure-rows', 'stuck', 'pattern', 'pattern-count', 'action-check')"); assert len(held) > 250
    any_ = re.compile("|".join(re.escape(x) for x in sorted(names, key=len, reverse=True))); num = re.compile(r"\bEMP-\d+")
    for r in held: assert not any_.search(r["b"]) and not num.search(r["b"]), (r["s"], r["k"], (any_.search(r["b"]) or num.search(r["b"]))[0])
def test_no_staff_name_shows_on_any_leaders_page(a):
    ids, names = staff_names(a); any_ = re.compile("|".join(re.escape(x) for x in sorted(names, key=len, reverse=True))); num = re.compile(r"\bEMP-\d+"); looked = 0; late = [i for i in measures.LIVE]
    for role in LEADERS:
        p = leader(a, role); places = PLACES + ["/flow/lines", "/flow/lines?late=1"] + [f"/measures/{i}{x}" for i in (late if role in ("Administrator", "Branch manager") else late[::5]) for x in ("", "/patients?only=wrong")]
        for u in places:
            r = p.get(u)
            if r.status_code != 200: assert r.status_code == 403, (role, u, r.status_code); continue
            s = text(re.split(r"</main>", r.get_data(as_text=True).split("<main", 1)[1])[0]); looked += 1; hit = next((m[0] for m in any_.finditer(s) if m[0] != p.name), None) or num.search(s); assert not hit, (role, u, hit)
    print(looked, "pages read")

# ---- One action, and the same count again (HH-665)

def test_HH_665_an_action_is_taken_on_and_two_weeks_later_the_screen_says_whether_it_helped(a, boss):
    at(a, NOON); m = as_(a, "Branch manager", "North"); t_ = page(m, "/flow/causes?pick=North:WM-NEWS"); box = t_.split('id="agree"', 1)[1]; crew = re.findall(r'<option[^>]*value="(EMP-\d+)"', box); assert crew and "Assign action" in t_ and "Review date" in box
    roles = {r["person_id"]: r["role"] for r in rows(a, "select person_id, role from person")}; assert not {roles[i] for i in crew} & {"RN", "LPN", "PT", "PTA", "OT", "ST", "AIDE", "MSW"}
    nurse = as_(a, "RN", "North"); u = "/flow/actions/North/WM-NEWS"; good = dict(what="Ask each hospital for a notice the same day", owner=crew[0], again="2026-06-30")
    assert nurse.post(u, **good).status_code == 403 and as_(a, "Branch manager", "South").post(u, **good).status_code == 404 and "Say what changes" in told(m, u, **{**good, "owner": nurse.id}) and "next three months" in told(m, u, **{**good, "again": "2026-06-16"}) and not rows(a, "select 1 from part where source = 'leader-action'")
    assert "We count again Jun 30" in told(m, u, **good) and "Somebody already has" in told(boss, u, **good); key = rows(a, "select record_key k from part where source = 'leader-action'")[0]["k"]
    engine.ensure(a, whole=True); s = text(main_(m, f"/flow/results?action={key}")); assert "Counting" in s or "count again" in s.lower()
    at(a, datetime(2026, 6, 30, 9, 0)); where, c = branch_of(), made(a, "action-check")[key]; n = {}
    for w, lo, hi in (("before", date(2026, 6, 2), date(2026, 6, 16)), ("since", date(2026, 6, 16), date(2026, 6, 30))):
        l = [(date.fromisoformat(x["agency_learned"][:10]) - date.fromisoformat(x["from"])).days > 1 for x in raw("hospital-stays") if where[x["patient_id"]] == "North" and lo < date.fromisoformat(x["agency_learned"][:10]) <= hi]; n[w] = [sum(l), len(l)]
    # a stay that began this month and that nobody knew of by the clock isn't counted, so the raw list is held to what was known
    assert c["before"] == n["before"] and c["since"] == n["since"], (c, n); assert c["state"] in ("worked", "came down", "didn't", "can't tell") and (c["state"] == "didn't") == (n["since"][1] > 0 and n["before"][1] > 0 and n["since"][0] / n["since"][1] >= n["before"][0] / n["before"][1])
    s = text(main_(m, f"/flow/results?action={key}")); assert c["words"] in s and "Something else may have changed" in s and "Decide what's next" in s; print(c)
    v = f"/flow/results/{key}/next"; assert "Pick what happens" in told(m, v, next="Fire somebody") and "count again Jul 14" in told(m, v, next="Look again in two weeks") and "Saved" in told(m, v, next="Keep doing it", why="It's holding"); assert "Keep doing it" in text(main_(m, f"/flow/results?action={key}"))
def test_the_four_answers_to_did_it_help(a):
    def says(before, since, today=date(2026, 6, 30)):
        r = lambda n, bad, d: [["P", i >= bad, "", "x", "y", d, None] for i in range(n)]; act = type("A", (dict,), {"key": "act"})(measure="WM-NEWS", branch="North", agreed_at="2026-06-16T10:00", again_on="2026-06-30"); ag = Fake(all=lambda s: [act], measures={"WM-NEWS": {"North": r(before[1], before[0], "2026-06-10") + r(since[1], since[0], "2026-06-20")}}, today=today, now=datetime.combine(today, datetime.min.time())); f = stuck.checks; f = getattr(f, "__wrapped__", f); return list(f(ag, {}))[0][3]["state"]
    assert [says((18, 20), (2, 20)), says((4, 6), (2, 6)), says((4, 6), (5, 6)), says((4, 6), (0, 0)), says((4, 6), (0, 3), date(2026, 6, 20))] == ["worked", "came down", "didn't", "can't tell", "waiting"]

# ---- A pattern in one person's work (HH-666), and everything held about them (HH-690)

def sign_late(a, who, upto, n=4):
    """Signs this nurse's last n notes two days after each visit, the way a busy week does."""
    with db.as_person(a, FAITH) as c:
        l = c.execute("select v.patient_id p, v.body->>'date' d, n.record_key n from record v join record n on n.source = 'documents' and n.patient_id = v.patient_id and n.body->>'visit_id' = v.record_key where v.source = 'visits' and v.body->>'staff_id' = %s and v.body->>'status' = 'done' and v.body->>'date' <= %s order by 2 desc limit %s", (who, upto, n)).fetchall(); assert len(l) == n
        for r in l: store.put(c, "documents", r["n"], dict(signed_at=(date.fromisoformat(r["d"]) + timedelta(2)).isoformat() + "T09:00"), r["p"], why="made late for this test")
    return sorted(r["d"] for r in l)
def test_HH_666_the_person_hears_first_then_their_manager_and_a_leader_never_gets_a_name(a, boss):
    ids, names = staff_names(a); at(a, datetime(2026, 6, 17, 10, 30)); have = {b["person"] for b in made(a, "own-pattern").values()}
    who = next(r for r in rows(a, "select v.body->>'staff_id' i, p.login, p.name n from record v join person p on p.person_id = v.body->>'staff_id' where v.source = 'visits' and v.body->>'date' = '2026-06-15' and v.body->>'status' = 'done' and p.role = 'RN' and p.branch = 'South' and p.active order by 1") if r["i"] not in have and r["n"] in names)
    days = sign_late(a, who["i"], "2026-06-15"); assert days[-1] == "2026-06-15"; engine.ensure(a, whole=True); (key, b), = [(k, b) for k, b in made(a, "own-pattern").items() if b["person"] == who["i"]]; assert (b["count"], b["began"], b["manager_on"], b["told"]) == (4, "2026-06-17", "2026-06-19", [])          # Wednesday the 17th, and two business days on is Friday
    nurse = Person(a, who["login"], a["staff_password"]); boss2 = as_(a, "Patient care manager", "South"); quiet = lambda p: who["n"] not in text(main_(p, "/account/work")) and "Something in your work" not in text(page(p, "/notifications"))
    s = text(main_(nurse, "/account/work")); assert "Visit notes signed later than the next day" in s and "4 in the last month" in s and "You heard first" in s and "There's no rule for this" in s and "That number is FAITH's own" in s and "Something in your work keeps coming up" in text(page(nurse, "/notifications"))
    def rows_for(p):
        with db.as_person(a, p) as c: return [r["record_key"] for r in c.execute("select record_key from worked_out where source = 'own-pattern'")]
    assert key in rows_for(who["i"]) and key not in rows_for(boss2.id) and quiet(boss2) and not rows_for(boss.id)
    assert boss2.post(f"/account/work/{key}", words="Not mine to answer").status_code == 404 and "Saved" in told(nurse, f"/account/work/{key}", words="I had nine visits a day while two of us were out", help="Time to catch up")
    at(a, datetime(2026, 6, 19, 8, 0)); assert key in rows_for(boss2.id) and not rows_for(boss.id) and key not in rows_for(as_(a, "RN", "South").id if as_(a, "RN", "South").id != who["i"] else as_(a, "PT", "South").id)
    s = text(main_(boss2, "/account/work")); assert who["n"] in s and "I had nine visits a day" in s and who["n"] in text(page(boss2, "/notifications"))
    s = text(main_(boss, "/flow/causes")); assert "South, visits" in s and who["n"] not in s and who["i"] not in s; n = made(a, "pattern-count"); assert n["South:visits"]["count"] >= 4 and set(n["South:visits"]) == {"branch", "step", "count", "at"}
def test_HH_666_a_pattern_that_could_hurt_somebody_goes_to_both_at_once_and_a_leader_has_one_too(a):
    ag = Fake(all=lambda s: [Fakes(x) for x in ({"_k": "B1", "role": "Patient care manager", "branch": "North"}, {"_k": "N1", "role": "RN", "branch": "North"}, {"_k": "AD", "role": "Administrator", "branch": "All"}, {"_k": "FO", "role": "Founder", "branch": "All"}, {"_k": "BM", "role": "Branch manager", "branch": "North"})])
    who = {x.key: x for x in ag.all("staff")}; assert stuck.above(ag, who["N1"]) == ["B1"] and stuck.above(ag, who["B1"]) == ["BM"] and stuck.above(ag, who["BM"]) == ["AD"] and stuck.above(ag, who["AD"]) == ["FO"]
    assert stuck.HARM == {"urgent"} and stuck.SHARP == 2 and stuck.TIMES == 4
class Fakes(dict):
    @property
    def key(self): return self["_k"]
def test_HH_690_what_faith_holds_about_a_clinician_matches_the_database_and_a_private_case_never_shows(a):
    at(a, NOON); p = as_(a, "RN", "North"); like = (f'%"{p.id}"%', f"%{p.name}%"); private = ("complaints", "incidents", "case")
    def held():
        with db.as_person(a, p.id) as c: return Counter((r["place"], r["source"], r["key"]) for r in c.execute("select place, source, key from my_file()"))
    got = held(); assert max(got.values()) == 1
    def named(x): return like[0][1:-1] in x["b"] or p.name in x["b"] or x["k"] == p.id or x["k"].startswith(p.id + ":")
    with db.as_person(a, FAITH) as c: raw_ = {("record" if t_ == "record" else "worked out", r["s"], r["k"]) for t_ in ("record", "worked_out") for r in c.execute(f"select source s, record_key k, body::text b from {t_}") if named(r)}          # FAITH's own sign-in sees everything the clock allows, and Python does the looking
    left, extra = raw_ - set(got), set(got) - raw_; assert len(got) > 100
    for x in left: assert x[1] in private or x[0] == "worked out" or rows(a, "select private_case(%s, %s) y", x[1], x[2])[0]["y"], x          # nothing is left out except a private case and what was worked out from one
    for x in left:
        if x[0] == "worked out" and x[1] not in private: assert '"complaint' in rows(a, "select body::text b from worked_out where source = %s and record_key = %s", x[1], x[2])[0]["b"], x
    old = {x for x in extra if not rows(a, "select 1 from part where source = %s and record_key = %s and (body::text like %s or body::text like %s)", x[1], x[2], *like)}; assert not old, sorted(old)[:4]          # a record that named them once and was corrected still shows
    page_ = text(main_(p, "/account/work")); assert f"{sum(got.values()):,} in all" in page_ and "it never shows here, whoever it names" in page_
    pid = rows(a, "select patient_id i from care_team where staff_id = %s limit 1", p.id)[0]["i"]
    with db.as_person(a, FAITH) as c:
        store.put(c, "complaints", "COM-TEST", dict(case_id="COM-TEST", patient_id=pid, branch="North", date="2026-06-16", what=f"{p.name} was rough with me Zebrarough", staff_id=p.id, owner="Compliance lead", opened="2026-06-16"), pid, "North", why="a made-up complaint for this test"); store.put(c, "incidents", "INC-TEST", dict(incident_id="INC-TEST", patient_id=pid, branch="North", date="2026-06-16", what="Zebrafall", staff_id=p.id), pid, "North", why="a made-up incident for this test")
    engine.ensure(a, whole=True); now = held(); new = set(now) - set(got); assert not {x for x in new if x[0] == "record"} and not any(x[2] in ("COM-TEST", "INC-TEST") for x in now), new
    s = text(main_(p, "/account/work")); assert "Zebra" not in s and f"{sum(got.values()):,} in all" in s          # the count doesn't move either, because a number that goes up by one says it all
    other = as_(a, "PT", "North"); assert "it never shows here, whoever it names" in text(main_(other, "/account/work"))

# ---- What isn't there never looks like it's fine

def test_a_branch_with_no_schedule_is_left_out_and_said_so(a, boss):
    at(a, NOON); gone = [r["i"] for r in rows(a, "select part_id i from part where source = 'visits' and record_key in (select record_key from part where source = 'visits' and branch = 'East' and body->>'date' >= '2026-06-16')")]; assert len(gone) > 20; before = made(a, "measure")
    try:
        rows(a, "insert into set_aside (part_id, visit, at, person_id) select unnest(%s::bigint[]), 'the schedule never came', now()::timestamp, 'FAITH-ENGINE' on conflict do nothing", gone); rows(a, "update worked_state set version = 'none'"); engine.ensure(a, whole=True); s = text(main_(boss, "/leadership/overview")); assert "East isn't in the totals" in s and "Missing hours aren't covered hours" in s and "Not in" in s
        now = made(a, "measure"); of = sum(b["of"] for k, b in now.items() if k.startswith("M02.02:") and not k.endswith("East")); assert re.search(rf"\d+ / {of}\b", s), of
        s = text(main_(boss, "/leadership/overview?branch=East")); assert "Can't tell" in s
    finally: rows(a, "delete from set_aside where part_id = any(%s)", gone); engine._kept.clear(); rows(a, "update worked_state set version = 'none'"); engine.ensure(a, whole=True)
    assert {k: b["of"] for k, b in made(a, "measure").items()} == {k: b["of"] for k, b in before.items()}
def test_one_count_that_breaks_never_takes_the_others_with_it(a, boss, monkeypatch):
    at(a, NOON); had = set(made(a, "stuck")); broken = [(k, f) if k != "pattern" else (k, lambda ag, made: (_ for _ in ()).throw(ValueError("made to break"))) for k, f in engine.AGENCY]; monkeypatch.setattr(engine, "AGENCY", broken); rows(a, "update worked_state set version = 'none'")
    engine.ensure(a, whole=True); assert set(made(a, "stuck")) == had and len(made(a, "measure")) >= 100 and any("pattern" in k for k in made(a, "not-worked-out")); assert boss.get("/leadership/overview").status_code == 200 and boss.get("/flow/causes").status_code == 200
    dead = [(k, f) if k != "measure" else (k, lambda ag, made: (_ for _ in ()).throw(ValueError("made to break"))) for k, f in broken]; monkeypatch.setattr(engine, "AGENCY", dead); rows(a, "update worked_state set version = 'none'"); engine.ensure(a, whole=True)
    s = text(main_(boss, "/leadership/overview")); assert "The counts didn't run" in s and "On service" not in s          # no numbers is never a nought
    monkeypatch.undo(); rows(a, "update worked_state set version = 'none'"); engine.ensure(a, whole=True); assert made(a, "pattern")
def test_a_driver_license_is_not_a_license_to_practice(a):
    c = lambda who, what, ends: dict(staff_id=who, credential=what, expires=ends); l = [c("A", "Registered nurse license", "2026-12-01"), c("A", "Driver license", "2026-05-01"), c("B", "Registered nurse license", "2026-05-01"), c("B", "Driver license", "2027-05-01"), c("C", "Aide registry", "2026-06-15")]
    r = measures.Roster(Fake(ag=Fake(all=lambda s: l if s == "credentials" else [dict(**{"staff_id": "D", "from": "2026-06-16", "to": "2026-06-16"})]))); v = lambda who, s="scheduled": dict(staff_id=who, status=s)
    on = date(2026, 6, 16); assert r.why(v("A"), on) == "Covered" and "ran out May 1" in r.why(v("B"), on) and "ran out Jun 15" in r.why(v("C"), on) and "off that day" in r.why(v("D"), on) and r.why(v(None), on) == "Nobody is on it" and r.why(v("B", "done"), on) == "Made"


def test_monthly_rates_show_small_changes_without_rounding_away_misses():
    from faith.areas.measures import monthly_rate
    assert monthly_rate(22, 880) == "2.5%"
    assert monthly_rate(27, 990) == "2.7%"
    assert monthly_rate(1, 10000) == "Under 0.1%"
    assert monthly_rate(9999, 10000) == "Over 99.9%"
    assert monthly_rate(2, 3) == "Too few"
    assert monthly_rate(0, 0) == "No records"
