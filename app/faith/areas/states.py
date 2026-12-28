"""How a page says what it knows when something's wrong, on the person's own work: lists that came whole, partly, late or not at all (ST01), the search (ST02),
what's left when access ends (ST03), a form with something to fix (ST04), a report somebody hands over (ST05), two changes to one visit (ST06) and picking up after the line dropped (ST08).

Nothing here is a sample. Each page shows the state the person's own records are really in, and the same rules hold on every page they work on:
lists.py for lists, ui.js and kernel.back() for forms, once.py for a press whose answer got lost, drafts.py for a visit that changed under somebody."""
import hashlib, json, secrets
from datetime import date, datetime
from urllib.parse import quote, urlencode
from flask import g, make_response, request
from .. import access, drafts, engine, line, lists, once, outage, store, words
from ..engine.lines import many
from ..kernel import SAFE
from ..ui import desk as d, state as st
from ..ui.html import el, hidden, j, post
from ..words import VISIT, short_day
from . import visit_yes as vy
from .measures import LIVE
from .stuck import FEW

clock = lambda t: f"{datetime.fromisoformat(str(t)[:16].replace(' ', 'T')):%-I:%M %p}"
def stamp(t): return f"{short_day(str(t)[:10])}, {clock(t)}"
FILTERS = {"mine": "Only mine", "due": "Due by today"}
WAY = {"text": "By text", "call": "By phone"}
LABEL = dict(day="Visit date", start="Start", end="End", way="How to ask the patient", why="Reason")

def problems(c, b, x, now, role, week):
    """What has to be fixed before this change can be saved: {box: words}, and what to know if nothing does. The same rules the schedule itself uses."""
    bad, tell = {}, None; day, start, end, way = (x.get(n) or "" for n in ("day", "start", "end", "way"))
    try: on = date.fromisoformat(day)
    except ValueError: on = None; bad["day"] = "Pick a day."
    if on:
        opens, due, name = vy.deadline(c, b)
        if on < now.date(): bad["day"] = "That day has passed. Pick today or a day ahead."
        elif due and (day > due or opens and day < opens): bad["day"] = f"{name} has to happen {'between ' + short_day(opens) + ' and' if opens else 'by'} {short_day(due)}."
        elif week and not week["first"] <= day <= week["last"] and role not in vy.DECIDES: bad["day"] = f"The order covers this visit through {short_day(week['last'])}. The care manager decides about a later day."
    good = lambda t: len(t) == 5 and t[2] == ":" and t.replace(":", "").isdigit() and t < "24:00"
    if not good(start): bad["start"] = "Say when the clinician can start."
    if not good(end): bad["end"] = "Say when it ends."
    if good(start) and good(end) and end <= start: bad["end"] = f"This is before the start. Pick a time after {clock(f'2026-01-01T{start}')}."
    if on and good(start) and "start" not in bad and f"{day}T{start}" <= line.iso(now)[:16] and "day" not in bad: bad["start"] = "That time has already passed."
    if on and not bad:
        stop, tell = vy.trouble(c, b, f"{day}T{start}", f"{day}T{end}")
        if stop: bad["start"] = stop
        elif [f"{day}T{start}", f"{day}T{end}"] == b["window"]: bad["start"] = "That's the time it already has."
    if way not in WAY: bad["way"] = "Pick how the patient will be asked."
    elif way == "text":
        voice = vy.by_voice(b, now)
        if voice: bad["way"] = f"{voice}, so a person calls. Pick a call."
        elif not vy.texts(b): bad["way"] = "This patient can't be texted. Pick a call."
    if x.get("why") not in vy.WHY: bad["why"] = "Pick a reason."
    return bad, tell

def routes(app, k):
    once.routes(app, k)
    many_ = lambda n, one: many(n, one)
    where = lambda: f"{g.me['branch']} branch" if g.me["branch"] not in (None, "", "All") else "All branches"

    # ---- ST01, the lists somebody works from, each in the state it's really in

    def read_one(key):
        """One list as it stands right now: (the list, what came, the rows the filters keep, the filters, when)."""
        x = next((x for x in lists.for_me(k) if x["key"] == key), None)
        if not x: return None
        k.fresh(); on = [n for n in FILTERS if request.args.get(n) == "yes"]
        with k.seen() as c: now = k.now(c); r = x["read"](k, c, now); k.note(c, "read", x["name"], None, found=len(r.rows), missing=r.lost)
        return x, r, [w for w in r.rows if ("mine" not in on or w[4]) and ("due" not in on or w[3] and str(w[3])[:10] <= now.date().isoformat())], on, now

    @k.screen("ST01")
    def queues():
        if request.args.get("list"): return whole_list(request.args["list"])
        l = lists.for_me(k)
        with k.seen() as c: k.note(c, "read", "Your lists")
        def card(x):
            back = next((d.btn(t, u) for s, t in [x["instead"]] if (u := k.url(s))), "")
            return j(el("section", d.flush(x["name"], d.wrap("pbody", st.item("refresh", "cyan", "Reading the list", "", size=44), d.txt("FAITH says what it found when all of it is here.", "muted"), st.bars()), d.tag("Reading", "cyan")), id="list-" + x["key"], data_load="/patterns/queue/" + x["key"], data_name=x["name"], aria_label=x["name"]),
                el("template", d.flush(x["name"], d.wrap("pbody", st.item("close", "red", "Couldn't read this list", "", size=44), d.wrap("st-fill", d.txt(f"The answer didn't come back, so FAITH can't say if any {x['noun']}s are waiting. That isn't the same as none.", "muted")), d.flex(el("button", "Try again", cls="btn", type="button", data_again=True, data_keep="again"), back)), d.tag("Didn't load", "red")), id=f"list-{x['key']}-failed"))
        page = d.wrap("st-lists", *[card(x) for x in l]) if l else d.panel("No lists yet", d.stack(d.txt("Your job doesn't work from a list in FAITH."), d.btn("Back to today", "/")))
        old = el("template", d.wrap("note warn st-old", el("b", "Last good reading ", el("span", "", data_good=True)), el("p", "The newest try didn't come back. This is the list as it stood then, so check before you act on it.")), id="list-old")
        chip = lambda n: el("button", FILTERS[n], cls="btn", type="button", data_with=f"{n}=yes", aria_pressed="false")
        note = d.note("Reading again keeps your filters and your place", "A late answer never replaces a newer one. A list that didn't all come in never says it's empty, and no share is worked out from the part that did.")
        return k.desk("ST01", j(page, note, old, el("p", "", id="lists-told", role="status", cls="muted small", style="margin:0")), title="Your lists", actions=[chip("mine"), chip("due"), el("button", "Read them again", cls="btn primary", type="button", data_again=True)] if l else [])

    @app.get("/patterns/queue/<key>")
    def one_list(key):
        """One list, read by itself, for the card on ST01."""
        got = read_one(key)
        if not got: return k.refuse("A list", None, 404)
        x, r, rows, on, now = got; n = len(r.rows); noun = x["noun"]; url = "/patterns/queue?" + urlencode({"list": key, **dict.fromkeys(on, "yes")}); see = lambda t, u=None: d.btn(t, u or url, data_keep="open", data_now=True)
        few = el("ul", *[el("li", el("a", el("b", w[0]), d.wrap("muted small", w[1]), href=w[2])) for w in rows[:3]])
        if r.lost:
            gone = r.gone[:12]; state, chip, tone, ico, head, body = "part", "Some didn't come in", "warn", "alert", f"{r.expected - r.lost:,} of {r.expected:,} came in", f"{many_(r.lost, noun)} didn't, so FAITH can't say how many are waiting. No share or total is worked out until {'it does' if r.lost == 1 else 'they do'}."
            act = j(el("details", el("summary", "What's missing", cls="btn", data_keep="missing"), el("ul", *[el("li", d.sub(a, b)) for a, b in gone]), d.txt(f"And {r.lost - len(gone)} more.") if r.lost > len(gone) else ""), see("Open what did come"))
        elif r.old: state, chip, tone, ico, head, body, act = "old", f"Last heard {clock(r.old)}", "warn", "clock", "From before the chart stopped", f"At {stamp(r.old)}, {many_(n, noun)} {'was' if n == 1 else 'were'} waiting. The chart hasn't answered since. What your team wrote in FAITH is in here.", see("Open it as it stood")
        elif on and n and not rows: state, chip, tone, ico, head, body, act = "filtered", many_(len(on), "filter"), "violet", "filter", f"No {noun}s match", f"None of them is {' and '.join(f'“{FILTERS[f].lower()}”' for f in on)}. {many_(n, noun)} {'is' if n == 1 else 'are'} here without {'that filter' if len(on) == 1 else 'those filters'}.", el("button", "Clear the filter" if len(on) == 1 else "Clear both filters", cls="btn", type="button", data_clear=True, data_keep="clear")
        elif not n: state, chip, tone, ico, head, body, act = "empty", f"Checked {clock(now)}", "mint", "check", f"No {noun}s waiting", x["none"], see(x["done"], next((u for s in x["sid"] if (u := k.url(s))), None))
        else: state, chip, tone, ico, head, body, act = "whole", f"{len(rows)} of {n}" if on else f"{n:,} open", "cyan", x["ico"], many_(len(rows), noun) + (" match" + ("es" if len(rows) == 1 else "") if on else ""), few, see(f"See {'them all' if n > 1 else 'it'}")
        out = make_response(str(d.flush(x["name"], d.wrap("pbody", st.item(ico, tone, head, "", size=44), d.wrap("st-fill", body if state == "whole" else d.txt(body, "muted")), act, data_state=state, data_at=clock(now), data_count=n, data_shown=len(rows)), d.tag(chip, tone)))); out.headers.update(SAFE); return out

    def whole_list(key):
        """Every row behind one card, so the number on it opens to exactly those rows."""
        got = read_one(key)
        if not got: return k.refuse("A list", None, 404)
        x, r, rows, on, now = got; work = next(((s, u) for s in x["sid"] if (u := k.url(s))), None); Q = lambda f: "?" + urlencode({"list": key, **dict.fromkeys([y for y in FILTERS if (y in on) != (y == f)], "yes")})
        head = d.note(f"{r.expected - r.lost:,} of {r.expected:,} came in", "FAITH can't say this is all of them. " + " ".join(f"{a}. {b}." for a, b in r.gone[:12]) + (f" And {r.lost - 12} more." if r.lost > 12 else ""), "warn") if r.lost else d.note(f"The chart hasn't answered since {stamp(r.old)}", "This is the list as it stood then, with what your team wrote in FAITH since.", "warn") if r.old else ""
        empty = "The filter hides every one of them." if r.rows else d.NOT_ALL if r.lost else x["none"]
        table = d.table(["Who", "What", "Due", ""], [d.R(el("b", w[0]), w[1], (stamp(w[3]) if "T" in str(w[3]) else short_day(w[3])) if w[3] else "", d.tag("Yours", "cyan") if w[4] else "", href=w[2]) for w in rows], empty=empty, stacks=True, id="whole-list", data_total=len(rows))
        return k.desk("ST01", j(head, d.flush(x["name"], j(d.wrap("pbody", d.search_box("#whole-list", "A name, or what it is")) if len(rows) > 12 else "", table), d.tag(f"{len(rows):,} of {len(r.rows):,}" if on else f"{len(rows):,}", "warn" if r.lost else "cyan"))), title=x["name"], actions=[*[d.btn(FILTERS[f], Q(f), aria_current="true" if f in on else None) for f in FILTERS], d.btn("All your lists", "/patterns/queue"), d.btn("Work on them", work[1], "primary") if work else ""])

    # ---- ST02, the same search that opens with Ctrl K

    @k.screen("ST02")
    def search():
        keys = lambda t, *x: d.row(t, d.flex(*x)); K = st.key; may = [t for t, s in (("Patients", "patients"), ("Visits", "visits")) if k.may(s)]
        with k.seen() as c: at = k.now(c)
        left = d.wrap("st-shell", k.seek("page-words"), id="search-here")
        controls = d.panel("Keyboard controls", d.stack(d.rows([]), keys("Open search from any page", K("Ctrl"), "+", K("K")), keys("On a Mac", K("⌘"), "+", K("K")), keys("Pick what to look in", K("Tab")), keys("Move through the matches", K("↑"), K("↓")), keys("Open the one that's picked", K("Enter")), keys("Close, and go back to where you were", K("Esc"))), id="keys")
        scope = d.panel("What it looks in", d.stack(d.sub(f"{where()} · {g.me['role']}", ", ".join([*may, "Screens", "Commands"])), st.inset(st.item("shield", "mint", "Access checked", f"When you search, and again when you open one, {clock(at)}")), d.note("A name you can't open looks like no name at all", "FAITH doesn't say which. When your job or branch changes, what you typed and every match goes away.")))
        return k.desk("ST02", d.cols(1.75, 1, d.flow(left, d.note("Closing it puts you back", "The page, its filters and your place on it stay as they were.")), d.flow(controls, scope)), title="Search and commands", actions=[d.btn("Keyboard help", "#keys"), el("button", "Open the match", cls="btn primary", type="button", data_open_pick=True)])

    # ---- ST03, what's left on a screen when access ends

    @k.screen("ST03")
    def privacy():
        if counts := k.may("measure") and k.may("report"): k.fresh()
        gone = request.args.get("cleared") == "yes"; ref = request.cookies.get("faith_ref", "") if not gone else ""; ref = ref if len(ref) == 7 and ref.replace("-", "").isdigit() else ""
        with k.seen() as c:
            now = k.now(c); boss = c.execute("select name from person where role = 'Administrator' and active and kind = 'person' order by person_id limit 1").fetchone()
            if gone: ref = f"{secrets.randbelow(900) + 100}-{secrets.randbelow(900) + 100}"; k.note(c, "refused", "A page that was open when access changed", None, ref=ref)
            rows = [r["body"] for r in store.worked(c, "measure")] if counts else None
        home = k.home(); at = f"{now:%b %-d, %-I:%M %p}"; small = [r for r in rows or [] if 0 < r["of"] < FEW and r["measure"] in LIVE]
        card = k.closed(ref, at) if ref else st.shell(d.stack(st.badge("lock", "mint", 56), st.headline(f"You're in as {g.me['role']}."), el("p", "Nothing you asked for in the last hour was closed to you. When something is, this is the page you get, and it never says what's behind it.", cls="st-say"),
            st.inset(d.rows([("Agency", where()), ("Current role", g.me["role"]), ("Access checked", at)]))), d.btn("Who can help", open="closed-help"), d.btn("Switch role", "/more") if g.me["real_role"] == "Founder" else "", d.btn(home[0], home[1], "primary", data_first=True))
        note = d.note("What was on your screen is gone", "Your job, your branch or your sign-in changed while a page was open. The page, what you typed on it and your last search were cleared first.", "warn") if gone else d.note("When access ends, the page goes first", "FAITH checks each open page when you come back to it and once a minute. If it isn't yours any more, the page, what you typed and your last search go away. The back button asks again.")
        shared = d.panel("On a shared screen", d.stack(st.inset(st.item("lock", "cyan", "FAITH", "This screen is locked. Enter your password to go on.")), d.sub("What a locked screen shows", "No patient's name, no visit and no time."), d.rows([("Browser tabs and history", "The page's name only"), ("Lock it now", post("/lock", hidden(back="/patterns/permissions"), el("button", "Lock this screen", cls="btn small")))])))
        report = d.panel("Small groups in reports", d.stack(*([d.sub("Nothing is hidden right now", f"Every group on the books has {FEW} or more.")] if rows is not None and not small else [d.row(d.sub(LIVE[r["measure"]]["name"], f"{r['branch']} branch"), d.tag(f"Under {FEW}", "mute")) for r in small[:4]] if small else [d.txt("Your job doesn't open reports.")]),
            d.note("No share for a small group", f"Under {FEW} people, a percent could point at one of them. The page, the download and a shared copy all leave it out."), d.txt("A file somebody already saved on a computer stays there. FAITH can't reach it, so every download is in the log."), d.btn("Open a report", k.url("QA07", report="new")) if k.url("QA07", report="new") else ""))
        return k.desk("ST03", d.cols(1.46, 1, d.flow(card, note), d.flow(shared, report)), title="Access and privacy", actions=[d.btn("Switch role", "/more") if g.me["real_role"] == "Founder" else "", d.btn(home[0], home[1], "primary")], dialogs=[k.helper(ref or "None yet", boss and boss["name"])])

    # ---- ST04, a change to a visit, checked before anything is saved

    def pick(c, now, vid):
        """The visit somebody asked for, the one they have a draft on, or the next one that needs a time."""
        l = [b for b in vy.visits(c, now) if b["status"] == "scheduled" and b["date"] >= now.date().isoformat() and may_time(b)]
        if vid: return next((b for b in l if b["visit"] == vid), None)
        held = [x["visit"] for x in drafts.mine(c)]; return next((b for v in held for b in l if b["visit"] == v), None) or (sorted(l, key=vy.rank)[0] if l else None)
    def may_time(b): return k.may_write("visits") and (g.me["role"] in vy.OFFICE or b["staff"] == g.me["person_id"])

    @k.screen("ST04", needs=["visit-draft"])
    def request_():
        k.fresh(); a = request.args
        with k.seen() as c:
            now = k.now(c); b = pick(c, now, a.get("visit"))
            if a.get("visit") and not b: return k.refuse("A visit", None, 404)
            if not b: return k.desk("ST04", d.panel("No visit to change", d.stack(d.txt("Nothing ahead on the schedule is yours to move."), d.btn("Back to today", "/"))), title="Change a visit")
            x = drafts.of(c, b["visit"]); week = vy.ordered(k.s, b["patient"], b); u = b["window"] or (lambda u: [u["start"], u["end"]])(line.usual(c, b["visit"])); now_ = dict(day=b["date"], start=u[0][11:16], end=u[1][11:16], way="", why=""); f = {n: x.get(n) or "" for n in drafts.BOXES} if x else now_
            checked = bool(x and x.get("state") == "open" and a.get("checked")); bad, tell = problems(c, b, f, now, g.me["role"], week) if checked else ({}, None); k.note(c, "read", "A change to a visit", b["patient"], visit=b["visit"]); asked = [q for q in b["asked"] if q["at"] and q["version"] == b["version"]]
        clin, first = b["staff_name"] or "Nobody yet", b["first"]; service = f"{VISIT.get(b['visit_type'], 'Visit')}, {clin}"
        def box(n, kind="text", options=None, **more):
            no = bad.get(n); at = dict(id="v-" + n, name=n, form="change", aria_invalid="true" if no else None, aria_describedby=f"v-{n}-why" if no else None, **more)
            put = el("select", *[el("option", t, value=v, selected=v == f[n]) for v, t in options], **at) if options else el("input", type=kind, value=f[n], **at)
            return el("label", el("span", LABEL[n]), put, el("small", d.icon("alert", 17), no, cls="st-wrong red", id=f"v-{n}-why") if no else "", cls="ask")
        fixes = d.wrap("note red st-fix", el("b", "One thing needs attention" if len(bad) == 1 else f"{len(bad)} things need attention"), el("p", f"Look at {' and '.join(LABEL[n].lower() for n in bad) if len(bad) < 3 else 'the ones marked below'}. Everything else you typed is saved, and the visit hasn't changed."), role="alert", tabindex="-1", autofocus=True, id="fixes") if bad else ""
        fields = d.stack(d.grid(2, box("day", "date", min=now.date().isoformat()), el("label", el("span", "Visit"), d.wrap("vy-fixed", service), cls="ask")), d.grid(2, box("start", "time"), box("end", "time")), box("way", options=[("", "Choose"), *WAY.items()]), box("why", options=[("", "Choose"), *[(w, w) for w in vy.WHY]]))
        go = f"/patterns/validation/{b['visit']}"; saved = f"Draft {x['n']}, saved at {clock(x['saved_at'])}" if x else "Nothing is saved yet"
        left = d.wrap("panel", d.wrap("phead", el("h3", f"{b['name']}, {vy.long_day(b['date'])}"), d.wrap("meta", d.tag("Draft" if x else "New", "cyan"))), d.wrap("pbody", post(go, hidden(seen=x["base"] if x else b["version"]), d.stack(fixes, fields), id="change", cls="asks")),
            d.wrap("st-foot", d.txt(saved), d.wrap("flex", d.btn("Leave it", k.url("CM05", id=b["visit"]) or "/"), el("button", "Check it", cls="btn primary", name="do", value="check", form="change"))))
        checks = d.panel("What has to be fixed", d.stack(*[el("a", el("b", f"{i:02}", cls="red"), d.sub(LABEL[n], w), href=f"#v-{n}", cls="flex st-jump", data_focus=f"v-{n}") for i, (n, w) in enumerate(bad.items(), 1)] or [d.txt("Nothing yet. Press Check it, and FAITH holds it against the order, the deadlines and the clinician's day.")], d.rows([("Held against the schedule", d.tag("Waiting" if bad or not checked else "Passed", "mute" if bad or not checked else "mint")), ("Messages sent about this time", d.tag(str(len(asked)) if asked else "None", "mute"))])))
        next_ = d.panel("What happens next", d.stack(d.wrap("st-step", el("span", "1", cls="st-num"), d.sub("FAITH checks it again", "The clinician's day, the ordered week and every deadline")), d.wrap("st-step", el("span", "2", cls="st-num"), d.sub("You see it beside the schedule", "Both sides of the change, then you save it")), d.note(f"It's still {vy.span(*b['window']) if b['window'] else 'without a time'}", f"The visit stays as it is until you save the change there. Then {first} and {clin.split()[0]} are asked again.")))
        does = lambda t, v: el("button", t, cls="btn", name="do", value=v, form="change")
        return k.desk("ST04", d.cols(1.58, 1, left, d.flow(checks, next_)), title="Change a visit", actions=[does("Save draft", "save"), does("Discard", "drop") if x else d.btn("Discard", off="There's no draft yet"), el("button", "Check it", cls="btn primary", name="do", value="check", form="change")], ctx={"patientId": b["patient"], "id": b["visit"]})

    @k.change("/patterns/validation/<vid>", writes="visit-draft")
    def request_a_change(vid):
        """Keeps what was typed, whatever it is, and says what has to be fixed. The visit itself doesn't change here."""
        f = request.form; did = f.get("do") if f.get("do") in ("save", "drop", "check") else "check"; k.fresh(); page = f"{k.url('ST04')}?visit={quote(vid)}"
        with k.seen() as c:
            now = k.now(c); b = vy.one(c, vid, now)
            if not b: return k.refuse("A visit", None, 404)
            if not may_time(b): return k.refuse("Another clinician's visit", b["patient"])
            if b["status"] != "scheduled": return k.back("That visit was already made or taken off the schedule. Nothing was saved.", to="/")
            if did == "drop": drafts.close(c, vid, "dropped"); k.note(c, "changed", "Let a draft go", b["patient"], visit=vid); return k.back("The draft is gone. The visit is as it was.", to=page)
            line.lock(c, "visit", vid); v = line.visit_facts(c, vid, b["patient"]); typed = {n: f.get(n, "").strip() for n in drafts.BOXES}; bad = problems(c, b, typed, now, g.me["role"], vy.ordered(k.s, b["patient"], b))[0] if did == "check" else {}
            drafts.keep(c, v, typed, base=f.get("seen"), state="checked" if did == "check" and not bad else "open"); k.note(c, "changed", "A change to a visit, not saved yet", b["patient"], visit=vid, fix=sorted(bad))
        if did == "save": return k.back("The draft is saved. The visit hasn't changed.", to=page)
        return k.back("", to=page + "&checked=yes") if bad else k.back("It fits. Look at both, then save it.", to=f"{k.url('ST06')}?visit={quote(vid)}")

    # ---- ST06, what somebody typed beside what the schedule says now

    @k.screen("ST06", needs=["visit-draft"])
    def conflict():
        k.fresh(); a = request.args
        with k.seen() as c:
            now = k.now(c); held = drafts.mine(c); every = {b["visit"]: b for b in vy.visits(c, now)}; names = k.names(c); ver = {b["visit"]: b["version"] for b in every.values()}
            x = next((x for x in held if x["visit"] == a["visit"]), None) if a.get("visit") else next((x for x in held if ver.get(x["visit"], x["base"]) != x["base"]), held[0] if held else None); b = every.get(x["visit"]) if x else None
            if a.get("visit") and a["visit"] not in every: return k.refuse("A visit", None, 404)
            if x and not b: x = None
            bad, tell = problems(c, b, x, now, g.me["role"], vy.ordered(k.s, b["patient"], b)) if x and b["status"] == "scheduled" else ({}, None); k.note(c, "read", "A draft beside the schedule", b["patient"] if x else None, **({"visit": b["visit"]} if x else {}))
        others = lambda skip=None: d.panel("Your other drafts", d.rows([(d.sub(every[y["visit"]]["name"], f"Saved {stamp(y['saved_at'])}"), d.btn("Open", f"?visit={quote(y['visit'])}")) for y in held if y["visit"] != skip and y["visit"] in every])) if [y for y in held if y["visit"] != skip and y["visit"] in every] else ""
        if not x:
            return k.desk("ST06", j(d.panel("You have no draft waiting", d.stack(st.item("check", "mint", "Nothing you typed is behind the schedule", "When a visit changes after you opened it, the newer one stands and what you typed is kept here."), d.flex(d.btn("Change a visit", k.url("ST04") or "/"), d.btn("Visit confirmations", k.url("CM01")) if k.url("CM01") else ""))), others()), title="Two changes to one visit")
        now_v, base = b["version"], x["base"]; moved = now_v != base; L = {v["n"]: v for v in b["versions"]}; new, was = L[now_v], L.get(base) or b["versions"][0]; over = b["status"] != "scheduled"; first, clin = b["first"], names.get(b["staff"], "Nobody yet")
        mine_ = f"{vy.span(x['day'] + 'T' + x['start'], x['day'] + 'T' + x['end'])}" if len(x["start"]) == len(x["end"]) == 5 and len(x["day"]) == 10 else "Not finished"; y = b["patient_yes"]; good = y and y["good"] == "yes"
        side = lambda ico, t, at, chip, tone, when, day, who: st.inset(st.item(ico, tone, t, at, right=d.tag(chip, tone)), d.wrap("st-big " + tone, when), d.txt(day), d.txt(who), tone="on" if tone == "cyan" else "")
        same = lambda u, w: "Same in both" if u == w else f"{u} became {w}"
        rows = d.rows([("Who's going", same(names.get(was["staff_id"], "Nobody"), clin)), ("Day", same(vy.long_day(was["date"]), vy.long_day(new["date"]))), (f"{first}'s answer", d.tag(f"Yes to version {y['version']}", "mint") if good else d.tag(f"Was for version {y['version']}. Ask again" if y and y["version"] != now_v else f"Said {y['said']}" if y else f"Asked about version {now_v}, no answer yet" if any(q.get("landed") and q.get("version") == now_v for q in b["asked"]) else "Nobody has asked", "warn")), ("Your reason", x["why"] or "Not picked yet")])
        note = d.note("That visit is over", "It was made or taken off the schedule, so there's nothing left to change.", "warn") if over else d.note("What you typed is still here", f"The schedule moved to version {now_v} after you started from version {base}. Nothing you typed was saved over it, and nothing was sent.", "warn") if moved else d.note("Nobody else changed it", f"The schedule is still on version {base}, the one you started from.", "mint")
        fix = d.note("It doesn't fit yet", " ".join(bad.values()), "red") if bad and not over else d.note("Before you save", f"{tell}.", "warn") if tell else ""
        go = f"/communications/visits/{b['visit']}/move"; save = post(go, hidden(seen=now_v, day=x["day"], start=x["start"], end=x["end"], why=x["why"], tell="yes" if x["way"] == "text" else "", back=f"{k.url('ST06')}?visit={b['visit']}"), el("button", f"Save mine over version {now_v}" if moved else "Save the new time", cls="btn primary"), cls="inline") if not bad and not over and k.may_write("visit-time") else d.btn(f"Save mine over version {now_v}" if moved else "Save the new time", tone="primary", off="The visit is over" if over else "Fix your draft first")
        card = d.wrap("st-shell", d.wrap("st-in", d.stack(d.between(st.headline("Somebody changed this visit after you opened it" if moved else "Your change beside the schedule"), d.tag(b["name"], "violet")), note, fix, d.sub(f"When you started: {vy.span(was['planned_start'], was['planned_end'])}", f"Version {base}"),
            d.wrap("st-two", side("edit", "What you typed", f"Kept {stamp(x['saved_at'])}", "Yours", "violet", mine_, vy.long_day(x["day"]) if len(x["day"]) == 10 else "No day", WAY.get(x["way"], "No way to ask picked")), side("refresh", f"The schedule, version {now_v}", f"Since {stamp(new['at'])}", "Stands now", "cyan", vy.span(new["planned_start"], new["planned_end"]), vy.long_day(new["date"]), clin)), rows)),
            d.wrap("st-foot", d.do("Throw mine away", f"/patterns/validation/{b['visit']}", do="drop"), d.wrap("flex", d.btn("Change mine", f"{k.url('ST04')}?visit={b['visit']}") if not over else "", save)))
        did = d.panel("What happened", vy.timeline(vy.story(b, now, names), 4)); choice = d.panel("What you can do", d.stack(st.inset(d.sub("Keep the schedule as it is", f"Version {now_v} stands. Throw yours away.")), st.inset(d.sub("Put yours on top", f"It becomes version {now_v + 1}. {first} and {clin.split()[0]} are asked again.")), d.note("An answer belongs to one version", "A yes to an old time never counts for a new one."), others(b["visit"])))
        return k.desk("ST06", d.cols(1.56, 1, card, d.flow(did, choice)), title="Two changes to one visit" if moved else "Look at both", actions=[d.btn("Open the visit", k.url("CM05", id=b["visit"])) if k.url("CM05", id=b["visit"]) else "", d.btn("Check it again", f"?visit={b['visit']}", "primary")], ctx={"patientId": b["patient"], "id": b["visit"]})

    # ---- ST05, one saved report to one person whose job opens it already

    def may_read(p, kept): s = access.RULES.get(p["role"], {}).get("report"); return s == "all" or s == "branch" and p["branch"] == (kept.get("branch") or None)
    def people_(c, kept): return [p for p in c.execute("select person_id, name, role, branch from person where active and kind = 'person' and person_id <> %s and role <> 'Founder' order by role, name", (g.me["person_id"],)).fetchall() if may_read(p, kept)]
    def seal(key, n, kept, p): return hashlib.sha256(json.dumps([key, n, kept["saved_at"], kept["table"], p["person_id"], p["role"], p["branch"]], default=str).encode()).hexdigest()[:20]          # what the person looked at. Any of it changing means they look again
    def on_file(c): return [dict(r["body"], key=r["key"], n=len([h for h in store.history(c, "report", r["key"]) if h["body"].get("table") is not None])) for r in sorted(store.find(c, "report"), key=lambda r: r["body"]["saved_at"], reverse=True)]

    @k.screen("ST05", needs=["report-share"])
    def release():
        a = request.args
        with k.seen() as c:
            now = k.now(c); l = on_file(c); r = next((r for r in l if r["key"] == a.get("report")), None if a.get("report") else l[0] if l else None)
            if a.get("report") and not r: return k.refuse("A report", None, 404)
            folk = people_(c, r) if r else []; p = next((p for p in folk if p["person_id"] == a.get("to")), folk[0] if folk and not a.get("to") else None); mine_ = [x["body"] for x in store.find(c, "report-share") if r and x["body"]["report"] == r["key"]]; k.note(c, "read", "Sharing a report", report=r["name"] if r else "None saved")
        if not r: return k.desk("ST05", d.panel("No report is saved yet", d.stack(d.txt("Build one and save it. Then it can be shared from here."), d.btn("Build a report", k.url("QA07", report="new") or "/"))), title="Share a report")
        report = f"/quality/reports/{r['key']}"; was = next((x for x in mine_ if p and x["to"] == p["person_id"] and x["version"] == r["n"]), None); said = lambda x: ("Opened " + stamp(x["opened_at"]), "mint") if x.get("opened_at") else ("Not opened yet", "warn")
        choose = el("form", d.grid(2, d.say("report", "Report", options=[(x["key"], f"{x['name']}, {short_day(x['saved_at'])}") for x in l[:40]], value=r["key"], data_send=True), d.say("to", "Who gets it", options=[(q["person_id"], f"{q['name']}, {q['role']}") for q in folk], value=p["person_id"] if p else "", data_send=True) if folk else d.field("Who gets it", "Nobody else's job opens it")), el("noscript", el("button", "Look again", cls="btn small")), method="get", action="/patterns/confirm-release", cls="asks st-choose")
        who = f"{p['name']}, {p['role'].lower()}" if p else "Nobody else's job opens this report"
        note = d.note(f"{p['name'].split()[0]} already has this one", f"It went once, {stamp(was['at'])}. Sharing it again does nothing.", "mint") if was else d.note("Check who it is", "Their job and branch are checked again when you press share. If anything here changes first, nothing goes.", "warn") if p else ""
        send = post("/patterns/confirm-release", hidden(report=r["key"], v=r["n"], to=p["person_id"], seal=seal(r["key"], r["n"], r, p)), el("button", "Share it", cls="btn primary"), cls="inline") if p and not was else d.btn("Share it", off="They have it already" if was else "Nobody to share it with", tone="primary")
        card = d.wrap("st-shell", d.wrap("st-in", d.stack(st.item("file", "violet", "Look before it goes", f"One person, one time · version {r['n']}", size=44, right=el("a", d.icon("close", 22), el("span", "Close", cls="tool-caption"), href=report, cls="iconbox", aria_label="Close, and share nothing", title="Close")), st.headline(f"Share this report with {p['name']}?" if p else "Nobody to share this with"), d.txt(f"It goes on {p['name'].split()[0]}'s list in FAITH and opens the saved report there. No file and no email goes out.") if p else "", choose, st.inset(d.sub(r["name"], f"{r['branch'] + ' branch only' if r.get('branch') else 'Every branch'} · {r['period_words'].lower()} · saved {stamp(r['saved_at'])}"), d.rows([("Who gets it", who), ("How long it lasts", "As long as their job opens reports"), ("Patients or staff by name", d.tag("Left out", "mint"))])), note)),
            d.wrap("st-foot", d.txt("Nothing has gone" if not was else said(was)[0]), d.wrap("flex", d.btn("Cancel", report, data_first=True), send)))
        checks = d.panel("Checked just now", d.rows([("Report", d.tag(f"Version {r['n']}, the newest", "mint")), ("Their job opens reports", d.tag("Yes" if p else "No", "mint" if p else "red")), ("Small groups", d.tag(f"Under {FEW} left out", "mint")), ("Sent on a schedule", d.tag("No", "mute"))]))
        after = d.panel("Who has it", d.stack(*[st.inset(st.item("check" if x.get("opened_at") else "clock", said(x)[1], x["to_name"], f"Version {x['version']}, shared {stamp(x['at'])}. {said(x)[0]}")) for x in sorted(mine_, key=lambda x: x["at"], reverse=True)[:6]] or [d.txt("Nobody yet.")], d.note("It opens in FAITH", "They get an item on their work list, not a file or an email. Their access is checked again each time they open it.")))
        return k.desk("ST05", d.cols(1.45, 1, card, d.flow(checks, after)), title="Share a report", actions=[d.btn("Back to the report", report)])

    @k.change("/patterns/confirm-release", writes="report-share")
    def share_a_report():
        """One report, one person, once. Who they are, what their job opens and the report itself are read again first."""
        f = request.form; to = f"/patterns/confirm-release?{urlencode(dict(report=f.get('report', ''), to=f.get('to', '')))}"
        with k.seen() as c:
            key, who = f.get("report", ""), f.get("to", ""); line.lock(c, "share", key, who); r = next((r for r in on_file(c) if r["key"] == key), None)
            if not r: return k.refuse("A report", None, 404)
            p = next((p for p in people_(c, r) if p["person_id"] == who), None)
            if not p: return k.back("Their job doesn't open this report any more, so nothing went.", to=f"/patterns/confirm-release?report={quote(key)}", again=True)
            id = f"SHARE-{key}-v{f.get('v', '')}-{who}"
            if store.get(c, "report-share", id): return k.back(f"{p['name']} already has it. It went once.", to=to)
            if f.get("seal") != seal(key, r["n"], r, p): return k.back("The report or the person's job changed after you looked, so nothing went. Look again.", to=to, again=True)
            store.put(c, "report-share", id, dict(report=key, version=r["n"], name=r["name"], to=who, to_name=p["name"], by=g.me["person_id"], by_name=g.me["name"], at=line.iso(k.now(c))[:16], opened_at=None), None, r.get("branch") or None, why="Shared a report"); k.note(c, "changed", "Shared a report", report=r["name"], to=who)
        return k.back(f"{p['name']} has it. It's on their list in FAITH.", to=to)

    # ---- ST08, where things stand after the line dropped

    @k.screen("ST08")
    def recovery():
        k.fresh(); me = g.me
        with k.seen() as c:
            now = k.now(c); off = outage.down(c); o = outage.last(c) if k.may("outage") else None; sent = c.execute("select key, path, words, state, said, clock_at, at, ended_at from did_once where person_id = %s order by at desc limit 8", (me["person_id"],)).fetchall()
            held = drafts.mine(c) if k.may("visit-draft") else []; vs = {b["visit"]: b for b in vy.visits(c, now)} if held else {}; behind = [x for x in held if x["visit"] in vs and vs[x["visit"]]["version"] != x["base"]]; s = c.execute("select started, last_used, last_patient from session where token_hash = %s", (me["token_hash"],)).fetchone()
            br = me["branch"] if me["branch"] not in (None, "", "All") else "North"; cov = line.covered(c, br, now) if k.may("on-call") else None; waiting = c.execute("select count(*) n from record where source = 'outage-match' and body->>'state' = 'open'").fetchone()["n"] if k.may("outage-match") else 0
            last = c.execute("select (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients' and record_key = %s", (s["last_patient"],)).fetchone() if s and s["last_patient"] else None; k.note(c, "read", "Picking up where you left off")
        name = lambda x: x["words"] or label(app, x["path"]); lost = [x for x in sent if x["state"] in ("working", "broke")]; top = sent[0] if sent else None
        SAID = {"done": ("Went through", "mint"), "no": ("Turned down", "warn"), "working": ("Still working", "warn"), "broke": ("Can't tell", "red")}
        steps = [("You and your branch", f"{me['role']}, {where()}. Checked {clock(now)}.", "Checked", "mint"), ("The schedule and the chart", f"The chart hasn't answered since {stamp(off)}. FAITH has everything up to then." if off else f"Read again {clock(now)}.", "Not answering" if off else "Current", "warn" if off else "mint"),
            ("The last thing you sent", f"{name(top)}, {clock(top['clock_at'])}. {top['said'] or ''}" if top else "You haven't sent anything in the last three days.", *(SAID[(lost[0] if lost else top)["state"]] if top else ("Nothing", "mute"))),
            ("What you typed and didn't save", f"{many(len(behind), 'draft')} {'is' if len(behind) == 1 else 'are'} older than the visit." if behind else f"{many(len(held), 'draft')} on file, and every visit is as you left it." if held else "No draft is waiting.", "Look at both" if behind else "Current" if held else "None", "warn" if behind else "mint"),
            ("Back to where you were", last["n"] if last else "Your first page", "Ready", "mint")]
        done = sum(t == "mint" for *_, t in steps) + (0 if top else 1); left_ = len(steps) - done; act = {2: d.btn("See every one", "#sent") if sent else "", 3: d.btn("Look at both", f"{k.url('ST06')}?visit={behind[0]['visit']}") if behind and k.url("ST06") else "", 4: d.btn("Open", f"/patients/{s['last_patient']}" if last else "/")}
        rows = [d.wrap("st-step", el("span", f"{i + 1:02}", cls="st-num"), d.sub(t, w), d.flex(d.tag(chip, tone), act.get(i, ""))) for i, (t, w, chip, tone) in enumerate(steps)]
        warn = d.note("Don't send it again yet", f"FAITH can't tell how “{name(lost[0])}” ended. Look for what it was meant to do first.", "red") if lost else d.note("One press does one thing", "If a page never answered, reload it. FAITH says what came of your last press before you do it again, and the same press twice is counted once.")
        band = st.inset(st.item("refresh", "warn" if off or lost else "cyan", f"FAITH is answering, {stamp(now)}", f"The chart hasn't since {stamp(off)}. Your work here goes on as usual." if off else "Your sign-in, your last press and what you typed are below, each checked just now.", right=d.tag("Everything checks out" if not left_ else f"{many(left_, 'thing')} to look at", "warn" if left_ else "mint")), tone="on")
        story = [(o["from"], "The chart stopped answering", "Visits, notes and signatures kept working here"), *([(o["to"], "The chart came back", f"{many(sum((o.get('matched') or {}).values()), 'visit')} matched, {waiting or 'none'} to settle")] if o.get("to") else [])] if o else []
        story += [(f"{x['clock_at']:%Y-%m-%dT%H:%M}", name(x), SAID[x["state"]][0]) for x in sent[:3]]; story.sort(key=lambda x: str(x[0])); tone = lambda t: "warn" if "stopped" in t else "mint" if "back" in t else "cyan"
        log = d.panel("What happened", d.wrap("sc-events", *[d.wrap(f"sc-event {tone(t)}", el("time", clock(at) if str(at)[:10] == f"{now:%Y-%m-%d}" else short_day(str(at)[:10])), el("i"), el("div", el("b", t), el("p", w))) for at, t, w in story]) if story else d.txt("Nothing has gone down since this copy started, and you haven't sent anything yet."), d.link("When the chart is down", k.url("DWN")) if k.url("DWN") else "")
        ask = d.panel("If it doesn't come back", d.stack(st.inset(st.item("phone", "warn", cov["who"] or "Nobody is named", f"On call for the {br} branch. {cov['state']}.")) if cov else d.txt("Call your branch. The number is on the sheet by the phone."), d.note("Whoever had it still has it", "A duty stays with the person who had it until somebody else says yes in FAITH.", "warn"), d.btn("Who's watching the line", "/communications/coverage") if k.may_open("WCH") else ""))
        table = d.flush("Everything you sent", d.table(["What", "When", "How it ended"], [[d.sub(name(x), x["said"] or ""), stamp(x["clock_at"]), d.tag(*SAID[x["state"]])] for x in sent], empty="Nothing in the last three days.", stacks=True), d.txt(many(len(sent), "thing")), id="sent") if sent else ""
        return k.desk("ST08", j(band, d.cols(1.55, 1, d.flow(d.panel("Pick up where you left off", d.stack(d.wrap("", *rows), warn), d.tag(f"{done} of {len(steps)} good", "cyan")), table), d.flow(log, ask))), title="Pick up where you left off", actions=[d.btn("Without the chart", k.url("DWN")) if k.url("DWN") else "", d.btn("Check again", "/patterns/recovery", "primary")])

def label(app, path):
    """What one press was for, in words, from the address it went to."""
    try: end, _ = app.url_map.bind("").match(path, method="POST")
    except Exception: return "Something you sent"
    t = end.split(".")[-1].replace("_", " ").strip(); return t[:1].upper() + t[1:]
