"""The ten checks on every referral, what doesn't match, how long is left, and what the clinician should know before the door
(HH-651 to HH-654 at the referral, HH-695 to HH-698).

It reads the packet with reading/packet.py and works out the same answers a careful intake nurse would, with the page and the exact
words behind each. Every check is a function of one moment: what had arrived by then. That's how FAITH knows what a packet looked
like the hour it landed, when something stopped matching and what settled it. Nothing here is about one patient or one office.

    referral            the referral itself: where it came from, the first visit's deadline and every open gap
    referral-check      ten for each referral, always all ten
    mismatch-referral   one item for one thing that doesn't match, or that would hold the claim. interrupts says if it's worth stopping someone
    first-brief         what intake learned, for whoever goes first

A gap that's only missing never interrupts anyone while there's time. Two pages that disagree do. Neither holds up care."""
import re
from collections import namedtuple
from datetime import timedelta
from types import SimpleNamespace as Box
from . import works, needs
from .windows import many, shift, text
from .. import doses
from ..reading import packet
from ..rules.dates import day, day_end, moment
from ..rules.library import NoRule
from ..words import clock_time, DISCIPLINE, short_day

CHECKS = [("face-to-face", "Face-to-face visit"), ("skilled-need", "Skilled need"), ("homebound", "Homebound"), ("order", "The order"), ("diagnoses", "Diagnoses"), ("medicines", "Medicines"), ("who-signs", "Who will sign"), ("payer", "Payer"), ("getting-there", "Getting there safely"), ("other-care", "Other care")]
MET, NOT, UNSURE = "met", "not met", "can't tell"
SUMMARY, DOCTOR, OFFICE, PROBLEMS, ORDER, ANSWER, COVER = "Hospital discharge summary", "Hospital doctor note", "Visit note from the ordering office", "Office problem list", "Home health referral order", "Answer from the office", "Referral cover sheet"
HOSPITAL_LIST, OFFICE_LIST, NURSES = "Hospital medicine list", "Office medicine list", "Hospital nursing note"
REPORTS = (packet.PATIENT_LIST, packet.PHARMACY)
KINDS = {SUMMARY, DOCTOR, OFFICE, PROBLEMS, ORDER, ANSWER, COVER, HOSPITAL_LIST, OFFICE_LIST, *REPORTS, NURSES, "Hospital therapy note", "Operative note", "Insurance page", "Test results", "Advance directive", packet.BLANK, packet.OTHER}          # pages from outside. Everything else in the chart is ours
TELLS = (SUMMARY, DOCTOR, OFFICE, NURSES, "Hospital therapy note", "Operative note")          # pages that say how the patient is
ONE_PACKET = timedelta(hours=1)          # pages that come within the hour are one packet
SERVICE = {**{k: v.lower() for k, v in DISCIPLINE.items()}, "SN": "nursing", "AIDE": "an aide", "MSW": "social work"}
ASKS = re.compile(r"\b(?:needs?|requir\w+|recommend\w*|refer\w*|order\w*|benefit|warrant\w*|indicated)\b", re.I)
WHO = dict(order_vs_note="The ordering office", visit_note_wrong_problem="The office that sent the referral", visit_note_out_of_window="The office that sent the referral", visit_note_wrong_person="The office that sent the referral", visit_note_missing="The office that sent the referral",
           medicine_lists_disagree="The nurse with the prescriber", homebound_contradicted="The clinician", first_visit_late="Intake", open_with_another_agency="Intake", on_hospice="Intake")
CLOSES = dict(order_vs_note="A new signed order, or a signed note saying the service isn't wanted", medicine_lists_disagree="One settled list, with who settled it", homebound_contradicted="A note on what is true about leaving home", first_visit_late="A note saying why, or an ordered start date",
              open_with_another_agency="The other agency's discharge, or the referral is declined", on_hospice="Word from the hospice on who gives which care, or the referral is declined")
NEED = dict(blood_thinner="a new blood thinner", wound_care="a wound or incision that needs care", teaching="something new to learn", injection_iv="medicine by needle or IV", catheter="a catheter", ostomy="an ostomy", tube_airway="a feeding or breathing tube", oxygen="new oxygen", oral_medicines="medicines that are being changed", observation="something a nurse has to watch")
COMMON = set("with from after home health care visit check follow routine change changes high low right left both upper lower long term problem patient needs history other more general new and the for his her".split())

Out = namedtuple("Out", "result why pages goes side missing voices urgent item by family reports", defaults=((), None, None, (), None, False, None, None, None, None))
# item: (flag, sentence, interrupts, due). by: the page or record that made it so

def blank(why): return {"blank": why}
def on(d, near):
    """A day in words, with the year when it isn't the year of the day beside it."""
    d = day(d); return short_day(d) + (f", {d.year}" if d.year != day(near).year else "")
def cap(s): return s[:1].upper() + s[1:]
def low(s): return s[:1].lower() + s[1:] if s and not s[1:2].isupper() else s or ""          # for the middle of a sentence. CHF stays CHF
def both(l): l = list(l); return ", ".join(l[:-1]) + " and " + l[-1] if len(l) > 1 else "".join(l)
def stems(s): return {w[:6] for w in re.findall(r"[a-z]{3,}", (s or "").lower()) if w not in COMMON}
def families(s): return {f for c, f in packet.conditions(s or "").items() if c not in packet.VAGUE}
def alike(a, b):
    """Whether two short descriptions are about the same thing: conditions of the same kind, or the same words when FAITH doesn't know one of them."""
    x, y = families(a), families(b); return bool(x & y if x and y else stems(a) & stems(b))

class Case:
    """One patient's referral, with every page and when it came."""
    def __init__(w, p, ag, r):
        w.p, w.ag, w.r, w.now, w.id = p, ag, r, p.now, r.key; w.got = moment(r["received_at"]); w.papers, w.ours = [], []
        for d in p.all("documents"):
            k = d["kind"] or packet.OTHER; x = Box(key=d.key, at=d.first_known, kind=k, text=d["text"] or "", dated=d["dated"], by=d["author"], rec=d, answers=(), sure=False)
            if not d["visit_id"] and k in KINDS:
                x.f = packet.read(x.text, k); x.dated, x.by = x.dated or x.f["dated"], x.by or x.f["author"]; w.papers.append(x)
            elif (d["visit_id"] or k == "Coordination note") and k != "Missed visit note": w.ours.append(x)
        w.asked = [q for q in p.all("outside-request") if q["referral"] in (None, r.key) and q["checks"]]
        for q in w.asked:
            shut = q["closed_by"] or {}; settles = tuple(shut.get("settles", q["checks"]))          # a person says which checks an answer meets. "Call me Monday" is an answer and meets none
            if back := [x for x in w.papers if x.rec["answers"] == q.key]: x = next((x for x in back if x.key == shut.get("doc_id")), back[0]); x.answers, x.sure = settles, "settles" in shut
            elif q["answer"]: x = Box(key=q.key, at=q.known("answer"), kind=ANSWER, text=q["answer"], dated=str(q["answered_at"] or q.known("answer"))[:10], by=q["asked_of"] if isinstance(q["asked_of"], str) else None, rec=q, answers=settles, sure="settles" in shut); x.f = packet.read(x.text, ANSWER); w.papers.append(x)
        w.papers.sort(key=lambda x: (x.at, x.key)); w.ours.sort(key=lambda x: (x.at, x.key))
        listed = {k for f in p.all("faxes") if f["direction"] == "In" for k in f["documents"] or ()}; here = [x.at for x in w.papers if x.at <= w.got + ONE_PACKET]
        w.arriving = w.now < w.got + ONE_PACKET and bool(listed - {x.key for x in w.papers}); w.landed = max([w.got, *here])
        w.clock = next((row.body for row in p.made["clock"] if row.key == f"{p.id}:first-visit"), None)
        first_day = max(w.got.date(), day(r["home_on"]) if r["home_on"] else w.got.date())
        w.first = min((v for v in p.all("visits") if v["status"] == "done" and v["visit_type"] == "SOC" and v["date"] and day(v["date"]) >= first_day), key=lambda v: v["date"], default=None)
        w.decided = r["decision"] or ""; w.over = None          # what ended the referral, so nobody has to settle anything
        if w.decided.startswith("Declined"): w.over = (r.known("decision"), "The referral was declined")
        elif "not admitted" in w.decided: w.over = (r.known("decision"), "The patient wasn't admitted")
        w.main = next((v for v in (*(x.f["why_home"] for x in w.papers if x.kind == ORDER), *(x.f["why_home"] for x in w.papers if x.kind != ORDER), r["reason"]) if v), ""); w.main = low(packet.CODE.sub("", w.main).strip(" -:,()"))
        w.kept = {}

    # What had arrived by a moment
    def pages(w, t, *kinds): return [x for x in w.papers if x.at <= t and (not kinds or x.kind in kinds)]
    def orders(w, t): return [x for x in w.pages(t, ORDER, ANSWER) if x.kind == ORDER or x.rec.source != "documents" or x.rec["signed_at"] or x.f["signed"]]          # an answer nobody signed orders nothing
    def notes(w, t): return [x for x in w.ours if x.at <= t]
    def start(w, t):
        """The start of care, or the day it's planned for. And when that day is real, the time FAITH learned it."""
        if w.first and (at := w.first.known("status")) <= t: return day(w.first["date"]), at
        return day(w.r["ordered_start"] or w.clock and w.clock["due"] or w.got), None
    def ordered(w, t):
        """{discipline: the page or order that asked for it}, and what the office said isn't wanted."""
        if t in w.kept: return w.kept[t]
        got, no = {}, {}
        for x in w.orders(t):
            for s in x.f["services"]: got.setdefault(s["discipline"], (x, s["words"], x.at))
            for s in x.f["refused"]: no.setdefault(s["discipline"], (x, s["words"], x.at))
        for o in w.p.all("orders"):
            at = counts(o)
            if at and at <= t:
                for f in o["frequencies"] or (): got.setdefault(f["discipline"], (o, o["text"], at))
        w.kept[t] = got, no; return w.kept[t]
    def rule(w, name, on):
        try: return w.ag.rules.limit(name, on)
        except NoRule: return None
    def answered(w, slug, t):
        """The office's answer about one check. When nobody marked what it settles, the words have to say something: "We'll call you back" doesn't."""
        return next((x for x in reversed(w.pages(t)) if slug in x.answers and (x.sure or not any(packet.yes("no answer", s) for _, s in packet.sentences(x.text)))), None)
    def who(w, name):
        """A practitioner by name, from the agency's own list."""
        if not hasattr(w.ag, "by_name"): w.ag.by_name = {d["name"]: d for d in w.ag.all("practitioners")}
        return w.ag.by_name.get(packet.plain_name(name))

    # Voices
    def says(w, words, x): return dict(says=words, **{"from": " from ".join(v for v in (x.kind, x.by) if v)}, at=x.dated or text(x.at), doc_id=x.key)
    def order_voice(w, t):
        x = next(iter(w.pages(t, ORDER)), None)
        return w.says(core(x), x) if x else blank("There's no order in the packet")
    def clinician(w, t, find, otherwise="Nothing is charted about this yet"):
        """The first thing our own people wrote about it."""
        if not (l := w.notes(t)): return blank("Nobody from the agency has seen the patient yet")
        for x in l:
            for s in x.text.split("\n"):
                if (hit := find(s)) and not (packet.teller(hit) and len(packet.sentences(hit)) == 1): return w.says(hit, x)          # what the family told them has its own line
        return blank(otherwise)
    def voices(w, t, doc=None, clin=None, twin=None, order=None): return dict(documentation=doc or blank("Nothing in the packet speaks to this"), order=order or w.order_voice(t), clinician=clin or blank("This isn't the clinician's to settle" if w.notes(t) else "Nobody from the agency has seen the patient yet"), twins=twin or blank("No rule speaks to this"))

def counts(o):
    """When an order speaks for the doctor: the day it's signed, or the day a clinician took it by phone, wrote it down here and read it back. The signature is still owed, and Orders keeps asking for it."""
    return o["signed"] and o.known("signed") or (o.first_known if o["here"] and o["read_back"] else None)
def asks_for(x):
    """What a page says the patient needs done: [(words, discipline, what for)]."""
    if not hasattr(x, "asks"): x.asks = [(n["words"], "SN", NEED.get(n["need"], "something a nurse is needed for")) for n in x.f["nurse"]] + [(s["words"], s["discipline"], None) for s in x.f["services"] if s["discipline"] in ("SN", "PT", "OT", "ST") and ASKS.search(s["words"])]
    return x.asks
def core(x, n=240):
    """The part of a page that matters, copied as one piece: the whole text when it's short, or from the first fact to the last without the headings around them."""
    s = packet.flat(x.text); f = x.f; l = [y["words"] for k in ("services", "treatments", "medicines") for y in f[k]] + [f["words"][k] for k in ("why_home", "purpose", "only") if f[k]] if len(s) > n else []
    at = [(i, i + len(w)) for w in map(packet.flat, l) if (i := s.find(w)) >= 0]; s = s[min(a for a, _ in at):max(b for _, b in at)] if at else s
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0]
def joined(x, l):
    """Words from one page side by side, with dots where something between them is left out."""
    l = list(dict.fromkeys(l)); s = " ".join(l); return s if packet.holds(x.text, s) else " ... ".join(l)
def page(x, words): return dict(doc_id=x.key, kind=x.kind, dated=x.dated, page=x.rec["page_from"] if x.rec.source == "documents" else None, words=words)
def twin(says, frm, at): return {"says": says, "from": frm, "at": text(at)}

# ---- The ten checks. Each answers for one moment

def face(w, t):
    start, real = w.start(t); r = w.rule("face-to-face", start); first, last = (shift(start, -r.data["days_before"]), shift(start, r.data["days_after"])) if r else (None, None)
    order = w.order_voice(t); goes = dict(goes="Office", side="partner"); begun = f"care started {short_day(start)}" if real else f"the first visit is planned by {short_day(start)}"
    rule = twin(f"A visit about {w.main or 'the main reason for home health'}, from {on(first, start)} to {on(last, start)}, because {begun}", f"The rule library, {r.name.lower()}, version {r.version}", t) if r else blank("No version of the rule covers that day")
    def judge(x):
        """What's wrong with this visit note, and what FAITH can't tell about it."""
        wrong, unsure = [], []; law = w.rule("face-to-face", x.dated or start)
        if not law: return [], ["no version of the rule covers that day"]
        a, z = shift(start, -law.data["days_before"]), shift(start, law.data["days_after"])
        if not x.dated: unsure.append("the note has no date")
        elif not a <= day(x.dated) <= z: wrong.append(("visit_note_out_of_window", f"The visit was {on(x.dated, start)}, {many(abs((day(x.dated) - start).days), 'day')} {'before' if day(x.dated) < start else 'after'} {'care started' if real else 'the planned start'}, and it has to be from {on(a, start)} to {on(z, start)}."))
        why = x.f["reason"] or (x.f["diagnoses"][0]["words"] if x.f["diagnoses"] else "") or next((s.text for s in packet.sentences(x.text) if packet.conditions(s.text)), "")          # a note with no reason written is about the first problem it names
        if not w.main: unsure.append("nothing says what home health is for, so there's nothing to hold the note against")
        elif not alike(why, w.main):
            if why and packet.conditions(why) and not families(x.text) & families(w.main): wrong.append(("visit_note_wrong_problem", f"The visit note says the visit was for {low(why)}, and home health is for {w.main}."))
            else: unsure.append("the note doesn't say plainly what the visit was about" if not why else f"the note says {low(why)}, and FAITH can't tell if that's about {w.main}")
        doc = w.who(x.by); does = packet.title(doc["title"]) if doc else x.f["author_is"] or packet.title(x.by or ""); allowed = law.data.get("who") or []
        if x.f["seen"] == "by phone": wrong.append(("visit_note_wrong_person", "The visit was by phone, and it has to be in person or by video."))
        elif does and does not in allowed: wrong.append(("visit_note_wrong_person", f"{x.by} did the visit, and it has to be a {', '.join(allowed[:-1])} or {allowed[-1]}."))
        elif not does: unsure.append(f"FAITH doesn't know if {x.by} may do this visit" if x.by else "the note doesn't say who did the visit")
        elif law.data.get("same_as_certifier") and x.kind == OFFICE and doc and doc.key not in (w.r["ordering_practitioner"], w.r["following_practitioner"]): wrong.append(("visit_note_wrong_person", f"{x.by} did the visit, and on that day the rule wanted the one who certifies."))
        return wrong, unsure
    notes = [x for x in w.pages(t, DOCTOR, OFFICE, SUMMARY) if x.kind != SUMMARY or x.f["seen"]]; seen = [(x, *judge(x)) for x in notes]
    quote = lambda x: x.f["words"].get("reason") or x.f["words"].get("why_home") or core(x)
    if ok := next((x for x, wrong, unsure in seen if not wrong and not unsure), None):
        return Out(MET, f"Seen {on(ok.dated, start)} for {low(ok.f['reason']) or w.main}. It has to be from {on(first, start)} to {on(last, start)}.", [page(ok, quote(ok))], voices=w.voices(t, w.says(quote(ok), ok), twin=rule, order=order), by=ok)
    if (bad := next(((x, wrong) for x, wrong, _ in reversed(seen) if wrong), None)) and all(wrong for _, wrong, _ in seen):          # while another note might count, nobody can say none does
        x, wrong = bad; v = w.voices(t, w.says(quote(x), x), twin=rule, order=order)
        return Out(NOT, " ".join(s for _, s in wrong), [page(x, quote(x))], voices=v, missing=["a visit note that counts"], item=(wrong[0][0], " ".join(s for _, s in wrong), True, day_end(last) if last else None), by=x, **goes)
    if seen: x, _, unsure = next(s for s in reversed(seen) if not s[1]); return Out(UNSURE, cap(both(unsure)) + ".", [page(x, quote(x))], voices=w.voices(t, w.says(quote(x), x), twin=rule, order=order), missing=["a visit note that says so plainly"], by=x, **goes)
    says = next((x for x in w.pages(t) if x.f["seen"]), None); why = f"No visit note is in the packet{', though the ' + says.kind.lower() + ' says there was a visit' if says else ''}." + (f" One is needed by {short_day(last)}." if last else "")
    return Out(NOT, why, [page(says, says.f["words"]["seen"])] if says else [], voices=w.voices(t, w.says(says.f["words"]["seen"], says) if says else blank("There's no visit note in the packet"), twin=rule, order=order), missing=["the visit note"], item=("visit_note_missing", why, bool(last) and t > day_end(last), day_end(last) if last else None) if t >= w.landed else None, **goes)

def skilled(w, t):
    got, _ = w.ordered(t); asked = set(got) or set(w.r["disciplines"] or ()); found = {}; why_for = []
    for x in w.pages(t, ORDER, ANSWER, DOCTOR, OFFICE):
        for _, s in packet.sentences(x.text):
            for need, means, a, b in needs.matches("order", None, re.sub(r"\d", "0", s.lower())):
                if means == "shows": found.setdefault(need, page(x, needs.passage(s, a, b)))
        if x.kind in (ORDER, ANSWER):
            for s in x.f["services"]: s["discipline"] in needs.THERAPY and found.setdefault(needs.THERAPY[s["discipline"]], page(x, s["words"]))
        if x.kind == ORDER and (s := x.f["words"].get("purpose")): why_for.append(page(x, s))
    for x in w.pages(t, *TELLS):
        for n in x.f["nurse"]: found.setdefault({"blood_thinner": "teaching"}.get(n["need"], n["need"]), page(x, n["words"]))
    fits = {n: p for n, p in found.items() if n in needs.DOES and set(needs.DOES[n]) & asked}; opens = asked & {"SN", "PT", "ST"}; sheet = next(iter(w.pages(t, ORDER)), None)
    names = both(sorted({w.ag.rules.need(n, w.got).name.lower() for n in fits})) if fits else ""; rule = lambda s: twin(s, "Medicare's kinds of skilled need, in the rule library", t)
    base = lambda says, l: dict(pages=l[:3], voices=w.voices(t, dict(says=l[0]["words"], **{"from": l[0]["kind"]}, at=l[0]["dated"], doc_id=l[0]["doc_id"]) if l else None, twin=rule(says), clin=w.clinician(t, lambda s: s if s.startswith("Interventions: ") else None)))
    if not asked: return Out(NOT, "Nothing in the packet says what's ordered.", goes="Office", side="partner", missing=["what's ordered"], **base("Part-time nursing, physical therapy or speech therapy has to be needed", []))
    if not opens: return Out(NOT if "OT" not in asked else UNSURE, f"Only {both(SERVICE[d] for d in sorted(asked))} is ordered, and that can't open home health by itself.", goes="Office", side="partner", missing=["nursing, physical therapy or speech therapy"], **base("Nursing, physical therapy or speech therapy opens the case", why_for))
    if (w.main or why_for or w.pages(t, *TELLS)) and any(n in needs.THERAPY.values() or n == "maintenance_therapy" or "SN" in needs.DOES[n] for n in fits): return Out(MET, f"The record supports {names}.", by=next(iter(w.pages(t, ORDER)), None), **base(f"This fits {names}", sorted(fits.values(), key=lambda p: p["kind"] == ORDER)))
    if why_for: return Out(UNSURE, "What the order asks for isn't a kind of skilled need FAITH knows. That isn't the same as not covered, so a nurse decides.", goes="Nurse", side="neither", missing=["a nurse's decision on the skilled need"], **base("This fits nothing on the list, and the list isn't closed", why_for))
    return Out(NOT, f"The order asks for {both(SERVICE[d] for d in sorted(opens))}, and nothing says what for.", goes="Office", side="partner", missing=["what the service is for"], **base("The reason for the service has to show in the record", [page(sheet, core(sheet))] if sheet else []))

def homebound(w, t):
    l = [(x, s) for x in w.pages(t) for s in x.f["leaving"]] + [(x, s) for x in w.notes(t) for line in x.text.split("\n") for s in packet.leaving(line)]
    out = [(x, s) for x, s in l if "out" in s["says"]]; shows = [(x, s) for x, s in l if {"help", "effort", "rarely", "homebound"} & set(s["says"]) and "out" not in s["says"]]
    cleared = next(((x, s) for x, s in l if "not out" in s["says"] and out and x.at > out[-1][0].at), None); answer = w.answered("homebound", t); answer = None if answer and not answer.sure and any(x is answer and "out" in s["says"] for x, s in l) else answer; told = [(x, s) for x, s in l if s["told"]]
    family = dict(says=told[-1][1]["words"], **{"from": f"The {told[-1][1]['told']}, in the {told[-1][0].kind.lower()}"}, at=told[-1][0].dated) if told else None
    ours = [x for x in l if x[0] in w.ours and x not in told]; theirs = [x for x in l if x[0] not in w.ours and x not in told]; rule = twin("Both tests: leaving takes help or isn't safe, and it's rare or takes great effort. A rare or short trip, church and medical care are all right", "Medicare Benefit Policy Manual, chapter 7", t)
    v = lambda doc, clin: w.voices(t, doc and w.says(doc[1]["words"], doc[0]), twin=rule, clin=w.says(clin[1]["words"], clin[0]) if clin else None if not w.notes(t) else blank("Nothing is charted about leaving home yet"))
    if out and not cleared and not answer:
        x, s = out[-1]; o = next((y for y in reversed(shows) if y[0].at <= x.at), shows[0] if shows else None)
        line = f"One page says \"{o[1]['words'].strip()}\" and another says \"{s['words'].strip()}\"" if o else f"The order is for home health, and a page says \"{s['words'].strip()}\""
        newest = lambda l: out[-1] if out[-1] in l else l[-1] if l else None
        return Out(UNSURE if o else NOT, line, [page(y[0], y[1]["words"]) for y in (o, out[-1]) if y], goes="First visit's brief" if not w.first or w.first.known("status") > t else "Nurse", side="neither", missing=["what's true about leaving home"], voices=v(newest(theirs), newest(ours)), item=("homebound_contradicted", line, True, None), by=x, family=family)
    says = {k for _, s in shows for k in s["says"]}; best = sorted(shows, key=lambda y: -len({"help", "effort", "rarely"} & set(y[1]["says"]))); by = (cleared or (answer, 0) if out else best[0] if best else (None,))[0]
    vs = v(theirs and next((y for y in best if y in theirs), theirs[0]) or None, next((y for y in best if y in ours), None)); pages = [page(x, s["words"]) for x, s in (best[:2] if not cleared else [cleared, *best[:1]])]
    if "help" in says and says & {"effort", "rarely"}: return Out(MET, "The record says leaving home takes help, and that it's rare or takes great effort.", pages, voices=vs, by=by, family=family)
    miss = [m for m, ok in (("what help it takes to leave home", "help" in says), ("how hard or how rare leaving home is", says & {"effort", "rarely"})) if not ok]
    return Out(UNSURE, "Nothing in the packet says how the patient leaves home." if not says else f"The packet doesn't say {both(miss)}.", pages, goes="First visit's brief", side="partner", missing=miss, voices=vs, family=family)

def left_off(w, t):
    """Treatments a page describes that no order names: [(page, need, words)]."""
    nurse = w.ordered(t)[0].get("SN")
    if w.answered("order", t) or not nurse or getattr(nurse[0], "kind", None) != ORDER: return []          # no nursing at all is its own finding, and nursing the office added later was added for this
    def named(x):
        if not hasattr(x, "names"): x.names = {h["means"] for h in packet.said(x.text, "covers") if not h["no"]}
        return x.names
    on_it = {n for x in w.orders(t) for n in named(x)} | {h["means"] for o in w.p.all("orders") if (at := counts(o)) and at <= t for h in packet.said(o["text"], "covers")}
    return [(x, n["need"], n["words"]) for x in w.pages(t, *TELLS) for n in x.f["nurse"] if n["need"] in NAMED and n["need"] not in on_it]
NAMED = {m for *_, m in packet.WORDS["covers"]}

def order(w, t):
    got, no = w.ordered(t); l = w.pages(t, ORDER); v = lambda x=None, s=None, clin=None, tw=None: w.voices(t, w.says(s, x) if x else None, twin=tw, clin=clin or w.clinician(t, lambda s: next((h["words"] for h in packet.said(s, "nurse") if not h["no"] and not h["told"]), None)))
    if not l and not got: return Out(NOT, "There's no order in the packet.", goes="Office", side="partner", missing=["a signed order"], voices=v())
    said = [(x, *a) for x in w.pages(t, *TELLS) for a in asks_for(x)]
    if not got and not no: return Out(NOT, "The order doesn't say which services.", [page(x, core(x)) for x in l[:1]], goes="Office", side="partner", missing=["which services"], voices=v())
    settled_ = {d for d, (x, _, at) in no.items() if x.kind != ORDER or at > w.landed}          # "no nursing" on the order the packet came with is half of a mismatch. In what came back it's the answer
    off = [s for s in said if s[2] not in got and s[2] not in settled_]; answer = w.answered("order", t); mine = [page(x, core(x)) for x in l[:1]]
    if answer and off and not (answer.rec.source != "documents" or answer.rec["signed_at"] or answer.f["signed"]) and {s["discipline"] for s in answer.f["services"]} & {s[2] for s in off}: answer = None          # they want it, and nobody has signed for it yet
    if off and not answer:
        ds = list(dict.fromkeys(s[2] for s in off)); d = ds[0]; same = [s for s in off if s[2] == d]; things = both(dict.fromkeys(s[3] for s in same if s[3])); x = same[0][0]; also = both(SERVICE[k] for k in sorted(got)); left = " or ".join(SERVICE[k] for k in ds)
        first = f"The {x.kind.lower()} {f'describes {things}' if things else f'asks for {SERVICE[d]}'}"; rest = [f"{'' if y is x else 'the ' + y.kind.lower() + ' '}asks for {SERVICE[k]}" for k in ds[1:] for y in [next(s[0] for s in off if s[2] == k)]]
        line = " and ".join([first, *rest]) + (f", and the order {'says no' if d in no else 'has no'} {left}." if things or rest or d in no else ", and the order doesn't.") + (f" It asks for {also}{' only' if things or rest else ''}." if also else "")
        return Out(NOT, line, [page(s[0], s[1]) for s in {s[1]: s for s in [*same, *off]}.values()][:3] + mine, goes="Office", side="partner", missing=[SERVICE[k] + " on the order" for k in ds], by=x, item=("order_vs_note", line, True, None),
                   voices=v(x, joined(x, [s[1] for s in off if s[0] is x]), tw=twin(f"{cap(things or SERVICE[d])} usually takes {'a nurse' if d == 'SN' else SERVICE[d]}", "Medicare's kinds of skilled need, in the rule library", t)))
    x = l[0] if l else None; signed = not x or any((y.rec["signed_at"] and y.rec.known("signed_at") <= t if y.rec["signed_at"] else y.f["signed"]) and not y.f["unsigned"] for y in l); empty = next((y for y in l if y.f["unsigned"]), None)
    if not got: return Out(NOT, "The order doesn't say which services.", mine, goes="Office", side="partner", missing=["which services"], voices=v())
    if not signed and empty: return Out(NOT, "The order isn't signed.", [page(empty, empty.f["unsigned"])], goes="Office", side="partner", missing=["a signature on the order"], voices=v())
    how = any(s["often"] for x in w.orders(t) for s in x.f["services"]) or any(o["frequencies"] and o.first_known <= t for o in w.p.all("orders"))
    if l and (loose := left_off(w, t)):
        x, need, _ = loose[0]; line = f"The {x.kind.lower()} describes {NEED[need]}, and the order doesn't say what to do about it."
        return Out(NOT, line + ("" if how else " It doesn't say how often or for how long either."), [page(y, s) for y, _, s in loose[:3]] + mine, goes="Office", side="partner", missing=["what to do about " + NEED[n] for n in dict.fromkeys(n for _, n, _ in loose)] + ([] if how else ["how often and for how long"]), by=x, item=("order_vs_note", line, True, None),
                   voices=v(x, joined(x, [s for y, _, s in loose if y is x]), tw=twin(f"{cap(NEED[need])} takes an order that says what to do and how often", "Medicare Benefit Policy Manual, chapter 7", t)))
    if not signed: return Out(UNSURE, "FAITH can't see a signature on the order. Someone has to look at the page.", mine, goes="Intake", side="partner", missing=["a signature on the order"], voices=v())
    by = answer or next((g[0] for d, g in got.items() if d in {s[2] for s in said} and getattr(g[0], "kind", "") != ORDER), None) or next((o for o in w.p.all("orders") if o["frequencies"] and (at := counts(o)) and at <= t), None) or next((n[0] for n in no.values()), None)
    return Out(MET, f"It's signed and asks for {both(SERVICE[d] for d in sorted(got))}." + ("" if how else " How often and for how long isn't on it, so the plan of care has to say."), mine + ([page(by, core(by))] if hasattr(by, "kind") and by not in l[:1] else []), missing=[] if how else ["how often and for how long"], voices=v(*(said[0][:2] if said else ())), by=by)

def diagnoses(w, t):
    l = [(x, d) for x in w.pages(t, SUMMARY, DOCTOR, OFFICE, PROBLEMS) for d in x.f["diagnoses"]]; goes = dict(goes="Office", side="partner"); answer = w.answered("diagnoses", t)
    rule = twin("The main reason has to be in the practitioner's own record, and specific enough to code", "Medicare Benefit Policy Manual, chapter 7", t); clin = w.clinician(t, lambda s: s if s.startswith("Diagnoses: ") else None)
    v = lambda y=None: w.voices(t, w.says(y[1]["words"], y[0]) if y else None, twin=rule, clin=clin)
    l = l or [(x, dict(words=x.f[k], code=None)) for x in w.pages(t, SUMMARY, DOCTOR, OFFICE) for k in ("reason", "stay") if x.f[k] and packet.conditions(x.f[k])]          # no list, but the note says what the visit was for
    if not l: return Out(NOT, "No page from a practitioner lists a diagnosis.", missing=["a diagnosis in the practitioner's record"], voices=v(), **goes)
    codes = [(x, d) for x in w.pages(t, ORDER) for d in x.f["diagnoses"] if d["code"]]; rest = " ".join(x.text for x in w.pages(t) if x.kind not in (ORDER, COVER))
    odd = [(x, d) for x, d in codes if d["code"] not in rest and not any(alike(d["words"], y[1]["words"]) for y in l)]
    if odd and not answer: x, d = odd[0]; return Out(NOT, f"The order has {d['words']}, and no page from a practitioner says it.", [page(x, d["words"])], missing=["the diagnosis in the practitioner's record"], voices=v(l[0]), **goes)
    left = {n for _, n, _ in left_off(w, t)}; also = next((y for y in l if left & {h["means"] for h in packet.said(y[1]["words"], "covers")} and not alike(y[1]["words"], w.main)), None)
    if also and w.main and not answer: return Out(NOT, f"The order says only {w.main}. The {also[0].kind.lower()} also has {low(also[1]['words'])}.", [page(also[0], also[1]["words"])], missing=["the other diagnosis that needs care"], voices=v(also), **goes)
    hit = next((y for y in l if alike(y[1]["words"], w.main)), None) or next((y for y in l if y[0].f["reason"] and alike(y[0].f["reason"], w.main) or y[0].f["why_home"] and alike(y[0].f["why_home"], w.main)), None)
    if not hit and not answer: return Out(UNSURE, f"Home health is for {w.main or 'a reason nobody wrote'}, and FAITH can't tell which diagnosis on the pages that is.", [page(l[0][0], l[0][1]["words"])], missing=["a diagnosis that goes with the main reason"], voices=v(l[0]), **goes)
    hit = hit or l[0]; what = packet.conditions(hit[1]["words"])
    if what and set(what) <= packet.VAGUE and not answer: return Out(NOT, f"{hit[1]['words']} says what's seen and not what causes it, so it's too general to be the main reason.", [page(hit[0], hit[1]["words"])], missing=["a more specific main diagnosis"], voices=v(hit), **goes)
    return Out(MET, f"{hit[1]['words']} is in the {hit[0].kind.lower()}, and it goes with {w.main}.", [page(hit[0], hit[1]["words"])], voices=v(hit), by=answer or hit[0])

def lists(w, t):
    """The hospital's list and the office's, each the latest one: {medicine: (page, entry)}."""
    out = []
    for kind, or_else in ((HOSPITAL_LIST, SUMMARY), (OFFICE_LIST, OFFICE)):
        l = [x for x in w.pages(t, kind) if x.f["medicines"]] or [x for x in w.pages(t, or_else) if len(x.f["medicines"]) > 1]; last = max(l, key=lambda x: (x.dated or "", x.at), default=None)
        out.append(({m["medicine"]: (x, m) for x in l if x.dated == last.dated for m in x.f["medicines"]}, last))
    return out
def same_dose(a, b):
    """Whether two lists give a medicine the same way. What one of them doesn't say can't be told apart, and the check says that's missing."""
    (x, i), (y, j) = dose(a), dose(b); return (x == y or not x or not y) and (i == j or i is None and not a["often"] or j is None and not b["often"])
def unit_of(m):
    if not (match := re.search(r"[a-z]+|%", m["dose"], re.I)): return ""
    unit = match[0].lower().rstrip("s")
    if unit in ("mg", "mcg", "g", "gm", "gram"): return "mass"
    return {"tab": "tablet", "cap": "capsule", "iu": "unit", "patche": "patch"}.get(unit, unit)
def dose(m):
    unit = re.search(r"mcg|mg|g(?:m|rams?)?(?![a-z])", m["dose"], re.I); by = {"mcg": .001, "mg": 1}.get(unit[0].lower(), 1000) if unit else 1          # 0.125 mg and 125 mcg are one dose
    amounts = tuple(round(float(n.rstrip(".")) * by, 9) for n in re.findall(r"\d[\d.]*", m["dose"].replace(",", "")) if n.count(".") < 2)
    return (unit_of(m), amounts) if amounts else None, m["a_day"]
def called(m): return low(m["name"]) if m["group"] and m["name"].lower() == m["medicine"] else m["name"]          # a brand keeps its capital
def named(m): return " ".join(x for x in (called(m), m["dose"], low(m["often"])) if x)
def reported(w, t, hospital, office):
    """A supply problem, a different dose or a dispensing conflict requires a nurse.
    A fill alone never establishes possession, use or which list is right."""
    reports = {}
    # A page can be a partial update. Neither omission nor "unknown" settles a prior report.
    for doc in sorted(w.pages(t, *REPORTS), key=lambda x: (x.dated or "", x.at)):
        for m in doc.f["medicines"]:
            known = reports.setdefault(m["medicine"], {})
            if doc.kind in known and (m.get("reported") == "unknown" or not (m["dose"] or m["mark"] or m.get("reported") == "unavailable")): continue
            known[doc.kind] = doc, m
    for k, known in reports.items():
        prescribed = [l[k] for l in (hospital, office) if k in l]
        if not prescribed and not (hospital or office): continue
        active = [m for d, m in prescribed if m["mark"] != "STOP"]
        last = max((d.dated or "" for d, m in prescribed), default="")
        rows = [(d, m) for d, m in known.values() if not d.dated or d.dated >= last]
        changes, changed = [], []
        for d, m in rows:
            patient = d.kind == packet.PATIENT_LIST
            status = m.get("reported")
            if status == "unknown": continue
            if not prescribed:
                if not m["high_risk"] or m["mark"] == "STOP" or status == "unavailable" or k == m["group"] or not m["dose"]: continue
                changes.append(f"the {d.kind.lower()} lists {named(m)} and no prescriber list here does")
            elif active and patient and status == "unavailable":
                changes.append(f"the patient reports no supply of {called(m)} on the active list")
            elif not active and not patient and status == "dispensed":
                changes.append(f"the pharmacy reports dispensing {called(m)} but the prescriber lists it as stopped")
            elif not active and patient and status == "active":
                changes.append(f"the patient lists {called(m)} as active but the prescriber lists it as stopped")
            elif active and patient and m["mark"] == "STOP":
                changes.append(f"the patient lists {called(m)} as stopped but it is still on the active list")
            elif active and m["dose"] and m["mark"] != "STOP" and all(a["dose"] and (unit_of(a) != unit_of(m) or not same_dose(a, m) and not doses.same(named(a), named(m))) for a in active):
                source = "patient" if patient else "pharmacy"
                changes.append(f"the {source} reports {named(m)} and the prescriber lists {named(active[0])}")
            else: continue
            changed.append((d, m))
        if not changes: continue
        since = max(d.at for d, m in prescribed + changed)
        drug = (prescribed or changed)[0][1]
        if settled(w, t, drug, since, strict=True): continue
        if any(r["name"] == k and r["settled"] and since <= r.known("settled") <= t for r in w.p.all("medicines")): continue
        evidence = [page(d, m["words"]) for d, m in changed + [r for r in rows if r not in changed] + prescribed]
        line = "; ".join(changes)
        report = dict(words=cap(line) + ".", at=text(since), pages=evidence[:len(rows)])
        yield dict(drug, report=report), drug["high_risk"], line, evidence

def differ(w, t, include_reports=True):
    """What one list has and the other doesn't, and nobody has settled: [(medicine, high risk, words, pages)]."""
    (hospital, h), (office, o) = lists(w, t); out = []
    for k in (dict.fromkeys([*hospital, *office]) if h and o else ()):
        a, b = hospital.get(k), office.get(k); stop = a and a[1]["mark"] == "STOP"; off = b and b[1]["mark"] == "STOP"
        if a and b and (stop == off and (stop or same_dose(a[1], b[1]))) or stop and not b or off and not a: continue
        x, m = a or b; line = f"the hospital stopped {called(m)} and the office's list still has it" if stop else f"the office stopped {called(m)} and the hospital's list has it" if off else f"the hospital's list has {named(a[1])} and the office's has {named(b[1])}" if a and b else f"the {'hospital' if a else 'office'}'s list has {named(m)} and the {'office' if a else 'hospital'}'s doesn't"
        if not settled(w, t, m, x.at): out.append((m, m["high_risk"], line, [page(y[0], y[1]["words"]) for y in (a, b) if y]))
    last = max((x.dated or "" for x in (h, o) if x), default=""); seen = {k for l in (hospital, office) for k in l}
    for x in w.pages(t):          # a new blood thinner in a note or on the order, and on no list. When the hospital's list is here, that list speaks for the stay
        if x in (h, o) or not (h or o) or x.kind in (HOSPITAL_LIST, OFFICE_LIST, *REPORTS) or h and x.kind in TELLS or (x.dated or last) < last: continue
        for m in x.f["medicines"]:
            if m["high_risk"] and m["mark"] != "STOP" and m["medicine"] not in seen and m["medicine"] != m["group"] and (m["dose"] or m["mark"]) and not settled(w, t, m, x.at): seen.add(m["medicine"]); out.append((m, True, f"the {x.kind.lower() if x.kind != packet.OTHER else 'page FAITH cannot name'} has {named(m)} and no medicine list here does", [page(x, m["words"])]))
    if include_reports: out.extend(reported(w, t, hospital, office))
    return out
def names_of(m): return [m["name"].lower(), m["medicine"], *(n.strip() for n in packet.MEDICINES.get(m["medicine"], {}).get("other_names", "").split(";") if n.strip())]          # a nurse may write the brand where the list has the other name
def settled(w, t, m, since, strict=False):
    """The page or note where someone settled this medicine with the prescriber's office."""
    names = names_of(m)
    for x in sorted(w.notes(t) + w.pages(t, ANSWER), key=lambda x: x.at):
        if strict and x.at < since: continue
        if x.at.date() < since.date(): continue          # the same day counts, since a nurse can be in the home before the fax is filed
        if "medicines" in x.answers and w.answered("medicines", t): return x, x.text
        for s in x.text.split("\n"):
            if any(n in s.lower() for n in names) and decided(s, names, x.kind == ANSWER): return x, s
THAT = re.compile(r"\b(?:it|this|that|both|them|all|lists?|medicines?|medications?|meds)\b", re.I)
def decided(line, names, theirs):
    """Whether this line of a note says what was decided about one medicine with whoever prescribes it: they were asked, and what they said comes with it or after it. A call nobody answered decides nothing."""
    l = [s for _, s in packet.sentences(line)] if "\n" not in line else []; it = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, names)) + r")(?!\w)", re.I); asked = theirs; near = -9
    if any(packet.yes("no answer", s) for s in l): return False
    for i, s in enumerate(l):
        if it.search(s): near = i
        elif packet.known(s): near = -9          # it moved on to another medicine
        asked = asked or near >= 0 and bool(packet.yes("asked", s)) or bool(packet.yes("asked", s) and i + 1 < len(l) and it.search(l[i + 1]))
        if asked and near >= 0 and (it.search(s) or THAT.search(s)) and packet.yes("settles", s): return True
    return False
def medicines(w, t):
    (hospital, h), (office, o) = lists(w, t); off = differ(w, t); clin = lambda *n: w.clinician(t, lambda s: s if s.startswith("Medicines: ") or any(k in s.lower() for k in n) and n else None)
    rule = lambda s: twin(s, "The two lists, laid side by side", t); v = lambda says, *l: w.voices(t, dict(says=" ".join(dict.fromkeys(f"{p['kind']}: {p['words']}".rstrip(". ") + "." for p in l)), **{"from": both(dict.fromkeys(p["kind"] for p in l))}, at=l[0]["dated"], doc_id=l[0]["doc_id"]) if l else None, twin=rule(says), clin=clin(*(d[0]["name"].lower() for d in off)))
    if off:
        off.sort(key=lambda d: not d[1]); risky = off[0][1]; line = cap("; ".join(d[2] for d in off[:5])) + (f"; and {len(off) - 5} more" if len(off) > 5 else "") + ". Nobody has settled it."; pages = [p for d in off for p in d[3]]
        there = next((x for x in (o, h) if x and x.key != pages[0]["doc_id"]), None); quote = core(there) if there else ""
        pages += [page(there, quote)] if there and all(p["doc_id"] != there.key for p in pages) else []
        bad = next((x for x in w.pages(t) if x.f["allergies"] and not re.match(r"no\b|none|nkda", x.f["allergies"], re.I)), None); pages = pages[:7] + ([page(bad, bad.f["words"]["allergies"])] if bad else [])          # allergies sit beside the medicines, and the nurse judges
        reports = {m["medicine"]: m["report"] for m, *_ in off if "report" in m}
        quotes = pages if reports else [page(x, core(x, 900)) for x in (h, o) if x]
        return Out(NOT, line, pages, goes="Nurse" if risky or reports else "First visit's brief", side="agency" if reports else "partner", missing=["one settled list"], urgent=risky, voices=v(f"{many(len(off), 'medicine')} apart: {both(called(d[0]) for d in off)}", *quotes), item=("medicine_lists_disagree", line, risky, None), reports=reports)
    here = [x for x in (h, o) if x]; pages = [page(x, core(x)) for x in here]
    if not here: return Out(NOT, "There's no medicine list in the packet.", goes="Office", side="partner", missing=["a medicine list"], voices=v("There's nothing to compare"))
    stayed = w.pages(t, SUMMARY, DOCTOR, NURSES, "Hospital therapy note", "Operative note"); more = next((x for x in w.pages(t, packet.OTHER) if x.f["medicines"]), None)
    if more and not (h and o): return Out(UNSURE, "There's one list, and there are medicines on a page FAITH can't name. Someone has to look at it.", pages + [page(more, more.f["medicines"][0]["words"])], goes="Intake", side="partner", missing=["which list that page is"], voices=v("One list, and a page nobody has named", *pages))
    if stayed and not h: return Out(NOT, "The patient was in the hospital, and the hospital's medicine list isn't here.", pages, goes="Office", side="partner", missing=["the hospital's medicine list"], voices=v("One list out of two", *pages))
    thin = [m["name"] for l in (hospital, office) for _, m in l.values() if m["mark"] != "STOP" and not (m["dose"] and m["often"])]
    if thin: return Out(UNSURE, f"The list doesn't say how much or how often for {both(dict.fromkeys(thin))}.", pages, goes="First visit's brief", side="partner", missing=["how much and how often for " + both(dict.fromkeys(thin))], voices=v("Every medicine needs a dose and how often", *pages))
    done = next((s for k, (x, m) in {**office, **hospital}.items() if (k not in office or k not in hospital) and h and o and (s := settled(w, t, m, x.at))), None)
    return Out(MET, f"The lists differed, and it was settled {short_day(done[0].dated)}." if done else "The hospital's list and the office's list agree." if h and o else f"There's one list, from {short_day(here[0].dated)}." if here[0].dated else "There's one list.", pages, voices=v("The lists agree" if h and o else "There's only one list", *pages), by=done[0] if done else here[0])

def signs(w, t):
    k = w.r["following_practitioner"]; d = k and w.ag.get("practitioners", k); x = next((x for x in w.pages(t) if x.f["follows"]), None); no = next((x for x in w.pages(t) if x.f["wont_follow"]), None); empty = next((x for x in w.pages(t) if x.f["follows_blank"]), None); r = w.rule("face-to-face", w.got); allowed = (r and r.data.get("who")) or []
    rule = twin("Someone allowed to certify has to follow the patient and sign the plan of care", "The rule library, face-to-face visit", t); quote = [page(x, x.f["words"]["follows"])] if x else []; v = lambda **a: w.voices(t, w.says(x.f["words"]["follows"], x) if x else blank("No page says who will follow the patient"), twin=rule, **a)
    does = packet.title(d["title"]) if d else None
    if d and (not does or does in allowed or does == "someone else") and does != "someone else": return Out(MET, f"{d['name']}, {d['title']}, will follow the patient and sign.", quote, voices=v(order={"says": f"To follow: {d['name']}, {d['title']}", "from": "The referral", "at": text(w.got)}), by=x or w.r)
    if d: return Out(NOT, f"{d['name']} is a {d['title']}, who can't sign the plan of care.", quote, goes="Intake", side="partner", missing=["someone who may sign"], voices=v())
    if no and (not x or no.at > x.at): return Out(NOT, "The page says that office won't follow the patient.", [page(no, no.f["words"]["wont_follow"])], goes="Intake", side="partner", missing=["someone who will follow and sign"], voices=v())
    plan = next((o for o in w.p.all("orders") if o["kind"] == "Plan of care" and o["prescriber"] and (at := counts(o)) and at <= t), None); gave = plan and w.ag.get("practitioners", plan["prescriber"])
    if gave and packet.title(gave["title"]) in allowed: return Out(MET, f"{gave['name']}, {gave['title']}, gave the plan of care on {short_day(plan['taken'])}, and it goes to {gave['name']} to sign.", quote, voices=v(order={"says": f"Plan of care from {gave['name']}, {gave['title']}", "from": "The order on file", "at": plan["taken"]}), by=plan)
    if x or (answer := w.answered("who-signs", t)) and (packet.NAME.search(answer.text) or packet.yes("follows", packet.flat(answer.text))): return Out(MET, "The packet names who will follow the patient.", quote, voices=v(), by=x or answer)
    return Out(UNSURE, "The line for who will follow the patient is blank." if empty else "The packet doesn't say who will follow the patient and sign.", [page(empty, empty.f["words"]["follows_blank"])] if empty else [], goes="Intake", side="partner", missing=["someone who will follow and sign"], voices=v())

def payer(w, t):
    """Yes or no only. The plan's name, its kind and what it pays are left off on purpose, because the accept screen reads this (HH-700)."""
    l = [e for e in w.p.all("eligibility-checks") if e.first_known <= t]; e = l[-1] if l else None; goes = dict(goes="Intake", side="agency")
    try: plan = w.ag.rules.payer(w.p.info["payer_id"], w.got) if w.p.info else None
    except NoRule: plan = None
    v = lambda s=None: w.voices(t, {"says": s, "from": "The coverage check", "at": e["checked_at"]} if s else blank("Coverage hasn't been checked yet"), twin=twin("Active, in network, and approved when the plan wants that first", "The plan's rules, in the rule library", t) if plan else blank("The plan's rules aren't in the library"))
    if not e: return Out(UNSURE, "Coverage hasn't been checked yet.", missing=["a coverage check"], voices=v(), **goes)
    if e["active"] is False: return Out(NOT, "The coverage isn't active.", missing=["active coverage"], voices=v("Not active"), **dict(goes, side="neither"))
    if e["active"] is None: return Out(UNSURE, "The coverage check doesn't say if it's active.", missing=["a coverage check"], voices=v("It doesn't say"), **goes)
    if not plan: return Out(UNSURE, "Coverage is active. FAITH doesn't have this plan's rules, so it can't tell if we're in network.", missing=["the plan's rules"], voices=v("Active"), **goes)
    if plan.data.get("network") not in ("In network", "Any"): return Out(NOT, "Coverage is active, and we're not in this plan's network.", missing=["a plan we're in network with"], voices=v("Active, not in network"), **dict(goes, side="neither"))
    if plan.data.get("approval_when") == "before-first-visit" and not any(a["approved_visits"] and a.known("answered") <= t for a in w.p.all("authorizations") if a["answered"]):
        return Out(NOT, "Coverage is active and in network. The plan has to approve before the first visit, and it hasn't yet.", missing=["the plan's approval"], voices=v("Active and in network. Not approved yet"), **goes)
    return Out(MET, "Coverage is active, in network, and nothing has to be approved first." if plan.data.get("approval_when") != "before-first-visit" else "Coverage is active, in network and approved.", voices=v("Active and in network"), by=e)

def home(w, t):
    """What's known about getting to the patient: {field: (value, where it says so, the words)}."""
    i = w.p.info; got = {}
    for k in ("address", "phone", "helper", "language"):
        x = next((x for x in w.pages(t) if x.f[k]), None)
        if x: got[k] = (x.f[k], x, x.f["words"][k])
        elif i and i[k] and i.known(k) <= t: got[k] = (i[k], None, i[k])
    for k in ("hazards", "equipment"):
        if l := {h["is"]: (x, h) for x in w.pages(t) for h in x.f[k]}: got[k] = (both(l), *next((x, h["words"]) for x, h in l.values()))
    if "hazards" not in got and i and i["home_hazards"] and i.known("home_hazards") <= t: got["hazards"] = (i["home_hazards"], None, i["home_hazards"])
    return got
def getting(w, t):
    got = home(w, t); been = w.notes(t); lack = [n for k, n in (("address", "an address"), ("phone", "a phone number")) if k not in got]; soft = [n for k, n in (("helper", "who helps at home"), ("language", "the language spoken at home"), ("hazards", "hazards at the home")) if k not in got]
    sources = [k for k in ("address", "phone", "helper", "hazards") if k in got and got[k][1]]; pages = list({(p["doc_id"], p["words"]): p for k in sources for p in [page(got[k][1], got[k][2])]}.values())[:3]
    wants = {}; [wants.setdefault(s["is"], (x, s["words"])) for x in w.pages(t, ORDER, *TELLS) for s in x.f["supplies"]]
    have = {s["item"].lower(): s for s in w.p.all("supplies") if s["item"] and s["ordered"] and not s["dropped"] and s.known("ordered") <= t}; from_ = next((x for x in w.pages(t) if x.f["supplier"]), None); bring = {k: next((s for n, s in have.items() if k.rstrip("s") in n), None) or (from_ if k == "oxygen" else None) for k in wants}
    short = {k: v for k, v in wants.items() if not bring[k] and (k == "oxygen" or not been)}; lacks = {} if been else {h["is"]: (x, h["words"]) for x in w.pages(t) for h in x.f["lacks"]}; risks = {} if been else {h["is"]: (x, h["words"]) for x in w.pages(t) for h in x.f["hazards"]}
    clin = {"says": got["hazards"][0], "from": "The first visit", "at": text(w.p.info.known("home_hazards"))} if been and "hazards" in got and got["hazards"][1] is None else w.clinician(t, lambda s: None, "Nothing is charted about getting there")
    v = w.voices(t, w.says(pages[0]["words"], got[sources[0]][1]) if pages else None, twin=twin("An address, a phone, a contact, and what the visit needs in the home", "What intake asks for before the door", t), clin=clin)
    if lack: return Out(NOT, f"The packet doesn't have {both(lack)}.", pages, goes="Intake", side="partner", missing=lack + soft, voices=v)
    if short or lacks or risks:
        line = " ".join([*(f"{cap(k)} is needed, and nothing says who brings it." if k == "oxygen" else f"The wound needs {k}, and none are ordered." for k in short), *([f"Not at the home: {both(lacks)}."] if lacks else []), *([f"Know before you go: {both(risks)}."] if risks else [])])
        return Out(NOT, line, list({(p["doc_id"], p["words"]): p for x, s in [*short.values(), *lacks.values(), *risks.values()] for p in [page(x, s)]}.values()), goes="Intake" if short or lacks else "First visit's brief", side="agency" if short or lacks else "neither", missing=[*("who supplies the oxygen" if k == "oxygen" else k for k in short), *lacks, *soft], voices=v)
    return Out(MET, "There's an address and a phone number" + (f", and someone supplies the {both(wants)}" if wants and all(bring.values()) else "") + ".", pages, missing=soft, voices=v, by=next(filter(None, bring.values()), None) or been and been[0] or got["address"][1] or w.r)

def other(w, t):
    l = [e for e in w.p.all("eligibility-checks") if e.first_known <= t]; e = l[-1] if l else None; found = [(x, c["words"], c["is"]) for x in w.pages(t) for c in x.f["care"] if not c["no"]] + [(x, h["words"], h["means"]) for x in w.notes(t) for s in x.text.split("\n") if "agency" in s or "ospice" in s for h in packet.said(s, "care") if not h["no"]]
    v = w.voices(t, w.says(found[0][1], found[0][0]) if found and found[0][0] in w.papers else {"says": f"Another agency: {'yes' if e['other_agency_open'] else 'no'}. Hospice: {'yes' if e['hospice'] else 'no'}", "from": "The coverage check", "at": e["checked_at"]} if e and None not in (e["other_agency_open"], e["hospice"]) else blank("Nobody has checked yet"), twin=twin("Only one home health agency can have the patient at a time", "Medicare's rules on open care", t), clin=next((w.says(s, x) for x, s, _ in found if x in w.ours), None))
    found = list({(x.key, s): (x, s, k) for x, s, k in found}.values())
    if found or e and (e["other_agency_open"] or e["hospice"]):
        hospice = found[0][2] == "hospice" if found else not e["other_agency_open"]; line = "The patient is with a hospice." if hospice else "The patient is still open with another agency."
        return Out(NOT, line, [page(x, s) for x, s, _ in found[:2]], goes="Intake", side="neither", missing=["word from the other agency"], voices=v, item=("on_hospice" if hospice else "open_with_another_agency", line, True, None))
    if not e or e["other_agency_open"] is None or e["hospice"] is None: return Out(UNSURE, "Nobody has checked for another agency or a hospice yet.", goes="Intake", side="agency", missing=["a check for other care"], voices=v)
    return Out(MET, "No other agency and no hospice.", voices=v, by=e)

DOES = dict(zip([s for s, _ in CHECKS], (face, skilled, homebound, order, diagnoses, medicines, signs, payer, getting, other)))

# ---- What happened when

def when_for(w, slug):
    """The moments that could change this check, each with what came: {time: [the pages and records]}."""
    out = {}; put = lambda at, x: at and at <= w.now and out.setdefault(at, []).append(x)
    for x in w.papers: put(x.at, x)
    if slug in ("homebound", "other-care"):
        for x in w.ours:
            if any({"out", "not out"} & set(s["says"]) for l in x.text.split("\n") for s in packet.leaving(l)) if slug == "homebound" else re.search("another agency|ospice", x.text): put(x.at, x)
    if slug in ("homebound", "getting-there") and w.ours: put(w.ours[0].at, w.ours[0])
    if slug == "medicines" and (names := {n for t in {w.landed, *(x.at for x in w.papers if w.landed < x.at <= w.now and x.f["medicines"])} for d in differ(w, t) for n in names_of(d[0])}):
        for x in w.ours:
            if any(n in x.text.lower() for n in names): put(x.at, x)
        if w.pages(w.now, *REPORTS):
            for m in w.p.all("medicines"):
                if m["settled"] and m["name"] in names: put(m.known("settled"), m)
    if slug in ("order", "diagnoses", "who-signs"):
        for o in w.p.all("orders"): (o["frequencies"] or slug != "order") and put(counts(o), o)
    if slug == "face-to-face" and w.first: put(w.first.known("status"), w.first)
    if slug == "face-to-face" and w.now > w.landed: put(w.now, None)
    if slug in ("payer", "other-care"):
        for e in w.p.all("eligibility-checks"): put(e.first_known, e)
    if slug == "payer":
        for a in w.p.all("authorizations"): a["answered"] and put(a.known("answered"), a)
    if slug == "getting-there":
        for s in w.p.all("supplies"): s["ordered"] and put(s.known("ordered"), s)
    return dict(sorted(out.items()))

THING = {"orders": "The order on file", "visits": "The first visit", "eligibility-checks": "The coverage check", "authorizations": "The plan's approval", "supplies": "The supplier's order", "outside-request": "The office's answer", "referrals": "The referral"}
def closing(x, at):
    rec = getattr(x, "rec", x); ours = rec.source == "documents" and rec["visit_id"]
    return dict(what=f"{x.kind} from {x.by}" if hasattr(x, "kind") else THING.get(rec.source, rec.source), at=text(at), **({"doc_id": rec.key} if rec.source == "documents" else {"record": [rec.source, rec.key]}))

def life(w, slug):
    """Runs one check when the packet lands and again when anything comes that could change it: the answer now, the answer when it landed, when the gap opened, what closed it, and every item it raised."""
    at = when_for(w, slug); f = DOES[slug]; items = {}; opened = closed = None; landed = o = f(w, w.landed)
    late = [t for t in at if t > w.landed and not (w.over and t >= w.over[0])]
    early = [t for t in at if t < w.landed] if o.item else []          # which page of the packet made it so
    for t in [*early, w.landed, *late]:
        o = landed if t == w.landed else f(w, t); flag = o.item and o.item[0]; came = [x for x in at.get(t, ()) if x]; x = next((x for x in came if o.by and getattr(x, "rec", x) is getattr(o.by, "rec", o.by)), came[0] if came else None)          # of several that came together, the one the answer rests on
        if t >= w.landed: opened, closed = (opened or t, None) if o.result != MET else (opened, closed or (opened and x and closing(x, t)))
        for k, i in items.items():
            if i["closed_at"] is None and k != flag: i.update(closed_at=t, closed_by=closing(x or o.by, t) if x or o.by else None)
        if flag:
            if flag not in items or items[flag]["closed_at"]: items[flag] = dict(opened_at=t, closed_at=None, closed_by=None)
            items[flag]["out"] = o
    items = {k: i for k, i in items.items() if not i["closed_at"] or i["closed_at"] > w.landed}          # the rest of the packet settled it before anyone could look
    if w.over and w.over[0] <= w.now:
        for i in items.values():
            if i["closed_at"] is None: i.update(closed_at=w.over[0], closed_by=dict(what=w.over[1], record=["referrals", w.id], at=text(w.over[0])))
    return o, None if w.arriving else landed, opened, closed, items

def story(p, ag):
    """Everything about this referral, worked out once and shared by the four kinds of row."""
    if hasattr(p, "referral_story"): return p.referral_story
    r = p.one("referrals"); p.referral_story = None
    if not r or not r["received_at"]: return None
    w = Case(p, ag, r); w.life = {s: life(w, s) for s, _ in CHECKS}; w.items = []
    due = w.clock and w.clock["due"]; before = moment(due) if due else None
    def sent(slug):
        q = next((q for q in reversed(w.asked) if slug in q["checks"] and q["sent_at"]), None); return q and dict(words=q["words"], at=q["sent_at"], answered_at=q["answered_at"])
    def by_when(slug, goes, start, item_due=None):
        """At once for a nurse, the same day for a question to an office, and before the door for the rest. After a question goes out, the date the rule sets."""
        if goes == "Nurse": return text(start)
        if goes == "Office" and not sent(slug): return text(day_end(start))
        return text(item_due or before) if item_due or before else None
    w.sent, w.by_when = sent, by_when
    for slug, _ in CHECKS:
        for flag, i in w.life[slug][4].items():
            o = i["out"]; _, line, interrupts, item_due = o.item; law = flag.startswith("visit_note")
            w.items.append((flag, dict(flag=flag, stage="referral", sentence=line, four_voices=o.voices, family=o.family, who=WHO[flag], also=["Nurse"] if o.urgent else [], interrupts=interrupts, opened_at=text(i["opened_at"]), due=by_when(slug, "Nurse" if o.urgent else o.goes, i["opened_at"], item_due) if flag != "visit_note_missing" else text(item_due), closes_with=CLOSES.get(flag) or f"A visit note about {w.main or 'the reason for home health'}" + (f", dated by {short_day(item_due.date())}" if item_due else ""),
                state="closed" if i["closed_at"] else "open", closed_at=text(i["closed_at"]), closed_by=i["closed_by"], check=slug, pages=o.pages, **({"reports": o.reports} if o.reports else {}))))
    late = first_late(w)
    if late: w.items.append(late)
    p.referral_story = w; return w

def first_late(w):
    """The first visit missed its applicable deadline. A note that says why settles it."""
    c = w.clock
    if not c or c["state"] not in ("overdue", "done late"): return None
    due = moment(c["due"]); why = next(((x, h["words"]) for x in [*w.ours, *w.papers, *(Box(key=d.key, at=d.first_known, kind=d["kind"], text=d["text"] or "", dated=d["dated"], by=d["author"], rec=d) for d in w.p.all("documents") if d["kind"] == "Missed visit note")] if x.at >= w.got for h in packet.said(x.text, "late") if not h["no"] and (h["means"] == "first" or not c["done_at"] or x.at.date() <= day(c["done_at"]))), None)
    deadline = f"The order named {short_day(due)} for the first visit" if w.r["ordered_start"] else f"The first visit was due by {short_day(due)} at {clock_time(due)}"
    line = deadline + (f", and it was {c['late_by']} late." if c["done_at"] else ", and it hasn't been made.")
    if not w.r["ordered_start"]: line += " No order names a later day."
    order = w.order_voice(w.now); shut = max(due, why[0].at) if why else None; over = w.over and w.over[0] <= w.now and w.over
    if over and not shut: shut = max(due, over[0])
    return "first_visit_late", dict(flag="first_visit_late", stage="referral", sentence=line, family=None, who=WHO["first_visit_late"], also=[], interrupts=not c["done_at"] or day(c["done_at"]) > due.date(), opened_at=text(due), due=text(due), closes_with=CLOSES["first_visit_late"], state="closed" if shut else "open", closed_at=text(shut), closed_by=why and closing(why[0], shut) or over and dict(what=over[1], record=["referrals", w.id], at=text(shut)) or None, check=None, pages=[page(why[0], why[1])] if why else [],
        four_voices=dict(documentation=blank("No page gives a reason for the wait"), order=order, clinician={"says": f"First visit {short_day(c['done_at'])}", "from": "The visit record", "at": c["done_at"]} if c["done_at"] else blank("Nobody from the agency has seen the patient yet"), twins={"says": c["why"], "from": "The rule library, first visit", "at": text(due)}))

@works("referral-check")
def checks(p, ag):
    w = story(p, ag)
    if not w: return
    for slug, name in CHECKS:
        o, first, opened, closed, _ = w.life[slug]; waiting = w.arriving and o.result != MET
        yield f"{w.id}-{slug}", dict(check_id=f"{w.id}-{slug}", referral=w.id, question=name, result=UNSURE if waiting else o.result, page=list(o.pages), four_voices=o.voices, goes_to=None if o.result == MET else o.goes, question_sent=w.sent(slug), closed_by=closed if o.result == MET else None, why="The packet is still coming in." if waiting else o.why,
            at_arrival=first and first.result, opened_at=text(opened), urgent=bool(o.urgent and o.result != MET), missing=list(o.missing))

@works("mismatch-referral")
def mismatches(p, ag):
    w = story(p, ag)
    for flag, b in w.items if w else (): yield f"{w.id}-{flag}", b

@works("referral")
def referral(p, ag):
    w = story(p, ag)
    if not w: return
    r, c = w.r, w.clock; office = ag.get("referral-offices", r["office_id"]); d = lambda k: (x := r[k] and ag.get("practitioners", r[k])) and dict(id=x.key, name=x["name"], title=x["title"]) or None; over = w.over and w.over[0] <= w.now
    fax = next(iter(p.all("faxes")), None); promise = p.one("promises"); letter = next((x for x in p.all("documents") if x["kind"] == "Decline letter to the office"), None); done = c and c["done_at"]; hour = lambda d: round(d / timedelta(hours=1), 1)
    gaps = [dict(check=slug, side=o.side, words=o.why, who=o.goes, due=w.by_when(slug, o.goes, op or w.landed, o.item and o.item[3]), urgent=o.urgent, missing=list(o.missing)) for slug, _ in CHECKS for o, _, op, _, _ in [w.life[slug]] if o.result != MET] if not over and not w.arriving else []
    gaps += [dict(check=None, side="agency", words=b["sentence"], who="Intake", due=b["due"], urgent=False, missing=["why it was late"]) for f, b in w.items if f == "first_visit_late" and b["state"] == "open"]
    gaps += [dict(check=None, side="partner", words=f"{x.kind}. Someone has to look at it" + (f", page {x.rec['page_from']}" if x.rec["page_from"] else "") + ".", who="Intake", due=text(day_end(x.at)), urgent=False, missing=["a page FAITH can read"]) for x in w.papers if x.kind in (packet.BLANK, packet.OTHER) and not over]
    try: rule = ag.rules.limit("first-visit", w.got)
    except NoRule: rule = None
    yield w.id, dict(referral_id=w.id, patient=p.id, came_from=dict(office=office and dict(id=office.key, name=office["name"], kind=office["kind"]), referring=d("ordering_practitioner"), will_sign=d("following_practitioner")), arrived=dict(at=text(w.got), route=(fax and fax["route"]) or r["via"], landed=None if w.arriving else text(w.landed)),
        pages=[dict(doc_id=x.key, kind=x.kind, dated=x.dated, at=text(x.at)) for x in w.papers if x.rec.source == "documents"], promised=promise and dict(start=promise["promised_start"], disciplines=promise["disciplines"], openings=promise["openings_that_week"], by=promise["rep"]), decision=dict(state=w.decided or "Waiting", who=r["decided_by"], at=r["decided_at"]), reason=r["decline_reason"] or r["waiting_reason"] or None,
        office_told=dict(at=r["office_told_at"], how=r["office_told_how"]) if r["office_told_at"] else dict(at=text(letter.first_known), how="Called, and a letter", doc_id=letter.key) if letter else None, status={"": "waiting"}.get(w.decided, "declined" if w.decided.startswith("Declined") else w.decided.lower()), why_home=w.main,
        first_visit_due=dict(at=c["due"], rule="first-visit", version=rule and rule.version, counted_from=r["ordered_start"] and "the ordered start date" or ("the return home" if r["home_on"] and moment(r["home_on"]) > w.got else "the referral"), words=c["why"], state=c["state"], done_at=done, late_by=c["late_by"], time_conflict=c.get("time_conflict", False)) if c else None,
        gaps=gaps, ours_or_theirs={g["check"] or "first-visit": g["side"] for g in gaps}, elapsed_hours=None if done or over else hour(w.now - w.got), hours_left=None if done or over or not c or not c["due"] else hour(moment(c["due"]) - w.now))

UNKNOWN = "not in the packet"
@works("first-brief")
def brief(p, ag):
    w = story(p, ag)
    if not w or w.over and w.over[0] <= w.now: return
    t = w.now; got = home(w, t); (hospital, h), (office, o) = lists(w, t); facts = []
    def fact(name, value, x, words): value and facts.append(dict(fact=name, value=value, doc_id=x.key if x else None, words=words, **{"from": x.kind if x else "Registration"}))
    for x in w.pages(t, COVER, SUMMARY, ORDER, DOCTOR, OFFICE):
        for k, n in (("born", "Birth date"), ("stay", "Why the hospital"), ("home_on", "Came home"), ("allergies", "Allergies"), ("start_date", "Start asked for"), ("supplier", "Supplier"), ("follows", "Who will follow")):
            if x.f[k] and not any(f["fact"] == n for f in facts): fact(n, x.f[k], x, x.f["words"][k])
        for s in x.f["leaving"]: fact("Leaving home", s["words"], x, s["words"])
        for s in x.f["told"]: fact(f"What the {s['by']} said", s["words"], x, s["words"])
    for k in ("address", "phone", "helper", "language", "hazards", "equipment"):
        if k in got: fact(k.capitalize(), got[k][0], got[k][1], got[k][2])
    if p.info and p.info["allergies"] and not any(f["fact"] == "Allergies" for f in facts): fact("Allergies", p.info["allergies"], None, p.info["allergies"])
    seen = {}; [seen.setdefault(d["words"], x) for x in w.pages(t, SUMMARY, DOCTOR, OFFICE, PROBLEMS) for d in x.f["diagnoses"]]; [fact("Diagnosis", k, x, k) for k, x in seen.items()]
    look = list(dict.fromkeys(n["words"] for x in w.pages(t, *TELLS) for n in x.f["nurse"])); sheet = w.orders(t); asks = []
    for slug, name in CHECKS:
        out = w.life[slug][0]
        if out.goes in ("First visit's brief", "Nurse") and out.result != MET: asks.append(dict(words=f"{name}: {out.why}", **{"from": out.pages[0]["kind"] if out.pages else "Intake"}, at=out.pages[0]["dated"] if out.pages else text(w.landed), check=slug))
        elif slug == "getting-there": asks += [dict(words=f"The packet doesn't say {m}.", **{"from": "Intake"}, at=text(w.landed), check=slug) for m in out.missing if m in ("who helps at home", "the language spoken at home", "hazards at the home")]
    yield w.id, dict(referral=w.id, patient=p.id, why_home=w.main, order=[dict(words=core(x, 400), doc_id=x.key, at=x.dated, **{"from": x.by}) for x in sheet if x.f["services"] or x.kind == ORDER], services=[dict(discipline=d, often=[f["words"] for s in g[0].f["services"] if s["discipline"] == d for f in s["often"]] if hasattr(g[0], "f") else []) for d, g in sorted(w.ordered(t)[0].items())],
        look_at=look + list(dict.fromkeys(s["words"] for x in sheet for s in x.f["treatments"])), open_questions=asks, home={k: got[k][0] if k in got else UNKNOWN for k in ("address", "phone", "helper", "hazards", "equipment", "language")},
        medicines=dict(hospital=[named(m) + (f" ({m['mark'].lower()})" if m["mark"] else "") for _, m in hospital.values()], office=[named(m) + (f" ({m['mark'].lower()})" if m["mark"] else "") for _, m in office.values()], differ=[cap(d[2]) + "." for d in differ(w, t)], allergies=next((f["value"] for f in facts if f["fact"] == "Allergies"), UNKNOWN)), facts_known=facts)
