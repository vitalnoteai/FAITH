"""The leader's first page (EX01): who's on service, what's covered, where next week is short and what somebody has to decide.

Every number is a count of real rows and opens to them (HH-724). A branch whose schedule hasn't come in is left out of the total, and the page says so, because hours that are missing would look like hours that are covered."""
from collections import Counter
from flask import g, request
from .. import store
from ..engine.measures import LIVE
from ..rules.dates import day
from ..ui import desk as d
from ..ui.html import el, j
from ..words import DISCIPLINE, short_day
from .library import pinned
from .measures import add, counts, gauge, goes
from .partners import clock
from .stuck import BRANCHES

HERE, TODAY, NEXT, LATE = "WM-HERE", "M02.02", "WM-NEXT", "M25.01"
NONE = dict(hits=0, of=0, months=[], at=None, since=None, stands_out=False)
def hours(m):
    h, minutes = divmod(int(m), 60)
    return f"{h:,} h {minutes} min" if h and minutes else f"{h:,} h" if h or not minutes else f"{minutes} min"

def routes(app, k):
    def mine(): return BRANCHES if g.me["branch"] in (None, "", "All") else (g.me["branch"],)
    def where(): b = request.args.get("branch"); return b if b in mine() else (mine()[0] if len(mine()) == 1 else "")

    @k.screen("EX01", needs=["measure"], path="/leadership/overview")
    def overview():
        k.fresh(whole=True); b = where(); shown = (b,) if b else mine(); week = request.args.get("when") == "week"
        with k.seen() as c:
            pins = [i for i in pinned(c, g.me) if i in LIVE and not (LIVE[i]["money"] and not k.money())]; n = counts(c, [*{HERE, TODAY, NEXT, LATE, *pins}]); ahead = {r["body"]["branch"]: r["body"]["rows"] for r in store.worked(c, "measure-rows") if r["body"]["measure"] == NEXT}
            last = {r["body"]["branch"]: r["body"]["last_visit"] for r in store.worked(c, "stuck")}; found = sorted((r["body"] for r in store.worked(c, "pattern") if r["body"]["branch"] in shown), key=lambda x: -x["weight"]); acts = [{"key": r["key"], **r["body"]} for r in store.find(c, "leader-action") if r["body"]["branch"] in shown and not r["body"].get("decided_at")]
            k.note(c, "read", "The leader's overview", branch=b or "All"); now = k.now(c)
        at = lambda i, x: n[i].get(x, NONE); silent = [x for x in shown if at(HERE, x)["of"] and not at(NEXT, x)["of"] and not at(TODAY, x)["of"]]; heard = [x for x in shown if x not in silent]
        if not any(at(HERE, x)["at"] for x in shown):          # nothing was counted, and that must never come out as a nought
            return k.desk("EX01", d.stack(d.note("The counts didn't run", "FAITH couldn't add up the agency this time, so there are no numbers here, and that doesn't mean none. Each patient's own page still works. Whoever looks after FAITH here can see what stopped it.", "warn"), d.txt(clock(now))), title="Executive overview")
        total = lambda i, l=heard: add([at(i, x) for x in l]) if l else NONE; here, today, late = total(HERE, shown), total(TODAY), total(LATE, shown)
        need = {x: sum(r[6] or 0 for r in ahead.get(x, ())) for x in heard}; gap = {x: sum(r[6] or 0 for r in ahead.get(x, ()) if not r[1]) for x in heard}; open_ = Counter(r[2].split(" visit ")[0] for x in heard for r in ahead.get(x, ()) if not r[1]); short = sum(gap.values()); all_ = sum(need.values())
        whose = f"{b} branch" if b else f"{len(shown)} branches" if len(shown) > 1 else f"{shown[0]} branch"
        stats = d.stats(("On service", f"{here['hits']:,}", whose, "cyan", goes(HERE, b)), ("Covered today", f"{today['hits']} / {today['of']}" if heard else "Can't tell", f"{today['of'] - today['hits']} visits uncovered or missed" if heard else "No schedule is in", "warn" if today["hits"] < today["of"] or not heard else "mint", goes(TODAY, b, only="wrong" if today["of"] > today["hits"] else "")),
            ("Short in the next 7 days", hours(short) if heard else "Can't tell", f"{sum(open_.values())} scheduled visits without cover" if not silent else f"{len(heard)} of {len(shown)} branches in", "violet", goes(NEXT, b, only="wrong")), ("Overdue needs", f"{late['hits']:,}", "Open items past their due date", "warn" if late["hits"] else "mint", goes(LATE, b)))
        gone = d.note(f"{' and '.join(silent)} " + ("isn't" if len(silent) == 1 else "aren't") + " in the totals", f"No visits have come in from {' or '.join(silent)}, today or for the week ahead, and patients are on service there. Missing hours aren't covered hours, so FAITH leaves the branch out. The last day a visit came in was {max((short_day(last[x]) for x in silent if last.get(x)), default='before this record starts')}.", "warn") if silent else ""
        i = NEXT if week else TODAY; Q = lambda **q: "/leadership/overview" + ("?" + "&".join(f"{x}={y}" for x, y in {"branch": b, "when": "week" if week else "", **q}.items() if y)).rstrip("?")
        def line(x):
            if x in silent: return d.R(el("b", x), f"{at(HERE, x)['of']:,}", d.tag("Not in", "warn"), "Can't tell", "Can't tell")
            y = at(i, x); o = y["of"] - y["hits"]; return d.R(el("b", x), el("a", f"{at(HERE, x)['of']:,}", href=goes(HERE, x)), el("a", f"{y['hits']} / {y['of']}", href=goes(i, x)), el("a", d.tag(o, "warn" if o else "mint"), href=goes(i, x, only="wrong"), aria_label=f"{o} uncovered or missed visits in {x}"), el("a", f"−{hours(gap[x])}" if gap[x] else "None", href=goes(NEXT, x, only="wrong")))
        table = d.flush("Who can be seen " + ("in the next 7 days" if week else "today"), d.table(["Branch", "On service", "Covered", "Uncovered" if week else "Uncovered or missed", "Short, next 7 days"], [line(x) for x in shown], stacks=True), clock(now))
        done = {(a["branch"], a["measure"]) for a in acts}; ask = [x for x in found if (x["branch"], x["measure"]) not in done]; cause, how = k.url("BD05"), k.url("BD06")
        choose = [el("a", d.between(d.sub(x["says"], f"{x['seat']} · {x['bad']} of {x['of']} · nobody has it yet"), d.tag("Now", "warn")), href=f"{cause}?branch={x['branch']}", cls="askline") for x in ask] + [el("a", d.between(d.sub(a["what"], f"{a['owner_name']}, {a['owner_role']} · {a['branch']}"), d.tag(short_day(a["again_on"]), "warn" if day(a["again_on"]) <= now.date() else "cyan")), href=f"{how}?action={a['key']}", cls="askline") for a in sorted(acts, key=lambda a: a["again_on"])]
        decide = d.panel("What needs somebody to decide", d.wrap("stack", *choose, style="gap:0") if choose else d.none("Nothing stands out from the other branches more than luck would explain, and nobody has an action open."), d.txt(f"{len(ask)} with nobody on it") if ask else "")
        mix = ", ".join(f"{v} {w.lower()}" for w, v in open_.most_common(4))
        ahead_ = d.panel("Visit hours, next 7 days", d.stack(d.wrap("", d.txt("Estimated hours covered out of all hours scheduled"), el("a", f"{hours(all_ - short)} of {hours(all_)}", cls="big " + ("warn" if short else "mint"), href=goes(NEXT, b)), d.txt(f"{hours(short)} with nobody to make the visits" if short else "Everything on the schedule has somebody" if all_ else "No visits on the schedule")), d.progress(100 * (all_ - short) / all_, "warn" if short else "mint") if all_ else "",
            *[d.wrap("short", el("span", x), d.progress(100 * gap[x] / need[x], "warn") if need[x] else d.txt("No visits"), el("a", f"{hours(gap[x])} short" if gap[x] else "None short", cls="warn" if gap[x] else "mint", href=goes(NEXT, x, only="wrong"))) for x in heard], *[d.wrap("short", el("span", x), d.progress(0), el("span", "Not in", cls="muted")) for x in silent],
            d.note("Look at who can do the visit", f"Open visits by service: {mix}. A nurse can't make a therapist's visit, so hours in one don't fill the other." if open_ else "Each visit still needs somebody with the right license, close enough to get there.", "cyan"), d.txt("Each bar shows the share of scheduled hours without cover in that branch. Hours are how long that kind of visit has usually taken here. Visits the doctor ordered that nobody has put on the schedule aren't in them.")), d.tag("From the schedule", "violet")) if heard else ""
        own = d.panel("Your measures", d.wrap("gauges", *[gauge(x, add([y for z, y in n[x].items() if z in shown]) if n[x] else NONE, b, 72) for x in pins]), d.btn("Change these", k.url("ME03")) if k.url("ME03") else "")
        pick = el("select", *[el("option", x or "All branches", value=Q(branch=x), selected=(b or "") == x) for x in ("", *mine())], cls="btn", aria_label="Branch", data_go=True) if len(mine()) > 1 else ""
        go = next((k.url(x) for x in ("EX03", "EX07") if k.url(x)), None)
        return k.desk("EX01", d.stack(stats, gone, d.cols(1.65, 1, d.stack(table, decide), ahead_), own, d.txt(f"Counted {clock(here['at'] or now)}. Every number opens to the visits or the patients that make it, and each time somebody opens one it's written down.")),
            actions=[pick, d.btn("Today" if week else "Next 7 days", Q(when="" if week else "week")), d.btn("Compare scenarios", go, "primary") if go else ""])
