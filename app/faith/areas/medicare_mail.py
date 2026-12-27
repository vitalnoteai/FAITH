"""What goes to Medicare about a patient besides the claim (MCR): the notice that care started, and each finished assessment.

Nobody drew this page. FAITH counted down to both and nobody could send either one from a screen. Sending and being accepted are two
steps with two days, because Medicare counts the day it took the notice (HH-115). FAITH isn't connected to Medicare, so both go to a stand-in."""
from flask import g, request
import psycopg
from .. import engine, store
from ..engine.windows import many
from ..ui import desk as d
from ..ui.html import j
from ..words import short_day
from .growth import new

WAIT, YES, FEW = "Waiting", "Accepted", 40
KINDS = {"notices": "Notices that care started", "assessments": "Assessments"}
SHOW = {"send": "To send", "wait": "Waiting on Medicare", "back": "Sent back"}
BILLS = {"Biller", "Billing lead", "Administrator", "Founder"}

def routes(app, k):
    def heads(c, pids): return {r["patient_id"]: r["n"] for r in c.execute("select patient_id, (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients' and patient_id = any(%s)", (list(pids),))}
    def may_send(kind): return k.may_write("admission-notices") and g.me["role"] in BILLS if kind == "notices" else k.may_write("assessments")

    def notices(c):
        """Every notice still owed: {patient, soc, due, state, last}."""
        sent = {}
        for r in store.find(c, "admission-notices"): sent.setdefault((r["body"]["patient_id"], r["body"]["start_of_care"]), []).append(r["body"] | {"key": r["key"]})
        for r in store.worked(c, "clock"):
            if ":notice-of-admission:" not in r["key"] or r["body"]["state"] in ("closed",): continue
            soc = r["key"].rsplit(":", 1)[1]; l = sorted(sent.get((r["patient"], soc), []), key=lambda n: (n["sent"], n["key"])); last = l[-1] if l else None
            if last and last["reply"] in (YES, None): continue
            yield dict(id=f"{r['patient']}|{soc}", patient=r["patient"], what=f"Care started {short_day(soc)}", due=r["body"]["due"], state=r["body"]["state"], last=last, stage="send" if not last else "wait" if last["reply"] == WAIT else "back", sent=last and last["sent"], reply=last and last["reply"])
    def tests(c):
        for r in store.worked(c, "clock"):
            if ":send:" not in r["key"] or r["body"]["state"] in ("closed",) or r["body"]["state"].startswith("done"): continue
            x = store.get(c, "assessments", aid := r["key"].split(":send:", 1)[1])
            if x: yield dict(id=aid, patient=r["patient"], what=f"{x['reason_name']}, finished {short_day(x['completed'])}", due=r["body"]["due"], state=r["body"]["state"], last=x, stage="send" if not x.get("sent_to_medicare") else "wait" if x.get("medicare_reply") == WAIT else "back", sent=x.get("sent_to_medicare"), reply=x.get("medicare_reply"))
    LISTS = dict(notices=notices, assessments=tests)

    def lacks(pid, soc):
        """What Medicare needs before it takes a notice: a doctor's order and the first visit made, and a number to file it under."""
        p, ag = engine.chart(k.s, pid); info = p.info
        order = any("order" in (x["kind"] or "").lower() for x in p.all("documents")) or bool(p.all("orders"))
        return [n for n, bad in (("the first visit", not any(v["status"] == "done" and v["date"] == soc for v in p.all("visits"))), ("a doctor's order", not order), ("the Medicare number", not (info and info["member_number"]))) if bad]

    @new(k, app, "MCR", "/revenue/medicare", ["clock"], "Sent to Medicare", "The notice that care started, and each finished assessment: what's owed, what went, and what Medicare said.", "Sent isn't accepted. A late notice costs a thirtieth of the payment for each day, and the patient never pays for it.", area="Revenue", role="Biller")
    def page():
        k.fresh(whole=True); a = request.args; can_see = [x for x, s in (("notices", "admission-notices"), ("assessments", "assessments")) if k.may(s)]
        if not can_see: return k.refuse("What went to Medicare")
        kind = a.get("kind") if a.get("kind") in can_see else can_see[0]; show = a.get("show") if a.get("show") in SHOW else "send"; pid = a.get("for") or None
        with k.seen() as c:
            now = k.now(c); today = now.date().isoformat(); l = [x for x in LISTS[kind](c) if not pid or x["patient"] == pid]; H = heads(c, {x["patient"] for x in l}); k.note(c, "read", "What went to Medicare", pid, kind=kind, open=len(l))
        n = {s: [x for x in l if x["stage"] == s] for s in SHOW}
        if not a.get("show") and not n["send"]: show = next((s for s in SHOW if n[s]), "send")
        rows, dialogs = [], []; Q = lambda **q: "/revenue/medicare?" + "&".join(f"{x}={y}" for x, y in {"kind": kind, "show": show, "for": pid, **q}.items() if y); late = [x for x in l if x["state"] == "overdue"]
        for i, x in enumerate(sorted(n[show], key=lambda x: (x["due"] or "9999", x["patient"]))[:FEW]):
            act = ""
            if may_send(kind) and show != "wait": act = d.do("Send it" if show == "send" else "Send it again", "/revenue/medicare/send", "primary", kind=kind, id=x["id"])
            elif may_send(kind):
                dialogs.append(d.dialog(f"r{i}", "What came back?", d.form("/revenue/medicare/answer", d.say("reply", "Medicare's answer", options=[("yes", "Accepted"), ("no", "Sent back")], need=True), d.say("words", "What it said, if it was sent back", rows=2), save="Write it down", kind=kind, id=x["id"]))); act = d.btn("What came back?", tone="primary", open=f"r{i}")
            rows.append([d.sub(H.get(x["patient"], x["patient"]), x["patient"]), x["what"], d.sub(short_day(x["due"]) if x["due"] else "No date", "Late" if x["state"] == "overdue" else ""), {"send": "Not sent", "wait": f"Sent {short_day(x['sent'])}", "back": f"{x['reply']}"}[x["stage"]], act])
        ready = n["send"] if show == "send" else []; more = d.do(f"Send all {len(ready)}", "/revenue/medicare/send-all", ask=f"Send all {len(ready)} now?", kind=kind) if len(ready) > 1 and may_send(kind) and not pid else ""
        tabs = d.wrap("flex", *[d.btn(KINDS[x], f"/revenue/medicare?kind={x}" + (f"&for={pid}" if pid else ""), "primary" if x == kind else "") for x in can_see]) if len(can_see) > 1 else ""
        fine = "Medicare has to accept it within five days of the start of care. After that it takes a thirtieth off the payment for each day, and the patient can't be billed for it." if kind == "notices" else "Medicare has to have it within 30 days of the day the assessment was finished. A claim waits until it's accepted."
        return k.desk("MCR", j(tabs, d.stats(("To send", str(len(n["send"])), "Nothing has gone yet", "warn" if n["send"] else "mint", Q(show="send")), ("Waiting on Medicare", str(len(n["wait"])), "Sent, no answer yet", "", Q(show="wait")), ("Sent back", str(len(n["back"])), "Fix it and send it again", "red" if n["back"] else "mint", Q(show="back")), ("Late", str(len(late)), "Past the last day", "red" if late else "mint")), d.note("What the rule says", fine, "cyan"),
            d.flush(SHOW[show], d.table(["Patient", "What", "Due", "Where it stands", ""], rows, empty={"send": "Nothing is waiting to go.", "wait": "Nothing is waiting on an answer.", "back": "Nothing came back."}[show]), f"The first {FEW} of {len(n[show])}" if len(n[show]) > FEW else many(len(n[show]), "item")), d.note("This is a stand-in", "FAITH isn't connected to Medicare. Each one gets a made-up receipt, a person writes down the answer, and nothing leaves.", "violet")), title="Sent to Medicare", actions=[d.btn("Open the chart", f"/patients/{pid}") if pid and k.may("visits") else "", more], ctx=dict(patientId=pid) if pid else {}, dialogs=dialogs)

    def find(c, kind, id):
        c.execute("select pg_advisory_xact_lock(hashtext(%s))", (f"medicare {kind} {id}",)); return next((x for x in LISTS[kind](c) if x["id"] == id), None)
    def go(c, kind, x, now):
        """Sends one. Says why not when it can't go."""
        if x["stage"] == "wait": return f"It already went {short_day(x['sent'])}, and Medicare hasn't answered."
        slip = "Stand-in " + store.new_key("m").split("-")[-1][-6:].upper()
        if kind == "notices":
            pid, soc = x["id"].split("|")
            if no := lacks(pid, soc): return f"It can't go without {' and '.join(no)}."
            key = store.new_key("notice", pid); store.put(c, "admission-notices", key, dict(notice_id=key, patient_id=pid, start_of_care=soc, sent=now.date().isoformat(), reply=WAIT, receipt=slip, sent_by=g.me["person_id"], made_up=True), pid, why="Notice that care started")
        else:
            if x["last"].get("function_total") is None and x["last"]["reason"] in (1, 3, 4): return "The function scores aren't all in, so it isn't finished."
            store.put(c, "assessments", x["id"], dict(sent_to_medicare=now.date().isoformat(), medicare_reply=WAIT, receipt=slip, sent_by=g.me["person_id"]), x["patient"], why="Assessment sent to Medicare")
        k.note(c, "changed", "Sent to Medicare", x["patient"], kind=kind)

    @k.change("/revenue/medicare/send")
    def send_one():
        kind, id = request.form.get("kind"), request.form.get("id", "")
        if kind not in KINDS or not may_send(kind): return k.refuse("Sending to Medicare")
        k.fresh()
        with k.seen() as c:
            x = find(c, kind, id)
            if not x: return k.back("That one is already accepted, or it isn't yours to send. Nothing was sent.")
            try:
                with c.transaction(): no = go(c, kind, x, k.now(c))
            except psycopg.errors.InsufficientPrivilege: return k.refuse("Sending to Medicare for a patient who isn't yours", x["patient"])
        return k.back(no + " Nothing was sent." if no else "Sent, with a made-up receipt. It isn't accepted until Medicare says so.")

    @k.change("/revenue/medicare/send-all")
    def send_all():
        kind = request.form.get("kind")
        if kind not in KINDS or not may_send(kind): return k.refuse("Sending to Medicare")
        k.fresh(); n = 0; held = []
        with k.seen() as c:
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", (f"medicare {kind} all",)); now = k.now(c)
            for x in [x for x in LISTS[kind](c) if x["stage"] == "send"]:
                try:
                    with c.transaction(): no = go(c, kind, x, now)
                except psycopg.errors.InsufficientPrivilege: no = "It isn't yours to send."
                if no: held.append((x["patient"], no))
                else: n += 1
        return k.back(f"Sent {n}." + (f" {len(held)} didn't go: " + "; ".join(f"{p}, {w[:1].lower() + w[1:]}" for p, w in held[:3]) if held else ""))

    @k.change("/revenue/medicare/answer")
    def answered():
        kind, id, yes, words_ = request.form.get("kind"), request.form.get("id", ""), request.form.get("reply"), " ".join(request.form.get("words", "").split())[:300]
        if kind not in KINDS or not may_send(kind): return k.refuse("Medicare's answer")
        if yes not in ("yes", "no") or yes == "no" and not words_: return k.back("Pick what came back, and what it said if it was sent back.", again=True)
        k.fresh()
        with k.seen() as c:
            x = find(c, kind, id); today = k.now(c).date().isoformat()
            if not x or x["stage"] != "wait": return k.back("Nothing is waiting on an answer there.")
            got = YES if yes == "yes" else f"Sent back: {words_}"
            if kind == "notices": store.put(c, "admission-notices", x["last"]["key"], dict(reply=got, answered=today, answer_by=g.me["person_id"]), x["patient"], why="Medicare's answer")
            else: store.put(c, "assessments", x["id"], dict(medicare_reply=got, answered=today, answer_by=g.me["person_id"]), x["patient"], why="Medicare's answer")
            k.note(c, "changed", "Medicare's answer", x["patient"], kind=kind, accepted=yes == "yes")
        return k.back("Written down. Medicare has it." if yes == "yes" else "Written down. It's back on the list to fix and send again.")
