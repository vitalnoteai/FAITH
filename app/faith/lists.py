"""What a list may say about itself (ST01). A list that came whole can be called empty. One with a row missing, one that's old and one that didn't come can't,
and no share is worked out from the rows that did arrive. Every page that shows a list of work goes through short(), and ST01 shows the person's own lists in the state they're really in."""
from datetime import timedelta
from flask import g
from . import outage, people, words

def many(n, one, more=None): return f"{n:,} {one if n == 1 else more or one + 's'}"

class Read:
    """One list as it was read. rows: [(title, under, address, due, mine)]. gone: [(name, why)] for each one that should be there and isn't. old: when the chart last answered, for a list that comes out of the chart while it's down."""
    def __init__(self, rows=(), gone=(), old=None, all_=None): self.rows, self.gone, self.old = list(rows), list(gone), old; self.lost = len(self.gone); self.expected = (len(self.rows) if all_ is None else all_) + self.lost
    @property
    def state(self): return "part" if self.lost else "old" if self.old else "whole"

def short(c):
    """What FAITH couldn't work out, as far as this person may know: how many charts, and which counts over the whole agency. None when it all worked."""
    l = c.execute("select patient_id pid, record_key k, body->>'kind' kind from worked_out where source = 'not-worked-out' order by record_key limit 400").fetchall()
    return dict(charts=sorted({r["pid"] for r in l if r["pid"]}), counts=[r["kind"] for r in l if not r["pid"]]) if l else None

lists_short = short
def missing(r):
    """One visit that's on the day and didn't come whole, in words. There's no name to give, because that's the part that's missing."""
    b = r["body"]; return f"Visit {r['record_key']}", ("Nobody's name came with it" if r["patient_id"] else "No patient came with it") + (f". {words.VISIT.get(b['visit_type'], b['visit_type'])}" if b.get("visit_type") else "")

def days(c, day, me=None):
    """One day's visits, and a mark on this page when one of them didn't come whole."""
    v = people.on_day(c, day, me)
    if v.lost: g.lost = {**(g.get("lost") or {}), **{r["record_key"]: missing(r) for r in v.lost}}
    return v

# ---- ST01's lists. Each reads the same records as the page it opens

OPEN = ("open", "overdue", "due soon", "can't tell")
def _visits(k, c, now):
    v = people.on_day(c, now.date()); names = k.names(c)
    return Read([(f"{r['first']} {r['last']}", f"{words.VISIT.get(r['body']['visit_type'], 'Visit')}, {names.get(r['body'].get('staff_id'), 'nobody yet')}", f"/patients/{r['patient_id']}", r["body"].get("planned_start") or now.date().isoformat(), r["body"].get("staff_id") == g.me["person_id"]) for r in v if r["body"]["status"] == "scheduled"], [missing(r) for r in v.lost], outage.down(c), len(v))
def _queue_items(c, kind, now):
    """Filter with the reader's permissions before transferring histories and looking up names."""
    where, args = {
        "visit-yes": ("body->>'state' in ('no word', 'not asked', 'no cover', 'no door', 'changed') and body->>'date' <= %s",
                      [(now + timedelta(days=2)).date().isoformat()]),
        "visit-gap": ("true", []),
        "need-line": ("body->>'state' = any(%s)", [list(OPEN[1:])]),
        "concern": ("body->>'state' is distinct from 'closed'", []),
        "claim-check": ("body->>'stage' in ('held', 'ready for a person', 'rejected')", []),
        "denial-line": ("body->>'state' in ('decide', 'appeal it', 'waiting for an answer')", []),
    }[kind]
    rows = c.execute(f"""select record_key, patient_id, body from worked_out
                         where source = %s and {where} order by record_key""", [kind, *args])
    return [dict(r["body"], key=r["record_key"], pid=r["patient_id"]) for r in rows]

def _worked(kind, row, chart=True):
    def read(k, c, now):
        items = _queue_items(c, kind, now)
        heads = people.names_of(c, [b["pid"] for b in items if b["pid"]])
        s = lists_short(c)
        gone = [(p, "FAITH couldn't work out this chart today") for p in (s or {}).get("charts", [])]
        rows = [row(k, b, heads.get(b["pid"])) for b in items if not b["pid"] or b["pid"] in heads]
        gone += [(b["pid"], "The patient's own record didn't come") for b in items if b["pid"] and b["pid"] not in heads]
        return Read(sorted(rows, key=lambda r: str(r[3] or "9")), gone, outage.down(c) if chart else None)
    return read
def _orders(k, c, now):
    l = c.execute("select o.record_key key, o.patient_id pid, o.body, (p.body->>'first') || ' ' || (p.body->>'last') who from record o left join record p on p.source = 'patients' and p.record_key = o.patient_id where o.source = 'orders' and o.body->>'signed' is null order by o.body->>'taken', o.record_key").fetchall(); good = [r for r in l if r["who"] and r["body"].get("taken")]
    return Read([(r["who"], f"{r['body'].get('kind') or 'Order'}, taken {words.short_day(r['body']['taken'])}", f"/orders/{r['key']}", r["body"]["taken"], False) for r in good], [(f"Order {r['key']}", "The day it was taken didn't come" if r["who"] else "The patient's own record didn't come") for r in l if r not in good], outage.down(c))
def _referrals(k, c, now):
    l = c.execute("select r.record_key key, r.body, (p.body->>'first') || ' ' || (p.body->>'last') who from record r left join record p on p.source = 'patients' and p.record_key = r.patient_id where r.source = 'referrals' and r.body->>'decision' is null order by r.body->>'received_at'").fetchall(); good = [r for r in l if r["who"] and r["body"].get("received_at")]
    return Read([(r["who"], f"Came {words.short_day(r['body']['received_at'])}", f"/operations/referrals/{r['key']}", r["body"]["received_at"], r["body"].get("owner") == g.me["person_id"]) for r in good], [(f"Referral {r['key']}", "The day it came didn't come with it" if r["who"] else "The patient's own record didn't come") for r in l if r not in good])
mine_ = lambda b: (b or {}).get("person") == g.me["person_id"]
def _due(b): return (b.get("by_when") or {}).get("at") or b.get("due") or ""
LISTS = {x["key"]: x for x in [
    dict(key="visits", name="Visits still to go today", ico="calendar", needs=["visits"], sid=("OP05", "DWN", "CL02"), noun="visit", read=_visits, none="Every visit on today's schedule came in, and none is left to make.", done="See today's visits", instead=("DWN", "Today's visits without the chart")),
    dict(key="referrals", name="Referrals to decide", ico="users", needs=["referrals"], sid=("OP02",), noun="referral", read=_referrals, none="Every referral that came in has a yes or a no.", done="See referral intake", instead=("RDY", "What's really open")),
    dict(key="yes", name="Visit times to confirm", ico="check", needs=["visit-yes"], sid=("CM01",), noun="visit", none="Every coming visit has the yeses it needs.", done="See visit confirmations", instead=("DWN", "Today's visits without the chart"),
         read=_worked("visit-yes", lambda k, b, who: (who, f"{b['next']}, for {words.short_day(b['date'])}", k.url("CM05", id=b["visit"]) or k.url("CM01") or "#", b["act_by"], b.get("staff") == g.me["person_id"] or mine_(b.get("who"))))),
    dict(key="gaps", name="Visits not made or short", ico="alert", needs=["visit-gap"], sid=("OP05",), noun="visit", none="Every ordered week has its visits or the reason.", done="Open the schedule", instead=("OP10", "Who's free"),
         read=_worked("visit-gap", lambda k, b, who: (who, b["what"], f"/patients/{b['pid']}/weeks" if k.may_open("WKS") else f"/patients/{b['pid']}", b["opened_at"], b.get("staff") == g.me["person_id"]))),
    dict(key="needs", name="Late or due soon for a patient", ico="clock", needs=["need-line"], sid=("CN01",), noun="line", none="Nothing on any patient's list is late, due soon or waiting on a call.", done="Open patient needs", instead=("OP09", "The patient list"),
         read=_worked("need-line", lambda k, b, who: (who, b["what"], f"/patients/{b['pid']}/needs", _due(b), mine_(b.get("from_whom"))))),
    dict(key="orders", name="Orders waiting on a signature", ico="file", needs=["orders"], sid=("OSO",), noun="order", read=_orders, none="Every order is signed.", done="See orders and signatures", instead=("CM04", "Doctors' offices")),
    dict(key="concerns", name="Concerns nobody has closed", ico="message", needs=["concern"], sid=("CNS",), noun="concern", none="Everything a patient raised has an answer.", done="See every concern", instead=("WCH", "Who's watching the line"),
         read=_worked("concern", lambda k, b, who: (who, f"“{b['words'][:70]}”", k.url("CNS") + f"?show={b['key']}" if k.url("CNS") else "#", b["due"], mine_(b.get("owner"))))),
    dict(key="claims", name="Claims held or ready to look at", ico="money", needs=["claim-check"], sid=("CLM",), noun="claim", none="No claim is held, and none is waiting for a yes.", done="See every claim", instead=("RV01", "Money that doesn't match"),
         read=_worked("claim-check", lambda k, b, who: (who, {"held": "Held", "rejected": "Sent back"}.get(b["stage"], "Ready for a person"), f"/revenue/claims/{b['key']}", "", False), chart=False)),
    dict(key="denials", name="Denials nobody has settled", ico="alert", needs=["denial-line"], sid=("DNL",), noun="denial", none="No denial is waiting on a decision or an answer.", done="See every denial", instead=("CLM", "The claims"),
         read=_worked("denial-line", lambda k, b, who: (who, f"{b['payer']}, {b['state']}", k.url("RV06", appeal=b["key"]) or "#", next((x[2] for x in b["covers"] if x[0] == "due"), ""), mine_(b.get("owner"))), chart=False)),
]}
FIRST = {"Scheduler": "visits yes gaps concerns", "Intake nurse": "referrals visits", "Intake coordinator": "referrals visits", "Orders clerk": "orders", "Biller": "claims denials visits orders", "Billing lead": "claims denials visits orders", "Coder": "claims denials visits orders"}
def for_me(k):
    """The six lists this person works from, the ones nearest their job first."""
    may = [x for x in LISTS.values() if all(k.may(n) for n in x["needs"]) and any(k.may_open(s) for s in x["sid"])]; first = FIRST.get(g.me["role"], "visits yes gaps needs orders concerns").split()
    return sorted(may, key=lambda x: (first.index(x["key"]) if x["key"] in first else 9, list(LISTS).index(x["key"])))[:6]
