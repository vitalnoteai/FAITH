"""Which kinds of skilled need each patient's record supports, each one tracked by itself (HH-658, HH-659, HH-661).

It reads what a clinician would: the referral, the orders and the visit notes. rules/need-words.csv holds the words it looks for,
so a nurse can read and correct them. A row there has the need, the words, where to look and what the words mean:
    shows      enough to say the need is there
    backs up   supports a need that something else shows
    ends       the need is over
    not        looks like this need and isn't
In the words, a/b is either word, * is any ending, # is any number and ... is up to eight words that don't say no.

Every need carries the passages it came from. When nothing matches, FAITH says so and a named reviewer decides."""
import csv, functools, os, re
from types import SimpleNamespace
from . import works
from ..rules import library
from ..words import VISIT

WHO = {"SN": "Nurse", "PT": "Physical therapist", "OT": "Occupational therapist", "ST": "Speech therapist"}
THERAPY = {"PT": "physical_therapy", "OT": "occupational_therapy", "ST": "speech_therapy"}
ORDER_PAPERS = ("Home health referral order", "Visit note from the ordering office", "Hospital doctor note", "Answer from the office")
CHART_PAPERS = ("Hospital discharge summary", "Office problem list")
ACTIVE, ENDED, QUIET, WAITING, REVIEW, NOBODY = "Active", "Ended", "Not shown lately", "Waiting for the first visit", "Waiting for a reviewer", "Nobody is ordered for it"
OVER = re.compile("Discharged|Died|Declined|Not admitted")
SAYS_NO = re.compile(r"\b(no|not|never|denies|denied|declined|without)\W+(\w+\W+)?$")
LABEL = re.compile("(Assessment|Interventions|Skin|Narrative|Plan of care|Coordination|Orders|Medicines): ")
WHY = ("Purpose:", "Continue for:")

def pattern(words):
    """The words from the list, as something to search with."""
    word = lambda w: "(?:" + "|".join(re.escape(x).replace(r"\*", r"\w*").replace(r"\#", r"\d[\d.,]*") for x in w.split("/")) + ")"
    out = ""
    for w in words.lower().split(): out += r"(?:(?!no\b|not\b|never\b|until\b)[\w.,'/-]+\W+){0,8}?" if w == "..." else word(w) + r"\W+"
    return re.compile(r"(?<!\w)" + out.removesuffix(r"\W+") + r"(?!\w)")

with open(os.path.join(library.HERE, "need-words.csv"), encoding="utf-8", newline="") as h:
    WORDS = [(r["need"], pattern(r["words"]), r["look_in"], r["discipline"].split(), r["means"]) for r in csv.DictReader(h)]
DOES = {}          # which disciplines can meet each need
for need, _, _, who, _ in WORDS: DOES.setdefault(need, who)

@functools.lru_cache(maxsize=100_000)
def matches(look, who, line):
    """What one line says about each need: (need, means, start, end). Numbers in the line are already zeros."""
    found, no = [], set()
    for need, rx, where, ds, means in WORDS:
        if where != look or who and who not in ds or (m := rx.search(line)) is None or SAYS_NO.search(line[:m.start()]): continue
        if means == "not": no.add(need)
        else: found.append((need, means, m.start(), m.end()))
    return [f for f in found if f[0] not in no]

def _lines(text):
    for s in re.split(r"(?<=[.!?;])\s+|\n", text or ""):
        s = s[m.end():] if (m := LABEL.match(s)) else s
        if s.strip() and not s.startswith("Next"): yield s          # what's planned next hasn't been shown yet

@functools.lru_cache(maxsize=512)
def _sentences(text):
    return tuple(_lines(text))

def lines(text):
    # A single visit is read for all ten scores and several other checks.
    # Keep only short passages, and give each reader a fresh iterator.
    return iter(_sentences(text)) if len(text or "") <= 4096 else _lines(text)

def passage(s, a, b):
    """The line itself, or the part around the words when it runs long. Always exactly as it's written."""
    return s if len(s) <= 200 else s[s.rfind(" ", 0, max(a - 60, 1)) + 1:b + 60].rsplit(" ", 1)[0]

def read(p, ag):
    """Everything worth reading about this patient, oldest first: where it is, whose visit, the record, the day, the text, the visit and who wrote it."""
    out = [("order", None, r, r["received_at"], r["reason"], None, None) for r in p.all("referrals")]; noted = set()
    for d in p.all("documents"):
        k = d["kind"] or ""; v = p.get("visits", d["visit_id"])
        if v and k.startswith("Visit note"):
            noted.add(v.key); text, _, dx = (d["text"] or "").partition("Diagnoses: ")
            out.append(("note", v["discipline"], d, v["date"], text + dx.partition("\n")[2], v, ag.name(v["staff_id"])))
        elif k in ORDER_PAPERS or k in CHART_PAPERS: out.append(("order" if k in ORDER_PAPERS else "chart", None, d, d["dated"], d["text"], None, d["author"]))
    for e in p.all("visit-entries"):
        if e["visit_id"] not in noted and (v := p.get("visits", e["visit_id"])):          # charted, and the note isn't in yet
            out.append(("note", v["discipline"], e, v["date"], "\n".join(x["text"] for x in e["entries"] or ()), v, ag.name(v["staff_id"])))
    for o in p.all("orders"):
        by = ag.get("practitioners", o["prescriber"]); by = by and by["name"]
        out += [("order", None, o, o["taken"], o["text"], None, by), ("chart", None, o, o["taken"], "\n".join(x["words"] for x in o["diagnoses"] or ()), None, by)]
    out += [("chart", None, s, s["ordered"], s["item"], None, None) for s in p.all("supplies") if s["ordered"]]
    return sorted((x for x in out if not x[5] or x[5]["status"] == "done" and x[1] in WHO), key=lambda x: (x[3] or "")[:10])

def seen(r, when, words): return dict(source=r.source, key=r.key, date=str(when or "")[:10], words=words)
def spread(l): return l[:1] + l[1:][-1:]          # the first and the latest

@works("skilled-need-on-a-patient")
def needs(p, ag):
    said = {}; why = []; did = []
    for look, who, r, when, text, v, by in read(p, ag):
        for s in lines(text):
            for need, means, a, b in matches(look, who, re.sub(r"\d", "0", s.lower())):
                said.setdefault(need, []).append(SimpleNamespace(look=look, means=means, who=who, visit=v, by=by, f=seen(r, when, passage(s, a, b))))
            if s.startswith(WHY): why.append(seen(r, when, passage(s, 0, 200)))
        if v and "Interventions: " in text: did.append(seen(r, when, next(lines(text[text.index("Interventions: "):]))))
    visits = sorted((v for v in p.all("visits") if v["status"] == "done" and v["visit_type"] != "AIDE_SUP"), key=lambda v: (v["date"], v["synced_at"] or "", v.key))
    latest = {v["discipline"]: v for v in visits}; left = {v["discipline"]: v for v in visits if v["visit_type"] == "DISC_DC"}
    r = p.one("referrals"); asked = {*((r and r["disciplines"]) or ()), *(f["discipline"] for o in p.all("orders") for f in o["frequencies"] or ()), *latest}
    st = (p.info and p.info["status"]) or ""; over = OVER.match(st) and seen(p.info, p.info.known("status"), st)
    shown = lambda need: [x for x in said.get(need, ()) if x.means == "shows"]

    # Therapy is maintenance when the record says why keeping function takes a therapist. Otherwise it's the therapy it looks like
    keep = shown("maintenance_therapy"); team = {x.who for x in keep if x.who}
    if any(x.look == "order" for x in keep): team |= {d for d, n in THERAPY.items() if shown(n) and not any(x.who for x in shown(n))}
    for d in team: said.pop(THERAPY[d], None)

    def line(need, who):
        mine = said[need]; notes = [x for x in mine if x.visit and x.means != "ends"]; last = notes[-1] if notes else None
        ends = [x for x in mine + said.get("any", []) if x.means == "ends" and x.who in who and (not last or x.f["date"] >= last.f["date"])]
        gone = [seen(left[d], left[d]["date"], VISIT["DISC_DC"]) for d in who] if all(d in left and left[d] is latest[d] for d in who) else []
        stop = [x.f for x in ends[:1]] or gone[-1:] or ([over] if over else [])
        state = ENDED if stop else NOBODY if asked and not asked & set(who) else WAITING if not any(d in latest for d in who) else ACTIVE if any(last and last.visit is latest.get(d) for d in who) else QUIET
        by = ends[0] if ends else last or mine[-1]
        found = spread([x.f for x in mine if x.look == "order"]) + spread([x.f for x in notes]) + spread([x.f for x in mine if x.look == "chart"]) + stop
        return found, state, last and last.visit.key, dict(person=by.by, date=by.f["date"])

    def row(need, who, found, state, last, by):
        k = f"{p.id}-{need}"
        try: stops = ag.rules.need(need, p.today).data["stops"]
        except library.NoRule: stops = "FAITH can't tell. The rule library has nothing in force for this need today"
        return k, dict(need_id=k, patient=p.id, kind=need, discipline=" and ".join(WHO[d] for d in who).capitalize(), state=state, findings=found, last_shown=last, ends_when=stops, decided_by=by)

    kinds = [n for n in said if n != "any" and shown(n) and (n != "maintenance_therapy" or team)]
    for n in kinds:
        who = [d for d in WHO if d in team] if n == "maintenance_therapy" else DOES[n]
        yield row(n, who, *line(n, who))
    if not kinds and not keep and why:          # Medicare publishes no closed list, so this isn't the same as not covered. A named reviewer decides
        yield row("fits_nothing", ["SN"] if "SN" in latest or not latest else [d for d in WHO if d in latest], spread(why) + spread(did), REVIEW, visits[-1].key if visits else None, None)
