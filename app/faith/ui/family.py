"""The pieces of the patient's and family's pages. Names and output match docs/design/faith/1.3/family.js. The shell is its own: no staff menu, no search and no other patient."""
from datetime import date, datetime, timedelta
from urllib.parse import unquote
from flask import request
from . import flow
from .flow import between, button, card, detail, dialog, halves, icon, note, pill, row, split, stack, wrap
from .html import Markup, el, hidden, j, post

MENU = [("PF01", "Visits", "calendar", "/family/visits"), ("PF03", "Messages", "message", "/family/messages"), ("PF04", "Care plan", "heart", "/family/plan"), ("PF05", "Requests", "clipboard", "/family/requests"), ("PF06", "Costs and help", "file", "/family/costs"), ("PF07", "Sharing", "users", "/family/account")]
TABS = [("PF01", "Visits", "/family/visits"), ("PF04", "My plan", "/family/plan"), ("PF03", "Messages", "/family/messages"), ("PF05", "Requests", "/family/requests")]
HELPING = [("PF02", "Visits", "calendar", "/family/helping")]

def key(name, tone="cyan"): return el("span", icon(name, 24), cls=f"pf-key {tone}")
def line(ico, title, under, tone="cyan"): return wrap("pf-line", key(ico, tone), detail(title, under))
def dim(*t): return wrap("muted small", *t)
def well(*kids): return wrap("well", stack(*kids))
def actions(*kids): return wrap("actions", *kids)
def trail(steps):
    """[(title, under, tone)]. mint is proved, cyan is where it stands, and muted hasn't happened."""
    says = {"mint": "Done: ", "cyan": "Now: "}
    return el("ol", (el("li", el("span", icon("check", 17) if t == "mint" else icon("clock", 16) if t == "cyan" else ""), wrap("detail", el("strong", el("span", says.get(t, "Not yet: "), cls="sr"), a), wrap("small muted", b)), cls=f"pf-step pf-{t}") for a, b, t in steps), cls="pf-trail")
def bubble(name, words_, *under, mine=False): return wrap("pf-bubble" + (" pf-mine" if mine else ""), el("b", name), el("p", words_), dim(*under))
def quote(t): return el("blockquote", f"“{t}”", cls="pf-quote")
def when(d, window, title, who):
    """The date, the time and who's coming, the way the design draws them."""
    d = date.fromisoformat(d); return wrap("pf-when", wrap("pf-stamp cyan", el("strong", d.day), el("span", f"{d:%b}".upper())), wrap("pf-window", wrap("big", window), el("strong", title), wrap("muted", who)))
def field(name, label, rows=0, options=None, value="", kind="text", hint=None, **a):
    """One question. The words sit above a big box, and a screen reader says them with it."""
    a = {"name": name, **a}; box = el("select", (el("option", t, value=v, selected=v == value) for v, t in options), **a) if options else el("textarea", value, rows=rows, maxlength=450, **a) if rows else el("input", type=kind, value=value, **a)
    return el("label", label, box, el("small", hint, cls="muted") if hint else "", cls="pf-label")
def form(url, *kids, save="Send", tone="primary", ico="", cancel="Cancel", id=None, **data):
    """save="" when the button is somewhere else on the card. That one names the form by its id."""
    return post(url, hidden(**data), stack(*kids, "" if not save else actions(el("button", icon(ico, 20) if ico else "", save, cls="action " + tone), el("button", cancel, cls="action secondary", type="button", data_close=True) if cancel else "")), cls="pf-form", id=id)
def sends(label, form, ico="", tone="primary"): return el("button", icon(ico, 20) if ico else "", label, cls="action " + tone, form=form)
def sheet(id, title, *body): return dialog(id, title, wrap("pf-panel stack", *body))
def tap(label, url, tone="secondary", ico="", off=None, **data):
    if off: return button(label, tone=tone, ico=ico, off=off)
    return post(url, hidden(**data), el("button", icon(ico, 20) if ico else "", label, cls="action " + tone), cls="inline")

# ---- Times, the way people say them

def clock(t): t = datetime.fromisoformat(str(t)[:16]); return f"{t:%-I:%M %p}"
def span(w):
    """1:00 – 2:00 PM, or 11:00 AM – 1:00 PM when it crosses noon."""
    a, b = (datetime.fromisoformat(x[:16]) for x in w); return f"{a:%-I:%M}{'' if a.hour // 12 == b.hour // 12 else f' {a:%p}'} – {b:%-I:%M %p}"
def day(d, now, short=False):
    d = date.fromisoformat(str(d)[:10]); n = (d - now.date()).days
    return {0: "Today", 1: "Tomorrow", -1: "Yesterday"}.get(n) or (f"{d:%a}, {d:%b} {d.day}" if short else f"{d:%A}, {d:%B} {d.day}")
def low(t): return t if t[:3] in {"Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"} else t[0].lower() + t[1:]
def stamp(t, now): return f"{day(t, now, True)}, {clock(t)}" if len(str(t)) > 10 else day(t, now, True)
def due(t, now): t = datetime.fromisoformat(str(t)[:16]); return f"{f'{t:%-I:%M %p}'.replace(':00', '')} {low(day(t.isoformat(), now, True))}" if t > now else "now. It's late, so call the office"

# ---- The page

def call(agency, phone):
    """The one number everybody uses. FAITH can't dial, so the phone does."""
    return sheet("call", f"Call {agency}", line("phone", phone, "The office, weekdays 8 AM to 5 PM. A nurse on call, any other time"), note("If it could be an emergency", "Call 911 now. Don't wait for us.", "warn"), actions(button("Call now", f"tel:+1{''.join(x for x in phone if x.isdigit())}", "primary", "phone"), el("button", "Close", cls="action secondary", type="button", data_close=True)), dim("A practice number. It doesn't reach a real office."))
def office(label="Call the office"): return button(label, ico="phone", open="call")
def language(): return sheet("language", "Language help", line("globe", "Ask for an interpreter", "Call the office and say which language you'd like. An interpreter joins the call, and it's free."), dim("These pages are in English for now. FAITH has no translator behind it yet, so it doesn't guess at your language."), actions(office()))

def shell(sid, title, body, me=None, agency="", dialogs=(), guide=(), phone=""):
    """me: name and role of whoever signed in, or None at the door."""
    helper = me and me["role"] == "Helper"; menu = [] if not me else HELPING if helper else MENU; big = "large" if request.cookies.get("faith_text") == "large" else None; name = me["name"] if me else ""; own = "/family" if me else "/family/sign-in"
    link = lambda i, label, ico, u: el("a", icon(ico, 23), el("span", label), href=u, cls="navBtn", title=label, aria_label=label, aria_current="page" if i == sid else None)
    plain = lambda label, ico, **a: el("button", icon(ico, 22), el("span", label), cls="navBtn", type="button", title=label, aria_label=label, **a)
    leave = lambda: post("/family/sign-out", el("button", icon("lock", 22), el("span", "Sign out"), cls="navBtn", title="Sign out", aria_label="Sign out"), cls="inline") if me else ""
    who = j(wrap("face", "".join(x[0] for x in name.split()[:2]).upper()), detail(name, "Scheduling only" if helper else "My account")) if me else ""
    top = el("header", el("a", el("picture", el("source", media="(min-width:931px) and (max-width:1220px)", srcset="/static/symbol.svg"), el("img", src="/static/horizontal.svg", alt="FAITH")), href=own, cls="logoBtn", aria_label="FAITH, first page"), el("strong", agency, cls="org"),
        el("button", "Aa", cls="sq sizeSwitch", type="button", title="Change text size", aria_label="Larger type", aria_pressed="true" if big else "false", data_text_size=True), el("button", icon("file", 23), cls="sq", type="button", title="About this page", aria_label="About this page", data_open="guide"), el("button", icon("menu", 25), cls="sq mobileNav", type="button", aria_label="Menu", data_open="places"),
        el("span", who, cls="ident") if helper else el("a", who, cls="ident", href="/family/account", aria_label=f"{name}, my account") if me else "", cls="topline")
    side = el("nav", wrap("navHdr", "Helping" if helper else "My care") if me else "", [link(*m) for m in menu], wrap("navEnd", leave(), plain("About this page", "file", data_open="guide"), wrap("navFlag", icon("shield", 20), el("span", "Made-up data"))), cls="workNav", aria_label="My care")
    places = dialog("places", "Where to", stack([link(*m) for m in menu], plain("About this page", "file", data_open="guide"), leave(), dim("Made-up patients only.")))
    about = dialog("guide", "About this page", stack(*(detail(a, b) for a, b in guide), detail("Who's behind this", f"{agency}. Every patient here is made up, and nothing goes to a real phone.")))
    said = unquote(request.cookies.get("faith_said", ""))
    return j(Markup("<!doctype html>"), el("html", el("head", el("meta", charset="utf-8"), el("meta", name="viewport", content="width=device-width,initial-scale=1,viewport-fit=cover"), el("meta", name="theme-color", content="#0a1b2b"), el("title", f"{title} · {agency}"), el("link", rel="icon", href="/static/symbol.svg"),
        (el("link", rel="stylesheet", href=f"/static/{x}.css") for x in ("flow", "flow-more", "family")), el("script", "", src="/static/ui.js", defer=True), el("script", "", src="/static/family.js", defer=True)),
        el("body", el("a", "Skip to the page", href="#page", cls="skip"), el("div", top, side, el("main", wrap("pf-page stack", body), cls="workArea", id="page", tabindex="-1", data_page=sid), id="mainFrame"), about, places, call(agency, phone), language(), *dialogs, el("div", said, id="snack", role="status"), data_csrf=me["csrf"] if me else None), lang="en", data_type=big, data_size=big))

def heading(title, under, right=None): return flow.heading(title, under, right if right is not None else button("Account", "/family/account", ico="user"))
def tabs(sid): return flow.tabs(TABS, sid)
