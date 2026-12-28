"""What happens between the visits (specs/24, HH-672 to 694). Each of these reads the clocks and the records, and settles nothing itself:

    visit-gap         a visit that was ordered or on the schedule, and nothing says it happened or why not
    approval-request  the next request to a plan, opened when the number left reaches the plan's own mark
    medicine-line     one medicine on the hospital's list, the office's list and in the home
    supply-need       something that was ordered, whether it's in the home, and the first visit that needs it
    hospital-path     one hospital stay, from the day the agency heard to the visit after
    renewal           the period that's running, its five-day window and what the packet still needs
    way-out           the end of care: what's done before it, the 31 days after it and what keeps the page open
    coverage-check    when coverage was last checked, what changed and when it's due again
    concern           what anybody noticed about this patient, one line for each thing however many people said it

FAITH proposes a hold, a request or a question. A person sends it. Nothing here cancels a visit, ends care or picks a medicine."""
import csv, functools, os, re
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from . import works, works_agency
from .chart_alerts import alerts as chart_alerts
from .lines import CHART, book, clinician, desk, lower, many, person, shift, text
from .needs import pattern
from .visits import item, made, papers, voice
from ..rules import library
from ..rules.dates import add, day, episode_day
from ..rules.library import NoRule
from ..words import DISCIPLINE, VISIT, a, short_day

LATE = ("overdue", "done late")
def monday(d): return shift(d, -d.weekday())
def limit(ag, name, start):
    """When a limit from the library runs out, or None when no version covers that day."""
    try: return ag.rules.due(name, start, day(start))
    except NoRule: return None

# ---- Ordered, scheduled and done (HH-674)

def here(b, d, first): return any(w[2]["here"] or any(x["discipline"] == d and w[0] <= day(x["by"]) <= shift(w[0], 6) for x, _ in b.extras(ep)) for ep in b.eps[-1:] for w in ep.plan.get(d, ()) if text(w[0]) == first)
@works("visit-gap")
def gaps(p, ag):
    """Late visits with no word at all, weeks that came up short, and this week's visits that nobody has given a day."""
    if p.bad: return
    b = book(p, ag); clocks = {r.key.split(":", 1)[1]: r.body for r in p.made["clock"]}; named = set()
    for v in b.visits:
        c = clocks.get(f"missed:{v.key}")
        if v["status"] != "scheduled" or not c or c["state"] != "overdue": continue
        d = day(v["date"]); named.add((v["discipline"], v.key)); who = ag.name(v["staff_id"])
        ep = next((e for e in reversed(b.eps) if e.soc <= d), None)
        order = next((o.key for start, n, o in reversed(ep.plan.get(v["discipline"], ())) if n and start <= d <= shift(start, 6)), None) if ep else None
        yield f"{p.id}:{v.key}", dict(patient=p.id, kind="no word", discipline=v["discipline"], visit=v.key, visit_type=v["visit_type"], date=v["date"], staff=v["staff_id"], count=1, opened_at=text(shift(d, 1)), week=None, episode_start=ep and text(ep.soc), order=order,
            what=f"{VISIT.get(v['visit_type'], 'Visit')} on {short_day(v['date'])}", why=f"It was on {who or 'nobody'}'s schedule. There's no note and no reason, so nobody can say if it was made.", closes="The note, the reason it wasn't made, or a new day")
    for k, c in clocks.items():
        if not k.startswith("visits:") or c.get("ordered") is None or c["state"] not in ("overdue", "open", "due soon"): continue
        _, d, first = k.split(":"); a_, z = day(first), day(c["due"]); mine = [v for v in b.visits if v["discipline"] == d and a_ <= day(v["date"]) <= z]; quiet = sum(v.key == n for v in mine for _, n in named); short = int(c["ordered"]) - int(c["made"]) - int(c["missed"])
        base = dict(patient=p.id, discipline=d, visit=None, visit_type={"SN": "NURSE", "AIDE": "AIDE"}.get(d, "THERAPY"), week=[text(a_), text(z)], staff=c["owner"], ordered=int(c["ordered"]), made=int(c["made"]), missed=int(c["missed"]))
        if c["state"] == "overdue" and short > quiet:          # the ones with no word are above, each by itself
            missed = [key for source, key in c["based_on"] if source == "visits" and p.get(source, key)["status"] == "missed"]
            yield f"{p.id}:{d}:{first}", dict(base, kind="short week", date=None, count=short - quiet, opened_at=text(shift(z, 1)), episode_start=c["episode_start"], order=c["based_on"][0][1], missed_visits=missed, what=f"{many(short - quiet, DISCIPLINE[d].lower() + ' visit')} short in the week of {short_day(a_)}", why=c["why"], closes="The reason it wasn't made, or an order that changes how often")
        elif c["state"] in ("open", "due soon") and (z <= shift(monday(p.today), 6) or here(b, d, first)):          # the whole week is on the schedule by now, or the order was written here and its visits get their days here
            on_it = sum(v["status"] == "scheduled" and day(v["date"]) >= p.today for v in mine); need = short - quiet - on_it; ending = any(v["status"] == "scheduled" and (v["visit_type"] == "DC" or v["discipline"] == d and v["visit_type"] == "DISC_DC") for v in b.visits); away = any(s.counts is not False and not s.back for s in b.stays)
            if need > 0 and not ending and not away: yield f"{p.id}:{d}:{first}", dict(base, kind="no day yet", date=None, count=need, scheduled=on_it, opened_at=text(p.today), what=f"{many(need, DISCIPLINE[d].lower() + ' visit')} with no day yet", why=f"The order asks for {c['ordered']} by {short_day(z)}. {'None are' if int(c['made']) == 0 else c['made'] + (' is' if int(c['made']) == 1 else ' are')} made and {on_it or 'none'} {'is' if on_it == 1 else 'are'} on the schedule." + (f" The doctor wants one by {short_day(w[0])}." if (w := b.waits(b.eps[-1], d, a_, z)) else ""), closes="A day and a person, or the reason it can't be made")

# ---- Approvals (HH-673)

@works("approval-request")
def approvals(p, ag):
    """One for each plan that approves by number. The request opens on the visit that brings the number left down to the plan's mark, and
    only signed notes go with it."""
    if p.bad: return
    said = papers(p); docs = {d.key: d for d in p.all("documents")}
    for r in p.made["plan-answer"]:
        c = r.body
        if c["pays"] != "first" or not c.get("approved"): continue
        asks = sorted((x for x in p.all("authorizations") if x["payer_id"] == c["payer_id"]), key=lambda x: (x["asked"], x.key)); last = p.get("authorizations", c["auth_id"])
        try: rule = ag.rules.payer(c["payer_id"], p.today)
        except NoRule: continue
        mark = rule.data.get("ask_again_when_left")
        if last is None or mark is None: continue
        mine = [v for v in made(p) if last["first_day"] <= v["date"] <= (last["last_day"] or "9999") and v["visit_type"] not in ("NOT_ADMITTED",)][:c["approved"]]; at = c["approved"] - int(mark)
        if len(mine) < max(at, 1): continue
        opened = mine[max(at, 1) - 1]; after = next((x for x in asks if x.key != last.key and x["asked"] >= opened["date"] and x["asked"] > last["asked"]), None); sent = p.get("outside-request", f"{p.id}:approval:{last.key}")
        if not after and not sent and c["state"] in ("fine", "not needed"): continue          # nothing more is ordered, so nothing more is asked for
        notes = [dict(visit=v.key, doc=v["note_id"], date=v["date"], who=v["staff_id"], kind=v["visit_type"], signed=bool(v["note_id"] in docs and docs[v["note_id"]]["signed_at"])) for v in mine]; ready = [n for n in notes if n["signed"]]; left = [n for n in notes if not n["signed"]]
        # A request confirmed in utilization review might have no separate authorization record yet.
        # Never offer to send a second request, or invent a transmission date for a reported one.
        state = "answered" if after and after["answered"] else "sent" if after or sent or c["waiting"] else "waiting for notes" if not ready else "ready"
        yield f"{p.id}:{last.key}", dict(patient=p.id, payer_id=c["payer_id"], payer=c["payer"], auth_id=last.key, approved=c["approved"], used=c["used"], left=c["left"], mark=int(mark), opened_at=opened["date"], opened_by=f"{c['approved'] - max(at, 1)} left after the visit on {short_day(opened['date'])}", last_approved=mine[c["approved"] - 1]["date"] if len(mine) >= c["approved"] else None,
            ask_by=c["ask_by"], past=c["over"], state=state, notes=ready, unsigned=left, sent=sent and sent["sent_at"] or after and after["asked"], next=c["next"])

# ---- Two accounts of one goal, and the two flags that come from the counts

GOAL = re.compile(r"\bgoal of ([^:.;\n]{4,60}): (not met|met)\b([^.;\n]*)", re.I)
@works("mismatch-between")
def mismatches(p, ag):
    if p.bad: return
    for r in p.made["visit-gap"]:
        g = r.body
        if g["kind"] == "no day yet": continue
        # A later admission can have a different order for the very same discipline.
        o = p.get("orders", g["order"])
        evidence = {k: g[k] for k in ("discipline", "episode_start", "order", "week", "count", "ordered", "made", "missed", "missed_visits") if k in g}
        yield item(p, "ordered_visit_not_made", f"{g['what']}. {g['why']}", dict(order=voice(o["text"].split(". Goals")[0][:200], o["kind"], o["taken"])) if o else {}, "Scheduler", g["closes"], g["opened_at"], g["visit"], key=r.key, gap=r.key, **evidence)
    for r in p.made["plan-answer"]:
        c = r.body; over = [v for k in c["over"] if (v := p.get("visits", k))]
        if over: yield item(p, "visits_past_approval", c["next"], dict(order=voice(f"{c['approved']} visits approved", c["payer"], c["first_day"])) if c.get("approved") else {}, "Authorization clerk", "The plan's written approval, or the visits come off the claim", min(v["date"] for v in over), over[0].key, key=r.key, visits=[v.key for v in over])
    said = papers(p); told = defaultdict(list); swapped = {d["replaces"] for d in p.all("documents") if d["replaces"]}; walks = [r.body for r in p.made["reading"] if r.body["values"].get("walked")]
    for v in made(p):
        if v.key not in said or said[v.key][1].key in swapped: continue
        for m in GOAL.finditer(said[v.key][0]): told[m[1].lower().strip()].append((v, m[2].lower() == "met", m[0].strip()))
    for goal, l in told.items():
        feet = re.search(r"walk\w* (\d+) feet", goal)
        for v, met, words in l:
            if not met: continue
            no = next(((x, w) for x, y, w in reversed(l) if not y and x["date"] <= v["date"] and x["staff_id"] != v["staff_id"]), None); far = max((w for w in walks if w["date"] <= v["date"] and (not no or w["date"] > no[0]["date"])), key=lambda w: w["date"], default=None) if feet else None
            if far and float(far["values"]["walked"]) >= float(feet[1]): continue          # somebody measured it after that, so it was met
            if not no and not far: continue
            x, other = no if no and not far else (p.get("visits", far["visit"]), f"Walked {far['values']['walked']} feet"); who, them = ag.name(v["staff_id"]), ag.name(x["staff_id"]); odd = next((w["values"]["walked"] for w in walks if w["visit"] == x.key and feet and float(w["values"]["walked"]) >= float(feet[1])), None)
            yield item(p, "goal_said_met_and_not_met", f"{who} wrote “{words}” on {short_day(v['date'])}. {them} wrote “{other}” on {short_day(x['date'])}, and nobody has measured it since." + (f" That same note also says {odd} feet." if odd else ""), dict(clinician=voice(words, who, v["date"]), documentation=voice(other, them, x["date"])), "Patient care manager", "A new measurement, or a corrected note", v["date"], v.key, key=f"{v.key}-goal")
            break

# ---- Three medicine lists (HH-677)

@works("medicine-line")
def medicines(p, ag):
    if p.bad: return
    from ..reading import packet
    ref = next((r.body for r in p.made["mismatch-referral"] if r.body["flag"] == "medicine_lists_disagree"), None); docs = sorted(p.all("documents"), key=lambda d: (d["dated"] or "", d.key)); page = {k: next((d for d in reversed(docs) if d["kind"] == n), None) for k, n in (("hospital", "Hospital medicine list"), ("office", "Office medicine list"))}
    sent = {q["about"]: dict(at=q["sent_at"], by=q["name"], question=q.key) for q in p.all("doctor-question") if q["about"] and q["sent_at"]}          # whoever sent it, the question is out
    def quote(d, name):
        l = [x.strip(" .") for x in re.split(r"[;\n]|\. ", (d and d["text"] or "").split(": ", 1)[-1]) if name in x.lower()]; return l[0] if l else None
    for m in p.all("medicines"):
        words = m["medicine"] or ""; name = m["name"] or re.split(r"\s+\d|,", words)[0].strip().lower(); known = packet.MEDICINES.get(name, {}); h, o, home = m["on_hospital_list"], m["on_office_list"], m["in_the_home"]
        if h is None and page["hospital"]: h = bool(quote(page["hospital"], name))
        lists = [x for x in (h, o) if x is not None]; asked = m["asked"] or sent.get(m.key)
        settled = m["settled"] or (dict(at=ref["closed_at"], by=ref["closed_by"].get("what") if ref.get("closed_by") else None, words="Settled with the prescriber's office", doc=(ref.get("closed_by") or {}).get("doc_id")) if ref and ref["state"] == "closed" and len(set(lists)) > 1 else None)
        after = m["home_after"] == ((m["settled"] or {}).get("at") or m["stopped"]) if m["settled"] or m["stopped"] else bool(settled) and str(m["home_at"] or "")[:16] > str(settled["at"])[:16]          # what's in the home was looked at after somebody had settled it or stopped it
        odd = home is True and bool(m["home_apart"] or after and m["stopped"]); again = odd and after; apart = len(set(lists)) > 1 or bool(m["dose_apart"]) or home is False and any(lists) or home is True and lists and not any(lists) or odd; asked = None if again and asked and str(asked["at"])[:16] <= str(m["home_at"])[:16] else asked
        said = {k: dict(on=bool(on), words=m[k + "_words"], doc=m[k + "_doc"], dated=(d := m[k + "_doc"] and p.get("documents", m[k + "_doc"])) and d["dated"]) for k, on in (("hospital", h), ("office", o)) if m["from_packet"] and on is not None}
        known_at = again and m.known("home_after") or m.known("on_hospital_list") or m.first_known
        report = (ref or {}).get("reports", {}).get(name)
        opened, reopened = text(known_at), str(m["home_at"])[:16] if again else None
        if report and ref["state"] == "open":
            opened = report["at"] if settled or not apart else min(opened, report["at"])
            if settled: reopened = report["at"]
            if asked and str(asked["at"])[:16] < report["at"][:16]: asked = None
            apart = True
        elif report and not apart:
            opened, apart = report["at"], True
            settled = settled or dict(at=ref["closed_at"], by=(ref.get("closed_by") or {}).get("what"), words="The reported difference was resolved", doc=(ref.get("closed_by") or {}).get("doc_id"))
        else: report = None
        yield m.key, dict(patient=p.id, medicine=words, name=name, group=known.get("group") or "", high_risk=str(known.get("high_risk")).lower() == "true", hospital=said.get("hospital") if m["from_packet"] else None if not page["hospital"] and h is None else dict(on=bool(h), words=quote(page["hospital"], name), doc=page["hospital"] and page["hospital"].key, dated=page["hospital"] and page["hospital"]["dated"]),
            office=said.get("office") if m["from_packet"] else None if m["found_there"] and o is None else dict(on=bool(o), words=quote(page["office"], name), doc=page["office"] and page["office"].key, dated=page["office"] and page["office"]["dated"]), home=dict(on=home, last_filled=m["last_filled"], at=text(m.known("in_the_home")), words=m["home_words"], apart=bool(odd)) if home is not None else None, dose=bool(m["dose_apart"]),
            apart=bool(apart), settled=settled, stopped=m["stopped"], now=m["now"], asked=asked, opened_at=opened, again=reopened, state="agree" if not apart else "settled" if settled and not reopened else "asked" if asked else "open", **({"report": report} if report else {}))

# ---- Supplies (HH-678)

@works("supply-need")
def supplies(p, ag):
    """There, on the way or missing, and the first visit it matters to."""
    if p.bad: return
    ahead = sorted((v for v in p.all("visits") if v["status"] in ("scheduled", "done")), key=lambda v: (v["date"], v["start"] or ""))
    for s in p.all("supplies"):
        if s["dropped"]: continue          # somebody said it isn't needed any more, and why
        need, came = s["needed_by"], s["arrived"]; it = next((v for v in ahead if need and v["date"] >= need and v["discipline"] not in ("AIDE", "MSW") and v["role"] != "AIDE"), None) or next((v for v in ahead if need and v["date"] >= need), None)
        state = "there" if came else "asked" if not s["ordered"] else "missing" if need and need <= p.today.isoformat() else "on the way"
        yield s.key, dict(patient=p.id, item=s["item"], supplier=(s["supplier"] or "").replace(" (made up)", ""), ordered=s["ordered"], needed_by=need, arrived=came, state=state, asked=(s["asked"] or "")[:10] or None, asked_by=s["asked_by"], why=s["why"], late=bool(came and need and came > need or state == "missing" or state == "asked" and need and need <= p.today.isoformat()), visit=it and it.key, visit_date=it and it["date"], short=bool(it and (not came or came > it["date"])))

def in_the_home(p, on):
    """What a visit that day has to work with: each supply ordered for it or before it, as it stands."""
    out = []
    for r in p.made["supply-need"]:
        s = r.body
        if s["arrived"] and s["arrived"] < text(shift(day(on), -13)): continue          # it came long before, so it isn't news
        if s["state"] in ("on the way", "asked") and s["needed_by"] and s["needed_by"] > text(shift(day(on), 7)): continue
        out.append(dict(supply=r.key, item=s["item"], state=s["state"], needed_by=s["needed_by"], arrived=s["arrived"], words=f"Came {short_day(s['arrived'])}" if s["arrived"] else f"Asked for {short_day(s['asked'])}. Nobody has ordered it yet" if s["state"] == "asked" else f"Needed by {short_day(s['needed_by'])}. It isn't here" if s["state"] == "missing" else f"Ordered {short_day(s['ordered'])}, needed by {short_day(s['needed_by'])}" if s["needed_by"] else f"Ordered {short_day(s['ordered'])}"))
    return sorted(out, key=lambda x: ("missing", "asked", "on the way", "there").index(x["state"]))

# ---- The hospital, and home again (HH-679, HH-680)

HOME, AWAY, OUT, REVIEW, BACK = range(5)          # the five steps on the path
@works("hospital-path")
def stays(p, ag):
    if p.bad: return
    b = book(p, ag); clocks = {r.key: r.body for r in p.made["clock"]}; lists = sorted((d for d in p.all("documents") if "medicine list" in (d["kind"] or "").lower()), key=lambda d: d["dated"] or "")
    for s in b.stays:
        r, k = s.rec, s.rec.key; c = {n: clocks.get(f"{p.id}:{n}:{k}") for n in ("transfer", "transfer-summary", "resumption", "first-visit", "hospital")}; back = c["resumption"] or c["first-visit"]
        kept = r["hold"]; stands = set((kept or {}).get("stands") or ()); empty = [v for v in b.visits if v["status"] == "scheduled" and not v["arrived"] and v.key not in stands and s.start <= day(v["date"]) and (not s.back or day(v["date"]) < s.back) and day(v["date"]) >= day(s.knew)]; held = [v for v in b.visits if v["status"] == "held" and v["held_for"] == k]
        hold = "none" if s.counts is False else "ask" if empty else "held" if held else "lifted" if kept and s.back else "stands" if stands else "nothing to hold"; done = back and back["state"].startswith("done")
        step = BACK if done else REVIEW if s.back and any(v["visit_type"] == "ROC" and v["status"] == "scheduled" for v in b.visits) else OUT if s.back else AWAY
        roc = next((x for x in b.tests if x["reason"] == 3 and s.back and day(x["completed"]) >= s.back), None); redo = next((o for o in b.orders if o["kind"] == "Resume care" and day(o["taken"]) >= s.start), None); was = next((o for o in reversed(b.orders) if day(o["taken"]) <= s.start and o["frequencies"]), None); L = lambda d: d and dict(doc=d.key, dated=d["dated"], kind=d["kind"])
        yield k, dict(patient=p.id, stay=k, start=text(s.start), back=r["to"], learned=text(s.knew), how=r["how"], why=r["why"], kind=r["kind"], counts=s.counts, says=s.why, expected=r["expected_back"], gone=s.gone, over=s.over, soc=text(s.ep.soc), step=step, visits=[v.key for v in empty], held=[v.key for v in held], hold=hold, hold_by=kept,
            clocks={n: dict(key=f"{p.id}:{n}:{k}", state=x["state"], due=x["due"], done=x["done_at"], late=x["late_by"], owner=x["owner"], why=x["why"], name=x["name"]) for n, x in c.items() if x}, before=dict(medicines=L(next((d for d in reversed(lists) if day(d["dated"]) <= s.start), None)), order=was and was.key),
            after=dict(medicines=L(next((d for d in lists if s.back and day(d["dated"]) >= s.start and "ospital" in d["kind"]), None)), order=redo and redo.key, signed=redo and redo["signed"], scores=roc and roc.key), asked=r["asked"])

# ---- The five-day window (HH-681)

@works("renewal")
def renewals(p, ag):
    """The period that's running for someone still on service, and the one before it when nobody settled it."""
    if p.bad: return
    b = book(p, ag); ep = b.eps[-1] if b.eps else None
    if not ep or not ep.rule or ep.end: return
    clocks = {r.key.split(":", 1)[1]: r.body for r in p.made["clock"]}; w = b.period(ep, p.today); spans = [w]
    if w.starts > ep.soc:
        was = b.period(ep, shift(w.starts, -1)); c = clocks.get(f"recertification:{was.last}")
        if c and c["state"] in ("overdue", "can't tell"): spans.insert(0, was)
    said = papers(p)
    for w in spans:
        c = clocks.get(f"recertification:{w.last}") or {}; o = clocks.get(f"recertification-order:{w.last}") or {}; ids = {k: next((i for s, i in x.get("based_on", ()) if s == src and i != ep.first.key), None) for k, x, src in (("assessment", c, "assessments"), ("order", o, "orders"))}
        order = ids["order"] and p.get("orders", ids["order"]); test = ids["assessment"] and p.get("assessments", ids["assessment"]); inside = bool(test and w.first <= day(test["completed"]) <= w.last)
        weeks = defaultdict(list)
        for k, x in clocks.items():
            if k.startswith("visits:") and x.get("ordered") and text(w.starts) <= k.split(":")[2] <= text(w.last): weeks[k.split(":")[1]].append(dict(week=k.split(":")[2], ordered=int(x["ordered"]), made=int(x["made"]), missed=int(x["missed"]), state=x["state"]))
        for l in weeks.values(): l.sort(key=lambda x: x["week"])
        short = [r.key for r in p.made["visit-gap"] if r.body["kind"] != "no day yet" and text(w.starts) <= (r.body["date"] or r.body["week"][0]) <= text(w.last)]; goals = next((v for v in reversed(made(p)) if v.key in said and w.starts <= day(v["date"]) <= w.last and re.search(r"\bgoals? (?:reviewed|of |met)", said[v.key][0], re.I)), None)
        needs = [dict(need=r.body["need_id"], kind=r.body["kind"], stands=r.body["stands"], words=r.body["words"], by=r.body["by"], last=r.body["last_date"]) for r in p.made["need-standing"]]; true = [n for n in needs if n["stands"] == "True"]
        packet = [dict(name="Patient goals reviewed", done=bool(goals), words=f"{ag.name(goals['staff_id'])}, {short_day(goals['date'])}" if goals else "No note since the period began says so"),
                  dict(name="Assessment in the window", done=inside, words=f"Done {short_day(test['completed'])}" + ("" if inside else ", outside the window") if test else f"Opens {short_day(w.first)}" if p.today < w.first else "Not done yet"),
                  dict(name="Needs still true", done=bool(true), words=f"{len(true)} of {len(needs)} still true" if needs else "None on file"),
                  dict(name="Every ordered visit accounted for", done=not short, words=f"{many(len(short), 'gap')} with no reason" if short else "Nothing is missing"),
                  dict(name="Doctor's signature", done=bool(order and order["signed"]), words=f"Signed {short_day(order['signed'])}" if order and order["signed"] else f"Order taken {short_day(order['taken'])}, not signed yet" if order else "No order to go on yet")]
        n = clinician(p, ag, ep.first["discipline"]) or person(ag, b.manager); note = next((v for v in reversed(made(p)) if v.key in said and v["visit_type"] not in ("AIDE", "AIDE_SUP")), None); last = said[note.key][0] if note else ""; line = next((x for x in re.split(r"\n", last) if x.startswith(("Narrative: ", "Interventions: "))), "").split(": ", 1)[-1]
        doctor = next((x for x in reversed(b.orders) if "expects about" in (x["text"] or "") or "Continue for" in (x["text"] or "")), None) or next((x for x in reversed(b.orders) if x["frequencies"]), None)
        voices = dict(documentation=voice(line[:220], f"{ag.name(note['staff_id'])}, {VISIT.get(note['visit_type'], 'visit').lower()}", note["date"]) if line else dict(blank="No signed note says what's being done"), order=voice(doctor["text"][:220], doctor["kind"], doctor["taken"]) if doctor else dict(blank="No order on file"),
            clinician=voice("; ".join(x["words"].rstrip(".") for x in true if x["words"])[:220], n and n["name"], max((x["last"] or "" for x in true), default="")) if any(x["words"] for x in true) else dict(blank="Nobody has said a need is still true"), twins=voice(f"{len(true)} of {len(needs)} needs are still true. It isn't about getting better.", "Medicare's twin", text(p.now)))
        yield f"{p.id}:{w.last}", dict(patient=p.id, soc=text(ep.soc), starts=text(w.starts), first=text(w.first), last=text(w.last), number=(episode_day(ep.soc, w.starts) - 1) // ep.rule["period_days"] + 1, day=episode_day(ep.soc, p.today), days_left=(w.last - p.today).days, open=w.first <= p.today <= w.last, opens_in=max(0, (w.first - p.today).days), state=c.get("state"), late_by=c.get("late_by"),
            owner=n, assessment=ids["assessment"], order=ids["order"], packet=packet, needs=needs, voices=voices, weeks=dict(weeks), gaps=short)

# ---- The way out, and the 31 days after (HH-682, HH-694)

ENDS_ON = re.compile(r"planned to end on (\d{4}-\d\d-\d\d)")
PAID = {"Paid", "Paid after a second look", "Paid on appeal"}
SETTLED_CLAIM = re.compile(r"^(paid|written off|denied, final|closed|not billed)", re.I)
@works("way-out")
def leaving(p, ag):
    if p.bad: return
    b = book(p, ag); clocks = {r.key.split(":", 1)[1]: r.body for r in p.made["clock"]}; docs = p.all("documents"); said = papers(p)
    for n, ep in enumerate(b.eps, 1):
        notice = next((d for d in reversed(docs) if d["kind"] == "Notice that care is ending" and day(d["dated"]) >= ep.soc and (not ep.next or day(d["dated"]) < ep.next)), None); planned = notice and (m := ENDS_ON.search(notice["text"] or "")) and day(m[1])
        dc = next((v for v in b.visits if v["visit_type"] == "DC" and v["status"] == "scheduled" and day(v["date"]) >= ep.soc), None); planned = planned or dc and day(dc["date"]); out = [b.last_ordered(ep, d) for d in ep.plan]; out = max([x for x in out if x], default=None)
        ordered_out = out and p.today <= out <= shift(p.today, 14); end = ep.end or planned or (out if ordered_out else None)
        if not end or ep.end and ep.why != "the patient was discharged": continue
        t = text(end); known = lambda k: clocks.get(f"{k}:{t}") or {}; last = next((v for v in reversed(ep.done)), None); item_ = lambda name, state, words, rec=None: dict(name=name, state=state, words=words, record=rec)
        goals = next((v for v in reversed(ep.done) if v.key in said and re.search(r"goals reviewed", said[v.key][0], re.I)), None); told = next((d for d in reversed(docs) if d["kind"] == "Patient instructions" and day(d["dated"]) >= ep.soc and (not ep.next or day(d["dated"]) < ep.next)), None); seen = told and re.search(r"next visit with ([^.]+)", told["text"] or "")
        payer = next((r.body for r in p.made["plan-answer"] if r.body["pays"] == "first"), None); asks_notice = payer and payer["kind"] in ("Medicare", "Medicare Advantage"); gap = None
        try: gap = ag.rules.limit("coverage-ending-notice", end).data["amount"]
        except NoRule: pass
        by = gap is not None and shift(end, -gap); given = notice and day(notice["signed_at"] or notice["dated"]); meds = [r for r in p.made["medicine-line"] if r.body["state"] in ("open", "asked")]
        state = lambda c: "done" if c.get("state") == "done on time" else "late" if c.get("state") in LATE else "open"; test, summ, call = known("discharge-assessment") or known("discharge"), known("discharge-summary"), known("call-after-discharge"); test = clocks.get(f"discharge:{t}") or test
        before = [item_("Goals looked at one by one", "done" if goals else "open", f"{ag.name(goals['staff_id'])}, {short_day(goals['date'])}" if goals else "No note says so yet", goals and ["visits", goals.key]),
            item_("Notice that care is ending", "not needed" if not asks_notice else "done" if given and by and given <= by else "late" if given or by and p.today > by else "open", (f"{payer['payer'] or 'This plan'} isn't Medicare, and FAITH has no rule from it" if payer else "Nobody knows who pays") if not asks_notice else f"Signed {short_day(given)}" + (f", {many((end - given).days, 'day')} before" if given <= end else ", after care ended") if given else f"Due {short_day(by)}, {many(gap, 'day')} before", notice and ["documents", notice.key]),
            item_("Instructions for home", "done" if told else "open", f"Given {short_day(told['dated'])}" if told else "Nothing on file yet", told and ["documents", told.key]),
            item_("Next doctor visit", "done" if seen else "open", f"With {seen[1]}, on the instructions" if seen else "Nobody has written who and when", told and ["documents", told.key]),
            item_("Medicine lists agree", "open" if meds else "done", f"{many(len(meds), 'medicine')} not settled" if meds else "Nothing is open"),
            item_("Discharge assessment", state(test), f"Done {short_day(test['done_at'])}" if test.get("done_at") else f"Due {short_day(test['due'])}" if test.get("due") else "At the last visit")]
        rest = [item_("Summary to the doctor", state(summ), (f"Sent {short_day(summ['done_at'])}" + (f", {summ['late_by']} late" if summ["late_by"] else "") if summ.get("done_at") else f"Due {short_day(summ['due'])}" + (f", {summ['late_by']} late" if summ["late_by"] else "")) if summ else "Starts when care ends")]
        if not ep.end: yield f"{p.id}-E{n}", dict(patient=p.id, episode=n, soc=text(ep.soc), end=t, planned=True, from_="the notice" if notice else "the visit on the schedule" if dc else "the last week that's ordered", day=episode_day(ep.soc, end), stage="planning", before=before + rest, open=[], after=None, notice_by=by and not given and asks_notice and (dc or notice) and text(by), on_the_way=dc and dc.key); continue
        till = limit(ag, "days-after-discharge", t); after = next((r for r in p.all("after-discharge") if r["discharged"] == t), None); day31 = till.date() if till else shift(end, 31); over = p.today > day31
        claims = [r for r in p.all("claims") if day(r["to"]) >= ep.soc and (not ep.next or day(r["from"]) < ep.next)]; asked = [r for r in p.all("record-requests") if any(r["claim_id"] == x.key for x in claims)]; no = {r["claim_id"]: r for r in p.all("denials")}; paid = lambda r: r["paid_cents"] is not None or r["status"] in PAID or no.get(r.key) and (no[r.key]["outcome"] or "Open") != "Open"
        goal = next((r.body for r in p.made["episode-goal"] if r.body["episode"] == n), None); lessons = [r for r in p.all("lesson") if r["episode"] == n]; why = p.get("episode-close", f"{p.id}-E{n}"); left = []
        gone = lambda x: x["sent"] or max((w["at"][:10] for w in p.all("claim-work") if w["claim_id"] == x.key and w["step"] == "sent"), default=None)          # sent from FAITH, or before it
        stands = lambda x: "Sent" if gone(x) and x["status"] in (None, "Not sent yet", "On hold") else x["status"] or "Not sent yet"
        def keep(what, words, closes, who, rec=None): left.append(dict(what=what, words=words, closes=closes, who=who, record=rec))
        if summ and state(summ) == "open" or summ and summ["state"] == "overdue": keep("Summary to the doctor", rest[0]["words"], "It's sent", "Patient care manager")
        if call and not over and call["state"] in ("open", "due soon", "overdue"):          # after the 31 days a call can't do what it was for, so it's a lesson and not work
            keep("The call after discharge", f"Due {short_day(call['due'])}" + (f", {call['late_by']} late" if call["late_by"] else ""), "The call, written down", "Nurse")
        if not over: keep("The 31 days", f"They end {short_day(day31)}", "The 31st day passes", "Patient care manager")
        elif not after or after["home_at_31_days"] is None: keep("Was the patient still home on day 31?", "Nobody has written it down", "One call, or a check with the hospital", "Patient care manager")
        for x in claims:
            if not paid(x): keep(f"Claim for {short_day(x['from'])} to {short_day(x['to'])}", stands(x) + ("" if stands(x) == "Sent" else ", sent") + f" {short_day(s)}" if (s := gone(x)) else stands(x), "The payer pays it, or a person closes it", "Biller", ["claims", x.key])
        if not claims: keep("The claim", "Nothing has been billed yet", "The claim is paid", "Biller")
        for x in asked:
            if not x["outcome"]: keep("A request for records", f"Due {short_day(x['due'])}" + (f", sent {short_day(x['sent'])}" if x["sent"] else ""), "The payer answers it", "Compliance lead", ["record-requests", x.key])
        if over and not (goal and goal["result"]): keep("How it went", "The result isn't worked out", "The result against the goal", "Patient care manager")
        stage = "watching" if not over else "closed" if not left else "waiting"
        yield f"{p.id}-E{n}", dict(patient=p.id, episode=n, soc=text(ep.soc), end=t, planned=False, from_="the record", day=episode_day(ep.soc, end), stage=stage, before=before + rest, open=left, lessons=[dict(key=r.key, words=r["words"], state=r["state"], by=r["by"], goes_to=r["goes_to"]) for r in lessons],
            after=dict(day31=text(day31), last_day=episode_day(ep.soc, day31), days=min((p.today - end).days, (day31 - end).days), of=(day31 - end).days, call=call.get("done_at"), stay=after and after["unplanned_hospital_stay"], home=after and after["home_at_31_days"], claims=[dict(claim=x.key, start=x["from"], to=x["to"], paid=paid(x), words="Paid" if paid(x) and stands(x) in ("Sent", "Not sent yet") else stands(x) + (f" {short_day(gone(x))}" if stands(x) == "Sent" and gone(x) else "")) for x in claims]), closed_by=why and dict(by=why["by"], at=why["at"], words=why["words"]))

# ---- Coverage (HH-672)

SAME = ("payer_id", "active", "other_agency_open", "hospice")
@works("coverage-check")
def coverage(p, ag):
    """Checked at the referral, before each new period and when the month turns. What changed is said in plain words."""
    if p.bad: return
    l = sorted(p.all("eligibility-checks"), key=lambda r: r["checked_at"]); b = book(p, ag); ep = b.eps[-1] if b.eps else None; care = ep and not ep.end; ref = p.one("referrals"); starting = bool(ref) and not b.eps and (ref["decision"] or "Accepted") == "Accepted"
    if not l and not care and not starting: return
    plan = lambda k: ((ag.get("payers", k) or {}).get("name") or k or "No plan").replace(" (made up)", ""); changed = []
    for x, y in zip(l, l[1:]):
        what = [f"{plan(x['payer_id'])} is now {plan(y['payer_id'])}"] if x["payer_id"] != y["payer_id"] else []
        if y["active"] is False and x["active"] is not False: what.append("Coverage isn't active")
        if y["other_agency_open"] and not x["other_agency_open"]: what.append("Another home health agency has a case open")
        if y["hospice"] and not x["hospice"]: what.append("The patient is on hospice")
        if what: changed.append(dict(check=y.key, at=y["checked_at"], since=x["checked_at"], what=what, words=". ".join(what) + ".", told=y["told"]))
    last = l[-1] if l else None; points = []
    if ref and not b.eps: points.append((day(ref["received_at"]), "the referral came in"))
    if care:
        points.append((p.today.replace(day=1), "the month changed"))
        if ep.rule: w = b.period(ep, p.today); points.append((w.starts, "a new period began") if w.starts > ep.soc else (ep.soc, "care started"))
        points = [x for x in points if x[0] >= ep.soc or x[1] == "care started"]
    due, why = max(points, default=(None, None)); seen = last and day(last["checked_at"]); late = bool(due and (not seen or seen < (due if why != "care started" else day(ref["received_at"]) if ref else due))); nxt = None
    if care:
        turn = shift(p.today.replace(day=28), 4).replace(day=1); nxt = [turn, "the month changes"]
        if ep.rule and (w := b.period(ep, p.today)).last < turn: nxt = [shift(w.last, 1), "a new period begins"]
    yield p.id, dict(patient=p.id, checked_at=last and last["checked_at"], active=last and last["active"], payer_id=last and last["payer_id"], plan=last and plan(last["payer_id"]), other_agency=last and last["other_agency_open"], hospice=last and last["hospice"], late=late, late_since=late and text(due) or None, late_why=late and why or None, next=nxt and dict(at=text(nxt[0]), why=nxt[1]), changed=changed, untold=[x for x in changed if not x["told"]])

# ---- One list of what anybody noticed (HH-676, HH-688)

with open(os.path.join(library.HERE, "concern-words.csv"), encoding="utf-8", newline="") as h:
    NOTICED = [(r["kind"], r["name"], [pattern(x) for x in r["words"].split(";")]) for r in csv.DictReader(h)]
SIDE = re.compile(r"\b(left|right|both)\b", re.I)
NO = re.compile(r"\b(?:no|not|denies|without|never)\b[^,.;]{0,18}$", re.I)
SEAT = {"supplies": "Supply clerk", "the schedule": "Scheduler"}

@functools.lru_cache(maxsize=20_000)
def about(words):
    """What a few words are about: where on the body, which side, and what. A word somebody said no to doesn't count."""
    t = " ".join((words or "").lower().split()); place = side = None; what, urgent = [], []
    for kind, name, rx in NOTICED:
        m = next((m for r in rx for m in r.finditer(t) if not NO.search(t[:m.start()])), None)
        if not m: continue
        if kind == "place":
            if not place: place = name; near = SIDE.search(t[max(0, m.start() - 14):m.start()]) or (SIDE.search(t) if len(set(x.lower() for x in SIDE.findall(t))) == 1 else None); side = near and near[1].lower()
        else: what.append(name); urgent += [name] if kind == "urgent" else []
    return dict(place=place, side=side, what=what, urgent=urgent)

def same(x, y):
    """The same place on the same side, whatever was seen there. With no place, the same thing. A side nobody gave can't tell two apart."""
    if x["place"] or y["place"]: return x["place"] == y["place"] and (not x["side"] or not y["side"] or x["side"] == y["side"])
    return bool(x["what"]) and x["what"][0] == (y["what"] or [None])[0]

def reports(p, ag):
    """Everything anybody raised, oldest first. A phone call at night that went to the day team counts, and so does what a family said."""
    for r in p.all("concern-report"): yield dict(key=r.key, words=r["words"], said_by=r["said_by"], taken_by=r["taken_by"], role=r["role"], at=r["at"], visit=r["visit"], how=r["how"] or "Written in FAITH", not_same=r["not_same"], answer=None)
    for r in p.all("after-hours-calls"):
        if r["outcome"] == "Passed to the day team": yield dict(key=r.key, words=r["about"], said_by="The patient or family", taken_by=None, role="After-hours nurse", at=r["at"], visit=None, how="A call after hours", not_same=None, answer=None)
    for r in p.all("patient-messages"):
        if r["direction"] == "In" and r["text"]: yield dict(key=r.key, words=r["text"], said_by="The patient or family", taken_by=None, role=None, at=r["at"], visit=None, how=r["way"], not_same=None, answer=r["answer"])

@works("concern")
def concerns(p, ag):
    yield from chart_alerts(p, ag)
    if p.bad: return
    b = book(p, ag); open_ = []; every = []; over = b.eps and b.eps[-1].end
    for r in sorted(reports(p, ag), key=lambda r: str(r["at"])):
        x = about(r["words"]); own = p.get("concern-work", f"{p.id}:{r['key']}"); apart = {r["not_same"], own and own["apart_from"]}; joined = own and own["joins"] and next((c for c in every if c["key"] == own["joins"]), None)          # a person can join two that belong together, or take one back out
        if joined: joined["reports"].append(r); continue
        twin = [c for c in open_ if same(c["about"], x) and c["key"] not in apart and (not c["closed"] or str(c["closed"]["at"]) > str(r["at"]))]; exact = [c for c in twin if c["about"]["side"] == x["side"]] or twin
        if len(exact) == 1 and not r["answer"]:
            c = exact[0]; c["reports"].append(r); c["about"] = dict(c["about"], side=c["about"]["side"] or x["side"], what=list(dict.fromkeys(c["about"]["what"] + x["what"])), urgent=list(dict.fromkeys(c["about"]["urgent"] + x["urgent"]))); continue
        k = f"{p.id}:{r['key']}"; w = p.get("concern-work", k); done = w and w["closed_at"] and dict(at=w["closed_at"], by=w["closed_by"], words=w["did"]) or r["answer"] and dict(at=r["at"], by=None, words=r["answer"]); c = dict(key=k, about=x, reports=[r], closed=done, work=w, again=next((o["key"] for o in reversed(every) if o["closed"] and same(o["about"], x)), None), maybe=[o["key"] for o in exact]); every.append(c)
        if not r["answer"]: open_.append(c)
    charted = []
    if any(not c["closed"] for c in every):          # what a clinician charts about the same place joins a concern. It never opens one by itself
        for e in p.all("visit-entry"):
            if e["taken_back"] or not (x := about(e["words"]))["place"] or not x["what"]: continue
            v = p.get("visits", e["visit"]); charted.append((x, dict(key=e.key, words=e["words"], said_by=None, taken_by=v and v["staff_id"], role=v and v["role"], at=e["entered_at"], visit=e["visit"], how="Charted at a visit", not_same=None, answer=None)))
    for c in every:
        first = c["reports"][0]
        if not c["closed"]: c["reports"] += [r for x, r in charted if same(c["about"], x) and x["place"] and str(r["at"]) >= str(first["at"])]
        x, w = c["about"], c["work"]; seat = next((SEAT[n] for n in x["what"] if n in SEAT and not x["place"] and not x["urgent"]), None); own = w and w["owner"] and person(ag, w["owner"]) or (desk(ag, seat, p.branch) if seat else clinician(p, ag, "SN") or clinician(p, ag, b.eps[-1].first["discipline"] if b.eps else "PT") or desk(ag, "Patient care manager", p.branch))
        due = limit(ag, "concern-urgent" if x["urgent"] else "concern-answer", str(first["at"])[:16]); ended = over and str(over) < p.today.isoformat() and not c["closed"]
        state = "closed" if c["closed"] or ended else "overdue" if due and p.now > due else "open"; where = " ".join(s for s in ((x["side"] or "").capitalize() if x["side"] != "both" else "Both", x["place"]) if s)
        yield c["key"], dict(patient=p.id, concern=c["key"], where=where[:1].upper() + where[1:] if where else None, what=x["what"], urgent=x["urgent"], words=first["words"], reports=c["reports"], owner=own, accepted=bool(w and w["owner"]), why_them=f"The {seat.lower()} for this branch" if seat else "They have this patient", opened_at=str(first["at"])[:16], last_at=str(max(str(r["at"]) for r in c["reports"]))[:16], due=due and text(due)[:16], state=state,
            closed=c["closed"] or (dict(at=text(over), by=None, words="Care ended") if ended else None), again=c["again"], maybe=c["maybe"], notes=w and w["notes"] or [])

def new_since(p, since, ag=None):
    """What the family or the team raised since this discipline was last there, for the brief."""
    return [dict(concern=r.key, words=r.body["words"], said_by=r.body["reports"][0]["said_by"] or r.body["reports"][0]["role"], at=r.body["opened_at"], count=len(r.body["reports"]), state=r.body["state"], owner=(r.body["owner"] or {}).get("name"), answer=(r.body["closed"] or {}).get("words"), notes=[dict(words=n["words"], at=str(n["at"])[:16], by=(person(ag, n["by"]) or {}).get("name") if ag and n.get("by") else None) for n in r.body["notes"]]) for r in p.made["concern"] if r.body["state"] != "closed" or r.body["last_at"][:10] >= since]

# ---- Patterns, for the people who run the agency (HH-687)

@works_agency("case-pattern")
def patterns(ag, made_):
    """Complaints and incidents by kind, branch and month. A count and nothing else, so nobody's name or case is in it."""
    by = defaultdict(Counter); open_ = Counter()
    for p in [*ag.patients.values(), ag.loose]:
        for s in ("complaints", "incidents"):
            for r in p.all(s): by[(s, r["what"], r["branch"] or r.branch or "")][str(r["date"])[:7]] += 1; open_[(s, r["what"], r["branch"] or r.branch or "")] += not r["closed"]
    for (s, what, branch), months in by.items(): yield f"{s}:{what}:{branch}", None, branch or None, dict(kind=s, what=what, branch=branch, months=dict(months), count=sum(months.values()), open=open_[(s, what, branch)])
