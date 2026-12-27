"""The rule library, for a person to read, search and add to. AD07, ported from docs/design/faith/1.3/desktop/platform.js.
A version never changes. A new one starts on its day and the database ends the old one the day before (add_rule in schema.py)."""
import csv, os, re
from datetime import date
from urllib.parse import urlencode
import psycopg
from flask import request, g
from psycopg.types.json import Jsonb
from .. import words
from ..rules import library
from ..schema import ROOT
from ..ui import desk as d
from ..ui.html import j, el
from .patients import CLOCK

ADDS = {"Founder", "Administrator", "Compliance lead"}          # the database checks this again
KIND = {"limit": "Limit", "visit type": "Visit type", "skilled need": "Skilled need", "chart section": "Chart section", "payer rule": "Plan's rule", "intake step": "Step in intake"}
LEANS = {"limit": ("clock", "limit"), "visit type": ("clock", "visit_type"), "skilled need": ("skilled-need-on-a-patient", "kind"), "payer rule": ("plan-answer", "payer_id")}     # what the engine works out from each kind, and the field that names the rule
UNITS = ["hours", "days", "business days"]
NUMBERS = dict(amount="The limit", first_day="First day", last_day="Last day", period_days="Days in each period", days_before="Days before", days_after="Days after", due_day="Day of the month", months_after="Months after", manual_days="Days in Medicare's manual",
    look_back_days="Days it can look back", gap_days="Days between visits", divide_by="Divided by", by_video_per_60_days="By video in 60 days", times_a_year="Times a year", years="Years", silicone_from="Silicone, from day", silicone_to="Silicone, to day", percent="Percent",
    points_lost="Points lost", least_visits="Fewest visits", most_visits="Most visits", items="Items counted", lowest="Lowest score", highest="Highest score", decimals="Decimal places", period_rate_cents="30-day rate", period_rate_no_quality_cents="30-day rate, no quality data",
    first_block="Visits approved at first", ask_again_when_left="Ask again with this many left", decision_days="Days the plan has to decide", approval_days="Days in the approval rule", appeal_days="Days to appeal")
PAIRS = [("first_day", "last_day"), ("silicone_from", "silicone_to"), ("least_visits", "most_visits"), ("lowest", "highest")]
WORDS = dict(window_words="When", who_words="Who may do it", sets_off="What sets it off", must_have="What it has to have", changes="What it changes", if_late="If it's late or missing", what_makes_it_skilled="What makes it skilled", must_show="What the record has to show", stops="When it stops",
    confused_with="Often confused with", kind="Kind of plan", approval="Approval", network="Network", nursing="Nurses", therapy="Therapists", aide="Aides", social_work="Social workers", adapt_gets_it="Where it comes from")
CHANGE = {"sets_off", "must_have", "changes", "if_late", "what_makes_it_skilled", "must_show", "stops", "confused_with"}      # words nothing else reads, so a new version may say them differently
OLD_TEXT = re.compile(r"address$|manual_(where|words|source|address)$")          # about the old source, so a new version leaves it behind
with open(os.path.join(ROOT, "registers", "SOURCES.csv"), encoding="utf-8") as h: SOURCE = {r["source_id"]: r for r in csv.DictReader(h)}

def plain(t):
    """The library's own notes, without our file names and numbers."""
    t = re.sub(r"\s*\((?:[SDQ]\d+[ ,]*)+\)|,? from registers/[\w-]+\.csv|(?:agency|registers)/[\w-]+\.csv(?:, [\w-]+)?", "", t or "")
    return re.sub(r"\d{4}-\d\d-\d\d", lambda m: words.nice_day(m[0]), t).strip()
def sources(text):
    """Each source by its real title, as registers/SOURCES.csv has it."""
    if re.fullmatch(r"(?:[DQ]\d+\s*)+", text): return [dict(title="A decision by Cody Burgamy, the founder")]
    ids = [x for x in re.findall(r"\bS\d+\b", text) if x in SOURCE]; rest = re.sub("|".join(rf"\b{x}\b" for x in ids) or "(?!)", "", text).strip(" ;,")
    return [SOURCE[x] for x in ids] + ([dict(title=rest)] if rest else [])
def rule_line(c, item, on):
    """One rule in one sentence and where it comes from, as it stood that day, for somebody who has just met it (HH-690). None when the library has no rule by that name."""
    r = c.execute("select name, says, source, where_in_source from library where kind = 'limit' and item_id = %s and (starts_on is null or starts_on <= %s) and (ends_on is null or ends_on >= %s) order by starts_on desc nulls last, version desc limit 1", (item, on, on)).fetchone()
    return r and dict(name=r["name"], says=r["says"].strip().rstrip(".") + ".", source="; ".join(x["title"] for x in sources(r["source"])) + (f", {r['where_in_source']}" if r["where_in_source"] else ""))
def number(key, data):
    v = data[key]
    if key == "amount": return "The same day" if v == 0 else f"{v} {data['unit'] if v != 1 else data['unit'].removesuffix('s')}"
    return f"${v / 100:,.2f}" if key.endswith("_cents") else f"{v:,}"
def numbers(r): return [(NUMBERS[n], number(n, r.data)) for n in NUMBERS if n in r.data]
def money(r): return any(x.endswith("_cents") for x in r.data) or "$" in f"{r.says}{r.exact_words}"
def slug(r): return r.item_id if r.kind == "limit" else f"{r.kind.replace(' ', '-')}.{r.item_id}"
def covers(r, on): return (r.starts_on or date.min) <= on and (r.ends_on is None or on <= r.ends_on)
def standing(r, today): return ("In force", "mint") if covers(r, today) else ("Scheduled", "cyan") if r.starts_on and r.starts_on > today else ("Ended", "mute")
def starts(r): return words.nice_day(r.starts_on) if r.starts_on else "No date given"
def ends(r): return words.nice_day(r.ends_on) if r.ends_on else "No end date"

# platform.js's own pieces
def lead(name, value, detail, tone="cyan"):
    return d.wrap("", d.wrap("small muted", name), d.wrap(tone, value, style="font-size:21px;line-height:1.7;letter-spacing:-.5px;font-weight:700"), d.wrap("small muted", detail), style="padding:15px 16px;background:var(--well);border:1px solid var(--line);border-radius:10px")
def route(*stages):
    ico = {"mint": "check", "warn": "clock", "red": "alert"}
    step = [d.wrap("", el("span", d.icon(ico.get(c, "arrow"), 20), cls=c), d.sub(t, l), style="display:flex;align-items:center;gap:9px") for t, l, c in stages]
    return d.wrap("route", *[x for i, s in enumerate(step) for x in ((el("span", d.icon("chevron"), cls="muted"), s) if i else (s,))])

def shelf(k, c):
    """The library as this person may see it: (every version of each rule, the rows of the register, today). Money stays with the people whose job needs it."""
    today = k.now(c).date(); by = {}
    for r in sorted(library.read(c).items, key=lambda r: r.library_id):
        if k.money() or not money(r): by.setdefault(slug(r), []).append(r)
    for v in by.values(): v.sort(key=lambda r: (r.starts_on or date.min, r.version))
    kinds = list(KIND); rows = [r for v in sorted(by.values(), key=lambda v: kinds.index(v[0].kind)) for r in ([x for x in v if covers(x, today) or (x.starts_on and x.starts_on > today)] or v[-1:])]
    return by, rows, today

def typed_version(r, f):
    """What the form asks for: (start, words, data, source, where, exact words, why), or a sentence that says what's wrong."""
    get = lambda n: f.get(n, "").strip()
    try: day = date.fromisoformat(get("starts"))
    except ValueError: return "That start date isn't a day on the calendar. Choose the first day the new version counts."
    if not 2000 <= day.year <= 2100: return "Choose a start date between 2000 and 2100."
    data = {n: v for n, v in r.data.items() if not OLD_TEXT.match(n)}
    for n in (n for n in NUMBERS if n in data):
        v = get(n)
        if not re.fullmatch(r"\d{1,6}\.\d\d" if n.endswith("_cents") else r"\d{1,5}", v): return f"{NUMBERS[n]} has to be {'an amount, like 2092.69' if n.endswith('_cents') else 'a whole number'}."
        data[n] = int(v.replace(".", ""))
    for a, b in PAIRS:
        if a in data and data[a] > data[b]: return f"{NUMBERS[a]} can't be more than {NUMBERS[b].lower()}."
    if "unit" in data:
        if get("unit") not in UNITS: return "Choose hours, days or business days."
        data["unit"] = get("unit")
    for n in CHANGE & set(data): data[n] = get(n) or data[n]
    if "approval_days" in data: data["approval"] = re.sub(r"\d+ days", f"{data['approval_days']} days", data["approval"])
    if not get("source"): return "Say where the new rule comes from. FAITH doesn't keep a rule without its source."
    if not get("why"): return "Say why it changed, so the next person knows."
    if not get("says"): return "Say what the rule is, in plain words."
    moved = [n for n in (*NUMBERS, "unit") if data.get(n) != r.data.get(n)]
    if not moved and get("says") == r.says and all(data[n] == r.data[n] for n in CHANGE & set(data)): return "Nothing here is different from the version before."
    if get("says") == r.says and any(re.search(rf"\b{r.data[n]}\b", r.says) for n in moved): return "The number changed, but what it says still has the old one. Change the words too."
    return day, get("says"), data, get("source"), get("where"), get("words"), get("why")

def routes(app, k):
    def page(id=None, wrong=None, code=200):
        a = request.args; q, kind = a.get("q", "").strip()[:80], a.get("kind", ""); view = "new" if wrong else a.get("view", ""); id = id or a.get("sel")
        if view == "impact": k.fresh()
        with k.seen() as c:
            by, rows, today = shelf(k, c); names = k.names(c); g.today = today
            found = [r for r in rows if (not kind or r.kind == kind) and all(w in f"{r.name} {r.says} {KIND[r.kind]} {' '.join(x['title'] for x in sources(r.source))} {' '.join(v for _, v in numbers(r))}".lower() for w in q.lower().split())]
            if id and id not in by: return k.refuse("A rule that isn't here", code=404)
            all_ = by[id] if id else by[slug((found or rows)[0])]; ver = a.get("version", "")
            r = next((x for x in all_ if str(x.version) == ver), None) or (next((x for x in found if not id), None)) or next((x for x in all_ if covers(x, today)), all_[-1])
            lean = leaning(c, r) if view == "impact" else None
            k.note(c, "read", "The rule library", rule=r.name)
        at = f"/admin/obligations/{slug(r)}"; here = at + ("" if covers(r, today) or len(all_) == 1 else f"?version={r.version}")
        if view == "new":
            if g.me["role"] not in ADDS or r.kind == "intake step": return k.refuse("Add a version of a rule")
            ask = None if wrong else k.sure(back=here)
            if ask: return ask
        return k.desk("AD07", d.cols(1.82, 1, j(register(rows, found, r, q, kind), impact(r, lean, today) if view == "impact" else "", timeline(r, all_), more(r, by)), new(r, all_, here, wrong) if view == "new" else chosen(r, all_, here)),
            actions=[d.btn("View source", open="source"), d.btn("Change log", open="changes"), d.btn("Preview impact", f"{at}?{urlencode({'view': 'impact', **({'version': r.version} if '?' in here else {})})}#impact", "primary")],
            dialogs=[d.dialog("source", r.name, source(r)), d.dialog("changes", f"Every version of {r.name.lower() if r.kind == 'limit' else r.name}", d.stack(*[entry(x, names, today) for x in reversed(all_)]))], ctx={"id": None}, code=code)

    def register(rows, found, r, q, kind):
        a = request.args; size = 8; pages = max(1, -(-len(found) // size)); spot = next((i for i, x in enumerate(found) if x is r), 0) // size + 1
        p = min(max(1, int(a["p"])) if a.get("p", "").isdigit() else spot, pages); shown = found[(p - 1) * size:p * size]; today = g.today
        link = lambda **new: "/admin/obligations?" + urlencode({n: v for n, v in {"q": q, "kind": kind, **new}.items() if v})
        look = el("form", d.wrap("personSearch", d.icon("search", 22), el("input", type="search", name="q", value=q, placeholder="A rule, a number or a source", aria_label="Search the rules")), el("input", type="hidden", name="kind", value=kind) if kind else "", method="get", action="/admin/obligations")
        kinds = el("select", el("option", f"Every kind · {len(rows)}", value=link(kind="") if q else "/admin/obligations"), [el("option", f"{t}s · {sum(x.kind == n for x in rows)}", value=link(kind=n), selected=n == kind) for n, t in KIND.items()], cls="say", aria_label="Kind of rule", data_go=True)
        turn = d.wrap("between", d.txt(f"{(p - 1) * size + 1 if found else 0} to {min(p * size, len(found))} of {len(found)}"), d.flex(d.btn("Previous page", link(sel=slug(r), p=p - 1), off=None if p > 1 else "This is the first page"), d.btn("Next page", link(sel=slug(r), p=p + 1), off=None if p < pages else "This is the last page")), style="padding:10px 16px")
        ok = sum(bool(x.approved_by) for x in rows)
        table = d.table(["Rule", "Kind", "Starts", "Standing"], [d.R(x.name, KIND[x.kind], starts(x), d.tag(*standing(x, today)), href=link(sel=slug(x), version=x.version if not covers(x, today) else ""), on=x is r) for x in shown], empty="No rule has those words. Try part of a name, or a number.")
        return d.flush("The rules FAITH goes by", j(d.wrap("between lookrow", look, kinds, style="padding:13px 16px"), table, turn), d.tag(f"{ok} of {len(rows)} approved" if ok else "None approved yet", "cyan" if ok else "warn"))

    def timeline(r, all_):
        later = next((x for x in all_ if x.starts_on and r.ends_on and x.starts_on > r.ends_on), None)
        return d.panel("Where this version stands", route(("Read", words.nice_day(r.read_on) if r.read_on else "Not from a source", "mint" if r.read_on else "warn"), ("Approved", r.approved_by or "Nobody yet", "mint" if r.approved_by else "warn"), ("Starts", starts(r), "mint" if covers(r, g.today) else "cyan"), ("Ends", ends(r) + (f", then version {later.version}" if later else ""), "cyan")), f"Version {r.version}")

    def more(r, by):
        """The rest of a visit type, a skilled need, a chart section or a plan, in words."""
        said = [d.sub(t, r.data[n]) for n, t in WORDS.items() if r.data.get(n)]; dates = [by[x][-1] for x in r.data.get("limits", ()) if x in by] if r.kind == "visit type" else []
        if dates: said.append(d.wrap("sub", el("b", "Limits that go with it"), d.wrap("small", j(j(", " if i else "", d.link(x.name, f"/admin/obligations/{slug(x)}")) for i, x in enumerate(dates)))))
        return d.panel("What goes with it", d.wrap("pair", *said)) if said else ""

    def chosen(r, all_, here):
        s_ = sources(r.source); where = plain(r.where_in_source)
        before = max((x.version for x in all_ if (x.starts_on or date.min) < (r.starts_on or date.min)), default=None)
        return d.panel(r.name, d.stack(d.field("What it says", r.says), d.field("Version", f"Version {r.version} of {len(all_)}" + (f" · took over from version {before}" if before else "")), d.field("Where it comes from", "; ".join(x["title"] for x in s_) + (f". {where}" if where else "")),
            d.rows([*numbers(r), ("Starts", starts(r)), ("Ends", ends(r)), ("Read", words.nice_day(r.read_on) if r.read_on else "Not from a source"), ("Approved by", r.approved_by or "Nobody yet")]),
            d.note("Approved", f"{r.approved_by} checked this reading against the source.", "mint") if r.approved_by else d.note("Nobody qualified has approved this yet", f"{plain(r.read_by).rstrip('.')}. A qualified person still has to check it against the source.", "warn"),
            (d.btn("Change it in Workflows", k.url("WF03", id="referral-intake")) if k.may_open("WF03") else d.txt("It changes in Workflows, where a second person says yes.")) if r.kind == "intake step" else d.btn("Add a version", f"{here}{'&' if '?' in here else '?'}view=new") if g.me["role"] in ADDS else d.txt("An administrator or the compliance lead adds new versions.")), d.tag("Approved", "mint") if r.approved_by else d.tag("Not approved", "warn"))

    def new(r, all_, here, wrong):
        """A new version, on the form. It starts from the newest one, because that's the one it follows."""
        last = all_[-1]; f = request.form if wrong else {}; was = lambda n, v="": f.get(n, v)
        value = lambda n: f"{last.data[n] / 100:.2f}" if n.endswith("_cents") else last.data[n]
        nums = [d.say(n, t, "text", was(n, value(n)), need=True, inputmode="decimal" if n.endswith("_cents") else "numeric", autocomplete="off") for n, t in NUMBERS.items() if n in last.data]
        if "unit" in last.data: nums.insert(1, d.say("unit", "Counted in", options=UNITS, value=was("unit", last.data["unit"])))
        return d.panel(f"New version of {last.name.lower() if last.kind == 'limit' else last.name}", d.stack(d.note(wrong, "", "red") if wrong else "",
            d.form(f"/admin/obligations/{slug(r)}/version", d.say("starts", "First day it counts", "date", was("starts"), need=True, min="2000-01-01", max="2100-12-31", hint=f"Version {last.version} ends the day before. Whatever started earlier keeps the old rule."),
                d.wrap("pair", *nums) if nums else "", d.say("says", "What it says, in plain words", rows=4, value=was("says", last.says), need=True), *[d.say(n, WORDS[n], rows=3, value=was(n, last.data[n])) for n in WORDS if n in CHANGE and n in last.data],
                d.say("source", "Where it comes from", value=was("source"), need=True, hint="The regulation, manual, plan or policy, and its date"), d.say("where", "Where in it", value=was("where"), hint="A section, a page or a table"), d.say("words", "The exact words", rows=3, value=was("words")),
                d.say("why", "Why it changed", value=was("why"), need=True), save="Add this version"), d.btn("Cancel", here)), d.tag(f"Version {max(x.version for x in all_) + 1}", "cyan"))

    def source(r):
        s_ = sources(r.source); m = r.data; quote = lambda t: d.wrap("quote", f"“{t}”")
        return j(d.cells([("What it says", r.says), *[(("Source" if len(s_) == 1 else f"Source {i}"), ". ".join(x[n] for n in ("title", "issuer", "date_or_version") if x.get(n))) for i, x in enumerate(s_, 1)], ("Where in it", plain(r.where_in_source)),
            ("The exact words", quote(r.exact_words) if r.exact_words else "Not copied in. There's nothing to compare the reading with yet."), ("Medicare's manual says", j(quote(m["manual_words"]), d.txt(plain(m.get("manual_where", "")))) if m.get("manual_words") else None),
            ("Read", " ".join(x for x in (words.nice_day(r.read_on) + "." if r.read_on else "", plain(r.read_by).rstrip(".") + "." if r.read_by else "Nobody wrote down who read it.") if x)), ("Approved by", r.approved_by or "Nobody qualified yet"), ("Web address", el("span", m["address"], id="address", style="overflow-wrap:anywhere") if m.get("address") else None)]),
            el("button", "Copy the web address", cls="btn", type="button", data_copy="#address") if m.get("address") else "")

    def entry(x, names, today):
        who = f"Added by {names.get(x.added_by, x.added_by)}, {words.nice_day(x.read_on)}" if x.added_by else "Came with FAITH's library"
        return d.well(d.stack(d.between(d.sub(f"Version {x.version}", f"{starts(x) if x.starts_on else 'From before the first date on file'} to {words.nice_day(x.ends_on) if x.ends_on else 'now, with no end date' if covers(x, today) else 'no end date'}"), d.tag(*standing(x, today))),
            el("p", x.says), d.wrap("small", " · ".join(f"{t}: {v}" for t, v in numbers(x))) if numbers(x) else "", d.txt(f"Why: {x.why}") if x.why else "", d.txt(f"{'; '.join(s_['title'] for s_ in sources(x.source))}. {who}. {'Approved by ' + x.approved_by if x.approved_by else 'Not approved yet'}.")))

    # What leans on a rule today
    def leaning(c, r):
        if r.kind not in LEANS: return "Chart sections don't have dates, so no window leans on one."
        kind, field = LEANS[r.kind]
        if not k.may(kind): return "Your job doesn't include patients, so FAITH can't count them for you."
        return c.execute("select patient_id, coalesce(body->>'state', 'open') state, count(*) n from worked_out where source = %s and body->>%s = %s group by 1, 2", (kind, field, r.item_id)).fetchall()

    def impact(r, lean, today):
        body = d.txt("A new version only counts for what starts on or after its first day. Everything already running keeps the rule it started with.")
        if isinstance(lean, str): body = d.note("Nothing to count", lean)
        elif not lean: body = d.stack(d.wrap("big", "None right now"), body)
        else:
            n = sum(x["n"] for x in lean); many = {"clock": "Windows", "plan-answer": "Plans in use"}.get(LEANS[r.kind][0], "Needs found"); by = {}
            for x in lean: by[x["state"]] = by.get(x["state"], 0) + x["n"]
            tag = lambda s: CLOCK.get(s, ("cyan", str(s)[:1].upper() + str(s)[1:]))
            third = lead("Past a date", f"{by.get('overdue', 0):,}", "Late right now", "red" if by.get("overdue") else "mint") if many == "Windows" else lead("Different answers", len(by), "Counted below")
            body = d.stack(d.grid(3, lead(many, f"{n:,}", "Use this rule today"), lead("Patients", f"{len({x['patient_id'] for x in lean}):,}", "At least one each"), third),
                d.rows((d.tag(tag(s)[1], tag(s)[0]), f"{m:,}") for s, m in sorted(by.items(), key=lambda x: -x[1])[:7]), body)
        return d.panel("What leans on this rule", body, f"{today:%b %-d, %Y}", id="impact")

    def first(c, ctx): return {"id": slug(shelf(k, c)[1][0])}

    @k.screen("AD07", needs=["rule"], path="/admin/obligations/<id>", find=first)
    def rules(id=None): return page(id)
    app.add_url_rule("/admin/obligations", endpoint="AD07", methods=["GET"])

    @k.change("/admin/obligations/<id>/version", only=ADDS)
    def add_a_version(id):
        with k.seen() as c: by, _, _ = shelf(k, c)
        if id not in by: return k.refuse("A rule that isn't here", code=404)
        if by[id][-1].kind == "intake step": return k.refuse("Add a version of a step in intake")
        ask = k.sure(back=f"/admin/obligations/{id}")
        if ask: return ask
        last = by[id][-1]; got = typed_version(last, request.form)
        if isinstance(got, str): return page(id, got, 400)
        day, says, data, source_, where, exact, why = got
        try:
            with k.seen() as c:
                n = c.execute("select add_rule(%s, %s, %s, %s, %s, %s, %s, %s, %s) n", (last.kind, last.item_id, day, says, Jsonb(data), source_, where, exact, why)).fetchone()["n"]
                k.note(c, "changed", f"The rule: {last.name}", was=f"version {last.version}, {'; '.join(v for _, v in numbers(last)) or 'words only'}", now=f"version {n} from {words.nice_day(day)}, {'; '.join(number(x, data) for x in NUMBERS if x in data) or 'words only'}")
        except psycopg.errors.RaiseException as e: return page(id, e.diag.message_primary.rstrip(".") + ".", 400)
        return k.back(f"Version {n} starts {words.nice_day(day)}. The one before it ends the day before.", to=f"/admin/obligations/{id}?version={n}")
