"""What Medicare took and what it turned down (QA01, QA02), Medicare's own numbers beside ours (QA03, QA05), the patient survey (QA04), one change at a time and whether it
worked (QA06), a report a person can hand over (QA07), and what SHP does and where it is here.

Three kinds of number show on these pages and they never meet in one figure (HH-669):

    medicare   what Medicare published, read as text from rules/medicare/published and shown to its last digit. No line of code here turns one of these into a number
               except to draw the length of its own bar
    ours       the agency's own patients, counted by engine/measures.py. Every one opens to its patients
    reports    the agency's own made-up Medicare reports, as they came

A receipt here is what Medicare said about one sending. FAITH never says something was accepted without the answer in the record."""
import csv, functools, io, json, os, re
from collections import Counter, defaultdict
from datetime import timedelta
from math import comb
from urllib.parse import quote, urlencode
import psycopg
from flask import g, make_response, request
from .. import access, store
from ..engine.lines import many
from ..engine.measures import BACK, LIVE, WHOLE
from ..engine.partners import LUCK, luck
from ..kernel import SAFE
from ..rules import library
from ..rules.dates import day, moment
from ..ui import desk as d
from ..ui.html import el, j
from ..words import nice_day, short_day
from .growth import new
from .measures import REVIEW, add, counts, direction, gauge, goes, records as rows_of, things
from .partners import clock, plain, said
from .stuck import BRANCHES, FEW, who

LOOK = 30          # days before a project is counted again, unless its owner picks another day. Claude's own number
SIZE = 10
OURS = {"M03.10": "Discharge function met", "OM-DTC": "Discharged to the community", "M03.02": "Hospital stay in the first 60 days"}          # the made-up Medicare report that's about the same thing as one of our counts
ABOUT = [("fall", "M03.06"), ("first visit", "OM-01T"), ("unsigned order", "M04.04")]          # what the board looked at, and the count that says whether it got better
SAID = {"accepted": ("Accepted", "mint"), "rejected": ("Turned down", "red"), "waiting": ("No answer yet", "warn"), "unclear": ("Can't tell", "violet"), "send": ("Not sent yet", "cyan"), "late": ("Not sent, and late", "red")}
WORRY = ("rejected", "waiting", "unclear")
NEXT = {"go": "Keep going, and look again", "keep": "Make it the way we work", "stop": "Stop it"}

# ---- Medicare's files, as text

@functools.lru_cache
def published():
    """{about, nation: {column: (text, file)}, states: {code: {plain name: text}}}. The files are never changed. A number leaves here as the characters in the file."""
    at = os.path.join(library.HERE, "medicare", "published"); about = json.load(open(os.path.join(at, "about.json"), encoding="utf-8")); nation, states = {}, {}
    for x in about["files"]:
        with open(os.path.join(at, x["file"]), encoding="utf-8", newline="") as h: rows = list(csv.DictReader(h))
        if "State" in rows[0]: states = {r["State"]: r for r in rows}; about["state_file"] = x
        else: nation.update({n: (v, x) for n, v in rows[0].items() if n != "Country"})
    return dict(about=about, nation=nation, states=states, plain={x["column"]: x for x in about["columns"]})
def national(column): return published()["nation"].get(column, (None, None))[0]
def stately(code, column):
    """The state file's own number for the same thing. Its spending column has a longer name, so it's found by what it says in plain words."""
    r = published()["states"].get(code)
    if not r: return None
    return r[column] if column in r else next((r[x["column"]] for x in published()["about"]["columns"] if x["column"] in r and x["plain"] == published()["plain"][column]["plain"]), None)
def exact(text, column, place, cls="", tag="b"): return el(tag, text, cls=cls or None, data_medicare=column, data_place=place)
def when_published(x, today):
    later = day(x["released"]) > today
    return f"Medicare published it {nice_day(x['released'])}." + (f" That's after this agency's own day, {nice_day(today.isoformat())}. The numbers are real and the agency isn't, so nobody here could have had them yet." if later else "")
def table_of(name):
    with open(os.path.join(library.HERE, "quality", name), encoding="utf-8", newline="") as h: return list(csv.DictReader(h))

# ---- Small things

def share(n, of):
    """One place after the point. It never rounds up to all of them or down to none, because one that was turned down matters."""
    if of < FEW: return f"{n} of {of}"
    if d.cant_say(): return "Can't tell"          # some of what it counts didn't come in
    t = f"{100 * n / of:.1f}".removesuffix(".0"); return "99.9%" if t == "100" and n < of else "0.1%" if t == "0" and n else t + "%"
def quarter(t): return f"{t[:4]}-Q{(int(t[5:7]) + 2) // 3}"
def in_words(q): return f"Q{q[-1]} {q[:4]}" if "Q" in q else nice_day(q) if len(q) == 10 else "Every month"
def month(t): return f"{moment(t + '-01'):%B %Y}"
def bar(label, width, text, tone="cyan", href=None): return el("a" if href else "div", el("span", label), el("div", el("i", cls=tone, style=f"width:{max(0, min(100, width)):.2f}%"), cls="trackline", style="height:10px", aria_hidden="true"), el("b", text, cls=tone), cls="barrow q-bar", href=href)
def banner(over, value, under, tone="cyan"): return d.wrap("banner", d.wrap("muted small strong", over), d.wrap("bigline " + tone, value), d.wrap("small muted", under))
def wrong(id, r): return r[1] != (LIVE[id]["better"] == "higher")

# ---- What Medicare said about each assessment

def receipts(c, today, branch=""):
    """Each assessment once. An answer belongs to the sending it's about, so a late no to the first sending can't undo a yes to the second."""
    clocks = {r["key"].split(":", 2)[2]: r["body"] for r in c.execute("select record_key key, body from worked_out where source = 'clock' and split_part(record_key, ':', 2) = 'send'")}; out = {}
    for r in c.execute("""select record_key key, patient_id patient, branch, known_at, body->>'reason_name' kind, body->>'started' started, body->>'completed' completed, body->>'sent_to_medicare' sent, body->>'medicare_reply' reply
            from part where source = 'assessments' and (%s = '' or branch = %s) order by known_at, part_id""", (branch, branch)):
        x = out.setdefault(r["key"], dict(key=r["key"], patient=r["patient"], branch=r["branch"], kind=None, started=None, completed=None, sent={}))
        for f in ("kind", "started", "completed"): x[f] = r[f] or x[f]
        if not r["sent"] and not r["reply"]: continue
        on = r["sent"] or max(x["sent"], default=r["known_at"].isoformat()[:10]); s = x["sent"].setdefault(on, dict(on=on, reply=None, known=r["known_at"])); s.update(reply=r["reply"] or s["reply"], known=r["known_at"])
    for x in out.values():
        t = clocks.get(x["key"]) or {}; last = x["sent"][max(x["sent"])] if x["sent"] else None; said_ = (last and last["reply"] or "").strip(); x.update(last=last, sent=[x["sent"][n] for n in sorted(x["sent"])], due=(t.get("due") or "")[:10] or None, says=t.get("if_late"), job=(t.get("who") or ["Patient care manager"])[0], quarter=quarter(x["completed"]) if x["completed"] else None)
        x["late"] = bool(x["due"] and not last and day(x["due"]) < today); x["state"] = ("late" if x["late"] else "send") if not last else "waiting" if not said_ else "accepted" if said_.lower() == "accepted" else "rejected" if said_.lower().startswith("reject") else "unclear"
        x["why"] = (re.sub(r"^rejected\W*", "", said_, flags=re.I) or None) if x["state"] == "rejected" else said_ if x["state"] == "unclear" else None
    return [x for x in out.values() if x["completed"]]

# ---- One change, counted before and after

def project_months(rows):
    """Monthly counts after a change. Never replace the saved baseline with a later rolling window."""
    by_month = defaultdict(lambda: [0, 0])
    for r in rows:
        bucket = by_month[r[6][:7]]
        bucket[0] += int(r[2])
        bucket[1] += 1
    return [[key, *pair] for key, pair in sorted(by_month.items())]

def project_delta(pts):
    if pts == 0: return "No change"
    size = "Less than 0.1" if abs(pts) < .05 else f"{abs(pts):.1f}".removesuffix(".0")
    return f"{size} percentage point{'' if size == '1' else 's'} {'higher' if pts > 0 else 'lower'}"

def judge(id, then, since, days):
    """What went wrong before and since, and whether luck could give the same. then and since: [went wrong, out of]. days: how many each covers, for a plain count with nothing to be a share of."""
    (x, n), (y, q) = then, since
    if LIVE[id]["way"] == "count":
        if not days[1]: return "waiting", "Nothing has happened since it began."
        p, t = days[1] / sum(days), x + y; low = sum(comb(t, i) * p ** i * (1 - p) ** (t - i) for i in range(y + 1)); high = sum(comb(t, i) * p ** i * (1 - p) ** (t - i) for i in range(y, t + 1)); down, up = y * days[0] < x * days[1], y * days[0] > x * days[1]
    else:
        if not q or not n: return "waiting", "Nothing has come up to count since it began."
        down, up = y * n < x * q, y * n > x * q; low, high = luck(x, [(n, x + y, n + q)]), luck(y, [(q, x + y, n + q)])
    if down: return ("better", "Less went wrong, by more than luck would explain.") if low <= LUCK else ("maybe", "Less went wrong. With counts this small it could still be luck.")
    if up: return ("worse", "More went wrong, by more than luck would explain.") if high <= LUCK else ("maybe worse", "More went wrong. With counts this small it could still be luck.")
    return "same", "It hasn't moved."
TONES = {"better": ("Better", "mint"), "maybe": ("Could be luck", "cyan"), "worse": ("Worse", "red"), "maybe worse": ("Could be luck", "warn"), "same": ("No change", "mute"), "waiting": ("Counting", "cyan")}
def worked(work):
    """What the change costs each week. [[whose time, minutes before, minutes now]]. Only lines timed at both ends can be added up."""
    both = [w for w in work if w[1] is not None and w[2] is not None]; return sum(w[1] for w in both), sum(w[2] for w in both), len(both), len(work) - len(both)
def minutes(n): return "Not timed" if n is None else f"{n:,} min"
def signed(n): return f"+{n:,} min" if n > 0 else f"−{-n:,} min" if n else "The same"

def routes(app, k):
    def mine(): return BRANCHES if g.me["branch"] in (None, "", "All") else (g.me["branch"],)
    def where(name="branch"): b = request.args.get(name); return b if b in mine() else (mine()[0] if len(mine()) == 1 else "")
    def label(b): return f"{b} branch" if b else "All branches"
    def pick(b, Q): return d.wrap("flex q-pick", *[d.btn(x or "All branches", Q(branch=x), "primary" if (b or "") == x else "", aria_current="true" if (b or "") == x else None) for x in ("", *mine())]) if len(mine()) > 1 else ""
    def stopped(c): t = c.execute("select chart_stopped t, now_at n from agency_clock").fetchone(); return t["t"] if t["t"] and t["t"] <= t["n"] else None
    def surveys(c): return sorted(({**r["body"], "came": r["last_known"]} for r in store.find(c, "patient-survey-by-month")), key=lambda x: x["month"]) if k.may("patient-survey-by-month") else []
    def projects(c): return sorted(({"key": r["key"], **r["body"]} for r in store.find(c, "improvement") if r["body"].get("measure") in LIVE and r["body"].get("start") and (r["body"]["branch"] in mine() or len(mine()) > 1)), key=lambda x: x["started_at"], reverse=True)

    # ---- QA01, every program on one page

    @k.screen("QA01", needs=["measure", "assessments"])
    def programs():
        k.fresh(whole=True); b = where()
        with k.seen() as c:
            now = k.now(c); today = now.date(); cut = stopped(c); l = receipts(c, today, b); sent = add([x for y, x in counts(c, ["M16.10"])["M16.10"].items() if not b or y == b]); wave = (surveys(c) or [None])[-1]; going = [x for x in projects(c) if x["state"] == "open"] if k.may("improvement") else []; k.note(c, "read", "Quality programs", branch=b or "All")
        qs = sorted({x["quarter"] for x in l}, reverse=True); q = request.args.get("quarter") if request.args.get("quarter") in qs else quarter(today.isoformat()); Q = lambda **z: "/quality/programs?" + urlencode({x: y for x, y in {"quarter": q, "branch": b, **z}.items() if y}); at = lambda batch, show: f"/quality/submissions/{batch}?" + urlencode({x: y for x, y in {"show": show, "branch": b}.items() if y})
        n = Counter(x["state"] for x in l if x["quarter"] == q); gone = sum(n[s] for s in ("accepted", *WORRY)); left = sorted((x for x in l if x["state"] in ("send", "late")), key=lambda x: x["due"] or "9"); late = sum(x["late"] for x in left); no = [x for x in l if x["state"] == "rejected"]; ask = [x for x in l if x["state"] in ("waiting", "unclear")]; soonest = left[0]["due"] if left else None
        look = min((x["again_on"] for x in going), default=None); star = published()["about"]["files"][0]
        tiles = d.stats(("Medicare accepted", f"{n['accepted']:,} / {gone:,}", f"{n['rejected']} turned down • {n['waiting'] + n['unclear']} with no answer · {in_words(q)}", "warn" if any(n[t] for t in WORRY) else "mint" if gone else "cyan", at(q, "all")), ("Still to send", f"{len(left):,}", (f"{late} past the 30 days" if late else f"The first is due {short_day(soonest)}" if soonest else "Dates unavailable" if left else "All submitted") + " · All quarters", "red" if late else "cyan", at("all", "send")),
            *([("Patient survey", f"{wave['answered']} / {wave['sent']}", f"Answered • {month(wave['month'])}", "violet", k.url("QA04", wave=wave["month"]))] if wave else []), ("Improvement projects", len(going), f"Next look {short_day(look)}" if look else "None open", "cyan", "/quality/projects/all"))
        line = lambda name, window, tag, act, owner, href: d.R(name, window, tag, act, owner, href=href)
        table = d.flush("What's due and who has it", d.table(["Program", "When", "Where it stands", "What's next", "Who has it"], [
            line("Medicare quality reporting", in_words(q) if all(x["quarter"] == q for x in no or ask) else "More than one quarter", d.tag(f"{len(no)} turned down", "red") if no else d.tag(f"{len(ask)} with no answer", "warn") if ask else d.tag("Nothing turned down", "mint"), "Correct them and send again" if no else "Ask Medicare what happened" if ask else "Nothing to fix", (no or ask or [{"job": "Patient care manager"}])[0]["job"], at("all", "needs") if no or ask else at(q, "all")),
            line("Assessments", f"By {short_day(soonest)}" if soonest else "Nothing waiting", d.tag(f"{len(left):,} to send", "red" if late else "cyan") if left else d.tag("All sent", "mint"), "Send the oldest first" if left else "Nothing to send", "Patient care manager", at("all", "send")),
            *([line("Patient survey", month(wave["month"]), d.tag("Results are in", "violet"), "Read what people wrote", "Quality lead", k.url("QA04", wave=wave["month"]))] if wave else []),
            line("Value-based score", str(today.year), d.tag("Can't be worked out", "warn"), "See what's missing", "Quality lead", "/quality/previews?for=score#inputs"), line("Quality stars", f"{moment(star['released']):%B %Y} release", d.tag("Medicare's numbers only", "cyan"), "Look at the nation and a state", "Quality lead", k.url("QA05")),
            line("Improvement projects", f"Next look {short_day(look)}" if look else "None planned", d.tag(f"{len(going)} open", "mint") if going else d.tag("None open"), "Count it again" if going else "Start one", going[0]["owner_role"] if len(going) == 1 else "Whoever took each one" if going else "Quality lead", "/quality/projects/all")], stacks=True), d.btn("Show deadlines", open="deadlines"))
        below = d.note(f"{many(len(no), 'record')} {'needs' if len(no) == 1 else 'need'} a correction", "What was sent stays as it was. The corrected one goes separately, and it's only done when Medicare says yes to it.", "red") if no else d.note("Medicare hasn't turned anything down", f"{many(len(left), 'finished assessment')} still {'has' if len(left) == 1 else 'have'} to go. The first has to be there by {short_day(soonest)}." if left else "Everything finished has been sent.", "mint")
        fail = d.note("The chart isn't answering", f"Nothing sent or answered after {clock(cut)} is here, so there's no share until it's back. These counts are good up to then.", "warn") if cut else ""
        pending = n["waiting"] + n["unclear"]
        if cut:
            ring = ""
        elif d.cant_say():
            ring = d.note("Can't tell the acceptance rate", "Some records didn't come in. Check the available replies below.", "warn")
        elif not gone:
            ring = d.txt(f"No submissions for assessments finished in {in_words(q)}")
        else:
            dial = d.ring(100 * n["accepted"] / gone, share(n["accepted"], gone), "warn" if n["rejected"] or pending else "mint", 108) if gone >= FEW else ""
            ring = d.flex(dial, d.stack(d.sub(f"{n['accepted']:,} accepted of {gone:,} sent", f"Assessments finished in {in_words(q)}"),
                          el("b", f"{n['rejected']:,} rejected · {pending:,} without a clear reply")))
        hold = {s: el("a", d.tag(f"{n[s]:,}", SAID[s][1]), href=at(q, s), aria_label=f"{n[s]} {SAID[s][0].lower()}") for s in ("accepted", *WORRY)}
        right = d.panel("What Medicare said", d.stack(fail, ring, d.rows([(SAID[s][0], hold[s]) for s in ("accepted", "rejected", "waiting")] + ([(SAID["unclear"][0], hold["unclear"])] if n["unclear"] else [])), gauge("M16.10", sent, b), d.note("Find out before sending again", f"{many(len(ask), 'record')} went and {'has' if len(ask) == 1 else 'have'} no yes or no yet. Ask what happened to the first one before anybody sends a second.", "warn") if ask else d.note("Only Medicare's answer counts", "A record is accepted when the answer is in the chart. Sending it isn't enough.")), in_words(q))
        more = [(t, k.url(s)) for s, t in (("DOQ", "The record, beside the care"), ("LOP", "What each episode taught"), ("ACC", "Who we say yes to"), ("QA07", "Build a report"), ("SHP", "What SHP does, and where it is here"))]
        due = Counter(x["due"] for x in left if x["due"]); deadlines = d.dialog("deadlines", "Deadlines", d.stack(el("p", "Each finished assessment goes to Medicare within 30 days. These are the next days when that runs out."), d.rows([(nice_day(x), el("a", many(m, "assessment"), href=at("all", "send") + "&due=" + x, cls="red" if day(x) < today else "cyan")) for x, m in sorted(due.items())[:12]]) if due else "Nothing is waiting to go.", d.rows([("Improvement projects to look at", short_day(look))]) if look else ""))
        quarters = d.dialog("quarters", "Pick a quarter", d.stack(el("p", "An assessment counts in the quarter it was finished."), *[d.sheet_link(in_words(x) + (" so far" if x == quarter(today.isoformat()) else ""), Q(quarter=x), "calendar") for x in qs]))
        return k.desk("QA01", j(pick(b, Q), tiles, d.cols(1.8, 1, d.stack(table, below, d.panel("Also about quality", d.wrap("flex", *[d.btn(t, u) for t, u in more if u]))), right)), actions=[d.btn(in_words(q), open="quarters"), d.btn("Review exceptions", at("all", "needs"), "primary") if no or ask else d.btn("Review unsent assessments", at("all", "send"), "primary")], dialogs=[deadlines, quarters])

    # ---- QA02, one receipt at a time

    @k.screen("QA02", needs=["assessments", "measure"], find=lambda c, ctx: dict(batch=quarter(k.now(c).isoformat())))
    def submissions(batch):
        k.fresh(whole=True); a = request.args; b = where()
        if batch != "all" and not re.fullmatch(r"\d{4}-Q[1-4]|\d{4}-\d\d-\d\d", batch): return k.refuse("A group of assessments that isn't there", None, 404)
        with k.seen() as c:
            today = k.now(c).date(); every = receipts(c, today, b); cut = stopped(c); whole = [x for x in every if batch == "all" or x["quarter"] == batch or any(s["on"] == batch for s in x["sent"])]; groups = {**{s: (s,) for s in SAID}, "needs": WORRY, "send": ("send", "late"), "all": tuple(SAID)}
            show = a.get("show") if a.get("show") in groups else next((s for s in ("needs", "send") if any(x["state"] in groups[s] for x in whole)), "all")
            due = a.get("due", "") if show == "send" else ""
            if due:
                try: due = day(due).isoformat()
                except ValueError: return k.refuse("An assessment deadline", None, 404)
            l = [x for x in whole if (not due or x["due"] == due) and x["state"] in groups[show] and (show != "all" or x["last"])]
            l.sort(key=lambda x: (x["due"] or "9", x["key"]) if show == "send" else (WORRY.index(x["state"]), x["last"]["on"], x["key"]) if show == "needs" else (x["state"] not in WORRY, x["last"] and [-int(n) for n in x["last"]["on"].split("-")] or [], x["key"]))
            n = max(1, -(-len(l) // SIZE)); p = min(max(1, int(a["p"]) if a.get("p", "").isdecimal() else 1), n); part = l[(p - 1) * SIZE:p * SIZE]; sel = next((x for x in l if x["key"] == a.get("for")), part[0] if part else None); names = who(c, {x["patient"] for x in part + [sel]} if sel else ()); past = store.history(c, "assessments", sel["key"]) if sel else []; k.note(c, "read", "What Medicare said about an assessment", sel and sel["patient"], showing=show, count=len(l))
        Q = lambda **z: f"/quality/submissions/{batch}?" + urlencode({x: y for x, y in {"show": show, "branch": b, "due": due if "show" not in z else "", **z}.items() if y}); kinds = Counter(x["state"] for x in whole); size = {"needs": sum(kinds[s] for s in WORRY), "send": kinds["send"] + kinds["late"], "accepted": kinds["accepted"], "all": sum(bool(x["last"]) for x in whole)}
        tabs = d.wrap("flex q-pick", *[d.btn(f"{t} ({size[s]:,})", Q(show=s), "primary" if show == s else "", aria_current="true" if show == s else None) for s, t in (("needs", "Needs a look"), ("send", "Still to send"), ("accepted", "Accepted"), ("all", "Everything sent"))])
        bar_ = d.wrap("between q-bars", tabs, pick(b, Q))
        if due: bar_ = d.stack(bar_, d.flex(el("b", f"Due {nice_day(due)}"), d.link("Show all deadlines", Q(due=""))))
        reasons = any(x["state"] in WORRY for x in part)
        def one(x): word, tone = SAID[x["state"]]; return d.R(d.sub(names.get(x["patient"], x["patient"]), f"{x['kind']} · {x['branch']}"), short_day(x["last"]["on"]) if x["last"] else f"Due {short_day(x['due'])}" if x["due"] else "Not yet", d.tag(word, tone), *([(x["why"] or "")[:1].upper() + (x["why"] or "")[1:] or {"rejected": "The record doesn't say why", "waiting": "Nothing came back"}.get(x["state"], "")] if reasons else []), x["job"] if x["state"] != "accepted" else "Done", href=Q(**{"for": x["key"], "p": p if p > 1 else ""}), on=x is sel)
        empty = "No assessments are waiting for this deadline." if due else {"needs": "No submissions need a response.", "send": "All completed assessments have been submitted."}.get(show, "No submissions match this filter.")
        table = d.flush(f"{in_words(batch)}, {'still to send' if show == 'send' else 'sent to Medicare'}", j(d.table(["Assessment", "Sent" if show != "send" else "When", "Medicare said" if show != "send" else "Where it stands", *(["Why"] if reasons else []), "Who has it"], [one(x) for x in part], empty=empty, stacks=True), d.wrap("pad flex", d.btn("Previous page", Q(p=p - 1), off=None if p > 1 else "This is the first page"), d.btn("Next page", Q(p=p + 1), off=None if p < n else "This is the last page"), d.txt(f"Page {p} of {n}")) if n > 1 else ""), d.tag("Exceptions only" if show == "needs" else f"{len(l):,}", "warn" if show == "needs" and l else "mute"), id="receipts", data_total=len(l))
        if not sel: return k.desk("QA02", j(bar_, table), actions=[d.btn("Submission dates", open="days")], dialogs=[days_dialog(every, batch, b)])
        last = sel["last"]; chart = k.url("CL05", assessmentId=sel["key"]); pt = k.url("CL01", patientId=sel["patient"]); word, tone = SAID[sel["state"]]; name = names.get(sel["patient"], sel["patient"])
        dates = d.panel(f"{name}, {sel['kind'].lower()}", d.stack(d.wrap("q-two", d.field("Finished", nice_day(sel["completed"])), d.field("Sent to Medicare", nice_day(last["on"]) if last else "Not yet")),
            d.note(f"Medicare turned it down" + (f": {sel['why']}" if sel["why"] else ""), f"The {sel['job'].lower()} asks whoever did the assessment to correct it. What was sent stays as it was." + ("" if sel["why"] else " The record doesn't say why, so ask Medicare for the reason first."), "red") if sel["state"] == "rejected" else d.note("Nothing came back", "Find out what happened to this one before anybody sends another.", "warn") if sel["state"] == "waiting" else d.note(f"Medicare's answer was “{sel['why']}”", "That isn't a yes or a no FAITH knows. Read the answer before anybody sends it again.", "violet") if sel["state"] == "unclear"
            else d.note("Medicare has it", f"It went {(day(last['on']) - day(sel['completed'])).days} days after it was finished. The limit is 30.", "mint") if sel["state"] == "accepted" else d.note("It's late" if sel["late"] else f"It has to go by {short_day(sel['due'])}" if sel["due"] else "It hasn't gone", (sel["says"] or "Each finished assessment goes to Medicare within 30 days."), "red" if sel["late"] else "cyan"), d.flex(d.btn("Open the assessment", chart) if chart else "", d.btn("Open the patient", pt) if pt else "")))
        events = [(sel["started"], "Assessment started"), (sel["completed"], "Finished")] + [e for s in sel["sent"] for e in ((s["on"], "Sent" if s is sel["sent"][0] else "Sent again"), (None, d.tag("Accepted" if (s["reply"] or "").lower() == "accepted" else "Turned down" if (s["reply"] or "").lower().startswith("reject") else s["reply"], "mint" if (s["reply"] or "").lower() == "accepted" else "red")) if s["reply"] else (None, d.tag("No answer yet", "warn")))]
        history = d.panel("What happened", d.stack(d.rows([(nice_day(t) if t else "Medicare said", v) for t, v in events if t or v]), d.txt("The record holds the day it went and the answer. It doesn't hold the hour, or the day the answer came.")), f"{many(len(sel['sent']), 'time')} sent" if sel["sent"] else "")
        check = d.panel("Before it goes again" if sel["state"] == "rejected" else "Where it stands", d.stack(d.rows([("Medicare's answer", d.tag(word, tone)), *([("The reason", sel["why"] or "Not in the record"), ("Who fixes it", sel["job"]), ("What was sent", "Kept as it was")] if sel["state"] == "rejected" else [("Who has it", sel["job"])] if sel["state"] != "accepted" else []), ("Last changed", clock(past[-1]["known_at"]) if past else "Not known")]), d.note("It isn't done until Medicare says yes", "A corrected one that was sent still counts as open here.", "warn") if sel["state"] in WORRY else "", d.txt("FAITH doesn't send anything to Medicare. It reads what the chart says was sent and what came back.")))
        fail = d.note("The chart isn't answering", f"Nothing sent or answered after {clock(cut)} is here.", "warn") if cut else ""
        act = d.btn("Prepare correction", chart, "primary") if sel["state"] == "rejected" and chart else d.btn("Prepare correction", off="Medicare hasn't turned this one down", tone="primary")
        return k.desk("QA02", j(bar_, fail, d.cols(1.5, 1, d.stack(table, dates), d.stack(history, check))), actions=[d.btn("View source", chart) if chart else "", d.btn("Submission dates", open="days"), act], dialogs=[days_dialog(every, batch, b)])
    def days_dialog(l, batch, b):
        n, ok = Counter(s["on"] for x in l for s in x["sent"]), Counter(s["on"] for x in l for s in x["sent"] if (s["reply"] or "").lower() == "accepted"); tail = f"?show=all&branch={b}" if b else "?show=all"
        return d.dialog("days", "Submission dates", d.stack(d.rows([(el("a", nice_day(t), href=f"/quality/submissions/{t}{tail}"), f"{ok[t]} of {n[t]} accepted") for t in sorted(n, reverse=True)[:20]]) if n else "Nothing has gone yet.", d.txt("The last 20 days that had any.") if len(n) > 20 else "", d.sheet_link("Every month", "/quality/submissions/all" + tail, "calendar")))

    # ---- QA03, what would make a star or a score, and what's missing

    def pick_state(name="state", value=""): return d.say(name, "A state to look at", options=[("", "Pick a state"), *sorted(((x, n) for x, n in published()["about"]["places"].items() if x in published()["states"]), key=lambda t: t[1])], value=value)
    def chosen(): s = request.args.get("state", ""); return s if s in published()["states"] else ""
    def place(s): return published()["about"]["places"].get(s, s)
    def sources(today):
        return d.dialog("sources", "Where Medicare's numbers come from", d.stack(*[d.wrap("stack", d.sub(x["title"], x["publisher"]), d.rows([("Published", nice_day(x["released"])), ("Last changed by Medicare", nice_day(x["modified"])), ("Months it covers", x["period"] or "Not in the file")]), d.txt(x["period_says"] + "."), d.wrap("small muted q-address", x["address"])) for x in published()["about"]["files"]], d.note("Nothing is rounded or changed", "FAITH keeps Medicare's files as they were downloaded and shows each number the way it's written there. " + when_published(published()["about"]["files"][0], today))))
    def own_reports(c):
        """{measure: {quarter: its row}}, as the made-up reports came."""
        out = defaultdict(dict); [out[r["body"]["measure"]].__setitem__(r["body"]["period"], r["body"]) for r in store.find(c, "medicare-reports")] if k.may("medicare-reports") else None; return out

    @k.screen("QA03", needs=["measure"])
    def previews():
        k.fresh(whole=True); a = request.args; st = chosen(); what = "score" if a.get("for") == "score" else "stars"
        with k.seen() as c: today = k.now(c).date(); mine_ = own_reports(c); said_ = surveys(c); k.note(c, "read", "Stars and the value-based score")
        rows = table_of("rating-inputs.csv"); Q = lambda **z: "/quality/previews?" + urlencode({x: y for x, y in {"for": what if what == "score" else "", "state": st, **z}.items() if y}); need = {w: [r for r in rows if r[x] == "yes"] for w, x in (("stars", "stars"), ("score", "value_based"))}; have = {w: sum(r["state"] == "here" for r in l) for w, l in need.items()}; got = sum(x["answered"] for x in said_); star = "Quality of Patient Care Star Rating"; f = published()["about"]["files"][0]
        basis = lambda w: el("a", f"{have[w]} of {len(need[w])} inputs are here", href=Q(**{"for": w if w == "score" else ""}) + "#inputs", cls="cyan")
        top = d.flush("What we can work out, and what Medicare published", d.table(["", "Our own preview", "Medicare's number for the nation", "What it rests on"], [
            ["Quality stars", d.tag("Can't be worked out", "warn"), el("span", exact(national(star), star, "Nation"), " out of 5"), basis("stars")], ["Survey stars", d.tag("Can't be worked out", "warn"), "Not in these files", d.sub(f"{got} answers over {many(len(said_), 'month')}" if said_ else "The survey company's scores", "Medicare wants 40 answers over four quarters, and scores the file doesn't hold")],
            ["Value-based score", d.tag("Can't be worked out", "warn"), "Not in these files", basis("score")], ["The payment change it leads to", d.tag("Held back", "mute"), "Not in these files", "It follows from the score"]], stacks=True), d.tag("No estimate is shown", "violet"))
        halves = [x for x in published()["about"]["columns"] if x["column"].startswith("Star Rating ")]; wide = lambda t: float(t) * 3          # only the length of the bar, a third of the way being 33 percent
        spread = d.panel("How Medicare rated everybody else", d.stack(d.wrap("q-twobars", d.sub("Stars", ""), d.sub("The nation", "Percent of agencies"), d.sub(place(st) if st else "A state", "Percent of agencies" if st else "Pick one below")), *[d.wrap("q-twobars", el("span", x["plain"].removeprefix("Agencies with ").capitalize()), d.wrap("q-one", el("i", cls="mint", style=f"width:{wide(national(x['column'])):.2f}%", aria_hidden="true"), exact(national(x["column"]), x["column"], "Nation")), d.wrap("q-one", el("i", cls="violet", style=f"width:{wide(stately(st, x['column'])):.2f}%", aria_hidden="true"), exact(stately(st, x["column"]), x["column"], st)) if st else el("span", "", cls="muted")) for x in halves],
            ask("/quality/previews", "Show it", pick_state(value=st), **{"for": what if what == "score" else ""}), d.txt("They don't have to add up to 100. The file doesn't say why.")), d.btn("Where this comes from", open="sources"))
        inputs = d.flush(f"What {'the quality stars' if what == 'stars' else 'the value-based score'} would need", d.table(["Input", *(["How much it counts"] if what == "score" else []), "What's here", "What it would take"], [[d.sub(r["name"], r["from"]), *([d.sub(r["weight_larger"] or "Needed for all", f"{r['weight_smaller']} for a small agency" if "%" in r["weight_smaller"] else "Not used for a small agency" if r["weight_smaller"] else "")] if what == "score" else []), d.wrap("q-here", d.tag("Some of it" if r["state"] == "partly" else "Not here", "warn" if r["state"] == "partly" else "mute"), el("span", r["here"], cls="small muted")), r["takes"]] for r in need[what]], stacks=True), d.flex(d.btn("Stars", Q(**{"for": ""}) + "#inputs", "primary" if what == "stars" else ""), d.btn("Value-based score", Q(**{"for": "score"}) + "#inputs", "primary" if what == "score" else "")), id="inputs")
        some = sum(r["state"] == "partly" for r in need[what]); ready = d.panel("What's ready", d.stack(banner("Quality stars" if what == "stars" else "Value-based score", f"{have[what]} of {len(need[what])}", "inputs are here in the form Medicare uses", "warn"), d.progress(100 * have[what] / len(need[what]), "warn"), d.rows([("Some of it is here", str(some)), ("Nothing of it is here", str(sum(r["state"] == "missing" for r in need[what]))), ("Our estimate", d.tag("Held back", "mute"))]),
            d.note("Why there's no estimate", "The made-up assessments hold ten answers about moving and self-care. " + ("Stars need answers about bathing, breathing, pills, walking and getting out of bed, and a rank against every agency in the country." if what == "stars" else "The score needs answers about dressing, bathing, breathing and pills, Medicare's own claims, survey scores, and our starting year.") + " A guess with most of it missing would look like a score, and it wouldn't be one.", "warn"), d.txt("Medicare asks for at least 20 episodes on a measure, and five of the seven measures, before it gives stars." if what == "stars" else "Weights are Medicare's for 2026.")))
        qs = sorted({p for m in mine_.values() for p in m}); theirs = d.flush("Our own Medicare reports", d.table(["The agency's percent", *[f"{p[5:]} {p[:4]}" for p in qs]], [[m, *[el("span", str(by[p]["agency_percent"]) if p in by else "", data_report=m, data_period=p) for p in qs]] for m, by in mine_.items()], stacks=True), d.tag("Made up, by quarter", "mute"), id="reports") if mine_ else ""
        note = d.note("A published number isn't ours to change", when_published(f, today) + " The file doesn't say which months it covers.")
        return k.desk("QA03", j(d.cols(1.6, 1, d.stack(top, spread), d.stack(ready, note)), inputs, theirs), actions=[d.btn("Where the numbers come from", open="sources"), d.btn("Inspect missing input", "#inputs", "primary")], dialogs=[sources(today)])

    # ---- QA05, our branches, and Medicare's numbers beside them and never in them

    MATCH = {i: m for i, m in LIVE.items() if m["cms"]}
    @k.screen("QA05", needs=["measure"])
    def benchmarks():
        k.fresh(whole=True); a = request.args; id = a.get("measure") if a.get("measure") in MATCH else "OM-01T"; m = MATCH[id]; column, differs = m["cms"]; st = chosen()
        with k.seen() as c: today = k.now(c).date(); by = counts(c, [id])[id]; mine_ = own_reports(c); k.note(c, "read", "Beside Medicare's numbers", measure=m["name"])
        x = add(list(by.values())); out = [b for b in mine() if b in by and by[b]["stands_out"]]; f = published()["nation"][column][1]; seen = f"{nice_day(x['since'])} to {nice_day(today.isoformat())}" if x["since"] else "Nothing counted yet"; one = lambda b, r, tone: bar(b, 100 * r["hits"] / r["of"] if r["of"] >= FEW else 0, f"{share(r['hits'], r['of'])}" + (f"  {r['hits']:,}/{r['of']:,}" if r["of"] >= FEW else ""), tone, goes(id, b if b in BRANCHES else ""))
        ours = d.panel(m["name"], d.stack(d.txt(m["counts"] + "."), *[one(b, by[b], "warn" if b in out else "cyan") for b in mine() if b in by], one("Together", x, "violet") if len(by) > 1 else "", d.row("Does a branch stand out?", el("b", " and ".join(out) + ", by more than luck explains" if out else "No. Gaps like these could be luck" if len(by) > 1 else "You see one branch here", cls="warn" if out else ""))), d.tag("Our own patients", "cyan"))
        kind = published()["plain"][column]; third = OURS.get(id); rep = mine_.get(third) or {}; last = max(rep) if rep else None; text = stately(st, column) if st else None
        medicare = d.wrap("q-side medicare", d.wrap("cap violet", "Medicare published"), d.rows([("The nation", exact(national(column), column, "Nation", "bigline")), (place(st) if st else "A state", exact(text, column, st, "bigline") if text else "Not in the state file" if st else el("a", "Pick a state", href="#criteria", cls="cyan"))]), d.txt(kind["unit"].capitalize()), d.wrap("small muted", f"“{column}”"), d.txt(f"Published {nice_day(f['released'])}. {f['period'] and 'It covers ' + f['period'] or f['period_says']}."))
        own = d.wrap("q-side ours", d.wrap("cap cyan", "Our own patients"), el("a", el("span", share(x["hits"], x["of"]), cls="bigline cyan"), href=goes(id), data_ours=id, aria_label=f"{x['hits']} of {x['of']}, see the patients"), d.txt(f"{x['hits']:,} of {x['of']:,} {m['unit']}s" if x["of"] else "Nothing to count yet"), d.wrap("small muted", m["counts"]), d.txt(seen))
        reports = d.wrap("q-side reports", d.wrap("cap", "Our own Medicare reports"), *([el("span", str(rep[last]["agency_percent"]), cls="bigline", data_report=third, data_period=last), d.txt("Percent, in the agency's own report"), d.wrap("small muted", f"“{third}”"), d.txt(f"{last[5:]} {last[:4]}, the latest of {len(rep)}. Made up.")] if last else [d.txt("These made-up reports don't have this one." if mine_ else "Your job doesn't open these.")]))
        beside = d.panel("Three numbers that aren't the same thing", d.stack(d.wrap("q-three", medicare, own, reports), d.note("Why they aren't the same number", differs, "warn"), d.txt("FAITH never adds, averages or subtracts across these three.")), d.btn("Where this comes from", open="sources"))
        table = d.flush("What can be compared", d.table(["Against", "Which edition", "What it covers", "What it's good for"], [["Our own branches", seen, f"{len(by)} {'branch' if len(by) == 1 else 'branches'}", d.tag("Compare", "mint")], ["A state", nice_day(published()["about"]["state_file"]["released"]), "Averages for 55 states and territories", d.tag("Look, don't rank", "cyan")], ["The nation", nice_day(f["released"]), "One average", d.tag("Look, don't rank", "cyan")], ["Other agencies like us", "Not here", "Nobody has given FAITH their numbers", d.tag("No rank", "mute")]], stacks=True))
        def pair(x_): n_, s_ = national(x_["column"]), stately(st, x_["column"]) if st else None; return [d.wrap("stack", d.sub(x_["plain"], x_["column"]), d.wrap("small muted", x_["unit"].capitalize(), style="font-weight:400"), style="gap:2px"), exact(n_, x_["column"], "Nation") if n_ is not None else "", exact(s_, x_["column"], st) if s_ is not None else el("span", "Not in the state file" if st else "", cls="muted small")]
        cols_ = [x_ for x_ in published()["about"]["columns"] if x_["column"] in published()["nation"]]; full = d.stack(*[d.flush(t, d.table(["What it is", "Nation", place(st) if st else "A state"], [pair(x_) for x_ in cols_ if x_["group"] == t], data_published="yes"), d.txt(f"{next(published()['nation'][x_['column']][1] for x_ in cols_ if x_['group'] == t)['period'] or 'Months not in the file'}")) for t in dict.fromkeys(x_["group"] for x_ in cols_)])
        side = d.panel("What's being compared", d.stack(ask("/quality/benchmarks#beside", "Show it", d.say("measure", "What to look at", options=[(i, y["name"]) for i, y in MATCH.items()], value=id), pick_state(value=st)), d.rows([("Who's in it", m["among"]), ("Over", f"{BACK} days"), ("Adjusted for how sick people are", "No. It's a plain count"), ("Small groups", f"Under {FEW}, a count and no share")]), d.note("Nobody can say where we'd rank", "Medicare's files here give averages, and not each agency's own number. A rank would take a file of every agency like us.", "warn"), d.txt("No state is picked for you, because the made-up agency isn't in a real one.")), id="criteria")
        return k.desk("QA05", j(d.cols(1.6, 1, d.stack(ours, table), side), d.stack(el("div", beside, id="beside"), el("h2", "Every number Medicare published", id="every", style="margin:6px 0 0"), d.note("As Medicare published it", when_published(f, today)), full)), actions=[d.btn("Every published number", "#every"), d.btn("Pick a state", "#criteria"), d.btn("See the patients", goes(id), "primary")], dialogs=[sources(today)])

    # ---- QA04, what the survey company sent back

    def quiet(c, words):
        """What a patient wrote, as it came. When it names somebody who works here it isn't shown, because this page is about the agency and never about one person (HH-686)."""
        team = {w for r in c.execute("select name from person where kind = 'person'") for w in r["name"].split() if len(w) > 2}; return None if team & set(re.findall(r"[A-Z][\w'’-]+", words)) else words
    @k.screen("QA04", needs=["patient-survey-by-month", "measure"], find=lambda c, ctx: (lambda l: dict(wave=l[-1]["month"]) if l else None)(surveys(c)))
    def survey(wave):
        with k.seen() as c: l = surveys(c); x = next((x for x in l if x["month"] == wave), None); words = [quiet(c, w) for w in (x or {}).get("comments") or []]; x and k.note(c, "read", "Patient survey results", month=wave)
        if not x: return k.refuse("Survey results for a month that isn't in", None, 404)
        THREE = (("care_percent", "Care"), ("communication_percent", "Communication"), ("would_recommend_percent", "Would recommend us")); enough = x["answered"] >= FEW; few = f"{x['answered']} answers. Under {FEW} there's no percent"; hidden = sum(w is None for w in words)
        tiles = d.stats(("Sent", x["sent"], month(wave), "cyan"), ("Answered", x["answered"], f"{share(x['answered'], x['sent'])} of those sent" if enough else few, "violet"), ("Didn't answer", x["sent"] - x["answered"], "The file doesn't say why", "warn"), ("Comments", len(words), "Shown as they came", "mint"))
        back = d.panel(f"{month(wave)}, what came back", d.stack(bar("Sent", 100, str(x["sent"])), bar("Answered", 100 * x["answered"] / x["sent"] if x["sent"] else 0, str(x["answered"]), "violet"), *([bar(t, x[f], f"{x[f]}%", "mint") for f, t in THREE] if enough else [d.note("Too few answers for a percent", few + ", because one person would move it too far.", "warn")]), d.note(f"{x['sent'] - x['answered']} didn't answer", "The survey company does the asking. FAITH never mentions the survey to a patient.")), d.tag("Results are in", "cyan"))
        table = d.flush("Month by month", d.table(["Month", "Sent", "Answered", *[t for _, t in THREE]], [d.R(month(y["month"]), y["sent"], y["answered"], *([f"{y[f]}%" for f, _ in THREE] if y["answered"] >= FEW else [d.u("Too few"), d.u("Too few"), d.u("Too few")]), href=k.url("QA04", wave=y["month"]), on=y is x) for y in reversed(l)], stacks=True), d.txt("The whole agency"))
        wrote = d.panel("What people wrote", d.stack(*[el("blockquote", w, cls="q-said") for w in words if w], d.note(f"{many(hidden, 'comment')} {'names' if hidden == 1 else 'name'} somebody", "It isn't shown, because this page is about the agency and never about one person. The survey company has it.", "warn") if hidden else "", d.txt("These are the patients' own words. FAITH doesn't guess who wrote them or who they're about.") if words else "Nobody wrote anything this month."))
        other = len({y["vendor"] for y in l}) > 1; vendor = d.panel("The survey company", d.stack(d.field("Who runs it", plain(x["vendor"].split(" (")[0])), d.txt("Made up. It stands in for a company Medicare approved."), d.rows([("Results came", clock(x["came"])), ("Who follows up", "Quality lead"), ("Each person's answers", d.tag("They stay there", "mute"))]), d.note("Only the count comes here", "The results are for the agency. They're never tied to a nurse, a therapist or an aide.", "cyan")))
        hand = d.dialog("handoff", "What goes each way", d.stack(el("p", "This is what the record holds about the survey, and what it doesn't."), d.rows([("The company that runs it", plain(x["vendor"].split(" (")[0])), ("How many it sent", str(x["sent"])), ("How many answered", str(x["answered"])), ("Who could have been asked", "Not in the record"), ("Who was left out, and why", "Not in the record"), ("Who was asked", "Not in the record"), ("One person's answers", "They stay with the company")]), d.note("What it would take", "The list the agency hands over each month, and the company's receipt for it. Neither is in the made-up record, so FAITH can't check that they match.", "warn")))
        log = d.dialog("log", "Every file that came", d.rows([(month(y["month"]), clock(y["came"])) for y in reversed(l)]))
        return k.desk("QA04", j(tiles, d.cols(1.5, 1, d.stack(back, table), d.stack(vendor, wrote))), actions=[d.btn("Every file that came", open="log"), d.btn("Medicare's own survey numbers", k.url("QA05") + "#every") if k.url("QA05") else "", d.btn("Inspect handoff", open="handoff", tone="primary")], dialogs=[hand, log])

    # ---- QA06, one change, and whether it worked

    PICKS = {i: m for i, m in LIVE.items() if not m["today"]}; DATED = {i: m for i, m in PICKS.items() if i not in WHOLE}
    def crew(c):
        """Who can take on a project: anybody whose job opens one. A project for every branch goes to somebody who sees every branch, or they couldn't open what they have."""
        jobs = [r for r, may in access.RULES.items() if {"improvement", "measure"} <= set(may) and r not in ("Founder", "Part of FAITH")]
        return [(r["person_id"], r["name"], r["role"], r["branch"] if r["branch"] in BRANCHES else "All") for r in c.execute("select person_id, name, role, branch from person where kind = 'person' and active and role = any(%s) order by branch <> 'All', role, name", (jobs,)) if r["branch"] not in BRANCHES or r["branch"] in mine()]
    def tally(id, l): return [sum(wrong(id, r[1:]) for r in l), len(l)]
    def from_day(x, today):
        """The first day of the after count. The lists go back 90 days, so a project older than that is counted over the last 90."""
        return max(day(x["started_at"]), today - timedelta(BACK))
    def days_of(x, today): return (day(x["started_at"]) - day(x["start"]["since"])).days + 1, (today - from_day(x, today)).days
    def since(c, x, today):
        """Live work while active. A closed project keeps its own result and review list."""
        if x["state"] != "open" and x["looks"]: return x["looks"][-1].get("rows", [])
        on = from_day(x, today).isoformat(); return [r for r in rows_of(c, x["measure"], BRANCHES if x["branch"] == "All" else (x["branch"],)) if r[6] and r[6][:10] > on]
    def words_of(id, t): bad, of = t; m = LIVE[id]; return f"{bad} {'fall' if bad == 1 else 'falls'}" if id == "M03.06" else f"{bad:,}" if m["way"] == "count" else f"{bad:,} of {of:,}"
    def points(id, then, now_):
        """How far the share moved, in points. None when either side is too small for one."""
        if LIVE[id]["way"] == "count" or min(then[1], now_[1]) < FEW: return None
        good = LIVE[id]["better"] == "higher"; f = lambda t: 100 * ((t[1] - t[0]) if good else t[0]) / t[1]; return f(now_) - f(then)
    def level(id, t): return share((t[1] - t[0]) if LIVE[id]["better"] == "higher" else t[0], t[1])
    def decided(c, today): return sorted((({"key": r["key"], **r["body"]}) for r in store.find(c, "quality-and-board-meetings") if (r["body"].get("date") or "9") <= today.isoformat() and r["body"].get("decided")), key=lambda x: x["date"], reverse=True) if k.may("quality-and-board-meetings") else []
    def topic(x):
        t = f"{x['looked_at']} {x['decided']}".lower(); return next((i for w, i in ABOUT if w in t), ""), next((b for b in BRANCHES if re.search(rf"\b{b.lower()}\b", t)), "All")

    @k.screen("QA06", needs=["improvement", "measure"], find=lambda c, ctx: dict(project=next((x["key"] for x in projects(c) if x["state"] == "open"), "all")))
    def project(project):
        k.fresh(whole=True); a = request.args
        with k.seen() as c:
            now = k.now(c); today = now.date(); l = projects(c); x = next((y for y in l if y["key"] == project), None)
            if project != "all" and not x: return k.refuse("An improvement project", None, 404)
            board = decided(c, today); people = crew(c); can = k.may_write("improvement"); after = since(c, x, today) if x else []; past = store.history(c, "improvement", project) if x else []; k.note(c, "read", "An improvement project", project=x["change"] if x else "All")
        starts = lambda y: next((z for z in l if z.get("from_meeting") == y["key"]), None); prefill = next((y for y in board if y["key"] == a.get("from")), None); m0, b0 = topic(prefill) if prefill else (a.get("measure") if a.get("measure") in DATED else "", where() or "All")
        said_so = d.flush("What the board decided", d.table(["Date", "Topic", "What it decided", "Who has it", ""], [[nice_day(y["date"]), y["looked_at"], y["decided"], y["owner"], (lambda z: d.btn("Open the project", f"/quality/projects/{z['key']}") if z else d.btn("Start a project", f"/quality/projects/{project}?from={y['key']}#begin") if can else "")(starts(y))] for y in board], empty="No decision is on record yet.", stacks=True), d.txt("From the meeting record")) if k.may("quality-and-board-meetings") else ""
        begin = d.panel("Start a project", d.form("/quality/projects", d.note("From the board", f"{nice_day(prefill['date'])}: {prefill['decided']}.") if prefill else "", d.say("measure", "What should get better", options=[("", "Pick a count"), *[(i, m["name"]) for i, m in DATED.items()]], value=m0, need=True, hint="Hospital stays aren't here. FAITH counts them over 90 days at once, so it can't say what came before a change and what came after."), d.say("branch", "Where", options=[*([("All", "All branches")] if len(mine()) > 1 else []), *mine()], value=b0 if b0 in (*mine(), "All") else ""), d.say("change", "The one change", rows=2, need=True, hint="One thing, said so anybody could tell whether it's being done."), d.say("why", "Why you think it'll help", rows=2, need=True), d.say("owner", "Who has it", options=[("", "Pick one"), *[(i, f"{n}, {r}" + (f", {y}" if y != "All" else "")) for i, n, r, y in people if len(mine()) == 1 or b0 == "All" or y in ("All", b0) or not prefill]], value=next((i for i, _, r, _ in people if prefill and r == prefill["owner"]), ""), need=True, hint="Somebody who sees every branch, or the one it's about"),
            d.wrap("q-two", d.say("who1", "Whose time does it touch?", hint="Enter a role, such as Scheduler"), d.say("min1", "Minutes a week now", "number", min=0, max=10000)), d.wrap("q-two", d.say("who2", "Anybody else's?"), d.say("min2", "Minutes a week now", "number", min=0, max=10000)), d.say("again", "Look at it again on", "date", (today + timedelta(LOOK)).isoformat(), need=True, min=(today + timedelta(1)).isoformat(), max=(today + timedelta(120)).isoformat()), save="Start it", meeting=prefill["key"] if prefill else ""), id="begin") if can else ""
        rest = [y for y in l if y is not x]; others = d.panel("Every project" if not x else "Other projects", d.stack(*[el("a", d.sub(y["change"], f"{LIVE[y['measure']]['name']} · {label('' if y['branch'] == 'All' else y['branch'])} · {'look again ' + short_day(y['again_on']) if y['state'] == 'open' else 'finished'}"), href=f"/quality/projects/{y['key']}", cls="well", style="padding:14px;text-decoration:none;color:inherit") for y in rest]) if rest else "None yet.") if rest or not x else ""
        if not x: return k.desk("QA06", d.cols(1.5, 1, d.stack(said_so, others), d.stack(begin, d.note("How a project works", "The count is saved the day it starts. When it's time to look, the same count runs again and FAITH says whether luck could explain the difference. It also asks what extra work the change made."))), actions=[d.btn("Start a project", "#begin", "primary")] if can else [])
        id, m = x["measure"], LIVE[x["measure"]]
        open_ = x["state"] == "open"
        look = x["looks"][-1] if x["looks"] else None
        saved = look if not open_ else None
        end = day(saved["at"]) if saved else today
        then, now_ = [x["start"]["bad"], x["start"]["of"]], [saved["bad"], saved["of"]] if saved else tally(id, after)
        on, span = x["started_at"][:10], days_of(x, end)
        state, line = (saved["state"], saved["words"]) if saved else judge(id, then, now_, span)
        word, tone = TONES[state]
        pts = points(id, then, now_)
        before_months = {r[0]: r[1:] for r in x["start"]["months"]}
        after_months = {r[0]: r[1:] for r in (saved.get("months", []) if saved else project_months(after))}
        shown = []
        for key in sorted(before_months.keys() | after_months.keys())[-6:]:
            # The start day belongs to the baseline. Keep results on either side separate.
            if key in before_months: shown.append((key, before_months[key], False))
            if key in after_months: shown.append((key, after_months[key], True))
        top = max((pair[0] for _, pair, _ in shown), default=1) or 1
        mixed = on[:7] in before_months and on[:7] in after_months
        def column(t, v, after_change):
            hit, of = v
            count = m["way"] == "count"
            ok = count or of >= FEW
            high = 100 * hit / (top if count else of) if ok else 0
            text = f"{hit:,}" if count else share(hit, of)
            start = max(day(t + "-01"), from_day(x, end) + timedelta(1) if after_change else day(x["start"]["since"]))
            finish = min((day(t + "-01") + timedelta(31)).replace(day=1) - timedelta(1), end if after_change else day(on))
            days = f"{start:%b} {start.day}–{finish.day}"
            return el("div", el("b", text), el("i", style=f"height:{round(1.29 * high)}px", aria_hidden="true") if ok else el("em", "Too few", cls="small muted"),
                      el("span", days), el("span", "After" if after_change else "Before"), cls="mint" if after_change else "cyan", style="min-width:76px")
        graph = d.panel(m["name"], d.stack(d.txt(m["counts"] + ". " + label("" if x["branch"] == "All" else x["branch"]) + "."),
            d.wrap("q-cols", *[column(*t) for t in shown], style="overflow-x:auto") if shown else d.txt("No monthly records available."),
            d.txt(f"Change began {nice_day(on)}. " + ("Some of each period falls in the same month. The bars split at the start date." if mixed else "The start day belongs to the baseline.")),
            d.txt("The final result was saved on " + nice_day(end) + ".") if saved else ""),
            d.tag("Monthly count" if m["way"] == "count" else direction(m), "cyan"))
        a_, b_, both, not_ = worked(x["work"]); net = b_ - a_; work = d.flush("The work it takes each week", d.table(["Whose time", "When it began", "Last look", "Change"], [[w[0], minutes(w[1]), minutes(w[2]), signed(w[2] - w[1]) if None not in w[1:] else ""] for w in x["work"]] + ([[el("b", "Altogether"), minutes(a_), minutes(b_), el("b", signed(net), cls="warn" if net > 0 else "mint" if net < 0 else "")]] if both else []), empty="Nobody has said what it takes.", stacks=True), d.txt("In minutes, as the owner timed it"))
        if not x["looks"]:
            burden = d.note("Record time at the next review", "Compare minutes per week for each role before and after the change.")
        elif not both:
            burden = d.note("Time comparison unavailable", "Record weekly minutes for the same roles before and after the change.", "warn")
        elif not_:
            burden = d.note(f"Measured change · {signed(net)} per week", f"{many(not_, 'role')} missing a before or after measurement. The total covers only the roles measured twice.", "warn")
        elif net > 0:
            burden = d.note(f"It takes {net:,} more minutes a week overall", f"It went up for {', '.join(w[0] for w in x['work'] if w[2] > w[1])}. Review the extra work before keeping the change.", "warn")
        else:
            burden = d.note(f"It saves {-net:,} minutes a week overall" if net < 0 else "It takes the same time as before", "All listed roles were timed before and after the change.", "mint")
        link = lambda t, side, n: el("a", t, href=f"/quality/behind?project={quote(x['key'])}&side={side}", cls="cyan") if n else t
        again = Counter(r[1] for r in after if wrong(id, r[1:]) and r[1])
        twice = sum(n > 1 for n in again.values())
        details = not saved or "rows" in saved
        big = project_delta(pts) if pts is not None else "Nothing yet" if state == "waiting" else words_of(id, now_)
        under = f"{words_of(id, then)} went wrong in the baseline period" if state == "waiting" else f"{level(id, then)} before · {level(id, now_)} after" if pts is not None else f"{words_of(id, then)} in {span[0]} days before · {words_of(id, now_)} in {span[1]} days after" if m["way"] == "count" else f"{words_of(id, now_)} since, against {words_of(id, then)} before. Too few for a rate."
        comparison = f"{short_day(from_day(x, end) + timedelta(1))} – {nice_day(end)}" if span[1] else "Awaiting follow-up"
        side = d.panel(f"Look {len(x['looks']) + 1}" if open_ else "Finished", d.stack(banner(comparison, big, under, {"better": "mint", "worse": "red", "maybe worse": "warn"}.get(state, "cyan")), d.note(word, line, {"better": "mint", "worse": "red", "maybe worse": "warn"}.get(state, "cyan")), d.rows([("Tracking", REVIEW.get(id, m["name"]).capitalize()), ("Baseline", f"{short_day(x['start']['since'])} – {nice_day(on)}"), ("Before", link(words_of(id, then), "start", then[0])), ("After", link(words_of(id, now_), "since", now_[0] if details else 0) if state != "waiting" else "Nothing yet"), ("Patients with repeat issues", str(twice) if details else "Unavailable"), ("Owner", f"{x['owner_name']}, {x['owner_role']}"), ("Look again" if open_ else "Decided", short_day(x["again_on"]) if open_ else short_day(look["at"]) if look else ""), ("What was decided", d.tag(NEXT[look["decided"]], "mint" if look["decided"] == "keep" else "warn" if look["decided"] == "stop" else "cyan") if look else "Nothing yet")]), burden, d.field("Next step", (look or {}).get("step") or "Nothing written yet")), d.tag(word, tone))
        idea = d.panel("The one change", d.stack(d.sub(x["change"], f"Began {clock(x['started_at'])}"), d.sub("What we thought would happen", x["why"]), d.txt("What was thought at the start stays as it was written.")))
        box = d.dialog("again", "Count it again", d.stack(d.note(word, line + (f" {words_of(id, now_)} went wrong since {short_day(on)}, against" if state != "waiting" else " It was") + f" {words_of(id, then)} in the baseline period."), d.form(f"/quality/projects/{quote(x['key'])}/look", *[d.say(f"now{i}", f"{w[0]}: minutes a week now", "number", w[2] if w[2] is not None else "", min=0, max=10000, hint=f"It was {minutes(w[1]).lower()} when it began") for i, w in enumerate(x["work"])], d.wrap("q-two", d.say("who", "Is anybody else doing more?", hint="Enter a role, such as Scheduler"), d.say("was", "Their minutes a week before", "number", min=0, max=10000)), d.say("is", "Their minutes a week now", "number", min=0, max=10000), d.say("step", "What happens next", rows=2, need=True), d.say("decided", "What did you decide?", options=[("", "Pick one"), *NEXT.items()], need=True), d.say("again", "Look at it again on", "date", (today + timedelta(LOOK)).isoformat(), min=(today + timedelta(1)).isoformat(), max=(today + timedelta(120)).isoformat(), hint="Only if you keep going"), save="Save it"))) if can and open_ else ""
        log = d.dialog("log", "Everything that happened", d.stack(d.rows([(clock(x["started_at"]), f"Started. {words_of(id, then)} went wrong in the baseline period."), *[(clock(y["at"]), f"{TONES[y['state']][0]}. {words_of(id, [y['bad'], y['of']])} went wrong since it began. {NEXT[y['decided']]}.") for y in x["looks"]]]), d.txt(f"Written {many(len(past), 'time')}. Nothing in it can be changed or taken out.")))
        return k.desk("QA06", d.cols(1.5, 1, d.stack(graph, work, idea, said_so), d.stack(side, others)), actions=[d.btn("Project log", open="log"), d.btn("Every project", "/quality/projects/all"), d.btn("Record reassessment", open="again", tone="primary") if box else ""], dialogs=[log, *([box] if box else [])])

    def number(name):
        """Minutes somebody typed. None when it's empty, False when it isn't a number of minutes."""
        t = said(name, 8).replace(",", ""); return None if not t else int(t) if t.isdecimal() and int(t) <= 10000 else False
    def later(t, now, most=120):
        try: return now.date() < day(t) <= now.date() + timedelta(most) and day(t).isoformat()
        except ValueError: return False

    @k.change("/quality/projects", writes="improvement")
    def start_project():
        k.fresh(whole=True); id, b, change, why, owner, meeting = said("measure", 20), said("branch", 10), said("change"), said("why"), said("owner", 40), said("meeting", 80); work = [[said(f"who{i}", 60), number(f"min{i}"), None] for i in (1, 2) if said(f"who{i}")]
        with k.seen() as c:
            now = k.now(c); again = later(said("again", 10), now); again_ = lambda t: k.back(t, again=True)
            if id not in DATED or b not in (*mine(), *(["All"] if len(mine()) > 1 else [])): return again_("Pick what should get better, and where.")
            if len(change) < 8 or len(why) < 8: return again_("Say what changes, and why it should help.")
            if any(w[1] is False for w in work): return again_("Minutes have to be a number.")
            if not again: return again_("Pick a day in the next four months to look again.")
            p = next((x for x in crew(c) if x[0] == owner and x[3] in ("All", b)), None)
            if not p: return again_("Pick who has it. They have to see that branch, or they couldn't open the project.")
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", (f"improvement {id} {b}",))
            if any(x["state"] == "open" and x["measure"] == id and x["branch"] == b for x in projects(c)): return again_("There's already an open project on that count.")
            if meeting and meeting not in {x["key"] for x in decided(c, now.date())}: meeting = ""
            branches = BRANCHES if b == "All" else (b,); x = add([v for y, v in counts(c, [id])[id].items() if y in branches]); l = rows_of(c, id, branches); bad = [list(r) for r in l if wrong(id, r[1:])]; key = store.new_key("improvement")
            body = dict(measure=id, branch=b, change=change, why=why, owner=p[0], owner_name=p[1], owner_role=p[2], from_meeting=meeting or None, started_at=now.isoformat(timespec="minutes"), started_by=g.me["person_id"], again_on=again, start=dict(bad=len(bad), of=len(l), since=x["since"], months=x["months"], rows=bad), work=work, looks=[], state="open")
            try:
                with c.transaction(): store.put(c, "improvement", key, body, None, None if b == "All" else b, why="Started an improvement project")
            except psycopg.errors.InsufficientPrivilege: return k.refuse("A project for another branch")
            k.note(c, "changed", "Started an improvement project", about=LIVE[id]["name"], branch=b, owner=p[1])
        return k.back(f"Started. {p[1]} has it, and we look again {short_day(again)}.", to=f"/quality/projects/{key}")

    @k.change("/quality/projects/<key>/look", writes="improvement")
    def look_again(key):
        k.fresh(whole=True); step, what = said("step"), said("decided", 10)
        with k.seen() as c:
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("improvement " + key,)); x = next((y for y in projects(c) if y["key"] == key), None); now = k.now(c); to = f"/quality/projects/{key}"; no = lambda t: k.back(t, again=True, to=to)
            if not x: return k.refuse("An improvement project", None, 404)
            if x["state"] != "open": return k.back("This one is finished.", to=to)
            if what not in NEXT or not step: return no("Say what happens next, and what you decided.")
            again = later(said("again", 10), now) if what == "go" else x["again_on"]
            if not again: return no("Pick a day in the next four months to look again.")
            new_ = [[w[0], w[1], (lambda n: w[2] if n is None else n)(number(f"now{i}"))] for i, w in enumerate(x["work"])] + ([[said("who", 60), number("was"), number("is")]] if said("who") else [])
            if any(False in [n is not False for n in w[1:]] for w in new_): return no("Minutes have to be a number.")
            rows = since(c, x, now.date())
            after = tally(x["measure"], rows)
            snapshot = dict(rows=[list(r) for r in rows if wrong(x["measure"], r[1:])], months=project_months(rows)) if what != "go" else {}
            state, line = judge(x["measure"], [x["start"]["bad"], x["start"]["of"]], after, days_of(x, now.date()))
            store.put(c, "improvement", key, dict(work=new_, looks=[*x["looks"], dict(at=now.isoformat(timespec="minutes"), bad=after[0], of=after[1], state=state, words=line, work=new_, decided=what, step=step, by=g.me["person_id"], **snapshot)], again_on=again, state="open" if what == "go" else "done"), None, None if x["branch"] == "All" else x["branch"], why="Looked at an improvement project again"); k.note(c, "changed", "Looked at an improvement project again", about=x["change"], decided=NEXT[what])
        return k.back(f"Saved. We look again {short_day(again)}." if what == "go" else "Saved. This project is finished.", to=to)

    # ---- The patients behind a count that isn't the usual 90 days

    @new(k, app, "QBH", "/quality/behind", ["measure-rows", "patients", "improvement"], "The patients behind this count", "Everyone in the number you clicked, for the days it covers.", "A project keeps the list it began with, so the first count can always be opened. Each opening is written down.", area="Quality", role="Leaders")
    def behind():
        k.fresh(whole=True); a = request.args; b = where(); lo, hi = a.get("from", ""), a.get("to", "")
        with k.seen() as c:
            x = next((y for y in projects(c) if y["key"] == a.get("project")), None) if a.get("project") else None; id = x["measure"] if x else a.get("measure")
            if id not in PICKS or a.get("project") and not x: return k.refuse("A count that isn't here", None, 404)
            if x:
                baseline = a.get("side") == "start"
                end = day(x["looks"][-1]["at"]) if x["state"] == "done" and x["looks"] else k.now(c).date()
                if not baseline and x["state"] == "done" and "rows" not in x["looks"][-1]:
                    return k.refuse("A saved list that isn't available", None, 404)
                l = [tuple(r) for r in x["start"]["rows"]] if baseline else [r for r in since(c, x, end) if wrong(id, r[1:])]
                over = f"{nice_day(x['start']['since'])} to {nice_day(x['started_at'])}" if baseline else f"{nice_day(from_day(x, end) + timedelta(1))} to {nice_day(end)}"
                b = "" if x["branch"] == "All" else x["branch"]
            else:
                data = rows_of(c, id, (b,) if b else mine())
                if id in WHOLE:
                    # No-stay patients have no event date and still belong to the denominator.
                    if lo or hi:
                        period = add([z for branch, z in counts(c, [id])[id].items() if not b or branch == b])
                        if (lo, hi) != (period["since"], str(period["at"])[:10]):
                            return k.refuse("Hospital stays require the full period", None, 404)
                else:
                    data = [r for r in data if r[6] and (not lo or lo <= r[6][:10]) and (not hi or r[6][:10] <= hi)]
                l = [r for r in data if a.get("only") != "in" or r[2]]
                over = f"{nice_day(lo)} to {nice_day(hi)}" if lo and hi else "Full reporting period"
            n = max(1, -(-len(l) // 50)); p = min(max(1, int(a["p"]) if a.get("p", "").isdecimal() else 1), n); part = l[(p - 1) * 50:p * 50]; names = who(c, {r[1] for r in part}); m = LIVE[id]; k.note(c, "read", "The patients behind a number", measure=m["name"], branch=b or "All", count=len(l))
        Q = lambda **z: "/quality/behind?" + urlencode({**{y: v for y, v in a.items() if y != "p"}, **z}); ok = m["better"] == "higher"
        top = d.wrap("flex", el("b", f"{len(l):,}", cls="big cyan", data_total=len(l)), d.sub(REVIEW.get(id, m["name"]).capitalize() if x else m["counts"] if a.get("only") == "in" else m["among"] or m["counts"], f"{many(len({r[1] for r in l if r[1]}), 'patient')}, {things(m, len(l))}. {over}. {label(b)}."), style="gap:18px;align-items:center")
        table = d.flush(m["name"], d.table(["Patient", "What the record says", "When", "In the count"], [d.R(d.sub(names.get(r[1], r[1]) if r[1] else r[0], r[0] if r[1] else "This one isn't about a patient"), r[3], short_day(r[6]) if r[6] else "", d.tag("Yes" if r[2] else "No", "mint" if r[2] == ok else "warn"), href=k.url("CL01", patientId=r[1]) if r[1] else None) for r in part], empty="Nobody is in this count.", stacks=True), d.txt(f"Page {p} of {n}" if n > 1 else ""))
        return k.desk("QBH", d.stack(top, table, d.wrap("flex", d.btn("Back", Q(p=p - 1)) if p > 1 else "", d.btn("More", Q(p=p + 1)) if p < n else "")), title=m["name"], actions=[d.btn("Back to the project", f"/quality/projects/{x['key']}") if x else d.btn("What it counts", f"/measures/{id}" + (f"?branch={b}" if b else ""))])

    # ---- QA07, a report somebody can hand over

    def spans(first, today):
        """The stretches of time FAITH still has every row for: the usual 90 days, the quarter so far, and each whole month inside them."""
        q = today.replace(month=3 * ((today.month - 1) // 3) + 1, day=1); out = {"90": (f"The last {BACK} days", first, today)}
        if q >= first and q != today.replace(day=1): out["quarter"] = (f"{in_words(quarter(today.isoformat()))} so far", q, today)
        m = today.replace(day=1)
        while m >= first: end = (m + timedelta(31)).replace(day=1) - timedelta(1); out[f"{m:%Y-%m}"] = (f"{m:%B %Y}" + (" so far" if end > today else ""), m, min(end, today)); m = (m - timedelta(1)).replace(day=1)
        return out
    def defined(a, spans_):
        """What somebody asked for, with anything that isn't real left out."""
        many_ = a.getlist("m") if hasattr(a, "getlist") else a.get("m", []); ids = [i for i in PICKS if i in {y for x in many_ for y in x.split(",")}]; b = a.get("branch", ""); return dict(m=ids, period=a.get("period") if a.get("period") in spans_ else "90", branch=b if b in mine() else (mine()[0] if len(mine()) == 1 else ""))
    def counted(c, q, spans_):
        """[[measure, branch, in the count, out of]], one line for each branch, and one for all of them from the counts."""
        _, lo, hi = spans_[q["period"]]; places = (q["branch"],) if q["branch"] else mine(); out = []
        for i in q["m"]:
            if i in WHOLE and q["period"] != "90": out += [[i, b, None, None] for b in (*places, *(["Together"] if len(places) > 1 else []))]; continue
            l = [r for r in rows_of(c, i, places) if q["period"] == "90" or r[6] and lo.isoformat() <= r[6][:10] <= hi.isoformat()]; each = [[i, b, sum(r[2] for r in l if r[0] == b), sum(r[0] == b for r in l)] for b in places]; out += each + ([[i, "Together", sum(r[2] for r in each), sum(r[3] for r in each)]] if len(places) > 1 else [])
        return out
    def on_file(c, key, version=None):
        """A saved report. Each time it was saved is kept, with the numbers as they stood."""
        l = [r for r in store.history(c, "report", key) if r["body"].get("table") is not None]
        if not l: return None, []
        n = int(version) if (version or "").isdecimal() and 1 <= int(version) <= len(l) else len(l); return dict(l[n - 1]["body"], n=n), l
    def cell(i, hit, of): return "Only over 90 days" if hit is None else "" if LIVE[i]["way"] == "count" or not of else share(hit, of) if of >= FEW else f"Under {FEW}"

    @k.screen("QA07", needs=["report", "measure"], find=lambda c, ctx: dict(report="new"))
    def reports(report):
        k.fresh(whole=True); a = request.args; asked = "m" in a or "period" in a
        with k.seen() as c:
            now = k.now(c); lead = next((r["body"] for r in c.execute("select body from worked_out where source = 'measure' limit 1")), None); first = day(lead["since"]) if lead else now.date(); s = spans(first, now.date()); kept, versions = on_file(c, report, a.get("v")) if report != "new" else (None, [])
            if report != "new" and not kept: return k.refuse("A report", None, 404)
            live = asked or not kept; q = defined(a, s) if live else {x: kept[x] for x in ("m", "period", "branch")}
            if live and not q["m"] and not asked: q["m"] = ["OM-01T"]
            table = counted(c, q, s) if live else kept["table"]; name = kept["name"] if kept else ""; over = [x.isoformat() for x in s[q["period"]][1:]] if live else [kept["from"], kept["to"]]; saved = sorted(store.find(c, "report"), key=lambda r: r["body"]["saved_at"], reverse=True); given = [dict(r["body"], key=r["key"]) for r in store.find(c, "report-share") if r["body"]["report"] == report] if kept and k.may("report-share") else []
            for x in given:          # the person it was shared with has it open now
                if x["to"] == g.me["person_id"] and not x.get("opened_at"): x["opened_at"] = f"{now:%Y-%m-%dT%H:%M}"; store.put(c, "report-share", x["key"], {"opened_at": x["opened_at"]}, None, kept.get("branch") or None, why="Opened a report somebody shared")
            k.note(c, "read", "A report", report=name or "Not saved yet")
        what = urlencode([*[("m", i) for i in q["m"]], ("period", q["period"]), ("branch", q["branch"])]); period = s[q["period"]][0] if live else kept["period_words"]; family = dict.fromkeys(m["family"] for m in PICKS.values()); at = clock(now) if live else clock(kept["saved_at"])
        define = d.panel("What's in it", d.stack(d.field("Saved as", name or "Not saved yet"), ask(f"/quality/reports/{report}", "Preview report", d.say("period", "Which days", options=[(x, y[0]) for x, y in s.items()], value=q["period"], hint=f"FAITH keeps the patients behind each count for {BACK} days, so a report can't go back further."), d.say("branch", "Rows for", options=[*([("", "Every branch, and together")] if len(mine()) > 1 else []), *[(b, f"{b} only") for b in mine()]], value=q["branch"]),
            el("fieldset", el("legend", "Counts"), *[d.wrap("q-family", d.wrap("muted small strong", t), *[el("label", el("input", type="checkbox", name="m", value=i, checked=i in q["m"]), el("span", m["name"])) for i, m in PICKS.items() if m["family"] == t]) for t in family], cls="asks q-checks")), d.rows([("Small groups", d.tag(f"Under {FEW}, no share", "mint")), ("Patients and staff by name", d.tag("Left out", "mute")), ("Comes as", "A spreadsheet file (CSV)")])))
        def report_row(i, branch, hit, of):
            key = f"{i}:{branch}"
            if hit is None: return d.R(el("b", branch), "", "", cell(i, hit, of), data_row=key)
            def number_link(n, only=False):
                if not live or not n or not k.may_open("QBH"): return f"{n:,}"
                query = {"measure": i, "branch": branch if branch in BRANCHES else q["branch"], "from": over[0], "to": over[1]}
                if only: query["only"] = "in"
                return el("a", f"{n:,}", href="/quality/behind?" + urlencode(query), cls="cyan")
            return d.R(el("b", branch), number_link(of) if LIVE[i]["way"] == "gauge" else "",
                       number_link(hit, True), cell(i, hit, of), data_row=key)
        tables = [d.flush(LIVE[i]["name"], d.table(["Branch", "Total eligible" if LIVE[i]["way"] == "gauge" else "", LIVE[i]["name"], "Rate" if LIVE[i]["way"] == "gauge" else ""],
                  [report_row(i, b, hit, of) for x, b, hit, of in table if x == i], stacks=True), d.txt(LIVE[i]["counts"])) for i in q["m"]] if table else [d.panel("Nothing to show yet", "Pick at least one count, then preview it.")]
        head = d.note(f"{name}, as it was saved" if not live else "A preview" if not kept else "A preview of a change to a saved report", f"{period}, {nice_day(over[0])} to {nice_day(over[1])}. Counted {at}." + ("" if live else " These numbers don't move. Preview it to count again."), "cyan")
        out = d.panel("Who gets it", d.stack(d.rows([*([(f"{x['to_name']}, version {x['version']}", d.tag("Opened " + clock(x["opened_at"]), "mint") if x.get("opened_at") else d.tag("Not opened yet", "warn")) for x in sorted(given, key=lambda x: x["at"], reverse=True)[:6]] or [("Shared with", d.tag("Nobody yet", "mute"))]), ("Sent on a schedule", d.tag("No", "mute")), ("Who can open a saved one", "Leaders who see " + (f"the {q['branch']} branch" if q["branch"] else "every branch")), ("Each download", "Written in the log")]), d.btn("Share it with somebody", f"{k.url('ST05')}?report={report}") if kept and not live and k.url("ST05") else "", d.note("It never leaves FAITH by itself", "Sharing gives the selected person a link to this version inside FAITH. Their role must already allow access to the report.")))
        keep = d.dialog("save", "Save a draft", d.form(f"/quality/reports/{report}/save", d.say("name", "What to call it", value=name, need=True, maxlength=80, hint="Don't put a patient's or anybody else's name in it."), el("p", f"It keeps the numbers as they stand at {clock(now)}. It isn't sent to anybody.", cls="muted"), save="Save draft", m=",".join(q["m"]), period=q["period"], branch=q["branch"], n=len(versions))) if k.may_write("report") and live and q["m"] else ""
        olds = d.dialog("versions", "Saved reports", d.stack(*[el("a", d.sub(f"{name}, {'the latest' if i == len(versions) else f'number {i}'}", f"Saved {clock(r['body']['saved_at'])}"), href=f"/quality/reports/{report}?v={i}", cls="sheetButton") for i, r in reversed([*enumerate(versions, 1)])], el("h3", "Every saved report", style="margin:8px 0 0") if versions else "", *[el("a", d.sub(r["body"]["name"], f"{r['body']['period_words']} · saved {clock(r['body']['saved_at'])}"), href=f"/quality/reports/{r['key']}", cls="sheetButton") for r in saved[:30]] or ["Nobody has saved one yet."], d.sheet_link("Start a new one", "/quality/reports/new", "plus") if report != "new" else ""))
        get = f"/quality/reports/{report}/download?" + (what if live else f"v={kept['n']}")
        return k.desk("QA07", d.wrap("q-report", define, d.stack(head, *tables, out)), actions=[d.btn("Save draft", open="save") if keep else d.btn("Save draft", off="Preview a change first. This one is saved already" if kept else "Pick a count first"), d.btn("Versions", open="versions"), d.btn("Download", get, "primary") if table else d.btn("Download", off="Pick a count first", tone="primary")], dialogs=[olds, *([keep] if keep else [])])

    @k.change("/quality/reports/<report>/save", writes="report")
    def save_report(report):
        k.fresh(whole=True); name = said("name", 80); to = f"/quality/reports/{report}"
        with k.seen() as c:
            now = k.now(c); lead = next((r["body"] for r in c.execute("select body from worked_out where source = 'measure' limit 1")), None); s = spans(day(lead["since"]) if lead else now.date(), now.date()); q = defined({"m": [said("m", 600)], "period": said("period", 20), "branch": said("branch", 10)}, s); back = to + "?" + urlencode([*[("m", i) for i in q["m"]], ("period", q["period"]), ("branch", q["branch"])])
            if report != "new" and not store.get(c, "report", report): return k.refuse("A report", None, 404)
            if len(name) < 3 or not q["m"]: return k.back("Give it a name and pick at least one count.", to=back, **({"box": "name"} if len(name) < 3 else {"again": True}))
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", ("report " + report,)); have = len(on_file(c, report)[1]) if report != "new" else 0
            if have != int(said("n", 6) or have): return k.back(f"Somebody saved version {have} after you opened this, so yours wasn't put over it. Your counts are still picked below. Look at theirs under Versions, then save again.", again=True, to=back)
            low = f" {re.sub(r'[^a-z]+', ' ', name.lower())} "; people = [r["n"] for r in c.execute("select name n from person where kind = 'person' union select (body->>'first') || ' ' || (body->>'last') from record where source = 'patients'") if r["n"]]
            if re.search(r"\bMU-?\d{3,}", name, re.I) or any(f" {re.sub(r'[^a-z]+', ' ', n.lower()).strip()} " in low for n in people if " " in n.strip()): return k.back("Take the person out of the name. A report can end up with anybody.", box="name", to=back)
            words_, lo, hi = s[q["period"]]; key = report if report != "new" else store.new_key("report")
            try:
                with c.transaction(): store.put(c, "report", key, dict(name=name, **q, **{"from": lo.isoformat(), "to": hi.isoformat()}, period_words=words_, table=counted(c, q, s), saved_at=now.isoformat(timespec="minutes"), saved_by=g.me["person_id"]), None, q["branch"] or None, why="Saved a report")
            except psycopg.errors.InsufficientPrivilege: return k.refuse("A report for another branch")
            k.note(c, "changed", "Saved a report", report=name)
        return k.back("Saved as a draft. It hasn't gone to anybody.", to=f"/quality/reports/{key}")

    @app.get("/quality/reports/<report>/download")
    def download_report(report):
        """The same counts as the page, as a file. It holds no patient, no staff member and nothing a page wouldn't show this person."""
        if not k.may_open("QA07"): return k.refuse("A report")
        k.fresh(whole=True)
        with k.seen() as c:
            now = k.now(c); lead = next((r["body"] for r in c.execute("select body from worked_out where source = 'measure' limit 1")), None); s = spans(day(lead["since"]) if lead else now.date(), now.date()); kept, _ = on_file(c, report, request.args.get("v")) if report != "new" else (None, [])
            if report != "new" and not kept: return k.refuse("A report", None, 404)
            if kept and "m" not in request.args: name, table, lo, hi, at = kept["name"], kept["table"], kept["from"], kept["to"], kept["saved_at"]
            else: q = defined(request.args, s); _, lo, hi = s[q["period"]]; name, table, lo, hi, at = kept["name"] if kept else "Not saved", counted(c, q, s), lo.isoformat(), hi.isoformat(), now.isoformat(timespec="minutes")
            k.note(c, "read", "Downloaded a report", report=name, rows=len(table))
        f = io.StringIO(); w = csv.writer(f, lineterminator="\r\n"); w.writerow(["Report", "Count", "What it counts", "Out of", "Branch", "In the count", "Out of how many", "Share", "From", "To", "Counted at", "The data"])
        for i, b, hit, of in table: w.writerow([("'" if name[:1] in "=+-@\t" else "") + name, LIVE[i]["name"], LIVE[i]["counts"], LIVE[i]["among"], b, "" if hit is None else hit, of if LIVE[i]["way"] == "gauge" and hit is not None else "", cell(i, hit, of), lo, hi, at.replace("T", " "), "Every patient here is made up"])
        r = make_response("\ufeff" + f.getvalue()); r.headers.update(SAFE); r.headers["Content-Type"] = "text/csv; charset=utf-8"; r.headers["Content-Disposition"] = f'attachment; filename="{re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "report"}.csv"'; return r

    # ---- What SHP does, and where it is here

    @new(k, app, "SHP", "/quality/shp", ["measure"], "What SHP does, and where it is here", "Every one of the 80 things SHP offers, and an honest answer about each.", "Works here means it runs on this made-up data today and somebody clicked it. Partly says what's missing. Not here says what it would take.", area="Quality", role="Leaders")
    def shp():
        STATES = {"works": ("Works here", "mint"), "partly": ("Partly", "warn"), "not": ("Not here", "mute")}; rows = table_of("shp.csv"); show = request.args.get("show") if request.args.get("show") in STATES else ""; n = Counter(r["state"] for r in rows); l = [r for r in rows if not show or r["state"] == show]
        with k.seen() as c: k.note(c, "read", "What SHP does, and where it is here")
        def go(r): sid, _, tail = r["page"].partition("|"); u = sid and (sid if sid.startswith("/") else k.url(sid)); return d.btn("Open it" if r["state"] != "not" else "What's close", u + tail, aria_label=f"{'Open it' if r['state'] != 'not' else 'What is close'}: {r['item']}") if u else d.u("Your job doesn't open this one") if sid else ""
        tiles = d.stats(*[(t, n[s], {"works": "On this made-up data", "partly": "Each says what's missing", "not": "Each says what it would take"}[s], tone if tone != "mute" else "", f"/quality/shp?show={s}") for s, (t, tone) in STATES.items()])
        head = d.wrap("flex q-pick", *[d.btn(t, "/quality/shp" + (f"?show={s}" if s else ""), "primary" if s == show else "", aria_current="true" if s == show else None) for s, t in (("", f"All {len(rows)}"), *[(s, t) for s, (t, _) in STATES.items()])])
        body = [d.flush(area, d.table(["What SHP has", "Here", "How it stands", ""], [[d.sub(r["item"], r["what"]), d.tag(*STATES[r["state"]]), r["says"], go(r)] for r in l if r["area"] == area], stacks=True), d.txt(many(sum(r["area"] == area for r in l), "item"))) for area in dict.fromkeys(r["area"] for r in l)]
        return k.desk("SHP", d.stack(tiles, d.note("How to read this", "This is what runs on made-up data today. A real agency would also need its own chart, claims and survey files connected, and nobody outside has checked any of it."), head, *body))

def ask(url, save, *kids, **hid):
    """A form that only looks something up. It changes nothing, so it goes in the address."""
    return el("form", *[el("input", type="hidden", name=x, value=y) for x, y in hid.items() if y], d.stack(*kids, d.wrap("flex", el("button", save, cls="btn primary", type="submit"))), action=url, method="get", cls="asks")
