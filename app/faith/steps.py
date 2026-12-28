"""Workflows, and the agency's own steps in intake, in plain code (WF01 to WF04, HH-728).

flows.csv holds the workflows FAITH really runs, one line for each step, with the rule each step comes from. Nobody changes those here: a rule changes in the rule library.
An agency adds steps of its own to intake. This file checks one, reads a policy or a process map for them, says what stops a draft, and runs the draft against made-up cases that never change."""
import csv, functools, hashlib, json, os, re
from datetime import date, datetime, timedelta
from types import SimpleNamespace as Box
from . import access, intake, words
from .adding import Bad
from .engine import lines, own
from .engine import version as engine_version
from .reading import pdf
from .rules.dates import day, moment
from .rules.library import NoRule
from .schema import ROOT

HERE = os.path.dirname(os.path.abspath(__file__))
FLOWS = {"referral-intake": ("Referral intake", "From the packet to the first visit", "Medicare and Cody's decisions", "OP02"), "patient-dates": ("A patient's dates", "What comes due, and when", "Medicare's conditions", "CN01"),
         "claim": ("From visits to a claim", "What it has to have before it goes", "Medicare's payment rules", "CLM"), "denials": ("Denials and record requests", "When a payer says no", "Medicare's payment rules", "DNL"),
         "messages": ("Messages with patients", "Until it's answered and it held", "Cody's decisions", "CM01"), "visit-follow-up": ("Visit follow-up", "Until what changed is over", "Cody's decisions", "WF05")}
OPEN_TO = "referral-intake"          # the one workflow that takes steps of the agency's own
DOES = [r for r, d in access.WRITES.items() if "step-work" in d and r != "Founder"]          # the jobs that work the referral desk, and so the ones a step can go to
HOLDS = [("nothing", "Nothing"), ("registration", "The end of registration"), ("claim", "The claim")]
STARTS = [("referral", "It comes in"), ("yes", "It gets a yes")]
AGAIN = [("yes", "It opens again"), ("no", "Once is enough")]
FIELDS = ("name", "asks", "closes", "owner", "backup", "amount", "unit", "start", "holds", "again", "branch", "source", "words", "piece", "order", "out")
LOOK = {"name": "What it's called", "asks": "What to do", "closes": "What closes it", "owner": "Who has it", "backup": "Who's behind them", "due": "How long there is", "holds": "What it holds", "again": "When new pages come in", "branch": "Which branch", "source": "Where it comes from", "out": "In or out"}
SHORT = re.compile(r"\b(?:skip\w*|bypass\w*|work ?around|short ?cut|back-?dat\w*|pre-?sign\w*|sign (?:it )?(?:for|on behalf of) (?:the |a )?(?:nurse|doctor|patient|therapist|clinician)|copy (?:it |the note )?(?:from )?(?:yesterday|last|the last)|don't (?:bother|ask|tell|wait|check)|without (?:asking|checking|telling)|no need to (?:ask|check|tell|wait)|ignore\w*|just click)\b", re.I)

@functools.lru_cache
def table():
    with open(os.path.join(HERE, "flows.csv"), encoding="utf-8", newline="") as h: return tuple(csv.DictReader(h))
@functools.lru_cache
def decided():
    with open(os.path.join(ROOT, "registers", "REQUIREMENTS.csv"), encoding="utf-8", newline="") as h: return {r["requirement_id"]: r for r in csv.DictReader(h)}

# ---- The workflows FAITH runs

def how_long(d):
    if d.get("amount") is None or not d.get("unit"): return None
    return "The same day" if d["amount"] == 0 else f"{d['amount']} {d['unit'].removesuffix('s') if d['amount'] == 1 else d['unit']}"
def of_faith(flow, lib, on):
    """FAITH's own steps in one workflow, each with the version of its rule in force that day."""
    out = []
    for r in table():
        if r["flow"] != flow: continue
        x = dict(id=r["step"], stage=r["stage"], name=r["name"], asks=r["asks"], owner=r["owner"], backup=r["backup"], closes=r["closes"] or lines.CLOSES.get(r["rule"], ""), holds=r["holds"], page=r["page"], ours=False, rule=r["rule"], version=None, starts=None, due=None, says=None, source=None, limit=not r["rule"].startswith("HH-"))
        if x["limit"]:
            try: v = lib.limit(r["rule"], on); x.update(version=v.version, starts=v.starts_on, due=how_long(v.data), says=v.says, source=v.source, where=v.where_in_source, called=v.name)
            except NoRule: x["missing"] = True
        else: q = decided().get(r["rule"]); x.update(says=q and q["requirement"], source="", called="A decision by Cody Burgamy" if q and "ounder" in q["basis"] else q and q["basis"])
        out.append(x)
    return out
def limits(flow): return [r["rule"] for r in table() if r["flow"] == flow and not r["rule"].startswith("HH-")]
def latest(lib):
    """The last version of each step of ours in the library, whether its day has come or not."""
    out = {}
    for r in sorted(own.ours(lib), key=lambda r: (own.began(r), r.version)): out[r.item_id] = r
    return out
def in_force(lib, now, branch=None):
    """Our steps a referral coming in right now would get."""
    last = {}
    for r in sorted(own.ours(lib), key=lambda r: (own.began(r), r.version)):
        if own.began(r) <= now: last[r.item_id] = r
    return [r for r in last.values() if not r.data.get("out") and (branch is None or r.data.get("branch") in (None, "", branch))]
def body(r):
    """A version from the library, the way a draft holds it."""
    return dict({k: v for k, v in r.data.items() if k not in ("since", "already", "why")}, step=r.item_id, name=r.name, asks=r.says, source=r.source, **({"words": r.exact_words} if r.exact_words else {}))
def as_row(s, starts, since=None, version=1):
    """A step in a draft as the library would hold it, so the same code reads both."""
    return Box(kind=own.KIND, item_id=s["step"], version=version, name=s.get("name") or "No name yet", says=s.get("asks") or "", source=s.get("source") or "", exact_words=s.get("words"), starts_on=starts, ends_on=None, data={**{k: v for k, v in s.items() if k not in ("step", "name", "asks", "source", "words", "why")}, "since": since or f"{starts}T00:00", "already": []})

# ---- One step of ours

def tidy(v, most=300): return " ".join(str(v or "").split())[:most]
def slug(name): return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40].strip("-")
def clean(f, was=None, taken=(), branches=()):
    """What somebody typed for one step, as a draft holds it. A blank stays blank and stops the draft later. Something that can't be right is Bad now."""
    s = dict(was or {}); get = lambda n: tidy(f.get(n))
    for n in ("name", "asks", "closes", "source"): s[n] = get(n) or None
    if f.get("words") is not None: s["words"] = tidy(f.get("words"), 600) or None
    if not s["name"]: raise Bad("Give it a name")
    if len(s["name"]) > 80: raise Bad("That name is too long. Keep it to 80 letters")
    if s["name"].lower() in {t.lower() for t in taken}: raise Bad(f"There's already a step called {s['name']}")
    if m := SHORT.search(" ".join(s[n] or "" for n in ("name", "asks", "closes"))): raise Bad(f"“{m[0]}” reads like a way around a step. FAITH can't make one of those")
    if PERSON.search(" ".join(s.get(n) or "" for n in ("name", "asks", "closes", "words"))): raise Bad("That reads like it's about one patient. A step is for every referral, so it can't name one")
    for n, l in (("owner", DOES), ("backup", DOES), ("unit", own.UNITS), ("start", dict(STARTS)), ("holds", dict(HOLDS)), ("branch", ("", *branches)), ("again", ("yes", "no"))):
        v = f.get(n, "") or ""
        if v and v not in l: raise Bad(f"Choose one from the list for {LOOK.get(n, 'how long there is').lower()}")
        s[n] = v or None
    s["again"] = {"yes": True, "no": False}.get(s["again"]); a = get("amount")
    if a and not re.fullmatch(r"0|[1-9]\d{0,2}", a) or a == "0" and s["unit"] not in (None, "days"): raise Bad("How long there is has to be a whole number, from 1 to 999. For the same day, use 0 days")
    s["amount"] = int(a) if a else None; s.setdefault("step", slug(s["name"]) or "step"); s["order"] = s.get("order") or 0
    return {k: v for k, v in s.items() if v is not None}
def lacks(s):
    """What one step still needs before it can count."""
    out = [] if s.get("owner") else ["Nobody has it"]
    if not s.get("backup"): out.append("Nobody has it when it's late or nobody can tell")
    if s.get("owner") and s.get("owner") == s.get("backup"): out.append("The same job has it and stands behind it")
    out += [f"It doesn't say {n}" for k, n in (("asks", "what to do"), ("closes", "what closes it"), ("source", "where it comes from")) if not s.get(k)]
    if s.get("amount") is None or not s.get("unit") or not s.get("start"): out.append("It doesn't say how long there is")
    if not s.get("holds"): out.append("It doesn't say what it holds")
    if s.get("again") is None: out.append("It doesn't say what happens when new pages come in")
    return out
def nobody_there(s, staff, branches):
    """Branches where neither job on this step has a person."""
    has = lambda role, b: any(p["role"] == role and p.get("branch") in (b, None, "", "All") for p in staff)
    return [b for b in ([s["branch"]] if s.get("branch") else branches) if s.get("owner") and s.get("backup") and not has(s["owner"], b) and not has(s["backup"], b)]
def differs(a, b):
    """The fields where two versions of a step don't say the same thing."""
    def show(s): return {"due": (how_long(s), s.get("start")), **{k: s.get(k) for k in LOOK if k != "due"}}
    if not a or not b: return list(LOOK)
    x, y = show(a), show(b); return [k for k in LOOK if (x[k] or None) != (y[k] or None)]
def says(s, k):
    """One field of a step, in words."""
    v = s.get(k)
    if k == "due": return "Nobody has said" if s.get("amount") is None or not s.get("unit") or not s.get("start") else f"The same day {own.STARTS[s['start']]}" if s["amount"] == 0 else f"{how_long(s)} from when {own.STARTS[s['start']]}"
    if k == "holds": return own.HOLDS.get(v, "Nobody has said")
    if k == "again": return {True: "It opens again", False: "Once is enough"}.get(v, "Nobody has said")
    if k == "branch": return v or "Every branch"
    if k == "out": return "Taken out" if v else "In"
    return v or "Nobody has said"

# ---- A policy or a process map, read for steps. Plain code finds the lines, and a person says what each one is

BYTES, PAGES, LINES = 5 << 20, 40, 400
WORDS = {w: n for n, w in enumerate("zero one two three four five six seven eight nine ten".split())}
JOB = {"intake nurse": "Intake nurse", "intake coordinator": "Intake coordinator", "coordinator": "Intake coordinator", "care manager": "Patient care manager", "patient care manager": "Patient care manager", "branch manager": "Branch manager", "director of nursing": "Director of nursing", "administrator": "Administrator", "intake": "Intake nurse"}
TIME = re.compile(r"\b(\d{1,3}|" + "|".join(WORDS) + r")\s+(business days?|working days?|calendar days?|days?|hours?)\b", re.I)
SAME = re.compile(r"\b(?:same day|by the end of the day|before the end of the day)\b", re.I)
MUST = re.compile(r"\b(?:must|shall|has to|have to|is required|are required|required to|needs? to|will)\b", re.I)
SOFT = re.compile(r"\b(?:usually|often|sometimes|try to|tries to|normally|most of the time|we just|people)\b", re.I)
DOING = re.compile(r"\b(?:call|calls|check|checks|ask|asks|send|sends|write|writes|confirm|confirms|verif(?:y|ies)|review|reviews|fax|faxes|record|records|tell|tells|enter|enters|file|files|schedule|schedules|sign|signs|note|notes|get|gets|look|looks|match|matches|scan|scans|request|requests|notify|notifies|visit|visits|assign|assigns|log|logs)\b", re.I)
PERSON = re.compile(r"\bMU-\d{4}\b|\b\d{3}-\d{2}-\d{4}\b|\b(?:DOB|D\.O\.B\.?|date of birth|birth ?date|born|medicare (?:number|id|no)|member (?:number|id|no)|medical record (?:number|no)|MRN)\b[^\n]{0,30}\d|\b(?:patient(?:'s)?(?: name)?|re)\s*:\s*[a-z]+,? [a-z]+\s*$|\b(?:aged?\s+\d{2,3}|\d{2,3}[- ]years?[- ]old|\d{2,3}[- ]y/?o)\b(?!\s*(?:\+|-|,?\s*(?:years?\s+)?(?:and|or|to|through)\b))", re.I)
BULLET = re.compile(r"^\s*(?:(\d{1,2}|[a-z])[.)]|[-*•▪o])\s+(?=\S)", re.I); ARROW = re.compile(r"\s*(?:-{1,3}>|=>|→|➔|⇒)\s*")
STOP = set("the a an and or of to in on for with is are be by at it its this that from as within after before when must shall will has have needs need same day days hours hour business working calendar every each any all who what if not no".split())

def opened(data, name=""):
    """The pages of an uploaded file, or Bad in words. A PDF needs words in it. Anything else has to be plain text."""
    if not data: raise Bad("That file is empty")
    if len(data) > BYTES: raise Bad(f"That file is too big. FAITH takes up to {BYTES >> 20} MB")
    if b"%PDF-" in data[:1024]:
        try: got = pdf.pages(data)
        except Exception: raise Bad("FAITH couldn't open that PDF. It may be damaged, or locked with a password") from None
        if len(got) > PAGES: raise Bad(f"That has {len(got)} pages. FAITH takes up to {PAGES}")
        return got
    try: t = data.decode("utf-8-sig")
    except UnicodeDecodeError: raise Bad("FAITH can't read that file. Send a PDF with words in it, or plain text") from None
    if "\x00" in t or re.match(r"\s*(?:<!doctype|<html|<\?xml|\{|\[)", t, re.I): raise Bad("FAITH can't read that file. Send a PDF with words in it, or plain text")
    return t.replace("\r\n", "\n").split("\f")
def about_a_person(pages, c=None):
    """The first line that looks like it's about a patient, as (page, line), or None. A source is a policy and never somebody's chart. c: also look for the name of anybody who's a patient here."""
    lines_ = [(n, i, l) for n, t in enumerate(pages, 1) for i, l in enumerate(t.split("\n"), 1)]
    if hit := next(((n, i) for n, i, l in lines_ if PERSON.search(l)), None): return hit
    for n, i, l in lines_ if c else ():
        if len(l) > 4 and c.execute("select 1 from part where source = 'patients' and length(body->>'last') > 1 and (strpos(lower(%(l)s), lower((body->>'first') || ' ' || (body->>'last'))) > 0 or strpos(lower(%(l)s), lower((body->>'last') || ', ' || (body->>'first'))) > 0) limit 1", dict(l=" ".join(l.split()))).fetchone(): return n, i
def sentences(text):
    """[(line it starts on, whether it was a list or a box, the words)], joined back up where the page wrapped."""
    out, run, at, mark = [], "", 0, False
    def shut():
        nonlocal run
        if run.strip():
            parts = [p for p in re.split(r"(?<=[.;!?])\s+(?=[A-Z0-9])", " ".join(run.split()))]; out.extend((at, mark, p.strip()) for p in parts if p.strip())
        run = ""
    for n, l in enumerate(text.split("\n"), 1):
        if not l.strip(): shut(); mark = False; continue
        if ARROW.search(l): shut(); out.extend((n, "box", b.strip(" []()|")) for b in ARROW.split(BULLET.sub("", l)) if b.strip(" []()|")); continue
        if m := BULLET.match(l): shut(); at, mark, run = n, True, l[m.end():]; continue
        if run and re.search(r"[.;:!?]\s*$", run) and re.match(r"[A-Z0-9]", l): shut(); mark = False          # a new line that starts a new sentence isn't more of the last one
        if not run: at = n
        run += " " + l
    shut(); return out
def number(w): return WORDS[w.lower()] if w.lower() in WORDS else int(w)
def time_in(t):
    m = TIME.search(t)
    if not m and SAME.search(t): return 0, "days"
    if m: u = m[2].lower(); return number(m[1]), "business days" if u.startswith(("business", "working")) else "hours" if u.startswith("hour") else "days"
    return (None, None)
def job_in(t):
    got = sorted(((m.start(), -len(w), JOB[w]) for w in JOB for m in re.finditer(rf"\b{w}\b", t, re.I)), key=lambda x: x[:2]); return got[0][2] if got else None
def pieces(pages, every=False):
    """Every line that reads like a step, with its page, its line and its exact words, and how many lines didn't. every: somebody typed one step to a line, so each line is one. So is each box in a map."""
    out, rest = [], []
    for p, t in enumerate(pages, 1):
        for n, boxed, w in ([(n, "box", b.strip(" []()|.")) for n, l in enumerate(t.split("\n"), 1) for b in ARROW.split(BULLET.sub("", l)) if b.strip(" []()|.")] if every else sentences(t)):
            must, does, clock = bool(MUST.search(w)), bool(DOING.search(w)), time_in(w) != (None, None)
            if boxed != "box" and (len(w) < 8 or not (does and (boxed or must or clock or job_in(w))) and not (must and clock) and not SHORT.search(w)): rest.append((p, n, w)); continue
            a, u = time_in(w); out.append(dict(page=p, line=n, words=w[:600], amount=a, unit=u, job=job_in(w), must=must and not SOFT.search(w), soft=bool(SOFT.search(w)), short=(m := SHORT.search(w)) and m[0]))
    return out[:LINES], rest[:LINES]
def called(w):
    """A short name for a step, out of the words of its line: without who does it, "must", or how long. A person can change it."""
    t = re.sub(rf"^(?:the |an? )?(?:{'|'.join(sorted(JOB, key=len, reverse=True))})\s+", "", w.strip(), flags=re.I); t = re.sub(r"^(?:must|shall|will|has to|have to|needs? to|is required to)\s+", "", t, flags=re.I)
    t = re.sub(rf"[\s,]*(?:\b(?:within|in|by|before|no later than)\b\s+)?(?:the )?(?:{TIME.pattern}|{SAME.pattern}).*$", "", t, flags=re.I).strip(" .;,"); t = t if len(t) > 3 else w.strip(" .;,")
    t = t if len(t) <= 60 else t[:60].rsplit(" ", 1)[0]; return t[:1].upper() + t[1:]
def core(t): return {w[:5] for w in re.findall(r"[a-z]{3,}", TIME.sub(" ", t.lower())) if w not in STOP and w not in WORDS and w not in " ".join(JOB)}
def alike(a, b): x, y = core(a), core(b); return len(x & y) / min(len(x), len(y)) if len(x) > 1 and len(y) > 1 else 0
def hours(a, u): return None if a is None or not u else a if u == "hours" else a * 24
NEVER = re.compile(r"\b(?:never|not|don't|doesn't|no longer|cannot|can't)\b", re.I)
def disagree(a, b):
    """Two lines about the same thing that can't both be followed, and why."""
    if alike(a["words"], b["words"]) < .6: return None
    if a.get("amount") is not None and b.get("amount") is not None and (a["amount"], a["unit"]) != (b["amount"], b["unit"]): return f"One says {how_long(a)} and the other says {how_long(b)}"
    if bool(NEVER.search(a["words"])) != bool(NEVER.search(b["words"])): return "One says to do it and the other says not to"
    if a.get("job") and b.get("job") and a["job"] != b["job"]: return f"One gives it to the {a['job'].lower()} and the other to the {b['job'].lower()}"
def looser(p, faith):
    """The rule this line gives more time than, or None. A line can ask for less time than a rule, and never for more."""
    for s in faith:
        if not s["limit"] or not s.get("due"): continue
        a, u = time_in(s["due"])
        if a is not None and p.get("amount") and core(s["name"]) and core(s["name"]) <= core(p["words"]) and hours(p["amount"], p["unit"]) > hours(a, u): return s

# ---- The cases a draft is run against. They're in a file, they're made up, and they never change without the file's mark changing

CASES = os.path.join(HERE, "replay-cases.json"); HARD = ("twice", "nobody", "late", "changed")
def cases():
    with open(CASES, "rb") as h: raw = h.read()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()[:12]
def inputs(lib, on): return dict(cases=cases()[1], code=hashlib.sha256((engine_version() + open(__file__, encoding="utf-8").read()).encode()).hexdigest()[:12], rules={k: v.version for k in sorted(set(limits(OPEN_TO))) if (v := _limit(lib, k, on))})
def _limit(lib, k, on):
    try: return lib.limit(k, on)
    except NoRule: return None
def counted(start, amount, unit):
    """The last moment on time, worked out a second way, one day at a time, so a wrong count in one place can't hide in the other."""
    t = moment(start)
    if unit == "hours": return t + timedelta(minutes=60 * amount)
    d, left = t.date(), amount
    while left: d += timedelta(1); left -= unit == "days" or d.isoweekday() < 6
    return datetime(d.year, d.month, d.day, 23, 59)

class Trace(list):
    """What a case did, line by line, and whether each part was what it should be. ok None means it can't be told."""
    def look(t, at, step, did, want, ok): t.append(dict(at=str(at)[:16].replace(" ", "T"), step=step, did=did, want=want, ok=ok)); return ok
    @property
    def result(t): return "failed" if any(x["ok"] is False for x in t) else "unclear" if any(x["ok"] is None for x in t) or not t else "passed"

def replay(draft, running, lib, only=None):
    """Runs a draft against the cases with nothing else in the room: no database, no real referral, and the cases' own dates. draft: every step as it would be. running: the versions in place now.
    [(case, result, trace)]. A step whose own answers are missing is unclear, never passed."""
    data, _ = cases(); first = day(data["starts"]); before = data["before"]; out = []
    old = [as_row(body(r), before, version=1) for r in running]; new = [as_row(s, first, version=2) for s in draft]; rows = old + new; live = [s for s in draft if not s.get("out")]
    for c in data["cases"]:
        if only is not None and c["id"] not in only: continue
        t = Trace(); globals()["case_" + c["kind"]](t, c, rows, old, live, lib)
        if not t: t.look(c["came"], None, "No step opened, because this draft has none", "Nothing to look at", True)
        out.append(dict(id=c["id"], name=c["name"], result=t.result, trace=list(t)))
    return out
def ref_(c, **k): return dict(received_at=c["came"], branch=c["branch"], decision=k.get("decision"), decided_at=k.get("decided_at"))
def steps_at(c, rows, now, said=None, pages=(), **k): return {b["step"]: b for _, b in own.for_referral(rows, c["id"], ref_(c, **k), said or {}, pages, moment(now))}
def done_(s, at, answer="done", version=2): return dict(answer=answer, at=at, name="Pat Example", words="Made up", version=version)
def there(s, c): return dict(c, branch=s["branch"]) if s.get("branch") else c          # a step for one branch is run in that branch, so every step meets every case
def whole(t, at, s):
    """A step with a gap in it can't be judged."""
    gaps = lacks(dict(s, again=bool(s.get("again")))); return True if not gaps else t.look(at, s["name"], gaps[0], "Every part of it is filled in", None) or False

def case_ordinary(t, c, rows, old, live, lib):
    """It opens once, it's counted right, it holds what it says and lets go when it's done."""
    yes = dict(decision="Accepted", decided_at=c["yes"])
    for s, c in ((x, there(x, c)) for x in live if whole(t, c["came"], x)):
        b = steps_at(c, rows, c["yes"], **yes).get(s["step"]); start = c["yes"] if s["start"] == "yes" else c["came"]; want = counted(start, s["amount"], s["unit"])
        if not t.look(c["yes"], s["name"], "It opened once" if b else "It never opened", "It opens once", bool(b)): continue
        t.look(b["due"], s["name"], f"Due {words.short_day(b['due'])} at {words.clock_time(moment(b['due']))}", f"{how_long(s)} from {words.short_day(start)}", moment(b["due"]) == want.replace(second=0))
        t.look(c["yes"], s["name"], f"{own.HOLDS[b['holds']]}, and the {b['with_'].lower()} has it", "Its own job has it and it's open", b["state"] == "open" and b["with_"] == s["owner"])
        after = steps_at(c, rows, (want + timedelta(minutes=1)).isoformat(), **yes)[s["step"]]; t.look(want + timedelta(minutes=1), s["name"], f"A minute past due it's {after['state']}", f"Late, and the {s['backup'].lower()} has it too", after["state"] == "late" and s["backup"].lower() in after["why"])
        end = steps_at(c, rows, want.isoformat(), {s["step"]: done_(s, want.isoformat())}, **yes)[s["step"]]; t.look(want, s["name"], "Done on the last minute, and it lets go" if end["state"] == "done" else f"It stayed {end['state']}", "Done, and it holds nothing", end["state"] == "done" and not end["late"])
        if s["holds"] == "registration":
            limit = lib.limit("first-visit", c["came"]); by = moment(c["came"]) + timedelta(hours=limit.data["amount"])
            if s["start"] == "yes": t.look(c["came"], s["name"], "It holds registration, and it has no time on it until somebody says yes", "A step that holds registration has a time from the start", False)
            else: t.look(want, s["name"], f"Registration can wait until {words.short_day(want)} at {words.clock_time(want)}", f"Before the first visit is due, {words.short_day(by)} at {words.clock_time(by)}", want <= by)
def case_twice(t, c, rows, old, live, lib):
    """The packet comes twice, and a new version starts in between. It's still one of each, on the version it started with."""
    one = steps_at(c, rows, c["again"], pages=[c["came"]]); two = own.for_referral(rows, c["id"], ref_(c), {}, [c["came"], c["again"]], moment(c["again"])); keys = [k for k, _ in two]; was = {r.item_id for r in old if not r.data.get("out") and r.data.get("branch") in (None, "", c["branch"])}
    t.look(c["again"], None, f"{len(keys)} opened, and {len(set(keys))} of them are different", "The same packet twice makes one of each", len(keys) == len(set(keys)))
    t.look(c["again"], None, "It kept the version it started with" if {b["step"]: b["version"] for _, b in two} == {k: b["version"] for k, b in one.items()} and all(b["version"] == 1 for b in one.values()) else "It moved to the new version", "A running case keeps its version", all(b["version"] == 1 for _, b in two) and set(one) == {b["step"] for _, b in two} == was)
    for s in live:
        d2 = dict(there(s, c), came=c["after"]); a = own.for_referral(rows, c["id"], ref_(d2), {}, [c["after"]], moment(c["after"])); b = own.for_referral(rows, c["id"], ref_(d2), {}, [c["after"], c["after_again"]], moment(c["after_again"])); n = sum(x["step"] == s["step"] for _, x in b)
        t.look(c["after_again"], s["name"], f"Two of the same packet made {n}", "One, and the same one", n == 1 and [k for k, _ in a] == [k for k, _ in b])
def case_nobody(t, c, rows, old, live, lib):
    """The page has no name and no birth date on it. No step goes on anybody's record until a person says who it is, and somebody who can't tell passes it on."""
    f = intake.who(intake.documents(c["pages"]), dict(office=[], payer=[], doctor=[])); blank = not f["first"] and not f["last"] and not f["birth_date"]
    t.look(c["came"], None, "FAITH read no name and no birth date" if blank else "FAITH put a name on it", "Nobody wrote who it is, so FAITH doesn't guess", blank); t.look(c["came"], None, "No step opened on anybody's record", "It waits for a person", own.for_referral(rows, c["id"], {}, {}, [], moment(c["came"])) == [])
    for s, c in ((x, there(x, c)) for x in live if whole(t, c["came"], x)):
        b = steps_at(c, rows, c["known"]).get(s["step"]); t.look(c["known"], s["name"], "It opened when a person said who it is" if b else "It never opened", "One, counted from when the packet came in", bool(b) and (s["start"] == "yes" or moment(b["due"]) == counted(c["came"], s["amount"], s["unit"]).replace(second=0)))
        u = steps_at(c, rows, c["known"], {s["step"]: done_(s, c["known"], "can't tell")}).get(s["step"]); t.look(c["known"], s["name"], f"Somebody can't tell, so the {(u or {}).get('with_') or 'nobody'} has it" if u else "It's gone", f"The {s['backup'].lower()} gets it, and it still holds what it holds", bool(u) and u["state"] == own.UNSURE and u["with_"] == s["backup"] and u["state"] not in own.SHUT)
def case_late(t, c, rows, old, live, lib):
    """Somebody types it in days after it came. The time still runs from when it came."""
    for s, c in ((x, there(x, c)) for x in live if whole(t, c["came"], x)):
        b = steps_at(c, rows, c["typed"]).get(s["step"])
        if not t.look(c["typed"], s["name"], "It opened" if b else "It never opened", "It opens", bool(b)): continue
        if s["start"] == "yes": t.look(c["typed"], s["name"], "No time on it yet" if not b["due"] else f"Due {b['due']}", "Nobody has said yes, so its time hasn't started", b["due"] is None and b["state"] == "open"); continue
        want = counted(c["came"], s["amount"], s["unit"]); t.look(c["typed"], s["name"], f"Due {words.short_day(b['due'])}, and it's {b['state']}", f"Counted from {words.short_day(c['came'])}, when it came in", moment(b["due"]) == want.replace(second=0) and (b["state"] == "late") == (moment(c["typed"]) > want))
def case_changed(t, c, rows, old, live, lib):
    """It's done, and then a new page comes in that could change it."""
    for s, c in ((x, there(x, c)) for x in live):
        if s.get("again") is None: t.look(c["new"], s["name"], "The step doesn't say if it opens again", "An answer either way", None); continue
        if not whole(t, c["came"], s): continue
        b = steps_at(c, rows, c["new"], {s["step"]: done_(s, c["done"])}, pages=[c["came"], c["new"]], decision="Accepted", decided_at=c["yes"]).get(s["step"]); want = "asked again" if s["again"] else "done"
        t.look(c["new"], s["name"], f"It's {b['state']}" if b else "It never opened", "It opens again and holds what it holds" if s["again"] else "It stays done", bool(b) and b["state"] == want)
def case_before(t, c, rows, old, live, lib):
    """It came in before the draft's first day."""
    b = steps_at(c, rows, c["now"]); was = {r.item_id for r in old if not r.data.get("out") and r.data.get("branch") in (None, "", c["branch"])}
    t.look(c["now"], None, f"It has {len(b)} of our steps, all from before" if set(b) == was else "It picked up the draft", "What was in place when it came in, and nothing newer", set(b) == was and all(x["version"] == 1 for x in b.values()))
def case_declined(t, c, rows, old, live, lib):
    """Somebody said no before our step was done."""
    for s, c in ((x, there(x, c)) for x in live if whole(t, c["came"], x)):
        b = steps_at(c, rows, c["now"], decision="Declined", decided_at=c["no"]).get(s["step"]); t.look(c["now"], s["name"], "Nobody has to do it any more" if b and b["state"] == "not needed" else "It's still open", "It holds nothing once the answer is no", bool(b) and b["state"] == "not needed" and not b["late"])
