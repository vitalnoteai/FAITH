"""Referral offices, promises and openings, counted a second way from the raw records (HH-693, HH-702 to HH-712).
Nothing here reads what FAITH worked out until after the count is done by hand.
# parallel: 3
# last: requests, promises and lessons are written down, and FAITH never takes a record back"""
import glob, html, json, os, re, sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from urllib.parse import unquote
import pytest
sys.path.insert(0, os.path.dirname(__file__))
from conftest import Person
from faith import db, engine, schema, store
DATA = os.path.join(schema.ROOT, "data", "made-up-agency"); t = datetime.fromisoformat; SUMMER = datetime(2026, 7, 15, 12, 0)
def raw(name): return [json.loads(l) for l in open(f"{DATA}/operations/{name}.jsonl")]
def every(kind): return [json.loads(l) for f in glob.glob(f"{DATA}/patients/*-{kind}.jsonl") for l in open(f)]
def rows(a, sql, *v):
    with db.connect(a, "owner") as c: r = c.execute(sql, v); return r.fetchall() if r.description else None
def made(a, kind): return {r["k"]: r["b"] for r in rows(a, "select record_key k, body b from worked_out where source = %s", kind)}
def text(x): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x)))
def page(p, u): r = p.get(u); assert r.status_code == 200, (u, r.status_code); return r.get_data(as_text=True)
def main_(p, u): return re.split(r"</main>", page(p, u).split("<main", 1)[1])[0]
def told(p, u, **d): r = p.post(u, **d); assert r.status_code in (302, 303), (u, r.status_code); m = re.search(r"faith_said=([^;]*)", " ".join(r.headers.getlist("Set-Cookie"))); return unquote(m[1]) if m else ""
def as_(a, role, branch=None): x = rows(a, "select person_id, login, name from person where role = %s and active and (%s::text is null or branch = %s) order by person_id limit 1", role, branch, branch)[0]; p = Person(a, x["login"], a["staff_password"]); p.id, p.name = x["person_id"], x["name"]; return p
def at(a, when): rows(a, "update agency_clock set now_at = %s", when); engine.ensure(a, whole=True)
def monday(d): return d - timedelta(d.weekday())
REPS = ("North", "South", "East", "West"); FAITH = "FAITH-ENGINE"

@pytest.fixture(scope="module", autouse=True)
def summer(a):
    top = rows(a, "select max(batch_id) b from batch")[0]["b"]; was = rows(a, "select now_at from agency_clock")[0]["now_at"]; at(a, SUMMER); yield
    rows(a, "update agency_clock set now_at = %s", was); rows(a, "delete from part where batch_id > %s", top); rows(a, "update worked_state set version = 'none'")
@pytest.fixture(scope="module")
def reps(a): return {b: as_(a, "Business development", b) for b in REPS}

# ---- The day's referrals (HH-702)

def by_hand(now):
    """Each referral that had come in by then, and what became of it, from the referral list and the visits."""
    first = {}; out = []
    for v in every("visits"):
        if v["visit_type"] in ("SOC", "NOT_ADMITTED") and v["status"] == "done" and t(v["start"]) <= now: first.setdefault(v["patient_id"], t(v["start"]))
    for r in raw("referrals"):
        got = t(r["received_at"])
        if got > now: continue
        if r["ordered_start"]: due = t(r["ordered_start"] + "T23:59")
        elif r["home_on"] and r["home_on"] > r["received_at"][:10]: due = t(r["home_on"] + "T23:59") + timedelta(2)
        else: due = got + timedelta(hours=48)
        seen = first.get(r["patient_id"]); yes = r["decision"] != "Declined" and t(r["decided_at"]) <= now; no = r["decision"] == "Declined" and t(r["decided_at"]) <= now
        out.append(dict(id=r["referral_id"], branch=r["branch"], office=r["office_id"], day=got.date(), accepted=yes, declined=no, waiting=not yes and not no, soon=bool(yes and seen and seen <= due), late=bool(yes and (seen or now) > due)))
    return out
def test_HH_702_five_days_match_a_hand_count_for_every_branch_and_office(a):
    l = by_hand(SUMMER); boss = as_(a, "Administrator"); busy = Counter(x["day"] for x in l if x["day"] < date(2026, 7, 13)); days = [d for d, _ in sorted(busy.items(), key=lambda x: (-x[1], x[0]))[:4]] + [SUMMER.date()]; looked = 0
    def read(tr): return [text(x).strip() for x in re.findall(r"<td.*?</td>", tr, re.S)]
    def want(m): return [len(m), sum(x["accepted"] for x in m), sum(x["declined"] for x in m), sum(x["waiting"] for x in m), sum(x["soon"] for x in m), sum(x["late"] for x in m)]
    for d in days:
        t_ = main_(boss, f"/partners/days?day={d}"); mine = [x for x in l if x["day"] == d]
        for b in REPS:
            tr = next(r for r in t_.split("<tr")[1:] if text("<" + r).strip().startswith(b) or f">{b}<" in r); got = read(tr)[1:]; assert [int(re.match(r"\d+", x)[0]) for x in got] == want([x for x in mine if x["branch"] == b]), (d, b, got); looked += 1
            u = main_(boss, f"/partners/days?day={d}&branch={b}")
            for o in {x["office"] for x in mine if x["branch"] == b}:
                tr = next(r for r in u.split("<tr")[1:] if f"office={o}" in r); assert [int(re.match(r"\d+", x)[0]) for x in read(tr)[1:]] == want([x for x in mine if x["branch"] == b and x["office"] == o]), (d, b, o); looked += 1
    assert looked >= 40; print(looked, "rows by hand")
def test_HH_702_it_opens_to_the_office_and_the_referral_and_a_rep_never_gets_a_name(a, reps):
    x = next(x for x in by_hand(SUMMER) if x["day"] == date(2026, 6, 15)); u = f"/partners/days?day={x['day']}&branch={x['branch']}&office={x['office']}"; who = {p["patient_id"]: f"{p['first']} {p['last']}" for p in every("patients")}; pid = "MU-" + x["id"][-4:]
    assert who[pid] in main_(as_(a, "Intake nurse", x["branch"]), u); t_ = main_(reps[x["branch"]], u); assert who[pid] not in t_ and x["id"] in t_

# ---- Two halves, never one grade (HH-693, HH-703, HH-704)

def test_HH_693_no_patient_shows_on_any_office_page_a_week_before_a_referral(a, reps):
    """The clock goes back to a week before the next referral, and every office page is opened by its own rep."""
    at(a, datetime(2026, 5, 25, 9, 0)); names = {f"{p['first']} {p['last']}" for p in every("patients")}; lasts = Counter(p["last"] for p in every("patients")); staff = {w for s in glob.glob(f"{DATA}/agency/*.jsonl") for l in open(s) for w in re.findall(r"\w+", l)} | {w for r in rows(a, "select body b from record where source in ('referral-offices', 'doctors', 'physicians')") for w in re.findall(r"\w+", json.dumps(r["b"]))}; odd = {n for n in lasts if n not in staff}; n = soon = 0
    try:
        for o in rows(a, "select record_key k, branch b from record where source = 'referral-offices' order by 1"):
            soon += any(r["office_id"] == o["k"] and "2026-06-01" <= r["received_at"][:10] <= "2026-06-05" for r in raw("referrals"))
            for u in (f"/partners/{o['k']}", f"/partners/{o['k']}/promises", "/partners/openings"): t_ = text("<main" + main_(reps[o["b"]], u)); assert not [x for x in names if x in t_], u; assert not set(re.findall(r"\w+", t_)) & odd, (u, set(re.findall(r"\w+", t_)) & odd); assert not re.search(r"\bMU-\d{4}\b(?<!RFL-MU-\d{4})", t_), (o["k"], u); n += 1
            assert "Really open this week" in text(main_(reps[o["b"]], f"/partners/{o['k']}"))
    finally: at(a, SUMMER)
    assert n >= 60 and soon >= 10; print(soon, 'of these offices sent a patient the week after')
def test_HH_703_704_two_halves_no_score_and_no_share_under_twenty(a, reps):
    done = Counter(); offices = {r["referral_id"][-4:]: r["office_id"] for r in raw("referrals")}; P = made(a, "partner"); few = 0
    for k, b in made(a, "episode-goal").items():
        if b["ended"]: done[offices[b.get("patient", k)[3:7]]] += 1
    for k, b in P.items():
        t_ = text(main_(reps[b["branch"]], f"/partners/{k}")); assert "What the office sends. It says nothing about how anyone did." in t_ and not re.search(r"\b(score|grade|rating|stars?|rank|quality index)\b", t_.replace("scored at both ends", ""), re.I), k
        assert not re.search(r"(doctor|physician)'?s? patients (fail|did badly)", t_); half = t_.split("The patients", 1)[1].split("One thing to ask for", 1)[0]
        if b["episodes"]["finished"] < 20: few += 1; assert "No share yet" in half and "%" not in half and "points" not in half, k
        else: assert "Patients like these" in half
        assert b["packet"]["arrived"] == sum(r["office_id"] == k and r["received_at"] <= SUMMER.isoformat() for r in raw("referrals"))
    assert few >= 5; print(few, "offices under twenty")

# ---- One fix, a month later (HH-705)

def test_HH_705_one_request_and_the_same_count_a_month_later(a, reps):
    at(a, datetime(2026, 5, 25, 9, 0)); P = made(a, "partner"); k, b = next((k, b) for k, b in sorted(P.items(), key=lambda x: -(x[1]["one_fix"] or {"count": 0})["count"]) if b["one_fix"]); rep = reps[b["branch"]]; fix = b["one_fix"]
    try:
        assert "Look again" in told(rep, f"/partners/{k}/fix", ask="Please send it every time.", what="something nobody counted"); assert "isn't sent until" in told(rep, f"/partners/{k}/fix", ask=fix["ask"], what=fix["what"]); assert "One at a time" in told(rep, f"/partners/{k}/fix", ask=fix["ask"], what=fix["what"])
        key = next(r["k"] for r in rows(a, "select record_key k from record where source = 'partner-fix'")); assert "Not sent yet" in text(main_(rep, f"/partners/{k}")); assert "30 days" in told(rep, f"/partners/{k}/fix/{key}/sent", how="Phone")
        other = reps[next(x for x in REPS if x != b["branch"])]; assert other.get(f"/partners/{k}").status_code == 404 and other.post(f"/partners/{k}/fix", ask=fix["ask"], what=fix["what"]).status_code == 404 and other.post(f"/partners/{k}/fix/{key}/drop").status_code == 404
        later = datetime(2026, 6, 24, 9, 0); at(a, later); f = made(a, "partner")[k]["fixes"][-1]; since = [r for r in raw("referrals") if r["office_id"] == k and "2026-05-25T09:00" < r["received_at"] <= later.isoformat()]; assert f["of_after"] == len(since) and f["after"] <= f["of_after"] and f["before"] == fix["count"] and f["of"] == fix["of"]
        was, now = fix["count"] / fix["of"], f["after"] / max(1, len(since)); word = "too few" if len(since) < 5 else "worked" if now <= was / 2 else "helped some" if now < was else "didn't help"; assert f["state"] == word; t_ = text(main_(rep, f"/partners/{k}")); assert f["says"] in t_; print(k, f["says"])
    finally: at(a, SUMMER)

# ---- One line both leads read (HH-706, HH-707)

def empty_promises(now):
    room = {}
    for r in raw("open-capacity"): room[r["branch"], r["discipline"], r["week_of"]] = r["openings_for_new_patients"]
    where = {r["referral_id"]: r for r in raw("referrals")}; return [p for p in raw("promises") if where[p["referral_id"]]["received_at"] <= now.isoformat() and any(room.get((where[p["referral_id"]]["branch"], d, monday(date.fromisoformat(p["promised_start"])).isoformat())) == 0 for d in p["disciplines"])]
def test_HH_706_both_leads_read_the_same_line_for_every_empty_promise(a, reps):
    l = empty_promises(SUMMER); assert len(l) == 33; where = {r["referral_id"]: r for r in raw("referrals")}; care = {b: as_(a, "Patient care manager", b) for b in REPS}; every_ = made(a, "promise-line")
    for p in l:
        r = where[p["referral_id"]]; u = f"/partners/{r['office_id']}/promises/{p['referral_id']}"; x, y = (text(re.sub(r"<(form|dialog|button)\b.*?</\1>", " ", main_(w[r["branch"]], u), flags=re.S)) for w in (reps, care)); assert x == y and len(x) > 300, p["referral_id"]; b = every_[p["referral_id"]]; assert b["no_staff"] and any("nobody open" in s for s in b["sales"])
    assert {k for k, b in every_.items() if b["no_staff"]} == {p["referral_id"] for p in l}; late = {x["id"] for x in by_hand(SUMMER) if x["late"]}; assert len(late) >= 5 and late <= {k for k, b in every_.items() if any("first visit" in s.lower() for s in b["care"])}; print(len(late), "late first visits on the care side")
def test_HH_706_a_no_with_no_reason_shows_on_the_care_side(a):
    r = next(r for r in raw("referrals") if r["decision"] == "Declined" and r["received_at"] < "2026-07-01")
    with db.as_person(a, FAITH) as c: store.put(c, "referrals", r["referral_id"], dict(decline_reason=""), r["patient_id"], r["branch"], why="The reason was left blank")
    engine.ensure(a, whole=True); b = made(a, "promise-line")[r["referral_id"]]; assert "Declined with no reason written down" in b["care"]
def test_HH_707_a_week_with_nobody_open_offers_the_first_real_opening(a, reps):
    room = {(r["branch"], r["discipline"], r["week_of"]): r["openings_for_new_patients"] for r in raw("open-capacity")}; found = 0
    for now in (datetime(2026, 5, 11, 9, 0), datetime(2026, 5, 25, 9, 0)):
        at(a, now); said_ = {(b["branch"], b["discipline"], b["week"]): b["open"] - b["promised_since"] for b in made(a, "opening").values()}
        for (b, d, w), n in sorted(said_.items()):
            if room.get((b, d, w)) != 0: continue
            t_ = text(main_(reps[b], f"/partners/openings?branch={b}&day={max(w, now.date().isoformat())}&need={d}")); later = min((x for (b2, d2, x), m in said_.items() if (b2, d2) == (b, d) and x > w and m > 0), default=None); assert "is open that week" in t_ and "Promise this start" in t_ and "nothing to promise" in main_(reps[b], f"/partners/openings?branch={b}&day={max(w, now.date().isoformat())}&need={d}"); found += 1
            assert (f"The first real opening is the week of {date.fromisoformat(later):%b} {date.fromisoformat(later).day}" in t_) if later else "nothing to offer" in t_ and re.search(r"Ask \w+ \w+, 555-\d{4}", t_), (b, d, w, later)
        t_ = text(main_(reps["North"], "/partners/openings?branch=North&day=2026-12-01&need=PT")); assert "Can't tell" in t_ and re.search(r"Ask \w+ \w+, [\d-]{8,}", t_)
    at(a, SUMMER); assert found; print(found, "weeks with nobody open")
def test_HH_707_nobody_can_promise_a_week_with_nobody_open(a, reps):
    at(a, datetime(2026, 5, 25, 9, 0)); said_ = [b for b in made(a, "opening").values()]; none = next(b for b in said_ if b["open"] - b["promised_since"] <= 0); wait = [k for k, b in made(a, "promise-line").items() if b["branch"] == none["branch"] and not b["promised"] and not b["started"]]
    day = max(none["week"], "2026-05-26"); n = len(rows(a, "select 1 from part where source = 'promises'")); assert "Nobody is open" in told(reps[none["branch"]], "/partners/openings/promise", branch=none["branch"], day=day, need=none["discipline"], referral=wait[0]) if wait else True; assert len(rows(a, "select 1 from part where source = 'promises'")) == n; at(a, SUMMER)

# ---- Nothing of value beside a partner (HH-708)

VALUE = re.compile(r"gift|meal|lunch|dinner|payment|paid|bonus|commission|favor|incentive|reward|dollar|price|entertain|sponsor", re.I)
def test_HH_708_no_field_could_hold_a_gift_a_payment_or_a_bonus(a, reps):
    """Every field FAITH keeps or works out beside a partner, found in the records themselves and in the forms on every partner page."""
    kinds = ("partner", "partner-fix", "partner-call", "partner-week", "partner-five", "promise-line", "referral-line", "promises", "referral-offices", "office-visits-by-business-development", "opening", "open-capacity", "acceptance", "loop-line", "loop-lesson"); seen = set()
    def walk(x, path=()):
        if isinstance(x, dict): [seen.add(k) or walk(v, path + (k,)) for k, v in x.items()]
        elif isinstance(x, list): [walk(v, path) for v in x]
    for r in rows(a, "select body from part where source = any(%s) union all select body from worked_out where source = any(%s)", list(kinds), list(kinds)): walk(r["body"])
    bad = {k for k in seen if VALUE.search(str(k))}; assert len(seen) > 60 and not bad, bad; forms = set()
    for k, b in list(made(a, "partner").items())[:6]:
        for u in (f"/partners/{k}", f"/partners/{k}/promises"): forms |= set(re.findall(r'name="([^"]+)"', page(reps[b["branch"]], u)))
    assert not {x for x in forms if VALUE.search(x)}; k, b = next((k, b) for k, b in made(a, "partner").items() if b["one_fix"]); told(reps[b["branch"]], f"/partners/{k}/fix", ask=b["one_fix"]["ask"], what=b["one_fix"]["what"], gift="lunch for the desk", bonus="50"); got = rows(a, "select body from part where source = 'partner-fix' order by part_id desc limit 1")[0]["body"]; assert not VALUE.search(json.dumps(sorted(got)))

# ---- Is anyone being turned away? (HH-709)

def test_HH_709_ten_noes_in_a_row_reach_the_administrator_and_compliance(a):
    """The sickest group is the reason for care where patients usually lose the most. Ten in a row are declined, and nothing else changes."""
    assert not [k for k, b in made(a, "acceptance").items() if b["dropped"]]; seats = {r: as_(a, r) for r in ("Administrator", "Compliance lead")}; assert all("fewer are being accepted" not in text(page(p, "/operations/tasks")) + text(page(p, "/notifications")) for p in seats.values())
    assert made(a, "acceptance")["How sick:Usually loses ground"]["lately"]["decided"] >= 10; came = made(a, "referral-line"); info = {r["referral_id"]: r for r in raw("referrals")}
    mine = sorted((k for k, x in came.items() if x["status"] == "accepted" and loses(a, info[k]["reason"])), key=lambda k: came[k]["came"])[-10:]; assert len(mine) == 10 and min(came[k]["came"] for k in mine) >= "2026-06-15"
    with db.as_person(a, FAITH) as c:
        for k in mine: store.put(c, "referrals", k, dict(decision="Declined", decided_at="2026-07-15T09:00", decline_reason="We can't take this one", first_visit=None), info[k]["patient_id"], info[k]["branch"], why="Declined")
    engine.ensure(a, whole=True); W = made(a, "acceptance"); assert W["How sick:Usually loses ground"]["dropped"] and set(mine) <= set(W["How sick:Usually loses ground"]["declined"])
    for role, p in seats.items(): t_ = text(page(p, "/notifications")); assert "Usually loses ground: fewer are being accepted" in t_, role; t_ = text(main_(p, "/quality/acceptance")); assert "This check last ran Jul 15" in t_ and "Usually loses ground" in t_
    assert as_(a, "Business development", "North").get("/quality/acceptance").status_code == 403
SICK = {}
def loses(a, reason):
    """Whether patients who come for this reason usually lose ground, worked out here from the ten-item totals at both ends of every finished episode."""
    if not SICK:
        why = {r["patient_id"]: r["reason"] for r in raw("referrals")}; ended = {k for k, b in made(a, "episode-goal").items() if b["ended"]}; d = defaultdict(list)
        for r in rows(a, "select patient_id p, record_key k, body b from worked_out where source = 'function'"):
            s, e = (r["b"].get("start") or {}).get("total"), (r["b"].get("end") or {}).get("total")
            if r["k"] in ended and s is not None and e is not None: d[why[r["p"]]].append(e - s)
        SICK.update({w: len(l) >= 5 and sum(l) / len(l) < -1 for w, l in d.items()})
    return SICK.get(reason, False)

# ---- The week's five (HH-710)

def test_HH_710_ten_weeks_of_the_right_five_and_whether_the_change_worked(a, reps):
    """The order is worked out here from the promises, the visits and the openings. Only the count of missing pages comes from FAITH's own reading of the packets, and it only breaks ties."""
    first = {}; room = {(r["branch"], r["discipline"], r["week_of"]): r["openings_for_new_patients"] for r in raw("open-capacity")}; R = {r["referral_id"]: r for r in raw("referrals")}; every_ = made(a, "promise-line"); weeks = defaultdict(list)
    for v in every("visits"):
        if v["visit_type"] in ("SOC", "NOT_ADMITTED") and v["status"] == "done" and t(v["start"]) <= SUMMER: first.setdefault(v["patient_id"], t(v["start"]).date())
    for p in raw("promises"):
        r = R[p["referral_id"]]; start = date.fromisoformat(p["promised_start"]); w = monday(start)
        if t(r["received_at"]) > SUMMER: continue
        seen = first.get(p["patient_id"]); never = not seen and r["decision"] != "Accepted"; days = abs((seen - start).days) if seen else 0; empty = any(room.get((r["branch"], d, w.isoformat())) == 0 for d in p["disciplines"]); short = every_[p["referral_id"]]["apart"]["missing"]
        weeks[r["branch"], w].append(((-never, -days, -empty, -short, p["referral_id"]), any((never, days, empty, short)), dict(never=never, late=bool(seen and seen > start), empty=empty, short=short > 0)))
    five = made(a, "partner-five"); last = monday(SUMMER.date()) - timedelta(7); looked = 0
    for b in REPS:
        for i in range(10):
            w = last - timedelta(7 * i); l = sorted(weeks[b, w]); got = five[f"{b}:{w}"]; assert [x["referral"] for x in got["five"]] == [k[4] for k, off, _ in l if off][:5], (b, w); assert {x: got["counts"][x] for x in ("never", "late", "empty", "short")} == {x: sum(c[x] for *_, c in l) for x in ("never", "late", "empty", "short")}, (b, w); looked += 1
    assert looked == 40; rep, lead = reps["North"], as_(a, "Patient care manager", "North"); w = last - timedelta(7); u = f"/partners/five?branch=North&week={w}"; assert re.findall(r"RFL-MU-\d{4}", main_(rep, u)) == re.findall(r"RFL-MU-\d{4}", main_(lead, u))
    d = dict(branch="North", week=w.isoformat()); assert "your yes" in told(rep, "/partners/five/change", change="Ask for the medicine list before a day is promised", counts="short", **d); assert "Your side already" in told(rep, "/partners/five/yes", **d) and "Waiting on the other lead" in text(main_(rep, u)); assert "Agreed by both" in told(lead, "/partners/five/yes", **d)
    was, now = (sum(c["short"] for *_, c in weeks["North", x]) for x in (w, last)); t_ = text(main_(rep, f"/partners/five?branch=North&week={last}")); assert t_.index("Last week's change") < t_.index("Week of") and f"{was} of {len(weeks['North', w])} that week, {now} of {len(weeks['North', last])} the week after" in t_ and ("Fewer." if now < was else "No change." if now == was else "More.") in t_

# ---- The record beside the care (HH-711)

def test_HH_711_four_groups_by_hand_for_one_branch_and_nothing_joins_them(a):
    """North. A record is whole when the packet was whole, every visit has a note signed and every order is signed. The care went well when nobody went to the hospital without a plan to or died, and function did as well as three in four patients like them."""
    now = SUMMER.isoformat(); R = {r["patient_id"]: r for r in raw("referrals")}; short = {k[-7:]: b["apart"]["missing"] > 0 for k, b in made(a, "promise-line").items()}; goals = {k: b for k, b in made(a, "episode-goal").items() if b["ended"]}; fn = made(a, "function"); after = defaultdict(list); stays = defaultdict(list); bad_paper = defaultdict(bool)
    note = {d["visit_id"]: d for d in every("documents") if (d.get("kind") or "").startswith("Visit note") and d.get("visit_id") and d["known_at"] <= now}
    for v in every("visits"):
        if v["status"] == "done" and v["start"] <= now: n = note.get(v["visit_id"]); bad_paper[v["patient_id"]] |= not n or not n.get("signed_at") or n["signed_at"] > now
    for o in rows(a, "select patient_id p, body b from record where source = 'orders'"): bad_paper[o["p"]] |= not o["b"].get("signed") or o["b"]["signed"] > now
    for x in rows(a, "select patient_id p, body b from record where source = 'hospital-stays'"): stays[x["p"]].append(x["b"])
    for x in rows(a, "select patient_id p, body b from record where source = 'after-discharge'"): after[x["p"]].append(x["b"])
    ends = []
    for k, b in goals.items():
        p = k.split("-E")[0]; s, e = (fn[k].get("start") or {}).get("total"), (fn[k].get("end") or {}).get("total"); until = (date.fromisoformat(b["ended"]) + timedelta(31)).isoformat()
        worse = b["ending"] != "the patient was discharged" or any(b["started"] <= x["from"][:10] <= until and x["kind"] != "Observation" for x in stays[p]) or any(x["discharged"] == b["ended"] and x["unplanned_hospital_stay"] and x["unplanned_hospital_stay"] <= now for x in after[p]); ends.append(dict(k=k, p=p, why=R[p]["reason"], bad=worse, ch=e - s if s is not None and e is not None else None))
    want = {}
    for x in ends:
        if R[x["p"]]["branch"] != "North": continue
        like = sorted(y["ch"] for y in ends if y["why"] == x["why"] and y["k"] != x["k"] and y["ch"] is not None); good = False if x["bad"] else None if x["ch"] is None or len(like) < 8 else x["ch"] >= like[len(like) // 4]; whole = not short[x["p"]] and not bad_paper[x["p"]]
        want[x["k"]] = None if good is None else {(True, True): "Learn from it", (True, False): "Look at the care", (False, True): "Fix the record", (False, False): "Look at both, care first"}[whole, good]
    got = {k: b["group"] for k, b in made(a, "paper-group").items() if R[b["patient"]]["branch"] == "North"}; assert set(got) == set(want) and len(want) >= 40; off = {k: (want[k], got[k]) for k in want if want[k] != got[k]}; assert not off, (len(off), list(off.items())[:8]); print(Counter(want.values()))
    t_ = text(main_(as_(a, "Quality lead"), "/quality/paper?branch=North")); assert "never added together" in page(as_(a, "Quality lead"), "/quality/paper") and not re.search(r"\b(overall|combined|total) (score|grade|quality)\b", t_, re.I)
    for n, w in Counter(w for w in want.values() if w).items(): assert n in t_ and re.search(rf"\b{w}\b", t_)

# ---- What each episode taught (HH-712)

def test_HH_712_twenty_lessons_none_unapproved_and_none_names_a_patient_to_the_wrong_office(a, reps):
    boss = as_(a, "Patient care manager", "North"); who = {p["patient_id"]: p for p in every("patients")}; office = {r["patient_id"]: r["office_id"] for r in raw("referrals")}; L = {k: b for k, b in made(a, "loop-line").items()}; assert all(b["state"] == "waiting" for b in L.values()) and not made(a, "taught")
    mine = sorted((k for k, b in L.items() if office[b["patient"]] in {x["k"] for x in rows(a, "select record_key k from record where source = 'referral-offices' and branch = 'North'")} and who[b["patient"]]["branch"] == "North"), key=lambda k: L[k]["ended"], reverse=True)[:20]; assert len(mine) == 20 and all(L[k]["office"] == office[L[k]["patient"]] for k in L)
    for k in mine:
        b, p = L[k], who[L[k]["patient"]]
        for w in (b["change"], b["question"]): assert not re.search(rf"\b({re.escape(p['first'])}|{re.escape(p['last'])})\b", w) and p["patient_id"] not in w and not re.search(r"\d{4}-\d\d-\d\d", w), (k, w)
    k = mine[0]; p = who[L[k]["patient"]]; u = f"/quality/taught/{k}"
    for bad in (p["first"], p["last"], p["patient_id"], "2026-05-02"): assert "Take out the name" in told(boss, u, change=f"Could you send the note for {bad} sooner?", question=L[k]["question"]); assert not rows(a, "select 1 from part where source = 'loop-lesson'")
    for w in (as_(a, "Quality lead"), reps["North"]): assert w.post(u, change=L[k]["change"], question=L[k]["question"]).status_code == 403
    for i, k in enumerate(mine): r = told(boss, f"/quality/taught/{k}" + ("" if i % 4 else "/drop")); assert ("Approved" if i % 4 else "Dropped") in r, (k, r)
    engine.ensure(a, whole=True); L2 = made(a, "loop-line"); assert Counter(L2[k]["state"] for k in mine) == {"approved": 15, "dropped": 5} and all(b["state"] == "waiting" for k, b in L2.items() if k not in mine)
    out = made(a, "taught"); ok = {(L[k]["reason"], L[k]["question"]) for i, k in enumerate(mine) if i % 4}; why = {r["patient_id"]: r["reason"] for r in raw("referrals")}
    for pid, b in out.items():
        assert (why[pid], b["question"]) in ok, pid; about = who[pid]; s = json.dumps(b); assert not any(who[L[k]["patient"]]["last"] in s or L[k]["patient"] in s for k in mine)
    assert "already decided" in told(boss, f"/quality/taught/{mine[1]}"); print(len(out), "new patients whose nurse sees a question")

def test_every_growth_page_opens_before_the_first_referral(a, cody):
    """A new agency has nothing to count yet. The market page used to crash there."""
    at(a, datetime(2025, 1, 6, 9, 0))
    try:
        assert not made(a, "referral-line")
        for u in ("/leadership/markets", "/leadership/markets?month=all&span=month", "/leadership/relationships", "/go/BD01", "/partners/openings", "/go/RDY", "/go/PRF", "/go/BD02", "/go/BD03", "/go/OP10"): r = cody.get(u); assert r.status_code in (200, 302), (u, r.status_code)
    finally: at(a, SUMMER)
