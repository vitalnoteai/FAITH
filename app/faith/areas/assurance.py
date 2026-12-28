"""How FAITH itself is doing: how often each kind of flag is right (AS02), coming back from an outage (AS03), who did what (AS04) and what stands
between this build and wider use (AS05). The quiet list is here too, because a kind of flag that's wrong too often stops interrupting people (HH-671).

Two counts say how often a flag is right, and they're never added together: the planted key, which is about made-up patients and nothing more (HH-715),
and what people here said about each flag as they worked it. FAITH never reads the key. The scorer leaves the counts, and this page reads those."""
import csv, functools, hashlib, io, os, re
from datetime import datetime
from urllib.parse import quote, urlencode
from flask import g, make_response, redirect, request
from .. import access, engine, line, phones, store, words
from ..engine import flags as F
from ..rules.library import read
from ..ui import desk as d, flow as f
from ..ui.html import el, j
from .following import chain
from .growth import new
from .needs import many, stamp

SAYS = "The score says how FAITH does on made-up patients and nothing more."
one = lambda n, most=400: " ".join(request.form.get(n, "").split())[:most]
pct = lambda n, of: f"{100 * n / of:.1f}".rstrip("0").rstrip(".") + "%" if of else "None to count"
name = lambda kind: F.kinds()[kind]["name"] if kind in F.kinds() else kind.replace("_", " ").capitalize()
def ran(at):
    try: return f"{datetime.fromisoformat(at):%B %-d, %Y at %-I:%M %p}"
    except ValueError: return at
@functools.lru_cache
def build():
    """A short name for this exact copy of FAITH. Change one line of it and the name changes, so what was shown for another copy doesn't count for this one."""
    h = hashlib.sha256(); top = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for at, dirs, files in os.walk(top):
        dirs.sort()
        for n in sorted(files):
            if n.endswith((".py", ".csv", ".json", ".js", ".css", ".gz")): h.update(open(os.path.join(at, n), "rb").read())
    return h.hexdigest()[:10]
def bar(label, n, of, tone="cyan"): return el("div", el("span", label), el("div", el("i", cls=tone, style=f"width:{100 * n / of if of else 0:.2f}%"), cls="trackline", style="height:9px"), el("b", pct(n, of), cls=tone), cls="barrow as-bar")
def lead(label, n, under, tone, href): return el("a", d.wrap("label", label), d.wrap("val " + tone, f"{n:,}" if isinstance(n, int) else n), d.wrap("small muted", under), cls="well as-lead", href=href)

def record_check(run, kind):
    """Evidence on the same run. These supplemental checks never change what may interrupt."""
    if not run: return ""
    if kind == "first_visit_late":
        x = run["audit"].get(kind)
        if not x: return ""
        return d.note("First visits by timestamp",
                      f"The separate check against the referral and visit records confirmed {x['caught']} of "
                      f"{x['caught'] + x['false']} flags and found {x['missed']} missed. The planted key uses calendar days.", "cyan")
    if kind == "ordered_visit_not_made":
        x = run["audit"].get("missed_with_a_reason")
        if not x: return ""
        return d.note("Explained visits checked individually",
                      f"For {x['caught']} of {x['planted']} patients, no flag concerned the documented absence. "
                      "The patient count in the key can include a different gap on the same chart.", "cyan")
    return ""

# ---- One flag, whoever is looking at it

def raised(c, kind):
    """Every flag of one kind that this person may see, open ones first. The database decides which."""
    r = F.kinds()[kind]
    if r["found_in"] == "clock":
        l = c.execute("select record_key key, patient_id patient, body from worked_out where source = 'clock' and body->>'limit' = any(%s) and body->>'state' = any('{overdue,done late}')", (r["limits"],)).fetchall()
        l = [dict(row=x["key"], patient=x["patient"], says=x["body"]["why"], open=x["body"]["state"] == "overdue", at=x["body"]["due"] or "", record=(x["body"]["based_on"] or [None])[0], body=x["body"]) for x in l]
    else:
        l = c.execute("select record_key key, patient_id patient, body from worked_out where source = %s and body->>'flag' = %s", (r["found_in"], kind)).fetchall(); l = [dict(row=x["key"], patient=x["patient"], says=x["body"]["sentence"], open=x["body"]["state"] == "open", at=x["body"]["opened_at"] or "", record=None, body=x["body"]) for x in l]
    return sorted(l, key=lambda x: (not x["open"], x["at"], x["row"]))
def patient_of(c, kind, row):
    """Whose flag it is, when this person can see it as a flag or as a line on a list."""
    r = c.execute("""select patient_id p from worked_out where record_key = %(row)s and (source = %(src)s and %(src)s <> 'clock' and body->>'flag' = %(kind)s or source = 'clock' and %(src)s = 'clock' and body->>'limit' = any(%(lim)s))
        union all select patient_id from worked_out where source = any('{need-line,quiet-line,work-line,intake-line}') and body->>'flag' = %(kind)s and body->>'flag_row' = %(row)s limit 1""", dict(row=row, src=F.kinds()[kind]["found_in"], lim=F.kinds()[kind]["limits"], kind=kind)).fetchone(); return r and r["p"]
def word(c, kind, row): return store.get(c, "flag-judgment", f"{kind}|{row}")
def asks(b, back, ui=d, id="real"):
    """The one question on a flag, and the sheet it opens. b: the kind and the row."""
    return ui.dialog(id, "Was this flag real?", ui.form("/flags/judge", ui.say("real", "What did you find?", options=[("", "Choose"), ("yes", "It was real. Something did need doing"), ("no", "It wasn't real. FAITH got it wrong")], need=True), ui.say("why", "What shows that", rows=2, hint="Needed when it wasn't real, so somebody can fix it"),
        ui.note("It doesn't close anything", "The line stays until the record shows it's done. Your answer only counts toward how often this kind of flag is right.", "cyan"), save="Save", flag=b["flag"], row=b["flag_row"], back=back))
def heard(w): return "" if not w else f"{'Real' if w['real'] else 'Not real'}, said the {words.low(w['role'])} {stamp(w['at'])}" + (f": “{w['why']}”" if w.get("why") else "")

def outside_line(k):
    """The last exam that counts for a release, and None yet until there is one. A file that can't be read isn't the same as no exam."""
    from .outside import results
    l = results(); r = next((x for x in reversed(l or []) if x["counts_for_a_release"] == "yes"), None); t = "Its results can't be read" if l is None else f"{r['caught']} of {r['something_wrong']} caught, {r['cases']} cases" if r else "None yet"
    return d.link(t, k.url("EXM"), cls="cyan") if k.may_open("EXM") else t

def routes(app, k):
    LOOKS = ("miss-review",)          # the seven jobs that read about FAITH itself

    # ---- AS02, how each kind of flag did (HH-715) and which may interrupt (HH-671)

    def run_of(id_): l = F.runs(); return next((r for r in l if r["run"] == id_), None), l
    def misses(l):
        """One numbered place for each problem the last run missed. The counts are all FAITH has, so it can't say which patient it was."""
        return [dict(key=f"{x['run']}|{kind}|{n + 1}", kind=kind, n=n + 1, of=x["missed"], run=x["run"], at=x["at"]) for kind, x in sorted(F.last_scores(l).items()) for n in range(x["missed"] or 0)]
    def standing_tag(s): return d.tag("Quiet", "violet") if s["quiet"] else d.tag("Below, and stays loud", "red") if s["low"] else d.tag("May interrupt", "mint")

    @k.screen("AS02", needs=LOOKS, find=lambda c, ctx: (lambda l: dict(run=l[-1]["run"]) if l else None)(F.runs()))
    def results(run):
        k.fresh(); a = request.args; this, l = run_of(run)
        if not this: return k.refuse("A scored run", None, 404)
        with k.seen() as c: T = F.table(c); looked = {r["key"]: r["body"] for r in store.find(c, "miss-review")}; waits = {r["f"]: r["n"] for r in c.execute("select body->>'flag' f, count(*) n from worked_out where source = 'quiet-line' group by 1").fetchall()}; k.note(c, "read", "How often FAITH's flags are right", run=run, show=a.get("show"))
        show = a.get("show") if a.get("show") in ("look", "all", "missed", "people", "quiet", "clean") else "look"; Q = lambda **q: f"/assurance/runs/{run}?" + urlencode({x: y for x, y in {"show": show, **q}.items() if y}); add = lambda x, n: sum(v[n] or 0 for v in x.values())
        fl, cl = this["flags"], this["clean"]; planted, caught, missed, false = (add(fl, n) for n in ("planted", "caught", "missed", "false")); cp, cc = add(cl, "planted"), add(cl, "caught"); newest = F.last_scores(l); M = misses(l); todo = [m for m in M if m["key"] not in looked]
        low = [x for x, v in fl.items() if F.below(v["caught"], v["caught"] + (v["false"] or 0))]; need = [x for x, v in fl.items() if v["missed"] or v["false"] or T.get(x, {}).get("quiet") or T.get(x, {}).get("low")]
        top = d.panel(f"Scored run · {run}", d.stack(d.wrap("as-three", lead("Caught", caught, f"Of {planted:,} planted", "mint", Q(show="all")), lead("Missed", missed, "Looked at one by one", "red" if missed else "", Q(show="missed")), lead("False", false, f"Of {caught + false:,} raised", "warn" if false else "", Q(show="all"))),
            d.wrap("", bar("Caught", caught, planted, "mint"), bar("Real", caught, caught + false, "cyan"), bar("Left alone", cc, cp, "warn")) if fl else "", d.txt(f"Real is how many of the flags raised were right. Left alone is the {cp:,} things that only look wrong, and how many FAITH didn't flag." if cl else "This run didn't check the things that only look wrong.")), d.tag(f"{many(len(low), 'kind')} below 8 of 10", "red") if low else d.tag("8 of 10 or better", "mint"))
        def line_(x):
            v, s = fl[x], T.get(x); n = v["caught"] + (v["false"] or 0); return d.R(name(x), *[str(v[y]) if v[y] is not None else "Not counted" for y in ("planted", "caught", "missed", "false")], pct(v["caught"], n), el("span", run, cls="nw"), standing_tag(s) if s else "", href=f"/assurance/flags/{x}")
        order = sorted(fl, key=lambda x: (-(T.get(x, {}).get("quiet") or False), -(fl[x]["missed"] or 0), fl[x]["caught"] / ((fl[x]["caught"] + (fl[x]["false"] or 0)) or 1), x)); kinds_ = [x for x in order if show == "all" or x in need]
        head = ["Kind", "Planted", "Caught", "Missed", "False", "Real", "Run", "Now"]
        if show in ("look", "all"):
            tot = [["All " + str(len(fl)), f"{planted:,}", f"{caught:,}", f"{missed:,}", f"{false:,}", pct(caught, caught + false), run, ""]] if show == "all" and len(fl) > 1 else []
            main = d.flush("Every kind of flag" if show == "all" else "Kinds to look at", d.table(head, [line_(x) for x in kinds_] + tot, empty="No kind missed one or raised a false one.", stacks=True), d.btn("Only the ones to look at", Q(show="look")) if show == "all" else d.btn(f"All {len(fl)}", Q(show="all")))
        elif show == "missed":
            def miss(m): w = looked.get(m["key"]); return d.R(d.sub(name(m["kind"]), f"Miss {m['n']} of {m['of']} · {m['run']}"), d.sub(w["found"], f"{w['name']}, {stamp(w['at'])}") if w else d.u("Nobody has looked yet"), d.tag("Unsafe", "red") if w and w["unsafe"] == "yes" else d.tag("Not unsafe", "mint") if w and w["unsafe"] == "no" else d.tag("Can't tell", "violet") if w else d.tag("Open", "warn"), d.btn("Look again" if w else "Write what you found", open="miss-" + str(M.index(m))) if k.may_write("miss-review") else "")
            main = d.flush("Missed, one by one", j(d.table(["What was missed", "What a person found", "Unsafe?", ""], [miss(m) for m in M], empty="The last run of each kind missed nothing.", stacks=True), d.wrap("pad", d.txt("FAITH holds the count and not the patient, because it never reads the answer key. Whoever ran the scorer has the list."))), d.txt(f"{len(todo)} still to look at"))
        elif show == "people":
            main = d.flush("What people here said", j(d.table(["Kind", "Real", "Not real", f"The last {F.ENOUGH}", "Now"], [d.R(name(x), str(s["all"]["real"]), str(s["all"]["judged"] - s["all"]["real"]), f"{s['here']['real']} of {s['here']['judged']}" if s["here"]["judged"] else "None yet", standing_tag(s), href=f"/assurance/flags/{x}") for x, s in sorted(T.items(), key=lambda z: (-z[1]["all"]["judged"], z[0])) if s["all"]["judged"]], empty="Nobody has said yet whether a flag was real. The question is on each line of a patient's needs list.", stacks=True),
                d.wrap("pad", d.txt("This is kept apart from the scored run. One is about planted problems. This one is about the flags people worked."))))
        elif show == "quiet":
            q = [x for x, s in T.items() if s["quiet"]]; main = d.flush("Kinds that are quiet now", d.table(["Kind", "Since", "Why", "Waiting"], [d.R(name(x), stamp(T[x]["kept"].get("since")), T[x]["kept"].get("why") or F.because(T[x]), many(waits.get(x, 0), "line"), href=f"/assurance/flags/{x}") for x in q], empty="No kind is quiet. Every one may interrupt.", stacks=True), d.btn("Open the quiet list", "/quiet") if k.may_open("QTL") else "")
        else: main = d.flush("Things that only look wrong", d.table(["What it was", "Planted", "Left alone", "Flagged by mistake"], [[x.replace("_", " ").capitalize(), str(v["planted"]), str(v["caught"]), str(v["missed"])] for x, v in sorted(cl.items(), key=lambda z: -(z[1]["missed"] or 0))], empty="This run didn't check them.", stacks=True), f"{cp - cc} of {cp:,} flagged by mistake")
        pick = d.wrap("flex as-pick", *[d.btn(t, Q(show=s, **{"with": ""}), "on" if show == s else "") for s, t in (("look", "To look at"), ("all", "Every kind"), ("missed", f"Missed {len(todo)}" if todo else "Missed"), ("people", "What people said"), ("quiet", "Quiet now"), ("clean", "Only looks wrong"))])
        other = next((r for r in l if r["run"] == a.get("with") and r is not this), None); beside = ""
        if other:
            both = [x for x in sorted(set(fl) | set(other["flags"])) if fl.get(x) != other["flags"].get(x)]; t = lambda v: f"{v['caught']} caught, {v['missed']} missed, {v['false']} false" if v else "Not scored"
            beside = d.flush(f"{run} beside {other['run']}", d.table(["Kind", other["run"], run], [d.R(name(x), t(other["flags"].get(x)), t(fl.get(x)), href=f"/assurance/flags/{x}") for x in both], empty="Every kind scored the same in both.", stacks=True), f"{len(both)} of {len(set(fl) | set(other['flags']))} kinds differ")
        controls = d.panel("What the run was", d.rows([("Planted problems", d.tag(f"{planted:,}", "mint")), ("Kinds scored", d.tag(f"{len(fl)} of {len(F.kinds())}", "mint" if len(fl) == len(F.kinds()) else "warn")), ("Things that only look wrong", d.tag(f"{cp:,}" if cl else "Not checked", "mint" if cl else "warn")), ("Who wrote the answers", "The people who wrote the rules"), ("Cases from outside", outside_line(k)), ("Misses nobody has looked at", d.tag(len(todo), "red" if todo else "mint"))]))
        edge = d.panel("What it tells you", d.stack(d.note("Made-up patients only", SAYS, "warn"), d.field("Who looks at each miss", "The quality lead, or another clinical lead"), d.btn("Open the misses", Q(show="missed"))))
        rule = d.panel("When a kind goes quiet", d.stack(d.txt(f"At least {F.GOOD} of every {F.OF} flags have to be real. FAITH waits until {F.ENOUGH} have been judged before it goes by a count. The {F.ENOUGH} is FAITH's own number, not a rule's."), d.txt("A notice a rule requires and the 42 protections never go quiet, whatever their count."), d.btn("Which ones may", open="which")))
        which = d.dialog("which", "Which kinds may go quiet", d.stack(*[d.row(d.sub(r["name"], r["why"]), d.tag("May go quiet", "violet") if r["may"] else d.tag("Never", "mint")) for r in sorted(F.kinds().values(), key=lambda r: (not r["may"], r["name"]))], d.txt("This is FAITH's own reading of the 42 protections, and no clinician or lawyer has signed it. In doubt, a kind stays loud.")))
        manifest = d.dialog("manifest", f"What's in {run}", d.stack(d.rows([("Ran", ran(this["at"])), ("On the build after", this["commit"]), ("Note", this["note"] or "None"), ("Kept in", "app/scorer/results.csv"), ("Kinds of flag", str(len(fl))), ("Kinds that only look wrong", str(len(cl)))]), d.txt("Those are real dates, not the practice agency's. FAITH can't tell from here whether the code changed after the run."), d.txt("What isn't in it: any real patient, any case written by somebody outside, and anything people here said.")))
        comp = d.dialog("compare", "Compare with another run", el("form", el("input", type="hidden", name="show", value=show), d.stack(d.say("with", "Which one", options=[(r["run"], f"{r['run']} · {r['at']} · {r['note'][:60]}") for r in reversed(l) if r is not this]), d.wrap("flex", el("button", "Compare", cls="btn primary"))), action=f"/assurance/runs/{run}", cls="asks")) if len(l) > 1 else ""
        old = d.note(f"{run} isn't the newest run", f"The newest is {l[-1]['run']}, from {ran(l[-1]['at'])}. What may interrupt goes by the last run of each kind.", "warn") if this is not l[-1] else ""
        forms = [d.dialog(f"miss-{i}", f"{name(m['kind'])}, miss {m['n']} of {m['of']}", d.form("/assurance/misses", d.say("found", "What you found when you looked", rows=3, need=True, hint="What FAITH should have seen, and why it didn't"), d.say("unsafe", "Could a miss like this hurt somebody, or cost them care or a right?", options=[("", "Choose"), ("yes", "Yes"), ("no", "No"), ("can't tell", "Can't tell")], need=True), save="Save what you found", miss=m["key"])) for i, m in enumerate(M)] if show == "missed" and k.may_write("miss-review") else []
        checks = j(record_check(this, "first_visit_late"), record_check(this, "ordered_visit_not_made"))
        return k.desk("AS02", d.cols(1.88, 1, j(old, top, checks, pick, beside, main), j(controls, edge, rule)), ctx=dict(run=run), dialogs=[x for x in (which, manifest, comp, *forms) if x], actions=[d.btn("Compare run", open="compare", off=None if comp else "There's only one run"), d.btn("What's in it", open="manifest"), d.btn("Review misses", Q(show="missed"), "primary")])

    @k.change("/assurance/misses", writes="miss-review")
    def look_at_miss():
        key = one("miss", 80); m = next((m for m in misses(F.runs()) if m["key"] == key), None); found, unsafe = one("found"), one("unsafe", 12)
        if not m: return k.refuse("A missed problem", None, 404)
        if len(found) < 3 or unsafe not in ("yes", "no", "can't tell"): return k.back("Say what you found, and whether a miss like this could hurt somebody.", again=True)
        with k.seen() as c: store.put(c, "miss-review", key, dict(kind=m["kind"], run=m["run"], n=m["n"], found=found, unsafe=unsafe, by=g.me["person_id"], name=g.me["name"], at=k.now(c).isoformat()[:19]), why="Looked at a missed problem"); k.note(c, "changed", "Looked at a missed problem", None, kind=m["kind"], run=m["run"], n=m["n"], unsafe=unsafe)
        return k.back("Saved with your name and the time.")

    # ---- One kind of flag

    @new(k, app, "FLK", "/assurance/flags/<kind>", list(LOOKS), "One kind of flag", "Both counts for one kind, whether it may interrupt, and why.", "A kind that holds a required notice or a protection never goes quiet.", area="Assurance", role="Quality lead")
    def one_kind(kind):
        k.fresh()
        if kind not in F.kinds(): return k.refuse("A kind of flag", None, 404)
        r = F.kinds()[kind]; l = F.runs()
        with k.seen() as c:
            s = F.table(c)[kind]; now = raised(c, kind) if k.may(r["found_in"]) else None; said = {b["row"]: b for b in F.said(c).get(kind, [])}; past = store.history(c, "flag-kind", kind); waits = c.execute("select count(*) n from worked_out where source = 'quiet-line' and body->>'flag' = %s", (kind,)).fetchone()["n"] if k.may("quiet-line") else None; k.note(c, "read", "One kind of flag", kind=kind, found=len(now or []))
        kept, x = s["kept"], F.last_scores(l).get(kind); Q = lambda **q: f"/assurance/flags/{kind}?" + urlencode({a: b for a, b in q.items() if b}); show = now or []; sel = next((y for y in show if y["row"] == request.args.get("row")), None)
        two = d.wrap("as-three two", lead("The planted key", s["key"]["real"] if x else "No score", f"Real, of {s['key']['judged']:,} raised on made-up patients" + (f" · {x['run']}" if x else ""), "red" if "the key" in s["low"] else "mint" if x else "", f"/assurance/runs/{x['run']}?show=all" if x else Q()), lead("People here", s["all"]["real"] if s["all"]["judged"] else "Nobody yet", f"Real, of {s['all']['judged']:,} they looked at" if s["all"]["judged"] else "Nobody has said if one was real", "red" if "people here" in s["low"] else "mint" if s["all"]["judged"] else "", Q(show="said")))
        state = d.note(f"Quiet since {stamp(kept.get('since'))}", f"{kept.get('why') or F.because(s)} {many(waits, 'line') + ' on the quiet list now.' if waits is not None else ''}", "violet") if s["quiet"] else d.note("Below 8 of 10, and it stays loud", f"{F.because(s)} {r['why']}", "red") if s["low"] and not r["may"] else d.note("It may interrupt", (F.because(dict(s, low=["the key"])) if x and s["key"]["judged"] >= F.ENOUGH else f"Fewer than {F.ENOUGH} have been judged, so no count decides anything yet."), "mint")
        never = d.note("Never goes quiet" + (f" · {r['protects']}" if r["protects"] else ""), r["why"], "cyan") if not r["may"] else d.note("May go quiet", r["why"], "cyan")
        back = d.note("What brings it back", f"The next scored run at {F.GOOD} of {F.OF} or better, or {F.ENOUGH} new answers from people that are, whichever count is low. Or somebody says it's fixed, and FAITH counts afresh.", "cyan") if s["quiet"] else ""
        both = ""
        if kind == "first_visit_late" and now is not None:          # two ways of counting two days, and the rule's own is the one FAITH goes by
            same = [y for y in now if not y["body"]["interrupts"]]
            both = d.note("When the visit was due", f"FAITH counts 48 hours from referral or a later return home, unless the order names a day. Of {many(len(now), 'late first visit')} here today, {len(same)} went past 48 hours on the very day they were due. Those stay on the chart without interrupting anyone. The other {len(now) - len(same)} were completed on a later date or are still overdue.", "warn")
        if x:
            both = j(record_check(next(v for v in l if v["run"] == x["run"]), kind), both)
        hist = [(v["run"], v["flags"][kind], v) for v in reversed(l) if kind in v["flags"]]; tab = request.args.get("show") if request.args.get("show") in ("said", "runs", "kept") else "now"
        pick = d.wrap("flex as-pick", *[d.btn(t, Q(show="" if n == "now" else n), "on" if tab == n else "") for n, t in (("now", "Flags now"), ("said", "What people said"), ("runs", "Every run"), ("kept", "When it changed"))])
        if tab == "now": body = d.flush("Flags of this kind now", d.table(["Patient", "What FAITH saw", "Since", "What people said"], [d.R(y["patient"], y["says"], stamp(y["at"]), d.tag("Real", "mint") if (w := said.get(y["row"])) and w["real"] else d.tag("Not real", "red") if w else d.tag("Open", "warn") if y["open"] else d.tag("Settled", "mute"), href=Q(row=y["row"]) + "#one", on=y is sel) for y in show[:60]], empty="There are none that your job can open." if now is not None else "Your job can't open these flags. The counts are above.", stacks=True), f"{sum(y['open'] for y in show)} open of {len(show)}" + (", the first 60 here" if len(show) > 60 else ""))
        elif tab == "said": body = d.flush("What people said", d.table(["Patient", "Their answer", "Why", "When"], [[b["patient"], d.tag("Real", "mint") if b["real"] else d.tag("Not real", "red"), b.get("why") or "They didn't say", d.sub(stamp(b["at"]), b["role"])] for b in said.values()][:80], empty="Nobody has said yet." if k.may("flag-judgment") else "Your job sees the counts and not the answers.", stacks=True), f"{s['here']['real']} of the last {s['here']['judged']}" if s["here"]["judged"] else "")
        elif tab == "runs": body = d.flush("Every scored run", d.table(["Run", "Planted", "Caught", "Missed", "False"], [d.R(d.sub(n, v["at"]), *[str(y[z]) for z in ("planted", "caught", "missed", "false")], href=f"/assurance/runs/{n}?show=all") for n, y, v in hist], empty="It hasn't been scored.", stacks=True), many(len(hist), "run"))
        else: body = d.flush("When it changed", d.table(["When", "What", "Why"], [[stamp(h["known_at"]), "Counted afresh" if h["body"].get("fixed") else "Went quiet" if h["body"].get("quiet") else "May interrupt again", h["body"].get("fixed") or h["body"].get("why") or ""] for h in reversed(past)], empty="It has never gone quiet.", stacks=True))
        if sel:
            w = said.get(sel["row"]); may = False
            with k.seen() as c: may = sel["patient"] and c.execute("select writes_for('flag-judgment', %s) y", (sel["patient"],)).fetchone()["y"]
            side = d.panel(sel["patient"] or "The agency", d.stack(d.txt(sel["says"], "strong"), d.note("What people said", heard(w), "mint" if w["real"] else "warn") if w else "", d.btn("Was it real?" if not w else "Change the answer", open="real", tone="primary") if may else "", d.btn("Open the chart", f"/patients/{sel['patient']}") if sel["patient"] and k.may("patients") else ""), id="one")
        else: side = d.panel("One flag", d.txt("Choose one on the left to see it and say if it was real."), id="one")
        fix = d.dialog("fixed", "Count this kind afresh?", d.form(f"/assurance/flags/{kind}/fixed", d.say("words", "What was fixed", rows=2, need=True), d.txt(f"What people said before today stops counting against it, and stays on file. The scored run still counts. If {F.ENOUGH} new answers come in below {F.GOOD} of {F.OF}, it goes quiet again."), save="It's fixed. Count afresh")) if k.may_write("flag-kind") and "people here" in s["low"] else ""
        return k.desk("FLK", d.cols(1.88, 1, j(d.panel("How often it's right", d.stack(two, state, both)), pick, body), j(side, d.panel("Whether it may go quiet", d.stack(never, back, d.txt("Nobody can quiet a kind by hand. It's worked out from the counts, and written down when it changes."), d.btn("It's fixed", open="fixed") if fix else "")))), title=r["name"], ctx=dict(run=x["run"] if x else None), dialogs=[y for y in (asks(dict(flag=kind, flag_row=sel["row"]), Q(row=sel["row"])) if sel else "", fix) if y], actions=[d.btn("Every kind", f"/assurance/runs/{l[-1]['run']}?show=all") if l else ""])

    @k.change("/assurance/flags/<kind>/fixed", writes="flag-kind")
    def fixed(kind):
        """Only what people said is counted afresh. It never turns a kind off, so the worst it can do is let one interrupt."""
        w = one("words")
        if kind not in F.kinds(): return k.refuse("A kind of flag", None, 404)
        if len(w) < 3: return k.back("Say what was fixed.", again=True)
        with k.seen() as c: store.put(c, "flag-kind", kind, dict(kind=kind, fixed=w, fixed_by=g.me["person_id"]), why=f"{name(kind)} was fixed, and is counted afresh"); k.note(c, "changed", "Counted a kind of flag afresh", kind=kind)
        k.fresh(); return k.back("FAITH counts it afresh from here.")

    @k.change("/flags/judge", writes="flag-judgment")
    def judge():
        """What a person found when they worked one flag. It changes a count and never a line, except that a quiet one goes back on the list when it was real."""
        k.fresh(); kind, row, real, why = one("flag", 60), one("row", 160), one("real", 4), one("why")
        if kind not in F.kinds(): return k.refuse("A flag", None, 404)
        if real not in ("yes", "no") or real == "no" and len(why) < 3: return k.back("Say if it was real. When it wasn't, say what shows that.", again=True)
        with k.seen() as c:
            pid = patient_of(c, kind, row)
            if not pid: return k.refuse("A flag", None, 404)
            if not c.execute("select writes_for('flag-judgment', %s) y", (pid,)).fetchone()["y"]: return k.refuse("Saying if a flag was real", pid)
            store.put(c, "flag-judgment", f"{kind}|{row}", dict(flag=kind, row=row, real=real == "yes", why=why or None, by=g.me["person_id"], role=g.me["role"], at=k.now(c).isoformat()[:19]), pid, why="Said whether a flag was real"); k.note(c, "changed", "Said whether a flag was real", pid, kind=kind, real=real == "yes")
        k.fresh()
        with k.seen() as c: s = F.standing(c).get(kind) or {}
        return k.back("Saved. This kind of flag is quiet now." if s.get("quiet") and real == "no" else "Saved. It's back on the needs list." if s.get("quiet") else "Saved. The line stays until the record shows it's done.")

    # ---- The quiet list (HH-363): what each person would have had, why they didn't, and a way to say it matters

    @new(k, app, "QTL", "/quiet", ["quiet-line"], "The quiet list", "Things FAITH saw and didn't interrupt you with, because that kind of flag has been wrong too often.", "Nothing is hidden. Say one matters and it goes back on the needs list.", area="Quality", role="Whoever would have had the line")
    def quiet_list():
        k.fresh(); a = request.args
        with k.seen() as c:
            l = [dict(r["body"], key=r["key"], pid=r["patient"]) for r in store.worked(c, "quiet-line") if not a.get("patient") or r["patient"] == a.get("patient")]; kept = F.standing(c); now = k.now(c); N = {r["patient_id"]: r["n"] for r in c.execute("select patient_id, (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients' and patient_id = any(%s)", ([b["pid"] for b in l],)).fetchall()}; said = {r["key"]: r["body"] for r in store.find(c, "flag-judgment")} if l else {}; k.note(c, "read", "The quiet list", a.get("patient"), found=len(l))
        q = sorted(x for x, s in kept.items() if s.get("quiet")); sel = next((b for b in l if b["key"] == a.get("line")), l[0] if l else None); Q = lambda **z: "/quiet?" + urlencode({x: y for x, y in {"patient": a.get("patient"), **z}.items() if y})
        list_ = d.flush("Kept quiet", d.table(["Patient", "What FAITH saw", "Kind", "What people said"], [d.R(d.sub(N.get(b["pid"], b["pid"]), b["pid"]), d.sub(b["what"], b["why"]), name(b["flag"]), d.tag("Not real", "mute") if (w := said.get(f"{b['flag']}|{b['flag_row']}")) and not w["real"] else d.tag("No answer yet", "warn"), href=Q(line=b["key"]), on=b is sel) for b in l[:80]], empty="Nothing is being kept quiet from you." if q else "No kind of flag is quiet today, so nothing is kept from you.", stacks=True), many(len(l), "line") + (", the first 80 here" if len(l) > 80 else ""))
        why = d.panel("Why it's quiet", d.stack(*[d.note(f"{name(x)}, since {stamp(kept[x].get('since'))}", kept[x].get("why") or "", "violet") for x in q] or [d.txt("A kind of flag goes quiet when fewer than 8 of every 10 are real. None is quiet today.")], d.txt("A notice a rule requires, or one of the 42 protections, is never here.")))
        side = ""; dialogs = []
        if sel:
            key, may = f"{sel['flag']}|{sel['flag_row']}", k.may_write("flag-judgment"); w = said.get(key); back = Q(line=sel["key"])
            side = d.panel(N.get(sel["pid"], sel["pid"]), d.stack(d.txt(sel["what"], "strong"), d.txt(sel["why"]), d.rows([("Who would have had it", (sel["from_whom"] or {}).get("name") or "Nobody yet"), ("What closes it", sel["closed_by"]["needs"])]), d.note("What people said", heard(w), "warn") if w else "",
                d.flex(d.do("It matters", "/flags/judge", "primary", flag=sel["flag"], row=sel["flag_row"], real="yes", back=Q()), d.btn("It isn't real", open="real")) if may else "", d.btn("Open the chart", f"/patients/{sel['pid']}") if k.may("patients") else ""), d.tag("Quiet", "violet")); dialogs = [asks(sel, back)] if may else []
        return k.desk("QTL", d.cols(1.6, 1, list_, j(side, why)), ctx=dict(patientId=sel["pid"]) if sel else None, dialogs=dialogs, actions=[d.btn("Everybody's" if a.get("patient") else "The needs list", "/quiet" if a.get("patient") else k.url("OP07") or "/")])

    # ---- AS03, coming back from an outage. FAITH compares two places for each kind of work, and a second person says it's safe

    find_recovery = lambda c, ctx: dict(incident=(lambda r: r["k"] if r else "now")(c.execute("select record_key k from record where source = 'recovery' order by (body->>'ended') is null desc, record_key desc limit 1").fetchone()))
    def compared(s):
        """Each check looks in two places that were written at different times, with FAITH's own eyes. Returns {id: [{key, patient, says, ok}]}."""
        with line.as_line(s, g.me["person_id"]) as c:
            q = lambda t, *a: c.execute(t, a).fetchall(); out = {}
            out["charts"] = [dict(key=r["k"], patient=r["k"], ok=r["there"], says="FAITH worked out this chart" if r["there"] else "Nothing has been worked out for this chart") for r in q("select r.record_key k, exists (select 1 from worked_out w where w.patient_id = r.record_key) and not exists (select 1 from worked_out w where w.patient_id = r.record_key and w.source = 'not-worked-out') there from record r where r.source = 'patients' order by 1")]
            out["work"] = [dict(key=r["k"], patient=r["patient_id"], ok=r["there"], says=r["what"] or "A job somebody took on") for r in q("select r.record_key k, r.patient_id, r.body->>'what' what, exists (select 1 from worked_out w where w.source = 'follow-line' and w.record_key = r.record_key) there from record r where r.source = 'promise' order by 1")]
            talk = {r["p"]: r["b"] for r in q("select patient_id p, body b from record where source = 'contact' and record_key = 'contact-' || patient_id")}; last = {r["p"]: r["st"] for r in q("select distinct on (patient_id) patient_id p, body->>'state' st from part where source = 'contact' and record_key = 'contact-' || patient_id and body->>'state' = any('{on,stopped}') order by patient_id, known_at desc, part_id desc")}
            for r in q("select record_key k, body b from record where source = 'patients' order by 1"):
                if (last.get(r["k"]) or ("stopped" if r["b"].get("texting") == "Asked to stop" else "")) != "stopped": continue
                st = line.m.contact_state(r["b"].get("status"), talk.get(r["k"]), r["b"].get("texting"), False, None); out.setdefault("stop", []).append(dict(key=r["k"], patient=r["k"], ok=st != "on", says="FAITH won't text them" if st != "on" else "FAITH would still text them"))
            kept = {r["key"]: r["service"] for r in q("select key, service from outside where service = any(%s)", list(phones.COMPANIES))}; wrote = q('''select record_key k, patient_id p, body->>'sent_at' "at", body->'about'->'held'->>'why' why, body->'about'->'held'->>'did' did from record where source = 'conversation' and body->'about'->>'direction' = 'Out' and body->'about'->>'way' = 'text' order by 1''')
            out["sent"] = [dict(key=r["k"], patient=r["p"], ok=bool(r["at"]) == (r["k"] in kept), says="The phone company has it, and FAITH's record says it went" if r["at"] and r["k"] in kept else "The phone company has it, and FAITH's record doesn't say it went" if not r["at"] else "FAITH's record says it went, and the phone company has nothing") for r in wrote if r["at"] or r["k"] in kept]
            out["held"] = [dict(key=r["k"], patient=r["p"], ok=bool(r["at"]) or r["did"] in ("drop", "change", "person"), says="Sent" if r["at"] else f"Still waiting. {r['why'] or 'Nobody has sent it yet'}" if r["did"] not in ("drop", "change", "person") else f"Not sent, on purpose. {r['why']}") for r in wrote]
            out["notes"] = [dict(key=r["k"], patient=r["p"], ok=r["st"] == "arrived", says="In the chart" if r["st"] == "arrived" else "Signed, and not in the chart yet") for r in q("select record_key k, patient_id p, body->>'chart_state' st from record where source = 'note-version' and body->>'signed_at' is not null and coalesce(body->>'superseded', '') = '' order by 1")]
            out["shut"] = [dict(key=r["k"], patient=None, ok=not r["there"], says="They can't get in" if not r["there"] else "Still signed in somewhere") for r in q("select person_id k, exists (select 1 from session s where s.person_id = p.person_id and s.ends > now()) there from person p where not active order by 1")]
        return out
    CHECKS = [("charts", "Charts FAITH worked out", "Patients on file"), ("work", "Jobs somebody took on", "Jobs written down"), ("stop", "People who said stop", "Asked us to stop"), ("sent", "Texts that went", "The company or FAITH says it went"), ("held", "Texts still waiting", "Written"), ("notes", "Signed notes in the chart", "Signed on a device"), ("shut", "People whose access ended", "Access ended")]
    MUST = {"stop", "shut"}          # nobody can wave these two through
    STEPS = [("stop", "Stop", "Somebody says what broke. When it's real, FAITH holds every routine text."), ("back", "Bring it back", "Whoever fixed it says FAITH is up again, and what they did."), ("check", "Check both sides", "FAITH compares two places for each kind of work. Look at every row that doesn't match."), ("yes", "A second person", "Somebody who didn't do the first three says it's safe to go on."), ("go", "Go on", "Held texts are asked again if they still matter. The ones that do go out.")]
    def snapshot(l): return {i: dict(of=len(l.get(i, [])), off=sum(not x["ok"] for x in l.get(i, []))) for i, _, _ in CHECKS}
    def open_one(c): r = c.execute("select record_key k from record where source = 'recovery' and body->>'ended' is null limit 1").fetchone(); return r and r["k"]

    @k.screen("AS03", needs=["recovery"], path="/assurance/incidents/<incident>", find=find_recovery)
    def recovery(incident):
        k.fresh(); a = request.args
        with k.seen() as c: b = store.get(c, "recovery", incident) if incident != "now" else None; every = [dict(r["body"], key=r["key"]) for r in store.find(c, "recovery")]; notices = [r["body"] for r in store.find(c, "vendor-notices")] if k.may("vendor-notices") else []; now = k.now(c); live = open_one(c); k.note(c, "read", "Coming back from an outage", recovery=incident)
        if not b and incident != "now": return k.refuse("An outage", None, 404)
        l = compared(k.s); snap = snapshot(l); may = k.may_write("recovery"); over = b and b.get("ended"); real = b and not b["drill"]; bad = [i for i, _, _ in CHECKS if snap[i]["off"]]; at = lambda s: next((x for x in (b or {}).get("steps", []) if x["step"] == s), None)
        done = {s: at(s) for s, _, _ in STEPS}; ahead = next((s for s, _, _ in STEPS if not done[s]), None) if b else None; url = f"/assurance/incidents/{incident}"
        way = chain([(t, stamp(done[s]["at"]) if done[s] else "Next" if s == ahead and b else "Not yet", "mint" if done[s] else "warn" if s == ahead and b else "muted") for s, t, _ in STEPS])
        state = ("Over", "mint") if over else ("Routine texts are held", "red") if real else ("A drill", "cyan") if b else ("Nothing is down", "mint")
        top = d.panel(f"{'A drill' if b['drill'] else 'An outage'} · {incident}" if b else "Nothing is being recovered", d.stack(way, d.txt(b["what"]) if b else d.txt("The checks below are live, so you can look any day. A drill walks the five steps and stops nothing.")), d.tag(*state))
        def result(i): x = snap[i]; return d.tag("Nothing to compare", "mute") if not x["of"] else d.tag("Matched", "mint") if not x["off"] else d.tag("Gap" if i in MUST else "Look at these", "red" if i in MUST else "warn")
        look = a.get("check") if a.get("check") in dict((i, 1) for i, _, _ in CHECKS) else None
        work = d.flush("What has to match", d.table(["Work", "Written down", "Found again", "Result"], [d.R(d.sub(t, u_), f"{snap[i]['of']:,}", f"{snap[i]['of'] - snap[i]['off']:,}" if snap[i]["of"] else "None yet", result(i), href=f"{url}?check={i}#rows", on=look == i) for i, t, u_ in CHECKS], stacks=True), d.tag(f"{len(bad)} to look at", "warn") if bad else d.tag("Everything matches", "mint"))
        rows_ = ""
        if look:
            with k.seen() as c: mine = {r["k"] for r in c.execute("select record_key k from record where source = 'patients' and record_key = any(%s)", ([x["patient"] for x in l.get(look, []) if x["patient"]],)).fetchall()}
            each = sorted((x for x in l.get(look, [])), key=lambda x: (x["ok"], x["key"])); see = [x for x in each if x["patient"] in mine or not x["patient"] and look == "shut"]; more = len(each) - len(see); n = max(1, int(a.get("page")) if (a.get("page") or "").isdigit() else 1); part = see[20 * (n - 1):20 * n]
            rows_ = el("div", d.flush(next(t for i, t, _ in CHECKS if i == look), j(d.table(["Which", "What FAITH found", "Match"], [d.R(x["patient"] or "Somebody who left", x["says"], d.tag("Yes", "mint") if x["ok"] else d.tag("No", "red"), href=f"/patients/{x['patient']}" if x["patient"] and k.may("patients") else None) for x in part], empty="There's nothing of this kind yet.", stacks=True),
                d.wrap("pad flex", d.txt(f"{20 * (n - 1) + 1 if part else 0} to {20 * (n - 1) + len(part)} of {len(see):,}" + (f". {more:,} more that your job can't open." if more else "")), d.btn("Earlier", f"{url}?check={look}&page={n - 1}#rows") if n > 1 else "", d.btn("Next 20", f"{url}?check={look}&page={n + 1}#rows") if 20 * n < len(see) else "")), many(len(each), "row")), id="rows")
        past = (b or {}).get("looks") or []; trend = d.panel("Rows that didn't match, each time somebody checked", d.wrap("flex", d.txt(f"{stamp(past[0]['at'])} to {stamp(past[-1]['at'])} · {sum(x['off'] for x in past[-1]['snap'].values())} left"), d.spark([sum(x["off"] for x in p["snap"].values()) for p in past], "warn", 280, 48)) if len(past) > 1 else d.txt("It takes two checks to draw a line. " + (f"There's one so far, from {stamp(past[0]['at'])}." if past else "Nobody has checked yet."))) if b else ""
        twice = (b or {}).get("twice"); yes = (b or {}).get("approved")
        who = d.panel("What may go out", d.stack(d.rows([("Held now", "Routine texts" if real and not over else "Nothing"), ("Still going out", "Emergency words, answers and calls"), ("An old send, tried again", d.tag("It went once", "mint") if twice and twice["once"] else d.tag("It went twice", "red") if twice else d.tag("Not tried yet", "mute")), ("New sends", d.tag("Paused", "red") if real and not over else d.tag("Going out", "mint"))]),
            d.note("It needs a second person", f"{yes['name']} said it was safe, {stamp(yes['at'])}. “{yes['words']}”" if yes else "Whoever started it, fixed it or checked it can't also say it's safe.", "mint" if yes else "warn") if b else "", d.field("Who keeps care going", b["owner"]) if b else "", d.do("Try an old send again", f"{url}/twice", ask="FAITH hands the stand-in phone company the same made-up message two times, under one key. It reaches nobody. Go on?") if b and not over and may else ""), d.tag("Drill", "mute") if b and b["drill"] else d.tag("Real", "red") if b else "")
        S_ = []
        if may and not b and not live: S_ = [("start", "Something is down", "Hold routine texts", "outage"), ("drill", "Start a drill", "Start the drill", "drill")]
        dialogs = [d.dialog(i, t, d.form("/assurance/incidents", d.say("what", "What's down" if i == "start" else "What are you practicing", rows=2, need=True), d.say("owner", "Who keeps care going meanwhile", need=True, hint="A name or a job, like the on-call supervisor"), d.txt("Every routine text waits until a second person says it's safe. Emergency words, answers to patients and calls still go." if i == "start" else "A drill stops nothing. It walks the same five steps."), save=sv, kind=kind)) for i, t, sv, kind in S_]
        nxt = None
        if may and b and not over:
            did_some = bool({g.me["person_id"], g.me["signed_in"]} & hands(b))
            if ahead == "back": nxt = d.btn("Say it's back", open="step", tone="primary"); dialogs.append(d.dialog("step", "FAITH is back", d.form(f"{url}/step", d.say("words", "What was done to bring it back", rows=2, need=True), save="It's back", step="back")))
            elif ahead == "check" or ahead == "yes" and did_some: nxt = d.do("Check both sides" if ahead == "check" else "Check again", f"{url}/step", "primary", step="check")
            elif ahead == "yes": nxt = d.btn("Say it's safe", open="safe", tone="primary"); dialogs.append(d.dialog("safe", "Is it safe to go on?", d.form(f"{url}/step", d.stack(*[d.row(t, result(i)) for i, t, _ in CHECKS]), d.say("words", "What you looked at, and what you'll do about any row that doesn't match", rows=3, need=True), d.txt("FAITH runs every check again when you press this."), save="It's safe. Go on", step="yes")))
        log = d.dialog("log", "Every outage and drill", d.stack(*[d.row(d.sub(f"{x['key']} · {'Drill' if x['drill'] else 'Outage'}", x["what"]), d.btn("Open", f"/assurance/incidents/{x['key']}")) for x in sorted(every, key=lambda x: x["key"], reverse=True)] or [d.txt("There hasn't been one in FAITH.")], *([d.sub("What the chart company told us", "Not FAITH's own outages"), *[d.row(words.short_day(n["date"]), n["notice"]) for n in sorted(notices, key=lambda n: n["date"], reverse=True)]] if notices else [])))
        book = d.dialog("book", "What to do, step by step", d.stack(*[d.sub(f"{i + 1}. {t}", u_) for i, (_, t, u_) in enumerate(STEPS)], d.txt("While FAITH is down, work from the paper pages and call patients. Nobody waits on FAITH to give care.")))
        acts = [d.btn("Outage log", open="log"), d.btn("What to do", open="book")] + ([d.btn("Something is down", open="start"), d.btn("Start a drill", open="drill", tone="primary")] if S_ else [d.btn("Open the one going on", f"/assurance/incidents/{live}", "primary")] if live and live != incident else [nxt] if nxt else [d.btn("The live checks", "/assurance/incidents/now")] if over else [])
        return k.desk("AS03", j(top, d.cols(1.85, 1, j(work, rows_, trend), who)), ctx=dict(incident=incident), dialogs=[log, book, *dialogs], actions=acts)

    def hands(b):
        """Everybody who did a step of it, and whoever was really at the keyboard."""
        return {i for x in b["steps"] for i in (x["by"], x.get("typed_by")) if i}
    @k.change("/assurance/incidents", writes="recovery")
    def start_recovery():
        what, owner, kind = one("what"), one("owner", 80), one("kind", 10)
        if len(what) < 3 or len(owner) < 2 or kind not in ("drill", "outage"): return k.back("Say what it is and who keeps care going.", again=True)
        with k.seen() as c:
            line.lock(c, "recovery")
            if live := open_one(c): return k.back("There's already one going on.", to=f"/assurance/incidents/{live}")
            now = line.iso(k.now(c)); key = f"DOWN-{c.execute('select count(*) n from record where source = %s', ('recovery',)).fetchone()['n'] + 1:03d}"; me = dict(by=g.me["person_id"], typed_by=g.me["signed_in"], name=g.me["name"], at=now)
            store.put(c, "recovery", key, dict(what=what, drill=kind == "drill", owner=owner, began=now, build=build(), steps=[dict(me, step="stop", words=what)], looks=[], twice=None, approved=None, ended=None), why="Started a drill" if kind == "drill" else "Said something is down"); k.note(c, "changed", "Started a drill" if kind == "drill" else "Said something is down", recovery=key)
        return k.back("The drill started. Nothing is held." if kind == "drill" else "Routine texts are held until a second person says it's safe.", to=f"/assurance/incidents/{key}")

    @k.change("/assurance/incidents/<incident>/step", writes="recovery")
    def step_recovery(incident):
        step, w = one("step", 8), one("words"); l = None; go = False
        if step in ("check", "yes"): k.fresh(); l = compared(k.s)
        with k.seen() as c:
            line.lock(c, "recovery"); b = store.get(c, "recovery", incident)
            if not b: return k.refuse("An outage", None, 404)
            did = [x["step"] for x in b["steps"]]; me = dict(by=g.me["person_id"], typed_by=g.me["signed_in"], name=g.me["name"], at=line.iso(k.now(c)))
            if b["ended"]: return k.back("That one is over.")
            if step == "back" and "back" not in did:
                if len(w) < 3: return k.back("Say what was done to bring it back.", again=True)
                new = dict(steps=b["steps"] + [dict(me, step="back", words=w)])
            elif step == "check" and "back" in did: new = dict(looks=b["looks"] + [dict(me, snap=snapshot(l))], steps=[x for x in b["steps"] if x["step"] != "check"] + [dict(me, step="check", words="Checked both sides")])
            elif step == "yes" and "check" in did:
                off = {i: x["off"] for i, x in snapshot(l).items() if x["off"]}
                if {me["by"], me["typed_by"]} & hands(b): return k.back("You did part of this one, so somebody else has to say it's safe.")
                if set(off) & MUST: return k.back("Somebody who said stop, or whose access ended, isn't held to it yet. Fix that first. Nobody can approve past it.")
                if len(w) < 3: return k.back("Say what you looked at.", again=True)
                new = dict(approved=dict(me, words=w, off=off), ended=me["at"], looks=b["looks"] + [dict(me, snap=snapshot(l))], steps=b["steps"] + [dict(me, step="yes", words=w), dict(me, step="go", words="Went on")]); go = True
            else: return k.back("That step isn't next.")
            store.put(c, "recovery", incident, new, why="One step of coming back"); k.note(c, "changed", "Coming back from an outage", recovery=incident, step=step)
        if go and not b["drill"]: n = line.sweep(k.s, g.me["person_id"]); return k.back(f"Written down. {many(len(n.get('sent', [])), 'held text')} went out, and {sum(len(v) for x, v in n.items() if x != 'sent')} didn't, each with its reason.")
        return k.back("The drill is over. It's on file with both names." if go else "Checked. Look at each row that doesn't match." if step == "check" else "Written down.")

    @k.change("/assurance/incidents/<incident>/twice", writes="recovery")
    def send_twice(incident):
        """A sender that woke up late tries its old message again. The company's own key keeps it from landing twice, and this proves it here."""
        with k.seen() as c: b = store.get(c, "recovery", incident)
        if not b or b["ended"]: return k.refuse("An outage", None, 404)
        key = f"recovery-{incident}"
        with line.as_line(k.s, g.me["person_id"]) as f: tries = [phones.send(f, key, "text") for _ in range(2)]; n = f.execute("select count(*) n from outside where key = %s", (key,)).fetchone()["n"]
        if not tries[0]: return k.back("Both stand-in phone companies are down, so there's nothing to try yet.")
        once = n == 1 and tries[0]["receipt"] == tries[1]["receipt"] and not tries[1]["fresh"]
        with k.seen() as c: store.put(c, "recovery", incident, dict(twice=dict(once=once, receipt=tries[0]["receipt"], company=tries[0]["company"], by=g.me["person_id"], at=line.iso(k.now(c)))), why="Tried an old send again"); k.note(c, "changed", "Tried an old send again", recovery=incident, once=once)
        return k.back("It landed once. The second try got the first one's receipt back." if once else "It landed twice. Keep texts held and tell whoever runs FAITH.")

    # ---- AS04, who did what. The log says what happened and never why, so a person who thinks about it can write down what they found

    DID = {"read": ("Opened", "cyan"), "changed": ("Changed", "warn"), "refused": ("Turned away", "red"), "signed in": ("Signed in", "mint"), "signed out": ("Signed out", "mute"), "AI call": ("Asked the AI", "violet")}; LOOKED = {"fine": ("It was fine", "mint"), "ask": ("Ask about it", "red"), "can't tell": ("Can't tell", "violet")}
    # an opening of a complaint or an incident is only listed for somebody who can open that case too (HH-687)
    OPEN_TO_ME = "from log l left join person p on p.person_id = coalesce(l.acts_as, l.person_id) where " + access.LOG_OPEN
    def picked(a):
        """The filters as SQL and in words. Each one is a value the reader typed, and never a piece of SQL."""
        sql, v, say = "", [], []
        for n, clause, word_ in (("did", "l.did = %s", lambda x: DID[x][0]), ("job", "p.role = %s", str), ("patient", "l.patient_id = %s", str), ("day", "l.clock_at::date = %s::date", words.short_day), ("what", "l.what ilike %s", lambda x: f"“{x}”")):
            x = " ".join((a.get(n) or "").split())[:60]
            if not x or n == "did" and x not in DID or n == "day" and not re.fullmatch(r"\d{4}-\d\d-\d\d", x): continue
            if n == "patient": x = x.upper()
            sql += " and " + clause; v.append("%" + x.replace("%", "").replace("_", " ") + "%" if n == "what" else x); say.append((n, x, word_(x)))
        return sql, v, say
    def masked(detail):
        """What an event wrote about itself: counts and record numbers. Anything in somebody's words is kept back."""
        return [(a.replace("_", " ").capitalize(), str(b) if isinstance(b, (int, float)) or re.fullmatch(r"(?!\d{3}-\d{4}$)[\w:./|-]{1,60}", str(b)) else "Kept back") for a, b in (detail or {}).items() if b not in (None, "", [], {})]
    def shut(c, say):
        """Why this reader can't take a copy, or None. A page that shows less than it was asked for says so."""
        p = next((x for n, x, _ in say if n == "patient"), None)
        return "There's a patient in this search your job can't open, so FAITH won't make a copy of it." if p and not c.execute("select 1 from record where source = 'patients' and record_key = %s", (p,)).fetchone() else None

    @k.screen("AS04", needs=["audit-review"], path="/assurance/audit/<event>", find=lambda c, ctx: (lambda r: dict(event=r["i"]) if r else None)(c.execute(f"select coalesce(max(l.log_id) filter (where coalesce(l.acts_as, l.person_id) <> %s), max(l.log_id)) i {OPEN_TO_ME}", (g.me["person_id"],)).fetchone()))
    def audit(event):
        a = request.args; sql, v, say = picked(a); Q = lambda i=event, **q: f"/assurance/audit/{i}?" + urlencode({x: y for x, y in {**{n: x for n, x, _ in say}, "page": a.get("page"), **q}.items() if y})
        if not event.isdigit(): return k.refuse("An event in the log", None, 404)
        with k.seen() as c:
            e = c.execute(f"select l.*, p.name, p.role, p.branch {OPEN_TO_ME} and l.log_id = %s", (int(event),)).fetchone()
            if not e: return k.refuse("An event in the log", None, 404)
            total = c.execute(f"select count(*) n {OPEN_TO_ME}{sql}", v).fetchone()["n"]; n = max(1, int(a["page"]) if (a.get("page") or "").isdigit() else 1); l = c.execute(f"select l.*, p.role {OPEN_TO_ME}{sql} order by l.log_id desc limit 12 offset %s", [*v, 12 * (n - 1)]).fetchall()
            seen = {r["key"]: r["body"] for r in store.find(c, "audit-review")}; jobs = [r["role"] for r in c.execute("select distinct role from person where kind = 'person' and active order by 1").fetchall()]; rules = c.execute("select source, scope from access_rule where role = %s order by source", (e["role"],)).fetchall() if e["role"] else []; no = shut(c, say)
            near = c.execute(f"select l.log_id, l.what, l.did, l.clock_at {OPEN_TO_ME} and coalesce(l.acts_as, l.person_id) = %s and l.log_id between %s and %s order by l.log_id desc limit 3", (e["acts_as"] or e["person_id"], e["log_id"] - 500, e["log_id"])).fetchall(); k.note(c, "read", "The log, one event", None, event=e["log_id"])
        mine = g.me["person_id"] in (e["person_id"], e["acts_as"]) or g.me["signed_in"] in (e["person_id"], e["acts_as"]); done = seen.get(f"log-{event}"); job = lambda r: r["role"] or "FAITH"
        stream = d.flush("What happened" + (" · " + ", ".join(w for _, _, w in say) if say else ""), j(d.table(["At", "Who", "What", "Which", "Outcome"], [d.R(stamp(r["clock_at"]), job(r), r["what"], r["patient_id"] or f"Event {r['log_id']}", d.tag(*DID[r["did"]]), href=Q(r["log_id"]), on=r["log_id"] == e["log_id"]) for r in l], empty="Nothing in the log matches that.", stacks=True),
            d.wrap("pad flex", d.txt(f"{12 * (n - 1) + 1 if l else 0} to {12 * (n - 1) + len(l)} of {total:,}, newest first. Openings of a complaint or an incident your job can't open aren't listed."), d.btn("Newer", Q(page=n - 1 if n > 2 else None)) if n > 1 else "", d.btn("Older", Q(page=n + 1)) if 12 * n < total else "")), d.tag(stamp(e["clock_at"]), "cyan"))
        turned = e["did"] == "refused"; way = d.panel("What led to it", chain([(x["what"], f"Event {x['log_id']}", "red" if x["did"] == "refused" else "mint" if x["log_id"] == e["log_id"] else "muted") for x in reversed(near)]), d.txt("The same person's last three"))
        facts_ = d.panel(f"Event {e['log_id']}", d.rows([("Agency", k.s["name"]), ("Who", d.sub(e["name"] or "FAITH", f"{job(e)}{', ' + e['branch'] if e['branch'] and e['branch'] != 'All' else ''}")), *([("Really at the keyboard", "The founder, working as them")] if e["acts_as"] else []), ("Why they opened it", "Not written down"), ("Patient", e["patient_id"] or "None"), ("What it rested on", f"{len(rules)} rules for this job" if rules else "FAITH's own rule"), *masked(e["detail"]), ("What came of it", {"read": "They saw it", "changed": "Something was changed", "refused": "Nothing. They saw no part of it"}.get(e["did"], DID[e["did"]][0])), ("Really at", f"{e['at']:%b %-d, %Y, %-I:%M %p} UTC")]), d.tag(*DID[e["did"]]))
        why = d.note("What somebody found", f"{LOOKED[done['found']][0]}. {done['name']}, {stamp(done['at'])}. {done['words']}", LOOKED[done["found"]][1]) if done else d.note("FAITH said no", "Their job doesn't include it, or the record wasn't there. The page showed them nothing from it.", "warn") if turned else d.note("Nobody has reviewed this one", "The log can say who opened a record. It can't say whether they had a reason to. A person decides that.", "warn")
        side = d.panel("Was it right?", d.stack(why, d.btn("See the rules behind it", open="rules"), d.btn("Everything about this patient", Q(patient=e["patient_id"], page=None)) if e["patient_id"] else ""))
        basis = d.dialog("rules", f"What a {words.low(job(e))} may open" if rules else "FAITH's own rule", d.stack(d.txt("The log doesn't say which one let this through. These are all of them, and the database holds people to them." if rules else "This part of FAITH does its own work with its own eyes."), *[d.row(words.source(r["source"])[0], {"all": "All of it", "branch": "Their branch", "mine": "Their own patients"}[r["scope"]]) for r in rules]))
        val = lambda n_: next((x for m, x, _ in say if m == n_), ""); filt = d.dialog("filters", "Show only", el("form", d.stack(d.say("did", "What they did", options=[("", "Anything")] + [(x, y[0]) for x, y in DID.items()], value=val("did")), d.say("job", "Job", options=[("", "Any job")] + [(x, x) for x in jobs], value=val("job")), d.say("patient", "Patient number", value=val("patient"), hint="Like MU-0001"), d.say("day", "Day", "date", value=val("day")), d.say("what", "Words in it", value=val("what")), d.wrap("flex", el("button", "Show them", cls="btn primary"), d.btn("Clear", f"/assurance/audit/{event}"))), action=f"/assurance/audit/{event}", cls="asks"))
        copy = d.dialog("copy", "Take a copy", d.stack(d.rows([("Events in it", f"{total:,}"), ("Chosen by", ", ".join(w for _, _, w in say) or "Everything you can see"), ("What's in it", "When, job, staff number, what, patient number, outcome"), ("What isn't", "Names, notes, and anything in somebody's words")]), d.txt("FAITH writes down that you took it."), d.btn("Download it", "/assurance/audit/copy?" + urlencode({n_: x for n_, x, _ in say}), "primary")))
        look = d.dialog("look", f"Event {event}", d.form(f"/assurance/audit/{event}", d.say("found", "What did you find?", options=[("", "Choose")] + [(x, y[0]) for x, y in LOOKED.items()], need=True), d.say("words", "How you know", rows=3, need=True, hint="Your words are kept with your name. Leave out anything about the patient's health"), save="Save what you found")) if not mine else ""
        return k.desk("AS04", d.cols(1.86, 1, j(stream, way), j(facts_, side)), ctx=dict(event=event), dialogs=[x for x in (filt, copy, basis, look) if x], actions=[d.btn("Filters", open="filters"), d.btn("Take a copy", open="copy", off=no), d.btn("Review this one", open="look", tone="primary", off="This one was you, so somebody else reviews it" if mine else None)])

    @app.get("/assurance/audit/copy")
    def audit_copy():
        if not k.may_open("AS04"): return k.refuse("A copy of the log")
        sql, v, say = picked(request.args)
        with k.seen() as c:
            if shut(c, say): return k.refuse("A copy of the log", None)
            l = c.execute(f"select l.*, p.role {OPEN_TO_ME}{sql} order by l.log_id", v).fetchall(); k.note(c, "read", "Took a copy of the log", None, events=len(l), chosen="|".join(n for n, _, _ in say) or "everything")
        out = io.StringIO(); w = csv.writer(out); w.writerow(["event", "agency time", "real time (UTC)", "job", "staff number", "did", "what", "patient number"])
        safe = lambda x: "'" + x if str(x)[:1] in "=+-@" else x          # a spreadsheet must never run a cell
        for r in l: w.writerow([safe(x) for x in (str(r["log_id"]), line.iso(r["clock_at"]) if r["clock_at"] else "", f"{r['at']:%Y-%m-%dT%H:%M:%S}", r["role"] or "FAITH", r["acts_as"] or r["person_id"], r["did"], r["what"], r["patient_id"] or "")])
        r = make_response(out.getvalue()); r.headers.update({"Content-Type": "text/csv; charset=utf-8", "Content-Disposition": "attachment; filename=faith-log.csv", "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}); return r

    @k.change("/assurance/audit/<event>", writes="audit-review")
    def review_event(event):
        found, w = one("found", 12), one("words")
        with k.seen() as c:
            e = c.execute(f"select l.* {OPEN_TO_ME} and l.log_id = %s", (int(event) if event.isdigit() else 0,)).fetchone()
            if not e: return k.refuse("An event in the log", None, 404)
            if {g.me["person_id"], g.me["signed_in"]} & {e["person_id"], e["acts_as"]}: return k.back("That one was you, so somebody else reviews it.")
            if found not in LOOKED or len(w) < 3: return k.back("Say what you found and how you know.", again=True)
            store.put(c, "audit-review", f"log-{event}", dict(event=int(event), found=found, words=w, by=g.me["person_id"], name=g.me["name"], at=line.iso(k.now(c))), why="Reviewed an event in the log"); k.note(c, "changed", "Reviewed an event in the log", None, event=int(event), found=found.replace(" ", "-").replace("'", ""))
        return k.back("Saved. The event itself can't be changed.")

    # ---- AS05, what stands between this build and wider use. It records what people decided, and it turns nothing on

    LEADS = ["Administrator", "Director of nursing", "Compliance lead", "Quality lead", "Privacy officer", "Information systems lead", "Founder"]; WAYS = {"hold": "Hold", "change": "Change it first", "stop": "Stop"}
    SHOW = (("access", "Only the right people open a chart", "Privacy officer", "Try each job at this place"), ("same", "Two patients are never mixed up", "Director of nursing", "Try two with the same name"), ("work", "Nurses can do their day with it", "Director of nursing", "Watch real nurses try it"), ("outside", "100 cases from outside", "Quality lead", "Cases written by somebody else"), ("privacy", "Privacy and security review", "Privacy officer", "An outside review"), ("signed", "The 42 protections are signed", "Compliance lead", "Each owner signs theirs"))
    def proofs(c, b):
        """The nine things that have to be shown. Three FAITH can see for itself. A person shows the other six, and it only counts for this build, use and place."""
        this = lambda x: x and all(x.get(n) == b[n] for n in ("build", "use", "setting")); T = F.table(c); l = F.runs(); looked = {r["key"] for r in store.find(c, "miss-review")}; miss = [f"{x['run']}|{kind}|{i + 1}" for kind, x in F.last_scores(l).items() for i in range(x["missed"] or 0)]; todo = [m for m in miss if m not in looked]; low = [x for x, s in T.items() if "the key" in s["low"]]
        drill = [r["body"] for r in store.find(c, "recovery") if r["body"].get("approved") and r["body"].get("build") == build()]; twice = [x for x in drill if (x.get("twice") or {}).get("once")]; signed = c.execute("select count(*) filter (where approved_by is not null) y, count(*) n from library").fetchone()
        out = [("right", "Flags are right", "Quality lead", not low and not todo and bool(l), f"{many(len(low), 'kind')} below 8 of 10, {many(len(todo), 'miss', 'misses')} nobody looked at" if l else "No scored run", "Look at each miss", f"/assurance/runs/{l[-1]['run']}" if l else None),
            ("back", "Coming back from an outage", "Information systems lead", bool(twice), f"{many(len(drill), 'drill')} finished on this build", "A drill two people signed", "/assurance/incidents/now"),
            ("rules", "Rules read by a qualified person", "Compliance lead", bool(signed["n"]) and signed["y"] == signed["n"], f"{signed['y']} of {signed['n']} approved", "A clinician or lawyer reads each one", k.url("ME03") if k.may_open("ME03") else None)]
        for i, t, who, nxt in SHOW:
            mine = [x for x in b.get("proofs") or [] if x["what"] == i]; now_ = [x for x in mine if this(x)]; out.append((i, t, who, bool(now_), f"{now_[-1]['name']}, {stamp(now_[-1]['at'])}" if now_ else "Shown for something else, so it doesn't count" if mine else "Nothing on file", nxt, None))
        return [dict(id=i, name=t, who=who, ok=ok, says=says, next=nxt, href=href, own=i in ("right", "back", "rules")) for i, t, who, ok, says, nxt, href in out], this
    def blank(c): return dict(build=build(), use="Every page, on made-up patients", setting="The practice agency", proofs=[], decisions=[], was=[])

    @k.screen("AS05", needs=["release"], path="/assurance/releases/<candidate>", find=lambda c, ctx: dict(candidate="this"))
    def release(candidate):
        if candidate != "this": return k.refuse("A release", None, 404)
        k.fresh(); may = k.may_write("release")
        with k.seen() as c: b = {**blank(c), **(store.get(c, "release", "REL-this") or {}), "build": build()}; P, this = proofs(c, b); past = store.history(c, "release", "REL-this"); k.note(c, "read", "What stands before wider use", ready=sum(x["ok"] for x in P))
        n = sum(x["ok"] for x in P); said = b["decisions"][-1] if b["decisions"] else None; live = said if this(said) else None
        table = d.flush("What has to be shown first", d.table(["What", "Who answers for it", "Now", "What would show it", ""], [d.R(d.sub(x["name"], x["says"]), x["who"], d.tag("Shown", "mint") if x["ok"] else d.tag("Not yet", "red" if x["own"] else "mute"), x["next"], d.btn("Look", x["href"]) if x["href"] else d.btn("Write it down", open="show-" + x["id"]) if may and not x["own"] and x["who"] == g.me["role"] else "") for x in P], stacks=True), d.tag(f"Held · {n} of {len(P)} shown", "red" if n < len(P) else "warn"))
        way = d.panel("One step at a time", chain([("Made-up patients", "Now", "mint"), ("Beside the real chart", "Off", "muted"), ("One branch", "Off", "muted"), ("Everybody", "Off", "muted")]))
        rec = d.panel("The decision", d.stack(d.field("Build", b["build"]), d.field("What for, and where", f"{b['use']} · {b['setting']}"), d.field("Whose data", "Made-up patients only"), d.field("Decided", f"{WAYS[live['way']]}, {live['name']}, {stamp(live['at'])}" if live else "Nobody has decided for this build and place"), d.note("What they said", live["words"], "cyan") if live else "", d.note("The last decision doesn't count here", f"{said['name']} chose “{WAYS[said['way']]}” for build {said['build']}, {said['use'].lower()}, {said['setting'].lower()}. Something changed since.", "warn") if said and not live else "",
            d.note("Nothing here turns anything on", "Real patients stay off. That takes the founder's own yes, agreements with real companies, and every line on the left.", "warn"), d.btn("Change what it's for", open="scope") if may else ""), d.tag("Held", "red"))
        dialogs = [d.dialog("proof", "Everything on file", d.stack(*[d.sub(f"{next((y['name'] for y in P if y['id'] == x['what']), x['what'])} · {'counts' if this(x) else "doesn't count now"}", f"“{x['words']}” {x['name']}, {stamp(x['at'])}, build {x['build']}, {x['use'].lower()}, {x['setting'].lower()}") for x in reversed(b["proofs"])] or [d.txt("Nobody has written anything down yet.")], *([d.sub("Decisions", "Every one is kept")] + [d.sub(f"{WAYS[x['way']]} · {'counts' if this(x) else "doesn't count now"}", f"“{x['words']}” {x['name']}, {stamp(x['at'])}, build {x['build']}") for x in reversed(b["decisions"])] if b["decisions"] else []))),
            d.dialog("undo", "If something goes wrong", d.stack(d.txt("Nothing here reaches a real patient, a real phone or a real payer, so there's nothing to call back today."), d.sub("People first", "Work goes on from the paper pages and by phone."), d.sub("Then FAITH", "Say something is down. Routine texts are held until a second person says it's safe."), d.sub("Putting an older build back", "Nobody has practiced it. FAITH has no record of it."), d.btn("Open the outage page", "/assurance/incidents/now")))]
        if may:
            dialogs += [d.dialog("show-" + x["id"], x["name"], d.form("/assurance/releases/this/proof", d.say("words", "What was done, and who saw it", rows=3, need=True), d.txt(f"It counts for build {b['build']}, for “{b['use']}” at “{b['setting']}”, and for nothing else."), save="Write it down", what=x["id"])) for x in P if not x["own"] and x["who"] == g.me["role"]]
            dialogs += [d.dialog("scope", "What it's for", d.form("/assurance/releases/this/scope", d.say("use", "Which work", value=b["use"], need=True), d.say("setting", "Which place", value=b["setting"], need=True), d.txt("Changing either one starts the proof over. What's on file stays on file, and stops counting."), save="Change it")),
                d.dialog("decide", "Write down a decision", d.form("/assurance/releases/this", d.say("way", "What did you decide?", options=[("", "Choose")] + list(WAYS.items()), need=True), d.say("words", "Why", rows=3, need=True), d.txt(f"There's no “go” to choose. {len(P) - n} of {len(P)} things aren't shown, and going past made-up patients is the founder's to say."), save="Write it down"))]
        return k.desk("AS05", d.cols(1.85, 1, j(table, way), rec), ctx=dict(candidate=candidate), dialogs=dialogs, actions=[d.btn("What's on file", open="proof"), d.btn("If it goes wrong", open="undo"), d.btn("Write down a decision", open="decide", tone="primary") if may else ""])

    def add(c, what, new, **log): line.lock(c, "release"); b = {**blank(c), **(store.get(c, "release", "REL-this") or {})}; store.put(c, "release", "REL-this", {"use": b["use"], "setting": b["setting"], **new(b)}, why=what); k.note(c, "changed", what, **log)
    def mine_(b, c): return dict(by=g.me["person_id"], name=g.me["name"], at=line.iso(k.now(c)), build=build(), use=b["use"], setting=b["setting"])
    @k.change("/assurance/releases/this/proof", writes="release")
    def show_proof():
        what, w = one("what", 10), one("words")
        whose = {x[0]: x[2] for x in SHOW}.get(what)
        if not whose: return k.refuse("A proof", None, 404)
        if whose != g.me["role"]: return k.refuse("A proof somebody else answers for")
        if len(w) < 10: return k.back("Say what was done and who saw it.", again=True)
        with k.seen() as c: add(c, "Wrote down a proof", lambda b: dict(proofs=b["proofs"] + [dict(mine_(b, c), what=what, words=w)]), proof=what)
        return k.back("On file with your name. It counts for this build and place only.")
    @k.change("/assurance/releases/this/scope", writes="release")
    def scope():
        use, setting = one("use", 100), one("setting", 100)
        if len(use) < 3 or len(setting) < 3: return k.back("Say which work and which place.", again=True)
        with k.seen() as c: add(c, "Changed what a release is for", lambda b: dict(use=use, setting=setting))
        return k.back("Changed. What was shown for anything else doesn't count here.")
    @k.change("/assurance/releases/this", writes="release")
    def decide():
        way, w = one("way", 10), one("words")
        if way not in WAYS or len(w) < 3: return k.back("Pick one and say why.", again=True)
        with k.seen() as c: add(c, "Wrote down a release decision", lambda b: dict(decisions=b["decisions"] + [dict(mine_(b, c), way=way, words=w)]), way=way)
        return k.back("Written down. Nothing was turned on or off.")
