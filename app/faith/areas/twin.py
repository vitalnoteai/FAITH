"""Where a patient stands against what they need next (IN01), what happened and when the agency learned it (IN02), what one nurse's day can hold
(IN03), what it takes to close a line (IN04), and each person's own work (OP07).

Everything here is counted from the record. FAITH lays the choices side by side and never picks one, because a person knows things a count doesn't."""
import uuid
from datetime import date, datetime, timedelta
from urllib.parse import urlencode
import psycopg
from flask import g, redirect, request
from .. import access, field, people, store, words
from ..cover import FULL_DAY, SAME, at_time, drive, load, off, offers as open_offers, schedule, usual
from ..engine.visits import ITEM
from ..ui import care as v, desk as d, plot
from ..ui.html import el, j
from .gaps import yours
from .needs import FRONT, Look, PILL, proof_words, ranked, sentence, short, stamp, who, whole_id
from .patients import when
from .visit import ask_form

TONE = {"overdue": "red", "due soon": "warn", "open": "cyan", "can't tell": "violet", "done": "mint"}
KEEP = {"RN": "nurse", "LPN": "nurse", "PT": "therapist", "PTA": "therapist", "OT": "therapist", "COTA": "therapist", "ST": "therapist", "MSW": "social worker", "AIDE": "aide"}
def state(b): return d.tag(PILL[b["state"]][0], TONE[b["state"]])
def lead(name, value, detail, tone="cyan"): return d.wrap("leadbox", d.wrap("small muted", name), d.wrap("leadvalue " + tone, value), d.wrap("small muted", detail))
def days(n): return "today" if n == 0 else "tomorrow" if n == 1 else f"in {n} days"

def routes(app, k):
    def anyone(c, ctx):
        """The patient a menu means: the one being looked at, the last one opened, or whoever has the latest line."""
        pid = ctx.get("patientId") or ctx.get("case") or g.me.get("last_patient")
        if not pid: r = c.execute("select patient_id from worked_out where source = 'needs-list' order by (body->>'late')::int desc, record_key limit 1").fetchone(); pid = r and r["patient_id"]
        return dict(case=pid) if pid else None

    def look(pid, note):
        k.fresh()
        with k.seen() as c:
            x = Look(k, c, pid)
            if x.head: k.note(c, "read", note, pid)
        return x

    # ---- IN01

    def paths(c, x):
        """Two ways to cover the next visit: the clinician they know, and someone else who can. Only counts, side by side."""
        ahead = [b for b in x.visits if b["status"] == "scheduled" and b["date"] >= x.now.date().isoformat()]; want = ahead[0] if ahead else None
        if not want: return None, []
        day, role = want["date"], want["role"]; took = usual(c); on = schedule(c, day, day); gone = off(c, day, day); out = []
        folk = c.execute("select person_id id, name, role from person where kind = 'person' and active and role = any(%s) and branch = %s order by name", (list(SAME.get(role, (role,))), x.head["branch"])).fetchall()
        for p in folk:
            made = [b for b in x.visits if b["staff_id"] == p["id"] and b["status"] == "done"]; day_ = [b for b in on if b["staff_id"] == p["id"] and b["visit_id"] != want["visit_id"]]
            out.append(p | dict(made=len(made), day=len(day_), minutes=load(day_ + [want], took), out=(p["id"], day) in gone, now=p["id"] == want["staff_id"]))
        return want, sorted(out, key=lambda p: (not p["now"], p["out"], p["minutes"] > FULL_DAY, -p["made"], p["minutes"], p["name"]))

    def path_line(p):
        t = f"{people_n(p['made'], 'visit')} with this patient so far. {people_n(p['day'], 'other visit')} that day, about {p['minutes'] // 60} hours {p['minutes'] % 60} minutes with this one and the driving."
        return ("Off that day. " if p["out"] else "") + t
    def people_n(n, w): return f"{'No' if not n else n} {w}{'' if n == 1 else 's'}"

    @k.screen("IN01", needs=["need-line", "staff"], path="/intelligence/<case>/twin", find=anyone)
    def twin(case):
        x = look(case, "Where a patient stands")
        if not x.head: return k.refuse("Patient Digital Twin", case, 404)
        with k.seen() as c: want, l = paths(c, x); told = [r["body"] for r in store.find(c, "patient-messages", case)]; auth = [r["body"] for r in store.find(c, "authorizations", case)]; payer = x.names.get(x.head["payer_id"], x.head["payer_id"])
        live = [b for b in x.lines if b["state"] != "done"]; pick = lambda *kinds: next((b for b in live if b["kind"] in kinds), None); today = x.now.date().isoformat()
        said = max((m for m in told if m.get("answer") or m.get("direction") == "In"), key=lambda m: m["at"], default=None); word = (x.goal or {}).get("said"); done = [b for b in x.visits if b["status"] == "done"]; last = done[-1] if done else None
        clinical = pick("usual", "still", "fits", "recertification", "therapy-reassessment", "mismatch"); staff = pick("missed", "week"); money = pick("referral"); true = sum(n["stands"] == "True" for n in x.needs); gone = want and next((p for p in l if p["now"]), None)
        A = [b for b in auth if (b.get("to") or "9999") >= today]; f = lambda b, no: state(b) if b else d.tag(*no)
        row = [["Patient choice", f"“{word['words']}”" if word else (said.get("answer") or said.get("text")) if said else "Nothing from the patient on file", "Ask if this still holds" if word or said else "Ask what matters to them", d.tag("On file", "mint") if word or said else d.tag("Open", "warn")],
               ["Clinical need", f"{people_n(len(x.needs), 'skilled need')} in the record, {true} still true" if x.needs else "No skilled need is in the record", clinical["what"] if clinical else "Nothing right now", f(clinical, ("Met", "mint"))],
               ["Staffing", f"{words.visit(want)[0]} {stamp(want['date'])}, {x.names.get(want['staff_id'], 'nobody named')}" if want else "No visit is scheduled", staff["what"] if staff else "Someone else to cover" if gone and gone["out"] else "Keep the visit" if want else "Schedule what the order asks for", d.tag("At risk", "red") if not want or gone and gone["out"] else f(staff, ("Covered", "mint"))],
               ["Payer", payer, f"{A[-1].get('visits_used', 0)} of {A[-1].get('visits_approved', '?')} approved visits used" if A else "Traditional Medicare doesn't approve visits ahead of time" if x.head["payer_id"] == "PAY-1" else money["what"] if money else "Find the approval", d.tag("Approved", "mint") if A else d.tag("Not needed", "mute") if x.head["payer_id"] == "PAY-1" else f(money, ("Can't tell", "violet"))],
               ["Care delivered", f"{people_n(len(done), 'visit')} made. The last was {stamp(last['date'])}" if last else "No visit yet", "Read the last note" if last else "Make the first visit", d.tag("Seen", "mint") if last else d.tag("Unknown", "mute")]]
        ahead = sorted([(b["by_when"]["at"][:10], b["what"], TONE[b["state"]]) for b in live if b["by_when"]["at"] and b["by_when"]["at"][:10] >= today] + ([(want["date"], words.visit(want)[0], "mint")] if want else [])); points = ([(last["date"], "Last visit", "muted")] if last else []) + ahead
        points, more = points[:4], max(0, len(points) - 4); short_ = lambda t: t if len(t) < 24 else t[:22].rsplit(" ", 1)[0] + "…"
        late = [b for b in live if b["state"] == "overdue"]; free = [b for b in live if b["by_when"]["at"]]; owners = {who(b["from_whom"]) for b in live}
        side = j(d.panel("Compare pathways", d.stack(lead(f"Path A · Keep the same {KEEP.get(want['role'], 'clinician')}", l[0]["name"], path_line(l[0])), lead("Path B · Someone else who can", l[1]["name"], path_line(l[1]), "mint") if len(l) > 1 else d.note("There's no second path", f"Nobody else in {x.head['branch']} can make this visit.", "warn"),
                 d.note("What both depend on", f"{x.head['first']} has to agree to who comes and when. FAITH counted these and doesn't choose.", "warn")) if want and l else d.txt("No visit is scheduled, so there's nothing to compare yet."), d.tag("Counted, not decided", "violet")),
                 d.panel("Responsible team", d.rows([("Case lead", f"{x.lead['name']}, {x.lead['role']}" if x.lead else "Nobody yet")] + [(m["role"], m["name"]) for m in x.mates if m["id"] and (not x.lead or m["id"] != x.lead["id"])][:4])))
        body = d.cols(1.86, 1, j(d.flush("Necessary state vs. current evidence", d.table(["Dimension", "Known now", "Needed next", "Finding"], row), d.tag(f"{x.name} · {stamp(x.now)}", "cyan")),
            d.panel("Decision checkpoints", d.stack(plot.checkpoints([(stamp(a), short_(b), t) for a, b, t in points]) if points else d.txt("No date is running."), d.txt(f"{more} more after these.") if more else "", d.note("These can go side by side", f"{people_n(len(free), 'open line')} with a date, held by {people_n(len(owners), 'person') if len(owners) == 1 else str(len(owners)) + ' people'}. A payer's answer never changes how urgent the care is.", "cyan") if free else ""), x.head["branch"])), side)
        table = d.dialog("paths", "Compare paths", d.stack(d.txt(f"{words.visit(want)[0]}, {stamp(want['date'])}. Visit times are the middle of the last 60 days here, and driving is worked out at 25 miles an hour."), d.table(["Who", "Visits with this patient", "Others that day", "The whole day", ""], [[d.sub(p["name"], p["role"]), p["made"], p["day"], f"{p['minutes'] // 60} h {p['minutes'] % 60} min", d.tag("Off", "red") if p["out"] else d.tag("Over 8 hours", "warn") if p["minutes"] > FULL_DAY else d.tag("Scheduled now", "cyan") if p["now"] else d.tag("Fits", "mint")] for p in l[:8]]), d.txt("Nothing changes here. The scheduler offers the visit, and the patient agrees to who comes."), d.btn("See the whole day", k.url("IN03", patientId=case) + f"?who={want['staff_id']}&day={want['date']}") if k.url("IN03", patientId=case) else "")) if want and l else ""
        tools = [d.btn("History", k.url("CL03", patientId=case)) if k.url("CL03", patientId=case) else "", d.btn("Review evidence", k.url("IN02", patientId=case)), d.btn("Compare paths", tone="primary", open="paths") if table else ""]
        return k.desk("IN01", j(quiet(x), body), actions=tools, dialogs=[table], ctx=dict(patientId=case, case=case))

    def quiet(x):
        """The chart has stopped answering, so nothing here can be called whole (HH-663)."""
        if x.top and x.top.get("unread"): return d.note("FAITH can't read part of this chart", "One record has something missing or out of place. Until it's corrected, FAITH can't say what's needed here.", "violet")
        return "" if not x.top or x.top["can_tell"] else d.note(f"{x.top['missing'][0]} isn't answering", f"FAITH last read it {stamp(x.top['checked'][x.top['missing'][0]]['at'])}. Anything done since then isn't here.", "violet")

    # ---- IN02

    @k.screen("IN02", needs=["need-line", "documents"], path="/intelligence/<case>/evidence", find=anyone)
    def evidence(case):
        x = look(case, "The evidence behind the lines")
        if not x.head: return k.refuse("Evidence timeline", case, 404)
        a = request.args; role = g.me["role"]; kind = a.get("kind", ""); base = f"/intelligence/{case}/evidence"; q = lambda **n: base + "?" + urlencode({y: z for y, z in {"kind": kind, "line": a.get("line", ""), **n}.items() if z})
        with k.seen() as c: parts = c.execute("select x.part_id, x.source, x.record_key, x.known_at, x.body, b.added_by from part x join batch b using (batch_id) where patient_id = %s and source <> all(%s) order by known_at, part_id", (case, ["chart-activity", "note-line", "note-section", "note-version", "need-line", "message"])).fetchall(); apart = [r["body"] for r in store.worked(c, "mismatch-visit", case)]
        whole, seen, out = {}, set(), []
        for r in parts:
            key = (r["source"], r["record_key"]); whole.setdefault(key, {}).update(r["body"]); e = words.event(r["source"], key not in seen, access.strip(role, r["body"]), access.strip(role, dict(whole[key])), x.names); first = key not in seen; seen.add(key)
            if e and k.may(r["source"]): b = {**whole[key]}; out.append((r, e, next((b[n] for n in ("start", "at", "signed", "sent", "taken", "date", "dated", "from", "received_at") if b.get(n) and (n in r["body"] or first)), None), first))
        fight = [b for b in x.lines if b["state"] != "done" and (b.get("voices") or b["kind"] == "mismatch")]; pick = next((b for b in fight if short(b["line_id"]) == a.get("line")), fight[0] if fight else None)
        hot = {(b["record"] or [""] * 2)[1] for b in fight if b["record"]} | {z for b in fight for z in (b.get("visits") or [])}; ks = sorted({r["source"] for r, *_ in out}, key=lambda s: words.source(s)[0]); shown = [y for y in out[::-1] if not kind or y[0]["source"] == kind]
        n = int(a.get("n", 12)) if a.get("n", "12").isdigit() else 12; sel = next((y for y in shown if str(y[0]["part_id"]) == a.get("part")), next((y for y in shown if y[0]["record_key"] in hot or y[0]["body"].get("visit_id") in hot), shown[0] if shown else None))
        def st(y):
            r, e, at, first = y; b = whole[(r["source"], r["record_key"])]
            if r["record_key"] in hot or b.get("visit_id") in hot: return d.tag("Disputed", "warn")
            return d.tag("Signed", "mint") if r["source"] in ("documents", "orders") and (b.get("signed_at") or b.get("signed")) else d.tag("Changed", "violet") if not first else d.tag("Reported" if r["source"] in ("patient-messages", "referrals", "hospital-stays") else "Recorded", "cyan")
        rows = [d.R(stamp(y[2]) if y[2] else "Not written", stamp(y[0]["known_at"]), words.source(y[0]["source"])[0], d.sub(y[1][0], str(y[1][1])[:90]), st(y), on=sel is y, data_href=q(part=y[0]["part_id"], n=n if n != 12 else "")) for y in shown[:n]]
        two = [(v_["says"], v_.get("from"), v_.get("at")) for v_ in (pick.get("voices") or {}).values() if v_.get("says")] if pick and pick.get("voices") else []; two = two or ([(v_["says"], v_.get("from"), v_.get("at")) for b in apart[:1] for v_ in b["four_voices"].values() if v_.get("says")])
        clash = d.panel("Records in conflict", d.stack(d.txt(pick["what"] if pick else apart[0]["what"] if apart and apart[0].get("what") else "", "strong"), d.grid(2, *[lead(f"{(b or 'The record')}{f' · {stamp(t)}' if t else ''}", a_, "Keep both. Neither one is picked.", c_) for (a_, b, t), c_ in zip(two[:2], ("mint", "warn"))])), d.tag(f"{len(fight)} open", "warn") if fight else "") if len(two) > 1 else d.panel("Records in conflict", d.note("Nothing disagrees", "FAITH compared every note, order and score on this patient.", "mint") if x.top and x.top["can_tell"] else d.note("FAITH can't tell", "The chart isn't answering.", "violet"))
        if sel:
            r, e, at, _ = sel; b = access.strip(role, dict(whole[(r["source"], r["record_key"])])); vis = next((y for y in x.visits if y["visit_id"] in (r["record_key"], b.get("visit_id"))), None); author = vis and next((m for m in x.mates if m["id"] == vis["staff_id"]), None)
            inspect = d.panel("Source inspector", d.rows([t for t in (("Record", r["record_key"]), ("Kind", words.source(r["source"])[0]), ("Visit", f"{words.visit(vis)[0]}, {stamp(vis['date'])}") if vis else None, ("Written by", f"{author['name']}, {author['role']}" if author else str(b.get("author") or "Not written")), ("Happened", stamp(at) if at else "Not written"), ("The agency knew", stamp(r["known_at"])), ("Signature", stamp(b.get("signed_at") or b.get("signed")) if b.get("signed_at") or b.get("signed") else d.tag("Unsigned", "warn")) if r["source"] in ("documents", "orders") else None) if t]), d.tag(f"Part {[y['part_id'] for y in parts if (y['source'], y['record_key']) == (r['source'], r['record_key'])].index(r['part_id']) + 1}", "cyan"))
        else: inspect, author, vis = "", None, None
        boss = pick and pick["from_whom"] and next((m for m in x.mates if m["id"] == pick["from_whom"].get("person")), None) or author; visit_id = pick["record"][1] if pick and pick["record"] and pick["record"][0] == "visits" else vis["visit_id"] if vis else ""
        text = f"How much help does {x.head['first']} usually need with {ITEM[pick['item']].lower()} in the morning, during the day and at night?" if pick and pick.get("item") in ITEM else "What did you see at this visit, and when? If something happened at another time, please say so separately."
        ask = k.may_write("message") and boss and boss["id"] and boss["id"] != g.me["person_id"]; clar = d.panel("Neutral clarification", d.stack(d.field("Send to", f"{boss['name']}, {boss['role']}"), d.note("Question", text), d.txt("It asks what they saw. It doesn't say which answer anyone wants.")) if ask else d.txt("There's nobody else to ask about this one."))
        filt = d.dialog("filter", "Filter sources", d.stack(d.sheet_link("Everything", q(kind="", part="")), *[d.sheet_link(words.source(s)[0], q(kind=s, part=""), words.source(s)[1]) for s in ks]))
        hist = [y for y in parts if sel and (y["source"], y["record_key"]) == (sel[0]["source"], sel[0]["record_key"])]
        vers = d.dialog("versions", "Compare versions", d.stack(*[v.box(d.between(el("b", f"Version {i + 1}"), d.txt(f"{when(y['known_at'])}, added by {x.names.get(y['added_by'], 'the chart')}")), d.rows(words.facts(access.strip(role, y["body"]), x.names)) or el("p", str(y["body"].get("text", ""))[:600]), tone="mint" if i == len(hist) - 1 else "") for i, y in enumerate(hist)])) if hist else ""
        dlg = d.dialog("ask", "Request clarification", ask_form(case, [boss], "What's usual" if pick and pick.get("item") else "A question about a visit", visit_id, text, hint="A signed note can only be corrected by the person who signed it.")) if ask else ""
        body = d.cols(1.85, 1, j(d.flush(f"{x.name} · what happened, and when it was known", j(d.table(["Event", "Seen", "Source", "Evidence", "State"], rows, empty="Nothing of that kind is in the record."), d.wrap("pad", d.btn(f"Earlier ({len(shown) - n} more)", q(n=n + 24))) if len(shown) > n else ""), d.tag("Disputed" if fight else words.source(kind)[0] if kind else "Whole record", "warn" if fight else "cyan")), clash), j(inspect, clar))
        return k.desk("IN02", j(quiet(x), body), actions=[d.btn(words.source(kind)[0] if kind else "Filter sources", open="filter"), d.btn("Compare versions", open="versions") if vers else "", d.btn("Request clarification", tone="primary", open="ask") if ask else ""], dialogs=[filt, vers, dlg], ctx=dict(patientId=case, case=case))

    # ---- IN03

    @k.screen("IN03", needs=["visits", "staff", "time-off"], only={"Founder", "Scheduler", "Patient care manager", "Branch manager", "Director of nursing", "Administrator", "Quality lead"}, find=lambda c, ctx: {})
    def matrix():
        """Each visit fits by itself. This is where they're put in one person's day together."""
        k.fresh(); a = request.args
        with k.seen() as c:
            now = k.now(c); asof = None
            try: asof = min(datetime.fromisoformat(a["asof"]), now) if a.get("asof") else None
            except ValueError: pass
            try: day = date.fromisoformat(a["day"]).isoformat() if a.get("day") else None
            except ValueError: day = None
            branch = g.me["branch"] if g.me["branch"] not in (None, "", "All") else a.get("branch") if a.get("branch") in words.BRANCHES else None
            t0 = now.date().isoformat(); on = schedule(c, t0, (now.date() + timedelta(13)).isoformat(), asof); folk = {r["id"]: r for r in c.execute("select person_id id, name, role, branch from person where kind = 'person' and active and role = any(%s)", (list(SAME),)).fetchall()}; branch = branch or "North"
            mine = [b for b in on if b["staff_id"] in folk and folk[b["staff_id"]]["branch"] == branch]; took = usual(c); gone = off(c, t0, (now.date() + timedelta(13)).isoformat()); loads = {}
            for b in mine: loads.setdefault((b["staff_id"], b["date"]), []).append(b)
            clash = sorted(((s, x) for s, x in loads if (s, x) in gone and any(b["status"] == "scheduled" for b in loads[(s, x)])), key=lambda q: q[1]); full = sorted(((load(l, took), s, x) for (s, x), l in loads.items() if x > t0), reverse=True)
            sid = a.get("who") if a.get("who") in folk and folk[a["who"]]["branch"] == branch else None
            if not day and sid: day = next((x for _, s, x in full if s == sid), t0)
            if not day: sid, day = (clash[0] if clash else (full[0][1], full[0][2]) if full else (next(iter(folk)), t0))
            if not sid: sid = next((s for _, s, x in full if x == day), next((i for i, p in folk.items() if p["branch"] == branch), next(iter(folk))))
            out = a.get("out") if a.get("out") in folk else None; l = sorted(loads.get((sid, day), []), key=lambda b: (b.get("start") or "~", b["visit_id"])); heads = {r["patient_id"]: r["name"] for r in c.execute("select patient_id, (body->>'first') || ' ' || (body->>'last') as name from record where source = 'patients' and patient_id = any(%s)", ([b["patient_id"] for b in mine],)).fetchall()}
            k.note(c, "read", "The dependency matrix", branch=branch, who=sid, day=day)
        p = folk[sid]; size = lambda b: (drive(took.get(b["visit_type"], (45, 11))[1]), took.get(b["visit_type"], (45, 11))[0]); total = load(l, took); over = total - FULL_DAY; away = (sid, day) in gone; name = lambda b: heads.get(b["patient_id"], b["patient_id"]); Q = lambda **n: "/intelligence/matrix?" + urlencode({y: z for y, z in {"who": sid, "day": day, "branch": branch if g.me["branch"] in (None, "", "All") else "", "asof": a.get("asof", ""), "dim": a.get("dim", ""), **n}.items() if z})
        chart = plot.workday([(name(b).split()[-1] + " · " + b["patient_id"][3:], *size(b), "cyan" if i % 2 == 0 else "mint") for i, b in enumerate(l)], total, FULL_DAY, f"{p['name']}'s visits on {stamp(day)}, end to end: {total} minutes against {FULL_DAY}") if l else d.txt(f"{p['name']} has no visits that day.")
        dim = a.get("dim", ""); rows = [[name(b), p["name"], f"Takes about {size(b)[1]} minutes", d.tag("Fits alone", "mint"), "visits"] for b in l] + ([["All of them", "The workday", f"{total - sum(size(b)[0] for b in l)} minutes of visits", d.tag("Over", "red") if over > 0 else d.tag("Fits", "mint"), "visits"], ["Driving", "The workday", f"Adds {sum(size(b)[0] for b in l)} minutes", d.tag("Estimate", "warn"), "travel"]] if l else [])
        rows += [[name(b), "The order", "Has to fall in its own week of the order", d.tag("Fixed week", "cyan"), "orders"] for b in l if b["status"] == "scheduled" and dim == "orders"] + ([[p["name"], "Every visit that day", "Has the day off", d.tag("Conflict", "red"), "time off"]] if away else [])
        rows = [r[:4] for r in rows if not dim or r[4] == dim]; busy = away and l
        note = d.note("Nobody can make these yet", f"{p['name']} is off {stamp(day)} and still has {people_n(len(l), 'visit')}. Offer them to someone else, or ask the patient about another day.", "red") if busy else d.note("Something has to give", "Offer one visit to someone else or ask about another day. Every visit stays where it is until a person changes it.", "warn") if over > 0 else d.note("This day holds", "Nothing here needs to move.", "mint")
        joint = d.panel("Joint constraint", d.stack(lead("The whole day", f"{total // 60} h {total % 60} min", f"{people_n(len(l), 'visit')} and the driving, against 8 hours.", "warn" if over > 0 else "mint"), d.rows([("Over by" if over > 0 else "Room left", f"{abs(over)} minutes"), (p["role"], p["name"]), ("Day off", d.tag("Yes", "red") if away else d.tag("No", "mint")), ("Visit lengths", d.tag("Last 60 days here", "mint")), ("Driving", d.tag("Estimated", "warn"))]), note))
        scope = d.panel("Impact scope", d.stack(d.rows([(", ".join(sorted({name(b) for b in l})) or "No patients", branch)]), *[d.sheet_link(f"{folk[s]['name']} is off {stamp(x)} with {people_n(len(loads[(s, x)]), 'visit')}", Q(who=s, day=x), "alert") for s, x in clash[:3]]))
        sim = simulate(folk, loads, gone, took, heads, out, day, branch) if out else ""
        pickers = d.dialog("simulate", "Simulate change", el("form", d.stack(d.txt("See what would happen if one person couldn't work that day. Nothing is changed and nobody is told."), d.say("out", "Who's out", options=[(i, f"{q['name']}, {q['role']}") for i, q in sorted(folk.items(), key=lambda z: z[1]["name"]) if q["branch"] == branch], value=sid), d.say("day", "Which day", "date", day, min=t0, max=(now.date() + timedelta(13)).isoformat(), need=True), d.flex(el("button", "Show what it touches", cls="btn primary"))), method="get", action="/intelligence/matrix"))
        dims = d.dialog("dims", "Dimensions", d.stack(*[d.sheet_link(t, Q(dim=n), "chevron") for n, t in (("", "Everything"), ("visits", "Visits"), ("travel", "Driving"), ("orders", "Weeks the orders fix"), ("time off", "Days off"))])); chooser = d.dialog("whose", "Whose day", el("form", d.stack(d.say("who", "Who", options=[(i, f"{q['name']}, {q['role']}") for i, q in sorted(folk.items(), key=lambda z: z[1]["name"]) if q["branch"] == branch], value=sid), d.say("day", "Which day", "date", day, min=t0, max=(now.date() + timedelta(13)).isoformat(), need=True), el("button", "Show it", cls="btn primary")), method="get", action="/intelligence/matrix"))
        froze = d.note(f"Frozen at {when(asof)}", j("This is the schedule as it stood then. Anything changed since isn't here. ", d.link("Back to now", Q(asof=""))), "violet") if asof else ""
        body = d.cols(1.85, 1, j(d.panel("One person's day", d.stack(d.txt("No times are set yet, so each visit is drawn at its usual length, end to end, with the drive before it. The order isn't decided." if not any(b.get("start") for b in l) else "Each visit at its usual length, end to end, with the drive before it."), chart), d.btn(f"{p['name']} · {stamp(day)}", open="whose")), sim, d.flush("Directed impacts", d.table(["From", "To", "Relationship", "Effect"], rows, empty="Nothing of that kind that day."), d.tag(f"{len(rows)} connection{'' if len(rows) == 1 else 's'}", "mute"))), j(joint, scope))
        return k.desk("IN03", j(froze, body), actions=[d.btn(dim.capitalize() if dim else "Dimensions", open="dims"), d.btn("Freeze snapshot", Q(asof=(asof or now).isoformat()[:19])) if not asof else "", d.btn("Simulate change", tone="primary", open="simulate")], dialogs=[pickers, dims, chooser])

    def simulate(folk, loads, gone, took, heads, out, day, branch):
        """What one person's day off would touch, and who could take each visit. A count and nothing more."""
        hit = [b for b in loads.get((out, day), []) if b["status"] == "scheduled"]; rows = []; room = {i: load(loads.get((i, day), []), took) for i, q in folk.items() if q["branch"] == branch and i != out and (i, day) not in gone}
        for b in hit:
            m = load([b], took); can = sorted((room[i] + m, folk[i]["name"], i) for i in room if folk[i]["role"] in SAME.get(b["role"], (b["role"],)) and room[i] + m <= FULL_DAY)
            rows.append([heads.get(b["patient_id"], b["patient_id"]), words.visit(b)[0], f"{len(can)} could fit it" + (f", {can[0][1]} with the most room" if can else ""), d.tag("Can be covered", "mint") if can else d.tag("Nobody fits", "red")])
        together = {}; left = 0
        for b in hit:
            m = load([b], took); i = min((i for i in room if folk[i]["role"] in SAME.get(b["role"], (b["role"],)) and room[i] + m <= FULL_DAY), key=lambda i: room[i], default=None)
            if i: room[i] += m; together.setdefault(i, []).append(b)
            else: left += 1
        say = d.note(f"All {len(hit)} together", f"{people_n(len(hit) - left, 'visit')} could be covered by {people_n(len(together), 'person') if len(together) == 1 else str(len(together)) + ' people'} at once" + (f", and {left} couldn't. Each one can look coverable alone and still not fit once the others are placed." if left else "."), "red" if left else "mint") if hit else d.note("Nothing to cover", f"{folk[out]['name']} has no visits that day.", "mint")
        return d.flush(f"If {folk[out]['name']} is out {stamp(day)}", j(d.table(["Patient", "Visit", "Who could take it", "By itself"], rows, empty="No visits that day."), d.wrap("pad", d.stack(say, d.txt("Nothing has been changed, and nobody has been asked.")))), d.tag("Only a what-if", "violet"))

    # ---- IN04

    def a_line(c, ctx):
        """The line a menu means: one that isn't simple, on this patient if there is one."""
        if ctx.get("line"): return dict(id=ctx["line"])
        pid = ctx.get("patientId") or ctx.get("case") or g.me.get("last_patient"); q = "select record_key from worked_out where source = 'need-line' and body->>'state' <> 'done' {} order by case body->>'state' when 'overdue' then 0 when 'due soon' then 1 else 2 end, body->>'sort', record_key limit 1"
        r = (c.execute(q.format("and patient_id = %s"), (pid,)).fetchone() if pid else None) or c.execute(q.format("")).fetchone(); return dict(id=r["record_key"]) if r else None

    @k.screen("IN04", needs=["need-line"], path="/intelligence/gaps/<id>", find=a_line)
    def gap(id):
        pid = id.split(":")[0]; x = look(pid, "What closes a line")
        b = next((b for b in x.lines if b["line_id"] == id), None) if x.head else None
        if not b: return k.refuse("A line on a needs list", pid, 404)
        with k.seen() as c: past = store.history(c, "need-line", id); mail = [r["body"] | {"key": r["key"]} for r in store.find(c, "message", pid)] if k.may("message") else []
        offers = [m for m in mail if (m.get("about") or {}).get("line") == id]; last = offers[-1] if offers else None; no = last and any((m.get("about") or {}).get("answers") == last["key"] for m in mail); live = b["state"] != "done"
        # what happened to it, in order
        steps = [(b["started_at"]["step"].capitalize(), "It started here", "mint")] + [("Passed on" if h["body"].get("from_whom") else "Noted", f"{stamp(h['known_at'])} · {h['name'] or 'FAITH'}", "mint") for h in past][-2:] + ([("Offered", f"{stamp(last['made_at'])} · {last['to']['name']}", "red" if no else "warn")] if last and not last.get("acknowledged_at") else []) + [(PILL[b["state"]][0], b["by_when"]["words"], TONE[b["state"]])]
        rec = b["record"]; src = words.source(rec[0])[0] if rec else "Nothing on file"; kind = b["kind"]; paper = kind in ("mismatch", "order-late", "order-sent", "missed", "usual"); claim = kind in ("fits", "order-late", "order-sent")
        rows = [["Record", b["why"], b["closed_by"]["did"] or (b["closed_by"]["needs"] if paper else "Nothing to correct"), state(b) if paper else d.tag("Right as it is", "mint")], ["Care", "Care goes on either way" if paper else b["what"], "Nothing about care changes" if paper else b["closed_by"]["needs"], d.tag("Holds", "mint") if paper else state(b)],
                ["Handoff", f"With {who(b['from_whom'])}", f"Offered to {last['to']['name']}" if last and not last.get("acknowledged_at") and not no else f"{last['to']['name']} can't take it" if no else "Nobody else has been asked", d.tag("Waiting", "warn") if last and not last.get("acknowledged_at") and not no else d.tag("Held", "mint") if (b["from_whom"] or {}).get("person") else d.tag("No name yet", "red")],
                ["Claim support", "The claim waits for this" if claim and live else "The claim doesn't wait for this", "No visit is canceled while it waits" if claim else "Nothing to do here", d.tag("Waits", "warn") if claim and live else d.tag("Clear", "mute")]]
        from .needs import takers
        with k.seen() as c: mates = takers(c, x, b) if live and k.may_write("need-line") else []
        hand = d.dialog("give", "Assign reassessment", d.form(f"/patients/{pid}/hand-over", d.txt(b["what"], "strong"), d.say("to", "Who should have it", options=[("", "Pick someone")] + [(m["id"], f"{m['name']}, {m['role']}") for m in mates], need=True), d.say("due", "Response deadline", "time"), d.say("words", "What they need to know", rows=3, need=True), save="Send it", line=id, back=f"/intelligence/gaps/{id}")) if mates else ""
        kept = d.dialog("kept", "Decision history", d.stack(*[d.sub(f"{h['name'] or 'FAITH'} · {stamp(h['known_at'])}", " ".join(t for t in ((f"It went to {who(h['body']['from_whom'])}." if h["body"].get("from_whom") else ""), (f"In the way: {sentence(h['body']['whats_in_the_way'])}" if h["body"].get("whats_in_the_way") else "")) if t)) for h in past] or [d.txt("Nobody has changed anything about this line. FAITH works it out again every time the record changes.")]))
        side = d.panel("Reassignment", d.stack(d.field("Current holder", who(b["from_whom"])), d.field("Review with", f"{x.lead['name']}, {x.lead['role']}" if x.lead else "Nobody yet"), d.field("Check by" if live else "Done", b["by_when"]["words"]), d.field("In the way", b["whats_in_the_way"] or "Nothing is") if live else "", d.note("It stays with them until someone takes it", "Sending it isn't enough. The person you pick has to say they have it.", "warn") if live else d.note("This one is closed", sentence(b["closed_by"]["did"] or ""), "mint")), state(b))
        least = d.panel("Minimum closure steps", d.grid(2, lead("In the record", src if paper else "Nothing", b["closed_by"]["needs"] if paper else "The chart is right as it is."), lead("In the care", "Nothing" if paper else b["what"], "Care doesn't have to change for this." if paper else b["closed_by"]["needs"], "mint")))
        flow = d.panel(b["what"], d.wrap("stagesline", *[el("div", el("span", d.icon({"mint": "check", "warn": "clock", "red": "alert"}.get(t, "arrow"), 20), cls=t), d.sub(n, u)) for n, u, t in steps]), d.tag(f"{x.name} · {PILL[b['state']][0]}", TONE[b["state"]]))
        return k.desk("IN04", j(quiet(x), flow, d.cols(1.8, 1, j(d.flush("Closure requirements", d.table(["Workstream", "What it rests on", "What closes it", "Status"], rows), d.tag(pid, "cyan")), least), side)), actions=[d.btn("Evidence", k.url("IN02", patientId=pid) + f"?line={short(id)}" if k.url("IN02", patientId=pid) else f"/patients/{pid}"), d.btn("Decision history", open="kept"), d.btn("Assign reassessment", tone="primary", open="give") if hand else ""], dialogs=[hand, kept], ctx=dict(patientId=pid, case=pid, line=id))

    # ---- OP07

    @k.screen("OP07", needs=["work-line"], path="/operations/tasks", find=lambda c, ctx: {})
    def tasks():
        """What's yours to do, and what someone wants to hand you. It's yours once you say so, and not before."""
        k.fresh(); a = request.args; me = g.me; whole = k.may("need-line"); kind = "need-line" if whole else "intake-line" if me["role"] in FRONT else "work-line"; all_ = a.get("whose") == "desk"
        with k.seen() as c:
            now = k.now(c); names = k.names(c); heads = {}
            where = "(body->'from_whom'->>'person' = %s or (body->'from_whom'->>'person' is null and body->'from_whom'->>'role' = %s))" if not all_ else "(%s <> '' and body->'jobs' ? %s)"
            got = [r["body"] for r in c.execute(f"select body from worked_out where source = %s and {where}", (kind, me["person_id"], me["role"])).fetchall()]; live = [b for b in got if b["state"] != "done"]; done = [b for b in got if b["state"] == "done"]; every = ranked(live) + ([] if a.get("open") == "1" else ranked(done)[:20])
            mail = c.execute("select record_key key, patient_id, body from record where source = 'message' and body->'about'->>'kind' = 'Handoff' and (body->'to'->>'person' = %s or body->'about'->>'sent_by' = %s) order by first_known desc", (me["person_id"], me["person_id"])).fetchall(); said = {r["body"]["about"]["answers"]: r["body"] for r in c.execute("select body from record where source = 'message' and body->'about' ? 'answers' and (body->'to'->>'person' = %s or body->'about'->>'sent_by' = %s)", (me["person_id"], me["person_id"])).fetchall()}
            size = 12; pages = max(1, -(-len(every) // size)); p = min(max(1, int(a.get("p", "1")) if a.get("p", "1").isdigit() else 1), pages); shown = every[(p - 1) * size:p * size]; sel = next((b for b in every if b["line_id"] == a.get("line")), None)
            heads = {r["patient_id"]: r["name"] for r in c.execute("select patient_id, (body->>'first') || ' ' || (body->>'last') as name from record where source = 'patients' and patient_id = any(%s)", ([b["patient"] for b in shown] + [r["patient_id"] for r in mail] + ([sel["patient"]] if sel else []),)).fetchall()}
            given = [o for o in open_offers(c, to=me["person_id"]) if o["state"] == "offered"]; asks = [r for r in c.execute("select record_key key, patient_id, body from record where source = 'message' and body->'about'->>'kind' = 'Review' order by first_known desc").fetchall()]; settled = {r["body"]["about"].get("answers") for r in asks}
            reviews = [r for r in asks if not r["body"]["about"].get("answers") and r["key"] not in settled and (r["body"]["to"].get("person") == me["person_id"] or (r["body"]["about"].get("backup") or {}).get("person") == me["person_id"] and now.isoformat()[:16] > r["body"]["about"]["due_at"])]; heads |= {r["patient_id"]: r["name"] for r in c.execute("select patient_id, (body->>'first') || ' ' || (body->>'last') as name from record where source = 'patients' and patient_id = any(%s)", ([r["patient_id"] for r in reviews],)).fetchall()}
            recent = c.execute("select x.known_at, x.patient_id, x.body, p.name from part x join batch b using (batch_id) left join person p on p.person_id = b.added_by where x.source = 'need-line' and x.known_at > %s order by x.known_at desc, x.part_id desc limit 5", (now - timedelta(1),)).fetchall() if whole else []; x = Look(k, c, sel["patient"]) if sel else None; mates = []
            if sel and sel["state"] != "done" and k.may_write("need-line"): from .needs import takers; mates = takers(c, x, sel)
            back = yours(k, c, now); k.note(c, "read", "Assigned work", lines=len(live))
        Q = lambda **n: "/operations/tasks?" + urlencode({y: z for y, z in {"whose": a.get("whose", ""), "open": a.get("open", ""), "line": a.get("line", ""), "p": p if p > 1 else "", **n}.items() if z}); late = sum(b["state"] == "overdue" for b in live); inbox = [r for r in mail if r["body"]["to"].get("person") == me["person_id"] and not r["body"].get("acknowledged_at") and r["key"] not in said]
        rows = [d.R(d.sub(d.link(b["what"], Q(line=b["line_id"]) + "#selected-task"), heads.get(b["patient"], b["patient"])), who(b["from_whom"]), b["by_when"]["words"], state(b), on=b is sel, data_href=Q(line=b["line_id"]) + "#selected-task") for b in shown]; turn = d.wrap("between pad", d.txt(f"{(p - 1) * size + 1 if every else 0} to {min(p * size, len(every))} of {len(every)}"), d.flex(d.btn("Previous page", Q(p=p - 1, line=""), off=None if p > 1 else "This is the first page"), d.btn("Next page", Q(p=p + 1, line=""), off=None if p < pages else "This is the last page"))) if pages > 1 else ""
        offers = d.flush("Reassignment requests", d.stack(*[d.wrap("pad", d.stack(d.between(d.sub(r["body"]["about"].get("what") or "A line", f"{heads.get(r['patient_id'], r['patient_id'])} · from {r['body']['about'].get('sent_by_name', 'someone')}" + (f" · answer by {r['body']['about']['due']}" if r["body"]["about"].get("due") else "")), late_tag(r["body"], now)), d.well(r["body"].get("words", "")), d.flex(d.do("I have it", f"/handoffs/{r['key']}/taken", "primary"), d.do("I can't take it", f"/handoffs/{r['key']}/no")))) for r in inbox]), d.tag(f"{len(inbox)} waiting", "warn")) if inbox else ""
        offers = j(d.flush("A visit is offered to you", d.stack(*[d.wrap("pad", d.stack(d.between(d.sub(f"{words.VISIT.get(o['visit_type'], 'A visit')}, {words.short_day(o['day'])}{at_time(o)}", f"{o.get('town') or o['branch']} · about {o.get('minutes') or 45} minutes · {'you have seen them' if o.get('seen') else 'new to you'}"), d.tag(f"Until {at_time(dict(start=o['expires']))[4:]}", "violet")), d.txt("You see the name and the chart once you say yes."), d.flex(d.do("Yes, I'll take it", f"/my/offers/{o['key']}/yes", "primary"), d.do("I can't", f"/my/offers/{o['key']}/no")))) for o in given]), d.tag(f"{len(given)} waiting", "violet")) if given else "",
            d.flush("Decisions waiting on you", d.stack(*[d.wrap("pad", d.between(d.sub(r["body"]["about"]["purpose"], f"{heads.get(r['patient_id'], r['patient_id'])} · {r['body']['about'].get('what', '')} · from {r['body']['about'].get('sent_by_name', 'someone')}"), d.btn("Decide", k.url("OP08", eid=r["body"]["about"]["item"]), "primary"))) for r in reviews]), d.tag(f"{len(reviews)} waiting", "red")) if reviews else "", back, offers)
        acts = [(stamp(r["known_at"]), f"{r['name'] or 'FAITH'} {'passed a line to ' + who(r['body']['from_whom']) if r['body'].get('from_whom') else 'said what is in the way'}", heads.get(r["patient_id"], r["patient_id"] or "")) for r in recent] + [(stamp(r["body"]["made_at"]), f"{'You' if r['body']['about'].get('sent_by') == me['person_id'] else r['body']['about'].get('sent_by_name', 'Someone')} offered “{r['body']['about'].get('what', 'a line')}” to {'you' if r['body']['to'].get('person') == me['person_id'] else r['body']['to']['name']}", "They have it" if r["body"].get("acknowledged_at") else "They can't take it" if r["key"] in said else "No answer yet") for r in mail[:4]]
        feed = d.panel("Recent activity", d.stack(*[v.time(t.split(" · ")[-1], n, u) for t, n, u in acts[:6]]) if acts else d.txt("Nothing has changed hands in the last day."), "Last 24 hours")
        if sel:
            mine = [r for r in mail if r["body"]["about"].get("line") == whole_id(sel)]; wait = next((r for r in mine if not r["body"].get("acknowledged_at") and r["key"] not in said), None); n = heads.get(sel["patient"], sel["patient"]); go = k.url("CN01", patientId=sel["patient"])
            form = d.form(f"/patients/{sel['patient']}/hand-over", d.say("to", "Reassign to", options=[("", "Pick someone")] + [(m["id"], f"{m['name']}, {m['role']}") for m in mates], need=True), d.say("due", "Response deadline", "time"), d.say("words", "What they need to know", rows=3, need=True), d.rows([("Current owner", who(sel["from_whom"]))]), d.note("It stays where it is", "It moves only after the person you pick says they have it.", "warn"), save="Send the handoff", line=whole_id(sel), back="/operations/tasks?" + urlencode(dict(line=sel["line_id"]))) if mates else ""
            side = d.panel("Task details", d.stack(d.sub(f"{n} · {sel['what']}", sel["by_when"]["words"]), d.txt(sel["why"]),
                d.btn("Review task", go + f"?line={short(sel['line_id'])}", "primary") if go else "", d.note(f"Offered to {wait['body']['to']['name']}", f"{'No answer by ' + wait['body']['about']['due'] + ', so' if overdue(wait['body'], now) else ''} {'it' if overdue(wait['body'], now) else 'It'} stays with {who(sel['from_whom'])}.".strip(), "red" if overdue(wait["body"], now) else "warn") if wait else form or (d.note("This one is done", sentence(sel["closed_by"]["did"] or ""), "mint") if sel["state"] == "done" else d.txt("Only authorized staff can reassign this task."))), d.tag("Waiting", "warn") if wait else state(sel), id="selected-task")
        else: side = d.panel("Task unavailable", d.txt("This task is no longer on this list. Choose another task."), id="selected-task") if a.get("line") else ""
        empty = "Nothing is waiting on you." if not a.get("whose") else "No open tasks for your role."
        work = j(offers, d.flush("My tasks" if not all_ else "Tasks for my role", j(d.table(["Task", "Owner", "Due", "Status"], rows, empty=empty, stacks=True), turn), f"{len(live):,} open" + (f" · {late:,} late" if late else "")), feed)
        return k.desk("OP07", d.cols(1.56, 1, work, side) if side else work, title="Assigned tasks", tabset=False,
            actions=[d.btn("My tasks" if all_ else "Tasks for my role", Q(whose="" if all_ else "desk", line="", p="")), d.btn("Include completed" if a.get("open") == "1" else "Open only", Q(open="" if a.get("open") == "1" else "1", line="", p=""))], ctx=dict(patientId=sel["patient"], case=sel["patient"], line=whole_id(sel)) if sel else None)

    def overdue(b, now): return bool((b.get("about") or {}).get("due_at")) and now.isoformat()[:16] > b["about"]["due_at"]
    def late_tag(b, now): return d.tag("Past the time they asked for", "red") if overdue(b, now) else d.tag("Waiting for you", "warn")

    @k.change("/handoffs/<mid>/<did>")
    def answer_handoff(mid, did):
        """Taking it moves it. Turning it down leaves it where it was and tells the sender. Whoever it's meant for is the only one who can do either."""
        if did not in ("taken", "no"): return k.refuse("An answer to a handoff", None, 404)
        with k.seen() as c:
            r = c.execute("select patient_id, body from record where source = 'message' and record_key = %s", (mid,)).fetchone()
            if not r or (r["body"].get("to") or {}).get("person") != g.me["person_id"]: return k.refuse("Someone else's handoff", r and r["patient_id"], 404 if not r else 403)
            if r["body"].get("acknowledged_at"): return k.back("You already have this one.")
            try:
                with c.transaction(): field.got_it(field.Folder(k, c, r["patient_id"], g.me), dict(message=mid, did="taken" if did == "taken" else "can't"), k.now(c).isoformat()[:19], "M" + uuid.uuid4().hex)
            except (field.No, psycopg.errors.InsufficientPrivilege) as e: return k.back(str(e) if isinstance(e, field.No) else "Your job can't hold this line. Tell the person who sent it.")
            k.note(c, "changed", "Took a line" if did == "taken" else "Turned a line down", r["patient_id"], line=(r["body"].get("about") or {}).get("line"))
        return k.back("It's yours now." if did == "taken" else f"Told {(r['body']['about'].get('sent_by_name') or 'the sender')}. It stays with {r['body']['about'].get('held_by') or 'them'}.")
