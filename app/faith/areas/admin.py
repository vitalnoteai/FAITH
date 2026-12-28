"""Running the agency itself: how a branch is set up (AD01), who may see what (AD02), the setup list (AC06), and three pages nobody drew: people, one person, and the 42 protections.

What somebody may see follows their job, and the database holds that. So there's no list of boxes to tick for one person here: starting, changing jobs and leaving are the only ways it moves.
Whoever keeps people never does their own. When somebody leaves, what they still have is listed for people to move, and FAITH moves none of it (HH-572)."""
import csv, functools, hashlib, json, os, re, secrets
from collections import Counter
from datetime import date, timedelta
from urllib.parse import urlencode
import psycopg
from flask import g, redirect, request
from werkzeug.security import generate_password_hash
from ..passwords import why_not
from .. import access, db, line, phones, schema, store
from ..engine.lines import many
from ..ui import desk as d
from ..ui.html import el, j
from ..words import LICENSE, SOURCE, TITLE, VISIT, a as an, low, nice_day, short_day
from .connections import PIPES, looks, standing
from .growth import new
from .needs import stamp
from .rules import lead, route

BRANCHES, SOON, FAR = ("North", "South", "East", "West"), 30, 10          # SOON: the days ahead a license ending counts as coming up, the same as Team availability. FAR: a new end date more years out than this is a slip of the finger
JOBS = sorted((r for r in access.RULES if r not in ("Founder", "Part of FAITH")), key=lambda r: TITLE.get(r, r))
CARDS = [*LICENSE.values(), "Driver license", "Car insurance", "CPR card", "Background check", "Exclusion list check"]
LOOKED = ["The state's own lookup", "The card or the letter itself", "A copy they sent", "The company that runs the check"]
OFFICE = "Director of nursing,Quality lead,Compliance lead,Privacy officer,Finance lead,Billing lead,Human resources lead,Information systems lead".split(",")          # the jobs human resources doesn't hand out, the same list may_give() goes by
def who_can(role):
    """Who changes the sign-in of somebody with that job, the way may_give() decides it."""
    if role == "Founder": return "Nobody changes the founder's sign-in from a page."
    if {"complaints", "incidents"} & set(access.RULES.get(role, ())): return "Only the founder can change this, because this job opens private cases that the administrator's doesn't."
    return "Only the founder can change this." if role == "Administrator" else "The administrator can change this." if role in OFFICE else "Human resources or the administrator can change this."
ZONES = {"America/New_York": "Eastern", "America/Chicago": "Central", "America/Denver": "Mountain", "America/Phoenix": "Arizona", "America/Los_Angeles": "Pacific", "America/Anchorage": "Alaska", "Pacific/Honolulu": "Hawaii"}
DUTY = {"day": ("Calls and messages, 8 to 5", "Patient care manager"), "top": ("Nobody on call answers", "Director of nursing")}          # line.covered() goes by these two
WIDTH = {"all": "Everyone's", "branch": "Their branch", "mine": "Their patients"}
THINGS = [("Patients and addresses", "patients", None), ("Visits and the schedule", "visits", None), ("Notes and pages", "documents", "outside-request"), ("Doctor's orders", "orders", "outside-request"), ("Messages with patients", "conversation", "conversation"), ("Approvals from plans", "authorizations", "outside-request"), ("Claims and payments", "claims", "claim-work"),
          ("Complaints", "complaints", None), ("Staff records", "staff", None), ("Licenses and cards", "credentials", None), ("Ways in and out of FAITH", "connection", None), ("How a branch is set up", "agency-setting", None)]          # what somebody may see, and the record that's kept when a thing like it goes out
LETTERS = "abcdefghjkmnpqrstuvwxyz23456789"          # nothing that looks like something else when it's read out loud
one = lambda n, most=120: " ".join(request.form.get(n, "").split())[:most]
title = lambda r: TITLE.get(r, r)
folks = lambda n: f"{n} {'person' if n == 1 else 'people'}"
slug = lambda r: r.lower().replace(" ", "-")
wide = lambda r: not {"branch", "mine"} & set(access.RULES[r].values())
def first_password(): return "-".join("".join(secrets.choice(LETTERS) for _ in range(4)) for _ in range(4))
def a_day(t):
    try: return date.fromisoformat((t or "").strip())
    except ValueError: return None
@functools.lru_cache
def protections():
    with open(os.path.join(schema.ROOT, "registers", "PROTECTIONS.csv"), encoding="utf-8") as h: return list(csv.DictReader(h))
def plain(t): return re.sub(r"\s*\((?:(?:HH-|PRO-|CAP-)?[SDQO]?[A-Z]*\d+[A-Z-]*[ ,]*(?:and )?)+\)", "", t or "").strip()          # a register's own numbers mean nothing on a page
def print_of(x): return hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()[:16]
def setting(c, b): return store.get(c, "agency-setting", f"branch:{b}") or {}
def cards(c, who=None):
    """Every license and card on file, by person, the one that ends last for each kind."""
    out = {}
    for r in store.find(c, "credentials", **({"staff_id": who} if who else {})):
        b = dict(r["body"], key=r["key"]); x = out.setdefault(b["staff_id"], {}); k = b["credential"]; x[k] = max(x.get(k, b), b, key=lambda y: y.get("expires") or "")
    return out
def ends(x, today): return ("Ended", "red") if x["expires"] < today.isoformat() else ("Ends soon", "warn") if x["expires"] <= (today + timedelta(SOON)).isoformat() else ("Good", "mint")

def routes(app, k):
    KEEPS = {"Founder", "Administrator", "Human resources lead"}; SEES = KEEPS | {"Information systems lead", "Director of nursing", "Compliance lead", "Branch manager", "Patient care manager"}
    mine = lambda: None if g.me["branch"] in (None, "", "All") else g.me["branch"]
    you = lambda who: who in (g.me["person_id"], g.me["signed_in"])
    where = lambda r, b: title(r) if b in (None, "", "All") else f"{title(r)}, {b}"
    def person(c, who):
        p = c.execute("select person_id, name, role, branch, login, active, first_until, first_until <= now() late, password_hash is not null has_password from person where person_id = %s and kind = 'person' and person_id <> 'CODY' and on_file(person_id)", (who,)).fetchone(); return p if p and mine() in (None, p["branch"]) else None
    def sign_in_state(p):
        if not p["active"]: return d.tag("Off", "red")
        if not p["login"] or not p["has_password"]: return d.tag("No password", "warn")
        if p["late"]: return d.tag("Expired", "warn")
        return d.tag("First password", "warn") if p["first_until"] else d.tag("On", "mint")
    def tell(who, kind, words, key):
        """One line inside FAITH to whoever has to do something next."""
        with line.as_line(k.s, g.me["signed_in"]) as f: line.tell(f, key, who, kind, words, None, "They hand it out")
    def first_of(c, role, b, but=None): r = c.execute("select person_id id, name from person where kind = 'person' and active and role = %s and person_id is distinct from %s order by branch is distinct from %s, person_id limit 1", (role, but, b)).fetchone(); return r
    def tried(f, what, who=None):
        """Runs one change. The database says no in plain words, and that's what the person reads."""
        try:
            with k.seen() as c:
                if request.path.startswith("/admin/people/"):
                    # A job change, a replacement password and a departure must see one
                    # another's results, including a change to the administrator's own job.
                    c.execute("select pg_advisory_xact_lock(hashtext('people'))")
                    current = c.execute("""select 1 from session x join person p on p.person_id = coalesce(x.acts_as, x.person_id)
                        join person r on r.person_id = x.person_id
                        where x.token_hash = %s and x.ends > clock_timestamp() and not x.locked and r.active and r.first_until is null
                        and p.active and p.person_id = %s and p.role = %s and p.branch is not distinct from %s""",
                        (g.me["token_hash"], g.me["person_id"], g.me["role"], g.me["branch"])).fetchone()
                    if not current: return k.refuse(what)
                return f(c)
        except psycopg.errors.RaiseException as e: return k.back(str(e).splitlines()[0].rstrip(".") + ". Nothing was changed.", again=True)
        except psycopg.errors.InsufficientPrivilege: return k.back("Somebody else has to do that one. Nobody keeps their own record." if who and you(who) else "Your job doesn't include that. Nothing was changed.", again=True)

    # ---- PPL and PSN. Everybody who works here, their licenses and their sign-ins

    @new(k, app, "PPL", "/admin/people", [], "People", "Who works here, whose license is ending, and whose sign-in is on.", "A job decides what somebody may see. Nobody does their own license or their own sign-in.", area="Administration", role="Human resources lead")
    def people():
        q = request.args; b = mine() or (q.get("branch") if q.get("branch") in BRANCHES else ""); has = k.may("credentials"); shows = ("cards", "all", "off") if has else ("all", "off"); show = q.get("show") if q.get("show") in shows else shows[0]; only = q.get("only") if q.get("only") in ("work", "ended", "soon") else ""; find = " ".join(q.get("q", "").split())[:60]
        with k.seen() as c:
            today = k.now(c).date(); folk = {r["person_id"]: r for r in c.execute("select person_id, name, role, branch, login, active, first_until, first_until <= now() late, password_hash is not null has_password from person where kind = 'person' and person_id <> 'CODY' and (%s = '' or branch = %s) and on_file(person_id) order by name", (b, b))}; held = cards(c) if has else {}; k.note(c, "read", "People", branch=b or None)
            jobs = c.execute("select role from access_rule group by 1 having may_give(role)").fetchall() if g.me["role"] in KEEPS else []
        here = [p for p in folk.values() if p["active"]]; left = [p for p in folk.values() if not p["active"]]; due = sorted(((x, folk[i]) for i, l in held.items() if i in folk and folk[i]["active"] for x in l.values() if ends(x, today)[0] != "Good"), key=lambda y: (y[0]["credential"] != LICENSE.get(y[1]["role"]), y[0]["expires"], y[1]["name"])); gone = [y for y in due if ends(y[0], today)[0] == "Ended"]
        work = [y for y in gone if y[0]["credential"] == LICENSE.get(y[1]["role"])]; Q = lambda **n: "/admin/people?" + urlencode({x: v for x, v in {"show": show, "only": only if show == "cards" else "", "branch": b if not mine() else "", "q": find, **n}.items() if v}); fits = lambda p: all(w in f"{p['name']} {title(p['role'])} {p['branch']}".lower() for w in find.lower().split())
        url = lambda p: f"/admin/people/{p['person_id']}"
        if show == "cards": l = [y for y in {"work": work, "ended": gone, "soon": [y for y in due if y not in gone]}.get(only, due) if fits(y[1])]; body = d.table(["Who", "What", "Ends", "Where it stands", ""], [d.R(d.sub(p["name"], where(p["role"], p["branch"])), d.sub(x["credential"], "Can't be sent on a visit" if ends(x, today)[0] == "Ended" and x["credential"] == LICENSE.get(p["role"]) else ""), nice_day(x["expires"]), d.tag(*ends(x, today)), d.btn("Write down a renewal" if k.may_write("credentials") else "Open", url(p) + f"#{x['key']}")) for x, p in l], empty="Nothing has ended, and nothing ends in the next 30 days.", stacks=True)
        else: l = [p for p in (here if show == "all" else left) if fits(p)]; body = d.table(["Who", "Job", "Branch", "Sign-in", ""], [d.R(el("b", p["name"]), title(p["role"]), p["branch"] or "All", sign_in_state(p), d.btn("Open", url(p))) for p in l], empty="Nobody here.", stacks=True)
        top = d.stats(("Work here", str(len(here)), b + " branch" if b else "Every branch", "cyan", Q(show="all", only="", q="")), *([("Can't be sent", str(len(work)), "Their license ended", "red" if work else "mint", Q(show="cards", only="work", q="")), ("Cards ended", str(len(gone)), "Every license, check and card", "warn" if gone else "mint", Q(show="cards", only="ended", q="")), (f"End in {SOON} days", str(len(due) - len(gone)), "The next ones to ask for", "", Q(show="cards", only="soon", q=""))] if has else []), ("Sign-ins off", str(len(left)), "They left, or somebody turned it off", "", Q(show="off", q="")))
        tabs = d.wrap("flex", *[d.btn(t, Q(show=s, only="", q=""), "primary" if show == s else "") for s, t in (("cards", "Licenses and cards"), ("all", "Everybody"), ("off", "Sign-in off")) if s in shows], *([d.btn(x or "All branches", Q(branch=x), "primary" if (b or "") == x else "") for x in ("", *BRANCHES)] if not mine() else []))
        look = el("form", d.hidden(show=show, only=only or None, branch=b if not mine() else None), d.wrap("flex", d.wrap("personSearch", d.icon("search", 22), el("input", type="search", name="q", value=find, placeholder="Name or job", aria_label="Name or job")), el("button", "Find", cls="btn", type="submit")), method="get", action="/admin/people")
        start = d.dialog("start", "Somebody new starts", d.form("/admin/people/start", d.grid(2, d.say("first", "First name", need=True), d.say("last", "Last name", need=True)), d.grid(2, d.say("role", "Their job", options=[("", "Choose")] + [(r, title(r)) for r in JOBS if r in {x["role"] for x in jobs}], need=True), d.say("branch", "Branch", options=[("", "Choose"), *BRANCHES], value=b, hint="Leave it for a job that covers the whole agency")), d.say("languages", "Languages they speak", value="English"),
            d.note("Nurses, therapists, social workers and aides", "They can't be sent anywhere until their license or registry is on file, so it goes in now."), d.grid(2, d.say("number", "License or registry number"), d.say("expires", "The day it ends", "date")), d.say("looked", "What you looked at", options=[("", "Choose")] + LOOKED), save="Start them")) if jobs else ""
        return k.desk("PPL", d.wrap("stack", top, look, tabs, d.flush({"cards": {"work": "Licenses that ended, so nobody can send them", "ended": "Licenses, checks and cards that ended", "soon": "Licenses, checks and cards that end in 30 days"}.get(only, "Licenses, checks and cards that need somebody"), "all": "Everybody who works here", "off": "Sign-ins that are off"}[show], body, many(len(l), "row"))), actions=[d.btn("Somebody new starts", open="start", tone="primary")] if start else [], dialogs=[start])

    def once_only(who, name, pw, why):
        """The one time a first password shows. It isn't kept anywhere, so opening the page again can't bring it back."""
        # The receipt can point back to the staff page but must not contain the password.
        g.completed_at = f"/admin/people/{who}"
        g.said = "If you missed the first password, make a new one."
        return k.desk("PSN", d.cols(1.52, 1, d.panel("Hand this over now", d.stack(d.txt(why, ""), d.well(d.grid(2, d.field("Sign-in name", el("b", who.lower())), d.field("First password", el("b", pw, cls="firstword")))), d.note("This shows once", "FAITH keeps no copy anybody can read. If it's lost, make another one.", "warn"), d.btn(f"Open {name.split()[0]}'s page", f"/admin/people/{who}", "primary"))),
            d.panel("What happens next", d.stack(d.txt("They sign in with it once and pick their own. Nothing else opens until they do."), d.txt("It stops working in 7 days.")))), title=name, tabset=False)

    @k.change("/admin/people/start", only=KEEPS, writes=["staff", "credentials"])
    def start():
        if r := k.sure("/admin/people"): return r
        f = request.form; first, last, role, b, once = one("first", 40), one("last", 40), f.get("role", ""), f.get("branch", ""), one("once", 20); day = a_day(f.get("expires")); need = LICENSE.get(role)
        if not first or not last or role not in JOBS: return k.back("Their name and their job both have to be there. Nothing was saved.", again=True)
        if wide(role): b = "All"
        elif b not in BRANCHES: return k.back(f"{an(title(role)).capitalize()} works in one branch. Pick it.", again=True)
        def go(c):
            had = store.find(c, "staff", once=once) if once else []
            if had: return k.back("They're already started. A first password shows only once, so make another one if you need it.", to=f"/admin/people/{had[0]['key']}")
            now = k.now(c); today = now.date()
            if need and (not one("number", 40) or not day or f.get("looked") not in LOOKED): return k.back(f"{an(title(role)).capitalize()} needs {an(low(need))} on file first: its number, the day it ends and what you looked at.", again=True)
            if need and not today <= day <= today.replace(year=today.year + FAR, day=min(today.day, 28)): return k.back("That end date can't be right. Look at it again.", again=True)
            pw = first_password(); who = c.execute("select start_person(%s, %s, %s, %s) k", (f"{first} {last}", role, b, generate_password_hash(pw))).fetchone()["k"]; me = dict(by=g.me["person_id"], by_name=g.me["name"], at=now.isoformat(timespec="minutes"))
            store.put(c, "staff", who, dict(staff_id=who, first=first, last=last, role=role, branch=b, hired=today.isoformat(), kind="Field" if need else "Office", languages=one("languages", 80) or "English", skills="", territory="", once=once, made_up=True, moves=[dict(me, did="Started", role=role, branch=b)]), branch=b, why="Somebody new started")
            if need: store.put(c, "credentials", None, dict(staff_id=who, credential=need, number=one("number", 40), expires=day.isoformat(), result="Clear", last_checked=today.isoformat(), looked_at=f["looked"], checked_by=me), branch=b, why="A license on file")
            k.note(c, "changed", "Somebody new started", who=who, job=role, branch=b); return once_only(who, f"{first} {last}", pw, f"{first} starts as {an(low(title(role)))}{'' if b == 'All' else f' in {b}'}. What {first} can see comes with that job.")
        return tried(go, "People")

    @new(k, app, "PSN", "/admin/people/<who>", [], "One person", "One person's job, licenses, sign-in and what they still have.", "A job decides what somebody may see. Nothing they had moves by itself.", area="Administration", role="Human resources lead")
    def one_person(who):
        with k.seen() as c:
            p = person(c, who)
            if not p: return k.refuse("Somebody's staff record", code=404)
            now = k.now(c); today = now.date(); b = store.get(c, "staff", who) if k.may("staff") else None; held = cards(c, who).get(who, {}) if k.may("credentials") else {}; still = c.execute("select * from still_has(%s) order by kind, day, at", (who,)).fetchall()
            may = c.execute("select may_give(%s) y", (p["role"],)).fetchone()["y"] and not you(who); jobs = [r["role"] for r in c.execute("select role from access_rule group by 1 having may_give(role)").fetchall()]; on = c.execute("select device, last_used from session where person_id = %s and ends > now() order by last_used desc", (who,)).fetchall()
            opens = {(r["source"], r["w"]): r["scope"] for r in c.execute("select source, scope, false w from access_rule where role = %s union all select source, scope, true from write_rule where role = %s", (p["role"], p["role"]))}; names = heads(c, {r["patient"] for r in still if r["patient"]}); past = store.history(c, "credentials", request.args.get("card")) if request.args.get("card") and k.may("credentials") else []
            k.note(c, "read", "One person", who=who)
        first = p["name"].split()[0]; url = f"/admin/people/{who}"; dialogs = []; own = you(who); write = k.may_write("credentials") and not own; need = LICENSE.get(p["role"]); need_ = held.get(need); order = sorted(held.values(), key=lambda x: (x["credential"] != need, x["expires"]))
        looks = lambda x=None: j(d.say("found", "What did you find?", options=[("good", "It's good, with a new end date"), ("ended", "It ended early, or was taken away")]) if x else "", d.grid(2, d.say("expires", "The day it ends", "date", need=True), d.say("number", "Its number", value=(x or {}).get("number"), need=True)), d.say("looked", "What did you look at?", options=[("", "Choose")] + LOOKED, need=True))
        for x in order: write and dialogs.append(d.dialog("r-" + x["key"], x["credential"], d.form(url + "/card", d.txt(f"On file: ends {nice_day(x['expires'])}, last looked at {short_day(x['last_checked'])}."), looks(x), save="Write it down", card=x["key"])))
        if write: dialogs.append(d.dialog("another", "Something that isn't on file yet", d.form(url + "/card", d.say("kind", "What is it?", options=[("", "Choose")] + [x for x in CARDS if x not in held], value=need if need and need not in held else "", need=True), looks(), save="Put it on file")))
        proof = lambda x: d.sub(f"{short_day(x['last_checked'])}{', ' + x['checked_by']['by_name'] if x.get('checked_by') else ''}", x.get("looked_at") or "From the agency's own records")
        shelf = d.flush("Licenses, checks and cards", d.table(["What", "Number", "Ends", "Last looked at", ""], [d.R(d.sub(x["credential"], "The one their job needs" if x["credential"] == need else ""), x["number"], j(nice_day(x["expires"]) + " ", d.tag(*ends(x, today))), proof(x), d.wrap("flex", d.btn("It was renewed", open="r-" + x["key"]) if write else "", d.btn("History", f"{url}?card={x['key']}#history")), id=x["key"]) for x in order], empty="Nothing is on file for them.", stacks=True), d.btn("Add one", open="another") if write else "") if k.may("credentials") else ""
        said = d.panel("What was written down", d.stack(*[d.sub(f"{short_day(str(h['known_at'])[:10])}: ends {short_day(h['body']['expires'])}", f"{h['body'].get('looked_at') or 'Came from the agency’s own records'}{', by ' + h['name'] if h['body'].get('looked_at') else ''}") for h in reversed(past) if h["body"].get("expires")]), id="history") if past else ""
        warn = d.note(f"{first} can't be sent on a visit", f"The {low(need)} on file ended {short_day(need_['expires'])}. {'Write the new one down below' if write else 'Human resources writes the new one down'}, and scheduling sees it the same minute." if need_ else f"There's no {low(need)} on file.", "red") if need and p["active"] and k.may("credentials") and (not need_ or need_["expires"] < today.isoformat()) else ""
        what = {"visit": ("Visits ahead", "Scheduling finds somebody for each one"), "offer": ("Visits offered to them", "Scheduling takes the offer back"), "job": ("Jobs they said they'd do", "The care manager hands each one out"), "night": ("Nights on call", "The branch manager puts somebody else on the list"), "emergency": ("An emergency they have", "Somebody has to take it now"), "private case": ("Private cases", "Compliance hands these over in person")}
        def go_to(r): return r["key"] and {"visit": "/operations/coverage?" + urlencode({"for": r["key"]}) if k.may_open("OP06") else None, "job": f"/workflows/runs/{r['key']}" if k.may_open("WF05") else None, "offer": "/operations/schedule" if k.may_open("OP05") else None}.get(r["kind"])
        lines = [d.R(d.sub(names.get(r["patient"]) or (what[r["kind"]][0] if r["kind"] == "night" else "A patient"), (VISIT.get(r["what"], r["what"] or "") if r["kind"] in ("visit", "offer") else r["what"] or "") or "Your job doesn't open this one"), what[r["kind"]][0], (short_day(r["day"]) if r["day"] else "No day"), r["branch"] or "", d.btn("Find somebody" if r["kind"] == "visit" else "Open", go_to(r)) if go_to(r) else d.txt(what[r["kind"]][1])) for r in still]; count = Counter(r["kind"] for r in still)
        left = d.flush(f"What {first} still has", j(d.wrap("pbody", d.note("Nothing here moves by itself" if not p["active"] else f"If {first} leaves or changes jobs", ". ".join(f"{what[x][0]}: {n}. {what[x][1]}" for x, n in count.items()) + ".", "warn" if not p["active"] else "cyan")), d.table(["Who it's for", "What", "When", "Branch", ""], lines, stacks=True)), many(len(still), "thing"), id="still") if still else d.panel(f"What {first} still has", d.txt("Nothing. No visits ahead, no open jobs and no nights on call." if g.me["role"] in SEES else ""), id="still")
        sees = d.flush("What this job opens", d.table(["Records", "May read", "May add to"], [[t, d.tag(WIDTH[opens[s, False]], "mint" if opens[s, False] == "all" else "cyan") if (s, False) in opens else d.tag("No", "mute"), d.tag(WIDTH[opens[s, True]], "cyan") if (s, True) in opens else d.tag("No", "mute")] for t, s, _ in THINGS], stacks=True), d.txt(title(p["role"])))
        moves = d.panel("Since they started", d.stack(*[d.sub(f"{short_day(m['at'][:10])}: {m['did'].lower()}{' as ' + low(where(m['role'], m['branch'])) if m.get('role') else ''}", f"Written down by {m['by_name']}") for m in reversed((b or {}).get("moves") or [])] or [d.txt(f"Hired {nice_day(b['hired'])}. Nothing has changed since FAITH came in." if b.get("hired") else "Nobody wrote down the day they were hired. Nothing has changed since they were added.")])) if b else ""
        if may and g.me["role"] in KEEPS and p["active"]:
            dialogs.append(d.dialog("job", f"{first} changes jobs or branch", d.form(url + "/job", d.txt(f"Now: {where(p['role'], p['branch'])}. What {first} can see changes the moment you save."), d.grid(2, d.say("role", "The job", options=[(r, title(r)) for r in JOBS if r in jobs], value=p["role"]), d.say("branch", "Branch", options=[("All", "The whole agency"), *BRANCHES], value=p["branch"] or "All")), d.txt("A new job that takes a license needs that license on file first. The patients they've already seen stay open to a nurse or therapist who moves branch, because their notes are there."), save="Save the change")))
            dialogs.append(d.dialog("leave", f"{first} is leaving", d.form(url + "/leave", d.txt(f"Today is the last day. {first}'s sign-in stops the moment you save, on every phone and computer."), d.note(f"{many(len(still), 'thing')} would need somebody" if still else "Nothing is left open", "FAITH lists them and tells the people who hand them out. It moves none of them." if still else "", "warn" if still else "mint"), save=f"{first} has left", tone="danger", ask=f"{first}'s sign-in stops now. Go on?")))
        login = d.panel("Sign-in", d.stack(d.rows([("Sign-in name", el("b", p["login"] or "None until they get a first password")), ("Signed in now", many(len(on), "place") if on else "Nowhere")]), *[d.txt(f"{s['device'] or 'A computer'}, last used {s['last_used']:%b} {s['last_used'].day}") for s in on[:4]], d.note("Waiting on them", "The first password ran out. Make a new one." if p["late"] else "They have a first password and haven't picked their own yet.", "warn") if p["first_until"] and p["active"] else "",
            d.wrap("flex", (d.do("Turn it off", url + "/off", "danger", ask=f"{first} is signed out everywhere, now. Go on?") if p["active"] and (may or g.me["role"] == "Information systems lead" and p["role"] != "Administrator") and not own else ""), d.do("Turn it on", url + "/on") if may and not p["active"] and g.me["role"] in KEEPS else "", d.do("New first password", url + "/password", ask=f"{first}'s old password stops working, and they're signed out everywhere. Go on?") if may and p["active"] and g.me["role"] in KEEPS else ""),
            d.txt("This is yours, so somebody else has to change it.") if own else "" if may or g.me["role"] == "Information systems lead" else d.txt(who_can(p["role"]))), sign_in_state(p))
        job = d.panel("Job", d.stack(d.rows([("Job", title(p["role"])), ("Branch", p["branch"] or "All"), ("Hired", (nice_day(b["hired"]) if b.get("hired") else "Not written down") if b else "Your job doesn't open this")] + ([("Left", nice_day(b["left_on"]))] if b and b.get("left_on") else [])), d.wrap("flex", d.btn("Change job or branch", open="job"), d.btn("They're leaving", open="leave", tone="danger")) if may and g.me["role"] in KEEPS and p["active"] else ""))
        return k.desk("PSN", d.cols(1.65, 1, j(warn, left if not p["active"] else "", shelf, left if p["active"] else "", sees), j(job, login, moves, said)), title=p["name"], actions=[d.btn("Everybody", "/admin/people")], dialogs=dialogs, tabset=False)
    def heads(c, pids): return {r["patient_id"]: r["n"] for r in c.execute("select patient_id, (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients' and patient_id = any(%s)", (list(pids),))}

    for x in ("PPL", "PSN"): k.live.made[x]["only"] = SEES
    @k.change("/admin/people/<who>/card", writes="credentials")
    def write_a_card(who):
        f = request.form; day = a_day(f.get("expires")); early = f.get("found") == "ended"
        if f.get("looked") not in LOOKED: return k.back("Say what you looked at. Nothing was saved.", again=True)
        def go(c):
            p = person(c, who); x = store.get(c, "credentials", f.get("card", "")) if f.get("card") else None; now = k.now(c); today = now.date()
            if not p or f.get("card") and (not x or x["staff_id"] != who): return k.refuse("A license", code=404)
            kind = x["credential"] if x else f.get("kind"); first = p["name"].split()[0]
            if kind not in CARDS: return k.back("Say what it is. Nothing was saved.", again=True)
            if not day or not one("number", 40): return k.back("Its number and the day it ends both have to be there. Nothing was saved.", again=True)
            if early and not x: return k.back("That isn't on file, so there's nothing to end.", again=True)
            if early and day > today: return k.back("If it hasn't ended yet, it's still good. Come back that day.", again=True)
            if not early and day < today: return k.back("That day has passed, so it wouldn't count. Look at the date again.", again=True)
            if not early and x and day <= date.fromisoformat(x["expires"]): return k.back(f"The one on file already ends {nice_day(x['expires'])}. A renewal ends after that.", again=True)
            if not early and day.year > today.year + FAR: return k.back(f"That's more than {FAR} years away. Look at the date again.", again=True)
            store.put(c, "credentials", f.get("card") or None, dict(staff_id=who, credential=kind, number=one("number", 40), expires=day.isoformat(), result="Ended early" if early else "Clear", last_checked=today.isoformat(), looked_at=f["looked"], checked_by=dict(by=g.me["person_id"], by_name=g.me["name"], at=now.isoformat(timespec="minutes"))), branch=p["branch"], why="A license or card, looked at"); k.note(c, "changed", "A license or card", who=who, kind=kind, ends=day.isoformat())
            return k.back(f"Written down. {first} can't be sent from {short_day(day.isoformat())} on." if early and kind == LICENSE.get(p["role"]) else f"Written down. {first} can be sent on visits through {nice_day(day.isoformat())}." if kind == LICENSE.get(p["role"]) else f"Written down. It ends {nice_day(day.isoformat())}.", to=f"/admin/people/{who}")
        return tried(go, "A license", who)

    @k.change("/admin/people/<who>/job", only=KEEPS, writes="staff")
    def change_a_job(who):
        if r := k.sure(f"/admin/people/{who}"): return r
        role, b = request.form.get("role", ""), request.form.get("branch", "")
        def go(c):
            p = person(c, who); s = p and store.get(c, "staff", who)
            if not p or not s: return k.refuse("Somebody's staff record", code=404)
            if role not in JOBS: return k.back("Pick the job. Nothing was changed.", again=True)
            if wide(role): to = "All"
            elif b in BRANCHES: to = b
            else: return k.back(f"{an(title(role)).capitalize()} works in one branch. Pick it.", again=True)
            if (role, to) == (p["role"], p["branch"]): return k.back("That's what they do now. Nothing was changed.", again=True)
            now = k.now(c); c.execute("select change_person(%s, %s, %s)", (who, role, to)); move = dict(by=g.me["person_id"], by_name=g.me["name"], at=now.isoformat(timespec="minutes"), did="Changed", role=role, branch=to, was=dict(role=p["role"], branch=p["branch"])); why = "Changed jobs or branch"
            store.put(c, "staff", who, dict(s, role=role, branch=to, kind="Field" if role in LICENSE else "Office", moves=(s.get("moves") or []) + [move]), branch=to, why=why)
            if to != p["branch"]:          # their own records go with them, so the manager they have now can read them. The old branch keeps what it had
                for src, l in (("credentials", store.find(c, "credentials", staff_id=who)), ("time-off", [r for r in store.find(c, "time-off", staff_id=who) if r["body"]["to"] >= now.date().isoformat()])):
                    for r in l: store.put(c, src, r["key"], r["body"], branch=to, why=why)
            still = c.execute("select kind, branch from still_has(%s)", (who,)).fetchall(); k.note(c, "changed", "A job", who=who, job=role, branch=to, was=p["role"]); at = f"{now:%Y%m%dT%H%M}"
            asks = hand_out(c, p, still, at, f"{p['name']} is {an(low(title(role)))}{'' if to == 'All' else ' in ' + to} now")
            return (p, asks)
        got = tried(go, "People")
        if not isinstance(got, tuple): return got
        p, asks = got; [tell(*x) for x in asks]; return k.back(f"Saved. {p['name'].split()[0]} sees what that job sees from now on." + (" Look at what's still in the old job, below. FAITH moved none of it." if asks else ""), to=f"/admin/people/{who}")

    def hand_out(c, p, still, at, why):
        """Who hears about it, and what each of them has to hand out. Nothing is moved here."""
        n = Counter({"visit": "Scheduler", "offer": "Scheduler", "job": "Patient care manager", "emergency": "Patient care manager", "night": "Branch manager", "private case": "Compliance lead"}[r["kind"]] for r in still); out = []
        word = {"Scheduler": "visit", "Patient care manager": "open job", "Branch manager": "night on call", "Compliance lead": "private case"}
        for role, m in n.items():
            to = first_of(c, role, p["branch"], p["person_id"]); out += [(to["id"], "Work that needs somebody", f"{why}. {many(m, word[role])} still {'has' if m == 1 else 'have'} {p['name'].split()[0]}'s name on {'it' if m == 1 else 'them'}. You hand {'it' if m == 1 else 'them'} out.", f"LEFT-{p['person_id']}-{at}-{role[:3]}")] if to else []
        return out

    @k.change("/admin/people/<who>/leave", only=KEEPS, writes="staff")
    def somebody_leaves(who):
        if r := k.sure(f"/admin/people/{who}"): return r
        def go(c):
            p = person(c, who); s = p and store.get(c, "staff", who)
            if not p or not s: return k.refuse("Somebody's staff record", code=404)
            now = k.now(c); still = c.execute("select kind, branch from still_has(%s)", (who,)).fetchall(); n = c.execute("select sign_in_off(%s) n", (who,)).fetchone()["n"]
            store.put(c, "staff", who, dict(staff_id=who, left_on=now.date().isoformat(), moves=(s.get("moves") or []) + [dict(by=g.me["person_id"], by_name=g.me["name"], at=now.isoformat(timespec="minutes"), did="Left")]), branch=p["branch"], why="Somebody left"); k.note(c, "changed", "Somebody left", who=who, signed_out=n, still=len(still)); return p, hand_out(c, p, still, f"{now:%Y%m%dT%H%M}", f"{p['name']} doesn't work here now"), len(still)
        got = tried(go, "People")
        if not isinstance(got, tuple): return got
        p, asks, n = got; [tell(*x) for x in asks]; first = p["name"].split()[0]
        return k.back(f"{first}'s sign-in is off. " + (f"{many(n, 'thing')} still {'needs' if n == 1 else 'need'} somebody, and they're listed here. The people who hand them out were told." if n else "Nothing was left open."), to=f"/admin/people/{who}")

    @k.change("/admin/people/<who>/off", only=KEEPS | {"Information systems lead"})
    def turn_off(who):
        def go(c):
            if not person(c, who): return k.refuse("A sign-in", code=404)
            n = c.execute("select sign_in_off(%s) n", (who,)).fetchone()["n"]; k.note(c, "changed", "Turned a sign-in off", who=who, signed_out=n); return k.back(f"Off. {'Nobody was signed in with it' if not n else 'Signed out of ' + many(n, 'place')}.", to=f"/admin/people/{who}")
        return tried(go, "A sign-in", who)
    def issue_first(c, p):
        who = p["person_id"]
        pw = first_password()
        c.execute("select first_password(%s, %s)", (who, generate_password_hash(pw)))
        k.note(c, "changed", "A new first password", who=who)
        tells = []
        if p["has_password"] and not p["first_until"]:
            # Whoever makes one could sign in first. Tell both people who look after privacy.
            for role in ("Compliance lead", "Privacy officer"):
                to = first_of(c, role, None, who)
                if to and not you(to["id"]):
                    tells.append((to["id"], "A password was replaced", f"{g.me['name']} made a new first password for {p['name']}, {title(p['role'])}. If {p['name'].split()[0]} didn't ask for it, call them and look at the log.", f"PASS-{who}-{k.now(c):%Y%m%dT%H%M}-{role[:3]}"))
        return once_only(who, p["name"], pw, f"{p['name'].split()[0]}'s old password doesn't work now, and they're signed out everywhere."), tells

    def change_access(go, who):
        result = tried(go, "A sign-in", who)
        if not isinstance(result, tuple): return result
        page, tells = result
        try:
            for message in tells: tell(*message)
        except psycopg.errors.InsufficientPrivilege: pass  # An export blocks messages. The log still records the reset.
        return page

    @k.change("/admin/people/<who>/on", only=KEEPS, writes="staff")
    def turn_on(who):
        if r := k.sure(f"/admin/people/{who}"): return r
        def go(c):
            p = person(c, who)
            if not p: return k.refuse("A sign-in", code=404)
            if p["active"]: return k.back("That sign-in is already on.", to=f"/admin/people/{who}")
            s = store.get(c, "staff", who)
            c.execute("select sign_in_on(%s)", (who,))
            now = k.now(c)
            if s and s.get("left_on"): store.put(c, "staff", who, dict(staff_id=who, left_on=None, moves=(s.get("moves") or []) + [dict(by=g.me["person_id"], by_name=g.me["name"], at=now.isoformat(timespec="minutes"), did="Came back")]), branch=p["branch"], why="Somebody came back")
            k.note(c, "changed", "Turned a sign-in on", who=who)
            # Only an unhosted practice copy can reuse an established practice password.
            if k.s.get("shape") or p["first_until"] or not p["has_password"]: return issue_first(c, p)
            return k.back("On. Their old password works again, so make a new first one if you're not sure who has it.", to=f"/admin/people/{who}")
        return change_access(go, who)

    @k.change("/admin/people/<who>/password", only=KEEPS)
    def new_first_password(who):
        if r := k.sure(f"/admin/people/{who}"): return r
        def go(c):
            p = person(c, who)
            if not p: return k.refuse("A sign-in", code=404)
            return issue_first(c, p)
        return change_access(go, who)

    def pick(to, why, wrong, **kept):
        return k.cover("AC01", "Pick your own password", "FAITH Home Health", d.stack(d.txt(why, "muted"), d.note(wrong, "", "warn") if wrong else "", el("form", d.hidden(**kept), d.stack(d.say("password", "New password", "password", autocomplete="new-password", need=True, minlength=12, hint="At least 12 characters"), d.say("again", "The same one again", "password", autocomplete="new-password", need=True), el("button", "Use this one", cls="btn primary")), method="post", action=to)), code=400 if wrong else 200)

    def finish_setup(p, pw, session=None):
        # Never issue a session on a stale check. The old password and deadline
        # must still match when the row is written, including after a lock wait.
        replacement = generate_password_hash(pw)
        with db.connect(k.s, "owner") as c:
            if not c.execute("""select 1 from person where person_id = %s and active
                                and password_hash = %s for update""", (p["person_id"], p["password_hash"])).fetchone():
                return None
            if session and not c.execute("""select 1 from session where token_hash = %s and person_id = %s
                                             and ends > clock_timestamp() and not locked for update""",
                                         (session, p["person_id"])).fetchone():
                return None
            if not c.execute("""update person set password_hash = %s, first_until = null
                                where person_id = %s and first_until > clock_timestamp() returning person_id""",
                             (replacement, p["person_id"])).fetchone():
                return None
            c.execute("delete from session where person_id = %s", (p["person_id"],))
            db.log(c, p["person_id"], "changed", "Picked their own password")
            return k.signed_in(c, p)

    @app.route("/first-password", methods=["GET", "POST"], endpoint="first_password")
    def pick_your_own():
        """The only page a first password opens."""
        if not g.me["first_password"]: return redirect("/")
        wrong = None
        if request.method == "POST":
            pw, again = request.form.get("password", ""), request.form.get("again", "")
            with db.connect(k.s) as c: p = c.execute("select person_id, login, name, password_hash from person where person_id = %s", (g.me["signed_in"],)).fetchone()
            wrong = why_not(p, pw, again)
            if not wrong:
                return finish_setup(p, pw, g.me["token_hash"]) or redirect("/sign-in")
        return pick("/first-password", "Somebody at the office has seen the one you just used, so it only opens this page.", wrong, csrf=g.me["csrf"])

    app.open_to_all.add("start_here")
    @app.route("/start", methods=["GET", "POST"], endpoint="start_here")
    def start_here():
        """A link with somebody's first password in it, so there's nothing to copy. Opening it changes nothing, because a mail program may open it before they do. It's checked the way a sign-in is, five wrong tries and all, and it's no good once they've picked their own."""
        who, key = (request.values.get(x, "") for x in ("who", "key")); wrong = None
        with db.connect(k.s) as c: p, no = k.matches(c, who.strip().lower()[:60], key)
        if not p or not p["first_until"]:
            return k.cover("AC01", "This link doesn't work any more", "FAITH Home Health", d.stack(d.txt(no if p is None and no and "That didn't match" not in no else "It works once, and for 7 days. If you already picked your password, sign in with it. If you didn't, ask whoever sent it for a new one.", "muted"), d.btn("Sign in", "/sign-in", "primary")), code=410)
        if request.method == "POST":
            pw = request.form.get("password", ""); wrong = why_not(p, pw, request.form.get("again", ""))
            if not wrong:
                return finish_setup(p, pw) or k.cover("AC01", "This link doesn't work any more", "FAITH Home Health", d.btn("Sign in", "/sign-in"), code=410)
        return pick("/start", f"Your sign-in name is {p['login']}. Pick a password only you know.", wrong, who=who, key=key)

    # ---- AD01. How a branch is set up, and who the patient line goes to

    FIT = {"day": ("Patient care manager", "Branch manager"), "top": ("Director of nursing", "Administrator", "Branch manager", "Patient care manager")}
    def named(c, b): return c.execute("select chain(%s) x", (b,)).fetchone()["x"] or {}
    def fits(c, b, x): return c.execute("select person_id id, name, role from person where active and kind = 'person' and role = any(%s) and branch in (%s, 'All') order by array_position(%s, role), person_id", (list(FIT[x]), b, list(FIT[x]))).fetchall()
    def holders(c, b, x):
        """[first, backup] and whether somebody picked them. When nobody has, these are the ones FAITH falls back on."""
        own = named(c, b).get(x); N = {r["person_id"]: r for r in c.execute("select person_id, name, role, active from person where person_id = any(%s)", ([v for v in (own or {}).values() if v],))}
        if own: return [N.get(own.get(y)) for y in ("first", "backup")], True
        l = [dict(person_id=r["id"], name=r["name"], role=r["role"], active=True) for r in fits(c, b, x) if r["role"] == DUTY[x][1]]; return (l + [None, None])[:2], False

    @k.screen("AD01", needs=["agency-setting", "branches"])
    def organization():
        a = request.args; b = a.get("branch") if a.get("branch") in BRANCHES else mine() or "North"; view = a.get("view"); url = f"/admin/organization?branch={b}"; may = k.may_write("agency-setting")
        with k.seen() as c:
            now = k.now(c); s = setting(c, b); all_ = {x: setting(c, x) for x in BRANCHES}; towns = {r["key"]: r["body"] for r in store.find(c, "branches")}; duties = {x: holders(c, b, x) for x in DUTY}; night = line.covered(c, b, now.replace(hour=20)); P = standing(c, now); late = {r["staff_id"]: r["expires"] for r in c.execute("select * from lapsed(%s)", (now.date().isoformat(),))}; pick = {x: fits(c, b, x) for x in DUTY}
            folk = c.execute("select role, branch, count(*) n from person where active and kind = 'person' and person_id <> 'CODY' group by 1, 2").fetchall(); hist = sorted([dict(h, what="How it's set up") for h in store.history(c, "agency-setting", f"branch:{b}")] + [dict(h, what="Who has the line") for h in store.history(c, "agency-setting", f"chain:{b}")], key=lambda h: h["part_id"], reverse=True); N = k.names(c); k.note(c, "read", "Organization settings", branch=b)
        staff = [r for r in folk if r["branch"] == b]; does = [title(r["role"]) for r in staff if r["role"] in LICENSE]; zone = lambda z: f"{ZONES[z]} time" if z in ZONES else "Not on file"
        site, z = a.get("site", s.get("site") or ""), a.get("zone", s.get("zone") or ""); site = re.sub(r"[^A-Z0-9-]", "", site.upper())[:12]; z = z if z in ZONES else ""; changes = [x for x in (("Site code", s.get("site") or "Not on file", site or "Not on file"), ("Local time", zone(s.get("zone")), zone(z))) if x[1] != x[2]]
        form_ = el("form", d.hidden(branch=b, view="review"), d.stack(d.grid(2, d.field("Agency", k.s["name"]), d.say("site", "Site code", value=site, maxlength=12, hint="The short name other systems use for this branch"), d.say("zone", "Local time", options=[("", "Not on file")] + [(x, f"{y} time") for x, y in ZONES.items()], value=z, hint="A connection's times are checked against this"), d.field("Language on staff pages", "English (US), the only one so far")),
            d.field("Who visits from here", "Home health: " + ", ".join(sorted(does)).lower() if does else "Nobody yet"), d.field("Where the staff list comes from", "The agency's own list, kept up on the People page")), method="get", action="/admin/organization", id="profile", cls="asks")
        who = lambda p, y: d.sub(p["name"] if p else "Nobody named", ("Has left. Pick somebody else" if not p["active"] else p["role"]) if p else "FAITH has nobody to go to next" if y else "")
        rows = [d.R(d.sub(DUTY[x][0], "" if set_ else "Nobody has been picked, so it goes by job"), who(l[0], 0), who(l[1], 1)) for x, (l, set_) in duties.items()]; r_ = night["route"]; rows.insert(1, d.R(d.sub("Nights and weekends", "Tonight's on-call list"), d.sub(N.get(r_["nurse"]) or "Nobody on the list", (f"The license on file ended {short_day(late[r_['nurse']])}" if late[r_['nurse']] else "There's no license on file") if r_["nurse"] in late else "Nurse on call" if r_["nurse"] else ""), d.sub(N.get(r_["backup"]) or "Nobody on the list", (f"The license on file ended {short_day(late[r_['backup']])}" if late[r_['backup']] else "There's no license on file") if r_["backup"] in late else "Backup" if r_["backup"] else "")))
        left = j(d.panel(f"{b} branch", form_, d.tag(s.get("site") or "No site code yet", "cyan" if s.get("site") else "warn")), d.flush("Who the patient line goes to", d.table(["When", "First", "Backup"], rows, stacks=True), d.btn("Change who", open="chain") if may else ""))
        if view == "map": left = d.flush("Every branch", d.table(["Branch", "Towns", "People here", "Local time", ""], [d.R(el("b", x), towns.get(x, {}).get("towns", "").replace(";", ","), str(sum(r["n"] for r in folk if r["branch"] == x)), zone(all_[x].get("zone")), d.btn("Open", f"/admin/organization?branch={x}"), on=x == b) for x in BRANCHES] + [d.R(el("b", "The whole agency"), "Every branch", str(sum(r["n"] for r in folk if r["branch"] in (None, "All"))), "", "")], stacks=True), id="map")
        if view == "history": left = d.flush(f"What changed in {b}", d.table(["When", "What", "Now", "Who"], [[stamp(clock_(h["known_at"])), h["what"], "; ".join(f"{y}: {v}" for y, v in ([("Site code", h["body"].get("site") or "none"), ("local time", zone(h["body"].get("zone")))] if "zone" in h["body"] else [(low(DUTY[x][0]), f"{N.get(v.get('first'))}, then {N.get(v.get('backup'))}") for x, v in h["body"].items() if x in DUTY])), h["name"]] for h in hist], empty="Nobody has changed anything here yet.", stacks=True), id="history")
        scope = d.panel("What's connected", d.stack(d.rows([(P[x]["name"], d.tag(P[x]["state"] if P[x]["tone"] in ("red", "warn") else "Stand-in", P[x]["tone"] if P[x]["tone"] in ("red", "warn") else "violet")) for x in ("chart", "phone", "fax", "claims")] + [("Anything real", d.tag("Off", "mute"))]), d.btn("Every connection", k.url("AD03")) if k.url("AD03") else ""), "Shared by every branch")
        n = sum(r["n"] for r in staff); impact = d.panel("What a change here touches", d.stack(d.table(["", "Now", "After"], [[x, y, el("b", w)] for x, y, w in changes]) if view == "review" and changes else d.txt("Nothing is different yet. Change something on the left, then look again.", "") if view == "review" else "", d.grid(2, lead("People in this branch", folks(n), f"{len(staff)} jobs, {b} only"), lead("Shared connections", str(len(PIPES)), "Every branch uses the same ones", "warn")),
            d.note("What anybody can see stays the same", "Saving this can't open a patient's record to anybody. That follows their job."), d.do("Save it", "/admin/organization/save", "primary", branch=b, site=site, zone=z) if view == "review" and changes and may else ""), id="impact")
        opts = lambda x: [("", "Choose")] + [(p["id"], f"{p['name']}, {low(p['role'])}") for p in pick[x]]; cur = lambda x, y: (duties[x][0][y] or {}).get("person_id", "")
        chain = d.dialog("chain", "Who the patient line goes to", d.form("/admin/organization/chain", *[d.stack(el("b", DUTY[x][0]), d.grid(2, d.say(f"{x}-first", "First", options=opts(x), value=cur(x, 0), need=True), d.say(f"{x}-backup", "Backup", options=opts(x), value=cur(x, 1), need=True))) for x in DUTY], d.txt("Both need a backup, and it has to be somebody else. The nights list is kept on its own page."), save="Save who has it", branch=b)) if may else ""
        acts = [el("label", el("select", *[el("option", x + " branch", value=f"/admin/organization?branch={x}", selected=x == b) for x in BRANCHES], data_go=True, aria_label="Which branch"), d.icon("down", 19), cls="sc-filter vy-pick"), d.btn("History", url + "&view=history"), d.btn("Every branch", url + "&view=map"), el("button", "Look at the change", cls="btn primary", type="submit", form="profile") if may and view not in ("map", "history") else d.btn("Back to the branch", url, "primary") if view in ("map", "history") else ""]
        more = d.panel("The rest of settings", d.wrap("flex", *[d.btn(t_, u_) for t_, u_ in (("People and sign-ins", k.url("PPL") if g.me["role"] in SEES else None), ("Setup list", k.url("AC06")), ("Protections", k.url("PRT"))) if u_]))
        return k.desk("AD01", d.cols(1.12, 1, left, j(impact, scope, more) if view == "review" else j(scope, impact, more)), actions=acts, dialogs=[chain])
    clock_ = lambda t: str(t)[:16].replace(" ", "T")

    @k.change("/admin/organization/save", writes="agency-setting")
    def save_a_branch():
        b, site, z = request.form.get("branch"), re.sub(r"[^A-Z0-9-]", "", request.form.get("site", "").upper())[:12], request.form.get("zone")
        if b not in BRANCHES or len(site) < 2 or z not in ZONES: return k.back("A branch needs a site code and its local time. Nothing was saved.", to=f"/admin/organization?branch={b if b in BRANCHES else 'North'}")
        def go(c):
            if any((setting(c, x).get("site") or "") == site for x in BRANCHES if x != b): return k.back("Another branch has that site code. Nothing was saved.", to=f"/admin/organization?branch={b}")
            store.put(c, "agency-setting", f"branch:{b}", dict(site=site, zone=z, by=g.me["person_id"], by_name=g.me["name"]), why="How a branch is set up"); k.note(c, "changed", "Organization settings", branch=b); return k.back("Saved. What anybody can see is the same as it was.", to=f"/admin/organization?branch={b}")
        return tried(go, "Organization settings")
    @k.change("/admin/organization/chain", writes="agency-setting")
    def save_who_has_the_line():
        b = request.form.get("branch"); new_ = {x: dict(first=request.form.get(f"{x}-first") or None, backup=request.form.get(f"{x}-backup") or None) for x in DUTY}
        def go(c):
            if b not in BRANCHES: return k.refuse("Organization settings")
            for x, v in new_.items():
                ok = {p["id"] for p in fits(c, b, x)}
                if not v["first"] or not v["backup"]: return k.back(f"“{DUTY[x][0]}” needs a first person and a backup. The one before still stands.", again=True)
                if v["first"] == v["backup"]: return k.back(f"“{DUTY[x][0]}” has the same person twice, so there'd be no backup. The one before still stands.", again=True)
                if not {v["first"], v["backup"]} <= ok: return k.back("One of them has left, or does another job now. The one before still stands.", again=True)
            store.put(c, "agency-setting", f"chain:{b}", dict(new_, by=g.me["person_id"], by_name=g.me["name"]), why="Who the patient line goes to"); k.note(c, "changed", "Who the patient line goes to", branch=b); return k.back("Saved. Calls and messages go to them from now on.", to=f"/admin/organization?branch={b}")
        return tried(go, "Organization settings")

    # ---- AD02. What each job may do, straight from the database's own rules, and a way to try one

    def rules_of(c, role): return {(r["source"], r["w"]): r["scope"] for r in c.execute("select source, scope, false w from access_rule where role = %s union all select source, scope, true from write_rule where role = %s", (role, role))}
    SAYS = {"off": "Their sign-in is off, or they still have a first password, so nothing opens.", "no rule": "A job like theirs doesn't include it. It stays out of lists, searches, counts and files too.", "other branch": "That patient isn't in their branch.", "not theirs": "They haven't seen that patient, and they aren't on the team.", "all": "Their job covers every patient.", "branch": "The patient is in their branch.", "mine": "They've seen this patient, or they're on the team.", "no": "Your own job can't ask about a patient."}
    @k.screen("AD02", needs=["permission"], path="/admin/access/<role>", find=lambda c, ctx: {"role": "scheduler"})
    def access_(role):
        r = next((x for x in JOBS if slug(x) == role), None); a = request.args
        if not r: return k.refuse("A job", code=404)
        with k.seen() as c:
            now = k.now(c); R = rules_of(c, r); hist = store.history(c, "looked-at", f"access:{r}"); folk = c.execute("select person_id id, name, branch from person where role = %s and kind = 'person' and active order by name", (r,)).fetchall(); who = next((p for p in folk if p["id"] == a.get("who")), folk[0] if folk else None); pid = " ".join(a.get("patient", "").upper().split())[:20]; what = next((x for x in THINGS if x[1] == a.get("what")), THINGS[2]); act = a.get("act") if a.get("act") in ("read", "add", "send") else "read"; src = what[2] if act == "send" else what[1]
            # nobody sends out what they can't read, so sending asks both
            real = bool(pid) and k.may("patients") and store.get(c, "patients", pid) is not None; ask = lambda s, adds: c.execute("select would(%s, %s, %s, %s) y", (who["id"], s, pid if real else None, adds)).fetchone()["y"]; got = "no rule" if not who or not src else ask(src, act != "read") if act != "send" else first_ if (first_ := ask(what[1], False)) not in ("all", "branch", "mine") else ask(src, True); moves = [m for x in store.find(c, "staff") for m in x["body"].get("moves") or [] if m.get("role") == r] if k.may("staff") else []; k.note(c, "read", "Who may see what", job=r)
        yes = got in ("all", "branch", "mine"); T = lambda s, w: d.tag(WIDTH[R[s, w]], "mint" if R[s, w] == "all" else "cyan") if s and (s, w) in R else d.tag("No", "mute"); now_print = print_of(sorted(map(str, R.items()))); last = hist[-1]["body"] if hist else None; moved = last and last["print"] != now_print
        matrix = d.flush(f"What {an(low(title(r)))} may do", d.table(["Records", "Read", "Add to", "Send outside"], [[el("b", t_), T(s, False), T(s, True), (T(o, True) if (s, False) in R else d.tag("No", "mute")) if o else d.tag("Never", "mute")] for t_, s, o in THINGS], stacks=True), d.tag("The database's own rules", "cyan"))
        asked = "act" in a; verb = {"read": "Read", "add": "Add to", "send": "Send"}[act]
        path = d.panel("What would happen", route((who["name"] if who else "Nobody", where(r, who["branch"]) if who else "Nobody has this job", "cyan"), (pid if real else "Any patient", {"branch": "In their branch", "mine": "One of theirs", "other branch": "Another branch", "not theirs": "Not theirs", "all": "Everyone's"}.get(got, "Doesn't matter") if real else "No patient picked", "cyan"), (what[0], f"{verb}: {'yes' if yes else 'no'}", "mint" if yes else "red")))
        try_ = d.panel("Try it", el("form", d.stack(d.say("who", "Who", options=[(p["id"], f"{p['name']}{'' if p['branch'] in (None, 'All') else ', ' + p['branch']}") for p in folk], value=who["id"] if who else ""), d.say("patient", "Patient number", value=pid, hint="Like MU-0001. Leave it blank to ask about the job") if k.may("patients") else "", d.say("what", "Records", options=[(s, t_) for t_, s, _ in THINGS], value=what[1]), d.say("act", "What they'd do", options=[("read", "Read it"), ("add", "Add to it"), ("send", "Send it outside")], value=act),
            d.note(("Yes" if yes else "No") if not pid or real else "No patient has that number", ("Nothing like that goes outside." if act == "send" and not what[2] else SAYS[got] if real or got in ("no rule", "off") else f"{WIDTH[got]}, and nobody else's." if got in ("branch", "mine") else SAYS[got]) if not pid or real else "This is the answer for the job, without a patient." , "mint" if yes else "warn") if asked else d.txt("Nothing opens, and nobody's access changes. FAITH asks the database what it would say."), el("button", "Try it", cls="btn primary", type="submit")), method="get", action=f"/admin/access/{role}", id="try", cls="asks") if folk else d.txt("Nobody has this job, so there's nobody to try it as."), d.btn("Clear", f"/admin/access/{role}"))
        extra = d.panel("Extra access", d.stack(d.rows([("Anybody with extra access for a while", "Nobody"), ("Last looked at", f"{stamp(last['at'])}, {last['by_name']}" if last else "Never"), ("Changed since then", d.tag("Yes", "warn") if moved else "No" if last else "Nobody has looked yet")]), d.txt("FAITH has no way to give one person more than their job. Somebody who covers another job gets that job, and gets their own back after."), d.do("I looked at this job", f"/admin/access/{role}/looked", "" if last and not moved else "primary") if k.may_write("looked-at") else ""))
        log_ = d.flush("What's happened with this job", d.table(["When", "What", "Who"], [[stamp(w), t_, n_] for w, t_, n_ in sorted([(h["body"]["at"], "Looked at what it may do", h["body"]["by_name"]) for h in hist] + [(m["at"], {"Started": "Somebody started in it", "Changed": "Somebody moved into it"}.get(m["did"], m["did"]), m["by_name"]) for m in moves], reverse=True)], empty="Nothing yet. The jobs came with the agency.", stacks=True), id="log") if a.get("view") == "history" else ""
        jobs = el("label", el("select", *[el("option", title(x), value=f"/admin/access/{slug(x)}", selected=x == r) for x in JOBS], data_go=True, aria_label="Which job"), d.icon("down", 19), cls="sc-filter vy-pick")
        new_job = d.dialog("newjob", "A new kind of job", d.stack(d.txt("There's no form for this. A new kind of job changes who can see patients' records, so it's a change to FAITH itself, checked by somebody besides whoever asked for it.", ""), d.txt("Somebody new in a job that's already here takes a minute, on the People page."), d.btn("People", k.url("PPL"), "primary") if g.me["role"] in SEES else ""))
        return k.desk("AD02", d.cols(1.65, 1, j(matrix, path, log_), j(try_, extra)), actions=[jobs, d.btn("Job history", f"/admin/access/{role}?view=history#log"), d.btn("New job", open="newjob"), el("button", "Try it", cls="btn primary", type="submit", form="try") if folk else ""], dialogs=[new_job])
    @k.change("/admin/access/<role>/looked", writes="looked-at")
    def looked_at_a_job(role):
        r = next((x for x in JOBS if slug(x) == role), None)
        if not r: return k.refuse("A job", code=404)
        def go(c): store.put(c, "looked-at", f"access:{r}", dict(by=g.me["person_id"], by_name=g.me["name"], at=k.now(c).isoformat(timespec="minutes"), print=print_of(sorted(map(str, rules_of(c, r).items())))), why="Looked at what a job may do"); k.note(c, "changed", "Looked at what a job may do", job=r); return k.back("Written down. If what this job may do ever changes, it shows here.", to=f"/admin/access/{role}")
        return tried(go, "Who may see what")

    # ---- PRT. The 42 protections. Nothing on this page, or any other, turns one off (HH-483, HH-484)

    @new(k, app, "PRT", "/admin/protections", ["protection"], "Protections", "What FAITH always does, how firm each rule is, and who says it's over.", "An agency can add one or make one stricter. It can't loosen one, and no page has a switch.", area="Administration", role="Administrator")
    def the_protections():
        l = protections(); groups = list(dict.fromkeys(r["group"] for r in l)); at = request.args.get("group") if request.args.get("group") in groups else ""; pick = next((r for r in l if r["protection_id"].split("-")[1] == request.args.get("pick")), None); Q = lambda **q: "/admin/protections?" + urlencode({x: v for x, v in {"group": at, **q}.items() if v})
        with k.seen() as c: k.note(c, "read", "Protections")
        rows = [d.R(el("b", r["protection"]), r["how_firm_the_rule_is"], plain(r["who_says_its_over"]), d.tag("On", "mint"), href=Q(pick=r["protection_id"].split("-")[1]) + "#one", on=r is pick) for r in l if not at or r["group"] == at]
        tabs = d.wrap("flex", *[d.btn(x or f"All {len(l)}", "/admin/protections" + ("?" + urlencode({"group": x}) if x else ""), "primary" if x == at else "") for x in ("", *groups)])
        side = d.panel(pick["protection"], d.stack(d.cells([("Where it comes from", plain(pick["what_it_comes_from"])), ("What has to happen", plain(pick["what_has_to_happen"])), ("Who has to act", plain(pick["4_required_human_involvement"])), ("How fast", plain(pick["8_intervention_deadline"])), ("If nobody answers", plain(pick["9_escalation_pathway"])), ("What settles it", plain(pick["5_acceptable_evidence_its_already_resolved"])), ("What unsettles it", plain(pick["6_what_invalidates_that"])), ("Who still has to be told", plain(pick["still_owed_notice_even_if_fixed"])), ("Who has to check it before a real patient", plain(pick["who_has_to_correct_it"]))])), d.tag("On", "mint"), id="one") if pick else ""
        who = d.panel("Who can change one", d.stack(d.rows([("Turn one off", "Nobody, on any page"), ("Make one stricter, or add one", "The agency, inside its own authority"), ("Loosen or drop one", "Two people at Vitalnote")]), d.note("Loosening one is slow on purpose", "It takes two names, one of them a clinician or a lawyer, a written reason and a waiting period. A change the law requires doesn't wait."), d.txt("These have been on for the made-up agency since Dec 24, 2026. None of them is signed for a real patient. That takes ten checks on each, the right professional's corrections, and Cody's yes, one at a time.")))
        return k.desk("PRT", d.cols(1.65, 1, j(tabs, d.flush(at or "What FAITH always does", d.table(["Protection", "How firm it is", "Who says it's over", ""], rows, stacks=True), many(len(rows), "protection"))), j(side, who)), actions=[d.btn("Organization", k.url("AD01")) if k.url("AD01") else ""])

    # ---- AC06. What's left before anybody leans on this. A change reopens only the steps that rest on it

    STEPS = [("Organization and branches", "Site codes, local time, and who the patient line goes to."), ("Staff and access", "What each job may see, and who still has a first password."), ("Connections", "How each one's words become ours, tried on made-up rows."), ("What came over", "Everybody the old records name is on the patient list."), ("Every job tried it", "Somebody in each job signed in and worked a day."), ("Ready to lean on", "Everything above is still true, and what's still a stand-in is written down.")]
    def setup(c, now):
        """Each step: who reviews it, what it shows today, and whether the last review still holds. A review is kept with a print of what it rested on, so a change reopens that step and leaves the others."""
        S = {b: setting(c, b) for b in BRANCHES}; H = {b: {x: v for x, v in named(c, b).items() if x in DUTY} for b in BRANCHES}; rules = c.execute("select md5(string_agg(x, '' order by x)) p from (select role || source || scope || 'r' x from access_rule union all select role || source || scope || 'w' from write_rule) y").fetchone()["p"]
        maps = sorted((r["key"], str(r["body"].get("to")), r["body"].get("ends_on")) for r in store.find(c, "translation")); load = c.execute("select max(batch_id) b, sum(records) n from batch where added_by = 'FAITH-LOADER'").fetchone(); n = c.execute("select * from census(null)").fetchone(); jobs = {r["role"] for r in c.execute("select distinct role from person where active and kind = 'person' and person_id <> 'CODY'")}; been = {r["role"] for r in c.execute("select distinct p.role from log l join person p using (person_id) where l.did = 'signed in'")} & jobs
        first = c.execute("select count(*) n from person where active and first_until is not null").fetchone()["n"]; seen = {r["key"][7:] for r in store.find(c, "looked-at") if r["key"].startswith("access:")}; trials = [(PIPES[r["key"][8:]]["name"], r["body"]) for r in store.find(c, "looked-at") if r["key"].startswith("profile:") and r["key"][8:] in PIPES]; L = lambda b: bool(S[b].get("site") and S[b].get("zone")); no = sorted(title(x) for x in jobs - been)
        rests = [(S, H), rules, maps, (maps, load["b"], load["n"]), rules]; shows = [(f"{sum(map(L, BRANCHES))} of 4 branches have a site code and a local time. {sum(len(H[b]) == 2 for b in BRANCHES)} of 4 have somebody picked for the patient line.", all(map(L, BRANCHES)) and all(len(H[b]) == 2 for b in BRANCHES), "Organization settings", k.url("AD01")), (f"{len(seen)} of {len(JOBS)} jobs have been looked at. {folks(first)} still {'has' if first == 1 else 'have'} a first password.", len(seen) == len(JOBS), "Who may see what", k.url("AD02", role="scheduler")),
            ("; ".join(f"{t}: {b['took']} taken and {len(b['held'])} held on the last try" for t, b in trials) + "." if trials else "Nobody has tried any rows yet.", bool(trials), "Connections", k.url("AD04", id="chart")), (f"{n['matched']} of {n['expected']} patients the other records name are on the patient list." if n["expected"] else "No other record names a patient yet, so there's nothing to compare the patient list with.", n["expected"] > 0 and n["matched"] == n["expected"], "Is anybody missing?", k.url("AD03")), (f"{len(been)} of {len(jobs)} jobs have signed in here." + (f" Not yet: {', '.join(low(x) for x in no[:6])}{f' and {len(no) - 6} more' if len(no) > 6 else ''}." if no else ""), not no, "People and sign-ins", k.url("PPL") if g.me["role"] in SEES else None)]
        out = []
        for i in range(1, 7):
            role = c.execute("select reviews(%s) r", (f"setup:{i}",)).fetchone()["r"]; last = store.get(c, "looked-at", f"setup:{i}"); there = bool(c.execute("select 1 from person where active and role = %s and first_until is null limit 1", (role,)).fetchone())
            if i == 6: rests.append([(x["state"], (x["last"] or {}).get("at")) for x in out]); before = [x["i"] for x in out if x["state"] != "Reviewed"]; shows.append((f"Steps {', '.join(map(str, before))} come first." if before else "Every step above is reviewed, and nothing under them has changed. Every connection is still a stand-in.", not before, "What each connection would take", "/admin/connections/chart?view=real"))
            p = print_of(rests[i - 1]); state, tone = ("Reviewed", "mint") if last and last["print"] == p else ("No reviewer", "red") if not there else ("Blocked", "warn") if i == 6 and before else ("Changed since", "warn") if last else ("In progress", "cyan") if all(x["state"] == "Reviewed" for x in out) else ("Waiting", "mute")
            out.append(dict(i=i, title=STEPS[i - 1][0], says=STEPS[i - 1][1], role=role, there=there, last=last, state=state, tone=tone, print=p, shows=shows[i - 1]))
        return out

    @k.screen("AC06", needs=["looked-at", "agency-setting"])
    def agency_setup():
        with k.seen() as c: now = k.now(c); l = setup(c, now); P = standing(c, now); stop = store.get(c, "looked-at", "setup-note"); k.note(c, "read", "Agency setup")
        nxt = next((x for x in l if x["state"] != "Reviewed"), None); at = next((x for x in l if str(x["i"]) == request.args.get("step")), None); n = sum(x["state"] == "Reviewed" for x in l); src = request.args.get("source") if request.args.get("source") in PIPES else "chart"; p = P[src]
        row = lambda x: el("a", d.wrap("setupstep", d.tag(f"0{x['i']}", x["tone"]), d.sub(x["title"], x["says"] if x["state"] != "No reviewer" else f"Nobody here is the {low(x['role'])}, so this waits for one."), d.tag(x["state"], x["tone"])), href=f"/setup?step={x['i']}#step", cls="setuplink")
        list_ = d.panel("What's left to do", d.stack(d.between(d.sub(k.s["name"], "A rehearsal on made-up patients"), d.tag(f"{n} of 6 reviewed", "mint" if n == 6 else "cyan")), d.progress(n / 6 * 100, "mint" if n == 6 else "cyan"), el("div", *[row(x) for x in l])), "The administrator keeps this list")
        if at:
            says, ready, name, url = at["shows"]; last = at["last"]; mine_ = g.me["role"] == at["role"]; act = d.form("/setup/reviewed", d.say("words", "What did you look at?", rows=2, need=True), save="I reviewed this", step=at["i"]) if mine_ and ready and at["state"] != "Reviewed" else d.txt("Finish what's above, and then you can review it.") if mine_ and not ready else d.txt(f"The {low(at['role'])} reviews this one." if at["there"] else f"It takes {an(low(at['role']))}, and nobody here has that job. It waits.") if at["state"] != "Reviewed" else ""
            step_ = d.panel(f"{at['i']}. {at['title']}", d.stack(d.txt(says, ""), d.note("It changed since the last review", "What this step rests on isn't what it was. The earlier review stays on file, and somebody looks again.", "warn") if at["state"] == "Changed since" else "", d.txt(f"Reviewed {stamp(last['at'])} by {last['by_name']}: {last['words']}") if last else "", d.wrap("flex", d.btn(name, url)) if url else "", act), d.tag(at["state"], at["tone"]), id="step")
        else: step_ = ""
        opts = el("label", el("span", "Connection"), el("select", *[el("option", x["name"], value=f"/setup?source={i}#rehearsal", selected=i == src) for i, x in PIPES.items()], data_go=True, aria_label="Which connection"), cls="ask")
        side = d.panel("Try a connection", d.stack(opts, lead(p["who"], p["name"], "A stand-in. " + (f"It last came {stamp(p['last'])}" if p["last"] else "Nothing has come through it"), p["tone"] if p["tone"] in ("red", "warn") else "cyan"), d.note(p["state"], p["says"], p["tone"]) if p["tone"] in ("red", "warn") else "", d.rows([("How it is now", d.tag(p["state"], p["tone"])), ("Who looks after it", p["owner"]), ("Where things go", "This made-up agency only"), ("Messages to real people", d.tag("Off", "warn"))]), d.note("Being connected isn't being complete", "Count what should be here from a second place before you lean on it."), d.btn("Open this connection", k.url("AD04", id=src))), id="rehearsal")
        limit = d.note("Finishing this turns nothing on", "It says the made-up agency is ready to be looked at. A real connection or a real patient takes signed agreements, and Cody's yes.", "violet")
        save = d.dialog("stop", "Save where you stopped", d.form("/setup/note", d.say("words", "What's next, for whoever picks this up?", rows=2, need=True, value=(stop or {}).get("words")), save="Save it"))
        return k.desk("AC06", d.cols(1.65, 1, j(step_, list_, d.panel("Where it stopped", d.txt(f"{stop['words']} ({stop['by_name']}, {stamp(stop['at'])})", "")) if stop else ""), j(side, limit)), actions=[d.btn("Save where I stopped", open="stop") if k.may_write("looked-at") else "", d.btn("Continue setup", f"/setup?step={nxt['i']}#step", "primary") if nxt else d.btn("Continue setup", tone="primary", off="Every step is reviewed")], dialogs=[save])
    @k.change("/setup/reviewed", writes="looked-at")
    def review_a_step():
        i, words = request.form.get("step"), one("words", 300)
        if len(words) < 5: return k.back("Say what you looked at. Nothing was saved.", again=True)
        def go(c):
            now = k.now(c); x = next((x for x in setup(c, now) if str(x["i"]) == i), None)
            if not x: return k.refuse("A setup step", code=404)
            if g.me["role"] != x["role"]: return k.back(f"The {low(x['role'])} reviews that one. Nothing was saved.")
            if not x["shows"][1]: return k.back("It isn't finished yet. Nothing was saved.")
            store.put(c, "looked-at", f"setup:{i}", dict(by=g.me["person_id"], by_name=g.me["name"], at=now.isoformat(timespec="minutes"), words=words, print=x["print"]), why="Reviewed a setup step"); k.note(c, "changed", "Reviewed a setup step", step=i); return k.back(f"Reviewed: {low(x['title'])}. If what it rests on changes, it opens again.", to="/setup")
        return tried(go, "Agency setup")
    @k.change("/setup/note", writes="looked-at")
    def save_where_it_stopped():
        words = one("words", 300)
        if not words: return k.back("Write what's next first. Nothing was saved.", again=True)
        def go(c): store.put(c, "looked-at", "setup-note", dict(by=g.me["person_id"], by_name=g.me["name"], at=k.now(c).isoformat(timespec="minutes"), words=words), why="Where setup stopped"); k.note(c, "changed", "Where setup stopped"); return k.back("Saved for whoever picks this up.", to="/setup")
        return tried(go, "Agency setup")
