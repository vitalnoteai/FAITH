"""The care plan across every discipline (CL04), a lab result that was corrected after somebody already read it (CL11), and one wound measured
over time (CL16).

A proposed change never touches the plan that's in force. A receipt for an old result never counts for the new one. A visit with no measurement
stays in the picture as a gap."""
import re, uuid
from datetime import datetime, timedelta
import psycopg
from flask import g, redirect, request
from .. import field, people, store, words
from ..ui import care as v, desk as d, plot
from ..ui.html import el, j
from .needs import Look, stamp
from .patients import DECIDES, chart_page, when

FLAGS = {"Routine": "mint", "Abnormal": "warn", "Critical": "red"}          # how the lab marked it. A person types what the lab said, and FAITH never decides what's critical
PUT_OFF = {"60": "In one hour", "240": "In four hours", "tomorrow": "Tomorrow at 8:00 AM"}
LEADS = {"SN": "RN", "PT": "PT", "OT": "OT", "ST": "ST"}

def revisions(hist):
    """Each version of one result, from its parts: what it said, how the lab marked it and when the agency had it."""
    out, sofar = [], {}
    for h in hist:
        was = sofar.get("result"); sofar = {**sofar, **h["body"]}
        if "result" in h["body"]: out.append(dict(n=len(out) + 1, result=sofar["result"], flag=sofar.get("flag"), at=h["known_at"], by=h["name"], note=h["body"].get("correction"), was=was))
    return out

def routes(app, k):
    # ---- CL04

    def plan_of(c, ctx):
        pid = ctx.get("patientId") or g.me.get("last_patient")
        if not pid: return None
        r = [(b["body"]["taken"], b["key"]) for b in store.find(c, "orders", pid) if b["body"].get("diagnoses")]; return dict(patientId=pid, planId=max(r)[1]) if r else None

    @k.screen("CL04", needs=["orders", "assessments"], path="/patients/<patientId>/plan/<planId>", find=plan_of)
    def plan(patientId, planId):
        x, no = chart_page(k, patientId)
        if no: return no
        if k.touch(): return redirect(f"/field#CL04/{x.pid}")
        p = next((r["body"] for r in x.by.get("orders", []) if r["record_key"] == planId and r["body"].get("diagnoses")), None)
        if not p: return k.refuse("That plan of care", patientId, 404)
        with k.seen() as c: y = Look(k, c, patientId); clocks = y.clocks; lines = {r["key"]: r["body"] for r in store.worked(c, "order-line", patientId)} if k.may("order-line") else {}; props = sorted((r["body"] | {"key": r["key"], "first": r["first_known"]} for r in store.find(c, "plan-proposal", patientId)), key=lambda b: b["at"])
        goal = y.goal; said = (goal or {}).get("said"); told = max((r["body"] for r in x.by.get("patient-messages", []) if r["body"].get("answer") or r["body"].get("direction") == "In"), key=lambda b: b["at"], default=None)
        now_ = next((b for b in reversed(props) if not b.get("closed")), None); need = reviewers(y, now_) if now_ else []; yes = [r for r in need if r["said"] == "agreed"]; first = x.head["first"]
        step = 3 if now_ and len(yes) == len(need) else 2 if now_ else 1 if said or told else 0
        head_ = f"“{said['words']}”" if said else f"“{told.get('answer') or told['text']}”" if told else "Nobody has written down what matters most yet"
        by = f"{said['who']} wrote this down   ·   {stamp(said['at'])}" if said else f"{first} said this by {told['way'].lower()}   ·   {stamp(told['at'])}" if told else "Ask at the next visit, and write it the way they say it."
        matters = d.panel(f"What matters to {first}", d.stack(v.h(head_), v.muted(by), d.txt("The plan's goals: " + "; ".join(x.goals()) + ".") if x.goals() else "", v.path(["Patient request", "Define progress", "Team review", "Agree on plan"], step)), d.tag("From the record" if said or told else "Not asked yet", "violet" if said or told else "warn"))
        rows = []
        for disc in ("SN", "PT", "OT", "ST", "MSW", "AIDE"):
            vs = [b for b in x.visits if b["discipline"] == disc]
            if not vs: continue
            lead = next((b for b in vs if b["role"] == LEADS.get(disc)), vs[0]); ahead = min((b["date"] for b in vs if b["status"] == "scheduled" and b["date"] >= x.now.date().isoformat()), default=None); ordered = next((t.strip() for t in re.split(r"(?<=[a-z\d])\.\s|;\s", p.get("text", "")) if re.search(WORDS[disc], t, re.I) and re.search(r"\d", t)), None)
            due = min((b["due"] for b in clocks if b["state"] in ("due soon", "open") and b.get("due") and (b.get("discipline") == disc or re.search(WORDS[disc], b["name"], re.I))), default=None)
            rows.append([words.DISCIPLINE.get(disc, disc), ordered or f"{sum(b['status'] == 'done' for b in vs)} visits made", x.names.get(lead["staff_id"], "Nobody named"), f"By {stamp(due)}" if due else f"Visit {stamp(ahead)}" if ahead else "Nothing scheduled"])
        if now_:
            mine = next((r for r in need if r["person"] == g.me["person_id"]), None); t = {"agreed": ("Agreed", "mint"), "not": ("Doesn't agree", "red"), None: ("Waiting", "warn")}
            answer = d.form(f"/patients/{patientId}/plan-proposal/{now_['key']}", d.say("why", "Anything the team should know", rows=2, hint="Needed if you don't agree"), d.flex(el("button", "I agree", cls="btn primary", name="said", value="agreed"), el("button", "I don't agree", cls="btn", name="said", value="not")), save=None) if mine and not mine["said"] else ""
            side = d.panel("Proposed revision", d.stack(d.field("What would change", now_["words"]), d.field("Source", now_["source"]), d.field("Proposed by", f"{now_['by_name']} · {stamp(now_['at'])}"), d.field(f"Review with {first}", stamp(now_["review"]) if now_.get("review") else "At the next visit"), d.rows([(f"{r['name']}, {r['role']}", d.tag(*t[r["said"]])) for r in need]), *[d.note(f"{r['name']} said", r["why"], "warn") for r in need if r.get("why")],
                d.note("Everyone agrees", "The plan in force still doesn't change until the doctor signs an order for it.", "mint") if len(yes) == len(need) else d.note("Open question", now_["question"], "warn") if now_.get("question") else "", answer, d.btn("Write the doctor's order", f"/patients/{patientId}/orders/write?kind=Change+of+plan", "primary") if len(yes) == len(need) and g.me["role"] in DECIDES and k.may_write("orders") else "", d.btn("Withdraw it", open="withdraw") if now_["by"] == g.me["person_id"] or g.me["role"] == "Patient care manager" else ""), d.tag("Agreed" if len(yes) == len(need) else "Draft", "mint" if len(yes) == len(need) else "warn"))
        else:
            last = props[-1] if props else None
            side = d.panel("Proposed revision", d.stack(d.txt("Nobody has proposed a change. The plan below is the one in force."), d.note(f"The last one was withdrawn {stamp(last['closed']['at'])}", f"{last['closed']['name']}: {last['closed']['why']}", "warn") if last else "", d.btn("Propose revision", open="propose") if may() else ""), d.tag("None", "mute"))
        ps = d.dialog("history", "Every proposal", d.stack(*[v.box(d.between(el("b", b["words"]), d.tag("Withdrawn" if b.get("closed") else "Open", "mute" if b.get("closed") else "warn")), d.txt(f"{b['by_name']} · {stamp(b['at'])}" + (f". Withdrawn {stamp(b['closed']['at'])}: {b['closed']['why']}" if b.get("closed") else ""))) for b in reversed(props)] or [d.txt("There hasn't been one.")]))
        propose = d.dialog("propose", "Propose revision", d.form(f"/patients/{patientId}/plan-proposal", d.note("The plan in force stays as it is", "Everyone on this care has to agree first, and then the doctor signs the order.", "cyan"), d.say("words", "What would change", rows=2, need=True), d.say("source", f"Where it came from, in {first}'s words if you can", rows=2, need=True, value=said["words"] if said else ""), d.say("review", f"When someone goes over it with {first}", "date", min=x.now.date().isoformat()), d.say("question", "What's still open", rows=2), save="Propose it", plan=planId)) if may() and not now_ else ""
        withdraw = d.dialog("withdraw", "Withdraw it", d.form(f"/patients/{patientId}/plan-proposal/{now_['key']}", d.txt("The plan in force stays. What was proposed, and why it stopped, are both kept."), d.say("why", "Why", rows=2, need=True, hint=f"If {first} said no, say so here."), save="Withdraw it", said="withdrawn")) if now_ else ""
        talk = [m for m in y.mates if m["id"] and m["id"] != g.me["person_id"]]
        from .visit import ask_form
        discuss = d.dialog("discuss", "Discuss", ask_form(patientId, talk, "The care plan", "", "", hint=None)) if talk and k.may_write("message") else ""
        state = d.tag("Plan in force · signed " + stamp(p["signed"]), "mint") if p.get("signed") else d.tag("Plan in force · waiting on a signature", "warn")
        body = j(x.strip(state, d.tag("1 proposed change", "warn") if now_ else ""), d.cols(1.67, 1, j(matters, d.flush("Shared responsibilities", d.table(["Discipline", "Work", "Owner", "Next review"], rows, empty="No visit has been made or scheduled yet."), f"Plan of {stamp(p['taken'])}")), side))
        return k.desk("CL04", body, actions=[d.btn("History", open="history"), d.btn("Discuss", open="discuss") if discuss else "", d.btn("Propose revision", tone="primary", open="propose") if propose else ""], dialogs=[x.records(), ps, propose, withdraw, discuss], ctx=dict(patientId=patientId, planId=planId))

    WORDS = {"SN": r"nurs", "PT": r"physical", "OT": r"occupational", "ST": r"speech", "MSW": r"social", "AIDE": r"aide"}
    def may(): return k.may_write("plan-proposal")
    def reviewers(y, b):
        """Everyone who has to agree: the nurse or therapist who leads each discipline on this care. Whoever proposed it already has."""
        out = []
        for m in y.mates:
            if m["id"] and m["role"] in LEADS.values() and m["role"] not in [r["role"] for r in out]: s = b.get("said_" + m["id"]) or {}; out.append(dict(person=m["id"], name=m["name"], role=m["role"], said="agreed" if m["id"] == b["by"] else s.get("said"), why=s.get("why")))
        return out

    @k.change("/patients/<pid>/plan-proposal", writes="plan-proposal")
    def propose_plan(pid):
        t = request.form; k.fresh()
        with k.seen() as c:
            if not store.get(c, "orders", t.get("plan", "")) or not store.get(c, "patients", pid): return k.refuse("That plan of care", pid, 404)
            if any(not r["body"].get("closed") for r in store.find(c, "plan-proposal", pid)): return k.back("One change is already being looked at. Finish or withdraw it first.")
            w, s = t.get("words", "").strip()[:300], t.get("source", "").strip()[:300]
            if not w or not s: return k.back("Say what would change and where it came from.", again=True)
            try:
                with c.transaction(): store.put(c, "plan-proposal", f"{pid}-P{uuid.uuid4().hex[:8]}", dict(patient=pid, plan=t["plan"], words=w, source=s, question=t.get("question", "").strip()[:300], review=t.get("review") or None, by=g.me["person_id"], by_name=f"{g.me['name']}, {g.me['role']}", at=k.now(c).isoformat()[:19]), pid, why="Proposed a change to the plan")
            except psycopg.errors.InsufficientPrivilege: return k.refuse("Propose a change for a patient who isn't yours", pid)
            k.note(c, "changed", "Proposed a change to the plan", pid, now=w)
        return k.back("Proposed. The plan in force hasn't changed.")

    @k.change("/patients/<pid>/plan-proposal/<key>", writes="plan-proposal")
    def answer_plan(pid, key):
        t = request.form; k.fresh(); me = g.me; said, why = t.get("said"), t.get("why", "").strip()[:300]
        with k.seen() as c:
            b = store.get(c, "plan-proposal", key); y = Look(k, c, pid) if b and b["patient"] == pid else None; now = k.now(c).isoformat()[:19]
            if not y or not y.head or b.get("closed"): return k.refuse("That proposal", pid, 404)
            if said == "withdrawn":
                if me["person_id"] != b["by"] and me["role"] != "Patient care manager": return k.refuse("Withdraw someone else's proposal", pid)
                if not why: return k.back("Say why it's being withdrawn.", again=True)
                put = dict(closed=dict(at=now, by=me["person_id"], name=f"{me['name']}, {me['role']}", why=why))
            elif said in ("agreed", "not"):
                if me["person_id"] not in {r["person"] for r in reviewers(y, b)}: return k.refuse("Answer for someone else on this care", pid)
                if said == "not" and not why: return k.back("Say what doesn't work, so the team can fix it.", again=True)
                put = {"said_" + me["person_id"]: dict(said=said, why=why or None, at=now)}
            else: return k.back("Pick one first.", again=True)
            store.put(c, "plan-proposal", key, put, pid, why="Answered a proposed change to the plan"); k.note(c, "changed", "A proposed change to the plan", pid, now=said)
        return k.back("Withdrawn. The plan in force is the same as before." if said == "withdrawn" else "Saved. The plan in force changes only when the doctor signs an order.")

    # ---- CL11

    def latest_result(c, ctx):
        """The result a menu means: this patient's newest, or one that was corrected and nobody has read."""
        pid = ctx.get("patientId") or g.me.get("last_patient"); q = "select record_key, patient_id from record where source = 'lab-and-imaging' {} order by (body ? 'correction') desc, last_known desc limit 1"
        r = (c.execute(q.format("and patient_id = %s"), (pid,)).fetchone() if pid else None) or c.execute(q.format("")).fetchone()
        return dict(resultId=r["record_key"], revision=len(revisions(store.history(c, "lab-and-imaging", r["record_key"])))) if r else None

    @k.screen("CL11", needs=["lab-and-imaging"], path="/results/<resultId>/revisions/<revision>", find=latest_result)
    def result(resultId, revision):
        k.fresh(); revision = int(revision) if revision.isdigit() else 0
        with k.seen() as c: b = store.get(c, "lab-and-imaging", resultId); revs = revisions(store.history(c, "lab-and-imaging", resultId)) if b else []
        if not b or not 1 <= revision <= len(revs): return k.refuse("That result", b and b["patient_id"], 404)
        pid = b["patient_id"]; x, no = chart_page(k, pid)
        if no: return no
        if k.touch(): return redirect(f"/field#CL11/{pid}")
        with k.seen() as c: got = sorted((r["body"] for r in store.find(c, "result-receipt", pid) if r["body"]["result"] == resultId), key=lambda r: r["at"]); y = Look(k, c, pid); others = [r for r in store.find(c, "lab-and-imaging", pid) if r["key"] != resultId]
        cur, now_, old = revs[-1], revision == len(revs), revs[-2] if len(revs) > 1 else None; mine = [r for r in got if r["revision"] == cur["n"]]; read = next((r for r in mine if r["did"] == "reviewed"), None); off = mine[-1] if mine and not read and mine[-1]["did"] == "put off" else None; duty = y.lead; tone = FLAGS.get(cur["flag"], "cyan")
        shown = revs[revision - 1]; box = lambda r: v.box(d.stack(v.label(f"{when(r['at'])}   /   v{r['n']}"), v.h(r["result"]), v.muted(" · ".join(t for t in (f"The lab marked it {r['flag'].lower()}" if r["flag"] else "The lab didn't mark it", "The current one" if r is cur else "Replaced") if t))), tone=FLAGS.get(r["flag"], "cyan") if r is cur else "")
        top = d.note("This version was replaced", j(f"Version {cur['n']} came in {when(cur['at'])}. Nothing done on this one counts for it. ", d.link("Open the current result", f"/results/{resultId}/revisions/{cur['n']}")), "red") if not now_ else d.note("Read this now", f"The lab marked it critical. {'Whatever was decided on version ' + str(old['n']) + ' no longer applies. ' if old else ''}Use your agency's urgent route, and don't wait on this page.", "red") if cur["flag"] == "Critical" and not read else d.note("This result changed after it was first sent", f"It said {old['result'].lower()} and now it says {cur['result'].lower()}. What was read before doesn't count for this one.", "warn") if old and not read else d.note("Read", f"{read['name']} read version {cur['n']} {when(datetime.fromisoformat(read['at']))}.", "mint") if read else d.note("Waiting to be read", "Nobody has said they read this one.", "warn")
        acts = d.flex(d.do("I've read it", f"/results/{resultId}/receipt", "primary", revision=cur["n"], did="reviewed"), d.btn("Put it off", open="later") if cur["flag"] != "Critical" else "") if now_ and not read and k.may_write("result-receipt") else ""
        main = d.panel(f"Result version {shown['n']}", d.stack(top, v.cmp(box(old), box(cur)) if old else box(cur), d.rows([("Test", b.get("test") or "Not named"), ("Taken", stamp(b.get("date"))), ("Ordered by", x.names.get(b.get("ordered_by"), b.get("ordered_by") or "Not written")), *([("What the lab said about the change", cur["note"])] if cur["note"] else []), ("Who answers for it", f"{duty['name']}, {duty['role']}" if duty else "Nobody yet"), ("Read", d.tag("Yes", "mint") if read else d.tag(f"Put off until {when(datetime.fromisoformat(off['until']))}", "warn") if off else d.tag(f"Waiting on version {cur['n']}", "red" if cur["flag"] == "Critical" else "warn"))]), acts, v.muted("The lab's own report has the numbers and units. The chart only sent these words.")), f"The chart · {when(cur['at'])}")
        ev = [(r["at"], f"Version {r['n']} came in", f"{r['result']}" + (f". It replaced version {r['n'] - 1}" if r["n"] > 1 else ""), "red" if r["flag"] == "Critical" else "cyan") for r in revs] + [(datetime.fromisoformat(r["at"]), f"Read by {r['name']}" if r["did"] == "reviewed" else f"Put off by {r['name']}", f"Version {r['revision']}" + (f", until {when(datetime.fromisoformat(r['until']))}" if r.get("until") else "") + (". It stopped counting when the next version came in" if r["revision"] < cur["n"] else ""), "mint" if r["did"] == "reviewed" and r["revision"] == cur["n"] else "muted" if r["revision"] < cur["n"] else "warn") for r in got]
        mate = [m for m in y.mates if m["id"] and m["role"] in ("RN", "LPN", "PT", "OT", "ST") and m["id"] not in (g.me["person_id"], (duty or {}).get("id"))]; ev.sort(key=lambda e: e[0], reverse=True)
        side = d.panel("Response history", d.stack(*[v.time(f"{t:%H:%M}", n, f"{t:%b %-d}. {u}", c_) for t, n, u, c_ in ev[:8]], d.note("Backup", f"{mate[0]['name']}, {mate[0]['role']}, is also on this care. Passing it on means they said they have it.", "warn") if mate else ""), f"Version {cur['n']}")
        from .visit import ask_form
        esc = d.dialog("escalate", "Escalate", ask_form(pid, mate, "A result", "", f"{b.get('test') or 'A lab result'} for {x.head['first']} came back {cur['result'].lower()}. Can you take this one?")) if mate and k.may_write("message") else ""
        hist = d.dialog("history", "Every result here", d.stack(*[d.sheet_link(f"{r['body'].get('test')} · {stamp(r['body'].get('date'))} · {r['body'].get('result')}", f"/results/{r['key']}/revisions/1", "file") for r in others] or [d.txt("This is the only one.")]))
        later = d.dialog("later", "Put it off", d.form(f"/results/{resultId}/receipt", d.txt("It comes back then, and it stays yours until you read it."), d.say("until", "Until", options=list(PUT_OFF.items())), save="Put it off", revision=cur["n"], did="put off"))
        fix = d.dialog("fix", "The lab sent a correction", d.form(f"/results/{resultId}/correction", d.txt("Copy what the lab sent. The first one stays in the record."), d.say("result", "What it says now", need=True), d.say("flag", "How the lab marked it", options=[(n, n) for n in FLAGS]), d.say("correction", "What the lab said about the change", rows=2, need=True), save="Add the correction")) if k.may_write("lab-and-imaging") else ""
        return k.desk("CL11", j(x.strip(d.tag(b.get("test") or "Result", "cyan"), d.tag(f"{cur['flag']} version" if cur["flag"] else "Corrected" if old else "First version", tone if cur["flag"] else "warn" if old else "mute")), d.cols(1.56, 1, main, side)), title="Corrected result" if old else "Lab result", actions=[d.btn("History", open="history"), d.btn("The lab sent a correction", open="fix") if fix else "", d.btn("Escalate", open="escalate") if esc else "", d.btn("Open current result", f"/results/{resultId}/revisions/{cur['n']}", "primary") if not now_ else ""], dialogs=[x.records(), hist, later, fix, esc], ctx=dict(patientId=pid, resultId=resultId, revision=revision))

    @k.change("/results/<rid>/correction", writes="lab-and-imaging")
    def correct_result(rid):
        t = request.form; r, w = t.get("result", "").strip()[:200], t.get("correction", "").strip()[:300]; flag = t.get("flag") if t.get("flag") in FLAGS else None
        with k.seen() as c:
            b = store.get(c, "lab-and-imaging", rid)
            if not b: return k.refuse("That result", None, 404)
            if not r or not w: return k.back("Say what it says now and what the lab said about the change.", again=True)
            n = len(revisions(store.history(c, "lab-and-imaging", rid)))
            if r == b["result"] and flag == b.get("flag"): return k.back("That's what it already says.", again=True)
            store.put(c, "lab-and-imaging", rid, dict(result=r, flag=flag, correction=w), b["patient_id"], why="The lab sent a correction"); k.note(c, "changed", "A corrected lab result", b["patient_id"], was=b["result"], now=r)
        return k.back("Added. Whatever was read or put off before no longer counts.", to=f"/results/{rid}/revisions/{n + 1}")

    @k.change("/results/<rid>/receipt", writes="result-receipt")
    def read_result(rid):
        """A receipt belongs to one version. One that arrives late, for a version that's been replaced, changes nothing."""
        t = request.form; did = t.get("did")
        with k.seen() as c:
            b = store.get(c, "lab-and-imaging", rid); now = k.now(c)
            if not b or did not in ("reviewed", "put off"): return k.refuse("That result", None, 404)
            revs = revisions(store.history(c, "lab-and-imaging", rid)); n = int(t["revision"]) if t.get("revision", "").isdigit() else 0
            if n != len(revs): return k.back(f"Version {n} was replaced, so that didn't count. Read version {len(revs)}.", to=f"/results/{rid}/revisions/{len(revs)}")
            if did == "put off" and revs[-1]["flag"] == "Critical": return k.back("The lab marked this one critical, so it can't wait.")
            until = None if did == "reviewed" else (datetime.combine(now.date() + timedelta(1), datetime.min.time()).replace(hour=8) if t.get("until") == "tomorrow" else now + timedelta(minutes=int(t["until"]) if t.get("until") in PUT_OFF else 60))
            key = f"{rid}-R{n}-{g.me['person_id']}-{did.replace(' ', '-')}"
            store.put(c, "result-receipt", key, dict(result=rid, revision=n, did=did, by=g.me["person_id"], name=f"{g.me['name']}, {g.me['role']}", at=now.isoformat()[:19], until=until and until.isoformat()[:19]), b["patient_id"], why="Read a result" if did == "reviewed" else "Put a result off"); k.note(c, "changed", "Read a lab result" if did == "reviewed" else "Put a lab result off", b["patient_id"], revision=n)
        return k.back("Saved. Your name is on this version." if did == "reviewed" else f"It comes back {when(until)}. It's still open.")

    # ---- CL16

    slug = lambda s: re.sub(r"\W+", "-", s.lower()).strip("-")
    def wounds(c, pid): return [r["body"] for r in store.worked(c, "wound", pid)]
    def a_wound(c, ctx):
        pid = ctx.get("patientId") or g.me.get("last_patient"); q = "select patient_id, body->>'site' site, count(*) n from worked_out where source = 'wound' {} group by 1, 2 order by n desc, 1 limit 1"
        r = (c.execute(q.format("and patient_id = %s"), (pid,)).fetchone() if pid else None) or c.execute(q.format("")).fetchone(); return dict(patientId=r["patient_id"], siteId=slug(r["site"])) if r else None

    @k.screen("CL16", needs=["wound", "visits"], path="/patients/<patientId>/wounds/<siteId>", find=a_wound)
    def wound(patientId, siteId):
        x, no = chart_page(k, patientId)
        if no: return no
        if k.touch(): return redirect(f"/field#CL16/{x.pid}")
        with k.seen() as c: every = wounds(c, patientId)
        sites = list(dict.fromkeys(w["site"] for w in every)); site = next((s for s in sites if slug(s) == siteId), None)
        if not site: return k.refuse("That wound", patientId, 404)
        mine = {}
        for w in sorted((w for w in every if w["site"] == site), key=lambda w: w["date"]): mine[w["visit"]] = w
        began = min(w["date"] for w in mine.values()); notes = {r["body"].get("visit_id"): r["body"] for r in x.by.get("documents", [])}
        rows = [(b, mine.get(b["visit_id"])) for b in sorted(x.visits, key=lambda b: b["date"], reverse=True) if b["discipline"] == "SN" and b["status"] == "done" and b["date"] >= began]          # every nursing visit since the first measurement, whether it has one or not
        page = max(0, int(request.args.get("from", 0)) if request.args.get("from", "0").isdigit() else 0); shown = rows[page:page + 8]; pick = next((r for r in rows if r[0]["visit_id"] == request.args.get("visit")), None) or next((r for r in rows if r[1]), rows[0]); cm = lambda w, n: f"{w[n]} cm" if w and w.get(n) else "Unknown"; base = f"/patients/{patientId}/wounds/{siteId}"
        latest = rows[0]; short_ = lambda s: stamp(s); graph = [(short_(b["date"]), float(w["length"]) if w and w.get("length") else None) for b, w in shown[::-1]]; b, w = pick; lapse = [r for r in rows if not r[1]]
        table = d.table(["Date", "Length", "Width", "Depth", "Source"], [d.R(stamp(b_["date"]), cm(w_, "length"), cm(w_, "width"), cm(w_, "depth"), d.sub(words.visit(b_)[0], x.names.get(b_["staff_id"], "")) if w_ else d.tag("No entry", "warn"), on=b_ is b, data_href=f"{base}?visit={b_['visit_id']}" + (f"&from={page}" if page else "")) for b_, w_ in shown])
        turn = d.wrap("between pad", d.txt(f"{page + 1} to {min(page + 8, len(rows))} of {len(rows)} nursing visits"), d.flex(d.btn("Later", f"{base}?from={max(0, page - 8)}", off=None if page else "These are the newest"), d.btn("Earlier", f"{base}?from={page + 8}", off=None if page + 8 < len(rows) else "These are the first"))) if len(rows) > 8 else ""
        order = next((r["body"] for r in x.by.get("orders", []) if re.search(r"wound|dressing|incision|ulcer", r["body"].get("text", ""), re.I)), None); note = notes.get(b["visit_id"])
        sel = d.panel("Selected observation", d.stack(v.label(f"{'Last measured' if w and pick is next((r for r in rows if r[1]), None) else 'Measured' if w else 'Not measured'}  ·  {stamp(b['date'])}"), v.h(" × ".join(w[n] for n in ("length", "width", "depth") if w.get(n)) + " cm" if w else "No measurement in the note"), v.muted("Length × width × depth, as the nurse wrote them" if w and w.get("depth") else "Length and width, as the nurse wrote them. No depth was given" if w else "This isn't the same as no change."),
            d.rows([("Site", site), ("Visit", words.visit(b)[0]), ("Recorded by", f"{x.names.get(b['staff_id'], 'Someone')}, {b['role']}"), ("Seen", when(b["start"]) if b.get("start") else stamp(b["date"])), *([("What it looked like", w["says"])] if w and w.get("says") else [])]), d.btn("Inspect original entry", open="original") if note else ""), site)
        gap = d.note(f"{stamp(lapse[0][0]['date'])}, no measurement", "The note for that visit has no size for this wound. That doesn't say whether anyone looked. Open the visit's note to check.", "warn") if lapse else d.note("Every nursing visit has a measurement", f"{len(rows)} of {len(rows)} since {stamp(began)}.", "mint")
        orig = d.dialog("original", "The original entry", d.stack(d.txt(f"{note.get('author') or x.names.get(b['staff_id'], '')} · {stamp(b['date'])}"), el("p", note["text"], cls="doc"))) if note else ""
        pick_ = d.dialog("sites", "Change site", d.stack(*[d.sheet_link(s, f"/patients/{patientId}/wounds/{slug(s)}", "chevron") for s in sites])); od = d.dialog("order", "What the order says", d.stack(d.txt(f"Taken {stamp(order['taken'])}" + (f", signed {stamp(order['signed'])}" if order.get("signed") else ", not signed yet")), el("p", order["text"], cls="doc"))) if order else ""
        return k.desk("CL16", j(x.strip(d.tag("Latest measurement missing", "warn") if not latest[1] else d.tag(f"Measured {stamp(latest[0]['date'])}", "mint")), d.cols(1.76, 1, j(d.panel("Length in centimeters", plot.lengths(graph) or d.txt("No length is recorded."), "Same site"), d.flush("Nursing observations", j(table, turn), f"{site} · cm")), j(sel, gap))), actions=[d.btn("Change site", open="sites") if len(sites) > 1 else "", d.btn("View order", open="order") if order else "", d.btn("Review site history", f"{base}?visit={(next((r for r in reversed(rows) if r[1]), rows[-1]))[0]['visit_id']}&from={(len(rows) - 1) // 8 * 8}", "primary")], dialogs=[x.records(), orig, pick_, od], ctx=dict(patientId=patientId, siteId=siteId))
