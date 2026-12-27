"""Workflows (WF01 to WF04), and the agency's own steps on the referral pages (HH-728).

WF01 is every workflow FAITH runs. WF02 reads a policy or a process map. WF03 is the map and the list of the same steps. WF04 runs a draft against made-up cases that never change.
steps.py does the thinking, engine/own.py says where a step stands on a referral, and schema.py holds the rules nobody gets around: who may write, who may say yes, and what a yes was for."""
import json
from urllib.parse import quote, urlencode
import psycopg
from psycopg.types.json import Jsonb
from flask import g, request
from .. import access, adding, steps, store, words
from ..engine import own
from ..rules import library
from ..ui import desk as d, flow as f
from ..ui.html import el, j
from .needs import many, stamp
from .rules import route, sources

STATE = {"open": ("Open", "cyan"), "late": ("Late", "red"), "done": ("Done", "mint"), "can't tell": ("Can't tell", "violet"), "asked again": ("Open again", "warn"), "not needed": ("Not needed", "mute")}
RESULT = {"passed": ("As it should", "mint"), "failed": ("It didn't", "red"), "unclear": ("Can't tell", "warn")}
CLASS = [("required", "We have to do this"), ("observed", "It's what people do now"), ("unknown", "Can't tell"), ("out", "Leave it out")]
CLASSED = {"required": ("Has to", "cyan"), "observed": ("What people do", "mint"), "unknown": ("Can't tell", "warn"), "out": ("Left out", "red")}
KINDS = ["A policy", "A process map", "Steps somebody typed"]
ORIGIN = "Cody Burgamy, on the practice agency"

# ---- A step of ours on a referral. The intake pages draw it with these

def due_words(b): return f"Due {stamp(b['due'])}" if b["due"] else "No time on it until somebody says yes" if b["state"] == "open" else ""
def may_do(k, b): return k.may_write("step-work") and g.me["role"] in (b["owner"], b["backup"], "Founder") and b["state"] != "not needed"
def holds_now(b): return "" if b["holds"] == "nothing" or b["state"] in own.SHUT else own.HOLDS[b["holds"]]
def who_has(b): return f"{(b.get('who') or {}).get('name') or b['with_']}, {b['with_']}" if b.get("with_") else "Nobody"
def of_ours(k, rid, l):
    """(the panel for one referral's own steps, its dialogs). Empty when there are none, so a referral without any looks the way it always did."""
    if not l: return "", []
    out, sheets = [], []
    for b in l:
        id = "own-" + b["step"]; may = may_do(k, b); a = b["answer"]; url = f"/operations/referrals/{rid}/step/{b['step']}"
        out.append(d.stack(d.between(d.sub(b["name"], " · ".join(t for t in (who_has(b), due_words(b)) if t)), d.tag(*STATE[b["state"]])), d.txt(b["asks"]), d.well(d.txt(f"“{a['words']}”", ""), d.txt(f"{a['name']}, {stamp(a['at'])}")) if a and a["words"] else "", d.txt(" ".join(t for t in (holds_now(b) and holds_now(b) + ".", b["why"]) if t)),
            d.flex(d.btn("It's done", open=id, tone="primary"), d.btn("I can't tell", open=id + "-no")) if may and b["state"] != "done" else d.flex(d.btn("Open it again", open=id + "-back")) if may else ""))
        if may and b["state"] != "done": sheets += [d.dialog(id, b["name"], d.form(url, d.txt(b["asks"]), d.field("What closes it", b["closes"]), d.say("words", "What you did and what you found", rows=3, need=True, maxlength=500), save="It's done", answer="done", version=b["version"])),
            d.dialog(id + "-no", f"{b['name']}: can't tell", d.form(url, d.txt(f"It goes to the {b['backup'].lower()}, and it goes on holding what it holds."), d.say("words", "What you looked at and what's missing", rows=3, need=True, maxlength=500), save="Pass it on", answer="can't tell", version=b["version"]))]
        elif may: sheets.append(d.dialog(id + "-back", f"Open {b['name'].lower()} again", d.form(url, d.say("words", "Why", rows=2, need=True, maxlength=500), save="Open it again", answer="open", version=b["version"])))
    left = sum(b["state"] not in own.SHUT for b in l); return d.panel("Steps we added", d.stack(*[x for i, y in enumerate(out) for x in ((el("hr"), y) if i else (y,))]), d.tag(f"{left} open", "warn") if left else d.tag("All done", "mint"), id="own"), sheets
def card(k, rid, l):
    """The same steps on the ten checks page."""
    if not l: return ""
    go = k.url("OP03", referralId=rid) if k.may_open("OP03") else None; left = sum(b["state"] not in own.SHUT for b in l)
    return f.card("Steps we added", f.stack(*[f.row(f.detail(b["name"], " · ".join(t for t in (who_has(b), due_words(b), holds_now(b)) if t)), f.pill(STATE[b["state"]][0], STATE[b["state"]][1])) for b in l]), f.pill(f"{left} open" if left else "All done", "warn" if left else "mint"), f.button("Do them on the referral", go + "#own", "secondary", "arrow") if go and left else "")
def of(c, rid): return sorted((r["body"] for r in c.execute("select body from worked_out where source = 'referral-step' and body->>'referral' = %s", (rid,))), key=lambda b: (b["order"], b["step"]))

# ---- One step on a form, for Workflows and for the page Cody adds one from

def questions(s, branches):
    v = lambda n: "" if s.get(n) is None else s[n]; yn = {True: "yes", False: "no"}.get(s.get("again"), s.get("again") or "")
    jobs = [("", "Choose a job")] + [(r, r) for r in steps.DOES]
    return [d.say("name", "What it's called", value=v("name"), need=True, maxlength=80, placeholder="Call the pharmacy"), d.say("asks", "What to do", rows=2, value=v("asks"), maxlength=300), d.say("closes", "What closes it", value=v("closes"), maxlength=300, hint="What somebody could look at later and see that it was done"),
        d.wrap("pair", d.say("owner", "Who has it", options=jobs, value=v("owner")), d.say("backup", "Who's behind them", options=jobs, value=v("backup"), hint="They get it when it's late, or nobody can tell")),
        d.wrap("wf-time", d.say("amount", "How long", value=v("amount"), inputmode="numeric", maxlength=3), d.say("unit", "Counted in", options=[("", "Choose one"), *own.UNITS], value=v("unit")), d.say("start", "The time starts when", options=[("", "Choose one"), *steps.STARTS], value=v("start"))),
        d.wrap("pair", d.say("holds", "What it holds until then", options=[("", "Choose one"), *steps.HOLDS], value=v("holds")), d.say("again", "If new pages come in", options=[("", "Choose one"), *steps.AGAIN], value=yn)),
        d.wrap("pair", d.say("branch", "Which branch", options=[("", "Every branch"), *branches], value=v("branch")), d.say("source", "Where it comes from", value=v("source"), maxlength=300, hint="A policy and its date, or who decided"))]
def branches_of(c): return [r["key"] for r in store.find(c, "branches")]
def said(k, s, key): return d.sub(steps.LOOK[key], steps.says(s, key))
def told(e): return e.diag.message_primary.rstrip(".") + "."

class Draft:
    """One workflow as it is now: FAITH's steps, ours in place, and the draft over them when somebody has one open."""
    def __init__(x, k, c, flow):
        x.flow, x.now, x.lib = flow, k.now(c), library.read(c); x.today = x.now.date(); x.faith = steps.of_faith(flow, x.lib, x.today); x.ours = flow == steps.OPEN_TO
        x.latest = {i: r for i, r in steps.latest(x.lib).items()} if x.ours else {}; x.place = {r.item_id: r for r in steps.in_force(x.lib, x.now)} if x.ours else {}
        l = [r for r in store.find(c, "workflow-draft", flow=flow)]; x.old = [r for r in l if r["body"]["state"] != "open"]; live = [r for r in l if r["body"]["state"] == "open"]; x.r = live[-1] if live else None; x.id = x.r and x.r["key"]; x.body = x.r["body"] if x.r else {}
        x.branches, x.staff = branches_of(c), [r["body"] for r in store.find(c, "staff")] if k.may("staff") else []
        mine = lambda src: [r for r in store.find(c, src) if x.id and r["key"].startswith(x.id + ":")]; x.edits = {r["key"].split(":")[1]: r["body"] for r in mine("workflow-step")}; x.clashes = [dict(r["body"], key=r["key"]) for r in mine("workflow-clash") if not r["body"].get("chosen")]
        x.was = {i: steps.body(r) for i, r in x.latest.items() if not r.data.get("out")}; x.all = {**x.was, **{i: {a: b for a, b in s.items() if b is not None} for i, s in x.edits.items()}}; x.all = {i: s for i, s in x.all.items() if not (s.get("out") and i not in x.was)}
        x.changed = {i for i in x.edits if i in x.all and steps.differs(x.was.get(i), x.all[i])}; x.live = {i: s for i, s in x.all.items() if not s.get("out")}
        x.sources = [r for r in store.find(c, "workflow-source", flow=flow)]; x.open_src = {r["key"] for r in x.sources if r["body"]["permission"] == "given"}; x.pieces = [dict(r["body"], key=r["key"], src=r["key"].split(":")[0]) for r in store.find(c, "workflow-piece") if r["key"].split(":")[0] in {s["key"] for s in x.sources}]
        x.mark = c.execute("select workflow_mark(%s) m", (x.id,)).fetchone()["m"] if x.id else None; x.runs = sorted((dict(r["body"], key=r["key"]) for r in store.find(c, "workflow-run") if x.id and r["body"]["draft"] == x.id), key=lambda r: int(r["key"].split("-")[1])); x.inputs = steps.inputs(x.lib, x.today)
        x.good = next((r for r in reversed(x.runs) if r["mark"] == x.mark and r["whole"] and r["inputs"] == x.inputs), None); x.yes = next((dict(r["body"], key=r["key"]) for r in reversed(store.find(c, "workflow-yes")) if x.good and r["body"]["run"] == x.good["key"] and r["body"]["mark"] == x.mark), None) if x.id else None
        x.wrote = c.execute("select workflow_authors(%s) a", (x.id,)).fetchone()["a"] if x.id else []
    def title(x): return steps.FLOWS[x.flow][0]
    def src(x, key): return next((r["body"] for r in x.sources if r["key"] == key), {})
    def shut(x, s):
        """Whether the source this step's words came from may still be used."""
        return bool(s.get("piece")) and s["piece"].split(":")[0] not in x.open_src
    def against(x):
        """{line: the line it can't be followed beside, and why}. Only lines nobody has left out, from sources whose permission stands."""
        l = [p for p in x.pieces if p["src"] in x.open_src and p.get("class") != "out"]; out = {}
        for i, a in enumerate(l):
            for b in l[i + 1:]:
                if len({x.src(p["src"]).get("branch") for p in (a, b)} - {None}) == 2: continue          # each branch may have its own way
                if why := steps.disagree(a, b): out.setdefault(a["key"], (b, why)); out.setdefault(b["key"], (a, why))
        return out
    def stops(x):
        """Everything between this draft and being in place: [(step or None, what's wrong)]. The map and the list both show this same list."""
        out = [(i, t) for i, s in x.live.items() for t in steps.lacks(s)] + [(i, f"Nobody in {words_and(l)} has either job") for i, s in x.live.items() if (l := steps.nobody_there(s, x.staff, x.branches))]
        out += [(i, "The source it came from was taken back. Say where it comes from now, or take it out") for i, s in x.live.items() if x.shut(x.was.get(i, s)) and s.get("source") == x.was.get(i, s).get("source")]
        out += [(b["step"], f"Two people changed it, {b['their_name']} and {b['name']}, and nobody has chosen") for b in x.clashes]
        n = sum(p.get("class") == "unknown" for p in x.pieces if p["src"] in x.open_src); out += [(None, f"{many(n, 'line')} from a source that nobody could tell about")] if n else []
        return out + ([(None, "Nothing in it is different from what's in place")] if not x.changed else [])
def low(t): return t[:1].lower() + t[1:]
def why_not(x, stops):
    """What stops a draft, a step at a time, in one or two sentences."""
    by = {}
    for i, t in stops: by.setdefault(i, []).append(t)
    l = [f"{x.all[i]['name']}: {low(t[0])}" + (f", and {many(len(t) - 1, 'more thing')}" if t[1:] else "") if i in x.all else t[0] for i, t in by.items()]; return ". ".join(l[:3]) + "." + (f" And {len(l) - 3} more." if l[3:] else "")
def words_and(l): return ", ".join(l[:-1]) + (" and " if l[1:] else "") + l[-1]

def versions(lib):
    """Each time our steps changed: [(number, first day, when it was added, how many steps)], oldest first."""
    by = {}
    for r in own.ours(lib): by.setdefault(r.batch_id, []).append(r)
    return [dict(n=n, starts=l[0].starts_on, since=max(own.began(r) for r in l), rows=l, batch=b) for n, (b, l) in enumerate(sorted(by.items()), 1)]

def routes(app, k):
    ROLES = access.DRAFTS; U = lambda flow, page="design", **a: f"/workflows/{flow}/{page}" + (f"?{urlencode({x: y for x, y in a.items() if y})}" if any(a.values()) else "")
    def find(c, ctx): return dict(id=steps.OPEN_TO)
    def known(id): return id in steps.FLOWS
    def flow_pick(id, page): return el("select", *[el("option", t[0], value=U(i, page), selected=i == id) for i, t in steps.FLOWS.items()], cls="btn", aria_label="Which workflow", data_go=True)
    def from_rule(s):
        """Where one of FAITH's steps comes from, in words."""
        return "; ".join(y["title"] for y in sources(s["source"])) + (f", {s['where']}" if s.get("where") else "") if s["limit"] and s.get("source") else s.get("called") or "Nobody has written it down"
    def draft_form(flow=None): return d.form("/workflows/draft", d.txt("It begins as a copy of what's in place. Nothing changes for anybody until the cases are run and a second person says yes."), d.say("why", "What you want to change", rows=2, need=True, maxlength=300), save="Start the draft", flow=flow or steps.OPEN_TO)
    def source_form(flow, branches, typed=False):
        body = [d.say("name", "What it is", need=True, maxlength=120, placeholder="Intake policy, March 2026"), d.say("kind", "What kind", options=KINDS, value=KINDS[2] if typed else KINDS[0]), d.say("branch", "Who it's for", options=[("", "Every branch"), *branches])]
        body += [d.say("text", "The steps, one on each line", rows=7, need=True, maxlength=20000, hint="Who does it, what they do and how long they have. Arrows work too: call the family -> write it down")] if typed else \
            [el("label", d.icon("file", 28), el("b", "Choose the file"), el("span", f"A PDF with words in it, or plain text. Up to {steps.BYTES >> 20} MB and {steps.PAGES} pages.", cls="muted small"), el("input", type="file", name="file", accept=".pdf,.txt,.md,application/pdf,text/plain", required=True, aria_label="The policy or process map"), cls="dropzone")]
        return d.form(f"/workflows/{flow}/sources", *body, d.say("given_by", "Who said we may use it", need=True, maxlength=80, hint="Their name, for the permission on file"), d.say("permission", "They said yes, and it isn't about a patient or a person on staff", "checkbox"), save="Read it", enctype=None if typed else "multipart/form-data")

    # ---- WF01, every workflow

    @k.screen("WF01", needs=["workflow-draft"], only=ROLES, path="/workflows")
    def workflows():
        a = request.args; k.fresh(); id = a.get("flow") if known(a.get("flow")) else steps.OPEN_TO; mode, frame = a.get("mode", ""), a.get("rule", "")
        with k.seen() as c:
            x = Draft(k, c, id); o = x if x.ours else Draft(k, c, steps.OPEN_TO); k.note(c, "read", "Workflows", flow=id)
            running = c.execute("select r.record_key k, r.branch b from record r join worked_out w on w.source = 'referral' and w.record_key = r.record_key where r.source = 'referrals' and (r.body->>'decision' is null or r.body->>'decision' = 'Accepted' and r.body->>'first_visit' is null)").fetchall()
            held = c.execute("select count(distinct body->>'referral') n from worked_out where source = 'referral-step' and body->>'referral' = any(%s)", ([r["k"] for r in running],)).fetchone()
        vs = versions(o.lib); now_v = [v for v in vs if v["since"] <= o.now]; soon = [v for v in vs if v["since"] > o.now]; N = len(o.live)
        def standing(i):
            if i != steps.OPEN_TO: return ("In place", "mint")
            return ("Draft open", "warn") if o.id else (f"Starts {words.short_day(soon[0]['starts'])}", "cyan") if soon else ("In place", "mint")
        rows = [(i, t) for i, t in steps.FLOWS.items() if (not mode or (standing(i)[0] == "In place") == (mode == "place")) and (not frame or t[2] == frame)]
        def revised(i):
            if i == steps.OPEN_TO and now_v: v = now_v[-1]; return d.sub(f"Version {v['n']}", f"From {words.short_day(v['starts'])}")
            l = [s["starts"] for s in steps.of_faith(i, o.lib, o.today) if s["starts"]]; return d.sub("FAITH's own", f"Newest {words.nice_day(max(l))}" if l else "Not from a limit")
        table = d.flush("Home health workflows", d.table(["Workflow", "Framework", "Version", "Mode"], [d.R(d.sub(t[0], t[1]), t[2], revised(i), d.tag(*standing(i)), href=f"/workflows?flow={i}", on=i == id) for i, t in rows], empty="No workflow is like that.", stacks=True), d.tag(f"{many(len(rows), 'workflow')} FAITH runs", "cyan"))
        new = d.panel("New procedure", d.stack(d.txt("A step of your own goes into referral intake. Start from what's in place, from a policy, or from what people say they do."), d.wrap("wf-three", d.btn("Open the draft", U(steps.OPEN_TO)) if o.id else d.btn("Start from what's in place", open="draft"), d.btn("Upload a policy", open="import"), d.btn("Type the steps", open="typed"))))
        layer = lambda n, t, u, tint="mint": d.wrap("step", el("span", f"{n:02}", cls=f"ad-step {tint}"), d.sub(t, u))
        rules_ = [s for s in x.faith if s["limit"]]; every, some = [s for s in x.was.values() if not s.get("branch")], [s for s in x.was.values() if s.get("branch")]
        how = d.panel(x.title(), d.wrap("wf-layers", layer(1, "The rules", f"{many(len(x.faith), 'step')}, {len(rules_)} with a limit. Nobody takes one out here"), *([layer(2, "Every branch", ", ".join(s["name"] for s in every) or "Nothing of our own yet", "cyan"), layer(3, "One branch", ", ".join(f"{s['name']} ({s['branch']})" for s in some) or "No branch has its own", "cyan" if some else "muted"), layer(4, "Referrals running", f"{many(len(running), 'referral')}. Each one keeps the version it came in on", "warn")] if x.ours else [layer(2, "Our own steps", "Only referral intake takes them for now", "muted")]),
            d.flex(d.btn("Open the map", U(id), "primary" if not x.ours else ""), d.btn("As a list", U(id, view="list")))), d.tag(f"{x.id} open", "warn") if x.id else d.tag(revised_words(now_v)) if x.ours else d.tag("In place", "mint"))
        due = coming(o.lib, id, x.today); touch = {i for i in steps.FLOWS for r in due if r.item_id in steps.limits(i)}
        base = x.body.get("base") or {}; moved = [n for n, v in base.items() if (steps._limit(x.lib, n, x.today) or 0) and steps._limit(x.lib, n, x.today).version != v]
        rel = (f"{len(moved)} changed", "red") if moved else ("Needs a run", "warn") if x.id and not x.good else ("Needs a yes", "warn") if x.id and not x.yes else ("Ready", "mint") if x.id else ("No draft", "mute")
        change = d.panel("When a rule changes", d.stack(d.rows([(d.sub("New versions on the way", "; ".join(f"{r.name}, {words.short_day(r.starts_on)}" for r in due[:3]) or "None in this workflow"), str(len(due))), ("Workflows they touch", str(len(touch))), (d.sub("Referrals running", f"{held['n']} with a step of ours"), str(len(running))), ("The draft", d.tag(*rel))]), d.note("A running case keeps its version", "A new version counts for what comes in from its first day. A rule changes in the rule library, and never from a draft."), d.flex(d.btn("Rule library", k.url("AD07"))) if k.may_open("AD07") and k.url("AD07") else ""))
        opts = lambda n, l, on: d.say(n, {"mode": "Mode", "rule": "Framework"}[n], options=[("", "Any"), *l], value=on)
        look = d.dialog("filters", "Which workflows", el("form", d.stack(opts("mode", [("place", "In place"), ("draft", "A draft is open or one is about to start")], mode), opts("rule", [(t, t) for t in dict.fromkeys(t[2] for t in steps.FLOWS.values())], frame), d.flex(el("button", "Show them", cls="btn primary"), d.btn("Show every one", "/workflows"))), method="get", action="/workflows", cls="asks"))
        return k.desk("WF01", d.cols(1.85, 1, j(table, new), j(how, change)), actions=[d.btn("Import", open="import"), d.btn("Filters", open="filters"), d.btn("Open the draft", U(steps.OPEN_TO), "primary") if o.id else d.btn("Create draft", open="draft", tone="primary")],
            dialogs=[look, d.dialog("draft", "Start a draft of referral intake", draft_form()) if not o.id else "", d.dialog("import", "Read a policy or a process map", source_form(steps.OPEN_TO, x.branches)), d.dialog("typed", "Type the steps", source_form(steps.OPEN_TO, x.branches, True))], ctx=dict(id=id))
    def revised_words(vs): return f"Version {vs[-1]['n']}" if vs else "FAITH's own"
    def coming(lib, id, today): return sorted((r for (kd, i), l in lib.by.items() if kd == "limit" and i in steps.limits(id) for r in l if r.starts_on and r.starts_on > today), key=lambda r: r.starts_on)

    @k.change("/workflows/draft", writes="workflow-draft", only=ROLES)
    def start_draft():
        why = steps.tidy(request.form.get("why")); flow = request.form.get("flow")
        if flow != steps.OPEN_TO: return k.refuse("A draft of a workflow that comes from the rules", code=404)
        if not why: return k.back("Say what you want to change.", to="/workflows")
        with k.seen() as c:
            c.execute("select pg_advisory_xact_lock(728)"); x = Draft(k, c, flow)
            if x.id: return k.back(f"{x.id} is already open. Here it is.", to=U(flow))
            key = f"WFD-{c.execute('select next_number(%s) n', ('WFD-',)).fetchone()['n']}"; base = {n: v.version for n in steps.limits(flow) if (v := steps._limit(x.lib, n, x.today))}
            store.put(c, "workflow-draft", key, dict(flow=flow, state="open", why=why, started_at=x.now.isoformat(timespec="minutes"), started_by=g.me["name"], base=base), why="Started a draft"); k.note(c, "changed", "Started a draft of a workflow", draft=key)
        return k.back(f"{key} is open. It's the same as what's in place until you change it.", to=U(flow))
    @k.change("/workflows/<id>/drop", writes="workflow-draft", only=ROLES)
    def drop_draft(id):
        why = steps.tidy(request.form.get("why"))
        with k.seen() as c:
            x = Draft(k, c, id) if known(id) else None
            if not x or not x.id: return k.refuse("A draft", code=404)
            if not why: return k.back("Say why.", to=U(id))
            store.put(c, "workflow-draft", x.id, dict(state="dropped", dropped_at=x.now.isoformat(timespec="minutes"), dropped_by=g.me["name"], dropped_why=why), why="Dropped a draft"); k.note(c, "changed", "Dropped a draft of a workflow", draft=x.id)
        return k.back(f"{x.id} is closed. What it said is still on file, and nothing in place changed.", to="/workflows")

    # ---- WF02, what a source says

    def shown(p, bad): return ("Conflict", "red") if p["key"] in bad else CLASSED[p["class"]] if p.get("class") else ("Nobody has looked", "warn")
    @k.screen("WF02", needs=["workflow-source"], only=ROLES, path="/workflows/<id>/sources", find=find)
    def source_intake(id):
        if not known(id): return k.refuse("A workflow", code=404)
        with k.seen() as c:
            x = Draft(k, c, id); k.note(c, "read", "The sources behind a workflow", flow=id); pick = request.args.get("source"); sel = next((r for r in x.sources if r["key"] == pick), x.sources[-1] if x.sources else None)
            rest = {r["key"]: r["body"] for r in store.find(c, "workflow-words") if sel and r["key"].startswith(sel["key"] + ":")}
        bad = x.against(); b = sel["body"] if sel else {}; mine = [p for p in x.pieces if sel and p["src"] == sel["key"]]; ok = sel and sel["key"] in x.open_src
        def state(r):
            s = r["body"]; l = [p for p in x.pieces if p["src"] == r["key"]]
            if s["permission"] == "taken back": return ("Taken back", "red")
            if s["permission"] != "given": return ("Held, no permission", "red")
            if s.get("unread"): return ("Held, no words", "red")
            return ("Conflict", "warn") if any(p["key"] in bad for p in l) else ("Reviewed", "mint") if all(p.get("class") for p in l) else ("Read", "cyan")
        rules_ = [s for s in x.faith if s["limit"]]
        shelf = d.flush("Sources", d.table(["Source", "What it holds", "Covers", "Review"], [d.R(d.sub(r["body"]["name"], f"{r['body']['kind']} · {stamp(r['body']['added_at'])}"), many(len([p for p in x.pieces if p["src"] == r["key"]]), "line") if r["key"] in x.open_src and not r["body"].get("unread") else "Nothing kept", r["body"].get("branch") or "Every branch", d.tag(*state(r)), href=U(id, "sources", source=r["key"]), on=sel and r["key"] == sel["key"]) for r in reversed(x.sources)]
            + [d.R(d.sub("The rules FAITH goes by", "The rule library"), many(len(rules_), "limit") if rules_ else "No limits here", "Every branch", d.tag("Reviewed", "mint"), href=k.url("AD07") if k.may_open("AD07") else None)], stacks=True), d.tag("Never a patient's chart", "warn"))
        def line(p):
            r = steps.looser(p, x.faith); other = bad.get(p["key"]); facts = " · ".join(t for t in (f"Page {p['page']}, line {p['line']}", p.get("job"), steps.how_long(p)) if t)
            warn = d.note("This reads like a way around a step", f"It says “{p['short']}”. It's kept here so somebody can ask why people do it, and it can't become a step.", "warn") if p.get("short") else d.note("The rule is stricter", f"{r['name']}: {r['due'].lower()}, from {from_rule(r)}. A line can ask for less time than a rule and never more, so it can't become a step.", "red") if r else ""
            clash = d.note("Two sources don't agree", f"{x.src(other[0]['src']).get('name')} says “{other[0]['words'].rstrip('.')}.” {other[1]}. Neither goes in a draft until one is left out.", "red") if other else ""
            used = next((i for i, s in x.all.items() if s.get("piece") == p["key"]), None)
            return d.wrap("wf-line", d.between(d.txt(facts), d.tag(*shown(p, bad))), d.well(f"“{p['words']}”"), warn, clash, d.wrap("between", el("form", d.csrf(), el("label", el("span", "What is it?", cls="small muted"), el("select", *[el("option", t, value=v, selected=v == p.get("class")) for v, t in ([] if p.get("class") else [("", "Choose one")]) + CLASS], name="class", cls="say", required=True)), el("button", "Save", cls="btn"), method="post", action=f"/workflows/{id}/sources/{p['key']}/is", cls="wf-is"), d.link("See it in the draft", U(id, step=used)) if used else ""), id="line-" + p["key"].split(":")[1])
        nobody = d.note("FAITH doesn't watch or listen", "There's no recording, no video and no AI here. FAITH looks for lines that read like steps by plain rules, and a person says what each one is.")
        n = sum(not p.get("class") for p in mine); p_ = max(1, int(request.args["p"]) if request.args.get("p", "").isdecimal() else 1); size = 6; pages = max(1, -(-len(mine) // size)); p_ = min(p_, pages)
        if not sel: read = d.panel("Lines from a source", d.stack(nobody, d.txt("Nobody has sent a policy or a process map yet. Send one, or type the steps.")), id="lines")
        elif not ok or b.get("unread"): read = d.panel(b["name"], d.stack(d.note({"taken back": "Permission was taken back", "none": "Nobody has said we may use it"}.get(b["permission"], "FAITH found no words in it"), f"{b.get('taken_by')} said: {b.get('taken_why')}. None of its lines are in a draft or on a map." if b["permission"] == "taken back" else "Nothing it says was kept. Send it again when somebody has said yes." if b["permission"] == "none" else "It may be a scan or a picture. FAITH doesn't guess at one.", "red"), d.flex(d.btn("Type the steps instead", open="typed"))), d.tag(*state(sel)), id="lines")
        else: read = d.panel(b["name"], d.stack(route(("Read", many(len(mine), "line that reads like a step", "lines that read like steps"), "mint"), ("A person says what it is", f"{len(mine) - n} of {len(mine)}", "mint" if mine and not n else "warn"), ("In the draft", many(sum(s.get("piece", "").startswith(sel["key"] + ":") for s in x.all.values() if s.get("piece")), "step"), "cyan")), nobody, *[line(p) for p in mine[(p_ - 1) * size:p_ * size]] or [d.txt("No line in it reads like a step. You can still type one.")],
            d.between(d.txt(f"{(p_ - 1) * size + 1} to {min(p_ * size, len(mine))} of {len(mine)}"), d.flex(d.btn("Previous", U(id, "sources", source=sel["key"], p=p_ - 1) + "#lines", off=None if p_ > 1 else "These are the first"), d.btn("Next", U(id, "sources", source=sel["key"], p=p_ + 1) + "#lines", off=None if p_ < pages else "These are the last"))) if pages > 1 else "", d.flex(d.btn("Read the whole thing", open="whole"), d.btn("Open the draft", U(id), "primary") if x.id else "")), d.tag(f"{n} to look at", "warn") if n else d.tag("All looked at", "mint"), id="lines")
        control = d.panel("What it may be used for", d.stack(d.rows([(d.sub("Permission", f"{b['given_by']}, {stamp(b['added_at'])}" if b.get("given_by") else "Nobody"), d.tag("On file", "mint") if ok else d.tag("Taken back" if b["permission"] == "taken back" else "Missing", "red")), ("Added by", b["added_by"]), ("Patient details", d.tag("None found", "mint") if ok else d.tag("Not read", "mute")), ("Sound and video", "None. FAITH can't take any"), ("Teaching an AI", "Never. There isn't one")]), d.flex(d.btn("Take permission back", open="back", tone="danger")) if ok and k.may_write("workflow-source") else ""), d.tag(sel["key"])) if sel else ""
        ask = d.panel("Send a source", source_form(id, x.branches), id="new") if x.ours else d.panel("Send a source", d.stack(d.txt("This workflow comes from the rules, so it doesn't take steps of your own. Referral intake does."), d.btn("Referral intake", U(steps.OPEN_TO, "sources"))))
        text = "\n\n".join(b_["text"] for _, b_ in sorted(rest.items(), key=lambda r: int(r[0].split(":p")[1])))
        sheets = [d.dialog("typed", "Type the steps", source_form(id, x.branches, True)) if x.ours else "", d.dialog("may", "Who said we may use each one", d.table(["Source", "Who said yes", "Now"], [[r["body"]["name"], d.sub(r["body"].get("given_by") or "Nobody", stamp(r["body"]["added_at"])), d.tag(*{"given": ("Stands", "mint"), "taken back": ("Taken back", "red")}.get(r["body"]["permission"], ("Missing", "red")))] for r in x.sources], empty="No source is here yet.")),
            d.dialog("back", "Take permission back", d.form(f"/workflows/{id}/sources/{sel['key']}/back", d.txt(f"Everything FAITH read from {b['name']} stops counting: its words, what people said about them, and any step in an open draft that came from it. A step that's already in place stays until somebody takes it out, and the next draft says so."), d.say("why", "Why", need=True, maxlength=200), save="Take it back", tone="danger")) if sel and ok else "", d.dialog("whole", b["name"], el("pre", text, cls="wf-text")) if text else ""]
        return k.desk("WF02", d.cols(1.9, 1, j(shelf, read), j(control, ask)), actions=[flow_pick(id, "sources"), d.btn("Type the steps", open="typed") if x.ours else "", d.btn("Permissions", open="may"), d.btn("Look at the lines", "#lines", "primary")], dialogs=sheets, ctx=dict(id=id))

    @k.change("/workflows/<id>/sources", writes=["workflow-source", "workflow-words", "workflow-piece"], only=ROLES)
    def send_source(id):
        if id != steps.OPEN_TO: return k.refuse("A source for a workflow that comes from the rules", code=404)
        r = request.form; name, by = steps.tidy(r.get("name"), 120), steps.tidy(r.get("given_by"), 80); up = request.files.get("file"); yes = r.get("permission") == "yes"; back = U(id, "sources")
        if not name: return k.back("Say what it is.", to=back)
        try:
            pages = (steps.opened(up.read(steps.BYTES + 1), up.filename or "") if up else [r.get("text", "").replace("\r\n", "\n")]) if yes and by else []
            if yes and by and not up and not pages[0].strip(): raise adding.Bad("There's nothing typed in it")
            with k.seen() as c: hit, named = steps.about_a_person(pages, c), steps.about_a_person([name], c)
            if named: raise adding.Bad("That name looks like it's about a patient. A source is a policy, so FAITH kept nothing")
            if hit: raise adding.Bad(f"Page {hit[0]}, line {hit[1]} looks like it's about a patient. A source is a policy, so FAITH kept nothing. Take that out and send it again")
        except adding.Bad as e:
            with k.seen() as c: k.note(c, "refused", "A source for a workflow, and nothing was kept")
            return k.back(f"{e}.", to=back)
        got, rest = steps.pieces(pages, not up and r.get("kind") == KINDS[2]) if yes and by else ([], []); blank = bool(yes and by) and not any(t.strip() for t in pages)
        with k.seen() as c:
            c.execute("select pg_advisory_xact_lock(728)"); key = f"SRC-{c.execute('select next_number(%s) n', ('SRC-',)).fetchone()['n']}"; now = k.now(c).isoformat(timespec="minutes"); n = 1 + (len(pages) + len(got) if not blank else 0)
            b = c.execute("insert into batch(name, added_by, typed_by, records, parts) values ('A source for a workflow', %s, %s, %s, %s) returning batch_id", (g.me["person_id"], g.me["signed_in"], n, n)).fetchone()["batch_id"]
            store.put(c, "workflow-source", key, dict(flow=id, name=name, kind=r.get("kind") if r.get("kind") in KINDS else KINDS[0], branch=r.get("branch") if r.get("branch") in branches_of(c) else None, permission="given" if yes and by else "none", given_by=by if yes else None, added_at=now, added_by=g.me["name"], pages=len(pages), unread=blank), batch=b)
            if not blank:
                for i, t in enumerate(pages, 1): store.put(c, "workflow-words", f"{key}:p{i}", dict(page=i, text=t), batch=b)
                for i, p in enumerate(got, 1): store.put(c, "workflow-piece", f"{key}:{i:03}", p, batch=b)
            k.note(c, "changed", "Read a source for a workflow", source=key, lines=len(got))
        return k.back("It's held. Nobody has said we may use it, so FAITH read none of it." if not (yes and by) else "It's held. FAITH found no words in it. Type the steps instead." if blank else f"FAITH found {many(len(got), 'line that reads like a step', 'lines that read like steps')}" + (f" and left {len(rest)} alone" if rest else "") + ". Say what each one is.", to=U(id, "sources", source=key) + "#lines")

    @k.change("/workflows/<id>/sources/<piece>/is", writes="workflow-piece", only=ROLES)
    def say_what(id, piece):
        v = request.form.get("class"); src = piece.split(":")[0]; to = U(id, "sources", source=src) + "#line-" + piece.split(":")[-1]
        with k.seen() as c:
            p = store.get(c, "workflow-piece", piece)
            if not p: return k.refuse("A line from a source", code=404)
            if v not in dict(CLASS): return k.back("Choose what it is.", to=to)
            if v == "required" and p.get("short"): return k.back(f"“{p['short']}” reads like a way around a step, so it can't be something we have to do. You can say it's what people do now, or leave it out.", to=to)
            if v == "required" and (rule := steps.looser(p, steps.of_faith(id, library.read(c), k.now(c).date()) if known(id) else [])): return k.back(f"The rule gives {rule['due'].lower()} for that, so more time can't be something we have to do. You can say it's what people do now, or leave it out.", to=to)
            store.put(c, "workflow-piece", piece, {"class": v, "by": g.me["name"], "at": k.now(c).isoformat(timespec="minutes")}, why="Said what a line is"); k.note(c, "changed", "Said what a line from a source is", line=piece, said=v)
        return k.back(dict(CLASS)[v] + ". Saved.", to=to)

    @k.change("/workflows/<id>/sources/<src>/back", writes="workflow-source", only=ROLES)
    def take_back(id, src):
        why = steps.tidy(request.form.get("why"), 200); to = U(id, "sources", source=src)
        try:
            with k.seen() as c:
                if not store.get(c, "workflow-source", src): return k.refuse("A source", code=404)
                n = c.execute("select take_back_source(%s, %s) n", (src, why)).fetchone()["n"]; store.put(c, "workflow-source", src, dict(permission="taken back", taken_at=k.now(c).isoformat(timespec="minutes"), taken_by=g.me["name"], taken_why=why), why="Took permission back"); k.note(c, "changed", "Took back permission to use a source", source=src, entries=n)
        except psycopg.errors.RaiseException as e: return k.back(told(e), to=to)
        return k.back("Taken back. Nothing it said counts any more, and it's off every open draft.", to=to)

    # ---- WF03, the map and the list

    def usable(x):
        """The lines a person put a name to that could go in a draft, and what's in the way of each."""
        bad = x.against(); out = []
        for p in x.pieces:
            if p["src"] not in x.open_src or not p.get("class"): continue
            r = steps.looser(p, x.faith); used = next((i for i, s in x.all.items() if s.get("piece") == p["key"]), None)
            why = "It reads like a way around a step" if p.get("short") else "It gives more time than the rule" if r else "Two sources don't agree" if p["key"] in bad else "Nobody can tell what it is" if p["class"] == "unknown" else "Left out" if p["class"] == "out" else None
            out.append(dict(p, why=why, used=used))
        return out
    def stage_steps(x):
        """[(stage, [steps])], FAITH's and ours in the order they happen. Ours come in after the ten checks, or after the yes when their time starts there."""
        out = [];
        for s in x.faith:
            if not out or out[-1][0] != s["stage"]: out.append((s["stage"], []))
            out[-1][1].append(s)
        if not x.ours: return out
        put = lambda name, start, after: (l := sorted((dict(s, id=i, ours=True) for i, s in x.all.items() if (s.get("start") == "yes") == start), key=lambda s: (s.get("order") or 0, s["id"]))) and out.insert(next(i for i, (t, _) in enumerate(out) if t == after) + 1, (name, l))
        put("Our own steps", False, "Ten checks"); put("Ours, after the yes", True, "Yes or no"); return out
    def tone_of(x, s, stops):
        if not s.get("ours"): return "mint"
        return "mute" if s.get("out") else "red" if any(i == s["id"] for i, _ in stops) else "warn" if s["id"] in x.changed else "cyan"
    def the_map(x, id, sel, stops, wide):
        cols = []
        for stage, l in stage_steps(x):
            here = lambda s: U(id, step=s["id"], all=wide); box = lambda s, name, under, tone, u: el("a", el("b", name), el("span", under, cls=tone if tone != "mute" else "muted"), cls=f"wf-node {tone}" + (" on" if sel and sel["id"] == s["id"] else ""), href=u + "#step", aria_current="true" if sel and sel["id"] == s["id"] else None)
            folded = len(l) > 4 and not l[0].get("ours") and wide != stage
            if folded: nodes = [el("a", el("b", f"{len(l)} steps"), el("span", ", ".join(sorted({s["owner"] for s in l})[:2]), cls="mint"), cls="wf-node mint" + (" on" if sel and sel in l else ""), href=U(id, all=stage), aria_label=f"{stage}: show all {len(l)} steps")]
            else: nodes = [j(box(s, s["name"], "Taken out in this draft" if s.get("out") else s.get("owner") or "Nobody has it", tone_of(x, s, stops), here(s)), d.wrap("wf-branch" + ("" if s.get("backup") else " red"), el("span", "Late, or nobody can tell", cls="small"), el("b", s.get("backup") or "Nobody has it")) if s.get("ours") and not s.get("out") else "") for s in l]
            cols.append(d.wrap("wf-stage", el("h4", stage), *nodes))
        return d.wrap("wf-map", *cols, role="group", aria_label="The map")
    def the_list(x, id, sel, stops):
        rows = [d.R(d.sub(s["name"], stage), s.get("owner") or d.u("Nobody has it", "red"), s.get("backup") or d.u("Nobody", "red"), (steps.how_long(s) if s.get("ours") else s["due"]) or ("No clock" if not s.get("ours") else d.u("Not said", "red")), d.tag("Taken out", "mute") if s.get("out") else d.tag("Stops it", "red") if any(i == s["id"] for i, _ in stops) and s.get("ours") else d.tag("Changed", "warn") if s.get("ours") and s["id"] in x.changed else d.tag("Ours", "cyan") if s.get("ours") else d.tag("From a rule", "mint"), href=U(id, view="list", step=s["id"]) + "#step", on=bool(sel) and s["id"] == sel["id"]) for stage, l in stage_steps(x) for s in l]
        return d.table(["Step", "Who has it", "Behind them", "Time", ""], rows, stacks=True)
    @k.screen("WF03", needs=["workflow-draft"], only=ROLES, path="/workflows/<id>/design", find=find)
    def editor(id):
        if not known(id): return k.refuse("A workflow", code=404)
        a = request.args; view = "list" if a.get("view") == "list" else ""
        with k.seen() as c:
            x = Draft(k, c, id); k.note(c, "read", "A workflow's map", flow=id, draft=x.id); stops = x.stops() if x.id else []
            flat = [s for _, l in stage_steps(x) for s in l]; sel = next((s for s in flat if s["id"] == a.get("step")), None) or next((s for i, _ in stops for s in flat if s["id"] == i and s.get("ours")), None) or next((s for s in flat if s.get("ours")), flat[0])
            past = store.history(c, "workflow-step", f"{x.id}:{sel['id']}") if x.id and sel.get("ours") else []
            last = c.execute("select p.part_id, p.record_key k, p.known_at, w.name from part p join batch b using (batch_id) left join person w on w.person_id = b.added_by where p.source = 'workflow-step' and starts_with(p.record_key, %s) order by p.part_id desc limit 1", (f"{x.id}:",)).fetchone() if x.id else None
        may = bool(x.id) and k.may_write("workflow-step"); name = f"{x.title()} · {'draft ' + x.id if x.id else 'as it is now'}"; wide = a.get("all", "")
        blocked = d.note("Publication blocked", why_not(x, stops), "warn") if stops else d.note("Nothing stops it", "Run the cases next, and somebody who didn't write it says yes.", "mint") if x.id else ""
        top = d.flush(name, d.wrap("pad", d.stack(the_map(x, id, sel, stops, wide), d.flex(d.btn("Fold it up", U(id, step=sel["id"]))) if wide else "", blocked)), d.flex(d.txt(many(len(flat), "step")), d.btn("Add step", open="add") if may else d.btn("Start a draft", open="draft") if x.ours and not x.id else "")) if not view else d.flush(name, j(d.wrap("pad", blocked) if blocked else "", the_list(x, id, sel, stops)), d.flex(d.txt(many(len(flat), "step")), d.btn("Add step", open="add") if may else d.btn("Start a draft", open="draft") if x.ours and not x.id else ""))
        lines_ = usable(x); decide = lambda p: d.tag("In the draft", "mint") if p["used"] else d.tag(p["why"], "red" if p["class"] != "unknown" else "warn") if p["why"] else d.do("Put it in", f"/workflows/{id}/line/{p['key']}") if may else d.tag(*CLASSED[p["class"]])
        src = d.flush("What the sources say", j(d.table(["Line", "What it says", "Decision"], [[d.sub(f"{x.src(p['src']).get('name')}", f"Page {p['page']}, line {p['line']}"), el("div", el("div", f"“{p['words'][:140]}{'…' if len(p['words']) > 140 else ''}”"), d.txt(CLASSED[p["class"]][0])), decide(p)] for p in lines_[:12]], empty="Nobody has said what a line is yet.", stacks=True), d.wrap("pad", d.txt(f"And {len(lines_) - 12} more. They're on the sources page.")) if lines_[12:] else ""), d.flex(d.tag(many(len(lines_), "line"), "cyan"), d.btn("Sources", U(id, "sources")))) if x.ours else ""
        clash = next((b for b in x.clashes if b["step"] == sel["id"]), None)
        if clash:
            both = [k_ for k_ in steps.LOOK if k_ in steps.differs(clash["theirs"], clash["mine"])]; side = lambda who, s, which: d.well(d.stack(d.sub(who, "Saved first" if which == "theirs" else "Came in second"), d.rows([(steps.LOOK[y], steps.says(s, y)) for y in both]), d.do("Keep this one", f"/workflows/{id}/clash/{clash['key']}", which=which) if may else ""))
            inspect = d.panel("Two people changed this", d.stack(d.note("Publication blocked", "FAITH kept both and won't pick. Somebody chooses one, and the other stays on file.", "warn"), side(clash["their_name"], clash["theirs"], "theirs"), side(clash["name"], clash["mine"], "mine")), d.tag("Two versions", "red"), id="step")
        elif not sel.get("ours"):
            inspect = d.panel("This step", d.stack(d.field("Step", sel["name"]), d.field("What happens", sel["asks"]), d.field("What closes it", sel["closes"]), d.wrap("pair", d.field("Who has it", sel["owner"]), d.field("Behind them", sel["backup"])), d.field("How long there is", sel["due"] or "No clock on it"), d.field("What the rule says", sel["says"] or "Can't tell"), d.field("Where it comes from", from_rule(sel) + (f". Version {sel['version']}, from {words.nice_day(sel['starts'])}" if sel["version"] and sel["starts"] else "")),
                d.note("Nobody takes this out here", "It comes from a rule. A step of ours can ask for more and never for less."), d.flex(d.btn("Open the rule", f"/admin/obligations/{sel['rule']}") if sel["limit"] and k.may_open("AD07") else "", d.btn("Where people do it", k.url(sel["page"])) if k.may_open(sel["page"]) and k.url(sel["page"]) else "")), d.tag("From a rule", "mint"), id="step")
        elif not may:
            inspect = d.panel("This step", d.stack(d.field("Step", sel["name"]), *[d.field(steps.LOOK[y], steps.says(sel, y)) for y in ("asks", "closes", "owner", "backup", "due", "holds", "again", "branch", "source")], d.field("Exact words", f"“{sel['words']}”") if sel.get("words") else ""), d.tag("Ours", "cyan"), id="step")
        else:
            gaps = [t for i, t in stops if i == sel["id"]]; new = sel["id"] not in x.was
            inspect = d.panel("This step", d.stack(d.note("Publication blocked", ". ".join(gaps) + ".", "warn") if gaps else "", d.well(d.txt(f"“{sel['words']}”", ""), d.txt("The exact words it came from")) if sel.get("words") else "", d.note("Taken out", "It stays on the referrals that already have it.", "warn") if sel.get("out") else d.form(f"/workflows/{id}/step/{sel['id']}", *questions(sel, x.branches), save="Save this step", seen=past[-1]["part_id"] if past else 0)),
                d.tag("Nobody has it", "red") if not sel.get("owner") or not sel.get("backup") else d.tag("Taken out") if sel.get("out") else d.tag("New", "warn") if new else d.tag("Changed", "warn") if sel["id"] in x.changed else d.tag("Ours", "cyan"), id="step")
        edit = d.panel("Editing", d.stack(d.between(d.sub("Saved as a draft", f"{last['name']}, {stamp(last['known_at'])}") if last else d.sub("Nothing changed yet", f"{x.body['started_by']} started it {stamp(x.body['started_at'])}"), d.do("Undo", f"/workflows/{id}/step/{sel['id']}/undo") if past and not clash else ""), d.txt(f"Why: {x.body['why']}"),
            d.flex(d.do("Put it back in", f"/workflows/{id}/step/{sel['id']}/in") if sel.get("out") else d.do("Take it out", f"/workflows/{id}/step/{sel['id']}/out") if sel.get("ours") and not clash else "", d.btn("Close the draft", open="drop"), d.btn("Run the cases", U(id, "replay"))))) if may else ""
        need = next((i for i, t in stops if t.startswith("Nobody has it")), None)
        def compare():
            rows = [[x.all[i]["name"] if i in x.all else x.was[i]["name"], steps.LOOK[y], steps.says(x.was[i], y) if i in x.was else "Not there", "Taken out" if x.all[i].get("out") and y == "out" else steps.says(x.all[i], y)] for i in sorted(x.changed) for y in steps.differs(x.was.get(i), x.all[i]) if x.was.get(i) or x.all[i].get(y) is not None or y == "due"]
            return d.table(["Step", "What", "In place now", "In this draft"], rows, empty="They say the same thing.", stacks=True)
        give = d.dialog("owner", "Give it an owner", d.form(f"/workflows/{id}/step/{need}/owner", d.txt(x.all[need]["name"], "strong"), *[d.say(n, t, options=[("", "Choose a job")] + list(steps.DOES), value=x.all[need].get(n) or "", need=True) for n, t in (("owner", "Who has it"), ("backup", "Who's behind them, for when it's late or nobody can tell"))], save="Save")) if need and may else ""
        goto = d.btn("Assign owner", open="owner", tone="primary") if give else d.btn("Choose a version", f"{U(id, 'design')}?step={x.clashes[0]['step']}#step", "primary") if x.clashes else d.btn("Run the cases", U(id, "replay"), "primary") if x.id else d.btn("Start a draft", open="draft", tone="primary") if x.ours else ""
        return k.desk("WF03", d.cols(1.92, 1, j(top, src), j(inspect, edit)), actions=[flow_pick(id, "design"), d.btn("Map view" if view else "List view", U(id, view="" if view else "list", step=a.get("step"))), d.btn(f"Compare with version {n}" if (n := len(versions(x.lib))) else "Compare with FAITH's own", open="compare") if x.id else "", goto], ctx=dict(id=id),
            dialogs=[d.dialog("compare", "This draft and what's in place", compare()) if x.id else "", give, d.dialog("add", "Add a step", d.form(f"/workflows/{id}/step", *questions({}, x.branches), save="Add it")) if may else "", d.dialog("drop", f"Close {x.id}", d.form(f"/workflows/{id}/drop", d.txt("What it said stays on file. Nothing in place changes."), d.say("why", "Why", need=True, maxlength=200), save="Close the draft", tone="danger")) if may else "", d.dialog("draft", "Start a draft of referral intake", draft_form(id)) if x.ours and not x.id else ""])

    def edit(what):
        """One change to a step in an open draft. Nothing here reaches one of FAITH's own steps: those aren't in a draft, so there's nothing to change."""
        def keep(fn):
            def go(id, step=None, **a):
                if not known(id): return k.refuse("A workflow", code=404)
                try:
                    with k.seen() as c:
                        c.execute("select pg_advisory_xact_lock(728)"); x = Draft(k, c, id)
                        if step and step in {s["id"] for s in x.faith} and step not in x.all: k.note(c, "refused", "Changing a step that comes from a rule", flow=id, step=step); g.sid = "WF03"; return k.refuse("Changing a step that comes from a rule", code=403)
                        if not x.id: return k.back("No draft is open. Start one first.", to=U(id))
                        if step and step not in x.all: return k.refuse("A step", code=404)
                        if step and any(b["step"] == step for b in x.clashes): return k.back("Two people changed this one. Choose which to keep first.", to=U(id, step=step) + "#step")
                        said_, s = fn(c, x, id, step, **a); k.note(c, "changed", what, draft=x.id, step=s)
                except adding.Bad as e: return k.back(f"{e}. Nothing was saved.", to=U(id, step=step) + ("#step" if step else ""), again=True)
                except psycopg.errors.InsufficientPrivilege: return k.back("That source was taken back, or the draft was closed. Nothing was saved.", to=U(id))
                return k.back(said_, to=U(id, step=s) + "#step")
            go.__name__ = fn.__name__; go.__module__ = __name__; return go
        return keep
    def put(c, x, s, why):
        if x.shut(s): s = dict(s, piece=None, words=None)          # its words went with the permission
        store.put(c, "workflow-step", f"{x.id}:{s['step']}", {"step": s["step"], **{n: s.get(n) for n in steps.FIELDS}}, why=why)
    def fresh_id(x, s):
        taken = {i for i in x.all} | set(x.latest) | {t["id"] for t in x.faith} | set(x.edits); base = s["step"]; n = 2
        while s["step"] in taken: s["step"] = f"{base}-{n}"; n += 1
        s["order"] = 1 + max([y.get("order") or 0 for y in x.all.values()], default=0); return s
    names = lambda x, but=None: [s["name"] for i, s in x.all.items() if i != but and s.get("name")] + [s["name"] for s in x.faith]
    @k.change("/workflows/<id>/step", writes="workflow-step", only=ROLES)
    @edit("Added a step to a draft")
    def add_step(c, x, id, step):
        s = fresh_id(x, steps.clean(request.form, {}, names(x), x.branches)); put(c, x, s, "Added a step to a draft"); return f"{s['name']} is in the draft.", s["step"]
    @k.change("/workflows/<id>/line/<piece>", writes="workflow-step", only=ROLES)
    @edit("Put a line from a source in a draft")
    def put_line_in(c, x, id, step, piece):
        p = next((p for p in usable(x) if p["key"] == piece), None)
        if not p: raise adding.Bad("That line isn't here, or nobody has said what it is")
        if p["why"]: raise adding.Bad(p["why"])
        if p["used"]: raise adding.Bad("It's in the draft already")
        name = steps.called(p["words"]); src = x.src(p["src"])
        s = fresh_id(x, dict(step=steps.slug(name) or "step", name=name if name.lower() not in {n.lower() for n in names(x)} else f"{name} (2)", asks=p["words"][:300], owner=p["job"] if p.get("job") in steps.DOES else None, amount=p.get("amount"), unit=p.get("unit"), start="referral" if p.get("unit") else None, branch=src.get("branch"), source=f"{src['name']}, page {p['page']}, line {p['line']}", words=p["words"], piece=p["key"]))
        put(c, x, s, "Put a line from a source in a draft"); return "It's in the draft with its exact words. Fill in what the line didn't say.", s["step"]
    @k.change("/workflows/<id>/step/<step>", writes=["workflow-step", "workflow-clash"], only=ROLES)
    @edit("Changed a step in a draft")
    def save_step(c, x, id, step):
        was = x.all[step]; s = steps.clean(request.form, {n: was[n] for n in ("step", "order", "words", "piece") if n in was}, names(x, step), x.branches); past = store.history(c, "workflow-step", f"{x.id}:{step}"); seen = request.form.get("seen", "0"); last = past[-1] if past else None
        if last and str(last["part_id"]) != seen and steps.differs(was, s):
            if last["added_by"] != g.me["person_id"]: store.put(c, "workflow-clash", f"{x.id}:{step}:{len(past)}-{x.now:%d%H%M}-{g.me['person_id']}", dict(step=step, mine=s, theirs=was, name=g.me["name"], their_name=last["name"] or "Somebody", at=x.now.isoformat(timespec="minutes"), chosen=None), why="Two people changed the same step"); return f"{last['name']} changed it while you had it open. Both versions are here, and somebody has to choose.", step
        if not steps.differs(was, s): return "Nothing had changed.", step
        put(c, x, s, "Changed a step in a draft"); return "Saved in the draft." + (" It needs the cases run again, and a fresh yes." if x.runs else ""), step
    @k.change("/workflows/<id>/step/<step>/owner", writes="workflow-step", only=ROLES)
    @edit("Gave a step in a draft an owner")
    def give_owner(c, x, id, step):
        was = x.all[step]; o, b = request.form.get("owner"), request.form.get("backup")
        if o not in steps.DOES or b not in steps.DOES: raise adding.Bad("Choose two jobs that work the referral desk")
        if o == b: raise adding.Bad("The same job can't stand behind itself")
        put(c, x, dict(was, owner=o, backup=b), "Gave a step an owner"); return f"The {o.lower()} has it, and the {b.lower()} is behind them.", step
    @k.change("/workflows/<id>/step/<step>/out", writes="workflow-step", only=ROLES)
    @edit("Took a step out of a draft")
    def step_out(c, x, id, step): put(c, x, dict(x.all[step], out=True), "Took a step out of a draft"); return f"{x.all[step]['name']} is out of the draft." + (" Referrals that already have it keep it." if step in x.was else ""), step
    @k.change("/workflows/<id>/step/<step>/in", writes="workflow-step", only=ROLES)
    @edit("Put a step back in a draft")
    def step_in(c, x, id, step): put(c, x, dict(x.all[step], out=None), "Put a step back in a draft"); return "It's back in.", step
    @k.change("/workflows/<id>/step/<step>/undo", writes="workflow-step", only=ROLES)
    @edit("Undid a change to a draft")
    def undo(c, x, id, step):
        past = store.history(c, "workflow-step", f"{x.id}:{step}"); back = past[-2]["body"] if len(past) > 1 else x.was.get(step) or dict(x.all[step], out=True)
        if not past: raise adding.Bad("There's nothing to undo")
        put(c, x, dict(back, step=step), "Undid a change to a draft"); return "It says what it said before the last change.", step
    @k.change("/workflows/<id>/clash/<path:key>", writes=["workflow-step", "workflow-clash"], only=ROLES)
    def choose(id, key):
        which = request.form.get("which")
        with k.seen() as c:
            c.execute("select pg_advisory_xact_lock(728)"); x = Draft(k, c, id) if known(id) else None; b = x and next((b for b in x.clashes if b["key"] == key), None)
            if not b or which not in ("mine", "theirs"): return k.refuse("Two versions of a step", code=404)
            if which == "mine": put(c, x, dict(b["mine"], step=b["step"]), "Chose between two versions of a step")
            store.put(c, "workflow-clash", key, dict(chosen=which, chosen_by=g.me["name"], chosen_at=x.now.isoformat(timespec="minutes")), why="Chose between two versions of a step"); k.note(c, "changed", "Chose between two versions of a step", draft=x.id, step=b["step"], kept=which)
        return k.back(f"{b['name'] if which == 'mine' else b['their_name']}'s version is in the draft. The other one stays on file.", to=U(id, step=b["step"]) + "#step")

    # ---- WF04, the draft against the cases

    @k.screen("WF04", needs=["workflow-run"], only=ROLES, path="/workflows/<id>/replay", find=find)
    def replay(id):
        if not known(id): return k.refuse("A workflow", code=404)
        a = request.args
        with k.seen() as c: x = Draft(k, c, id); k.note(c, "read", "A workflow's runs", flow=id, draft=x.id)
        data, mark = steps.cases(); run = next((r for r in x.runs if r["key"] == a.get("run")), x.runs[-1] if x.runs else None); got = {r["id"]: r for r in run["cases"]} if run else {}; count = lambda r, v: sum(y["result"] == v for y in r["cases"]); stops = x.stops() if x.id else []
        stale = run and (run["mark"] != x.mark or run["inputs"] != x.inputs); may = bool(x.id) and k.may_write("workflow-run"); yes_may = bool(x.id) and k.may_write("workflow-yes")
        stats = d.stats(("Cases", str(len(data["cases"])), f"Made up. Mark {mark}", "cyan"), ("As it should", f"{count(run, 'passed')} / {len(run['cases'])}" if run else "None yet", "Every part came out right", "mint" if run else ""), ("It didn't", str(count(run, "failed")) if run else "None yet", "Something came out wrong", "red" if run and count(run, "failed") else ""), ("Can't tell", str(count(run, "unclear")) if run else "None yet", "The draft doesn't say enough", "warn" if run and count(run, "unclear") else ""))
        bad = next((r for r in (run["cases"] if run else []) if r["id"] == a.get("case")), None) or next((r for v in ("failed", "unclear") for r in (run["cases"] if run else []) if r["result"] == v), None) or (run["cases"][0] if run else None)
        def came(z):
            r = got.get(z["id"]); t = r and next((y for v in (False, None) for y in r["trace"] if y["ok"] is v), None); return d.u("Not in this run" if run else "Not run yet", "muted") if not r else t["did"] if t else "It did"
        rows = [d.R(el("label", el("input", type="checkbox", name="case", value=z["id"], checked=True, form="run", aria_label=z["name"]), d.sub(z["name"], "A hard case" if z["kind"] in steps.HARD else ""), cls="wf-case"), z["want"], came(z), el("a", d.tag(*RESULT[got[z["id"]]["result"]]), href=U(id, "replay", run=run["key"], case=z["id"]) + "#trace", aria_label=f"{z['name']}: {RESULT[got[z['id']]['result']][0]}") if z["id"] in got else d.tag("Not run", "mute"), on=bool(bad) and bad["id"] == z["id"]) for z in data["cases"]]
        held = ("Held", "red") if not x.good or x.good["result"] != "passed" else ("Run", "mint")
        table = d.flush(f"{run['key']} · {many(len(run['cases']), 'case')}" if run else "The cases", j(el("form", d.csrf(), id="run", method="post", action=f"/workflows/{id}/run") if may else "", d.table(["Case", "What should happen", "What it did", "Result"], rows, stacks=True)), d.tag("In place", "mint") if not x.id else d.tag("Out of date", "red") if stale else d.tag("Held", "red") if held[1] == "red" else d.tag("Passed", "mint"))
        mine = bool({g.me["person_id"], g.me["signed_in"]} & set(x.wrote)); tomorrow = x.today.isoformat()
        if not x.id: go = d.txt("No draft is open, so there's nothing to run. What's in place was run before it went in.")
        elif not x.good: go = d.txt("Run every case on the draft as it is now. A run of only some of them doesn't count." + (" The last run was on an older version of it." if stale else ""))
        elif x.good["result"] != "passed": go = d.txt(f"{x.good['key']} didn't pass, so nobody can say yes to it. Change the draft and run it again.")
        elif stops: go = d.note("Publication blocked", why_not(x, stops), "warn")
        elif not x.yes: go = d.txt("You wrote part of this draft, so somebody else says yes to it.") if mine and yes_may else d.form(f"/workflows/{id}/yes", d.say("note", "What you looked at", need=True, maxlength=300), save="Say yes to this draft", run=x.good["key"]) if yes_may else d.txt("The founder, an administrator or the compliance lead says yes. It can't be somebody who wrote part of it.")
        else: go = d.form(f"/workflows/{id}/publish", d.txt(f"{x.yes['name']} said yes {stamp(x.yes['at'])}: “{x.yes['note']}”"), d.say("starts", "First day it counts", "date", tomorrow, need=True, min=tomorrow), save="Put it in place", ask="It counts for referrals that come in from that day. Put it in place?") if yes_may else d.txt(f"{x.yes['name']} said yes. The founder, an administrator or the compliance lead puts it in place.")
        nxt = d.panel("Next version", d.stack(route(("The cases", x.good["key"] + (" passed" if x.good["result"] == "passed" else " didn't pass") if x.good else "Not run on this draft", "mint" if x.good and x.good["result"] == "passed" else "red" if x.good else "warn"), ("A second person", x.yes["name"] if x.yes else "Nobody yet", "mint" if x.yes else "warn"), ("Where", words_and(sorted({s.get("branch") or "Every branch" for i, s in x.all.items() if i in x.changed}) or ["Every branch"]), "cyan")), go), id="next")
        def trace():
            if not bad: return d.panel("What happened", d.txt("Nothing has been run on this draft yet."), id="trace")
            l = sorted(enumerate(bad["trace"]), key=lambda t: ({False: 0, None: 1, True: 2}[t[1]["ok"]], t[0]))[:6]; first = l[0][1]; ids = {s["name"]: i for i, s in x.all.items()}; step = ids.get(next((y["step"] for _, y in l if y["ok"] is not True and y["step"]), None))
            say = d.note("Fix this", f"{first['step'] or 'The draft'}: {low(first['did'])}. It should be: {low(first['want'])}.", "red" if first["ok"] is False else "warn") if first["ok"] is not True else d.note("It came out right", "Every part was what it should be.", "mint")
            return d.panel("What went wrong" if first["ok"] is not True else "What happened", d.wrap("wf-layers", *[d.wrap("step", el("span", f"{n:02}", cls=f"ad-step {'mint' if y['ok'] else 'warn' if y['ok'] is None else 'red'}"), d.sub(y["did"], " · ".join(t for t in (y["step"], stamp(y["at"]), "" if y["ok"] else f"Should be: {y['want']}") if t))) for n, (_, y) in enumerate(l, 1)], say, d.flex(d.btn("Open the step", U(id, step=step) + "#step") if step else "")), d.tag(bad["name"], RESULT[bad["result"]][1]), id="trace")
        history = d.flush("Every run", d.table(["Run", "Who and when", "As it should", "Counts"], [d.R(r["key"], d.sub(r["name"], stamp(r["at"])), f"{count(r, 'passed')} of {len(r['cases'])}", d.tag("Only some cases", "mute") if not r["whole"] else d.tag("An older draft", "mute") if r["mark"] != x.mark or r["inputs"] != x.inputs else d.tag("Yes", "mint") if r["result"] == "passed" else d.tag("Didn't pass", "red"), href=U(id, "replay", run=r["key"]), on=bool(run) and r["key"] == run["key"]) for r in reversed(x.runs[-10:])], empty="Nobody has run it yet.", stacks=True), many(len(x.runs), "run"))
        seen = d.dialog("cases", "The made-up cases", d.stack(d.txt(data["about"]), *[d.sub(z["name"], f"{z['about']} {z['branch']} branch, {stamp(z['came'])}.") for z in data["cases"]])); two = x.runs[-2:]
        both = d.dialog("runs", "The last two runs", d.stack(d.table(["Case", *[r["key"] for r in two]], [[z["name"], *[d.tag(*RESULT[y["result"]]) if (y := next((y for y in r["cases"] if y["id"] == z["id"]), None)) else d.tag("Not run") for r in two]] for z in data["cases"]]), d.rows([(f"{r['key']} ran on", ", ".join(r["steps"]) or "No step of ours") for r in two]))) if len(two) > 1 else ""
        ran = [d.btn("See the cases", open="cases"), d.btn("Compare runs", open="runs") if both else d.btn("Compare runs", off="There has to be more than one run"), el("button", "Run the picked cases", cls="btn primary", form="run") if may else d.btn("Open the map", U(id), "primary")]
        return k.desk("WF04", d.wrap("fh-pile", stats, d.cols(1.86, 1, j(table, nxt), j(trace(), history))), actions=[flow_pick(id, "replay"), *ran], dialogs=[seen, both], ctx=dict(id=id))

    @k.change("/workflows/<id>/run", writes="workflow-run", only=ROLES)
    def run_cases(id):
        data, _ = steps.cases(); pick = [z["id"] for z in data["cases"] if z["id"] in request.form.getlist("case")]
        with k.seen() as c:
            c.execute("select pg_advisory_xact_lock(728)"); x = Draft(k, c, id) if known(id) else None
            if not x or not x.id: return k.refuse("A draft to run", code=404)
            if not pick: return k.back("Pick at least one case.", to=U(id, "replay"))
            got = steps.replay(list(x.all.values()), list(x.place.values()), x.lib, set(pick)); res = [r["result"] for r in got]; key = f"RUN-{c.execute('select next_number(%s) n', ('RUN-',)).fetchone()['n']}"
            store.put(c, "workflow-run", key, dict(draft=x.id, mark=x.mark, whole=len(pick) == len(data["cases"]), result="failed" if "failed" in res else "unclear" if "unclear" in res else "passed", cases=got, inputs=x.inputs, steps=[s["name"] for s in x.live.values()], versions={**x.inputs["rules"], **{i: r.version for i, r in x.place.items()}}, by=g.me["person_id"], name=g.me["name"], at=x.now.isoformat(timespec="minutes")), why="Ran a draft against the cases"); k.note(c, "changed", "Ran a draft against the cases", draft=x.id, run=key, passed=res.count("passed"), of=len(res))
        return k.back(f"{key}: {res.count('passed')} of {len(res)} came out as they should." + ("" if len(pick) == len(data["cases"]) else " Somebody still has to run every one."), to=U(id, "replay", run=key))
    @k.change("/workflows/<id>/yes", writes="workflow-yes", only=access.APPROVES)
    def say_yes(id):
        to = U(id, "replay") + "#next"; note = steps.tidy(request.form.get("note"))
        try:
            with k.seen() as c:
                c.execute("select pg_advisory_xact_lock(728)"); x = Draft(k, c, id) if known(id) else None
                if not x or not x.id: return k.refuse("A draft to say yes to", code=404)
                if {g.me["person_id"], g.me["signed_in"]} & set(x.wrote): return k.back("You wrote part of this draft, so somebody else has to say yes.", to=to)
                if not note: return k.back("Say what you looked at.", to=to)
                if not x.good or x.good["result"] != "passed" or x.good["key"] != request.form.get("run") or x.stops(): return k.back("The draft isn't ready for a yes. Every case has to come out right on it as it is now.", to=to)
                store.put(c, "workflow-yes", f"{x.good['key']}:{g.me['person_id']}", dict(draft=x.id, mark=x.mark, run=x.good["key"], by=g.me["person_id"], name=g.me["name"], at=x.now.isoformat(timespec="minutes"), note=note), why="Said yes to a draft"); k.note(c, "changed", "Said yes to a draft of a workflow", draft=x.id, run=x.good["key"])
        except psycopg.errors.InsufficientPrivilege: return k.back("The draft changed while you were reading it. Run the cases again.", to=to)
        return k.back("Your yes is on it. One change to the draft and it's gone.", to=to)
    @k.change("/workflows/<id>/publish", writes="workflow-yes", only=access.APPROVES)
    def publish(id):
        to = U(id, "replay") + "#next"; may = g.me["role"] in ("Founder", "Administrator")
        try: day = adding.first_day(request.form)
        except adding.Bad as e: return k.back(f"{e}.", to=to)
        k.fresh(whole=True)          # so the batch can say later whether the first patients stayed the same
        try:
            with k.seen() as c:
                x = Draft(k, c, id) if known(id) else None
                if not x or not x.id: return k.refuse("A draft to put in place", code=404)
                if not x.yes or x.stops(): return k.back("Nobody has said yes to this draft as it is now.", to=to)
                b = c.execute("select publish_steps(%s, %s, %s) b", (x.id, day, Jsonb(adding.standing(c)))).fetchone()["b"]
                k.note(c, "changed", "Put a workflow in place", draft=x.id, batch=b, starts=str(day))
        except psycopg.errors.RaiseException as e: return k.back(told(e) + " Nothing changed.", to=to)
        return k.back(f"It counts for referrals that come in from {words.nice_day(day)}. This is batch {b}, and it can come back out.", to=f"/practice/batches/{b}" if may and k.url("BAT") else "/workflows")

    # ---- A step of ours, done on a referral

    @k.change("/operations/referrals/<rid>/step/<step>", writes="step-work")
    def do_step(rid, step):
        ans, said_ = request.form.get("answer"), steps.tidy(request.form.get("words"), 500); to = (k.url("OP03", referralId=rid) if k.may_open("OP03") else None) or f"/referrals/{rid}/checks"
        if ans not in ("done", "can't tell", "open"): return k.refuse("A step on a referral", code=404)
        try:
            with k.seen() as c:
                intake_lock(c, rid); ref = store.get(c, "referrals", rid); b = own.read(c, rid).get(step) if ref else None
                if not b: return k.refuse("A step on a referral", ref and ref["patient_id"], 404)
                if g.me["role"] not in (b["owner"], b["backup"], "Founder"): return k.refuse("A step somebody else has", ref["patient_id"])
                if b["state"] == "not needed": return k.back("Nobody has to do that one any more.", to=to)
                if not said_: return k.back("Say what you did and what you found." if ans == "done" else "Say why.", to=to, again=True)
                store.put(c, own.WORK, f"{rid}:{step}", dict(step=step, version=b["version"], answer=None if ans == "open" else ans, words=said_, by=g.me["person_id"], name=g.me["name"], at=k.now(c).isoformat(timespec="minutes")), ref["patient_id"], why=f"{b['name']}: {ans}"); k.note(c, "changed", f"A step of ours on a referral: {ans}", ref["patient_id"], referral=rid, step=step)
        except psycopg.errors.InsufficientPrivilege: return k.back("Your job can't do that one.", to=to)
        return k.back({"done": "Done, with your name on it.", "can't tell": f"It's with the {b['backup'].lower()} now, and it still holds what it holds.", "open": "It's open again."}[ans], to=to + "#own")
    def intake_lock(c, rid): c.execute("select pg_advisory_xact_lock(hashtext(%s))", (rid,))
