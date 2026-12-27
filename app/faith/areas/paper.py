"""How good the paper is, beside how the patients did (HH-711). Whether anyone is being turned away (HH-709). And what each finished episode
taught, going back to where it started once a clinical lead approves it (HH-712)."""
import re
from datetime import timedelta
from urllib.parse import quote, urlencode
from flask import g, request
from .. import store
from ..engine.lines import many
from ..engine.loop import WHOLE
from ..engine.paper import GROUPS, KINDS
from ..rules.dates import moment
from ..ui import desk as d
from ..ui.html import el, j
from ..words import short_day
from .growth import new
from .partners import clock, plain, said

SAYS = {"medicine_lists_disagree": "Medicine lists disagree", "first_visit_late": "First visit late", "visit_note_wrong_problem": "The visit note was about something else", "homebound_contradicted": "Two accounts of leaving home", "visit_note_out_of_window": "The visit note was too old or too late", "visit_note_missing": "No visit note",
    "open_with_another_agency": "Open with another agency", "note_copied_forward": "The same vital signs, visit after visit", "diagnosis_not_in_doctors_record": "A diagnosis the doctor's record doesn't have", "unsigned_note_on_claim": "An unsigned note on a claim", "ordered_visit_not_made": "An ordered visit nobody made", "need_ended_visits_went_on": "Visits after the need ended",
    "scores_contradict": "Function scores that don't agree", "goal_said_met_and_not_met": "A goal called met and not met", "wrong_person_did_assessment": "The wrong person did the assessment", "order_vs_note": "The order and the note disagree", "visits_past_approval": "Visits past the approval"}
WHAT = {"Referrals": "Every page the office owed was there the day it came", "Visits": "The note was signed by the next day", "Orders": "It says what, how often or how much longer, and what for"}
LEADS = ("Patient care manager", "Branch manager", "Director of nursing")

def routes(app, k):
    def places(): return ("All", "North", "South", "East", "West") if g.me["branch"] in (None, "", "All") else (g.me["branch"],)
    def heads(c, pids): return {r["patient_id"]: r["n"] for r in c.execute("select patient_id, (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients' and patient_id = any(%s)", (list(pids),))} if k.may("patients") else {}
    def tabs(on, Q): return d.wrap("flex pad", *[d.btn("Every branch" if x == "All" else x, Q(branch=x), "primary" if on == x else "") for x in places()]) if len(places()) > 1 else ""

    @new(k, app, "DOQ", "/quality/paper", ["paper", "paper-group"], "The record, beside the care", "Six counts for referrals, visits and orders, next to how the patients did.", "The two are never added together. Good paper with a poor result is a question about care. Poor paper with a good result is a question about the record.", area="Quality & compliance", role="Quality lead")
    def paper():
        k.fresh(whole=True); a = request.args; br = a.get("branch") if a.get("branch") in places() else places()[0]; pick = a.get("group") if a.get("group") in GROUPS.values() else None; Q = lambda **q: "/quality/paper?" + urlencode({x: y for x, y in {"branch": br, "group": pick or "", **q}.items() if y})
        with k.seen() as c:
            rows = {r["body"]["kind"]: r["body"] for r in store.worked(c, "paper") if r["body"]["branch"] == br}; l = [{**r["body"], "key": r["key"], "branch": r["branch"]} for r in store.worked(c, "paper-group") if br == "All" or r["branch"] == br]; mine = sorted((x for x in l if x["group"] == pick), key=lambda x: x["ended"], reverse=True) if pick else []; names = heads(c, {x["patient"] for x in mine}); k.note(c, "read", "The record, beside the care", branch=br)
        share = lambda x: j(el("b", f"{x['count']:,} of {x['of']:,}"), d.wrap("muted small", f"{100 * x['count'] / x['of']:.0f}%" if x["of"] else "")) if x else el("span", "Not counted here", cls="muted")
        def cell(t, r):
            if t == "whole": return j(el("b", f"{r['whole']:,} of {r['count']:,}"), d.wrap("muted small", WHAT[r["kind"]]))
            if t == "mismatches": n = sum(r["mismatches"].values()); return j(el("b", f"{n:,}"), *[d.wrap("muted small", f"{SAYS.get(x, x)}: {y}") for x, y in sorted(r["mismatches"].items(), key=lambda z: -z[1])[:4]]) if n else "None"
            if t == "days": return j(el("b", f"{r['days']:g} day{'' if r['days'] == 1 else 's'}" if r["days"] is not None else "Nothing to fix yet"), d.wrap("muted small", f"{r['waited_on']}. {r['waiting']} still waiting"))
            if t == "changed": return j(el("b", len(r["changed"])), *[d.wrap("muted small", f"{x['record']}: {x['why']}") for x in r["changed"][:2]])
            if t == "carried": return share(r["carried"])
            return j(share(r["shown"]), d.wrap("muted small", r["shown"]["words"]), d.wrap("muted small", f"{r['measured']['count']:,} of {r['measured']['of']:,} measured something" if r["measured"] else ""))
        six = [("whole", "Whole when it arrived"), ("mismatches", "Where the four voices disagree"), ("days", "Days to fix, and who it waited on"), ("changed", "Changed after signing, and why"), ("carried", "Carried forward from the last one"), ("shown", "Skilled need shown in their own findings")]
        table = d.flush("The record", d.table(["", *KINDS], [[el("b", t), *[cell(x, rows[kd]) for kd in KINDS]] for x, t in six], stacks=True) if rows else d.wrap("pad", d.txt("Nothing has been counted yet.")), d.txt(f"{sum(r['unread'] for r in rows.values())} couldn't be read" if rows else ""))
        count = {n: sum(x["group"] == n for x in l) for n in GROUPS.values()}; none = [x for x in l if not x["group"]]; box = lambda whole, good: (lambda n: el("a", el("b", n, cls="mint" if whole and good else "warn"), d.wrap("strong", f"{count[n]}", style="font-size:1.8rem"), el("span", many(count[n], "patient").split(" ", 1)[1], cls="muted small"), href=Q(group=n), cls="well", aria_current="true" if pick == n else None, style="display:grid;gap:4px;padding:16px;text-decoration:none;color:inherit" + (";outline:2px solid var(--cyan)" if pick == n else "")))(GROUPS[(whole, good)])
        four = d.panel("The patients whose care has ended", d.stack(d.wrap("grid2", el("div", d.sub("Did as expected or better", "")), el("div", d.sub("Did worse", "")), style="display:grid;grid-template-columns:1fr 1fr;gap:12px"), el("div", box(True, True), box(True, False), box(False, True), box(False, False), style="display:grid;grid-template-columns:1fr 1fr;gap:12px"), d.txt("The top two had a whole record. The bottom two didn't."),
            d.note("How each side is decided", "The record is whole when the packet was whole on arrival, every visit has a signed note and every order is signed. The patient did worse when they went to the hospital without a plan to, died, or changed less in function than three in four patients who came for the same reason.", "cyan"), d.txt(f"{len(none)} aren't in a group, because the record can't say how they did.") if none else ""), d.txt(f"{len(l) - len(none)} patients"))
        list_ = d.flush(pick, d.table(["Patient", "Care ended", "The record", "How they did"], [d.R(d.sub(names.get(x["patient"], x["patient"]), x["patient"]), short_day(x["ended"]), "Whole" if not x["missing"] else ", ".join(x["missing"]), x["why"], href=k.url("CL01", patientId=x["patient"])) for x in mine[:60]], empty="Nobody is in this group.", stacks=True), d.btn("Close", Q(group=""))) if pick else ""
        return k.desk("DOQ", j(tabs(br, Q), d.stack(table, four, list_)), actions=[d.btn("What episodes taught", k.url("LOP")) if k.url("LOP") else "", d.btn("Who we say yes to", k.url("ACC")) if k.url("ACC") else ""])

    # ---- HH-709

    @new(k, app, "ACC", "/quality/acceptance", ["acceptance"], "Who we say yes to", "The share of referrals accepted, for each group of patients, now and before.", "If one group starts hearing no more often than chance explains, the administrator and compliance are told that day.", area="Quality & compliance", role="Administrator and compliance")
    def acceptance():
        k.fresh(whole=True)
        with k.seen() as c: l = [r["body"] for r in store.worked(c, "acceptance")]; k.note(c, "read", "Who we say yes to")
        told = [x for x in l if x["dropped"]]; ran = max((x["ran_at"] for x in l), default=None); share = lambda x: f"{x['accepted']} of {x['decided']}" + (f", {100 * x['accepted'] / x['decided']:.0f}%" if x["decided"] >= 20 else "")
        top = d.note("Somebody should look at this today", " ".join(x["words"] for x in told), "red") if told else d.note("No group is hearing no more often than chance explains", "Small groups move by chance, so the counts always show.", "mint")
        parts = [d.flush(kind, d.table(["Group", "Before", "Last 30 days", ""], [d.R(el("b", x["value"]), share(x["before"]), share(x["lately"]), d.tag("Dropped", "red") if x["dropped"] else "") for x in sorted((x for x in l if x["group"] == kind), key=lambda x: (not x["dropped"], x["value"]))], stacks=True)) for kind in ("How sick", "Payer", "Age", "Branch", "Reason for care") if any(x["group"] == kind for x in l)]
        behind = [d.flush(f"{x['value']}: the referrals we declined", d.table(["Referral", "Open it"], [d.R(r, d.icon("chevron"), href=(k.url("RF01", patientId=r.removeprefix("RFL-")) if k.may("patients") else None)) for r in x["declined"][:30]], stacks=True)) for x in told]
        return k.desk("ACC", d.stack(top, *behind, *parts, d.txt(f"This check last ran {clock(ran)}. It runs every time the day moves or a referral is decided." if ran else "This check hasn't run yet.")))

    # ---- HH-712

    @new(k, app, "LOP", "/quality/taught", ["loop-line"], "What each episode taught", "One change for the office, whether the promise held, and one question for the next patient like this one.", "Nothing goes out until a clinical lead approves it. An office only ever hears about a patient it sent.", area="Quality & compliance", role="Patient care manager")
    def taught():
        k.fresh(whole=True); a = request.args; show = a.get("show") if a.get("show") in ("waiting", "approved", "dropped") else "waiting"; Q = lambda **q: "/quality/taught?" + urlencode({x: y for x, y in {"show": show, **q}.items() if y})
        with k.seen() as c:
            now = k.now(c); l = [{**r["body"], "key": r["key"]} for r in store.worked(c, "loop-line")]; rows = sorted((x for x in l if x["state"] == show), key=lambda x: (x["ended"], x["key"]), reverse=True); sel = next((x for x in rows if x["key"] == a.get("for")), rows[0] if rows else None); names = heads(c, {x["patient"] for x in rows[:12] + [sel]} if sel else ()); k.note(c, "read", "What an episode taught", sel and sel["patient"])
        pick = d.wrap("flex pad", *[d.btn(f"{t} ({sum(x['state'] == s for x in l)})", "?" + urlencode(dict(show=s)), "primary" if s == show else "") for s, t in (("waiting", "Waiting for you" if g.me["role"] in LEADS else "Waiting"), ("approved", "Approved"), ("dropped", "Dropped"))]); n = max(1, -(-len(rows) // 12)); p = min(max(1, int(a["p"]) if a.get("p", "").isdecimal() else 1), n); part = rows[(p - 1) * 12:p * 12]
        table = d.flush("Finished episodes", j(d.table(["Patient", "Ended", "Office", "What it taught"], [d.R(d.sub(names.get(x["patient"], x["patient"]), x["patient"]), short_day(x["ended"]), plain(x["office_name"]), x["because"], href=Q(**{"for": x["key"], "p": p if p > 1 else ""}), on=x is sel) for x in part], empty="Nothing here.", stacks=True), d.wrap("pad flex", d.btn("Newer", Q(p=p - 1), off=None if p > 1 else "These are the newest"), d.btn("Older", Q(p=p + 1), off=None if p < n else "These are the oldest"), d.txt(f"Page {p} of {n}")) if n > 1 else ""), d.txt(many(len(rows), "episode")))
        if sel:
            can = k.may_write("loop-lesson") and sel["state"] == "waiting"; base = "/quality/taught/" + quote(sel["key"])
            body = d.form(base, d.say("change", f"One change for {plain(sel['office_name'])}", rows=3, value=sel["change"], need=True), d.row("Did the promise hold?", el("b", sel["promise"], cls="mint" if sel["held"] else "warn" if sel["held"] is False else "")), d.say("question", "One question for the next patient like this one", rows=4, value=sel["question"], need=True), d.txt(f"{plain(sel['office_name'])} sees the change, and nothing about who it came from. The next nurse with a patient here for the same reason sees the question, and nothing about whose it was."), save="Approve and send both", show=show) if can else d.stack(d.sub("For the office", sel["change"]), d.row("Did the promise hold?", el("b", sel["promise"])), d.sub("For the next patient like this one", sel["question"]), d.note(sel["state"].capitalize(), f"{sel['by']}, {clock(sel['at'])}" if sel["by"] else "A clinical lead decides this.", "mint" if sel["state"] == "approved" else "cyan"))
            side = d.panel(names.get(sel["patient"], sel["patient"]), d.stack(d.sub(sel["reason"][:1].upper() + sel["reason"][1:], sel["result"]), body, d.wrap("flex", d.do("Nothing to teach here", base + "/drop", show=show) if can else "", d.btn("Open the chart", k.url("CL01", patientId=sel["patient"])) if k.url("CL01", patientId=sel["patient"]) else "")), d.txt(sel["because"]))
        else: side = d.panel("Nothing is waiting", d.txt("Every finished episode has an answer."))
        return k.desk("LOP", j(pick, d.cols(1.3, 1, table, side)))

    def decide(key, state):
        with k.seen() as c:
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("loop " + key,)); x = next((r["body"] for r in store.worked(c, "loop-line", key=key)), None); to = "/quality/taught"
            if not x: return k.refuse("What an episode taught", None, 404)
            if store.get(c, "loop-lesson", key): return k.back("Somebody already decided this one.", to=to)
            change, question = said("change") or x["change"], said("question") or x["question"]; p = store.get(c, "patients", x["patient"]) or {}
            if state == "approved":
                about = {w.lower() for f_ in ("first", "last", "preferred") for w in re.findall(r"\w{3,}", p.get(f_) or "")} | {x["patient"].lower(), *([p["born"]] if p.get("born") else [])}; text_ = f"{change} {question}".lower()
                if any(re.search(rf"(?<!\w){re.escape(w)}(?!\w)", text_) for w in about) or re.search(r"\bMU-?\d{3,}|\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}/\d{1,2}/\d{2,4}\b", text_, re.I): return k.back("Take out the name, number or date first. These words leave this patient's chart.", again=True, to=to + "?" + urlencode({"for": key}))
                if len(change) < 8 or len(question) < 8: return k.back("Fill in both, or choose nothing to teach.", again=True, to=to + "?" + urlencode({"for": key}))
            store.put(c, "loop-lesson", key, dict(episode_key=key, patient=x["patient"], office=x["office"], reason=x["reason"], change=change, question=question, held=x["held"], state=state, by=g.me["person_id"], by_name=g.me["name"], at=k.now(c).isoformat(timespec="minutes")), x["patient"], why="What an episode taught"); k.note(c, "changed", "What an episode taught", x["patient"])
        return k.back("Approved. The office sees the change, and the next nurse sees the question." if state == "approved" else "Dropped. Nothing goes out.", to=to)
    @k.change("/quality/taught/<key>", writes="loop-lesson", only=LEADS)
    def approve(key): return decide(key, "approved")
    @k.change("/quality/taught/<key>/drop", writes="loop-lesson", only=LEADS)
    def drop(key): return decide(key, "dropped")
