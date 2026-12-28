"""The desktop edition 1.3. Each function keeps the name and the output of its twin in docs/design/faith/1.3/desktop/engine.js,
so a board's source reads almost line for line here. Give it plain strings and it escapes them."""
import os
from flask import g, has_app_context
from .html import j, el, csrf, hidden, post, Markup, escape

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICONS = {n[:-4]: open(os.path.join(HERE, "icons", n), encoding="utf-8").read() for n in os.listdir(os.path.join(HERE, "icons")) if n.endswith(".svg")}

def icon(name, size=18, cls="ico"):
    s = ICONS.get(name) or ICONS["grid"]
    return Markup(s.replace('width="24" height="24"', f'aria-hidden="true" class="{cls}" width="{size}" height="{size}"', 1))

NOT_ALL = "FAITH couldn't read all of this list, so it can't say nothing is here."
def cant_say():
    """True when something this page counts didn't come in or couldn't be worked out. Then no list is called empty and no share is worked out from the part that came (ST01). kernel.fresh() and lists.days() set it."""
    return bool(has_app_context() and (g.get("short") or g.get("lost")))
def no_rows(text):
    """What an empty list says about itself. While the chart isn't answering, it's only what was so when it last did (HH-663, HH-691)."""
    off = has_app_context() and (g.get("me") or {}).get("chart_off"); return NOT_ALL if cant_say() else f"As of {off:%b %-d, %-I:%M %p}, when the chart last answered: {text}" if off else text
def none(text): return txt(no_rows(text))

def wrap(cls, *kids, style=None, **a): return el("div", *kids, cls=cls or None, style=style, **a)
def grid(n, *kids): return wrap("columns", *kids, style=f"grid-template-columns:repeat({n},minmax(0,1fr))")
def cols(left, right, a, b):
    """Two columns, left:right. A wide left column with a side panel folds the way the design's does."""
    return wrap("columns cardpair" if left > 1.25 else "columns", wrap("flow", a), wrap("flow", b), style=f"grid-template-columns:minmax(0,{left}fr) minmax(0,{right}fr)")
def stack(*kids, **a): return wrap("stack", *kids, **a)
def flow(*kids, **a): return wrap("flow", *kids, **a)
def flex(*kids, **a): return wrap("flex", *kids, **a)
def between(a, b, **kw): return wrap("between", el("div", a), el("div", b), **kw)
def flush(title, body, right="", **a):
    """A panel whose body goes edge to edge, for tables."""
    return wrap("panel", wrap("phead", el("h3", title), wrap("meta", right)) if title else "", body, **a)
def panel(title, body, right="", **a): return flush(title, wrap("pbody", body), right, **a)
def tag(text, tone="mute"): return el("span", text, cls="chip " + tone)
def dot(text, tone="mint"): return el("span", text, cls="dot " + tone)
def sub(title, under=""): return wrap("sub", el("b", title), wrap("muted small", under))
def field(label, value): return wrap("field", label, el("div", value))
def row(left, right): return wrap("row", el("div", left), el("div", right))
def rows(pairs): return j(row(*p) for p in pairs)
def note(title, body="", tone="cyan"): return wrap("note " + tone, el("b", title), el("p", body) if body else "")
def u(text, cls="muted"): return el("span", text, cls=cls)
def txt(text, cls="muted small"): return wrap(cls, text)
def well(*kids): return wrap("", *kids, style="background:var(--well);border:1px solid var(--line);border-radius:9px;padding:16px")
def link(text, href, **a): return el("a", text, href=href, **{"cls": "cyan", **a})

class R:
    """One table row that can be chosen or opened."""
    def __init__(self, *cells, href=None, on=False, **a): self.cells, self.href, self.on, self.a = cells, href, on, a

def table(head, body, empty="Nothing here right now.", stacks=False, **a):
    """Rows are lists of cells, or R(...) when a row opens something. stacks: on a phone each row becomes one entry, and every cell keeps the word it lost from the top."""
    out = []
    for r in body:
        r = r if isinstance(r, R) else R(*r)
        cells = list(r.cells)
        if r.href and cells: cells[0] = el("a", cells[0], href=r.href)
        out.append(el("tr", (el("td", c, data_h=(h or None) if stacks else None) for c, h in zip(cells, head + [""] * len(cells))), **{"cls": "selected" if r.on else None, "data_href": r.href, **r.a}))
    if not out: out = [el("tr", el("td", no_rows(empty), colspan=len(head), cls="muted"))]
    return wrap("grid-scroll", el("table", el("thead", el("tr", (el("th", h) for h in head))), el("tbody", *out), cls="tbl stacks" if stacks else "tbl", **a))

def stats(*items):
    """Each one: (label, value, line under it, tone, link). The last two can be left out."""
    def one(label, value, under="", tone="", href=None):
        inside = j(wrap("label", label, icon("chevron", 18) if href else ""), wrap("val " + tone, value), wrap("small muted", under))
        return el("a", inside, cls="stat", href=href) if href else wrap("stat", inside)
    return wrap("columns statsline", (one(*i) for i in items), style=f"grid-template-columns:repeat({len(items)},minmax(0,1fr))")

def progress(pct, tone="cyan"): return wrap("rail", el("i", cls=tone, style=f"width:{max(0, min(100, pct)):g}%"))

def rate_label(pct):
    """Never round one outstanding item into a claim of completion."""
    return ">99%" if 99.5 <= pct < 100 else "<1%" if 0 < pct < .5 else f"{pct:.0f}%"

def ring(pct, text, tone="cyan", size=100):
    p = max(0, min(100, pct))
    return Markup('<svg role="img" aria-label="{t}" width="{s}" height="{s}" viewBox="0 0 100 100" class="{c}" style="flex:none"><circle cx="50" cy="50" r="44" fill="none" stroke="#254054" stroke-width="7"/>{arc}<text x="50" y="56" fill="currentColor" text-anchor="middle" font-size="{f}" font-weight="bold">{t}</text></svg>').format(
        s=size, c=tone, t=text, f=13 if len(str(text)) > 7 else 15 if len(str(text)) > 5 else 19 if len(str(text)) > 3 else 23,
        arc=Markup('<circle cx="50" cy="50" r="44" fill="none" stroke="currentColor" stroke-width="7" stroke-dasharray="{:.1f} 300" stroke-linecap="round" transform="rotate(-90 50 50)"/>').format(2.7646 * p) if p else "")

def spark(values, tone="cyan", w=180, h=48):
    v = [float(x) for x in values]
    if len(v) < 2: return Markup("")
    lo = min(v); d = (max(v) - lo) or 1
    p = [(3 + i * (w - 6) / (len(v) - 1), h - 4 - (x - lo) / d * (h - 8)) for i, x in enumerate(v)]; s = " ".join(f"{x:.1f},{y:.1f}" for x, y in p)
    return Markup(f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" class="{escape(tone)}" style="max-width:100%;display:block" aria-hidden="true"><path fill="currentColor" opacity=".07" d="M3 {h} L{s.replace(" ", " L")} V{h}Z"/><polyline fill="none" stroke-width="2.4" stroke-linejoin="round" stroke="currentColor" points="{s}"/><circle fill="currentColor" cx="{p[-1][0]:.1f}" cy="{p[-1][1]:.1f}" r="3"/></svg>')

# ---- things a person can press. Every one of them does something, and tests/test_every_button.py checks that. ----
def btn(text, href=None, tone="", open=None, off=None, **a):
    """A button. href opens a page, open='id' opens a dialog. off='why' turns it off and says why."""
    c = ("btn " + tone).strip()
    if off: return el("button", text, cls=c, type="button", disabled=True, title=off, **a)
    if open: return el("button", text, cls=c, type="button", data_open=open, **a)
    if href: return el("a", text, cls=c, href=href, **a)
    raise ValueError(f"The button '{text}' does nothing. Give it href, open or off, or use do().")

def do(text, url, tone="", ask=None, off=None, **data):
    """A button that changes something at once. ask='Are you sure?' has the person confirm first."""
    c = ("btn " + tone).strip()
    if off: return el("button", text, cls=c, type="button", disabled=True, title=off)
    return post(url, hidden(**data), el("button", text, cls=c), cls="inline", data_ask=ask)

def say(name, label, kind="text", value="", options=None, rows=0, need=False, hint=None, **a):
    """One question on a form. kind is any input type, or give options for a list, or rows for a longer answer."""
    a = {"name": name, "required": need, **a}
    if options is not None:
        opts = [(o, o) if not isinstance(o, (tuple, list)) else o for o in options]
        box = el("select", (el("option", t, value=v, selected=str(v) == str(value)) for v, t in opts), **a)
    elif rows: box = el("textarea", value or "", rows=rows, **a)
    elif kind == "checkbox": return el("label", el("input", type="checkbox", value="yes", checked=bool(value), **a), el("span", label), cls="tick")
    else: box = el("input", type=kind, value=value if value is not None else "", **a)
    return el("label", el("span", label), box, el("small", hint, cls="muted") if hint else "", cls="ask")

def form(url, *kids, save="Save", tone="primary", ask=None, enctype=None, **data):
    return post(url, hidden(**data), stack(*kids, wrap("flex", el("button", save, cls="btn " + tone))), cls="asks", data_ask=ask, enctype=enctype)

def dialog(id, title, *body):
    return el("dialog", wrap("overlayHead", el("h2", title, id=id + "-t"), el("button", icon("close", 22), el("span", "Close", cls="tool-caption"), cls="iconbox", type="button", aria_label="Close", data_close=True)), wrap("overlayBody", *body), id=id, aria_labelledby=id + "-t")

def sheet_link(text, href, ico="chevron"): return el("a", icon(ico, 22), text, cls="sheetButton", href=href)
def cells(pairs): return j(wrap("guidebox", el("b", t, cls="eyebrow"), el("p", v)) for t, v in pairs if v)

def search_box(target, placeholder="Name or number", value="", name="q"):
    """Filters the rows of a table on the page as someone types."""
    return wrap("personSearch", icon("search", 22), el("input", type="search", name=name, value=value, placeholder=placeholder, aria_label=placeholder, data_filter=target))

def cover(heading, kicker, *body):
    """The two-sided page people see before they're in: sign-in, choosing a workspace, a locked screen."""
    left = wrap("", el("img", src="/static/endorsed.svg", alt="FAITH, powered by Vitalnote AI", width=272), wrap("hero", style="width:790px;height:527px;margin:36px 0 0 -66px;background-size:100% 100%,100% 100%,225% auto;"),
        wrap("", el("h1", "Faith is the trust people place in us.", el("br"), el("span", "FAITH is how we honor it.", cls="mint"), style="font-size:2.375rem"), style="margin-top:-100px;position:relative"), style="padding:80px 0 0 66px;background:#060e1b")
    right = wrap("", wrap("cap cyan", kicker), el("h1", heading, style="margin:15px 0 28px;font-size:2.375rem"), *body, style="padding:0 90px 0 72px;align-self:center")
    return wrap("fullInner", left, right, style="height:900px;background:#0b1a29;display:grid;grid-template-columns:790px 650px")
