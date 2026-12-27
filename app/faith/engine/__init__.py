"""Works out what every patient needs, what's late and what doesn't match, for the day the agency's clock shows.

It's plain code over the records. No AI runs here. Each part of the product adds its own workers:

    @works("need-line")                       one patient at a time
    def needs(p, ag):                         p is a Patient, ag is the Agency
        yield key, {"what": ...}              the body follows the shared record's fields when there is one

    @works_agency("branch-count")             the whole agency at once, after every patient is done
    def counts(ag, made):                     made["need-line"] is a list of Row(key, patient, branch, body)
        yield key, patient_or_None, branch_or_None, {...}

Results go to worked_out, where the database lets each person see only what their job allows. They're worked out again when the
clock moves or a record is added, and only for the patients the new records are about. A patient's worker never looks at another
patient, which is what makes that safe. Whole-agency counts wait until a page asks for them with ensure(s, whole=True)."""
import gc, functools, hashlib, importlib, itertools, json, os, time
from collections import defaultdict, namedtuple
from datetime import datetime, date, timedelta
from .. import db

MODULES = ["status", "needs", "windows", "payers", "referral", "own", "visits", "lines", "between", "claims", "messages", "partners", "paper", "measures", "stuck", "loop", "teams"]        # each step adds its own module here, in the order they run
ME = "FAITH-ENGINE"
Row = namedtuple("Row", "key patient branch body")
PATIENT, AGENCY, LOADED = [], [], []; TROUBLE = "not-worked-out"

def works(kind):
    def keep(f): PATIENT.append((kind, f)); return f
    return keep
def works_agency(kind):
    def keep(f): AGENCY.append((kind, f)); return f
    return keep

def load():
    if not LOADED:
        for m in MODULES: importlib.import_module(f"{__name__}.{m}")
        for l in (PATIENT, AGENCY): l.sort(key=lambda x: (getattr(x[1], "last", False), MODULES.index(x[1].__module__.rsplit(".", 1)[1]) if x[1].__module__.startswith(__name__ + ".") else 99))          # whatever was imported first, they run in the order above, and the ones that read all the others run last
        LOADED.extend(MODULES)

@functools.lru_cache
def version():
    """Changes when the code or the rule files change, so old results are never mistaken for new ones."""
    h = hashlib.sha256(); here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for d in ("engine", "reading", "rules", os.path.join("rules", "medicare")):
        for n in sorted(os.listdir(os.path.join(here, d))):
            if n.endswith((".py", ".csv", ".json", ".gz")): h.update(open(os.path.join(here, d, n), "rb").read())
    from . import flags          # a new scored run can make a kind of flag go quiet or come back (HH-671)
    if os.path.exists(flags.RESULTS): h.update(open(flags.RESULTS, "rb").read())
    return h.hexdigest()[:16]

class Rec:
    """One record as it was known on the day. body is every part laid over the last. parts keeps each one with its time."""
    __slots__ = ("source", "key", "parts", "_body", "patient", "branch")
    def __init__(self, source, key, patient, branch): self.source, self.key, self.patient, self.branch, self.parts, self._body = source, key, patient, branch, [], None
    @property
    def body(self):
        if self._body is None:
            self._body = {}
            for _, b in self.parts: self._body.update(b)
        return self._body
    def __getitem__(self, k): return self.body.get(k)
    def get(self, k, d=None): return self.body.get(k, d)
    @property
    def first_known(self): return self.parts[0][0]
    @property
    def last_known(self): return self.parts[-1][0]
    def known(self, field):
        """When this field first held what it holds now."""
        v, t = self.body.get(field), None
        for at, b in self.parts:
            if field in b: t = at if b[field] == v and (t is None or was != v) else t; was = b[field]
        return t
    def __repr__(self): return f"<{self.source} {self.key}>"

class Patient:
    def __init__(self, pid, now):
        self.id, self.now, self.today, self.branch = pid, now, now.date(), None
        self._by = defaultdict(dict); self.bad = []
    def add(self, source, key, branch, known_at, body):
        r = self._by[source].get(key)
        if r is None: r = self._by[source][key] = Rec(source, key, self.id, branch)
        r.parts.append((known_at, body)); self.branch = self.branch or branch
    def all(self, source): return list(self._by[source].values()) if source in self._by else []
    def one(self, source):
        r = self.all(source); return r[-1] if r else None
    def get(self, source, key): return self._by[source].get(key) if source in self._by else None
    @property
    def info(self): return self.one("patients")
    def name(self): i = self.info; return f"{i['first']} {i['last']}" if i else self.id

class Agency:
    """The records that aren't about one patient, the rule library, and the people."""
    def __init__(self, now, library, stopped=None):
        self.chart_stopped = stopped if stopped and stopped <= now else None          # when the chart last answered, while it isn't answering (HH-663)
        self.now, self.today, self.rules = now, now.date(), library
        self.loose = Patient(None, now); self.patients = {}; self.read = set()          # which kinds of record the workers looked at
    def all(self, source): self.read.add(source); return self.loose.all(source)
    def get(self, source, key): self.read.add(source); return self.loose.get(source, key)
    def name(self, staff_id):
        s = self.get("staff", staff_id); return f"{s['first']} {s['last']}" if s else (staff_id or "")

_kept = {}      # parts never change, so none is read from the database twice unless the clock went back: {(database, which making of it, epoch, when the chart stopped): (as of, highest part, {patient: [part]}, what workers read about the agency itself, how many were set aside)}

def _parts(c, at, now, aside):
    """Every part known by now, by patient, oldest first. None holds what isn't about a patient. The clock hides later ones, so it asks again for what a later clock uncovers."""
    seen, upto, keep, read, had = _kept.get(at, (datetime(1900, 1, 1), 0, {}, None, aside))
    if had != aside:          # a visit was really made here since, so what the made-up year said about it is out
        gone = {r["part_id"] for r in c.execute("select part_id from set_aside")}; keep = {p: [r for r in l if r[1] not in gone] for p, l in keep.items()}; _kept[at] = (seen, upto, keep, read, aside)
    new = c.execute("select part_id, source, record_key, patient_id, branch, known_at, body from part where (known_at > %s or part_id > %s) and source <> 'chart-activity' order by part_id", (seen, upto)).fetchall()
    if new or now > seen:
        more = defaultdict(list)
        for r in new: more[r["patient_id"]].append((r["known_at"], r["part_id"], r["source"], r["record_key"], r["patient_id"], r["branch"], r["body"]))
        keep = dict(keep)
        for pid, l in more.items():
            old = keep.get(pid, []); have = {r[1] for r in old}; keep[pid] = sorted(old + [r for r in l if r[1] not in have], key=lambda r: r[:2])
        keep = dict(sorted(keep.items(), key=lambda x: x[0] or ""))          # the patients are always in the same order, however the day got here, so two rows that tie never swap
        for k in [k for k in _kept if k[0] == at[0]]: _kept.pop(k)
        _kept[at] = (now, max([upto] + [r["part_id"] for r in new]), keep, read, aside)          # as of now, even when the clock went back. Something written later in the day and never read here is hidden again, and the next move forward has to ask for it
    return keep

def build(parts, now, library, only=None, stopped=None):
    """Every patient, and the agency around them, as they stood at that moment."""
    ag = Agency(now, library, stopped); ps = ag.patients
    for known_at, _, source, key, pid, branch, body in parts:
        if known_at > now: continue
        if pid is None: ag.loose.add(source, key, branch, known_at, body)
        elif only is None or pid in only:
            p = ps.get(pid)
            if p is None: p = ps[pid] = Patient(pid, now)
            p.add(source, key, branch, known_at, body)
    return ag

def work(ag):
    """Runs every worker over these patients. Returns {kind: [Row]}."""
    load(); made = defaultdict(list)
    for p in ag.patients.values():
        p.made, p.bad = defaultdict(list), []          # what earlier workers found about this patient, for later ones
        for kind, f in PATIENT:
            try: got = [Row(key, p.id, p.branch, body) for key, body in f(p, ag) or ()]
            except Exception as e:          # one record that doesn't read right stops this patient's own answer, never everyone's, and the chart says so
                bad = Row(f"{p.id}:{kind}", p.id, p.branch, dict(kind=kind, what=f"{type(e).__name__}: {e}"[:300])); made[TROUBLE].append(bad); p.bad.append(kind); got = [Row(key, p.id, p.branch, body) for key, body in getattr(f, "instead", lambda *_: ())(p, ag)]
            made[kind] += got; p.made[kind] += got
    return made

QUIET = ["scenario", "measure-idea"]          # what people save for themselves and no worker reads, so saving one doesn't work anything out again
def ensure(s, whole=False):
    """Brings worked_out up to date with the clock and the records. Quick when nothing changed. whole=True does the whole-agency counts too. whole="along" does them only when everybody is being worked out anyway,
    which takes a tenth longer, so somebody hears about a pattern in their work without a leader opening a page first."""
    from ..rules import library
    load(); ours, counts = [k for k, _ in PATIENT] + [TROUBLE], [k for k, _ in AGENCY]
    with db.as_person(s, ME) as c:
        ask = "select (select oid from pg_database where datname = current_database()) made, (select now_at from agency_clock) now_at, (select chart_stopped from agency_clock) stopped, (select count(*) from set_aside) aside, (select coalesce(max(part_id), 0) from part) top, (select max(library_id) from library) rule, w.* from worked_state w"
        st = c.execute(ask).fetchone(); v = f"{version()} {st['rule']}"      # a new version of a rule means working it all out again
        same = lambda st: st["at_clock"] == st["now_at"] and st["upto_part"] == st["top"] and st["version"] == v and (st["counted"] or whole is not True or not AGENCY)
        if same(st): return st
        c.execute("select pg_advisory_xact_lock(727)"); st = c.execute(ask).fetchone()
        if same(st): return st
        from . import flags; flags.settle(c, st["now_at"]); st = c.execute(ask).fetchone()          # before the records are read, because it may add one
        t = time.time(); at = (s["db"], st["made"], st["epoch"], st["stopped"])          # made: an agency that was taken down and made again under the same name is another one, and nothing read from the first one counts
        keep = _parts(c, at, st["now_at"], st["aside"]); top = st["top"]; lib = library.read(c); only = None; read = _kept[at][3]
        if st["at_clock"] == st["now_at"] and st["version"] == v:
            if (st["counted"] or not whole) and not c.execute("select 1 from part where part_id > %s and source <> all(%s) limit 1", (st["upto_part"], QUIET)).fetchone(): c.execute("update worked_state set upto_part = %s", (top,)); return dict(st, upto_part=top)
            fresh = c.execute("select part_id, patient_id, source from part where part_id > %s and source <> 'chart-activity'", (st["upto_part"],)).fetchall()
            loose = {r["source"] for r in fresh if not r["patient_id"]}          # a change to the agency itself only matters when some worker reads it
            if len(fresh) < 400 and (not loose or read is not None and not loose & read): only = {r["patient_id"] for r in fresh if r["patient_id"]}
        whole = whole is True or whole == "along" and only is None
        if only is None: c.execute("delete from worked_out")
        elif only: c.execute("delete from worked_out where patient_id = any(%s) and source = any(%s)", (list(only), ours))
        gc.disable()          # all of it is kept until it's saved, so looking for what to clear away only takes time, about a quarter of it
        try: ag = build(itertools.chain(keep.get(None, ()), *(l for p, l in keep.items() if p and (only is None or p in only))), st["now_at"], lib, stopped=st["stopped"]); made = work(ag)
        finally: gc.enable()
        _kept[at] = (*_kept[at][:3], (read or set()) | ag.read if only is not None else set(ag.read), st["aside"])          # a copy, so what only the whole-agency counts read never makes every patient worked out again
        rows = [(k, r.key, r.patient, r.branch, r.body) for k, l in made.items() for r in l]
        def save(rows):
            for i in range(0, len(rows), 5000):
                a = list(zip(*[(r[0], r[1], r[2], r[3], json.dumps(r[4], default=str)) for r in rows[i:i + 5000]]))
                c.execute("insert into worked_out (source, record_key, patient_id, branch, body, at_clock) select s, k, p, b, j::jsonb, %s from unnest(%s::text[], %s::text[], %s::text[], %s::text[], %s::text[]) x(s, k, p, b, j)", (st["now_at"], *map(list, a)))
        save(rows)
        if whole and AGENCY:
            if only is not None:
                made = defaultdict(list); ag = build(itertools.chain(*keep.values()), st["now_at"], lib, stopped=st["stopped"])
                for r in c.execute("select source, record_key, patient_id, branch, body from worked_out where source = any(%s)", (ours,)): made[r["source"]].append(Row(r["record_key"], r["patient_id"], r["branch"], r["body"]))
            made = defaultdict(list, {k: sorted(l, key=lambda r: (r.patient or "", r.key)) for k, l in made.items()})          # always the same order, so a count after one change is the same as a count of everything
            c.execute("delete from worked_out where source = any(%s) or source = %s and patient_id is null", (counts, TROUBLE)); counted = []
            for kind, f in AGENCY:          # one count that can't be made says so, and the others still are
                try: got = [(kind, *r) for r in f(ag, made) or ()]
                except Exception as e: got = [(TROUBLE, f"agency:{kind}", None, None, dict(kind=kind, what=f"{type(e).__name__}: {e}"[:300]))]
                counted += got
            save(counted)
        c.execute("update worked_state set at_clock=%s, upto_part=%s, version=%s, seconds=%s, counted=%s", (st["now_at"], top, v, round(time.time() - t, 2), whole))
        return dict(st, seconds=round(time.time() - t, 2), only=only)

def chart(s, pid):
    """One patient and the people around them, read fresh, for a question that can't wait for the next working out. Gives back (patient, agency)."""
    from ..rules import library
    with db.as_person(s, ME) as c:
        clock = c.execute("select now_at, chart_stopped from agency_clock").fetchone(); now = clock["now_at"]; rows = c.execute("select known_at, part_id, source, record_key, patient_id, branch, body from part where patient_id = %s or (patient_id is null and source in ('staff', 'practitioners', 'payers')) order by known_at, part_id", (pid,)).fetchall()
        ag = build([tuple(r.values()) for r in rows], now, library.read(c), stopped=clock["chart_stopped"]); return ag.patients.get(pid) or Patient(pid, now), ag
