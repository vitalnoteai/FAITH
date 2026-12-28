"""The payer twin (HH-670): what each patient's plan needs next, how many visits are left and which visits went past an approval.

Everything here is a count or a date, from the records and the plan's own rules in rules/payer-rules.csv. When a rule isn't there
the answer is "not known" and a person gets it. No amount of money is ever put in a plan-answer."""
import re
from collections import Counter
from datetime import date, datetime
from types import SimpleNamespace as Box
from . import works
from ..rules.dates import add, day, episode_day, moment, recert_window
from ..rules.library import NoRule
from ..words import short_day

# Which visits use up an approval: every visit made that would go on a claim, whoever made it, the first and last ones too.
# Why: a plan's next approval starts on the day of the first visit past the one before. All 479 later approvals in the made-up
# agency start on exactly that day when visits are counted this way, and fewer do counted any other way we tried. A missed visit
# doesn't count. These kinds don't either: a check on an aide with no care given and a first visit where she wasn't admitted
# are never on a claim, and the last three are records that take no home visit.
NOT_COUNTED = {"AIDE_SUP", "NOT_ADMITTED", "TRANSFER", "TRANSFER_DC", "DEATH"}
WHEN = {"none": ("never", 0), "none-for-first-days": ("free", None), "before-first-visit": ("visit", 1), "before-second-visit": ("visit", 2), "within-days-after-start": ("start", None)}
PAST, NONE, EARLY, LATE, BETWEEN, OVER, UNSAID = "past the number approved", "no approval on file", "before the approval started", "after the approval ended", "between two approvals", "after the coverage ended", "the plan's rules don't say"

def shift(d, n): return add(d, n, "days").date()
def many(n, word): return f"{n} {word}" + ("" if n == 1 else "s")
def short(name): return re.sub(r"\s*\(made up\)", "", name or "")
def lower(s): return s[:1].lower() + s[1:]
def plain(v): return v.isoformat() if isinstance(v, date) else {k: plain(x) for k, x in v.items()} if isinstance(v, dict) else [plain(x) for x in v] if isinstance(v, list) else v
def about(source, key, when, what): return {"source": source, "key": key, "when": when, "what": what}

# ---- The plan's rules, who pays, and what's approved

def plan(ag, payer_id, on):
    """One plan's rules as they stood that day, or None when FAITH doesn't have them or can't read them."""
    try: r = ag.rules.payer(payer_id, on)
    except NoRule: return None
    d = r.data; kind, n = WHEN.get(d.get("approval_when"), (None, None)); n = d.get("approval_days") if n is None else n
    return Box(name=r.name, kind=d.get("kind"), words=d.get("approval"), need=(kind, n), network=d.get("network"), mark=d.get("ask_again_when_left"), decide=d.get("decision_days"), appeal=d.get("appeal_days"),
               pays=d.get("how_it_pays"), forms=d.get("forms"), source=f"The plan's rules, version {r.version}", read=r.read_on) if kind and n is not None else None

def coverage(p):
    """Who pays first from which day. A coverage check that finds another plan changes it, and so does a change to the patient's own record."""
    first, second = p.info["payer_id"], p.info["second_payer"]
    found = [(at, b["payer_id"], True, "patients", p.id) for at, b in p.info.parts if "payer_id" in b]
    found += [(moment(e["checked_at"]), e["payer_id"], e["active"] is not False, "eligibility-checks", e.key) for e in p.all("eligibility-checks") if e["payer_id"] != second or e["payer_id"] == first]
    out = []
    for at, payer, active, source, key in sorted(found, key=lambda x: x[0]):
        new = not out or (active and (payer != out[-1].payer or not out[-1].active)) or (not active and payer == out[-1].payer and out[-1].active)
        if new: out.append(Box(day=at.date() if out else date.min, at=at, payer=payer or "", active=active, source=source, key=key))
    return out or [Box(day=date.min, at=p.info.first_known, payer="", active=True, source="patients", key=p.id)]

def granted(a): return bool(a["answered"] and a["approved_visits"] and a["first_day"] and a["last_day"])

def care_ended(p, here):
    """Only an end of care closes the approval watch. An active or unknown status is not a discharge."""
    status = (p.info["status"] or "").strip().casefold()
    ends = [day(v["date"]) for v in p.all("visits") if v["status"] == "done" and v["visit_type"] in ("DC", "DEATH", "TRANSFER_DC")]
    ends.extend(day(r["discharged"]) for r in p.all("after-discharge") if r["discharged"])
    if status in ("declined at referral", "not admitted after the first visit", "discharged", "died", "deceased") or status.startswith(("discharged to ", "died ")):
        ends.append(p.info.known("status").date())
    end = max((d for d in ends if d <= p.today), default=None)
    if end is None or any(day(v["date"]) > end for v in here): return False
    return not any(r["decision"] == "Accepted" and r["received_at"] and day(r["received_at"]) > end for r in p.all("referrals"))

def extension(p, asks, live, left, used):
    """A utilization report can confirm a pending request without establishing its filing date or a grant."""
    docs = [d for d in p.all("documents") if (d["kind"] or "").strip().casefold() in ("utilization", "utilization review")]
    report = max(docs, key=lambda d: (d["dated"] or "", d.last_known), default=None)
    if not report: return None
    try: when = day(report["dated"] or report.first_known)
    except ValueError: return None
    if when > p.today or day(live.rec["answered"]) > when or any(a.key != live.rec.key and a["answered"] and day(a["answered"]) >= when for a in asks): return None
    # Require affirmative fields on the same report. A mention in a note or an old request for another block doesn't count.
    fields = {}
    for part in re.split(r"[,;\n]", report["text"] or ""):
        m = re.fullmatch(r"(requested|extension|remaining|used|next[ _]visit|payer[ _]id|auth[ _]id)(?:\s*[:=]\s*|\s+)(.+)", part.strip().rstrip("."), re.I)
        if m:
            key = m[1].casefold().replace("_", " ")
            if key in fields: return None
            fields[key] = m[2].strip()
    if fields.get("requested", "").casefold() not in ("true", "yes") or fields.get("extension", "").casefold() != "pending": return None
    for key, expected in (("payer id", live.rec["payer_id"]), ("auth id", live.rec.key)):
        if key in fields and fields[key] != str(expected): return None
    # Link an unnumbered report to its block by the balance at the time. Later visits may use up that balance.
    if "auth id" not in fields or "remaining" in fields or "used" in fields:
        try: then_left, then_used = int(fields["remaining"]), int(fields["used"])
        except (KeyError, ValueError): return None
        if not (0 <= then_used <= used and then_left + then_used == live.cap): return None
    before = None
    if not left and fields.get("next visit"):
        try: visit = datetime.fromisoformat(fields["next visit"])
        except ValueError: pass
        else:
            if visit.date() >= when: before = visit.isoformat(timespec="minutes") if len(fields["next visit"]) > 10 else visit.date().isoformat()
    return dict(auth_id=live.rec.key, asked=None, due=None, late=False, reported=when.isoformat(), document=report.key, before_visit=before)

class Approvals:
    """Lays visits over what the plan approved. Each visit uses the earliest approval that covers its day and has a visit left."""
    def __init__(self, need, asks, start, today, active):
        self.kind, self.days = need; self.start, self.today, self.active, self.n = start, today, active, 0
        self.blocks = sorted((Box(rec=a, cap=int(a["approved_visits"]), left=int(a["approved_visits"]), first=day(a["first_day"]), last=day(a["last_day"])) for a in asks if granted(a)), key=lambda b: (b.first, b.rec["answered"], b.rec.key))
        # A plan that may be asked after the start leaves nothing uncovered until its last day to ask, or while it has a request that was on time
        self.in_time = self.kind == "start" and not self.blocks and bool(start) and (today <= shift(start, self.days) or any(not a["answered"] and day(a["asked"]) <= shift(start, self.days) for a in asks))
    def free(self, d):
        """The plan's own rule lets this visit go without one."""
        return self.kind == "never" or self.in_time or (self.kind == "free" and episode_day(self.start, d) <= self.days) or (self.kind == "visit" and self.n < self.days)
    def take(self, d, look=False):
        """None when the visit is covered or needs no approval. Otherwise the reason it isn't. look: only see, and use nothing up."""
        self.n += not look; bs = self.blocks; b = next((b for b in bs if b.left and b.first <= d <= b.last), None); self.by = None
        if not self.active(d): return OVER
        if b: b.left -= not look; self.by = None if look else b.rec.key; return None
        if self.free(d): return None
        if not bs: return UNSAID if self.kind == "free" else NONE
        return PAST if any(b.first <= d <= b.last for b in bs) or not any(b.left for b in bs) else EARLY if d < bs[0].first else LATE if d > max(b.last for b in bs) else BETWEEN
    def expect(self, first, last):
        """For a visit the orders call for some time in these days: None when it'll be covered, or the first day it may not be."""
        self.n += 1; b = next((b for b in self.blocks if b.left and b.first <= last <= b.last), None)
        if b: b.left -= 1; return None
        if self.free(last): return None
        ends = [shift(b.last, 1) for b in self.blocks if b.left and b.first <= last and b.last >= first] + ([shift(self.start, self.days)] if self.kind == "free" else [])
        return max([first] + ends)
    def left(self): return sum(b.left for b in self.blocks if b.last >= self.today)
    def now(self):
        """The approval in use today, or the next one to start, or the last one there was."""
        return next((b for b in self.blocks if b.left and b.first <= self.today <= b.last), None) or next((b for b in self.blocks if b.left and b.first > self.today), None) or (self.blocks[-1] if self.blocks else None)

def still_ordered(p, today, seen):
    """What the orders call for after today: the first and last day of the week each visit falls in. None when no order says how often."""
    by = {}
    for o in sorted(p.all("orders"), key=lambda o: o["taken"] or ""):
        for f in o["frequencies"] or (): by[f["discipline"]] = (day(o["taken"]), [x for x in o["frequencies"] if x["discipline"] == f["discipline"]])
    if not by: return None
    out = []
    for who, (start, fs) in by.items():
        had = Counter((episode_day(start, v["date"]) - 1) // 7 for v in seen if v["discipline"] == who)
        for w, n in enumerate([f["visits_a_week"] for f in fs for _ in range(f["weeks"])]):
            last = shift(start, 7 * w + 6)
            if last > today: out += [(max(shift(start, 7 * w), shift(today, 1)), last)] * max(0, n - had[w])
    out += [(shift(today, 1), day(x["by"])) for o in p.all("orders") for x in o["extra"] or () if day(x["by"]) > today and not any(v["discipline"] == x["discipline"] and o["taken"] < v["date"] <= x["by"] for v in seen) for _ in range(x["visits"])]
    # The discharge visit often comes on top of what's ordered, so one more is looked for until it's made
    if not any(v["visit_type"] == "DC" for v in seen): out.append(max(out, key=lambda x: x[1], default=(shift(today, 1), shift(today, 1))))
    return sorted(out)

def denials(p, ag, payer_id, today):
    """Every open denial from this plan, with the last day to appeal counted by the plan's rule on the day it said no."""
    out = []
    for r in p.all("denials"):
        if r["payer_id"] != payer_id or r["outcome"] != "Open": continue
        rule = plan(ag, payer_id, r["denied"]); dates = [d for d in (rule and rule.appeal is not None and shift(r["denied"], rule.appeal), r["appeal_due"] and day(r["appeal_due"])) if d]
        due = min(dates, default=None); sent = r["appealed"]
        out.append({"claim_id": r["claim_id"], "reason": r["reason"], "denied": r["denied"], "appealed": sent, "appeal_due": due, "days_left": due and (due - today).days, "dates_disagree": len(set(dates)) > 1,
                    "state": f"Appealed {short_day(sent)}, waiting for an answer" if sent else "The last day to appeal isn't known" if not due else f"The last day to appeal was {short_day(due)}" if today > due else "Today is the last day to appeal" if today == due else f"Appeal by {short_day(due)}"})
    return sorted(out, key=lambda x: str(x["appeal_due"]))

# ---- The answer

BLANK = dict(payer_id=None, payer=None, kind=None, network=None, pays=None, state=None, next=None, who="Authorization clerk", needs_approval="Not known", approved=None, used=None, left=None, left_in_all=None, first_day=None, last_day=None, block=None, auth_id=None,
             ask_by=None, waiting=None, over=[], over_next=[], cant_tell=[], why={}, uses={}, claims_to_hold=[], forms="Not known", how_it_pays="Not known", denial=None, based_on=[])
def row(payer_id, rule, **more):
    known = dict(payer=rule.name, kind=rule.kind, network=rule.network, needs_approval=rule.words) if rule else {}
    return plain({**BLANK, "payer_id": payer_id or None, **known, **more})

@works("plan-answer")
def plans(p, ag):
    """One row for the plan that pays first, one for a plan that pays second, and one for each plan that paid before."""
    if not p.info: return
    spans = coverage(p); now, second = spans[-1].payer, p.info["second_payer"]
    for x in dict.fromkeys(s.payer for s in reversed(spans)): yield f"{p.id}-{x or 'unknown'}", answer(p, ag, x, spans, x == now)
    if second and second not in {s.payer for s in spans}: yield f"{p.id}-{second}", pays_second(p, ag, second, now)

def how(ag, payer_id, rule):
    """By the visit when the agency has the plan's rates for visits. The amounts stay where they are."""
    return rule.pays or ("For each visit, at a rate for each kind of visit" if any(r["payer_id"] == payer_id for r in ag.all("payer-visit-rates")) else "For each 30 days of care, not for each visit" if rule.kind == "Medicare" else "Not known")

def pays_second(p, ag, payer_id, first):
    """Nothing goes to a second plan while the first one pays, so it's asked for nothing. If something has gone to it, a person looks."""
    rule, one = plan(ag, payer_id, ag.today), ag.get("payers", first); known = rule and not any(r["payer_id"] == payer_id for s in ("claims", "authorizations") for r in p.all(s))
    X, F = short(rule.name) if rule else "The second plan", short(one["name"]) if one else "The first plan"
    return row(payer_id, rule, pays="second", state="not needed" if known else "not known", next=f"{F} pays first. {X} pays second and nothing has gone to it, so it needs no approval now." if known else f"{X} pays second, and FAITH can't tell what it needs. The authorization clerk asks the plan.", forms="None needed" if known else "Not known", how_it_pays=how(ag, payer_id, rule) if rule else "Not known",
               denial={"appeal_days": rule and rule.appeal, "open": denials(p, ag, payer_id, ag.today)}, based_on=[about("patients", p.id, p.info.first_known, "The second plan on the patient's record")])

def answer(p, ag, payer_id, spans, current):
    today = ag.today; mine = [s for s in spans if s.payer == payer_id]; pays = "first" if current else "before"
    def on(d): return next(s for s in reversed(spans) if s.day <= d)
    # The visits that count, while this plan was the one paying. An old visit nobody has closed is looked at and never counted.
    seen = sorted((v for v in p.all("visits") if v["visit_type"] not in NOT_COUNTED), key=lambda v: (v["date"], v["start"] or "~", v.key))
    here = [v for v in seen if v["status"] in ("done", "scheduled") and on(day(v["date"])).payer == payer_id]; made = [v for v in here if v["status"] == "done"]
    start = min((day(v["date"]) for v in here), default=None); rule = plan(ag, payer_id, start or today)
    checks = [e for e in p.all("eligibility-checks") if e["payer_id"] == payer_id][-1:]; no = denials(p, ag, payer_id, today)
    based = [about(s.source, s.key, s.at, "Who pays" if s.active else "Coverage wasn't active") for s in mine] + [about("eligibility-checks", e.key, e["checked_at"], "Coverage was active" if e["active"] is not False else "Coverage wasn't active") for e in checks]
    if not rule:
        name = (ag.get("payers", payer_id) or {}).get("name")
        return row(payer_id, None, payer=name, pays=pays, state="not known", based_on=based, denial={"appeal_days": None, "open": no},
                   next=f"FAITH doesn't have the rules for {short(name) if name else 'this plan'}. The authorization clerk calls the plan and writes them down." if payer_id else "No plan is on file. The authorization clerk finds out who pays.")
    asks = sorted((a for a in p.all("authorizations") if a["payer_id"] == payer_id), key=lambda a: (a["asked"], a.key)); ok = Approvals(rule.need, asks, start, today, lambda d: on(d).active)
    why, uses = {}, {}          # uses: which visits each approval covers. One approved visit is never under two of them, because each takes what's left in turn
    def lay(v, look=False):
        if w := ok.take(day(v["date"]), look): why[v.key] = w
        elif ok.by: uses.setdefault(ok.by, []).append(v.key)
    for v in here:
        if v["status"] == "done" or day(v["date"]) < today: lay(v, v["status"] != "done")
    left_all, live = ok.left(), ok.now(); used = live and live.cap - live.left; left = live and (live.left if live.last >= today else 0)
    for v in here:
        if v["status"] != "done" and day(v["date"]) >= today: lay(v)
    past = [v for v in here if why.get(v.key, UNSAID) != UNSAID]; over = [v for v in past if v["status"] == "done"]; unsaid = [v for v in here if why.get(v.key) == UNSAID]
    status, ref = p.info["status"], p.one("referrals"); ended = not current or care_ended(p, here)
    # The first day a visit may go without an approval: one that already did, or the first the orders call for that nothing covers
    orders = None if ended else still_ordered(p, today, seen); need = min((day(v["date"]) for v in here if v.key in why), default=None) or next((d for w in orders or () if (d := ok.expect(*w))), None)
    now = plan(ag, payer_id, today) or rule; low = now.mark is not None and left_all <= now.mark; ask_by = None
    if need: ask_by = shift(need, -now.decide) if now.decide is not None else recert_window(start, shift(start, rule.need[1] - 1))[0] if rule.need[0] == "free" else need
    elif orders is None and not ended and live and low: ask_by = day(made[-1]["date"]) if made else today
    pending = [a for a in asks if not a["answered"]][-1:]; waiting = None
    if pending: a = pending[0]; due = shift(a["asked"], now.decide) if now.decide is not None else None; waiting = {"auth_id": a.key, "asked": a["asked"], "due": due, "late": bool(due and today > due)}; ask_by = None
    if live and not ended and now.need[0] != "never" and (report := extension(p, asks, live, left_all, used)):
        based.append(about("documents", report["document"], report["reported"], "Extension requested and pending"))
        waiting = {**report, **(waiting or {})}
        ask_by = None
    received = ref and ref["received_at"] and day(ref["received_at"]); decision = (ref and ref["decision"] or "").lower()
    f = Box(X=short(rule.name), rule=rule, decide=now.decide, today=today, start=start, made=made, why=why, over=over, soon=[v for v in past if v not in over], unsaid=unsaid, live=live, used=used, left=left, left_all=left_all, low=low, need=need, ask_by=ask_by, orders=orders, ended=ended, current=current,
        last=asks[-1] if asks else None, waiting=waiting, received=received, first=start or (ag.rules.due("first-visit", ref["received_at"]).date() if received else today), undecided=bool(ref) and not here and not decision,
        gone=mine[-1] if current and not on(today).active else None, never=status in ("Declined at referral", "Not admitted after the first visit") or (not here and ("declined" in decision or "not admitted" in decision)))
    state, say = verdict(f); appeal = next((x for x in no if not x["appealed"] and x["appeal_due"] and x["days_left"] >= 0), None)
    if appeal: say += f" Appeal the claim denied {short_day(appeal['denied'])} by {short_day(appeal['appeal_due'])}."
    based.append(about("payer rule", payer_id, rule.read, rule.source)); based += [about("authorizations", b.rec.key, b.rec["answered"], f"{b.cap} visits from {short_day(b.first)} to {short_day(b.last)}") for b in ok.blocks] + [about("authorizations", a.key, a["asked"], "Asked") for a in pending]
    if made: based.append(about("visits", made[-1].key, made[-1]["date"], f"{many(len(made), 'visit')} made that count"))
    sent = next((d for a in reversed(asks) for i in a["sent_with"] or () if (d := p.get("documents", i))), None); keys = [v.key for v in over]
    return row(payer_id, rule, pays=pays, state=state, next=say, approved=live and live.cap, used=used, left=left, left_in_all=left_all if live else None, first_day=live and live.first, last_day=live and live.last, auth_id=live and live.rec.key,
        block=live and f"Approval {ok.blocks.index(live) + 1} of {len(ok.blocks)}, answered {short_day(live.rec['answered'])}", ask_by=f.ask_by, waiting=waiting, over=keys, over_next=[v.key for v in f.soon], cant_tell=[v.key for v in unsaid], why=why, uses=uses,
        claims_to_hold=[r.key for r in p.all("claims") if not r["sent"] and set(r["visit_ids"] or ()) & set(keys)], denial={"appeal_days": now.appeal, "open": no}, based_on=based,
        forms=rule.forms or ("None needed" if rule.need[0] == "never" else "The plan's own form isn't on file." + (f" The last request went with the {lower(sent['kind'])}." if sent else "")),
        how_it_pays=how(ag, payer_id, rule))

def verdict(f):
    """The state, and what happens next in plain words. The first one that fits wins, worst first. Sets the day to ask when nothing was ever asked."""
    X, (kind, n), w, b = f.X, f.rule.need, f.waiting, f.live; free = shift(f.start, n - 1) if kind == "free" and f.start else None
    by = lambda: "today" if f.ask_by is None or f.ask_by <= f.today else f"by {short_day(f.ask_by)}"
    asked = w and w["asked"] and f"{X} was asked {short_day(w['asked'])}" + ("." if not w["due"] else f" and its answer was due {short_day(w['due'])}. Call the plan today." if w["late"] else f" and should answer by {short_day(w['due'])}.")
    if w and w.get("reported"):
        before = w["before_visit"]
        when = f" before the visit on {short_day(before)}" if before else " before the next visit"
        asked = (asked + " " if asked else "") + f"An extension with {X} is pending. Follow up on the existing request{when}."
    said = f"{X} answered \"{f.last['answer']}\" on {short_day(f.last['answered'])}. " if f.last and f.last["answered"] and not granted(f.last) else ""
    count = b and (f"Nothing is approved until {short_day(b.first)}, when {many(f.left, 'more visit')} can start." if b.first > f.today else f"{f.left} of {b.cap} {'is' if f.left == 1 else 'are'} left" + (f", and {f.left_all - f.left} more start later." if f.left_all > f.left else ".") if f.left
                   else ("The one approved visit is used." if b.cap == 1 else f"All {b.cap} approved visits are used.") if f.used == b.cap else f"The approval for {b.cap} visits ended {short_day(b.last)}.")
    if f.gone: return "not known", f"{X} wasn't active when it was checked {short_day(f.gone.at)}. The authorization clerk finds out who pays now."
    if f.over: them = "it" if len(f.over) == 1 else "them"; return "visits past approval", which(f, f.over) + " " + (asked or f"Ask the plan to cover {them}, or take {them} off the claim.")
    if f.soon:
        ahead = [v for v in f.soon if day(v["date"]) >= f.today]; it, made = ("it", "it was made") if len(ahead or f.soon) == 1 else ("them", "they were made")
        if ahead and len(ahead) == len(f.soon) and day(ahead[0]["date"]) > f.today: return ("waiting for an answer" if w else "ask now"), which(f, ahead, True) + " " + (f"{asked} Hold {it} until it answers." if asked else f"Ask the plan {by()}, before anybody makes {it}.")
        return "visits past approval", which(f, ahead or f.soon, bool(ahead)) + " " + (f"Nobody has closed {it}, so find out if {made}." if not ahead else f"{asked} Hold {it} until it answers." if asked else f"Ask the plan before making {it}.")
    if kind == "never": return "not needed", f"{X} needs no approval."
    if f.never: return "not needed", "Care didn't start, so there's nothing to ask."
    if f.unsaid: return "not known", f"{X} needs no approval through {short_day(free)}. Its rules don't say what it needs after that, and {many(len(f.unsaid), 'visit')} came later. The authorization clerk asks the plan."
    if not f.current: return ("fine" if b else "not needed"), f"{X} no longer pays first. Check the current plan for the next visit."
    if f.ended: return ("fine", f"Care has ended and {X} approved every visit.") if b else ("not needed", "Care has ended and no approval was needed.")
    if w and w.get("reported"):
        return "waiting for an answer", f"{count} {asked}" + ("" if f.left_all else " Confirm written approval for the next visit.")
    if w: return "waiting for an answer", asked + (f" {count}" + ("" if f.left_all else " Hold the next visit until it answers.") if b else " Hold the first visit until it answers." if (kind, n) == ("visit", 1) and not f.made else "")
    if kind == "free" and not b:
        if f.need and f.ask_by <= f.today: return "ask now", f"Ask {X} today what it needs after {short_day(free)}. Its rules don't say, and care is ordered past that."
        return "not needed", (f"{X} needs no approval through {short_day(free)}." if free else f"{X} needs no approval for the first {n} days.") + (f" Ask by {short_day(f.ask_by)} what it needs after that, because care is ordered past it." if f.need else "")
    if not b:
        words = lower(f.rule.words)
        if f.undecided: return "fine", f"The referral isn't decided yet. {X} needs an approval {words}."
        # Before a first visit has a day, it's due by the library's limit after the referral
        f.ask_by = shift(f.first, n) if kind == "start" else max(shift(f.first, n - 1 - (f.decide or 0)), f.received or f.first)
        return "ask now", f"{said}Ask {X} for approval {by()}. It has to be {'asked for' if kind == 'start' else 'in place'} {words}."
    if not f.left_all: return "approval ran out", f"{said}{count} Ask {X} for more before the next visit."
    if (f.need and (f.low or f.ask_by <= f.today)) or (f.orders is None and f.low): return "ask now", f"{said}Ask {X} for more visits {by()}. {count}"
    return "fine", f"{said}{count}" + (f" Ask for more by {short_day(f.ask_by)}." if f.ask_by else " That covers the visits still ordered." if f.orders is not None else "")

def which(f, visits, ahead=False):
    """Which visits have no approval behind them, in words."""
    a, z, n = visits[0]["date"], visits[-1]["date"], len(visits); why = Counter(f.why[v.key] for v in visits).most_common(1)[0][0]
    it = f"The visit on {short_day(a)}" if n == 1 else f"{n} visits on {short_day(a)}" if a == z else f"{n} visits from {short_day(a)} to {short_day(z)}"
    if ahead: return it + (f" would go past the number {f.X} approved." if why == PAST else f" would have no approval from {f.X}." if why == NONE else f" would come after coverage with {f.X} ended." if why == OVER else f" would fall outside the dates {f.X} approved.")
    return it + (f" went past the number {f.X} approved." if why == PAST else f" {'has' if n == 1 else 'have'} no approval from {f.X}." if why == NONE else f" came after coverage with {f.X} ended." if why == OVER else f" fell outside the dates {f.X} approved.")
