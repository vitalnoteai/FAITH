"""The schedule and who can cover (OP05, OP06, and WKS for one patient's ordered weeks), ported from docs/design/faith/1.3/desktop/schedule.js and operations.js.

FAITH lays the people side by side and counts. A scheduler offers a visit to one of them, that person says yes or no, and only a yes puts it on the schedule."""
import re
from datetime import date, datetime, timedelta
from urllib.parse import urlencode
from flask import current_app, g, request
from .. import drafts, engine, field, lists, store
from ..engine.windows import Book, on as day_of, many
from ..cover import NO, OPENS, ROLE, SAME, SHUTS, Day, clash, crowd, length, load, minutes, no_license, offers, put_visit, road, settle, when
from ..ui import desk as d
from ..ui.html import el, j
from ..words import BRANCHES, DISCIPLINE, VISIT, short_day
from .intake import skills_for
from .visit_yes import stands_at

SEES = {"Founder", "Scheduler", "Patient care manager", "Branch manager", "Director of nursing", "Administrator", "Quality lead"}
A, Z = OPENS.hour * 60, SHUTS.hour * 60          # the board runs 8 to 5
TABS = (("", "All staff", None), ("RN", "Nursing", ("RN", "LPN")), ("PT", "PT", ("PT", "PTA")), ("OT", "OT", ("OT", "COTA")), ("AIDE", "Aides", ("AIDE",)), ("more", "More", ("ST", "MSW")))
STATE = {"offered": ("Offered", "violet"), "accepted": ("Accepted", "mint"), "declined": ("Said no", "red"), "expired": ("Ran out", "warn"), "withdrawn": ("Taken back", "mute"), "filled": ("Someone else took it", "mute")}

def clock(m): return f"{m // 60 % 12 or 12}:{m % 60:02d} {'AM' if m < 720 else 'PM'}"          # minutes of the day, the way a person says it
def hm(m): return f"{m // 60:02d}:{m % 60:02d}"
def long_(m): return f"{m // 60} h {m % 60} min" if m >= 60 else f"{m} min"
def n_(n, one, more=None): return f"{n} {one if n == 1 else more or one + 's'}"
def said_time(t): return clock(minutes(t))
def nice(x): x = date.fromisoformat(str(x)[:10]); return f"{x:%A}, {x:%b} {x.day}"
def initial(name): a, *b = name.split(); return f"{a} {b[-1][0]}." if b else a

def laid(day, l, now):
    """One person's visits along the day: (visit, start, end, whether anybody picked that time). One with no time is laid in the next open spot, with the drive before it."""
    fixed = sorted((*w, b["visit_id"]) for b in l if (w := when(b))); at = max(A, (now.hour * 60 + now.minute + 4) // 5 * 5) if day.day == now.date().isoformat() else A; out = [(b, *when(b), True) for b in l if when(b)]
    for b in (b for b in l if not when(b)):
        size, way = length(b["visit_type"], day.took), road(b["visit_type"], day.took); t = at + way
        for a, z, _ in fixed:
            if t < z + way and a < t + size: t = z + way
        out.append((b, t, t + size, False)); at = t + size
    return sorted(out, key=lambda x: x[1])

LEAD = {"SN": "RN", "PT": "PT", "OT": "OT", "ST": "ST", "MSW": "MSW", "AIDE": "AIDE"}          # who does the visits an assistant or a practical nurse can't
KINDS = {"SN": ("NURSE", "RECERT", "DC"), "MSW": ("MSW",), "AIDE": ("AIDE",), **{t: ("EVAL", "THERAPY", "REASSESS", "RECERT", "DISC_DC", "DC") for t in ("PT", "OT", "ST")}}
ROUTINE = ("NURSE", "THERAPY", "AIDE", "MSW")

def ordered_weeks(s, pid):
    """Every week the orders cover from this one on, for each discipline: what was asked for, what's made or missed, what has a day and what still needs one. Counts only, so a scheduler sees them without opening the order."""
    p, ag = engine.chart(s, pid); b = Book(p, ag); out = []; today = b.today
    if not b.eps or b.eps[-1].end: return out
    ep = b.eps[-1]
    for d_, weeks in ep.plan.items():
        mine = [v for v in ep.visits if v["discipline"] == d_ and v["visit_type"] not in ("PRN", "NOT_ADMITTED")]; seen = any(v["status"] == "done" and v["role"] == LEAD[d_] for v in mine) or any(v["status"] == "scheduled" and v["visit_type"] == "EVAL" for v in mine)
        for a, n, _ in weeks:
            z = a + timedelta(6)
            if z < today or not n: continue
            its = [v for v in mine if a <= day_of(v) <= z]; made, missed, late, ahead = sum(v["status"] == "done" for v in its), sum(v["status"] == "missed" for v in its), sum(v["status"] == "scheduled" and day_of(v) < today for v in its), [v for v in its if v["status"] == "scheduled" and day_of(v) >= today]
            out.append(dict(discipline=d_, week=[a.isoformat(), z.isoformat()], ordered=n, made=made, missed=missed, ahead=[dict(date=v["date"], staff=v["staff_id"], type=v["visit_type"], visit=v.key) for v in ahead], need=max(n - made - missed - late - len(ahead), 0), by=b.waits(ep, d_, a, z), usual="EVAL" if d_ in ("PT", "OT", "ST") and not seen else ROUTINE[0] if d_ == "SN" else {"MSW": "MSW", "AIDE": "AIDE"}.get(d_, "THERAPY")))
    return out

def look_after(c, key, kind=None):
    """A visit, a gap or a week that's ordered and has no day yet, whichever the address means. None when it isn't there or isn't theirs to see.
    A gap's address is patient:discipline:first day. The offer's own slot adds which visit of that week it is, so a week that needs two gets two."""
    key = (key or "").partition("#")[0]; now = c.execute("select now_at from agency_clock").fetchone()["now_at"]; today = now.date().isoformat(); gap = next(iter(store.worked(c, "visit-gap", key=key)), None)
    v = store.get(c, "visits", gap["body"]["visit"] if gap and gap["body"]["visit"] else key) if not gap or gap["body"]["visit"] else None
    w = None
    if m := re.fullmatch(r"(MU-\d+):([A-Z]+):(\d{4}-\d\d-\d\d)", key):
        if not gap and not c.execute("select 1 from record where source = 'patients' and patient_id = %s", (m[1],)).fetchone(): return None
        w = next((x for x in ordered_weeks(current_app.k.s, m[1]) if x["discipline"] == m[2] and x["week"][0] == m[3]), None)
        if not gap and w and w["need"]: gap = dict(body=dict(patient=m[1], kind="ahead", visit=None, discipline=m[2], visit_type=w["usual"], count=w["need"], week=w["week"], what=f"{many(w['need'], DISCIPLINE[m[2]].lower() + ' visit')} with no day yet", why=f"The order asks for {w['ordered']} in the week of {short_day(w['week'][0])}. {w['made'] or 'None'} {'is' if w['made'] == 1 else 'are'} made and {len(w['ahead']) or 'none'} {'is' if len(w['ahead']) == 1 else 'are'} on the schedule.", closes="A day and a person"))
    if not gap and not v: return None
    b = gap and gap["body"]; pid = b["patient"] if b else v["patient_id"]; nth = f"#{(w['ordered'] if w else int(b.get('ordered') or b['count'])) - b['count'] + 1}" if b and not b["visit"] and b["kind"] != "short week" else ""; p = c.execute("select branch, body from record where source = 'patients' and patient_id = %s", (pid,)).fetchone()
    if not p: return None
    x = dict(slot=key + nth, gap=gap and key, kind=b and b["kind"], visit=v and v["visit_id"], patient=pid, first=p["body"]["first"], name=f"{p['body']['first']} {p['body']['last']}", language=p["body"].get("language"), town=(p["body"].get("address") or "").split(", ")[1:2] and p["body"]["address"].split(", ")[1], branch=p["branch"], discipline=v["discipline"] if v else b["discipline"],
             role=v["role"] if v else ROLE[b["discipline"]], visit_type=v["visit_type"] if v else b["visit_type"], staff_id=v and v["staff_id"], start=v and v.get("planned_start"), end=v and v.get("planned_end"), what=b["what"] if b else VISIT.get(v["visit_type"], "Visit"), why=b and b["why"], closes=b and b["closes"], count=b["count"] if b else 1, week=b and b.get("week"))
    if b and not v and b["kind"] != "short week":
        t = kind if kind in KINDS.get(x["discipline"], ()) else w["usual"] if w else x["visit_type"]; x["visit_type"] = t
        if t not in ROUTINE: x["role"] = LEAD[x["discipline"]]
        x["kinds"] = KINDS.get(x["discipline"], ())
    if v: monday = date.fromisoformat(v["date"]) - timedelta(date.fromisoformat(v["date"]).weekday()); x["from"], x["to"] = max(today, monday.isoformat()), max((monday + timedelta(6)).isoformat(), v["date"]); x["day"] = v["date"]
    else: x["from"], x["to"] = max(today, b["week"][0]), b["week"][1]; x["day"] = None
    past = x["to"] < today; x["done"] = bool(v and v["status"] != "scheduled"); x["over"] = past
    x["no"] = "That visit was already made or closed." if x["done"] else "That week is over. A visit now takes a new order from the doctor, so ask first." if past else None; x["order"] = c.execute("select body->>'text' t from record where source = 'visits' and record_key = %s", (key,)).fetchone() if v else None
    return x

def routes(app, k):
    def branch(): return g.me["branch"] if g.me["branch"] not in (None, "", "All") else next((b for b in (request.args.get("branch"), request.form.get("branch")) if b in BRANCHES), BRANCHES[0])
    def stamp(now): return f"{now:%A, %B} {now.day}, {now.year}"
    def heads(c, pids): return {r["patient_id"]: r["n"] for r in c.execute("select patient_id, (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients' and patient_id = any(%s)", (list(pids),))}
    def cover_url(key, **q): u = k.url("OP06"); return u and u + "?" + urlencode({"for": key, **{a: b for a, b in q.items() if b}})
    def who_can(day, x): return day.able(dict(x), skills=(), language=x["language"])

    # ---- OP05

    @k.screen("OP05", only=SEES, find=lambda c, ctx: {})
    def board():
        """Everybody's day, side by side. A real time is where it happened. A planned one is where somebody put it. The rest are laid end to end and marked."""
        k.fresh(); a = request.args; br = branch(); role = a.get("role") if a.get("role") in {t[0] for t in TABS} else ""; who = a.get("who", "")
        with k.seen() as c:
            now = k.now(c); today = now.date()
            try: on = date.fromisoformat(a["day"]) if a.get("day") else today
            except ValueError: on = today
            lists.days(c, on.isoformat()); day = Day(c, on.isoformat()); folk = day.board(br); mine = {p["id"]: day.of(p["id"]) for p in folk}; name = heads(c, {b["patient_id"] for l in mine.values() for b in l}); out = {o["visit"]: o for o in day.held if o.get("visit")}; yes = stands_at(c, [b["visit_id"] for l in mine.values() for b in l])
            gaps = [r for r in store.worked(c, "visit-gap") if r["branch"] == br]; gaps.sort(key=lambda r: ({"no word": 0, "no day yet": 1, "short week": 2}[r["body"]["kind"]], r["body"]["opened_at"], r["key"])); gname = heads(c, {r["patient"] for r in gaps})
            k.note(c, "read", "The visit schedule", branch=br, day=day.day)
            near = Day(c, max(on, today).isoformat()) if on < today else day; able = {}
            for r in gaps[:None if a.get("gaps") == "all" else 6]: x = look_after(c, r["key"]); able[r["key"]] = (x, [p for p in who_can(near, x) if p["result"][1] == "mint"]) if x else (None, [])
        folk = [p for p in folk if mine[p["id"]]]; Q = lambda **n: "/operations/schedule?" + urlencode({y: z for y, z in {"day": day.day if on != today else "", "role": role, "who": who, "branch": br if g.me["branch"] in (None, "", "All") else "", **n}.items() if z}); writes = k.may_write("visits")
        trouble = {}
        for p in folk:
            l = laid(day, mine[p["id"]], now); hits = {b["visit_id"] for b, s, e, t in l if t and b["status"] == "scheduled" and any(t2 and b2 is not b and crowd((s, e), b["visit_type"], (s2, e2), b2["visit_type"], day.took) for b2, s2, e2, t2 in l)}; total = load(mine[p["id"]], day.took)
            trouble[p["id"]] = dict(laid=l, hits=hits, off=(p["id"], day.day) in day.gone, total=total, late=[x for x in l if x[2] > Z], left=p.get("left"), untimed=sum(b["status"] == "scheduled" and not t for b, s, e, t in l), license=day.old.get(p["id"]))
        bad = lambda p: (t := trouble[p["id"]]) and ((t["off"] or p["id"] in day.left) and any(b["status"] == "scheduled" for b in mine[p["id"]]), bool(t["hits"]), t["total"] > 480)
        folk.sort(key=lambda p: (tuple(not z for z in bad(p)), p["name"])); inside = lambda t: [p for p in folk if not t[2] or p["role"] in t[2]]; tab = next(t for t in TABS if t[0] == role); show = [p for p in inside(tab) if not who or p["id"] == who]; cut = 6 if a.get("all") != "1" else len(show); rest = len(show) - cut; show = show[:cut]
        cards, lines, times, n = [], [], [], 0
        def tell(b, s, e, t, p):
            """Which color a visit is, the word for it and what to do about it."""
            T = trouble[p["id"]]; o = out.get(b["visit_id"])
            if b["status"] == "done": return "mint", "Done", "Visit made", f"{p['name']} arrived at {said_time(b['start'])} and left at {said_time(b['end'])}." if b.get("start") and b.get("end") else "The visit is written down as made."
            if b.get("start"): return "cyan", "In the home", "Visit started", f"{p['name']} arrived at {said_time(b['start'])}."
            if T["left"] and p["id"] in day.left: return "red", "Conflict", "Nobody can make this yet", f"{p['name']} {T['left']}. Offer it to somebody else."
            if T["off"]: return "red", "Conflict", "Nobody can make this yet", f"{p['name']} is off that day."
            if b["visit_id"] in T["hits"]: return "red", "Conflict", "Two visits at once", "Another visit has the same time. Move one of them or offer it to somebody else."
            if o: return "violet", "Offered", "Waiting for an answer", f"Offered to {next((q['name'] for q in day.folk if q['id'] == o['to']), 'someone')} until {said_time(o['expires'])}. It stays with {p['name']} until they say yes."
            if day.day < today.isoformat(): return "warn", "No word", "Nobody knows if this happened", "There's no note and no reason. Ask, or write down why it wasn't made."
            if t and (y := yes.get(b["visit_id"])): return ("red", "Conflict", y["name"], y["means"] + ".") if y["state"] in ("conflict", "told old", "no cover", "hospital", "order ended", "died") else ("cyan", "Confirmed" if y["state"] == "confirmed" else "Planned", y["name"], y["means"] + ".")          # the same record Visit confirmations and My day show (HH-557)
            return ("cyan", "Planned", "A time is set", "Nobody has confirmed it with the patient in FAITH yet.") if t else ("warn", "No time yet", "Needs a time", "It's drawn in the next open spot. Nobody has picked a time.")
        told = {b["visit_id"]: tell(b, s, e, t, p) for p in show for b, s, e, t in trouble[p["id"]]["laid"] if s < Z}; pick = a.get("pick") if a.get("pick") in told else min(told, key=lambda i: ("red", "violet", "warn", "cyan", "mint").index(told[i][0]), default=None)          # the first one that needs somebody
        for p in show:
            T = trouble[p["id"]]; slots = []; end = A
            for b, s, e, t in T["laid"]:
                tone, tag, lead, why = told.get(b["visit_id"]) or tell(b, s, e, t, p); way = road(b["visit_type"], day.took); full = name.get(b["patient_id"], b["patient_id"]); n += 1
                if s - 5 > end and s < Z: at = max(end, s - way); slots.append(el("span", d.icon("car", 21), cls="sc-slot muted sc-drive", title=f"About {way} minutes of driving, an estimate", style=f"left:calc({(at - A) / 5.4:.2f}% + 3px);width:calc({(s - at) / 5.4:.2f}% - 6px)")) if s - at >= 12 else None
                end = max(end, e); on_ = b["visit_id"] == pick
                span = f"{clock(s)} to {clock(e)}" if t else "No time yet"; url = cover_url(b["visit_id"]) if tag not in ("Done", "In the home") else None
                if s < Z: slots.append(el("button", el("span", initial(full), cls="sc-long"), el("span", full.split()[0], cls="sc-short"), cls=f"sc-slot {tone}" + (" sc-tight" if min(e, Z) - s < 56 else ""), type="button", title=f"{p['name']} · {full} · {span} · {tag}", aria_label=f"{p['name']}, {full}, {span}, {tag}", aria_pressed="true" if on_ else "false", data_toggle="slot", data_show=f"#slot-{len(cards)}", id=f"s{len(cards)}", style=f"left:calc({(max(s, A) - A) / 5.4:.2f}% + 3px);width:calc({max(min(e, Z) - max(s, A), 24) / 5.4:.2f}% - 6px)"))
                go = d.btn(j("Compare staff", d.icon("arrow", 20)), url, "primary") if url else d.btn("Open the chart", f"/patients/{b['patient_id']}") if k.may("patients") else ""
                if s < Z: cards.append(el("section", el("div", d.wrap("sc-pair", el("h2", full), d.tag(tag, tone)), el("p", span, f" · {'' if t else 'about '}{e - s} min · {b['role']}"), el("p", f"{VISIT.get(b['visit_type'], 'Visit')} · {p['name']} · {way} min drive")),
                    el("div", el("b", lead, cls=tone if tone in ("red", "warn", "violet") else None), el("p", why)), d.wrap("sc-next", go), cls="sc-card sc-details", id=f"slot-{len(cards)}", hidden=not on_, aria_live="polite"))
            old = T["license"]; note = " · ".join(x for x in (p["role"], T["left"] or "", no_license(old) if old else "", f"{n_(len(T['late']), 'visit')} past 5 PM" if T["late"] else "", "off today" if T["off"] and on == today else "off that day" if T["off"] else "") if x)
            person = [el("span", "".join(x[0] for x in p["name"].split()[:2])), el("div", el("strong", f"{p['name'][0]}. {p['name'].split()[-1]}"), el("small", note, cls="red" if T["off"] or T["left"] else "warn" if old or T["late"] else None))]; ahead = [(b, s, e, t) for b, s, e, t in T["laid"] if b["status"] == "scheduled" and not b.get("start")]
            can = writes and ahead and on >= today; lines.append(d.wrap("sc-line", el("button", *person, cls="sc-person", type="button", title=f"Give {p['name']}'s day times", data_open=f"times-{p['id']}") if can else d.wrap("sc-person", *person), d.wrap("sc-track", *slots)))
            if can: times.append(d.dialog(f"times-{p['id']}", f"{p['name']}'s day", d.form("/operations/times", d.txt(f"{nice(on)}. FAITH laid these end to end at their usual length, with {long_(sum(road(b['visit_type'], day.took) for b, *_ in ahead))} of driving. Change any of them, then save. Nothing is sent to the patients."),
                *[d.say(f"t_{b['visit_id']}", f"{name.get(b['patient_id'], b['patient_id'])}, {VISIT.get(b['visit_type'], 'visit').lower()}, {'usually ' if not t else ''}{e - s} min", "time", hm(s) if s < 1440 else "") for b, s, e, t in ahead], save="Save these times", staff=p["id"], day=day.day, back=Q(), seen=drafts.marks({f"t_{b['visit_id']}": b.get("planned_start") for b, *_ in ahead}, [f"t_{b['visit_id']}" for b, *_ in ahead]))))
        tabs = el("div", *[el("button", t[1], el("span", len(inside(t))), type="button", aria_pressed="true" if t[0] == role else "false", data_href=Q(role=t[0], who="")) for t in TABS if inside(t) or not t[0]], cls="sc-tabs", role="group", aria_label="Discipline")
        chooser = el("label", d.icon("user", 21), el("select", el("option", "All clinicians", value=Q(who="")), *[el("option", f"{p['name']}, {p['role']}", value=Q(who=p["id"]), selected=p["id"] == who) for p in sorted(inside(tab), key=lambda p: p["name"])], data_go=True, aria_label="Filter by clinician"), d.icon("down", 19), cls="sc-filter")
        step = lambda days, label, ico: el("a", d.icon(ico, 20), el("span", label, cls="tool-caption"), cls="btn sc-step", href=Q(day=(on + timedelta(days)).isoformat(), who=""), title=label, aria_label=label)
        ticks = d.wrap("sc-line", d.wrap("sc-col", "Clinician"), d.wrap("sc-ticks", *[el("span", hm(A + i * 60)) for i in range(10)])); here = now.hour * 60 + now.minute; nowline = on == today and A <= here <= Z
        calendar = d.wrap("sc-card", d.wrap("sc-overflow", d.wrap("sc-calendar" + ("" if nowline else " sc-still"), ticks, *lines or [d.wrap("pad", d.none("Nobody here has a visit that day."))], style=f"--now:{(here - A) / 5.4:.3f}%" if nowline else None)),
            d.wrap("sc-legend", *[el("span", el("i", cls=t), w) for t, w in (("mint", "Done"), ("cyan", "Planned"), ("warn", "Needs a time"), ("red", "Conflict"), ("violet", "Offered"))], el("span", d.icon("car", 21), "Driving, estimated"), d.btn(f"Show {rest} more", Q(all="1")) if rest > 0 else "", d.tag(f"Now {hm(here)}", "cyan") if on == today else d.btn("Back to today", Q(day=""))))
        KIND = {"no word": ("No word", "red"), "no day yet": ("No day yet", "warn"), "short week": ("Week is over", "violet")}
        def fits(r):
            x, l = able.get(r["key"], (None, [])); return d.txt(f"{len(l)} could: {', '.join(p['name'] for p in l[:2])}{' and more' if len(l) > 2 else ''}" if l else "Nobody in the branch is free", "small") if x else ""
        table = d.table(["Patient", "What's missing", "Who's free" + ("" if near.day == today.isoformat() else f" {short_day(near.day)}"), "Status", ""], [[d.sub(gname.get(r["patient"], r["patient"]), r["patient"]), d.sub(r["body"]["what"], r["body"]["why"]), fits(r), d.tag(*KIND[r["body"]["kind"]]), d.btn("Compare staff", cover_url(r["key"])) if cover_url(r["key"]) else ""] for r in gaps if r["key"] in able], empty="Every visit the orders asked for was made, is on the schedule, or has a reason on file.")
        more = d.wrap("pad", d.btn(f"Show all {len(gaps)}", Q(gaps="all"))) if len(gaps) > len(able) else ""; under = d.wrap("screenHTML flow", d.flush("Visits that need somebody", j(table, more), d.tag(f"{len(gaps)} open" if gaps else "None open", "warn" if gaps else "mint")), id="needs")
        top = el("header", el("div", el("h1", "Visit schedule"), el("p", stamp(on), el("span", "·"), f"{now:%-I:%M %p}" if on == today else f"Today is {short_day(today)}")), d.wrap("flex", step(-1, "Previous day", "back"), step(1, "Next day", "chevron"), d.btn(j("Visit confirmations", d.icon("arrow", 20)), k.url("CM01")) if k.url("CM01") else d.btn(j(f"Needs somebody ({len(gaps)})" if gaps else "Nothing needs cover", d.icon("arrow", 20)), "#needs")), cls="sc-title")
        body = d.wrap("sc-root", top, d.wrap("sc-toolbar", tabs, chooser), calendar, *cards, under)
        return k.desk("OP05", body, dialogs=times, custom=True)

    @k.change("/operations/times", writes="visits")
    def times():
        """Somebody picks the times for one person's day. Two that overlap aren't saved."""
        f = request.form; staff, on = f.get("staff", ""), f.get("day", "")
        with k.seen() as c:
            now = k.now(c); c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("day " + staff + on,)); day = Day(c, on) if len(on) == 10 and on[4] == on[7] == "-" else None; mine = {b["visit_id"]: b for b in day.of(staff)} if day else {}
            if not day or on < now.date().isoformat(): return k.back("Times go on today or a day ahead. Nothing was saved.")
            new = {}; name = heads(c, {b["patient_id"] for b in mine.values()}); held = {f"t_{i}": b.get("planned_start") for i, b in mine.items()}; shown = drafts.shown(f.get("seen"))
            for key, v in f.items():
                b = mine.get(key[2:]) if key.startswith("t_") else None
                if b and v and key in shown and shown[key] != drafts.mark(held[key]) and b.get("planned_start") != f"{on}T{v}": return k.back(f"{name.get(b['patient_id'], 'One visit')} {'is at ' + format(datetime.fromisoformat(b['planned_start']), '%-I:%M %p') if b.get('planned_start') else 'has no time'} now. It changed after you opened this, so nothing was saved. Look at it, then save again if yours is right.", box=key)          # an old page never puts an old time back
                if key.startswith("t_") and not b and v: return k.back("One of those visits isn't on this day any more, so nothing was saved. Look again.")
                if not b or not v or b["status"] != "scheduled" or b.get("start") or b.get("planned_start") == f"{on}T{v}": continue          # a start nobody moved keeps its whole window
                try: at = datetime.fromisoformat(f"{on}T{v}")
                except ValueError: return k.back("One of those isn't a time, so nothing was saved.", box=key)
                new[key[2:]] = (at, at + timedelta(minutes=length(b["visit_type"], day.took)))
            all_ = [((s.hour * 60 + s.minute, s.hour * 60 + s.minute + (e - s).seconds // 60), i) for i, (s, e) in new.items()] + [(w, i) for i, b in mine.items() if i not in new and (w := when(b))]; two = next(((i, z) for n, (w, i) in enumerate(all_) for w2, z in all_[n + 1:] if crowd(w, mine[i]["visit_type"], w2, mine[z]["visit_type"], day.took)), None)
            if two: a, b = (name.get(mine[i]["patient_id"], "One patient") for i in two); return k.back(f"{a} and {b} would overlap, so nothing was saved. Move one of them.", box=[f"t_{i}" for i in two])
            n = 0
            for i, (s, e) in new.items():
                b = mine[i]; up = dict(planned_start=s.isoformat(timespec="minutes"), planned_end=e.isoformat(timespec="minutes"))
                if any(b.get(q) != z for q, z in up.items()): store.put(c, "visits", i, {**up, "planned_by": g.me["person_id"], "planned_at": now.isoformat(timespec="minutes")}, b["patient_id"], why="A time for the visit"); n += 1
            k.note(c, "changed", "Visit times", staff=staff, day=on, visits=n)
        return k.back(f"{n_(n, 'time')} saved. The patients haven't been told." if n else "Those times were already saved.")

    # ---- OP06

    @k.screen("OP06", only=SEES, find=lambda c, ctx: {})
    def coverage():
        """One visit that needs somebody, and everyone who might take it."""
        k.fresh(); a = request.args; br = branch(); key = a.get("for") or a.get("gap") or a.get("visit")
        with k.seen() as c:
            now = k.now(c); today = now.date().isoformat(); x = look_after(c, key, a.get("type")) if key else None
            if not x and not key:
                r = min((r for r in store.worked(c, "visit-gap") if r["branch"] == br), key=lambda r: ({"no day yet": 0, "no word": 1, "short week": 2}[r["body"]["kind"]], r["body"]["opened_at"], r["key"]), default=None); x = look_after(c, r["key"]) if r else None
            if not x: k.note(c, "read", "Coverage", branch=br)
            else:
                k.note(c, "read", "Coverage for a visit", x["patient"]); skills = skills_for(x["what"] + " " + x["discipline"], today) if x["discipline"] == "SN" else (); days = [(date.fromisoformat(x["from"]) + timedelta(i)).isoformat() for i in range(max((date.fromisoformat(x["to"]) - date.fromisoformat(x["from"])).days + 1, 1))][:14]
                want = a.get("day") if len(a.get("day", "")) == 10 and a["day"] >= today else None
                if not want and x["day"] and x["day"] >= today: want = x["day"]
                day = l = None
                for y in [want] if want else days if not x["over"] else [today]:
                    try: day = Day(c, y)
                    except Exception: return k.back("That isn't a day.", to="/operations/coverage?for=" + x["slot"])
                    l = day.able(x, skills, x["language"])
                    if any(p["result"][0] == "Available" for p in l): break
                size = length(x["visit_type"], day.took); start = a.get("start") or (x["start"] or "")[11:] if day.day == (x["start"] or day.day)[:10] else a.get("start", "")
                if start:
                    try: s = datetime.fromisoformat(f"{day.day}T{start}"); l = day.able(dict(x, start=s.isoformat(timespec="minutes"), end=(s + timedelta(minutes=size)).isoformat(timespec="minutes")), skills, x["language"])
                    except ValueError: start = ""
                sent = sorted(offers(c, slot=x["slot"]), key=lambda o: o["at"], reverse=True); names = k.names(c); known = heads(c, {b["patient_id"] for p in l for b in p["visits"]}); last = [r["body"] for r in store.find(c, "patient-messages", x["patient"]) if r["body"].get("direction") == "In"][-1:] if k.may("patient-messages") else []
        if not x: return k.desk("OP06", d.panel("Nothing needs cover", d.stack(d.txt("Every visit the orders asked for was made, is on the schedule, or has a reason on file."), d.btn("Back to the schedule", "/operations/schedule"))) if not key else d.panel("That visit isn't here", d.stack(d.txt("It was filled, closed or moved since the page opened."), d.btn("Back to the schedule", "/operations/schedule"))), actions=[d.btn("Staff roster", k.url("OP10") or k.url("IN03") or "/operations/schedule")])
        Q = lambda **n: "/operations/coverage?" + urlencode({y: z for y, z in {"for": x["gap"] or x["slot"], "day": day.day, "start": start, "who": a.get("who", ""), "type": a.get("type", ""), **n}.items() if z}); free = [p for p in l if p["result"][1] == "mint"]; live = [o for o in sent if o["state"] == "offered"]; writes = k.may_write("visit-offer")
        sel = next((p for p in l if p["id"] == a.get("who")), None) or next((p for p in l if not p["now"]), l[0] if l else None); newest = next((o for o in sent if o["state"] in ("accepted", "offered")), sent[0] if sent else None); initials = initial(x["name"])
        def work(p):
            if p["result"][0] == "Off that day": return "Has the day off"
            if p["result"][0] == "Overlap": z = next(b for b in p["busy"] if clash(b[:2], (minutes(f"{day.day}T{start}"), minutes(f"{day.day}T{start}") + size))); return f"{initial(known.get(z[2], z[2]))} until {clock(z[1])}"
            if p["result"][0] == "On hold": return "Another open offer"
            return f"{n_(len(p['visits']), 'visit')}, {long_(p['minutes'])} with this" if p["visits"] else "Nothing else that day"
        table = d.table(["Clinician", "Travel", "Existing work", "Result"], [d.R(d.sub(f"{p['name']}, {p['role']}", "Has it now" if p["now"] else f"Seen {x['first']} {n_(p['made'], 'time')}" if p["made"] else f"New to {x['first']}"), d.u(f"{p['road']} min", "nowrap"), work(p), d.tag(*p["result"]), on=sel is p, data_href=Q(who=p["id"])) for p in l], empty=f"Nobody in {x['branch']} has the license for this visit.")
        state = STATE[newest["state"]] if newest else ("Draft", "warn"); under = f"{names.get(newest['to'], 'Somebody')}{' until ' + said_time(newest['expires']) if newest['state'] == 'offered' else ''}" if newest else "No one contacted"
        top = d.stats(("Visit", clock(minutes(f"{day.day}T{start}")) if start else short_day(day.day), f"{initials} · {x['branch']}" + (f" · {short_day(day.day)}" if start else "")), ("Window", f"{size} min", "Usual length here, last 60 days"), ("Candidates", f"{len(free)} of {len(l)}", "After schedule checks", "cyan"), ("Offer state", state[0], under, state[1]))
        steps = []
        if sel:
            plan = laid(day, sel["visits"], now); put = minutes(f"{day.day}T{start}") if start else None; mine = [(s, e, initial(known.get(b["patient_id"], b["patient_id"])), "cyan" if t else "muted", t) for b, s, e, t in plan]
            if put is None: put = max([e + sel["road"] for _, e, *_ in mine], default=A + sel["road"])
            mine = sorted(mine + [(put, put + size, initials, "violet", bool(start))]); end = A
            for s, e, label, tone, t in mine:
                if s - end >= 10: steps.append((max(end, s - sel["road"]), s, "Drive", "muted", t))
                steps.append((s, e, label, tone, t)); end = max(end, e)
            at = next(i for i, z in enumerate(steps) if z[3] == "violet"); lo = max(0, min(at - 2, len(steps) - 4)); hid = len(steps) - len(steps[lo:lo + 4]); steps = steps[lo:lo + 4]
        seq = d.panel("Proposed sequence", d.stack(d.wrap("routeSteps", *[d.wrap("routeStep", el("span", clock(s) if t else "About " + clock(s), cls=tone), el("b", label), el("em", f"Until {clock(e)}"), style=f"border-top-color:var(--{'line' if tone == 'muted' else tone})") for s, e, label, tone, t in steps]), d.txt("Times that say about aren't picked yet. FAITH laid them end to end." + (f" {n_(hid, 'more stop')} that day." if hid else ""))), f"{sel['name']}, {sel['role']}" if sel else "") if sel else ""
        def answer(o):
            if o["state"] != "offered": return d.tag(*STATE[o["state"]])
            if not writes: return d.tag("Offered", "violet")
            return d.flex(d.do("They said yes", f"/operations/offers/{o['key']}/yes", ask=f"{names.get(o['to'])} told you yes? The visit goes on their schedule and {x['first']} joins their patients."), d.do("They said no", f"/operations/offers/{o['key']}/no"), d.do("Take it back", f"/operations/offers/{o['key']}/back"))
        asked = d.flush("Offers", d.table(["Who", "For", "Sent", "Answer"], [[names.get(o["to"], o["to"]), short_day(o["day"]) + (f", {said_time(o['start'])}" if o.get("start") else ""), f"{short_day(o['at'])}, {said_time(o['at'])}, until {said_time(o['expires'])}", j(answer(o), d.txt(o["words"]) if o.get("words") else "")] for o in sent]), d.tag(f"{len(live)} waiting", "violet") if live else d.tag("None waiting", "mute")) if sent else ""
        off = x["no"] or (None if sel else "There's nobody to offer it to.") or ("They have it already." if sel["now"] else "They have that day off." if sel["result"][0] == "Off that day" else "They already have a visit then. Pick another time or another person." if sel["result"][0] == "Overlap" else "They already have this offer." if any(o["to"] == sel["id"] for o in live) else f"{no_license(sel['license']).capitalize()}. Someone has to put {'the new one' if sel['license']['expires'] else 'one'} on file first." if sel["license"] else None)
        until = min(now + timedelta(hours=1), now.replace(hour=23, minute=59)); lang = x["language"] and x["language"] != "English"
        facts = [("Coverage area", sel["territory"] or x["branch"]), ("Service match", DISCIPLINE.get(x["discipline"], x["discipline"]) + (", " + ", ".join(sel["has"]) if sel["has"] else "")), ("Room left that day", long_(480 - sel["minutes"]) if sel["minutes"] <= 480 else f"Over by {long_(sel['minutes'] - 480)}"), (f"Speaks {x['language']}", d.tag("Yes", "mint") if sel["speaks"] else d.tag("Not on file", "warn")) if lang else None, ("License", d.tag(no_license(sel['license']).removeprefix("license ").capitalize(), "red") if sel["license"] else "On file"), ("Patient preference", "Check before offer")] if sel else []
        side = d.panel(f"{sel['name']}, {sel['role']}", d.stack(d.tag("Candidate only" if not sel["now"] else "Has this visit now", "violet" if not sel["now"] else "cyan"), d.rows([z for z in facts if z]),
            el("form", d.csrf(), d.hidden(slot=x["slot"], to=sel["id"], day=day.day, type=x["visit_type"] if x.get("kinds") else None), d.stack(d.grid(2, d.say("start", "Start time", "time", start), d.say("expires", "Offer expires at", "time", f"{until:%H:%M}", need=True)), d.say("asked", f"{x['first']} said {sel['name'].split()[0]} is OK", "checkbox")), method="post", action="/operations/offers", id="offer", cls="asks", data_ask=f"Offer {x['first']}'s visit on {nice(day.day)} to {sel['name']}? They have to say yes before it's theirs.") if writes and not off else d.note("This can't be offered to them", off, "warn") if writes else "",
            d.note("Patient choice", f"Ask {x['first']} if {sel['name'].split()[0]} can come before you confirm the change." if not sel["made"] else f"{sel['name'].split()[0]} has seen {x['first']} {n_(sel['made'], 'time')}. Still ask before the day changes.")), f"{sel['road']} min away, estimated") if sel else ""
        pickday = d.dialog("when", "Another day or time", el("form", d.hidden(**{"for": x["gap"] or x["slot"], "who": a.get("who") or None}), d.stack(d.txt(f"The order's week runs {short_day(x['from'])} to {short_day(x['to'])}." if not x["over"] else ""), d.say("day", "Day", "date", day.day, min=max(x["from"], today), max=x["to"], need=True), d.say("start", "Start time, if it's picked", "time", start), d.say("type", "Kind of visit", options=[(t, VISIT.get(t, t)) for t in x["kinds"]], value=x["visit_type"]) if x.get("kinds") and len(x["kinds"]) > 1 else "", el("button", "Show who's free", cls="btn primary")), method="get", action="/operations/coverage")) if not x["over"] and not x["done"] else ""
        reason = d.dialog("reason", "Write down why it wasn't made", d.form("/operations/gaps/reason", d.txt(f"{x['what']}. {x['why'] or ''}"), d.say("why", "Why it wasn't made", rows=2, need=True, hint="What the clinician or the patient said"), d.say("day", "The day it should have been", "date", (x["day"] or ""), min=x["week"][0] if x["week"] else None, max=min(x["to"], today), need=True) if not x["visit"] else "", d.say("told", "Who told the doctor, and how", hint="Leave it empty if nobody has yet. It stays on the list until somebody does."), save="Save the reason", slot=x["slot"])) if k.may_write("visits") and x["kind"] in ("no word", "short week") else ""
        ask = d.dialog("ask", f"Ask {names.get(x['staff_id'], '')}", d.form(f"/patients/{x['patient']}/ask", d.say("words", "Your question", rows=3, need=True, value=f"{x['what']} has no note and no reason. Was it made?"), d.say("due", "Answer by", "time"), save="Send the question", to=x["staff_id"], kind="A visit with no word", visit=x["visit"] or "")) if x["kind"] == "no word" and x["staff_id"] and k.may_write("message") else ""
        head = d.wrap("note " + ("red" if x["kind"] == "no word" else "violet" if x["over"] else "warn" if x["gap"] else "cyan"), d.wrap("sc-why", el("div", el("b", f"{x['name']} · {x['what']}"), el("p", x["why"] or f"On {names.get(x['staff_id'], 'nobody')}'s schedule for {nice(x['day'])}."), el("p", x["no"]) if x["no"] else ""), d.flex(d.btn("Ask " + names.get(x["staff_id"], ""), open="ask") if ask else "", d.btn("Write down why", open="reason") if reason else "", d.btn("Another day or time", open="when") if pickday else "", d.btn("Open the chart", f"/patients/{x['patient']}") if k.may("patients") else "")))
        prepare = el("button", "Prepare offer", cls="btn primary", type="submit", form="offer") if writes and sel and not off else d.btn("Prepare offer", tone="primary", off=off or "Only the people who schedule can offer a visit.")
        return k.desk("OP06", j(top, head, d.cols(1.65, 1, j(d.flush("Available staff", table, f"{' or '.join(SAME.get(x['role'], (x['role'],)))} · {x['branch']} · {short_day(day.day)}"), seq, asked), side)), actions=[d.btn("Staff roster", k.url("OP10") or (k.url("IN03") + f"?day={day.day}" if k.url("IN03") else "/operations/schedule")), prepare], dialogs=[pickday, reason, ask], ctx=dict(patientId=x["patient"]))

    # ---- WKS. Nobody drew it. One patient's ordered weeks, so a new patient's visits get their days before the week runs out

    from .growth import new
    @new(k, app, "WKS", "/patients/<patientId>/weeks", ["visits"], "Plan the visits", "Every week the orders cover, what has a day and what still needs one.", "The order says how many. A scheduler finds the person, and only that person's yes puts it on the schedule.", area="Operations", role="Scheduler")
    def weeks_page(patientId):
        k.fresh()
        if g.me["role"] not in SEES | {"RN", "PT", "OT", "ST"}: return k.refuse("Planning visits")
        with k.seen() as c:
            who_ = heads(c, [patientId]).get(patientId)
            if not who_: return k.refuse("That patient", patientId, 404)
            k.note(c, "read", "Ordered weeks", patientId); rows = ordered_weeks(k.s, patientId); names = k.names(c); live = [o for o in offers(c, patient=patientId) if o["state"] == "offered"]
        writes = k.may_write("visit-offer") and k.may_open("OP06"); need = sum(r["need"] for r in rows); parts = []
        for x in DISCIPLINE:
            l = [r for r in rows if r["discipline"] == x]
            if not l: continue
            def find(r):
                if not r["need"]: return d.tag("All set", "mint")
                if not writes: return d.tag(n_(r["need"], "visit") + " to plan", "warn")
                kinds = KINDS.get(x, ()); return el("form", d.hidden(**{"for": f"{patientId}:{x}:{r['week'][0]}"}), d.flex(el("select", *[el("option", VISIT.get(t, t), value=t, selected=t == r["usual"]) for t in kinds], name="type", aria_label=f"Kind of visit, week of {short_day(r['week'][0])}") if len(kinds) > 1 else "", el("button", "Find someone", cls="btn", type="submit")), method="get", action="/operations/coverage")
            parts.append(d.flush(DISCIPLINE[x], d.table(["Week", "Ordered", "Made", "Has a day", "Still needs one", ""], [[d.stack(d.txt(f"{short_day(r['week'][0])} to {short_day(r['week'][1])}"), d.tag("The doctor wants one by " + short_day(r["by"][0]), "warn")) if r["by"] and r["need"] else f"{short_day(r['week'][0])} to {short_day(r['week'][1])}", r["ordered"], r["made"] + r["missed"] and (f"{r['made']}" + (f", {r['missed']} missed" if r["missed"] else "")) or "0", d.stack(*[d.txt(f"{short_day(v['date'])}, {names.get(v['staff'], 'nobody yet')}, {VISIT.get(v['type'], v['type']).lower()}") for v in r["ahead"]]) if r["ahead"] else "None", r["need"] or "None", find(r)] for r in l]), d.tag(n_(sum(r["need"] for r in l), "visit") + " to plan", "warn") if any(r["need"] for r in l) else d.tag("All set", "mint")))
        out_ = d.flush("Offers waiting for an answer", d.table(["Who", "For", "Until"], [[names.get(o["to"], o["to"]), f"{short_day(o['day'])}, {VISIT.get(o['visit_type'], '').lower()}", said_time(o["expires"])] for o in live])) if live else ""
        return k.desk("WKS", j(d.stats(("Patient", who_, patientId), ("Still needs a day", str(need), "In the weeks ahead", "warn" if need else "mint"), ("Has a day", str(sum(len(r["ahead"]) for r in rows)), "On the schedule")), *parts or [d.panel("Nothing to plan", d.txt("No order on file says how often anyone comes from here on. Once a clinician writes the order down, its weeks show here."))], out_), title="Plan the visits", actions=[d.btn("Open the chart", f"/patients/{patientId}") if k.may("patients") else "", d.btn("Back to the schedule", "/operations/schedule")], ctx=dict(patientId=patientId))

    # ---- offers. A scheduler sends one, the clinician answers, and only a yes changes the schedule

    @k.change("/operations/offers", writes="visit-offer")
    def offer():
        f = request.form; to = f.get("to", ""); there = "/operations/coverage?" + urlencode({"for": f.get("slot", "").partition("#")[0], "day": f.get("day", ""), "who": to, **({"type": f["type"]} if f.get("type") else {})}); k.fresh()
        with k.seen() as c:
            now = k.now(c); x = look_after(c, f.get("slot", ""), f.get("type")); names = k.names(c)
            if not x: return k.back("That visit isn't open any more, so nothing was sent.", to="/operations/schedule")
            if x["no"]: return k.back(f"{x['no']} Nothing was sent.", to=there)
            try: on = date.fromisoformat(f.get("day", "")); start = datetime.fromisoformat(f"{on}T{f['start']}") if f.get("start") else None; expires = datetime.fromisoformat(f"{now:%Y-%m-%d}T{f.get('expires', '')}")
            except ValueError: return k.back("One of those isn't a time, so nothing was sent.", box=("start", "expires"))
            if not x["from"] <= on.isoformat() <= x["to"]: return k.back(f"The order's week runs {short_day(x['from'])} to {short_day(x['to'])}, so nothing was sent. Pick a day inside it.", box="day")
            if expires <= now: return k.back("That time has passed today, so nothing was sent. Give them longer to answer.", box="expires")
            if start and start <= now: return k.back("That start time has passed, so nothing was sent.", box="start")
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("slot " + x["slot"],)); day = Day(c, on.isoformat()); end = start and start + timedelta(minutes=length(x["visit_type"], day.took)); t = lambda z: z and z.isoformat(timespec="minutes")
            p = next((p for p in day.able(dict(x, start=t(start), end=t(end)), (), x["language"]) if p["id"] == to), None)
            if not p: return k.back("That person can't make this kind of visit in this branch, so nothing was sent.", to=there)
            if p["now"] and on.isoformat() == x["day"]: return k.back(f"{p['name']} already has this visit.", to=there)
            if p["result"][0] in ("Off that day", "Overlap", "License ended", "No license"): return k.back(f"{p['name']} can't take it: {p['result'][0].lower()}. Nothing was sent.", to=there)
            if any(o["to"] == to and o["state"] == "offered" for o in offers(c, slot=x["slot"])): return k.back(f"{p['name']} already has this offer. Nothing was sent twice.", to=there)
            key = store.put(c, "visit-offer", store.new_key("visit-offer"), {"slot": x["slot"], "gap": x["gap"], "visit": x["visit"], "patient": x["patient"], "branch": x["branch"], "discipline": x["discipline"], "visit_type": x["visit_type"], "day": on.isoformat(), "start": t(start), "end": t(end), "to": to, "from": x["staff_id"], "sent_by": g.me["person_id"], "at": t(now), "expires": t(expires), "asked": f.get("asked") == "yes", "town": x["town"], "minutes": length(x["visit_type"], day.took), "drive": p["road"], "seen": p["made"], "state": "offered"}, x["patient"], x["branch"], why="Offered a visit")
            k.note(c, "changed", "Offered a visit", x["patient"], offer=key, to=to)
        return k.back(f"Offered to {p['name']} until {said_time(t(expires))}. It shows on their phone in FAITH. Nothing moves until they say yes.", to=there)

    @k.change("/operations/offers/<key>/<said>", writes="visit-offer")
    def answered(key, said):
        """The scheduler writes down what they said on the phone, or takes an offer back."""
        if said not in ("yes", "no", "back"): return k.refuse("An offer", code=404)
        with k.seen() as c:
            o = store.get(c, "visit-offer", key)
            if not o: return k.refuse("An offer", code=404)
            why = settle(c, key, o, said, g.me["person_id"], "By phone, written down by scheduling"); name = k.names(c).get(o["to"], "They"); k.note(c, "changed", "Answered an offer", o["patient"], offer=key, said=said, result=why or "done")
        there = "/operations/coverage?" + urlencode({"for": o["slot"].partition("#")[0], "day": o["day"]})
        if why: return k.back(NO.get(why, "That offer is over, so nothing was saved."), to=there)
        return k.back({"yes": f"It's {name}'s now, on {short_day(o['day'])}. Tell the patient who's coming.", "no": f"{name} said no. The visit is still open.", "back": "Taken back. The visit is still open."}[said], to="/operations/schedule?" + urlencode({"day": o["day"]}) if said == "yes" else there)

    @k.change("/my/offers/<key>/<said>")
    def my_answer(key, said):
        """The clinician's own yes or no, from a computer. The phone has the same one."""
        if said not in ("yes", "no"): return k.refuse("An offer", code=404)
        with k.seen() as c:
            try:
                with c.transaction(): got = field.offer(k, c, g.me, dict(offer=key, said=said, words=request.form.get("words")), None)
            except field.No as e: return k.back(str(e))
            k.note(c, "changed", "Answered an offer", got["patient"], offer=key, said=said)
        return k.back(f"It's yours. {short_day(got['day'])} is on your schedule." if said == "yes" else "Scheduling knows you can't.")

    @k.change("/operations/gaps/reason", writes="visits")
    def reason():
        """Why a visit wasn't made. It closes the gap, and the doctor still has to be told."""
        f = request.form; words = " ".join(f.get("why", "").split()); k.fresh(); there = "/operations/coverage?" + urlencode({"for": f.get("slot", "")})
        if len(words) < 4: return k.back("Say why it wasn't made. Nothing was saved.", box="why")
        with k.seen() as c:
            now = k.now(c); c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("slot " + f.get("slot", ""),)); x = look_after(c, f.get("slot", ""))
            if not x or x["kind"] not in ("no word", "short week") or x["done"]: return k.back("That visit is already settled, so nothing was saved.", to="/operations/schedule")
            told = " ".join(f.get("told", "").split()); body = dict(status="missed", missed_reason=words, told=told or None, reason_by=g.me["person_id"], reason_at=now.isoformat(timespec="minutes"))
            if x["visit"]: c.execute("select own_visit(%s)", (x["visit"],)); store.put(c, "visits", x["visit"], body, x["patient"], x["branch"], why="Why a visit wasn't made")
            else:
                on = f.get("day", "")
                if not (x["week"][0] <= on <= min(x["week"][1], now.date().isoformat())): return k.back(f"Pick a day from {short_day(x['week'][0])} to {short_day(x['week'][1])}. Nothing was saved.", box="day")
                put_visit(c, x["patient"], x["branch"], x["discipline"], x["visit_type"], x["role"], None, on, body, "Why a visit wasn't made")
            k.note(c, "changed", "Why a visit wasn't made", x["patient"])
        return k.back("Saved with the reason." if told else "Saved with the reason. The doctor still has to be told, and that stays on the list.", to="/operations/schedule")
