"""Brings another system's export in (AD09, HH-726). The same code reads any export of plain tables. What makes it fit one system is a folder of small files under mappings/ that a person can open and read.

    python3 -m faith.connector load MAPPING FOLDER SLUG [rows]    makes the agency when it isn't there and brings the export in. rows: stop after that many in each table, to try it
    python3 -m faith.connector look MAPPING FOLDER                reads the files and says what it would leave unread, and writes nothing

    about.json     the agency's name, the day its export ends and who here answers for each part of it
    tables.csv     every table in the export: read it or not, from which day, and why not
    records.csv    one line for each kind of entry FAITH makes: from which table, which rows, under what name, known when
    fields.csv     where each of FAITH's fields comes from. from is a path: staff_id, or admission_id>admissions.branch_id>branches.branch_name to look something up,
                   or ?visits(admission_id=admission_id&arrived_at=event_at).id to find the one row where all of those match. ~ instead of = matches the day and not the minute
    words.csv      their word and ours. A word that isn't here isn't guessed. It's left out and listed
    unread.csv     why a field isn't read
    ../blanks.csv  the same for every system: fields FAITH's pages count on. When an export has nothing for one it's written down blank, so a page says nothing is on file and doesn't guess

Nothing an import brings shows to anybody, FAITH's own engine included, until somebody has settled everything on the list of what wasn't read and said yes. Running it again adds only what isn't there yet."""
import csv, hashlib, json, os, re, secrets, sys, time
from collections import Counter, defaultdict, namedtuple
from datetime import datetime, timedelta
from psycopg.types.json import Jsonb
from . import cli, db, settings, words
from .intake import age

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mappings"); BLANKS = os.path.join(HERE, "blanks.csv"); MUST = {"patients": ("first", "last", "birth_date", "branch")}          # nobody can be shown without these; csv.field_size_limit(10 ** 9)
Part = namedtuple("Part", "source key patient branch known body")
class No(ValueError):
    """Why it can't, in words."""
class Cant(ValueError):
    """One value FAITH can't read. It's left out and counted."""

def table(p):
    with open(p, encoding="utf-8-sig", newline="") as h: yield from csv.DictReader(h)

class Mapping:
    def __init__(m, name):
        at = os.path.join(HERE, os.path.basename(name)); read = lambda f: list(table(os.path.join(at, f + ".csv"))); m.name = os.path.basename(name)
        with open(os.path.join(at, "about.json"), encoding="utf-8") as h: m.about = json.load(h)
        m.tables = {r["table"]: r for r in read("tables")}; m.records = read("records"); m.why = {(r["table"], r["field"]): r["why"] for r in read("unread")}; m.fields = defaultdict(list); m.words = defaultdict(dict)
        for r in read("fields"): m.fields[r["part"]].append(r)
        for r in read("words"): m.words[r["list"]][r["theirs"]] = r["ours"]
        m.blank = defaultdict(dict); [m.blank[r["record"]].update({r["field"]: json.loads(r["blank"])}) for r in table(BLANKS)]
        lost = {f for f in m.fields if f not in {r["part"] for r in m.records}} | {r["table"] for r in m.records if m.tables[r["table"]]["use"] != "read"}
        if lost: raise No(f"The mapping doesn't hold together. Nothing uses {', '.join(sorted(lost))}")

STEP = re.compile(r">(\w+)\.(\w+)"); MATCH = re.compile(r"\?(\w+)\(([^)]*)\)\.(\w+)")
class Export:
    """The files, and quick ways to look a row up in them."""
    def __init__(x, folder):
        x.folder = folder; x.list = {os.path.basename(r["path"]).rsplit(".", 1)[0]: r for r in table(os.path.join(folder, "Inventory.csv"))}; x.columns = defaultdict(list); x.by = {}; x.used = defaultdict(set)
        for r in table(os.path.join(folder, "Fields.csv")): x.columns[r["table"]].append(r["field"])
        x.list = {t: r for t, r in x.list.items() if t in x.columns}
    def rows(x, t): return table(os.path.join(x.folder, x.list[t]["path"]))
    def same(x, t):
        """The file is the one its own list describes."""
        h = hashlib.sha256()
        with open(os.path.join(x.folder, x.list[t]["path"]), "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
        return h.hexdigest() == x.list[t]["sha256"].lower()
    def index(x, t, keys, take):
        """{the values of these columns: [this column's value in every row that has them]}"""
        k = (t, keys, take)
        if k not in x.by:
            cols = {c.rstrip('~') for c in (*keys, take)}
            if t not in x.columns or not cols <= set(x.columns[t]): raise No(f"The mapping asks for {t}.{take}, and the export doesn't have it")
            x.by[k] = d = defaultdict(list); x.used[t] |= cols
            for r in x.rows(t): d[tuple(r[c.rstrip("~")][:10] if c[-1:] == "~" else r[c] for c in keys)].append(r[take])
        return x.by[k]
    def path(x, t, e):
        """What a path in the mapping means for one row of table t, as a function of that row. a|b takes the first that holds something."""
        if "|" in e: l = [x.path(t, p) for p in e.split("|")]; return lambda r: next((v for f in l if (v := f(r))), None)
        if (m := MATCH.match(e)):
            pairs = [re.match(r"(\w+)([=~])(.*)", p).groups() for p in m[2].split("&")]; d = x.index(m[1], tuple(a + ("~" if o == "~" else "") for a, o, _ in pairs), m[3]); rest = e[m.end():]
            def side(o, b): f = x.path(t, b) if b[0] != "'" else lambda r: b.strip("'"); return (lambda r: (f(r) or "")[:10]) if o == "~" else f
            mine = [side(o, b) for _, o, b in pairs]
            def first(r):
                got = set(d.get(tuple(f(r) or "" for f in mine), ())); return got.pop() if len(got) == 1 else None          # none, or more than one that don't agree: nothing is picked
        else:
            c = re.match(r"\w+", e)[0]; rest = e[len(c):]; first = lambda r: r[c] or None
            if c not in x.columns[t]: raise No(f"The mapping asks for {t}.{c}, and the export doesn't have it")
            x.used[t].add(c)
        steps = [x.index(a, ("id",), b) for a, b in STEP.findall(rest)]
        if not steps: return first
        def follow(r):
            v = first(r)
            for d in steps: v = (d.get((v,)) or [None])[0] if v else None
            return v or None
        return follow
    def words(x, t, e):
        """A path, or a line of words with paths inside {}. The whole line is left out when nothing in it is known."""
        if "{" not in e: return x.path(t, e)
        l = [(a, x.path(t, b) if b else None) for a, b in re.findall(r"([^{}]*)(?:\{([^}]*)\})?", e) if a or b]
        def say(r): got = [(a, f(r) if f else "") for a, f in l]; return None if all(v is None for (_, f), (_, v) in zip(l, got) if f) else "".join(a.replace("\\n", "\n") + (v or "not said") for a, v in got)
        return say
    def only(x, t, e):
        """kind=a|b;known_at>=... Every part has to hold."""
        l = [(x.path(t, a), op, b.split("|")) for a, op, b in (re.match(r"(.+)(?<!!)(!=|=)(.*)", p).groups() for p in e.split(";") if p)]
        return lambda r: all(((f(r) or "") in b) == (op == "=") for f, op, b in l)

def moment(v): return datetime.fromisoformat(v).isoformat(timespec="minutes")
def day(v): return moment(v)[:10] if "-" in v else datetime.strptime(v, "%Y%m%d").strftime("%Y-%m-%d")
def yes(v):
    if v not in ("0", "1"): raise Cant(v)
    return v == "1"
def last(v): l = v.split(); return l[-1]
def first(v): l = v.split(); return " ".join(l[:-1]) or l[-1]
PLAIN = {"text": str, "day": day, "moment": moment, "whole": int, "number": float, "yes": yes, "first": first, "last": last}

def reader(x, m, t, f):
    """How one of FAITH's fields is filled in, as a function of a row. Nothing on file gives None, and a value nobody mapped raises Cant."""
    how, _, arg = f["how"].partition(":"); e = f["from"]
    if how == "always": v = json.loads(e); return lambda r: v
    def ours(v):
        if v not in m.words[arg]: raise Cant(v)
        return m.words[arg][v] or None
    if how in ("rows", "count"):          # what several rows of another table say together
        a, b = re.match(r"(.+\))(.+)", e).groups(); t2, pairs = re.match(r"\?(\w+)\(([^)]*)\)", a).groups(); k, mine = pairs.split("="); col = re.search(r"\{(\w+)\}", b)[1]; d = x.index(t2, (k,), col); at = x.path(t, mine)
        if how == "rows": return lambda r: [b.replace("{" + col + "}", v) for v in d.get((at(r),), ())] or None
        return lambda r: dict(Counter(ours(v) for v in d.get((at(r),), ()))) or None
    get = x.words(t, e)
    if how == "plus": n = x.path(t, arg); return lambda r: moment((datetime.fromisoformat(get(r)) + timedelta(minutes=int(n(r)))).isoformat()) if get(r) and n(r) else None
    if how in ("scores", "total"):          # the scores of an assessment, by their Medicare item names
        def scores(r): j = json.loads(get(r) or "{}"); return {o: int(j[k]) for k, o in m.words[arg].items() if j.get(k) in ("01", "02", "03", "04", "05", "06")}
        return (lambda r: scores(r) or None) if how == "scores" else (lambda r: sum(s.values()) if len(s := scores(r)) == len(set(m.words[arg].values())) else None)
    if how == "age": end = datetime.fromisoformat(m.about["clock"]); return lambda r: age(day(v), end) if (v := get(r)) else None          # whole years on the export's last day
    if how == "item":
        kind = PLAIN["day"]; return lambda r: kind(v) if (v := json.loads(get(r) or "{}").get(arg)) else None
    if how == "value": return lambda r: None if (v := get(r)) is None else json.loads(ours(v))
    if how == "words": return lambda r: None if (v := get(r)) is None else ours(v)
    if how == "list": return lambda r: None if (v := get(r)) is None else [ours(y) for y in v.split(",")]
    if how not in PLAIN: raise No(f"The mapping says {how}, and there's no such way to read a field")
    return lambda r: None if (v := get(r)) is None else PLAIN[how](v)

def read(m, x, stop=None):
    """Every entry the mapping makes from this export, one at a time. Afterward got holds what was read and what wasn't."""
    got = m.got = dict(rows=Counter(), used=Counter(), early=Counter(), made=Counter(), values=Counter(), ids=defaultdict(set), dropped=Counter()); begin = datetime.fromisoformat(m.about["first_day"]); end = datetime.fromisoformat(m.about["clock"]); by = defaultdict(list); said = {}
    for r in m.records: by[r["table"]].append(r)
    for t, l in by.items():
        since = m.tables[t]["since"]; make = []
        for r in l:
            fs = [(f["field"], reader(x, m, t, f), f["from"]) for f in m.fields[r["part"]]]; branch = x.path(t, r["branch"]) if r["branch"] else None
            make.append((r, x.only(t, r["only"]), x.words(t, r["key"]), x.path(t, r["patient"]) if r["patient"] else None, branch, x.path(t, r["known"]) if r["known"] else None, fs))
        for n, row in enumerate(x.rows(t)):
            if stop and n >= stop: break
            got["rows"][t] += 1; used = early = False
            for r, only, key, patient, branch, known, fs in make:
                if not only(row): continue
                at = datetime.fromisoformat(known(row)) if known else begin
                if since and f"{at:%Y-%m-%d}" < since: early = True; continue
                k = key(row); pid = patient(row) if patient else None
                if not k or "not said" in k or patient and not pid or at > end: got["dropped"][(t, r["part"], "it was known after the export's last day" if k and pid and at > end else "nothing in the export says which record it belongs to")] += 1; continue
                body = {}
                for name, f, where in fs:
                    try: v = f(row)
                    except Cant as e: got["values"][(t, where, str(e)[:80])] += 1; continue
                    except (ValueError, TypeError) as e: got["values"][(t, where, f"{type(e).__name__}")] += 1; continue
                    if v is not None or r["blank"] == "says so": body[name] = v
                if k not in got["ids"][r["record"]] and (no := [f for f in MUST.get(r["record"], ()) if not body.get(f)]): got["dropped"][(t, r["part"], f"it has no {no[0].replace('_', ' ')}, and FAITH can't show a person without one")] += 1; continue
                used = True; got["ids"][r["record"]].add(k)
                if r["repeat"] == "when it changes":
                    was = said.setdefault((r["record"], k), {}); body = {a: b for a, b in body.items() if was.get(a, was) != b}
                    if not body: continue
                    was.update(body)
                got["made"][r["record"]] += 1; yield Part(r["record"], k, pid, branch(row) if branch else None, at, body)
            got["used"][t] += used; got["early"][t] += early and not used

def unread(m, x):
    """Everything in the export that FAITH didn't read, by table and field, with why and who here answers for it."""
    out = []; got = m.got; owner = lambda t: m.about["owners"].get(x.list[t]["path"].split("/")[0], "Administrator")
    def add(t, field, what, why, n): out.append(dict(id=hashlib.sha256(f"{t}|{field}|{what}".encode()).hexdigest()[:12], table=t, field=field, what=what, why=why, rows=n, owner=owner(t)))
    for t in sorted(x.columns):
        n = int(x.list[t]["data_rows"]); how = m.tables.get(t)
        if not how: add(t, "Every field", "The whole table", "Nobody has said what this table is yet", n); continue
        if how["use"] != "read":
            add(t, "Every field" if t not in x.used else ", ".join(c for c in x.columns[t] if c not in x.used[t]), "The whole table" if t not in x.used else "Everything but what another table needed from it", how["why"], n); continue
        if got["early"][t]: add(t, "Every field", f"Rows known before {how['since']}", how["why"], got["early"][t])
        if (k := got["rows"][t] - got["used"][t] - got["early"][t] - sum(v for (a, _, _), v in got["dropped"].items() if a == t)) > 0: add(t, "Every field", "Rows of a kind FAITH has no record for", how["why"] or "Nobody has said what these rows are yet", k)
        for why, l in groups((c, m.why.get((t, c)) or m.why.get(("*", c)) or "FAITH has no place for this yet") for c in x.columns[t] if c not in x.used[t]): add(t, ", ".join(l), "The whole field", why, n)
    if got["ids"].get("staff"): add(next(r["table"] for r in m.records if r["record"] == "staff"), "Sign-ins, and what each person may see", "None came over", "Somebody here gives each person a sign-in. A right from another system is never copied", len(got["ids"]["staff"]))
    for (t, part, why), n in sorted(got["dropped"].items()): add(t, "Every field", f"{n:,} rows for {part.replace('-', ' ')}", why[0].upper() + why[1:], n)
    for (t, where, v), n in sorted(got["values"].items()): add(t, where, f"The value {v!r}", "Nobody has said what this means here, so it was left out", n)
    return out
def groups(pairs):
    d = defaultdict(list); [d[why].append(c) for c, why in pairs]; return d.items()

# ---- Into an agency

def bring(s, m, x, stop=None, by="CODY", log=print):
    """One import, in one go: all of it or none of it. The same import again picks up where it was, and adds only what isn't there."""
    t0 = time.time(); bad = [t for t in x.columns if t in m.tables and m.tables[t]["use"] == "read" and not x.same(t)]
    if bad: raise No(f"These files aren't the ones the export's own list describes: {', '.join(bad)}")
    log(f"{len(x.columns)} tables. The files match their own list, {time.time() - t0:.0f} s")
    with db.connect(s, "owner") as c:
        run = c.execute("select * from import_run where source = %s and mapping = %s and live_at is null", (m.about["name"], m.name)).fetchone()
        if not run and c.execute("select 1 from part limit 1").fetchone(): raise No("An import only goes into an agency with nothing in it")
        batch = run["batch_id"] if run else c.execute("insert into batch(name, added_by) values (%s, %s) returning batch_id", (f"Brought in from {m.about['name']}", by)).fetchone()["batch_id"]
        c.execute("create temp table coming (n bigint generated always as identity, source text, record_key text, patient_id text, branch text, known_at timestamp, body jsonb) on commit drop"); team = {}; folk = {}
        with c.cursor().copy("copy coming (source, record_key, patient_id, branch, known_at, body) from stdin") as cp:
            for n, p in enumerate(read(m, x, stop), 1):
                cp.write_row((p.source, p.key, p.patient, p.branch, p.known, Jsonb(p.body)))
                if p.source == "visits" and p.body.get("staff_id"): q = (p.body["staff_id"], p.patient); team[q] = min(p.known, team.get(q, p.known))
                if p.source == "staff": folk.setdefault(p.key, {}).update(p.body, branch=p.branch)
                if n % 200000 == 0: log(f"{n:,} entries read, {time.time() - t0:.0f} s")
        c.execute("create temp table blank (source text primary key, body jsonb) on commit drop"); c.cursor().executemany("insert into blank values (%s, %s)", [(k, Jsonb(b)) for k, b in m.blank.items()])
        new = c.execute("""insert into part (source, record_key, patient_id, branch, known_at, body, batch_id)
            select q.source, q.record_key, q.patient_id, q.branch, q.known_at, case when q.first and not exists (select 1 from part o where o.source = q.source and o.record_key = q.record_key) then coalesce(b.body, '{}') || q.body else q.body end, %s
            from (select *, row_number() over (partition by source, record_key order by known_at, n) = 1 as first from (select distinct on (source, record_key, known_at, md5(body::text)) * from coming order by source, record_key, known_at, md5(body::text), n) u) q left join blank b using (source)
            left join part p on p.batch_id = %s and p.source = q.source and p.record_key = q.record_key and p.known_at = q.known_at and p.body in (q.body, coalesce(b.body, '{}') || q.body) where p.part_id is null order by q.n""", (batch, batch)).rowcount
        log(f"{new:,} of them are new here, {time.time() - t0:.0f} s")
        c.cursor().executemany("insert into person(person_id, name, role, branch, kind, active) values (%s, %s, %s, %s, 'person', false) on conflict (person_id) do nothing", [(k, f"{b['first']} {b['last']}", b["role"], b["branch"]) for k, b in folk.items() if b.get("role")])          # nobody has a sign-in, and nobody works here until the yes
        c.cursor().executemany("insert into care_team values (%s, %s, %s) on conflict do nothing", [(*q, t) for q, t in team.items()])
        made = c.execute("select source, count(distinct record_key) n, count(*) parts, md5(string_agg(distinct record_key, ',' order by record_key)) mark from part where batch_id = %s group by 1 order by 1", (batch,)).fetchall()
        brought = [dict(table=t, file=int(x.list[t]["data_rows"]), read=m.got["rows"][t], used=m.got["used"][t], early=m.got["early"][t], use=m.tables.get(t, {}).get("use", "")) for t in sorted(x.columns)]; checks = compared(c, m, x, made, brought, stop); left = unread(m, x)
        c.execute("update batch set records = %s, parts = %s where batch_id = %s", (sum(r["n"] for r in made), sum(r["parts"] for r in made), batch))
        c.execute("""insert into import_run(batch_id, source, mapping, seconds, brought, made, unread, checks) values (%s, %s, %s, %s, %s, %s, %s, %s) on conflict (batch_id) do update set started_at = now(), seconds = excluded.seconds, brought = excluded.brought, made = excluded.made, unread = excluded.unread, checks = excluded.checks""",
            (batch, m.about["name"], m.name, round(time.time() - t0), Jsonb(brought), Jsonb([dict(r) for r in made]), Jsonb(left), Jsonb(checks)))
        db.log(c, by, "changed", f"Brought in an export from {m.about['name']}", batch=batch, new=new)
    return dict(batch=batch, new=new, made=made, unread=left, checks=checks, seconds=round(time.time() - t0))

def compared(c, m, x, made, brought, stop):
    """Their side and ours at the same moment, each counted on its own. ok is what the yes waits for."""
    here = {r["source"]: r for r in made}; mark = lambda ids: hashlib.md5(",".join(sorted(ids)).encode()).hexdigest(); out = []
    for r in brought:
        if r["use"] == "read": out.append(dict(what=f"Rows in {r['table']}", theirs=r["file"], ours=r["read"], ok=r["file"] == r["read"]))
    for k, ids in sorted(m.got["ids"].items()):
        n = here.get(k); out.append(dict(what=f"{k.replace('-', ' ').capitalize()}, each with its own number", theirs=len(ids), ours=n["n"] if n else 0, ok=bool(n) and n["n"] == len(ids)))
    out += on_service(c, m, x, stop); return out
def on_service(c, m, x, stop=None):
    """Who their file says is on service on its last day, and who FAITH says is, by the same words every page here uses."""
    from .engine import Agency, Patient, status
    from .rules import library
    a = m.about["on_service"]; latest = {}; name = x.path(a["table"], a["patient"]); end = m.about["clock"]
    for r in x.rows(a["table"]):
        if r[a["known"]] <= end: k = r[a["group"]]; latest[k] = max(latest.get(k, ("",)), (r[a["when"]], int(r["id"]), r[a["what"]], name(r)))
    theirs = {v[3] for v in latest.values() if v[2] in a["means"]}; now = datetime.fromisoformat(end); ps = {}
    for r in c.execute("select source, record_key, patient_id, branch, known_at, body from part where source in ('patients', 'visits', 'referrals', 'hospital-stays', 'orders', 'documents', 'assessments', 'after-discharge') and known_at <= %s and batch_id in (select batch_id from import_run where source = %s union select max(batch_id) from batch) order by known_at, part_id", (now, m.about["name"])): ps.setdefault(r["patient_id"], Patient(r["patient_id"], now)).add(r["source"], r["record_key"], r["branch"], r["known_at"], r["body"])
    ag = Agency(now, library.read(c)); ours = {k for k, p in ps.items() for _, b in status.day(p, ag) if b["status"] in ("On service", "In the hospital")}
    return [dict(what="Patients on service on the last day, the same people", theirs=len(theirs), ours=len(ours), ok=theirs == ours, only_theirs=sorted(theirs - ours)[:20], only_ours=sorted(ours - theirs)[:20])]

def agency(m, slug, founder=None):
    """An agency of its own for this export: its own database, logins, settings, clock and rule library, and none of the made-up agency's plans."""
    s = cli.make(slug, m.about["agency"]); s["branches"] = m.about["branches"]; founder = founder or secrets.token_urlsafe(9)
    with db.connect(s, "owner") as c:
        cli.start(c, m.about["clock"], founder, but=("payer rule",))
    cli.finish(s, founder); return s

def main(a):
    if not a or a[0] == "look" and len(a) != 3 or a[0] == "load" and len(a) not in (4, 5) or a[0] not in ("look", "load"): sys.exit(__doc__)
    m, x = Mapping(a[1]), Export(os.path.abspath(a[2])); say = lambda t: print(t, flush=True); stop = int(a[4]) if len(a) > 4 else None
    if a[0] == "look":
        n = sum(1 for _ in read(m, x, stop)); say(f"{n:,} entries. {len(unread(m, x))} things on the list of what wasn't read"); [say(f"  {r['table']}: {r['field'][:90]}. {r['what']}. {r['why']} ({r['rows']:,})") for r in unread(m, x)]; return
    s = settings.load(a[3]) if os.path.exists(settings.path(a[3])) else agency(m, a[3]); got = bring(s, m, x, stop, log=say)
    say(f"{sum(r['n'] for r in got['made']):,} records in {sum(r['parts'] for r in got['made']):,} entries, {got['seconds']} seconds. {len(got['unread'])} things weren't read"); [say(f"  {'ok ' if r['ok'] else 'NO '} {r['what']}: {r['theirs']:,} and {r['ours']:,}") for r in got["checks"]]
    say(f"It's batch {got['batch']}, and nobody sees any of it yet. Open /admin/migrations/{got['batch']} as the founder")
if __name__ == "__main__":
    try: main(sys.argv[1:])
    except No as e: sys.exit(f"{e}.")
    except FileNotFoundError as e: sys.exit(f"There's nothing at {e.filename}, so nothing was done.")
