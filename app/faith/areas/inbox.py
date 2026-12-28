"""One conversation for each patient (CM02), what each number and person is allowed (CM03), and everything somebody asked for, with who has it (CM04).

Nothing here decides what may go in a text or who may be texted. messages.py and line.py do, and a person reads what they said before anything goes.
A call leaves who, when and whether anybody picked up, never what was said (HH-623). A job is over when the record shows it, and not because somebody says so (HH-597)."""
import re
from datetime import datetime, timedelta
from urllib.parse import quote, urlencode
import psycopg
from flask import g, request
from .. import line, messages as m, people, phones, store, words
from ..access import RULES
from ..engine.messages import RIGHTS, STATES
from ..ui import desk as d
from ..ui.care import step
from ..ui.html import el, hidden, j, post
from ..words import DISCIPLINE
from .needs import many, stamp
from .visit_yes import hour, last4, left, long_day, said_at, stamp as when

MINDS = line.MINDS          # who may read a complaint. The person it may be about can't (HH-562)
MOVES = MINDS - {"Compliance lead", "Privacy officer"}          # who may move everything one person has to somebody else (HH-572)
NURSES = ("RN", "Patient care manager", "Director of nursing")          # the same three who may say it wasn't an emergency
DESKS = ("Scheduler", "Patient care manager", "Branch manager", "Supply clerk", "Intake coordinator", "Billing lead", "Privacy officer", "Orders clerk", "Director of nursing", "Administrator")
WORKS = {r for r, v in RULES.items() if "promise" in v} | set(DESKS)          # the database shows each of them their own branch's, or only the ones that are theirs
ANSWERED = ("visit question", "is it you", "can't tell", "unread", "update", "answered us")          # a reply in words is the end of these. Everything else needs something to happen
BY_RECORD = ("supplies", "another time")          # these close by themselves when the record shows it
SETTLED = {"done": "They got what they needed", "none": "They don't need it any more"}
FROM_DR = "From the doctor's office"
PRIVATE = {"new medicine", "medicine question", "refill", "supplies", "equipment", "bill", "hospital", "death", "doctor visit"}          # what a helper who may hear about visits doesn't hear
WAY = {"text": "Text", "voice": "Phone", "page": "Signed in"}
SEEN = {"Clinician": "their clinician", "Scheduler": "the scheduler", "Nurse": "a nurse"}
SHOW, FEW, ROWS = 5, 3, 6
INBOX, PAGE_SIZE = "/communications/inbox", 25
NUMBER = re.compile(r"(?<![\d-])(?:\+?1[\s.-]*)?(?:\(?\d{3}\)?[\s.-]*)?\d{3}[\s.-]?\d{4}(?![\d-])")
CARE = re.compile(r"\b(suppl(y|ies)|medic\w+|pills?|doses?|refills?|pharmac\w+|dressings?|wounds?|orders?|doctor\w*|dr|hospital\w*|surg\w+|pain|bills?|money|insurance|fell|falls?)\b", re.I)          # what somebody who may only hear about visits doesn't hear
COMING = re.compile(r"\b(help|911|ambulance|paramedics?|crew|ems)\b[^.?!]{0,30}\b(on (the|its|their) way|coming|almost there)\b", re.I)

typed = lambda n, most=450: " ".join(request.form.get(n, "").split())[:most]
quoted = lambda t: f"“{t}”" if t else ""
first_ = lambda n: str(n or "Somebody").split()[0]

# ---- Reading

def jobs(k, c, now, pid=None):
    """Everything somebody asked for or opened that this person may see. Where each one stands is what the engine found in the records. FAITH reads that part, so a scheduler sees whether a thing is done without opening a chart (HH-597)."""
    l = store.find(c, "promise", pid); keys = [r["key"] for r in l]; out = []
    with line.as_line(k.s) as f:
        W = {r["k"]: r["b"] for r in f.execute("select record_key k, body b from worked_out where source = 'follow-line' and record_key = any(%s)", (keys,))}; way = {r["k"]: r["w"] for r in f.execute("select record_key k, body->'about'->>'way' w from record where source = 'conversation' and record_key = any(%s)", ([str((r["body"]["came_from"] or {}).get("entry")) for r in l],))}
        here = {r["person_id"] for r in f.execute("select person_id from person where kind = 'person' and active")}; names = people.names_of(f, {r["patient"] for r in l})
    for r in l:
        b, w = r["body"], W.get(r["key"]) or {}; o = b["has_it"]; kind = (b.get("problem") or {}).get("kind"); mine = o.get("person") == g.me["person_id"]
        if kind == "complaint" and g.me["role"] not in MINDS and not mine: continue
        e = w.get("ending") or {}; over = w.get("state") == "closed" or b["state"] in ("proved", "let go"); due = (b.get("due") or {}).get("by"); gone = bool(o.get("person")) and o["person"] not in here; item = r["key"].startswith("ITEM-")
        out.append(dict(key=r["key"], pid=r["patient"], branch=r["branch"], who=names.get(r["patient"], r["patient"]), name=(b.get("problem") or {}).get("name") or b["what"], kind=kind, words=(b["came_from"] or {}).get("words"), entry=(b["came_from"] or {}).get("entry"), way="Visit note" if item else WAY.get(way.get((b["came_from"] or {}).get("entry")), "Office"), at=line.iso(r["first_known"]), seat=o.get("seat"), person=None if gone else o.get("person"), owner=None if gone else o.get("name"), left_us=o.get("name") if gone else None, took=o.get("at"), mine=mine,
            due=due, late=bool(due and not over and now.isoformat() > due), over=over, waiting=not over and w.get("state") == "waiting", done=e.get("done"), ended=e.get("resolved"), visit=(b.get("problem") or {}).get("visit"), item=item, rights=kind in RIGHTS, closes=b["what_done_looks_like"], cost=b.get("what_waiting_costs"), moved=b.get("handed_over") or [], mark=mark(b), b=b))
    return sorted(out, key=lambda x: (x["due"] or "9", x["at"], x["key"]))
def mark(b): return f"{len(b.get('handed_over') or [])}/{b['has_it'].get('person') or ''}/{b['state']}"          # where the job stood when the page was drawn
def owner(x): return x["owner"] or (f"{x['left_us']} left" if x["left_us"] else "Nobody yet")
def has(x, now):
    """Who has it and how long is left, in one line."""
    return (f"{x['owner']} has it" if x["owner"] and (x["took"] or x["mine"]) else f"With {x['owner']}, who hasn't said yes yet" if x["owner"] else f"{x['left_us']} left, so nobody has it" if x["left_us"] else f"On {SEEN.get(x['seat'], 'the ' + words.low(x['seat'] or 'office'))}'s list. Nobody has it yet") + (f" · {left(x['due'], now)}" if x["due"] and not x["over"] else "")
def tone(x): return "mint" if x["over"] else "red" if x["late"] else "warn" if not x["owner"] else "cyan"

def entries(k, c, pid):
    """The whole conversation, oldest first: what FAITH carried, what was already on file, and what a doctor's office wrote."""
    out = [dict(key=x["key"], at=x.get("sent_at"), own=x["about"]["direction"] == "Out", name=(x["from_whom"] or {}).get("name"), words=x.get("words"), way=x["about"].get("way"), x=x) for x in line.talk(c, pid)]
    out += [dict(key=r["key"], at=r["body"]["at"], own=r["body"]["direction"] == "Out", name="The office" if r["body"]["direction"] == "Out" else "Patient or family", words=r["body"]["text"], old=r["body"]) for r in store.find(c, "patient-messages", pid)]
    out += [dict(key=r["key"], at=r["at"], own=False, name="", words=None, way=r["way"], hush=True, seq=r["seq"]) for r in line.hushed(k.s, c, pid)]          # a complaint is kept from the person it may be about by the database itself. This says that it was (HH-562)
    out += [dict(key=r["key"], at=r["body"]["made_at"], own=False, name=(r["body"].get("about") or {}).get("sent_by_name"), words=r["body"]["words"], doctor=r["body"]) for r in store.find(c, "message", pid) if (r["body"].get("about") or {}).get("kind") == FROM_DR]
    return sorted(out, key=lambda x: (str(x["at"] or "9"), x.get("seq") or (x["x"]["about"].get("seq") if x.get("x") else 0) or 0))

def newest(k, c):
    """The last thing said in each patient's conversation, newest first."""
    l = c.execute("""select distinct on (patient_id) patient_id pid, record_key key, source, body, coalesce(body->>'sent_at', body->>'at') at from record where source in ('conversation', 'patient-messages') and coalesce(body->>'sent_at', body->>'at') is not null
        order by patient_id, coalesce(body->>'sent_at', body->>'at') desc, (body->'about'->>'seq')::int desc nulls last""").fetchall(); last = {r["pid"]: r for r in l}
    for r in line.hushed(k.s, c):
        if r["pid"] not in last or r["at"] > last[r["pid"]]["at"]: last[r["pid"]] = dict(pid=r["pid"], key=r["key"], source="held back", body={}, at=r["at"])
    return sorted(last.values(), key=lambda r: (r["at"], r["pid"]), reverse=True)

def helper_of(st):
    """The person the record names, with what they may hear in plain words. Registration wrote it one way and the chart another."""
    h = st["helper"] or {}; name, _, tie = str(h.get("reaches") or "").partition(","); n = h.get("number"); may = h.get("may_hear_about") or []; live = bool(h) and h.get("state") == "on"
    hears = "Everything" if live and "everything" in may else "Visits only" if live and "visits" in may else None
    return dict(name=name.strip(), tie=tie.strip() or "helper", number=n.get("number") if isinstance(n, dict) else n, hears=hears, state=h.get("state"), came=h.get("came_from"), stopped=h.get("stopped")) if h else None

def cant_text(t, to, helper, medicines):
    """Why these words can't go in a text and what to do instead, or None when they can (HH-615). These are plain rules, and nobody gets around them."""
    if any(re.sub(r"\D", "", x)[-7:] != line.PHONE.replace("-", "") for x in NUMBER.findall(t)): return "There's another phone number in it", f"Take it out. They reach everyone at {line.PHONE}, and nobody's own number ever shows."
    if COMING.search(t): return "It says help is coming", "FAITH can't know that. If this could be an emergency, tell them to call 911 now."
    ok, what, why, _ = m.may_go(t, "text", False, medicines)
    if not ok: return f"This has something a text can't carry: {words.low(what)}", f"{why}. Say it on a call."
    if to == "helper" and helper["hears"] != "Everything" and (m.about_the_body(t) or m.danger(t)["worry"] or m.danger(t)["emergency"] or CARE.search(t) or {r["kind"] for r, _ in m.finds("reply-words.csv", t)} & PRIVATE): return f"{first_(helper['name'])} may hear about visits, and nothing else", "This talks about care or money. Take that out, or call the patient."
    return None

def next_up(c, now, x):
    """Who's left if the one who has it never answers, and whether there's still time to try them one at a time (HH-588). Returns (people, how, when the first one has to have it)."""
    tried = {x["person"]} | {(z.get("was") or {}).get("person") for z in x["moved"]}; r = line.covered(c, x["branch"], now)["route"]; every = [p for p in dict.fromkeys(r.get(s) for s in ("nurse", "backup", "manager", "top")) if p]; l = [p for p in every if p not in tried] or every
    n = {r["person_id"]: r["name"] for r in c.execute("select person_id, name from person where person_id = any(%s)", (l,))}; mins = int((datetime.fromisoformat(x["due"]) - now).total_seconds() // 60) if x["due"] else None
    return [n[p] for p in l if p in n], m.wide(mins, len(l)), max(now, datetime.fromisoformat(x["due"]) - timedelta(minutes=m.EACH * len(l))) if x["due"] else now

def outside(k, c, names):
    """What other offices still owe an answer to. Each says what was asked, who got it, what's been tried and what waiting costs (HH-575)."""
    l = [dict(r["body"], key=r["key"], branch=r["branch"]) for r in store.find(c, "outside-request")] if k.may("outside-request") else []; l = [b for b in l if not b.get("answered_at") and not b.get("closed_by")]; names.update(people.names_of(c, {b.get("patient") for b in l if b.get("patient")}))
    said = lambda v: "; ".join(str(x) for x in v.values() if x) if isinstance(v, dict) else v
    return [dict(key=b["key"], pid=b.get("patient"), who=names.get(b.get("patient"), b.get("patient") or ""), name=b.get("about") or b["what"], asked=(b.get("asked_of") or {}).get("office_name") or (b.get("asked_of") or {}).get("person_name"), way=((b.get("ways_tried") or [{}])[-1]).get("way") or "Not sent yet", tried=b.get("ways_tried") or [], got=(lambda v: v.get("name") if isinstance(v, dict) else v)(b.get("who_got_it")), owed=said(b.get("still_owed")), owner=(b.get("our_owner") or {}).get("name"), due=(b.get("clock") or {}).get("latest_useful") or (b.get("clock") or {}).get("due"), again=(lambda v: v.get("at") or v.get("by") or v.get("date") if isinstance(v, dict) else v)(b.get("next_try")), cost=said(b.get("waiting_costs")), words=b.get("words") or b.get("what"), at=b.get("sent_at")) for b in l]

def routes(app, k):
    me = lambda: dict(person_id=g.me["person_id"], name=g.me["name"], role=g.me["role"])
    def patient(c, pid): p = store.get(c, "patients", pid); return p and dict(p, name=f"{p['first']} {p['last']}")
    def ring(c, pid, key, about): up, said = line.ring(k.s, c, me(), g.me["signed_in"], pid, key, about); k.note(c, "changed", "Called a patient", pid, picked_up=up); return said

    # ---- CM02. Choosing a conversation does not open it or issue a read receipt.

    def list_args():
        a = request.args
        return a.get("q", "").strip()[:60], a.get("show") if a.get("show") in ("open", "mine", "urgent") else "", max(1, a.get("page", 1, type=int))

    def inbox_url(q="", show="", page=1, pid=None):
        params = dict(q=q, show=show, page=page if page > 1 else "", come=1 if pid else "")
        query = urlencode({key: v for key, v in params.items() if v})
        return INBOX + ("/" + quote(pid, safe="") if pid else "") + ("?" + query if query else "")

    def search_box(q, show):
        field = el("input", type="search", name="q", value=q, maxlength=60, placeholder="Patient name or ID", aria_label="Patient name or ID")
        return el("form", d.wrap("personSearch", d.icon("search", 22), field), hidden(show=show or None),
                  el("button", "Search", type="submit", cls="btn"), d.link("Clear search", inbox_url(show=show)) if q else "",
                  action=INBOX, method="get", cls="flex")

    @app.get(INBOX, strict_slashes=False)
    def message_inbox():
        g.sid, g.ctx = "CM02", {}
        if not k.may_open("CM02"): return k.refuse("Messages", code=403)
        q, show, page = list_args()
        k.fresh()
        with k.seen() as c:
            now = k.now(c)
            latest = {r["pid"]: r["at"] for r in newest(k, c)}
            # A doctor's message can be the only entry in a conversation.
            if k.may("follow-line") and k.may("message"):
                for r in c.execute("""select patient_id pid, max(body->>'made_at') at from record
                        where source='message' and body->'about'->>'kind' = %s group by patient_id""", (FROM_DR,)):
                    if r["at"]: latest[r["pid"]] = max(latest.get(r["pid"], ""), r["at"])
            names = people.names_of(c, latest)
            work, urgent = {}, {}
            for x in jobs(k, c, now):
                if x["pid"] in names and x["entry"] and not x["item"] and not x["over"]:
                    work.setdefault(x["pid"], []).append(x)
            for r in store.find(c, "emergency"):
                if r["patient"] in names and not r["body"].get("ended"):
                    urgent.setdefault(r["patient"], []).append(r)
            k.note(c, "read", "Message inbox", count=len(names))

        def assigned(pid):
            return any(x["mine"] for x in work.get(pid, ())) or any(
                (r["body"].get("has_her") or {}).get("person") == g.me["person_id"] for r in urgent.get(pid, ()))
        matches = {pid for pid, name in names.items() if q.casefold() in name.casefold() or q.casefold() in pid.casefold()}
        groups = {"": matches, "open": matches.intersection(work.keys() | urgent.keys()),
                  "mine": {pid for pid in matches if assigned(pid)}, "urgent": matches.intersection(urgent)}
        # Keep newer conversations first within the same priority and deadline.
        pids = sorted(groups[show], key=lambda pid: (latest[pid], pid), reverse=True)
        pids.sort(key=lambda pid: (pid not in urgent, pid not in work, (work[pid][0]["due"] or "9") if pid in work else "9"))
        pages = max(1, (len(pids) + PAGE_SIZE - 1) // PAGE_SIZE)
        page = min(page, pages)

        def follow_up(pid):
            parts = []
            for r in urgent.get(pid, ()):
                parts.append(d.link("Possible emergency · Review now", f"/emergencies/{quote(r['key'])}", cls="red"))
            if pid in work:
                x = work[pid][0]
                status = "Overdue" if x["late"] else "Needs follow-up"
                who = "Assigned to me" if x["mine"] else x["owner"] or f"Unassigned · {x['seat'] or 'Office'}"
                parts.append(d.sub(d.tag(status, "red" if x["late"] else "warn"), who + (f" · {left(x['due'], now)}" if x["due"] else "")))
                if len(work[pid]) > 1: parts.append(d.txt(many(len(work[pid]), "open request")))
            return d.stack(*parts) if parts else d.u("No open requests shown")

        filters = [d.btn(f"{label} ({len(groups[key])})", inbox_url(q, key), "on" if key == show else "",
                         aria_current="page" if key == show else None)
                   for key, label in (("", "All"), ("open", "Needs follow-up"), ("mine", "Assigned to me"))]
        if urgent:
            filters.append(d.btn(many(len(urgent), "possible emergency", "possible emergencies"), inbox_url(show="urgent"), "on" if show == "urgent" else "red"))
        explain = "Choose a conversation to review it. Opening it marks incoming messages as read." if k.may_write("communication-event") else "Choose a conversation to review it."
        controls = d.panel("Inbox", d.stack(d.txt(explain), search_box(q, show), d.flex(*filters)))
        rows = [[d.sub(names[pid], pid), when(latest[pid], now), follow_up(pid),
                 d.btn("Open conversation", inbox_url(q, show, page, pid), aria_label=f"Open conversation with {names[pid]}, {pid}")]
                for pid in pids[(page - 1) * PAGE_SIZE:page * PAGE_SIZE]]
        empty = "No conversations match. Clear the search or choose All." if q or show else "No conversations are available to you yet."
        contents = d.flush("Conversations", d.table(["Patient", "Latest message", "Follow-up", ""], rows, empty=empty, stacks=True), many(len(pids), "conversation"))
        pager = d.flex(d.btn("Previous", inbox_url(q, show, page - 1)) if page > 1 else "", f"Page {page} of {pages}",
                       d.btn("Next", inbox_url(q, show, page + 1)) if page < pages else "") if pages > 1 else ""
        requests = k.url("CM04")
        return k.desk("CM02", d.flow(controls, contents, pager), title="Messages", tabset=False,
                      actions=[d.btn("Callbacks and requests", requests)] if requests else [])

    # ---- CM02. One conversation

    def which(c, ctx):
        pid = ctx.get("patientId")
        return pid and {"patientId": pid}
    def talks(c, pid): return bool(c.execute("select writes_for('conversation', %s) y", (pid,)).fetchone()["y"]) and k.may_write("conversation")

    @k.screen("CM02", needs=["conversation"], path="/communications/inbox/<patientId>", find=which)
    def conversations(patientId): return show(patientId)

    def show(pid, draft=None, code=200):
        """The page, with what somebody was writing still in it."""
        k.fresh(); a = request.args; q, mine, n = a.get("q", "").strip()[:60], a.get("show") == "mine", min(int(a["n"]) if a.get("n", "").isdigit() else SHOW, 200)
        with k.seen() as c:
            p = patient(c, pid)
            if not p: return k.refuse("A conversation", None, 404)
            now = k.now(c); every = newest(k, c); J = jobs(k, c, now); names = people.names_of(c, {r["pid"] for r in every}); L = entries(k, c, pid); token = line.seq(c, pid); may = talks(c, pid); sos = {r["key"]: r["body"] for r in store.find(c, "emergency")}
            if k.may_write("communication-event"):          # what the patient's own page calls "Read" is a person at the agency opening the message, and who it was
                seen_ = {e["body"]["thread"] for e in store.find(c, "communication-event", pid) if e["body"]["stage"] == "acknowledged"}
                for e in L:
                    if not e["own"] and e.get("x") and e["key"] not in seen_: line.event(c, e["key"], "acknowledged", dict(says="Opened in the inbox"), pid, who=g.me["name"], to="the agency", channel=e["way"], ties=dict(employee=g.me["person_id"]))
            near = sorted((r["body"] for r in store.worked(c, "visit-yes", pid)), key=lambda b: (b["date"], b["start"] or "")) if k.may("visit-yes") else []; V = [b for b in near if b["status"] == "scheduled" and b["date"] >= f"{now:%Y-%m-%d}"]; k.note(c, "read", "A conversation", pid); crew = k.names(c)
        st = line.as_faith(k.s, pid); h = helper_of(st); work = {}; [work.setdefault(x["pid"], []).append(x) for x in J if not x["over"]]; mine_ = {x["pid"] for x in J if x["mine"] and not x["over"]}; danger = {b["tried_and_left"]["entry"]: (key, b) for key, b in sos.items()}; hot = {str(b["tried_and_left"]["entry"]) for b in sos.values() if not b.get("ended")}
        Q = lambda to=pid, **o: f"/communications/inbox/{to}" + (("?" + s) if (s := urlencode({x: y for x, y in {"q": q, "show": "mine" if mine else "", "n": n if n != SHOW else "", **o}.items() if y})) else "")
        # the list
        rows = [r for r in every if (not mine or r["pid"] in mine_) and (not q or q.lower() in names.get(r["pid"], "").lower() or q.lower() == r["pid"].lower())]; cut = rows[:n]
        if pid not in {r["pid"] for r in cut} and not q and not mine: this = [r for r in every if r["pid"] == pid]; cut = this + cut[:n - len(this)]
        def card(r):
            b = r["body"]; new = r["source"] == "conversation"; w = work.get(r["pid"], []); x = w[0] if w else None; red = any(e in hot for e in [r["key"], *[z["entry"] for z in w]]); t = b.get("words") if new else b.get("text"); ab = b.get("about") or {}
            t = "Held back from you" if r["source"] == "held back" else ("Called. They picked up" if b.get("reached_phone_at") else "Called. Nobody picked up") if new and ab.get("way") == "voice" and not t else t; who_ = f"{first_((b['from_whom'] or {}).get('name'))}: " if new and (ab.get("direction") == "Out" or (b["from_whom"] or {}).get("who") == "helper") else ""
            return el("a", el("span", el("b", names.get(r["pid"], r["pid"])), el("span", who_ + str(t), cls="small muted cut"), el("span", "Could be an emergency" if red else f"{owner(x)} · {left(x['due'], now) if x['due'] else 'no time on it'}", cls="small cut " + ("red" if red else tone(x))) if x or red else ""), el("time", when(r["at"], now), cls="red" if red else tone(x) if x else "muted"), cls="cm-card" + (" on" if r["pid"] == pid else ""), href=Q(r["pid"], come=1), aria_current="true" if r["pid"] == pid else None)
        find = search_box(q, "mine" if mine else "")
        inbox = d.panel("Inbox", d.stack(find, *[card(r) for r in cut], d.txt("Nobody by that name has a conversation you can open." if q else "Nothing in here is assigned to you right now.") if not cut else "", d.link(f"Show more. {len(rows) - n} older", Q(n=n + 20), cls="cyan small") if len(rows) > n else ""), many(len(rows), "thread"))
        # what was said
        by = {x["key"]: x for x in J}; pick = lambda x: x["rights"] and f"/admin/rights/{quote(x['key'])}" or (f"/workflows/runs/{quote(x['key'])}" if k.may_open("WF05") else f"/communications/requests?pick={quote(x['key'])}")
        def goes(e, p):
            """Where one piece of a message went, and where that stands now (HH-595)."""
            if p["kind"] == "emergency": key, b = danger.get(e["key"], (None, None)); return el("a", f"Could be an emergency. {b['has_her']['name'] + ' has it' if b.get('has_her') else 'Nobody has it yet'}", href=f"/emergencies/{quote(key)}", cls="small red") if b else ""
            whose = [first_(crew.get(v["staff"])) + "'s visit" for y in p.get("visits") or [] for v in near if v["visit"] == y["visit"]]; x = by.get(p.get("job")); w = p["name"] + (f": {' and '.join(whose)}" if whose else "") + ". "          # one text can ask about several visits, so each answer says whose it is
            if x: return el("a", w + (f"Over. {x['ended']['says']}, {stamp(x['ended']['at'])}" if x["over"] and x["ended"] else "Over" if x["over"] else x["done"]["says"] + ". Still open" if x["waiting"] and x["done"] else has(x, now)), href=pick(x), cls="small " + tone(x))
            v, y = next(((v, y) for v in near for y in v["answers"] if p.get("yes") and y["key"] == p["yes"]), (None, None))
            return el("span", f"Yes to {first_(crew.get(v['staff'])) + chr(39) + 's visit, ' if whose else ''}{long_day(v['date'])}, version {y['version']} · {words.low(STATES[v['state']]['name'])}" if v else w + (f"With {SEEN.get(p['seat'], words.low(p['seat']))}" if p.get("job") else "Written down for that visit" if p.get("yes") else "No question was waiting for it, so no visit is marked" if p["kind"] in ("yes", "no") else p.get("why") or p["happens"]), cls="small mint" if p.get("yes") else "small muted")
        def bubble(e):
            x, old = e.get("x"), e.get("old"); foot = f"{e['name']} · {said_at(e['at'], now)}" if e["at"] else f"{e['name']} · not sent"
            if old: return d.wrap("said" + (" own" if e["own"] else ""), el("span", e["words"]), d.wrap("small muted", f"{e['name']} · {said_at(e['at'], now)} · {old['way'].lower()}, before FAITH")), d.wrap("small muted", f"Then, on file: {quoted(old['answer'] if old['answer'][-1] in '.?!' else old['answer'] + '.')}" + (" The old record stops there." if e is stops else "") if old.get("answer") else "Nothing on file says what came of it.")
            if e.get("doctor"):
                if not k.may("follow-line"): return (d.wrap("small muted", "Something here is for the nurse. Ask the patient care manager if you need to know."),)
                y = by.get((e["doctor"]["about"] or {}).get("job")); return d.wrap("said", el("span", e["words"]), d.wrap("small muted", foot)), el("a", f"A message, not an order. {has(y, now) if y and not y['over'] else 'A nurse looked at it'}", href=pick(y), cls="small violet") if y else ""
            if e.get("hush"): return (d.wrap("small muted", f"{said_at(e['at'], now)}. Something said here is held back from you. Ask {boss(pid)} if you need to know."),)
            if e["own"]:
                b = x["about"]; held = b.get("held") or {}
                state = ("They picked up" if x.get("reached_phone_at") else "Nobody picked up") if b.get("way") == "voice" else "Reached the phone" if x.get("reached_phone_at") else "Sent. No word that it got there" if e["at"] else {"drop": "Won't go", "person": "Won't go", "change": "Won't go"}.get(held.get("did"), "Waiting to go")
                return d.wrap("said own", el("span", e["words"] or "Called from the agency's number."), d.wrap("small muted", foot)), d.wrap("small right " + ("muted" if x.get("reached_phone_at") else "warn"), state + (f". {held['why']}" if held.get("why") and not e["at"] else ""))
            return d.wrap("said", el("span", e["words"]), d.wrap("small muted", foot + (f" · {WAY.get(e['way'], 'Signed in').lower()}" if e["way"] != "text" else ""))), *[goes(e, p) for p in x.get("read_as") or []]
        ready = next((x["x"] for x in reversed(L) if x.get("x") and x["own"] and not x["at"] and x["x"]["about"].get("answers") and (x["x"]["about"].get("held") or {}).get("did") not in ("drop", "person", "change")), None); said = [x for x in L if not (ready and x["key"] == ready["key"])]; shown = said if a.get("all") else said[-FEW:]; stops = next((x for x in reversed(said) if x.get("old")), None); came = next((x for x in reversed(L) if x.get("x") and not x["own"]), None); heard = next((x for x in reversed(L) if not x["own"] and not x.get("doctor")), None); how_ = heard and (heard["old"]["way"].lower() if heard.get("old") else {"text": "text", "voice": "phone"}.get(heard["way"])); helped = bool(came) and (came["x"]["from_whom"] or {}).get("who") == "helper"
        to = (draft or {}).get("to") or ("helper" if helped and h and h["hears"] else "patient"); name = h["name"] if to == "helper" and h else p["name"]; nick = first_(name)
        box = d.txt("Your job can read this and not write back.") if not may else write(pid, p, st, h, to, nick, draft, ready, token, [x for x in work.get(pid, []) if not x["item"] and not x["rights"]], now)
        mid = d.panel(name, d.stack(d.between(d.tag("Nothing from them yet" if not heard else f"Reply by {how_}" if how_ else "Signed-in reply", "mint" if heard else "mute"), d.txt(when(said[-1]["at"], now) if said and said[-1]["at"] else "")), d.link(f"Earlier: {many(len(said) - FEW, 'more message', 'more messages')}", Q(all=1), cls="cyan small") if len(said) > len(shown) else "", *[j(*bubble(x)) for x in shown], d.txt("Nobody has written to this patient, or heard from them, since FAITH started.") if not said else "", box, d.txt(f"Agency number {line.PHONE}, on the practice line · nobody's own number shows")), "Helper" if to == "helper" else "Patient")
        # who they are, and what's open
        text = m.STATE[st["state"]]; scope = d.panel("Recipient scope", d.stack(d.sub(p["name"], f"{pid} · patient"), d.rows([("Relationship", h["tie"].capitalize() if to == "helper" else "The patient"), ("Permission", d.tag(h["hears"], "cyan") if to == "helper" else d.tag(*(("Calls only", "warn") if st["kind"] == "Landline" and st["state"] not in ("ended", "wrong number") else (f"Texts: {text[0].lower()}", text[2] or "mute")))), ("Phone", last4(h["number"] if to == "helper" else st["number"])), ("Language", st["language"] + (", with an interpreter" if st["interpreter"] else ""))]),
            d.note("Visits only", "Leave out care and money. FAITH checks what they may hear again when you send it.") if to == "helper" and h["hears"] != "Everything" else d.note("Texts aren't private", "No medicine, result, reason for a visit or money. Those are said on a call."), d.txt(f"{h['name']}, {h['tie']}, may hear: {words.low(h['hears'] or 'nothing')}") if h and to != "helper" else "", d.link("What each number is allowed", k.url("CM03", patientId=pid), cls="cyan small") if k.url("CM03", patientId=pid) else ""))
        open_ = work.get(pid, []); v = V[0] if V else None; first = open_[0] if open_ else None
        link = d.panel("Linked work", d.stack(d.sub(f"{long_day(v['date'])} · {DISCIPLINE.get(v['discipline'], 'visit')}", STATES[v["state"]]["name"] + (f" · by {said_at(v['act_by'], now)}" if v["act_by"] and v["who"] else "")) if v else d.sub("No visit in the week ahead", "Nothing is on the schedule") if k.may("visit-yes") else "", *[el("a", el("b", x["name"]), el("span", has(x, now), cls="small " + tone(x)), href=pick(x), cls="cm-job") for x in open_[:4]], d.txt(f"And {len(open_) - 4} more") if len(open_) > 4 else "",
            d.between(d.btn("View visit", f"/communications/visits?day=all&pick={v['visit']}") if v and k.url("CM01") else "", d.btn("Assign", f"/communications/requests?pick={quote(first['key'])}") if first and not first["item"] and k.may_open("CM04") else "")), f"{len(open_)} open")
        return k.desk("CM02", d.wrap("columns", inbox, el("div", mid, data_come_here=True if a.get("come") and not draft else None), d.flow(scope, link)), ctx=dict(patientId=pid), actions=[d.btn("Back to inbox", inbox_url(*list_args())), d.btn("Assigned to me", inbox_url(q, "" if mine else "mine"), "on" if mine else "", aria_pressed="true" if mine else "false"), d.btn("Doctor's office wrote", open="doctor") if may and k.may_write("message") and k.may_write("promise") and k.may("follow-line") else "", el("button", "Review reply", cls="btn primary", type="submit", form="reply") if may else ""], dialogs=[doctor_box(pid)] if may and k.may("follow-line") else [], code=code)

    def boss(pid): return line.boss(k.s, pid)

    def write(pid, p, st, h, to, nick, draft, ready, token, open_, now):
        """The box a person writes in, and after 'Check recipient' what would really go, to whom, and why not when it can't."""
        at = f"/communications/inbox/{pid}"; t = draft["words"] if draft else ready["words"] if ready else ""; whom = [("patient", f"{p['name']}, the patient")] + ([("helper", f"{h['name']}, {h['tie']}")] if h and h["hears"] and h["number"] else []); hit = next((x["key"] for x in open_ if ready and x["entry"] == ready["about"].get("answers")), next((x["key"] for x in reversed(open_) if x["kind"] in ANSWERED), ""))
        ask = post(at, d.stack(el("label", el("span", f"Reply to {nick} · draft", cls="small muted"), el("textarea", t, name="words", rows=2, required=True, maxlength=450, placeholder="Your own words", autofocus=True if draft and draft.get("no") else None), cls="ask"), d.txt("This answer comes from the list. Nobody has approved the words yet, so read them first.") if ready and t == ready["words"] else "",
            d.grid(len(two), *two) if (two := ([d.say("to", "Who gets it", options=whom, value=to)] if len(whom) > 1 else []) + ([d.say("job", "What it answers", options=[("", "Nothing that's open"), *[(x["key"], x["name"]) for x in open_]], value=draft["job"] if draft else hit)] if open_ else [])) else "", "" if len(whom) > 1 else hidden(to="patient"), hidden(seen=draft["seen"] if draft else token), d.wrap("flex", d.btn("Call instead", open="call"), el("button", "Check recipient", cls="btn"), style="justify-content:flex-end")), id="reply", cls="asks")
        out = [ask]
        if draft and draft.get("no"): out = [el("div", d.note(*draft["no"], "warn"), style="margin-bottom:14px"), ask]
        elif draft: out.append(d.wrap("cm-check", d.stack(d.sub(f"To {draft['name']}", f"{last4(draft['number'])} · {many(m.letters(draft['words']), 'text')} · from {line.PHONE}"), el("p", quoted(draft["words"])), d.txt(draft["wait"], "small warn") if draft.get("wait") else "", post(at + "/send", hidden(words=draft["words"], to=draft["to"], job=draft["job"], seen=draft["seen"]), el("button", "Send it", cls="btn primary"))), tabindex="-1", autofocus=True))
        return j(d.well(*out), d.dialog("call", f"Call {p['first']}", d.stack(d.txt(f"The call comes from {line.PHONE}, so your own number never shows. FAITH writes down that you called, when, and whether they picked up. It doesn't listen."), post(at + "/call", hidden(n=token), el("button", "Call now", cls="btn primary")))))

    def doctor_box(pid):
        with line.as_line(k.s) as c: l = [r["body"].get("prescriber") for r in store.find(c, "orders", pid)]
        with k.seen() as c: N = k.names(c)
        return d.dialog("doctor", "What did the doctor's office write?", d.form(f"/communications/inbox/{pid}/doctor", d.say("who", "Who it's from", options=[(x, N.get(x, x)) for x in dict.fromkeys(reversed(l)) if x] + [("", "Somebody else at the office")]), d.say("how", "How it came", options=["Text", "Fax", "Email", "Portal"]), d.say("words", "Their words, exactly", rows=3, need=True), d.note("It stays a message", "It goes to the nurse as a question. It isn't an order until the nurse has talked with the doctor, read it back and signed for it."), save="Give it to the nurse"))

    def look_over(c, pid, t, to, job, now):
        """Everything that's checked, before somebody sees the draft and again when they send it. Returns the draft with why not, when there's a why not."""
        st = line.as_faith(k.s, pid); h = helper_of(st); out = dict(words=t, to=to, job=job, name=h["name"] if to == "helper" and h else f"{st['first']} {st['last']}", number=h["number"] if to == "helper" and h else st["number"])
        if to == "helper" and not (h and h["hears"] and h["number"]): return dict(out, to="patient", no=("The helper can't get this", "The patient hasn't said they may hear about visits, or there's no number for them."))
        with line.as_line(k.s) as f:
            no = cant_text(t, to, h, [r["body"]["medicine"] for r in store.find(f, "medicines", pid)]); talk = line.talk(f, pid); came = [x for x in talk if x["about"]["direction"] == "In"]; about = dict(kind="reply", group="Answer" if came and now - datetime.fromisoformat(came[-1]["sent_at"]) < timedelta(days=3) else "Routine", action=None, direction="Out", asks="?" in t, still_true=[], approved_by=None, answers=came[-1]["key"] if came else None, job=job or None, worth_until=line.iso(now + timedelta(days=1)), way="text"); did, why = m.last_check(about, now, line.facts(f, pid, about, now, st))
        if not no and st["kind"] == "Landline" and to == "patient": no = ("That's a landline", "A text can't land there. Call instead.")
        if not no and did in ("drop", "person", "change"): no = ("This can't go by text", f"{why}. Call instead.")
        return dict(out, about=about, no=no, wait=f"It'll be written down and won't go yet. {why}." if did == "hold" else None)

    @k.change("/communications/inbox/<thread>", writes=["conversation", "communication-event"])
    def check_the_recipient(thread):
        t, to, job = typed("words"), "helper" if request.form.get("to") == "helper" else "patient", typed("job", 80); g.sid, g.ctx = "CM02", dict(patientId=thread)
        with k.seen() as c:
            if not patient(c, thread): return k.refuse("A conversation", None, 404)
            if not talks(c, thread): return k.refuse("Write to this patient", thread)
            draft = dict(look_over(c, thread, t, to, job, k.now(c)), seen=typed("seen", 12)) if t else dict(words="", to=to, job=job, seen=typed("seen", 12), no=("There's nothing written yet", "Write what you want to say first."))
        return show(thread, draft)

    @k.change("/communications/inbox/<thread>/send", writes=["conversation", "communication-event"])
    def send_reply(thread):
        """The words as they were checked, checked again. One press sends one text, whoever pressed first."""
        t, to, job, seen = typed("words"), "helper" if request.form.get("to") == "helper" else "patient", typed("job", 80), typed("seen", 12); g.sid, g.ctx = "CM02", dict(patientId=thread)
        with k.seen() as c:
            p = patient(c, thread)
            if not p: return k.refuse("A conversation", None, 404)
            if not talks(c, thread): return k.refuse("Write to this patient", thread)
            line.lock(c, "line " + thread); now = k.now(c); draft = dict(look_over(c, thread, t, to, job, now), seen=seen); token = str(line.seq(c, thread)); talk = line.talk(c, thread)
            if seen != token:
                last = max(talk, key=lambda x: (x["about"].get("seq") or 0, str(x.get("sent_at") or "")), default=None); own = next((x for x in reversed(talk) if x["about"]["direction"] == "Out" and x.get("words") == t and x["from_whom"].get("person") == g.me["person_id"]), None)
                if own and now - datetime.fromisoformat(own["sent_at"] or line.iso(now)) < timedelta(minutes=10): return k.back("That's already sent. It went once.", f"/communications/inbox/{thread}")
                if last and (last["about"].get("seq") or 0) < (int(seen) if seen.isdigit() else 0): last = None          # nothing they can read came in
                draft.update(seen=token, no=(f"{(last['from_whom'] or {}).get('name') or 'Somebody'} {'wrote' if last['about']['direction'] == 'In' else 'answered'} while this page was open" if last else "Something changed while this page was open", "Read that first. Your words are still here."))
            if not t: draft["no"] = ("There's nothing written yet", "Write what you want to say first.")
            if draft.get("no"): c.rollback(); return show(thread, draft)
            old = next((x for x in talk if x["about"]["direction"] == "Out" and not x.get("sent_at") and x["about"].get("answers") and (x["about"].get("held") or {}).get("did") not in ("drop", "person", "change")), None)
            if old and old.get("words") == t and to == "patient": key = old["key"]          # the answer from the list, as it was written
            else:
                key, _ = line.queue(k.s, c, thread, "reply", t, dict(draft["about"], key=store.new_key("OUT", thread)), g.me["person_id"], g.me["name"], to)
                if old: line.upd(c, "conversation", old["key"], dict(about={**old["about"], "held": dict(did="drop", why=f"{g.me['name']} wrote their own answer", at=line.iso(now))}), "Somebody wrote their own answer")
            b = store.get(c, "promise", job) if job else None
            if b and b["owed_to"]["patient"] == thread and (b.get("problem") or {}).get("kind") in ANSWERED and key not in (b.get("tied_to") or []): line.upd(c, "promise", job, dict(tied_to=(b.get("tied_to") or []) + [key]), "Answered a question")
            k.note(c, "changed", "Wrote to a patient", thread, message=key)
        with k.seen() as c: did, why = line.go(k.s, c, key, g.me["person_id"]); landed = (store.get(c, "conversation", key) or {}).get("reached_phone_at")
        return k.back({"sent": f"Sent to {first_(draft['name'])}. It reached the phone, and nobody can say it's been read." if landed else "Sent. The phone company hasn't said it got there.", "hold": f"Written down. It hasn't gone yet: {words.low(why or '')}."}.get(did, f"It didn't go. {why}"), f"/communications/inbox/{thread}")

    @k.change("/communications/inbox/<thread>/call", writes=["conversation", "communication-event"])
    def call_the_patient(thread):
        n = typed("n", 12)
        try:
            with k.seen() as c:
                if not patient(c, thread): return k.refuse("A conversation", None, 404)
                if not talks(c, thread): return k.refuse("Call this patient", thread)
                line.lock(c, "line " + thread)
                if n != str(line.seq(c, thread)): raise line.Not("Something came in or went out while this page was open. Look at that first, then call.")
                said = ring(c, thread, f"CALL-{thread}-{n}", {})
        except line.Not as e: return k.back(str(e))
        return k.back(said)

    @k.change("/communications/inbox/<thread>/doctor", writes=["message", "promise"])
    def doctor_wrote(thread):
        """What a doctor's office wrote stays a message and becomes a question for the nurse. Nothing here can make an order (HH-616)."""
        t, how, who = typed("words", 1000), typed("how", 10), typed("who", 40)
        if not t: return k.back("Write down their words first.", box="words")
        with k.seen() as c:
            p = patient(c, thread)
            if not p: return k.refuse("A conversation", None, 404)
            if not talks(c, thread): return k.refuse("A message about this patient", thread)
            line.lock(c, "line " + thread); now = k.now(c); name = k.names(c).get(who) or "The doctor's office"; same = next((r for r in store.find(c, "message", thread) if (r["body"].get("about") or {}).get("kind") == FROM_DR and r["body"]["words"] == t), None)
            if same: return k.back("That one is already here. The nurse has it once.")
            with line.as_line(k.s) as f: nurse = line.nurse_of(f, thread)
            key = store.new_key("message", thread); job = line.job(c, thread, "Ask the doctor about what they wrote", "Nurse", "reply-now", key, t, person=nurse, kind="doctor wrote", problem=dict(patient=thread, kind="doctor wrote", name="A message from the doctor"), what_done="The nurse talked with the doctor's office. An order needs its own page", why="A doctor's office wrote")
            store.put(c, "message", key, dict(message_id=key, about=dict(kind=FROM_DR, patient=thread, job=job, came_by=how, sent_by=g.me["person_id"], sent_by_name=name), to=dict(person=nurse and nurse["person"], seat="Nurse", name=nurse and nurse["name"]), why_them="The nurse on the case", words=t, made_at=line.iso(now), delivered_at=line.iso(now)), thread, why="A doctor's office wrote"); k.note(c, "changed", "Wrote down a message from a doctor's office", thread)
        return k.back(f"Written down as a message. {nurse['name'] if nurse else 'The nurse'} has the question. Nothing about the care changed.")

    # ---- CM03. What each number and person is allowed

    def whose(c, ctx): r = c.execute("select record_key k from worked_out where source = 'line-now' order by (record_key = %s) desc, record_key limit 1", (ctx.get("patientId") or g.me.get("last_patient") or "",)).fetchone(); return r and {"patientId": r["k"]}
    def story(f, pid, talk):
        """What happened to this patient's line, oldest first, each from the record it's in."""
        out, had = [], {}
        for r in store.history(f, "patients", pid):
            b = {x: v for x, v in r["body"].items() if x in ("phone", "phone_kind", "texting") and v != had.get(x)}
            if b: out.append((r["known_at"], "Registered" if not had else "Registration changed", ". ".join(x for x in (f"{last4(b['phone'])}, {str(b.get('phone_kind') or had.get('phone_kind') or 'kind not known').lower()}" if "phone" in b else f"Now {b['phone_kind'].lower()}" if b.get("phone_kind") else "", {"Yes": "Said yes to texts", "Asked to stop": "Asked for texts to stop"}.get(b["texting"], "Hasn't been asked about texts") if "texting" in b else "") if x), "cyan")); had.update(b)
        for r in store.find(f, "phone-number-checks", pid): b = r["body"]; out.append((datetime.fromisoformat(str(b["checked"])), "The phone company checked it", "It may be somebody else's now" if b.get("changed_hands") else f"{b['kind']}. Same owner", "red" if b.get("changed_hands") else "cyan"))
        for x in talk:
            if x["about"].get("kind") == "sign-up" and x.get("sent_at"): out.append((datetime.fromisoformat(x["sent_at"]), "Asked about texts", f"{x['from_whom']['name']} sent it. " + ("It reached the phone" if x.get("reached_phone_at") else "No word that it got there"), "violet"))
        for r in store.history(f, "contact", f"contact-{pid}"):
            b = r["body"]; s = b.get("state"); w = (b.get("stopped") or {}).get("words") or (b.get("how_they_agreed") or {}).get("said")
            if s and s != "asked": out.append((r["known_at"], {"on": "Yes to texts", "stopped": "Texts stopped", "paused": "Texts paused", "wrong number": "Wrong number", "ended": "Ended"}.get(s, s), f"{quoted(w)}. {r['name'] if r['name'] and not str(r['name']).startswith('FAITH') else 'From their phone or their page'}" if w else "", {"on": "mint"}.get(s, "warn")))
        for r in store.history(f, "contact", f"contact-{pid}-helper"):
            b = r["body"]; w = (b.get("stopped") or {}).get("words")
            if b.get("state"): out.append((r["known_at"], "The helper's access ended" if b["state"] == "ended" else "A helper was named", quoted(w) if w else str(b.get("reaches") or ""), "warn" if b["state"] == "ended" else "cyan"))
        return sorted(out, key=lambda x: x[0])
    def cant_ask(st, sent):
        """Why nobody can send the sign-up now, or None. A patient who stopped is never asked again by the agency (HH-543)."""
        return "They already said yes to texts." if st["state"] == "on" else "They stopped the texts. Only they can turn them back on." if st["state"] == "stopped" else f"{m.STATE[st['state']][1]}." if st["state"] in ("wrong number", "ended", "paused") else "It's a landline, so people call." if st["kind"] == "Landline" else f"Nobody has translated these words into {st['language']}. Somebody asks with an interpreter on the line." if st["language"] != "English" or st["interpreter"] else f"Already asked on {stamp(sent['sent_at'])}. Nobody asks twice." if sent or st["state"] == "asked" else None

    @k.screen("CM03", needs=["contact", "line-now"], path="/communications/permissions/<patientId>", find=whose)
    def permissions(patientId):
        k.fresh(); pid = patientId
        with k.seen() as c:
            p = patient(c, pid); w = store.worked(c, "line-now", key=pid)
            if not p or not w: return k.refuse("Contact permissions", None, 404)
            now, b = k.now(c), w[0]["body"]; may = c.execute("select writes_for('contact', %s) y", (pid,)).fetchone()["y"]; gives = c.execute("select writes_for('promise', %s) y", (pid,)).fetchone()["y"] and k.may_write("promise"); pages = {r["role"] for r in c.execute("select p.role from person p join care_team t on t.staff_id = p.person_id where p.kind = 'family' and p.active and t.patient_id = %s", (pid,))}; k.note(c, "read", "Contact permissions", pid)
        with line.as_line(k.s) as f: st = line.standing(f, pid, now); talk = line.talk(f, pid); past = story(f, pid, talk); who = finders(f, pid, p["branch"]); given = {s: g_["has_it"]["name"] for s in who if (g_ := store.get(f, "promise", f"PROFILE-{pid}-{s}")) and g_["state"] not in ("proved", "let go")}
        h = helper_of(st); own = st["contact"]; sent = next((x for x in reversed(talk) if x["about"].get("kind") == "sign-up" and x.get("sent_at")), None); off = cant_ask(st, sent) or (None if may else "Your job can read this and not change it."); words_, _ = line.compose(k.s, st, "sign-up", now); text = ("Calls only", "warn") if st["kind"] == "Landline" and st["state"] not in ("ended", "wrong number") else (m.STATE[st["state"]][0], m.STATE[st["state"]][2] or "mute"); alive = st["state"] != "ended"; eight = {x["name"]: x for x in b["eight"]}
        back = own.get("stopped") or {}; source = f"{quoted(back['words'])}, {stamp(back['at'])}" if back and st["state"] != "on" else f"{(own.get('confirmed_at') or {}).get('how')}, {stamp((own.get('confirmed_at') or {}).get('at'))}" if own.get("confirmed_at") else f"The phone company's check, {stamp(b['checked'])}" if st["moved"] else "Registration, with no date on file" if p.get("texting") in ("Yes", "Asked to stop") else "Nobody has asked them"
        main = d.panel("Patient line", d.stack(d.between(d.sub(f"{p['name']} · {pid}", f"Number ending {str(st['number'] or '')[-4:]}. " + (f"The phone company checked it {stamp(b['checked'])}" if b["checked"] else "Nobody has checked it") if st["number"] else "No number on file"), d.tag(*text)),
            d.grid(2, d.field("How they like to be reached", eight["How they like to be reached"]["says"]), d.field("Language", eight["Language"]["says"])), d.field("What they said yes to", eight["What they said yes to"]["says"]),
            d.well(d.wrap("cap muted", "What the first text says"), el("p", words_, style="margin-top:12px"), d.flex(d.txt("Nobody has approved these words yet."), el("button", "What FAITH may not send by itself", cls="cm-link small cyan", type="button", data_open="never"), style="flex-wrap:wrap;gap:4px 12px")), d.note("A yes is only about texts", "It doesn't open their record, and it doesn't let anybody else hear about them.")), f"{text[0]}, from {'the patient' if own.get('confirmed_at') or back else 'the phone company' if st['moved'] or st['kind'] == 'Landline' else 'registration'}")
        warn = d.note("This number may be somebody else's", f"Nothing goes to it. {who.get('Intake coordinator') or 'Intake'} finds out whose it is, and a helper can still be called.", "red") if st["state"] == "wrong number" else d.note("“Wrong number” stops it, any way they say it", f"Nothing more goes out the same minute, and {who.get('Intake coordinator') or 'intake'} finds out whose it is. STOP works the same way, in their own words.", "warn")
        table = d.flush("What has to be known", d.table(["What", "On file", "Where it stands"], [[x["name"], str(x["says"]).replace(str(b["number"]), last4(b["number"])), d.tag("Settled", "mint") if x["good"] else d.sub(d.tag("Not settled", "warn"), f"{given[x['who']]} has it" if x["who"] in given else f"For {who.get(x['who']) or words.low(x['who'] or 'intake')}")] for x in b["eight"]], stacks=True), d.do("Ask them to find out", f"/communications/permissions/{pid}/find-out", off=None if gives else "Your job can't give this to somebody.") if [x for x in b["eight"] if not x["good"] and x["who"] not in given] else f"{len([x for x in b['eight'] if x['good']])} of 8 settled")
        chain = lambda l: j(step(t.strftime("%b %-d") if t.date() != now.date() else hour(t.isoformat()), head, under, tone_, 74) for t, head, under, tone_ in l); allow = lambda name, src, *tag: d.row(d.sub(name, src), d.tag(*tag))
        side = d.stack(d.panel("Contact history", chain(past[-4:]) if past else d.txt("Nothing on file yet."), many(len(past), "entry", "entries")), d.panel("Each one is its own yes", d.stack(j(allow("Phone calls", "The record is closed" if not alive else "Nobody calls it until somebody knows whose it is" if st["state"] == "wrong number" else "A person can always call. STOP never touches it", *(("Allowed", "mint") if alive and st["state"] != "wrong number" else ("Not now", "red"))), allow("Texts", source, *text), allow("Their own pages", "Signed in, from the chart's invitation", *(("Open", "mint") if "Patient" in pages else ("Not set up", "mute"))), allow(f"{h['name']}, {h['tie']}" if h else "Somebody who helps", (f"{(h['came'] or {}).get('by') or 'The chart'}, {stamp((h['came'] or {}).get('at'))}" if isinstance(h["came"], dict) else str(h["came"] or "")) if h else f"{p['helper']} is listed, and nobody has asked what they may hear" if p.get("helper") not in (None, "", "None") else "Nobody is named", *((h["hears"], "cyan") if h and h["hears"] else ("Nothing", "mute")))),
            d.btn("Review contact settings", f"/admin/rights/{pid}", style="width:100%") if k.may_open("AD08") else "")), style="gap:18px")
        never = d.dialog("never", "What FAITH may not send by itself", d.stack(d.txt("Each of these waits for a person to press send. No clinician and no lawyer has approved the words, and nobody can turn that off here."), d.flush("", d.table(["The words", "What they're for", "Approved"], [[r["words"], PURPOSES[r["action"]], d.tag("No", "warn")] for r in m.approved_words().values() if r["action"] in PURPOSES], stacks=True))))
        invite = d.dialog("invite", "The first text", d.stack(d.sub(f"To {p['name']}", f"{last4(st['number'])} · {many(m.letters(words_), 'text')} · from {line.PHONE}, on the practice line"), d.well(el("p", words_)), d.note("Nobody has approved these words yet", "A person sends this one. FAITH never does by itself.", "warn"), d.txt("YES turns the texts on. STOP, or words that mean it, turns them off. No app, no account and no password."), d.do("Send it", f"/communications/permissions/{pid}/invite", "primary", off=off), d.txt(off) if off else ""))
        return k.desk("CM03", d.cols(1.65, 1, d.flow(main, warn, table), side), ctx=dict(patientId=pid), actions=[d.btn("View history", open="history"), d.btn("Preview invitation", open="invite", tone="primary")], dialogs=[d.dialog("history", "Everything about this line", chain(past)), invite, never])

    PURPOSES = {"ACT-61": "Signing up", "ACT-62": "Asking about a visit", "ACT-63": "A visit that moved", "ACT-64": "Offering times", "ACT-65": "Supplies", "ACT-66": "Refills", "ACT-67": "Checking in after a visit", "ACT-68": "Answering a simple question", "ACT-69": "Taking an answer in", "ACT-70": "The office is closed", "ACT-71": "Stopping"}
    def finders(f, pid, branch):
        """Who finds out each thing, by name. Before a nurse has the patient, the care manager does."""
        n = {r["role"]: r["name"] for r in f.execute("select distinct on (role) role, name from person where active and kind = 'person' and role in ('Intake coordinator', 'Scheduler', 'Patient care manager') and branch = %s order by role, person_id", (branch,))}; v = line.nurse_of(f, pid); n["Nurse"] = v and v["name"] or n.get("Patient care manager"); return {a: b for a, b in n.items() if b}

    @k.change("/communications/permissions/<pid>/invite", writes=["contact", "conversation", "communication-event"])
    def invite_to_texts(pid):
        try:
            with k.seen() as c:
                if not patient(c, pid) or not c.execute("select writes_for('contact', %s) y", (pid,)).fetchone()["y"]: return k.refuse("Ask this patient about texts", pid)
                k.note(c, "changed", "Asked a patient about texts", pid)
            with line.as_line(k.s, g.me["person_id"]) as c:
                line.lock(c, "line " + pid); now = line.now_of(c); st = line.standing(c, pid, now); sent = next((x for x in line.talk(c, pid) if x["about"].get("kind") == "sign-up" and x.get("sent_at")), None)
                if why := cant_ask(st, sent): raise line.Not(why)
                w, about = line.compose(k.s, st, "sign-up", now); key, _ = line.queue(k.s, c, pid, "sign-up", w, about, g.me["person_id"], g.me["name"])
            with line.as_line(k.s, g.me["person_id"]) as c:
                line.lock(c, "line " + pid); did, why = line.go(k.s, c, key, g.me["person_id"])
                if did == "sent" and line.standing(c, pid)["state"] == "not asked": store.put(c, "contact", f"contact-{pid}", dict(contact_id=f"contact-{pid}", reaches=f"{st['first']} {st['last']}", number=dict(number=st["number"], kind=st["kind"]), state="asked"), pid, why="Asked about texts")
        except line.Not as e: return k.back(str(e))
        return k.back("Asked once. Nothing else goes out until they say yes." if did == "sent" else f"It didn't go. {why}")

    @k.change("/communications/permissions/<pid>/find-out", writes="promise")
    def find_out(pid):
        """Each thing nobody has settled goes to somebody by name (HH-542)."""
        k.fresh(); told = []
        with k.seen() as c:
            p = patient(c, pid); w = store.worked(c, "line-now", key=pid)
            if not p or not w: return k.refuse("Contact permissions", None, 404)
            if not c.execute("select writes_for('promise', %s) y", (pid,)).fetchone()["y"]: return k.refuse("Give this patient's contact page to somebody", pid)
            k.note(c, "changed", "Gave out what's missing on a contact page", pid)
        with line.as_line(k.s, g.me["person_id"]) as c:
            line.lock(c, "profile " + pid); who = finders(c, pid, p["branch"]); ids = {r["name"]: r["person_id"] for r in c.execute("select name, person_id from person where active and name = any(%s)", (list(who.values()),))}; need = {}
            for x in w[0]["body"]["eight"]:
                if not x["good"]: need.setdefault(x["who"], []).append(x["name"])
            for seat, l in need.items():
                key = f"PROFILE-{pid}-{seat}"
                if store.get(c, "promise", key): continue
                name = who.get(seat); line.job(c, pid, f"Find out from {p['first']}: {', '.join(words.low(x) for x in l)}", seat, "reply-today", None, f"Missing from the contact page: {', '.join(words.low(x) for x in l)}", person=dict(person=ids[name], name=name) if name in ids else None, kind="contact page", what_done="Somebody talked with the patient, and the contact page has the answer", key=key); told.append(name or seat)
        return k.back(f"{' and '.join(told)} {'has' if len(told) == 1 else 'have'} it. It's on the callbacks page with a time on it." if told else "Somebody already has all of it.")

    # ---- CM04. Everything somebody asked for

    def folk(c, x):
        """Who can be given this. What takes a nurse goes to a nurse, on this patient's care or over it."""
        nurse = x["seat"] == "Nurse"; l = c.execute("""select p.person_id id, p.name, p.role from person p where p.kind = 'person' and p.active and p.person_id <> %s and (p.role = any(%s) and (p.branch = %s or p.branch = 'All')
            or p.role = any(%s) and exists (select 1 from care_team t where t.staff_id = p.person_id and t.patient_id = %s)) order by (p.role = %s) desc, p.role, p.name""", (x["person"] or "", [r for r in NURSES if r != "RN"] if nurse else list(DESKS), x["branch"], ["RN"] if nurse else ["RN", "LPN", "PT", "OT", "ST", "MSW"], x["pid"], "RN" if nurse else x["seat"] or "")).fetchall(); return [(r["id"], f"{r['name']}, {r['role']}") for r in l]
    def ends(x):
        """What somebody may say when they close it. What the record closes by itself isn't here, because nobody's word stands in for it (HH-597)."""
        return {"done": "I read it, and did what it takes"} if x["kind"] == "answered us" else {"order": "The doctor gave an order, and it's written", "same": "Talked with the doctor's office. Nothing changes"} if x["kind"] == "doctor wrote" else {"none": SETTLED["none"]} if x["kind"] in BY_RECORD else SETTLED
    def tries(c, x): return [r["body"] for r in c.execute("select body from record where source = 'conversation' and patient_id = %s and body->'about'->>'job' = %s and body->>'sent_at' is not null order by body->>'sent_at'", (x["pid"], x["key"])).fetchall()]

    @k.screen("CM04", only=WORKS, path="/communications/requests")
    def callbacks():
        k.fresh(); a = request.args; show_ = a.get("show", ""); way, new, pick = a.get("way", ""), a.get("sort") == "new", a.get("pick", "")
        with k.seen() as c:
            now = k.now(c); names = {}; J = jobs(k, c, now); out = outside(k, c, names); live = [x for x in J if not x["over"]]; today = f"{now:%Y-%m-%d}"; sets = {"": live + out, "unassigned": [x for x in live if not x["owner"] and not x["waiting"]], "doing": [x for x in live if x["owner"] and not x["waiting"]], "waiting": [x for x in live if x["waiting"]] + out, "mine": [x for x in live if x["mine"]], "today": [x for x in J if x["over"] and str((x["ended"] or {}).get("at") or "")[:10] == today]}; show_ = show_ if show_ in sets else ""
            l = [x for x in sets[show_] if way in ("", x["way"])]; l = sorted(l, key=lambda x: (str(x["at"] or ""), x["key"]), reverse=True) if new else sorted(l, key=lambda x: (x["due"] or "9", x["key"])); x = next((x for x in J + out if x["key"] == pick), None) or (l[0] if l else None); ours = bool(x) and "b" in x; k.note(c, "read", "Callbacks and requests", x and x["pid"], open=len(live))
            people_ = folk(c, x) if ours and not x["over"] else []; tried = tries(c, x) if ours and k.may("conversation") else []
        with line.as_line(k.s) as f: after = next_up(f, now, x) if ours and not x["over"] else None; nurse = line.nurse_of(f, x["pid"]) if ours and x["seat"] == "Nurse" and not x["owner"] else None
        Q = lambda **o: "/communications/requests" + (("?" + s) if (s := urlencode({n: v for n, v in {"show": show_, "way": way, "sort": "new" if new else "", "pick": x["key"] if x else "", "all": a.get("all", ""), **o}.items() if v})) else "")
        due = lambda t, z=None: "" if not t else d.tag(when(t, now), "red") if t < now.isoformat() else d.tag(when(t, now), "warn") if datetime.fromisoformat(str(t)[:16]) - now <= timedelta(hours=1) and not (z or {}).get("over") else when(t, now)
        first = {n: next(iter(sorted((z["due"] for z in sets[n] if z["due"]))), None) for n in sets}; late = sum(bool(z.get("late")) for z in sets["doing"]); ext = sorted(z["again"] for z in out if z["again"])
        top = d.stats(("Unassigned", str(len(sets["unassigned"])), f"First one due {when(first['unassigned'], now)}" if first["unassigned"] else "Everything has a name on it", "warn" if sets["unassigned"] else "mint", Q(show="unassigned", pick="")), ("In progress", str(len(sets["doing"])), f"{late} late" if late else "None of them late", "", Q(show="doing", pick="")), ("Waiting externally", str(len(sets["waiting"])), f"Next check {when(ext[0], now)}" if ext else "Our part is done" if sets["waiting"] else "Nothing is out", "violet", Q(show="waiting", pick="")), ("Settled today", str(len(sets["today"])), "The record shows each one", "mint", Q(show="today", pick="")))
        cut = l if a.get("all") else l[:ROWS]
        if x and x in l and x not in cut: cut = cut[:-1] + [x]
        who_ = lambda z: d.tag("Asked for nobody" if "b" not in z and not z["owner"] else "Unassigned", "warn") if not z["owner"] else z["owner"]
        rows = [d.R(f"{z['name']} · {z['who']}", z["way"], z["asked"] if "b" not in z else who_(z), "Over" if z.get("over") else due(z["due"], z), href=Q(pick=z["key"]), on=z is x) for z in cut]
        queue = d.flush({"": "Work queue", "unassigned": "Nobody has these yet", "doing": "In progress", "waiting": "Waiting externally", "mine": "Yours", "today": "Settled today"}[show_], d.table(["Request", "Channel", "Owner", "Checkpoint"], rows, empty="Nothing here. Everything anybody asked for has an end on it." if not show_ else "Nothing here right now.", stacks=True), d.flex(d.link("Everything open", Q(show="", pick="")) if show_ else d.link("Only yours", Q(show="mine", pick="")), d.link(f"{len(cut)} of {len(l)} open", Q(all=1), title="Show all of them") if len(cut) < len(l) else f"{len(l)} {'settled' if show_ == 'today' else 'open'}"))
        twins = [z for z in live if ours and z is not x and z["pid"] == x["pid"] and z["kind"] == x["kind"]]; lead = min(sets["waiting"], key=lambda z: z["due"] or "9", default=None) if show_ == "waiting" else None
        note = d.note("Which one matters first", f"{lead['name']}, {lead.get('asked') or lead['who']}. {lead['cost'] or 'Nobody wrote down what waiting costs. It comes first because of the date'}.{' Needed by ' + when(lead['due'], now) + '.' if lead['due'] else ''}") if lead else d.note("One request across channels", f"{x['who']} asked for the same thing more than once. The other one is {('with ' + twins[0]['owner']) if twins[0]['owner'] else 'still on the list'}, and both stay open until each has an end." if twins else "A text, a call and a signed-in message land on this one list. Every original message stays where it came in.")
        bosses = g.me["role"] in MOVES and [z for z in live if z["b"]["has_it"].get("person")]
        if bosses:
            has_ = {z["b"]["has_it"]["person"]: z["b"]["has_it"]["name"] for z in bosses}; n = {i: sum(z["b"]["has_it"]["person"] == i for z in bosses) for i in has_}; gone = {z["b"]["has_it"]["person"] for z in bosses if z["left_us"]}
            with k.seen() as c: to_ = c.execute("select person_id id, name, role from person where kind = 'person' and active and role = any(%s) and (%s in ('All', '') or branch in (%s, 'All')) order by role, name", (list({*DESKS, *NURSES}), g.me["branch"] or "", g.me["branch"] or "")).fetchall()
            move = d.dialog("move", "Move one person's work", d.form("/communications/requests/move", d.say("who", "Whose work", options=[(i, f"{has_[i]}{' (left)' if i in gone else ''}: {many(n[i], 'thing')} open") for i in sorted(has_, key=lambda i: (i not in gone, has_[i]))], need=True), d.say("to", "Who gets it", options=[("", "Pick somebody"), *[(r["id"], f"{r['name']}, {r['role']}") for r in to_]], need=True), d.say("why", "Why it's moving", need=True, value="They don't work here any more" if gone else ""), save="Move all of it"))
        left_ = d.flow(queue, note, d.flex(d.btn("Move one person's work", open="move"), d.txt(f"{len(gone)} {'person' if len(gone) == 1 else 'people'} left with work still open" if gone else "When a shift changes or somebody leaves, everything they had goes with it to one name.")) if bosses else "")
        if not x: pane, boxes = d.panel("Nothing picked", d.txt("When somebody asks for something, it shows here with who has it.")), []
        elif not ours: pane, boxes = other_office(x, now, due), []
        else: pane, boxes = one_job(x, now, due, people_, tried, after, nurse, Q)
        ways = d.dialog("ways", "Which way it came in", d.stack(*[d.sheet_link(f"{t} · {sum(z['way'] == w or not w for z in sets[show_])}", Q(way=w, pick="")) for w, t in [("", "All channels"), *[(w, w) for w in sorted({z["way"] for z in sets[show_]} | ({way} - {""}))]]]))
        may = ours and not x["over"] and not x["item"] and not x["rights"]
        return k.desk("CM04", d.wrap("fh-pile", top, d.cols(1.65, 1, left_, el("div", pane, data_come_here=True) if pick else pane)), ctx=dict(patientId=x["pid"]) if x and x["pid"] else {}, actions=[d.btn(way or "All channels", open="ways"), d.btn("Newest first" if new else "Due first", Q(sort="" if new else "new"), title="Change the order"), d.btn("Assign request", open="give", tone="primary") if may else d.btn("Assign request", tone="primary", off="Pick a request that's still open first." if not ours or x["over"] else "This one is handed over on its own page.")], dialogs=[ways, *boxes, move if bosses else ""])

    def costs(t): return t or d.tag("Nobody wrote it down", "warn")
    def one_job(x, now, due, people_, tried, after, nurse, Q):
        """One request, with the six things that have to be known about it: what was asked, who has it, what's still owed, what's been tried, when to follow up and what waiting costs (HH-575)."""
        at = f"/communications/requests/{quote(x['key'])}"; mine = x["person"] == g.me["person_id"]; clinical = x["seat"] == "Nurse"; fit = not clinical or g.me["role"] in NURSES; talked = any(b["about"].get("way") == "voice" and b.get("reached_phone_at") for b in tried); own = x["item"] or x["rights"]; calls = k.may_write("conversation") and k.may("conversation")
        chip = ("Over", "mint") if x["over"] else ("Late", "red") if x["late"] else ("Needs a nurse", "warn") if clinical and not x["owner"] else ("Nobody has it yet", "warn") if not x["owner"] else ("Our part is done", "violet") if x["waiting"] else ("Somebody has it", "mint") if x["took"] else ("Waiting for them to say yes", "cyan")
        did = [f"{(b['from_whom'] or {}).get('name')} {'called, and they picked up' if b.get('reached_phone_at') else 'called, and nobody picked up'}" if b["about"].get("way") == "voice" else f"{(b['from_whom'] or {}).get('name')} wrote back" for b in tried]; seen = [f"{t}, {when(b['sent_at'], now)}" for t, b in zip(did, tried)] + [f"Moved from {(z.get('was') or {}).get('name') or 'the ' + words.low((z.get('was') or {}).get('seat') or 'office')} to {z.get('to')}: {words.low(z.get('why') or 'no reason given')}" for z in x["moved"] if not z.get("asked")]
        to = f"{x['owner']}{', who said yes ' + when(x['took'], now) if x['took'] else ', asked and not taken yet'}" if x["owner"] else f"{x['left_us']} left. Give it to somebody" if x["left_us"] else f"{nurse['name']}, who knows this patient" if nurse and nurse["name"] else f"The {words.low(x['seat'] or 'office')}. Nobody has taken it"
        names, how, by = after or ([], "", now); fall = "Nobody else is on the list" if not names else f"{names[0]} next, by {hour(by.isoformat())}{', then ' + names[1] if len(names) > 1 else ''}" if how == "one at a time" else f"{', '.join(names[:-1])}{' and ' if len(names) > 1 else ''}{names[-1]}{' at the same time' if len(names) > 1 else ''}, now"
        told = next((b for b in reversed(tried)), None)
        note = d.note("It's over", f"{x['ended']['says'] if x['ended'] else 'Closed'}{', ' + stamp(x['ended']['at']) if x['ended'] else ''}.", "mint") if x["over"] else d.note("Our part is done", f"{x['done']['says']}. It closes when {words.low(x['closes'])}.", "violet") if x["waiting"] and x["done"] else d.note("Keep the patient informed", f"Somebody was in touch {when(told['sent_at'], now)}. Taking this doesn't close it, and neither does a call nobody picked up." if told else "Nobody has been back in touch about this yet.")
        six = d.rows([("Still owed", x["closes"]), ("Tried so far", d.stack(*[d.txt(s) for s in seen[-4:]], style="gap:4px") if seen else d.tag("Nothing yet", "warn")), ("Follow up", due(x["due"], x) or d.tag("No time on it", "warn")), ("If it waits", costs(x["cost"]))])
        steps = [] if x["over"] else [d.btn("Open it", f"/admin/rights/{quote(x['key'])}" if x["rights"] else f"/workflows/runs/{quote(x['key'])}", "primary")] if own else [d.do("Take it", at + "/take", "primary" if fit and not (mine and x["took"]) else "", off="You have it." if mine and x["took"] else None if fit else "A nurse has to take this one.", seen=x["mark"]), d.do("Call back", at + "/call", seen=x["mark"], n=len(tried), off=None if calls else "Your job can't call patients from here. Give it to the scheduler."), d.btn("Close it", open="settle") if k.may_write("communication-event") and fit else d.btn("Close it", off="A nurse has to close this one." if not fit else "Your job can't close this from here.")]
        more = [d.btn("Conversation", f"/communications/inbox/{x['pid']}") if k.may_open("CM02") else "", d.btn("Every step", f"/workflows/runs/{quote(x['key'])}") if k.may_open("WF05") and not own else "", d.btn("Find another time", f"/communications/visits/{x['visit']}/change") if x["kind"] == "another time" and x["visit"] and not x["over"] and k.may_open("CM05") else ""]
        pane = d.panel(x["who"], d.stack(d.flex(d.tag(*chip)), d.sub(x["name"], f"{dict(Text='By text', Phone='By phone').get(x['way'], x['way'])} · {said_at(x['at'], now)}"), d.well(quoted(x["words"]) or "No words came with it."), d.field("Route to", to) if not x["over"] else "", d.field("If nobody answers", fall) if after and not own else "", note, d.flex(*steps, style="flex-wrap:wrap"), six, d.flex(*more, style="flex-wrap:wrap")), x["way"])
        give = d.dialog("give", "Who should have it?", d.form(at + "/give", d.say("to", "Who gets it", options=[("", "Pick somebody"), *people_], need=True, hint="A nurse has to take this one." if clinical else None), d.say("why", "Why them, and what's still open", rows=2, need=True), d.say("cost", "What happens to the patient if it waits", value=x["cost"] or ""), save="Give it to them", seen=x["mark"])) if not own else ""
        shut = d.dialog("settle", "How did it end?", d.form(at + "/settle", d.say("how", "What happened", options=list(ends(x).items()), need=True), d.txt("This one closes by itself when the record shows it. You can only say they don't need it any more, and only after a call they picked up." if x["kind"] in BY_RECORD else "It closes only when the record backs it up." if x["kind"] in ("answered us", "doctor wrote") else "The record has to show somebody talked with them, or that an answer went out." + ("" if talked or x["done"] else " Nothing shows that yet.")), save="Close it", seen=x["mark"])) if not own else ""
        return pane, [] if x["over"] else [give, shut]

    def other_office(x, now, due):
        to = lambda t: last4(t["to"]) if NUMBER.fullmatch(str(t.get("to") or "").strip()) else t.get("to") or x["asked"]
        got = [f"{t.get('way') or 'Sent'} to {to(t)}, {stamp(t['at'])}" if t.get("at") else f"{t.get('way')} to {to(t)}" for t in x["tried"]]
        return d.panel(x["who"] or x["asked"] or "Another office", d.stack(d.tag("Waiting on another office", "violet"), d.sub(x["name"], f"Asked {x['asked'] or 'an office'}{', ' + stamp(x['at']) if x['at'] else ''}"), d.well(x["words"]), d.rows([("Asked for", x["name"]), ("Who got it", x["got"] or d.tag("Nobody knows", "warn")), ("Still owed", x["owed"] or d.tag("Nobody wrote it down", "warn")), ("Tried so far", d.stack(*[d.txt(s) for s in got], style="gap:4px") if got else d.tag("Nothing yet", "warn")), ("Next try", stamp(x["again"]) if x["again"] else d.tag("No time on it", "warn")), ("If it waits", costs(x["cost"]))]), d.note("Received isn't answered", "It stays open until what was asked for comes back."), d.btn("Open the chart", f"/patients/{x['pid']}") if x["pid"] and k.may("patients") else ""), x["way"])

    def on(path, did, writes="promise"):
        """What every change to one request does the same way: one at a time, on the request as it stood when the page was drawn."""
        def keep(f):
            def go(key):
                k.fresh(); then = None
                try:
                    with k.seen() as c:
                        line.lock(c, key); r = next((r for r in store.find(c, "promise", promise_id=key)), None); x = next((x for x in jobs(k, c, k.now(c), r["patient"]) if x["key"] == key), None) if r else None
                        if not x: return k.refuse(did, None, 404)
                        if x["over"]: raise line.Not("This one is already over.")
                        if x["item"] or x["rights"]: raise line.Not("This one is worked on its own page.")
                        if typed("seen", 200) != x["mark"]: raise line.Not(f"{owner(x)} {'has it now' if x['owner'] else 'has it'}. It changed while this page was open, so look at where it stands first.")
                        said = f(c, x); said, then = said if isinstance(said, tuple) else (said, None); k.note(c, "changed", did, x["pid"], job=key)
                except line.Not as e: return k.back(str(e), again=True)
                except psycopg.errors.InsufficientPrivilege: return k.refuse(did)
                if then: then()
                return k.back(said)
            go.__name__ = f.__name__; go.__module__ = f.__module__; return k.change(f"/communications/requests/<key>/{path}", writes=None if writes == "promise" else writes, only=WORKS)(go)
        return keep

    @on("take", "Took a request")
    def take_request(c, x):
        if x["seat"] == "Nurse" and g.me["role"] not in NURSES: raise line.Not("A nurse has to take this one.")
        if x["mine"] and x["took"]: return "You already have it."
        now = line.iso(k.now(c)); b = x["b"]; line.upd(c, "promise", x["key"], dict(has_it=dict(seat=x["seat"], person=g.me["person_id"], name=g.me["name"], at=now), state="accepted", **({} if x["mine"] else dict(handed_over=b["handed_over"] + [dict(was=b["has_it"], to=g.me["name"], why="Took it", at=now)]))), "Somebody has it")
        return "You have it. It stays open until the record shows it's done."

    @on("give", "Gave a request to somebody")
    def give_request(c, x):
        to, why, cost = typed("to", 20), typed("why", 300), typed("cost", 200); name = dict(folk(c, x)).get(to)
        if not name or not why: raise line.Not("Pick somebody, and say why it's moving.")
        n, role = name.rsplit(", ", 1); line.hand_job(c, x["key"], to, n, why)
        if cost and cost != x["cost"]: line.upd(c, "promise", x["key"], dict(what_waiting_costs=cost), "What waiting costs")
        def tell():
            with line.as_line(k.s, g.me["person_id"]) as f: line.tell(f, f"JOB-{x['key']}-{len(x['moved']) + 1}", to, "Something to take", f"{x['who']}: {x['name'].rstrip('.')}. {quoted(x['words'])} {why}", x["pid"], f"{g.me['name']} gave it to them", job=x["key"], due=x["due"])
        return f"{n} has been asked. Sent isn't the same as taken, so it shows who hasn't said yes.", tell

    @on("call", "Called about a request", ["conversation", "communication-event"])
    def call_back(c, x):
        n = len(tries(c, x))
        if typed("n", 4) != str(n): raise line.Not("Somebody called while this page was open. Look at what came of it first.")
        return ring(c, x["pid"], f"CALL-{x['key']}-{n + 1}", dict(job=x["key"])) + " It stays open until the record shows it's done."

    @on("settle", "Closed a request", ["communication-event"])
    def settle_request(c, x):
        """Somebody's word doesn't close it. The record has to show the call, the answer or the order first (HH-597)."""
        how = typed("how", 8); w = ends(x).get(how); l = tries(c, x); talked = any(b["about"].get("way") == "voice" and b.get("reached_phone_at") for b in l)
        if not w: raise line.Not("The record closes this one. Nobody can say it's done before it shows." if x["kind"] in BY_RECORD else "Say what happened.")
        if x["seat"] == "Nurse" and g.me["role"] not in NURSES: raise line.Not("A nurse has to close this one.")
        if how == "none" and not talked: raise line.Not("Ask them first. There's no call on file that they picked up.")
        if how == "order" and not any(str(r["body"].get("taken_at") or r["body"].get("taken") or "") >= x["at"][:10] and line.iso(r["first_known"]) >= x["at"] for r in store.find(c, "orders", x["pid"])): raise line.Not("There's no order on file since they wrote. Write it on the patient's orders page first.")
        if x["kind"] not in ("answered us", "doctor wrote") and not x["done"] and not talked: raise line.Not("Nothing on file shows it yet. Call them, or send the answer, and it can close.")
        line.event(c, x["key"], "done", dict(words=w, how=how, by=g.me["name"]), x["pid"], who=g.me["name"], ties=dict(responsibility=x["key"], employee=g.me["person_id"]), why="Closed a request"); line.upd(c, "promise", x["key"], dict(state="let go" if how == "none" else "proved"), "A request ended"); return "Closed. What shows it is on file."

    @k.change("/communications/requests/move", writes="promise", only=MOVES)
    def move_work():
        """Everything one person had goes to one name, with every word that was said still on it (HH-572)."""
        who, to, why = typed("who", 20), typed("to", 20), typed("why", 300); k.fresh(); moved, stay = [], []
        with k.seen() as c:
            p = c.execute("select person_id, name, role from person where person_id = %s and kind = 'person' and active", (to,)).fetchone()
            if not p or not why or who == to: return k.back("Pick who gets it, and say why it's moving.", box=("to", "why"))
            for x in sorted((x for x in jobs(k, c, k.now(c)) if not x["over"] and x["b"]["has_it"].get("person") == who), key=lambda x: x["key"]):
                line.lock(c, x["key"])
                if store.get(c, "promise", x["key"])["has_it"].get("person") != who: continue          # somebody moved it a moment ago
                if (x["seat"] == "Nurse" or x["item"]) and p["role"] not in NURSES: stay.append(x); continue
                line.hand_job(c, x["key"], p["person_id"], p["name"], why); moved.append(x)
            k.note(c, "changed", "Moved somebody's work", None, was=who, to=to, moved=len(moved))
        if not moved: return k.back(f"Nothing moved. {many(len(stay), 'thing')} there {'needs' if len(stay) == 1 else 'need'} a nurse." if stay else "They have nothing open now.")
        with line.as_line(k.s, g.me["person_id"]) as f: line.tell(f, f"MOVE-{who}-{to}-{line.now_of(f):%Y%m%d%H%M%S}", to, "Work that moved to you", f"{many(len(moved), 'open request')} moved to you. {why}", None, f"{g.me['name']} moved it", jobs=[x["key"] for x in moved])
        return k.back(f"{many(len(moved), 'request')} moved to {p['name']}, with everything that was said." + (f" {many(len(stay), 'other')} {'needs' if len(stay) == 1 else 'need'} a nurse and didn't move." if stay else ""))
