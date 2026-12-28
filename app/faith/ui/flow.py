"""The workflow edition 1.3. Names and output match docs/design/faith/1.3/common.js."""
import json, os
from .html import j, el, csrf, hidden, post, Markup, escape
from . import desk

EXTRA = json.load(open(os.path.join(desk.HERE, "icons", "flow.json"), encoding="utf-8"))

def icon(name, size=21):
    d = EXTRA.get(name) or EXTRA["grid"]
    return Markup('<svg width="{0}" height="{0}" class="icon" fill="none" viewBox="0 0 24 24" aria-hidden="true" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"><path d="{1}"/></svg>').format(size, d)

def wrap(cls, *kids, **a): return el("div", *kids, cls=cls or None, **a)
def stack(*kids, **a): return wrap("stack", *kids, **a)
def split(a, b, **kw): return wrap("split", a, b, **kw)
def halves(a, b, **kw): return wrap("halves", a, b, **kw)
def between(*kids, **a): return wrap("between", *kids, **a)
def heading(title, under="", actions=""):
    return wrap("pgHead", el("div", el("h1", title), wrap("muted", under) if under else ""), wrap("actions", actions) if actions else "")
def tabs(items, active):
    """items: (id, label, link)"""
    return el("nav", (el("a", label, href=href, aria_current="page" if k == active else None) for k, label, href in items), cls="mytabs", aria_label="Sections")
def card(title, body, right="", foot="", **a):
    return el("section", wrap("boxHead", el("h2", title), right) if title else "", wrap("boxBody", body), wrap("boxFoot", foot) if foot else "", cls="box", **a)
def pill(text, tone="cyan"): return el("span", text, cls="pill " + tone)
def note(title, body, tone="cyan"): return wrap("note " + tone, el("strong", title), el("p", body))
def row(a, b): return wrap("pairRow", el("div", a), el("div", b))
def detail(title, under): return wrap("detail", el("strong", title), wrap("small muted", under))

def button(text, href=None, tone="secondary", ico="", open=None, off=None, **a):
    """A button. href opens a page, open='id' opens a dialog. off='why' turns it off and says why."""
    inside, c = j(icon(ico, 20) if ico else "", text), "action " + tone
    if off: return el("button", inside, cls=c, type="button", disabled=True, title=off, **a)
    if open: return el("button", inside, cls=c, type="button", data_open=open, **a)
    if href: return el("a", inside, cls=c, href=href, **a)
    raise ValueError(f"The button '{text}' does nothing. Give it href, open or off, or use do().")

def do(text, url, tone="secondary", ico="", ask=None, off=None, **data):
    """A button that changes something at once."""
    inside, c = j(icon(ico, 20) if ico else "", text), "action " + tone
    if off: return el("button", inside, cls=c, type="button", disabled=True, title=off)
    return post(url, hidden(**data), el("button", inside, cls=c), cls="inline", data_ask=ask)

say = desk.say
def form(url, *kids, save="Save", tone="primary", **data):
    return post(url, hidden(**data), stack(*kids, wrap("actions", el("button", save, cls="action " + tone))), cls="asks")

def caption(label):
    return el("span", label, cls="tool-caption")

def header_tools(large, guide="Screen guide"):
    """The same labeled controls on the staff and family pages, without exposing staff navigation."""
    return j(el("button", "Aa", caption("Text size"), cls="sq sizeSwitch", type="button", title="Change text size", aria_label="Text size", aria_pressed="true" if large else "false", data_text_size=True),
             el("button", icon("file", 23), caption("Guide"), cls="sq", type="button", title=guide, aria_label="Guide to this page", data_open="guide"),
             el("button", icon("menu", 25), caption("Menu"), cls="sq mobileNav", type="button", aria_label="Menu", data_open="places"))

def dialog(id, title, *body):
    return el("dialog", wrap("modTop", el("h2", title, id=id + "-t"), el("button", icon("close"), caption("Close"), cls="sq", type="button", aria_label="Close", data_close=True)), wrap("modalBody", *body), id=id, cls="modal", aria_labelledby=id + "-t")
