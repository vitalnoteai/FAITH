"""Asking a plan in time (RV02, RV03), a denial and its appeal (RV06, with the list of all of them), and Medicare's requests for records (RRQ and its list).

A denial names the exact missing piece and who had it, or it comes with the proof that the payer was wrong (HH-685). An appeal and a packet each
go out on a named person's yes, and that yes covers the pages as they were: when one changes, the yes is out and somebody looks again (OD-11, HH-684).
FAITH isn't connected to any payer. Filing and sending write a receipt with a made-up number, and the page says so."""
import hashlib, re
from collections import Counter
from datetime import date, datetime, timedelta
from urllib.parse import urlencode
from flask import g, request
from .. import store, words
from ..engine.lines import many
from ..rules.library import NoRule, read
from ..ui import desk as d
from ..ui.html import el, j
from ..words import dollars, short_day
from .claims import lock, next_moment as later
from .needs import door as opens, stamp

FILES = {"Biller", "Billing lead", "Finance lead", "Administrator", "Founder"}          # who may say yes to an appeal
ASKS = ("Authorization clerk", "Patient care manager", "Branch manager", "Biller", "Billing lead")          # whose job can ask a plan, so who can stand in for the clerk
OPEN = ("ask now", "approval ran out", "waiting for an answer", "visits past approval", "not known")
RIGHT = {"yes": ("The payer was right", "red"), "no": ("The payer was wrong", "mint"), "can't tell": ("Can't tell yet", "violet")}
APPEAL = {"appeal it": ("Appeal it", "warn"), "decide": ("Needs a decision", "warn"), "ready to send": ("Ready to file", "cyan"), "waiting for an answer": ("Appealed", "violet"), "let stand": ("Let stand", "mute"), "too late": ("Too late", "red"), "won": ("Paid on appeal", "mint"), "over": ("Denied again", "red")}
PACKET = {"a page is missing": ("A page is missing", "red"), "waiting for a yes": ("Waiting for a yes", "warn"), "ready to send": ("Ready to send", "cyan"), "sent": ("Sent", "violet"), "answered": ("Answered", "mint")}
LIVE = ("appeal it", "decide", "ready to send", "too late")          # nobody has sent this denial anywhere or let it go
SIZE = 12

def clean(name, most=500): return " ".join(request.form.get(name, "").split())[:most]
def receipt(): return "Stand-in " + store.new_key("r").split("-")[-1][-6:].upper()
def said_by(name): return "The first records" if name in (None, "Loader") else name
def cap(t): return t[:1].upper() + t[1:] if t else t
def print_of(b): return hashlib.sha256("|".join(str(x) for x in (b["state"], b["covers"], len(b["work"]))).encode()).hexdigest()[:16]          # what the person was looking at when they pressed
lower = words.low
def big(label, value, under="", tone="cyan"): return d.wrap("rvBig", d.wrap("muted small strong", label), el("b", value, cls=tone), d.wrap("small muted", under))
def track(parts): return d.wrap("rvTrack", *[el("i", cls=t, style=f"width:{n:.4g}%") for n, t in parts if n > 0], aria_hidden="true")
def clock(t): return f"{t:%-I:%M %p}"
def soon(t, now): t = datetime.fromisoformat(t); return clock(t) if t.date() == now.date() else f"{t:%b %-d}, {clock(t)}"
def named(b): return f"{b['name']}, {words.low(b['role'])}" if b and b.get("role") and b["role"] != b["name"] else (b or {}).get("name") or "Nobody yet"
def away(n): return "Today" if n == 0 else many(n, "day") if n > 0 else f"{many(-n, 'day')} late"

def piece(b):
    """What was missing, without how many. The desk counts kinds of things, and an approval for 3 visits and one for 5 are the same kind."""
    return re.sub(r" for \d+ visits?$", "", b["piece"] or "") or "Can't tell"

def lesson_panel(c, role, title="What denials taught this desk"):
    """The denials that began at one desk, by what was missing, newest first. No amounts, and nobody on the staff is named (HH-025)."""
    by = {}
    for r in store.worked(c, "denial-lesson"):
        if r["body"]["role"] == role: by.setdefault(piece(r["body"]), []).append(r["body"])
    if not by: return ""
    rows = sorted(((max(l, key=lambda b: b["at"]), len(l), what) for what, l in by.items()), key=lambda x: x[0]["at"], reverse=True)
    tip = lambda t: re.sub(r"^The next request was due [^,]+, when the number left reached the plan's mark\. ", "", t)
    return d.panel(title, d.stack(*[el("div", d.between(el("b", cap(what)), d.tag(many(n, "denial"), "warn")), d.txt(f"{tip(b['lesson'])} Last one {short_day(b['at'])}.")) for b, n, what in rows]), many(sum(n for _, n, _ in rows), "denial"), id="lessons")

def routes(app, k):
    def new(sid, path, title, needs, role, purpose, rule, find=None):
        k.live.add(sid, path="", needs=needs, only=None, find=find); k.live.made[sid].update(title=title, area="Revenue", edition="desktop", role=role, purpose=purpose, rule=rule); return k.screen(sid, path=path)
    def heads(c, pids): return {r["patient_id"]: r["n"] for r in c.execute("select patient_id, (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients' and patient_id = any(%s)", (list(pids),))}
    def page(pid, rec):
        """Where one page of a packet opens, for somebody whose job includes the chart."""
        if not rec or not k.may("patients") or not k.may(rec[0]): return None
        if rec[0] == "authorizations": return k.url("RV03", request=rec[1])
        return f"/patients/{pid}?tab=records&show={rec[0]}#{rec[1]}" if rec[0] in ("documents", "faxes") else opens(k, pid, rec)
    def turn(p, pages, Q): return d.wrap("between pad", d.txt(f"Page {p} of {pages}"), d.flex(d.btn("Previous page", Q(p=p - 1), off=None if p > 1 else "This is the first page"), d.btn("Next page", Q(p=p + 1), off=None if p < pages else "This is the last page"))) if pages > 1 else ""
    def chart(text, rec):
        """What a page of the chart says, for somebody whose job includes the chart. The money people get the date and the piece."""
        return text if not rec or rec[0] in ("faxes", "authorizations") or k.may("documents") else "The chart says why, and your job doesn't show it."
    def paged(l):
        pages = max(1, -(-len(l) // SIZE)); a = request.args.get("p", ""); p = min(max(1, int(a) if a.isdigit() else 1), pages); return l[(p - 1) * SIZE:p * SIZE], p, pages
    def mates(c, roles, branch, but=()): return [r for r in c.execute("select person_id person, name, role from person where kind = 'person' and active and role = any(%s) and coalesce(nullif(branch, ''), 'All') in ('All', %s) order by array_position(%s, role), name", (list(roles), branch, list(roles))).fetchall() if r["person"] not in but]

    # ---- RV02 and RV03. When to ask, when the visit is and who's making it are three different things

    def holder(c, branch, *auths):
        """Who has this request now, and who was asked to stand in. The clerk has it until the person who was asked says they do."""
        b = next((x["backup"] for i in auths if i and (x := store.get(c, "authorizations", i)) and x.get("backup")), None)
        clerk = next(iter(mates(c, ["Authorization clerk"], branch)), dict(person=None, name="The authorization clerk", role="Authorization clerk")); had = b and b.get("held_by") or dict(clerk)
        return (dict(person=b["person"], name=b["name"], role=b["role"]) if b and b.get("accepted_at") else had), b
    def requests(c, today):
        """Every plan that has to be asked or has to answer, one row for each patient and plan, with the first visit that rests on it."""
        asks = {(r["patient"], r["body"]["payer_id"]): r["body"] | {"key": r["key"]} for r in store.worked(c, "approval-request")}; out = []
        for r in store.worked(c, "plan-answer"):
            b = r["body"]; q = asks.get((r["patient"], b["payer_id"]))
            if b["pays"] != "first" or not (b["state"] in OPEN or q and q["state"] in ("ready", "waiting for notes", "sent")): continue
            w = b["waiting"]; day = w["due"] if w else b["ask_by"]; out.append(dict(pid=r["patient"], branch=r["branch"], payer=b["payer"].replace(" (made up)", "") if b["payer"] else "No plan", kind="wait" if w else "ask", day=day, late=bool(day and day < today), key=w["auth_id"] if w else b["auth_id"], auth=b["auth_id"], ask=q, plan=b, next=b["next"]))
        ahead, holes = {}, Counter(); pids = [x["pid"] for x in out]
        if k.may("visits"):
            for v in c.execute("select patient_id pid, body from record where source = 'visits' and patient_id = any(%s) and body->>'status' = 'scheduled' and body->>'date' >= %s order by body->>'date', record_key", (pids, today)): ahead.setdefault(v["pid"], []).append(v["body"])
            for r in store.worked(c, "visit-gap"):
                if r["body"]["kind"] == "no day yet": holes[r["patient"]] += r["body"]["count"]
        for x in out:
            l = ahead.get(x["pid"], []); x["ahead"], x["holes"] = l, holes[x["pid"]]; x["visit"] = next((v for v in l if v["visit_id"] in x["plan"]["over_next"]), l[0] if l else None); x["made"] = x["kind"] == "ask" and not l and not x["holes"] and k.may("visits")
        return sorted(out, key=lambda x: (x["made"], x["day"] or "9", x["pid"]))
    def staffed(x, N):
        """Who's making the visit, which nobody at the plan decides."""
        if not k.may("visits"): return "Not shown to your job"
        if x["visit"]: return d.tag("Staffed", "mint") if x["visit"].get("staff_id") else d.tag("Nobody on it", "warn")
        return d.tag("No day yet", "warn") if x["holes"] else d.tag("Visits made", "mute")
    def service(v): return words.DISCIPLINE.get(v["discipline"], "Visit") if v else None
    VIEW = {"": "Pending", "ask": "To ask", "wait": "Waiting on the plan", "made": "Visits already made"}

    def first_request(c, ctx):
        r = c.execute("select body from worked_out where source = 'plan-answer' and patient_id = %s and body->>'pays' = 'first' and body->>'auth_id' is not null", (ctx.get("patientId") or g.me.get("last_patient") or "",)).fetchone()
        b = r and r["body"]; key = (b["waiting"] or {}).get("auth_id") or b["auth_id"] if b else next((x["key"] for x in requests(c, k.now(c).date().isoformat()) if x["key"]), None); return dict(request=key) if key else None

    @k.screen("RV02", needs=["plan-answer", "approval-request"])
    def deadlines():
        k.fresh(); a = request.args; show = a.get("show") if a.get("show") in VIEW else ""; due = a.get("due") == "today"
        with k.seen() as c:
            now = k.now(c); today = now.date().isoformat(); every = requests(c, today); l = [x for x in every if (x["made"] if show == "made" else not x["made"] and (not show or x["kind"] == show)) and (not due or x["day"] and x["day"] <= today)]
            sel = next((x for x in every if a.get("for") in (x["pid"], x["key"])), None) if a.get("for") else None; sel = sel or next((x for x in l if x["key"]), l[0] if l else None); rows, p, pages = paged(l); H, N = heads(c, {x["pid"] for x in rows + ([sel] if sel else [])}), k.names(c)
            asked = [r["body"] for r in store.find(c, "authorizations") if (r["body"].get("asked") or "") >= (now.date() - timedelta(30)).isoformat()]; whole = [b for b in asked if b.get("answer") == "Approved" and (b["approved_visits"] or 0) >= (b.get("asked_for") or 0)]
            offers = sorted((dict(y["backup"], pid=x["pid"], key=i) for x in every for i in dict.fromkeys((x["key"], x["auth"])) if i and (y := store.get(c, "authorizations", i)) and (y.get("backup") or {}).get("by") and not y["backup"].get("accepted_at") and not y["backup"].get("said_no")), key=lambda b: b["by"]) if k.may("authorizations") else []
            has, back = holder(c, sel["branch"], sel["key"], sel["auth"]) if sel else (None, None); boss = next(iter(mates(c, ["Branch manager"], sel["branch"])), None) if sel else None; can = sel and sel["key"] and k.may_write("authorizations"); folk = mates(c, ASKS, sel["branch"], {has["person"]}) if can else []
            H |= heads(c, {o["pid"] for o in offers}); k.note(c, "read", "Authorization deadlines", sel and sel["pid"], open=len(every))
        Q = lambda **n: "/revenue/authorizations?" + urlencode({y: z for y, z in {"show": show, "due": "today" if due else "", "for": "", **n}.items() if z}); name = lambda pid: H.get(pid, pid); mine = [o for o in offers if o["person"] == g.me["person_id"]]
        asks, waits = ([x for x in every if x["kind"] == s and not x["made"]] for s in ("ask", "wait")); made = [x for x in every if x["made"]]
        now_ = [x for x in asks if x["day"] and x["day"] <= today]; slow = [x for x in waits if x["late"]]; bare = [x for x in waits if x["visit"] and not x["visit"].get("staff_id") or not x["visit"] and x["holes"]]
        stats = d.stats(("Due requests", str(len(now_)), "To ask today or already late", "cyan", Q(show="ask", due="today")), ("Fully approved", f"{len(whole)} / {len(asked)}", f"{100 * len(whole) / len(asked):.0f}% of requests in 30 days" if asked else "No request in 30 days", "mint"), ("Awaiting payer", str(len(waits)), f"{len(slow)} past the plan's own time" + (f", {len(bare)} with nobody on the visit" if bare else ""), "warn", Q(show="wait", due="")), ("First backup", soon(offers[0]["by"], now) if offers else "None asked", f"{offers[0]['name']} answers by then" if offers else "Each stays with its clerk", "violet"))
        hand = j(d.flush("Someone wants to hand you these", d.stack(*[d.wrap("pad", d.stack(d.between(d.sub(name(o["pid"]), f"From {o['asked_by_name']} · answer by {soon(o['by'], now)}"), d.tag("Past the time they asked for", "red") if o["by"] < now.isoformat()[:16] else d.tag("Waiting for you", "warn")), d.well(o["words"]) if o.get("words") else "", d.flex(d.do("I have it", f"/revenue/authorizations/{o['key']}/backup/taken", "primary"), d.do("I can't take it", f"/revenue/authorizations/{o['key']}/backup/no")))) for o in mine]), d.tag(f"{len(mine)} waiting", "warn"))) if mine else ""
        dialogs = [d.dialog("which", "Which requests", d.stack(*[d.sheet_link(f"{t} ({n})", Q(show=s, due=""), "layers") for (s, t), n in zip(VIEW.items(), (len(asks) + len(waits), len(asks), len(waits), len(made)))]))]
        if sel:
            v = sel["visit"]; over = len(sel["plan"]["over"]); open_ = back and not back.get("accepted_at") and not back.get("said_no"); past = open_ and back["by"] < now.isoformat()[:16]; plan_day = sel["day"]
            marks = [(now, "cyan")] + ([(datetime.fromisoformat(back["by"]), "warn")] if open_ else []) + ([(datetime.fromisoformat(plan_day + "T17:00"), "violet")] if plan_day else []) + ([(datetime.fromisoformat(v["date"] + "T12:00"), "mint")] if v else []); at = [max(m, now) for m, _ in marks]; span = max((max(at) - now).total_seconds(), 1) if marks else 1
            gaps = [max((max(b, x) - x).total_seconds() / span * 78, 3) for x, b in zip(at, at[1:])]; gaps.append(max(100 - sum(gaps), 4)); bar = track([(n * 100 / sum(gaps), t) for n, (_, t) in zip(gaps, marks)])
            w = sel["plan"]["waiting"] or {}; before = w.get("before_visit")
            filed = f"Asked {short_day(w['asked'])}" if w.get("asked") else f"Pending as of {short_day(w['reported'])}" if w.get("reported") else ""
            time_left = away((date.fromisoformat(plan_day) - now.date()).days) if plan_day else "" if filed else "The plan's rules give no day"
            four = d.grid(4, big("Has it now", clock(now), named(has)), big("Backup", ("Has it" if back.get("accepted_at") else "Said no" if back.get("said_no") else soon(back["by"], now)) if back else "Nobody", (f"{back['name']} has it" if back.get("accepted_at") else f"{back['name']} can't take it" if back.get("said_no") else f"{back['name']} answers by then") if back else "Nobody has been asked", "red" if past or back and back.get("said_no") else "warn"),
                big("The plan answers by" if w else "Ask the plan by", short_day(plan_day) if plan_day else "Not known", " · ".join(filter(None, [filed, time_left])), "red" if sel["late"] else "warn"),
                big("Visit planned", short_day(v["date"]) if v else short_day(before) if before else "No day yet" if sel["holes"] else "None ahead", (f"{N.get(v['staff_id'], 'Somebody')} is making it" if v.get("staff_id") else "Nobody is on it") if v else "From utilization review" if before else many(sel["holes"], "visit") + " with nobody on it" if sel["holes"] else f"{many(over, 'visit')} already made past the approval" if over else "The visits are made", "mint" if v and v.get("staff_id") else "warn")) if k.may("visits") else ""
            case = d.panel(f"{name(sel['pid'])}  /  {service(v) + ' visit · ' + short_day(v['date']) if v else sel['payer']}", d.stack(four or d.rows([("Has it now", named(has)), ("Day", short_day(plan_day) if plan_day else "Not known")]), bar, d.txt(sel["next"], "")), d.flex(d.btn("Open the balance", u) if (u := sel["key"] and k.url("RV03", request=sel["key"])) else "", d.btn("Open the request", f"/operations/approvals?{urlencode({'for': sel['ask']['key']})}") if sel["ask"] and k.may_open("APR") else ""))
            t = now + timedelta(minutes=90); t += timedelta(minutes=(-t.minute) % 30); give = d.dialog("backup", "Assign a backup", d.form(f"/revenue/authorizations/{sel['key']}/backup", d.sub(name(sel["pid"]), sel["next"]), d.say("to", "Who should have it", options=[("", "Pick someone")] + [(m["person"], f"{m['name']}, {m['role']}") for m in folk], need=True), d.wrap("pair", d.say("day", "They answer by", "date", t.date().isoformat(), need=True, min=today), d.say("time", "At", "time", f"{t:%H:%M}", need=True)), d.say("words", "What they need to know", rows=2), d.note(f"It stays with {has['name']}", "It moves only when the person you pick says they have it.", "warn"), save="Ask them")) if folk and not open_ or folk and past else ""
            if give: dialogs.append(give)
            why = None if give else "Your job can read this and not change it" if not k.may_write("authorizations") else "There's no request on file for this one yet" if not sel["key"] else f"{back['name']} was asked and has until {soon(back['by'], now)}" if open_ else "Nobody else in this branch can take it"
            told = d.note(f"{back['name']} has it", f"They said so {stamp(back['accepted_at'])}.", "mint") if back and back.get("accepted_at") else d.note(f"{back['name']} can't take it", f"It stays with {has['name']}. Ask somebody else.", "red") if back and back.get("said_no") else d.note(f"Nobody accepted by {soon(back['by'], now)}", f"It's still {has['name']}'s. {boss['name'] if boss else 'The branch manager'} decides who has it now.", "red") if past else d.note(f"Accept by {soon(back['by'], now)}", f"It stays with {has['name']} until then. If {back['name']} hasn't accepted, it goes to {boss['name'] if boss else 'the branch manager'}.") if open_ else d.note("No backup is set", f"{has['name']} has it alone. Ask somebody else to take it if they're out today.", "warn")
            side = d.panel("Backup assignment", d.stack(d.field("Has it now", named(has)), d.field("Backup", f"{back['name']}, {words.low(back['role'])}") if back else "", told, d.txt(f"“{back['words']}”") if back and back.get("words") else "", d.btn("Assign backup", open="backup") if give else ""))
        else: case = ""; why = "Nothing is waiting on a plan"; give = ""; side = d.panel("Backup assignment", d.none("Nothing is waiting on a plan."))
        body = [d.R(d.sub(name(x["pid"]), x["branch"]), d.sub(service(x["visit"]), short_day(x["visit"]["date"])) if x["visit"] else f"{many(x['holes'], 'visit')} with no day" if x["holes"] else f"{many(len(x['plan']['over']), 'visit')} past the approval" if x["plan"]["over"] else "None ahead" if k.may("visits") else "Not shown to your job", x["payer"], d.sub(short_day(x["day"]) if x["day"] else "Not known", el("span", ("Answer was due" if x["late"] else "Answer due") if x["kind"] == "wait" else "Late to ask" if x["late"] else "To ask", cls="red" if x["late"] else None)), staffed(x, N), href=Q(**{"for": x["key"] or x["pid"], "p": p if p > 1 else ""}), on=x is sel) for x in rows]
        more = d.wrap("pad", d.txt(j(f"{len(made)} more are for visits already made past an approval. Ask the plan to cover them, or they come off the claim. ", d.link("Show those", Q(show="made", due=""))))) if made and show != "made" else ""
        table = d.flush("Pending requests" if not show else VIEW[show], j(d.table(["Case", "Service", "Payer", "Due by", "Staffing"], body, empty="No plan has to be asked, and none has to answer.", stacks=True, id="rvAsks"), turn(p, pages, Q), more), many(len(l), "request") + (" due by today" if due else ""))
        return k.desk("RV02", j(hand, stats, case, d.cols(1.85, 1, table, side)), actions=[d.btn(VIEW[show], open="which"), d.btn(f"{now:%b %-d}" if not due else "Any day", Q(due="" if due else "today"), title="Only what's due by today" if not due else "Every day"), d.btn("Assign backup", tone="primary", open="backup") if give else d.btn("Assign backup", tone="primary", off=why)], dialogs=dialogs, ctx=dict(patientId=sel["pid"], request=sel["key"]) if sel else None)

    @k.change("/revenue/authorizations/<auth>/backup", writes="authorizations")
    def ask_a_backup(auth):
        to, day, time, t = clean("to"), clean("day"), clean("time"), clean("words")
        with k.seen() as c:
            lock(c, "backup " + auth); r = c.execute("select patient_id pid, branch, body from record where source = 'authorizations' and record_key = %s", (auth,)).fetchone()
            if not r: return k.refuse("A request to a plan", None, 404)
            now = k.now(c); had, b = holder(c, r["branch"], auth); m = next((x for x in mates(c, ASKS, r["branch"], {had["person"]}) if x["person"] == to), None)
            if not m: return k.back("Pick somebody whose job can ask this plan.", box="to")
            if not re.fullmatch(r"\d{4}-\d\d-\d\d", day) or not re.fullmatch(r"\d\d:\d\d", time) or f"{day}T{time}" <= now.isoformat()[:16]: return k.back("Give them a day and a time that's still ahead.", box=("day", "time"))
            if b and not b.get("accepted_at") and not b.get("said_no") and b["by"] >= now.isoformat()[:16]: return k.back(f"{b['name']} was already asked and has until {soon(b['by'], now)}. Yours wasn't sent.")
            store.put(c, "authorizations", auth, dict(backup=dict(m, by=f"{day}T{time}", words=t or None, asked_by=g.me["person_id"], asked_by_name=g.me["name"], asked_at=now.isoformat()[:19], held_by=dict(had))), r["pid"], why="Asked somebody to stand in on a request"); k.note(c, "changed", "Asked for a backup on a request", r["pid"], to=to)
        return k.back(f"Asked {m['name']}. It stays with {had['name']} until they take it.")

    @k.change("/revenue/authorizations/<auth>/backup/<did>", writes="authorizations")
    def answer_a_backup(auth, did):
        if did not in ("taken", "no"): return k.refuse("An answer to a handoff", None, 404)
        with k.seen() as c:
            lock(c, "backup " + auth); r = c.execute("select patient_id pid, body from record where source = 'authorizations' and record_key = %s", (auth,)).fetchone(); b = r and r["body"].get("backup")
            if not b: return k.refuse("Someone else's handoff", None, 404)
            if b["person"] != g.me["person_id"]: return k.refuse("Someone else's handoff", r["pid"])
            if b.get("accepted_at") or b.get("said_no"): return k.back("You already answered this one.")
            at = k.now(c).isoformat()[:19]; store.put(c, "authorizations", auth, dict(backup=b | {"accepted_at" if did == "taken" else "said_no": at}), r["pid"], why="Answered a handoff"); line = f"{r['pid']}:need:plan:{r['body']['payer_id']}"
            if did == "taken" and k.may_write("need-line") and store.worked(c, "work-line", r["pid"], line.replace(":need:", ":work:")): store.put(c, "need-line", line, dict(line_id=line, patient=r["pid"], from_whom=dict(person=b["person"], name=b["name"], role=b["role"])), r["pid"], why="Took a line on the needs list")
            k.note(c, "changed", "Took a request to a plan" if did == "taken" else "Turned down a request to a plan", r["pid"], request=auth)
        return k.back("It's yours now." if did == "taken" else f"Told {b['asked_by_name']}. It stays with {(b.get('held_by') or {}).get('name', 'them')}.")

    @k.screen("RV03", needs=["authorizations", "plan-answer"], find=first_request)
    def balance(**v):
        key = v["request"]; k.fresh()
        with k.seen() as c:
            row = c.execute("select patient_id pid, branch, body from record where source = 'authorizations' and record_key = %s", (key,)).fetchone()
            if not row: return k.refuse("An approval", None, 404)
            a, pid = row["body"], row["pid"]; now = k.now(c); today = now.date().isoformat(); N = k.names(c); name = heads(c, [pid]).get(pid, pid); plan = next((r["body"] for r in store.worked(c, "plan-answer", pid) if r["body"]["payer_id"] == a["payer_id"]), {}); every = sorted((r["body"] | {"key": r["key"]} for r in store.find(c, "authorizations", pid) if r["body"]["payer_id"] == a["payer_id"]), key=lambda x: (x["asked"], x["key"]))
            under = (plan.get("uses") or {}).get(key, []); wait = (plan.get("waiting") or {}).get("auth_id") == key; live = plan.get("auth_id") == key or wait; loose = [i for i in plan.get("over", []) + plan.get("over_next", [])] if live else []; V = {r["record_key"]: r["body"] for r in c.execute("select record_key, body from record where source = 'visits' and record_key = any(%s)", (under + loose,))} if k.may("visits") else {}
            check = next(iter(c.execute("select body from record where source = 'eligibility-checks' and patient_id = %s order by body->>'checked_at' desc limit 1", (pid,)).fetchall()), {}).get("body") if k.may("eligibility-checks") else None; order = c.execute("select record_key key, body from record where source = 'orders' and patient_id = %s and jsonb_typeof(body->'frequencies') = 'array' order by body->>'taken' desc limit 1", (pid,)).fetchone() if k.may("orders") else None
            papers = {r["record_key"]: r["body"] for r in c.execute("select record_key, body from record where source = 'documents' and record_key = any(%s)", (a.get("sent_with") or [],))} if k.may("documents") else {}; past = store.history(c, "authorizations", key); has, back = holder(c, row["branch"], key); ask = next((r for r in store.worked(c, "approval-request", pid) if r["body"]["auth_id"] in (key, plan.get("auth_id"))), None) if live else None; k.note(c, "read", "Authorization balance", pid, request=key)
        payer = (N.get(a["payer_id"]) or "The plan").replace(" (made up)", ""); n = next(i for i, x in enumerate(every) if x["key"] == key) + 1; granted = a.get("approved_visits") or 0; done = [i for i in under if (V.get(i) or {}).get("status") == "done"] if V else under[:plan.get("used") or 0] if plan.get("auth_id") == key else under; held = [i for i in under if i not in done]; left = granted - len(under)
        state = ("Waiting for the plan", "warn") if not a.get("answered") else ("Denied", "red") if a["answer"] != "Approved" else ("Partial grant", "warn") if a.get("asked_for") and granted < a["asked_for"] else ("Ended", "mute") if (a.get("last_day") or "9") < today else ("All used", "red") if not left else ("Approved", "mint")
        whole = max(granted + len(loose), 1); pct = lambda x: 100 * x / whole; dates = f"{short_day(a['first_day'])} to {short_day(a['last_day'])}" if a.get("first_day") else "No dates yet"
        top = d.panel(f"{name}  /  Approval {n} of {len(every)}", d.stack(d.grid(3, big("Requested", many(a["asked_for"], "visit") if a.get("asked_for") else short_day(a["asked"]), f"Asked {short_day(a['asked'])}" if a.get("asked_for") else "How many wasn't written down"), big("Granted", many(granted, "visit") if a.get("answered") else "No answer", f"{payer} · {dates}" if granted else a.get("why") or (f"{payer} should answer by {short_day(plan['waiting']['due'])}" if wait and plan["waiting"].get("due") else payer), "mint" if granted else "warn"), big("Available", many(left, "visit"), f"{len(held) or 'None'} held for visits ahead", "mint" if left else "warn")),
            track([(pct(len(done)), "mint"), (pct(len(held)), "cyan"), (pct(left), "mute"), (pct(len(loose)), "warn")]), d.flex(d.dot(f"Used {len(done)}", "mint"), d.dot(f"Held {len(held)}", "cyan"), d.dot(f"Left {left}", "mute") if left else "", d.dot(f"Not approved {len(loose)}", "warn") if loose else "")), d.tag(*state))
        line = lambda i, tag: d.R(d.sub(words.VISIT.get(V[i].get("visit_type"), "Visit"), N.get(V[i].get("staff_id"), "Nobody on it")), short_day(V[i]["date"]), "1", tag, "Made" if V[i]["status"] == "done" else "Planned", href=page(pid, ["visits", i]))
        lines = sorted((i for i in under + loose if i in V), key=lambda i: (V[i]["date"], i)); tag = lambda i: d.tag("Used", "mint") if i in done else d.tag("Held", "cyan") if i in held else d.tag("Not approved", "red" if V[i]["status"] == "done" else "warn")
        table = d.flush("Service reservations", d.table(["Visit", "Service date", "Units", "Decision", "Visit state"], [line(i, tag(i)) for i in lines], empty="Your job shows the count and not the visits." if not k.may("visits") else "No visit is under this one." if a.get("answered") else "The plan hasn't answered, so no visit can be held under it.", id="rvVisits"), many(len(under) + len(loose), "linked visit"))
        same = check and check["payer_id"] == a["payer_id"]; answer = next((h for h in past if h["body"].get("answered")), None)
        checks = d.panel("Coverage checks", d.rows([(f"Eligibility • {short_day(check['checked_at'])}", d.tag("Active", "mint") if check["active"] is not False else d.tag("Not active", "red")), ("Plan on file", d.tag("Matches", "mint") if same else d.tag((N.get(check["payer_id"]) or "Another plan").replace(" (made up)", ""), "red"))] if check else [("Eligibility", d.tag("Never checked", "warn") if k.may("eligibility-checks") else "Not shown to your job")]) + d.rows([("Network", d.tag(plan["network"], "mint" if plan["network"] in ("In network", "Any") else "warn") if plan.get("network") else "Not on file"),
            (d.link(f"{order['body']['kind']} of {short_day(order['body']['taken'])}", u, cls="") if order and (u := page(pid, ["orders", order["key"]])) else "Order", (d.tag(f"Signed {short_day(order['body']['signed'])}", "mint") if order["body"].get("signed") else d.tag("Not signed", "warn")) if order else "None with a schedule" if k.may("orders") else "Not shown to your job"), ("Branch", f"{row['branch']} branch"), ("Decision source", (f"{said_by(answer['name'])} · {short_day(a['answered'])}" if answer else short_day(a["answered"])) if a.get("answered") else "No answer yet")]))
        no = [x for x in (plan.get("denial") or {}).get("open", [])]; hurt = next((x for x in no if "approved" in (x["reason"] or "").lower()), no[0] if no else None); u = hurt and (k.url("RV06", claimId=hurt["claim_id"]))
        tell = d.note(f"{many(len(loose), 'visit')} with no approval", plan.get("next", ""), "red" if any((V.get(i) or {}).get("status") == "done" for i in loose) else "warn") if loose else d.note("The plan hasn't answered", plan.get("next", ""), "warn") if not a.get("answered") else d.note("Nothing is open on this one", plan.get("next", "") if live else "A later approval has taken over from it.", "mint")
        side = d.panel("Next review", d.stack(d.field("Decision to review", f"Approval {n}  /  " + (f"answered {short_day(a['answered'])}" if a.get("answered") else "no answer yet")), d.field("Specialist", named(has)), tell, d.note("A denied claim stays its own thing", j(f"The claim denied {short_day(hurt['denied'])} is for “{lower(hurt['reason'])}”. An approval that comes now doesn't answer it. ", d.link("Open the denial", u) if u else f"{hurt['state']}."), "violet") if hurt else ""))
        can = k.may_write("authorizations"); docs = [d.row(d.link(x["kind"], page(pid, ["documents", i]), cls="") if page(pid, ["documents", i]) else x["kind"], short_day(x["dated"])) for i, x in papers.items()]
        say = d.form("/operations/approvals/answer", d.say("answer", "Their answer", options=[("Approved", "Approved"), ("Denied", "Denied")], need=True), d.grid(3, d.say("visits", "Visits approved", "number", "", min=0, max=99), d.say("first", "First day", "date", today), d.say("last", "Last day", "date", "")), d.say("words", "Their reason, if they said no", rows=2), save="Write it down", auth=key) if can and not a.get("answered") else ""
        review = d.dialog("review", "The request", d.stack(d.rows([("Plan", payer), ("Asked", short_day(a["asked"])), ("How many", many(a["asked_for"], "visit") if a.get("asked_for") else "Wasn't written down"), ("Answered", short_day(a["answered"]) if a.get("answered") else "Not yet"), ("Approved", many(granted, "visit") if granted else "None"), ("Dates", dates)]), d.sub("What went with it", many(len(a.get("sent_with") or []), "document")), *(docs or [d.txt("Your job doesn't show the notes that went with it." if a.get("sent_with") else "Nothing was sent with it.")]), say, d.flex(d.btn("Ask for more visits", f"/operations/approvals?{urlencode({'for': ask['key']})}", "primary") if ask and ask["body"]["state"] in ("ready", "waiting for notes") and k.may_open("APR") else "", d.btn("Deadlines", f"/revenue/authorizations?for={key}"))))
        hist = d.dialog("history", "Every decision from this plan", d.stack(d.table(["Asked", "Answered", "Visits", "Dates"], [d.R(short_day(x["asked"]), short_day(x["answered"]) if x.get("answered") else "Not yet", str(x.get("approved_visits") or 0) if x.get("answered") else "", f"{short_day(x['first_day'])} to {short_day(x['last_day'])}" if x.get("first_day") else "", href=k.url("RV03", request=x["key"]), on=x["key"] == key) for x in every], stacks=True), d.sub("This one", "Who wrote what, and when"), *[d.txt(f"{stamp(h['known_at'])} · {said_by(h['name'])}: " + ("asked the plan" if h["body"].get("asked") else f"the plan's answer was {lower(h['body']['answer'])}" if h["body"].get("answer") else "the backup changed" if "backup" in h["body"] else "changed")) for h in past]))
        return k.desk("RV03", d.cols(1.55, 1, j(top, table), j(checks, side)), actions=[d.btn("Decision history", open="history"), d.btn("Review request", tone="primary", open="review")], dialogs=[review, hist], ctx=dict(patientId=pid))

    # ---- RV06. One denial

    def get(c, key): return next((r["body"] for r in store.worked(c, "denial-line", key=key)), None)
    def fewest(c, ctx):
        l = [r["body"] for r in store.worked(c, "denial-line")]; claim, pid = ctx.get("claimId") or ctx.get("claim"), ctx.get("patientId"); rank = lambda b: (b["state"] not in LIVE, b["days_left"] is None, b["days_left"] if b["days_left"] is not None else 0, b["denial"])
        pick = [b for b in l if b["claim_id"] == claim] or [b for b in l if pid and b["patient"] == pid] or l; return dict(appeal=min(pick, key=rank)["denial"]) if pick else None
    def owner(b):
        """The biller has it until somebody else says they do."""
        t = next((x for x in reversed(b["work"]) if x["step"] in ("backup", "took", "can't")), None); off = next((x for x in reversed(b["work"]) if x["step"] == "backup"), None); took = next((x for x in reversed(b["work"]) if x["step"] == "took"), None)
        return (dict(person=took["by"], name=took["name"], role=None) if took else b["owner"]), off and dict(off["to"], by=off["due"], asked_by=off["name"], state={"backup": "asked", "took": "took", "can't": "no"}[t["step"]])
    def letter(b, name, me, why=None): return "\n".join([f"To {b['payer']},", "", f"We're appealing your denial of claim {b['claim_id']} for {name}, {short_day(b['first_day'])} to {short_day(b['last_day'])}. You denied it {short_day(b['denied'])} for this reason: {lower(b['reason'])}.", "", *(["Our record shows this:"] + [f"- {x['what']}" for x in b["proof"]] if b["right"] == "no" else [why or "Our reason goes here when somebody says yes."]), "", "The pages are attached. Please review the claim again.", "", me])

    @k.screen("RV06", needs=["denial-line"], find=fewest)
    def appeal(appeal):
        k.fresh()
        with k.seen() as c:
            b = get(c, appeal)
            if not b: return k.refuse("A denial", None, 404)
            pid = b["patient"]; now = k.now(c); name = heads(c, [pid]).get(pid, pid); N = k.names(c); claim = next((r["body"] for r in store.worked(c, "claim-check", key=b["claim_id"])), None) or {}; asks = [r["body"] | {"key": r["key"]} for r in store.find(c, "record-requests", pid) if r["body"]["claim_id"] == b["claim_id"]] if k.may("record-requests") else []
            wait = [r["body"] for r in store.find(c, "outside-request", pid) if isinstance(r["body"].get("about"), dict) and r["body"]["about"].get("denial") == appeal] if k.may("outside-request") else []; has, back = owner(b); folk = mates(c, sorted(FILES - {"Founder"}), b["branch"], {has["person"]}); lib = read(c)
            total = {r["source"]: r["n"] for r in c.execute("select source, count(distinct record_key) n from part where patient_id = %s and source in ('documents', 'visits', 'claims', 'authorizations') group by source", (pid,))}; deep = {x["record"][1]: store.get(c, *x["record"]) for x in b["proof"] if x["record"] and k.may(x["record"][0])}; k.note(c, "read", "A denial", pid, denial=appeal)
        may = g.me["role"] in FILES and k.may_write("appeal-work"); st, right, left = b["state"], b["right"], b["days_left"]; base = f"/revenue/appeals/{appeal}"; seen = print_of(b); live = st in LIVE; late = left is not None and left < 0; missing = right == "yes"; amount = dollars(b["expected_cents"]); did = {"yes": "Said yes to the appeal", "filed": "Appeal filed", "let it stand": "Let it stand", "opened again": "Opened again", "note": "Wrote a note", "asked": "Asked for the missing piece", "answer": "The plan answered the appeal", "backup": "Asked for a backup", "took": "Took it over", "can't": "Couldn't take it"}
        # What happened, in order
        ev = [(claim.get("sent"), "Claim sent", b["claim_id"], "Delivered" if claim.get("replies") else "Sent")] + [(r["at"], "The payer answered", "Claim reply", r["reply"] + ("" if r["at"] <= b["denied"] else ". The denial stands")) for r in claim.get("replies", [])] + [(x["at"], "Records sent", "Fax receipt", "Delivered") for x in b["proof"] if x["record"] and x["record"][0] == "faxes"] + [(r["asked"], "Records asked for", d.link("Record request", u) if (u := k.url("RRQ", request=r["key"])) else "Record request", r.get("outcome") or ("Sent" if r.get("sent") else "Open")) for r in asks]
        ev += [(b["denied"], "Denied", "Denial " + appeal.split("-")[-1], b["reason"])] + ([(b["appealed"], "Appeal filed", "The first records", "Waiting" if st == "waiting for an answer" else b["outcome"])] if b["appealed"] and not any(x["step"] == "filed" for x in b["work"]) else []) + [(x["at"], did.get(x["step"], cap(x["step"])), x["name"], x["receipt"] or x["answer"] or x["note"] or (x["to"] or {}).get("name") or "Written down") for x in b["work"]] + [(r["at"], "Paid", "Payment notice", (r["note"] or "Paid") + (f", {dollars(claim['paid_cents'])}" if claim.get("paid_cents") and len(claim["paid"]) == 1 else "")) for r in claim.get("paid", [])]
        ev = sorted((x for x in ev if x[0]), key=lambda x: str(x[0])); events = d.flush(f"{name}  /  {short_day(b['first_day'])} to {short_day(b['last_day'])}" if b["first_day"] else name, d.table(["Date", "Event", "Source", "Disposition"], [d.R(short_day(t), e, s, w, on=e == "Denied") for t, e, s, w in ev], id="rvEvents"), d.tag(*APPEAL[st]) if st not in LIVE else d.tag("Denied", "red"))
        # The one thing
        ask_office = missing and (b["began"] or {}).get("role") == "Intake nurse"; asked = wait[-1] if wait else None
        fix = d.btn("Ask the office for it", tone="primary", open="ask") if ask_office and live and may and k.may_write("outside-request") and not asked else ""; auth = next((x["record"][1] for x in b["proof"] if x["record"] and x["record"][0] == "authorizations"), None)
        if missing: one = d.note(f"Missing: {b['piece']}", d.stack(el("p", f"{b['holder']} {'had it to give' if ask_office else 'had the request'}. {chart(b['proof'][0]['what'], b['proof'][0]['record']) if b['proof'] else ''} {'The office was asked ' + stamp(asked['sent_at']) + '.' if asked else 'The intake nurse asks the office.' if ask_office else 'The authorization clerk asks the plan.'}"), d.flex(fix, d.btn("Open the approval", u) if auth and (u := k.url("RV03", request=auth)) else "", d.btn("Open the referral", u) if ask_office and (u := k.url("RF02", patientId=pid)) else "")), "red")
        elif right == "no": one = d.note("The payer was wrong, and here's the proof", d.stack(*[el("p", d.link(x["what"], u, cls="") if (u := page(pid, x["record"])) else x["what"], ".") for x in b["proof"]]), "mint")
        else: one = d.note(f"Missing: {b['piece']}", f"{cap(b['holder'] or 'nobody yet')} has it. {b['lesson']}", "violet")
        stood = b["changed"] and d.note("Somebody has to look again", f"{next(x['name'] for x in reversed(b['work']) if x['step'] == 'yes')} said yes to this appeal. Since then: {'; '.join(b['changed'])}.", "red") or ""
        why = d.panel("Payer reason", d.stack(d.sub(b["reason"], " · ".join((b["payer"], f"Denied {short_day(b['denied'])}", amount, b["claim_id"]))), one, stood, d.note("An approval that comes later doesn't settle this", "Only one that covered those days does. Check the dates before you rely on it.") if "approved" in (b["reason"] or "").lower() and live else ""), d.tag(*RIGHT[right]))
        desk_ = (b["began"] or {}).get("role"); spot = {"Intake nurse": ("OP02", "the intake page", "/operations/referrals#lessons"), "Authorization clerk": ("APR", "the approvals page", "/operations/approvals#lessons")}.get(desk_)
        taught = d.panel("What it taught us", d.stack(d.txt(b["lesson"], ""), d.rows([("Where it began", (b["began"] or {}).get("where") or "Nobody can say yet"), ("Who hears it", (d.link(f"The {words.low(desk_)}, on {spot[1]}", spot[2]) if k.may_open(spot[0]) else f"The {words.low(desk_)}, on {spot[1]}") if spot and missing else "Nobody at the agency. The record was right" if right == "no" else "Nobody yet")]))) if b["lesson"] else ""
        # The clock
        rule = None
        try: rule = lib.payer(b["payer_id"], b["denied"])
        except NoRule: pass
        days = rule and rule.data.get("appeal_days"); gone = b["appealed"]; tone = "mint" if gone or st == "won" else "red" if late or left is not None and left <= 7 else "warn"; rcpt = next((x["receipt"] for x in reversed(b["work"]) if x["step"] == "filed"), None); mine = back and back["state"] == "asked" and back["person"] == g.me["person_id"]; past = back and back["state"] == "asked" and back["by"] < now.isoformat()[:16]
        clock_ = d.panel("Appeal clock", d.stack(big(f"File by {words.nice_day(b['appeal_due'])}" if b["appeal_due"] and not gone else "Filed" if gone else "No day on file", (away(left) if left is not None else "Let stand" if st == "let stand" else "Settled") if not gone else short_day(gone), f"{b['payer']} gives {days} days from the denial" if days else "The plan's rule isn't on file. Read the letter", tone), d.note("Two dates disagree", "The plan's letter and its own rule give different last days. FAITH holds to the earlier one.", "warn") if b["dates_disagree"] else "",
            d.rows([("Has it", named(has)), (f"Backup by {soon(back['by'], now)}" if back and back["state"] == "asked" else "Backup", (back["name"] if back["state"] == "asked" else f"{back['name']} said no" if back["state"] == "no" else f"{back['name']} took it") if back else "Nobody yet"), ("Filing receipt", d.tag(rcpt, "mint") if rcpt else d.tag("In the first records", "mint") if gone else d.tag("Missing", "warn"))]), d.flex(d.do("I have it", f"{base}/took", "primary"), d.do("I can't take it", f"{base}/cant")) if mine and live else d.btn("Set a backup" if not back or not past else "Ask somebody else", open="backup") if may and live and folk and not (back and back["state"] == "asked" and not past) else ""))
        # The packet
        def title(x):          # what one page is, short enough for a list
            y = deep.get(x["record"][1]) if x["record"] else None; src = x["record"] and x["record"][0]; return f"Approval, {short_day(y['first_day'])} to {short_day(y['last_day'])}" if y and src == "authorizations" and y.get("first_day") else f"Fax receipt of {short_day(y['at'])}" if y and src == "faxes" else x["what"]
        pages = [("The plan's denial", None, d.tag("Included", "mint"))] + ([("The letter", None, d.tag("Included", "mint"))] if not missing else []) + [(title(x), page(pid, x["record"]), d.tag("Included", "mint")) for x in b["proof"] if not missing] + ([(cap(b["piece"]), None, d.tag("Missing", "red"))] if missing or right == "can't tell" else [])
        inside = Counter(x["record"][0] for x in b["proof"] if x["record"] and not missing); out = [many(n, x) for n, x in ((total.get("visits", 0) - len(claim.get("visit_ids") or []), "other visit"), (total.get("documents", 0) - inside["documents"], "other page"), (total.get("authorizations", 0) - inside["authorizations"], "other approval"), (total.get("claims", 1) - 1, "other claim")) if n > 0]
        yes = b["yes"]; go = "The packet doesn't have the missing piece yet" if missing else None
        push = j(d.btn("File the appeal", tone="primary", open="file") if yes and st == "ready to send" else d.btn("Say yes to this appeal", tone="primary", open="packet", off=go) if live and st != "too late" else "", d.btn("Let it stand", open="stand") if live else "", d.btn("Open it again", open="again") if st == "let stand" and not (b["appeal_due"] and b["appeal_due"] < now.date().isoformat()) else "", d.btn("Write down their answer", tone="primary", open="answer") if st == "waiting for an answer" else "", d.btn("Write a note", open="note")) if may else ""
        packet = d.panel("Packet contents", d.stack(el("div", *[d.row(d.link(t, u, cls="") if u else t, tag) for t, u, tag in pages], *[d.row(t, d.tag("Left out", "mute")) for t in out], d.row("A named yes", d.tag(yes["name"], "mint") if yes else d.tag("Not needed now", "mute") if not live else d.tag("Required", "warn"))), d.flex(push)), d.tag("Draft", "cyan") if live else "")
        # The sheets
        def sheet(x):
            y = deep.get(x["record"][1]) if x["record"] else None
            if not y: return d.txt(x["what"], "")
            if x["record"][0] == "documents": return el("div", y.get("text") or "This page has no words on file.", cls="sheet")
            if x["record"][0] == "faxes": return d.rows([("Sent", stamp(y["at"])), ("Pages", str(y["pages"])), ("How", y["route"]), ("Receipt", d.tag(y["result"], "mint")), ("Number", x["record"][1])])
            if x["record"][0] == "authorizations": return d.rows([("Approved", many(y["approved_visits"], "visit")), ("Dates", f"{short_day(y['first_day'])} to {short_day(y['last_day'])}"), ("Answered", short_day(y["answered"]))])
            return d.txt(x["what"], "")
        me = yes["name"] if yes else f"{g.me['name']}, {words.low(g.me['role'])}"; first_ = d.sub("Page 1. The plan's denial", f"Claim {b['claim_id']}"); shown = [d.wrap("sheetRow", first_, d.rows([("Denied", words.nice_day(b["denied"])), ("Their reason", b["reason"]), ("Dates of care", f"{short_day(b['first_day'])} to {short_day(b['last_day'])}")]), autofocus=True, tabindex="-1")] + ([] if missing else [d.wrap("sheetRow", d.sub("Page 2. The letter", "FAITH fills it in from the record"), el("div", letter(b, name, me, yes and next(x["note"] for x in reversed(b["work"]) if x["step"] == "yes")), cls="sheet"))]) + [d.wrap("sheetRow", d.sub(f"Page {i}. {title(x)}", cap(words.source(x["record"][0])[0]) if x["record"] else ""), sheet(x)) for i, x in enumerate([] if missing else b["proof"], 3)] + [d.wrap("sheetRow", d.sub("Left out", "Only pages about this denial go"), d.rows([(t, "Not about this denial") for t in out]) if out else d.txt("Nothing else is in the chart."))]
        sayyes = d.form(f"{base}/yes", d.say("note", "What settles it, in your words", rows=3, need=True, hint="FAITH can't tell on this one, so the plan needs your reason") if right == "can't tell" else "", d.say("looked", "I read this packet and what's behind it", "checkbox", need=True), d.txt("Your yes covers exactly these pages. If one changes, somebody has to look again."), save="Yes, appeal it", seen=seen) if may and live and not missing and st != "too late" and st != "ready to send" else d.note("Not ready for a yes", f"The packet doesn't have {b['piece']} yet.", "red") if missing and live else ""
        opts = "" if not folk else [("", "Pick someone")] + [(m["person"], f"{m['name']}, {m['role']}") for m in folk]; t = now + timedelta(days=1); dlg = [d.dialog("packet", "The packet", d.stack(*shown, sayyes)), d.dialog("basis", "Where the last day comes from", d.stack(d.rows([("Denied", words.nice_day(b["denied"])), ("The plan gives", f"{days} days" if days else "Not on file"), ("Last day to appeal", words.nice_day(b["appeal_due"]) if b["appeal_due"] else "Not known"), ("Where the rule is", f"{rule.source}, version {rule.version}" if rule else "Not on file")]), d.note("Two dates disagree", "FAITH holds to the earlier one.", "warn") if b["dates_disagree"] else d.txt("The plan's letter and its own rule give the same day." if b["appeal_due"] else "")))]
        if may and live: dlg += [d.dialog("stand", "Let it stand", d.form(f"{base}/stand", d.txt(f"{amount} stays unpaid, and nobody appeals. It keeps its place in the history."), d.say("note", "Why", rows=2, need=True), save="Let it stand", seen=seen))] + ([d.dialog("backup", "Set a backup", d.form(f"{base}/backup", d.say("to", "Who should have it", options=opts, need=True), d.wrap("pair", d.say("day", "They answer by", "date", t.date().isoformat(), need=True, min=now.date().isoformat()), d.say("time", "At", "time", "12:00", need=True)), d.note(f"It stays with {has['name']}", "It moves only when the person you pick says they have it.", "warn"), save="Ask them"))] if folk else [])
        if may and st == "ready to send": dlg.append(d.dialog("file", "File the appeal", d.form(f"{base}/file", d.txt(f"{yes['name']} said yes {stamp(yes['at'])}. {many(len(b['proof']) + 2, 'page')} go: the denial, the letter and what proves it."), d.note("This is a stand-in", "FAITH isn't connected to a payer. It writes a receipt with a made-up number, and nothing leaves.", "violet"), save="File it", seen=seen)))
        if may and st == "let stand": dlg.append(d.dialog("again", "Open it again", d.form(f"{base}/again", d.say("note", "Why", rows=2, need=True), save="Open it again", seen=seen)))
        if may and st == "waiting for an answer": dlg.append(d.dialog("answer", "What did they say?", d.form(f"{base}/answer", d.say("answer", "Their answer", options=[("", "Pick one"), ("Paid on appeal", "They'll pay it"), ("Denied again", "They said no again")], need=True), d.say("note", "What they said", rows=2), d.txt("The money shows when the payment notice comes, and not before."), save="Write it down", seen=seen)))
        if may: dlg.append(d.dialog("note", "Write a note", d.form(f"{base}/note", d.say("note", "What happened", rows=3, need=True), save="Save it", seen=seen)))
        if fix: dlg.append(d.dialog("ask", "Ask the office for it", d.form(f"{base}/ask", d.txt(f"This is what goes to {b['holder']}: “{want(b, name)}”"), d.note("This is a stand-in", "Nothing leaves FAITH. When the page comes back, it goes in the chart and this packet fills in by itself.", "violet"), save="Send it", seen=seen)))
        return k.desk("RV06", d.cols(1.3, 1, j(events, why, taught), j(clock_, packet)), actions=[d.btn("Claim tree", "/revenue/appeals"), d.btn("Deadline basis", open="basis"), d.btn("Preview packet", tone="primary", open="packet")], dialogs=dlg, ctx=dict(patientId=pid, claim=b["claim_id"], claimId=b["claim_id"]))

    def want(b, name): return f"We're caring for {name}, and a payer turned down the claim for {short_day(b['first_day'])} to {short_day(b['last_day'])}. We need {b['piece']}. If you have it, please send the signed page with its date. If you don't, please tell us."

    def step(key, step_, check, said, does=None, **more):
        """One step on a denial, once. It locks the denial, works it out again and then looks, so two people can't both do it and nothing old goes through."""
        with k.seen() as c:
            lock(c, "denial " + key); k.fresh(); b = get(c, key)
            if not b: return k.refuse("A denial", None, 404)
            if no := check(c, b): return k.back(no)
            now = k.now(c); row = dict(denial=key, claim_id=b["claim_id"], step=step_, by=g.me["person_id"], name=g.me["name"], at=later(now, b["work"])) | more | (dict(covers=b["covers"]) if step_ == "yes" else {}) | ((does(c, b, now) if does else None) or {})
            store.put(c, "appeal-work", store.new_key("appealstep"), row, b["patient"], b["branch"], why="A denial"); k.note(c, "changed", f"A denial: {step_}", b["patient"], denial=key)
        return k.back(said(b) if callable(said) else said)
    old = lambda b: request.form.get("seen") != print_of(b) and "Something on this denial changed since you opened the page. Look at it again first."
    done = lambda b: {"waiting for an answer": f"The appeal already went {short_day(b['appealed'])}.", "won": "It was already paid on appeal.", "over": "The plan already answered.", "let stand": "Somebody let it stand. Open it again first."}.get(b["state"])

    @k.change("/revenue/appeals/<key>/yes", writes="appeal-work", only=FILES)
    def approve_an_appeal(key):
        t = clean("note")
        return step(key, "yes", lambda c, b: done(b) or b["state"] == "ready to send" and f"{b['yes']['name']} already said yes." or b["state"] == "too late" and "The last day to appeal has passed." or b["right"] == "yes" and f"The packet doesn't have {b['piece']} yet, so there's nothing to say yes to." or old(b) or request.form.get("looked") != "yes" and "Check the box that says you read it." or b["right"] == "can't tell" and not t and "Say what settles it.", "Yes is written down. It can be filed now.", note=t or None)
    @k.change("/revenue/appeals/<key>/file", writes="appeal-work", only=FILES)
    def file_an_appeal(key):
        return step(key, "filed", lambda c, b: done(b) or b["changed"] and "The packet changed after the yes. Somebody has to look again." or b["state"] != "ready to send" and "Nobody has said yes to this appeal." or old(b), "Filed, with a made-up receipt. It's a stand-in, so nothing left FAITH.", receipt=receipt())
    @k.change("/revenue/appeals/<key>/stand", writes="appeal-work", only=FILES)
    def let_it_stand(key):
        t = clean("note"); return step(key, "let it stand", lambda c, b: done(b) or not t and "Say why." or old(b), "It stands. Your reason is kept with it.", note=t)
    @k.change("/revenue/appeals/<key>/again", writes="appeal-work", only=FILES)
    def open_it_again(key):
        t = clean("note"); return step(key, "opened again", lambda c, b: b["state"] != "let stand" and "It's already open." or not t and "Say why.", "It's open again.", note=t)
    @k.change("/revenue/appeals/<key>/answer", writes="appeal-work", only=FILES)
    def their_answer(key):
        a_, t = clean("answer"), clean("note"); return step(key, "answer", lambda c, b: a_ not in ("Paid on appeal", "Denied again") and "Pick what they said." or b["state"] != "waiting for an answer" and "Nothing is waiting on an answer." or a_ == "Denied again" and not t and "Write down what they said.", "Written down.", answer=a_, note=t or None)
    @k.change("/revenue/appeals/<key>/note", writes="appeal-work", only=FILES)
    def write_a_note(key):
        t = clean("note"); return step(key, "note", lambda c, b: not t and "Write something first.", "Saved with this denial.", note=t)
    @k.change("/revenue/appeals/<key>/backup", writes="appeal-work", only=FILES)
    def back_up_an_appeal(key):
        to, day, time = clean("to"), clean("day"), clean("time"); by = f"{day}T{time}"; pick = {}
        def check(c, b):
            has, back = owner(b); now = k.now(c).isoformat()[:16]; m = next((x for x in mates(c, sorted(FILES - {"Founder"}), b["branch"], {has["person"]}) if x["person"] == to), None); pick.update(m or {})
            return done(b) or not m and "Pick somebody whose job can file an appeal." or (not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d", by) or by <= now) and "Give them a day and a time that's still ahead." or b["appeal_due"] and day > b["appeal_due"] and f"The last day to appeal is {short_day(b['appeal_due'])}. Ask for an answer before that." or back and back["state"] == "asked" and back["by"] >= now and f"{back['name']} was already asked. Yours wasn't sent."
        return step(key, "backup", check, lambda b: f"Asked {pick['name']}. It stays with {owner(b)[0]['name']} until they take it.", does=lambda c, b, now: dict(to=dict(pick), due=by, held_by=owner(b)[0]))
    def answered(key, did, said):
        def check(c, b): _, back = owner(b); return (not back or back["person"] != g.me["person_id"]) and "Nobody asked you to take this one." or back["state"] != "asked" and "You already answered."
        return step(key, did, check, said)
    @k.change("/revenue/appeals/<key>/took", writes="appeal-work")
    def take_an_appeal(key): return answered(key, "took", "It's yours now.")
    @k.change("/revenue/appeals/<key>/cant", writes="appeal-work")
    def turn_down_an_appeal(key): return answered(key, "can't", "Written down. It stays where it was.")
    @k.change("/revenue/appeals/<key>/ask", writes=["appeal-work", "outside-request"], only=FILES)
    def ask_for_the_piece(key):
        from .orders import outside
        def send(c, b, now):
            office = next((r["record_key"] for r in c.execute("select record_key, body->>'name' n from record where source = 'referral-offices'") if r["n"].replace(" (made up)", "") == b["holder"]), None)
            name = heads(c, [b["patient"]]).get(b["patient"], b["patient"]); outside(c, cap(b["piece"]), dict(office=office, office_name=b["holder"], person=None, person_name=None), "Fax", want(b, name), dict(kind="appeal", denial=key), "The signed page, or a no", now, b["patient"], b["branch"], dict(rule="The last day to appeal", due=b["appeal_due"], next=(now.date() + timedelta(2)).isoformat()), question=True); return dict(note=f"{b['holder']}: {b['piece']}")
        def check(c, b): return done(b) or (b["right"] != "yes" or (b["began"] or {}).get("role") != "Intake nurse") and "There's nothing to ask an office for." or any(x["step"] == "asked" for x in b["work"]) and "The office was already asked."
        return step(key, "asked", check, "Asked. It's a stand-in, so nothing left FAITH.", does=send)

    # ---- Every denial, by reason

    @new("DNL", "/revenue/appeals", "Denials", ["denial-line"], "Biller", "Every denial by the payer's reason, and whether the payer was right.", "A payer that was right names our missing piece. One that was wrong comes with the proof.")
    def denied():
        k.fresh(); a = request.args; why, show = a.get("why", ""), a.get("show", "open"); show = show if show in ("open", "all", "yes", "no", "waiting") else "open"
        with k.seen() as c:
            every = [r["body"] for r in store.worked(c, "denial-line")]; fit = {"open": lambda b: b["state"] in LIVE, "all": lambda b: True, "yes": lambda b: b["right"] == "yes", "no": lambda b: b["right"] == "no", "waiting": lambda b: b["state"] == "waiting for an answer"}; l = [b for b in every if fit[show](b) and (not why or b["reason"] == why)]; l.sort(key=lambda b: (b["days_left"] is None, b["days_left"] if b["days_left"] is not None else 0, b["denial"])); rows, p, pages = paged(l); H = heads(c, {b["patient"] for b in rows}); k.note(c, "read", "Denials", None, found=len(l))
        Q = lambda **n: "/revenue/appeals?" + urlencode({x: v for x, v in {"show": show, "why": why, **n}.items() if v}); live = [b for b in every if b["state"] in LIVE]; total = lambda l: dollars(sum(b["expected_cents"] or 0 for b in l)); first = min((b["days_left"] for b in live if b["days_left"] is not None and b["days_left"] >= 0), default=None); num = lambda l, s: sum(b["right"] == s for b in l)
        by = Counter(b["reason"] for b in every); kinds = d.flush("By reason", d.table(["The payer's reason", "All", "Payer was right", "Payer was wrong", "Can't tell", "Still open"], [d.R(r, str(n), str(num(x, "yes")), str(num(x, "no")), str(num(x, "can't tell")), d.sub(str(len(o)), total(o)), href=Q(why="" if r == why else r, show="all" if r != why else show), on=r == why) for r, n in by.most_common() for x in ([b for b in every if b["reason"] == r],) for o in ([b for b in x if b["state"] in LIVE],)], stacks=True), many(len(every), "denial"))
        LIST = {"open": "Open, fewest days left first", "all": "Every denial", "yes": "The payer was right", "no": "The payer was wrong", "waiting": "Appealed, waiting for an answer"}
        table = d.flush(LIST[show] + (f": {lower(why)}" if why else ""), j(d.table(["Patient", "What it turns on", "Days left", "Amount", "Where it stands"], [d.R(d.sub(H.get(b["patient"], b["patient"]), f"{b['payer']} · denied {short_day(b['denied'])}"), d.sub(cap(b["piece"]) if b["right"] != "no" else "The payer was wrong", b["holder"] or "" if b["right"] != "no" else b["reason"]), d.u(away(b["days_left"]), "red" if b["days_left"] <= 7 else "") if b["days_left"] is not None else "", dollars(b["expected_cents"]), d.tag(*APPEAL[b["state"]]), href=f"/revenue/appeals/{b['denial']}") for b in rows], empty="No denial is open.", stacks=True, id="rvList"), turn(p, pages, Q)), many(len(l), "denial"))
        return k.desk("DNL", j(d.stats(("Open denials", str(len(live)), total(live), "warn" if live else "mint", Q(show="open", why="")), ("The payer was wrong", str(num(every, "no")), "The proof is in the record", "mint", Q(show="no", why="")), ("The payer was right", str(num(every, "yes")), "Each names our missing piece", "red", Q(show="yes", why="")), ("Fewest days left", str(first) if first is not None else "None", "To file the next appeal", "violet", Q(show="open", why=""))), kinds, table), actions=[d.btn("Appealed", Q(show="waiting", why="")), d.btn("Every denial", Q(show="all", why="")), d.btn("Record requests", u) if (u := k.url("RRL")) else ""])

    # ---- When Medicare asks for the records. Nobody here needs an amount, so there isn't one

    def asked_for(c, key): return next((r["body"] for r in store.worked(c, "record-packet", key=key)), None)
    def next_packet(c, ctx):
        l = [r["body"] for r in store.worked(c, "record-packet")]; pick = [b for b in l if ctx.get("patientId") and b["patient"] == ctx["patientId"]] or l; return dict(request=min(pick, key=lambda b: (bool(b["sent"]), b["due"], b["request"]))["request"]) if pick else None

    @new("RRL", "/revenue/record-requests", "Record requests", ["record-packet"], "Compliance lead", "Every time Medicare asked to see a claim's records, and when each packet has to be ready.", "Ready a week early, and nothing goes out without a named person's yes.")
    def record_requests():
        k.fresh(); show = "all" if request.args.get("show") == "all" else "open"
        with k.seen() as c:
            now = k.now(c); every = sorted((r["body"] for r in store.worked(c, "record-packet")), key=lambda b: (bool(b["sent"]), b["due"], b["request"])); live = [b for b in every if not b["sent"]]; l = every if show == "all" else live; rows, p, pages = paged(l); H = heads(c, {b["patient"] for b in rows}); k.note(c, "read", "Record requests", None, open=len(live))
        Q = lambda **n: "/revenue/record-requests?" + urlencode({"show": show, **n}); count = lambda s: sum(b["state"] == s for b in live); n = live[0] if live else None
        body = [d.R(d.sub(H.get(b["patient"], b["patient"]), f"{short_day(b['first_day'])} to {short_day(b['last_day'])}"), short_day(b["asked"]), short_day(b["ready_by"]), d.sub(short_day(b["due"]), el("span", away(b["days_left"]), cls="red" if b["days_left"] <= 7 else None) if b["days_left"] is not None else f"Sent {short_day(b['sent'])}"), b["owner"]["name"], d.sub(d.tag(*PACKET[b["state"]]), b["short"][0] if b["short"] and not b["sent"] else b["outcome"] or ""), href=f"/revenue/record-requests/{b['request']}") for b in rows]
        return k.desk("RRL", j(d.stats(("Open requests", str(len(live)), "Medicare is waiting on these", "cyan", Q(show="open")), ("A page is missing", str(count("a page is missing")), "Each one is named", "red" if count("a page is missing") else "mint"), ("Waiting for a yes", str(count("waiting for a yes")), "Every page is in", "warn"), ("Next one due", short_day(n["due"]) if n else "None", f"Ready by {short_day(n['ready_by'])}" if n else "Nothing is open", "violet")),
            d.flush("Open" if show == "open" else "Every request", j(d.table(["Patient", "Asked", "Ready by", "Due", "Owner", "Where it stands"], body, empty="Nobody has asked for records.", stacks=True, id="rvRecords"), turn(p, pages, Q)), many(len(l), "request"))), actions=[d.btn("Every request" if show == "open" else "Open only", Q(show="all" if show == "open" else "open")), d.btn("Denials", u) if (u := k.url("DNL")) else ""])

    @new("RRQ", "/revenue/record-requests/<request>", "Medicare asks for records", ["record-packet"], "Compliance lead", "One request, its packet page by page, and who said it could go.", "A page that changes after the yes puts the yes out.", find=next_packet)
    def records(**v):
        key = v["request"]; k.fresh()
        with k.seen() as c:
            b = asked_for(c, key)
            if not b: return k.refuse("A record request", None, 404)
            pid = b["patient"]; now = k.now(c); name = heads(c, [pid]).get(pid, pid); k.note(c, "read", "A record request", pid, request=key)
        may = k.may_write("packet-work"); st = b["state"]; base = f"/revenue/record-requests/{key}"; seen = print_of(b); left = b["days_left"]; early = (date.fromisoformat(b["ready_by"]) - now.date()).days; parts = sorted(enumerate(b["parts"], 1), key=lambda x: x[1]["state"] != "missing"); short, yes, sent = b["short"], b["yes"], b["sent"]; mine = b["owner"].get("person") == g.me["person_id"]; rcpt = next((x["receipt"] for x in reversed(b["work"]) if x["step"] == "sent"), None)
        gone = next((x for _, x in parts if x["state"] == "missing"), None); u = gone and page(pid, gone["record"]); who_has = {"documents": "The person who wrote it signs it.", "visits": "The clinician who made the visit writes it.", "orders": "The orders clerk asks the doctor to sign it.", "referrals": "The intake nurse asks the office that sent the referral."}.get((gone or {}).get("record", [""])[0] if gone and gone["record"] else "", "The compliance lead finds out who has it.")
        head = d.note(f"Missing: {lower(gone['name'])}", d.stack(el("p", f"{chart(gone['says'], ('documents',)).rstrip('.')}. {who_has}" + (f" {many(len(short) - 1, 'more page')} after this one." if len(short) > 1 else "")), d.flex(d.btn("Open it", u, "primary") if u else "")), "red") if gone and not sent else ""
        again = d.note("Somebody has to look again", f"{next(x['name'] for x in reversed(b['work']) if x['step'] == 'yes')} said yes to this packet. Since then: {'; '.join(b['changed'][:4])}.", "red") if b["changed"] and not sent else ""
        table = d.flush(f"{name}  /  {short_day(b['first_day'])} to {short_day(b['last_day'])}", d.table(["Page", "What it is", "What the record says", "Packet"], [d.R(str(i), d.link(x["name"], t, cls="") if (t := page(pid, x["record"])) else x["name"], x["says"] if k.may("documents") else "Not shown to your job", d.tag("Missing", "red") if x["state"] == "missing" else d.tag("In", "mint"), on=x is gone and not sent) for i, x in parts], id="rvPages"), d.tag(*PACKET[st]))
        did = {"took": "Took it", "yes": "Said yes to the packet", "sent": "Sent", "note": "Wrote a note", "outcome": "Medicare answered"}; ev = [(b["asked"], "Medicare asked for the records", b["payer"], "Open")] + ([(b["ready_since"], "Every page was in", "The chart", "Ready")] if b["ready_since"] else []) + ([(sent, "Sent", "The first records", f"{many(b['sent_early'], 'day')} early" if b["sent_early"] >= 0 else f"{many(-b['sent_early'], 'day')} late")] if sent and not rcpt else []) + [(x["at"], did.get(x["step"], cap(x["step"])), x["name"], x["receipt"] or x["answer"] or x["note"] or "Written down") for x in b["work"]] + ([("9", "Medicare answered", "The first records", b["outcome"])] if b["outcome"] and not any(x["step"] == "outcome" for x in b["work"]) else [])
        history = d.flush("What happened", d.table(["Date", "Event", "Source", "Disposition"], [d.R(short_day(t) if t != "9" else "No date kept", e, s, w) for t, e, s, w in sorted(ev, key=lambda x: str(x[0]))], id="rvEvents"))
        clock_ = d.panel("Packet clock", d.stack(big(f"Medicare needs it by {words.nice_day(b['due'])}", away(left) if left is not None else f"Sent {short_day(sent)}", f"Ready by {short_day(b['ready_by'])}, a week before" if not sent else f"{many(b['sent_early'], 'day')} before it was due" if b["sent_early"] >= 0 else f"{many(-b['sent_early'], 'day')} after it was due", "mint" if sent and b["sent_early"] >= 0 else "red" if left is None or left <= 7 or early < 0 and st != "ready to send" else "warn"),
            d.rows([("Owner", named(b["owner"])), ("Owned since", short_day(b["owner_since"])), ("Every page in", d.tag(short_day(b["ready_since"]), "mint") if b["ready_since"] else d.tag("Not yet", "red") if not sent else d.tag("Never", "red")), ("Receipt", d.tag(rcpt, "mint") if rcpt else d.tag("None on file", "warn") if sent else d.tag("Not sent", "warn"))]), d.do("I have it", f"{base}/took", ask=f"{b['owner']['name']} has it now. Take it over?") if may and not sent and not mine else ""))
        push = j(d.btn("Send the packet", tone="primary", open="send") if st == "ready to send" else d.btn("Say yes to this packet", tone="primary", open="yes") if not sent else d.btn("Write down their answer", tone="primary", open="answer") if st == "sent" else "", d.btn("Write a note", open="note")) if may else ""
        go = d.panel("Yes and sending", d.stack(d.rows([("Pages in", f"{len(b['parts']) - len(short)} of {len(b['parts'])}"), ("Missing", d.tag(str(len(short)), "red") if short else d.tag("None", "mint")), ("A named yes", d.tag(yes["name"], "mint") if yes else d.tag("No name on file", "red") if sent else d.tag("Required", "warn")), *([("Their answer", b["outcome"])] if b["outcome"] else [])]), d.note("It went before names were kept", "The first records say it was sent and don't say who agreed to it.", "warn") if sent and not yes else d.txt("The yes covers these pages as they are now. If one changes, somebody looks again.") if not sent else "", d.flex(push)), d.tag(*PACKET[st]))
        dlg = [d.dialog("dates", "Where the dates come from", d.rows([("Asked", words.nice_day(b["asked"])), ("Due", f"{words.nice_day(b['due'])}, on Medicare's letter"), ("Ready by", f"{words.nice_day(b['ready_by'])}, the agency's own rule: a week before"), ("Every page was in", words.nice_day(b["ready_since"]) if b["ready_since"] else "Not yet")]))]
        if may and not sent and st != "ready to send": dlg.append(d.dialog("yes", "Say yes to this packet", d.form(f"{base}/yes", d.rows([("Patient", name), ("Dates", f"{short_day(b['first_day'])} to {short_day(b['last_day'])}"), ("Pages in", str(len(b["parts"]) - len(short))), ("Missing", ", ".join(short) or "None")]), d.say("note", "Why it should go without the missing page", rows=2, need=True) if short else "", d.say("looked", "I went through every page", "checkbox", need=True), d.txt("Your yes covers exactly these pages."), save="Yes, it can go", seen=seen)))
        if may and st == "ready to send": dlg.append(d.dialog("send", "Send the packet", d.form(f"{base}/send", d.txt(f"{yes['name']} said yes {stamp(yes['at'])}. {many(len(b['parts']) - len(short), 'page')} {'goes' if len(b['parts']) - len(short) == 1 else 'go'}."), d.note("This is a stand-in", "FAITH isn't connected to Medicare. It writes a receipt with a made-up number, and nothing leaves.", "violet"), save="Send it", seen=seen)))
        if may and st == "sent": dlg.append(d.dialog("answer", "What did they say?", d.form(f"{base}/answer", d.say("answer", "Their answer", options=[("", "Pick one"), "Paid", "Part denied", "Denied"], need=True), d.say("note", "What they said", rows=2), save="Write it down")))
        if may: dlg.append(d.dialog("note", "Write a note", d.form(f"{base}/note", d.say("note", "What happened", rows=3, need=True), save="Save it")))
        first = d.btn("Send the packet", tone="primary", open="send") if may and st == "ready to send" else d.btn("Say yes to this packet", tone="primary", open="yes") if may and not sent else ""
        return k.desk("RRQ", d.cols(1.3, 1, j(head, again, table, history), j(clock_, go)), actions=[d.btn("Every request", "/revenue/record-requests"), d.btn("Deadline basis", open="dates"), d.btn("The claim", c_) if (c_ := k.url("RV05", claim=b["claim_id"])) else "", first], dialogs=dlg, ctx=dict(patientId=pid, claim=b["claim_id"]))

    def pack(key, step_, check, said, **more):
        """One step on a packet, once, the same way as a denial."""
        with k.seen() as c:
            lock(c, "packet " + key); k.fresh(); b = asked_for(c, key)
            if not b: return k.refuse("A record request", None, 404)
            if no := check(b): return k.back(no)
            store.put(c, "packet-work", store.new_key("packetstep"), dict(claim_id=b["claim_id"], step=step_, by=g.me["person_id"], name=g.me["name"], at=later(k.now(c), b["work"])) | more | (dict(covers=b["covers"]) if step_ == "yes" else {}), b["patient"], b["branch"], why="A record request"); k.note(c, "changed", f"A record request: {step_}", b["patient"], request=key)
        return k.back(said)
    stale = lambda b: request.form.get("seen") != print_of(b) and "The packet changed since you opened the page. Look at it again first."
    went = lambda b: b["sent"] and f"It already went {short_day(b['sent'])}."
    @k.change("/revenue/record-requests/<key>/took", writes="packet-work")
    def take_a_request(key): return pack(key, "took", lambda b: went(b) or b["owner"].get("person") == g.me["person_id"] and "You already have this one.", "It's yours now.")
    @k.change("/revenue/record-requests/<key>/yes", writes="packet-work")
    def approve_a_packet(key):
        t = clean("note"); return pack(key, "yes", lambda b: went(b) or b["state"] == "ready to send" and f"{b['yes']['name']} already said yes." or stale(b) or request.form.get("looked") != "yes" and "Check the box that says you went through it." or b["short"] and not t and "Say why it should go without the missing page.", "Yes is written down. It can go now.", note=t or None)
    @k.change("/revenue/record-requests/<key>/send", writes="packet-work")
    def send_a_packet(key): return pack(key, "sent", lambda b: went(b) or b["changed"] and "The packet changed after the yes. Somebody has to look again." or b["state"] != "ready to send" and "Nobody has said yes to this packet." or stale(b), "Sent, with a made-up receipt. It's a stand-in, so nothing left FAITH.", receipt=receipt())
    @k.change("/revenue/record-requests/<key>/answer", writes="packet-work")
    def medicare_answered(key):
        a_, t = clean("answer"), clean("note"); return pack(key, "outcome", lambda b: a_ not in ("Paid", "Part denied", "Denied") and "Pick what they said." or not b["sent"] and "It hasn't gone yet." or b["outcome"] and "Their answer is already written down.", "Written down.", answer=a_, note=t or None)
    @k.change("/revenue/record-requests/<key>/note", writes="packet-work")
    def note_on_a_packet(key):
        t = clean("note"); return pack(key, "note", lambda b: not t and "Write something first.", "Saved with this request.", note=t)
