"""What each plan allows, and whether it still covers the patient. Visits used against visits approved, with the next request ready before they
run out and only signed notes in it (HH-673). Coverage checked at the referral, before each new period and when the month turns, with billing
told the same day something changes (HH-672).

FAITH isn't connected to any plan. The plan's line here is a stand-in: it answers what's on file, unless the founder has it say something else."""
from datetime import timedelta
from urllib.parse import urlencode
from flask import g, request
from psycopg.types.json import Jsonb
from .. import db, store, words
from ..engine.lines import many
from ..ui import desk as d
from ..ui.html import j
from ..words import short_day
from .denials import lesson_panel
from .needs import stamp

STATE = {"ready": ("Ready to send", "warn"), "waiting for notes": ("Waiting for signed notes", "red"), "sent": ("Sent", "cyan"), "answered": ("Answered", "mint")}
WHY = {"the month changed": "First of the month", "a new period began": "A new period", "care started": "Care started", "the referral came in": "Referral"}
ENGINE = "FAITH-ENGINE"

def plan_line(s, pids):
    """The stand-in for the plans' line. Nobody but the founder can say what's in it, so it's read by FAITH and not by the person asking."""
    with db.as_person(s, ENGINE) as c: return {r["patient_id"]: r["body"] for r in c.execute("select patient_id, body from record where source = 'plan-line' and patient_id = any(%s)", (list(pids),))}

def routes(app, k):
    k.live.add("APR", path="", needs=["approval-request"], only=None, find=None); k.live.made["APR"].update(title="Visits approved", area="Operations", edition="desktop", role="Authorization clerk", purpose="Visits used against visits approved, and the next request ready before they run out.", rule="Only signed notes go to a plan.")
    k.live.add("COV", path="", needs=["coverage-check"], only=None, find=None); k.live.made["COV"].update(title="Coverage checks", area="Operations", edition="desktop", role="Authorization clerk", purpose="Who was checked, when, and what changed.", rule="Checked at the referral, before each new period and when the month turns.")
    def heads(c, pids): return {r["patient_id"]: r["n"] for r in c.execute("select patient_id, (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients' and patient_id = any(%s)", (list(pids),))}
    def tabs(on): return d.wrap("flex", *[d.btn(t, u, "primary" if on == sid else "") for sid, t, u in (("APR", "Visits approved", "/operations/approvals"), ("COV", "Coverage checks", "/operations/coverage-checks")) if k.may_open(sid)])
    def plan(c, x): return (store.get(c, "payers", x) or {}).get("name", x or "No plan").replace(" (made up)", "")

    def to_come(c, b, now):
        """How many visits the orders still call for in this approval's stretch of care, past the ones already approved. A person can change it before it goes."""
        week = 0; r = c.execute("select body from record where source = 'orders' and patient_id = %s and jsonb_typeof(body->'frequencies') = 'array' order by body->>'taken' desc", (b["patient"],)).fetchall(); seen = set()
        for o in r:
            for f in o["body"]["frequencies"]:
                if f["discipline"] in seen: continue
                seen.add(f["discipline"]); week += f["visits_a_week"] * f["weeks"]
        week += sum(x["visits"] for o in c.execute("select body from record where source = 'orders' and patient_id = %s and jsonb_typeof(body->'extra') = 'array'", (b["patient"],)).fetchall() for x in o["body"]["extra"])
        made = c.execute("select count(*) n from record where source = 'visits' and patient_id = %s and body->>'status' = 'done' and body->>'date' >= (select min(body->>'taken') from record where source = 'orders' and patient_id = %s and jsonb_typeof(body->'frequencies') = 'array')", (b["patient"], b["patient"])).fetchone()["n"]; return max(week - made - max(b["left"], 0), 1)

    @k.screen("APR", path="/operations/approvals")
    def approvals():
        k.fresh(); a = request.args
        with k.seen() as c:
            now = k.now(c); today = now.date().isoformat(); l = [r["body"] | {"key": r["key"]} for r in store.worked(c, "approval-request")]; order = ["waiting for notes", "ready", "sent", "answered"]; l.sort(key=lambda b: (order.index(b["state"]), b["last_approved"] or b["ask_by"] or "9", b["key"])); H = heads(c, {b["patient"] for b in l}); [b.update(payer=b["payer"].replace(" (made up)", "")) for b in l]; names = k.names(c); sel = next((b for b in l if b["key"] == a.get("for")), l[0] if l else None); wait = None
            if sel: wait = c.execute("select record_key key, body from record where source = 'authorizations' and patient_id = %s and body->>'payer_id' = %s and body->>'answered' is null order by body->>'asked' desc limit 1", (sel["patient"], sel["payer_id"])).fetchone(); more = to_come(c, sel, now)
            k.note(c, "read", "Visits approved", sel and sel["patient"], open=len(l)); taught = lesson_panel(c, "Authorization clerk")
        rows = [d.R(d.sub(H.get(b["patient"], b["patient"]), b["payer"]), f"{b['used']} of {b['approved']}", d.u(str(b["left"]) if b["left"] > 0 else "None", "" if b["left"] > 0 else "red"), short_day(b["opened_at"]), d.tag(*STATE[b["state"]]), href=f"/operations/approvals?{urlencode({'for': b['key']})}", on=b is sel) for b in l]; n = lambda s: sum(b["state"] == s for b in l)
        if sel:
            pid = sel["patient"]; name = H.get(pid, pid); can = k.may_write("authorizations"); over = len(sel["past"])
            note = lambda x: d.row(d.sub(words.VISIT.get(x["kind"], "Visit"), f"{short_day(x['date'])} · {names.get(x['who'], 'Someone')}"), d.tag("Signed", "mint") if x["signed"] else d.tag("Not signed", "red"))
            send = d.dialog("send", f"Ask {sel['payer']} for more visits", d.form("/operations/approvals/send", d.say("visits", "How many more visits?", "number", more, need=True, min=1, max=99), d.say("words", "Why they're still needed", rows=3, need=True), d.txt(f"{many(len(sel['notes']), 'signed note')} will go with it." + (f" {many(len(sel['unsigned']), 'note')} that nobody has signed will stay behind." if sel["unsigned"] else "")), d.note("A stand-in", "FAITH isn't connected to this plan. It's kept here as sent, and nothing leaves.", "violet"), save="Send the request", **{"for": sel["key"]})) if can and sel["state"] == "ready" else ""
            got = d.dialog("got", f"What did {sel['payer']} say?", d.form("/operations/approvals/answer", d.say("answer", "Their answer", options=[("Approved", "Approved"), ("Denied", "Denied")], need=True), d.grid(3, d.say("visits", "Visits approved", "number", "", min=0, max=99), d.say("first", "First day", "date", today), d.say("last", "Last day", "date", "")), d.say("words", "Their reason, if they said no", rows=2), save="Write it down", auth=wait["key"], **{"for": sel["key"]})) if can and wait else ""
            side = d.panel(name, d.stack(d.rows([("Plan", sel["payer"]), ("Approved", many(sel["approved"], "visit")), ("Used", str(sel["used"])), ("Left", str(max(sel["left"], 0))), ("Request opened", short_day(sel["opened_at"])), ("Why then", sel["opened_by"]), ("Last approved visit", short_day(sel["last_approved"]) if sel["last_approved"] else "Not made yet")]), d.note(f"{many(over, 'visit')} past the approval" if over else "Sent" if sel["state"] == "sent" else "Ask before the last one" if sel["state"] == "ready" else "Nothing to do" if sel["state"] == "answered" else "Get the notes signed first", sel["next"], "red" if over else "mint" if sel["state"] in ("sent", "answered") else "warn"),
                d.flex(d.btn("Ask the plan", tone="primary", open="send") if send else "", d.btn("Write down their answer", tone="primary" if not send else "", open="got") if got else "", d.btn("Open the chart", f"/patients/{pid}") if k.may("patients") else "")), d.tag(*STATE[sel["state"]]))
            goes = d.panel("What goes with it", d.stack(*[note(x) for x in sel["notes"]]) if sel["notes"] else d.none("No note on these visits is signed yet."), many(len(sel["notes"]), "signed note")); stays = d.panel("What stays behind", d.stack(*[note(x) for x in sel["unsigned"]], d.txt("A note goes once its writer signs it.")), "Not signed") if sel["unsigned"] else ""
        else: side = d.panel("Nothing to ask for", d.none("No plan's visits are close to running out.")); goes = stays = send = got = ""
        return k.desk("APR", j(tabs("APR"), d.stats(("Ready to send", str(n("ready")), "Before the visits run out", "warn"), ("Waiting for notes", str(n("waiting for notes")), "Nobody has signed one yet", "red" if n("waiting for notes") else ""), ("Sent", str(n("sent")), "The plan hasn't answered", "cyan"), ("Visits past an approval", str(sum(len(b["past"]) for b in l)), "Hold them off the claim", "red")), d.cols(1.3, 1, d.flush("Plans to ask", d.table(["Patient", "Used", "Left", "Opened", ""], rows, empty="No plan's visits are close to running out."), f"{len(l)} open"), j(side, goes, stays, taught))), dialogs=[x for x in (send, got) if x], ctx=dict(patientId=sel["patient"]) if sel else None)

    @k.change("/operations/approvals/send", writes=["authorizations", "outside-request"])
    def send_request():
        """Builds the request from signed notes only, whatever the page showed, and sends it once."""
        f = request.form; key = f.get("for", ""); t = " ".join(f.get("words", "").split())[:2000]; n = int(f["visits"]) if f.get("visits", "").isdigit() else 0
        k.fresh()
        with k.seen() as c:
            b = next((r["body"] for r in store.worked(c, "approval-request", key=key)), None)
            if not b: return k.refuse("A request to a plan", None, 404)
            if b["state"] != "ready": return k.back({"sent": "It already went. The plan hasn't answered yet.", "answered": "The plan already answered.", "waiting for notes": "No note is signed yet, so there's nothing to send."}[b["state"]])
            if not t or not 1 <= n <= 99: return k.back("Say how many visits and why they're still needed.")
            now = k.now(c); at = now.isoformat()[:19]; today = at[:10]; pid = b["patient"]; docs = [x["doc"] for x in b["notes"] if x["signed"]]; due = b["ask_by"]
            body = dict(what=f"{many(n, 'more visit')} approved", asked_of=dict(office=b["payer_id"], office_name=b["payer"], person=None, person_name=None), ways_tried=[dict(way="Plan's website", to=b["payer"], at=at, proof="A stand-in. Nothing left FAITH")], who_got_it="Not known yet", still_owed="The plan's written approval", our_owner=dict(id=g.me["person_id"], name=g.me["name"], seat=g.me["role"]), clock=dict(rule="payer", due=due), next_try=dict(at=due, way="Phone"), waiting_costs=dict(patient="Visits wait on it", rules="Visits past the approval aren't paid", money="Not shown here"), which_system_owns_it="FAITH", patient=pid, about=dict(kind="approval", auth_id=b["auth_id"], visits=n, documents=docs), words=t, sent_at=at)
            if not c.execute("select fresh from outside_once('plan', %s, %s)", (f"{pid}:approval:{b['auth_id']}", Jsonb(body))).fetchone()["fresh"]: return k.back("It already went. The plan hasn't answered yet.")
            store.put(c, "outside-request", f"{pid}:approval:{b['auth_id']}", body, pid, why="Asked the plan for more visits"); auth = store.new_key("approval", pid)
            store.put(c, "authorizations", auth, dict(auth_id=auth, patient_id=pid, payer_id=b["payer_id"], asked=today, asked_for=n, answered=None, answer=None, approved_visits=None, first_day=None, last_day=None, sent_with=docs), pid, why="Asked the plan for more visits"); k.note(c, "changed", "Asked a plan for more visits", pid, visits=n, notes=len(docs))
        return k.back(f"Asked {b['payer']} for {many(n, 'more visit')}, with {many(len(docs), 'signed note')}. It's a stand-in, so nothing left FAITH.")

    @k.change("/operations/approvals/answer", writes="authorizations")
    def plan_said():
        f = request.form; yes = f.get("answer") == "Approved"; n = int(f["visits"]) if f.get("visits", "").isdigit() else 0; first, last = f.get("first", ""), f.get("last", "")
        if yes and (not n or len(first) != 10 or len(last) != 10 or last < first): return k.back("Write down how many visits, the first day and the last day.", again=True)
        if not yes and not f.get("words", "").strip(): return k.back("Write down why they said no.", again=True)
        with k.seen() as c:
            a = store.get(c, "authorizations", f.get("auth", ""))
            if not a: return k.refuse("A plan's answer", None, 404)
            if a.get("answered"): return k.back("Their answer is already written down.")
            store.put(c, "authorizations", f["auth"], dict(answered=k.now(c).date().isoformat(), answer="Approved" if yes else "Denied", approved_visits=n if yes else 0, first_day=first if yes else None, last_day=last if yes else None, **({} if yes else {"why": f["words"].strip()[:500]})), a["patient_id"], why="A plan's answer"); k.note(c, "changed", "A plan's answer", a["patient_id"])
        return k.back(f"Written down. {many(n, 'visit')} through {short_day(last)}." if yes else "Written down. The visits it would have covered are on hold until somebody appeals or the patient decides.")

    # ---- HH-672

    @k.screen("COV", path="/operations/coverage-checks")
    def checks():
        k.fresh(); a = request.args; show = a.get("show") or "due"
        with k.seen() as c:
            now = k.now(c); today = now.date().isoformat(); every = [r["body"] for r in store.worked(c, "coverage-check")]; due = sorted((b for b in every if b["late"]), key=lambda b: (b["late_since"], b["patient"])); told = sorted(((b, x) for b in every for x in b["changed"]), key=lambda t: str(t[1]["at"]), reverse=True); new = [(b, x) for b, x in told if not x["told"]]; ok = sorted((b for b in every if not b["late"] and b["next"]), key=lambda b: (b["next"]["at"], b["patient"])); pick = {"due": due, "ok": ok}.get(show, []); size = 40; pages = max(1, -(-len(pick) // size)); p = min(max(1, int(a["p"]) if a.get("p", "").isdigit() else 1), pages); pick = pick[(p - 1) * size:p * size]
            H = heads(c, {b["patient"] for b in pick} | {b["patient"] for b, _ in told[:40]} | {a.get("patient")}); k.note(c, "read", "Coverage checks", None, due=len(due), changed=len(new)); book = {r["patient_id"]: r["n"] for r in c.execute("select patient_id, (body->>'last') || ', ' || (body->>'first') n from record where source = 'patients' and patient_id = any(%s) order by 2", ([b["patient"] for b in every if b["next"]],))} if g.me["role"] == "Founder" else {}; plans = [(r["record_key"], r["body"]["name"].replace(" (made up)", "")) for r in c.execute("select record_key, body from record where source = 'payers' order by record_key")] if book else []
        Q = lambda **n: "/operations/coverage-checks?" + urlencode({"show": show, **n}); can = k.may_write("eligibility-checks"); hears = g.me["role"] in ("Biller", "Billing lead", "Coder", "Authorization clerk", "Founder")
        news = d.flush("What changed", d.table(["Patient", "What the plan's line said", "Found", "Billing"], [[d.sub(H.get(b["patient"], b["patient"]), b["patient"]), x["words"], stamp(x["at"]), d.tag(f"Told {short_day(str(x['told'])[:10])}", "mint") if x["told"] else d.do("Billing has it", "/operations/coverage-checks/told", "primary", check=x["check"]) if hears else d.tag("On billing's list", "warn")] for b, x in told[:40]], empty="No plan has changed."), f"{len(new)} new" if new else "")
        rows = [d.R(d.sub(H.get(b["patient"], b["patient"]), b["plan"] or "No plan on file"), stamp(b["checked_at"]) if b["checked_at"] else "Never", d.tag("Active", "mint") if b["active"] else d.tag("Not active", "red") if b["active"] is False else "Not known", d.sub(short_day(b["late_since"]), WHY.get(b["late_why"], b["late_why"])) if b["late"] else d.sub(short_day(b["next"]["at"]), b["next"]["why"].capitalize()), href=f"/patients/{b['patient']}" if k.may("patients") else None) for b in pick]
        turn = d.wrap("between pad", d.txt(f"Page {p} of {pages}"), d.flex(d.btn("Previous page", Q(p=p - 1), off=None if p > 1 else "This is the first page"), d.btn("Next page", Q(p=p + 1), off=None if p < pages else "This is the last page"))) if pages > 1 else ""
        line = d.dialog("line", "Have the stand-in say something else", d.form("/operations/coverage-checks/line", d.say("patient", "Patient", options=[("", "Choose")] + list(book.items()), need=True), d.say("payer_id", "The plan", options=[("", "The one on file")] + plans), d.say("active", "Is it active?", options=[("yes", "Yes"), ("no", "No")]), d.say("other", "Does another agency have them open?", options=[("no", "No"), ("yes", "Yes")]), d.say("hospice", "Are they on hospice?", options=[("no", "No"), ("yes", "Yes")]), d.txt("Nobody sees this until the next check asks for it. It's how you test that a change is caught."), save="Set it")) if book else ""
        return k.desk("COV", j(tabs("COV"), d.stats(("To check now", str(len(due)), "The month turned, or a new period began", "warn" if due else "mint", Q(show="due")), ("Up to date", str(len(ok)), "Each has its next date", "mint", Q(show="ok")), ("Changed", str(len(told)), "Since care started", ""), ("Billing hasn't said it has it", str(len(new)), "On billing's list since it was found", "red" if new else "mint")), d.note("This is a stand-in", "FAITH isn't connected to a plan's line, so a check answers with what's on file. Once it's connected, these run by themselves at the referral, before each period and on the first of the month.", "violet"), news, d.flush("To check now" if show == "due" else "Up to date", j(d.table(["Patient", "Last checked", "Coverage", "Due since" if show == "due" else "Next check"], rows, empty="Every check is up to date."), turn), f"{len(due if show == 'due' else ok)}")),
            actions=[d.btn("Change what the stand-in says", open="line") if line else "", d.do(f"Check {len(due)} now", "/operations/coverage-checks/run", "primary", off=None if due else "Every check is up to date") if can else ""], dialogs=[line] if line else [])

    @k.change("/operations/coverage-checks/run", writes="eligibility-checks")
    def run_checks():
        """Every check that's due, at once. Each answer is written down with the day and the plan. What changed goes to billing the same day."""
        k.fresh()
        with k.seen() as c: l = [r["body"] for r in store.worked(c, "coverage-check") if r["body"]["late"]]; on = {r["patient_id"]: r["body"] for r in c.execute("select patient_id, body from record where source = 'patients' and patient_id = any(%s)", ([b["patient"] for b in l],))}
        says = plan_line(k.s, [b["patient"] for b in l]); n = found = 0
        with k.seen() as c:
            at = k.now(c).isoformat()[:16]
            for b in l:
                x = says.get(b["patient"]) or {}; pid = b["patient"]; pay = x.get("payer_id") or b["payer_id"] or (on.get(pid) or {}).get("payer_id"); active = x["active"] if x.get("active") is not None else b["active"] is not False; other, hosp = bool(x.get("other_agency_open")), bool(x.get("hospice")); n += 1; found += b["checked_at"] is not None and (pay != b["payer_id"] or active != (b["active"] is not False) or other and not b["other_agency"] or hosp and not b["hospice"])
                store.put(c, "eligibility-checks", store.new_key("eligibility", pid), dict(patient_id=pid, payer_id=pay, checked_at=at, why=WHY.get(b["late_why"], "Check"), active=active, other_agency_open=other, hospice=hosp, answered_by="A stand-in for the plan's line"), pid, why="Coverage check")
            k.note(c, "changed", "Coverage checks", None, checked=n, changed=found)
        return k.back(f"Checked {n}. " + (f"{many(found, 'change')} found, and billing has {'it' if found == 1 else 'them'} on today's list." if found else "Nothing changed."))

    @k.change("/operations/coverage-checks/told", writes="eligibility-checks")
    def billing_has_it():
        if g.me["role"] not in ("Biller", "Billing lead", "Coder", "Authorization clerk", "Founder"): return k.refuse("Billing's answer", None)
        with k.seen() as c:
            key = request.form.get("check", ""); x = store.get(c, "eligibility-checks", key)
            if not x: return k.refuse("A coverage check", None, 404)
            if x.get("told"): return k.back("Billing already has that one.")
            store.put(c, "eligibility-checks", key, dict(told=k.now(c).isoformat()[:19], told_by=g.me["person_id"]), x["patient_id"], why="Billing has the change"); k.note(c, "changed", "Billing has a coverage change", x["patient_id"])
        return k.back("Written down. It's off the list.")

    @k.change("/operations/coverage-checks/line", only={"Founder"}, writes="plan-line")
    def set_line():
        f = request.form
        with k.seen() as c:
            if not store.get(c, "patients", f.get("patient", "")): return k.back("Pick a patient.")
            pay = f.get("payer_id") or None
            if pay and not store.get(c, "payers", pay): return k.back("Pick a plan from the list.")
            store.put(c, "plan-line", f["patient"], dict(patient_id=f["patient"], payer_id=pay, active=f.get("active") != "no", other_agency_open=f.get("other") == "yes", hospice=f.get("hospice") == "yes"), f["patient"], why="What the stand-in says"); k.note(c, "changed", "The stand-in plan line", f["patient"])
        return k.back("Set. The next check finds it.")
