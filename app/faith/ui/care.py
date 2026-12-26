"""The clinical pages' own pieces, ported from the top of docs/design/faith/1.3/desktop/care.js. Same names, same output."""
from .desk import *
from .desk import j, el, wrap

def bar(left, right, style=""): return wrap("", left, right, style="display:flex;justify-content:space-between;align-items:center;gap:12px;" + style)
def muted(*t): return wrap("muted small", *t)
def say_(text, cls=""): return wrap(cls, text)
def h(text): return wrap("big", text, style="letter-spacing:-.6px;line-height:1.25")
def box(*kids, tone=""):
    return wrap("", *kids, style=f"background:{f'color-mix(in srgb,var(--{tone}) 8%,var(--well))' if tone else 'var(--well)'};border:1px solid {f'color-mix(in srgb,var(--{tone}) 45%,var(--line))' if tone else 'var(--line)'};padding:14px 16px;border-radius:11px")
def time(when, head, detail="", tone="cyan"):
    """One line on a timeline."""
    return wrap("", el("span", when, cls="mono small muted", style="padding-top:2px"),
        wrap("", wrap("", style=f"width:9px;height:9px;background:var(--{tone});border-radius:50%;margin-left:.5px"), style="height:100%;width:10px;background:linear-gradient(90deg,transparent 4px,var(--line) 4px 6px,transparent 6px);margin:6px 0 0"),
        el("div", el("b", head), muted(detail)), style="display:grid;grid-template-columns:65px 10px 1fr;gap:12px;min-height:64px")
def strip(name, under, team, *meta):
    """The patient across the top of every chart page. The design calls it visit()."""
    face = wrap("", "".join(x[0] for x in str(name).split()[:2]).upper(), style="width:45px;height:45px;border:1px solid #37788e;border-radius:50%;display:grid;place-items:center;background:#133247;color:var(--cyan);font-weight:700")
    return bar(wrap("flex who", face, sub(name, under)), wrap("flex", muted(team), *meta, style="gap:22px;flex-wrap:wrap"), "min-height:77px;padding:12px 20px;background:linear-gradient(95deg,#123246,#0c1e2c);border-radius:13px;border:1px solid #2b5063")
def label(t): return wrap("small muted", t, style="font-weight:700;letter-spacing:1.2px;text-transform:uppercase")
def path(labels, current):
    """Steps across, with the current one lit. current counts from 0."""
    tone = lambda i, a, b, c: a if i < current else b if i == current else c
    return wrap("steps-across", (wrap("", a, style=f"flex:1;border-top:4px solid var(--{tone(i, 'mint', 'cyan', 'line')});padding-top:9px;font-size:13px;color:var(--{tone(i, 'mint', 'cyan', 'muted')})") for i, a in enumerate(labels)), style="display:flex;gap:5px")
def line(l, t, cls=""): return row(l, say_(t, cls))
def steps(a): return j(line(*x) for x in a)
def opt(l, r, tone="cyan"): return box(bar(el("b", l), tag(r, tone)), tone=tone)
def call(l, body, tone=""): return box(wrap("", l, style="font-weight:700;margin-bottom:6px"), body, tone=tone)
def cmp(a, b): return grid(2, a, b)
def step(when, head, detail="", tone="cyan", w=52):
    """operations.js calls this steps()."""
    return wrap("flex", wrap("mono " + tone, when, style=f"width:{w}px;white-space:nowrap"), wrap("", sub(head, detail), style=f"border-left:2px solid var(--{tone});padding:6px 0 6px 12px;margin-bottom:4px"))
