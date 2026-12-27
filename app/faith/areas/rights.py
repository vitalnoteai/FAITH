"""What each person may hear about a patient, by which way, and what the patient asked for (AD08, and the log of requests).

Taking something back is specific. Stopping texts holds every text still waiting, and it doesn't touch a person's call or what a helper may see (HH-193, HH-542).
A copy of the record goes out only after somebody says how they know who's asking."""
from datetime import timedelta
from urllib.parse import quote
from flask import g, redirect, request
from .. import line, store, words
from ..ui import desk as d
from ..ui.html import j
from .following import chain
from .needs import many, stamp

KINDS = {"reach me": ("Be reached another way", "How the agency gets in touch", "another-way"), "sharing": ("Let somebody see their visits", "Scheduling only", "reply-today"), "record copy": ("A copy of the record", "The patient's own record", "record-copy"),
    "record correction": ("A correction to the record", "What the chart says", "record-correction"), "restriction": ("Keep something from somebody", "Who hears it", "restriction")}
KNOWN = ("I called the number on file", "They signed in to their own page", "I saw their ID", "I haven't checked yet")
ANSWERS = [("yes", "Yes, and it's done"), ("part", "Part of it"), ("no", "No, and they were told why in writing")]
TEXTS = {"on": ("Permitted", "mint", "Goes out, and stops at one word"), "stopped": ("Taken back", "warn", "Nothing automatic goes out"), "paused": ("Paused", "warn", "In the hospital, so nothing goes"), "wrong number": ("Held", "red", "The number may be somebody else's"),
    "asked": ("No answer yet", "mute", "Asked once. Nothing routine goes out"), "not asked": ("Never asked", "mute", "Nothing routine goes out"), "ended": ("Ended", "red", "Nothing goes out")}
one = lambda n, most=300: " ".join(request.form.get(n, "").split())[:most]

def routes(app, k):
    k.live.add("RLG", path="", needs=["contact", "promise"], only=None, find=None); k.live.made["RLG"].update(title="Requests about rights", area="Administration", edition="desktop", role="Privacy officer", purpose="Every request about a patient's record and who hears what, with when it came and how it ended.", rule="A request stays open until somebody answers it, and the answer is in writing.")
    names = lambda c, pids: {r["patient_id"]: r["n"] for r in c.execute("select patient_id, (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients' and patient_id = any(%s)", (list(pids),))}
    def asked(c, pid=None): return sorted((dict(r["body"], pid=r["body"]["patient"]) for r in store.worked(c, "follow-line") if r["body"]["kind"] in KINDS and pid in (None, r["body"]["patient"])), key=lambda b: (b["state"] == "closed", b["due"] or "9", b["at"]))
    def newest(c, ctx):
        l = asked(c); pid = ctx.get("patientId") or g.me.get("last_patient"); own = [b for b in l if b["pid"] == pid]
        return {"request": own[0]["item"] if own else pid or l and l[0]["item"]} if own or pid or l else None
    def last_day(c, b):
        """The day the rule gives, from the day it was asked. A copy is due at the next visit when that comes first."""
        kind, came = b["kind"], line.at_time(b["at"]).date(); lib = line.read(c); rule = KINDS[kind][2]
        if rule not in ("record-copy", "record-correction"): return None, lib.limit(rule, came)
        by = lib.due(rule, came); by = getattr(by, "date", lambda: by)(); v = min((r["body"]["date"] for r in store.find(c, "visits", b["pid"]) if r["body"].get("status") == "scheduled" and r["body"]["date"] > came.isoformat()), default=None) if rule == "record-copy" else None
        return min(by.isoformat(), v or "9"), lib.limit(rule, came)

    @k.screen("RLG", path="/admin/rights")
    def log():
        k.fresh(); a = request.args; show = a.get("show") if a.get("show") in ("open", "answered", "stops") else "open"
        with k.seen() as c:
            now = k.now(c); l = asked(c); stops = sorted(({**r["body"]["stopped"], "pid": r["patient"], "who": r["body"].get("reaches"), "state": r["body"].get("state")} for r in store.find(c, "contact") if r["body"].get("stopped") and r["body"].get("state") in ("stopped", "ended", "wrong number", "paused")), key=lambda x: x["at"], reverse=True); last = {b["item"]: last_day(c, b)[0] for b in l if b["state"] != "closed"}; N = names(c, {b["pid"] for b in l} | {x["pid"] for x in stops}); k.note(c, "read", "Requests about rights", None, open=len(last))
        sets = {"open": [b for b in l if b["state"] != "closed"], "answered": [b for b in l if b["state"] == "closed"], "stops": stops}; pick = d.wrap("flex", *[d.btn(f"{t} {len(sets[s])}", f"?show={s}", "primary" if s == show else "") for s, t in (("open", "Open"), ("answered", "Answered"), ("stops", "Taken back"))])
        if show == "stops": body = d.table(["Patient", "What they took back", "Their words", "When"], [d.R(N.get(x["pid"], x["pid"]), {"stopped": "Texts", "ended": "What a helper could see", "wrong number": "The number is somebody else's", "paused": "Texts, while they're in the hospital"}[x["state"]], f"“{x['words']}”", stamp(x["at"]), href=f"/admin/rights/{x['pid']}") for x in stops[:200]], empty="Nobody has taken anything back.", stacks=True)
        else: body = d.table(["Patient", "What they asked for", "Who has it", "First answer", "Last day" if show == "open" else "How it ended"], [d.R(d.sub(N.get(b["pid"], b["pid"]), f"Asked {stamp(b['at'])}"), d.sub(KINDS[b["kind"]][0], (b["words"] or "")[:90]), b["owner"].get("name") or b["owner"].get("seat"), d.u(stamp(b["due"]) if b["due"] else "", "red" if b["late"] else ""), (words.nice_day(last[b["item"]]) if last[b["item"]] else "No set day") if show == "open" else (b["ending"]["done"] or {}).get("says", ""), href=f"/admin/rights/{quote(b['item'])}") for b in sets[show][:200]], empty="Nobody is waiting on an answer." if show == "open" else "Nothing has been answered yet.", stacks=True)
        return k.desk("RLG", d.wrap("fh-pile", pick, d.flush({"open": "Waiting on an answer", "answered": "Answered", "stops": "What patients took back"}[show], body, str(len(sets[show])))), actions=[d.btn("New request", open="new", tone="primary")] if k.may_write("promise") else [], dialogs=[ask_form()])

    def ask_form(pid="", name=""): return d.dialog("new", "What did they ask for?", d.form("/admin/rights/ask", d.say("patient", "Patient number", need=True, hint="Like MU-0001") if not pid else "", d.say("kind", "What they want", options=[(x, v[0]) for x, v in KINDS.items()]), d.say("words", "Their words", rows=2, need=True), d.say("who", "Who asked", value=name, need=True), d.say("known", "How you know it's them", options=KNOWN), d.say("other", "Another way that would work", hint="Like a call after 4, or a letter"), save="Write it down", **({"patient": pid} if pid else {})))

    @k.screen("AD08", needs=["contact", "promise"], path="/admin/rights/<request_>", find=lambda c, ctx: (lambda r: r and {"request_": r["request"]})(newest(c, ctx)))
    def rights(request_):
        k.fresh()
        with k.seen() as c:
            b = next((x for x in asked(c) if x["item"] == request_), None); pid = b["pid"] if b else request_.upper(); p = store.get(c, "patients", pid)
            if not p: return k.refuse("Rights and consent", None, 404)
            open_ = [x for x in asked(c, pid) if x["state"] != "closed"]; b = b or (open_[0] if open_ else None); now = k.now(c); own = store.get(c, "contact", f"contact-{pid}") or {}; h = store.get(c, "contact", f"contact-{pid}-helper"); by, rule = last_day(c, b) if b else (None, None); made = store.get(c, "promise", b["item"]) if b else {}
            pages = {r["role"] for r in c.execute("select p.role from person p join care_team t on t.staff_id = p.person_id where p.kind = 'family' and p.active and t.patient_id = %s", (pid,))}; may = c.execute("select writes_for('contact', %s) y", (pid,)).fetchone()["y"]; k.note(c, "read", "Rights and consent", pid, request=b and b["item"])
        with line.as_line(k.s) as c: st = line.standing(c, pid, now); talk = [x for x in line.talk(c, pid) if x["about"]["direction"] == "Out"]; first = {r["record_key"]: r["f"] for r in c.execute("select record_key, min(known_at) f from part where source = 'conversation' and patient_id = %s group by 1", (pid,))}
        name = f"{p['first']} {p['last']}"; helper, _, tie = str((h or {}).get("reaches") or "").partition(","); sees = bool(h) and h.get("state") not in ("ended", "wrong number") and bool({"visits", "everything"} & set(h.get("may_hear_about") or [])); hidden = d.tag("Denied", "red"); alive = st["state"] != "ended"
        text = ("Can't", "mute", "It's a landline, so people call") if st["kind"] == "Landline" and alive else TEXTS[st["state"]]; ok = lambda y, t="Permitted": d.tag(t, "mint") if y else hidden
        theirs = [["Visit times", "Their own sign-in", ok(sees) if h else d.tag("Nobody named", "mute"), "The window, and a reply for the patient" if sees else "Hidden"], ["Clinical notes", "Their own sign-in", hidden, "Hidden"], ["Bills and estimates", "Their own sign-in", hidden, "Hidden"], ["A copy of the record", "By hand or a secure copy", d.tag("Check first", "mute"), "Somebody proves they may have it"]]
        mine = [["Visit times and changes", "Text", d.tag(*text[:2]), text[2]], ["Supplies and refills", "Text", d.tag(*text[:2]), text[2]], ["Anything about care", "A person's call", ok(alive), "Always. A stop never touches it" if alive else "Closed"], ["Their own pages", "Signed in", d.tag("Open", "mint") if "Patient" in pages else d.tag("Not set up", "mute"), "Visits, plan, requests and costs" if "Patient" in pages else "Invite them from the chart"]]
        head = ["Purpose", "Channel", "Now", "What that does"]; who = d.tag(f"{tie.strip() or 'Helper'} · {helper}", "cyan" if sees else "mute") if h else d.tag(f"{p['helper']}, not named yet" if p.get("helper") not in (None, "", "None") else "Nobody named", "mute")
        held = [x for x in talk if not x.get("sent_at") and (x["about"].get("held") or {}).get("did") == "drop" and own.get("stopped") and str(x["about"]["held"]["at"]) >= own["stopped"]["at"]]; steps = []; back = own.get("stopped") if st["state"] == "stopped" else None; dot = lambda t: stamp(t) if t else "No date on file"
        if back:
            yes = (own.get("confirmed_at") or {}).get("at"); steps = [("Yes to texts", dot(yes) if yes else "In the record" if p.get("texting") == "Yes" else "Never on file", "mint" if yes or p.get("texting") == "Yes" else "warn"), ("Text waiting", dot(min(first[x["key"]] for x in held)) if held else "Nothing was", "mint" if held else "mute"), ("Taken back", dot(back["at"]), "warn"), ("Text held", f"{many(len(held), 'text')}, {dot(held[0]['about']['held']['at'])}" if held else "Nothing to hold", "mint")]
        elif st["state"] == "stopped": steps = [("Yes to texts", "Not any more", "mute"), ("Taken back", "Before FAITH, no date on file", "warn"), ("Texts", "None go out", "mint")]
        gone = (h or {}).get("stopped") if h and not sees else None
        if gone: steps2 = [("Named", dot((h.get("came_from") or {}).get("at")), "mint"), ("Taken back", dot(gone["at"]), "warn"), ("Signed out", "Everywhere, the same minute", "mint")]
        story = d.panel("What was taken back", d.stack(chain(steps) if steps else "", d.txt(f"They said: “{back['words']}”") if back else "", d.stack(d.sub(f"{helper}'s access"), chain(steps2)) if gone else "", d.txt("Nobody has taken anything back.") if not steps and not gone else "", d.note("It stops one thing", f"Stopping texts leaves a person's calls alone{', and ' + helper.split()[0] + ' still sees visit times' if sees and st['state'] == 'stopped' else ''}. Each one is taken back by itself.")))
        if b:
            note = d.note("Check who's asking", "Confirm it again before a copy goes out, before you answer a correction, and before you share anything.", "warn"); done = b["ending"]["done"]; q = made["came_from"]
            form = d.form(f"/admin/rights/{b['item']}/answer", d.say("answer", "What happened", options=ANSWERS), d.say("known", "How you know who asked", options=KNOWN, value=q.get("known") or KNOWN[-1]), d.say("words", "What was done, and what they were told", rows=3, need=True), save="Answer it") if may and b["state"] != "closed" else ""
            side = d.panel("This request", d.stack(d.field("Request type", KINDS[b["kind"]][0]), d.field("Who asked", f"{q.get('by') or name}. {q.get('known') or 'Signed in to their own page'}"), d.field("Purpose", KINDS[b["kind"]][1]), d.field("Another way", q.get("other") or "They didn't say"), d.field("Their words", f"“{b['words']}”"), d.rows([("Has it", b["owner"].get("name") or b["owner"].get("seat")), ("First answer by", d.u(stamp(b["due"]), "red" if b["late"] else "")), *([("Last day", words.nice_day(by))] if by else [])]), d.note("Answered", f"{done['says']}. {done['by']}, {stamp(done['at'])}", "mint") if done else note, d.txt(rule.says) if rule else "", form), d.tag(*(("Answered", "mint") if b["state"] == "closed" else ("Late", "red") if b["late"] else ("Open", "warn"))))
        else: side = d.panel("No open request", d.stack(d.txt(f"{p['first']} hasn't asked for anything that's still open."), d.btn("New request", open="new") if may else ""))
        cut = [("Texts", "Taken back", f"“{back['words']}”, {dot(back['at'])}" if back else "The agency's record says they asked to stop")] if st["state"] == "stopped" else [("Texts", text[0], text[2])]; on = st["state"] == "on"
        box = d.dialog("limits", "What's held back now", d.stack(d.flush("", d.table(["What", "Now", "Why"], [*[list(x) for x in cut], [helper or "A helper", "Sees visit times" if sees else "Sees nothing", "The patient named them" if sees else f"“{gone['words']}”" if gone else "The patient hasn't named anybody"], ["Notes and bills", "Kept from every helper", "No helper's sign-in opens them"]], stacks=True)),
            d.form(f"/admin/rights/{pid}/stop", d.say("words", "What the patient said about texts", need=True), save="Turn the texts off") if may and on else "",
            d.form(f"/admin/rights/{pid}/start", d.say("words", "What the patient said, in their words", need=True), d.say("told", "Did you tell them?", options=[("", "Not yet"), ("yes", "Yes: what the texts are, that rates may apply, and that STOP ends them")]), save="Turn the texts on") if may and st["state"] in ("stopped", "asked", "not asked") and st["kind"] != "Landline" else "",
            d.form(f"/admin/rights/{pid}/helper-off", d.say("words", "What the patient said", need=True), save=f"Take back {helper.split()[0]}'s access", tone="danger") if may and sees else ""))
        return k.desk("AD08", d.cols(1.65, 1, d.wrap("fh-pile", d.flush(f"{name} · {pid}", j(d.table(head, theirs, stacks=True)), who), d.flush(f"What {p['first']} gets", d.table(head, mine, stacks=True)), story), side), ctx=dict(patientId=pid, request_=request_), actions=[d.btn("Request log", "/admin/rights"), d.btn("New request", open="new") if may else "", d.btn("Review restrictions", open="limits", tone="primary")], dialogs=[box, ask_form(pid, name) if may else ""])

    def writes_here(c, pid): return c.execute("select writes_for('contact', %s) and writes_for('promise', %s) y", (pid, pid)).fetchone()["y"]
    @k.change("/admin/rights/ask", writes="promise")
    def ask():
        """Writes a request down once, with who asked and how anybody knows."""
        pid, kind, w, who, known = one("patient", 12).upper(), one("kind", 30), one("words"), one("who", 80), one("known", 60)
        with k.seen() as c:
            p = store.get(c, "patients", pid)
            if not p: return k.back("That patient isn't here.", again=True)
            if not writes_here(c, pid): return k.refuse("A request about this patient's rights", pid)
            if kind not in KINDS or not w or not who or known not in KNOWN: return k.back("Say what they asked for, in their words, and who asked.", again=True)
            line.lock(c, "asks " + pid); same = next((r for r in store.find(c, "promise", pid) if (r["body"].get("problem") or {}).get("kind") == kind and (r["body"].get("came_from") or {}).get("words") == w and r["body"]["state"] == "open"), None)
            if same: return redirect(f"/admin/rights/{quote(same['key'])}")
            key = line.job(c, pid, KINDS[kind][0], g.me["role"], "reply-today", None, w, person=dict(person=g.me["person_id"], name=g.me["name"]), kind=kind, what_done="They have an answer in writing, and the record shows what was done", why="A request about rights"); line.upd(c, "promise", key, dict(came_from=dict(entry=None, words=w, by=who, known=known, other=one("other", 120) or None, at=line.iso(line.now_of(c)))), "Who asked, and how anybody knows"); k.note(c, "changed", "Wrote down a request about rights", pid, kind=kind)
        return redirect(f"/admin/rights/{quote(key)}")

    @k.change("/admin/rights/<key>/answer", writes="promise")
    def answer(key):
        a, w, known = one("answer", 6), one("words", 500), one("known", 60)
        with k.seen() as c:
            b = store.get(c, "promise", key); kind = b and (b.get("problem") or {}).get("kind"); pid = b and b["owed_to"]["patient"]
            if kind not in KINDS: return k.refuse("A request", None, 404)
            if not writes_here(c, pid): return k.refuse("Answer a request about this patient's rights", pid)
            line.lock(c, key)
            if store.get(c, "communication-event", f"{key}:done"): return k.back("Somebody already answered this one.")
            if a not in dict(ANSWERS) or not w: return k.back("Say what was done, and what they were told.", again=True)
            if a != "no" and kind != "restriction" and (known not in KNOWN or known == KNOWN[-1]): return k.back("Find out who's asking first. Nothing goes out until somebody can say how they know.", again=True)
            h = store.get(c, "contact", f"contact-{pid}-helper")
            if kind == "sharing" and a == "yes" and not (h and h.get("state") == "on"): return k.back("Name the helper from the patient's chart first. That's what opens the visits to them.", again=True)
            line.event(c, key, "done", dict(words=w, answer=a, known=known, by=g.me["name"]), pid, who=g.me["name"], to=(b["came_from"] or {}).get("by"), kind="Disclosure" if kind == "record copy" else "Message", why="Answered a request about rights"); line.upd(c, "promise", key, dict(state="proved"), "A request was answered"); k.note(c, "changed", "Answered a request about rights", pid, kind=kind, answer=a)
        return k.back("Answered. The words and how you knew who asked are on file.")

    def change(path, did):
        def keep(f):
            def go(pid):
                w = one("words")
                with k.seen() as c:
                    if not store.get(c, "patients", pid) or not writes_here(c, pid): return k.refuse(did, pid)
                    if not w: return k.back("Write what the patient said.", again=True)
                    k.note(c, "changed", did, pid)
                with line.as_line(k.s, g.me["person_id"]) as c: line.lock(c, "line " + pid); return k.back(*f(c, pid, w, line.standing(c, pid), line.now_of(c)))
            go.__name__ = f.__name__; go.__module__ = f.__module__; return k.change(f"/admin/rights/<pid>/{path}", writes="contact")(go)
        return keep
    @change("stop", "Turned a patient's texts off")
    def stop_texts(c, pid, w, st, now):
        if st["state"] == "stopped": return ("Texts are already off.",)
        line.stop(c, pid, st, w, now, "stopped", f"{st['first']} {st['last']}"); return ("Off. Every text still waiting is held, and people can still call.",)
    @change("start", "Turned a patient's texts on")
    def start_texts(c, pid, w, st, now):
        if st["kind"] == "Landline" or st["state"] not in ("stopped", "asked", "not asked"): return ("Texts can't go to this number yet. Check the number with the patient first.",)
        if one("told", 3) != "yes": return ("Tell them what the texts are and how to stop them first. Then turn them on.", None, True)
        store.put(c, "contact", f"contact-{pid}", dict(contact_id=f"contact-{pid}", reaches=f"{st['first']} {st['last']}", number=dict(number=st["number"], kind=st["kind"]), state="on", confirmed_at=dict(at=line.iso(now), how=f"{g.me['name']} heard it from the patient"), agreed_to=[dict(kind=x, at=line.iso(now)) for x in ("visits", "supplies", "refills")], how_they_agreed=dict(told="What the texts are, that rates may apply, and that STOP ends them", said=w, way="By phone or in person")), pid, why="The patient said yes to texts"); return ("On. STOP ends them at any time.",)
    @change("helper-off", "Took back a helper's access")
    def helper_off(c, pid, w, st, now):
        h = store.get(c, "contact", f"contact-{pid}-helper")
        if not h or h.get("state") == "ended": return ("Nobody has access now.",)
        for r in c.execute("select p.person_id from person p join care_team t on t.staff_id = p.person_id where p.kind = 'family' and p.role = 'Helper' and p.active and t.patient_id = %s", (pid,)).fetchall(): c.execute("select end_family(%s)", (r["person_id"],))
        line.upd(c, "contact", f"contact-{pid}-helper", dict(may_hear_about=[], state="ended", stopped=dict(at=line.iso(now), words=w, kinds=["everything"])), "The patient took back a helper's access"); return (f"Taken back. {str(h['reaches']).split(',')[0]} is signed out everywhere. Answers already given stay on file.",)
