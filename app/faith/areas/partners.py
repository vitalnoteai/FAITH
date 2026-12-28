"""One referral office in two halves (BD01), what was promised to it and what happened (BD02), and one promise followed to its end (BD03).

The packet half says what the office sends. The patient half says who its patients are and how they did against patients like them.
Nothing on these pages joins the two, ranks an office, names a patient or holds anything of value (HH-703 to HH-708)."""
import re
from datetime import date, datetime, timedelta
from urllib.parse import urlencode
import psycopg
from flask import g, redirect, request
from .. import line, store
from ..engine.partners import ASK, FAIR, OUTCOMES, SERVICES
from ..engine.lines import many
from ..rules.dates import moment
from ..ui import flow as f
from ..ui.desk import cant_say
from ..ui.html import el, j
from ..words import nice_day, short_day
from .office import seats

TONE = {"Admitted": "mint", "No capacity": "warn", "Patient choice": "cyan", "Outside our area": "violet", "Still pending": "muted"}
HOW = ["Phone", "Fax", "In person", "Referral platform", "Letter"]
ABOUT = ["Openings for the week", "An answer on a referral", "A missing page", "A start date", "Something else"]
SIZE = 10

def said(name, most=400): return " ".join(request.form.get(name, "").split())[:most]
def when(t):
    try: return datetime.fromisoformat(t or "")
    except ValueError: return None
def clock(t): t = moment(t) if isinstance(t, str) else t; return f"{t:%b %-d · %-I:%M %p}"
def plain(n): return (n or "").replace(" (made up)", "")
def pct(a, b): return "Can't tell" if b and cant_say() else f"{100 * a / b:.1f}%" if b else ""
def sub(t): return el("span", t, cls="muted small")
def ribbon(*items): return f.wrap("bp-ribbon", *[f.wrap("bp-key", sub(t), el("strong", v, cls=f"big {tone}"), sub(under)) for t, v, tone, under in items])
def bar(n, of, tone): return f.wrap("bp-track", el("i", style=f"width:{100 * n / of if of else 0:.2f}%;background:var(--{tone})"))
def bars(rows, of): return f.wrap("bp-barlist", *[f.wrap("bp-barline", el("b", t), bar(n, of, tone), el("b", n, cls=tone)) for t, n, tone in rows])
def info(t, s): return f.wrap("bp-info", el("b", t), sub(s))
def step(ico, title, words, tone="cyan"): return f.wrap("bp-moment", f.wrap("bp-index " + tone, f.icon(ico, 20)), f.detail(title, words))
def apart(minutes):
    """How far past a time something is, in the largest unit that still says something."""
    n = abs(int(minutes)); return f"{n} min" if n < 60 else f"{n // 60} hr" if n < 1440 else many(n // 1440, "day")

def routes(app, k):
    def offices(c):
        """The offices this person may see, busiest first."""
        return sorted(({"key": r["key"], **r["body"]} for r in store.worked(c, "partner")), key=lambda b: (-b["packet"]["arrived"], b["key"]))
    def first(c, ctx): l = offices(c); return dict(office=l[0]["key"]) if l else None
    def one(c, key): return next((r["body"] for r in store.worked(c, "partner", key=key)), None)
    def lines(c, office): return [r["body"] for r in c.execute("select body from worked_out where source = 'promise-line' and body->>'office' = %s", (office,))]
    def tabs(office, on, key=None): return f.tabs([x for x in (("BD01", "Partner", k.url("BD01", office=office)), ("BD02", "Promises", k.url("BD02", office=office)), ("BD03", "Follow-up", k.url("BD03", office=office, promise=key or "next"))) if x[2]], on)
    def crew(c, branch): return [(r["person_id"], f"{r['name']}, {r['role'].lower()}") for r in c.execute("select person_id, name, role from person where kind = 'person' and role in ('Business development', 'Patient care manager', 'Branch manager') and branch = %s order by role, name", (branch,))]
    def named(c, i): r = i and c.execute("select name from person where person_id = %s", (i,)).fetchone(); return r["name"] if r else i or "Nobody yet"

    def commitments(c, office, now):
        """Everything promised to this office: a call back, or a start. Each says what was promised, when it was due, when it really came, and whose it is."""
        out = []
        for r in store.find(c, "partner-call", office=office):
            b = r["body"]; due, got = moment(b["due"]), b.get("received"); at = got and moment(got["at"]); late = (at or now) - due; late = late.total_seconds() / 60
            out.append(dict(key=r["key"], kind="call", what=b["what"], owner=b["owner_name"], due=due, got=at, state="late" if at and late > 0 else "on time" if at else "overdue" if late > 0 else "upcoming", late=late, body=b,
                result=(f"{apart(late)} late", "warn") if at and late > 0 else ("On time", "mint") if at else (f"{apart(late)} overdue", "warn") if late > 0 else ("Upcoming", "cyan")))
        names = {}
        for b in lines(c, office):
            p = b["promised"]
            if not p: continue
            due = moment(p["start"] + "T23:59"); at = b["started"] and moment(b["started"]); days = b["apart"]["days"] if at else None; past = at and at.date() > due.date(); who = names.setdefault(p["by"], named(c, p["by"])); gone = b["apart"]["never"]
            result = ("Never started", "warn") if gone else (f"{many(days, 'day')} late", "warn") if past else ("Nobody was open", "warn") if b["no_staff"] else ("On time", "mint") if at else (f"{apart((now - due).total_seconds() / 60)} overdue", "warn") if now > due else ("Upcoming", "cyan")
            out.append(dict(key=b["referral"], kind="start", what="First visit, " + " and ".join(SERVICES.get(x, x) for x in p["disciplines"]), owner=who, due=due, got=at, state="never" if gone else "late" if past else "empty" if b["no_staff"] else "on time" if at else "overdue" if now > due else "upcoming", late=(now - due).total_seconds() / 60, body=b, result=result))
        return sorted(out, key=lambda x: (x["due"], x["key"]), reverse=True)
    WRONG = ("late", "overdue", "never", "empty")

    @k.screen("BD01", needs=["partner", "promise-line"], path="/partners/<office>", find=first)
    def partner(office):
        k.fresh(whole=True)
        with k.seen() as c:
            b, now = one(c, office), k.now(c)
            if not b: return k.refuse("A referral office", None, 404)
            l = sorted(lines(c, office), key=lambda x: x["came"]); everyone = offices(c); due = [x for x in commitments(c, office, now) if x["kind"] == "call" and x["state"] in ("overdue", "upcoming")]; people = crew(c, b["branch"]); rooms_ = sorted((r["body"] for r in store.worked(c, "opening") if r["body"]["branch"] == b["branch"]), key=lambda r: (r["week"], r["discipline"]))
            seen_ = sorted(store.find(c, "office-visits-by-business-development", office_id=office), key=lambda r: r["body"]["date"]) if k.may("office-visits-by-business-development") else []; rep = named(c, b["rep"]); seats_ = seats(c, office) if k.may("partner-seat") else []; k.note(c, "read", "A referral office", office=office)
        months = sorted({x["came"][:7] for x in l}); past = [m for m in months if m < f"{now:%Y-%m}"]; m = request.args.get("month"); m = m if m in months or m == "all" else past[-1] if past else "all"; mine = [x for x in l if m == "all" or x["came"][:7] == m]; n = len(mine)
        label = "Since the first one" if m == "all" else date.fromisoformat(m + "-01").strftime("%B %Y"); count = {o: sum(x["outcome"] == o for x in mine) for o in OUTCOMES}; shown = [(o, count[o], TONE.get(o, "muted")) for o in OUTCOMES if count[o] or o in TONE]
        p, e, fix = b["packet"], b["episodes"], b["one_fix"]; Q = lambda **q: request.path + "?" + urlencode({x: y for x, y in {**request.args.to_dict(), **q}.items() if y}); share = lambda a, of: f"{a} of {of}" + (f", {round(100 * a / of)}%" if of >= FAIR else "")
        # the packet half
        packet = f.card("The packet", f.stack(f.row("Complete when it arrived", el("b", share(p["complete"], p["arrived"]))), f.row("Every other office", el("b", share(p["rest"]["complete"], p["rest"]["arrived"]))),
            f.row("Confirmed gaps still open", el("b", many(p["unresolved"], "packet"), cls="warn" if p["stands_out"] else None)),
            f.note("A pattern in unresolved gaps", "These gaps stood out among similar packets across the agency and within the same branch. All arrival counts below include gaps settled later.", "warn") if p["stands_out"] else "",
            *[f.row(x["words"][:1].upper() + x["words"][1:], j(el("b", many(x["count"], "packet")), " ", sub(f"{x['unresolved']} still open") if x["stands_out"] else "")) for x in p["missing"][:4]] or [f.row("What's missing most", "Nothing, so far")],
            f.row("The order and the note disagree", el("b", many(p["order_and_note"], "time"))), f.row("Until a gap was settled", el("b", f"{p['days_to_settle']:g} {'day' if p['days_to_settle'] == 1 else 'days'} for half of them" if p["settled"] else "Nothing settled yet"))), sub(f"{p['arrived']} packets since {short_day(b['first'])}"),
            sub("What the office sends. It says nothing about how anyone did."))
        # the patient half
        hold = e["holds"]; who = f.row("Came for a reason where holding steady is the usual result, or losing ground is", el("b", f"{hold['here']} of {hold['of']} here, {hold['elsewhere']} of {hold['of_elsewhere']} elsewhere"))
        if e["shown"]:
            fn, h, v, w = e["function"], e["hospital"], e["visits"], e["left_whole"]
            told = [f.row("Function gained", el("b", f"{fn['change']:+g} points. Patients like these gain {fn['usual']:+g}") if fn else f"Fewer than {FAIR} were scored at both ends"), f.row("Unplanned hospital stays", el("b", f"{h['count']} of {h['of']}. Patients like these have {h['usual']:g}")), f.row("Ordered visits made", el("b", f"{v['made']:,} of {v['ordered']:,}")), f.row("Left with every skilled need answered", el("b", f"{w['count']} of {w['of']}"))]
        else: told = [f.note("No share yet", e["why"], "cyan")]
        mix = e["case_mix"]
        evidence = f.note("More referrals with higher care needs", f"{mix['here']} of {mix['of']} comparable referrals here and {mix['elsewhere']} of {mix['of_elsewhere']} elsewhere came for reasons linked to declining function, hospital stays or death. Only other offices’ patients were used to identify those reasons.", "violet") if mix else ""
        patients = f.card("The patients", f.stack(*told, who, evidence), sub(f"{many(e['finished'], 'finished episode')}"),
            sub("Compared with the agency's own patients who had the same reason for care. Medicare's adjustment needs answers this record doesn't hold.") if e["shown"] else sub("Who the office's patients are. It says nothing about its packets."))
        # one request, for one office
        latest = b["fixes"][-1] if b["fixes"] else None; can = k.may_write("partner-fix"); live_ = latest and latest["state"] in ("waiting", "watching") and not latest["stopped"]
        if live_: ask = f.stack(f.detail(latest["ask"], f"Asked by {latest['by_name'] if latest.get('by_name') else 'the account lead'}, {short_day(latest['at'])}"), f.note({"waiting": "Not sent yet", "watching": "Counting"}[latest["state"]], latest["says"], "warn" if latest["state"] == "waiting" else "cyan"),
            f.wrap("actions", f.button("It was sent", open="sent", tone="primary") if latest["state"] == "waiting" and can else "", f.do("Drop this request", f"/partners/{office}/fix/{latest['key']}/drop", ask="Drop it? The count behind it stays.") if can else ""))
        else: ask = f.stack(f.note(latest["state"].capitalize(), latest["says"], "mint" if latest["state"] in ("worked", "helped some") else "warn") if latest and not latest["stopped"] else "", f.detail(fix["ask"], fix["words"]) if fix else f.detail("Nothing to ask for", "No gap came back three times in the last 90 days."), f.wrap("actions", f.button("Use this request", open="fix", tone="primary") if can else f.button("Use this request", off="Your job can read this and not change it")) if fix else "")
        next_ = [r["body"] for r in seen_ if r["body"]["date"] >= now.date().isoformat()]; last = next((r["body"] for r in reversed(seen_) if r["body"]["date"] < now.date().isoformat()), None); ours = b["ours"]
        week = f.stack(*[f.row(r["name"].capitalize(), j(el("b", r["open"] if r["open"] else "None open", cls="" if r["open"] else "warn"), " ", sub(f"{r['promised_since']} promised since") if r["promised_since"] else "")) for r in rooms_ if r["week"] == rooms_[0]["week"]]) if rooms_ else f.note("Can't tell", "The scheduler hasn't said what's open this week.", "warn")
        call = due[-1] if due else None; doc = b["doctors"]
        dialogs = [f.dialog("basis", f"Every referral, {label.lower() if m == 'all' else label}", f.stack(f.detail(plain(b["name"]), f"{many(n, 'referral')}, each counted once"), *[f.row(o, el("b", f"{x} · {pct(x, n)}")) for o, x, _ in shown], f.note("How it's counted", "Somebody who chose another agency isn't counted as a place we didn't have. What nobody knows yet stays pending.", "cyan"))),
            f.dialog("desk", "Who to talk to", f.stack(f.detail(plain(b["name"]), f"{b['kind']} · {b['branch']} branch"), f.row("Contact", b["contact"]), f.row("They send referrals by", b["route"]), f.row("Account lead", rep), f.row("Their own page", f.button("Who has a sign-in", open="seats", ico="lock")) if k.may("partner-seat") else "", f.row("Last visit", f"{short_day(last['date'])}, saw {last['who_was_seen']}. {last['about']}." if last else "None on file"), f.note("Before you call", "Talk about openings, pages and dates. Nobody's health is on this page, so there's nothing to look up.", "cyan"))),
            f.dialog("offices", "Choose an office", f.stack(*[el("a", f.detail(plain(o["name"]), f"{o['kind']} · {o['branch']} · {many(o['packet']['arrived'], 'referral')}"), href=k.url("BD01", office=o["key"]), cls="sheetButton", aria_current="page" if o["key"] == office else None) for o in everyone])),
            f.dialog("doctors", "Who refers, and who signs", f.stack(f.note("Two different people, as often as not", "The hospital, the doctor who referred and the doctor who will sign are each counted by themselves.", "cyan"), el("h3", "Referred"), *[f.row(f"{x['name']}, {x['title']}", el("b", many(x["referrals"], "referral"))) for x in doc["referring"][:12]], el("h3", "Will sign"), *[f.row(f"{x['name']}, {x['title']}", el("b", many(x["referrals"], "referral"))) for x in doc["will_sign"][:12]]))]
        if k.may("partner-seat"):
            open_ = [x for x in seats_ if not x.get("ended_at")]; keep = k.may_write("partner-seat")
            dialogs.append(f.dialog("seats", "Who at this office has a sign-in", f.stack(f.note("One person, one sign-in", "They see the patients their office sent, where each one stands and what we asked them. They never see another office's patients, or how anyone did.", "cyan"),
                *[f.between(f.detail(x["name"], f"Phone ending in {x['number'][-4:]}, set up by {x['by_name']} {short_day(x['at'][:10])}"), f.do("Close it", f"/partners/{office}/seats/{x['key']}/close", ask=f"Close {x['name']}'s sign-in? Any page they have open closes too.") if keep else "") for x in open_] or [f.detail("Nobody yet", "Nobody at this office has a sign-in.")],
                f.form(f"/partners/{office}/seats", f.say("name", "Who it's for", need=True), f.say("number", "Their own phone number", "tel", need=True), sub(f"Tell them to open {request.host_url}office and type that number. FAITH sends a code to it when they ask, and nothing before that."), save="Give them a sign-in") if keep else "")))
        if can and fix and not live_: dialogs.append(f.dialog("fix", "One request to this office", f.form(f"/partners/{office}/fix", f.say("ask", "What you'll ask, in one sentence", rows=3, value=fix["ask"], need=True), f.note("What it's based on", fix["words"], "cyan"), sub("FAITH doesn't send it. You do, the way this office likes to hear from you."), save="Save the request", what=fix["what"])))
        if can and live_ and latest["state"] == "waiting": dialogs.append(f.dialog("sent", "How it went out", f.form(f"/partners/{office}/fix/{latest['key']}/sent", f.say("how", "How you asked", options=HOW, need=True), sub("The same count comes back in 30 days, and this page says whether it worked."), save="It was sent")))
        if k.may_write("partner-call"): dialogs.append(new_call(office, people, now))
        picker = el("select", *[el("option", date.fromisoformat(x + "-01").strftime("%B %Y") + (" so far" if x == f"{now:%Y-%m}" else ""), value=Q(month=x), selected=x == m) for x in reversed(months)], el("option", "Since the first one", value=Q(month="all"), selected=m == "all"), cls="action secondary", aria_label="Month", data_go=True)
        body = f.wrap("bp-root", f.heading(plain(b["name"]), f"{b['kind']} · {office} · {b['branch']} branch", j(f.button("Choose an office", open="offices", ico="building"), f.button("Review promises", k.url("BD02", office=office), "primary", "arrow"))), tabs(office, "BD01"),
            f.stack(ribbon(("Referrals", n, "ink", label), ("Admitted", count["Admitted"], "mint", f"{pct(count['Admitted'], n)} of referrals" if n else ""), ("No capacity", count["No capacity"], "warn", f"{pct(count['No capacity'], n)} of referrals" if n else ""), ("Still pending", count["Still pending"], "cyan", "Nobody knows yet" if count["Still pending"] else "Every one is settled")),
                f.split(f.stack(f.card("Referral outcomes", bars(shown, n), picker, f.between(sub("One outcome per referral"), f.button("View breakdown", open="basis", tone="ghost", ico="chart"))),
                        f.card("Next visit to this office", f.between(f.detail(nice_day(next_[0]["date"]) if next_ else "Nothing planned", next_[0]["about"] if next_ else (f"Last seen {short_day(last['date'])}: {last['about'].lower()}" if last else "Nobody from the agency has been there yet")), f.pill(rep, "cyan"))) if k.may("office-visits-by-business-development") else ""),
                    f.stack(f.card("Partner contact", f.stack(f.wrap("bp-contact", el("span", f.icon("building", 26)), f.detail(b["contact"], f"{b['kind']} · by {b['route'].lower()}")), f.between(f.detail(rep, "Account lead"), f.button("Desk details", open="desk", ico="phone")))),
                        f.card("Follow-up due", f.stack(f.detail(call["what"], f"Promised by {clock(call['due'])}"), f.note("Nobody has confirmed it" if call["state"] == "overdue" else "Coming up", f"{call['owner']} owns it. Find out whether the office got an answer.", "warn" if call["state"] == "overdue" else "cyan")) if call else f.detail("Nothing is owed", "Nobody promised this office a call back."), f.pill("Overdue", "warn") if call and call["state"] == "overdue" else "", j(f.button("Open follow-up", k.url("BD03", office=office, promise=call["key"]), ico="arrow") if call else "", f.button("Promise a call back", open="call", ico="plus") if k.may_write("partner-call") else "")))),
                f.halves(packet, patients), f.halves(f.card("One thing to ask for", ask, sub("One request for one office")), f.card("Really open this week", week, sub(f"As of {clock(rooms_[0]['said_at'])}") if rooms_ else "", sub("An opening isn't a booking until a scheduler says so."))),
                f.card("What their last patients taught us", f.stack(*[f.detail(x["change"], f"Approved by a clinical lead, {short_day(x['at'])}") for x in b["taught"]]), sub("One change each, and it's fine to bring up. It never says which patient it came from.")) if b.get("taught") else "",
                f.card("On our side", f.stack(*[f.row(x["what"], el("b", many(x["count"], "time"), cls="warn")) for x in ours]) if ours else f.detail("Nothing so far", "No late first visits, and no start promised with nobody open."), f.button("Who refers, and who signs", open="doctors", tone="ghost", ico="users"), sub("These are the agency's own, so they don't count against the office."))))
        return k.flow("BD01", body, ctx=dict(office=office), dialogs=dialogs, title=plain(b["name"]))

    def new_call(office, people, now): return f.dialog("call", "Promise a call back", f.form(f"/partners/{office}/call", f.say("what", "What it's about", options=ABOUT, need=True), f.say("words", "What they asked, in a few words", rows=2, need=True), f.say("due", "You told them you'd call by", "datetime-local", need=True, min=f"{now:%Y-%m-%dT%H:%M}"), f.say("owner", "Who will call", options=people, value=g.me["person_id"], need=True), f.note("No patient's name here", "Say what the office needs to hear, and leave names out.", "cyan"), save="Save the promise"))

    @k.change("/partners/<office>/fix", writes="partner-fix")
    def ask_office(office):
        k.fresh(whole=True)
        with k.seen() as c:
            b = one(c, office); ask, what = said("ask"), request.form.get("what"); fix = b and b["one_fix"]
            if not b: return k.refuse("A referral office", None, 404)
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("fix " + office,))
            if any(x["body"].get("stopped") is None and not x["body"].get("checked") for x in store.find(c, "partner-fix", office=office) if x["key"] in {y["key"] for y in b["fixes"] if y["state"] in ("waiting", "watching")}): return k.back("This office already has a request open. One at a time.", to=k.url("BD01", office=office))
            if not fix or what != fix["what"]: return k.back("The count behind it changed. Look again before you ask.", to=k.url("BD01", office=office))
            if len(ask) < 10 or what not in ASK: return k.back("Say it in one sentence first.", again=True, to=k.url("BD01", office=office))
            store.put(c, "partner-fix", store.new_key("fix"), dict(office=office, what=what, check=fix["check"], ask=ask, before=fix["count"], of=fix["of"], by=g.me["person_id"], by_name=g.me["name"], at=k.now(c).isoformat(timespec="minutes"), sent_at=None, sent_by=None, how=None, stopped=None), branch=b["branch"], why="One request to an office"); k.note(c, "changed", "A request to a referral office", office=office)
        return k.back("Saved. It isn't sent until you say how it went out.", to=k.url("BD01", office=office))

    def fix_step(office, key, **new):
        with k.seen() as c:
            r = store.get(c, "partner-fix", key); b = store.get(c, "referral-offices", office)
            if not r or r["office"] != office: return k.refuse("A request to an office", None, 404)
            if r.get("stopped") or r.get("sent_at") and "sent_at" in new: return k.back("Somebody already did that.", to=k.url("BD01", office=office))
            at = k.now(c).isoformat(timespec="minutes"); store.put(c, "partner-fix", key, {x: at if y is True else y for x, y in new.items()}, branch=b["branch"], why="One request to an office"); k.note(c, "changed", "A request to a referral office", office=office)
    @k.change("/partners/<office>/fix/<key>/sent", writes="partner-fix")
    def fix_sent(office, key):
        if said("how") not in HOW: return k.back("Pick how you asked.", again=True, to=k.url("BD01", office=office))
        return fix_step(office, key, sent_at=True, sent_by=g.me["person_id"], how=said("how")) or k.back("Written down. The same count comes back in 30 days.", to=k.url("BD01", office=office))
    @k.change("/partners/<office>/fix/<key>/drop", writes="partner-fix")
    def fix_dropped(office, key): return fix_step(office, key, stopped=True, stopped_by=g.me["person_id"]) or k.back("Dropped. The count behind it stays.", to=k.url("BD01", office=office))

    @k.change("/partners/<office>/seats", writes="partner-seat")
    def new_seat(office):
        name, n = said("name", 80), re.sub(r"\D", "", said("number", 30)); there = k.url("BD01", office=office)
        if len(name) < 3 or len(n) < 7: return k.back("Give a name and a whole phone number.", again=True, to=there)
        with k.seen() as c:
            b = store.get(c, "referral-offices", office)
            if not b: return k.refuse("A referral office", None, 404)
            c.execute("select pg_advisory_xact_lock(hashtext('office seats'))")
            with line.as_line(k.s) as whole: taken = any(x["body"]["number"] == n[-10:] and not x["body"].get("ended_at") for x in store.find(whole, "partner-seat"))          # a rep sees one branch, and two people with one number could never sign in
            if taken: return k.back("Somebody already signs in with that number. Everyone needs their own.", again=True, to=there)
            try: key = c.execute("select invite_office(%s, %s) p", (office, name)).fetchone()["p"]
            except psycopg.errors.RaiseException: return k.refuse("A sign-in for a referral office")
            store.put(c, "partner-seat", key, dict(office=office, name=name, number=n[-10:], by=g.me["person_id"], by_name=g.me["name"], at=k.now(c).isoformat(timespec="minutes"), ended_at=None), branch=b["branch"], why="Gave somebody at an office a sign-in"); k.note(c, "changed", "A sign-in for a referral office", office=office)
        return k.back(f"{name} can sign in now, with that phone.", to=there)
    @k.change("/partners/<office>/seats/<key>/close", writes="partner-seat")
    def close_seat(office, key):
        with k.seen() as c:
            r = store.get(c, "partner-seat", key); b = store.get(c, "referral-offices", office)
            if not r or r["office"] != office: return k.refuse("A sign-in for a referral office", None, 404)
            c.execute("select end_office(%s)", (key,)); r.get("ended_at") or store.put(c, "partner-seat", key, dict(ended_at=k.now(c).isoformat(timespec="minutes"), ended_by=g.me["person_id"]), branch=b["branch"], why="Closed a sign-in at an office"); k.note(c, "changed", "A sign-in for a referral office", office=office)
        return k.back("Closed. It can't sign in any more.", to=k.url("BD01", office=office))

    # ---- BD02, promises against what happened

    @k.screen("BD02", needs=["partner", "promise-line"], path="/partners/<office>/promises", find=first)
    def promises(office):
        k.fresh(whole=True)
        with k.seen() as c:
            b, now = one(c, office), k.now(c)
            if not b: return k.refuse("Promises to an office", None, 404)
            l = commitments(c, office, now); people = crew(c, b["branch"]); k.note(c, "read", "Promises to a referral office", office=office)
        show = request.args.get("show", "all"); groups = [("all", "All", l), ("wrong", "Exceptions", [x for x in l if x["state"] in WRONG]), ("ok", "On time", [x for x in l if x["state"] == "on time"]), ("next", "Upcoming", [x for x in l if x["state"] == "upcoming"])]; mine = next((x for g_, _, x in groups if g_ == show), l)
        n = max(1, -(-len(mine) // SIZE)); p = min(max(1, int(request.args["p"]) if request.args.get("p", "").isdecimal() else 1), n); here = mine[(p - 1) * SIZE:p * SIZE]; due = [x for x in l if x["state"] != "upcoming"]; good = sum(x["state"] == "on time" for x in due); Q = lambda **q: request.path + "?" + urlencode({"show": show, **q})
        got = lambda x: clock(x["got"]) if x["got"] else "Never" if x["state"] == "never" else "No receipt" if x["kind"] == "call" else "No visit yet"
        table = f.wrap("bp-ledger", f.wrap("bp-cols bp-tablehead", *[el("span", t) for t in ("Commitment", "Promised by", "Received", "Result", "")]), *[el("a", info(x["what"], f"{x['key']} · {x['owner']}"), el("span", el("small", "Promised by"), clock(x["due"]) if x["kind"] == "call" else short_day(x["due"].date())), el("span", el("small", "Received"), got(x)), el("span", f.pill(*x["result"])), f.icon("chevron"), cls="bp-cols", href=k.url("BD03", office=office, promise=x["key"])) for x in here]) if here else f.note("Nothing here", "No promise to this office fits that.", "cyan")
        worst = next((x for x in sorted(l, key=lambda x: x["due"]) if x["state"] == "overdue"), None); open_ = l and [x for x in l if x["state"] in WRONG]
        body = f.wrap("bp-root", f.heading("Promises and outcomes", f"{plain(b['name'])} · {short_day(l[-1]['due'].date())} to {short_day(l[0]['due'].date())}" if l else plain(b["name"]), f.button("Open overdue item", k.url("BD03", office=office, promise=worst["key"]), "primary", "arrow") if worst else f.button("Promise a call back", open="call", tone="primary", ico="plus") if k.may_write("partner-call") else f.button("Nothing is overdue", off="Every promise that was due has an answer")), tabs(office, "BD02", worst and worst["key"]),
            f.stack(f.card("What was promised", f.stack(el("nav", *[el("a", f"{t} {len(x)}", href=Q(show=g_), aria_current="page" if g_ == show else None) for g_, t, x in groups], cls="bp-filters", aria_label="Show"), table, f.between(sub(f"Page {p} of {n}"), f.wrap("actions", f.button("Newer", Q(show=show, p=p - 1), off=None if p > 1 else "These are the newest"), f.button("Older", Q(show=show, p=p + 1), off=None if p < n else "These are the oldest"))) if n > 1 else ""),
                f.pill(f"{good} of {len(due)} on time", "mint" if good * 10 >= len(due) * 9 else "warn") if due else "", sub("A start counts as on time when the first visit came by the promised day and somebody was open that week. What isn't due yet is left out."))))
        return k.flow("BD02", body, ctx=dict(office=office), dialogs=[new_call(office, people, now)] if k.may_write("partner-call") else ())

    # ---- BD03, one promise to its end

    def next_one(c, ctx):
        o = ctx.get("office") or (first(c, ctx) or {}).get("office")
        return dict(office=o, promise="next") if o else None
    @k.screen("BD03", needs=["partner", "promise-line"], path="/partners/<office>/promises/<promise>", find=next_one)
    def follow(office, promise):
        k.fresh(whole=True)
        with k.seen() as c:
            b, now = one(c, office), k.now(c); l = commitments(c, office, now) if b else []; owing = sorted((x for x in l if x["state"] == "overdue"), key=lambda x: x["due"])
            x = next((y for y in l if y["key"] == promise), None) if promise != "next" else owing[0] if owing else next((y for y in reversed(l) if y["state"] == "upcoming"), None) or next((y for y in l if y["state"] in WRONG), None) or (l[0] if l else None)
            if not b or promise != "next" and not x: return k.refuse("A promise to an office", None, 404)
            people = crew(c, b["branch"]); k.note(c, "read", "A promise to a referral office", office=office, promise=x and x["key"])
        if not x: return k.flow("BD03", f.wrap("bp-root", f.heading("Nothing to follow", plain(b["name"])), tabs(office, "BD03"), f.card("No promises yet", f.note("Nothing was promised to this office", "A promised start or a call back shows here once somebody makes one.", "cyan"), foot=f.button("All promises", k.url("BD02", office=office), ico="arrow"))), ctx=dict(office=office))
        return (call_page if x["kind"] == "call" else start_page)(office, b, x, now, people)

    def frame(office, b, x, title, under, action, history, mark, foot, side, dialogs):
        body = f.wrap("bp-root", f.heading(title, under, action), tabs(office, "BD03", x["key"]), f.split(f.card("What happened", f.wrap("bp-events", *history), mark, foot), f.stack(*side)))
        return k.flow("BD03", body, ctx=dict(office=office, promise=x["key"]), dialogs=dialogs, title=title)

    def call_page(office, b, x, now, people):
        r = x["body"]; plan, got, can = r.get("plan"), r.get("received"), k.may_write("partner-call"); base = f"/partners/{office}/call/{x['key']}"; over = x["state"] == "overdue"
        history = [step("message", f"{clock(r['asked_at'])} · They asked", r["words"]), step("check", f"{clock(r['asked_at'])} · A call back was promised", f"{r['owner_name']} will call by {clock(x['due'])}.", "mint")]
        if (got and moment(got["at"]) or now) > x["due"]: history.append(step("alert", f"{clock(x['due'])} · The time passed", "Nobody had confirmed a call.", "warn"))
        if plan: history.append(step("clock", f"{clock(plan['at'])} · A new call was planned", f"{plan['who_name']} by {clock(plan['due'])}. The first promise stays on the record."))
        history.append(step("check", f"{clock(got['at'])} · They got their answer", f"{got['how']}, {got['who']}. Written down by {got['by_name']}.", "mint") if got else step("file", f"{clock(now)} · No receipt", f"{(plan or r)['who_name'] if plan else r['owner_name']} still has it.", "violet"))
        side = [f.card("Promise vs. receipt", f.stack(f.row("Promised", el("b", clock(x["due"]))), f.row("Received", el("b", clock(got["at"])) if got else el("b", "Not confirmed", cls="warn")), f.row("Owner", el("b", r["owner_name"])))),
            f.card("New call" if plan else "Proposed call", f.stack(f.detail(f"By {clock(plan['due'])}" if plan else "Check the desk log first", f"{plan['who_name']}. {plan['words']}" if plan else "If the office is still waiting, call and say when the next answer comes."), f.note("The first promise stays as it was", "Planning a call doesn't mean anybody heard from us.", "cyan")), f.pill("Saved" if plan else "Not saved", "mint" if plan else "violet"), f.wrap("actions", f.button("All promises", k.url("BD02", office=office), ico="arrow"), f.button("They got their answer", open="got", ico="check") if can and not got else "")) if not got else f.card("Closed", f.detail("The office has its answer", got["how"] + ", " + got["who"]), f.pill("Done", "mint"), f.button("All promises", k.url("BD02", office=office), ico="arrow"))]
        dialogs = [f.dialog("sources", "Where this comes from", f.stack(f.detail(clock(r["asked_at"]), f"{r['by_name']} wrote down what the office asked."), *([f.detail(clock(plan["at"]), f"{plan['by_name']} planned another call.")] if plan else []), f.detail(clock(got["at"]) if got else clock(now), f"{got['by_name']} wrote down that {got['who']} got the answer." if got else "Nobody has written down that the office got an answer. Look at the desk log before anyone calls again."), f.row("Record", x["key"])))]
        if can and not got: dialogs += [f.dialog("plan", "Plan a call", f.form(base + "/plan", f.say("due", "Call by", "datetime-local", need=True, min=f"{now:%Y-%m-%dT%H:%M}"), f.say("who", "Who calls", options=people, value=r["owner"], need=True), f.say("words", "What they'll hear", rows=2, need=True), f.note("The first promise stays as it was", "This adds a plan beside it.", "cyan"), save="Save the plan")), f.dialog("got", "They got their answer", f.form(base + "/received", f.say("who", "Who at the office heard it", need=True), f.say("how", "How", options=HOW, need=True), f.say("at", "When", "datetime-local", value=f"{now:%Y-%m-%dT%H:%M}", need=True, max=f"{now:%Y-%m-%dT%H:%M}"), sub("A message left on a machine isn't an answer."), save="Write it down"))]
        action = f.pill("Answered", "mint") if got else f.pill("Call planned", "mint") if plan and moment(plan["due"]) > now else f.button("Plan a call", open="plan", tone="primary", ico="phone") if can else f.pill("Waiting", "warn")
        return frame(office, b, x, x["what"], f"{plain(b['name'])} · {x['key']} · {short_day(x['due'].date())}", action, history, f.pill(*x["result"]), f.button("Review sources", open="sources", tone="ghost", ico="file"), side, dialogs)

    def start_page(office, b, x, now, people):
        """The one line both sides share: promised, arrived, staff, started, result (HH-706)."""
        r = x["body"]; s = {y["step"]: y for y in r["steps"]}; empty = r["no_staff"]; seen = r["started"]
        history = [step("message", f"{clock(r['came'])} · The packet arrived", s["Arrived"]["words"] + (": " + ", ".join(s["Arrived"]["missing"]) + "." if s["Arrived"]["missing"] else "."), "warn" if s["Arrived"]["missing"] else "cyan"), step("check", f"A start was promised for {short_day(x['due'].date())}", f"{x['owner']}, {s['Promised']['words'].split(', ', 1)[1]}.", "mint"),
            step("users", "Staff that week", s["Staff"]["words"] + ".", "warn" if empty else "mint"), step("alert" if x["state"] in ("late", "never", "overdue") else "check", f"{clock(seen)} · First visit" if seen else s["Started"]["words"], ("On the promised day." if not r["apart"]["days"] else f"{many(r['apart']['days'], 'day')} {'after' if (s['Started']['apart'] or 0) > 0 else 'before'} the promised day.") if seen else "Nobody has been out yet." if r["status"] in ("accepted", "waiting") else "Care never started here.", "warn" if x["state"] in ("late", "never", "overdue") else "mint"), step("activity", s["Result"]["words"], "The clinical team keeps how it went.", "violet")]
        weak = lambda l, none: f.stack(*[f.wrap("note warn", el("p", t + ".")) for t in l]) if l else f.detail("Nothing to fix here", none)
        side = [f.card("Promise vs. start", f.stack(f.row("Promised", el("b", short_day(x["due"].date()))), f.row("Started", el("b", clock(seen)) if seen else el("b", s["Started"]["words"], cls="warn")), f.row("Promised by", el("b", x["owner"])))), f.card("Business development's side", weak(r["sales"], "The promise had staff behind it.")), f.card("The clinical and office side", weak(r["care"], "The answer and the first visit came on time."), foot=f.button("All promises", k.url("BD02", office=office), ico="arrow"))]
        dialogs = [f.dialog("sources", "Where this comes from", f.stack(f.row("Referral", x["key"]), f.row("The promise", f"{x['owner']}, with {many(r['promised']['openings'], 'opening')} seen that week"), f.row("The answer", f"{r['decided']['state']}, {clock(r['decided']['at'])}" if r["decided"]["at"] else "Not decided yet"), f.row("The first visit", clock(seen) if seen else "None"), f.note("Both teams can review this referral", "No name and nothing about the patient's health is in it.", "cyan")))]
        go = k.url("PRF"); action = f.button("This week's five", go, "primary", "arrow") if go else f.pill(*x["result"])
        return frame(office, b, x, x["what"], f"{plain(b['name'])} · {x['key']}", action, history, f.pill(*x["result"]), f.button("Review sources", open="sources", tone="ghost", ico="file"), side, dialogs)

    @k.change("/partners/<office>/call", writes="partner-call")
    def promise_call(office):
        to = k.url("BD02", office=office)
        with k.seen() as c:
            b, now = store.get(c, "referral-offices", office), k.now(c); due = when(request.form.get("due")); people = dict(crew(c, b["branch"])) if b else {}; what, words_, owner = said("what"), said("words"), request.form.get("owner")
            if not b: return k.refuse("A referral office", None, 404)
            if what not in ABOUT or len(words_) < 3 or not due or due <= now or owner not in people: return k.back("Pick what it's about, who calls, and a time that hasn't passed.", again=True)
            key = store.new_key("call"); store.put(c, "partner-call", key, dict(office=office, what=what, words=words_, asked_at=now.isoformat(timespec="minutes"), by=g.me["person_id"], by_name=g.me["name"], due=due.isoformat(timespec="minutes"), owner=owner, owner_name=people[owner].split(",")[0], plan=None, received=None), branch=b["branch"], why="A call back promised to an office"); k.note(c, "changed", "A promise to a referral office", office=office)
        return k.back(f"Saved. {people[owner].split(',')[0]} calls by {clock(due)}.", to=k.url("BD03", office=office, promise=key))

    def call_step(office, key, change):
        with k.seen() as c:
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("call " + key,)); r, now = store.get(c, "partner-call", key), k.now(c); to = k.url("BD03", office=office, promise=key)
            if not r or r["office"] != office: return k.refuse("A promise to an office", None, 404)
            if r.get("received"): return k.back("Somebody already wrote down that they got their answer.", to=to)
            new, says = change(c, r, now)
            if not new: return k.back(says, again=True, to=to)
            store.put(c, "partner-call", key, new, branch=store.get(c, "referral-offices", office)["branch"], why="A call back promised to an office"); k.note(c, "changed", "A promise to a referral office", office=office)
        return k.back(says, to=to)
    @k.change("/partners/<office>/call/<key>/plan", writes="partner-call")
    def plan_call(office, key):
        def go(c, r, now):
            due, who, words_ = when(request.form.get("due")), request.form.get("who"), said("words"); people = dict(crew(c, store.get(c, "referral-offices", office)["branch"]))
            if not due or due <= now or who not in people or len(words_) < 3: return None, "Pick who calls and a time that hasn't passed."
            return dict(plan=dict(due=due.isoformat(timespec="minutes"), who=who, who_name=people[who].split(",")[0], words=words_, at=now.isoformat(timespec="minutes"), by=g.me["person_id"], by_name=g.me["name"])), "Saved. The first promise stays as it was."
        return call_step(office, key, go)
    @k.change("/partners/<office>/call/<key>/received", writes="partner-call")
    def call_received(office, key):
        def go(c, r, now):
            at, who, how = when(request.form.get("at")), said("who", 80), said("how")
            if not at or at > now or at < moment(r["asked_at"]) or not who or how not in HOW: return None, "Say who heard it, how, and when. It can't be later than now or before they asked."
            return dict(received=dict(at=at.isoformat(timespec="minutes"), who=who, how=how, by=g.me["person_id"], by_name=g.me["name"])), "Written down." if at <= moment(r["due"]) else "Written down. It came after the time that was promised."
        return call_step(office, key, go)
