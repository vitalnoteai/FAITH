"""What-ifs, and what the hours, the money and the finished patients really show: more hours for one team and week (EX03), the work each
team carries (EX04), six weeks of cash (EX06), whether something that looks like it helped really did (IN05), and one day's schedule
against two other ways to cover it (IN06).

Nothing here changes a schedule, a claim or a chart. A what-if is saved as a scenario, on its own, with what it assumed. No page names a
clinician, and money shows only to the jobs that see money anywhere else."""
import hashlib, json
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from statistics import mean, median, median_low
from urllib.parse import urlencode
import psycopg
from flask import g, request
from .. import access, cover, store, words
from ..engine.lines import many
from ..engine.measures import LIVE
from ..engine.partners import FAIR, deal, luck, monday, real
from ..engine.teams import FEWEST, JOB, OF, TEAMS
from ..rules.dates import moment
from ..ui import desk as d
from ..ui.html import Markup, el, j
from ..words import DISCIPLINE, nice_day, short_day
from .growth import a_day, new
from .measures import add, counts, gauge, goes, pct
from .partners import clock, plain, said
from .stuck import BRANCHES, who

USUAL = 4            # finished weeks that say what's usual for a team, and what a week of pay costs. Claude's own number
SWING = 12           # finished weeks that say how much one week differs from the next. Claude's own number
SHIFT = 16           # paid hours a staffing what-if starts with, two eight-hour shifts. Claude's own number
SLOW = 7             # days later in the slower case until somebody changes it. Claude's own number
FEW_PAID = 5         # claims a payer has to have paid before its own days are used. Claude's own number
TALK = 5             # minutes a visit before two teams are said to differ. Claude's own number
PAGE = 50
BOOKS = tuple(r for r in access.SEES_MONEY if all(x in access.RULES[r] for x in ("scenario", "bank-deposits", "ledger", "claims", "payroll-weeks")))
LEADS = ("Administrator", "Director of nursing", "Quality lead", "Compliance lead", "Branch manager", "Patient care manager")

def cash(cents, sign=False): c = round(cents / 100); return ("-" if c < 0 else "+" if sign and c > 0 else "") + f"${abs(c):,}"
def hrs(x): return f"{x:,.1f} h".replace(".0 h", " h")
def span_words(a, b): return f"{short_day(a)} to {short_day(b)}"
def number(name, low, high, default):
    """A number from the address, held inside what makes sense. Anything else is the starting value."""
    try: x = float(request.args.get(name, "").replace(",", "").replace("$", ""))
    except ValueError: return default
    return min(high, max(low, x)) if x == x else default
def saved_number(name):
    try: x = float(request.form.get(name, "").replace(",", "").replace("$", "")); return x if x == x and abs(x) < 1e12 else None
    except ValueError: return None
def shown(x): return "" if x is None else f"{x:.2f}".rstrip("0").rstrip(".")

# ---- Money in, worked out the same way for the next six weeks and for the four that are over

def workday(x): return x + timedelta({5: 2, 6: 1}.get(x.weekday(), 0))          # no payer in this record has ever paid on a weekend
def habits(claims, asof):
    """What each payer had done by that day: how many days it took each time, and how much of what was billed it paid."""
    days, paid, due = defaultdict(list), Counter(), Counter()
    for x in claims:
        got = [p for p in x["paid"] if p[0] <= asof]; no = x["denied"] and x["denied"] <= asof
        if got: days[x["payer"]].append((got[0][0] - x["sent"]).days)
        if got or no: due[x["payer"]] += x["cents"]; paid[x["payer"]] += sum(c for _, c in got)
    every = [y for l in days.values() for y in l]
    return {p: (sorted(l) if len(l := days[p]) >= FEW_PAID else sorted(every), min(1.0, paid[p] / due[p]) if due[p] else 1.0) for p in {x["payer"] for x in claims}}
def lands(sent, asof, l, slow=0):
    """The day this claim should be paid: the middle of how long this payer takes, among the times it took longer than this claim has waited already. None when it has never taken this long."""
    rest = [x for x in l if x > (asof - sent).days]; return workday(max(asof + timedelta(1), sent + timedelta(median_low(rest) + slow))) if rest else None
def coming(claims, asof, weeks, pace=True, slow=None):
    """Money expected in each week, from claims already sent and from the ones still to be sent at the pace of the last four weeks. claims: dicts of id, payer, sent, cents, paid and denied. Only what was known by asof counts."""
    known = [x for x in claims if x["sent"] and x["sent"] <= asof]; H = habits(known, asof); late_by = lambda p: slow[1] if slow and slow[0] in ("all", p) else 0
    out = [dict(start=a, end=b, claims=[], sent=0.0, new=0.0) for a, b in weeks]; old, after = [], 0.0
    place = lambda t: next((w for w in out if w["start"] <= t <= w["end"]), None)
    for x in known:
        if x["denied"] and x["denied"] <= asof or any(t <= asof for t, _ in x["paid"]): continue
        l, share = H[x["payer"]]; t = lands(x["sent"], asof, l, late_by(x["payer"]))
        if t is None: old.append(x); continue
        w = place(t)
        if w: w["claims"].append((x, t, x["cents"] * share)); w["sent"] += x["cents"] * share
        else: after += x["cents"] * share
    lately = Counter()
    for x in known:
        if x["sent"] > asof - timedelta(28): lately[x["payer"]] += x["cents"]
    if pace and weeks:
        for p, cents in lately.items():
            l, share = H[p]
            for i in range(1, (weeks[-1][1] - asof).days + 1):
                t = asof + timedelta(i); w = l and place(workday(t + timedelta(median_low(l) + late_by(p))))
                if w: w["new"] += cents / 28 * share
    return dict(weeks=out, old=old, after=after, habits=H, lately=lately)

def columns(values, floor=None, names=()):
    """Six columns from zero, up or down. The lowest is in the warning color."""
    top, low = max([0, *values, *([floor] if floor is not None else [])]), min([0, *values, *([floor] if floor is not None else [])]); size = (top - low) or 1; H = 190; y = lambda v: 26 + (top - v) / size * H; w = 100; least = values.index(min(values))
    bar = lambda i, v: f'<rect x="{i * w + 22}" y="{min(y(v), y(0)):.1f}" width="56" height="{max(2, abs(y(v) - y(0))):.1f}" rx="5" fill="currentColor" class="{"warn" if i == least else "cyan"}"/><text x="{i * w + 50}" y="{(min(y(v), y(0)) - 8) if v >= 0 else (max(y(v), y(0)) + 23):.1f}" text-anchor="middle" font-size="14" fill="#dbe8f5">{short_cash(v)}</text>'
    line = f'<line x1="0" x2="{w * len(values)}" y1="{y(floor):.1f}" y2="{y(floor):.1f}" stroke="currentColor" class="red" stroke-dasharray="6 5"/>' if floor is not None else ""
    under = "".join(f'<text x="{i * w + 50}" y="{H + 84}" text-anchor="middle" font-size="13" fill="#9db2c5">{n}</text>' for i, n in enumerate(names))
    return Markup(f'<svg class="columns6" role="img" aria-label="Where cash stands at the end of each week. The table under it has the same numbers." viewBox="0 0 {w * len(values)} {H + 92}">' + "".join(bar(i, v) for i, v in enumerate(values)) + f'<line x1="0" x2="{w * len(values)}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="#49657b"/>{line}{under}</svg>')
def short_cash(c): n = abs(c) / 100; return ("-" if c < 0 else "") + (f"${n / 1e6:.2f}M" if n >= 1e6 else f"${n / 1000:.0f}k" if n >= 1000 else f"${n:.0f}")

# ---- Whether a thing made a difference (IN05)

FACTS = {          # what was looked at, how it reads for the people who had it and didn't, and what else could explain it. What's known only at the end is marked, because how a patient did can cause it
    "on_time": ("The first visit was on time", "First visit on time", "First visit late", "A late first visit can come from a full week, a wrong address or a patient who wasn't home. Each could change the result by itself."),
    "whole": ("The referral came whole", "Packet whole", "Something missing", "Offices that send whole packets may also send patients who are easier to care for."),
    "three": ("Three visits or more in the first week", "Three or more", "One or two", "Doctors order more visits for people who are sicker, so more visits can go with worse results."),
    "therapy": ("A therapist came in the first week", "A therapist came", "No therapist", "The reason for care decides who gets a therapist."),
    "same": ("The same person made the first three visits", "Same person", "Different people", "A branch with fewer patients that week can keep the same person on, and fewer patients can help by itself."),
    "record": ("The record was whole", "Record whole", "Something missing or unsigned", "A long or troubled episode has more notes to sign, so a hard case can cause the gap and not the other way around."),
    **{b: (f"The patient was in {b}", b, "Everywhere else", "Branches differ in how far apart homes are, which hospitals send patients and who works there.") for b in BRANCHES}}
RESULTS = {"home": ("Stayed out of the hospital", "stayed home", "Lived, and had no hospital stay nobody planned, while in care or in the 30 days after"), "usual": ("Did as well as usual", "did as well as usual", "No unplanned stay, and function changed as much as it does for three in four patients here for the same reason")}
DOING = {"home": "staying out of the hospital", "usual": "doing as well as usual"}
ONLY_AT_END = ("record",)
KNOWN = {"three": "It was known by the end of the first week. Anyone who went to the hospital inside that week is left out.", "therapy": "It was known by the end of the first week. Anyone who went to the hospital inside that week is left out.", "same": "It was known by the third visit. Anyone who went to the hospital before that is left out."}

def thirds(l): s = sorted(l); return (s[len(s) // 3], s[2 * len(s) // 3]) if s else (0, 0)
def weigh(rows, fact, result, cut):
    """Like with like: patients who came for the same main reason and started in the same third for function. Returns what each side did inside those groups, and the exact chance of a gap this big either way."""
    G = defaultdict(list)
    for x in rows:
        if x[fact] is not None and x[result] is not None and x["start"] is not None: G[(x["reason"], 0 if x["start"] <= cut[0] else 1 if x["start"] <= cut[1] else 2)].append(x)
    fair = {k: l for k, l in G.items() if 0 < sum(y[fact] for y in l) < len(l)}; used = [y for l in fair.values() for y in l]; with_, without = [y for y in used if y[fact]], [y for y in used if not y[fact]]
    groups = [(sum(y[fact] for y in l), sum(y[result] for y in l), len(l)) for l in fair.values()]; x = sum(y[result] for y in with_); share = deal(groups) if groups else [1.0]
    return dict(fact=fact, result=result, with_=with_, without=without, x=x, y=sum(y[result] for y in without), expected=sum(n * k / t for n, k, t in groups), groups=len(fair), left=sum(len(l) for l in G.values()) - len(used), chance=min(1.0, 2 * min(luck(x, groups), sum(share[:x + 1]))) if groups else None)

def leads(c, branch):
    """Who could take on a follow-up: the people who run a desk in this branch or for everyone. No nurse, therapist or aide."""
    return [(r["person_id"], f"{r['name']}, {r['role']}", r["name"], r["role"]) for r in c.execute("select person_id, name, role from person where kind = 'person' and active and role = any(%s) and (%s = '' or branch = %s or branch is null or branch = 'All') order by role, name", (list(LEADS), branch, branch))]

def routes(app, k):
    def mine(): return BRANCHES if g.me["branch"] in (None, "", "All") else (g.me["branch"],)
    def where(first=False): b = request.args.get("branch"); return b if b in mine() else (mine()[0] if first or len(mine()) == 1 else "")
    def pick(b, Q, every=True): return d.wrap("flex", *[d.btn(x or "All branches", Q(branch=x), "primary" if (b or "") == x else "") for x in ((("",) if every else ()) + tuple(mine()))]) if len(mine()) > 1 else ""
    def choose(label, name, options, on, go): return el("label", el("span", label), el("select", *[el("option", t, value=go(v), selected=str(v) == str(on)) for v, t in options], aria_label=label, data_go=True), cls="ask")
    def paged(rows, Q): size = max(1, -(-len(rows) // PAGE)); at = request.args.get("page", ""); at = max(1, min(int(at) if at.isdigit() else 1, size)); return rows[(at - 1) * PAGE:at * PAGE], d.wrap("flex", d.btn("Back", Q(page=at - 1)) if at > 1 else "", d.btn("More", Q(page=at + 1)) if at < size else "") if size > 1 else "", f"{(at - 1) * PAGE + 1:,} to {min(at * PAGE, len(rows)):,} of {len(rows):,}" if rows else ""
    def mine_too(c, kind, sort): return sorted(({**access.strip(g.me["role"], r["body"]), "key": r["key"], "place": r["branch"]} for r in store.find(c, "scenario") if r["body"].get("kind") == kind), key=sort, reverse=True)

    # ---- EX04, the work each team carries

    def finished(rows): return sorted({r["week"] for r in rows if r["closed"]})
    def carried(tw, facts, weeks, branch, team):
        """One branch, one kind of work, or both together. Paid hours are left out when a team in it is too small to show them."""
        r = [x for x in tw if x["week"] in weeks and (not branch or x["branch"] == branch) and (not team or x["team"] == team)]; f = [x for x in facts if (not branch or x["branch"] == branch) and (not team or x["team"] == team)]; s = lambda y: sum(x[y] or 0 for x in r)
        ok = bool(r) and all(x["people"] >= FEWEST for x in r); n = s("visits"); people = {(x["branch"], x["team"]): x["people"] for x in r}
        out = dict(visits=sum(x["what"] == "visits" for x in f), late=sum(x["what"] == "late" for x in f), missed=sum(x["what"] == "missed" for x in f), signed=sum(x["what"] == "note" or x["what"] == "late" for x in f), hours=round(s("visit_hours"), 1), miles=round(s("miles")), people=sum(people.values()), counted=n)
        out["due"] = out["visits"] + out["missed"]; out["with_you"] = out["hours"] * 60 / n if n else None; out["drive"] = out["miles"] / n * cover.MILE if n else None; out["other"] = round(s("paid_hours") - s("paid_visit_hours"), 1) if ok else None
        out["rest"] = out["other"] * 60 / n - out["drive"] if ok and n else None; return out
    def work_facts(c, a, b):
        """Every visit, late note and missed visit between two days, from the same rows the measures count."""
        out = []
        for r in store.worked(c, "measure-rows"):
            m = r["body"]["measure"]
            if m not in ("M02.04", "M04.02"): continue
            for pid, hit, says, src, key, on, disc in r["body"]["rows"]:
                if on and a <= on <= b and disc in OF: out.append(dict(patient=pid, branch=r["body"]["branch"], team=OF[disc], day=on, says=says.split(". ", 1)[-1], what=("missed" if hit else "visits") if m == "M02.04" else "note" if hit else "late"))
        return out

    @k.screen("EX04", needs=["team-week", "measure-rows"], path="/leadership/workload")
    def workload():
        k.fresh(whole=True); a = request.args; long = a.get("weeks") == str(SWING); one = mine()[0] if len(mine()) == 1 else ""; by = "team" if a.get("by") == "team" or one else "branch"
        with k.seen() as c: tw = [r["body"] for r in store.worked(c, "team-week")]; all_ = finished(tw); weeks = all_[-(SWING if long else USUAL):]; first, last = (weeks[0], (date.fromisoformat(weeks[-1]) + timedelta(6)).isoformat()) if weeks else ("", ""); facts = work_facts(c, first, last); m90 = counts(c, ["M04.02", "M02.04"]); k.note(c, "read", "Workload and quality", weeks=len(weeks), by=by)
        names = [(b, b) for b in mine()] if by == "branch" else [(t, n) for t, (n, _) in TEAMS.items()]; on = a.get("pick") if a.get("pick") in dict(names) else names[0][0]; Q = lambda **q: "/leadership/workload?" + urlencode({x: y for x, y in {"by": by if by == "team" else "", "weeks": SWING if long else "", "pick": on, **q}.items() if y})
        if not weeks: return k.desk("EX04", d.panel("No finished week yet", d.sub("Nothing to add up", "Hours show once a week of payroll is closed.")))
        at = lambda key: dict(branch=key if by == "branch" else one, team=key if by == "team" else ""); R = {key: carried(tw, facts, weeks, **at(key)) for key, _ in names}; whole = carried(tw, facts, weeks, one, ""); go = lambda what, **q: "/leadership/workload/visits?" + urlencode({x: y for x, y in {"what": what, "weeks": SWING if long else "", **q}.items() if y})
        chance = {}
        for key, _ in names:
            for what, of in (("late", "signed"), ("missed", "due")):
                if R[key][of] and whole[of] and by == "branch": chance[(key, what)] = luck(R[key][what], [(R[key][of], whole[what], whole[of])])
        out = real(chance) if len(mine()) > 1 else set()
        def cells(key, name, x): return d.R(el("b", name), el("a", f"{x['visits']:,}", href=go("visits", **at(key)), data_count=x["visits"]), j(f"{x['hours']:,.0f}", d.wrap("muted small", f"{x['with_you']:.0f} min a visit") if x["with_you"] else ""), j(f"{x['other']:,.0f}", d.wrap("muted small", f"{x['other'] * 60 / x['counted']:.0f} min a visit") if x["counted"] else "") if x["other"] is not None else el("span", "Too few people", cls="muted"), j(f"{x['miles']:,}", d.wrap("muted small", f"{x['miles'] / x['counted']:.1f} a visit") if x["counted"] else ""),
            j(el("a", x["late"], href=go("late", **at(key)), data_count=x["late"]), d.wrap("", d.tag("Stands out", "warn")) if (key, "late") in out else ""), j(el("a", x["missed"], href=go("missed", **at(key)), data_count=x["missed"]), d.wrap("", d.tag("Stands out", "warn")) if (key, "missed") in out else ""), href=Q(pick=key), on=key == on, data_row=key)
        table = d.flush("By branch" if by == "branch" else f"{one + ', by' if one else 'By'} kind of work", d.table(["Branch" if by == "branch" else "Kind of work", "Visits", "Visit hours", "Other paid hours", "Miles", "Notes late", "Missed"], [*[cells(key, n, R[key]) for key, n in names]], stacks=True), d.tag(f"{whole['visits']:,} visits", "cyan"))
        x = R[on]; name = dict(names)[on]; rest = [y for key, y in R.items() if key != on]; n_ = sum(y["counted"] for y in rest); each = lambda f: sum(y[f] * y["counted"] for y in rest if y[f] is not None) / n_ if n_ else None; most = max((sum(y[f] or 0 for f in ("with_you", "drive", "rest")) for y in R.values()), default=1) or 1
        seg = lambda v, tone: el("i", cls=tone, style=f"width:{100 * max(0, v or 0) / most:.2f}%")
        bars = d.panel("Paid minutes for each visit", d.stack(*[d.wrap("barrow loadrow", el("span", n), d.wrap("trackline", seg(y["with_you"], "cyan"), seg(y["drive"], "violet"), seg(y["rest"], "mute"), style="height:11px"), el("b", f"{y['with_you'] + y['drive'] + y['rest']:.0f} min" if y["rest"] is not None else "Not shown")) for key, n in names for y in [R[key]]], d.wrap("flex dots", d.dot("With the patient", "cyan"), d.dot("Driving, about", "violet"), d.dot("Notes and everything else", "mute")), d.txt(f"Driving is the miles on record at {60 / cover.MILE:.0f} miles an hour. That speed is an estimate.")), d.tag(span_words(first, last), "mute"))
        # why they differ, only where the record shows it
        if by == "team": why = d.note("These teams do different work", "A first nursing visit is long and an aide's isn't, so one row here isn't better or worse than another. Compare the same kind of work between branches.", "cyan")
        elif x["rest"] is None or each("rest") is None: why = d.note("Too few people to compare", "Paid hours stay hidden when fewer than three people make a team.", "cyan")
        else:
            gap = x["drive"] + x["rest"] - each("drive") - each("rest"); road = x["drive"] - each("drive")
            if abs(gap) < TALK: why = d.note("About the same as the others", f"The time around each visit is within {TALK} minutes of the other branches.", "mint")
            elif road * gap > 0 and abs(road) >= .75 * abs(gap): why = d.note("The driving explains it" if gap > 0 else "Shorter drives explain it", f"{name} pays for {abs(gap):.0f} {'more' if gap > 0 else 'fewer'} minutes around each visit, and about {abs(road):.0f} of them are driving. Its drives come to {x['miles'] / x['counted']:.1f} miles a visit, against {sum(y['miles'] for y in rest) / n_:.1f} elsewhere.", "cyan")
            else: why = d.note("The record doesn't say why", f"{name} pays for {abs(gap):.0f} {'more' if gap > 0 else 'fewer'} minutes around each visit, and driving is only about {max(0, road * (1 if gap > 0 else -1)):.0f} of them. Ask the team before you decide anything.", "warn")
        behind = [y for y in tw if y["week"] in weeks and (not at(on)["branch"] or y["branch"] == at(on)["branch"]) and (not at(on)["team"] or y["team"] == at(on)["team"])]
        context = d.panel(name, d.stack(d.rows([("With the patient", f"{x['with_you']:.0f} min a visit" if x["with_you"] else "None"), ("Driving, about", f"{x['drive']:.0f} min a visit" if x["drive"] is not None else "None"), ("Notes and everything else", f"{x['rest']:.0f} min a visit" if x["rest"] is not None else "Not shown"), ("People", x["people"])]), why, d.rows([("Interruptions", d.tag("Not in the record", "mute")), ("Breaks taken", d.tag("Not in the record", "mute")), ("How sick the patients were", d.tag("Not weighed here", "mute"))]),
            d.btn("The weeks behind it", Q(show="weeks" if a.get("show") != "weeks" else "") + "#weeks", style="width:100%;justify-content:center")), d.tag("Selected", "cyan"))
        other = [(t, n) for t, (n, _) in TEAMS.items()] if by == "branch" else [(b, b) for b in mine()] if not one else []; inner = lambda key: dict(branch=on, team=key) if by == "branch" else dict(branch=key, team=on)
        split = d.flush(f"{name}, by {'kind of work' if by == 'branch' else 'branch'}", d.table(["", "Visits", "Visit hours", "Other paid hours", "Miles", "Notes late", "Missed"], [d.R(el("b", n), el("a", f"{y['visits']:,}", href=go("visits", **inner(key))), f"{y['hours']:,.0f}", f"{y['other']:,.0f}" if y["other"] is not None else el("span", "Too few people", cls="muted"), f"{y['miles']:,}", el("a", y["late"], href=go("late", **inner(key))), el("a", y["missed"], href=go("missed", **inner(key)))) for key, n in other for y in [carried(tw, facts, weeks, **inner(key))]], stacks=True)) if other else ""
        shown_weeks = d.flush("The weeks behind it", d.table(["Week of", "Branch", "Kind of work", "Visits", "Visit hours", "Paid hours", "Miles"], [[short_day(y["week"]), y["branch"], TEAMS[y["team"]][0], y["visits"], f"{y['visit_hours']:g}", f"{y['paid_hours']:g}" if y["paid_hours"] is not None else "Too few people", f"{y['miles']:,.0f}"] for y in sorted(behind, key=lambda y: (y["week"], y["branch"], list(TEAMS).index(y["team"])), reverse=True)], stacks=True), d.btn("Close", Q(show="")), id="weeks") if a.get("show") == "weeks" else ""
        same = d.panel("The same two counts over 90 days", d.stack(*[gauge(m, add([v for b, v in m90[m].items() if b in mine() and (by == "team" or b == on)]), one or (on if by == "branch" else "")) for m in ("M04.02", "M02.04") if m90.get(m)]))
        talk = d.note(f"{'Nothing here stands out' if not out else 'Look at what stands out'}", ("Luck alone would explain the gaps in late notes and missed visits." if not out else "Luck wouldn't explain it. It still doesn't say why.") + " The branches keep the same order every time, and none of them is ranked.", "mint" if not out else "warn") if by == "branch" and len(mine()) > 1 else ""
        off = max(all_) if all_ else ""; foot = d.txt(f"{many(len(weeks), 'finished week')} of payroll, {span_words(first, last)}. Visits and miles are counted where the patient lives, and paid hours where the person works. This week isn't in it, and neither is anyone's name.")
        return k.desk("EX04", j(d.cols(1.6, 1, d.stack(table, talk, bars, foot), d.stack(context, same)), split, shown_weeks), actions=[d.btn("By kind of work" if by == "branch" else "By branch", Q(by="team" if by == "branch" else "", pick="", show="")) if not one else "", d.btn(f"{USUAL} weeks" if long else f"{SWING} weeks", Q(weeks="" if long else SWING)), d.btn("Notes signed late", go("late", branch=one), "primary")])

    @new(k, app, "EXV", "/leadership/workload/visits", ["measure-rows", "patients"], "The visits behind a count", "Every visit in the count you clicked, and each one opens to its patient.", "The count and the list come from the same rows, so they always match. Each opening is written down.", area="Leadership", role="Leaders")
    def workload_visits():
        k.fresh(whole=True); a = request.args; what = a.get("what") if a.get("what") in ("visits", "late", "missed") else "visits"; b = where(); team = a.get("team") if a.get("team") in TEAMS else ""; long = a.get("weeks") == str(SWING)
        Q = lambda **q: "/leadership/workload/visits?" + urlencode({x: y for x, y in {"what": what, "branch": b, "team": team, "weeks": SWING if long else "", **q}.items() if y})
        with k.seen() as c:
            weeks = finished([r["body"] for r in store.worked(c, "team-week")])[-(SWING if long else USUAL):]; first, last = (weeks[0], (date.fromisoformat(weeks[-1]) + timedelta(6)).isoformat()) if weeks else ("", "")
            l = sorted((x for x in work_facts(c, first, last) if x["what"] == what and x["branch"] in ((b,) if b else mine()) and (not team or x["team"] == team)), key=lambda x: (x["day"], x["patient"]), reverse=True); part, more, said_ = paged(l, Q); names = who(c, {x["patient"] for x in part}); k.note(c, "read", "The visits behind a count", about=what, branch=b or "All", count=len(l))
        title = {"visits": "Visits made", "late": "Notes signed late", "missed": "Visits missed"}[what]
        top = d.wrap("flex", el("b", f"{len(l):,}", cls="big cyan", data_total=len(l)), d.sub(title, f"{b or 'All branches'}{', ' + TEAMS[team][0].lower() if team else ''}. {span_words(first, last)}, {many(len({x['patient'] for x in l}), 'patient')}." if weeks else ""), style="gap:18px;align-items:center")
        turn = d.wrap("flex", *[d.btn(t, Q(what=x, page=""), "primary" if what == x else "") for x, t in (("late", "Notes late"), ("missed", "Missed"), ("visits", "Every visit"))])
        table = d.flush(title, d.table(["Patient", "What the record says", "When", "Branch"], [d.R(names.get(x["patient"], x["patient"]), x["says"], short_day(x["day"]), x["branch"], href=k.url("CL01", patientId=x["patient"])) for x in part], empty="Nothing is in this count.", stacks=True), d.txt(said_))
        return k.desk("EXV", d.stack(turn, top, table, more), title=title, actions=[d.btn("Back to workload", k.url("EX04"))])

    # ---- EX03, more hours for one team in one week

    def this_week(c, now): return monday(now.date())
    def booked(c, a, b): return [r["body"] | {"branch": r["branch"], "patient": r["patient_id"]} for r in c.execute("select body, branch, patient_id from record where source = 'visits' and body->>'date' between %s and %s and body->>'status' in ('scheduled', 'done', 'missed')", (a, b)).fetchall() if r["body"]["discipline"] in OF]
    def before(tw, branch, team, week, n):
        """The finished weeks before this one for a team, newest last."""
        return sorted((r for r in tw if r["branch"] == branch and r["team"] == team and r["closed"] and r["week"] < week), key=lambda r: r["week"])[-n:]
    def supply(tw, branch, team, week, days_off):
        """What a usual week gives, in hours with patients: the average of the last finished weeks, less a fifth of one person's usual week for each weekday off."""
        l = before(tw, branch, team, week, USUAL); usual = mean(r["visit_hours"] for r in l) if l else 0.0; people = max((r["people"] for r in l), default=0); paid, inside = sum(r["paid_hours"] or 0 for r in l), sum(r["paid_visit_hours"] or 0 for r in l); lost = min(usual, days_off * usual / people / 5) if people else 0.0
        s = [r["visit_hours"] for r in before(tw, branch, team, week, SWING)]; return dict(weeks=l, usual=round(usual, 1), lost=round(lost, 1), have=round(round(usual, 1) - round(lost, 1), 1), people=people, share=round(10 * inside / paid, 1) if paid else None, swing=round(median(abs(x - y) for x, y in zip(s, s[1:])), 1) if len(s) > 2 else 0.0)
    def staffing(need, have, usable, extra=0.0):
        """The whole sum, from numbers already rounded to a tenth, so the page adds up the way a person would check it."""
        want = round(need + extra, 1); return dict(want=want, before=round(max(0, want - have), 1), after=round(max(0, want - have - usable), 1), room=round(max(0, have + usable - want), 1))

    @k.screen("EX03", needs=["scenario", "team-week", "visits"], path="/leadership/scenarios")
    def staffing_page():
        k.fresh(whole=True); a = request.args; b = where(first=True)
        with k.seen() as c:
            now = k.now(c); W = this_week(c, now); tw = [r["body"] for r in store.worked(c, "team-week")]; took = cover.usual(c, b); ahead = (W + timedelta(7)).isoformat(); closed = finished(tw)
            all_weeks = ([ahead] if c.execute("select 1 from record where source = 'visits' and body->>'date' between %s and %s limit 1", (ahead, (W + timedelta(13)).isoformat())).fetchone() else []) + [W.isoformat()] + [w for w in reversed(closed) if w < W.isoformat()][:USUAL]
            week = a.get("week") if a.get("week") in all_weeks else W.isoformat(); end = (date.fromisoformat(week) + timedelta(6)).isoformat(); l = [x for x in booked(c, week, end) if x["branch"] == b]
            waits = [r for r in store.worked(c, "visit-gap") if r["branch"] == b and r["body"]["kind"] == "no day yet" and (r["body"]["week"] or [""])[0] <= end and (r["body"]["week"] or ["", ""])[1] >= week]
            jobs = {r["person_id"]: JOB[r["role"]] for r in c.execute("select person_id, role from person where branch = %s and role = any(%s)", (b, list(JOB))).fetchall()}; gone = cover.off(c, week, end) if k.may("time-off") else set(); rooms = {r["body"]["discipline"]: r["body"]["openings_for_new_patients"] for r in store.find(c, "open-capacity", branch=b, week_of=week)} if k.may("open-capacity") else None
            pay = [r["body"] for r in store.find(c, "payroll-weeks")] if k.money() and k.may("payroll-weeks") else None; saved = [x for x in mine_too(c, "hours", lambda x: x["at"]) if x["branch"] in mine()]
            T = {}
            for t, (n, _) in TEAMS.items():
                v = [x for x in l if OF[x["discipline"]] == t]; w = [r["body"] for r in waits if OF[r["body"]["discipline"]] == t]; off = {(s, y) for s, y in gone if jobs.get(s) == t and date.fromisoformat(y).weekday() < 5}
                T[t] = dict(supply(tw, b, t, week, len(off)), name=n, visits=v, waits=w, off=len(off), need=round(sum(cover.length(x["visit_type"], took) for x in v) / 60 + sum(r["count"] * cover.length(r["visit_type"], took) for r in w) / 60, 1), length=mean([cover.length(x["visit_type"], took) for x in v]) if v else 45, open=sum(rooms.get(x, 0) for x in TEAMS[t][1]) if rooms is not None and any(x in rooms for x in TEAMS[t][1]) else None)
            team = a.get("team") if a.get("team") in TEAMS else max(T, key=lambda t: round(T[t]["need"] - T[t]["have"], 1)); x = T[team]; show = a.get("show") if a.get("show") in ("visits", "waits", "weeks") else ""
            k.note(c, "read", "Staffing what-ifs", branch=b, week=week); rows = sorted(({"patient": v["patient"], "day": v["date"], "says": words.VISIT.get(v["visit_type"], "Visit"), "state": {"done": "Made", "missed": "Missed", "scheduled": "To do"}[v["status"]]} for v in x["visits"]), key=lambda y: (y["day"], y["patient"])) if show == "visits" else [{"patient": r["patient"], "day": None, "says": r["what"], "state": "No day yet"} for r in x["waits"]] if show == "waits" else []
            Q = lambda **q: "/leadership/scenarios?" + urlencode({y: z for y, z in {"branch": b, "week": week, "team": team, **{n: a.get(n) for n in ("add", "share", "extra")}, **q}.items() if z not in (None, "")}); part, more, count_ = paged(rows, lambda **q: Q(show=show, **q) + "#behind"); names = who(c, {y["patient"] for y in part}) if k.may("patients") else {}
        share0 = x["share"] if x["share"] is not None else 5.0; hours = number("add", 0, 200, SHIFT); share = number("share", 1, 10, share0); extra = int(number("extra", 0, 200, 0)); usable = round(hours * share / 10, 1); more_need = round(extra * x["length"] / 60, 1); s = staffing(x["need"], x["have"], usable, more_need); cost = None
        if pay is not None and x["people"] >= FEWEST:
            who_ = {i for i, t in jobs.items() if t == team}; some = [r for r in pay if r["staff_id"] in who_ and r["week_of"] in {w["week"] for w in x["weeks"]}]; paid = sum(r["paid_hours"] for r in some); cost = round(sum(r["pay_cents"] + r["mileage_cents"] for r in some) / paid) if paid else None
        nights = f"{short_day(week)} to {short_day(end)}"; over = end < now.date().isoformat(); told = "This week" if week == W.isoformat() else "Next week" if week > W.isoformat() else "A finished week"
        inputs = d.panel("What if", el("form", el("input", type="hidden", name="branch", value=b), el("input", type="hidden", name="week", value=week), el("input", type="hidden", name="team", value=team), d.say("add", "Paid hours to add", "number", shown(hours), min=0, max=200, step="0.5", inputmode="decimal", hint="Sixteen is two eight-hour shifts."), d.say("share", "Hours with patients in every 10 paid", "number", shown(share), min=1, max=10, step="0.1", inputmode="decimal", hint=f"This team's own last {many(len(x['weeks']), 'week')} gave {share0:g}. The rest is driving, notes and the office." if x["share"] is not None else "Too few people to show their own, so this starts at 5."), d.say("extra", "Extra visits that week", "number", extra, min=0, max=200, step=1, inputmode="numeric", hint="For new patients, if you expect some."), el("button", "Work it out", cls="btn primary"), action="/leadership/scenarios", cls="asks plan-form"), d.tag("Only a what-if", "violet"))
        facts = d.panel(f"{x['name']}, {b}", d.stack(d.rows([("Week", nights), ("Visits on the schedule", el("a", len(x["visits"]), href=Q(show="visits") + "#behind", cls="cyan strong", data_count=len(x["visits"]))), ("Ordered, with no day yet", el("a", sum(r["count"] for r in x["waits"]), href=Q(show="waits") + "#behind", cls="cyan strong", data_count=sum(r["count"] for r in x["waits"]))), ("Weekdays off on the calendar", x["off"]), ("Openings the scheduler posted", "Your job doesn't show this" if rooms is None else "Not posted" if x["open"] is None else x["open"])]), d.note("These hours need a person", f"They only help if somebody with the right license is free that week. FAITH hasn't asked anyone, and nothing on the schedule has changed.", "warn"), d.btn("The weeks behind it", Q(show="weeks") + "#behind", style="width:100%;justify-content:center")))
        top = max(x["have"] + usable, s["want"], .1); bar = lambda t, v, tone: d.wrap("barrow loadrow", el("span", t), d.wrap("trackline", el("i", cls=tone, style=f"width:{100 * v / top:.2f}%"), style="height:11px"), el("b", hrs(v)))
        lead = d.stats(("Added expense" if cost is not None else "Paid hours added", cash(hours * cost) if cost is not None else hrs(hours), f"{hrs(hours)} at ${cost / 100:,.2f} an hour, with miles" if cost is not None else "Cost shows only to jobs that see money" if not k.money() else "Too few people to show a cost", ""), ("Hours with patients", hrs(usable), f"{hrs(round(hours - usable, 1))} go to driving, notes and the office", "cyan"), ("Still short" if s["after"] else "Room left", hrs(s["after"] or s["room"]), f"It was short {hrs(s['before'])}" if s["before"] else "The usual week already covers it", "warn" if s["after"] else "mint"))
        low, high = round(max(0, s["want"] - x["swing"]), 1), round(s["want"] + x["swing"], 1); none = lambda v: hrs(v) if v else "None"; line = lambda n, w: [el("b", n), hrs(w), none(round(max(0, w - x["have"]), 1)), none(round(max(0, w - x["have"] - usable), 1))]
        result = d.panel(f"{told}, with {hrs(hours)} added", d.stack(lead, bar("A usual week gives", x["have"], "cyan"), bar("With the added hours", round(x["have"] + usable, 1), "mint"), bar("The visits need", s["want"], "warn"), d.flush("If the week is lighter or heavier", d.table(["", "Visits need", "Short without it", "Short with it"], [line("Lighter", low), line("As planned", s["want"]), line("Heavier", high)], stacks=True), d.txt(f"{hrs(x['swing'])} either way")), d.txt(f"Lighter and heavier are how much one week has usually differed from the next here, over {SWING} weeks.")), d.tag("Only a what-if", "violet"))
        others = d.flush(f"Every team in {b}, {nights}", d.table(["Kind of work", "Visits need", "A usual week gives", "Difference", "Openings posted"], [d.R(el("b", y["name"]), hrs(y["need"]), hrs(y["have"]), el("span", f"{hrs(round(y['need'] - y['have'], 1))} short" if y["need"] > y["have"] else f"{hrs(round(y['have'] - y['need'], 1))} to spare", cls="warn strong" if y["need"] > y["have"] else ""), "Not shown" if rooms is None else "Not posted" if y["open"] is None else y["open"], href=Q(team=t, add="", share="", extra=""), on=t == team) for t, y in T.items()], stacks=True), d.txt("The usual week is what each team really did, not the most it could do"))
        behind = d.flush({"visits": f"{len(x['visits'])} visits on the schedule", "waits": "Ordered, with no day yet"}[show], d.table(["Patient", "Visit", "Day", ""], [d.R(names.get(y["patient"], y["patient"]), y["says"], short_day(y["day"]) if y["day"] else "None yet", d.tag(y["state"], {"Made": "mint", "Missed": "red"}.get(y["state"], "cyan" if y["day"] else "warn")), href=k.url("CL01", patientId=y["patient"])) for y in part], stacks=True), d.flex(d.txt(count_), more, d.btn("Close", Q(show=""))), id="behind") if show in ("visits", "waits") else d.flush("The weeks behind it", d.table(["Week of", "Visits", "Hours with patients", "Paid hours", "People"], [[short_day(r["week"]), r["visits"], hrs(r["visit_hours"]), hrs(r["paid_hours"]) if r["paid_hours"] is not None else "Too few people", r["people"]] for r in reversed(before(tw, b, team, week, SWING))], stacks=True), d.btn("Close", Q(show="")), id="behind") if show == "weeks" else ""
        # what was saved before, and what the week really did
        real_ = {(r["branch"], r["team"], r["week"]): r for r in tw if r["closed"]}
        def was(y): r = real_.get((y["branch"], y["team"], y["week"])); return d.sub(f"{hrs(r['visit_hours'])} made", f"{hrs(round(abs(r['visit_hours'] - y['want']), 1))} {'more' if r['visit_hours'] > y['want'] else 'fewer'} than it said the visits would need") if r else "The week isn't closed yet"
        kept = d.flush("Saved what-ifs", d.table(["Name", "For", "Hours added", "Still short", "What really happened"], [d.R(d.sub(y["name"], f"Saved {clock(y['at'])}, {y['by_role']}"), f"{TEAMS[y['team']][0]}, {y['branch']}, week of {short_day(y['week'])}", j(hrs(y["hours"]), d.wrap("muted small", cash(y["cost_cents"])) if k.money() and y.get("cost_cents") else ""), hrs(y["after"]) if y["after"] else "None", was(y), href="/leadership/scenarios?" + urlencode(dict(branch=y["branch"], team=y["team"], week=y["week"], add=shown(y["hours"]), share=shown(y["share"]), extra=y["extra"]))) for y in saved[:12]], stacks=True), d.txt(many(len(saved), "what-if"))) if saved else ""
        told_ = ["The visits need the hours each kind of visit has usually taken in this branch in the last 60 days, one patient after another.", f"A usual week is the average hours with patients in the last {many(len(x['weeks']), 'finished week')}. It's what the team did, so the team may be able to do more.", "Each weekday off takes a fifth of one person's usual week.", f"Out of every 10 paid hours, {share:g} are with patients. The rest is driving, notes and the office.", "The added hours start the day somebody agrees to work them. FAITH hasn't checked who's free.", "Visits with no day yet are counted once each, at their usual length. A missed visit still counts, because the patient still needed it.", *(["The cost is this team's own pay and mileage for each paid hour in the same weeks. It leaves out taxes, benefits and overtime."] if cost is not None else [])]
        assumed = d.dialog("assumed", "What this takes for granted", d.stack(*[d.row(t, "") for t in told_])); can = k.may_write("scenario"); choose_ = d.wrap("columns", choose("Branch", "branch", [(y, y) for y in mine()], b, lambda v: Q(branch=v, team="", add="", share="", extra="")) if len(mine()) > 1 else "", choose("Week", "week", [(w, f"{'This week' if w == W.isoformat() else 'Next week' if w > W.isoformat() else 'Week'}, {short_day(w)}") for w in all_weeks], week, lambda v: Q(week=v)), choose("Kind of work", "team", [(t, n) for t, (n, _) in TEAMS.items()], team, lambda v: Q(team=v, add="", share="", extra="")), style="grid-template-columns:repeat(auto-fit,minmax(180px,1fr))")
        save = d.dialog("save", "Save this what-if", d.form("/leadership/scenarios/save", d.say("name", "What to call it", value=f"{x['name']}, {b}, {hrs(hours)} more", need=True, maxlength=90), d.note("Only the what-if is saved", "Nobody is booked, asked or paid. When the week is over, this page shows it beside what really happened.", "cyan"), save="Save it", branch=b, team=team, week=week, add=shown(hours), share=shown(share), extra=extra)) if can else None
        empty = d.note("Nothing is on the schedule yet for the week after this one", "Next week shows here once somebody books its first visit.", "cyan") if all_weeks[0] == W.isoformat() else ""
        return k.desk("EX03", j(choose_, d.cols(1, 1.8, d.stack(inputs, facts), d.stack(result, d.note(f"Check it on {short_day((date.fromisoformat(end) + timedelta(1)).isoformat())}" if not over else "This week is over", "Save it, and the page shows what the team really did beside what you expected." if not over else "Use it to see what more hours would have done.", "cyan"), empty)), others, behind, kept), title="Staffing what-ifs", actions=[d.btn("Start over", Q(add="", share="", extra="")), d.btn("What it takes for granted", open="assumed"), d.btn("Save this what-if", open="save", tone="primary", off=None if can else "Your job can read these and not save one")], dialogs=[y for y in (assumed, save) if y])

    @k.change("/leadership/scenarios/save", writes="scenario")
    def save_hours():
        f = request.form; b, team, week = f.get("branch"), f.get("team"), f.get("week"); hours, share, extra = saved_number("add"), saved_number("share"), saved_number("extra"); name = said("name", 90)
        if not k.may("team-week") or not k.may("visits"): return k.refuse("A staffing what-if")
        if b not in mine() or team not in TEAMS or not a_day(week) or a_day(week) != monday(a_day(week)): return k.back("Pick a branch, a week and a kind of work first.", to="/leadership/scenarios")
        if not name or hours is None or share is None or extra is None or not 0 <= hours <= 200 or not 1 <= share <= 10 or not 0 <= extra <= 200: return k.back("Give it a name, and hours between 0 and 200.", again=True)
        k.fresh(whole=True); end = (a_day(week) + timedelta(6)).isoformat()
        with k.seen() as c:          # worked out again here, so what's saved never comes from the address bar
            tw = [r["body"] for r in store.worked(c, "team-week")]; took = cover.usual(c, b); v = [x for x in booked(c, week, end) if x["branch"] == b and OF[x["discipline"]] == team]; w = [r["body"] for r in store.worked(c, "visit-gap") if r["branch"] == b and r["body"]["kind"] == "no day yet" and OF.get(r["body"]["discipline"]) == team and (r["body"]["week"] or [""])[0] <= end and (r["body"]["week"] or ["", ""])[1] >= week]
            jobs = {r["person_id"] for r in c.execute("select person_id, role from person where branch = %s and role = any(%s)", (b, list(JOB))).fetchall() if JOB[r["role"]] == team}; off = len({(s, y) for s, y in cover.off(c, week, end) if s in jobs and date.fromisoformat(y).weekday() < 5}) if k.may("time-off") else 0
            x = supply(tw, b, team, week, off); need = round(sum(cover.length(y["visit_type"], took) for y in v) / 60 + sum(r["count"] * cover.length(r["visit_type"], took) for r in w) / 60, 1); long = mean([cover.length(y["visit_type"], took) for y in v]) if v else 45; usable = round(hours * share / 10, 1); s = staffing(need, x["have"], usable, round(int(extra) * long / 60, 1)); cost = None
            if k.money() and k.may("payroll-weeks") and x["people"] >= FEWEST: some = [r["body"] for r in store.find(c, "payroll-weeks") if r["body"]["staff_id"] in jobs and r["body"]["week_of"] in {y["week"] for y in x["weeks"]}]; paid = sum(r["paid_hours"] for r in some); cost = round(sum(r["pay_cents"] + r["mileage_cents"] for r in some) / paid) if paid else None
            key = store.new_key("scenario"); store.put(c, "scenario", key, dict(kind="hours", name=name, branch=b, team=team, week=week, hours=hours, share=share, extra=int(extra), need=need, want=s["want"], have=x["have"], usable=usable, before=s["before"], after=s["after"], room=s["room"], cost_cents=round(hours * cost) if cost is not None else None, at=k.now(c).isoformat(timespec="minutes"), by=g.me["person_id"], by_role=g.me["role"]), None, b, why="Saved a staffing what-if"); k.note(c, "changed", "Saved a staffing what-if", branch=b, week=week, hours=hours)
        return k.back("Saved. The schedule hasn't changed.", to="/leadership/scenarios?" + urlencode(dict(branch=b, team=team, week=week, add=shown(hours), share=shown(share), extra=int(extra))))

    # ---- IN06, one day in one branch against two other ways to cover it

    EXTRA = {"RN": ("One more nurse", "nurse"), "PT": ("One more physical therapist", "physical therapist"), "AIDE": ("One more aide", "aide")}
    FIRST = ("SOC", "ROC", "EVAL")          # a start, a return home and a first therapy visit go ahead of the rest, because each has its own time limit
    def laid_out(c, b, day, now, extra):
        """The day as it stands, and what each choice would do to it. Everything is counted from the schedule the scheduler sees, and none of it is written anywhere."""
        D = cover.Day(c, day); D.took = cover.usual(c, b); team = {p["id"] for p in D.folk if p["branch"] == b}; today = day == now.date().isoformat(); left = min(cover.FULL_DAY, max(0, cover.SHUTS.hour * 60 - now.hour * 60 - now.minute)) if today else cover.FULL_DAY
        rows = [r["body"] | {"patient": r["patient_id"]} for r in c.execute("select body, patient_id from record where source = 'visits' and branch = %s and body->>'date' = %s and body->>'status' in ('scheduled', 'done', 'missed')", (b, day)).fetchall()]
        def stands(v): return "Made" if v["status"] == "done" else "Missed" if v["status"] == "missed" else "Nobody is on it" if not v["staff_id"] else "The person on it doesn't make visits here now" if v["staff_id"] in D.left else "The person on it is off that day" if (v["staff_id"], day) in D.gone else "The person on it has a license that ran out" if v["staff_id"] in D.old else "Covered"
        usual = {}
        for r in c.execute("""select patient_id p, body->>'discipline' d, body->>'staff_id' s, count(*) n, max(body->>'date') last from record where source = 'visits' and body->>'status' = 'done' and body->>'date' < %s and patient_id = any(%s) and body->>'staff_id' is not null group by 1, 2, 3 order by 4, 5""", (day, [v["patient"] for v in rows])).fetchall(): usual[(r["p"], r["d"])] = r["s"]          # the one who's been most often, and the latest of two who tie
        out = [dict(id=v["visit_id"], patient=v["patient"], role=v.get("role"), kind=v["visit_type"], disc=v["discipline"], now=stands(v), usual=usual.get((v["patient"], v["discipline"])), staff=v["staff_id"], time=cover.when(v) if v["status"] == "scheduled" else None, body=v) for v in rows]
        for x in out: x["ok"] = x["now"] in ("Made", "Covered"); x["add"] = x["move"] = "As it is" if x["ok"] else "Still nobody"; x["same"] = x["ok"] and x["usual"] == x["staff"]; x["move_same"] = x["same"]
        open_ = sorted((x for x in out if x["now"] not in ("Made", "Covered", "Missed")), key=lambda x: (x["kind"] not in FIRST, x["time"] or (9999,), cover.length(x["kind"], D.took) + cover.road(x["kind"], D.took), x["id"]))
        spent = miles = 0
        for x in open_:          # one more person, filled up until their day is full
            m = cover.length(x["kind"], D.took) + cover.road(x["kind"], D.took)
            if extra in cover.SAME.get(x["role"], (x["role"],)) and spent + m <= left: spent += m; miles += D.took.get(x["kind"], (45, 11))[1]; x["add"] = "The added person"
        moved = Counter(); miles_b = 0
        for x in open_:          # the people already here, one visit after another, each inside the day and the time that was agreed
            v = x["body"]; m = cover.length(x["kind"], D.took) + cover.road(x["kind"], D.took); want = dict(patient=x["patient"], branch=b, role=x["role"], visit_type=x["kind"], start=v.get("planned_start"), end=v.get("planned_end"), visit=x["id"], staff_id=x["staff"], slot=x["id"])
            can = [p for p in D.able(want) if p["result"][0] == "Available" and not p["now"] and (not today or cover.load([y for y in p["visits"] if y["status"] != "done"], D.took) + m <= left)]
            if can:
                p = next((p for p in can if p["id"] == x["usual"]), can[0]); D.on.remove(next(y for y in D.on if y["visit_id"] == x["id"])); D.on.append(v | {"staff_id": p["id"]}); moved[p["id"]] += 1; miles_b += D.took.get(x["kind"], (45, 11))[1]; x["move"] = "Someone who's been before" if p["made"] else "Someone new to them"; x["move_same"] = p["id"] == x["usual"]
        return dict(rows=out, open=open_, left=left, spent=spent, miles=miles, miles_b=miles_b, helpers=len(moved), busiest=max(moved.values(), default=0), team=len(team), stamp=hashlib.sha256(json.dumps(sorted((x["id"], x["staff"] or "", x["body"]["status"], x["body"].get("planned_start") or "", x["now"]) for x in out)).encode()).hexdigest()[:16])
    def compared(L):
        """The three columns: now, one more person, and the people already here."""
        rows = L["rows"]; n = len(rows); ok = {"now": sum(x["ok"] for x in rows), "add": sum(x["ok"] or x["add"] == "The added person" for x in rows), "move": sum(x["ok"] or x["move"].startswith("Someone") for x in rows)}; known = [x for x in rows if x["usual"]]
        same = {"now": sum(x["same"] for x in known), "add": sum(x["same"] for x in known), "move": sum(x["move_same"] for x in known)}; bad = [x for x in rows if not x["ok"]]; calls = len({x["patient"] for x in bad}); new_ = lambda f: len({x["patient"] for x in bad if x[f] != "Still nobody"})
        return dict(due=n, ok=ok, known=len(known), same=same, calls=calls, told={"now": 0, "add": new_("add"), "move": new_("move")}, miles={"now": 0, "add": round(L["miles"]), "move": round(L["miles_b"])})
    def day_word(day, now): return "today" if day == now.date().isoformat() else f"{date.fromisoformat(day):%A}, {short_day(day)}"

    @k.screen("IN06", needs=["scenario", "visits", "time-off", "staff"], path="/intelligence/scenarios")
    def compare_day():
        k.fresh(whole=True); a = request.args; b = where(first=True); extra = a.get("who") if a.get("who") in EXTRA else "RN"
        with k.seen() as c:
            now = k.now(c); today = now.date().isoformat(); days = [r["d"] for r in c.execute("select distinct body->>'date' d from record where source = 'visits' and branch = %s and body->>'date' between %s and %s and body->>'status' in ('scheduled', 'done', 'missed') order by 1", (b, today, (now.date() + timedelta(13)).isoformat())).fetchall()]; day = a.get("day") if a.get("day") in days else days[0] if days else today
            L = laid_out(c, b, day, now, extra); X = compared(L); saved = [x for x in mine_too(c, "day", lambda x: x["at"]) if x["branch"] in mine()]; show = a.get("show") if a.get("show") in ("open", "same", "calls", "all") else "open"
            real_ = {(y["branch"], y["day"]): c.execute("select count(*) n, count(*) filter (where body->>'status' = 'done') made from record where source = 'visits' and branch = %s and body->>'date' = %s and body->>'status' in ('scheduled', 'done', 'missed')", (y["branch"], y["day"])).fetchone() for y in saved[:12] if y["day"] < today}
            pick_ = [x for x in L["rows"] if (not x["ok"] if show in ("open", "calls") else bool(x["usual"]) if show == "same" else True)]; pick_.sort(key=lambda x: (x["ok"], x["move_same"] if show == "same" else 0, x["patient"], x["id"])); Q = lambda **q: "/intelligence/scenarios?" + urlencode({y: z for y, z in {"branch": b, "day": day, "who": extra, "show": show if show != "open" else "", **q}.items() if z}); part, more, count_ = paged(pick_, lambda **q: Q(**q) + "#behind"); names = who(c, {x["patient"] for x in part}); k.note(c, "read", "One day's schedule against two choices", branch=b, day=day)
        name, noun = EXTRA[extra]; n = X["due"]; gone = n - X["ok"]["now"]; when_ = day_word(day, now); last = next((y for y in saved if y["branch"] == b and y["day"] == day), None); timed = sum(bool(x["body"].get("planned_start")) for x in L["open"]); fits = sum(extra in cover.SAME.get(x["role"], (x["role"],)) for x in L["open"])
        inputs = d.panel("The day", d.stack(*([choose("Branch", "branch", [(x, x) for x in mine()], b, lambda v: Q(branch=v, day="", show="", page=""))] if len(mine()) > 1 else []), choose("Day", "day", [(x, "Today" if x == today else f"{date.fromisoformat(x):%A}, {short_day(x)}") for x in days] or [(today, "Today")], day, lambda v: Q(day=v, page="")), choose("The person you'd add", "who", [(x, t) for x, (t, _) in EXTRA.items()], extra, lambda v: Q(who=v, page="")),
            d.rows([("Visits due", el("a", n, href=Q(show="all") + "#behind", cls="cyan strong", data_count=n)), ("Nobody can make them now", el("a", gone, href=Q(show="") + "#behind", cls="cyan strong", data_count=gone)), ("Schedule read", clock(now))])), d.tag("Only a what-if", "violet"))
        keeps = d.panel("What stays as it is", d.rows([("The day each patient agreed to", d.tag("Kept", "mint")), ("A time somebody agreed", d.tag("Kept", "mint")), ("Who's allowed to make each visit", d.tag("Checked", "mint")), ("The real schedule", d.tag("Never changed", "mute"))]))
        line = lambda t, under, key, f: d.R(d.sub(t, under), *[el("a", f(c_), href=Q(show=key) + "#behind") if key else f(c_) for c_ in ("now", "add", "move")], data_row=t)
        table = d.flush(f"What changes, {when_}", d.table(["", "As it stands", name, "The people already here"], [line("Visits somebody can make", "Out of every visit due", "open", lambda c_: f"{X['ok'][c_]} of {n}"), line("Visits with nobody", "Each one needs a new person or a new day", "open", lambda c_: n - X["ok"][c_]), line("Keep their usual person", "Whoever has seen them most for this kind of visit", "same", lambda c_: f"{X['same'][c_]} of {X['known']}"),
            line("Patients to call", "Told who's coming, or that nobody can", "calls", lambda c_: X["calls"]), line("Told someone new is coming", "The rest hear that nobody can, and pick a new day", "calls", lambda c_: X["told"][c_]), line("Extra miles, about", "The usual drive for each kind of visit", "", lambda c_: X["miles"][c_] or "None")], stacks=True), d.tag(f"{b}, {when_}", "cyan"))
        more_ = {c_: X["ok"][c_] - X["ok"]["now"] for c_ in ("add", "move")}
        if not gone: says = d.note("Every visit has somebody", f"Neither choice is needed {when_}.", "mint")
        elif not any(more_.values()): says = d.note("Neither choice covers any of them", "Somebody has to call these patients and find a new day.", "warn")
        else: says = d.note(f"{name} covers {more_['add']}, and the people already here cover {more_['move']}", " ".join(x for x in (f"{fits} of the {many(len(L['open']), 'open visit')} can be made by a {noun}, and there's time for {more_['add']}." if fits != more_["add"] else "", f"The second way needs {many(L['helpers'], 'person') if L['helpers'] == 1 else str(L['helpers']) + ' people'} to say yes, and the busiest takes {many(L['busiest'], 'more visit')}." if more_["move"] else "", "It's the scheduler's call, not FAITH's.") if x), "cyan")
        note_ = d.note("Nobody has asked these patients about a time" if not timed else f"{timed} of {len(L['open'])} have a time somebody agreed", ("The record holds the day and no time, so FAITH keeps the day and can't tell whether a new time would suit them. That's the first thing to ask." if not timed else "Those stay inside the agreed time. The rest have a day and no time, so somebody has to ask."), "warn") if L["open"] else ""
        titles = {"open": "Nobody can make these now", "calls": "Patients to call", "same": "Who has a usual person", "all": "Every visit due"}
        cell = lambda x, f: d.tag("The added person", "cyan") if x[f] == "The added person" else d.tag(x[f], "mint") if x[f].startswith("Someone") else "As it is" if x["ok"] else d.tag("Still nobody", "red")
        behind = d.flush(titles[show], d.table(["Patient", "As it stands", name, "The people already here", *(["Usual person"] if show == "same" else [])], [d.R(d.sub(names.get(x["patient"], x["patient"]), words.VISIT.get(x["kind"], "Visit")), x["now"], cell(x, "add"), cell(x, "move"), *(["Kept" if x["same"] else "Kept if they move" if x["move_same"] else "Someone else"] if show == "same" else []), href=k.url("CL01", patientId=x["patient"])) for x in part], empty="Every visit has somebody.", stacks=True), d.flex(d.txt(count_), more, d.btn("Every visit", Q(show="all") + "#behind") if show != "all" else d.btn("Only the open ones", Q(show="") + "#behind")), id="behind")
        old = last and last["stamp"] != L["stamp"]
        def happened(y): r = real_.get((y["branch"], y["day"])); return d.sub(f"{r['made']} of {r['n']} made", f"It was {y['ok']['now']} of {y['due']} with nothing changed") if r else "That day isn't over"
        before_ = d.flush("Saved before", d.table(["Name", "As it stood", "One more person", "People already here", "What really happened"], [d.R(d.sub(y["name"], f"{y['branch']}, {short_day(y['day'])}, saved {clock(y['at'])}"), f"{y['ok']['now']} of {y['due']}", f"{y['ok']['add']} of {y['due']}", f"{y['ok']['move']} of {y['due']}", happened(y), href="/intelligence/scenarios?" + urlencode(dict(branch=y["branch"], day=y["day"], who=y["who"])), on=y is last) for y in saved[:12]], stacks=True), d.txt(many(len(saved), "what-if")), id="saved") if saved else ""
        stale = d.note("The schedule changed since you saved this", f"{last['name']} was saved {clock(last['at'])}. The numbers here are the new ones, so save it again before you use it.", "warn") if old else ""
        told_ = [f"An added {noun} works {hrs(L['left'] / 60)}" + (", from now until 5:00 PM." if day == today else ", a full day."), "Each visit takes the time that kind of visit has usually taken in this branch in the last 60 days, with its usual drive.", "First visits, returns from the hospital and first therapy visits go first. After that it's agreed times, then the shortest.", "Nobody already here goes over eight hours that day, and nobody on a day off or with a license that ran out is counted.", "Licenses are checked. Skills like wound care aren't, so a nurse manager still has to look.", "A visit somebody already missed today can't be covered by either choice.", "What an added person costs isn't here. The staffing page shows it to jobs that see money."]
        assumed = d.dialog("assumed", "What this takes for granted", d.stack(*[d.row(t, "") for t in told_])); can = k.may_write("scenario"); save = d.dialog("save", "Save this what-if", d.form("/intelligence/scenarios/save", d.say("name", "What to call it", value=f"{b}, {short_day(day)}", need=True, maxlength=90), d.note("Only the numbers are saved", "No visit moves and nobody gets a call or a message.", "cyan"), save="Save it", branch=b, day=day, who=extra)) if can and L["rows"] else None
        if not L["rows"]: return k.desk("IN06", d.cols(1, 2, inputs, d.panel("Nothing is on the schedule", d.sub("No visit is booked for this day", "Pick another day."))), title="One day, three ways")
        return k.desk("IN06", j(stale, d.cols(1, 2, d.stack(inputs, keeps), d.stack(table, says, note_)), behind, before_), title="One day, three ways", actions=[d.btn("Start over", "/intelligence/scenarios?" + urlencode(dict(branch=b))), d.btn("What it takes for granted", open="assumed"), d.btn("Saved before", "#saved") if saved else "", d.btn("Save this what-if", open="save", tone="primary", off=None if can else "Your job can read these and not save one")], dialogs=[y for y in (assumed, save) if y])

    @k.change("/intelligence/scenarios/save", writes="scenario")
    def save_day():
        f = request.form; b, day, extra, name = f.get("branch"), f.get("day"), f.get("who"), said("name", 90)
        if not (k.may("visits") and k.may("time-off") and k.may("staff")): return k.refuse("One day's schedule against two choices")
        if b not in mine() or not a_day(day) or extra not in EXTRA: return k.back("Pick a branch and a day first.", to="/intelligence/scenarios")
        if not name: return k.back("Give it a name.", again=True)
        k.fresh(whole=True)
        with k.seen() as c:
            now = k.now(c)
            if day < now.date().isoformat(): return k.back("That day is over.", to="/intelligence/scenarios")
            L = laid_out(c, b, day, now, extra); X = compared(L)
            if not L["rows"]: return k.back("Nothing is on the schedule that day.", to="/intelligence/scenarios")
            store.put(c, "scenario", store.new_key("scenario"), dict(kind="day", name=name, branch=b, day=day, who=extra, stamp=L["stamp"], due=X["due"], ok=X["ok"], same=X["same"], known=X["known"], calls=X["calls"], told=X["told"], miles=X["miles"], at=now.isoformat(timespec="minutes"), by=g.me["person_id"], by_role=g.me["role"]), None, b, why="Saved a what-if for one day"); k.note(c, "changed", "Saved a what-if for one day", branch=b, day=day)
        return k.back("Saved. No visit has moved.", to="/intelligence/scenarios?" + urlencode(dict(branch=b, day=day, who=extra)))

    # ---- EX06, six weeks of cash

    def books(c):
        """The claims, the deposits, the ledger's months and the payroll weeks, as they're known now."""
        paid = defaultdict(list); [paid[r["body"]["claim_id"]].append((date.fromisoformat(r["body"]["paid"]), r["body"]["paid_cents"])) for r in store.find(c, "remittances")]; no = {r["body"]["claim_id"]: date.fromisoformat(r["body"]["denied"]) for r in store.find(c, "denials") if r["body"].get("denied")}
        went = {}          # a claim sent from FAITH is in the steps, not on the claim itself
        for r in store.find(c, "claim-work"):
            if r["body"]["step"] == "sent": went[r["body"]["claim_id"]] = max(went.get(r["body"]["claim_id"], ""), r["body"]["at"][:10])
        claims = [dict(id=r["key"], patient=r["patient"], payer=r["body"]["payer_id"], sent=date.fromisoformat(t) if (t := max(r["body"].get("sent") or "", went.get(r["key"], ""))) else None, cents=r["body"]["expected_cents"] or 0, paid=sorted(paid[r["key"]]), denied=no.get(r["key"]), status="Sent" if r["key"] in went else r["body"]["status"]) for r in store.find(c, "claims")]
        return claims, [(date.fromisoformat(r["body"]["date"]), r["body"]["amount_cents"], r["body"]["payer_id"]) for r in store.find(c, "bank-deposits")], [r["body"] for r in store.find(c, "ledger")], [r["body"] for r in store.find(c, "payroll-weeks")], {r["key"]: plain(r["body"]["name"]) for r in store.find(c, "payers")}
    def going_out(ledger, payroll, today):
        """What a day costs, from the ledger's last three finished months and the last four finished weeks of field pay. The ledger's own field pay line is left out, because the payroll weeks are the same money."""
        months = sorted({r["month"] for r in ledger if r["month"] < f"{today:%Y-%m}"})[-3:]; days = sum((date(int(m[:4]) + int(m[5:]) // 12, int(m[5:]) % 12 + 1, 1) - date.fromisoformat(m + "-01")).days for m in months); lines = defaultdict(dict)
        for r in ledger:
            if r["month"] in months and r["amount_cents"] < 0 and not r["account"].lower().startswith("field pay"): lines[r["account"]][r["month"]] = -r["amount_cents"]
        weeks = sorted({r["week_of"] for r in payroll if date.fromisoformat(r["week_of"]) + timedelta(6) < today})[-USUAL:]; pay = {w: sum(r["pay_cents"] + r["mileage_cents"] for r in payroll if r["week_of"] == w) for w in weeks}
        a_day_ = {a: sum(m.values()) / days for a, m in lines.items()} if days else {}
        if weeks: a_day_["Field pay and mileage"] = sum(pay.values()) / len(weeks) / 7
        return dict(day=a_day_, months=months, lines=lines, weeks=pay, days=days)
    def six(today): W = monday(today); return [(today + timedelta(1), W + timedelta(6))] * (W + timedelta(6) > today) + [(W + timedelta(7 * i), W + timedelta(7 * i + 6)) for i in range(1, 7)][:6 - (W + timedelta(6) > today)]
    def path(F, out, opening):
        """Where cash stands at the end of each week."""
        at, l = opening, []
        for w in F["weeks"]: spent = sum(out["day"].values()) * ((w["end"] - w["start"]).days + 1); at += w["sent"] + w["new"] - spent; l.append(dict(w, out=spent, at=at))
        return l
    def looked_back(claims, deposits, today, pace):
        """The same sum done as if it were four weeks ago, with only what was known then, beside what really reached the bank."""
        end = monday(today) - timedelta(1); asof = end - timedelta(28); weeks = [(asof + timedelta(7 * i + 1), asof + timedelta(7 * i + 7)) for i in range(4)]; F = coming(claims, asof, weeks, pace); newest = max((t for t, _, _ in deposits), default=None)
        return asof, [dict(w, real=sum(x for t, x, _ in deposits if w["start"] <= t <= w["end"]) if newest and newest >= w["end"] - timedelta(4) else None) for w in F["weeks"]], F

    @k.screen("EX06", needs=["scenario", "bank-deposits", "ledger"], only=BOOKS, path="/leadership/forecast")
    def forecast():
        a = request.args; k.fresh()
        with k.seen() as c: now = k.now(c); claims, deposits, ledger, payroll, payers = books(c); saved = mine_too(c, "cash", lambda x: x["at"]); k.note(c, "read", "Cash forecast")
        today = now.date(); pace = a.get("pace") != "no"; opening = number("open", -1e9, 1e9, None) if a.get("open") else None; floor = number("floor", -1e9, 1e9, None) if a.get("floor") else None; who_ = a.get("payer") if a.get("payer") in ("all", *payers) else "all"; late = int(number("late", 0, 60, SLOW)); weeks = six(today); out = going_out(ledger, payroll, today)
        F = coming(claims, today, weeks, pace); start = (opening or 0) * 100; P = path(F, out, start); S = path(coming(claims, today, weeks, pace, (who_, late)), out, start); low, slow_low = min(P, key=lambda w: w["at"]), min(S, key=lambda w: w["at"]); Q = lambda **q: "/leadership/forecast?" + urlencode({y: z for y, z in {"open": a.get("open"), "floor": a.get("floor"), "payer": who_ if who_ != "all" else "", "late": late if late != SLOW else "", "pace": "" if pace else "no", **q}.items() if z not in (None, "")})
        sent, new_, spent = (sum(w[y] for w in P) for y in ("sent", "new", "out")); asof, back_, B = looked_back(claims, deposits, today, pace); newest = max((t for t, _, _ in deposits), default=None); zero = opening is None; stand = lambda v: cash(v, sign=zero)
        top = d.stats(("Cash to start with", "Not on file" if zero else cash(start), "The books hold no bank balance, so this starts at zero" if zero else "You typed this from the bank statement", "warn" if zero else ""), ("Expected in, six weeks", short_cash(sent + new_), f"{short_cash(sent)} from claims already sent" + (f", {short_cash(new_)} from claims still to be sent" if pace else ""), "mint", Q(show="in") + "#behind"), ("Planned out, six weeks", short_cash(spent), "Pay, rent, software and supplies", "violet", Q(show="out") + "#behind"), ("Lowest point" + (", against today" if zero else ""), short_cash(low["at"]) if not zero or low["at"] < 0 else "+" + short_cash(low["at"]), f"The week ending {short_day(low['end'].isoformat())}", "warn" if low["at"] < (floor or 0) * 100 else "cyan"))
        name = lambda w: span_words(w["start"].isoformat(), w["end"].isoformat()); under = floor is not None and low["at"] < floor * 100
        table = d.table(["Week", "Claims sent", "Still to be sent", "Out", "Change from today" if zero else "Cash at the end"], [d.R(name(w), cash(w["sent"]), cash(w["new"]) if pace else "Left out", cash(w["out"]), el("b", stand(w["at"]), cls="warn" if w is low else ""), href=Q(show=f"week{i}") + "#behind", on=a.get("show") == f"week{i}") for i, w in enumerate(P)], stacks=True)
        words_ = payers.get(who_, "every payer"); moved = P[-1]["at"] - S[-1]["at"]
        case = d.flush("If they pay later", d.wrap("pbody", d.stack(d.wrap("columns", choose("Who pays later", "payer", [("all", "Every payer"), *sorted(payers.items(), key=lambda t: t[1])], who_, lambda v: Q(payer=v if v != "all" else "")), choose("How many days later", "late", [(x, many(x, "day")) for x in (3, 5, 7, 10, 14, 21, 30)] + ([(late, many(late, "day"))] if late not in (3, 5, 7, 10, 14, 21, 30) else []), late, lambda v: Q(late=v if int(v) != SLOW else "")), style="grid-template-columns:repeat(auto-fit,minmax(200px,1fr))"), d.rows([("Lowest point then", el("b", stand(slow_low["at"]), cls="warn")), ("How much lower", cash(low["at"] - slow_low["at"])), ("When", f"Week ending {short_day(slow_low['end'].isoformat())}"), ("Pushed past these six weeks", cash(moved))]), d.note("Later isn't lost" if moved > 0 else "It all still comes inside six weeks", (f"{cash(moved)} would come after {short_day(weeks[-1][1].isoformat())}. Nothing is taken off." if moved > 0 else "Only the weeks in between are lower."), "cyan"))), d.tag("One slower case", "warn"))
        checked = [w for w in back_ if w["real"] is not None]; plan, got = sum(w["sent"] + w["new"] for w in checked), sum(w["real"] for w in checked)
        prior = d.flush("Last month's forecast, checked", j(d.table(["Week", "Said", "Came", "Off by"], [d.R(short_day(w["start"].isoformat()), short_cash(w["sent"] + w["new"]), short_cash(w["real"]) if w["real"] is not None else "Not all in yet", el("span", cash(w["real"] - w["sent"] - w["new"], sign=True), cls="mint" if w["real"] >= w["sent"] + w["new"] else "warn") if w["real"] is not None else "", href=Q(show=f"back{i}") + "#behind") for i, w in enumerate(back_)] + ([[el("b", "All"), el("b", short_cash(plan)), el("b", short_cash(got)), el("b", cash(got - plan, sign=True))]] if len(checked) > 1 else []), stacks=True), d.wrap("pbody", d.txt(f"Worked out again as of {short_day(asof.isoformat())}, with only what was known that day." + (f" It came in {abs(100 * (got - plan) / plan):.0f}% {'over' if got > plan else 'under'}." if plan and checked else "")))))
        waiting = lambda s: [x for x in claims if x["status"] == s]; hold, unsent = waiting("On hold"), waiting("Not sent yet"); scope = d.panel("What's in it, and what isn't", d.stack(d.rows([("Claims sent and not paid", el("a", many(sum(len(w["claims"]) for w in P), "claim"), href=Q(show="in") + "#behind", cls="cyan strong")), ("Waited longer than their payer ever has", el("a", f"{many(len(F['old']), 'claim')}, left out", href=Q(show="old") + "#behind", cls="cyan strong") if F["old"] else "None"), ("On hold", f"{many(len(hold), 'claim')}, {short_cash(sum(x['cents'] for x in hold))}, left out"), ("Not sent yet", f"{many(len(unsent), 'claim')}, {short_cash(sum(x['cents'] for x in unsent))}" + (", part of the usual pace" if pace else ", left out")), ("Denied", "Left out until somebody wins it back"), ("Last deposit on file", short_day(newest.isoformat()) if newest else "None"), ("Taxes, loans and owners", d.tag("Not in the books", "mute"))])))
        show = a.get("show") or ""; behind = ""; claim = lambda x: k.url("RV05", claim=x["id"]) if k.may("claim-check") else None
        def claim_rows(l): return [d.R(x["id"], payers.get(x["payer"], x["payer"]), short_day(x["sent"].isoformat()), short_day(t.isoformat()) if t else "Can't say", cash(v), href=claim(x)) for x, t, v in l]
        if show.startswith(("week", "back")) and show[4:].isdigit() and int(show[4:]) < len(P if show[0] == "w" else back_):
            i = int(show[4:]); w = (P if show[0] == "w" else back_)[i]; H = (F if show[0] == "w" else B)["habits"]; l, more, count_ = paged(sorted(w["claims"], key=lambda y: (y[1], y[0]["id"])), lambda **q: Q(show=show, **q) + "#behind"); came = Counter(); [came.update({p: x}) for t, x, p in deposits if w["start"] <= t <= w["end"]]
            behind = d.flush(f"{name(w)}, claim by claim", j(d.wrap("pad", d.stack(d.rows([("From claims already sent" + (" that day" if show[0] == "b" else ""), cash(w["sent"])), *([("From claims still to be sent", cash(w["new"]))] if pace else []), *([("Out", cash(w["out"]))] if show[0] == "w" else [(f"Really came from {payers.get(p, p)}", cash(v)) for p, v in came.most_common()])]), d.txt("Each claim counts for the share this payer has really paid: " + ", ".join(f"{payers.get(p, p)} {100 * H[p][1]:.0f}%" for p in sorted({x["payer"] for x, _, _ in w["claims"]})) + "." if w["claims"] else "No claim sent so far should be paid that week."))), d.table(["Claim", "Payer", "Sent", "Should come", "Counted as"], claim_rows(l), empty="No claim already sent lands in this week.", stacks=True)), d.flex(d.txt(count_), more, d.btn("Close", Q(show=""))), id="behind")
        elif show == "in":
            H = F["habits"]; n = Counter(x["payer"] for w in P for x, _, _ in w["claims"]); v = Counter(); [v.update({x["payer"]: y}) for w in P for x, _, y in w["claims"]]
            behind = d.flush("Where the money in comes from", d.table(["Payer", "Claims out", "Counted as", "Its usual days to pay", "Share it has paid", "New claims a week"], [d.R(payers.get(p, p), n[p], cash(v[p]), f"{median_low(H[p][0])} days" if H[p][0] else "Never paid yet", f"{100 * H[p][1]:.0f}%", cash(F["lately"][p] / 4) if pace else "Left out") for p in sorted(H, key=lambda p: -v[p])], stacks=True), d.btn("Close", Q(show="")), id="behind")
        elif show == "out": behind = d.flush("Where the money out comes from", j(d.table(["Account", *[f"{date.fromisoformat(m + '-01'):%B}" for m in out["months"]], "A week"], [[el("b", n_), *[cash(m.get(y, 0)) for y in out["months"]], cash(out["day"][n_] * 7)] for n_, m in out["lines"].items()], stacks=True), d.table(["Field pay and mileage, week of", "Paid"], [[short_day(w), cash(v)] for w, v in out["weeks"].items()] + [[el("b", "An average week"), el("b", cash(out["day"].get("Field pay and mileage", 0) * 7))]], stacks=True), d.wrap("pbody", d.txt("The ledger has months and no days, so each amount is spread evenly over the days. A real rent payment lands on one day."))), d.btn("Close", Q(show="")), id="behind")
        elif show == "old": l, more, count_ = paged(sorted(((x, None, x["cents"]) for x in F["old"]), key=lambda y: y[0]["sent"]), lambda **q: Q(show=show, **q) + "#behind"); behind = d.flush("Waited longer than their payer ever has", d.table(["Claim", "Payer", "Sent", "Should come", "Billed"], claim_rows(l), empty="No claim has waited that long.", stacks=True), d.flex(d.txt(count_), more, d.btn("Close", Q(show=""))), id="behind")
        real_by = lambda y: [sum(x for t, x, _ in deposits if s <= t.isoformat() <= e) for s, e in y["weeks"]]; over_ = lambda y: [i for i, (s, e) in enumerate(y["weeks"]) if e < today.isoformat()]
        def happened(y): o = over_(y); r = real_by(y); return d.sub(f"{cash(sum(r[i] for i in o))} came in {many(len(o), 'week')}", f"It said {cash(sum(y['in_cents'][i] for i in o))}") if o else "No week is over yet"
        kept = d.flush("Saved forecasts", d.table(["Name", "Lowest point", "In the slower case", "What really came"], [d.R(d.sub(y["name"], f"Saved {clock(y['at'])}, {y['by_role']}"), cash(y["low_cents"], sign=y["opening_cents"] is None), cash(y["slow_low_cents"], sign=y["opening_cents"] is None), happened(y)) for y in saved[:12]], stacks=True), d.txt(many(len(saved), "forecast"))) if saved else ""
        change = d.dialog("change", "What you'd change", el("form", *[el("input", type="hidden", name=n, value=v) for n, v in (("payer", who_ if who_ != "all" else ""), ("late", late if late != SLOW else "")) if v], d.say("open", "Cash in the bank today, from the statement", "number", shown(opening) if opening is not None else "", step="0.01", inputmode="decimal", hint="The books don't hold this. Leave it empty to see only the change."), d.say("floor", "The least you want to keep in the bank", "number", shown(floor) if floor is not None else "", step="1", inputmode="numeric"), d.say("pace", "Claims still to be sent", options=[("yes", "Count them at the pace of the last four weeks"), ("no", "Leave them out")], value="yes" if pace else "no"), el("button", "Work it out", cls="btn primary"), action="/leadership/forecast", cls="asks plan-form"))
        told_ = ["Each claim lands on its payer's own middle number of days from sent to paid, among the times that payer took longer than this claim has waited.", "Each claim counts for the share that payer has really paid of what was billed, denials included.", "Claims still to be sent come at the pace of the last four weeks, for each payer.", "No payer here has paid on a weekend, so a weekend day moves to Monday.", "Money out is the ledger's last three finished months, spread by day, with field pay from the last four payroll weeks.", "The books hold no bank balance, taxes, loans or owner's draws, so none of those are in it."]
        assumed = d.dialog("assumed", "What this takes for granted", d.stack(*[d.row(t, "") for t in told_]))
        save = d.dialog("save", "Save this forecast", d.form("/leadership/forecast/save", d.say("name", "What to call it", value=f"Six weeks from {short_day(today.isoformat())}", need=True, maxlength=90), d.note("It's kept as it is today", "As each week ends, this page shows what really came beside it.", "cyan"), save="Save it", **{n: v for n, v in {"open": a.get("open"), "floor": a.get("floor"), "payer": who_, "late": late, "pace": "yes" if pace else "no"}.items() if v not in (None, "")}))
        note_ = d.note("There's no bank balance in the books", "FAITH won't make one up. Every amount here is the change from today. Type the balance from your bank statement and it shows real balances.", "warn") if zero else ""
        chart = d.flush("Where cash stands at the end of each week", j(d.wrap("pbody", d.stack(columns([w["at"] for w in P], floor * 100 if floor is not None else None, [short_day(w["end"].isoformat()) for w in P]), d.row("The least you want to keep", el("b", cash(floor * 100), cls="red" if under else "") if floor is not None else "Not set"), d.note("It drops under what you want to keep", f"The week ending {short_day(low['end'].isoformat())} ends {cash(floor * 100 - low['at'])} short of it.", "warn") if under else "")), table), d.tag("Change from today" if zero else "Bank balance", "warn" if zero else "cyan"))
        return k.desk("EX06", j(top, note_, d.cols(1.4, 1, d.stack(chart, case), d.stack(prior, scope)), behind, kept, d.txt(f"Worked out {clock(now)} from {len(claims):,} claims, {len(deposits)} deposits, {many(len(out['months']), 'ledger month')} and {many(len(out['weeks']), 'payroll week')}.")), actions=[d.btn("Change what it assumes", open="change"), d.btn("What it takes for granted", open="assumed"), d.btn("Save this forecast", open="save", tone="primary")], dialogs=[change, assumed, save])

    @k.change("/leadership/forecast/save", writes="scenario", only=BOOKS)
    def save_cash():
        f = request.form; name = said("name", 90); opening, floor, late = saved_number("open"), saved_number("floor"), saved_number("late"); pace = f.get("pace") != "no"
        if not name or late is None or not 0 <= late <= 60: return k.back("Give it a name.", again=True)
        with k.seen() as c:
            now = k.now(c); today = now.date(); claims, deposits, ledger, payroll, payers = books(c); who_ = f.get("payer") if f.get("payer") in payers else "all"; weeks = six(today); out = going_out(ledger, payroll, today); start = round((opening or 0) * 100)
            P = path(coming(claims, today, weeks, pace), out, start); S = path(coming(claims, today, weeks, pace, (who_, int(late))), out, start)
            store.put(c, "scenario", store.new_key("scenario"), dict(kind="cash", name=name, weeks=[(w["start"].isoformat(), w["end"].isoformat()) for w in P], in_cents=[round(w["sent"] + w["new"]) for w in P], out_cents=[round(w["out"]) for w in P], ends_cents=[round(w["at"]) for w in P], low_cents=round(min(w["at"] for w in P)), slow_low_cents=round(min(w["at"] for w in S)), opening_cents=None if opening is None else start, floor_cents=None if floor is None else round(floor * 100), payer=who_, late=int(late), pace=pace, at=now.isoformat(timespec="minutes"), by=g.me["person_id"], by_role=g.me["role"]), None, None, why="Saved a cash forecast"); k.note(c, "changed", "Saved a cash forecast")
        return k.back("Saved. As each week ends, you'll see what really came beside it.", to="/leadership/forecast?" + urlencode({y: z for y, z in {"open": shown(opening), "floor": shown(floor), "payer": who_ if who_ != "all" else "", "late": int(late) if late != SLOW else "", "pace": "" if pace else "no"}.items() if z != ""}))

    # ---- IN05, whether something that looks like it helped really did

    def finished_patients(c):
        """Every finished episode this person may see, with what was true of it."""
        paper = {r["key"]: r["body"]["record"] == "whole" for r in store.worked(c, "paper-group")}
        return [dict(r["body"]["facts"], key=r["key"], patient=r["patient"], branch=r["branch"], reason=r["body"]["reason"], ended=r["body"]["ended"], record=paper.get(r["key"]), **{b: r["branch"] == b for b in BRANCHES}) for r in store.worked(c, "loop-line")]
    def looks(rows):
        """Every pairing of a thing and a result, each compared like with like, and which still stand once how many were looked at is allowed for."""
        cut = thirds([x["start"] for x in rows if x["start"] is not None]); out = {}
        for fact in FACTS:
            if fact in BRANCHES and len(mine()) == 1: continue
            for result in RESULTS: out[f"{fact}:{result}"] = weigh(rows, fact, result, cut)
        chances = {key: x["chance"] for key, x in out.items() if x["chance"] is not None and len(x["with_"]) >= FAIR and len(x["without"]) >= FAIR}; holds = real(chances)
        for key, x in out.items(): x["looked"] = key in chances; x["holds"] = key in holds
        return out, cut, len(chances)
    def luck_words(p): return "Can't be worked out" if p is None else "Nearly every time" if p >= .995 else f"{100 * p:.0f} times in 100" if p >= .01 else "Less than once in 100"
    def leans(x): return 0 if not x["groups"] or abs(x["x"] - x["expected"]) < .5 else 1 if x["x"] > x["expected"] else -1
    def later(rows, y, today):
        """What a planned check has found so far, counting only patients who finished after it was planned."""
        since = [r for r in rows if r["ended"] > y["counts_after"]]; fact, result = y["look"].split(":"); x = weigh(since, fact, result, tuple(y["cut"])); n, m = len(x["with_"]), len(x["without"]); done = today >= y["due"]
        if min(n, m) < FAIR: return f"{many(len(since), 'patient')} finished since", f"Only {min(n, m)} on one side can be compared, and it takes {FAIR}." + (" The day has come, so give it longer or stop it." if done else ""), "warn" if done else "cyan"
        held = x["chance"] < .05 and leans(x) == y["leaned"]; return ("It held up" if held else "It didn't hold up") if done else f"{many(len(since), 'patient')} finished since", f"{x['x']} of {n}, against {x['y']} of {m}. A gap this big comes up by luck {luck_words(x['chance'])[:1].lower() + luck_words(x['chance'])[1:]}." + ("" if done else " It's too soon to call."), ("mint" if held else "warn") if done else "cyan"

    @k.screen("IN05", needs=["loop-line", "paper-group", "improvement"], path="/intelligence/discoveries")
    def discoveries():
        k.fresh(whole=True); a = request.args
        with k.seen() as c: now = k.now(c); rows = finished_patients(c); L, cut, n_looks = looks(rows); plans = sorted(({**r["body"], "key": r["key"], "place": r["branch"]} for r in store.find(c, "improvement") if r["body"].get("kind") == "follow-up"), key=lambda y: y["made_at"], reverse=True); team = leads(c, "" if len(mine()) > 1 else mine()[0]); m = store.worked(c, "measure"); k.note(c, "read", "What seemed to make a difference", patients=len(rows))
        order = sorted(L, key=lambda key: (key.split(":")[0] in BRANCHES, not L[key]["looked"], 0 if key.split(":")[0] in BRANCHES or L[key]["chance"] is None else L[key]["chance"], list(L).index(key)))          # what somebody could change comes first. Branches keep one order, so the list never ranks them
        key = a.get("look") if a.get("look") in L else order[0]; x = L[key]; fact, result = key.split(":"); ask, yes, no, else_ = FACTS[fact]; res, res_low, res_all = RESULTS[result]; n, m_ = len(x["with_"]), len(x["without"]); Q = lambda look: "/intelligence/discoveries?" + urlencode({"look": look}); P = lambda side: "/intelligence/discoveries/patients?" + urlencode({"look": key, "side": side}); held = [q for q in L if L[q]["holds"]]
        verdict = ("Holds up so far", "mint") if x["holds"] else ("Luck could explain it", "warn") if x["looked"] else ("Can't tell", "mute")
        def side(name, hit, of, where_, tone): return el("a", d.wrap("label", name), el("b", f"{hit} of {of}", cls="big " + tone), el("span", (f"{pct(hit, of)} " if of >= FAIR else "") + res_low, cls="muted"), d.progress(100 * hit / of if of else 0, tone), href=P(where_), cls="well finding", data_count=of, data_hits=hit)
        top = d.panel(ask, d.stack(d.wrap("libtwo", side(yes, x["x"], n, "with", "cyan"), side(no, x["y"], m_, "without", "violet")), d.txt(f"{res}: {res_all[:1].lower() + res_all[1:]}. If this made no difference, about {x['expected']:.0f} of the {n} would have." if x["groups"] else "No patient who had it can be set beside one who didn't with the same reason and a similar start.")), d.tag("They go together. That's not proof", "violet"))
        def lean_words(some): s = leans(some); return "no lean" if not s else "for it" if s > 0 else "against it"
        by_branch = [(b, weigh([r for r in rows if r["branch"] == b], fact, result, cut)) for b in mine()] if fact not in BRANCHES else []; same_way = sum(leans(y) == leans(x) and leans(x) != 0 for _, y in by_branch); days = sorted(r["ended"] for r in rows); mid = days[len(days) // 2] if days else ""; halves = [weigh([r for r in rows if (r["ended"] < mid) == first], fact, result, cut) for first in (True, False)]
        checks = [["Were like patients compared?", f"{many(n + m_, 'patient')} in {many(x['groups'], 'group')} with the same reason for care and a similar start. {x['left']} had nobody like them on the other side, so they're left out." if x["groups"] else "Everyone here for one reason was on the same side, so there's nobody to compare.", d.tag("Yes", "mint") if x["groups"] else d.tag("No", "red")],
            ["Could luck do this?", f"A gap this big either way comes up {luck_words(x['chance'])[:1].lower() + luck_words(x['chance'])[1:]} by luck alone." if x["groups"] else "It can't be worked out.", d.tag("Luck could do it", "warn") if x["chance"] is not None and x["chance"] >= .05 else d.tag("Unlikely", "mint") if x["chance"] is not None else d.tag("Can't tell", "mute")],
            ["How many things were looked at?", f"{n_looks}. Look at enough things and one will seem to matter by accident, so each has to pass a harder test. {len(held) or 'None'} of them {'passes' if len(held) < 2 else 'pass'}.", d.tag("Holds", "mint") if x["holds"] else d.tag("Doesn't hold", "warn") if x["looked"] else d.tag("Under 20 on a side", "mute")],
            *([["Is it the same in each branch?", ", ".join(f"{b} {lean_words(y)}" for b, y in by_branch) + ".", d.tag(f"{same_way} of {len(by_branch)}", "mint" if same_way == len(by_branch) else "warn")]] if len(by_branch) > 1 else []),
            ["Is it the same early and late?", f"Patients who finished before {short_day(mid)}: {lean_words(halves[0])}. After: {lean_words(halves[1])}.", d.tag("Yes", "mint") if leans(halves[0]) == leans(halves[1]) == leans(x) != 0 else d.tag("No", "warn")],
            ["Which came first?", "It's only known once care is over, so how the patient did could have caused it." if fact in ONLY_AT_END else KNOWN.get(fact, "It was known by the first visit, before the result."), d.tag("Can't tell", "warn") if fact in ONLY_AT_END else d.tag("This did", "mint")], ["What else could explain it?", else_, d.tag("Not ruled out", "warn")]]
        table = d.flush("Does it hold up?", d.table(["Question", "In the record", "Answer"], [[el("b", q), t, v] for q, t, v in checks], stacks=True), d.tag(*verdict))
        plan = next((y for y in plans if y["look"] == key and y["state"] == "planned"), None); can = k.may_write("improvement"); got = later(rows, plan, now.date().isoformat()) if plan else None; mine_plan = plan and (plan["place"] in mine() or plan["place"] is None and len(mine()) > 1)
        follow = d.panel("Follow-up check", d.stack(d.sub(plan["what"], f"Planned {short_day(plan['made_at'])}. Only patients who finish after that count."), d.rows([("Who has it", el("b", plan["owner_name"])), ("Look again on", short_day(plan["due"])), ("Compares", ask), ("Looks for", res)]), d.note(got[0], got[1], got[2]), d.do("Stop this check", f"/intelligence/discoveries/{plan['key']}/stop", ask="It stays on the list of what was tried. Stop it?", off=None if can and mine_plan else "Your job can read this and not change it")), d.tag("Planned", "cyan")) if plan else d.panel("Follow-up check", d.stack(d.sub("Nobody has planned one", "The honest test is new patients. Somebody takes it on, picks a day, and only people who finish after today count."), d.btn("Plan a check", open="plan", tone="primary", off=None if can and x["groups"] else "There's nobody to compare" if can else "Your job can read this and not plan one")))
        decide = d.panel("What to do with it", d.rows([("Change how patients are cared for", d.tag("Not from this", "red" if not x["holds"] else "warn")), ("Ask other branches to copy it", d.tag("No", "red")), ("Worth checking on new patients", d.tag("Yes" if x["looked"] else "Not yet", "mint" if x["looked"] else "mute"))]))
        apart = [r["body"] for r in m if r["body"]["stands_out"] and r["body"]["branch"] in mine()]; branches = d.panel("Between branches, last 90 days", d.stack(*[el("a", d.row(d.sub(LIVE[y["measure"]]["name"], y["branch"]), el("b", f"{y['hits']} of {y['of']}")), href=goes(y["measure"], y["branch"]), cls="tline") for y in apart], d.txt("These stand out more than luck would give. They're counts of the work, so they don't say what helped a patient.") if apart else d.txt("No branch stands out from the others more than luck would give."))) if len(mine()) > 1 else ""
        says = d.note(f"Nothing here has held up" if not held else f"{many(len(held), 'thing')} held up", (f"FAITH looked at {n_looks} pairings across {len(rows)} finished patients. None is bigger than luck would give once all {n_looks} are allowed for. That's a real answer: don't change care because of any of them." if not held else "Each is still only something that goes together. Check it on new patients before anyone changes care."), "warn" if not held else "mint") if rows else ""
        every = d.flush("Everything that was looked at", d.table(["What was true", "Result", "With it", "Without it", "By luck alone", "Holds up?"], [d.R(el("b", FACTS[q.split(":")[0]][0]), RESULTS[q.split(":")[1]][0], f"{y['x']} of {len(y['with_'])}" if y["groups"] else "Nobody to compare", f"{y['y']} of {len(y['without'])}" if y["groups"] else "", luck_words(y["chance"]), d.tag("Yes", "mint") if y["holds"] else d.tag("No", "mute") if y["looked"] else d.tag("Too few", "mute"), href=Q(q), on=q == key, data_look=q) for q in order for y in [L[q]]], stacks=True), d.txt("Only patients with somebody like them on the other side"), id="every")
        log = d.flush("Checks people planned", d.table(["What it checks", "Who has it", "Look again on", "So far"], [d.R(d.sub(y["what"], f"{FACTS[y['look'].split(':')[0]][0]}, planned {short_day(y['made_at'])}"), y["owner_name"], short_day(y["due"]), d.tag("Stopped", "mute") if y["state"] == "stopped" else later(rows, y, now.date().isoformat())[0], href=Q(y["look"])) for y in plans], stacks=True), d.txt(many(len(plans), "check"))) if plans else ""
        box = d.dialog("plan", "Plan a check on new patients", d.form("/intelligence/discoveries/plan", d.say("what", "What you want to find out", rows=2, need=True, maxlength=240, value=f"{ask}. Does that go with {DOING[result]} in new patients too?"), d.say("owner", "Who has it", options=[("", "Pick one"), *[(i, t) for i, t, _, _ in team]], need=True), d.say("due", "Look again on", "date", (now.date() + timedelta(90)).isoformat(), need=True, min=(now.date() + timedelta(14)).isoformat(), max=(now.date() + timedelta(365)).isoformat(), hint="It takes about three months for enough new patients to finish."), d.note("Nobody's care changes", "It only counts who finishes from here on.", "cyan"), save="Plan it", look=key)) if can and x["groups"] and not plan else None
        unsaid = d.txt("Leaving out what the record can't show: how much time staff spent, and who helps at home. A change that saves time in one place can cost it in another, and FAITH can't see that yet.")
        if not rows: return k.desk("IN05", d.panel("No finished patients yet", d.sub("There's nothing to look at", "This fills in as episodes end.")), title="Did it make a difference?")
        return k.desk("IN05", j(says, d.cols(1.8, 1, d.stack(top, table), d.stack(follow, decide, branches)), every, log, unsaid), title="Did it make a difference?", dialogs=[box] if box else [], actions=[d.btn("Look at something else", "#every"), d.btn("What episodes taught", k.url("LOP")) if k.url("LOP") else "", d.btn("Plan a check", open="plan", tone="primary", off=None if box else "One is already planned" if plan else "There's nobody to compare" if can else "Your job can read this and not plan one")])

    @new(k, app, "INP", "/intelligence/discoveries/patients", ["loop-line", "patients"], "The patients who were compared", "Everyone on one side of a comparison, and each one opens.", "The count and the list come from the same rows, so they always match. Each opening is written down.", area="Intelligence", role="Leaders")
    def compared_patients():
        k.fresh(whole=True); a = request.args; side = a.get("side") if a.get("side") in ("with", "without") else "with"
        with k.seen() as c:
            rows = finished_patients(c); L, _, _ = looks(rows); key = a.get("look") if a.get("look") in L else next(iter(L)); x = L[key]; fact, result = key.split(":"); Q = lambda **q: "/intelligence/discoveries/patients?" + urlencode({y: z for y, z in {"look": key, "side": side, **q}.items() if z}); l = sorted(x["with_" if side == "with" else "without"], key=lambda y: (y[result], y["ended"], y["key"])); part, more, count_ = paged(l, Q); names = who(c, {y["patient"] for y in part}); k.note(c, "read", "The patients who were compared", about=key, side=side, count=len(l))
        hit = sum(y[result] for y in l); ask, yes, no, _ = FACTS[fact]; res, low, _ = RESULTS[result]
        top = d.wrap("flex", el("b", f"{hit} of {len(l)}", cls="big cyan", data_total=len(l), data_hits=hit), d.sub(f"{low[:1].upper() + low[1:]}", f"{ask}: {(yes if side == 'with' else no).lower() if fact not in BRANCHES else yes if side == 'with' else no}. Only patients with somebody like them on the other side."), style="gap:18px;align-items:center")
        table = d.flush(yes if side == "with" else no, d.table(["Patient", "Reason for care", "Finished", res + "?"], [d.R(names.get(y["patient"], y["patient"]), y["reason"][:1].upper() + y["reason"][1:], short_day(y["ended"]), d.tag("Yes", "mint") if y[result] else d.tag("No", "warn"), href=k.url("CL01", patientId=y["patient"])) for y in part], stacks=True), d.txt(count_))
        return k.desk("INP", d.stack(d.wrap("flex", d.btn(yes, Q(side="with", page=""), "primary" if side == "with" else ""), d.btn(no, Q(side="without", page=""), "primary" if side == "without" else "")), top, table, more), title="The patients who were compared", actions=[d.btn("Back to the comparison", "/intelligence/discoveries?" + urlencode({"look": key}))])

    @k.change("/intelligence/discoveries/plan", writes="improvement")
    def plan_check():
        k.fresh(whole=True); look, what, owner, due = request.form.get("look", ""), said("what", 240), request.form.get("owner", ""), a_day(request.form.get("due"))
        if not k.may("loop-line"): return k.refuse("A check on new patients")
        with k.seen() as c:
            now = k.now(c); L, cut, _ = looks(finished_patients(c)); x = L.get(look); who_ = {i: (n, r) for i, _, n, r in leads(c, "" if len(mine()) > 1 else mine()[0])}
            if not x or not x["groups"]: return k.back("Pick something patients can be compared on.", to="/intelligence/discoveries")
            to = "/intelligence/discoveries?" + urlencode({"look": look})
            if len(what) < 5 or owner not in who_: return k.back("Say what you want to find out and who has it.", again=True)
            if not due or not now.date() + timedelta(14) <= due <= now.date() + timedelta(365): return k.back("Pick a day from two weeks to a year away.", again=True)
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("check " + look,))
            if any(r["body"].get("kind") == "follow-up" and r["body"]["look"] == look and r["body"]["state"] == "planned" for r in store.find(c, "improvement")): return k.back("Somebody already planned this one.", to=to)
            name, role = who_[owner]; store.put(c, "improvement", store.new_key("improvement"), dict(kind="follow-up", title=FACTS[look.split(":")[0]][0], look=look, what=what, owner=owner, owner_name=name, owner_role=role, due=due.isoformat(), counts_after=now.date().isoformat(), cut=list(cut), leaned=leans(x), saw=dict(with_=[x["x"], len(x["with_"])], without=[x["y"], len(x["without"])], chance=round(x["chance"], 4)), state="planned", made_at=now.isoformat(timespec="minutes"), by=g.me["person_id"], by_role=g.me["role"]), None, None if len(mine()) > 1 else mine()[0], why="Planned a check on new patients"); k.note(c, "changed", "Planned a check on new patients", about=look, owner=name)
        return k.back(f"{name} has it. Look again {short_day(due.isoformat())}.", to=to)
    @k.change("/intelligence/discoveries/<key>/stop", writes="improvement")
    def stop_check(key):
        with k.seen() as c:
            r = next((r for r in store.find(c, "improvement") if r["key"] == key and r["body"].get("kind") == "follow-up"), None)
            if not r: return k.refuse("A check that isn't there", None, 404)
            if r["body"]["state"] != "planned": return k.back("It's already stopped.")
            try:
                with c.transaction(): store.put(c, "improvement", key, dict(state="stopped", stopped_at=k.now(c).isoformat(timespec="minutes"), stopped_by=g.me["person_id"]), None, r["branch"], why="Stopped a check on new patients")
            except psycopg.errors.InsufficientPrivilege: return k.refuse("A check for every branch")
            k.note(c, "changed", "Stopped a check on new patients", about=r["body"]["look"])
        return k.back("Stopped. It stays on the list of what was tried.", to="/intelligence/discoveries?" + urlencode({"look": r["body"]["look"]}))
