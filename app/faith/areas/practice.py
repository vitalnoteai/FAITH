"""The practice agency's controls (HH-620). Cody breaks the made-up phones, writes in as a patient or a helper, answers for one, and watches what FAITH does with it.

Nothing on this page decides anything for FAITH. It changes what the made-up phone companies do and what made-up people say, and FAITH finds out the way it would for real.
A part that isn't built says so here."""
import re
from datetime import timedelta
from urllib.parse import quote
from flask import g, redirect, request
from psycopg.types.json import Jsonb
from .. import db, intake, line, messages as m, phones, store, words
from ..people import status
from ..ui import desk as d
from ..ui.html import el, j
from .needs import many, stamp

one = lambda n, most=300: " ".join(request.form.get(n, "").split())[:most]
NOT_HERE = [("Real texts and calls", "Every phone here is a stand-in. A real phone company costs money, and it needs a signed agreement first."), ("A voicemail somebody speaks", "Type what they said. Turning a voice into words isn't built."), ("The after-hours nurse company", "No agreement exists, so nothing reaches one."), ("Translation", "The emergency words are in Spanish and Vietnamese. A person has to translate everything else.")]

OURS = "555-0100"          # the practice agency's made-up fax number. A real one costs money, so nothing is connected
def fax_number(t): n = re.sub(r"\D", "", t or ""); return n[-10:] if len(n) >= 7 else None
def pretty(n): return f"{n[:-7]}{'-' if n[:-7] else ''}{n[-7:-4]}-{n[-4:]}"

def follow_patient(k, c, patient, now):
    """Open the actual work for this patient at the practice clock. Never start or finish a task here."""
    choose = el("form", d.say("patient", "Patient number", value=patient, need=True, placeholder="MU-0001", maxlength=64),
                el("button", "Open patient", cls="btn primary"), d.btn("Fax a referral", "#practice-fax"),
                d.btn("Review synthetic charts", "/practice/review"), action="/practice", method="get", cls="flex", style="flex-wrap:wrap;align-items:end")
    if not patient:
        return d.panel("Follow one patient", d.stack(choose, d.txt("Start with a made-up referral or enter a patient number to resume care.")))
    head = store.get(c, "patients", patient)
    if not head:
        return d.panel("Follow one patient", d.stack(choose, d.txt("No patient with that number is visible on this practice date. Check the number or move the clock.")))
    k.note(c, "read", "Following one practice patient", patient)
    stage = status(c, patient)
    tools = [d.btn("Open chart", k.url("CL01", patientId=patient)),
             d.btn("Needs list", k.url("CN01", patientId=patient), "primary" if stage == "On service" else "")]
    referrals = store.find(c, "referrals", patient)
    if referrals:
        r = referrals[-1]
        tools.insert(0, d.btn("Review referral", k.url("OP03", referralId=r["key"]), "" if r["body"].get("decision") else "primary"))
        if r["body"].get("decision") == "Accepted":
            tools.insert(1, d.btn("Registration", k.url("OP04", referralId=r["key"])))
    tools.append(d.btn("Visit history" if stage == "Discharged" else "Plan visits", k.url("WKS", patientId=patient)))
    today = now.date().isoformat()
    assigned = c.execute("""select distinct p.person_id, p.name from record v join person p on p.person_id = v.body->>'staff_id'
                            where v.patient_id = %s and v.source = 'visits' and v.body->>'date' = %s and v.body->>'status' = 'scheduled'
                              and p.kind = 'person' and p.active order by p.name""", (patient, today)).fetchall()
    if assigned:
        tools.extend(d.do(f"Open {p['name']}’s field day", "/be", person=p["person_id"], there="phone",
                          ask=f"Switch to {p['name']} to work today's visit?") for p in assigned)
    bills = []
    for source, sid, arg, label in [("claim-due", "CMK", "due", "Prepare claim"), ("claim-check", "RV05", "claim", "Review claim")]:
        for r in store.worked(c, source, patient):
            b = r["body"]
            bills.append(d.btn(f"{label} · {words.short_day(b['first_day'])} to {words.short_day(b['last_day'])}", k.url(sid, **{arg:r["key"]})))
    exits = store.worked(c, "way-out", patient)
    for r in sorted(exits, key=lambda x: x["body"]["end"], reverse=True):
        bills.append(d.btn(f"Discharge and 31 days · {words.nice_day(r['body']['end'])}", k.url("CL13", episodeId=r["key"]),
                           "primary" if stage == "Discharged" and r["body"].get("stage") != "closed" else ""))
    if not exits:
        bills.append(d.btn("Discharge planning", k.url("CL13", episodeId=patient)))
    title = f"{head['first']} {head['last']} · {patient}"
    return d.panel("Follow one patient", d.stack(choose, d.sub(title, f"{stage} · {words.nice_day(today)}"),
        d.flex(*tools, style="flex-wrap:wrap"), d.flex(*bills, style="flex-wrap:wrap"),
        d.flex(d.btn("Day & people", "/more"), d.txt("Change the date or switch to a clinician or biller. Return as founder to resume here."), style="flex-wrap:wrap")))

def routes(app, k):
    k.live.add("PRC", path="", needs=["message"], only={"Founder"}, find=None); k.live.made["PRC"].update(title="Practice agency", area="FAITH", edition="desktop", role="Founder", purpose="Break the made-up phones, write in as a patient, answer for one, and watch FAITH bring it to an end.", rule="FAITH never reads what's set here. It only sees what comes back.")
    boss = lambda: g.me["real_role"] == "Founder"
    def mine(): return db.as_person(k.s, g.me["signed_in"])

    @k.screen("PRC", path="/practice")
    def practice():
        k.fresh(whole=True); f = request.args
        with k.seen() as c:
            now = k.now(c); p = phones.practice(c); N = k.names(c); day = f"{now:%Y-%m-%d}"; since = line.iso(now - timedelta(days=3)); k.note(c, "read", "The practice agency", None)
            wait = c.execute("""select r.record_key key, r.patient_id pid, r.body from record r where r.source = 'conversation' and r.body->'about'->>'direction' = 'Out' and r.body->'about'->>'asks' = 'true' and r.body->>'sent_at' >= %s
                and not exists (select 1 from record i where i.source = 'conversation' and i.patient_id = r.patient_id and i.body->'about'->>'answers' = r.record_key) order by r.body->>'sent_at' desc limit 8""", (since,)).fetchall()
            came = c.execute("select record_key key, patient_id pid, body from record where source = 'conversation' and body->'about'->>'direction' = 'In' order by body->>'sent_at' desc limit 8").fetchall(); line_ = [dict(r["body"], key=r["key"]) for r in store.worked(c, "follow-line")]; work = {}
            for r in c.execute("select record_key key, body from record where source = 'promise' and body->'came_from'->>'entry' = any(%s) order by record_key", ([r["key"] for r in came],)).fetchall(): work.setdefault(r["body"]["came_from"]["entry"], []).append(r)
            emer = [(r["key"], r["body"]) for r in store.find(c, "emergency")]
            count = c.execute("select count(*) filter (where body->>'sent_at' like %s and body->'about'->>'direction' = 'Out') went, count(*) filter (where body->>'sent_at' like %s and body->'about'->>'direction' = 'In') came, count(*) filter (where body->'about'->>'direction' = 'Out' and body->>'sent_at' is null and body->'about'->'held'->>'did' in ('waiting', 'hold')) held, count(*) filter (where body->'about'->'held'->>'did' in ('drop', 'change')) gone from record where source = 'conversation'", (day + "%", day + "%")).fetchone()
            yes = {r["s"]: r["n"] for r in c.execute("select body->>'state' s, count(*) n from worked_out where source = 'visit-yes' group by 1").fetchall()}; heads = {r["patient_id"]: r["n"] for r in c.execute("select patient_id, (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients' and patient_id = any(%s)", (list({r["pid"] for r in wait + came} | {x for x in p.get("off", [])} | {b["patient"] for b in line_}),))}
            missing = c.execute("select at, clock_at, detail from log where what = 'Not covered yet' order by log_id desc limit 8").fetchall(); off = [(b, line.covered(c, b, now)["state"]) for b in [r["record_key"] for r in c.execute("select record_key from record where source = 'branches' order by 1").fetchall()]]
            pid = (f.get("patient") or g.me.get("last_patient") or "MU-0001").upper(); st = line.standing(c, pid, now); st = st if st["first"] else None
            resume = follow_patient(k, c, (f.get("patient") or "").strip().upper(), now)
        name = lambda x: heads.get(x, x); opens = [b for b in line_ if b["state"] != "closed"]; seats = {}
        for b in line_: s = b["owner"].get("seat") or "Nobody"; t = seats.setdefault(s, [0, 0, 0]); t[0] += b["state"] != "closed"; t[1] += b["late"]; t[2] += b["state"] == "closed"
        stats = d.stats(("Texts and calls out today", count["went"], f"{count['held']} held right now", "cyan"), ("Came in today", count["came"], f"{many(len([1 for x in emer if not x[1].get('ended')]), 'open emergency', 'open emergencies')}", "red" if any(not x[1].get("ended") for x in emer) else "mint"), ("Waiting on a person", len(opens), f"{sum(b['late'] for b in opens)} late", "warn" if opens else "mint"), ("Visits with both yeses", yes.get("confirmed", 0), f"of {sum(yes.values())} in the week ahead", "mint"))
        comp = j(d.row(d.sub(x, "Carries everything first" if i == 0 else "Takes over when the first is down"), d.do("Bring it back" if x in p.get("down", []) else "Take it down", "/practice/company", "" if x in p.get("down", []) else "danger", company=x)) for i, x in enumerate(phones.COMPANIES))
        off_ = j(d.row(d.sub(name(x), "Phone off"), d.do("Turn it on", "/practice/phone", who=x)) for x in p.get("off", [])); quiet = j(d.row(d.sub(N.get(x, x), "Won't pick up"), d.do("Let them pick up", "/practice/silent", who=x)) for x in p.get("silent", [])); folk = sorted(((x["person_id"], f"{x['name']}, {x['role']}") for x in people()), key=lambda x: x[1])
        broken = d.panel("What's broken today", d.stack(comp, off_, quiet, d.form("/practice/phone", d.say("who", "Turn a patient's phone off", hint="Patient number, like MU-0001", need=True), save="Turn it off", tone=""), d.form("/practice/silent", d.say("who", "Somebody who won't pick up", options=folk), save="They won't pick up", tone="")), d.tag(f"{len(p.get('down', [])) + len(p.get('off', [])) + len(p.get('silent', []))} broken", "red" if any(p.get(x) for x in ("down", "off", "silent")) else "mint"))
        say = d.panel("Write in as a patient", d.stack(d.form("/practice/say", d.say("patient", "Patient number", value=pid, need=True, hint=f"{st['first']} {st['last']}" if st else None), d.say("who", "Who's writing", options=[("patient", "The patient"), ("helper", "The helper on the record")]), d.say("way", "How it comes in", options=[("text", "A text"), ("voice", "A call or a voicemail")]), d.say("words", "What they say", rows=3, need=True, placeholder="almost out of wound supplies and can therapy come friday"), save="Send it in"), d.txt("FAITH checks it for danger first, then reads it a piece at a time.")))
        let = d.flush("Let them answer", d.table(["Patient", "What FAITH asked", "Asked", "Answer for them"], [[name(r["pid"]), r["body"]["words"], stamp(r["body"]["sent_at"]), d.flex(d.do("Yes", "/practice/answer", key=r["key"], words="1"), d.do("Another time", "/practice/answer", key=r["key"], words="2"), d.do("👍", "/practice/answer", key=r["key"], words="👍"), style="flex-wrap:wrap")] for r in wait], empty="Nobody has been asked anything in the last three days. Ask about a visit from the confirmations page.", stacks=True), d.btn("Confirmations", k.url("CM01")) if k.url("CM01") else "")
        did = lambda r: d.stack(el("a", d.tag("Sent the 911 words and called people", "red"), href=f"/emergencies/{quote('EMG-' + r['key'])}") if f"EMG-{r['key']}" in {x for x, _ in emer} else "", *[el("a", f"{w['body']['what']}. {w['body']['has_it'].get('name') or w['body']['has_it']['seat']} has it", cls="cyan", href=f"/workflows/runs/{quote(w['key'])}") for w in work.get(r["key"], [])]) if work.get(r["key"]) or f"EMG-{r['key']}" in {x for x, _ in emer} else "Kept it. Nobody had to do anything"
        heard = d.flush("What came in, and where it went", d.table(["Patient", "What they said", "What FAITH did"], [[d.sub(name(r["pid"]), stamp(r["body"]["sent_at"])), f"“{r['body']['words'][:140]}”", did(r)] for r in came], empty="Nothing has come in yet.", stacks=True))
        dept = d.flush("Every department's open work", d.table(["Who it's with", "Open", "Late", "Finished"], [[s, x[0], d.u(str(x[1]), "red" if x[1] else ""), x[2]] for s, x in sorted(seats.items(), key=lambda y: -y[1][0])], empty="Nobody has asked for anything yet."), d.btn("All of it", "/workflows/runs"))
        nights = d.panel("Who's on tonight", d.stack(d.rows([(b, d.tag(s, {"Covered": "mint", "Covered by backup": "cyan", "Limited": "warn"}.get(s, "red"))) for b, s in off]), d.btn("Who's watching the line", "/communications/coverage")))
        never = d.flush("What nobody can turn on", d.table(["What", "Where it stands"], [["The eleven texting actions, by themselves", "Every one waits for a person's tap. No clinician or lawyer has approved the words"], ["Patients changing visits with no limits", "Off. A change goes to the scheduler"], ["Clinical conversations FAITH has alone", "Off. A nurse has those"], ["Recording or listening to calls", "Never. Nothing here can"]], stacks=True))
        list_, came_ = p.get("fax_from", []), p.get("faxes_held", [])
        fax = d.panel("Fax a referral in", d.stack(d.txt(f"This stands in for a real number. {OURS} takes a fax only from a number on the list, with MADE UP on every page. A fax from any other number is deleted unread, because a real number can get a wrong fax about a real person."),
            d.form("/practice/fax", d.say("from", "The number it comes from", "tel", need=True, hint="Like 555-0186"), el("label", el("span", "The PDF"), el("input", type="file", name="packet", accept="application/pdf,.pdf", required=True), cls="ask"), save="Send the fax", enctype="multipart/form-data"),
            el("b", "Who may fax this number"), *([d.row(pretty(x), d.do("Take it off", "/practice/fax-list", number=x)) for x in list_] or [d.txt("Nobody yet, so every fax is turned away.")]), d.form("/practice/fax-list", d.say("number", "Add a number", "tel", need=True), save="Add it", tone=""),
            *([el("b", "Turned away")] + [d.sub(f"A fax from {pretty(x['from'])}", f"{stamp(x['at'])}. {x['why']}") for x in reversed(came_[-5:])] if came_ else [])), id="practice-fax")
        gone = d.panel("What isn't built, or isn't real", d.stack(*[d.sub(a, b) for a, b in NOT_HERE])); lack = d.panel("Something FAITH missed", d.stack(d.form("/practice/missing", d.say("words", "What went wrong that nothing here covers?", rows=2, need=True), save="Write it down", tone=""), *[d.sub(x["detail"].get("words", ""), f"Not covered yet. {stamp(x['clock_at'])}") for x in missing]))
        return k.desk("PRC", d.wrap("fh-pile", resume, stats, d.cols(1, 1, say, broken), fax, let, heard, d.cols(1.65, 1, dept, nights), never, d.cols(1, 1, gone, lack)), actions=[d.btn("Add to the agency", "/practice/add"), d.btn("Move the clock", "/more"), d.btn("Staged scenes", k.url("SCN")) if k.url("SCN") else "", d.btn("Try what's held again", open="again") if count["held"] else ""], dialogs=[d.dialog("again", "Try the held messages again", d.stack(d.txt("FAITH asks each one whether it still matters. One that stopped being true is dropped, and a person is told."), d.do("Try them", "/practice/again", "primary")))] if count["held"] else [])
    def people():
        with mine() as c: return c.execute("select person_id, name, role from person where kind = 'person' and active and role <> 'Founder'").fetchall()

    def step(path):
        def keep(f):
            def go():
                if not boss(): return k.refuse("The practice agency's controls")
                try: out = f()
                except line.Not as e: return k.back(str(e), to="/practice", again=True)
                with mine() as c: k.note(c, "changed", f.__doc__, None, typed={x: v[:200] for x, v in request.form.items() if x not in ("csrf", "back")})
                return out if not isinstance(out, str) else k.back(out, to="/practice")
            go.__name__ = "practice_" + f.__name__; go.__module__ = f.__module__; return k.change(f"/practice/{path}")(go)
        return keep
    def flip(what, x):
        """Adds it to today's trouble, or takes it off again."""
        with mine() as c:
            line.lock(c, "practice"); p = phones.practice(c); l = p.get(what, []); on = x not in l; c.execute("select set_practice(%s)", (Jsonb({**p, what: l + [x] if on else [y for y in l if y != x]}),)); return on
    def again(): r = line.sweep(k.s, g.me["signed_in"]); return f"{many(len(r.get('sent', [])) + len(r.get('go', [])), 'message')} went out. {many(len(r.get('drop', [])) + len(r.get('change', [])), 'message')} stopped being true, so nothing old was sent." if r else "Nothing was waiting."

    @step("company")
    def company():
        "Changed a made-up phone company"
        x = request.form.get("company")
        if x not in phones.COMPANIES: raise line.Not("Pick one of the two.")
        return f"{x} is down. What FAITH sends goes to the other one, or waits." if flip("down", x) else f"{x} is back. {again()}"
    @step("phone")
    def phone():
        "Changed a made-up patient's phone"
        x = one("who", 12).upper()
        with mine() as c: p = store.get(c, "patients", x)
        if not p: raise line.Not("That patient isn't here.")
        return f"{p['first']}'s phone is off." if flip("off", x) else f"{p['first']}'s phone is on."
    @step("silent")
    def silent():
        "Changed whether somebody picks up"
        x = one("who", 12); n = next((p["name"] for p in people() if p["person_id"] == x), None)
        if not n: raise line.Not("Pick somebody.")
        return f"{n} won't pick up." if flip("silent", x) else f"{n} picks up again."
    @step("say")
    def say():
        "Wrote in as a made-up patient"
        pid, w = one("patient", 12).upper(), request.form.get("words", "").strip()[:2000]
        with mine() as c: p = store.get(c, "patients", pid)
        if not p: raise line.Not("That patient isn't here.")
        e, *_ = line.take_in(k.s, pid, w, "voice" if request.form.get("way") == "voice" else "text", helper=request.form.get("who") == "helper", by=g.me["signed_in"]); return f"It came in from {p['first']}. What FAITH did with it is below."
    @step("answer")
    def answer():
        "Answered for a made-up patient"
        with mine() as c: r = c.execute("select patient_id pid from record where source = 'conversation' and record_key = %s", (request.form.get("key"),)).fetchone()
        if not r: raise line.Not("That message isn't here.")
        line.take_in(k.s, r["pid"], request.form.get("words", "1")[:20], by=g.me["signed_in"]); return "Answered. What it changed is below."
    @step("fax-list")
    def fax_list():
        "Changed who may fax the practice number"
        n = fax_number(request.form.get("number"))
        if not n: raise line.Not("That isn't a whole fax number.")
        return f"{pretty(n)} may fax this number now." if flip("fax_from", n) else f"{pretty(n)} is off the list."
    @step("fax")
    def fax_in():
        "Sent a made-up fax"
        n, f = fax_number(request.form.get("from")), request.files.get("packet")
        if not n: raise line.Not("Say which number it comes from.")
        if not f: raise line.Not("Choose a PDF first.")
        with mine() as c: known, at = n in phones.practice(c).get("fax_from", []), line.iso(line.now_of(c))
        why = None if known else "That number isn't on the list, so it was deleted unread."          # the file isn't opened before this
        if known:
            try: got = intake.take_in(k.s, g.me["signed_in"], f.read(intake.BYTES + 1), via="Fax")
            except intake.Held as e: why = str(e)
        if why:
            with mine() as c: line.lock(c, "practice"); p = phones.practice(c); c.execute("select set_practice(%s)", (Jsonb({**p, "faxes_held": [*p.get("faxes_held", []), {"from": n, "at": at, "why": why}][-20:]}),)); k.note(c, "refused", "Turned a fax away", None, came_from=n[-4:])
            return f"A fax came from {pretty(n)}. {why}"
        said = f"That packet is already here, as {got['name']}'s referral." if got["same"] else f"It came in. {got['name']} is on the {got['branch']} branch's referral desk as {got['patient']}."
        return k.back(said, to=f"/practice?patient={quote(got['patient'], safe='')}")
    @step("again")
    def try_again():
        "Tried the held messages again"
        return again()
    @step("missing")
    def not_covered():
        "Said something isn't covered"
        w = one("words", 400)
        if not w: raise line.Not("Say what happened.")
        with mine() as c: k.note(c, "changed", "Not covered yet", None, words=w)
        return "Written down as not covered yet."
