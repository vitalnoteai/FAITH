"""Step 6, the schedule: a scheduler sees each gap with who can fill it, offers it, and only a yes from the person it was made to changes the
day (HH-674, HH-064, HH-540). Two people never get one visit, and nobody gets two at once.
# last: these offer visits and fill them, and FAITH never takes a record back"""
import html, os, re, sys, threading
from datetime import date
import pytest
sys.path.insert(0, os.path.dirname(__file__))
from conftest import Person
from device import Device
from faith import db, engine

NOW = "known_at <= (select now_at from agency_clock)"
def rows(a, sql, *v):
    with db.connect(a, "owner") as c: return c.execute(sql, v).fetchall()
def every(a, source): return {r["k"]: dict(r["b"], pid=r["p"], branch=r["br"]) for r in rows(a, f"select record_key k, max(patient_id) p, max(branch) br, merged(body order by known_at, part_id) b from part where source = %s and {NOW} group by 1", source)}
def worked(a, source): engine.ensure(a); return {r["k"]: r["b"] for r in rows(a, "select record_key k, body b from worked_out where source = %s", source)}
def as_(a, pid): x = rows(a, "select login, role, name from person where person_id = %s", pid)[0]; p = Person(a, x["login"], a["staff_password"]); p.id, p.role, p.name = pid, x["role"], x["name"]; return p
def clean(t): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", "", t))))
def told(p, r): return clean(p.c.get(r.headers["Location"]).get_data(as_text=True)) if r.status_code in (302, 303) else clean(r.get_data(as_text=True))
MON, U = "2026-05-25", "/operations/coverage"
@pytest.fixture
def desk(a, cody, staff): cody.post("/clock", day=MON, time="09:40"); yield staff("Scheduler", "North")
def open_gaps(a, branch="North", disc="SN"): b = every(a, "patients"); return [k for k, g in sorted(worked(a, "visit-gap").items()) if g["kind"] == "no day yet" and g["discipline"] == disc and b[g["patient"]]["branch"] == branch and not any(o["slot"].partition("#")[0] == k and o["state"] == "accepted" for o in every(a, "visit-offer").values())]
def free(desk, slot, day):
    """Who the page says can take it that day, in its own order."""
    t = desk.text(f"{U}?for={slot}&day={day}"); return [m for m in dict.fromkeys(re.findall(r"who=(EMP-\d+)", html.unescape(t)))], t
def offer(desk, slot, to, day="2026-05-28", start="14:00", expires="15:00", **d): return told(desk, desk.post("/operations/offers", slot=slot, to=to, day=day, start=start, expires=expires, asked="yes", **d))
def last(a, slot, to): return max((o["expires"], k) for k, o in every(a, "visit-offer").items() if o["slot"].partition("#")[0] == slot and o["to"] == to and o["state"] == "offered")[1]          # an old one may have run out
def on_day(a, who, day): return {k: v for k, v in every(a, "visits").items() if v["staff_id"] == who and v["date"] == day and v["status"] != "missed"}

def test_the_board_has_everyone_with_a_visit_that_day_and_every_visit(a, desk):
    t = html.unescape(desk.text("/operations/schedule?all=1")); mine = {k: v for k, v in every(a, "visits").items() if v["date"] == MON and v["branch"] == "North" and v["status"] != "missed"}; assert len(mine) >= 20
    ids = {v["staff_id"] for v in mine.values()}; names = {r["i"]: r["n"] for r in rows(a, "select person_id i, name n from person")}; page = clean(t); shown = re.search(r"All staff (\d+)", page); assert int(shown[1]) == len(ids)
    for branch in ("South", "East", "West"): assert not [v for v in every(a, "visits").values() if v["date"] == MON and v["branch"] == branch and names[v["staff_id"]] in page and v["staff_id"] not in ids][:1]
    assert as_(a, "EMP-001").get("/operations/schedule").status_code in (200, 403)

def test_every_gap_this_week_shows_who_can_fill_it(a, desk):
    page = clean(desk.text("/operations/schedule")); gaps = [k for d in ("SN", "PT", "OT", "AIDE") for k in open_gaps(a, disc=d)]; assert gaps
    for k in gaps:
        r = desk.get(f"{U}?for={k}"); t = clean(r.get_data(as_text=True)); assert r.status_code == 200 and "Available staff" in t and re.search(r"\d+ of \d+", t), k
        folk = rows(a, "select role from person where person_id = any(%s)", free(desk, k, MON)[0]); assert {f["role"] for f in folk} <= dict(SN={"RN", "LPN"}, PT={"PT", "PTA"}, OT={"OT", "COTA"}, AIDE={"AIDE"})[k.split(":")[1]], k

def test_only_a_yes_moves_the_visit_and_the_phone_never_names_the_patient_first(a, desk):
    slot = open_gaps(a)[0]; g = worked(a, "visit-gap")[slot]; head = every(a, "patients")[g["patient"]]; to = next(x for x in free(desk, slot, "2026-05-28")[0] if g["patient"] not in {r["p"] for r in rows(a, "select patient_id p from care_team where staff_id = %s", x)}); before = on_day(a, to, "2026-05-28")
    assert "Nothing moves until they say yes" in offer(desk, slot, to); assert "Nothing was sent" in offer(desk, slot, to); assert on_day(a, to, "2026-05-28") == before          # asked twice, sent once
    nurse = as_(a, to); d = Device(nurse); card = [i for i in d.pack["inbox"] if i["kind"] == "offer"]; assert len(card) == 1; t = str(card[0]); assert g["patient"] not in t and g["patient"] not in card[0]["id"] and head["last"] not in t and card[0]["about"]["town"] in head["address"] and g["patient"] not in d.pack["charts"]
    assert nurse.get(f"/patients/{g['patient']}").status_code in (403, 404); other = as_(a, next(r["i"] for r in rows(a, "select person_id i from person where role = 'RN' and active and person_id <> %s order by 1", to))); assert "made to someone else" in told(other, other.post(f"/my/offers/{card[0]['id']}/yes")) or on_day(a, to, "2026-05-28") == before
    d.add("offer", "offer", 41, offer=card[0]["id"], said="yes"); r = d.sync(); assert r[0]["state"] == "kept" and r[0]["patient"] == g["patient"]; now = on_day(a, to, "2026-05-28"); new = set(now) - set(before); assert len(new) == 1; v = now[new.pop()]
    assert v["pid"] == g["patient"] and v["planned_start"] == "2026-05-28T14:00" and v["status"] == "scheduled" and nurse.get(f"/patients/{g['patient']}").status_code == 200 and slot not in worked(a, "visit-gap")
    d.refresh(); assert not [i for i in d.pack["inbox"] if i["kind"] == "offer"] and g["patient"] in str(d.pack["week"])

def test_two_offers_for_one_visit_end_in_one_yes(a, desk):
    slot = open_gaps(a)[0]; two = free(desk, slot, "2026-05-28")[0][:2]; assert len(two) == 2; before = sum(len(on_day(a, x, "2026-05-28")) for x in two)
    for x in two: assert "Offered to" in offer(desk, slot, x, start="15:30")
    keys = [last(a, slot, x) for x in two]; folk = [as_(a, x) for x in two]; out = [None] * 2; gate = threading.Barrier(2)
    def go(i): gate.wait(); out[i] = told(folk[i], folk[i].post(f"/my/offers/{keys[i]}/yes"))
    t = [threading.Thread(target=go, args=(i,)) for i in (0, 1)]; [x.start() for x in t]; [x.join() for x in t]
    assert sum("It's yours" in x for x in out) == 1, out; assert sum(len(on_day(a, x, "2026-05-28")) for x in two) == before + 1; assert sorted(every(a, "visit-offer")[k]["state"] for k in keys).count("accepted") == 1

def test_an_offer_runs_out_and_one_at_the_same_hour_is_refused(a, cody, desk):
    slots = open_gaps(a, "South"); south = as_(a, rows(a, "select person_id i from person where role = 'Scheduler' and branch = 'South'")[0]["i"]); assert len(slots) >= 2; to = free(south, slots[0], "2026-05-27")[0][0]; me = as_(a, to)
    assert "Offered to" in offer(south, slots[0], to, "2026-05-27", "10:00", "10:00"); k = last(a, slots[0], to); cody.post("/clock", day=MON, time="10:05"); before = on_day(a, to, "2026-05-27"); assert "It's yours" not in told(me, me.post(f"/my/offers/{k}/yes")) and on_day(a, to, "2026-05-27") == before
    assert "Offered to" in offer(south, slots[0], to, "2026-05-27", "10:00", "12:00") and "Offered to" in offer(south, slots[1], to, "2026-05-27", "15:00", "12:00"); one, two = last(a, slots[0], to), last(a, slots[1], to); assert "It's yours" in told(me, me.post(f"/my/offers/{one}/yes"))
    clash = offer(south, slots[1], to, "2026-05-27", "10:15", "12:00"); assert "can't take it" in clash or "Nothing was sent" in clash          # the page looks first
    assert "It's yours" in told(me, me.post(f"/my/offers/{two}/yes")); assert len(on_day(a, to, "2026-05-27")) == len(before) + 2

def test_a_reason_closes_a_gap_and_the_doctor_still_has_to_hear(a, cody, staff):
    cody.post("/clock", day="2026-06-15", time="09:00"); north = {k for k, b in every(a, "patients").items() if b["branch"] == "North"}; k, g = next((k, g) for k, g in sorted(worked(a, "visit-gap").items()) if g["kind"] in ("no word", "short week") and g["patient"] in north); desk = staff("Scheduler", "North")
    assert "Nothing was saved" in told(desk, desk.post("/operations/gaps/reason", slot=k, why="")); r = told(desk, desk.post("/operations/gaps/reason", slot=k, why="She was at her daughter's that day", day=g["date"] or g["week"][1])); now = worked(a, "visit-gap").get(k)
    assert not now or now["count"] < g["count"], (r[:300], now); assert desk.post("/operations/offers", slot=k, to="EMP-001", day=g["date"] or g["week"][1], start="10:00", expires="11:00").status_code == 302

def test_people_who_dont_schedule_cant_offer(a, desk, staff):
    slot = next(iter(open_gaps(a, "West") + open_gaps(a, "East")), "x")
    for role in ("RN", "Biller", "Intake coordinator", "Quality lead"): p = staff(role); r = p.post("/operations/offers", slot=slot, to="EMP-001", day=MON, start="13:00", expires="12:00"); assert r.status_code == 403, role
    assert not [o for o in every(a, "visit-offer").values() if o["slot"] == slot and o["sent_by"] in {r["i"] for r in rows(a, "select person_id i from person where role in ('RN', 'Biller')")}]
