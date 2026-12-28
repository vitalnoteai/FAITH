"""Who has said yes to each visit, and where each patient's line stands.

    line-now     one for each patient: whether they may be texted, how they can be asked, and the eight things registration should have settled (HH-542)
    visit-yes    one for each visit from yesterday to eight days out: the twelve facts, and what's in the way (HH-551 to 561)
    follow-line  one for each thing somebody asked for or opened: who has it, each stage with its own proof, and whether it's closed (HH-596, 600)

Three yeses make a visit confirmed: the patient's or their helper's, the clinician's, and the schedule's. A yes belongs to the version it was given for.
When the visit changes, the old yes stays on record and still_good() says whether it covers the new version."""
import re
from datetime import datetime, timedelta
from . import works
from .. import messages as m, words
from ..rules.dates import add_business_days, day
from ..rules.library import NoRule

BACK, AHEAD = 1, 8          # days either side of today
TOLD = re.compile(r"tomorrow between (\d+) and (\d+)", re.I)          # what the old reminders said
WHY = {"no answer at the door": "no door", "clinician out sick": "no cover", "road flooded": "not safe", "asked to skip": "canceled", "at a doctor visit": "elsewhere", "at hospital": "hospital"}
text = lambda t: t.isoformat(timespec="minutes") if isinstance(t, datetime) else str(t)
def states(): return {r["state"]: r for r in m.table("visit-states.csv")}
STATES = states()

def checked(p):
    l = sorted(p.all("phone-number-checks"), key=lambda r: r["checked"]); r = l[-1] if l else None; return (r["kind"] if r else p.info["phone_kind"]), bool(r and r["changed_hands"]), r and r["checked"]
def away_on(p, d):
    return next((s for s in p.all("hospital-stays") if (s.get("from") or "") <= d and (not s.get("to") or s["to"] > d)), None)

@works("line-now")
def line(p, ag):
    i = p.info
    if not i: return
    mine = p.get("contact", f"contact-{p.id}"); help_ = p.get("contact", f"contact-{p.id}-helper"); c = mine.body if mine else {}; h = help_.body if help_ else {}; kind, moved, when = checked(p); state = m.contact_state(i.get("status"), c, i["texting"], moved, away_on(p, p.today.isoformat()))
    tie = i["helper"] if i["helper"] not in (None, "", "None") else None; talked = c.get("confirmed_at"); hears = h.get("may_hear_about") or []; n = lambda name, says, good, who=None: dict(name=name, says=says, good=good, who=None if good else who)
    eight = [n("Phone number", f"{i['phone']}, {str(kind or 'kind not known').lower()}" + (f". Registration says {str(i['phone_kind']).lower()}" if kind and kind != i["phone_kind"] else ""), bool(kind and not moved and (kind == i["phone_kind"] or talked)), "Intake coordinator"),
             n("Who's on it", "The patient answered from it" if talked else "The company says the number changed hands" if moved else "Nobody has checked that it's theirs", bool(talked), "Scheduler"),
             n("Who may speak for them", f"{h.get('reaches')}" if h else f"{tie} is listed. Nobody has asked the patient what {tie.lower()} may do" if tie else "Nobody is listed", bool(h) or not tie, "Nurse"),
             n("What they said yes to", ", ".join(x["kind"] for x in c.get("agreed_to") or []) or ("Texts, at registration" if i["texting"] == "Yes" else "They asked for texts to stop" if state == "stopped" else "Nothing yet"), bool(c.get("agreed_to")) or i["texting"] in ("Yes", "Asked to stop"), "Scheduler"),
             n("Language", (i["language"] or "Not asked yet") + (". Needs an interpreter" if i["needs_interpreter"] else ""), True), n("What makes it easier", ", ".join((c.get("limits") or {}).get("needs", [])) or "Nobody has asked about hearing, sight or reading", bool((c.get("limits") or {}).get("needs")), "Nurse"),
             n("How they like to be reached", (c.get("limits") or {}).get("likes") or "Nobody has asked", bool((c.get("limits") or {}).get("likes")), "Scheduler"), n("Limits", (c.get("limits") or {}).get("when") or "None on file", True)]
    yield p.id, dict(patient=p.id, first=i["first"], last=i["last"], state=state, says=m.STATE[state][1], number=i["phone"], kind=kind, registered=i["phone_kind"], checked=when, moved=moved, language=i["language"], interpreter=bool(i["needs_interpreter"]), helper=tie, helper_may=hears, ways=m.ways(state, kind, i["language"], i["needs_interpreter"]), eight=eight, open=sum(not x["good"] for x in eight), mismatch=bool(kind and kind != i["phone_kind"]), told=dict(at=c["stopped"]["at"], words=c["stopped"]["words"]) if c.get("stopped") else None)

def history(p, v):
    """The visit's versions. The home it was planned for is the one on file when it was first scheduled."""
    i = p.info; homes = [(at, dict(address=b["address"])) for at, b in i.parts if "address" in b] if i else []; first = v.parts[0][0]
    return m.versions(sorted([(first, homes[0][1])] * bool(homes) + list(v.parts) + [x for x in homes[1:] if x[0] > first], key=lambda x: x[0]))

def answers(p, v, l, near, ag):
    """Every yes and no about this visit that the record holds, oldest first."""
    out = []
    for r in p.all("confirmation"):
        b = r.body
        if b.get("visit") == v.key: out.append(dict(key=r.key, side="clinician" if b["side"] == "clinician" else "patient", tie=b["side"], who=b["who_said_it"], said=b["what_they_agreed_to"]["said"], words=b["what_they_agreed_to"]["words"], version=b["version"]["n"], at=b["said_at"], how=b["how"], may=b["may_they_speak_for_her"], heard=b.get("heard_by")))
    for o in p.all("visit-offer"):
        if o["state"] == "accepted" and o["visit"] == v.key and o["to"] == v["staff_id"]: out.append(dict(key=o.key, side="clinician", tie="clinician", who=ag.name(o["to"]), said="yes", words="Took the visit", version=l[-1]["n"], at=str(o["answered_at"] or text(o.last_known)), how="In FAITH", may="yes", heard=None))
    for t in p.all("patient-messages"):          # reminders from before FAITH. They named a day and a window, never a visit
        if t["direction"] != "Out" or t["way"] != "Text" or not (hit := TOLD.search(t["text"] or "")): continue
        if (day(t["at"]) + timedelta(days=1)).isoformat() != v["date"]: continue
        a, z = (int(x) + (12 if int(x) < 7 else 0) for x in hit.groups()); old = [x for x in l if text(x["at"]) <= t["at"]]; yes = str(t["answer"] or "").strip().upper() == "YES"
        out.append(dict(key=t.key, side="patient", tie="patient", who=p.name(), said="yes" if yes else "no answer", words=t["answer"], version=(old or l)[-1]["n"], at=t["at"], how="By text, before FAITH", may="yes", heard=None, told=[f"{v['date']}T{a:02d}:00", f"{v['date']}T{z:02d}:00"], unsure=near > 1))
    return sorted(out, key=lambda y: (str(y["at"]), y["key"]))

class OneOf:
    """One message about a day's visits, seen from one of them (HH-554)."""
    def __init__(self, r, x): self.key, self.r, self.about = r.key, r, {**r["about"], "visit": x["visit"], "version": x["version"]}
    def __getitem__(self, f): return self.about if f == "about" else self.r[f]

@works("visit-yes")
def confirmed(p, ag):
    if not p.info: return
    today = p.today; first, last = (today - timedelta(days=BACK)).isoformat(), (today + timedelta(days=AHEAD)).isoformat(); mine = [v for v in p.all("visits") if v["date"] and first <= v["date"] <= last]
    if not mine: return
    line_ = next((r.body for r in p.made["line-now"]), {}); sent = [y for r in p.all("conversation") for y in ([OneOf(r, x) for x in r["about"]["visits"]] if (r["about"] or {}).get("visits") else [r] if (r["about"] or {}).get("visit") else [])]; status = str(p.info.get("status") or ""); auth = next((r.body for r in p.made["approval-request"]), None); clocks = {r.key.split(":", 1)[1]: r.body for r in p.made["clock"]}
    for v in mine:
        l = history(p, v)
        if not l: continue
        near = sum(x["date"] == v["date"] and x["status"] != "missed" for x in mine); now = l[-1]; said = answers(p, v, l, near, ag); chart = not ag.chart_stopped; good, sides = m.confirmed([y for y in said if y["said"] != "no answer"], l, chart and v["status"] == "scheduled")
        pt, cl = sides["patient"], sides["clinician"]; out = [r for r in sent if r["about"]["direction"] == "Out" and r["about"]["visit"] == v.key]; landed = [r for r in out if r["reached_phone_at"]]; went = [r for r in out if r["sent_at"]]; odd = []; told = (pt or {}).get("told"); wait = max((r["sent_at"] for r in landed), default=None)
        if chart is False: odd.append(f"The chart hasn't answered since {words.clock_time(ag.chart_stopped)}, so nobody can check the schedule")
        if told and v["status"] == "scheduled" and not v["planned_start"]: odd.append(f"The patient was told {m_hour(told[0])} to {m_hour(told[1])}, and the schedule has no time")
        elif told and v["planned_start"] and not (told[0] <= v["planned_start"] <= told[1]): odd.append(f"The patient was told {m_hour(told[0])} to {m_hour(told[1])}, and the schedule says {m_hour(v['planned_start'])}")
        if pt and pt.get("unsure"): odd.append(f"The reminder didn't say which of the {near} visits that day it meant")
        if pt and pt["good"] != "yes" and pt["why"]: odd.append(pt["why"])
        if line_.get("mismatch"): odd.append(f"Registration says {str(line_['registered']).lower()}, and the phone company says {str(line_['kind']).lower()}")
        s = state(v, p, ag, status, pt, cl, good, chart, told, landed, went, out, wait, line_, auth, clocks, l); r = STATES[s]; seat = r["seat"] or None; who = dict(seat=seat, person=v["staff_id"], name=ag.name(v["staff_id"])) if seat == "Clinician" else dict(seat=seat, person=None, name=seat) if seat else None
        by = act_by(v, ag, today) if seat and v["status"] == "scheduled" else None; talked = [r_ for r_ in p.all("conversation") if r_["sent_at"]] ; old = [t for t in p.all("patient-messages") if t["at"]]; last_ = max([(x["sent_at"], (x["about"] or {}).get("way") or "text", (x["about"] or {}).get("direction")) for x in talked] + [(t["at"], t["way"].lower(), t["direction"]) for t in old], default=None)
        yield v.key, dict(visit=v.key, patient=p.id, date=v["date"], start=v["planned_start"] or v["start"], end=v["planned_end"] or v["end"], window=[v["planned_start"], v["planned_end"]] if v["planned_start"] else None, status=v["status"], discipline=v["discipline"], visit_type=v["visit_type"], staff=v["staff_id"], staff_name=ag.name(v["staff_id"]), role=v["role"], version=now["n"], versions=[dict(x, at=text(x["at"])) for x in l],
            state=s, chip=r["chip"], patient_yes=pt, clinician_yes=cl, chart=dict(good=chart and v["status"] in ("scheduled", "done"), read=text(ag.chart_stopped or ag.now)), answers=said, asked=[dict(key=r_.key, at=r_["sent_at"], landed=bool(r_["reached_phone_at"]), version=r_["about"].get("version"), way=r_["about"].get("way"), kind=r_["about"].get("kind")) for r_ in out], last_contact=last_ and dict(at=last_[0], way=last_[1], direction=last_[2]), odd=list(dict.fromkeys(odd)), next=r["next"], who=who, act_by=by and text(by), ways=line_.get("ways") or [], line=line_.get("state"), reason=v["missed_reason"],
            facts=dict(confirmed=good, made=v["status"] == "done", written=bool(v["note_id"]) and v["status"] == "done", **five(p, v)))

def m_hour(t): t = datetime.fromisoformat(t); return f"{t.hour % 12 or 12}" + (f":{t:%M}" if t.minute else "") + (" PM" if t.hour > 11 else " AM")

def five(p, v):
    """Verified and billable, kept apart from the first three (HH-564). None of them stands in for another."""
    note = p.get("documents", v["note_id"]) if v["note_id"] else None; signed = bool(note and note["signed_at"]); seen = [e for e in p.all("electronic-visit-verification") if e["visit_id"] == v.key]
    claim = next((c for r in p.made["claim-check"] for c in [r.body] if v.key in (c.get("visit_ids") or [])), None); return dict(signed=signed, verified=all(e["state_reply"] == "Accepted" and e["date"] == v["date"] and e["staff_id"] == v["staff_id"] for e in seen) if seen else None, billable=(claim["sent"] and True or not claim["held"]) if claim else None)

def act_by(v, ag, today):
    """The last moment anyone can still do something. An hour before the window, or 5 PM the business day before when there's no time yet."""
    if v["planned_start"]: return datetime.fromisoformat(v["planned_start"]) - timedelta(hours=1)
    d = day(v["date"]); b = d - timedelta(days=1)
    while b.weekday() > 4: b -= timedelta(days=1)
    return datetime(b.year, b.month, b.day, 17) if d > today else datetime(d.year, d.month, d.day, 8)

def state(v, p, ag, status, pt, cl, good, chart, told, landed, went, out, wait, line_, auth, clocks, l):
    """The one thing most in the way. A danger to the patient comes before a gap in the paperwork."""
    if status.startswith("Died"): return "died"
    if v["status"] == "done": return "made"
    if v["status"] == "missed": return next((s for w, s in WHY.items() if w in str(v["missed_reason"]).lower()), "canceled")
    if away_on(p, v["date"]): return "hospital"
    c = clocks.get(f"missed:{v.key}")
    if v["date"] < p.today.isoformat() or c and c["state"] == "overdue": return "no word"
    if any(h["discipline"] == v["discipline"] and not h["lifted_at"] for h in p.all("visit-hold")): return "held"
    if any(o["visit"] == v.key and o["state"] in ("offered", "declined") for o in p.all("visit-offer")) or cl and cl["said"] != "yes": return "no cover"
    if pt and pt["said"] == "no": return "refused"
    if pt and pt["said"] == "can't": return "canceled"
    if pt and pt["said"] == "another time": return "another time"
    if pt and pt["may"] == "no" or line_.get("state") == "wrong number" and pt: return "somebody else"
    if v.key in {x for x in (auth or {}).get("past") or []}: return "not approved"
    if pt and pt["good"] == "yes" and cl and cl["good"] == "yes": return "confirmed" if good and not (told and not v["planned_start"]) else "conflict"
    if pt and pt["good"] == "yes" and (told and v["planned_start"] and not (told[0] <= v["planned_start"] <= told[1])): return "conflict"
    if pt and pt["good"] == "yes": return "clinician"
    heard = [r["about"].get("version") for r in landed if r["about"].get("version")] + [y["version"] for y in [pt] if y]; old = next((x for x in l if heard and x["n"] == max(heard)), None)
    if old and old["n"] < l[-1]["n"] and m.still_good(old, l[-1])[0] != "yes": return "told old"          # somebody may be acting on it right now
    mine = [r for r in out if not pt or str(r["sent_at"] or "") > pt["at"]]; tried = {(r["about"] or {}).get("way") for r in mine if r["sent_at"]}
    if len(tried) > 1 and not any(r["reached_phone_at"] for r in mine): return "can't reach"
    if any(r["reached_phone_at"] for r in mine): return "no answer" if ag.now - datetime.fromisoformat(max(r["sent_at"] for r in mine if r["reached_phone_at"])) > timedelta(hours=WAIT) else "asked"
    if tried: return "not delivered"
    return "not asked"
WAIT = 4          # hours a patient gets to answer before somebody tries another way

# ---- Following one thing somebody asked for to its end

class Ans(dict):
    """The doctor's answer, looking like a test that came back, so both close an item the same way."""
    key = property(lambda s: s["key"])
PROVE = {"supplies": "supplies", "refill": "medicines", "new medicine": "medicines", "medicine question": "doctor-question"}
def says(t, at, by=None, rec=None): return dict(says=t, at=str(at or "")[:19], by=by, record=rec)

@works("follow-line")
def follow(p, ag):
    """Where each item stands, from its records alone. The eleven stages are proved one by one, and a stage with no proof is blank, whatever the ones around it say."""
    if not p.all("promise"): return
    ev = {}
    for e in sorted(p.all("communication-event"), key=lambda r: (str(r["happened_at"]), r.key)): ev.setdefault(e["thread"], []).append(e.body)
    recipes = {r["kind"]: r for r in reversed(m.table("problems.csv"))}
    for r in p.all("promise"):
        b = r.body; rec = recipes.get((b.get("problem") or {}).get("kind")) if str(r.key).startswith("ITEM-") else None; own = ev.get(r.key, []); began = str((b["came_from"] or {}).get("at") or text(r.first_known)); ties = b.get("tied_to") or []; now = ag.now.isoformat()
        end = dict(done=None, resolved=None, verified=None, holding=None); duties = []; threads = []
        if rec: chain(p, ag, r, rec, ties, ev, own, began, end, duties)
        else: job(p, ag, r, began, ev, own, end)
        for t in ties:
            if isinstance(t, dict) and t["kind"] == "message" and (msg := p.get("message", t["key"])): threads.append(dict(key=t["key"], to=msg["to"], frm=msg["about"].get("sent_by_name"), kind=msg["about"].get("kind"), hold=t.get("hold"), words=msg["words"], stages=ladder(msg.body, ev.get(t["key"], []), end if t.get("hold") else {}), roads=side(ev.get(t["key"], []))))
        again = [e for e in own if e["stage"] == "open again"]; news = rec and later(p, rec, (end["resolved"] or {}).get("at"), b["came_from"].get("visit")); shut = bool(end["resolved"]) and not (again and str(again[-1]["happened_at"]) > end["resolved"]["at"]); state = "open again" if again and not shut or news and news["bad"] else "closed" if shut else "waiting" if end["done"] or duties and all(d["state"] == "done" for d in duties[:-1]) else "open"
        if state == "open again" and news and news["bad"]: end["holding"] = None
        ask = next((x for x in b.get("handed_over") or [] if x.get("asked")), None); due = (b.get("due") or {}).get("by"); yield r.key, dict(item=r.key, patient=p.id, what=b["what"], kind=(b.get("problem") or {}).get("kind"), name=(b.get("problem") or {}).get("name") or b["what"], words=(b["came_from"] or {}).get("words"), by=(b["came_from"] or {}).get("by"), at=began, visit=(b["came_from"] or {}).get("visit") or (b.get("problem") or {}).get("visit"), closes=b["what_done_looks_like"], owner=b["has_it"], asked_of=ask, moved=[x for x in b.get("handed_over") or [] if not x.get("asked")], due=due, late=bool(due and not shut and now > due), state=state, told=b["state"], reads=rec and rec["reads"], gap=rec and rec["gap"],
            duties=duties, threads=threads, ending=end, news=news and news["bad"], stages=[dict(stage=s["stage"], name=s["name"], got=end.get(s["stage"])) for s in m.ladder() if s["stage"] in end])

@works("trouble")
def trouble(p, ag):
    """What somebody wrote at a visit today or yesterday that names a kind of trouble and has no item yet. The words are theirs. Whether it's trouble is for whoever wrote them to say."""
    since = (ag.now - timedelta(days=1)).date().isoformat(); open_ = {str(r.key) for r in p.all("promise")}
    for v in p.all("visits"):
        if (v["date"] or "") < since or not v["start"]: continue
        said = [(e["at"], e.get("text")) for r in p.all("visit-entries") if r.key == v.key for e in r["entries"] or []] + [(text(r.first_known), r["words"]) for r in p.all("visit-entry") if r["visit"] == v.key and r["words"]]
        for at, w in said:
            for kind, words_ in m.spotted(w).items():
                if f"ITEM-{v.key}-{kind.replace(' ', '-')}" not in open_: open_.add(f"ITEM-{v.key}-{kind.replace(' ', '-')}"); yield f"{v.key}:{kind}", dict(patient=p.id, visit=v.key, kind=kind, words=words_, at=str(at)[:16], staff=v["staff_id"])

def side(events): return [dict(stage=e["stage"], at=e["happened_at"], why=(e["proof"] or {}).get("why") or (e["proof"] or {}).get("words")) for e in events if e["stage"] in ("never arrived", "out of date", "two versions", "undone by news", "open again")]
def ladder(msg, events, end):
    """The eleven stages of one message, in order. The first seven come from the message, the last four from the work it asked for."""
    by = {}
    for e in events: by.setdefault(e["stage"], e)
    x = lambda s, f: (lambda e: says(f(e["proof"]), e["happened_at"], e["from_whom"]) if e and e["proof"] else None)(by.get(s)); got = dict(made=says(f"“{msg['words'][:80]}{'…' if len(msg['words']) > 80 else ''}”", msg["made_at"], msg["about"].get("sent_by_name")) if msg.get("words") and msg.get("made_at") else None,
        sent=x("sent", lambda q: f"Receipt {q['receipt']}, {q['company']}" if q.get("receipt") else q.get("says", "")), delivered=x("delivered", lambda q: q.get("says") or "It reached the phone"), received=x("received", lambda q: q.get("says") or "They opened it"), understood=x("understood", lambda q: f"“{q['words']}”"),
        acknowledged=x("acknowledged", lambda q: q.get("says") or "A tap"), accepted=x("accepted", lambda q: f"“{q['words']}” By {m_hour(q['by'])}, {words.short_day(q['by'][:10])}"), **end)
    return [dict(stage=s["stage"], name=s["name"], proves=s["proves"], doesnt=s["doesnt_prove"], got=got.get(s["stage"])) for s in m.ladder() if s["kind"] == "Stage"]

def later(p, rec, since, visit):
    """What nurses and therapists wrote about the same spot after the item closed. Their sentence, never a guess from it."""
    if not since: return None
    watch, fine = set(rec["watch"].split("/")), rec["fine"].split("/"); out = dict(good=None, bad=None)
    for d in sorted(p.all("documents"), key=lambda d: (str(d["dated"]), d.key)):
        if not str(d["kind"]).startswith("Visit note") or not d["signed_at"] or d["visit_id"] == visit or str(d["known_at"] or d["dated"]) <= since: continue
        for s in re.split(r"(?<=[.;])\s+|\n", d["text"] or ""):
            if not set(m.tokens(s)) & watch: continue
            low = " ".join(m.tokens(s)); quote = says(f"“{s.strip()}”", d["known_at"] or d["dated"], d["author"], ["documents", d.key])
            if any(" ".join(m.tokens(f)) in low for f in fine): out["good"] = dict(quote, day=d["dated"]); out["bad"] = None
            elif any(r_["kind"] == rec["kind"] for r_, _ in m.finds("problems.csv", s, exact=True)): out["bad"] = dict(quote, day=d["dated"])
    return out

def chain(p, ag, r, rec, ties, ev, own, began, end, duties):
    """An item a nurse opened: the call, the order, the message, the hold, the result, and the look back."""
    pid = p.id; of = lambda k: [t for t in ties if t["kind"] == k]; calls = of("call"); heard = next((e for t in calls for e in ev.get(t["key"], []) if e["stage"] == "received" and e["proof"]), None); owner = r["has_it"].get("name")
    add = lambda name, who, state, proof=None, how="", kind=None: duties.append(dict(name=name, who=who, state=state, proof=proof, how=how, kind=kind))
    add("Call the doctor", owner, "done" if heard else "tried" if calls else "open", heard and says(f"{heard['proof'].get('who')} picked up" + (f", {heard['proof']['minutes']} minutes" if heard["proof"].get("minutes") else ""), heard["happened_at"], heard["from_whom"]), "FAITH has the summary ready", "call")
    order = next((o for t in reversed(of("order")) if (o := p.get("orders", t["key"]))), None); add("Write the order, read it back and sign for it", owner, "done" if order and order["read_back"] and order["nurse_signed"] else "open", order and order["nurse_signed"] and says(f"“{order['text']}”", order["nurse_signed"]["at"], order["nurse_signed"]["name"], ["orders", order.key]), "The doctor's own signature is a separate one" + (f", back {words.short_day(order['signed'])}" if order and order["signed"] else ", not back yet" if order else ""), "order")
    holds = [h for t in of("hold") if (h := p.get("visit-hold", t["key"]))]; msgs = [t for t in of("message") if t.get("hold")]
    if rec["hold"]:
        msg = p.get("message", msgs[-1]["key"]) if msgs else None; add("Tell therapy to wait", owner, "done" if msg else "open", msg and says(f"To {msg['to']['name']}", msg["made_at"], msg["about"]["sent_by_name"], ["message", msg.key]), "Each stage of the message is proved by itself", "message")
        h = holds[-1] if holds else None; went = h and [v for v in p.all("visits") if v["status"] == "done" and v["discipline"] == h["discipline"] and v["start"] and h["from_"][:16] < v["start"] < (h["lifted_at"] or "9")[:16]]
        if h and not went: end["done"] = says(f"The schedule {'showed' if h['lifted_at'] else 'shows'} {h['discipline']} on hold" + (f" until {words.short_day(h['lifted_at'][:10])}" if h["lifted_at"] else ""), h["from_"], h["name"], ["visit-hold", h.key])
        add("Hold the next therapy visit", h["name"].split(",")[0] if h else msg["to"]["name"] if msg else "The therapist", "broken" if went else "done" if h else "waiting" if msg else "open", end["done"], "It's on the schedule, where the next planner will meet it", "hold")
    names = rec["tests"].split("/"); found = [x for x in p.all("lab-and-imaging") if x["date"] and x["date"] >= began[:10] and x["in_chart_at"] and any(n in x["test"].lower() for n in names)] + [Ans(x) for x in m.answered(rec, [(t["key"], p.get("orders", t["key"])) for t in of("order")])]; last = found[-1] if found else None; read_ = next((e for e in reversed(own) if e["stage"] == "resolved" and e["proof"]), None)
    add("Get the result into the chart", "The lab or the imaging center", "done" if last else "waiting" if order else "open", last and says(f"{last['test']}: {last['result']}", last["in_chart_at"], None, ["lab-and-imaging", last.key]), "FAITH watches the chart for it", "result")
    if last and read_ and read_["proof"].get("result") in [x.key for x in found]: end["resolved"] = says(f"{read_['proof']['by']} read it: “{read_['proof']['words']}”", read_["happened_at"], read_["proof"]["by"], ["lab-and-imaging", read_["proof"]["result"]])
    add("Read the result and decide", owner, "done" if end["resolved"] else "ready" if last else "waiting", end["resolved"], "This is what closes it", "read")
    if last and last["test"] == "The doctor's answer": right = None; end["verified"] = says("The doctor signed the order", last["signed"], None, ["orders", last.key]) if last["signed"] else None
    else: right = next((x for x in found if order and x["ordered_by"] == order["prescriber"] and x["date"] >= order["taken"]), None)
    if right: end["verified"] = says(f"The imaging record says {right['test'].lower()}, {right['result'].lower()}. Same doctor and day as the order", right["in_chart_at"], "Outside the agency", ["lab-and-imaging", right.key])
    picked = (of("look") or [{}])[-1]; look = picked.get("key"); seen = later(p, rec, picked.get("at"), r["came_from"].get("visit"))
    if look and seen and seen["good"] and seen["good"]["day"] >= look: end["holding"] = {k: v for k, v in seen["good"].items() if k != "day"}
    add("Look again", "Whoever visits next", "done" if end["holding"] else "waiting", end["holding"], f"Picked ahead of time: {words.short_day(look)}" if look else "The day is picked when the result is read", "look")

RIGHTS = ("reach me", "sharing", "record copy", "record correction", "restriction")          # what a patient may ask about their own record and who hears what. areas/rights.py answers them
def job(p, ag, r, began, ev, own, end):
    """Something a patient or helper asked for. Done means the record it belongs in shows it, and not that somebody said so."""
    b = r.body; prob = b.get("problem") or {}; kind = prob.get("kind"); said = next((e for e in reversed(own) if e["stage"] == "done" and e["proof"]), None); out = [x for x in p.all("conversation") if (x["about"] or {}).get("job") == r.key and x["sent_at"]]; answer = next((x for t in b.get("tied_to") or [] if isinstance(t, str) and (x := p.get("conversation", t)) and x["sent_at"]), None)
    if kind == "supplies":
        s = [x for x in p.all("supplies") if x["ordered"] and x["ordered"] >= began[:10]]; came = next((x for x in s if x["arrived"]), None)
        if s: end["done"] = says(f"{s[0]['item']}, ordered from {s[0]['supplier']}", s[0]["ordered"], None, ["supplies", s[0].key])
        if came: end["resolved"] = says(f"{came['item']} arrived", came["arrived"], None, ["supplies", came.key])
    elif kind == "another time" and prob.get("visit") and (v := p.get("visits", prob["visit"])):
        moved = [(at, q) for at, q in v.parts if text(at) > began[:16] and any(k in q for k in ("planned_start", "date"))]; yes = next((x for x in p.made["visit-yes"] if x.key == v.key), None)
        if moved: end["done"] = says(f"The schedule shows {words.short_day(v['date'])}" + (f", {m_hour(v['planned_start'])}" if v["planned_start"] else ""), text(moved[-1][0]), None, ["visits", v.key])
        if yes and yes.body["facts"]["confirmed"] and moved: end["resolved"] = says("All three sides said yes to the new time", text(moved[-1][0]))
    elif kind in ("worry", "a fall") and any(w["outcome"] or w["answer"] for w in p.all("concern-work") if w["concern"] and str(w["concern"]).endswith(str(prob.get("concern") or "-").split(":")[-1])): end["done"] = says("The concern has an answer in the chart", said and said["happened_at"])
    elif kind in ("answered us", "doctor wrote") and said: end["done"] = says("The person who had it read it and did what it takes" if kind == "answered us" else "A nurse talked with the doctor's office", said["happened_at"], said["from_whom"])
    elif kind in RIGHTS and said:
        yes = said["proof"].get("answer") == "yes"; h = p.get("contact", f"contact-{p.id}-helper") if kind == "sharing" and yes else None
        if kind != "sharing" or not yes or h and h["state"] == "on": end["done"] = says({"yes": "It was done", "no": "The answer was no, in writing", "part": "Part of it was done, and they were told what wasn't"}.get(said["proof"].get("answer"), "It was answered"), said["happened_at"], said["from_whom"])
    if answer: end["done"] = says("The answer went out", answer["sent_at"], None, ["conversation", answer.key]); end["resolved"] = says("The company says it reached the phone", answer["reached_phone_at"]) if answer["reached_phone_at"] else None
    talked = next((x for x in out if x["about"].get("way") == "voice" and x["reached_phone_at"]), None)
    if talked and not end["done"]: end["done"] = says(f"{(talked['from_whom'] or {}).get('name')} talked with them", talked["sent_at"], None, ["conversation", talked.key])
    if said and end["done"]: end["resolved"] = end["resolved"] or says(f"“{said['proof'].get('words')}”", said["happened_at"], said["from_whom"])
