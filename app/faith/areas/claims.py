"""Claims: what each one waits on, the person who says yes to it, and what happened after it went (RV05, with a list and a page for the codes).

One claim names one missing thing, and who has it. A person authorizes each claim and only what they looked at: if a visit, a date, a code,
the amount, the payer or the provider changes after that, the yes is out and somebody looks again (OD-11, HH-317, HH-374).
FAITH isn't connected to any payer. Sending writes a receipt with a made-up number, and the page says so."""
import hashlib, json, re
from collections import Counter
from datetime import datetime, timedelta
from urllib.parse import urlencode
from flask import g, request
from psycopg.types.json import Jsonb
from .. import question, store, words
from ..engine.claims import MISSING, NOT_NEEDED, OK, UNSURE, words_of
from ..engine.lines import many
from ..rules.library import NoRule, read
from ..ui import desk as d
from ..ui.html import el, j
from ..words import dollars, short_day
from .episodes import a_day
from .needs import door as opens, stamp

NO_REASONS = ("No timely face-to-face visit in the record", "Visits above the approved number", "Records not received")          # the reasons FAITH can hold against the chart by itself. A person reads any other
SAYS_YES = {"Biller", "Billing lead", "Administrator", "Founder"}          # who may authorize a claim. A coder decides codes and nothing else
STAGE = {"held": ("Held", "warn"), "ready for a person": ("Ready for a person", "cyan"), "authorized": ("Authorized", "mint"), "changed since the yes": ("Changed since the yes", "red"), "sent": ("Sent", "cyan"), "can't tell if it went": ("Can't tell if it went", "red"),
         "accepted": ("Accepted, not decided", "cyan"), "no decision yet": ("No decision yet", "warn"), "rejected": ("Rejected", "red"), "denied": ("Denied", "red"), "appealed": ("Appealed", "violet"), "paid": ("Paid", "mint"), "paid short": ("Paid short", "warn"), "paid on appeal": ("Paid on appeal", "mint"), "taken back": ("Taken back", "red")}
VIEWS = {"held": ("Held", ("held",)), "ready": ("Ready for a person", ("ready for a person", "authorized", "changed since the yes", "rejected")), "out": ("Out, waiting on the payer", ("sent", "accepted", "no decision yet", "can't tell if it went")), "back": ("Went out with a piece missing", ()), "codes": ("Diagnoses with no provider's words", ()), "due": ("Finished, with no claim yet", ()), "coming": ("Still running", ())}
RESULT = {OK: ("Met", "mint"), MISSING: ("Missing", "red"), UNSURE: ("Can't tell", "violet"), NOT_NEEDED: ("Not needed", "mute")}
SIZE = 40

def cents(t):
    """What somebody typed as an amount, in whole cents, or None."""
    m = re.fullmatch(r"\$?(\d{1,3}(?:,?\d{3})*|\d+)(?:\.(\d\d))?", (t or "").strip()); return int(m[1].replace(",", "")) * 100 + int(m[2] or 0) if m and len(m[1]) < 10 else None
def lock(c, key): c.execute("select pg_advisory_xact_lock(hashtext(%s))", (key,))
def print_of(covers): return hashlib.sha256(json.dumps(covers, sort_keys=True, default=str).encode()).hexdigest()[:16]
def dates(b): return f"{short_day(b['first_day'])} to {short_day(b['last_day'])}"
def person(w): return "Nobody yet" if not w else w["name"] + (f", {words.low(w['role'])}" if w["role"] != w["name"] else "")
def next_moment(now, work):
    """When this step happened: always after the one before it, even in the same second, so the last thing somebody decided is the one that counts."""
    last = max((datetime.fromisoformat(x["at"]) for x in work if x["at"]), default=None); return max(now.replace(microsecond=0), last + timedelta(seconds=1) if last else now.replace(microsecond=0)).isoformat()
def holds(w): t = person(w); return "Nobody has it yet" if not w else f"{t}, has it" if ", " in t else f"{t} has it"

def claim_queue(c, show):
    """Read the counts and the selected list in the same database snapshot.

    A claim may also need a look back. Count both lists without transferring
    every claim's supporting evidence, replies and code history to the app.
    The record key keeps the original tie order for pagination.
    """
    rows = c.execute("""
        with summary as materialized (
            select record_key, body, source,
                   case when source = 'claim-check' then body->>'stage' end as stage,
                   source = 'claim-check' and body->>'look_back' = 'true' as review
              from worked_out
             where source in ('claim-check', 'claim-coming', 'claim-due')
                or (source = 'code-line' and body->>'state' in ('none', 'asked the office')
                    and body->'hits' = '[]'::jsonb)
        ), queues as (
            select record_key, body, review,
                   case when source = 'claim-due' then 'due'
                        when source = 'claim-coming' then 'coming'
                        when source = 'code-line' then 'codes'
                        when stage = any(%(held)s) then 'held'
                        when stage = any(%(ready)s) then 'ready'
                        when stage = any(%(out)s) then 'out' end as tab
              from summary
        )
        select tab, review, record_key,
               case when tab = %(show)s or (review and %(show)s = 'back') then body end as item
          from queues
         order by record_key
    """, dict(show=show, **{v: list(VIEWS[v][1]) for v in ('held', 'ready', 'out')}))
    counts, picked = dict.fromkeys(VIEWS, 0), []
    for row in rows:
        if row["tab"]:
            counts[row["tab"]] += 1
        if row["review"]:
            counts["back"] += 1
        if row["item"] is not None:
            if show == "due":
                row["item"]["key"] = row["record_key"]
            picked.append(row["item"])
    return counts, picked


def routes(app, k):
    def new(sid, path, title, needs, role, purpose, rule, find=None):
        k.live.add(sid, path="", needs=needs, only=None, find=find); k.live.made[sid].update(title=title, area="Revenue", edition="desktop", role=role, purpose=purpose, rule=rule); return k.screen(sid, path=path)
    def heads(c, pids): return {r["patient_id"]: r["n"] for r in c.execute("select patient_id, (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients' and patient_id = any(%s)", (list(pids),))}
    def one(c, key): return next((r["body"] for r in store.worked(c, "claim-check", key=key)), None)
    def where(b, x):
        """The page where this check gets settled."""
        pid = b["patient"]
        if x["id"] in ("diagnosis", "group"): return k.url("COD", patientId=pid)
        if x["id"] == "approval": return (x["record"] and k.url("RV03", request=x["record"][1])) or k.url("APR")
        if x["id"] == "coverage": return k.url("COV")
        if x["id"] in ("visits", "filing"): return None
        return opens(k, pid, x["record"]) or (f"/patients/{pid}" if k.may("patients") else None)

    # ---- The list

    @new("CLM", "/revenue/claims", "Claims", ["claim-check"], "Biller", "Every claim that hasn't been decided, and the one thing each held claim waits on.", "One claim, one missing thing, one person who has it.")
    def claims():
        k.fresh(); a = request.args; show = a.get("show") if a.get("show") in VIEWS else "held"; wait, who = a.get("wait"), a.get("who")
        with k.seen() as c:
            n, pick = claim_queue(c, show)
            first = (lambda b: b["one"] and b["one"]["id"]) if show != "codes" else lambda b: None; holds = Counter(b["one"]["name"] for b in pick if b.get("one")); hands = Counter(b["one"]["who"]["name"] for b in pick if b.get("one")); names_ = {b["one"]["name"]: b["one"]["id"] for b in pick if b.get("one")}
            pick = [b for b in pick if (not wait or first(b) == wait) and (not who or b.get("one") and b["one"]["who"]["name"] == who)]
            pick.sort(key=lambda b: (str((b.get("one") or {}).get("since") or b.get("last_day") or b.get("first_day")), b["patient"])); pages = max(1, -(-len(pick) // SIZE)); p = min(max(1, int(a["p"]) if a.get("p", "").isdigit() else 1), pages); rows = pick[(p - 1) * SIZE:p * SIZE]; H = heads(c, {b["patient"] for b in rows}); k.note(c, "read", "Claims", None, show=show, count=len(pick))
        Q = lambda **n: "/revenue/claims?" + urlencode({x: v for x, v in {"show": show, "wait": wait, "who": who, **n}.items() if v}); name = lambda b: H.get(b["patient"], b["patient"]); amount = lambda b: dollars(b["expected_cents"])
        if show == "codes": head = ["Patient", "On the plan", "The provider's words", "Where it stands"]; body = [d.R(d.sub(name(b), b["patient"]), f"{b['code']}, {b['words']}", d.u("none", "red"), "The office was asked" if b["state"] == "asked the office" else "A coder decides", href=f"/patients/{b['patient']}/codes") for b in rows]
        elif show == "due": head = ["Patient", "Dates", "Visits made", "What it comes to"]; body = [d.R(d.sub(name(b), b["payer"]), d.sub(dates(b), f"Ended {short_day(b['last_day'])}"), str(len(b["visit_ids"])), worth(b), href=f"/revenue/claims/start/{b['key']}") for b in rows]
        elif show == "coming": head = ["Patient", "Dates", "Its claim would wait on", "Who has it"]; body = [d.R(d.sub(name(b), b["payer"]), d.sub(dates(b), f"{many(b['days_left'], 'day')} to go" if b["days_left"] else "Ends today"), b["one"]["what"][:1].upper() + b["one"]["what"][1:] if b["one"] else "Nothing", person(b["one"]["who"]) if b["one"] else "", href=f"/patients/{b['patient']}" if k.may("patients") else None) for b in rows]
        elif show == "held": head = ["Patient", "The one thing it waits on", "Who has it", "Waiting since", "Amount"]; body = [d.R(d.sub(name(b), f"{b['payer']} · {dates(b)}"), b["one"]["what"][:1].upper() + b["one"]["what"][1:], person(b["one"]["who"]), short_day(b["one"]["since"]) if b["one"]["since"] else "No date", amount(b), href=f"/revenue/claims/{b['claim_id']}") for b in rows]
        elif show == "back": head = ["Patient", "What it went out without", "Who has it", "Sent", "Amount"]; body = [d.R(d.sub(name(b), f"{b['payer']} · {dates(b)}"), b["one"]["what"][:1].upper() + b["one"]["what"][1:], person(b["one"]["who"]), short_day(b["sent"]), amount(b), href=f"/revenue/claims/{b['claim_id']}") for b in rows]
        else: head = ["Patient", "Where it stands", "Yes from" if show == "ready" else "Sent", "Last day to file" if show == "ready" else "Last answer", "Amount"]; body = [d.R(d.sub(name(b), f"{b['payer']} · {dates(b)}"), d.tag(*STAGE[b["stage"]]), (b["yes"]["name"] if b["yes"] else "Nobody yet") if show == "ready" else short_day(b["sent"]), (b["file_by"] and d.sub(words.nice_day(b["file_by"]), many(b["days_to_file"], "day") + " left" if b["days_to_file"] is not None else "") or "In the plan's contract") if show == "ready" else f"{b['replies'][-1]['reply']}, {short_day(b['replies'][-1]['at'])}" if b["replies"] else "Nothing yet", amount(b), href=f"/revenue/claims/{b['claim_id']}") for b in rows]
        turn = d.wrap("between pad", d.txt(f"Page {p} of {pages}"), d.flex(d.btn("Previous page", Q(p=p - 1), off=None if p > 1 else "This is the first page"), d.btn("Next page", Q(p=p + 1), off=None if p < pages else "This is the last page"))) if pages > 1 else ""
        side = j(d.panel("What they wait on", d.rows([(d.link(x, Q(wait=names_[x], who=None, p=None)), str(m)) for x, m in holds.most_common()]), many(sum(holds.values()), "claim")) if holds else d.panel("What they wait on", d.none("Nothing is missing on these.")),
            d.panel("Who has it", d.rows([(d.link(x, Q(who=x, wait=None, p=None)), str(m)) for x, m in hands.most_common()])) if hands else "", d.panel("Other lists", d.rows([(d.link(VIEWS[v][0], f"/revenue/claims?show={v}"), str(n[v])) for v in ("due", "back", "codes", "coming") if v != show])))
        filt = d.flex(d.txt(f"Showing {len(pick)} of {n[show]}"), d.btn("Show them all", f"/revenue/claims?show={show}")) if wait or who else ""
        told = d.note(f"{many(n['due'], 'finished period')} {'has' if n['due'] == 1 else 'have'} no claim yet", j("The days are over, visits were made, and nobody has started the claim. ", d.link("See them", "/revenue/claims?show=due")), "warn") if n["due"] and show != "due" else ""
        return k.desk("CLM", j(told, d.stats(("Held", str(n["held"]), "Each names one missing thing", "warn" if n["held"] else "mint", "/revenue/claims?show=held"), ("Ready for a person", str(n["ready"]), "Every check is met", "cyan", "/revenue/claims?show=ready"), ("Out", str(n["out"]), "Waiting on the payer", "", "/revenue/claims?show=out"), ("Went out short", str(n["back"]), "A piece is still missing", "red" if n["back"] else "mint", "/revenue/claims?show=back")),
            d.cols(1.9, 1, d.flush(VIEWS[show][0], j(filt, d.table(head, body, stacks=True, empty="No claim is held." if show == "held" else "Nothing here right now."), turn), many(len(pick), "diagnosis" if show == "codes" else "claim") if show != "codes" else str(len(pick))), side)), actions=[d.btn("Money that doesn't match", u) if (u := k.url("RV01")) else "", d.btn("Denials", u) if (u := k.url("RV06")) else ""])

    # ---- A claim that nobody has started (CMK). FAITH lists what was done and does the sums. A biller makes it, and it still needs its checks and a yes

    def worth(b): return dollars(b["by_visit"]) if b["by_visit"] is not None else (dollars(b["low_cents"]) if b["low_cents"] == b["high_cents"] else f"{dollars(b['low_cents'])} to {dollars(b['high_cents'])}") if b["low_cents"] else "Not known yet"
    def due_one(c, key): return next((r["body"] for r in store.worked(c, "claim-due", key=key)), None)
    def any_due(c, ctx):
        r = c.execute("select record_key from worked_out where source = 'claim-due' and (%(p)s::text is null or patient_id = %(p)s) order by body->>'last_day' limit 1", {"p": ctx.get("patientId")}).fetchone(); return dict(due=r["record_key"]) if r else None
    @new("CMK", "/revenue/claims/start/<due>", "Make a claim", ["claim-due"], "Biller", "The visits made in 30 days that are over, and the claim a biller makes from them.", "A claim says what was done. FAITH never adds a visit and never sends a claim nobody said yes to.", find=any_due)
    def start_a_claim(due):
        k.fresh()
        with k.seen() as c:
            b = due_one(c, due)
            if not b: return k.refuse("A period with no claim", None, 404)
            pid = b["patient"]; name = heads(c, [pid]).get(pid, pid); N = k.names(c); k.note(c, "read", "A period with no claim", pid)
        med = b["kind"] == "Medicare"; can = g.me["role"] in SAYS_YES and k.may_write("claims"); G = b["group"]
        price = d.txt(f"Medicare pays one amount for the 30 days. These codes put it at {worth(b)}, and the range is there because the amount turns on how the questions about function were answered. Fewer visits than Medicare's minimum for the group pay by the visit instead, so check it before you type it in." if b["low_cents"] else "FAITH can't work out Medicare's group for this one yet" + (f": {G['why'][:1].lower() + G['why'][1:].rstrip('.')}." if G and G.get("why") else ".") + " Type what the claim comes to.") if med else d.txt(f"{b['payer']} pays by the visit. At its rates on file these come to {worth(b)}." if b["by_visit"] is not None else f"{b['payer']} has no rate on file for one of these visits, so type what the claim comes to.")
        form = d.form(f"/revenue/claims/start/{due}/make", price, d.say("total", "What the claim comes to", value="" if b["by_visit"] is None else f"{b['by_visit'] / 100:.2f}", need=True, inputmode="decimal", hint="In dollars, like 1830.00") if b["by_visit"] is None else "", d.say("looked", "I looked at these visits, and they're the ones that were made", "checkbox", need=True), save="Make the claim", seen=str(len(b["visit_ids"])))
        side = j(d.panel("Make the claim", form) if can else d.panel("Make the claim", d.txt("A biller makes this one.")), d.panel("What it will wait on", d.stack(*[d.sub(x["name"], x["says"]) for x in b["waits"]])) if b["waits"] else d.note("Nothing is missing", "Every check is met, so a person can say yes as soon as it's made.", "mint"))
        return k.desk("CMK", j(d.stats(("Patient", name, pid), ("Dates", dates(b), f"Period {b['period']} since care started {short_day(b['start_of_care'])}"), ("Visits made", str(len(b["visit_ids"])), ", ".join(f"{m} {words.DISCIPLINE.get(x, x).lower()}" for x, m in b["visits"].items()))),
            d.cols(1.5, 1, d.flush("The visits", d.table(["Day", "Visit", "By"], [[short_day(a), words.VISIT.get(t, t), N.get(w, "Not on file")] for a, t, w in b["days"]], stacks=True), b["payer"]), side)), title="Make a claim", actions=[d.btn("All of them", "/revenue/claims?show=due")], ctx=dict(patientId=pid))
    @k.change("/revenue/claims/start/<due>/make", writes="claims", only=SAYS_YES)
    def make_a_claim(due):
        to = f"/revenue/claims/start/{due}"
        with k.seen() as c:
            lock(c, "claims " + due.split(":")[0]); k.fresh(); b = due_one(c, due)
            if not b: return k.back("That claim is already made, or there's nothing to bill for those days.", to="/revenue/claims?show=due")
            if request.form.get("seen") != str(len(b["visit_ids"])): return k.back("The visits changed since you opened this. Look again before you make it.", to=to)
            if request.form.get("looked") != "yes": return k.back("Check the box that says you looked at the visits.", to=to, again=True)
            total = b["by_visit"] if b["by_visit"] is not None else cents(request.form.get("total"))
            if not total: return k.back("Type what the claim comes to, like 1830.00.", to=to, again=True)
            pid = b["patient"]; n = c.execute("select count(*) n from record where source = 'claims' and patient_id = %s", (pid,)).fetchone()["n"] + 1
            while store.get(c, "claims", key := f"{pid}-C{n:02d}"): n += 1
            last = c.execute("select body from record where source = 'claims' and body->>'payer_id' = %s and (body->>'expected_cents')::bigint > 0 order by body->>'to' desc, record_key limit 1", (b["payer_id"],)).fetchone(); x = last and last["body"]; charge = (total * x["charge_cents"] + x["expected_cents"] // 2) // x["expected_cents"] if x else total          # the agency charges this payer the same share over what it pays as on its last claim
            store.put(c, "claims", key, dict(claim_id=key, patient_id=pid, payer_id=b["payer_id"], branch=b["branch"], **{"from": b["first_day"], "to": b["last_day"]}, visits=b["visits"], visit_ids=b["visit_ids"], charge_cents=charge, expected_cents=total, status="Not sent yet", sent=None, hold_reason=None, made_by=g.me["person_id"], made_up=True), pid, b["branch"], why="Made a claim"); k.note(c, "changed", "Made a claim", pid, claim=key)
        return k.back("Made. It can't go until its checks are met and somebody says yes.", to=f"/revenue/claims/{key}")

    # ---- RV05, one claim

    def find(c, ctx):
        r = c.execute("select record_key from worked_out where source = 'claim-check' and (%(p)s::text is null or patient_id = %(p)s) order by (body->>'held')::boolean desc, body->>'last_day' desc limit 1", {"p": ctx.get("patientId")}).fetchone() or c.execute("select record_key from worked_out where source = 'claim-check' order by (body->>'held')::boolean desc, body->>'last_day' desc limit 1").fetchone()
        return dict(claim=r["record_key"]) if r else None
    @k.screen("RV05", needs=["claim-check"], find=find)
    def claim(claim):
        k.fresh()
        with k.seen() as c:
            b = one(c, claim)
            if not b: return k.refuse("A claim", None, 404)
            pid = b["patient"]; name = heads(c, [pid]).get(pid, pid); N = k.names(c); today_ = k.now(c).date().isoformat(); fam = sorted((r["body"] for r in store.worked(c, "claim-check", pid)), key=lambda x: x["first_day"]); vs = {r["record_key"]: r["body"] for r in c.execute("select record_key, body from record where source = 'visits' and record_key = any(%s)", (b["visit_ids"] or [],))}; k.note(c, "read", "A claim", pid, claim=claim); lib = read(c)
            asked = {r["record_key"]: r["body"] for r in c.execute("select record_key, body from record where source = 'record-requests' and record_key = any(%s)", (b["asked"],))} if k.may("record-requests") else {}
        can = g.me["role"] in SAYS_YES and k.may_write("claim-work"); st = b["stage"]; base = f"/revenue/claims/{claim}"; bad = [x for x in b["checks"] if x["state"] in (MISSING, UNSURE)]; seen = print_of(b["covers"]); w = b["one"]
        grp = b["group"]; V = many(len(b["visit_ids"] or []), "visit"); idle = [x["name"].lower() for x in b["checks"] if x["state"] == NOT_NEEDED]; order = sorted((x for x in b["checks"] if x["state"] != NOT_NEEDED), key=lambda x: x["id"] != (w or {}).get("id"))
        brief = lambda x: {"coverage": f"Checked {short_day(x['since'])}" if x["since"] else "", "face": "The office's visit note", "notes": f"{V}, {'every note' if len(b['visit_ids'] or []) != 1 else 'its note'} signed", "diagnosis": f"{many(len(b['covers']['codes']), 'code')} on the plan", "group": grp and grp["hipps"] and grp["where"]["illness"], "visits": f"{V} in the chart", "filing": f"By {words.nice_day(b['file_by'])}" if b["file_by"] and not b["sent"] else ""}.get(x["id"]) or x["says"].split(". ")[0].rstrip(".")
        proof = lambda x: (lambda t: d.link(t, u, cls="", title=x["says"]) if x["record"] and (u := where(b, x)) else el("span", t, title=x["says"]))(x["says"] if x["state"] != OK else brief(x))
        checks = d.flush(f"{name}  /  Billing period {b['period']:02d}", d.table(["Check", "Source", "Result", "Owner"], [d.R(x["name"], proof(x), d.tag(*RESULT[x["state"]]), el("span", x["who"]["name"].split()[0][0] + ". " + x["who"]["name"].split()[-1], title=person(x["who"]), cls="nowrap"), on=bool(w) and x["id"] == w["id"]) for x in order], stacks=True) + (d.wrap("pad", d.txt(f"{b['payer']} doesn't need {' or '.join(idle)}.")) if idle else ""), d.tag(f"{many(len(bad), 'exception')}", "warn") if bad else d.tag("Every check met", "mint"))
        go = w and where(b, w)
        if w and not b["sent"]: top = d.wrap("note warn", el("b", f"Held for one thing: {w['what']}"), el("p", f"{w['says']} {holds(w['who'])}" + (f", and the piece comes from {w['who']['holder']}." if w["who"].get("holder") else ".") + (f" {many(len(b['also']), 'more check')} after this one." if b["also"] else "") + (f" {many(b['days_to_file'], 'day')} left to file." if b["days_to_file"] is not None and b["days_to_file"] >= 0 else "")), d.wrap("flex", d.btn("Open it", go), style="margin-top:12px") if go else "")
        elif w: top = d.note(f"It went out without {w['what']}", f"{w['says']} {holds(w['who'])}. " + ("The money was paid, so a person decides what has to be told to the payer." if b["paid_cents"] else "A person decides whether to fix it or take the claim back."), "red")
        elif st == "changed since the yes": top = d.note("Somebody has to look again", f"{b['yes']['name']} said yes {stamp(b['yes']['at'])}. Since then {' and '.join(b['changed'])} changed, so that yes doesn't cover this claim.", "red")
        elif st == "authorized": top = d.note("Authorized", f"{b['yes']['name']} said yes {stamp(b['yes']['at'])}. It can go.", "mint")
        elif st == "ready for a person": top = d.note("Ready for a person", "Every check is met. Nothing goes until somebody looks at it and says yes." + (" The billing record still says it's on hold, and doesn't say why. " + next((x["says"] for x in b["checks"] if x["id"] == "orders"), "") if b["status"] == "On hold" else ""))
        else: top = d.note(STAGE[st][0], next((x["says"] for x in b["nine"] if x["name"] == {"rejected": "Rejected", "can't tell if it went": "Can't tell if it went", "paid": "Matched to the money", "paid short": "Matched to the money", "paid on appeal": "Matched to the money", "denied": "What follows", "appealed": "What follows"}.get(st, "Acknowledged")), ""), STAGE[st][1] if STAGE[st][1] in ("red", "warn", "mint", "violet") else "cyan")
        after = d.flush("After it's sent", d.table(["What happened", "", "What the record says"], [[x["name"], d.tag(x["state"].capitalize(), {"yes": "cyan", "no": "mute", "waiting": "warn", "short": "warn", "not known": "violet"}.get(x["state"], "mute")), x["says"]] for x in b["nine"]], stacks=True), f"Sent {short_day(b['sent'])}" if b["sent"] else "Not sent")
        med = b["kind"] == "Medicare"; bare = [x for x in b["checks"] if x["id"] == "notes" and x["state"] == MISSING]
        facts = [("Group on file", "None. These claims don't carry one"), ("Worked out now", grp["hipps"] if grp and grp["hipps"] else "Needs a coder")] if med else []
        if med and b["price_low_cents"]: facts.append(("Medicare's price for that group", dollars(b["price_low_cents"]) if b["price_low_cents"] == b["price_high_cents"] else f"{dollars(b['price_low_cents'])} to {dollars(b['price_high_cents'])}"))
        facts += [("Expected", d.u(dollars(b["expected_cents"]), "cyan")), ("Paid", dollars(b["paid_cents"]) if b["paid_cents"] is not None else "Nothing yet")] + ([("Visits with no signed note", d.u(str(len(bare[0]["more"])), "warn"))] if bare else [])
        side = d.panel("Period details", d.stack(el("div", d.wrap("cap", f"{b['payer']}"), el("div", dates(b), cls="big cyan", style="font-size:1.75rem;font-weight:650"), d.txt(f"Care started {short_day(b['start_of_care'])} · {many(len(b['visit_ids'] or []), 'visit')} made")), d.rows(facts), d.txt("The price is a range because the function answers Medicare uses aren't in the record, and it's before the local wage adjustment. The expected amount is made up.") if med and b["price_low_cents"] else "",
            d.note("Only care already given", "A claim says what was done. Nothing here asks for another visit or another code.", "warn")))
        law = b["law"]; hist = [x for x in b["work"] if x["step"] in ("yes", "taken back", "sent", "file", "reply", "corrected", "closed")]; TOLD = {"yes": "Said yes", "taken back": "Took the yes back", "sent": "Sent", "file": "The file was", "reply": "The claim was", "corrected": "Corrected", "closed": "Closed"}
        yes = d.dialog("yes", "Authorize this claim", d.form(f"{base}/yes", d.rows([("Patient", name), ("Payer", b["payer"]), ("Doctor", N.get(b["provider"], "Not on file")), ("Dates", dates(b)), ("Visits", ", ".join(f"{m} {words.DISCIPLINE.get(x, x).lower()}" for x, m in (b["visits"] or {}).items())), ("Diagnoses", ", ".join(b["covers"]["codes"])), ("Amount", dollars(b["expected_cents"]))]), d.txt("Your yes covers exactly this. If any of it changes, somebody has to look again."), d.note("Indiana law asks for this", f"{law['says']} {law['source']}.") if law else "", d.say("looked", "I looked at this claim and what's behind it", "checkbox", need=True), save="Yes, it can go", seen=seen))
        send = d.dialog("send", "Send this claim", d.form(f"{base}/send", d.txt(f"{b['yes']['name']} said yes {stamp(b['yes']['at'])}." if b["yes"] else ""), d.note("This is a stand-in", "FAITH isn't connected to a payer or a clearinghouse. It writes a receipt with a made-up number, and nothing leaves.", "violet"), save="Send it", seen=seen))
        got = d.dialog("got", "What came back?", d.form(f"{base}/reply", d.say("what", "What came back", options=[("file accepted", "The file was accepted"), ("file rejected", "The file was rejected"), ("claim accepted", "The payer accepted the claim"), ("claim rejected", "The payer rejected the claim")], need=True, hint="A yes to the file isn't a yes to the claim"), d.say("note", "What it said", rows=2, hint="Needed when something was rejected"), save="Write it down"))
        came = d.dialog("paid", "A payment came", d.form(f"{base}/paid", d.say("day", "The day it was paid", "date", today_, min=b["sent"], max=today_, need=True), d.say("amount", "How much", hint=f"In dollars. {dollars(b['expected_cents'])} was expected", inputmode="decimal", need=True), d.say("note", "What the payer's page says, if it's short", rows=2), d.note("This is a stand-in", "FAITH isn't connected to a payer or a bank. You're copying a made-up page.", "violet"), save="Write it down")); turned = d.dialog("denied", "The payer said no", d.form(f"{base}/denied", d.say("day", "The date on the letter", "date", today_, min=b["sent"], max=today_, need=True), d.say("reason", "The payer's reason", options=[(x, x) for x in NO_REASONS] + [("other", "Something else")], need=True), d.say("words", "The payer's own words", rows=2, hint="Needed for something else"), d.say("due", "The last day to appeal, if the letter says one", "date", min=b["sent"]), save="Write it down"))
        family = d.dialog("family", f"{name}'s claims", d.table(["Dates", "Payer", "Where it stands", "Amount"], [d.R(dates(x), x["payer"], d.tag(*STAGE[x["stage"]]), dollars(x["expected_cents"]), href=f"/revenue/claims/{x['claim_id']}", on=x["claim_id"] == claim) for x in fam], stacks=True))
        paper = next((x["more"] for x in b["checks"] if x["id"] == "notes"), []); source = d.dialog("source", "What's on the claim", d.table(["Visit", "Day", "By", "Note"], [d.R(words.VISIT.get(v["visit_type"], words.DISCIPLINE.get(v["discipline"], "Visit")), short_day(v["date"]), N.get(v["staff_id"], "Not on file"), d.tag("Not signed", "red") if i in paper else d.tag("Signed", "mint"), href=opens(k, pid, ["visits", i])) for i, v in sorted(vs.items(), key=lambda t: (t[1]["date"], t[0]))], stacks=True), d.txt(f"Claim {claim}. The amounts are made up."))
        fix = d.dialog("fix", "What isn't met", d.stack(*[d.wrap("sheetRow", d.sub(x["name"], x["says"]), d.txt(f"What closes it: {x['what']}. {holds(x['who'])}."), d.flex(d.btn("Open it", u) if (u := where(b, x)) else "")) for x in bad])) if bad else ""
        undo = d.dialog("undo", "Take the yes back", d.form(f"{base}/taken-back", d.say("note", "Why", rows=2, need=True), save="Take it back"))
        live = b["yes"] and not b["changed"] and not b["sent"]; may_yes = st in ("ready for a person", "changed since the yes") or st == "rejected" and not w; redo = st == "rejected" and b["yes"] and not b["changed"] and b["yes"]["at"] > max((x["at"] for x in b["work"] if x["step"] in ("reply", "file") and x["answer"] == "rejected"), default="")
        buttons = d.flex(d.btn("Send it", tone="primary", open="send") if can and (live and st == "authorized" or redo) else "", d.btn("Take the yes back", open="undo") if can and (live or redo) else "", d.btn("What came back?", tone="primary", open="got") if can and b["sent"] and st in ("sent", "can't tell if it went", "accepted", "no decision yet") else "", d.btn("A payment came", open="paid") if can and b["sent"] and st in OPEN else "", d.btn("They said no", open="denied") if can and b["sent"] and st in OPEN and not b["denied"] else "")
        draft = d.panel("This claim", d.stack(d.rows([("Ready since", short_day(b["last_day"])), ("Yes from", f"{b['yes']['name']}, {stamp(b['yes']['at'])}" if b["yes"] else "Nobody yet"), ("Sent", short_day(b["sent"]) if b["sent"] else "No"), ("Receipt", next((x["receipt"] for x in reversed(b["work"]) if x["step"] == "sent" and x["receipt"]), "In the first records" if b["sent"] else "No receipt")), ("Last day to file", (words.nice_day(b["file_by"]) + (f" · {many(b['days_to_file'], 'day')}" if b["days_to_file"] is not None and not b["sent"] else "")) if b["file_by"] else "In the plan's contract, which isn't on file")]), buttons, *[d.txt(f"{TOLD[x['step']]}{' ' + x['answer'] if x['answer'] else ''}{', ' + x['name'] if x['name'] else ''} · {stamp(x['at'])}{'. ' + x['note'] if x['note'] else ''}") for x in reversed(hist)]), d.tag(*STAGE[st]))
        more = d.panel("What followed", d.rows([(d.link("The denial", u), "") for x in b["denied"] if (u := k.url("RV06", appeal=x))] + [(d.link("The records they asked for", u), short_day(asked.get(x, {}).get("asked")) if asked.get(x) else "") for x in b["asked"] if (u := k.url("RRQ", request=x))] + ([(d.link("The money for it", u), "")] if b["paid"] and (u := k.url("RV07", obligation=claim)) else []))) if b["denied"] or b["asked"] or b["paid"] else ""
        act = d.btn("Authorize", tone="primary", open="yes") if may_yes and can and not redo else d.btn("Review exceptions", tone="primary", open="fix") if bad else ""
        return k.desk("RV05", d.cols(1.55, 1, d.stack(top, checks, after), d.stack(side, draft, more)), actions=[d.btn("Claim family", open="family"), d.btn("Source file", open="source"), act], ctx=dict(patientId=pid), dialogs=[x for x in (family, source, fix, yes if may_yes and can and not redo else "", send if can and (live or redo) else "", got if can and b["sent"] else "", came if can and b["sent"] and st in OPEN else "", turned if can and b["sent"] and st in OPEN and not b["denied"] else "", undo if can and (live or redo) else "") if x])

    def work(claim, step, check, said, **more):
        """One step on a claim, once. It locks the claim, works it out again and then looks, so two people can't both do it and nothing old goes through."""
        with k.seen() as c:
            lock(c, "claim " + claim); k.fresh(); b = one(c, claim)
            if not b: return k.refuse("A claim", None, 404)
            if no := check(b): return k.back(no)
            at = next_moment(k.now(c), b["work"])
            store.put(c, "claim-work", store.new_key("claimstep"), dict(claim_id=claim, step=step, by=g.me["person_id"], name=g.me["name"], at=at, note=None, answer=None, receipt=None, covers=None) | (more | {"covers": b["covers"]} if step == "yes" else more), b["patient"], b["branch"], why="A claim"); k.note(c, "changed", f"A claim: {step}", b["patient"], claim=claim)
        return k.back(said)
    OPEN = ("sent", "can't tell if it went", "accepted", "no decision yet", "paid short", "denied", "appealed", "taken back")          # an answer about money can still come
    @k.change("/revenue/claims/<claim>/paid", writes=["remittances", "claims"], only=SAYS_YES)
    def payment(claim):
        n, on, t = cents(request.form.get("amount")), a_day(request.form.get("day")), " ".join(request.form.get("note", "").split())[:500]
        with k.seen() as c:
            lock(c, "claim " + claim); k.fresh(); b = one(c, claim); now = k.now(c)
            if not b: return k.refuse("A claim", None, 404)
            if not b["sent"] or b["stage"] not in OPEN: return k.back("Nothing is waiting on a payment." if not b["paid"] else "The payment is already written down.")
            if not n or n <= 0: return k.back("Say how much, in dollars, like 1830.00.", box="amount")
            if not on or not b["sent"] <= on.isoformat() <= now.date().isoformat(): return k.back(f"The day has to fall between {short_day(b['sent'])}, when it was sent, and today.", box="day")
            had = [r["body"] for r in store.find(c, "remittances", b["patient"]) if r["body"]["claim_id"] == claim]
            if any(r["paid"] == on.isoformat() and r["paid_cents"] == n for r in had): return k.back("That payment is already written down.")
            total = sum(r["paid_cents"] for r in had) + n
            if total < b["expected_cents"] and not t: return k.back(f"That leaves {dollars(b['expected_cents'] - total)} unpaid. Write down what the payer's page says about it.", box="note")
            store.put(c, "remittances", store.new_key("remittances", b["patient"]), dict(claim_id=claim, patient_id=b["patient"], payer_id=b["payer_id"], branch=b["branch"], paid=on.isoformat(), expected_cents=b["expected_cents"], paid_cents=n, note=t, typed_by=g.me["person_id"], made_up=True), b["patient"], b["branch"], why="A payment, typed in")
            store.put(c, "claims", claim, dict(paid_cents=total), b["patient"], b["branch"], why="A payment, typed in"); k.note(c, "changed", "A claim: paid", b["patient"], claim=claim, cents=n)
        return k.back(f"{dollars(n)} is written down for this claim." + ("" if total == b["expected_cents"] else f" That's {dollars(b['expected_cents'] - total)} short, and it goes on the list of money to look into." if total < b["expected_cents"] else f" That's {dollars(total - b['expected_cents'])} more than expected, so somebody has to look at it."))
    @k.change("/revenue/claims/<claim>/denied", writes="denials", only=SAYS_YES)
    def turned_down(claim):
        on, due, r_, t = a_day(request.form.get("day")), a_day(request.form.get("due")), request.form.get("reason", ""), " ".join(request.form.get("words", "").split())[:500]
        with k.seen() as c:
            lock(c, "claim " + claim); k.fresh(); b = one(c, claim); now = k.now(c)
            if not b: return k.refuse("A claim", None, 404)
            if b["denied"]: return k.back("A denial for this claim is already on file.", to=k.url("RV06", appeal=b["denied"][-1]))
            if not b["sent"] or b["stage"] not in OPEN: return k.back("Nothing is waiting on an answer.")
            reason = r_ if r_ in NO_REASONS else t if r_ == "other" else ""
            if not reason: return k.back("Pick the payer's reason, or write it in their words.", box="reason")
            if not on or not b["sent"] <= on.isoformat() <= now.date().isoformat(): return k.back(f"The date has to fall between {short_day(b['sent'])}, when it was sent, and today.", box="day")
            if request.form.get("due") and (not due or due < on): return k.back("The last day to appeal can't come before the letter.", box="due")
            key = store.new_key("denial", b["patient"]); store.put(c, "denials", key, dict(claim_id=claim, patient_id=b["patient"], payer_id=b["payer_id"], denied=on.isoformat(), reason=reason, words=t or None, outcome="Open", appealed=None, appeal_due=due and due.isoformat(), typed_by=g.me["person_id"], made_up=True), b["patient"], b["branch"], why="A denial, typed in"); k.note(c, "changed", "A claim: denied", b["patient"], claim=claim)
        return k.back("Written down. FAITH held their reason against the chart, and this is what it found.", to=k.url("RV06", appeal=key))

    seen_ = lambda b: request.form.get("seen") != print_of(b["covers"]) and "Something on this claim changed since you opened the page. Look at it again first."
    def ok_to_say(b): return b["sent"] and b["stage"] != "rejected" and "It already went." or b["one"] and f"It waits on {b['one']['what']}, so it can't be authorized yet." or b["stage"] == "authorized" and f"{b['yes']['name']} already said yes." or seen_(b)
    @k.change("/revenue/claims/<claim>/yes", writes="claim-work", only=SAYS_YES)
    def authorize_a_claim(claim):
        if request.form.get("looked") != "yes": return k.back("Check the box that says you looked at it.", again=True)
        return work(claim, "yes", ok_to_say, "Authorized. It can go.")
    @k.change("/revenue/claims/<claim>/taken-back", writes="claim-work", only=SAYS_YES)
    def take_back_a_yes(claim):
        t = " ".join(request.form.get("note", "").split())[:500]
        return work(claim, "taken back", lambda b: not t and "Say why." or (not b["yes"] or b["sent"] and b["stage"] != "rejected") and "There's no yes to take back.", "The yes is taken back. Nothing goes until somebody looks at it again.", note=t)
    @k.change("/revenue/claims/<claim>/send", writes="claim-work", only=SAYS_YES)
    def send_a_claim(claim):
        def check(b):
            if b["stage"] == "rejected":
                no = max((x["at"] for x in b["work"] if x["step"] in ("reply", "file") and x["answer"] == "rejected"), default="")
                return b["one"] and f"It waits on {b['one']['what']}." or (not b["yes"] or b["yes"]["at"] <= no or b["changed"]) and "It was rejected, so somebody has to look at it and say yes again before it goes." or seen_(b)
            return b["sent"] and f"It already went {short_day(b['sent'])}. Sending it twice would bill for it twice." or b["stage"] == "changed since the yes" and f"It changed after {b['yes']['name']} said yes. Somebody has to look again." or b["stage"] != "authorized" and "Nobody has said yes to this claim." or seen_(b)
        return work(claim, "sent", check, "Sent, with a made-up receipt. It's a stand-in, so nothing left FAITH.", receipt="Stand-in " + store.new_key("r").split("-")[-1][-6:].upper())
    @k.change("/revenue/claims/<claim>/reply", writes="claim-work", only=SAYS_YES)
    def what_came_back(claim):
        what, t = request.form.get("what", ""), " ".join(request.form.get("note", "").split())[:500]; m = re.fullmatch(r"(file|claim) (accepted|rejected)", what)
        return work(claim, "file" if m and m[1] == "file" else "reply", lambda b: not m and "Pick what came back." or m[2] == "rejected" and not t and "Write down what it said, so somebody can fix it." or (not b["sent"] or b["stage"] not in ("sent", "can't tell if it went", "accepted", "no decision yet")) and "Nothing is waiting on an answer." or m[1] == "file" and any(x["step"] == "file" and x["at"] >= b["sent"] for x in b["work"]) and "That's already written down.", "Written down." if m and m[2] == "accepted" else "Written down. It goes back to whoever fixes it, and it needs a new yes before it goes again.", answer=m and m[2], note=t or None)

    # ---- The codes (HH-683)

    def anyone(c, ctx):
        r = c.execute("select patient_id from worked_out where source = 'code-line' and (%(p)s::text is null or patient_id = %(p)s) order by jsonb_array_length(body->'hits'), record_key limit 1", {"p": ctx.get("patientId")}).fetchone(); return dict(patientId=r["patient_id"]) if r else None
    @new("COD", "/patients/<patientId>/codes", "Diagnoses", ["code-line"], "Coder", "Each diagnosis on the plan, beside the provider's own words for it.", "FAITH shows the words or it shows none. It never offers another code.", find=anyone)
    def code_page(patientId):
        k.fresh()
        with k.seen() as c:
            l = [r["body"] for r in store.worked(c, "code-line", patientId)]; name = heads(c, [patientId]).get(patientId)
            if not name: return k.refuse("Diagnoses", patientId, 404)
            pages = {r["record_key"]: r["body"] for r in c.execute("select record_key, body from record where source = 'documents' and patient_id = %s", (patientId,))} if k.may("documents") else {}; k.note(c, "read", "Diagnoses", patientId, none=sum(not b["hits"] for b in l)); N = k.names(c)
        l.sort(key=lambda b: (bool(b["hits"]), not b["main"], b["code"])); sel = next((b for b in l if b["code"] == request.args.get("code")), l[0] if l else None); can = k.may_write("code-work"); page = lambda key: opens(k, patientId, ["documents", key]); word = {"in the provider's words": ("In the record", "mint"), "none": ("None", "red"), "asked the office": ("Asked the office", "cyan"), "comes off": ("Comes off", "mute"), "a coder found the words": ("A coder found it", "mint")}
        rows = [d.R(d.sub(f"{b['code']}, {b['words']}", "The main reason for care" if b["main"] else "Also on the plan"), f"“{b['provider_words']}”" if b["hits"] else next((f"“{x['words']}”" for x in reversed(b["work"]) if x["step"] == "found" and b["state"] == "a coder found the words"), None) or d.u("none", "red"), f"{b['hits'][0]['kind']}, {short_day(b['hits'][0]['dated'])}" if b["hits"] else f"{many(len(b['looked']), 'page')} read", d.tag(*word[b["state"]]), href=f"/patients/{patientId}/codes?code={b['code']}", on=b is sel) for b in l]
        left = d.flush(name, d.table(["On the plan", "The provider's words", "Where", ""], rows, stacks=True, empty="There's no plan of care on file."), many(sum(not b["hits"] and b["state"] in ("none", "asked the office") for b in l), "code") + " with none" if l else "")
        if not sel: return k.desk("COD", left, ctx=dict(patientId=patientId))
        found = [d.row(d.link(f"{x['kind']}, {short_day(x['dated'])}", page(x["doc_id"])), N.get(x["author"], x["author"] or "Not signed")) for x in sel["hits"]] or [d.row(d.link(f"{x['kind']}, {short_day(x['dated'])}", page(x["doc_id"])), "Doesn't say it") for x in sel["looked"]]; open_ = not sel["hits"] and sel["state"] not in ("comes off",)
        has = d.dialog("found", "The words are on a page", d.form(f"/patients/{patientId}/codes/found", d.say("doc", "Which page", options=[(x["doc_id"], f"{x['kind']}, {short_day(x['dated'])}") for x in sel["looked"]], need=True), d.say("words", "The provider's words, copied exactly", rows=2, need=True, hint="FAITH checks that the page really says it"), save="That's where it is", code=sel["code"])) if sel["looked"] else ""
        ask = d.dialog("ask", "Ask the office", d.form(f"/patients/{patientId}/codes/ask", d.txt(f"This is what goes: “Our plan of care for {name} lists {words.low(sel['words'])}. We couldn't find it on the pages you sent. Is it in your record? If it is, please send the page. If it isn't, please tell us.”"), d.note("This is a stand-in", "Nothing leaves FAITH.", "violet"), save="Send it", code=sel["code"])); off = d.dialog("off", "Take it off the claim", d.form(f"/patients/{patientId}/codes/off", d.say("words", "Why", rows=2, need=True), d.txt("It comes off every claim that hasn't gone. A yes that covered it has to be given again."), save="Take it off", code=sel["code"]))
        side = d.stack(d.panel(f"{sel['code']}", d.stack(d.sub(sel["words"], f"On the plan since {short_day(sel['first_day'])}"), d.note("The provider's words", f"“{sel['provider_words']}”" if sel["hits"] else "none", "mint" if sel["hits"] else "red"), d.flex(d.btn("I found the words", tone="primary", open="found") if has else "", d.btn("Ask the office", open="ask", off="The office was already asked" if sel["state"] == "asked the office" else None), d.btn("Take it off", open="off")) if can and open_ else d.txt("A coder decides.") if open_ else "")), d.panel("Pages a provider wrote", d.stack(*found) if found else d.txt("There aren't any."), many(len(sel["looked"]), "page")), d.panel("What was decided", d.stack(*[d.txt(f"{ {'found': 'Found the words', 'asked': 'Asked the office', 'off': 'Took it off'}[x['step']]}, {N.get(x['by'], 'somebody')} · {stamp(x['at'])}{'. ' + x['words'] if x['words'] else ''}") for x in reversed(sel["work"])])) if sel["work"] else "")
        return k.desk("COD", d.cols(1.55, 1, left, side), ctx=dict(patientId=patientId), actions=[d.btn("Open the chart", f"/patients/{patientId}"), d.btn("Claims", u) if (u := k.url("CLM")) else ""], dialogs=[x for x in (has, ask, off) if x] if can and open_ else [])

    def decide(pid, step, check, said, send=False, **more):
        code = request.form.get("code", "")
        with k.seen() as c:
            lock(c, f"code {pid} {code}"); k.fresh(); b = next((r["body"] for r in store.worked(c, "code-line", pid) if r["body"]["code"] == code), None)
            if not b: return k.refuse("A diagnosis", pid, 404)
            if no := b["hits"] and "A provider's page already says it." or b["state"] == "comes off" and "It already came off." or check(c, b): return k.back(no, again=step == "found")
            now = next_moment(k.now(c), b["work"]); who_ = dict(code=code, step=step, by=g.me["person_id"], name=g.me["name"], at=now, note=None, words=None, doc=None) | more
            if send:
                ref = c.execute("select body from record where source = 'referrals' and patient_id = %s limit 1", (pid,)).fetchone(); office = (ref["body"] if ref else {}).get("office_id"); key = f"{pid}:code:{code}"; lock(c, f"office {pid}")
                if wait := next(iter(question.open_ones(store.find(c, "outside-request", pid), dict(office=office, office_name=None))), None): return k.back(f"That office already has a question about this patient, sent {short_day(wait['body']['sent_at'])}. Ask again when it answers.")
                try: due = read(c).due("case-answer", k.now(c)).date().isoformat()
                except NoRule: due = None
                body = dict(what=f"The page that says {words.low(b['words'])}", asked_of=dict(office=office, office_name=k.names(c).get(office, "The office that sent the referral"), person=None, person_name=None), ways_tried=[dict(way="Fax", to=office, at=now, proof="A stand-in. Nothing left FAITH")], who_got_it="Not known yet", still_owed="The page, or a no", our_owner=dict(id=g.me["person_id"], name=g.me["name"], seat=g.me["role"]), clock=dict(rule="case-answer", due=due), next_try=dict(at=due, way="Phone"), waiting_costs=dict(patient="Nothing changes in their care", rules="A code needs a provider's words", money="The claim waits"), which_system_owns_it="FAITH", patient=pid, about=dict(kind="code", code=code), words=f"Our plan of care lists {words.low(b['words'])}. We couldn't find it on the pages you sent. Is it in your record? If it is, please send the page. If it isn't, please tell us.", sent_at=now)
                if not c.execute("select fresh from outside_once('fax', %s, %s)", (key, Jsonb(body))).fetchone()["fresh"]: return k.back("The office was already asked.")
                store.put(c, "outside-request", key, body, pid, why="Asked for the page behind a diagnosis")
            elif (old := store.get(c, "outside-request", f"{pid}:code:{code}")) and not old.get("answered_at"): store.put(c, "outside-request", f"{pid}:code:{code}", dict(answered_at=now, answer=words_ if (words_ := more.get("words") or more.get("note")) else step), pid, why="The question about this diagnosis is settled")
            store.put(c, "code-work", store.new_key("codestep"), who_, pid, why="A coder's decision"); k.note(c, "changed", f"A diagnosis: {step}", pid, code=code)
        return k.back(said)
    @k.change("/patients/<pid>/codes/found", writes="code-work")
    def found_the_words(pid):
        doc, t = request.form.get("doc", ""), " ".join(request.form.get("words", "").split())[:300]
        def check(c, b):
            page = store.get(c, "documents", doc) if doc in {x["doc_id"] for x in b["looked"]} else None
            return not page and "Pick a page a provider wrote." or not words_of(t) and "Copy the provider's words." or f" {words_of(t)} " not in f" {words_of(page['text'])} " and "That page doesn't say those words. Copy them exactly as they're written."
        return decide(pid, "found", check, "Written down, with the page it's on.", words=t, doc=doc)
    @k.change("/patients/<pid>/codes/ask", writes=["code-work", "outside-request"])
    def ask_about_a_code(pid): return decide(pid, "asked", lambda c, b: b["state"] == "asked the office" and "The office was already asked.", "Asked. It's a stand-in, so nothing left FAITH.", send=True)
    @k.change("/patients/<pid>/codes/off", writes="code-work")
    def take_a_code_off(pid):
        t = " ".join(request.form.get("words", "").split())[:300]; return decide(pid, "off", lambda c, b: not t and "Say why.", "It comes off every claim that hasn't gone.", words=t)
