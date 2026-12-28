"""The first page of the day. OP01 for the office and CL02 for a clinician, both ported from docs/design/faith/1.3/desktop/home.js."""
from datetime import timedelta
from urllib.parse import urlencode
from .. import navigation
from flask import g, redirect, request
from .. import access, field, lists, people, store, words
from ..engine.windows import ASKS
from ..kernel import FIELD_ROLES
from ..ui import desk as d
from ..ui.html import j, el
from .patients import WORRY, outstanding, when
from .visit_yes import span, stands_at

# home.js's own pieces
def fbtn(text, href=None, ico=None, prime=False, open=None):
    c = "fh-btn fh-prime" if prime else "fh-btn"; inside = j(text, " ", d.icon(ico, 20) if ico else "")
    return el("button", inside, cls=c, type="button", data_open=open) if open else el("a", inside, cls=c, href=href)
def pill(s, tone): return el("span", s, cls="fh-chip", style=f"--tone:var(--{tone})")
def fpanel(title, content, extra="", **a): return el("section", d.wrap("fh-sub", el("h2", title), extra), content, cls="fh-panel", **a)
def heading(title, under, *buttons): return d.wrap("fh-head", el("div", el("h1", title), el("p", under)), d.wrap("fh-actions", *buttons))
def meter(title, n, of, note, tone, href, *, outcome, action, breakdown=()):
    """The ring measures the named result. The main line explains the outstanding work."""
    lost = len(g.get("lost") or {}) if href == "/list/visits" else 0
    cant = bool(lost or href not in ("/list/visits", "/list/orders") and d.cant_say())
    if cant:
        outcome = "Incomplete records"
        note = f"{lost} missing from the schedule, so there's no share" if lost else "Some charts didn't come in, so there's no share"
        breakdown, tone, action = (), "warn", "Check available records"
    elif not of:
        tone = "muted"
    # A single outstanding item must not round to 100%. A blank period has no rate.
    if of and not cant:
        p = 100 * n / of
        dial = d.ring(p, d.rate_label(p), tone, 74)
        count = el("span", el("b", f"{n:,}"), f" of {of:,}")
    else:
        dial = el("b", "?" if cant else "—", cls="fh-empty")
        count = ""
    return el("a",
        el("span", el("span", dial, cls="fh-meter"), el("span", el("strong", title), count, cls="fh-measure"), cls="fh-dial"),
        el("span", el("b", outcome, cls="fh-outcome"),
           *[el("span", line, cls="fh-breakdown") for line in breakdown if line], el("span", note, cls="fh-period") if note else "", cls="fh-readout"),
        el("span", action, d.icon("chevron", 18), cls="fh-go"),
        cls="fh-panel fh-metric", href=href, style=f"--tone:var(--{tone})")

def visit_meter(visits):
    done = sum(r["body"]["status"] == "done" for r in visits)
    missed = sum(r["body"]["status"] == "missed" for r in visits)
    left = len(visits) - done - missed
    return meter("Visits completed today", done, len(visits), "", "warn" if missed else "cyan" if left else "mint", "/list/visits",
        outcome=f"{left:,} still to do" if left else "None left to do" if visits else "No visits scheduled",
        breakdown=(f"{missed:,} marked missed",) if visits else (), action="View today's visits")

def order_meter(o):
    unsigned = o["n"] - o["s"]
    return meter("Orders signed", o["s"], o["n"], "All orders on file", "warn" if unsigned else "mint", "/list/orders",
        outcome=f"{unsigned:,} need a signature" if unsigned > 1 else "1 needs a signature" if unsigned else "All orders signed" if o["n"] else "No orders on file",
        breakdown=(f"{o['aged']:,} unsigned for over 14 days",) if unsigned else (), action="View unsigned orders")

def first_meter(firsts):
    valid = [r["timing"] for r in firsts if not r["timing"]["time_conflict"]]
    review = len(firsts) - len(valid)
    on_time = sum(t["state"] == "done on time" for t in valid)
    late = len(valid) - on_time
    return meter("First visits on time", on_time, len(valid), "Completed visits · referrals in the last 30 days", "warn" if late or review else "mint", "/list/late",
        outcome=f"{late:,} completed late" if valid else "No verified times" if review else "No completed first visits",
        breakdown=(f"{review:,} excluded for conflicting times",) if review else (), action="Review late first visits")

def person(name, under, facts, tone, ico, lead, info, foot):
    """The panel on the right that says what one thing is about."""
    return j(d.wrap("fh-info", d.wrap("fh-person", el("span", "".join(x[0] for x in name.split()[:2])), el("div", el("h3", name), el("p", under))), el("dl", (el("div", el("dt", a), el("dd", b)) for a, b in facts if b)),
        d.wrap("fh-note", el("strong", d.icon(ico, 21), lead), el("p", info), style=f"--tone:var(--{tone})"), aria_live="polite"), d.wrap("fh-bottom", foot))
def choices(kind, items):
    """The switch over a list: All 5, or By 9 AM."""
    return d.wrap("fh-toggle", *[el("button", t, cls="fh-btn", type="button", aria_pressed="true" if i == 0 else "false", data_toggle=kind, data_show=show) for i, (t, show) in enumerate(items)], role="group", aria_label="Filter work")

ANSWER = {ASKS["calendar"]: "Both are common, and the orders don't say which. The visits match the orders if the weeks run Sunday to Saturday. The director of nursing can say, and it settles every one of these.", ASKS["oversight"]: "State law and the agency's own policy set it, and neither is on file. The rules page is where it goes once a qualified person has read them.", ASKS["photo"]: "No photo of these wounds has reached FAITH. They may be on a work phone or in the other chart.",
          ASKS["week"]: "The orders don't say. A clinician can settle it on each chart, or the agency can write one policy for all of them."}
LEAD = {"overdue": ("red", "alert", "Late"), "can't tell": ("violet", "users", "Your call"), "due soon": ("warn", "clock", "Due soon")}

def cases(c, live, names):
    """Each patient's next steps and the distinct patients waiting on each question."""
    items, questions = [], {}
    for row in outstanding(c, live):
        if row["asks"]:
            questions.setdefault(row["asks"], set()).add(row["pid"])
        elif row["state"] in WORRY:
            row["what"] = row["name"]
            row["owner"] = names.get(row["owner"]) or " or ".join(row["who"] or []) or "Unassigned"
            row["href"] = f"/patients/{row['pid']}?" + urlencode({"task": row["clock_id"]})
            items.append(row)
    return items, questions

def first_visits(c, now):
    """Completed first assessments on recent referrals. The chart's clock already
    knows which time, return home or ordered day applied. Both views use it."""
    return c.execute("""
        select r.patient_id, p.body->>'first' first, p.body->>'last' last,
               r.body->'first_visit_due' timing
          from worked_out r join record p on p.source='patients' and p.record_key=r.patient_id
         where r.source='referral' and (r.body#>>'{arrived,at}')::timestamp > %s - interval '30 days'
           and r.body#>>'{first_visit_due,state}' in ('done on time', 'done late')
         order by (r.body#>>'{first_visit_due,done_at}')::timestamp -
                  (r.body#>>'{first_visit_due,at}')::timestamp desc, r.patient_id
    """, (now,)).fetchall()

def routes(app, k):
    def day_line(now): return f"{now:%A, %b %-d, %Y} · {now:%-I:%M %p}"

    @k.screen("OP01")
    def handoff():
        if g.me["role"] in FIELD_ROLES: return my_day()
        if g.me["role"] in k.first: return k.first[g.me["role"]]()
        with k.current() as (c, now):
            names = k.names(c); k.note(c, "read", "Home"); gauges = []
            if k.may("visits"):
                gauges.append(visit_meter(lists.days(c, now.date())))
            if k.may("orders"):
                orders = c.execute("""
                    select count(*) n, count(*) filter (where body->>'signed' is not null) s,
                           count(*) filter (where body->>'signed' is null and (%s::date - (body->>'taken')::date) > 14) aged
                    from record where source='orders'
                """, (now.date(),)).fetchone()
                gauges.append(order_meter(orders))
            if k.may("referrals"):
                gauges.append(first_meter(first_visits(c, now)))
            live = {r["id"]: r for r in people.roster(c) if r["status"] in people.HERE}
            every, open_ = cases(c, live, names)
            if every and k.may("need-line") and k.may_open("CN01"):
                # Keep the link, assignee and open status together, even after a handoff.
                keyed = {f"{x['pid']}:need:clock:{x['clock_id']}": x for x in every}
                for r in c.execute("""select record_key id, body->'from_whom'->>'name' assigned
                        from worked_out where source='need-line' and record_key=any(%s)
                        and body->>'state' <> 'done'""", (list(keyed),)):
                    x = keyed[r["id"]]
                    x["href"] = f"/patients/{x['pid']}/needs?" + urlencode({"line": r["id"]})
                    x["owner"] = r["assigned"] or x["owner"]

        states = {"overdue": ("Overdue", "red"), "due soon": ("Due soon", "warn"), "can't tell": ("Needs review", "violet")}
        every.sort(key=lambda x: (list(states).index(x["state"]), x["due"] or "9999", x["pid"]))
        def task(x):
            patient = live[x["pid"]]
            label, tone = states[x["state"]]
            return el("a", el("span", el("b", x["what"]), el("span", f"{patient['first']} {patient['last']} · {x['pid']}", cls="task-name"),
                               el("span", "Assigned to " + x["owner"] if x["owner"] != "Unassigned" else x["owner"], cls="task-owner")),
                el("span", el("strong", label, cls=tone), el("span", when(x["due"]) if x["due"] else "No deadline"), cls="task-time"),
                d.icon("chevron", 20), href=x["href"], cls="task-link", data_row=True, data_state=x["state"])
        status = request.args.get("status")
        if status not in states: status = ""
        selected = [x for x in every if not status or x["state"] == status]
        counts = {s: sum(x["state"] == s for x in every) for s in states}
        tabs = el("nav", [el("a", label, " ", el("b", counts[s] if s else len(every)), href="/?" + urlencode({"status": s}) if s else "/",
                     aria_current="page" if s == status else None) for s, label in [("", "All"), *[(s, v[0]) for s, v in states.items()]]],
                  cls="task-filters", aria_label="Filter patient tasks")
        body = j(tabs, *[task(x) for x in selected[:5]]) if every else ""
        if not selected:
            body = j(body, d.wrap("fh-foot", d.NOT_ALL if d.cant_say() else "No patient tasks match this filter." if every else "No overdue or upcoming patient tasks."))
        sheet = d.dialog("everything", f"{states[status][0] if status else 'Patient tasks'} ({len(selected)})",
                         d.search_box("#all-cases", "Search by patient, task or staff member"),
                         d.wrap("task-list", *[task(x) for x in selected], id="all-cases"))
        ask = d.dialog("asked", "Questions for the agency", d.stack(d.txt("These policy questions affect deadlines for multiple patients. Review each question with the agency administrator."), *[d.well(d.stack(d.sub(q, f"{len(p)} patient{'' if len(p) == 1 else 's'} waiting on the answer"), d.txt(ANSWER[q]))) for q, p in sorted(open_.items(), key=lambda x: -len(x[1]))], d.btn("Open the rules", k.url("AD07")) if k.may_open("AD07") else "")) if open_ else ""
        foot = el("button", d.icon("users", 19), f"Review agency questions ({len(open_)})", cls="fh-foot fh-ask", type="button", data_open="asked") if open_ else ""
        work = fpanel("Patient tasks", j(body, foot), fbtn(f"See all {len(selected)}", open="everything") if len(selected) > 5 else "")
        shortcuts = []
        keys = ["OP05", "OP02", "packet", "addpatient", "review", "switch"]
        if g.me["role"] != "Founder":
            keys = ["OP07", "CLM", "DNL", "RV02", "OP05", "OP02", "packet", "orders", "CM02", "QA01", "EX01", "PPL"]
        for key in keys:
            if url := navigation.destination(k, key):
                label, ico, _, _ = navigation.TOOLS[key]
                shortcuts.append(d.sheet_link(label, url, ico))
        links = fpanel("Quick actions", d.wrap("task-tools", shortcuts[:6]), d.link("Browse tools", "/tools"))
        search = []
        if k.may_open("OP09"):
            search = [el("form", el("input", type="search", name="q", placeholder="Name or chart ID", aria_label="Patient name, birth date or chart ID"),
                         el("button", "Find patient", cls="fh-btn fh-prime"), method="get", action="/patients", cls="home-lookup")]
        page = d.wrap("fh-page fh-manager",
            heading("Today", f"{day_line(now)}" + (f" · {len(live):,} active patients" if k.may("patients") else ""), *search),
            d.wrap("task-layout", work, links) if every or k.may("clock") or open_ else links,
            d.wrap("fh-metrics", *gauges) if gauges else "")
        return k.desk("OP01", page, custom=True, dialogs=[sheet, ask], title="Today")

    def fresh(c, now):
        rows = c.execute("""select source, count(distinct record_key) n from part where known_at >= %s and source not in ('visits','visit-entries','chart-activity','electronic-visit-verification') group by source order by n desc limit 8""", (now.date(),)).fetchall()
        return d.wrap("pbody", d.stack(*[d.row(words.source(r["source"])[0], r["n"]) for r in rows] or [d.none("Nothing new yet today.")], fbtn("View chart updates", "/new", "arrow")))

    @k.screen("CL02", needs=["visits"], only=set(FIELD_ROLES) | {"Founder"})
    def clinical_day(): return my_day()

    @app.get("/my/visit-notes")
    def my_visit_notes():
        """Starting from a menu must never select a visit or a patient for the clinician."""
        if not k.may_open("CL08"): return k.refuse("My visit notes")
        if k.touch(): return redirect("/field")
        patient = request.args.get("patient", "")
        with k.current() as (c, now):
            me = g.me["person_id"]
            visits = {r["record_key"]: r["body"] for r in lists.days(c, now.date(), me)}
            unsigned = {r["visit"] for r in c.execute("select visit from my_unsigned()")}
            recent = {r["visit"] for r in c.execute("select visit from my_notes()")}
            for vid in (recent | unsigned) - visits.keys():
                if v := store.get(c, "visits", vid): visits[vid] = v
            from .visit import note_receipt
            eligible = [(vid, v) for vid, v in visits.items() if v.get("staff_id") == me and v["status"] != "missed"
                        and (not patient or v["patient_id"] == patient) and v["date"] <= now.date().isoformat()]
            eligible.sort(key=lambda item: (item[1]["date"], item[1].get("start") or item[1].get("planned_start") or "", item[0]), reverse=True)
            eligible.sort(key=lambda item: item[0] not in unsigned)
            size = 15
            pages = max(1, (len(eligible) + size - 1) // size)
            page = min(pages, max(1, request.args.get("page", 1, type=int)))
            rows = []
            for vid, v in eligible[(page - 1) * size:page * size]:
                pid = v["patient_id"]
                h = store.get(c, "patients", pid)
                if not h: continue
                name = f"{h['first']} {h['last']}"
                label = words.visit(v)[0]
                at = when(v.get("start") or v.get("planned_start") or v["date"])
                link = k.url("CL08", visitId=vid)
                visit = k.url("EV01", id=vid) if v["date"] == now.date().isoformat() and v["status"] == "scheduled" else None
                versions = c.execute("select * from my_visit(%s) where source in ('note-version','visit-entry')", (vid,)).fetchall()
                doc = c.execute("select note from my_note(%s)", (vid,)).fetchone() if not versions else None
                result = note_receipt(field.versions(versions), doc and doc["note"])
                if result:
                    status, action = result[0], result[2]
                elif versions:
                    status, action = "Unsigned draft", "Continue note"
                elif vid in unsigned:
                    status, action = "Signature needed", "Review note"
                else:
                    status, action = "No draft received", "Check note"
                tone = "mint" if status in ("In the chart", "Signed chart note") else "red" if status == "Delivery failed" else "warn"
                rows.append(d.R(d.sub(name, pid), d.sub(label, f"{at} · {vid}"), d.tag(status, tone),
                                d.flex(d.btn("Open visit", visit) if visit else "", d.btn(action, link, "primary"))))
            k.note(c, "read", "My visit notes", count=len(rows))
        def turn(number):
            return "/my/visit-notes?" + urlencode(dict(page=number, **({"patient": patient} if patient else {})))
        pager = d.flex(d.btn("Previous visits", turn(page - 1)) if page > 1 else "", d.txt(f"Page {page} of {pages}"),
                       d.btn("More visits", turn(page + 1)) if page < pages else "") if pages > 1 else ""
        scope = "Today’s visits and notes you worked on in the past 45 days, plus unsigned notes you can still open."
        body = d.panel("Choose a visit", d.stack(d.txt(scope), d.txt("Check the patient and visit date. ADAPT organizes your entries into sections and flags missing or conflicting details. You review and sign. Check for a receipt after sending."),
                    d.table(["Patient", "Visit", "Note status", "Open"], rows, empty="No eligible visits to document here.", stacks=True), pager), f"{len(eligible)} visits")
        actions = [d.btn("All my visits", "/my/visit-notes")] if patient else [d.btn("Today’s visits", "/")]
        return k.desk("CL08", body, title="My visit notes", area="Documentation", actions=actions, tabset=False)

    def my_day():
        if k.touch(): return redirect("/field")
        with k.current() as (c, now):
            names = k.names(c); me = g.me["person_id"]; k.note(c, "read", "My day"); mine = lists.days(c, now.date(), me)
            who = me
            if not mine and g.me["role"] == "Founder":        # Cody has no visits of their own, so show a nurse who does
                r = c.execute("select body->>'staff_id' s, count(distinct record_key) n from part where source='visits' and day = %s and body ? 'staff_id' group by 1 order by 2 desc, 1 limit 1", (now.date().isoformat(),)).fetchone(); who = r["s"] if r else me; mine = people.on_day(c, now.date(), who)
            yes = stands_at(c, [r["record_key"] for r in mine if r["body"]["status"] == "scheduled"])
            bare = c.execute("select visit, line from my_unsigned() order by line->>'sort'").fetchall()
            team = {r["patient_id"] for r in c.execute("select patient_id from care_team where staff_id = %s", (who,))}
            live = {r["id"]: r for r in people.roster(c) if r["status"] in people.HERE}
            duties, _ = cases(c, team.intersection(live) if k.may("orders") else (), names)
            duties.sort(key=lambda x: (WORRY.index(x["state"]), x["due"] or "9999", x["pid"]))
            other = {r["patient_id"]: r["body"] for r in c.execute("""
                select patient_id, body from record where source='visits' and record_key = any(array(
                    select body->>'last_done' from worked_out
                    where source='patient-visits' and patient_id = any(%s)
                ))""", ([x["patient_id"] for x in mine],))} if mine else {}
            if not mine and not duties:
                news = fresh(c, now)
        done = sum(r["body"]["status"] == "done" for r in mine); nxt = next((i for i, r in enumerate(mine) if r["body"]["status"] == "scheduled"), None)
        def stop(i, r):
            t, disc, tag, tone = words.visit(r["body"]); on = i == (nxt if nxt is not None else 0); tone = "cyan" if i == nxt else "warn" if tag == "Missed" else "mint" if tag == "Done" else "muted"; at = when(r["body"]["start"]).split(", ")[1] if r["body"].get("start") else span(r["body"]["planned_start"], r["body"].get("planned_end")) if r["body"].get("planned_start") else f"Visit {i + 1}"
            return el("button", el("span", at), el("span", el("span", d.icon("check" if tag == "Done" else "alert" if tag == "Missed" else "activity" if i == nxt else "calendar", 18)), cls="fh-track"), el("strong", f"{r['first']} {r['last']}"), el("span", "Next" if i == nxt else tag), cls="fh-stop", type="button", style=f"--tone:var(--{tone})", aria_pressed="true" if on else "false", data_toggle="pick", data_show=f"#day-{i}", data_visit="next" if i == nxt else r["body"]["status"])
        missed = sum(r["body"]["status"] == "missed" for r in mine)
        progress = d.txt("Incomplete schedule", "warn") if g.get("lost") else j(
            el("div", el("b", done), f" of {len(mine)} complete"),
            el("span", f"{len(mine) - done - missed} still to do · {missed} missed", cls="small"),
            d.wrap("fh-bars", *[el("i", cls=r["body"]["status"]) for r in mine], aria_hidden="true")) if mine else ""
        route = el("section", d.wrap("fh-progress", el("h2", "Today’s visits"), progress), d.wrap("fh-stops", *[stop(i, r) for i, r in enumerate(mine)]) if mine else d.wrap("pbody", d.none("No visits on your schedule today.")), cls="fh-route fh-panel")
        def visit_info(i, r):
            t, disc, tag, tone = words.visit(r["body"]); b = r["body"]; last = other.get(r["patient_id"]); name = f"{r['first']} {r['last']}"; start = k.url("EV01", patientId=r["patient_id"], id=r["record_key"]) if k.may_open("EV01") else None
            info = f"Last seen {words.nice_day(last['date'])} by {names.get(last['staff_id'], 'the team')} for {words.a(words.visit(last)[0].lower())}." if last else "This is the first visit."
            if b["status"] == "missed": info = f"Missed: {b.get('missed_reason') or 'no reason written yet'}."
            return fpanel("Current visit" if i == nxt else "Visit details", person(name, f"{r['patient_id']} · {t}", [("Arrived", when(b["start"]) if b.get("start") else ""), ("Address", (r.get("address") or "").replace(" (made up)", "")), ("Confirmed", (d.link(y["name"], f"/communications/visits?pick={r['record_key']}") if k.may_open("CM01") else y["name"]) if (y := yes.get(r["record_key"])) else "")], "mint" if tag == "Done" else "cyan", "activity", t, info, j(fbtn("Start the visit", start, "arrow", True) if start and b["status"] == "scheduled" else "", fbtn("Open the chart", f"/patients/{r['patient_id']}", "arrow", not start or b["status"] != "scheduled"))), pill("Next" if i == nxt else tag, "cyan" if i == nxt else tone), id=f"day-{i}", hidden=i != (nxt if nxt is not None else 0))
        shown = duties
        def duty(i, x):
            r = live[x["pid"]]; tone, ico, lead = LEAD[x["state"]]
            return el("button", el("span", d.icon(ico, 23), cls="fh-symbol", style=f"--tone:var(--{tone})"), el("span", el("strong", x["what"]), el("span", f"{r['first']} {r['last']}", cls="fh-patient")), pill(lead, tone), d.icon("chevron", 21), cls="fh-row fh-duty", type="button", aria_pressed="false", data_toggle="pick", data_show=f"#task-{i}")
        def duty_info(i, x):
            r = live[x["pid"]]; tone, ico, lead = LEAD[x["state"]]
            return fpanel("Work details", person(f"{r['first']} {r['last']}", x["what"], [("Assigned to", x["owner"]), ("Was due" if x["state"] == "overdue" else "Due", when(x["due"]) if x["due"] else "")], tone, ico, x["what"], x["why"], fbtn("Open the chart", x["href"], "arrow", True)), pill(lead, tone), id=f"task-{i}", hidden=True)
        work = fpanel(f"Patient deadlines ({len(shown)})", j(*[duty(i, x) for i, x in enumerate(shown)] or [d.wrap("pbody", d.none("Nothing is late or due soon for your patients."))], d.wrap("fh-foot", d.icon("check", 19), "Active patients on your team · Overdue first")))
        if bare: work = d.wrap("fh-pile", fpanel("Notes awaiting your signature", j(*[el("a", el("span", d.icon("alert", 23), cls="fh-symbol", style="--tone:var(--warn)"), el("span", el("strong", x["line"]["what"]), el("span", "Signature required before billing", cls="fh-patient")), pill("Not signed", "warn"), d.icon("chevron", 21), cls="fh-row fh-duty", href=f"/my/notes/{x['visit']}") for x in bare]), pill(str(len(bare)), "warn")), work)
        details = el("div", *[visit_info(i, r) for i, r in enumerate(mine)], *[duty_info(i, x) for i, x in enumerate(shown)]) if mine or shown else fpanel("Chart updates", news)
        going = mine[nxt] if nxt is not None else None; jump = [fbtn("Patient chart", f"/patients/{(going or mine[0])['patient_id']}", "file")] if mine else [fbtn("My patients", k.url("OP09"), "users", True)]
        if k.may_open("CL08"): jump.append(fbtn("My visit notes", "/my/visit-notes", "file"))
        if going: jump.append(fbtn(f"Open {going['first']}’s visit", k.url("EV01", patientId=going["patient_id"], id=going["record_key"]) if k.may_open("EV01") else f"/patients/{going['patient_id']}", "arrow", True))
        line = names.get(who, g.me["name"]); page = d.wrap("fh-page fh-clinical", heading("My clinical day", f"{day_line(now)} · {line}", *jump), route, d.wrap("fh-grid", work, details))
        return k.desk("CL02", page, custom=True, ctx={"patientId": going["patient_id"]} if going else None)

    @app.get("/")
    def home():
        return my_day() if g.me["role"] in FIELD_ROLES else handoff_page()
    handoff_page = app.view_functions["OP01"] if "OP01" in app.view_functions else handoff

    @app.get("/list/<which>")
    def behind(which):
        """The patients behind a gauge (HH-724)."""
        need = {"visits": "visits", "orders": "orders", "late": "referrals"}.get(which)
        if not need or not k.may(need): return k.refuse("A list: " + which[:30], code=404)
        with k.current() as (c, now):
            day = now.date().isoformat(); names = k.names(c); rows = []; filters = ""
            if which == "visits":
                title, about = "Today's visits", "Everyone on the schedule today"
                for r in lists.days(c, day):
                    t, disc, tag, tone = words.visit(r["body"])
                    vid = r["record_key"]
                    visit = k.url("CM05", id=vid) if tag == "To do" else k.url("CL09", encounterId=vid)
                    rows.append((r["patient_id"], f"{r['first']} {r['last']}", f"{t} · {names.get(r['body']['staff_id'], disc)}", tag, tone, visit))
                groups = ("All", "To do", "Missed", "Done")
                show = request.args.get("show")
                if show not in groups: show = "All"
                filters = d.flex(*[d.btn(f"{group} {sum(group == 'All' or r[3] == group for r in rows)}",
                    "/list/visits?show=" + group.replace(" ", "+"), "primary" if show == group else "") for group in groups])
                if show != "All":
                    rows = [r for r in rows if r[3] == show]
                    about = show + " today"
                rows.sort(key=lambda x: groups.index(x[3]))
            elif which == "orders":
                title, about = "Orders that need a signature", "Longest wait first"
                for r in c.execute("""select o.patient_id, o.record_key order_id, o.body->>'kind' kind, o.body->>'prescriber' dr, (%s::date - (o.body->>'taken')::date) days, p.body->>'first' first, p.body->>'last' last from record o join record p on p.source='patients' and p.record_key=o.patient_id where o.source='orders' and o.body->>'signed' is null order by o.body->>'taken'""", (day,)):
                    rows.append((r["patient_id"], f"{r['first']} {r['last']}", f"{r['kind']} · {names.get(r['dr'], r['dr'])}", f"{r['days']} days", "red" if r["days"] > 14 else "warn", k.url("CL06", orderId=r["order_id"])))
                aged = [x for x in rows if x[4] == "red"]
                older = request.args.get("age") == "14"
                filters = d.flex(d.btn(f"All unsigned ({len(rows)})", "/list/orders", "" if older else "primary"),
                                 d.btn(f"Over 14 days ({len(aged)})", "/list/orders?age=14", "primary" if older else ""))
                if older: rows = aged
            else:
                firsts = first_visits(c, now)
                review = sum(r["timing"]["time_conflict"] for r in firsts)
                title, about = "Late first visits", "Completed visits · referrals in the last 30 days"
                if review: about += f" · {review} conflicting times excluded"
                for r in firsts:
                    t = r["timing"]
                    if t["state"] == "done late" and not t["time_conflict"]:
                        rows.append((r["patient_id"], f"{r['first']} {r['last']}", f"Due {when(t['at'])} from {t['counted_from']} · seen {when(t['done_at'])}", f"{t['late_by']} late", "warn", ""))
            k.note(c, "read", title, found=len(rows))
        def item(pid, name, what, tag, tone, detail):
            chart = f"/patients/{pid}"
            action = "Review order" if which == "orders" else "Review visit time" if tag == "To do" else "Review visit"
            return d.R(d.link(name, chart), what, d.tag(tag, tone), d.btn(action if detail else "Open chart", detail or chart),
                       data_href=detail or chart, cls="item")
        columns = {"visits": ("Visit and clinician", "Status"), "orders": ("Order and prescriber", "Unsigned for"), "late": ("Due and actual visit", "Delay")}
        t = d.table(["Patient", *columns[which], ""], [item(*r) for r in rows], empty="No matching records.", id="list", stacks=True)
        return k.desk(None, d.flush(about, j(filters, d.wrap("between", d.search_box("#list", "Filter by patient or record"), d.tag(f"{len(rows):,}", "cyan"), style="padding:13px 16px"), t), f"{now:%b %-d}"), title=title, area="Today", actions=[d.btn("Back to today", "/")])

    @app.get("/new")
    def new():
        with k.seen() as c:
            names = k.names(c); now = k.now(c); out = {}
            # The day is worked out first, as the same kind of time the index holds, so who may see it is only asked about today's records
            rows = c.execute("""select x.source, x.record_key, x.patient_id, x.known_at, x.body, p.body->>'first' first, p.body->>'last' last, not exists (select 1 from part e where e.source=x.source and e.record_key=x.record_key and (e.known_at, e.part_id) < (x.known_at, x.part_id)) is_first
                from part x join record p on p.source='patients' and p.record_key=x.patient_id where x.known_at >= (select now_at::date::timestamp from agency_clock) and x.source not in ('visit-entries','chart-activity') order by x.known_at desc, x.part_id desc limit 90""").fetchall()
            whole = {(r["source"], r["record_key"]): r["body"] for r in c.execute("select source, record_key, body from record where source = any(%s) and record_key = any(%s)", (list({r["source"] for r in rows}), [r["record_key"] for r in rows]))}
            lines = [(r, e) for r in rows if (e := words.event(r["source"], r["is_first"], access.strip(g.me["role"], r["body"]), access.strip(g.me["role"], whole[(r["source"], r["record_key"])]), names))]; k.note(c, "read", "New today")
        tone = {"red": "red", "amber": "warn", "mint": "mint"}
        t = d.table(["Time", "Patient", "What happened", ""], [d.R(f"{r['known_at']:%-I:%M %p}", f"{r['first']} {r['last']}", d.sub(e[0], e[1]), d.tag(words.source(r["source"])[0], tone.get(e[2], "cyan")), href=f"/patients/{r['patient_id']}") for r, e in lines], empty="Nothing new yet today.", id="fresh")
        return k.desk(None, d.flush("Latest chart changes today", j(d.wrap("between", d.search_box("#fresh", "A name, or what happened"), d.tag(f"{len(lines)}", "cyan"), style="padding:13px 16px"), t), f"{now:%A, %b %-d}"), title="Chart updates", area="Patients", actions=[d.btn("Back to today", "/")])
