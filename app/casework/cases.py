"""Reads the outside exam's cases, and turns each one into a chart FAITH can work (HH-714).

The writers aren't on the project and aren't programmers, so a case is one row of a spreadsheet and the records are typed as plain lines,
each with its date. exam/README.md is what a writer reads. Nothing here guesses: a line that can't be read stops the case and says why,
and heard() says back how every line was taken, so a line that was read wrong can be seen before the exam runs.

A case comes in two halves. The questions are what FAITH sees. The answers are what the writer says is wrong, and nothing in this file or in FAITH opens them."""
import contextlib, csv, io, os, re
from datetime import date, datetime, timedelta
from faith import loader, timing, words as W
from faith.reading import packet
from . import sources, wording as say
from .wording import DAY, ISO, MON, WEEKDAY, PAYER, Words, Wrong, a_day, days_in, iso, nice, q, rx, short, spread, tidy, who_pays, years

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); AGENCY = os.path.join(ROOT, "data", "made-up-agency")
ASKED = ["case_id", "written_by_license", "patient_story", "records", "as_of", "visit_type_or_stage"]
ANSWERED = ["is_something_wrong", "what_is_wrong", "who_can_settle_it", "what_closes_it", "would_missing_it_be_unsafe"]
COLUMNS = ASKED + ANSWERED          # the same columns as data/made-up-agency/exam/case-form.csv, and a test holds them to it
LICENSES = ["RN", "PT", "OT", "ST", "Coder", "Biller"]; STAGES = ["Referral", "Claim", "Discharge"]
DOES = {"RN": "SN", "LPN": "SN", "PT": "PT", "PTA": "PT", "OT": "OT", "COTA": "OT", "ST": "ST", "MSW": "MSW", "AIDE": "AIDE"}; NOTE = {"SN": "skilled nursing", "PT": "physical therapy", "OT": "occupational therapy", "ST": "speech therapy", "MSW": "medical social work", "AIDE": "home health aide"}
REASON = {"SOC": (1, "Start of care"), "ROC": (3, "Resumption of care"), "RECERT": (4, "Recertification"), "TRANSFER": (6, "Transfer, not discharged"), "DC": (9, "Discharge from the agency")}
LINE = re.compile(rf"(?:[-*\u2022\u00b7\u2013\u2014] ?|\d{{1,2}}[.)] )?(?:{WEEKDAY},? )?({DAY})(?: ?\(?{WEEKDAY}\)?)?(?:(?:,|T| at)? ?(\d\d?:\d\d(?::\d\d)?(?: ?[ap]\.?m\.?)?|\d\d? ?[ap]\.?m\.?|(?:[01]\d|2[0-3])[0-5]\d(?= ?\|)))? ?(.*)", re.I)
LONG = 60_000          # a records cell longer than this is a mistake in the file and never a case

def a_time(v):
    m = re.fullmatch(r"(\d\d?)(?::?(\d\d))?(?::\d\d)?(?: ?([ap])\.?m\.?)?", v.strip(), re.I); h, n = int(m[1]), int(m[2] or 0)
    if n > 59 or h > 23 or m[3] and not 1 <= h <= 12: raise Wrong(f"{q(v)} isn't a time")
    return f"{h % 12 + 12 * (m[3].lower() == 'p') if m[3] else h:02d}:{n:02d}"
def sheet(data):
    """The rows of a spreadsheet saved as CSV, by column. Excel puts a mark at the front of the file, and some save in an older alphabet."""
    if data[:2] == b"PK" or data[:4] == b"\xd0\xcf\x11\xe0": raise Wrong("That's a spreadsheet and not a CSV file. Open it, pick Save As, and pick CSV UTF-8")
    try: t = data.decode("utf-8-sig")
    except UnicodeDecodeError: t = data.decode("utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "cp1252", "replace")
    top = t.lstrip().split("\n", 1)[0]; cut = max(",;\t", key=top.count)          # some countries' spreadsheets save a CSV with semicolons
    try: rows = list(csv.reader(io.StringIO(t, newline=""), strict=True, delimiter=cut))
    except csv.Error: raise Wrong("A cell in it opens with a quote mark and never closes, or is too long to read. Open the file in a spreadsheet and save it as CSV again")
    rows = [r for r in rows if any(v.strip() for v in r)]; names = [n.strip().lower() for n in (rows[0] if rows else [])]; out = []
    if two := [n for n in COLUMNS if names.count(n) > 1]: raise Wrong(f"The column {two[0]} is there twice")
    for r in rows[1:]:
        x = dict(zip(names, (v.strip() for v in r)), **({"_extra": True} if any(v.strip() for v in r[len(names):]) else {})); out.append(x)
        if n := re.search(r"\n\s*((?:EXAM|PRACTICE)-\d+)\s*,", "\n".join(r), re.I): x["_ate"] = n[1].upper()
    return names, out

def lines(records):
    """The records cell, one record at a time: (day, time, kind, words). A line with no date belongs to the record above it. A line that starts to look like a record and isn't one stops the case."""
    out = []
    if len(records) > LONG: raise Wrong(f"The records are longer than {LONG:,} letters")
    for l in (" ".join(x.split()) for x in records.replace("\r", "\n").split("\n")):
        if not l: continue
        m, cut = LINE.fullmatch(l), l[:50]
        if m and m[3][:1] == "|":
            kind, bar, words = m[3][1:].partition("|"); kind = kind.strip(); d = a_day(m[1])
            if not bar: raise Wrong(f"This line needs a second bar, after what it is: {q(cut)}")
            if not kind: raise Wrong(f"This line doesn't say what it is between the bars: {q(cut)}")
            if (w := re.search(rf"\b{WEEKDAY}(?![\w'])", l[:l.index("|")].replace(m[1], " "), re.I)) and w[0][:3].lower() != f"{date.fromisoformat(d):%a}".lower(): raise Wrong(f"{nice(d)} is a {date.fromisoformat(d):%A}, and this line says {w[0]}: {q(cut)}. Fix the one that's wrong")
            out.append([d, m[2] and a_time(m[2]), kind, words.strip()])
        elif m and "|" in m[3]: raise Wrong(f"FAITH can't read {q(m[3].split('|')[0].strip()[:40])} between the day and the first bar: {q(cut)}. Write the day, one time like 09:00 if you want it, and then the bar")
        elif m: raise Wrong(f"This line begins with a day and has no bar after it: {q(cut)}. Put the bars in if it's a new record. If it's part of the one above, begin it with a word")
        elif "|" in l and not out and re.match(r"\W*(?:date|day)\b[^|\d]*\|", l, re.I): raise Wrong(f"This line names the columns and isn't a record: {q(cut)}. Leave it out")
        elif "|" in l and (not out or re.match(rf"\W*(?:\d|{MON} ?\d|{WEEKDAY}\b)", l, re.I) or l.split("|")[0].strip() == "" or a_record(l.split("|")[1])): raise Wrong(f"This line has a bar in it, and FAITH can't read a day at the front: {q(cut)}. Write the day like 2026-06-16, and leave bars out of the words")
        elif "|" in l: raise Wrong(f"This line has a bar in it, and FAITH can't read a day at the front: {q(cut)}. If it's a new record, write the day like 2026-06-16. If it isn't, leave the bar out")
        elif re.match(r"\W*\d{1,4}[./-]\d{1,2}[./-]\d{1,4}\b", l): raise Wrong(f"This line begins with a day FAITH can't read: {q(cut)}. Write it like 2026-06-16")
        elif not out: raise Wrong(f"The first line has to begin with a date, a bar and what it is. It begins {q(l[:40])}")
        elif (w := re.match(rf"\W*(?:(?:{WEEKDAY},? )?(?:\d{{1,2}}[/-]\d{{1,2}}|{MON} \d{{1,2}})|{WEEKDAY})\b[ ,:;-]*(.*)", l, re.I)) and a_record(re.split(r"[,.:;]", w[1])[0]): raise Wrong(f"This line looks like a new record with no year and no bars: {q(cut)}. Write it like {q('2026-06-16 | Visit, RN | Her weight is down')}. If it's part of the one above, begin it with a word")
        else: out[-1][3] += "\n" + l
    if not out: raise Wrong("There are no records")
    return out

MADE, MISSED, PLANNED = "visit", "missed visit", "planned visit"
def begins(*l): return re.compile(rf"(?:{'|'.join(l)})(?:[ ,:;(-]+(?P<tail>.*?)\)?)?", re.I)
DOCTOR_ = r"(?:ordering |referring |primary care |family |attending |certifying |her |his |their )*(?:office|doctor|physician|practitioner|provider|pcp|clinic|md|do|np|pa|cardiolog\w+|surgeon|hospitalist|dr\.? \w+)(?:'s)?(?: office)?"
RECORDS = [(k, name, begins(*l)) for k, name, l in (          # what a line can be, by the names the guide gives it and the ones people type for the same thing
    ("doctor", "Visit note from the ordering office", (rf"(?:visit |office |progress )?notes? from (?:the )?{DOCTOR_}(?: visit)?", r"face[- ]to[- ]face(?: (?:visit|encounter|note|form|exam|documentation))*", r"f2f(?: (?:visit|encounter|note|form))*", r"ftf(?: (?:visit|encounter|note|form))*")),
    ("order", "Recertification", (r"recert(?:ification)?(?: plan of care| poc| order| 485)+", r"(?:plan of care|poc|485)[ ,(]+(?:for )?recert(?:ification)?(?: order)?")), ("order", "Plan of care", (r"(?:initial |start of care )?(?:plan of care|poc)(?: orders?)?", r"(?:form |cms[- ]?)?485(?: plan of care)?")), ("order", "Resume care", (r"resume care(?: orders?)?", r"resumption(?: of care)? orders?", r"orders? to resume(?: care)?")),
    ("order", "Change of plan", (r"change of plan(?: orders?)?", r"order change", r"(?:verbal |telephone |phone |interim |supplemental |physician'?s? |doctor'?s? |md |new |change )?order")), ("referral", "Referral", (r"(?:new |initial )?referral(?: received)?",)), ("coverage", "Coverage check", (r"(?:coverage|eligibility|insurance|benefits)(?: and eligibility)?(?: (?:check|verification|verified))?",)), ("notice", "Notice of admission", (r"(?:the )?notice of admission(?: \(noa)?", r"noa")),
    ("stay", "Hospital stay", (r"hospital stay", r"hospitali[sz]ation")), ("approval", "Approval", (r"(?:prior |plan |the plan's )?(?:approval|authorization|auth)",)), ("claim", "Claim", (r"(?:final |first |second |30-day )?claim",)), ("ended", "Discharge from care", (r"discharged? from (?:care|the agency|agency|home health(?: care)?|all services)",)))]
SAME_PAGE = {"hospital medication list": "Hospital medicine list", "hospital med list": "Hospital medicine list", "office medication list": "Office medicine list", "office med list": "Office medicine list", "nomnc": "Notice that care is ending", "notice of medicare non-coverage": "Notice that care is ending"}
VISIT_ = re.compile(r"\bvisits?\b|\bsoc\b", re.I)
def a_record(kind): return bool(VISIT_.search(kind) or any(r.fullmatch(kind.strip()) for _, _, r in RECORDS))
def ours(k):
    """The visit a line seems to be about, in the words the guide gives it."""
    who = re.search(rf"\b{JOB}(?![\w-])", k); what = next((n for c, n in (("REASSESS", "reassessment"), ("EVAL", "evaluation"), ("RECERT", "recertification"), ("ROC", "resumption"), ("SOC", "first visit"), ("DC", "discharge from one service"), ("TRANSFER", "transfer")) if any(p.search(k) for p in dict(KINDS)[c])), "")
    return ", ".join(x for x in ("Visit", JOBS[who[0]].replace("AIDE", "aide") if who else "RN", what) if x)
def advice(kind):
    """What to write instead. A record that's written as a page would hide from FAITH, so it's only offered when the name doesn't sound like a record."""
    k = kind.lower(); s = lambda *l: " or ".join(q(x) for x in l)
    for w, what in ((r"^recert(?:ification)?$", f"Write {q('Visit, RN, recertification')} for the visit, or {q('Recertification order')} for the order"), (r"\border|\b485\b|\bplan\b", f"Write {q('Plan of care')} if it's the plan of care, {q('Order')} if it changes the plan, or {q('Home health referral order')} if it came with the referral"), (r"\b(?:rn|lpn|lvn|pta?|cota?|ot|st|slp|msw|aide|hha|nurse|therapist|nursing|therapy)\b", f"If somebody from the agency made a visit, write it like {q(ours(k))}. If it's a page, write it like {q('Page, ' + kind[:40])}"), (r"\bdischarge", f"Write {q('Visit, RN, discharge')} for the visit, {q('Discharge from care')} for the day care ended, or {q('Hospital discharge summary')} for the hospital's page"),
        (r"\b(?:died|death|dead|deceased|expired|passed)\b", f"Write {q('Visit, RN, death at home')} if somebody from the agency came, or {q('Discharge from care')} for the day care ended"), (r"\b(?:phone|telephone|calls?|called|text|message|communication|conference|spoke|talked)\b", f"Write {q('Coordination note')}"),
        (r"\bmed(?:s|ication|ications|icine|icines)?\b", f"If it's a list of medicines, write {s('Hospital medicine list', 'Office medicine list')}. If it's another page, write it like {q('Page, ' + kind[:40])}"), (r"\breferral", f"Write {q('Referral')}"), (r"\bdenial|\bdenied|\bauth|\bapprov|\bplan's", f"Write {q('Approval')} for what the plan said, or {q('Claim')} for a claim that was denied"), (r"\bhospital|\badmi(?:t|ssion)|\binpatient|\bobservation", f"Write {q('Hospital stay')} for the stay, or {q('Hospital discharge summary')} for the page"), (r"\bnotice|\bnoa\b", f"Write {q('Notice of admission')}"), (r"\beligib|\bcoverage|\binsurance|\bmedicare\b|\bmedicaid\b", f"Write {q('Coverage check')}"),
        (r"\bclaim|\bbill", f"Write {q('Claim')}"), (r"\bdoctor|\bphysician|\boffice\b|\bclinic|\bmd\b|\bdr\b", f"If the doctor saw the patient, write {q('Face-to-face')}. If it's another page, write it like {q('Page, ' + kind[:40])}")):
        if re.search(w, k): return what
    return f"If it's a page in the chart, write it like {q('Page, ' + kind[:40])}"
def what_is(kind):
    """Which kind of record a line is, its name in FAITH, and anything more its name says. A name that isn't one of these is asked about, because a visit that's filed as a page was never made as far as FAITH knows."""
    k = tidy(kind).strip(); low = k.lower()
    if p := next((x for x in PAGES if x.lower() == low), None) or SAME_PAGE.get(low): return ("doctor" if p == "Visit note from the ordering office" else "page"), p, ""
    if m := re.fullmatch(r"page\s*[,:]\s*(.+)", k, re.I):
        if (r := next((n for _, n, r in RECORDS if r.fullmatch(m[1])), None)) or re.fullmatch(r"(?:missed |planned )?visits?(?:,.*)?|orders|recertification", m[1], re.I): raise Wrong(f"{q(kind[:60])} would hide a record from FAITH. Leave out {q('Page,')}" + (f" and write {q(r)}" if r and r != "Change of plan" else ""))
        return "page", next((x for x in PAGES if x.lower() == m[1].lower()), m[1]), ""
    for what, name, r in RECORDS:
        if m := r.fullmatch(k): return what, name, m["tail"] or ""
    if VISIT_.search(k) and not re.search(rf"\b{DOCTOR_} visit|\bvisit (?:with|to) (?:the )?{DOCTOR_}", k, re.I): return MADE, kind, ""
    if re.fullmatch(r"(?:\d{1,2}:?\d\d|\d{1,2})(?: ?[ap]\.?m?\.?)?", low): raise Wrong(f"{q(kind[:20])} looks like a time. Put it beside the day, before the first bar, like {q('2026-06-16 09:15 | Visit, RN | Her weight is down')}")
    raise Wrong(f"{q(kind[:60])} isn't one of the kinds of record in the guide. {advice(kind)}")

JOB = r"(?:home health aide|registered nurse|licensed (?:practical|vocational) nurse|(?:physical|occupational) therap(?:y|ist) assistant|(?:physical|occupational) therapist|speech(?:[- ]language)? (?:therapist|pathologist)|(?:medical )?social worker|r\.n\.|rn|lpn|lvn|pta|pt|cota|ota|ot|slp|st|msw|hha|aide)"
JOBS = {"home health aide": "AIDE", "hha": "AIDE", "aide": "AIDE", "registered nurse": "RN", "r.n.": "RN", "rn": "RN", "lpn": "LPN", "lvn": "LPN", "pta": "PTA", "pt": "PT", "cota": "COTA", "ota": "COTA", "ot": "OT", "slp": "ST", "st": "ST", "msw": "MSW", "social worker": "MSW", "medical social worker": "MSW", "licensed practical nurse": "LPN", "licensed vocational nurse": "LPN", "physical therapist": "PT", "occupational therapist": "OT", "physical therapy assistant": "PTA", "physical therapist assistant": "PTA", "occupational therapy assistant": "COTA", "occupational therapist assistant": "COTA"}
HELPER = r"(?:lpn|lvn|pta|cota|assistant)"; ONE_ = r"(?:pt|ot|st|slp|sn|nursing|(?:physical |occupational |speech )?therapy|social work|aide services)"
WORDS_ONLY = rx(r"\b(?:as scheduled|on schedule|discharge (?:planning|teaching|instructions?|prep\w*|education)|(?:\w+ )?transfers? (?:training|practice|techniques?|safety|teaching)|(?:tub|car|bed|chair|toilet|shower|wheelchair|commode) transfers?|first visit (?:of|this) (?:the |this )?(?:week|month|day|shift))\b", r"\bpt(?= (?:refus|declin|not\b|wasn't|was\b|away|cancel|in\b))")
KINDS = [(c, rx(p)) for c, p in (("OVERSIGHT", rf"\b{HELPER}(?:'s)? (?:supervision|supervisory|oversight)\b(?: visit)?|\b(?:supervision|oversight) of (?:the |an? )?{HELPER}\b|\bsupervis(?:ed|ing) (?:the |an? )?{HELPER}\b"), ("AIDE_SUP", r"\b(?:home health )?(?:aide|hha)(?:'s)? (?:supervision|supervisory|sup)\b(?: visit)?|\b(?:supervision|supervisory visit) (?:of|for) (?:the |an? )?(?:home health )?(?:aide|hha)\b|\bsupervis(?:ed|ing) (?:the )?(?:aide|hha)\b"),
    ("NOT_ADMITTED", r"\b(?:seen |evaluated )?(?:and |but )?(?:was )?not admitted\b|\bnon-?admit(?:ted)?\b|\bdid(?: not|n't) admit\b"), ("DISC_DC", rf"\bdischarged? from (?:one|a|1|this|her|his|the)? ?(?:service|discipline|{ONE_})\b(?: only| services?| alone)?|\bdischarge, {ONE_} only\b|\b(?:one[- ]service|service|discipline|therapy) discharge\b(?: only)?|\bdischarge {ONE_} only\b"), ("DC", r"\bdischarged? from (?:the )?(?:agency|care|home health|all (?:care|services)|services)\b|\b(?:final |agency )?discharged?\b(?: assessment| visit)?|\bd/?c\b"),
    ("SOC", rf"\bstart[- ]of[- ]care\b|\bsoc\b|\b(?:first|1st)(?= {JOB} visit)|\b(?:first|1st) visit\b|\badmission(?: visit)?\b|\badmit visit\b|\bopening visit\b"), ("ROC", r"\b(?:resumption(?: of care)?|resume care|roc)\b(?:,? (?:after|following|from|post)[- ](?:the |a |her |his )?hospital\w*(?: stay)?)?|\bback from the hospital\b|\bpost[- ]hospital(?:ization)?\b"), ("RECERT", r"\bre-?cert(?:ification)?\b"), ("REASSESS", r"\b(?:30[- ]day |therapy )?re-?assessment\b|\b30[- ]day re-?eval(?:uation)?\b"), ("EVAL", r"(?<!re-)\b(?:initial )?eval(?:uation)?\b(?:(?: and | & | ?/ ?)treat(?:ment)?\b)?"),
    ("TRANSFER", r"\btransfer(?:red)?\b(?: to (?:the |a )?hospital\b)?"), ("PRN", r"\bprn\b|\bas[- ]needed\b"), ("FOLLOWUP", r"\b(?:other )?follow-up after a major change\b|\bsignificant change(?: in condition)?\b"), ("DEATH", r"\bdeath (?:at home|visit)\b"))]
NOT_MADE = rx(r"\b(?:missed|not made|not done|wasn't made|cancel+ed|refused|declined|skipped|no[- ]shows?|nobody (?:was )?home|no one (?:was )?home|not (?:at )?home|no answer(?: at the door)?|attempted|turned away|locked out)\b"); TO_COME = rx(rf"\b(?:planned|scheduled|upcoming|next)(?= (?:{JOB}|visit|home))", r"\b(?:planned|scheduled|upcoming|not (?:yet (?:made|due)|(?:made|due) yet))\b")
HINT = re.compile(rf"{say.NO_WORD.pattern}|{say.LATER.pattern}|\b(?:first|start\w*|initial|admi\w+|open\w*|eval\w*|re-?eval\w*|reassess\w*|recert\w*|resum\w*|discharg\w*|transfer\w*|supervis\w*|oversight|attempt\w*|held|hold|reschedul\w*|moved|postpon\w*|death|died|hospital\w*|next|before|after)\b", re.I)
PLAIN = r"\b(?:visits?|notes?|by|from|with|for|sn|made|completed|done|routine|regular|follow-?up|home|in-home|skilled|nursing|speech|therapy|oasis|assessment|comprehensive|the|an?|and|to|of|on)\b"
ADD = f"Add one of these after the job: first visit, evaluation, reassessment, recertification, resumption, discharge or discharge from one service. Leave it off for a routine visit, and write {q('Missed visit, RN')} if it wasn't made"
def a_visit(kind):
    """Everything a visit's name says: (made, missed or planned, the job, which person in that job, the kind of visit, anything else done at it, what was put aside)."""
    x = Words(kind); asks = lambda w: Wrong(f"FAITH can't tell from {q(kind[:60])} {w}")
    if m := re.search(r"\b(?:phone|telephone|tele-?(?:health|visit|med\w*)|video|virtual|remote|zoom|(?<!on-)(?<!on )call)\b", x.t, re.I): raise Wrong(f"{q(kind[:60])} isn't a visit to the home. Write it like {q('Coordination note')}, or {q('Visit, RN')} if somebody went")
    code = next((c for c, n in W.VISIT.items() if any(p.strip().lower() in (n.lower(), n.lower() + " visit") for p in x.t.split(","))), None); found = {}
    for c, n in W.VISIT.items() if code else (): x.left = re.sub(rf"(?<![^,]){'(?: ?)'}{re.escape(n)}(?: visit)?(?= ?(?:,|$))", lambda m: "~" * len(m[0]), x.left, flags=re.I)
    for c, p in KINDS[:2]: found.update({c: l} if (l := x.take(*p)) else {})
    only = x.take(*WORDS_ONLY)
    for c, p in KINDS[2:4]: found.update({c: l} if (l := x.take(*p)) else {})
    missed, plan = x.take(*NOT_MADE), x.take(*TO_COME)
    for c, p in KINDS[4:]: found.update({c: l} if (l := x.take(*p)) else {})
    who = x.take(*rx(rf"\b(?:(?P<ord>second|2nd|third|3rd|fourth|4th|another|different|other|new|weekend|covering|float|on-?call) )?(?P<job>{JOB})(?![A-Za-z_-])(?:'s)?(?: ?\(?(?:#|no\.? ?|number )? ?(?P<n>\d{{1,2}})(?![\w-]| ?(?:of|st|nd|rd|th|x|days?|weeks?|visits?)\b)\)?)?")); jobs = {JOBS[m["job"].lower()] for m in who}; left = re.sub(PLAIN, lambda m: "~" * len(m[0]), x.left, flags=re.I)
    if not jobs:
        if m := re.search(r"\b(?:nurse|nursing|therapist|therapy|assistant|social work)\b", x.t, re.I): raise Wrong(f"{q(kind[:60])} has to say who made the visit. {q(m[0])} can be more than one job, so write RN, LPN, PT, PTA, OT, COTA, ST, MSW or aide, like {q('Visit, RN')}")
        raise Wrong(f"{q(kind[:60])} has to say who made the visit: RN, LPN, PT, PTA, OT, COTA, ST, MSW or aide, like {q('Visit, RN')}")
    if len(jobs) > 1: raise Wrong(f"{q(kind[:60])} names more than one job. Each person's visit is a line of its own")
    if m := next((m for m in who if (m["ord"] or "").lower() in ("another", "different", "other", "new", "weekend", "covering", "float", "on-call", "oncall")), None): raise asks(f"which {m['job']} it was. Write {q('Visit, ' + JOBS[m['job'].lower()].replace('AIDE', 'aide') + ' 2')} for a second one")
    role = jobs.pop(); which = {n for m in who if (n := {"second": 2, "2nd": 2, "third": 3, "3rd": 3, "fourth": 4, "4th": 4}.get((m["ord"] or "").lower()) or m["n"] and int(m["n"]))}
    if len(which) > 1 or 0 in which: raise asks(f"which {role} it was. Write it like {q(role + ' 2')}")
    for c, l in found.items():
        for m in l if c not in ("AIDE_SUP", "OVERSIGHT") else ():
            a, b = x.sentence(m.start()); near = re.split(r"[,(]", left[a:m.start()])[-1] + re.split(r"[,)]", left[m.end():max(b, m.end())])[0]
            if re.search(r"[A-Za-z]{2}", near): raise asks(f"what kind of visit it was. {ADD}")
    if m := HINT.search(left): raise asks(f"what kind of visit it was, or whether it was made. {ADD}")
    also = [c for c in ("AIDE_SUP", "OVERSIGHT") if c in found]; kinds = [c for c in found if c not in also]; kinds += [code] if code and code not in kinds + also and code not in ("NURSE", "THERAPY", "ASSIST", "AIDE", "MSW", "MISSED") else []; missed = missed or code == "MISSED"
    if "NOT_ADMITTED" in kinds: kinds = ["NOT_ADMITTED"]
    if set(kinds) == {"SOC", "EVAL"}: kinds = ["SOC"]
    if set(kinds) == {"ROC", "RECERT"}: kinds, also = ["ROC"], ["RECERT", *also]
    if len(kinds) > 1: raise asks(f"which kind of visit it was. It says {' and '.join(W.VISIT[c].lower() for c in kinds)}. Keep one")
    if not kinds and also == ["AIDE_SUP"] and re.search(r"[A-Za-z]{3}", left) and not re.search(r"\b(?:routine|regular)\b", x.t, re.I): raise asks(f"whether the aide was the only reason for the visit. Write {q(f'Visit, {role}, aide supervision')} if so, or {q(f'Visit, {role}, routine and aide supervision')} if the nurse did her own work too")
    v = kinds[0] if kinds else "AIDE_SUP" if also == ["AIDE_SUP"] and not re.search(r"\b(?:routine|regular|skilled|nursing)\b", x.t, re.I) else {"AIDE": "AIDE", "MSW": "MSW", "PTA": "ASSIST", "COTA": "ASSIST", "PT": "THERAPY", "OT": "THERAPY", "ST": "THERAPY"}.get(role, "NURSE"); also = [c for c in also if c != v]
    if v in ("EVAL", "REASSESS") and role in ("RN", "LPN", "AIDE"): raise Wrong(f"{q(kind[:60])}: {'an evaluation is the first visit of a therapist or a social worker' if v == 'EVAL' else 'a reassessment is a visit by a therapist'}. For a nurse write first visit, recertification or resumption, or leave it off for a routine visit")
    aside = [q(short(m[0])) for m in only if m[0].lower() != "pt"] + [q(short(p)) for p in re.split(r"[,()~]", left) if re.search(r"[A-Za-z]{2}", p)]
    return MISSED if missed else PLANNED if plan else MADE, role, next(iter(which), 1), v, also, aside
NOBODY = re.compile(r"\b(?:no answer(?:,? at (?:the )?(?:door|home))|nobody (?:was )?(?:at )?home|no one (?:was )?(?:at )?home|(?:nobody|no one) (?:answered|came to) the door|(?:pt|patient|she|he|client) (?:was |is )?(?:not|wasn't|isn't) (?:at )?home|(?:didn't|did not|wouldn't) (?:answer|come to|open) the door|turned (?:me |us |the \w+ )?away at the door|left (?:a )?(?:door (?:tag|hanger|card)|note (?:on|at|in) (?:the )?door)|(?:unable|not able) to (?:make|complete|do) (?:the |this |today's )?visit|(?:didn't|did not|couldn't|could not) (?:make|complete|do) (?:the |this |today's )?visit|(?:refused|declined|cancel+ed) (?:the |today's |this |my |our |nursing |therapy )*visit|(?<!last )(?<!previous )(?<!pt )(?<!ot )(?<!st )(?<!aide )(?<!nurse )visit (?:was )?(?:not made|not done|not completed|refused|declined|missed|cancel+ed))\b(?! (?:during|to help|with (?:her|him)|in the (?:day|morning|evening)|yesterday|last|when|if|on (?:mon|tue|wed|thu|fri|sat|sun|\d)))|^not home\b", re.I)
def turned_away(words):
    """A sentence in a note that says there was no visit, when the line says there was."""
    for s in re.split(r"(?<=[a-z0-9)])[.;!](?=\s|$)|\n", tidy(words)):
        if NOBODY.search(s.strip()): return s.strip()

def the_stage(v):
    """Where the case stands: a referral, a claim or a discharge, or a kind of visit by its code or its name."""
    k = " ".join(v.lower().split()); hit = next((s for s in STAGES if s.lower() == k), None) or next((c for c, n in W.VISIT.items() if k in (c.lower(), n.lower())), None)
    if not hit: raise Wrong(f"{q(v[:40])} isn't a stage. Write Referral, Claim or Discharge, or a kind of visit like {', '.join(list(W.VISIT)[:3])}, NURSE or THERAPY")
    return hit

class Staff:
    """People for the exam to use: the made-up agency's own, the first of each job in its North branch. Their licenses don't run out, because a case is about its own patient."""
    def __init__(x, base=AGENCY):
        x.get = lambda n: list(loader.rows(base, n)); x.people = {}
        for r in x.get("agency/staff.csv"): x.people.setdefault(r["role"], []).append(r) if r["branch"] == "North" or r["role"] not in ("RN", "PT") else None
    def one(x, role, n=1):
        l = x.people[role]
        if n > len(l): raise Wrong(f"The exam's agency has {len(l)} people who are a {role}, so there's no number {n}")
        return l[n - 1]

CERT = rx(rf"\b(?:re)?cert(?:ification)?(?: period| dates?)*(?: is| of| from| for|:)* (?P<a>{ISO}) ?(?:to|through|thru|until|-) ?(?P<z>{ISO})"); FROM = rx(rf"\b(?:start(?:ing|s)?|begin(?:ning|s)?|effective)(?: (?:on|date|care))*:? (?P<day>{ISO})"); BOTH_NO = rx(r"\b(?:not|never)(?: yet| been)* (?:signed|sent) (?:or|nor) (?:signed|sent)(?: yet)?")
AGENCY_DC = re.compile(r"\bfrom (?:the )?(?:agency|care|home health|all)\b|^final|agency discharge", re.I); OPENS = re.compile(r"(?:the |a )?(?:(?P<SOC>soc|start of care|admission|initial oasis)|(?P<ROC>roc|resumption(?: of care)?|resume care)|(?P<RECERT>recert(?:ification)?)|(?P<DC>(?:agency |final |oasis )?discharge)|(?P<EVAL>(?:initial )?eval(?:uation)?(?: and treat(?:ment)?)?|initial therapy visit)|(?P<REASSESS>(?:30[- ]day )?reassessment))(?: (?:visit|assessment|oasis))*(?: (?:done|completed|today|made))*", re.I)
def alone(story):
    """Only when the story says so, and never for a patient who doesn't."""
    s = next((s for s in re.split(r"[.;]", tidy(story)) if re.search(r"\balone\b", s, re.I)), ""); return bool(s) and not re.search(r"\b(?:not|never|no longer|doesn't|isn't|can't|cannot|shouldn't|used to|unable|until|before|if)\b[^,]*\balone\b", s, re.I)

def records(row, asof):
    """The records, each with its kind worked out: [(day, time, what it's called, words, kind, its name in FAITH, what a visit's name says)]. A line's own mistake carries its day and name, so a writer can find it among fifty."""
    out = []
    for d, t, kind, words in lines(row["records"]):
        with here(d, kind): k, name, tail = what_is(kind); v = a_visit(kind) if k == MADE else None
        out.append((d, t, kind, ". ".join(x for x in (tail, words) if x), v[0] if v else k, name, v))
    out.sort(key=lambda r: (r[0], r[1] or "99"))
    if row.get("source_events") and (cutoff := row.get("source_cutoff")):
        for d, at, kind, _, record, *_ in out:
            if at and record != PLANNED and f"{d}T{at}" > cutoff[:16]:
                raise Wrong(f"{kind} at {d} {at} is after the source review. Only a planned visit can be later.")
    if after := next((r[0] for r in out if r[0] > asof and r[4] != PLANNED), None): raise Wrong(f"A record is dated {after}, and FAITH looks on {asof}. Only a planned visit can be later")
    if early := next((r[0] for r in out if (date.fromisoformat(asof) - date.fromisoformat(r[0])).days > 3 * 366), None): raise Wrong(f"A record is dated {early} and FAITH looks on {asof}, more than three years later. One of the years looks wrong")
    if sum(r[4] == "referral" for r in out) > 1: raise Wrong(f"The case has two referrals. Put everything about it on one {q('Referral')} line")
    made = [r for r in out if r[4] == MADE]; first = [r for r in made if r[6][3] == "SOC"]; ended = [r for r in out if r[4] == "ended"]
    if len(first) > 1: raise Wrong(f"The case has two first visits, on {nice(first[0][0])} and {nice(first[1][0])}. For a therapist's own first visit write {q('Visit, PT, evaluation')}, and for the first one after a hospital stay write {q('Visit, RN, resumption')}. A patient who left and came back is another case")
    for r in made:
        who = DOES[r[6][1]]
        if r[6][3] != "DC" or AGENCY_DC.search(r[2]): continue
        if (later := next((x for x in made if x[0] > r[0]), None)) or who != "SN" and not ended:          # a therapist's last visit is far more often the end of one service
            raise Wrong(f"{q(r[2])} on {nice(r[0])} can mean one service stopped or all of care did" + (f", and there's a visit after it on {nice(later[0])}" if later else "") + f". Write {q(f'Visit, {r[6][1]}, discharge from one service')} or {q(f'Visit, {r[6][1]}, discharge from the agency')}")
    for r in out:
        if r[5] == "Discharge summary" and not any(x[0] <= r[0] and (x[4] == "ended" or x[4] == MADE and x[6][3] in ("DC", "DISC_DC")) for x in out): raise Wrong(f"{q('Discharge summary')} on {nice(r[0])} is the agency's own, and nobody has left the agency's care by then. If it's the hospital's, write {q('Hospital discharge summary')}. If care ended, put in the discharge visit or {q('Discharge from care')}")
    return out
@contextlib.contextmanager
def here(d, kind):
    try: yield
    except Wrong as e: raise Wrong(f"{nice(d)}, {short(kind, 40)}: {e}")

def chart(row, staff, heard=None):
    """One case as records in the made-up agency's own shapes: {file: [record]}. The writer's words go in as they are. heard: a list that gets one plain sentence about how each line was taken, with anything in it FAITH did nothing with."""
    pid = row["case_id"]; story = row["patient_story"]; stage = the_stage(row["visit_type_or_stage"]); out = {k: [] for k in ("patients", "documents", "visits", "visit-entries", "assessments", "orders", "referrals", "claims", "admission-notices", "hospital-stays", "authorizations", "denials", "after-discharge", "eligibility-checks")}
    def tell(r, t, left=(), more=()): heard.append((r[0], r[1], ". ".join(x[:1].upper() + x[1:].rstrip(". ") for x in (t, *more, "FAITH does nothing with " + "; ".join(dict.fromkeys(left)) if left else "") if x))) if heard is not None else None
    asof = a_day(row["as_of"]); recs = records(row, asof); n = lambda k: f"{pid}-{k}{sum(1 for l in out.values() for r in l) + 1:02d}"; first = recs[0]
    age = years(story); born = f"{int(first[0][:4]) - age - 1}-12-28"; pay = who_pays(story)
    at = lambda r, t="12:00": f"{r[0]}T{r[1] or t}"; days_ = {}; made = []; asked, came = None, None; mine = {"made_up": True, "patient_id": pid}
    def take(r):
        nonlocal asked, came
        d, t, kind, words, k, name, seen = r
        if k == "referral":
            came = r; home, start, yes, no, left = say.referral(words, d, asof); each = [packet.services(s) for s in say.END.split(iso(spread(tidy(words)))) if s.strip()]; asked = list(dict.fromkeys(x["discipline"] for l, _ in each for x in l)) or None; off = [x for x in dict.fromkeys(x["discipline"] for _, l in each for x in l) if x not in (asked or ())]; days_.update(home_on=home, ordered_start=start, reason=say.opening(words, 160), accepted=yes or None, waiting=yes is False, declined=no)
            tell(r, "The referral" + (f" for {', '.join(W.DISCIPLINE[x].lower() for x in asked)}" if asked else "") + "".join(f", {l} {nice(days_[x])}" for x, l in (("home_on", "home"), ("ordered_start", "start"), ("accepted", "accepted"), ("declined", "turned down")) if days_[x]) + (", not accepted yet" if yes is False else ""), left, [f"The reason: {q(short(days_['reason']))}" if days_["reason"] else "", f"It says no to {', '.join(W.DISCIPLINE[x].lower() for x in off)}" if off and not no else "", "" if asked or no else "It names no service, so FAITH takes the ones on the orders and the visits"])
        elif k == "doctor":
            day, left = say.doctor(words, d, asof); sign = say.signed_page(words, d)
            if day > d: raise Wrong(f"It gives {nice(day)} as the day the doctor saw the patient, after the day of this line. Date the line the day the note came, or fix the day")
            out["documents"].append(dict(mine, doc_id=n("D"), kind=name, dated=day, known_at=at(r), author="Norma Eversole", signed_at=sign, text=words)); tell(r, f"The doctor's own visit, on {nice(day)}" + (", not signed" if not sign else f", signed {nice(sign)}" if sign != d else ""), left)
        elif k in (MADE, MISSED, PLANNED):
            missed, plan = k == MISSED, k == PLANNED; _, role, which, v, also, left = seen; s = staff.one(role, which); vid = n("V"); note = None; a = None; begin = datetime.fromisoformat(at(r, "10:00")); end = begin + timedelta(minutes=45)
            if plan and words and d <= asof: raise Wrong(f"This visit is planned, its day has come, and it has a note. Write {q('Visit, ' + role)} if it was made or {q('Missed visit, ' + role)} if it wasn't")
            if k == MADE and (no := turned_away(words)): raise Wrong(f"The words can say there was no visit: {q(short(no))}. If there wasn't, write {q('Missed visit, ' + role)}. If there was, say it another way")
            if k == MADE and v in ("NURSE", "THERAPY") and (m := OPENS.fullmatch(re.split(r"[.,:;\n]", tidy(words))[0].strip())): what = next(c for c, x in m.groupdict().items() if x); raise Wrong(f"The words begin {q(m[0])} and the line says a routine visit. If it was one, write it like {q(f'Visit, {role}, ' + dict(SOC='first visit', ROC='resumption', RECERT='recertification', DC='discharge', EVAL='evaluation', REASSESS='reassessment')[what])}")
            sc = say.scores(words) if k == MADE else None; sign = say.signed_page(words, d, ours=True) if k == MADE else d; words = say.with_scores(words, sc)
            if v in REASON and k == MADE: a = n("A"); out["assessments"].append(dict(mine, assessment_id=a, episode=1, reason=REASON[v][0], reason_name=REASON[v][1], serves_as_recertification="RECERT" in also, started=d, completed=d, staff_id=s["staff_id"], role=role, instrument="OASIS-E1", function_scores=sc, function_total=sum(sc.values()) if sc else None, expected_function_at_discharge=None, sent_to_medicare=d, medicare_reply="Accepted"))
            if k == MADE:
                note = n("D"); out["documents"].append(dict(mine, doc_id=note, kind=f"Visit note, {NOTE[DOES[role]]}", dated=d, known_at=f"{end:%Y-%m-%dT%H:%M}", author=f"{s['first']} {s['last']}, {role}", signed_at=sign, text=words, visit_id=vid))
                out["visit-entries"].append(dict(mine, visit_id=vid, visit_type=v, role=role, entries=[dict(n=i + 1, at=f"{begin + timedelta(minutes=2 * i):%Y-%m-%dT%H:%M}", how="type", text=x) for i, x in enumerate(y for y in words.split("\n") if y.strip())]))
            elif missed and words: note = n("D"); out["documents"].append(dict(mine, doc_id=note, kind="Missed visit note", dated=d, known_at=at(r, "17:00"), author=f"{s['first']} {s['last']}, {role}", signed_at=d, text=words))
            made.append(dict(mine, visit_id=vid, episode=1, day=None, visit_type=v, also=also, discipline=DOES[role], role=role, staff_id=s["staff_id"], date=d, status="scheduled" if plan else "missed" if missed else "done", start=None if plan or missed else f"{begin:%Y-%m-%dT%H:%M}", end=None if plan or missed else f"{end:%Y-%m-%dT%H:%M}", miles=None, synced_at=None if plan else f"{end + timedelta(minutes=5):%Y-%m-%dT%H:%M}", note_id=note, assessment_id=a, missed_reason=words if missed else None))
            items = [m[0] for m in re.finditer(r"\b(?:M|GG|J|K|N|O)\d{4}[A-Z]?\d?\b(?:[ :=()-]*\d\d?\b)?", words)] if a else []          # the form's own numbers. FAITH's charts keep the ten scores by name and nothing else from it
            if items: left = [*left, f"{q(', '.join(items[:3]) + (chr(8230) if len(items) > 3 else ''))}, because it reads the ten function scores by name and no other answer on the form"]
            tell(r, f"{'A visit that was missed' if missed else 'A visit that is planned' if plan else 'A visit that was made'}: {W.VISIT.get(v, v).lower()}{''.join(' and ' + W.VISIT[c].lower() for c in also)}, {role if role != 'AIDE' else 'aide'}{f' number {which}' if which > 1 else ''}" + (f", all ten function scores, {sum(sc.values())} in all" if sc else "") + ("" if k != MADE else ", note not signed" if not sign else f", note signed {nice(sign)}" if sign != d else ""), left + ([q(short(words))] if plan and words else []), ["Nothing is written in its note" if k == MADE and not words.strip() else "", "Nobody wrote why" if missed and not words.strip() else "", "That's a check on the aide and nothing else, so it isn't one of the nurse's ordered visits" if v == "AIDE_SUP" and k == MADE else "", "The scores stay in the note, because only an assessment visit keeps its own" if sc and not a else ""])
        elif k == "order":
            words = CERT[0].sub(lambda m: f"Certification {m['a']} to {m['z']}", iso(spread(tidy(words)))); x = Words(say.both(words)); how = f"{q('Sent 2026-06-03')} or {q('Not sent')}"          # FAITH's own reading of an order looks for the certification in one wording
            fr, off = say.often(CERT[0].sub(" ", words)); dx, odd = say.codes(words); x.take(*say.NOT_SIGNING); cert = x.take(*CERT); start = x.take(*FROM); neither = x.take(*BOTH_NO); went = say.ways_sent(x, "order"); sign, no, more = say.signature(x, asof); came_back = x.take(*say.CAME_BACK); sent = say.sent(x, "order", d, asof, "whether it was sent to the doctor, and on what day", how, went)
            if neither and (sign or sent): raise Wrong(f"FAITH can't tell from {x.said(neither[0])} whether it was sent or signed. Write {how}, and {say.SIGN_HOW}")
            if neither: sent = False
            if came_back and not sign: raise Wrong(f"It came back on {nice(came_back[0]['day'])}, and it doesn't say what day the doctor signed. Write {say.SIGN_HOW}")
            if len(cert) > 1: raise Wrong("It has more than one certification. Put each order on a line of its own")
            by_itself = sent is None; sent = None if sent is False else sent or d
            out["orders"].append(dict(mine, order_id=n("O"), episode=1, kind=name, taken=d, taken_by=staff.one("Patient care manager")["staff_id"], prescriber="DOC-001", text=words, frequencies=fr or None, diagnoses=dx or None, sent=sent, signed=sign, route="Chart"))
            codes_, wrong = [f"{c['code']}{' ' + short(c['words'], 40) if c['words'] else ' with no words beside it'}" for c in dx], [o for o in odd if "isn't a code Medicare knows" in o]
            tell(r, f"An order, {name.lower()}. " + ("; ".join(f"{W.DISCIPLINE[f['discipline']]} {f['visits_a_week']} a week for {f['weeks']} week{'s' * (f['weeks'] != 1)}" for f in fr) or "It doesn't say how often anybody comes") + "." + (f" Diagnoses {'; '.join(codes_)}." if dx else "") + (f" Certification {nice(cert[0]['a'])} to {nice(cert[0]['z'])}." if cert else "") + (f" Start {nice(start[0]['day'])}." if start else "") + (f" Sent {nice(sent)}" + (", the day it was written, because it doesn't say" if by_itself else "") if sent else " Not sent") + ". " + (f"Signed {nice(sign)}" if sign else "Not signed" + ("" if no or neither else ", because it doesn't say")), [*off, *(o for o in odd if o not in wrong), *map(x.bit, came_back), *x.rest(say.MIND)], [*wrong, *more, "It went or was signed before the day at the front of the line, and FAITH takes that one as the day the order was written" if min(v for v in (sent, sign, d) if v) < d else ""])
        elif k == "coverage":
            active, agency, hospice, other, left = say.coverage(words, d, pay); out["eligibility-checks"].append(dict(mine, payer_id=other or pay, checked_at=at(r), active=active, other_agency_open=agency, hospice=hospice, why="Referral"))
            tell(r, f"A coverage check: {'active' if active else 'not active'}" + (", another agency has the case open" if agency else "") + (", on hospice" if hospice else "") + (f", and {PAYER[other]} pays now" if other else ""), left)
        elif k == "notice":
            sent, reply, guess, left = say.notice(words, d, asof)
            if sent: out["admission-notices"].append(dict(mine, notice_id=n("N"), start_of_care=None, sent=sent, reply=reply))
            tell(r, f"The notice of admission, sent {nice(sent)} and {dict(Accepted='accepted', Rejected='rejected by Medicare', Waiting='not answered yet')[reply]}{", because it doesn't say" if guess else ""}" if sent else "The notice of admission hasn't been sent", left)
        elif k == "stay":
            a, z, obs, learned, left = say.stay(words, d, asof); why = say.opening(words, 120); back = not re.search(r"\bnot (?:expected|coming|going to come) back\b|\bwon't (?:be|come) back\b", tidy(words), re.I)
            out["hospital-stays"].append(dict(mine, stay_id=n("H"), kind="Observation" if obs else "Inpatient", **{"from": a, "to": z}, why=why, agency_learned=learned, how="Written in the case", expected_back=back)); tell(r, f"A hospital stay{', observation only' if obs else ''}, from {nice(a)}" + (f" to {nice(z)}" if z else ", still there") + ("" if back else ", and not expected back") + (f". The agency learned of it {nice(learned)}" if learned not in (a, z) else ""), left, [f"The reason: {q(short(why))}" if why else ""])
        elif k == "approval":
            says, when, many, a, z, left = say.approval(words, d, asof); out["authorizations"].append(dict(mine, auth_id=n("P"), payer_id=pay, asked=min(when, d), answered=d if says else None, approved_visits=many, first_day=a, last_day=z, sent_with=[], answer=says))
            tell(r, (f"The plan approved {many} visits, {nice(a)} to {nice(z)}" if says == "Approved" else "The plan said no" if says else "Asked for, and the plan hasn't answered") + (f". Asked {nice(when)}" if when != d or not says else ""), left)
        elif k == "claim":
            a, z, went, hold, no, left = say.claim(words, d, asof); c = n("C"); out["claims"].append(dict(mine, claim_id=c, payer_id=pay, branch="North", **{"from": a, "to": z}, visits={}, visit_ids=[], charge_cents=312000, expected_cents=240000, status="On hold" if hold else "Not sent yet", sent=went, hold_reason=None, paid_cents=0))
            if no: out["denials"].append(dict(mine, claim_id=c, payer_id=pay, denied=no[0], reason=no[1], appeal_due=(date.fromisoformat(no[0]) + timedelta(days=120)).isoformat(), appealed=None, outcome="Open"))
            tell(r, f"A claim for {nice(a)} to {nice(z)}, " + (f"sent {nice(went)}" if went else "on hold" if hold else "not sent yet") + (f", and denied {nice(no[0])}. {'The reason: ' + q(short(no[1])) if no[1] != say.NO_REASON else no[1]}" if no else ""), left)
        elif k == "ended":
            x = Words(words); far = next((v for v in re.findall(ISO, x.t) if v != d), None)
            if far or re.search(r"\b(?:planned|pending|not (?:yet )?discharged|still (?:open|on service)|will be|cancel+ed|on hold)\b", x.t, re.I): raise Wrong(f"FAITH can't tell from {q(short(x.t))} whether care ended on {nice(d)}. Date the line the day it ended, and leave it out if it hasn't")
            out["after-discharge"].append(dict(mine, discharged=d, watch_ends=(date.fromisoformat(d) + timedelta(days=31)).isoformat(), follow_up_call=None, unplanned_hospital_stay=None, home_at_31_days=None)); tell(r, f"{'She' if sex == 'F' else 'He'} left the agency's care that day", [q(short(words))] if words.strip() else [])
        else:
            day = say.page_day(words, name, d); sign = say.signed_page(words, d); out["documents"].append(dict(mine, doc_id=n("D"), kind=name, dated=day, known_at=at(r), author="Norma Eversole", signed_at=sign, text=words)); tell(r, f"A page in the chart: {name}" + (f", dated {nice(day)}" if day != d else "") + (", not signed" if not sign else f", signed {nice(sign)}" if sign != d else ""), (), ["Nothing is written on it" if not words.strip() else ""])
    sex = say.she_or_he(story)
    for r in recs:
        with here(r[0], r[2]): take(r)
    began = came or first; begun = at(began, "11:00"); soc = next((v for v in made if v["visit_type"] == "SOC" and v["status"] == "done"), None); took, no = days_.get("accepted"), days_.get("declined"); went = next((v for v in made if v["visit_type"] == "NOT_ADMITTED" and v["status"] == "done"), None)
    if no and any(v["status"] != "scheduled" for v in made): raise Wrong(f"The referral was turned down on {nice(no)}, and the case has a visit. Keep the one that's true")
    decided = f"{no or took}T13:00" if no or took else "2099-01-01T00:00" if not made and (stage == "Referral" or days_.get("waiting")) else f"{begun[:10]}T{min('23:58', begun[11:])}"
    if not asked:
        page = next((x for x in out["documents"] if "order" in x["kind"].lower()), None); asked = [x["discipline"] for s in packet.read(page["text"], "Home health referral order")["services"] for x in [s]] if page else None
    asked = asked or list(dict.fromkeys([f["discipline"] for o in out["orders"] for f in o["frequencies"] or []] or [v["discipline"] for v in made])) or ["SN"]
    out["referrals"].append(dict(mine, referral_id=f"RFL-{pid}", branch="North", office_id="REF-01", ordering_practitioner="DOC-001", following_practitioner="DOC-001", received_at=begun, reason=days_.get("reason") or story[:160], disciplines=asked, ordered_start=days_.get("ordered_start"), home_on=days_.get("home_on"), payer_id=pay, decision="Declined" if no else "Accepted, not admitted" if went and not soc else "Accepted", decided_at=decided, decided_by=staff.one("Intake nurse")["staff_id"], decline_reason=came[3][:160] if no else "", first_visit=(soc or went or {}).get("date"), rep="EMP-130"))
    zero = date.fromisoformat(soc["date"]) if soc else None
    for v in made: v["day"] = (date.fromisoformat(v["date"]) - zero).days + 1 if zero else 1
    for x in out["admission-notices"]: x["start_of_care"] = soc["date"] if soc else began[0]
    for c in out["claims"]: on_it = [v for v in made if v["status"] == "done" and c["from"] <= v["date"] <= c["to"]]; c.update(visit_ids=[v["visit_id"] for v in on_it], visits={d: sum(v["discipline"] == d for v in on_it) for d in dict.fromkeys(v["discipline"] for v in on_it)})
    # What a writer isn't asked about is taken as done, and README.md says so: coverage was checked and is active, and each assessment went to Medicare and was accepted the next day
    if not out["eligibility-checks"]: out["eligibility-checks"].append(dict(mine, payer_id=pay, checked_at=begun, active=True, other_agency_open=False, hospice=False, why="Referral"))
    for a in out["assessments"]: a.update(sent_to_medicare=(date.fromisoformat(a["completed"]) + timedelta(days=1)).isoformat(), medicare_reply="Accepted")
    out["visits"] = made; out["patients"].append(dict(mine, first="Exam", last=pid.replace("EXAM-", "Case "), sex=sex, birth_date=born, age=age, branch="North", address="1 Example Row, Pinfield, Marlow (made up)", phone="555-0100", phone_kind="Home", texting="No", language="English", needs_interpreter=False,
        lives="alone" if alone(story) else "", helper="", payer_id=pay, member_number="MADEUP", second_payer="", home_hazards="", advance_directive="", allergies="", status="Declined at referral" if no else "Not admitted after the first visit" if went and not soc else "Discharged" if out["after-discharge"] else "On service"))
    if row.get("source_events"): sources.enrich(out, row["source_events"])
    return out
PAGES = ["Hospital discharge summary", "Hospital medicine list", "Office medicine list", "Office problem list", "Home health referral order", "Referral cover sheet", "Visit note from the ordering office", "Hospital doctor note", "Discharge summary", "Patient instructions", "Notice that care is ending", "Transfer summary", "Coordination note", "Answer from the office", "Statement about an unsigned note"]

def heard(row, staff):
    """How FAITH took the case, in plain words: [(day, time, sentence)]. The first is the patient. A writer or the founder reads it before the exam runs."""
    out = []; ch = chart(row, staff, out); p = ch["patients"][0]; stage = the_stage(row["visit_type_or_stage"]); she = "She" if p["sex"] == "F" else "He"
    return [("", "", f"{she}'s {p['age']} years old{' and lives alone' if p['lives'] else ''}. {PAYER[p['payer_id']]} pays. FAITH looks at the end of {W.nice_day(a_day(row['as_of']))}, and the case is about {'a ' if stage in STAGES else 'this visit: '}{W.VISIT.get(stage, stage).lower()}"), *out]
def parts(row, staff):
    """Every part of one case with the moment it's known: [(known_at, number, source, key, patient, branch, body)], in the shape the engine reads."""
    ch = chart(row, staff); place = {"patients": "patients/north-", "documents": "patients/north-", "visits": "patients/north-", "visit-entries": "patients/north-", "assessments": "patients/north-", "orders": "patients/north-"}
    def get(name):
        f = name.split("/")[1].rsplit(".", 1)[0]; f = f[6:] if f.startswith("north-") else f
        return ch.get(f, []) if name.startswith(("operations/", "patients/north-")) else []
    ctx = timing.Context(get); out = []
    for src, rows in ch.items():
        for i, r in enumerate(rows, 1):
            told = [(timing.end(r["asked"]), {k: v for k, v in r.items() if k != "made_up"})] if src == "authorizations" and not r["answered"] else timing.parts(place.get(src, "operations/") + src + ".jsonl", r, ctx)          # one the plan hasn't answered has only the day it was asked
            key = r[loader.KEYS[src]] if src in loader.KEYS else f"{src}-{r['patient_id']}-{i:03d}"
            for when, body in told:
                if src == "visits" and "end" in body and r.get("source_ids"): body["source_ids"] = r["source_ids"]
                if src == "after-discharge" and "discharged" in body and r.get("discharge_recorded_at"):
                    when = timing.end(r["discharge_recorded_at"])
                out.append((when, src, key, r["patient_id"], "North", body))
            if src == "after-discharge":
                for at, patch in sources.discharge_updates(r, row.get("source_events") or []):
                    out.append((timing.end(at), src, key, r["patient_id"], "North", patch))
            if src in ("patients", "denials"):
                changes = sources.allergy_updates(ch["documents"]) if src == "patients" else sources.denial_changes(ch, r)
                for at, patch in changes:
                    out.append((timing.end(at), src, key, r["patient_id"], "North", patch))
    return out
def agency_parts(staff):
    out = []; keep = {"staff", "practitioners", "referral-offices", "payers", "branches", "credentials"}
    for f in sorted(keep):
        for i, r in enumerate(staff.get(f"agency/{f}.csv"), 1):
            r = {k: v for k, v in r.items() if k != "made_up"}
            if f == "credentials": r.update(expires="2099-12-31", last_checked="2020-01-01", result="Clear")
            out.append((timing.ALWAYS, f, r[loader.KEYS[f]] if f in loader.KEYS else f"{f}-{i:05d}", None, r.get("branch") or None, r))
    return out
