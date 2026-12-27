"""What FAITH holds about your own work (HH-690), and a pattern in it that you hear about before anybody else does (HH-666).

Nobody here has a secret file. The page comes from one function in the database that answers only for the person who's asking. Somebody you answer to sees a pattern two business
days after you do, with what you wrote beside it, or the same day when a patient could be harmed. Everyone above them sees the branch, the step and a count."""
from collections import defaultdict
from urllib.parse import quote, urlencode
from flask import g, request
from .. import store
from ..engine.lines import many
from ..engine.referral import both
from ..engine.stuck import ABOVE
from ..rules.dates import day
from ..ui import desk as d
from ..ui.html import el, j
from ..words import DISCIPLINE, VISIT, short_day, source as named
from .growth import new
from .partners import clock, said
from .rules import rule_line
from .stuck import who

RULE = {"aide-supervision": "aide-supervision-skilled", "urgent": "concern-urgent"}          # where the library's name for a rule isn't the clock's
NO_RULE = {"note": "No Medicare rule and no policy on file names a day. FAITH calls a note late when it's signed after the next day. That number is FAITH's own, and the agency can set a different one."}          # said plainly, so nobody takes a number of ours for a rule
WORKED = {"approval-request": "Approvals being asked for", "brief": "Visit briefs", "concern": "What patients told us", "episode-goal": "A patient's goal and how it's going", "function": "How patients are moving", "hospital-path": "Hospital stays being followed", "medicine-line": "Medicines being compared", "mismatch-between": "Two parts of a chart that disagree", "mismatch-referral": "A referral and a chart that disagree", "mismatch-visit": "Two visit notes that disagree",
    "reading": "Your notes, read for what they say", "referral-check": "Referrals checked against the chart", "renewal": "Renewals coming up", "twin-need": "Why a patient still needs skilled care", "visit-gap": "Visits the order calls for that aren't on the schedule", "visit-yes": "Who has said yes to a visit", "way-out": "Plans for finishing care", "wound": "Wounds being tracked", "first-brief": "First visit briefs", "claim-check": "Claims checked before they go", "referral-step": "Our own steps on a referral"}
def called(s): return WORKED.get(s) or named(s)[0]
HELP = ["Nothing right now", "Time to catch up", "Somebody to show me how", "A change to my schedule", "A talk with my manager"]
OURS = {"staff", "credentials", "training", "time-off", "payroll-weeks", "sign-ins", "chart-activity", "staff-messages", "on-call", "pattern-answer"}
SHOW = {"credentials": lambda b: f"{b['credential']}, good until {short_day(b['expires'])}" if b.get("expires") else b.get("credential"), "training": lambda b: " ".join(str(b[x]) for x in ("what", "course", "topic", "done", "completed") if b.get(x)), "time-off": lambda b: f"{b['kind']}, {short_day(b['from'])} to {short_day(b['to'])}",
    "payroll-weeks": lambda b: f"Week of {short_day(b['week_of'])}: {many(b['visits'], 'visit')}, {b['paid_hours']:g} paid hours, {b['miles']:g} miles, ${b['pay_cents'] / 100:,.2f}", "sign-ins": lambda b: f"{b['result']}, {b['device']}", "chart-activity": lambda b: b["did"], "staff-messages": lambda b: b["text"], "pattern-answer": lambda b: b["words"]}

def routes(app, k):
    def file_(c): return c.execute("select * from my_file()").fetchall()
    def patterns(c):
        l = [dict(r["body"], key=r["key"]) for r in store.worked(c, "own-pattern")]; me = g.me["person_id"]
        return sorted((x for x in l if x["person"] == me), key=lambda x: x["began"], reverse=True), sorted((x for x in l if x["person"] != me), key=lambda x: (not x["harm"], x["manager_on"]))
    def names(c, ids): return ", ".join(r["name"] for r in c.execute("select name from person where person_id = any(%s) order by name", (list(ids),)))
    def items(c, x):
        n = who(c, {y[1] for y in x["items"]}); return d.wrap("stack", *[d.row(el("a", n[y[1]], href=k.url("CL01", patientId=y[1])) if y[1] in n else "A patient you don't see now", y[2]) for y in sorted(x["items"], reverse=True)[:8]], d.txt(f"And {len(x['items']) - 8} more") if len(x["items"]) > 8 else "", style="gap:0")

    @new(k, app, "MYW", "/account/work", [], "Your work, and what FAITH holds about it", "Everything in FAITH with your name on it, and anything about your work that keeps coming up.", "You see a pattern in your own work before anybody else does. Leaders above your manager see a step and a count, and never your name.", area="Account", role="Everyone")
    def work():
        k.fresh(whole=True); kind = request.args.get("kind", ""); at = int(request.args["page"]) if request.args.get("page", "").isdigit() else 1
        with k.seen() as c:
            mine, team = patterns(c); held = file_(c); now = k.now(c); by = defaultdict(list); [by[(r["place"], r["source"])].append(r) for r in held]
            parts = [("mine", x, items(c, x), rule_line(c, RULE.get(x["kind"], x["kind"]), day(x["began"])), names(c, x["told"])) for x in mine] + [("team", x, items(c, x), rule_line(c, RULE.get(x["kind"], x["kind"]), day(x["began"])), "") for x in team]
            for t in team: k.note(c, "read", "A pattern in somebody's work", whose=t["person"], about=t["kind"])
            k.note(c, "read", "What FAITH holds about their own work"); shown = by.get(tuple(kind.split("|", 1)), []) if "|" in kind else []; seen = who(c, {r["patient_id"] for r in shown if r["patient_id"]}); chiefs = bosses(c); boss = both(names(c, chiefs).split(", ")) if chiefs else ""; sees = "see" if len(chiefs) > 1 else "sees"
        def card(whose, x, list_, rule, told):
            a = x["answer"]; when = f"{told} can see it now, with what you wrote." if told else f"{boss or 'Whoever you answer to'} {sees} it {short_day(x['manager_on'])}, with whatever you write here."
            return d.panel(x["name"] if whose == "team" else x["what"], d.stack(d.sub(f"{x['what']}: {x['count']} in the last month", f"{x['role']}, {x['branch']}. It became a pattern {short_day(x['began'])}.") if whose == "team" else d.sub(f"{x['count']} in the last month", f"It became a pattern {short_day(x['began'])}. You heard first. {when}"),
                d.note("A patient could be hurt by this", "That's why it went to you and your manager on the same day." if whose == "mine" else "That's why you're seeing it the same day they are.", "red") if x["harm"] else "", d.note("It's happening all over the branch", "Other people here have the same trouble more than luck explains, so look at the step before the person.", "cyan") if x["shared"] else "",
                list_, d.note("The rule", f"{rule['says']} It comes from {rule['source']}.", "cyan") if rule else d.note("There's no rule for this", NO_RULE[x["kind"]], "cyan") if x["kind"] in NO_RULE else "",
                d.note("What you wrote" if whose == "mine" else f"What {x['name'].split()[0]} wrote", a["words"] + (f" What would help: {a['help'][:1].lower() + a['help'][1:]}." if a.get("help") and a["help"] != HELP[0] else ""), "mint") if a else d.txt("They haven't written anything yet.") if whose == "team" else "",
                d.form(f"/account/work/{quote(x['key'])}", d.say("words", "What got in the way?", rows=2, need=True, value=(a or {}).get("words", "")), d.say("help", "What would help?", options=[(h, h) for h in HELP], value=(a or {}).get("help", HELP[0])), save="Save your answer" if not a else "Change your answer") if whose == "mine" else ""), d.tag(f"You and {x['name'].split()[0]}" if whose == "team" else "Only you" if not told else "You and your manager", "mint" if whose == "mine" and not told else "violet"))
        def line(p, s): l = by[(p, s)]; return d.R(el("b", called(s)), f"{len(l):,}", "FAITH worked it out" if p == "worked out" else "In the record", short_day(max(r["at"] for r in l).date().isoformat()), href=f"/account/work?{urlencode({'kind': p + '|' + s})}#list", on=kind == f"{p}|{s}")
        order = sorted(by, key=lambda t: (t[0] != "record", t[1] not in OURS, called(t[1]))); table = d.flush("Everything with your name on it", d.table(["What it is", "How many", "Where it's from", "Last one"], [line(*t) for t in order], empty="Nothing in FAITH has your name on it.", stacks=True), d.txt(f"{len(held):,} in all"))
        size = 40; n = len(shown); at = max(1, min(at, (n + size - 1) // size or 1)); part = sorted(shown, key=lambda r: ((r["body"] or {}).get("day") or (r["body"] or {}).get("date") or r["at"].isoformat(), r["key"]), reverse=True)[(at - 1) * size:at * size]
        def text(r): b = r["body"] or {}; s = SHOW.get(r["source"]); return (s(b) if s else ", ".join(f"{x.replace('_', ' ')}: {y}" for x, y in b.items() if x not in ("made_up", "staff_id") and isinstance(y, (str, int, float)))) if r["source"] in OURS else VISIT.get(b.get("kind"), (b.get("kind") or called(r["source"])).capitalize())
        list_ = el("div", d.flush(called(kind.split("|", 1)[1]), d.table(["When", "What", "Patient"], [d.R(short_day((r["body"] or {}).get("day") or (r["body"] or {}).get("date") or r["at"].date().isoformat()), text(r), seen.get(r["patient_id"], "A patient you don't see now" if r["patient_id"] else ""), href=k.url("CL01", patientId=r["patient_id"]) if r["patient_id"] in seen else None) for r in part], stacks=True), d.txt(f"{(at - 1) * size + 1:,} to {min(at * size, n):,} of {n:,}")), d.wrap("flex", *[d.btn(t, "/account/work?" + urlencode({"kind": kind, "page": p}) + "#list") for t, p, ok in (("Back", at - 1, at > 1), ("More", at + 1, at * size < n)) if ok]), id="list") if shown else ""
        none = d.note("Nothing in your work keeps coming up", "If something runs late four times in a month, it shows here first. You'll have two business days to say what got in the way before anybody else sees it.", "mint") if not mine else ""
        from_team = j(el("h2", "From people who answer to you", style="margin:8px 0 0;font-size:1.25rem"), *[card(*t) for t in parts if t[0] == "team"]) if team else ""
        return k.desk("MYW", d.stack(none, *[card(*t) for t in parts if t[0] == "mine"], from_team, table, list_, d.note("One thing this page can't count", "A complaint or an incident is a private case, and it never shows here, whoever it names. Everybody's page says this, all the time, so seeing it tells you nothing about you. The compliance lead can answer a question about one.", "cyan"), d.txt(f"This was read from the database {clock(now)}, for you and nobody else. Something wrong in it? Tell your manager or the compliance lead and they'll fix the record. The old version stays under the new one.")), actions=[d.btn("Your profile", k.url("AC04"))])
    def bosses(c):
        """Whoever this person answers to, in their own branch, or the leaders who have all of them."""
        b = g.me["branch"]; return [r["person_id"] for r in c.execute("select person_id, branch from person where kind = 'person' and active and role = any(%s) and person_id <> %s", (ABOVE.get(g.me["role"], ["Administrator"]), g.me["person_id"])) if b in (None, "All") or r["branch"] in (b, None, "All")]

    @k.change("/account/work/<key>")
    def answer(key):
        words, help_ = said("words", 600), said("help", 60); k.fresh(whole=True)
        with k.seen() as c:
            x = next((x for x in patterns(c)[0] if x["key"] == key), None)
            if not x: return k.refuse("A pattern that isn't yours", None, 404)
            if not words: return k.back("Write a few words first.", again=True)
            store.put(c, "pattern-answer", key, dict(words=words, help=help_ if help_ in HELP else HELP[0], at=k.now(c).isoformat(timespec="minutes")), None, None, why="Answered for their own work"); k.note(c, "changed", "Answered for their own work", kind=x["kind"])
        return k.back("Saved. It goes with the pattern when your manager sees it." if not x["told"] else "Saved. Your manager sees it now.")
