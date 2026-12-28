"""Every measure FAITH counts beside the ones only proposed (ME01), which of them sit on a person's own page and in what order (ME03),
and an idea for a new one, from the first words to somebody else's review (ME04).

Two rules hold it together. A proposed measure never shows a number, because nothing counts it. And two measures stay on every page,
because a leader who takes them off stops seeing the patients who could be hurt first."""
import csv, functools, os
from urllib.parse import urlencode
import psycopg
from flask import g, request
from psycopg.types.json import Jsonb
from .. import store
from ..engine.lines import many
from ..engine.measures import LIVE
from ..ui import desk as d
from ..ui.html import el, hidden, j, post
from ..words import short_day
from .measures import REVIEW, add, change as monthly_change, counts, direction, gauge, goes, pct, period, value
from .partners import clock, said
from .stuck import BRANCHES

LOCKED = ("M02.02", "M25.01")          # visits covered today, and needs past their date. Nobody can take these off
EVERYBODY = ("M07.04", "OM-01T", "M02.04", "M04.02", "M03.02", "OM-DTC")
START = {          # where each job begins. Claude's own choice, for whoever holds the job to change
    "Founder": EVERYBODY, "Administrator": EVERYBODY,
    "Director of nursing": ("M03.02", "WM-NEWS", "M04.05", "M33.01", "M02.04", "OM-DTC"), "Quality lead": ("M03.02", "OM-RES", "OM-DTC", "M04.05", "M03.06", "M05.05"),
    "Compliance lead": ("M04.02", "M04.04", "M05.05", "M04.05", "M02.11"), "Branch manager": ("CM-YES", "M02.04", "M28.NC", "WM-OPEN", "M04.02", "M05.05"), "Patient care manager": ("CM-YES", "M33.01", "M04.05", "WM-NEWS", "M02.04", "M01.09")}
KIND = {"COUNT": "How many", "PCT": "A share", "RATIO": "One amount over another", "HOURS": "Hours, the middle one", "DAYS": "Days, the middle one", "P90H": "Hours, the slowest tenth", "SUM": "A total", "USD": "Dollars", "VALUE": "A value read from the record"}
PAGE = 40

@functools.lru_cache
def proposed():
    """The measures the design proposed and FAITH doesn't count. One that FAITH does count is left out, so nothing is listed twice."""
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "rules", "measures-proposed.csv"), encoding="utf-8", newline="") as h: l = [dict(r, roles=[x for x in r["roles"].split("; ") if x]) for r in csv.DictReader(h)]
    return l
def roles():
    out = {}
    for r in proposed():
        for x in r["roles"]: out.setdefault(x, []).append(r["id"])
    return out

def start(role): return [x for x in START.get(role, EVERYBODY) if x in LIVE and x not in LOCKED]
def chosen(c, me):
    """What this person put on their page, without the two that are always there. None when they never changed it."""
    r = c.execute("select body from preference where person_id = %s", (me["person_id"],)).fetchone(); l = (r["body"] or {}).get("pins") if r else None
    return None if l is None else [x for x in dict.fromkeys(l) if x in LIVE and x not in LOCKED]
def pinned(c, me):
    """The measures on this person's own page, in their order. The two safety ones come first and are always there."""
    l = chosen(c, me); return [*LOCKED, *(start(me["role"]) if l is None else l)]
def keep(c, me, l):
    """Saves the order. Only this one answer changes, so the size of their text and what they asked to be told stay as they were."""
    c.execute("insert into preference(person_id, body) values (%s, %s) on conflict (person_id) do update set body = preference.body || excluded.body, changed_at = now()", (me["person_id"], Jsonb({"pins": l})))

STATE = {"proposed": ("Waiting for a review", "warn"), "worth building": ("Worth building", "mint"), "needs a change": ("Needs a change", "warn"), "not now": ("Not now", "mute")}
ASKED = dict(name=("What to call it", 90), counts=("What it would count", 300), among=("Out of what", 300), out=("What's left out", 300), why=("Why it matters, and what somebody would do about it", 400), who=("Who would use it", 160), cost=("What it costs people to write down", 300))
NEED = ("name", "counts", "among", "why", "who", "cost")

def routes(app, k):
    def mine(): return BRANCHES if g.me["branch"] in (None, "", "All") else (g.me["branch"],)
    def where(): b = request.args.get("branch"); return b if b in mine() else (mine()[0] if len(mine()) == 1 else "")

    # ---- ME01, every measure

    @k.screen("ME01", needs=["measure"], path="/measures")
    def library():
        k.fresh(whole=True); a = request.args; b = where(); l = proposed(); sets = roles(); show = a.get("show") if a.get("show") in ("now", "proposed", "all", *sets) else "now"; q = " ".join(a.get("q", "").split())[:80]; idea = next((r for r in l if r["id"] == a.get("pick") and r["id"] not in LIVE), None)
        with k.seen() as c: by = counts(c); k.note(c, "read", "Measure library", branch=b or "All", show=show, asked=q or None)
        x = {m: add([v for y, v in by.get(m, {}).items() if not b or y == b]) for m in LIVE}; waiting = [r for r in l if r["id"] not in LIVE]
        topics = list(dict.fromkeys(m["family"] for m in LIVE.values()))
        topic = a.get("topic") if show == "now" and a.get("topic") in topics else ""
        Q = lambda **n: "/measures?" + urlencode({y: z for y, z in {"show": show, "branch": b, "q": q, "topic": topic if n.get("show", show) == "now" else "", **n}.items() if z})
        live = lambda m: dict(id=m, name=LIVE[m]["name"], family=LIVE[m]["family"], counts=LIVE[m]["counts"], among=LIVE[m]["among"], needs="", roles=[], live=True)
        some = [live(m) for m in LIVE if not topic or LIVE[m]["family"] == topic] if show == "now" else waiting if show == "proposed" else [live(m) for m in LIVE] + waiting if show == "all" else [live(r["id"]) if r["id"] in LIVE else r for r in l if show in r["roles"]]
        found = [r for r in some if all(w in f"{r['id']} {r['name']} {r['family']} {r['counts']} {r['among']} {r['needs']}".lower() for w in q.lower().split())]; last = max(1, -(-len(found) // PAGE)); at = max(1, min(int(a["page"]) if a.get("page", "").isdigit() else 1, last)); part = found[(at - 1) * PAGE:at * PAGE]
        def one(r):
            m = LIVE.get(r["id"]); v = m and x[r["id"]]; name = j(el("b", r["name"]), d.wrap("muted small", r["family"].replace("Digital Twin evidence quality", "Chart data quality"))); what = el("div", r["counts"], d.wrap("muted small", "Out of: " + r["among"][:1].lower() + r["among"][1:]) if r["among"] else "")
            if m:
                rate = m["way"] == "gauge"
                issues = v["of"] - v["hits"] if m["better"] == "higher" else v["hits"]
                count = f"{v['hits']:,} of {v['of']:,}" if rate else many(v["hits"], m["unit"] or "record")
                url = f"/measures/{r['id']}" + (f"?branch={b}" if b else "")
                name = el("b", r["name"], cls="cyan")
                if d.cant_say() or not v["at"]:
                    result = d.txt("Result unavailable")
                elif not v["of"] and rate:
                    result = d.txt("No eligible records")
                else:
                    result = el("a", el("b", value(m, v) if rate else count, cls="cyan"),
                        d.txt(count) if rate and value(m, v) != count else "", d.txt(period(m, v)),
                        d.txt(f"{trend} · {direction(m)}") if (trend := monthly_change(m, v)) else "",
                        href=goes(r["id"], b), title="View all records", data_library=r["id"], data_hits=v["hits"], data_of=v["of"])
                    if rate and issues:
                        result = d.stack(result, d.link(f"{issues:,} {REVIEW[r['id']]}", goes(r["id"], b, only="wrong")))
                return d.R(name, what, result, href=url, data_live=r["id"])
            return d.R(name, what, d.tag("Not counted here yet", "mute"), href=Q(pick=r["id"], page=at if at > 1 else ""), on=bool(idea) and idea["id"] == r["id"], data_proposed=r["id"])
        title = {"now": topic or "Current results", "proposed": "Proposals awaiting data", "all": "Results and proposals"}.get(show, show)
        def side(key, name, n, tone="mute"): return el("a", d.row(el("b", name), d.tag(n, tone)), href=Q(show=key, page="", pick=""), cls="tline", aria_current="true" if show == key else None)
        browse = d.panel("Other views", d.stack(d.wrap("", side("now", "Current results", len(LIVE), "mint"), side("proposed", "Proposed", len(waiting)), side("all", "Results and proposals", len(LIVE) + len(waiting))), d.wrap("cap", "Measures by role"), d.wrap("", *[side(r, r, many(len(v), "measure")) for r, v in sets.items()]),
            d.txt("Proposals do not have results. Choose Current results for measures calculated from agency records.")))
        look = el("form", el("input", type="hidden", name="show", value=show), el("input", type="hidden", name="branch", value=b) if b else "", el("input", type="hidden", name="topic", value=topic) if topic else "", d.wrap("personSearch", d.icon("search", 22), el("input", type="search", name="q", value=q, placeholder="Search measures", aria_label="Search measures")), el("button", "Find", cls="btn"), d.btn("Clear", Q(q="", page="")) if q else "", action="/measures", cls="flex libfind", role="search")
        about = d.flush(idea["name"], d.wrap("pbody", d.stack(d.note("Not counted here yet", f"The proposal says it would need: {idea['needs'][:1].lower() + idea['needs'][1:]}.", "warn"), d.rows([("It would count", idea["counts"]), *([("Out of", idea["among"])] if idea["among"] else []), ("How it would show", KIND.get(idea["kind"], "A number")), ("Group", idea["family"]), ("On the list for", ", ".join(idea["roles"]) or "No job in particular"), ("Its number on the list", idea["id"])]), d.flex(d.btn("Ask for this one", k.url("ME04") + "?" + urlencode({"from": idea["id"]}), "primary") if k.url("ME04") else "", d.btn("Close", Q(pick="", page=at if at > 1 else ""))))), d.tag("Proposed", "mute"), id="picked") if idea else ""
        pages = d.wrap("flex", d.btn("Back", Q(page=at - 1, pick="")) if at > 1 else "", d.btn("More", Q(page=at + 1, pick="")) if at < last else "") if last > 1 else ""
        list_ = d.flush(title, j(d.wrap("pad", look), d.table(["Measure", "What it counts", "Result and period"], [one(r) for r in part], empty="No measure matches that. Try a shorter word.", stacks=True, id="library")), d.txt((f"{(at - 1) * PAGE + 1} to {min(at * PAGE, len(found))} of {len(found)}" if found else "None") + (f", {b}" if b else "")))
        def menu(label, options, current, key):
            return el("label", label, el("select", *[el("option", name, value=Q(**{key: code}), selected=code == current)
                        for code, name in options], data_go=True, aria_label=label, cls="say"))
        filters = d.wrap("metric-select",
                  menu("Branch", [("", "All branches")] + [(y, y) for y in mine()], b, "branch") if len(mine()) > 1 else "",
                  menu("Topic", [("", "All topics")] + [(t, t) for t in topics], topic, "topic") if show == "now" else "")
        actions = [d.btn("My dashboard", k.url("ME03")) if k.url("ME03") else "",
                   d.btn("Other views", open="metric-views")]
        other = d.dialog("metric-views", "Browse measures", d.stack(
            d.btn("Propose a measure", k.url("ME04") + "?new=1") if k.url("ME04") else "", browse))
        fresh_ = max((v["at"] for v in x.values() if v["at"]), default=None)
        return k.desk("ME01", d.stack(filters, about, list_, pages, d.txt(f"Last calculated {clock(fresh_)}") if fresh_ else ""),
                      title="Performance measures", actions=actions, dialogs=[other], tabset=False)

    # ---- ME03, what's on my own page

    @k.screen("ME03", needs=["measure"], path="/measures/layouts")
    def layout():
        k.fresh(whole=True); wide = request.args.get("as") if request.args.get("as") in ("tablet", "phone") else ""; b = where()
        with k.seen() as c: ids = pinned(c, g.me); own = chosen(c, g.me); by = counts(c, ids); k.note(c, "read", "Own page of measures")
        x = {m: add([v for y, v in by.get(m, {}).items() if not b or y == b]) for m in ids}; free = [m for m in ids if m not in LOCKED]; left = [m for m in LIVE if m not in ids]; same = own is None or own == start(g.me["role"])
        def press(word, act, m, tone="", off=None): lab = {"up": f"Move {LIVE[m]['name']} up", "down": f"Move {LIVE[m]['name']} down", "off": f"Take {LIVE[m]['name']} off"}[act]; return el("button", word, cls="btn", type="button", disabled=True, title=off, aria_label=lab) if off else post(f"/measures/layouts/{act}", hidden(id=m, **({"as": wide} if wide else {})), el("button", word, cls=("btn " + tone).strip(), aria_label=lab), cls="inline")
        def card(i, m): return d.wrap("panel pincard", gauge(m, x[m], b), d.wrap("flex", press("Move up", "up", m, off="It's already first" if not i else None), press("Move down", "down", m, off="It's already last" if i == len(free) - 1 else None), press("Take off", "off", m)), id="pin-" + m.replace(".", "-"), data_pin=m)
        adding = d.dialog("adding", "Add a measure", d.form("/measures/layouts/add", d.say("id", "Which one", options=[(m, f"{LIVE[m]['name']} · {LIVE[m]['family']}") for m in sorted(left, key=lambda m: (LIVE[m]["family"], LIVE[m]["name"]))], need=True, hint="Only measures FAITH counts now are here."), save="Add it", **({"as": wide} if wide else {}))) if left else None
        info = d.panel("Your page", d.stack(d.rows([("Who sees it", "Only you"), ("Measures on it", el("b", len(ids))), ("Always on", d.tag("2 for safety", "warn")), ("How far back", "Each number says"), ("Branches", b or "All together"), ("Set up by", "The start for your job" if same else "You")]), d.note("Your page shows only what your job can see", "Putting a measure here doesn't open any record you couldn't open before.", "cyan"),
            d.do("Go back to the starting set", "/measures/layouts/reset", ask="This takes off what you added and puts back the starting set for your job. Go ahead?", off="You already have the starting set" if same else None)))
        size = {"tablet": "max-width:640px", "phone": "max-width:350px"}.get(wide); Q = lambda **q: "/measures/layouts" + ("?" + urlencode({y: z for y, z in q.items() if z}) if any(q.values()) else "")
        shape = d.wrap("stack", d.wrap("libtwo", *[d.wrap("well", gauge(m, x[m], b), d.tag("Always here", "warn")) for m in LOCKED]), d.wrap("libpins", *[card(i, m) for i, m in enumerate(free)]) if free else d.note("Only the two safety numbers are on your page", "Add the ones you look at most."), d.txt("Use Move up and Move down to change the order. They work from the keyboard too, and each press is saved."), style=size)
        view = d.panel("Dashboard preview", shape, d.wrap("flex", *[d.btn(t, Q(**{"as": w}), "primary" if wide == w else "") for w, t in (("", "Desktop"), ("tablet", "Tablet"), ("phone", "Phone"))]))
        return k.desk("ME03", d.cols(1, 2.25, info, view), title="My dashboard", dialogs=[adding] if adding else [], actions=[d.btn("Every measure", k.url("ME01")), d.btn("See my overview", k.url("EX01")) if k.url("EX01") else "", d.btn("Add a measure", open="adding", tone="primary", off=None if adding else "Every measure is already on your page")])

    def change(f, word):
        """One change to the order, kept with a lock so two quick presses can't undo each other."""
        m = request.form.get("id", ""); wide = request.form.get("as") if request.form.get("as") in ("tablet", "phone") else ""; to = "/measures/layouts" + (f"?as={wide}" if wide else "") + (f"#pin-{m.replace('.', '-')}" if m in LIVE and word != "off" else "")
        with k.seen() as c:
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("pins " + g.me["person_id"],)); l = [x for x in pinned(c, g.me) if x not in LOCKED]; say = f(m, l)
            if say[0]: keep(c, g.me, l); k.note(c, "changed", "Own page of measures", now=l)
        return k.back(say[1], to=to)
    @k.change("/measures/layouts/add")
    def add_pin():
        def f(m, l):
            if m not in LIVE: return False, "Pick a measure FAITH counts now."
            if m in l or m in LOCKED: return False, "That one is already on your page."
            l.append(m); return True, f"{LIVE[m]['name']} is on your page"
        return change(f, "add") if k.may("measure") else k.refuse("A page of measures")
    @k.change("/measures/layouts/off")
    def drop_pin():
        def f(m, l):
            if m in LOCKED: return False, f"{LIVE[m]['name']} stays on every page, so nobody misses a patient who could be hurt."
            if m not in l: return False, "That one isn't on your page."
            l.remove(m); return True, f"{LIVE[m]['name']} is off your page"
        return change(f, "off") if k.may("measure") else k.refuse("A page of measures")
    def move(by):
        def f(m, l):
            if m in LOCKED: return False, "The two safety numbers always come first."
            if m not in l: return False, "That one isn't on your page."
            i = l.index(m); n = i + by
            if not 0 <= n < len(l): return False, "It can't go any further."
            l[i], l[n] = l[n], l[i]; return True, f"{LIVE[m]['name']} is number {n + 1 + len(LOCKED)} now"
        return change(f, "move") if k.may("measure") else k.refuse("A page of measures")
    @k.change("/measures/layouts/up")
    def pin_up(): return move(-1)
    @k.change("/measures/layouts/down")
    def pin_down(): return move(1)
    @k.change("/measures/layouts/reset")
    def pins_back():
        if not k.may("measure"): return k.refuse("A page of measures")
        with k.seen() as c: c.execute("update preference set body = body - 'pins', changed_at = now() where person_id = %s", (g.me["person_id"],)); k.note(c, "changed", "Own page of measures", now="The starting set")
        return k.back("You're back to the starting set for your job", to="/measures/layouts")

    # ---- ME04, an idea for a measure

    @k.screen("ME04", needs=["measure-idea"], path="/measures/candidates")
    def ideas():
        k.fresh(whole=True); a = request.args
        with k.seen() as c: l = sorted(({**r["body"], "key": r["key"], "place": r["branch"]} for r in store.find(c, "measure-idea")), key=lambda y: y["at"], reverse=True); by = counts(c); k.note(c, "read", "Ideas for new measures", found=len(l))
        x = next((y for y in l if y["key"] == a.get("idea")), l[0] if l else None); src = next((r for r in proposed() if r["id"] == a.get("from")), None); can = k.may_write("measure-idea"); Q = lambda key: "/measures/candidates?" + urlencode({"idea": key})
        near_opts = [("", "None of them"), *[(m, LIVE[m]["name"]) for m in sorted(LIVE, key=lambda m: LIVE[m]["name"])]]
        def ask(y, url, save): return d.form(url, *[d.say(f, t, rows=0 if f in ("name", "who") else 2, need=f in NEED, value=y.get(f, ""), maxlength=n, hint={"cost": "Whose time, and how long each time. Say none if the record already has it.", "among": "Everyone or everything it could have counted."}.get(f)) for f, (t, n) in ASKED.items()], d.say("near", "The closest thing FAITH counts now", options=near_opts, value=y.get("near", "")), save=save, **({"source": src["id"]} if src and y is not x else {}))
        first = dict(name=src["name"], counts=src["counts"], among=src["among"]) if src else {}; new_ = d.dialog("new-idea", "Propose a measure", d.stack(d.note("It stays an idea", "Somebody else has to look at it, and it never shows as a number until FAITH really counts it.", "cyan"), d.txt(f"This starts from {src['id']} on the list. It would need: {src['needs'][:1].lower() + src['needs'][1:]}.") if src else "", ask(first, "/measures/candidates/new", "Propose it"))) if can else None
        acts = [d.btn("Every measure", k.url("ME01")), d.btn("Propose a measure", open="new-idea", tone="primary", off=None if can else "Your job can read these and not add one")]; dialogs = [new_] if new_ else []
        starter = d.panel("Ready to write one" if src or a.get("new") else "No ideas yet", d.stack(d.sub(src["name"] if src else "Say what it would count, out of what, and who'd use it", f"From the list, {src['id']}. FAITH doesn't count it yet." if src else "One person writes it and somebody else reviews it."), d.btn("Write it", open="new-idea", tone="primary", off=None if can else "Your job can read these and not add one"))) if src or a.get("new") or not l else ""
        if not x: return k.desk("ME04", starter, title="Ideas for new measures", actions=acts, dialogs=dialogs)
        word, tone = STATE[x["state"]]; own = x["by"] == g.me["person_id"]; can_review = can and not own and x["state"] == "proposed"; can_edit = can and own and x["state"] in ("proposed", "needs a change")
        idea = d.panel(x["name"], d.stack(d.rows([("Would count", x["counts"]), ("Out of", x["among"]), *([("Left out", x["out"])] if x.get("out") else []), ("Who would use it", x["who"]), ("What it costs people", x["cost"]), ("Proposed by", f"{x['by_role']}, {short_day(x['at'][:10])}"), *([("On the list as", x["source"])] if x.get("source") else [])]), d.note("Why it matters", x["why"], "cyan"),
            d.note("This isn't a number", "FAITH doesn't count it. Even after a good review, somebody has to write the count and test it first.", "warn")), d.tag(word, tone))
        r = x.get("review"); looked = d.panel("Review", d.stack(d.note(word, r["why"], tone if tone != "mute" else "cyan"), d.row("Reviewed by", f"{r['by_role']}, {short_day(r['at'][:10])}")) if r and x["state"] != "proposed" else d.stack(d.sub("Nobody has reviewed it", "Somebody other than the person who wrote it looks at whether it's clear, fair and worth people's time."), d.txt("You wrote this one, so somebody else has to review it.") if own else ""))
        m = LIVE.get(x.get("near") or ""); rows = [(y, by[m["id"]][y]) for y in mine() if y in by.get(m["id"], {})] if m else []; all_ = add([v for _, v in rows])
        real = d.panel("The closest thing FAITH counts", d.stack(gauge(m["id"], all_), d.txt(f"This is {m['name'][:1].lower() + m['name'][1:]}, which is counted now. It isn't this idea, and it's here so nobody builds the same thing twice."), d.table(["Branch", "In the count", ""], [d.R(y, f"{v['hits']:,}" + (f" of {v['of']:,}" if m["way"] == "gauge" else ""), pct(v["hits"], v["of"]) if m["way"] == "gauge" and v["of"] else "", href=goes(m["id"], y)) for y, v in rows], stacks=True)), d.tag("Real count", "mint")) if m else d.panel("Nothing to compare it with", d.stack(d.sub("There's no real data for this yet", "Two ways of counting can be laid side by side once FAITH counts one of them. Until then a comparison would be made up, so there isn't one.")))
        review = d.dialog("review", "Review this idea", d.form(f"/measures/candidates/{x['key']}/review", d.say("state", "What you think", options=[("", "Pick one"), ("worth building", "It's worth building"), ("needs a change", "It needs a change first"), ("not now", "Not now")], need=True), d.say("why", "Why", rows=3, need=True, maxlength=400, hint="The person who wrote it reads this."), save="Save my review")) if can_review else None
        edit = d.dialog("edit-idea", "Change this idea", ask(x, f"/measures/candidates/{x['key']}/change", "Save and ask again")) if can_edit else None
        with k.seen() as c: past = store.history(c, "measure-idea", x["key"])
        log = d.dialog("past", "How this idea changed", d.stack(*[d.row(f"{clock(p['known_at'])}", "Reviewed: " + STATE[p["body"]["state"]][0].lower() if p["body"].get("review") else "Written" if not i else "Changed by its author") for i, p in enumerate(past)]))
        table = d.flush("Every idea", d.table(["Idea", "Who would use it", "Where it is"], [d.R(j(el("b", y["name"]), d.wrap("muted small", f"{y['by_role']}, {short_day(y['at'][:10])}")), y["who"], d.tag(*STATE[y["state"]]), href=Q(y["key"]), on=y is x) for y in l], stacks=True), d.txt(many(len(l), "idea")))
        head = d.flex(d.btn("Review it", open="review", tone="primary", off=None if can_review else "You wrote it, so somebody else has to" if own else "It's been reviewed" if x["state"] != "proposed" else "Your job can read these and not review one"), d.btn("Change it", open="edit-idea") if edit else "", d.btn("How it changed", open="past"))
        return k.desk("ME04", d.stack(starter, d.cols(1.45, 1, d.stack(idea, head), d.stack(real, looked)), table), title="Ideas for new measures", actions=acts, dialogs=[*dialogs, *[y for y in (review, edit, log) if y]])

    def words():
        """What was typed, or why it can't be saved yet."""
        b = {f: said(f, n) for f, (_, n) in ASKED.items()}; near = request.form.get("near", ""); b["near"] = near if near in LIVE else ""
        return b, next((f"{ASKED[f][0]} is still empty." for f in NEED if len(b[f]) < 3), None)
    @k.change("/measures/candidates/new", writes="measure-idea")
    def propose():
        b, bad = words()
        if bad: return k.back(bad, again=True)
        src = request.form.get("source"); b["source"] = src if src in {r["id"] for r in proposed()} else ""
        with k.seen() as c:
            key = store.new_key("measure-idea"); at = k.now(c).isoformat(timespec="minutes"); store.put(c, "measure-idea", key, dict(b, state="proposed", by=g.me["person_id"], typed_by=g.me["signed_in"], by_role=g.me["role"], at=at, review=None), None, None if g.me["branch"] in (None, "", "All") else g.me["branch"], why="Proposed a measure"); k.note(c, "changed", "Proposed a measure", about=b["name"])
        return k.back("Saved as an idea. Somebody else reviews it next.", to="/measures/candidates?idea=" + key)
    @k.change("/measures/candidates/<key>/change", writes="measure-idea")
    def rework(key):
        b, bad = words()
        with k.seen() as c:
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("idea " + key,)); r = next((r for r in store.find(c, "measure-idea") if r["key"] == key), None)
            if not r: return k.refuse("An idea that isn't there", None, 404)
            if r["body"]["by"] != g.me["person_id"]: return k.back("Only the person who wrote it changes the words. You can review it.")
            if r["body"]["state"] not in ("proposed", "needs a change"): return k.back("It's been decided. Propose a new one instead.")
            if bad: return k.back(bad, again=True)
            store.put(c, "measure-idea", key, dict(b, state="proposed", review=None), None, r["branch"], why="Changed an idea for a measure"); k.note(c, "changed", "Changed an idea for a measure", about=b["name"])
        return k.back("Changed. It's waiting for a review again.", to="/measures/candidates?idea=" + key)
    @k.change("/measures/candidates/<key>/review", writes="measure-idea")
    def judge(key):
        state, why = request.form.get("state"), said("why", 400)
        with k.seen() as c:
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("idea " + key,)); r = next((r for r in store.find(c, "measure-idea") if r["key"] == key), None)
            if not r: return k.refuse("An idea that isn't there", None, 404)
            if r["body"]["by"] in (g.me["person_id"], g.me["signed_in"]) or r["body"].get("typed_by") in (g.me["person_id"], g.me["signed_in"]): return k.back("You wrote this one, so somebody else has to review it.")
            if r["body"]["state"] != "proposed": return k.back("Somebody already reviewed it.")
            if state not in ("worth building", "needs a change", "not now") or len(why) < 3: return k.back("Pick what you think and say why.", again=True)
            try:
                with c.transaction(): store.put(c, "measure-idea", key, dict(state=state, review=dict(state=state, why=why, by=g.me["person_id"], by_role=g.me["role"], at=k.now(c).isoformat(timespec="minutes"))), None, r["branch"], why="Reviewed an idea for a measure")
            except psycopg.errors.InsufficientPrivilege: return k.refuse("An idea from another branch")
            k.note(c, "changed", "Reviewed an idea for a measure", about=r["body"]["name"], now=state)
        return k.back("Your review is saved", to="/measures/candidates?idea=" + key)
