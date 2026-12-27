"""Who's here on one day and what each of them can still take (OP10), and the openings a scheduler posts for new patients.

The day is counted from the schedule, the days off, the licenses on file and the offers already out. How many new patients a week can take is
the scheduler's own word, because they know things a count doesn't, and nobody in business development can promise past it (HH-707)."""
from datetime import date, timedelta
from urllib.parse import urlencode
from flask import g, request
from .. import store
from ..cover import FULL_DAY, SAME, Day, load, road, schedule
from ..engine.lines import many
from ..engine.partners import SERVICES, monday
from ..rules.dates import moment
from ..ui import desk as d
from ..ui.html import el, j
from ..words import DISCIPLINE, LICENSE, short_day
from .schedule import A, BRANCHES, SEES, Z, clock, laid, long_, look_after

OF = {"RN": "SN", "LPN": "SN", "PT": "PT", "PTA": "PT", "OT": "OT", "COTA": "OT", "ST": "ST", "MSW": "MSW", "AIDE": "AIDE"}
AHEAD = 4          # this week and the next three. How far out an agency posts is the agency's own choice, and this is a start
READY = {"off": ("Off that day", "red"), "license": ("No license to work on", "red"), "held": ("Waiting on an offer", "warn"), "full": ("Full", "mute"), "call": ("On call that night", "violet"), "open": ("Open", "mint")}

def people_(n): return f"{n} {'person' if n == 1 else 'people'}"

def routes(app, k):
    def branch(): return g.me["branch"] if g.me["branch"] not in (None, "", "All") else next((b for b in (request.args.get("branch"), request.form.get("branch")) if b in BRANCHES), BRANCHES[0])

    @k.screen("OP10", only=SEES, find=lambda c, ctx: {})
    def team():
        k.fresh(whole=True); a = request.args; br = branch(); kind = a.get("kind") if a.get("kind") in SERVICES else ""
        with k.seen() as c:
            now = k.now(c); today = now.date()
            try: on = max(date.fromisoformat(a["day"]), today) if a.get("day") else today
            except ValueError: on = today
            day = Day(c, on.isoformat()); folk = [p for p in day.folk if p["branch"] == br and (not kind or OF[p["role"]] == kind)]; night = next((r["body"] for r in store.find(c, "on-call", branch=br, date=on.isoformat())), None); names = k.names(c)
            ends = {}          # the license each one works under, and when it runs out
            for r in store.find(c, "credentials"):
                if r["body"]["credential"] == LICENSE.get(next((p["role"] for p in folk if p["id"] == r["body"]["staff_id"]), None)): ends[r["body"]["staff_id"]] = max(ends.get(r["body"]["staff_id"], ""), r["body"]["expires"])
            gaps = [(r, x) for r in store.worked(c, "visit-gap") if r["branch"] == br and (x := look_after(c, r["key"])) and not x["no"] and x["from"] <= on.isoformat() <= x["to"]]
            posted = {(r["body"]["discipline"], r["body"]["week"]): r["body"] for r in store.worked(c, "opening") if r["body"]["branch"] == br}; first = monday(today); weeks = [(first + timedelta(7 * i)).isoformat() for i in range(AHEAD)]
            booked = {}
            for w in weeks:
                for b in schedule(c, w, (date.fromisoformat(w) + timedelta(6)).isoformat()): booked[(b["discipline"], w)] = booked.get((b["discipline"], w), 0) + (b.get("branch") in (None, br))
            k.note(c, "read", "Team availability", branch=br, day=on.isoformat())
        rows = []
        for p in folk:
            mine = day.of(p["id"]); total = load(mine, day.took); held = [o for o in day.held if o["to"] == p["id"]]; state = "off" if (p["id"], day.day) in day.gone else "license" if p["id"] in day.old else "held" if held else "full" if total + 45 > FULL_DAY else "call" if night and p["id"] in (night["nurse"], night["backup"]) else "open"
            rows.append(p | dict(mine=mine, total=total, held=held, state=state, done=sum(b["status"] == "done" for b in mine)))
        order = list(READY)[::-1]; rows.sort(key=lambda p: (order.index(p["state"]), p["total"], p["name"])); Q = lambda **q: "/operations/roster?" + urlencode({x: y for x, y in {"day": on.isoformat() if on != today else "", "kind": kind, "branch": br if g.me["branch"] in (None, "", "All") else "", "who": a.get("who", ""), **q}.items() if y})
        sel = next((p for p in rows if p["id"] == a.get("who")), rows[0] if rows else None); n = lambda *s: sum(p["state"] in s for p in rows); show = rows if a.get("all") else rows[:8] + ([sel] if sel and sel not in rows[:8] else [])
        table = d.flush("Day shift", d.table(["Clinician", "Discipline", "Work that day", "Visits", "Readiness"], [d.R(el("b", p["name"]), p["role"], long_(p["total"]) if p["total"] else "Nothing booked", f"{p['done']} of {len(p['mine'])} done" if p["mine"] else "None", d.tag(*READY[p["state"]]), href=Q(who=p["id"], all=a.get("all")), on=p is sel) for p in show], empty="Nobody in this branch does that.", stacks=True), d.btn("Fewer" if a.get("all") else f"All {len(rows)}", Q(all="" if a.get("all") else "1")) if len(rows) > 8 else d.txt(f"{br} · {people_(len(rows))}"))
        soon = sorted((x for p in rows if (x := (ends.get(p["id"], ""), p["name"]))[0] and on.isoformat() <= x[0] <= (on + timedelta(30)).isoformat())); away = [p for p in rows if p["state"] == "off"]
        limits = d.panel("What to plan around", d.stack(d.row(d.sub("On call that night", f"Backup {names.get(night['backup'], 'nobody')}, manager {names.get(night['manager'], 'nobody')}"), el("b", names.get(night["nurse"], "Nobody"))) if night else d.row("On call that night", d.tag("Nobody yet", "red")), d.row("Off that day", el("b", ", ".join(p["name"] for p in away) if 0 < len(away) < 4 else people_(len(away)) if away else "Nobody")), *[d.row(d.sub(x[1], "License on file ends"), d.tag(short_day(x[0]), "warn")) for x in soon[:4]]))
        if sel:
            left = max(0, FULL_DAY - sel["total"]); plan = laid(day, sel["mine"], now); spot = max([z for _, _, z, _ in plan] + [A] + ([now.hour * 60 + now.minute] if on == today else [])); spot = (spot + 4) // 5 * 5; fits = [(r, x) for r, x in gaps if sel["role"] in SAME.get(x["role"], (x["role"],))]; can = sel["state"] in ("open", "call"); go = k.url("OP06")
            pick = el("form", d.say("for", "Offer them", options=[(r["key"], f"{x['name']} · {x['what']}") for r, x in fits], value=fits[0][0]["key"], need=True), el("input", type="hidden", name="day", value=on.isoformat()), el("button", "Compare staff for this visit", cls="btn primary"), action=go, cls="asks") if fits and can and go else ""
            side = d.panel(f"{sel['name']} · {sel['role']}", d.stack(d.sub(DISCIPLINE[OF[sel["role"]]], f"Home visits · {sel['territory'] or br}"), el("div", d.row("License on file", d.tag(f"Until {short_day(ends[sel['id']])}", "mint" if ends[sel["id"]] >= on.isoformat() else "red") if sel["id"] in ends else d.tag("It has run out", "red") if sel["id"] in day.old else d.tag("None on file", "red" if sel["role"] != "AIDE" else "mute") if k.may("credentials") else el("b", "Hasn't run out")), d.row("Booked", el("b", f"{many(len(sel['mine']), 'visit')}, {long_(sel['total'])}")), d.row("Left of an 8-hour day", el("b", long_(left) if left else "None")), d.row("First open spot", el("b", "Off that day" if sel["state"] == "off" else f"About {clock(spot)}" if spot < Z else "After 5 PM"))),
                pick, d.note("One place, held once", "An offer holds the time until it's answered or runs out. Driving is an estimate, so look at the day first.", "cyan"), d.wrap("flex", d.btn("Open their day", k.url("OP05") + "?" + urlencode({"who": sel["id"], "day": on.isoformat(), "branch": br}) if k.url("OP05") else None)),
                *([d.txt("Nothing that needs cover fits them that day.")] if can and not fits else [])), d.txt("Selected"))
        else: side = d.panel("Nobody to show", d.txt("Pick another service."))
        can_post = k.may_write("open-capacity"); cell = lambda s, w: (lambda y: j(el("b", y["open"] if y["open"] else "None", cls="" if y["open"] else "red"), d.wrap("muted small", f"{many(booked.get((s, w), 0), 'visit')} booked")) if y else j(el("span", "Not posted", cls="warn"), d.wrap("muted small", f"{many(booked.get((s, w), 0), 'visit')} booked")))(posted.get((s, w)))
        posts = d.flush("Openings for new patients", d.table(["Service", *[f"Week of {short_day(w)}" for w in weeks]], [[el("b", t[:1].upper() + t[1:]), *[cell(s, w) for w in weeks]] for s, t in SERVICES.items()], stacks=True), d.btn("Post openings", open="post", tone="primary") if can_post else d.txt("The scheduler posts these"))
        sheet = d.dialog("post", "Post openings", d.form("/operations/roster/openings", d.say("week", "Which week", options=[(w, f"Week of {short_day(w)}") for w in weeks], value=next((w for w in weeks if any((s, w) not in posted for s in SERVICES)), weeks[0]), need=True), d.grid(3, *[d.say(f"n_{s}", t[:1].upper() + t[1:], "number", "", min=0, max=199) for s, t in SERVICES.items()]), d.txt("How many new patients each service can start that week. Leave one empty to keep what's posted. Zero means nobody, and then nobody can promise it."), save="Post them", branch=br)) if can_post else None
        chooser = el("select", el("option", "Every discipline", value=Q(kind="", who="")), *[el("option", t[:1].upper() + t[1:], value=Q(kind=s, who=""), selected=s == kind) for s, t in SERVICES.items()], cls="btn", aria_label="Discipline", data_go=True)
        return k.desk("OP10", j(d.cols(1.65, 1, d.stack(table, limits), side), posts), actions=[d.btn("Day before", Q(day=(on - timedelta(1)).isoformat()), off=None if on > today else "That day is over"), d.btn("Today" if on == today else short_day(on), Q(day="")), d.btn("Day after", Q(day=(on + timedelta(1)).isoformat())), chooser, d.btn("Prepare coverage", (k.url("OP05") or "") + "?" + urlencode(dict(branch=br)) + "#needs", "primary")], dialogs=[sheet] if sheet else ())

    @k.change("/operations/roster/openings", writes="open-capacity")
    def post():
        f = request.form; br = branch(); week = f.get("week", ""); new = {}
        with k.seen() as c:
            now = k.now(c); first = monday(now.date())
            if week not in {(first + timedelta(7 * i)).isoformat() for i in range(AHEAD)}: return k.back("Pick one of the weeks on the page.", again=True)
            for s in SERVICES:
                n = f.get(f"n_{s}", "").strip()
                if n and (not n.isdecimal() or int(n) > 199): return k.back("Each one is a whole number, or empty.", again=True)
                if n: new[s] = int(n)
            if not new: return k.back("Fill in at least one service.", again=True)
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("openings " + br,)); have = {r["body"]["discipline"]: r["key"] for r in store.find(c, "open-capacity", week_of=week) if r["branch"] == br}; end = (date.fromisoformat(week) + timedelta(6)).isoformat(); booked = schedule(c, week, end)
            for s, n in new.items(): store.put(c, "open-capacity", have.get(s) or f"open-{br}-{s}-{week}", dict(branch=br, discipline=s, week_of=week, booked_visits=sum(b["discipline"] == s for b in booked), openings_for_new_patients=n, posted_by=g.me["person_id"], made_up=True), branch=br, why="Openings for new patients")
            k.note(c, "changed", "Openings for new patients", branch=br, week=week)
        return k.back(f"Posted for the week of {short_day(week)}. Business development sees it now.", to="/operations/roster?" + urlencode({"branch": br} if g.me["branch"] in (None, "", "All") else {}))
