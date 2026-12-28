"""One referral, the way the 1.3 workflow boards draw it: the ten checks (RF01), the four voices (RF02), the 48-hour clock (RF03), the
decision (RF04), and one question to the doctor's office with every question that's waiting (RFQ and RFL, gap DSG-07). The boards'
layout holds the document's content. Everything shown comes from the engine and the packet. The question itself is in question.py."""
import re
from datetime import datetime, timedelta
from flask import g, request
from .. import question as q, store, words
from ..engine.referral import KINDS
from ..rules.dates import day, moment
from . import workflows
from ..ui import flow as f
from ..ui.html import Markup, el, hidden, j, post

LATE = "first-visit"        # a first visit after its time isn't one of the ten checks, and it still has four voices
SLUGS = ["face-to-face", "skilled-need", "homebound", "order", "diagnoses", "medicines", "who-signs", "payer", "getting-there", "other-care"]
LOOK = {"met": ("Met", "mint", "check"), "not met": ("Not met", "warn", "alert"), "can't tell": ("Can't tell", "violet", "search"), "asked": ("Asked", "cyan", "clock")}
SAYS = {"met": "The packet has it", "not met": "Not met", "can't tell": "FAITH can't tell", "asked": "Waiting on the office"}
VOICES = [("documentation", "Documentation", "cyan"), ("order", "Order", "mint"), ("clinician", "Clinician", "warn"), ("twins", "Twins", "violet")]
STATE = {"waiting": ("Waiting", "warn"), "accepted": ("Accepted", "mint"), "declined": ("Declined", "red"), "accepted, not admitted": ("Not admitted", "red")}
SIDE = {"agency": "Ours", "partner": "Theirs", "neither": "Nobody's"}
MAIN = "SN PT OT ST MSW AIDE".split()

def at(t, now):
    """A time the way the boards write it: Today · 8:42 AM, or Dec 23 · 7:42 AM."""
    if not t: return "No time given"
    m = moment(t); d = "Today" if m.date() == now.date() else "Tomorrow" if m.date() == now.date() + timedelta(1) else f"{m:%b %-d}" + (f", {m.year}" if m.year != now.year else "")
    return d if isinstance(t, str) and "T" not in t and " " not in t or (m.hour, m.minute) in ((0, 0), (23, 59)) else f"{d} · {m:%-I:%M %p}"
def on(t, now): return lower(at(t, now))          # the same, in the middle of a sentence
def by(t, now): return "Before the first visit" if not t else f"Was due {lower(at(t, now)).replace(' · ', ' at ')}" if moment(t) < now else at(t, now).replace(" · ", " by ")
def hours(n): n = abs(n); return f"{round(n * 60)} min" if n < 1 else f"{int(n)}h" if n < 72 else f"{int(n // 24)} days"
def many(n, one, more=None): return f"{n} {one if n == 1 else more or one + 's'}"
def lower(t): return t[:1].lower() + t[1:] if t and (t[1:2].islower() and not re.match(r"[A-Z][a-z]{2} \d", t) or t[:2] == "A ") else t
def settled(what): return what.replace("Answer from the office from ", "Answer from ")
def cap(t): return t[:1].upper() + t[1:]
def cut(t, text):
    """Words from a page, with dots after them when they stop in the middle of a sentence or a list."""
    more = (q.flat(text).partition(q.flat(t))[2] if text else "")[:1]; return t if not more or more == "." or t.rstrip()[-1:] in ".?!”\"" else t.rstrip(" ,;:") + "..."
def dot(t): return t if not t or t.rstrip()[-1:] in ".?!”\"" else t.rstrip() + "."
def initials(n): return "".join(x[0] for x in n.split()[:2]).upper()
def doc_id(key): return "page-" + re.sub(r"\W+", "-", key)
def link(ico, text, href, **a): return f.button(text, href, "ghost", ico, **a)

AMOUNT = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?|(?<![\d.])\d{1,3}(?:\.\d+)?\s?%(?=\s*(?:copay|co-pay|coinsurance|co-insurance|after|of (?:the )?(?:allowed|charges?|cost)))|(?<=pays )\d{1,3}(?:\.\d+)?\s?%", re.I)
def plain(x):
    """The same words with no dollar figure in them. What a visit might pay never shows where a referral is looked at (HH-700)."""
    return AMOUNT.sub("(amount left out)", x) if isinstance(x, str) else {k: plain(v) for k, v in x.items()} if isinstance(x, dict) else [plain(v) for v in x] if isinstance(x, list) else x

class Look:
    """One referral, read once for a page. None of it is there unless this person may see it."""
    def __init__(self, k, c, rid):
        self.id, self.k, self.now = rid, k, k.now(c); self.ref = store.get(c, "referrals", rid); self.head = self.ref and store.get(c, "patients", self.ref["patient_id"])
        if not self.head: self.ref = None; return
        self.pid = self.ref["patient_id"]; self.name = f"{self.head['first']} {self.head['last']}"; self.names = k.names(c)
        self.docs = {r["key"]: plain(r["body"]) for r in store.find(c, "documents", self.pid) if not r["body"].get("visit_id")} if k.may("documents") else {}
        done = store.worked(c, "referral", self.pid); self.r = next((r["body"] for r in done if r["key"] == rid), {})
        self.checks = {r["key"].removeprefix(rid + "-"): dict(plain(r["body"]), slug=r["key"].removeprefix(rid + "-")) for r in store.worked(c, "referral-check", self.pid) if r["key"].startswith(rid + "-")}
        self.items = sorted((dict(plain(r["body"]), check=r["body"].get("check") or LATE) for r in store.worked(c, "mismatch-referral", self.pid) if r["key"].startswith(rid + "-")), key=lambda b: (b["state"] != "open", not b.get("interrupts"), "Nurse" not in (b.get("also") or []), str(b.get("due") or "9")))
        self.own = workflows.of(c, rid)          # The agency's own steps on this referral
        self.sees = k.may("outside-request"); self.every = store.find(c, "outside-request", self.pid) if self.sees else []; self.asked = [r for r in self.every if r["body"].get("referral") == rid]
        self.offices = q.offices(c, self.ref) if k.may("referral-offices") else []
        self.state = self.r.get("status") or {"Accepted": "accepted", "Declined": "declined", "Accepted, not admitted": "accepted, not admitted"}.get(self.ref.get("decision"), "waiting"); self.due = self.r.get("first_visit_due") or {}
        self.open = [s for s in SLUGS if self.checks.get(s, {}).get("result", "can't tell") != "met"]
    def title(self, slug): return "First visit" if slug == LATE else self.checks.get(slug, {}).get("question") or slug
    def item(self, slug): return next((b for b in self.items if b.get("check") == slug), None)
    def request(self, slug): return next((r for r in reversed(self.asked) if slug in (r["body"].get("checks") or [])), None)
    def waiting_on(self, slug): r = self.request(slug); return r if r and not r["body"].get("answered_at") else None
    def stand(self, slug):
        """How a check reads today: met, not met, can't tell, or asked and waiting."""
        r = self.checks.get(slug, {}).get("result", "can't tell"); return "asked" if r != "met" and self.waiting_on(slug) else r
    def owner(self, slug):
        """Who has it now, by the job that can settle it."""
        c, i = self.checks.get(slug, {}), self.item(slug); w = self.waiting_on(slug)
        if w: return w["body"]["asked_of"]["person_name"] or w["body"]["asked_of"]["office_name"]
        return (i and i.get("who")) or {"Nurse": "An intake nurse", "Office": "The doctor's office", "First visit's brief": "The clinician at the first visit", "Intake": "Intake"}.get(c.get("goes_to"), "Nobody needs to")
    def due_of(self, slug): i = self.item(slug); return (i and i["state"] == "open" and i.get("due")) or self.due.get("at")
    def can_ask(self, slug): return bool(self.offices) and self.state in ("waiting", "accepted") and self.stand(slug) != "met" and q.askable(self.checks.get(slug) or {}, self.docs)
    def at_once(self, slug): i = self.item(slug); return bool(i and i["state"] == "open" and "Nurse" in (i.get("also") or []) and i.get("due") and i["due"] <= i["opened_at"])
    def needed(self, slug): return "Right away, before the first visit" if self.at_once(slug) and not self.made() else by(self.due_of(slug), self.now)
    def services(self): return " and ".join(words.DISCIPLINE.get(x, x) if n == 0 else words.DISCIPLINE.get(x, x).lower() for n, x in enumerate(sorted(self.ref.get("disciplines") or [], key=lambda x: MAIN.index(x) if x in MAIN else 9))) or "No service named"
    def start(self): return self.ref.get("ordered_start")
    def made(self): return self.due.get("done_at") or self.ref.get("first_visit")          # the visit itself says so before anyone fills in the referral
    def started(self):
        """When the hours the rule gives start: the referral, or the day they're home. None when the order names the day, because no hours are counted then."""
        return {"the referral": self.ref.get("received_at"), "the return home": self.ref.get("home_on")}.get(self.due.get("counted_from"))
    def time(self):
        """Hours gone since the clock started, hours left and hours in all, to the minute. When the order names the day, the first is counted from the referral. None when nothing is running."""
        due, begun = self.due.get("at"), self.started() or self.ref.get("received_at"); h = lambda a, b: (b - a).total_seconds() / 3600
        return (None, None, None) if self.made() or self.state not in ("waiting", "accepted") or not due or not begun else (h(moment(begun), self.now), h(self.now, moment(due)), h(moment(begun), moment(due)))
    def spent(self):
        """The hours gone, in words, and only when they're counted from an hour someone wrote down."""
        gone, _, total = self.time(); s = self.started()
        return "Can't tell" if gone is None else f"{hours(gone)} since the referral" if not s else "Not started" if gone < 0 else f"{hours(gone)} of {round(total)}h" if "T" in s else f"Since {on(s, self.now)}, no hour given"
    def progress(self):
        """(how far along the bar is, the words beside it, tone)."""
        gone, left, total = self.time()
        if self.made(): return 100, f"Made {words.short_day(self.made())}", "mint"
        if self.state == "declined": return 0, "Not needed", "muted"
        if left is None: return 0, "Can't tell", "violet"
        return (100, f"{hours(left)} late", "red") if left < 0 else (min(100, max(2, 100 * gone / (total or 1))), f"{hours(left)} left", "warn" if left < 24 else "cyan")

def page_sheet(x, key, quotes=()):
    """The page itself, with the words a check rests on marked."""
    d = x.docs[key]; t = d.get("text") or ""; spots = sorted({(i, i + len(w)) for w in quotes if w and (i := t.find(w)) >= 0}); out, n = [], 0
    for a, b in spots:
        if a >= n: out += [t[n:a], el("mark", t[a:b])]; n = b
    signed = f"Signed {words.nice_day(d['signed_at'])}" if d.get("signed_at") else "Not signed"
    return f.dialog(doc_id(key), d.get("kind", "Page"), f.stack(f.wrap("small muted", " · ".join(z for z in (words.nice_day(d["dated"]) if d.get("dated") else "No date", d.get("author"), signed) if z)), el("p", *(out + [t[n:]]), cls="doc") if t else f.note("FAITH couldn't read this page", "A person has to read it.", "violet")))

def sheets(x, pages):
    by_doc = {}
    for p in pages:
        if p.get("doc_id") in x.docs: by_doc.setdefault(p["doc_id"], []).append(p.get("words"))
    return [page_sheet(x, d, w) for d, w in by_doc.items()]

def routes(app, k):
    def load(rid, what, need=True):
        """The referral, or the refusal."""
        k.fresh()
        with k.seen() as c:
            x = Look(k, c, rid)
            if x.ref: k.note(c, "read", what, x.pid, referral=rid)
        if not x.ref: return None, k.refuse("Referral", None, 404)
        g.ctx = dict(referralId=rid, patientId=x.pid); return x, None
    def find(c, ctx, more=None):
        """From a menu: this patient's referral, or the one waiting with the least time left, or the newest."""
        if ctx.get("referralId"): return None          # the address already says which one
        pid = ctx.get("patientId"); r = pid and c.execute("select record_key from part where source = 'referrals' and patient_id = %s limit 1", (pid,)).fetchone()
        if not pid: r = c.execute("select record_key from worked_out where source = 'referral' and body->>'status' = 'waiting' order by (body->>'hours_left')::numeric nulls last, record_key limit 1").fetchone() or c.execute("select record_key from part where source = 'referrals' order by known_at desc, record_key limit 1").fetchone()
        return dict(referralId=r["record_key"]) if r else None
    def find_question(c, ctx):
        got = dict(referralId=ctx["referralId"]) if ctx.get("referralId") else find(c, ctx)
        if not got: return None
        r = c.execute("select body->>'check' s from worked_out where source = 'mismatch-referral' and record_key like %s and body->>'state' = 'open' order by body->>'check' = 'order' desc, record_key limit 1", (got["referralId"] + "-%",)).fetchone()
        return dict(got, check=ctx.get("check") or (r and r["s"]) or "order")
    def here(x, tab, **a): return f"/referrals/{x.id}/{tab}" + ("?" + "&".join(f"{n}={v}" for n, v in a.items() if v) if any(a.values()) else "")
    def top(x, title, sid, right):
        return j(f.heading(title, f"{x.name} · {x.pid} · {x.now:%b %-d, %-I:%M %p}", right), f.tabs([("RF01", "Ten checks", here(x, "checks")), ("RF02", "Four voices", here(x, "voices")), ("RF03", "48-hour clock", here(x, "clock")), ("RF04", "Decision", here(x, "decision"))], sid))
    def ask_link(x, slug): return f"/referrals/{x.id}/question/{slug}" if x.sees and k.may_open("RFQ") else None
    def showing(sid, body, x, dialogs=(), **a): return k.flow(sid, body, ctx=g.ctx, dialogs=dialogs, **a)
    def pick(x, slug, among=SLUGS): return slug if slug in among else next((s for s in ([i["check"] for i in x.items if i["state"] == "open"] + x.open) if s in among), SLUGS[0])
    def broken(x): return "" if x.r and x.checks else f.note("FAITH couldn't work out this referral", "Something in it doesn't read right. Go through the packet by hand, and tell whoever looks after FAITH at your agency.", "red")

    # RF01
    @k.screen("RF01", needs=["referrals"], path="/referrals/<referralId>/checks", find=find)
    def ten_checks(referralId):
        x, no = load(referralId, "Referral, ten checks")
        if no: return no
        only = request.args.get("open") == "yes"; shown = x.open if only else SLUGS; slug = pick(x, request.args.get("check"))
        if only and slug not in shown and shown: slug = shown[0]
        def line(s):
            t, tone, ico = LOOK[x.stand(s)]
            return el("a", el("span", f"{SLUGS.index(s) + 1:02}", cls="rfNo"), el("b", x.checks.get(s, {}).get("question") or s), el("span", f.icon(ico, 18), t, cls=tone), f.icon("chevron", 18), cls="rfCheck", href=here(x, "checks", check=s, open="yes" if only else ""), aria_current="true" if s == slug else None)
        n_open = len(x.open); c = x.checks.get(slug, {}); st = x.stand(slug); t, tone, _ = LOOK[st]; pages = list({p["doc_id"]: p for p in reversed(c.get("page") or []) if p.get("doc_id") in x.docs}.values())[::-1]
        listed = f.card("Referral checks", f.wrap("rfList", *[line(s) for s in shown] or [f.wrap("rfCheck muted", "Nothing is open.")]), f.button("All 10" if only else f"{n_open} open", here(x, "checks", check=slug, open="" if only else "yes"), "secondary", "filter"),
            j(el("strong", f"{10 - n_open} of 10 met"), el("span", f"{many(len([p for p in x.r.get('pages') or x.docs.values() if p['kind'] != 'Answer from the office']), 'document')} in the packet", cls="muted")))
        ask, office = ask_link(x, slug), x.can_ask(slug)
        w, i = x.request(slug), x.item(slug); got = ((w or {}).get("body", {}).get("closed_by") or {}).get("doc_id")
        if got in x.docs and got not in [p["doc_id"] for p in pages]: pages.insert(0, dict(doc_id=got, kind=x.docs[got]["kind"], dated=x.docs[got].get("dated"), words=x.docs[got].get("text")))         # what they answered is what settles it
        quotes = [f.row(f.detail(f"{p['kind']}", words.nice_day(p["dated"]) if p.get("dated") else "No date"), link("file", "Open", None, open=doc_id(p["doc_id"]))) for p in pages[:3]]
        said = [el("p", q.theirs(cut(p["words"], x.docs[p["doc_id"]].get("text"))), cls="quote") for p in pages[:2] if p.get("words")]
        if w and ask: act = f.button("See the answer" if w["body"].get("answered_at") else "See the question", f"{ask}?request={w['key']}", "primary", "message")
        elif st != "met" and office and ask: act = f.button("Ask the office", ask, "primary" if c.get("goes_to") == "Office" else "secondary", "send")
        elif pages: act = f.button("Open the page", tone="secondary", ico="file", open=doc_id(pages[0]["doc_id"]))
        else: act = f.button("Compare voices", here(x, "voices", check=slug), "secondary", "arrow")
        closed = c.get("closed_by") or {}
        about = f.card(c.get("question") or "This check", f.stack(f.note(SAYS[st], c.get("why") or "FAITH has nothing on this one.", tone), *said, *(quotes or [f.row("Page", el("b", "Not in the packet"))]),
            *([f.row("Who has it", el("b", x.owner(slug))), f.row("Missing", el("b", cap(", ".join(c["missing"])))) if c.get("missing") else ""] if st != "met" else [f.row("Settled by", el("b", settled(closed["what"])))] if closed.get("what") else []),
            f.detail("Needed", x.needed(slug)) if st != "met" and x.state != "declined" and not x.made() else f.detail("Settled", at(closed["at"], x.now)) if closed.get("at") else f.detail("First visit already made", "This gap holds the claim until it closes.") if st != "met" and x.made() else ""),
            f.pill(f"Check {SLUGS.index(slug) + 1}", tone), act, id="check", data_come_here="" if request.args.get("check") else None)
        label, tn = STATE[x.state]; booked = f"First visit made {words.short_day(x.made())}" if x.made() else "No first visit made yet"
        what = {"waiting": ("Nobody has decided yet", "An open check doesn't hold up care. It holds the claim."), "accepted": (f"Accepted {on(x.ref.get('decided_at'), x.now)}", booked), "declined": (f"Declined {on(x.ref.get('decided_at'), x.now)}", x.ref.get("decline_reason") or "No reason written yet")}.get(x.state, ("Seen and not admitted", x.ref.get("decline_reason") or booked))
        decide = f.card("Intake decision", f.detail(*what), f.pill(label, tn), link("arrow", "Review decision", here(x, "decision")))
        return showing("RF01", j(top(x, "Referral review", "RF01", f.button("Compare voices", here(x, "voices", check=slug if x.item(slug) else ""), "primary", "arrow")), broken(x), ribbon(x), f.split(listed, f.stack(about, workflows.card(k, x.id, x.own), decide))), x, sheets(x, pages))

    def ribbon(x):
        pct, said, tone = x.progress(); nxt = next((i for i in x.items if i["state"] == "open"), None); slug = nxt["check"] if nxt else next(iter(x.open), None)
        turn = f.detail(x.needed(slug).split(",")[0] if not x.made() else "Still open", f"{x.title(slug)} · {'Asked' if x.waiting_on(slug) else (x.checks.get(slug, {}).get('goes_to') or 'Intake').replace('First visit' + chr(39) + 's brief', 'First visit')}") if slug and x.state != "declined" else f.detail("Nothing is waiting", "Every check is met" if not x.open else "This referral is closed")
        first = "First visit" if x.made() or x.state == "declined" else "First visit due"
        return el("a", f.wrap("rfLeft", f.wrap("rfAvatar", initials(x.name)), f.detail(x.name, f"{x.services()} · {x.head['branch']}")), f.wrap("rfProgress", f.between(el("b", first), el("b", said, cls=tone)), f.wrap("rfBar", el("i", style=f"width:{pct:.4g}%"))),
            f.wrap("rfLeft", f.icon("clock", 23), turn, f.icon("chevron")), cls="rfRibbon", href=here(x, "clock"))

    # RF02
    @k.screen("RF02", needs=["referrals"], path="/referrals/<referralId>/voices", find=find)
    def four_voices(referralId):
        x, no = load(referralId, "Referral, four voices")
        if no: return no
        slug = pick(x, request.args.get("check"), SLUGS + [i["check"] for i in x.items]); c, i = x.checks.get(slug, {}), x.item(slug); v = (i or {}).get("four_voices") or c.get("four_voices") or {}; st = x.stand(slug); pages = [p for p in c.get("page") or [] if p.get("doc_id") in x.docs]
        others = [s for s in dict.fromkeys([b["check"] for b in x.items] + ([slug] if not i else []))]
        chips = f.wrap("cnFilter", *[el("a", x.title(s), href=here(x, "voices", check=s), aria_current="true" if s == slug else None) for s in others]) if len(others) > 1 else ""
        see = link("clock", "See the clock", here(x, "clock")) if slug == LATE else link("arrow", "See the check", here(x, "checks", check=slug))
        def source(name, b):
            """The page behind a voice, when there is one."""
            key = b.get("doc_id") or next((p["doc_id"] for p in pages if p["kind"] in str(b.get("from")) or (name == "order") == ("order" in p["kind"].lower() and "note" not in p["kind"].lower()) and name in ("order", "documentation")), None)
            return link("file", "Source", None, open=doc_id(key)) if key in x.docs else see
        def voice(name, title, tone):
            b = v.get(name) or {}; blank = b.get("blank") or (None if b.get("says") else "Nothing is on file."); who = b.get("from") or ("Nobody yet" if blank else "The packet")
            return f.card(title, f.stack(el("b", who, cls="muted" if blank else tone), el("p", dot(blank or cut(b["says"], (x.docs.get(b.get("doc_id")) or {}).get("text"))))), f.pill("Blank" if blank else at(b.get("at"), x.now) if b.get("at") else "No date", "warn" if blank else tone), j(el("span", "Nothing is guessed" if blank else x.title(slug), cls="small muted"), source(name, b) if not blank else see))
        if i: say = f.note(i["sentence"], (f"Settled {on(i.get('closed_at'), x.now)} by {closed_words(i)}." if i["state"] == "closed" else f"{x.owner(slug)} can settle it. " + (f"It closes with {lower(i['closes_with'])}" if i.get("closes_with") else "")).rstrip(".") + ".", "mint" if i["state"] == "closed" else "warn")
        elif st == "met": say = f.note("The voices agree", "Nobody needs to do anything about this one.", "mint")
        else: say = f.note(c.get("why") or "FAITH can't tell", f"{x.owner(slug)} can settle it.", "violet")
        told = [b for b in x.ref.get("family_said") or [] if b["check"] == slug]; heard = [f"“{b['words']}” {b['who']}, {on(b['at'], x.now)}." for b in told] + [f"“{w['says']}” {w['from']}" + (f", {on(w['at'], x.now)}." if w.get("at") else ".") for w in [(i or {}).get("family")] if w]
        family = f.note("The patient and family", j(*[el("span", h, style="display:block") for h in heard]) if heard else "Nothing from them is in the record yet, so FAITH doesn't say what they think.", "cyan")
        extra = [p for b in v.values() if isinstance(b, dict) and b.get("doc_id") in x.docs for p in [dict(doc_id=b["doc_id"], words=b.get("says"))]]
        ask = ask_link(x, slug); say_so = k.may_write("referrals"); go = f.wrap("actions", f.button("See the question" if x.request(slug) else "Ask the office", ask, "secondary", "send") if ask and (x.request(slug) or x.can_ask(slug)) else "", f.button("Write down what they said", tone="ghost", ico="edit", open="family") if say_so else "")
        tell = f.dialog("family", "What the patient or family said", f.form(f"/referrals/{x.id}/family", f.say("who", "Who said it", need=True, hint="A name, and who they are to the patient."), f.say("words", "Their own words", rows=4, need=True, hint=f"It appears separately beside {x.title(slug)}. It never changes what a page or a clinician says."), save="Save their words", check=slug))
        return showing("RF02", j(top(x, "Four voices", "RF02", f.button("View clock", here(x, "clock"), "primary", "arrow")), broken(x), chips, f.wrap("halves", *[voice(*n) for n in VOICES]), say, family, go), x, sheets(x, pages + extra) + ([tell] if say_so else []))
    def closed_words(i): b = i.get("closed_by"); b = settled(b.get("what") or "a new page") if isinstance(b, dict) else b or "a new page"; return words.a(lower(b)) if not re.match(r"(a|an|the) ", b, re.I) else lower(b)

    @k.change("/referrals/<rid>/family", writes="referrals")
    def family_said(rid):
        """The patient's or family's own words, kept apart from every page and every clinician's finding (HH-654)."""
        v = request.form; who, said, slug = v.get("who", "").strip()[:120], v.get("words", "").strip()[:2000], v.get("check"); to = f"/referrals/{rid}/voices?check={slug}"
        with k.seen() as c:
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", (rid,)); b = store.get(c, "referrals", rid)
            if not b or slug not in SLUGS + [LATE]: return k.refuse("Referral", None, 404)
            if not who or not said: return k.back("Say who it was and what they said.", to=to)
            store.put(c, "referrals", rid, dict(family_said=(b.get("family_said") or []) + [dict(check=slug, who=who, words=said, at=k.now(c).isoformat(), by=g.me["person_id"])]), b["patient_id"], why="Wrote down what the patient or family said"); k.note(c, "changed", "Wrote down what the patient or family said", b["patient_id"], check=slug)
        return k.back("Saved as a separate entry in their own words.", to=to)

    # RF03
    @k.screen("RF03", needs=["referrals"], path="/referrals/<referralId>/clock", find=find)
    def clock(referralId):
        x, no = load(referralId, "Referral, 48-hour clock")
        if no: return no
        r, ref = x.r, x.ref; gone, left, total = x.time(); ev = []; base = str(x.due.get("counted_from") or "")
        def add(t, title, under, tone): t and ev.append((moment(t), t, title, under, tone))
        add(ref.get("received_at"), "Referral received", f"{many(len([p for p in r.get('pages') or [] if p['at'] <= (r['arrived'].get('landed') or p['at'])]), 'document')} from {next((o['office_name'].replace(' (made up)', '') for o in x.offices if o['office'] == ref.get('office_id')), 'the office')}.", "mint")
        if ref.get("home_on"): add(ref["home_on"], "Home from the hospital" if day(ref["home_on"]) <= x.now.date() else "Going home from the hospital", "The packet gives the day and no time.", "mint")
        for key, d in x.docs.items():
            if d.get("known_at") and ref.get("received_at") and moment(d["known_at"]) > moment(ref["received_at"]) + timedelta(hours=1) and (not x.made() or d["known_at"][:10] <= x.made()[:10]): add(d["known_at"], d["kind"], f"From {d.get('author') or 'the office'}. The clock keeps running.", "cyan")
        for a in x.asked:
            b = a["body"]; add(b.get("sent_at"), "Question sent", f"To {b['asked_of'].get('person_name') or b['asked_of']['office_name']}. The clock keeps running.", "cyan")
        add(ref.get("decided_at"), {"declined": "Declined"}.get(x.state, "Accepted"), f"By {x.names.get(ref.get('decided_by'), 'the agency')}." + (f" {ref['decline_reason']}." if ref.get("decline_reason") else ""), "red" if x.state == "declined" else "mint")
        if ref.get("office_told_at"): add(ref["office_told_at"], "The office was told", f"By {str(ref.get('office_told_how') or 'phone').lower()}.", "mint")
        live = not x.made() and x.state in ("waiting", "accepted")
        if live:
            add(x.now.isoformat(), "Now", (f"{hours(gone)} since the {'clock started' if x.started() else 'referral'}. " if gone is not None and gone >= 0 and "T" in (x.started() or "T") else "The clock hasn't started. " if gone is not None and gone < 0 else "") + f"{many(len(x.open), 'check is', 'checks are')} still open.", "warn")
            for i in x.items:
                if i["state"] == "open" and i.get("due"): add(i["due"], x.title(i["check"]), f"{x.owner(i['check'])} has it." + (" It can't wait for the first visit." if x.at_once(i["check"]) else " It's past its time." if moment(i["due"]) < x.now else ""), "red" if moment(i["due"]) < x.now else "warn")
            add(x.due.get("at"), "First visit due", f"The last {'day' if '23:59' in str(x.due.get('at')) else 'moment'} that's on time.", "red" if left is not None and left < 0 else "muted")
        elif x.made(): late = x.item(LATE); add(x.made(), "First visit made", late["sentence"] if late else "The clock stops here.", "red" if late else "mint")
        for b in x.own:
            if b["state"] == "done": add(b["answer"]["at"], b["name"], f"A step of ours. {b['answer']['name']} did it.", "mint")
            elif b["state"] != "not needed" and b["due"]: add(b["due"], b["name"], f"A step of ours. {workflows.who_has(b)} has it." + (" It's past its time." if b["late"] else ""), "red" if b["late"] else "warn")
        ev.sort(key=lambda z: (z[0], z[2] == "First visit made"))
        line = f.card("Referral timeline", f.wrap("rfLine", *[f.wrap("rfEvent", el("span", at(t, x.now), cls=tone), f.detail(title, under)) for _, t, title, under, tone in ev]), f.pill("Agency time"))
        pct, said, tone = x.progress(); ring_tone = {"cyan": "cyan", "warn": "warn", "red": "red", "mint": "mint"}.get(tone, "violet"); share = 48 if x.made() else 48 * max(0, min(1, left / total)) if left is not None and total and total > 0 else 0
        big = "Made" if x.made() else "Closed" if x.state == "declined" else "?" if left is None else hours(left)
        ring = f.wrap("rfClock", Markup('<svg width="148" height="148" viewBox="0 0 120 120" role="img" aria-label="{}"><circle cx="60" cy="60" r="52" fill="none" stroke="#274157" stroke-width="10"/>{}</svg>').format(said, Markup('<circle cx="60" cy="60" r="52" stroke="var(--{})" stroke-width="10" pathLength="48" stroke-dasharray="{} 48" transform="rotate(-90 60 60)" fill="none" stroke-linecap="round"/>').format(ring_tone, f"{share:.4g}") if share else ""), el("strong", big, style="font-size:1.35rem" if len(big) > 4 else None))
        # Name the direction of the clock in words, including when no time remains.
        status = "First visit made" if x.made() else "Referral declined" if x.state == "declined" else "No deadline available" if left is None else "First visit overdue" if left < 0 else "First visit due now" if left == 0 else "Until the first visit is due"
        ring = f.stack(ring, el("b", status, style="text-align:center"))
        rows = [f.row("Counted from", el("b", cap(base) or "Can't tell"))]
        if live and gone is not None: rows.append(f.row("Elapsed", el("b", x.spent())))
        rows += [f.row("Due", el("b", at(x.due.get("at"), x.now)))] + [f.row("Start the order asks for", el("b", at(x.start(), x.now) if x.start() else "None given"))]
        soon = min((i for i in x.items if live and i["state"] == "open" and i.get("due") and moment(i["due"]) <= max(x.now, moment(x.due.get("at") or i["due"]))), key=lambda i: (not x.at_once(i["check"]), moment(i["due"])), default=None)
        near = f.note("One thing can't wait" if x.at_once(soon["check"]) else "Something is late" if moment(soon["due"]) < x.now else "Something is due sooner" if str(soon["due"]) < str(x.due.get("at")) else "Also due by then", f"{x.title(soon['check'])}. {x.owner(soon['check'])} " + ("settles it right away, before the first visit." if x.at_once(soon["check"]) else f"has it. {x.needed(soon['check'])}. The first visit doesn't wait for it."), "red" if x.at_once(soon["check"]) or moment(soon["due"]) < x.now else "warn") if soon else f.note("Late", f"The first visit was due {on(x.due.get('at'), x.now)}. Write down why, and make it as soon as it's safe.", "red") if live and left is not None and left < 0 else ""
        told = ref.get("review_asked_at"); can = k.may_write("referrals") and live
        foot = f.button("A manager was asked", tone="secondary", ico="flag", off=f"Asked {on(told, x.now)} by {x.names.get(ref.get('review_asked_by'), 'intake')}") if told else f.button("Ask a manager to look", tone="secondary", ico="flag", open="review") if can else link("arrow", "Review decision", here(x, "decision"))
        rule = f.note("The rule", dot(cap(x.due.get("words") or "No rule covers this one, so FAITH can't tell when it's due")) + " FAITH goes by the rule in force the day the clock started.", "cyan")
        remain = f.card("Time overdue" if live and left is not None and left < 0 else "Time remaining" if live else "Time", f.stack(ring, *rows, near), f.pill("Late" if live and left is not None and left < 0 else "48 hours" if not x.start() else "Ordered day", "red" if live and left is not None and left < 0 else "violet"), foot)
        ask = f.dialog("review", "Ask a manager to look", f.stack(f.detail(f"{x.head['branch']} branch", "It shows on this referral until someone decides. It doesn't accept anything, and the clock keeps running."), f.form(f"/referrals/{x.id}/review", f.say("why", "What you need from them", rows=3, need=True), save="Ask")))
        return showing("RF03", j(top(x, "Review clock", "RF03", f.button("Review decision", here(x, "decision"), "primary", "arrow")), broken(x), f.split(line, f.stack(remain, rule))), x, [ask] if can and not told else [])

    @k.change("/referrals/<rid>/review", writes="referrals")
    def ask_a_manager(rid):
        why = request.form.get("why", "").strip()[:500]
        with k.seen() as c:
            b = store.get(c, "referrals", rid)
            if not b: return k.refuse("Referral", None, 404)
            if not why: return k.back("Say what you need from them.", to=f"/referrals/{rid}/clock")
            store.put(c, "referrals", rid, dict(review_asked_at=k.now(c).isoformat(), review_asked_by=g.me["person_id"], review_why=why), b["patient_id"], why="Asked a manager to look at a referral"); k.note(c, "changed", "Asked a manager to look at a referral", b["patient_id"], why=why)
        return k.back("Asked. It shows on this referral until someone decides.", to=f"/referrals/{rid}/clock")

    # RF04
    @k.screen("RF04", needs=["referrals"], path="/referrals/<referralId>/decision", find=find)
    def decision(referralId):
        """The need, the caseload, the staffing and the skills. No payment figure, plan or partner result is read for this page (HH-700)."""
        x, no = load(referralId, "Referral, decision")
        if no: return no
        ref, waiting, may = x.ref, x.state == "waiting", k.may_write("referrals")
        with k.seen() as c:
            week = (x.now.date() - timedelta(x.now.weekday())).isoformat(); room = {r["body"]["discipline"]: r for r in store.find(c, "open-capacity", branch=x.head["branch"], week_of=week)} if k.may("open-capacity") else {}
            people = c.execute("select person_id, name, role from person where active and kind = 'person' and branch = %s and role in ('Intake nurse', 'Intake coordinator', 'Patient care manager', 'Branch manager', 'Scheduler') order by role, name", (x.head["branch"],)).fetchall()
        n = len(x.open); desk = k.url("OP03", referralId=x.id) + "#decide" if "OP03" in k.live.made and k.may_open("OP03") else None; label, tone = STATE[x.state]
        told = f"{at(ref['office_told_at'], x.now)}, by {str(ref.get('office_told_how') or 'phone').lower()}" if ref.get("office_told_at") else "Not yet" if x.state != "waiting" else "When it's decided"
        lead = f.note("Open checks don't hold up care", f"{many(n, 'check is', 'checks are')} open. {'It holds' if n == 1 else 'They hold'} the claim, and the first visit can still happen on time.", "warn") if n else f.note("Every check is met", "Decide on the need, the caseload, the staffing and the skills.", "mint")
        if waiting:
            field = lambda name, box: el("label", name, box, cls="rfField")
            body = f.stack(lead, post(f"/referrals/{x.id}/waiting", f.stack(field("Reason", el("textarea", ref.get("waiting_reason") or "", name="why", rows=4, required=True, placeholder="What has to happen before someone says yes or no")),
                f.halves(field("Next owner", el("select", *[el("option", f"{p['name']}, {words.low(p['role'])}", value=p["person_id"], selected=p["person_id"] == (ref.get("owner") or g.me["person_id"])) for p in people], name="owner")), field("Follow up by", el("input", type="datetime-local", name="by", value=(ref.get("follow_up_at") or x.due.get("at") or x.now.isoformat())[:16], min=x.now.isoformat()[:16], required=True))), el("div")), id="waiting"))
            foot = j(link("", "Review checks", here(x, "checks")), f.wrap("actions", el("button", "Keep it waiting", cls="action secondary", form="waiting") if may else "", f.button("Accept or decline", desk, "primary", "check") if desk else ""))
        else:
            who = x.names.get(ref.get("decided_by"), "The agency"); body = f.stack(f.note("The office hasn't been told", "They hear the same day. Call them, then write it down.", "red") if x.state == "declined" and not ref.get("office_told_at") else lead if x.state == "accepted" else f.note(label, ref.get("decline_reason") or "No reason written yet", tone if tone != "red" else "warn"),
                el("div", f.row("Decided", el("b", at(ref.get("decided_at"), x.now))), f.row("By", el("b", who)), f.row("Reason", el("b", ref["decline_reason"])) if ref.get("decline_reason") else "", el("p", f"“{ref['decline_words']}”", cls="quote") if ref.get("decline_words") else ""))
            foot = j(link("", "Review checks", here(x, "checks")), f.button("Open it on the referral desk", desk, "secondary", "arrow") if desk else "")
        left = f.card("Disposition", body, f.pill("Kept waiting" if waiting and ref.get("waiting_reason") else label, tone), foot)
        rows = [f.row(f.detail(x.checks.get(s, {}).get("question", s), x.owner(s)), link("chevron", "Review", here(x, "checks", check=s))) for s in x.open]
        need = [f.row("Why home health", el("b", (ref["reason"][:1].upper() + ref["reason"][1:]) if ref.get("reason") else "Not in the packet")), f.row("Area", el("b", f"{x.head['branch']} branch"))]
        for s in sorted(ref.get("disciplines") or [], key=lambda s: MAIN.index(s) if s in MAIN else 9):
            r = room.get(s); o = r and r["body"]["openings_for_new_patients"]; need.append(f.row(f.detail(words.DISCIPLINE.get(s, s), f"As of {on(r['last_known'], x.now)}" if r else ""), el("b", many(o, "opening") + " this week" if r else "Can't tell", cls=None if o else "warn")))
        out = [f.row("Referral", el("b", label)), f.row("First visit", el("b", f"Made {words.short_day(x.made())}" if x.made() else "Booked" if ref.get("first_visit_id") else "Not booked")), f.row("Office told", el("b", told)), f.row("Manager review", el("b", f"Asked {on(ref['review_asked_at'], x.now)}" if ref.get("review_asked_at") else "Not asked"))]
        right = f.stack(f.card("Open checks", el("div", *rows) if rows else el("p", "None. Every check is met.", cls="muted")), f.card("Outcome", el("div", *out)), f.card("Need and staffing", el("div", *need)))
        return showing("RF04", j(top(x, "Intake decision", "RF04", f.pill({"waiting": "Nobody has decided"}.get(x.state, label), tone)), broken(x), f.split(left, right)), x)

    @k.change("/referrals/<rid>/waiting", writes="referrals")
    def keep_waiting(rid):
        v = request.form; why = v.get("why", "").strip()[:500]; to = f"/referrals/{rid}/decision"
        with k.seen() as c:
            b, now = store.get(c, "referrals", rid), k.now(c)
            if not b: return k.refuse("Referral", None, 404)
            try: when = datetime.fromisoformat(v.get("by", ""))
            except ValueError: return k.back("Pick a day and a time to follow up.", to=to)
            who = c.execute("select name from person where person_id = %s and active", (v.get("owner"),)).fetchone()
            if not why or not who: return k.back("Say why it's waiting and who has it next.", to=to)
            if when <= now: return k.back("Pick a time that hasn't passed.", to=to)
            if b.get("decision"): return k.back("Someone already decided this one.", to=to)
            store.put(c, "referrals", rid, dict(waiting_reason=why, owner=v["owner"], follow_up_at=when.isoformat()), b["patient_id"], why="Kept a referral waiting"); k.note(c, "changed", "Kept a referral waiting", b["patient_id"], why=why, owner=v["owner"])
        return k.back(f"Saved. {who['name']} has it next. The clock keeps running.", to=to)

    # RFQ. The screen the boards don't have, in the same pieces
    k.live.add("RFQ", path="", needs=["referrals", "outside-request"], only=None, find=find_question); k.live.made["RFQ"].update(title="Question to the office", area="Referral review", edition="flow", role="Intake nurse", purpose="Ask a doctor's office one question about two pages that don't agree.", rule="It quotes both pages, always allows neither, and never says which answer the agency expects.")
    def chosen(x, v):
        """The pages a person picked to quote, with whole sentences, or None for the ones FAITH found."""
        said = lambda d, w: q.whole(d.get("text"), w) or w
        s = [dict(doc_id=i, kind=x.docs[i]["kind"], dated=x.docs[i].get("dated"), words=said(x.docs[i], v.get(f"said{n}", "").strip()[:1000])) for n in (1, 2) if (i := v.get(f"page{n}")) in x.docs and x.docs[i].get("kind") in KINDS]
        return s or None
    def to_whom(x, slug, v): return next((o for o in x.offices if o["office"] == v.get("to")), None) or q.right_office(slug, x.offices)
    def made(x, slug, v):
        """The question as it stands, with the words a person may have changed, and the five checks on it."""
        to, by_us = to_whom(x, slug, v), f"{g.me['name']}, {words.low(g.me['role'])}\n{k.s['name']}"; d = q.draft(x.checks.get(slug) or dict(slug=slug), x.docs, x.name, x.head.get("birth_date"), by_us, chosen(x, v)); d["words"] = (v.get("words") or d["words"]).replace("\r\n", "\n").strip()[:4000]
        return d, to, q.five(d["words"], d["says"], d["choices"], x.docs, q.open_ones(x.every, to), x.now.date(), d["names"], d["alone"])
    def letter(text, ask):
        """The exact words that go out, with the quotes, the question and the choices set apart."""
        out = []
        for i, p in enumerate(text.split("\n\n")):
            first, _, rest = p.partition("\n")
            if rest.startswith("“") and rest.endswith("”"): out.append(el("blockquote", el("span", f.icon("file", 19), first.rstrip(":"), cls="adp-tagline"), el("p", rest, cls="adp-copy"), cls="adp-quote", style="margin:0"))
            elif p.startswith(q.BOX.strip()): out.append(f.wrap("rfChoices", *[el("div", el("i"), el("span", l.removeprefix(q.BOX.strip()).strip())) for l in p.split("\n")]))
            elif p == ask: out.append(el("h3", p, cls="adp-question"))
            else: out.append(el("p", p, cls="doc" + ("" if i == 0 else " muted"), style="font-weight:700" if i == 0 else None))
        return f.stack(*out)
    def office_line(o): return f"{o['person_name']}, {o['office_name'].replace(' (made up)', '')}" if o.get("person_name") else o["office_name"].replace(" (made up)", "")

    @k.screen("RFQ", path="/referrals/<referralId>/question/<check>")
    def the_question(referralId, check): return question_page(referralId, check, request.args)
    def question_page(rid, slug, v, failed=False):
        x, no = load(rid, "Question to an office")
        if no: return no
        if slug not in SLUGS: return k.refuse("A check that isn't one of the ten", x.pid, 404)
        g.ctx["check"] = slug; c = x.checks.get(slug, {}); name = c.get("question") or slug; url = f"/referrals/{x.id}/question/{slug}"
        head = lambda *r: top(x, "Question to the office", None, j(link("arrow", "All questions", "/referrals/questions"), *r))
        r = next((r for r in x.asked if r["key"] == v.get("request")), None) or (None if v.get("page1") or v.get("words") else x.waiting_on(slug))
        if not r and x.can_ask(slug): d, to, five = made(x, slug, v); again = q.answered_before(x.asked, slug, d["says"]); r = again if not v.get("page1") else None
        if r: return asked(x, slug, r, head, name)
        if not x.can_ask(slug):
            why = ("Nothing to ask", f"{name} is met. {c.get('why', '')}", "mint") if c.get("result") == "met" else ("This referral is closed", f"{STATE[x.state][0]}, so nothing goes out about it.", "warn") if x.state not in ("waiting", "accepted") else ("Not yet", c.get("why", ""), "warn") if c.get("at_arrival") is None and c else ("This one isn't for the office", f"{c.get('why', '')} {x.owner(slug)} can settle it.", "violet") if x.offices else ("No office to ask", "The packet doesn't say which office sent it. Intake has to find out first.", "warn")
            return showing("RFQ", j(head(), f.card(name, f.stack(f.note(*why)), "", link("arrow", "Back to the check", f"/referrals/{x.id}/checks?check={slug}"))), x)
        good = all(z["ok"] for z in five) and not again; keep = {n: v[n] for n in ("page1", "said1", "page2", "said2") if v.get(n)}; may = k.may_write("outside-request"); bad = [z for z in five if not z["ok"]]
        way = q.WAY.get(to["way"], "by " + to["way"].lower()); wait = next((r for r in q.open_ones(x.every, to) if r in x.asked), None)
        send = f.do(f"Send it {way}", url + "/send", "primary", "send", ask=f"Send this question to {office_line(to)}? It's a stand-in, so nothing really goes out.", off=None if good and may else "Your job can read this and not send it" if not may else "They already answered this one. Quote other pages first" if again else "Fix what's marked first", to=to["office"], words=d["words"], **keep)
        left = f.card("What goes out", f.stack(f.note("It didn't go", bad[0]["why"], "red") if failed and bad else f.note("They already answered this one", "The same question isn't asked twice. Quote other pages first.", "warn") if again else "", letter(d["words"], d["ask"])), f.pill("Changed by hand" if v.get("words") else "Draft", "cyan"), j(f.wrap("actions", f.button("Change the words", tone="ghost", ico="edit", open="words"), f.button("Quote other pages", tone="ghost", ico="file", open="pages")), send))
        listed = f.wrap("rfList", *[f.wrap("rfCheck", el("span", f.icon("check" if z["ok"] else "alert", 20), cls="mint" if z["ok"] else "warn"), f.detail(z["name"], z["why"])) for z in five])
        others = [f.row(f.detail(office_line(o), ("Wrote the order" if o["writes"] else "Will follow the care" if o["person"] else "Sent the referral") + " · " + o["way"]), f.pill("Goes here", "mint") if o["office"] == to["office"] else f.button("Ask them", f"{url}?to={o['office']}", "ghost")) for o in x.offices]
        right = f.stack(f.card("Five checks before it goes", listed, f.pill(f"{len(five) - len(bad)} of 5", "mint" if good else "warn"), link("message", "See the question that's waiting", f"/referrals/{x.id}/question/{(wait['body'].get('checks') or [slug])[0]}?request={wait['key']}") if wait else ""),
            f.card("Where it goes", el("div", *others, f.row("What it settles", el("b", name)), f.row("Needed", el("b", x.needed(slug).split(",")[0] if not x.made() else "Before the claim")))), f.note("A stand-in", "This office is made up. Nothing leaves FAITH. It writes the question down as sent, and a person types in what comes back.", "violet"))
        edit = f.dialog("words", "Change the words", f.stack(el("p", "Leave the quotes and the last choice as they are. FAITH checks all five things again.", cls="muted"), f.form(url + "/check", f.say("words", "What goes out", rows=16, value=d["words"], need=True), save="Check it again", to=to["office"], **keep)))
        opts = [(i, f"{b['kind']}, {words.short_day(b['dated'])}") for i, b in sorted(x.docs.items(), key=lambda z: str(z[1].get("dated"))) if b.get("text") and b.get("dated") and b.get("kind") in KINDS]; had = d["says"] + [{}] * (2 - len(d["says"]))
        pages = f.dialog("pages", "Quote other pages", f.stack(el("p", "Copy the words exactly as the page has them.", cls="muted"), f.form(url + "/check", *[z for n, s in enumerate(had, 1) for z in (f.say(f"page{n}", "First page" if n == 1 else "Second page", options=opts, value=s.get("doc_id") or ""), f.say(f"said{n}", "What it says", rows=3, value=s.get("words") or "", need=True))], save="Use these", to=to["office"])))
        return showing("RFQ", j(head(), broken(x), f.split(left, right)), x, [edit, pages], code=409 if failed else 200)

    def asked(x, slug, r, head, name):
        """A question that went out: what it said, where it went, and what came back."""
        b, now = r["body"], x.now; got = b.get("answered_at"); url = f"/referrals/{x.id}/question/{slug}"; to = b["asked_of"]; tried = (b.get("ways_tried") or [{}])[-1]; due = (b.get("clock") or {}).get("due"); late = due and not got and moment(due) < now
        left = f.card("What went out", letter(b["words"], b.get("about")), f.pill("Answered" if got else f"Sent {on(b['sent_at'], now)}", "mint" if got else "warn"), j(el("span", f"By {(b.get('our_owner') or {}).get('name', 'intake')}, {q.WAY.get(tried.get('way'), '')}", cls="small muted"), link("clipboard", "See the check", f"/referrals/{x.id}/checks?check={slug}")))
        may = k.may_write("outside-request") and k.may_write("documents"); cl = b.get("closed_by") or {}; met = x.checks.get(slug, {}).get("result") == "met"; pages = sorted((i for i, d in x.docs.items() if d.get("answers") == r["key"]), key=lambda i: x.docs[i]["known_at"]); sheet = [page_sheet(x, i) for i in pages]
        def form(first):
            """What came back, as a person writes it down. An answer isn't always an order, so someone says whether it meets the check."""
            picks = [f.wrap("", *[el("label", el("input", type="radio", name="choice", value=c, required=True), el("span", c), cls="tick") for c in b["choices"]])] if first else []
            meets = f.say("meets", "Does their answer meet this check?", options=[("", "Pick one"), ("yes", "Yes, their answer meets it"), ("no", "No, the check stays open")], need=True) if slug in q.READS else el("p", "This check needs the page itself, so it closes when that comes in.", cls="muted")
            return f.form(f"{url}/answer", *picks, f.say("own", "Their own words", rows=4, need=not first, hint="Write it word for word. If they picked neither, this has to say what's right." if first else "The signed copy, or whatever else they sent."), f.say("who", "Who answered", value=(to.get("person_name") if first else b.get("who_got_it")) or "", need=True), f.say("signed", "They signed it", "checkbox"), meets, save="Save the answer", request=r["key"])
        def back(i):
            """One thing they sent, in their words."""
            d = x.docs[i]; own = not q.ticked(d.get("text")); return el("blockquote", el("span", f.icon("check", 19), (cl.get("picked") if i == pages[0] and own else None) or ("In their own words" if own else "They ticked a choice"), cls="adp-tagline"), el("p", q.theirs(d.get("text")), cls="adp-copy"),
                el("p", f"{d.get('author') or 'Nobody named'}, {on(d.get('known_at'), now)}. {'Signed' if d.get('signed_at') else 'Not signed'}.", cls="small muted"), link("file", "Open the page", None, open=doc_id(i), style="justify-self:start"), cls="adp-quote adp-proposed", style="margin:0")
        if got:
            more = may and not met and not cl.get("settles", [slug])
            came = f.card("What came back", f.stack(*map(back, pages), f.note("This check is met now", x.checks[slug].get("why", ""), "mint") if met else f.note(f"{name} is still open", "The same question isn't asked twice. Write down what else they send, call them, or ask about other pages.", "warn")),
                f.pill("Answered", "mint"), j(f.button("Something more came back", tone="secondary", ico="edit", open="more") if more else "", f.button("Ask about other pages", f"{url}?page1=new", "ghost", "send") if not met else ""))
            if more: sheet.append(f.dialog("more", "Something more came back", form(False)))
        elif may: came = f.card("What came back", form(True), f.pill("Late" if late else "Waiting", "red" if late else "warn"))
        else: came = f.card("What came back", el("p", "Nothing yet.", cls="muted"), f.pill("Waiting", "warn"))
        went = f.card("Where it went", el("div", f.row("To", el("b", f"{to.get('person_name') or ''}, {to['office_name'].replace(' (made up)', '')}".strip(", "))), f.row("How", el("b", tried.get("way", ""))), f.row("Sent", el("b", at(b["sent_at"], now))), f.row("Needed", el("b", at(due, now) if due else "Before the first visit")), f.row("Next try", el("b", at((b.get("next_try") or {}).get("at"), now))) if not got else ""))
        return showing("RFQ", j(head(), f.split(left, f.stack(came, went, f.note("A stand-in", "Nothing left FAITH. This office is made up.", "violet")))), x, sheet)

    @k.change("/referrals/<rid>/question/<slug>/check", writes="outside-request")
    def check_a_question(rid, slug): return question_page(rid, slug, request.form) if k.may_open("RFQ") else k.refuse("Question to an office")

    @k.change("/referrals/<rid>/question/<slug>/send", writes="outside-request")
    def send_a_question(rid, slug):
        if not k.may_open("RFQ"): return k.refuse("Question to an office")
        k.fresh()
        with k.seen() as c:
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", (rid,)); x = Look(k, c, rid)          # two people pressing Send at once still send one question
            if not x.ref: return k.refuse("Referral", None, 404)
            if not x.can_ask(slug): return k.refuse("A question that isn't for an office", x.pid)
            out = x.waiting_on(slug)
            if out: return k.back("This one is already waiting on an answer.", to=f"/referrals/{rid}/question/{slug}?request={out['key']}")
            d, to, five = made(x, slug, request.form); again = q.answered_before(x.asked, slug, d["says"])
            if again: return k.back("They already answered this. The same question isn't asked twice.", to=f"/referrals/{rid}/question/{slug}?request={again['key']}")
            if all(z["ok"] for z in five):
                key = q.send(c, x.pid, rid, d, to, g.me, x.now, x.due_of(slug), x.due.get("at")); k.note(c, "changed", "Asked an office one question", x.pid, office=to["office_name"], check=slug)
                return k.back(f"Written down as sent to {office_line(to)}. Nothing left FAITH.", to=f"/referrals/{rid}/question/{slug}?request={key}")
            k.note(c, "refused", "A question that failed its checks", x.pid, failed=[z["name"] for z in five if not z["ok"]])
        return question_page(rid, slug, request.form, failed=True)

    @k.change("/referrals/<rid>/question/<slug>/answer", writes=["outside-request", "documents"])
    def save_an_answer(rid, slug):
        v = request.form; own, who, choice, signed = v.get("own", "").strip()[:4000], v.get("who", "").strip()[:120], v.get("choice"), v.get("signed") == "yes"
        if not k.may_open("RFQ"): return k.refuse("Question to an office")
        with k.seen() as c:
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", (rid,)); b, now = store.get(c, "outside-request", v.get("request")), k.now(c); to = f"/referrals/{rid}/question/{slug}?request={v.get('request')}"
            if not b or b.get("referral") != rid or slug not in (b.get("checks") or []): return k.refuse("A question that isn't here", None, 404)
            first = not b.get("answered_at"); choice = choice if first else (b.get("closed_by") or {}).get("picked")
            if not first and (b.get("closed_by") or {}).get("settles", [slug]): return k.back("Someone already wrote down the answer.", to=to)
            if first and choice not in b["choices"] or not who: return k.back("Pick what they said, and who said it.", to=to, again=True)
            if (choice in q.LAST or not first) and not own: return k.back("Write what they said, in their own words.", to=to, again=True)
            if slug in q.READS and v.get("meets") not in ("yes", "no"): return k.back("Say whether their answer meets the check.", to=to, again=True)
            cant = q.cant_meet(slug, choice, own, signed); meets = v.get("meets") == "yes" and not cant
            q.answer(c, v["request"], b, choice, own, who, signed, b["checks"] if meets else [], now, 1 + sum(1 for r in store.find(c, "documents", b["patient"]) if r["body"].get("answers"))); k.note(c, "changed", "Wrote down an office's answer", b["patient"], check=slug, meets=meets)
        return k.back(("Saved in their own words." if own else "Saved.") + (" It meets the check." if meets else f" The check stays open. {cant}" if cant else " The check stays open."), to=to)

    # RFL. Every question at once
    k.live.add("RFL", path="", needs=["referrals", "outside-request"], only=None, find=None); k.live.made["RFL"].update(title="Questions to offices", area="Referral review", edition="flow", role="Intake nurse", purpose="See what's waiting on an office, what's ready to ask and what came back.", rule="One question at a time to an office about one patient.")
    @k.screen("RFL", path="/referrals/questions")
    def every_question():
        k.fresh(); whole = request.args.get("all") == "yes"
        with k.seen() as c:
            now = k.now(c); rows = [r for r in store.find(c, "outside-request") if r["body"].get("referral")]; refs = {r["key"]: r["body"] for r in store.worked(c, "referral")}; every = {(r["body"]["referral"], r["key"].removeprefix(r["body"]["referral"] + "-")): r["body"] for r in store.worked(c, "referral-check")}; checks = {z: b for z, b in every.items() if b["result"] != "met"}
            sent = {(r["body"]["referral"], s) for r in rows for s in r["body"].get("checks") or []}
            ready = [(rid, s, b) for (rid, s), b in checks.items() if b.get("goes_to") == "Office" and s in q.ASK and b.get("at_arrival") is not None and (rid, s) not in sent and refs.get(rid, {}).get("status") in ("waiting", "accepted")]
            soon = sorted((z for z in ready if refs[z[0]].get("hours_left") is not None), key=lambda z: refs[z[0]]["hours_left"]); late = sorted((z for z in ready if refs[z[0]].get("hours_left") is None), key=lambda z: str(z[2].get("opened_at")), reverse=True); ready = soon + late
            who = {r["record_key"]: f"{r['f']} {r['l']}" for r in c.execute("select record_key, body->>'first' f, body->>'last' l from record where source = 'patients' and record_key = any(%s)", (list({refs[z[0]]["patient"] for z in ready} | {r["patient"] for r in rows}),))}; k.note(c, "read", "Questions to offices", waiting=len(q.open_ones(rows)))
        waiting = sorted(q.open_ones(rows), key=lambda r: r["body"]["sent_at"]); back = sorted((r for r in rows if r["body"].get("answered_at")), key=lambda r: r["body"]["answered_at"], reverse=True)[:8]
        item = lambda ico, tone, title, under, tag, t2, href: el("a", el("span", f.icon(ico, 22), cls="cnTile " + tone), f.detail(title, under), f.pill(tag, t2), f.icon("chevron", 18), cls="cnItem", href=href)
        def mine(r, tag, tone):
            b = r["body"]; s = (b.get("checks") or ["order"])[0]; return item("building" if tone != "mint" else "check", "", who.get(r["patient"], r["patient"]), f"{b['asked_of'].get('person_name') or b['asked_of']['office_name']} · {b['about'] if tone != 'mint' else every.get((b['referral'], s), {}).get('question', s)}", tag, tone, f"/referrals/{b['referral']}/question/{s}?request={r['key']}")
        age = lambda t: hours((now - moment(t)).total_seconds() / 3600)
        nothing = lambda t: el("p", t, cls="muted", style="padding:16px")
        a = f.card("Waiting on an answer", f.wrap("cnList", *[mine(r, age(r["body"]["sent_at"]), "red" if (r["body"].get("clock") or {}).get("due") and moment(r["body"]["clock"]["due"]) < now else "warn") for r in waiting] or [nothing("No question is waiting on an office.")]), f.pill(f"{len(waiting)} waiting", "warn" if waiting else "mint"))
        few = ready if whole else ready[:8]
        b_ = f.card("Ready to ask", f.wrap("cnList", *[item("send", "", who.get(refs[rid]["patient"], ""), f"{b['question']} · {b['why']}", f"{hours(refs[rid]['hours_left'])} {'late' if refs[rid]['hours_left'] < 0 else 'left'}" if refs[rid].get("hours_left") is not None else "Holds the claim", "warn" if refs[rid].get("hours_left") is not None else "violet", f"/referrals/{rid}/question/{s}") for rid, s, b in few] or [nothing("Nothing an office owes is unasked.")]), f.pill(f"{len(ready):,} ready", "cyan"), link("arrow", f"See all {len(ready):,}" if not whole else "Show the first few", "/referrals/questions" + ("" if whole else "?all=yes")) if len(ready) > 8 else "")
        c_ = f.card("Answered lately", f.wrap("cnList", *[mine(r, at(r["body"]["answered_at"], now), "mint") for r in back] or [nothing("No answers yet.")]))
        return k.flow("RFL", j(f.heading("Questions to offices", f"{now:%b %-d, %-I:%M %p} · one at a time to each office about one patient", link("clipboard", "Referral review", k.url("RF01"))), f.split(f.stack(a, b_), f.stack(c_, f.note("A stand-in", "These offices are made up, so nothing leaves FAITH. A person types in what comes back.", "violet")))))
