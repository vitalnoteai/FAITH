"""What every screen stands on: who's asking, what day it is, what they may open, the log, and the page around the content.

An area module has one function, routes(app, k). Inside it:

    @k.screen("OP09", needs=["patients"])                  path, title and side bar come from the design's own list
    def roster():
        with k.seen() as c:                                the database shows only what this person may see
            rows = store.find(c, "patients")
            k.note(c, "read", "Patient list", found=len(rows))
        return k.desk("OP09", body, actions=[desk.btn("Open", "/patients/MU-0001", "primary")])

    @k.change("/patients/<pid>/phone", writes="patients")  a POST. The write is checked again by the database
    def phone(pid): ...; return k.back("Saved")
"""
import functools, os, re
from datetime import datetime
from urllib.parse import quote, unquote
from flask import request, redirect, abort, g, make_response
from . import db, access, words, store, engine
from .screens import Live, ALL, CARE, CARE2, DESK, DESK2, FLOW, GROW, GROW2, AREA_ICON, BRIDGE, flask_path, names, tabs, active
from .ui import desk, flow
from .ui.html import j, el, Markup, post, hidden

DOOR = {"AD01": "AD07", "AC01": "AC04", "EX01": "EX02", "EX02": "EX06"}      # where a menu item leads when its own screen isn't built, or is only for people who aren't in yet
FIELD_ROLES = ("RN", "LPN", "PT", "PTA", "OT", "COTA", "ST", "MSW", "AIDE")
SAFE = {"Cache-Control": "no-store", "X-Frame-Options": "DENY", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "same-origin",
        "Content-Security-Policy": "default-src 'self'; style-src 'self'; style-src-attr 'unsafe-inline'; img-src 'self' data: blob:; frame-ancestors 'none'; form-action 'self'"}

def zoom(html):
    """The design's app.js makes every size written inside a board bigger the same way."""
    big = lambda m: f"font-size:{max(15, (n := float(m[1])) + (3 if n <= 14 else 2 if n <= 18 else 0)) / 16:g}rem"
    return Markup(re.sub(r"font-size:\s*([\d.]+)px", big, str(html)))

class Kernel:
    def __init__(self, app, s): self.app, self.s, self.live = app, s, Live(); self.first = {}          # a job's own first page, where one was built

    # who and when
    def seen(self):
        """The database through this person's eyes. Use it for every read and write."""
        return db.as_person(self.s, g.me["person_id"], g.me["signed_in"])
    def note(self, c, did, what, patient=None, **d):
        db.log(c, g.me["signed_in"], did, what, patient, g.me["person_id"] if g.me["person_id"] != g.me["signed_in"] else None, **d)
        if patient and did == "read": c.execute("update session set last_patient = %s where token_hash = %s", (patient, g.me["token_hash"])); g.me["last_patient"] = patient
    def now(self, c): return c.execute("select now_at from agency_clock").fetchone()["now_at"]
    def names(self, c):
        """Names for every staff, doctor, payer and office number."""
        out = {r["person_id"]: r["name"] for r in c.execute("select person_id, name from person where kind = 'person'")}
        out.update({r["record_key"]: r["n"] for r in c.execute("select record_key, coalesce(body->>'name', body->>'branch') n from record where source in ('practitioners','payers','referral-offices')")})
        return out
    def may(self, source): return source in access.RULES.get(g.me["role"], {})
    def may_open(self, sid): return self.live.may(sid, g.me["role"])
    def may_write(self, source): return source in access.WRITES.get(g.me["role"], {})
    def money(self): return g.me["role"] in access.SEES_MONEY
    def fresh(self, whole="along"): engine.ensure(self.s, whole)                # call before reading store.worked(). whole: this page shows counts over the whole agency
    def url(self, sid, **ctx):
        """The address of a screen, or None when this person can't open it or it isn't built."""
        return self.live.url(sid, **{"patientId": g.me.get("last_patient") if "patientId" not in ctx else None, **ctx}) if self.may_open(sid) else None

    # routes
    def screen(self, sid, needs=(), only=None, path=None, find=None, soft=False, **kw):
        """Registers one screen from the design. needs: record kinds the person's job must allow. only: a set of roles instead.
        find(c, ctx) gives the missing parts of the address when someone comes from a menu or a tab, or None when there's nothing to open.
        soft: a page anyone may ask for by name, so a no is an ordinary page that says why."""
        p = flask_path(path or ALL[sid]["path"])
        self.live.add(sid, path=p, needs=list(needs), only=only, find=find) if sid not in self.live.made else None
        self.live.made[sid]["path"] = p
        def keep(f):
            @functools.wraps(f)
            def go(**v):
                g.sid = sid; g.ctx = v
                return f(**v) if self.may_open(sid) else self.refuse(ALL.get(sid, {}).get("title", sid), code=200 if soft else 403)
            self.app.add_url_rule(p, endpoint=sid, view_func=go, methods=["GET"], **kw); return f
        return keep
    def change(self, path, writes=None, only=None):
        """A POST that changes something. writes: the kind of record. The person's job must allow it, here and in the database."""
        def keep(f):
            @functools.wraps(f)
            def go(**v):
                ok = (g.me["role"] in only if only is not None else True) and (all(self.may_write(w) for w in ([writes] if isinstance(writes, str) else writes or [])))
                return f(**v) if ok else self.refuse(f.__name__.replace("_", " ").capitalize(), v.get("pid") or v.get("patientId"))
            self.app.add_url_rule(path, endpoint=f"{f.__module__}.{f.__name__}", view_func=go, methods=["POST"]); return f
        return keep

    # answers
    def send(self, html, code=200):
        r = make_response(str(html), code); r.headers.update(SAFE)
        if request.cookies.get("faith_said"): r.delete_cookie("faith_said")
        return r
    def back(self, said="", to=None, again=False):
        """After a change: back to the page they were on, with one line that says what happened. again: nothing was saved, so ui.js opens the same form with what they typed still in it."""
        there = to or request.form.get("back") or (request.referrer or "/").split(request.host, 1)[-1] or "/"
        r = redirect(there if there.startswith("/") and not there.startswith("//") else "/")
        if said: r.set_cookie("faith_said", quote(said[:300]), max_age=20, httponly=True, samesite="Strict")
        if again: r.set_cookie("faith_again", "1", max_age=20, samesite="Strict")
        return r
    def refuse(self, what, patient=None, code=403):
        with self.seen() as c: self.note(c, "refused", what, patient)
        g.sid = None
        home = desk.btn("Back to today", "/", "primary")
        body = desk.panel("This isn't open to you" if code != 404 else "Nothing here", desk.stack(el("p", "Your job doesn't include this, or the record isn't there. FAITH wrote down that it was asked for." if code != 404 else "There's no page or record at this address, or it isn't one you can see."), desk.flex(home)))
        return self.desk(None, body, title="Closed" if code != 404 else "Not found", area="FAITH", code=code)

    def touch(self): return g.me["role"] in FIELD_ROLES and request.cookies.get("faith_w") == "touch"

    # the page around the content
    def _common(self):
        with self.seen() as c:
            now = self.now(c)
            words_ = [r["words"] for r in c.execute("select words from notice where to_whom = %s and once_key like concat('%% ', to_char(now(), 'YYYY-MM'), ' %%') order by notice_id desc limit 2", (g.me["role"],))]
            g.waiting = bool(c.execute("select 1 from part where source = 'message' and body->'to'->>'person' = %s and known_at <= %s and known_at > %s - interval '3 days' and not exists (select 1 from part p where p.source = 'message' and p.record_key = part.record_key and p.body->>'received_at' is not null) limit 1", (g.me["person_id"], now, now)).fetchone()) if self.may("message") else False
        return now, words_
    def shell(self, css, title, body, now):
        said = unquote(request.cookies.get("faith_said", ""))
        return j(Markup("<!doctype html>"), el("html", el("head", el("meta", charset="utf-8"), el("meta", name="viewport", content="width=device-width,initial-scale=1,viewport-fit=cover"), el("meta", name="theme-color", content="#0a1b2b"),
            el("title", f"{title} · FAITH"), el("link", rel="icon", href="/static/symbol.svg"), el("link", rel="stylesheet", href=f"/static/{css}.css"), el("link", rel="stylesheet", href=f"/static/{css}-more.css"), el("script", "", src="/static/ui.js", defer=True)),
            el("body", body, el("div", said, id="snack", role="status"), data_csrf=g.me["csrf"] if g.get("me") else None), lang="en", data_type="large" if request.cookies.get("faith_text") == "large" else None, data_size="large" if request.cookies.get("faith_text") == "large" else None))
    def door(self, k, **ctx): return self.url(k, **ctx) or (self.door(DOOR[k], **{n: v for n, v in ctx.items() if n != "id"}) if k in DOOR else None)          # this page's own id means nothing to the other one
    def _nav(self, items, sid, link, ctx):
        out = []
        for k, label, ico in items:
            if k in ("CL01", "EV01") and not (ctx.get("patientId") or g.me.get("last_patient")) and k == "CL01": continue
            u_ = self.door(k, **ctx)
            if u_: out.append(link(k, label, ico, u_, k == active(sid) if sid else False))
        return out
    def everything(self):
        """Every screen this person can open, for the finder."""
        return [m for k, m in sorted(self.live.made.items()) if self.may_open(k) and m.get("title")]
    def _dialogs(self, sid, now, kit):
        """The finder, the guide to this screen, and the account sheet. They're the same everywhere."""
        W = kit.wrap; meta = self.live.get(sid) or {}
        find = kit.dialog("finder", "Find a patient or a screen", W("router", el("input", type="search", id="find-words", placeholder="A name, a birth date, a number or a screen", aria_label="Find a patient or a screen", autocomplete="off"), W("rtMatches", id="find-out",
                *[]), data_find="/find"))
        guide = kit.dialog("guide", meta.get("title") or "About this page", W("stack", desk.cells([("What it's for", meta.get("purpose")), ("How it behaves", meta.get("rule")), ("Who works here", meta.get("role")), ("Design", f"{sid}, edition 1.3" if sid else None), ("The data", "Every patient here is made up.")])))
        boss = g.me["real_role"] == "Founder"
        you = kit.dialog("account", "Account and display", W("stack", el("p", el("b", g.me["name"]), " · ", g.me["role"], f" · {g.me['branch']} branch" if g.me["branch"] and g.me["branch"] != "All" else ""), el("p", f"The day is {now:%A, %B %-d, %Y, %-I:%M %p}", cls="muted"),
                el("button", "Aa", Markup(" &nbsp; "), "Change text size", cls="sheetButton", type="button", data_text_size=True),
                desk.sheet_link("Set the day and work as anyone", "/more", "calendar") if boss else "", desk.sheet_link("Profile and preferences", self.url("AC04"), "user") if self.may_open("AC04") else "", desk.sheet_link("Your work, and what FAITH holds about it", self.url("MYW"), "file") if self.may_open("MYW") else "",
                desk.sheet_link(f"Go back to being {g.me['real_name']}", "/more", "users") if g.me["person_id"] != g.me["signed_in"] else "",
                post("/lock", hidden(back=request.full_path.rstrip("?") if request.method == "GET" else "/"), el("button", desk.icon("lock", 22), "Lock this screen", cls="sheetButton")), post("/sign-out", el("button", desk.icon("user", 22), "Sign out", cls="sheetButton")), el("p", "Made-up patients only. Nothing here is sent to a real person.", cls="muted")))
        return j(find, guide, you)

    def desk(self, sid, body, title=None, actions=(), area=None, ctx=None, dialogs=(), code=200, custom=False, tabset=True):
        """A desktop edition page. custom=True when the body brings its own heading, as CL02, OP05 and the EV screens do."""
        now, notices = self._common(); meta = self.live.get(sid) or {}; ctx = {**(g.get("ctx") or {}), **(ctx or {})}; me = g.me; ic = desk.icon
        t = title or meta.get("title") or "FAITH"
        group = tabs(sid) if sid and tabset else []
        links = [(k, l, self.url(k, **ctx)) for k, l in group]; links = [x for x in links if x[2]]
        tabrow = el("nav", (el("a", l, href=u_, cls="on" if k == sid else None, aria_current="page" if k == sid else None) for k, l, u_ in links), cls="routeTabs", aria_label="Related views") if len(links) > 1 else ""
        head = "" if custom else j(desk.wrap("screen-title", el("div", desk.wrap("typehead", area or meta.get("area", "")), el("h1", t)), desk.wrap("flex", *actions)), tabrow)
        first = me["role"] not in ("Founder",) and sid and active(sid)[:2] in ("RV", "QA", "EX", "AS", "AD", "ME", "IN", "WF")
        one, two = (GROW, GROW2) if me["role"] == "Business development" else (DESK, DESK2) if first or me["role"] in OFFICE_LEAD else (CARE, CARE2)
        link = lambda k, label, ico, u_, on: el("a", ic(ico, 23), el("span", label), href=u_, cls="navlink", title=label, aria_label=label, aria_current="page" if on else None)
        n1, n2 = self._nav(one, sid, link, ctx), self._nav(two, sid, link, ctx)
        shown = {k for k, _, _ in one + two}
        if sid and active(sid) not in shown and self.door(active(sid), **ctx): n2 = n2[:2] + [link(active(sid), meta.get("area", ""), AREA_ICON.get(active(sid)[:2], "grid"), self.door(active(sid), **ctx), True)]
        new = el("a", ic("activity", 23), el("span", "New today"), href="/new", cls="navlink", title="New today", aria_label="New today", aria_current="page" if request.path == "/new" else None)
        rail = el("aside", desk.wrap("railTitle", "Workspace"), n1 or el("a", ic("home", 23), el("span", "Today"), href="/", cls="navlink", title="Today", aria_label="Today"), desk.wrap("railTitle divided", "Branch"), n2, new,
            desk.wrap("bottomNav", el("button", ic("menu", 22), el("span", "All screens"), cls="navlink", type="button", title="All screens", aria_label="All screens", data_open="finder"), el("button", ic("file", 22), el("span", "Screen guide"), cls="navlink", type="button", title="Screen guide", aria_label="Screen guide", data_open="guide"),
                el("a" if me["real_role"] == "Founder" else "div", ic("shield", 20), el("span", "Made-up data", el("br"), f"{now:%b %-d, %-I:%M %p}"), cls="zoneMark", title=f"Made-up data. The day is {now:%b %-d, %Y, %-I:%M %p}", href="/more" if me["real_role"] == "Founder" else None)), cls="workRail", aria_label="Workspaces")
        b = BRIDGE.get(sid); jump = self.url(b[0], **ctx) if b else None
        where = f"{me['branch']} branch" if me["branch"] and me["branch"] != "All" else "All branches"
        mast = el("header", el("a", el("img", cls="fullBrand", alt="FAITH", src="/static/horizontal.svg"), el("img", cls="symbol", alt="FAITH", src="/static/symbol.svg"), href="/", cls="wordmark", aria_label="FAITH by Vitalnote AI"),
            el("button", ic("layers", 23), el("span", where), ic("down"), cls="orgswitch", type="button", aria_label=where, data_open="where"),
            el("button", ic("search", 22), el("span", "Find a patient or a screen"), el("kbd", "Ctrl K"), cls="quickFind", type="button", aria_label="Find a patient or a screen", data_open="finder"),
            desk.wrap("mastActions", el("a", b[1], cls="btn", href=jump) if jump else "", el("button", "Aa", cls="iconbox", type="button", title="Change text size", aria_label="Larger text", data_text_size=True),
                el("a", ic("bell", 24), cls="iconbox" + (" alerts" if notices or g.get("waiting") else ""), title="Notifications", aria_label="Notifications", href=self.url("ST07") or "/new"),
                el("button", desk.wrap("avatar", "".join(x[0] for x in me["name"].split()[:2]).upper()), el("div", el("b", me["name"]), el("small", me["role"])), ic("down", 20), cls="people", type="button", aria_label="Account and display", data_open="account")), cls="mast")
        where_sheet = desk.dialog("where", where, desk.stack(el("p", self.s["name"]), desk.sheet_link("Today", "/", "layers"), desk.sheet_link("Patients", self.url("OP09"), "users") if self.may_open("OP09") else "", desk.sheet_link("Team availability", self.url("OP10"), "calendar") if self.may_open("OP10") else "", desk.sheet_link("Choose workspace", self.url("AC03"), "grid") if self.may_open("AC03") else ""))
        told = j(desk.note(n, "", "warn") for n in notices)
        body = zoom(body)
        main = el("main", el("div", head, told, body if custom else el("div", body, cls="screenHTML flow"), cls="stage", id=sid or "page"), cls="viewport", tabindex="-1", aria_label=t)
        return self.send(self.shell("desk", t, j(el("div", mast, rail, main, cls="desk"), self._dialogs(sid, now, desk), where_sheet, *dialogs), now), code)

    def cover(self, sid, heading, kicker, *body, code=200, extra=()):
        """The full page before someone's in."""
        return self.send(self.shell("desk", heading, j(el("div", desk.cover(heading, kicker, *body), desk.wrap("authBack flex", el("button", "Aa", cls="btn", type="button", data_text_size=True, aria_label="Larger text")), cls="authPage", id=sid), *extra), None), code)

    def flow(self, sid, body, ctx=None, dialogs=(), title=None, code=200, person=None, under=None):
        """A workflow edition page: referral review, patient needs, ADAPT, partners, agency flow."""
        now, notices = self._common(); meta = self.live.get(sid) or {}; me = g.me; ic = flow.icon; ctx = {**(g.get("ctx") or {}), **(ctx or {})}; W = flow.wrap
        where = f"{me['branch']} branch" if me["branch"] and me["branch"] != "All" else "All branches"
        link = lambda k, label, ico, u_, on: el("a", ic(ico, 23), el("span", label), href=u_, cls="navBtn", title=label, aria_label=label, aria_current="page" if on else None)
        plain = lambda label, ico, **a: el("button", ic(ico, 22), el("span", label), cls="navBtn", type="button", title=label, aria_label=label, **a)
        top = el("header", el("a", el("picture", el("source", media="(min-width:931px) and (max-width:1220px)", srcset="/static/symbol.svg"), el("img", src="/static/horizontal.svg", alt="FAITH")), href="/", cls="logoBtn", aria_label="FAITH"), el("strong", where, cls="org"),
            el("button", ic("search"), "Find a patient or a screen", el("span", "Ctrl K"), cls="hFind", type="button", data_open="finder"), el("button", "Aa", cls="sq sizeSwitch", type="button", title="Change text size", aria_label="Larger type", data_text_size=True),
            el("button", ic("file", 23), cls="sq", type="button", title="Screen guide", aria_label="Screen guide", data_open="guide"), el("button", ic("menu", 25), cls="sq mobileNav", type="button", aria_label="Menu", data_open="places"),
            el("button", W("face", "".join(x[0] for x in me["name"].split()[:2]).upper()), flow.detail(me["name"], me["role"]), cls="ident", type="button", aria_label="Account and display", data_open="account"), cls="topline")
        items = self._nav(FLOW, sid, link, ctx)
        full = [link("home", "Today", "home", "/", False)] + ([link("OP09", "Patients", "users", self.url("OP09"), False)] if self.may_open("OP09") else []) + [link(x, label, ico, self.url(x), False) for x, label, ico in GROW[2:5] if me["role"] == "Business development" and self.may_open(x)] + [link("new", "New today", "activity", "/new", False)]
        side = el("aside", W("navHdr", "Workspaces"), items, W("sep"), W("navHdr", "Full views"), full, W("navEnd", plain("All screens", "menu", data_open="finder"), plain("Screen guide", "file", data_open="guide"), W("navFlag", ic("shield", 20), el("span", f"Made-up data, {now:%b %-d}"))), cls="workNav")
        places = flow.dialog("places", "Where to", flow.stack(items, full, plain("All screens", "menu", data_open="finder"), plain("Account and display", "user", data_open="account")))
        page = el("main", body, cls="workArea", aria_label=title or meta.get("title"), data_page=sid)
        return self.send(self.shell("flow", title or meta.get("title", "FAITH"), j(el("div", top, side, page, id="mainFrame"), self._dialogs(sid, now, flow), places, *dialogs), now), code)

OFFICE_LEAD = {"Biller", "Coder", "Billing lead", "Finance lead", "Administrator", "Quality lead", "Compliance lead", "Privacy officer", "Human resources lead", "Information systems lead", "Supply clerk", "Authorization clerk"}
