"""One number, what it counts and the patients who make it up (ME02, HH-724). gauge() draws a number on any leader's page, and it always opens to its own rows."""
from collections import defaultdict
from datetime import timedelta
from urllib.parse import urlencode
from flask import g, request
from .. import store
from ..engine.lines import many
from ..engine.measures import LIVE, WHOLE
from ..rules.dates import day, moment
from ..ui import desk as d
from ..ui.html import el
from ..words import clock_time, short_day
from .growth import new
from .stuck import BRANCHES, FEW, who

def clock(at):
    t = moment(at)
    return f"{short_day(t)} · {clock_time(t)}"

def hours(m):
    h, minutes = divmod(int(m), 60)
    return f"{h:,} h {minutes} min" if h and minutes else f"{h:,} h" if h or not minutes else f"{minutes} min"

def records(c, metric, branches):
    """Only fetch rows in the requested measure and the operator's permitted branches."""
    keys = [f"{metric}:{b}" for b in branches]
    return [(r["branch"], *y) for r in c.execute("select branch, body from worked_out where source = 'measure-rows' and record_key = any(%s) order by record_key", (keys,)) for y in r["body"]["rows"]]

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
def monthly(m, x):
    """One row per calendar month, including empty months and clipped endpoints."""
    if m["today"] or m["id"] in WHOLE or not x.get("since") or not x.get("at"): return []
    totals = {key: (hits, of) for key, hits, of in x["months"]}
    if sum(of for _, of in totals.values()) != x["of"]: return []
    start, end = day(x["since"]), day(x["at"])
    cursor, result = start.replace(day=1), []
    while cursor <= end:
        following = (cursor + timedelta(days=31)).replace(day=1)
        key = cursor.isoformat()[:7]
        hits, of = totals.get(key, (0, 0))
        result.append(dict(key=key, begin=max(start, cursor), end=min(end, following - timedelta(days=1)),
                           full=cursor >= start and following <= end, hits=hits, of=of))
        cursor = following
    return result

def change(m, x):
    """Compare the last two completed months. Never hop over an empty or small month."""
    if m["way"] != "gauge" or d.cant_say(): return ""
    finished = [p for p in monthly(m, x) if p["full"]]
    if len(finished) < 2: return ""
    previous, current = finished[-2:]
    if min(previous["of"], current["of"]) < FEW: return ""
    diff = 100 * (current["hits"] * previous["of"] - previous["hits"] * current["of"]) / (previous["of"] * current["of"])
    points = "less than 0.1" if abs(diff) < .05 else f"{abs(diff):.1f}".removesuffix(".0")
    delta = (("up " if diff > 0 else "down ") + points + (" percentage point" if points == "1" else " percentage points")) if diff else "unchanged"
    return f"{previous['begin']:%b} to {current['begin']:%b} · {delta}"

def direction(m):
    if m.get("id") == "M07.04": return "Review reasons for declining referrals"
    return "Higher is better" if m["better"] == "higher" else "Lower is better"

def monthly_rate(hits, total):
    if not total: return "No records"
    if total < FEW: return "Too few"
    # Keep tenths visible when comparing small percentage-point changes.
    p = 100 * hits / total
    if 0 < p < 0.05: return "Under 0.1%"
    if 99.95 <= p < 100: return "Over 99.9%"
    return f"{p:.1f}%"


def history(m, x, branch):
    if m["today"]: return ""
    if m["id"] in WHOLE:
        return d.note("Why there’s no monthly rate", "Each patient counts once across the full period. Grouping patients by admission date would leave out everyone who had no hospital stay.")
    periods = monthly(m, x)
    if not periods or d.cant_say(): return ""
    rate = m["way"] == "gauge"
    def one(p):
        days = f"{p['begin']:%b} {p['begin'].day}–{p['end'].day}, {p['end']:%Y}" if not p["full"] else f"{p['begin']:%B %Y}"
        title = d.sub(days, "Partial month" if not p["full"] else "Full month")
        hits, of = p["hits"], p["of"]
        total = f"{hits:,} of {of:,}" if rate and of else f"{hits:,}" if not rate else "No eligible records"
        cells = [title, total]
        if rate: cells.append(monthly_rate(hits, of))
        cells.append(d.link("View records", goes(m["id"], branch, month=p["key"])) if of else "")
        return cells
    summary = change(m, x)
    note = f"Changes compare the last two full months. Each needs at least {FEW} records." if rate else "Compare full months only. Partial months cover fewer days."
    return d.panel("Monthly results", d.stack(el("b", summary) if summary else "", d.txt(note),
                   d.table(["Period", "Count"] + (["Rate"] if rate else []) + [""], [one(p) for p in reversed(periods)], stacks=True)))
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
    if not x.get("since"): return f"Through {clock(at)}"
    start = short_day(x["since"]) + (f", {x['since'][:4]}" if x["since"][:4] != at[:4] else "")
    return f"{start} – {short_day(at[:10])}, {moment(at):%Y}"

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
              el("span", period(m, x), el("br"), trend, " · ", direction(m), cls="gauge-date") if (trend := change(m, x)) else el("span", period(m, x), cls="gauge-date"),
              el("span", action, d.icon("chevron", 17), cls="fh-go"), href=link, cls="gauge",
              data_measure=id, data_hits=hits, data_of=total, title=m["counts"])

def routes(app, k):
    def mine(): return BRANCHES if g.me["branch"] in (None, "", "All") else (g.me["branch"],)
    def where(): b = request.args.get("branch"); return b if b in mine() else (mine()[0] if len(mine()) == 1 else "")
    def pick(b, Q): return d.wrap("flex", *[d.btn(x or "All branches", Q(branch=x), "primary" if (b or "") == x else "") for x in ("", *mine())]) if len(mine()) > 1 else ""

    @k.screen("ME02", needs=["measure"], path="/measures/<metric>")
    def definition(metric):
        if metric not in LIVE: return k.refuse("A measure FAITH doesn't count yet", None, 404)
        k.fresh(whole=True); m = LIVE[metric]; b = where()
        with k.seen() as c:
            by = counts(c, [metric])[metric]
            x = add([v for y, v in by.items() if not b or y == b])
            k.note(c, "read", "What a number counts", measure=m["name"], branch=b or "All")
        hits, of = x["hits"], x["of"]
        rate, limited = m["way"] == "gauge", d.cant_say()
        issues = of - hits if m["better"] == "higher" else hits
        scope = (b + " branch" if b else "All branches") + " · " + period(m, x)
        if not x["at"] or limited:
            head = d.note("Result unavailable", "The count is incomplete. Review the available records before drawing conclusions.", "warn")
        elif rate and not of:
            head = d.note("No eligible records", m["among"])
        else:
            number = d.ring(100 * hits / of, d.rate_label(100 * hits / of), "cyan", 104) if rate and of >= FEW else ""
            value_ = f"{hits:,} of {things(m, of)}" if rate else things(m, hits)
            head = d.flex(number, d.stack(el("b", value_, cls="big cyan"), d.txt(m["counts"]),
                          el("b", f"{issues:,} {REVIEW[metric]}") if rate else "",
                          d.txt(direction(m) + (f" · Rates need at least {FEW} records." if of < FEW else "")) if rate else ""))
        now_ = d.panel(scope, d.stack(head, d.sub(m["seat"], m["act"])))
        def branch_row(branch):
            z = by[branch]
            if not z["at"]: return [branch, "Unavailable"]
            cells = [el("b", branch), f"{z['hits']:,}"]
            if rate:
                n = z["of"]
                cells.extend([f"{n:,}", pct(z["hits"], n) if n >= FEW else "Too few" if n else "—"])
            cells.append(d.link("View records", goes(metric, branch)))
            return cells
        labels = ["Branch", "Count"] + (["Eligible", "Rate"] if rate else []) + [""]
        branches = d.flush("Each branch", d.table(labels, [branch_row(y) for y in mine() if y in by], stacks=True),
                           d.txt(f"Rates require {FEW} records") if rate else "") if len(mine()) > 1 and by else ""
        says = d.panel("What it counts", d.stack(d.rows([("Counted", m["counts"]), *([("Eligible", m["among"])] if m["among"] else []),
            *([("Excluded", m["out"])] if m["out"] else []), ("Last counted", clock(x["at"]) if x["at"] else "Unavailable"), ("Responsible team", m["seat"])]),
            d.note("How Medicare differs", m["cms"][1]) if m["cms"] else "", d.btn("View all records", goes(metric, b))))
        projects = ""
        if not limited and of and not m["today"] and metric not in WHOLE and k.may_open("QA06") and k.may_write("improvement"):
            path = "/quality/projects/all?" + urlencode(dict(measure=metric, branch=b))
            projects = d.panel("Track a change", d.stack(d.txt("Save this result as a baseline, choose a change and set a review date."),
                               d.btn("Start an improvement project", path + "#begin")))
        focus = rate and issues and not limited
        action = OPEN[metric] if focus or not rate and not limited else "View records"
        return k.desk("ME02", d.stack(pick(b, lambda branch: f"/measures/{metric}" + (f"?branch={branch}" if branch else "")),
                      d.cols(1.6, 1, d.stack(now_, history(m, x, b), branches), d.stack(says, projects))),
                      title=m["name"], ctx=dict(metric=metric), actions=[d.btn("All measures", "/measures" + (f"?branch={b}" if b else "")), d.btn(action, goes(metric, b, only="wrong" if focus else ""), "primary")])

    @new(k, app, "MEP", "/measures/<metric>/patients", ["measure-rows", "patients"], "Records behind this measure", "Review the records included in this result.", "The number and the list come from the same records. Each opening is logged.", area="Measures", role="Leaders")
    def patients(metric):
        if metric not in LIVE: return k.refuse("A measure FAITH doesn't count yet", None, 404)
        k.fresh(whole=True)
        m, b, a = LIVE[metric], where(), request.args
        rate, ok = m["way"] == "gauge", m["better"] == "higher"
        only = a.get("only") if rate and a.get("only") in ("wrong", "right") else ""
        selected, size = a.get("month", ""), 50
        with k.seen() as c:
            by = counts(c, [metric])[metric]
            x = add([v for y, v in by.items() if not b or y == b])
            rows = records(c, metric, (b,) if b else mine())
            scope = period(m, x)
            if selected:
                target = next((p for p in monthly(m, x) if p["key"] == selected), None)
                if not target: return k.refuse("A month outside this measure", None, 404)
                rows = [y for y in rows if y[6] and y[6][:7] == selected]
                scope = f"{short_day(target['begin'])} – {short_day(target['end'])}, {target['end']:%Y}"
            # A branch must not push a more urgent or earlier visit onto a later page.
            rows.sort(key=lambda y: (y[2] == ok, y[6] or "9", y[0], y[1] or ""))
            hits = sum(y[2] for y in rows)
            wrong = [y for y in rows if y[2] != ok]
            shown = wrong if only == "wrong" else [y for y in rows if y[2] == ok] if only == "right" else rows
            at = max(1, min(a.get("page", 1, type=int), (len(shown) + size - 1) // size or 1))
            part = shown[(at - 1) * size:at * size]
            names = who(c, {y[1] for y in part if y[1]})
            k.note(c, "read", "The patients behind a number", measure=m["name"], branch=b or "All", count=len(shown), month=selected)
        Q = lambda **q: goes(metric, **{"branch": b, "only": only, "month": selected, **q})
        focus = REVIEW.get(metric, "in the count")
        complete = x["at"] and not d.cant_say() and (len(rows), hits) == ((target["of"], target["hits"]) if selected else (x["of"], x["hits"]))
        total = f"{hits:,} of {len(rows):,}" if rate and rows else "No eligible records" if rate else f"{hits:,}"
        top = d.panel((b + " branch" if b else "All branches") + " · " + scope,
            d.stack(d.flex(el("b", total if complete else "Incomplete records", cls="big cyan", data_total=len(rows), data_hits=hits),
                           d.sub(m["counts"], m["among"] if rate else "")), d.sub(m["seat"], m["act"])))
        tabs = d.flex(*[d.btn(t, Q(only=o), "primary" if only == o else "", aria_current="page" if only == o else None) for o, t in (
            ("", f"All {len(rows):,}"), ("wrong", f"{len(wrong):,} {focus}"), ("right", f"Other records {len(rows) - len(wrong):,}"))]) if rate and (rows or only) else ""
        def one(y):
            branch, pid, hit, words, source, key, counted, extra = y
            label = d.sub(names.get(pid, pid), f"{branch} · {pid}") if pid else d.sub(branch, "Therapist availability")
            action = ""
            if metric in ("WM-NEXT", "M02.02") and counted and k.may_open("OP05"):
                action = d.link("Open schedule", "/operations/schedule?" + urlencode(dict(branch=branch, day=counted[:10])))
            elif metric == "CM-YES" and k.may_open("CM01"):
                action = d.link("Review confirmation", "/communications/visits?" + urlencode(dict(pick=key, day="all")))
            elif metric == "M25.01" and pid and k.may_open("CN01"):
                action = d.link("Review needs", k.url("CN01", patientId=pid))
            if metric == "WM-NEXT" and extra: words = d.sub(words, f"Estimated time · {hours(extra)}")
            if rate and hit != ok: words = d.stack(el("b", focus.capitalize(), cls="warn"), words)
            return d.R(label, words, short_day(counted) if counted else "—", action, href=k.url("CL01", patientId=pid) if pid else k.url("OPN") if metric == "WM-OPEN" else None)
        n = len({y[1] for y in shown if y[1]})
        title = things(m, len(shown)) + (" · " + many(n, "patient") if n and m["unit"] != "patient" else "")
        if metric == "WM-NEXT" and shown and complete: title += " · estimated " + hours(sum(y[7] or 0 for y in shown))
        meta = f"{(at - 1) * size + 1:,}–{min(at * size, len(shown)):,} of {len(shown):,}" if shown else ""
        table = d.flush(title, d.table(["Patient" if n else "Branch", "Record", "Date", ""], [one(y) for y in part],
                        empty="No records match this filter." if only else "No records in this period.", stacks=True), d.txt(meta))
        pages = d.flex(d.btn("Previous page", Q(page=at - 1)) if at > 1 else "", d.btn("Next page", Q(page=at + 1)) if at * size < len(shown) else "")
        actions = [d.btn("What it counts" if m["today"] or metric in WHOLE else "Monthly results and definition",
                         f"/measures/{metric}" + (f"?branch={b}" if b else ""))]
        if selected: actions.append(d.btn("View full period", Q(month="")))
        return k.desk("MEP", d.stack(pick(b, lambda branch: Q(branch=branch)), top, tabs, table, pages), title=m["name"], actions=actions)
