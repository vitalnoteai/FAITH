"""Edition 1.1 for a clinician's phone or tablet, as step 1 built it. The offline app in step 4 takes its place."""
import os
from flask import g, make_response, render_template
from .. import access, people, words
from ..kernel import SAFE
from ..ui.html import Markup

def routes(app, k):
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    icons = {n[:-4]: open(os.path.join(here, "icons", n), encoding="utf-8").read() for n in os.listdir(os.path.join(here, "icons")) if n.endswith(".svg")}
    app.jinja_env.filters.update(label=lambda x: x.replace("_", " ").replace("-", " ").capitalize(), nice=lambda t: t.strftime("%b %-d, %Y, %-I:%M %p") if t else "", day=lambda t: t.strftime("%Y-%m-%d"), hm=lambda t: t.strftime("%H:%M"))
    app.jinja_env.globals.update(agency=k.s["name"], icon=lambda n, size=22: Markup(icons[n].replace('width="24" height="24"', f'width="{size}" height="{size}" aria-hidden="true"')),
                                 words=words, initials=lambda n: "".join(x[0] for x in n.split()[:2]).upper(), pct=lambda a, b: round(100 * a / b) if b else 0)

    def page(name, code=200, **kw):
        with k.seen() as c: now = k.now(c)
        r = make_response(render_template(name, me=g.me, clock=now, notices=[], sees_log=g.me["role"] in access.SEES_LOG, **kw), code); r.headers.update(SAFE); return r

    def day():
        with k.seen() as c:
            now = k.now(c); names = k.names(c); k.note(c, "read", "Home")
            rows = [dict(r, w=words.visit(r["body"])) for r in people.on_day(c, now.date(), g.me["person_id"])]
        left = [r for r in rows if r["w"][2] == "To do"]
        return page("day.html", tab="home", rows=rows, left=left, done=len(rows) - len(left), names=names)

    def chart(pid, rows, head, names, groups, order, status, view, show, days, plan, goals, ass, unsigned):
        kw = dict(tab="patients", pid=pid, head=head, status=status, tone=people.TONE, names=names, groups=groups, order=order, view=view, may=sorted(access.MAY_CHANGE.get(g.me["role"], ())))
        if view == "timeline": return page("timeline.html", days=days, **kw)
        if view == "records": return page("records.html", show=show, **kw)
        return page("chart.html", plan=plan, goals=goals, ass=ass, unsigned=unsigned, **kw)

    k.touch_page, k.touch_day, k.touch_chart = page, day, chart
