"""One thing that needs an end, and the people who get it there (WF05, CM06). Ruth's day 12 runs on this page: what was seen, the call to the surgeon,
the order he gives out loud, the therapist who holds the next visit, the scan, and the nurse who reads it.

FAITH gets each step ready and keeps the proof of it. follow.py writes what people do, and engine/messages.py says where it stands from the records alone, so
nobody can mark a step done here. Each of the eleven stages of a message shows its own proof, or says there isn't any (HH-596)."""
from datetime import datetime, timedelta
from urllib.parse import quote
import psycopg
from flask import g, redirect, request
from .. import follow, line, messages as m, store, words
from ..ui import desk as d
from ..ui.html import el, j
from .needs import stamp

from ..follow import ACTS
STATE = {"open": ("Open", "warn"), "waiting": ("Waiting", "cyan"), "closed": ("Closed", "mint"), "open again": ("Open again", "red")}
DUTY = {"done": ("Done", "mint"), "ready": ("Ready for you", "cyan"), "open": ("Not done", "warn"), "waiting": ("Waiting", "mute"), "tried": ("Nobody picked up", "warn"), "broken": ("A visit went ahead", "red")}
HELP = {"call": "FAITH wrote the summary", "order": "FAITH drafts, a nurse signs", "message": "FAITH drafts and carries it", "hold": "It goes on the schedule", "result": "FAITH watches the chart", "read": "A nurse decides", "look": "FAITH reads the next note"}
hour = lambda t: f"{datetime.fromisoformat(str(t)[:16]):%-I:%M %p}" if t else ""

def chain(steps):
    """The way through, left to right. Each step has its own mark, and one never lights the next."""
    ico = {"mint": "check", "warn": "clock", "red": "alert"}
    return d.wrap("route", *[x for i, (t, under, tone) in enumerate(steps) for x in ((el("span", d.icon("chevron"), cls="muted"),) if i else ()) + (d.wrap("flex", el("span", d.icon(ico.get(tone, "arrow"), 20), cls=tone), d.sub(t, under), style="gap:9px;flex-wrap:nowrap"),)])

def ladder(t):
    """The eleven stages of one message. The proof is beside the stage it belongs to, and a stage without one says so."""
    return d.wrap("ladder", *[d.wrap("rung" + (" on" if s["got"] else ""), el("span", d.icon("check" if s["got"] else "clock", 18), cls="mint" if s["got"] else "muted"), el("div", el("b", s["name"]), d.wrap("muted small", s["got"]["says"] if s["got"] else s["proves"])), el("span", stamp(s["got"]["at"]) if s["got"] else "No proof yet", cls="small muted")) for s in t["stages"]])

def routes(app, k):
    k.live.add("FLW", path="", needs=["follow-line"], only=None, find=None); k.live.made["FLW"].update(title="Followed to the end", area="Workflows", edition="desktop", role="Whoever is on the care", purpose="Everything somebody opened or asked for, who has it, and what's still missing before it's over.", rule="An item closes when the record shows it's done, and opens again when a later note says otherwise.")

    def me(c): return dict(person_id=g.me["person_id"], name=g.me["name"], role=g.me["role"], branch=g.me["branch"])
    def newest(c, ctx):
        pid = ctx.get("patientId") or g.me.get("last_patient") or ""; r = c.execute("select record_key k from worked_out where source = 'follow-line' order by (record_key like 'ITEM-%%') desc, (patient_id = %s) desc, (body->'owner'->>'person' = %s) desc nulls last, (body->>'state' = 'closed'), body->>'at' desc limit 1", (pid, g.me["person_id"])).fetchone(); return r and {"run": r["k"], "case": r["k"]}
    def found(c, key): r = c.execute("select patient_id pid, body from worked_out where source = 'follow-line' and record_key = %s", (key,)).fetchone(); return r and dict(r["body"], pid=r["pid"])
    def who(c, pid): p = store.get(c, "patients", pid) or {}; return f"{p.get('first', '')} {p.get('last', '')}".strip() or pid
    def staff(c, pid, first=()):
        """People to send it to: whoever's on this patient's care, then the managers over them."""
        r = c.execute("select person_id id, name, role, v.last from person left join (select body->>'staff_id' s, max(body->>'date') last from record where source = 'visits' and patient_id = %s and (body->>'status' = 'done' or body->>'date' >= (select now_at::date::text from agency_clock)) group by 1) v on v.s = person_id where kind = 'person' and active and person_id <> %s and (v.last is not null or role in ('Director of nursing') or role in ('Patient care manager', 'Branch manager') and branch = (select branch from record where source = 'patients' and record_key = %s)) order by (role = any(%s)) desc, v.last desc nulls last, name", (pid, g.me["person_id"], pid, list(first))).fetchall()
        return [(x["id"], f"{x['name']}, {x['role']}") for x in r]
    def step(*writes):
        """What every step here does the same way: the person's own eyes, and a refusal said in words."""
        def keep(f):
            def go(run, **v):
                try:
                    with k.seen() as c: said = f(c, me(c), run, **v); k.note(c, "changed", f.__doc__ or f.__name__, None, item=run)
                except line.Not as e: return k.back(str(e), again=True)
                except psycopg.errors.InsufficientPrivilege: return k.refuse("An item for a patient who isn't yours")
                return said if not isinstance(said, str) else k.back(said)
            go.__name__ = f.__name__; go.__module__ = f.__module__; return k.change(f"/workflows/runs/<run>/{f.__name__.rstrip('_').replace('_', '-')}", writes=list(writes))(go)
        return keep

    @k.screen("FLW", path="/workflows/runs")
    def followed():
        k.fresh(); a = request.args; show = a.get("show", "open")
        with k.seen() as c:
            now = k.now(c); l = [dict(r["body"], pid=r["body"]["patient"]) for r in store.worked(c, "follow-line")]; found_ = [dict(r["body"], key=r["key"]) for r in store.worked(c, "trouble")] if k.may("trouble") else []; k.note(c, "read", "Followed to the end", None, open=len(l))
            mine = [b for b in l if b["owner"].get("person") == g.me["person_id"]]; sets = {"open": [b for b in l if b["state"] != "closed"], "mine": [b for b in mine if b["state"] != "closed"], "late": [b for b in l if b["late"]], "closed": [b for b in l if b["state"] == "closed"]}; rows = sorted(sets.get(show, sets["open"]), key=lambda b: (not b["late"], b["due"] or "9", b["item"]))
            heads = {r["patient_id"]: r["n"] for r in c.execute("select patient_id, (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients' and patient_id = any(%s)", (list({b["pid"] for b in rows} | {x["patient"] for x in found_}),))}; N = k.names(c)
        page = max(int(a.get("p", "1") or 1) if a.get("p", "1").isdigit() else 1, 1); part = rows[(page - 1) * 25:page * 25]
        t = d.table(["Patient", "What it is", "Who has it", "Due", "State"], [d.R(d.sub(heads.get(b["pid"], b["pid"]), b["by"] and f"From {b['by']}"), d.sub(b["name"], (b["words"] or "")[:90]), d.sub(b["owner"].get("name") or "Nobody yet", b["owner"].get("seat")), d.u(stamp(b["due"]) if b["due"] else "No time set", "red" if b["late"] else ""), d.tag(*STATE[b["state"]]), href=f"/workflows/runs/{quote(b['item'])}") for b in part], empty="Nothing here right now.", stacks=True)
        turn = d.wrap("pad", d.flex(d.btn("Earlier", f"?show={show}&p={page - 1}") if page > 1 else "", d.txt(f"{(page - 1) * 25 + 1} to {(page - 1) * 25 + len(part)} of {len(rows)}"), d.btn("More", f"?show={show}&p={page + 1}") if page * 25 < len(rows) else "")) if len(rows) > 25 else ""
        new = d.flush("Written at a visit, with nobody told yet", d.table(["Patient", "What they wrote", "Who", ""], [[d.sub(heads.get(x["patient"], x["patient"]), stamp(x["at"])), f"“{x['words']}”", N.get(x["staff"], "Someone"), d.do("Open an item", "/workflows/runs/start", patient=x["patient"], visit=x["visit"], kind=x["kind"], words=x["words"]) if k.may_write("promise") and g.me["role"] in ACTS else ""] for x in found_], stacks=True), d.tag(str(len(found_)), "warn")) if found_ else ""
        pick = d.wrap("flex", *[d.btn(f"{t_} {len(sets[s])}", f"?show={s}", "primary" if s == show else "") for s, t_ in (("open", "Open"), ("mine", "Mine"), ("late", "Late"), ("closed", "Closed"))])
        return k.desk("FLW", d.wrap("fh-pile", new, pick, d.flush("What's being followed", j(t, turn), f"{len(rows)}")), actions=[d.btn("Something needs following", open="new", tone="primary")] if k.may_write("promise") and g.me["role"] in ACTS and k.may("patients") else [], dialogs=[new_item()] if k.may_write("promise") else [])

    def new_item(pid="", visit=""):
        kinds = [(r["kind"], r["name"]) for r in follow.recipes().values()]
        return d.dialog("new", "What needs following?", d.form("/workflows/runs/start", d.say("patient", "Patient number", value=pid, need=True, hint="Like MU-0001") if not pid else "", d.say("words", "What did you see? Your own words", rows=3, need=True, hint="Say where it is and what's different from last time."), d.say("kind", "What kind of trouble", options=[("", "Let FAITH read it from the words"), *kinds]), save="Open the item", **({"patient": pid, "visit": visit} if pid else {})))

    @k.change("/workflows/runs/start", writes="promise")
    def open_an_item():
        """Opens one item from what somebody saw. The same trouble at the same visit never opens a second one."""
        f = request.form; pid = f.get("patient", "").strip().upper()
        if g.me["role"] not in ACTS: return k.refuse("Open an item", pid)
        try:
            with k.seen() as c:
                if not store.get(c, "patients", pid): return k.back("There's no patient with that number, or they aren't yours.", box="patient")
                v = f.get("visit") or next((r["key"] for r in store.find(c, "visits", pid) if r["body"].get("staff_id") == g.me["person_id"] and r["body"].get("date") == f"{k.now(c):%Y-%m-%d}"), None); key, new = follow.start(c, me(c), pid, v, f.get("words", ""), f.get("kind") or None); k.note(c, "changed", "Opened an item", pid, item=key)
        except line.Not as e: return k.back(str(e), again=True)
        except psycopg.errors.InsufficientPrivilege: return k.refuse("An item for a patient who isn't yours", pid)
        return k.back("It's open, and it stays with you until the record shows it's over." if new else "This one was already open. Here it is.", to=f"/workflows/runs/{quote(key)}")

    # ---- WF05

    @k.screen("WF05", needs=["follow-line"], path="/workflows/runs/<run>", find=newest)
    def running(run):
        k.fresh(); my = g.me["person_id"]
        with k.seen() as c:
            b = found(c, run)
            if not b: return k.refuse("An item", None, 404)
            pid = b["pid"]; now = k.now(c); name = who(c, pid); got = [t for t in b["threads"] if t["to"].get("person") == my]
            fresh = [t["key"] for t in got if not t["stages"][3]["got"]]
            for key in fresh: follow.opened(c, me(c), key)
            open_ = b["state"] != "closed"; role = g.me["role"]; owner = b["owner"].get("person") == my; may = open_ and b["duties"] and k.may_write("promise") and role in ACTS; sheet = follow.summary(c, run) if b["duties"] and k.may("orders") else None; doctors = [(r["key"], r["body"].get("name") or r["key"]) for r in store.find(c, "practitioners")] if sheet else []
            tests = follow.results(c, run) if b["duties"] and k.may("lab-and-imaging") else []; therapy = staff(c, pid, ("PT", "PTA", "OT", "COTA", "ST")) if may else []; people_ = staff(c, pid, ("RN", "LPN")) if may else []; words_ = follow.draft(c, run) if may and k.may("orders") else ""; log = [r["body"] for r in store.find(c, "communication-event", pid) if (r["body"]["thread"] or "").startswith((run, f"MSG-{run}"))]; k.note(c, "read", "An item being followed", pid, item=run)
        if fresh: k.fresh(); b = again(run)
        todo = {x["kind"]: x for x in b["duties"]}; st = lambda kind: (todo.get(kind) or {}).get("state"); got = [t for t in b["threads"] if t["to"].get("person") == my]; ends = b["ending"]; at = lambda x: stamp(x["at"]) if x else None
        if b["duties"]: way = [("Seen", stamp(b["at"]), "mint"), ("Doctor", at(todo["call"]["proof"]) or "Not called yet", "mint" if st("call") == "done" else "warn"), ("Therapy" if "hold" in todo else "Order", at((todo.get("hold") or todo["order"])["proof"]) or "Not held yet" if "hold" in todo else at(todo["order"]["proof"]) or "None yet", "mint" if st("hold" if "hold" in todo else "order") == "done" else "warn"), ("Result", at(todo["result"]["proof"]) or "Not in the chart", "mint" if st("result") == "done" else "cyan"), ("Closed", at(ends["resolved"]) or "Not yet", "mint" if ends["resolved"] else "cyan")]
        else: way = [("Asked", stamp(b["at"]), "mint"), ("Has a person", b["owner"].get("name") or "Nobody yet", "mint" if b["owner"].get("name") else "warn"), ("Done", at(ends["done"]) or "Nothing shows it", "mint" if ends["done"] else "cyan"), ("Over", at(ends["resolved"]) or "Not yet", "mint" if ends["resolved"] else "cyan")]
        nxt = next((x for x in b["duties"] if x["state"] in ("open", "ready", "tried") and x["kind"] in ("call", "order", "message", "read")), None) if may else None; label = {"call": "Call the doctor", "order": "Write the order", "message": "Tell therapy", "read": "Read the result"}
        row = lambda x: [el("b", x["name"]), x["who"] or "Nobody yet", d.sub(HELP.get(x["kind"], ""), x["proof"]["says"] if x["proof"] else ""), d.tag(*DUTY[x["state"]])]
        duties = d.flush("What has to happen", d.table(["Duty", "Who", "How it gets done", "State"], [row(x) for x in b["duties"]] or [[el("b", s["name"]), b["owner"].get("name") or b["owner"].get("seat") or "Nobody yet", s["got"]["says"] if s["got"] else "Nothing in the record shows it yet", d.tag("Shown", "mint") if s["got"] else d.tag("Not yet", "mute")] for s in b["stages"]], stacks=True), d.tag("Therapy is on hold", "warn") if st("hold") == "done" and not ends["resolved"] else d.tag(*STATE[b["state"]]))
        has = b["owner"].get("name") or f"The {b['owner'].get('seat') or 'office'}"; ask = b["asked_of"]; late = ask and ask.get("by") and f"{now:%Y-%m-%dT%H:%M}" > ask["by"]
        oblige = d.note("It's over", f"{ends['resolved']['says']}. " + (f"The next visit agreed: {ends['holding']['says']}" if ends["holding"] else "FAITH reads the next visit's note to see that it held."), "mint") if not open_ else d.note(f"It opened again", f"A later note says {b['news']['says']}, from {b['news']['by']}." if b["news"] else "The same trouble was written down again.", "red") if b["state"] == "open again" else d.note(f"{has} still has it", (f"{ask['to']} was asked at {hour(ask['at'])} and " + (f"didn't answer by {hour(ask['by'])}. {ask['backup']['name']} can take it now." if late and ask.get("backup") else "hasn't answered yet.") + " Asking doesn't move it." if ask else f"It closes when: {words.low(b['closes'] or 'the record shows it')}." + (f" It's due {stamp(b['due'])}." if b["due"] else "")), "red" if b["late"] else "warn")
        mine_ = j(*[to_me(t, open_, now) for t in got]); trail_ = j(*[d.panel(f"The message to {t['to'].get('name') or 'the team'}", d.stack(d.wrap("inbox", t["words"]), ladder(t), *[d.note({"never arrived": "It never arrived", "out of date": "It's out of date", "two versions": "Two versions of it are out", "undone by news": "News undid it", "open again": "It opened again"}[r["stage"]], f"{stamp(r['at'])}. {r['why'] or ''}", "red") for r in t["roads"]]), f"{sum(bool(s['got']) for s in t['stages'])} of {len(t['stages'])} proved") for t in b["threads"]])
        told = bool(ask) and (ask["to_person"] == my and not late or late and (ask.get("backup") or {}).get("person") == my)
        side = d.panel("Hand it to somebody", d.stack(d.note(f"{ask['was'].get('name') or has} asked you to take this", ask["why"], "cyan"), d.flex(d.do("I have it", f"/workflows/runs/{run}/take", "primary"), d.btn("I can't", open="no"))), d.tag("Asked you", "warn")) if told else d.panel("Hand it to somebody", d.stack(
            d.form(f"/workflows/runs/{run}/hand", d.say("to", "Who gets it", options=people_, need=True), d.say("by", "Answer by", "datetime-local", f"{now + timedelta(hours=1):%Y-%m-%dT%H:%M}", need=True), d.say("backup", "If they don't answer", options=[("", "Nobody named"), *people_]), d.say("why", "Why it's moving, and what's still open", rows=2, need=True), save="Ask them to take it") if may and people_ else d.txt("It's over, so there's nothing to hand on." if not open_ else "Only people on this patient's care can move it."),
            d.rows([("Has it now", has), ("Times it moved", str(sum(bool(x.get("taken_at")) for x in b["moved"]))), ("Asked", d.tag(f"{ask['to']}, no answer" if late else ask["to"], "red" if late else "warn") if ask else "Nobody")])), d.tag("Waiting", "warn") if ask and not late else d.tag("No answer", "red") if late else "")
        call = d.dialog("call", f"Call {sheet['doctor_name']}", d.stack(d.txt("Read this out. FAITH took it from the record, and each line says where it's from."), d.rows([(d.sub(x["name"], x["source"]), x["says"]) for x in sheet["lines"]]), d.note("Then ask", sheet["ask"]), d.form(f"/workflows/runs/{run}/call", d.say("who", "Who picked up", value=sheet["doctor_name"], need=True, maxlength=80), d.say("minutes", "How many minutes", "number", "", min=0, max=240, hint="FAITH keeps who, when and how long. It never records a call, and there's nowhere to write down what was said."), save="They picked up", picked="yes"), d.do("Nobody picked up", f"/workflows/runs/{run}/call", who=sheet["doctor_name"]))) if may and sheet else ""
        order = d.dialog("order", "Write the order down", d.form(f"/workflows/runs/{run}/order", d.txt("The doctor says it, you write it, and you read it back. Signing here says you took the order. The doctor signs it separately."), d.say("doctor", "Whose order", options=doctors, value=sheet["doctor"], need=True), d.say("text", "The order, in the doctor's words", rows=3, need=True), d.say("read_back", "I read it back and they said it's right", "checkbox"), save="Sign for the order")) if may and sheet and k.may_write("orders") else ""
        tell = d.dialog("message", "Tell therapy to wait", d.form(f"/workflows/runs/{run}/message", d.say("to", "Who it goes to", options=therapy, need=True), d.say("words", "The message", value=words_, rows=5, need=True, hint="It stays inside FAITH, for people on this patient's care."), save="Send it")) if may and "hold" in todo else ""
        read = d.dialog("read", "Read the result", d.form(f"/workflows/runs/{run}/read", d.say("result", "Which one", options=[(x["key"], f"{x['test']}: {x['result']}, {stamp(x['in_chart_at'])}") for x in tests], need=True), d.say("words", "What it says, and what happens now", rows=3, need=True), d.say("go_on", "Therapy can go on", "checkbox") if "hold" in todo else "", d.say("look_on", "When somebody should look again", "date", f"{now + timedelta(days=7):%Y-%m-%d}", need=True, hint="FAITH reads that visit's note to see if it held."), save="I read it")) if may and tests else ""
        off = None if tests else "Nothing is in the chart yet"; ways = dict(call=call, order=order, message=tell, read=read)
        other = [d.btn(label[x["kind"]], open=x["kind"], off=off if x["kind"] == "read" else None) for x in b["duties"] if x["kind"] in label and x is not nxt and x["state"] != "done" and may and ways[x["kind"]]] + ([d.btn("Another message", open="message")] if may and tell and st("message") == "done" else [])
        plan = d.dialog("plan", "How this one is followed", d.stack(d.rows([("Why it's open", b["gap"] or b["what"]), ("What closes it", b["closes"] or "The record shows it"), ("What FAITH reads", b["reads"] or "The record it belongs in"), ("Due", stamp(b["due"]) if b["due"] else "No time set")]), d.txt("The words that open one, and what closes it, are first drafts. A qualified person hasn't approved them yet.")))
        past = d.dialog("log", "Everything that happened", d.table(["When", "What", "Who", "Proof"], [[stamp(e["happened_at"]), e["stage"].capitalize(), e["from_whom"], says(e["proof"])] for e in sorted(log, key=lambda e: e["happened_at"])], empty="Nothing yet.")); no_ = d.dialog("no", "Why can't you take it?", d.form(f"/workflows/runs/{run}/turn-down", d.say("why", "Say why", rows=2, need=True), save="Send it back")) if told else ""
        top = d.panel(f"{b['name']} · {name}", d.stack(chain(way), d.txt(f"“{b['words']}”" if b["words"] else "", "")), f"Opened {stamp(b['at'])}")
        return k.desk("WF05", d.wrap("fh-pile", top, mine_, d.cols(1.78, 1, d.wrap("fh-pile", duties, d.flex(*other) if other else "", d.panel("Who answers for it", oblige), trail_), side)), title="Following one thing" if not b["duties"] else b["name"], ctx=dict(patientId=pid, run=run, case=run),
            actions=[d.btn("How it's followed", open="plan"), d.btn("What happened", open="log"), d.btn("Talk it over", k.url("CM06", case=run)) if k.may_open("CM06") else "", d.btn(label[nxt["kind"]], open=nxt["kind"], tone="primary") if nxt and ways[nxt["kind"]] else ""], dialogs=[call, order, tell, read, plan, past, no_])

    def again(run):
        with k.seen() as c: return found(c, run)
    def says(p): return p.get("says") or (f"“{p['words']}”" if p.get("words") else p.get("why") or (f"Receipt {p['receipt']}" if p.get("receipt") else "")) if isinstance(p, dict) else str(p or "")

    def to_me(t, open_, now):
        """A message that came to the person looking. Reading it back, saying what they'll do and holding the visit are three separate things."""
        s = {x["stage"]: x["got"] for x in t["stages"]}; key = t["key"]; u = lambda x: f"/workflows/runs/{key}/{x}"
        if not s["understood"]: step_ = d.form(u("say-back"), d.say("words", "Say it back in your own words", rows=2, need=True), save="That's how I read it")
        elif not s["accepted"]: step_ = d.form(u("accept"), d.say("words", "What you'll do", rows=2, need=True), d.say("by", "By when", "datetime-local", f"{now + timedelta(hours=1):%Y-%m-%dT%H:%M}", need=True), save="I'll do it")
        elif t["hold"] and not s["done"]: step_ = d.form(u("hold"), d.say("words", "Why, for whoever plans the next visit", rows=2, value="Waiting on the test"), save="Hold the next visit") if any(g.me["role"] in r for r in follow.THERAPY.values()) else d.txt("A therapist puts the hold on the schedule.")
        else: step_ = d.note("Nothing else is waiting on you", s["done"]["says"] if s["done"] else "You said you have it.", "mint")
        return d.panel(f"{(t['frm'] or 'Somebody').split(',')[0]} {'asked you to hold therapy' if t['hold'] else 'wrote to you'}", d.stack(d.wrap("inbox", t["words"]), step_ if open_ or not s["understood"] else d.txt("It's over."), d.flex(d.do("Got it", u("got-it"))) if not s["acknowledged"] else ""), d.tag("For you", "cyan"))

    # ---- What people do

    @step("communication-event")
    def call(c, me, run):
        "Called a doctor"
        f = request.form; n = f.get("minutes", ""); up = f.get("picked") == "yes"; follow.called(c, me, run, " ".join(f.get("who", "").split())[:80] or "The doctor", up, int(n) if n.isdigit() and int(n) <= 240 else None, " ".join(f.get("who", "").split())[:80]); return "The call is on the record: who, when and how long." if up else "Written down. Try again, or call the office's other line."
    @step("orders", "communication-event")
    def order(c, me, run):
        "Took an order by phone"
        f = request.form
        if not store.get(c, "practitioners", f.get("doctor", "")): raise line.Not("Pick whose order it is.")
        follow.ordered(c, me, run, f.get("text", "")[:1000], f["doctor"], f.get("read_back") == "yes"); return "The order is in the chart with your name on it. The doctor's signature is the next thing it needs."
    @k.change("/workflows/runs/<run>/message", writes=["message", "communication-event"])
    def send_a_message(run):
        """Written down first, then handed to the company, so a message can't go out without a record of it."""
        try:
            with k.seen() as c: b = follow.item(c, run); hold = not any(t["kind"] == "message" and t.get("hold") for t in b.get("tied_to") or []); key = follow.tell(c, me(c), run, request.form.get("to", ""), request.form.get("words", "")[:1000], hold); k.note(c, "changed", "Told somebody on the care", b["problem"]["patient"], item=run)
        except line.Not as e: return k.back(str(e), again=True)
        except psycopg.errors.InsufficientPrivilege: return k.refuse("A message about a patient who isn't yours")
        return k.back(follow.push(k.s, key, g.me["signed_in"]) or "Sent. What they do with it shows below, one stage at a time.")
    @step("communication-event")
    def read(c, me, run):
        "Read a result"
        f = request.form; follow.read_result(c, me, run, f.get("result", ""), f.get("words", "")[:1000], f.get("go_on") == "yes", f.get("look_on")); return "Closed. FAITH reads the next visit's note to see that it held." + (" Therapy is off hold." if f.get("go_on") == "yes" else "")
    @step("promise")
    def hand(c, me, run):
        "Asked somebody to take an item"
        f = request.form; p = follow.hand_over(c, me, run, f.get("to", ""), f.get("why", "")[:500], f.get("by"), f.get("backup")); return f"{p['name']} has been asked. It's still with whoever had it until they say yes."
    @step("promise")
    def take(c, me, run): "Took an item"; follow.take(c, me, run); return "It's yours now, with everything that was said about it."
    @step("promise")
    def turn_down(c, me, run): "Turned an item down"; follow.turn_down(c, me, run, request.form.get("why", "")[:300]); return "Sent back. It never left whoever had it."
    @step("communication-event")
    def say_back(c, me, run): "Said a message back"; follow.said_back(c, me, run, request.form.get("words", "")[:500]); return "Saved, in your words."
    @step("communication-event")
    def got_it(c, me, run): "Tapped that they have it"; follow.tapped(c, me, run); return "They can see you tapped it. It doesn't say you'll do it."
    @step("communication-event")
    def accept(c, me, run): "Said what they'll do"; follow.accepted(c, me, run, request.form.get("words", "")[:500], request.form.get("by")); return "Saved. Now it's yours to do."
    @step("visit-hold")
    def hold(c, me, run): "Held therapy"; follow.hold(c, me, run, request.form.get("words", "")); return "The next visits are on hold, and the schedule says so."

    # ---- CM06. The same item, with the people talking about it

    @k.screen("CM06", needs=["follow-line", "message"], path="/communications/teams/<case>", find=newest)
    def team(case):
        k.fresh(); my = g.me["person_id"]
        with k.seen() as c:
            b = found(c, case)
            if not b: return k.refuse("An item", None, 404)
            pid = b["pid"]; now = k.now(c); name = who(c, pid); say = sorted((dict(r["body"], key=r["key"]) for r in store.find(c, "message", pid) if (r["body"].get("about") or {}).get("item") == case), key=lambda x: (x["made_at"], x["key"])); k.note(c, "read", "A team conversation", pid, item=case); partners = [r["body"] for r in store.find(c, "outside-request", pid)] if k.may("outside-request") else []; helper = line.standing(c, pid, now)["helper"] if k.may("line-now") else None
        people_ = {x["about"].get("sent_by_name", "").split(",")[0]: x["about"].get("sent_by_name", "") for x in say} | {x["to"]["name"]: f"{x['to']['name']}, {x['to'].get('seat')}" for x in say if x["to"].get("name")} | ({b["owner"]["name"]: f"{b['owner']['name']}, {b['owner'].get('seat')}"} if b["owner"].get("name") else {}); people_ = {n: t for n, t in people_.items() if n}
        bubble = lambda x: d.wrap("said" + (" own" if x["about"].get("sent_by") == my else ""), el("span", x["words"]), d.wrap("small muted", f"{x['about'].get('sent_by_name', '').split(',')[0]} · {stamp(x['made_at'])}" + (f" · to {x['to']['name']}" if x["to"].get("name") else "")))
        t = next((t for t in reversed(b["threads"])), None); may = k.may_write("message") and g.me["role"] in ACTS
        write = d.wrap("well", d.form(f"/communications/teams/{case}/note", d.say("words", "A note for the team", rows=3, need=True, hint="Only people on this patient's care can read it. It never goes to the patient, the family or a doctor's office."), save="Add the note")) if may else d.txt("Your job can read this and not add to it.")
        main = d.panel(f"{name} · {words.low(b['name'])}", d.stack(d.between(d.tag("Only the care team", "violet"), d.txt(f"{len(people_)} {'person' if len(people_) == 1 else 'people'} · {len(b['duties']) or 1} thing{'s' if len(b['duties']) > 1 else ''} to do")), *([bubble(x) for x in say] or [d.txt("Nobody has written anything here yet.")]), write), f"Opened {stamp(b['at'])}")
        doc = any(x["kind"] == "call" and x["proof"] for x in b["duties"]); aud = d.panel("Who hears what", d.stack(d.row("Care team", d.tag(f"{len(people_)} here", "mint")), d.row("Doctor", "By phone, and by a signed order" if b["duties"] else f"{len(partners)} separate request{'s' if len(partners) != 1 else ''}"), d.row("Patient" + (f" and {helper['name']}" if helper else ""), "A separate conversation"), d.note("Each one hears its own part", "What's written here stays with the team. A text to the patient goes through its own check of what a text may say.", "warn")))
        ev = d.panel("What's proved", d.rows([(s["name"], stamp(s["got"]["at"]) if s["got"] else d.tag("No proof", "mute")) for s in t["stages"]]) if t else d.rows([(s["name"], stamp(s["got"]["at"]) if s["got"] else d.tag("No proof", "mute")) for s in b["stages"]]), t and f"To {t['to'].get('name')}")
        folk = d.dialog("people", "Who's in this", d.rows([(n, t_.split(", ")[1] if ", " in t_ else "") for n, t_ in people_.items()]) if people_ else d.txt("Nobody yet.")); when = d.dialog("time", "In order", d.table(["When", "What"], [[stamp(x["made_at"]), f"{x['about'].get('sent_by_name', '').split(',')[0]} wrote to {x['to'].get('name') or 'the team'}"] for x in say] + [[stamp(x["proof"]["at"]), x["name"]] for x in b["duties"] if x["proof"]], empty="Nothing yet."))
        return k.desk("CM06", d.cols(1.52, 1, main, d.wrap("fh-pile", aud, ev)), ctx=dict(patientId=pid, run=case), actions=[d.btn("Participants", open="people"), d.btn("Timeline", open="time"), d.btn("Check handoff", f"/workflows/runs/{case}", "primary")], dialogs=[folk, when])

    @k.change("/communications/teams/<case>/note", writes="message")
    def write_to_the_team(case):
        t = " ".join(request.form.get("words", "").split())[:1000]; k.fresh()
        if not t: return k.back("The note is empty.", box="words")
        with k.seen() as c:
            b = found(c, case); now = k.now(c).isoformat()[:19]
            if not b: return k.refuse("An item", None, 404)
            key = store.new_key("message", b["pid"])
            try:
                with c.transaction(): store.put(c, "message", key, dict(message_id=key, about=dict(kind="Team note", item=case, patient=b["pid"], sent_by=g.me["person_id"], sent_by_name=f"{g.me['name']}, {g.me['role']}"), to=dict(seat="The care team", person=None, name=None), why_them="On this patient's care", why_now="It's about something still being followed", words=t, where="Inbox", made_at=now, was_it_needed="not known yet"), b["pid"], why="Wrote to the team")
            except psycopg.errors.InsufficientPrivilege: return k.refuse("A note about a patient who isn't yours", b["pid"])
            k.note(c, "changed", "Wrote to the team", b["pid"], item=case)
        return k.back("Added. The people on this patient's care can read it.")
