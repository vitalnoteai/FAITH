"""The outside exam, once for each release (HH-714): cases from nurses, therapists, coders and billers who didn't build FAITH.

    python3 -m exam check   FILE.csv          reads the cases and says what's wrong with any of them. Keeps nothing
    python3 -m exam read    FILE.csv          says back, in plain words, how FAITH takes every line of every case. Keeps nothing
    python3 -m exam take    NAME FILE.csv     keeps the cases, with the answers in their own locked file
    python3 -m exam run     NAME              FAITH works every case and what it says is sealed. If it was cut short, the same command works them again
    python3 -m exam open    NAME              opens the answers, once, beside what FAITH said
    python3 -m exam finish  NAME              counts what people decided, and puts the result on file

The order can't be changed. FAITH's answers are sealed before anyone sees the writers', and after that the cases can't be run again, under this name or another one.
Plain code compares yes with no. Whether FAITH's line and the writer's sentence are the same problem takes a person, so until somebody
says so a planted problem counts as missed and a flag on a clean case counts as false.

Cases are kept in FAITH's own folder outside the repository (settings.HOME/exam), because this repository is public and a case that has been read by whoever builds FAITH isn't an outside case any more.
results.csv is in the repository. It gets a line when FAITH's answers are sealed, one when the writers' are opened and one when the exam is finished, so an exam that was opened and dropped still shows. Each line holds marks of what was sealed,
and a file that was changed afterward doesn't match them. A step has happened once its line is on file and not before, so a step that was cut short is done again with the same command and never gets a second line."""
import contextlib, csv, fcntl, hashlib, io, json, os, re, subprocess, tempfile, time
from collections import Counter
from datetime import datetime, timezone
from . import cases
from .cases import Wrong

NEED, CLEAN = 100, 6          # HH-714 and the exam's own rules: at least 100 cases, and about 6 in 10 with nothing wrong
RESULTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.csv"); PRACTICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "practice-cases.csv")
FIELDS = ["at", "state", "name", "for", "cases", "licenses", "build", "cases_mark", "said_mark", "answers_mark", "something_wrong", "caught", "missed", "nothing_wrong", "left_alone", "flag_was_true", "couldnt_work_out", "false_alarms", "unsafe_missed", "unsafe_looked_at", "counts_for_a_release", "why_not"]
SEALED, OPENED, FINISHED = "Sealed", "Opened", "Finished"; TAKING, CUT, READING = "Taking cases", "Cut short", "Being read"          # the first three are lines in results.csv, and the others are where an exam is between them
LATE = {"first-visit", "resumption", "transfer-record", "recertification", "discharge-summary", "notice-of-admission", "therapy-reassessment", "aide-supervision-skilled", "aide-supervision-unskilled", "order-late"}          # a date a rule sets, so doing it late is worth saying after it's done
SAME = {"first-visit": "first_visit_late", "visits": "ordered_visit_not_made", "missed-visit-note": "ordered_visit_not_made"}          # a date and a flag that say one thing

def home():
    from faith import settings
    return os.path.join(settings.HOME, "exam")
def folder(name):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,40}", name or ""): raise Wrong("An exam's name is lowercase letters, numbers and dashes")
    return os.path.join(home(), name)
@contextlib.contextmanager
def saving(what, then=""):
    """A disk that's full, a folder that's gone or a file nobody may write is said in plain words, on the page and at the command line."""
    try: yield
    except OSError as e: raise Wrong(f"FAITH couldn't save {what}: {(e.strerror or 'something went wrong').lower()}{then}")
def locked(fd, wait, busy):
    end = time.monotonic() + wait
    while True:
        try: return fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            if time.monotonic() >= end: raise Wrong(busy)
            time.sleep(0.05)
@contextlib.contextmanager
def held(name, wait=20, busy="Somebody else is doing something with this exam. Try again in a minute"):
    """One change at a time to an exam, whoever is asking and from whichever window. The second one waits, and then sees what the first one did."""
    with saving("anything in the exam's folder"): os.makedirs(home(), mode=0o700, exist_ok=True); fd = os.open(os.path.join(home(), f".{name}.lock"), os.O_RDWR | os.O_CREAT, 0o600)
    try: locked(fd, wait, busy); yield
    finally: os.close(fd)
def put(path, data):
    """The whole file or none of it: written beside the old one and then moved into its place."""
    new = None
    with saving(os.path.basename(path)):
        try:
            os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True); fd, new = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".new-")
            with os.fdopen(fd, "w", encoding="utf-8") as h: json.dump(data, h, indent=1, default=str); h.flush(); os.fsync(h.fileno())
            os.replace(new, path); new = None
        finally: new and os.path.exists(new) and os.remove(new)
def said_(x): return isinstance(x, dict) and all(isinstance(x.get(k), y) for k, y in (("at", str), ("build", str), ("says", list), ("asked", str), ("answered", dict))) and all(isinstance(y, dict) and {"case_id", "says", "couldnt"} <= set(y) for y in x["says"])
SHAPE = dict(questions=lambda x: isinstance(x, list) and x and all(isinstance(y, dict) and all(isinstance(y.get(c), str) for c in cases.ASKED) for y in x), answers=lambda x: isinstance(x, dict) and all(isinstance(y, dict) and all(isinstance(y.get(c), str) for c in cases.ANSWERED) for y in x.values()), said=said_, about=lambda x: isinstance(x, dict) and all(isinstance(x.get(k), str) for k in ("name", "what_for", "taken")), decided=lambda x: isinstance(x, dict) and all(isinstance(y, dict) for y in x.values()))
HELP = {"about.json": "It only says what the exam is for, so nothing else changes", "opened.json": "The line in results.csv says the answers are open, so nothing else changes. Open the answers again to put it back", "result.json": "The counts are in results.csv, so nothing is lost. Finish the exam again to put it back",
    "decided.json": "It holds what people decided. Put back a good copy, or take it away and decide each case again", "used.json": "It says which cases FAITH has already worked. Put back a good copy of it"}
def help_(name): return HELP.get(name, "Put back a good copy of it")
def read(path):
    """What a file holds, or None when there isn't one. Half a file, or a whole one with something else in it, is never taken for the exam's own."""
    name = os.path.basename(path); lost = Wrong(f"One of the exam's files can't be read: {name}. It was cut short or changed outside FAITH. {help_(name)}")
    try:
        with open(path, encoding="utf-8") as h: x = json.load(h)
    except FileNotFoundError: return None
    except (ValueError, RecursionError): raise lost
    except OSError as e: raise Wrong(f"One of the exam's files can't be opened: {name}, {(e.strerror or '').lower()}")
    if not SHAPE.get(name.removesuffix(".json"), lambda x: isinstance(x, dict))(x): raise lost
    return x
def got(name, what): return read(os.path.join(folder(name), what + ".json"))
def there(name, what): return os.path.lexists(os.path.join(folder(name), what + ".json"))          # even when it can't be read
def need(name, what):
    x = got(name, what)
    if x is None: raise Wrong(f"One of the exam's files is missing: {what}.json. {help_(what + '.json')}")
    return x
def about(name):
    """What an exam is called, what it's for and when its last case came in. None of it is scored, so a missing or half-written about.json stops nothing. The page says it's gone, and what the exam is for comes from its line on file."""
    try: return need(name, "about")
    except Wrong as e: lost = str(e)
    try: line = next(iter(on_file(name)), {})
    except Wrong: line = {}
    return dict(name=name, what_for=line.get("for") or "A release", taken="", lost=lost)
def seal(x): return hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()
def mark(r): return hashlib.sha256(re.sub(r"\W+", "", r["patient_story"] + r["records"]).lower().encode()).hexdigest()          # the patient and the records, whatever number, day, spacing or capitals they come in with
def practice():
    with open(PRACTICE, "rb") as h: return {mark(r): r["case_id"] for r in cases.sheet(h.read())[1]}
def now(): return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
def build():
    """Which build answered: the commit, and FAITH's own mark for its rules and code."""
    from faith import engine
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    try: at = subprocess.run(["git", "-C", root, "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError): at = ""
    return f"{at} {engine.version()}".strip()
MARK = re.compile(r"[0-9a-f]{64}"); COUNTS = ["cases", "something_wrong", "caught", "missed", "nothing_wrong", "left_alone", "flag_was_true", "couldnt_work_out", "false_alarms", "unsafe_missed", "unsafe_looked_at"]
WANTS = {SEALED: (["cases_mark", "said_mark"], ["cases"]), OPENED: (["answers_mark"], ["cases"]), FINISHED: ([], COUNTS)}          # what each kind of line can't be without: its marks, and its counts
def lines_():
    """Every line of results.csv, and nothing guessed. It's a file people open in a spreadsheet and merge by hand, so a mark at the front, a missing last line end and Windows letters are fine.
    Anything else stops here with the line to fix, because an exam that quietly dropped off this file would look like it never happened."""
    bad = lambda n, why: Wrong(f"exam/results.csv can't be read. Line {n} {why}. Fix that line or put back a good copy. No exam can go on until then")
    try:
        with open(RESULTS, "rb") as h: data = h.read()
    except FileNotFoundError: return []
    except OSError as e: raise Wrong(f"exam/results.csv can't be opened: {(e.strerror or '').lower()}. No exam can go on until it can be")
    try: text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        try: text = data.decode("cp1252")
        except UnicodeDecodeError as e: raise bad(data[:e.start].count(b"\n") + 1, "has a letter FAITH can't read. Save the file as CSV UTF-8")
    for i, l in enumerate(text.splitlines(), 1):
        if re.match(r"<{7}|={7}|>{7}|\|{7}", l): raise bad(i, "is a mark git left when two copies were put together. Keep every exam's lines and take the marks out")
    out, at, head = [], 0, None; r = csv.reader(io.StringIO(text, newline=""), strict=True)
    while True:
        try: x = next(r)
        except StopIteration: break
        except csv.Error: raise bad(at + 1, "has a quote mark that doesn't close, or a letter that isn't one")
        i, at = at + 1, r.line_num; x = [v.strip() for v in x]
        if not any(x): continue
        while len(x) > len(FIELDS) and not x[-1]: x.pop()          # a spreadsheet leaves empty boxes at the end, or takes them off
        if head is None:
            head = x
            if x != FIELDS: raise bad(i, "should be the names of the columns, in order" + (", with commas between them and not semicolons" if ";" in x[0] else ""))
            continue
        x += [""] * (len(FIELDS) - len(x)); y = dict(zip(FIELDS, x))
        if len(x) > len(FIELDS): raise bad(i, "has more boxes than there are columns, so two lines may have run together")
        if y["state"] not in WANTS or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,40}", y["name"]) or not y["at"]: raise bad(i, "doesn't say which exam it is or what happened to it")
        marks, counts = WANTS[y["state"]]
        if any(not MARK.fullmatch(y[c]) for c in marks) or any(not re.fullmatch(r"\d{1,6}", y[c], re.A) for c in counts) or y["state"] == FINISHED and y["counts_for_a_release"] not in ("yes", "no"): raise bad(i, "was cut short, or something in it was changed")
        if y not in out: out.append(y)
    return out
def on_file(name=None, state=None):
    """The lines in results.csv, oldest first."""
    return [r for r in lines_() if (name is None or r["name"] == name) and (state is None or r["state"] == state)]
def trouble():
    """What's wrong with results.csv, or nothing."""
    try: lines_(); return ""
    except Wrong as e: return str(e)
def file(**r):
    """One more line on file. The whole file is written beside the old one and moved into its place, so nobody ever finds half a line, and a last line with no line end can't run into this one.
    The lock is on the folder results.csv is in, because two copies of FAITH can keep their exams in two places and still share this one file."""
    from faith.leave import plain
    with saving("exam/results.csv", ". Nothing went on file. Do this step again when it's fixed"):
        fd = os.open(os.path.dirname(RESULTS) or ".", os.O_RDONLY); new = RESULTS + ".new"
        try:
            locked(fd, 20, "Another exam is going on file. Try again in a minute"); l = lines_()
            if any((x["name"], x["state"]) == (r["name"], r["state"]) for x in l): raise Wrong("Another exam with this name went on file while this one was working. Its line stays, and this one needs another name")
            mode = os.stat(RESULTS).st_mode & 0o777 if os.path.exists(RESULTS) else 0o644
            with open(new, "w", encoding="utf-8", newline="") as h: w = csv.DictWriter(h, FIELDS); w.writeheader(); w.writerows(l); w.writerow({k: plain(v) for k, v in r.items()}); h.flush(); os.fsync(h.fileno())
            os.chmod(new, mode); os.replace(new, RESULTS); os.fsync(fd)
        finally: os.path.exists(new) and os.remove(new); os.close(fd)
def was_opened(name): return bool(on_file(name, OPENED)) or any(there(name, x) for x in ("opened", "decided", "result"))          # a mark that can't be read still says somebody opened them
def stands(name):
    """Where an exam is, by the file and by its folder. Taking its files away doesn't take it back a step. Cut short: FAITH worked the cases and its line never got on file."""
    s = {r["state"] for r in on_file(name)}
    return FINISHED if FINISHED in s else READING if was_opened(name) else SEALED if SEALED in s else CUT if there(name, "said") else TAKING

def gaps(name):
    """One plain sentence for each of an exam's files that's missing or can't be read, for the stage it's at. The page shows them and still opens."""
    try: s = stands(name)
    except Wrong: s = ""
    out = []; past = [CUT, SEALED, READING, FINISHED]
    for what, from_ in (("about", TAKING), ("questions", TAKING), ("answers", TAKING), ("said", CUT), ("opened", READING), ("decided", READING), ("result", FINISHED)):
        try: (need if from_ == TAKING or s in past[past.index(from_):] and what != "decided" else got)(name, what)
        except Wrong as e: out.append(str(e))
    return out

def tidy_yes(v): return {"yes": True, "y": True, "true": True, "no": False, "n": False, "false": False}.get(re.split(r"[\s,.;:]", v.strip().lower())[0] if v.strip() else "")
def mix(clean, n): return 5 <= 10 * clean / n <= 7

def check(data, staff=None, have=()):
    """Reads a file. Gives back (cases, [(case, what's wrong)], notes). A case is kept only when every line of it can be read. have: the numbers already in the exam, which can come again with only an answer."""
    names, rows = cases.sheet(data); staff = staff or cases.Staff(); bad, fine, seen = [], [], Counter(r.get("case_id", "").upper() for r in rows); same, old = {}, practice()
    gone = [c for c in cases.COLUMNS if c not in names]
    if gone: return [], [("The file", "These columns are missing: " + ", ".join(gone))], []
    if not rows: return [], [("The file", "There are no cases in it")], []
    for i, x in enumerate(rows, 2):
        r = {c: x.get(c, "") for c in cases.COLUMNS}; r["case_id"] = r["case_id"].upper(); who = r["case_id"] or f"Line {i}"
        try:
            if x.get("_ate"): raise Wrong(f"{x['_ate']} is inside this one. A quote mark opens here and never closes. Open the file in a spreadsheet and save it as CSV again")
            if x.get("_extra"): raise Wrong("It has more boxes than the form has columns, so something in it has moved over. A comma may be outside its quote marks")
            if not re.fullmatch(r"(EXAM|PRACTICE)-[1-9]\d{0,3}", r["case_id"], re.A): raise Wrong("The case number has to be EXAM- and a number")
            if seen[r["case_id"]] > 1: raise Wrong("Two cases have this number")
            hit = next((l for l in cases.LICENSES if l.lower() == r["written_by_license"].lower()), None); r["_only"] = not r["patient_story"] and not r["records"]
            if not hit and not (r["_only"] and not r["written_by_license"]): raise Wrong("Say which license the writer holds, and no name: " + ", ".join(cases.LICENSES))
            r["written_by_license"] = hit or ""; yes = tidy_yes(r["is_something_wrong"]); r["_answered"] = yes is not None; part = [c.replace("_", " ") for c in cases.ANSWERED if r[c]]
            if r["is_something_wrong"] and yes is None: raise Wrong("Is something wrong has to be yes or no")
            if part and yes is None: raise Wrong(f"It has part of an answer ({part[0]}) and doesn't say yes or no to is something wrong")
            if yes and not r["what_is_wrong"]: raise Wrong("It says something is wrong and doesn't say what")
            if yes and tidy_yes(r["would_missing_it_be_unsafe"]) is None: raise Wrong("Say whether missing it would be unsafe. Begin with yes or no")
            if yes is False and r["what_is_wrong"]: raise Wrong("It says nothing is wrong, and then says what's wrong. It can only be one of them")
            if r["_only"] and yes is not None:
                if r["case_id"] not in have: raise Wrong("It's an answer with no case. Take it into the exam that has the case")
                fine.append(r); continue
            empty = [c.replace("_", " ") for c in ("patient_story", "records", "as_of", "visit_type_or_stage") if not r[c]]
            if empty: raise Wrong("It's missing " + ", ".join(empty))
            m = mark(r); outside = r["case_id"].startswith("EXAM")
            if outside and m in old: raise Wrong(f"It's the practice case {old[m]} with another number. The people who built FAITH wrote that one")
            if m in same: raise Wrong(f"It's the same patient and records as {same[m]}")
            same[m] = r["case_id"]; cases.parts(r, staff); fine.append(r)
        except Wrong as e: bad.append((who, str(e)))
        except Exception: bad.append((who, "FAITH can't work with this case, and that's FAITH's fault and not the writer's. Send it to the people who build FAITH"))
    return fine, bad, notes(fine)
def notes(l):
    """What to know about a set of cases before the exam runs. It never says how many are clean when there are few enough to guess which."""
    n = len(l); have = [r for r in l if r["_answered"]]; clean = sum(tidy_yes(r["is_something_wrong"]) is False for r in have); out = []
    if n < NEED: out.append(f"{n} of the {NEED} cases a release needs")
    if len(have) == n >= 20 and not mix(clean, n): out.append(f"{'More than 7' if 10 * clean > 7 * n else 'Fewer than 5'} in 10 have nothing wrong. About {CLEAN} in 10 is right, and a release needs that")
    if len(have) < n: out.append(f"{n - len(have)} came without an answer. Take those in before the answers are opened")
    if any(r["case_id"].startswith("PRACTICE") for r in l): out.append("Practice cases never count for a release")
    if any((m := re.match(r"\W*(\d\d?)/(\d\d?)/\d", x)) and m[1] != m[2] and int(m[2]) <= 12 for r in l for x in r["records"].split("\n")): out.append("Some days are written like 02/06/2026. FAITH takes the month first, so that's February 6")
    return out

def take(name, data, what_for=""):
    """Keeps a file's cases. Questions and answers go into two files, so nothing that runs FAITH ever holds an answer. A file with only answers can come later, until the answers are opened."""
    at = folder(name)
    with held(name, 3, "FAITH is working these cases right now, or somebody else is taking some in. Try again when that's done"):
        s = stands(name); said = s != TAKING
        if s in (READING, FINISHED): raise Wrong("The answers to these cases have been opened. New ones go in a new exam" if there(name, "questions") else "An exam with this name is already on file. Pick another name")
        if said and not os.path.isdir(at): raise Wrong("An exam with this name is already on file. Pick another name")
        q = {r["case_id"]: r for r in (need if there(name, "about") or said else got)(name, "questions") or []}; a = (need if q else got)(name, "answers") or {}; marks = {mark(r): k for k, r in q.items()}          # the answers are saved first and the questions after, so only somebody's hand can take one away and leave the other
        fine, bad, _ = check(data, have=q); used = read(os.path.join(home(), "used.json")) or {}; new = 0
        for r in fine:
            k = r["case_id"]
            try:
                if not r["_only"]:
                    x = {c: r[c] for c in cases.ASKED}
                    if k in q and q[k] != x: raise Wrong("There's already a case with this number in this exam, and its words are different. Give this one another number")
                    if k not in q:
                        if said: raise Wrong("FAITH has already worked these cases. New ones go in a new exam")
                        if marks.get(m := mark(r), k) != k: raise Wrong(f"It's the same patient and records as {marks[m]}, which is already in this exam")
                        if (u := used.get(m)) and u != name: raise Wrong(f"FAITH already worked this patient and these records in the exam called {u}. A case is used once")
                        q[k] = x; marks[m] = k; new += 1
                if r["_answered"]:
                    y = {c: r[c] for c in cases.ANSWERED}
                    if k in a and a[k] != y: raise Wrong("This case already has an answer, and this one is different. The first one stays")
                    new += k not in a; a[k] = y
            except Wrong as e: bad.append((k, str(e)))
        if bad: return fine, bad, []
        if said and not new: raise Wrong("FAITH has already worked these cases. New ones go in a new exam")
        was = about(name); put(os.path.join(at, "answers.json"), a); put(os.path.join(at, "questions.json"), sorted(q.values(), key=lambda r: (r["case_id"][:4], int(r["case_id"].split("-")[1]))))
        put(os.path.join(at, "about.json"), dict(name=name, what_for=what_for or was["what_for"], taken=now()))
        return fine, bad, notes([dict(r, **a.get(k, {c: "" for c in cases.ANSWERED}), _answered=k in a) for k, r in q.items()])

def says(p, ag, stage=""):
    """What FAITH would tell somebody about this patient today: every open flag, every date that was missed, every claim that has to wait and, while it's still a referral, every question about it.
    Each one is a line of its own, the way staff would see it. Three short weeks are three lines, and a person has to say something about each."""
    m, out, flagged = p.made, [], set()
    from faith.engine.lines import CLOSES
    def name(w):
        if isinstance(w, dict): return w.get("role") or w.get("name") or ""
        if isinstance(w, list): return ", ".join(name(x) for x in w)
        return str(w or "")

    def add(kind, what, who, closes, since, due=None, records=()):
        if not what: return
        sources = []
        for src, key in records:
            rec = p.get(src, key)
            # The generated record key contains the case number. Keep the within-chart
            # reference stable if an otherwise identical case is assigned a new number.
            local = str(key).replace(p.id + "-", "")
            for ident in (rec and rec.get("source_ids")) or [f"{src}/{local}"]:
                if ident and ident not in sources: sources.append(ident)
        item = dict(kind=kind, what=what, who=name(who), closes=closes or "", since=str(since or "")[:10])
        if due: item["due"] = str(due)
        if sources: item["sources"] = sources
        if item not in out: out.append(item)

    # These are the same tasks used by the agency desks. Never use the writer's answers.
    for r in m["concern"]:
        b = r.body.get("chart_alert")
        if b and r.body["state"] != "closed":
            add(b["kind"], b["sentence"], b["owner"], b["closes"], b["at"], b["due"], [("documents", b["document"])])
    for r in m["plan-answer"]:
        b = r.body
        if b["pays"] != "first" or b["state"] not in ("ask now", "waiting for an answer", "approval ran out", "visits past approval"): continue
        w = b.get("waiting") or {}
        docs = [("documents", w["document"])] if w.get("document") else []
        for auth in (b.get("auth_id"), w.get("auth_id")):
            if auth: docs.append(("authorizations", auth))
        deadlines = [str(d) for d in (w.get("before_visit"), w.get("due"), b.get("ask_by")) if d]
        add("authorization", b["next"], b["who"], "Written approval covering the visit or a documented decision on the request",
            w.get("reported") or w.get("asked") or b.get("ask_by") or p.today,
            min(deadlines, key=lambda d: d + "T23:59" if len(d) == 10 else d, default=None), docs)
    for r in m["denial-line"]:
        b = r.body
        if b["state"] in ("won", "over", "let stand"): continue
        filed = b["appealed"]
        step = "Track the filed appeal" if filed else "Review the denial and record the next step"
        due = b.get("appeal_due") if not filed else None
        if due: step += f". Appeal deadline {due}"
        add("denial", f"Claim denied for {b['reason']}. {step}.", b["owner"],
            "The payer's decision or a documented decision to let the denial stand", b["denied"], due, [("denials", r.key)])
    for r in m["need-line"]:
        b = r.body
        if b["kind"] not in ("booking", "note") or b["state"] == "done": continue
        due = b["by_when"]["at"]
        if b["kind"] == "note" and (not due or str(due)[:10] > str(p.today)): continue
        add("booking" if b["kind"] == "booking" else "unsigned-note",
            f"{b['what']}. {b['why']}", b["from_whom"], b["closed_by"]["needs"], b.get("opened_at") or due, due,
            [b["record"]] if b.get("record") else [])
    for k, rows in m.items():
        if not k.startswith("mismatch-"): continue
        for r in rows:
            b = r.body
            if b["state"] != "open": continue
            flagged.add(b.get("check"))
            docs = [("documents", x["doc_id"]) for x in b.get("pages") or [] if x.get("doc_id")]
            add(b["flag"], b["sentence"], b.get("who") or b.get("person"), b.get("closes_with"), b.get("opened_at"), b.get("due"), docs)
    for r in m["clock"]:
        b = r.body
        if SAME.get(b["limit"] or b["name"].split(",")[0].split(" ")[-1]) in {x["kind"] for x in out}: continue
        reminder = b["limit"] in ("order-reminder-1", "order-reminder-2")
        if reminder and b["state"] in ("due soon", "overdue") and b.get("due") and b["due"][:10] <= str(p.today):
            add(b["limit"], b["name"] + ". Follow up with the signing office.", b["who"],
                "Record the reminder or receive the signed order", b["due"], b["due"], b["based_on"])
        elif b["state"] == "overdue" or b["state"] == "done late" and b["limit"] in LATE:
            what = f"{b['name']}: " + (f"was due {b['due'][:10]}" + (f", {b['late_by']} late" if b.get("late_by") else "") if b.get("due") else b.get("why", "")) + (f". {b['why']}" if b.get("why") else "")
            add(b["limit"] or b["name"], what, b.get("who") or b.get("owner"), CLOSES.get(b["limit"]) or b.get("settles"),
                b.get("due"), b.get("due"), b.get("based_on") or [])
    for r in m["referral-check"] if stage.lower() == "referral" else ():
        b = r.body
        if b["result"] != "met" and b.get("missing") and not any(c and b["check_id"].endswith("-" + c) for c in flagged): add("referral-check:" + b["question"], f"{b['question']}: " + "; ".join(b["missing"]), name(b.get("goes_to")), None, b.get("opened_at"))
    for r in m["claim-check"]:
        for x in r.body["checks"]:
            if x["state"] in ("missing", "can't tell") and not (x["id"] == "diagnosis" and "diagnosis_not_in_doctors_record" in {y["kind"] for y in out}):
                add("claim-check:" + x["id"], f"{x['name']}: {x['says']}", x.get("who"), x.get("what"), x.get("since"),
                    records=[x["record"]] if x.get("record") else [])
    return out

def answer(rows, staff=None):
    """FAITH works each case alone, in memory, with the clock on the day the writer named. Nothing is saved to any agency and no other case is in the room."""
    from faith import engine
    from faith.rules import library
    staff = staff or cases.Staff(); lib = library.starting(); base = cases.agency_parts(staff); out = []
    for r in rows:
        at = datetime.fromisoformat(cases.a_day(r["as_of"]) + "T23:59"); l = sorted([*base, *cases.parts(r, staff)], key=lambda x: x[0]); ag = engine.build([(w, i, s, k, p, b, body) for i, (w, s, k, p, b, body) in enumerate(l, 1)], at, lib); engine.work(ag); p = ag.patients[r["case_id"]]
        out.append(dict(case_id=r["case_id"], as_of=at.date().isoformat(), says=says(p, ag, cases.the_stage(r["visit_type_or_stage"])), couldnt=sorted(p.bad)))
    return out

def run(name):
    """FAITH's turn. One run for these cases, ever: the lock keeps a second one out, the cases are marked as used before the work starts, and what FAITH said is sealed once its line is on file.
    If that line never got there, because the machine stopped or results.csv couldn't be written, the same command works the cases again. It doesn't file the said.json it finds: with no line on file nothing vouches for it, so it could be half of one
    or one somebody changed. Working them again gives nothing away, because the writers' answers are still shut. Once those have been opened, by the file or by any mark in the folder, it's never again."""
    at = folder(name)
    with held(name, 0, "FAITH is working these cases already. Wait for it to finish"):
        if was_opened(name): raise Wrong("The answers have been opened, so these cases can't be run again. They're practice now")
        if on_file(name, SEALED): raise Wrong("FAITH has already worked these cases, and what it said is sealed")
        q = (need if there(name, "about") or there(name, "said") else got)(name, "questions"); staff = cases.Staff()
        if not q: raise Wrong("There are no cases in this exam yet")
        a = need(name, "answers")
        for r in q:          # before anything is marked as used. A case that was taken in can stop being readable when FAITH's reading gets stricter
            try: cases.parts(r, staff)
            except Wrong as e: raise Wrong(f"{r['case_id']} can't be read any more. {e}. Nothing was run. Have the writer fix it and take every case into a new exam")
        with held("~used"):
            p = os.path.join(home(), "used.json"); used = read(p) or {}; mine = {mark(r): r["case_id"] for r in q}
            if again := [k for m, k in mine.items() if used.get(m, name) != name]: raise Wrong(f"FAITH already worked {len(again)} of these cases in another exam: {', '.join(again[:5])}")
            if any(r["cases_mark"] == seal(sorted(mine)) for r in on_file(state=SEALED)): raise Wrong("FAITH already worked these same cases in another exam")
            put(p, dict(used, **{m: name for m in mine}))
        said = answer(q, staff); s = dict(at=now(), build=build(), says=said, asked=seal(q), answered={k: seal(v) for k, v in a.items()}); put(os.path.join(at, "said.json"), s)
        file(at=s["at"], state=SEALED, name=name, **{"for": about(name)["what_for"]}, cases=len(q), licenses=writers(q), build=s["build"], cases_mark=seal(sorted(mine)), said_mark=seal(s)); return said
def writers(q): return "; ".join(f"{k} {v}" for k, v in sorted(Counter(r["written_by_license"] for r in q).items()))

def sound(name):
    """The sealed exam, if nothing in it was changed since: (what FAITH said, the questions, the answers). The marks to compare with are in results.csv, away from the files themselves."""
    line = on_file(name, SEALED); changed = Wrong("Something in this exam was changed after it was sealed, so it can't be scored")
    if not line: raise Wrong("FAITH worked these cases and its line never got on file, so nothing is sealed and the answers stay shut. Have FAITH work them again" if there(name, "said") else "FAITH hasn't worked these cases yet, so the answers stay shut")
    s, a, q = need(name, "said"), need(name, "answers"), need(name, "questions")
    if len(line) != 1 or seal(s) != line[0]["said_mark"] or seal(q) != s["asked"] or any(seal(a.get(k)) != m for k, m in s["answered"].items()): raise changed
    if (o := on_file(name, OPENED)) and o[0]["answers_mark"] != seal(a): raise changed
    if gone := [r["case_id"] for r in q if r["case_id"] not in a]: raise Wrong(f"{len(gone)} cases have no answer yet: {', '.join(gone[:5])}")
    return s, q, a
def whole(name, what):
    try: return bool(got(name, what))
    except Wrong: return False
def opened(name):
    """Opens the writers' answers, once, and says so on file. The line comes first, so nothing is ever open without one, and doing it again finishes it with no second line. An exam that's opened and then dropped can still be seen there."""
    with held(name):
        s, q, a = sound(name)
        if not on_file(name, OPENED): file(at=now(), state=OPENED, name=name, **{"for": on_file(name, SEALED)[0]["for"]}, cases=len(q), licenses=writers(q), build=s["build"], answers_mark=seal(a))
        if not whole(name, "opened"): put(os.path.join(folder(name), "opened.json"), dict(at=now()))
    return both(name)
def both(name):
    """The answers beside what FAITH said, once they've been opened."""
    s, q, a = sound(name)
    if not on_file(name, OPENED): raise Wrong("The answers haven't been opened, or their line never got on file. Open the answers")
    said, ruled = {x["case_id"]: x for x in s["says"]}, got(name, "decided") or {}
    return [dict(q=r, a=a[r["case_id"]], said=said[r["case_id"]], wrong=tidy_yes(a[r["case_id"]]["is_something_wrong"]), unsafe=bool(tidy_yes(a[r["case_id"]]["would_missing_it_be_unsafe"])), decided=ruled.get(r["case_id"], {})) for r in q]

def decide(name, case, by, same=None, real=(), looked=None):
    """What a person decided about one case. same: which of FAITH's lines is the writer's problem, or -1 for none. real: which of its other lines are true. looked: what they found about an unsafe miss."""
    with held(name):
        x = next((x for x in both(name) if x["q"]["case_id"] == case), None)
        if not x: raise Wrong("There's no case with that number")
        if stands(name) == FINISHED: raise Wrong("This exam is finished")
        if by not in cases.LICENSES: raise Wrong("Say which license the person who decided holds")
        n = len(x["said"]["says"]); d = got(name, "decided") or {}; was = d.get(case, {})
        if same is not None and not x["wrong"]: raise Wrong("The writer said nothing is wrong here, so no line can be the writer's problem. Tick the ones that are true")
        if same is not None and not -1 <= same < n or any(not 0 <= i < n for i in real): raise Wrong("That isn't one of the lines")
        d[case] = dict(was, by=by, at=now(), **({"same": same} if same is not None else {}), real=sorted(set(real)), **({"looked": looked.strip()[:2000]} if looked and looked.strip() else {})); put(os.path.join(folder(name), "decided.json"), d); return d[case]

def count(name):
    """What the decisions add up to. A case nobody has decided counts against FAITH, and so does a chart it couldn't work out.
    Left alone means FAITH said nothing. A clean case it flagged with something a person says is true isn't that, and isn't a false alarm either, so it's counted by itself."""
    l = both(name); t = Counter(cases=len(l)); unsafe, waiting = [], []
    for x in l:
        n = len(x["said"]["says"]); d = x["decided"]; same = d.get("same", -1) if x["wrong"] else -1; extra = [i for i in range(n) if i != same and i not in d.get("real", [])]; t["false"] += len(extra); lost = bool(x["said"]["couldnt"]); t["couldnt"] += lost
        if x["wrong"]:
            t["wrong"] += 1; t["caught" if same >= 0 else "missed"] += 1
            if n and "same" not in d: waiting.append(x["q"]["case_id"])
            if same < 0 and x["unsafe"]: unsafe.append(dict(case=x["q"]["case_id"], looked=d.get("looked")))
        else: t["clean"] += 1; t["alone"] += not n and not lost; t["true"] += bool(n) and not extra and not lost; n and not d and waiting.append(x["q"]["case_id"])
    return dict(t, unsafe=unsafe, waiting=waiting, practice=any(x["q"]["case_id"].startswith("PRACTICE") for x in l))

def finish(name):
    """The last line on file, with counts and no case. It counts for a release only with enough outside cases in the right mix, every one decided and every unsafe miss looked at by a person."""
    with held(name):
        if line := on_file(name, FINISHED):
            if whole(name, "result"): raise Wrong("This exam is finished")
            r = {k: int(v) if k in COUNTS else v for k, v in line[0].items()}; put(os.path.join(folder(name), "result.json"), r); return r          # its line got on file and the exam was cut short before its own mark
        c = count(name); not_yet = [u["case"] for u in c["unsafe"] if not u["looked"]]; clean = c.get("clean", 0)
        if c["waiting"]: raise Wrong(f"{len(c['waiting'])} cases still need a person to say whether FAITH's line is the same problem: {', '.join(c['waiting'][:5])}")
        if not_yet: raise Wrong(f"Somebody has to look at every unsafe miss first: {', '.join(not_yet[:5])}")
        s, q, a = sound(name); no = [w for w in (f"it has {c['cases']} cases and needs {NEED}" if c["cases"] < NEED else "", "practice cases are in it" if c["practice"] else "", f"{clean} of {c['cases']} have nothing wrong and about {CLEAN} in 10 is right" if not mix(clean, c["cases"]) else "") if w]
        r = dict(at=now(), state=FINISHED, name=name, **{"for": on_file(name, SEALED)[0]["for"]}, cases=c["cases"], licenses=writers(q), build=s["build"], something_wrong=c.get("wrong", 0), caught=c.get("caught", 0), missed=c.get("missed", 0), nothing_wrong=clean, left_alone=c.get("alone", 0), flag_was_true=c.get("true", 0), couldnt_work_out=c.get("couldnt", 0),
            false_alarms=c.get("false", 0), unsafe_missed=len(c["unsafe"]), unsafe_looked_at=len(c["unsafe"]), counts_for_a_release="no" if no else "yes", why_not="; ".join(no))
        file(**r); put(os.path.join(folder(name), "result.json"), r); return r
