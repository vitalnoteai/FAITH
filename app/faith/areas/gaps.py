"""Money that doesn't match its record (RV01), each claim priced again from its visits (RV04), how far one missing piece reaches (RV10),
and a patient's bill that somebody questions (RV11).

The care that was given is held still. FAITH looks for the paper behind it, says what a missing piece is worth when the plan's own rates
can say, and never adds a visit or offers a code. What could come in and what could go back are two numbers, and nobody adds them up.
No amount goes to anyone who treats the patient."""
import re
from collections import Counter
from datetime import date, datetime
from urllib.parse import urlencode
from flask import g, redirect, request
from .. import store, words
from ..engine.claims import MISSING, NOT_NEEDED, UNSURE
from ..engine.lines import many
from ..rules.library import NoRule, read
from ..ui import desk as d
from ..ui.html import el, hidden, j
from ..words import dollars, short_day
from .claims import RESULT, STAGE, dates, lock, person, print_of
from .denials import later
from .needs import door as opens, stamp

# Each check on a claim: its name, and what it's called when it's the thing that's wrong
CHECK = {"notes": ("Signed visit notes", "A note nobody signed"), "face": ("Face-to-face visit", "No good face-to-face visit"), "diagnosis": ("Diagnoses", "A diagnosis no provider wrote"), "group": ("Medicare's payment group", "A main diagnosis Medicare won't take"),
         "approval": ("The plan's approval", "Visits past the approval"), "evv": ("Visit records with the state", "The state's visit record is off"), "plan": ("Plan of care", "Plan of care not signed"), "orders": ("Other orders", "An order not signed"), "assessment": ("Assessment sent to Medicare", "Assessment not accepted"),
         "notice": ("Notice of admission", "Notice of admission not accepted"), "coverage": ("Coverage", "Coverage in question"), "visits": ("Visits on the claim", "Visits that don't match the chart"), "filing": ("Time left to file", "Time to file ran out")}
FOUND = {name: says for name, says in CHECK.values()} | {"Visits above the approved number": "Visits past the approval", "No timely face-to-face visit in the record": "No good face-to-face visit"}
WHERE = {"Before the claim": ("Not sent", "cyan"), "Sent": ("Sent", "warn"), "Denied": ("Denied", "red"), "Paid": ("Paid", "mint")}
FLAG = {"notes": "Note not signed", "evv": "State record is off", "approval": "Past the approval"}
NEXT = {**{x: "Find it or pay it back" for x in ("paid", "paid short", "paid on appeal")}, "denied": "Answer the denial", "appealed": "Send it with the appeal", "taken back": "Read what the payer said"}
ASKS = [("pays", "Who pays first", "Which plan comes first for these dates, and how do you know?"), ("decided", "What the plan decided", "What did the plan say it paid, and what did it leave to the patient?"), ("second", "A second plan", "Is there one, and what did it say?"),
        ("limit", "What we may bill", "What does the contract or the program let the agency ask the patient for?"), ("help", "Help with the bill", "Were they told how to ask for help with it?")]
CALLED = ["Phone", "Letter", "In person", "The patient's page"]
SIZE = 8

def brief(n): return f"{n.split()[0][0]}. {n.split()[-1]}" if " " in (n or "") else n or "Nobody yet"
def plus(n): return f"+{dollars(n)}"
def minus(n): return f"−{dollars(n)}"
def banner(label, value, under="", tone="cyan"): return el("div", el("div", label, cls="muted small strong"), el("div", value, cls=f"bigline {tone}"), el("div", under, cls="small muted"), cls="banner")
def two(a, b): return d.wrap("columns two", a, b, style="grid-template-columns:repeat(2,minmax(0,1fr))")
def track(parts, high=20):
    """One bar in pieces: [(share of 100, tone)]."""
    return el("div", *[el("i", cls=t, style=f"width:{n:.3f}%") for n, t in parts if n > 0], cls="trackline", style=f"height:{high}px")
def bars(rows, top): return j(el("div", el("span", label), track([(100 * n / top if top else 0, tone)], 10), el("b", dollars(n), cls=tone), cls="barrow") for label, n, tone in rows)
def cents(t):
    """What somebody typed as an amount, in whole cents, or None."""
    m = re.fullmatch(r"\$?(\d{1,3}(?:,?\d{3})*|\d+)(?:\.(\d\d))?", (t or "").strip()); return int(m[1].replace(",", "")) * 100 + int(m[2] or 0) if m and len(m[1]) < 10 else None
def said(name, most=600): return " ".join(request.form.get(name, "").split())[:most]
def a_day(t):
    try: return date.fromisoformat(t or "")
    except ValueError: return None
def pick(label, options, on): return el("select", *[el("option", t, value=u, selected=v == (on or "")) for v, t, u in options], cls="btn", aria_label=label, data_go=True)
def paged(l, size=SIZE):
    n = max(1, -(-len(l) // size)); p = min(max(1, int(request.args["p"]) if request.args.get("p", "").isdecimal() else 1), n); return l[(p - 1) * size:p * size], p, n
def turn(p, n, Q): return d.wrap("between pad", d.txt(f"Page {p} of {n}"), d.flex(d.btn("Previous page", Q(p=p - 1), off=None if p > 1 else "This is the first page"), d.btn("Next page", Q(p=p + 1), off=None if p < n else "This is the last page"))) if n > 1 else ""
def yours(k, c, now):
    """The look backs somebody handed to this person, for their Tasks page. Each one stays until it's handed on or nothing that went out matches."""
    if not k.may("claim-work") or not k.may("claim-check"): return ""
    last = {r["body"]["case"]: r["body"] for r in sorted(store.find(c, "claim-work", step="look-back", did="assigned"), key=lambda r: r["body"]["at"])}; out = []
    for x, b in last.items():
        n = c.execute("select count(*) n from worked_out where source = 'claim-check' and body->>'sent' is not null and body->'checks' @> jsonb_build_array(jsonb_build_object('id', %s::text, 'state', %s::text))", (x, MISSING)).fetchone()["n"]
        if n and b["person"] == g.me["person_id"]: out.append(d.wrap("pad", d.between(d.sub(CHECK[x][1], f"{many(n, 'claim')} that went out · from {b['name']} · next look {short_day(b['next_day'])}" + (", it's past" if b["next_day"] < now.date().isoformat() else "")), d.btn("Open it", f"/revenue/corrections/{x}", "primary"))))
    return d.flush("Claims to look back at", d.stack(*out), d.tag(f"{len(out)} yours", "warn")) if out else ""

def routes(app, k):
    def heads(c, pids): return {r["patient_id"]: r["n"] for r in c.execute("select patient_id, (body->>'first') || ' ' || (body->>'last') n from record where source = 'patients' and patient_id = any(%s)", (list(pids),))}
    def checked(c, key): return next((r["body"] for r in store.worked(c, "claim-check", key=key)), None)
    def claim_page(cid): return k.url("RV05", claim=cid)
    def door(pid, x, cid):
        """Where a check gets settled: (the button's words, the page). Nothing opens on a record this person can't read."""
        if x["id"] in ("diagnosis", "group"): return "Open the diagnoses", k.url("COD", patientId=pid)
        if x["id"] == "approval": return "Open the approval", x["record"] and k.url("RV03", request=x["record"][1]) or k.url("APR")
        if x["id"] == "coverage": return "Open the coverage checks", k.url("COV")
        if x["id"] in ("visits", "filing") or not x["record"] or not k.may(x["record"][0]) or not k.may("patients"): return "Open the claim", claim_page(cid)
        return {"orders": "Open the order", "documents": "Open the note", "visits": "Open the visit", "assessments": "Open the assessment"}.get(x["record"][0], "Open the record"), opens(k, pid, x["record"])
    def finding(b):
        l = [FOUND.get(x, x) for x in b["found"]] or ["FAITH can't tell yet"]; return l[0] + (f" and {len(l) - 1} more" if len(l) > 1 else "")
    def worth(b): return d.u(plus(b["up_cents"]), "mint strong") if b["up_cents"] is not None else d.u(minus(b["down_cents"]), "warn strong") if b["down_cents"] is not None else "No price"
    def total(l, way): return sum(b[way] or 0 for b in l)

    # ---- RV01, money that doesn't match its record

    @k.screen("RV01", needs=["gap-line"])
    def gap_list():
        k.fresh(); a = request.args; keep = {n: a[n] for n in ("branch", "plan", "stage", "group") if a.get(n)}; Q = lambda **n: "/revenue/gaps" + (f"?{q}" if (q := urlencode({x: v for x, v in {**keep, **n}.items() if v})) else "")
        with k.seen() as c:
            now = k.now(c); every = [r["body"] for r in store.worked(c, "gap-line")]; no = {b["claim_id"]: b for b in (r["body"] for r in store.worked(c, "denial-line"))}
            fits = lambda b, but=None: all(but == n or not keep.get(n) or b[f] == keep[n] for n, f in (("branch", "branch"), ("plan", "payer_id"), ("stage", "stage"))); l = [b for b in every if fits(b)]
            left = lambda b: (no.get(b["claim_id"]) or {}).get("days_left") if b["stage"] == "Denied" else None          # a denial with days left comes first, then what a signature or a call can still bring, then what may go back, then what has no price
            l.sort(key=lambda b: (0 if left(b) is not None and b["up_cents"] else 1 if b["up_cents"] else 2 if b["down_cents"] else 3, left(b) or 0, -(b["up_cents"] or b["down_cents"] or 0), b["claim_id"]))
            want = a.get("for"); sel = next((b for b in l if b["claim_id"] == want), None); at = l.index(sel) if sel and not a.get("p") else 0; rows, p, n = paged(l) if a.get("p") or not at else (l[at // SIZE * SIZE:][:SIZE], at // SIZE + 1, -(-len(l) // SIZE)); sel = sel or (rows[0] if rows else None)
            ck = checked(c, sel["claim_id"]) if sel else None; name = sel and heads(c, [sel["patient"]]).get(sel["patient"], sel["patient"]); k.note(c, "read", "Money that doesn't match its record", sel and sel["patient"], lines=len(l))
        plans = sorted({(b["payer_id"], b["payer"]) for b in every}); blind = [b for b in l if not b["priced"]]; paid = [b for b in l if b["down_cents"] and b["paid_cents"]]
        head = [pick("Branch", [("", "All branches", Q(branch=None))] + [(x, f"{x} branch", Q(branch=x)) for x in sorted({b["branch"] for b in every})], keep.get("branch")), pick("Plan", [("", "All plans", Q(plan=None))] + [(x, t, Q(plan=x)) for x, t in plans], keep.get("plan")),
            d.btn("Compare evidence", tone="primary", open="compare") if sel else d.btn("Compare evidence", tone="primary", off="Nothing in this list")]
        top = d.stats(("Claims to look at", str(len(l)), "One line for each claim", "cyan"), ("Could still come in", plus(total(l, "up_cents")), many(sum(b["up_cents"] is not None for b in l), "claim") + ", before any plan decides", "mint"),
            ("Could go back", minus(total(l, "down_cents")), f"{dollars(total(paid, 'down_cents'))} of it is already paid", "warn"), ("No price", str(len(blind)), "Outside both totals", "violet"))
        tools = d.flex(pick("Stage", [("", "Every stage", Q(stage=None))] + [(x, WHERE[x][0], Q(stage=x)) for x in WHERE], keep.get("stage")), d.btn("Show each claim", Q(group=None)) if keep.get("group") else d.btn("Group by plan", Q(group="plan")))
        if keep.get("group"):
            mine = lambda x: [b for b in l if b["payer_id"] == x]; body = [d.R(t, str(len(m)), d.u(plus(total(m, "up_cents")), "mint"), d.u(minus(total(m, "down_cents")), "warn"), str(sum(not b["priced"] for b in m)), href=Q(plan=x, group=None)) for x, t in plans if (m := mine(x))]
            table = d.table(["Plan", "Claims", "Could come in", "Could go back", "No price"], body, empty="Every claim matches its record.", id="gapplans", stacks=True)
        else: table = j(d.table(["Claim", "Finding", "Stage", "Difference", "Who has it"], [d.R(b["claim_id"], finding(b), d.tag(*WHERE[b["stage"]]), worth(b), brief(b["who"]["name"]), href=Q(**{"for": b["claim_id"]}, p=p if a.get("p") else None), on=b is sel) for b in rows], empty="Every claim matches its record.", id="gaps"), turn(p, n, Q))
        list_ = j(d.flush("Money that doesn't match its record", table, tools), d.note(f"Worked out at {now:%-I:%M %p}", f"{many(len(blind), 'claim')} with no price {'stays' if len(blind) == 1 else 'stay'} in the list and out of both totals. What could come in is before any plan decides, and it isn't added to what could go back."))
        side, sheets = one_gap(sel, ck, name, no.get(sel["claim_id"])) if sel else (d.panel("Nothing to look at", d.txt("No claim here has money that doesn't match its record.")), [])
        return k.desk("RV01", j(top, d.cols(1.8, 1, list_, side)), actions=head, dialogs=sheets, ctx=dict(patientId=sel["patient"]) if sel else None)

    def one_gap(b, ck, name, no):
        """The one that's picked: what the record backs now, what it backs with the piece found, and who to go to."""
        pid, cid = b["patient"], b["claim_id"]; bad = [x for x in ck["checks"] if x["state"] == MISSING]; over = b["down_cents"] and (b["paid_cents"] or 0) > b["expected_cents"]; short = not bad and b["stage"] == "Paid" and b["up_cents"]
        lead = banner("Could still come in", plus(b["up_cents"]), b["why"], "mint") if b["up_cents"] is not None else banner("Could go back" if b["paid_cents"] else "Could come off before it's paid", minus(b["down_cents"]), b["why"], "warn") if b["down_cents"] is not None else banner("No price", "Not known", b["why"], "violet")
        full = b["expected_cents"] if b["up_cents"] is not None or not b["paid_cents"] else b["paid_cents"]; now_ = full - (b["up_cents"] if b["up_cents"] is not None else b["down_cents"] or 0); names = ("The claim now", "Already paid") if over else ("Paid so far", "The plan's own rates") if short else ("Paid so far", "What the record backs") if b["stage"] == "Denied" else ("The record now", "With the piece found")
        proof = [d.row(d.sub(d.link(y["what"], u, cls="") if y["record"] and k.may(y["record"][0]) and k.may("patients") and (u := opens(k, pid, y["record"])) else y["what"], f"Dated {short_day(y['at'])}" if y["at"] else ""), d.tag("On file", "mint")) for y in (no["proof"] if no and no["right"] == "no" else [])[:2]]
        lack = lambda x: d.row(d.sub(d.link(up(x["what"]), u, cls="") if (u := door(pid, x, cid)[1]) else up(x["what"]), " · ".join(t for t in (f"Comes from {x['who']['holder']}" if x["who"].get("holder") else x["who"]["name"], f"since {short_day(x['since'])}" if x["since"] else "") if t)), d.tag("Missing", "warn"))
        gone = [d.row(d.sub(up(no["piece"]), f"{no['holder']} has it" if no["holder"] else ""), d.tag("Missing", "warn"))] if no and no["right"] != "no" and no["piece"] and no["state"] not in ("won", "over", "let stand") else []; rest = [x for x in bad if not (gone and x["id"] in ("face", "approval"))]
        who_ = b["who"]; go = ("Open the denial", k.url("RV06", appeal=b["denial"])) if b["stage"] == "Denied" else ("Open the payment", k.url("RV07", obligation=cid)) if short or over else door(pid, (bad or [ck["one"]])[0], cid) if bad or ck["one"] else ("Open the claim", claim_page(cid)); mine = claim_page(cid)
        side = d.panel(f"{cid}  /  {b['payer']}", d.stack(lead, bars([(names[0], now_, "cyan"), (names[1], full, "mint")], max(full, 1)) if b["priced"] else "", *proof, *gone, *[lack(x) for x in rest], d.row(d.sub(name, f"{dates(b)}, {many(len(ck['visit_ids'] or []), 'visit')} made"), d.link("Chart", f"/patients/{pid}") if k.may("patients") else ""),
            d.note("The care doesn't change", "FAITH looks for the paper behind care that was already given. It never adds a visit, and nobody treating the patient sees an amount."), d.field("Who has it", person(who_)), d.flex(d.btn(*go, tone="primary") if go[1] else d.btn("Who has it", off="Your job can't open that page"), d.btn("Open the claim", mine) if mine and go[1] != mine else "")), d.tag(*WHERE[b["stage"]]), data_come_here=True if request.args.get("for") else None)
        table = d.table(["Check", "The record now", "What settles it"], [[x["name"], d.sub(d.tag(*RESULT[x["state"]]), x["says"]), d.sub(up(x["what"] or "Somebody looks"), x["who"]["name"]) if x["state"] in (MISSING, UNSURE) else d.txt("Nothing needed")] for x in sorted(ck["checks"], key=lambda x: x["state"] not in (MISSING, UNSURE)) if x["state"] != NOT_NEEDED], stacks=True)
        return side, [d.dialog("compare", f"{name}, {dates(b)}", d.stack(d.grid(2, banner(names[0], dollars(now_) if b["priced"] else "Not known", "What the plan has paid" if names[0] == "Paid so far" else "What the claim comes to" if over else "What the record backs today", "cyan"), banner(names[1], dollars(full) if b["priced"] else "Not known", "The same visits, with nothing added", "mint")), table, d.txt(f"{len(b['found'])} findings on this claim, and one price for all of them. Two missing pieces don't count the same money twice.") if len(b["found"]) > 1 else ""))]
    def up(t): return t[:1].upper() + t[1:]

    # ---- RV04, each claim priced again

    def a_plan(c, ctx):
        r = c.execute("select body->>'payer_id' p from worked_out where source = 'claim-check' order by (body->>'stage' = 'paid short') desc, body->>'kind' = 'Medicare', record_key limit 1").fetchone(); return dict(group=r["p"]) if r else None
    def rates_of(c, group): return {r["body"]["discipline"]: int(r["body"]["rate_cents"]) for r in store.find(c, "payer-visit-rates", payer_id=group)}
    def price(rates, visits): return sum(rates[x] * n for x, n in visits.items()) if visits is not None and all(x in rates for x in visits) else None

    @k.screen("RV04", needs=["claim-check", "payer-visit-rates"], path="/revenue/pricing/<group>", find=a_plan)
    def pricing(group):
        k.fresh(); a = request.args; base = f"/revenue/pricing/{group}"
        with k.seen() as c:
            payer = store.get(c, "payers", group)
            if not payer: return k.refuse("A plan's prices", None, 404)
            now = k.now(c); l = [r["body"] for r in store.worked(c, "claim-check") if r["body"]["payer_id"] == group]; rates = rates_of(c, group); plans = [(r["key"], r["body"]["name"].replace(" (made up)", "")) for r in store.find(c, "payers")]; log = [r["body"] | {"patient": r["patient"]} for r in store.find(c, "claim-work", step="corrected") if r["body"].get("payer_id") == group]
            try: rule = read(c).limit("payment-rates", now.date().isoformat())
            except NoRule: rule = None
            l.sort(key=lambda b: (b["stage"] != "paid short", -date.fromisoformat(b["last_day"]).toordinal(), b["claim_id"])); rows, p, n = paged(l, 6); sel = next((b for b in l if b["claim_id"] == a.get("claim")), rows[0] if rows else None); name = sel and heads(c, [sel["patient"]]).get(sel["patient"], sel["patient"]); k.note(c, "read", "A plan's prices", sel and sel["patient"], plan=group, claims=len(l))
            told = store.find(c, "remittances", sel["patient"], claim_id=sel["claim_id"]) if sel else []
        title = payer["name"].replace(" (made up)", ""); med = payer["kind"] == "Medicare"; Q = lambda **n: base + (f"?{q}" if (q := urlencode({x: v for x, v in n.items() if v})) else ""); short = [b for b in l if b["stage"] == "paid short"]; owed = total(short, "open_cents"); paid = total(l, "paid_cents"); again = {b["claim_id"]: price(rates, b["visits"]) for b in l}
        redo = bool(a.get("reprice")) and sel; here = True if a.get("claim") and not redo else None; off = [v for v in a.getlist("off") if sel and v in (sel["visit_ids"] or [])]; whole = lambda b: "None yet" if b["paid_cents"] is None else d.u(minus(b["open_cents"]), "warn") if b["open_cents"] > 0 else d.u(f"{dollars(-b['open_cents'])} over", "red") if b["open_cents"] < 0 else "None"
        limit = d.note("No shared limit on file", "Some contracts cap what a plan pays in a year. None of these plans has one on file, so each claim stands by itself. If there is one, it's in the contract, and the contract isn't here.")
        if med:
            low, high, group_ = total(l, "price_low_cents"), total(l, "price_high_cents"), [b for b in l if b["price_low_cents"]]; mine = sum(b["expected_cents"] for b in group_); r_ = rule and rule.data["period_rate_cents"]
            box = d.panel("Medicare's own price", d.stack(two(banner("On these claims, made up", dollars(mine), f"{many(len(group_), 'claim')} with a payment group", "violet"), banner("Medicare's public table", f"{dollars(low)} to {dollars(high)}", "Before the local wage adjustment")), d.note("The amounts on the claims are invented", f"They aren't Medicare's prices, so they don't match its table and nobody should compare them to a real payment. {many(len(l) - len(group_), 'claim')} can't be priced until a coder settles the main diagnosis, and no amount shows beside {'it' if len(l) - len(group_) == 1 else 'them'} until then.", "violet")), d.tag(f"{now.year} table", "cyan"))
            body = [d.R(b["claim_id"], (b["group"] or {}).get("hipps") or "Needs a coder", f"{dollars(b['price_low_cents'])} to {dollars(b['price_high_cents'])}" if b["price_low_cents"] else "No price", *([dollars(b["expected_cents"]), dollars(b["paid_cents"]) if b["paid_cents"] is not None else "Nothing yet"] if b["price_low_cents"] else ["Not shown", "Not shown"]), href=Q(claim=b["claim_id"], p=p if p > 1 else None), on=b is sel) for b in rows]; header = ["Claim", "Payment group", "Medicare's table", "Made up", "Paid"]
            inputs = d.panel("Pricing inputs", d.stack(d.field("Where the price comes from", f"Medicare's public table  /  {now.year}"), d.field("For 30 days, before the group", dollars(r_) if r_ else "Not loaded for this year"), d.row("Local wage adjustment", d.tag("Not applied", "warn")), d.row("Shared yearly limit", d.tag("None on file"))))
            case = d.flush(f"{sel['claim_id']}  /  its group", d.table(["What sets it", "Says"], [[x, y] for x, y in (("Illness", sel["group"]["where"]["illness"]), ("Where they came from", up(sel["group"]["where"]["source"])), ("Function", sel["group"]["where"]["function"] or "Not in the record")) if y] if sel["group"] and sel["group"]["hipps"] else [["Main diagnosis", (sel["group"] or {}).get("why") or "No plan of care"]]), data_come_here=here) if sel else ""
            tell = d.note("Why it's a range", "The function answers Medicare uses aren't in the record, so it's a question mark in the group, and the price runs from the lowest it could be to the highest." if sel["group"] and sel["group"]["hipps"] else "A coder decides what the main diagnosis is. FAITH never offers one.", "cyan") if sel else ""
        else:
            all_ = sum(x or 0 for x in again.values()); share = lambda x: 100 * x / all_ if all_ else 0; wait = sum(again[b["claim_id"]] or 0 for b in l if b["paid_cents"] is None)
            box = d.panel(f"{title}, every claim priced again", d.stack(two(banner("From the visits", dollars(all_), f"{many(len(l), 'claim')} at the plan's own rates"), banner("Paid short", dollars(owed), many(len(short), "claim") + (" paid less than its rates" if len(short) == 1 else " paid less than their rates") if short else "No payment came in under its rates", "warn" if short else "mint")), track([(share(paid), "mint"), (share(owed), "warn"), (share(wait), "cyan")]), d.wrap("flex dots", d.dot(f"Paid {dollars(paid)}", "mint"), d.dot(f"Short {dollars(owed)}", "warn"), d.dot(f"Not paid yet {dollars(wait)}", "cyan")), limit), d.tag("Made-up rates", "violet"))
            body = [d.R(b["claim_id"], dollars(again[b["claim_id"]]), dollars(b["expected_cents"]), dollars(b["paid_cents"]) if b["paid_cents"] is not None else "Nothing yet", whole(b), href=Q(claim=b["claim_id"], p=p if p > 1 else None), on=b is sel) for b in rows] + ([["All of them", dollars(all_), dollars(total(l, "expected_cents")), dollars(paid), d.u(minus(owed), "warn") if owed else "None"]] if l else []); header = ["Claim", "From its visits", "Expected", "Paid", "Short"]
            inputs = d.panel("Pricing inputs", d.stack(d.field("Plan and rates", f"{title}  /  {many(len(rates), 'rate')}, made up"), d.field("Where they come from", "The agency's list  /  no contract on file" if rates else "No rates are on file"), d.row("Shared yearly limit", d.tag("None on file"))))
            v = sel["visits"] if sel else {}; case = d.flush(f"{sel['claim_id']}  /  its visits", d.table(["Kind of visit", "Rate", "Visits", "Comes to"], [[words.DISCIPLINE.get(x, x), dollars(m), str(v.get(x, 0)) if v.get(x) else d.u("0"), dollars(m * v[x]) if v.get(x) else d.u("$0.00")] for x, m in sorted(rates.items(), key=lambda t: (list(words.DISCIPLINE).index(t[0]) if t[0] in words.DISCIPLINE else 9))] + [["Combined", "", str(sum(v.values())), dollars(again[sel["claim_id"]])]], stacks=True), data_come_here=here) if sel else ""; word = next((r["body"]["note"] for r in reversed(told) if r["body"].get("note")), None); u = k.url("RV07", obligation=sel["claim_id"]) if sel else None
            tell = "" if not sel else d.note(f"Paid {dollars(sel['open_cents'])} less than its visits come to", d.stack(el("span", (f"The payment notice says “{word}”. " if word else "") + "Somebody reads the contract and asks the plan."), d.flex(d.btn("Open the payment", u)) if u else ""), "warn") if sel["stage"] == "paid short" else d.note("Paid more than it comes to now", f"The plan paid {dollars(sel['paid_cents'])}, and the claim comes to {dollars(sel['expected_cents'])}. {dollars(-sel['open_cents'])} may have to go back.", "red") if sel["open_cents"] < 0 else d.note("Paid what its visits come to" if sel["paid_cents"] is not None else "Nothing is paid yet", f"{dollars(again[sel['claim_id']])} from its visits, and {dollars(sel['expected_cents'])} expected.", "mint" if sel["paid_cents"] is not None else "cyan")
        sheets = [d.dialog("log", "Revision log", d.table(["Claim", "What changed", "Before", "After", "Who"], [[x["claim_id"], d.sub(f"{many(len(x['off']), 'visit')} came off", x["note"]), dollars(x["was"]["expected_cents"]), dollars(x["now"]["expected_cents"]), d.sub(x["name"], stamp(x["at"]))] for x in sorted(log, key=lambda x: x["at"], reverse=True)], empty="Nobody has corrected one of this plan's claims.", stacks=True))]
        if redo: box, more = reprice(sel, name, rates, med, off, base); sheets += more
        acts = [pick("Plan", [(x, t, f"/revenue/pricing/{x}") for x, t in sorted(plans)], group), d.btn("Revision log", open="log"), "" if redo else d.btn("Reprice", Q(claim=sel["claim_id"], reprice=1, p=p if p > 1 else None), "primary") if sel else d.btn("Reprice", tone="primary", off="This plan has no claims yet")]
        return k.desk("RV04", d.cols(1.4, 1, j(box, d.flush(f"{title}'s claims" if not med else "Medicare claims", j(d.table(header, body, empty="This plan has no claims yet.", id="prices", stacks=True), turn(p, n, lambda **m: Q(claim=a.get("claim"), **m))), d.tag(f"{len(short)} paid short", "warn") if short else many(len(l), "claim"))), j(inputs, case, tell)), actions=acts, dialogs=sheets, ctx=dict(patientId=sel["patient"]) if sel else None)

    def reprice(b, name, rates, med, off, base):
        """Take visits off to see what changes. Nothing is saved here. Sending the correction is a separate press, and then the claim needs a new yes."""
        why = {v: FLAG[x["id"]] for x in b["checks"] if x["id"] in FLAG and x["state"] == MISSING for v in x["more"]}; vs = b["covers"]["visits"]; keep = [v for v in vs if v[0] not in off]; now_ = b["expected_cents"]; new = None if med else price(rates, Counter(v[1] for v in keep)); back = f"{base}?claim={b['claim_id']}"
        ticks = [el("label", el("input", type="checkbox", name="off", value=v[0], checked=v[0] in off), el("span", f"{short_day(v[2])}, {words.VISIT.get(v[3], words.DISCIPLINE.get(v[1], 'visit')).lower()}", d.txt(why[v[0]], "warn small") if v[0] in why else ""), "" if med else el("span", dollars(rates.get(v[1])), cls="muted"), cls="tick visitoff") for v in vs]
        may = k.may_write("claims") and k.may_write("claim-work"); send = ""; sheet = []; gone = [v for v in vs if v[0] in off]
        if off and keep:
            send = d.btn("Send the correction", tone="primary", open="fix") if may else d.btn("Send the correction", tone="primary", off="A biller sends corrections")
            if may: sheet = [d.dialog("fix", "Send the correction", d.form(f"{base}/correct", d.rows([("Patient", name), ("Claim", b["claim_id"]), ("Comes off", ", ".join(f"{short_day(v[2])}" for v in gone)), ("Stays on", many(len(keep), "visit"))] + ([] if med else [("Before", dollars(now_)), ("After", dollars(new))])), d.say("total", "What the claim comes to now", "text", "", need=True, inputmode="decimal", autocomplete="off", hint="In dollars, like 1830.00. FAITH can't work this one out") if med else "", d.say("why", "Why these visits come off", rows=2, need=True),
                d.note("It needs a new yes", "The claim changes, so any yes it had is out. Somebody looks at it and says yes before it goes. Nothing leaves FAITH here.", "warn"), save="Send the correction", claim=b["claim_id"], seen=print_of(b["covers"]), off=" ".join(v[0] for v in gone)))]
        told = d.note("Medicare pays for each 30 days", "It doesn't pay for each visit, so FAITH can't say what this claim comes to with a visit off. A biller works it out and types it in.", "violet") if med else two(banner("On the claim now", dollars(now_), many(len(vs), "visit")), banner(f"With {many(len(gone), 'visit')} off", dollars(new) if keep else "Nothing left", (f"{dollars(now_ - new)} less" if off else "Nothing is ticked yet") if keep else "A claim needs at least one visit", "warn" if off else "mint"))
        over = d.note("Some of this is already paid", f"The plan paid {dollars(b['paid_cents'])}. {dollars(b['paid_cents'] - new)} of it may have to go back.", "red") if off and keep and new is not None and (b["paid_cents"] or 0) > new else ""
        form = el("form", hidden(claim=b["claim_id"], reprice=1), d.txt("Tick a visit to take it off."), el("div", *ticks, cls="visitsoff"), d.flex(el("button", "See the change", cls="btn" if send else "btn primary"), send, d.btn("Leave it as it is", back)), method="get", action=base, cls="stack")
        return d.panel(f"Reprice {b['claim_id']}", d.stack(told, over, form), d.tag("Nothing saved yet", "warn"), data_come_here=True), sheet

    @k.change("/revenue/pricing/<group>/correct", writes=["claims", "claim-work"])
    def correct_a_claim(group):
        f = request.form; cid = f.get("claim", ""); off = set(f.get("off", "").split()); why = said("why"); to = f"/revenue/pricing/{group}?claim={cid}"
        with k.seen() as c:
            lock(c, "claim " + cid); k.fresh(); b = checked(c, cid)
            if not b or b["payer_id"] != group: return k.refuse("A claim", None, 404)
            if f.get("seen") != print_of(b["covers"]): return k.back("Something on this claim changed since you opened the page. Look at it again first.", to=to)
            keep = [v for v in b["covers"]["visits"] if v[0] not in off]; med = b["kind"] == "Medicare"
            if not off or not off <= {v[0] for v in b["covers"]["visits"]} or not keep: return k.back("Pick the visits that come off. At least one has to stay.", to=to)
            if not why: return k.back("Say why these visits come off.", again=True)
            visits = dict(Counter(v[1] for v in keep)); new = cents(f.get("total")) if med else price(rates_of(c, group), visits)
            if new is None: return k.back("Type what the claim comes to now, like 1830.00." if med else "This plan has no rate for one of these visits, so FAITH can't price it.", again=med)
            was = {n: b[n] for n in ("visit_ids", "visits", "expected_cents", "charge_cents")}; now_ = dict(visit_ids=[v[0] for v in keep], visits=visits, expected_cents=new, charge_cents=(b["charge_cents"] * new + b["expected_cents"] // 2) // b["expected_cents"] if b["expected_cents"] else b["charge_cents"])          # what the agency charges comes down by the same share
            at = later(k.now(c), b["work"]); store.put(c, "claims", cid, now_, b["patient"], b["branch"], why="A corrected claim")
            store.put(c, "claim-work", store.new_key("claimstep"), dict(claim_id=cid, step="corrected", by=g.me["person_id"], name=g.me["name"], at=at, note=why, answer=None, receipt=None, covers=None, payer_id=group, off=sorted(off), was=was, now=now_), b["patient"], b["branch"], why="A corrected claim"); k.note(c, "changed", "A claim: corrected", b["patient"], claim=cid, off=len(off))
        return k.back(f"Corrected. {many(len(off), 'visit')} came off, and the claim comes to {dollars(new)}. It waits for a new yes before it goes.", to=to)

    # ---- RV10, how far one missing piece reaches

    def widest(c, ctx):
        r = c.execute("select x->>'id' id from worked_out, jsonb_array_elements(body->'checks') x where source = 'claim-check' and body->>'sent' is not null and x->>'state' = %s group by 1 order by count(*) desc, 1 limit 1", (MISSING,)).fetchone(); return dict(case=r["id"] if r else "face")
    def looks(c, case): return sorted((r["body"] for r in store.find(c, "claim-work", step="look-back", case=case)), key=lambda x: x["at"])
    def reach(c, case):
        """Every claim that already went out, with this check worked out again today."""
        l = [(r["body"], next(x for x in r["body"]["checks"] if x["id"] == case)) for r in store.worked(c, "claim-check") if case in {x["id"] for x in r["body"]["checks"]}]; out = [(b, x) for b, x in l if b["sent"] and x["state"] != NOT_NEEDED]
        blind = [r["record_key"] for r in c.execute("select record_key from record where source = 'claims' and body->>'sent' is not null and record_key not in (select record_key from worked_out where source = 'claim-check')")]
        return dict(all=dict((b["claim_id"], (b, x)) for b, x in l), looked=len(out) + len(blind), match=[b for b, x in out if x["state"] == MISSING], cant=[(b, x) for b, x in out if x["state"] == UNSURE], blind=blind, held=[b for b, x in l if not b["sent"] and x["state"] == MISSING])

    @k.screen("RV10", needs=["claim-check", "claim-work"], path="/revenue/corrections/<case>", find=widest)
    def corrections(case):
        if case not in CHECK: return k.refuse("A correction", None, 404)
        k.fresh(); a = request.args; base = f"/revenue/corrections/{case}"
        with k.seen() as c:
            now = k.now(c); R = reach(c, case); hist = looks(c, case); first = c.execute("select min(body->>'from') d from record where source = 'claims'").fetchone()["d"]; count = Counter(x["id"] for r in store.worked(c, "claim-check") if r["body"]["sent"] for x in r["body"]["checks"] if x["state"] == MISSING); k.note(c, "read", "How far a missing piece reaches", None, check=case, found=len(R["match"]))
            people = c.execute("select person_id id, name, role from person where kind = 'person' and active and role in ('Biller', 'Billing lead', 'Coder', 'Administrator') order by role, name").fetchall(); boss = c.execute("select name from person where kind = 'person' and active and role = 'Compliance lead' order by person_id limit 1").fetchone()
        when = {}; [when.setdefault(x, h) for h in hist for x in h["found"]]; live = {b["claim_id"] for b in R["match"]}; fresh_ = [x for x in live if x not in when] if hist else []; done = [R["all"][x][0] for x in when if x not in live and x in R["all"]]; last = next((h for h in reversed(hist) if h["did"] == "assigned"), None)
        rank = {"paid": 0, "paid short": 0, "paid on appeal": 0, "denied": 1, "appealed": 1}; l = sorted(R["match"], key=lambda b: (b["claim_id"] in when and bool(hist), rank.get(b["stage"], 2), b["sent"], b["claim_id"])) + sorted(done, key=lambda b: b["claim_id"]); rows, p, n = paged(l, 6); Q = lambda **m: base + (f"?{q}" if (q := urlencode({x: v for x, v in m.items() if v})) else "")
        how = lambda b: d.u("Found since", "warn") if hist and b["claim_id"] not in when else f"{'First search' if when[b['claim_id']] is hist[0] else 'Search'}, {short_day(when[b['claim_id']]['at'])}" if b["claim_id"] in when else "Today"
        what = lambda b: NEXT.get(b["stage"], "Fix it before they decide") if b["claim_id"] in live else "Corrected. It needs a yes" if not b["sent"] else "Nothing. The piece is here now"
        body = [d.R(b["claim_id"], b["branch"], d.tag(*STAGE[b["stage"]]) if b["claim_id"] in live else d.tag("Settled", "mint"), how(b), what(b), href=claim_page(b["claim_id"])) for b in rows]
        unsure = Counter(x["says"].split(",")[0] if case != "approval" else "The plan's rules don't say what those visits needed." for _, x in R["cant"]); cant = len(R["cant"]) + len(R["blind"]); reason = " ".join([f"FAITH can't tell on {many(m, 'claim')}: {words.low(t)}" for t, m in unsure.most_common(2)] + ([f"{many(len(R['blind']), 'claim')} couldn't be read, because something in that patient's record is out of place."] if R["blind"] else []))
        top = d.stats(("Went out", str(R["looked"]), "Claims this check applies to", "cyan"), ("Match", str(len(live)), "The piece is missing today", "warn" if live else "mint"), ("Can't tell", str(cant), "They aren't counted either way", "violet" if cant else ""), ("Older claims", "Not here", f"Nothing from before {words.nice_day(first)}" if first else "No claims are loaded", "red"))
        left = j(d.flush(CHECK[case][1], j(d.table(["Claim", "Branch", "Status", "Found", "What's next"], body, empty="No claim that went out has this missing.", id="reach"), turn(p, n, Q)), d.flex(pick("Which piece", [(x, f"{t[0]} ({count[x]})", f"/revenue/corrections/{x}") for x, t in CHECK.items() if count[x] or x == case], case), d.tag(f"{len(rows)} of {len(l)}", "cyan") if l else "")),
            d.note("Nobody can say this is all of them", " ".join(t for t in (f"FAITH has claims from {words.nice_day(first)} on, and anything older isn't here." if first else "", reason, "Deadlines that are already running keep running.") if t), "warn"))
        late = last and last["next_day"] < now.date().isoformat(); may = k.may_write("claim-work")
        side = d.panel("Investigation", d.stack(d.field("Who's on it", f"{last['person_name']}  /  {last['person_role']}" if last else "Nobody yet"), d.field("What isn't here", f"Before {words.nice_day(first)}  /  not loaded" if first else "No claims are loaded"), d.field("Next look", (f"{words.nice_day(last['next_day'])}" + ("  /  it's past" if late else "")) if last else "No day set"),
            d.row("New claims missing the same piece", d.tag(f"{len(R['held'])} held", "red") if R["held"] else d.tag("None", "mint")), d.row("Settled since the first search", f"{len(done)} of {len(when)}" if hist else d.tag("No search yet", "warn")), d.row("Found since the last search", d.tag(str(len(fresh_)), "warn") if fresh_ else "None") if hist else "", d.row("Says if money goes back", boss["name"] if boss else "The compliance lead"),
            d.txt("Medicare's time limit for giving money back isn't in FAITH's rules yet, so nothing here counts it."), d.note("Last word", last["note"]) if last and last["note"] else ""))
        head = lambda h: "Gave it to " + h["person_name"] if h["did"] == "assigned" else "Saved a search"; got = set(); line = []
        for h in hist: line.append([d.sub(head(h), h["note"] or ""), stamp(h["at"]), h["name"], str(h["looked"]), str(len(h["found"])), str(len(set(h["found"]) - got)) if got or line else "The first"]); got |= set(h["found"])
        save = d.form(f"{base}/search", d.txt(f"Today's look finds {many(len(live), 'claim')}." + (" Nothing has been saved yet." if not hist else f" {len(fresh_)} of them weren't in any search before." if fresh_ else " Every one was in a search before.")), d.txt("Saving adds to the list below. It never changes an earlier search."), save="Save today's search", seen=len(hist)) if may else ""
        sheets = [d.dialog("history", "Search history", d.stack(save, d.table(["What", "When", "By", "Looked at", "Matched", "New"], line[::-1], empty="No search has been saved.", stacks=True)))]
        if may: sheets.append(d.dialog("assign", "Hand it to someone else" if last else "Assign an investigation", d.form(f"{base}/assign", d.say("person", "Who looks into it", options=[("", "Pick someone")] + [(x["id"], f"{x['name']}, {words.low(x['role'])}") for x in people], need=True), d.say("next_day", "The next day they look at it", "date", "", min=now.date().isoformat(), need=True), d.say("note", "What they need to know", rows=2), d.txt(f"Today's {many(len(live), 'claim')} go with it, so anything found later shows as new."), save="Give it to them", seen=len(hist))))
        return k.desk("RV10", j(top, d.cols(1.65, 1, left, side)), actions=[d.btn("Search history", open="history"), d.btn("Hand it over" if last else "Assign investigation", tone="primary", open="assign") if may else ""], dialogs=sheets)

    def keep_a_look(case, make):
        """One saved look at every claim that went out. Each one is a new line, and none of them changes an earlier one."""
        if case not in CHECK: return k.refuse("A correction", None, 404)
        with k.seen() as c:
            lock(c, "look-back " + case); k.fresh(); hist = looks(c, case); now = k.now(c)
            if request.form.get("seen") != str(len(hist)): return k.back(f"{hist[-1]['name']} got there first: {'gave it to ' + hist[-1]['person_name'] if hist[-1]['did'] == 'assigned' else 'saved a search'} {stamp(hist[-1]['at'])}. Look at it before you change it." if hist else "Open the page again first.")
            x = make(c, now)
            if isinstance(x, str): return k.back(x, again=True)
            R = reach(c, case); store.put(c, "claim-work", store.new_key("lookback"), dict(claim_id=None, step="look-back", case=case, by=g.me["person_id"], name=g.me["name"], at=later(now, hist), looked=R["looked"], cant=len(R["cant"]) + len(R["blind"]), found=sorted(b["claim_id"] for b in R["match"])) | x, why="How far a missing piece reaches"); k.note(c, "changed", "A look back at claims", None, check=case, found=len(R["match"]))
        return k.back(f"{x['person_name']} has it. The next look is {short_day(x['next_day'])}." if x["did"] == "assigned" else "Saved. Anything found later shows as new.")
    @k.change("/revenue/corrections/<case>/search", writes="claim-work")
    def save_a_search(case): return keep_a_look(case, lambda c, now: dict(did="searched", note=None))
    @k.change("/revenue/corrections/<case>/assign", writes="claim-work")
    def assign_an_investigation(case):
        def make(c, now):
            w = c.execute("select person_id, name, role from person where person_id = %s and kind = 'person' and active", (request.form.get("person"),)).fetchone(); day = a_day(request.form.get("next_day"))
            if not w or w["role"] not in ("Biller", "Billing lead", "Coder", "Administrator"): return "Pick who looks into it."
            return "Pick a day that hasn't passed." if not day or day < now.date() else dict(did="assigned", person=w["person_id"], person_name=w["name"], person_role=w["role"], next_day=day.isoformat(), note=said("note") or None)
        return keep_a_look(case, make)

    # ---- RV11, a bill a patient questions

    class Dispute:
        """One dispute, put together from its steps. Nothing is ever taken out, so what happened and when is always here."""
        def __init__(self, id_, steps, now):
            self.id, self.steps, self.now = id_, sorted(steps, key=lambda x: x["at"]), now; of = lambda s: [x for x in self.steps if x["step"] == s]; self.open = self.steps[0]; self.lift = next(iter(of("lifted")), None); self.held = not self.lift
            self.recall = of("hold")[-1]; self.back = self.recall["answer"] == "pulled back"; self.checks = {x["check"]: x for x in of("check")}; self.left = [t for x, t, _ in ASKS if x not in self.checks]; self.replies = of("reply"); self.bills = of("statement"); self.owes = self.lift["owes_cents"] if self.lift else None
            self.next = next((x["next_day"] for x in reversed(self.steps) if x.get("next_day")), None); self.seen = len(self.steps)
        def fate(self, x):
            """What happens to one reminder. A hold is looked at when the reminder would go, and not when somebody set it."""
            goes = x["goes"]; free = self.lift and self.lift["at"] <= goes
            if goes > self.now.isoformat()[:16]: return ("On hold", "warn", f"Set for {stamp(goes)}. The hold stops it") if self.held else ("Set", "cyan", f"It goes {stamp(goes)}")
            return ("Stopped", "mint", f"The hold was on {stamp(goes)}") if not free else ("Stopped", "mint", f"Nothing was owed {stamp(goes)}") if not self.owes else ("Went", "cyan", f"{stamp(goes)}, as a stand-in")
    def disputes(c, now):
        by = {}; [by.setdefault(r["body"]["dispute"], []).append(r["body"] | {"patient": r["patient"]}) for r in store.find(c, "balance-work")]
        return sorted((Dispute(i, l, now) for i, l in by.items()), key=lambda x: (not x.held, x.open["at"]))          # a bill still on hold comes first, and the one that has waited longest before the rest
    def waiting(c, ctx): l = disputes(c, k.now(c)); return dict(id=l[0].id if l else "new")

    @k.screen("RV11", needs=["claim-check", "balance-work"], path="/revenue/disputes/<id>", find=waiting)
    def balance(id):
        k.fresh()
        with k.seen() as c:
            now = k.now(c); every = disputes(c, now); x = next((y for y in every if y.id == id), None)
            if not x and id != "new": return k.refuse("A dispute", None, 404)
            if not x and every: return redirect(f"/revenue/disputes/{every[0].id}")
            pid = x and x.open["patient"]; H = heads(c, {y.open["patient"] for y in every}); mine = sorted((r["body"] for r in store.worked(c, "claim-check", pid)), key=lambda b: b["last_day"]) if x else []; k.note(c, "read", "A bill somebody questions" if x else "Bills people question", pid, dispute=x and x.id)
            book = c.execute("select patient_id id, (body->>'last') || ', ' || (body->>'first') n from record where source = 'patients' order by 2").fetchall() if k.may("patients") else [dict(id=r["p"], n=r["p"]) for r in c.execute("select distinct patient_id p from record where source = 'claims' order by 1")]
        may = k.may_write("balance-work"); start = new_dispute(book, now) if may else ""; begin = d.btn("Open a dispute", tone="" if x else "primary", open="start") if may else ""; today = now.date().isoformat(); name = x and H.get(pid, pid)
        others = d.flush("Every dispute", d.table(["Dispute", "Patient", "On the statement", "Where it stands"], [d.R(y.id, H.get(y.open["patient"], y.open["patient"]), dollars(y.open["said_cents"]), d.tag("Hold on", "red") if y.held else d.tag("Settled", "mint"), href=f"/revenue/disputes/{y.id}", on=y is x) for y in every], id="everyone", stacks=True), many(len(every), "dispute")) if len(every) > 1 else ""
        if not x:
            left = j(d.panel("No bill to protect yet", d.stack(two(banner("Original statement", "None", "Nobody has called about one", "cyan"), banner("Collectible now", "$0.00", "FAITH doesn't bill patients", "warn")), d.note("Nothing in FAITH bills a patient", "When somebody calls about a statement they got, open a dispute here. From then on nothing can be collected until every check is answered, and their care doesn't change."), d.flex(begin)), d.tag("None on file")),
                d.flush("What gets checked", d.table(["Check", "What has to be known", "Status"], [[t, q, d.tag("Not started")] for _, t, q in ASKS], id="duty")))
            right = j(d.panel("Collection safeguards", d.rows([(t, d.tag("Nothing to hold")) for t in ("Statement run", "Statement pulled back", "Payment reminders", "Refund review")] + [("Next call", "None set")])), d.panel("Reply to the patient", d.txt("There's nobody to answer yet. FAITH drafts the reply once a dispute is open, and a person sends it.")))
            return k.desk("RV11", d.cols(1.4, 1, left, right), actions=[d.btn("Recipient history", off="No dispute is open"), d.btn("Review hold", tone="primary", off="No hold is on")], dialogs=[start] if start else [])
        o = x.open; base = f"/revenue/disputes/{x.id}"; payer = mine[-1]["payer"] if mine else None; got = Counter(b["stage"] for b in mine); on = "" if not x.held else None
        source = {"pays": f"{payer}, on the last claim" if payer else "No claim on file", "decided": ", ".join(f"{m} {t}" for t, m in got.most_common(2)) or "No claim on file", "second": "No second plan on file", "limit": "The contract isn't on file", "help": "Nothing on file"}
        row = lambda i, t: [el("button", t, cls="plainlink strong", type="button", data_open=f"check-{i}") if may and x.held else t, d.sub(y["note"], source[i]) if (y := x.checks.get(i)) else source[i], d.tag("Answered", "mint") if y else d.tag("Open", "warn"), brief(y and y["name"])]
        kept = d.note("The patient questions the charge", f"“{o['note']}”. Their visits go on as planned.") if x.held else d.note("The hold is off", f"{x.lift['name']} lifted it {stamp(x.lift['at'])}: {x.lift['note']}", "mint")
        left = j(d.panel(f"{x.id}  /  {name}", d.stack(two(banner("Original statement", dollars(o["said_cents"]), f"Dated {short_day(o['statement_day'])}" + (f", number {o['statement']}" if o["statement"] else "")), banner("Collectible now", "$0.00" if x.held else dollars(x.owes), "The hold is on" if x.held else "What the checks came to", "warn" if x.held else "mint")), kept), d.tag("Hold active", "red") if x.held else d.tag("Hold lifted", "mint")),
            d.flush("Who owes this", d.table(["Check", "What's known", "Status", "Who"], [row(i, t) for i, t, _ in ASKS], id="duty"), d.tag(f"{len(x.left)} open", "warn") if x.left else d.tag("All answered", "mint")), others)
        bill = [d.row(d.sub("A reminder", x.fate(y)[2]), d.tag(*x.fate(y)[:2])) for y in x.bills]; owing = x.lift and x.owes; paid = o["paid_cents"]
        guard = d.panel("Collection safeguards", d.stack(d.row("Statement run", d.tag("Blocked", "red") if x.held else d.tag("Open", "mint") if owing else d.tag("Nothing to bill", "mint")), d.row("Statement pulled back", d.tag("Confirmed", "mint") if x.back else d.tag("Not confirmed", "warn")), d.row("Payment reminders", d.tag("Paused") if x.held else d.tag("Allowed", "cyan") if owing else d.tag("Nothing is owed", "mint")), *bill,
            d.row("Refund review", d.tag("Nobody asked", "warn") if paid is None else d.tag("Open", "cyan") if paid and (x.held or paid > x.owes) else d.tag("Not needed")), d.row("Next call", d.tag(f"{short_day(x.next)}, it's past", "red") if x.held and x.next < today else short_day(x.next) if x.held else "None needed"),
            d.flex(d.btn("They confirmed it", open="pulled") if may and not x.back else "", d.btn("A reminder is set", open="reminder", off=None if x.held or owing else "Nothing is owed") if may else "")))
        last = x.replies[-1] if x.replies else None; fresh_ = last and (x.held or last["at"] > x.lift["at"]); told = last["words"] if fresh_ else draft(x)
        reply = d.panel("Reply to the patient", d.stack(d.field("How it goes", last["way"] if fresh_ else f"{o['how']}  /  the way they reached us"), d.note("Your bill is on hold" if x.held else "Your bill was checked", told), d.row("Delivery", d.tag(f"Sent {stamp(last['at'])}, a stand-in", "mint") if fresh_ else d.tag("Draft")), d.flex(d.btn("Send the reply" if not fresh_ else "Send another", tone="" if fresh_ else "primary", open="reply")) if may else ""))
        TOLD = {"opened": "Opened", "hold": "Pull back the statement", "check": "Answered a check", "reply": "Replied to the patient", "statement": "Set a reminder", "lifted": "Lifted the hold"}
        story = d.dialog("story", "Recipient history", d.table(["What", "When", "By"], [[d.sub(TOLD[y["step"]] + (f": {next(t for i, t, _ in ASKS if i == y['check']).lower()}" if y["step"] == "check" else ""), y.get("words") or y.get("note") or (x.fate(y)[2] if y["step"] == "statement" else "") or (y.get("answer") or "").capitalize()), stamp(y["at"]), y["name"]] for y in reversed(x.steps)], stacks=True))
        sheets = [story, start] + hold_sheets(x, base, name, now, may)
        return k.desk("RV11", d.cols(1.4, 1, left, j(guard, reply)), actions=[begin, d.btn("Recipient history", open="story"), d.btn("Review hold", tone="primary", open="lift") if x.held else d.btn("Review hold", tone="primary", off="The hold is already off")], dialogs=[s for s in sheets if s], ctx=dict(patientId=pid))

    def draft(x):
        by = f" We'll call you by {short_day(x.next)}." if x.next and x.next >= x.now.date().isoformat() else ""
        if x.held: return "We're checking the amount with your plan. You don't need to pay while we look into it, and your visits go on as planned." + by
        return "We checked your bill, and you don't owe anything on it. We're sorry for the worry." if not x.owes else f"We checked your bill with your plan. The amount you owe is {dollars(x.owes)}. Call us if anything about it looks wrong, or if you'd like help with it."
    def new_dispute(book, now):
        t = now.date().isoformat()
        return d.dialog("start", "Open a dispute", d.form("/revenue/disputes/open", d.say("patient", "Which patient", "text", "", need=True, list="who-list", autocomplete="off", hint="Start with the last name, or type their number"), el("datalist", *[el("option", r["n"], value=r["id"]) for r in book], id="who-list"), d.wrap("pair", d.say("caller", "Who called", need=True, hint="Their name, and who they are to the patient"), d.say("how", "How they reached us", options=CALLED, need=True)),
            d.wrap("pair", d.say("amount", "What the statement says is owed", "text", "", need=True, inputmode="decimal", autocomplete="off", hint="In dollars, like 120.00"), d.say("statement_day", "The date on it", "date", "", max=t, need=True)), d.wrap("pair", d.say("statement", "Its number, if it has one"), d.say("paid", "What they've already paid on it", "text", "", inputmode="decimal", autocomplete="off", hint="0 if nothing. Leave it blank if nobody asked")), d.say("note", "What they question, in their words", rows=2, need=True), d.say("next_day", "The day we call them back", "date", "", min=t, need=True),
            d.note("The hold starts right away", "Nothing can be collected, and any reminder is stopped when it would go. FAITH asks for the statement to be pulled back. That's a stand-in, and nothing leaves.", "warn"), save="Open it and hold the bill"))
    def hold_sheets(x, base, name, now, may):
        if not may: return [d.dialog("lift", "Review the hold", d.txt("Billing answers the checks and lifts the hold."))] if x.held else []
        t = now.isoformat()[:16]; s = [d.dialog("reply", "Reply to the patient", d.form(f"{base}/reply", d.say("way", "How it goes", options=CALLED, value=x.open["how"]), d.say("words", "What it says", rows=5, value=draft(x), need=True), d.say("next_day", "The next day we call them", "date", x.next if x.next >= t[:10] else "", min=t[:10], need=True) if x.held else "", d.note("This is a stand-in", "FAITH writes down that you sent it. Nothing reaches the patient.", "violet"), save="Send it", seen=x.seen))]
        if x.held or x.owes: s.append(d.dialog("reminder", "A reminder is set to go", d.form(f"{base}/reminder", d.txt("Write down when the billing system would send it. FAITH looks at the hold at that moment."), d.wrap("pair", d.say("day", "The day", "date", "", min=t[:10], need=True), d.say("time", "The time", "time", "", need=True)), d.note("The hold stops it", "If the hold is still on when it would go, it doesn't go.", "warn") if x.held else "", save="Write it down", seen=x.seen)))
        if not x.back: s.append(d.dialog("pulled", "The statement was pulled back", d.form(f"{base}/pulled", d.say("note", "Who confirmed it, and how", need=True), save="Write it down", seen=x.seen)))
        if x.held:
            s += [d.dialog(f"check-{i}", t, d.form(f"{base}/check", d.say("note", q, rows=3, value=(x.checks.get(i) or {}).get("note", ""), need=True), save="Save the answer", check=i, seen=x.seen)) for i, t, q in ASKS]
            lines = d.rows([(t, d.tag("Answered", "mint") if i in x.checks else d.tag("Open", "warn")) for i, t, _ in ASKS])
            s.append(d.dialog("lift", "Review the hold", d.stack(lines, d.note("The hold stays on", f"{many(len(x.left), 'check')} still open: {', '.join(words.low(y) for y in x.left)}. It comes off only when every one is answered.", "warn")) if x.left else d.form(f"{base}/lift", lines, d.say("owes", f"What {name} owes after all that", "text", "", need=True, inputmode="decimal", autocomplete="off", hint=f"0 if nothing. No more than the {dollars(x.open['said_cents'])} on the statement"), d.say("note", "Why", rows=2, need=True), "" if x.back else d.note("The first statement is still out", "Nobody has confirmed it was pulled back. That stays open after the hold comes off.", "warn"), save="Lift the hold", seen=x.seen)))
        return s

    def step(id, name, make, told):
        """One step on a dispute, once. The dispute is locked and read again first, so the second of two people is told and nothing doubles."""
        with k.seen() as c:
            lock(c, "dispute " + id); now = k.now(c); x = next((y for y in disputes(c, now) if y.id == id), None)
            if not x: return k.refuse("A dispute", None, 404)
            if request.form.get("seen") != str(x.seen): return k.back(f"{x.steps[-1]['name']} changed this {stamp(x.steps[-1]['at'])}, after you opened it. Nothing was saved. Look at it again first.")
            b = make(x, now)
            if isinstance(b, str): return k.back(b, again=True)
            keep_step(c, id, name, x.open["patient"], later(now, x.steps), **b)
        return k.back(told(b))
    def keep_step(c, id, name, pid, at, **b):
        store.put(c, "balance-work", store.new_key("balancestep"), dict(dispute=id, step=name, by=g.me["person_id"], name=g.me["name"], at=at, note=None, answer=None) | b, pid, why="A bill somebody questions"); k.note(c, "changed", f"A bill somebody questions: {name}", pid, dispute=id)

    @k.change("/revenue/disputes/open", writes="balance-work")
    def open_a_dispute():
        f = request.form; pid = f.get("patient", "").strip().upper(); owed, paid = cents(f.get("amount")), cents(f.get("paid")) if f.get("paid", "").strip() else None; day, next_ = a_day(f.get("statement_day")), a_day(f.get("next_day")); no = lambda t: k.back(t, again=True)
        with k.seen() as c:
            lock(c, "disputes"); now = k.now(c)
            if not c.execute("select 1 from record where source in ('patients', 'claims') and patient_id = %s limit 1", (pid,)).fetchone(): return no("Pick the patient from the list.")
            if not said("caller") or not said("note"): return no("Say who called and what they question.")
            if not owed: return no("Type what the statement says is owed, like 120.00.")
            if f.get("paid", "").strip() and paid is None: return no("Type what they've paid as an amount, like 40.00, or leave it blank.")
            if not day or day > now.date(): return no("Pick the date on the statement. It can't be after today.")
            if not next_ or next_ < now.date(): return no("Pick the day we call them back.")
            every = disputes(c, now); same = next((y for y in every if y.held and y.open["patient"] == pid and y.open["statement_day"] == day.isoformat() and y.open["said_cents"] == owed), None)
            if same: return k.back(f"{same.open['name']} already opened this one {stamp(same.open['at'])}.", to=f"/revenue/disputes/{same.id}")
            id = f"D-{len(every) + 1}"; at = now.isoformat()[:19]
            keep_step(c, id, "opened", pid, at, note=said("note"), caller=said("caller", 120), how=f.get("how") if f.get("how") in CALLED else CALLED[0], said_cents=owed, statement_day=day.isoformat(), statement=said("statement", 40) or None, paid_cents=paid, next_day=next_.isoformat())
            keep_step(c, id, "hold", pid, later(now, [dict(at=at)]), answer="asked", note="The billing company was asked to pull it back. A stand-in, so nothing left FAITH")
        return k.back("Open, and the bill is on hold. Nothing can be collected while it's checked.", to=f"/revenue/disputes/{id}")
    @k.change("/revenue/disputes/<id>/check", writes="balance-work")
    def answer_a_check(id): return step(id, "check", lambda x, now: "The hold is already off." if not x.held else "Write down what you found." if not said("note") else "Pick one of the checks." if request.form.get("check") not in {i for i, *_ in ASKS} else dict(check=request.form["check"], note=said("note")), lambda b: "Saved.")
    @k.change("/revenue/disputes/<id>/pulled", writes="balance-work")
    def statement_pulled_back(id): return step(id, "hold", lambda x, now: "That's already written down." if x.back else dict(answer="pulled back", note=said("note")) if said("note") else "Say who confirmed it, and how.", lambda b: "Written down.")
    @k.change("/revenue/disputes/<id>/reply", writes="balance-work")
    def reply_to_the_patient(id):
        def make(x, now):
            day = a_day(request.form.get("next_day"))
            if not said("words", 1500): return "Write what it says."
            if x.held and (not day or day < now.date()): return "Pick the next day we call them."
            return dict(words=said("words", 1500), way=request.form.get("way") if request.form.get("way") in CALLED else x.open["how"], receipt="Stand-in " + store.new_key("r").split("-")[-1][-6:].upper(), next_day=day.isoformat() if x.held else None)
        return step(id, "reply", make, lambda b: "Written down as sent. It's a stand-in, so nothing reached the patient.")
    @k.change("/revenue/disputes/<id>/reminder", writes="balance-work")
    def set_a_reminder(id):
        def make(x, now):
            try: goes = datetime.fromisoformat(f"{request.form.get('day')}T{request.form.get('time')}")
            except ValueError: return "Pick the day and the time."
            return "Nothing is owed, so no reminder can go." if x.lift and not x.owes else "Pick a time that hasn't passed." if goes <= now else dict(goes=goes.isoformat()[:16])
        return step(id, "statement", make, lambda b: "Written down. FAITH looks at the hold when it would go.")
    @k.change("/revenue/disputes/<id>/lift", writes="balance-work")
    def lift_the_hold(id):
        def make(x, now):
            owes = cents(request.form.get("owes"))
            if not x.held: return f"{x.lift['name']} already lifted it."
            if x.left: return f"{many(len(x.left), 'check')} still open. The hold stays on."
            return "Type what they owe, like 40.00, or 0." if owes is None else "They can't owe more than the statement said." if owes > x.open["said_cents"] else "Say why." if not said("note") else dict(owes_cents=owes, note=said("note"))
        return step(id, "lifted", make, lambda b: f"The hold is off. They owe {dollars(b['owes_cents'])}. Send them a reply that says so." if b["owes_cents"] else "The hold is off, and they owe nothing. Send them a reply that says so.")
