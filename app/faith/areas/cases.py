"""Three pages for things that went wrong: a complaint looked into (QA08), an incident answered (AD11), and FAITH itself needing help (AD10).

A complaint or an incident keeps everything in its own record, so the database's rule about who may open it covers every word written here (HH-687).
What leaves it is one plain job, like a call to make, that says nothing about a complaint."""
import re
from datetime import date
from flask import g, request
from psycopg.types.json import Jsonb
from .. import line, store, words
from ..rules.library import NoRule, read
from ..ui import care as v, desk as d
from ..ui.html import el, j
from .assurance import build, one
from .following import chain
from .needs import many, stamp

day = lambda x: words.short_day(str(x)[:10]) if x else "Not set"
ASKS = {"call": ("Call the patient back", "The office said it would call", "Somebody talked with them"), "time": ("Settle the time of the next visit with the patient", "The office said it would settle the visit time", "The schedule shows it, and the patient knows"), "supplies": ("Check the supplies are in the home", "The office said it would check on the supplies", "The supplies are in the home")}
SEATS = {"Patient care manager": "Patient care manager", "Scheduler": "Scheduler", "Nurse": "Nurse", "Supply clerk": "Supply clerk"}
STANDS = {"ok": ("Checked", "mint"), "other": ("Says something else", "red"), "none": ("Nothing there", "warn"), "can't tell": ("Can't tell", "violet")}
TOLD = {"patient": "The patient or their family", "doctor": "The doctor", "state": "The state or Medicare", "nobody": "Nobody has to be told", "lawyer": "A lawyer looks first"}
CATEGORY = ["A page won't open", "Something is wrong on a page", "Something is slow", "A list is missing something", "A message didn't go", "Something else"]; IMPACT = ["One person is stuck", "One branch is stuck", "Everybody is stuck", "Work goes on, with a workaround"]; DESK = "Support desk (made up)"

def routes(app, k):
    me = lambda c, **x: dict(by=g.me["person_id"], typed_by=g.me["signed_in"], name=g.me["name"], at=line.iso(k.now(c)), **x)
    def answer_by(c, opened):          # the library's own count of days, the same one the case list uses
        try: return read(c).due("case-answer", opened).date().isoformat()
        except NoRule: return None
    def case(c, source, cid): r = c.execute("select record_key key, patient_id pid, branch, body from record where source = %s and record_key = %s", (source, cid)).fetchone(); return r and dict(r["body"], id=r["key"], pid=r["pid"], branch=r["body"].get("branch") or r["branch"], source=source, due=r["body"].get("due") or answer_by(c, r["body"]["opened"]))
    def oldest(source, name):          # the one that's been open the longest, from what this person can open
        return lambda c, ctx: (lambda r: {name: r["k"]} if r else None)(c.execute("select record_key k from record where source = %s order by coalesce(body->>'closed', '') <> '', body->>'opened', record_key limit 1", (source,)).fetchone())
    def leads(c, x): return c.execute("select person_id id, name, role from person where active and kind = 'person' and (role in ('Compliance lead', 'Quality lead', 'Privacy officer', 'Director of nursing', 'Administrator') or role in ('Patient care manager', 'Branch manager') and branch = %s) order by role, name", (x["branch"],)).fetchall()
    def past(c, x):
        """Every change to one case, oldest first. The words of the ones before are still there."""
        N = k.names(c); said = dict(owner_person="Who has it", due="The day to answer by", backup="Who steps in", checks="What was checked", jobs="A job given out", word_back="Word back from them", scopes="Who it touches", content="What happened, checked", tell="Who has to be told", next_look="The next look", notes="A note", closed="Closed", did="What was decided", words="What was said", case_id="Opened")
        return [v.step(stamp(h["known_at"]) if h["known_at"].hour else day(h["known_at"]), "Opened" if i == 0 else ". ".join(dict.fromkeys(said[f] for f in h["body"] if f in said)) or "Changed", N.get(h.get("typed_by") or h.get("person"), "") or "", "cyan", 156) for i, h in enumerate(store.history(c, x["source"], x["id"]))]

    # ---- QA08, one complaint looked into

    def evidence(c, x):
        """What's on file near the day it's about, one row for each place somebody has to look. FAITH finds the records, and a person says what they show."""
        pid, dd = x["pid"], x["date"]; near = lambda t: t and abs((date.fromisoformat(str(t)[:10]) - date.fromisoformat(dd)).days) <= 3; f = lambda s: [r["body"] for r in store.find(c, s, pid)] if pid and k.may(s) else None
        calls, texts, visits, jobs = f("after-hours-calls"), f("patient-messages"), f("visits"), x.get("jobs") or []
        def rows(l, at, say): return None if l is None else [(stamp(r[at]) if "T" in str(r[at]) else day(r[at]), say(r)) for r in sorted((r for r in l if near(r.get(at))), key=lambda r: str(r[at]))]
        with line.as_line(k.s, g.me["person_id"]) as fa: live = {r["k"]: r["b"] for r in fa.execute("select record_key k, body b from worked_out where source = 'follow-line' and record_key = any(%s)", ([q["key"] for q in jobs],)).fetchall()}
        job = lambda q: (live.get(q["key"]) or {}); back = x.get("word_back")
        return [("came", "What they told us", [(day(x["opened"]), x.get("words") or x["what"])], None), ("visits", "Visits near that day", rows(visits, "date", lambda r: f"{r['discipline']}, {r['status']}" + (f", {r['start'][11:16]} to {(r.get('end') or '')[11:16] or 'no end'}" if r.get("start") else "")), None),
            ("messages", "Calls and messages near that day", rows(texts, "at", lambda r: f"{r['way']} {words.low(r['direction'])}. {r['text']} {r.get('answer') or ''}"), None), ("nights", "Calls after hours near that day", rows(calls, "at", lambda r: f"{r['about']}. {r['outcome']}"), None),
            ("job", "The job we gave out", [(stamp(q["at"]), f"{q['what']}. {q['to']}. {'Done' if (job(q).get('ending') or {}).get('done') else 'Not done yet'}") for q in jobs], "done" if jobs and all((job(q).get("ending") or {}).get("done") for q in jobs) else "open"), ("back", "What they said back", [(stamp(back["at"]), f"“{back['words']}” {back['how']}, written down by {back['name']}")] if back else [], "done" if back else "open")]

    @k.screen("QA08", needs=["complaints"], path="/quality/reviews/<case_>", find=oldest("complaints", "case_"))
    def complaint(case_):
        k.fresh()
        with k.seen() as c:
            x = case(c, "complaints", case_)
            if not x: return k.refuse("A private case", None, 403)
            p = store.get(c, "patients", x["pid"]) if x["pid"] and k.may("patients") else None; E = evidence(c, x); hist = past(c, x); L = leads(c, x); today = k.now(c).date().isoformat(); others = [dict(r["body"], id=r["key"]) for r in store.find(c, "complaints") if r["key"] != case_]; k.note(c, "read", "A private case", x["pid"], case=case_)
        may = k.may_write("complaints") and not x.get("closed"); C = x.get("checks") or {}; url = f"/quality/reviews/{case_}"; back = x.get("word_back"); left = [i for i, _, _, st in E if st is None and i not in C]
        def standing(i, st): return d.tag(*STANDS[C[i]["stands"]]) if i in C else d.tag("Done", "mint") if st == "done" else d.tag("Open", "warn")
        def found(l): return "Your job can't open these" if l is None else "Nothing on file" if not l else l[0][1][:90] if len(l) == 1 else many(len(l), "record")
        table = d.flush("What's on file", d.table(["", "Where", "Found", "Status", "Who looked"], [[f"{n + 1:02d}", d.sub(t, found(l)), d.btn("Look", open="see-" + i), standing(i, st), C[i]["name"] if i in C else "Nobody yet" if st is None else ""] for n, (i, t, l, st) in enumerate(E)], stacks=True), d.tag(many(sum(len(l or []) for _, _, l, _ in E), "record"), "cyan"))
        head = d.panel(f"{x['id']} / {x['what']}", d.stack(d.sub(f"{x['what']}, {day(x['date'])}", f"{(p or {}).get('first', '')} {(p or {}).get('last', '')} · {x['pid'] or 'No patient'} · {x['branch']} branch · opened {day(x['opened'])}".strip(" ·")), d.txt(f"“{x['words']}”", "muted") if x.get("words") else "",
            d.note("Closed", f"{x.get('did') or 'No decision is on file for this one'}. {day(x['closed'])}.", "mint") if x.get("closed") else d.note(f"{many(len(left), 'place')} nobody has looked yet" if left else "Every place has been looked at", "FAITH found the records. It doesn't say who's right. A person looks at each one and writes what it shows." if left else "What's left is the call and what they say back." if not back else "They've been heard. Close it once you've decided what changes.", "cyan")), d.tag("Private", "violet"))
        who = d.panel("Who follows it up", d.stack(d.field("Who has it", x.get("owner_name") or x["owner"]), d.field("Answer by", day(x.get("due"))), d.field("If they can't", x.get("backup") or "Nobody named yet"), d.rows([("Who can open this", d.tag("Private", "violet")), ("Word back from them", d.tag("On file", "mint") if back else d.tag("Waiting for it", "warn"))]), d.btn("Change these", open="who") if may else "", d.btn("Write what they said back", open="back") if may else ""))
        see = [d.dialog("see-" + i, t, d.stack(*[d.sub(a, b) for a, b in l or []] or [d.txt("Your job can't open these records. Ask the director of nursing to look." if l is None else "There's nothing on file within three days of it. That isn't proof that nothing happened.")], d.note(STANDS[C[i]["stands"]][0], f"{C[i]['words'].rstrip('.')}. {C[i]['name']}, {stamp(C[i]['at'])}", STANDS[C[i]["stands"]][1]) if i in C else "",
            d.form(url + "/check", d.say("stands", "What does it show?", options=[("", "Choose")] + [(a, b[0]) for a, b in STANDS.items()], need=True), d.say("words", "In your words", rows=2, need=True), save="Save", item=i) if may and st is None else "")) for i, t, l, st in E]
        dialogs = [*see, d.dialog("history", "Everything that happened to it", d.stack(d.wrap("", *hist), d.txt("Nothing here is ever erased. Only people who can open the case see this."))), d.dialog("others", "Other complaints", d.stack(*[d.row(d.sub(f"{o['id']} / {o['what']}", f"Opened {day(o['opened'])} · {'closed' if o.get('closed') else 'open'}"), d.btn("Open", f"/quality/reviews/{o['id']}")) for o in sorted(others, key=lambda o: (bool(o.get("closed")), o["opened"]))]))]
        if may:
            dialogs += [d.dialog("give", "Give out a follow-up", d.form(url + "/job", d.say("ask", "What needs doing", options=[("", "Choose")] + [(a, b[0]) for a, b in ASKS.items()], need=True), d.say("seat", "Who does it", options=[("", "Choose")] + list(SEATS.items()), need=True), d.say("limit", "How soon", options=[("reply-now", "Within the hour"), ("reply-today", "By the end of the business day")], value="reply-today"), d.note("They won't see the complaint", "The job says what to do and who for. It has no place for you to type, so nothing private slips into it.", "violet"), save="Give it out")) if x["pid"] else "",
                d.dialog("who", "Who follows it up", d.form(url + "/who", d.say("to", "Who has it", options=[("", f"Leave it with {x.get('owner_name') or x['owner']}")] + [(m["id"], f"{m['name']}, {m['role']}") for m in L if m["id"] != x.get("owner_person")]), d.say("due", "Answer by", "date", x.get("due") or "", min=today), d.say("backup", "If they can't", value=x.get("backup") or "", hint="A name or a job"), d.txt("Don't give it to somebody it's about."), save="Save")),
                d.dialog("back", "What did they say back?", d.form(url + "/back", d.say("words", "Their words", rows=3, need=True), d.say("how", "How you heard", options=[("", "Choose"), "By phone", "In writing", "In person"], need=True), d.txt("A call that was made isn't an answer. Write this only once they've spoken with you."), save="Save it"))]
        return k.desk("QA08", d.cols(1.45, 1, j(head, table), j(who, d.note("Keep it private", "Give out only the job. What you think, and who it's about, stays on this page.", "warn"), d.note("Hear from them again", "A complaint ends when they've had an answer, and not when somebody has called.", "cyan"))), ctx=dict(case_=case_, patientId=x["pid"]) if x["pid"] else dict(case_=case_), dialogs=[y for y in dialogs if y],
            actions=[d.btn("Other complaints", open="others"), d.btn("What happened to it", open="history"), d.btn("Close it", f"/operations/cases/{case_}") if may else "", d.btn("Give out a follow-up", open="give", tone="primary", off=None if x["pid"] else "It isn't about a patient, so there's nobody to call") if may else d.btn("The whole case", f"/operations/cases/{case_}")])

    def save(source, cid, name, make, said):
        """Adds to a private case, for somebody who can open it. make(c, x) gives what's new, or a line that says why not."""
        with k.seen() as c:
            line.lock(c, f"case {cid}"); x = case(c, source, cid)
            if not x: return k.refuse("A private case", None, 403)
            if x.get("closed"): return k.back("That case is closed.")
            new = make(c, x)
            if isinstance(new, str): return k.back(new, again=True)
            store.put(c, source, cid, new, x["pid"], x["branch"], why="A private case"); k.note(c, "changed", "A private case", x["pid"], case=cid)
        return k.back(said)
    def give_to(c, x, to): return next((dict(owner_person=m["id"], owner_name=m["name"], owner=m["role"]) for m in leads(c, x) if m["id"] == to), None)
    def good_day(c, t): return bool(re.fullmatch(r"\d{4}-\d\d-\d\d", t)) and t >= k.now(c).date().isoformat()

    @k.change("/quality/reviews/<case_>/check", writes="complaints")
    def check_place(case_):
        i, st, w = one("item", 10), one("stands", 12), one("words")
        return save("complaints", case_, "check", lambda c, x: dict(checks={**(x.get("checks") or {}), i: me(c, stands=st, words=w)}) if i in ("came", "visits", "messages", "nights") and st in STANDS and len(w) > 2 else "Pick what it shows and say it in your words.", "Saved with your name.")
    @k.change("/quality/reviews/<case_>/who", writes="complaints")
    def who_has_it(case_):
        def make(c, x):
            to, due, b = one("to", 20), one("due", 10), one("backup", 80); own = give_to(c, x, to) if to else {}
            return "Pick somebody from the list." if own is None else "Pick a day from today on." if due and due != x.get("due") and not good_day(c, due) else {**own, **(dict(due=due) if due else {}), "backup": b or None}
        return save("complaints", case_, "who", make, "Saved.")
    @k.change("/quality/reviews/<case_>/back", writes="complaints")
    def word_back(case_):
        w, how = one("words", 800), one("how", 20); return save("complaints", case_, "back", lambda c, x: dict(word_back=me(c, words=w, how=how)) if len(w) > 2 and how in ("By phone", "In writing", "In person") else "Write what they said and how you heard it.", "On file. Close it once you've decided what changes.")
    @k.change("/quality/reviews/<case_>/job", writes="complaints")
    def give_out(case_):
        a, seat, limit = one("ask", 10), one("seat", 30), one("limit", 12)
        def make(c, x):
            if a not in ASKS or seat not in SEATS or limit not in ("reply-now", "reply-today") or not x["pid"]: return "Pick what needs doing and who does it."
            with line.as_line(k.s, g.me["person_id"]) as f: key = line.job(f, x["pid"], ASKS[a][0], seat, limit, None, ASKS[a][1], what_done=ASKS[a][2], why="A job the office gave out")
            return dict(jobs=(x.get("jobs") or []) + [me(c, key=key, what=ASKS[a][0], to=seat)])
        return save("complaints", case_, "job", make, f"It's on the {words.low(SEATS.get(seat, 'their'))}'s list. It doesn't mention a complaint.")

    # ---- AD11, one incident answered

    @k.screen("AD11", needs=["incidents"], path="/administration/incidents/<id>", find=oldest("incidents", "id"))
    def incident(id):
        k.fresh()
        with k.seen() as c:
            x = case(c, "incidents", id)
            if not x: return k.refuse("A private case", None, 403)
            S = x.get("scopes") or []; now_ = S[-1] if S else None; pids = now_["patients"] if now_ else []; hist = past(c, x); L = leads(c, x); today = k.now(c).date().isoformat(); others = [dict(r["body"], id=r["key"]) for r in store.find(c, "incidents") if r["key"] != id]
            jobs = [dict(r["body"], pid=r["patient"]) for p in pids for r in store.worked(c, "follow-line", p) if r["body"]["state"] != "closed"] if k.may("follow-line") else None; k.note(c, "read", "A private case", x["pid"], case=id)
        may = k.may_write("incidents") and not x.get("closed"); url = f"/administration/incidents/{id}"; n = len(S); fit = lambda y: y and y["scope"] == n; looks, tell = x.get("content") or [], x.get("tell") or []; content = looks[-1] if looks else None; live = [t for t in tell if fit(t)]; old = sum(not fit(y) for y in tell + looks); by = lambda y: f"{y['words'].rstrip('.')}. {y['name']}"
        steps = [v.step(day(x["date"]), x["what"], x.get("words") or "Nothing more was written down", "cyan", 64), v.step(day(x["opened"]), "Somebody told us", f"{x['owner']} has it", "cyan", 64)] + [s for _, _, s in sorted([(y["at"], i, v.step(day(y["at"]), f"Who it touches, list {i + 1}", f"{many(len(y['patients']), 'patient')}. {by(y)}", "cyan" if i + 1 == n else "warn", 64)) for i, y in enumerate(S)] + [(y["at"], y["scope"] - .5, v.step(day(y["at"]), "What happened, checked", by(y), "mint" if fit(y) else "warn", 64)) for y in looks]
            + [(y["at"], y["scope"] - .4, v.step(day(y["at"]), f"Who to tell: {words.low(TOLD[y['who']])}", by(y), "mint" if fit(y) else "warn", 64)) for y in tell] + [(y["at"], 99, v.step(day(y["at"]), "A note", y["words"], "cyan", 64)) for y in x.get("notes") or []], key=lambda z: z[:2])]
        state = d.tag("Closed", "mint") if x.get("closed") else d.tag("Being looked into", "warn")
        note_ = d.note("Closed", f"{x.get('did') or 'No decision is on file for this one'}. {day(x['closed'])}.", "mint") if x.get("closed") else d.note("Some of it has to be done again", f"Who it touches changed, so {many(old, 'answer')} from before {"doesn't" if old == 1 else "don't"} count now. Each one is still here, with its name and day.", "warn") if old and not (fit(content) and live) else d.note("Nobody has decided yet", "First say who it touches. Then what happened. Then who has to be told. Each one is a person's own answer.", "cyan") if not (fit(content) and live) else d.note("Every question has an answer", "Close the case once you've decided what changes.", "mint")
        main = d.panel(x["what"], d.stack(d.between(d.sub(f"Incident {x['id']}", f"Private · first known {day(x['opened'])}"), state), d.wrap("", *steps), note_, d.flex(d.btn("Say who it touches" if not S else "Change who it touches", open="scope"), d.btn("Say what happened", open="content", off=None if S else "Say who it touches first"), d.btn("Decide who to tell", open="tell", off=None if S else "Say who it touches first")) if may else ""), f"{x['branch']} branch")
        side = d.panel("Who does what", d.stack(d.field("Who's looking into it", x.get("owner_name") or x["owner"]), d.rows([("Who it touches", many(len(pids), "patient") if S else "Not known yet"), ("What happened, checked", d.tag("Done", "mint") if fit(content) else d.tag("Do it again", "warn") if content else d.tag("Not yet", "warn")), ("Who has to be told", d.tag(many(len(live), "answer"), "mint") if live else d.tag("Not decided", "warn")), ("Legal deadlines", "Ask a lawyer"), ("Next look", day(x.get("next_look")))]),
            d.note("Nothing goes out from here", "Each person who has to be told needs their own decision, and somebody has to do the telling. FAITH holds no rule yet for how long you have.", "warn"), d.btn("Open work for these patients", open="work", off=None if S else "Say who it touches first")))
        dialogs = [d.dialog("history", "Everything that happened to it", d.stack(d.wrap("", *hist), d.txt("Nothing here is ever erased. Only people who can open the case see this."))), d.dialog("others", "Other incidents", d.stack(*[d.row(d.sub(f"{o['id']} / {o['what']}", f"Opened {day(o['opened'])} · {'closed' if o.get('closed') else 'open'}"), d.btn("Open", f"/administration/incidents/{o['id']}")) for o in sorted(others, key=lambda o: (bool(o.get("closed")), o["opened"]))])),
            d.dialog("work", "Open work for these patients", d.stack(*[d.row(d.sub(b["what"], b["pid"]), d.btn("Open", f"/workflows/runs/{b['item']}")) for b in jobs or []] or [d.txt("Your job can't open these jobs." if jobs is None else "Nobody has an open job for them.")], *[d.row(p, d.btn("Chart", f"/patients/{p}")) for p in pids if k.may("patients")])) if S else ""]
        if may:
            dialogs += [d.dialog("scope", "Who does it touch?", d.form(url + "/scope", d.say("patients", "Patient numbers", rows=2, value=" ".join(pids or ([x["pid"]] if x["pid"] else [])), hint="Like MU-0001, with a space between"), d.say("words", "How you know", rows=2, need=True), d.txt("Changing the list means the later answers are asked again. The old ones stay on file.") if S else "", save="Save the list")),
                d.dialog("content", "What happened?", d.form(url + "/content", d.say("words", "What you checked and what it shows", rows=3, need=True), save="Save")) if S else "", d.dialog("tell", "Who has to be told?", d.form(url + "/tell", d.say("who", "Who", options=[("", "Choose")] + list(TOLD.items()), need=True), d.say("words", "Why, and who tells them", rows=3, need=True), d.txt("One answer for each. Saving it tells nobody."), save="Save this decision")) if S else "",
                d.dialog("give", "Who looks into it?", d.form(url + "/who", d.say("to", "Who", options=[("", f"Leave it with {x.get('owner_name') or x['owner']}")] + [(m["id"], f"{m['name']}, {m['role']}") for m in L if m["id"] != x.get("owner_person")]), d.say("next_look", "Next look", "date", x.get("next_look") or "", min=today), d.txt("Don't give it to somebody it's about."), save="Save"))]
        return k.desk("AD11", j(d.cols(1.4, 1, main, side), d.txt("What's on this page stays with the people who can open it. Counts go wider. Names don't.")), ctx=dict(id=id, patientId=x["pid"]) if x["pid"] else dict(id=id), dialogs=[y for y in dialogs if y], actions=[d.btn("Other incidents", open="others"), d.btn("What happened to it", open="history"), d.btn("Close it", f"/operations/cases/{id}") if may else "", d.btn("Give it to somebody", open="give", tone="primary") if may else d.btn("The whole case", f"/operations/cases/{id}")])

    @k.change("/administration/incidents/<id>/scope", writes="incidents")
    def set_scope(id):
        def make(c, x):
            pids = list(dict.fromkeys(re.findall(r"MU-\d+", one("patients", 2000).upper()))); w = one("words"); known = {r["k"] for r in c.execute("select record_key k from record where source = 'patients' and record_key = any(%s)", (pids,)).fetchall()}; bad = [p for p in pids if p not in known]
            return f"FAITH can't find {bad[0]} on file, or your job can't open it." if bad else "Say how you know who it touches." if len(w) < 3 else "That's the same list." if x.get("scopes") and x["scopes"][-1]["patients"] == pids else dict(scopes=(x.get("scopes") or []) + [me(c, patients=pids, words=w)])
        return save("incidents", id, "scope", make, "Saved. The answers after it are asked for this list.")
    @k.change("/administration/incidents/<id>/content", writes="incidents")
    def set_content(id):
        w = one("words", 800); return save("incidents", id, "content", lambda c, x: dict(content=(x.get("content") or []) + [me(c, words=w, scope=len(x["scopes"]))]) if x.get("scopes") and len(w) > 2 else "Say who it touches first, then what you checked.", "Saved with your name.")
    @k.change("/administration/incidents/<id>/tell", writes="incidents")
    def set_tell(id):
        who, w = one("who", 10), one("words", 800); return save("incidents", id, "tell", lambda c, x: dict(tell=(x.get("tell") or []) + [me(c, who=who, words=w, scope=len(x["scopes"]))]) if x.get("scopes") and who in TOLD and len(w) > 2 else "Pick who, and say why.", "Written down. Nobody was told by FAITH.")
    @k.change("/administration/incidents/<id>/who", writes="incidents")
    def set_who(id):
        def make(c, x):
            to, look = one("to", 20), one("next_look", 10); own = give_to(c, x, to) if to else {}
            return "Pick somebody from the list." if own is None else "Pick a day from today on." if look and look != x.get("next_look") and not good_day(c, look) else {**own, **(dict(next_look=look) if look else {})} or "Nothing changed."
        return save("incidents", id, "who", make, "Saved.")

    # ---- AD10, asking for help with FAITH without sending anything about a patient

    BOXES = [("summary", "What's wrong"), ("steps", "What you saw, step by step"), ("callback", "Where to call you back")]
    def private(text):
        """The kinds of thing in some text that could point to a patient. It looks with FAITH's own eyes, and never says which patient."""
        t = text or ""; out = []; low = t.lower()
        if re.search(r"\bMU-?\s?\d{3,}", t, re.I): out.append("a patient number")
        with line.as_line(k.s, g.me["person_id"]) as c: P = c.execute("select body->>'first' f, body->>'last' l, body->>'phone' p, body->>'birth_date' b, body->>'member_number' m, body->>'address' a from record where source = 'patients'").fetchall()
        digits = re.sub(r"\D", " ", t).split(); caps = set(re.findall(r"\b[A-Z][a-z]+(?:[A-Z][a-z]+)?\b", t))
        if any(p["l"] in caps or p["f"] and p["l"] and f"{p['f']} {p['l']}".lower() in low for p in P if p["l"]): out.append("a patient's last name")
        run = re.sub(r"(?<=\d)[\s().-]+(?=\d)", "", t)          # 555-0175, 555 0175 and 5550175 are one number
        if any(p["p"] and re.sub(r"\D", "", p["p"]) in run for p in P): out.append("a patient's phone number")
        if any(p["m"] and p["m"].lower() in low for p in P): out.append("a member number")
        if any(p["a"] and p["a"].split(",")[0].lower() in low for p in P): out.append("a patient's address")
        def said(b): y, m, dd = b.split("-"); return any((digits[i:i + 3] in ([y, m, dd], [m, dd, y], [str(int(m)), str(int(dd)), y], [m, dd, y[2:]], [str(int(m)), str(int(dd)), y[2:]])) for i in range(len(digits))) or f"{date.fromisoformat(b):%B %-d, %Y}".lower() in low
        if len(digits) >= 2 and any(p["b"] and said(p["b"]) for p in P): out.append("a birth date")
        return out
    def packet(key, b): return [("Case", key), ("Build", b["build"]), ("What kind", b["category"]), ("Who's stuck", b["impact"]), ("What's wrong", b["summary"]), ("What you saw", b["steps"]), ("Who handles it", b["owner"]), ("Call back", b["callback"]), ("Things FAITH wrote down that day", f"{b['events']:,}, as a count and nothing more")]
    STAGES = [("sorted", "Sorted"), ("update", "Told you more"), ("fixed", "Fixed"), ("checked", "Checked here")]

    @k.screen("AD10", needs=["support-case"], path="/admin/support/<case_>", find=lambda c, ctx: dict(case_=(lambda r: r["k"] if r else "new")(c.execute("select record_key k from record where source = 'support-case' order by (body->>'ended') is null desc, record_key desc limit 1").fetchone())))
    def support(case_):
        k.fresh(); may = k.may_write("support-case")
        with k.seen() as c: b = store.get(c, "support-case", case_) if case_ != "new" else {}; every = [dict(r["body"], key=r["key"]) for r in store.find(c, "support-case")]; hist = store.history(c, "support-case", case_) if b else []; stuck = c.execute("select count(*) n from worked_out where source = 'not-worked-out'").fetchone()["n"]; k.note(c, "read", "Asking for help with FAITH", support=case_)
        if b is None: return k.refuse("A support case", None, 404)
        reads = k.may("patients"); sent, hold = b.get("sent"), (b.get("private") or {}) if reads else {}; mine = bool({b.get("by"), b.get("typed_by")} & {g.me["person_id"], g.me["signed_in"]}); url = f"/admin/support/{case_}"; edit = may and not sent
        def box(n, label, rows=0): return d.wrap("sp-flag" if hold.get(n) else "", d.say(n, label, value=b.get(n) or "", rows=rows, need=True) if edit else d.field(label, b.get(n) or ""), d.note(f"Take out {' and '.join(hold[n])}", "It can't go until this is gone. What you typed is still here.", "red") if hold.get(n) else "")
        def pick(n, label, opts): return d.say(n, label, options=[("", "Choose")] + opts, value=b.get(n) or "", need=True) if edit else d.field(label, b.get(n) or "")
        inside = [d.grid(2, pick("category", "What kind", CATEGORY), pick("impact", "Who's stuck", IMPACT)), box("summary", "What's wrong", 2), box("steps", "What you saw, step by step", 3), d.grid(2, pick("owner", "Who should handle it", ["Whoever runs FAITH", "The chart company", "The phone company"]), box("callback", "Where to call you back"))]
        left = d.panel("Tell us what's wrong", d.form(url, *inside, save="Save the draft", tone="") if edit else d.stack(*inside), d.tag("Sent to a stand-in", "mint") if sent else d.tag("Held", "red") if hold else d.tag("Draft", "mute") if reads or not b else d.tag("Somebody reads it next", "warn"))
        did = {s["stage"]: s for s in b.get("stages") or []}; ahead = next((s for s, _ in STAGES if s not in did), None) if sent else None
        plan = d.panel("What happens next", chain([(t, stamp(did[s]["at"]) if s in did else "Next" if s == ahead else "Not yet", "mint" if s in did else "warn" if s == ahead else "muted") for s, t in STAGES]), d.btn("Write the next step", open="stage") if ahead and may else "")
        what = d.panel("What goes with it", d.rows([(t, d.tag("Goes", "mint") if y else d.tag("Never", "mute")) for t, y in (("Which build of FAITH", 1), ("The case number", 1), ("How many things FAITH wrote down that day", 1), ("Anything from a chart", 0), ("Passwords", 0), ("Pictures of the screen", 0))]))
        reach = d.panel("Who can get in", d.stack(d.note("Nobody, by default", "A case lets nobody into a chart. If somebody ever needs to look, that's a separate yes, for a set time, and it's written down.", "warn"), d.btn("See exactly what goes", open="see", off=None if b else "Save a draft first")))
        why = "Save a draft first" if not b else "It already went" if sent else "Take out what points to a patient first" if hold else None
        dialogs = [d.dialog("known", "What we know about", d.stack(d.row(d.sub("Charts FAITH couldn't work out", "Counted now"), d.tag(stuck, "red" if stuck else "mint")), *[d.row(d.sub(f"{x['key']} · {x['category']}", x["impact"]), d.btn("Open", f"/admin/support/{x['key']}")) for x in sorted(every, key=lambda x: x["key"], reverse=True) if not x.get("ended")], d.txt("Those are the cases that are still open." if any(not x.get("ended") for x in every) else "No case is open."), d.btn("How often flags are right", k.url("AS02") or "/assurance/runs/none") if k.may_open("AS02") and k.url("AS02") else "")),
            d.dialog("past", "What happened to it", d.stack(*[d.sub(stamp(h["known_at"]), ", ".join(x for x in ("Sent to the stand-in" if h["body"].get("sent") else "", STAGE_SAID(h["body"]), "Saved" if "summary" in h["body"] else "") if x) or "Changed") for h in hist] or [d.txt("Nothing yet. Save a draft first.")], *[d.row(d.sub(x["key"], f"{x['category']} · {'over' if x.get('ended') else 'sent' if x.get('sent') else 'draft'}"), d.btn("Open", f"/admin/support/{x['key']}")) for x in sorted(every, key=lambda x: x["key"], reverse=True) if x["key"] != case_]))]
        if b: dialogs.append(d.dialog("see", "Exactly what goes", d.stack(d.rows(packet(case_, b)), d.note("It can't go yet", "Something in it points to a patient. " + " ".join(f"{dict(BOXES)[n]}: {' and '.join(x)}." for n, x in hold.items()), "red") if hold else d.note("It went", f"{sent['name']} sent it, {stamp(sent['at'])}. The stand-in's receipt is {sent['receipt']}.", "mint") if sent else d.note("Somebody else sends it", "You wrote it, so another person reads it first and sends it.", "warn") if mine else d.note("Somebody whose job opens patients sends it", "They read it first, for anything that points to a patient. Your job can't see who's a patient here, so FAITH can't tell you.", "warn") if not reads else d.note("Review all entries", f"{b['name']} wrote it. Sending is yours to decide. It goes to a stand-in, because no real support desk is connected.", "cyan"), d.do("Send it", url + "/send", "primary", ask="Send exactly this to the stand-in?") if may and reads and not sent and not hold and not mine else "")))
        if ahead and may: dialogs.append(d.dialog("stage", dict(STAGES)[ahead], d.form(url + "/stage", d.say("words", "What happened", rows=2, need=True, hint="Nothing about a patient"), save="Save this step", stage=ahead)))
        return k.desk("AD10", d.cols(1.48, 1, j(left, plan), j(what, reach)), ctx=dict(case_=case_), dialogs=dialogs, actions=[d.btn("What we know about", open="known"), d.btn("History", open="past"), d.btn("Start a new one", "/admin/support/new") if b and may else "", d.btn("See what goes", open="see", tone="primary", off=None if b else "Save a draft first")])
    def STAGE_SAID(b): s = (b.get("stages") or [None])[-1]; return s and dict(STAGES)[s["stage"]]

    @k.change("/admin/support/<case_>", writes="support-case")
    def save_support(case_):
        new = dict(category=one("category", 60), impact=one("impact", 60), owner=one("owner", 60), **{n: one(n, 1200) for n, _ in BOXES})
        if new["category"] not in CATEGORY or new["impact"] not in IMPACT or new["owner"] not in ("Whoever runs FAITH", "The chart company", "The phone company") or any(len(new[n]) < 3 for n, _ in BOXES): return k.back("Fill in every box first.", again=True)
        new["private"] = {n: x for n, _ in BOXES if (x := private(new[n]))}
        with k.seen() as c:
            line.lock(c, "support"); b = store.get(c, "support-case", case_) if case_ != "new" else None
            if case_ != "new" and not b: return k.refuse("A support case", None, 404)
            if b and b.get("sent"): return k.back("It already went. Start a new one.")
            key = case_ if b else f"SUP-{c.execute('select count(*) n from record where source = %s', ('support-case',)).fetchone()['n'] + 1:03d}"; events = c.execute("select count(*) n from log where clock_at::date = %s::date", (k.now(c).date(),)).fetchone()["n"]
            store.put(c, "support-case", key, dict(new, **me(c), build=build(), events=events, sent=None, stages=[], ended=None), why="Wrote a support case"); k.note(c, "changed", "Wrote a support case", support=key)
        return k.back("Saved. Somebody whose job opens patients reads it and sends it." if not k.may("patients") else "Saved, and held. Something in it points to a patient, and it's marked." if new["private"] else "Saved. Somebody else reads it and sends it.", to=f"/admin/support/{key}")          # held or not is itself an answer about who's a patient

    @k.change("/admin/support/<case_>/send", writes="support-case")
    def send_support(case_):
        with k.seen() as c: b = store.get(c, "support-case", case_)
        if not b: return k.refuse("A support case", None, 404)
        if b.get("sent"): return k.back("It already went.")
        if not k.may("patients"): return k.back("Somebody whose job opens patients reads it and sends it.")
        if {b["by"], b.get("typed_by")} & {g.me["person_id"], g.me["signed_in"]}: return k.back("You wrote it, so somebody else reads it and sends it.")
        found = {n: x for n, _ in BOXES if (x := private(b[n]))}          # patients may have been added since it was written
        with k.seen() as c:
            line.lock(c, "support")
            if found: store.put(c, "support-case", case_, dict(private=found), why="Held a support case"); return k.back("It's held. Something in it points to a patient, and it's marked.")
            r = c.execute("select * from outside_once(%s, %s, %s)", (DESK, case_, Jsonb(dict(receipt=f"S-{case_}", packet=dict(packet(case_, b)))))).fetchone(); store.put(c, "support-case", case_, dict(sent=me(c, receipt=r["got"]["receipt"], to=DESK)), why="Sent a support case to the stand-in"); k.note(c, "changed", "Sent a support case to the stand-in", support=case_)
        return k.back("It went to the stand-in. No real company got it.")

    @k.change("/admin/support/<case_>/stage", writes="support-case")
    def stage_support(case_):
        s, w = one("stage", 10), one("words"); bad = private(w) if k.may("patients") else []          # their words stay in FAITH, and saying what matched would tell them who's a patient
        with k.seen() as c:
            line.lock(c, "support"); b = store.get(c, "support-case", case_)
            if not b: return k.refuse("A support case", None, 404)
            ahead = next((x for x, _ in STAGES if x not in {y["stage"] for y in b.get("stages") or []}), None)
            if not b.get("sent") or s != ahead: return k.back("That step isn't next.")
            if len(w) < 3 or bad: return k.back(f"Take out {' and '.join(bad)}." if bad else "Say what happened.", again=True)
            store.put(c, "support-case", case_, dict(stages=(b.get("stages") or []) + [me(c, stage=s, words=w)], **(dict(ended=line.iso(k.now(c))) if s == "checked" else {})), why="The next step of a support case"); k.note(c, "changed", "The next step of a support case", support=case_, stage=s)
        return k.back("Saved." if s != "checked" else "Saved. The case is over.")
