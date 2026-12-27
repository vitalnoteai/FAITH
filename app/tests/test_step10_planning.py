"""The measure library, a person's own page of measures, ideas for measures, staffing what-ifs, workload, the cash forecast,
what seemed to help, and one day against two choices (HH-664 to HH-666, HH-690, HH-724). Counted a second way from the raw records.
# last: what-ifs, ideas and checks are written down, and FAITH never takes a record back"""
import csv, itertools, json, os, re, sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from statistics import mean, median, median_low
import pytest
sys.path.insert(0, os.path.dirname(__file__))
from conftest import Person
from faith import access, cover, db, engine, schema, store
from faith.areas import library, planning
from faith.engine.measures import LIVE
from faith.engine.teams import JOB, OF, TEAMS
from test_step9_growth import DATA, as_, at, every, main_, page, raw, rows, text, told
NOW, LATER = datetime(2026, 6, 16, 10, 30), datetime(2026, 8, 3, 12, 0); BRANCHES = ("North", "South", "East", "West"); D = date.fromisoformat; monday = lambda x: x - timedelta(x.weekday())
PAGES = ["/measures", "/measures?show=proposed", "/measures/layouts", "/measures/candidates", "/leadership/workload", "/leadership/workload?by=team", "/leadership/workload?show=weeks", "/leadership/workload/visits?what=missed", "/leadership/scenarios", "/leadership/scenarios?show=weeks", "/intelligence/discoveries", "/intelligence/discoveries/patients?look=whole:home", "/intelligence/scenarios", "/intelligence/scenarios?show=all"]

@pytest.fixture(scope="module", autouse=True)
def june(a):
    top = rows(a, "select max(batch_id) b from batch")[0]["b"]; was = rows(a, "select now_at from agency_clock")[0]["now_at"]; kept = rows(a, "select person_id, body from preference"); at(a, NOW); yield
    rows(a, "delete from preference"); [rows(a, "insert into preference(person_id, body) values (%s, %s)", r["person_id"], json.dumps(r["body"])) for r in kept]
    rows(a, "update agency_clock set now_at = %s", was); rows(a, "delete from part where batch_id > %s", top); rows(a, "update worked_state set version = 'none'")
@pytest.fixture(scope="module")
def boss(a): return as_(a, "Administrator")
@pytest.fixture(scope="module")
def nurse_boss(a): return as_(a, "Director of nursing")
@pytest.fixture(scope="module")
def money(a): return as_(a, "Finance lead")
def sheet(name): return list(csv.DictReader(open(f"{DATA}/agency/{name}.csv", encoding="utf-8")))
_staff = {}
def STAFF(): return _staff or _staff.update({s["staff_id"]: s for s in sheet("staff")}) or _staff
def sees(a, sql, *v):
    """The records as the Administrator sees them now. The owner's own connection would show days that haven't come yet."""
    who = rows(a, "select person_id from person where role = 'Administrator' order by person_id limit 1")[0]["person_id"]
    with db.as_person(a, who) as c: return c.execute(sql, v).fetchall()
def saved(a, kind): return [r["b"] | {"key": r["k"]} for r in rows(a, "select record_key k, merged(body order by known_at, part_id) b from part where source = %s group by record_key order by min(part_id)", kind)]
def booked(a): return rows(a, "select md5(string_agg(record_key || body::text, '|' order by record_key)) h, count(*) n from record where source in ('visits', 'staff-ask', 'family-ask', 'phone-line', 'messages')")[0]
def dollars(x): x = x.replace(",", ""); return float(re.sub(r"[^\d.]", "", x)) * (-1 if "-" in x else 1) * (1e6 if "M" in x else 1000 if "k" in x else 1)
def tables(t): return {text(m[1]).strip(): m[2] for m in re.finditer(r"<h3[^>]*>(.*?)</h3>(.*?)(?=<h3|$)", t, re.S)}
def cells(part): return [[text(x).strip() for x in re.findall(r"<td.*?</td>", tr, re.S)] for tr in part.split("<tr")[1:] if "<td" in tr]
def counts(a): return {r["k"]: r["b"] for r in rows(a, "select record_key k, body b from worked_out where source = 'measure'")}

# ---- The library (HH-664, HH-665)

def test_the_small_file_says_what_the_design_proposed():
    l = json.load(open(os.path.join(schema.ROOT, "docs/design/faith/1.3/desktop/measures.json"), encoding="utf-8")); l = l if isinstance(l, list) else l.get("measures") or l.get("records"); mine = {r["id"]: r for r in library.proposed()}
    assert len(l) == len(mine) == 581 and {str(x["id"]) for x in l} == set(mine) and len(library.roles()) == 12
def test_the_library_shows_every_measure_FAITH_counts_with_the_same_number_everywhere(a, boss):
    t = main_(boss, "/measures"); n = counts(a); shown = set(re.findall(r'data-live="([^"]+)"', t)); assert shown == set(LIVE), shown ^ set(LIVE)
    for m in LIVE:
        tr = next(x for x in t.split("<tr")[1:] if f'data-live="{m}"' in x); v = [b for k, b in n.items() if k.startswith(m + ":")]; hits, of = sum(x["hits"] for x in v), sum(x["of"] for x in v); s = text(tr)
        assert LIVE[m]["name"] in s and f"{hits:,}" in s and (LIVE[m]["way"] != "gauge" or f"{hits:,} of {of:,}" in s), (m, s); assert f"/measures/{m}" in tr, m
    one = main_(boss, "/measures?branch=West"); tr = next(x for x in one.split("<tr")[1:] if 'data-live="M02.04"' in x); assert f"{n['M02.04:West']['hits']:,} of {n['M02.04:West']['of']:,}" in text(tr)
def test_a_measures_list_adds_up_to_its_number(a, boss):
    n = counts(a)
    for m in ("M02.02", "M25.01", "M04.02"):
        for b in BRANCHES: r = rows(a, "select body b from worked_out where source = 'measure-rows' and record_key = %s", f"{m}:{b}")[0]["b"]["rows"]; assert sum(bool(x[1]) for x in r) == n[f"{m}:{b}"]["hits"] and (LIVE[m]["way"] != "gauge" or len(r) == n[f"{m}:{b}"]["of"]), (m, b)
def test_a_proposed_measure_says_it_isnt_counted_and_what_it_would_need(boss):
    seen_, page_ = {}, 1
    while True:
        t = main_(boss, f"/measures?show=proposed&page={page_}"); l = [x for x in t.split("<tr")[1:] if "data-proposed=" in x]
        for tr in l: i = re.search(r'data-proposed="([^"]+)"', tr)[1]; assert i not in seen_; seen_[i] = text(tr)
        if len(l) < library.PAGE: break
        page_ += 1
    left = {r["id"]: r for r in library.proposed() if r["id"] not in LIVE}; assert set(seen_) == set(left) and len(left) == 581 - len({r["id"] for r in library.proposed()} & set(LIVE))
    for i, s in seen_.items(): assert "Not counted" in s and not re.search(r"\d+ of \d+|\d+%", s.replace(text(left[i]["counts"]), "").replace(text(left[i]["among"]), "").replace(text(left[i]["name"]), "")), (i, s)
    i = next(iter(left)); t = text(main_(boss, f"/measures?show=proposed&pick={i}")); assert "Not counted here yet" in t and left[i]["needs"].rstrip(".")[1:] in t
def test_the_library_can_be_searched_and_read_by_job(boss):
    for role, ids in library.roles().items():
        from urllib.parse import quote
        t = main_(boss, f"/measures?show={quote(role)}"); got = set(re.findall(r'data-(?:live|proposed)="([^"]+)"', t)); assert got == set(ids), (role, got ^ set(ids))
    t = main_(boss, "/measures?show=all&q=M02.02"); assert re.findall(r'data-(?:live|proposed)="([^"]+)"', t) == ["M02.02"]
    t = main_(boss, "/measures?show=all&q=zzqx"); assert not re.findall(r'data-(?:live|proposed)="', t)

# ---- A person's own page

def pins(p): return re.findall(r'data-pin="([^"]+)"', main_(p, "/measures/layouts"))
def its(a, p):
    with db.connect(a, "owner") as c: return library.pinned(c, dict(person_id=p.id, role=rows(a, "select role from person where person_id = %s", p.id)[0]["role"]))
def test_every_job_starts_with_measures_that_are_really_counted():
    for role, l in library.START.items(): assert l and set(l) <= set(LIVE) and not set(l) & set(library.LOCKED), role
def test_a_person_adds_moves_and_takes_off_measures_and_only_their_page_changes(a, boss, nurse_boss):
    start = library.start("Administrator"); other = its(a, nurse_boss); assert pins(boss) == start and its(a, boss) == [*library.LOCKED, *start]; new = next(m for m in LIVE if m not in its(a, boss))
    assert "is on your page" in told(boss, "/measures/layouts/add", id=new); assert pins(boss) == start + [new] == its(a, boss)[2:]
    told(boss, "/measures/layouts/up", id=new); assert pins(boss) == start[:-1] + [new, start[-1]]; told(boss, "/measures/layouts/down", id=start[0]); assert pins(boss)[:2] == [start[1], start[0]]
    told(boss, "/measures/layouts/off", id=start[1]); assert start[1] not in pins(boss) and its(a, nurse_boss) == other
    assert "already on" in told(boss, "/measures/layouts/add", id=new) and "counts now" in told(boss, "/measures/layouts/add", id="M99.99"); before = its(a, boss); told(boss, "/measures/layouts/up", id=before[2]); assert its(a, boss) == before
    told(boss, "/measures/layouts/reset"); assert its(a, boss) == [*library.LOCKED, *start] and rows(a, "select body ? 'pins' p from preference where person_id = %s", boss.id)[0]["p"] is False
def test_the_two_safety_measures_always_stay(a, boss):
    for m in library.LOCKED: assert "stays on every page" in told(boss, "/measures/layouts/off", id=m); told(boss, "/measures/layouts/down", id=m); assert its(a, boss)[:2] == list(library.LOCKED)
    while pins(boss): told(boss, "/measures/layouts/off", id=pins(boss)[0])
    assert its(a, boss) == list(library.LOCKED) and all(text(LIVE[m]["name"]) in text(main_(boss, "/measures/layouts")) for m in library.LOCKED); told(boss, "/measures/layouts/reset")
def test_a_bad_saved_page_still_shows_the_safety_measures(a, boss):
    rows(a, "insert into preference(person_id, body) values (%s, %s) on conflict (person_id) do update set body = excluded.body", boss.id, json.dumps({"pins": ["M99.99", "M02.02", "M02.04", "M02.04"]})); assert its(a, boss) == ["M02.02", "M25.01", "M02.04"]; told(boss, "/measures/layouts/reset")
def test_saving_a_profile_keeps_the_page_and_the_page_keeps_the_profile(a, boss):
    new = next(m for m in LIVE if m not in its(a, boss)); told(boss, "/measures/layouts/add", id=new); u = next(u for u in ("/profile", "/account", "/account/preferences", "/me") if boss.get(u).status_code == 200); f = page(boss, u); action = next(x for x in re.findall(r'<form[^>]*action="([^"]+)"', f) if "pref" in x or "profile" in x or "account" in x)
    form = {m[1]: m[2] for m in re.finditer(r'<input[^>]*name="([^"]+)"[^>]*value="([^"]*)"[^>]*checked', f)}; r = boss.post(action, **form); assert r.status_code in (200, 302, 303); assert new in its(a, boss)
    body = rows(a, "select body b from preference where person_id = %s", boss.id)[0]["b"]; assert set(body) > {"pins"}; told(boss, "/measures/layouts/up", id=new); after = rows(a, "select body b from preference where person_id = %s", boss.id)[0]["b"]; assert {k: v for k, v in after.items() if k != "pins"} == {k: v for k, v in body.items() if k != "pins"} and after["pins"] != body["pins"]
    told(boss, "/measures/layouts/reset"); after = rows(a, "select body b from preference where person_id = %s", boss.id)[0]["b"]; assert after == {k: v for k, v in body.items() if k != "pins"}

# ---- An idea for a measure

IDEA = dict(name="Visits moved by the patient", counts="Visits a patient asked to move", among="Every visit made", out="Visits FAITH moved", why="A scheduler would call sooner when moves pile up", who="Schedulers", cost="Ten seconds for each call", near="M02.04")
def test_an_idea_stays_an_idea_until_somebody_else_reviews_it(a, boss, nurse_boss):
    assert "still empty" in told(boss, "/measures/candidates/new", **dict(IDEA, why="")); assert "Saved as an idea" in told(boss, "/measures/candidates/new", **IDEA); x = saved(a, "measure-idea")[-1]; u = f"/measures/candidates?idea={x['key']}"
    assert x["state"] == "proposed" and x["by"] == boss.id and {k: x[k] for k in IDEA} == IDEA
    assert "somebody else has to review it" in told(boss, f"/measures/candidates/{x['key']}/review", state="worth building", why="I like it"); assert saved(a, "measure-idea")[-1]["state"] == "proposed"
    assert "Only the person who wrote it" in told(nurse_boss, f"/measures/candidates/{x['key']}/change", **dict(IDEA, name="Mine now")); t = text(main_(boss, u)); assert "Waiting for a review" in t and "This isn't a number" in t and "Nobody has reviewed it" in t
    assert "Pick what you think" in told(nurse_boss, f"/measures/candidates/{x['key']}/review", state="great", why="Yes"); told(nurse_boss, f"/measures/candidates/{x['key']}/review", state="needs a change", why="Say whose call counts")
    t = text(main_(boss, u)); assert "Needs a change" in t and "Say whose call counts" in t; told(boss, f"/measures/candidates/{x['key']}/change", **dict(IDEA, counts="Visits a patient or family asked to move")); y = saved(a, "measure-idea")[-1]; assert y["state"] == "proposed" and y["review"] is None and "or family" in y["counts"]
    told(nurse_boss, f"/measures/candidates/{x['key']}/review", state="worth building", why="Clear now"); assert "already reviewed" in told(nurse_boss, f"/measures/candidates/{x['key']}/review", state="not now", why="Changed my mind"); assert "been decided" in told(boss, f"/measures/candidates/{x['key']}/change", **IDEA)
    assert IDEA["name"] not in text(main_(boss, "/measures?show=all&q=moved")) and not any(IDEA["name"] in str(b) for b in counts(a).values()), "a good review never turns an idea into a number"
def test_an_idea_only_has_real_numbers_beside_it_when_FAITH_counts_one(a, boss):
    n = counts(a); x = next(y for y in saved(a, "measure-idea") if y["name"] == IDEA["name"]); t = tables(main_(boss, f"/measures/candidates?idea={x['key']}")); part = t["The closest thing FAITH counts"]
    for b in BRANCHES: assert [b, f"{n['M02.04:' + b]['hits']:,} of {n['M02.04:' + b]['of']:,}"] == next(c for c in cells(part) if c[0] == b)[:2]
    told(boss, "/measures/candidates/new", **dict(IDEA, name="Something nobody counts", near="")); y = saved(a, "measure-idea")[-1]; t = tables(main_(boss, f"/measures/candidates?idea={y['key']}")); part = t["Nothing to compare it with"]; assert "would be made up" in text(part) and not re.search(r"\d+ of \d+", text(part))

# ---- Workload and quality (HH-666, HH-690)

def close(got, want, by): return abs(got - want) <= by
def by_hand(weeks):
    """Visits, missed visits, hours and miles for each branch and kind of work, from the visit list and the payroll weeks."""
    first, last = min(weeks), max(weeks) + timedelta(6); out = defaultdict(lambda: defaultdict(float)); staff = STAFF(); home = {p["patient_id"]: p["branch"] for p in every("patients")}
    for v in every("visits"):
        if v["discipline"] in OF and first <= D(v["date"]) <= last:
            x = out[(home[v["patient_id"]], OF[v["discipline"]])]
            if v["status"] == "done": x["visits"] += 1; x["hours"] += (datetime.fromisoformat(v["end"]) - datetime.fromisoformat(v["start"])).total_seconds() / 3600; x["miles"] += v["miles"] or 0
            elif v["status"] == "missed": x["missed"] += 1
    for r in raw("payroll-weeks"):
        s = staff[r["staff_id"]]
        if s["role"] in JOB and D(r["week_of"]) in weeks: out[(s["branch"], JOB[s["role"]])]["other"] += r["paid_hours"] - r["visit_hours"]
    return out
def test_workload_matches_a_hand_count_by_branch_and_by_kind_of_work(a, boss):
    weeks = {D("2026-06-08") - timedelta(7 * i) for i in range(4)}; H = by_hand(weeks); add = lambda f, what: sum(x[what] for k, x in H.items() if f(k)); num = lambda s: float(re.match(r"[\d,.]+", s)[0].replace(",", ""))
    for u, keys, place in (("/leadership/workload", [(b, b) for b in BRANCHES], 0), ("/leadership/workload?by=team", [(t, n) for t, (n, _) in TEAMS.items()], 1)):
        t = main_(boss, u)
        for key, name in keys:
            tr = next(x for x in t.split("<tr")[1:] if f'data-row="{key}"' in x); c = cells("<tr" + tr)[0]; f = lambda k: k[place] == key
            assert c[0] == name and num(c[1]) == add(f, "visits") and num(c[6]) == add(f, "missed") and close(num(c[2]), add(f, "hours"), 2) and close(num(c[4]), add(f, "miles"), 2), (key, c)
            assert c[3] == "Too few people" or close(num(c[3]), add(f, "other"), 3), (key, c, add(f, "other"))
def test_every_workload_count_opens_to_a_list_that_adds_up(boss):
    looked = 0
    for u in ("/leadership/workload", "/leadership/workload?by=team", "/leadership/workload?weeks=12"):
        t = main_(boss, u)
        for href, n in re.findall(r'href="(/leadership/workload/visits[^"]*)"[^>]*data-count="(\d+)"', t): s = main_(boss, href.replace("&amp;", "&")); assert re.search(r'data-total="(\d+)"', s)[1] == n, href; looked += 1; rows_ = len(cells(s)); assert rows_ == min(int(n), planning.PAGE) or (n == "0" and rows_ == 1), (href, n, rows_)
    assert looked == 36
def test_a_small_team_keeps_its_paid_hours_to_itself(a, boss):
    small = {(b, t) for b in BRANCHES for t in TEAMS if len({r["staff_id"] for r in raw("payroll-weeks") for s in [STAFF()[r["staff_id"]]] if s["branch"] == b and JOB.get(s["role"]) == t and r["week_of"] <= "2026-06-08"}) < 3}; l = [r["b"] for r in rows(a, "select body b from worked_out where source = 'team-week'")]
    assert l and all((x["paid_hours"] is None) == (((x["branch"], x["team"]) in small) or not x["closed"]) for x in l) and not any("cents" in k or "staff" in k or "name" in k for x in l for k in x)
def test_a_team_of_two_never_shows_what_either_was_paid_for():
    from types import SimpleNamespace as N
    from faith.engine import teams
    class S(dict): key = None
    def one(i, role): x = S(branch="West", role=role); x.key = i; return x
    staff = [one("a", "RN"), one("b", "LPN"), one("c", "RN"), one("d", "PT"), one("e", "PTA")]; pay = [dict(staff_id=x.key, week_of="2026-06-01", paid_hours=10.0, visit_hours=6.0, miles=5.0) for x in staff]
    visits = [dict(status="done", start="2026-06-02T09:00", end="2026-06-02T10:00", discipline=x, date="2026-06-02", miles=4) for x in ("SN", "PT")]; ag = N(all=lambda kind: {"staff": staff, "payroll-weeks": pay}[kind], patients={"p": N(branch="West", all=lambda kind: visits)})
    out = {r[3]["team"]: r[3] for r in teams.weeks(ag, None)}; assert out["nursing"]["people"] == 3 and out["nursing"]["paid_hours"] == 30 and out["physical"]["people"] == 2 and out["physical"]["visits"] == 1 and out["physical"]["paid_hours"] is None and out["physical"]["paid_visit_hours"] is None and out["physical"]["paid_miles"] is None
def test_nothing_about_a_branch_is_called_out_unless_luck_wouldnt_explain_it(a, boss):
    from faith.engine.partners import luck, real
    t = main_(boss, "/leadership/workload"); got = {b: (int(re.search(r'what=late[^"]*"[^>]*data-count="(\d+)"', tr)[1]), int(re.search(r'what=missed[^"]*"[^>]*data-count="(\d+)"', tr)[1]), int(re.search(r'what=visits[^"]*"[^>]*data-count="(\d+)"', tr)[1]), "Stands out" in tr) for b in BRANCHES for tr in [next(x for x in t.split("<tr")[1:] if f'data-row="{b}"' in x)]}
    all_m, all_v = sum(x[1] for x in got.values()), sum(x[1] + x[2] for x in got.values()); chance = {b: luck(x[1], [(x[1] + x[2], all_m, all_v)]) for b, x in got.items()}; assert not real(chance) and not any(x[3] for x in got.values()) and "Nothing here stands out" in text(t) and "none of them is ranked" in text(t)

# ---- Staffing what-ifs

def test_a_staffing_what_if_adds_up_from_the_schedule_and_the_payroll_weeks(a, boss):
    week = "2026-06-15"; end = "2026-06-21"; home = {p["patient_id"]: p["branch"] for p in every("patients")}
    lengths = {b: defaultdict(list) for b in BRANCHES}; [lengths[home[v["patient_id"]]][v["visit_type"]].append((datetime.fromisoformat(v["end"]) - datetime.fromisoformat(v["start"])).total_seconds() / 60) for v in every("visits") if v["status"] == "done" and "2026-04-17" < v["start"] and v["end"] <= NOW.isoformat()]
    for b, team in (("North", "aides"), ("West", "nursing"), ("West", "aides")):
        took = {t: (int(median_low(l)),) for t, l in lengths[b].items()}          # the middle one of this branch's last 60 days
        t = main_(boss, f"/leadership/scenarios?branch={b}&team={team}&add=20&share=5&extra=0"); T = tables(t); s = text(t); H = defaultdict(float)
        for v in every("visits"):
            w = monday(D(v["date"])).isoformat()
            if home[v["patient_id"]] == b and OF.get(v["discipline"]) == team and v["status"] == "done" and "2026-05-18" <= w <= "2026-06-08": H[w] += (datetime.fromisoformat(v["end"]) - datetime.fromisoformat(v["start"])).total_seconds() / 3600
        assert len(H) == 4; row = next(c for c in cells(T["Every team in " + b + ", Jun 15 to Jun 21"]) if c[0] == TEAMS[team][0]); need, have = float(row[1][:-2].replace(",", "")), float(row[2][:-2].replace(",", "")); off = re.search(r"Weekdays off on the calendar (\d+)", s)[1]
        assert team != "aides" or b != "West" or int(off) > 0, "this one is here because somebody is off"
        people = len({r["staff_id"] for r in raw("payroll-weeks") if STAFF()[r["staff_id"]]["branch"] == b and JOB.get(STAFF()[r["staff_id"]]["role"]) == team and r["week_of"] <= "2026-06-08"}); assert close(have, mean(H.values()) * (1 - int(off) / people / 5), .2), (b, team, have, mean(H.values()), off, people)
        mine = [v for v in sees(a, "select body b from record where source = 'visits' and branch = %s and body->>'date' between %s and %s and body->>'status' in ('scheduled','done','missed')", b, week, end) if OF.get(v["b"]["discipline"]) == team]; n = int(re.search(r'show=visits[^"]*"[^>]*data-count="(\d+)"', t)[1]); assert n == len(mine)
        waits = [r["b"] for r in rows(a, "select body b from worked_out where source = 'visit-gap' and branch = %s and body->>'kind' = 'no day yet'", b) if OF.get(r["b"]["discipline"]) == team and (r["b"]["week"] or [""])[0] <= end and (r["b"]["week"] or ["", ""])[1] >= week]; assert int(re.search(r'show=waits[^"]*"[^>]*data-count="(\d+)"', t)[1]) == sum(r["count"] for r in waits)
        assert close(need, sum(took.get(v["b"]["visit_type"], (45,))[0] for v in mine) / 60 + sum(r["count"] * took.get(r["visit_type"], (45,))[0] for r in waits) / 60, .06)
        gap = round(need - have - 10, 1); assert (f"Still short {gap:.1f} h" if gap > 0 else f"Room left {-gap:.1f} h").replace(".0 h", " h") in s, (gap, s[:900])
        u = f"/leadership/scenarios?branch={b}&team={team}&show=visits"; assert len(cells(tables(main_(boss, u))[f"{n} visits on the schedule"])) == min(n, planning.PAGE)
def test_saving_a_staffing_what_if_keeps_the_numbers_and_never_touches_the_schedule(a, boss, nurse_boss):
    was = booked(a); d = dict(branch="North", team="aides", week="2026-06-15", add="16", share="5", extra="4", name="Two more aide shifts")
    assert "schedule hasn't changed" in told(boss, "/leadership/scenarios/save", **d, need="1", after="0", cost_cents="1"); x = saved(a, "scenario")[-1]; t = text(main_(boss, "/leadership/scenarios?branch=North&team=aides&add=16&share=5&extra=4"))
    assert x["kind"] == "hours" and x["usable"] == 8 and x["need"] != 1 and x["cost_cents"] > 1000 and f"{x['after']:g} h" in t and round(x["want"] - x["have"] - 8, 1) == x["after"] - x["room"] and "Two more aide shifts" in t and "isn't closed yet" in t
    told(nurse_boss, "/leadership/scenarios/save", **dict(d, name="The same without money")); y = saved(a, "scenario")[-1]; assert y["cost_cents"] is None and y["after"] == x["after"]
    assert "$" not in text(main_(nurse_boss, "/leadership/scenarios?branch=North&team=aides")), "money only shows to jobs that see money"; assert "$" in t
    assert "Give it a name" in told(boss, "/leadership/scenarios/save", **dict(d, name="")) and "between 0 and 200" in told(boss, "/leadership/scenarios/save", **dict(d, add="900")) and "Pick a branch" in told(boss, "/leadership/scenarios/save", **dict(d, week="2026-06-16")); assert booked(a) == was and len([z for z in saved(a, "scenario") if z["kind"] == "hours"]) == 2
def test_two_people_who_see_the_same_branch_see_the_same_numbers(a, boss):
    two = as_(a, "Branch manager", "North"); plain = lambda p, u, h: cells(tables(main_(p, u))[h])
    for u, h in (("/leadership/scenarios?branch=North", "Every team in North, Jun 15 to Jun 21"), ("/intelligence/scenarios?branch=North", "What changes, today"), ("/intelligence/scenarios?branch=North&show=all", "Every visit due")): assert plain(boss, u, h) == plain(two, u, h) and plain(two, u, h), u
    x, y = ({c[0]: c[1:3] for c in cells(tables(main_(p, "/leadership/workload" + q))["North, by kind of work"])} for p, q in ((boss, "?pick=North"), (two, ""))); assert {k: re.match(r"[\d,]+", v[0])[0] for k, v in x.items()} == {k: re.match(r"[\d,]+", v[0])[0] for k, v in y.items()} and len(x) == 4
def test_the_staffing_sum_is_plain_arithmetic(a, boss):
    t = main_(boss, "/leadership/scenarios?branch=South&team=nursing&add=0"); u = main_(boss, "/leadership/scenarios?branch=South&team=nursing&add=0&extra=10"); need = lambda x: float(re.search(r"The visits need ([\d,.]+) h", text(x))[1].replace(",", "")); assert need(u) > need(t); bad = main_(boss, "/leadership/scenarios?add=abc&share=99&week=2020-01-06&team=zz&branch=Nowhere"); assert "What if" in bad

# ---- The cash forecast

def money_by_hand(asof):
    """What's still owed on claims sent by that day, from the claim, payment and denial lists. At 10:30 in the morning the last day known is yesterday."""
    paid = defaultdict(list); [paid[r["claim_id"]].append((D(r["paid"]), r["paid_cents"])) for r in raw("remittances") if D(r["paid"]) <= asof]; no = {r["claim_id"] for r in raw("denials") if r["denied"] and D(r["denied"]) <= asof}; c = [x for x in raw("claims") if x["sent"] and D(x["sent"]) <= asof]
    days, due, got = defaultdict(list), Counter(), Counter()
    for x in c:
        p = sorted(paid[x["claim_id"]])
        if p: days[x["payer_id"]].append((p[0][0] - D(x["sent"])).days)
        if p or x["claim_id"] in no: due[x["payer_id"]] += x["expected_cents"]; got[x["payer_id"]] += sum(v for _, v in p)
    return [x for x in c if not paid[x["claim_id"]] and x["claim_id"] not in no], {p: sorted(l) for p, l in days.items()}, {p: min(1, got[p] / due[p]) for p in due}
def test_money_in_is_every_claim_sent_and_not_paid_on_its_payers_own_days(boss):
    owed, days, share = money_by_hand(NOW.date() - timedelta(1)); t = main_(boss, "/leadership/forecast"); s = text(t); assert f"Claims sent and not paid {len(owed)} claims" in s; want = Counter()
    for x in owed: sent = D(x["sent"]); on = max(NOW.date() + timedelta(1), sent + timedelta(median_low([y for y in days[x["payer_id"]] if y > (NOW.date() - sent).days]))); on += timedelta({5: 2, 6: 1}.get(on.weekday(), 0)); want[monday(on)] += x["expected_cents"] * share[x["payer_id"]] / 100
    c = cells(tables(t)["Where cash stands at the end of each week"])[:6]; got = [dollars(x[1]) for x in c]; assert all(close(g, want[date(2026, 6, 15) + timedelta(7 * i)], 1) for i, g in enumerate(got)), (got, want); assert [x[0] for x in c][0] == "Jun 17 to Jun 21" and c[-1][0] == "Jul 20 to Jul 26"
    n = 0
    for i, x in enumerate(c):
        k = 1; tot = 0
        while True:
            w = tables(main_(boss, f"/leadership/forecast?show=week{i}&page={k}"))[f"{x[0]}, claim by claim"]; l = [y for y in cells(w) if y[0].startswith("MU-")]; tot += sum(dollars(y[4]) for y in l); n += len(l); k += 1
            if len(l) < planning.PAGE: break
        assert close(tot, dollars(x[1]), 40), (x, tot)
    assert n == len(owed)
def test_money_out_comes_from_the_ledger_and_the_payroll_weeks_and_nothing_is_counted_twice(boss):
    led = [r for r in raw("ledger") if "2026-03" <= r["month"] <= "2026-05" and r["amount_cents"] < 0 and not r["account"].startswith("Field pay")]; day = -sum(r["amount_cents"] for r in led) / 92; pay = [r for r in raw("payroll-weeks") if "2026-05-18" <= r["week_of"] <= "2026-06-08"]; day += sum(r["pay_cents"] + r["mileage_cents"] for r in pay) / 28
    t = main_(boss, "/leadership/forecast"); c = cells(tables(t)["Where cash stands at the end of each week"])[:6]; assert close(dollars(c[0][3]), day * 5 / 100, 1) and all(close(dollars(x[3]), day * 7 / 100, 1) for x in c[1:]); at_ = 0
    for x in c: at_ += dollars(x[1]) + dollars(x[2]) - dollars(x[3]); assert close(dollars(x[4]), at_, 6), x
    l = cells(tables(main_(boss, "/leadership/forecast?show=out"))["Where the money out comes from"]); ledger_ = [x for x in l if len(x) == 5]; pay_ = next(x for x in l if x[0] == "An average week"); assert len(ledger_) == 3 and not any(x[0].startswith("Field pay") for x in ledger_) and close(sum(dollars(x[4]) for x in ledger_) + dollars(pay_[1]), day * 7 / 100, 3), l
def test_no_bank_balance_is_made_up(boss):
    t = main_(boss, "/leadership/forecast"); s = text(t); assert "Not on file" in s and "There's no bank balance in the books" in s; base = [dollars(x[4]) for x in cells(tables(t)["Where cash stands at the end of each week"])[:6]]
    u = main_(boss, "/leadership/forecast?open=250000&floor=240000"); s = text(u); up = [dollars(x[4]) for x in cells(tables(u)["Where cash stands at the end of each week"])[:6]]; assert all(close(y - x, 250000, 1) for x, y in zip(base, up)) and "no bank balance" not in s and "drops under what you want to keep" in s and "You typed this" in s
def test_the_slower_case_moves_money_and_never_loses_it(boss):
    t = main_(boss, "/leadership/forecast"); s = text(t); low = min(dollars(x[4]) for x in cells(tables(t)["Where cash stands at the end of each week"])[:6]); then = lambda x: dollars(re.search(r"Lowest point then (\S+)", text(x))[1]); assert then(t) < low and "Nothing is taken off" in s
    assert then(main_(boss, "/leadership/forecast?late=0")) == low; worse = [then(main_(boss, f"/leadership/forecast?late={n}")) for n in (3, 14, 30)]; assert worse == sorted(worse, reverse=True) and worse[0] > worse[-1]
    one = then(main_(boss, "/leadership/forecast?payer=PAY-1")); assert then(t) <= one <= low
def test_last_months_forecast_uses_only_what_was_known_then(boss):
    asof = date(2026, 5, 17); owed, days, share = money_by_hand(asof); t = main_(boss, "/leadership/forecast?pace=no"); c = cells(tables(t)["Last month's forecast, checked"]); real_ = Counter(); [real_.update({monday(D(r["date"])): r["amount_cents"] / 100}) for r in raw("bank-deposits") if D(r["date"]) <= NOW.date()]; want = Counter()
    for x in owed:
        sent = D(x["sent"]); l = [y for y in days[x["payer_id"]] if y > (asof - sent).days] if len(days[x["payer_id"]]) >= 5 else None
        if l: on = max(asof + timedelta(1), sent + timedelta(median_low(l))); on += timedelta({5: 2, 6: 1}.get(on.weekday(), 0)); want[monday(on)] += x["expected_cents"] * share[x["payer_id"]] / 100
    for i, x in enumerate(c[:4]): w = date(2026, 5, 18) + timedelta(7 * i); assert abs(dollars(x[1]) - want[w]) <= 600 and abs(dollars(x[2]) - real_[w]) <= 600, (x, want[w], real_[w])
def test_the_forecast_sums_on_a_small_case_by_hand():
    asof = date(2026, 6, 14); C = lambda i, sent, cents, paid=None, denied=None, payer="P": dict(id=i, payer=payer, sent=sent and D(sent), cents=cents, paid=[(D(paid), cents)] if paid else [], denied=denied and D(denied))
    l = [*[C(f"old{i}", "2026-05-01", 100, f"2026-05-{11 + i}") for i in range(5)], C("no", "2026-05-01", 500, None, "2026-05-20"), C("a", "2026-06-09", 1000), C("b", "2026-06-01", 1000), C("c", "2026-05-25", 1000), C("unsent", None, 9999), C("later", "2026-06-20", 7777)]; weeks = [(date(2026, 6, 15), date(2026, 6, 21)), (date(2026, 6, 22), date(2026, 6, 28))]
    F = planning.coming(l, asof, weeks, pace=False); assert F["habits"]["P"] == ([10, 11, 12, 13, 14], .5); assert [[(x["id"], t.isoformat(), v) for x, t, v in w["claims"]] for w in F["weeks"]] == [[("b", "2026-06-15", 500.0)], [("a", "2026-06-22", 500.0)]] and [x["id"] for x in F["old"]] == ["c"]
    S = planning.coming(l, asof, weeks, pace=False, slow=("P", 7)); assert [[x["id"] for x, _, _ in w["claims"]] for w in S["weeks"]] == [[], ["b"]] and S["after"] == 500; N = planning.coming(l, asof, [*weeks, (date(2026, 6, 29), date(2026, 7, 5))], pace=True); assert N["lately"]["P"] == 3000 and [round(w["new"], 2) for w in N["weeks"]] == [0, 0, round(3000 / 28 * .5 * 7, 2)]          # sent Jun 15 to 21, paid 12 days on, and the weekend days on Monday
    assert planning.workday(date(2026, 6, 20)) == planning.workday(date(2026, 6, 21)) == date(2026, 6, 22) == planning.workday(date(2026, 6, 22))
def test_a_forecast_is_saved_as_a_scenario_with_the_servers_own_numbers(a, boss, money):
    t = main_(money, "/leadership/forecast?open=250000"); c = cells(tables(t)["Where cash stands at the end of each week"])[:6]; assert "Saved" in told(money, "/leadership/forecast/save", name="Six weeks from June", open="250000", floor="100000", payer="all", late="7", pace="yes", low_cents="1"); x = saved(a, "scenario")[-1]
    assert x["kind"] == "cash" and [round(y / 100) for y in x["ends_cents"]] == [dollars(y[4]) for y in c] and x["low_cents"] == min(x["ends_cents"]) and x["opening_cents"] == 25000000 and x["slow_low_cents"] <= x["low_cents"] and "No week is over yet" in text(main_(boss, "/leadership/forecast"))

# ---- What seemed to make a difference (HH-665)

def exact(groups, x):
    """The same chance worked out by dealing every hand there is."""
    share = Counter({0: 1.0})
    for n, k, t in groups:
        one = Counter(); every_ = 0
        for hand in itertools.combinations(range(t), n): one[sum(i < k for i in hand)] += 1; every_ += 1
        new = Counter(); [new.update({p + q: v * w / every_}) for p, v in share.items() for q, w in one.items()]; share = new
    return min(1, 2 * min(sum(v for i, v in share.items() if i >= x), sum(v for i, v in share.items() if i <= x)))
def test_like_is_compared_with_like_and_the_chance_is_exact():
    P = lambda reason, start, had, good: dict(reason=reason, start=start, had=had, good=good); l = [*[P("heart", 10, True, g) for g in (1, 1, 1, 0)], *[P("heart", 10, False, g) for g in (0, 0, 1)], *[P("lungs", 50, True, g) for g in (1, 1)], *[P("lungs", 50, False, g) for g in (0, 1, 0)], *[P("alone", 10, True, 1)] * 9, *[P("heart", 50, False, 0)] * 9, P("heart", 10, None, 1), P("heart", 10, True, None)]
    x = planning.weigh(l, "had", "good", (20, 40)); assert (len(x["with_"]), len(x["without"]), x["x"], x["y"], x["groups"], x["left"]) == (6, 6, 5, 2, 2, 18) and close(x["expected"], 4 * 4 / 7 + 2 * 3 / 5, 1e-9) and close(x["chance"], exact([(4, 4, 7), (2, 3, 5)], 5), 1e-9), x
def test_every_comparison_matches_its_patients_and_none_is_called_real_when_luck_explains_it(a, boss):
    from faith.engine.partners import real
    t = main_(boss, "/intelligence/discoveries"); looks = [(m[1], cells("<tr" + tr)[0]) for tr in t.split("<tr")[1:] if (m := re.search(r'data-look="([^"]+)"', tr))]; assert len(looks) == 20
    loop = {r["k"]: r for r in rows(a, "select record_key k, patient_id p, branch, body b from worked_out where source = 'loop-line'")}; paper = {r["k"]: r["b"]["record"] == "whole" for r in rows(a, "select record_key k, body b from worked_out where source = 'paper-group'")}; people = [dict(r["b"]["facts"], reason=r["b"]["reason"], record=paper.get(k), **{b: r["branch"] == b for b in BRANCHES}) for k, r in loop.items()]; s = sorted(x["start"] for x in people if x["start"] is not None); cut = (s[len(s) // 3], s[2 * len(s) // 3]); chance = {}
    for look, c in looks:
        fact, res = look.split(":"); G = defaultdict(list); [G[(x["reason"], (x["start"] > cut[0]) + (x["start"] > cut[1]))].append(x) for x in people if x[fact] is not None and x[res] is not None and x["start"] is not None]; G = [l for l in G.values() if len({y[fact] for y in l}) == 2]
        with_, without = [y for l in G for y in l if y[fact]], [y for l in G for y in l if not y[fact]]
        if not G: assert "Nobody to compare" in c[2]; continue
        assert c[2] == f"{sum(y[res] for y in with_)} of {len(with_)}" and c[3] == f"{sum(y[res] for y in without)} of {len(without)}", (look, c)
        for side, l in (("with", with_), ("without", without)): u = main_(boss, f"/intelligence/discoveries/patients?look={look}&side={side}"); assert re.search(r'data-total="(\d+)"', u)[1] == str(len(l)) and re.search(r'data-hits="(\d+)"', u)[1] == str(sum(y[res] for y in l)) and len(cells(u)) == min(len(l), planning.PAGE)
        x = planning.weigh(people, fact, res, cut)
        if min(len(with_), len(without)) >= 20: chance[look] = x["chance"]
    ok = real(chance); yes = {look for look, c in looks if c[-1] == "Yes"}; assert yes == set(ok); assert ("Nothing here has held up" in text(t)) == (not ok) and f"looked at {len(chance)} pairings across {len(people)} finished patients" in text(t)
def test_what_was_known_too_late_is_never_shown_as_the_cause(boss):
    from faith.engine.loop import facts
    t = tables(main_(boss, "/intelligence/discoveries?look=record:home"))["Does it hold up?"]; assert "could have caused it" in text(t); t = tables(main_(boss, "/intelligence/discoveries?look=whole:home"))["Does it hold up?"]; assert "known by the first visit" in text(t)
    def one(days, who, stay=None, kind="Inpatient", ended="2026-05-20"):
        class P: all = staticmethod(lambda k: [dict(date=x, discipline="SN", staff_id=y, status="done") for x, y in zip(days, who)] if k == "visits" else [{"kind": kind, "from": stay}] if stay else [])
        return facts(P, dict(ended=ended, start=30, bad=[], referral=dict(short=[], body=dict(first_visit_due=dict(state="done late")))), True)
    x = one(["2026-05-01", "2026-05-04", "2026-05-12"], "AAA"); assert (x["three"], x["same"], x["on_time"], x["whole"], x["home"]) == (False, True, False, True, True) and one(["2026-05-01", "2026-05-02", "2026-05-03"], "AAB")["three"] is True and one(["2026-05-01", "2026-05-02", "2026-05-03"], "AAB")["same"] is False
    x = one(["2026-05-01", "2026-05-02", "2026-05-12"], "AAA", stay="2026-05-06"); assert x["three"] is None and x["therapy"] is None and x["same"] is None, "a hospital stay that week sets the answer, so there isn't one"
    x = one(["2026-05-01", "2026-05-02", "2026-05-12"], "AAA", stay="2026-05-10"); assert x["three"] is False and x["same"] is None; assert one(["2026-05-01", "2026-05-02", "2026-05-12"], "AAA", stay="2026-05-06", kind="Observation")["three"] is False and one(["2026-05-01", "2026-05-02"], "AA")["same"] is None
def test_a_follow_up_check_has_an_owner_and_a_day_and_counts_only_new_patients(a, boss, nurse_boss):
    owner = as_(a, "Quality lead"); d = dict(look="same:home", what="Whether the same person first keeps patients home", owner=owner.id, due="2026-08-01"); q = as_(a, "RN")
    assert "who has it" in told(boss, "/intelligence/discoveries/plan", **dict(d, owner=q.id)) and "two weeks" in told(boss, "/intelligence/discoveries/plan", **dict(d, due="2026-06-17")) and "Pick something" in told(boss, "/intelligence/discoveries/plan", **dict(d, look="nothing:home")) and not saved(a, "improvement")
    assert owner.name in told(boss, "/intelligence/discoveries/plan", **d); x = saved(a, "improvement")[-1]; assert x["kind"] == "follow-up" and x["counts_after"] == "2026-06-16" and x["owner"] == owner.id and x["due"] == "2026-08-01" and x["state"] == "planned"
    assert "already planned" in told(nurse_boss, "/intelligence/discoveries/plan", **d) and len(saved(a, "improvement")) == 1; t = text(main_(boss, "/intelligence/discoveries?look=same:home")); assert owner.name in t and "Only 0 on one side can be compared, and it takes 20" in t
    told(boss, "/intelligence/discoveries/plan", **dict(d, look="whole:usual")); y = saved(a, "improvement")[-1]; assert "Stopped" in told(nurse_boss, f"/intelligence/discoveries/{y['key']}/stop"); assert next(z for z in saved(a, "improvement") if z["key"] == y["key"])["state"] == "stopped" and "already stopped" in told(boss, f"/intelligence/discoveries/{y['key']}/stop")

# ---- One day against two choices

def test_the_day_as_it_stands_is_the_same_count_as_visits_covered_today(a, boss):
    n = counts(a)
    for b in BRANCHES: c = cells(tables(main_(boss, f"/intelligence/scenarios?branch={b}"))["What changes, today"]); assert c[0][1] == f"{n['M02.02:' + b]['hits']} of {n['M02.02:' + b]['of']}", (b, c[0]); assert c[1][1] == str(n["M02.02:" + b]["of"] - n["M02.02:" + b]["hits"])
def test_the_two_choices_add_up_to_the_visits_under_them(boss):
    for b in BRANCHES:
        for who in ("RN", "PT", "AIDE"):
            t = main_(boss, f"/intelligence/scenarios?branch={b}&who={who}"); T = tables(t); c = cells(T["What changes, today"]); of = lambda s: tuple(int(x) for x in re.findall(r"\d+", s)); now, add, move = (of(x) for x in c[0][1:4]); l = [x for x in cells(T["Nobody can make these now"]) if len(x) > 3]
            assert len(l) == now[1] - now[0] and sum("The added person" in x[2] for x in l) == add[0] - now[0] and sum("Someone" in x[3] for x in l) == move[0] - now[0] and [int(x) for x in c[1][1:4]] == [now[1] - y[0] for y in (now, add, move)]
            u = tables(main_(boss, f"/intelligence/scenarios?branch={b}&who={who}&show=same"))["Who has a usual person"]; m = cells(u); kept, known = of(c[2][1]); assert known >= len(m) and (known > planning.PAGE or len(m) == known and sum(x[4] == "Kept" for x in m) == kept)
def test_nobody_is_given_a_visit_they_cant_make(a, boss):
    """Every move is checked against the staff list, the days off and the licenses, from the records themselves."""
    old = {r["staff_id"] for r in sheet("credentials") if r["expires"] and r["expires"] < "2026-06-16" and ("icense" in r["credential"] or "egistry" in r["credential"]) and "river" not in r["credential"]}; renewed = {r["b"]["staff_id"] for r in sees(a, "select body b from record where source = 'credentials' and body->>'expires' >= '2026-06-16'")}
    off = {r["staff_id"] for r in raw("time-off") if r["from"] <= "2026-06-16" <= r["to"]}; assert old and renewed
    with db.as_person(a, boss.id) as c:
        D_ = cover.Day(c, "2026-06-16"); v = next(x for x in D_.on if x["status"] == "scheduled" and x["role"] in ("RN", "LPN")); l = D_.able(dict(patient=v["patient_id"], branch="South", role="LPN", visit_type=v["visit_type"], start=None, end=None, visit=v["visit_id"], staff_id=v["staff_id"], slot=v["visit_id"])); yes = [p for p in l if p["result"][0] == "Available"]
    assert yes and not {p["id"] for p in yes} & off and all(STAFF()[p["id"]]["role"] in ("LPN", "RN") for p in yes) and not {p["id"] for p in yes} & set(D_.old)
def test_saving_a_day_moves_nothing_and_says_when_the_schedule_has_changed(a, boss):
    was = booked(a); d = dict(branch="South", day="2026-06-17", who="RN", name="South on Wednesday"); assert "No visit has moved" in told(boss, "/intelligence/scenarios/save", **d, ok="99"); x = saved(a, "scenario")[-1]; assert x["kind"] == "day" and x["ok"]["now"] <= x["ok"]["add"] <= x["due"] and booked(a) == was; u = "/intelligence/scenarios?branch=South&day=2026-06-17"
    assert "schedule changed since" not in text(main_(boss, u)); assert "Give it a name" in told(boss, "/intelligence/scenarios/save", **dict(d, name="")) and "That day is over" in told(boss, "/intelligence/scenarios/save", **dict(d, day="2026-06-12"))
    v = sees(a, "select record_key k, patient_id p, branch from record where source = 'visits' and branch = 'South' and body->>'date' = '2026-06-17' and body->>'status' = 'scheduled' order by 1 limit 1")[0]
    with db.as_person(a, as_(a, "Scheduler", "South").id) as c: store.put(c, "visits", v["k"], {"staff_id": None}, v["p"], v["branch"], why="A test")
    try: assert "The schedule changed since you saved this" in text(main_(boss, u)) and booked(a) != was
    finally: rows(a, "delete from part where source = 'visits' and record_key = %s and body ? 'staff_id' and body->'staff_id' = 'null'::jsonb", v["k"])
    assert booked(a) == was

# ---- Who may open what

SEES = ("Administrator", "Director of nursing", "Quality lead", "Compliance lead", "Branch manager", "Patient care manager")
@pytest.fixture(scope="module")
def cody_(a): return Person(a, "cody", a["founder_password"])
def test_every_page_opens_for_the_people_it_is_for_and_nobody_else(a, cody_):
    seen_ = set()
    for role in ["Founder", *[r["role"] for r in rows(a, "select distinct role from person where kind = 'person' and active and role <> 'Founder' order by role")]]:
        p = cody_ if role == "Founder" else as_(a, role)
        for u in [*PAGES, "/leadership/forecast"]:
            code = p.get(u).status_code; may = role in ("Founder", "Administrator", "Finance lead") if u == "/leadership/forecast" else role in (*SEES, "Founder"); assert code == 200 if may else code in (403, 404), (role, u, code); seen_.add((role, may))
    assert len({r for r, _ in seen_}) > 12 and all(r in {x for x, _ in seen_} for r in (*SEES, "Finance lead", "Billing lead", "RN", "Scheduler"))
def test_people_who_may_not_cant_save_either(a):
    for role in ("RN", "Scheduler", "Billing lead", "Finance lead"):
        p = as_(a, role); n = {k: len(saved(a, k)) for k in ("scenario", "improvement", "measure-idea")}
        for u, d in (("/leadership/scenarios/save", dict(branch="North", team="aides", week="2026-06-15", add="16", share="5", extra="0", name="No")), ("/intelligence/scenarios/save", dict(branch="South", day="2026-06-17", who="RN", name="No")), ("/intelligence/discoveries/plan", dict(look="same:home", what="No thanks", owner="EMP-083", due="2026-08-01")), ("/measures/candidates/new", IDEA), *([] if role == "Finance lead" else [("/leadership/forecast/save", dict(name="No", late="7"))])): assert p.post(u, **d).status_code == 403, (role, u)
        for x in ("add", "off", "up", "down", "reset"): assert p.post(f"/measures/layouts/{x}", id="M02.04").status_code == 403, (role, x)
        assert n == {k: len(saved(a, k)) for k in n}
def test_a_branch_only_sees_its_own_branch(a):
    p = as_(a, "Branch manager", "North"); home = {r["patient_id"]: r["branch"] for r in rows(a, "select record_key patient_id, branch from record where source = 'patients'")}
    for u in ("/leadership/workload", "/leadership/workload?branch=South", "/leadership/scenarios?branch=South", "/intelligence/scenarios?branch=South&show=all", "/intelligence/discoveries", "/measures?branch=South", "/leadership/workload/visits?what=missed&branch=South", "/intelligence/discoveries/patients?look=whole:home"):
        t = main_(p, u); ids = set(re.findall(r"MU-\d{4}", t)); assert not {i for i in ids if home[i] != "North"}, (u, ids); assert not re.search(r"\b(South|East|West)\b", text(re.sub(r"<dialog.*?</dialog>", "", t, flags=re.S))), u
    assert "Pick a branch" in told(p, "/leadership/scenarios/save", branch="South", team="aides", week="2026-06-15", add="16", share="5", extra="0", name="Not mine")
def test_no_field_staff_name_is_on_any_of_these_pages(a, boss):
    names = {r["name"] for r in rows(a, "select name from person where role = any(%s)", list(JOB))}; assert len(names) > 40
    for u in [*PAGES, "/leadership/forecast", *[f"/intelligence/scenarios?branch={b}&show=all" for b in BRANCHES], *[f"/leadership/workload?pick={b}&show=weeks" for b in BRANCHES]]: t = text(page(boss, u)); assert not [n for n in names if n in t] and not re.search(r"EMP-\d", t), u
def test_every_opening_is_written_down(a, boss):
    n = lambda: rows(a, "select count(*) n from log where person_id = %s and did = 'read'", boss.id)[0]["n"]
    for u in [*PAGES, "/leadership/forecast"]: was = n(); page(boss, u); assert n() > was, u
def test_plain_words_and_no_faked_piece(boss):
    for u in [*PAGES, "/leadership/forecast"]: t = text(main_(boss, u)); assert "—" not in t and "–" not in t and not re.search(r"\b(p-value|cohort|algorithm|utilization|KPI|None None|nan)\b", t), u
    t = text(main_(boss, "/leadership/workload")); assert "Interruptions Not in the record" in t and "Breaks taken Not in the record" in t

def test_saving_a_what_if_works_nothing_out_again_because_nothing_reads_it(a, boss):
    import glob, time
    folder = os.path.dirname(engine.__file__); assert not [f for f in glob.glob(f"{folder}/*.py") if not f.endswith("__init__.py") for q in engine.QUIET if f'"{q}"' in open(f, encoding="utf-8").read()], "a worker that reads one of these has to take it off the list"
    page(boss, "/leadership/workload"); was = rows(a, "select md5(string_agg(source || record_key || body::text, '|' order by source, record_key)) h, min(at_clock) t from worked_out")[0]; told(boss, "/measures/candidates/new", **IDEA); t = time.time(); page(boss, "/leadership/workload"); took = time.time() - t
    assert rows(a, "select md5(string_agg(source || record_key || body::text, '|' order by source, record_key)) h, min(at_clock) t from worked_out")[0] == was and rows(a, "select upto_part = (select max(part_id) from part) ok from worked_state")[0]["ok"] and took < 4, took
    told(boss, "/intelligence/discoveries/plan", look="on_time:home", what="A check that a worker might read", owner=as_(a, "Quality lead").id, due="2026-08-01"); page(boss, "/leadership/workload"); assert rows(a, "select upto_part = (select max(part_id) from part) ok from worked_state")[0]["ok"]

# ---- Seven weeks later, last in the file because it moves the clock

def test_what_was_saved_is_shown_beside_what_really_happened(a, boss):
    at(a, LATER); t = tables(main_(boss, "/leadership/scenarios?branch=North"))["Saved what-ifs"]; home = {p["patient_id"]: p["branch"] for p in every("patients")}
    made = sum((datetime.fromisoformat(v["end"]) - datetime.fromisoformat(v["start"])).total_seconds() / 3600 for v in every("visits") if v["status"] == "done" and v["discipline"] == "AIDE" and home[v["patient_id"]] == "North" and "2026-06-15" <= v["date"] <= "2026-06-21"); got = float(re.search(r"([\d.]+) h made", text(t))[1]); assert close(got, made, .06)
    f = text(tables(main_(boss, "/leadership/forecast"))["Saved forecasts"]); came = sum(r["amount_cents"] for r in raw("bank-deposits") if "2026-06-17" <= r["date"] <= "2026-07-26") / 100; assert f"${round(came):,} came in 6 weeks" in f, (came, f)
    s = text(tables(main_(boss, "/intelligence/scenarios?branch=South"))["Saved before"]); l = [v for v in every("visits") if home[v["patient_id"]] == "South" and v["date"] == "2026-06-17" and v["status"] in ("done", "missed")]; m = re.search(r"(\d+) of (\d+) made", s); assert int(m[1]) == sum(v["status"] == "done" for v in l), (m[0], len(l))
    t = text(main_(boss, "/intelligence/discoveries?look=same:home")); plan = next(x for x in saved(a, "improvement") if x["look"] == "same:home"); new = [r["b"] for r in rows(a, "select body b from worked_out where source = 'loop-line'") if r["b"]["ended"] > "2026-06-16"]
    x = planning.weigh([dict(y["facts"], reason=y["reason"]) for y in new], "same", "home", tuple(plan["cut"])); n, m = len(x["with_"]), len(x["without"]); assert len(new) > 100
    if min(n, m) < 20: assert f"{len(new)} patients finished since" in t and f"Only {min(n, m)} on one side" in t and "give it longer" in t
    else: assert f"{x['x']} of {n}, against {x['y']} of {m}." in t and ("It held up" in t) == (x["chance"] < .05 and (x["x"] > x["expected"]) == (plan["leaned"] > 0))
