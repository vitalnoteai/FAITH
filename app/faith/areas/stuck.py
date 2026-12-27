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
from ..engine.measures import LIVE
from ..engine.stuck import AGAIN, FEW, SEAT, STEPS
from ..rules.dates import day, moment
from ..ui import flow as f
from ..ui.desk import cant_say
from ..ui.html import el, j
from ..words import BRANCHES, nice_day, short_day
from .growth import new
from .partners import bar, clock, plain, ribbon, said, sub

WAYS = {"step": "Step", "branch": "Branch", "discipline": "Discipline", "office": "Referral office", "payer": "Payer", "role": "Who has it"}
APART = {"role": "Who has it", "began": "Where it began", "way": "What's in the way"}
STATE = {"waiting": ("Counting", "cyan"), "worked": ("It worked", "mint"), "came down": ("It came down", "mint"), "didn't": ("It didn't come down", "warn"), "can't tell": ("Can't tell", "violet")}
NEXT = ["Keep doing it", "Look again in two weeks", "Stop, and try something else"]
def share(late, of): return f"{100 * late / of:.0f}% of {many(of, 'patient')}" if of >= FEW and not cant_say() else f"{late} of {many(of, 'patient')}"          # under 20 patients the count stands alone (HH-664)
def rate(x, n): return f"{x} of {n}" + (f", {100 * x / n:.0f}%" if n >= FEW and not cant_say() else "")
def waited(days): return "Nothing is late" if not days else "Since yesterday" if days == 1 else f"{days} days"

def routes(app, k):
    def mine(): return BRANCHES if g.me["branch"] in (None, "", "All") else (g.me["branch"],)
    def where(): b = request.args.get("branch"); return b if b in mine() else (mine()[0] if len(mine()) == 1 else "")
    def label(b): return f"{b} branch" if b else "All branches"
    def flow_tabs(on, b): return f.tabs([(s, t, k.url(s) + (f"?branch={b}" if b else "")) for s, t in (("BD04", "Bottlenecks"), ("BD05", "Causes"), ("BD06", "Results"))], on)
    def branches(b, Q): return f.wrap("actions", *[f.button(x or "All branches", Q(branch=x), "primary" if (b or "") == x else "ghost", aria_current="true" if (b or "") == x else None) for x in ("", *mine())]) if len(mine()) > 1 else ""
    def board(c, b): return [r["body"] for r in store.worked(c, "stuck") if r["body"]["branch"] in ((b,) if b else mine())]
    def lines(rows): return [dict(x, branch=r["branch"]) for r in rows for x in r["lines"]]
    def about(rows):
        """How old the count is and what isn't in it. A leader who can't see that trusts it too much."""
        out = [f"Counted {clock(min(r['at'] for r in rows))}."] if rows else ["Nothing has been counted yet."]; n = sum(r["not_counted"] for r in rows)
        if any(r["stopped"] for r in rows): out.append(f"The chart hasn't answered since {clock(min(r['stopped'] for r in rows if r['stopped']))}, so anything since then isn't here.")
        out.append(f"{many(n, 'patient')} couldn't be worked out, so their lines aren't in it." if n else "Every patient is in it."); return " ".join(out)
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
            return el("a", el("b", told(n), sub(share(hit, people(n)) + " late")), f.wrap("bp-track", el("i", style=f"width:{100 * o / top:.2f}%;background:var(--warn)"), el("i", style=f"width:{100 * (len(v) - o) / top:.2f}%;background:var(--cyan)")), el("strong", len(v)), el("span", f"{o} late", cls="warn" if o else "mint"), cls="bp-stage", href=Q(pick=n), aria_current="true" if n == pick else None)
        def first(key): t = Counter(x[key] for x in (mlate or m)); n = sum(t.values()); w, x = t.most_common(1)[0] if t else ("Nothing", 0); return f"{w}, {x} of {n}" if t else "Nothing"
        oldest = max(late, key=lambda x: x["days"], default=None); worst = max(STEPS, key=lambda s: sum(x["late"] for x in l if x["step"] == s)) if late else None; n_worst = sum(x["late"] and x["step"] == worst for x in l); L = lambda t, tone="", **q: el("a", t, href="/flow/lines?" + urlencode({x: y for x, y in {"branch": b, **q}.items() if y}), cls=tone or None)
        top_row = ribbon(("Open lines", L(f"{len(l):,}"), "ink", f"For {many(len({x['patient'] for x in l}), 'patient')}"), ("Late", L(len(late), late=1), "warn" if late else "mint", share(len({x["patient"] for x in late}), total)),
            (told(worst) if worst else "Nothing is late", L(f"{n_worst} of {len(late)}", late=1, by="step", pick=worst) if worst else "0", "warn" if worst else "mint", "Late, more than any other step" if worst else ""), ("Longest wait", waited(oldest["days"]) if oldest else "None", "cyan", oldest["what"] if oldest else ""))
        ways = f.wrap("actions", *[f.button(t, Q(by=w, pick=""), "primary" if w == by else "ghost", aria_current="true" if w == by else None) for w, t in WAYS.items() if w != "branch" or len(mine()) > 1])
        chart = f.stack(ways, f.wrap("actions", el("span", el("i"), "Late", cls="bp-point warn"), el("span", el("i"), "Within time", cls="bp-point cyan")), f.wrap("bp-stages", *[stage(n) for n in shown]), "" if whole else f.button(f"All {len(order)}", Q(all=1), "ghost"))
        cause = max(found, key=lambda x: x["weight"], default=None)
        side = f.card(told(pick) if pick else "Nothing is open", f.stack(f.note("What to look at first" if mlate else "On track", (max(mlate, key=lambda x: x["days"])["what"] + ", " + waited(max(x["days"] for x in mlate)).lower() + " late.") if mlate else "Nothing here is past its time.", "warn" if mlate else "mint"),
            f.wrap("bp-list", f.row("Open", L(len(m), by=by, pick=pick)), f.row("Late", L(len(mlate), by=by, pick=pick, late=1)), f.row("Longest wait", el("b", waited(max((x["days"] for x in mlate), default=0)))), *[f.row(t, el("b", first(key))) for key, t in APART.items() if key != by])), f.pill(f"{len(mlate)} late", "warn" if mlate else "mint"),
            j(f.button("See the patients", "/flow/lines?" + urlencode({x: y for x, y in {"branch": b, "by": by, "pick": pick, "late": 1 if mlate else ""}.items() if y}), "secondary", "arrow"), f.button("See causes", k.url("BD05") + (f"?branch={b}" if b else ""), "ghost", "chart") if k.url("BD05") else "")) if pick else f.card("Nothing is open", "Every line is closed.")
        how = f.dialog("counts", "How the counts work", f.stack(el("p", "Each line is one thing one patient needs, counted once. It's late when it's past the day it was due. It closes when the record shows it was done, and nobody can tick it off."), el("p", f"The share is the number of patients with something late, against every patient here. Under {FEW} patients there's no share, because one patient would move it too far."),
            el("p", "Who has it, where it began and what's in the way are counted apart. They're usually three different people. You see the job that has the work here. The person's name is on the patient's own page, for the people who take care of that patient."), el("p", about(rows))))
        body = f.wrap("bp-root", f.heading("Where it's stuck", f"{label(b)} · {clock(rows[0]['at']) if rows else ''}", f.button("What's causing it", k.url("BD05") + (f"?branch={b}" if b else ""), "primary", "arrow") if k.url("BD05") else ""), flow_tabs("BD04", b), branches(b, Q), f.note(cause["says"] + ".", f"{rate(cause['bad'], cause['of'])}. Everywhere else it's {rate(cause['others_bad'], cause['others_of'])}.", "warn") if cause else "", top_row,
            f.split(f.card("By " + WAYS[by].lower(), chart, f"{len(l):,} lines", j(f.button("How the counts work", open="counts", tone="ghost", ico="file"), sub(about(rows)))), f.wrap("bp-summary", side)))
        return k.flow("BD04", body, dialogs=[how])

    @new(k, app, "LNS", "/flow/lines", ["stuck"], "The patients behind the count", "Every line that made the number you clicked, with the patient it belongs to.", "The list and the number come from the same rows, so they always match.", area="Agency flow", role="Leaders")
    def behind():
        k.fresh(whole=True); b = where(); a = request.args; by = a.get("by") if a.get("by") in (*WAYS, *APART) else ""; pick, late = a.get("pick", ""), a.get("late") == "1"
        with k.seen() as c:
            rows = board(c, b); l = [x for x in lines(rows) if (not by or x[by] == pick) and (x["late"] or not late)]; names = who(c, {x["patient"] for x in l}); k.note(c, "read", "The patients behind a count", branch=b or "All", counted=" ".join(x for x in (by, pick, "late" if late else "") if x) or "Every line", count=len(l))
        return k.flow("LNS", f.wrap("bp-root", f.heading(f"{len(l):,} {'late ' if late else ''}{'line' if len(l) == 1 else 'lines'}", f"{told(pick) if by else 'Everything open'} · {label(b)} · {many(len({x['patient'] for x in l}), 'patient')}", f.button("Back to the counts", "/flow/bottlenecks?" + urlencode({x: y for x, y in {"branch": b, "by": by if by in WAYS else "", "pick": pick}.items() if y}), "secondary", "arrow")), listing(k, l, names, a, "/flow/lines"), sub(about(rows))))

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
        l = [y for y in lines(rows) if y["late"]]; why = defaultdict(list); [why[y["way"]].append(y) for y in l]; top = sorted(why.items(), key=lambda t: (-len(t[1]), t[0]))[:6]; most = max((len(v) for _, v in top), default=1); open_ = [y for y in lines(rows) if not y["late"]]
        reason = lambda t, v: f.wrap("bp-reason", f.between(el("a", el("b", t), href="/flow/lines?" + urlencode({y: z for y, z in {"branch": b, "by": "way", "pick": t, "late": 1}.items() if z})), sub(f"{len(v)} late")), (f.wrap("bp-slots", *[el("i", cls="warn") for _ in v], aria_hidden="true") if len(v) <= 16 else bar(len(v), most, "warn")))
        waiting = f.card("What's in the way", f.stack(f.wrap("bp-reasons", *[reason(*t) for t in top]) if top else "Nothing is late.", ""), f.pill(f"{len(l)} late", "warn" if l else "mint"), sub("Each late line has one thing in its way. This is what's stopping the work today. What started it is under What stands out."))
        did = next((y for y in acts if x and y["measure"] == x["measure"] and y["branch"] == x["branch"] and not y.get("decided_at")), None)
        def one(y, on): return el("a", f.detail(y["says"], f"{rate(y['bad'], y['of'])}, against {rate(y['others_bad'], y['others_of'])} everywhere else"), href=Q(pick=f"{y['branch']}:{y['measure']}"), cls="bp-stage", aria_current="true" if on else None, style="grid-template-columns:1fr")
        cause = f.card("What stands out", f.stack(*[one(y, y is x) for y in found]) if found else f.note("Nothing stands out", "No branch has more trouble with one thing than luck would give it.", "mint"), "", sub(f"A branch stands out when it goes wrong at least half again as often as everywhere else, five times or more, in the last 90 days, and chance doesn't explain it."))
        leads = f.card("What it leads to", f.stack(*[f.detail(y["says"], f"{rate(y['bad'], y['of'])}. This starts with the same thing, so fix that first.") for y in x["leads"]])) if x and x["leads"] else ""
        counted = lambda y: el("a", rate(y["bad"], y["of"]), href=f"/measures/{y['measure']}/patients?branch={y['branch']}")
        if not x: act = f.card("One action", "There's nothing to act on. The counts are still on the first tab.")
        else:
            m = LIVE[x["measure"]]; again = (now.date() + timedelta(AGAIN)).isoformat(); mine_ = [p for p in crew if p[1].endswith(", " + x["role"])]
            facts = f.wrap("bp-list", f.row("Went wrong", counted(x)), f.row("Everywhere else", el("b", rate(x["others_bad"], x["others_of"]))), f.row("Counted again", el("b", short_day(did["again_on"]) if did else f"{short_day(again)}, two weeks on")))
            act = f.card("One action", f.stack(f.detail(x["says"] + ".", (did["what"].rstrip(". ") + f". {did['owner_name']} has it.") if did else x["act"] + "."), facts, f.note("It's only a suggestion", "Nothing changes until a person takes it on. If something else is behind it, write that instead.", "cyan") if not did else f.note("Agreed " + short_day(did["agreed_at"]), "The same count runs again " + short_day(did["again_on"]) + ".", "mint")),
                f.pill("Agreed" if did else "Suggested", "mint" if did else "violet"), f.button("Give it to somebody", open="agree", tone="primary", ico="plus") if k.may_write("leader-action") and not did else f.button("See how it's going", k.url("BD06") + "?action=" + quote(did["key"]), "secondary", "arrow") if did else "")
        old = [y for y in acts if y is not did]; last = max(old, key=lambda y: y["agreed_at"], default=None)
        prior = f.card("The last one", f.detail(last["what"], f"{last['owner_name']} · agreed {short_day(last['agreed_at'])}. " + (checks.get(last["key"]) or {}).get("words", "")), f.pill(*STATE[checks[last["key"]]["state"]]) if last["key"] in checks else "", f.button("Did it help?", k.url("BD06") + "?action=" + quote(last["key"]), "secondary", "arrow")) if last else ""
        quiet = f.card("Late work, by step", f.stack(*[f.row(f"{y['branch']}, {told(y['step']).lower()}", el("b", f"{y['count']} late")) for y in people]), "", sub("This is work that keeps running late in somebody's own record. The person hears first, then whoever they answer to two business days later. You see the step and the count.")) if people else ""
        box = f.dialog("agree", "Give it to somebody", f.form(f"/flow/actions/{quote(x['branch'])}/{x['measure']}", f.say("what", "What will change", rows=2, value=x["act"], need=True), f.say("owner", "Who has it", options=[("", "Pick one"), *mine_, *[p for p in crew if p not in mine_]], need=True, value=mine_[0][0] if len(mine_) == 1 else ""), f.say("again", "Count again on", kind="date", value=again, need=True, hint="Two weeks gives it enough time to show."), save="Agree to it")) if x and not did else ""
        head = f.button("Give it to somebody", open="agree", tone="primary", ico="plus") if x and not did and k.may_write("leader-action") else f.button("How it's going", k.url("BD06") + "?action=" + quote(did["key"]), "primary", "arrow") if did else ""
        return k.flow("BD05", f.wrap("bp-root", f.heading("What's causing it", f"{label(b)} · {clock(now)}", head), flow_tabs("BD05", b), branches(b, Q), f.split(f.stack(cause, waiting), f.stack(act, leads, prior, quiet))), dialogs=[box] if box else [])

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
        if not x: return k.flow("BD06", f.wrap("bp-root", f.heading("Did it help?", label(b)), flow_tabs("BD06", b), f.card("Nothing to look at yet", f.stack("When somebody takes on an action, the same count from before and after shows here.", f.button("What's causing it", k.url("BD05"), "secondary", "arrow")))))
        m = LIVE[y["measure"]]; (x0, n0), (x1, n1) = x["before"], x["since"]; word, tone = STATE[x["state"]]; on = day(y["agreed_at"]); start = on - timedelta(AGAIN - 1); show = lambda t, s, v, n, c_: f.wrap("bp-period", f.between(f.detail(t, s), el("a", f"{100 * v / n:.0f}%" if n >= FEW else f"{v} of {n}" if n else "None yet", href=f"/measures/{y['measure']}/patients?branch={y['branch']}", cls=f"big {c_}")), bar(v, n, c_ if c_ != "muted" else "muted"))
        thing = {"week": "week"}.get(m["unit"], "count"); left = f.card("How often it went wrong", f.stack(show(f"Before · {short_day(start)} to {short_day(on)}", f"{x0} of {n0} went wrong", x0, n0, "muted"), show(f"Since · {short_day(on + timedelta(1))} to {short_day(min(day(y['again_on']), now.date()))}" if now.date() > on else "Since · nothing yet", f"{x1} of {n1} went wrong" if n1 else "Nothing has come up to count", x1, n1, "muted" if not n1 else "mint" if n0 and x1 / n1 < x0 / n0 else "warn"), f.note(word, x["words"], "mint" if tone == "mint" else "warn" if tone == "warn" else "cyan")), f.pill(word, tone), f.button("The patients behind it", f"/measures/{y['measure']}/patients?branch={y['branch']}", "ghost", "chart"))
        changed = f.card("What changed", f.detail(f"{y['owner_name']} · {y['owner_role']}", y["what"]))
        numbers = f.card("The count", f.wrap("bp-list", f.row("When it was agreed", el("b", rate(y["saw"]["bad"], y["saw"]["of"]))), f.row("Everywhere else then", el("b", rate(y["saw"]["others_bad"], y["saw"]["others_of"]))), f.row("The last 90 days now", el("b", rate(*x["now"]))), f.row("Count again", el("b", short_day(y["again_on"])))))
        done = y.get("decided_at"); due = now.date() >= day(y["again_on"])
        next_ = f.card("What's next", f.stack(f.detail(y["next"], f"Decided {short_day(done)}. {y.get('why_next') or ''}") if done else f.detail(f"{y['owner_name']} · {short_day(y['again_on'])}", "Look at the count and decide whether to keep going."), f.note("Two counts don't prove it", "Something else may have changed in the same weeks. Look at who was out and how many patients came in before you give it the credit.", "warn")), f.pill("Decided" if done else "Ready to decide" if due else "Not yet", "mint" if done else "violet"), f.button("Decide what's next", open="next", tone="primary", ico="check") if due and not done and k.may_write("leader-action") else f.button("Where it's stuck", k.url("BD04"), "secondary", "arrow"))
        rest = f.card("Every action", f.stack(*[el("a", f.between(f.detail(z["what"], f"{z['branch']} · {z['owner_name']} · agreed {short_day(z['agreed_at'])}"), f.pill(*STATE[checks[z["key"]]["state"]]) if z["key"] in checks else ""), href="/flow/results?" + urlencode({k_: v for k_, v in {"branch": b, "action": z["key"]}.items() if v}), cls="bp-stage", aria_current="true" if z is y else None, style="grid-template-columns:1fr") for z in acts])) if len(acts) > 1 else ""
        box = f.dialog("next", "Decide what's next", f.form(f"/flow/results/{quote(y['key'])}/next", f.say("next", "What happens now", options=[("", "Pick one"), *[(n, n) for n in NEXT]], need=True), f.say("why", "Why", rows=2), save="Save")) if due and not done else ""
        return k.flow("BD06", f.wrap("bp-root", f.heading("Did it help?", f"{y['branch']} branch · {y['says']}", f.button("Decide what's next", open="next", tone="primary", ico="check") if box and k.may_write("leader-action") else ""), flow_tabs("BD06", b), f.split(f.stack(left, changed), f.stack(numbers, next_, rest))), dialogs=[box] if box else [])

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
def listing(k, l, names, a, path):
    """The rows behind a count, fifty at a time, each opening its patient."""
    at = int(a.get("page", 1)) if a.get("page", "1").isdigit() else 1; at = max(1, min(at, (len(l) + PAGE - 1) // PAGE or 1)); Q = lambda n: path + "?" + urlencode({**{x: y for x, y in a.items() if x != "page"}, "page": n})
    def one(x): return el("a", f.detail(names.get(x["patient"], x["patient"]), f"{x['what']}. {x['by'] or ''}".strip()), f.detail(x["way"], f"{x['role']} · began with {x['began'][:1].lower() + x['began'][1:]}"), el("span", f"{many(x['days'], 'day')} late" if x["late"] else "Within time", cls="warn" if x["late"] else "mint"), href=k.url("CN01", patientId=x["patient"]) or k.url("CL01", patientId=x["patient"]), cls="bp-stage of-line")
    more = f.wrap("actions", f.button("Back", Q(at - 1), "ghost") if at > 1 else "", sub(f"{(at - 1) * PAGE + 1:,} to {min(at * PAGE, len(l)):,} of {len(l):,}") if l else "", f.button("More", Q(at + 1), "ghost") if at * PAGE < len(l) else "")
    return f.card("", f.stack(*[one(x) for x in l[(at - 1) * PAGE:at * PAGE]], more) if l else "Nothing here right now.")
