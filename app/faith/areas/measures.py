"""One number, what it counts and the patients who make it up (ME02, HH-724). gauge() draws a number on any leader's page, and it always opens to its own rows."""
from collections import Counter, defaultdict
from urllib.parse import urlencode
from flask import g, request
from .. import store
from ..engine.lines import many
from ..engine.measures import BACK, LIVE
from ..rules.dates import moment
from ..ui import desk as d
from ..ui.html import el, j
from ..words import short_day
from .growth import new
from .partners import clock
from .stuck import BRANCHES, FEW, who

def pct(n, of):
    """A share, and never one that rounds a few misses away: 12,073 of 12,096 isn't 100%, and 3 of 900 isn't none."""
    if of < FEW: return f"{n} of {of}"
    if d.cant_say(): return "Can't tell"          # some of what it counts didn't come in
    p = 100 * n / of; return "Over 99%" if 99.5 <= p < 100 else "Under 1%" if 0 < p < .5 else f"{p:.0f}%"
def things(m, n):
    unit = m["unit"] or "record"
    return f"{n:,} {unit}" + ("" if n == 1 else "s")
def add(rows):
    """Branches put together. Counts add up, and shares are worked out again from the counts, never averaged."""
    return dict(hits=sum(r["hits"] for r in rows), of=sum(r["of"] for r in rows), months=[[k, sum(x[1] for r in rows for x in r["months"] if x[0] == k), sum(x[2] for r in rows for x in r["months"] if x[0] == k)] for k in sorted({x[0] for r in rows for x in r["months"]})], at=min((r["at"] for r in rows if r["at"]), default=None), since=min((r["since"] for r in rows if r["since"]), default=None))
def counts(c, ids=None):
    """{measure: {branch: its count}} for the branches this person may see."""
    out = defaultdict(dict); [out[r["body"]["measure"]].__setitem__(r["body"]["branch"], r["body"]) for r in store.worked(c, "measure") if ids is None or r["body"]["measure"] in ids]; return out
def value(m, x): return f"{x['hits']:,}" if m["way"] == "count" else pct(x["hits"], x["of"])
def goes(id, branch="", **q): return f"/measures/{id}/patients?" + urlencode({k: v for k, v in {"branch": branch, **q}.items() if v})
def good(m, x):
    """The color says which way the number leans against its own past, so a branch is never colored for being small."""
    l = [r for r in x["months"] if r[2] >= FEW][-2:]
    if m["way"] == "count" or len(l) < 2: return "cyan"
    was, now = l[0][1] / l[0][2], l[1][1] / l[1][2]; return "cyan" if abs(now - was) < .03 else "mint" if (now > was) == (m["better"] == "higher") else "warn"
# Plain labels for the rows on the other side of a rate. Some are past events,
# not outstanding jobs. For lower-is-better measures it is the hits we examine.
REVIEW = {
    "M07.04": "declined", "OM-01T": "late or overdue", "WM-PKT": "incomplete on arrival",
    "WM-OPEN": "weeks without an opening", "M02.02": "uncovered or missed", "WM-NEXT": "uncovered",
    "CM-YES": "not confirmed", "M02.04": "missed", "M28.NC": "missed for lack of cover",
    "M40.02": "weeks with gaps", "M04.02": "late, missing or unsigned", "M04.04": "late or overdue",
    "WM-NEWS": "reported after the next day", "M03.02": "with a hospital stay",
    "OM-RES": "late or overdue", "OM-TRF": "late or overdue", "M03.10": "without a score increase",
    "OM-DTC": "didn’t go home or returned to hospital within 31 days", "M02.11": "late or overdue",
    "M16.10": "late or overdue", "M17.02": "late or overdue", "WM-AIDE": "late or overdue",
    "WM-THER": "late or overdue", "M01.09": "late or overdue", "M28.04": "late or missing",
    "M05.05": "late or overdue",
}

# Each caption describes the actual list, not a severity score or a recommended treatment.
OPEN = {
    "M07.04": "Review declined referrals", "OM-01T": "Check first visit deadlines",
    "WM-PKT": "Find missing paperwork", "WM-OPEN": "See weeks without openings",
    "M02.02": "Check visit coverage", "WM-NEXT": "Find visits needing staff",
    "CM-YES": "Check unconfirmed visits", "M02.04": "Review missed visits",
    "M28.NC": "Review staffing gaps", "M40.02": "Compare visits with orders",
    "M04.02": "Review note signatures", "M04.04": "Review order signatures",
    "WM-NEWS": "Check reporting delays", "M03.02": "Review hospital stays",
    "OM-RES": "Review return visits", "OM-TRF": "Review transfer records",
    "M03.10": "Compare function scores", "OM-DTC": "Review discharge outcomes",
    "M02.11": "Check renewal dates", "M16.10": "Check submission dates",
    "M17.02": "Review admission notices", "WM-AIDE": "Review aide supervision",
    "WM-THER": "Review reassessments", "M01.09": "Check follow-up calls",
    "M28.04": "Check supply deliveries", "M05.05": "Review complaint dates",
    "WM-HERE": "View active patients", "M04.05": "Review chart conflicts",
    "M33.01": "Compare medicine lists", "M03.06": "View fall reports", "M25.01": "Review overdue needs",
}
COUNT = {"WM-HERE": "active patient", "M04.05": "unresolved conflict", "M33.01": "medicine discrepancy",
         "M03.06": "reported fall", "M25.01": "overdue need"}

def period(m, x):
    at = x.get("at")
    if not at: return "No count available"
    if m["today"]: return f"As of {clock(at)}"
    return f"{short_day(x['since'])} – {short_day(at[:10])} · {moment(at):%Y}" if x.get("since") else f"Through {clock(at)}"

def gauge(id, x, branch="", size=86):
    """Keep the rate, its denominator and the records to review together."""
    m = LIVE[id]
    total, hits = x["of"], x["hits"]
    rate = m["way"] == "gauge"
    limited = d.cant_say()
    issues = total - hits if m["better"] == "higher" else hits
    show = rate and total >= FEW and not limited
    desc = m["name"]
    rate_value = 100 * hits / total if show else None
    shape = d.ring(rate_value, d.rate_label(rate_value), "cyan", size) if show else ""
    link = goes(id, branch)
    if not x.get("at") and not total:
        main, note, action = "Not counted yet", m["counts"], "View records and definition"
    elif limited:
        main, note, action = "Can't tell", "Some charts didn't come in", "Check available records"
    elif not total and rate:
        main, note, action = "No eligible records", m["among"], "View records and definition"
    elif rate:
        main = f"{issues:,} {REVIEW[id]}"
        note = f"{hits:,} of {things(m, total)}"
        action = OPEN[id] if issues else "View all records"
        if issues: link = goes(id, branch, only="wrong")
    else:
        unit = COUNT[id]
        if hits != 1: unit = unit[:-1] + "ies" if unit.endswith("y") else unit + "s"
        main, note, action = f"{hits:,} {unit}", m["counts"], OPEN[id]
    return el("a", el("span", shape, el("span", el("b", desc), el("span", note, cls="gauge-note"), cls="gauge-label"), cls="gauge-head"),
              el("b", main, cls="gauge-result" + (" warn" if limited else "")),
              el("span", period(m, x), cls="gauge-date"),
              el("span", action, d.icon("chevron", 17), cls="fh-go"), href=link, cls="gauge",
              data_measure=id, data_hits=hits, data_of=total, title=m["counts"])

def routes(app, k):
    def mine(): return BRANCHES if g.me["branch"] in (None, "", "All") else (g.me["branch"],)
    def where(): b = request.args.get("branch"); return b if b in mine() else (mine()[0] if len(mine()) == 1 else "")
    def pick(b, Q): return d.wrap("flex", *[d.btn(x or "All branches", Q(branch=x), "primary" if (b or "") == x else "") for x in ("", *mine())]) if len(mine()) > 1 else ""

    @k.screen("ME02", needs=["measure"], path="/measures/<metric>", find=lambda c, ctx: dict(metric="M02.02"))
    def definition(metric):
        if metric not in LIVE: return k.refuse("A measure FAITH doesn't count yet", None, 404)
        k.fresh(whole=True); m = LIVE[metric]; b = where()
        with k.seen() as c: by = counts(c, [metric])[metric]; x = add([v for y, v in by.items() if not b or y == b]); rows = [r for r in store.worked(c, "measure-rows") if r["body"]["measure"] == metric and (not b or r["body"]["branch"] == b)]; l = [y for r in rows for y in r["body"]["rows"]]; k.note(c, "read", "What a number counts", measure=m["name"], branch=b or "All")
        ok = m["better"] == "higher"; gone = [y for y in l if y[1] != ok]; hits, of = x["hits"], x["of"]; months = [r for r in x["months"] if r[2]]; prior = months[-2] if len(months) > 1 else None
        head = d.wrap("flex", d.ring(100 * hits / of, value(m, x), good(m, x), 104) if m["way"] == "gauge" and of >= FEW and not d.cant_say() else el("b", value(m, x), cls="big cyan"), d.wrap("stack", el("h3", f"{hits:,} of {of:,}" if m["way"] == "gauge" and of >= FEW else m["name"], style="margin:0"), d.txt(m["counts"]), el("b", f"{len(gone):,} {REVIEW[metric]}", cls="cyan") if m["way"] == "gauge" and not d.cant_say() else ""), style="gap:20px;align-items:center") if of else d.note("Nothing to count", "Nothing like this came up " + ("today." if m["today"] else f"in the last {BACK} days."))
        now_ = d.panel(("Now" if m["today"] else f"The last {BACK} days") + f" · {b + ' branch' if b else 'all branches'}", d.stack(head, d.rows([*([(f"{moment(r[0] + '-01'):%B}", f"{r[1]:,} of {r[2]:,}" + (f", {pct(r[1], r[2])}" if r[2] >= FEW else "")) for r in months[-4:]] if m["way"] == "gauge" and not m["today"] else [])])), d.tag("Today", "cyan") if m["today"] else "")
        branches = d.flush("Each branch", d.table(["Branch", "In the count", "Out of" if m["way"] == "gauge" else "", ""], [d.R(el("b", y), f"{by[y]['hits']:,}", f"{by[y]['of']:,}" if m["way"] == "gauge" else "", d.tag("Stands out", "warn") if by[y]["stands_out"] else pct(by[y]["hits"], by[y]["of"]) if m["way"] == "gauge" and by[y]["of"] else "", href=goes(metric, y)) for y in mine() if y in by], stacks=True), d.txt(f"Under {FEW} there's a count and no share"))
        parts = Counter((y[2].split(". ")[-1] if ". " in y[2] else y[2].split(":")[0]).rstrip(".")[:70] for y in gone).most_common(6)
        why = d.flush("Records to review" if m["better"] == "higher" else "What's in it", d.table(["", "How many"], [[t, n] for t, n in parts], empty="Nothing went wrong."), d.txt(things(m, len(gone)))) if gone else ""
        says = d.panel("What it counts", d.stack(d.sub(m["family"], "Plain code counts it from the chart" ), d.rows([("Counted", m["counts"]), *([("Out of", m["among"])] if m["among"] else []), *([("Left out", m["out"])] if m["out"] else []), ("Over", "Today" if m["today"] else f"{BACK} days, since {short_day(x['since'])}" if x["since"] else f"{BACK} days"), ("Last counted", clock(x["at"]) if x["at"] else "Not yet"), ("Whose it is", m["seat"])]),
            d.note(m["cms"][0] + " isn't the same number", m["cms"][1], "cyan") if m["cms"] else "", d.btn("See the records", goes(metric, b), style="width:100%;justify-content:center")))
        do = d.note("What to do about it", m["act"] + ".", "mint")
        return k.desk("ME02", j(pick(b, lambda branch: f"/measures/{metric}" + (f"?branch={branch}" if branch else "")), d.cols(2, 1, d.stack(now_, branches, why), d.stack(says, do))), title=m["name"], ctx=dict(metric=metric), actions=[d.btn(f"Open {things(m, len(gone))}" if gone else "Open the records", goes(metric, b, only="wrong" if gone and len(gone) < of else ""), "primary")])

    @new(k, app, "MEP", "/measures/<metric>/patients", ["measure-rows", "patients"], "The patients behind a number", "Everyone who makes up the number you clicked, and each one opens.", "The number and the list come from the same rows, so they always match. Each opening is written down.", area="Measures", role="Leaders")
    def patients(metric):
        if metric not in LIVE: return k.refuse("A measure FAITH doesn't count yet", None, 404)
        k.fresh(whole=True); m = LIVE[metric]; b = where(); a = request.args; ok = m["better"] == "higher"; only = a.get("only") if a.get("only") in ("wrong", "right") else ""; size = 50
        with k.seen() as c:
            rows = [(r["body"]["branch"], *y) for r in store.worked(c, "measure-rows") if r["body"]["measure"] == metric and (not b or r["body"]["branch"] == b) for y in r["body"]["rows"]]
            hits = sum(y[2] for y in rows); wrong = [y for y in rows if y[2] != ok]; l = wrong if only == "wrong" else [y for y in rows if y[2] == ok] if only == "right" else rows; at = max(1, min(int(a["page"]) if a.get("page", "").isdigit() else 1, (len(l) + size - 1) // size or 1)); names = who(c, {y[1] for y in l[(at - 1) * size:at * size]}); k.note(c, "read", "The patients behind a number", measure=m["name"], branch=b or "All", count=len(l))
        Q = lambda **q: goes(metric, **{"branch": b, "only": only, **q}); n = len({y[1] for y in rows if y[1]}); same = len(rows) == len(wrong) or not wrong
        top = d.wrap("flex", el("b", f"{hits:,}" + (f" of {len(rows):,}" if m["way"] == "gauge" else ""), cls="big cyan", data_total=len(rows), data_hits=hits), d.sub(m["counts"], f"{many(n, 'patient')}" + ("" if m["unit"] == "patient" else f", {things(m, len(rows))}") + (". Out of: " + m["among"][:1].lower() + m["among"][1:] if m["among"] else "")), style="gap:18px;align-items:center")
        focus = REVIEW.get(metric, "in the count")
        tabs = "" if same and not only else d.flex(*[d.btn(t, Q(only=o, page=""), "primary" if only == o else "") for o, t in (
            ("", f"All {len(rows):,}"), ("wrong", f"{len(wrong):,} {focus}"), ("right", f"Other records {len(rows) - len(wrong):,}"))])
        def one(y): pid = y[1]; return d.R(d.sub(names.get(pid, pid), y[0]) if pid else d.sub(y[0], "This one isn't about a patient"), y[3], short_day(y[6]) if y[6] else "", d.tag(("Yes" if y[2] else "No") if y[2] == ok else focus.capitalize(), "cyan" if y[2] == ok else "warn") if m["way"] == "gauge" else "", href=k.url("CL01", patientId=pid) if pid else k.url("OPN") if metric == "WM-OPEN" else None)
        list_ = d.flush(m["name"], d.table(["Patient" if n else "Branch", "What the record says", "When", m["name"] if m["way"] == "gauge" else ""], [one(y) for y in l[(at - 1) * size:at * size]], empty="Nobody is in this count.", stacks=True), d.txt(f"{(at - 1) * size + 1:,} to {min(at * size, len(l)):,} of {len(l):,}" if l else ""))
        pages = d.wrap("flex", d.btn("Back", Q(page=at - 1)) if at > 1 else "", d.btn("More", Q(page=at + 1)) if at * size < len(l) else "")
        return k.desk("MEP", d.stack(pick(b, lambda branch: Q(branch=branch, page="")), top, d.sub(m["seat"], m["act"]), tabs, list_, pages), title=m["name"], actions=[d.btn("What it counts", f"/measures/{metric}" + (f"?branch={b}" if b else ""))])
