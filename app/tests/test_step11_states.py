"""Step 11, when things go wrong. The seven patterns nobody should have to think about (ST01 to ST06 and ST08), and each one on the pages people work on: a list that didn't all come,
a slow answer, access that ends, a form with something to fix, a press that's pressed again, two changes to one visit, and a line that drops. Each board's own test is here, in a real browser where only a browser can show it."""
import html, json, os, re, socket, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from html.parser import HTMLParser
from urllib.parse import quote, unquote, urlencode
import pytest
from conftest import Person
from faith import db, engine, store

TUESDAY = ("2026-06-16", "10:30")
def rows(a, q, *v):
    with db.connect(a, "owner") as c: return c.execute(q, v).fetchall() if re.match(r"\s*(select|with)", q) or "returning" in q else c.execute(q, v).rowcount
def seen(a, q, *v):
    """The same question the way FAITH sees it, at the agency's own time and without what's set aside."""
    with db.as_person(a, "CODY") as c: return c.execute(q, v).fetchall()
def word(t): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style|template).*?</\1>", "", t)))).strip()
def words_on(p, u): return word(p.text(u))
def cookie(r, n): return next((unquote(v.split("=", 1)[1].split(";")[0]) for v in r.headers.getlist("Set-Cookie") if v.startswith(n + "=")), "")
def told(r): return cookie(r, "faith_said")
def wrong(r): return json.loads(cookie(r, "faith_wrong") or "{}")
def as_(a, role=None, branch=None, login=None, who=None):
    x = rows(a, "select * from person where active and login is not null and (%s::text is null or role = %s) and (%s::text is null or branch = %s) and (%s::text is null or login = %s) and (%s::text is null or person_id = %s) order by person_id limit 1", role, role, branch, branch, login, login, who, who)[0]
    p = Person(a, x["login"], a["staff_password"]); p.row = x; return p

class Forms(HTMLParser):
    """Each form on a page the way a browser would send it: {action, fields, method}. A box outside the form that names it counts too."""
    def __init__(self, t): super().__init__(convert_charrefs=True); self.f, self.on, self.loose, self.sel, self.area = [], None, [], None, None; self.feed(t); [f["fields"].update(b) for i, b in self.loose for f in self.f if f["id"] == i]
    def put(self, d, v): (self.on["fields"] if self.on and not d.get("form") else self.loose.append((d.get("form"), b := {})) or b)[d["name"]] = v
    def handle_starttag(self, tag, attrs):
        d = {k: v or "" for k, v in attrs}
        if tag == "form": self.on = dict(action=d.get("action", ""), id=d.get("id"), method=d.get("method", "get").lower(), fields={}); self.f.append(self.on)
        elif tag == "input" and d.get("name") and (d.get("type") not in ("checkbox", "radio") or "checked" in d): self.put(d, d.get("value", ""))
        elif tag == "select" and d.get("name"): self.sel = d; self.put(d, "")
        elif tag == "option" and self.sel is not None and ("selected" in d or not self.sel.get("got")): self.put(self.sel, d.get("value", "")); self.sel["got"] = True
        elif tag == "textarea" and d.get("name"): self.area = [d, ""]
    def handle_data(self, t):
        if self.area: self.area[1] += t
    def handle_endtag(self, tag):
        if tag == "form": self.on = None
        elif tag == "select": self.sel = None
        elif tag == "textarea" and self.area: self.put(self.area[0], self.area[1].lstrip("\n")); self.area = None
def form(p, u, action, n=0): l = [f for f in Forms(p.text(u)).f if re.search(action, f["action"]) and f["method"] == "post"]; assert len(l) > n, (u, action, [f["action"] for f in Forms(p.text(u)).f][:20]); return l[n]
def send(p, f, u=None, **more): return p.c.post(f["action"], data={**f["fields"], **({"back": u} if u else {}), **more})

@pytest.fixture(scope="module")
def boss(a): p = Person(a, "cody", a["founder_password"]); p.post("/clock", day=TUESDAY[0], time=TUESDAY[1]); engine.ensure(a, whole=True); yield p; p.post("/chart-feed", on="yes"); p.post("/clock", day="2026-06-15", time="23:59")
@pytest.fixture(scope="module")
def sched(a, boss): return as_(a, "Scheduler", "North")
@pytest.fixture(scope="module")
def manager(a, boss): return as_(a, "Patient care manager", "North")

@contextmanager
def gone(a, pid):
    """One patient's own record doesn't come: the visit is on the schedule, and there's no name to put on it."""
    rows(a, "insert into set_aside select part_id, record_key, known_at, 'CODY' from part where source = 'patients' and record_key = %s on conflict do nothing", pid)
    try: yield
    finally: rows(a, "delete from set_aside where part_id in (select part_id from part where source = 'patients' and record_key = %s)", pid)
@contextmanager
def unread(a, pid, branch):
    """One chart FAITH couldn't work out."""
    engine.ensure(a, whole=True); rows(a, "insert into worked_out(source, record_key, patient_id, branch, body, at_clock) select 'not-worked-out', %s, %s, %s, '{\"kind\": \"need-line\", \"what\": \"KeyError: a test\"}', max(at_clock) from worked_out", pid + ":need-line", pid, branch)
    try: yield
    finally: rows(a, "delete from worked_out where source = 'not-worked-out' and record_key = %s", pid + ":need-line")
def today_in(a, branch): return seen(a, "select v.patient_id pid, count(*) n from record v where v.source = 'visits' and v.branch = %s and v.body->>'date' = %s group by 1 having count(*) = 1 and bool_and(v.body->>'status' = 'scheduled') order by 1", branch, TUESDAY[0])

# ---- ST01, a list that didn't all come

NEVER = re.compile(r"No visits waiting|Nobody here has a visit|Nothing here right now|Every visit on today's schedule came in|No visits match", re.I)
def test_ST01_one_missing_visit_and_nothing_says_empty_or_gives_a_rate(a, boss, sched, manager):
    """The board's own test. One expected visit doesn't come, on each page that shows the day."""
    pid = today_in(a, "North")[0]["pid"]; chief = as_(a, "Branch manager", "North"); whole = words_on(chief, "/"); assert re.search(r"\d+% (?:Today's )?[Vv]isit", whole) or "%" in whole; before = seen(a, "select count(*) n from record where source = 'visits' and branch = 'North' and body->>'date' = %s and body->>'status' in ('scheduled', 'done')", TUESDAY[0])[0]["n"]
    with gone(a, pid):
        card = sched.text("/patterns/queue/visits"); t = word(card); assert 'data-state="part"' in card and "Some didn't come in" in t and re.search(r"(\d+) of (\d+) came in", t) and "%" not in t and not NEVER.search(t); m = re.search(r"(\d+) of (\d+) came in", t); assert int(m[1]) == before - 1 and int(m[2]) == before and "Nobody's name came with it" in t
        for p, u in ((sched, "/operations/schedule"), (chief, "/list/visits"), (chief, "/"), (sched, "/patterns/queue?list=visits"), (sched, "/operations/downtime")):
            t = words_on(p, u); assert re.search(r"didn't come in|missing from this list|didn't come|\d+ of \d+ came in", t), u; assert not NEVER.search(t), u
        home = chief.text("/"); ring = re.search(r'(?s)<a[^>]*href="/list/visits"[^>]*>.*?</a>', home) or re.search(r'(?s)<a[^>]*class="[^"]*fh-metric[^"]*"[^>]*href="/list/visits".*?</a>', home); assert ring and "%" not in word(ring[0]) and "no share" in word(ring[0]) and "?" in word(ring[0])
    assert 'data-state="whole"' in sched.text("/patterns/queue/visits") and "came in" not in words_on(sched, "/patterns/queue/visits")

def test_ST01_a_list_that_came_whole_may_say_its_empty(a, boss):
    p = as_(a, "Intake nurse", "North"); t = p.text("/patterns/queue/referrals"); assert 'data-state="empty"' in t and "No referrals waiting" in word(t) and "Every referral that came in has a yes or a no" in word(t) and "Checked" in word(t)
def test_ST01_a_filter_that_hides_everything_says_the_filter_did_it(a, boss, manager):
    t = manager.text("/patterns/queue/visits?mine=yes"); w = word(t); assert 'data-state="filtered"' in t and "No visits match" in w and "without that filter" in w and "No visits waiting" not in w
def test_ST01_a_chart_faith_couldnt_work_out_takes_the_shares_away_and_shows_only_where_its_allowed(a, boss, manager, sched):
    pid = seen(a, "select patient_id p from worked_out where source = 'need-line' and branch = 'North' order by 1 limit 1")[0]["p"]; south = as_(a, "Branch manager", "South"); lead = as_(a, "Quality lead"); u = manager.text("/patterns/queue/needs"); assert 'data-state="whole"' in u; pages = ("/quality/programs", "/quality/benchmarks", "/quality/reports/new"); cant = lambda: [words_on(lead, x).count("Can't tell") for x in pages]; before = cant()
    with unread(a, pid, "North"):
        t = manager.text("/patterns/queue/needs"); w = word(t); assert 'data-state="part"' in t and pid in w and "couldn't work out this chart" in w and not NEVER.search(w)
        home = words_on(as_(a, "Branch manager", "North"), "/"); assert "didn't come in" in home and pid in home
        far = words_on(south, "/"); assert pid not in far and "on this page didn't come in" not in far          # another branch isn't told whose chart it is, or that there is one
        assert all(x > y for x, y in zip(cant(), before)) and "didn't come in" in words_on(lead, pages[0])          # each page works its shares out in its own place
    assert "on this page didn't come in" not in words_on(manager, "/")
def test_ST01_every_number_opens_to_its_rows(a, boss, manager, sched):
    for p in (manager, sched, as_(a, "Billing lead"), as_(a, "Orders clerk")):
        keys = re.findall(r'data-load="/patterns/queue/(\w+)"', p.text("/patterns/queue")); assert keys, p.row["role"]
        for k in keys:
            t = word(p.text("/patterns/queue/" + k)); n = re.search(r"([\d,]+) open", t); n = int(n[1].replace(",", "")) if n else 0; page = p.text("/patterns/queue?list=" + k); r = len(re.findall(r"<tr\b", re.search(r"(?s)<tbody.*?</tbody>", page)[0])) if n else 0; assert r == n, (p.row["role"], k, r, n)
def test_ST01_a_list_from_before_the_chart_stopped_says_so(a, boss, sched):
    boss.post("/chart-feed", on="")
    try:
        t = sched.text("/patterns/queue/visits"); w = word(t); assert 'data-state="old"' in t and "From before the chart stopped" in w and "Last heard 10:30 AM" in w and "hasn't answered since" in w
        for p, u in ((sched, "/operations/schedule"), (as_(a, "Branch manager", "North"), "/"), (as_(a, "RN", "North"), "/"), (sched, "/patients")): t = p.text(u); w = word(t); assert "The chart hasn't answered since Jun 16, 10:30 AM" in w and 'href="/operations/downtime"' in t, u
        w = words_on(sched, "/operations/schedule?day=2026-08-02"); assert "As of Jun 16, 10:30 AM, when the chart last answered: Nobody here has a visit that day." in w          # an empty list is only what was so then
        assert words_on(sched, "/operations/downtime").count("hasn't answered since") == 1
    finally: boss.post("/chart-feed", on="yes")
    assert "hasn't answered since" not in words_on(sched, "/operations/schedule")
def test_ST01_nobody_gets_a_list_their_job_doesnt_open(a, boss):
    n = as_(a, "RN", "North"); assert n.get("/patterns/queue/claims").status_code in (403, 404) and n.get("/patterns/queue/made-up").status_code == 404; assert "claims" not in re.findall(r'data-load="/patterns/queue/(\w+)"', n.text("/patterns/queue"))

# ---- ST02, the search

def test_ST02_finds_only_what_this_person_may_open_and_never_says_theres_more_than_that(a, boss, sched):
    mine = seen(a, "select record_key k, body->>'last' l from record where source = 'patients' and branch = 'North' order by record_key limit 1")[0]; far = seen(a, "select record_key k from record where source = 'patients' and branch = 'South' order by record_key limit 1")[0]["k"]
    assert mine["k"] in sched.text("/find?q=" + mine["l"]); a_, b_ = sched.get("/find?q=" + far), sched.get("/find?q=zzqxv"); assert a_.data == b_.data and a_.status_code == b_.status_code and {k: v for k, v in a_.headers if k.startswith("X-")} == {k: v for k, v in b_.headers if k.startswith("X-")}          # hidden and not there look the same
    many_ = sched.get("/find?q=el"); assert many_.headers.get("X-More") == "yes" and "no-store" in many_.headers["Cache-Control"]
def test_ST02_the_page_is_the_same_search(a, boss, sched): t = sched.text("/patterns/search"); assert re.search(r'<input[^>]*type="search"', t) and 'role="combobox"' in t and 'aria-live' in t or 'role="status"' in t

# ---- ST03, access that ends

def bare(t): return re.sub(r"\d{3}-\d{3}|nonce=\S+|\d+:\d\d [AP]M|name=\"once\" value=\"[^\"]+\"", "", t)
def test_ST03_not_there_and_not_yours_are_the_same_page(a, boss):
    n = as_(a, "RN", "North"); far = seen(a, "select record_key k from record where source = 'patients' and branch = 'South' order by record_key limit 1")[0]["k"]; clean = lambda u: (lambda r: (r.status_code, bare(r.get_data(as_text=True)).replace(u.split("/")[2], "")))(n.get(u))
    for tail in ("", "/timeline", "/needs", "/hand-over"): x, y = clean(f"/patients/{far}{tail}"), clean(f"/patients/MU-9999{tail}"); assert x == y and x[0] in (403, 404, 405), tail
    v = seen(a, "select record_key k, body->>'staff_id' s from record where source = 'visits' and branch = 'South' and body->>'status' = 'scheduled' order by record_key limit 1")[0]["k"]; assert n.get(f"/encounters/{v}").status_code == n.get("/encounters/MU-9999-V01").status_code
    t = words_on(n, f"/patients/{far}"); assert "This view is unavailable" in t and "FAITH doesn't say which" in t and re.search(r"Reference \d{3}-\d{3}", t) and far not in t and "Back to" in t
def test_ST03_the_page_knows_when_its_no_longer_theirs(a, boss):
    p = Person(a, "cody", a["founder_password"]); p.post("/be", person="EMP-092"); m = re.search(r'data-mark="([^"]+)"', p.text("/more"))[1]; ok = lambda **x: p.get("/still?" + urlencode(dict(x, mark=m))).get_json(); north, south = (seen(a, "select record_key k from record where source = 'patients' and branch = %s order by record_key limit 1", b)[0]["k"] for b in ("North", "South")); assert ok() == ok(patient=north) == {"ok": True} and ok(patient=south) == ok(patient="MU-9999") == {"ok": False}; p.post("/be", person="EMP-103"); assert ok() == {"ok": False}
    x = as_(a, "RN", "North"); rows(a, "update person set active = false where person_id = %s", x.row["person_id"])
    try: r = x.get("/still"); assert r.status_code in (302, 401) or r.get_json() == {"ok": False}; assert x.get("/").status_code == 302
    finally: rows(a, "update person set active = true where person_id = %s", x.row["person_id"])
def test_ST03_nothing_is_kept_by_the_browser_and_no_name_is_in_the_tab(a, boss, manager, sched):
    p = seen(a, "select record_key k, body->>'first' f, body->>'last' l from record where source = 'patients' and branch = 'North' order by record_key limit 1")[0]
    for u in (f"/patients/{p['k']}", f"/patients/{p['k']}/timeline", f"/patients/{p['k']}/needs", "/", "/operations/schedule", "/communications/inbox", "/patterns/queue"):
        r = manager.get(u); assert "no-store" in r.headers["Cache-Control"], u; title = re.search(r"<title>(.*?)</title>", r.get_data(as_text=True))
        if title: assert p["l"] not in title[1] and p["f"] not in title[1], (u, title[1])
    y = manager.text(f"/patients/{p['k']}"); assert p["l"] in y          # it's on the page itself
def test_ST03_a_saved_file_is_checked_again_every_time_its_asked_for(a, boss):
    """A report opened as a file is read through the same rules, so an old link gives nothing to somebody whose job changed."""
    lead = as_(a, "Quality lead"); key = a_report(a, lead); u = next(html.unescape(x) for x in re.findall(r'href="([^"]+)"', lead.text(f"/quality/reports/{key}")) if "/download" in x); r = lead.get(u); assert r.status_code == 200 and "csv" in r.content_type and "no-store" in r.headers["Cache-Control"]; me = lead.row["person_id"]
    n = as_(a, "RN", "North").get(u); assert n.status_code in (403, 404) and "csv" not in n.content_type; rows(a, "update person set role = 'RN', branch = 'North' where person_id = %s", me)          # the same person, the same link, another job
    try: r = lead.get(u); assert r.status_code in (302, 403, 404) and "csv" not in r.content_type
    finally: rows(a, "update person set role = 'Quality lead', branch = %s where person_id = %s", lead.row["branch"], me)
    if u: assert lead.get(html.unescape(u)).status_code == 200 and "no-store" in lead.get(html.unescape(u)).headers["Cache-Control"]; n = as_(a, "RN", "North"); r = n.get(html.unescape(u)); assert r.status_code in (403, 404) and "text/csv" not in r.content_type

# ---- ST04, a form with something to fix

def change_of(a, branch="North"):
    """Visits this week whose time may still move, each the only one its clinician has that day, so nothing else is in the way."""
    ok = {r["k"] for r in seen(a, "select record_key k from worked_out where source = 'visit-yes' and branch = %s", branch)}; l = seen(a, "select record_key k, body b from record where source = 'visits' and body->>'date' between '2026-06-17' and '2026-06-26'"); n = {}
    for r in l: n.setdefault((r["b"].get("staff_id"), r["b"]["date"]), []).append(r["k"])
    return sorted(x[0] for (_, d), x in n.items() if len(x) == 1 and x[0] in ok and d > "2026-06-17")
def facts(a, vid): return seen(a, "select body b from record where source = 'visits' and record_key = %s", vid)[0]["b"]
def test_ST04_one_fixed_and_the_other_stays(a, boss, sched):
    vid = change_of(a)[0]; page = f"/patterns/validation?visit={vid}"; was = facts(a, vid); f = form(sched, page, "/patterns/validation/"); day = f["fields"]["day"]
    r = send(sched, f, start="15:00", end="14:00", way="", why="The clinician's day changed", do="check"); assert r.status_code == 302 and "checked=yes" in r.headers["Location"]; t = sched.text(r.headers["Location"]); bad = re.findall(r'id="v-(\w+)"[^>]*aria-invalid="true"', t) or re.findall(r'aria-invalid="true"[^>]*id="v-(\w+)"', t); assert set(bad) >= {"end", "way"} or set(bad) >= {"start", "way"}; assert facts(a, vid) == was
    f2 = next(x for x in Forms(t).f if "/patterns/validation/" in x["action"] and "start" in x["fields"]); assert f2["fields"]["day"] == day and f2["fields"]["start"] == "15:00" and f2["fields"]["end"] == "14:00" and f2["fields"]["why"] == "The clinician's day changed"
    r = send(sched, f2, start="11:00", end="12:00", do="check"); t = sched.text(r.headers["Location"]); bad = set(re.findall(r'id="v-(\w+)"[^>]*aria-invalid="true"', t) + re.findall(r'aria-invalid="true"[^>]*id="v-(\w+)"', t)); assert bad == {"way"}; f3 = next(x for x in Forms(t).f if "/patterns/validation/" in x["action"] and "start" in x["fields"]); assert (f3["fields"]["start"], f3["fields"]["end"], f3["fields"]["day"], f3["fields"]["why"]) == ("11:00", "12:00", day, "The clinician's day changed") and facts(a, vid) == was
    r = send(sched, f3, way="call", do="check"); assert r.headers["Location"].startswith("/patterns/edit-conflict") and "It fits" in told(r) and facts(a, vid) == was
    r = send(sched, f3, do="drop", once="throw-it-away-01"); assert "gone" in told(r) and not seen(a, "select 1 from record where source = 'visit-draft' and body->>'visit' = %s and body->>'state' in ('open', 'checked')", vid) and facts(a, vid) == was
def test_ST04_an_unfinished_draft_is_kept_and_only_its_owner_sees_it(a, boss, sched, manager):
    vid = change_of(a)[1]; f = form(sched, f"/patterns/validation?visit={vid}", "/patterns/validation/"); r = send(sched, f, start="09:15", end="", why="", do="save"); assert "draft is saved" in told(r); assert form(sched, f"/patterns/validation?visit={vid}", "/patterns/validation/")["fields"]["start"] == "09:15"
    assert form(manager, f"/patterns/validation?visit={vid}", "/patterns/validation/")["fields"]["start"] != "09:15"; assert "gone" in told(send(sched, form(sched, f"/patterns/validation?visit={vid}", "/patterns/validation/"), do="drop"))
def test_ST04_the_page_that_moves_a_visit_offers_the_draft(a, boss, sched):
    vid = change_of(a)[4]; t = sched.text(f"/communications/visits/{vid}/change"); u = f"/patterns/validation?visit={vid}"; assert f'href="{u}"' in t and "Write it as a draft first" in t and sched.get(u).status_code == 200
def test_ST04_who_may_not_change_it(a, boss):
    vid = change_of(a)[0]
    for role, branch in (("Scheduler", "South"), ("Billing lead", None), ("RN", "South")):
        p = as_(a, role, branch); assert p.get(f"/patterns/validation?visit={vid}").status_code in (403, 404), role; assert p.post(f"/patterns/validation/{vid}", day="2026-06-18", start="10:00", end="11:00", do="save").status_code in (403, 404), role
    assert not seen(a, "select 1 from record where source = 'visit-draft' and body->>'visit' = %s and body->>'state' = 'open'", vid)

# ---- ST06, two changes to one visit

def clear(a, *vids): rows(a, "delete from part where source in ('visit-draft', 'visit-time') and (body->>'visit' = any(%s))", list(vids))
def test_ST06_an_old_page_never_overwrites_a_newer_version_and_the_draft_is_kept(a, boss, sched, manager):
    """The board's own test. The newer version is saved while the older one is open in front of somebody else."""
    vid = change_of(a)[2]; page = f"/communications/visits/{vid}/change"; old, new = form(sched, page, "/move$"), form(manager, page, "/move$"); assert old["fields"]["seen"] == new["fields"]["seen"]; day = old["fields"].get("day") or facts(a, vid)["date"]
    assert "asked" in told(r := send(manager, new, day=day, start="13:00", end="14:00", why="The patient asked")).lower() or r.status_code == 302; now = facts(a, vid); assert now["planned_start"] == f"{day}T13:00"
    old["fields"].pop("tell", None); r = send(sched, old, day=day, start="08:15", end="09:15", why="The clinician's day changed"); assert r.headers["Location"].startswith("/patterns/edit-conflict") and "changed after you opened it" in told(r) and "kept" in told(r) and facts(a, vid)["planned_start"] == f"{day}T13:00"
    t = words_on(sched, f"/patterns/edit-conflict?visit={vid}"); assert "8:15" in t and "1 PM" in t and "What you typed is still here" in t and "Somebody changed this visit after you opened it" in t; assert "8:15" not in words_on(manager, "/patterns/edit-conflict")          # it's his own draft, and nobody else's
    assert "doesn't fit yet" not in t, t
    f = form(sched, f"/patterns/edit-conflict?visit={vid}", "/move$"); r = send(sched, f); assert facts(a, vid)["planned_start"] == f"{day}T08:15" and "no draft waiting" in words_on(sched, "/patterns/edit-conflict").lower()          # on purpose, over the version he's looking at
    r = send(sched, f); assert "nothing was done twice" in told(r) and facts(a, vid)["planned_start"] == f"{day}T08:15"
def test_ST06_a_yes_to_the_old_time_never_counts_for_the_new_one(a, boss, sched):
    vid = change_of(a)[3]; pid = facts(a, vid)["patient_id"]; page = f"/communications/visits/{vid}"; yes = lambda: next(r["b"] for r in seen(a, "select body b from worked_out where source = 'visit-yes' and record_key = %s", vid))
    with db.as_person(a, sched.row["person_id"]) as c:
        from faith import line; v = line.visit_facts(c, vid, pid); line.say_yes(c, pid, vid, v["version"], "patient", "The patient", "Yes", "A call")
    engine.ensure(a); b = yes(); assert b["patient_yes"] and b["patient_yes"]["version"] == b["version"]; n = b["version"]; f = form(sched, page + "/change", "/move$"); d = f["fields"].get("day") or b["date"]
    send(sched, f, day=d, start="14:20", end="15:20", why="The patient asked"); engine.ensure(a); b = yes(); assert b["version"] == n + 1 and (not b["patient_yes"] or b["patient_yes"]["version"] == n) and b["state"] != "confirmed"
def test_ST06_an_old_schedule_page_saves_nothing_over_a_moved_visit(a, boss, sched):
    """The day's times on OP05 (HH-409 page). One of them moved after the page was opened."""
    page = "/operations/schedule?day=2026-06-17"; times = lambda p, who=None: next(x for x in Forms(p.text(page)).f if x["action"] == "/operations/times" and len([k for k in x["fields"] if k.startswith("t_")]) >= 2 and who in (None, x["fields"]["staff"])); f = times(sched); who = f["fields"]["staff"]
    keys = [k for k in f["fields"] if k.startswith("t_")]; assert len(keys) >= 2; good = {k: f"{8 + 2 * i:02}:00" for i, k in enumerate(keys)}
    other = as_(a, "Patient care manager", "North"); g = times(other, who); r = send(other, g, **good); assert facts(a, keys[0][2:])["planned_start"] == "2026-06-17T08:00", told(r)
    r = send(sched, f, **{**good, keys[0]: "07:30"}); assert "changed after you opened this" in told(r) and list(wrong(r)) == [keys[0]] and facts(a, keys[0][2:])["planned_start"] == "2026-06-17T08:00"
    r = send(sched, times(sched, who), **{keys[0]: "10:05"}); assert "overlap" in told(r) and keys[0] in wrong(r) and len(wrong(r)) == 2 and facts(a, keys[0][2:])["planned_start"] == "2026-06-17T08:00"
def test_ST06_a_patients_own_facts_and_a_registration(a, boss, manager):
    from faith import access
    role = next(r for r in sorted(access.MAY_CHANGE) if r not in ("Founder",) and access.MAY_CHANGE[r] and rows(a, "select 1 from person where role = %s and active and branch = 'North'", r)); p = as_(a, role, "North"); pid = seen(a, "select record_key k from record where source = 'patients' and branch = 'North' order by record_key limit 1")[0]["k"]
    try: f = form(p, f"/patients/{pid}", r"/change$")
    except AssertionError: pytest.skip("this job opens the chart another way")
    n = f["fields"]["field"]; was = facts_of(a, pid)[n]; send(p, f, value="555-0111 Elm Way"); r = send(p, f, value="555-0222 Oak Way", once=""); assert "changed after you opened this page" in told(r) and facts_of(a, pid)[n] == "555-0111 Elm Way"; g_ = form(p, f"/patients/{pid}", r"/change$"); send(p, g_, value=was or "x")
def facts_of(a, pid): return seen(a, "select body b from record where source = 'patients' and record_key = %s", pid)[0]["b"]
def test_ST06_two_people_on_one_referral_and_on_one_registration(a, boss):
    """Both have the page open. The second save never lands on top of the first, and a box nobody else touched still saves."""
    import test_step3_desk as three
    rid = three.new(boss, "Selwyn", "Oakpebble"); has = lambda source, key: three.one(a, source, key); desk = as_(a, "Intake nurse", has("referrals", rid)["branch"]); page = f"/operations/referrals/{rid}"
    mine, yours = form(desk, page, "/progress$"), form(boss, page, "/progress$"); assert told(send(desk, mine, on="2026-06-18", at="09:00", why="Waiting on the visit note")) == "Saved."
    r = send(boss, yours, why="Waiting on the plan"); assert "Somebody else changed this after you opened the page" in told(r) and has("referrals", rid)["waiting_reason"] == "Waiting on the visit note"
    assert told(send(boss, yours, once="", owner=desk.row["person_id"])) == "Saved."; b = has("referrals", rid); assert (b["owner"], b["waiting_reason"], b["follow_up_at"]) == (desk.row["person_id"], "Waiting on the visit note", "2026-06-18T09:00")
    page = f"/operations/enrollment/{rid}"; pid = rid[4:]; mine, yours = form(desk, page, f"{rid}$"), form(boss, page, f"{rid}$"); assert "1 thing changed" in told(send(desk, mine, home_hazards="Two dogs"))
    r = send(boss, yours, home_hazards="No rail on the step"); assert "changed after you opened this page" in told(r) and has("patients", pid)["home_hazards"] == "Two dogs"
    assert "1 thing changed" in told(send(boss, yours, once="", texting="No")); b = has("patients", pid); assert (b["home_hazards"], b["texting"]) == ("Two dogs", "No")

# ---- ST05, a report that goes once

def a_report(a, lead, n=[0]):
    """A saved report. Any lead builds one from the page's own form."""
    n[0] += 1; r = lead.post("/quality/reports/new/save", **build(lead), name=f"For a test {n[0]}"); m = re.search(r"/quality/reports/([\w-]+)", r.headers.get("Location", "")); assert m and m[1] != "new", (r.status_code, told(r), r.headers.get("Location")); return m[1]
def build(lead): f = next(x for x in Forms(lead.text("/quality/reports/new")).f if re.search(r"/quality/reports/[\w-]+/save$", x["action"])); return {k: v for k, v in f["fields"].items() if k not in ("name", "once", "csrf")}
def shares(a, key): return [r["b"] for r in seen(a, "select body b from record where source = 'report-share' and body->>'report' = %s order by record_key", key)]
def test_ST05_ten_presses_at_once_share_it_once(a, boss):
    lead = as_(a, "Quality lead"); key = a_report(a, lead); to = as_(a, "Director of nursing"); page = f"/patterns/confirm-release?report={key}&to={to.row['person_id']}"; f = form(lead, page, "/patterns/confirm-release"); assert "Nothing has gone" in words_on(lead, page) and not shares(a, key)
    def press(i): q = lead.c.application.test_client(); q.set_cookie("faith", ""); [q.set_cookie(c.key, c.value) for c in lead.c._cookies.values()]; return q.post(f["action"], data=dict(f["fields"], once=f"press-number-{i:04}"))
    with ThreadPoolExecutor(10) as pool: got = list(pool.map(press, range(10)))
    assert all(r.status_code == 302 for r in got) and len(shares(a, key)) == 1; said = [told(r) for r in got]; assert sum("has it. It's on their list" in s for s in said) == 1 and sum("already has it" in s for s in said) == 9
    t = words_on(to, "/notifications?show=update"); assert f"{lead.row['name'].split()[0]} shared a report" in t; assert to.get(f"/quality/reports/{key}").status_code == 200 and shares(a, key)[0]["opened_at"]; assert "shared a report" not in words_on(to, "/notifications?show=update") and "Opened" in words_on(lead, page) and "They have it already" in lead.text(page)
def test_ST05_what_changed_after_the_look_stops_it(a, boss):
    lead = as_(a, "Quality lead"); key = a_report(a, lead); was = as_(a, "Director of nursing").row; who = was["person_id"]; page = f"/patterns/confirm-release?report={key}&to={who}"; f = form(lead, page, "/patterns/confirm-release")
    r = send(lead, f, seal="0" * 20); assert "nothing went" in told(r) and not shares(a, key)
    rows(a, "update person set role = 'RN', branch = 'North' where person_id = %s", who)
    try: r = send(lead, f, once="job-changed-0001"); assert "doesn't open this report any more, so nothing went" in told(r) and not shares(a, key)
    finally: rows(a, "update person set role = %s, branch = %s where person_id = %s", was["role"], was["branch"], who)
    nurse = as_(a, "RN", "North"); assert nurse.post("/patterns/confirm-release", **{k: v for k, v in f["fields"].items() if k != "csrf"}).status_code in (403, 404) and not shares(a, key)
def test_ST05_nobody_whose_job_doesnt_open_it_is_on_the_list(a, boss):
    lead = as_(a, "Quality lead"); key = a_report(a, lead); t = lead.text(f"/patterns/confirm-release?report={key}"); ids = set(re.findall(r'<option[^>]*value="(EMP-\d+)"', t)); from faith import access; may = {r for r, s in access.RULES.items() if s.get("report")}
    assert ids and {rows(a, "select role from person where person_id = %s", i)[0]["role"] for i in ids} <= may and lead.row["person_id"] not in ids
def test_a_report_saved_from_an_old_page_never_covers_a_newer_one(a, boss):
    lead = as_(a, "Quality lead"); key = a_report(a, lead); u = f"/quality/reports/{key}"; assert "/save" not in lead.text(u); f = form(lead, u + "?m=OM-01T&period=90", f"{key}/save$"); one = send(lead, f, name="The newer name", once="newer-save-0001"); assert one.status_code == 302
    r = send(lead, f, name="An older page's name", once="older-save-0001"); b = seen(a, "select body b from record where source = 'report' and record_key = %s", key)[0]["b"]; assert b["name"] == "The newer name" and "saved version 2 after you opened this" in told(r) and "wasn't put over it" in told(r), told(r)

# ---- ST08, one press does one thing

def test_ST08_the_same_form_twice_is_done_once_and_gets_the_first_answer(a, boss, manager):
    """A hand-over: one press, one message, whatever comes back."""
    line_ = seen(a, "select patient_id p, record_key k from worked_out where source = 'need-line' and branch = 'North' and body->>'state' = 'open' order by 2 limit 1")[0]; pid = line_["p"]; page = f"/patients/{pid}/needs?line={quote(line_['k'], safe='')}"; f = form(manager, page, "/hand-over$"); to = next(v for v in re.findall(r'<option[^>]*value="(EMP-\d+)"', manager.text(page)) if v != manager.row["person_id"]); n = lambda: seen(a, "select count(*) n from record where source = 'message' and patient_id = %s and body->'to'->>'person' = %s", pid, to)[0]["n"]; had = n()
    f["fields"].update(to=to, words="Send it before noon"); r1, r2 = manager.c.post(f["action"], data=f["fields"]), manager.c.post(f["action"], data=f["fields"]); assert n() == had + 1 and told(r2).startswith("That already went through, so nothing was done twice.") and told(r1) in told(r2); key = f["fields"]["once"]; got = manager.get(f"/receipt/{key}").get_json(); assert got["state"] == "done" and got["said"] == told(r1) and got["at"]
    r3 = manager.c.post(f["action"], data=dict(f["fields"], once="another-press-0001")); assert n() == had + 1 and "nothing was sent twice" in told(r3)          # a new page, and the first one still hasn't answered
    t = words_on(manager, "/patterns/recovery"); assert "went through" in t.lower() or "Done" in t; assert as_(a, "RN", "North").get(f"/receipt/{key}").get_json()["state"] == "never came"          # nobody reads somebody else's
def test_ST08_two_presses_in_the_same_moment(a, boss, manager):
    line_ = seen(a, "select patient_id p, record_key k from worked_out where source = 'need-line' and branch = 'North' and body->>'state' = 'open' order by 2 desc limit 1")[0]; pid = line_["p"]; page = f"/patients/{pid}/needs?line={quote(line_['k'], safe='')}"; f = form(manager, page, "/hand-over$"); to = next(v for v in re.findall(r'<option[^>]*value="(EMP-\d+)"', manager.text(page)) if v != manager.row["person_id"]); f["fields"].update(to=to, words="One of these is enough")
    def press(_): q = manager.c.application.test_client(); [q.set_cookie(c.key, c.value) for c in manager.c._cookies.values()]; return q.post(f["action"], data=f["fields"])
    with ThreadPoolExecutor(6) as pool: got = list(pool.map(press, range(6)))
    assert seen(a, "select count(*) n from record where source = 'message' and patient_id = %s and body->>'words' = 'One of these is enough'", pid)[0]["n"] == 1 and sum("nothing was done twice" in told(r) for r in got) == 5
def test_ST08_a_press_that_was_turned_down_may_be_tried_again(a, boss, manager):
    line_ = seen(a, "select patient_id p, record_key k from worked_out where source = 'need-line' and branch = 'North' and body->>'state' = 'open' order by 2 offset 3 limit 1")[0]; page = f"/patients/{line_['p']}/needs?line={quote(line_['k'], safe='')}"; f = form(manager, page, "/in-the-way$"); r = manager.c.post(f["action"], data=dict(f["fields"], way="")); assert list(wrong(r)) == ["way"]; r = manager.c.post(f["action"], data=dict(f["fields"], way="The office is closed today")); assert "twice" not in told(r) and seen(a, "select 1 from record where source = 'need-line' and body::text like '%%The office is closed today%%'")
def test_ST08_shows_only_what_this_person_sent(a, boss, manager, sched):
    assert "Send it before noon" not in words_on(sched, "/patterns/recovery"); t = manager.text("/patterns/recovery"); assert t.count("<h1") <= 1 and "Everything you sent" in t

# ---- the pages people work on say which box (ST04)

def boxes(r): assert r.status_code == 302 and cookie(r, "faith_again") == "1", (r.status_code, told(r)); return set(wrong(r))
def test_the_forms_people_work_in_say_which_box(a, boss, sched, manager):
    """Each one is sent with one thing wrong. The answer names the box, nothing is saved, and the page puts them back in it (the browser test shows that part)."""
    got = {}
    count = lambda: rows(a, "select max(part_id) n from part where source not in ('visit-draft')")[0]["n"]; was = count()
    f = next(x for r in seen(a, "select record_key k from worked_out where source = 'visit-gap' and branch = 'North' and body->>'kind' in ('no word', 'short week') order by 1") for x in Forms(sched.text("/operations/coverage?for=" + quote(r["k"], safe=""))).f if x["action"] == "/operations/gaps/reason"); got["gap"] = boxes(send(sched, f, why=""))
    doc = seen(a, "select record_key k, patient_id p from record where source = 'orders' and branch = 'North' and body->>'signed' is null order by 1 limit 1")[0]; clerk = as_(a, "Orders clerk", None); f = next((x for x in Forms(clerk.text(f"/orders/{doc['k']}")).f if x["action"].endswith("/signed")), None)
    if f: got["signed"] = boxes(send(clerk, f, day="", who="")); got["late"] = boxes(send(clerk, f, day="2026-12-30", who="Dr. Example"))
    bill = as_(a, "Finance lead"); f = form(bill, "/revenue/reversals/new", "/revenue/reversals/record") if bill.get("/revenue/reversals/new").status_code == 200 else None
    if f: got["back"] = boxes(send(bill, f, claim="NOPE"))
    f = form(manager, "/workflows/runs/new", "/workflows/runs/start") if manager.get("/workflows/runs/new").status_code == 200 else None
    if f: got["run"] = boxes(send(manager, f, patient="MU-9999"))
    assert got["gap"] == {"why"} and got.get("signed", {"day"}) == {"day"} and got.get("late", {"day"}) == {"day"} and got.get("back", {"claim"}) == {"claim"} and got.get("run", {"patient"}) == {"patient"}, got; assert count() == was; print("said which box:", got)

# ---- who opens each one

SHOW = dict(ST01="/patterns/queue", ST02="/patterns/search", ST03="/patterns/permissions", ST04="/patterns/validation", ST05="/patterns/confirm-release", ST06="/patterns/edit-conflict", ST08="/patterns/recovery")
def test_every_job_opens_what_it_may_and_nothing_else(a, boss):
    """One of each job, on each page. A page that isn't theirs answers the way a page that isn't there does."""
    from faith import access, web; app = web.make(a["slug"]); roles = [r["role"] for r in rows(a, "select distinct role from person where active and kind = 'person' and login is not null and role <> 'Founder'")]; need = dict(ST04="visit-draft", ST05="report-share", ST06="visit-draft"); got = {}
    for role in roles:
        p = as_(a, role)
        for sid, u in SHOW.items():
            r = p.get(u); may = sid not in need or need[sid] in access.RULES[role]; got[sid] = got.get(sid, 0) + may
            assert r.status_code == (200 if may else r.status_code) and (may or r.status_code in (403, 404)), (role, sid, r.status_code)
            if not may: assert "This view is unavailable" in word(r.get_data(as_text=True)), (role, sid)
            else: t = r.get_data(as_text=True); assert "Traceback" not in t and not re.search(r"\bNone\b ?([,·)]|to\b|at\b|by\b)", word(t)), (role, sid)
    assert got["ST01"] == got["ST02"] == got["ST03"] == got["ST08"] == len(roles) and 0 < got["ST04"] < len(roles) and 0 < got["ST05"] < len(roles); assert app.test_client().get("/patterns/queue").status_code == 302

# ---- the same rules in a real browser, with a line that's slow, that drops and that comes back

@pytest.fixture(scope="module")
def play(a, boss, tmp_path_factory):
    """Runs one scene of states/browser.cjs against a server of its own."""
    with socket.socket() as s: s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
    here = os.path.dirname(os.path.abspath(__file__)); srv = subprocess.Popen([sys.executable, "-m", "faith.serve"], cwd=os.path.join(here, ".."), env=dict(os.environ, FAITH_AGENCY=a["slug"], PORT=str(port), FAITH_HTTP="1"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); root = os.environ.get("NODE_PATH") or subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    def go(scene, **more):
        f = str(tmp_path_factory.mktemp("play") / "setup.json"); open(os.open(f, os.O_CREAT | os.O_WRONLY, 0o600), "w").write(json.dumps(dict(more, port=port, password=a["staff_password"], founder=a["founder_password"]))); r = subprocess.run(["node", os.path.join(here, "states", "browser.cjs"), f, scene], capture_output=True, text=True, timeout=900, env=dict(os.environ, NODE_PATH=root)); os.remove(f)
        assert r.stdout.strip(), r.stderr[-600:]; x = json.loads(r.stdout.strip().splitlines()[-1]); assert "stopped" not in x and not x["errors"], x; return x
    try:
        for _ in range(150):
            try: socket.create_connection(("127.0.0.1", port), 1).close(); break
            except OSError: time.sleep(.2)
        engine.ensure(a, whole=True); yield go
    finally: srv.terminate(); srv.wait(20)

def test_ST01_in_a_browser(a, play, sched):
    """One list is cut off, one is late, and one never comes at all. Reading again keeps the filter, the last good list and where the person was."""
    x = play("lists", login=sched.row["login"], lists=["gaps", "visits"]); assert "Couldn't read this list" in x["failed"] and "That isn't the same as none" in x["failed"] and not re.search(r"No visits waiting|\d open|\d%", x["failed"]) and "1 couldn't be read" in x["told1"]
    assert "A page that broke" not in x["broke"] and "newest try didn't come back" in x["broke"]          # an answer that says it failed isn't shown as a list
    assert "Couldn't read" not in x["back"] and re.search(r"\d+ open", x["back"]) and x["filter"] == x["filterstill"] == "true" and x["asked"] and all(q == "?due=yes" for q in x["asked"])
    assert "Last good reading" in x["old"] and "newest try didn't come back" in x["old"] and x["off"] and set(x["off"]) == {"true"} and x["stayed"] and x["focus"] == x["kept"]          # what's old says so, and nothing can be done from it
    assert len(x["said"]) == 1 and "An old answer" not in x["newest"]          # said once, and a late answer never replaces a newer one
def test_ST02_in_a_browser(a, play, sched):
    last = seen(a, "select body->>'last' l, count(*) n from record where source = 'patients' and branch = 'North' group by 1 having count(*) > 1 order by 1 limit 1")[0]["l"].lower(); far = seen(a, "select record_key k from record where source = 'patients' and branch = 'South' order by 1 limit 1")[0]["k"]
    x = play("find", login=sched.row["login"], page="/operations/schedule", row="tr[data-href], a.btn", q1=last[:2], q2=last[:5], none="zzqx", hidden=far); assert x["quick"] and x["quick"] == x["after"] and all(last[:5] in n.lower() for n in x["quick"]) and x["active"] == "true"          # the slow first answer came later and changed nothing
    assert x["closed"] and x["focus"] == "1" and x["stale"] == 0 and x["same"] and x["role"][1] and x["role"][2] == "search" and x["none"] == x["hidden"]
def test_ST03_in_a_browser(a, play):
    p = seen(a, "select record_key k, (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients' and branch = 'North' and record_key in (select patient_id from record where source = 'visits' and branch = 'North') order by record_key limit 1")[0]; yes = rows(a, "select person_id p from person where role = 'Patient care manager' and branch = 'North' and active order by 1 limit 1")[0]["p"]; no = rows(a, "select person_id p from person where role = 'Scheduler' and branch = 'South' and active order by 1 limit 1")[0]["p"]
    x = play("revoked", yes=yes, no=no, chart=f"/patients/{p['k']}", name=p["n"]); assert x["before"] and x["found"]
    for w in ("after", "backed", "asked"): assert not x[w]["body"] and p["n"] not in x[w]["title"] and p["n"] not in x[w]["kept"] and p["n"] not in x[w]["focus"], (w, x[w])
    assert "cleared=yes" in x["after"]["url"] and not [t for t in x["search"] if p["n"] in t] and x["caches"] == 0
def test_ST04_in_a_browser(a, play, sched):
    vid = change_of(a)[5]; was = facts(a, vid); x = play("fix", login=sched.row["login"], visit=vid, start="11:00", end="12:00"); assert len(x["wrong1"]) == 2 and x["wrong2"] == ["v-way"] or len(x["wrong2"]) == 1, x; assert (x["vals2"]["start"], x["vals2"]["end"]) == ("11:00", "12:00") and x["vals2"]["day"] == x["vals1"]["day"] and x["vals2"]["why"] == x["vals1"]["why"] != "" and x["jump"] == "v-way" and x["tied"][0] == "true" and x["tied"][1]; assert facts(a, vid) == was
def test_ST04_on_the_schedule_in_a_browser(a, play, sched):
    """The day's times on OP05, opened from a button. It comes back open, with the good answers, at the first thing to fix."""
    who = seen(a, "select body->>'staff_id' s from record where source = 'visits' and branch = 'North' and body->>'date' = '2026-06-18' and body->>'status' = 'scheduled' group by 1 having count(*) = 2 order by 1 limit 1")[0]["s"]; ks = ["t_" + r["k"] for r in seen(a, "select record_key k from record where source = 'visits' and body->>'date' = '2026-06-18' and body->>'status' = 'scheduled' and body->>'staff_id' = %s order by 1", who)]
    x = play("wrong", login=sched.row["login"], page="/operations/schedule?day=2026-06-18", open=f'[data-open="times-{who}"]', form=f"#times-{who} form", fill={ks[0]: "09:00", ks[1]: "09:05"}); assert set(x["invalid"]) == set(ks) and x["vals"] == {ks[0]: "09:00", ks[1]: "09:05"} and x["sheet"] == f"times-{who}" and x["jump"] in ks and "overlap" in x["top"], x
def test_ST05_in_a_browser(a, play):
    lead = as_(a, "Quality lead"); key = a_report(a, lead); to = as_(a, "Director of nursing").row["person_id"]; x = play("share", login=lead.row["login"], report=key, to=to); assert x["focus"] == "Cancel" and x["sent"] == 1 and "has it" in x["said"] and len(shares(a, key)) == 1 and x["left"] == 0
def test_ST06_in_a_browser(a, play, sched):
    vid = change_of(a)[7]; x = play("old", login=sched.row["login"], page=f"/communications/visits/{vid}/change", theirs=["13:00", "14:00"], mine=["08:15", "09:15"]); assert x["url"].startswith("/patterns/edit-conflict") and "changed after you opened it" in x["said"] and "What you typed is still here" in x["page"] and "8:15" in x["page"] and facts(a, vid)["planned_start"].endswith("T13:00")
def test_ST08_in_a_browser(a, play, manager):
    """FAITH does the work and the answer never gets back. The page finds out by itself, and the same body sent again does nothing."""
    l = seen(a, "select patient_id p, record_key k from worked_out where source = 'need-line' and branch = 'North' and body->>'state' = 'open' order by 2 offset 8 limit 1")[0]; page = f"/patients/{l['p']}/needs?line={quote(l['k'], safe='')}"; to = next(v for v in re.findall(r'<option[^>]*value="(EMP-\d+)"', manager.text(page)) if v != manager.row["person_id"])
    x = play("dropped", login=manager.row["login"], page=page, open="[data-open=give]", form='form[action$="/hand-over"]', post=f"/patients/{l['p']}/hand-over", fill=dict(to=to, words="The line dropped on this one")); assert x["code"] == 302 and "went through" in x["box"] and seen(a, "select count(*) n from record where source = 'message' and body->>'words' = 'The line dropped on this one'")[0]["n"] == 1 and "went through" in x["recovery"].lower()
def test_HH_691_on_a_nurses_phone_in_a_browser(a, boss, play):
    """The chart goes down at 7:10. The phone holds the day, says how old each fact is, and still opens the visit with no signal at all."""
    boss.post("/clock", day="2026-04-22", time="07:10"); boss.post("/chart-feed", on="")
    try:
        engine.ensure(a); v = seen(a, "select v.patient_id pid, v.body b, p.body f from record v join record p on p.source = 'patients' and p.record_key = v.patient_id where v.source = 'visits' and v.branch = 'North' and v.body->>'date' = '2026-04-22' and v.body->>'role' = 'RN' and v.body->>'status' = 'scheduled' order by v.record_key limit 1")[0]; mine = seen(a, "select v.patient_id pid from record v where v.source = 'visits' and v.body->>'date' = '2026-04-22' and v.body->>'staff_id' = %s", v["b"]["staff_id"])
        x = play("phone", login=rows(a, "select login from person where person_id = %s", v["b"]["staff_id"])[0]["login"]); assert "The chart isn't answering" in x["day"] and "today, 7:10 AM" in x["day"] and f"0 of {len(mine)} visits done" in x["day"]; pid = re.search(r"MU-\d{4}", x["visit"])[0]; f = facts_of(a, pid); assert pid in {r["pid"] for r in mine}
        assert f"Allergies: {f['allergies']}" in x["visit"] or f["allergies"] == "None known" and "llerg" in x["visit"]; assert f["address"] in x["visit"] and len(re.findall(r"[Ll]ast heard ", x["visit"])) >= 3 and re.search("high-risk", x["visit"], re.I)
    finally: boss.post("/chart-feed", on="yes"); boss.post("/clock", day=TUESDAY[0], time=TUESDAY[1])
