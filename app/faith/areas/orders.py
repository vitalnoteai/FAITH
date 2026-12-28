"""Orders, signatures, questions to a doctor, medicines that don't agree and a duty that changes hands (CL06, CL07, CL12, OSO).

OSO isn't in the design (DSG-14). It's every unsigned order by office and doctor, and the questions for doctors under it. An office gets one
reminder that names every order it owes, and a doctor gets one message with every question about one patient. Only an urgent one goes alone.
Nothing here signs an order, picks a medicine or leaves FAITH. What a person types in is what the office said."""
import re, uuid, zlib
from datetime import date, datetime
from urllib.parse import urlencode
import psycopg
from flask import g, redirect, request
from .. import access, medicines as meds, people, store, words
from ..question import WAY
from ..rules.library import NoRule, read
from ..ui import care as v, desk as d
from ..ui.html import el, j
from .needs import many, stamp
from .patients import CLOCK, DECIDES, chart_page

REMINDERS = ("order-reminder-1", "order-reminder-2")
STAND_IN = "Nothing leaves FAITH. These offices are made up, so it writes the message down as sent and a person types in what comes back."
def bare(name): return (name or "Nobody named").replace(" (made up)", "")
def plain(t): return re.sub(r"\d{4}-\d\d-\d\d", lambda m: words.nice_day(m[0]), t or "")
def same(*x): return str(zlib.crc32(repr(x).encode()))          # what the person was looking at when they pressed. If it isn't the same any more, nothing is saved
def me_(): return f"{g.me['name']}, {g.me['role']}"
def on_day(t): return date.fromisoformat(str(t)[:10])

class Doctors:
    """Every doctor and the office they sign at."""
    def __init__(self, c): self.docs, self.offs = ({r["key"]: r["body"] for r in store.find(c, s)} for s in ("practitioners", "referral-offices"))
    def name(self, i): x = self.docs.get(i); return ", ".join(t for t in (x["name"], x.get("title")) if t) if x else "The doctor"
    def office(self, i): return (self.docs.get(i) or {}).get("office_id")
    def place(self, office): return bare((self.offs.get(office) or {}).get("name"))
    def way(self, i=None, office=None): return (self.docs.get(i) or {}).get("signs_through") or (self.offs.get(office or self.office(i)) or {}).get("route") or "Phone"
    def to(self, i=None, office=None): office = office or self.office(i); return dict(office=office, office_name=(self.offs.get(office) or {}).get("name"), person=i, person_name=i and (self.docs.get(i) or {}).get("name"))

def outside(c, what, to, way, text, about, owed, now, pid=None, branch=None, clock=None, says=(), question=False):
    """One message to an office, written down as sent. A signature or a reminder keeps its time in ways_tried. sent_at is for questions, because an office gets one of those at a time about one patient."""
    at = now.isoformat()[:19]
    return store.put(c, "outside-request", None, dict(what=what, asked_of=to, ways_tried=[dict(way=way, to=to["office_name"], at=at, proof="A stand-in. Nothing left FAITH")], who_got_it="Not known yet", still_owed=owed, our_owner=dict(id=g.me["person_id"], name=g.me["name"], seat=g.me["role"]), clock=clock or dict(rule="No rule on file sets a date", due=None, latest_useful=None),
        next_try=dict(at=(clock or {}).get("next"), way=way), waiting_costs=dict(patient="Care goes on as ordered until they answer", rules="It stays open", money="Not shown here"), which_system_owns_it="FAITH", patient=pid, about=about, says=list(says), words=text, **(dict(sent_at=at) if question else {})), pid, branch, why=f"Sent an office a message: {about}"[:200])

class Owed:
    """Every order nobody has signed that this person may see, by office and doctor, oldest first."""
    def __init__(self, c, now, office=None):
        self.who = Doctors(c); self.rules = read(c); self.today = now.date(); got = c.execute("select record_key key, patient_id pid, branch, body from record where source = 'orders' and body->>'signed' is null").fetchall()
        got = [r for r in got if not office or self.who.office(r["body"].get("prescriber")) == office]; heads = people.names_of(c, [r["pid"] for r in got]); clocks = {r["record_key"]: r["body"] for r in c.execute("select record_key, body from worked_out where source = 'clock' and body->>'limit' in ('order-sent', 'order-late') and body->>'done_at' is null")}
        self.rows = sorted((self.row(r, heads, clocks) for r in got), key=lambda r: (r["taken"], r["key"])); self.offices = []
        for r in self.rows:
            o = next((o for o in self.offices if o["id"] == r["office"]), None)
            if not o: o = dict(id=r["office"], name=self.who.place(r["office"]), rows=[]); self.offices.append(o)
            o["rows"].append(r)
        for o in self.offices:
            o["owed"] = [r for r in o["rows"] if r["sent"]]; past = [x for r in o["owed"] for x in r["reminded"]]; o["last"] = max(past, key=lambda x: x["at"], default=None); o["next"] = min((r["next"] for r in o["owed"] if r["next"]), default=None); o["today"] = o["last"] if o["last"] and on_day(o["last"]["at"]) == self.today else None
    def due(self, limit, start):
        try: return self.rules.due(limit, start).date()
        except NoRule: return None
    def row(self, r, heads, clocks):
        b = r["body"]; sent = b.get("sent"); past = b.get("reminded") or []
        nxt = next((t for t in (self.due(l, sent) for l in REMINDERS) if t and not any(on_day(x["at"]) >= t for x in past)), None) if sent else None          # the first of the two reminders nobody has sent
        return dict(key=r["key"], pid=r["pid"], branch=r["branch"], who=heads.get(r["pid"], r["pid"]), kind=b.get("kind") or "Order", taken=b["taken"], sent=sent, age=(self.today - on_day(b["taken"])).days, doctor=b.get("prescriber"), office=self.who.office(b.get("prescriber")), reminded=past, next=nxt, clock=clocks.get(f"{r['pid']}:{'order-signed' if sent else 'order-sent'}:{r['key']}") or {}, body=b)
    def of(self, office): return next((o for o in self.offices if o["id"] == office), None)
    def letter(self, o):
        """What one reminder says. It names every order the office still owes, and nothing about what any of them is for."""
        n = len(o["owed"]); lines = [l for doc in dict.fromkeys(r["doctor"] for r in o["owed"]) for l in (f"For {self.who.name(doc)}:", *(f"{r['who']}. {r['kind']}, taken {stamp(r['taken'])}, sent {stamp(r['sent'])}" for r in o["owed"] if r["doctor"] == doc), "")]
        return "\n".join([f"To {o['name']},", "", f"We're still waiting on a signature for {many(n, 'order')}.", "", *lines, f"Please sign {'it' if n == 1 else 'them'} and send {'it' if n == 1 else 'them'} back. If someone else has to sign, tell us who.", "", me_()])

def runs_the_desk(role): return all(access.WRITES.get(role, {}).get(s, "mine") != "mine" for s in ("orders", "outside-request"))          # a reminder covers a whole office, so it's sent by somebody who works for more than their own patients

def state_tag(r):
    """Where an unsigned order stands, from its own clock."""
    s = r["clock"].get("state"); return d.tag("Not sent, late" if s == "overdue" else "Not sent yet", "red" if s == "overdue" else "violet") if not r["sent"] else d.tag(f"{many(r['age'], 'day')}{', late' if s == 'overdue' else ''}", CLOCK.get(s, ("cyan",))[0])

def trail(*steps):
    """Steps across, each with its own tone and what's known about it. One step never lights another."""
    return d.wrap("steps-across", *(d.wrap("", d.wrap("small " + ("muted" if tone == "line" else tone), t), d.wrap("small muted", under), style=f"flex:1;border-top:4px solid var(--{tone});padding-top:9px") for t, under, tone in steps), style="display:flex;gap:5px")

# ---- Questions to a doctor (HH-689)

def questions(c, pid=None): return [dict(r["body"], key=r["key"]) for r in store.find(c, "doctor-question", pid)]
def waiting(q): return not q.get("sent_at") and not q.get("answered_at")
def out(q): return q.get("sent_at") and not q.get("answered_at")
def by_doctor(qs):
    """[((patient, doctor), questions)], the way they go out: one message for each."""
    got = {}
    for q in sorted(qs, key=lambda q: q["at"]): got.setdefault((q["patient"], q["prescriber"]), []).append(q)
    return list(got.items())
def doctors_of(c, pid):
    """The doctors this patient's own records name, the newest order first."""
    got = [r["body"].get("prescriber") for r in sorted(store.find(c, "orders", pid), key=lambda r: r["body"].get("taken") or "", reverse=True)] + [r["body"].get(f) for r in store.find(c, "referrals", pid) for f in ("following_practitioner", "ordering_practitioner")]; return list(dict.fromkeys(x for x in got if x))

def routes(app, k):
    # ---- OSO. Every unsigned order at once

    k.live.add("OSO", path="", needs=["orders"], only=None, find=None); k.live.made["OSO"].update(title="Waiting on signatures", area="Clinical", edition="desk", role="Orders clerk", purpose="See every order nobody has signed, by office and doctor, and what doctors have been asked.", rule="One reminder to an office names every order it still owes. A question that can't wait goes by itself.")
    @k.screen("OSO", path="/orders/unsigned")
    def unsigned_orders():
        a = request.args; k.fresh()
        with k.seen() as c:
            now = k.now(c); o = Owed(c, now); qs = questions(c); heads = people.names_of(c, [q["patient"] for q in qs]); late = [r for r in o.rows if r["clock"].get("state") == "overdue" and r["sent"]]; unsent = [r for r in o.rows if not r["sent"]]; k.note(c, "read", "Unsigned orders", orders=len(o.rows), offices=len(o.offices))
            try: limit = o.rules.limit("order-late", now.date().isoformat()).data; limit = many(int(limit["amount"]), "day")
            except NoRule: limit = "the limit"
        sel = o.of(a.get("office")) or (o.offices[0] if o.offices else None); size = 10; pages = max(1, -(-len(o.offices) // size)); at = o.offices.index(sel) // size + 1 if sel else 1; p = min(max(1, int(a["p"])), pages) if a.get("p", "").isdigit() else at
        here = lambda **n: "/orders/unsigned?" + urlencode({x: y for x, y in {"office": sel and sel["id"], "p": p if p != at else "", **n}.items() if y}); ready, asked = [q for q in qs if waiting(q)], [q for q in qs if out(q)]
        top = d.stats(("Waiting on a signature", f"{len(o.rows) - len(unsent):,}", f"At {many(len([x for x in o.offices if x['owed']]), 'office')}"), (f"Past {limit}", len(late), "The agency's own limit", "red" if late else ""), ("Not sent yet", len(unsent), "They go out from here", "violet" if unsent else ""), ("Questions to doctors", len(ready) + len(asked), f"{len(ready)} to send, {len(asked)} out", "cyan"))
        rows = [d.R(el("a", d.sub(x["name"], ", ".join(dict.fromkeys(o.who.name(r["doctor"]).split(",")[0] for r in x["rows"]))), href=here(office=x["id"], p="")), d.sub(many(len(x["owed"]), "order"), f"{n} not sent" if (n := len(x["rows"]) - len(x["owed"])) else ""), d.tag(many(x["rows"][0]["age"], "day"), "red" if any(r["clock"].get("state") == "overdue" for r in x["rows"]) else "cyan"), reminder(x, o.today), on=x is sel, data_href=here(office=x["id"], p="")) for x in o.offices[(p - 1) * size:p * size]]
        turn = d.wrap("between pad", d.txt(f"{(p - 1) * size + 1} to {min(p * size, len(o.offices))} of {len(o.offices)}"), d.flex(d.btn("Previous page", here(p=p - 1), off=None if p > 1 else "This is the first page"), d.btn("Next page", here(p=p + 1), off=None if p < pages else "This is the last page"))) if pages > 1 else ""
        left = d.flush("By office, oldest first", j(d.table(["Office", "Waiting", "Oldest", "Reminder"], rows, empty="Every order is signed.", id="owed"), turn), f"{now:%b %-d}")
        side, sheets = one_office(o, sel, a.get("all") == "yes", here) if sel else (d.panel("Nothing to chase", d.none("Nobody owes a signature right now.")), [])
        may = k.may_write("doctor-question"); qa, qb = by_doctor(ready), by_doctor(asked); few = 6
        def shelf(title, groups, empty, tone): return d.flush(title, d.stack(*[d.wrap("pad", group(x, qs_, o.who, heads, may)) for x, qs_ in groups[:few]] or [d.wrap("pad", d.txt(empty))], style="gap:0"), d.tag(f"{len(groups)} waiting" if len(groups) <= few else f"First {few} of {len(groups)}", tone if groups else "mint"))
        ask = d.cols(1, 1, shelf("Questions to send", qa, "No question is waiting to go to a doctor.", "cyan"), shelf("Waiting on the doctor's answer", qb, "No doctor owes an answer.", "warn"))
        return k.desk("OSO", j(top, d.cols(1.3, 1, left, side), ask), dialogs=sheets + [answer_sheet(q, o.who) for q in asked if may])

    def reminder(x, today):
        if x["today"]: return d.tag("Sent today", "mint")
        if not x["owed"]: return d.tag("Not sent yet", "violet")
        return d.tag("Due now", "warn") if x["next"] and x["next"] <= today else d.txt(f"Next {stamp(x['next'].isoformat())}" if x["next"] else f"Last {stamp(x['last']['at'])}" if x["last"] else "", "small")

    def remind_off(o, x):
        """Why this office can't be reminded now, or None."""
        return "The orders desk sends reminders" if not runs_the_desk(g.me["role"]) else "Nothing has gone to this office yet, so there's nothing to remind them of" if not x or not x["owed"] else f"{x['today']['name']} sent one today. The next can go tomorrow" if x["today"] else None
    def remind_sheet(o, x): return d.dialog("remind", f"Remind {x['name']}", d.form(f"/orders/office/{x['id']}/remind", d.well(el("div", o.letter(x), cls="doc")), d.note(f"One message names {'it' if len(x['owed']) == 1 else 'all ' + str(len(x['owed']))}", f"It goes {WAY.get(o.who.way(office=x['id']), 'out')}. {STAND_IN}", "violet"), save="Send the reminder", was=same([r["key"] for r in x["owed"]])))

    def one_office(o, x, whole, here):
        few = x["rows"] if whole else x["rows"][:8]; blocks = []; off = remind_off(o, x)
        for doc in dict.fromkeys(r["doctor"] for r in few):
            line = lambda r: d.row(d.sub(el("a", r["who"], href=k.url("CL06", orderId=r["key"], patientId=r["pid"]) or f"/patients/{r['pid']}"), f"{r['kind']} · taken {stamp(r['taken'])}" + (f" · sent {stamp(r['sent'])}" if r["sent"] else "") + (f" · reminded {stamp(r['reminded'][-1]['at'][:10])}" if r["reminded"] else "")), state_tag(r))
            blocks.append(el("div", d.sub(o.who.name(doc), f"Signs {WAY.get(o.who.way(doc), 'by hand')}"), *[line(r) for r in few if r["doctor"] == doc]))
        more = d.btn(f"Show all {len(x['rows'])}" if not whole else "Show the first 8", here(all="" if whole else "yes")) if len(x["rows"]) > 8 else ""
        return d.panel(x["name"], d.stack(d.flex(d.btn("Remind this office", tone="primary", open="remind", off=off), d.txt(off + ".") if off else ""), *blocks, more), d.tag(f"{len(x['rows'])} unsigned", "warn"), id="office"), [remind_sheet(o, x)] if not off else []

    @k.change("/orders/office/<office>/remind", writes=["outside-request", "orders"])
    def remind_an_office(office):
        """One reminder a day, with every order this office owes on it. Two people pressing at once still send one."""
        if not runs_the_desk(g.me["role"]): return k.refuse("Send an office a reminder")
        k.fresh()
        with k.seen() as c:
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("remind:" + office,)); now = k.now(c); o = Owed(c, now, office); x = o.of(office)
            if not x: return k.refuse("An office that owes nothing", None, 404) if office not in o.who.offs else k.back("They don't owe a signature any more. Nothing was sent.")
            if x["today"]: return k.back(f"{x['today']['name']} already reminded them today at {datetime.fromisoformat(x['today']['at']):%-I:%M %p}. Nothing more was sent.")
            if not x["owed"]: return k.back("Nothing has gone to this office yet, so there's nothing to remind them of.")
            if request.form.get("was") and request.form["was"] != same([r["key"] for r in x["owed"]]): return k.back("What this office owes changed since you opened the page. Look at the list again, then send it.")
            n, text, way = len(x["owed"]), o.letter(x), o.who.way(office=office); branches = {r["branch"] for r in x["owed"]}; nxt = min((t for r in x["owed"] for t in (o.due(l, r["sent"]) for l in REMINDERS) if t and t > now.date()), default=None)
            key = outside(c, "Signature", o.who.to(office=office), way, text, f"Reminder: signatures on {many(n, 'order')}", many(n, "signature"), now, branch=branches.pop() if len(branches) == 1 else None, clock=dict(rule="Agency policy: Orders", due=min((r["clock"]["due"] for r in x["owed"] if r["clock"].get("due")), default=None), latest_useful=None, next=nxt and nxt.isoformat()), says=[dict(doc_id=r["key"], words=f"{r['kind']}, taken {r['taken']}, sent {r['sent']}") for r in x["owed"]])
            for r in x["owed"]: store.put(c, "orders", r["key"], dict(reminded=r["reminded"] + [dict(at=now.isoformat()[:19], by=g.me["person_id"], name=g.me["name"], request=key)]), r["pid"], why="Reminded the doctor's office")
            k.note(c, "changed", "Reminded an office about unsigned orders", None, office=x["name"], orders=[r["key"] for r in x["owed"]])
        return k.back(f"One reminder to {x['name']} names {'the order' if n == 1 else f'all {n} orders'}. Nothing left FAITH.")

    # ---- Questions to a doctor

    def group(who, qs, doc, heads=None, may=True, about=True):
        """The questions for one doctor about one patient, with the one button that sends them."""
        pid, i = who; sent = bool(qs[0].get("sent_at")); n = len(qs); soon = [q for q in qs if q.get("urgent")]; head = d.sub(f"{heads.get(pid, pid)} · {doc.name(i)}" if heads else doc.name(i), doc.place(doc.office(i)))
        line = lambda q: d.row(d.wrap("sub", el("div", q["words"]), d.txt(f"{q.get('name') or 'Someone'} · {'sent ' + stamp(q['sent_at']) if q.get('sent_at') else stamp(q['at'])}"), el("a", "See the lists", href=f"/patients/{pid}/medications/reconcile?m={q['about']}", cls="small") if str(q.get("about") or "").startswith("medicines-") and k.may_open("CL07") else ""), d.flex(d.tag("Urgent", "red") if q.get("urgent") else "", d.btn("Record the answer", open="answer-" + q["key"]) if sent and may else d.tag("Waiting", "warn") if sent else ""))
        send = d.do("Send it" if n == 1 else f"Send {'both' if n == 2 else f'all {n}'}{'' if soon else ' as one message'}", f"/patients/{pid}/questions/send", "primary", ask=f"Send {many(n, 'question')} to {doc.name(i)}? It's a stand-in, so nothing really goes out.", prescriber=i, was=same([q["key"] for q in qs])) if not sent and may else ""
        return d.stack(d.between(head, d.tag(many(n, "question"), "warn" if sent else "cyan")), el("div", *map(line, qs)), d.flex(send) if send else "")

    def answer_sheet(q, doc): return d.dialog("answer-" + q["key"], "Record the answer", d.form(f"/questions/{q['key']}/answer", d.sub(q["words"], f"Asked {doc.name(q['prescriber'])} {stamp(q['sent_at'])}"), d.say("who", "Who answered", value=doc.name(q["prescriber"]), need=True), d.say("words", "What they said, in their words", rows=3, need=True), save="Save the answer"))
    def ask_sheet(pid, who, doc, about=None, draft="", id="ask", title="Ask the doctor", hint=None):
        return d.dialog(id, title, d.form(f"/patients/{pid}/questions", d.say("prescriber", "Who it's for", options=[(i, f"{doc.name(i)}, {doc.place(doc.office(i))}") for i in who], need=True), d.say("words", "The question", rows=5, value=draft, need=True, hint=hint or "Say what the record shows and ask. Leave out what you'd pick."), d.say("urgent", "It can't wait. Send it by itself now", "checkbox"), d.note("It waits with the others for this doctor", "One message carries every question about this patient. An urgent one goes alone, right away.", "cyan"), save="Save the question", about=about))

    def send_out(c, pid, i, qs, doc, now):
        """One message with these questions in it. Each question remembers which message it went in."""
        n = len(qs); head = people.names_of(c, [pid]).get(pid, pid); text = "\n".join([f"To {doc.name(i)},", "", f"{'A question' if n == 1 else f'{n} questions'} about {head}." + (" This one can't wait." if qs[0].get("urgent") else ""), "", *([qs[0]["words"]] if n == 1 else [f"{x}. {q['words']}" for x, q in enumerate(qs, 1)]), "", f"Please answer {'it' if n == 1 else 'each one'} in your own words.", "", me_()])
        key = outside(c, "Answer", doc.to(i), doc.way(i), text, qs[0]["words"][:200] if n == 1 else f"{n} questions about one patient", f"{many(n, 'answer')}", now, pid, says=[dict(doc_id=q["key"], words=q["words"]) for q in qs], question=True)
        for q in qs:
            store.put(c, "doctor-question", q["key"], dict(sent_at=now.isoformat()[:19], request=key, sent_by=g.me["person_id"]), pid, why="Sent a question to a doctor")
            if q.get("about") and k.may_write("medicines") and store.get(c, "medicines", q["about"]): store.put(c, "medicines", q["about"], dict(asked=dict(at=now.isoformat()[:19], by=me_(), question=q["key"])), pid, why="Asked the doctor about a medicine")
        return key

    @k.change("/patients/<pid>/questions", writes=["doctor-question", "outside-request"])
    def ask_a_doctor(pid):
        t = request.form; say = t.get("words", "").strip()[:800]; urgent = t.get("urgent") == "yes"; k.fresh()
        with k.seen() as c:
            if not store.get(c, "patients", pid): return k.refuse("A question about this patient", pid, 404)
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("questions:" + pid,)); now, doc, i = k.now(c), Doctors(c), t.get("prescriber")
            if i not in doctors_of(c, pid): return k.back("Pick one of this patient's doctors.", box="prescriber")
            if not say: return k.back("Write the question first.", box="words")
            if any(q["words"] == say and q["prescriber"] == i and not q.get("answered_at") for q in questions(c, pid)): return k.back("That question is already on the list.")
            q = dict(patient=pid, prescriber=i, words=say, urgent=urgent, asked_by=g.me["person_id"], name=me_(), at=now.isoformat()[:19], about=t.get("about") or None); key = "Q" + uuid.uuid4().hex[:12]
            try:
                with c.transaction():
                    store.put(c, "doctor-question", key, q, pid, why="A question for the doctor")
                    if urgent: send_out(c, pid, i, [dict(q, key=key)], doc, now)
            except psycopg.errors.InsufficientPrivilege: return k.refuse("A question about a patient who isn't yours", pid)
            k.note(c, "changed", "Asked a doctor an urgent question" if urgent else "Added a question for a doctor", pid, doctor=i)
        return k.back(f"Sent to {doc.name(i)} by itself. Nothing left FAITH." if urgent else f"It's on the list for {doc.name(i)}. It goes when someone sends the list.")

    @k.change("/patients/<pid>/questions/send", writes=["doctor-question", "outside-request"])
    def send_questions(pid):
        """Everything waiting for one doctor about one patient goes in one message. An urgent one still goes by itself."""
        i = request.form.get("prescriber"); k.fresh()
        with k.seen() as c:
            if not store.get(c, "patients", pid): return k.refuse("Questions about this patient", pid, 404)
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("questions:" + pid,)); now, doc = k.now(c), Doctors(c); mine = sorted((q for q in questions(c, pid) if q["prescriber"] == i), key=lambda q: q["at"]); go = [q for q in mine if waiting(q)]
            if not go: return k.back("Those already went. Nothing was sent twice." if any(q.get("sent_at") for q in mine) else "There's no question waiting for that doctor.")
            if request.form.get("was") and request.form["was"] != same([q["key"] for q in go]): return k.back("The list changed since you opened it. Look it over, then send it.")
            try:
                with c.transaction(): sent = [send_out(c, pid, i, x, doc, now) for x in [[q] for q in go if q.get("urgent")] + [[q for q in go if not q.get("urgent")]] if x]
            except psycopg.errors.InsufficientPrivilege: return k.refuse("Send questions about a patient who isn't yours", pid)
            k.note(c, "changed", "Sent questions to a doctor", pid, doctor=i, questions=len(go), messages=len(sent))
        return k.back(f"{many(len(go), 'question')} went to {doc.name(i)} in {many(len(sent), 'message')}. Nothing left FAITH.")

    def close_question(c, q, who, said, now):
        """The answer goes on the question. When every question in that message has one, the message is answered too."""
        store.put(c, "doctor-question", q["key"], dict(answer=said, who_said=who, answered_at=now.isoformat()[:19], answered_by=g.me["person_id"], answered_name=me_()), q["patient"], why="Wrote down a doctor's answer")
        if not q.get("request"): return
        rest = [x for x in questions(c, q["patient"]) if x.get("request") == q["request"]]; left = [x for x in rest if not x.get("answered_at")]
        store.put(c, "outside-request", q["request"], dict(who_got_it=who, still_owed=many(len(left), "answer") if left else "Nothing", **({} if left else dict(answered_at=now.isoformat()[:19], answer="\n".join(x["answer"] for x in rest), closed_by=dict(what="Every question has an answer written down", at=now.isoformat()[:19])))), q["patient"], why="A doctor answered")

    @k.change("/questions/<key>/answer", writes=["doctor-question", "outside-request"])
    def record_an_answer(key):
        who, said = request.form.get("who", "").strip()[:120], request.form.get("words", "").strip()[:1000]; k.fresh()
        with k.seen() as c:
            q = store.get(c, "doctor-question", key)
            if not q: return k.refuse("A question to a doctor", None, 404)
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("questions:" + q["patient"],)); q = dict(store.get(c, "doctor-question", key), key=key)
            if q.get("answered_at"): return k.back(f"{q.get('answered_name') or 'Someone'} already wrote down the answer. Yours wasn't saved.")
            if not q.get("sent_at"): return k.back("This question hasn't gone out yet.")
            if not who or not said: return k.back("Write who answered and what they said.", wrong={**({} if who else {"who": "Write who answered."}), **({} if said else {"words": "Write what they said."})})
            try:
                with c.transaction(): close_question(c, q, who, said, k.now(c))
            except psycopg.errors.InsufficientPrivilege: return k.refuse("An answer about a patient who isn't yours", q["patient"])
            k.note(c, "changed", "Wrote down a doctor's answer", q["patient"], question=key)
        return k.back("Saved in their words." + (" A nurse can settle the medicine with it now." if str(q.get("about") or "").startswith("medicines-") else ""))

    def q_panel(pid, qs, doc, who, title="Questions for the doctor"):
        """This patient's questions: the ones to send, the ones out and the last answers."""
        may = k.may_write("doctor-question"); a, b = by_doctor(q for q in qs if waiting(q)), by_doctor(q for q in qs if out(q)); back = sorted((q for q in qs if q.get("answered_at")), key=lambda q: q["answered_at"], reverse=True)[:2]
        body = [group(w, l, doc, None, may) for w, l in a + b] + [d.sub(q["words"], f"“{q['answer']}” {q['who_said']}, written down {stamp(q['answered_at'])}") for q in back] or [d.txt("Nobody has asked anything yet.")]
        return d.panel(title, d.stack(*body, d.flex(d.btn("Ask a question", open="ask")) if may and who else ""), d.tag(f"{sum(len(l) for _, l in a + b)} open" if a or b else "None open", "warn" if a or b else "mute")), ([answer_sheet(q, doc) for q in qs if out(q)] + ([ask_sheet(pid, who, doc)] if who else []) if may else [])

    # ---- CL06. One order, from written to signed

    def which_order(c, ctx):
        """The order a menu means: this patient's newest unsigned one, their newest, or the oldest unsigned one this person can see."""
        pid = ctx.get("patientId") or g.me.get("last_patient"); q = "select record_key from record where source = 'orders' {} order by (body->>'signed' is null) desc, body->>'taken' {}, record_key limit 1"
        r = (c.execute(q.format("and patient_id = %s", "desc"), (pid,)).fetchone() if pid else None) or c.execute(q.format("", "asc")).fetchone(); return r and dict(orderId=r["record_key"])

    def story(c, key):
        """An order as it stands, and what happened to its words. A signature covers the words that were sent and no later ones (HH-125)."""
        hist = store.history(c, "orders", key); said = [i for i, h in enumerate(hist) if h["body"].get("text")]; went = [i for i, h in enumerate(hist) if h["body"].get("sent")]; b = store.get(c, "orders", key)
        return b, hist, hist[said[-1]] if len(said) > 1 and went and said[-1] > went[-1] else None
    def looked_at(b): return same(b.get("text"), b.get("sent"), b.get("signed"), b.get("prescriber"))

    @k.screen("CL06", needs=["orders"], path="/orders/<orderId>", find=which_order)
    def an_order(orderId):
        k.fresh()
        with k.seen() as c: b, hist, newer = story(c, orderId)
        if not b: return k.refuse("An order", None, 404)
        pid = b["patient_id"]; x, no = chart_page(k, pid)
        if no: return no
        if k.touch(): return redirect(f"/field#CL06/{pid}/{orderId}")
        with k.seen() as c:
            doc = Doctors(c); i = b.get("prescriber"); office = doc.office(i); o = Owed(c, x.now, office); at = o.of(office); r = next((r for r in o.rows if r["key"] == orderId), None); qs = questions(c, pid); ask = doctors_of(c, pid)
            desk_ = c.execute("select name from person where kind = 'person' and active and role = 'Orders clerk' and branch = %s order by person_id limit 1", (x.head["branch"],)).fetchone(); clocks = {w["key"].split(":")[1]: w["body"] for w in store.worked(c, "clock", pid) if w["key"].endswith(":" + orderId)}
        may = k.may_write("orders") and k.may_write("outside-request"); sent, signed = b.get("sent"), b.get("signed"); mine = clocks.get("order-signed" if sent else "order-sent") or {}; age = (x.now.date() - on_day(b["taken"])).days; late = mine.get("state") == "overdue"; again = sent and newer
        tag = d.tag("Changed after it went out", "red") if again else d.tag("Signed", "mint") if signed else d.tag("Late", "red") if late else d.tag("Waiting on a signature", "warn") if sent else d.tag("Not sent yet", "violet")
        steps = trail(("Written", stamp(b["taken"]), "mint"), ("Sent", stamp(sent) if sent and not again else "The new words haven't gone" if again else f"By {stamp(mine['due'])}" if mine.get("due") else "Not yet", "mint" if sent and not again else "cyan"), ("Signed", stamp(signed) if signed and not again else "Not yet", "mint" if signed and not again else "cyan" if sent and not again else "line"), ("Read back", stamp(b["read_back"]["at"]) if b.get("read_back") else "The record doesn't say", "mint" if b.get("read_back") else "line"))
        plan = next((q["body"] for q in x.by.get("orders", []) if q["body"].get("diagnoses") and q["body"]["taken"] <= b["taken"]), None); link = k.url("CL04", patientId=pid, planId=plan["order_id"]) if plan else None; is_plan = plan and plan["order_id"] == orderId
        waits = d.note("The signed copy is back", f"{b.get('signed_by') or doc.name(i)} signed it {stamp(signed)}." + (f" The order names {doc.name(i)}." if b.get("signed_by") and b["signed_by"] != doc.name(i) else ""), "mint") if signed and not again else d.note("The words changed after it went out", f"{newer['name'] or 'The chart'} changed them {stamp(newer['known_at'])}. The new words need a signature of their own, so send it again.", "red") if again else d.note("What waits on this", "Care billed under this order can't go on a claim until the signed copy is back.", "red" if late else "warn")
        go = d.btn("Send for signature" if not again else "Send the new words", tone="primary", open="send") if may and (not sent or again) else d.btn("Record the signed copy", tone="primary", open="signed") if may and not signed else ""; off = remind_off(o, at) if sent and not signed and not again else "x"
        main = d.panel(b.get("kind") or "Order", d.stack(steps, v.h(plain(b["text"]).split(". ")[0].rstrip(".")), d.txt(". ".join(plain(b["text"]).split(". ")[1:]), "") if ". " in b["text"] else "",
            v.cmp(d.field("Source", d.sub(doc.name(i), f"{doc.place(office)}. {x.names.get(b.get('taken_by'), 'Nobody named')} took it {stamp(b['taken'])}")), d.field("Related plan", d.sub("This is the plan of care" if is_plan else el("a", f"{plan['kind']} of {stamp(plan['taken'])}", href=link) if link else f"{plan['kind']} of {stamp(plan['taken'])}" if plan else "No plan of care on file yet", ("Signed " + stamp(plan["signed"]) if plan.get("signed") else "Waiting on a signature") if plan and not is_plan else ""))),
            d.txt(f"{b['read_back'].get('name') or 'Whoever took it'} read it back {stamp(b['read_back']['at'])}, and it was right." if b.get("read_back") else "If the doctor said this order out loud, it's read back when it's taken. This record doesn't say whether it was spoken or read back."), d.flex(d.btn("Remind the office", open="remind", off=None if not off else off) if off != "x" else "", d.btn("Everything unsigned", f"/orders/unsigned?office={office}") if k.may_open("OSO") else "")), f"Taken {stamp(b['taken'])}")
        events = [(b["taken"], "Written", f"Taken by {x.names.get(b.get('taken_by'), 'nobody named')}", "mint")] + ([(str(newer["known_at"]), "Words changed", newer["name"] or "The chart", "red")] if newer else []) + ([(sent, "Sent for signature", f"{(b.get('sent_name') or 'To ' + doc.place(office))}, {WAY.get(b.get('route'), 'route not on file')}", "mint")] if sent else []) + [(y["at"], "Reminder sent", y["name"], "cyan") for y in b.get("reminded") or []] + ([(signed, "Signed copy back", (b.get("signed_saved") or {}).get("name") or doc.name(i), "mint")] if signed else [])
        nxt = r and min((t for t in (r["next"], on_day(mine["due"]) if mine.get("due") else None) if t), default=None)
        side = d.panel("Order history", d.stack(el("div", *[v.time(stamp(t[:10]), h, u, tone) for t, h, u, tone in sorted(events, key=lambda e: e[0][:10])]), el("div", d.row("Next check", "Nothing left to do" if signed and not again else "Send it now" if not sent or again else "Now" if nxt and nxt <= x.now.date() else stamp(nxt.isoformat()) if nxt else "No date on file"), d.row("Coordinator", desk_["name"] if desk_ else "Nobody at this desk"), d.row("Signed copy", d.tag("On file", "mint") if signed and not again else d.tag("Late" if late else "Not back", "red" if late else "warn")))), many(age, "day") + " old" if not signed else "")
        asks, sheets = q_panel(pid, qs, doc, ask)
        paper = d.dialog("paper", b.get("kind") or "Order", d.stack(d.sub(x.name, f"{pid} · for {doc.name(i)}, {doc.place(office)}"), d.well(el("div", plain(b["text"]), cls="doc")), *[d.txt(y["words"]) for y in b.get("diagnoses") or []], d.rows([("Taken", stamp(b["taken"])), ("Sent", stamp(sent) if sent else "Not yet"), ("Signed", f"{stamp(signed)}, {b.get('signed_by') or doc.name(i)}" if signed else "Not yet")])))
        old = d.dialog("history", f"Every order for {x.name}", d.stack(*[d.row(d.sub(el("a", q["body"]["kind"], href=k.url("CL06", orderId=q["record_key"])), f"Taken {stamp(q['body']['taken'])} · {doc.name(q['body'].get('prescriber'))}"), d.tag("Signed", "mint") if q["body"].get("signed") else d.tag("Not signed", "warn")) for q in sorted(x.by.get("orders", []), key=lambda q: q["body"]["taken"], reverse=True)]))
        send = d.dialog("send", "Send for signature", d.form(f"/orders/{orderId}/sent", d.well(el("div", plain(b["text"]), cls="doc")), d.rows([("To", f"{doc.name(i)}, {doc.place(office)}"), ("How", WAY.get(doc.way(i), "by hand").capitalize())]), d.note("A stand-in", STAND_IN, "violet"), save="Send it", was=looked_at(b))) if may and (not sent or again) else ""
        back = d.dialog("signed", "Record the signed copy", d.form(f"/orders/{orderId}/signed", d.say("who", "Who signed it", value=doc.name(i), need=True), d.say("day", "The day on the signature", "date", need=True, min=b["taken"], max=x.now.date().isoformat()), save="It's back", was=looked_at(b))) if may and sent and not signed and not again else ""
        return k.desk("CL06", j(x.strip(tag, d.tag(many(age, "day") + " old", "red" if late else "mute") if not signed else ""), d.cols(1.65, 1, j(main, waits), j(side, asks))), actions=[d.btn("Write another order", f"/patients/{pid}/orders/write") if g.me["role"] in DECIDES and k.may_write("orders") else "", d.btn("History", open="history"), d.btn("Open the order", open="paper"), go], dialogs=[x.records(), old, paper, send, back, remind_sheet(o, at) if not off else "", *sheets], ctx=dict(patientId=pid))

    @k.change("/orders/<orderId>/sent", writes=["orders", "outside-request"])
    def send_for_signature(orderId):
        k.fresh()
        with k.seen() as c:
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("order:" + orderId,)); b, hist, newer = story(c, orderId); now = k.now(c)
            if not b: return k.refuse("An order", None, 404)
            pid, i, doc = b["patient_id"], b.get("prescriber"), Doctors(c)
            if b.get("sent") and not newer: return k.back(f"{b.get('sent_name') or 'Someone'} already sent it {stamp(b['sent'])}. It didn't go twice.")
            if request.form.get("was") and request.form["was"] != looked_at(b): return k.back("This order changed since you opened it. Look it over, then send it.")
            head = people.names_of(c, [pid]).get(pid, pid); due = due_by(c, now)
            try:
                with c.transaction():
                    key = outside(c, "Signature", doc.to(i), doc.way(i), "\n".join([f"To {doc.name(i)},", "", f"Please sign this order for {head}. {b['kind']}, taken {stamp(b['taken'])}.", "", plain(b["text"]), "", me_()]), f"Signature: {b['kind'].lower()}", "The signed copy", now, pid, clock=dict(rule="Agency policy: Orders", due=due, latest_useful=due), says=[dict(doc_id=orderId, words=b["text"])])
                    store.put(c, "orders", orderId, dict(sent=now.date().isoformat(), sent_name=me_(), request=key, route=doc.way(i), **(dict(signed=None, signed_by=None) if b.get("signed") else {})), pid, why="Sent an order for signature")
            except psycopg.errors.InsufficientPrivilege: return k.refuse("An order for a patient who isn't yours", pid)
            k.note(c, "changed", "Sent an order for signature", pid, order=orderId)
        return k.back(f"Sent to {doc.name(i)}. Nothing left FAITH.")
    def due_by(c, now):
        try: return read(c).due("order-late", now.date().isoformat()).date().isoformat()
        except NoRule: return None

    @k.change("/orders/<orderId>/signed", writes=["orders", "outside-request"])
    def record_the_signed_copy(orderId):
        t = request.form; who = t.get("who", "").strip()[:120]; k.fresh()
        with k.seen() as c:
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("order:" + orderId,)); b, hist, newer = story(c, orderId); now = k.now(c)
            if not b: return k.refuse("An order", None, 404)
            pid = b["patient_id"]
            if b.get("signed") and not newer: return k.back(f"The signed copy is already on file, dated {stamp(b['signed'])}. Nothing changed.")
            if not b.get("sent"): return k.back("It hasn't gone out for a signature yet.")
            if newer: return k.back("The words changed after it went out, so that signature doesn't cover them. Send the new words first.")
            if t.get("was") and t["was"] != looked_at(b): return k.back("This order changed since you opened it. Look it over, then record the copy.")
            try: day = date.fromisoformat(t.get("day", ""))
            except ValueError: return k.back("Pick the day on the signature.", box="day")
            if not who: return k.back("Say who signed it.", box="who")
            if day < on_day(b["taken"]): return k.back(f"The order was taken {stamp(b['taken'])}, so nobody could sign it before that. Check the day.", box="day")
            if day > now.date(): return k.back("That day hasn't come yet. Check the date on the copy.", box="day")
            try:
                with c.transaction():
                    store.put(c, "orders", orderId, dict(signed=day.isoformat(), signed_by=who, signed_saved=dict(at=now.isoformat()[:19], by=g.me["person_id"], name=me_())), pid, why="The signed copy came back")
                    if b.get("request"): store.put(c, "outside-request", b["request"], dict(who_got_it=who, still_owed="Nothing", answered_at=now.isoformat()[:19], closed_by=dict(what=f"Signed copy dated {day.isoformat()}", doc_id=orderId, at=now.isoformat()[:19])), pid, why="The signed copy came back")
                    close_reminders(c, b, now)
            except psycopg.errors.InsufficientPrivilege: return k.refuse("An order for a patient who isn't yours", pid)
            k.note(c, "changed", "Recorded a signed order", pid, order=orderId, signed=day.isoformat())
        return k.back("Saved. The signed copy is on file, and this order isn't waiting any more.")

    def close_reminders(c, b, now):
        """A reminder is done when every order it named is signed. Someone who can't read it leaves it for the desk."""
        for key in {y["request"] for y in b.get("reminded") or []}:
            r = c.execute("select branch, body from record where source = 'outside-request' and record_key = %s", (key,)).fetchone()
            if not r or not runs_the_desk(g.me["role"]): continue
            named = [s["doc_id"] for s in r["body"]["says"]]; left = c.execute("select count(*) n from record where source = 'orders' and record_key = any(%s) and body->>'signed' is null", (named,)).fetchone()["n"]
            store.put(c, "outside-request", key, dict(still_owed=many(left, "signature") if left else "Nothing", **({} if left else dict(answered_at=now.isoformat()[:19], closed_by=dict(what="Every order it named is signed", at=now.isoformat()[:19])))), None, r["branch"], why="A signed copy came back")

    # ---- CL07. Three medicine lists side by side (HH-677)

    NOW = {"keep": "They keep taking it, the way the list says", "change": "They take it, and it's different now", "stop": "They stop taking it"}
    SETTLES = {"RN", "Patient care manager", "Director of nursing"}          # a nurse settles a difference with the prescriber
    MED = {"open": ("Ask the doctor", "warn"), "asked": ("Asked", "cyan"), "settled": ("Settled", "mint"), "agree": ("They agree", "mint")}
    LISTS = (("hospital", "The hospital's list"), ("office", "The office's list"))

    def whose_medicines(c, ctx):
        pid = ctx.get("patientId") or g.me.get("last_patient")
        if not pid: r = c.execute("select patient_id from worked_out where source = 'medicine-line' order by body->>'state' = 'open' desc, record_key limit 1").fetchone(); pid = r and r["patient_id"]
        return dict(patientId=pid) if pid else None

    def draft(m, first):
        """The facts and one open question. It never says which list is right, and the doctor can say neither."""
        if m.get("report"): return f"{m['report']['words']} What should {first} do now?"
        say = [f"The {n} list of {stamp(m[l]['dated'])} says “{m[l]['words']}.”" if m[l]["on"] and m[l]["words"] else f"It's on the {n} list{' of ' + stamp(m[l]['dated']) if m[l]['dated'] else ''}." if m[l]["on"] else f"The {n} list{' of ' + stamp(m[l]['dated']) if m[l]['dated'] else ''} doesn't have {m['name']}." for l, n in (("hospital", "hospital's"), ("office", "office's")) if m[l]]
        if m["home"] and m["home"]["on"] and m["home"].get("words"): say.append(f"In the home on {stamp(m['home']['at'][:10])}, {'the bottle says' if len(m['home']['words']) == 1 else 'the bottles say'} {' and '.join('“' + w.rstrip('.') + '”' for w in m['home']['words'])}.")
        elif m["home"]: say.append(f"{m['name'].capitalize()} {'was' if m['home']['on'] else 'was not'} in the home on {stamp(m['home']['at'][:10])}" + (f", last filled {stamp(m['home']['last_filled'])}." if m["home"]["on"] and m["home"].get("last_filled") else "."))
        if m.get("again"): say.insert(0, f"{m['name'].capitalize()} was stopped on {stamp(m['stopped'])}." if m.get("stopped") else f"You said {stamp(m['settled']['at'])}: “{m['settled']['words']}”" if m.get("settled") and m["settled"].get("who_said") else "")
        return " ".join(x for x in say if x) + f" Which is right for {first}, or is it something else?"

    @k.screen("CL07", needs=["medicines"], path="/patients/<patientId>/medications/reconcile", find=whose_medicines)
    def medicines(patientId):
        x, no = chart_page(k, patientId); pid = patientId
        if no: return no
        if k.touch(): return redirect(f"/field#CL07/{pid}")
        with k.seen() as c: rows = [dict(r["body"], key=r["key"]) for r in store.worked(c, "medicine-line", pid)]; doc = Doctors(c); qs = questions(c, pid); who = doctors_of(c, pid)
        first = x.head["first"]; rows.sort(key=lambda m: (["open", "asked", "settled", "agree"].index(m["state"]), not m["high_risk"], m["medicine"])); sel = next((m for m in rows if m["key"] == request.args.get("m")), rows[0] if rows else None); apart = [m for m in rows if m["state"] in ("open", "asked")]
        about = {m["key"]: next((q for q in reversed(qs) if q.get("about") == m["key"] and (not m.get("again") or str(q["at"])[:16] > m["again"])), None) for m in rows}; page = lambda i: f"/patients/{pid}?tab=records&show=documents#{i}"
        def stands(m):
            q = about[m["key"]]; return ("Answered", "violet") if m["state"] in ("open", "asked") and q and q.get("answered_at") else ("Asked", "cyan") if m["state"] in ("open", "asked") and q and q.get("sent_at") else ("Question ready", "warn") if m["state"] == "open" and q else ("Stopped", "mute") if m.get("stopped") else ("Changed", "cyan") if m.get("now") else MED[m["state"]]
        day = lambda l: next((f" · {stamp(m[l]['dated'])}" for m in rows if m[l] and m[l].get("dated")), ""); home = next((f" · {stamp(m['home']['at'][:10])}" for m in rows if m["home"]), "")
        def cell(b): return d.txt("No list on file", "muted") if not b else (b["words"] or "Listed") if b["on"] else el("span", "Not on it", cls="warn")
        def at_home(m): return d.txt("Not asked", "muted") if not m["home"] else el("span", "Not there", cls="warn") if not m["home"]["on"] else el("span", "; ".join(m["home"]["words"]), cls="warn" if m["home"]["apart"] else "") if m["home"].get("words") else f"There, filled {stamp(m['home']['last_filled'])}" if m["home"].get("last_filled") else "There"
        table = d.table(["Medicine", "Hospital" + day("hospital"), "Office" + day("office"), "In the home" + home, "Where it stands"], [d.R(el("a", d.sub(m.get("now") or m["medicine"], j(m["group"].capitalize(), " · ", el("span", "high risk", cls="red")) if m["high_risk"] else m["group"].capitalize()), href=f"?m={m['key']}"), cell(m["hospital"]), cell(m["office"]), at_home(m), d.tag(*stands(m)), on=m is sel, data_href=f"?m={m['key']}") for m in rows], empty="No medicines are on file for this patient.", id="meds")
        top = d.flush("Source comparison", table, "FAITH never says which list is right"); may = k.may_write("medicines") and g.me["role"] in SETTLES; asks, sheets = q_panel(pid, qs, doc, who); go = settle = ""
        look = d.dialog("home", "What's in the home", d.form(f"/patients/{pid}/medications/home", d.txt("Look at the bottles, not the list. Leave one empty if nobody looked."), *[d.wrap("often two", d.say("m:" + m["key"], m["medicine"], options=[("", "Nobody looked"), ("yes", "It's there"), ("no", "It isn't there")], value="" if not m["home"] else "yes" if m["home"]["on"] else "no"), d.say("f:" + m["key"], "Last filled, from the label", "date", (m["home"] or {}).get("last_filled") or "", max=x.now.date().isoformat())) for m in rows],
            *[d.say("other", "Something else that's there" if not i else "And another", hint=None if i else "The name, how much and how often, as the bottle says it") for i in range(3)], save="Save what's there")) if g.me["role"] in LOOKS and k.may_write("medicines") else ""; seen_ = d.btn("What's in the home", open="home") if look else ""
        if not sel: return k.desk("CL07", j(x.strip(), top, asks), title="Medication reconciliation", actions=[seen_], dialogs=[x.records(), look, *sheets], ctx=dict(patientId=pid))
        q, s, open_ = about[sel["key"]], sel["settled"], sel["state"] in ("open", "asked")
        said = [d.row(d.sub(t, j("“", sel[l]["words"], "”") if sel[l]["words"] else "It's on the list" if sel[l]["on"] else f"It doesn't have {sel['name']}"), d.btn("Read the page", page(sel[l]["doc"])) if sel[l]["doc"] and k.may("documents") else "") for l, t in LISTS if sel[l]] + ([d.row(d.sub("In the home", " ".join(f"“{w}”" for w in sel["home"].get("words") or ()) + (" " if sel["home"].get("words") else "") + f"{'There' if sel['home']['on'] else 'Not there'}, checked {stamp(sel['home']['at'][:10])}" + (f". Last filled {stamp(sel['home']['last_filled'])}" if sel["home"].get("last_filled") else "")), "")] if sel["home"] else [])
        form = d.form(f"/patients/{pid}/questions", d.say("prescriber", "Question for", options=[(i, f"{doc.name(i)}, {doc.place(doc.office(i))}") for i in who], need=True) if len(who) > 1 else el("input", type="hidden", name="prescriber", value=who[0]), d.say("words", "The question" if len(who) > 1 else f"Question for {doc.name(who[0])}", rows=4, value=draft(sel, first), need=True), d.say("urgent", "It can't wait. Send it by itself now", "checkbox"), save="Save the question", tone="", about=sel["key"]) if open_ and not q and who and k.may_write("doctor-question") else ""
        got = d.note(f"Settled {stamp(s['at'])}", f"{'“' + s['words'] + '” ' + s['who_said'] + '. Written down by ' + s['by'] if s.get('who_said') else (s.get('words') or 'Settled') + (', from the ' + s['by'][:1].lower() + s['by'][1:] if s.get('by') else '')}.", "mint") if s and not open_ else ""
        asked = d.note(f"{doc.name(q['prescriber'])} answered", f"“{q['answer']}” Read it, then record what's settled.", "violet") if open_ and q and q.get("answered_at") else d.note(f"Asked {doc.name(q['prescriber'])} {stamp(q['sent_at'])}", "Nobody has written down an answer yet.", "cyan") if open_ and q and q.get("sent_at") else d.note("The question is on the list", "It goes to the doctor when someone sends the list of questions.", "warn") if open_ and q else ""
        for source in sel.get("report", {}).get("pages", []):
            said.append(d.row(d.sub(source["kind"], j("“", source["words"], "”")), d.btn("Read the page", page(source["doc_id"])) if k.may("documents") else ""))
        left = d.panel(f"{sel['name'].capitalize()}: what each source says", d.stack(el("div", *said), got, asked, form, d.txt("Nobody's list changes here. A nurse writes down what the doctor said, and the doctor orders any change.") if open_ else ""), d.tag(*stands(sel)))
        own = d.panel("Who settles it", v.steps([("Responsible nurse", x.names.get(x.nurse["staff_id"], "Nobody named") if x.nurse and x.nurse["role"] == "RN" else "No nurse on this care yet"), ("Doctor", doc.name(q["prescriber"]) if q else doc.name(who[0]) if who else "No doctor on file"), ("They differ since", stamp(sel["opened_at"][:10]) if sel["apart"] else "They don't"), ("Asked", stamp(q["sent_at"]) if q and q.get("sent_at") else "Not yet" if open_ else "Not needed"), ("Answer", d.tag("Settled", "mint") if s and sel["apart"] else d.tag("Still open", "warn") if open_ else "Not needed")]))
        if open_ and may: go = d.btn("Record the answer", tone="primary", open="settle"); settle = d.dialog("settle", f"What the doctor said about {sel['name']}", d.form(f"/medicines/{sel['key']}/settle", d.say("who", "Who said it", value=q.get("who_said") or doc.name(q["prescriber"]) if q else doc.name(who[0]) if who else "", need=True), d.say("day", "The day they said it", "date", need=True, min=sel["opened_at"][:10], max=x.now.date().isoformat()), d.say("words", "What they said, in their words", rows=3, value=(q or {}).get("answer") or "", need=True), d.say("what", "What the patient does now", options=list(NOW.items()), need=True), d.say("now", "How they take it now", hint="Needed when it changed. The name, how much and how often"), d.note("This doesn't change an order", "If the doctor changed anything, it needs an order of its own.", "cyan"), save="It's settled"))
        return k.desk("CL07", j(x.strip(d.tag(many(len(apart), "difference"), "warn") if apart else d.tag("The lists agree" if not any(m["settled"] for m in rows) else "All settled", "mint")), top, d.cols(1.55, 1, left, j(own, asks))), title="Medication reconciliation", actions=[d.btn("Originals", f"/patients/{pid}?tab=records&show=documents") if k.may("documents") else "", seen_, go], dialogs=[x.records(), settle, look, *sheets], ctx=dict(patientId=pid))

    LOOKS = {"RN", "LPN", "PT", "OT", "ST", "Patient care manager", "Director of nursing"}          # anybody who assesses in the home can say what's there. Only a nurse settles it
    @k.change("/patients/<pid>/medications/home", writes="medicines")
    def in_the_home(pid):
        """The third list: what somebody saw in the home. A medicine nobody looked for stays "Not asked"."""
        t = request.form; k.fresh(); there, n = f"/patients/{pid}/medications/reconcile", 0
        if g.me["role"] not in LOOKS: return k.refuse("Checking the medicines", pid)
        with k.seen() as c:
            if not store.get(c, "patients", pid): return k.refuse("That patient", pid, 404)
            at = k.now(c).isoformat()[:16]
            try:
                with c.transaction():
                    for r in store.find(c, "medicines", pid):
                        said = t.get("m:" + r["key"]); filled = t.get("f:" + r["key"]) or None
                        if said in ("yes", "no") and (r["body"].get("in_the_home") is not (said == "yes") or filled and filled != r["body"].get("last_filled")): meds.in_home(c, g.me, pid, r["key"], said == "yes", at, filled if said == "yes" and re.fullmatch(r"\d{4}-\d\d-\d\d", filled or "") and filled <= at[:10] else None); n += 1
                    for w in t.getlist("other"):
                        if len(w.strip()) > 2: meds.found(c, g.me, pid, w, at); n += 1
            except psycopg.errors.InsufficientPrivilege: return k.refuse("A medicine for a patient who isn't yours", pid)
            if n: k.note(c, "changed", "What's in the home", pid, medicines=n)
        return k.back(f"Saved. {many(n, 'medicine')} checked in the home." if n else "Nothing was changed.", to=there)

    @k.change("/medicines/<key>/settle", writes="medicines")
    def settle_a_medicine(key):
        t = request.form; who, said = t.get("who", "").strip()[:120], t.get("words", "").strip()[:600]; k.fresh()
        if g.me["role"] not in SETTLES: return k.refuse("Settle a medicine")
        with k.seen() as c:
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("medicine:" + key,)); w = store.worked(c, "medicine-line", key=key); m = store.get(c, "medicines", key); now = k.now(c)
            if not w or not m: return k.refuse("A medicine", None, 404)
            b = w[0]["body"]; pid = b["patient"]
            if m.get("settled") and not b.get("again"): return k.back(f"{m['settled']['by']} already settled it {stamp(m['settled']['at'])}. Yours wasn't saved.")
            if b["state"] not in ("open", "asked"): return k.back("Nothing is open on this medicine.")
            try: day = date.fromisoformat(t.get("day", ""))
            except ValueError: return k.back("Pick the day they said it.", box="day")
            if not who or not said: return k.back("Write who said it and what they said.", wrong={**({} if who else {"who": "Write who said it."}), **({} if said else {"words": "Write what they said."})})
            what, now_ = t.get("what", ""), " ".join(t.get("now", "").split())[:160]
            if what not in NOW: return k.back("Say what the patient does now: keep taking it, take it differently or stop.", box="what")
            if what == "change" and len(now_) < 3: return k.back("Write how they take it now.", box="now")
            if day > now.date(): return k.back("That day hasn't come yet.", box="day")
            if day < on_day(b["opened_at"]): return k.back(f"{'The bottle was found' if b.get('again') else 'The lists came in'} {stamp(b['opened_at'][:10])}, so the answer can't be from before that.", box="day")
            try:
                with c.transaction():
                    store.put(c, "medicines", key, dict(settled=dict(at=now.isoformat()[:19], by=me_(), person=g.me["person_id"], who_said=who, said_on=day.isoformat(), words=said, what=what), **({"stopped": day.isoformat()} if what == "stop" else {"now": now_} if what == "change" else {}), **({"stopped": None} if what != "stop" and m.get("stopped") else {})), pid, why="Settled a medicine with the prescriber")
                    for q in questions(c, pid):
                        if q.get("about") == key and not q.get("answered_at"): close_question(c, q, who, said, now)
            except psycopg.errors.InsufficientPrivilege: return k.refuse("A medicine for a patient who isn't yours", pid)
            k.note(c, "changed", "Settled a medicine with the prescriber", pid, medicine=b["medicine"])
        return k.back("Saved in their words. This one is settled, and it's off the list.")

    # ---- CL12. A duty changes hands. Asked, got there, taken and checked are four facts, and none of them stands for another

    HAND = "source = 'message' and body->'about'->>'kind' = 'Handoff'"
    def which_duty(c, ctx):
        """The newest handoff on this patient, or the newest one this person sent or was sent."""
        me = g.me["person_id"]; r = c.execute(f"select record_key from record where {HAND} order by (patient_id = %s) desc nulls last, (body->'to'->>'person' = %s or body->'about'->>'sent_by' = %s) desc nulls last, first_known desc limit 1", (ctx.get("patientId") or g.me.get("last_patient") or "", me, me)).fetchone(); return r and dict(dutyId=r["record_key"])

    def duty(c, key):
        r = c.execute(f"select patient_id pid, body from record where {HAND} and record_key = %s", (key,)).fetchone()
        if not r: return None
        b = r["body"]; back = [y["body"] for y in c.execute("select body from record where source = 'message' and body->'about'->>'answers' = %s order by first_known", (key,)).fetchall()]
        return dict(r, key=key, b=b, to=b.get("to") or {}, about=b.get("about") or {}, no=next((y for y in back if y["about"].get("kind") == "Can't take it"), None), checked=next((y["body"] for y in store.find(c, "communication-event", r["pid"], thread=key) if y["body"].get("stage") == "Verified"), None))

    @k.screen("CL12", needs=["message"], path="/duties/<dutyId>/transfer", find=which_duty)
    def transfer(dutyId):
        k.fresh(); me = g.me["person_id"]
        with k.seen() as c:
            y = duty(c, dutyId)
            if y and y["to"].get("person") == me and not y["b"].get("delivered_at"):          # opening it is what shows it got to them, and it says nothing about taking it
                at = k.now(c).isoformat()[:19]; new = dict(to=y["to"], about=y["about"], delivered_at=at, received_at=y["b"].get("received_at") or at)
                try:
                    with c.transaction(): store.put(c, "message", dutyId, new, y["pid"], why="Opened a handoff"); y["b"].update(new)
                except psycopg.errors.InsufficientPrivilege: pass
        if not y: return k.refuse("A handoff", None, 404)
        pid, b, to, ab = y["pid"], y["b"], y["to"], y["about"]; x, no = chart_page(k, pid)
        if no: return no
        if k.touch() and ab.get("visit"): return redirect(f"/field#CL12/{ab['visit']}")
        with k.seen() as c: line = next((w["body"] for w in store.worked(c, "need-line", pid, ab["line"])), None) if ab.get("line") and k.may("need-line") else None
        took, got, done, mine = b.get("acknowledged_at"), b.get("delivered_at") or b.get("received_at"), y["checked"], to.get("person") == me; name = to.get("name") or to.get("seat") or "Nobody named"; sender = ab.get("sent_by_name") or "Whoever asked"; had = ab.get("held_by") or sender; f1 = name.split()[0] if to.get("person") else "the " + name.lower()
        holder = f"{line['from_whom']['name']}, {line['from_whom']['role']}" if line and (line.get("from_whom") or {}).get("person") else f"{name}, {to.get('seat')}" if took else had; late = ab.get("due_at") and not took and not y["no"] and x.now.isoformat()[:16] > ab["due_at"]
        state = ("Taken and checked", "mint") if took and done else ("Taken", "mint") if took else ("Turned down", "red") if y["no"] else ("No answer in time", "red") if late else ("Waiting for an answer", "warn")
        steps = trail(("Requested", stamp(b["made_at"]), "mint"), ("Delivered", stamp(got) if got else "Not known yet", "mint" if got else "cyan"), ("Accepted", stamp(took) if took else f"{f1} said no" if y["no"] else "Not yet", "mint" if took else "red" if y["no"] else "cyan" if got else "line"), ("Verified", stamp(done["happened_at"]) if done else "Not yet", "mint" if done else "cyan" if took else "line"))
        big = lambda t, who, tag, tone: v.box(d.stack(v.label(t), el("div", v.h(who.split(", ")[0]), v.muted(who.split(", ", 1)[1]) if ", " in who else ""), d.tag(tag, tone), style="gap:9px"), tone=tone)
        note = d.note(f"{holder} has it", "They said so themselves. " + (f"{done['from_whom']} heard them say it back." if done else "Nobody has heard them say it back yet."), "mint") if took else d.note(f"{name} can't take it", f"“{y['no']['words']}” It stays with {had}.", "red") if y["no"] else d.note(f"It's still {had.split(',')[0]}'s", f"Asking doesn't move it, and neither does a message that got there. It moves when {f1} takes it.", "red" if late else "warn")
        may = k.may_write("communication-event"); off = f"{f1} hasn't taken it yet" if not took else "Your job can read this and not change it" if not may else None
        read_back = d.btn("Record the read-back", open="read", off=off) if not done and not mine else ""
        takes = d.flex(d.do("I have it", f"/handoffs/{dutyId}/taken", "primary"), d.do("I can't take it", f"/handoffs/{dutyId}/no")) if mine and not took and not y["no"] and k.may_write("message") else ""
        main = d.panel("What's changing hands", d.stack(steps, v.cmp(big("Has it now", holder, "Answers for it", "mint"), big("Gave it up" if took and holder.split(",")[0] != had.split(",")[0] else "Asked to take it", had if took and holder.split(",")[0] != had.split(",")[0] else f"{name}, {to['seat']}" if to.get("seat") and to["seat"] != name else name, "Handed over" if took and holder.split(",")[0] != had.split(",")[0] else state[0], "cyan" if took else state[1])),
            v.cmp(d.field("What it is", ab.get("what") or "Something from a visit"), d.field("What they were told", b.get("words") or "Nothing written")), note, takes, read_back), f"Answer by {ab['due']}" if ab.get("due") and not took else "")
        t_ = lambda t: (lambda z: f"{z:%-I:%M %p}" if z.date() == x.now.date() else f"{z:%b %-d}")(datetime.fromisoformat(t))
        log = [(b["made_at"], "Asked", f"{sender} asked {name}", "cyan")] + ([(got, "It got to them", f"{f1} opened it", "cyan")] if got else []) + ([(took, "Taken", f"{name} said they have it", "mint")] if took else []) + ([(y["no"]["made_at"], "Turned down", y["no"]["words"], "red")] if y["no"] else []) + ([(done["happened_at"], "Read back", f"{done['from_whom']} heard it. {done['proof']}", "mint")] if done else [])
        again = f"/patients/{pid}/needs?line={ab['line'].split(':', 2)[2]}" if line and not took and not mine and line["state"] != "done" and k.may_open("CN01") and k.may_write("need-line") else ""
        side = j(d.panel("Contact log", d.stack(el("div", *[v.time(t_(t), h, u, tone) for t, h, u, tone in sorted(log, key=lambda e: e[0], reverse=True)]), v.steps([("Why them", b.get("why_them") or "Nobody wrote it down"), ("Answer by", ab.get("due") or "No time was set"), ("The work itself", ("Done" if line["state"] == "done" else line["by_when"]["words"]) if line else "Not on the needs list"), ("Where it stands", d.tag(*state))]))), v.muted(f"If you can't reach {f1}, ask someone else. It stays with {had} until somebody takes it.") if not took and not mine else "")
        read = d.dialog("read", "Record the read-back", d.form(f"/duties/{dutyId}/read-back", d.sub(ab.get("what") or "This work", f"{name} took it {stamp(took)}"), d.say("words", f"What {f1} said back to you", rows=3, need=True, hint="They say what they'll do and by when, in their own words."), save="I heard it")) if not off and not done and not mine else ""
        return k.desk("CL12", j(x.strip(d.tag(*state)), d.cols(1.65, 1, main, side)), title="Duty handoff", actions=[d.btn("Open the needs list", k.url("CN01", patientId=pid)) if k.may_open("CN01") else "", d.btn("Ask someone else", again, "primary" if y["no"] or late else "") if again else ""], dialogs=[x.records(), read], ctx=dict(patientId=pid))

    @k.change("/duties/<dutyId>/read-back", writes="communication-event")
    def record_a_read_back(dutyId):
        """Someone other than the person who took it heard them say it back. That's the check, and it can't come before they took it."""
        said = request.form.get("words", "").strip()[:500]
        with k.seen() as c:
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("duty:" + dutyId,)); y = duty(c, dutyId); at = k.now(c).isoformat()[:19]
            if not y: return k.refuse("A handoff", None, 404)
            if y["to"].get("person") == g.me["person_id"]: return k.refuse("Check your own handoff", y["pid"])
            if not y["b"].get("acknowledged_at"): return k.back("They haven't taken it yet, so there's nothing to read back.")
            if y["checked"]: return k.back(f"{y['checked']['from_whom']} already recorded it. Yours wasn't saved.")
            if not said: return k.back("Write what they said back to you.", box="words")
            key = "E" + uuid.uuid4().hex
            try:
                with c.transaction(): store.put(c, "communication-event", key, dict(event_id=key, thread=dutyId, stage="Verified", from_whom=me_(), to_whom=y["to"].get("name"), channel="Phone call between people, through the agency's number", carried_by="Not known", happened_at=at, heard_at=at, proof=f"“{said}”", ties=dict(patient=y["pid"], responsibility=y["about"].get("line")), kind_of_record="Office information"), y["pid"], why="Heard a handoff read back")
            except psycopg.errors.InsufficientPrivilege: return k.refuse("A handoff for a patient who isn't yours", y["pid"])
            k.note(c, "changed", "Recorded a read-back", y["pid"], duty=dutyId)
        return k.back("Saved. Somebody besides the one who took it has checked.")
