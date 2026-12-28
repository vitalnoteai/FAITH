"""Writing down what a doctor ordered (WOR): the first plan of care, a change to it, or care starting again after the hospital.

Nobody drew this page. The recertification order has its own window and its own page (episodes.py). This one covers the rest. A clinician types
what the doctor said, FAITH fills in nothing about how often anyone comes, and what's written waits in Orders for a signature like any other."""
import re, uuid
import psycopg
from flask import g, request
from .. import engine, store, words
from ..engine.windows import Book, many
from ..ui import care as v, desk as d
from ..ui.html import el, j
from ..words import short_day
from .episodes import a_day, lock, often
from .growth import new
from .patients import DECIDES, chart_page

KINDS = {"Plan of care": "The first order for this stretch of care: who comes, how often, and what for.", "Change of plan": "Something the doctor added, stopped or changed.", "Resume care": "What the doctor ordered after a hospital stay."}
LINES, FACTS = 5, 6
CODE = re.compile(r"[A-TV-Z]\d[0-9A-Z](\.[0-9A-Z]{1,4})?")          # the shape of an ICD-10-CM code. Whether it's the right one is the coder's to say

def standing(s, pid, today):
    """The stretch of care that's running: when it started, the period today falls in, and the orders already on file for it."""
    p, ag = engine.chart(s, pid); b = Book(p, ag); ep = b.eps[-1] if b.eps and not b.eps[-1].end else None
    if not ep: return None
    if not ep.rule: return None
    now = b.period(ep, today); return dict(soc=ep.soc, starts=now.starts, last=now.last, n=(ep.first["episode"] or 1), plan=[o for o in b.orders if o["taken"] and o["taken"] >= ep.soc.isoformat() and o["kind"] in ("Plan of care", "Recertification")], away=next((x for x in ep.stays if x.back), None))

def weeks_in(st, on): return -(-((st["last"] - max(st["starts"], on)).days + 1) // 7)

def routes(app, k):
    def doctors(c, near=()):
        """Everyone who can sign, by name, with the ones this referral names first."""
        off = {r["key"]: (r["body"].get("name") or "").replace(" (made up)", "") for r in store.find(c, "referral-offices")}
        return sorted(((r["key"], ", ".join(t for t in (r["body"].get("name"), r["body"].get("title")) if t) + (f" · {off[r['body']['office_id']]}" if r["body"].get("office_id") in off else "")) for r in store.find(c, "practitioners")), key=lambda x: (x[0] not in near, x[1]))
    def usual(c, pid, x):
        """Who the order most likely goes to. The doctor on the last order, or the one the referral says will follow, or the one who sent it. A person still picks."""
        o = next((r["body"].get("prescriber") for r in x.by.get("orders", []) if r["body"].get("prescriber")), None); r = next((r["body"] for r in x.by.get("referrals", []) if r["body"].get("decision") == "Accepted"), {})
        return o or r.get("following_practitioner"), None if o or r.get("following_practitioner") else r.get("ordering_practitioner")
    def said_there(c, x):
        """What the start of care note says about orders, goals and diagnoses, in the clinician's words, so nobody types from memory."""
        n = next((q for q in x.visits if q["status"] == "done" and q.get("note_id")), None); doc = n and store.get(c, "documents", n["note_id"])
        return (doc, n) if doc else (None, None)
    def allowed(): return g.me["role"] in DECIDES and k.may_write("orders")

    @new(k, app, "WOR", "/patients/<patientId>/orders/write", ["orders"], "Write down an order", "Put down what the doctor ordered, in the words they used, so it can go out for a signature.", "FAITH never fills in how often anyone comes. A clinician writes it, and the doctor signs it.", area="Clinical", role="Nurse or therapist")
    def write(patientId):
        pid = patientId; x, no = chart_page(k, pid)
        if no: return no
        if not allowed(): return k.refuse("Writing an order", pid)
        with k.seen() as c: now = k.now(c); st = standing(k.s, pid, now.date()); follow, sent = usual(c, pid, x); docs = doctors(c, [follow, sent]); doc, visit = said_there(c, x)
        back = d.btn("Back to the chart", f"/patients/{pid}")
        if not st: return k.desk("WOR", j(x.strip(), d.panel("Write down an order", d.txt("There's no care running, so there's nothing to order yet. The first visit has to be made first."))), title="Write down an order", actions=[back], ctx=dict(patientId=pid))
        first = not st["plan"]; want = request.args.get("kind"); kind = want if want in KINDS and not (want == "Plan of care" and not first) else "Plan of care" if first else "Resume care" if st["away"] else "Change of plan"; most = weeks_in(st, now.date())
        line = lambda i: d.wrap("often", el("select", el("option", "Discipline", value=""), *[el("option", t, value=n) for n, t in words.DISCIPLINE.items()], name="disc", cls="say", aria_label=f"Discipline, row {i}"), el("input", type="number", name="times", cls="say", min=1, max=21, aria_label=f"Visits per week, row {i}", placeholder="Visits a week"), el("input", type="number", name="weeks", cls="say", min=1, max=most, aria_label=f"Number of weeks, row {i}", placeholder="Weeks"))
        fact = lambda i: d.wrap("often two", el("input", type="text", name="dx", cls="say", maxlength=160, aria_label=f"Diagnosis {i}, in words", placeholder="The main reason for care" if i == 1 else "Another diagnosis"), el("input", type="text", name="code", cls="say", maxlength=8, aria_label=f"Code for diagnosis {i}, if you know it", placeholder="Code, if you know it"))
        tabs = d.wrap("flex", *[d.btn(t, f"/patients/{pid}/orders/write?kind={t.replace(' ', '+')}", "primary" if t == kind else "") for t in KINDS if (t == "Plan of care") == first or t == kind], style="flex-wrap:wrap")
        said = [l.strip() for l in re.split(r"\n+", (doc or {}).get("text") or "") if l.strip()]
        side = j(d.panel("What the note from the first visit says" if visit and visit["visit_type"] == "SOC" else "What the last note says", d.stack(*[d.txt(l) for l in said][:14], d.btn("Open the note", f"/patients/{pid}?tab=records&show=documents#{visit['note_id']}")) if doc else d.txt("No signed note is on file yet.")),
            d.panel("The orders on file", d.stack(*[d.row(d.sub(f"{o['kind']}, {short_day(o['taken'])}", often(o["frequencies"]) or (o["text"] or "")[:140]), d.tag("Signed", "mint") if o["signed"] else d.tag("Not signed", "warn")) for o in reversed(st["plan"])]) if st["plan"] else d.txt(f"None yet. Nobody can put {x.head['first']}'s other visits on the schedule until there's one.")))
        why = {"Plan of care": "What it's for", "Change of plan": "What the doctor said", "Resume care": "What the doctor said"}[kind]
        form = d.form(f"/patients/{pid}/orders/write", d.txt(KINDS[kind]), d.say("doctor", "Which doctor", options=[("", "Pick one"), *docs], value=follow or "", need=True, hint=None if follow else "The referral doesn't say who will follow this patient, so ask before you pick." if first else None), d.say("taken", "Day the doctor gave it", "date", now.date().isoformat(), min=st["soc"].isoformat(), max=now.date().isoformat(), need=True),
            *([v.label("Extra visits, on top of the plan"), d.wrap("often three", el("select", el("option", "Nobody extra", value=""), *[el("option", t, value=n) for n, t in words.DISCIPLINE.items()], name="more_disc", cls="say", aria_label="Who comes an extra time"), el("input", type="number", name="more", cls="say", min=1, max=14, aria_label="How many extra visits", placeholder="How many"), el("input", type="date", name="more_by", cls="say", min=now.date().isoformat(), max=st["last"].isoformat(), aria_label="By what day")), d.txt("The last day it can happen goes in the third box. The rest of the plan stays the way it is.")] if kind == "Change of plan" else []),
            v.label("Visit frequency by discipline" if first else "Change visit frequency by discipline"), *[line(i) for i in range(1, LINES + 1)], d.txt(f"For a change in frequency, repeat the discipline in the next row. Its visits begin when the previous schedule ends. This period ends {short_day(st['last'].isoformat())}, {many(most, 'week')} from now." + ("" if first else " Leave these empty if the visits stay as they are. If you fill one in, it takes the place of what was ordered for that discipline from this day on.")),
            d.say("words", why, rows=3, need=True, hint="In your words. The skilled need it answers" if first else "As close to their words as you can"), d.say("goals", "Goals", rows=2, need=True, hint="What the patient wants to be able to do, and how you'll know") if first else "", v.label("Diagnoses") if first else "", *([fact(i) for i in range(1, FACTS + 1)] if first else []),
            d.txt("Use the words a doctor wrote. The coder checks the codes before a claim.") if first else "", d.say("read_back", "I read it back to the doctor or the office, and they said yes", "checkbox"), d.note("It isn't signed yet", "After saving, send the unsigned order to the doctor’s office for signature.", "cyan"), save="Write the order", kind=kind)
        return k.desk("WOR", j(x.strip(), d.cols(1.5, 1, d.panel(kind, d.stack(tabs, form)), side)), title="Write down an order", actions=[back], ctx=dict(patientId=pid))

    @k.change("/patients/<pid>/orders/write", writes="orders")
    def write_it(pid):
        t = request.form; k.fresh(); kind = t.get("kind"); to = f"/patients/{pid}/orders/write"; bad = lambda m: k.back(m, to=f"{to}?kind={(kind or '').replace(' ', '+')}", again=True)
        if not allowed(): return k.refuse("Writing an order", pid)
        if kind not in KINDS: return k.back("Pick what kind of order it is.", to=to, again=True)
        with k.seen() as c:
            lock(c, f"{pid} order"); now = k.now(c); st = standing(k.s, pid, now.date()) if store.get(c, "patients", pid) else None
            if not st: return k.refuse("Care that's running", pid, 404)
            if kind == "Plan of care" and st["plan"]: return k.back(f"The plan of care is already here, taken {short_day(st['plan'][0]['taken'])}. Nothing was added.", to=f"/orders/{st['plan'][0].key}")
            if kind != "Plan of care" and not st["plan"]: return bad("Write the plan of care first. There's nothing to change yet.")
            doc = store.get(c, "practitioners", t.get("doctor", "")); day = a_day(t.get("taken")); said, goals = (re.sub(r"\s+", " ", t.get(n, "")).strip().rstrip(".") for n in ("words", "goals")); most = weeks_in(st, day) if day else 0
            if not doc: return bad("Pick the doctor who gave the order.")
            if not day or not st["soc"] <= day <= now.date(): return bad(f"The day has to fall between {short_day(st['soc'].isoformat())} and today.")
            lines = [y for y in zip(t.getlist("disc"), t.getlist("times"), t.getlist("weeks")) if any(y)]
            if (first := kind == "Plan of care") and not lines: return bad("Say who comes, how many visits a week and for how many weeks.")
            if any(n not in words.DISCIPLINE or not i.isdigit() or not w.isdigit() or not 1 <= int(i) <= 21 or int(w) < 1 for n, i, w in lines): return bad("For each schedule, select a discipline and enter visits per week and number of weeks.")
            if over := next((n for n in {y[0] for y in lines} if sum(int(w) for m, _, w in lines if m == n) > most), None): return bad(f"{words.DISCIPLINE[over]} runs past the end of the period. {many(most, 'week')} {'is' if most == 1 else 'are'} left in it.")
            if not said or first and not goals: return bad("Write what it's for and the goals." if first else "Write what the doctor said.")
            if re.search(r"\bgoals:", said, re.I): said = re.sub(r"\bgoals:", "Goals are", said, flags=re.I)          # the chart reads the goals from the words after "Goals:"
            dx = [(a.strip(), b.strip().upper()) for a, b in zip(t.getlist("dx"), t.getlist("code")) if a.strip() or b.strip()] if first else []
            if first and not dx: return bad("Write the main diagnosis, in a doctor's words.")
            if any(not a for a, _ in dx): return bad("A code needs its words beside it.")
            if no := next((b for _, b in dx if b and not CODE.fullmatch(b)), None): return bad(f"{no} isn't the shape of a diagnosis code. Fix it, or leave it empty for the coder.")
            x = [t.get(n, "").strip() for n in ("more_disc", "more", "more_by")] if kind == "Change of plan" else [""]; by = a_day(x[-1]) if any(x) else None
            if any(x) and not (x[0] in words.DISCIPLINE and x[1].isdigit() and 1 <= int(x[1]) <= 14 and by): return bad("For an extra visit, say who comes, how many times and by what day.")
            if any(x) and not now.date() <= by <= st["last"]: return bad(f"The extra visit has to be made between today and {short_day(st['last'].isoformat())}.")
            more = [dict(discipline=x[0], visits=int(x[1]), by=by.isoformat())] if any(x) else None
            freqs = [dict(weeks=int(w), discipline=n, visits_a_week=int(i)) for n, i, w in lines]; key = f"{pid}-O{uuid.uuid4().hex[:6]}"
            text = f"Certification {st['starts']} to {st['last']}. {often(freqs)}. Purpose: {said[:600]}. Goals: {goals[:400]}." if first else (f"{said[:600]}." + (f" {many(more[0]['visits'], 'extra ' + words.DISCIPLINE[more[0]['discipline']].lower() + ' visit')} by {short_day(more[0]['by'])}, on top of the plan." if more else "") + (f" From this day: {often(freqs)}." if freqs else "")) if kind == "Change of plan" else "Resume home health after the hospital stay. " + (f"{often(freqs)}. " if freqs else "") + f"{said[:600]}."
            try:
                with c.transaction(): store.put(c, "orders", key, dict(order_id=key, patient_id=pid, kind=kind, text=text, taken=day.isoformat(), taken_by=g.me["person_id"], prescriber=t["doctor"], route=doc.get("signs_through") or "Phone", episode=st["n"], diagnoses=[dict(code=b or None, words=a) for a, b in dx] or None, extra=more, frequencies=freqs or None, sent=None, signed=None, made_up=True, here=True, **(dict(read_back=dict(by=g.me["person_id"], name=g.me["name"], at=now.isoformat()[:19])) if t.get("read_back") else {})), pid, why=f"Wrote down an order: {kind.lower()}")
            except psycopg.errors.InsufficientPrivilege: return k.refuse("An order for a patient who isn't yours", pid)
            k.note(c, "changed", "Wrote down an order", pid, kind=kind, order=key)
        return k.back("Written, not signed yet. It goes to the doctor's office next.", to=f"/orders/{key}")
