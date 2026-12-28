"""Who could make a visit, and what stands in the way. Everything here is counted from the schedule, the days off, the licenses on file and
the offers already out. It lays people side by side and never picks one, because a scheduler and the patient know things a count doesn't."""
from datetime import date, datetime, time, timedelta
from . import store
from .words import short_day

FULL_DAY = 480          # eight hours. How long a workday is at an agency is the agency's own number, and this is a start
MILE = 2.4              # minutes for each mile, which is 25 miles an hour. An estimate, and every page that uses it says so
OPENS, SHUTS = time(8), time(17)
SAME = {"RN": ("RN",), "LPN": ("LPN", "RN"), "PT": ("PT",), "PTA": ("PTA", "PT"), "OT": ("OT",), "COTA": ("COTA", "OT"), "ST": ("ST",), "MSW": ("MSW",), "AIDE": ("AIDE",)}          # who else may make this kind of visit
ROLE = {"SN": "LPN", "PT": "PTA", "OT": "COTA", "ST": "ST", "MSW": "MSW", "AIDE": "AIDE"}          # the least a routine visit asks for, when no visit is on the schedule yet to say

def span(a, b):
    x, y = date.fromisoformat(a), date.fromisoformat(b); return [(x + timedelta(i)).isoformat() for i in range((y - x).days + 1)]
def drive(miles): return round(miles * MILE)
def length(t, took): return took.get(t, (45, 11))[0]
def road(t, took): return drive(took.get(t, (45, 11))[1])
def load(vs, took): return sum(length(b["visit_type"], took) + road(b["visit_type"], took) for b in vs)

def schedule(c, a, b, asof=None):
    """Every visit between two days, as it stood at a moment. Only what this person may see comes back."""
    return [r["body"] for r in c.execute("""select merged(body order by known_at, part_id) body from part where source = 'visits' and known_at <= coalesce(%s, 'infinity'::timestamp) and record_key = any(array(
            select record_key from part where source = 'visits' and day between %s and %s
        )) group by record_key
        having merged(body order by known_at, part_id)->>'date' between %s and %s and merged(body order by known_at, part_id)->>'status' in ('scheduled', 'done')""", (asof, a, b, a, b)).fetchall()]

def usual(c, branch=None):
    """How long each kind of visit has really taken here, and how far the drive was. The middle one of everything made in the last 60 days. With a branch, only its visits, so everybody who may see that branch gets the same answer."""
    rows = c.execute("""select body->>'visit_type' t, percentile_disc(.5) within group (order by extract(epoch from ((body->>'end')::timestamp - (body->>'start')::timestamp)) / 60) m, percentile_disc(.5) within group (order by (body->>'miles')::numeric) mi
        from part where source = 'visits' and body->>'status' = 'done' and body ? 'start' and body ? 'end' and body->>'start' > %s and (%s::text is null or branch = %s) group by 1""", ((c.execute("select now_at from agency_clock").fetchone()["now_at"] - timedelta(60)).date().isoformat(), branch, branch)).fetchall()
    return {r["t"]: (int(r["m"]), float(r["mi"] or 0)) for r in rows}

def off(c, a, b): return {(r["staff_id"], x) for r in (r["body"] for r in store.find(c, "time-off")) for x in span(max(r["from"], a), min(r["to"], b))}

def minutes(t): return int(t[11:13]) * 60 + int(t[14:16])
def when(b):
    """When a visit is or was, in minutes of the day: the real times once it's been made, or else the time somebody planned. None when nobody has picked one."""
    x, y = (b["start"], b.get("end")) if b.get("start") else (b.get("planned_start"), b.get("planned_end")); return (minutes(x), max(minutes(y), minutes(x) + 5)) if x and y and x[:10] == b["date"] else None
def clash(a, b): return a[0] < b[1] and b[0] < a[1]
def crowd(a, s, b, t, took):
    """Whether two visits can't both fit in the times they were given. A two-hour window leaves room for a 45-minute visit, so two windows can share an hour. s and t are the kinds of visit."""
    m, n = min(length(s, took), a[1] - a[0]), min(length(t, took), b[1] - b[0]); return a[0] + m > b[1] - n and b[0] + n > a[1] - m

# why a yes didn't count, in words for whoever gave it
NO = {"not yours": "That offer was made to someone else.", "filled": "Somebody else already took that visit.", "expired": "That offer ran out before the answer came. The visit is still with scheduling.", "changed": "That visit changed after the offer went out, so nothing was saved. Look at it again.", "off": "They have that day off, so nothing was saved.",
      "busy": "They already have a visit at that time, so nothing was saved. The visit is still open.", "license": "There's no license on file that covers that day for them, so nothing was saved. Human resources puts the new one on file.", "left": "They don't make visits here any more, so nothing was saved. The visit is still open.", "accepted": "They already said yes.", "declined": "They already said no.", "withdrawn": "Scheduling took that offer back."}
def at_time(o): return f" at {int(o['start'][11:13]) % 12 or 12}:{o['start'][14:16]} {'AM' if o['start'][11:13] < '12' else 'PM'}" if o.get("start") else ""

def offers(c, **same):
    """Every offer of a visit, as it stands at this moment. One that ran out is over whether or not anybody looked, and so is one for a visit somebody else took."""
    now = c.execute("select now_at from agency_clock").fetchone()["now_at"].isoformat(timespec="minutes"); l = [r["body"] | {"key": r["key"], "patient": r["patient"]} for r in store.find(c, "visit-offer", **same) if r["body"].get("to")]; taken = {r["s"] for r in c.execute("select taken_slots(%s) s", ([o["slot"] for o in l],))}
    for o in l:
        if o["state"] == "offered": o["state"] = "filled" if o["slot"] in taken else "expired" if o["expires"] <= now else "offered"
    return l

def done_by(role, kind): return "ASSIST" if kind == "THERAPY" and role in ("PTA", "COTA") else "THERAPY" if kind == "ASSIST" and role in ("PT", "OT", "ST") else kind          # the same ordered visit has two names in the rule library, one for a therapist and one for an assistant

def put_visit(c, pid, branch, discipline, visit_type, role, staff, on, extra, why):
    """Adds one visit to a patient's schedule. The episode and its day come from the visits already there."""
    last = c.execute("select body from record where source = 'visits' and patient_id = %s and body ? 'day' and body->>'date' <= %s order by body->>'date' desc, record_key desc limit 1", (pid, on)).fetchone(); b = last and last["body"] or {}
    vid = store.new_key("visit", pid); n = (date.fromisoformat(on) - date.fromisoformat(b["date"])).days + int(b["day"]) if b else 1
    store.put(c, "visits", vid, dict(visit_id=vid, patient_id=pid, episode=b.get("episode") or 1, day=n, visit_type=visit_type, also=[], discipline=discipline, role=role, staff_id=staff, date=on, status="scheduled", made_up=True) | extra, pid, branch, why=why); return vid

def settle(c, key, o, said, me, how):
    """What came back about an offer. A yes is checked and taken in the database, so one visit never goes to two people. Returns why not, or None when it's done."""
    now = c.execute("select now_at from agency_clock").fetchone()["now_at"].isoformat(timespec="minutes"); note = dict(answered_at=now, answered_by=me, words=how)
    if said != "yes":
        c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("slot " + o["slot"],)); state = store.get(c, "visit-offer", key)["state"]
        if state != "offered": return state
        store.put(c, "visit-offer", key, dict(note, state="withdrawn" if said == "back" else "declined"), o["patient"], o["branch"], why="Answered an offer"); return None
    if why := c.execute("select take_offer(%s) w", (key,)).fetchone()["w"]: return why
    role = c.execute("select role from person where person_id = %s", (o["to"],)).fetchone()["role"]; up = dict(planned_start=o.get("start"), planned_end=o.get("end"), planned_by=me, planned_at=now)
    store.put(c, "visit-offer", key, dict(note, state="accepted"), o["patient"], o["branch"], why="Took a visit")
    if o.get("visit"): c.execute("select own_visit(%s)", (o["visit"],)); store.put(c, "visits", o["visit"], dict(up, staff_id=o["to"], role=role, visit_type=done_by(role, o["visit_type"]), date=o["day"], moved_from=o.get("from")), o["patient"], o["branch"], why="The visit went to someone else")
    else: put_visit(c, o["patient"], o["branch"], o["discipline"], done_by(role, o["visit_type"]), role, o["to"], o["day"], dict(up, for_gap=o["gap"]), "Took an open visit")
    return None

def no_license(x):
    """Why somebody can't be sent, from what the database says about their license."""
    return f"license ended {short_day(x['expires'])}" if x["expires"] else "no license on file"

class Day:
    """One day's schedule, read once, for as many visits as somebody wants to place on it."""
    def __init__(d, c, day, *, durations=None):
        d.c, d.day = c, day
        d.took = usual(c) if durations is None else durations
        d.on, d.gone = schedule(c, day, day), off(c, day, day)
        d.old = {r["staff_id"]: r for r in c.execute("select * from lapsed(%s)", (day,)).fetchall()}; d.held = [o for o in offers(c, day=day) if o["state"] == "offered"]
        d.folk = c.execute("""select p.person_id id, p.name, p.role, p.branch, r.body->>'skills' skills, r.body->>'languages' languages, r.body->>'territory' territory from person p left join record r on r.source = 'staff' and r.record_key = p.person_id
            where p.kind = 'person' and p.active and p.role = any(%s) order by p.name""", (list(SAME),)).fetchall()
        on = {b["staff_id"] for b in d.on if b["status"] == "scheduled" and b["staff_id"]} - {p["id"] for p in d.folk}          # A: somebody who left, or has another job now, and still has a visit that day
        d.left = {r["id"]: r for r in c.execute("select person_id id, name, role, branch, active from person where person_id = any(%s)", (list(on),)).fetchall()} if on else {}
    def board(d, br):
        """A: everybody whose day belongs on this branch's board: its own people, and whoever left or moved and still has a visit here."""
        mine = [p for p in d.folk if p["branch"] == br]; also = {b["staff_id"] for b in d.on if b["status"] == "scheduled"} - {p["id"] for p in mine}; also &= {r["s"] for r in d.c.execute("select body->>'staff_id' s from record where source = 'visits' and branch = %s and record_key = any(%s)", (br, [b["visit_id"] for b in d.on if b["staff_id"] in also])).fetchall()} if also else set()
        every = {p["id"]: p for p in d.folk} | d.left; return mine + [dict(every[i], left="doesn't work here now" if not every[i].get("active", True) else "has another job now" if i in d.left else f"is in {every[i]['branch']} now") for i in sorted(also) if i in every]
    def of(d, who, but=None): return sorted((b for b in d.on if b["staff_id"] == who and b["visit_id"] != but), key=lambda b: (when(b) or (9999,), b["visit_id"]))

    def able(d, want, skills=(), language=None):
        """Everybody in the branch whose license covers this visit, and how the day looks with it added.
        want: patient, branch, role, visit_type, and start and end once somebody has picked a time. visit and staff_id when it's on the schedule already. slot is what an offer is for: a visit's own number, or the gap's."""
        t = want["visit_type"]; slot = (minutes(want["start"]), minutes(want["end"])) if want.get("start") else None; out = []
        been = {r["s"]: r["n"] for r in d.c.execute("select body->>'staff_id' s, count(*) n from part where source = 'visits' and patient_id = %s and body ? 'staff_id' and record_key in (select record_key from part where source = 'visits' and patient_id = %s and body->>'status' = 'done') group by 1", (want["patient"], want["patient"])).fetchall()}
        for p in d.folk:
            if p["branch"] != want["branch"] or p["role"] not in SAME.get(want["role"], (want["role"],)): continue
            mine = d.of(p["id"], want.get("visit")); wait = [o for o in d.held if o["to"] == p["id"] and o["slot"] != want.get("slot")]; busy = [(*w, b["patient_id"]) for b in mine if (w := when(b))]
            total = load(mine + [dict(visit_type=t)], d.took); hits = [b for b in mine if slot and (w := when(b)) and crowd(w, b["visit_type"], slot, t, d.took)]; near = [o for o in wait if not slot or not o.get("start") or clash((minutes(o["start"]), minutes(o["end"])), slot)]; has = [s for s in skills if s in (p["skills"] or "")]; lic = d.old.get(p["id"])
            result = ("Off that day", "red") if (p["id"], d.day) in d.gone else ("Overlap", "red") if hits else ("On hold", "warn") if near else ("License ended" if lic["expires"] else "No license", "red") if lic else ("Over 8 hours", "warn") if total > FULL_DAY else ("Available", "mint")
            out.append(p | dict(made=been.get(p["id"], 0), visits=mine, waiting=near, busy=busy, minutes=total, road=road(t, d.took), result=result, now=p["id"] == want.get("staff_id"), has=has, lacks=[s for s in skills if s not in has and p["role"] in ("RN", "LPN")], speaks=not language or language == "English" or language in (p["languages"] or ""), license=lic))
        rank = {"Available": 0, "Over 8 hours": 1, "On hold": 2, "License ended": 3, "No license": 3, "Overlap": 4, "Off that day": 5}
        return sorted(out, key=lambda p: (rank[p["result"][0]], not p["speaks"], len(p["lacks"]), -p["made"], p["minutes"], p["name"]))
