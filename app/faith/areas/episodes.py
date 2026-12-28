"""The hospital and home again, the five-day window, and the way out with its 31 days (CL13, CL15, CL17).

The engine (engine/between.py) finds where each one stands. A person does everything here: confirms a hold, says they're home, writes
an order down, sends a summary, closes a page. Each change is made inside one lock, so two people pressing at once do it once."""
import re, uuid
from datetime import date, datetime, time, timedelta
from urllib.parse import quote
import psycopg
from flask import g, request
from psycopg.types.json import Jsonb
from .. import medicines, people, store, words
from ..engine.windows import documented_call, many, summary_for
from ..ui import care as v, desk as d
from ..ui.html import el, j
from ..words import short_day
from .patients import DECIDES, call_sheet, chart_page, when
from .visit import ask_form

TAG = {"done on time": ("On time", "mint"), "done late": ("Done late", "warn"), "overdue": ("Late", "red"), "due soon": ("Due soon", "warn"), "open": ("Not due yet", "cyan"), "can't tell": ("Can't tell", "violet"), "closed": ("Not needed", "mute")}
KINDS = ["Inpatient", "Observation", "Nobody knows yet"]
HEARD = ["Family called", "The patient called", "The hospital called", "A discharge notice came", "Found out at a visit"]
LIVE = ("On service", "Starting", "In the hospital")
HOLD, STAND = "Hold them. Nobody goes to an empty house", "Leave them on the schedule"

def lower(t): return t[:1].lower() + t[1:]
def ends(t): return t if not t or t.rstrip()[-1:] in ".?!”" else t.rstrip() + "."
def listed(l): return l[0] if len(l) == 1 else ", ".join(l[:-1]) + " and " + l[-1] if l else ""
def who(x): return f"{x['name']}, {x['role']}" if x and x.get("name") and x.get("role") and x["role"] != x["name"] else (x or {}).get("name") or "Nobody yet"
def me(): return f"{g.me['name']}, {g.me['role']}"
def lock(c, key): c.execute("select pg_advisory_xact_lock(hashtext(%s))", (key,))
def a_day(t):
    try: return date.fromisoformat((t or "")[:10])
    except ValueError: return None
def plain(t): return re.sub(r"\d{4}-\d\d-\d\d", lambda m: words.nice_day(m[0]), t or "")          # an order's own words, with its dates the way people read them
def voice(b): return plain(b["says"]) + ("…" if len(b["says"]) == 220 else "") if b.get("says") else b.get("blank")
def often(freqs):
    """What an order says about how often, in words: Physical therapy 2 a week for 4 weeks, then 1 a week for 6."""
    by = {}
    for f in freqs or (): by.setdefault(f["discipline"], []).append(f)
    return "; ".join(f"{words.DISCIPLINE.get(k, k)} " + ", then ".join(f"{f['visits_a_week']} a week for {many(f['weeks'], 'week')}" for f in l) for k, l in by.items())

def to_office(c, key, pid, doctor, names, what, owed, about, text, now, rule, question=True):
    """One message to a doctor's office. It's a stand-in: it's kept here and nothing leaves. Pressed twice, it goes once: the second gets None. Only a question carries sent_at, because an office gets one of those at a time about one patient."""
    p = store.get(c, "practitioners", doctor) or {}; office = p.get("office_id"); name = (names.get(office) or "The doctor's office").replace(" (made up)", ""); at = now.isoformat()[:19]
    body = dict(what=what, asked_of=dict(office=office, office_name=name, person=doctor, person_name=p.get("name")), ways_tried=[dict(way=p.get("signs_through") or "Fax", to=name, at=at, proof="A stand-in. Nothing left FAITH")], who_got_it="Not known yet", still_owed=owed, our_owner=dict(id=g.me["person_id"], name=g.me["name"], seat=g.me["role"]),
        clock=rule, next_try=dict(at=rule.get("due"), way="Phone"), waiting_costs=dict(patient="Care waits on it", rules="The date keeps running", money="Not shown here"), which_system_owns_it="FAITH", patient=pid, about=about, words=text, **(dict(sent_at=at) if question else {}))
    if not c.execute("select fresh from outside_once('office', %s, %s)", (key, Jsonb(body))).fetchone()["fresh"]: return None
    store.put(c, "outside-request", key, body, pid, why=what); return name

def routes(app, k):
    def newest(kind, best):
        """Which one a menu means: this patient's, or the one that needs somebody most."""
        def find(c, ctx):
            pid = ctx.get("patientId") or g.me.get("last_patient"); k.fresh(); l = [r for r in store.worked(c, kind, pid)] if pid else []; l = l or ([] if pid else store.worked(c, kind)); r = max(l, key=lambda r: best(r["body"]), default=None)
            return r and dict(patientId=r["patient"], key=r["key"], row=r["body"]) or (dict(patientId=pid, key=None) if pid else None)
        return find
    def crew(x):
        """Everyone else on this care, to ask."""
        from .. import field
        return [m for m in field.team(x.c, x.rows, x.names) if m["id"] != g.me["person_id"] and (m["id"] or g.me["role"] != "Patient care manager")]
    def tell_team(x, kind, title="Contact team"):
        """The button that asks somebody on this care, and its form."""
        if not k.may_write("message"): return "", ""
        with k.seen() as c: x.c = c; mates = crew(x)
        return (d.btn(title, open="team"), d.dialog("team", title, ask_form(x.pid, mates, kind))) if mates else (d.btn(title, off="Nobody else is on this care yet"), "")
    def records(x, kind, key=None): return f"/patients/{x.pid}?tab=records&show={kind}" + (f"#{key}" if key else "") if kind in x.by else None
    def rec(x, kind, key): return next((r["body"] for r in x.by.get(kind, []) if r["record_key"] == key), None)
    def person(x, sid): return next((dict(person=sid, name=x.names.get(sid), role=y["role"]) for y in x.visits if y["staff_id"] == sid), dict(person=sid, name=x.names.get(sid), role=None)) if sid else None
    def visit_words(x, vid): b = rec(x, "visits", vid) or {}; return f"{words.VISIT.get(b.get('visit_type'), 'Visit')}, {short_day(b['date'])}" + (f", {x.names[b['staff_id']]}" if b.get("staff_id") in x.names else "") if b else "A visit"

    # ---- CL17, the hospital and home again

    find_stay = newest("hospital-path", lambda b: (not b["gone"] and (not b["back"] or b["step"] in (2, 3) and b["counts"] is not False), b["start"]))
    @k.screen("CL17", needs=["hospital-stays", "visits"], path="/episodes/<episodeId>/resumption", find=lambda c, ctx: (f := find_stay(c, ctx)) and dict(patientId=f["patientId"], episodeId=f["key"] or f["patientId"]))
    def resumption(episodeId):
        """The stay by its own key. A patient's own number opens the page for somebody who has no stay on file."""
        with k.seen() as c: s = store.get(c, "hospital-stays", episodeId); pid = s["patient_id"] if s else episodeId; mine = s or store.find(c, "hospital-stays", pid)
        x, no = chart_page(k, pid)
        if no: return no
        may = k.may_write("hospital-stays") and k.may_write("visits")
        if not s:
            may = may and x.status in LIVE; open_ = d.btn("They went to the hospital", tone="primary", open="went") if may else ""
            body = d.panel("Hospital stays", d.stack(d.txt(f"No hospital stay is on file for {x.name}." if not mine else f"{many(len(mine), 'stay')} on file."), *[d.sheet_link(f"{short_day(r['body']['from'])}, {lower(r['body']['why'] or 'no reason written')}", f"/episodes/{r['key']}/resumption") for r in (mine or [])], d.flex(open_)))
            return k.desk("CL17", j(x.strip(), body), dialogs=[went(x)] if may else [], ctx=dict(patientId=pid, episodeId=episodeId))
        with k.seen() as c: row = store.worked(c, "hospital-path", key=episodeId); clocks = [r["body"] for r in store.worked(c, "clock", pid) if (r["body"].get("settles") or [None, None])[1] == episodeId]; lists = [r["body"] for r in store.worked(c, "medicine-line", pid)]; fn = [t for r in store.worked(c, "function", pid) for t in r["body"]["all"]]; asked = store.get(c, "outside-request", f"{episodeId}-orders") if k.may("outside-request") else None
        r = row[0]["body"] if row else None
        if not r:
            return k.desk("CL17", j(x.strip(), d.panel("Hospital stay", d.stack(d.txt(f"In the hospital from {short_day(s['from'])}" + (f" to {short_day(s['to'])}" if s.get("to") else "") + ". It isn't inside any care this agency gave, so no visit and no date hangs on it.", ""), d.flex(d.btn("Hospital record", records(x, "hospital-stays", episodeId)))))), ctx=dict(patientId=pid, episodeId=episodeId))
        home, counts, gone = r["back"], r["counts"], r["gone"]; C = r["clocks"]; back = C.get("resumption") or C.get("first-visit"); late = back and back["state"] in ("overdue", "done late"); hold = r["hold_by"] or {}; seen_by = person(x, back and back["owner"]) if back else None
        roc = next((y for y in sorted(x.visits, key=lambda y: y["date"]) if y["visit_type"] in ("ROC", "SOC") and home and y["date"] >= home[:10] and y["status"] in ("scheduled", "done")), None); done = r["step"] == 4; carry = counts is False; shut = gone and not home
        # Where it stands, in one tag
        chip = ("Not a transfer", "mute") if carry else ("Care resumed", "mint") if done else ("Care closed by the stay", "mute") if shut else ("Your call", "violet") if counts is None else (("Return under review", "warn") if roc else ("Home, no visit set", "red" if late else "warn")) if home else {"ask": ("Hold not confirmed", "warn"), "held": ("Visits on hold", "warn")}.get(r["hold"], ("Away", "red"))
        steps = ["Home care", "Hospital stay", "Home again", "Visits carried on"] if carry else ["Home care", "Hospital stay", "Discharge", "Return review", "Resumed"]
        at = (4 if home else 1) if carry else 5 if done else r["step"]
        reason = s.get("why"); kind = (s.get("kind") or "").lower()
        facts = f"The agency heard {when(r['learned'])}" + (f": {lower(s['how'])}" if s.get("how") else "") + f". It was {'an inpatient stay' if kind == 'inpatient' else 'an observation stay' if kind == 'observation' else 'a stay, and nobody has said what kind,'}" + (f" for {lower(reason)}" if reason else "") + "." + (f" {s['home_how']}, written down by {x.names.get(s.get('home_by'), 'someone')} {when(s['home_at'])}." if s.get("home_how") else "")
        again = d.flex(d.btn("They went back to the hospital", open="went")) if may and home and x.status in LIVE and not any(not y["body"].get("to") for y in x.by["hospital-stays"]) else ""
        left = d.panel("Episode continuity", d.stack(v.path(steps, at), v.cmp(d.sub("Entered hospital", when(r["start"])), d.sub("Hospital discharge", when(home) if home else "Not home yet")), v.muted(facts)), f"Care that began {short_day(r['soc'])}")
        # Before and after
        cell = lambda t, href=None: el("a", t, href=href, cls="tall") if href else t
        page = lambda m: cell(f"{short_day(m['dated'])} · {'Hospital' if 'ospital' in m['kind'] else 'Office'} list", records(x, "documents", m["doc"])) if m else None
        apart = [m for m in lists if m["state"] in ("open", "asked")]; meds = k.url("CL07", patientId=pid) or records(x, "medicines")
        old, new = rec(x, "orders", r["before"]["order"]), rec(x, "orders", r["after"]["order"]); scored = [t for t in sorted(fn, key=lambda t: t["date"]) if t["total"]]; pre = next((t for t in reversed(scored) if t["date"] <= r["start"]), None); post = next((t for t in scored if t["assessment"] == r["after"]["scores"]), None)
        missed = [y for y in x.visits if y["status"] == "missed" and (y.get("held_for") == episodeId or r["start"] <= y["date"] < (home or "9999")[:10])]; set_ = len(r["visits"]) + len(r["held"]) + len(missed) + len(hold.get("stands") or [])
        body = [["Location", "Home", f"Home since {short_day(home)}" if home else "In the hospital", d.tag("On file", "mint") if home else d.tag("Away", "red")],
            ["Medicine list", page(r["before"]["medicines"]) or "None on file", page(r["after"]["medicines"]) or ("None on file from this stay" if home or shut else "Comes home with them"), cell(d.tag(f"{len(apart)} to settle", "warn"), meds) if apart else d.tag("Agree", "mint") if r["after"]["medicines"] else d.tag("Ask for it", "warn") if home and not carry and not done else d.tag("None on file" if home or shut else "Waits", "mute")],
            ["Visit plan", cell(f"{short_day(old['taken'])} · {old['kind']}", records(x, "orders", r["before"]["order"])) if old else "No order with a schedule", cell(f"{short_day(new['taken'])} · New orders", records(x, "orders", r["after"]["order"])) if new else f"Asked {short_day(r['asked']['at'])}" if r["asked"] else "Not asked for yet" if home and not carry else "The same order" if carry else "None. The stay closed this care" if shut else "Needed when they're home",
                d.tag("Signed", "mint") if r["after"]["signed"] else d.tag("Not signed yet", "warn") if new else d.tag("Waiting", "cyan") if r["asked"] else d.tag("Ask the doctor", "warn") if home and not carry else d.tag("No change" if carry else "Closed" if shut else "Waits", "mute")],
            ["Function score", f"{pre['total']} of 60 · {short_day(pre['date'])}" if pre else "Never scored", f"{post['total']} of 60 · {short_day(post['date'])}" if post else "Not needed" if carry or shut else "At the return visit", d.tag("Lower" if post["total"] < pre["total"] else "Higher" if post["total"] > pre["total"] else "The same", "warn" if post["total"] < pre["total"] else "mint") if post and pre else d.tag("No change" if carry else "Closed" if shut else "Not scored yet", "mute" if carry or not home else "warn")],
            ["Visits during the stay", f"{set_} on the schedule" if set_ else "None were set", listed([t for n, t in ((len(r["held"]), f"{len(r['held'])} on hold"), (len(r["visits"]), f"{len(r['visits'])} still set"), (len(hold.get("stands") or []), f"{len(hold.get('stands') or [])} left on"), (len(missed), f"{len(missed)} not made")) if n]) or (f"{len(hold['lifted']['back'])} back on the schedule" if hold.get("lifted") else "Nothing to hold"), d.tag("Confirm the hold", "warn") if r["visits"] else d.tag("On hold", "cyan") if r["held"] else d.tag("Settled", "mint")]]
        table = d.flush("Before and after transfer", d.table(["Item", "Before admission", "After discharge", "Review"], body, id="stay"), "Same patient")
        # The return
        tell = lambda n, label: d.row(d.sub(label, (f"Done {short_day(C[n]['done'])}" if C[n]["done"] else f"Due {when(C[n]['due'])}" if C[n]["due"] and C[n]["state"] != "closed" else "") + (f", {C[n]['late']} late" if C[n]["late"] else "")), d.tag(*TAG[C[n]["state"]])) if n in C else ""
        calls = [b for b in clocks if b.get("choices") and (b.get("confirm") or b.get("pick")) and g.me["role"] in DECIDES]
        away = (d.note(f"{many(len(r['visits']), 'visit')} would go to an empty house", f"{listed([visit_words(x, y) for y in r['visits'][:3]])}{f' and {len(r_more)} more' if (r_more := r['visits'][3:]) else ''}. FAITH won't take them off the schedule by itself. Someone has to say so.", "warn") if r["visits"] and not home
            else d.note("Visits are on hold", f"{x.names.get(hold.get('by'), 'Someone')} held {len(r['held'])} on {when(hold['at'])}. They stay off the road until someone says {x.head['first']} is home.", "warn") if r["held"] and not home
            else d.note("The visits stand", f"{x.names.get(hold.get('by'), 'Someone')} said why {when(hold['at'])}: {ends(hold.get('words') or '')}", "cyan") if hold.get("stands") and not home else "")
        note = (d.note("It isn't a transfer", f"{r['says']} isn't a transfer, so no transfer record and no return visit is due." + (f" {many(len(r['visits']), 'visit')} fall on days they may still be away. Check they're home before anyone goes." if r["visits"] else f" {many(len(r['held']), 'visit')} still on hold. Let them go back now they're home." if r["held"] and home else " Visits carry on."), "cyan") if carry
            else d.note("FAITH can't tell if it's a transfer", f"{ends(r['says'])} A clinician decides, and every date here follows.", "violet") if counts is None
            else d.note("Care resumed" if back and back["name"] != "New start of care" else "A new start of care", f"They were seen {short_day(back['done'])}" + (f", {back['late']} past the limit." if back["late"] else ", inside the limit."), "warn" if back["late"] else "mint") if done
            else d.note("This care has closed", f"{'They were still away on the last day of the period' if r['over'] else 'They were not expected back'}, so the stay closed it. If they come home to this agency, it's a new start of care.", "cyan") if shut
            else d.note("They're home, and nobody has seen them yet" if not roc else "Service remains on hold", f"A nurse or therapist sees them first, by {when(back['due'])}." + ("" if roc else " No visit is on the schedule for it.") + (f" It's {back['late']} late." if back["state"] == "overdue" else "") + (" The doctor hasn't been asked for new orders." if not new and not r["asked"] else ""), "red" if back["state"] == "overdue" else "warn") if home
            else "" if away
            else d.note("Service is on hold", "No visit is set for the days they're away. A discharge notice alone doesn't start visits again.", "warn"))
        summary = next((y for y in x.by.get("documents", []) if y["body"]["kind"] == "Transfer summary" and y["body"]["dated"] >= r["start"]), None)
        ask_o = d.btn("Ask for new orders", open="orders") if k.may_write("outside-request") and home and not carry and not done and not new and not r["asked"] and old else ""
        right = d.panel("Resumption review", d.stack(d.field("Receiving clinician", who(person(x, roc["staff_id"])) if roc else who(seen_by) if home and seen_by else "The same team" if carry else "Nobody. This care has closed" if shut else "Named when they're home"),
            d.field("Return visit", ("Done " if roc["status"] == "done" else "") + (when(roc["start"]) if roc.get("start") else short_day(roc["date"])) if roc else "None is due" if carry or shut else f"Not scheduled. Due by {when(back['due'])}" if back else "Within 48 hours of coming home"),
            tell("hospital", "Does it count as a transfer?"), tell("transfer", "Transfer record"), tell("transfer-summary", "Summary to the hospital"), tell("resumption", "Return visit") or tell("first-visit", "New start of care"),
            d.row("Orders to resume", d.tag("Signed", "mint") if r["after"]["signed"] else d.tag("Not signed yet", "warn") if new else f"Asked {when(r['asked']['at'])}" if r["asked"] else d.tag("Not asked for", "warn")) if home and not carry else "", away, note, *[d.btn(("Decide: " if b.get("confirm") else "Change: ") + lower(b["name"]), open=call_of(b)) for b in calls], ask_o,
            d.btn("Inspect transfer packet", records(x, "documents", summary["record_key"])) if summary and records(x, "documents") else d.btn("Inspect transfer packet", off="No transfer summary is on file for this stay")), f"Learned {short_day(r['learned'])}")
        team, team_sheet = tell_team(x, "Coming home from the hospital"); dialogs = [team_sheet, plan_sheet(x, r, roc, new, apart)] + [call_sheet(pid, b, back=f"/episodes/{episodeId}/resumption") for b in calls]
        acts = [d.btn("Hospital record", records(x, "hospital-stays", episodeId)), team]; review = d.btn("Review return plan", tone="primary", open="plan")
        if may:
            dialogs += [went(x)] if again else []
            if not home and not shut: acts.append(d.btn("They're home", open="home", tone="" if r["visits"] else "primary")); dialogs.append(home_sheet(x, r, episodeId))
            elif home: acts.append(d.btn("Correct the day", open="home")); dialogs.append(home_sheet(x, r, episodeId))
            if r["visits"]: review = d.btn("Confirm the hold", tone="primary", open="hold"); dialogs.append(hold_sheet(x, r, episodeId))
            elif home and r["held"]: review = d.btn("Let the visits go back", tone="primary", open="back"); dialogs.append(back_sheet(x, r, episodeId, roc))
            elif not home and not shut: review = d.btn("Review return plan", open="plan")
        if ask_o: dialogs.append(orders_sheet(x, r, episodeId, old))
        return k.desk("CL17", j(x.strip(d.tag(*chip)), d.cols(1.7, 1, j(left, table, again), right)), actions=[*acts, review], dialogs=dialogs, ctx=dict(patientId=pid, episodeId=episodeId))

    def call_of(b): from .patients import call_id; return call_id(b)

    def went(x):
        return d.dialog("went", "They went to the hospital", d.form(f"/patients/{x.pid}/hospital", d.wrap("pair", d.say("from", "Day they went in", "date", x.now.date().isoformat(), max=x.now.date().isoformat(), need=True), d.say("kind", "What kind of stay", options=[("", "Pick one")] + KINDS, need=True)), d.say("why", "Why they went", need=True, hint="A few words, like a fall or chest pain"), d.say("how", "How the agency heard", options=[("", "Pick one")] + HEARD, need=True),
            d.say("expected", "Are they coming back to this agency?", options=[("", "Nobody knows yet"), ("yes", "Yes"), ("no", "No")]), d.note("Nothing comes off the schedule yet", "FAITH shows the visits that fall in the stay, and you confirm the hold on the next page.", "cyan"), save="Save it"))
    def home_sheet(x, r, sid):
        was = r["back"]
        return d.dialog("home", "They're home" if not was else "Correct the day they came home", d.form(f"/episodes/{sid}/home", d.wrap("pair", d.say("day", "Day they came home", "date", (was or x.now.date().isoformat())[:10], min=r["start"][:10], max=x.now.date().isoformat(), need=True), d.say("time", "Time, if you know it", "time", was[11:16] if was and "T" in was else "")), d.say("how", "How you heard", options=[("", "Pick one")] + HEARD, need=True), d.say("why", "Why the day changes", need=True, hint=f"Now it says {when(was)}. Both are kept.") if was else "",
            d.note("The 48 hours start when they get home", "With a time, FAITH counts to the hour. With only a day, it counts from the end of that day.", "cyan"), save="Save the day" if was else "They're home", was=was or ""))
    def hold_sheet(x, r, sid):
        return d.dialog("hold", f"Hold {many(len(r['visits']), 'visit')}", d.form(f"/episodes/{sid}/hold", *[d.row(visit_words(x, y), d.tag("On the schedule", "cyan")) for y in r["visits"]], *[el("label", el("input", type="radio", name="choice", value=y, required=True), el("span", y), cls="choice") for y in (HOLD, STAND)], d.say("words", "Why", rows=2, hint="Needed if they stay on the schedule"), save="That's what we're doing", seen="|".join(sorted(r["visits"]))))
    def back_sheet(x, r, sid, roc):
        ahead, past = split(x, r["held"]); return d.dialog("back", "Let the visits go back", d.form(f"/episodes/{sid}/resume", "" if r["counts"] is False else d.note("The return visit comes first", f"{x.names.get(roc['staff_id'], 'Someone')} has it {short_day(roc['date'])}." if roc else "No nurse or therapist is set to see them yet. The scheduler has to set that visit before the others go on.", "cyan" if roc else "warn"),
            *[d.row(visit_words(x, y), d.tag("Back on the schedule", "mint")) for y in ahead], *[d.row(visit_words(x, y), d.tag("Closed: in the hospital", "mute")) for y in past], d.txt("The scheduler sees the ones that go back and can move them. The ones that already passed close with the reason, so nobody has to write them up."), save="Let them go back", seen="|".join(sorted(r["held"]))))
    def split(x, held):
        day = x.now.date().isoformat(); of = lambda y: (rec(x, "visits", y) or {}).get("date", ""); l = sorted(held, key=of); return [y for y in l if of(y) >= day], [y for y in l if of(y) < day]
    def orders_sheet(x, r, sid, old):
        said = f"{x.name} was in the hospital from {words.nice_day(r['start'])} to {words.nice_day(r['back'])}" + (f" for {lower(r['why'])}" if r["why"] else "") + f" and is home. Please send orders to resume home health: how often each discipline comes, and any change in medicines or treatment. The order before the stay was {often(old.get('frequencies'))}."
        return d.dialog("orders", "Ask for new orders", d.form(f"/episodes/{sid}/ask-orders", d.field("To", x.names.get(old["prescriber"], "The doctor")), d.say("words", "What the office will read", rows=6, value=said, need=True), d.txt("It's a stand-in. FAITH keeps it and nothing leaves."), save="Send it"))
    def plan_sheet(x, r, roc, new, apart):
        """Everything between the hospital and the next ordinary visit, and who does each."""
        C = r["clocks"]; one = lambda what, under, t: d.row(d.sub(what, under), d.tag(*t)); of = lambda n: (who(person(x, C[n]["owner"])) + ". " + C[n]["why"], TAG[C[n]["state"]]) if n in C else None
        l = [("Transfer record", of("transfer")), ("Summary to the hospital", of("transfer-summary")), ("Visits held or closed", (f"{len(r['held'])} on hold, {len(r['visits'])} still set", ("Open", "warn") if r["visits"] else ("On hold", "cyan") if r["held"] else ("Settled", "mint"))), ("Home", (f"{when(r['back'])}" if r["back"] else "Someone writes the day when they hear", ("On file", "mint") if r["back"] else ("Waiting", "cyan"))),
            ("Return visit", of("resumption") or of("first-visit")), ("New orders", (f"Taken {short_day(new['taken'])}" if new else f"Asked {when(r['asked']['at'])}" if r["asked"] else "Nobody has asked", ("Signed", "mint") if r["after"]["signed"] else ("Not signed yet", "warn") if new else ("Open", "warn")) if r["counts"] and r["back"] else None), ("Medicine lists", (f"{many(len(apart), 'medicine')} still to settle" if apart else "Nothing disagrees", ("Open", "warn") if apart else ("Agree", "mint")))]
        return d.dialog("plan", "Review return plan", d.stack(*[one(n, *t) for n, t in l if t], d.txt("A task closes when the required action is recorded.")))

    @k.change("/patients/<pid>/hospital", writes="hospital-stays")
    def went_to_hospital(pid):
        t = request.form; day = a_day(t.get("from")); k.fresh()
        with k.seen() as c:
            lock(c, pid + " stay"); now = k.now(c)
            if not store.get(c, "patients", pid): return k.refuse("A hospital stay", pid, 404)
            l = store.find(c, "hospital-stays", pid); open_ = next((r for r in l if not r["body"].get("to")), None); why = t.get("why", "").strip()[:120]
            if open_: return k.back(f"They're already down as in the hospital since {short_day(open_['body']['from'])}.", to=f"/episodes/{open_['key']}/resumption")
            if not day or day > now.date(): return k.back("Pick the day they went in. It can't be after today.", again=True)
            if (last := max((r["body"]["to"][:10] for r in l), default="")) > day.isoformat(): return k.back(f"They came home {short_day(last)} from the stay before, so this one can't have started earlier.", again=True)
            if t.get("kind") not in KINDS or t.get("how") not in HEARD or not why: return k.back("Say what kind of stay it is, why they went and how you heard.", again=True)
            key = f"STY-{pid}-{uuid.uuid4().hex[:6]}"
            store.put(c, "hospital-stays", key, dict(stay_id=key, patient_id=pid, kind=t["kind"], **{"from": day.isoformat()}, why=why, how=t["how"], agency_learned=now.date().isoformat(), expected_back={"yes": True, "no": False}.get(t.get("expected")), written_by=g.me["person_id"], made_up=True), pid, why="Went to the hospital"); k.note(c, "changed", "Went to the hospital", pid, now=day.isoformat())
        k.fresh()
        with k.seen() as c: r = store.worked(c, "hospital-path", key=key); n = len(r[0]["body"]["visits"]) if r else 0
        return k.back(f"Saved. {many(n, 'visit')} {'falls' if n == 1 else 'fall'} in the stay. Confirm the hold next." if n else "Saved. No visit is set for the days they're away.", to=f"/episodes/{key}/resumption")

    def the_stay(c, sid):
        """This stay as it stands, read after the lock, with what the engine last said about it."""
        lock(c, sid); s = store.get(c, "hospital-stays", sid); r = store.worked(c, "hospital-path", key=sid); return s, r[0]["body"] if r else None
    def change_visits(c, pid, l, why, **body):
        for vid in l: c.execute("select own_visit(%s)", (vid,)); store.put(c, "visits", vid, body, pid, why=why)
    def still(c, l, status): return sorted(y for y in l if (store.get(c, "visits", y) or {}).get("status") == status)

    @k.change("/episodes/<sid>/hold", writes=["hospital-stays", "visits"])
    def confirm_hold(sid):
        t = request.form; k.fresh(); to = f"/episodes/{sid}/resumption"; say = t.get("words", "").strip()[:300]
        with k.seen() as c:
            s, r = the_stay(c, sid)
            if not r: return k.refuse("A hospital stay", None, 404)
            pid, was, at = s["patient_id"], s.get("hold") or {}, k.now(c).isoformat()[:19]; set_ = still(c, r["visits"], "scheduled"); names = k.names(c)
            if not set_: return k.back(f"{names.get(was.get('by'), 'Someone')} already answered this {when(was['at'])}. Nothing changed." if was else "Nothing is on the schedule for those days.", to=to)
            if t.get("seen") != "|".join(set_): return k.back("The schedule changed since you opened this page. Look at the visits again.", to=to)
            if t.get("choice") not in (HOLD, STAND): return k.back("Pick one of the two first.", to=to, again=True)
            held = t["choice"] == HOLD
            if not held and not say: return k.back("Say why the visits stay on the schedule.", to=to, again=True)
            if held: change_visits(c, pid, set_, "Held for a hospital stay", status="held", held_for=sid)
            store.put(c, "hospital-stays", sid, dict(hold=dict(at=at, by=g.me["person_id"], choice="hold" if held else "stand", words=say or None, visits=set_, stands=(was.get("stands") or []) + ([] if held else set_))), pid, why="Confirmed a hold" if held else "The visits stand"); k.note(c, "changed", "Confirmed a hold" if held else "Left the visits on the schedule", pid, visits=set_)
        return k.back(f"{many(len(set_), 'visit')} on hold. Nobody drives there until {'it goes' if len(set_) == 1 else 'they go'} back." if held else "Saved. The visits stay on the schedule, with your reason.", to=to)

    @k.change("/episodes/<sid>/home", writes="hospital-stays")
    def came_home(sid):
        t = request.form; k.fresh(); to = f"/episodes/{sid}/resumption"; day = a_day(t.get("day"))
        with k.seen() as c:
            s, r = the_stay(c, sid)
            if not s: return k.refuse("A hospital stay", None, 404)
            now, was, pid = k.now(c), s.get("to") or "", s["patient_id"]
            if t.get("was", "") != was: return k.back(f"Someone already wrote down that they came home {when(was)}. Look at it before you change it.", to=to)
            if not day or day.isoformat() < s["from"][:10] or day > now.date(): return k.back(f"The day has to fall between {short_day(s['from'])}, when they went in, and today.", to=to, again=True)
            try: at = datetime.combine(day, time.fromisoformat(t["time"])) if t.get("time") else None
            except ValueError: return k.back("Write the time like 2:30 PM.", to=to, again=True)
            if at and at > now: return k.back("That time hasn't come yet.", to=to, again=True)
            if t.get("how") not in HEARD: return k.back("Say how you heard.", to=to, again=True)
            if was and not t.get("why", "").strip(): return k.back("Say why the day changes.", to=to, again=True)
            new = at.isoformat(timespec="minutes") if at else day.isoformat()
            store.put(c, "hospital-stays", sid, dict(to=new, home_how=t["how"], home_at=now.isoformat()[:19], home_by=g.me["person_id"], **(dict(home_why=t["why"].strip()[:300]) if was else {})), pid, why="Home from the hospital"); k.note(c, "changed", "Home from the hospital", pid, was=was or None, now=new)
        return k.back("The day is corrected. Every date that hangs on it has moved." if was else "Saved. The 48 hours for the return visit are running." if r and r["counts"] is not False else "Saved.", to=to)

    @k.change("/episodes/<sid>/resume", writes=["hospital-stays", "visits"])
    def let_them_go_back(sid):
        t = request.form; k.fresh(); to = f"/episodes/{sid}/resumption"
        with k.seen() as c:
            s, r = the_stay(c, sid)
            if not r: return k.refuse("A hospital stay", None, 404)
            now, pid = k.now(c), s["patient_id"]; held = still(c, r["held"], "held")
            if not s.get("to"): return k.back("Write down that they're home first. Until then the visits stay on hold.", to=to)
            if not held: return k.back("The visits already went back. Nothing changed.", to=to)
            if t.get("seen") != "|".join(held): return k.back("The visits on hold changed since you opened this page. Look again.", to=to)
            day = now.date().isoformat(); ahead = [y for y in held if store.get(c, "visits", y)["date"] >= day]; past = [y for y in held if y not in ahead]
            change_visits(c, pid, ahead, "Back on the schedule after a hospital stay", status="scheduled", held_for=None); change_visits(c, pid, past, "Not made: in the hospital", status="missed", missed_reason="In the hospital")
            store.put(c, "hospital-stays", sid, dict(hold=dict(s.get("hold") or {}, lifted=dict(at=now.isoformat()[:19], by=g.me["person_id"], back=ahead, closed=past))), pid, why="The visits went back"); k.note(c, "changed", "Let the visits go back", pid, back=ahead, closed=past)
        return k.back(". ".join(x for x in (f"{many(len(ahead), 'visit')} back on the schedule" if ahead else "", f"{len(past)} closed as in the hospital" if past else "") if x) + ".", to=to)

    @k.change("/episodes/<sid>/ask-orders", writes=["outside-request", "hospital-stays"])
    def ask_for_orders(sid):
        k.fresh(); to = f"/episodes/{sid}/resumption"; say = request.form.get("words", "").strip()[:2000]
        with k.seen() as c:
            s, r = the_stay(c, sid); old = r and store.get(c, "orders", r["before"]["order"])
            if not r or not old: return k.refuse("A hospital stay", None, 404)
            if not s.get("to"): return k.back("Write down that they're home first.", to=to)
            if s.get("asked"): return k.back(f"The doctor was already asked {when(s['asked']['at'])}. It went once.", to=to)
            if not say: return k.back("Write what the office will read.", to=to, again=True)
            now, back = k.now(c), r["clocks"].get("resumption") or r["clocks"].get("first-visit") or {}
            name = to_office(c, f"{sid}-orders", s["patient_id"], old["prescriber"], k.names(c), "Orders to resume care", "New orders after the hospital", "Orders to resume home health", say, now, dict(rule="Needed for the first visit back", due=back.get("due"), latest_useful=back.get("due")))
            if not name: return k.back("It already went. Nothing was sent twice.", to=to)
            store.put(c, "hospital-stays", sid, dict(asked=dict(at=now.isoformat()[:19], by=g.me["person_id"], request=f"{sid}-orders")), s["patient_id"], why="Asked for orders to resume"); k.note(c, "changed", "Asked for orders to resume", s["patient_id"], office=name)
        return k.back(f"Written down as sent to {name}. Nothing left FAITH.", to=to)

    # ---- CL15, the five-day window

    VOICES = [("documentation", "What the notes say"), ("order", "What the order says"), ("clinician", "What the clinician says"), ("twins", "What the rules count")]
    def next_span(r): a, z = date.fromisoformat(r["starts"]), date.fromisoformat(r["last"]); return z + timedelta(days=1), z + timedelta(days=(z - a).days + 1)
    def span(r): return f"{short_day(r['starts'])} to {short_day(r['last'])}"
    find_period = newest("renewal", lambda b: (b["open"], b["days_left"] >= 0, -b["days_left"]))
    @k.screen("CL15", needs=["orders", "assessments"], path="/patients/<patientId>/plan/<planId>/renewal", find=lambda c, ctx: (f := find_period(c, ctx)) and dict(patientId=f["patientId"], planId=(f["key"] or ":now").split(":")[1]))
    def renewal(patientId, planId):
        """planId is the last day of the period. Anything else means the one that's running."""
        x, no = chart_page(k, patientId)
        if no: return no
        pid = x.pid
        with k.seen() as c: rows = {r["key"].split(":")[1]: r["body"] for r in store.worked(c, "renewal", pid)}; clocks = {r["key"].split(":", 1)[1]: r["body"] for r in store.worked(c, "clock", pid)}; gaps = {r["key"]: r["body"] for r in store.worked(c, "visit-gap", pid)} if k.may("visit-gap") else {}
        past = sorted(((n.split(":")[1], b) for n, b in clocks.items() if n.startswith("recertification:")), reverse=True); r = rows.get(planId); aside = not r and a_day(planId) and next((b for n, b in past if n == planId), None); r = r or rows.get(max(rows, default=""))
        periods = d.dialog("periods", "Prior periods", d.stack(*[d.row(d.sub(f"Ends {short_day(n)}", b["why"]), d.tag(*TAG[b["state"]])) for n, b in past if not r or n != r["last"]])) if len(past) > (1 if r else 0) else ""
        prior = d.btn("Prior periods", open="periods") if periods else d.btn("Prior periods", off="This is the first period of this care"); ords = d.btn("View orders", k.url("CL06", patientId=pid, orderId=r["order"] if r else None) or records(x, "orders")) if "orders" in x.by else d.btn("View orders", off="No order is on file yet")
        if not r:
            return k.desk("CL15", j(x.strip(), d.panel("Recertification", d.txt(f"{x.head['first']}'s care has ended, so there's nothing to renew." if x.status not in LIVE else "The first visit hasn't been made yet, so no period has started.", ""))), title="Frequency and recertification", actions=[prior, ords], dialogs=[periods], ctx=dict(patientId=pid, planId=None))
        a, z = next_span(r); order = r["order"] and rec(x, "orders", r["order"]); done = sum(y["done"] for y in r["packet"]); url = f"/patients/{pid}/plan/{r['last']}"; owner = r["owner"] or {}
        state = ("Renewed", "mint") if r["state"].startswith("done") and order else (f"{r['late_by']} late", "red") if r["state"] == "overdue" else ("Renewal pending", "warn") if r["open"] else ("Order needed", "red" if r["days_left"] < 0 else "warn") if r["state"].startswith("done") else (f"Window opens {short_day(r['first'])}", "cyan")
        if request.args.get("show") == "packet": return packet(x, r, rows, clocks, gaps, order, a, z, state)
        # Visits by week
        weeks = sorted(r["weeks"].items(), key=lambda y: list(words.DISCIPLINE).index(y[0]) if y[0] in words.DISCIPLINE else 9); today = x.now.date().isoformat()
        def grid_(l):
            line = lambda n, f, tone: d.wrap("weeks", el("b", n), *[d.wrap("week", d.wrap("small muted", short_day(w["week"])), d.wrap(f"{tone} big", w[f])) for w in l], style=f"grid-template-columns:78px repeat({max(4, len(l))},minmax(0,1fr))")
            return j(line("Ordered", "ordered", "cyan"), line("Made", "made", "mint"), line("Missed", "missed", "red") if any(w["missed"] for w in l) else "")
        def about(disc, l):
            w = l[-1]; end = (date.fromisoformat(w["week"]) + timedelta(days=6)).isoformat(); ahead = [y for y in x.visits if y["discipline"] == disc and y["status"] == "scheduled" and today <= y["date"] <= end]
            going = f"The week of {short_day(w['week'])} isn't over. {many(len(ahead), 'visit') if ahead else 'No visit'} {'is' if len(ahead) < 2 else 'are'} on the schedule for it." if end >= today else ""
            odd = [clocks.get(f"visits:{disc}:{y['week']}") for y in l if y["state"] in ("can't tell", "overdue")]; odd = [y for y in odd if y]; g_ = [gaps[n] for n in r["gaps"] if n in gaps and gaps[n]["discipline"] == disc]
            return j(v.muted(going) if going else "", d.note(f"{many(len(g_), 'visit')} {'needs' if len(g_) == 1 else 'need'} a reason", " ".join(f"{y['what']}. {y['why']}" for y in g_[:2]) + f" It closes with {lower(g_[0]['closes'])}.", "warn") if g_ else d.note(f"{many(len(odd), 'week')} {'needs' if len(odd) == 1 else 'need'} a look", odd[-1]["why"], "warn") if odd else "")
        pick = d.wrap("fh-toggle", *[el("button", words.DISCIPLINE.get(n, n), type="button", cls="fh-btn", data_toggle="weeks", data_show=f"#weeks-{n}", aria_pressed="true" if i == 0 else "false") for i, (n, _) in enumerate(weeks)], role="group", aria_label="Which visits") if len(weeks) > 1 else ""
        plan = next((y for y in x.by.get("orders", []) if y["body"].get("frequencies") and y["body"]["taken"] <= r["last"] and y["record_key"] != r["order"]), None)
        left = d.panel(f"{words.DISCIPLINE.get(weeks[0][0], 'Visit')} visits by week" if len(weeks) == 1 else "Visits by week", d.stack(pick, v.label("Weeks beginning · visit counts"), *[d.wrap("stack", grid_(l), about(n, l), id=f"weeks-{n}", hidden=i > 0) for i, (n, l) in enumerate(weeks)]) if weeks else d.txt("No order says how many visits a week, so there's nothing to count against."), f"{plan['body']['kind']}, {short_day(plan['body']['taken'])}" if plan else "No order with a schedule")
        # The next period. Only what an order says
        says = order and (often(order.get("frequencies")) or (order.get("text") or "").split(". ", 1)[-1]); nxt = v.box(v.bar(d.sub(f"Next period · {short_day(a)} to {short_day(z)}", says or "Nobody has written it yet. FAITH never says how often to come. A clinician does, with the doctor."), d.tag("Signed" if order and order.get("signed") else "Not signed yet" if order else "Not written", "mint" if order and order.get("signed") else "violet" if order else "mute")))
        may = g.me["role"] in DECIDES and k.may_write("orders"); early = r["opens_in"] > 0; pen = "" if order or not may else d.btn("Write the next order", off=f"The window opens {short_day(r['first'])}. An order before then doesn't count") if early else d.btn("Write the next order", open="order")
        said = d.panel("Four voices, kept apart", d.wrap("columns two", *[v.box(v.label(t), d.txt(voice(b), "" if b.get("says") else "muted"), v.muted(f"{b['from'] or 'Not named'}, {when(b['at'])}" if b.get("says") and b.get("at") else "")) for n, t in VOICES if (b := r["voices"][n])], style="grid-template-columns:repeat(2,minmax(0,1fr))"), "Each says what it says")
        # The packet
        seen = next((y for y in sorted(x.visits, key=lambda y: y["date"], reverse=True) if y["visit_type"] == "RECERT" and r["starts"] <= y["date"] and y["date"] <= max(r["last"], today)), None); test = r["assessment"] and k.url("CL05", assessmentId=r["assessment"]); there = k.url("EV01", patientId=pid, id=seen["visit_id"]) if seen and seen["status"] == "scheduled" and seen["staff_id"] == g.me["person_id"] and k.may_open("EV01") else None
        go = d.btn("Open the assessment", test) if test else d.btn("Open the assessment visit", there or records(x, "visits", seen["visit_id"])) if seen else d.btn("Open the assessment visit", off=f"The window opens {short_day(r['first'])}" if early else "Nobody has the visit yet. The scheduler sets it")
        pending = [y["name"] for y in r["packet"] if not y["done"]]
        packet_status = f"{len(pending)} awaiting verification" if pending else "All items verified" if r["packet"] else "No items to verify"
        right = d.panel("Recertification review", d.stack(v.bar(d.ring(100 * done / len(r["packet"]), f"{done} / {len(r['packet'])}", "mint" if done == len(r["packet"]) else "cyan", 86) if r["packet"] else "", d.sub(packet_status, f"First outstanding item · {pending[0]}" if pending else "Packet readiness")), *[d.row(d.sub(y["name"], y["words"]), d.tag("Verified", "mint") if y["done"] else d.tag("Waiting", "mute") if early or y["name"] == "Doctor's signature" else d.tag("Open", "warn")) for y in r["packet"]],
            d.field("Review owner", f"{who(owner)}   ·   by {short_day(r['last'])}"), go, d.btn("See the skilled needs", k.url("CN02", patientId=pid)) if k.may_open("CN02") else "", pen, v.muted("What's written for the next period stays apart from today's orders and the schedule until it starts.")), f"Ended {short_day(r['last'])}" if r["days_left"] < 0 else f"Day {(x.now.date() - date.fromisoformat(r['starts'])).days + 1} of {(z - a).days + 1}")
        why = clocks.get(f"recertification:{r['last']}"); top = d.note(f"The period that ended {short_day(planId)} is settled", f"{aside['why']} This is the one that's running.", "cyan") if aside else d.note("This window was missed", why["why"], "red") if r["state"] == "overdue" and why else ""; other = [b for n, b in rows.items() if n != r["last"]]
        more = d.sheet_link(f"The period from {span(other[0])} is still open too" if other[0]["days_left"] < 0 else f"Go to the period that's running, {span(other[0])}", f"/patients/{pid}/plan/{other[0]['last']}/renewal") if other else ""
        return k.desk("CL15", j(x.strip(d.tag(*state)), top, more, d.cols(1.66, 1, j(left, nxt, said), right)), title="Frequency and recertification", actions=[prior, ords, d.btn("Prepare review packet", f"{url}/renewal?show=packet", "primary")], dialogs=[periods, order_sheet(x, r, a, z, url) if pen and not early else ""], ctx=dict(patientId=pid, planId=None))

    def next_weeks(r): a, z = next_span(r); return -(-((z - a).days + 1) // 7)
    def order_sheet(x, r, a, z, url):
        """What the doctor said, written down by the clinician who heard it. Every box starts empty: FAITH never fills in how often."""
        old = next((y["body"] for y in x.by.get("orders", []) if y["body"].get("diagnoses")), {}); line = lambda i: d.wrap("often", el("select", el("option", "Discipline", value=""), *[el("option", t, value=n) for n, t in words.DISCIPLINE.items()], name="disc", cls="say", aria_label=f"Discipline, row {i}"), el("input", type="number", name="times", cls="say", min=1, max=21, aria_label=f"Visits per week, row {i}", placeholder="Visits a week"), el("input", type="number", name="weeks", cls="say", min=1, max=next_weeks(r), aria_label=f"Number of weeks, row {i}", placeholder="Weeks"))
        return d.dialog("order", f"The order for {short_day(a)} to {short_day(z)}", d.form(f"{url}/order", d.field("Doctor", x.names.get(old.get("prescriber"), "Nobody is named")), d.say("taken", "Day the doctor gave it", "date", x.now.date().isoformat(), min=r["first"], max=x.now.date().isoformat(), need=True), v.label("How often each one comes"), *[line(i) for i in range(1, 6)], d.txt("For a change in frequency, repeat the discipline in the next row. Its visits begin when the previous schedule ends."),
            d.say("purpose", "What it's for", rows=3, need=True, hint="In your words. The skilled need it answers"), d.say("more", "How many more weeks the doctor expects", "number", min=1, need=True, hint="Medicare asks the doctor for this at every renewal"), d.field("Diagnoses", "; ".join(y["words"] for y in old.get("diagnoses") or []) or "None on file"), d.note("It isn't signed yet", "It lands with the other unsigned orders and goes to the doctor's office from there.", "cyan"), save="Write the order"))

    def packet(x, r, rows, clocks, gaps, order, a, z, state):
        """Everything a person needs to renew or not, on one page that prints, each fact with the record it came from."""
        pid = x.pid; src = lambda kind, key, t: el("a", t, href=records(x, kind, key), cls="tall") if key and records(x, kind) else t
        with k.seen() as c: fn = [t for y in store.worked(c, "function", pid) for t in y["body"]["all"] if t["total"]]; k.note(c, "read", "Review packet", pid, period=r["last"])
        orders = [y for y in x.by.get("orders", []) if y["body"]["taken"] <= max(r["last"], x.now.date().isoformat())]; old = next((y["body"] for y in orders if y["body"].get("diagnoses")), {}); weeks = sorted(r["weeks"].items()); K = {"True": ("Still true", "mint"), "Ending": ("Ending", "warn"), "Not confirmed": ("Not confirmed", "warn"), "Fits nothing": ("Fits nothing", "red")}
        parts = [d.panel("The period", d.rows([("Care began", short_day(r["soc"])), ("This period", span(r)), ("Assessment window", f"{short_day(r['first'])} to {short_day(r['last'])}"), ("Next period", f"{short_day(a)} to {short_day(z)}"), ("Doctor", x.names.get(old.get("prescriber"), "Not named")), ("Review owner", who(r["owner"])), ("Diagnoses", "; ".join(y["words"] for y in old.get("diagnoses") or []) or "None on file")]), d.tag(*state)),
            d.flush("What's ready and what isn't", d.table(["Item", "What the record shows", "Status"], [[y["name"], y["words"], d.tag("Verified", "mint") if y["done"] else d.tag("Open", "warn")] for y in r["packet"]], id="ready")),
            d.flush("Visits, ordered and made", d.table(["Discipline", "Week of", "Ordered", "Made", "Missed"], [[words.DISCIPLINE.get(n, n) if i == 0 else "", short_day(w["week"]), w["ordered"], w["made"], w["missed"]] for n, l in weeks for i, w in enumerate(l)], "No order says how many visits a week.")),
            d.panel("Visits nobody can account for", d.stack(*[d.row(d.sub(gaps[n]["what"], gaps[n]["why"]), "") for n in r["gaps"] if n in gaps])) if r["gaps"] else "",
            d.flush("Why it takes a skilled person", d.table(["Need", "In the clinician's words", "Last shown", "Stands"], [[n["kind"].replace("_", " ").capitalize(), n["words"] or "Nothing written", short_day(n["last"]) if n["last"] else "Never", d.tag(*K.get(n["stands"], (n["stands"], "mute")))] for n in r["needs"]], "No skilled need is on file.")),
            d.panel("Four voices, kept apart", d.stack(*[d.row(d.sub(t, voice(b)), f"{b['from'] or 'Not named'}, {when(b['at'])}" if b.get("says") and b.get("at") else "No source") for n, t in VOICES if (b := r["voices"][n])])),
            d.flush("Function over the care", d.table(["Day", "Score", "From"], [[short_day(t["date"]), f"{t['total']} of 60", src("assessments", t["assessment"], "Assessment")] for t in sorted(fn, key=lambda t: t["date"])], "Never scored.")),
            d.flush("Orders", d.table(["Taken", "Order", "What it says", "Signed"], [[short_day(y["body"]["taken"]), src("orders", y["record_key"], y["body"]["kind"]), plain(y["body"]["text"]), short_day(y["body"]["signed"]) if y["body"].get("signed") else "Not yet"] for y in sorted(orders, key=lambda y: y["body"]["taken"])], "No order is on file.")),
            v.muted(f"Put together {when(x.now.isoformat()[:16])} for {me()}, from {x.name}'s orders, visits, signed notes and assessments. FAITH counts. A clinician decides if care goes on, and the doctor signs.")]
        return k.desk("CL15", j(x.strip(d.tag(*state)), d.stack(*parts)), title="Review packet", actions=[d.btn("Back to the review", f"/patients/{pid}/plan/{r['last']}/renewal"), el("button", "Print it", type="button", cls="btn action primary", data_print=True)], ctx=dict(patientId=pid, planId=None))

    @k.change("/patients/<pid>/plan/<last>/order", writes="orders")
    def next_order(pid, last):
        t = request.form; k.fresh(); to = f"/patients/{pid}/plan/{last}/renewal"
        if g.me["role"] not in DECIDES: return k.refuse("Writing an order", pid)
        with k.seen() as c:
            lock(c, f"{pid}:{last} order"); now = k.now(c); rows = store.worked(c, "renewal", pid, key=f"{pid}:{last}"); r = rows and rows[0]["body"]
            if not r: return k.refuse("That period", pid, 404)
            a, z = next_span(r); text = f"Certification {a} to {z}. "; had = next((y for y in store.find(c, "orders", pid) if y["body"]["kind"] == "Recertification" and (y["key"] == r["order"] or (y["body"]["text"] or "").startswith(text))), None)
            if had: return k.back(f"The order for the next period is already here, taken {short_day(had['body']['taken'])} by {k.names(c).get(had['body']['taken_by'], 'someone')}. Nothing was added.", to=to)
            if r["opens_in"]: return k.back(f"The window opens {short_day(r['first'])}. An order before then doesn't count.", to=to)
            day = a_day(t.get("taken")); lines = [y for y in zip(t.getlist("disc"), t.getlist("times"), t.getlist("weeks")) if any(y)]; most = next_weeks(r)
            if not day or not r["first"] <= day.isoformat() <= now.date().isoformat(): return k.back(f"The day has to fall between {short_day(r['first'])} and today.", to=to, again=True)
            if not lines or any(n not in words.DISCIPLINE or not i.isdigit() or not w.isdigit() or int(i) < 1 or int(w) < 1 or int(i) > 21 for n, i, w in lines): return k.back("For each schedule, select a discipline and enter visits per week and number of weeks.", to=to, again=True)
            over = next((n for n in {y[0] for y in lines} if sum(int(w) for m, _, w in lines if m == n) > most), None)
            if over: return k.back(f"{words.DISCIPLINE[over]} runs past the end of the period. It holds {most} weeks.", to=to, again=True)
            if not t.get("purpose", "").strip() or not t.get("more", "").isdigit() or not int(t["more"]): return k.back("Write what it's for and how many more weeks the doctor expects.", to=to, again=True)
            old = max((y["body"] for y in store.find(c, "orders", pid) if y["body"].get("diagnoses")), key=lambda y: y["taken"], default=None)
            if not old: return k.back("No plan of care is on file, so there's no doctor or diagnosis to carry forward.", to=to, again=True)
            freqs = [dict(weeks=int(w), discipline=n, visits_a_week=int(i)) for n, i, w in lines]; key = f"{pid}-O{uuid.uuid4().hex[:6]}"
            store.put(c, "orders", key, dict(order_id=key, patient_id=pid, kind="Recertification", text=f"{text}{often(freqs)}. Purpose: {t['purpose'].strip().rstrip('.')[:600]}. The doctor expects about {many(int(t['more']), 'more week')}.", taken=day.isoformat(), taken_by=g.me["person_id"], prescriber=old["prescriber"], route=(store.get(c, "practitioners", old["prescriber"]) or {}).get("signs_through") or old.get("route"), episode=old.get("episode"), diagnoses=old["diagnoses"], frequencies=freqs, sent=None, signed=None, made_up=True, here=True), pid, why="Order for the next period"); k.note(c, "changed", "Order for the next period", pid, starts=a.isoformat())
        return k.back("Written, not signed yet. It has to go to the doctor's office next.", to=to)

    # ---- CL13, the way out and the 31 days after

    DONE = {"done": ("Verified", "mint"), "late": ("Late", "warn"), "open": ("Open", "warn"), "not needed": ("Not needed", "mute")}
    SAID = {"waiting": ("Waiting for a yes", "warn"), "approved": ("Approved", "mint"), "turned down": ("Turned down", "mute")}
    LESSONS = 3          # HH-694: up to three from one stretch of care
    find_way = newest("way-out", lambda b: (b["stage"] != "closed", b["end"]))
    @k.screen("CL13", needs=["assessments", "documents", "visits"], path="/episodes/<episodeId>/transition", find=lambda c, ctx: (f := find_way(c, ctx)) and dict(patientId=f["patientId"], episodeId=f["key"] or f["patientId"]))
    def transition(episodeId):
        """One stretch of care on its way out, by its own key. A patient's number opens the page for care that isn't ending."""
        pid = episodeId.rsplit("-E", 1)[0]; x, no = chart_page(k, pid)
        if no: return no
        with k.seen() as c: row = store.worked(c, "way-out", key=episodeId); clocks = {r["key"].split(":", 1)[1]: r["body"] for r in store.worked(c, "clock", pid)}; kept = store.find(c, "lesson", pid)
        if not row and episodeId != pid: return k.refuse("That stretch of care", pid, 404)
        b = row[0]["body"] if row else None; move = d.btn("Transfer", k.url("CL12", patientId=pid)) if k.may_open("CL12") and k.url("CL12", patientId=pid) else ""
        if not b: return k.desk("CL13", j(x.strip(), d.panel("Transition", d.stack(d.txt(f"Nothing says {x.head['first']}'s care is ending: no notice, no last visit on the schedule and no last week of orders." if x.status in LIVE else "This care didn't end with a discharge from the agency, so there are no 31 days to watch.", ""), d.txt("When one of them is on file, the checklist opens here by itself.") if x.status in LIVE else "", d.flex(d.btn("Give the notice that care is ending", open="notice")) if (tell := x.status in LIVE and g.me["role"] in DECIDES and k.may_write("documents")) else ""))), actions=[move], dialogs=[notice_sheet(x, f"/episodes/{pid}", None)] if tell else [], ctx=dict(patientId=pid, episodeId=episodeId))
        end, A, stage, first = b["end"], b["after"], b["stage"], x.head["first"]; sent = clocks.get(f"discharge-summary:{end}") or {}; ring_ = clocks.get(f"call-after-discharge:{end}") or {}; lessons = [r["body"] | {"key": r["key"]} for r in kept if r["body"]["episode"] == b["episode"]]; url = f"/episodes/{episodeId}"
        need = [i for i in b["before"] if i["state"] != "not needed"]; done = [i for i in need if i["state"] == "done" or i["state"] == "late" and (i["words"].startswith(("Sent", "Signed", "Done")))]; short = len(need) - len(done)
        over = A and A["days"] >= A["of"] and x.now.date().isoformat() > A["day31"]; unknown = over and A["home"] is None; closed = b.get("closed_by"); clear = stage == "closed"
        chip = [d.tag("Discharge planning", "cyan") if stage == "planning" else d.tag("Watching to day 31", "cyan") if stage == "watching" else d.tag("Closed", "mint") if closed else d.tag("Ready to close", "mint") if clear else d.tag("Waiting to settle", "warn"), d.tag(f"{len(b['open'])} open", "warn") if b["open"] else d.tag(f"{short} unresolved", "warn") if stage == "planning" and short else ""]
        # Before: the checklist, each line with what shows it
        def shows(i):
            if not i["record"] or not (h := records(x, i["record"][0], i["record"][1])): return i["words"]
            return el("a", i["words"], href=h, cls="tall")
        check = d.flush("Readiness checklist", d.table(["Requirement", "Evidence", "Status"], [[i["name"], shows(i), d.tag("Verify delivery", "warn") if i["name"] == "Summary to the doctor" and sent.get("evidence") == "unverified" and i["state"] == "late" else d.tag("Late", "red") if i["state"] == "late" and i not in done else d.tag(*DONE[i["state"]])] for i in b["before"]], id="ready"), f"{len(need)} apply")
        due = f"The plan is to end care {short_day(end)}, day {b['day']}. That comes from {b['from_']}." if b["planned"] else f"Care ended {short_day(end)}, on day {b['day']}."
        # After: the 31 days and what they're waiting on
        after = ""
        if A:
            pct = 100 * min(A["days"], A["of"]) / A["of"]; bill = [d.row(d.sub(f"Claim for {short_day(q['start'])} to {short_day(q['to'])}", q["words"] or "Not sent yet"), d.tag("Paid", "mint") if q["words"] and q["words"].startswith("Paid") else d.tag("Settled" if q["paid"] else "Not paid yet", "mute" if q["paid"] else "warn")) for q in A["claims"]]
            stay = A["stay"] and f"Back in the hospital {short_day(A['stay']) if a_day(str(A['stay'])) else ''}".strip(); past = next((s for s in A["claims"] if not s["paid"]), None)
            after = d.panel("The 31 days after", d.stack(d.sub(f"Day {A['days']} of {A['of']}" if not over else f"All {A['of']} days have passed", f"{'They ended' if over else 'They end'} {short_day(A['day31'])}, day {A['last_day']} of this care"), d.progress(pct, "mint" if over else "cyan"),
                d.row(d.sub("The call after discharge", f"Made {short_day(A['call'])}" + (f", {ring_['late_by']} late" if ring_.get("late_by") else "") if A["call"] else f"Due {short_day(ring_['due'])}" if ring_.get("due") else "Nobody has written one down"), d.tag("Late" if ring_.get("late_by") else "Done", "warn" if ring_.get("late_by") else "mint") if A["call"] else d.tag("Check the call log", "warn") if over or ring_.get("state") == "overdue" else d.tag("Not due yet" if ring_.get("state") == "open" else "Due soon", "cyan" if ring_.get("state") == "open" else "warn")),
                d.row(d.sub("Hospital since care ended", stay or "None is on file"), d.tag("Yes", "red") if stay else d.tag("None", "mint" if over else "mute")), d.row(d.sub("Still home on day 31", f"Asked after {short_day(A['day31'])}" if A["home"] is None else "Written down"), d.tag("Yes", "mint") if A["home"] else d.tag("No", "red") if A["home"] is False else d.tag("Not known yet", "warn" if over else "mute")), *bill), f"Ended {short_day(end)}")
        holds = d.panel("What keeps this page open", d.stack(*[d.row(d.sub(o["what"], f"{ends(o['words'])} Closes when: {lower(o['closes'])}"), o["who"]) for o in b["open"]]) if b["open"] else d.txt("Nothing. The 31 days have passed, the claims are settled and the result is known." + (f" {x.names.get(closed['by'], 'Someone')} closed it {when(closed['at'])}." if closed else ""), ""), many(len(b["open"]), "thing")) if A else ""
        # Lessons
        teach = k.may_write("lesson"); live = [q for q in lessons if q["state"] != "turned down"]
        def lesson(q):
            t = f"{x.names.get(q['by'], 'Someone')} wrote it {when(q['at'])}. " + (f"{x.names.get(q['decided_by'], 'Someone')} {'said yes, and it went to ' + q['goes_name'] if q['state'] == 'approved' else 'turned it down'} {when(q['decided_at'])}." + (f" {q['decided_why']}" if q.get("decided_why") else "") if q.get("decided_by") else f"It goes to {q['goes_name']} only if somebody says yes.")
            return v.box(d.stack(v.bar(el("b", q["words"]), d.tag(*SAID[q["state"]])), v.muted(t), d.flex(d.do("Approve it", f"{url}/lesson/{q['key']}", "primary", ask=f"Send it to {q['goes_name']}?", said="approved"), d.do("Turn it down", f"{url}/lesson/{q['key']}", said="turned down")) if teach and q["state"] == "waiting" else ""))
        add = d.btn("Add a lesson", off=f"There are {LESSONS} already. Turn one down first") if len(live) >= LESSONS else d.btn("Add a lesson", open="lesson")
        learn = d.panel("What this care taught", d.stack(*[lesson(q) for q in lessons], d.txt("Nobody has written a lesson yet.") if not lessons else "", d.flex(add) if teach else ""), f"{len(live)} of {LESSONS}") if A else ""
        # Readiness
        c_ = sent if A else {}; own = person(x, c_.get("owner")) if c_.get("owner") else person(x, next((y["staff_id"] for y in x.visits if y["visit_type"] == "DC"), (x.nurse or {}).get("staff_id"))); plan = x.plan or {}; doctor = x.names.get(plan.get("prescriber")); dates = [clocks.get(n, {}) for n in (f"discharge:{end}", f"discharge-summary:{end}", f"call-after-discharge:{end}")]; nxt = min((q["due"] for q in dates if not over and q.get("due") and q["state"] in ("open", "due soon", "overdue")), default=A["day31"] if A and not over else None if A else end)
        # Use the same episode-specific receipt as the deadline instead of the next available summary.
        doc = next((key for source, key in sent.get("based_on", []) if source == "documents"), None)
        paper = next((y for y in x.by.get("documents", []) if y["record_key"] == doc), None) if A and doc else None
        side = d.panel("Readiness", d.stack(v.bar(d.ring(100 * len(done) / len(need), f"{len(done)} / {len(need)}", "mint" if not short else "cyan", 96) if need else "", d.sub(f"{short} still unresolved" if short else "All steps verified" if need else "No required steps", "First outstanding step · " + next(i["name"] for i in need if i not in done) if short else "Readiness checklist")), d.row("Plan owner", who(own) if own else "Nobody yet"), d.row("Transfer to", doctor or "No doctor on file"), d.row("Next check", when(nxt) if nxt else f"Waits on the {lower(b['open'][0]['who'])}" if b["open"] else "Nothing is due"),
            d.btn("View the receipt" if paper["body"].get("transmitted") else "View the summary", records(x, "documents", paper["record_key"])) if paper else d.btn("View the summary", off="No sent summary on file" if A else "It's written when care ends"), v.muted(f"{due} Only what's on file counts. Being ready doesn't end care. A person does.")), short_day(end))
        # What a person can do
        clinic = g.me["role"] in DECIDES; review = d.btn("Review transition", open="review"); acts = [move, d.btn("Decision history", open="past")]; sheets = [review_sheet(b, need, done, first), past_sheet(x, b, A, lessons, paper)]; steps = []
        open_ = {i["name"] for i in need if i not in done}
        if clinic and k.may_write("documents") and "Notice that care is ending" in open_: steps.append(d.btn("Give the notice", open="notice")); sheets.append(notice_sheet(x, url, end))
        if clinic and k.may_write("documents") and not closed: steps.append(d.btn("Write the instructions for home" if "Instructions for home" in open_ else "Write the instructions again", open="home")); sheets.append(leaving_sheet(x, url, end))
        if A and not closed and sent and not sent.get("done_at") and clinic and k.may_write("documents"):
            steps.append(d.btn("Record prior delivery", open="receipt"))
            sheets.append(d.dialog("receipt", "Record prior delivery of the summary", d.form(f"{url}/receipt",
                d.txt("Check the outgoing log for this discharge. This adds the receipt only. It sends nothing."),
                d.say("day", "Date sent", "date", "", min=end, max=x.now.date().isoformat(), need=True),
                d.say("recipient", "Doctor or office that received it", need=True),
                d.say("reference", "Transmission receipt or log reference", need=True), save="Save the receipt")))
            if k.may_write("outside-request"):
                steps.append(d.btn("Send the summary", open="summary"))
                sheets.append(summary_sheet(x, b, url, doctor))
        if A and not A["call"] and not closed and k.may_write("after-discharge"):
            steps.append(d.btn("Record an earlier call" if over else "Record the call", open="call"))
            sheets.append(d.dialog("call", "The call after discharge", d.form(f"{url}/call", d.say("day", "Day of the call", "date", "" if over else x.now.date().isoformat(), min=end, max=min(A["day31"], x.now.date().isoformat()), need=True), d.say("with", "Who you talked to", need=True), d.say("words", "What they said", rows=3, need=True, hint="How they're doing, their medicines and the next doctor visit"), save="Save the call")))
        if unknown and k.may_write("after-discharge"): steps.append(d.btn("Write down day 31", open="day31")); sheets.append(d.dialog("day31", "Was the patient still home on day 31?", d.form(f"{url}/day31", *[el("label", el("input", type="radio", name="home", value=t, required=True), el("span", s_), cls="choice") for t, s_ in (("yes", f"Yes, home on {short_day(A['day31'])}"), ("no", "No"))], d.say("stay", "If they went back to the hospital, the day", "date", min=end, max=x.now.date().isoformat()), d.say("how", "How you know", need=True, hint="Who you called, or which hospital you checked with"), save="Save it")))
        if A and k.may_write("episode-close") and not closed: steps.append(d.do("Close the page", f"{url}/close", ask=f"Close {first}'s page? It keeps its whole history.") if clear else d.btn("Close the page", off="Still open: " + listed([lower(o["what"]) for o in b["open"]])))
        if teach and A: sheets.append(lesson_sheet(x, b, url, clocks, lessons))
        todo = d.panel("What to do next", d.stack(*steps)) if steps else ""
        late = [i for i in b["before"] if i["state"] == "late"]; warn = d.note("Something here is late", " ".join(f"{i['name']}: {ends(lower(i['words']))}" for i in late), "warn") if late else d.note("Still to settle before the last visit", ends(listed([lower(i["name"]) for i in need if i not in done])).capitalize(), "warn") if stage == "planning" and short else ""
        return k.desk("CL13", j(x.strip(*chip), d.cols(1.68, 1, j(check, warn, after, holds, learn), j(side, todo))), title="Transition of care", actions=[*acts, el("button", "Review transition", cls="btn primary", type="button", data_open="review")], dialogs=sheets, ctx=dict(patientId=pid, episodeId=episodeId))

    def review_sheet(b, need, done, first):
        left = [d.row(d.sub(i["name"], i["words"]), d.tag("Open", "warn")) for i in need if i not in done]; more = [d.row(d.sub(o["what"], f"{ends(o['words'])} Closes when: {lower(o['closes'])}"), o["who"]) for o in b["open"] if o["what"] not in {i["name"] for i in need}]
        return d.dialog("review", "Review transition", d.stack(v.label("Before care ends") if left else "", *left, v.label("After care ends") if more else "", *more, d.txt("Nothing is open.", "") if not left and not more else "", d.txt(f"Whoever is named does it. {first}'s page stays open until all tasks are complete.")))

    def past_sheet(x, b, A, lessons, paper):
        """Everything that was decided or sent on the way out, in the order it happened."""
        l = [(i["name"], i["words"], (rec(x, *i["record"]) or {}).get("signed_at") or (rec(x, *i["record"]) or {}).get("dated") or (rec(x, *i["record"]) or {}).get("date")) for i in b["before"] if i["record"]]
        if A: l += [("Care ended", f"Day {b['day']}", b["end"])] + ([("The call after discharge", "Made", A["call"])] if A["call"] else []) + [("A lesson was " + ("approved" if q["state"] == "approved" else "turned down"), f"{x.names.get(q['decided_by'], 'Someone')}: {q['words']}", q["decided_at"]) for q in lessons if q.get("decided_at")]
        if b.get("closed_by"): l.append(("The page was closed", x.names.get(b["closed_by"]["by"], "Someone"), b["closed_by"]["at"]))
        if paper: l.append(("Summary to the doctor", "Sent", paper["body"]["dated"]))
        return d.dialog("past", "Decision history", d.stack(*[d.row(d.sub(a, w), when(t)) for a, w, t in sorted((q for q in l if q[2]), key=lambda q: q[2])]) if any(q[2] for q in l) else d.txt("Nothing has been decided yet."))

    HOW = (("signed", "The patient signed it"), ("helper", "Somebody signed for them"), ("refused", "They wouldn't sign it"))
    def notice_sheet(x, url, end):
        today = x.now.date().isoformat()
        return d.dialog("notice", "The notice that care is ending", d.form(f"{url}/notice", d.txt("Medicare's own paper goes in the patient's hands at least 2 days before everything ends. It says how to ask for a review. Write down here what happened."), d.say("ends", "The day care is planned to end", "date", end, need=True), d.say("day", "The day they got it", "date", today, max=today, need=True), d.say("how", "What happened", options=list(HOW), need=True), d.say("words", "Who signed, or what they said", rows=2, hint="Needed unless the patient signed it. When somebody won't sign, the day they were given it counts"), save="Put it on file"))
    def leaving_sheet(x, url, end):
        with k.seen() as c: takes, gone, open_, vague = medicines.taking(c, x.pid); N = k.names(c); folk = {i: N[i] for r in store.find(c, "orders", x.pid) + store.find(c, "referrals", x.pid) for f in ("prescriber", "following_practitioner", "ordering_practitioner") if (i := r["body"].get(f)) and i in N}
        today = x.now.date().isoformat()
        return d.dialog("home", "Instructions for home", d.form(f"{url}/instructions", d.say("watch", "What to watch for", rows=3, need=True, hint="In the words you used with them"), d.say("call", "Who to call, and when", need=True), d.say("doctor", "The next doctor visit is with", options=[("", "Nobody has set one yet"), *folk.items()]), d.say("visit", "The day of that visit", "date", min=today if end > today else end), d.say("meds", "The medicines they take now", rows=max(3, len(takes) + 1), value="\n".join(takes), need=True, hint="From the record, one to a line. Fix it and sign it" + (". Stopped and left off: " + listed([f"{lower(n)}, {short_day(t)}" for n, t in gone]) if gone else "")), d.note("Not settled yet", f"The lists still disagree about {listed(open_)}, so {'it is' if len(open_) == 1 else 'they are'} left off. Ask the doctor before the patient goes by this.", "warn") if open_ else "", d.note("Read the answer first", f"{listed(vague).capitalize()} {'was' if len(vague) == 1 else 'were'} settled, and the answer doesn't say whether the patient keeps taking {'it' if len(vague) == 1 else 'them'}. Make the list match it.", "warn") if vague else "", d.say("day", "The day they got it", "date", min(today, end), max=today, need=True), save="Sign it and put it on file"))

    def summary_sheet(x, b, url, doctor):
        """Drafted from the record, one fact at a time. The clinician who sends it makes it right first."""
        inside = [y for y in x.visits if b["soc"] <= y["date"] <= b["end"] and y["status"] == "done"]; by = {}; [by.setdefault(y["discipline"], []).append(y) for y in inside]
        with k.seen() as c: takes, gone, open_, vague = medicines.taking(c, x.pid); fn = sorted((t for r in store.worked(c, "function", x.pid) for t in r["body"]["all"] if t["total"] and b["soc"] <= t["date"] <= b["end"]), key=lambda t: t["date"])
        told = next((i for i in b["before"] if i["name"] == "Instructions for home"), {})
        text = f"{x.name}, home health {words.nice_day(b['soc'])} to {words.nice_day(b['end'])}" + (f" for {lower((x.plan.get('diagnoses') or [{}])[0].get('words', ''))}" if x.plan and x.plan.get("diagnoses") else "") + ". " + (f"Visits made: {listed([f'{words.DISCIPLINE.get(n, n).lower()} {len(l)}' for n, l in by.items()])}. " if by else "") + (f"Function total {fn[-1]['total']} of 60 on {short_day(fn[-1]['date'])}, {fn[0]['total']} on {short_day(fn[0]['date'])}. " if len(fn) > 1 else "") + (f"Goals on the plan: {'; '.join(lower(t) for t in x.goals())}. " if x.goals() else "") + (f"Medicines they take now: {'; '.join(takes)}. " if takes else "") + (f"Stopped during this care: {listed([f'{lower(n)} on {short_day(t)}' for n, t in gone])}. " if gone else "") + (f"Not settled, and still needs your answer: {listed(open_)}. " if open_ else "") + (f"Instructions for home: {lower(told['words'])}." if told.get("state") == "done" else "")
        return d.dialog("summary", "Send the summary to the doctor", d.form(f"{url}/summary", d.field("To", doctor or "No doctor is on file"), d.say("words", "What the doctor will read", rows=9, value=text, need=True, hint="FAITH put these facts together from the record. Fix it and add what only you know"), d.txt("It's a stand-in. FAITH keeps it and nothing leaves."), save="Sign and send it"))

    def lesson_sheet(x, b, url, clocks, lessons):
        """What the record itself shows went late in this care, as a start. A person writes the lesson and a person says yes to it."""
        late = {}; [late.setdefault(q["name"].split(":")[0], []).append(q) for q in clocks.values() if q["state"] == "done late" and b["soc"] <= (q.get("opened_at") or "")[:10] <= (b["after"] or {}).get("day31", b["end"])]
        from_ = [f"{n} was late {'once' if len(l) == 1 else str(len(l)) + ' times'}, by {l[0]['late_by']}{'' if len(l) == 1 else ' the first time'}. " for n, l in sorted(late.items(), key=lambda q: -len(q[1]))[:3]]
        with k.seen() as c: x.c = c; folk = crew(x)
        return d.dialog("lesson", "Add a lesson", d.form(f"{url}/lesson", d.stack(v.label("What the record shows"), *[el("button", t, type="button", cls="btn", style="text-align:left;justify-content:flex-start;white-space:normal", data_pick=f"words={quote(t)}") for t in from_]) if from_ else "", d.say("words", "What to do differently next time", rows=3, need=True), d.say("to", "Who should hear it", options=[(m["id"] or "", f"{m['name']}, {m['role']}" if m["id"] else m["name"]) for m in folk]), d.note("It waits for a yes", "It goes nowhere until somebody approves it. No more than three from one stretch of care.", "cyan"), save="Save it"))

    def leaving_care(key):
        """Who this is about and their stretch of care, when they can be told it's ending: (patient's number, the row or None), or a refusal."""
        pid = key.rsplit("-E", 1)[0]; k.fresh(); x, no = chart_page(k, pid)
        if no: return None, None, no
        if g.me["role"] not in DECIDES: return None, None, k.refuse("Papers for the end of care", pid)
        with k.seen() as c: row = store.worked(c, "way-out", key=key)
        return (x, row[0]["body"], None) if row else (x, None, None) if key == pid and x.status in LIVE else (None, None, k.refuse("That stretch of care", pid, 404))
    @k.change("/episodes/<key>/notice", writes="documents")
    def give_notice(key):
        x, b, no = leaving_care(key); t = request.form; to = f"/episodes/{key}/transition"
        if no: return no
        how, say, day, ends_ = t.get("how"), " ".join(t.get("words", "").split())[:300].rstrip("."), a_day(t.get("day")), a_day(t.get("ends")); today = x.now.date()
        if how not in dict(HOW): return k.back("Say what happened: they signed, somebody signed for them, or they wouldn't.", to=to, again=True)
        if how != "signed" and not say: return k.back("Write who signed for them, or what they said.", to=to, again=True)
        if not day or not ends_ or day > today: return k.back("Give the day they got it, today or before, and the day care is planned to end.", to=to, again=True)
        if day > ends_ or b and day.isoformat() < b["soc"] or (ends_ - day).days > 60: return k.back("Those two days don't fit. The notice comes while care is going on, shortly before it ends.", to=to, again=True)
        text = f"Covered home health for {x.name} is planned to end on {ends_.isoformat()}. How to ask for a review is on this page. " + {"signed": "Signed by the patient.", "helper": f"Signed for the patient by {say}.", "refused": f"The patient got it and wouldn't sign: {say}."}[how]
        with k.seen() as c:
            lock(c, f"{x.pid} notice")
            if any(r["body"]["kind"] == "Notice that care is ending" and f"end on {ends_.isoformat()}" in (r["body"]["text"] or "") for r in store.find(c, "documents", x.pid)): return k.back(f"A notice for {short_day(ends_.isoformat())} is already on file. Nothing was added.", to=to)
            doc = store.new_key("notice-ending", x.pid); store.put(c, "documents", doc, dict(doc_id=doc, patient_id=x.pid, kind="Notice that care is ending", text=text, dated=day.isoformat(), author=me(), signed_at=day.isoformat(), typed_by=g.me["person_id"], made_up=True), x.pid, why="Gave the notice that care is ending"); k.note(c, "changed", "Gave the notice that care is ending", x.pid, day=day.isoformat(), ends=ends_.isoformat())
        k.fresh(); n = (ends_ - day).days
        with k.seen() as c: row = store.worked(c, "way-out", x.pid)
        return k.back(f"On file. They got it {many(n, 'day')} before care ends." + ("" if n >= 2 else " Medicare asks for 2, so it stays marked late."), to=f"/episodes/{max(row, key=lambda r: r['body']['soc'])['key'] if row else key}/transition")
    @k.change("/episodes/<key>/instructions", writes="documents")
    def instructions(key):
        """What goes home on paper. A medicine the doctor stopped, or one the lists still disagree about, can't be on it."""
        x, b, no = leaving_care(key); t = request.form; to = f"/episodes/{key}/transition"
        if no: return no
        if not b: return k.refuse("That stretch of care", x.pid, 404)
        clean = lambda n: " ".join(t.get(n, "").split())[:1500].rstrip("."); watch_, call, day, next_, doctor = clean("watch"), clean("call"), a_day(t.get("day")), a_day(t.get("visit")), t.get("doctor", ""); today = x.now.date()
        if not watch_ or not call: return k.back("Write what to watch for and who to call.", to=to, again=True)
        if not day or day > today or day.isoformat() < b["soc"]: return k.back("Give the day they got it, today or before.", to=to, again=True)
        if bool(doctor) != bool(next_) or next_ and next_ < day: return k.back("A next visit needs both the doctor and a day after they got this.", to=to, again=True)
        with k.seen() as c:
            lock(c, f"{x.pid} instructions"); name = k.names(c).get(doctor); meds = [m for l in t.get("meds", "").splitlines() if (m := " ".join(l.split())[:160].rstrip("."))]; _, gone, open_, _ = medicines.taking(c, x.pid)
            if not meds: return k.back("Write the medicines they take now. If there aren't any, write none.", to=to, again=True)
            if bad := [(n, on) for n, on in gone if any(re.search(rf"\b{re.escape(n.lower())}\b", m.lower()) for m in meds)]: return k.back(f"The doctor stopped {lower(bad[0][0])} on {short_day(bad[0][1])}, so it can't go home on this list. Take it off, or settle it again with the doctor first.", to=to, again=True)
            if bad := [n for n in open_ if any(re.search(rf"\b{re.escape(n.lower())}\b", m.lower()) for m in meds)]: return k.back(f"The lists still disagree about {lower(bad[0])}. Settle it with the doctor before it goes home on this list.", to=to, again=True)
            if doctor and not name: return k.back("That doctor isn't on this patient's record.", to=to, again=True)
            text = f"What to watch for: {watch_}. Who to call: {call}. " + (f"The next visit with {name}, {words.nice_day(next_.isoformat())}. " if name else "") + (f"Medicines: {'; '.join(meds)}. " if meds else "") + "Approved by a clinician."
            doc = f"{key}-HOME"; old = store.get(c, "documents", doc); store.put(c, "documents", doc, dict(doc_id=doc, patient_id=x.pid, kind="Patient instructions", text=text, dated=day.isoformat(), author=me(), signed_at=today.isoformat(), typed_by=g.me["person_id"], made_up=True), x.pid, why="Wrote the instructions for home"); k.note(c, "changed", "Wrote the instructions for home", x.pid, again=bool(old))
        return k.back(("On file with your name on it." if not old else "On file with your name on it. The one before it is kept, and the patient needs this one on paper.") + ("" if name else " The next doctor visit is still open."), to=to)

    def the_way(c, key):
        """This stretch of care as it stands, read after the lock."""
        lock(c, key); r = store.worked(c, "way-out", key=key); return r[0]["body"] if r else None

    def summary_status(c, b):
        """After locking, check both the calculated clock and any receipt just recorded."""
        pid, end = b["patient"], b["end"]
        today = k.now(c).date().isoformat()
        clock = next((r["body"] for r in store.worked(c, "clock", pid, key=f"{pid}:discharge-summary:{end}")), {})
        sent = clock.get("done_at") or next((r["body"]["dated"] for r in store.find(c, "documents", pid)
                                            if r["body"].get("discharged") == end and summary_for(r["body"], end, today)), None)
        return clock, sent

    @k.change("/episodes/<key>/receipt", writes="documents")
    def summary_receipt(key):
        """A clinician can document a verified prior send without issuing another request."""
        k.fresh(); to = f"/episodes/{key}/transition"
        if g.me["role"] not in DECIDES: return k.refuse("Recording a discharge summary receipt")
        day = a_day(request.form.get("day"))
        recipient = request.form.get("recipient", "").strip()[:160]
        reference = request.form.get("reference", "").strip()[:240]
        with k.seen() as c:
            b = the_way(c, key)
            if not b or not b["after"]: return k.refuse("That stretch of care", code=404)
            clock, had = summary_status(c, b)
            if had: return k.back(f"The summary already went, on {short_day(had)}. Nothing changed.", to=to)
            if not clock or b.get("closed_by"): return k.back("No open summary for this discharge.", to=to)
            now = k.now(c)
            if not day or not b["end"] <= day.isoformat() <= now.date().isoformat():
                return k.back("The send date must be between discharge and today.", to=to, again=True)
            if not recipient or not reference:
                return k.back("Enter the recipient and the transmission reference.", to=to, again=True)
            pid, doc = b["patient"], f"{key}-SUMMARY-RECEIPT"
            store.put(c, "documents", doc, dict(doc_id=doc, patient_id=pid, kind="Discharge summary",
                dated=day.isoformat(), discharged=b["end"], author=me(), signed_at=None,
                text=f"Transmission to {recipient}. Receipt {reference}.", transmitted=True, sent_to=recipient,
                reference=reference, recorded_by=g.me["person_id"], recorded_at=now.isoformat()[:19],
                made_up=True), pid, why="Recorded previous discharge summary delivery")
            k.note(c, "changed", "Recorded a discharge summary receipt", pid, day=day.isoformat())
        return k.back("Delivery recorded. Nothing was sent.", to=to)

    @k.change("/episodes/<key>/summary", writes=["documents", "outside-request"])
    def send_summary(key):
        k.fresh(); to = f"/episodes/{key}/transition"; say = request.form.get("words", "").strip()[:4000]
        if g.me["role"] not in DECIDES: return k.refuse("Sending a summary")
        with k.seen() as c:
            b = the_way(c, key)
            if not b or not b["after"]: return k.refuse("That stretch of care", code=404)
            pid, end, names = b["patient"], b["end"], k.names(c)
            now = k.now(c); day = now.date().isoformat()
            clock, had = summary_status(c, b)
            if had: return k.back(f"The summary already went, on {short_day(had)}. Nothing was sent twice.", to=to)
            if not clock or b.get("closed_by"): return k.back("No open summary for this discharge.", to=to)
            if not say: return k.back("Write what the doctor will read.", to=to, again=True)
            old = max((r["body"] for r in store.find(c, "orders", pid) if r["body"].get("prescriber") and
                       (r["body"].get("taken") or "")[:10] <= end), key=lambda r: r["taken"], default=None)
            if not old: return k.back("No doctor is on file for this care, so there's nobody to send it to.", to=to, again=True)
            doc = f"{key}-SUMMARY"
            name = to_office(c, f"{key}-summary", pid, old["prescriber"], names, "The discharge summary", "Nothing. It's for the doctor to read", "Discharge summary", say, now, dict(rule="Summary to the doctor after discharge", due=clock.get("due"), latest_useful=clock.get("due")), question=False)
            if not name: return k.back("It already went. Nothing was sent twice.", to=to)
            store.put(c, "documents", doc, dict(doc_id=doc, patient_id=pid, kind="Discharge summary", text=say, dated=day, discharged=end, author=me(), signed_at=day, signed_time=now.isoformat()[:19], sent_to=name, made_up=True), pid, why="Sent the discharge summary"); k.note(c, "changed", "Sent the discharge summary", pid, office=name)
        return k.back(f"Signed, and written down as sent to {name}. Nothing left FAITH.", to=to)

    def watch(c, b, **body):
        """Adds to the record of the 31 days, and starts one when the chart hasn't."""
        r = next((r for r in store.find(c, "after-discharge", b["patient"]) if r["body"].get("discharged") == b["end"]), None); store.put(c, "after-discharge", r["key"] if r else f"{b['patient']}-E{b['episode']}-after", {**({} if r else dict(patient_id=b["patient"], discharged=b["end"], watch_ends=b["after"]["day31"], made_up=True)), **body}, b["patient"], why="The 31 days after")

    @k.change("/episodes/<key>/call", writes="after-discharge")
    def call_made(key):
        t = request.form; k.fresh(); to = f"/episodes/{key}/transition"; day = a_day(t.get("day"))
        with k.seen() as c:
            b = the_way(c, key)
            if not b or not b["after"]: return k.refuse("That stretch of care", code=404)
            last = min(b["after"]["day31"], k.now(c).date().isoformat())
            had = next((called for r in store.find(c, "after-discharge", b["patient"])
                        if r["body"].get("discharged") == b["end"] and (called := documented_call(r["body"], last))), None)
            if had: return k.back(f"The call is already written down, for {short_day(had)}. Nothing changed.", to=to)
            if b.get("closed_by"): return k.back("This episode is closed. Nothing changed.", to=to)
            if not day or not b["end"] <= day.isoformat() <= last: return k.back(f"The day has to fall between {short_day(b['end'])} and {short_day(last)}.", to=to, again=True)
            if not t.get("with", "").strip() or not t.get("words", "").strip(): return k.back("Say who you talked to and what they said.", to=to, again=True)
            watch(c, b, follow_up_call=day.isoformat(), call_with=t["with"].strip()[:120], call_words=t["words"].strip()[:1000], call_by=g.me["person_id"], call_at=k.now(c).isoformat()[:19]); k.note(c, "changed", "Recorded the call after discharge", b["patient"], day=day.isoformat())
        return k.back("The call is on file.", to=to)

    @k.change("/episodes/<key>/day31", writes="after-discharge")
    def day_31(key):
        t = request.form; k.fresh(); to = f"/episodes/{key}/transition"; home, stay = t.get("home"), a_day(t.get("stay"))
        with k.seen() as c:
            b = the_way(c, key); A = b and b["after"]; now = k.now(c).date().isoformat()
            if not A: return k.refuse("That stretch of care", code=404)
            if now <= A["day31"]: return k.back(f"Day 31 is {short_day(A['day31'])}. Nobody can know before it passes.", to=to)
            if any(r["body"].get("discharged") == b["end"] and r["body"].get("home_at_31_days") is not None for r in store.find(c, "after-discharge", b["patient"])): return k.back("Somebody already wrote this down. Nothing changed.", to=to)
            if home not in ("yes", "no") or not t.get("how", "").strip(): return k.back("Say yes or no, and how you know.", to=to, again=True)
            if stay and not b["end"] <= stay.isoformat() <= now: return k.back(f"The hospital day has to fall between {short_day(b['end'])} and today.", to=to, again=True)
            watch(c, b, home_at_31_days=home == "yes", home_how=t["how"].strip()[:300], home_by=g.me["person_id"], home_at=k.now(c).isoformat()[:19], **(dict(unplanned_hospital_stay=stay.isoformat()) if stay else {})); k.note(c, "changed", "Wrote down day 31", b["patient"], home=home)
        return k.back("Saved.", to=to)

    @k.change("/episodes/<key>/lesson", writes="lesson")
    def add_lesson(key):
        t = request.form; k.fresh(); to = f"/episodes/{key}/transition"; say = t.get("words", "").strip()[:400]
        with k.seen() as c:
            b = the_way(c, key)
            if not b or not b["after"]: return k.refuse("That stretch of care", code=404)
            pid = b["patient"]; l = [r["body"] for r in store.find(c, "lesson", pid) if r["body"]["episode"] == b["episode"] and r["body"]["state"] != "turned down"]
            if not say: return k.back("Write the lesson first.", to=to, again=True)
            if any(q["words"] == say for q in l): return k.back("That lesson is already here.", to=to)
            if len(l) >= LESSONS: return k.back(f"There are {LESSONS} already. Turn one down before you add another.", to=to, again=True)
            from .. import field
            names = k.names(c); m = next((m for m in field.team(c, people.record_rows(c, pid), names) if (m["id"] or "") == t.get("to", "")), None)
            if not m: return k.back("Pick who should hear it.", to=to, again=True)
            uid = "L" + uuid.uuid4().hex; store.put(c, "lesson", uid, dict(patient=pid, episode=b["episode"], words=say, goes_to=m["id"], goes_name=f"{m['name']}, {m['role']}" if m["id"] else "the patient care manager", state="waiting", by=g.me["person_id"], at=k.now(c).isoformat()[:19]), pid, why="Wrote a lesson"); k.note(c, "changed", "Wrote a lesson", pid)
        return k.back("Saved. It goes nowhere until somebody approves it.", to=to)

    @k.change("/episodes/<key>/lesson/<uid>", writes="lesson")
    def decide_lesson(key, uid):
        said = request.form.get("said"); to = f"/episodes/{key}/transition"
        with k.seen() as c:
            lock(c, uid); q = store.get(c, "lesson", uid)
            if not q or f"{q['patient']}-E{q['episode']}" != key or said not in ("approved", "turned down"): return k.refuse("That lesson", code=404)
            if q["state"] != "waiting": return k.back(f"{k.names(c).get(q['decided_by'], 'Someone')} already {'approved' if q['state'] == 'approved' else 'turned down'} it. Nothing changed.", to=to)
            at = k.now(c).isoformat()[:19]; store.put(c, "lesson", uid, dict(state=said, decided_by=g.me["person_id"], decided_at=at), q["patient"], why=f"Lesson {said}"); k.note(c, "changed", f"Lesson {said}", q["patient"])
            if said == "approved":
                from .. import field
                field.ask_someone(field.Folder(k, c, q["patient"], g.me), dict(to=q["goes_to"], words=q["words"], kind="A lesson"), at, "D" + uid)
        return k.back(f"Approved. It went to {q['goes_name']}." if said == "approved" else "Turned down. It goes nowhere.", to=to)

    @k.change("/episodes/<key>/close", writes="episode-close")
    def close_page(key):
        k.fresh(); to = f"/episodes/{key}/transition"
        with k.seen() as c:
            b = the_way(c, key)
            if not b or not b["after"]: return k.refuse("That stretch of care", code=404)
            if was := store.get(c, "episode-close", key): return k.back(f"{k.names(c).get(was['by'], 'Someone')} already closed it {when(was['at'])}.", to=to)
            if b["open"]: return k.back(f"It can't close yet. Still open: {ends(listed([lower(o['what']) for o in b['open']]))}", to=to)
            store.put(c, "episode-close", key, dict(patient=b["patient"], episode=b["episode"], by=g.me["person_id"], at=k.now(c).isoformat()[:19], words="Nothing was open"), b["patient"], why="Closed the page"); k.note(c, "changed", "Closed the page", b["patient"])
        return k.back("Closed. Its whole history stays here.", to=to)
