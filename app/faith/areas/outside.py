"""EXM, the outside exam (HH-714). The founder takes in cases other people wrote, has FAITH work them, and then reads both sides of each one.

The work is in app/exam, which isn't part of FAITH: no service here can open a writer's answer until FAITH's own are sealed, and this page only asks for them after that.
A copy of FAITH that ships without app/exam has no exam page."""
import csv, importlib, io, os, re, textwrap
from datetime import date
from urllib.parse import quote
from flask import Response, g, request
from ..ui import desk as d
from ..ui.html import el, j
from .needs import many

HERE = "/assurance/exam"
def exam_():
    try: return importlib.import_module("exam.exam")
    except ModuleNotFoundError: return None

def short(t, n=90): return textwrap.shorten(t, n, placeholder=" \u2026")
def plain(t):
    """Jun 2, 2026, from however the writer typed it."""
    from exam import cases
    try: return date.fromisoformat(cases.days_in(t or "")[0]).strftime("%b %-d, %Y")
    except (IndexError, cases.Wrong): return t or ""
def results():
    """Every finished exam, oldest first. Counts only. None when results.csv can't be read, and this page says why."""
    x = exam_()
    try: return x.on_file(state=x.FINISHED) if x else []
    except x.Wrong: return None

def routes(app, k):
    X = exam_()
    if not X: return
    from exam import cases
    k.live.add("EXM", path="", needs=[], only={"Founder"}, find=None); k.live.made["EXM"].update(title="The outside exam", area="Assurance", edition="desktop", role="Founder", purpose="Take in cases from people who didn't build FAITH, have FAITH work them, and count what it caught.", rule="FAITH's answers are sealed before anybody sees the writers'. After that the cases can't be run again.")
    boss = lambda: g.me["real_role"] == "Founder"
    def ask_(f, *a, other=None):
        """What a file says, or something else when it can't be read. The page still opens, and gaps() says which file it was."""
        try: return f(*a)
        except X.Wrong: return other
    def is_one(name):
        """Whether there's an exam by this name. Asked first everywhere, so a name with a line end or a slash in it never gets into a file's path or a web address."""
        try: at = X.folder(name)
        except X.Wrong: return False
        return os.path.isdir(at) or bool(ask_(X.on_file, name))
    def exams():
        try: names = [n for n in os.listdir(X.home()) if os.path.isdir(os.path.join(X.home(), n)) and is_one(n)]
        except OSError: names = []
        return sorted((dict(X.about(n), name=n, stands=ask_(X.stands, n, other="Can't tell"), cases=len(ask_(X.got, n, "questions") or []), lost=X.gaps(n)) for n in names), key=lambda a: a["taken"], reverse=True)
    def said_no(e, to=HERE): return k.back(str(e) + ".", again=True, to=to)
    def at_case(up, case): return f"{up}?case={quote(case, safe='')}"
    def spoiled(): return d.note("The file of results has to be fixed first", f"{t}.", "red") if (t := X.trouble()) else ""
    TONE = {X.FINISHED: "mint", X.SEALED: "violet", X.READING: "warn", X.CUT: "red", "Can't tell": "red"}

    @k.screen("EXM", path=HERE)
    def exam():
        l, done, bad = exams(), results() or [], ask_(X.read, os.path.join(X.home(), "refused.json")); every, wrong = ask_(X.on_file, other=[]), spoiled(); bad = bad if bad and all(isinstance(bad.get(x), str) for x in ("name", "at")) and isinstance(bad.get("bad"), list) and all(isinstance(x, list) and len(x) == 2 for x in bad["bad"]) else None; last = {r["name"]: r for r in every}; first = [r["name"] for r in every]
        with k.seen() as c: k.note(c, "read", "The outside exam")
        rows = [d.R(d.sub(a["name"], a["what_for"]), str(a["cases"] or ""), d.sub(d.tag(a["stands"], TONE.get(a["stands"], "cyan")), "One of its files is missing or can't be read") if a["lost"] else d.tag(a["stands"], TONE.get(a["stands"], "cyan")), a["taken"] and a["taken"] + " UTC", href=f"{HERE}/{a['name']}") for a in l]
        take = d.panel("Take in a file of cases", d.form(HERE + "/take", d.txt("One row is one case. Nothing is kept unless every line of every case can be read, and FAITH says what to fix."), d.say("name", "What to call this exam", need=True, hint="Like july-release. Send more cases to the same name until FAITH has worked them"), d.say("what_for", "What it's for", hint="Like the July release"), el("label", el("span", "The file, saved as CSV"), el("input", type="file", name="file", accept=".csv,text/csv", required=True), cls="ask"), save="Take them in", enctype="multipart/form-data"))
        give = d.panel("For the people who write them", d.stack(d.txt("They should be nurses, therapists, coders and billers who didn't build FAITH. The patient is always made up, and about 6 in 10 cases should have nothing wrong."), d.btn("Get the blank form", f"{HERE}/file/case-form.csv"), d.btn("Get the guide", f"{HERE}/file/guide.md"), d.btn("Get six examples", f"{HERE}/file/practice-cases.csv"), d.txt("The examples were written by the people who built FAITH. They only show what a case looks like.")))
        def line(r):
            head = [d.sub(r["name"], f"{r['at']} UTC"), r["cases"]]
            if r["state"] != X.FINISHED: return [*head, *[""] * 4, d.sub(d.tag("Opened, not finished", "warn") if r["state"] == X.OPENED else d.tag("Sealed, not opened", "violet"), "These cases can't be used again")]
            alone = f"{r['left_alone']} of {r['nothing_wrong']}"; rest = ", ".join(filter(None, [f"{r['flag_was_true']} flagged with something true" if int(r["flag_was_true"]) else "", many(int(r["couldnt_work_out"]), "chart") + " FAITH couldn't work out" if int(r["couldnt_work_out"]) else ""]))
            return [*head, f"{r['caught']} of {r['something_wrong']}", d.sub(r["missed"], f"{r['unsafe_missed']} unsafe") if r["missed"] != "0" else "0", r["false_alarms"], d.sub(alone, rest) if rest else alone, d.tag("Counts", "mint") if r["counts_for_a_release"] == "yes" else d.sub(d.tag("Doesn't count", ""), r["why_not"][:1].upper() + r["why_not"][1:])]
        past = d.flush("On file", d.table(["Exam", "Cases", "Caught", "Missed", "False alarms", "Clean cases left alone", "For a release"], [line(last[n]) for n in sorted(last, key=first.index, reverse=True)], empty="Nothing can be shown until exam/results.csv is fixed." if wrong else "FAITH hasn't been examined yet.", stacks=True))
        fix = d.flush(f"What to fix in {bad['name']}", d.table(["Case", "What's wrong"], [[a, f"{b}."] for a, b in bad["bad"]], stacks=True), f"Nothing in this file was kept. It came in {bad['at']} UTC") if bad else ""
        lack = wrong if wrong else "" if any(r["counts_for_a_release"] == "yes" for r in done) else d.note("Nobody outside has tested FAITH yet", f"A release needs at least {X.NEED} cases from people who didn't build it. Every score so far comes from answers written by the same people who wrote the rules.", "warn")
        return k.desk("EXM", d.wrap("fh-pile", lack, d.cols(1.5, 1, d.flush("Exams", d.table(["Exam", "Cases", "Where it stands", "Last case came in"], rows, empty="No cases have come in yet.", stacks=True)), give), fix, take, past))

    @app.get(HERE + "/file/<name>")
    def exam_file(name):
        if not boss(): return k.refuse("The outside exam")
        root = os.path.dirname(X.__file__); at = {"practice-cases.csv": os.path.join(root, "practice-cases.csv"), "guide.md": os.path.join(root, "README.md")}.get(name)
        if name == "case-form.csv": h = io.StringIO(); csv.writer(h).writerow(cases.COLUMNS); body = h.getvalue()
        elif at:
            with open(at, encoding="utf-8") as h: body = h.read()
        else: return k.refuse("A file of the exam", None, 404)
        return Response(body, mimetype="text/csv" if name.endswith(".csv") else "text/plain", headers={"Content-Disposition": f"attachment; filename={name if name.endswith('.csv') else 'how-to-write-a-case.txt'}"})

    @k.change(HERE + "/take", only={"Founder"})
    def exam_take():
        f = request.files.get("file"); name = "-".join(request.form.get("name", "").lower().split()); data = f.read(3_000_001) if f else b""
        if not data: return k.back("Pick the file first.", again=True, to=HERE)
        if len(data) > 3_000_000: return k.back("That file is too big to be a file of cases.", again=True, to=HERE)
        try: fine, bad, notes = X.take(name, data, " ".join(request.form.get("what_for", "").split())[:80])
        except X.Wrong as e: return said_no(e)
        refused = os.path.join(X.home(), "refused.json"); kept = True
        try: X.put(refused, dict(name=name, at=X.now(), bad=bad)) if bad else os.path.exists(refused) and os.remove(refused)
        except (X.Wrong, OSError): kept = False          # the cases are safe or were never kept, and only the list of what to fix couldn't be written
        with k.seen() as c: k.note(c, "changed", "Took in outside cases", exam=name, cases=len(fine), refused=len(bad))
        if bad: return k.back(f"Nothing was kept. {many(len(bad), 'case')} can't be used. " + ("The list below says what to fix in each one." if kept else f"FAITH couldn't save the list of what to fix. The first is {bad[0][0]}: {bad[0][1]}."), again=True, to=HERE)
        return k.back(f"{many(len(fine), 'case')} taken in." + (" " + ". ".join(notes) + "." if notes else ""), to=f"{HERE}/{name}")

    @app.get(HERE + "/<name>")
    def exam_one(name):
        if not boss(): return k.refuse("The outside exam")
        if not is_one(name): return k.refuse("An exam", None, 404)
        up = f"{HERE}/{name}"; every_ = d.btn("Every exam", HERE); wrong = spoiled(); s = "" if wrong else X.stands(name); lines = ask_(X.on_file, name, other=[]); q, a = ask_(X.got, name, "questions"), ask_(X.got, name, "answers"); lost = X.gaps(name)
        warn = [x for x in [wrong, *[d.note("One of this exam's files is missing or can't be read", f"{t}.", "red") for t in lost]] if x]; page = lambda *body, **kw: k.desk("EXM", d.wrap("fh-pile", *warn, *body), title=name, **kw)
        go, shown = bool(s and q and a is not None), [r["state"] for r in lines]; opened_ = s in (X.READING, X.FINISHED); todo = lambda words, step: d.do(words, f"{up}/{step}", "primary") if go else d.tag("Not until that's fixed", "red")
        steps = d.panel("Where it stands", d.stack(d.row(d.sub("1. The cases are in", f"{many(len(q), 'case')}, {sum(x['case_id'] in (a or {}) for x in q)} with an answer kept apart" if q else "FAITH can't find them"), d.tag("Enough for a release", "mint") if len(q or []) >= X.NEED else d.tag(f"{X.NEED} makes a release", "warn")),
            d.row(d.sub("2. FAITH works them", "It was cut short before what FAITH said got on file, so nothing is sealed. The writers' answers are still shut, so FAITH can work the cases again" if s == X.CUT else "Each one alone, on the day the writer named. What it says is sealed"), d.tag("Can't tell", "red") if not s else todo("Have FAITH work them", "run") if s == X.TAKING else todo("Have FAITH work them again", "run") if s == X.CUT else d.tag("Done", "mint")),
            d.row(d.sub("3. The answers open", "Once. After that the cases can't be run again"), d.tag("Can't tell", "red") if not s else todo("Open the answers", "open") if s == X.SEALED or opened_ and (X.OPENED not in shown or not X.whole(name, "opened")) else d.tag("Open", "mint") if opened_ else d.tag("Not yet", "")),
            d.row(d.sub("4. A person reads each one", "Is FAITH's finding the problem the writer meant?"), d.tag("Can't tell", "red") if not s else todo("Finish it again", "finish") if s == X.FINISHED and not X.whole(name, "result") else d.tag("Done", "mint") if s == X.FINISHED else d.tag("Now", "warn") if s == X.READING else d.tag("Not yet", ""))))
        if not q: return page(steps, actions=[every_])
        if not opened_:
            show = next((x for x in q if x["case_id"] == request.args.get("case")), q[0]); stage = lambda x: (z := ask_(cases.the_stage, x["visit_type_or_stage"], other="Can't tell")) and cases.W.VISIT.get(z, z)
            try: took = cases.heard(show, cases.Staff())
            except X.Wrong as e: took = None; read = d.panel(f"How FAITH reads {show['case_id']}", d.note("FAITH can't read this case any more", f"{e}.", "red"))
            if took: read = d.panel(f"How FAITH reads {show['case_id']}", d.stack(d.txt(took[0][2] + "."), *[d.sub(what + ".", f"{plain(day)}{f', {at}' if at else ''}") for day, at, what in took[1:]], d.txt("If a finding isn't what the writer meant, or FAITH does nothing with something that matters, have the writer fix it and send it in a new exam." if s == X.TAKING else "This is how FAITH reads it.")))
            return page(d.cols(1.5, 1, steps, d.panel("Who wrote them", d.rows([(l, str(n)) for l in cases.LICENSES if (n := sum(x["written_by_license"] == l for x in q))]))), d.cols(1, 1, d.flush("The cases", d.table(["Case", "Written by", "Stage", "FAITH looks on"], [d.R(el("span", x["case_id"], cls="nw"), x["written_by_license"], stage(x), plain(x["as_of"]), href=at_case(up, x["case_id"]), on=x is show) for x in q], stacks=True)), read), actions=[every_])
        try: l, n = X.both(name), X.count(name)
        except X.Wrong as e: return page(steps, d.note("This exam can't be scored", f"{e}.", "red") if str(e) not in lost else "", actions=[every_])
        if s == X.FINISHED and any(int(lines[-1][x]) != n.get(y, 0) for x, y in (("caught", "caught"), ("missed", "missed"), ("false_alarms", "false"), ("left_alone", "alone"), ("flag_was_true", "true"))): warn.append(d.note("What people decided isn't what it was when this exam was finished", "decided.json is gone, or somebody changed it. The counts on file stand, and this page only shows what's left.", "red"))
        if not X.whole(name, "opened") or s == X.FINISHED and not X.whole(name, "result"): warn.append(steps)          # the only way to put a lost mark back
        def verdict(x):
            z = x["decided"]; m = len(x["said"]["says"])
            if x["said"]["couldnt"] and not m: return d.tag("Couldn't work it out", "red")
            if x["wrong"]: return d.tag("Caught", "mint") if z.get("same", -1) >= 0 else d.tag("Missed", "red") if "same" in z or not m else d.tag("Nobody has decided", "warn")
            return d.tag("Left alone", "mint") if not m else d.tag("Nobody has decided", "warn") if not z else d.tag("The flag is true", "cyan") if len(z.get("real", [])) == m else d.tag("False alarm", "red")
        show = request.args.get("case") or next((x["q"]["case_id"] for x in l if x["q"]["case_id"] in n["waiting"] or x["wrong"] and not x["said"]["says"] and x["unsafe"] and not x["decided"].get("looked")), l[0]["q"]["case_id"]); x = next((y for y in l if y["q"]["case_id"] == show), l[0]); z, says = x["decided"], x["said"]["says"]; i_ = next(i for i, y in enumerate(l) if y is x); shut = s == X.FINISHED
        count = d.stats(("Caught", f"{n.get('caught', 0)} of {n.get('wrong', 0)}", f"{n.get('missed', 0)} missed", "mint"), ("Clean cases left alone", f"{n.get('alone', 0)} of {n.get('clean', 0)}", f"{many(n.get('false', 0), 'false alarm')}" + (f", and {n['true']} flagged with something true" if n.get("true") else ""), "cyan"), ("Unsafe misses", len(n["unsafe"]), f"{sum(not u['looked'] for u in n['unsafe'])} nobody has looked at", "red" if n["unsafe"] else "mint"), ("Still to decide", len(n["waiting"]), "Counted against FAITH until then", "warn" if n["waiting"] else "mint"))
        writer = d.panel(f"{x['q']['case_id']}, by {x['q']['written_by_license']}", d.stack(d.txt(x["q"]["patient_story"]), d.note(x["a"]["what_is_wrong"] if x["wrong"] else "Nothing is wrong", " ".join(filter(None, [f"Who can settle it: {x['a']['who_can_settle_it'].rstrip('.')}." if x["a"]["who_can_settle_it"] else "", f"{x['a']['what_closes_it'].rstrip('.')}." if x["a"]["what_closes_it"] else "", f"Unsafe to miss? {x['a']['would_missing_it_be_unsafe']}" if x["wrong"] else ""])) or "FAITH should have stayed quiet.", "red" if x["wrong"] and x["unsafe"] else "warn" if x["wrong"] else "mint"), d.btn("Read the records", open="records")), verdict(x))
        mine = d.panel(f"What FAITH said on {plain(x['q']['as_of'])}", d.stack(*[d.sub(y["what"], " · ".join(filter(None, [y["who"], f"since {plain(y['since'])}" if y["since"] else ""]))) for y in says] or [d.txt("Nothing. FAITH had no reason to interrupt anybody.")], *([d.note("FAITH couldn't work out part of this chart", ", ".join(x["said"]["couldnt"]), "red")] if x["said"]["couldnt"] else [])))
        ask = []
        if says and x["wrong"]: ask.append(d.say("same", "Which finding is the problem the writer meant?", options=[("", "Choose"), *[(str(i), f"{i + 1}. {short(y['what'])}") for i, y in enumerate(says)], ("-1", "None of them")], value=str(z["same"]) if "same" in z else "", need=True))
        if says: ask += [el("b", "Which of FAITH's other findings are accurate in this case?" if x["wrong"] else "Are any of these findings accurate in this case?"), *[el("label", el("input", type="checkbox", name="real", value=str(i), checked=i in z.get("real", [])), el("span", f"{i + 1}. {short(y['what'], 120)}"), cls="tick") for i, y in enumerate(says)], d.txt("Anything you leave blank counts as a false alarm." + ("" if x["wrong"] else " If every finding is accurate, the case is counted as a flag that was true. It isn't a false alarm, and it doesn't count as left alone."))]
        if x["wrong"] and x["unsafe"]: ask.append(d.say("looked", "If FAITH missed it, what did you find when you looked?", rows=2, value=z.get("looked", ""), hint="Why FAITH didn't see it, and what would have made it"))
        judge = d.panel("Decide", d.form(up + "/decide", *ask, d.say("by", "Your license", options=[("", "Choose"), *[(y, y) for y in cases.LICENSES]], value=z.get("by", ""), need=True, hint="Somebody who does this work, and didn't build FAITH"), save="Save and go on", case=x["q"]["case_id"])) if ask and not shut else d.panel("Decide", d.txt("This exam is finished." if shut else "There's nothing to decide. FAITH said nothing, and nothing was wrong." if not x["wrong"] else "FAITH said nothing, so this one counts as missed."))
        others = d.flush("Every case", d.table(["Case", "Written by", "The writer said", "FAITH said", "Where it stands"], [d.R(el("span", y["q"]["case_id"], cls="nw"), y["q"]["written_by_license"], short(y["a"]["what_is_wrong"]) if y["wrong"] else "Nothing is wrong", many(len(y["said"]["says"]), "thing") if y["said"]["says"] else "Nothing", verdict(y), href=at_case(up, y["q"]["case_id"]), on=y is x) for y in l], stacks=True))
        turn = [every_, d.btn("Next case", at_case(up, l[(i_ + 1) % len(l)]["q"]["case_id"]))] + ([] if shut else [d.do("Finish and put it on file", up + "/finish", "primary")])
        return page(count, d.cols(1, 1, writer, mine), judge, others, actions=turn, dialogs=[d.dialog("records", f"The records of {x['q']['case_id']}", d.stack(*[d.sub(f"{r[0]} {r[1] or ''} · {r[2]}", r[3]) for r in ask_(cases.lines, x["q"]["records"], other=[])] or [d.txt(y) for y in x["q"]["records"].split("\n")]))])

    def act(name, what, words):
        """One step of an exam, by the founder. app/exam decides if it may happen."""
        def go(name):
            if not is_one(name) and not X.trouble(): return k.refuse("An exam", None, 404)
            if ask_(X.folder, name) is None: return k.refuse("An exam", None, 404)
            up = f"{HERE}/{name}"
            try: said = f(name)
            except X.Wrong as e: return said_no(e, up)
            with k.seen() as c: k.note(c, "changed", words, exam=name)
            return k.back(said, to=up)
        f = what; go.__name__ = "exam_" + name; k.change(f"{HERE}/<name>/{name}", only={"Founder"})(go)
    act("run", lambda n: f"FAITH worked {many(len(X.run(n)), 'case')}. What it said is sealed.", "FAITH worked the outside cases")
    def opens(n): X.opened(n); return "The answers are open. Read each case and say whether FAITH's finding is the same problem."
    act("open", opens, "Opened the outside answers")
    def ends(n): r = X.finish(n); return f"{r['caught']} of {r['something_wrong']} caught, {many(int(r['false_alarms']), 'false alarm')}" + (f", and {r['flag_was_true']} clean flagged with something true. " if int(r["flag_was_true"]) else ". ") + ("It's on file for this release." if r["counts_for_a_release"] == "yes" else "It's on file, and it doesn't count for a release: " + r["why_not"] + ".")
    act("finish", ends, "Finished an outside exam")

    @k.change(HERE + "/<name>/decide", only={"Founder"})
    def exam_decide(name):
        if not is_one(name): return k.refuse("An exam", None, 404)
        f = request.form; case = f.get("case", "")[:20]; up = f"{HERE}/{name}"; n = lambda v: None if v is None else int(v) if re.fullmatch(r"-?\d{1,4}", v, re.A) else 9999
        if f.get("same") == "": return k.back("Select the matching finding or choose none.", again=True, to=at_case(up, case))
        try: X.decide(name, case, f.get("by", ""), n(f.get("same")), [n(v) for v in f.getlist("real")], f.get("looked"))
        except X.Wrong as e: return said_no(e, at_case(up, case))
        with k.seen() as c: k.note(c, "changed", "Read an outside case", exam=name, case=case)
        return k.back("Saved.", to=up)
