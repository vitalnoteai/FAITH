"""How good the paper is, counted the same six ways for referrals, visits and orders, and kept beside how the patient did (HH-711).

The six: whole when it arrived, places where the four voices disagree, days to fix and who was waited on, changed after signing, carried
forward from the last one, and skilled need shown in the clinician's own findings. What can't be read is counted too.

The two halves never meet in one number. A patient lands in one of four groups because good paper with a poor result asks a question about
care, and poor paper with a good result asks one about the record."""
import re
from collections import Counter, defaultdict
from statistics import median
from . import works, works_agency
from .lines import day, text
from .needs import WHO, lines, matches
from .partners import book
from ..rules.dates import moment

KINDS = ("Referrals", "Visits", "Orders")
GROUPS = {(True, True): "Learn from it", (True, False): "Look at the care", (False, True): "Fix the record", (False, False): "Look at both, care first"}
ABOUT = {"mismatch-referral": "Referrals", "mismatch-visit": "Visits", "mismatch-between": "Visits", "mismatch-claim": "Visits"}          # whose paper a finding is about, unless the line below says otherwise
ORDERS = {"order_vs_note", "visits_past_approval", "ordered_visit_not_made"}
MEASURED = re.compile(r"\d[\d.]*\s*(?:feet|ft|cm|mm|%|points?|steps?|stairs?|pounds|lb|mg/dl|degrees|seconds|minutes)\b|\b(?:one|two|three|four|\d+) of (?:two|three|four|five|\d+)\b", re.I)
SAME = 25          # letters. A shorter line than this, like "No new falls.", is the same words because it's the same fact

def wrote(note):
    """The clinician's own lines: what was found, done and told. The template around them, and the diagnoses copied onto every page, are left out."""
    t, _, dx = (note["text"] or "").partition("Diagnoses: "); return [s.strip() for s in lines(t + dx.partition("\n")[2]) if s.strip() and not s.startswith(("Vital signs", "Signature", "Signed"))]
def changed(r, signed):
    """The parts that changed the words after somebody signed, each with the day. The record keeps the old words, so this is counted and never guessed."""
    out, had = [], None
    for at, b in r.parts:
        if "text" in b:
            if had is not None and b["text"] != had and signed and at > moment(signed): out.append(dict(at=text(at), why=b.get("why_changed") or "No reason written"))
            had = b["text"]
    return out

@works("paper-line")
def paper(p, ag):
    """One patient's visit notes and orders, each looked at once."""
    done = sorted((v for v in p.all("visits") if v["status"] == "done"), key=lambda v: (v["date"], v.key)); notes = {d["visit_id"]: d for d in p.all("documents") if (d["kind"] or "").startswith("Visit note") and d["visit_id"]}
    out = dict(patient=p.id, visits=dict(count=len(done), whole=0, late=[], unsigned=[], missing=[], changed=[], carried=0, lines=0, skilled=0, shown=0, measured=0, unread=0), orders=dict(count=0, whole=0, days=[], unsigned=[], changed=[], carried=0, lines=0, shown=0, unread=0)); v_, last = out["visits"], {}
    for v in done:
        n = notes.get(v.key)
        if not n: v_["missing"].append(v.key); continue
        signed = n["signed_at"]
        if not signed: v_["unsigned"].append(v.key)
        else: late = (day(signed) - day(v["date"])).days; v_["whole"] += late <= 1; late > 1 and v_["late"].append(late)
        v_["changed"] += [dict(x, record=n.key) for x in changed(n, signed)]
        if v["discipline"] not in WHO: continue
        mine = wrote(n); v_["skilled"] += 1
        if not mine: v_["unread"] += 1; continue
        long = [s for s in mine if len(s) >= SAME]; v_["lines"] += len(long); v_["carried"] += sum(s in last.get(v["discipline"], ()) for s in long); last[v["discipline"]] = set(long)
        v_["shown"] += any(m[1] in ("shows", "backs up") for s in mine for m in matches("note", v["discipline"], re.sub(r"\d", "0", s.lower()))); v_["measured"] += any(MEASURED.search(s) for s in mine)
    o_ = out["orders"]; before = set()
    for o in sorted(p.all("orders"), key=lambda o: (o["taken"] or "", o.key)):
        o_["count"] += 1; t = o["text"] or ""
        if not t: o_["unread"] += 1; continue
        kind = o["kind"] or ""; says = {"Plan of care": o["frequencies"] and re.search(r"purpose|goal", t, re.I), "Recertification": re.search(r"continue for", t, re.I) and re.search(r"more (?:days|weeks|months)", t, re.I)}
        o_["whole"] += bool(o["prescriber"] and says.get(kind, True))          # a plan says how often and what for, and a recertification says what for and how much longer
        if o["signed"]: o_["days"].append((day(o["signed"]) - day(o["sent"] or o["taken"])).days)
        else: o_["unsigned"].append(o.key)
        o_["changed"] += [dict(x, record=o.key) for x in changed(o, o["signed"])]; mine = {s.strip() for s in lines(t) if len(s.strip()) >= SAME}; o_["lines"] += len(mine); o_["carried"] += len(mine & before); before |= mine
        o_["shown"] += any(m[1] == "shows" for s in lines(t) for m in matches("order", None, re.sub(r"\d", "0", s.lower())))
    yield p.id, out

def went(x, others):
    """Whether one finished episode went as expected or better: no unplanned hospital stay, and a change in function that isn't in the lowest quarter for patients who came for the same reason.
    Medicare's own expected score isn't in this record, so the agency's other patients are the measure. None when the record can't say."""
    if x["bad"]: return False, "Went to the hospital without a plan to, or died"
    if x["change"] is None: return None, "Function wasn't scored at both ends"
    l = sorted(o["change"] for o in others if o["id"] != x["id"] and o["change"] is not None)
    if len(l) < 8: return None, "Too few patients came for the same reason to say what's usual"
    low = l[len(l) // 4]; return x["change"] >= low, f"Function changed by {x['change']:+d}. Three in four patients like this change by {low:+d} or better"

@works_agency("paper-group")
def groups(ag, made):
    """Each finished patient in one of four groups. The record is whole when the packet was whole on arrival, every visit has a signed note and every order is signed."""
    b = book(ag, made); L = {r.patient: r.body for r in made["paper-line"]}; like = defaultdict(list)
    for x in b["ends"].values(): like[x["referral"]["reason"]].append(x)
    for x in b["ends"].values():
        l = L.get(x["patient"])
        if not l: continue
        short = [f"The packet was missing {n}" for n in [f"{len(x['referral']['short'])} thing{'s' * (len(x['referral']['short']) != 1)}"] if x["referral"]["short"]] + [f"{n} visit note{'s' * (n != 1)} not signed or missing" for n in [len(l["visits"]["unsigned"]) + len(l["visits"]["missing"])] if n] + [f"{n} order{'s' * (n != 1)} not signed" for n in [len(l["orders"]["unsigned"])] if n]
        good, why = went(x, like[x["referral"]["reason"]]); yield x["id"], x["patient"], x["referral"]["branch"], dict(patient=x["patient"], ended=x["ended"], record="whole" if not short else "not whole", missing=short, did=None if good is None else "as expected or better" if good else "worse", why=why, group=None if good is None else GROUPS[(not short, good)])

@works_agency("paper")
def paper_counts(ag, made):
    """The six counts for each branch and for the whole agency, one row for referrals, one for visits and one for orders."""
    b = book(ag, made); L = [(r.branch, r.body) for r in made["paper-line"]]; found = defaultdict(Counter)
    for src, kind in ABOUT.items():
        for r in made.get(src, ()): k = "Orders" if r.body["flag"] in ORDERS else kind; [found[(w, k)].update([r.body["flag"]]) for w in (r.branch, "All")]
    mid = lambda l: round(median(l), 1) if l else None
    for w in ("All", *sorted({x for x, _ in L if x})):
        refs = [r for r in b["refs"].values() if w in ("All", r["branch"])]; V = [x["visits"] for br, x in L if w in ("All", br)]; O = [x["orders"] for br, x in L if w in ("All", br)]; add = lambda l, f: sum(x[f] for x in l); many_ = lambda l, f: sum(len(x[f]) for x in l)
        fixed = [(moment(r["checks"][s]["closed_by"]["at"]) - moment(r["at"])).total_seconds() / 86400 for r in refs for s in r["short"] if (r["checks"][s]["closed_by"] or {}).get("at")]; faces = [r for r in refs if "face-to-face" in r["checks"]]
        rows = {"Referrals": dict(count=len(refs), whole=sum(not r["short"] for r in refs), days=mid(fixed), fixed=len(fixed), waiting=sum(1 for r in refs for s in r["short"] if not r["checks"][s]["closed_by"]), waited_on="The office", changed=[], carried=None, shown=dict(count=sum("face-to-face" not in r["short"] for r in faces), of=len(faces), words="The doctor's own note was about the reason for home health"), measured=None, unread=len(refs) - len(faces)),
            "Visits": dict(count=add(V, "count"), whole=add(V, "whole"), days=mid([n for x in V for n in x["late"]]), fixed=many_(V, "late"), waiting=many_(V, "unsigned") + many_(V, "missing"), waited_on="The clinician who made the visit", changed=[y for x in V for y in x["changed"]][:50], carried=dict(count=add(V, "carried"), of=add(V, "lines")), shown=dict(count=add(V, "shown"), of=add(V, "skilled"), words="The note shows a skilled need in what the clinician found or did"), measured=dict(count=add(V, "measured"), of=add(V, "skilled")), unread=add(V, "unread")),
            "Orders": dict(count=add(O, "count"), whole=add(O, "whole"), days=mid([n for x in O for n in x["days"]]), fixed=many_(O, "days"), waiting=many_(O, "unsigned"), waited_on="The doctor", changed=[y for x in O for y in x["changed"]][:50], carried=dict(count=add(O, "carried"), of=add(O, "lines")), shown=dict(count=add(O, "shown"), of=add(O, "count"), words="The order says what the skilled need is"), measured=None, unread=add(O, "unread"))}
        for kind, r in rows.items(): yield f"{w}:{kind}", None, None if w == "All" else w, dict(branch=w, kind=kind, mismatches=dict(found[(w, kind)].most_common()), **r)
