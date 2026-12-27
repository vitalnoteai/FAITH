"""When the chart is down (HH-691, nobody drew it). Today's visits, addresses, allergies and high-risk medicines, each with how old it is,
so everybody can finish the day. When the chart is back, what was written here meanwhile sits beside what the chart says, and a person
settles what doesn't match. outage.py does the matching. This page only shows it."""
from datetime import datetime, timedelta
from flask import g, request
from .. import line, outage, people, store, words
from ..ui import desk as d
from ..ui.html import el, hidden, j, post
from ..words import VISIT, short_day
from .growth import new

many = lambda n, one, more=None: f"{n:,} {one if n == 1 else more or one + 's'}"
clock = lambda t: f"{datetime.fromisoformat(str(t)[:16]):%-I:%M %p}" if t and "T" in str(t) else ""
def stamp(t): t = str(t).replace(" ", "T"); return f"{short_day(t)}, {clock(t)}"
def ago(t, now):
    """How old a fact is, the way a person says it."""
    if not t: return "nobody wrote down when"
    n = int((now - datetime.fromisoformat(str(t)[:16].replace(" ", "T"))).total_seconds() // 60)
    return "just now" if n < 2 else f"{n} minutes ago" if n < 90 else f"{round(n / 60)} hours ago" if n < 1440 else many(n // 1440, "day") + " ago"
MADE = {"done": ("Done", "mint"), "missed": ("Not made", "red"), "held": ("On hold", "warn")}

def routes(app, k):
    def says(b, names):
        """One side of a visit, in words."""
        if not b: return d.txt("Nothing about this visit")
        return d.sub(f"{MADE.get(b['status'], ('Still to do', ''))[0]}, {short_day(b['date'])}" + (f", {clock(b['start'])} to {clock(b['end']) or 'not left yet'}" if b.get("start") else ""), names.get(b.get("staff_id"), "Nobody yet") + (f". {b['missed_reason']}" if b.get("missed_reason") else ""))

    @new(k, app, "DWN", "/operations/downtime", ["visits"], "When the chart is down", "Today's visits, addresses, allergies and high-risk medicines, each with how old it is, and what to settle when the chart is back.", "Nothing here waits on the chart. What was written in FAITH stands until a person says the chart is right.", area="Operations", role="Everyone who sees patients")
    def down_page():
        me = g.me; mine = me["role"] in ("RN", "LPN", "PT", "PTA", "OT", "COTA", "ST", "MSW", "AIDE")
        with k.seen() as c:
            now = k.now(c); today = now.date().isoformat(); off = outage.down(c); o = outage.last(c); names = k.names(c); rows = people.on_day(c, today, me["person_id"] if mine else None); safe = outage.safety(c, [r["patient_id"] for r in rows], k.may)
            k.note(c, "read", "Today's visits with allergies and high-risk medicines", None, visits=len(rows)); past = [dict(r["body"], key=r["key"]) for r in store.find(c, "outage")] if k.may("outage") else []
            match = c.execute("select record_key key, patient_id pid, body from record where source = 'outage-match' and body->>'outage' = %s order by body->>'state' <> 'open', record_key", (o["key"],)).fetchall() if o else []; who = people.names_of(c, [m["pid"] for m in match]); quiet = outage.silent(c, o) if o and not off else []
            late = [r for r in c.execute("select body from record where source = 'vendor-notices' and body->>'notice' ilike 'chart%%down%%' and body->>'date' <= %s order by body->>'date' desc limit 6", (today,)).fetchall()] if k.may("vendor-notices") else []; since = c.execute("select count(distinct (source, record_key)) n from part join batch using (batch_id) where added_by <> all(%s) and known_at >= %s and patient_id is not null and source not in ('chart-activity')", (["FAITH-LOADER", "FAITH-ENGINE"], off)).fetchone()["n"] if off else 0
        writes = k.may_write("outage-match"); boss = me["real_role"] == "Founder"; heard = off or now
        made = sum(r["body"]["status"] == "done" for r in rows); not_made = sum(r["body"]["status"] == "missed" for r in rows); to_go = len(rows) - made - not_made
        band = d.note(f"The chart hasn't answered since {stamp(off)}", f"That's {ago(off, now)}. What's below is what it said then, with everything your team wrote in FAITH since. Visits, notes and signatures work as usual, here and on the phones. Notes go to the chart when it's back.", "warn") if off else d.note("The chart is answering", f"This page works the same way if it stops. Everything on it was read {stamp(now)}, and each fact says when FAITH last heard it.", "mint")
        lost = d.note(f"{many(len(rows.lost), 'visit')} {'is' if len(rows.lost) == 1 else 'are'} missing from this list", "The visit is on the schedule and the patient's record didn't come. Call the office before you count this day as whole.", "red") if rows.lost else ""

        def facts(r):
            s = safe.get(r["patient_id"]) or {}; b = r["body"]; when = clock(b.get("start") or b.get("planned_start")) or "No time yet"; risky = s.get("risky")
            meds = d.txt("Your job doesn't open medicines. Ask the nurse on the case.") if risky is None else d.stack(*[d.sub(m["words"], f"{words.low(m['group'])}, heard {ago(m['at'], now)}" if m["group"] else f"Heard {ago(m['at'], now)}") for m in risky]) if risky else d.sub("None on this list" if s["medicines"] else "No list on file", f"{many(s['medicines'], 'medicine')}, heard {ago(s['medicines_at'], now)}" if s["medicines"] else "Ask before care starts")
            tone = MADE.get(b["status"], ("To do", "cyan")) if not b.get("arrived") or b["status"] != "scheduled" else ("There now", "violet")
            return d.R(d.sub(when, VISIT.get(b["visit_type"], b["visit_type"]) + ("" if mine else ", " + names.get(b.get("staff_id"), "nobody yet"))), d.sub(f"{r['first']} {r['last']}", j(s.get("address") or "No address on file", el("br"), f"Heard {ago(s.get('address_at'), now)}", j(". ", el("span", s["phone"], style="white-space:nowrap")) if s.get("phone") else "")),
                       d.sub(s.get("allergies") or "Not written down", f"Heard {ago(s.get('allergies_at'), now)}" if s.get("allergies") else "That isn't the same as none"), meds, d.tag(*tone), id=f"at-{r['record_key']}", href=None)
        day = d.flush("My visits today" if mine else "Today's visits", j(wrap_(d.search_box("#dwn-day tbody tr", "A patient, a clinician or a street")) if len(rows) > 12 else "", d.table(["When", "Patient and address", "Allergies", "High-risk medicines", "Where it stands"], [facts(r) for r in sorted(rows, key=lambda r: (names.get(r["body"].get("staff_id"), "~") if not mine else "", r["body"].get("start") or r["body"].get("planned_start") or "9", r["record_key"]))], empty="FAITH read the whole day, and nobody has a visit." if not rows.lost else "Nothing on this list could be read whole.", stacks=True, id="dwn-day")), el("button", "Print this list", cls="btn small", type="button", data_print=True))

        def side(m):
            b = m["body"]; twice = bool(b.get("other")); label = f"{who.get(m['pid'], m['pid'])}, {VISIT.get(b['here'].get('visit_type'), 'visit').lower()}"
            what = "The chart gained a visit like it, under another number" if twice else "Differs: " + ", ".join(words.low(n) for f, n in outage.SAME if f in b["differs"]) + "."
            return d.R(el("label", el("input", type="checkbox", name="key", value=m["key"], form="settle", aria_label=label) if writes and b["state"] == "open" else "", d.sub(label, what), cls="tick"), says(b["here"], names), says(b["chart"], names),
                       d.tag("Somebody has to say", "warn") if b["state"] == "open" else d.stack(d.tag("Two visits" if twice and b["kept"] == "chart" else "The chart was right" if b["kept"] == "chart" else "FAITH was right", "mint"), d.txt(f"{b['by_name']}, {stamp(b['settled_at'])}. {b.get('why') or ''}")))
        todo = [m for m in match if m["body"]["state"] == "open"]; done_ = [m for m in match if m["body"]["state"] == "settled"]; fine = [m for m in match if m["body"]["state"] in ("same", "alone")]
        settle = d.flush(f"{many(len(todo), 'visit')} to settle", j(d.table(["Visit", "Written in FAITH", "What the chart says", "Where it stands"], [side(m) for m in todo + done_], stacks=True, id="dwn-match"),
            wrap_(post("/operations/downtime/settle", d.stack(d.say("why", "Anything to add", maxlength=200, value=""), d.flex(el("button", "FAITH is right", cls="btn primary", name="keep", value="here"), el("button", "The chart is right", cls="btn", name="keep", value="chart")), d.txt("Tick one or more visits first. A note signed in FAITH stays either way. If the chart's visit is a second visit and not the same one, choose the chart and both stay.")), id="settle", cls="asks")) if writes and todo else wrap_(d.txt("Whoever schedules for the branch settles these.")) if todo else ""), d.tag("Nothing is there twice", "mint")) if todo or done_ else ""
        agreed = d.panel("Matched", d.rows([("Written in FAITH, and the chart had nothing", str(sum(m["body"]["state"] == "alone" for m in match))), ("The same in both", str(sum(m["body"]["state"] == "same" for m in match))), ("Settled by a person", str(len(done_))), ("Still to settle", d.tag(str(len(todo)), "warn" if todo else "mint"))])) if match else ""
        unsaid = d.flush("Nobody has said if these were made", d.table(["Visit", "Who"], [[d.sub(f"{r['first']} {r['last']}", f"{VISIT.get(r['body']['visit_type'], 'Visit')}, {short_day(r['body']['date'])}"), names.get(r["body"].get("staff_id"), "Nobody yet")] for r in quiet], stacks=True), d.link("On the schedule", k.url("OP05")) if k.url("OP05") else "") if quiet else ""
        ends = f"{stamp(o['from'])} to {stamp(o['to'])}" if o and o.get("to") else ""
        log = d.panel("Times the chart was down", d.stack(*[d.row(d.sub(f"{stamp(x['from'])}" + (f" to {stamp(x['to'])}" if x.get("to") else ""), f"{many(sum(x['matched'].values()), 'visit')} matched afterward" if x.get("matched") else "It isn't back yet"), d.tag("Back" if x.get("to") else "Down", "mint" if x.get("to") else "red")) for x in sorted(past, key=lambda x: x["from"], reverse=True)[:6]], *[d.row(d.sub(short_day(r["body"]["date"]), f"The vendor's notice: “{r['body']['notice']}”"), d.tag("Notice", "mute")) for r in late], "" if past or late else d.txt("FAITH has no time on file when it stopped.")))
        tell = d.panel("While it's down", d.stack(*[d.flex(d.icon(i, 20, "ico cyan"), el("span", t), style="align-items:flex-start;flex-wrap:nowrap") for i, t in (("home", "Go by this list. Each phone holds its own day, with or without a signal."), ("edit", "Chart and sign in FAITH as usual."), ("alert", "A fact that's days old may have changed. Ask at the door."), ("check", "When the chart is back, FAITH matches the visits and shows what doesn't agree."))]))
        switch = d.panel("Try it", d.stack(d.txt("This is the made-up chart. Stop it, work the day, and start it again."), d.do("Start the chart again" if off else "Stop the chart", "/chart-feed", "primary", on="yes" if off else "", there="DWN"))) if boss else ""
        top = d.stats(("Visits today", str(len(rows)) if not rows.lost else f"{len(rows)} of {len(rows) + len(rows.lost)}", "On this list", "warn" if rows.lost else ""), ("Made", str(made), f"{not_made} not made" if not_made else "Written in FAITH or the chart", "mint"), ("Still to go", str(to_go), "Today"), ("Written in FAITH since", str(since), "Records about patients", "cyan") if off else ("To settle", str(len(todo)), ends or "Nothing to match", "warn" if todo else "mint"))
        return k.desk("DWN", j(band, lost, top, settle, d.cols(2.4, 1, j(day, unsaid), j(tell, agreed, log, switch))), actions=[d.btn("Schedule", k.url("OP05")) if k.url("OP05") else "", d.btn("Phone app", "/field") if mine else ""])

    wrap_ = lambda *x: d.wrap("pbody", *x)

    @k.change("/operations/downtime/settle", writes="outage-match")
    def settle_a_visit():
        keys, keep, why = request.form.getlist("key"), request.form.get("keep"), " ".join(request.form.get("why", "").split())[:200]
        if keep not in ("here", "chart"): return k.back("Say which one is right.", to="/operations/downtime")
        if not keys: return k.back("Tick the visits you mean first. Nothing was changed.", to="/operations/downtime")
        n, no = 0, None
        with k.seen() as c:
            for key in dict.fromkeys(keys):
                try:
                    with c.transaction(): outage.settle(c, key, keep, g.me["person_id"], g.me["name"], why); k.note(c, "changed", "Settled a visit after the chart came back", store.get(c, "outage-match", key)["patient"], visit=key.split("@")[0], kept=keep); n += 1
                except line.Not as e: no = str(e)
        return k.back((f"{many(n, 'visit')} settled. " if n else "") + (no or ""), to="/operations/downtime")
