"""What somebody noticed or heard, on one list for the patient (HH-676, HH-688). One thing that's late or can't wait, and who decides (OP08).
A complaint or an incident, which only its owner and compliance can open, and the counts the governing body sees (HH-687).

Plain code finds the reports that are about the same thing, sets the time to answer by and says what isn't known. A person decides."""
import uuid
from datetime import datetime, timedelta
from urllib.parse import urlencode
import psycopg
from flask import g, redirect, request
from .. import field, people, store, words
from .. import line as patient_line
from ..messages import PROOFS, danger
from ..rules.library import NoRule, read
from ..ui import care as v, desk as d
from ..ui.html import el, j
from ..words import short_day
from ..engine.lines import many
from ..engine.chart_alerts import NURSES, handoff_key
from .needs import door, stamp

SAID = ["The patient", "Family or a caregiver", "I noticed it", "The doctor's office", "Somebody else"]
HOW = ["Phone", "In person", "Text", "Email", "Voicemail"]
DECIDED = {"now": "Step in now", "watch": "Keep watching", "none": "Nothing more is needed"}
RATE = {"impact": ("How bad could it get?", ["No harm", "Some harm", "Serious harm"]), "likely": ("How likely is that?", ["Not likely", "Could happen", "Likely"]), "undo": ("Can it be undone later?", ["Yes", "In part", "No"])}
PRIVATE = {"complaints": ("Complaint", "Compliance lead"), "incidents": ("Incident", "Quality lead")}
CLOCK = lambda t: f"{int(t[11:13]) % 12 or 12}:{t[14:16]} {'AM' if t[11:13] < '12' else 'PM'}"

def when(t, today):
    """A time by itself today, and the date with it on any other day."""
    t = str(t or ""); return "No date" if not t else CLOCK(t) if t[:10] == today and len(t) > 12 else short_day(t[:10])
def span(m):
    m = int(abs(m)); return f"{m} min" if m < 60 else f"{m // 60} h {m % 60} min" if m < 1440 else many(m // 1440, "day")
def who(o): return f"{o['name']}, {o['role']}" if o and o.get("name") else (o or {}).get("role") or "Nobody"

def above(c, branch, but=()):
    """Who hears next when nobody answers: the branch's manager, then the director of nursing, then the administrator."""
    l = c.execute("select person_id id, name, role from person where kind = 'person' and active and (role in ('Patient care manager', 'Branch manager') and branch = %s or role in ('Director of nursing', 'Administrator')) order by array_position(array['Patient care manager','Branch manager','Director of nursing','Administrator'], role), person_id", (branch,)).fetchall()
    return [x for x in l if x["id"] not in but]

def routes(app, k):
    k.live.add("CNS", path="", needs=["patients"], only=None, find=None); k.live.made["CNS"].update(title="Concerns", area="Operations", edition="desktop", role="Care manager", purpose="Everything the team or the family raised, with who has each one and when it has to be answered.", rule="One concern holds every report about the same thing. A named person has it the same day.")
    k.live.add("CSE", path="", needs=["patients"], only=None, find=None); k.live.made["CSE"].update(title="Complaints and incidents", area="Operations", edition="desktop", role="Compliance lead", purpose="One private case for each complaint or incident, and the counts for the governing body.", rule="Only a case's owner and compliance can open it.")

    def heads(c, pids): return {r["patient_id"]: r for r in c.execute("select patient_id, branch, (body->>'first') || ' ' || (body->>'last') as name from record where source = 'patients' and patient_id = any(%s)", (list(pids),))}
    def roll(c, gone=False):
        """Patients to pick from, last name first: the ones on service, or everyone who ever was."""
        here = {r["id"] for r in people.roster(c) if gone or r["status"] in people.HERE}; return [r for r in c.execute("select patient_id, (body->>'last') || ', ' || (body->>'first') as n from record where source = 'patients' order by 2").fetchall() if r["patient_id"] in here or not here]
    def flag(b): return d.tag({"open": "Open", "overdue": "Late", "closed": "Answered"}[b["state"]], {"open": "warn", "overdue": "red", "closed": "mint"}[b["state"]])
    def go(key): return "/operations/escalations/" + key

    # ---- The list

    @k.screen("CNS", path="/operations/concerns")
    def listing():
        k.fresh(); a = request.args; pid, old = a.get("patient", ""), a.get("show") == "answered"
        with k.seen() as c:
            now = k.now(c); today = now.date().isoformat(); every = [r["body"] for r in store.worked(c, "concern", pid or None)]; l = sorted((b for b in every if (b["state"] == "closed") == old), key=lambda b: (b["state"] != "overdue", b["due"] or "") if not old else [-ord(x) for x in b["last_at"]]); H = heads(c, {b["patient"] for b in l[:120]} | {pid}); k.note(c, "read", "Concerns", pid or None, open=len(l))
            sick = [dict(id=r["patient_id"], name=r["n"]) for r in roll(c)] if k.may_write("concern-report") else []
        Q = lambda **n: "/operations/concerns?" + urlencode({y: z for y, z in {"patient": pid, "show": a.get("show", ""), **n}.items() if z}); name = H.get(pid, {}).get("name", pid)
        rows = [d.R(d.sub(f"“{b['words'].rstrip('.')}”", (b["where"] + " · " if b["where"] else "") + ("from " + (b["reports"][0]["said_by"] or b["reports"][0]["role"] or "the team").lower())), H.get(b["patient"], {}).get("name", b["patient"]), who(b["owner"]), when(b["due"], today) if not old else when((b["closed"] or {}).get("at"), today), str(len(b["reports"])), flag(b), href=go(b["concern"])) for b in l[:120]]
        late = sum(b["state"] == "overdue" for b in every); live = [b for b in every if b["state"] != "closed"]; same = [b for b in live if len(b["reports"]) > 1]
        form = d.form("/operations/concerns", d.say("patient", "Patient", options=[("", "Choose")] + [(p["id"], p["name"]) for p in sick], value=pid, need=True) if not pid else d.txt(f"About {name}"), d.say("said_by", "Who said it?", options=[("", "Choose")] + SAID, need=True), d.say("how", "How did it reach you?", options=HOW), d.say("words", "What they said, in their own words", rows=4, need=True), save="Put it on the list", **({"patient": pid} if pid else {})) if sick or pid and k.may_write("concern-report") else ""
        return k.desk("CNS", j(d.stats(("Open", str(len(live)), "Somebody has to answer", "cyan"), ("Late", str(late), "Past the time to answer", "red" if late else ""), ("Said more than once", str(len(same)), "Joined into one", ""), ("Answered", str(len(every) - len(live)), "Kept in the chart", "mint")),
            d.flush((f"{name}'s concerns" if pid else "Every concern") if not old else "Answered", d.table(["What was said", "Patient", "Who has it", "Answered" if old else "Answer by", "Reports", ""], rows, empty="Nobody has raised anything that's still open."), f"{len(l):,}" + (" · the first 120 show" if len(l) > 120 else ""))),
            title=f"{name}: concerns" if pid else None, actions=[d.btn("Still open" if old else "Answered ones", Q(show="" if old else "answered")), d.btn("Everybody's", Q(patient="")) if pid else "", d.btn("Write one down", tone="primary", open="new") if form else ""], dialogs=[d.dialog("new", "What did somebody say or notice?", form)] if form else [], ctx=dict(patientId=pid) if pid else None)

    @k.change("/operations/concerns", writes="concern-report")
    def raise_it():
        f = request.form; pid, t = f.get("patient", ""), " ".join(f.get("words", "").split())[:2000]
        if not t: return k.back("Write down what they said first.")
        with k.seen() as c:
            if not store.get(c, "patients", pid): return k.refuse("Writing down a concern", pid, 404)
            now = k.now(c).isoformat()[:19]; key = store.new_key("concern", pid)
            store.put(c, "concern-report", key, {"patient": pid, "visit": None, "words": t, "said_by": {"I noticed it": None}.get(f.get("said_by"), f.get("said_by") if f.get("said_by") in SAID else None), "taken_by": g.me["person_id"], "role": g.me["role"], "at": now, "how": f.get("how") if f.get("how") in HOW else "Phone"}, pid, why="Something was raised"); k.note(c, "changed", "A concern", pid)
        k.fresh()
        with k.seen() as c: b = next((r["body"] for r in store.worked(c, "concern", pid) if any(x["key"] == key for x in r["body"]["reports"])), None)
        return k.back(f"{who(b['owner'])} has it, and answers by {when(b['due'], now[:10])}." + (f" It joined {many(len(b['reports']) - 1, 'other report')} about the same thing." if len(b["reports"]) > 1 else ""), to=go(b["concern"])) if b else k.back("Written down.")

    # ---- OP08, one thing that's late or can't wait

    def find(c, eid):
        """A concern, or a line off the needs list, as the same few facts. None when it isn't there or isn't theirs to see."""
        if ":need:concern:" in eid: eid = eid.split(":need:concern:", 1)[1]
        r = c.execute("select record_key key, body from worked_out where record_key = %s and source in ('concern', 'need-line')", (eid,)).fetchone()
        if not r: return None
        b, now = r["body"], k.now(c); line = "line_id" in b; pid = b["patient"]
        due = str(b["by_when"]["at"] or "") if line else str(b["due"] or ""); due = due and (due if len(due) > 10 else due + "T23:59")
        a = b.get("chart_alert") or {}
        what = b["what"] if line else a.get("title") or b["where"] or (f"A concern about {b['what'][0]}" if b["what"] else "A concern")
        closes = b["closed_by"]["needs"] if line else a.get("closes") or "What was found and what was done"
        return dict(id=eid, line=line, b=b, pid=pid, due=due or None, late=bool(due and now.isoformat()[:16] > due),
                    over=b["state"] in ("done", "closed"), owner=b["from_whom"] if line else b["owner"],
                    what=what, closes=closes, now=now, today=now.date().isoformat())

    def first(c, ctx):
        """The one that's waited longest: a concern somebody called urgent, then any late concern, then the latest line."""
        if ctx.get("eid"): return ctx
        l = sorted((r["body"] for r in store.worked(c, "concern") if r["body"]["state"] != "closed"), key=lambda b: (not b["urgent"], b["due"] or "9")) 
        if l: return dict(eid=l[0]["concern"])
        r = c.execute("select record_key key from worked_out where source = 'need-line' and body->>'state' = 'overdue' order by body->>'sort' limit 1").fetchone(); return r and dict(eid=r["key"])

    def reviews(c, x):
        """Who was asked to look, and what they decided."""
        l = store.find(c, "message", x["pid"]) if k.may("message") else c.execute("select record_key key, patient_id, body from record where source = 'message' and patient_id = %s", (x["pid"],)).fetchall()
        l = [r for r in l if (r["body"].get("about") or {}).get("kind") == "Review" and r["body"]["about"].get("item") == x["id"]]; said = {r["body"]["about"]["answers"]: r["body"] for r in l if r["body"]["about"].get("answers")}
        return sorted(({**r["body"], "key": r["key"], "answer": said.get(r["key"])} for r in l if not r["body"]["about"].get("answers")), key=lambda m: m["made_at"])

    def room(c, o, day):
        """How much is already on the person who has it."""
        if not (o or {}).get("person"): return "Nobody has it"
        n = c.execute("select count(*) n from record where source = 'visits' and body->>'staff_id' = %s and body->>'date' = %s and body->>'status' <> 'missed'", (o["person"], day)).fetchone()["n"]; w = c.execute("select count(*) n from worked_out where source = 'need-line' and body->'from_whom'->>'person' = %s and body->>'state' in ('overdue', 'due soon')", (o["person"],)).fetchone()["n"]
        return f"{many(n, 'visit')} today, {w} due" if n else f"No visits, {w} due"

    @k.screen("OP08", needs=["patients"], path="/operations/escalations/<eid>", find=first)
    def escalation(eid):
        k.fresh()
        with k.seen() as c:
            x = find(c, eid)
            if not x: return k.refuse("Escalation", None, 404)
            b, pid, now, today, me = x["b"], x["pid"], x["now"], x["today"], g.me; h = heads(c, [pid]).get(pid) or dict(name=pid, branch=me["branch"]); names = k.names(c); R = reviews(c, x); ask = R[-1] if R else None; said = ask and ask["answer"]; owner = x["owner"] or {}; cap = room(c, owner, today); up = above(c, h["branch"], {owner.get("person")}); mates = field.team(c, people.record_rows(c, pid), names) if k.may_write("concern-work") and not x["line"] else []; k.note(c, "read", "An escalation", pid, item=x["id"])
            hist = [r for r in store.history(c, "need-line", x["id"]) if r["body"].get("from_whom") or r["body"].get("whats_in_the_way")] if x["line"] else []; other = [r["body"] for r in store.worked(c, "concern", pid) if r["body"]["state"] != "closed" and r["key"] != x["id"]] if not x["line"] else []
        alert = b.get("chart_alert") or {}
        mine = not x["over"] and k.may_write("concern-work") and not x["line"] and not alert.get("emergency")
        # what happened, oldest first
        if x["line"]:
            acts = [(b["sort"][:10] if b.get("sort") else "", b["why"], "FAITH put it on the needs list", "cyan")] + [(str(r["known_at"].isoformat())[:16], f"{r['name'] or 'Somebody'} {'handed it to ' + who(r['body']['from_whom']) if r['body'].get('from_whom') else 'said what is in the way'}", r["body"].get("whats_in_the_way") or "", "cyan") for r in hist]
        else: acts = [(r["at"], f"“{r['words'].rstrip('.')}”", " · ".join(y for y in (r["said_by"], names.get(r["taken_by"]) and f"written down by {names[r['taken_by']]}" + (f", {r['role']}" if r["role"] else ""), None if r["taken_by"] else r["role"], r["how"]) if y), "cyan") for r in b["reports"]] + [(n["at"], n["words"], f"{names.get(n['by'], 'Somebody')} wrote this", "mint") for n in b["notes"]]
        acts += [(m["made_at"], f"{m['about'].get('sent_by_name', 'Somebody')} asked {m['to']['name']} to decide", m["about"]["purpose"], "violet") for m in R] + [(m["answer"]["made_at"], f"{m['answer']['about'].get('sent_by_name', 'Somebody')}: {DECIDED.get(m['answer']['about'].get('decided'), 'answered')}", m["answer"]["words"], "mint") for m in R if m["answer"]]
        if not x["line"] and b["closed"]: acts.append((str(b["closed"]["at"]), "Answered", f"{b['closed']['words']}" + (f" · {names[b['closed']['by']]}" if names.get(b["closed"]["by"]) else ""), "mint"))
        acts = sorted(acts, key=lambda t: str(t[0])); unanswered = not x["over"] and (x["line"] or not b["notes"]); start = str(acts[0][0]) if acts else None
        gone = f" · {span((now - datetime.fromisoformat(start[:16] if len(start) > 10 else start + 'T00:00')).total_seconds() / 60)} so far" if start and not x["over"] else ""
        steps = [v.step(when(t, today), h1, u, tone, 68) for t, h1, u, tone in acts]
        if unanswered: steps.append(v.step(when(now.isoformat()[:16], today), "Look for an answer that didn't get written down" if not x["line"] else b["whats_in_the_way"], "Nothing in the chart says anybody has answered this" if not x["line"] else f"{who(owner)} has it", "warn", 68))
        state = d.tag("Answered" if x["over"] else "Late" if x["late"] else "Look into it", "mint" if x["over"] else "red" if x["late"] else "warn")
        doubt = "" if x["over"] else d.note("Uncertainty remains", ("An empty chart doesn't prove nobody called back. Ask " + (owner.get("name") or "the person who has it") + " before you treat it as missed.") if not x["line"] else "FAITH only knows what's in the chart. If this was done and not written down, it still shows here.", "warn")
        # one concern: what belongs with it, and what doesn't
        apart = d.stack(*[d.between(d.sub(f"“{r['words'].rstrip('.')}”", when(r["at"], today)), d.do("This isn't the same thing", "/operations/concerns/apart", concern=x["id"], report=r["key"])) for r in b["reports"][1:] if r["how"] != "Charted at a visit"], *[d.between(d.sub(f"“{o['words'].rstrip('.')}”", f"{who(o['owner'])} · {when(o['opened_at'], today)}"), d.do("Join it to this one", "/operations/concerns/join", concern=x["id"], report=o["reports"][0]["key"])) for o in other if not o.get('chart_alert')]) if mine and not b.get('chart_alert') and (len(b["reports"]) > 1 or other) else ""
        emergency = (b.get("chart_alert") or {}).get("kind") == "chart-emergency"
        if emergency and not x["over"]:
            if alert.get("emergency"):
                doubt = d.btn("Follow the emergency", "/emergencies/" + alert["emergency"], "primary")
            elif g.me["role"] in NURSES and k.may_write("emergency"):
                doubt = d.stack(d.note("Care manager to verify immediately",
                                       "No handoff is recorded. Confirm this report is current before starting the simulated emergency response.", "red"),
                                d.form(go(x["id"]) + "/call-now", save="Current emergency · alert the on-call team", document=alert["document"]))
        why_over = d.say("proof", "What establishes the outcome?", options=[("", "Choose"), *PROOFS.items(),
                         ("not one", "I spoke with them and established it was not an emergency")], need=True) if emergency else ""
        answer = d.form(go(x["id"]) + "/answer", why_over, d.say("words", "What you found and what you did", rows=3, need=True),
                        d.say("told", "Who did you tell?", options=[("", "Choose"), "The patient", "The family", "The doctor", "The person who raised it", "Nobody yet"], need=True),
                        save="Answer it") if not b.get("chart_alert") or me["role"] in NURSES else d.txt("A nurse must document the outcome.")
        settle = d.panel("What was found", d.stack(answer, d.form(go(x["id"]) + "/note", d.say("words", "Or leave a note and keep it open", need=True), save="Save the note", tone="")),
                         d.tag("Yours" if owner.get("person") == me["person_id"] else who(owner).split(",")[0], "cyan")) if mine else ""
        rev = ask and (d.tag(DECIDED.get(said["about"].get("decided"), "Answered"), "mint") if said else d.tag("No answer in time", "red") if now.isoformat()[:16] > ask["about"]["due_at"] else d.tag("Awaiting review", "violet")); backup = ask and ask["about"].get("backup") or None; can = ask and not said and not x["over"] and (ask["to"].get("person") == me["person_id"] or backup and backup["person"] == me["person_id"] and now.isoformat()[:16] > ask["about"]["due_at"])
        review = d.panel("Independent review", d.stack(d.row(f"{ask['to']['name']}, {ask['to']['role']}", rev), d.txt(f"“{said['words']}” · {said['about'].get('sent_by_name')}") if said and said["words"] else "", d.form(go(x["id"]) + "/decide", *[d.say(n, q, options=[("", "Choose")] + o, need=True) for n, (q, o) in RATE.items()], d.say("decided", "What should happen?", options=[("", "Choose")] + list(DECIDED.items()), need=True), d.say("words", "Why", rows=2, need=True), save="Send your decision", review=ask["key"]) if can else "") if ask else d.row("Nobody has been asked yet", d.tag("Not asked", "mute")))
        r = (said or {}).get("about") or {}; mins = x["due"] and (datetime.fromisoformat(x["due"][:16]) - now).total_seconds() / 60; urgent = not x["line"] and b["urgent"]; next_ = next((m for m in up if not ask or m["id"] != ask["to"].get("person")), None)
        left = "It's answered" if x["over"] else "No time is set" if mins is None else f"{span(mins)} past" if mins < 0 else span(mins)
        impact = r.get("impact") or (f"They named {urgent[0]}" if urgent else {"claim": "The claim", "visits": "The next visit", "start": "Starting care"}.get(b.get("step"), "Nobody has said") if x["line"] else "Nobody has said")
        side = d.panel("Interruption decision", d.stack(d.rows([("Potential impact", impact), ("Likelihood", r.get("likely") or "Nobody has said"), ("Time remaining", d.u(left, "red" if mins is not None and mins < 0 and not x["over"] else "")), ("Reversibility", {"Yes": "It can be undone", "In part": "Only in part", "No": "It can't be undone"}.get(r.get("undo"), "Nobody has said")), ("Owner capacity", cap), ("Escalation route", up[0]["name"] if up else "Nobody is above them")]), d.field("Purpose", ask["about"]["purpose"] if ask else f"Settle {b['what'][0].lower() + b['what'][1:] if x['line'] else 'what they raised'}"), d.field("Backup if unanswered", f"{(backup or {}).get('name') or 'Nobody'} · {when(ask['about']['due_at'], today)}" if ask else f"{next_['name']}, {next_['role']}" if next_ else "Nobody"),
            d.note("Follow through", f"It closes with this: {x['closes'][0].lower() + x['closes'][1:]}.")), "FAITH's own time limits" if not x["line"] else b["by_when"]["words"])
        proof = d.dialog("proof", "Everything behind this", d.table(["What it says", "Where it came from", ""], [[d.sub(f"“{r['words'].rstrip('.')}”", when(r["at"], today)), r["how"] + (" · " + r["document"] if r.get("document") else ""), d.link("Open it", u) if (u := (door(k, pid, ["documents", r["document"]]) if r.get("document") else door(k, pid, ["visits", r["visit"]]) if r["visit"] else f"/patients/{pid}?tab=records&show={'after-hours-calls' if r['key'].startswith('after-hours') else 'patient-messages'}" if k.may("after-hours-calls" if r["key"].startswith("after-hours") else "patient-messages") and not r["taken_by"] else None)) else ""] for r in b["reports"]] if not x["line"] else [[d.sub(b["what"], b["why"]), ", ".join(b["source_checked"]), d.link("Open it", door(k, pid, b["record"])) if b["record"] else ""]]), d.flex(d.btn("Open the chart", f"/patients/{pid}"), d.btn("Open the needs list", (k.url("CN01", patientId=pid) or f"/patients/{pid}") + (f"?line={x['id'].split(':need:')[-1]}" if x["line"] else ""))))
        route = d.dialog("route", "Who should decide?", d.form(go(x["id"]) + "/review", d.say("to", "Reviewer", options=[("", "Choose")] + [(m["id"], f"{m['name']}, {m['role']}") for m in up if m["id"] != me["person_id"]], need=True), d.say("purpose", "What do you need them to decide?", rows=2, need=True), d.say("within", "Answer within", options=[("30", "30 minutes"), ("60", "One hour"), ("240", "Four hours"), ("day", "The end of the day")]), d.txt("It shows in their work list in FAITH. If they don't answer in time, the next person up can decide it."), save="Send it")) if up and k.may_write("message") and not x["over"] else ""
        hand = d.dialog("hand", "Who should have this?", d.form(go(x["id"]) + "/owner", d.say("to", "Person", options=[("", "Choose")] + ([(me["person_id"], f"Me, {me['role']}")] if owner.get("person") != me["person_id"] else []) + [(m["id"], f"{m['name']}, {m['role']}") for m in {m["id"]: m for m in [*mates, *up] if m["id"] and m["id"] not in (me["person_id"], owner.get("person")) and m["role"] != "AIDE"}.values()], need=True), save="Give it to them")) if mine else ""
        head = d.sub(f"{h['name']} · {pid}{gone}", f"{who(owner)} has it" + (f" · {many(len(b['reports']), 'report')}" if not x["line"] else ""))
        return k.desk("OP08", d.cols(1.34, 1, j(d.panel(x["what"], d.stack(d.between(head, state), d.wrap("", *steps), doubt), f"{'The same thing came up before' if not x['line'] and b['again'] else 'Every step so far'}"), review, settle, d.panel("Is it the same thing?", apart, "A person decides") if apart else ""), side),
            actions=[d.btn("All concerns", "/operations/concerns"), d.btn("Give it to somebody", open="hand") if hand else "", d.btn("Inspect evidence", open="proof"), d.btn("Route to reviewer", tone="primary", open="route", off=None if route else "It's already answered" if x["over"] else "There's nobody above you to send it to" if not up else "Your job can't send this on")],
            dialogs=[y for y in (proof, route, hand) if y], ctx=dict(patientId=pid, eid=x["id"], case=pid))

    def on(eid, what, f, need="concern-work"):
        """Opens one concern or line, does one thing to it and goes back."""
        with k.seen() as c:
            x = find(c, eid)
            if not x or need == "concern-work" and x["line"]: return k.refuse(what, x and x["pid"], 404)
            if x["over"]: return k.back("That one's already answered.")
            if (x["b"].get("chart_alert") or {}).get("emergency"):
                return k.back("Use the emergency record to document the outcome.")
            try:
                with c.transaction(): m = f(c, x)
            except psycopg.errors.InsufficientPrivilege: return k.back("Your job can't change this one.")
            if not m: return k.refuse(what, x["pid"], 404)
            k.note(c, "changed", what, x["pid"], item=x["id"])
        return k.back(m)

    def text(name="words", n=1000): return " ".join(request.form.get(name, "").split())[:n]

    @k.change("/operations/escalations/<eid>/call-now", writes="emergency")
    def call_now(eid):
        """A clinician confirms this is current before any simulated contact.
        The existing emergency route grants the responders access to that one
        emergency. Being on call alone never grants patient chart access.
        """
        if g.me["role"] not in NURSES: return k.refuse("Confirm an emergency")
        k.fresh()
        with k.seen() as c:
            x = find(c, eid)
            alert = x and x["b"].get("chart_alert")
            if not alert or alert["kind"] != "chart-emergency" or alert["document"] != request.form.get("document"):
                return k.refuse("A charted emergency", None, 404)
            if x["over"]: return k.back("That one is already answered.")
            words_ = x["b"]["words"]
            k.note(c, "changed", "Confirmed a current charted emergency", x["pid"], item=eid)
        key = patient_line.emergency(k.s, x["pid"], handoff_key(x["id"]), words_, danger(words_), by=g.me["signed_in"])
        return k.back("The emergency record shows who was called. A call alone does not prove help arrived.", to="/emergencies/" + key)

    def tell(c, x, to, about, words_): now = k.now(c); return store.put(c, "message", "M" + uuid.uuid4().hex, dict(about=dict(kind="Review", item=x["id"], patient=x["pid"], what=x["what"], sent_by=g.me["person_id"], sent_by_name=g.me["name"], **about), to=dict(person=to["id"], name=to["name"], role=to["role"]), words=words_, made_at=now.isoformat()[:19]), x["pid"], why="A review")

    @k.change("/operations/escalations/<eid>/review", writes="message")
    def send_review(eid):
        def f(c, x):
            to = next((m for m in above(c, heads(c, [x["pid"]])[x["pid"]]["branch"], {g.me["person_id"]}) if m["id"] == request.form.get("to")), None)
            if not to: return "Pick somebody from the list."
            if not text("purpose"): return "Say what you need them to decide."
            now = k.now(c); w = request.form.get("within"); due = (now + timedelta(minutes=int(w))).isoformat()[:16] if w in ("30", "60", "240") else now.date().isoformat() + "T23:59"; l = above(c, heads(c, [x["pid"]])[x["pid"]]["branch"], {g.me["person_id"]}); i = next(i for i, m in enumerate(l) if m["id"] == to["id"]); up = next(iter(l[i + 1:] + l[:i][::-1]), None)          # the next one up, or the one below when there's nobody higher
            tell(c, x, to, dict(purpose=text("purpose", 300), due_at=due, backup=up and dict(person=up["id"], name=up["name"], role=up["role"])), text("purpose", 300)); return f"{to['name']} has until {when(due, now.date().isoformat())}." + (f" After that, {up['name']} can decide it." if up else "")
        return on(eid, "A review", f, "message")

    @k.change("/operations/escalations/<eid>/decide")
    def decide(eid):
        def f(c, x):
            m = next((m for m in reviews(c, x) if m["key"] == request.form.get("review")), None); late = m and k.now(c).isoformat()[:16] > m["about"]["due_at"]; back = (m or {}).get("about", {}).get("backup") or {}
            if not m or g.me["person_id"] != m["to"].get("person") and not (late and back.get("person") == g.me["person_id"]): return None
            if m["answer"]: return "Somebody already decided this one."
            a = {n: request.form.get(n) for n in RATE}
            if request.form.get("decided") not in DECIDED or any(a[n] not in o for n, (q, o) in RATE.items()) or not text(): return "Answer each question, and say why."
            tell(c, x, dict(id=m["about"]["sent_by"], name=m["about"]["sent_by_name"], role=""), dict(answers=m["key"], decided=request.form["decided"], **a), text()); return f"{m['about']['sent_by_name']} sees what you decided."
        return on(eid, "A review's answer", f, "message")

    @k.change("/operations/escalations/<eid>/answer", writes="concern-work")
    def answer(eid):
        def f(c, x):
            t, told = text(), request.form.get("told", "")
            if not t: return "Write down what you found first."
            review = {}
            if alert := x["b"].get("chart_alert"):
                if g.me["role"] not in NURSES: return "A nurse must document the outcome."
                review["chart_review"] = dict(role=g.me["role"], document=alert["document"])
                if alert["kind"] == "chart-emergency":
                    proof = request.form.get("proof")
                    reason = "A nurse spoke with them and established it was not an emergency" if proof == "not one" else PROOFS.get(proof)
                    if not reason: return "Document how you know help arrived or how you ruled it out."
                    review["chart_review"]["outcome"] = proof
                    t = reason + ". " + t
            store.put(c, "concern-work", x["id"], dict(closed_at=k.now(c).isoformat()[:19], closed_by=g.me["person_id"], did=t + (f" Told {told[0].lower() + told[1:]}." if told and told != "Nobody yet" else " Nobody has been told yet." if told else ""), **review), x["pid"], why="A concern was answered"); return "Answered. It shows on the next visit's brief, and it stays in the chart."
        return on(eid, "A concern", f)

    @k.change("/operations/escalations/<eid>/note", writes="concern-work")
    def leave_note(eid):
        def f(c, x):
            if not text(): return "Write the note first."
            store.put(c, "concern-work", x["id"], dict(notes=list(x["b"]["notes"] or []) + [dict(at=k.now(c).isoformat()[:19], by=g.me["person_id"], words=text())]), x["pid"], why="A note on a concern"); return "Saved. It's still open."
        return on(eid, "A concern", f)

    @k.change("/operations/escalations/<eid>/owner", writes="concern-work")
    def give(eid):
        def f(c, x):
            r = c.execute("select person_id id, name, role from person where person_id = %s and active and kind = 'person'", (request.form.get("to"),)).fetchone(); ok = r and (r["id"] == g.me["person_id"] or r["id"] in {m["id"] for m in [*field.team(c, people.record_rows(c, x["pid"]), k.names(c)), *above(c, heads(c, [x["pid"]])[x["pid"]]["branch"])]})
            if not ok: return "Pick somebody on this patient's care, or a manager."
            if x["b"].get("chart_alert") and r["role"] not in NURSES: return "Choose a nurse to review this charted change."
            store.put(c, "concern-work", x["id"], dict(owner=r["id"]), x["pid"], why="Who has a concern"); return "It's yours." if r["id"] == g.me["person_id"] else f"{r['name']} has it now. It's on their needs list."
        return on(eid, "Who has a concern", f)

    @k.change("/operations/concerns/<did>", writes="concern-work")
    def sort_out(did):
        """A person says two reports are about the same thing, or that they aren't. FAITH's own guess gives way."""
        if did not in ("apart", "join"): return k.refuse("A concern", None, 404)
        def f(c, x):
            key = request.form.get("report", ""); every = [b for r in store.worked(c, "concern", x["pid"]) for b in r["body"]["reports"]]
            if x["b"].get("chart_alert") or any(r["key"] == key and r.get("document") for r in every):
                return "A charted change needs its own review."
            if not any(r["key"] == key for r in every): return None
            store.put(c, "concern-work", f"{x['pid']}:{key}", dict(apart_from=x["id"], joins=None) if did == "apart" else dict(joins=x["id"], apart_from=None), x["pid"], why="Whether two reports are the same thing"); return "It's a concern of its own now." if did == "apart" else "Joined. There's one concern now, with every report in it."
        return on(request.form.get("concern", ""), "A concern", f)

    # ---- Complaints and incidents (HH-687)

    def due_by(c, opened):
        try: return read(c).due("case-answer", opened).date().isoformat()
        except NoRule: return None

    def cases(c):
        """Every case this person may open. The database decides which ones those are."""
        l = [dict(r["body"], id=r["record_key"], source=r["source"], pid=r["patient_id"], branch=r["body"].get("branch") or r["branch"]) for r in c.execute("select source, record_key, patient_id, branch, body from record where source in ('complaints', 'incidents')")]
        for x in l: x["due"] = x.get("due") or due_by(c, x["opened"])
        return sorted(l, key=lambda x: (bool(x.get("closed")), x["opened"] if not x.get("closed") else "", [-ord(ch) for ch in x["opened"]]))

    @k.screen("CSE", path="/operations/cases")
    def case_list():
        k.fresh(whole=True); full = k.may("case-pattern"); own = k.may("complaints") or k.may("incidents"); a = request.args
        with k.seen() as c:
            now = k.now(c); today = now.date().isoformat(); l = cases(c); H = heads(c, {x["pid"] for x in l if x["pid"]}); pat = sorted((r["body"] for r in store.worked(c, "case-pattern")), key=lambda b: (-b["count"], b["what"])) if full else []; met = c.execute("select body from record where source = 'quality-and-board-meetings' and body->>'date' >= %s order by body->>'date' limit 1", (today,)).fetchone() if full and k.may("quality-and-board-meetings") else None
            sick = [(r["patient_id"], r["n"]) for r in roll(c, True)] if k.may_write("complaints") or k.may_write("incidents") else []; k.note(c, "read", "Complaints and incidents", cases=len(l), patterns=len(pat))
        shown = [x for x in l if bool(x.get("closed")) == (a.get("show") == "closed")]; live = [x for x in l if not x.get("closed")]; months = sorted({m for b in pat for m in b["months"]})[-6:]; mon = lambda m: datetime.fromisoformat(m + "-01").strftime("%b")
        mine = d.flush("Closed cases" if a.get("show") == "closed" else "Open cases" if own else "Cases you have", d.table(["Case", "Patient", "Who has it", "Due", ""], [d.R(d.sub(x["what"], f"{PRIVATE[x['source']][0]} · {x['id']} · opened {short_day(x['opened'])}"), H.get(x["pid"], {}).get("name", x["pid"] or "No patient"), x.get("owner_name") or x["owner"], short_day(x["due"]) if x["due"] else "Not set", d.tag("Closed", "mint") if x.get("closed") else d.tag("Late", "red") if x["due"] and x["due"] < today else d.tag("Open", "warn"), href=f"/operations/cases/{x['id']}") for x in shown[:80]], empty="No case is yours to open." if not own else "Nothing here."), d.tag("Private", "violet"))
        head = ["What happened", "Branch"] + [mon(m) for m in months] + ["All", "Still open"]; counts = d.flush("Patterns", d.table(head, [[d.sub(b["what"], PRIVATE[b["kind"]][0]), b["branch"] or "None", *[str(b["months"].get(m, 0) or "–").replace("–", "0") for m in months], str(b["count"]), str(b["open"])] for b in pat], empty="No complaint or incident is on file."), "Counts only. No name and no case number") if full else ""
        rep = d.dialog("report", "Report a complaint or an incident", d.form("/operations/cases", d.say("source", "Which is it?", options=[("", "Choose"), ("complaints", "A complaint: somebody is unhappy with their care"), ("incidents", "An incident: something went wrong or nearly did")], need=True), d.say("patient", "Patient", options=[("", "Choose")] + sick, need=True), d.say("date", "What day did it happen?", "date", today, need=True), d.say("what", "In a few words", need=True), d.say("words", "What happened, in their words or yours", rows=4, need=True), d.note("Private", "Once you send it, only the person who has the case and the compliance lead can open it. You won't see it again either.", "violet"), save="Open a private case")) if sick else ""
        board = d.dialog("board", "Send the counts to the governing body", d.form("/operations/cases/board", d.say("date", "Meeting date", "date", (met or {}).get("body", {}).get("date", ""), need=True), d.say("looked_at", "What they should look at", rows=2, need=True), d.txt("Only the counts go. No name and no case number."), save="Put it on the agenda")) if full and k.may_write("quality-and-board-meetings") else ""
        return k.desk("CSE", j(d.stats(("Open", str(len(live)), "That you can open" if not own else "Somebody has to answer", "cyan"), ("Late", str(sum(bool(x["due"]) and x["due"] < today for x in live)), "Past the due date", "red"), ("Closed", str(len(l) - len(live)), "Kept on file", "mint"), ("Kinds", str(len(pat)) if full else "Not shown", "By what happened and where" if full else "The people who run the agency see these", "")), mine, counts),
            actions=[d.btn("Open ones" if a.get("show") == "closed" else "Closed ones", "/operations/cases" + ("" if a.get("show") == "closed" else "?show=closed")), d.btn("Send to the governing body", open="board") if board else "", d.btn("Report one", tone="primary", open="report") if rep else ""], dialogs=[y for y in (rep, board) if y])

    @k.change("/operations/cases", writes=["complaints", "incidents"])
    def report_case():
        f = request.form; s = f.get("source"); pid = f.get("patient", "")
        if s not in PRIVATE or not k.may_write(s): return k.back("Say whether it's a complaint or an incident.")
        if not text("what", 80) or not text(): return k.back("Say what happened first.")
        with k.seen() as c:
            h = store.get(c, "patients", pid); now = k.now(c); today = now.date().isoformat()
            if not h: return k.refuse("Reporting a case", pid, 404)
            day = f.get("date", ""); day = day if day <= today and len(day) == 10 else today; o = c.execute("select person_id id, name from person where role = %s and active and kind = 'person' order by person_id limit 1", (PRIVATE[s][1],)).fetchone(); key = store.new_key("COM" if s == "complaints" else "INC", pid)
            due = due_by(c, today); store.put(c, s, key, dict(case_id=key, patient_id=pid, branch=h["branch"], date=day, opened=today, closed=None, what=text("what", 80), words=text(n=4000), owner=PRIVATE[s][1], reported_by=g.me["person_id"], due=due, **(dict(owner_person=o["id"], owner_name=o["name"]) if o else {})), pid, why="A private case was opened"); k.note(c, "changed", "Opened a private case", pid)
        return k.back(f"Sent. {(o or {}).get('name') or 'The ' + PRIVATE[s][1].lower()} has it" + (f", and answers by {short_day(due)}." if due else "."))

    @k.change("/operations/cases/board", writes="quality-and-board-meetings", only=None)
    def to_board():
        if not k.may("case-pattern"): return k.refuse("The governing body's agenda", None)
        if not text("looked_at"): return k.back("Say what they should look at.")
        with k.seen() as c: store.put(c, "quality-and-board-meetings", store.new_key("meeting"), dict(date=request.form.get("date"), meeting="Governing body and quality program", looked_at=text("looked_at", 300), owner=g.me["role"], decided=None, counts=[{y: b[y] for y in ("kind", "what", "branch", "count", "open")} for r in store.worked(c, "case-pattern") for b in [r["body"]]]), why="For the governing body"); k.note(c, "changed", "Put counts on the governing body's agenda")
        return k.back(f"It's on the agenda for {short_day(request.form.get('date'))}, with the counts and no names.")

    def one(c, cid): return next((x for x in cases(c) if x["id"] == cid), None)

    @app.get("/operations/cases/<cid>")
    def one_case(cid):
        if not getattr(g, "me", None): return redirect("/sign-in")
        with k.seen() as c:
            x = one(c, cid)
            if not x: return k.refuse("A private case", None, 403)
            today = k.now(c).date().isoformat(); names = k.names(c); h = heads(c, [x["pid"]]).get(x["pid"]) if x["pid"] else None; hist = store.history(c, x["source"], cid); lead = c.execute("select person_id id, name, role from person where active and kind = 'person' and (role in ('Compliance lead', 'Quality lead', 'Director of nursing', 'Administrator') or role in ('Patient care manager', 'Branch manager') and branch = %s) order by role, name", (x["branch"],)).fetchall(); k.note(c, "read", "A private case", x["pid"], case=cid)
        kind = PRIVATE[x["source"]][0]; write = k.may_write(x["source"]) and not x.get("closed"); late = x["due"] and x["due"] < today and not x.get("closed")
        acts = [v.step(short_day(x["date"]), x["what"], x.get("words") or "Nothing more was written down", "cyan"), v.step(short_day(x["opened"]), f"{kind} opened", names.get(x.get("reported_by"), "") and f"Reported by {names[x['reported_by']]}", "cyan")] + [v.step(short_day(n["at"][:10]), n["words"], names.get(n["by"], ""), "mint") for n in x.get("notes") or []] + ([v.step(short_day(x["closed"]), "Closed", x.get("did") or "", "mint")] if x.get("closed") else [])
        side = d.panel("This case", d.stack(d.rows([("Kind", kind), ("Case", x["id"]), ("Branch", x["branch"] or "None"), ("Who has it", x.get("owner_name") or x["owner"]), ("Answer by", short_day(x["due"]) if x["due"] else "Not set")]), d.note("Private", "Only the person who has it and the compliance lead can open this. Everybody else sees counts.", "violet"), d.form(f"/operations/cases/{cid}/owner", d.say("to", "Give it to", options=[("", "Choose")] + [(m["id"], f"{m['name']}, {m['role']}") for m in lead if m["id"] != x.get("owner_person")], need=True), save="Change who has it", tone="") if write else ""), d.tag("Closed", "mint") if x.get("closed") else d.tag("Late", "red") if late else d.tag("Open", "warn"))
        done = d.panel("What was found", d.stack(d.form(f"/operations/cases/{cid}/note", d.say("words", "What you found so far", rows=2, need=True), save="Save the note", tone=""), d.form(f"/operations/cases/{cid}/close", d.say("words", "What you decided and what changed because of it", rows=3, need=True), d.say("told", "Has the person who raised it been told?", options=[("", "Choose"), "Yes, by phone", "Yes, in writing", "No, and here's why above"], need=True), save="Close the case", ask="Close this case? It stays on file, and nobody can change it after."))) if write else ""
        return k.desk("CSE", d.cols(1.34, 1, j(d.panel(h["name"] if h else x["what"], d.stack(d.sub(x["what"], f"{x['pid'] or 'No patient'} · {short_day(x['date'])}"), d.wrap("", *acts)), d.tag("Private", "violet")), done), side), title=f"{kind} {x['id']}", actions=[d.btn("All cases", "/operations/cases"), d.btn("Open the chart", f"/patients/{x['pid']}") if x["pid"] and h else ""], ctx=dict(patientId=x["pid"]) if x["pid"] and h else None)

    @k.change("/operations/cases/<cid>/<did>")
    def work_case(cid, did):
        with k.seen() as c:
            x = one(c, cid)
            if not x or did not in ("note", "close", "owner"): return k.refuse("A private case", None, 403 if not x else 404)
            if x.get("closed"): return k.back("That case is closed.")
            if not k.may_write(x["source"]): return k.back("Your job can read this case. Compliance writes in it.")
            now = k.now(c).isoformat()[:19]
            if did == "owner":
                r = c.execute("select person_id id, name, role from person where person_id = %s and active and kind = 'person'", (request.form.get("to"),)).fetchone()
                if not r: return k.back("Pick somebody.")
                b = dict(owner_person=r["id"], owner_name=r["name"], owner=r["role"]); m = f"{r['name']} has it now."
            elif not text(): return k.back("Write down what you found first.")
            elif did == "note": b = dict(notes=(x.get("notes") or []) + [dict(at=now, by=g.me["person_id"], words=text(n=2000))]); m = "Saved."
            else: b = dict(closed=now[:10], did=f"{text(n=2000)} Told them: {text('told', 60).lower()}."); m = "Closed. It stays on file."
            store.put(c, x["source"], cid, b, x["pid"], why="A private case"); k.note(c, "changed", "A private case", x["pid"], case=cid)
        return k.back(m, to="/operations/cases" if did == "close" else None)
