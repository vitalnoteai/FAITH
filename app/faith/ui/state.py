"""The pieces the state boards share (ST01 to ST08, docs/design/faith/1.3/desktop/states.js), under their own names."""
from .desk import btn, icon, stack, wrap
from .html import el, j

def badge(name, tone="cyan", size=40): return el("span", icon(name, round(size * .46)), cls=f"st-badge {tone}", style=f"width:{size}px;height:{size}px")
def headline(text, **a): return el("h2", text, cls="st-head", **a)
def shell(body, *left_then_right, **a):
    """The raised card with a strip of buttons under it. The first button sits on the left and the rest on the right."""
    l = [x for x in left_then_right]; return wrap("st-shell", wrap("st-in", body), wrap("st-foot", el("div", l[0] if l else ""), wrap("flex", *l[1:])) if l else "", **a)
def inset(*kids, tone="", **a): return wrap(("st-inset " + tone).strip(), *kids, **a)
def key(text): return el("kbd", text, cls="st-key")
def bars(): return wrap("st-bars", el("i", style="width:85%"), el("i", style="width:54%"), el("i", style="width:72%"), aria_hidden="true")
def item(ico, tone, title, under, *more, size=40, right=None, **a):
    """A badge, a title and a line under it."""
    return wrap("st-item", badge(ico, tone, size), wrap("sub", el("b", title), wrap("muted small", under) if under else ""), right and wrap("st-right", right) or "", *more, **a)
