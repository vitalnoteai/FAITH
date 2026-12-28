"""Everything Cody, or an administrator he lets test, adds without code (HH-728). ADD is where it goes in, BAT is every batch and how one comes back out, and EXP is what he says FAITH should catch.

adding.py reads and checks every line and saves it. This only draws the pages. A packet by fax goes in at the referral desk, and a new version of a rule goes in the rule library, so both are links here."""
from urllib.parse import quote
from collections import Counter
import psycopg
from flask import g, make_response, request
from psycopg.types.json import Jsonb
from .. import adding as a, steps, store, words, navigation
from ..rules import library
from ..ui import desk as d
from ..ui.html import el, j
from .needs import many, stamp
from .workflows import questions

ADDS = {"Founder", "Administrator"}
WHAT = {**{k: s.name for k, s in a.SHEETS.items()}, "visit-type": "A visit type", "payer-rule": "A plan's rules", "rule": "A version of a rule", "intake-step": "A step in intake", "packet": "A referral packet"}
LIBRARY = ("visit-type", "payer-rule", "rule", "intake-step")
SHOW = 50

STAY = {"visit": lambda n: many(n, "visit"), "offer": lambda n: many(n, "offer of a visit", "offers of visits"), "job": lambda n: many(n, "open job"), "night": lambda n: many(n, "night on call", "nights on call"), "emergency": lambda n: many(n, "emergency", "emergencies"), "private case": lambda n: many(n, "case")}          # what somebody a batch brought in may still have when it comes out

def routes(app, k):
    page = lambda sid, title, purpose, rule, only=ADDS: (k.live.add(sid, path="", needs=[], only=only, find=None), k.live.made[sid].update(title=title, area="Administration", edition="desktop", role="Founder or administrator", purpose=purpose, rule=rule))
    page("ADD", "Add to the agency", "Type one in or send a file, and add a visit type or a plan's rules, with no code.", "Every line is checked before anything is saved. One bad line and nothing goes in.")
    page("BAT", "Batches", "Everything that was added, who added it and when, and one button that takes a batch back out.", "Taking a batch out sets it aside. Nothing is deleted.")
    page("EXP", "What FAITH should catch", "Write down what FAITH should catch for a patient you made, and see if it does.", "FAITH's own engine can't read this. It's scored by itself, apart from the patients the agency came with.", {"Founder"})
    may = lambda kind: all(k.may_write(w) for w in a.SHEETS[kind].writes)
    def told(e): return e.diag.message_primary.rstrip(".") + "."
    def nav(here): return d.flex(*[d.btn(t, u, "primary" if s == here else "") for s, t in (("ADD", "Add practice data"), ("BAT", "Past imports"), ("EXP", "Expected results")) if (u := k.url(s)) and s != here])

    # ---- Where it goes in

    @k.screen("ADD", path="/practice/add")
    def add():
        with k.seen() as c:
            k.note(c, "read", "Adding to the agency"); n = c.execute("select count(*) n from record where source = 'patients'").fetchone()["n"]; first = c.execute("select count(distinct patient_id) n from part join batch b using (batch_id) where source = 'patients' and " + a.CAME).fetchone()["n"]; b = c.execute("select count(*) filter (where out_at is null and went is null) inn, count(*) filter (where out_at is not null or went is not null) gone from addition left join went_with() using (batch_id)").fetchone()
        rows = [d.R(d.sub(s.name, s.under), d.flex(d.btn("Enter manually", f"/practice/add/{kind}"), d.btn("Upload CSV", f"/practice/add/{kind}#file"), d.link("Download template", f"/practice/add/{kind}/template.csv", cls="cyan small"))) for kind, s in a.SHEETS.items() if may(kind)]
        rules = d.panel("Agency rules", d.stack(d.row(d.sub("A new kind of visit", "Who makes it, when it's due and what gets charted"), d.btn("Add one", "/practice/add/visit-type")), d.row(d.sub("A plan's rules", "When it wants an approval, and how long an appeal has"), d.btn("Add them", "/practice/add/payer-rule")), d.row(d.sub("A step in intake", "Who does it, how long they have and what it holds"), d.btn("Add one", "/practice/add/intake-step") if g.me["role"] == "Founder" else d.btn("Draft one", k.url("WF01")) if k.url("WF01") else ""), d.row(d.sub("A new version of a rule that's here", "It starts on its day and the old one ends the day before"), d.btn("Rule library", k.url("AD07")))))
        packet = navigation.destination(k, "packet")
        fax = d.panel("Referral packet", d.stack(d.txt("Upload a fictional referral PDF to create or update a referral."),
                      d.btn("Upload a referral PDF", packet))) if packet else ""
        whole = d.panel("A whole agency", d.stack(d.row(d.sub("Bring one in", "Everything from another system's export"), d.btn("Open", "/admin/migrations")), d.row(d.sub("Take one out", "Everything in plain files, for an agency that's leaving"), d.btn("Open", "/practice/leaving"))))
        return k.desk("ADD", d.wrap("fh-pile", d.stats(("Patients here", f"{n:,}", f"{first:,} came with the agency", "cyan"), ("Added since", f"{n - first:,}", "Patients somebody added", "mint"), ("Batches in", b["inn"], "Each one can come back out", "cyan"), ("Taken out", b["gone"], "Set aside, never deleted", "")),
            d.cols(1.6, 1, d.flush("Select the type of record", d.table(["What", ""], rows, stacks=True)), d.wrap("fh-pile", rules, fax, whole))), actions=[nav("ADD")])

    def answers(kind, c, typed):
        """One question for each column of the sheet."""
        out = []; x = a.Here(c)
        for name, label, how, need, eg in a.SHEETS[kind].fields:
            if kind in ("patients", "referrals"):
                label = {"payer": "Insurance plan", "branch": "Branch if unknown from address",
                         "lives": "Living arrangements", "helper": "Caregiver", "office": "Referring office",
                         "reason": "Reason for referral", "received_at": "Referral received",
                         "ordered_start": "Ordered start date", "home_on": "Date patient returned home",
                         "ordering_doctor": "Ordering physician", "following_doctor": "Follow-up physician"}.get(name, label)
                if name != "made_up": label += " *" if need else ""
            v = typed.get(name, ""); opts = getattr(how, "options", None); src = getattr(how, "source", None); more = dict(need=need, value=v)
            if name == "made_up": out.append(d.say(name, "This is made up. It isn't about a real person", "checkbox", v, need=True)); continue
            if how is a.disciplines and kind in ("patients", "referrals"):
                q = el("fieldset", el("legend", "Requested services *"), d.txt("Select all that apply."),
                       *[el("label", el("input", type="checkbox", name="disciplines", value=code, checked=code in v.split()),
                           el("span", service), cls="tick") for code, service in words.DISCIPLINE.items()], cls="practice-services")
            elif how is a.kind_of_visit: l = {i.item_id: i.name for i in x.lib.items if i.kind == "visit type"}; q = d.say(name, label, options=[("", "Choose one"), *sorted(l.items(), key=lambda y: y[1])], **more)
            elif opts: q = d.say(name, label, options=[("", "Choose one" if need else "Not specified"), *opts], **more)
            elif src and src not in ("patients", "staff", "practitioners"): q = d.say(name, label, options=[("", "Choose one" if need else "Not specified"), *sorted(x.known(src).items(), key=lambda y: y[1])], **more)
            elif src: q = d.say(name, label, hint=f"A number like {({'patients': 'MU-0001', 'staff': 'EMP-001', 'practitioners': 'DOC-001'})[src]}, or a name" if src != "patients" else "Like MU-0001", **more)
            elif how is a.long: q = d.say(name, label, rows=4, **more)
            else: q = d.say(name, label, "date" if how in (a.day, a.past, a.birth) else "datetime-local" if how is a.moment else "time" if how is a.clock else "text", hint={a.disciplines: "SN, PT, OT, ST, AIDE or MSW, with a space between", a.often: "Like SN 2 a week for 4 weeks; PT 1 a week for 3 weeks", a.who_goes: "A staff number like EMP-001, or a name"}.get(how), **more)
            out.append(q)
        return out

    def form(kind, typed=None, bad=(), of=0, file=None, code=200):
        """One kind of thing: the form for one, the file for many, and what's wrong when something is."""
        s = a.SHEETS[kind]; label = {f[0]: f[1] for f in s.fields}
        with k.seen() as c: asks = answers(kind, c, typed or {})
        lines = len({b[0] for b in bad}); one = file is None
        wrong = d.flush("Nothing was saved", j(d.wrap("pad", d.txt("Fix what's below and save it again." if one else f"{file} has {many(of, 'line')} and {lines} {'has' if lines == 1 else 'have'} something wrong, so none of them went in. Fix {'it' if lines == 1 else 'them'} and send the whole file again.")), d.table(["Line", "Column", "What's wrong"] if not one else ["Question", "What's wrong"], [([n] if not one else []) + [(label.get(col) or "The whole line") if one else col or "The whole line", why + "."] for n, col, why in bad[:200]]), d.wrap("pad", d.txt(f"{len(bad) - 200} more like these.")) if len(bad) > 200 else ""), d.tag("Not saved", "red"), id="wrong", role="alert") if bad else ""
        if kind in ("patients", "referrals"):
            first = next(i for i, field in enumerate(s.fields) if field[0] == "office")
            inputs = [d.txt("Use fictional records only. Fields marked * are required."),
                      el("h3", "Patient details" if kind == "patients" else "Patient ID"), d.wrap("pair", *asks[:first]),
                      el("h3", "Referral details"), d.wrap("pair", *asks[first:-1]), asks[-1]]
        else: inputs = [d.wrap("pair", *asks[:-1]), asks[-1]]
        type_ = d.panel("Enter one record", d.form(f"/practice/add/{kind}", *inputs, save=f"Add this {s.one}"))
        up = d.panel("Upload a CSV file", el("form", d.csrf(), d.stack(el("label", d.icon("file", 30), el("b", "Choose a CSV file"), el("span", f"Up to {a.MOST} lines. Excel and Google Sheets both save one.", cls="muted small"), el("input", type="file", name="file", accept=".csv,text/csv", required=True, aria_label=f"The file of {s.name.lower()}, as a CSV"), cls="dropzone"),
            d.flex(el("button", "Validate and import", cls="btn primary"), d.btn("Get the template", f"/practice/add/{kind}/template.csv")), d.txt("FAITH checks every line first. If one is wrong, nothing goes in, and you'll see which line and why.")), method="post", action=f"/practice/add/{kind}/file", enctype="multipart/form-data"), id="file")
        cols = d.flush("CSV column guide", d.table(["Column", "What goes in it", ""], [[el("code", n), d.sub(l, "One of: " + ", ".join(o) if (o := getattr(h, "options", None)) else f"Like {e}" if e and n != "made_up" else "yes, on every line" if n == "made_up" else "Leave it empty if nobody knows"), d.tag("Needed", "cyan") if q else d.tag("If known")] for n, l, h, q, e in s.fields]))
        return k.desk("ADD", j(wrong, d.cols(1.35, 1, type_, d.wrap("fh-pile", up, cols))), title="Add a practice patient" if kind == "patients" else f"Add {s.name.lower()}", actions=[d.btn("All record types", "/practice/add"), d.btn("Upload CSV", "#file")], code=code)

    def kinds(kind): return kind in a.SHEETS and may(kind)
    @app.get("/practice/add/<kind>")
    def add_kind(kind):
        g.sid = "ADD"
        if not k.may_open("ADD"): return k.refuse("Adding to the agency")
        if kind == "visit-type": return new_type()
        if kind == "payer-rule": return new_rules()
        if kind == "intake-step": return new_step() if g.me["role"] == "Founder" else k.refuse("Putting a step straight in")
        return form(kind) if kinds(kind) else k.refuse("Something to add", code=404)
    @app.get("/practice/add/<kind>/template.csv")
    def template(kind):
        if not k.may_open("ADD") or not kinds(kind): return k.refuse("A template", code=403 if not k.may_open("ADD") else 404)
        with k.seen() as c: k.note(c, "read", f"The template for {a.SHEETS[kind].name.lower()}")
        r = make_response(a.template(kind)); r.headers.update({"Content-Type": "text/csv; charset=utf-8", "Content-Disposition": f'attachment; filename="{kind}-template.csv"', "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}); return r

    def go_in(kind, lines, file=None):
        """Checks every line, and saves them all or none. Gives back (batch, wrong lines)."""
        k.fresh(whole=True)
        with k.seen() as c:
            c.execute("select pg_advisory_xact_lock(695)"); before = a.standing(c); good, bad, x = a.check(c, kind, lines)          # one at a time, so two files never get the same number
            if bad: k.note(c, "refused", f"{a.SHEETS[kind].name} that didn't check out", lines=len(lines), wrong=len({b[0] for b in bad})); return None, bad
            b = a.save(c, g.me["person_id"], g.me["signed_in"], kind, good, x, "file" if file else "typed", file, before); k.note(c, "changed", f"Added {a.SHEETS[kind].name.lower()}", batch=b, lines=len(good)); return b, bad
    @k.change("/practice/add/<kind>", only=ADDS)
    def add_one(kind):
        if not kinds(kind): return k.refuse("Something to add", code=404)
        typed = request.form.to_dict()
        if kind in ("patients", "referrals"):
            typed["disciplines"] = " ".join(request.form.getlist("disciplines"))
        b, bad = go_in(kind, [(1, typed, None)])
        return form(kind, typed, bad, code=400) if bad else k.back(f"{a.SHEETS[kind].one.capitalize()} saved in batch {b}.", to=f"/practice/batches/{b}")
    @k.change("/practice/add/<kind>/file", only=ADDS)
    def add_file(kind):
        if not kinds(kind): return k.refuse("Something to add", code=404)
        f = request.files.get("file"); name = " ".join((f.filename if f else "").split())[:80] or "That file"
        try: lines = a.sheet(f.read() if f else b"", kind)
        except a.Bad as e: return form(kind, bad=[("", "", str(e))], file=name, code=400)
        b, bad = go_in(kind, lines, name); return form(kind, bad=bad, of=len(lines), file=name, code=400) if bad else k.back(f"All {len(lines)} lines are in. This is batch {b}, and it can come back out from here.", to=f"/practice/batches/{b}")

    # ---- A kind of visit and a plan's rules

    def ticks(name, label, options, on): return el("fieldset", el("legend", label), d.wrap("ad-ticks", *[el("label", el("input", type="checkbox", name=name, value=v, checked=v in on), el("span", t), cls="tick") for v, t in options]), cls="ad-set")
    def new_type(f=None, wrong=None):
        with k.seen() as c: x = a.Here(c); secs = [(s.item_id, s.name) for s in x.lib.all("chart section", x.today)]
        v = lambda n, e="": f.get(n, e) if f else e; on = lambda n, e: f.getlist(n) if f else e
        body = d.panel("A new kind of visit", d.stack(d.note(wrong + ".", "Nothing was saved.", "red") if wrong else "", d.form("/practice/add/visit-type/save", d.wrap("pair", d.say("name", "What it's called", value=v("name"), need=True, placeholder="Tele-check visit"), d.say("starts", "First day it counts", "date", v("starts", x.today), need=True)), d.say("says", "What it's for, in plain words", rows=2, value=v("says"), need=True),
            ticks("who", "Who may make it", [(r, r if r != "AIDE" else "Aide") for r in a.ROLE], on("who", [])), d.wrap("pair", d.say("sets_off", "What sets it off", value=v("sets_off"), need=True, placeholder="An order that asks for it"), d.say("window_words", "When it's due", value=v("window_words"), need=True, placeholder="As ordered")), d.say("must_have", "What the note has to have", rows=2, value=v("must_have"), need=True),
            ticks("sections", "What gets charted", secs, on("sections", a.SECTIONS)), d.wrap("pair", d.say("changes", "What it changes", value=v("changes")), d.say("if_late", "If it's late or missing", value=v("if_late"))), d.say("source", "Where it comes from", value=v("source"), need=True, hint="A policy, a contract or a rule, and its date"), save="Add this kind of visit")))
        side = d.panel("What it does and doesn't do", d.stack(d.rows([("On the schedule", "Pick it when you add a visit"), ("On the phone", "It asks for the sections you tick"), ("Who may make it", "FAITH turns down anybody else"), ("Dates", "It doesn't start a clock. Limits are in the rule library")]), d.txt("A clinician's approval is still missing, so the library shows it as not approved.")))
        return k.desk("ADD", d.cols(1.6, 1, body, side), title="Add a kind of visit", actions=[d.btn("All record types", "/practice/add"), d.btn("Upload CSV", "#file")], code=400 if wrong else 200)
    def new_rules(f=None, wrong=None):
        with k.seen() as c: x = a.Here(c); has = {i.item_id for i in x.lib.items if i.kind == "payer rule"}; free = [(p, n) for p, n in x.known("payers").items() if p not in has]
        v = lambda n, e="": f.get(n, e) if f else e
        body = d.panel("A plan's rules", d.stack(d.note(wrong + ".", "Nothing was saved.", "red") if wrong else "", d.form("/practice/add/payer-rule/save", d.wrap("pair", d.say("payer", "Which plan", options=[("new", "A plan that isn't here yet"), *free], value=v("payer", "new"), need=True), d.say("starts", "First day they count", "date", v("starts", x.today), need=True), d.say("name", "Its name, if it's new", value=v("name")), d.say("kind", "What kind, if it's new", options=["Medicare Advantage", "Medicare", "Medicaid", "Commercial"], value=v("kind"))),
            d.wrap("pair", d.say("approval_when", "When it wants an approval", options=a.WHEN, value=v("approval_when"), need=True), d.say("approval_days", "How many days, when it's about days", value=v("approval_days"), inputmode="numeric"), d.say("first_block", "Visits the first approval covers", value=v("first_block"), inputmode="numeric"), d.say("ask_again_when_left", "Ask again when this many are left", value=v("ask_again_when_left"), inputmode="numeric"), d.say("decision_days", "Days the plan has to decide", value=v("decision_days"), inputmode="numeric"), d.say("appeal_days", "Days to appeal a denial", value=v("appeal_days"), need=True, inputmode="numeric"), d.say("network", "Network", options=["In network", "Any", "Out of network"], value=v("network"))),
            d.say("source", "Where it comes from", value=v("source"), need=True, hint="The contract or the plan's provider manual, and its date"), d.say("words", "The exact words", rows=2, value=v("words")), save="Add these rules")))
        with k.seen() as c: old = [(i.name, i.item_id) for i in library.read(c).all("payer rule", x.today)]
        side = d.flush("Plans that have rules", d.table(["Plan", ""], [[n, d.btn("Add a version", f"/admin/obligations/payer-rule.{p}")] for n, p in old]))
        return k.desk("ADD", d.cols(1.6, 1, body, side), title="Add a plan's rules", actions=[d.btn("All record types", "/practice/add"), d.btn("Upload CSV", "#file")], code=400 if wrong else 200)

    # A step in intake, put straight in by the founder. Everybody else drafts one in Workflows and a second person says yes
    def new_step(f=None, wrong=None, went=()):
        with k.seen() as c: x = a.Here(c); here = steps.in_force(x.lib, x.now); br = sorted(x.known("branches"))
        s = {n: v for n in steps.FIELDS if (v := (f or {}).get(n))}
        bad = d.note(wrong + ".", "Nothing was saved.", "red") if wrong else ""; ran = d.flush("What the made-up cases said", d.table(["Case", "What happened", "What should have"], [[r["name"], y["did"], y["want"]] for r in went if r["result"] != "passed" for y in r["trace"] if y["ok"] is not True][:8], stacks=True), d.tag("Not saved", "red")) if went else ""
        body = d.panel("A step in intake", d.stack(bad, d.form("/practice/add/intake-step/save", *questions(s, br), d.say("words", "The exact words, if it's from a policy", rows=2, value=s.get("words", ""), maxlength=600), d.say("starts", "First day it counts", "date", (f or {}).get("starts", x.today), need=True, min=x.today), save="Add this step")))
        side = d.panel("What happens to it", d.stack(d.rows([("On a referral", "It shows with the ten checks, with a person and a time"), ("Who can do it", "The two jobs you pick"), ("What it holds", "Only what you say. It never holds a yes or a first visit"), ("Referrals already here", "They stay as they are"), ("Before it's saved", f"FAITH runs it against {len(steps.cases()[0]['cases'])} made-up cases")]), d.btn("See the whole workflow", k.url("WF03", id=steps.OPEN_TO)) if k.url("WF03", id=steps.OPEN_TO) else ""))
        have = d.flush("Steps you have now", d.table(["Step", "Who has it"], [[d.sub(r.name, f"Version {r.version}, from {words.short_day(r.starts_on)}"), r.data["owner"]] for r in here], empty="None yet."))
        return k.desk("ADD", d.cols(1.6, 1, j(ran, body), d.wrap("fh-pile", side, have)), title="Add a step in intake", actions=[d.btn("All record types", "/practice/add"), d.btn("Upload CSV", "#file")], code=400 if wrong else 200)
    @k.change("/practice/add/intake-step/save", only={"Founder"})
    def add_own_step():
        f = request.form
        try:
            with k.seen() as c:
                x = a.Here(c); last = steps.latest(x.lib); day = a.first_day(f); s = steps.clean(f, {}, [r.name for r in last.values() if not r.data.get("out")] + [t["name"] for t in steps.of_faith(steps.OPEN_TO, x.lib, x.today)], sorted(x.known("branches")))
                if gaps := steps.lacks(s): raise a.Bad(gaps[0])
                n = 2; base = s["step"]
                while s["step"] in last or s["step"] in {t["id"] for t in steps.of_faith(steps.OPEN_TO, x.lib, x.today)}: s["step"] = f"{base}-{n}"; n += 1
                s["order"] = 1 + max([r.data.get("order") or 0 for r in last.values()], default=0); live = [r for r in last.values() if not r.data.get("out")]; went = steps.replay([steps.body(r) for r in live] + [s], steps.in_force(x.lib, x.now), x.lib)
            if any(r["result"] != "passed" for r in went): return new_step(f, "It didn't come out right on the made-up cases", went)
            k.fresh(whole=True)
            with k.seen() as c:
                was = a.standing(c); b = c.execute("select add_own_step(%s, %s, %s) b", (Jsonb(s), day, "Put straight in by the founder")).fetchone()["b"]; c.execute("update addition set before = %s where batch_id = %s", (Jsonb(was), b)); library.read(c); k.note(c, "changed", f"A step in intake: {s['name']}", batch=b)
            return k.back("It's in. A referral that comes in from its first day has it.", to=f"/practice/batches/{b}")
        except a.Bad as e: return new_step(f, str(e))
        except psycopg.errors.RaiseException as e: return new_step(f, told(e).rstrip("."))

    def rule_in(kind, name, records, make):
        """One new line in the library, in a batch of its own."""
        k.fresh(whole=True)
        with k.seen() as c:
            b = a.open_batch(c, g.me["person_id"], g.me["signed_in"], name, kind, "typed", 1, records, before=a.standing(c)); make(c, b); library.read(c); k.note(c, "changed", name, batch=b)
        return k.back("It's in the library. Here's what to run again.", to=f"/practice/batches/{b}")
    @k.change("/practice/add/visit-type/save", only=ADDS)
    def add_type():
        f = request.form
        try:
            with k.seen() as c: code, name, says, data, day = a.visit_type(f, a.Here(c))
            return rule_in("visit-type", f"A new kind of visit: {name}", 1, lambda c, b: c.execute("select add_item(%s, 'visit type', %s, %s, %s, %s, %s, %s, null)", (b, code, name, day, says, Jsonb(data), f.get("source", ""))))
        except a.Bad as e: return new_type(f, str(e))
        except psycopg.errors.RaiseException as e: return new_type(f, told(e).rstrip("."))
    @k.change("/practice/add/payer-rule/save", only=ADDS)
    def add_rules():
        f = request.form
        try:
            with k.seen() as c: pid, name, says, data, day = a.payer_rule(f, a.Here(c))
            def make(c, b):
                p = pid or f"PAY-{c.execute('select next_number(%s) n', ('PAY-',)).fetchone()['n']}"
                if not pid: store.put(c, "payers", p, dict(payer_id=p, name=name, kind=data["kind"], network=data["network"], approval=data["approval"], appeal_days=str(data["appeal_days"]), made_up=True), why="A new plan", batch=b)
                c.execute("select add_item(%s, 'payer rule', %s, %s, %s, %s, %s, %s, %s)", (b, p, name, day, says, Jsonb(data), f.get("source", ""), f.get("words", "")))
            return rule_in("payer-rule", f"The rules for {name}", 1 if pid else 2, make)
        except a.Bad as e: return new_rules(f, str(e))
        except psycopg.errors.RaiseException as e: return new_rules(f, told(e).rstrip("."))

    # ---- Every batch, and one taken back out

    LIST = """select b.batch_id id, b.name, b.added_by, b.typed_by, b.added_at, b.records, coalesce(x.kind, 'packet') kind, coalesce(x.how, 'fax') how, x.file_name, x.lines, coalesce(x.clock_at, (select min(known_at) from part where part.batch_id = b.batch_id)) clock_at, x.before, x.checked, x.out_at, x.out_by, x.out_why, x.out_parts, w.went
        from batch b left join addition x using (batch_id) left join went_with() w using (batch_id) where (x.batch_id is not null or b.name = 'A referral packet')"""
    HOW = {"typed": "Typed in", "file": "From a file", "fax": "By fax"}
    @k.screen("BAT", path="/practice/batches")
    def batches():
        with k.seen() as c: l = c.execute(LIST + " order by b.batch_id desc limit 300").fetchall(); N = k.names(c); k.note(c, "read", "Batches")
        inn = [r for r in l if not r["out_at"] and not r["went"]]
        return k.desk("BAT", d.flush("Everything that was added", d.table(["Batch", "What went in", "Who and when", "How", "Where it stands", ""], [[r["id"], d.sub(r["name"], many(r["records"], "record")), d.sub(N.get(r["typed_by"] or r["added_by"], "FAITH"), stamp(r["clock_at"])), d.sub(HOW[r["how"]], r["file_name"] or "") if r["file_name"] else HOW[r["how"]], d.sub(d.tag("Taken out", "mute"), stamp(r["out_at"])) if r["out_at"] else d.sub(d.tag("Taken out", "mute"), f"With batch {r['went']}") if r["went"] else d.tag("In", "mint"), d.btn("Open", f"/practice/batches/{r['id']}")] for r in l],
            empty="Nobody has added anything yet. The patients that came with the agency aren't on this list, and they can't be taken out.", stacks=True), d.tag(f"{len(inn)} in", "cyan")), actions=[nav("BAT")])

    def link(r, br):
        """Where one record opens, when this person has a page for it."""
        s, key, pid = r["source"], r["key"], r["patient"]
        u = k.url("RF01", referralId=key) if s == "referrals" else f"/operations/schedule?day={br.get('date')}" if s == "visits" and k.may_open("OP05") else f"/patients/{pid}" if pid else None; return u
    def said(r, N):
        b = r["body"]; s = r["source"]
        return {"patients": lambda: (f"{b['first']} {b['last']}", f"{r['key']}, {b['branch']}"), "referrals": lambda: (f"Referral for {N.get(r['patient'], r['patient'])}", b.get("reason") or ""), "visits": lambda: (words.VISIT.get(b.get("visit_type"), "Visit"), f"{r['patient']}, {words.nice_day(b.get('date', ''))}, {b.get('status')}"), "staff": lambda: (f"{b['first']} {b['last']}", f"{b['role']}, {b['branch']}")}.get(s, lambda: (b.get("name") or b.get("kind") or r["key"], r["patient"] or r["key"]))()

    @app.get("/practice/batches/<int:id>")
    def batch(id):
        g.sid = "BAT"
        if not k.may_open("BAT"): return k.refuse("A batch")
        with k.seen() as c: b = c.execute(LIST + " and b.batch_id = %s", (id,)).fetchone()
        if not b: return k.refuse("A batch", code=404)
        gone = b["out_at"] or b["went"]; lib = b["kind"] in LIBRARY and b["kind"] != "intake-step"; lib or b["out_at"] or k.fresh()
        with k.seen() as c:
            N = k.names(c); rows = [] if b["out_at"] else c.execute("select r.source, r.record_key key, r.patient_id patient, r.branch, r.body from record r join (select distinct source, record_key from part where batch_id = %s) p using (source, record_key) order by r.source, r.record_key", (id,)).fetchall()
            came = c.execute("select 1 from import_run limit 1").fetchone(); rules = c.execute("select * from library where batch_id = %s", (id,)).fetchall(); goes = c.execute("select * from goes_count(%s)", (id,)).fetchall() if not b["out_at"] else []
            folk = [r for r in rows if r["source"] == "staff"]; stay = [(f"{r['body']['first']} {r['body']['last']}", Counter(x["kind"] for x in c.execute("select kind from still_has(%s)", (r["key"],)).fetchall())) for r in folk]; stay = [(n, x) for n, x in stay if x]
            pids = sorted({r["patient"] for r in rows if r["patient"]}); F = a.flags(c, pids) if pids else {}; heads = {r["patient_id"]: r["n"] for r in c.execute("select patient_id, (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients' and patient_id = any(%s)", (pids,))}
            use = {r["library_id"]: c.execute("select count(*) n from record where source = 'visits' and body->>'visit_type' = %s", (r["item_id"],)).fetchone()["n"] if r["kind"] == "visit type" else c.execute("select count(*) n from worked_out where source = 'referral-step' and body->>'step' = %s and body->>'version' = %s", (r["item_id"], str(r["version"]))).fetchone()["n"] if r["kind"] == "intake step" else c.execute("select count(*) n from record where source = 'patients' and body->>'payer_id' = %s", (r["item_id"],)).fetchone()["n"] for r in rules}; k.note(c, "read", "A batch", batch=id)
        by = {}
        for r in rows: by.setdefault(r["source"], []).append(r)
        took = d.flush("What it took in", j(d.table(["What", ""], [[d.sub(*said(r, heads)), d.btn("Open", u) if (u := link(r, r["body"])) else d.tag(words.source(r["source"])[0])] for r in rows[:SHOW]] + [[d.sub(r["name"], f"{'A kind of visit' if r['kind'] == 'visit type' else 'A plan’s rules' if r['kind'] == 'payer rule' else ('A step in intake, taken out' if r['data'].get('out') else 'A step in intake') if r['kind'] == 'intake step' else 'A rule'}, version {r['version']}, from {words.nice_day(r['starts_on'])}"), d.btn("Open", (k.url("WF03", id=steps.OPEN_TO) or "/workflows") + f"?step={r['item_id']}" if r["kind"] == "intake step" else f"/admin/obligations/{r['item_id'] if r['kind'] == 'limit' else r['kind'].replace(' ', '-') + '.' + r['item_id']}")] for r in rules], empty="It's been taken out, so nothing from it shows anywhere."), d.wrap("pad", d.txt(f"The first {SHOW} of {len(rows)}. All of them are in.")) if len(rows) > SHOW else ""), d.tag(many(len(rows) + len(rules), "record"), "cyan") if not gone else d.tag("Taken out"))
        hit = sorted(((p, f) for f, l in F.items() for p in l))
        touched = d.flush("What it touched", d.table(["Who", "What FAITH says now"], [[d.link(heads.get(p, p), f"/patients/{p}"), a.called(f)] for p, f in hit[:SHOW]] if pids else [[r["name"], f"{many(use[r['library_id']], *{'visit type': ('visit uses', 'visits use'), 'intake step': ('referral has', 'referrals have')}.get(r['kind'], ('patient has', 'patients have')))} it"] for r in rules if r["kind"] in ("visit type", "payer rule", "intake step")], empty=f"{many(len(pids), 'patient')}, and FAITH has nothing against any of them yet." if pids else "No patient. It's there for the next one who needs it."), f"{many(len(pids), 'patient')}" if pids else "") if not gone else ""
        unread = d.panel("What it couldn't read", d.stack(d.txt("Nothing. Every line was read, or none of them would have gone in." if b["how"] != "fax" else "Whatever a page didn't say is on the referral's own checks, with the question to ask."), d.btn("Open the checks", k.url("RF01", referralId=by["referrals"][0]["key"])) if b["how"] == "fax" and by.get("referrals") and k.url("RF01", referralId="x") else ""))
        saw = b["checked"]
        def first():
            """The flags on the first patients, before this went in and at the last look."""
            if not b["before"]: return d.txt("Nobody counted them before this one went in, so there's nothing to compare with.")
            n = sum(x[0] for x in b["before"]["kinds"].values())
            if not saw: last = d.tag("Not looked at since", "warn")
            elif saw.get("diff") is None: last = d.sub(d.tag("Can't tell", "warn"), f"The day moved between the two looks. {stamp(saw['at'])}")
            elif saw["diff"]: last = d.sub(d.tag("Something changed", "red"), "; ".join(f"{a.called(x)}: {y[0]} before, {y[1]} after" for x, y in saw["diff"].items()))
            else: last = d.sub(d.tag("The same", "mint"), f"{n:,} before and {n:,} after. {N.get(saw['by'], 'Somebody')}, {stamp(saw['at'])}")
            return last
        again = d.flush("Earlier checks to run again", j(d.table(["Check", "Last time"], [[d.sub("The flags on the first patients", "FAITH can look at this one by itself"), first()]] + [[d.sub(w["check"], w["covers"]), d.stack(*[d.sub(f"{w['last']['caught']} of {w['last']['planted']} caught, {w['last']['false']} false", f"{'Skilled needs' if w['scored'] == 'skilled needs' else 'Planted mistakes'}, scored {words.nice_day(w['last']['at'])}")] if w["last"] and not came else [], el("code", f"python3 tests/run.py {w['file']}", cls="small"), test_said(w["file"]))] for w in a.run_again(b["kind"])], stacks=True),
            d.wrap("pad", d.stack(d.do("Look at the first patients again", f"/practice/batches/{id}/check", "primary") if not gone and b["before"] else "", d.txt("Somebody with the code runs the others. The score opens an answer key FAITH can't read, so it's never run from a page." if not came else "Somebody with the code runs the others. They run on the practice agency, and no score on it says anything about this one.")))))
        whats = [f"{a.SHEETS[r['source']].name if r['source'] in a.SHEETS else words.source(r['source'])[0]}: {r['n']}" + (f", {r['more']} of them touched since" if r["more"] else "") for r in goes] + [f"{r['name']}: version {r['version']}" for r in rules]
        out = d.panel("Take it back out", d.note(f"Taken out {stamp(b['out_at'])}", f"{N.get(b['out_by'], 'Somebody')} said: {b['out_why']}. {many(b['out_parts'], 'entry', 'entries')} set aside. Nothing was deleted.", "mint") if b["out_at"] else d.stack(d.txt(f"Everything in it was about somebody batch {b['went']} brought in, so it went out with that one. Nothing was deleted."), d.btn(f"Open batch {b['went']}", f"/practice/batches/{b['went']}")) if b["went"] else d.stack(d.txt("Everything below is set aside, along with whatever was added since about a patient it brought in. Nothing is deleted, and the agency reads as if it never came."), d.rows([(x.split(": ")[0], x.split(": ", 1)[1]) for x in whats]), d.btn("Take this batch out", open="out", tone="danger")), id="out-card")
        ask = d.dialog("out", "Take this batch out", d.form(f"/practice/batches/{id}/out", d.txt(f"{b['name']}. {'; '.join(whats)}."), d.note("This stays behind", " ".join(f"{n} still has {' and '.join(STAY[y](m) for y, m in x.items())}." for n, x in stay) + " Give those to somebody else, or they'll have nobody.", "warn") if stay else "", d.say("why", "Why it's coming out", need=True, maxlength=200), save="Take it out", tone="danger")) if not gone else ""
        head = d.stats(("Lines in", b["lines"] or 1, b["file_name"] or HOW[b["how"]], "cyan"), ("Records", b["records"], "Made from those lines", "cyan"), ("Who", N.get(b["typed_by"] or b["added_by"], "FAITH"), stamp(b["clock_at"]), ""), ("Where it stands", "Taken out" if gone else "In", "Set aside" if b["out_at"] else f"With batch {b['went']}" if b["went"] else "FAITH counts it with everything else", "" if gone else "mint"))
        actions = [d.btn("All batches", "/practice/batches")]
        if not gone and len(pids) == 1:
            if k.may_open("CL01"): actions.append(d.btn("Open patient chart", k.url("CL01", patientId=pids[0])))
            referral = next((r["key"] for r in rows if r["source"] == "referrals"), None)
            if referral and k.may_open("OP03"): actions.append(d.btn("Review referral", k.url("OP03", referralId=referral), "primary"))
        return k.desk("BAT", d.wrap("fh-pile", head, d.cols(1.5, 1, d.wrap("fh-pile", took, touched, again), d.wrap("fh-pile", unread, out))), title=f"Batch {id}: {b['name']}", actions=actions, dialogs=[ask] if ask else [])

    def test_said(file):
        r = a.test_results().get(file); return d.sub(f"{r['passed']} passed" + (f", {r['failed']} failed" if r["failed"] else ""), f"Last run {stamp(r['at'])}") if r else d.txt("Nobody has run it on this machine since FAITH started keeping results.")

    @k.change("/practice/batches/<int:id>/check", only=ADDS)
    def look_again(id):
        k.fresh(whole=True)
        with k.seen() as c:
            b = c.execute("select before from addition where batch_id = %s", (id,)).fetchone()
            if not b or not b["before"]: return k.back("There's nothing to compare it with.", to=f"/practice/batches/{id}")
            now = a.standing(c); diff = a.compared(b["before"], now); c.execute("update addition set checked = %s where batch_id = %s", (Jsonb(dict(at=now["at"], by=g.me["signed_in"], diff=diff)), id)); k.note(c, "changed", "Looked at the first patients again", batch=id, same=diff == {})
        return k.back("The day moved, so FAITH can't tell." if diff is None else "Something changed on the first patients. It's listed below." if diff else "Nothing changed on the first patients.", to=f"/practice/batches/{id}")

    @k.change("/practice/batches/<int:id>/out", only=ADDS)
    def take_out(id):
        why = " ".join(request.form.get("why", "").split())[:200]
        try:
            with k.seen() as c: n = c.execute("select take_out(%s, %s) n", (id, why)).fetchone()["n"]; k.note(c, "changed", "Took a batch out", batch=id, entries=n, why=why)
        except psycopg.errors.RaiseException as e: return k.back(told(e) + " Nothing changed.", to=f"/practice/batches/{id}")
        with k.seen() as c: library.read(c)
        return k.back(f"Batch {id} is out. {many(n, 'entry', 'entries')} set aside. FAITH works everybody out again on the next page, which takes about half a minute.", to=f"/practice/batches/{id}")

    # ---- What FAITH should catch

    @k.screen("EXP", path="/practice/expected")
    def expected():
        k.fresh(whole=True)
        with k.seen() as c:
            l = store.find(c, "expected-answer"); live = [r for r in l if not r["body"].get("dropped")]; pids = {r["patient"] for r in live}; said_ = a.flags(c, pids); s = a.score([(r["patient"], r["body"]["kind"], r["body"]["should"]) for r in live], said_); names = a.flag_names()
            mine = {r["p"]: r["n"] for r in c.execute("select r.patient_id p, (r.body->>'first') || ' ' || (r.body->>'last') n from record r where r.source = 'patients' and r.patient_id not in (select p.patient_id from part p join batch b using (batch_id) where p.source = 'patients' and " + a.CAME + ") order by 1 desc")}; now = k.now(c); k.note(c, "read", "What FAITH should catch")
        def got(r):
            b = r["body"]; y = r["patient"] in said_.get(b["kind"], ()); want = b["should"] == "catch"
            return d.tag("Caught" if want and y else "Stayed quiet" if not want and not y else "Missed" if want else "Said it anyway", "mint" if want == y else "red")
        table = d.flush("What you wrote down", d.table(["Patient", "What FAITH should do", "What it did", ""], [[d.link(mine.get(r["patient"], r["patient"]), f"/patients/{r['patient']}"), d.sub(f"{'Catch' if r['body']['should'] == 'catch' else 'Stay quiet about'}: {a.called(r['body']['kind'])}", r["body"].get("words") or ""), got(r), d.do("Drop it", f"/practice/expected/{quote(r['key'])}/drop")] for r in live], empty="Nothing yet. Add a patient first, then say what FAITH should catch.", stacks=True))
        ask = d.panel("Write one down", d.form("/practice/expected", d.say("patient", "Which patient you added", options=[("", "Choose one"), *[(p, f"{n}, {p}") for p, n in mine.items()]], need=True), d.say("kind", "What kind of thing", options=[("", "Choose one"), *sorted(names.items(), key=lambda x: x[1])], need=True), d.say("should", "What FAITH should do", options=[("catch", "Catch it"), ("quiet", "Stay quiet, because it only looks wrong")]), d.say("words", "Why, in your words", rows=2), save="Keep it")) if mine else d.panel("Write one down", d.stack(d.txt("This is for patients you added. Everybody who came with the agency is left out."), d.btn("Add a patient", "/practice/add/patients", "primary")))
        extra = d.flush("What else FAITH said about them", d.table(["Patient", "What it said"], [[d.link(mine.get(p, p), f"/patients/{p}"), a.called(f)] for p, f in s["more"]], empty="Nothing you didn't write down.")) if live else ""
        stats = "" if not live else d.stats(("Caught", s["caught"], f"of {s['caught'] + s['missed']} you said it should", "mint"), ("Missed", s["missed"], "You said catch, and it didn't", "red" if s["missed"] else "mint"), ("Stayed quiet", s["quiet"], f"of {s['quiet'] + s['loud']} that only look wrong", "mint"), ("Said more", len(s["more"]), "Things you didn't write down", "warn" if s["more"] else ""))
        return k.desk("EXP", d.wrap("fh-pile", d.note("Only your patients are counted here", f"FAITH's engine can't read this page, and no score on the agency's own patients includes it. It's true as of {stamp(now)}."), stats, d.cols(1.6, 1, d.wrap("fh-pile", table, extra), ask)), actions=[nav("EXP")])

    @k.change("/practice/expected", only={"Founder"})
    def expect():
        f = request.form; pid, kind = f.get("patient", ""), f.get("kind", "")
        with k.seen() as c:
            ours = c.execute(f"select {a.CAME} came, p.branch from part p join batch b using (batch_id) where p.source = 'patients' and p.record_key = %s order by part_id limit 1", (pid,)).fetchone()
            if not ours or ours["came"]: return k.back("Pick a patient you added. Nobody writes answers for the ones who came with the agency.", again=True)
            if kind not in a.flag_names() or f.get("should") not in ("catch", "quiet"): return k.back("Pick what kind of thing it is.", again=True)
            store.put(c, "expected-answer", f"{pid}:{kind}", dict(patient=pid, kind=kind, should=f["should"], words=" ".join(f.get("words", "").split())[:400] or None, by=g.me["signed_in"], dropped=False), pid, ours["branch"], why="What FAITH should catch"); k.note(c, "changed", "Wrote down what FAITH should catch", pid)
        return k.back("Kept with the patient. FAITH's engine can't read it.", to="/practice/expected")
    @k.change("/practice/expected/<key>/drop", only={"Founder"})
    def drop_expected(key):
        with k.seen() as c:
            b = store.get(c, "expected-answer", key)
            if not b: return k.refuse("Something you wrote down", code=404)
            store.put(c, "expected-answer", key, dict(dropped=True), b["patient"], why="Took back what FAITH should catch"); k.note(c, "changed", "Took back what FAITH should catch", b["patient"])
        return k.back("It isn't counted any more. What you wrote is still in the history.", to="/practice/expected")
