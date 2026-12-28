"""Who has said yes to each visit (CM01), one visit that has to change (CM05), and what's proved about every message that went out (CM07).

Nothing here decides that a visit is confirmed. engine/messages.py does, from three yeses to the version that stands now. A person taps everything that
goes to a patient, and line.py checks it once more right before it goes. A call leaves who, when and whether anybody picked up, never what was said (HH-623)."""
from collections import Counter
from datetime import date, datetime, timedelta
from urllib.parse import urlencode
from flask import g, request
from .. import drafts, engine, line, messages as m, phones, store
from ..cover import FULL_DAY, Day, clash, crowd, load, minutes, no_license, when
from ..engine.lines import book, many
from ..engine.messages import STATES
from ..kernel import FIELD_ROLES
from ..rules.dates import day as on_
from ..ui import desk as d
from ..ui.care import step as rung
from ..ui.html import el, j
from ..words import DISCIPLINE, VISIT, short_day

OFFICE = {"Founder", "Scheduler", "Patient care manager", "Branch manager", "Director of nursing", "Administrator"}          # who may put a time on anybody's visit. A clinician does it for their own
DECIDES = OFFICE - {"Scheduler"}          # who may move a visit out of the week it was ordered for (HH-143)
CHIPS = (("", "All visits"), ("Patient", "Patient follow-up"), ("Clinician", "Clinician pending"), ("Schedule", "Chart conflict"), ("Confirmed", "Confirmed"))
SHORT = {"asked": "Wait", "clinician": "Get reply", "conflict": "Reconcile", "no answer": "Call", "not delivered": "Call", "refused": "Find out why", "canceled": "Four answers", "another time": "Offer time", "can't reach": "Find them", "hospital": "Hold it", "elsewhere": "Find out where", "somebody else": "Call",
         "no cover": "Find cover", "no door": "Find them now", "held": "Wait for result", "told old": "Tell them", "not safe": "Another way", "order ended": "Hold it", "not approved": "Ask the plan", "died": "Stop", "no word": "Find out"}
MOVES = ("conflict", "another time", "canceled", "told old", "no cover", "refused")          # the ones a changed time can settle
SAID = line.SAID
HOW = ("In person, at a visit", "On the phone", "Through a caregiver", "On another system")
WHY = ("The patient asked", "The clinician's day changed", "The schedule was wrong", "Weather or the road", "The patient was in the hospital")
PAGE, SOON = 8, timedelta(hours=2)
STARTS = (8, 10, 13, 15)          # when a two-hour window can begin, so one doesn't run past 5
PURPOSE = {"visit": "Visit question", "visits": "A day's visits", "changed": "Visit moved", "times": "Times to pick from", "call": "Call about a visit", "late": "Running late", "confirmed": "You're set", "sign-up": "Sign-up", "supplies": "Supplies question", "supplies-coming": "Supplies on the way", "refill": "Refill question", "anything-new": "Anything new", "closed": "Office closed", "stopped": "Texts stopped"}

def at(t): return datetime.fromisoformat(str(t)[:16]) if t else None
def hour(t): t = at(t); return f"{t:%-I:%M %p}" if t.minute else f"{t:%-I %p}"
def span(a, b): return f"{hour(a)} – {hour(b)}" if a and b else hour(a) if a else "No time yet"
def stamp(t, now): t = at(t); return hour(t) if t.date() == now.date() and (t.hour or t.minute) else f"{t:%b} {t.day}"
def said_at(t, now): t = at(t); return hour(t) if t.date() == now.date() else f"{short_day(t)}, {hour(t)}"
def long_day(x): x = date.fromisoformat(str(x)[:10]); return f"{x:%a, %b} {x.day}"
def brief(name): a, *b = str(name or "Nobody").split(); return f"{a[0]}. {b[-1]}" if b else a
def left(t, now):
    """How long is left, to the minute, or how late it already is."""
    n = int((at(t) - at(now.isoformat())).total_seconds() // 60); h, r = divmod(abs(n), 60); days, h = divmod(h, 24); words = " ".join(x for x in (many(days, "day") if days else "", f"{h} h" if h else "", f"{r} min" if r and not days else "") if x) or "0 min"; return f"{words} left" if n >= 0 else f"{words} late"
def kind_of(b): n = VISIT.get(b["visit_type"], "Visit"); return b["town"] if n.startswith("Routine") or b["discipline"] == "AIDE" else n          # the town helps more than "routine" does
def title_(b): n = VISIT.get(b["visit_type"], "Visit"); return f"{b['role']} visit" if n.startswith("Routine") and b["role"] else n
def how_(y): return y["how"][:1].lower() + y["how"][1:]
def last4(n): return "••• " + str(n or "")[-4:] if n else "No number"
def named(x): return x.get("name") if isinstance(x, dict) else x

# ---- Reading the visits

def visits(c, now, *, patient=None, key=None):
    """Every visit from yesterday to eight days out that this person may see. The database leaves out the rest."""
    l = [dict(r["body"], branch=r["branch"]) for r in store.worked(c, "visit-yes", patient=patient, key=key)]; folk = {r["record_key"]: r for r in c.execute("select record_key, body->>'first' first, body->>'last' last, body->>'address' home from record where source = 'patients' and record_key = any(%s)", (list({b["patient"] for b in l}),))}
    for b in l:
        p = folk.get(b["patient"]) or dict(first=b["patient"], last="", home=""); r = STATES[b["state"]]; tone = r["tone"]
        b.update(first=p["first"], name=f"{p['first']} {p['last']}".strip(), town=(str(p["home"]).split(", ") + ["", ""])[1], needs=bool(b["who"]), tone="violet" if r["chip"] == "Clinician" and tone == "warn" else tone, title=r["name"], means=r["means"])
        b["urgent"] = b["needs"] and (tone == "red" or bool(b["act_by"]) and at(b["act_by"]) - now <= SOON)
    return l
def stands_at(c, ids):
    """Where each visit stands, for the schedule, My day and the chart, so one change shows everywhere at once (HH-557). Empty for somebody who may not see it."""
    return {r["record_key"]: dict(STATES[r["s"]], state=r["s"]) for r in c.execute("select record_key, body->>'state' s from worked_out where source = 'visit-yes' and record_key = any(%s)", (ids,))}
def one(c, vid, now): return next((b for b in visits(c, now, key=vid) if b["visit"] == vid), None)
def rank(b): return b["state"] == "made", b["state"] == "confirmed", not b["needs"], b["tone"] != "red", b["act_by"] or "9", b["start"] or "9", b["name"], b["visit"]
def texts(b): return "A text" in b["ways"]
def timed(b): return bool(b["window"])
def heard_old(b): return any(q["at"] and q["version"] != b["version"] for q in b["asked"]) or any(y["side"] == "patient" and y["said"] == "yes" and y["version"] != b["version"] and not y.get("told") for y in b["answers"])          # somebody told the patient an older version, or heard a yes to one
def agreed(b, side): y = b[f"{side}_yes"]; return bool(y and y["good"] == "yes")

def step(b):
    if b["state"] in ("made", "confirmed"): return b["title"]
    if b["state"] == "not asked": return "Pick a time" if not timed(b) else "Ask by text" if texts(b) else "Call"
    return SHORT.get(b["state"], b["next"])
def reply(b):
    """The patient's answer in a word or two, and whether it needs a look."""
    y, went = b["patient_yes"], [q for q in b["asked"] if q["at"]]
    if y and not (went and went[-1]["at"] > y["at"] and y["good"] != "yes"): return ("Agreed" if y["tie"] == "patient" else brief(y["who"]), "") if y["good"] == "yes" else ("Agreed to the old one" if y["said"] == "yes" else {"another time": "Another time", "can't": "Canceled", "no": "Said no"}.get(y["said"], y["said"]), "warn")
    if went: return ("No reply yet" if went[-1]["landed"] else "Text failed" if went[-1]["way"] == "text" else "No pickup"), "warn"
    return ("Told before", "warn") if any(y.get("told") for y in b["answers"]) else ("Not asked", "warn" if b["status"] == "scheduled" else "")
def chart(b): return ("Can't check", "red") if not b["chart"]["good"] and b["status"] in ("scheduled", "done") else ("Conflict", "red") if b["state"] == "conflict" else ("Moved", "warn") if b["state"] == "told old" else ("No time yet", "warn") if b["status"] == "scheduled" and not timed(b) else ("Missed", "red") if b["status"] == "missed" else ("Match", "muted")

def changed(a, v, names):
    """What one version changed, in words."""
    if a["date"] != v["date"]: return "Moved to another day", f"{long_day(v['date'])}" + (f", {span(v['planned_start'], v['planned_end'])}" if v["planned_start"] else "")
    if a["staff_id"] != v["staff_id"]: return "Someone else is going", f"{names.get(v['staff_id'], 'Nobody')} in place of {names.get(a['staff_id'], 'nobody')}"
    if a["planned_start"] != v["planned_start"] or a["planned_end"] != v["planned_end"]: return ("Time changed" if a["planned_start"] else "Time set"), span(v["planned_start"], v["planned_end"]) + (f" replaces {span(a['planned_start'], a['planned_end'])}" if a["planned_start"] else "")
    return ("The address changed", "It's at the new address now") if a["address"] != v["address"] else ("The kind of visit changed", VISIT.get(v["visit_type"], "Visit"))
def story(b, now, names, more=()):
    """Everything that happened to one visit, oldest first: each version, each time somebody was asked, and each answer with the version it was given for (HH-550, 552, 562)."""
    out, L = [], b["versions"]
    for a, v in zip([None] + L, L):
        t, s = changed(a, v, names) if a else ("Put on the schedule", f"{long_day(v['date'])} with {names.get(v['staff_id'], 'nobody yet')}" + (f", {span(v['planned_start'], v['planned_end'])}" if v["planned_start"] else "")); out.append((str(v["at"]), 0, t, f"{s} · Version {v['n']}", "cyan"))
    for q in b["asked"]:
        if q["at"]: call = q["way"] == "voice"; out.append((q["at"], 1, "Called" if call else "Offered other times" if q["kind"] == "times" else "Told what changed" if q["kind"] == "changed" else "Asked by text", ("Somebody picked up" if call else "It reached the phone") if q["landed"] else ("Nobody picked up" if call else "It never got there"), "cyan" if q["landed"] else "warn"))
    for y in b["answers"]:
        ok = m.still_good(next((v for v in L if v["n"] == y["version"]), None), L[-1])[0] == "yes" and y["may"] != "no"
        if y.get("told"): out.append((y["at"], 1, "Reminded by text, before FAITH", f"{span(*y['told'])}. " + (f"They wrote “{y['words']}”" if y["words"] else "No answer on file"), "cyan" if y["said"] == "yes" else "warn")); continue
        who = ", ".join(x for x in (y["how"], y["tie"].capitalize() if y["tie"] not in ("patient", "clinician") else "", f"heard by {named(y['heard'])}" if y.get("heard") else "") if x); out.append((y["at"], 2, f"{y['who']} said yes" if y["said"] == "yes" else f"{y['who']} can't go" if y["side"] == "clinician" else f"{y['who']} {SAID.get(y['said'], y['said'])}",
            f"{who} · To version {y['version']}" + (". Nobody has said they may speak for the patient" if y["may"] == "no" else ". That version is gone" if y["said"] == "yes" and not ok else ""), "red" if y["said"] == "no" else "cyan" if ok and y["said"] == "yes" else "warn"))
    out += more; out.sort(key=lambda x: (x[0], x[1])); out = [(stamp(t, now), *r) for t, _, *r in out]
    if b["state"] == "confirmed": out.append((stamp(max(b["patient_yes"]["at"], b["clinician_yes"]["at"], str(L[-1]["at"])), now), "All three agree", f"Same visit, clinician and time on version {b['version']}.", "mint"))
    elif b["state"] != "made": out.append(("Open", b["next"].split(". ")[0], b["means"] + ".", b["tone"]))
    return out
def timeline(l, most=4):
    draw = lambda l: d.wrap("sc-events vy-ev", *[d.wrap(f"sc-event {tone}", el("time", t), el("i"), el("div", el("b", h), el("p", s))) for t, h, s, tone in l]); early = l[:-most] if len(l) > most + 1 else []
    return j(el("details", el("summary", many(len(early), "earlier step")), draw(early), cls="vy-early") if early else "", draw(l[len(early):]))

# ---- The order, the day and the plan behind one visit

def ordered(s, pid, b):
    """What the order asks for in the week this visit sits in. FAITH reads the order itself, because a scheduler can't open one, and only the counts come back."""
    p, ag = engine.chart(s, pid); bk = book(p, ag); x = on_(b["date"]); ep = next((e for e in reversed(bk.eps) if e.soc <= x), None); w = ep and next((w for w in ep.plan.get(b["discipline"], ()) if w[0] <= x <= w[0] + timedelta(6) and w[1]), None)
    if not w: return None
    end = w[0] + timedelta(6); mine = [v for v in bk.visits if v["discipline"] == b["discipline"] and w[0] <= on_(v["date"]) <= end]; made, coming = sum(v["status"] == "done" for v in mine), sum(v["status"] == "scheduled" and v.key != b["visit"] for v in mine)
    return dict(first=w[0].isoformat(), last=end.isoformat(), ordered=w[1], made=made, coming=coming, owed=max(w[1] - made - coming, 0), last_week=end == bk.last_ordered(ep, b["discipline"]))
def deadline(c, b):
    """The first and last day this kind of visit can happen, when a rule sets one. From the engine's own dates."""
    r = next((r["body"] for r in store.worked(c, "clock", b["patient"]) if r["body"]["visit_type"] == b["visit_type"] and ":visits:" not in r["key"] and r["body"]["state"] in ("open", "due soon") and r["body"]["due"]), None); return (r["opens_on"], r["due"][:10], r["name"]) if r else (None, None, None)
def trouble(c, b, start, end):
    """What stands in the way of a time: (why it can't be, what to know before it's saved)."""
    D = Day(c, start[:10]); slot = (minutes(start), minutes(end)); who = b["staff_name"].split()[0] if b["staff_name"] else "Nobody"; near = [v for v in D.on if v["patient_id"] == b["patient"] and v["visit_id"] != b["visit"] and v["status"] == "scheduled" and (w := when(v)) and clash(w, slot) and "AIDE_SUP" not in (v["visit_type"], b["visit_type"])]
    if near: return f"{DISCIPLINE.get(near[0]['discipline'], 'Another visit')} is planned for {span(near[0].get('planned_start'), near[0].get('planned_end'))} in the same home. Pick a time that doesn't overlap.", None
    if b["staff"] and all(p["id"] != b["staff"] for p in D.folk): return f"{who} doesn't make visits here now. Find someone else first.", None          # A
    if (b["staff"], D.day) in D.gone: return f"{who} is off that day. Find someone else first, or pick another day.", None
    mine = D.of(b["staff"], b["visit"]); over = [v for v in mine if v["status"] == "scheduled" and (w := when(v)) and crowd(w, v["visit_type"], slot, b["visit_type"], D.took)]; total = load(mine + [dict(visit_type=b["visit_type"])], D.took)
    return None, f"{who} has {'a ' if D.old[b['staff']]['expires'] else ''}{no_license(D.old[b['staff']]).replace('license ended', 'license that ended')}, so somebody else may have to go" if b["staff"] in D.old else f"{who} has {many(len(over), 'other visit')} planned for then" if over else f"That makes {who}'s day longer than {FULL_DAY // 60} hours, with the driving" if total > FULL_DAY else None
def fits(c, s, b, week, now, most=3):
    """Times that pass all three tests (HH-219): the same clinician is free, the ordered week still adds up and no deadline is touched. Each one says why it works."""
    opens, due, _ = deadline(c, b); first = max(now.date().isoformat(), opens or "", week["first"] if week else ""); last = min(x for x in (week["last"] if week else (on_(b["date"]) + timedelta(6)).isoformat(), due) if x); held = [o for r in store.find(c, "visit-time") if r["body"].get("state") in ("offered", "agreed") and str(r["body"].get("held_until") or "") > line.iso(now) and r["body"]["visit"] != b["visit"] for o in r["body"].get("offered") or [] if o.get("staff") == b["staff"]]; days = []; x = date.fromisoformat(first)
    # Median durations are the same for every date in this one search.
    # Load them afresh on each call. Never share them between requests.
    durations = None
    while x.isoformat() <= last and len(days) < 7:
        D = Day(c, x.isoformat(), durations=durations)
        durations = D.took
        mine = D.of(b["staff"], b["visit"]); home = [v for v in D.on if v["patient_id"] == b["patient"] and v["visit_id"] != b["visit"]]; busy = [w for v in mine + home if (w := when(v))] + [(minutes(o["start"]), minutes(o["end"])) for o in held if o["start"][:10] == D.day]
        ok = any(p["id"] == b["staff"] for p in D.folk) and b["staff"] not in D.old and (b["staff"], D.day) not in D.gone and (x.weekday() < 5 or mine) and load(mine + [dict(visit_type=b["visit_type"])], D.took) <= FULL_DAY; slots = []
        for h in STARTS if ok else ():
            a, z = f"{D.day}T{h:02d}:00", f"{D.day}T{h + 2:02d}:00"
            if at(a) - now > SOON and a != (b["window"] or [None])[0] and not any(clash(w, (h * 60, h * 60 + 120)) for w in busy): slots.append(dict(start=a, end=z, staff=b["staff"], words=f"{at(a):%a} {line.hour(a)} to {line.hour(z)}", why=f"{b['staff_name'].split()[0]} is free and has {many(len(mine), 'other visit')} that day" if mine else f"{b['staff_name'].split()[0]} has nothing else that day"))
        days.append(slots)
        # Each day contributes one option before any day gets a second.
        if sum(bool(options) for options in days) >= most:
            break
        x += timedelta(1)
    out = []
    while len(out) < most and any(days): out += [l.pop(0) for l in days if l][:most - len(out)]          # one from each day first, so there's a real choice
    return sorted(out, key=lambda o: o["start"])
def by_voice(b, now):
    """Why this change takes a person's voice and not only a text (HH-219, HH-553)."""
    y = b["patient_yes"]; told = [q["version"] for q in b["asked"] if q["landed"] and q["version"]] + ([y["version"]] if y else []); old = next((v for v in b["versions"] if told and v["n"] == max(told)), None)
    if b["visit_type"] in ("SOC", "ROC"): return "It's the first visit"
    if old and old["staff_id"] != b["staff"]: return "Someone else is coming"
    return "It starts within the hour" if b["window"] and now <= at(b["window"][0]) <= now + timedelta(hours=1) else None

# ---- What went out, and how far it got

def outbound(c, now):
    """Every message FAITH wrote to a patient, with where it stands. Sent, delivered and answered are three facts."""
    never = {r["t"]: r["why"] for r in c.execute("select body->>'thread' t, body->'proof'->>'why' why from record where source = 'communication-event' and body->>'stage' = 'never arrived'")}; rows = store.find(c, "conversation"); back = {r["body"]["about"].get("answers") for r in rows if r["body"]["about"].get("direction") == "In"}; instead = {r["body"]["about"].get("instead") for r in rows if r["body"].get("reached_phone_at")}; out = []
    for r in rows:
        b = r["body"]; a = b["about"]
        if a.get("direction") != "Out": continue
        h = a.get("held") or {}; did = h.get("did"); call = a.get("way") == "voice"
        if b.get("sent_at"): s = ("Answered", "mint", "done") if r["key"] in back else ("Called instead", "mint", "done") if r["key"] in instead else (("Picked up" if call else "Reached the phone"), "mint", "done") if b.get("reached_phone_at") else ("Call again" if call else "Call", "warn", "call") if r["key"] in never else ("Check receipt", "violet", "receipt")
        else: s = {"drop": ("Dropped", "mute", "dropped"), "change": ("Out of date", "warn", "dropped"), "person": ("Call", "red", "call")}.get(did, ("Waiting", "cyan", "waiting"))
        why = h.get("why") or never.get(r["key"]); out.append(dict(key=r["key"], pid=b["patient"], branch=r["branch"], at=b.get("sent_at") or h.get("at") or line.iso(r["first_known"]), sent=b.get("sent_at"), kind=a.get("kind") or "call", way=a.get("way") or "text", visit=a.get("visit"), version=a.get("version"), words=b.get("words"), by=b["from_whom"], company=a.get("company"), tag=s[0], tone=s[1], where=s[2], why=why, until=a.get("worth_until"), approved=a.get("approved_by"), group=a.get("group")))
    return sorted(out, key=lambda x: ({"call": 0, "waiting": 1, "receipt": 2, "dropped": 3, "done": 4}[x["where"]], x["at"] or ""), reverse=False)

def routes(app, k):
    k_me = lambda: dict(person_id=g.me["person_id"], name=g.me["name"], role=g.me["role"])
    def may_time(b): return k.may_write("visits") and (g.me["role"] in OFFICE or b["staff"] == g.me["person_id"])
    def page(vid): return f"/communications/visits?day=all&pick={vid}"
    def reach(pid):
        """The patient's line, read with FAITH's own eyes. Only the last four digits ever reach a page."""
        return line.as_faith(k.s, pid)

    # ---- The sheets both visit pages use

    def private(b, now):
        """A complaint near this visit. Whoever handles complaints reads it. Everyone else is told something is held back, and who to ask (HH-562)."""
        l = line.complaints(k.s, b["patient"], now)
        if g.me["role"] in line.MINDS: return [(x["at"], 3, f"{x['by'] or 'The patient'} complained", f"“{x['words']}”. The clinician doesn't see this here", "warn") for x in l]
        return [(max(x["at"] for x in l), 3, "Something is held back", f"It isn't yours to read. Ask {line.boss(k.s, b['patient'])}.", "warn")] if l else []

    def ask_words(c, b, st, whole=False):
        """The exact text that would go, or why none can."""
        if not timed(b): return None, "Pick a time first. A text has to say when somebody's coming."
        if not texts(b): return None, "The number is a landline" if st["kind"] == "Landline" else f"{m.STATE[st['state']][1]}" if st["state"] != "on" else f"Nobody has checked the words in {st['language']} yet"
        if agreed(b, "patient"): return None, f"{b['first']} already said yes to this time, so nobody asks again"
        told = heard_old(b); why = told and by_voice(b, k.now(c))
        if why: return None, f"{why}, so a person calls"
        try:
            if whole and len(l := line.same_day(c, b["patient"], b["visit"])) > 1 and not told: return line.day_words(k.s, c, st, l, k.now(c))[0], None          # everything that day in one message (HH-554)
            return line.compose(k.s, st, "changed" if told else "visit", k.now(c), line.visit_facts(c, b["visit"], b["patient"]), line.first_name(c, b["staff"]))[0], None
        except line.Not as x: return None, str(x)
    def practice_note(): return d.txt("This is the practice line, so nothing reaches a real phone. Nobody has approved these words for real patients yet.")

    def sheets(c, b, now, back):
        """Everything that can be done to one visit: {name: (button words, dialog or link, why it's off)}. The two that fit its state go first."""
        out, u, me = {}, f"/communications/visits/{b['visit']}", g.me["person_id"]; hid = dict(seen=b["version"], back=back); live = b["status"] == "scheduled"; first, clin = b["first"], (b["staff_name"] or "the clinician").split()[0]; mine = b["staff"] == me
        if not live and not b["needs"] or not k.may_write("confirmation"): return out
        st = reach(b["patient"]); w = b["window"] or None; use = line.usual(c, b["visit"]) if b["date"] >= now.date().isoformat() else None; a, z = w or ((use["start"], use["end"]) if use else ("", "")); clockset = lambda: d.grid(2, d.say("start", "From", "time", a[11:16], need=True), d.say("end", "To", "time", z[11:16], need=True))
        if may_time(b): out["time"] = ("Change the time" if w else "Pick a time", d.dialog("time", f"When should {clin} come?", d.form(u + "/time", d.txt(f"{long_day(b['date'])}. " + (f"It's {span(*w)} now. A new time needs new answers." if w else f"{use['why']}. Change it if you know better." if use else "")), clockset(), save="Save the time", **hid)), None)
        told = heard_old(b); day_ = line.same_day(c, b["patient"], b["visit"]) if live and not told and timed(b) and texts(b) else []; whole = len(day_) > 1; text, no = ask_words(c, b, st, whole)
        out["ask"] = ("Tell them by text" if told else f"Ask about {'both' if len(day_) == 2 else f'all {len(day_)}'} that day" if whole else "Ask by text", d.dialog("ask", f"Text {first}", d.stack(d.wrap("vy-text", text), d.txt(f"To {last4(st['number'])}, from the agency's number."), d.txt(f"{first} hears about the whole day once, and each visit still gets its own answer.") if whole else "", practice_note(), d.do("Send it", u + "/ask", "primary", whole="yes" if whole else "", **hid))) if text else "", no)
        ways = [x for x in b["ways"] if x != "A text"]; out["call"] = (f"Call {first}", d.dialog("call", f"Call {first}", d.stack(d.txt((f"{ways[0]} to {last4(st['number'])}. " if ways else "") + "They'll see the agency's number, never yours."), d.note("Get an interpreter on the line first", st["language"]) if st["interpreter"] or st["language"] != "English" else "", d.txt("FAITH keeps who called, when, and if anybody picked up. It doesn't record the call or keep what was said."), d.do("Call now", u + "/call", "primary", n=sum(q["way"] == "voice" for q in b["asked"]), **hid), d.txt("This is the practice line, so no real phone rings."))) if ways else "", None if ways else m.STATE[st["state"]][1])
        h = st["helper"] or {}; tie = h.get("reaches") or (st["helper_tie"] if st["helper_tie"] not in (None, "", "None") else None); people = [("patient", f"{b['name']}, the patient")] + ([("helper", f"{tie}, who helps {first}" + ("" if line.may_speak(st) else ". Nobody has said they may answer"))] if tie else []) + [("somebody", "Somebody else who answered")]
        out["yes"] = ("Write down an answer", d.dialog("yes", f"{first} already answered", d.form(u + "/answer", d.say("said", "What was the answer?", options=[("yes", "Yes, that time works"), ("another time", "Another time would be better"), ("can't", "Not this one, but keep the visits coming"), ("no", "They don't want this care")]), d.say("who", "Who said it?", options=people), d.say("how", "How did you hear it?", options=HOW, value=HOW[0] if mine or g.me["role"] not in OFFICE else HOW[1]),
            clockset() if may_time(b) else "", d.txt("Nobody will ask them again about this time." + (" It counts as your own yes too." if mine else "")), save="Write it down", **hid)), None if timed(b) or may_time(b) else "The visit has no time yet, and only scheduling can pick one")
        out["mine"] = ("I'll be there" if mine else f"{clin}'s answer", d.dialog("mine", "Can you make this one?" if mine else f"What did {clin} say?", d.stack(d.txt(f"{b['name']}, {long_day(b['date'])}, {span(*w) if w else 'no time yet'}."), *([] if mine else [d.txt("Write this down only after you've heard it from them.")]), d.flex(d.do("Yes, I'll be there" if mine else f"{clin} said yes", u + "/clinician", "primary", said="yes", **hid), d.do("I can't go" if mine else f"{clin} can't go", u + "/clinician", said="can't", ask="This opens the visit up so scheduling can find somebody else.", **hid)))),
            None if not agreed(b, "clinician") else f"{clin} already said yes to this version")
        if not mine: out["nudge"] = (f"Ask {clin}", d.dialog("nudge", f"Ask {clin} to say yes", d.stack(d.txt(f"{clin} gets a message inside FAITH: “Can you make {first} on {long_day(b['date'])}{', ' + span(*w) if w else ''}? Say yes in Visit confirmations.”"), d.do(f"Ask {clin}", u + "/nudge", "primary", **hid))), None if b["staff"] else "Nobody is on this visit yet")
        if live and b["date"] == now.date().isoformat() and (mine or g.me["role"] in OFFICE) and b["staff"]: out["late"] = ("Running late", d.dialog("late", f"How late is {'your' if mine else clin + chr(39) + 's'} visit?", d.stack(d.txt(f"{first} gets one text: who's late and by how much. It never says why."), d.flex(*[d.do(f"{n} minutes", u + "/late", minutes=n, **hid) for n in line.LATE]), practice_note())), None if texts(b) else f"{first} can't get a text. Call instead")
        folk = c.execute("select person_id, name, role from person where kind = 'person' and active and (person_id = %s or branch = %s and role = any(%s) or role = 'Director of nursing') order by role <> 'Scheduler', role, name", (b["staff"], b["branch"], ["Scheduler", "Patient care manager"])).fetchall(); seat = (b["who"] or {}).get("seat"); lead = next((p["person_id"] for p in folk if p["person_id"] != me and (p["role"] == seat or seat == "Clinician" and p["person_id"] == b["staff"])), "")
        out["give"] = ("Give it to somebody", d.dialog("give", "Who should have this?", d.form(u + "/give", d.say("to", "Give it to", options=[(p["person_id"], f"{p['name']}, {p['role']}") for p in folk if p["person_id"] != me], value=lead), d.say("limit", "When do they need to act?", options=[("reply-now", "Within the hour"), ("reply-today", "Today")], value="reply-now" if b["urgent"] else "reply-today"), d.txt(f"They'll see: {b['next']}. It stays on this list until the visit is settled."), save="Give it to them", **hid)), None)
        return out if live and b["state"] != "died" else {x: out[x] for x in ("call", "give") if x in out and (x == "give" or b["state"] != "died")}          # a missed visit can be called about and given away. Nobody calls or texts the number of a patient who died
    def order(b):
        """Which two buttons a visit's state calls for."""
        s, mine = b["state"], b["staff"] == g.me["person_id"]
        if s in ("no word", "not approved", "held", "order ended", "elsewhere", "not safe", "hospital", "died"): return ["give", "call" if s not in ("died", "hospital") else "none"]
        if s in ("refused", "can't reach", "somebody else") or b["status"] == "missed": return ["call", "give"]
        if not timed(b): return ["time", "yes"]
        if s in ("not asked", "told old"): return ["ask" if texts(b) and not (s == "told old" and by_voice(b, b["now"])) else "call", "yes"]
        if s in ("asked", "no answer", "not delivered"): return ["yes", "call"] if s == "asked" else ["call", "yes"]
        return ["mine", "none"] if mine and not agreed(b, "clinician") else ["nudge", "mine"] if s == "clinician" else ["change", "call"]
    def buttons(b, sh, now, back):
        """The next thing to do, the one after it, and the rest behind one button."""
        b["now"] = now; other = {}
        if k.may_open("CM05") and b["status"] == "scheduled": other["change"] = ({"conflict": "Resolve the change", "another time": "Offer another time", "canceled": "See the four answers"}.get(b["state"], "Change this visit"), f"/communications/visits/{b['visit']}/change", None)
        if k.url("OP06") and b["status"] == "scheduled": other["cover"] = ("Find someone who can go", f"/operations/coverage?for={b['visit']}", None)
        if k.may("patients"): other["chart"] = ("Open the chart", f"/patients/{b['patient']}", None)
        if k.url("OP05"): other["board"] = ("See on schedule", f"/operations/schedule?day={b['date']}", None)
        if k.url("CM02"): other["talk"] = ("Open the conversation", k.url("CM02", patientId=b["patient"]), None)
        if k.url("APR") and b["state"] == "not approved": other["plan"] = ("Ask the plan", "/operations/approvals", None)
        all_ = {**sh, **other}; want = {"no cover": ["cover"], "not approved": ["plan"], "confirmed": ["board", "change"], "made": ["chart"], "another time": ["change", "call"], "canceled": ["change", "call"], "conflict": ["change"], "hospital": ["give", "chart"]}.get(b["state"], []) + (order(b) if sh else []) + ["chart"]
        lead = [x for x in dict.fromkeys(want) if x in all_ and not all_[x][2]][:2]; rest = [x for x in all_ if x not in lead]
        def press(x, tone=""): t, to, off = all_[x]; return d.btn(t, tone=tone, off=off) if off else d.btn(t, to, tone) if isinstance(to, str) and to.startswith("/") else d.btn(t, tone=tone, open=x)
        more = d.dialog("more", "More for this visit", d.stack(*[j(press(x), d.txt(all_[x][2])) if all_[x][2] else press(x) for x in rest])) if rest else ""
        return lead, press, more, [v[1] for x, v in sh.items() if v[1] and not v[2]]

    # ---- CM01

    @k.screen("CM01", needs=["visit-yes"])
    def confirmations():
        """Every visit, and which of the three yeses is missing."""
        k.fresh(); a = request.args; field_ = g.me["role"] in FIELD_ROLES
        with k.seen() as c:
            now = k.now(c); today = now.date(); every = visits(c, now); names = k.names(c); pick = a.get("pick"); want = a.get("day", "")
            if pick and "day" not in a: want = next((b["date"] for b in every if b["visit"] == pick), "")
            which = want if want == "all" else next((want for b in every if b["date"] == want), today.isoformat()); who = a.get("who", g.me["person_id"] if field_ else ""); who = "" if who == "all" else who
            test = dict(who=lambda b, x: b["staff"] == x, disc=lambda b, x: b["discipline"] == x, branch=lambda b, x: b["branch"] == x, town=lambda b, x: b["town"] == x, state=lambda b, x: b["state"] == x, urgent=lambda b, x: b["urgent"]); on = {n: v for n in test if (v := who if n == "who" else a.get(n))}
            Q = lambda **n: "/communications/visits?" + urlencode({y: z for y, z in {"day": want, "chip": a.get("chip"), "by": a.get("by"), **on, **({"who": who or "all"} if field_ else {}), "pick": pick, "at": a.get("at"), **n}.items() if z})
            that = [b for b in every if which == "all" or b["date"] == which]; kept = [b for b in that if all(test[n](b, v) for n, v in on.items())]; chip = a.get("chip") if a.get("chip") in dict(CHIPS) else ""; show = sorted((b for b in kept if not chip or STATES[b["state"]]["chip"] == chip), key=rank); hidden = [b for b in every if b["urgent"] and b not in show]
            groups = {}; [groups.setdefault(b["patient"], []).append(b) for b in show]; lines = [(l[0], l) for l in groups.values()] if a.get("by") == "patient" else [(b, [b]) for b in show]
            sel = next((b for b in every if b["visit"] == pick), None) or (lines[0][0] if lines else None); start = int(a["at"]) if a.get("at", "").isdigit() else next((i // PAGE * PAGE for i, (_, l) in enumerate(lines) if sel in l), 0); start = min(start, max(len(lines) - 1, 0) // PAGE * PAGE); shown = lines[start:start + PAGE]
            k.note(c, "read", "Visit confirmations", sel and sel["patient"], day=which, visits=len(show)); sh = sheets(c, sel, now, Q(pick=sel["visit"])) if sel else {}; jobs = [r["body"] for r in store.find(c, "promise", sel["patient"]) if (r["body"].get("problem") or {}).get("visit") == sel["visit"] and r["body"]["state"] not in ("done", "proved", "let go")] if sel and k.may("promise") else []
            cover = {b["visit"]: who_else(c, b) for b, _ in shown if b["state"] == "no cover"}; stood = c.execute("select at_clock from worked_state").fetchone()["at_clock"]; stopped = c.execute("select chart_stopped t from agency_clock").fetchone()["t"]
        def row(b, l):
            r, rt = reply(b); ch, ct = chart(b); n = len(l); y = b["clinician_yes"]; hand = "" if b["state"] in ("made", "confirmed") or agreed(b, "clinician") or not timed(b) else " · Can't go" if y and y["said"] != "yes" else " · Pending"; under = f"{many(n, 'visit')}: {', '.join(dict.fromkeys(x['role'] or x['discipline'] for x in l))}" if n > 1 else " · ".join(x for x in (b["role"], kind_of(b)) if x); yes = sum(agreed(x, "patient") for x in l)
            time_ = (span(b["start"], b["end"]) if b["window"] or b["state"] == "made" else "No time yet"); hand = brief(b["staff_name"]) + hand; hand = f"{short_day(b['date'])} · {hand}" if which == "all" else hand; due = b["act_by"] and b["needs"]; low = left(b["act_by"], now) if due else ""
            if b["visit"] in cover: low = f"{len(cover[b['visit']])} could go" if cover[b["visit"]] else "Nobody is free"
            return el("button", el("span", el("strong", b["name"]), el("small", under)), el("span", time_, el("small", hand)), el("span", f"{yes} of {n} agreed" if n > 1 else r, cls="sc-response " + rt), el("span", ch, cls="sc-match " + ct), el("span", el("strong", step(b)), el("small", low, cls="red" if low.endswith("late") else None) if low else "", cls=b["tone"]), d.icon("chevron", 19), cls="sc-layout sc-entry", type="button", aria_pressed="true" if sel in l else "false", data_href=Q(pick=b["visit"], at=str(start) if start else ""))
        count = Counter(STATES[b["state"]]["chip"] for b in kept); chips = el("div", *[el("button", t, el("span", len(kept) if not x else count[x]), type="button", aria_pressed="true" if x == chip else "false", data_href=Q(chip=x, pick="", at="")) for x, t in CHIPS], cls="sc-tabs", role="group", aria_label="Which visits")
        days = sorted({b["date"] for b in every} | {today.isoformat()}); near = {today.isoformat(): "Today", (today + timedelta(1)).isoformat(): "Tomorrow", (today - timedelta(1)).isoformat(): "Yesterday"}
        chooser = el("label", d.icon("calendar", 21), el("select", *[el("option", (near[x] + ", " if x in near else f"{date.fromisoformat(x):%A}, ") + short_day(x), value=Q(day=x if x != today.isoformat() else "", pick="", at=""), selected=x == which) for x in days], el("option", "Every day", value=Q(day="all", pick="", at=""), selected=which == "all"), data_go=True, aria_label="Which day"), d.icon("down", 19), cls="sc-filter")
        pickone = lambda n, label, opts, all_="Everybody": d.say(n, label, options=[("all" if n == "who" and field_ else "", all_)] + opts, value=on.get(n, ""))
        narrow = d.dialog("narrow", "Filter the list", el("form", d.stack(pickone("who", "Clinician", sorted({(b["staff"], b["staff_name"]) for b in every if b["staff"]}, key=lambda x: x[1])), pickone("disc", "Discipline", [(x, DISCIPLINE.get(x, x)) for x in sorted({b["discipline"] for b in every})], "Every discipline"), pickone("branch", "Branch", sorted({b["branch"] for b in every if b["branch"]}), "Every branch") if g.me["branch"] in (None, "", "All") else "", pickone("town", "Town", sorted({b["town"] for b in every if b["town"]}), "Every town"),
            pickone("state", "Where it stands", [(s, STATES[s]["name"]) for s in STATES if any(b["state"] == s for b in every)], "Anything"), pickone("urgent", "How urgent", [("1", "Only what can't wait")], "Any"), d.say("by", "Line by line", options=[("", "Visit by visit"), ("patient", "Patient by patient")], value=a.get("by", "")), el("input", type="hidden", name="day", value=want) if want else "", el("input", type="hidden", name="chip", value=chip) if chip else "", d.flex(el("button", "Show these", cls="btn primary"), d.btn("Clear", "/communications/visits" + ("?who=all" if field_ else "")))), method="get", action="/communications/visits"))
        need = [b for b in kept if b["needs"]]; bare = "/communications/visits?" + urlencode({"day": "all", "urgent": "1", **({"who": "all"} if field_ else {})}); mine_day = [b for b in kept if who and b["status"] == "scheduled" and which != "all"]
        tools = [d.btn("Filter" + (f" ({len(on)})" if on else ""), open="narrow"), d.btn(j("View schedule ", d.icon("calendar", 20)), k.url("OP05") + (f"?day={which}" if which != "all" else "")) if k.url("OP05") else ""]
        whole = day_sheet(mine_day, names.get(who, "Their").split()[0], who, which, Q()) if mine_day and k.may_write("confirmation") and (g.me["role"] in OFFICE or who == g.me["person_id"]) else ""
        if whole: tools.insert(0, d.btn("My whole day" if who == g.me["person_id"] else f"{names.get(who, 'Their').split()[0]}'s whole day", open="whole"))
        first = f"{sorted(need, key=rank)[0]['name']} is first" if need else ""
        top = el("header", el("div", el("h1", "Visit confirmations"), el("p", f"{now:%A, %B} {now.day}, {now.year}", el("span", "·"), f"{now:%-I:%M %p}", el("span", "·"), f"{len(need)} need{'s' if len(need) == 1 else ''} somebody" + (f", and {first}" if first else "") if need else "Nobody is waiting on you")), d.wrap("flex", *tools), cls="sc-title")
        off = d.wrap("vy-hidden", d.icon("alert", 20), el("span", f"{many(len(hidden), 'urgent visit')} {'isn’t' if len(hidden) == 1 else 'aren’t'} in this list"), d.link("Show every urgent one", bare)) if hidden else ""
        pager = [el("a", "Before", href=Q(at=str(start - PAGE), pick="")) if start >= PAGE else "", el("a", "Next", href=Q(at=str(start + PAGE), pick="")) if start + PAGE < len(lines) else ""]; made = sum(b["state"] == "made" for b in kept)
        foot = d.wrap("sc-footer", el("span", f"{start + 1 if shown else 0} to {start + len(shown)} of {many(len(lines), 'patient' if a.get('by') == 'patient' else 'visit')}" + (f", {made} already made" if made else ""), *pager), el("span", d.icon("refresh", 18), f"Schedule last read {said_at(stopped, now)}" if stopped else f"Schedule read {hour(stood)}", cls="red" if stopped else None))
        table = el("section", d.wrap("sc-layout sc-labels", *[el("span", t, cls=x or None) for t, x in (("Patient", ""), ("Window", ""), ("Reply", "sc-response"), ("Chart", "sc-match"), ("Next step", ""))], aria_hidden="true"), *[row(*x) for x in shown] or [d.wrap("pad", d.none("No visits match. Pick another day, or clear the filters."))], foot, cls="sc-card sc-queue", aria_label="Visits")
        side, dialogs = (receipt(sel, sh, now, names, Q(pick=sel["visit"]), jobs, [b for b in every if b["patient"] == sel["patient"] and b["date"] == sel["date"] and b is not sel], Q, cover.get(sel["visit"]), bool(pick)) if sel else ("", []))
        caution = el("p", d.icon("shield", 20), "Confirmation applies to the visit window only. Arrival, care delivered and chart completion are tracked separately. This is the practice line, so nothing reaches a real phone.", cls="sc-caution")
        return k.desk("CM01", d.wrap("sc-root", top, d.wrap("sc-toolbar", chips, chooser), off, d.wrap("sc-confirm", table, side), caution), dialogs=[narrow, whole, *dialogs], custom=True, ctx={"patientId": sel["patient"]} if sel else None)

    def who_else(c, b):
        """Who in the branch could take a visit nobody can make, from the same count the coverage page uses (HH-553)."""
        return [p["name"] for p in Day(c, b["date"]).able(dict(patient=b["patient"], branch=b["branch"], role=b["role"], visit_type=b["visit_type"], start=(b["window"] or [None])[0], end=(b["window"] or [None, None])[1], visit=b["visit"], staff_id=b["staff"], slot=b["visit"])) if p["result"][0] == "Available" and p["id"] != b["staff"]]
    def day_sheet(l, name, who, day, back):
        """One clinician's day in one step (HH-531, 548, 553)."""
        ready = [b for b in l if b["state"] in ("not asked", "told old") and timed(b)]; text = [b for b in ready if texts(b)]; voice = [b for b in ready if not texts(b)]; bare = [b for b in l if not timed(b)]; me = who == g.me["person_id"]
        says = [d.row(t, str(n)) for t, n in (("Can be asked by text", len(text)), ("Need a call: a landline, another language, or no yes to texts", len(voice)), ("Need a time first", len(bare)), ("Already asked or settled", len(l) - len(ready) - sum(not timed(b) for b in l)))]
        return d.dialog("whole", "My whole day" if me else f"{name}'s whole day", d.stack(*says, d.do(f"Ask {many(len(text), 'patient')} by text" if text else "Ask by text", "/communications/visits/ask-day", "primary", off=None if text else "Nobody on this day can be asked by text yet. Pick the times first, and call the rest", staff=who, day=day, back=back), practice_note() if text else "", d.btn("Pick the times", k.url("OP05") + f"?day={day}&who={who}") if bare and k.url("OP05") else "",
            d.do("I can't work this day" if me else f"{name} can't work this day", "/communications/visits/out", ask=f"Every visit still ahead on this day opens up: {len(l)} of them. Their patients aren't told until somebody has a new answer for them.", staff=who, day=day, back=back)))

    def receipt(b, sh, now, names, back, jobs, near, Q, cover, picked):
        """One visit beside the list: what happened to it, what doesn't match, who has it and how long is left."""
        lead, press, more, sheets_ = buttons(b, sh, now, back); f = b["facts"]; last = b["last_contact"]; who = b["who"]; has = next((j_["has_it"].get("name") or j_["has_it"].get("seat") for j_ in reversed(jobs) if j_["problem"]["kind"] != "complaint"), None) or ((who["name"] or who["seat"]) if who else "Nobody has to act")
        rows = [("Last contact", f"{ {'text': 'Text', 'voice': 'Call', 'phone': 'Call', 'voicemail': 'Voicemail'}.get(last['way'], last['way'])} {'from' if last['direction'] == 'In' else 'to'} {b['first']}, {said_at(last['at'], now)}" if last else "None on file"), ("Who has it", has), ("Time to act", left(b["act_by"], now) + f", until {said_at(b['act_by'], now)}" if b["act_by"] else "No deadline")]
        fact = lambda t, v, why: d.row(t, d.tag("Yes" if v else "Not known" if v is None else "Not yet", "mint" if v else "mute")); five = el("details", el("summary", "Five facts, each with its own proof"), fact("Confirmed", f["confirmed"], ""), fact("Made", f["made"], ""), fact("Written up", f["written"], ""), fact("Verified with the state", f["verified"], ""), fact("Ready to bill", f["billable"], ""), cls="vy-early")
        note = f"{', '.join(cover[:3])} could go." if cover else "Nobody in the branch is free then." if cover == [] else ". ".join(b["odd"][:2]) + "." if b["odd"] else {"confirmed": "Nothing to do. FAITH watches for changes."}.get(b["state"], "")
        others = [el("a", f"{DISCIPLINE.get(x['discipline'], 'Visit')}, {span(x['start'], x['end']) if x['window'] or x['state'] == 'made' else 'no time yet'}: {x['title'].lower()}", href=Q(pick=x["visit"])) for x in near]
        side = el("section", d.wrap("sc-pair", el("b", f"{title_(b)} · v{b['version']}", cls="muted"), d.tag(b["title"], b["tone"])), el("h2", b["name"]), el("p", f"{DISCIPLINE.get(b['discipline'], b['discipline'])} · {b['staff_name'] or 'Nobody yet'}, {b['role']}"),
            d.wrap("sc-window", d.icon("calendar", 22), span(b["start"], b["end"]) if b["window"] or b["state"] == "made" else "No time yet", el("span", "·"), long_day(b["date"])), timeline(story(b, now, names, private(b, now))), d.wrap("sc-note", note) if note else "", d.wrap("sc-pair", *[press(x, "primary" if not i else "") for i, x in enumerate(lead)]),
            d.wrap("vy-rows", d.rows(rows)), d.wrap("vy-near", el("b", "The same day"), *others) if others else "", five, d.btn("More for this visit", open="more") if more else "", cls="sc-card sc-receipt", aria_live="polite", aria_label="The visit picked", data_come_here=True if picked else None)
        return side, [more, *sheets_]

    # ---- What a person writes down or sends

    def stands(c, vid, seen=None, over=False):
        """The visit as it is this second, held still so two people can't change it at once. Raises when it isn't what they were looking at. over: a missed visit counts too, because somebody still has to call or take it on."""
        line.lock(c, "visit", vid); r = store.get(c, "visits", vid)
        if not r or not next((x for x in store.worked(c, "visit-yes", key=vid)), None): raise line.Not("That visit isn't here, or it isn't one you can see.")
        v = line.visit_facts(c, vid, r["patient_id"])
        if v["status"] != "scheduled" and not (over and v["status"] == "missed"): raise line.Not("That visit was already made or taken off the schedule. Nothing was saved.")
        if seen is not None and str(v["version"]) != str(seen): raise drafts.Old(vid, seen, v["version"])          # the newer version stands, and what they typed is kept (ST06)
        return v
    def latest(c, vid, pid, side): return next((y for y in reversed(line.yeses(c, vid, pid)) if y["side"] == side), None)
    def b_of(v): return dict(v, visit=v["id"], patient=v["patient_id"], staff=v["staff_id"], staff_name=v.get("staff_name") or "", window=[v["planned_start"], v["planned_end"]] if v.get("planned_start") else None)
    def write_time(c, v, start, end, day=None):
        """Puts the time on the schedule. Returns what the person should know about it."""
        b = b_of(v); b["staff_name"] = (c.execute("select name from person where person_id = %s", (v["staff_id"],)).fetchone() or {"name": ""})["name"]; day = day or v["date"]; a, z = f"{day}T{start}", f"{day}T{end}"
        if [a, z] == b["window"]: return None
        if len(start or "") == len(end or "") == 5 and start < end:
            stop, tell = trouble(c, b, a, z)
            if stop: raise line.Not(stop, "start")
        else: tell = None
        if day != v["date"]: c.execute("select own_visit(%s)", (v["id"],))
        line.set_window(c, v["id"], a, z); store.put(c, "visits", v["id"], dict(planned_by=g.me["person_id"], planned_at=line.iso(k.now(c))[:16]), v["patient_id"], why="Put a time on a visit"); return tell or ""
    def went(did, why, c, key):
        """What to tell the person who sent it. Sent, delivered and answered stay three different things."""
        if did == "sent": b = store.get(c, "conversation", key); lost = next((e for e in line.events(c, key) if e["stage"] == "never arrived"), None); return "It went, and it reached the phone. That isn't an answer yet." if b.get("reached_phone_at") else f"It went and never got there. {lost['proof']['why']}. Call instead." if lost else "It went. The phone company hasn't said it got there."
        return {"waiting": "Both phone companies are down. It'll be checked again before it goes.", "hold": f"It's waiting. {why}.", "drop": f"It didn't go. {why}.", "change": f"It didn't go. {why}. Ask again with what's true now.", "person": f"It didn't go. {why}. Somebody has to call."}[did]
    def send(key):
        with k.seen() as c: did, why = line.go(k.s, c, key, g.me["person_id"])
        with k.seen() as c: return went(did, why, c, key)

    @k.change("/communications/visits/<vid>/time", writes="visits")
    def visit_time(vid):
        """A person picks the time. The old yeses stay on record and are looked at again."""
        f = request.form
        try:
            with k.seen() as c:
                v = stands(c, vid, f.get("seen"))
                if not may_time(b_of(v)): return k.refuse("Another clinician's visit time", v["patient_id"])
                tell = write_time(c, v, f.get("start"), f.get("end")); k.note(c, "changed", "A visit's time", v["patient_id"], visit=vid); drafts.close(c, vid, "saved")
        except drafts.Old as x: return drafts.kept(k, x, f)
        except line.Not as x: return k.back(str(x), again=True, box=x.box)
        return k.back("That was already the time." if tell is None else f"Saved. {tell + '. ' if tell else ''}Nobody has been told yet.")

    @k.change("/communications/visits/<vid>/ask", writes=["conversation", "communication-event"])
    def ask_patient(vid):
        try:
            with k.seen() as c:
                v = stands(c, vid, request.form.get("seen")); y = latest(c, vid, v["patient_id"], "patient")
                if y and y["said"] == "yes" and m.still_good(next((x for x in v["versions"] if x["n"] == y["version"]), None), v["versions"][-1])[0] == "yes": return k.back("They already said yes to this time. Nobody asks twice.")
                key, new = (line.ask_day(k.s, c, k_me(), v["patient_id"], vid) if request.form.get("whole") == "yes" else line.ask(k.s, c, k_me(), vid)); k.note(c, "changed", "Asked a patient about a visit", v["patient_id"], visit=vid); old = store.get(c, "conversation", key)
                if not new and old.get("sent_at"): return k.back(f"{named(old['from_whom'])} already sent that. It went once.")
        except line.Not as x: return k.back(str(x))
        return k.back(send(key))

    @k.change("/communications/visits/<vid>/late", writes=["conversation", "communication-event"])
    def running_late(vid):
        try:
            with k.seen() as c:
                v = stands(c, vid, request.form.get("seen")); n = request.form.get("minutes", "")
                if g.me["role"] not in OFFICE and v["staff_id"] != g.me["person_id"]: return k.refuse("Another clinician's visit", v["patient_id"])
                key, new = line.late(k.s, c, k_me(), vid, int(n) if n.isdigit() else 0); k.note(c, "changed", "Told a patient somebody is late", v["patient_id"], visit=vid); old = store.get(c, "conversation", key)
                if not new and old.get("sent_at"): return k.back("They were already told that. It went once.")
        except line.Not as x: return k.back(str(x))
        return k.back(send(key))

    @k.change("/communications/visits/<vid>/call", writes=["conversation", "communication-event"])
    def call_patient(vid):
        """The agency's number calls. What's kept is who called, when, and whether anybody picked up."""
        f = request.form
        try:
            with k.seen() as c:
                v = stands(c, vid, f.get("seen"), over=True); pid = v["patient_id"]; n = int(f["n"]) if f.get("n", "").isdigit() else 0; said = ring(c, pid, f"CALL-{vid}-{n + 1}", dict(kind="call", visit=vid, version=v["version"], instead=f.get("instead") or None))
        except line.Not as x: return k.back(str(x))
        return k.back(said)
    def ring(c, pid, key, about):
        up, said = line.ring(k.s, c, k_me(), g.me["signed_in"], pid, key, about); k.note(c, "changed", "Called a patient", pid, visit=about.get("visit"), picked_up=up); return said + (" When you have an answer, write it down." if up else "")

    @k.change("/communications/visits/<vid>/answer", writes="confirmation")
    def write_answer(vid):
        """A yes somebody already has, written down once, by whoever heard it (HH-555)."""
        f = request.form; said, who, how = f.get("said"), f.get("who"), f.get("how")
        if said not in SAID or who not in ("patient", "helper", "somebody") or how not in HOW: return k.back("Pick what they said, who said it and how you heard it.", again=True)
        try:
            with k.seen() as c:
                v = stands(c, vid, f.get("seen")); pid = v["patient_id"]; me = k_me(); tell = None
                if said == "yes" and f.get("start") and may_time(b_of(v)): tell = write_time(c, v, f["start"], f.get("end")); v = line.visit_facts(c, vid, pid)
                mine, y = line.heard(k.s, c, me, v, said, who, how)
                if mine is None: return k.back(f"That yes is already written down{', heard by ' + named(y['heard']) if y.get('heard') else ''}. It counts once.")
                k.note(c, "changed", "An answer about a visit", pid, visit=vid, said=said)
        except line.Not as x: return k.back(str(x), again=True, box=x.box)
        if said != "yes": return k.back({"another time": "Written down. Offer a time that fits.", "can't": "Written down. This visit is off, and the care may still be owed.", "no": "Written down. A no to care goes to their clinician, not the schedule."}[said])
        return k.back("Written down once. " + (f"{tell}. " if tell else "") + ("You're both set." if mine else "Nobody will ask them again."))

    @k.change("/communications/visits/<vid>/clinician", writes="confirmation")
    def write_clinician(vid):
        """The clinician's own yes, or one somebody heard from them."""
        said = "yes" if request.form.get("said") == "yes" else "can't"
        try:
            with k.seen() as c:
                v = stands(c, vid, request.form.get("seen")); pid = v["patient_id"]; me = k_me(); mine = v["staff_id"] == me["person_id"]
                if not mine and me["role"] not in OFFICE: return k.refuse("Another clinician's answer", pid)
                y = latest(c, vid, pid, "clinician"); name = me["name"] if mine else (c.execute("select name from person where person_id = %s", (v["staff_id"],)).fetchone() or {"name": "The clinician"})["name"]
                if y and y["said"] == said and y["version"] == v["version"]: return k.back("That's already written down.")
                line.say_yes(c, pid, vid, v["version"], "clinician", name, "I'll be there" if said == "yes" else "Can't go", "In FAITH" if mine else HOW[1], heard=None if mine else dict(person=me["person_id"], name=me["name"]), said=said); k.note(c, "changed", "A clinician's answer", pid, visit=vid, said=said)
        except line.Not as x: return k.back(str(x))
        return k.back("Written down." if said == "yes" else "Written down. Find someone who can go, then tell the patient.")

    @k.change("/communications/visits/<vid>/nudge", writes="message")
    def ask_clinician(vid):
        try:
            with k.seen() as c:
                v = stands(c, vid, request.form.get("seen")); p = store.get(c, "patients", v["patient_id"]); key = f"YES-{vid}-v{v['version']}"
                if store.get(c, "message", key): return k.back("They were already asked about this version. It went once.")
                if not v["staff_id"]: raise line.Not("Nobody is on this visit yet.")
                line.tell(c, key, v["staff_id"], "Visit to confirm", f"Can you make {p['first']} {p['last']} on {long_day(v['date'])}{', ' + span(v['planned_start'], v['planned_end']) if v['window'] else ''}? Say yes in Visit confirmations.", v["patient_id"], "It's their visit", visit=vid, asked_by=g.me["person_id"]); k.note(c, "changed", "Asked a clinician about a visit", v["patient_id"], visit=vid)
        except line.Not as x: return k.back(str(x))
        return k.back("Asked, inside FAITH. It isn't a yes until they say so.")

    @k.change("/communications/visits/<vid>/give", writes=["promise", "confirmation"])
    def give(vid):
        """One name on what's left to do."""
        f = request.form; limit = f.get("limit") if f.get("limit") in ("reply-now", "reply-today") else "reply-today"
        try:
            with k.seen() as c:
                v = stands(c, vid, over=True); pid = v["patient_id"]; p = c.execute("select person_id, name, role, branch from person where person_id = %s and kind = 'person' and active", (f.get("to"),)).fetchone(); r = store.worked(c, "visit-yes", key=vid)[0]["body"]
                if not p or p["role"] not in OFFICE and p["person_id"] != v["staff_id"]: raise line.Not("Pick somebody from the list.")
                had = next((x["body"] for x in store.find(c, "promise", pid) if (x["body"].get("problem") or {}).get("visit") == vid and x["body"]["state"] not in ("done", "proved", "let go") and x["body"]["has_it"].get("person") == p["person_id"]), None)
                if had: return k.back(f"{p['name']} already has it.")
                key = line.job(c, pid, STATES[r["state"]]["next"].split(". ")[0], p["role"], limit, None, STATES[r["state"]]["means"], dict(person=p["person_id"], name=p["name"]), kind="visit", what_done="All three sides said yes, or the visit is off and the care is accounted for", problem=dict(patient=pid, visit=vid, kind="visit"))
                st = store.get(c, "patients", pid); line.tell(c, f"JOB-{key}", p["person_id"], "A visit to settle", f"{st['first']} {st['last']}, {long_day(v['date'])}: {STATES[r['state']]['next'].split('. ')[0].lower()}.", pid, f"{g.me['name']} gave it to them", visit=vid, job=key); k.note(c, "changed", "Gave a visit to somebody", pid, visit=vid, to=p["person_id"])
        except line.Not as x: return k.back(str(x))
        return k.back(f"{p['name']} has it now. Sent isn't the same as taken, so look back if it matters.")

    def on_day(c, staff, day): return [r["body"]["visit"] for r in sorted(store.worked(c, "visit-yes"), key=lambda r: r["body"]["act_by"] or "9") if r["body"]["staff"] == staff and r["body"]["date"] == day and r["body"]["status"] == "scheduled"]
    @k.change("/communications/visits/ask-day", writes=["conversation", "communication-event"])
    def ask_day():
        """Asks everyone on one clinician's day who can be asked by text, and names the ones who need a voice (HH-548)."""
        f = request.form; staff, day = f.get("staff", ""), f.get("day", ""); went_, call, bare = [], [], 0
        if g.me["role"] not in OFFICE and staff != g.me["person_id"]: return k.refuse("Another clinician's day")
        k.fresh()
        with k.seen() as c: l = on_day(c, staff, day)
        for vid in l:
            try:
                with k.seen() as c:
                    v = stands(c, vid); y = latest(c, vid, v["patient_id"], "patient"); first = store.get(c, "patients", v["patient_id"])["first"]; asked = any((vid, v["version"]) in line.asks_about(x["about"]) and x.get("sent_at") for x in line.talk(c, v["patient_id"]))
                    if not v["window"]: bare += 1; continue
                    if asked or y and y["version"] == v["version"]: continue
                    try: key, _ = line.ask_day(k.s, c, k_me(), v["patient_id"], vid)
                    except line.Not: key, _ = line.ask(k.s, c, k_me(), vid)
                with k.seen() as c: did, why = line.go(k.s, c, key, g.me["person_id"])
                (went_ if did == "sent" else call).append(first)
            except line.Not: call.append(first)
        with k.seen() as c: k.note(c, "changed", "Asked a day's patients", None, staff=staff, day=day, sent=len(went_))
        return k.back(f"{many(len(went_), 'text')} went." + (f" Call {' and '.join([', '.join(call[:-1]), call[-1]] if len(call) > 1 else call)}." if call else "") + (f" {many(bare, 'visit')} {'needs' if bare == 1 else 'need'} a time first." if bare else ""))

    @k.change("/communications/visits/out", writes="confirmation")
    def day_out():
        """A clinician can't work. Every visit left that day opens up, in the order to handle them (HH-553)."""
        f = request.form; staff, day = f.get("staff", ""), f.get("day", ""); me = k_me(); n = 0
        if me["role"] not in OFFICE and staff != me["person_id"]: return k.refuse("Another clinician's day")
        k.fresh()
        with k.seen() as c:
            name = (c.execute("select name from person where person_id = %s", (staff,)).fetchone() or {"name": "The clinician"})["name"]
            for vid in on_day(c, staff, day):
                v = stands(c, vid); y = latest(c, vid, v["patient_id"], "clinician")
                if store.get(c, "visits", vid).get("start") or y and y["said"] != "yes" and y["version"] == v["version"]: continue
                line.say_yes(c, v["patient_id"], vid, v["version"], "clinician", name, "Can't work that day", "In FAITH" if staff == me["person_id"] else HOW[1], heard=None if staff == me["person_id"] else dict(person=me["person_id"], name=me["name"]), said="can't"); n += 1
            k.note(c, "changed", "A clinician can't work", None, staff=staff, day=day, visits=n)
        return k.back(f"{many(n, 'visit')} opened up. They're listed in the order to handle them." if n else "Every visit left that day was already open.", to="/communications/visits?" + urlencode(dict(day=day, who=staff)))

    # ---- CM05

    def find(c, ctx):
        """The visit that has to change first, when somebody comes from a tab."""
        k.fresh(); l = [r["body"] for r in store.worked(c, "visit-yes", ctx.get("patientId") if request.args.get("patientId") else None) if r["body"]["status"] == "scheduled"]; b = min(l, key=lambda b: (b["state"] not in MOVES, STATES[b["state"]]["tone"] != "red", b["act_by"] or "9", b["visit"]), default=None); return dict(id=b["visit"]) if b else None

    @k.screen("CM05", needs=["visit-yes"], find=find)
    def change(id):
        """What each side thinks the visit is, and one new time all three can say yes to."""
        k.fresh(); a = request.args
        with k.seen() as c:
            now = k.now(c); b = one(c, id, now)
            if not b: return k.refuse("A visit", code=404)
            pid = b["patient"]; names = k.names(c); k.note(c, "read", "A visit that changed", pid, visit=id); sh = sheets(c, b, now, f"/communications/visits/{id}/change"); live = b["status"] == "scheduled"; week = ordered(k.s, pid, b); may = live and may_time(b); times = fits(c, k.s, b, week, now) if live else []
            tried = [dict(r["body"], key=r["key"]) for r in store.find(c, "visit-time", visit=id)]; picked = next((t for t in reversed(tried) if t["state"] == "agreed" and t.get("patient_says")), None); offered = next((t for t in reversed(tried) if t["state"] == "offered"), None); st = reach(pid)
            answers = four(c, b, week, times, now) if live else []; use = b["window"] or ((lambda u: [u["start"], u["end"]])(line.usual(c, id)) if live and b["date"] >= now.date().isoformat() else None)
        first, clin = b["first"], b["staff_name"] or "Nobody"; L = b["versions"]; V = {v["n"]: v for v in L}; y, z = b["patient_yes"], b["clinician_yes"]; q = next((q for q in reversed(b["asked"]) if q["landed"] and q["version"] and q["kind"] != "times"), None); old = V.get(y["version"]) if y else V.get(q["version"]) if q else None
        win = lambda v, told=None: d.wrap("vy-big", span(*(told or (v["planned_start"], v["planned_end"])))) if v or told else d.wrap("vy-big", "Not told yet"); day_of = lambda v: long_day(v["date"]) + ", " if v and v["date"] != b["date"] else ""
        one_ = d.panel(f"Patient · {b['name']}", d.stack(el("div", win(old, y and y.get("told")), cls="cyan" if y and y["good"] == "yes" else "warn"), d.txt(day_of(old) + ((f"{y['who']} said" if y["tie"] != "patient" else "Said") + f" {'no to this one' if y['said'] == "can't" else y['said']}, {how_(y)}, {said_at(y['at'], now)}. Version {y['version']}" if y else f"Told by {'phone' if q['way'] == 'voice' else 'text'}, {said_at(q['at'], now)}. No answer yet. Version {q['version']}" if q else f"Nobody has told {first} a time"))))
        two = d.panel(f"Clinician · {brief(clin)}", d.stack(el("div", win(V.get(z["version"])) if z and z["said"] == "yes" else d.wrap("vy-big", "Can't go" if z else "No answer yet"), cls="mint" if z and z["good"] == "yes" else "red" if z and z["said"] != "yes" else "warn"), d.txt(day_of(V.get(z["version"])) + f"{'Said yes' if z['said'] == 'yes' else 'Said no'}, {how_(z)}, {said_at(z['at'], now)}. Version {z['version']}" if z else f"{clin.split()[0]} hasn't said yes to it")))
        same = b["state"] in ("confirmed", "made"); three = d.panel(f"Schedule · {b['role'] or b['discipline']} visit", d.stack(el("div", d.wrap("vy-big", span(*b["window"]) if b["window"] else "No time yet"), cls="mint" if same else "warn"), d.txt(f"{long_day(b['date'])}. Version {b['version']}, {said_at(L[-1]['at'], now)}")))
        # The new time
        fresh = [y_ for y_ in (a.get("day"), a.get("start"), a.get("end"))]; dd, ss, ee = fresh if all(fresh) else (b["date"], (use or ["", ""])[0][11:16], (use or ["", ""])[1][11:16]); voice = by_voice(b, now); hid = dict(seen=b["version"], back=f"/communications/visits/{id}/change")
        fill = [el("a", t["words"], href=f"/communications/visits/{id}/change?" + urlencode(dict(day=t["start"][:10], start=t["start"][11:16], end=t["end"][11:16])), cls="btn", title=t["why"], aria_current="true" if all(fresh) and t["start"] == f"{dd}T{ss}" else None) for t in times]
        fields = [d.grid(2, d.say("day", "Day", "date", dd, need=True, min=now.date().isoformat()), d.wrap("ask", el("span", "Who's going"), d.wrap("vy-fixed", f"{clin}, {b['role']}"))), d.grid(2, d.say("start", "Window start", "time", ss, need=True), d.say("end", "Window end", "time", ee, need=True)), d.say("why", "Reason", options=WHY, value=WHY[0] if y and y["said"] in ("another time", "can't") else WHY[1] if z and z["said"] != "yes" else WHY[0])]
        warn = d.note("A new time needs new answers", f"The old yeses stay on record and don't count for it. This isn't settled until {first}, {clin.split()[0]} and the schedule all show the same version.", "warn")
        propose = d.panel("Proposed change", d.stack(d.note(f"{first} picked {picked['patient_says']['picked']['words']}", f"“{picked['patient_says']['words']}”, {said_at(picked['patient_says']['at'], now)}. It isn't on the schedule yet.", "mint") if picked else "", d.do("Write it in the schedule", f"/communications/visits/{id}/agreed", "primary", time=picked["key"], **hid) if picked and may else "", d.txt(f"{first} was offered {', '.join(o['words'] for o in offered['offered'])}. No answer yet.") if offered and not picked else "",
            d.wrap("vy-fits", d.txt(f"These fit {clin.split()[0]}'s day{', the ordered week' if week else ''} and every deadline:"), d.flex(*fill, style="flex-wrap:wrap")) if fill else d.txt(f"No open time is left with {clin.split()[0]} in the ordered week." if live else "This visit is over, so there's nothing to change."),
            d.form(f"/communications/visits/{id}/move", *fields, d.say("tell", f"Ask {first} and {clin.split()[0]} as soon as it's saved", "checkbox", True), warn, save="Save the new time", tone="primary" if not picked else "", **hid) if may else d.note("You can read this one", "Scheduling, the care manager or the clinician on the visit changes the time.") if live else "", d.btn("Write it as a draft first", f"{k.url('ST04')}?visit={id}") if may and live and k.url("ST04") else ""), f"Draft v{b['version'] + 1}" if may else "")
        # What's left
        okp, okc = agreed(b, "patient"), agreed(b, "clinician"); fixed = timed(b) and b["chart"]["good"] and b["state"] != "no cover"; n = b["version"]
        steps = [("01", "The schedule shows the time", f"Version {n}, {span(*b['window'])}." if fixed else "Pick a time, or find who can go.", fixed), ("02", f"{clin.split()[0]} says yes", f"To version {n}." if okc else (z or {}).get("why") or f"Not to version {n} yet.", okc), ("03", f"{first} says yes", f"To version {n}." if okp else f"{(y or {}).get('why') or 'Not to version ' + str(n) + ' yet'}." + (f" {voice}, so a person calls." if voice else ""), okp), ("04", "Read it back", f"All three show version {n}." if b["state"] == "confirmed" else "Every answer has to match the same version.", b["state"] == "confirmed")]
        lead, press, more, dialogs = buttons(b, sh, now, f"/communications/visits/{id}/change"); lead = [x for x in lead if x not in ("change", "chart", "board")]
        right = d.panel("Steps to settle it", d.stack(d.wrap("vy-steps", *[rung(t, h, s, "mint" if ok else "cyan") for t, h, s, ok in steps]), d.wrap("flex vy-next", *[press(x) for x in lead]) if lead and live else "", d.btn("See every version", open="history")), d.tag("Settled" if b["state"] == "confirmed" else "Visit made" if b["state"] == "made" else "Not settled", "mint" if same else "warn"))
        touches = d.panel("If this visit is off" if b["state"] in ("canceled", "refused") else "What this touches", d.stack(*[d.sub(t, s) for t, s in answers], d.flex(d.btn("Find someone who can go", f"/operations/coverage?for={id}") if k.url("OP06") else "", d.btn("Give it to somebody", open="give") if "give" in sh else "")) if answers else d.txt("Nothing. The visit is over."), "Care first")
        history = d.dialog("history", "Every version of this visit", timeline(story(b, now, names, private(b, now)), 40))
        may_offer = "ask" in sh and times and not voice and texts(b) and may; no = None if may_offer else "This visit is over" if not live else "Scheduling, the care manager or the clinician on the visit does this" if not may else f"{voice}, so a person calls" if voice else f"No open time is left with {clin.split()[0]} in the ordered week" if not times else f"{first} can't be texted, so call and ask"
        offer = d.dialog("offer", f"Offer {first} times", d.form(f"/communications/visits/{id}/offer", d.txt("Pick up to three. Each one is held until the text runs out."), *[el("label", el("input", type="checkbox", name="t", value=f"{t['start']}/{t['end']}", checked=True), el("span", f"{t['words']}. {t['why']}."), cls="tick") for t in times], d.txt(f"{first} answers with a letter. A pick isn't on the schedule until you write it in."), practice_note(), save="Send the times", n=len(tried), **hid)) if may_offer else ""
        actions = [d.btn("Contact patient", open="call") if "call" in sh and not sh["call"][2] else d.btn("Contact patient", off=sh["call"][2] if "call" in sh else "This visit is over" if not live else "Your job reads visits and doesn't call about them"), d.btn("Offer revised times", tone="primary", open="offer") if may_offer else d.btn("Offer revised times", tone="primary", off=no)]
        return k.desk("CM05", j(d.wrap("vy-sides", one_, two, three), d.cols(1.65, 1, propose, right), touches), actions=actions, dialogs=[offer, history, more, *dialogs], ctx={"patientId": pid, "id": id})

    def four(c, b, week, times, now):
        """What a change or a cancellation touches: the care, the move, the payment and the open time. Care always comes first (HH-605)."""
        disc = DISCIPLINE.get(b["discipline"], "this kind of").lower(); clin = (b["staff_name"] or "Nobody").split()[0]
        care = f"The order asks for {many(week['ordered'], disc + ' visit')} by {short_day(week['last'])}. {week['made'] or 'None'} made, {week['coming'] or 'no'} other on the schedule. Without this one, {week['owed'] or 'none'} {'is' if week['owed'] == 1 else 'are'} still owed." if week else "No order on file says how many visits this week needs. Ask the nurse who took the order."
        _, due, name = deadline(c, b); care += f" {name} has a deadline of {short_day(due)}." if due else ""
        move = f"{clin} is free {', '.join(t['words'] for t in times)}." if times else f"{clin} has nothing open before {short_day(week['last'])}. Look for someone else, or the care manager decides." if week else f"{clin} has nothing open in the next week."; move += " It's the last week of this order, so a later day needs a new one from the doctor." if week and week["last_week"] else ""
        with line.as_line(k.s) as f: p = next((r["body"] for r in store.worked(f, "plan-answer", b["patient"])), None)
        payer = (p or {}).get("payer", "").replace(" (made up)", "")
        pay = "Nobody has checked what the plan says." if not p else f"{payer} approved {p['approved']} and {max(p['left'] or 0, 0)} {'is' if p['left'] == 1 else 'are'} left" + (f", through {short_day(p['last_day'])}. A later day needs a new approval." if p.get("last_day") else ".") if p.get("approved") else f"{payer} pays for 30 days of care, not for each visit. Too few visits can lower that payment, and billing knows by how much." if "30 days" in str(p.get("how_it_pays")) else f"{payer} pays for each visit, so one that isn't made isn't paid."
        gaps = [r for r in store.worked(c, "visit-gap") if r["branch"] == b["branch"] and r["patient"] != b["patient"] and r["body"]["discipline"] == b["discipline"] and r["body"]["kind"] == "no day yet" and r["body"]["week"] and r["body"]["week"][0] <= b["date"] <= r["body"]["week"][1]]; folk = {r["record_key"]: r["n"] for r in c.execute("select record_key, (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients' and record_key = any(%s)", ([r["patient"] for r in gaps[:2]],))}
        free = f"{many(len(gaps), 'other patient')} in {b['branch']} need{'s' if len(gaps) == 1 else ''} a {disc} visit this week: {', '.join(folk.values())}{' and more' if len(gaps) > 2 else ''}." if gaps else f"Nobody else in {b['branch']} is waiting for a {disc} visit this week, so {clin}'s time stays open."
        near = [x for x in visits(c, now, patient=b["patient"]) if x["patient"] == b["patient"] and x["date"] == b["date"] and x["visit"] != b["visit"]]; also = [("Other visits that day", "; ".join(f"{DISCIPLINE.get(x['discipline'], 'Visit')}, {span(*x['window']) if x['window'] else 'no time yet'}, {x['title'].lower()}" for x in near) + ". Each one keeps its own answers.")] if near else []
        return [("The care that's still owed", care), ("Whether it can move", move), ("Payment", pay), ("The open time", free), *also]

    def out_of_week(v, day):
        week = ordered(k.s, v["patient_id"], b_of(v)); return bool(week and not week["first"] <= day <= week["last"]), week
    @k.change("/communications/visits/<vid>/move", writes=["visits", "visit-time"])
    def move(vid):
        """A new version of the visit. Both other yeses have to be given again."""
        f = request.form; day, start, end = f.get("day", ""), f.get("start", ""), f.get("end", ""); key = None
        try:
            with k.seen() as c:
                v = stands(c, vid, f.get("seen")); pid = v["patient_id"]; me = k_me(); b = b_of(v); mine = v["staff_id"] == me["person_id"]
                if not may_time(b): return k.refuse("Another clinician's visit", pid)
                try: date.fromisoformat(day)
                except ValueError: raise line.Not("Pick a day.", "day")
                off, week = out_of_week(v, day); opens, due, name = deadline(c, b)
                if due and (day > due or opens and day < opens): raise line.Not(f"{name} has to happen {'between ' + short_day(opens) + ' and' if opens else 'by'} {short_day(due)}. That day is outside it.", "day")
                if off and me["role"] not in DECIDES: raise line.Not(f"The order covers this visit through {short_day(week['last'])}. The care manager decides about a day outside that, so give it to them.", "day")
                tell = write_time(c, v, start, end, day)
                if tell is None: raise line.Not("That's the time it already has.", "start")
                new = line.visit_facts(c, vid, pid); why = f.get("why") if f.get("why") in WHY else WHY[0]; last = next((x for x in reversed(line.talk(c, pid)) if vid in dict(line.asks_about(x["about"])) and x.get("sent_at") and x["about"]["direction"] == "Out" and x.get("words")), None)
                store.put(c, "visit-time", f"MOVE-{vid}-v{new['version']}", dict(visit=vid, state="written", moved_by=dict(why=why, person=me["person_id"], name=me["name"]), order_still_met=dict(yes=not off, week=week), last_told=last and dict(words=last["words"], at=last["sent_at"])), pid, why="Moved a visit"); mine and line.say_yes(c, pid, vid, new["version"], "clinician", me["name"], "I set this time", "In FAITH"); k.note(c, "changed", "Moved a visit", pid, visit=vid, why=why); drafts.close(c, vid, "saved"); said = f"Saved as version {new['version']}. {tell + '. ' if tell else ''}"
        except drafts.Old as x: return drafts.kept(k, x, f)
        except line.Not as x: return k.back(str(x), again=True, box=x.box)
        k.fresh(); to = f"/communications/visits/{vid}/change"
        if f.get("tell") != "yes": return k.back(said + "Nobody has been told yet.", to=to)
        with k.seen() as c:
            now = k.now(c); b = one(c, vid, now); voice = by_voice(b, now); first = b["first"]
            if not mine: line.tell(c, f"YES-{vid}-v{b['version']}", b["staff"], "Visit to confirm", f"{b['name']} moved to {long_day(b['date'])}, {span(*b['window'])}. Can you make it? Say yes in Visit confirmations.", pid, "It's their visit", visit=vid, asked_by=me["person_id"])
        if voice or not texts(b): return k.back(said + f"Call {first}: {(voice or 'no text can reach them').lower()}.", to=to)
        try:
            with k.seen() as c: key, _ = line.ask(k.s, c, me, vid)
        except line.Not as x: return k.back(said + str(x), to=to)
        return k.back(said + f"The text to {first}: " + send(key), to=to)

    @k.change("/communications/visits/<vid>/offer", writes=["visit-time", "conversation", "communication-event"])
    def offer_times(vid):
        """Up to three times in one text. Only times that pass every test right now can go in it."""
        f = request.form; want = f.getlist("t")[:3]; n = int(f["n"]) if f.get("n", "").isdigit() else 0; key = f"TIMES-{vid}-{n + 1}"; k.fresh()
        try:
            with k.seen() as c:
                v = stands(c, vid, f.get("seen")); pid = v["patient_id"]; now = k.now(c); b = one(c, vid, now); voice = by_voice(b, now); st = reach(pid)
                if not may_time(b): return k.refuse("Another clinician's visit", pid)
                if store.get(c, "visit-time", key): raise line.Not("Somebody already offered times while this page was open. They went once.")
                if voice: raise line.Not(f"{voice}, so a person calls.")
                if not texts(b): raise line.Not(f"{b['first']} can't be texted. Call and ask.")
                open_ = {f"{t['start']}/{t['end']}": t for t in fits(c, k.s, b, ordered(k.s, pid, b), now, most=40)}; pick = [open_[t] for t in want if t in open_]
                if not want: raise line.Not("Pick at least one time.")
                if len(pick) < len(want): raise line.Not("One of those times isn't open any more, so nothing went. Look again.")
                say = lambda l: " or ".join([", ".join(l[:-1]), l[-1]] if len(l) > 1 else l); fact = line.visit_facts(c, vid, pid); w, about = line.compose(k.s, st, "times", now, fact, line.first_name(c, b["staff"]), times=say([t["words"] for t in pick]), letters=say(list("ABC"[:len(pick)])), none="ABCD"[len(pick)])
                until = at(pick[0]["start"]) - timedelta(hours=1); store.put(c, "visit-time", key, dict(visit=vid, offered=pick, held_until=line.iso(until), state="offered", order_still_met=dict(yes=True), moved_by=dict(person=g.me["person_id"], name=g.me["name"]), last_told=dict(words=w, at=line.iso(now))), pid, why="Offered a patient other times")
                msg, _ = line.queue(k.s, c, pid, "times", w, dict(about, worth_until=line.iso(until), times_key=key, times=[t["words"] for t in pick], n=n + 1), g.me["person_id"], g.me["name"]); k.note(c, "changed", "Offered other times", pid, visit=vid)
        except line.Not as x: return k.back(str(x))
        return k.back(send(msg))

    @k.change("/communications/visits/<vid>/agreed", writes=["visits", "visit-time", "confirmation"])
    def write_agreed(vid):
        """The time a patient picked goes on the schedule, with their yes on the new version."""
        f = request.form
        try:
            with k.seen() as c:
                v = stands(c, vid, f.get("seen")); pid = v["patient_id"]; t = store.get(c, "visit-time", f.get("time") or "-"); me = k_me()
                if not may_time(b_of(v)): return k.refuse("Another clinician's visit", pid)
                if not t or t["visit"] != vid or t["state"] != "agreed": raise line.Not("That pick was already written in, or it isn't here.")
                p = t["patient_says"]["picked"]
                if p["staff"] != v["staff_id"]: raise line.Not("Somebody else has this visit now, so the pick doesn't hold. Offer times again.")
                tell = write_time(c, v, p["start"][11:16], p["end"][11:16], p["start"][:10]); new = line.visit_facts(c, vid, pid); line.say_yes(c, pid, vid, new["version"], "patient", t["patient_says"]["by"], t["patient_says"]["words"], "By text, from the times offered")
                store.put(c, "visit-time", f["time"], dict(state="written", chart_says=dict(start=p["start"], end=p["end"], version=new["version"])), pid, why="Wrote in the time a patient picked"); v["staff_id"] == me["person_id"] and line.say_yes(c, pid, vid, new["version"], "clinician", me["name"], "I'll be there", "In FAITH"); k.note(c, "changed", "Wrote in a time the patient picked", pid, visit=vid)
        except line.Not as x: return k.back(str(x))
        return k.back(f"It's on the schedule, and their yes goes with it. {tell + '. ' if tell else ''}" + ("You're both set." if v["staff_id"] == me["person_id"] else "The clinician still has to say yes."))

    # ---- CM07

    @k.screen("CM07", needs=["conversation"])
    def delivery():
        """What went out, what's proved about it, what's waiting and what was dropped."""
        k.fresh(); a = request.args
        with k.seen() as c:
            now = k.now(c); day = now.date().isoformat(); every = outbound(c, now); names = {r["record_key"]: r["n"] for r in c.execute("select record_key, (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients' and record_key = any(%s)", (list({x["pid"] for x in every}),))}; when_ = a.get("day", ""); way = a.get("way", ""); where = a.get("where", "")
            seen = [x for x in every if (when_ == "all" or str(x["at"])[:10] == day or x["where"] in ("waiting", "call", "receipt")) and (not way or x["way"] == way)]; show = [x for x in seen if not where or x["where"] == where]; full = a.get("all") == "1"; sel = next((x for x in every if x["key"] == a.get("pick")), show[0] if show else None)
            steps = line.events(c, sel["key"]) if sel else []; st = reach(sel["pid"]) if sel else None; vis = store.get(c, "visits", sel["visit"]) if sel and sel["visit"] else None; calls = [x for x in every if sel and x["way"] == "voice" and x["visit"] == sel["visit"] and x["pid"] == sel["pid"]]; k.note(c, "read", "Delivery queue", sel and sel["pid"], found=len(show))
            soon = {}; [soon.setdefault(r["patient"], r["body"]["date"]) for r in sorted(store.worked(c, "visit-yes"), key=lambda r: r["body"]["date"]) if r["body"]["status"] == "scheduled"]; lines = [dict(r["body"], branch=r["branch"], next=soon.get(r["patient"])) for r in store.worked(c, "line-now")] if k.may("line-now") else []
            bad = sorted((x for x in lines if x["next"] and (x["moved"] or x["state"] == "wrong number" or x["kind"] == "Landline" and x["registered"] != "Landline")), key=lambda x: (not x["moved"], x["next"], x["last"])); fixing = {r["body"]["owed_to"]["patient"]: r["body"]["has_it"] for r in store.find(c, "promise") if r["key"].startswith("NUMBER-") and r["body"]["state"] not in ("done", "proved", "let go")} if k.may("promise") else {}
        with line.as_line(k.s) as f: sick = phones.practice(f).get("down", []); took = {r["service"]: r["t"] for r in f.execute("select service, max(at_clock) t from outside where service = any(%s) group by 1", (list(phones.COMPANIES),))}
        n = Counter(x["where"] for x in seen); Q = lambda **q: "/communications/delivery?" + urlencode({y: z for y, z in {"day": when_, "way": way, "where": where, **q}.items() if z}); can = k.may_write("conversation"); stuck = [x for x in every if x["where"] == "waiting"]; why = Counter(x["why"] for x in seen if x["where"] == "dropped" and x["why"]).most_common(1)
        top = d.stats(("Waiting", str(n["waiting"]), "Checked again before it goes", "cyan", Q(where="waiting", pick="")), ("Awaiting receipt", str(n["receipt"]), "Sent, and no word it landed", "violet", Q(where="receipt", pick="")), ("Needs a call", str(n["call"]), "It never got there", "warn", Q(where="call", pick="")), ("Dropped", str(n["dropped"]), why[0][0] if why else "It had stopped mattering", "", Q(where="dropped", pick="")))
        rows = [d.R(d.sub(names.get(x["pid"], x["pid"]), said_at(x["at"], now)), d.sub(p, x["why"]) if x["why"] and x["where"] in ("dropped", "waiting") else p, d.u(("Call " if x["way"] == "voice" else "Text ") + last4(numbers(lines, x["pid"])), "nowrap"), d.tag(x["tag"], x["tone"]), href=Q(pick=x["key"], all=a.get("all", "")), on=x is sel) for x in (show if full or len(show) <= 6 else show[:6] if sel not in show[6:] else [*show[:5], sel]) for p in [PURPOSE.get(x["kind"], x["kind"].replace("-", " ").capitalize())]]
        table = d.flush("Outbound work", j(d.table(["Patient", "Purpose", "Destination", "Next step"], rows, empty="Nothing has gone out today." if not where and not way else "Nothing here.", id="outbound", stacks=True), d.wrap("pad", d.btn(f"Show all {len(show)}", Q(all="1"))) if len(show) > 6 and not full else ""), {"": "Exceptions first", "waiting": "Waiting", "receipt": "Awaiting receipt", "call": "Needs a call", "dropped": "Dropped"}.get(where, ""))
        before = d.note("Before every attempt", "FAITH checks the number, who may be texted, the visit's version, the time and what already went. Something that stopped being true doesn't go.")
        again = d.do("Ask again what still matters", "/communications/delivery/again", "primary" if stuck else "", off=None if stuck and can else "Nothing is waiting" if can else "Your job reads this page and doesn't send", back=Q())
        co = d.panel("The phone companies", d.stack(*[d.between(d.sub(x.replace(" (made up)", ""), f"Last took a message {said_at(took[x], now)}" if took.get(x) else "Hasn't carried anything yet"), d.tag("Down", "red") if x in sick else d.tag("Up", "mint")) for x in phones.COMPANIES], d.txt("Both are stand-ins. When the first is down, the second carries it. When both are down, messages wait here and are checked again before they go."), "" if stuck else again))
        lost = d.wrap("alertBand", d.wrap("alertIcon " + ("red" if len(sick) == len(phones.COMPANIES) else "warn"), d.icon("alert", 22)), d.sub("Both phone companies are down" if len(sick) == len(phones.COMPANIES) else f"{sick[0].replace(' (made up)', '')} is down, and the other one is carrying everything" if sick else f"{many(len(stuck), 'message')} still waiting", "Call anyone who can't wait, on another phone." if len(sick) == len(phones.COMPANIES) else "Each one is checked again first, and what stopped mattering doesn't go." if stuck else "Nothing is waiting."), again if stuck else "") if sick or stuck else ""
        problem = lambda x: ("Changed hands", "red", "Somebody else may have it. Nobody texts it until the patient answers from it.") if x["moved"] or x["state"] == "wrong number" else ("Landline", "warn", f"Registration says {str(x['registered']).lower()}. A text can't land there, so call.")
        fix = [d.between(d.sub(f"{x['first']} {x['last']} · {last4(x['number'])}", problem(x)[2] + f" Next visit {short_day(x['next'])}."), d.flex(d.tag(*problem(x)[:2]), d.txt(f"{fixing[x['patient']].get('name') or fixing[x['patient']]['seat']} has it") if x["patient"] in fixing else d.do("Give it to intake", f"/communications/delivery/number/{x['patient']}", back=Q()) if k.may_write("promise") else d.txt("Intake coordinator finds out"))) for x in (bad if full else bad[:4])]
        nums = d.panel("Numbers to check", d.stack(*fix, d.btn(f"Show all {len(bad)}", Q(all="1")) if len(bad) > 4 and not full else "") if fix else d.txt("Every number with a visit coming up can be used the way it's written down."), f"{len(bad)} with a visit coming" if bad else "", id="numbers") if lines else ""
        dialogs = []
        if sel:
            tone = {"never arrived": "warn", "out of date": "warn", "delivered": "mint", "received": "mint"}; HEAD = {"made": "Written", "sent": "Sent", "delivered": "Reached the phone", "received": "Picked up", "never arrived": "Never got there", "out of date": "It stopped being true"}; about = f"{PURPOSE.get(sel['kind'], sel['kind'].capitalize())}"
            proof = lambda e: (e["proof"] or {}).get("why") or (e["proof"] or {}).get("says") or (f"{e['proof']['company'].replace(' (made up)', '')}, receipt {e['proof']['receipt']}" if (e["proof"] or {}).get("receipt") else f"By {e['from_whom']}"); drawn = [rung(stamp(e["happened_at"], now), HEAD.get(e["stage"], e["stage"].capitalize()), proof(e), tone.get(e["stage"], "cyan"), 72) for e in sorted(steps, key=lambda e: (e["happened_at"], list(HEAD).index(e["stage"]) if e["stage"] in HEAD else 9))]
            if sel["where"] in ("waiting", "dropped") or sel["where"] == "call" and not sel["sent"]: drawn.append(rung(stamp(sel["at"], now), {"waiting": "Waiting", "dropped": "Didn't go", "call": "Needs a person"}[sel["where"]], sel["why"] or "Nobody has sent it yet", "cyan" if sel["where"] == "waiting" else "warn", 72))
            after = [x for x in calls if x["sent"] and x["key"] != sel["key"] and x["at"] >= (sel["at"] or "")]; attempts = sum(e["stage"] == "sent" for e in steps); live = vis and vis["status"] == "scheduled" and st["status"] != "Died"
            act = [d.do("Call instead" if sel["way"] == "text" else "Call again", f"/communications/visits/{sel['visit']}/call", "primary", n=sum(x["way"] == "voice" for x in calls), instead=sel["key"], back=Q(pick=sel["key"]))] if can and sel["where"] in ("call", "dropped", "receipt") and live and not after and k.may_write("communication-event") else []
            if can and sel["tag"] == "Out of date" and live: act.insert(0, d.btn("Ask with what's true now", page(sel["visit"]), "primary"))
            if can and sel["where"] == "waiting": act.append(d.do("Check it now", f"/communications/delivery/{sel['key']}/send", "primary", back=Q(pick=sel["key"])))
            pane = d.panel(f"{about} · {sel['tag'].lower()}", d.stack(d.sub(names.get(sel["pid"], sel["pid"]) + (f" · {VISIT.get(vis['visit_type'], 'visit').lower()}, {short_day(vis['date'])}" if vis else ""), f"From {line.PHONE}, the agency's number. Nobody's own number shows"), d.wrap("vy-steps", *drawn), d.txt(f"{after[-1]['by'].get('name')} called at {said_at(after[-1]['at'], now)}. FAITH won't text about it again.") if after else "", *act, d.btn("Open the visit", page(sel["visit"])) if sel["visit"] and k.may_open("CM01") else ""), many(attempts, "attempt"), data_come_here=True if a.get("pick") else None)
            got = {s["stage"]: s for s in m.stages(steps)}; ladder = [d.between(d.sub(s["name"], s["proves"] if s["got"] else "Nothing on file"), d.tag(said_at(s["got"]["happened_at"], now), "mint") if s["got"] else d.tag("Not proved", "mute")) for s in list(got.values())[1 if sel["way"] == "voice" else 0:7]]
            dialogs.append(d.dialog("attempt", "What's proved about this message", d.stack(d.wrap("vy-text", sel["words"]) if sel["words"] else d.txt("A call. FAITH keeps no words from it."), d.txt("Nobody has approved these words for real patients yet.") if sel["words"] and not sel["approved"] else "", *ladder, d.txt("Each step has its own proof, and none of them stands in for the next."))))
        else: pane = d.panel("Nothing picked", d.txt("When a message goes out, what's proved about it shows here."))
        pickway = lambda label, opts, name, cur: el("label", el("select", *[el("option", t, value=Q(**{name: v, "pick": ""}), selected=v == cur) for v, t in opts], data_go=True, aria_label=label), d.icon("down", 19), cls="sc-filter vy-pick")
        actions = [pickway("Which way it went", [("", "All channels"), ("text", "Texts"), ("voice", "Calls")], "way", way), pickway("Which days", [("", "Today"), ("all", "Every day")], "day", when_), d.btn("Inspect attempt", tone="primary", open="attempt") if sel else d.btn("Inspect attempt", tone="primary", off="Nothing has gone out yet")]
        return k.desk("CM07", j(lost, top, d.cols(1.65, 1, j(table, before), pane), d.cols(1.65, 1, nums or d.wrap(""), co)), actions=actions, dialogs=dialogs, ctx={"patientId": sel["pid"]} if sel else None)
    def numbers(lines, pid): return next((x["number"] for x in lines if x["patient"] == pid), None)

    def sweeping():
        """One sweep at a time, whoever asks."""
        c = line.db.connect(k.s); return c, c.execute("select pg_try_advisory_lock(hashtext('line sweep')) ok").fetchone()["ok"]
    @k.change("/communications/delivery/again", writes=["conversation", "communication-event"])
    def ask_again():
        """After an outage, each held message is asked whether it still matters, and only then goes (HH-613)."""
        c, ok = sweeping()
        try: got = line.sweep(k.s, g.me["signed_in"]) if ok else None
        finally: c.close()
        if got is None: return k.back("Somebody is already doing that. Look again in a minute.")
        n = {x: len(l) for x, l in got.items()}; says = [f"{n[x]} {w}" for x, w in (("sent", "went"), ("drop", "dropped, because they'd stopped mattering"), ("change", "out of date, so ask again with what's true now"), ("person", "need a call"), ("hold", "still waiting"), ("waiting", "still waiting for a phone company")) if n.get(x)]
        with k.seen() as c: k.note(c, "changed", "Asked what still matters", None, **{x: v for x, v in n.items()})
        return k.back(". ".join(says).capitalize() + "." if says else "Nothing was waiting.")

    @k.change("/communications/delivery/<key>/send", writes=["conversation", "communication-event"])
    def send_one(key):
        with k.seen() as c:
            if not store.get(c, "conversation", key): return k.refuse("A message", code=404)
        try: return k.back(send(key))
        except line.Not as x: return k.back(str(x))

    @k.change("/communications/delivery/number/<pid>", writes="promise")
    def fix_number(pid):
        """The person who registers patients finds out the right number."""
        with k.seen() as c:
            x = next((r["body"] for r in store.worked(c, "line-now", pid)), None); key = f"NUMBER-{pid}"
            if not x: return k.refuse("A patient's number", code=404)
            line.lock(c, key); had = store.get(c, "promise", key)
            if had and had["state"] not in ("done", "proved", "let go"): return k.back("Intake already has it.")
            p = c.execute("select person_id, name from person where role in ('Intake coordinator', 'Intake nurse') and active and branch = (select branch from part where patient_id = %s and branch is not null limit 1) order by role, person_id limit 1", (pid,)).fetchone(); moved = x["moved"] or x["state"] == "wrong number"
            line.job(c, pid, "Find out the patient's right number", "Intake coordinator", "reply-today", None, f"{'The number changed hands' if moved else 'The phone company says it is a landline'}. Registration says {str(x['registered']).lower()}.", p and dict(person=p["person_id"], name=p["name"]), kind="number", what_done="The right number is on file, and the patient has answered from it", problem=dict(patient=pid, kind="number"), key=key); k.note(c, "changed", "A number to check", pid)
        return k.back(f"{p['name'] if p else 'Intake'} has it now.")
