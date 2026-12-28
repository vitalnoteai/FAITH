"""Where the agency is stuck (BD04), what's causing it and one action for it (BD05), and whether the action worked (BD06). HH-664, HH-665.

Every count here comes from the same rows its list opens to, and no row holds the name of the person who has the work. A leader sees the job, the step, the branch and the count
(HH-666). The one name on these pages is whoever took an action on, because an action nobody's name is on doesn't happen."""
from collections import Counter, defaultdict
from datetime import timedelta
from urllib.parse import quote, urlencode
import psycopg
from flask import g, request
from .. import store
from ..engine.lines import many
from ..engine.stuck import AGAIN, FEW, SEAT, STEPS
from ..rules.dates import day, moment
from ..ui import flow as f
from ..ui.desk import cant_say
from ..ui.html import el, j
from ..words import BRANCHES, nice_day, short_day
from .growth import new
from .partners import bar, clock, ribbon, said, sub

WAYS = {"step": "Step", "branch": "Branch", "discipline": "Discipline", "office": "Referral office", "payer": "Payer", "role": "Who has it"}
APART = {"role": "Who has it", "began": "Where it began", "way": "What's in the way"}
STATE = {"waiting": ("Counting", "cyan"), "worked": ("It worked", "mint"), "came down": ("It came down", "mint"), "didn't": ("It didn't come down", "warn"), "can't tell": ("Can't tell", "violet")}
NEXT = ["Keep doing it", "Look again in two weeks", "Stop, and try something else"]
def share(late, of): return f"{100 * late / of:.0f}% of {many(of, 'patient')}" if of >= FEW and not cant_say() else f"{late} of {many(of, 'patient')}"          # under 20 patients the count stands alone (HH-664)
def rate(x, n): return f"{x} of {n}" + (f", {100 * x / n:.0f}%" if n >= FEW and not cant_say() else "")
def waited(days): return "Less than a day" if not days else many(days, "day")

def tasks_url(branch, **filters):
    return "/flow/lines?" + urlencode({key: value for key, value in {"branch": branch, **filters}.items() if value})

def task_order(x):
    """Sort across all visible branches, including ties at the page boundary."""
    return not x["late"], x["at"] or "9", x["line"]


def routes(app, k):
    def mine(): return BRANCHES if g.me["branch"] in (None, "", "All") else (g.me["branch"],)
    def where(): b = request.args.get("branch"); return b if b in mine() else (mine()[0] if len(mine()) == 1 else "")
    def label(b): return f"{b} branch" if b else "All branches"
    def flow_tabs(on, b):
        pages = (("BD04", "Open tasks"), ("BD05", "Delay patterns"), ("BD06", "Action results"))
        return f.tabs([(s, title, url + (f"?branch={b}" if b else "")) for s, title in pages if (url := k.url(s))], on)
    def branches(b, Q): return f.wrap("actions", *[f.button(x or "All branches", Q(branch=x), "primary" if (b or "") == x else "ghost", aria_current="true" if (b or "") == x else None) for x in ("", *mine())]) if len(mine()) > 1 else ""
    def board(c, b): return [r["body"] for r in store.worked(c, "stuck") if r["body"]["branch"] in ((b,) if b else mine())]
    def lines(rows): return [dict(x, branch=r["branch"]) for r in rows for x in r["lines"]]
    def about(rows):
        """How old the count is and what isn't in it. A leader who can't see that trusts it too much."""
        if not rows: return "No counts available yet."
        out = [f"Counted {clock(min(r['at'] for r in rows))}."]; n = sum(r["not_counted"] for r in rows)
        if any(r["stopped"] for r in rows): out.append(f"The chart hasn't answered since {clock(min(r['stopped'] for r in rows if r['stopped']))}, so anything since then isn't here.")
        if n: out.append(f"Missing data for {many(n, 'patient')}. Counts may be incomplete.")
        return " ".join(out)
    def told(b): return STEPS.get(b, b)

    # ---- BD04

    @k.screen("BD04", needs=["stuck"], path="/flow/bottlenecks")
    def bottlenecks():
        k.fresh(whole=True); b = where(); by = request.args.get("by"); by = by if by in WAYS else "step"; by = "step" if by == "branch" and len(mine()) == 1 else by
        with k.seen() as c: rows = board(c, b); found = [r["body"] for r in store.worked(c, "pattern") if r["body"]["branch"] in ((b,) if b else mine())]; k.note(c, "read", "Where it's stuck", branch=b or "All")
        l = lines(rows); groups = defaultdict(list); [groups[x[by]].append(x) for x in l]; size = {r["branch"]: r["patients"] for r in rows}; total = sum(size.values()); Q = lambda **q: "/flow/bottlenecks?" + urlencode({x: y for x, y in {"branch": b, "by": by, **q}.items() if y})
        late = [x for x in l if x["late"]]; order = list(STEPS) if by == "step" else sorted(groups, key=lambda n: (-sum(x["late"] for x in groups[n]), -len(groups[n]), n)); order = [n for n in order if n in groups]; whole = request.args.get("all") or len(order) <= 8; shown = order if whole else order[:8]
        most = max((n for n in order), key=lambda n: sum(x["late"] for x in groups[n]), default=None); pick = request.args.get("pick"); pick = pick if pick in groups else most; m = groups.get(pick, []); mlate = [x for x in m if x["late"]]; top = max((len(v) for v in groups.values()), default=1)
        def people(n): v = {x["patient"] for x in groups[n]}; return size[n] if by == "branch" else len(v) if by != "step" else total          # against the patients who could have been late here
        def stage(n):
            v = groups[n]; o = sum(x["late"] for x in v); hit = len({x["patient"] for x in v if x["late"]})
            return el("a", el("b", told(n), sub(share(hit, people(n)) + " with overdue work")),
                      f.wrap("bp-track", el("i", style=f"width:{100 * o / top:.2f}%;background:var(--warn)"), el("i", style=f"width:{100 * (len(v) - o) / top:.2f}%;background:var(--cyan)")),
                      el("div", el("strong", len(v)), " open", cls="delay-total"),
                      el("span", f"{o} overdue", cls="warn" if o else "mint"), cls="bp-stage delay-stage",
                      href=Q(pick=n, all=1 if whole and len(order) > 8 else "") + "#task-summary", aria_current="true" if n == pick else None)

        def first(key):
            counts = Counter(x[key] for x in (mlate or m))
            value, n = counts.most_common(1)[0]
            return f"{value} ({n} of {len(mlate or m)})"

        overdue = len(late)
        affected = len({x["patient"] for x in late})
        oldest = min(late, key=task_order, default=None)
        primary = f.button("Review overdue tasks" if late else "View all open tasks", tasks_url(b, late=1 if late else ""), "primary", "arrow") if l else ""
        summary = ribbon(
            ("Overdue tasks", el("a", f"{overdue:,}", href=tasks_url(b, late=1)), "warn" if late else "mint", many(affected, "patient") + " affected"),
            ("All open tasks", el("a", f"{len(l):,}", href=tasks_url(b)), "ink", f"Including {overdue:,} overdue"),
            ("Patients with open tasks", f"{len({x['patient'] for x in l}):,}", "cyan", label(b)),
            ("Longest delay", waited(oldest["days"]) if oldest else "None", "ink", told(oldest["step"]) if oldest else ""))
        ways = el("label", "Group by", el("select", *[el("option", t, value=Q(by=w), selected=w == by)
                    for w, t in WAYS.items() if w != "branch" or len(mine()) > 1], data_go=True), cls="delay-group")
        chart = f.stack(f.between(ways, f.wrap("actions", el("span", el("i"), "Overdue", cls="bp-point warn"), el("span", el("i"), "Not overdue", cls="bp-point cyan"))),
                        sub("Choose a group to see the most overdue task and who handles it."),
                        f.wrap("bp-stages", *[stage(n) for n in shown]), "" if whole else f.button(f"Show all {len(order)} groups", Q(all=1), "ghost"))
        if pick:
            urgent = min(m, key=task_order)
            highlight = f.note("Oldest overdue task" if mlate else "Next open task", urgent["what"], "warn" if mlate else "cyan")
            facts = f.wrap("bp-list", f.row("Due", el("b", urgent["by"] or "No deadline recorded")),
                           f.row("Responsible role", el("b", urgent["role"])), f.row("Branch", el("b", urgent["branch"])))
            selected = dict(by=by, pick=pick)
            open_group = f.button(f"View {len(m):,} open " + ("task" if len(m) == 1 else "tasks"), tasks_url(b, **selected), "secondary" if mlate else "primary")
            open_late = f.button(f"Review {len(mlate):,} overdue", tasks_url(b, late=1, **selected), "primary", "arrow") if mlate else ""
            group = el("details", el("summary", "Common causes and roles"),
                       f.wrap("bp-list", *[f.row(t, el("b", first(key))) for key, t in APART.items() if key != by]), cls="delay-details")
            side = f.card(told(pick), f.stack(highlight, facts, f.wrap("actions", open_late, open_group), group),
                          f.pill(f"{len(mlate)} overdue", "warn" if mlate else "mint"), id="task-summary", tabindex="-1")
        else:
            side = ""
        help_ = f.dialog("counts", "How tasks are counted", f.stack(
            el("p", "One patient can have several open tasks. A task stays open until the record shows what was done. Overdue tasks are included in the open total."),
            el("p", f"The patient count includes each person once per group. Groups under {FEW} patients show counts only."),
            el("p", "Who has it is the role responsible now. Where it began identifies the source of the delay. What's in the way is the current obstacle."), el("p", about(rows))))
        cause = max(found, key=lambda x: x["weight"], default=None)
        pattern = ""
        if cause and k.url("BD05"):
            destination = k.url("BD05") + "?" + urlencode(dict(branch=cause["branch"], pick=cause["branch"] + ":" + cause["measure"]))
            pattern = f.card("Recurring delay", f.detail(cause["says"], f"{rate(cause['bad'], cause['of'])} here compared with {rate(cause['others_bad'], cause['others_of'])} in other branches."),
                             foot=f.button("Review this pattern", destination, "secondary", "arrow"))
        review = f.card("Open work by group", chart, f.button("How to read this", open="counts", tone="ghost", ico="file"))
        body = f.wrap("bp-root delay-board", f.heading("Work delays", f"{label(b)} · {about(rows)}", primary), flow_tabs("BD04", b), branches(b, Q),
                      summary if rows else "",
                      f.split(review, f.stack(side, pattern)) if l else f.card("No open tasks" if rows and not cant_say() else "Counts unavailable", about(rows)))
        return k.flow("BD04", body, dialogs=[help_], title="Work delays")

    @new(k, app, "LNS", "/flow/lines", ["stuck"], "Open tasks", "Review patient tasks in order of their deadlines.", "Each task opens the matching patient need, with its evidence and next steps.", area="Work delays", role="Leaders")
    def behind():
        k.fresh(whole=True); b = where(); a = request.args; by = a.get("by") if a.get("by") in (*WAYS, *APART) else ""; pick, late = a.get("pick", ""), a.get("late") == "1"
        with k.seen() as c:
            rows = board(c, b)
            group = [x for x in lines(rows) if not by or x[by] == pick]
            tasks = sorted((x for x in group if x["late"] or not late), key=task_order)
            at = page_number(a.get("page"), len(tasks))
            shown = tasks[(at - 1) * PAGE:at * PAGE]
            names = who(c, {x["patient"] for x in shown})
            k.note(c, "read", "The patients behind a count", branch=b or "All", counted=" ".join(x for x in (by, pick, "late" if late else "") if x) or "Every line", count=len(tasks))
        filters = dict(by=by, pick=pick if by else "")
        back = "/flow/bottlenecks?" + urlencode({key: value for key, value in dict(branch=b, **filters).items() if value}) if by in WAYS or not by else "/flow/causes?" + urlencode(dict(branch=b))
        toggle = f.wrap("actions", *[f.button(title, tasks_url(b, late=1 if selected else "", **filters), "primary" if selected == late else "secondary",
                        aria_current="true" if selected == late else None) for selected, title in ((True, f"Overdue ({sum(x['late'] for x in group):,})"), (False, f"All open ({len(group):,})"))])
        heading = "Overdue tasks" if late else "Open tasks"
        context = " · ".join(filter(None, (label(b), told(pick) if by and group else "", many(len({x['patient'] for x in tasks}), "patient"))))
        return k.flow("LNS", f.wrap("bp-root delay-board", f.heading(heading, context, f.button("Back to work delays" if by in WAYS or not by else "Back to patterns", back)),
                      toggle, sub("Overdue tasks come first, oldest deadline first. Select a task to review the patient record."),
                      listing(k, shown, names, at, len(tasks), b, late, filters), sub(about(rows))), title=heading)

    # ---- BD05

    def seats(c, b):
        """Who could take an action on: whoever runs a desk in this branch or for the whole agency. No nurse, therapist or aide, because this is about how the work runs."""
        return [(r["person_id"], f"{r['name']}, {r['role']}") for r in c.execute("select person_id, name, role from person where kind = 'person' and role = any(%s) and (branch = %s or branch is null or branch = 'All') order by (role <> %s), role, name", (sorted({*SEAT.values(), "Director of nursing", "Administrator", "Quality lead"}), b, ""))]
    def named(c, i): r = i and c.execute("select name, role from person where person_id = %s", (i,)).fetchone(); return (r["name"], r["role"]) if r else ("Nobody yet", "")

    @k.screen("BD05", needs=["pattern"], path="/flow/causes")
    def causes():
        k.fresh(whole=True); b = where(); Q = lambda **q: "/flow/causes?" + urlencode({x: y for x, y in {"branch": b, **q}.items() if y})
        with k.seen() as c:
            rows = board(c, b); found = sorted((r["body"] for r in store.worked(c, "pattern") if r["body"]["branch"] in ((b,) if b else mine())), key=lambda x: -x["weight"]); acts = [{"key": r["key"], **r["body"]} for r in store.find(c, "leader-action") if r["body"]["branch"] in ((b,) if b else mine())]; checks = {r["key"]: r["body"] for r in store.worked(c, "action-check")}; people = [r["body"] for r in store.worked(c, "pattern-count") if r["body"]["branch"] in ((b,) if b else mine())]
            pick = request.args.get("pick"); x = next((x for x in found if f"{x['branch']}:{x['measure']}" == pick), found[0] if found else None); crew = seats(c, x["branch"]) if x else []; now = k.now(c); k.note(c, "read", "What's causing it", branch=b or "All")
        l = [y for y in lines(rows) if y["late"]]; why = defaultdict(list); [why[y["way"]].append(y) for y in l]; top = sorted(why.items(), key=lambda t: (-len(t[1]), t[0]))[:6]; most = max((len(v) for _, v in top), default=1)
        reason = lambda t, v: f.wrap("bp-reason", f.between(el("a", el("b", t if t != "Nothing" else "No reason recorded"), href="/flow/lines?" + urlencode({y: z for y, z in {"branch": b, "by": "way", "pick": t, "late": 1}.items() if z})), sub(f"{len(v)} overdue")), (f.wrap("bp-slots", *[el("i", cls="warn") for _ in v], aria_hidden="true") if len(v) <= 16 else bar(len(v), most, "warn")))
        waiting = f.card("What's in the way", f.stack(f.wrap("bp-reasons", *[reason(*t) for t in top]) if top else "No overdue tasks in the available records.", ""), f.pill(f"{len(l)} overdue", "warn" if l else "mint"), sub("Choose a reason to see the overdue tasks it affects."))
        did = next((y for y in acts if x and y["measure"] == x["measure"] and y["branch"] == x["branch"] and not y.get("decided_at")), None)
        def one(y, on): return el("a", f.detail(y["says"], f"{rate(y['bad'], y['of'])}, against {rate(y['others_bad'], y['others_of'])} everywhere else"), href=Q(pick=f"{y['branch']}:{y['measure']}") + "#delay-action", cls="bp-stage", aria_current="true" if on else None, style="grid-template-columns:1fr")
        cause = f.card("What stands out", f.stack(*[one(y, y is x) for y in found]) if found else f.note("Nothing stands out", "No recurring pattern met the comparison criteria for these branches.", "mint"), "", sub(f"Select a 90-day pattern to review the records and the suggested action."))
        leads = f.card("Related findings", f.stack(*[f.detail(y["says"], f"{rate(y['bad'], y['of'])}. Check whether the same change could address both.") for y in x["leads"]])) if x and x["leads"] else ""
        counted = lambda y: el("a", rate(y["bad"], y["of"]), href=f"/measures/{y['measure']}/patients?branch={y['branch']}&only=wrong")
        if not x:
            act = f.card("Review individual tasks", "You can still review open work when no recurring pattern is visible.",
                         foot=f.button("View overdue tasks" if l else "View open tasks", tasks_url(b, late=1 if l else ""), "primary", "arrow"))
        else:
            again = (now.date() + timedelta(AGAIN)).isoformat(); mine_ = [p for p in crew if p[1].endswith(", " + x["role"])]
            facts = f.wrap("bp-list", f.row("Affected records", counted(x)), f.row("Other branches", el("b", rate(x["others_bad"], x["others_of"]))), f.row("Review date", el("b", short_day(did["again_on"]) if did else f"{short_day(again)} (suggested)")))
            if did:
                instruction = f.note("Assigned " + short_day(did["agreed_at"]), "Next review on " + short_day(did["again_on"]) + ".", "mint")
                action = f.button("View action results", k.url("BD06") + "?action=" + quote(did["key"]), "secondary", "arrow")
            elif k.may_write("leader-action"):
                instruction = f.note("Review before assigning", "Check the affected records. You can edit the action, choose an owner and set a review date.")
                action = f.button("Assign action", open="agree", tone="primary", ico="plus")
            else:
                instruction = f.note("Read only", "Ask a branch lead to assign this action.")
                action = ""
            description = (did["what"].rstrip(". ") + f". Assigned to {did['owner_name']}.") if did else x["act"] + "."
            act = f.card("Assigned action" if did else "Suggested action", f.stack(f.detail(x["says"], description), facts, instruction),
                         foot=action, id="delay-action", tabindex="-1")
        old = [y for y in acts if y is not did]; last = max(old, key=lambda y: y["agreed_at"], default=None)
        prior = f.card("Previous action", f.detail(last["what"], f"{last['owner_name']} · agreed {short_day(last['agreed_at'])}. " + (checks.get(last["key"]) or {}).get("words", "")), f.pill(*STATE[checks[last["key"]]["state"]]) if last["key"] in checks else "", f.button("View results", k.url("BD06") + "?action=" + quote(last["key"]), "secondary", "arrow")) if last else ""
        quiet = f.card("Late work, by step", f.stack(*[f.row(f"{y['branch']}, {told(y['step']).lower()}", el("b", f"{y['count']} late")) for y in people]), "", sub("This is work that keeps running late in somebody's own record. The person hears first, then whoever they answer to two business days later. You see the step and the count.")) if people else ""
        box = f.dialog("agree", "Assign action", f.form(f"/flow/actions/{quote(x['branch'])}/{x['measure']}", f.say("what", "What will change", rows=2, value=x["act"], need=True), f.say("owner", "Assign to", options=[("", "Choose an owner"), *mine_, *[p for p in crew if p not in mine_]], need=True, value=mine_[0][0] if len(mine_) == 1 else ""), f.say("again", "Review date", kind="date", value=again, need=True, hint="Choose a future date within 90 days."), save="Assign action")) if x and not did and k.may_write("leader-action") else ""
        head = f.button("Review selected pattern", "#delay-action", "secondary", "arrow") if x else ""
        return k.flow("BD05", f.wrap("bp-root delay-board", f.heading("Delay patterns", f"{label(b)} · {clock(now)}", head), flow_tabs("BD05", b), branches(b, Q), f.split(f.stack(cause, waiting), f.stack(act, leads, prior, quiet))), dialogs=[box] if box else [], title="Delay patterns")

    @k.change("/flow/actions/<branch>/<measure>", writes="leader-action")
    def agree(branch, measure):
        k.fresh(whole=True); what, owner, again = said("what"), said("owner", 40), said("again", 10)
        with k.seen() as c:
            x = next((r["body"] for r in store.worked(c, "pattern", key=f"{branch}:{measure}")), None); now = k.now(c)
            if not x or branch not in mine(): return k.refuse("An action for something that doesn't stand out", None, 404)
            if owner not in dict(seats(c, branch)) or not what: return k.back("Say what changes and who has it.", again=True)
            try: ok = now.date() < day(again) <= now.date() + timedelta(90)
            except ValueError: ok = False
            if not ok: return k.back("Pick a day in the next three months to count again.", again=True)
            if any(not r["body"].get("decided_at") for r in store.find(c, "leader-action", measure=measure, branch=branch)): return k.back("Somebody already has this one.")
            name, role = named(c, owner); key = store.new_key("leader-action")
            try:
                with c.transaction(): store.put(c, "leader-action", key, dict(measure=measure, branch=branch, says=x["says"], what=what, owner=owner, owner_name=name, owner_role=role, again_on=again, agreed_at=now.isoformat(timespec="minutes"), agreed_by=g.me["person_id"], saw=dict(bad=x["bad"], of=x["of"], others_bad=x["others_bad"], others_of=x["others_of"])), None, branch, why="Agreed to an action")
            except psycopg.errors.InsufficientPrivilege: return k.refuse("An action for another branch")
            k.note(c, "changed", "Agreed to an action", about=x["says"], owner=name, again=again)
        return k.back(f"{name} has it. We count again {short_day(again)}.", to=k.url("BD06") + "?action=" + quote(key))

    # ---- BD06

    @k.screen("BD06", needs=["leader-action"], path="/flow/results")
    def results():
        k.fresh(whole=True); b = where()
        with k.seen() as c: acts = sorted(({"key": r["key"], **r["body"]} for r in store.find(c, "leader-action") if r["body"]["branch"] in ((b,) if b else mine())), key=lambda y: y["agreed_at"], reverse=True); checks = {r["key"]: r["body"] for r in store.worked(c, "action-check")}; now = k.now(c); k.note(c, "read", "Whether an action worked", branch=b or "All")
        y = next((y for y in acts if y["key"] == request.args.get("action")), acts[0] if acts else None); x = y and checks.get(y["key"])
        if not x:
            empty = f.card("Results pending" if y else "No actions assigned", f.stack(
                "The record is still being checked." if y else "Select a recurring delay and assign an action to compare the results before and after the change.",
                f.button("Review delay patterns", k.url("BD05") + ("?branch=" + b if b else ""), "primary", "arrow")))
            return k.flow("BD06", f.wrap("bp-root delay-board", f.heading("Action results", label(b)), flow_tabs("BD06", b), empty), title="Action results")
        (x0, n0), (x1, n1) = x["before"], x["since"]; word, tone = STATE[x["state"]]; on = day(y["agreed_at"]); start = on - timedelta(AGAIN - 1); show = lambda t, s, v, n, c_: f.wrap("bp-period", f.between(f.detail(t, s), el("b", f"{100 * v / n:.0f}%" if n >= FEW and not cant_say() else f"{v} of {n}" if n else "None yet", cls=f"big {c_}")), bar(v, n, c_ if c_ != "muted" else "muted"))
        left = f.card("Before and after the action", f.stack(show(f"Before · {short_day(start)} to {short_day(on)}", f"{x0} of {n0} went wrong", x0, n0, "muted"), show(f"Since · {short_day(on + timedelta(1))} to {short_day(min(day(y['again_on']), now.date()))}" if now.date() > on else "Since · nothing yet", f"{x1} of {n1} went wrong" if n1 else "Nothing has come up to count", x1, n1, "muted" if not n1 else "mint" if n0 and x1 / n1 < x0 / n0 else "warn"), f.note(word, x["words"], "mint" if tone == "mint" else "warn" if tone == "warn" else "cyan")), f.pill(word, tone), f.button("View current records", f"/measures/{y['measure']}/patients?branch={y['branch']}", "ghost", "chart"))
        changed = f.card("Assigned action", f.detail(f"{y['owner_name']} · {y['owner_role']}", y["what"]))
        numbers = f.card("90-day comparison", f.wrap("bp-list", f.row("At assignment", el("b", rate(y["saw"]["bad"], y["saw"]["of"]))), f.row("Other branches at assignment", el("b", rate(y["saw"]["others_bad"], y["saw"]["others_of"]))), f.row("The last 90 days now", el("b", rate(*x["now"]))), f.row("Review date", el("b", short_day(y["again_on"])))))
        done = y.get("decided_at"); due = now.date() >= day(y["again_on"])
        next_ = f.card("What's next", f.stack(f.detail(y["next"], f"Decided {short_day(done)}. {y.get('why_next') or ''}") if done else f.detail(f"{y['owner_name']} · {short_day(y['again_on'])}", "Look at the count and decide whether to keep going."), f.note("Two counts don't prove it", "Something else may have changed in the same weeks. Look at who was out and how many patients came in before you give it the credit.", "warn")), f.pill("Decided" if done else "Ready to decide" if due else "Not yet", "mint" if done else "violet"), f.button("Decide what's next", open="next", tone="primary", ico="check") if due and not done and k.may_write("leader-action") else f.button("Back to work delays", k.url("BD04") + ("?branch=" + b if b else ""), "secondary", "arrow"))
        rest = f.card("Every action", f.stack(*[el("a", f.between(f.detail(z["what"], f"{z['branch']} · {z['owner_name']} · agreed {short_day(z['agreed_at'])}"), f.pill(*STATE[checks[z["key"]]["state"]]) if z["key"] in checks else ""), href="/flow/results?" + urlencode({k_: v for k_, v in {"branch": b, "action": z["key"]}.items() if v}), cls="bp-stage", aria_current="true" if z is y else None, style="grid-template-columns:1fr") for z in acts])) if len(acts) > 1 else ""
        box = f.dialog("next", "Decide what's next", f.form(f"/flow/results/{quote(y['key'])}/next", f.say("next", "What happens now", options=[("", "Pick one"), *[(n, n) for n in NEXT]], need=True), f.say("why", "Why", rows=2), save="Save")) if due and not done and k.may_write("leader-action") else ""
        return k.flow("BD06", f.wrap("bp-root delay-board", f.heading("Action results", f"{y['branch']} branch · {y['says']}"), flow_tabs("BD06", b), f.split(f.stack(left, changed), f.stack(numbers, next_, rest))), dialogs=[box] if box else [], title="Action results")

    @k.change("/flow/results/<key>/next", writes="leader-action")
    def decide(key):
        n, why = said("next", 60), said("why")
        with k.seen() as c:
            y = store.get(c, "leader-action", key); now = k.now(c)
            if not y or y["branch"] not in mine(): return k.refuse("An action that isn't there", None, 404)
            if n not in NEXT: return k.back("Pick what happens now.", again=True)
            new_ = dict(again_on=(now.date() + timedelta(AGAIN)).isoformat()) if n == NEXT[1] else dict(next=n, why_next=why, decided_at=now.isoformat(timespec="minutes"), decided_by=g.me["person_id"])
            store.put(c, "leader-action", key, new_, None, y["branch"], why="Decided what's next"); k.note(c, "changed", "Decided what's next for an action", about=y["says"], now=n)
        return k.back("We count again " + short_day(new_["again_on"]) + "." if n == NEXT[1] else "Saved.", to="/flow/results?action=" + quote(key))

def who(c, pids): return {r["patient_id"]: r["n"] for r in c.execute("select patient_id, (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients' and patient_id = any(%s)", (list(pids),))}
PAGE = 50
def page_number(value, total):
    value = str(value or "")
    at = int(value) if value.isascii() and value.isdigit() and len(value) <= 9 else 1
    return max(1, min(at, (total + PAGE - 1) // PAGE))

def listing(k, shown, names, at, total, branch, late, filters):
    """A filtered task keeps its own identity all the way into the chart."""
    def one(x):
        url = k.url("CN01", patientId=x["patient"])
        link = url + "?" + urlencode(dict(line=x["line"], open=1)) if url else k.url("CL01", patientId=x["patient"])
        state = ("Overdue today" if not x["days"] else f"{many(x['days'], 'day')} overdue") if x["late"] else "Open"
        return el("a" if link else "div",
                  f.detail(names.get(x["patient"], x["patient"]), f"{x['branch']} · {STEPS.get(x['step'], x['step'])}"),
                  f.detail(x["what"], x["by"] or "No deadline recorded"),
                  f.detail(x["role"], x["way"] if x["way"] != "Nothing" else ""),
                  f.wrap("delay-status", f.pill(state, "warn" if x["late"] else "cyan"), el("b", "Review task" if url else "Open chart") if link else ""),
                  href=link, cls="delay-task")
    def go(n): return tasks_url(branch, late=1 if late else "", page=n, **filters)
    more = f.wrap("actions", f.button("Previous", go(at - 1), "ghost") if at > 1 else "", sub(f"{(at - 1) * PAGE + 1:,} to {min(at * PAGE, total):,} of {total:,}"), f.button("Next", go(at + 1), "ghost") if at * PAGE < total else "")
    empty = "Some records could not be loaded. Check the source before deciding there is no work." if cant_say() else "No overdue tasks in this group. Select All open to see upcoming tasks." if late else "No open tasks in this group."
    return f.card("", f.stack(*map(one, shown), more) if shown else empty)
