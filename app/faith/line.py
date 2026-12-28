"""The patient line at work: writing down, checking, sending, taking in and finding a person. messages.py holds the rules, and phones.py the stand-in companies.

Everything is written down before anything is done about it, so a crash says where it stopped. Each part here says what happened and never what
probably happened: 'made' when there are words, 'sent' when a company gave a receipt, 'delivered' when the company says it landed. Nobody's 'OK' moves it further."""
import re
from collections import defaultdict
from datetime import date, datetime, timedelta
from . import db, messages as m, phones, store, words
from .cover import Day, clash, minutes, when
from .rules.dates import day_end
from .rules.library import NoRule, read

ME = "FAITH-LINE"; PHONE = "555-0142"
NIGHT = (17, 8)          # the office closes at 5 and opens at 8. on-call says who has the hours between
iso = lambda t: t.isoformat(timespec="seconds") if isinstance(t, datetime) else t
clock = lambda t: f"{t:%-I:%M %p}" if isinstance(t, datetime) else ""
class Not(Exception):
    """Why something didn't go, in words for the person who asked. box: the box on the form it's about, when there is one."""
    def __init__(self, words, box=None): super().__init__(words); self.box = box

def agency(s): return re.sub(r"\s*\((?:made up|made-up)\)\s*$", "", s["name"], flags=re.I)
def as_line(s, by=None): return db.as_person(s, ME, by)
def now_of(c): return c.execute("select now_at from agency_clock").fetchone()["now_at"]
def upd(c, source, key, body, why):
    """Adds to a record that's already there, under the same patient."""
    r = c.execute("select patient_id, branch from part where source = %s and record_key = %s order by part_id limit 1", (source, key)).fetchone(); return store.put(c, source, key, body, r and r["patient_id"], r and r["branch"], why=why)
def lock(c, *k): c.execute("select pg_advisory_xact_lock(hashtext(%s))", (" ".join(k),))

# ---- What's known about one patient's line. Read with FAITH's own eyes, because a scheduler can't open a hospital record and still has to be told not to send

def standing(c, pid, now=None):
    """Contact state, number, home or not, and who may speak for the patient. Eight things, each with where it came from (HH-542)."""
    now = now or now_of(c); p = store.get(c, "patients", pid) or {}; mine = store.get(c, "contact", f"contact-{pid}") or {}; helper = store.get(c, "contact", f"contact-{pid}-helper"); kind, moved = phones.number(c, pid)
    stays = [r["body"] for r in store.find(c, "hospital-stays", pid)]; away = next((x for x in stays if (x.get("from") or "") <= f"{now:%Y-%m-%d}" and (not x.get("to") or x["to"] > f"{now:%Y-%m-%d}")), None)
    status = "Died" if str(p.get("status", "")).startswith("Died") or mine.get("state") == "ended" and "died" in str(mine.get("stopped")) else p.get("status") or ""
    state = m.contact_state(status, mine, p.get("texting"), moved, away)
    return dict(patient=pid, first=p.get("first"), last=p.get("last"), branch=p.get("branch"), number=p.get("phone"), kind=kind, registered=p.get("phone_kind"), moved=moved, language=p.get("language") or "English", interpreter=bool(p.get("needs_interpreter")), status=status, state=state, hospital=away, contact=mine, helper=helper, helper_tie=p.get("helper"), may_text=kind != "Landline")

def as_faith(s, pid):
    """The same, read with FAITH's own eyes. A scheduler can't open the phone company's check or a hospital record, and learns only what follows from it."""
    with as_line(s) as f: return standing(f, pid)
def facts(c, pid, e, now, st=None):
    """How things stand this second, for last_check()."""
    st = st or standing(c, pid, now); f = dict(st, covered=covered(c, st["branch"], now)["state"] != "Not covered"); v = e.get("visit")
    if v: b = store.get(c, "visits", v) or {}; l = visit_versions(c, v, pid); f["visit"] = dict(status=b.get("status"), there=bool(b.get("arrived") or b.get("start")), version=l[-1]["n"] if l else None)
    if v and e["kind"] in ("visit", "changed"): f["answered"] = any(y["side"] != "clinician" and y["version"] == e.get("version") and y["may"] == "yes" for y in yeses(c, v, pid))          # somebody may have called while it waited
    if e.get("visits"): f["visits"] = [dict(status=(store.get(c, "visits", x["visit"]) or {}).get("status"), version=l[-1]["n"] if (l := visit_versions(c, x["visit"], pid)) else None, answered=any(y["side"] != "clinician" and y["version"] == x["version"] and y["may"] == "yes" for y in yeses(c, x["visit"], pid))) for x in e["visits"]]
    if e["kind"] == "times": f["times_gone"] = times_gone(c, v, b, (store.get(c, "visit-time", e.get("times_key") or "-") or {}).get("offered") or [])
    if e["kind"] in ("supplies", "supplies-coming"):
        s = [r["body"] for r in store.find(c, "supplies", pid)]; f["on_the_way"] = any(x.get("ordered") and not x.get("arrived") and not x.get("dropped") for x in s); f["ships"] = max((x["ships"] for x in s if x.get("ships")), default=None)
    if e["kind"] == "refill": f["medicines"] = [r["body"]["medicine"] for r in store.find(c, "medicines", pid) if not r["body"].get("stopped")]
    day = f"{now:%Y-%m-%d}"; l = talk(c, pid); last = asked_last(l, now); f["waiting_on"] = last["key"] if last and last["key"] != e.get("key") and not (v and v in dict(asks_about(last["about"]))) else None;          # a newer question about the same visit takes the old one's place
    f["started_today"] = any((x["about"].get("group") == "Routine" and x["about"].get("kind") != "sign-up" and str(x.get("sent_at") or "")[:10] == day and x["about"].get("key") != e.get("key") and not x["about"].get("today") and not (v and v in dict(asks_about(x["about"]))) and not (x["about"].get("kind") == e["kind"] == "visit")) for x in l if x["about"]["direction"] == "Out")
    return f

def times_gone(c, vid, b, offered):
    """Whether any time in an offer stopped being open: the clinician is off, has something else then, or isn't the one going any more."""
    for o in offered:
        D = Day(c, o["start"][:10])
        if o["staff"] != b.get("staff_id") or (o["staff"], D.day) in D.gone or any((w := when(x)) and clash(w, (minutes(o["start"]), minutes(o["end"]))) for x in D.of(o["staff"], vid)): return True
    return False
def visit_versions(c, vid, pid):
    parts = [(r["known_at"], r["body"]) for r in store.history(c, "visits", vid)]
    if not parts: return []
    first = parts[0][0]; home = [(r["known_at"], dict(address=r["body"]["address"])) for r in store.history(c, "patients", pid) if "address" in r["body"]]; start = [(first, home[0][1])] if home else []
    return m.versions(sorted(start + parts + [h for h in home[1:] if h[0] > first], key=lambda x: x[0]))
def talk(c, pid):
    """The whole conversation, oldest first. Two things in the same second keep the order they really came in, which is what seq is for."""
    return sorted((dict(r["body"], key=r["key"]) for r in store.find(c, "conversation", pid)), key=lambda b: (str(b.get("sent_at") or "9"), b["about"].get("seq") or 0, b["key"]))
def seq(c, pid): return c.execute("select said_so_far(%s) n", (pid,)).fetchone()["n"] + 1

# ---- Everything that happens to a message (HH-596, 610)

TIES = ("patient", "organization", "visit", "episode", "employee", "outside party", "conversation", "workflow", "responsibility", "permission", "deadline", "outcome")
def event(c, entry, stage, proof, pid=None, who="FAITH", to=None, channel=None, by=None, at=None, n=None, ties=None, kind="Message", until=None, why="A message moved"):
    """One thing that happened to one message. Its key is the message and the stage, so the same news twice is written once."""
    k = f"{entry}:{stage}" + (f":{n}" if n else ""); now = now_of(c)
    if store.get(c, "communication-event", k) and stage not in ("out of date", "never arrived", "open again"): return k
    return store.put(c, "communication-event", k, dict(event_id=k, thread=entry, stage=stage, from_whom=who, to_whom=to, channel=channel, carried_by=by, happened_at=iso(at or now), heard_at=iso(now), proof=proof, ties={**{t: None for t in TIES}, "patient": pid, "conversation": entry, **(ties or {})}, good_until=until, kind_of_record=kind), pid, why=why)
def events(c, entry): return [r["body"] for r in c.execute("select body from record where source = 'communication-event' and body->>'thread' = %s order by first_known, record_key", (entry,)).fetchall()]

# ---- Sending. A person taps, or it's one of the few that run alone

def compose(s, st, kind, now, visit=None, name=None, **fill):
    """The words and the terms they go out on: when it stops being worth sending, and what has to still be true (HH-613)."""
    row = m.approved_words()[kind]; fill = dict(agency=agency(s), first=st["first"], phone=PHONE, **fill); until = dict([("A day", now + timedelta(days=1)), ("An hour", now + timedelta(hours=1)), ("Ten minutes", now + timedelta(minutes=10)), ("Three days", now + timedelta(days=3))]).get(row["worth_until"])
    about = dict(kind=kind, group=row["group"], action=row["action"], direction="Out", asks=bool(row["asks"]), still_true=[x for x in row["still_true"].split("|") if x], approved_by=row["approved_by"] or None)
    if visit: about.update(visit=visit["id"], version=visit["version"], day=visit["date"], window=visit["window"]); until = until or at_time(visit["start"]) or datetime.fromisoformat(f"{visit['date']}T23:59")
    if visit and not visit["window"] and "{window}" in row["words"]: raise Not("Pick a time for this visit first. A text has to say when somebody's coming.")
    if visit: fill.update(who=name, day=day_word(visit["date"]), window=visit["window"] or "")
    return m.say(kind, **{k: v for k, v in fill.items() if v is not None}), {**about, "worth_until": iso(until) if until else None}
def at_time(v): return datetime.fromisoformat(v) if v else None
def day_word(d): d = date.fromisoformat(str(d)[:10]); return f"{d:%a %b} {d.day}"
def hour(t): t = datetime.fromisoformat(str(t)[:16]); return f"{t:%-I}" + (f":{t:%M}" if t.minute else "")
def window_word(v): return f"{hour(v['planned_start'])} and {hour(v['planned_end'])}" if v.get("planned_start") and v.get("planned_end") else None
def visit_facts(c, vid, pid):
    """The visit as a message talks about it. The arrival window is the hour before and after nothing: it's what the office set, and it's blank until somebody sets it."""
    b = store.get(c, "visits", vid)
    if not b: return None
    l = visit_versions(c, vid, pid); return dict(b, id=vid, version=l[-1]["n"], versions=l, window=window_word(b), start=b.get("planned_start"))

def usual(c, vid):
    """A two-hour window to offer, from when this patient's visits of the same kind have really started. It's a suggestion, and a person picks (HH-548)."""
    b = store.get(c, "visits", vid); past = sorted((r["body"] for r in store.find(c, "visits", b["patient_id"]) if r["body"].get("status") == "done" and r["body"].get("start") and r["body"]["discipline"] == b["discipline"]), key=lambda v: v["start"])[-5:]
    if past: t = sorted(int(v["start"][11:13]) * 60 + int(v["start"][14:16]) for v in past)[len(past) // 2]; h = min(max(round(t / 60) - 1, 8), 15); why = f"{'Their last visit' if len(past) == 1 else f'The last {len(past)} visits'} started around {hour(past[len(past) // 2]['start'][:11] + f'{t // 60:02d}:{t % 60:02d}')}"
    else: h, why = 10, "There's no visit like it to go by"
    now = now_of(c); h = max(h, now.hour + 2) if b["date"] == f"{now:%Y-%m-%d}" else h
    same = [r["body"] for r in c.execute("""
        select body from record
         where source = 'visits' and record_key = any(array(
               select record_key from part where source = 'visits' and day = %(day)s
         )) and body->>'staff_id' = %(who)s and body->>'date' = %(day)s
            and body->>'status' = 'scheduled' and record_key <> %(visit)s and body ? 'planned_start'
    """, dict(who=b["staff_id"], day=b["date"], visit=vid))]
    clash = [v for v in same if v["planned_start"][11:13] and int(v["planned_start"][11:13]) == h]; return dict(start=f"{b['date']}T{h:02d}:00", end=f"{b['date']}T{h + 2:02d}:00", why=why + (f". {len(clash)} other{'s are' if len(clash) > 1 else ' is'} already planned for then" if clash else ""))
def set_window(c, vid, start, end):
    """Puts a time on a visit. It's a new version, so a yes to the old one is looked at again."""
    b = store.get(c, "visits", vid); lock(c, "visit", vid)
    if not b or b["status"] != "scheduled": raise Not("That visit isn't on the schedule any more.")
    if not (re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d", start or "") and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d", end or "") and start < end and start[:10] == end[:10]): raise Not("Pick a start and an end on the same day.", "end")
    if start <= iso(now_of(c))[:16]: raise Not("That time has already passed.", "start")
    store.put(c, "visits", vid, dict(planned_start=start, planned_end=end, **({"date": start[:10]} if start[:10] != b["date"] else {})), b["patient_id"], why="Put a time on a visit")
def asks_about(a): return [(x["visit"], x["version"]) for x in a["visits"]] if a.get("visits") else [(a["visit"], a.get("version"))] if a.get("visit") else []          # every visit one message is about, and which version of it
def same_day(c, pid, vid):
    """The other visits that day the patient hasn't answered about, with this one, earliest first (HH-554)."""
    day = (store.get(c, "visits", vid) or {}).get("date"); l = [visit_facts(c, r["key"], pid) for r in store.find(c, "visits", pid) if r["body"].get("status") == "scheduled" and r["body"].get("date") == day and r["body"].get("visit_type") != "AIDE_SUP"]
    return sorted((v for v in l if not any(y["side"] == "patient" and y["said"] == "yes" and y["version"] == v["version"] for y in yeses(c, v["id"], pid))), key=lambda v: (v.get("planned_start") or "9", v["id"]))
def day_words(s, c, st, l, now):
    """One message about every visit that day, and what has to still be true when it goes. Two that overlap are settled before anybody asks."""
    if any(not v["window"] for v in l): raise Not("One of that day's visits has no time yet. Pick it first, so they hear about the whole day at once.")
    for a, b in zip(l, l[1:]):
        if b["planned_start"] < a["planned_end"]: raise Not(f"{first_name(c, a['staff_id'])} and {first_name(c, b['staff_id'])} are planned for the same time. Move one first, so nobody meets on the doorstep.")
    V = [dict(letter="abcdefgh"[i], visit=v["id"], version=v["version"], discipline=v["discipline"], who=first_name(c, v["staff_id"]), window=v["window"]) for i, v in enumerate(l[:8])]
    w, about = compose(s, st, "visits", now, day=day_word(l[0]["date"]), list=" ".join(f"{x['letter'].upper()}: {x['who']} {x['window'].replace(' and ', ' to ')}." for x in V)); return w, {**about, "visits": V, "day": l[0]["date"], "worth_until": iso(at_time(l[0]["planned_start"]))}
def ask_day(s, c, me, pid, vid):
    """Writes one question about all of a day's visits. Each one still gets its own answer."""
    now = now_of(c); st = as_faith(s, pid); l = same_day(c, pid, vid)
    if "A text" not in m.ways(st["state"], st["kind"], st["language"], st["interpreter"]): raise Not(f"{st['first']} can't be asked by text. Somebody calls.")
    if len(l) < 2: raise Not("There's only one visit that day left to ask about.")
    w, a = day_words(s, c, st, l, now); return queue(s, c, pid, "visits", w, dict(a, key=f"OUT-{pid}-visits-" + "-".join(f"{x['visit']}.{x['version']}" for x in a["visits"])), me["person_id"], me["name"])
LATE = (15, 30, 45, 60)
def late(s, c, me, vid, minutes):
    """Tells the patient their clinician is running late, once for each new number (HH-589). It says who and how long, and nothing about why."""
    r = store.get(c, "visits", vid); now = now_of(c)
    if not r or r["status"] != "scheduled" or r["date"] != f"{now:%Y-%m-%d}": raise Not("Only a visit that's still ahead today can run late.")
    if r.get("arrived") or r.get("start"): raise Not("That visit already started.")
    if minutes not in LATE: raise Not("Pick how late.")
    pid = r["patient_id"]; st = as_faith(s, pid); v = visit_facts(c, vid, pid)
    if "A text" not in m.ways(st["state"], st["kind"], st["language"], st["interpreter"]): raise Not(f"{st['first']} can't get a text. Call instead.")
    key = f"OUT-{pid}-late-{vid}-v{v['version']}-{minutes}"
    with as_line(s) as f:
        if store.get(f, "conversation", key): return key, False          # read with FAITH's own eyes, because an aide can't open the thread
    w, a = compose(s, st, "late", now, v, first_name(c, r["staff_id"]), minutes=minutes); return queue(s, c, pid, "late", w, dict(a, today=True, key=key), me["person_id"], me["name"])
def ask(s, c, me, vid):
    """Writes the question about one visit and says how it'll go. go() does the last check and sends it."""
    f0 = store.get(c, "visits", vid)
    if not f0: raise Not("That visit isn't on the schedule any more.")
    pid = f0["patient_id"]; now = now_of(c); st = as_faith(s, pid); v = visit_facts(c, vid, pid)
    if v["status"] != "scheduled": raise Not("That visit isn't on the schedule any more.")
    if "A text" not in m.ways(st["state"], st["kind"], st["language"], st["interpreter"]): raise Not(f"{st['first']} can't be asked by text. {m.STATE[st['state']][1] if st['state'] != 'on' else 'The number is a landline' if st['kind'] == 'Landline' else 'The words for ' + st['language'] + ' have no translator behind them yet'}.")
    told = [x for x in talk(c, pid) if any(i == vid and n != v["version"] for i, n in asks_about(x["about"])) and x.get("sent_at")] or [y for y in yeses(c, vid, pid) if y["side"] != "clinician" and y["said"] == "yes" and y["version"] != v["version"]]; w, a = compose(s, st, "changed" if told else "visit", now, v, first_name(c, v["staff_id"])); return queue(s, c, pid, a["kind"], w, a, me["person_id"], me["name"])

def queue(s, c, pid, kind, words_, about, by=None, name=None, to="patient", way="text"):
    """Writes the message down. One key for one message, so tapping twice makes one."""
    key = about.get("key") or f"OUT-{pid}-{kind}-" + (f"{about['visit']}-v{about['version']}" if about.get("visit") else f"{now_of(c):%Y%m%d}") + (f"-{about['n']}" if about.get("n") else "") + ("" if way == "text" else f"-{way}")
    lock(c, key)
    if store.get(c, "conversation", key): return key, False
    store.put(c, "conversation", key, dict(entry_id=key, patient=pid, from_whom=dict(who="clinician" if by else "FAITH", person=by, name=name or "FAITH by itself"), words=words_, about={**about, "key": key, "way": way, "to": to}, sent_at=None), pid, why="Wrote a message to a patient")
    event(c, key, "made", dict(words=words_, by=name or "FAITH"), pid, who=name or "FAITH", to=to, channel=way, ties={"visit": about.get("visit"), "employee": by}, until=about.get("worth_until")); return key, True

def go(s, c, key, by=None):
    """The last check, then the company. c is whoever's sending. The check itself runs with FAITH's own eyes, and only its answer comes back."""
    lock(c, key); b = store.get(c, "conversation", key)
    if not b: raise Not("That message isn't here any more.")
    if b.get("sent_at"): return "sent", None
    a = b["about"]; pid = b["patient"]
    with as_line(s) as f: now = now_of(f); st = standing(f, pid, now); did, why = m.last_check(a, now, facts(f, pid, a, now, st))
    if did == "go" and a.get("group") == "Routine":
        with as_line(s) as f: down = f.execute("select 1 from record where source = 'recovery' and body->>'drill' = 'false' and body->>'ended' is null").fetchone()          # nobody has said it's safe to go on yet (AS03)
        if down: did, why = "hold", "FAITH is coming back from an outage. It goes once a second person says it's safe"
    if did != "go":
        store.put(c, "conversation", key, dict(about={**a, "held": dict(did=did, why=why, at=iso(now))}), pid, why="Checked a message right before it went"); 
        if did in ("drop", "change"): event(c, key, "out of date", dict(why=why), pid, n=f"{now:%H%M%S}")
        return did, why
    with as_line(s) as f: r = phones.send(f, key, a["way"], pid if a.get("to") != "helper" else None)          # what the company knows about the patient's line says nothing about the helper's
    if not r: store.put(c, "conversation", key, dict(about={**a, "held": dict(did="waiting", why="Both phone companies are down", at=iso(now))}), pid, why="No phone company answered"); return "waiting", "Both phone companies are down. It'll be checked again before it goes."
    store.put(c, "conversation", key, dict(sent_at=iso(now), reached_phone_at=iso(now) if r["landed"] else None, about={k: v for k, v in {**a, "sent_by": by, "company": r["company"], "seq": seq(c, pid)}.items() if k != "held"} | {"held": None}), pid, why="Sent a message")
    event(c, key, "sent", dict(receipt=r["receipt"], company=r["company"]), pid, to=a.get("to"), channel=a["way"], by=r["company"], ties={"visit": a.get("visit")})
    if r["landed"]: event(c, key, "delivered", dict(receipt=r["receipt"], says="The company says it reached the phone"), pid, to=a.get("to"), channel=a["way"], by=r["company"])
    elif r["landed"] is False: event(c, key, "never arrived", dict(why=r["why"], company=r["company"]), pid, to=a.get("to"), channel=a["way"], by=r["company"])
    return "sent", None

def sweep(s, by=None, pid=None):
    """After an outage, or once a patient has answered: everything that was held is asked again whether it still matters, and only then goes (HH-613)."""
    out = defaultdict(list)
    with as_line(s, by) as c: l = [(r["key"], r["body"]) for r in store.find(c, "conversation", pid) if r["body"]["about"]["direction"] == "Out" and not r["body"].get("sent_at") and (r["body"]["about"].get("held") or {}).get("did") in ("waiting", "hold")]
    for key, b in l:
        with as_line(s, by) as c: did, why = go(s, c, key); out[did].append((key, why))
        if did == "person":
            with as_line(s, by) as c: job(c, b["patient"], "Make sure this patient wasn't left waiting", "Scheduler", "reply-now", key, b["words"], what_done="Somebody talked with them")
    return dict(out)

# ---- What only some people may read (HH-562)

MINDS = {"Founder", "Patient care manager", "Branch manager", "Director of nursing", "Administrator", "Compliance lead", "Privacy officer"}          # who may read a complaint. The person it may be about can't
def hushed(s, c, pid=None):
    """When something came in that this person may not read, for the patients they can open: the patient and the time, and none of the words. The database already keeps the message itself from them."""
    with as_line(s) as f: l = f.execute("""select record_key key, patient_id pid, body->>'sent_at' as at, body->'about'->>'way' as way, coalesce((body->'about'->>'seq')::int, 0) as seq from record where source = 'conversation' and body->'read_as' @> '[{"kind": "complaint"}]' and (%s::text is null or patient_id = %s)""", (pid, pid)).fetchall()
    see = {r["record_key"] for r in c.execute("select record_key from record where source = 'conversation' and record_key = any(%s)", ([r["key"] for r in l],))}; mine = {r["p"] for r in c.execute("select record_key p from record where source = 'patients' and record_key = any(%s)", ([r["pid"] for r in l],))} if l else set()
    return [r for r in l if r["key"] not in see and r["pid"] in mine and r["at"]]
def complaints(s, pid, now, days=30):
    """What this patient complained about lately, by message or on the complaint list. Read with FAITH's own eyes, so the caller decides whether to show the words or only that something is held back."""
    first = iso(now - timedelta(days=days))
    with as_line(s) as f:
        l = [dict(at=x["sent_at"], words=p["words"], by=(x["from_whom"] or {}).get("name")) for x in talk(f, pid) if x["about"]["direction"] == "In" and x.get("sent_at") and x["sent_at"] >= first for p in x.get("read_as") or [] if p["kind"] == "complaint"]
        return l + [dict(at=str(r["body"].get("opened") or r["body"].get("date")), words=r["body"].get("what"), by=None) for r in store.find(f, "complaints", pid) if str(r["body"].get("opened") or r["body"].get("date") or "") >= first[:10]]
def boss(s, pid):
    """Who handles what's held back, by name."""
    with as_line(s) as c: r = c.execute("select name from person where role = 'Patient care manager' and active and branch = (select body->>'branch' from record where source = 'patients' and record_key = %s) order by person_id limit 1", (pid,)).fetchone(); return r["name"] if r else "the director of nursing"

# ---- Jobs: one shared record of who promised what to whom (HH-600)

STATES = ("open", "accepted", "doing", "done", "proved", "reopened", "let go")
DONE = {"Scheduler": "The schedule shows it, and the patient knows", "Nurse": "A nurse talked with them, and the chart says so", "Supply clerk": "The supplies are in the home", "Intake coordinator": "The right number is on file", "Billing lead": "The billing office talked with them", "Patient care manager": "Somebody talked with them, and what they needed happened"}
def due_by(c, limit, now):
    """When a person has to have answered. reply-now is within the hour. reply-today is the end of the business day, or the next one after hours."""
    if limit == "reply-now": return now + timedelta(minutes=int(read(c).limit("reply-now", now.date()).data["amount"]))
    d = read(c).due("reply-today", now.date()) if now.hour >= NIGHT[0] - 1 or now.weekday() > 4 else now.date(); d = getattr(d, "date", lambda: d)()
    return datetime(d.year, d.month, d.day, NIGHT[0])
def job(c, pid, what, seat, limit, entry, their, person=None, kind=None, what_done=None, problem=None, ties=(), key=None, why="Something a patient asked for"):
    now = now_of(c); key = key or store.new_key("promise", pid)
    store.put(c, "promise", key, dict(promise_id=key, what=what, came_from=dict(entry=entry, words=their), problem=problem or dict(patient=pid, kind=kind), owed_to=dict(patient=pid), has_it=dict(seat=seat, person=person and person["person"], name=person and person["name"], at=None), due=dict(by=iso(due_by(c, limit, now)), limit=limit),
        what_done_looks_like=what_done or DONE.get(seat, DONE["Patient care manager"]), tied_to=list(ties), handed_over=[], state="open"), pid, why=why); return key

def nurse_of(c, pid):
    """The registered nurse who saw this patient last, or is next."""
    l = [r["body"] for r in store.find(c, "visits", pid) if r["body"].get("role") == "RN" and r["body"].get("status") in ("done", "scheduled")]
    if not l: return None
    v = max(l, key=lambda v: (v["status"] == "done", v["date"])); n = c.execute("select name from person where person_id = %s", (v["staff_id"],)).fetchone(); return dict(person=v["staff_id"], name=n and n["name"], role="RN")

# ---- What comes in (HH-581 to 585)

def asked_last(l, now):
    """The newest question, if it's still waiting for an answer."""
    done = {x["about"].get("answers") for x in l if x["about"]["direction"] == "In"}; q = [x for x in l if x["about"]["direction"] == "Out" and x["about"].get("asks") and x.get("sent_at") and now - datetime.fromisoformat(x["sent_at"]) < timedelta(days=3)]
    return q[-1] if q and q[-1]["key"] not in done else None

def take_in(s, pid, text, way="text", who=None, at=None, helper=False, visit=None, by=None, version=None, means=None, beside="", **more):
    """One message from a patient or someone who helps them. It's written down, checked for danger, read piece by piece, and each piece goes somewhere.
    visit and version: the visit they were looking at, and which version of it. means: what they tapped on their own page, so only danger is looked for in the words. beside: what they typed next to it, where anything else they ask for still gets its own person (HH-549). more: kept with the message."""
    text = str(text or "").strip()[:4000]
    if not text: raise Not("There are no words in that.")
    with as_line(s, by) as c:
        lock(c, "line " + pid); now = now_of(c); st = standing(c, pid, now); l = talk(c, pid); asked = asked_last(l, now); a = asked["about"] if asked else {}; e = store.new_key("IN", pid)
        if visit: a = dict(a if a.get("visit") == visit else {}, kind="visit", visit=visit); a["version"] = version or a.get("version"); asked = dict(asked if asked and asked["about"].get("visit") == visit else dict(key=None, words=None), about=a)          # an answer about this visit, whatever was asked last
        name = who or (f"{st['first']} {st['last']}" if not helper else str((st["helper"] or {}).get("reaches") or "A helper").split(",")[0])
        store.put(c, "conversation", e, dict(entry_id=e, patient=pid, from_whom=dict(who="helper" if helper else "patient", name=name), words=text, about=dict(direction="In", way=way, answers=asked and asked["key"], visit=visit or a.get("visit"), version=a.get("version"), seq=seq(c, pid), **more), sent_at=iso(now)), pid, why="A message from a patient")
        event(c, e, "made", dict(words=text, by=name), pid, who=name, to="the agency", channel=way); event(c, e, "received", dict(says="FAITH wrote it down when it came in"), pid, who=name, to="the agency", channel=way)
    found = m.danger(text)          # its own step, saved before anything else is tried. If the rest fails, this has already run
    if found["emergency"]: emergency(s, pid, e, text, found, name)
    with as_line(s, by) as c:
        lock(c, "line " + pid); now = now_of(c); parts = m.pieces(text, a.get("kind"), a.get("times") or ()) if not means else [p for p in m.pieces(text) if p["kind"] in ("emergency", "worry", "a fall")] + [m.piece(means, text, tapped=True)] + [p for p in m.pieces(beside) if p["seat"] and (p["sure"] or p["kind"] == "body words") and p["kind"] not in (means, "emergency", "worry", "a fall", "another time", "cancel", "no visit", "call me")]; out = []
        if a.get("visits") and not visit and not means: parts = m.by_visit(text, parts, a["visits"])
        if helper and not may_speak(st): parts = [dict(p, sure=p["sure"] and p["kind"] != "yes") for p in parts]
        for p in parts: out.append(dict(p, **(act(s, c, pid, st, e, p, asked, now, name, helper, visit, way) or {})))
        store.put(c, "conversation", e, dict(read_as=out, danger_checked=dict(at=iso(now), **found), handled_by=None), pid, why="Read what came in")
    for p in out:
        if p.get("say"): say_now(s, pid, p["say"], e)
    if (found["worry"] or any(p["kind"] == "body words" or p.get("body") for p in out)) and not found["emergency"]: say_now(s, pid, "quiet" + {"Spanish": "-es", "Vietnamese": "-vi"}.get(st["language"], "") if m.hush(found) else "worry", e)
    sweep(s, by, pid)
    return e, out

def may_speak(st, what="visits"): h = st["helper"] or {}; return what in (h.get("may_hear_about") or []) or "everything" in (h.get("may_hear_about") or [])

def say_now(s, pid, kind, entry):
    """Only for the few messages that run alone: the stop answer and the words for a worry (answer 3)."""
    if m.approved_words()[kind]["action"] not in m.ALONE: raise m.NotApproved(f"{kind} waits for a person.")
    with as_line(s) as c:
        now = now_of(c); st = standing(c, pid, now); w, about = compose(s, st, kind, now); key, new = queue(s, c, pid, kind, w, dict(about, key=f"OUT-{entry}-{kind}", answers=entry, group="Emergency" if kind == "worry" or kind.startswith("quiet") else about["group"])); return go(s, c, key)

def act(s, c, pid, st, e, p, asked, now, name, helper, visit, way="text"):
    """What one piece does. Whatever isn't a plain answer becomes a job with a name or a desk on it."""
    if p.get("visits") and p["kind"] in m.ABOUT_A_VISIT:          # one message about a whole day, answered one visit at a time
        q = {f: x for f, x in p.items() if f != "visits"}; each = [dict(act(s, c, pid, st, e, dict(q, tapped=True), dict(asked, about=dict(asked["about"], visits=None, kind="visit", **x)), now, name, helper, x["visit"], way) or {}, visit=x["visit"]) for x in p["visits"]]; return dict({f: x for r in reversed(each) for f, x in r.items() if f != "visit"}, each=each)
    how = {"text": "By text", "voice": "By phone"}.get(way, "Signed in"); k = p["kind"]; a = asked["about"] if asked else {}; vid = visit or a.get("visit"); named = None if p.get("tapped") else m.meant(p["words"])
    if named and (not vid or (store.get(c, "visits", vid) or {}).get("discipline") != named):          # they named somebody else's visit, so it's never put on the one that was asked about (HH-554)
        l = sorted((r["body"]["date"], r["key"]) for r in store.find(c, "visits", pid) if r["body"].get("status") == "scheduled" and r["body"]["discipline"] == named and r["body"]["date"] >= f"{now:%Y-%m-%d}"); vid = l[0][1] if l else None; a = {}
    if k == "yes" and a.get("kind") == "times" and p["sure"]:
        t = store.get(c, "visit-time", a["times_key"]) or {}; pick = (t.get("offered") or [])[p.get("picked", 0)]; store.put(c, "visit-time", a["times_key"], dict(patient_says=dict(said="yes", words=p["words"], picked=pick, by=name, at=iso(now)), state="agreed"), pid, why="A patient picked a time")
        return dict(job=job(c, pid, f"Write the new time in the schedule: {pick['words']}", "Scheduler", "reply-today", e, p["words"], kind="another time", problem=dict(patient=pid, visit=vid, kind="another time", time=a["times_key"]), what_done="The schedule shows the new time, and all three sides said yes to it"))
    if k == "yes" and vid and p["sure"]: return dict(yes=say_yes(c, pid, vid, a.get("version"), "patient" if not helper else "representative", name, p["words"], how, may=None if not helper else "yes" if may_speak(st) else "no", at=now))
    if a.get("kind") == "reply" and k in ("yes", "no", "fine", "can't tell") and not vid:          # somebody's own question got its answer. It goes back to whoever asked, because no visit's record would ever show it
        w = asked["from_whom"]; seat = (c.execute("select role from person where person_id = %s", (w["person"],)).fetchone() or {"role": "Patient care manager"})["role"]
        return dict(job=job(c, pid, "Read their answer to your question", seat, "reply-today", e, p["words"], person=w, kind="answered us", problem=dict(patient=pid, kind="answered us", name="An answer to your question"), what_done="Whoever asked has read it, and did what it takes"))
    if k == "agrees": store.put(c, "contact", f"contact-{pid}", dict(contact_id=f"contact-{pid}", reaches=name, number=dict(number=st["number"], kind=st["kind"]), state="on", confirmed_at=dict(at=iso(now), how="Answered yes from that phone"), agreed_to=[dict(kind=x, at=iso(now)) for x in ("visits", "supplies", "refills", "anything new")], how_they_agreed=dict(told=asked["words"], said=p["words"], way="Text")), pid, why="Said yes to texts"); return None
    if k == "stop": stop(c, pid, st, p["words"], now, "stopped", name); return dict(say="stopped")
    if k == "wrong number": stop(c, pid, st, p["words"], now, "wrong number", name)
    if k == "death": stop(c, pid, st, f"Told the patient died: {p['words']}", now, "ended", name)
    if k == "hospital": store.put(c, "contact", f"contact-{pid}", dict(contact_id=f"contact-{pid}", state="paused", stopped=dict(at=iso(now), words=p["words"], kinds=["everything automatic"])), pid, why="Texts paused for a hospital stay")
    if k in ("worry", "a fall"): store.put(c, "concern-report", f"{e}-c", {"patient": pid, "visit": None, "words": p["words"], "said_by": "The patient" if not helper else "Family or a caregiver", "taken_by": None, "role": None, "at": iso(now), "how": "The patient line"}, pid, why="Something changed")
    if k in ("another time", "no visit", "cancel", "no") and vid: say_yes(c, pid, vid, a.get("version"), "patient" if not helper else "representative", name, p["words"], how, said={"another time": "another time", "cancel": "can't"}.get(k, "no"), at=now)
    if k == "emergency" or not p.get("seat") and k not in ("visit question", "is it you"): return None
    if k in ("visit question", "is it you"):
        r = ready_answer(s, c, pid, st, k, now, e); return dict(job=job(c, pid, "Send the answer that's ready" if r else "Answer a question about the visit", "Scheduler", "reply-today", e, p["words"], kind=k, ties=[r] if r else (), what_done="The patient has the answer"))
    who = nurse_of(c, pid) if p["seat"] == "Nurse" else None
    if p["limit"] == "reply-now" and after_hours(now): who = wake(c, e, pid, st, p, now) or who          # nobody's own nurse is up at 2 AM. The one on call is
    hushed = bool(set(p.get("about") or ()) & m.HUSH)
    return dict(job=job(c, pid, (f"Something may be wrong at home. {m.CAREFUL}" if hushed else p["name"]) + (". There's a new medicine too" if p.get("also") else ""), p["seat"], p["limit"], e, p["words"], who, kind=k, problem=dict(patient=pid, visit=vid, kind=k, concern=f"{pid}:{e}-c" if k in ("worry", "a fall") else None, hush=hushed or None)))

def wake(c, e, pid, st, p, now):
    """After hours, rings down tonight's list until somebody picks up, and says who has it. Nobody picking up leaves it with the last person on the list."""
    r = covered(c, st["branch"], now)["route"]; l = [x for x in dict.fromkeys(r.get(q) for q in (("nurse", "backup", "manager", "top") if p["kind"] != "complaint" else ("manager", "top"))) if x and not (p.get("apart") and x == (nurse_of(c, pid) or {}).get("person"))]          # a complaint never rings the nurse it may be about
    for x in l:
        got = phones.send(c, f"WAKE-{e}-{p['kind']}-{x}", "voice", staff=x); tell(c, f"WAKE-{e}-{p['kind']}-{x}", x, "A patient wrote in tonight", (f"{st['first']} {st['last']} has a complaint, and part of it needs reading now. Open it in FAITH, where only the people who handle one can." if p["kind"] == "complaint" else f"{st['first']} {st['last']}: “{p['words'][:200]}” {p['happens']}.") + (" " + m.CAREFUL if set(p.get("about") or ()) & m.HUSH else ""), pid, "You're on tonight's list")
        if got and got["picked_up"]: break
    if not l: return None
    n = c.execute("select name, role from person where person_id = %s", (x,)).fetchone(); return dict(person=x, name=n["name"], role=n["role"])
def ready_answer(s, c, pid, st, kind, now, e):
    """The answer from the list, filled in from the schedule and written down. It waits there until a person sends it (ACT-68)."""
    v = None if kind == "is it you" else next_visit(c, pid, now)
    if kind != "is it you" and not v: return None
    k = "answer-number" if not v else "answer-visit" if v["window"] else "answer-no-time"; w, about = compose(s, st, k, now, v, first_name(c, v["staff_id"]) if v else None)
    return queue(s, c, pid, k, w, dict(about, key=f"OUT-{e}-answer", answers=e))[0]
def first_name(c, staff): r = c.execute("select name from person where person_id = %s", (staff,)).fetchone(); return r["name"].split()[0] if r else "Your clinician"
def next_visit(c, pid, now):
    l = sorted((dict(r["body"], id=r["key"]) for r in store.find(c, "visits", pid) if r["body"].get("status") == "scheduled" and r["body"]["date"] >= f"{now:%Y-%m-%d}"), key=lambda v: (v["date"], v.get("planned_start") or "")); return l and visit_facts(c, l[0]["id"], pid) or None

def stop(c, pid, st, said, now, state, name):
    """Everything that was going to go out is off the same minute, whatever it was waiting for."""
    store.put(c, "contact", f"contact-{pid}", dict(contact_id=f"contact-{pid}", reaches=name if state == "stopped" else (st["contact"].get("reaches") or f"{st['first']} {st['last']}"), state=state, stopped=dict(at=iso(now), words=said, kinds=["everything automatic"])), pid, why="Texts stopped")
    for x in talk(c, pid):
        if x["about"]["direction"] == "Out" and not x.get("sent_at"): store.put(c, "conversation", x["key"], dict(about={**x["about"], "held": dict(did="drop", why={"stopped": "The patient stopped the texts", "wrong number": "This number may be somebody else's", "ended": "Somebody said the patient died"}[state], at=iso(now))}), pid, why="Took a message back before it went")

# ---- Yes to a visit (HH-551, 552, 555)

def say_yes(c, pid, vid, version, side, name, their, how, may=None, heard=None, said="yes", at=None):
    """One yes, from one side, to one version. The old ones stay on record and never cover a later version by themselves. The key counts up, so two answers in the same second keep their order."""
    now = at or now_of(c); l = visit_versions(c, vid, pid); v = next((x for x in l if x["n"] == version), l[-1] if l else None)
    if not v: raise Not("That visit isn't on the schedule any more.")
    k = store.new_key("confirmation", f"{vid}-{len(store.find(c, 'confirmation', pid, visit=vid)) + 1:03d}"); store.put(c, "confirmation", k, dict(visit=vid, version=dict(v, at=iso(v["at"])), side=side, who_said_it=name, may_they_speak_for_her=may or "yes", what_they_agreed_to=dict(said=said, words=their), said_at=iso(now), how=how, heard_by=heard, carried_to=["FAITH"], still_good="yes" if said == "yes" else "no"), pid, why="An answer about a visit"); return k
def heard(s, c, me, v, said, who="patient", how="On the phone"):
    """What a patient or a helper said about a visit, written down by whoever heard it (HH-555). Returns None when the same yes is already on file, so it counts once."""
    pid, vid = v["patient_id"], v["id"]
    with as_line(s) as f: st = standing(f, pid); l = yeses(f, vid, pid)
    y = next((x for x in reversed(l) if x["side"] == "patient"), None); z = next((x for x in reversed(l) if x["side"] == "clinician"), None)
    if said == "yes" and not v["window"]: raise Not("Pick a time first. A yes has to be to a time.")
    if y and y["said"] == said == "yes" and y["version"] == v["version"] and y["may"] == "yes": return None, y
    h = st["helper"] or {}; name = {"patient": f"{st['first']} {st['last']}", "helper": str(h.get("reaches") or st["helper_tie"] or "A helper").split(",")[0], "somebody": "Somebody else"}[who]
    say_yes(c, pid, vid, v["version"], {"patient": "patient", "helper": "representative", "somebody": "somebody else"}[who], name, SAID[said].capitalize(), how, may="yes" if who == "patient" or who == "helper" and may_speak(st) else "no", heard=dict(person=me["person_id"], name=me["name"]), said=said)
    mine = v["staff_id"] == me["person_id"]
    if said == "yes" and mine and not (z and z["said"] == "yes" and z["version"] == v["version"]): say_yes(c, pid, vid, v["version"], "clinician", me["name"], "I'll be there", "In FAITH")
    return mine, y
SAID = {"yes": "yes", "another time": "asked for another time", "can't": "canceled this one", "no": "said no"}

def calls(s, vid):
    """How many times the agency's number has called about one visit. The next call is one more."""
    with as_line(s) as f: return f.execute("select count(distinct record_key) n from part where source = 'conversation' and record_key like %s", (f"CALL-{vid}-%",)).fetchone()["n"]
def ring(s, c, me, by, pid, key, about):
    """The agency's number calls. What's kept is who called, when, and whether anybody picked up, never what was said. Returns whether they picked up, and the words for the person who called."""
    lock(c, key); now = now_of(c)
    with as_line(s) as f: st = standing(f, pid); had = store.get(f, "conversation", key); n = seq(f, pid)
    if had: raise Not(f"{(had['from_whom'] or {}).get('name')} called while this page was open. Look at what came of it first.")
    if not [w for w in m.ways(st["state"], st["kind"], st["language"], st["interpreter"]) if w != "A text"]: raise Not(f"Nobody should call this number. {m.STATE[st['state']][1]}.")
    with as_line(s, by) as f: r = phones.send(f, key, "voice", pid)
    if not r: raise Not("Both phone companies are down, so the call didn't go. Use another phone, and write down the answer here.")
    up = bool(r["picked_up"]); store.put(c, "conversation", key, dict(entry_id=key, patient=pid, from_whom=dict(who="clinician", person=me["person_id"], name=me["name"]), words=None, about=dict(about, kind="call", key=key, way="voice", direction="Out", to="patient", company=r["company"], shows=PHONE, seq=n), sent_at=iso(now), reached_phone_at=iso(now) if up else None), pid, why="Called a patient")
    ev = lambda stage, proof: event(c, key, stage, proof, pid, who=me["name"], to="patient", channel="voice", by=r["company"], ties=dict(visit=about.get("visit"), responsibility=about.get("job"), employee=me["person_id"])); ev("sent", dict(says="The call was placed", receipt=r["receipt"], company=r["company"])); ev("received", dict(says="Their voice on the phone")) if up else ev("never arrived", dict(why=r["why"] or "Nobody picked up"))
    why = r["why"] if r["why"] and r["why"] != "Nobody picked up" else ""; return up, f"{st['first']} picked up." if up else f"Nobody picked up. {why}".strip().rstrip(".") + "."
def yeses(c, vid=None, pid=None):
    """Every answer about a visit, oldest first."""
    out = defaultdict(list)
    for r in store.find(c, "confirmation", pid, **({"visit": vid} if vid else {})):
        b = r["body"]; out[b["visit"]].append(dict(key=r["key"], side="clinician" if b["side"] == "clinician" else "patient", who=b["who_said_it"], tie=b["side"], said=b["what_they_agreed_to"]["said"], words=b["what_they_agreed_to"]["words"], version=b["version"]["n"], at=b["said_at"], how=b["how"], may=b["may_they_speak_for_her"], heard=b.get("heard_by")))
    for l in out.values(): l.sort(key=lambda y: (y["at"], y["key"]) )
    return out[vid] if vid else out

# ---- Who's really there (HH-591 to 594)

def night_of(now): return (now - timedelta(days=1) if now.hour < NIGHT[1] else now).date()
def after_hours(now): return now.hour >= NIGHT[0] or now.hour < NIGHT[1] or now.weekday() > 4
def covered(c, branch, now):
    """Who can act right now, and how FAITH knows. A name on a schedule isn't coverage. It counts once somebody answered a test nobody warned them about."""
    names = lambda i: (c.execute("select name from person where person_id = %s", (i,)).fetchone() or {"name": None})["name"]
    if not after_hours(now):
        l = c.execute("select person_id, name from person where role = 'Patient care manager' and branch = %s and active order by person_id", (branch,)).fetchall(); l = named(c, branch, "day") or l
        return dict(state="Covered" if l else "Not covered", hours="The office is open", until="5 PM", route=dict(nurse=l[0]["person_id"] if l else None, backup=l[1]["person_id"] if len(l) > 1 else None, manager=None, top=top(c, branch)), who=l[0]["name"] if l else None, tests=[], test=None, why="The office is open and somebody there has the line" if l else "The office is open, and nobody is named to take calls and messages for this branch", key=None, missing=[] if l else ["Somebody for calls and messages, 8 to 5"])
    d = night_of(now); r = c.execute("select record_key, body from record where source = 'on-call' and branch = %s and body->>'date' = %s", (branch, d.isoformat())).fetchone(); key = f"{branch}:{d}"
    if not r: return dict(state="Not covered", hours="After hours", until="8 AM", route=dict(nurse=None, backup=None, manager=None, top=top(c, branch)), who=None, tests=[], test=None, why="Nobody is on the list for tonight", key=key, missing=["A nurse on call", "A backup"])
    b = r["body"]; own = store.get(c, "coverage", key) or {}; tests = (own.get("last_test") or {}).get("tries", []); ok = lambda p: next((t for t in reversed(tests) if t["who"] == p), None); listed = own.get("who") or [b["nurse"], b["backup"], b["manager"]]; route = dict(nurse=listed[0], backup=listed[1] if len(listed) > 1 else None, manager=listed[2] if len(listed) > 2 else None, top=top(c, branch))
    first = ok(route["nurse"]) or (dict(who=b["nurse"], at=b["tested_at"], answered=True, how="The agency's own test") if b.get("tested_at") and route["nurse"] == b["nurse"] else None); second = ok(route["backup"]); third = ok(route["manager"])
    state, why = (("Covered", "Answered a test and can take a patient") if first and first["answered"] else ("Covered by backup", "The nurse on call didn't answer, and the backup did") if second and second["answered"] else ("Limited", "Only the manager on call answered") if third and third["answered"] else
        ("Not covered", "Nobody on tonight's list answered a test") if first and second and third else ("Not covered", "The nurse on call didn't answer a test") if first else ("Limited", "There's a name on the list, and nobody has tested it"))
    acts = route["nurse"] if state == "Covered" else route["backup"] if state == "Covered by backup" else route["manager"] if third and third["answered"] else route["nurse"]
    return dict(state=state, hours="After hours", until="8 AM", route=route, who=names(acts), acts=acts, tests=tests, test=first, why=why, key=key, missing=[] if state.startswith("Covered") else ["Somebody who answered a test tonight"], listed=b)
def named(c, branch, duty):
    """A: who the administrator put on this duty for this branch, first and backup, leaving out anybody who's gone since (AD01)."""
    x = ((c.execute("select chain(%s) b", (branch,)).fetchone()["b"] or {}).get(duty) or {}) if branch else {}; ids = [x.get("first"), x.get("backup")]
    return sorted(c.execute("select person_id, name from person where person_id = any(%s) and active", ([i for i in ids if i],)).fetchall(), key=lambda r: ids.index(r["person_id"])) if x else []
def top(c, branch=None): r = next(iter(named(c, branch, "top")), None) or c.execute("select person_id from person where role = 'Director of nursing' and active order by person_id limit 1").fetchone(); return r and r["person_id"]

NEEDS_SOMEONE = {"Texts that ask how the patient feels": "asks", "Night warnings about medicines": "warns", "Anything that says a nurse will call": "promises", "Protections that promise a clinician tonight": "protects"}
WORKS_ALONE = ["The words to call 911, by text and by a call", "True answers about who's there and when", "Writing down what somebody said and handing it over at 8"]
def test_line(s, branch, by=None):
    """Rings whoever is on tonight's list without a warning. Two misses in a row mean the list is wrong, so it goes on to the next name."""
    with as_line(s, by) as c:
        now = now_of(c); lock(c, "coverage", branch); v = covered(c, branch, now)
        if not v["key"]: raise Not("The office is open, so there's nobody on call to test. Try it after 5.")
        tries = list(v["tests"]); route = [v["route"][x] for x in ("nurse", "backup", "manager") if v["route"].get(x)]; before = v["state"]
        for p in route:
            got = False
            for n in (1, 2):
                r = phones.send(c, f"TEST-{v['key']}-{p}-{iso(now)}-{n}", "voice", staff=p); got = bool(r and r["picked_up"]); tries.append(dict(who=p, at=iso(now), n=n, answered=got, how="A test nobody warned them about", why=r and r["why"] or None if r else "No phone company answered"))
                if got: break
            if got: break
        store.put(c, "coverage", v["key"], dict(way_in="Calls and texts after hours", branch_and_hours=dict(branch=branch, night=str(night_of(now)), hours="5 PM to 8 AM"), who=[x for x in route], last_test=dict(at=iso(now), tries=tries)), None, branch, why="Tested who's on call"); new = covered(c, branch, now)
        store.put(c, "coverage", v["key"], dict(state=new["state"], depends_on_it=list(NEEDS_SOMEONE)), None, branch, why="What that means tonight")
    if new["state"] != "Covered": fell_through(s, branch, new, by)
    return new
def fell_through(s, branch, v, by=None):
    """The conversations already open come first, then the people responsible hear what's missing (HH-593)."""
    with as_line(s, by) as c:
        now = now_of(c); who = v.get("acts") if v["state"] != "Not covered" else v["route"]["top"]; name = c.execute("select name, role from person where person_id = %s", (who,)).fetchone(); gone = {t["who"] for t in v["tests"] if not t["answered"]} - {t["who"] for t in v["tests"] if t["answered"]}
        for r in store.find(c, "emergency"):
            if r["branch"] == branch and not r["body"].get("ended") and (r["body"].get("has_her") or {}).get("person") in gone: hand(c, r["key"], who, name["name"], now)
        for r in store.find(c, "promise"):
            b = r["body"]
            if r["branch"] == branch and b["state"] in ("open", "accepted", "doing", "reopened") and (b["due"] or {}).get("limit") == "reply-now" and (not b["has_it"].get("person") or b["has_it"]["person"] in gone): hand_job(c, r["key"], who, name["name"], "Whoever was on call stopped answering", now)
        boss = c.execute("select person_id, name from person where role = 'Administrator' and active order by person_id limit 1").fetchone(); k = f"COVER-{v['key']}-{v['state'].replace(' ', '-')}"
        tell(c, k, boss["person_id"], "Coverage tonight", f"{branch} branch: {v['why']}. {name['name']} has whatever was open." + (" Nothing that asks a patient for an answer goes out until somebody answers a test." if v["state"] == "Not covered" else ""), None, "They answer for coverage")

def tell(c, key, person, kind, text, pid=None, why="", **about):
    """One message inside FAITH to one person."""
    if store.get(c, "message", key): return key
    p = c.execute("select name, role from person where person_id = %s", (person,)).fetchone(); now = now_of(c)
    return store.put(c, "message", key, dict(message_id=key, about=dict(patient=pid, kind=kind, sent_by=ME, sent_by_name="FAITH", **about), to=dict(person=person, seat=p and p["role"], name=p and p["name"]), why_them=why, words=text, made_at=iso(now), delivered_at=iso(now)), pid, why="Told somebody")

def hand_job(c, key, person, name, why, now=None, seat=None):
    """The job moves, with everything that was said still on it."""
    b = store.get(c, "promise", key); now = now or now_of(c); old = b["has_it"]
    store.put(c, "promise", key, dict(has_it=dict(seat=seat or old["seat"], person=person, name=name, at=None), handed_over=b["handed_over"] + [dict(was=old, to=name, why=why, at=iso(now))], state="open" if b["state"] in ("accepted", "doing") else b["state"]), b["owed_to"]["patient"], why="A job moved")

# ---- A possible emergency (specs/19). The fewest parts of anything here

def emergency(s, pid, entry, text, found, name=None, by=None):
    """The words go out both ways at once and people are called at the same moment. It never works out what's wrong."""
    key = f"EMG-{entry}"
    with as_line(s, by) as c:
        now = now_of(c); st = standing(c, pid, now); v = covered(c, st["branch"], now); route = v["route"]; lang = {"Spanish": "-es", "Vietnamese": "-vi"}.get(st["language"], ""); lock(c, key)
        if store.get(c, "emergency", key): return key
        store.put(c, "emergency", key, dict(what_she_said=text, recognized_at=dict(came=iso(now), seen=iso(now)), called=[], help_established="not known", dispatch_number=None, tried_and_left=dict(route=route, found=found["emergency"], entry=entry, hush=m.hush(found))), pid, why="This could be an emergency")
    sent = []; hush = m.hush(found); alone = hush and not set(found["emergency"]) - m.HUSH
    for kind, way in (("quiet" + lang, "text"),) if alone else (("emergency" + lang, "text"),) if hush else (("emergency" + lang, "text"), ("emergency-voice" + lang, "voice")):          # both, because a phone company blocks every text after a stop, and somebody may not read. No automatic call goes to a home where somebody may be hurting them
        with as_line(s, by) as c:
            now = now_of(c); w, about = compose(s, st, kind, now)
            k, _ = queue(s, c, pid, kind, w, dict(about, key=f"OUT-{entry}-{way}", answers=entry, emergency=key), way=way); did, why = go(s, c, k); got = store.get(c, "conversation", k); sent.append(dict(message=k, kind=kind, way=way, words=w, language=st["language"], at=got.get("sent_at"), landed=bool(got.get("reached_phone_at")), blocked=way == "text" and st["state"] == "stopped" or None, why=why))
    with as_line(s, by) as c:
        now = now_of(c); called = []
        for seat, after in m.ORDER:
            p = route.get(seat)
            if not p or any(x["person"] == p for x in called): continue
            start = now + timedelta(seconds=after); r = phones.send(c, f"{key}-{p}", "voice", staff=p); called.append(dict(seat=seat, person=p, name=(c.execute("select name from person where person_id = %s", (p,)).fetchone() or {}).get("name"), starts=iso(start), picked_up=bool(r and r["picked_up"])))
            tell(c, f"{key}-{p}", p, "Could be an emergency", f"{st['first']} {st['last']} needs somebody now. Can you take it? Say what you'll do." + (" " + m.CAREFUL if hush else ""), pid, "On tonight's list" if v["key"] else "The office has the line", emergency=key, starts=iso(start))
        store.put(c, "emergency", key, dict(words_sent=sent, called=called), pid, why="Called people"); return key
def answers_of(b): return {x["person"]: x for x in (b.get("her_answer") or {}).get("people", [])}
def accept(s, key, person, will=None, by=None):
    """The first one to say what they'll do has it. Everyone else hears by name that it's handled (PRP-23)."""
    with as_line(s, by) as c:
        lock(c, key); b = store.get(c, "emergency", key)
        if not b: raise Not("That isn't here.")
        n = c.execute("select name, role from person where person_id = %s", (person,)).fetchone(); now = now_of(c); pid = c.execute("select patient_id from part where source = 'emergency' and record_key = %s limit 1", (key,)).fetchone()["patient_id"]
        if b.get("has_her") and b["has_her"]["person"] != person: raise Not(f"{b['has_her']['name']} has this one. You're clear.")
        if not (will or "").strip(): raise Not("Say what you'll do. Picking up isn't the same as having it.")
        store.put(c, "emergency", key, dict(has_her=dict(person=person, name=n["name"], role=n["role"], at=iso(now), will=will.strip()[:300])), pid, why="Somebody has it"); st = store.get(c, "patients", pid)
        for x in b["called"]:
            if x["person"] != person: tell(c, f"{key}-{x['person']}-clear", x["person"], "You're clear", f"{n['name']} has {st['first']} {st['last']}. You're clear.", pid, "They were called too", emergency=key)
        event(c, f"{key}-{person}", "accepted", dict(words=will.strip()[:300], at=iso(now)), pid, who=n["name"], kind="Message")
def cant(s, key, person, by=None):
    with as_line(s, by) as c:
        lock(c, key); b = store.get(c, "emergency", key); people = [x for x in (b.get("her_answer") or {}).get("people", []) if x["person"] != person] + [dict(person=person, did="can't take it", at=iso(now_of(c)))]
        upd(c, "emergency", key, dict(her_answer={**(b.get("her_answer") or {}), "people": people}), "Can't take it")
def hand(c, key, person, name, now): upd(c, "emergency", key, dict(has_her=dict(person=person, name=name, at=iso(now), will="Took over when the line stopped answering")), "Somebody else has it now")
def proof(s, key, which, words_, person, by=None):
    """What somebody learned. Only four things say help has the patient, and 'I called 911' isn't one of them (HH-587)."""
    with as_line(s, by) as c:
        lock(c, key); b = store.get(c, "emergency", key); now = now_of(c); n = c.execute("select name from person where person_id = %s", (person,)).fetchone()["name"]; h = (b.get("her_answer") or {}); said = h.get("said", []) + [dict(proof=which if which in m.PROOFS else None, words=words_, by=n, at=iso(now))]; got = m.help_has(said)
        upd(c, "emergency", key, dict(her_answer={**h, "said": said}, help_established="yes" if got else "not known", how_we_know=got and dict(says=got["says"], words=got["words"], by=got["by"], at=got["at"])), "What was learned"); return bool(got)
ENDS = {"reached": "Help reached them", "not one": "It wasn't an emergency"}
def end(s, key, person, how, words_, by=None):
    """Closes one. 'Help reached them' needs one of the four proofs. 'It wasn't one' needs a nurse who talked with them to say so, in words."""
    with as_line(s, by) as c:
        lock(c, key); b = store.get(c, "emergency", key); n = c.execute("select name, role from person where person_id = %s", (person,)).fetchone(); now = now_of(c); t = " ".join(str(words_ or "").split())[:300]
        if b.get("ended"): raise Not(f"{b['ended']['by']} already closed it.")
        if how not in ENDS: raise Not("Say how it ended.")
        if how == "reached" and b["help_established"] != "yes": raise Not("Nothing shows help reached them yet. Write down what you learned first.")
        if how == "not one" and n["role"] not in ("RN", "Patient care manager", "Director of nursing"): raise Not("A nurse has to say it wasn't one.")
        if not t: raise Not("Say how you know.")
        pid = c.execute("select patient_id from part where source = 'emergency' and record_key = %s limit 1", (key,)).fetchone()["patient_id"]; owed = job(c, pid, "Tell the doctor what happened", "Nurse", "reply-today", key, b["what_she_said"], person=b.get("has_her") or dict(person=person, name=n["name"]), kind="after an emergency", what_done="The doctor's office knows, and the chart says who told them", key=f"AFTER-{key}", why="What's owed after an emergency")
        upd(c, "emergency", key, dict(ended=dict(how=ENDS[how], words=t, by=n["name"], at=iso(now), owed=[owed])), "It's over")
