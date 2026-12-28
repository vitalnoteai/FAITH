"""What each patient needs, the way the 1.3 workflow boards draw it: one list of everything still open (CN01), whether each reason for coming
is still true (CN02), and function against the plan and against what Medicare's formula expects (CN03). The ten scores, the answers the
formula needs and the locked goal weren't drawn (gaps DSG-09 to DSG-11), so they follow the same boards.

The engine works out every line. A person can say who has one and what's in the way. A line closes when the record shows it's done, so
there's no button here that closes one."""
import re, uuid
from urllib.parse import urlencode
from datetime import datetime
import psycopg
from flask import g, request
from .. import adapt, expected, field, people, store, words
from ..engine.lines import COMFORT, GOALS, HOLD, MANAGES, REACH
from ..engine.visits import ITEM, SCORE
from ..rules.library import NoRule, read
from ..ui import desk as d, flow as f
from ..ui.html import Markup, el, j
from .patients import DECIDES
from .visit import ask_form

PILL = {"overdue": ("Overdue", "red"), "due soon": ("Due soon", "warn"), "open": ("Open", "cyan"), "can't tell": ("Needs review", "violet"), "done": ("Done", "mint")}
ICON = {"usual": "users", "still": "heart", "fits": "search", "plan": "shield", "referral": "file", "feed": "alert", "mismatch": "alert", "missed": "calendar", "week": "calendar", "recertification": "refresh", "therapy-reassessment": "activity", "order-late": "clipboard", "order-sent": "clipboard"}
STANDS = {"True": ("Still true", "mint"), "Ending": ("Ending", "warn"), "Ended": ("Ended", "muted"), "Fits nothing": ("Needs a reviewer", "violet"), "Not confirmed": ("Not confirmed", "warn")}
REVIEWS = {"Director of nursing", "Patient care manager"}          # the named reviewer for care that matches no known need (HH-661)
SETS = {"RN", "PT", "OT", "ST", "Patient care manager", "Director of nursing"}          # who may set the goal or the answers behind the expected score
FRONT = {"Intake nurse", "Intake coordinator"}
MEDICARE_ASKS = [("done", "What is being done?"), ("why", "Why is it complicated for this patient?"), ("risk", "What could go wrong if someone without a license did it?"), ("found", "What did the clinician find?")]
RULE = "42 CFR 409.44(b)(1)"
NOT_A_REASON = re.compile(r"plateau|not improving|no improvement|isn't improving|isn't getting better|not getting better|(?:lack|absence) of (?:improvement|progress)|no (?:more |further )?progress|not (?:making )?progress|won't (?:get better|improve)|no longer improving|chronic|not restorative", re.I)

def lower(t): return t[:1].lower() + t[1:] if t and t[1:2].islower() and not re.match(r"[A-Z][a-z]{2} \d", t) else t
def many(n, w, more=None): return f"{n} {w if n == 1 else more or w + 's'}"
def stamp(t):
    """A date, or a date and a time, the way the boards write it."""
    if not t: return "No date"
    t = datetime.fromisoformat(t) if isinstance(t, str) else t; return f"{t:%b %-d}" + ("" if (t.hour, t.minute) in ((0, 0), (23, 59)) else f" · {t:%-I:%M %p}")
def who(w): return "Nobody yet" if not w or not w.get("name") else w["name"] + (f", {w['role']}" if w.get("role") and w["role"] != w["name"] else "")
def short(k): return k.split(":", 2)[2]          # a line's own name, without the patient in front
def whole_id(b): return re.sub(r":(?:work|intake):", ":need:", b["line_id"], count=1)          # the office's copy of a line and the line itself share one name
def sentence(t): return t if not t or t.rstrip()[-1:] in ".?!”" else t.rstrip() + "."

def lines(k, c, pid):
    """This patient's lines, as far as this person's job goes. A clinician or a manager sees the whole list. The office sees the lines its desk can close."""
    kind = "need-line" if k.may("need-line") else "intake-line" if g.me["role"] in FRONT else "work-line" if k.may("work-line") else None
    got = [r["body"] for r in store.worked(c, kind, pid)] if kind else []
    return got if kind == "need-line" else [b for b in got if g.me["role"] in b["jobs"]]
ORDER = {"feed": 0, "overdue": 1, "due soon": 2, "can't tell": 3, "open": 3, "done": 9}
def ranked(l): return sorted(l, key=lambda b: (0 if b["kind"] == "feed" else ORDER[b["state"]], b["sort"] if b["state"] != "done" else "", "" if b["state"] != "done" else [-ord(x) for x in b["sort"]], b["line_id"]))

TASK_STATES = (("open", "All open"), ("overdue", "Overdue"), ("due soon", "Due soon"),
               ("can't tell", "Needs review"), ("other", "Other open"), ("done", "Done · 2 weeks"))

def task_groups(tasks):
    """One definition for a chart count, the records it opens and the assigned-work list."""
    return {key: [b for b in tasks if (b["state"] != "done" if key == "open" else b["state"] == ("open" if key == "other" else key))]
            for key, _ in TASK_STATES}

def task_filter(groups, url, selected="", include_all=False):
    items = list(TASK_STATES)
    if include_all: items.insert(0, ("", "All tasks"))
    return el("nav", *[el("a", label, " ", el("b", len(groups[key])), href=url(key),
                         data_group=key, aria_current="page" if selected == key else None)
                       for key, label in items if key in groups], cls="care-counts", aria_label="Filter tasks by status")

def silent(top):
    """HH-663: when a source has stopped answering, the page says so before anything else. A list that can't be whole never looks empty."""
    if not top or top["can_tell"]: return ""
    if top.get("unread"): return f.note("FAITH can't read part of this chart", "One record has something missing or out of place. Until it's corrected, FAITH can't say what's needed here.", "violet")
    n = top["missing"][0]; at = top["checked"][n]["at"]; return f.note(f"{n} isn't answering", f"FAITH last read it {stamp(at)}. Anything done since then isn't here, so FAITH can't say this list is whole.", "violet")

def door(k, pid, record):
    """Where a record opens."""
    if not record: return None
    s, key = record[:2]; chart = lambda t: None if not k.may("patients") else f"/patients/{pid}?tab=records&show={t}" if k.may(t) else f"/patients/{pid}"          # some jobs see the money and not the chart
    if s == "visits": return k.url("CL09", encounterId=key) or chart("visits")
    if s == "assessments": return k.url("CL05", assessmentId=key) or chart("assessments")
    if s == "concern": return k.url("OP08", eid=key) if k.may("concern") else None
    if s == "orders": return k.url("CL06", orderId=key, patientId=pid) or chart("orders")
    if s == "medicines": u = k.url("CL07", patientId=pid); return u and f"{u}?m={key}" or chart("medicines")
    if s == "hospital-stays": return k.url("CL17", episodeId=key) or chart("hospital-stays")
    if s == "referrals": return k.url("RF02", referralId=key) or chart("referrals")
    return chart(s)

class Look:
    """One patient, read once for these three pages. None of it is there unless this person may see it."""
    def __init__(self, k, c, pid):
        self.k, self.pid, self.head = k, pid, store.get(c, "patients", pid); self.now = k.now(c)
        if not self.head: return
        self.name = f"{self.head['first']} {self.head['last']}"; self.names = k.names(c); self.status = people.status(c, pid); self.lines = ranked(lines(k, c, pid)); top = store.worked(c, "needs-list", pid); self.top = top[0]["body"] if top else None; self.hushed = store.worked(c, "quiet-line", pid) if k.may("quiet-line") else []
        see = lambda s: [r["body"] for r in store.worked(c, s, pid)] if k.may(s) else []
        self.needs, self.goals, self.function = see("need-standing"), sorted(see("episode-goal"), key=lambda b: b["episode"]), sorted(see("function"), key=lambda b: b["episode"])
        self.goal = self.goals[-1] if self.goals else None; self.now_fn = self.function[-1] if self.function else None; self.clocks = see("clock"); self.gaps = see("visit-gap")
        self.readings = sorted(see("reading"), key=lambda b: b["date"]); self.visits = sorted((r["body"] for r in store.find(c, "visits", pid)), key=lambda b: (b["date"], b.get("start") or "")) if k.may("visits") else []
        self.mates = field.team(c, people.record_rows(c, pid), self.names); self.sent = [r["body"] | {"key": r["key"]} for r in store.find(c, "message", pid)] if k.may("message") else []
        nurse = next((v for v in reversed(self.visits) if v["status"] == "done" and v["role"] in ("RN", "PT", "OT", "ST")), None); self.lead = nurse and dict(id=nurse["staff_id"], name=self.names.get(nurse["staff_id"], "Someone"), role=nurse["role"])
        on = self.goal and not self.goal["ended"] and self.status in ("On service", "In the hospital"); self.day = (self.now.date() - datetime.fromisoformat(self.goal["started"]).date()).days + 1 if on else None
        self.mine = next((v for v in self.visits if v["staff_id"] == g.me["person_id"] and v.get("arrived") and not v.get("left") and v["status"] != "done"), None)          # the visit this person is on right now
    def gap(self, b):
        """The gap on the schedule behind a line, when there's one."""
        k, v = b["kind"], b["record"][1]; tail = b["line_id"].rsplit(":", 1)[-1]
        fits = lambda y: y["visit"] == v if k == "missed-visit-note" else y["discipline"] == tail and y["kind"] != "no day yet" if k == "missed" else y["kind"] == "no day yet" and f":{y['discipline']}:" in b["line_id"]
        return next((f"{y['patient']}:{y['visit'] or y['discipline'] + ':' + y['week'][0]}" for y in self.gaps if fits(y)), None)
    def under(self): return " · ".join(x for x in (self.pid, f"Day {self.day}" if self.day else self.status, f"{self.lead['name']}, {self.lead['role']}" if self.lead else self.head["branch"] + " branch") if x)
    def heading(self, sid, act=""):
        tabs = [(s, t, u) for s, t in (("CN01", "Patient tasks"), ("CN02", "Skilled care"), ("CN03", "Progress toward goals")) if (u := self.k.url(s, patientId=self.pid))]
        return j(f.heading(self.name, self.under(), act), f.tabs(tabs, sid) if len(tabs) > 1 else "", silent(self.top))

def goal_words(b): return " · ".join(b["words"]) if b["words"] else b["goal"]

def proof_words(x, b):
    r = b["record"]; made = f"{words.source(r[0])[0]} · " if r else ""
    if r and r[0] == "visits" and (v := next((y for y in x.visits if y["visit_id"] == r[1]), None)): made = f"{words.visit(v)[0]} · {stamp(v.get('start') or v['date'])} · "
    c = [f"{n} read {stamp(s['at'])}" if s["answering"] else f"{n} last answered {stamp(s['at'])}" for n, s in b["source_checked"].items()]; return made + " · ".join(c)

DESKS = {"Scheduler", "Orders clerk", "Authorization clerk", "Intake nurse", "Intake coordinator", "Patient care manager", "Director of nursing"}
def takers(c, x, b):
    """Who a line can go to: the nurses and therapists on this patient's care, and the desks whose job can close it."""
    folk = c.execute("select person_id id, name, role from person where kind = 'person' and active and role = any(%s) and (branch is null or branch in ('All', '', %s)) order by role, name", (sorted((set(b["jobs"]) & DESKS) | {"Patient care manager"}), x.head["branch"])).fetchall()
    mates = [m for m in x.mates if m["id"] and m["role"] != "AIDE"]; have = {m["id"] for m in mates} | {g.me["person_id"]}; return [m for m in mates if m["id"] != g.me["person_id"]] + [m for m in folk if m["id"] not in have]

def routes(app, k):
    def anyone(c, ctx):
        """Whose list a menu means: the last patient this person looked at, their next visit, or whoever has the latest line."""
        pid = ctx.get("patientId") or g.me.get("last_patient")
        if not pid and g.me["role"] in field.DISC: pid = next((r["patient_id"] for r in people.on_day(c, k.now(c).date(), g.me["person_id"]) if r["body"]["status"] != "done"), None)
        if not pid: r = c.execute("select patient_id from worked_out where source = 'needs-list' order by (body->>'late')::int desc, record_key limit 1").fetchone(); pid = r and r["patient_id"]
        return dict(patientId=pid) if pid else None

    def look(pid, note):
        k.fresh()
        with k.seen() as c:
            x = Look(k, c, pid)
            if x.head: k.note(c, "read", note, pid)
        return x

    def page(sid, x, *body, dialogs=()): return k.flow(sid, j(*body), ctx=dict(patientId=x.pid), dialogs=dialogs)

    # ---- CN01, the list

    def closing(x, b):
        """What this person can do about one line, best first: (label, href or dialog, dialog)."""
        kind, me = b["kind"], g.me["person_id"]; url = lambda s, **a: k.url(s, patientId=x.pid, **a); out = []; boss = b["from_whom"] or {}
        if b["state"] == "done": return []
        if kind == "usual" and boss.get("person") == me:
            v = b["record"][1]
            if x.mine and x.mine["visit_id"] == v and url("ADP1", id=v): out.append(("Say what's usual", url("ADP1", id=v), None))
            elif u := url("CL10", noteId=next((y.get("note_id") for y in x.visits if y["visit_id"] == v), None)): out.append(("Add it to the note", u, None))
        elif kind == "usual" and x.sees_ask and any(m["id"] == boss.get("person") for m in x.mates):
            what = ITEM[b["item"]].lower(); out.append((f"Ask {boss['name']}", "ask-line", f.dialog("ask-line", f"Ask {boss['name']}", b["why"] and f.note("Two accounts disagree", b["why"], "warn"), ask_form(x.pid, [m for m in x.mates if m["id"] == boss["person"]], "What's usual", b["record"][1], f"How much help does {x.head['first']} usually need with {what} in the morning, during the day and at night?"))))
        if b.get("choices") and g.me["role"] in DECIDES and (q := next((y for y in x.clocks if y["name"] == b["clock"] and y.get("settles")), None)):
            pick = [el("label", el("input", type="radio", name="choice", value=y, required=True, checked=y == q.get("pick")), el("span", y), cls="tick") for y in b["choices"]]
            out.append(("Decide", "decide", f.dialog("decide", b["what"], f.form(f"/patients/{x.pid}/close-call", el("p", q["why"]), "" if q.get("pick") else f.note("FAITH can't tell which one", "The record doesn't settle it, so nothing is marked.", "violet"), *pick, f.say("why", "Why", rows=2, hint="Only if there's something the record doesn't say"), save="Save decision", call="|".join(q["settles"]), name=q["name"], back=here(x.pid, b)))))
        if kind in ("still", "fits") and (u := url("CN02")): out.append(("Review skilled need", u + (f"?need={b['needs'][0]}" if b.get("needs") else f"?need={b['record'][1]}" if kind == "fits" else ""), None))
        if kind in ("recertification", "therapy-reassessment") and (u := url("CN03")): out.append(("Compare function", u, None))
        go = lambda s, words, **a: out.append((words, u, None)) if (u := url(s, **a)) else None          # the page that settles it
        if kind == "hold": go("CL17", "Review scheduled visits", episodeId=b["record"][1])
        elif kind in ("resumption", "transfer-record", "transfer-summary", "transfer-stay"): go("CL17", "Review hospital stay")
        elif kind in ("recertification", "certification-period"): go("CL15", "Review recertification")
        elif kind in ("discharge-assessment", "discharge-summary", "call-after-discharge", "coverage-ending-notice"): go("CL13", "Review discharge")
        elif kind == "medicine" and (u := url("CL07")): out.append(("Compare medications", f"{u}?m={b['record'][1]}", None))
        elif kind == "plan" and (u := url("APR")) and b.get("record"): out.append(("Ask for more visits", f"{u}?for={x.pid}:{b['record'][1]}", None))
        elif kind == "note" and (u := url("CL09", encounterId=b["record"][1]) or (f"/my/notes/{b['record'][1]}" if (b["from_whom"] or {}).get("person") == g.me["person_id"] else None)): out.append(("Open the note", u, None))
        elif kind == "mismatch" and b["record"] and b["record"][0] == "orders" and (u := url("COD")): out.append(("Review coding differences", u, None))
        elif kind == "coverage" and (u := url("COV")): out.append(("Open coverage checks", u + "?show=changed", None))
        elif kind in ("missed", "week", "missed-visit-note") and (u := url("OP06")) and (s := x.gap(b)): out.append(("See who can go" if kind == "week" else "Review the visit" if kind == "missed-visit-note" else "Review missed visits", f"{u}?for={s}", None))
        if kind == "concern" and (u := door(k, x.pid, b["record"])): out.append(("Respond to concern", u, None))
        if (u := door(k, x.pid, b["record"])) and not (out and out[0][1] == u): out.append(("Open the record", u, None))
        if b["state"] == "overdue" and kind != "concern" and k.may("need-line") and (u := url("OP08", eid=b["line_id"])): out.append(("Request a decision", u, None))
        return out

    def here(pid, b): return f"/patients/{pid}/needs?line={short(b['line_id'])}"

    @k.screen("CN01", needs=["patients"], path="/patients/<patientId>/needs", find=anyone)
    def needs_list(patientId):
        x = look(patientId, "The needs list")
        if not x.head: return k.refuse("A needs list", patientId, 404)
        x.sees_ask = k.may_write("message")
        groups = task_groups(x.lines)
        live, done = groups["open"], groups["done"]
        groups[""] = live + done
        status = "open" if request.args.get("open") == "1" else request.args.get("status", "")
        if status not in groups: status = ""
        shown = groups[status]
        want = request.args.get("line"); sel = next((b for b in shown if want in (short(b["line_id"]), b["line_id"], whole_id(b))), shown[0] if shown and not want else None)
        say = "" if not k.may("episode-goal") or not x.goal else f.wrap("cnBanner", f.icon("heart", 26), el("div", el("b", f"“{x.goal['said']['words']}”" if x.goal.get("said") else goal_words(x.goal)),
            f.wrap("small muted", " · ".join(t for t in ((f"{x.goal['said']['who']} wrote this down · {stamp(x.goal['said']['at'])}" if x.goal.get("said") else f"The goals in the plan · {stamp(x.goal['set_at'])}" if x.goal["set_at"] else "No plan of care gives a goal yet"), *(x.goal.get("so_far") or [])) if t))))
        def q(**args): return "?" + urlencode({n: v for n, v in args.items() if v})
        rows = [el("a", el("span", f.icon(ICON.get(b["kind"], "clock"), 22), cls="cnTile"),
                   f.detail(b["what"], f"{who(b['from_whom'])} · {b['by_when']['words']}"), f.pill(*PILL[b["state"]]),
                   f.icon("chevron", 19), cls="cnItem", href=q(line=short(b["line_id"]), status=status),
                   aria_current="true" if b is sel else None) for b in shown]
        sure = x.top and x.top["can_tell"]
        hushed = x.hushed
        filters = task_filter(groups, lambda key: q(status=key) if key else f"/patients/{x.pid}/needs", status, True)
        empty = f.note("No tasks match this filter", "Choose another status to see other tasks for this patient.") if status else (
            f.note("No tasks listed", "No tasks are visible for your role on this patient.", "mint") if sure or not k.may("need-line") else
            f.note("Task list unavailable", "Check the chart before assuming all work is complete.", "violet"))
        foot = j(el("span", "Recent completions show recorded deadlines met or finished late in the last two weeks.", cls="muted small") if done else "",
                 f.button(f"Hidden alerts ({len(hushed)})", f"/quiet?patient={x.pid}", "ghost", "layers") if hushed else "",
                 f.button("Source history", tone="ghost", ico="clock", open="sources"))
        left = f.card("Patient tasks", f.stack(filters, f.wrap("cnList", rows) if rows else empty), foot=foot)
        dialogs = [sources(x, sel)]; right = ""
        if sel:
            acts = closing(x, sel); dialogs += [a[2] for a in acts if a[2]]; tone = PILL[sel["state"]]
            hand = k.may_write("need-line") and sel["state"] != "done" and sel["kind"] != "feed"
            if hand: dialogs += [give(x, sel), stuck(x, sel)]
            flag = sel.get("flag") and k.may_write("flag-judgment"); told = None          # was the flag real? It counts toward how often this kind is right, and closes nothing (HH-671)
            if flag:
                from .assurance import asks, heard, word
                with k.seen() as c: told = word(c, sel["flag"], sel["flag_row"])
                dialogs.append(asks(sel, here(x.pid, sel), f))
            facts = [f.row("Owner", el("strong", who(sel["from_whom"]) + (f", {sel['from_whom']['also']}" if (sel["from_whom"] or {}).get("also") else ""))), f.row("Deadline" if sel["state"] != "done" else "Completed", el("b", sel["by_when"]["words"]))]
            waiting = next((m for m in x.sent if (m.get("about") or {}).get("line") == whole_id(sel) and not m.get("acknowledged_at") and not any((y.get("about") or {}).get("answers") == m["key"] for y in x.sent)), None)
            actions = [f.button(t, u if not dlg else None, "primary" if i == 0 else "secondary",
                                "arrow" if i == 0 else "file", open=u if dlg else None)
                       for i, (t, u, dlg) in enumerate(acts)]
            right = el("div", f.card(sel["what"], f.stack(f.detail(x.name, x.pid), *actions[:1], f.detail("What happened" if sel["state"] == "done" else "Why this needs attention", el("span", sel["why"])), voices(sel), f.note("Completion record" if sel["state"] == "done" else "How to complete this task", sentence(sel["closed_by"]["did"] or sel["closed_by"]["needs"]), "mint" if sel["state"] == "done" else "cyan"),
                f.detail("Reason for delay", sentence(sel["whats_in_the_way"])) if sel["whats_in_the_way"] and sel["state"] != "done" else "", f.note("Offered to " + (waiting["to"].get("name") or "someone"), f"It stays with {who(sel['from_whom'])} until they take it.", "warn") if waiting else "", *facts, f.wrap("well small", f.icon("file", 19), " ", proof_words(x, sel)), f.wrap("small muted", sel["by_when"]["counted"]) if sel["by_when"].get("counted") else "", f.detail("Alert accuracy", heard(told)) if told else ""), f.pill(*tone),
                j(*actions[1:], f.button("Request reassignment", open="give", ico="users") if hand else "", f.button("Record a delay", open="stuck", tone="ghost", ico="edit") if hand else "", f.button("Review alert accuracy" if not told else "Change that answer", open="real", tone="ghost", ico="search") if flag else "")), data_come_here=True if want else None)
        if want and not sel:
            right = f.note("This task is no longer available", "Select a current task from the list. No other task has been selected.", "warn")
        return page("CN01", x, x.heading("CN01", f.button("Open patient chart", f"/patients/{x.pid}", ico="file")), say, f.split(left, right) if right else left, dialogs=dialogs)

    def voices(b):
        """The four voices on one line, when two of them don't agree (HH-652)."""
        if not b.get("voices"): return ""
        name = dict(documentation="The aide's notes", order="The order", clinician="The clinician", twins="Medicare")
        return f.stack(*[f.detail(name[n], f"{v['says']}" + (f" · {v['from']}" if v.get("from") and n != "twins" else "") + (f" · {stamp(v['at'])}" if v.get("at") else "")) if v.get("says") else f.detail(name[n], v.get("blank")) for n, v in b["voices"].items()])

    def sources(x, b):
        """When each source was read, and every part of the line people added."""
        rows = [f.row(f.detail(n, f"Last read {stamp(s['at'])}"), f.pill("Answering", "mint") if s["answering"] else f.pill("Not answering", "violet")) for n, s in ((x.top or {}).get("checked") or {}).items()]; more = []
        if b:
            with k.seen() as c: past = store.history(c, "need-line", b["line_id"]) if k.may("need-line") else []
            more = [f.detail(f"{h['name'] or 'Someone'} · {stamp(h['known_at'])}", " ".join(t for t in ((f"It went to {who(h['body']['from_whom'])}." if h["body"].get("from_whom") else ""), (f"In the way: {sentence(h['body']['whats_in_the_way'])}" if h["body"].get("whats_in_the_way") else "")) if t)) for h in past]
        return f.dialog("sources", "Source history", f.stack(*rows, *([f.detail(b["what"], f"Started at the {b['started_at']['step']} step" + (f", with {b['started_at']['who']}" if b["started_at"].get("who") else "") + ".")] if b and b.get("started_at") else []), *more, el("p", "A task closes when the chart records the required action. Reassigning a task or recording a delay leaves it open.", cls="muted small")))


    def give(x, b):
        with k.seen() as c: mates = takers(c, x, b)
        held = who(b["from_whom"])
        return f.dialog("give", "Request reassignment", f.form(f"/patients/{x.pid}/hand-over", f.detail(b["what"], b["by_when"]["words"]), f.say("to", "Assign to", options=[("", "Pick someone")] + [(m["id"], f"{m['name']}, {m['role']}") for m in mates], need=True), f.say("due", "Response deadline", kind="time"), f.say("words", "Message to recipient", rows=3, need=True), f.note(f"It stays with {held}", "The current owner remains responsible until the recipient accepts.", "warn"), save="Send the handoff", line=b["line_id"], back=here(x.pid, b)))
    def stuck(x, b):
        return f.dialog("stuck", "Record a delay", f.form(f"/patients/{x.pid}/in-the-way", f.detail(b["what"], b["why"]), f.say("way", "What is delaying this task?", rows=2, value="", need=True, hint=f"The list says: {b['whats_in_the_way']}" if b["whats_in_the_way"] else None), save="Save", line=b["line_id"], back=here(x.pid, b)))

    def the_line(c, pid):
        """A line that's really on this patient's list for this person. A made-up address gets nothing."""
        want = request.form.get("line", ""); return next((b for b in lines(k, c, pid) if whole_id(b) == want or b["line_id"] == want), None)

    @k.change("/patients/<pid>/in-the-way", writes="need-line")
    def in_the_way(pid):
        k.fresh(); way = request.form.get("way", "").strip()[:300]
        with k.seen() as c:
            b = the_line(c, pid)
            if not b or b["state"] == "done": return k.refuse("A patient task", pid, 404)
            if not way: return k.back("Say what's in the way first.", box="way")
            store.put(c, "need-line", whole_id(b), dict(line_id=whole_id(b), patient=pid, whats_in_the_way=way), pid, why=f"What's in the way: {b['what']}"); k.note(c, "changed", "Recorded a task delay", pid, was=b["whats_in_the_way"], now=way)
        return k.back("Saved. Everyone on this list sees it.")

    @k.change("/patients/<pid>/hand-over", writes="need-line")
    def hand_over(pid):
        """An offer, and nothing moves yet. It's theirs when they say so, and until then it stays where it is."""
        k.fresh(); t = request.form
        with k.seen() as c:
            x = Look(k, c, pid); b = x.head and the_line(c, pid)
            if not b or b["state"] == "done": return k.refuse("A patient task", pid, 404)
            to = next((m for m in takers(c, x, b) if m["id"] == t.get("to")), None); say = t.get("words", "").strip()
            if not to: return k.back("Pick who should have it.", box="to")
            if not say: return k.back("Say what they need to know.", box="words")
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("hand over " + whole_id(b),)); l = [r["body"] | {"key": r["key"]} for r in store.find(c, "message", pid)]; no = {(m.get("about") or {}).get("answers") for m in l if (m.get("about") or {}).get("kind") == "Can't take it"}
            if any((m.get("about") or {}).get("line") == whole_id(b) and (m.get("to") or {}).get("person") == to["id"] and not m.get("acknowledged_at") and m["key"] not in no for m in l): return k.back(f"{to['name']} already has this one and hasn't answered yet, so nothing was sent twice.")          # one handoff, however many people ask (ST08)
            offer(c, x, b, to, say, t.get("due")); k.note(c, "changed", "Requested task reassignment", pid, line=b["line_id"], to=to["id"])
        return k.back(f"Sent to {to['name']}. It stays with {who(b['from_whom'])} until they take it.")

    def offer(c, x, b, to, say, due):
        uid = "H" + uuid.uuid4().hex; at = datetime.strptime(due, "%H:%M").strftime("%-I:%M %p") if re.fullmatch(r"\d\d:\d\d", due or "") else None
        store.put(c, "message", uid, dict(message_id=uid, about=dict(patient=x.pid, kind="Handoff", line=whole_id(b), what=b["what"], due=at, due_at=f"{x.now:%Y-%m-%d}T{due}" if at else None, held_by=who(b["from_whom"]), sent_by=g.me["person_id"], sent_by_name=f"{g.me['name']}, {g.me['role']}"), to=dict(person=to["id"], seat=to["role"], name=to["name"]),
            why_them="They can close it", why_now=f"An answer is needed by {at}." if at else b["by_when"]["words"] + ".", words=say[:1000], where="Inbox", made_at=x.now.isoformat()[:19], was_it_needed="not known yet", after_hours=False), x.pid, why="A handoff"); return uid

    # ---- CN02, whether each reason for coming is still true

    @k.screen("CN02", needs=["need-standing"], path="/patients/<patientId>/skilled-need", find=anyone)
    def skilled_need(patientId):
        x = look(patientId, "The skilled needs")
        if not x.head: return k.refuse("Skilled needs", patientId, 404)
        with k.seen() as c: lib = read(c); past = [r["body"] for r in c.execute("select body from record where source = 'skilled-need-on-a-patient' and body->>'kind' = 'fits_nothing' and body->>'state' = 'True' order by last_known desc limit 5")]; notes = {r["body"]["visit_id"]: r["body"] for r in store.find(c, "documents", patientId) if r["body"].get("visit_id") and (r["body"].get("kind") or "").startswith("Visit note")} if k.may("documents") else {}
        rank = {"Fits nothing": 0, "Ending": 1, "Not confirmed": 2, "True": 3}; l = sorted(x.needs, key=lambda n: (rank.get(n["stands"], 4), n["need_id"])); n = next((n for n in l if n["need_id"] == request.args.get("need")), l[0] if l else None); act = f.button("Compare function", u, "primary", "arrow") if (u := k.url("CN03", patientId=x.pid)) else ""
        if not n: return page("CN02", x, x.heading("CN02", act), f.card("Skilled need review", f.note("No skilled need is in the record", "FAITH read the referral, the orders and every note and found nothing that says what takes a nurse or a therapist. That isn't the same as not covered. A person has to look." if (x.top or {}).get("can_tell") else "Part of the record can't be read right now, so FAITH can't say.", "violet")))
        def kind(n):
            try: return lib.need(n["kind"], x.now.date())
            except NoRule: return None
        r = kind(n); fits = n["stands"] == "Fits nothing"; tag = STANDS.get(n["stands"], (n["stands"], "muted")); v = next((y for y in x.visits if y["visit_id"] == n["last_visit"]), None); note = notes.get(n["last_visit"]); by = v and x.names.get(v["staff_id"], "Someone"); mate = v and next((m for m in x.mates if m["id"] == v["staff_id"]), None)
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n", re.sub(r"(?m)^[A-Z][A-Za-z ]+: ", "", note["text"])) if s.strip()] if note else []; did = [s for s in sents if adapt.matches("did", adapt.plain(s))][:3]; back = [s for s in sents if adapt.matches("response", adapt.plain(s)) or re.search(r"say back|could (?:say|show)|did it back|tolerated", s, re.I)][:3]
        picks = f.wrap("cnFilter", (el("a", (kind(y).name if kind(y) else y["kind"].replace("_", " ").capitalize()), href=f"?need={y['need_id']}", aria_current="true" if y is n else None) for y in l)) if len(l) > 1 else ""
        who_does = " or ".join(words.DISCIPLINE.get(z, z).lower() for z in n["by"]); first = x.head["first"]
        body = f.stack(picks, f.note("Clinical question", f"What did the {lower(n['discipline'])} do that took a license, and how did {first} respond?" if not fits else "What is being done, and why does it take a nurse or a therapist?", "cyan"), f.detail(r.name if r else n["kind"], (r.says if r else "") if not fits else "This doesn't match a known kind of skilled need. That isn't the same as not covered."),
            f.row(f.detail("What the latest note shows", f"“{n['words']}”" if n["words"] else "Nothing in the notes shows it."), f.pill(*tag)), f.row(f.detail("Last shown", f"{stamp(n['last_date'])}{f' · {by}' if by else ''}" if n["last_date"] else "No visit has shown it."), f.pill("Source record", "mint") if note else f.pill("No note yet", "warn")), f.row(f.detail("What would end it", n["ends_when"]), ""),
            f.detail("Decided", f"{n['decided'].get('name') or x.names.get(n['decided'].get('person'), n['decided'].get('person'))} · {stamp(str(n['decided'].get('date')))}" + (f" · {n['decided']['rule']}" if n["decided"].get("rule") else "")) if n["decided"] else "")
        left = f.stack(f.card("Skilled need review", body, f.pill(*tag)), f.card("What the record still needs" if not (did and back) else "What the last note says", f.stack(f.detail("Skilled action", " ".join(did) or "No assessment, treatment or teaching is described in the last note."), f.detail("Patient response", " ".join(back) or "No response is recorded. A missing entry can't establish whether it happened.")) if note or not v else f.stack(f.note("The note isn't in yet", "FAITH has the visit and not the words.", "warn")), "", f.button("Inspect visit excerpts", tone="ghost", ico="file", open="excerpts")))
        asked = [m for m in x.sent if (m.get("about") or {}).get("kind") == "Skilled need"]; last = asked[-1] if asked else None; right = []
        if fits and g.me["role"] in REVIEWS and k.may_write("skilled-need-on-a-patient"):
            right.append(f.card("Your review", f.form(f"/patients/{x.pid}/skilled-need", el("p", "Medicare publishes no closed list, so a person decides. These are the questions its own rule asks.", cls="muted small"), *[f.say("ask_" + a, q, rows=2, need=True) for a, q in MEDICARE_ASKS], *(el("label", el("input", type="radio", name="answer", value=a, required=True), el("span", t), cls="tick") for a, t in (("True", "Yes, this takes a nurse or a therapist"), ("Ended", "No, it doesn't take one"))), save="Save the review", need=n["need_id"]), f.pill("Waiting for you", "violet")))
        elif not fits and n["stands"] != "Ended" and may_settle(n):
            right.append(f.card("Is it still true?", f.form(f"/patients/{x.pid}/skilled-need", *(el("label", el("input", type="radio", name="answer", value=a, required=True), el("span", t), cls="tick") for a, t in (("True", f"Yes. It still takes a {lower(n['discipline'])}"), ("Ended", "No. This need has ended"))), f.say("why", f"What still takes a {lower(n['discipline'])}, or what ended", rows=3, need=True, hint="What you found, in your own words. Medicare doesn't end care because someone isn't improving."), save="Save", need=n["need_id"]), f.pill("Confirmed" if n["decided"] and n["stands"] == "True" else "Open", "mint" if n["decided"] and n["stands"] == "True" else "warn")))
        if k.may_write("message") and mate and mate["id"] != g.me["person_id"]:
            q = f"What did you find at the {stamp(n['last_date'])} visit, what did you do or teach, and how did {first} respond?"
            right.append(f.card(f"Ask the visit {TITLE.get(v['role'], 'clinician')}", f.stack(f.detail(f"{mate['name']}, {mate['role']}", f"Visit {stamp(n['last_date'])}"), ask_form(x.pid, [mate], "Skilled need", v["visit_id"], q, "Send the question", hint="This asks what happened. It doesn't add care to the note.")), f.pill("Taken" if last and last.get("acknowledged_at") else "Sent" if last else "Not sent", "mint" if last else "muted")))
        right.append(f.note("The claim waits and care goes on" if fits else "Decision remains open" if n["stands"] != "Ended" else "This need has ended", "No visit is canceled while a reviewer looks. Nobody has said this isn't covered." if fits else "Only a clinician can say whether the record supports a skilled need. FAITH has made no decision about coverage or payment." if n["stands"] != "Ended" else "Other needs stand on their own. Ending this one cancels nothing by itself.", "warn"))
        if fits or n["kind"] == "fits_nothing": right.append(f.card("Approved before", f.stack(*[f.detail(f"{(p['findings'] or [{}])[0].get('words') or 'Approved'}", f"{(p['decided_by'] or {}).get('name', '')} · {stamp(str((p['decided_by'] or {}).get('date')))} · {(p['decided_by'] or {}).get('rule', RULE)}") for p in past]) if past else el("p", "No reviewer has approved anything like this here yet.", cls="muted small")))
        excerpts = f.dialog("excerpts", "Visit excerpts", f.stack(*[f.detail(f"{stamp(y['date'])} · {x.names.get(y['staff_id'], 'Someone')}, {y['role']}", el("span", notes[y["visit_id"]]["text"], cls="doc")) for y in reversed(x.visits) if y["visit_id"] in notes and y["discipline"] in n["by"]][:4] or [el("p", "No signed note from this discipline is in yet.", cls="muted")]))
        return page("CN02", x, x.heading("CN02", act), f.split(left, f.stack(*right)), dialogs=[excerpts])

    TITLE = {"RN": "nurse", "LPN": "nurse", "PT": "therapist", "PTA": "therapist", "OT": "therapist", "COTA": "therapist", "ST": "therapist"}
    def may_settle(n):
        """A nurse settles nursing and a therapist their own therapy. A manager may settle either."""
        r = g.me["role"]; return k.may_write("skilled-need-on-a-patient") and (r in REVIEWS or ("SN" if r == "RN" else r) in n["by"])

    @k.change("/patients/<pid>/skilled-need", writes="skilled-need-on-a-patient")
    def settle_need(pid):
        """A person says whether a need is still true. FAITH keeps the reason, the rule and the day, and changes no visit and no order."""
        k.fresh(); t = request.form; me = g.me
        with k.seen() as c:
            n = next((r["body"] for r in store.worked(c, "need-standing", pid) if r["body"]["need_id"] == t.get("need")), None)
            if not n: return k.refuse("A skilled need", pid, 404)
            fits = n["stands"] == "Fits nothing"; answer = t.get("answer"); now = k.now(c)
            if me["role"] not in REVIEWS if fits else not may_settle(n): return k.refuse("Decide on a skilled need", pid)
            if answer not in ("True", "Ended"): return k.back("Pick one of the two first.", again=True)
            if fits:
                said = [(q, t.get("ask_" + a, "").strip()) for a, q in MEDICARE_ASKS]
                if not all(w for _, w in said): return k.back("Answer all four questions first. They're the ones Medicare's rule asks.", again=True)
                found = [dict(source="reviewer", key=me["person_id"], date=now.date().isoformat(), words=w, asked=q) for q, w in said]
            else:
                w = t.get("why", "").strip()
                if not w: return k.back("Say what you found first.", again=True)
                if answer == "Ended" and NOT_A_REASON.search(w): return k.back("Medicare doesn't end care because someone isn't improving. Say what no longer takes a license, or keep the need open.", again=True)
                found = [dict(source="clinician", key=me["person_id"], date=now.date().isoformat(), words=w)]
            store.put(c, "skilled-need-on-a-patient", n["need_id"], dict(need_id=n["need_id"], patient=pid, kind=n["kind"], discipline=n["discipline"], state=answer, findings=found, ends_when=n["ends_when"], decided_by=dict(person=me["person_id"], name=f"{me['name']}, {me['role']}", role=me["role"], date=now.isoformat(timespec="minutes"), rule=RULE if fits else None)), pid, why=f"{'Still true' if answer == 'True' else 'Ended'}: {n['kind'].replace('_', ' ')}")
            k.note(c, "changed", "Decided on a skilled need", pid, need=n["need_id"], was=n["stands"], now=answer)
        return k.back("Kept, with the rule and today's date. The claim can go on." if fits and answer == "True" else "Saved. Every visit and order is where it was.")

    # ---- CN03, function against the plan, and against what Medicare's formula expects

    def scoring(x):
        """HH-633: whoever is about to score function at a visit sees no earlier score and no expected one until theirs are in."""
        if not x.mine or x.mine["visit_type"] not in field.SCORED: return False
        with k.seen() as c: return not [r for r in store.find(c, "function-comparison", x.pid) if r["body"].get("visit") == x.mine["visit_id"]]

    def bars(pairs, top, unit):
        w = lambda n: f"width:{max(2, min(100, n / top * 100)):.0f}%"
        return f.wrap("cnBars", *[f.wrap("cnDate", el("span", d_), el("div", *[f.wrap("cnBar " + tone, el("i", style=w(n)), el("b", f"{round(n, 1):g}")) for n, tone in l])) for d_, l in pairs])

    @k.screen("CN03", needs=["function"], path="/patients/<patientId>/function", find=anyone)
    def function_page(patientId):
        x = look(patientId, "Function against the plan")
        if not x.head: return k.refuse("Function against the plan", patientId, 404)
        fn, goal = x.now_fn, x.goal; hide = scoring(x); m = request.args.get("measure", "distance"); act = f.button("Open dictation", u, "primary", "arrow") if x.mine and (u := k.url("ADP1", id=x.mine["visit_id"])) else f.button("Needs list", k.url("CN01", patientId=x.pid), "primary", "arrow")
        walks = [(b["date"], float(b["values"]["walked"]), b["who"]) for b in x.readings if b["values"].get("walked") and (not goal or b["date"] >= goal["started"])]; with_goal = goal and next((int(z[1]) for w in goal["words"] if (z := re.search(r"walk (\d+) feet", w, re.I))), None)
        e = fn and fn["expected"]; foot = j(el("span", f"{goal['started'] and stamp(goal['started'])} to {stamp(goal['ended']) if goal['ended'] else 'now'}" if goal else "", cls="small muted"), f.button("View source", tone="ghost", ico="file", open="source")); dialogs = []
        chips = f.wrap("cnFilter", (el("a", t, href=f"?measure={a}", aria_current="true" if a == m else None) for a, t in (("distance", "Distance"), ("score", "Function score"), ("help", "Assistance"))))
        if m == "help": inner = helping(x)
        elif m == "score": inner = scored(x, fn, hide)
        elif not walks: inner = f.note("No distance is recorded", "Nobody has written how far they walked since care started. That isn't the same as no progress.", "warn")
        else:
            d0, last, by = walks[-1]; top = max([with_goal or 0] + [w for _, w, _ in walks]); gap = with_goal and with_goal - last
            inner = f.stack(f.between(el("b", f"{last:g} ft", cls="cnRead"), el("b", f"Plan · {with_goal} ft" if with_goal else "The plan names no distance", cls="muted")), f.wrap("actions small", el("span", "● Observed", cls="mint"), el("span", "◇ The plan's goal", cls="cyan") if with_goal else ""), bars([(stamp(a), [(n, "mint")] + ([(with_goal, "cyan")] if with_goal else [])) for a, n, _ in walks[-4:]], top, "ft"),
                f.note(f"{gap:g} ft below the plan's goal" if gap and gap > 0 else "At the plan's goal" if with_goal else "No goal to compare with", f"{by} recorded {last:g} ft on {stamp(d0)}" + (f", up from {walks[0][1]:g} ft on {stamp(walks[0][0])}" if len(walks) > 1 and last > walks[0][1] else "") + ". The plan gives no target for each week, so this isn't ahead or behind.", "mint" if with_goal and gap <= 0 else "warn"))
        left = f.card("Function against plan", f.stack(chips, inner), f.pill("Plan of care") if goal and goal["set_at"] else "", foot)
        notes = [f.detail(f"Observed · {by_}", t) for by_, t in evidence(x)] or [el("p", "Nothing about moving or self-care is in the last note.", cls="muted")]
        right = [f.card("The latest evidence", f.stack(*notes, f.note("Compare like tasks", "A walk in the hall and a goal outdoors are different tasks. Keep both in view.", "cyan"))), goal_card(x, goal, fn, hide), review(x)]
        dialogs += [x_source(x, walks, with_goal), goal_dialog(x, goal), answers_dialog(x, fn) if fn and fn["start"] and not hide else "", d_review(x)]
        return page("CN03", x, x.heading("CN03", act), f.split(left, f.stack(*right)), dialogs=[z for z in dialogs if z])

    def scored(x, fn, hide):
        """The ten scores at the start and now, with their total, and Medicare's expected score at discharge beside them (DSG-10)."""
        if hide: return f.note("Score first", "You're on a visit that takes a new score. The earlier scores and the expected one show after yours are in.", "violet")
        if not fn or not fn["start"]: return f.note("No score to compare", "Nobody has scored all ten items at the start of care.", "warn")
        s, now_, e = fn["start"], fn["end"] or fn["latest"], fn["expected"]; again = now_ and now_["assessment"] != s["assessment"]; val = lambda t, i: f"{t['items'][i]} · {SCORE[t['items'][i]]}" if isinstance(t["items"].get(i), int) else field.NOT_TRIED.get(str(t["items"].get(i)), "Not scored")
        head = el("tr", el("th", "Item"), el("th", f"Start · {stamp(s['date'])}"), el("th", f"{'Discharge' if fn['end'] else 'Latest'} · {stamp(now_['date'])}") if again else ""); body = [el("tr", el("td", ITEM[i]), el("td", val(s, i)), el("td", val(now_, i)) if again else "") for i in ITEM if i in s["items"]]
        t = now_["total"] if again else s["total"]; exp = e["score"]; diff = None if exp is None or t is None or not fn["end"] else t - exp
        say = (f.note(f"Medicare's formula expects {round(exp, 1):g} at discharge", f"Worked out from {stamp(s['date'])}'s scores and the answers in the record. {e['version']}.", "cyan") if e["source"] == "formula" else
               f.note(f"The chart gives {round(exp, 1):g} as the expected score", f"FAITH can't check it. Medicare's formula also needs {many(len(e['missing']), 'answer')} the record doesn't have, so this is the chart's own number and not FAITH's.", "warn") if exp is not None else f.note("FAITH can't work out the expected score", f"Medicare's formula needs {many(len(e['missing']), 'answer')} the record doesn't have. FAITH won't guess them.", "violet"))
        end = f.note(f"{'Met' if diff >= 0 else 'Below'}: {t} against {round(exp, 1):g} expected", "What was scored at discharge, beside what the formula expected. It says nothing about why.", "mint" if diff >= 0 else "warn") if diff is not None else ""
        return f.stack(f.between(el("b", f"{t if t is not None else 'No total'}", cls="cnRead"), el("b", f"Expected at discharge · {round(exp, 1):g}" if exp is not None else "Expected · can't tell", cls="muted")), f.wrap("actions small", el("span", "● Scored by a clinician", cls="mint"), el("span", "◇ Expected at discharge", cls="cyan") if exp is not None else ""),
            bars([(stamp(z["date"]), [(z["total"], "mint")] + ([(exp, "cyan")] if exp is not None else [])) for z in ([s, now_] if again else [s]) if z["total"] is not None], 60, ""), end, say, f.button("See how it adds up" if e["source"] == "formula" else "See what's missing", open="answers", ico="clipboard"), f.wrap("tableHold", el("table", el("thead", head), el("tbody", body, el("tr", el("th", "Total, of 60"), el("th", s["total"] if s["total"] is not None else "Not whole"), el("th", now_["total"] if now_["total"] is not None else "Not whole") if again else "")), cls="fnTable")))

    def helping(x):
        """How much help the last notes say was needed, one line for each task, with who said so. Nothing is scored from it."""
        rows = {}
        for b in evidence_help(x): rows.setdefault(b["item"], []).append(b)
        if not rows: return f.note("No comparison available", "No note since the start names how much help was needed. Having a walker doesn't say how much a person helped.", "warn")
        return f.stack(*[f.row(f.detail(ITEM[i], " · ".join(f"“{b['words']}” {b['who']}, {stamp(b['date'])}" for b in l[-2:])), f.pill("Two accounts" if len({b["how"] for b in l[-2:]}) > 1 else l[-1]["how"], "warn" if len({b["how"] for b in l[-2:]}) > 1 else "cyan")) for i, l in rows.items()], f.note("These are words and not scores", "Only a clinician can turn what they saw into a score.", "warn"))

    def noted(x):
        with k.seen() as c: docs = {r["body"]["visit_id"]: r["body"] for r in store.find(c, "documents", x.pid) if r["body"].get("visit_id") and (r["body"].get("kind") or "").startswith("Visit note")} if k.may("documents") else {}
        return [(v, docs[v["visit_id"]]) for v in x.visits if v["visit_id"] in docs]
    def sents(t): return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n", re.sub(r"(?m)^[A-Z][A-Za-z ]+: ", "", t or "")) if s.strip()]
    def evidence_help(x):
        from ..engine.visits import helped
        out = []
        for v, n in noted(x):
            if x.goal and v["date"] < x.goal["started"]: continue
            for s in sents(n["text"]):
                for i, how, lo, hi in helped(s): out.append(dict(item=i, how=how[:1].upper() + how[1:], words=s, who=x.names.get(v["staff_id"], "Someone"), date=v["date"]))
        return out
    def evidence(x):
        """What the last nurse or therapist wrote about moving, in their words."""
        for v, n in reversed(noted(x)):
            l = [s for s in sents(n["text"]) if re.search(r"walk|step|stair|stood|chair|bed\b|toilet|bath|dress|transfer|balance", s, re.I)]
            if l and v["discipline"] != "AIDE": return [(f"{x.names.get(v['staff_id'], 'Someone')}, {v['role']} · {stamp(v['date'])}", " ".join(l[:3]))]
        return []

    def goal_card(x, goal, fn, hide):
        """What counts as success, set at the start and locked (HH-667)."""
        if not goal: return f.card("What success is", f.note("Care hasn't started", "The goal is set at the first visit.", "cyan"))
        res = goal["result"]; now_ = f.stack(f.detail(goal["goal"] or "No goal is set yet", goal_words(goal) if goal["words"] else "The plan of care gives no goals."), f.row("Set by", el("strong", f"{x.names.get(goal['set_by'], goal['set_by'] or 'Nobody yet')} · {stamp(goal['set_at'])}")) if goal["set_at"] else "",
            f.stack(f.note("Met" if res.get("met") else "Not met" if res.get("met") is False else "No single answer", res["says"] + ".", "mint" if res.get("met") else "warn"), *[f.row(p["name"], el("span", p["says"], cls="small")) for p in res["parts"]]) if res else f.row("Result", el("b", f"On {stamp(goal['result_day'])}")) if goal["result_day"] else f.wrap("small muted", "The result shows 31 days after discharge, once the hospital stays are known."),
            f.detail(f"Changed {many(len(goal['kept']) - 1, 'time')}", el("span", "Every earlier goal is kept.")) if len(goal["kept"]) > 1 else "")
        may = g.me["role"] in SETS and k.may_write("episode-goal") and not goal["ended"]
        return f.card("What success is", now_, f.pill("Locked" if goal["locked"] else "Not set", "mint" if goal["locked"] else "warn"), j(f.button("Change the goal", open="goal", ico="edit") if may else "", f.button("Every goal", open="goals", tone="ghost", ico="clock") if goal["kept"] else ""))

    def goal_dialog(x, goal):
        if not goal: return ""
        kept = f.dialog("goals", "Every goal for this care", f.stack(*[f.detail(f"{h['goal']} · {stamp(h['at'])}", f"{' · '.join(h['words'])}. {x.names.get(h['by'], h['by'])}. {sentence(h['why'] or '')}") for h in reversed(goal["kept"])] or [el("p", "None is set.")]))
        change = f.dialog("goal", "Change the goal", f.form(f"/patients/{x.pid}/goal", f.note("This one is locked", f"It was set {stamp(goal['set_at'])}. A change keeps the old one and your reason beside it." if goal["set_at"] else "Nobody has set one.", "warn"), *(el("label", el("input", type="radio", name="goal", value=t, required=True, checked=t == goal["goal"]), f.detail(t, u), cls="tick") for t, u in ((REACH, "Most patients"), (HOLD, "Care that keeps someone from losing ground"), (COMFORT, "Hospice, or a patient who chose comfort first"))), f.say("words", "In plain words, one to a line", rows=3, value="\n".join(goal["words"]), need=True), f.say("why", "Why it's changing", rows=2, need=True), save="Change it and keep the old one"))
        return j(kept, change)

    @k.change("/patients/<pid>/goal", writes="episode-goal", only=SETS)
    def set_goal(pid):
        k.fresh(); t = request.form
        with k.seen() as c:
            rows = sorted(store.worked(c, "episode-goal", pid), key=lambda r: r["body"]["episode"])
            if not rows: return k.refuse("The goal", pid, 404)
            key, b = rows[-1]["key"], rows[-1]["body"]; ws = [w.strip()[:200] for w in t.get("words", "").splitlines() if w.strip()][:6]; why = t.get("why", "").strip()[:500]
            if b["ended"]: return k.back("This care has ended, so its goal can't change any more.")
            if t.get("goal") not in GOALS or not ws: return k.back("Pick one and say it in plain words.", again=True)
            if not why: return k.back("A locked goal needs a reason to change.", again=True)
            if t["goal"] == b["goal"] and ws == b["words"]: return k.back("Nothing changed.", again=True)
            try:
                with c.transaction(): store.put(c, "episode-goal", key, dict(patient=pid, goal=t["goal"], words=ws, by=g.me["person_id"], at=k.now(c).isoformat(timespec="minutes"), why=why), pid, why="Changed the goal")
            except psycopg.errors.InsufficientPrivilege: return k.refuse("Change the goal for a patient who isn't yours", pid)
            k.note(c, "changed", "The goal", pid, was=b["goal"], now=t["goal"], why=why)
        return k.back("Changed. The old goal and your reason are both kept.")

    def answers_dialog(x, fn):
        """Every number behind the expected score, or every answer it still needs, with a way to give them."""
        e = fn["expected"]
        if e["source"] == "formula": body = f.stack(el("p", "The expected discharge score is the sum of the items below. The numbers are Medicare's, and a calculator gets the same answer."), f.wrap("tableHold", el("table", el("thead", el("tr", el("th", "What"), el("th", "Medicare's number"), el("th", "Times"), el("th", "Adds"))), el("tbody", [el("tr", el("td", t["name"]), el("td", t["number"]), el("td", t["times"]), el("td", t["adds"])) for t in e["terms"]], el("tr", el("th", "Expected"), el("th"), el("th"), el("th", f"{e['score']:g}"))), cls="fnTable")), el("p", e["version"], cls="muted small"))
        else: body = f.stack(f.note(f"{many(len(e['missing']), 'answer')} missing", "Medicare's formula uses each of these. FAITH leaves the score out until a clinician gives them.", "violet"), el("ul", (el("li", t) for t in e["missing"]), cls="plainlist"))
        return j(f.dialog("answers", "How the expected score adds up" if e["source"] == "formula" else "What the formula still needs", body, f.wrap("actions", f.button("Give the answers", open="give-answers", tone="primary", ico="edit")) if g.me["role"] in SETS and k.may_write("function-answers") and not fn["ended"] else ""), give_answers(x, fn) if g.me["role"] in SETS and k.may_write("function-answers") and not fn["ended"] else "")

    def give_answers(x, fn):
        with k.seen() as c: had = (store.get(c, "function-answers", f"{x.pid}-E{fn['episode']}") or {}).get("answers") or {}
        ask = []
        for q, (t, opts, item) in expected.ASK.items():
            if q in expected.SEVERAL: ask.append(el("fieldset", el("legend", f"{t} ({item})"), *(el("label", el("input", type="checkbox", name=q, value=v, checked=v in (had.get(q) or ())), el("span", u), cls="tick") for v, u in opts), el("label", el("input", type="checkbox", name=q, value="", checked=had.get(q) == []), el("span", "None of these"), cls="tick"), cls="asks"))
            else: ask.append(f.say(q, f"{t} ({item})", options=[("", "Not answered yet")] + list(opts), value=had.get(q) or ""))
        groups = [(n.split(":", 1)[1], r["medicares_name"]) for n, r in expected.numbers().items() if n.startswith("condition:")]
        ask.append(el("fieldset", el("legend", expected.CONDITIONS), f.wrap("scrolls", *(el("label", el("input", type="checkbox", name="conditions", value=v, checked=v in (had.get("conditions") or ())), el("span", t), cls="tick") for v, t in groups)), el("label", el("input", type="checkbox", name="conditions", value="", checked=had.get("conditions") == []), el("span", "None of these"), cls="tick"), cls="asks"))
        return f.dialog("give-answers", "Answers for the expected score", f.form(f"/patients/{x.pid}/function-answers", el("p", "Answer as of the start of care. Leave one alone if you don't know, and the score stays blank.", cls="muted"), *ask, save="Save the answers"))

    @k.change("/patients/<pid>/function-answers", writes="function-answers", only=SETS)
    def save_answers(pid):
        k.fresh(); t = request.form; got = {}
        for q, (_, opts, _) in expected.ASK.items():
            ok = {v for v, _ in opts}
            if q in expected.SEVERAL: l = t.getlist(q); got.update({q: [v for v in l if v in ok]} if any(v in ok for v in l) else {q: []} if "" in l else {})
            elif t.get(q) in ok: got[q] = t[q]
        groups = {n.split(":", 1)[1] for n in expected.numbers() if n.startswith("condition:")}; l = t.getlist("conditions"); got.update(dict(conditions=[v for v in l if v in groups]) if any(v in groups for v in l) else dict(conditions=[]) if "" in l else {})
        with k.seen() as c:
            fn = [r["body"] for r in store.worked(c, "function", pid)]
            if not fn: return k.refuse("The function answers", pid, 404)
            ep = max(b["episode"] for b in fn); key = f"{pid}-E{ep}"
            if not got: return k.back("No answer was picked.", again=True)
            was = (store.get(c, "function-answers", key) or {}).get("answers") or {}
            try:
                with c.transaction(): store.put(c, "function-answers", key, dict(patient=pid, episode=ep, answers={**was, **got}, by=g.me["person_id"], at=k.now(c).isoformat(timespec="minutes")), pid, why="Answers for the expected score")
            except psycopg.errors.InsufficientPrivilege: return k.refuse("Answer for a patient who isn't yours", pid)
            k.note(c, "changed", "Answers for the expected score", pid, answers=len(got))
        return k.back("Saved. FAITH worked the expected score out again.", to=f"/patients/{pid}/function?measure=score")

    def therapist(x): return next((m for m in x.mates if m["role"] in ("PT", "OT", "ST") and m["id"]), None) or x.lead
    def review(x):
        c = next((b for b in x.clocks if b["limit"] == "therapy-reassessment" and b["state"] in ("overdue", "due soon", "open", "can't tell")), None); t = therapist(x); asked = [m for m in x.sent if (m.get("about") or {}).get("kind") == "Function review"]
        return f.card("Next review", f.detail(f"{t['name']}, {t['role']}" + (f" · By {stamp(c['due'])}" if c and c["due"] else "") if t else "Nobody is on this care yet", c["why"] if c else "Confirm the route, the distance and the help before proposing a change to the plan."), f.pill("Asked" if asked else "Open", "mint" if asked else "warn"), f.button("Prepare review", open="review", ico="clipboard") if t and t["id"] != g.me["person_id"] and k.may_write("message") else "")
    def d_review(x):
        t = therapist(x); m = t and next((m for m in x.mates if m["id"] == t["id"]), None)
        return f.dialog("review", "Review with therapy", ask_form(x.pid, [m], "Function review", "", "On the last walk, what was the route, how far was it, what device was used and how much did a person help?", "Send the question")) if m and m["id"] != g.me["person_id"] and k.may_write("message") else ""
    def x_source(x, walks, goal):
        fn = x.now_fn; return f.dialog("source", "Where these come from", f.stack(*[f.detail(f"{stamp(a)} · {n:g} ft", f"Recorded by {by}") for a, n, by in walks], f.detail("The plan's goal", f"{goal} feet, from the plan of care" if goal else "The plan of care names no distance."), f.detail("The ten scores", f"{x.names.get(fn['start']['by'], 'A clinician')} · {stamp(fn['start']['date'])}" if fn and fn["start"] else "None yet."), f.detail("The expected score", f"{expected.VERSION}. FAITH does the arithmetic and AI has no part in it.")))
