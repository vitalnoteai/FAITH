"""The patient list, one patient's chart, and everything that ever happened to them. OP09, CL01 and CL03."""
import re
from datetime import datetime, timedelta
from urllib.parse import urlencode
import psycopg
from flask import request, abort, g, redirect
from .. import access, drafts, engine, people, store, words, navigation
from ..kernel import OFFICE_LEAD
from ..ui import desk as d, care as v
from ..ui.html import j, el
from .visit_yes import span, stands_at

TEAM = {"SN": "RN", "PT": "PT", "OT": "OT", "ST": "ST", "AIDE": "Aide", "MSW": "MSW"}
CLOCK = {"overdue": ("red", "Late"), "can't tell": ("violet", "Your call"), "due soon": ("warn", "Due soon"), "open": ("cyan", "Open"), "done late": ("warn", "Done late"), "done on time": ("mint", "On time"), "closed": ("mute", "Closed")}
WORRY = ("overdue", "can't tell", "due soon")
def presses(b): return not b.get("asks") and (b["state"] in WORRY or b.get("confirm"))          # what needs someone on this patient. A question for the whole agency isn't one

def outstanding(c, patients):
    """The open dates and agency questions for a handoff or roster.

    Project only the fields these pages use. Reading all the completed dates
    with their full history used to transfer tens of megabytes per handoff.
    Keep the original record order to resolve ties between equal due dates.
    """
    if not patients:
        return ()
    return c.execute("""
        select record_key clock_id, patient_id pid, body->>'asks' asks, body->>'name' name,
               coalesce(body->>'due', '') due, body->>'state' state,
               body->>'owner' owner, body->'who' who, body->>'why' why,
               body->>'if_late' as after
          from worked_out
         where source = 'clock' and patient_id = any(%s)
           and (body->>'state' = any(%s) or body->>'asks' is not null)
         order by record_key
    """, (list(patients), list(WORRY)))

def when(t):
    """A date or a time, the way a person says it."""
    t = datetime.fromisoformat(t) if isinstance(t, str) else t
    return f"{t:%b %-d}" + ("" if (t.hour, t.minute) in ((0, 0), (23, 59)) else f", {t:%-I:%M %p}")

DECIDES = {"RN", "PT", "OT", "ST", "Patient care manager", "Director of nursing"}          # who may settle a close call (HH-656). The database checks that the patient is theirs
def call_id(b): return "call-" + re.sub(r"\W+", "-", f"{b['limit']}-{b['opened_at']}-{b['name']}").lower()
def decide(b, tone=""):
    """The button that opens a close call, for someone who may settle it."""
    return d.btn("Decide" if b.get("confirm") else "Change the answer", tone=tone, open=call_id(b)) if b.get("settles") and g.me["role"] in DECIDES else ""
def call_sheet(pid, b, back=None):
    """The choices, with the one the rule points to already marked. When FAITH can't tell, none is."""
    options = [el("label", el("input", type="radio", name="choice", value=c, required=True, checked=c == b.get("pick")), d.sub(c, "What the rule points to" if b.get("confirm") and c == b.get("pick") else "What was decided" if c == b.get("pick") else ""), cls="choice") for c in b["choices"]]
    return d.dialog(call_id(b), b["name"], d.form(f"/patients/{pid}/close-call", d.txt(b["why"], ""), d.note("FAITH can't tell which one", "The record doesn't settle it, so nothing is marked.", "violet") if not b.get("pick") else "", *options, d.say("why", "Why", rows=2, hint="Only if there's something the record doesn't say"), save="That's the one", call="|".join(b["settles"]), name=b["name"], back=back))

def clock_line(b):
    tone, tag = CLOCK.get(b["state"], ("cyan", b["state"].capitalize()))
    if b.get("choices"): return d.row(d.sub(b["name"], b["why"]), d.flex(d.tag("Your call" if b.get("confirm") else "Decided" if b.get("pick") else tag, "violet" if b.get("confirm") else "mint" if b.get("pick") else tone), decide(b)))
    return d.row(d.sub(b["name"], (f"Was due {when(b['due'])}. {b['late_by']} late" if b["state"] == "overdue" and b.get("late_by") else f"Due {when(b['due'])}") if b.get("due") else b.get("why", "")), d.tag(tag, tone))

class Chart:
    """One patient's records, read once for a page. None of it is there unless this person may see it."""
    def __init__(self, k, c, pid):
        self.pid, self.rows = pid, people.record_rows(c, pid); head = next((r["body"] for r in self.rows if r["source"] == "patients"), None)
        if not head: self.head = None; return
        role = g.me["role"]; self.head = access.strip(role, head); self.now = k.now(c); self.names = k.names(c); self.status = people.status(c, pid)
        for r in self.rows: r["body"] = access.strip(role, r["body"])
        self.by = {}
        for r in self.rows:
            if r["source"] not in ("patients", "chart-activity"): self.by.setdefault(r["source"], []).append(r)
        if "visits" in self.by: self.by["visits"].sort(key=lambda r: r["body"].get("date", ""), reverse=True)
        self.order = [s for s in words.CARE if s in self.by] + sorted(s for s in self.by if s not in words.CARE and s in words.SOURCE)
        self.name = f"{head['first']} {head['last']}"; self.visits = [r["body"] for r in self.by.get("visits", [])]
        first = min((x["date"] for x in self.visits if x["visit_type"] == "SOC" and x["status"] == "done"), default=None)
        self.day = (self.now.date() - datetime.fromisoformat(first).date()).days + 1 if first and self.status in ("On service", "In the hospital") else None
        self.nurse = next((x for x in self.visits if x["discipline"] == "SN" and x["role"] == "RN"), None) or next((x for x in self.visits if x["discipline"] != "AIDE"), None)
        self.unsigned = [r for r in self.by.get("orders", []) if not r["body"].get("signed")]
        self.plan = next((r["body"] for r in self.by.get("orders", []) if r["body"].get("diagnoses")), None)
    def goals(self):
        t = self.plan["text"].split("Goals:")[1].strip().rstrip(".") if self.plan and "Goals:" in self.plan["text"] else ""
        return [x.strip()[:1].upper() + x.strip()[1:] for x in t.split(";") if x.strip()]
    def strip(self, *more):
        """Who this is, across the top of every chart page."""
        who = f"{self.names.get(self.nurse['staff_id'], '')}, {self.nurse['role']}   ·   {self.head['branch']} branch" if self.nurse else f"{self.head['branch']} branch"
        return v.strip(self.name, f"{self.pid}  ·  Day {self.day}" if self.day else self.pid, who, d.tag(self.status, people.TONE.get(self.status, "violet")), *more)
    def records(self):
        """The sheet with everything in the chart, by kind."""
        n = lambda s: f"{len(self.by[s])}"
        return d.dialog("records", f"{self.name}'s chart", d.stack(*[el("a", d.icon(words.source(s)[1], 22), words.source(s)[0], el("span", n(s), cls="muted", style="margin-left:auto"), cls="sheetButton", href=f"/patients/{self.pid}?tab=records&show={s}") for s in self.order]))

def chart_page(k, pid, read=True):
    """Opens the chart, or says it isn't there. Returns (Chart, None) or (None, the refusal)."""
    k.fresh()
    with k.seen() as c:
        x = Chart(k, c, pid)
        if x.head and read: k.note(c, "read", "Patient record", pid, records=len(x.rows), part=request.args.get("tab") or g.sid)
    return (x, None) if x.head else (None, k.refuse("Patient record", pid, 404))

def routes(app, k):
    # OP09
    @k.screen("OP09", needs=["patients"], path="/patients", soft=True)
    def roster():
        if k.touch(): return redirect("/field#PATIENTS")
        a = request.args; q = a.get("q", "").strip()[:80]; mine, active, then = a.get("team") == "mine", a.get("active") == "yes", a.get("for", "")
        with k.current() as (c, now):
            every = people.roster(c); needle = " ".join(q.lower().replace(",", " ").split()); today = now.date().isoformat()
            show = a.get("show", "")
            clocks = {}
            for r in outstanding(c, [x["id"] for x in every]):
                if presses(r): clocks.setdefault(r["pid"], []).append(r)
            ours = {r["patient_id"] for r in c.execute("select patient_id from care_team where staff_id = %s", (g.me["person_id"],))} if mine else ()
            found = [r for r in every if all(w in f"{r['first']} {r['last']} {r['id']} {r['born']}".lower() for w in needle.split()) and (not mine or r["id"] in ours or (not ours and r["branch"] == g.me["branch"])) and (not active or r["status"] in people.HERE)]
            if show == "overdue": found = [r for r in found if r["status"] in people.HERE and any(b["state"] == "overdue" for b in clocks.get(r["id"], []))]
            if show == "recent": found = [r for r in found if r["week"]]
            if show == "hospital": found = [r for r in found if r["status"] == "In the hospital"]
            if not q: found.sort(key=lambda r: (r["status"] not in people.HERE, ["overdue", "can't tell", "due soon", None].index(min((x["state"] for x in clocks.get(r["id"], [])), key=WORRY.index, default=None))))
            size = 12; pages = max(1, -(-len(found) // size)); p = min(max(1, int(a.get("p", "1")) if a.get("p", "1").isdigit() else 1), pages); shown = found[(p - 1) * size:p * size]
            seen = {r["patient_id"]: r["body"] for r in c.execute("""
                select patient_id, body from worked_out
                 where source = 'patient-visits' and patient_id = any(%s)
            """, ([r["id"] for r in shown],))} if shown else {}
            k.note(c, "read", "Patient list", search=q, found=len(found))
        here = lambda **new: "/patients?" + urlencode({n: y for n, y in {"show": show, "q": q, "team": "mine" if mine else "", "active": "yes" if active else "", "for": then, "p": p if p > 1 else "", "sel": a.get("sel", ""), **new}.items() if y})
        opens = (lambda pid: k.url(then, patientId=pid) or f"/patients/{pid}") if k.may_open(then) else (lambda pid: f"/patients/{pid}")
        def next_(r):
            s = seen.get(r["id"]); return "Today" if s and s["today"] else f"Seen {words.short_day(s['last'])}" if s and s["last"] else "Not seen yet" if s is not None or k.may("visits") else ""
        def state(r):
            cl = clocks.get(r["id"])
            if cl and r["status"] in people.HERE:
                worst = min(cl, key=lambda b: WORRY.index(b["state"])); tone, tag = CLOCK[worst["state"]]; return d.tag(tag, tone)
            return d.tag(r["status"], people.TONE.get(r["status"], "mute"))
        target = (navigation.TOOLS.get(then) or [k.live.made[then]["title"]])[0] if k.may_open(then) else ""
        label = target or "Open chart"
        rows = [d.R(d.sub(el("a", f"{r['first']} {r['last']}", href=opens(r["id"])), r["id"]),
                    words.nice_day(r["born"]) if r["born"] else "Unknown", r["branch"], next_(r), state(r),
                    d.btn(label, opens(r["id"])), data_href=opens(r["id"])) for r in shown]
        late = {pid for pid, cl in clocks.items() if any(b["state"] == "overdue" for b in cl)}
        live = [r for r in every if r["status"] in people.HERE]
        categories = [("All patients", "", "", len(every)), ("Active", "", "yes", len(live)),
                      ("Patients with overdue tasks", "overdue", "", sum(r["id"] in late for r in live)),
                      ("Referred in 7 days", "recent", "", sum(r["week"] for r in every)),
                      ("In hospital", "hospital", "", sum(r["status"] == "In the hospital" for r in every))]
        filters = el("nav", [el("a", name, " ", el("b", f"{n:,}"), href=here(q="", team="", active=act, show=kind, p="", sel=""),
                    aria_current="page" if (show, active, mine, bool(q)) == (kind, bool(act), False, False) else None)
                    for name, kind, act, n in categories], cls="task-filters", aria_label="Patient lists")
        look = el("form", el("input", type="search", name="q", value=q, placeholder="Name, birth date or chart ID", aria_label="Search patients"),
                  *[el("input", type="hidden", name=n, value=y) for n, y in (("team", "mine" if mine else ""), ("active", "yes" if active else ""), ("for", then), ("show", show)) if y],
                  el("button", "Search", cls="btn primary"), d.btn("Clear filters", here(q="", show="", team="", active="", p="", sel="")) if q or mine or show or active else "",
                  method="get", action="/patients", cls="roster-find")
        turn = d.wrap("between", d.txt(f"{(p - 1) * size + 1 if found else 0} to {min(p * size, len(found))} of {len(found):,}"), d.flex(
            d.btn("Previous page", here(p=p - 1, sel="")) if p > 1 else "", d.btn("Next page", here(p=p + 1, sel="")) if p < pages else ""), style="padding:10px 16px")
        heading = f"Select a patient · {target}" if target else "Patient roster"
        table = d.table(["Patient", "Date of birth", "Branch", "Visit", "Status", ""], rows, empty="No patients match. Clear the filters or try part of a name." if every else "No patients available.", stacks=True)
        panel = d.flush(f"{len(found):,} patient{'s' if len(found) != 1 else ''}" + (" on my team" if mine else ""), j(table, turn),
                        "Verify the date of birth before opening a record.")
        tools = [d.btn("All teams" if mine else "My team", here(team="" if mine else "mine", p="", sel=""))]
        if not target and (url := navigation.destination(k, "addpatient")): tools.append(d.btn("Add a practice patient", url))
        return k.desk("OP09", j(look, filters, panel), title=heading, actions=tools, tabset=False)

    # CL01, and the same address holds the timeline and each kind of record
    @k.screen("CL01", needs=["patients"], path="/patients/<patientId>")
    def patient(patientId):
        tab, show = request.args.get("tab", "overview"), request.args.get("show", ""); x, no = chart_page(k, patientId)
        if no: return no
        if k.touch(): return redirect(f"/field#CL01/{x.pid}")          # a clinician on a phone or a tablet has the chart there
        if tab == "timeline": return timeline_page(k, x)
        if tab == "records" and show in x.by: return records_page(k, x, show)
        return overview(k, x)

    @k.screen("CL03", needs=["patients", "visits"], path="/patients/<patientId>/timeline")
    def timeline(patientId):
        x, no = chart_page(k, patientId); return no or timeline_page(k, x)

    @app.post("/patients/<pid>/change")
    def change(pid):
        field, value = request.form.get("field", ""), request.form.get("value", "").strip()[:200]
        if field not in access.MAY_CHANGE.get(g.me["role"], ()): return k.refuse("Change " + (field or "a record")[:40], pid)
        if not value: abort(400)
        with k.seen() as c:
            was = store.get(c, "patients", pid)
            if not was: abort(404)
            if request.form.get("seen", drafts.mark(was.get(field))) != drafts.mark(was.get(field)) and value != was.get(field): return k.back(f"The {field} changed after you opened this page. It's {was.get(field)} now, and yours wasn't saved.", to=f"/patients/{pid}", box="value")
            store.put(c, "patients", pid, {field: value}, pid, why=f"Changed {field} on {pid}"); k.note(c, "changed", "Patient " + field, pid, was=was.get(field), now=value)
        return k.back(f"{field.capitalize()} saved. The old one is still in the timeline.", to=f"/patients/{pid}")

    @k.change("/patients/<pid>/close-call", only=DECIDES)
    def close_call(pid):
        """A clinician settles what the record doesn't. Only a choice FAITH offered counts, on a call that's really open on this patient."""
        k.fresh(); f = request.form
        with k.seen() as c:
            b = next((r["body"] for r in store.worked(c, "clock", pid) if r["body"].get("settles") and "|".join(r["body"]["settles"]) == f.get("call") and r["body"]["name"] == f.get("name")), None)
            if not b: return k.refuse("A close call that isn't open", pid, 404)
            if f.get("choice") not in b["choices"]: return k.back("Pick one of the choices first.", to=f"/patients/{pid}")
            source, key, first = b["settles"]; was = store.get(c, source, key)
            if not was: return k.refuse("A close call on a record that isn't yours", pid)
            try:
                with c.transaction(): store.put(c, source, key, {"confirmed": [*(was.get("confirmed") or []), first + f["choice"]]}, pid, why=(f.get("why", "").strip() or f"{b['name']}: {f['choice']}")[:200])
            except psycopg.errors.InsufficientPrivilege: return k.refuse("Settle a close call for a patient who isn't yours", pid)
            k.note(c, "changed", "Settled a close call", pid, was=b.get("pick") if not b.get("confirm") else None, now=f["choice"], why=f.get("why", "").strip() or None)
        there = f.get("back", ""); return k.back("Decided. Every date that hangs on it has moved.", to=there if there.startswith((f"/patients/{pid}", "/episodes/")) else f"/patients/{pid}")

def next_scheduled(visits, today):
    return min((b for b in visits if b["status"] == "scheduled" and b["date"] >= today),
               key=lambda b: (b["date"], b.get("planned_start") or b.get("start") or "99", b["visit_id"]), default=None)


def patient_summary(k, c, x):
    """Use the same records and role restrictions as the lists the user can open."""
    from .needs import PILL, lines, ranked, task_filter, task_groups, who
    pid = x.pid
    content = []
    if k.may_open("CN01") and (k.may("need-line") or k.may("work-line") or k.may("intake-line")):
        groups = task_groups(ranked(lines(k, c, pid)))
        url = f"/patients/{pid}/needs?"
        top = store.worked(c, "needs-list", pid) if k.may("need-line") else []
        partial = k.may("need-line") and (not top or not top[0]["body"]["can_tell"])
        if partial:
            content.append(d.note("Task list may be incomplete", "Check source records before assuming work is complete.", "warn"))
        if groups["open"]:
            b = groups["open"][0]
            content.append(el("a", d.tag(*PILL[b["state"]]), d.sub(b["what"], f"{who(b['from_whom'])} · {b['by_when']['words']}"),
                              el("span", "Review task", d.icon("chevron", 18), cls="care-open"),
                              href=url + urlencode(dict(line=b["line_id"])), cls="care-next"))
        elif not partial:
            content.append(d.txt("No open tasks for your role."))
        if not partial or any(groups.values()):
            content.append(task_filter(groups, lambda key: url + urlencode(dict(status=key))))
    if k.may("visits"):
        upcoming = next_scheduled(x.visits, x.now.date().isoformat())
        if upcoming:
            at = upcoming.get("planned_start") or upcoming.get("start") or upcoming["date"]
            name = x.names.get(upcoming.get("staff_id")) or "No clinician listed"
            compare = k.url("IN01", patientId=pid)
            content.append(d.between(d.sub("Next scheduled visit", f"{when(at)} · {words.visit(upcoming)[0]} · {name}"),
                                     d.btn("Compare visit coverage", compare) if compare else ""))
        elif x.status in people.HERE:
            content.append(d.txt("No upcoming visit on the schedule."))
    if k.may("episode-goal"):
        goals = [r["body"] for r in store.worked(c, "episode-goal", pid) if not r["body"].get("ended")]
        goal = max(goals, key=lambda b: b["episode"], default={})
        if said := goal.get("said"):
            content.append(d.sub("Patient priority · recorded by " + said["who"] + " on " + when(said["at"]), said["words"]))
    if k.may("approval-request") and k.may_open("APR"):
        for record in store.worked(c, "approval-request", pid):
            b = record["body"]
            content.append(d.between(d.sub("Visit authorization", f"{b['used']} of {b['approved']} approved visits used · {b['payer']}"),
                                     d.btn("Review authorization", "/operations/approvals?" + urlencode({"for": record["key"]}))))
    if not content: return ""
    evidence = k.url("IN02", patientId=pid)
    return d.panel("Current care and tasks", d.stack(*content, d.link("Review chart history", evidence) if evidence else ""),
                   f"As of {x.now:%b %-d, %-I:%M %p}")


def overview(k, x):
    k.fresh(); today = x.now.date().isoformat(); h = x.head
    with k.seen() as c:
        summary = patient_summary(k, c, x)
        deadlines = store.worked(c, "clock", x.pid); clocks = [r["body"] for r in deadlines]; needs = [r["body"] for r in store.worked(c, "skilled-need-on-a-patient", x.pid)]; bad = store.worked(c, engine.TROUBLE, x.pid)
    broken = d.note("FAITH couldn't work out part of this chart", "A record here doesn't read right, so the dates or needs below may be missing. Check them by hand, and tell whoever looks after FAITH at your agency.", "red") if bad else ""
    # Today's care: each visit today, or the last one made
    now_ = [b for b in x.visits if b["date"] == today]; past = [b for b in x.visits if b["date"] < today]
    notes = {r["record_key"]: r["body"] for r in x.by.get("documents", [])}; cards = []
    with k.seen() as c: yes = stands_at(c, [b["visit_id"] for b in now_ if b["status"] == "scheduled"])
    for b in (now_ or past[:1]):
        t, disc, tag, tone = words.visit(b); note = notes.get(b.get("note_id")); at = f"{when(b['start']).split(', ')[1]} to {when(b['end']).split(', ')[1]}" if b.get("start") and b.get("end") else (span(b.get("planned_start"), b.get("planned_end")) if b.get("planned_start") else "Time not set") if b["status"] == "scheduled" else ""
        step = 0 if b["status"] != "done" else 5 if note and note.get("signed_at") else 4 if note else 3
        cards.append(d.stack(v.bar(el("div", v.h(at or t), v.muted(f"{t}   ·   {x.names.get(b['staff_id'], '')}, {b['role']}   ·   {'Today' if b['date'] == today else words.short_day(b['date'])}")), d.tag(tag, tone)),
            d.note("Missed", b.get("missed_reason") or "No reason written yet", "warn") if b["status"] == "missed" else v.path(["On the schedule", "Arrived", "Visit finished", "Note in the chart", "Signed"], step if step else 0), d.between(d.sub(y["name"], y["means"] + "."), d.btn("Who said yes", f"/communications/visits?pick={b['visit_id']}") if k.may_open("CM01") else "") if (y := yes.get(b["visit_id"])) else ""))
    if not k.may("visits"): care = d.txt("Visits aren't part of your job here.")
    else: care = d.stack(*cards) if cards else d.txt("No visits yet.")
    # The plan: each skilled need with what last showed it, then the goals
    tones = {"Active": "cyan", "Ended": "mint"}; kinds = {r["need"]: r["name"] for r in words.NEEDS}; lead = {"SN": "Nurse", "PT": "Physical therapy", "OT": "Occupational therapy", "ST": "Speech therapy"}
    made = {r["record_key"]: r["body"]["date"] for r in x.by.get("visits", [])}
    rows = [[kinds.get(n["kind"], n["kind"]), f"Shown {words.short_day(made[n['last_shown']])}" if n.get("last_shown") in made else "Not shown yet", lead.get(n.get("discipline"), n.get("discipline") or ""), d.tag(n["state"], tones.get(n["state"], "warn"))] for n in needs]
    rows += [[goal, "Plan of care", "The team", d.tag("Goal", "violet")] for goal in x.goals()]
    signed = ("Signed " + words.short_day(x.plan["signed"]) if x.plan.get("signed") else "Needs signature") if x.plan else ""
    # In the patient's own words
    pages, invite = k.family_pages(x.pid)
    said = [r["body"] for r in x.by.get("patient-messages", []) if r["body"].get("direction") == "In" or r["body"].get("answer")]; last = said[0] if said else None
    told = (last["text"], f"By {last['way'].lower()}") if last and last["direction"] == "In" else (last["answer"], f"{last['text'].rstrip('.')}, by {last['way'].lower()}") if last else None
    voice = d.stack(*([el("div", f"“{told[0]}”", cls="strong"), v.muted(f"{told[1]}  ·  {when(last['at'])}")] if told else [d.txt("Nothing from the patient on file yet.")]),
        d.row("Phone", h["phone"]), d.row("Texting", h.get("texting") or "Not asked"), d.row("Language", (h.get("language") or "Not asked yet") + (", needs an interpreter" if h.get("needs_interpreter") else "")), d.row("Helper at home", h.get("helper") or "None listed"), pages, d.row("Lives", h.get("lives") or ""))
    worry = sorted((b for b in clocks if presses(b)), key=lambda b: (WORRY.index(b["state"]) if b["state"] in WORRY else 1, b.get("due") or ""))
    waiting = d.note(f"{len(x.unsigned)} order{'' if len(x.unsigned) == 1 else 's'} waiting on a signature", "Oldest was taken " + words.short_day(min(r["body"]["taken"] for r in x.unsigned)) + ".", "warn") if x.unsigned else ""
    attention = d.stack(*[d.stack(d.note(b["name"], b["why"], "violet" if b.get("confirm") else CLOCK[b["state"]][0]), decide(b)) for b in worry[:3]], waiting, d.txt("No flagged deadlines or unsigned orders shown.") if not worry and not waiting else "", d.btn("Review all deadlines", open="dates") if clocks else "")
    dates = d.dialog("dates", "Deadlines for " + h["first"], d.stack(*[clock_line(b) for b in sorted(clocks, key=lambda b: (b["state"] not in WORRY, b.get("due") or ""))] or [d.txt("No dates are running.")]))
    changes = [d.dialog("change-" + f, f"Change the {f}", d.form(f"/patients/{x.pid}/change", d.say("value", f"New {f}", value="", need=True, hint=f"Now: {h.get(f)}"), field=f, seen=drafts.mark(h.get(f)))) for f in sorted(access.MAY_CHANGE.get(g.me["role"], ()))]
    about = [("Born", f"{words.nice_day(h['birth_date'])}, age {h['age']}"), ("Address", (h.get("address") or "").replace(" (made up)", "")), ("Insurance", x.names.get(h["payer_id"], h["payer_id"])), ("Allergies", h.get("allergies")), ("Home hazards", h.get("home_hazards")), ("Advance directive", h.get("advance_directive")), ("Diagnoses", "; ".join(q["words"] for q in (x.plan or {}).get("diagnoses") or []))]
    who = d.dialog("about", "About " + h["first"], d.stack(d.rows((a, b) for a, b in about if b), d.flex(*[d.btn(f"Change the {c_}", open="change-" + c_) for c_ in sorted(access.MAY_CHANGE.get(g.me["role"], ()))], style="flex-wrap:wrap")))
    selected = request.args.get("task")
    focus = ""
    if selected:
        b = next((r["body"] for r in deadlines if r["key"] == selected), None)
        if not b or not presses(b):
            focus = d.note("Task no longer open", "Check the current patient tasks before making changes.")
        else:
            from .needs import door
            record = next((u for ref in (b.get("based_on") or []) if (u := door(k, x.pid, ref))), None)
            focus = d.panel("Selected task", d.stack(clock_line(b), d.txt(b["why"]), d.flex(
                d.btn("Review source record", record, "primary") if record else "",
                d.btn("Patient tasks", k.url("CN01", patientId=x.pid)) if k.may_open("CN01") else "",
                d.btn("Back to today", "/"))))
    body = j(broken, focus, summary, d.cols(1.7, 1,
        j(d.panel("Today’s care" if now_ else "Last visit", care, f"{x.now:%b %-d}" if now_ else words.short_day(past[0]["date"]) if past else ""), d.flush("Care plan", d.table(["What it's for", "Last evidence", "Responsibility", "Status"], rows, empty="No plan of care yet."), signed)),
        j(d.panel("Patient and family contacts", voice, when(last["at"]).split(",")[0] if last else ""), d.panel("Deadlines and signatures", attention))))
    going = next((r["record_key"] for r in x.by.get("referrals", []) if r["body"].get("decision") == "Accepted" and not r["body"].get("first_visit")), None)
    no_plan = not x.plan and any(b["name"] == "Write the plan of care" for b in clocks); pen = d.btn("Write the plan of care", f"/patients/{x.pid}/orders/write", "primary") if no_plan and g.me["role"] in DECIDES and k.may_write("orders") else ""
    tools = [pen, d.btn("Plan the visits", f"/patients/{x.pid}/weeks") if g.me["role"] in ("Scheduler", "Patient care manager") and k.may_open("WKS") else "", d.btn("Supplies", f"/operations/supplies?for={x.pid}") if k.may_open("SPL") and k.may_write("supplies") else "", d.btn("Admission assessment", k.url("CL14", referralId=going)) if going and k.may_open("CL14") else "", d.btn(f"About {h['first']}", open="about"), d.btn("Visits", f"/patients/{x.pid}?tab=records&show=visits", "primary") if "visits" in x.by else ""]
    pages = [d.sheet_link(label, addr, icon) for sid, label, icon in (
             ("CL03", "Timeline", "clock"), ("CL04", "Care plan", "file"), ("CL06", "Orders", "clipboard"),
             ("CL07", "Medications", "file"), ("CL15", "Recertification", "calendar"),
             ("CN01", "Patient tasks", "check"), ("CN02", "Skilled care", "heart"), ("CN03", "Progress toward goals", "activity"))
             if (addr := k.url(sid, patientId=x.pid))]
    tools_sheet = d.dialog("chart-tools", f"{x.name} · Chart tools", d.stack(*pages, *tools))
    nurse = ("Clinician · " + x.names.get(x.nurse["staff_id"]) + " · ") if x.nurse and x.names.get(x.nurse["staff_id"]) else ""
    banner = el("header", d.wrap("between", el("h1", x.name), d.tag(x.status, people.TONE.get(x.status, "violet"))),
                d.txt(f"{x.pid} · Born {words.nice_day(h['birth_date'])} · {h['branch']} branch"),
                d.txt(nurse + f"Day {x.day} of care") if x.day else "",
                d.flex(d.btn("Chart records", open="records"), d.btn("Chart tools", open="chart-tools"),
                       d.btn("Visit notes", "/my/visit-notes?" + urlencode({"patient": x.pid})) if k.may_open("ADP1") else ""),
                cls="care-heading")
    return k.desk("CL01", d.wrap("screenHTML flow", banner, body), custom=True,
                  dialogs=[tools_sheet, x.records(), dates, who, invite, *changes, *[call_sheet(x.pid, b) for b in clocks if decide(b)]])

def timeline_days(k, x, upto=None):
    """Every part of the record in the order the agency learned it: [(day, [(part, words)])], newest day first."""
    with k.seen() as c: parts = c.execute("select part_id, source, record_key, known_at, body from part where patient_id=%s order by known_at, part_id", (x.pid,)).fetchall()
    whole, seen, days, role = {}, set(), {}, g.me["role"]
    parts = [r for r in parts if not upto or r["known_at"] <= upto]
    for r in parts: whole.setdefault((r["source"], r["record_key"]), {}).update(r["body"])
    for r in parts:
        key = (r["source"], r["record_key"]); e = words.event(r["source"], key not in seen, access.strip(role, r["body"]), access.strip(role, whole[key]), x.names); seen.add(key)
        if e: days.setdefault(r["known_at"].date(), []).append((r, e))
    return [(day, v_[::-1]) for day, v_ in sorted(days.items(), reverse=True)]

def timeline_page(k, x):
    a = request.args; base = f"/patients/{x.pid}/timeline"; kind = a.get("kind", "")
    try: upto = datetime.fromisoformat(a["asof"] + ("" if "T" in a["asof"] else "T23:59")) if a.get("asof") else None
    except ValueError: upto = None
    days = [(day, [y for y in got if not kind or y[0]["source"] == kind]) for day, got in timeline_days(k, x, upto)]; days = [y for y in days if y[1]]
    flat = [y for _, got in days for y in got]; pick = next((y for y in flat if str(y[0]["part_id"]) == a.get("event")), flat[0] if flat else None)
    more = int(a.get("days", 6)) if a.get("days", "6").isdigit() else 6; link = lambda **new: base + "?" + urlencode({n: y for n, y in {"asof": a.get("asof", ""), "kind": kind, "days": more if more != 6 else "", **new}.items() if y})
    tone = lambda t: {"red": "red", "amber": "warn", "mint": "mint"}.get(t, "cyan")
    panels = [d.panel(f"{day:%A, %B %-d}", d.stack(*[el("a", v.time(f"{r['known_at']:%H:%M}", e[0], e[1], tone(e[2])), href=link(event=r["part_id"]), aria_current="true" if pick and r["part_id"] == pick[0]["part_id"] else None, cls="tline") for r, e in got]), "When the agency knew") for day, got in days[:more]]
    left = j(panels or d.panel("Nothing here", d.txt("Nothing was known by then.")), d.btn(f"Earlier days ({len(days) - more} more)", link(days=more + 12)) if len(days) > more else "")
    if pick:
        r, e = pick
        with k.seen() as c: hist = store.history(c, r["source"], r["record_key"])
        at = next(i for i, y in enumerate(hist) if y["part_id"] == r["part_id"]); before = {}
        for y in hist[:at]: before.update(y["body"])
        role = g.me["role"]; new = dict(words.facts(access.strip(role, r["body"]), x.names)); old = dict(words.facts(access.strip(role, {n: y for n, y in before.items() if n in r["body"]}), x.names)); src = words.source(r["source"])[0]
        sofar = {**before, **r["body"]}; happened = next((src_[n] for src_ in (r["body"], sofar) for n in ("start", "date", "at", "decided_at", "signed", "sent", "taken", "completed", "dated", "from", "to", "received_at", "decided_at", "opened", "asked", "ordered") if isinstance(src_.get(n), str)), None)          # a message's "to" is a person
        say = lambda m: d.stack(*[d.sub(a_, str(b_)[:240]) for a_, b_ in list(m.items())[:6]]) if m else d.txt("Nothing was there before")
        right = j(d.panel("Selected event", d.stack(el("div", d.tag(f"Part {at + 1} of {len(hist)}", "cyan")), v.h(e[0]), v.cmp(d.sub("Happened", when(happened) if happened and len(str(happened)) >= 10 else "Not written"), d.sub("Agency knew", when(r["known_at"]))), v.box(v.label("Before"), say(old)) if at else "", v.box(v.label("Now" if at else "What it says"), say(new), tone="mint"),
            d.sub(src, f"{r['record_key']}   ·   Added by {hist[at]['name'] or 'FAITH'}"), d.btn("Open the record", f"/patients/{x.pid}?tab=records&show={r['source']}#{r['record_key']}") if r["source"] in x.by else ""), f"{r['known_at']:%H:%M}"), v.muted("Looking at an earlier time leaves the record as it is."))
    else: right = ""
    versions = d.dialog("versions", "Every version of this record", d.stack(*[v.box(d.between(el("b", f"Version {i + 1}"), d.txt(f"{when(y['known_at'])}, added by {y['name'] or 'FAITH'}")), d.rows(words.facts(access.strip(g.me["role"], y["body"]), x.names)) or el("p", str(y["body"].get("text", ""))[:600]), tone="mint" if i == len(hist) - 1 else "") for i, y in enumerate(hist)])) if pick else ""
    kinds = sorted({y["source"] for y in x.rows if y["source"] in words.SOURCE and y["source"] in x.by}, key=lambda s: words.source(s)[0])
    filt = d.dialog("filter", "Show only", d.stack(d.sheet_link("Everything", link(kind="")), *[d.sheet_link(words.source(s)[0], link(kind=s), words.source(s)[1]) for s in kinds]))
    asof = d.dialog("asof", "As of a day", el("form", d.stack(d.txt("See only what the agency knew by the end of that day."), d.say("asof", "Day", "date", (upto or x.now).date().isoformat(), max=x.now.date().isoformat(), need=True), el("input", type="hidden", name="kind", value=kind) if kind else "", d.flex(el("button", "Show it", cls="btn primary"), d.btn("Back to now", base))), method="get", action=base))
    told = d.note(f"As of {upto:%A, %B %-d}", "Anything the agency learned later is left out.", "violet") if upto else ""
    return k.desk("CL03", j(x.strip(d.btn("All sources", open="records")), told, d.cols(1.6, 1, left, right)), actions=[d.btn(words.source(kind)[0] if kind else "Filter", open="filter"), d.btn("As of", open="asof"), d.btn("Compare versions", tone="primary", open="versions") if pick else ""], dialogs=[x.records(), filt, asof, versions], ctx={"patientId": x.pid})

def records_page(k, x, show):
    """Every record of one kind, each one open to what it says and where it came from."""
    name, ico = words.source(show); out = []
    for i, r in enumerate(x.by[show]):
        b = r["body"]; t, under, tag, tone = words.record(show, b, x.names); inside = []
        if b.get("text"): inside.append(el("p", b["text"], cls="doc"))
        if b.get("entries"): inside.append(el("div", *[v.time(y["at"][11:16], y["text"], {"voice": "Dictated", "tap": "Tapped", "typed": "Typed"}.get(y.get("how"), "")) for y in b["entries"]]))
        if b.get("function_scores"): inside.append(el("div", *[d.wrap("", d.row(n, f"{b['function_scores'][f]} of 6"), d.progress(b["function_scores"][f] / 6 * 100)) for f, n in words.SCORES if b["function_scores"].get(f)]))
        if b.get("diagnoses"): inside.append(d.stack(*[d.flex(d.tag(y["code"], "violet"), y["words"]) for y in b["diagnoses"]]))
        inside.append(d.rows(words.facts(b, x.names) + [("The agency knew", when(r["first_known"]))]))
        out.append(el("details", el("summary", d.icon(ico, 22), d.sub(t, under), el("span", d.tag(tag, {"amber": "warn"}.get(tone, tone)) if tag else "", d.icon("down", 20), cls="flex", style="margin-left:auto")), d.wrap("pbody", d.stack(*inside)), cls="panel rec", id=r["record_key"], open=len(x.by[show]) < 3))
    return k.desk("CL01", j(x.strip(d.btn("All sources", open="records")), d.wrap("stack", *out)), title=name, actions=[d.btn("Back to the overview", f"/patients/{x.pid}")], dialogs=[x.records()], ctx={"patientId": x.pid})
