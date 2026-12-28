"""What's waiting on the person who's looking, a possible emergency from the first word to a proven end, and who's watching the line (ST07 and two pages nobody drew).

Everything here is worked out from the records, so an alert goes away when the record says the thing is done and not when somebody opens it (HH-583).
The emergency page says who has the patient and what's been proved. It never says help is on the way (HH-587)."""
from datetime import datetime, timedelta
from urllib.parse import quote
from flask import g, redirect, request
from .. import line, messages as m, store, words
from ..ui import desk as d
from ..ui.html import el, j
from .needs import many, stamp

LEADS = ("Patient care manager", "Branch manager", "Director of nursing", "Administrator", "Founder")
CALL = {"ringing": ("Ringing", "warn"), "has it": ("Has it", "mint"), "told it's handled": ("Told it's handled", "mute"), "can't take it": ("Can't take it", "red"), "didn't answer": ("Didn't answer", "red"), "not yet": ("Next", "mute")}
COVER = {"Covered": "mint", "Covered by backup": "cyan", "Limited": "warn", "Not covered": "red"}
clock = lambda t: f"{datetime.fromisoformat(str(t)[:19]):%-I:%M %p}" if t else ""
def left(by, now):
    """How long is left, in words. The page works from the agency's own clock."""
    n = int((datetime.fromisoformat(str(by)[:19]) - now).total_seconds() // 60); return ("Late" if n < 0 else f"{n} min" if n < 90 else f"{n // 60} hours" if n < 2880 else f"{n // 1440} days"), ("red" if n < 0 else "warn" if n < 60 else "cyan")

def routes(app, k):
    for sid, title, role, purpose, rule in (("EMG", "Could be an emergency", "Whoever is on call", "Who has the patient, what was said, and what's been proved about help.", "FAITH never says help was sent. Only four things show it's there."), ("WCH", "Who's watching the line", "Administrator", "Which ways in are watched, by whom, during what hours, and what happens when that breaks.", "A name on a list isn't coverage. It counts once somebody answered a test nobody warned them about.")):
        k.live.add(sid, path="", needs=["emergency"] if sid == "EMG" else ["on-call"], only=None, find=None); k.live.made[sid].update(title=title, area="Communications", edition="desktop", role=role, purpose=purpose, rule=rule)
    heads = lambda c, pids: {r["patient_id"]: r["n"] for r in c.execute("select patient_id, (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients' and patient_id = any(%s)", (list({p for p in pids if p}),))}
    def me_(): return g.me["person_id"]

    def waiting(c, now):
        """Everything that needs this person, each thing once: [dict(id, group, icon, title, under, by, at, url, says, owner, backup, seen, proof)]."""
        my, role = me_(), g.me["role"]; out = []; add = lambda id, group, icon, title, under, at, **x: out.append(dict(dict(id=id, group=group, icon=icon, title=title, under=under, at=str(at or "")[:19], by=None, url=None, says="", owner=g.me["name"], backup=None, seen=None, proof=None, pid=None), **x))
        for r in c.execute("select record_key key, patient_id, body from record where source = 'emergency' and body->>'ended' is null").fetchall():
            b = r["body"]; mine = next((x for x in b["called"] or [] if x["person"] == my), None); has = b.get("has_her")
            if b.get("ended") or not (mine or role in LEADS) or mine and has and has["person"] != my: continue
            add(r["key"], "act", "alert", "Could be an emergency", f"“{b['what_she_said'][:80]}”", b["recognized_at"]["came"], pid=r["patient_id"], by=b["recognized_at"]["came"], url=f"/emergencies/{quote(r['key'])}", owner=has["name"] if has else "Nobody yet", backup=next((x["name"] for x in b["called"] or [] if x["person"] not in (my, (has or {}).get("person"))), None), proof="yes" if b["help_established"] == "yes" else None, says="Somebody has to say what they'll do." if not has else "It stays open until something shows help is there, or a nurse who talked with them says it wasn't one.")
        lines = [dict(r["body"], key=r["key"]) for r in store.worked(c, "follow-line")] if k.may("follow-line") else []; tied = {t["key"] for b in lines for t in b["threads"]}
        for b in lines:
            ask = b["asked_of"]; late = ask and ask.get("by") and f"{now:%Y-%m-%dT%H:%M}" > ask["by"]; url = f"/workflows/runs/{quote(b['key'])}"; base = dict(pid=b["patient"], url=url, owner=b["owner"].get("name") or f"Any {words.low(b['owner'].get('seat') or 'person')}", proof=(b["ending"]["done"] or {}).get("says"))
            for t in b["threads"]:
                got = {s["stage"]: s["got"] for s in t["stages"]}
                if t["to"].get("person") == my and b["state"] != "closed" and not (got["done"] if t["hold"] else got["understood"]): add(t["key"], "act", "message", f"{(t['frm'] or 'Somebody').split(',')[0]} asked you", t["words"][:90], got["made"]["at"], by=b["due"], seen=got["received"], says="Say it back in your own words, then what you'll do.", **base)
            if ask and (ask["to_person"] == my and not late or late and (ask.get("backup") or {}).get("person") == my): add(b["key"] + ":ask", "act", "users", f"{ask['was'].get('name')} wants you to take this", b["name"], ask["at"], by=ask.get("by") if not late else None, says=f"{ask['why']} It stays with {ask['was'].get('name')} until you take it.", backup=(ask.get("backup") or {}).get("name"), **base)
            elif b["state"] != "closed" and (b["owner"].get("person") == my or not b["owner"].get("person") and b["owner"].get("seat") == role): add(b["key"], "act", "clock" if b["duties"] else "message", b["name"], f"“{(b['words'] or b['what'])[:80]}”", b["at"], by=b["due"], says=f"It closes when: {words.low(b['closes'] or 'the record shows it')}.", **base)
        if k.may("trouble"):
            for r in store.worked(c, "trouble"):
                b = r["body"]
                if b["staff"] == my: add("trouble:" + r["key"], "act", "activity", "You wrote this, and nobody's been told", f"“{b['words'][:80]}”", b["at"], pid=b["patient"], url="/workflows/runs", says="Open an item and FAITH gets the call ready. If it's nothing new, leave it.")
        if k.may("concern"):
            routes = {}
            for r in store.worked(c, "concern"):
                b = r["body"]
                if b["state"] == "closed" or not (a := b.get("chart_alert")) or a.get("emergency"): continue
                manager = role in LEADS and (b["urgent"] or b["state"] == "overdue")
                branch = r["branch"]
                if b["urgent"] and branch and branch not in routes and k.may("on-call"):
                    routes[branch] = line.covered(c, branch, now)["route"]
                if not (manager or b["owner"].get("person") == my or my in routes.get(branch, {}).values() and b["urgent"]): continue
                add("concern:" + r["key"], "act", "alert" if a["kind"] == "chart-emergency" else "clock",
                    a["title"], f"“{b['words'][:90]}”", a["at"], by=a["due"], pid=b["patient"],
                    url="/operations/escalations/" + quote(r["key"]), owner=b["owner"].get("name") or a["owner"],
                    says=a["closes"])
        if k.may("acceptance"):
            for r in store.worked(c, "acceptance"):          # a group that hears no more often than chance explains (HH-709)
                b = r["body"]
                if b["dropped"]: add("acceptance:" + r["key"], "act", "alert", f"{b['value']}: fewer are being accepted", b["words"][:120], b["ran_at"], url=k.url("ACC") or "/", owner="The administrator and compliance", says="Read the referrals that were declined, and ask why. Nobody's job is on this list. It's a question.")
        if k.may_write("outage-match") and g.me["branch"] not in (None, "", "All"):          # the chart came back and says something else about a visit (HH-691)
            n = c.execute("select count(*) n, min(body->>'matched_at') at from record where source = 'outage-match' and body->>'state' = 'open'").fetchone()
            if n["n"]: add("outage", "act", "calendar", f"{many(n['n'], 'visit')} {'says' if n['n'] == 1 else 'say'} two different things", "The chart was down, and now it says something else", n["at"], url=k.url("DWN") or "/", owner="Whoever schedules for the branch", says="What was written in FAITH stands until somebody says which is right.")
        for r in store.find(c, "report-share") if k.may("report-share") else []:          # a report somebody shared with this person (ST05)
            b = r["body"]
            if b["to"] == my and not b.get("opened_at") and k.url("QA07", report=b["report"]): add("share:" + r["key"], "update", "file", f"{b['by_name'].split()[0]} shared a report", b["name"], b["at"], url=k.url("QA07", report=b["report"]), owner=b["by_name"], says="It's saved as it stood. Opening it takes it off this list.")
        for r in store.worked(c, "own-pattern"):          # a pattern in somebody's work: theirs first, and whoever they answer to when it's that person's turn (HH-666). The database sorts out who sees which
            b = r["body"]; said_ = b["answer"]
            if b["person"] == my: add("own:" + r["key"], "update" if said_ else "act", "activity", "Something in your work keeps coming up", f"{b['what']}, {b['count']} in the last month", b["began"], by=None if said_ or b["manager_on"] <= f"{now:%Y-%m-%d}" else b["manager_on"] + "T08:00", url=k.url("MYW"), says="You've written what got in the way." if said_ else "You see this before anybody else. Say what got in the way, and it goes with it when your manager sees it." if b["manager_on"] > f"{now:%Y-%m-%d}" else "You heard first, and your manager can see it now. Say what got in the way.")
            else: add("own:" + r["key"], "act", "users", f"{b['name']} and you have something to talk about", f"{b['what']}, {b['count']} in the last month", b["manager_on"], url=k.url("MYW"), says=f"They wrote: “{said_['words'][:200]}”" if said_ else "They heard first and haven't written anything yet. Ask what got in the way.")
        if k.may("visit-yes"):
            n = c.execute("select count(*) n, min(body->>'act_by') by, min(record_key) one, min(patient_id) pid from worked_out where source = 'visit-yes' and body->'who'->>'person' = %s", (my,)).fetchone()
            if n["n"]: add("yes", "act", "calendar", f"{many(n['n'], 'visit')} need{'s' if n['n'] == 1 else ''} your yes", "You haven't said these times work for you", now, by=n["by"], url=k.url("CM01", patientId=n["pid"]) or "/", says="The patient's yes, yours and the schedule's have to be to the same version.")
        for r in c.execute("select record_key key, patient_id pid, body from record where source = 'message' and body->'to'->>'person' = %s and body->>'made_at' >= %s order by body->>'made_at' desc limit 60", (my, (now - timedelta(days=3)).isoformat()[:19])).fetchall():
            b = r["body"]; kind = b["about"].get("kind")
            if r["key"] in tied or any(o["id"] == b["about"].get("emergency") for o in out) and kind != "You're clear": continue
            if kind == "Handoff": add(r["key"], "seen" if b.get("acknowledged_at") else "act", "users", "A duty is being handed to you", b["words"][:90], b["made_at"], pid=r["pid"], url=f"/duties/{quote(r['key'])}/transfer", by=b["about"].get("due_at"), seen=b.get("received_at"), owner=b["about"].get("held_by") or b["about"].get("sent_by_name"), says="Opening it doesn't take it. Say yes or no there.")
            else: add(r["key"], "seen" if b.get("received_at") else "update", "message", kind or "A message", b["words"][:90], b["made_at"], pid=r["pid"], url=f"/emergencies/{quote(b['about']['emergency'])}" if b["about"].get("emergency") else f"/workflows/runs/{quote(b['about']['item'])}" if b["about"].get("item") else None, seen=b.get("received_at"), says=b["words"], owner=b["about"].get("sent_by_name"), message=True)
        if role in LEADS and k.may("on-call"):
            for br in branches(c):
                v = line.covered(c, br, now)
                if v["state"] in ("Not covered", "Limited"): add("cover:" + br, "act", "phone", f"{br} branch: {words.low(v['state'])} tonight", v["why"], now, url="/communications/coverage", owner=v["who"] or "Nobody", says="Until somebody answers a test, nothing goes out that asks a patient for an answer.")
        return sorted(out, key=lambda x: (x["icon"] != "alert", x["by"] or "9", x["at"]))
    def branches(c): return [g.me["branch"]] if g.me["branch"] and g.me["branch"] != "All" else [r["b"] for r in c.execute("select record_key b from record where source = 'branches' and coalesce(body->>'closed', '') = '' order by 1").fetchall()]

    @k.screen("ST07", needs=["branches"], path="/notifications")
    def alerts():
        k.fresh(); a = request.args; show = a.get("show") if a.get("show") in ("act", "update", "seen") else "act"
        with k.seen() as c:
            now = k.now(c); l = waiting(c, now); rows = [x for x in l if x["group"] == show]; H = heads(c, [x["pid"] for x in l]) if k.may("patients") else {}; sel = next((x for x in rows if x["id"] == a.get("for")), rows[0] if rows else None)
            if sel and sel.get("message") and not sel["seen"] and a.get("for") == sel["id"]: line.upd(c, "message", sel["id"], dict(received_at=now.isoformat()[:19]), "Opened a message"); sel["seen"] = now.isoformat()
            k.note(c, "read", "What's waiting on me", None, open=len(rows))
        pick = d.wrap("flex", *[el("a", f"{t} {sum(x['group'] == s for x in l)}", cls="chip " + ("cyan" if s == show else "mute"), href=f"?show={s}", aria_current="page" if s == show else None, style="min-height:32px") for s, t in (("act", "Needs action"), ("update", "Updates"), ("seen", "Seen"))]); tone = lambda x: left(x["by"], now) if x["by"] else (stamp(x["at"]), "mute")
        page = max(int(a.get("p") or 1) if (a.get("p") or "1").isdigit() else 1, 1); part = rows[(page - 1) * 12:page * 12]; Q = lambda **q: "?" + "&".join(f"{n}={quote(str(v))}" for n, v in dict(show=show, p=page, **q).items())
        item = lambda x: el("a", el("span", d.icon(x["icon"], 22), cls="alertIcon " + ("red" if x["icon"] == "alert" else tone(x)[1])), el("span", el("b", x["title"]), el("small", (H.get(x["pid"], "") + " · " if H.get(x["pid"]) else "") + x["under"], cls="muted")), el("span", d.tag(("By " + (clock(x["by"]) if x["by"][:10] == f"{now:%Y-%m-%d}" else stamp(x["by"])) if x["icon"] != "alert" else "Now"), "red" if x["icon"] == "alert" else tone(x)[1]) if x["by"] else "", el("small", stamp(x["at"]), cls="muted")), cls="alertRow" + (" on" if x is sel else ""), href=Q(**{"for": x["id"]}))
        turn = d.between(d.txt(many(len(rows), "thing")), d.flex(d.btn("Back", Q(p=page - 1)) if page > 1 else "", d.btn("More", Q(p=page + 1)) if page * 12 < len(rows) else "", d.txt("What's due first is first")))
        center = d.flush("What's waiting on you", j(d.wrap("pad", pick), *[item(x) for x in part], d.wrap("pad", turn) if rows else d.wrap("pad", d.none("Nothing is waiting on you right now."))), d.tag(f"{sum(x['group'] == 'act' for x in l)} open", "warn"))
        if sel:
            t, tn = left(sel["by"], now) if sel["by"] else ("No time set", "mute")
            side = d.panel(sel["title"], d.stack(d.sub("Nobody has it yet" if (sel["owner"] or "Nobody").startswith("Nobody") else f"{sel['owner']} has it", f"{sel['backup']} is the backup." if sel["backup"] else "Nobody is named as the backup."), d.rows([("Time left", d.tag("Now" if sel["icon"] == "alert" else t, "red" if sel["icon"] == "alert" else tn)), ("Came in", stamp(sel["at"])), ("Opened", d.tag("Yes", "cyan") if sel["seen"] else d.tag("Not by you yet", "mute")), ("What shows it's done", sel["proof"] or d.tag("Nothing yet", "warn"))]), d.note(H.get(sel["pid"]) or "What it needs", sel["says"]), d.flex(d.btn("Open it", sel["url"], "primary") if sel["url"] else "", d.btn("Open the chart", f"/patients/{sel['pid']}") if sel["pid"] and k.may("patients") and sel["pid"] in H else "")))
        else: side = d.panel("Nothing picked", d.txt("When something needs you, who has it and how long is left shows here."))
        first = next((x for x in l if x["group"] == "act" and (x["icon"] == "alert" or x["by"] and left(x["by"], now)[1] in ("red", "warn"))), None)
        band = d.wrap("alertBand", el("span", d.icon("bell", 22), cls="alertIcon " + ("red" if first["icon"] == "alert" else "warn")), el("div", el("b", first["title"] + (f", due {stamp(first['by'])}" if first["by"] and first["icon"] != "alert" else "")), d.txt((H.get(first["pid"], "") + ". " if H.get(first["pid"]) else "") + first["under"])), d.btn("See it", first["url"], "primary") if first["url"] else "") if first else ""
        return k.desk("ST07", d.wrap("fh-pile", band, d.cols(1.65, 1, center, side)), title="What's waiting on you", actions=[d.btn("Who's watching the line", "/communications/coverage") if k.may_open("WCH") else ""])

    # ---- A possible emergency

    @k.screen("EMG", path="/emergencies/<key>")
    def emergency(key):
        k.fresh(); my = me_()
        with k.seen() as c:
            r = c.execute("select patient_id pid, branch, body from record where source = 'emergency' and record_key = %s", (key,)).fetchone(); now = k.now(c)
            if not r: return k.refuse("An emergency", None, 404)
            b, pid = r["body"], r["pid"]; name = heads(c, [pid]).get(pid, pid); k.note(c, "read", "A possible emergency", pid, key=key)
        with line.as_line(k.s) as c: st = line.standing(c, pid, now); home = store.get(c, "patients", pid) or {}
        ans = {p: dict(did=x["did"], at=x["at"]) for p, x in line.answers_of(b).items()}; has = b.get("has_her")
        if has: ans[has["person"]] = dict(did="has it", at=has["at"])
        first = b["recognized_at"]["seen"]; rung, _ = m.ringing(first, now.isoformat(), {x["seat"]: x["person"] for x in b["called"] or []}, ans); who = {x["person"]: x for x in b["called"] or []}; said = (b.get("her_answer") or {}).get("said", []); proved = b["help_established"] == "yes"; over = b.get("ended"); mine = has and has["person"] == my; may = (my in who or g.me["role"] in LEADS) and not over
        way = [("Came in", clock(first), "mint"), ("Words went back", clock(b["words_sent"][0]["at"]) if any(x["at"] for x in b["words_sent"] or []) else "Nothing went", "mint" if any(x["landed"] for x in b["words_sent"] or []) else "red"), ("A person has it", f"{has['name']}, {clock(has['at'])}" if has else "Nobody yet", "mint" if has else "red"), ("Help is there", clock(b["how_we_know"]["at"]) if proved else "Nothing shows it", "mint" if proved else "warn"), ("Over", clock(over["at"]) if over else "Still open", "mint" if over else "cyan")]
        from .following import chain
        sent = d.flush("What FAITH said back", d.table(["Words", "How", "Got there"], [[x["words"], {"text": "Text", "voice": "Automated call"}[x["way"]], d.tag("Yes", "mint") if x["landed"] else d.tag(x.get("why") or "They'd stopped texts" if x.get("blocked") else "Not known", "red" if x.get("why") or x.get("blocked") else "warn")] for x in b["words_sent"] or []], stacks=True))
        calls = d.flush("Who's being called", d.table(["Who", "Why them", "Started", "Now"], [[d.sub(who[x["person"]]["name"] or "Someone", ""), {"nurse": "On call tonight", "backup": "Backup", "manager": "Manager on call", "top": "Director of nursing"}.get(x["seat"], x["seat"]), clock(who[x["person"]]["starts"]), d.tag(*CALL.get(x["state"], (x["state"], "mute")))] for x in rung], empty="Nobody was on the list. That's the first thing to fix.", stacks=True), d.tag("Side by side", "cyan"))
        note = d.note("Over", f"{over['how']}. {over['by']}: “{over['words']}”", "mint") if over else d.note(f"{has['name']} has {name}", f"“{has['will']}”", "mint" if proved else "warn") if has else d.note("Nobody has this yet", "Picking up isn't having it. The first person to say what they'll do has it, and everyone else is told by name.", "red")
        note = j(d.note("Be careful who's listening", m.CAREFUL + " You can call 911 for them, with the address on this page.", "red"), note) if (b.get("tried_and_left") or {}).get("hush") and not over else note
        take = d.form(f"/emergencies/{key}/accept", d.say("will", "What you'll do right now", need=True, maxlength=300, placeholder="I'm calling now and staying on until the crew is there"), save="I have this patient") if may and not has else ""
        learn = d.form(f"/emergencies/{key}/learned", d.say("which", "What you learned", options=[("", "Something else, and help isn't shown yet"), *m.PROOFS.items()]), d.say("words", "In your words, or theirs", rows=2, need=True), save="Write it down") if may and has else ""
        stop = d.dialog("over", "How did it end?", d.form(f"/emergencies/{key}/over", d.say("how", "How it ended", options=[(x, t) for x, t in line.ENDS.items()], need=True), d.say("words", "How you know", rows=2, need=True), save="It's over")) if may and has else ""
        side = j(d.panel(name, d.stack(d.rows([("Phone", f"Ends in {st['number'][-4:]}" if st["number"] else "Not on file"), ("Speaks", st["language"] or "Not on file"), ("Helper", f"{st['helper']['name']}, {words.low(st['helper'].get('relationship') or 'named on the record')}" if st["helper"] else "Nobody named"), ("Address", home.get("address") or "Not on file"), ("Dispatch there", b.get("dispatch_number") or d.tag("Nobody has looked it up", "warn"))]), d.btn("Open the chart", f"/patients/{pid}") if k.may("patients") else "")),
            d.panel("What shows help is there", d.stack(*[d.row(t, d.tag("Shown", "mint") if any(x["proof"] == p for x in said) else d.tag("No", "mute")) for p, t in m.PROOFS.items()], d.txt("“OK” doesn't count, and neither does “I called 911.”"))))
        heard = d.flush("What people learned", d.table(["When", "Who", "What"], [[clock(x["at"]), x["by"], x["words"]] for x in said], stacks=True)) if said else ""
        return k.desk("EMG", d.wrap("fh-pile", d.panel(f"“{b['what_she_said']}”", chain(way), name, id="emgWay"), d.cols(1.65, 1, d.wrap("fh-pile", d.panel("Who has it", d.stack(note, take, learn, d.flex(d.do("I can't take it", f"/emergencies/{key}/cant")) if my in who and may and not has and my not in ans else "")), calls, sent, heard), d.wrap("fh-pile", side))), title="Could be an emergency", ctx=dict(patientId=pid), actions=[d.btn("It's over", open="over", tone="primary") if stop else ""], dialogs=[stop])

    def step(f):
        def go(key):
            with k.seen() as c: r = c.execute("select patient_id pid, body from record where source = 'emergency' and record_key = %s", (key,)).fetchone()
            if not r: return k.refuse("An emergency", None, 404)
            if not (any(x["person"] == me_() for x in r["body"]["called"] or []) or g.me["role"] in LEADS): return k.refuse("An emergency somebody else was called for", r["pid"])
            if r["body"].get("ended"): return k.back(f"{r['body']['ended']['by']} already closed it.")
            try: said = f(key)
            except line.Not as e: return k.back(str(e), again=True)
            with k.seen() as c: k.note(c, "changed", f.__doc__, r["pid"], key=key)
            return k.back(said)
        go.__name__ = f.__name__; go.__module__ = f.__module__; return k.change(f"/emergencies/<key>/{f.__name__}")(go)
    @step
    def accept(key): "Took an emergency"; line.accept(k.s, key, me_(), request.form.get("will"), g.me["signed_in"]); return "It's yours. Everyone else was told by name."
    @step
    def cant(key): "Couldn't take an emergency"; line.cant(k.s, key, me_(), g.me["signed_in"]); return "Written down. The others are still being called."
    @step
    def learned(key):
        "Wrote down what was learned"
        t = " ".join(request.form.get("words", "").split())[:300]
        if not t: raise line.Not("Write what you learned.")
        return "That shows help is there. Close it when you're done." if line.proof(k.s, key, request.form.get("which"), t, me_(), g.me["signed_in"]) else "Written down. Nothing shows help is there yet, so it stays open."
    @step
    def over(key): "Closed an emergency"; line.end(k.s, key, me_(), request.form.get("how"), request.form.get("words"), g.me["signed_in"]); return "Closed. Telling the doctor is the next thing owed, and it's on the list."

    # ---- Who's watching (HH-591 to 594)

    @k.screen("WCH", path="/communications/coverage")
    def watching():
        k.fresh()
        with k.seen() as c:
            now = k.now(c); l = [(b, line.covered(c, b, now)) for b in branches(c)]; N = k.names(c); k.note(c, "read", "Who's watching the line", None)
            wait = {r["branch"]: r["n"] for r in c.execute("select branch, count(*) n from worked_out where source = 'follow-line' and body->>'state' in ('open', 'open again') and body->>'due' is not null and record_key not like 'ITEM-%%' group by 1").fetchall()} if k.may("follow-line") else {}
        off = [t for t, v in l if v["state"] in ("Not covered", "Limited")]; after = line.after_hours(now); may = g.me["role"] in LEADS
        per = lambda b, v: d.panel(f"{b} branch", d.stack(d.sub(v["who"] or "Nobody", v["why"]), d.rows([("Now", f"{v['hours']}, until {v['until']}"), *[(t, N.get(v["route"].get(s)) or "Nobody named") for s, t in (("nurse", "First"), ("backup", "Backup"), ("manager", "Manager on call"), ("top", "Last in line")) if v["route"].get(s) or s != "manager" or after], ("Last test", d.tag(f"{clock(v['test']['at'])}, {'answered' if v['test']['answered'] else 'no answer'}", "mint" if v["test"]["answered"] else "red") if v["test"] else d.tag("Nobody has tested it", "warn") if after else "Not needed while the office is open"), *([("Waiting on a person", str(wait[b]))] if wait.get(b) else [])]), d.flex(d.do("Test it now", "/communications/coverage/test", branch=b, off=None if after else "The office is open, so there's nobody on call to test. Try it after 5 PM."), d.txt("Rings whoever is on the list. Nobody gets a warning.")) if may else ""), d.tag(v["state"], COVER[v["state"]]))
        ways = d.flush("Every way in", d.table(["Way in", "Who's watching", "Hours", "What happens when it breaks"], [
            ["A text to the agency's number", "FAITH reads every one for danger first. A person answers", "Every hour", "The second phone company takes over. What was held is checked again before it goes"], ["A call to the agency's number", "The office from 8 to 5, the nurse on call after", "Every hour", "The backup, then the manager, then the director of nursing"],
            ["The patient and family pages", "The same line reads them, danger first", "Every hour", "They can still call or text"], ["A note to somebody on the care", "Whoever it was sent to", "Their own hours", "The sender sees that nobody opened it, and it goes to the backup they named"]], stacks=True))
        need = d.panel("What needs a person who answered", d.stack(*[d.row(t, d.tag("Off in " + ", ".join(off), "red") if off else d.tag("On", "mint")) for t in line.NEEDS_SOMEONE], d.txt("These stay off wherever nobody has answered a test."))); alone = d.panel("What runs either way", d.stack(*[d.row(t, d.tag("On", "mint")) for t in line.WORKS_ALONE]))
        return k.desk("WCH", d.wrap("fh-pile", d.wrap("cover-grid", *[per(b, v) for b, v in l]), ways, d.cols(1, 1, need, alone)))

    @k.change("/communications/coverage/test", only=LEADS)
    def test_the_line():
        b = request.form.get("branch", "")
        with k.seen() as c: ok = b in branches(c)
        if not ok: return k.refuse("Test the line in another branch")
        try: v = line.test_line(k.s, b, g.me["signed_in"])
        except line.Not as e: return k.back(str(e))
        return k.back(f"{b}: {words.low(v['state'])}. {v['why']}.")
