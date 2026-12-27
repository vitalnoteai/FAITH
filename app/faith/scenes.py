"""The eight scenes somebody can start on purpose (specs/25), and the made-up phones that play the clinicians in them.

Each one saves the place first, does something that goes wrong in real life, and leaves FAITH to deal with it. What the page says
afterward is read back from the record, never from what the scene meant to do. Ending one goes back to the saved place, so
everything it wrote is set aside. A made-up phone uses the same door a real one does (field.take), as that clinician, with Cody at
the keyboard, so every rule a real phone meets it meets too."""
import itertools, re, secrets
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timedelta
from flask import g
from psycopg.types.json import Jsonb
from . import access, adapt, ai, db, field, line, outage, people, phones, store
from .adapt import model

KINDS, NOTES, VISITS, CALLS, EIGHT = ("NURSE", "THERAPY", "ASSIST", "AIDE"), 50, 20, 18, 8          # how many notes and visits the requirements ask for. A made-up AI call costs an eighteenth of the limit, which is $5
SAID = dict(SN=["Blood pressure 138/76, pulse 82, breathing 18, temperature 98.2, oxygen 95%", "Lungs clear. No swelling in the legs. The pain is 2 of 10", "Taught the low salt meal plan. She could say back all three points", "Better than last visit. Next visit: check her weight again", "Patient signed"],
    AIDE=["Bath: done, and her hair too", "Patient signed"], any=["Blood pressure 128/72, pulse 78, breathing 16, temperature 98.0, oxygen 97%", "Walked 120 feet with a walker and standby help, 90 feet last week", "Worked on the stairs with one rail and corrected the step pattern", "Progress toward the goal since the last visit. Next: add the porch step", "Patient signed"])
OTHER = ["Blood pressure 122/70, pulse 80, breathing 16, temperature 98.0, oxygen 96%", "Lungs clear. No swelling in the legs. The pain is 4 of 10", *SAID["SN"][2:]]          # what the second device heard
iso = lambda t: t.isoformat(timespec="minutes")

def boss(k): return db.as_person(k.s, g.me["signed_in"])
def running(c): return phones.practice(c).get("scene")
def write(k, **body):
    """Changes the practice sheet. None takes a line off it."""
    with boss(k) as c: line.lock(c, "practice"); c.execute("select set_practice(%s)", (Jsonb({a: b for a, b in {**phones.practice(c), **body}.items() if b is not None}),))
def clock(k, t):
    with boss(k) as c: c.execute("select set_clock(%s)", (t,))
def evening(k):
    """What a phone wrote carries the visit's own time, so the day has to be over before anybody looks at it."""
    with boss(k) as c: now = k.now(c)
    if now.hour < 18: clock(k, now.replace(hour=18, minute=30))

@contextmanager
def being(who):
    """For a moment this request is that clinician, the way Work as someone else does it. The log keeps both names."""
    was = g.me; g.me = {**was, **{f: who[f] for f in ("person_id", "name", "role", "branch")}}
    try: yield
    finally: g.me = was

class Also:
    """The same app with one setting changed, for a scene and nobody else."""
    def __init__(self, k, **s): self._k, self.s = k, {**k.s, **s}
    def __getattr__(self, n): return getattr(self._k, n)

class Phone:
    """A made-up phone in one clinician's pocket. It keeps what's entered, sorts it with the same core the real one runs, and hands it over when it's told there's a signal."""
    def __init__(self, k, who, visit=None, turn=0, name="A made-up phone"):
        self.k, self.who, self.name, self.out, self.mark, self.n = k, who, name, [], "scene-" + secrets.token_hex(4), itertools.count(1); self.when = {}; self.load(visit); self.turn = {i: n + turn for n, i in enumerate([visit] if visit else self.v)}
    def load(self, visit=None):
        with being(self.who), self.k.seen() as c: self.pack = field.pack(self.k, c, visit); self.start = iso(self.k.now(c))
        self.v = {v["id"]: v for v in self.pack["visits"]}
    def at(self, vid, m):
        """Nobody plans a time for most visits, so the first one starts ten minutes from now and each one after it an hour and a quarter later. A scene can say otherwise."""
        if vid in self.when: return (self.when[vid] + timedelta(minutes=m)).isoformat(timespec="seconds")
        now = datetime.fromisoformat(self.start); return (max(now, now.replace(hour=8, minute=30, second=0)) + timedelta(minutes=10 + 75 * self.turn[vid] + m)).isoformat(timespec="seconds")
    def add(self, kind, vid, m, **body): uid = f"{self.mark}-{next(self.n):04}"; self.out.append(dict(uid=uid, kind=kind, visit=vid, at=self.at(vid, m), body=body)); return uid
    def lines(self, vid): return SAID.get(self.v[vid]["discipline"], SAID["any"])
    def enter(self, vid, lines, had=(), m=2): return [*had, *(dict(n=len(had) + i + 1, uid=self.add("entry", vid, m + i, text=t, how="type"), at=self.at(vid, m + i), text=t) for i, t in enumerate(lines))]
    def version(self, vid, entries, m, base=None, whole=False):
        """A version of the note. whole: every part is opened, and a part with nothing in it says why, the way a clinician finishes one."""
        ask = self.v[vid]["ask"]; say = {}
        if whole:
            f = adapt.draft(entries, {}, ask); no = {x["section"]: "Not needed today" for x in f["sections"] if not x["n"]} | ({"interventions": "None today"} if any(x["kind"] == "need" for x in f["left"]) else {}); say = dict(opened={x["section"]: self.at(vid, m) for x in f["sections"]}, **({"not_done": no} if no else {}))
        return self.add("version", vid, m, entries=[dict(n=e["n"], uid=e["uid"]) for e in entries], changes_from=base, decided=say), adapt.draft(entries, say, ask)
    def sign(self, vid, uid, m, checksum): return self.add("sign", vid, m, version=uid, checksum=checksum)
    def make(self, vid, lines=None, long=40):
        """One visit from the door to the signature. Gives back the version that was signed."""
        self.add("arrive", vid, 0); e = self.enter(vid, lines or self.lines(vid)); u, d = self.version(vid, e, long - 10, whole=True); self.sign(vid, u, long - 5, field.checksum(d["lines"])); self.add("leave", vid, long); return u
    def send(self, batch=None):
        with being(self.who): got = field.take(self.k, self.name, self.out if batch is None else batch)
        self.out = [] if batch is None else self.out; return {x["uid"]: x for x in got}

def ahead(k, n, pick=lambda r, who: True, most=None, by=12):
    """Today's visits nobody has made yet: (the visit, whose it is, how many of theirs come before it here). When it's too late in the day or there are too few, it's the next weekday morning."""
    for go in range(4):
        with boss(k) as c:
            now = k.now(c); folk = {p["person_id"]: p for p in c.execute("select person_id, name, role, branch from person where active and kind = 'person'")}
            l = [(r, folk[b["staff_id"]]) for r in people.on_day(c, now.date()) if (b := r["body"])["status"] == "scheduled" and not b.get("arrived") and b["visit_type"] in KINDS and b.get("staff_id") in folk]; before = Counter()
        l = [x for x in l if pick(*x)]
        if len(l) >= n and now.hour < by: k.fresh(); return [(r, w, before.update([w["person_id"]]) or before[w["person_id"]] - 1) for r, w in l[:most or n]]
        day = now + timedelta(days=1)
        while day.weekday() > 4: day += timedelta(days=1)
        clock(k, day.replace(hour=7, minute=30, second=0))
    raise line.Not("There aren't enough visits on the schedule around this day. Move the clock to another week first.")
def why(got, uid): return got[uid].get("why") or ""

# ---- The eight

def chart(k):
    """The clock goes to the vendor's own notice, and the chart stops. First it looks at how that day went, so the made-up clinicians can keep the same hours later."""
    with boss(k) as c: r = c.execute("select body from record where source = 'vendor-notices' and body->>'notice' ~ 'down \\d\\d:\\d\\d to \\d\\d:\\d\\d' order by body->>'date' desc limit 1").fetchone()
    if not r: raise line.Not("The vendor's notice about the chart isn't here on this day. Move the clock past it first.")
    a, z = re.search(r"down (\d\d:\d\d) to (\d\d:\d\d)", r["body"]["notice"]).groups(); day = r["body"]["date"]; long = lambda b: (datetime.fromisoformat(b["end"]) - datetime.fromisoformat(b["start"])).seconds // 60; clock(k, datetime.fromisoformat(f"{day}T{z}"))
    with boss(k) as c:
        on = people.on_day(c, day); hours = [[x["record_key"], b["staff_id"], b["start"], long(b)] for x in on if (b := x["body"])["status"] == "done" and b["visit_type"] in KINDS and b.get("start") and b.get("end") and f"{day}T{a}" < b["start"] and b["end"] < f"{day}T{z}" and long(b) >= 30][:EIGHT]
        mine = Counter(x["body"]["staff_id"] for x in on if x["body"].get("staff_id") and x["body"]["role"] == "RN").most_common(1)
    clock(k, datetime.fromisoformat(f"{day}T{a}"))
    with boss(k) as c: outage.stop(c, g.me["signed_in"])
    return dict(day=day, down=a, back=z, hours=hours, nurse=mine and mine[0][0], step="Finish the day and let the chart answer")
def chart_next(k, got):
    """Eight of the day's visits get made and signed here, two of them seven minutes later than the chart will say. Then the chart is back."""
    with boss(k) as c: folk = {p["person_id"]: p for p in c.execute("select person_id, name, role, branch from person where person_id = any(%s)", ([x[1] for x in got["hours"]],))}
    k.fresh()
    for i, (vid, who, start, long) in enumerate(got["hours"]): p = Phone(k, folk[who], vid); p.when[vid] = datetime.fromisoformat(start) + timedelta(minutes=7 * (i < 2)); p.make(vid, long=long); p.send()
    clock(k, datetime.fromisoformat(f"{got['day']}T{got['back']}"))
    with boss(k) as c: outage.start(k, c, g.me["signed_in"])
    return dict(got, visits=[x[0] for x in got["hours"]], step=None)

def drafter(k):
    """Twenty visits under way with a made-up drafter, which stops before any of them is finished."""
    write(k, drafter="on"); l = []; days = ahead(k, VISITS)
    for r, who, n in days: p = Phone(k, who, vid := r["record_key"], n); p.add("arrive", vid, 0); e = p.enter(vid, p.lines(vid)[:2]); u, _ = p.version(vid, e, 10); l.append((p, vid, e, u, p.pack["drafting"]["says"], p.send()[u]))
    write(k, drafter="stopped"); out = []
    for p, vid, e, u, says, first in l:
        with being(p.who), k.seen() as c: now_says = field.model.SAYS[field.draft_on(k.s, c)]          # what the next pack says
        e = p.enter(vid, p.lines(vid)[2:], e, 12); u2, d = p.version(vid, e, 20, u); got = p.send()[u2]          # stopped, and the visit goes on
        u3, _ = p.version(vid, e, 30, u2, whole=True); last = p.send()[u3]; s = p.sign(vid, u3, 35, last.get("checksum")); p.add("leave", vid, 40); signed = p.send()[s]
        out.append(dict(visit=vid, version=u3, staff=p.who["person_id"], short=len(first.get("short") or ()), stays=len(last.get("short") or ()), asked=len(got.get("left") or ()), same=got.get("left") == d["left"], refused=why({s: signed}, s)))
    evening(k); return dict(visits=out, before=says, after=now_says)

def two(k):
    """One visit written on a phone and on a tablet, neither with a signal."""
    r, who, _ = ahead(k, 1, lambda r, who: who["role"] == "RN" and r["body"]["visit_type"] == "NURSE")[0]; vid = r["record_key"]; a, b = Phone(k, who, vid, name="Phone"), Phone(k, who, vid, name="Tablet"); u = []
    for p, lines in ((a, SAID["SN"]), (b, OTHER)): p.add("arrive", vid, 0); v, d = p.version(vid, p.enter(vid, lines), 30, whole=True); u.append(v)
    a.send(); b.send(); s = b.sign(vid, u[1], 35, field.checksum(d["lines"])); no = why(b.send(), s)
    with boss(k) as c: m = c.execute("select person_id, name, role, branch from person where role = 'Patient care manager' and branch = %s and active order by person_id limit 1", (who["branch"],)).fetchone()
    uid = b.add("pick", vid, 36, version=u[1]); batch, b.out = b.out, []
    with being(m): theirs = why({x["uid"]: x for x in field.take(k, "A desk", batch)}, uid)
    evening(k); return dict(visit=vid, patient=r["patient_id"], staff=who["person_id"], versions=u, sign=no, manager=m["name"], pick=theirs)

def day(k):
    """One West clinician's whole day with no signal, and then all of it at once. The same pile goes twice, the way it does when the first answer never got back."""
    west = ahead(k, 12, lambda r, w: w["branch"] == "West" and w["role"] != "AIDE", 400, by=9); most = Counter(w["person_id"] for r, w, _ in west).most_common(1)[0][0]; who = next(w for r, w, _ in west if w["person_id"] == most)
    p = Phone(k, who); ids = [v["id"] for v in p.pack["visits"] if v["type"] in KINDS and v["status"] == "scheduled" and not v["arrived"] and v["may_open"]]; signed = {i: p.make(i) for i in ids}; batch = list(p.out); first = p.send(); again = p.send(batch)
    evening(k); return dict(staff=who["person_id"], visits=[[i, u] for i, u in signed.items()], sent=len(batch), kept=sum(x["state"] == "kept" for x in first.values()), lost=[x["why"] for x in first.values() if x["state"] == "refused"][:5], twice=sum(x["state"] == "already here" for x in again.values()), left=len(p.pack["visits"]) - len(ids))

def route(k):
    """Fifty signed notes on their way to the chart, which stops taking them after the twenty-fifth."""
    on, notes = Also(k, chart_route="approved connection"), []
    for i, (r, who, n) in enumerate(ahead(k, NOTES)):
        if i == NOTES // 2: write(k, route_down=True)
        p = Phone(on, who, r["record_key"], n); notes.append([p.make(r["record_key"]), r["record_key"], who["person_id"]]); p.send()
    evening(k); return dict(notes=notes, step="Open the way in again, and send all fifty again")
def route_next(k, got):
    """Every one of the fifty goes again, the ones that arrived too."""
    write(k, route_down=None)
    with boss(k) as c: folk = {p["person_id"]: p for p in c.execute("select person_id, name, role, branch from person where person_id = any(%s)", ([x[2] for x in got["notes"]],))}; now = iso(k.now(c))
    for u, vid, who in got["notes"]:
        with being(folk[who]): field.take(k, "A made-up phone", [dict(uid="scene-" + secrets.token_hex(6), kind="again", visit=vid, at=now, body=dict(version=u))])
    return dict(got, step=None)

def money(k):
    """Made-up AI calls until FAITH refuses one. They're counted under a month of their own, so they never touch the real count."""
    with boss(k) as c: lim = c.execute("select * from ai_limit").fetchone()
    month, cost = "scene " + secrets.token_hex(4), max(.25, round(float(lim["stop_at"]) / CALLS, 2))
    for _ in range(CALLS * 2):
        try: ai.call(k.s, g.me["signed_in"], "A practice scene", "none", cost, lambda: True, month)
        except ai.Stopped: break
    def spent(lines): return ai.call(k.s, g.me["signed_in"], "A practice scene", "none", cost, lambda: lines, month)          # a note written after the stop asks too, and hears no
    e = [dict(n=i + 1, at="", text=t) for i, t in enumerate(SAID["SN"][:2])]; d = adapt.draft(e, {}, dict(type="NURSE", discipline="SN", sections=["vital_signs", "assessment", "interventions"])); n = model.tidy(d, e, spent)
    return dict(month=month, tell=float(lim["tell_at"]), stop=float(lim["stop_at"]), cost=cost, lines=len(n["lines"]), own=sum(not x.get("drafted") for x in n["lines"]), asks=len(n["left"]))

SEATS = [("Pat Example", "5550198811"), ("Sam Example", "5550198822")]
def office(k):
    """A sign-in at each of two offices, and one of them asking for the other's patients."""
    k.fresh(whole=True)
    with boss(k) as c:
        sent = Counter(); whose = {}; whole = c.execute("select count(*) n from record where source = 'patients'").fetchone()["n"]
        for r in store.worked(c, "referral-line"): b = r["body"]; sent[b["office"]] += 1; whose.setdefault(b["office"], set()).add(r["patient"])
        two_ = [o for o, _ in sent.most_common(6) if store.get(c, "referral-offices", o)][:2]; names = {o: store.get(c, "referral-offices", o) for o in two_}
        if len(two_) < 2: raise line.Not("There aren't two offices here yet.")
        seats = []; now = iso(k.now(c)); c.execute("select pg_advisory_xact_lock(hashtext('office seats'))")
        for o, (n, tel) in zip(two_, SEATS): p = c.execute("select invite_office(%s, %s) p", (o, n)).fetchone()["p"]; store.put(c, "partner-seat", p, dict(office=o, name=n, number=tel, by=g.me["signed_in"], by_name="A practice scene", at=now, ended_at=None), branch=names[o]["branch"], why="A practice scene"); seats.append(p)
    a, b = two_; theirs, ours = sorted(whose[b] - whose[a]), whose[a]; tries = []
    with db.as_person(k.s, seats[0]) as c:
        get = lambda s: [r["patient"] for r in c.execute("select * from office(%s)", (s,))]; seen = {s: get(s) for s in access.FAMILY["Office"]}; mine = set(seen["referral-line"])
        tries.append(["Its own patients, on its own page", len(ours), len(mine & ours)]); tries.append([f"Any patient of {names[b]['name']}, on the same page", len(theirs), len({p for l in seen.values() for p in l} & set(theirs))])
        tries.append(["Each of their charts by its number", len(theirs), len({r["p"] for r in c.execute("select distinct patient_id p from part where patient_id = any(%s)", (theirs,))})]); tries.append(["What FAITH worked out about each one", len(theirs), len({r["p"] for r in c.execute("select distinct patient_id p from worked_out where patient_id = any(%s)", (theirs,))})])
        tries.append(["Everybody in the agency, in one go", whole, c.execute("select count(distinct patient_id) n from part where source = 'patients'").fetchone()["n"]])
    return dict(offices=[[o, names[o]["name"].replace(" (made up)", ""), sent[o]] for o in two_], seats=seats, tries=tries, theirs=theirs[:200])

START, NEXT, OVER = dict(chart=chart, drafter=drafter, two=two, day=day, route=route, money=money, office=office), dict(chart=chart_next, route=route_next), {"money"}          # OVER ends by itself

def back(k, s):
    """Everything as it was before the scene."""
    n = 0
    with boss(k) as c:
        for p in (s.get("got") or {}).get("seats") or (): c.execute("select end_office(%s)", (p,))
        c.execute("select pg_advisory_xact_lock(727)"); n = c.execute("select go_to_place(%s) n", (s["place"],)).fetchone()["n"] if s.get("place") else 0
    write(k, scene=None, drafter=None, route_down=None); return n
def start(k, key, name):
    with boss(k) as c:
        if not c.execute("select pg_try_advisory_xact_lock(hashtext('a practice scene')) y").fetchone()["y"]: raise line.Not("A scene is being set up right now. Give it a minute.")
        s = running(c)
        if s and s["key"] not in OVER: raise line.Not("A scene is already running. End that one first.")
        if outage.down(c): raise line.Not("The chart is stopped already. Start it again on the More page first.")
        if c.execute("select is_leaving() x").fetchone()["x"]: raise line.Not("An export of everything is waiting, so nobody can change a record here. Call that off first.")
        now = k.now(c)
        with boss(k) as o: place = None if key in OVER else o.execute("select save_place(%s) n", (f"Before the scene: {name}"[:60],)).fetchone()["n"]          # this one is kept at once, and the lock stays until the scene is ready
        s = dict(key=key, place=place, was=iso(now))
        try: got = START[key](k)
        except BaseException: back(k, s); raise
        write(k, scene=dict(s, got=got)); return got
def go_on(k):
    with boss(k) as c:
        if not c.execute("select pg_try_advisory_xact_lock(hashtext('a practice scene')) y").fetchone()["y"]: raise line.Not("The scene is still busy. Give it a minute.")
        s = running(c)
        if not s or not (s.get("got") or {}).get("step"): raise line.Not("There's no next part to this scene.")
        write(k, scene=dict(s, got=NEXT[s["key"]](k, s["got"])))
def end(k):
    with boss(k) as c:
        if not c.execute("select pg_try_advisory_xact_lock(hashtext('a practice scene')) y").fetchone()["y"]: raise line.Not("The scene is still busy. Give it a minute.")
        s = running(c)
        if not s: raise line.Not("No scene is running.")
        return back(k, s)
