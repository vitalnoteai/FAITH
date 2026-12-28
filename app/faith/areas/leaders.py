"""The leader's first page (EX01): who's on service, what's covered, where next week is short and what somebody has to decide.

Every number is a count of real rows and opens to them (HH-724). A branch whose schedule hasn't come in is left out of the total, and the page says so, because hours that are missing would look like hours that are covered."""
from collections import Counter
from urllib.parse import urlencode
from flask import g, request
from .. import store
from ..engine.measures import LIVE
from ..rules.dates import day
from ..ui import desk as d
from ..ui.html import el
from ..words import short_day
from .library import pinned
from .measures import add, clock, counts, gauge, goes, hours
from .stuck import BRANCHES

HERE, TODAY, NEXT, LATE = "WM-HERE", "M02.02", "WM-NEXT", "M25.01"
NONE = dict(hits=0, of=0, months=[], at=None, since=None, stands_out=False)
def routes(app, k):
    def mine(): return BRANCHES if g.me["branch"] in (None, "", "All") else (g.me["branch"],)
    def where(): b = request.args.get("branch"); return b if b in mine() else (mine()[0] if len(mine()) == 1 else "")

    @k.screen("EX01", needs=["measure"], path="/leadership/overview")
    def overview():
        k.fresh(whole=True); b = where(); shown = (b,) if b else mine(); week = request.args.get("when") == "week"
        with k.seen() as c:
            pins = [i for i in pinned(c, g.me) if i in LIVE and not (LIVE[i]["money"] and not k.money())]; n = counts(c, [*{HERE, TODAY, NEXT, LATE, *pins}]); ahead = {r["body"]["branch"]: r["body"]["rows"] for r in c.execute("select body from worked_out where source = 'measure-rows' and record_key = any(%s)", ([f"{NEXT}:{x}" for x in shown],))}
            last = {r["body"]["branch"]: r["body"]["last_visit"] for r in store.worked(c, "stuck")}; found = sorted((r["body"] for r in store.worked(c, "pattern") if r["body"]["branch"] in shown), key=lambda x: -x["weight"]); acts = [{"key": r["key"], **r["body"]} for r in store.find(c, "leader-action") if r["body"]["branch"] in shown and not r["body"].get("decided_at")]
            k.note(c, "read", "The leader's overview", branch=b or "All"); now = k.now(c)
        at = lambda i, x: n[i].get(x, NONE); silent = [x for x in shown if at(HERE, x)["of"] and not at(NEXT, x)["of"] and not at(TODAY, x)["of"]]; heard = [x for x in shown if x not in silent]
        if not any(at(HERE, x)["at"] for x in shown):          # nothing was counted, and that must never come out as a nought
            return k.desk("EX01", d.stack(d.note("The counts didn't run", "FAITH couldn't add up the agency this time, so there are no numbers here, and that doesn't mean none. Each patient's own page still works. Whoever looks after FAITH here can see what stopped it.", "warn"), d.txt(clock(now))), title="Executive overview")
        def total(metric, branches):
            return add([at(metric, branch) for branch in branches])
        here, today, late = total(HERE, shown), total(TODAY, heard), total(LATE, shown)
        missing = [x for x in heard if x not in ahead or len(ahead[x]) != at(NEXT, x)["of"] or any(not r[6] for r in ahead[x])]
        need = {x: sum(r[6] for r in ahead[x]) for x in heard if x not in missing}
        gap = {x: sum(r[6] for r in ahead[x] if not r[1]) for x in need}
        open_ = Counter(r[2].split(" visit ")[0] for x in need for r in ahead[x] if not r[1])
        short, all_ = sum(gap.values()), sum(need.values())
        known = bool(heard) and not missing
        whose = f"{b} branch" if b else f"{len(shown)} branches"
        uncovered = today["of"] - today["hits"]
        coverage = f"{today['hits']} / {today['of']}" if today["of"] else "No visits" if heard else "Can't tell"
        stats = d.stats(
            ("Patients on service", f"{here['hits']:,}", whose, "cyan", goes(HERE, b)),
            ("Covered today", coverage, f"{uncovered} uncovered or missed" if today["of"] else "None scheduled today" if heard else "Schedule unavailable",
             "warn" if uncovered or not heard else "mint" if today["of"] else "cyan", goes(TODAY, b, only="wrong" if uncovered else "")),
            ("Staffing gap · next 7 days", hours(short) if known and all_ else "No visits" if known else "Can't tell",
             f"{sum(open_.values())} visits without coverage" if known and all_ else "None scheduled" if known else "Visit hours unavailable",
             "warn" if short or not known else "cyan", goes(NEXT, b, only="wrong" if short else "")),
            ("Overdue needs", f"{late['hits']:,}", "Open items past their due date", "warn" if late["hits"] else "mint", goes(LATE, b)))
        gone = ""
        if silent:
            dates = " ".join(f"{x} last reported a visit on {short_day(last[x])}." for x in silent if last.get(x))
            gone = d.note(f"{' and '.join(silent)} " + ("isn't" if len(silent) == 1 else "aren't") + " in the totals for visit coverage",
                          "These branches have active patients but no scheduled visits today or in the next seven days. Missing hours aren't covered hours. Check the schedule before allocating staff. " + dates, "warn")
        incomplete = d.note("Visit hours unavailable", "The underlying visit records are incomplete for " + ", ".join(missing) + ". Check those schedules before planning coverage.", "warn") if missing else ""
        i = NEXT if week else TODAY
        def Q(**q):
            query = urlencode({x: y for x, y in {"branch": b, "when": "week" if week else "", **q}.items() if y})
            return "/leadership/overview" + ("?" + query if query else "")
        def line(x):
            active = el("a", f"{at(HERE, x)['of']:,}", href=goes(HERE, x))
            if x in silent: return d.R(el("b", x), active, d.tag("Not in", "warn"), "Can't tell", "Can't tell")
            y = at(i, x)
            count = y["of"] - y["hits"]
            if not y["of"]: return d.R(el("b", x), active, "No visits", "—", "—")
            detail = goes(i, x, only="wrong" if count else "")
            cells = [el("b", x), active, d.link(f"{y['hits']} / {y['of']}", goes(i, x)),
                     d.link(str(count), detail, cls="warn" if count else "mint", aria_label=f"{count} uncovered or missed visits in {x}")]
            if week: cells.append(d.link(hours(gap[x]), detail) if x in gap else "Can't tell")
            return d.R(*cells)
        titles = ["Branch", "Active patients", "Visits covered", "Uncovered" if week else "Uncovered or missed"] + (["Hours short"] if week else [])
        switch = d.flex(*[d.btn(t, Q(when=key) + "#coverage", "on" if week == bool(key) else "", aria_current="page" if week == bool(key) else None)
                          for key, t in (("", "Today"), ("week", "Next 7 days"))])
        table = d.panel("Visit coverage by branch", d.stack(switch, d.table(titles, [line(x) for x in shown], stacks=True)), id="coverage")
        done = {(a["branch"], a["measure"]) for a in acts}
        ask = [x for x in found if (x["branch"], x["measure"]) not in done]
        cause, how = k.url("BD05"), k.url("BD06")
        choose = []
        for x in ask:
            target = cause + "?" + urlencode(dict(branch=x["branch"], pick=f"{x['branch']}:{x['measure']}")) + "#delay-action" if cause else goes(x["measure"], x["branch"], only="wrong")
            choose.append(el("a", d.between(d.sub(x["says"], f"{x['seat']} · {x['bad']} of {x['of']} · unassigned"),
                                             d.tag("Review", "warn")), href=target, cls="askline"))
        for a in sorted(acts, key=lambda a: a["again_on"]):
            due = day(a["again_on"]) <= now.date()
            target = how + "?" + urlencode(dict(action=a["key"])) if how else goes(a["measure"], a["branch"])
            choose.append(el("a", d.between(d.sub(a["what"], f"{a['owner_role']} · {a['branch']}"),
                                             d.tag(("Review due " if due else "Review ") + short_day(a["again_on"]), "warn" if due else "cyan")), href=target, cls="askline"))
        decide = d.panel("Problems and follow-up", d.stack(*choose, style="gap:0") if choose else d.none("No new branch problems or open actions to review."),
                         d.txt(f"{len(ask)} unassigned") if ask else "")
        mix = ", ".join(f"{v} {w.lower()}" for w, v in open_.most_common())
        ahead_ = ""
        if known:
            ahead_ = d.panel("Visit hours · next 7 days", d.stack(
                d.txt("Estimated hours covered out of all scheduled hours"),
                d.link(f"{hours(all_ - short)} of {hours(all_)}", goes(NEXT, b), cls="big " + ("warn" if short else "mint")) if all_ else "No visits scheduled",
                d.progress(100 * (all_ - short) / all_, "warn" if short else "mint") if all_ else "",
                d.btn(f"Review {sum(open_.values())} uncovered visits", goes(NEXT, b, only="wrong"), "primary") if short else "",
                d.sub("Uncovered visits by service", mix) if mix else "",
                d.txt("Bars below show each branch’s share of hours without coverage."),
                *[d.wrap("short", el("span", x), d.progress(100 * gap[x] / need[x], "warn") if need[x] else d.txt("No visits"),
                         d.link(f"{hours(gap[x])} short" if gap[x] else "Covered", goes(NEXT, x, only="wrong" if gap[x] else ""),
                                cls="warn" if gap[x] else "mint") if need[x] else "—") for x in heard],
                d.txt("Estimates use the typical duration for each visit type, or 45 minutes if there are fewer than five past visits. Unscheduled orders are excluded.")))
        own = d.panel("Your measures", d.wrap("gauges", *[gauge(x, total(x, shown), b, 72) for x in pins]),
                      d.btn("Choose measures", k.url("ME03")) if k.url("ME03") else "")
        pick = el("select", *[el("option", x or "All branches", value=Q(branch=x), selected=b == x) for x in ("", *mine())],
                  cls="btn", aria_label="Branch", data_go=True) if len(mine()) > 1 else ""
        go = next((k.url(x) for x in ("EX03", "EX07") if k.url(x)), None)
        layout = d.cols(1.65, 1, d.stack(table, decide), ahead_) if ahead_ else d.stack(table, decide)
        return k.desk("EX01", d.stack(gone, incomplete, stats, layout, own, d.txt(f"Last counted {clock(here['at'] or now)}.")),
                      actions=[pick, d.btn("Compare scenarios", go, "primary") if go else ""])
