# parallel: 7
"""Every button works. Starting from the first page, this opens everything a person can reach and checks each thing they could
press: a link opens a real page, a form goes to an address that takes it, a button that opens a sheet has that sheet on the page,
and nothing sits there doing nothing. One of each kind of address is enough, so /patients/MU-0001 stands for every chart."""
import re
from collections import deque
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, parse_qsl
from faith import db

VOID = {"input", "img", "br", "hr", "meta", "link", "source", "path", "circle", "polyline"}
DOES = {"data-open", "data-close", "data-href", "data-text-size", "data-toggle", "data-print", "data-copy", "data-pick", "data-do", "data-again", "data-clear", "data-group", "data-with", "data-open-pick"}

class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True); self.links, self.forms, self.ids, self.opens, self.dead, self.stack, self.ask = set(), [], set(), set(), [], [], None; self.feed(text)
    def handle_starttag(self, tag, attrs):
        d = dict(attrs); form = next((f for t, f in reversed(self.stack) if t == "form"), None)
        if tag not in VOID: self.stack.append((tag, None))
        if d.get("id"): self.ids.add(d["id"])
        if d.get("data-open"): self.opens.add(d["data-open"])
        for k in ("href", "data-href"):
            if d.get(k) and tag != "link": self.links.add(d[k])
        if tag == "a" and not d.get("href") and not DOES & set(d): self.dead.append(self.get_starttag_text()[:160])
        if tag == "form": f = dict(action=d.get("action", ""), method=d.get("method", "get").lower(), names=set()); self.forms.append(f); self.stack[-1] = ("form", f)
        if tag in ("input", "select", "textarea") and form is not None and d.get("name"): form["names"].add(d["name"])
        if tag == "option" and any(t == "select" for t, _ in self.stack) and d.get("value", "").startswith("/"): self.links.add(d["value"])
        if tag == "button" and not (DOES & set(d) or form is not None or d.get("form") or "disabled" in d): self.dead.append(self.get_starttag_text()[:160])
        if tag == "button" and "disabled" in d and not d.get("title"): self.dead.append("Off, and doesn't say why: " + self.get_starttag_text()[:160])
    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag: del self.stack[i:]; break

def shape(u):
    """The kind of address, with record numbers and searches rubbed out."""
    p = urlsplit(u)
    if p.path.startswith("/go/"): return p.path, ()          # each of these names its own screen
    return re.sub(r"[A-Za-z]*[-_]?\d[\w.:-]*", "#", p.path), tuple(sorted((k, v if k in ("tab", "show", "view") else "") for k, v in parse_qsl(p.query)))

def walk(p, most=700, ever=1400):
    """Opens one page of every kind. Returns what's wrong and how many pages and presses were checked.
    A page nobody has opened yet goes before another way of sorting one that has been, so the limit on pages only ever leaves out more of the same. The founder can open more than 700 kinds, and every one of them gets opened."""
    seen, todo, wrong, presses, pages = set(), deque(["/"]), [], 0, 0; new, kinds = deque(), set()
    def add(u):
        x = shape(u)
        if x in seen: return
        seen.add(x); (todo if x[0] in kinds else new).append(u.split("#")[0]); kinds.add(x[0])
    urls = p.c.application.url_map.bind("localhost")
    while new and pages < ever or todo and pages < most:
        u = (new or todo).popleft(); r = p.get(u); pages += 1
        if r.status_code in (301, 302, 303):
            n = urlsplit(r.headers["Location"]); n = n.path + ("?" + n.query if n.query else "")
            add(n); continue
        if r.status_code != 200: wrong.append(f"{u} answered {r.status_code}"); continue
        if "text/html" not in r.content_type: continue
        x = Page(r.get_data(as_text=True)); presses += len(x.links) + len(x.forms) + len(x.opens); wrong += [f"{u} has a button that does nothing: {t}" for t in x.dead] + [f"{u} opens a sheet that isn't there: {o}" for o in x.opens - x.ids]
        for f in x.forms:
            a = urlsplit(f["action"] or u).path
            try: urls.match(a, method=f["method"].upper())
            except Exception as e: wrong.append(f"{u} has a form with nowhere to go: {f['method']} {a} ({type(e).__name__})")
            if f["method"] == "post" and a != "/sign-in" and "csrf" not in f["names"]: wrong.append(f"{u} has a form without its token: {a}")
        for l in x.links:
            if l.startswith("#"):
                if l[1:] and l[1:] not in x.ids: wrong.append(f"{u} jumps to a place that isn't there: {l}")
                continue
            if l.startswith(("tel:", "mailto:", "blob:", "data:")): continue
            if l.startswith("?"): l = urljoin(u, l)          # the same page, showing another line
            if not l.startswith("/"): wrong.append(f"{u} leads outside: {l}"); continue
            if l.startswith("/static/"): continue
            add(l)
    return wrong + [f"{u} was never opened, because there were too many pages" for u in new], pages, presses

ROLES = ["Founder", "RN", "PT", "AIDE", "MSW", "Patient care manager", "Branch manager", "Intake nurse", "Scheduler", "Orders clerk", "Authorization clerk", "Biller", "Finance lead", "Business development", "Director of nursing", "Administrator", "Compliance lead", "Human resources lead", "Information systems lead", "Supply clerk",
         "Quality lead", "Billing lead", "Coder", "Intake coordinator", "Privacy officer", "LPN", "PTA", "OT", "COTA", "ST"]
def go(cody, staff, role):
    p = cody if role == "Founder" else staff(role); wrong, pages, presses = walk(p); print(role, pages, "pages,", presses, "things to press"); assert not wrong, "\n".join(sorted(set(wrong))[:40])

def test_the_founder(cody, staff): go(cody, staff, "Founder")
def test_every_job_in_the_agency_is_walked(a):
    with db.connect(a, "owner") as c: assert {x["role"] for x in c.execute("select distinct role from person where active and kind = 'person'").fetchall()} == set(ROLES)
def test_roles_1(cody, staff):
    for r in ROLES[1:][0::6]: go(cody, staff, r)
def test_roles_2(cody, staff):
    for r in ROLES[1:][1::6]: go(cody, staff, r)
def test_roles_3(cody, staff):
    for r in ROLES[1:][2::6]: go(cody, staff, r)
def test_roles_4(cody, staff):
    for r in ROLES[1:][3::6]: go(cody, staff, r)
def test_roles_5(cody, staff):
    for r in ROLES[1:][4::6]: go(cody, staff, r)
def test_roles_6(cody, staff):
    for r in ROLES[1:][5::6]: go(cody, staff, r)
