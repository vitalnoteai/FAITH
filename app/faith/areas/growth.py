"""Each day's referrals by branch, office and patient (RDY), what's really open before anyone promises a start (OPN), the five referrals
both leads look at each week (PRF), where referrals come from and why some don't become patients (EX02), and what more staff could have
taken (EX07).

Every number here opens to the referrals behind it. Somebody who chose another agency is never counted as a place we didn't have, and no
page says what share of the market the agency has, because nobody has given FAITH the count it would need."""
from collections import Counter
from datetime import date, timedelta
from urllib.parse import urlencode
from flask import g, request
from .. import store
from ..engine.lines import many
from ..engine.partners import COUNTS, OUTCOMES, SERVICES, monday
from ..rules.dates import moment
from ..ui import desk as d
from ..ui.html import el, j
from ..words import BRANCHES, nice_day, short_day
from . import today as t
from .partners import TONE, clock, pct, plain, said

SALES, CARE = ("Business development",), ("Patient care manager", "Branch manager", "Director of nursing")          # the two leads who agree on the week's change (HH-710)

def a_day(t):
    try: return date.fromisoformat(t or "")
    except ValueError: return None
def new(k, app, sid, path, needs, title, purpose, rule, area="Growth & operations", role="Business development"):
    k.live.add(sid, path="", needs=needs, only=None, find=None); k.live.made[sid].update(title=title, area=area, edition="desktop", role=role, purpose=purpose, rule=rule); return k.screen(sid, path=path)
def bars(rows, of): return j(el("div", el("span", t), el("div", el("i", cls=tone, style=f"width:{100 * n / of if of else 0:.2f}%"), cls="trackline", style="height:9px"), el("b", f"{n} / {pct(n, of)}" if of else n, cls=tone), cls="barrow") for t, n, tone in rows)

def kept_start(x):
    return bool(x["started"]) and x["started"][:10] <= x["promised"]["start"] and not x["no_staff"]

def rep_gauges(day, promises, referrals, offices):
    """Keep the rows with their count. A promise due today still has time to be kept."""
    today = day.isoformat()
    due = (day - timedelta(days=30)).isoformat()
    received = (day - timedelta(days=29)).isoformat()
    starts = [x for x in promises if x["promised"] and due <= x["promised"]["start"] < today]
    visits = [x for x in referrals if x["started"] and received <= x["day"] <= today]
    packets = [o for o in offices if o["packet"]["arrived"]]
    kept = sum(map(kept_start, starts))
    missed = len(starts) - kept
    excluded = sum(bool(x["time_conflict"]) for x in visits)
    counted = len(visits) - excluded
    late = sum(bool(x["late"]) and not x["time_conflict"] for x in visits)
    arrived = sum(o["packet"]["arrived"] for o in packets)
    complete = sum(o["packet"]["complete"] for o in packets)
    open_ = sum(o["packet"]["unresolved"] for o in packets)
    return {
        "starts": (starts, dict(title="Starts promised and kept", n=kept, of=len(starts),
            note="Due in the 30 days before today", tone="warn" if missed else "mint",
            outcome=f"{missed} starts to review" if missed else "All kept" if starts else "None due",
            action="Review promised starts")),
        "visits": (visits, dict(title="First visits on time", n=counted - late, of=counted,
            note="Completed · referrals in the last 30 days", tone="warn" if late or excluded else "mint",
            outcome=f"{late} late" if late else "All counted visits on time" if counted else "No visits to count",
            breakdown=(f"{excluded} excluded for conflicting times",) if excluded else (),
            action="Review first visits")),
        "packets": (packets, dict(title="Packets complete", n=complete, of=arrived,
            note="On arrival · all office history", tone="warn" if open_ else "cyan",
            outcome=f"{arrived - complete} incomplete on arrival" if arrived != complete else "All complete" if arrived else "No packets received",
            breakdown=(f"{open_} with gaps still open",) if open_ else (),
            action="View packets by office")),
    }

def rep_detail(k, which, rows, gauge):
    """The rep sees the same branch-scoped referrals as on the handoff, never patient names."""
    if which == "starts":
        head = ["Referral", "Promised", "First visit", "Result"]
        explanation = "Kept means a first visit by the promised day with staff available that week."
        def start(x):
            reason = "No start recorded" if not x["started"] else "No staff available" if x["no_staff"] else "Late"
            link = k.url("BD03", office=x["office"], promise=x["referral"]) if x["office"] else None
            return d.R(d.sub(x["referral"], plain(x["office_name"])), short_day(x["promised"]["start"]),
                       short_day(x["started"]) if x["started"] else "None", d.tag("Kept", "mint") if kept_start(x) else d.tag(reason, "warn"), href=link)
        body = [start(x) for x in sorted(rows, key=lambda x: (kept_start(x), x["promised"]["start"]))]
    elif which == "visits":
        head = ["Referral", "Due", "First visit", "Result"]
        explanation = "Conflicting times appear here for review and are excluded from the rate."
        def visit(x):
            tag = d.tag("Time conflict · excluded", "warn") if x["time_conflict"] else d.tag("Late", "warn") if x["late"] else d.tag("On time", "mint")
            link = k.url("RDY") + "?" + urlencode(dict(day=x["day"], branch=x["branch"], office=x["office"] or "")) if k.url("RDY") else None
            return d.R(d.sub(x["referral"], plain(x["office_name"])), clock(x["due"]) if x["due"] else "Unknown", clock(x["started"]), tag, href=link)
        body = [visit(x) for x in sorted(rows, key=lambda x: (not x["late"] and not x["time_conflict"], x["day"]))]
    else:
        head = ["Office", "Complete on arrival", "Incomplete on arrival", "Still open"]
        explanation = "A packet can be incomplete on arrival and have its gaps resolved later."
        def office(o):
            p = o["packet"]
            return d.R(plain(o["name"]), f"{p['complete']} of {p['arrived']}", p["arrived"] - p["complete"], p["unresolved"], href=k.url("BD01", office=o["key"]))
        body = [office(o) for o in sorted(rows, key=lambda o: (-o["packet"]["unresolved"], o["name"]))]
    score = gauge["outcome"]
    if gauge["of"]: score = f"{gauge['n']:,} of {gauge['of']:,} · {score}"
    if d.cant_say(): score = d.NOT_ALL
    return k.desk("OP01", d.stack(d.note(score, explanation), d.flush(gauge["note"], d.table(head, body, stacks=True))),
                  title=gauge["title"], actions=[d.btn("Back to handoff", "/")], tabset=False)

def routes(app, k):
    def mine(): return BRANCHES if g.me["branch"] in (None, "", "All") else (g.me["branch"],)
    def lines(c): return [r["body"] for r in store.worked(c, "referral-line")]
    def branch_tabs(on, Q): return d.wrap("flex", *[d.btn(x or "All branches", Q(branch=x), "primary" if (on or "") == x else "") for x in ("", *mine())]) if len(mine()) > 1 else ""

    # ---- the first page of a rep's day (HH-693): what's owed, one thing to bring to each office, and what's really open. Nobody's name is on it.

    def rep_day():
        k.fresh(whole=True)
        which = request.args.get("review")
        with k.seen() as c:
            now = k.now(c); offs = [{"key": r["key"], **r["body"]} for r in store.worked(c, "partner")]; seen_ = {}; ahead = {}
            measures = rep_gauges(now.date(), (r["body"] for r in store.worked(c, "promise-line")), lines(c), offs)
            if which in measures:
                k.note(c, "read", "Handoff review", measure=which)
            else:
                for r in store.find(c, "office-visits-by-business-development"):
                    b = r["body"]; past = b["date"] < now.date().isoformat(); box = seen_ if past else ahead; box[b["office_id"]] = (max if past else min)(box.get(b["office_id"], b["date"]), b["date"])
                calls = sorted((r for r in store.find(c, "partner-call") if not r["body"].get("received")), key=lambda r: r["body"]["due"])
                rooms_ = sorted((r["body"] for r in store.worked(c, "opening") if r["body"]["week"] == monday(now.date()).isoformat()), key=lambda r: (r["branch"], list(SERVICES).index(r["discipline"])))
                k.note(c, "read", "Home")
        if which in measures: return rep_detail(k, which, *measures[which])
        gauges = [t.meter(**gauge, href=f"/?review={name}") for name, (_, gauge) in measures.items()]
        def say_(o):
            """The one thing to bring up. What an office fixed after somebody asked comes first, because they'd want to know."""
            done = next((x for x in reversed(o["fixes"]) if not x["stopped"] and x["state"] in ("worked", "helped some", "didn't help")), None); going = next((x for x in o["fixes"] if not x["stopped"] and x["state"] in ("waiting", "watching")), None)
            if going: return ("Send the request you wrote" if going["state"] == "waiting" else "Nothing new to ask. The count is still running."), "warn" if going["state"] == "waiting" else "muted", 1 if going["state"] == "waiting" else 5
            if done and done["state"] != "didn't help": return "Thank them. " + done["says"], "mint", 0
            return (o["one_fix"]["ask"], "cyan", 2) if o["one_fix"] else ("Nothing to ask for. Tell them what's open.", "muted", 6)
        rows = sorted(((ahead.get(o["key"], "9999"), say_(o)[2], seen_.get(o["key"], ""), o) for o in offs), key=lambda x: (x[0], x[1], x[2], x[3]["key"]))
        def line(day, _, last, o): ask, tone, _ = say_(o); return el("a", el("strong", plain(o["name"])), el("span", ask), el("span", f"Visit {short_day(day)}" if day != "9999" else f"Last seen {short_day(last)}" if last else "Never visited"), el("b", many(o["packet"]["arrived"], "referral"), cls=""), d.icon("chevron", 21), cls="fh-row fh-case", href=k.url("BD01", office=o["key"]))
        visits_ = t.fpanel("One thing to bring to each office", j(d.wrap("fh-case fh-labels", *[el("span", x) for x in ("Office", "Bring up", "Seen", "Sent us")]), *[line(*x) for x in rows[:8]], d.wrap("fh-foot", d.icon("check", 19), "Planned visits first, then the offices nobody has seen longest")), t.fbtn("Every office", k.url("EX02"), "arrow") if k.url("EX02") else "")
        owed = t.fpanel("Calls you owe", d.wrap("pbody", *[el("a", d.row(j(el("b", r["body"]["what"]), d.wrap("muted small", plain(next((o["name"] for o in offs if o["key"] == r["body"]["office"]), "")))), el("b", clock(r["body"]["due"]), cls="warn" if moment(r["body"]["due"]) < now else "")), href=k.url("BD03", office=r["body"]["office"], promise=r["key"])) for r in calls[:5]] or [d.none("Nobody is waiting for a call back.")]))
        open_ = t.fpanel("Really open this week", d.wrap("pbody", *[d.row(SERVICES[r["discipline"]].capitalize() + (f", {r['branch']}" if len(mine()) > 1 else ""), el("b", left(r) or "None", cls="" if left(r) else "red")) for r in rooms_] or [d.txt("Nobody has posted this week's openings yet. Ask the scheduler before you promise a day.")], d.wrap("fh-foot", d.icon("clock", 19), f"As of {clock(rooms_[0]['said_at'])}") if rooms_ else ""))
        page = d.wrap("fh-page fh-manager", t.heading("Morning handoff" if now.hour < 12 else "Today", f"{now:%A, %b %-d, %Y} · {now:%-I:%M %p} · {many(len(offs), 'office')}", t.fbtn("Each day's referrals", k.url("RDY"), "clipboard"), t.fbtn("Before you promise", k.url("OPN"), "calendar", True)), d.wrap("fh-metrics", *gauges), d.wrap("fh-grid", visits_, d.wrap("fh-pile", owed, open_)))
        return k.desk("OP01", page, custom=True)
    k.first["Business development"] = rep_day

    # ---- RDY, each day's referrals (HH-702)

    def hours(l): return dict(came=len(l), accepted=sum(x["status"] in ("accepted", "accepted, not admitted") for x in l), declined=sum(x["status"] == "declined" for x in l), waiting=[x for x in l if x["status"] == "waiting"], soon=sum(bool(x["started"]) and not x["late"] for x in l), late=sum(x["late"] for x in l))
    def state(x, now):
        """One referral's word and color. Late is late even after the visit."""
        if x["status"] == "declined": return "Declined", "mute"
        if x["status"] == "waiting": return "Waiting", "warn"
        if x["time_conflict"]: return "Check visit time", "warn"
        if x["status"] == "accepted, not admitted": return "Not admitted", "mute"
        if x["started"]: return ("Started late", "red") if x["late"] else ("Started on time", "mint")
        return ("First visit late", "red") if x["late"] or x["due"] and moment(x["due"]) < now else ("First visit due", "cyan")

    @new(k, app, "RDY", "/partners/days", ["referral-line"], "Each day's referrals", "How many came in, what was decided, what's waiting and why, and which first visits were on time.", "One set of referrals sits under every count. A branch opens to its offices, an office to its referrals.", role="Leaders, intake and business development")
    def days():
        k.fresh(whole=True); a = request.args
        with k.seen() as c: l, now = lines(c), k.now(c); k.note(c, "read", "Each day's referrals"); names = {r["patient_id"]: r["n"] for r in c.execute("select patient_id, (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients'")} if k.may("patients") else {}
        first, last = min((x["day"] for x in l), default=now.date().isoformat()), now.date().isoformat(); day = a_day(a.get("day")); day = day if day and first <= day.isoformat() <= last else now.date(); long = a.get("span") == "week"; start = day - timedelta(6) if long else day
        t = [x for x in l if start.isoformat() <= x["day"] <= day.isoformat()]; branch = a.get("branch") if a.get("branch") in mine() else None; office = a.get("office"); Q = lambda **q: "/partners/days?" + urlencode({x: y for x, y in {"day": day.isoformat(), "span": "week" if long else "", "branch": branch or "", "office": office or "", **q}.items() if y})
        def why(w): c_ = Counter(z for x in w for z in x["waiting_for"] or ["Nobody has decided yet"]); return "; ".join(f"{z.rstrip('.')}" + (f" ({n})" if n > 1 else "") for z, n in c_.most_common(2)) or "Nothing"
        def count_row(name, x, href): h = hours(x); return d.R(el("b", name), h["came"], h["accepted"], h["declined"], j(str(len(h["waiting"])), d.wrap("muted small", why(h["waiting"])) if h["waiting"] else ""), h["soon"], el("span", h["late"], cls="red strong" if h["late"] else ""), href=href)
        h = hours([x for x in t if not branch or x["branch"] == branch]); head = ["", "Came in", "Accepted", "Declined", "Waiting, and why", "Recorded by deadline", "First visit late"]
        top = d.flush("By branch", d.table(["Branch", *head[1:]], [count_row(b, [x for x in t if x["branch"] == b], Q(branch=b, office="")) for b in mine()], stacks=True), d.txt("Open a branch to see its offices"))
        in_branch = [x for x in t if x["branch"] == (branch or (mine()[0] if len(mine()) == 1 else None))]; offices = sorted({(x["office"], x["office_name"]) for x in in_branch}, key=lambda o: str(o[1])); show = [x for x in in_branch if not office or x["office"] == office] if in_branch else []
        second = d.flush(f"{branch or mine()[0]} by office", d.table(["Office", *head[1:]], [count_row(plain(n), [x for x in in_branch if x["office"] == o], Q(office=o)) for o, n in offices], stacks=True), d.btn("Every office", Q(office="")) if office else d.txt("Open an office to see its referrals")) if in_branch else d.panel("By office", d.sub("Pick a branch first", "Its offices show here, and each office opens to its referrals.")) if t else ""
        def line(x): w, tone = state(x, now); go = k.url("RF01", patientId=x["patient"]) if k.may("patients") else k.url("BD03", office=x["office"], promise=x["referral"]) if x.get("promised") else k.url("BD01", office=x["office"]); return d.R(j(el("b", names.get(x["patient"], x["referral"])), d.wrap("muted small", plain(x["office_name"]))), clock(x["came"]), d.tag(w, tone), x["why"] or "; ".join(z.rstrip(".") for z in x["waiting_for"]) or (f"First visit {clock(x['started'])}" if x["started"] else f"Due by {clock(x['due'])}" if x["due"] else ""), href=go)
        third = d.flush("The referrals", d.table(["Referral", "Came in", "Where it is", "Why, or when"], [line(x) for x in sorted(show, key=lambda x: x["came"])], stacks=True), d.txt(many(len(show), "referral"))) if show else ""
        acts = [d.btn("Day before", Q(day=(day - timedelta(1)).isoformat()), off=None if day.isoformat() > first else "There's nothing earlier"), d.btn("Day after", Q(day=(day + timedelta(1)).isoformat()), off=None if day.isoformat() < last else "That's tomorrow"), d.btn("One day" if long else "Seven days", Q(span="" if long else "week")), d.btn(nice_day(day.isoformat()), open="pick", tone="primary")]
        pick = d.dialog("pick", "Pick a day", el("form", d.say("day", "Day", "date", day.isoformat(), need=True, min=first, max=last), el("input", type="hidden", name="span", value="week") if long else "", el("button", "Show it", cls="btn primary"), action="/partners/days", cls="asks"))
        return k.desk("RDY", j(d.stats(("Came in", h["came"], f"{short_day(start)} to {short_day(day)}" if long else nice_day(day.isoformat()), "cyan"), ("Accepted", h["accepted"], f"{h['declined']} declined", "mint"), ("Waiting", len(h["waiting"]), why(h["waiting"]) if h["waiting"] else "Every one is decided", "warn" if h["waiting"] else ""), ("First visit late", h["late"], "Past 48 hours or the ordered day", "red" if h["late"] else "mint")), d.stack(top, second, third)), actions=acts, dialogs=[pick])

    # ---- OPN, what's really open before anyone promises a start (HH-707)

    def scheduler(c, branch): r = next((r["body"] for r in store.worked(c, "opening-desk", key=branch)), None); return (r["name"], r["phone"]) if r else ("The scheduler", None)
    def ask_line(who): return f"Ask {who[0]}" + (f", {who[1]}" if who[1] else "") + "."
    def rooms(c, branch): return {(r["body"]["discipline"], r["body"]["week"]): r["body"] for r in store.worked(c, "opening") if r["body"]["branch"] == branch}
    def left(r): return max(0, r["open"] - r["promised_since"])

    @new(k, app, "OPN", "/partners/openings", ["opening", "promise-line"], "Before you promise a start", "What's really open by branch, service and week, and how old that answer is.", "An opening isn't a booking until a scheduler says so. Nobody can promise a week with nobody open.")
    def openings():
        k.fresh(whole=True); a = request.args; branch = a.get("branch") if a.get("branch") in mine() else mine()[0]
        with k.seen() as c:
            now = k.now(c); r = rooms(c, branch); who = scheduler(c, branch); wait = [x["body"] for x in store.worked(c, "promise-line") if x["body"]["branch"] == branch and not x["body"]["promised"] and not x["body"]["started"] and x["body"]["status"] in ("accepted", "waiting")]; k.note(c, "read", "Openings", branch=branch)
        day = a_day(a.get("day")); day = day if day and day >= now.date() else None; want = [x for x in a.getlist("need") if x in SERVICES]; Q = lambda **q: "/partners/openings?" + urlencode({"branch": branch, **q}, doseq=True); weeks = sorted({w for _, w in r})
        answer = d.panel("Your answer", d.sub("Pick a day and a service", "FAITH looks at what the scheduler posted for that week."))
        if day and want:
            w = monday(day).isoformat(); got = [(x, r.get((x, w))) for x in want]; unknown = [x for x, y in got if y is None]; none = [x for x, y in got if y is not None and not left(y)]
            if unknown: title, words, tone = "Can't tell", f"Nobody has posted the week of {short_day(w)} for {' or '.join('an ' + SERVICES[x] if SERVICES[x][0] in 'ao' else 'a ' + SERVICES[x] for x in unknown)}. {ask_line(who)}", "warn"
            elif none:
                later = next((y for y in weeks if y >= w and all((x, y) in r and left(r[(x, y)]) for x in want)), None); title, words, tone = f"No {' or '.join(SERVICES[x] for x in none)} is open that week", (f"The first real opening is the week of {short_day(later)}." if later else f"No later week is posted yet, so there's nothing to offer. {ask_line(who)}"), "red"
            else: title, words, tone = "Yes, that week is open", ", ".join(f"{left(y)} for a {SERVICES[x]}" for x, y in got) + ". It isn't a booking until a scheduler says so.", "mint"
            age = min((y["said_at"] for _, y in got if y), default=None); ok = tone == "mint" and k.may_write("promises")
            answer = d.panel("Your answer", d.stack(d.note(title, words, tone), d.row("Asked for", f"{nice_day(day.isoformat())}, {' and '.join(SERVICES[x] for x in want)}"), d.row("How old this is", f"{clock(age)}, {many(round((now - moment(age)).total_seconds() / 3600), 'hour')} ago" if age else "Nobody has posted it"),
                d.btn("Promise this start", open="promise", tone="primary", off=None if ok and wait else "Nobody is open, so there's nothing to promise" if tone != "mint" else "No referral in this branch is waiting for a start" if not wait else "Your job can read this and not change it")))
        else: ok = False
        ask = d.panel("What the office wants", el("form", el("input", type="hidden", name="branch", value=branch), d.say("day", "The day they asked for", "date", day.isoformat() if day else "", need=True, min=now.date().isoformat()), el("fieldset", el("legend", "Who they need"), d.wrap("flex", *[el("label", el("input", type="checkbox", name="need", value=x, checked=x in want), " ", n[:1].upper() + n[1:], cls="check") for x, n in SERVICES.items()]), cls="asks"), el("button", "Look", cls="btn primary"), action="/partners/openings", cls="asks"))
        cell = lambda x, w: (lambda y: j(el("b", left(y) if left(y) else "None", cls="" if left(y) else "red"), d.wrap("muted small", f"{y['open']} posted, {y['promised_since']} promised" if y["promised_since"] else f"posted {clock(y['said_at'])}")) if y else el("span", "Not posted", cls="muted"))(r.get((x, w)))
        table = d.flush(f"{branch}, by service and week", d.table(["Service", *[f"Week of {short_day(w)}" for w in weeks]], [[el("b", n[:1].upper() + n[1:]), *[cell(x, w) for w in weeks]] for x, n in SERVICES.items()], stacks=True) if weeks else d.wrap("pad", d.note("Can't tell", f"Nobody has posted this week's openings. {ask_line(who)}", "warn")), d.txt(ask_line(who)))
        form = d.dialog("promise", "Promise this start", d.form("/partners/openings/promise", d.say("referral", "Which referral", options=[(x["referral"], f"{x['referral']} · {plain(x['office_name'])} · came {short_day(x['came'][:10])}") for x in sorted(wait, key=lambda x: x["came"], reverse=True)], need=True), d.note("What you saw", f"{', '.join(f'{left(r[(x, monday(day).isoformat())])} for a {SERVICES[x]}' for x in want)} the week of {short_day(monday(day))}. This is kept with the promise.", "cyan"), save="Promise it", branch=branch, day=day.isoformat(), need=",".join(want))) if ok and wait else None
        return k.desk("OPN", j(branch_pick(branch, Q), d.cols(1, 1, ask, answer), table), actions=[d.btn("This week's five", k.url("PRF")) if k.url("PRF") else "", d.btn("Partner pages", k.url("BD01"), "primary") if k.url("BD01") else ""], dialogs=[form] if form else ())
    def branch_pick(on, Q): return d.wrap("flex pad", *[d.btn(x, Q(branch=x), "primary" if on == x else "") for x in mine()]) if len(mine()) > 1 else ""

    @k.change("/partners/openings/promise", writes="promises")
    def promise_start():
        k.fresh(whole=True); q = request.form; branch, day, want = q.get("branch"), a_day(q.get("day")), [x for x in (q.get("need") or "").split(",") if x in SERVICES]
        if branch not in mine() or not day or not want: return k.back("Pick the day and the service first.", to="/partners/openings")
        to = "/partners/openings?" + urlencode(dict(branch=branch, day=day.isoformat(), need=want), doseq=True)
        with k.seen() as c:
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("openings " + branch,)); now = k.now(c); r = rooms(c, branch); w = monday(day).isoformat(); x = next((x["body"] | {"patient": x["patient"]} for x in store.worked(c, "promise-line", key=q.get("referral"))), None)
            fresh = Counter(z for p in store.find(c, "promises") if p["branch"] == branch and p["last_known"] >= moment(monday(now.date())) and monday(date.fromisoformat(p["body"]["promised_start"])).isoformat() == w for z in p["body"]["disciplines"])          # counted from the records themselves, so two people can't promise the last opening
            if not x or x["branch"] != branch or x["promised"] or x["started"]: return k.back("Pick a referral that hasn't started and has no promise yet.", to=to)
            if day < now.date(): return k.back("That day has passed.", to=to)
            room = {z: r[(z, w)]["open"] - max(fresh[z], r[(z, w)]["promised_since"]) if (z, w) in r else None for z in want}
            if any(v is None or v < 1 for v in room.values()): return k.back("Nobody is open for that any more. Look again before you promise it.", to=to)
            key = store.new_key("promise"); store.put(c, "promises", key, dict(promise_id=key, referral_id=x["referral"], patient_id=x["patient"], rep=g.me["person_id"], made=now.date().isoformat(), promised_start=day.isoformat(), disciplines=want, openings_that_week=min(room.values()), seen_at=now.isoformat(timespec="minutes"), made_up=True), x["patient"], branch, why="A start promised to an office"); k.note(c, "changed", "A start promised to an office", referral=x["referral"])
        return k.back(f"Promised for {short_day(day)}. A scheduler still has to book it.", to=k.url("BD03", office=x["office"], promise=x["referral"]))

    # ---- PRF, the week's five (HH-710)

    @new(k, app, "PRF", "/partners/five", ["partner-five", "promise-line"], "The week's five", "The five referrals where the promise and the result were furthest apart, for both leads.", "Worst first: never started, then days apart, then nobody open, then pages missing. Both leads say yes to one change, and the next week opens with whether it worked.", role="Business development and clinical leads")
    def five():
        k.fresh(whole=True); a = request.args; branch = a.get("branch") if a.get("branch") in mine() else mine()[0]
        with k.seen() as c: l = sorted((r["body"] for r in store.worked(c, "partner-five") if r["body"]["branch"] == branch), key=lambda b: b["week"]); now = k.now(c); k.note(c, "read", "The week's five", branch=branch)
        weeks = [b["week"] for b in l]; b = next((x for x in l if x["week"] == a.get("week")), l[-1] if l else None); Q = lambda **q: "/partners/five?" + urlencode({"branch": branch, **q})
        if not b: return k.desk("PRF", j(branch_pick(branch, Q), d.panel("No finished week yet", d.sub("Nothing to look at", "The first list comes when a week with a promised start is over."))))
        i = weeks.index(b["week"]); ag, last, n = b["agreed"], b["last"], b["counts"]; both = ag and ag["sales_yes"] and ag["care_yes"]; side = "sales" if g.me["role"] in SALES else "care" if g.me["role"] in CARE else None; can = k.may_write("partner-week") and side
        before = d.panel("Last week's change", d.stack(d.sub(last["change"], f"From the week of {short_day(last['week'])}"), d.note("Did it work?", last["says"], "mint" if last["was"] is not None and last["now"] < last["was"] else "warn" if last["was"] is not None and last["now"] > last["was"] else "cyan"))) if last else ""
        def one(x): w = [*[(t, "Business development") for t in x["sales"]], *[(t, "Clinical and office") for t in x["care"]]]; s = {y["step"]: y for y in x["steps"]}; far = s["Started"]["apart"]; return d.R(j(el("b", x["referral"]), d.wrap("muted small", plain(x["office_name"]))), s["Promised"]["words"], j(s["Arrived"]["words"], d.wrap("muted small", ", ".join(s["Arrived"]["missing"])) if s["Arrived"]["missing"] else ""), d.tag("Nobody open", "warn") if x["no_staff"] else "Open", j(s["Started"]["words"], d.wrap("red small", f"{many(abs(far), 'day')} {'after' if far > 0 else 'before'}") if far else ""), s["Result"]["words"], j(d.wrap("small", el("b", side_ + ": "), t) for t, side_ in w) if w else el("span", "Pages only", cls="muted"), href=k.url("BD03", office=x["office"], promise=x["referral"]))
        table = d.flush(f"Week of {short_day(b['week'])}", d.table(["Referral", "Promised", "Arrived", "Staff", "Started", "Result", "Weak spot"], [one(x) for x in b["five"]], empty="Every promise this week was kept, and every packet was whole.", stacks=True), d.tag(f"{len(b['five'])} of {n['promised']}", "cyan"))
        state = d.stack(d.sub(ag["change"], f"Written by {ag['by_name']}, {clock(ag['at'])}. Counted by: {COUNTS.get(ag['counts'], 'the two leads')[:1].lower() + COUNTS.get(ag['counts'], 'the two leads')[1:]}."), d.row("Business development", el("b", ag["sales_yes"]["name"], cls="mint") if ag["sales_yes"] else el("b", "Hasn't said yes", cls="warn")), d.row("Clinical", el("b", ag["care_yes"]["name"], cls="mint") if ag["care_yes"] else el("b", "Hasn't said yes", cls="warn")),
            d.note("Agreed", "Next week's page opens with whether it worked.", "mint") if both else d.do("Yes, that's the change", "/partners/five/yes", "primary", branch=branch, week=b["week"]) if can and not ag[side + "_yes"] else d.note("Waiting on the other lead", "It counts once both say yes.", "cyan")) if ag else d.stack(d.sub("Nothing agreed yet", "One change, with a name on it. The other lead says yes on this same page."), d.btn("Write the change", open="change", tone="primary", off=None if can else "The two leads write this"))
        form = d.dialog("change", "One change for next week", d.form("/partners/five/change", d.say("change", "What changes, in one sentence", rows=3, need=True), d.say("counts", "How you'll know it worked", options=[(x, f"{t}: {n[x]} of {n['promised']} this week") for x, t in COUNTS.items()], need=True), d.txt("Your yes is saved with it. The other lead still has to say theirs."), save="Save it", branch=branch, week=b["week"])) if can and not ag else None
        counts = d.stats(*[(t, n[x], f"of {many(n['promised'], 'promise')}", "warn" if n[x] else "mint") for x, t in COUNTS.items()])
        return k.desk("PRF", j(branch_pick(branch, Q), d.stack(before, counts, table, d.panel("One change", state)) if last else d.stack(counts, table, d.panel("One change", state))), actions=[d.btn("Week before", Q(week=weeks[i - 1]) if i else None, off=None if i else "This is the first week"), d.btn("Week after", Q(week=weeks[i + 1]) if i + 1 < len(weeks) else None, off=None if i + 1 < len(weeks) else "This is the last finished week"), d.btn("Openings", k.url("OPN"), "primary") if k.url("OPN") else ""], dialogs=[form] if form else ())

    def week_key(branch, week): return f"{branch}:{week}"
    def lead(): return "sales" if g.me["role"] in SALES else "care" if g.me["role"] in CARE else None
    def that_week(c, branch, week): return next((r["body"] for r in store.worked(c, "partner-five", key=week_key(branch, week))), None) if branch in mine() else None
    @k.change("/partners/five/change", writes="partner-week", only=SALES + CARE)
    def write_change():
        k.fresh(whole=True); branch, week = request.form.get("branch"), request.form.get("week"); to = "/partners/five?" + urlencode(dict(branch=branch or "", week=week or "")); words, counts = said("change"), request.form.get("counts")
        with k.seen() as c:
            b = that_week(c, branch, week)
            if not b: return k.refuse("A week's five", None, 404)
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("five " + week_key(branch, week),))
            if store.get(c, "partner-week", week_key(branch, week)): return k.back("Somebody already wrote this week's change. Read theirs first.", to=to)
            if len(words) < 8 or counts not in COUNTS: return k.back("Say what changes, and pick how you'll know.", again=True, to=to)
            yes = dict(who=g.me["person_id"], name=g.me["name"], at=k.now(c).isoformat(timespec="minutes")); store.put(c, "partner-week", week_key(branch, week), dict(branch=branch, week=week, change=words, counts=counts, by=g.me["person_id"], by_name=g.me["name"], at=yes["at"], referrals=[x["referral"] for x in b["five"]], sales_yes=yes if lead() == "sales" else None, care_yes=yes if lead() == "care" else None), branch=branch, why="One change both leads agree on"); k.note(c, "changed", "The week's change", branch=branch, week=week)
        return k.back("Saved with your yes. The other lead still has to say theirs.", to=to)
    @k.change("/partners/five/yes", writes="partner-week", only=SALES + CARE)
    def say_yes():
        branch, week = request.form.get("branch"), request.form.get("week"); to = "/partners/five?" + urlencode(dict(branch=branch or "", week=week or ""))
        with k.seen() as c:
            key = week_key(branch, week); c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("five " + key,)); r = store.get(c, "partner-week", key) if branch in mine() else None
            if not r: return k.refuse("A week's five", None, 404)
            if r[lead() + "_yes"]: return k.back("Your side already said yes.", to=to)
            store.put(c, "partner-week", key, {lead() + "_yes": dict(who=g.me["person_id"], name=g.me["name"], at=k.now(c).isoformat(timespec="minutes"))}, branch=branch, why="One change both leads agree on"); k.note(c, "changed", "The week's change", branch=branch, week=week)
        return k.back("Agreed by both. Next week's page opens with whether it worked.", to=to)

    # ---- EX02, where referrals come from and why some don't become patients

    def span(c, l):
        """The month asked for, or the last one that closed."""
        now = k.now(c); months = sorted({x["day"][:7] for x in l}) or [f"{now:%Y-%m}"]; past = [m for m in months if m < f"{now:%Y-%m}"]; m = request.args.get("month"); return now, months, m if m in months or m == "all" else past[-1] if past else "all"
    def called(m, now): return "Since the first one" if m == "all" else date.fromisoformat(m + "-01").strftime("%B %Y") + (" so far" if m == f"{now:%Y-%m}" else "")
    def month_pick(m, months, now, Q): return el("select", *[el("option", called(x, now), value=Q(month=x), selected=x == m) for x in [*reversed(months), "all"]], cls="btn", aria_label="Month", data_go=True)
    def branch_select(b, Q): return el("select", *[el("option", x or "All branches", value=Q(branch=x), selected=(b or "") == x) for x in ("", *mine())], cls="btn", aria_label="Branch", data_go=True) if len(mine()) > 1 else ""

    @k.screen("EX02", needs=["partner", "referral-line"])
    def relationships():
        k.fresh(whole=True); a = request.args
        with k.seen() as c: l = lines(c); now, months, m = span(c, l); offs = {r["key"]: r["body"] for r in store.worked(c, "partner")}; k.note(c, "read", "Referral relationships")
        branch = a.get("branch") if a.get("branch") in mine() else None; pick = a.get("why") if a.get("why") in OUTCOMES else None; t = [x for x in l if (m == "all" or x["day"][:7] == m) and (not branch or x["branch"] == branch)]; n = len(t); by = Counter(x["outcome"] for x in t); Q = lambda **q: request.path + "?" + urlencode({x: y for x, y in {"month": m, "branch": branch or "", "why": pick or "", **q}.items() if y})
        rows = [(o, by[o], TONE.get(o, "violet" if o == "Coverage" else "mute")) for o in OUTCOMES if by[o]]; src = Counter(x["office"] for x in t); due = sum(1 for o in src if o in offs and (offs[o]["one_fix"] and not any(z["state"] in ("waiting", "watching") for z in offs[o]["fixes"]))); big = src.most_common(1)
        tone_ = {"Admitted": "mint", "No capacity": "warn", "Patient choice": "cyan", "Outside our area": "violet"}; whole_ = el("div", *[el("i", cls=tone_.get(o, "mute"), style=f"width:{100 * c_ / n:.3f}%", title=o) for o, c_, _ in rows], cls="trackline", style="height:12px") if n else ""
        table = d.table(["Source", "Sent", "Admitted", "No capacity"], [d.R(j(el("b", plain(offs[o]["name"]) if o in offs else o), d.wrap("muted small", offs[o]["kind"]) if o in offs else ""), c_, sum(x["office"] == o and x["outcome"] == "Admitted" for x in t), sum(x["office"] == o and x["outcome"] == "No capacity" for x in t), href=k.url("BD01", office=o)) for o, c_ in src.most_common(None if a.get("all") else 6)], stacks=True)
        behind = d.flush(f"{pick}: the referrals", d.table(["Referral", "From", "Came in", "Why"], [d.R(x["referral"], plain(x["office_name"]), short_day(x["day"]), x["why"] or "Not decided yet" if pick != "Admitted" else f"First visit {short_day(x['started'][:10])}", href=k.url("BD03", office=x["office"], promise=x["referral"]) if x.get("promised") else k.url("BD01", office=x["office"])) for x in sorted((x for x in t if x["outcome"] == pick), key=lambda x: x["came"])[:40]], stacks=True), d.btn("Close", Q(why=""))) if pick else ""
        return k.desk("EX02", j(d.stats(("Referrals", n, many(len(src), "office"), "cyan"), ("Admitted", by["Admitted"], f"{pct(by['Admitted'], n)} of referrals" if n else "", "mint"), ("No capacity", by["No capacity"], "Only where the record says nobody was open", "warn"), ("Requests to make", due, "Offices with a gap that keeps coming back", "violet")),
            d.cols(1.65, 1, d.panel("What became of them", d.stack(j(el("a", el("span", o), el("div", el("i", cls=tone_.get(o, "mute"), style=f"width:{100 * c_ / n:.2f}%"), cls="trackline", style="height:9px"), el("b", f"{c_} / {pct(c_, n)}", cls=tone_.get(o, "")), cls="barrow", href=Q(why=o)) for o, c_, _ in rows), whole_, d.note("One outcome per referral", "Somebody who turned us down may have gone anywhere, so FAITH doesn't guess where. Percentages are rounded one at a time.", "cyan")), d.txt(called(m, now))),
                d.stack(d.flush("Where they come from", table, d.btn("Fewer" if a.get("all") else "Every office", Q(all="" if a.get("all") else "1")) if len(src) > 6 else ""), d.panel("Market context", d.stack(d.row("Largest source", el("b", f"{plain(offs[big[0][0]]['name']) if big and big[0][0] in offs else ''}, {pct(big[0][1], n)}") if big else "None"), d.row("Everyone who needed home health here", d.tag("Nobody has that count", "warn")), d.row("Our share of it", d.tag("Not shown", "mute"))))) ), behind),
            actions=[month_pick(m, months, now, Q), branch_select(branch, Q), d.btn("See what was open", k.url("EX07", month=m) or k.url("OPN"), "primary")], title="Referral relationships")

    # ---- EX07, what more staff could have taken

    SCENARIOS = {"PT1": ("One physical therapist, five days a week", "PT", 5), "PT.5": ("One physical therapist, two days a week", "PT", 2), "RN1": ("One flexible nurse shift", "SN", 3)}
    @k.screen("EX07", needs=["partner", "referral-line"])
    def markets():
        k.fresh(whole=True); a = request.args
        with k.seen() as c: l = lines(c); now, months, m = span(c, l); lines_ = {r["body"]["referral"]: r["body"] for r in store.worked(c, "promise-line")}; k.note(c, "read", "Market development")
        quarter = a.get("span", "quarter") == "quarter"; end = months[-1] if m == "all" else m; keep = [x for x in months if x <= end][-3:] if quarter else [end]; Q = lambda **q: request.path + "?" + urlencode({x: y for x, y in {"month": end, "span": "quarter" if quarter else "month", **{x: a.get(x) for x in ("area", "with")}, **q}.items() if y})
        t = [x for x in l if x["day"][:7] in keep]; n = len(t); by = Counter(x["outcome"] for x in t); no = [x for x in t if x["outcome"] not in ("Admitted", "Still pending")]; lost = lambda b: sum(x["outcome"] == "No capacity" and x["branch"] == b for x in t); areas = mine(); area = a.get("area") if a.get("area") in areas else max(areas, key=lambda b: (lost(b), -areas.index(b))); pick = a.get("with") if a.get("with") in SCENARIOS else "PT1"; name, disc, slots = SCENARIOS[pick]
        def row(b, x): return [x and el("b", b), len(x), sum(y["outcome"] == "Admitted" for y in x), sum(y["outcome"] == "No capacity" for y in x), sum(y["outcome"] == "Still pending" for y in x)]
        head = f"{called(keep[0], now)} to {called(keep[-1], now)}" if len(keep) > 1 else called(keep[0], now); short = [x for x in t if x["branch"] == area and x["outcome"] == "No capacity"]; empty_ = [y for x in t if x["branch"] == area for y in [lines_.get(x["referral"])] if y and disc in y["no_staff"]]
        fits = [x for x in short if disc == "PT" and "therap" in (x["why"] or "").lower() or disc == "SN" and "nurse" in (x["why"] or "").lower()]; weeks = Counter(monday(date.fromisoformat(x["day"])) for x in fits); covered = sum(min(c_, slots) for c_ in weeks.values())
        side = d.panel(f"{area}, what was lost to staffing", d.stack(d.tag("A what-if, not a plan", "violet"), d.sub(f"{many(len(short), 'referral')} had nobody open", f"{sum(x['outcome'] == 'Admitted' and x['branch'] == area for x in t)} admitted of {sum(x['branch'] == area for x in t)} that came in"), d.note("Compare before you add anyone", "More room here still means drives, the same faces for the same patients, and the visits already booked. A patient's own choice stays out of this count.", "cyan"),
            el("div", d.row("Starts promised with nobody open", el("b", len(empty_))), d.row("Everyone who needed home health here", "Nobody has that count"), d.row("Our share of it", d.tag("Not shown", "warn"))), el("div", el("label", "Compare with", fr="with"), el("select", *[el("option", v[0], value=Q(**{"with": x}), selected=x == pick) for x, v in SCENARIOS.items()], cls="btn", id="with", data_go=True)),
            d.note(f"{covered} of {len(short)} would have had somebody", f"{name} opens {slots} first visits a week. FAITH counts a lost referral as covered when it needed that service and its week still had room.", "mint" if covered else "cyan"), d.btn("Open this week's openings", k.url("OPN", branch=area) and k.url("OPN") + "?" + urlencode(dict(branch=area))) if k.url("OPN") else ""))
        rows = [d.R(*row(b, [x for x in t if x["branch"] == b]), href=Q(area=b), on=b == area) for b in areas] + ([[el("b", "Total"), *row("", t)[1:]]] if len(areas) > 1 else []); why = Counter(x["outcome"] for x in no).most_common(); top = why[0][1] if why else 1; tone_ = {"No capacity": "warn", "Patient choice": "cyan", "Outside our area": "violet"}
        return k.desk("EX07", j(d.stats(("New referrals", n, f"Across {many(len(areas), 'branch') if len(areas) == 1 else f'{len(areas)} branches'}", ""), ("Admitted", by["Admitted"], f"{pct(by['Admitted'], n)} of all referrals" if n else "", "mint"), ("No capacity", by["No capacity"], f"{pct(by['No capacity'], len(no))} of those not admitted" if no else "Nobody was turned away", "warn"), ("Still pending", by["Still pending"], "Kept for follow-up", "")),
            d.cols(1.65, 1, d.stack(d.flush("Where the need is", d.table(["Area", "Received", "Admitted", "No capacity", "Pending"], rows, stacks=True), d.txt(head)), d.panel(f"{many(len(no), 'referral')} not admitted", j(el("div", el("span", o), el("div", el("i", cls=tone_.get(o, "mute"), style=f"width:{100 * c_ / top:.2f}%"), cls="trackline", style="height:7px"), el("b", c_), cls="barrow") for o, c_ in why) or d.sub("Every one was admitted", ""))), side)),
            actions=[month_pick(end, months, now, Q), d.btn("One month" if quarter else "Three months", Q(span="month" if quarter else "quarter")), d.btn("Promise review", k.url("PRF") or k.url("BD02"), "primary")])
