"""Referral offices, promises and openings (step 9). Everything here is counted across the whole agency, after every patient is done.

An office gets two halves, and they never meet. The packet half counts what the office sends. The patient half counts who the
office's patients are and how they did. There's no score that joins them, and an office with fewer than 20 finished episodes
gets no share for its patients at all (HH-703, HH-704).

Telling a pattern from luck. 25 offices and 9 counts each means over 200 chances for something to look bad by accident, so each
count gets an exact chance (Fisher's test: if the unresolved gaps were dealt out at random, how often would this office draw at
least this many?) and a count only "stands out" when it survives the correction for how many were looked at (Benjamini and
Hochberg, 5 in 100). Patients sent home by a hospital and patients sent from home are dealt separately, because their packets hold
different pages. A candidate must also stand out among comparable packets in its own branch. This is a check for
branch effects on the same data, not a second independent sample. It says an office's packets stand out. It never says why.

The case mix comparison uses the reasons for care on the referrals. For each office, patients referred by other offices tell
us which reasons usually involve losing function or carry more risk of hospitalization or death. An office's own results
can never make its referrals look more difficult. The made-up year lacks the answers Medicare's own adjustment needs."""
import re
from collections import Counter, defaultdict
from datetime import timedelta
from math import exp, lgamma
from statistics import mean, median
from . import works_agency
from .lines import many, working
from .referral import CHECKS, NOT, both, cap
from .windows import day, moment, shift, text
from ..words import short_day

FAIR, LUCK, REPEATS, LATELY = 20, 0.05, 3, 90          # the fewest finished episodes for a share (HH-704), the share of false alarms allowed, how often a gap has to come back before anyone asks about it, and over how many days. The last two are Claude's own numbers
OWED = {"face-to-face": "the visit note about the reason for home health", "skilled-need": "what the nurse or therapist is for", "homebound": "how the patient leaves home", "order": "an order that covers what the note describes", "diagnoses": "a main reason that's specific enough", "medicines": "one medicine list", "who-signs": "who will follow and sign"}          # what an office sends. The other three checks are the agency's own to do
SHORT = {"skilled-need": "nothing said what the nurse or therapist was for", "homebound": "it didn't say how the patient leaves home", "order": "the order left out something the note describes", "diagnoses": "the main reason wasn't exact enough", "medicines": "the medicine lists didn't settle what the patient takes", "face-to-face": "the visit note wasn't there or didn't fit", "who-signs": "nobody was named to follow and sign"}
WHY = {**SHORT, "visit_note_wrong_problem": "the visit note was about something else", "visit_note_missing": "there was no visit note", "visit_note_out_of_window": "the visit note was too old or too late"}
ASK = {  # one request, in one sentence, for each thing an office can leave out (HH-705). Nothing here mentions payment or patients
    "visit_note_wrong_problem": "Could the visit note you attach be the one about the reason for home health?", "visit_note_missing": "Could your staff attach the visit note when they send the order?", "visit_note_out_of_window": "Could the visit note you attach be from the last 90 days?",
    "face-to-face": "Could your staff attach the visit note about the reason for home health?", "skilled-need": "Could the order say what the nurse or therapist is for?", "homebound": "Could the note say how the patient leaves home, and what it takes?", "order": "Could the order cover everything the note says the patient needs?",
    "diagnoses": "Could the order name the main reason as exactly as the note does?", "medicines": "Could you send one medicine list, the one the patient should follow now?", "who-signs": "Could the cover sheet name who will follow the patient and sign?"}
NAME = dict(CHECKS)

# ---- Chance

def pick(n, k): return lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1)
def deal(groups):
    """How likely each count is when the marked packets are dealt out at random inside each group. groups: [(this office's packets, marked, all packets)]"""
    out = [1.0]
    for n, k, total in groups:
        one = [exp(pick(k, i) + pick(total - k, n - i) - pick(total, n)) if n - i <= total - k else 0.0 for i in range(min(n, k) + 1)]; both_ = [0.0] * (len(out) + len(one) - 1)
        for i, p in enumerate(out):
            for j, q in enumerate(one): both_[i + j] += p * q
        out = both_
    return out
def luck(x, groups): return 1.0 if x <= 0 else min(1.0, sum(deal(groups)[x:]))          # the chance of x or more
def real(chances):
    """Which of these chances still count once how many were looked at is allowed for. {name: chance} in, the names that stand out back."""
    l = sorted(chances.items(), key=lambda t: t[1]); last = max((i for i, (_, p) in enumerate(l, 1) if p <= LUCK * i / len(l)), default=0); return {k for k, _ in l[:last]}

def compare(rows, things, candidates=None):
    """Which offices stand out, and for what. rows: [(office, group, {thing})]. An office is held against others only for packets that came the same way, from a hospital or from home,
    because a page only a hospital has can't be missing from a clinic. An office that already stands out for a thing doesn't set the standard for the rest, so it's taken out and everyone is counted again."""
    n, x, out = Counter((o, g) for o, g, _ in rows), Counter((t, o, g) for o, g, l in rows for t in l), set(); offs, groups = sorted({o for o, _, _ in rows}), sorted({g for _, g, _ in rows})
    while True:
        chances = {}
        for t in things:
            for o in offs:
                if candidates is not None and (o, t) not in candidates: continue
                rest = [y for y in offs if y == o or (y, t) not in out]; l = [(n[(o, g)], sum(x[(t, y, g)] for y in rest), sum(n[(y, g)] for y in rest)) for g in groups if n[(o, g)]]
                if deal(l)[-1] <= LUCK: chances[(o, t)] = luck(sum(x[(t, o, g)] for g in groups), l)          # an office with three packets can't prove anything either way, so it isn't counted as a look
        found = real(chances) | out
        if found == out: return out
        out = found

# ---- What each referral was, once

def book(ag, made):
    """Everything the counts below read, put together once for all of them."""
    if hasattr(ag, "partner_book"): return ag.partner_book
    checks, flags = defaultdict(dict), defaultdict(dict)
    for r in made["referral-check"]: checks[r.body["referral"]][r.body["check_id"][len(r.body["referral"]) + 1:]] = r.body
    for r in made["mismatch-referral"]: flags[r.key[:-len(r.body["flag"]) - 1]][r.body["flag"]] = r.body
    refs = {}
    for r in made["referral"]:
        b = r.body; ch = checks[r.key]; f = flags[r.key]; short = [s for s in OWED if s in ch and ch[s]["at_arrival"] not in ("met", None)]
        what = {s: next((x for x in ("visit_note_wrong_problem", "visit_note_missing", "visit_note_out_of_window") if x in f), s) if s == "face-to-face" else s for s in short}
        refs[r.key] = dict(id=r.key, patient=r.patient, branch=r.branch, body=b, office=(b["came_from"]["office"] or {}).get("id"), at=b["arrived"]["at"], landed=b["arrived"]["landed"], short=short, what=what, flags=f, checks=ch, reason=b["why_home"])
    by_patient = {x["patient"]: x for x in refs.values()}; weeks = defaultdict(list); fits = defaultdict(set)
    for r in made["clock"]:
        if r.body.get("ordered"): weeks[r.patient].append(r.body)
    for r in made["need-standing"]: r.body["stands"] == "Fits nothing" and fits[r.patient].add(r.body["words"])
    function = {r.key: r.body for r in made["function"]}; ends = {}
    for r in made["episode-goal"]:
        b = r.body
        if not b["ended"] or r.patient not in by_patient: continue
        p = ag.patients[r.patient]; f = function.get(r.key) or {}; s, e = f.get("start"), f.get("end"); last = shift(day(b["ended"]), 31); w = [x for x in weeks[r.patient] if b["started"] <= x["opened_at"][:10] <= b["ended"]]
        stays = [x for x in p.all("hospital-stays") if day(b["started"]) <= day(x["from"]) <= last and x["kind"] != "Observation"]; after = next((x for x in p.all("after-discharge") if x["discharged"] == b["ended"]), None)
        ends[r.key] = dict(id=r.key, patient=r.patient, referral=by_patient[r.patient], ended=b["ended"], ending=b["ending"], change=e["total"] - s["total"] if s and e and s["total"] is not None and e["total"] is not None else None, start=s and s["total"],
            stay=bool(stays or after and after["unplanned_hospital_stay"]), bad=bool(stays or after and after["unplanned_hospital_stay"] or b["ending"] != "the patient was discharged"), made=sum(min(int(x["made"]), int(x["ordered"])) for x in w), ordered=sum(int(x["ordered"]) for x in w), left_whole=not fits[r.patient] if b["ending"] == "the patient was discharged" else None)
    by = defaultdict(list)
    for x in ends.values(): by[x["referral"]["reason"]].append(x)
    def usual(reason, field, but=None):
        """What the agency's other patients with this reason for care did. With fewer than five of them, what everyone did."""
        l = [float(x[field]) for x in by.get(reason, ()) if x["patient"] != but and x[field] is not None]
        if len(l) < 5: l = [float(x[field]) for x in ends.values() if x["patient"] != but and x[field] is not None]
        return mean(l) if l else None
    for x in ends.values(): x["usual_change"], x["usual_stay"] = usual(x["referral"]["reason"], "change", x["patient"]), usual(x["referral"]["reason"], "stay", x["patient"])
    cache = {}
    for x in refs.values(): x["outlook"] = cache.setdefault(x["reason"], (usual(x["reason"], "change"), usual(x["reason"], "bad")))          # what's usual for this reason, known at the door
    ag.partner_book = dict(refs=refs, ends=ends, enough=len(ends) >= FAIR); return ag.partner_book

def rooms(ag):
    """What the scheduler last said is open: {(branch, discipline, the Monday): (openings, when it was said)}."""
    if not hasattr(ag, "open_rooms"): ag.open_rooms = {(r["branch"], r["discipline"], r["week_of"]): (r["openings_for_new_patients"], text(r.last_known), r.key) for r in sorted(ag.all("open-capacity"), key=lambda r: (r.last_known, r.key))}          # what was said last wins
    return ag.open_rooms
def monday(d): return d - timedelta(d.weekday())

# ---- One office, two halves (HH-703 to HH-705)

FROM_HOSPITAL = ("Hospital discharge summary", "Hospital medicine list")
def packet_patterns(refs):
    """Keep the full arrival history for the page. Compare confirmed gaps still present on the same checks.
    An uncertain reading, a settled difference and a new problem found after arrival can't establish a pattern."""
    rows, local, gaps, kinds = [], [], {}, set()
    for r in refs:
        checks = r["checks"]
        open_now = {w for s, w in r["what"].items() if checks[s]["at_arrival"] == checks[s]["result"] == NOT}
        gaps[r["id"]] = open_now
        if not r["office"]: continue
        group = "hospital" if any(d["kind"] in FROM_HOSPITAL for d in r["body"]["pages"]) else "home"
        kinds.update(open_now)
        signals = {None, *open_now} if open_now else set()
        rows.append((r["office"], group, signals))
        local.append((r["office"], (r["branch"] or "", group), signals))
    kinds = [None, *sorted(kinds)]
    candidates = compare(rows, kinds)
    # A whole branch may receive more incomplete packets. Require each candidate
    # to stand out locally too. With no comparable offices there is no basis to single one out.
    return gaps, compare(local, kinds, candidates) if candidates else set()

def reference_mix(office, ends):
    """Reasons with enough history elsewhere, and those where patients usually decline or have excess hospital risk.
    Use the same minimum of five as usual(). A single extreme change can't move the median to the other side."""
    history = defaultdict(list)
    for x in ends:
        r = x["referral"]
        if r["office"] and r["office"] != office and r["reason"]:
            history[r["reason"]].append(x)
    known = {reason for reason, cases in history.items() if len(cases) >= 5}
    total = sum(len(history[k]) for k in known)
    if total < FAIR: return set(), set()
    events = {k: sum(x["bad"] for x in history[k]) for k in known}
    all_events = sum(events.values())
    risks = real({k: luck(events[k], [(len(history[k]), all_events, total)]) for k in known})
    for k in known:
        changes = [x["change"] for x in history[k] if x["change"] is not None]
        if len(changes) >= 5 and median(changes) < -1: risks.add(k)
    return known, risks

def heavier(refs, ends):
    """Compare each office's referrals with the rest using the same reasons and exclusions on both sides.
    A referral with both risk signals counts once. Skip unknown reasons rather than counting them as low risk."""
    all_reasons, by = Counter(), defaultdict(Counter)
    for r in refs:
        if r["office"] and r["reason"]:
            all_reasons[r["reason"]] += 1
            by[r["office"]][r["reason"]] += 1
    chances, counts = {}, {}
    for office, mine in by.items():
        known, risks = reference_mix(office, ends)
        n, total = sum(mine[k] for k in known), sum(all_reasons[k] for k in known)
        if not 0 < n < total: continue
        here, marked = sum(mine[k] for k in risks), sum(all_reasons[k] for k in risks)
        chances[office] = luck(here, [(n, marked, total)])
        counts[office] = dict(here=here, of=n, elsewhere=marked - here, of_elsewhere=total - n)
    return {office: counts[office] for office in real(chances)}

def lately_taught(l, office):
    """The last three changes a clinical lead approved for one office, each once, and nothing about whose episode it was."""
    seen = {}
    for x in sorted((x for x in l if x["office"] == office and x["state"] == "approved" and x["change"]), key=lambda x: x["at"], reverse=True): seen.setdefault(x["change"], text(x["at"])[:10])
    return [dict(change=c, at=at) for c, at in list(seen.items())[:3]]
@works_agency("partner")
def offices(ag, made):
    b = book(ag, made); offs = sorted(ag.all("referral-offices"), key=lambda r: r.key); landed = {k: r for k, r in b["refs"].items() if r["landed"]}; mine = defaultdict(list); done = defaultdict(list); total = len(landed)
    for r in landed.values(): mine[r["office"]].append(r)
    for x in b["ends"].values(): done[x["referral"]["office"]].append(x)
    short_all = sum(bool(r["short"]) for r in landed.values())
    gaps, stands = packet_patterns(landed.values())
    sicker = heavier(landed.values(), b["ends"].values()) if b["enough"] else {}
    for o in offs:
        l = sorted(mine[o.key], key=lambda r: r["at"]); n = len(l); short = [r for r in l if r["short"]]; since = ag.now - timedelta(LATELY); late = [r for r in l if moment(r["at"]) >= since]
        def lines(some):
            c = Counter(w for r in some for w in r["what"].values())
            return [dict(what=w, check=next(s for r in some for s, x in r["what"].items() if x == w), words=WHY[w], count=k,
                         referrals=[r["id"] for r in some if w in r["what"].values()], unresolved=sum(w in gaps[r["id"]] for r in some),
                         stands_out=(o.key, w) in stands) for w, k in sorted(c.items(), key=lambda t: (-t[1], t[0]))]
        missing = lines(l); recent = lines(late); months = defaultdict(lambda: [0, 0])
        for r in l: m = months[r["at"][:7]]; m[0] += 1; m[1] += not r["short"]
        waits = sorted((moment(i["closed_at"]) - moment(i["opened_at"])) / timedelta(days=1) for r in l for i in r["flags"].values() if i.get("closed_at") and i.get("check") in OWED and i.get("closed_by"))
        again = [x for x in recent if x["count"] >= REPEATS]; top = next((x for x in again if x["stands_out"]), again[0] if again else None); fix = [f for f in ag.all("partner-fix") if f["office"] == o.key]
        ours = [dict(what=w, count=len(x), referrals=[r["id"] for r in x]) for w, x in (("The first visit missed its deadline", [r for r in l if "first_visit_late" in r["flags"]]), ("A start was promised in a week with nobody open", [r for r in l if empty(ag, r)])) if x]
        packet = dict(arrived=n, complete=n - len(short), missing=missing, order_and_note=sum("order_vs_note" in r["flags"] for r in l), rest=dict(arrived=total - n, complete=total - short_all - (n - len(short))), months={m: dict(arrived=a, complete=c) for m, (a, c) in sorted(months.items())}, days_to_settle=round(median(waits), 1) if waits else None, settled=len(waits),
            unresolved=sum(bool(gaps[r["id"]]) for r in l), stands_out=(o.key, None) in stands or any(x["stands_out"] for x in missing), share=n >= FAIR)
        yield o.key, None, o["branch"], dict(office=o.key, name=o["name"], kind=o["kind"], branch=o["branch"], contact=o["contact"], route=o["route"], rep=o["rep"], packet=packet, episodes=episodes(o, l, done[o.key], b, sicker.get(o.key)), ours=ours,
            one_fix=dict(what=top["what"], check=top["check"], count=top["count"], of=len(late), since=text(since)[:10], words=f"{cap(top['words'])} in {top['count']} of the last {many(len(late), 'packet')}.", ask=ASK[top["what"]], referrals=top["referrals"]) if top else None, fixes=[fixed(f, l, ag) for f in fix], doctors=doctors(l),
            taught=lately_taught([x for p in ag.patients.values() for x in p.all("loop-lesson")], o.key), decided=dict(Counter(r["body"]["status"] for r in l)), last=l[-1]["at"] if l else None, first=l[0]["at"] if l else None)

def episodes(o, l, done, b, case_mix):
    """How this office's patients did against what's usual for patients like them. No share at all under 20 finished (HH-704)."""
    n = len(done); out = dict(finished=n, shown=n >= FAIR, needs=FAIR, referrals=[x["referral"]["id"] for x in done], sicker=bool(case_mix), case_mix=case_mix, reasons=[[w, k] for w, k in Counter(r["reason"] or "Not said" for r in l).most_common()])
    hold = [r for r in l if r["outlook"][0] is not None and r["outlook"][0] <= 1]; everyone = list(b["refs"].values()); out["holds"] = dict(here=len(hold), of=len(l), elsewhere=sum(r["outlook"][0] is not None and r["outlook"][0] <= 1 for r in everyone) - len(hold), of_elsewhere=len(everyone) - len(l))          # patients who came for a reason where holding steady is the usual result, or losing ground is
    if n < FAIR: return dict(out, why=f"{cap(many(n, 'episode'))} finished. FAITH shows no share under {FAIR}, because two or three patients would swing it.")
    f = [x for x in done if x["change"] is not None and x["usual_change"] is not None]; w = [x for x in done if x["left_whole"] is not None]
    return dict(out, function=dict(scored=len(f), change=round(mean(x["change"] for x in f), 1), usual=round(mean(x["usual_change"] for x in f), 1)) if len(f) >= FAIR else None, hospital=dict(count=sum(x["stay"] for x in done), of=n, usual=round(sum(x["usual_stay"] for x in done), 1)),
        visits=dict(made=sum(x["made"] for x in done), ordered=sum(x["ordered"] for x in done)), left_whole=dict(count=sum(x["left_whole"] for x in w), of=len(w)), compared_with="the agency's own patients with the same reason for care. Medicare's own adjustment needs answers this record doesn't hold")

def doctors(l):
    """The doctor who referred and the doctor who signs are two different people as often as not, so each is counted by themselves."""
    def count(k): c = Counter((d["id"], d["name"], d["title"]) for r in l for d in [r["body"]["came_from"][k]] if d); return [dict(id=i, name=n, title=t, referrals=x) for (i, n, t), x in sorted(c.items(), key=lambda y: (-y[1], y[0]))]
    return dict(referring=count("referring"), will_sign=count("will_sign"))

def fixed(f, l, ag):
    """One request a person sent, and the same count since. It takes a month and five packets to say anything."""
    sent = moment(f["sent_at"]) if f["sent_at"] else None; body = {k: f[k] for k in ("office", "what", "check", "ask", "by", "at", "sent_at", "sent_by", "how", "before", "of", "stopped")}; body["key"] = f.key
    if not sent: return dict(body, state="waiting", says="Nobody has sent it yet.")
    since = [r for r in l if moment(r["at"]) > sent]; back = [r for r in since if f["what"] in r["what"].values()]; due = shift(sent.date(), 30); body.update(check_on=text(due), after=len(back), of_after=len(since), referrals=[r["id"] for r in back])
    if ag.today < due: return dict(body, state="watching", says=f"The same count comes on {short_day(due)}. So far it's {len(back)} of {len(since)}.")
    if len(since) < 5: return dict(body, state="too few", says=f"Only {many(len(since), 'packet')} came in since {short_day(sent)}. That's too few to say.")
    was, now = f["before"] / f["of"], len(back) / len(since); word = "worked" if now <= was / 2 else "helped some" if now < was else "didn't help"
    return dict(body, state=word, says=f"It {word}. It was {f['before']} of {f['of']} before, and it's {len(back)} of {len(since)} since.")

# ---- What became of each one, once (EX02, EX07, HH-702)

ENDED = (("No capacity", r"no \w+ open"), ("Patient choice", r"chose another|said no to home health"), ("Outside our area", r"outside the area"), ("Coverage", r"out of network|open with another agency|not active"), ("Not home health", r"more hours of care|leaves home every day|doesn'?t need|does not need"))
OUTCOMES = ["Admitted", *(n for n, _ in ENDED), "Another reason", "No reason written down", "Still pending"]
def outcome(x):
    """One outcome for each referral. A patient who chose somebody else is never counted as a place we didn't have, and what nobody knows yet stays pending."""
    if x["status"] == "waiting" or x["status"] == "accepted" and not (x["first_visit_due"] or {}).get("done_at"): return "Still pending"
    if x["status"] == "accepted": return "Admitted"
    return next((n for n, r in ENDED if re.search(r, x["reason"] or "", re.I)), "Another reason" if x["reason"] else "No reason written down")

@works_agency("referral-line")
def daily(ag, made):
    """One short line for each referral, for the day's counts by branch and office. Nothing in it is about how an office's patients did, so the people who accept referrals can have it."""
    b = book(ag, made)
    for r in b["refs"].values():
        x = r["body"]; due = x["first_visit_due"] or {}; seen = due.get("done_at")
        yield r["id"], r["patient"], r["branch"], dict(referral=r["id"], patient=r["patient"], branch=r["branch"], office=r["office"], office_name=(x["came_from"]["office"] or {}).get("name"), came=r["at"], day=r["at"][:10], status=x["status"], decided_at=x["decision"]["at"], outcome=outcome(x), why=x["reason"] if x["status"] != "accepted" else None, due=due.get("at"), started=seen, ordered_day=due.get("counted_from") == "the ordered start date",
            late="first_visit_late" in r["flags"], time_conflict=due.get("time_conflict", False), waiting_for=[OWED.get(g_["check"]) or g_["words"] for g_ in x["gaps"]][:3] if not seen and x["status"] in ("waiting", "accepted") else [])

# ---- What was promised, and what happened (HH-706, HH-707, HH-710)

def empty(ag, r):
    """The disciplines this start was promised for that had nobody open that week, by the promise itself or by the scheduler's own record."""
    p = r["body"]["promised"]
    if not p: return []
    week = text(monday(day(p["start"]))); room = rooms(ag); said = [d for d in p["disciplines"] or [] if room.get((r["branch"], d, week), (None,))[0] == 0]
    return said or (list(p["disciplines"] or []) if p["openings"] == 0 else [])

SERVICES = {"SN": "nurse", "PT": "physical therapist", "OT": "occupational therapist", "ST": "speech therapist", "MSW": "social worker", "AIDE": "aide"}
def line(ag, r, b):
    """One referral from the promise to the result, in five steps, with each weak spot on the side it belongs to. No name and nothing about the patient's health, because both sides open the same line."""
    x = r["body"]; p = x["promised"]; due = x["first_visit_due"] or {}; seen = due.get("done_at"); none = empty(ag, r); sales, care = [], []; end = next((e for e in b["ends"].values() if e["referral"] is r), None); status = x["status"]
    gap = (moment(seen).date() - day(p["start"])).days if p and seen else None; never = bool(p) and not seen and status != "accepted" and status != "waiting"
    if none: sales.append(f"Promised a {both(SERVICES.get(d, d) for d in none)} for a week with nobody open")
    if status == "accepted, not admitted": sales.append("The agency went out and couldn't admit the patient")
    if "first_visit_late" in r["flags"]: care.append(f"The first visit was {due.get('late_by') or 'past its time'}" + (" late" if due.get("late_by") else ""))
    elif gap and gap > 0: care.append(f"The first visit came {many(gap, 'day')} after the promised day")
    if status == "declined" and not x["reason"]: care.append("Declined with no reason written down")
    if p and x["decision"]["at"] and (moment(x["decision"]["at"]) - moment(x["arrived"]["at"])) > timedelta(hours=24): care.append("The office waited more than a day for an answer")
    steps = [dict(step="Promised", words=f"{short_day(p['start'])}, {both(SERVICES.get(d, d) for d in p['disciplines'])}" if p else "No start was promised", by=p and p["by"]), dict(step="Arrived", words="The packet was complete" if not r["short"] else f"{cap(many(len(r['short']), 'thing'))} missing", missing=[OWED[s] for s in r["short"]], at=x["arrived"]["at"]),
        dict(step="Staff", words="Nobody was open for the " + both(SERVICES.get(d, d) for d in none) if none else "Someone was open" if p else "Not looked at, because nothing was promised"), dict(step="Started", words=short_day(seen) if seen else {"declined": "Declined", "accepted, not admitted": "Not admitted", "waiting": "Waiting on a decision"}.get(status, "Not yet"), at=seen, late="first_visit_late" in r["flags"], apart=gap),
        dict(step="Result", words="Care finished" if end else "In care" if seen and status == "accepted" else "No care" if status in ("declined", "accepted, not admitted") else "Not started")]
    return dict(referral=r["id"], office=r["office"], office_name=(x["came_from"]["office"] or {}).get("name"), branch=r["branch"], came=x["arrived"]["at"], decided=x["decision"], reason=x["reason"] if status == "declined" else None, status=status, promised=p, no_staff=none, steps=steps, sales=sales, care=care, outcome=outcome(x), started=seen, apart=dict(never=never, days=abs(gap) if gap is not None else None, no_staff=bool(none), missing=len(r["short"])))

@works_agency("promise-line")
def shared(ag, made):
    b = book(ag, made)
    for r in b["refs"].values(): yield r["id"], r["patient"], r["branch"], line(ag, r, b)

@works_agency("mismatch-promise")
def promised_nobody(ag, made):
    """A start was promised for a week with nobody open (HH-707). It stays open until both leads agree on what changes."""
    b = book(ag, made); agreed = {k: w for w in ag.all("partner-week") if w["sales_yes"] and w["care_yes"] for k in w["referrals"] or []}
    for r in b["refs"].values():
        none = empty(ag, r)
        if not none: continue
        p = r["body"]["promised"]; w = agreed.get(r["id"]); rec = ag.patients[r["patient"]].one("promises"); week = monday(day(p["start"])); room = rooms(ag).get((r["branch"], none[0], text(week)))
        yield f"{r['id']}-promise_without_staff", r["patient"], r["branch"], dict(flag="promise_without_staff", stage="referral", sentence=f"A start on {short_day(p['start'])} was promised with a {both(SERVICES.get(d, d) for d in none)}, and nobody was open the week of {short_day(week)}.", who="Business development and the clinical lead", also=[], interrupts=False, opened_at=text(rec.first_known), due=text(shift(week, 7)), closes_with="Both leads agree on what changes",
            state="closed" if w else "open", closed_at=text(w.last_known) if w else None, closed_by=dict(what=f"Both leads agreed: {w['change']}", record=["partner-week", w.key], at=text(w.last_known)) if w else None, check=None, pages=[], family=None,
            four_voices=dict(order={"blank": "An order doesn't promise a start"}, documentation={"says": f"Promised {short_day(p['start'])} with {many(p['openings'], 'opening')} that week", "from": "The promise", "at": text(rec.first_known)}, clinician={"says": f"First visit {short_day(r['body']['first_visit_due']['done_at'])}", "from": "The visit record", "at": r["body"]["first_visit_due"]["done_at"]} if (r["body"]["first_visit_due"] or {}).get("done_at") else {"blank": "Nobody from the agency has seen the patient yet"}, twins={"says": f"{room[0]} open that week" if room else "The scheduler's record for that week isn't in yet", "from": "The openings the scheduler keeps", "at": room[1] if room else text(ag.now)}))

def far(x):
    """How far apart the promise and the result were, worst first: never started, then the days between, then nobody open, then what was missing from the packet."""
    a = x["apart"]; return (-a["never"], -(a["days"] or 0), -a["no_staff"], -a["missing"], x["referral"])
COUNTS = {"empty": "Starts promised with nobody open", "late": "First visits after the promised day", "short": "Packets that came with something missing", "never": "Promised starts that never happened"}
def counted(lines): return dict(empty=sum(x["apart"]["no_staff"] for x in lines), late=sum((x["steps"][3]["apart"] or 0) > 0 for x in lines), short=sum(x["apart"]["missing"] > 0 for x in lines), never=sum(x["apart"]["never"] for x in lines), promised=len(lines))

@works_agency("partner-five")
def five(ag, made):
    """Each finished week, the five referrals where the promise and the result were furthest apart, the same five for both leads, and what became of the change they agreed on the week before (HH-710)."""
    b = book(ag, made); weeks = defaultdict(list); agreed = {(w["branch"], w["week"]): w for w in ag.all("partner-week")}
    for r in b["refs"].values():
        if r["body"]["promised"]: weeks[(r["branch"], monday(day(r["body"]["promised"]["start"])))].append(line(ag, r, b))
    for branch in sorted({k[0] for k in weeks}):
        mine = sorted(w for z, w in weeks if z == branch); w = mine[0]; before = None
        while w <= monday(ag.today) - timedelta(7):
            l = weeks.get((branch, w), []); worst = [x for x in sorted(l, key=far) if any((x["apart"]["never"], x["apart"]["days"], x["apart"]["no_staff"], x["apart"]["missing"]))][:5]; a = agreed.get((branch, text(w))); now = counted(l); last = None
            if before and before[0]["change"]: k = before[0]["counts"]; was = before[1][k] if k in COUNTS else None; last = dict(week=before[0]["week"], change=before[0]["change"], by=before[0]["by"], counts=k, was=was, now=now.get(k), says="Nobody picked a count for it, so only the two leads can say." if was is None else f"{COUNTS[k]}: {was} of {before[1]['promised']} that week, {now[k]} of {now['promised']} the week after. " + ("Fewer." if now[k] < was else "No change." if now[k] == was else "More."))
            yield f"{branch}:{text(w)}", None, branch, dict(branch=branch, week=text(w), ended=text(shift(w, 6)), five=worst, counts=now, last=last, agreed=a and {k: a[k] for k in ("change", "counts", "by", "by_name", "at", "sales_yes", "care_yes")})
            before = (a, now) if a else None; w = shift(w, 7)

@works_agency("opening")
def openings(ag, made):
    """The openings by branch, discipline and week, with how old each answer is (HH-707). An opening isn't a booking until a scheduler says so."""
    b = book(ag, made); week = monday(ag.today); taken = Counter()
    for r in b["refs"].values():
        p = r["body"]["promised"]
        if p and moment(r["body"]["arrived"]["at"]) >= moment(week) and not (r["body"]["first_visit_due"] or {}).get("done_at"):
            for d in p["disciplines"] or []: taken[(r["branch"], d, text(monday(day(p["start"]))))] += 1
    for (branch, d, w), (n, at, key) in sorted(rooms(ag).items()):
        if day(w) < week: continue
        yield f"{branch}:{d}:{w}", None, branch, dict(branch=branch, discipline=d, name=SERVICES.get(d, d), week=w, open=n, promised_since=taken[(branch, d, w)], said_at=at, hours_old=round((ag.now - moment(at)) / timedelta(hours=1), 1), record=["open-capacity", key])

@works_agency("opening-desk")
def opening_desk(ag, made):
    """Whose word the openings are, and their work number, for a week nobody has posted (HH-707)."""
    for branch in sorted({r["branch"] for r in ag.all("open-capacity")}):
        r = next((r for r in sorted(working(ag), key=lambda r: r.key) if r["role"] == "Scheduler" and r["branch"] == branch), None)
        if r: yield branch, None, branch, dict(branch=branch, name=f"{r['first']} {r['last']}", phone=r["phone"])

# ---- Is anyone being turned away? (HH-709)

AGES = ((0, 65, "Under 65"), (65, 75, "65 to 74"), (75, 85, "75 to 84"), (85, 200, "85 and over"))
@works_agency("acceptance")
def acceptance(ag, made):
    """The share accepted in the last 30 days against everything before, for each group. Only a drop that luck wouldn't explain is told, and the count always shows, because a small group can move by chance."""
    b = book(ag, made); since = ag.now - timedelta(30); groups = defaultdict(lambda: ([], []))
    kinds = {r.key: r["kind"] for r in ag.all("payers")}; outlooks = sorted(r["outlook"][0] for r in b["refs"].values() if r["outlook"][0] is not None)
    for r in b["refs"].values():
        x = r["body"]; info = ag.patients[r["patient"]].info
        if x["status"] == "waiting" or not x["decision"]["at"]: continue
        no = x["status"] == "declined"; late = moment(x["decision"]["at"]) >= since; age = info and info["age"]; o = r["outlook"]
        for kind, value in (("Payer", kinds.get((info or {})["payer_id"]) if info else None), ("Reason for care", r["reason"]), ("Age", next((n for a, z, n in AGES if age is not None and a <= age < z), None)), ("How sick", None if o[0] is None else "Usually loses ground" if o[0] < -1 else "Usually holds steady" if o[0] <= 1 else "Usually gains"), ("Branch", r["branch"])):
            if value: groups[(kind, value)][late].append((r["id"], no))
    chance = {}
    for k, (was, now) in groups.items():
        if now: chance[k] = luck(sum(x[1] for x in now), [(len(now), sum(x[1] for x in was + now), len(was) + len(now))])
    told = real(chance)
    for k, (was, now) in groups.items():
        no = [i for i, x in now if x]; dropped = k in told and len(no) >= REPEATS
        yield f"{k[0]}:{k[1]}", None, None, dict(group=k[0], value=k[1], before=dict(decided=len(was), accepted=sum(not x for _, x in was)), lately=dict(decided=len(now), accepted=sum(not x for _, x in now), since=text(since)), dropped=dropped, declined=no, ran_at=text(ag.now), words=f"{len(no)} of {len(now)} declined in the last 30 days. Before that, {sum(x for _, x in was)} of {len(was)}.")
