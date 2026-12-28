"""Claims, denials and Medicare's record requests (specs/24, HH-683, 684 and 685, with HH-673, 317, 374, 157, 150, 144, 446 and 604).

    code-line       each diagnosis on the plan, with the provider's own words for it, or the word none
    mismatch-claim  a visit whose note was never signed, and a diagnosis no provider wrote, in four voices
    claim-check     one claim: every check in a fixed order, the one thing it waits on, where it stands and what follows
    claim-coming    the period that's still running, and what its claim would wait on if it ended today
    claim-due       30 days that are over, with visits made and no claim on file, and what a claim for them comes to
    gap-line        one claim whose money doesn't match its record, and by how much when the plan's own rates can say
    denial-line     one denial: the exact piece that was missing, who had it, whether the payer was right, and where it began
    denial-lesson   the same thing with no money in it, for the desk where it began
    record-packet   one request for records: its owner, what goes in it, what isn't there and when it has to be ready
    deposit-match   (agency) one deposit and the payments behind it
    money-tie       (agency) every total that has to agree, counted from both ends

A person authorizes each claim, and a yes covers what that person looked at. If the patient, a visit, the dates, the amount, a code
that sets payment, the payer or the provider changes, the yes is out (OD-11). FAITH never adds a visit, never offers a code, and never
says how far a patient is from a payment limit. Amounts are whole cents and code adds them up."""
import re, zlib
from collections import Counter, defaultdict
from datetime import datetime
from . import grouper, works, works_agency
from .lines import book, desk, lower, many, person, shift, text
from .payers import plan as plan_rule
from .referral import DOCTOR, OFFICE, PROBLEMS, SUMMARY, ANSWER
from .visits import item, papers, voice
from .windows import unbilled, unsigned, visit_words
from ..rules.dates import add, day, episode_day
from ..rules.library import NoRule
from ..words import clock_time, nice_day, DISCIPLINE, VISIT, short_day

OK, MISSING, UNSURE, NOT_NEEDED = "met", "missing", "can't tell", "not needed"
PROVIDER = (SUMMARY, DOCTOR, OFFICE, PROBLEMS, ANSWER)          # pages a provider wrote. Ours, and the cover sheet, prove nothing about a diagnosis
FACE = {"visit_note_missing": "a visit note from the ordering office", "visit_note_out_of_window": "a face-to-face visit inside the dates Medicare allows", "visit_note_wrong_person": "a face-to-face visit with someone who may do it",
        "visit_note_wrong_problem": "a face-to-face visit about the reason for home health"}
OWNERS = dict(coverage="Authorization clerk", notice="Biller", plan="Orders clerk", orders="Orders clerk", face="Intake nurse", own="Intake nurse", notes=None, diagnosis="Coder", group="Coder", approval="Authorization clerk", evv="Scheduler", assessment="Patient care manager", visits="Biller", filing="Biller")
PARTS = [("patient", "the patient"), ("payer", "the payer"), ("provider", "the provider"), ("dates", "the dates"), ("visits", "the visits"), ("codes", "a diagnosis"), ("amount", "the amount")]          # what the person who authorized it agreed to (OD-11)
def words_of(s): return re.sub(r"\W+", " ", (s or "").lower()).strip()
def nice(d): return short_day(d) if d else "no date"
def ours(ag, key): return (ag.get("payers", key) or {}).get("name", key or "No plan").replace(" (made up)", "")
def dr(ag, key): return (ag.get("practitioners", key) or {}).get("name") or "the doctor"
def office(ag, key): return (ag.get("referral-offices", key) or {}).get("name", "").replace(" (made up)", "") or "the office that sent the referral"
PROOF = {"faxes": "The fax receipt", "authorizations": "An approval", "documents": "A page in the chart", "visits": "A visit"}
def moved(was, now):
    """What's different between the pages somebody said yes to and the ones here now, in words. A yes from before pages were kept with it stands."""
    if was is None: return []
    a, b = {x[0]: x for x in was}, {x[0]: x for x in now}; return [f"{b[k][1]} was added" for k in b if k not in a] + [f"{a[k][1]} came out" for k in a if k not in b] + [f"{b[k][1]} changed" for k in b if k in a and a[k] != b[k]]
def plans_of(p): return sorted((o for o in p.all("orders") if o["diagnoses"]), key=lambda o: (o["taken"] or "", o.key))
def orders_on(p, first, last): return [o for o in sorted(p.all("orders"), key=lambda o: (o["taken"] or "", o.key)) if o["taken"] and o["taken"] <= last]
def starts_after(o, z):
    """A recertification written in the last days of one stretch of care is for the next one. Its claims need it, and this one doesn't."""
    m = re.search(r"Certification (\d{4}-\d\d-\d\d) to", o["text"] or ""); return bool(m and m[1] > z)
def plan_for(p, first, last):
    """The plan of care the claim's dates fall under."""
    l = [o for o in plans_of(p) if o["taken"] and o["taken"] <= last]; return next((o for o in reversed(l) if o["taken"] <= first), l[0] if l else None)

# ---- The diagnoses

@works("code-line")
def codes(p, ag):
    """The provider's own words beside each code, or the word none. It looks for the plan's words on every page a provider wrote. It never offers another code: a coder decides (HH-683)."""
    if p.bad: return
    pages = sorted((d for d in p.all("documents") if d["kind"] in PROVIDER and (d["kind"] != ANSWER or d["signed_at"])), key=lambda d: (PROVIDER.index(d["kind"]), d["dated"] or "", d.key)); seen = {}
    for o in plans_of(p):
        for i, d in enumerate(o["diagnoses"]): seen.setdefault((d["code"], d["words"]), [o, i, o])[2] = o
    work = defaultdict(list)
    for w in sorted(p.all("code-work"), key=lambda w: (w["at"] or "", w.key)): work[w["code"]].append(w)
    for (code, said), (o, i, last) in seen.items():
        hits = []
        for x in pages:
            t = x["text"] or ""; m = re.search(r"\W+".join(map(re.escape, words_of(said).split())), t, re.I)
            if m: hits.append(dict(doc_id=x.key, kind=x["kind"], author=x["author"], dated=x["dated"], words=t[m.start():m.end()]))
        mine = work[code]; w = mine[-1] if mine else None; state = "in the provider's words" if hits else {"off": "comes off", "found": "a coder found the words", "asked": "asked the office"}.get(w and w["step"], "none")
        yield f"{p.id}-{code}", dict(patient=p.id, code=code, words=said, main=i == 0, order=o.key, last_order=last.key, first_day=o["taken"], hits=hits, provider_words=hits[0]["words"] if hits else "none", state=state, looked=[dict(doc_id=x.key, kind=x["kind"], dated=x["dated"]) for x in pages],
            who=desk(ag, "Coder", p.branch), work=[dict(step=x["step"], by=x["by"], at=x["at"], note=x["note"], words=x["words"]) for x in mine])


@works("mismatch-claim")
def mismatches(p, ag):
    if p.bad: return
    rule = voice("Every visit on a claim needs a signed note", "Medicare Benefit Policy Manual, chapter 7", p.today)
    on = {i: c for c in p.all("claims") for i in c["visit_ids"] or ()}
    for v, d in unsigned(p, on):
        c = on[v.key]; who = person(ag, v["staff_id"]) or desk(ag, "Patient care manager", p.branch)
        yield item(p, "unsigned_note_on_claim", f"The {visit_words(v)} is on a claim, and its note {'was never signed' if d else 'is not in the chart'}.", dict(documentation=voice((d["text"] or "")[:200], f"{d['kind']}, not signed", d["dated"]) if d else voice("No note is in the chart", "The chart", v["date"]), twins=rule), who["name"],
                   "The writer's signed statement that the note is theirs, or the visit comes off the claim", max(v["synced_at"] or v["date"], c.known("visit_ids").isoformat())[:16], v.key, key=f"{v.key}", claim=c.key, person=who["person"])
    for r in p.made["code-line"]:
        b = r.body
        if b["hits"] or b["state"] in ("comes off", "a coder found the words"): continue
        yield item(p, "diagnosis_not_in_doctors_record", f"{b['words']} is on the plan, and no provider's note says it.", dict(order=voice(f"{b['code']}, {b['words']}", "The plan of care", b["first_day"]), documentation=voice(f"none, in {many(len(b['looked']), 'page')} a provider wrote", "The provider's record", b["looked"][-1]["dated"] if b["looked"] else None)), "The coder, then the office",
                   "The words in the doctor's record, or the code comes off", b["first_day"], key=r.key, code=b["code"], order=b["order"])

# ---- The checks on one claim, in a fixed order. The first one that isn't met is the one thing the claim waits on

def looked(p, ag, first, last, payer, visits, soc, sent=None):
    """Every check for one stretch of care. visits: the ones on the claim, or the ones made so far."""
    out = []; kind = (ag.get("payers", payer) or {}).get("kind"); medicare = kind == "Medicare"; a, z = text(first), text(last); name = ours(ag, payer)
    def put(id_, called, state, says, rec=None, what=None, who=None, since=None, more=None):
        w = who or desk(ag, OWNERS[id_] or "Patient care manager", p.branch); out.append(dict(id=id_, name=called, state=state, says=says, record=rec, what=what, who=w, since=since and str(since)[:16], more=more or []))
    # Who pays
    seen = sorted((e for e in p.all("eligibility-checks") if e["checked_at"][:10] <= z), key=lambda e: e["checked_at"]); e = seen[-1] if seen else None
    trouble = e and (f"{name} wasn't active when it was checked {nice(e['checked_at'])}" if e["active"] is False else f"Another home health agency had a case open on {nice(e['checked_at'])}" if e["other_agency_open"] else f"The patient was on hospice when it was checked {nice(e['checked_at'])}" if e["hospice"] else f"The last check found {ours(ag, e['payer_id'])}, not {name}" if e["payer_id"] != payer else None)
    put("coverage", "Coverage", UNSURE if not e else MISSING if trouble else OK, trouble + "." if trouble else f"{name} was active on {nice(e['checked_at'])}, with no hospice and no other agency." if e else "Nobody has checked who pays.", e and ["eligibility-checks", e.key], "who pays for these dates", since=e and e["checked_at"])
    # Medicare's notice of admission
    if medicare:
        l = [n for n in p.all("admission-notices") if n["start_of_care"] == text(soc)] or [n for n in p.all("admission-notices") if n["start_of_care"] <= a]; n = l[-1] if l else None; good = n and n["reply"] == "Accepted"
        put("notice", "Notice of admission", OK if good else MISSING, f"Sent {nice(n['sent'])} and accepted." if good else f"Sent {nice(n['sent'])}, and Medicare's answer was {'nothing yet' if n['reply'] in (None, 'Waiting') else n['reply']}." if n else "Medicare hasn't been told the care started.", n and ["admission-notices", n.key], "Medicare's yes to the notice of admission", since=n and n["sent"] or text(soc))
    else: put("notice", "Notice of admission", NOT_NEEDED, f"{name} doesn't take one.")
    # Orders
    l = orders_on(p, a, z); plan = plan_for(p, a, z); doctor = lambda o: f"{dr(ag, o['prescriber'])}'s signature on the {lower(o['kind'])} of {nice(o['taken'])}"
    if not plan: put("plan", "Plan of care", MISSING, "No plan of care covers these dates.", None, "a signed plan of care for these dates")
    else: put("plan", "Plan of care", OK if plan["signed"] else MISSING, f"Signed {nice(plan['signed'])}." if plan["signed"] else f"Sent {nice(plan['sent'])} and not signed." if plan["sent"] else "Not sent to the doctor yet.", ["orders", plan.key], doctor(plan), since=plan["sent"] or plan["taken"])
    rest = [o for o in l if o is not plan and not starts_after(o, z)]; open_ = [o for o in rest if not o["signed"]]; o = open_[0] if open_ else None; nxt = next((o for o in l if o is not plan and starts_after(o, z) and not o["signed"]), None); later = f" The {lower(nxt['kind'])} of {nice(nxt['taken'])} isn't signed. The next claim needs it, and this one doesn't." if nxt else ""
    put("orders", "Other orders", MISSING if o else OK if rest else NOT_NEEDED, f"The {lower(o['kind'])} of {nice(o['taken'])} was {'sent ' + nice(o['sent']) if o['sent'] else 'never sent'} and isn't signed." + (f" {many(len(open_) - 1, 'more')} too." if len(open_) > 1 else "") if o else f"{'The one other order is' if len(rest) == 1 else f'All {len(rest)} are'} signed.{later}" if rest else f"There are no others.{later}", o and ["orders", o.key], o and doctor(o), since=o and (o["sent"] or o["taken"]))
    # The face-to-face visit, for the first certification
    ref = p.one("referrals"); where = office(ag, ref and ref["office_id"]); flags = {r.body["flag"]: r.body for r in p.made["mismatch-referral"] if r.body["flag"] in FACE and r.body["state"] == "open"}; ck = next((r.body for r in p.made["clock"] if r.body["limit"] == "face-to-face"), None)
    f = next((flags[k] for k in FACE if k in flags), None); late = ck and ck["state"] in ("overdue", "done late"); state = MISSING if f or late else OK if ck and ck["state"].startswith("done") or not ck else UNSURE
    put("face", "Face-to-face visit", state, (f["sentence"] if f else ck["why"] if ck else "The referral came with one.") + (" These dates come after the first 60 days, and Medicare pays for them only when the first certification stands." if state == MISSING and soc and episode_day(soc, first) > 60 else ""), ["referrals", ref.key] if ref else None, FACE[f["flag"]] if f else "a face-to-face visit inside the dates Medicare allows", who=dict(desk(ag, "Intake nurse", p.branch), holder=where), since=f and f["opened_at"], more=[f["flag"]] if f else ["visit_note_out_of_window"] if late else [])
    # A step of the agency's own in intake that holds the claim
    mine = [r.body for r in p.made["referral-step"] if r.body["holds"] == "claim" and r.body["state"] != "not needed" and (p.get("referrals", r.body["referral"])["received_at"] or "")[:10] <= z]; left = [b for b in mine if b["state"] != "done"]
    if mine: put("own", "Our own steps in intake", MISSING if left else OK, f"{left[0]['name']} isn't done. {left[0]['why']}" if left else f"{many(len(mine), 'step')} of ours, and each one is done.", ["referrals", mine[0]["referral"]], left and lower(left[0]["name"]) or None, who=left[0]["who"] if left else None, since=left[0]["due"] if left else None)
    # The notes
    bad = unsigned(p, [v.key for v in visits]); v, d = bad[0] if bad else (None, None); writer = v and person(ag, v["staff_id"])
    put("notes", "Signed visit notes", MISSING if bad else OK if visits else NOT_NEEDED, f"The {visit_words(v)} {'has a note nobody signed' if d else 'has no note'}." + (f" {many(len(bad) - 1, 'more')} too." if len(bad) > 1 else "") if bad else f"{many(len(visits), 'visit')}, and every note is signed." if visits else "No visits yet.", v and (["documents", d.key] if d else ["visits", v.key]), v and f"{writer['name'] if writer else 'the clinician'}'s signature on the note for the {visit_words(v)}", who=writer, since=v and v["date"], more=[x.key for x, _ in bad])
    # The diagnoses
    mine = [r.body for r in p.made["code-line"] if plan and any(d["code"] == r.body["code"] for d in plan["diagnoses"])]; no = [c for c in mine if not c["hits"] and c["state"] not in ("comes off", "a coder found the words")]; c = no[0] if no else None
    put("diagnosis", "Diagnoses", MISSING if no else OK if mine else UNSURE, f"{c['code']}, {c['words']}: no provider wrote it. Provider's words: none." if no else f"{f'{len(mine)} diagnoses' if len(mine) != 1 else '1 diagnosis'}, each in a provider's own words." if mine else "The plan lists no diagnosis.", c and ["orders", c["order"]], c and f"a provider's words for {c['words']}, or the code comes off" or "a diagnosis on the plan", since=c and c["first_day"], more=[x["code"] for x in no])
    # Medicare's payment group. FAITH says what the codes come to and never which would come to more
    g = None
    if medicare and plan:
        n = (first - soc).days // 30 + 1 if soc else 1; stay = lambda back: any(s["kind"] == "Inpatient" and s["to"] and back <= s["to"] <= a for s in p.all("hospital-stays")); back = text(shift(first, -14))
        g = grouper.group(billed(p, plan), last, n == 1, stay(back) or n == 1 and any(d["kind"] == SUMMARY and d["dated"] and back <= d["dated"] <= a for d in p.all("documents")))
        put("group", "Medicare's payment group", MISSING if not g.hipps else OK, (g.why + ". A coder decides what the main diagnosis is.") if not g.hipps else f"{g.where['illness']}, {g.where['source']}." + (f" {g.why}, so the group is known except for that part." if g.why else ""), ["orders", plan.key], "a main diagnosis Medicare takes", since=plan["taken"], more=billed(p, plan)[:1] if not g.hipps else [])
    else: put("group", "Medicare's payment group", NOT_NEEDED, f"{name} doesn't pay by Medicare's groups." if not medicare else "It comes from the plan of care.")
    # The plan's approval
    ans = next((r.body for r in p.made["plan-answer"] if r.body["payer_id"] == payer), None); keys = {v.key for v in visits}; past = [k for k in (ans or {}).get("over") or () if k in keys]; dark = [k for k in (ans or {}).get("cant_tell") or () if k in keys]
    if not ans or ans["needs_approval"] == "None needed" and not past and not dark: put("approval", "The plan's approval", NOT_NEEDED if ans else UNSURE, f"{name} needs none." if ans else "FAITH can't tell what the plan needs.", None, "the plan's rules on approval")
    else:
        x = [p.get("visits", k) for k in past]; put("approval", "The plan's approval", MISSING if past else UNSURE if dark else OK, f"{many(len(past), 'visit')} went past what {name} approved, the first on {nice(x[0]['date'])}." if past else f"The plan's rules don't say what {many(len(dark), 'visit')} needed." if dark else f"Every visit has one behind it.", ["authorizations", ans["auth_id"]] if ans.get("auth_id") else None, f"{name}'s approval for {many(len(past or dark), 'visit')}", since=x[0]["date"] if x else None, more=past or dark)
    # Medicaid's proof that the visit happened
    if kind == "Medicaid":
        rows = {r["visit_id"]: r for r in p.all("electronic-visit-verification")}; wrong = []
        for v in visits:
            r = rows.get(v.key); off = r and [w for f, g_, w in (("service", "discipline", "service"), ("staff_id", "staff_id", "caregiver"), ("date", "date", "date"), ("start", "start", "start time"), ("end", "end", "end time")) if (r[f] or "")[:16] != (v[g_] or "")[:16]]
            if not r: wrong.append((v, "has no visit record with the state"))
            elif off: wrong.append((v, f"doesn't match the state's record on {' and '.join(off)}"))
            elif r["state_reply"] != "Accepted": wrong.append((v, f"was turned down by the state: {lower((r['state_reply'] or 'no answer yet').replace('Rejected: ', ''))}"))
        put("evv", "Visit records with the state", MISSING if wrong else OK if visits else NOT_NEEDED, f"The {visit_words(wrong[0][0])} {wrong[0][1]}." + (f" {many(len(wrong) - 1, 'more')} too." if len(wrong) > 1 else "") if wrong else f"All {len(visits)} match the schedule and the note, and the state accepted them.", ["visits", wrong[0][0].key] if wrong else None, wrong and f"the state's yes to the {visit_words(wrong[0][0])}", since=wrong[0][0]["date"] if wrong else None, more=[v.key for v, _ in wrong])
    else: put("evv", "Visit records with the state", NOT_NEEDED, "Only Medicaid visits need them.")
    # The assessment
    if medicare:
        l = sorted((x for x in p.all("assessments") if x["reason"] in (1, 3, 4) and x["completed"] and x["completed"] <= z), key=lambda x: x["completed"]); x = l[-1] if l else None; good = x and x["sent_to_medicare"] and (x["medicare_reply"] or "Accepted") == "Accepted"
        put("assessment", "Assessment sent to Medicare", OK if good else MISSING, f"The {lower(x['reason_name'])} assessment was sent {nice(x['sent_to_medicare'])} and accepted." if good else f"The {lower(x['reason_name'])} assessment was finished {nice(x['completed'])} and hasn't been accepted." if x else "No assessment covers these dates.", x and ["assessments", x.key], f"Medicare's yes to the {lower(x['reason_name']) if x else 'start of care'} assessment", since=x and x["completed"])
    else: put("assessment", "Assessment sent to Medicare", NOT_NEEDED, f"{name} doesn't hold a claim for it.")
    return out, g, plan

def own_checks(p, c, visits, others):
    """What has to be true of the claim itself: each visit was made, falls in its dates and is on no other claim, and the counts agree."""
    first, last = day(c["from"]), day(c["to"]); wrong = [f"{x} isn't in the chart" for x in c["visit_ids"] or () if not p.get("visits", x)]
    wrong += [f"The {visit_words(v)} {'was not made' if v['status'] != 'done' else 'is outside the dates on the claim'}" for v in visits if v["status"] != "done" or not c["from"] <= v["date"] <= c["to"]]
    wrong += [f"The {visit_words(v)} is on {o.key} too" for o in others for v in visits if v.key in (o["visit_ids"] or ())]
    if Counter(v["discipline"] for v in visits) != Counter(c["visits"] or {}): wrong.append("The number of visits on the claim isn't the number in the chart")
    if (last - first).days > 29 or last < first: wrong.append("The dates cover more than 30 days" if last >= first else "The last day is before the first")
    return wrong

def billed(p, plan):
    """The plan's codes, without the ones a coder took off."""
    off = {r.body["code"] for r in p.made["code-line"] if r.body["state"] == "comes off"}; return [d["code"] for d in plan["diagnoses"] if d["code"] not in off] if plan else []
def agreed(p, c, plan):
    """What a yes covers (OD-11)."""
    vs = [p.get("visits", i) for i in c["visit_ids"] or ()]; ref = p.one("referrals")
    return dict(patient=c["patient_id"], payer=c["payer_id"], provider=(plan and plan["prescriber"]) or (ref and ref["following_practitioner"]), dates=[c["from"], c["to"]], visits=[[i, v and v["discipline"], v and v["date"], v and v["visit_type"], v and v["status"]] for i, v in zip(c["visit_ids"] or (), vs)], codes=billed(p, plan), amount=c["expected_cents"])

LAWS = [dict(state="Indiana", kinds=("Commercial", "Medicare Advantage"), start="2026-07-01", source="IC 27-1-52-9", says="A provider can't let software send this claim without a person's review.")]          # HH-144. Medicaid is left out by the law itself. Which plans it names is a lawyer's question, so a plan sold by an insurer is taken as named
def state_of(ag): return next((r["value"] for r in ag.all("agency-setting") if r.key == "state"), None)
def law(state, kind, on): return next((x for x in LAWS if x["state"] == state and kind in x["kinds"] and x["start"] <= str(on)[:10]), None)

@works("claim-check")
def claims(p, ag):
    if p.bad: return
    l = sorted(p.all("claims"), key=lambda c: (c["from"], c.key)); b = book(p, ag); eps = [e.soc for e in b.eps] or [day(l[0]["from"])] if l else []
    replies, paid, denied, asks, works_ = ({c.key: [] for c in l} for _ in range(5))
    for src, to in (("claim-replies", replies), ("remittances", paid), ("denials", denied), ("record-requests", asks), ("claim-work", works_)):
        for r in p.all(src): to.setdefault(r["claim_id"], []).append(r)
    for c in l:
        first, last = day(c["from"]), day(c["to"]); soc = max((s for s in eps if s <= first), default=eps[0]); vs = [v for i in c["visit_ids"] or () if (v := p.get("visits", i))]
        checks, g, plan = looked(p, ag, first, last, c["payer_id"], vs, soc); wrong = own_checks(p, c, vs, [o for o in l if o is not c])
        checks.append(dict(id="visits", name="Visits on the claim", state=MISSING if wrong else OK, says=wrong[0] + "." if wrong else f"{many(len(vs), 'visit')}, all made, all inside the dates and none on another claim.", record=["claims", c.key], what="a claim that matches the chart", who=desk(ag, "Biller", p.branch), since=c["to"], more=wrong))
        kind = (ag.get("payers", c["payer_id"]) or {}).get("kind"); by = near = left = None
        if kind == "Medicare": by = ag.rules.due("claim-filing", c["to"]).date(); left = (by - p.today).days; near = left <= ag.rules.limit("filing-near", p.today).data["amount"]
        work = sorted(works_[c.key], key=lambda w: (w["at"] or "", w.key)); step = lambda *k: [w for w in work if w["step"] in k]; sent = max([x for x in (c["sent"], *(w["at"][:10] for w in step("sent"))) if x], default=None)
        cor = (step("corrected") or [None])[-1]; old = lambda at: bool(cor) and str(at)[:10] <= cor["at"][:10]          # what the payer did before the claim was corrected says nothing about the claim as it stands now
        if sent and cor and old(c["sent"] or "") and not any(w["at"] > cor["at"] for w in step("sent")): sent = None          # it went, and then somebody corrected it, so it has to go again with a new yes
        checks.append(dict(id="filing", name="Time left to file", state=OK if sent or left is None or left >= 0 else MISSING, says=f"Sent {nice(sent)}." if sent else f"File it by {nice_day(by)}, {many(left, 'day')} from now." if by and left >= 0 else f"The last day to file was {short_day(by)}." if by else f"{ours(ag, c['payer_id'])}'s own limit is in its contract, and the contract isn't on file.", record=["claims", c.key], what="a claim filed in time", who=desk(ag, "Biller", p.branch), since=c["to"], more=[]))
        fails = [x for x in checks if x["state"] in (MISSING, UNSURE)]; one = fails[0] if fails else None; now = agreed(p, c, plan)
        yes = (step("yes") or [None])[-1]; gone = step("taken back"); yes = None if yes and gone and gone[-1]["at"] > yes["at"] else yes; changed = [w for k, w in PARTS if (yes["covers"] or {}).get(k) != now[k]] if yes else []; back = [w for w in step("yes") if w["covers"]]
        ans = sorted((r for r in replies[c.key] if not old(r["at"])), key=lambda r: r["at"]); last_ans = ans[-1] if ans else None; said, file_ = (([w for w in step(k) if not cor or w["at"] > cor["at"]] or [None])[-1] for k in ("reply", "file")); money = sorted(paid[c.key], key=lambda r: r["paid"]); no = sorted(denied[c.key], key=lambda r: r["denied"]); got = sum(r["paid_cents"] for r in money)
        accepted = bool(last_ans) or bool(said and said["answer"] == "accepted"); said = file_ if file_ and file_["answer"] == "rejected" and (not said or file_["at"] > said["at"]) else said; rejected = said and said["answer"] == "rejected" and not any(w["at"] > said["at"] for w in step("sent"))
        waited = sent and p.now > ag.rules.due("claim-receipt", sent); slow = sent and p.now > ag.rules.due("claim-decision", sent)
        appeal = no and (no[-1]["appealed"] or any(w["denial"] == no[-1].key and w["step"] == "filed" for w in p.all("appeal-work"))); closed = step("closed")
        took = [r for r in money if r["paid_cents"] < 0]          # the payer took it back
        if took and got < c["expected_cents"]: stage = "taken back"
        elif money and not old(money[-1]["paid"]) and (not no or money[-1]["paid"] >= no[-1]["denied"]): stage = "paid on appeal" if no else "paid short" if got < c["expected_cents"] else "paid"
        elif no and not old(no[-1]["denied"]): stage = "appealed" if appeal else "denied"
        elif rejected: stage = "rejected"
        elif sent: stage = ("no decision yet" if slow else "accepted") if accepted else "can't tell if it went" if waited else "sent"
        elif one: stage = "held"
        elif yes and changed: stage = "changed since the yes"
        elif yes: stage = "authorized"
        else: stage = "ready for a person"
        dup = [o.key for o in l if o is not c and o["payer_id"] == c["payer_id"] and set(o["visit_ids"] or ()) & set(c["visit_ids"] or ())]
        nine = [("Acknowledged", "yes" if accepted or file_ else "waiting" if sent else "not yet", f"{last_ans['reply']}, {nice(last_ans['at'])}" if last_ans else f"{said['answer'].capitalize()}, {nice(said['at'])}" if said else f"The file was {file_['answer']}, {nice(file_['at'])}. That isn't a yes to the claim." if file_ else "Nothing has come back yet." if sent else "It hasn't been sent."),
                ("Rejected", "yes" if rejected else "no", f"{said['note']}" if rejected else "No."), ("Corrected", "yes" if step("corrected") else "no", f"{many(len(step('corrected')), 'correction')}, last {nice(step('corrected')[-1]['at'])}." if step("corrected") else "Nothing on it was changed."),
                ("Sent twice", "yes" if dup else "no", f"The same visits are on {dup[0]}." if dup else "No other claim has these visits."), ("Can't tell if it went", "yes" if stage == "can't tell if it went" else "no", f"Sent {nice(sent)}, and nothing says it arrived." if stage == "can't tell if it went" else "No."),
                ("Time to file", "yes" if left is not None and near and not accepted else "no" if left is not None else "not known", f"{many(left, 'day')} left, until {short_day(by)}." if left is not None and left >= 0 and not accepted else "Filed in time." if accepted else f"The limit was {short_day(by)}." if by else "The plan's limit is in its contract, and the contract isn't on file."),
                ("Matched to the money", "yes" if money and got == c["expected_cents"] else "over" if money and got > c["expected_cents"] else "short" if money else "not yet", "Paid what the contract says." if money and got == c["expected_cents"] else "Paid more than the claim comes to now." if money and got > c["expected_cents"] else "Paid less than expected." if money else "Nothing has been paid."), ("Paid", "yes" if money else "no", f"Paid {nice(money[-1]['paid'])}." if money else "Not yet."),
                ("What follows", "yes" if no and not money or asks[c.key] or money and (got < c["expected_cents"] or one) else "no", " ".join(x for x in (f"Denied {nice(no[-1]['denied'])}: {lower(no[-1]['reason'])}." if no else "", f"Records asked for {nice(asks[c.key][-1]['asked'])}." if asks[c.key] else "", "The payment was short, so somebody reads the contract." if money and got < c["expected_cents"] else "", f"It went out without {one['what']}." if sent and one else "") if x) or "Nothing.")]
        low, high = comes_to(ag, g, day(c["to"]))
        yield c.key, dict(claim_id=c.key, patient=p.id, payer_id=c["payer_id"], payer=ours(ag, c["payer_id"]), kind=kind, branch=c["branch"], first_day=c["from"], last_day=c["to"], period=(first - soc).days // 30 + 1, start_of_care=soc, visits=c["visits"], visit_ids=c["visit_ids"], charge_cents=c["charge_cents"], expected_cents=c["expected_cents"], paid_cents=got if money else None, open_cents=0 if any(w["amount_cents"] is None for w in closed) else c["expected_cents"] - got - sum(w["amount_cents"] for w in closed),          # a close takes off what was open that day, so money taken back later is open again
            status=c["status"], sent=sent, checks=checks, one=one and {k: one[k] for k in ("id", "name", "what", "says", "who", "record", "since", "more")}, also=[x["id"] for x in fails[1:]], stage=stage, held=not sent and bool(one), look_back=bool(sent and one), file_by=by, days_to_file=left if not accepted else None,
            group=g and g._asdict(), price_low_cents=low, price_high_cents=high, covers=now, yes=yes and dict(by=yes["by"], name=yes["name"], at=yes["at"], amount=(yes["covers"] or {}).get("amount")), changed=changed, provider=now["provider"],
            law=law(state_of(ag), kind, p.today), nine=[dict(name=a, state=s, says=t) for a, s, t in nine], work=[dict(step=x["step"], by=x["by"], name=x["name"], at=x["at"], note=x["note"], answer=x["answer"], receipt=x["receipt"]) for x in work],
            replies=[dict(at=r["at"], reply=r["reply"]) for r in ans], paid=[dict(at=r["paid"], note=r["note"], key=r.key) for r in money], denied=[r.key for r in no], asked=[r.key for r in asks[c.key]])

@works("claim-coming")
def coming(p, ag):
    """The period that's still running. A signature that's chased now is there when the claim is (HH-604). It never says anything about how many visits there are."""
    if p.bad or not p.info: return
    b = book(p, ag); ep = b.eps[-1] if b.eps else None
    if not ep or ep.end: return
    n = (p.today - ep.soc).days // 30; first = shift(ep.soc, 30 * n); last = shift(first, 29); payer = next((r.body["payer_id"] for r in p.made["plan-answer"] if r.body["pays"] == "first"), p.info["payer_id"])
    if any(c["from"] == text(first) for c in p.all("claims")): return
    vs = [v for v in p.all("visits") if v["status"] == "done" and text(first) <= v["date"] <= text(p.today)]; vs.sort(key=lambda v: v["date"]); checks, _, _ = looked(p, ag, first, last, payer, vs, ep.soc); fails = [x for x in checks if x["state"] == MISSING]
    slim = lambda x: {k: x[k] for k in ("id", "name", "what", "says", "who", "record", "since", "more")}
    yield p.id, dict(patient=p.id, one=slim(fails[0]) if fails else None, payer_id=payer, payer=ours(ag, payer), branch=p.branch, first_day=first, last_day=last, days_left=(last - p.today).days, missing=[slim(x) for x in fails], checks=[dict(id=x["id"], name=x["name"], state=x["state"], says=x["says"]) for x in checks])

def comes_to(ag, g, last):
    """What Medicare pays for this group: (lowest, highest) in cents, or two Nones. It's a range because the group turns on how the function questions were answered."""
    w = grouper.weights(g.hipps, text(last)) if g and g.hipps else None
    try: rate = ag.rules.limit("payment-rates", text(last)).data["period_rate_cents"] if w else None
    except NoRule: rate = None
    return (rate and round(rate * float(w[0])), rate and round(rate * float(w[1])))

@works("claim-due")
def due(p, ag):
    """HH-727. A claim is a record like any other, and somebody has to start it. FAITH lists the visits and does the sums. A biller makes it."""
    if p.bad or not p.info: return
    payer = next((r.body["payer_id"] for r in p.made["plan-answer"] if r.body["pays"] == "first"), p.info["payer_id"]); rates = {r["discipline"]: int(r["rate_cents"]) for r in ag.all("payer-visit-rates") if r["payer_id"] == payer}; kind = (ag.get("payers", payer) or {}).get("kind")
    for soc, first, last, vs in unbilled(p, book(p, ag)):
        checks, g, plan = looked(p, ag, first, last, payer, vs, soc); n = Counter(v["discipline"] for v in vs); low, high = comes_to(ag, g, last); fails = [x for x in checks if x["state"] in (MISSING, UNSURE)]
        yield f"{p.id}:{text(first)}", dict(patient=p.id, branch=p.branch, payer_id=payer, payer=ours(ag, payer), kind=kind, start_of_care=soc, first_day=first, last_day=last, period=(first - soc).days // 30 + 1, visit_ids=[v.key for v in vs], visits=dict(n), days=[[v["date"], v["visit_type"], v["staff_id"]] for v in vs],
            group=g and g._asdict(), low_cents=low, high_cents=high, by_visit=sum(rates[d] * m for d, m in n.items()) if kind != "Medicare" and all(d in rates for d in n) else None, waits=[dict(name=x["name"], says=x["says"]) for x in fails])

# ---- Denials

@works("denial-line")
def denials(p, ag):
    """The payer's reason, held against the record. A yes to the payer names the piece. A no comes with the proof (HH-685)."""
    if p.bad: return
    made = {r.key: r.body for r in p.made["claim-check"]}; work = defaultdict(list)
    for w in sorted(p.all("appeal-work"), key=lambda w: (w["at"] or "", w.key)): work[w["denial"]].append(w)
    for r in sorted(p.all("denials"), key=lambda r: (r["denied"], r.key)):
        c = made.get(r["claim_id"]); ck = {x["id"]: x for x in c["checks"]} if c else {}; reason = (r["reason"] or "").lower(); proof, piece, holder, began, lesson, right = [], None, None, None, None, "can't tell"
        ref = p.one("referrals"); clerk = lambda role: desk(ag, role, p.branch)
        if "records not received" in reason:
            sent = [f for f in p.all("faxes") if f["direction"] == "Out" and f["result"] == "Delivered" and (f["claim_id"] or f.key.replace("FAX-", "")) == r["claim_id"] and f["at"][:10] <= r["denied"]]
            if sent: f = sent[-1]; right = "no"; proof = [dict(what=f"{many(f['pages'], 'page')} went by {f['route'].lower()} on {nice(f['at'])} at {clock_time(datetime.fromisoformat(text(f['at'])))}, and the receipt says {f['result'].lower()}", record=["faxes", f.key], at=f["at"])]; began = dict(where=ours(ag, r["payer_id"]), role=None); lesson = "The records got there. Send the receipt with the appeal, and keep a receipt with every packet."
            else: piece = "proof the records were sent"; holder = clerk("Compliance lead")["name"]; began = dict(where="The record request", role="Compliance lead"); lesson = "Nothing shows the records went out. Every packet keeps its receipt."; right = "can't tell"
        elif "face-to-face" in reason:
            x = ck.get("face"); shows = x and x["says"].split(" This checks the date.")[0].rstrip(".")          # a side note to the reader here isn't for the payer
            if x and x["state"] == MISSING: f = (x["more"] or ["visit_note_out_of_window"])[0]; right = "yes"; piece = FACE[f]; holder = office(ag, ref and ref["office_id"]); began = dict(where="The referral", role="Intake nurse"); proof = [dict(what=shows, record=x["record"], at=x["since"])]; lesson = {"visit_note_out_of_window": "Check the visit's date against the start of care before the first visit, and ask the office for one inside the dates.", "visit_note_wrong_problem": "Read what the visit was for before saying yes, and ask the office for one about the reason for home health.", "visit_note_missing": "Ask for the visit note the day the referral comes.", "visit_note_wrong_person": "Check who saw the patient before saying yes."}[f]
            elif x and x["state"] in (OK, NOT_NEEDED): right = "no"; d = next((d for d in p.all("documents") if d["kind"] == OFFICE), None); proof = [dict(what=shows, record=["documents", d.key] if d else x["record"], at=d and d["dated"])]; began = dict(where=ours(ag, r["payer_id"]), role=None); lesson = "The visit is in the record. Send the note with the appeal."
        elif "above the approved" in reason:
            x = ck.get("approval")
            if x and x["state"] == MISSING: q = [r_.body for r_ in p.made["approval-request"] if set(r_.body["past"] or ()) & set(x["more"])]; right = "yes"; piece = x["what"]; holder = clerk("Authorization clerk")["name"]; began = dict(where="The request for more visits", role="Authorization clerk"); proof = [dict(what=x["says"], record=x["record"], at=x["since"])]; lesson = (f"The next request was due {nice(q[0]['opened_at'])}, when the number left reached the plan's mark. " if q else "") + "Ask when the number left reaches the plan's mark, before the visits run out."
            elif x and x["state"] == OK: right = "no"; uses = next((r_.body["uses"] for r_ in p.made["plan-answer"] if r_.body["payer_id"] == r["payer_id"]), {}); l = [(a, n) for k in uses if (n := len(set(uses[k]) & set(c["visit_ids"]))) and (a := p.get("authorizations", k))]; proof = [dict(what=f"{a['approved_visits']} visits approved from {nice(a['first_day'])} to {nice(a['last_day'])}. {n} of them {'is' if n == 1 else 'are'} on this claim", record=["authorizations", a.key], at=a["answered"]) for a, n in l]; began = dict(where=ours(ag, r["payer_id"]), role=None); lesson = "Every visit has an approval behind it. Send the approvals with the appeal."
        if right == "can't tell" and not piece: piece = "the paper that would settle it"; holder = "nobody yet"; lesson = "FAITH doesn't know this reason. A person reads the payer's letter."
        w = work[r.key]; filed = r["appealed"] or next((x["at"][:10] for x in w if x["step"] == "filed"), None); rule = plan_rule(ag, r["payer_id"], r["denied"]); days = [d for d in (rule and rule.appeal is not None and shift(day(r["denied"]), rule.appeal), r["appeal_due"] and day(r["appeal_due"])) if d]; due = min(days, default=None); told = next((x for x in reversed(w) if x["step"] == "answer"), None); outcome = r["outcome"] if r["outcome"] != "Open" or not told else told["answer"]; over = outcome != "Open"; left = due and (due - p.today).days
        ok = next((x for x in reversed(w) if x["step"] == "yes"), None); drop = next((x for x in reversed(w) if x["step"] in ("let it stand", "opened again")), None); drop = drop and drop["step"] == "let it stand"
        covers = [["reason", "The payer's reason", r["reason"]], ["due", "The last day to appeal", str(due)]] + [["|".join(y["record"] or ["none"]), PROOF.get((y["record"] or [""])[0], "The proof"), y["what"]] for y in proof]; changed = moved(ok["covers"], covers) if ok else []; ok = None if changed else ok
        state = "won" if over and "paid" in (outcome or "").lower() else "over" if over else "waiting for an answer" if filed else "let stand" if drop else "too late" if left is not None and left < 0 else "ready to send" if ok else "appeal it" if right == "no" else "decide"
        yield r.key, dict(denial=r.key, patient=p.id, claim_id=r["claim_id"], payer_id=r["payer_id"], payer=ours(ag, r["payer_id"]), branch=p.branch, reason=r["reason"], denied=r["denied"], right=right, piece=piece, holder=holder, proof=proof, began=began, lesson=lesson, appeal_due=due, dates_disagree=len(set(days)) > 1, days_left=left if not filed and not over else None, appealed=filed, outcome=outcome, state=state, covers=covers, changed=changed, owner=clerk("Biller"),
            expected_cents=c and c["expected_cents"], first_day=c and c["first_day"], last_day=c and c["last_day"], yes=ok and dict(name=ok["name"], by=ok["by"], at=ok["at"]), work=[dict(step=x["step"], by=x["by"], name=x["name"], at=x["at"], note=x["note"], receipt=x["receipt"], answer=x["answer"], to=x["to"], due=x["due"], held_by=x["held_by"]) for x in w], packet=[y for y in proof])

@works("denial-lesson")
def lessons(p, ag):
    """What the denial taught, sent back to the desk where it began. There's no amount in it, because these desks work beside care (HH-025)."""
    for r in p.made["denial-line"]:
        b = r.body
        if b["right"] == "yes" and b["began"] and b["began"]["role"]: yield r.key, dict(patient=p.id, branch=p.branch, role=b["began"]["role"], where=b["began"]["where"], reason=b["reason"], at=b["denied"], piece=b["piece"], holder=b["holder"], lesson=b["lesson"], what=b["proof"][0]["what"] if b["proof"] else None)

# ---- Money that doesn't match its record

WHOLE = ("face", "plan", "orders", "notice", "assessment", "coverage")          # when one of these is missing, the whole claim rests on it and not one visit
@works("gap-line")
def gaps(p, ag):
    """What the record says against what was billed or paid, one line for each claim however many findings share it. Care that was given is held still: FAITH never adds a visit, and it never says a visit would have paid (HH-025, HH-604).
    could come in: money a signature, an appeal or a call to the plan can still bring. could go back: money that was paid and the record doesn't support. No price: FAITH says why it can't tell."""
    rate = {(r["payer_id"], r["discipline"]): int(r["rate_cents"]) for r in ag.all("payer-visit-rates")}
    denial = {r.body["claim_id"]: r.body for r in p.made["denial-line"]}
    for r in p.made["claim-check"]:
        c = r.body; bad = {x["id"]: x for x in c["checks"] if x["state"] == MISSING}; d = denial.get(c["claim_id"]); up = down = None; why = ""; found = [x["name"] for x in bad.values()]
        if c["open_cents"] < 0: stage, down, why = "Paid", -c["open_cents"], "The claim was corrected, and the plan had already paid more than it comes to now."; who, found = desk(ag, "Biller", p.branch), ["Paid more than the corrected claim"] + found
        elif c["stage"] in ("held", "changed since the yes", "authorized", "ready for a person"):
            if not c["one"]: continue
            stage, up, why = "Before the claim", c["open_cents"], f"The claim waits on {c['one']['what']}."; who = c["one"]["who"]
        elif d and d["state"] not in ("won", "over", "let stand"):
            stage, who = "Denied", d["owner"]; found = [d["reason"]] + [x for x in found if d["right"] == "no" or x not in ("Face-to-face visit", "The plan's approval")]
            if d["right"] == "no" and d["state"] != "too late": up, why = c["open_cents"], "The record has the proof, so the plan's reason doesn't hold."
            else: why = "Too late to appeal." if d["state"] == "too late" else f"It turns on {d['piece']}, and nobody can say yet if that can be had."
        elif c["stage"] == "paid short": stage, up, who, why = "Paid", c["open_cents"], desk(ag, "Biller", p.branch), "The plan paid less than its own rates come to."; found = ["Paid less than the contract"] + found
        elif c["look_back"]:
            if not bad: continue
            stage, who = "Paid" if c["paid_cents"] else "Sent", next(iter(bad.values()))["who"]; lines = {k for i in ("notes", "approval", "evv") if i in bad for k in bad[i]["more"]}
            if any(k in bad for k in WHOLE): down, why = c["paid_cents"] or c["expected_cents"], f"All of it rests on {next(bad[k]['what'] for k in WHOLE if k in bad)}."
            elif lines:
                v = [rate.get((c["payer_id"], (p.get("visits", k) or {}).get("discipline"))) for k in lines]
                if all(v): down, why = sum(v), f"{many(len(lines), 'visit')} at the plan's own rates."
                else: why = f"{c['payer']} pays for each 30 days and not for each visit, so FAITH can't put a price on {many(len(lines), 'visit')}."
            else: why = "FAITH can't say what it changes."
        else: continue
        if {"diagnosis", "group"} & set(bad): up, down, why = None, None, "A coder settles the diagnosis before anybody puts a number on this."          # no amount sits beside a question about a diagnosis, whatever else is missing
        yield c["claim_id"], dict(claim_id=c["claim_id"], patient=p.id, payer_id=c["payer_id"], payer=c["payer"], branch=c["branch"], stage=stage, found=found, why=why, up_cents=up, down_cents=down, priced=up is not None or down is not None, who=who, checks=list(bad), first_day=c["first_day"], last_day=c["last_day"], expected_cents=c["expected_cents"], paid_cents=c["paid_cents"], since=(c["one"] or {}).get("since"), denial=d and d["denial"])

# ---- When Medicare asks for the records

@works("record-packet")
def packets(p, ag):
    if p.bad: return
    made = {r.key: r.body for r in p.made["claim-check"]}; notes = papers(p)
    for r in p.all("record-requests"):
        c = made.get(r["claim_id"])
        if not c: continue
        a, z = c["first_day"], c["last_day"]; parts = []; ck = {x["id"]: x for x in c["checks"]}; asked = r["asked"]
        def put(name, state, says, rec, field=None, words=None): x = p.get(*rec) if rec else None; at = x and field and x.known(field); parts.append(dict(name=name, state=state, says=says, record=rec, at=text(at) if at else None, mark=zlib.crc32((words or "").encode())))
        for o in list(dict.fromkeys([(plans_of(p) or [None])[0], plan_for(p, a, z)])) + [o for o in orders_on(p, a, z) if not o["diagnoses"]]:
            if o: put(o["kind"], "in" if o["signed"] else "missing", f"Taken {nice(o['taken'])}, " + (f"signed {nice(o['signed'])}" if o["signed"] else "not signed"), ["orders", o.key], "signed", o["text"])
        for d in sorted((d for d in p.all("documents") if d["kind"] in (OFFICE, SUMMARY, DOCTOR, "Home health referral order")), key=lambda d: d["dated"] or ""): put(d["kind"], "in" if d["signed_at"] else "missing", f"{nice(d['dated'])}, {d['author'] or 'no name on it'}", ["documents", d.key], "signed_at", d["text"])
        if ck["face"]["state"] == MISSING: put("Face-to-face visit", "missing", ck["face"]["says"], ck["face"]["record"])
        for x in sorted((x for x in p.all("assessments") if x["completed"] and x["completed"] <= z), key=lambda x: x["completed"])[-1:]: put(f"{x['reason_name']} assessment", "in", f"Finished {nice(x['completed'])}", ["assessments", x.key], "completed")
        for i in c["visit_ids"]:
            v = p.get("visits", i); t = notes.get(i); d = t and t[1]; said = d and d.source == "documents" and d["attested"]; signed = d and d.source == "documents" and (d["signed_at"] or said and said["at"]); put(f"Note for the {visit_words(v)}", "in" if signed else "missing", (f"Signed statement of {nice(said['at'])}" if said else f"Signed {nice(d['signed_at'])}") if signed else "Not signed" if d else "No note", ["documents", d.key] if d and d.source == "documents" else ["visits", i], "signed_at" if signed else None, d and d["text"])
        for d in p.all("documents"):
            if d["kind"] == "Discharge summary" and a <= (d["dated"] or "") <= text(shift(day(z), 10)): put(d["kind"], "in" if d["signed_at"] else "missing", nice(d["dated"]), ["documents", d.key], "signed_at", d["text"])
        w = sorted((x for x in p.all("packet-work") if x["claim_id"] == r["claim_id"]), key=lambda x: (x["at"] or "", x.key)); ok = next((x for x in reversed(w) if x["step"] == "yes"), None); sent = r["sent"] or next((x["at"][:10] for x in w if x["step"] == "sent"), None)
        due = day(r["due"]); ready = shift(due, -ag.rules.limit("packet-ready", r["asked"]).data["amount"]); short = [x for x in parts if x["state"] == "missing"]; took = next((x for x in reversed(w) if x["step"] == "took"), None); told = next((x for x in reversed(w) if x["step"] == "outcome"), None); outcome = r["outcome"] or told and told["answer"]
        covers = [["|".join(x["record"] or ["none"]) + "|" + x["name"], x["name"], x["state"], x["says"], x["mark"]] for x in parts]; changed = moved(ok["covers"], covers) if ok else []; ok = None if changed else ok; own = person(ag, took["by"]) if took else desk(ag, r["owner"] or "Compliance lead", p.branch)
        state = "answered" if sent and outcome else "sent" if sent else "ready to send" if ok else "a page is missing" if short else "waiting for a yes"          # a yes covers the packet as that person saw it, a missing page and all
        yield r.key, dict(request=r.key, patient=p.id, claim_id=r["claim_id"], payer=c["payer"], branch=p.branch, asked=r["asked"], due=r["due"], ready_by=ready, days_left=(due - p.today).days if not sent else None, late=not sent and p.today > due, owner=own, owner_since=r["asked"], parts=parts, short=[x["name"] for x in short], ready_since=max([asked] + [x["at"][:10] for x in parts if x["at"]]) if not short else None, covers=covers, changed=changed, sent=sent, sent_early=sent and (due - day(sent)).days, outcome=outcome,
            yes=ok and dict(name=ok["name"], by=ok["by"], at=ok["at"]), state=state, first_day=a, last_day=z, work=[dict(step=x["step"], by=x["by"], name=x["name"], at=x["at"], note=x["note"], receipt=x["receipt"], answer=x["answer"]) for x in w])

# ---- The money, counted from both ends

@works_agency("deposit-match")
def deposits(ag, made):
    """Each deposit beside the payments a plan sent that day."""
    by = defaultdict(list)
    for p in ag.patients.values():
        for r in p.all("remittances"): by[r["payer_id"], r["paid"]].append(r)
    ours_ = defaultdict(int)
    for d in ag.all("bank-deposits"): ours_[d["payer_id"], (d["notice"] or d["date"])[:10]] += d["amount_cents"]          # notice: a person matched it to the notice of another day
    for (payer, at) in sorted(set(by) | set(ours_), key=lambda x: (x[1], x[0])):
        l = sorted(by[payer, at], key=lambda r: r["claim_id"]); told = sum(r["paid_cents"] for r in l); got = ours_.get((payer, at)); yield f"{at}-{payer}", None, None, dict(date=at, payer_id=payer, payer=ours(ag, payer), claims=[r["claim_id"] for r in l], told_cents=told, bank_cents=got, off_cents=(got or 0) - told, short=[r["claim_id"] for r in l if r["paid_cents"] != r["expected_cents"]], state="matched" if (got or 0) == told else "no deposit yet" if got is None else "no payment notice" if not l else "off")

@works_agency("money-tie")
def tie(ag, made):
    """Totals that have to agree, each counted from its own records."""
    earned, cash, bank, claims_paid, expected = Counter(), Counter(), Counter(), 0, Counter(); told = 0; put = lambda key, name, a, b, aw, bw, **k: (key, None, None, dict(name=name, left=aw, right=bw, left_cents=a, right_cents=b, off_cents=a - b, ties=a == b, **k))
    for p in ag.patients.values():
        for c in p.all("claims"): earned[c["to"][:7]] += c["expected_cents"]; claims_paid += c["paid_cents"] or 0
        for r in p.all("remittances"): cash[r["paid"][:7]] += r["paid_cents"]; told += r["paid_cents"]; expected["paid"] += r["expected_cents"]
    for d in ag.all("bank-deposits"): bank[d["date"][:7]] += d["amount_cents"]
    yield put("paid", "Paid on the claims and on the payment notices", claims_paid, told, "The claims", "The payment notices"); yield put("bank", "Payment notices and the bank", told, sum(bank.values()), "The payment notices", "The bank")
    for r in sorted(ag.all("ledger"), key=lambda r: r["month"]):
        if r["account"] == "Revenue earned": yield put(f"earned-{r['month']}", "Earned on claims and on the books", earned[r["month"]], r["amount_cents"], "The claims", "The books", month=r["month"])
        if r["account"] == "Cash received": yield put(f"cash-{r['month']}", "Received at the bank and on the books", bank[r["month"]], r["amount_cents"], "The bank", "The books", month=r["month"])
