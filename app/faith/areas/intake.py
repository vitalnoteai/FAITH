"""The referral desk. What's waiting and how long each one has (OP02), one referral beside its ten checks with the yes or no
(OP03), registration (OP04), and the first visit held against the referral (CL14). The actions behind the buttons are in ../intake.py.

The accept screen never gets what a plan pays, what kind of plan it is or how a partner's other patients did (HH-700). quiet() takes the
plan out of every word from the packet before OP03 shows it."""
import csv, functools, os, re
from datetime import datetime, timedelta
from itertools import groupby
from flask import g, request, abort
from .. import access, drafts, intake, medicines, store, words
from ..engine.needs import pattern
from ..intake import Gone, Held
from ..kernel import FIELD_ROLES
from ..rules import library
from ..rules.dates import day, day_end, moment
from ..reading import packet as packet_words
from ..ui import desk as d, care as v
from ..ui.html import j, el, post
from . import workflows
from .denials import lesson_panel
from .patients import when

DESK = {"Founder", "Intake nurse", "Intake coordinator", "Patient care manager", "Branch manager", "Director of nursing", "Administrator"}
CLINIC = DESK | {"RN", "PT", "OT", "ST"}
SERVICE = {"SN": "nursing", "PT": "physical therapy", "OT": "occupational therapy", "ST": "speech therapy", "AIDE": "an aide", "MSW": "social work"}; ORDER = list(SERVICE)
RESULT = {"met": ("Met", "mint"), "not met": ("Not met", "warn"), "can't tell": ("Can't tell", "violet")}
SLUGS = ["face-to-face", "skilled-need", "homebound", "order", "diagnoses", "medicines", "who-signs", "payer", "getting-there", "other-care"]
WAY = {"Phone": "by phone", "Fax": "by fax", "Referral platform": "on the referral platform", "Secure email": "by secure email", "Dropped in": "dropped in here", "Portal": "on the portal"}
SCOPE = list(intake.HEARS)

def many(n, one, more=None): return f"{n:,} {one if n == 1 else more or one + 's'}"
def join(a): a = list(a); return a[0] if len(a) == 1 else ", ".join(a[:-1]) + " and " + a[-1] if a else ""
def asked_for(b): return join([SERVICE[x] for x in ORDER if x in (b.get("disciplines") or ())]) or "no service named"
def pick_person(label, team, now_, first, need=False):
    """A list of people under their roles, so a long role never cuts a name off."""
    return el("label", el("span", label), el("select", el("option", first, value=""), *[el("optgroup", *[el("option", p["name"], value=p["person_id"], selected=p["person_id"] == now_) for p in l], label=role) for role, l in groupby(team, key=lambda p: p["role"])], name="owner", required=need), cls="ask")
def cap(t): return t[:1].upper() + t[1:]
def low(t): return t[:1].lower() + t[1:] if t[1:2].islower() or t[:2] == "A " else t          # not IV or COPD
def left(h):
    """How long until the first visit is due, as a person says it."""
    if h is None: return "", ""
    n = abs(h); t = f"{round(n * 60)} minutes" if n < 1 else many(int(n), "hour") if n < 49 else many(int(n // 24), "day")
    return (f"{t} late", "red") if h < 0 else (f"{t} left", "warn" if h < 12 else "")

@functools.lru_cache
def skill_words():
    with open(os.path.join(library.HERE, "staff-skills.csv"), encoding="utf-8", newline="") as h: return [(r["skill"], pattern(r["words"]), r["starts_on"]) for r in csv.DictReader(h)]
def skills_for(text, on):
    """The staff skills this packet calls for, by the words in rules/staff-skills.csv."""
    return list(dict.fromkeys(s for s, p, start in skill_words() if start <= on and p.search(text.lower())))

LETTER = "Decline letter to the office"
HIDDEN = "Insurance: on the registration page"; PLAN_PAGE = "Insurance page"; UNDER = r"(?:primary |secondary |other )?(?:insurance|insurer|payer|payor|coverage)(?: information| info| details| name| carrier| company| plan)?:?"
@functools.lru_cache
def plan_words():
    """From the first of the words in rules/plan-words.csv, and the name written just before it, to the end of the sentence or the column."""
    with open(os.path.join(library.HERE, "plan-words.csv"), encoding="utf-8", newline="") as h: words_ = [pattern(r["words"]).pattern for r in csv.DictReader(h)]
    return re.compile(r"(?-i:(?:\b[A-Z][\w&'-]* ){0,6})(?:" + "|".join(words_) + r").*?(?=(?<!\bno)\.(?:\s|$)|\s{3,}[A-Z][\w ]{2,30}:|$)", re.I)
def quiet(text, plans):
    """The packet's own words without the plan, for the accept screen. Lines under a heading like "Primary insurance" go too."""
    t = text or ""; names = [r"\s+".join(map(re.escape, intake.plain(p).split())) for p in plans if p]; out, under = [], 0
    for line in re.sub("|".join(names + [r"MADEUP\d+"]), "the plan", t, flags=re.I).split("\n"):
        if re.fullmatch(UNDER, line.strip(), re.I): under = 6; out.append(HIDDEN); continue
        under = under - 1 if under and line.strip() and not re.match(r"\s*(?!(?:name|plan|type|id|number|carrier|company|phone)\b)[A-Z][\w' ]{1,30}:", line, re.I) else 0
        if not under: out.append(plan_words().sub(lambda m: HIDDEN if re.search(r"(?:^|[.:;]|\s{3,})\s*$", line[:m.start()]) else "(about insurance, on the registration page)", line))
    return "\n".join(out)
def marked(text, finds):
    """The page as it came, with the words a check stands on lit up. Wide gaps from the fax are drawn in."""
    text = re.sub(r"\n\s*\n(?:\s*\n)+", "\n\n", re.sub(r"(?m)^ (?=\S)", "", re.sub(r"[ \t]{4,}", "    ", text or ""))).strip("\n"); spans, out, at = [], [], 0
    for w in finds:
        if w and w.strip() and (m := re.search(r"\s+".join(map(re.escape, w.split())), text)): spans.append(m.span())
    for a, b in sorted(spans):
        if a >= at: out += [text[at:a], el("mark", text[a:b])]; at = b
    return el("div", *out, text[at:], cls="sheet")

class Case:
    """One referral, read once for a page: the referral, the patient, the packet and what the engine worked out. None of it is there unless this person may see it."""
    def __init__(self, k, c, rid):
        self.id, self.k, self.now = rid, k, k.now(c); self.ref = store.get(c, "referrals", rid); self.head = self.ref and store.get(c, "patients", self.ref["patient_id"])
        if not self.head: self.ref = None; return
        b, pid = self.ref, self.ref["patient_id"]; self.pid, self.name, self.names = pid, f"{self.head['first']} {self.head['last']}", k.names(c); self.head = access.strip(g.me["role"], self.head)
        self.faxes = [f["body"] for f in store.find(c, "faxes", pid) if f["body"].get("direction") == "In" and f["body"].get("documents")] if k.may("faxes") else []
        papers = store.find(c, "documents", pid) if k.may("documents") else []; ids = {x for f in self.faxes for x in f["documents"]}
        self.docs = {r["key"]: r["body"] for r in papers if (r["key"] in ids or r["body"].get("answers") if ids else not r["body"].get("visit_id") and r["body"].get("known_at", "")[:10] <= b["received_at"][:10])}
        self.letter = next((r["body"] for r in papers if r["body"]["kind"] == LETTER), None)
        done = lambda kind: [r for r in store.worked(c, kind, pid) if r["key"].startswith(rid)]
        self.r = next((r["body"] for r in done("referral") if r["key"] == rid), {}); found = {r["key"].removeprefix(rid + "-"): r["body"] for r in done("referral-check")}
        self.checks = [(s, found[s]) for s in SLUGS if s in found]; self.items = [r["body"] for r in done("mismatch-referral") if r["body"]["state"] == "open"]; self.brief = next((r["body"] for r in done("first-brief") if r["key"] == rid), {})
        self.offices = {r["key"]: r["body"] for r in store.find(c, "referral-offices")} if k.may("referral-offices") else {}; self.office = self.offices.get(b.get("office_id"), {}); self.payers = [r["body"]["name"] for r in store.find(c, "payers")] if k.may("payers") else []
        self.promise = next((r["body"] for r in store.find(c, "promises", pid) if r["body"].get("referral_id") == rid), None) if k.may("promises") else None
        self.plan_seen = max((r["body"] for r in store.find(c, "eligibility-checks", pid)), key=lambda x: x["checked_at"], default=None) if k.may("eligibility-checks") else None
        self.own = workflows.of(c, rid)          # The agency's own steps on this referral
        self.mine = [f for f in self.faxes if f.get("referral_id") in (None, rid)]; self.state = b.get("decision") or "Waiting"; self.owes = not b.get("office_told_at") and (self.state == "Declined" and not self.letter or bool(b.get("closed_at")))          # owes: the office still has to hear a no
        self.route = self.faxes[-1]["route"] if self.faxes else b.get("via") or self.office.get("route") or ""
    @property
    def open(self): return [(s, b) for s, b in self.checks if b["result"] != "met"]
    def due(self): return (self.r.get("first_visit_due") or {}).get("at")
    def identity(self):
        """(words, tone): whether the packet's own pages name this person and this birth date."""
        full, born = f"{self.head['first'].split()[0]} {self.head['last']}".lower(), self.head.get("birth_date"); named = [x for x in self.docs.values() if full in " ".join(x["text"].lower().split())]; both = [x for x in named if born in intake.days_in(x["text"])]
        return (f"Matched on {len(both)} of {len(self.docs)}", "mint") if both else ("Birth date not in the packet", "warn") if named else ("Check it", "warn")

def queue(k, c, now, referrals=None):
    """Every referral somebody still has to do something about, with the least time left first."""
    if referrals is None:
        referrals = store.find(c, "referrals")
    rows = [r for r in referrals if not r["body"].get("decision") or r["body"]["decision"] == "Accepted" and not r["body"].get("first_visit") or (r["body"]["decision"] == "Declined" or r["body"].get("closed_at")) and not r["body"].get("office_told_at")]
    pids = [r["patient"] for r in rows]; folk = {r["record_key"]: r["body"] for r in c.execute("select record_key, body from record where source = 'patients' and record_key = any(%s)", (pids,))}; worked = {}
    for r in c.execute("select source, record_key k, body from worked_out where source in ('referral','referral-check','referral-step') and patient_id = any(%s) order by record_key", (pids,)): worked.setdefault(r["source"], {})[r["k"]] = r["body"]
    routes = {}
    for r in c.execute("select patient_id p, body from record where source = 'faxes' and patient_id = any(%s) order by first_known", (pids,)):
        if r["body"].get("direction") == "In" and r["body"].get("documents"): routes[r["p"]] = r["body"]
    own = {}
    for step in worked.get("referral-step", {}).values():
        if step["state"] not in ("done", "not needed"):
            own.setdefault(step["referral"], []).append(step)
    visits = intake.first_visits(k, g.me["signed_in"], pids); out = []
    for r in rows:
        b, p, w = r["body"], folk.get(r["patient"]), worked.get("referral", {}).get(r["key"], {})
        if (visits.get(r["patient"]) or {}).get("status") == "missed": visits.pop(r["patient"])          # a missed one has to be made again
        if not p or b.get("decision") == "Declined" and w.get("office_told") or not b.get("closed_at") and (visits.get(r["patient"]) or {}).get("status") == "done": continue
        coming = w and not (w.get("arrived") or {"landed": 1}).get("landed"); checks = [(s, worked.get("referral-check", {}).get(f"{r['key']}-{s}")) for s in SLUGS]; open_ = [(s, x) for s, x in checks if x and x["result"] != "met"]; visit = visits.get(r["patient"]); state = "Declined" if b.get("closed_at") else b.get("decision") or "Waiting"          # a no after the first visit is told the same way
        due = (w.get("first_visit_due") or {}).get("at"); hours = w.get("hours_left") if state != "Declined" else (day_end(b.get("closed_at") or b["decided_at"]) - now).total_seconds() / 3600
        short = [m for _, x in open_ if x["result"] == "not met" for m in x.get("missing") or [x["question"].lower()]] or [m for _, x in open_ for m in x.get("missing") or [x["question"].lower()]]
        stage = ("Tell the office", "warn") if state == "Declined" else ((f"First visit {words.short_day(visit['date'])}", "mint") if visit else ("Needs a first visit", "warn")) if state == "Accepted" else ("Still coming in", "mute") if coming else ("Unsafe until checked", "red") if any(x.get("urgent") for _, x in open_) else (f"Missing {short[0]}", "warn") if short else ("Review", "cyan")
        out.append(dict(own=own.get(r["key"], []), key=r["key"], pid=r["patient"], b=b, name=f"{p['first']} {p['last']}", state=state, hours=hours, due=due, open=open_, short=short, stage=stage, route=(routes.get(r["patient"]) or {}).get("route") or b.get("via") or "", docs=len((routes.get(r["patient"]) or {}).get("documents") or []), visit=visit, checked=bool(any(x for _, x in checks))))
    return sorted(out, key=lambda x: (x["hours"] is None, x["hours"] or 0, x["key"]))

def routes(app, k):
    P = "/operations/referrals/<referralId>"
    def who(c, ctx):
        """From a menu or a tab: this patient's latest referral, or else the one waiting with the least time left."""
        pid = ctx.get("patientId"); r = pid and c.execute("select record_key from record where source = 'referrals' and patient_id = %s order by first_known desc, record_key desc limit 1", (pid,)).fetchone()
        r = r or c.execute("select record_key from worked_out where source = 'referral' and body->>'status' = 'waiting' order by (body->>'hours_left')::numeric nulls last, record_key limit 1").fetchone() or c.execute("select record_key from record where source = 'referrals' order by first_known desc, record_key limit 1").fetchone()
        return dict(referralId=r["record_key"]) if r else None
    def case(rid, what):
        k.fresh()
        with k.seen() as c:
            x = Case(k, c, rid)
            if x.ref: k.note(c, "read", what, x.pid, referral=rid)
        if not x.ref: return None, k.refuse("Referral", None, 404)
        g.ctx = dict(referralId=rid, patientId=x.pid); return x, None
    def ask_url(x, slug): return k.url("RFQ", referralId=x.id, check=slug) if k.may_open("RFQ") else k.url("RF01", referralId=x.id) if k.may_open("RF01") else None

    # OP02
    @k.screen("OP02", needs=["referrals"], only=DESK, path="/operations/referrals")
    def desk_queue(): return queue_page()

    def queue_page(told=None, typed=None, code=200):
        a = request.args; k.fresh()
        with k.seen() as c:
            referrals = store.find(c, "referrals")
            now = k.now(c); every = queue(k, c, now, referrals); names = k.names(c); today = now.date().isoformat(); week = (now - timedelta(7)).isoformat()
            lately = [r for r in referrals if r["body"]["received_at"] >= week]; branches = [r["key"] for r in store.find(c, "branches")]
            clear = {r["k"] for r in c.execute("select body->>'referral' k from worked_out where source = 'referral-check' and patient_id = any(%s) group by 1 having bool_and(body->>'result' = 'met' or not coalesce((body->>'urgent')::boolean, false) and body->>'goes_to' is distinct from 'Office')", ([r["patient"] for r in lately],))}
            matched = {r["patient_id"] for r in c.execute("select distinct d.patient_id from part d join part p on p.source = 'patients' and p.patient_id = d.patient_id and p.body ? 'last' where d.source = 'documents' and d.patient_id = any(%s) and d.body->>'text' ilike '%%' || (p.body->>'last') || '%%'", ([r["patient"] for r in lately],))}
            k.note(c, "read", "Referral queue", found=len(every)); room = {}
            for r in store.find(c, "open-capacity", week_of=(now.date() - timedelta(now.weekday())).isoformat()): room[(r["body"]["branch"], r["body"]["discipline"])] = r["body"]["openings_for_new_patients"]
            taught = lesson_panel(c, "Intake nurse")
        live = every; waiting = [x for x in live if x["state"] == "Waiting"]; yes = [x for x in live if x["state"] == "Accepted"]
        lacks = [x for x in waiting if x["short"]]; ready = [x for x in waiting if not x["short"]]; src, show, newest = a.get("from", ""), a.get("show", ""), a.get("sort") == "new"
        def visible(items): return [x for x in items if not src or x["route"] == src]
        recent = [x for x in live if x["b"]["received_at"][:10] == today]
        rows = visible({"ready": ready, "records": lacks, "accepted": yes, "today": recent}.get(show, live))
        if newest: rows = sorted(rows, key=lambda x: x["b"]["received_at"], reverse=True)
        here = lambda **new: "/operations/referrals?" + "&".join(f"{n}={v_}" for n, v_ in {"show": show, "from": src.replace(" ", "+"), "sort": "new" if newest else "", **new}.items() if v_)
        sel = next((x for x in rows if x["key"] == a.get("sel")), rows[0] if rows else None); at = lambda t: f"{moment(t):%-I:%M %p}" if t[:10] == today else words.short_day(t)
        soon = min((x["hours"] for x in visible(lacks) if x["hours"] is not None), default=None)
        top = d.stats(("Received today", len(visible(recent)), "Open referrals only", "cyan", here(show="today")),
                      ("Ready for review", len(visible(ready)), "Waiting for a decision", "", here(show="ready")),
                      ("Missing records", len(visible(lacks)), left(soon)[0].capitalize() if soon is not None else "Waiting for documents", "warn", here(show="records")),
                      ("Accepted", len(visible(yes)), "Awaiting first visit", "mint", here(show="accepted")))
        def line(x):
            t, tone = left(x["hours"]); more = len(x["short"]) - 1 if x["state"] == "Waiting" and x["stage"][0].startswith("Missing") else 0
            return d.R(d.sub(el("a", x["name"], href=k.url("OP03", referralId=x["key"])), names.get(x["b"].get("office_id"), "Office not named").replace(" (made up)", "")), d.sub(at(x["b"]["received_at"]), el("span", t, cls=tone) if t else ""), cap(join([{"SN": "Nursing", "AIDE": "aide", "MSW": "social work"}.get(s, s) for s in ORDER if s in (x["b"].get("disciplines") or ())]) or "Not named"), j(d.tag(*x["stage"]), el("div", f"and {more} more", cls="muted small") if more > 0 else ""), d.btn("Review referral", k.url("OP03", referralId=x["key"])), on=sel and x["key"] == sel["key"], data_href=here(sel=x["key"]))
        title = {"ready": "Ready for review", "records": "Waiting for records", "accepted": "Accepted, not started", "today": "Received today"}.get(show, "Open referrals")
        listed = d.flush(title, j(d.table(["Patient", "Received", "Service", "Status", ""], [line(x) for x in rows], empty="Nothing here right now." if show or src else "No referral is waiting.", id="refs", stacks=True), d.wrap("pbody", d.flex(d.btn("Show every open referral", "/operations/referrals"))) if show or src else ""), many(len(rows), "referral"))
        n = len(lately); steps = [("Received", n), ("Identity checked", sum(r["patient"] in matched for r in lately)), ("Ready", sum(r["key"] in clear for r in lately)), ("Accepted", sum(str(r["body"].get("decision")).startswith("Accepted") for r in lately))]
        going = d.panel("Intake progress", d.grid(4, *[d.stack(d.sub(s, f"{m} of {n}"), d.progress(100 * m / n if n else 0, "mint" if i == 3 else "cyan")) for i, (s, m) in enumerate(steps)]), "The last 7 days")
        t = typed or {}; bring = d.panel("Upload a referral PDF", d.stack(post("/operations/referrals/packet",
            el("label", d.icon("file", 30), el("b", "Drop a PDF here, or press to choose one"), el("span", f"MADE UP on every page. Up to {intake.BYTES >> 20} MB and {intake.PAGES} pages.", cls="muted small"), el("input", type="file", name="packet", accept="application/pdf,.pdf", required=True, aria_label="The packet, as a PDF"), cls="dropzone"),
            el("details", el("summary", "If the packet doesn't say who it's about or where they live"), d.stack(d.wrap("pair", d.say("first", "First name", value=t.get("first", ""), maxlength=80), d.say("last", "Last name", value=t.get("last", ""), maxlength=80)), d.wrap("pair", d.say("birth_date", "Birth date", "date", value=t.get("birth_date", ""), max=today), d.say("branch", "Branch", options=[("", "By the address")] + branches, value=t.get("branch", "")))), cls="iffy", open=bool(told)),
            d.flex(el("button", "Import referral", cls="btn primary"), d.txt("Practice only. No fax is sent.")), cls="stack", enctype="multipart/form-data")), "PDF only", id="packet") if all(k.may_write(w) for w in ("referrals", "documents", "patients", "faxes")) else ""
        if sel:
            b = sel["b"]; t_, tone = left(sel["hours"]); need = next((x for x in ("SN", "PT", "ST", "OT") if x in (b.get("disciplines") or ())), "SN"); free = room.get((b["branch"], need)); kin = {"SN": "nursing", "PT": "PT", "OT": "OT", "ST": "speech"}[need]
            facts = [("First visit due" if sel["state"] != "Declined" else "Tell the office by", el("span", when(sel["due"]) if sel["state"] != "Declined" and sel["due"] else "The end of the day", cls=tone)), ("Time left", el("span", t_, cls=tone)) if t_ else None, ("Asked to start", words.short_day(b["ordered_start"]) if b.get("ordered_start") else b.get("asked_start") or "No date given"), ("Home", words.short_day(b["home_on"]) if b.get("home_on") else "Not in the packet"),
                ("Record packet", many(sel["docs"], "document") if sel["docs"] else "None yet"), ("Service area", f"{b['branch']} branch"), ("Steps we added", d.tag(f"{len(sel['own'])} open", "red" if any(y["late"] for y in sel["own"]) else "warn")) if sel["own"] else None, ("Room this week", d.tag(f"{free} {kin} openings", "mint" if free > 3 else "warn") if free else d.tag(f"No {kin} openings", "red") if free == 0 else d.tag("No list for this week", "warn"))]
            first = next((x for _, x in sel["open"] if x.get("urgent")), None) or (sel["open"][0][1] if sel["open"] else None)
            tip = d.note("Tell the office today", f"{b['decline_reason'].rstrip('.')}. The office hasn't been told.", "warn") if sel["state"] == "Declined" else d.note("First visit", f"{sel['visit']['name']}, {sel['visit']['role']}, on {words.nice_day(sel['visit']['date'])}.", "mint") if sel["visit"] else d.note("Accepted, and nobody is going yet", "Choose who makes the first visit.", "warn") if sel["state"] == "Accepted" else \
                d.note("Look at this first", first["why"], "red" if first.get("urgent") else "warn") if first else d.note("Before accepting", "All ten checks are met. Choose who makes the first visit.") if sel["checked"] else d.note("The ten checks aren't worked out yet", "Go through the packet by hand.", "violet")
            side = d.panel(sel["name"], d.stack(d.sub(f"Referral {sel['key']}", f"{names.get(b.get('office_id'), 'Office not named').replace(' (made up)', '')} · {WAY.get(sel['route'], sel['route'])} · {at(b['received_at'])}"), d.rows(f for f in facts if f), tip, d.btn("Open the packet", k.url("OP03", referralId=sel["key"]))), "Selected", data_come_here="" if a.get("sel") else None)
        else: side = d.panel("Nothing selected", d.none("No open referral here. A new one shows up the moment a packet is taken in."))
        kinds = sorted({x["route"] for x in live if x["route"]}); filt = d.dialog("sources", "Where it came from", d.stack(d.sheet_link("All sources", here(**{"from": ""}), "layers"), *[d.sheet_link(f"{s} ({sum(x['route'] == s for x in live)})", here(**{"from": s.replace(" ", "+")}), "mail") for s in kinds]))
        if bring and (told or a.get("upload") == "1"):
            return k.desk("OP02", j(d.note("Referral not imported", told, "red") if told else "", bring), title="New referral",
                actions=[d.btn("Back to referrals", "/operations/referrals")], tabset=False, code=code)
        tools = [d.btn(src or "Filter by source", open="sources"), d.btn("Earliest deadline first" if newest else "Newest first", here(sort="" if newest else "new")),
                 d.btn("Upload a referral PDF", "/operations/referrals?upload=1", "primary") if bring else ""]
        return k.desk("OP02", j(top, d.cols(1.7, 1, j(listed, going, taught), side)), title="Referrals",
            actions=tools, dialogs=[filt], tabset=False, ctx=dict(referralId=sel["key"], patientId=sel["pid"]) if sel else None, code=code)

    def turned_back(why, typed=None, pages=None):
        """Nothing of the file is kept, and the log says that it was refused and never what was in it."""
        with k.seen() as c: k.note(c, "refused", "A dropped file, held unread and deleted", why=why)
        return queue_page(told=why, typed=typed, code=400)

    @k.change("/operations/referrals/packet", writes=["referrals", "documents", "patients", "faxes"], only=DESK)
    def take_in():
        f = request.files.get("packet"); typed = {n: request.form.get(n, "")[:80] for n in ("first", "last", "birth_date", "branch")}
        if not f: return queue_page(told="Choose a PDF first.", typed=typed, code=400)
        try: got = intake.take_in(k.s, g.me["signed_in"], f.read(intake.BYTES + 1), typed)
        except Held as e: return turned_back(str(e), typed)
        with k.seen() as c: r = store.get(c, "referrals", got["referral"])
        if not got["same"] and r and r.get("decision") == "Accepted": medicines.from_packet(k.s, got["patient"], g.me["signed_in"])          # a later page can bring the list that was missing
        with k.seen() as c:
            mine = store.get(c, "referrals", got["referral"]) is not None
            k.note(c, "read" if got["same"] else "changed", "The same packet again" if got["same"] else "Took in a referral packet", got["patient"], referral=got["referral"], pages=got.get("pages"))
        if not mine: return k.back(f"Taken in. The address is in the {got['branch']} branch, so it's on their desk now.", to="/operations/referrals")
        said = f"That packet is already here. This is {got['name']}'s referral." if got["same"] else f"New pages for {got['name']}. FAITH ran the ten checks again." if got["more"] else f"{got['name']} is here as {got['patient']}, with {many(got['documents'], 'document')} from {many(got['pages'], 'page')}."
        return k.back(said, to=f"/operations/referrals/{got['referral']}")

    @app.get("/operations/referrals/packet")
    def packet_address(): return k.back(to="/operations/referrals?upload=1")          # a refused file leaves this address in the bar

    @app.errorhandler(413)
    def too_big(e):
        if not g.get("me"): return "That's too much to send here.", 413
        return turned_back(f"That file is too big. A packet can be up to {intake.BYTES >> 20} MB. Nothing was kept.") if g.get("me") and g.me["role"] in DESK else k.refuse("A file that's too big", code=404)

    # OP03
    @k.screen("OP03", needs=["referrals"], only=DESK, path=P, find=who)
    def review(referralId):
        x, no = case(referralId, "Referral")
        if no: return no
        a, b, now = request.args, x.ref, x.now; quiet_ = lambda t: quiet(t, x.payers); read = lambda y: quiet_(y["text"]) if y["kind"] != PLAN_PAGE else "This page is about the insurance, so it isn't shown where people say yes or no. Read it on the registration page."; url = f"/operations/referrals/{x.id}"
        with k.seen() as c:
            on = max(now.date(), day(b["ordered_start"]) if b.get("ordered_start") else now.date()); room = intake.room(c, b["branch"], now); live = c.execute("select count(*) n from worked_out where source = 'patient-day' and branch = %s and body->>'status' in ('On service', 'In the hospital')", (b["branch"],)).fetchone()["n"]
            team = intake.team(c, b["branch"])
            network = c.execute("select body->>'network' n from record where source = 'payers' and record_key = %s", (x.head.get("payer_id") or b.get("payer_id"),)).fetchone() if k.may("payers") else None
        visit = intake.first_visits(k, g.me["signed_in"], [x.pid]).get(x.pid); visit = None if visit and visit["status"] == "missed" else visit; chosen = next((s for s, _ in x.checks if s == a.get("check")), None); look = a.get("doc") if a.get("doc") in x.docs else None
        if not chosen and not look: chosen = next((s for s, c_ in x.open if c_.get("urgent")), None) or (x.open[0][0] if x.open else x.checks[0][0] if x.checks else None)
        # The packet
        order = next((y for y in x.docs.values() if "order" in y["kind"].lower()), None); t, tone = x.identity(); got = lambda y: f"{moment(y['known_at']):%-I:%M %p}" if y.get("known_at", "")[:10] == now.date().isoformat() else when(y["known_at"]) if y.get("known_at") else ""
        home = f"{x.head['first']} went home {words.short_day(b['home_on'])}." if b.get("home_on") and b["home_on"] <= now.date().isoformat() else f"{x.head['first']} goes home {words.short_day(b['home_on'])}." if b.get("home_on") else ""
        start = f"The order names {words.short_day(b['ordered_start'])} as the start." if b.get("ordered_start") else f"The office asked for a start “{b['asked_start'].rstrip('.')}”." if b.get("asked_start") else "The order doesn't name a start date."
        office = intake.plain(x.names.get(b.get("office_id"), "")) or "An office the packet doesn't name"
        packet = d.panel("Referral packet", d.stack(d.between(d.sub(f"{x.name} · {x.id}", f"{b['branch']} branch · {asked_for(b)}"), d.tag(t, tone)), d.well(d.stack(d.wrap("eyebrow", f"{order['kind']} · {words.short_day(order['dated']) if order.get('dated') else 'no date'}" if order else "No order in the packet"), d.wrap("big", f"{cap(asked_for(b))} asked for"),
                d.txt(quiet_(" ".join(z for z in (f"{office} sent this.{' Reason given: ' + b['reason'].rstrip('.') + '.' if b.get('reason') else ''}", home, start) if z)), ""), d.rows((d.link(y["kind"], f"{url}?doc={i}#page", cls="cyan tall"), f"{'Received ' + got(y)}") for i, y in x.docs.items()))),
            d.between(d.btn("View original", open="original"), d.txt(f"{many(len(x.docs), 'document')}, {many(sum(f['pages'] for f in x.faxes), 'page')}" if x.faxes else many(len(x.docs), "document")))), WAY.get(x.route, x.route).capitalize())
        last = x.mine[-1] if len(x.mine) > 1 else None; danger = next((i for i in sorted(x.items, key=lambda i: not i.get("interrupts")) if i.get("check") != "payer"), None)
        if danger and danger.get("check") == chosen and not a.get("doc"): danger = None          # the panel below already says it
        flag = d.note(f"More pages came in {when(last['at'])}", f"{many(last['pages'], 'page')} added, and the ten checks ran again. The earlier pages are still here.", "warn") if last else d.note("Look at this first" if danger.get("interrupts") else "Still open", f"{quiet_(danger['sentence'])} {danger['who']} settles it" + (f", and it closes with {low(danger['closes_with']).rstrip('.')}." if danger.get("closes_with") else "."), "warn") if danger else ""
        unread = [y for y in x.docs.values() if y["kind"] in (packet_words.OTHER, packet_words.BLANK)]          # HH-700: what couldn't be read is named
        if unread: flag = j(d.note(f"{many(len(unread), 'page')} FAITH couldn't read or name", f"Read {join(['page ' + str(y['page_from']) if y.get('page_from') else 'the one from ' + when(y['known_at']) for y in unread])} yourself, in the packet the office sent, before you decide. FAITH keeps a page's words and not its picture.", "warn"), flag)
        # The page behind one check
        if chosen:
            q = dict(x.checks)[chosen]; r_, tn = RESULT[q["result"]]; url_ = ask_url(x, chosen)
            if chosen == "payer": inside = d.stack(d.rows([("The plan is active", yes_no(x.plan_seen and x.plan_seen.get("active"))), ("The plan is in our network", yes_no(network and network["n"] in ("In network", "Any")))]), d.txt(("Something about it is still open. " if q["result"] != "met" else "") + "The plan itself is on the registration page. It has no part in saying yes or no."))
            else:
                spots = {}
                for p in q.get("page") or []:
                    if p.get("doc_id") in x.docs: spots.setdefault(p["doc_id"], []).append(quiet_(p.get("words")))
                inside = d.stack(d.txt(quiet_(q.get("why") or ""), ""), *[d.stack(d.sub(x.docs[i]["kind"], " · ".join(z for z in (words.nice_day(x.docs[i]["dated"]) if x.docs[i].get("dated") else "No date", x.docs[i].get("author")) if z)), marked(read(x.docs[i]), w)) for i, w in spots.items()], d.txt("Nothing in the packet speaks to this one.") if not spots else "",
                    d.rows([("Who settles it", {"Office": office, "Nurse": "An intake nurse", "First visit's brief": "The clinician at the first visit"}.get(q.get("goes_to"), q.get("goes_to")))]) if q["result"] != "met" and q.get("goes_to") else "", d.rows([("Settled by", (q["closed_by"] or {}).get("what"))]) if q.get("closed_by") else "", d.flex(d.btn("Ask the office", url_)) if q["result"] != "met" and q.get("goes_to") == "Office" and url_ else "")
            page = d.panel(q["question"], inside, d.tag(r_, tn), id="page", data_come_here="" if a.get("check") else None)
        elif look: y = x.docs[look]; page = d.panel(y["kind"], d.stack(d.txt(" · ".join(z for z in (words.nice_day(y["dated"]) if y.get("dated") else "No date", y.get("author"), "signed" if y.get("signed_at") else "not signed") if z)), marked(read(y), [])), many(y["page_to"] - y["page_from"] + 1, "page") if y.get("page_from") else "", id="page", data_come_here="")
        else: page = d.panel("The ten checks", d.note("FAITH hasn't worked out this referral", "Go through the packet by hand.", "violet"), id="page")
        # Need, caseload, staffing and skills, the same four things every time
        text = "\n".join(y["text"] for y in x.docs.values()); calls = skills_for(text, now.date().isoformat()); names = {"SN": "Nursing", "PT": "Physical therapy", "OT": "Occupational therapy", "ST": "Speech therapy", "AIDE": "Aide", "MSW": "Social work"}; wants = [s for s in ORDER if s in (b.get("disciplines") or ())]
        last_day = max(day(x.due()) if x.due() else now.date(), now.date() + timedelta(2)); days = [now.date() + timedelta(n) for n in range(min(6, (last_day - now.date()).days + 1))]; days = [y for y in days if y >= on] or [on]
        every = intake.openings(k, g.me["signed_in"], b["branch"], b.get("disciplines"), days) if x.state == "Waiting" or x.state == "Accepted" and not visit else []; slots = [s for s in every if not s["license"]]; folk = {s["staff_id"]: s for s in slots}; have = lambda s: [y for y in folk.values() if s in y["skills"]]
        often = {s["discipline"]: ", ".join(s.get("often") or ()) for s in x.brief.get("services") or ()}
        need = [quiet_(b.get("reason") and cap(b["reason"].rstrip("."))) or "The order gives no reason", cap(join([SERVICE[s] + (f" {often[s]}" if often.get(s) else "") for s in ORDER if s in (b.get("disciplines") or ())]) or "No service named")]
        def asked(label, value, under=""): return d.wrap("asked", d.txt(label), el("b", value), d.txt(under) if under else "")
        def free(s): y = room.get(s); return f"{names[s]}: no list" if not y else f"{names[s]}: {y['open']}" + (f", {y['taken']} taken since" if y["taken"] else "")
        fits = d.panel("Can we take this patient?", d.stack(asked("What's needed", need[0], need[1]), asked("Caseload", f"{live:,} on service at {b['branch']}", f"Each {next(iter(folk.values()))['role']} here saw {min(y['patients'] for y in folk.values())} to {max(y['patients'] for y in folk.values())} patients in the last two weeks" if folk else ""),
                asked("Staffing", "  ·  ".join(map(free, wants)) or "No service named", "Openings for new patients on Monday's list" if room else "This week's list of openings isn't in yet"), asked("Skills", join([cap(s) if n == 0 else s for n, s in enumerate(calls)]) or "Nothing special called for", "  ·  ".join(f"{cap(s)}: {join([y['name'].split()[0] for y in have(s)]) or 'nobody'}" for s in calls) if folk and calls else ""),
            d.txt("The agency asks the same four things of every referral.")), f"{b['branch']} branch") if x.state in ("Waiting", "Accepted") and not b.get("first_visit") else ""
        # Yes or no
        head = {"Waiting": "Waiting for a yes or no"}.get(x.state, x.state); acts = []; sheets = []
        told = b.get("office_told_at"); letter = None if told or x.state != "Declined" else x.letter; no_ = x.state != "Accepted"; tell = d.dialog("tell", "Tell the office", d.form(url + "/told", d.txt(f"{x.office.get('contact') or 'The person who sent it'} at {office}, usually {WAY.get(x.office.get('route'), 'by phone')}. FAITH doesn't send it. Make the call or send it, then write it down here."), d.note("Say this", (f"We saw {x.name} and didn't admit." if b.get("closed_at") else f"We {'can’t take' if no_ else 'are taking'} {x.name}.") + (f" {quiet_(b.get('decline_reason') or '').rstrip('.')}." if no_ else f" {visit['name']}, {visit['role']}, sees {x.head['first']} on {words.nice_day(visit['date'])}." if visit else "")),
            d.say("how", "How", options=intake.HOW, value=x.office.get("route") if x.office.get("route") in intake.HOW else "Phone"), d.say("who", "Who you told", value=x.office.get("contact") or "", need=True, maxlength=80), save="The office knows")) if x.state != "Waiting" and not told and not letter else ""
        if x.state == "Waiting":
            promised = f"{x.names.get(x.promise.get('rep'), 'Business development')} promised a start on {words.short_day(x.promise['promised_start'])}: {join([SERVICE.get(s, s) for s in x.promise.get('disciplines') or []])}." if x.promise else "Nobody promised the office a start date. No visit has been made."
            due = b.get("follow_up_at") or ""; side = d.form(url + "/progress", d.field("Disposition", head), pick_person("Who has it", team, b.get("owner"), "Nobody yet"), d.wrap("pair two", d.say("on", "Follow up on", "date", due[:10], min=min(due[:10] or "9999", now.date().isoformat())), d.say("at", "Time", "time", due[11:16])),
                d.say("why", "Why it's waiting", value=b.get("waiting_reason") or "", placeholder="What you're waiting on", maxlength=200), d.well(promised), d.row("Phone number checked", d.tag(f"By {x.names.get(b.get('contact_verified_by'), '')}", "mint")) if b.get("contact_verified_at") else d.say("contact", "I checked the patient's phone number with them or the office", "checkbox"), save="Save progress", tone="wide", seen=drafts.marks(intake.on_page(b), ("owner", "on", "at", "why")))
            tag_ = f"{left(x.r.get('hours_left'))[0] or 'Not decided'}"; acts = [d.btn("Prepare decision", tone="primary", open="decide")]
        else:
            lines = [d.field("Disposition", head), d.field("Decided", f"{when(b['decided_at'])} by {x.names.get(b.get('decided_by'), 'someone who has left')}" if b.get("decided_at") else "No time written")]
            if x.state != "Accepted": lines.append(d.field("Reason", quiet_(b.get("decline_reason")) or "No reason written"))
            else: lines.append(d.field("First visit", f"{visit['name']}, {visit['role']} · {words.nice_day(visit['date'])}" if visit else f"Made {words.nice_day(b['first_visit'])}" if b.get("first_visit") else "Nobody is going yet"))
            late = intake.told_late(b) or not told and now > day_end(b.get("closed_at") or b["decided_at"]); lines.append(d.row("Office told", d.tag(f"{when(told)}, {WAY.get(b.get('office_told_how'), '')}", "warn" if late else "mint") if told else d.tag(f"Letter dated {words.short_day(letter['dated'])}", "mint") if letter else d.tag("Do it today" if x.owes and not late else "Not written down", "warn" if x.owes else "mute")))
            if told: lines.append(d.txt(f"{b.get('office_told_who')} heard it from {x.names.get(b.get('office_told_by'), 'the desk')}."))
            if letter: lines.append(d.well(quiet_(letter["text"]))); lines.append(d.txt(f"Written by {letter.get('author') or 'the desk'}."))
            if x.owes: lines.append(d.note("This no isn't finished", "The office hears the same day. Tell them, then write down when and how.", "warn")); acts = [d.btn("Tell the office", tone="primary", open="tell")]; lines.append(d.btn("Tell the office", open="tell"))
            elif x.state == "Accepted" and not visit and not b.get("first_visit"): lines.append(d.note("Nobody is going yet", f"The first visit is due {when(x.due())}." if x.due() else "Choose who goes first.", "warn")); acts = [d.btn("Make the first visit", tone="primary", open="go")]
            else: acts = [d.btn("Open registration", k.url("OP04", referralId=x.id), "primary") if k.may_open("OP04") and x.state == "Accepted" else d.btn("Open the chart", f"/patients/{x.pid}", "primary")]
            if x.state == "Accepted" and not told: lines.append(d.btn("Write down telling the office", open="tell"))
            said = saw(x); side = d.stack(*lines, refused_card(x, said, url) if said else ""); tag_ = {"Accepted": "Yes", "Declined": "No"}.get(x.state, "Closed")
        decision = d.panel("Intake decision", side, tag_, id="decide-panel"); met = sum(c_["result"] == "met" for _, c_ in x.checks)
        ten = d.panel("Ten checks", d.stack(el("div", *[el("a", d.row(d.sub(c_["question"], "Holds the claim, not the visit" if c_["result"] != "met" and not c_.get("urgent") and c_.get("goes_to") == "Office" else {"Nurse": "A nurse, now" if c_.get("urgent") else "An intake nurse", "Office": "The office", "First visit's brief": "Asked at the first visit", "Intake": "Intake"}.get(c_.get("goes_to"), "") if c_["result"] != "met" else ""), d.tag(*RESULT[c_["result"]])), href=f"{url}?check={s}#page", cls="checkline", aria_current="true" if s == chosen else None) for s, c_ in x.checks]) if x.checks else d.txt("Not worked out yet.")), f"{met} of {len(x.checks) or 10} met")
        if x.state == "Waiting" or x.state == "Accepted" and not visit: sheets.append(decide_sheet(x, every, calls, days, room, url, office, visit))
        sheets += [tell, d.dialog("original", "The packet as it came", d.stack(d.txt("These are the words on each page. FAITH doesn't keep a picture of it."), *[d.stack(d.sub(y["kind"], " · ".join(z for z in (words.nice_day(y["dated"]) if y.get("dated") else "No date", y.get("author")) if z)), marked(read(y), [])) for y in x.docs.values()] or [d.txt("No pages.")]))]
        if x.state == "Waiting": sheets.append(d.dialog("route", "Send it to someone", d.form(url + "/progress", d.txt("It stays on this page and in the queue under their name. The clock keeps running."), pick_person("Who looks at it next", team, b.get("owner"), "Choose who", need=True), d.say("why", "What you want them to look at", value=b.get("waiting_reason") or "", need=True, maxlength=200), save="Send it")))
        ask = ask_url(x, next((s for s, c_ in x.open if c_.get("goes_to") == "Office"), "order")); tools = [d.btn("Request records", ask) if ask else "", d.btn("Route for review", open="route") if x.state == "Waiting" else "", *acts]
        ours, more = workflows.of_ours(k, x.id, x.own); return k.desk("OP03", d.cols(1.35, 1, j(packet, flag, page), j(decision, ours, fits, ten)), actions=tools, dialogs=sheets + more, ctx=g.ctx)

    def yes_no(v_): return d.tag("Yes", "mint") if v_ else d.tag("No", "red") if v_ is False else d.tag("Not checked yet", "warn")
    def saw(x):
        """What the clinician wrote at the first visit when they didn't admit, until intake closes it."""
        if x.state != "Accepted": return None
        r = intake.admission(k, g.me["signed_in"], x.id); return r if r and r["says"].startswith("Not admitted") else None
    def refused_card(x, said, url): return j(d.note("The clinician didn't admit", f"{said['says']}. {x.names.get(said.get('author'), 'The clinician')} wrote it {when(said['written_at'])}.", "warn"), d.do("Close this referral", url + "/not-admitted", "primary", ask=f"Close {x.name}'s referral as not admitted?"))

    def decide_sheet(x, slots, calls, days, room, url, office, visit):
        """The yes and the no. For an accepted referral with nobody going yet, only who goes first."""
        out = {}; [out.setdefault(s["day"], []).append(s) for s in slots if s["license"]]; slots = [s for s in slots if not s["license"]]
        fit = lambda s: (-sum(c_ in s["skills"] for c_ in calls), s["town"].lower() not in (x.head.get("address") or "").lower(), s["visits"], s["patients"], s["name"]); by_day = {d_.isoformat(): sorted((s for s in slots if s["day"] == d_.isoformat()), key=fit) for d_ in days}; due = x.due()
        lead = {"RN": "SN"}.get(slots[0]["role"], slots[0]["role"]) if slots else "SN"; first = next((d_ for d_, l in by_day.items() if l), next(iter(by_day)))
        def option(s):
            good = [c_ for c_ in calls if c_ in s["skills"]]; near = s["town"].lower() in (x.head.get("address") or "").lower()
            return el("label", el("input", type="radio", name="slot", value=f"{s['staff_id']}|{s['day']}", required=True, disabled=s["day"] != first), d.sub(f"{s['name']}, {s['role']}", " · ".join(z for z in (many(s["visits"], "visit") + " that day so far", f"{s['patients']} patients lately", s["town"] + (", same town" if near else ""), cap(join(good)) if good else "", s["languages"] if "," in s["languages"] else "") if z)), cls="choice")
        tabs_ = d.wrap("fh-toggle", *[el("button", f"{datetime.fromisoformat(d_):%a, %b %-d}", cls="fh-btn", type="button", aria_pressed="true" if d_ == first else "false", data_toggle="day", data_show=f"#day-{d_}") for d_ in by_day], role="group", aria_label="Which day")
        lists = [d.wrap("stack", d.note("After the first visit is due", f"It's due {when(due)}.", "warn") if due and d_ > due[:10] else "", *[option(s) for s in l] or [d.txt("Nobody is open that day.")], d.txt("Not offered: " + "; ".join(f"{s['name']}, {s['license']}" for s in out[d_]) + ". Human resources checks it.") if out.get(d_) else "", id=f"day-{d_}", hidden=d_ != first) for d_, l in by_day.items()]
        nobody = el("label", el("input", type="radio", name="slot", value="", required=True), d.sub("Nobody yet", "Say yes now. The scheduler or the care manager finds who goes."), cls="choice")
        full = d.note(f"No openings left on this week's list for {SERVICE[lead]}", "Someone may have to move a visit to make room.", "warn") if lead in room and room[lead]["open"] <= room[lead]["taken"] else ""
        if x.state == "Accepted": return d.dialog("go", "Make the first visit", d.form(url + "/visit", full, tabs_, *lists, save="Make the visit")) if not visit else ""
        gaps = [c_ for _, c_ in x.open]; urgent = [c_ for s, c_ in x.open if c_.get("urgent") and s != "payer"]
        yes = d.stack(d.note("A nurse looks at this before anyone goes", " ".join(quiet(c_["why"], x.payers) for c_ in urgent), "red") if urgent else "", d.note(f"{many(len(gaps), 'check')} still open", "That never stops a yes. It holds the claim until each one closes, and each already has someone on it.") if gaps else "", full,
            d.form(url + "/accept", tabs_, *lists, nobody, save="Accept this patient"), id="yes-part")
        no_ = d.stack(d.form(url + "/decline", d.say("reason", "Why not", options=[("", "Choose the reason")] + intake.REASONS, need=True), d.say("more", "Anything to add", rows=2, hint="Needed when the reason is something else", maxlength=300), d.txt(f"{office} hears today. If you've already told them, write it down now."), d.wrap("pair", d.say("how", "How they were told", options=[("", "Not told yet")] + intake.HOW), d.say("who", "Who you told", value="", maxlength=80)), save="Decline this patient"), id="no-part", hidden=True)
        return d.dialog("decide", f"{x.name}: yes or no", d.stack(d.wrap("fh-toggle", el("button", "Accept", cls="fh-btn", type="button", aria_pressed="true", data_toggle="way", data_show="#yes-part"), el("button", "Decline", cls="fh-btn", type="button", aria_pressed="false", data_toggle="way", data_show="#no-part"), role="group", aria_label="Yes or no"), yes, no_))

    def act(what, writes="referrals"):
        """One change to a referral: does it, writes it in the log, and says plainly when it couldn't."""
        def keep(f):
            @functools.wraps(f)
            def go(referralId):
                to = f"/operations/referrals/{referralId}"
                try:
                    with k.seen() as c:
                        b = store.get(c, "referrals", referralId)
                        if not b: return k.refuse(what, None, 404)
                        said = f(c, referralId, b); k.note(c, "changed", what, b["patient_id"], referral=referralId)
                except Gone as e: return k.back(str(e), to=to, again=True, box=e.box)
                return k.back(said, to=to)
            return go
        return keep
    me = lambda: g.me["person_id"]
    @k.change(P + "/accept", writes=["referrals", "visits"], only=DESK)
    @act("Accepted a referral")
    def accept_referral(c, rid, b):
        vid = intake.accept(k, c, me(), g.me["signed_in"], rid, request.form.get("slot") or None); return "Accepted, and the first visit is made. Tell the office." if vid else "Accepted. Nobody is going yet, so the clock is still running."
    @k.change(P + "/visit", writes=["referrals", "visits"], only=DESK)
    @act("Made the first visit")
    def make_first_visit(c, rid, b): intake.send_first(k, c, me(), g.me["signed_in"], rid, request.form.get("slot") or ""); return "The first visit is on the schedule."
    @k.change(P + "/decline", writes=["referrals", "patients"], only=DESK)
    @act("Declined a referral")
    def decline_referral(c, rid, b):
        f = request.form; intake.decline(c, me(), rid, f.get("reason", ""), f.get("more", "")[:300])
        if f.get("how"): intake.tell_office(c, me(), rid, f["how"], f.get("who", "")); return "Declined, with the reason. The office knows."
        return "Declined, with the reason. The office still has to hear it today."
    @k.change(P + "/told", writes="referrals", only=DESK)
    @act("Told the office")
    def tell_the_office(c, rid, b): intake.tell_office(c, me(), rid, request.form.get("how", ""), request.form.get("who", "")); return "Written down. The office knows."
    @k.change(P + "/not-admitted", writes=["referrals", "patients"], only=DESK)
    @act("Closed a referral as not admitted")
    def close_not_admitted(c, rid, b):
        r = intake.admission(k, g.me["signed_in"], rid)
        if not r or not r["says"].startswith("Not admitted"): raise Gone("The clinician hasn't written that the patient wasn't admitted.")
        intake.not_admitted(c, me(), rid, r["says"].partition(": ")[2] or "The clinician didn't admit"); return "Closed. The office still has to hear it."
    @k.change(P + "/progress", writes="referrals", only=DESK)
    @act("Saved progress on a referral")
    def save_progress(c, rid, b): return "Saved." if intake.progress(c, me(), rid, {n: v_[:200] for n, v_ in request.form.items() if n in ("owner", "on", "at", "why", "contact")}, request.form.get("seen")) else "Nothing had changed."

    # OP04
    @k.screen("OP04", needs=["referrals", "patients"], only=DESK, path="/operations/enrollment/<referralId>", find=who)
    def registration(referralId):
        x, no = case(referralId, "Registration")
        if no: return no
        p, url, now = x.head, f"/operations/enrollment/{x.id}", x.now
        with k.seen() as c:
            past = store.history(c, "patients", x.pid); rep = store.get(c, "contact", f"contact-{x.pid}-helper") if k.may("contact") else None; plans = [(r["key"], r["body"]["name"].replace(" (made up)", "")) for r in store.find(c, "payers")] if k.may("payers") else []; plan = store.get(c, "payers", p.get("payer_id")) if p.get("payer_id") and plans else None
            twins = c.execute("select record_key k, body from record where source = 'patients' and record_key <> %s and lower(body->>'last') = lower(%s) and (body->>'birth_date' = %s or lower(body->>'first') = lower(%s) or body->>'phone' = %s) order by record_key limit 20", (x.pid, p["last"], p.get("birth_date"), p["first"], p.get("phone"))).fetchall()
        machine = lambda r: str(r["added_by"]).startswith("FAITH-")
        def came(field):
            """Where this one came from, so nobody asks for it twice."""
            v_ = p.get(field)
            if v_ in (None, ""): return "Not in the packet"
            r = next((r for r in reversed(past) if field in r["body"]), None)
            if r and not machine(r): return f"{r['name']}, {when(r['known_at'].isoformat())}"
            f = " ".join(str(plan["name"] if field == "payer_id" and plan else str(v_).split("; ")[0]).replace("(made up)", "").lower().split())
            for y in x.docs.values():
                if v_ in intake.days_in(y["text"]) if field == "birth_date" else f in " ".join(y["text"].lower().split()): return f"From the {y['kind'][:1].lower() + y['kind'][1:]}"
            return "On file"
        def ask(field, kind="text", **a): return d.say(field, dict(intake.ASKED)[field], kind, value=p.get(field) or "", hint=came(field), form="reg", maxlength=None if kind == "date" else intake.LONG, **a)
        def choose(field, options=None): options = options or intake.LISTS[field]; v_ = p.get(field) or ""; return d.say(field, dict(intake.ASKED)[field], options=[("", "Not asked yet")] + options + ([v_] if v_ and v_ not in [o[0] if isinstance(o, tuple) else o for o in options] else []), value=v_, hint=came(field), form="reg")
        t, tone = x.identity(); reviewing, done = request.args.get("review") == "yes", p.get("registered_at"); holds = [b for b in x.own if b["holds"] == "registration" and b["state"] not in ("done", "not needed")]; lacks = [dict(intake.ASKED)[f] for f in intake.MUST if not p.get(f)] + [b["name"] for b in holds]; both = tone == "mint"
        step_ = f"Finished {when(done)}" if done else "Step 3 of 3" if reviewing else "On file" if x.ref.get("first_visit") else "Step 2 of 3"
        # What's there and what isn't, before it's finished
        ready = d.panel("Review registration", d.stack(d.rows([(dict(intake.ASKED)[f], d.sub({"payer_id": plan and plan["name"].replace(" (made up)", ""), "birth_date": words.nice_day(p["birth_date"]) if p.get("birth_date") else None}.get(f, p.get(f)) or "Not in the packet", came(f) if p.get(f) else "Ask the patient or the office")) for f in intake.MUST] + [("Same person already here", d.tag(f"{len(twins)} to look at", "warn") if twins else d.tag("Nobody", "mint"))]),
            d.note("Still needed", ", ".join(lacks) + ".", "warn") if lacks else d.note("Everything is here", "Finishing writes your name and the time on it. Any of it can still be corrected later.", "mint"), d.flex(d.do("Finish registration", url + "/finish", "primary", off="Fill in what's missing first" if lacks else None), d.btn("Keep editing", url))), "Step 3 of 3", id="review") if reviewing and not done else ""
        details = d.panel("Patient details", d.stack(d.grid(2, ask("first", need=True), ask("last", need=True)), d.grid(2, d.field("Chart reference", x.pid), d.field("Branch", x.ref["branch"])), d.grid(2, choose("language"), ask("birth_date", "date", need=True, max=now.date().isoformat())), d.grid(2, ask("phone", "tel"), choose("phone_kind")),
            d.between(d.tag("Two identifiers checked", "mint") if both else d.tag(t, tone), d.btn("Review match", open="match"))), step_)
        said = intake.scope_words((rep or {}).get("may_hear_about")); help_ = f"{p['helper_name']} · {str(p.get('helper') or 'helper').lower()}" if p.get("helper_name") else p.get("helper") if p.get("helper") and p["helper"] != "None" else None
        helper_ = d.panel("Representative", d.row(d.sub(help_ or "Nobody named", f"{'Checked with the patient' if (rep or {}).get('confirmed_at') else 'Not checked with the patient yet'} · {(said or 'nothing agreed yet')[:1].lower() + (said or 'nothing agreed yet')[1:]}" if help_ else "The packet doesn't name a helper"), d.btn("Review scope" if help_ else "Add a helper", open="scope")), "1 named" if help_ else "None")
        home = d.panel("Home and health", d.stack(ask("address", rows=1), d.grid(2, ask("lives"), choose("advance_directive")), d.grid(2, ask("allergies", rows=2), ask("home_hazards", rows=2))), "For the first visit")
        about_plan = [y for y in x.docs.values() if y["kind"] == PLAN_PAGE or quiet(y["text"], x.payers) != y["text"]]; seen_ = x.plan_seen; late_ok = plan and str(plan.get("approval", "")).lower() == "before the first visit"
        money = d.panel("Insurance", d.stack(d.grid(2, choose("payer_id", plans), ask("member_number")), d.row("Coverage", d.tag("Not checked yet", "warn") if not seen_ else d.tag(f"{'Active' if seen_.get('active') else 'Not active'}, checked {words.short_day(seen_['checked_at'])}", "mint" if seen_.get("active") else "red")) if k.may("eligibility-checks") else "",
            d.note("Another agency has this patient open", "Call them before the first visit. Two agencies can't both be paid for the same days.", "warn") if seen_ and seen_.get("other_agency_open") else "", d.note("This plan wants approval first", "Ask for it before the first visit is made.", "warn") if late_ok and not x.ref.get("first_visit") else "", d.flex(d.btn("Write down a coverage check", open="cover") if k.may_write("eligibility-checks") and k.may("eligibility-checks") else "", d.btn("What the packet says", open="plan") if about_plan else "")), "Kept off the yes or no page") if plans else ""
        cell, stop = p.get("phone_kind"), p.get("texting") == "Asked to stop"; tx = ("Asked to stop", "red") if stop else ("No number", "warn") if not p.get("phone") else ("Landline", "mute") if cell == "Landline" else ("Said no", "mute") if p.get("texting") == "No" else ("Ask what kind of phone", "warn") if not cell else ("Eligible", "cyan")
        invite = f"{k.s['name']}: would you like texts about your visit times? Reply YES to get them. Reply STOP and we won't text. Reply HELP and a person calls you."
        line = d.panel("Patient line", d.stack(d.sub("Agency number", f"{x.ref['branch']} branch · no phone line is connected yet"), d.rows([("Voice contact", d.tag("Allowed", "mint") if p.get("phone") else d.tag("No number", "warn")), ("Text invitation", d.tag(*tx)), ("Text enrollment", d.tag({"Yes": "Said yes", "No": "Said no"}.get(p.get("texting"), "Stopped" if stop else "Not asked"), "mint" if p.get("texting") == "Yes" else "mute")), ("Proxy messaging", d.tag(said, "cyan") if said and said != SCOPE[0] else d.tag("Separate choice", "warn"))]),
            "" if stop else d.say("texting", "What the patient said about texts", options=[("", "Not asked yet")] + intake.LISTS["texting"], value=p.get("texting") or "", form="reg"), d.note("One reply to opt in", "The invitation says nothing about anyone's health. Phone calls stay open either way."), d.btn("Preview invitation", open="invite")), "Preferences")
        shared = d.note("Shared device", "This is a family member's phone. Keep reminders plain, and put anything about health behind a sign-in.", "warn") if cell == intake.LISTS["phone_kind"][2] else d.note("Whose phone is it?", "The packet doesn't say. Ask before anything goes to it.", "warn") if p.get("phone") and not cell else ""
        sheets = [d.dialog("match", "Is this the right person?", d.stack(d.table(["Page", "Name", "Birth date"], [d.R(y["kind"], d.tag("There", "mint") if p["last"].lower() in y["text"].lower() else d.tag("Not there", "mute"), d.tag("There", "mint") if p.get("birth_date") in intake.days_in(y["text"]) else d.tag("Not there", "mute")) for y in x.docs.values()], empty="No pages came with this one."),
                d.note("Someone here looks like the same person", "The same last name, with the same first name, birth date or phone. Open each one and check before you go on.", "warn") if twins else d.txt("Nobody else you can see has this last name with the same first name, birth date or phone."), *[d.sheet_link(f"{r['body']['first']} {r['body']['last']}, born {words.nice_day(r['body']['birth_date'])}, {r['k']}", f"/patients/{r['k']}", "user") for r in twins])),
            d.dialog("plan", "What the packet says about insurance", d.stack(*[d.stack(d.sub(y["kind"], " · ".join(z for z in (words.nice_day(y["dated"]) if y.get("dated") else "No date", y.get("author")) if z)), marked(y["text"], [m[0] for z in y["text"].split("\n") for m in plan_words().finditer(z)])) for y in about_plan])) if about_plan and plans else "",
            d.dialog("scope", "What the helper may hear", d.form(url + "/helper", d.txt("The patient decides this. It can change any day, and each change is kept."), d.grid(2, d.say("name", "Helper's name", value=p.get("helper_name") or "", need=True, maxlength=80), d.say("tie", "How they know the patient", value=p.get("helper") if p.get("helper") != "None" else "", need=True, maxlength=40)), d.say("phone", "Their phone", "tel", value=p.get("helper_phone") or "", maxlength=30), d.say("scope", "What they may hear", options=SCOPE, value=said or SCOPE[0]), d.say("asked", "I asked the patient, and this is what they said", "checkbox"))),
            d.dialog("invite", "The invitation", d.stack(d.well(invite), d.rows([("Goes to", p.get("phone") or "No number yet"), ("Can it go", d.tag(*tx))]), d.txt("FAITH isn't sending texts yet, so nothing goes out from here."))),
            d.dialog("cover", "What the plan's line said", d.form(url + "/coverage", d.txt("Ask the plan the way you do now, then write down the answer. FAITH isn't connected to the plan's line."), *[d.say(n, q, options=[("", "Choose")] + [("yes", "Yes"), ("no", "No")], need=True) for n, q in (("active", "Is the plan active today?"), ("other", "Does another home health agency have this patient open?"), ("hospice", "Is the patient on hospice?"))])) if k.may_write("eligibility-checks") else ""]
        reg = post(url, d.hidden(seen=drafts.marks(p, dict(intake.ASKED))), id="reg", hidden=True); acts = [el("button", "Save draft", cls="btn", form="reg"), el("button", "Review registration", cls="btn primary", form="reg", name="next", value="review")] if not done else [el("button", "Save changes", cls="btn primary", form="reg")]
        held = d.note("A step of ours holds this", j(", ".join(b["name"] for b in holds), ". Registration can't finish until it's done. ", d.link("Do it on the referral", f"/operations/referrals/{x.id}#own")), "warn") if holds and not done else ""
        return k.desk("OP04", j(reg, d.cols(1.5, 1, j(ready, details, helper_, home, money), j(held, line, shared))), actions=acts, dialogs=sheets, ctx=g.ctx)

    R = "/operations/enrollment/<referralId>"
    def keep_reg(what, to=""):
        def keep(f):
            @functools.wraps(f)
            def go(referralId):
                url = f"/operations/enrollment/{referralId}"
                try:
                    with k.seen() as c:
                        b = store.get(c, "referrals", referralId)
                        if not b: return k.refuse(what, None, 404)
                        said = f(c, b["patient_id"]); k.note(c, "changed", what, b["patient_id"], referral=referralId)
                except Gone as e: return k.back(str(e), to=url, again=True, box=e.box)
                return k.back(said, to=url + ("?review=yes" if request.form.get("next") == "review" else ""))
            return go
        return keep
    @k.change(R, writes="patients", only=DESK)
    @keep_reg("Registration")
    def save_registration(c, pid): n = len(intake.register(c, pid, request.form, seen=request.form.get("seen"))); return f"Saved. {many(n, 'thing')} changed." if n else "Nothing had changed." if request.form.get("next") != "review" else ""
    @k.change(R + "/finish", writes="patients", only=DESK)
    @keep_reg("Finished registration")
    def finish_registration(c, pid): intake.register(c, pid, {}, finish=True, me=me()); return "Registration is finished."
    @k.change(R + "/helper", writes=["patients", "contact"], only=DESK)
    @keep_reg("What a helper may hear")
    def helper_scope(c, pid):
        f = request.form
        if f.get("scope") not in SCOPE: raise Gone("Choose what the helper may hear.")
        intake.helper(c, me(), pid, f.get("name", ""), f.get("tie", ""), f.get("phone", ""), f["scope"], bool(f.get("asked"))); return "Saved. This is what the patient said."
    @k.change(R + "/coverage", writes="eligibility-checks", only=DESK)
    @keep_reg("Coverage check")
    def coverage(c, pid): f = request.form; intake.check_plan(c, me(), pid, f.get("active"), f.get("other"), f.get("hospice")); return "Written down. FAITH runs the payer check again."

    # CL14
    @k.screen("CL14", needs=["referrals"], only=CLINIC, path="/admissions/<referralId>/assessment", find=who)
    def admission_page(referralId):
        x, no = case(referralId, "Admission assessment")
        if no: return no
        b, br, now, p = x.ref, x.brief, x.now, x.head; today = now.date().isoformat(); visit = intake.first_visits(k, g.me["signed_in"], [x.pid]).get(x.pid); url = f"/admissions/{x.id}"
        with k.seen() as c:
            facts = intake.findings(c, x.pid, x.id) if k.may("fact") else {}; saves = c.execute("select count(distinct batch_id) n from part where source = 'fact' and record_key like %s", (f"fact-{x.id}-%",)).fetchone()["n"] if facts else 0
            wrote = (store.get(c, "visit-entries", visit["visit_id"]) or {}).get("entries", []) if visit and k.may("visit-entries") else []
        made = visit and visit["status"] == "done"; there = visit and visit["date"] <= today; ruled = facts.get("admission", {}).get("says", ""); writes = k.may_write("fact") and x.state == "Accepted" and there and not made and visit["status"] != "missed"
        known = intake_knows(p); has = lambda f: facts.get(f, {}).get("says") or known.get(f, "")
        def box_(field, rows=0):
            label = next(l for f, l, _ in intake.FOUND if f == field); f = facts.get(field)
            hint = f"{x.names.get(f['author'], 'The clinician')}, {when(f['written_at'])}" if f else "From the referral. Change it only if it's different." if known.get(field) else None
            return d.say(field, label, rows=rows, value=has(field), hint=hint, form="found", maxlength=intake.LONG) if writes else d.field(label, has(field) or ("Not written here" if made else "Not written yet"))
        evid = d.say("evidence", "Evidence source", options=[("", "Choose")] + intake.EVIDENCE, value=facts.get("evidence", {}).get("says", ""), form="found") if writes else d.field("Evidence source", facts.get("evidence", {}).get("says") or ("The visit note" if wrote else "Not written yet"))
        answered = {"who helps at home": p.get("helper"), "the language spoken at home": p.get("language"), "hazards at the home": p.get("home_hazards")}          # asked and answered while they were registered
        openq = [q for q in br.get("open_questions") or [] if not any(y and n in q["words"] for n, y in answered.items())]; first = openq[0]["words"] if openq else None; now_at = 5 if ruled or made else 3 if facts else 2 if there else 1 if x.state == "Accepted" else 0
        found_ = d.panel("First visit / clinical findings", d.stack(v.path(["Identity", "History", "Assessment", "Plan", "Disposition"], now_at), v.cmp(d.field("Assessment time", f"{when(visit['start'])}" if visit and visit.get("start") else words.nice_day(visit["date"]) if visit else "No first visit made yet"), d.field("Visiting clinician", f"{visit['name']}, {visit['role']}" if visit else "Nobody yet")), box_("priority"), v.cmp(box_("mobility"), evid), box_("help", 2 if writes else 0), box_("medicines", 2 if writes else 0), box_("home", 2 if writes else 0),
            v.call("Open assessment item", first, "warn") if first and not made and not ruled else "", d.note("Nobody can write here yet", f"The first visit is {words.nice_day(visit['date'])}. This opens that day." if visit else "This opens on the day of the first visit.") if k.may_write("fact") and not there and x.state in ("Waiting", "Accepted") else ""), d.tag("Admitted" if ruled == "Admitted" else "Not admitted", "mint" if ruled == "Admitted" else "warn") if ruled else d.tag("Visit made", "mint") if made else d.tag(f"Draft · v{saves}" if saves else "Not started", "violet" if saves else "mute"))
        note_ = d.panel("Written at the first visit", d.stack(*[el("p", e["text"]) for e in wrote if e.get("text")]), f"{visit['name']}, {visit['role']}") if wrote else ""
        # What intake learned, so nobody asks for it again
        line = lambda y: (" " if y and str(y[-1].get("words") if isinstance(y[-1], dict) else y[-1]).endswith(".") else "; ").join(str(z.get("words") or z.get("name") or z) if isinstance(z, dict) else str(z) for z in y) or "Not in the packet" if isinstance(y, (list, tuple)) else str(y) if y not in (None, "", {}) else "Not in the packet"
        where = {n: "" if y == "not in the packet" else line(y) for n, y in (br.get("home") or {}).items()}; meds = br.get("medicines") or {}; facts_ = br.get("facts_known") or []
        home_ = [("Address", p.get("address") or where.get("address")), ("Phone", ", ".join(z for z in (p.get("phone") or where.get("phone"), p.get("phone_kind") and low(p["phone_kind"])) if z)), ("Who helps", helper_line(p) or where.get("helper")), ("Lives", cap(p.get("lives") or "")), ("Language", (p.get("language") or where.get("language") or "") + (", needs an interpreter" if p.get("needs_interpreter") else "")), ("The home", cap(p.get("home_hazards") or "") or cap(where.get("hazards") or "")), ("Equipment", cap(where.get("equipment") or "")), ("Allergies", cap(p.get("allergies") or "")), ("Advance directive", p.get("advance_directive"))]
        learned = d.panel("What intake already knows", d.stack(d.sub("Why home health", cap(line(br.get("why_home")))), d.sub("What the order says", ordered(br)), d.sub("What to look at", j(*[el("div", str(z)) for z in br["look_at"]])) if br.get("look_at") else "", d.rows([(n, y or "Not in the packet") for n, y in home_]),
            d.sub("Medicines the two lists disagree on", j(*[el("div", str(z)) for z in meds["differ"]])) if meds.get("differ") else "", el("details", el("summary", f"Everything the packet says ({len(facts_)})"), d.table(["What", "The packet says", "Page"], [d.R(cap(str(f["fact"])), line(f.get("value")), x.docs.get(f.get("doc_id"), {}).get("kind", "Registration")) for f in facts_])) if facts_ else ""), "Don't ask twice", id="brief") if br else d.panel("What intake already knows", d.txt("Not worked out yet. Read the packet."), id="brief")
        settle = f"Which of these medicines are really in the home? The two lists don't agree on {many(len(meds['differ']), 'medicine')}." if meds.get("differ") else ""
        ask_ = d.panel("Only the home can answer", d.rows([(el("div", el("div", settle if settle and q.get("check") == "medicines" else q["words"]), d.txt(f"From {str(q.get('from') or 'intake')[:1].lower() + str(q.get('from') or 'intake')[1:]}")), d.tag("Ask", "warn")) for q in openq]), many(len(openq), "question")) if openq else ""
        ck = {s: c_["result"] for s, c_ in x.checks}; dayof = lambda t: words.short_day(t)
        marks = [v.time(dayof(b["received_at"]), "Referral received", f"{intake.plain(x.names.get(b.get('office_id'), '')) or 'Office not named'}."), v.time(dayof(b["decided_at"]), f"Referral {x.state.lower()}", f"{x.names.get(b.get('decided_by'), 'Someone who has left')} decided.", "mint" if x.state == "Accepted" else "warn") if b.get("decided_at") else v.time("Now", "Waiting for a yes or no", "Intake has it.", "warn"),
            v.time(dayof(visit["date"]), "First visit made" if made else "First visit today" if visit["date"] == today else "First visit missed" if visit["status"] == "missed" else "First visit planned", f"{visit['name']}, {visit['role']}.", "mint" if made else "cyan") if visit else ""]
        med = ("Done", "mint") if facts.get("medicines") or ck.get("medicines") == "met" else ("Open", "warn")
        right = d.panel("Referral to admission", j(*marks, v.steps([("Order packet", *(("Matched", "mint") if ck.get("order") == "met" else ("Open", "warn"))), ("Contact preference", ", ".join(z for z in (p.get("language"), p.get("phone_kind") and low(p["phone_kind"])) if z) or "Not asked yet", ""), ("Medication review", *med), ("Admission decision", ruled.partition(":")[0] or ("Admitted" if b.get("first_visit") else "Not admitted" if x.state == "Accepted, not admitted" else "Pending"), "")])), x.id)
        sep = d.note("Admission needs a separate decision", "Saying yes to the referral doesn't admit anyone. The clinician decides that in the home, after the assessment.") if not ruled and not made and x.state in ("Waiting", "Accepted") else d.note("Not admitted", ruled.partition(": ")[2] or b.get("decline_reason") or "", "warn") if ruled.startswith("Not") or x.state == "Accepted, not admitted" else ""
        said_ = dict(known, mobility=j(*[el("div", str(z["value"])) for z in facts_ if z["fact"] == "Leaving home"]), medicines=f"The two lists don't agree on {many(len(meds['differ']), 'medicine')}" if meds.get("differ") else "")
        compare = [d.R(l, said_.get(f) or "The packet doesn't say", facts.get(f, {}).get("says") or ("Same as the referral" if known.get(f) and facts else "Not written yet")) for f, l, _ in intake.FOUND if f != "evidence"]
        decide = d.form(url + "/decision", d.say("admit", "Are you admitting?", options=[("", "Choose"), ("yes", "Yes, admit"), ("no", "No, don't admit")], need=True), d.say("why", "If not, why", rows=2, maxlength=300), save="Save the decision") if writes and facts and not ruled else d.txt(f"{x.names.get(facts['admission']['author'], 'The clinician')} decided {when(facts['admission']['written_at'])}: {ruled}.") if ruled else d.txt("Save what you found first. The decision comes after it." if writes else "The visiting clinician decides on the day of the visit.")
        sheets = [d.dialog("review", "The referral against the visit", d.stack(d.table(["", "The referral said", "Found at the visit"], compare), decide)), d.dialog("packet", "Source packet", d.stack(*[d.stack(d.sub(y["kind"], " · ".join(z for z in (words.nice_day(y["dated"]) if y.get("dated") else "No date", y.get("author")) if z)), marked(y["text"], [])) for y in x.docs.values()] or [d.txt("You can't see the pages, or none came.")]))]
        acts = [el("button", "Save draft", cls="btn", form="found") if writes else "", d.btn("Source packet", open="packet"), d.btn("Review assessment", open="review", tone="primary")]
        stat = ("Admitted", "mint") if ruled == "Admitted" or b.get("first_visit") else ("Not admitted", "warn") if ruled or x.state == "Accepted, not admitted" else (x.state, "warn") if x.state != "Accepted" else ("First visit today" if visit["date"] == today else "First visit planned" if visit["date"] > today else "First visit late", "cyan" if visit["date"] >= today else "warn") if visit else ("Nobody is going yet", "warn")
        return k.desk("CL14", j(post(url + "/findings", id="found", hidden=True) if writes else "", v.strip(x.name, f"{x.id} · {many(len(x.docs), 'document')} · {b['branch']} branch", f"{words.short_day(visit['date'])}" if visit else "", d.tag(*stat)), d.cols(1.6, 1, j(found_, note_, learned), j(right, sep, ask_))), actions=acts, dialogs=sheets, ctx=g.ctx)

    def intake_knows(p):
        """What the referral already says about the things a first visit looks at."""
        return {n: y for n, y in dict(help=". ".join(z for z in (helper_line(p), p.get("lives") and f"Lives {p['lives']}") if z), home=p.get("home_hazards") or "").items() if y}
    def ordered(br):
        """What the order asks for. A form's own words are a whole page run together, so those stay in the packet and only the services show."""
        said = " ".join(o["words"] for o in br.get("order") or [] if "." in o["words"]); lines = "; ".join(SERVICE.get(s["discipline"], s["discipline"]) + (f", {join(map(str, s['often']))}" if s.get("often") else "") for s in sorted(br.get("services") or [], key=lambda s: ORDER.index(s["discipline"])))
        return said or (f"{cap(lines)}." + ("" if any(s.get("often") for s in br["services"]) else " It doesn't say how often.") if lines else "Not in the packet")
    def helper_line(p): return ", ".join(z for z in (p.get("helper_name"), p.get("helper") if p.get("helper") != "None" else "Nobody named", p.get("helper_phone")) if z)

    A = "/admissions/<referralId>"
    def at_home(what):
        def keep(f):
            @functools.wraps(f)
            def go(referralId):
                url = f"/admissions/{referralId}/assessment"
                try:
                    with k.seen() as c:
                        b = store.get(c, "referrals", referralId)
                        if not b: return k.refuse(what, None, 404)
                        visit = intake.first_visits(k, g.me["signed_in"], [b["patient_id"]]).get(b["patient_id"])
                        if b.get("decision") != "Accepted" or not visit or visit["status"] in ("done", "missed") or visit["date"] > k.now(c).date().isoformat(): raise Gone("This opens on the day of the first visit, and closes when the visit is charted.")
                        said = f(c, referralId, b, visit); k.note(c, "changed", what, b["patient_id"], referral=referralId)
                except Gone as e: return k.back(str(e), to=url, again=True, box=e.box)
                return k.back(said, to=url)
            return go
        return keep
    @k.change(A + "/findings", writes="fact", only=CLINIC)
    @at_home("First visit findings")
    def save_findings(c, rid, b, visit):
        knows = intake_knows(store.get(c, "patients", b["patient_id"]) or {}); was = intake.findings(c, b["patient_id"], rid); f = {n: y for n, y in request.form.items() if n in {z for z, _, _ in intake.FOUND} and (n in was or " ".join(y.split()) != " ".join(str(knows.get(n, "")).split()))}
        if f.get("evidence") and f["evidence"] not in intake.EVIDENCE: raise Gone("Choose where it came from.")
        n = intake.found(c, me(), rid, f, visit["visit_id"]); return f"Saved. {many(n, 'thing')} written." if n else "Nothing had changed."
    @k.change(A + "/decision", writes="fact", only=CLINIC)
    @at_home("Admission decision")
    def save_decision(c, rid, b, visit):
        f = request.form; intake.decide_admission(c, me(), rid, f.get("admit"), f.get("why", "")[:300], visit["visit_id"]); return "Admitted. The first visit's charting comes next." if f.get("admit") == "yes" else "Written down. Intake closes the referral and tells the office."
