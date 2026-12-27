"""Where FAITH's records come from and where things go: every connection (AD03), one connection (AD04), two charts that may be one person (AD05), whether something sent got there (AD06), and what isn't in here (IN07).

Everything outside is a stand-in for the made-up agency, and each page says so. A connection that answers proves nothing about what's missing, so the counts come from a second place:
payroll's visits beside the chart's, and every patient the other records name beside the patient list. Whoever looks after connections may read no patient, so the database hands over counts (pipes, census, tie and sent_out in schema.py)."""
import csv, io, re
from collections import Counter
from datetime import datetime, timedelta
from urllib.parse import urlencode
from zoneinfo import ZoneInfo
from flask import g, request
from .. import line, phones, store
from ..engine.lines import many
from ..ui import desk as d
from ..ui.html import el, j
from ..words import SOURCE, TITLE, VISIT, low, nice_day, short_day
from .needs import stamp
from .rules import lead, route

BRANCHES, OFTEN = ("North", "South", "East", "West"), timedelta(days=3)          # OFTEN: a record that never went this long without a new one is watched for silence. One that comes now and then can't be told apart from one that stopped
IS, BILL = "Information systems lead", "Billing lead"
PIPES = {p["id"]: p for p in [
    dict(id="chart", name="The chart", who="Homestead Chart", way="Comes in", sources="visits visit-entries documents orders assessments medicines patients supplies electronic-visit-verification".split()[:-1], out=("chart", "chart files"), owner=IS, real="The chart company's yes in writing, the agency's yes, and a sign-in that's FAITH's own. Then a daily count from them beside ours.", back="Side by side. A person puts each part of a signed note in the chart"),
    dict(id="phone", name="Texts and calls", who="Marlow Phone and Second Line", way="Both ways", sources=[], out=phones.COMPANIES, owner=IS, real="Two phone companies that don't share a carrier, a signed privacy agreement with each, the agency's own number, and Cody's yes to the cost.", back="Every message has its own number, so it can't go twice"),
    dict(id="fax", name="Fax", who="Paperbird Fax", way="Both ways", sources=["faxes"], out=("fax", "office"), owner="Intake coordinator", real="A fax company, a signed privacy agreement with it and the agency's own number. A signed page that comes back proves it landed. A fax receipt doesn't.", back="Questions to doctors' offices"),
    dict(id="medicare", name="Medicare mail", who="Medicare", way="Both ways", sources=["admission-notices"], out=(), owner=BILL, real="The agency's own Medicare numbers and sign-ins. A person sends each file, and reads the reply up to a day later.", back="Notices that care started, and assessments"),
    dict(id="claims", name="Claims", who="Relay Clearing", way="Both ways", sources=["claim-replies", "remittances"], out=(), owner=BILL, real="An agreement with the clearinghouse, each plan's own rules, and two people's yes before the first claim goes.", back="Claims a person approved"),
    dict(id="state", name="State visit system", who="The state", way="Goes out", sources=["electronic-visit-verification"], out=(), owner="Scheduler", real="Picking the state first. Then that state's own sign-up, and a test it grades.", back="When and where each Medicaid visit happened"),
    dict(id="plans", name="Coverage and approvals", who="Medicare and the plans", way="Both ways", sources=["eligibility-checks", "authorizations"], out=("plan",), owner="Authorization clerk", real="Medicare's sign-up for coverage checks, and each plan's own way in.", back="Requests for more visits"),
    dict(id="supplies", name="Supply orders", who="Marlow Home Supply", way="Goes out", sources=[], out=("supplier",), owner="Supply clerk", real="An account with the supplier, and its yes to orders from software.", back="Orders for the home"),
    dict(id="payroll", name="Payroll", who="Tallgrass Payroll", way="Comes in", sources=["payroll-weeks"], out=(), owner="Human resources lead", real="A file from the payroll company each week. Hours have to equal the pay run's own total.", back="Nothing goes back"),
    dict(id="platform", name="Referral platform", who="A hospital's referral site", way="Comes in", sources=["referral-platform"], out=(), owner="Intake coordinator", real="Finding out what an agency can export from it, with Cody's yes to ask.", back="Nothing goes back")]}
TIES = {"visits": ("Visits made", "Payroll's count for the week", "The chart", "chart", ["Pay, claims and every count of visits"]), "notes": ("Notes for visits made", "Visits in the chart", "Notes in the chart", "chart", ["Claims, reviews and the next nurse's visit"]), "state": ("Medicaid visits with the state", "Medicaid visits in the chart", "The state's records", "state", ["Medicaid claims"]),
    "nights": ("Nights with somebody on call", "One a night for each branch", "On-call lists", None, ["The after-hours line"]), "faxes": ("Pages that came by fax", "What each fax says it held", "Pages in the chart", "fax", ["Referrals and orders"])}
BLIND = [("Calls and texts outside FAITH", "Nobody gives a total, so FAITH can't tell"), ("Other places a patient gets care", "Only what a hospital or a doctor sent"), ("Patient surveys", "The company sends results and no count of who was asked")]
RULES = {"once": "Only once for each version", "ours": "On the patient list", "time": "Has its time zone", "kind": "One of our visit types", "up": "Goes up each time", "unit": "A number with its unit", "any": "Anything but blank"}
CLOSE = [("Same", "They mean the same"), ("Broader", "Ours is broader"), ("Narrower", "Ours is narrower"), ("Partly", "Only partly the same"), ("None", "It doesn't fit yet")]
START = {"chart": [("visit_key", "Visit number", "once"), ("pat_id", "Patient", "ours"), ("v_time", "When it happened", "time"), ("kind", "Visit type", "kind"), ("rev", "Version", "up")]}
BECOMES = ["Visit number", "Patient", "When it happened", "Visit type", "Version", "A reading", "An order", "A note", "A person who works here", "Somewhere it doesn't fit yet"]
one = lambda n, most=300: " ".join(request.form.get(n, "").split())[:most]
clock = lambda t: str(t)[:16].replace(" ", "T")
def ago(gap): h = int(gap.total_seconds() // 3600); return f"{h // 24} days" if h >= 48 else f"{h} hours" if h > 1 else "1 hour" if h else f"{int(gap.total_seconds() // 60)} minutes"

def standing(c, now):
    """Where each connection stands: when something last came or went, and whether it's quiet for longer than it has been in four weeks. Never says a connection is complete."""
    came = {r["source"]: r for r in c.execute("select * from pipes()")}; stop = c.execute("select case when chart_stopped <= now_at then chart_stopped end t from agency_clock").fetchone()["t"]; went = {r["service"]: r["t"] for r in c.execute("select service, max(at_clock) t from outside group by 1")}; down = phones.practice(c).get("down", []); out = {}
    for id, p in PIPES.items():
        l = [came[s] for s in p["sources"] if s in came]; last = max([r["last_at"] for r in l] + [went[s] for s in p["out"] if s in went], default=None); watched = [r for r in l if r["quiet"] and r["quiet"] < OFTEN]; quiet = [r for r in watched if now - r["last_at"] > r["quiet"]]; sick = [x for x in p["out"] if x in down]
        state = ("Stopped", "red", f"It hasn't answered since {stamp(stop)}. Everything after that is missing here, and nobody should read it as nothing happened.") if id == "chart" and stop else ("Down", "red", "Both phone companies are down. Messages wait here, and anybody who can't wait needs a call from another phone.") if sick and len(sick) == len(p["out"]) else ("One is down", "warn", f"{sick[0].replace(' (made up)', '')} is down. The other one carries everything.") if sick else \
            ("Quiet", "warn", "; ".join(f"{SOURCE.get(r['source'], (r['source'].replace('-', ' ').capitalize(),))[0]}: nothing for {ago(now - r['last_at'])}, and {ago(r['quiet'])} was the longest in four weeks" for r in quiet) + ".") if quiet else ("Answering", "mint", "Something came as lately as usual. That doesn't prove nothing's missing.") if l else ("Ready", "cyan", "Nothing has gone through it yet." if not last else "It took the last thing it was handed.")
        out[id] = dict(p, last=last, state=state[0], tone=state[1], says=state[2], watched=watched, quiet=quiet, wait=max(((now - r["last_at"], r["source"]) for r in watched), default=None), usual=max((r["quiet"] for r in watched), default=None), n=sum(r["n"] for r in l))
    return out

def sample(zone):
    """Made-up rows with every kind of trouble in them: the night the clocks go back, the same local time twice, a late old version, a stranger and a type nobody has."""
    z = ZoneInfo(zone or "America/Chicago"); off = lambda h: datetime(2026, 11, 1, h, 30, tzinfo=z).strftime("%z"); a, b = (o[:3] + ":" + o[3:] for o in (off(0), off(3)))
    return "\n".join(["visit_key,pat_id,v_time,kind,rev", f"V-1,P-1,2026-11-01T01:30{b},RNV,1", f"V-2,P-2,2026-11-01T01:30{a},RNV,1", "V-3,P-1,2026-11-01T01:30,RNV,1", f"V-4,P-9,2026-11-02T09:00{b},PTV,1", f"V-5,P-2,2026-11-02T10:00{b},XX,1", f"V-6,P-2,2026-11-02T11:00{b},PTV,2", f"V-6,P-2,2026-11-02T11:00{b},PTV,1"])
def fixture(text, maps, zone, patients, kinds):
    """Tries rows against a connection's own rules. Returns (rows taken, in the order they really happened; rows held, each with the first thing wrong with it; columns the rows don't have). It never guesses a missing time zone, and it never changes a value."""
    rows = list(csv.DictReader(io.StringIO(text.strip()))); heads = set(rows[0]) if rows else set(); took, held, seen = [], [], {}; at = next((f for f, _, r in maps if r == "time"), None); up = next((f for f, _, r in maps if r == "up"), None); key = next((f for f, _, r in maps if r == "once"), None)
    def when(v):
        try: t = datetime.fromisoformat(v)
        except ValueError: return None, "That isn't a date and a time"
        if t.tzinfo is None:
            z = ZoneInfo(zone) if zone else None; twice = z and t.replace(tzinfo=z).utcoffset() != t.replace(tzinfo=z, fold=1).utcoffset()
            return None, f"There were two {t:%-I:%M}s that night, and it doesn't say which one" if twice else "It doesn't say which time zone it's in"
        if zone and t.astimezone(ZoneInfo(zone)).utcoffset() != t.utcoffset(): return None, "The branch isn't in that time zone"
        return t, None
    for n, row in enumerate(rows, 1):
        why = None; t = None
        for f, _, r in maps:
            v = " ".join((row.get(f) or "").split())
            if f not in heads: continue
            if not v: why = "It's blank"
            elif r == "time": t, why = when(v)
            elif r == "ours" and v not in patients: why = "Nobody on the patient list has that number"
            elif r == "kind" and v not in kinds: why = "We don't have that visit type"
            elif r == "up" and not v.isdigit(): why = "A version has to be a number"
            elif r == "unit" and not re.fullmatch(r"-?\d+(\.\d+)?\s*[A-Za-z/%°]+", v): why = "A number with no unit"
            elif r == "once" and v in seen and not (up and (row.get(up) or "").isdigit() and int(row[up]) > seen[v]): why = "An older version came after a newer one" if up and (row.get(up) or "").isdigit() and int(row[up]) < seen[v] else "This one is here twice"
            if why: held.append(dict(n=n, field=f, value=v[:40], why=why)); break
        if not why:
            if key: seen[row.get(key, "")] = int(row[up]) if up and (row.get(up) or "").isdigit() else 0
            took.append(dict(n=n, key=(row.get(key) or "")[:40] if key else str(n), at=(row.get(at) or "")[:40] if at else None, instant=t))
    return sorted(took, key=lambda x: (x["instant"] is None, x["instant"].timestamp() if x["instant"] else x["n"])), held, [f for f, _, _ in maps if f not in heads]

def alike(c):
    """Pairs of charts that share enough to be mixed up: the same first and last name, or the same birth date with one of the two. Plain code finds them, and it never says they're one person."""
    folk = [r["body"] for r in store.find(c, "patients")]; by, out = {}, set()
    for p in folk:
        f, l, b = (p.get(x) or "" for x in ("first", "last", "birth_date"))
        for key in ((f, l, ""), (f, "", b), ("", l, b)): by.setdefault(key, []).append(p["patient_id"]) if sum(map(bool, key)) == 2 else None
    for l in by.values(): out |= {f"{a}:{b}" for i, a in enumerate(sorted(l)) for b in sorted(l)[i + 1:]}
    return sorted(out)
def looks(m): x = (m or {}).get("decided_by") or {}; return x.get("first"), x.get("second")
def verdict(m):
    """Where a pair stands: (word, tone). Two people have to say the same thing about it before it's settled."""
    a, b = looks(m); return ("Nobody has looked", "warn") if not a else ("One look so far", "warn") if not b else ("The two don't agree", "red") if a["said"] != b["said"] else ("Neither can tell", "warn") if a["said"] == "can't tell" else ("Two people", "mint") if a["said"] == "two people" else ("One person, two charts", "violet")
SAID = [("two people", "They're two people"), ("one person", "They're one person"), ("can't tell", "I can't tell")]

def routes(app, k):
    here = lambda: next((b for b in (request.args.get("branch"), g.me["branch"]) if b in BRANCHES), None)
    pick = lambda base, b, **q: el("label", el("select", *[el("option", x + " branch" if x else "All branches", value=base + "?" + urlencode({**q, "branch": x}) if x or q else base, selected=(x or None) == b) for x in ("", *BRANCHES)], data_go=True, aria_label="Which branch"), d.icon("down", 19), cls="sc-filter vy-pick")
    mine = lambda c, now: dict(by=g.me["person_id"], by_name=g.me["name"], at=now.isoformat(timespec="minutes"))

    # ---- AD03. Every connection, and whether anybody's missing

    @k.screen("AD03", needs=["connection"])
    def every_connection():
        b = here(); view = request.args.get("view")
        with k.seen() as c: now = k.now(c); P = standing(c, now); n = c.execute("select * from census(%s)", (b,)).fetchone(); checks = [h for h in store.history(c, "looked-at", "sources") if h["body"].get("branch") == (b or "All")]; k.note(c, "read", "Connections", missing=len(n["missing"]))
        full = next((h for h in reversed(checks) if not h["body"]["missing"]), None); gone = n["missing"]; Q = lambda **q: "/admin/connections?" + urlencode({x: v for x, v in {"branch": b, **q}.items() if v}); waits = max((p["wait"] for p in P.values() if p["wait"]), default=None); late = [p for p in P.values() if p["tone"] in ("red", "warn")]
        top = d.stats(("Patients named", str(n["expected"]), "By referrals, faxes, claims and checks" if n["expected"] else "Nothing has come in yet", "cyan"), ("On the patient list", str(n["matched"]), "The same patient numbers", "mint"), ("Missing", str(len(gone)) if n["expected"] else "Can't tell", "Named, and not on the list" if gone else "Nobody" if n["expected"] else "Nobody is named yet", "warn" if gone else "", Q(view="missing") if gone else None), ("Longest quiet", ago(waits[0]) if waits else "Can't tell", SOURCE.get(waits[1], (waits[1].replace("-", " ").capitalize(),))[0] if waits else "Nothing came in", "red" if any(p["quiet"] for p in P.values()) else "", "/admin/connections/" + next(i for i, p in P.items() if p["wait"] == waits) if waits else None))
        rows = [d.R(d.sub(p["name"], p["who"]), d.u(p["way"], "nowrap"), d.u(stamp(p["last"]) if p["last"] else "Nothing yet", "nowrap"), d.tag(p["state"], p["tone"]), p["owner"], href=f"/admin/connections/{i}") for i, p in P.items()]
        named = d.flush("Named somewhere, and not on the patient list", d.table(["Patient", "Branch", "Who names them"], [[x["patient"] or "Somebody whose job reads patients can see who", x["branch"] or "Not known", ", ".join(SOURCE.get(s, (s.replace("-", " ").capitalize(),))[0] for s in x["by"])] for x in gone], stacks=True), many(len(gone), "patient"), id="missing") if view == "missing" and gone else ""
        limits = d.panel("What none of these can do", d.between(d.txt("Every connection here is a stand-in for the made-up agency. Nothing reaches a real company, a patient, a doctor or Medicare."), d.btn("What each would take", "/admin/connections/chart?view=real")))
        side = d.panel("Is anybody missing?", d.stack(lead("The other records name them. The patient list has them.", f"{n['matched']} of {n['expected']}" if n["expected"] else "Can't tell", "Counted now" + (f" for {b}" if b else ""), "warn" if gone or not n["expected"] else "mint"), d.note(f"{many(len(gone), 'patient')} {'is' if len(gone) == 1 else 'are'} missing" if gone else "Everybody named is on the list" if n["expected"] else "Nothing to compare yet", ("The chart isn't answering, so new patients aren't coming in. " if P["chart"]["state"] == "Stopped" else "") + "Find out why before anybody leans on a count." if gone else "Somebody no record names at all wouldn't show here." if n["expected"] else "No referral, fax, claim or check has named anybody, so FAITH can't tell whether somebody is missing.", "warn" if gone else "mint" if n["expected"] else "cyan"),
            d.rows([("Last time nobody was missing", stamp(full["body"]["at"]) if full else "Nobody has written it down yet"), ("Who looks into it", IS), ("Next check", "Each time this page opens")]), d.btn("Open who's missing", Q(view="missing")) if gone else d.btn("Open who's missing", off="Nobody is missing" if n["expected"] else "Nothing to compare yet")), d.tag("Open", "warn") if gone else d.tag("Matched", "mint") if n["expected"] else d.tag("Can't tell", "mute"))
        acts = [pick("/admin/connections", b), d.btn("Refresh", Q()), d.btn("Profiles", "/admin/connections/chart"), d.do("Write down this count", "/admin/connections/check", "primary", branch=b or "") if k.may_write("looked-at") else ""]
        return k.desk("AD03", j(top, d.cols(1.65, 1, j(named, d.flush("Where things come from and go", d.table(["Connection", "Direction", "Last seen", "Status", "Who looks after it"], rows, stacks=True), d.tag("All stand-ins", "violet")), limits), side)), actions=acts)

    @k.change("/admin/connections/check", writes="looked-at")
    def write_down_the_count():
        b = request.form.get("branch"); b = b if b in BRANCHES else None
        with k.seen() as c:
            now = k.now(c); n = c.execute("select * from census(%s)", (b,)).fetchone(); m = len(n["missing"])
            if not n["expected"]: return k.back("Nobody is named anywhere yet, so there's no count to write down.", again=True)
            store.put(c, "looked-at", "sources", dict(mine(c, now), branch=b or "All", expected=n["expected"], matched=n["matched"], missing=m, quiet=[i for i, p in standing(c, now).items() if p["tone"] in ("red", "warn")]), why="Compared the patient list with the other records"); k.note(c, "changed", "Counted who's missing", missing=m)
        return k.back(f"Written down: {n['matched']} of {n['expected']}. {'Nobody is missing' if not m else many(m, 'patient') + ' to look into'}.", to="/admin/connections" + (f"?branch={b}" if b else ""))

    # ---- AD04. One connection: what it does, how its words become ours, and a safe way to try it

    def maps(c, id):
        """How this connection's columns become ours: what FAITH starts with, and what somebody wrote down since."""
        out = {f: dict(from_field=f, to=dict(kind=t, rule=r), match="Same", starts=True) for f, t, r in START.get(id, [])}; out.update({r["body"]["from_field"]: r["body"] for r in store.find(c, "translation") if r["key"].startswith(id + ":") and isinstance(r["body"].get("to"), dict)}); return [m for m in out.values() if not m.get("ends_on")]
    @k.screen("AD04", needs=["connection"], path="/admin/connections/<id>", find=lambda c, ctx: {"id": "chart"})
    def one_connection(id):
        if id not in PIPES: return k.refuse("A connection", code=404)
        a = request.args; view = a.get("view"); url = f"/admin/connections/{id}"
        with k.seen() as c:
            now = k.now(c); P = standing(c, now); p = P[id]; M = maps(c, id); hist = store.history(c, "looked-at", f"profile:{id}"); marks = [r for r in store.find(c, "translation") if r["key"].startswith(id + ":")]; load = c.execute("select added_at, records from batch where added_by = 'FAITH-LOADER' order by batch_id limit 1").fetchone(); ends = next((r["body"]["ends"] for r in store.find(c, "vendor-contracts") if r["body"]["vendor"].startswith(p["who"])), None) if k.may("vendor-contracts") else None
            zone = next((s["zone"] for b in BRANCHES if (s := store.get(c, "agency-setting", f"branch:{b}") or {}).get("zone")), None); k.note(c, "read", "One connection", connection=id)
        run = hist[-1]["body"] if hist else None; may = k.may_write("translation"); trio = [(m["from_field"], m["to"]["kind"], m["to"]["rule"]) for m in M]; bad = Counter(x["field"] for x in run["held"]) if run else {}
        check = lambda m: d.tag("Not tried", "mute") if not run or m["from_field"] not in run["fields"] else d.tag("Not in the rows", "mute") if m["from_field"] in run["absent"] else d.tag(f"Held {bad[m['from_field']]}", "warn") if bad.get(m["from_field"]) else d.tag("Pass", "mint")
        table = d.flush("How its words become ours", d.table(["Their word", "Ours", "It has to be", "Last try", ""], [d.R(d.sub(m["from_field"], "" if m.get("starts") else f"{m['match']}. {'Loses ' + low(m['what_gets_lost']) if m.get('what_gets_lost') else 'Nothing lost'}"), m["to"]["kind"], RULES[m["to"]["rule"]], check(m), d.do("Take out", f"{url}/out", field=m["from_field"], ask="It stays on file, and new rows stop using it. Go on?") if may else "") for m in M], empty="Nobody has written down how this one's words become ours.", stacks=True), d.btn("Add one", open="add") if may else "")
        about = d.panel(f"{p['who']} · {low(p['name'])}", d.grid(2, d.field("What's behind it", "Made-up records"), d.field("Where the records came from", f"One file, read in on {short_day(load['added_at'].date().isoformat())}" if load and load["records"] else "Nothing has come in yet"), d.field("Direction", p["way"]), d.field("How often something comes", f"At least every {ago(p['usual'])} lately" if p["usual"] else "Now and then")), d.tag("Stand-in", "violet"))
        proof = d.panel("What's been proved", d.rows([("Last came or went", d.tag(stamp(p["last"]), "mint") if p["last"] else d.tag("Nothing yet", "mute")), ("Their own words are kept", d.tag("Yes", "mint") if p["sources"] else d.tag("Nothing comes in", "mute")), ("Reaches the real company", d.tag("Never", "red")), ("Signed agreement", d.tag("None", "warn")), ("What goes back", p["back"]), *([("The made-up contract ends", short_day(ends))] if ends else [])]), d.tag(p["state"], p["tone"]))
        first = next(iter(run["held"]), None) if run else None; tries = fixture(sample(zone), trio, zone, {"P-1", "P-2"}, set(VISIT)) if trio else None; eg = first or (tries and next((x for x in tries[1] if x["field"] == next((f for f, _, r in trio if r == "time"), None)), None))
        held = d.panel("One it would hold back", d.stack(lead(eg["field"] + (" · from the last try" if first else " · from the practice rows"), eg["value"] or "Blank", eg["why"] + "."), d.note("A person asks where it came from", "FAITH keeps what was sent and holds the row. It never fills in a time zone or puts two events in order by guessing.", "warn"))) if eg else ""
        real = d.panel("What it would take to be real", d.stack(d.txt(p["real"], ""), d.txt(p["says"])), id="real")
        allreal = d.flush("What each one would take to be real", d.table(["Connection", "What it would take"], [d.R(d.sub(x["name"], x["who"]), x["real"], href=f"/admin/connections/{i}", on=i == id) for i, x in P.items()], stacks=True), id="real") if view == "real" else ""
        shape = d.flush("What FAITH calls things", d.table(["Ours", "What a row has to be"], [[t, RULES[r]] for _, t, r in trio] or [["Nothing yet", "Add how one of its words becomes ours"]]), id="shape") if view == "shape" else ""
        log_ = d.flush("What was tried and changed", d.table(["When", "What", "Who"], [[stamp(w), what, who] for w, what, who in sorted([(h["body"]["at"], f"Tried {many(h['body']['rows'], 'row')}. {h['body']['took']} taken, {len(h['body']['held'])} held", h["body"]["by_name"]) for h in hist] + [(clock(r["last_known"]), f"{r['body']['from_field']} {'was taken out' if r['body'].get('ends_on') else 'becomes ' + low(r['body']['to']['kind'])}", (r["body"].get("written_by") or {}).get("by_name", "")) for r in marks if isinstance(r["body"].get("to"), dict)], reverse=True)], empty="Nothing yet.", stacks=True), id="log") if view == "log" else ""
        order = d.flush("The last try, in the order things really happened", d.table(["Row", "Which one", "Time as it was sent", "Result"], [[str(x["n"]), x["key"], x["at"] or "", d.tag("Taken", "mint")] for x in run["order"]] + [[str(x["n"]), x["field"], x["value"] or "Blank", d.sub(d.tag("Held", "warn"), x["why"])] for x in run["held"]], stacks=True), f"{stamp(run['at'])}, {run['by_name']}", id="tried") if run else ""
        dialogs = [d.dialog("try", "Try made-up rows", d.form(f"{url}/try", d.txt("The first line names the columns. Use made-up rows only. Nothing here goes into a chart."), d.say("rows", "Rows", rows=9, value=sample(zone), need=True, spellcheck="false"), d.say("patients", "Numbers on the patient list, for this try", value="P-1, P-2", need=True), d.txt(f"Times are checked against {zone.split('/')[-1].replace('_', ' ')} time, from Organization settings." if zone else "Nobody has written down the branch's local time yet, so a time zone is checked only for being there."), save="Try them"))] if trio and k.may_write("looked-at") else []
        if may: dialogs.append(d.dialog("add", "How one of its words becomes ours", d.form(f"{url}/map", d.grid(2, d.say("from", "Their word, exactly", need=True, maxlength=40), d.say("to", "What it is here", options=BECOMES)), d.grid(2, d.say("rule", "What it has to be", options=list(RULES.items())), d.say("match", "How close are the two?", options=CLOSE)), d.say("lost", "What gets lost on the way", hint="Leave it if nothing does"), d.grid(2, d.say("good", "One it has to take", need=True), d.say("bad", "One it has to hold back", need=True)), save="Add it")))
        return k.desk("AD04", d.cols(1.65, 1, j(allreal, about, table, order, shape, log_), j(proof, held, real)), actions=[d.btn("Every connection", "/admin/connections"), d.btn("What we call things", f"{url}?view=shape#shape"), d.btn("Log", f"{url}?view=log#log"), d.btn("Try made-up rows", tone="primary", open="try") if trio and k.may_write("looked-at") else d.btn("Try made-up rows", tone="primary", off="Your job reads this page" if trio else "Write down how one of its words becomes ours first")], dialogs=dialogs)

    @k.change("/admin/connections/<id>/try", writes="looked-at")
    def try_rows(id):
        text = request.form.get("rows", "")[:6000]; folk = {x.strip() for x in one("patients", 400).split(",") if x.strip()}
        with k.seen() as c:
            M = maps(c, id) if id in PIPES else []; trio = [(m["from_field"], m["to"]["kind"], m["to"]["rule"]) for m in M]; zone = next((s["zone"] for b in BRANCHES if (s := store.get(c, "agency-setting", f"branch:{b}") or {}).get("zone")), None)
            if not trio: return k.back("Write down how its words become ours first. Nothing was tried.")
            took, held, absent = fixture(text, trio, zone, folk, set(VISIT)); n = len(took) + len(held); now = k.now(c)
            if not n or n > 40: return k.back("Give it between 1 and 40 rows, with the column names on the first line. Nothing was tried.", again=True)
            if len(absent) == len(trio): return k.back("None of those columns are ones this connection has. Look at the first line. Nothing was tried.", again=True)
            store.put(c, "looked-at", f"profile:{id}", dict(mine(c, now), rows=n, took=len(took), held=held, order=[dict(n=x["n"], key=x["key"], at=x["at"]) for x in took], fields=[f for f, _, _ in trio], absent=absent), why="Tried made-up rows on a connection"); k.note(c, "changed", "Tried made-up rows", connection=id, took=len(took), held=len(held))
        return k.back(f"{len(took)} taken and {len(held)} held. Nothing went into a chart.", to=f"/admin/connections/{id}#tried")

    @k.change("/admin/connections/<id>/map", writes="translation")
    def add_a_word(id):
        f = request.form; word, good, bad = (one(x, 60).replace('"', "") for x in ("from", "good", "bad")); rule = f.get("rule")
        if id not in PIPES or not word or f.get("to") not in BECOMES or rule not in RULES or f.get("match") not in dict(CLOSE): return k.back("Their word, ours and the rule all have to be there. Nothing was saved.", again=True)
        head = f'"{word}"\n'; keep = {good} if rule == "ours" else set(); ok = lambda v: bool(fixture(head + '"' + v + '"', [(word, "", rule)], None, keep, set(VISIT))[0])
        if rule not in ("once", "up") and not ok(good): return k.back(f"The rule holds back “{good}”, and that's the one it has to take. Nothing was saved.", again=True)
        if rule not in ("once", "up") and ok(bad): return k.back(f"The rule would take “{bad}”, and that's the one it has to hold back. Nothing was saved.", again=True)
        with k.seen() as c: now = k.now(c); store.put(c, "translation", f"{id}:{word}", dict(translation_id=f"{id}:{word}", from_field=word, to=dict(kind=f["to"], rule=rule), match=f["match"], what_gets_lost=one("lost", 200) or None, written_by=mine(c, now), checked_by=None, starts_on=now.date().isoformat(), ends_on=None, way_back="Their own word and value are kept beside ours", tests=[good, bad]), why="How a connection's word becomes ours"); k.note(c, "changed", "A connection's words", connection=id)
        return k.back(f"Added. {word} becomes {low(f['to'])}. Try some rows to see it work.", to=f"/admin/connections/{id}")
    @k.change("/admin/connections/<id>/out", writes="translation")
    def take_a_word_out(id):
        word = one("field", 40)
        with k.seen() as c:
            m = next((m for m in maps(c, id) if m["from_field"] == word), None) if id in PIPES else None; now = k.now(c)
            if not m: return k.back("That one is already out.")
            store.put(c, "translation", f"{id}:{word}", dict(translation_id=f"{id}:{word}", from_field=word, to=m["to"], match=m["match"], written_by=mine(c, now), ends_on=now.date().isoformat()), why="Took a connection's word out"); k.note(c, "changed", "A connection's words", connection=id)
        return k.back(f"{word} is out. It stays in the log.", to=f"/admin/connections/{id}")

    # ---- AD05. Two charts that could be one person, or be mixed up

    def newest(c, ctx): l = alike(c) if k.may("patients") else []; M = {r["key"]: r["body"] for r in store.find(c, "match")} if l else {}; return {"review": next((x for x in l if verdict(M.get(x))[1] in ("warn", "red")), l[0])} if l else {"review": "none"}
    @k.screen("AD05", needs=["patients", "match", "documents"], path="/admin/identity/<review>", find=newest)
    def two_charts(review):
        with k.seen() as c:
            l = alike(c); now = k.now(c)
            if not l: return k.desk("AD05", d.panel("Nobody to compare", d.txt("No two patients share a name, or a birth date and one of their names. FAITH looks again each time this page opens.")))
            if review not in l: return k.refuse("Two charts", code=404)
            A, B = (store.get(c, "patients", x) for x in review.split(":")); M = {r["key"]: r["body"] for r in store.find(c, "match")}; m = M.get(review); hist = store.history(c, "match", review); folks = {r["key"]: r["body"] for r in store.find(c, "patients")}; names = {y: f"{folks[y]['first']} {folks[y]['last']}" for x in l for y in x.split(":")}; why = lambda x, y: "Same name" if (x["first"], x["last"]) == (y["first"], y["last"]) else "Same birth date and " + ("last" if x["last"] == y["last"] else "first") + " name"
            n = {s: {r["p"]: r["n"] for r in c.execute("select patient_id p, count(distinct record_key) n from part where source = %s and patient_id = any(%s) group by 1", (s, review.split(":")))} for s in ("documents", "conversation", "orders") + (("claims",) if k.may("claims") else ())}; folk = c.execute("select person_id id, name, role from person where active and kind = 'person' and role in (select role from write_rule where source = 'match') and role in (select role from access_rule where source = 'patients') and role <> 'Founder' and person_id <> %s order by role", (g.me["person_id"],)).fetchall()
            for x in review.split(":"): k.note(c, "read", "Two charts side by side", x)
        a, b = looks(m); word, tone = verdict(m); same = lambda x, y: ("Same", "cyan") if x and x == y else ("Not on file", "mute") if not x or not y else ("Different", "red"); town = lambda p: (p.get("address") or "").split(",")[0]; last = lambda p: "•• " + p["phone"][-4:] if p.get("phone") else ""
        FACTS = [("Name", f"{A['first']} {A['last']}", f"{B['first']} {B['last']}"), ("Birth date", nice_day(A.get("birth_date")), nice_day(B.get("birth_date"))), ("Address", town(A), town(B)), ("Phone", last(A), last(B)), ("Member number", "•• " + (A.get("member_number") or "")[-4:], "•• " + (B.get("member_number") or "")[-4:]), ("Allergies", A.get("allergies"), B.get("allergies")), ("Branch", A.get("branch"), B.get("branch"))]
        agree = [x for x, y, z in FACTS if y and y == z]; differ = [x for x, y, z in FACTS if y and z and y != z]; ids = review.split(":")
        table = d.flush("Side by side", d.table(["", ids[0], ids[1], ""], [d.R(el("b", x), y or "Not on file", z or "Not on file", d.tag(*same(y, z))) for x, y, z in FACTS], stacks=True), d.tag(word, tone))
        what = {"documents": ("Pages", "In two charts, never mixed"), "conversation": ("Messages", "Each goes to its own number"), "orders": ("Orders", "Each doctor's own"), "claims": ("Claims", "Billing checks these")}
        touch = d.panel("What's in each chart", d.stack(d.grid(len(n), *[lead(what[s][0], f"{x.get(ids[0], 0)} and {x.get(ids[1], 0)}", what[s][1], "warn" if s == "claims" else "cyan") for s, x in n.items()]), d.txt("FAITH has never joined two charts and can't. If they're one person, the chart company joins them, and somebody reads both first.")))
        step = lambda i, t, u, c_: d.flex(el("span", str(i), cls="stepbox " + c_), d.sub(t, u), style="flex-wrap:nowrap;align-items:flex-start")
        done = lambda x: "mint" if x else "warn"; path = d.panel("How it gets settled", d.stack(step(1, "Kept apart", "Two charts, two lists of visits, two sets of medicines.", "mint"), step(2, f"First look{': ' + dict(SAID)[a['said']].lower() if a else ''}", f"{a['name']}, {stamp(a['at'])}. {a['checked']}" if a else "Somebody checks both against something outside the chart.", done(a)), step(3, f"Second look{': ' + dict(SAID)[b['said']].lower() if b else ''}", f"{b['name']}, {stamp(b['at'])}. {b['checked']}" if b else "Somebody else, who doesn't take the first person's word for it.", done(b) if a else "cyan"), step(4, "What happens next", {"mint": "Nothing changes. Say the birth date out loud before anything is given.", "violet": "Intake asks the chart company to join them. Both nurses read both medicine lists first."}.get(tone, "Until then, check two things about the patient before every visit and call."), "cyan")), d.tag(f"{l.index(review) + 1} of {len(l)}", "mute"))
        can = k.may_write("match"); ask = lambda title, hint: d.form(f"/admin/identity/{review}/look", d.say("said", title, options=[("", "Choose"), *SAID], need=True), d.say("checked", "What did you check it against?", rows=2, need=True, hint=hint), save="Write it down", back=f"/admin/identity/{review}")
        if not can: turn = d.txt("The director of nursing, the privacy officer or the compliance lead looks at these.")
        elif not a: turn = ask("What do you say?", "Something outside the chart, like an ID, a Medicare card or a call to each of them")
        elif not b and g.me["person_id"] != a["person"] and g.me["signed_in"] not in (a["person"], a.get("typed_by")): turn = ask("What do you say?", "Check it yourself. The first look is on the left, and you can disagree")
        elif not b: turn = j(d.form(f"/admin/identity/{review}/ask", d.say("who", "Who takes the second look?", options=[(x["id"], f"{x['name']}, {low(x['role'])}") for x in folk], need=True), save="Ask them"), d.txt(f"Asked {m['strength']['asked']['name']} on {stamp(m['strength']['asked']['at'])}.") if (m.get("strength") or {}).get("asked") else "")
        else: turn = d.form(f"/admin/identity/{review}/undo", d.say("why", "Why look again?", need=True), save="Start over", tone="", ask="Both looks stay on file, and two people look again. Go on?")
        side = d.panel("Second look" if a and not b else "Your look" if not a else "Settled" if tone not in ("red", "warn") else "Look again", d.stack(turn, d.note("Care doesn't wait for this", "Visits go on as planned. Ask for the full name and the birth date at every door, and before every medicine.", "warn")))
        others = d.flush("Every pair that could be mixed up", d.table(["Who", "What's the same", "Where it stands"], [d.R(d.sub(names[x.split(":")[0]] if names[x.split(":")[0]] == names[x.split(":")[1]] else " and ".join(names[y] for y in x.split(":")), x.replace(":", " and ")), why(*(folks[y] for y in x.split(":"))), d.tag(*verdict(M.get(x))), href=f"/admin/identity/{x}", on=x == review) for x in l], stacks=True), many(len(l), "pair"))
        log_ = d.flush("Everything written about this pair", d.table(["When", "Who", "What"], [[stamp(clock(h["known_at"])), h["name"], ("Started over: " + h["body"]["undone_at"]["why"]) if h["body"].get("undone_at") else "Asked for a second look" if "decided_by" not in h["body"] else dict(SAID)[(h["body"]["decided_by"].get("second") or h["body"]["decided_by"]["first"])["said"]]] for h in hist], empty="Nothing yet.", stacks=True), id="log") if request.args.get("view") == "log" else ""
        chart = d.dialog("charts", "Open a chart", d.stack(*[d.sheet_link(f"{names[x]}, {x}", k.url("CL01", patientId=x), "file") for x in ids if k.url("CL01", patientId=x)]))
        return k.desk("AD05", d.cols(1.65, 1, j(table, touch, log_, others), j(path, side)), actions=[d.btn("Open the charts", open="charts"), d.btn("Log", f"/admin/identity/{review}?view=log#log")], dialogs=[chart], ctx={"patientId": ids[0]})

    def pair(c, review):
        c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("match " + review,)); return review in alike(c)
    @k.change("/admin/identity/<review>/look", writes="match")
    def look_at_two(review):
        said, checked = request.form.get("said"), one("checked", 300)
        if said not in dict(SAID) or len(checked) < 8: return k.back("Pick what you say, and say what you checked it against. Nothing was saved.", again=True)
        with k.seen() as c:
            if not pair(c, review): return k.refuse("Two charts", code=404)
            m = store.get(c, "match", review); a, b = looks(m); now = k.now(c); me = dict(person=g.me["person_id"], typed_by=g.me["signed_in"], name=g.me["name"], at=now.isoformat(timespec="minutes"), said=said, checked=checked)
            if b: return k.back("Two people already looked. Start over if something changed.")
            if a and {g.me["person_id"], g.me["signed_in"]} & {a["person"], a.get("typed_by")}: return k.back("You took the first look, so somebody else takes the second. Nothing was saved.")
            A, B = (store.get(c, "patients", x) for x in review.split(":")); same = [t for t, f in (("Name", ("first", "last")), ("Birth date", ("birth_date",)), ("Address", ("address",)), ("Phone", ("phone",))) if all(A.get(x) == B.get(x) for x in f)]
            store.put(c, "match", review, dict(match_id=review, kind="Patient", records=review.split(":"), evidence_for=same, evidence_against=[t for t in ("Name", "Birth date", "Address", "Phone") if t not in same], decided_by=dict(first=a, second=me) if a else dict(first=me)), why="Looked at two charts"); k.note(c, "changed", "Looked at two charts", review.split(":")[0], pair=review, said=said)
        return k.back(("Written down. Both of you say the same, so it's settled." if a["said"] == said and said != "can't tell" else "Written down. Neither of you can tell, so it stays open." if a["said"] == said else "Written down. The two looks don't agree, so it stays open.") if a else "Written down. Now somebody else has to look.", to=f"/admin/identity/{review}")
    @k.change("/admin/identity/<review>/ask", writes="match")
    def ask_for_a_second(review):
        with k.seen() as c:
            who = c.execute("select person_id id, name from person where person_id = %s and active and role in (select role from write_rule where source = 'match') and role in (select role from access_rule where source = 'patients')", (request.form.get("who"),)).fetchone(); m = store.get(c, "match", review) if pair(c, review) else None; a, b = looks(m); now = k.now(c)
            if not a or b: return k.back("There's no first look to follow. Nothing was sent.")
            if not who or who["id"] in (a["person"], a.get("typed_by")): return k.back("Pick somebody who didn't take the first look. Nothing was sent.", again=True)
            store.put(c, "match", review, dict(strength=dict(asked=dict(person=who["id"], name=who["name"], at=now.isoformat(timespec="minutes"), by=g.me["person_id"]))), why="Asked for a second look"); k.note(c, "changed", "Asked for a second look", review.split(":")[0], pair=review, who=who["id"])
        with line.as_line(k.s, g.me["signed_in"]) as f: line.tell(f, f"PAIR-{review}-{now:%Y%m%dT%H%M}", who["id"], "Two charts to look at", f"{g.me['name']} asks you for a second look at two charts that could be mixed up. Open Settings, then Identity.", None, "They take the second look")
        return k.back(f"{who['name']} was asked, inside FAITH.", to=f"/admin/identity/{review}")
    @k.change("/admin/identity/<review>/undo", writes="match")
    def start_over(review):
        why = one("why", 200)
        if len(why) < 5: return k.back("Say why. Nothing was changed.", again=True)
        with k.seen() as c:
            if not pair(c, review) or not looks(store.get(c, "match", review))[0]: return k.back("There's nothing to start over.")
            now = k.now(c); store.put(c, "match", review, dict(decided_by={}, strength=None, undone_at=dict(mine(c, now), why=why)), why="Started over on two charts"); k.note(c, "changed", "Started over on two charts", review.split(":")[0], pair=review)
        return k.back("Started over. Both earlier looks stay in the log.", to=f"/admin/identity/{review}")

    # ---- AD06. Did it get there? Asking never sends anything again

    KIND = {"office": "A question to a doctor's office", "plan": "A request to a plan", "fax": "A fax", "supplier": "A supply order", "chart": "A signed note", "chart files": "A signed note"}
    def stands(x, look): return ("It got there", "mint") if x["reached"] else ("It never got there", "red") if x["never"] else ("They took it, and no word since", "warn") if x["receipt"] or look and look.get("found") else ("Nobody knows", "warn")
    def went(c): L = {r["key"]: r["body"] for r in store.find(c, "effect-check")}; return sorted((dict(x, look=L.get(x["id"]), stand=stands(x, L.get(x["id"]))) for x in c.execute("select * from sent_out()").fetchall()), key=lambda x: (x["stand"][1] == "mint", x["stand"][1] == "warn" and bool(x["look"]), x["sent"] or ""), reverse=False)
    def oldest(c, ctx): l = went(c); return {"intent": l[0]["id"] if l else "none"}
    @k.screen("AD06", needs=["connection", "effect-check"], path="/admin/effects/<intent>", find=oldest)
    def did_it_get_there(intent):
        with k.seen() as c:
            now = k.now(c); l = went(c); x = next((y for y in l if y["id"] == intent), None); hist = store.history(c, "effect-check", intent) if x else []; words = store.get(c, "conversation", x["key"]) if x and x["key"] and k.may("conversation") else None; k.note(c, "read", "Did it get there", x and x["patient"])
        open_ = [y for y in l if y["stand"][1] != "mint"]; kind = lambda y: KIND.get(y["service"], y["kind"]); who = lambda s: s.replace(" (made up)", "") if s in phones.COMPANIES else {"office": "A doctor's office", "plan": "The plan", "fax": "Paperbird Fax", "supplier": "Marlow Home Supply"}.get(s, "The chart" if s.startswith("chart") else s)
        rows = lambda q: d.table(["What went out", "Who took it", "When", "Did it get there?"], [d.R(kind(y) + (f" for {y['patient']}" if y["patient"] else ""), who(y["service"]), stamp(y["sent"]), d.tag(*y["stand"]), href=f"/admin/effects/{y['id']}", on=y is x) for y in q], empty="Nothing has gone out yet. Texts, faxes, orders and requests show here once they do.", stacks=True)
        every = request.args.get("view") == "all"; list_ = d.flush("Everything handed to somebody outside" if every else "No word back yet", rows(l[:200] if every else open_[:12]), many(len(l) if every else len(open_), "thing"), id="all")
        if not x: return k.refuse("Something that went out", code=404) if intent != "none" else k.desk("AD06", j(list_, d.panel("How this works", d.txt("Each thing that leaves gets its own number. Asking where it is looks that number up and never sends it again."))))
        word, tone = x["stand"]; looked = hist[-1]["body"] if hist else None; got = x["reached"] or x["never"]
        top = d.panel(f"{kind(x)}{' for ' + x['patient'] if x['patient'] else ''}", route(("Written", "Its own number", "mint"), ("Sent", stamp(x["sent"]), "mint"), ("Taken", who(x["service"]), "mint" if x["receipt"] or x["service"] not in phones.COMPANIES else "warn"), ("Reached them", stamp(x["reached"]) if x["reached"] else "It didn't" if x["never"] else "No word", "mint" if x["reached"] else "red" if x["never"] else "warn"), ("Did what it was for", "Nobody can prove that from here", "mute")), d.tag("Stand-in", "violet"))
        steps = [(x["sent"], "Sent", f"{who(x['service'])} took it" + (f", receipt {x['receipt']}" if x["receipt"] else ""), ("On its way", "cyan"))] + ([(x["reached"], "Word back", "It got there", ("Settled", "mint"))] if x["reached"] else [(x["sent"], "Word back", x["never"].rstrip("."), ("Needs a call", "red"))] if x["never"] else [(x["sent"], "Word back", "None yet", ("Wait", "warn"))]) + [(h["body"]["at"], f"{h['body']['by_name']} asked", h["body"]["said"], ("Settled", "mint") if h["body"].get("landed") else ("Wait", "warn")) for h in hist]
        tried = d.flush("What happened", d.table(["When", "Step", "What they said", ""], [[stamp(a), b, c_, d.tag(*t)] for a, b, c_, t in steps], stacks=True), d.tag("One number, sent once", "mute"))
        again = d.panel("Could it go again?", d.rows([("They take one number once", d.tag("Proved on the stand-in", "mint")), ("The first one can't still turn up", d.tag("It already did", "mint") if x["reached"] else d.tag("Not known", "warn")), ("It can be called back", d.tag("Nobody offers that", "mute"))]))
        side = d.panel("Where it stands", d.stack(lead("What can be proved", word, x["never"] or (f"Last asked {stamp(looked['at'])}" if looked else "Nobody has asked yet"), {"mint": "mint", "red": "red"}.get(tone, "warn")), d.rows([("Who looks into it", IS), ("Last asked", stamp(looked["at"]) if looked else "Not yet"), ("Times asked", str(len(hist)))]),
            d.note("Don't send it again" if not x["never"] else "A person calls instead", "The first one may still arrive. Finding nothing under its number isn't proof it's lost." if not got else "It's done. Sending it again would reach them twice." if x["reached"] else "Whoever wrote it picks another way to reach them. FAITH won't send this one again.", "warn" if not x["reached"] else "mint")), d.tag("Held", "red") if not got else d.tag("Settled", "mint") if x["reached"] else d.tag("Needs a call", "warn"))
        seen = d.dialog("what", "What was in it", d.stack(d.rows([("Its number", x["id"]), ("Taken by", who(x["service"])), ("Receipt", x["receipt"] or "None"), ("Branch", x["branch"] or "Not known")]), d.well(d.txt(words["words"], "")) if words and words.get("words") else d.txt("The words belong to the patient, and your job doesn't open them." if x["service"] in phones.COMPANIES or x["service"] == "Nobody answered" else "FAITH keeps the words on the patient's own page.")))
        ask = d.do("Ask where it is", f"/admin/effects/{x['id']}/check", "primary") if k.may_write("effect-check") and not x["reached"] else d.btn("Ask where it is", tone="primary", off="It already got there" if x["reached"] else "The information systems lead asks")
        return k.desk("AD06", j(top, d.cols(1.65, 1, j(tried, again, list_), side)), actions=[d.btn("What was in it", open="what"), d.btn("Everything sent", f"/admin/effects/{x['id']}?view=all#all"), ask], dialogs=[seen])

    def late(intent):
        """Asks the phone company about a number it already took. A yes that comes late goes on the first message, under its own number, once. Nothing here can send."""
        with line.as_line(k.s, g.me["signed_in"]) as f:
            line.lock(f, intent); x = next((y for y in f.execute("select * from sent_out()").fetchall() if y["id"] == intent), None); p = phones.practice(f)
            if not x or x["service"] not in phones.COMPANIES or x["service"] in p.get("down", []) or not x["taken"] or x["reached"] or x["never"]: return
            a = store.get(f, "conversation", x["key"])["about"]; got = phones.landed(f, p, a["way"], x["patient"] if a.get("to") != "helper" else None, None)
            if got["landed"]: store.put(f, "conversation", x["key"], dict(reached_phone_at=line.iso(line.now_of(f))), x["patient"], why="The company said later that it got there"); line.event(f, x["key"], "delivered", dict(receipt=x["receipt"], says="The company says it reached the phone, and said so late"), x["patient"], to=a.get("to"), channel=a["way"], by=x["service"])
    @k.change("/admin/effects/<intent>/check", writes="effect-check")
    def ask_where_it_is(intent):
        """Looks its number up on the other side. Nothing is sent, and finding nothing never clears the way to send again."""
        late(intent)
        with k.seen() as c:
            x = next((y for y in c.execute("select * from sent_out()").fetchall() if y["id"] == intent), None); now = k.now(c)
            if not x: return k.refuse("Something that went out", code=404)
            down = x["service"] in phones.practice(c).get("down", [])
            said = f"{x['service'].replace(' (made up)', '')} is down, so nobody answered" if down else "It got there" if x["reached"] else f"They have it, taken {stamp(x['taken'])}. No word that it reached anybody" if x["taken"] else "They have nothing under that number"
            store.put(c, "effect-check", intent, dict(mine(c, now), found=bool(x["taken"]) and not down, landed=bool(x["reached"]), said=said), why="Asked where something is"); k.note(c, "changed", "Asked where something is", x["patient"], found=bool(x["taken"]))
        return k.back(f"{said}. Nothing was sent again.", to=f"/admin/effects/{intent}")

    # ---- IN07. What should be here, beside what is

    @k.screen("IN07", needs=["connection"])
    def what_is_missing():
        b = here(); a = request.args
        with k.seen() as c: now = k.now(c); rows = c.execute("select * from tie(%s)", (b,)).fetchall(); P = standing(c, now); last = store.get(c, "looked-at", "sources"); k.note(c, "read", "What FAITH can't see", branch=b)
        T = {}
        for r in rows: t = T.setdefault(r["what"], dict(expected=0, arrived=0, since=r["since"], until=r["until"], parts=[])); t["expected"] += int(r["expected"]); t["arrived"] += int(r["arrived"]); t["parts"].append(r)
        short = lambda t: t["expected"] - t["arrived"]; gaps = sorted((x for x in TIES if x in T and short(T[x])), key=lambda x: (x != "visits", -short(T[x]))); on = a.get("row") if a.get("row") in T else gaps[0] if gaps else None; v = T.get("visits"); Q = lambda **q: "/intelligence/environment?" + urlencode({x: y for x, y in {"branch": b, **q}.items() if y})
        diff = lambda t: d.tag(f"{short(t):,} missing", "warn") if short(t) > 0 else d.tag(f"{-short(t):,} more than expected", "warn") if short(t) < 0 else d.tag("Matched", "mint"); days = lambda t: f"{short_day(t['since'].isoformat())} to {short_day(t['until'].isoformat())}"
        table = d.flush("What should be here, and what is", d.table(["What", "Should be", "Is here", "Difference"], [d.R(d.sub(TIES[x][0], days(T[x])), d.sub(f"{T[x]['expected']:,}", TIES[x][1]), d.sub(f"{T[x]['arrived']:,}", TIES[x][2]), diff(T[x]), href=Q(row=x), on=x == on) if x in T else d.R(el("b", TIES[x][0]), "Can't tell", "Nothing has come in to count yet", d.tag("Unknown", "mute")) for x in TIES] + [d.R(el("b", t), "Can't tell", w, d.tag("Unknown", "mute")) for t, w in BLIND], stacks=True), "Two different places, counted now")
        total = sum(abs(short(T[x])) for x in gaps); chart = P["chart"]
        top = d.stats(("Visits payroll paid", f"{v['expected']:,}" if v else "Can't tell", days(v) if v else "Payroll hasn't come in", "", Q(row="visits") if v else None), ("Visits in the chart", f"{v['arrived']:,}" if v else "Can't tell", "The same week", "cyan", Q(row="visits") if v else None), ("Not matched", f"{abs(short(v)):,}" if v else "Can't tell", "Nobody says a visit was missed" if v and short(v) else "Every visit is in both" if v else "", "warn" if v and short(v) else "mint" if v else "", Q(row="visits") if v else None), ("The chart last came", stamp(chart["last"]) if chart["last"] else "Never", "It's stopped" if chart["state"] == "Stopped" else chart["state"], "red" if chart["tone"] == "red" else ""))
        if on:
            t = T[on]; name, said, have, pipe, leans = TIES[on]; off = short(t); own = PIPES[pipe]["owner"] if pipe else "Branch manager"
            split = d.table(["Job", "Paid", "In the chart", ""], [[TITLE.get(r["part"], r["part"]), f"{r['expected']:,}", f"{r['arrived']:,}", diff(dict(expected=int(r["expected"]), arrived=int(r["arrived"])))] for r in t["parts"]], stacks=True) if on == "visits" else ""
            side = d.panel(name, d.stack(d.tag({"visits": "Not a missed visit", "notes": "Not an unwritten note"}.get(on, "Not proof that nothing happened"), "warn") if off else d.tag("Matched", "mint"), d.sub(f"{abs(off):,} {'more' if off < 0 else 'fewer'} here than {said[0].lower() + said[1:]}" if off else "The two places agree", days(t)), d.note("Find the record first" if off else "What this proves", f"Ask the {low(own)} for the missing ones by number. A record that hasn't come in and care that didn't happen look the same from here." if off else "Both places have the same number. A mistake made in both wouldn't show.", "cyan"),
                d.rows([("The connection", P[pipe]["state"] if pipe else "FAITH's own list"), ("How much is here", f"{t['arrived']:,} of {t['expected']:,}"), ("Who looks into it", own), ("Next check", "Each time this page opens")]), d.btn("Open the connections", k.url("AD03") or "/", "") if k.may_open("AD03") else ""))
            detail = d.flush("The same week, by job", split, "No names here", id="split") if split else ""
        else: side = d.panel("Nothing's missing" if T else "Nothing to compare yet", d.stack(d.note("Every place that gives a total agrees", "The ones marked unknown give none, so FAITH can't tell about those.", "mint") if T else d.note("FAITH can't tell", "No visits, faxes or payroll have come in, so there's nothing to count and nothing to count it against.", "cyan"), d.rows([("Next check", "Each time this page opens")]))); detail = ""
        leaning = d.panel("What leans on what's missing", d.grid(3, *[d.sub(TIES[x][4][0], f"{TIES[x][0]}: {abs(short(T[x])):,} not matched") for x in gaps[:3]]) if gaps else d.txt("Nothing has come in yet, so nothing leans on it.") if not T else d.txt("Nothing, as of now. FAITH doesn't hold a count back when a record is late, so look here before you lean on one."))
        note = d.txt("FAITH doesn't hold these back by itself. Whoever uses them checks here first.") if gaps else ""
        return k.desk("IN07", j(top, d.cols(1.65, 1, j(table, detail, leaning, note), side)), actions=[pick("/intelligence/environment", b), d.btn(f"As of {now:%-I:%M %p}", Q()), d.btn("Look into the gap", Q(row=gaps[0]), "primary") if gaps else d.btn("Look into the gap", tone="primary", off="Nothing is missing" if T else "Nothing has come in yet")])
