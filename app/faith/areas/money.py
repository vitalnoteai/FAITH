"""Money that came in: what one claim should have brought and what it did (RV07), each payment notice against the bank (RV08), money a payer
takes back (RV09), what's still open by age (RV12), and every pair of totals that has to agree.

FAITH isn't connected to a bank or to the books. It reads both, and a person writes down what the bank did. Nothing is ever erased: a balance
that's closed keeps its first amount in the history, and money taken back is its own entry beside the payment. Whoever writes a reversal down
can't be the one who releases it. Amounts are whole cents, added up here or in SQL."""
import re, secrets
from collections import Counter, defaultdict
from datetime import date
from urllib.parse import urlencode
from flask import g, request
from .. import store
from ..engine.lines import lower, many
from ..rules.dates import day
from ..rules.library import read
from ..ui import desk as d
from ..ui.html import el, j
from ..words import dollars, low, nice_day, short_day
from .claims import STAGE, lock, next_moment

DESK = ("Biller", "Billing lead", "Finance lead", "Administrator")          # who a balance or a deposit can be given to
BANDS = [("0–30 days", 0, 30, "cyan"), ("31–60", 31, 60, "cyan"), ("61–90", 61, 90, "warn"), ("91+", 91, 10 ** 6, "red")]          # the board's four, counted from the last day of service
CLOSE = ["The contract allows less than we expected", "The plan won't pay it, and the appeal is over", "It costs more to chase than it's worth", "Something else"]
WHY = ["The plan says it paid too much", "The plan changed its decision", "Another payer should have paid", "The plan gave no reason"]
BANK = {"took": "The plan took it", "back": "The plan sent it back"}
TIES = {"matched": ("In balance", "mint"), "off": ("Doesn't match", "red"), "no deposit yet": ("Not at the bank yet", "warn"), "no payment notice": ("No payment notice", "violet")}
SIZE = 40; TAKEN = "Taken back by the payer"

def cents(t):
    """Dollars the way a person types them, in whole cents. None when it isn't an amount."""
    m = re.fullmatch(r"\$?\s*([0-9]{1,3}(?:,[0-9]{3})+|[0-9]{1,9})(?:\.([0-9]{2}))?", (t or "").strip()); return m and int(m[1].replace(",", "")) * 100 + int(m[2] or 0) or None
def share(part, whole, of=1000):
    """part of whole, in thousandths unless it says otherwise, rounded once and in whole numbers."""
    return (2 * part * of + whole) // (2 * whole) if whole > 0 else 0
def percent(part, whole): n = share(part, whole); return f"{n // 10}.{n % 10}%"
def a_day(t):
    try: return date.fromisoformat((t or "")[:10])
    except ValueError: return None
def banner(over, big, under, tone="cyan"): return d.wrap("mn-big", d.wrap("muted small strong", over), d.wrap("mn-val " + tone, big), d.wrap("small muted", under))
def track(parts, h=12): return d.wrap("mn-track", *[el("i", cls=t, style=f"width:{share(n, sum(x for x, _ in parts) or 1, 10000) / 100:g}%") for n, t in parts if n > 0], style=f"height:{h}px", aria_hidden="true")
def month(m): return date.fromisoformat(m + "-01").strftime("%B %Y")
def table(id_, *a, **k): return d.wrap("", d.table(*a, **k), id=id_)

def balance(lines):
    """Entries for the books: [(account, debit, credit, where it comes from)]. Gives back both sides added up, which have to be equal."""
    return sum(x[1] for x in lines), sum(x[2] for x in lines)

def journal(notices, deposits):
    """What one day's payment notices and the bank come to in the books. notices: (claim, cents). deposits: (cents, where).
    What's left on its way is money the payer told us about that the bank doesn't have."""
    paid, back = [x for x in notices if x[1] > 0], [x for x in notices if x[1] < 0]; P, N = sum(x[1] for x in paid), -sum(x[1] for x in back); put, took = sum(x for x, _ in deposits if x > 0), -sum(x for x, _ in deposits if x < 0)
    lines = [("On its way to the bank", P, 0, "Payment notice")] * bool(P) + [(f"Receivable, {i}", 0, n, "Payment notice") for i, n in paid] + [(f"Receivable, {i}", -n, 0, "Money taken back") for i, n in back] + [("Owed back to the plan", 0, N, "Money taken back")] * bool(N)
    left, room = P, N
    for n, at in deposits:
        on = min(left, n) if n > 0 else min(room, -n); lines += [("Cash", n, 0, at), ("On its way to the bank", 0, on, at)] if n > 0 else [("Owed back to the plan", on, 0, at), ("Cash", 0, -n, at)]; over = abs(n) - on
        if n > 0: left -= on; lines += [("Not matched to a claim", 0, over, at)] * bool(over)
        else: room -= on; lines += [("Taken with no notice", over, 0, at)] * bool(over)
    net = min(left, room)          # one notice can pay and take back at once, and then only the difference moves
    if net: lines += [("Owed back to the plan", net, 0, "Taken out of this payment"), ("On its way to the bank", 0, net, "Taken out of this payment")]
    return [x for x in lines if x[1] or x[2]], dict(paid=P, back=N, bank=put - took, way=left - net, owed=room - net, loose=max(put - P, 0))

def written(c, kind, **same):
    """What people wrote about one thing, oldest first. The made-up clock can stand still, so the order is the one it was written in."""
    v = [kind]; sql = ""
    for f, x in same.items(): sql += " and body->>%s = %s"; v += [f, x]
    return [dict(r["body"], key=r["record_key"]) for r in c.execute(f"select record_key, body from part where source = %s{sql} order by part_id", v).fetchall()]

def routes(app, k):
    def new(sid, path, title, needs, role, purpose, rule):
        k.live.add(sid, path="", needs=needs, only=None, find=None); k.live.made[sid].update(title=title, area="Revenue", edition="desktop", role=role, purpose=purpose, rule=rule); return k.screen(sid, path=path)
    def one(c, claim): return next((r["body"] for r in store.worked(c, "claim-check", key=claim)), None)
    def batch(c, key): return next((r["body"] for r in store.worked(c, "deposit-match", key=key)), None)
    def crew(c): return [(r["person_id"], f"{r['name']}, {r['role']}") for r in c.execute("select person_id, name, role from person where role = any(%s) and active order by role, name", (list(DESK),))]
    def me(c, step, after=(), **more):
        """One step somebody took. after: the steps already on a claim, because the engine reads those by their time. Steps on a reversal or a batch are only read here, in the order they were written."""
        return dict(step=step, by=g.me["person_id"], name=g.me["name"], at=next_moment(k.now(c), after)[:19], **more)
    def finance(): return k.may("bank-deposits")
    def said(): return " ".join(request.form.get("words", "").split())[:1000]
    def looker(c):
        """The person and the day off a review form, or what's wrong with them."""
        f = request.form; who = dict(crew(c)).get(f.get("who")); nxt = a_day(f.get("next"))
        if not who: return None, "Pick who looks at it."
        if not nxt or nxt < k.now(c).date(): return None, "Pick a day that hasn't gone by."
        if not said(): return None, "Say what they should look at."
        return dict(who=f["who"], who_name=who, next=nxt.isoformat(), note=said()), None
    def look_form(url, people, today, mine=None, save="Save the review", **hid):
        ids = [i for i, _ in people]; return d.form(url, d.grid(2, d.say("who", "Who looks at it", options=people, value=mine if mine in ids else g.me["person_id"] if g.me["person_id"] in ids else ids[0], need=True), d.say("next", "On what day", "date", need=True, min=today)), d.say("words", "What to look at", rows=3, need=True), save=save, **hid)

    # ---- RV07, one claim from what was expected to what's left

    def saw(b, work, notices): return f"{b['open_cents']}.{len(work)}.{len(notices)}"
    def story(b, notices, work, banked):
        """Every event that moved the balance or somebody's hands on it, in order, with the cash and what's open after each."""
        l = [(b["sent"], 0, "Sent to the plan", 0, 0, j("Sent ", short_day(b["sent"])))] if b["sent"] else []; l += [(r["at"], 1, r["reply"], 0, 0, f"Their reply, {short_day(r['at'])}") for r in b["replies"]]
        for x in b["denials"]: l += [(x["denied"], 2, "Denied", 0, 0, d.link(x["reason"], u) if (u := k.url("RV06", appeal=x["denial"])) else x["reason"])] + ([(x["appealed"], 3, "Appealed", 0, 0, f"Sent {short_day(x['appealed'])}")] if x["appealed"] else [])
        n = 0
        for r in notices:
            n += r["paid_cents"] > 0; key = f"{r['paid']}-{r['payer_id']}"; u = finance() and k.url("RV08", batch=key); at = f"{'Bank' if banked.get(key) else 'Payment notice'}, {short_day(r['paid'])}"; at = d.link(at, u) if u else at
            l.append((r["paid"], 4 if r["paid_cents"] > 0 else 5, "Taken back by the plan" if r["paid_cents"] < 0 else "Paid" if n == 1 else "Paid again", r["paid_cents"], 0, at if not finance() or banked.get(key) else el("span", at, ". The bank doesn't have it" if r["paid_cents"] > 0 else ". The bank hasn't taken it")))
        for w in work:
            if w["step"] == "review": l.append((w["at"], 6, "Review opened", 0, 0, f"{w['name']}, {short_day(w['at'])}"))
            if w["step"] == "closed": l.append((w["at"], 6, "Closed", 0, w.get("amount_cents") or 0, f"{w['name']}: {w.get('note') or 'no reason given'}"))
        cash = shut = 0; out = []
        for at, _, what, change, off, proof in sorted(l, key=lambda x: (str(x[0])[:10], x[1])):
            cash += change; shut += off; out.append((what, change, cash, b["expected_cents"] - cash - shut, proof))
        return out
    def whole(c, claim):
        """The claim, its payment notices, what people did about it, and which of its payments the bank has."""
        b = one(c, claim)
        if not b: return None, [], [], {}
        notices = sorted((r["body"] for r in store.find(c, "remittances", claim_id=claim)), key=lambda r: r["paid"]); b["denials"] = [r["body"] for r in store.worked(c, "denial-line", b["patient"]) if r["body"]["claim_id"] == claim]
        banked = {r["key"]: r["body"]["state"] == "matched" for r in c.execute("select record_key key, body from worked_out where source = 'deposit-match' and record_key = any(%s)", ([f"{r['paid']}-{r['payer_id']}" for r in notices],))} if finance() else {}
        return b, notices, written(c, "claim-work", claim_id=claim), banked
    def advice(b, notices, closed):
        """What stands between the claim and the rest of its money, and the page where that gets worked on."""
        s = b["stage"]; no = b["denials"][-1] if b["denials"] else None
        if closed and not b["open_cents"]: return f"{closed['name']} closed it on {short_day(closed['at'])}", f"{(closed.get('note') or 'No reason was written down').rstrip('. ')}. The first balance of {dollars(b['expected_cents'])} is still in the history.", "mint", None
        if s in ("paid", "paid on appeal"): return "Nothing is left to look at", "The plan paid what the contract says.", "mint", None
        if s == "paid short": return "Compare the contract", f"The claim came to {dollars(b['expected_cents'])} and the plan paid {dollars(b['paid_cents'])}. Its notice says: {lower(notices[-1]['note']) or 'nothing'}. Find the right rate before anybody closes the rest.", "warn", None
        if s == "taken back": return "The plan took money back", "The balance is open again. Find out why, then bill it again, appeal it or close it.", "red", ("Open the reversal", k.url("RV09", reversal=next((r["reversal"] for r in reversed(notices) if r.get("reversal")), "none")) if finance() else None)
        if s in ("denied", "appealed"): return "The plan said no" if s == "denied" else "An appeal is out", f"{no['reason']}. " + ("Its own page has the clock and the proof." if s == "denied" else f"It went {short_day(no['appealed'])}, and the plan hasn't answered."), "warn", ("Open the denial", k.url("RV06", appeal=no["denial"]))
        if b["sent"]: return "Waiting on the plan", f"It went {short_day(b['sent'])}, and nothing has been paid or denied.", "cyan", ("Open the claim", k.url("RV05", claim=b["claim_id"]))
        return "It hasn't gone out", f"It waits on {b['one']['what']}." if b["one"] else "Every check is met. A person still has to say yes and send it.", "warn", ("Open the claim", k.url("RV05", claim=b["claim_id"]))
    def find_claim(c, ctx):
        k.fresh(); sql = "select record_key key from worked_out where source = 'claim-check' and {} order by (body->>'stage' = 'paid short') desc, (body->>'paid_cents' is not null) desc, (body->>'open_cents')::bigint desc, record_key limit 1"
        for w, v in (("record_key = %s", ctx.get("claimId") or ctx.get("claim")), ("patient_id = %s", ctx.get("patientId")), ("%s = 'any'", "any")):
            r = v and c.execute(sql.format(w), (v,)).fetchone()
            if r: return dict(claim=r["key"])

    @k.screen("RV07", needs=["claims", "remittances"], path="/revenue/settlement/<claim>", find=find_claim)
    def settlement(claim):
        k.fresh(whole=finance())
        with k.seen() as c:
            b, notices, work, banked = whole(c, claim)
            if not b: return k.refuse("A claim's payments", None, 404)
            today = k.now(c).date().isoformat(); people = crew(c); k.note(c, "read", "Payments on a claim", b["patient"], claim=claim)
        exp, got, left = b["expected_cents"], b["paid_cents"] or 0, b["open_cents"]; matched = sum(r["paid_cents"] for r in notices if banked.get(f"{r['paid']}-{r['payer_id']}")) if finance() else got; back = -sum(r["paid_cents"] for r in notices if r["paid_cents"] < 0); shut = exp - got - left; came = [r["paid_cents"] for r in notices if r["paid_cents"] > 0]
        rev = next((w for w in reversed(work) if w["step"] == "review"), None); closed = next((w for w in reversed(work) if w["step"] == "closed"), None); title, words_, tone, go = advice(b, notices, closed); token = saw(b, work, notices); biller = next((x["who"] for x in b["checks"] if x["id"] == "filing"), None); can = k.may_write("claim-work"); boss = can and k.may_write("money-work")
        done = left == 0 and "Nothing is left to review on this claim."; decided = bool(notices or b["denials"]); first = max(min(came[0], got), 0) if came else 0; later = max(got - first, 0)
        review = d.dialog("look", "Review the balance", look_form(f"/revenue/settlement/{claim}/review", people, today, rev and rev["who"], saw=token)) if can and not done else ""
        close = d.dialog("close", f"Close {dollars(left)}", d.form(f"/revenue/settlement/{claim}/close", d.say("why", "Why it won't be paid", options=CLOSE, need=True), d.say("words", "What you found", rows=3, need=True), d.note("Closing doesn't erase it", f"The first balance, {dollars(exp)}, and every payment stay in the history with your name on this.", "warn"), save=f"Close {dollars(left)}", saw=token)) if boss and left > 0 and decided else ""
        took = took_form(claim, got) if boss and got > 0 else ""
        batch_ = notices[-1] and f"{notices[-1]['paid']}-{notices[-1]['payer_id']}" if notices else None; contract = k.url("RV04", group=b["payer_id"])
        acts = [d.btn("View contract", contract) if contract else "", d.btn("Payment notice", k.url("RV08", batch=batch_)) if batch_ and k.may_open("RV08") else d.btn("Payment notice", off="Nothing has been paid yet" if not notices else "Finance keeps the payment notices beside the bank"), d.btn("Review balance", tone="primary", open="look") if review else d.btn("Review balance", tone="primary", off=done or "Your job can read this and not change it")]
        rows = [[what, ("+" if change > 0 else "") + dollars(change), dollars(cash), dollars(open_), proof] for what, change, cash, open_, proof in story(b, notices, work, banked)]
        cash_ = ("Matched cash", dollars(matched), "Nothing has been paid yet" if not notices else many(len({r["paid"] for r in notices if r["paid_cents"] > 0}), "deposit") + f", {short_day(notices[0]['paid'])}" if matched == got else f"The bank doesn't agree on {dollars(abs(got - matched))}", "mint" if got and matched == got else "warn") if finance() else ("Paid", dollars(got), "By the payment notices. Finance has the bank's side", "mint" if got else "")
        under = f"Next look {short_day(rev['next'])}" if rev and left else "Closed with a reason" if closed and not left else STAGE.get(b["stage"], (b["stage"], ""))[0] if left else "Nothing is left"
        side = d.panel("Balance review", d.stack(d.sub(rev["who_name"], f"Looks again {nice_day(rev['next'])}") if rev and left else d.sub("Nobody has to look" if not left else "Nobody has taken it yet", f"{biller['name']}, {low(biller['role'])}, has the claim" if biller else ""), d.note("What to look at", rev["note"]) if rev and left else "",
            el("div", d.row("Taken back by the plan", dollars(back) if back else "None"), d.row("Patient's share", "None on file")), d.note(title, words_, tone),
            d.flex(d.btn(*go) if go and go[1] else "", d.btn("Close the balance", open="close") if close else d.btn("Close the balance", off=done or "The plan hasn't paid or denied it yet") if boss else "", d.btn("The plan took money back", open="took") if took else "")))
        parts = [(first, "cyan"), (later, "mint"), (shut, "mute"), (max(left, 0), "warn")]
        return k.desk("RV07", j(d.stats(("Net expected", dollars(exp), j(d.link(claim, u) if (u := k.url("RV05", claim=claim)) else claim, f" · {b['payer']}"), "cyan"), cash_, ("Open balance", dollars(left), under, "warn" if left else "mint"), ("Cash per $100", dollars(share(got, exp, 10000)), "On this claim alone", "cyan")),
            d.panel("Settlement position", d.stack(track(parts, 20), d.wrap("mn-legend", d.dot(f"Paid {dollars(first)}", "cyan"), d.dot(f"Paid later {dollars(later)}", "mint") if later else "", d.dot(f"Closed {dollars(shut)}", "muted") if shut else "", d.dot(f"Open {dollars(left)}", "warn"))), d.tag(f"{dollars(abs(got - matched))} isn't matched", "warn") if got != matched else d.tag(f"{percent(got, exp)} {'matched' if finance() else 'paid'}", "mint" if got else "mute")),
            d.cols(1.8, 1, d.flush(f"{claim} / What happened", table("events", ["Event", "Change", "Cash", "Open", "Proof"], rows, empty=f"Nothing yet. All {dollars(exp)} is open.")), side)), actions=acts, dialogs=[x for x in (review, close, took) if x], ctx=dict(claimId=claim))

    @k.change("/revenue/settlement/<claim>/review", writes="claim-work")
    def review_balance(claim):
        k.fresh()
        with k.seen() as c:
            lock(c, "claim " + claim); b, notices, work, _ = whole(c, claim)
            if not b: return k.refuse("A claim's payments", None, 404)
            if not b["open_cents"]: return k.back("Nothing is left to review on this claim.", to=k.url("RV07", claim=claim))
            if request.form.get("saw") != saw(b, work, notices): return k.back("Somebody changed this while you had it open. Look again before you save.", again=True, to=k.url("RV07", claim=claim))
            x, no = looker(c)
            if no: return k.back(no, again=True, to=k.url("RV07", claim=claim))
            store.put(c, "claim-work", store.new_key("claimstep"), me(c, "review", work, claim_id=claim, open_cents=b["open_cents"], **x), b["patient"], b["branch"], why="Who looks at a balance"); k.note(c, "changed", "Who looks at a balance", b["patient"], claim=claim)
        return k.back(f"Saved. {x['who_name'].split(',')[0]} looks at it {short_day(x['next'])}.", to=k.url("RV07", claim=claim))

    @k.change("/revenue/settlement/<claim>/close", writes=["claim-work", "money-work"])
    def close_balance(claim):
        k.fresh(); f = request.form
        with k.seen() as c:
            lock(c, "claim " + claim); b, notices, work, _ = whole(c, claim)
            if not b: return k.refuse("A claim's payments", None, 404)
            left = b["open_cents"]
            if left <= 0: return k.back("Nothing is open on this claim.", to=k.url("RV07", claim=claim))
            if f.get("saw") != saw(b, work, notices): return k.back("Somebody changed this while you had it open. Look again before you close it.", again=True, to=k.url("RV07", claim=claim))
            if not (notices or b["denials"]): return k.back("The plan hasn't paid or denied it yet, so it stays open.", to=k.url("RV07", claim=claim))
            if f.get("why") not in CLOSE or not said(): return k.back("Say why it won't be paid and what you found.", again=True, to=k.url("RV07", claim=claim))
            store.put(c, "claim-work", store.new_key("claimstep"), me(c, "closed", work, claim_id=claim, amount_cents=left, why=f["why"], note=f"{f['why']}. {said()}"), b["patient"], b["branch"], why="Closed a balance"); k.note(c, "changed", "Closed a balance", b["patient"], claim=claim, cents=left)
        return k.back(f"Closed {dollars(left)}. The first balance and every payment are still in the history.", to=k.url("RV07", claim=claim))

    # ---- RV08, one day's payments from one plan against the bank

    def pieces(c, key, x):
        at, payer = x["date"], x["payer_id"]; rows = [r["body"] | {"key": r["key"]} for r in store.find(c, "remittances", payer_id=payer, paid=at)]; rows.sort(key=lambda r: (r["paid_cents"] < 0, r["claim_id"]))
        return rows, [r["body"] | {"key": r["key"]} for r in store.find(c, "bank-deposits", payer_id=payer) if r["body"].get("notice", f"{r['body']['date']}-{payer}") == key]
    def find_batch(c, ctx):
        k.fresh(whole=True); claim = ctx.get("claimId") or ctx.get("claim")
        r = claim and c.execute("select body->>'paid' || '-' || (body->>'payer_id') key from record where source = 'remittances' and body->>'claim_id' = %s order by body->>'paid' desc limit 1", (claim,)).fetchone() or c.execute("select record_key key from worked_out where source = 'deposit-match' order by body->>'state' = 'matched', body->>'date' desc, record_key limit 1").fetchone()
        return r and dict(batch=r["key"])

    @k.screen("RV08", needs=["bank-deposits", "remittances"], path="/revenue/remittances/<batch>", find=find_batch)
    def remittance(batch):
        k.fresh(whole=True)
        with k.seen() as c:
            x = find_one(c, batch)
            if not x: return k.refuse("A payment notice", None, 404)
            now = k.now(c); notices, banks = pieces(c, batch, x); pairs = ties(c); m = x["date"][:7]; books = next((p for p in pairs if p.get("month") == m and p["left"] == "The bank"), None); rev = next(iter(reversed(written(c, "money-work", batch=batch, step="review"))), None); people = crew(c)
            wait = [r["body"] | {"key": r["key"]} for r in store.worked(c, "deposit-match") if r["body"]["state"] in ("no deposit yet", "off") and r["body"]["payer_id"] == x["payer_id"] and r["key"] != batch and r["body"]["told_cents"] > 0] if x["state"] == "no payment notice" else []; k.note(c, "read", "A payment notice and the bank", None, batch=batch)
        lines, t = journal([(r["claim_id"], r["paid_cents"]) for r in notices], [(r["amount_cents"], f"Bank, {short_day(r['date'])}") for r in banks]); dr, cr = balance(lines); paid = [r for r in notices if r["paid_cents"] > 0]; full = sum(r["paid_cents"] == r["expected_cents"] for r in paid); off = x["off_cents"]; ok = x["state"] == "matched"; rid = next((r["reversal"] for r in notices if r.get("reversal")), None)
        show = lines if len(paid) <= 6 else [lines[0]] + lines[1:5] + [(j("Receivable, ", d.btn(f"{len(paid) - 4} more claims", open="each")), 0, sum(r["paid_cents"] for r in paid[4:]), "Payment notice")] + lines[1 + len(paid):]
        jrows = [[a, dollars(b_) if b_ else "–", dollars(c_) if c_ else "–", s] for a, b_, c_, s in show] + [d.R("Both sides", dollars(dr), dollars(cr), d.tag("Equal", "mint") if dr == cr else d.tag(f"Off by {dollars(abs(dr - cr))}", "red"))]
        good = sum(p["ties"] for p in pairs); claim_link = lambda i: d.link(i, u) if (u := k.url("RV07", claim=i)) else i
        each = d.dialog("each", "Where each dollar went", table("allocations", ["Claim", "Expected", "Paid", "Difference"], [[claim_link(r["claim_id"]), dollars(r["expected_cents"]) if r["paid_cents"] > 0 else "–", dollars(r["paid_cents"]), dollars(r["paid_cents"] - r["expected_cents"]) if r["paid_cents"] > 0 and r["paid_cents"] != r["expected_cents"] else r["note"] if r["paid_cents"] < 0 else "None"] for r in notices], empty="No claim is on a payment notice for this deposit."), d.wrap("", d.row("Everything on the notice", el("b", dollars(x["told_cents"]))), style="padding:14px 4px 0"))
        receipt = d.dialog("receipt", "What the bank says", d.stack(d.stack(*[d.panel(dollars(r["amount_cents"]), d.rows([("Day", nice_day(r["date"])), ("From" if r["amount_cents"] > 0 else "To", x["payer"]), ("Our number for it", r["key"]), ("How FAITH knows", f"{r['name']} wrote it down" if r.get("name") else "The bank's own list")])) for r in banks]) if banks else d.txt("The bank shows nothing for this one yet."), d.note("A stand-in", "FAITH isn't connected to the bank. It reads the made-up agency's list of deposits.", "violet")))
        look = d.dialog("look", "Have someone look", look_form(f"/revenue/remittances/{batch}/review", people, now.date().isoformat(), rev and rev["who"])) if not ok and not rid and k.may_write("money-work") else ""
        match = d.dialog("match", f"Match {dollars(x['bank_cents'])} to a payment notice", d.form(f"/revenue/remittances/{batch}/match", d.say("notice", "Which notice is it for?", options=[(w["key"], f"{short_day(w['date'])}, {dollars(w['told_cents'])}, {many(len(w['claims']), 'claim')}") for w in wait], need=True), d.txt("The deposit keeps its own day and amount. Only the notice it belongs to changes."), save="Match it")) if wait and k.may_write("money-work") else ""
        says = "" if ok and x["bank_cents"] is not None else d.note("No deposit expected", "The plan took back as much as it paid on this notice, so nothing moves at the bank.") if ok else d.note(f"{dollars(abs(off))} doesn't match", {"no deposit yet": "The plan's notice says it paid this. The bank doesn't have it yet." if x["told_cents"] > 0 else "The plan said it's taking this back. The bank hasn't taken it yet.", "no payment notice": "The bank has this money and no notice says which claims it's for. Match it before anybody applies it to a balance.", "off": "The notice and the bank don't agree. " + ("The bank has more." if off > 0 else "The bank has less.")}[x["state"]] + (f" {rev['who_name'].split(',')[0]} looks at it {short_day(rev['next'])}: {rev['note'].rstrip('.')}." if rev else ""), "warn")
        do_ = d.flex(d.btn("Open the reversal", k.url("RV09", reversal=rid)) if rid else "", d.btn("Match it to a notice", tone="primary", open="match") if match else d.btn("Match it to a notice", off="No notice from this plan is waiting for money") if x["state"] == "no payment notice" else "", d.btn("Have someone look", open="look") if look else "") if not ok or rid else ""
        checks = d.panel("Allocation checks", d.rows([("Plan on the notice and at the bank", d.tag("Matched", "mint") if banks and notices else d.tag("One side only", "warn")), ("Notice and bank, to the cent", d.tag("Matched", "mint") if ok else d.tag(f"Off by {dollars(abs(off))}", "red")), ("Claims paid in full", f"{full} of {len(paid)}" if paid else "None on it"), ("Taken back by the plan", dollars(t["back"]) if t["back"] else "None"), (f"The books for {date.fromisoformat(m + '-01'):%B}", "Not closed yet" if not books else d.tag("Tie", "mint") if books["ties"] else d.tag(f"Off by {dollars(abs(books['off_cents']))}", "red")), ("Money with no claim", dollars(t["loose"]))]))
        total = d.panel("Do the totals agree?", d.stack(banner("Claims, payment notices, the bank and the books", f"{good} of {len(pairs)}", "Pairs that agree to the cent", "mint" if good == len(pairs) else "warn"), el("div", *[d.row(p["short"], d.tag("Ties", "mint") if p["ties"] else d.tag(f"Off by {dollars(abs(p['off_cents']))}", "red")) for p in pairs if not p.get("month")]), d.note("Every month has its own two", "What was earned against the books, and what came in against the books."), d.flex(d.btn("See every pair", k.url("RVT")))))
        three = d.grid(3, banner("Claims paid", dollars(t["paid"]), many(len(paid), "claim"), "cyan"), banner("Taken back", dollars(-t["back"]), "None on this notice" if not t["back"] else many(len(notices) - len(paid), "claim"), "warn" if t["back"] else "muted"), banner("The bank", dollars(x["bank_cents"] or 0), " and ".join(dict.fromkeys(("Came in " if r["amount_cents"] > 0 else "Went out ") + short_day(r["date"]) for r in banks)) or "Nothing yet", "mint" if ok else "warn"))
        return k.desk("RV08", d.cols(1.6, 1, j(d.panel(f"{x['payer']} / {nice_day(x['date'])}", d.stack(three, track([(max(t["paid"] - t["back"] - max(t["way"], 0), 0), "mint"), (min(t["back"], t["paid"]), "warn"), (max(t["way"], 0), "red")]), d.row("The bank, plus what was taken back", el("b", dollars((x["bank_cents"] or 0) + t["back"]), cls="num " + ("mint" if ok else "warn"))), says, do_), d.tag(*TIES[x["state"]])), d.flush("Journal detail", table("entries", ["Account", "Debit", "Credit", "Source"], jrows), d.u("Worked out from these records"))), j(checks, total)),
            actions=[d.btn("All batches", f"/revenue/totals?month={m}#batches"), d.btn("Bank receipt", open="receipt"), d.btn("Inspect allocations", tone="primary", open="each")], dialogs=[y for y in (each, receipt, look, match) if y], ctx=dict(claimId=notices[0]["claim_id"]) if len(notices) == 1 else None)
    find_one = batch

    @k.change("/revenue/remittances/<batch>/review", writes="money-work")
    def review_batch(batch):
        k.fresh(whole=True)
        with k.seen() as c:
            x = find_one(c, batch)
            if not x: return k.refuse("A payment notice", None, 404)
            if x["state"] == "matched": return k.back("It matches now, so nobody has to look.", to=k.url("RV08", batch=batch))
            y, no = looker(c)
            if no: return k.back(no, again=True, to=k.url("RV08", batch=batch))
            store.put(c, "money-work", store.new_key("moneystep"), me(c, "review", batch=batch, off_cents=x["off_cents"], **y), why="Who looks at a deposit"); k.note(c, "changed", "Who looks at a deposit", None, batch=batch)
        return k.back(f"Saved. {y['who_name'].split(',')[0]} looks at it {short_day(y['next'])}.", to=k.url("RV08", batch=batch))

    @k.change("/revenue/remittances/<batch>/match", writes=["money-work", "bank-deposits"])
    def match_deposit(batch):
        k.fresh(whole=True)
        with k.seen() as c:
            lock(c, "bank " + batch); x, y = find_one(c, batch), find_one(c, request.form.get("notice", ""))
            if not x: return k.refuse("A deposit", None, 404)
            banks = pieces(c, batch, x)[1]
            if x["state"] != "no payment notice" or not banks: return k.back("Somebody already matched this one.", to=k.url("RV08", batch=batch))
            if not y or y["payer_id"] != x["payer_id"] or y["state"] == "matched": return k.back("Pick a notice from this plan that's still waiting for money.", again=True, to=k.url("RV08", batch=batch))
            to = request.form["notice"]
            for r in banks: store.put(c, "bank-deposits", r["key"], dict(notice=to), why="Matched a deposit to its notice")
            store.put(c, "money-work", store.new_key("moneystep"), me(c, "match", batch=to, was=batch, amount_cents=x["bank_cents"]), why="Matched a deposit to its notice"); k.note(c, "changed", "Matched a deposit to its notice", None, batch=to)
        return k.back(f"Matched to the notice of {short_day(y['date'])}.", to=k.url("RV08", batch=to))

    # ---- Every pair of totals

    SHORT = {"paid": "Claims and payment notices", "bank": "Payment notices and the bank", "open": "Open balances and what's unpaid"}
    def ties(c):
        """The engine's pairs, and one more: what's open on the claims has to be what was earned, less what was paid and what a person closed."""
        l = [r["body"] | {"id": r["key"], "short": SHORT.get(r["key"], "")} for r in store.worked(c, "money-tie")]; n = c.execute("select coalesce(sum((body->>'open_cents')::bigint), 0)::bigint open, count(*) n from worked_out where source = 'claim-check'").fetchone(); e = c.execute("select coalesce(sum((body->>'expected_cents')::bigint), 0)::bigint n from record where source = 'claims'").fetchone()["n"]; p = c.execute("select coalesce(sum((body->>'paid_cents')::bigint), 0)::bigint n from record where source = 'remittances'").fetchone()["n"]; shut = c.execute("select coalesce(sum((body->>'amount_cents')::bigint), 0)::bigint n from record where source = 'claim-work' and body->>'step' = 'closed'").fetchone()["n"]
        l.append(dict(id="open", name="What's open, and what was earned less what was paid or closed", short=SHORT["open"], left="The open balances", right="Earned less paid", left_cents=n["open"], right_cents=e - p - shut, off_cents=n["open"] - (e - p - shut), ties=n["open"] == e - p - shut))
        return sorted(l, key=lambda x: (0, ["paid", "bank", "open"].index(x["id"])) if not x.get("month") else (1, -int(x["month"].replace("-", "")), x["left"] == "The bank"))

    @new("RVT", "/revenue/totals", "Do the totals agree?", ["money-tie", "bank-deposits"], "Finance lead", "Every pair of totals that has to agree, counted from its own records, month by month.", "FAITH reads the bank and the books and never changes them. A difference shows to the cent, with what makes it.")
    def totals():
        k.fresh(whole=True)
        with k.seen() as c:
            now = k.now(c); pairs = ties(c); deps = [r["body"] | {"key": r["key"]} for r in store.worked(c, "deposit-match")]; mine = [r["body"] for r in store.find(c, "bank-deposits") if r["body"].get("reversal")]; so_far = c.execute("select coalesce(sum((body->>'amount_cents')::bigint), 0)::bigint n from record where source = 'bank-deposits' and body->>'date' like %s", (f"{now:%Y-%m}%",)).fetchone()["n"]; k.note(c, "read", "Do the totals agree")
        months = sorted({x["date"][:7] for x in deps}, reverse=True); m = request.args.get("month"); m = m if m in months else months[0] if months else None; pick = sorted((x for x in deps if x["date"][:7] == m), key=lambda x: (x["state"] != "matched", x["date"], x["key"]), reverse=True); by = {p["id"]: p for p in pairs}; wrong = [p for p in pairs if not p["ties"]]; odd = [x for x in deps if x["state"] != "matched"]
        def why(p):
            if p["id"] == "bank": return [d.row(d.link(f"{x['payer']}, {short_day(x['date'])}", k.url("RV08", batch=x["key"])), f"{TIES[x['state']][0]}, {dollars(abs(x['off_cents']))}") for x in odd[:12]]
            n = sum(x["amount_cents"] for x in mine if x["date"][:7] == p.get("month"))
            if p["left"] == "The bank" and n: return [d.row("Written down here, and not in the books", dollars(n)), d.txt("FAITH reads the books and can't change them. Post it there, and the next read shows it.")]
            return [d.txt("Nothing on file explains it yet. Somebody has to look.")]
        rows = [[d.sub(p["name"], month(p["month"]) if p.get("month") else "Everything so far"), d.sub(dollars(p["left_cents"]), p["left"]), d.sub(dollars(p["right_cents"]), p["right"]), d.tag("Ties", "mint") if p["ties"] else d.tag(f"Off by {dollars(abs(p['off_cents']))}", "red")] for p in pairs]
        side = j(*[d.panel(f"Why {lower(p['name'])} {'are' if p['id'] in ('bank', 'open') else 'is'} off", d.stack(*why(p)), month(p["month"]) if p.get("month") else "") for p in wrong] or [d.panel("Nothing is off", d.stack(d.txt("Each total is counted from its own records, and both sides come to the same cent."), d.note("What this proves", "Every dollar on a claim is on a payment notice, every notice is at the bank, and each closed month in the books says the same.", "mint")))], d.panel(f"{now:%B} isn't closed", d.stack(d.rows([("At the bank so far", dollars(so_far))]), d.txt("The books for a month arrive on its last day. Until then there's nothing to hold this against."))))
        list_ = [d.R(short_day(x["date"]), x["payer"], str(len(x["claims"])), dollars(x["told_cents"]), dollars(x["bank_cents"]) if x["bank_cents"] is not None else "–", d.tag(*TIES[x["state"]]), href=k.url("RV08", batch=x["key"])) for x in pick]
        pickm = el("select", *[el("option", month(x), value=f"/revenue/totals?month={x}#batches", selected=x == m) for x in months], cls="say", data_go=True, aria_label="Which month") if months else ""
        return k.desk("RVT", j(d.stats(("Pairs that agree", f"{len(pairs) - len(wrong)} of {len(pairs)}", "To the cent", "mint" if not wrong else "red"), ("Paid on the claims", dollars(by["paid"]["left_cents"]), "Counted claim by claim", "cyan"), ("Payment notices", dollars(by["paid"]["right_cents"]), "Counted notice by notice", "cyan"), ("At the bank", dollars(by["bank"]["right_cents"]), many(sum(x["bank_cents"] is not None for x in deps), "deposit"), "mint" if by["bank"]["ties"] else "warn")),
            d.cols(1.9, 1, d.flush("Every pair, month by month", table("pairs", ["What has to agree", "One side", "The other side", ""], rows)), side), d.wrap("", d.flush("Payment notices and deposits", table("batches-list", ["Day", "Plan", "Claims", "The notices", "The bank", ""], list_, empty="No payments yet."), pickm), id="batches")), actions=[d.btn("Open balances by age", k.url("RV12"), "primary")])

    # ---- RV09, money a payer takes back

    def took_form(claim=None, most=None, on="none"):
        return d.dialog("took", "Record a reversal", d.form("/revenue/reversals/record", d.say("claim", "Claim number", value=claim or "", need=True, readonly=bool(claim), placeholder="MU-0022-C01"), d.grid(2, d.say("amount", "How much they're taking back", value="", need=True, inputmode="decimal", placeholder="400.00", hint=f"They paid {dollars(most)}." if most else None), d.say("dated", "Date on their letter", "date", need=True)), d.say("why", "Why they say so", options=WHY, need=True),
            d.say("words", "Their own words", rows=2, need=True), d.grid(2, d.say("bank", "Did the bank already take it?", options=[("no", "Not yet"), ("yes", "Yes")]), d.say("bank_day", "If it did, on what day", "date")), d.txt("Nothing moves yet. A different person has to release it."), save="Record it", on=claim and "claim" or on))
    class Back:
        """One reversal, and everything people did about it, in the order they did it."""
        def __init__(self, c, key):
            r = next(iter(written(c, "money-work", step="reversal", reversal=key)), None); self.key, self.r = key, r
            if not r: return
            self.hands = {r["by"], store.history(c, "money-work", key)[0]["typed_by"]}          # who recorded it, and who was really typing when Cody works as somebody else
            self.steps = [w for w in written(c, "money-work", reversal=key) if w["step"] != "reversal"]; self.of = lambda *s: [w for w in self.steps if w["step"] in s]; last = lambda *s: (self.of(*s) or [None])[-1]
            self.yes, self.no, self.hold = last("reversal yes"), last("reversal no"), last("hold"); self.moved = self.of("match", "refund"); self.taken = sum(w["amount_cents"] for w in self.moved); self.owed = max(r["amount_cents"] - self.taken, 0) if self.yes else 0; self.over = max(self.taken - r["amount_cents"], 0) if self.yes else 0
            after = [w["step"] for w in self.steps]; self.frozen = self.over > 0 and "review" not in after[max(i for i, s in enumerate(after) if s in ("match", "refund")):]          # until somebody looks at the newest collection
            self.state = "turned down" if self.no else "waiting for a release" if not self.yes else "collected twice" if self.frozen else "the bank hasn't taken it yet" if self.owed else "the plan has extra" if self.over else "done"
    def same_hands(x): return not x.hands.isdisjoint((g.me["person_id"], g.me["signed_in"]))
    def every(c): return [Back(c, w["reversal"]) for w in reversed(written(c, "money-work", step="reversal"))]
    def stopped(l, payer): return next((x for x in l if x.r["payer_id"] == payer and x.frozen), None)
    def entry(r, bank): return [(f"Receivable, {r['claim_id']}", r["amount_cents"], 0, "Money taken back"), ("Cash" if bank else "Owed back to the plan", 0, r["amount_cents"], "Money taken back")]
    def effect(c, r, b):
        """Before and after, for this claim, every other claim, what we owe the plan and the bank."""
        n = r["amount_cents"]; rest = c.execute("select count(*) n, coalesce(sum((body->>'open_cents')::bigint), 0)::bigint cents from worked_out where source = 'claim-check' and record_key <> %s", (r["claim_id"],)).fetchone(); bank = c.execute("select coalesce(sum((body->>'amount_cents')::bigint), 0)::bigint n from record where source = 'bank-deposits' and body->>'payer_id' = %s", (r["payer_id"],)).fetchone()["n"]; took = r["bank"] == "yes"
        return [["This claim, still owed to us", b["open_cents"], b["open_cents"] + n, "Opens again"], [f"The other {many(rest['n'], 'claim')}", rest["cents"], rest["cents"], "Unchanged"], ["Owed back to the plan", 0, 0 if took else n, "The bank already took it" if took else "Until the bank takes it"], [f"The bank, from {r['payer']}", bank, bank - n if took else bank, f"Taken {short_day(r['bank_day'])}" if took else "No change yet"]]
    TONE = {"turned down": "mute", "waiting for a release": "violet", "collected twice": "red", "the bank hasn't taken it yet": "warn", "the plan has extra": "warn", "done": "mint"}
    def find_back(c, ctx):
        l = every(c); claim = ctx.get("claimId"); x = next((x for x in l if claim and x.r["claim_id"] == claim), None) or next((x for x in l if x.state in ("waiting for a release", "collected twice", "the plan has extra")), None) or (l[0] if l else None); return dict(reversal=x.key if x else "none")

    @k.screen("RV09", needs=["bank-deposits", "money-work"], path="/revenue/reversals/<reversal>", find=find_back)
    def reversal(reversal):
        k.fresh()
        with k.seen() as c:
            now = k.now(c); today = now.date().isoformat(); l = every(c); x = next((y for y in l if y.key == reversal), None)
            if not x and reversal != "none": return k.refuse("A reversal", None, 404)
            people = crew(c); can = k.may_write("money-work"); k.note(c, "read", "Money a plan took back", None, reversal=reversal); r = x and x.r; b = x and one(c, r["claim_id"]); lines = x and (x.yes["effect"] if x.yes else effect(c, r, b) if b else []); stop = x and stopped(l, r["payer_id"])
        new_ = took_form(on=reversal) if can else ""; rec = lambda tone="": d.btn("Record a reversal", tone=tone, open="took") if new_ else ""
        listing = d.flush("Every reversal on file", table("reversals", ["Claim", "Plan", "Amount", "Recorded", "Where it stands"], [d.R(y.r["claim_id"], y.r["payer"], dollars(y.r["amount_cents"]), f"{short_day(y.r['at'])}, {y.r['name']}", d.tag(y.state.capitalize(), TONE[y.state]), href=k.url("RV09", reversal=y.key), on=y is x) for y in l]), many(len(l), "reversal")) if len(l) > (1 if x else 0) else ""
        if not x:
            return k.desk("RV09", j(d.cols(1.25, 1, j(d.flush("What a reversal would change", table("effect", ["What", "Before", "Proposed", "Effect"], [], empty="No plan has taken money back, so there's nothing to change."), d.tag("None on file")), d.panel("The entry for the books", d.txt("When a plan takes money back, the entry that opens the balance again shows here before anybody releases it, with both sides added up."))),
                j(d.panel("Before it's posted", d.rows([("The payment it undoes", "None on file"), ("The plan's letter", "None on file"), ("The bank", "Nothing taken"), ("Release by a second person", "Nothing to release")])), d.panel("Collected twice?", d.stack(d.sub("Nothing has been collected twice", "FAITH watches each reversal for a second taking of the same money."), d.note("Record what the plan sends you", "Only a person can say a plan took money back. FAITH isn't connected to any plan or bank.", "violet"))))), listing), actions=[rec("primary")], dialogs=[new_] if new_ else [])
        n = r["amount_cents"]; bank = r["bank"] == "yes"; ent = x.yes["entry"] if x.yes else entry(r, bank); dr, cr = balance(ent); mine = same_hands(x); amount = dollars(n)
        release = d.dialog("release", f"Release {amount}", d.stack(d.txt(f"{r['name']} recorded this. Releasing it opens {amount} on {r['claim_id']} again and changes nothing on any other claim."), table("effect2", ["What", "Before", "After", "Effect"], [[a, dollars(p), dollars(q), e] for a, p, q, e in lines]), d.form(f"/revenue/reversals/{reversal}/release", d.note("A stand-in", "The entry gets a made-up number. Nothing goes to your accounting system, the plan or the bank.", "violet"), save=f"Release {amount}"))) if can and x.state == "waiting for a release" and not mine and b else ""
        turn = d.dialog("turn", "Turn it down", d.form(f"/revenue/reversals/{reversal}/no", d.say("words", "Why it shouldn't be posted", rows=3, need=True), save="Turn it down")) if can and x.state == "waiting for a release" else ""
        moved = d.dialog("moved", "What the bank did", d.form(f"/revenue/reversals/{reversal}/bank", d.say("how", "What happened", options=list(BANK.items()), need=True), d.grid(2, d.say("amount", "How much", value=f"{x.owed / 100:.2f}" if x.owed else "", need=True, inputmode="decimal"), d.say("on", "On what day", "date", today, need=True, max=today)), d.txt("FAITH isn't connected to the bank. Copy it from the bank's own page."), save="Write it down", saw=len(x.steps))) if can and x.yes else ""
        refund = d.dialog("refund", "Write down a refund", d.form(f"/revenue/reversals/{reversal}/refund", d.say("amount", "How much we sent back", value=f"{x.owed / 100:.2f}", need=True, inputmode="decimal"), d.say("words", "How it went and its number", need=True), d.note("Don't send it twice", "If the plan also takes this out of a later payment, it has collected twice. FAITH stops the next refund until somebody looks.", "warn"), save="Write it down", saw=len(x.steps))) if can and x.owed and not stop else ""
        invest = d.dialog("invest", "Who looks into it", look_form(f"/revenue/reversals/{reversal}/hold", people, today, x.hold and x.hold["who"], save="Give it to them")) if can and x.frozen else ""; found = d.dialog("found", "What you found", d.form(f"/revenue/reversals/{reversal}/looked", d.say("words", "What happened, and who sends the extra back", rows=3, need=True), save="Save and let refunds go again", saw=len(x.steps))) if can and x.frozen else ""; looked = next((w for w in reversed(x.steps) if w["step"] == "review"), None)
        top = d.flush(f"{r['claim_id']} / {r['payer']}", table("effect", ["What", "Before", "Proposed" if not x.yes else "After", "Effect"], [[a, dollars(p), dollars(q), e] for a, p, q, e in lines], empty="The claim isn't there any more."), d.tag({"waiting for a release": "Preview"}.get(x.state, x.state.capitalize()), TONE[x.state]))
        book = d.panel("The entry for the books", d.stack(d.grid(2, d.field("Debit", f"{ent[0][0]} / {dollars(ent[0][1])}"), d.field("Credit", f"{ent[1][0]} / {dollars(ent[1][2])}")), d.field("Reason", f"{r['why']}. {r['note']}"), *([d.field("Then, at the bank", ". ".join(f"{'We sent back' if w['step'] == 'refund' else 'The plan took' if w['amount_cents'] > 0 else 'The plan sent back'} {dollars(abs(w['amount_cents']))} on {short_day(w['on'])}" for w in x.moved))] if x.moved else []), d.row("Both sides", d.tag(f"{dollars(abs(dr - cr))} difference", "mint" if dr == cr else "red"))))
        paid_at = k.url("RV08", batch=r["batch"]); here = k.url("RV08", batch=x.yes["batch"]) if x.yes else None
        controls = d.panel("Before it's posted" if not x.yes else "How it was posted", d.stack(el("div", d.row("The payment it undoes", d.link(f"Payment notice, {short_day(r['batch'][:10])}", paid_at)), d.row("The plan's letter", f"Dated {short_day(r['dated'])}"), d.row("Recorded by", f"{r['name']}, {short_day(r['at'])}"), d.row("The bank", d.tag(f"{dollars(x.taken)} went back", "red" if x.frozen else "warn") if x.over else d.tag("All of it went back" if x.of("refund") else "Took all of it", "mint") if x.yes and not x.owed or bank and not x.yes else d.tag(f"Hasn't taken {dollars(x.owed or n)}", "warn" if x.yes else "mute")),
            d.row("Release by a second person", f"{x.yes['name']}, {short_day(x.yes['at'])}" if x.yes else f"No, {x.no['name']}" if x.no else d.tag("Waiting", "warn")), d.row("Number in the books", x.yes["receipt"] if x.yes else d.tag("None" if x.no else "After the release"))), d.note("Turned down", x.no["note"], "warn") if x.no else "", d.note("You can't release this one", "You recorded it, so somebody else has to look at it and release it.", "warn") if mine and x.state == "waiting for a release" and can else "",
            d.flex(d.btn("The bank moved money", tone="primary" if x.owed else "", open="moved") if moved else "", (d.btn("We sent a refund", open="refund") if refund else d.btn("We sent a refund", off=f"Refunds to {r['payer']} are stopped until somebody looks into the second collection" if stop else "Nothing is owed back")) if x.yes and can else "", d.btn("Turn it down", open="turn") if turn else "", d.btn("See it beside the bank", here) if here else "")))
        watch = d.panel("Collected twice?", d.stack(d.sub(f"{amount} to give back" if x.yes else f"{amount} would be owed back", f"{dollars(x.taken)} has gone back so far" if x.yes else "Nothing has gone back yet"), d.note(f"{dollars(x.over)} too much went back", "The same money went back more than once. Every payment stays on file. " + (f"No more refunds go to {r['payer']} until somebody looks into it." if x.frozen else f"{looked['name']} looked into it: {looked['note']}"), "red" if x.frozen else "warn") if x.over else d.note("Collected once", "FAITH stops refunds to this plan if the same money goes back twice.", "mint") if x.yes and not x.owed else d.note("Nothing has been collected twice", "FAITH stops refunds to this plan if it is."),
            d.row("Who's looking into it", x.hold["who_name"].split(",")[0] + f", by {short_day(x.hold['next'])}" if x.hold else "Nobody yet") if x.over else "", d.flex(d.btn("Pick who looks", open="invest"), d.btn("Say what you found", tone="primary", open="found")) if invest else ""))
        main = d.btn(f"Release {amount}", tone="primary", open="release") if release else d.btn("Release it", tone="primary", off={"waiting for a release": "You recorded it, so somebody else releases it" if mine else "Your job can read this and not release it", "turned down": "It was turned down"}.get(x.state, "It's already released"))
        return k.desk("RV09", j(d.cols(1.25, 1, j(top, book), j(controls, watch)), listing), actions=[d.btn("Original posting", paid_at), rec(), main], dialogs=[y for y in (new_, release, turn, moved, refund, invest, found) if y], ctx=dict(claimId=r["claim_id"]))

    @k.change("/revenue/reversals/record", writes="money-work")
    def record_reversal():
        f = request.form; form_page = lambda: k.url("RV07", claim=claim) if f.get("on") == "claim" else k.url("RV09", reversal=f["on"] if re.fullmatch(r"[\w-]+", f.get("on", "")) else "none")          # the page the form was on
        claim = f.get("claim", "").strip().upper(); n = cents(f.get("amount")); dated = a_day(f.get("dated")); bank = f.get("bank") == "yes"; bank_day = a_day(f.get("bank_day")); k.fresh()
        with k.seen() as c:
            lock(c, "claim " + claim); b = one(c, claim); today = k.now(c).date()
            if not b: return k.back("There's no claim with that number.", box="claim", to=form_page())
            pays = sorted((r["body"] for r in store.find(c, "remittances", claim_id=claim) if r["body"]["paid_cents"] > 0), key=lambda r: r["paid"]); got = b["paid_cents"] or 0
            if not pays: return k.back("Nothing was ever paid on that claim, so there's nothing to take back.", again=True, to=form_page())
            wait = next((x for x in every(c) if x.r["claim_id"] == claim and x.state == "waiting for a release"), None)
            if wait: return k.back("One is already waiting for a release on this claim.", to=k.url("RV09", reversal=wait.key))
            if not n: return k.back("Write the amount in dollars and cents, like 400.00.", box="amount", to=form_page())
            if n > got: return k.back(f"The plan has {dollars(got)} left on this claim to take back. If the bank shows a second taking, write it on the first reversal.", box="amount", to=form_page())
            if not dated or dated > today or bank and (not bank_day or bank_day > today): return k.back("Use a date that isn't after today, and say what day the bank took it if it did.", again=True, to=form_page())
            if f.get("why") not in WHY or not said(): return k.back("Say why the plan is taking it back.", box="why", to=form_page())
            key = store.new_key("reversal"); store.put(c, "money-work", key, me(c, "reversal", reversal=key, claim_id=claim, patient_of=b["patient"], payer_id=b["payer_id"], payer=b["payer"], batch=f"{pays[-1]['paid']}-{pays[-1]['payer_id']}", amount_cents=n, dated=dated.isoformat(), why=f["why"], note=said(), bank="yes" if bank else "no", bank_day=bank_day.isoformat() if bank else None), why="A plan takes money back"); k.note(c, "changed", "Recorded a reversal", None, claim=claim, cents=n)
        return k.back(f"Recorded. {dollars(n)} opens again once a different person releases it.", to=k.url("RV09", reversal=key))

    def act(key, on=None):
        """One reversal, locked, or the answer to send back instead."""
        c = on; lock(c, "reversal " + key); x = Back(c, key); return x if x.r else None
    def move(c, x, n, on, step, note=None):
        """Money that moved at the bank for a reversal. It goes beside the notice it belongs to, whatever day the bank did it."""
        store.put(c, "bank-deposits", store.new_key("bank"), dict(date=on, payer_id=x.r["payer_id"], amount_cents=-n, notice=x.yes["batch"], reversal=x.key, name=g.me["name"]), why="What the bank did"); store.put(c, "money-work", store.new_key("moneystep"), me(c, step, reversal=x.key, claim_id=x.r["claim_id"], batch=x.yes["batch"], amount_cents=n, on=on, note=note), why="What the bank did")

    @k.change("/revenue/reversals/<reversal>/release", writes=["money-work", "remittances", "claims"])
    def release_reversal(reversal):
        k.fresh()
        with k.seen() as c:
            x = act(reversal, c)
            if not x: return k.refuse("A reversal", None, 404)
            r = x.r; lock(c, "claim " + r["claim_id"]); today = k.now(c).date().isoformat(); b = one(c, r["claim_id"]); n = r["amount_cents"]
            if x.yes: return k.back(f"{x.yes['name']} already released it.", to=k.url("RV09", reversal=reversal))
            if x.no: return k.back(f"{x.no['name']} turned it down.", to=k.url("RV09", reversal=reversal))
            if same_hands(x): return k.back("You recorded it, so somebody else has to release it.", to=k.url("RV09", reversal=reversal))
            now_paid = c.execute("select coalesce(sum((body->>'paid_cents')::bigint), 0)::bigint n from record where source = 'remittances' and body->>'claim_id' = %s", (r["claim_id"],)).fetchone()["n"]
            if not b or n > now_paid: return k.back("The payments on this claim changed since it was recorded, so it can't be released as it is. Turn it down and record it again.", to=k.url("RV09", reversal=reversal))
            ent = entry(r, r["bank"] == "yes"); dr, cr = balance(ent)
            if dr != cr: return k.back("The two sides of the entry don't agree, so nothing was posted.", to=k.url("RV09", reversal=reversal))
            to = f"{today}-{r['payer_id']}"; x.yes = me(c, "reversal yes", reversal=reversal, claim_id=r["claim_id"], batch=to, amount_cents=n, effect=effect(c, r, b), entry=ent, receipt=f"Entry {secrets.randbelow(900000) + 100000}"); store.put(c, "money-work", store.new_key("moneystep"), x.yes, why="Released a reversal")
            store.put(c, "remittances", store.new_key("remittances", b["patient"]), dict(claim_id=r["claim_id"], patient_id=b["patient"], payer_id=r["payer_id"], branch=b["branch"], paid=today, expected_cents=0, paid_cents=-n, note=TAKEN, reversal=reversal), b["patient"], b["branch"], why="Money taken back"); store.put(c, "claims", r["claim_id"], dict(paid_cents=now_paid - n), b["patient"], b["branch"], why="Money taken back")
            if r["bank"] == "yes": move(c, x, n, r["bank_day"], "match")
            k.note(c, "changed", "Released a reversal", b["patient"], claim=r["claim_id"], cents=n)
        return k.back(f"Released as {lower(x.yes['receipt'])}, a stand-in number. {dollars(n)} is open again on {r['claim_id']}, and no other claim moved.", to=k.url("RV09", reversal=reversal))

    @k.change("/revenue/reversals/<reversal>/no", writes="money-work")
    def turn_down(reversal):
        with k.seen() as c:
            x = act(reversal, c)
            if not x: return k.refuse("A reversal", None, 404)
            if x.yes or x.no: return k.back(f"{(x.yes or x.no)['name']} already {'released it' if x.yes else 'turned it down'}.", to=k.url("RV09", reversal=reversal))
            if not said(): return k.back("Say why it shouldn't be posted.", again=True, to=k.url("RV09", reversal=reversal))
            store.put(c, "money-work", store.new_key("moneystep"), me(c, "reversal no", reversal=reversal, claim_id=x.r["claim_id"], note=said()), why="Turned down a reversal"); k.note(c, "changed", "Turned down a reversal", None, claim=x.r["claim_id"])
        return k.back("Turned down. Nothing was posted, and the record of it stays.", to=k.url("RV09", reversal=reversal))

    @k.change("/revenue/reversals/<reversal>/bank", writes=["money-work", "bank-deposits"])
    def bank_moved(reversal):
        f = request.form; n = cents(f.get("amount")); on = a_day(f.get("on"))
        with k.seen() as c:
            x = act(reversal, c)
            if not x or not x.yes: return k.refuse("A reversal", None, 404)
            if f.get("saw") != str(len(x.steps)): return k.back("Somebody wrote something down here while you had it open. Look again before you save.", to=k.url("RV09", reversal=reversal))
            if f.get("how") not in BANK or not n or not on or on > k.now(c).date(): return k.back("Say how much moved and on what day.", again=True, to=k.url("RV09", reversal=reversal))
            if f["how"] == "back" and n > x.taken: return k.back(f"Only {dollars(x.taken)} has gone back to the plan.", again=True, to=k.url("RV09", reversal=reversal))
            move(c, x, n if f["how"] == "took" else -n, on.isoformat(), "match", BANK[f["how"]]); k.note(c, "changed", "What the bank did", None, claim=x.r["claim_id"], cents=n); x = Back(c, reversal)
        return k.back(f"Written down. {dollars(x.over)} too much has gone back, so refunds to {x.r['payer']} are stopped until somebody looks." if x.frozen else f"Written down. {dollars(x.owed)} is still owed back." if x.owed else "Written down. The bank and the notice agree.", to=k.url("RV09", reversal=reversal))

    @k.change("/revenue/reversals/<reversal>/refund", writes=["money-work", "bank-deposits"])
    def refund_sent(reversal):
        f = request.form; n = cents(f.get("amount"))
        with k.seen() as c:
            x = act(reversal, c)
            if not x or not x.yes: return k.refuse("A reversal", None, 404)
            lock(c, "refunds " + x.r["payer_id"]); stop = stopped(every(c), x.r["payer_id"])
            if stop: return k.back(f"Refunds to {x.r['payer']} are stopped. {stop.r['claim_id']} was collected twice, and nobody has looked into it yet.", to=k.url("RV09", reversal=reversal))
            if f.get("saw") != str(len(x.steps)): return k.back("Somebody wrote something down here while you had it open. Look again before you save.", to=k.url("RV09", reversal=reversal))
            if not n or n > x.owed: return k.back(f"{dollars(x.owed)} is owed back. Write that much or less.", again=True, to=k.url("RV09", reversal=reversal))
            if not said(): return k.back("Say how it went and its number.", again=True, to=k.url("RV09", reversal=reversal))
            move(c, x, n, k.now(c).date().isoformat(), "refund", said()); k.note(c, "changed", "Wrote down a refund", None, claim=x.r["claim_id"], cents=n)
        return k.back(f"Written down. FAITH sent nothing: {dollars(n)} went the way you said.", to=k.url("RV09", reversal=reversal))

    @k.change("/revenue/reversals/<reversal>/hold", writes="money-work")
    def pick_who(reversal):
        with k.seen() as c:
            x = act(reversal, c)
            if not x: return k.refuse("A reversal", None, 404)
            if not x.frozen: return k.back("Nothing is stopped on this one.", to=k.url("RV09", reversal=reversal))
            y, no = looker(c)
            if no: return k.back(no, again=True, to=k.url("RV09", reversal=reversal))
            store.put(c, "money-work", store.new_key("moneystep"), me(c, "hold", reversal=reversal, claim_id=x.r["claim_id"], **y), why="Who looks into a second collection"); k.note(c, "changed", "Who looks into a second collection", None, claim=x.r["claim_id"])
        return k.back(f"Saved. {y['who_name'].split(',')[0]} looks into it by {short_day(y['next'])}.", to=k.url("RV09", reversal=reversal))

    @k.change("/revenue/reversals/<reversal>/looked", writes="money-work")
    def looked_into(reversal):
        with k.seen() as c:
            x = act(reversal, c)
            if not x: return k.refuse("A reversal", None, 404)
            if not x.frozen: return k.back("Somebody already looked into it.", to=k.url("RV09", reversal=reversal))
            if request.form.get("saw") != str(len(x.steps)): return k.back("Somebody wrote something down here while you had it open. Look again before you save.", to=k.url("RV09", reversal=reversal))
            if not said(): return k.back("Say what happened and who sends the extra back.", again=True, to=k.url("RV09", reversal=reversal))
            store.put(c, "money-work", store.new_key("moneystep"), me(c, "review", reversal=reversal, claim_id=x.r["claim_id"], note=said()), why="Looked into a second collection"); k.note(c, "changed", "Looked into a second collection", None, claim=x.r["claim_id"])
        return k.back("Saved. Refunds to this plan can go again.", to=k.url("RV09", reversal=reversal))

    # ---- RV12, what's still open by age

    def owed(c):
        """Every claim with something open: its age from the last day of service, its band and who has it."""
        today = k.now(c).date(); rev = {}
        for w in written(c, "claim-work", step="review"): rev[w["claim_id"]] = w
        l = c.execute("""select record_key claim, patient_id patient, body->>'payer' payer, body->>'payer_id' payer_id, (body->>'open_cents')::bigint cents, body->>'last_day' last, body->>'stage' stage, body->'one' one, body->>'file_by' file_by, body->>'sent' sent, body->>'note' note,
            jsonb_path_query_first(body, '$.checks[*] ? (@.id == "filing").who') biller from worked_out where source = 'claim-check' and (body->>'open_cents')::bigint <> 0 order by body->>'last_day', record_key""").fetchall()
        for x in l:
            x["age"] = max((today - day(x["last"])).days, 0); x["band"] = next(i for i, b in enumerate(BANDS) if b[1] <= x["age"] <= b[2]); x["review"] = r = rev.get(x["claim"]); x["who"] = r["who_name"].split(",")[0] if r else ((x["one"] or {}).get("who") if x["stage"] == "held" else x["biller"] or {}).get("name") or "Nobody yet"
        return l
    def clock_of(c, x):
        """The oldest balance's own date and what happens next: (what the date is, the date, tone, what to do, where)."""
        s, rules, today = x["stage"], read(c), k.now(c).date(); on = lambda v: (short_day(v), "red" if day(v) < today else "warn") if v else ("Not set", "mute")
        if s in ("denied", "appealed"):
            n = next((r["body"] for r in store.worked(c, "denial-line", x["patient"]) if r["body"]["claim_id"] == x["claim"]), None); u = n and k.url("RV06", appeal=n["denial"])
            if n and n["appealed"]: return "Appeal sent", short_day(n["appealed"]), "cyan", "Wait for the plan's answer", u
            if n: return "Appeal due", *on(n["appeal_due"]), {"appeal it": "Appeal it. The record has the proof", "ready to send": "Send the appeal", "too late": "It's too late to appeal", "let stand": "Nobody is appealing. Close it"}.get(n["state"], f"Find {n['piece']}" if n["piece"] else "Decide whether to appeal"), u
        u = k.url("RV05", claim=x["claim"])
        if s in ("sent", "can't tell if it went"): return "Word that it arrived", *on(rules.due("claim-receipt", x["sent"]).date().isoformat()), "Ask the plan if it has it", u
        if s in ("accepted", "no decision yet"): return "Decision expected", *on(rules.due("claim-decision", x["sent"]).date().isoformat()), "Ask the plan where it stands", u
        if s in ("paid short", "taken back"): r = x["review"]; return "Next look", *on(r and r["next"]), r["note"] if r else "Compare the contract" if s == "paid short" else "Find out why it was taken back", k.url("RV07", claim=x["claim"])
        return "Last day to file", *(on(x["file_by"]) if x["file_by"] else ("In the plan's contract", "mute")), f"Get {x['one']['what']}" if x["one"] else "A person says yes, and it goes", u

    @k.screen("RV12", needs=["claims", "remittances"])
    def aging():
        a = request.args; k.fresh(whole=finance())
        with k.seen() as c:
            now = k.now(c); l = owed(c); bank = [r["body"] | {"key": r["key"]} for r in store.worked(c, "deposit-match")] if finance() else []; n = c.execute("select coalesce(sum((body->>'expected_cents')::bigint), 0)::bigint e, coalesce(sum((body->>'paid_cents')::bigint), 0)::bigint p from worked_out where source = 'claim-check'").fetchone(); last = c.execute("select max(body->>'paid') m from record where source = 'remittances'").fetchone()["m"]
            books = max((p["month"] for p in (r["body"] for r in store.worked(c, "money-tie")) if p.get("month")), default=None) if finance() else None; old = max(l, key=lambda x: (x["age"], x["cents"]), default=None); clk = old and clock_of(c, old); keeper = c.execute("select name from person where role = 'Finance lead' and active order by person_id limit 1").fetchone(); k.note(c, "read", "Open balances by age", None, count=len(l))
        total = sum(x["cents"] for x in l); bands = [sum(x["cents"] for x in l if x["band"] == i) for i in range(4)]; count = Counter(x["band"] for x in l); over = [x for x in l if x["band"] > 1]; over_ = sum(x["cents"] for x in over); loose = [x for x in bank if x["state"] in ("no payment notice", "off") and x["off_cents"] > 0]; stray = sum(x["off_cents"] for x in loose); late = [x for x in bank if x["state"] != "matched" and x not in loose]
        Q = lambda **q: "/revenue/aging?" + urlencode({x: v for x, v in q.items() if v is not None}); view = "queue" if a.get("show") == "queue" else "payer" if a.get("by") == "payer" else "age"; plans = sorted({(x["payer"], x["payer_id"]) for x in l}); tag = lambda x: d.tag(*STAGE.get(x["stage"], (x["stage"], "mute")))
        unmatched = ("Unmatched deposits", dollars(stray), "Every deposit has its claims" if not loose else f"{many(len(loose), 'deposit')}, outside these totals", "violet" if loose else "mint") if finance() else ("Unmatched deposits", "Not shown", f"{keeper['name'] if keeper else 'Finance'} has the bank's side", "mute")
        head = d.stats(("Open balances", dollars(total), many(len(l), "claim"), "cyan", Q(show="queue")), ("Over 60 days", dollars(over_), f"{percent(over_, total)} of what's open", "warn" if over else "mint", Q(show="queue", band="over")), unmatched, ("Oldest balance", many(old["age"], "day") if old else "None", STAGE.get(old["stage"], (old["stage"],))[0] if old else "Nothing is open", "warn" if old else "mint"))
        asof = d.dialog("asof", f"As of {nice_day(now.date())}", d.stack(d.rows([("Earned on every claim", dollars(n["e"])), ("Less what the payment notices paid", dollars(n["p"])), ("Less what a person closed", dollars(n["e"] - n["p"] - total)), ("Still open", el("b", dollars(total)))]), d.rows([("Newest payment notice", nice_day(last) if last else "None"), ("Books closed through", month(books) if books else "Not yet" if finance() else "Finance has the books")]), d.txt("Age is counted from the last day of service on each claim. A claim that hasn't gone out yet is in here too, because the care was given and nobody has paid for it.")))
        if view == "queue":
            band = a.get("band"); plan = a.get("plan") if a.get("plan") in {i for _, i in plans} else None; band = band if band in ("0", "1", "2", "3", "over") else None; pick = [x for x in l if (band is None or (x["band"] > 1 if band == "over" else x["band"] == int(band))) and (not plan or x["payer_id"] == plan)]; pages = max(1, -(-len(pick) // SIZE)); p = min(max(1, int(a["p"]) if a.get("p", "").isdigit() and len(a["p"]) < 6 else 1), pages); K = lambda **q: Q(**({"show": "queue", "band": band, "plan": plan} | q))
            chips = d.wrap("lookrow flex pad", *[d.btn(t, K(band=v), "primary" if v == band else "") for t, v in [("All", None)] + [(b[0], str(i)) for i, b in enumerate(BANDS)] + [("Over 60", "over")]], el("select", *[el("option", t, value=K(plan=i), selected=i == plan) for t, i in [("Every plan", None)] + plans], cls="say", data_go=True, aria_label="Which plan"))
            rows = [d.R(d.sub(x["claim"], x["payer"]), short_day(x["last"]), str(x["age"]), dollars(x["cents"]), tag(x), x["who"], href=k.url("RV07", claim=x["claim"])) for x in pick[(p - 1) * SIZE:p * SIZE]]; turn = d.wrap("between pad", d.txt(f"Page {p} of {pages}"), d.flex(d.btn("Previous page", K(p=p - 1), off=None if p > 1 else "This is the first page"), d.btn("Next page", K(p=p + 1), off=None if p < pages else "This is the last page"))) if pages > 1 else ""
            body = d.flush("Open balances, oldest first", j(chips, table("queue", ["Claim", "Last day of service", "Days", "Open", "Where it stands", "Who has it"], rows, empty="Nothing is open here."), turn), f"{many(len(pick), 'claim')}, {dollars(sum(x['cents'] for x in pick))}")
        else:
            most = max([1] + bands); graph = d.wrap("mn-ages", *[el("a", el("b", dollars(v), cls=t), el("i", cls=t, style=f"--n:{max(share(max(v, 0), most, 100), 2 * (v > 0))}"), el("span", b), el("small", many(count[i], "claim"), cls="muted"), href=Q(show="queue", band=i)) for i, ((b, _, _, t), v) in enumerate(zip(BANDS, bands))])
            cell = lambda i, pid=None: sum(x["cents"] for x in l if x["band"] == i and (pid is None or x["payer_id"] == pid)); by = table("byplan", ["Plan"] + [b[0] for b in BANDS] + ["All"], [d.R(t, *[dollars(cell(i, pid)) for i in range(4)], el("b", dollars(sum(cell(i, pid) for i in range(4)))), href=Q(show="queue", plan=pid)) for t, pid in plans] + [["Every plan", *[el("b", dollars(v)) for v in bands], el("b", dollars(total))]])
            say = d.note(f"{many(len(loose), 'deposit')} {'has' if len(loose) == 1 else 'have'} no claim match", j("Match each one to its notice before anybody applies it to a balance. ", *[j(d.link(f"{x['payer']}, {short_day(x['date'])}", k.url("RV08", batch=x["key"])), " ") for x in loose[:4]])) if loose else d.note(f"{many(len(late), 'payment notice')} the bank doesn't match yet", j(*[j(d.link(f"{x['payer']}, {short_day(x['date'])}, {dollars(x['told_cents'])}", k.url("RV08", batch=x["key"])), " ") for x in late[:4]]), "warn") if late else d.note("Every deposit has its claims", f"{many(len(bank), 'deposit')} so far, and each one matches its payment notice to the cent. {'The oldest balance has its own clock.' if old else ''}") if finance() else d.note("The bank's side is finance's", f"If a payment looks like it's missing, ask {keeper['name'] if keeper else 'the finance lead'}. The oldest balance has its own clock.")
            groups = defaultdict(list); [groups[x["payer"], x["payer_id"]].append(x) for x in over]; hands = lambda xs: next(iter(w)) if len(w := {x["who"] for x in xs}) == 1 else f"{len(w)} people"
            old_ = d.flush("Over 60 days", table("over60", ["Plan", "Cases", "Open", "Owner"], [d.R(t, str(len(xs)), dollars(sum(x["cents"] for x in xs)), hands(xs), href=Q(show="queue", band="over", plan=pid)) for (t, pid), xs in sorted(groups.items(), key=lambda g_: -sum(x["cents"] for x in g_[1]))] + ([["All", str(len(over)), dollars(over_), hands(over)]] if over else []), empty="Nothing is older than 60 days."))
            own = d.panel(f"Oldest / {old['payer']}", d.stack(el("div", d.row(d.link(old["claim"], k.url("RV07", claim=old["claim"])), dollars(old["cents"])), d.row(clk[0], d.tag(clk[1], clk[2])), d.row("Next", d.link(clk[3], clk[4]) if clk[4] else clk[3])))) if old else ""
            body = d.cols(1.35, 1, j(d.panel("Unpaid balance by age", graph, "From the last day of service") if view == "age" else d.flush("Unpaid balance by plan and age", by, "From the last day of service"), say), j(old_, own))
        return k.desk("RV12", j(head, body), actions=[d.btn(short_day(now.date()), open="asof"), d.btn("By age", Q()) if view != "age" else "", d.btn("By plan", Q(by="payer")) if view != "payer" else "", d.btn("Open aging queue", Q(show="queue"), "primary") if view != "queue" else ""], dialogs=[asof])
