"""An agency leaving (HH-692), and one coming back up from its own export.

    python3 -m faith.leave export SLUG                       writes everything to a folder: plain files, counts, checksums and a readme
    python3 -m faith.leave load FOLDER NEWSLUG "New name"    makes an empty agency, loads that folder into it, and compares the two
    python3 -m faith.leave destroy SLUG                      destroys the first copy. It asks twice, and only after the agency opened and confirmed its export

One file for each kind of record. history/ is every entry ever made, and it's what loads. records/ is each record as it stands today, one on a line, for a spreadsheet.
No password, sign-in, code or key is ever in an export. LEFT_OUT says what isn't there and why."""
import csv, hashlib, json, os, secrets, shutil, sys, time
from datetime import datetime, timezone
import psycopg
from psycopg import sql
from werkzeug.security import generate_password_hash
from . import cli, db, settings

HOME = os.path.join(settings.HOME, "exports")
CODES = r"([?&]i=)[A-Za-z0-9_-]+"          # an invitation's own code, inside the link somebody was sent
# Every table that goes, with its columns. An order in which each one can be loaded: nobody refers to something that isn't there yet.
TABLES = {"person": "person_id name role branch kind office login active", "agency_clock": "now_at chart_stopped", "batch": "batch_id name added_by typed_by added_at records parts", "library": "library_id kind item_id version name says data starts_on ends_on source where_in_source exact_words read_on read_by approved_by added_by added_at why batch_id cut_id cut_ends",
          "care_team": "staff_id patient_id from_at", "set_aside": "part_id visit at person_id", "addition": "batch_id kind how file_name lines clock_at team before checked out_at out_by out_why out_parts", "library_aside": "library_id batch_id", "import_run": "batch_id source mapping started_at seconds brought made unread checks settled live_at live_by",
          "preference": "person_id body changed_at", "device_sent": "uid person_id device kind visit answer at", "practice": "body", "outside": "service key at_clock body", "ai_limit": "tell_at stop_at", "ai_use": "use_id at month what_for model cost result", "notice": "notice_id at to_whom words once_key", "log": "log_id at clock_at person_id acts_as did what patient_id detail"}
PART = "part_id source record_key patient_id branch known_at body batch_id"
WHAT = {"person": "People who work here or sign in, with no password", "agency_clock": "The day it was", "batch": "Who added each thing, and when", "library": "The rules, with every version", "care_team": "Who may see which patient", "set_aside": "Entries that stopped counting and were never deleted", "addition": "What was added by hand or from a file", "library_aside": "Rules that were taken back out", "import_run": "What was brought in from another system",
        "preference": "How each person set their pages up", "device_sent": "What each phone sent in", "practice": "What was broken on the made-up phones", "outside": "What went to the stand-ins for the phone company and the chart", "ai_limit": "The spending limit for AI", "ai_use": "What each AI call cost", "notice": "Notices to people", "log": "Who opened or changed what, and when"}
LEFT_OUT = {"did_once": "The number on each form, and what came of it. It only keeps one press from doing the same thing twice.", "session": "Open sign-ins. Everybody signs in again.", "family_session": "Open sign-ins of patients, helpers and offices.", "passkey": "Passkeys. They only work with this copy.", "family_try": "One-time codes and invitations.", "worked_out": "What FAITH worked out. It's worked out again from the same records.", "worked_state": "When it was last worked out.",
            "access_rule": "Who may see what. It comes with FAITH.", "write_rule": "Who may write what. It comes with FAITH.", "family_rule": "What a patient or helper may see. It comes with FAITH.", "place": "Places somebody saved on a practice agency to go back to. They only work here, and what was written is all in the history.", "leaving": "This export's own record. The proof has it.", "password_hash": "Passwords, in any form. New ones are made."}
NUMBERED = {"batch": "batch_id", "part": "part_id", "library": "library_id", "log": "log_id", "ai_use": "use_id", "notice": "notice_id"}
STILL = ["agency_clock", "practice", "preference", "device_sent", "outside", "ai_use", "notice", "log"]          # these go on moving while an export waits, because people still sign in and read. The first copy writes them out again on its way down
JSONB = {("part", "body"), ("outside", "body"), ("log", "detail"), ("device_sent", "answer")}

class No(ValueError):
    """Why it can't, in words."""

def columns(table): return (PART if table == "part" else TABLES[table]).split()
def ask(table, kind=None):
    """The one question that writes a file, asked the same way of both copies."""
    cols = sql.SQL(", ").join(sql.SQL("regexp_replace({}::text, {}, '\\1left-out', 'g')::jsonb as {}").format(sql.Identifier(x), CODES, sql.Identifier(x)) if (table, x) in JSONB else sql.Identifier(x) for x in columns(table)); first = sql.SQL(", ").join(map(sql.Identifier, columns(table)[:3]))
    return sql.SQL("copy (select {} from {} {} order by {}) to stdout with (format csv, header true)").format(cols, sql.Identifier(table), sql.SQL("where source = {}").format(sql.Literal(kind)) if kind else sql.SQL(""), first)
def kinds(c): return [r["source"] for r in c.execute("select distinct source from part order by 1")]
PRIVATE = {"complaints": ("complaints",), "incidents": ("incidents",), "log": ("complaints", "incidents")}          # what each file takes to open. The log says who opened a private case, so it takes both
def takes(name): return PRIVATE.get(os.path.basename(name).removesuffix(".csv"), ()) if name.endswith(".csv") else ()
def files(c): return [("agency/" + t.replace("_", "-") + ".csv", t, None) for t in TABLES] + [(f"history/{k}.csv", "part", k) for k in kinds(c)]

def stream(c, table, kind, to=None):
    """Writes one file, or only reads it when there's nowhere to write. Gives back (lines, sha256)."""
    h = hashlib.sha256(); n = 0
    with c.cursor().copy(ask(table, kind)) as cp:
        for b in cp: b = bytes(b); h.update(b); to and to.write(b); n += 1          # each row comes as one piece, and the names on top are one more
    return n - 1, h.hexdigest()

def as_it_stands(c, kind, to):
    """One record on a line, every field in its own column, as it stands today. This one is for a person to open and never for loading."""
    rows = c.execute("select record_key, patient_id, branch, first_known, last_known, body from record_now where source = %s order by record_key", (kind,)).fetchall(); fields = sorted({f for r in rows for f in r["body"]}); h = hashlib.sha256(); w = csv.writer(Hashed(to, h), lineterminator="\r\n")
    w.writerow(["record", "patient", "branch_it_belongs_to", "first_known", "last_known", *fields])
    for r in rows: w.writerow([r["record_key"], r["patient_id"], r["branch"], r["first_known"], r["last_known"], *[("" if v is None else json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list, bool)) else plain(v)) for v in (r["body"].get(f) for f in fields)]])
    return len(rows), h.hexdigest()
def plain(v):
    """A cell that begins like a formula would run in a spreadsheet, so it gets a mark in front that only shows there."""
    v = str(v); return "'" + v if v[:1] in "=+-@\t\r" and not v[1:].replace(".", "", 1).isdigit() else v
class Hashed:
    def __init__(self, to, h): self.to, self.h = to, h
    def write(self, t): b = t.encode(); self.h.update(b); self.to and self.to.write(b)

VIEW = f"create temp view record_now as select source, record_key, max(patient_id) patient_id, max(branch) branch, min(known_at) first_known, max(known_at) last_known, regexp_replace(merged(body order by known_at, part_id)::text, '{CODES}', '\\1left-out', 'g')::jsonb body from part where known_at <= (select now_at from agency_clock) and part_id not in (select part_id from set_aside) and batch_id <> all ((select not_live())::bigint[]) group by source, record_key"
def opened(c): c.execute("set local timezone = 'UTC'"); c.execute("set local datestyle = 'ISO, MDY'"); c.execute(VIEW)          # both copies write a day the same way, wherever they are

README = """{name}: everything FAITH has for you
Made {day}, as things stood on {clock}.

The check word is {word}. Type it on the Leaving page once you've opened these files, so FAITH knows you did.

What's here
  records/    One file for each kind of record, one record on a line, the way it stands today. Open these in Excel or any spreadsheet.
  history/    One file for each kind of record with every entry ever made: what was added, when it became known and which batch it came in. This is what loads into another copy. A field that holds a list or a group is written as JSON.
  agency/     Everything that isn't about one patient: people, rules, batches, and who opened or changed what.
  manifest.csv    Every file with the lines in it and its SHA-256 checksum. A file that was changed or cut short has a different one.

{parts:,} entries make {records:,} records. {later}
A cell that starts with =, +, - or @ has an apostrophe in front of it in records/, so a spreadsheet doesn't run it. history/ has it as it was.

What isn't here, and why
{left}

To load it into an empty copy of FAITH and compare the two:
  python3 -m faith.leave load THIS_FOLDER NEWNAME "Agency name"
"""

def current(c): return c.execute("select * from leaving where stopped_at is null order by leaving_id desc limit 1").fetchone()
def export(s, by="CODY"):
    """Writes everything as one moment saw it. From then on nobody changes a record here, until somebody calls it off."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S"); folder = os.path.join(HOME, s["slug"], stamp); part = folder + ".part"; word = "-".join(secrets.choice(WORDS) for _ in range(3)); lines = []
    with db.connect(s, "owner") as c:
        c.execute("set transaction isolation level repeatable read"); opened(c); c.execute("lock table part in share mode")
        if current(c): raise No("There's an export already, and nothing has changed since. Call it off first to make another")
        for d in ("agency", "history", "records"): os.makedirs(os.path.join(part, d), mode=0o700)
        def keep(name, what, f):
            with open(os.path.join(part, name), "wb") as h: n, mark = f(h)
            lines.append(dict(file=name, what=what, lines=n, sha256=mark)); return n
        for name, table, kind in files(c): keep(name, WHAT[table] if not kind else f"Every entry about {kind.replace('-', ' ')}", lambda h: stream(c, table, kind, h))
        ks = [r["source"] for r in c.execute("select distinct source from record_now order by 1")]; records = sum(keep(f"records/{k}.csv", f"{k.replace('-', ' ').capitalize()} as they stand", lambda h: as_it_stands(c, k, h)) for k in ks)
        n = c.execute("select count(*) n, coalesce(max(part_id), 0) top, count(*) filter (where known_at > (select now_at from agency_clock)) later from part").fetchone(); clock = c.execute("select now_at from agency_clock").fetchone()["now_at"]
        with open(os.path.join(part, "manifest.csv"), "w", newline="", encoding="utf-8") as h: w = csv.DictWriter(h, ["file", "what", "lines", "sha256"]); w.writeheader(); w.writerows(lines)
        with open(os.path.join(part, "README.txt"), "w", encoding="utf-8") as h: h.write(README.format(name=s["name"], day=datetime.now().strftime("%B %-d, %Y at %-I:%M %p"), clock=clock.strftime("%B %-d, %Y at %-I:%M %p"), word=word, parts=n["n"], records=records, later=f"This is a made-up agency whose whole year is written already, so {n['later']:,} of the entries are from after today. They're in history/ and not in records/." if n["later"] else "", left="\n".join(f"  {v}" for v in LEFT_OUT.values())))
        c.execute("insert into leaving(folder, made_by, upto_part, mark) values (%s, %s, %s, %s)", (folder, by, n["top"], mark_of(part))); db.log(c, by, "changed", "Made an export of everything", files=len(lines), entries=n["n"]); os.rename(part, folder)
    return folder, lines
WORDS = "amber birch cedar delta ember fern grove harbor indigo juniper kestrel linen maple nectar olive pebble quartz river saffron thistle umber velvet willow yarrow".split()
def mark_of(folder): return hashlib.sha256(open(os.path.join(folder, "manifest.csv"), "rb").read()).hexdigest()
def manifest(folder):
    with open(os.path.join(folder, "manifest.csv"), encoding="utf-8", newline="") as h: return [dict(r, lines=int(r["lines"])) for r in csv.DictReader(h)]
def word_in(folder):
    t = open(os.path.join(folder, "README.txt"), encoding="utf-8").read(); return t.split("The check word is ")[1].split(".")[0]
def intact(folder):
    """Every file still has the checksum the manifest gives it. Gives back the ones that don't."""
    def sha(p):
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
        return h.hexdigest()
    return [r["file"] for r in manifest(folder) if not os.path.exists(os.path.join(folder, r["file"])) or sha(os.path.join(folder, r["file"])) != r["sha256"]]

def load(folder, slug, name):
    """An empty agency, this export inside it, and the two compared line for line. Anything wrong and the new agency is gone again."""
    t = time.time(); folder = os.path.abspath(folder); bad = intact(folder)
    if bad: raise No(f"These files aren't what the manifest says, so nothing was loaded: {', '.join(bad)}")
    if os.path.exists(settings.path(slug)): raise No(f"There's already an agency called {slug}. This only goes into an empty one")
    here = {r["file"] for r in manifest(folder)}; s = cli.make(slug, name); founder, staff = secrets.token_urlsafe(9), secrets.token_urlsafe(9)
    try:
        with db.connect(s, "owner") as c:
            c.execute("set local timezone = 'UTC'"); c.execute("delete from practice")
            def bring(table, f):
                if f not in here: return
                with open(os.path.join(folder, f), "rb") as h, c.cursor().copy(sql.SQL("copy {} ({}) from stdin with (format csv, header match)").format(sql.Identifier(table), sql.SQL(", ").join(map(sql.Identifier, columns(table))))) as cp:
                    for b in iter(lambda: h.read(1 << 20), b""): cp.write(b)
            for table in TABLES:
                if table == "care_team":
                    for f in sorted(x for x in here if x.startswith("history/")): bring("part", f)          # what comes after this points at an entry
                bring(table, "agency/" + table.replace("_", "-") + ".csv")
            for table, k in NUMBERED.items(): c.execute(sql.SQL("select setval(pg_get_serial_sequence({}, {}), greatest((select max({}) from {}), 1))").format(sql.Literal(table), sql.Literal(k), sql.Identifier(k), sql.Identifier(table)))
            c.execute("update person set password_hash = %s where kind = 'person' and login is not null and role <> 'Founder'", (generate_password_hash(staff),)); c.execute("update person set password_hash = %s where role = 'Founder'", (generate_password_hash(founder),))
        rows = compare(s, folder); cli.finish(s, founder, staff)
    except BaseException: cli.drop(slug); raise
    got = dict(at=datetime.now().isoformat(timespec="minutes"), into=slug, name=name, seconds=round(time.time() - t), same=all(r["same"] for r in rows), files=rows)
    with open(os.path.join(folder, "comparison.json"), "w", encoding="utf-8") as h: json.dump(got, h)
    return got

def compare(s, folder):
    """Asks the other copy for every file again and lays its count and checksum beside the manifest's."""
    out, n = [], {}
    with db.connect(s, "owner") as c:
        opened(c); there = {f: (t, k) for f, t, k in files(c)}
        for r in manifest(folder):
            f = r["file"]; got = as_it_stands(c, f[8:-4], None) if f.startswith("records/") else stream(c, *there[f]) if f in there else (0, "")
            out.append(dict(file=f, what=r["what"], lines=r["lines"], theirs=got[0], sha256=r["sha256"], same=got == (r["lines"], r["sha256"])))
        more = [f for f in there if f not in {r["file"] for r in out}]; out += [dict(file=f, what="Only in the new copy", lines=0, theirs=stream(c, *there[f])[0], sha256="", same=False) for f in more]
    return out
def compared(folder):
    try:
        with open(os.path.join(folder, "comparison.json"), encoding="utf-8") as h: return json.load(h)
    except OSError: return None

# ---- Destroying the first copy

def stands_in_the_way(s):
    """Why this copy can't be destroyed yet, or None. The page and the command ask the same thing."""
    with db.connect(s, "owner") as c: l = current(c); top = c.execute("select coalesce(max(part_id), 0) n from part").fetchone()["n"]; who = l and l["opened_by"] and c.execute("select name, role from person where person_id = %s", (l["opened_by"],)).fetchone()
    if not l: return "Nobody has made an export yet"
    if not l["opened_at"]: return "Nobody at the agency has opened the export and confirmed it"
    if top != l["upto_part"]: return "Something was added after the export was made"
    if not os.path.isdir(l["folder"]) or mark_of(l["folder"]) != l["mark"] or intact(l["folder"]): return "The export isn't what it was when it was made"
    if moved(s, l["folder"], [t for t in TABLES if t not in STILL]): return "A person, a rule or a batch changed after the export was made"
    return None
def moved(s, folder, tables):
    """The ones of these tables that aren't what the export has."""
    was = {r["file"]: r["sha256"] for r in manifest(folder)}
    with db.connect(s, "owner") as c: opened(c); return [t for t in tables if stream(c, t, None)[1] != was["agency/" + t.replace("_", "-") + ".csv"]]

def destroy(s, by, typed):
    """Drops the database and its two logins, and leaves a dated proof. typed is the agency's name, as somebody just typed it. It can't be undone."""
    if why := stands_in_the_way(s): raise No(why)
    if " ".join(typed.split()) != s["name"]: raise No("That isn't the agency's name")
    with db.connect(s, "owner") as c:
        l = current(c); one = lambda q, *v: c.execute(q, v).fetchone()["x"]; after = moved(s, l["folder"], STILL); opened(c); os.makedirs(os.path.join(l["folder"], "after"), exist_ok=True); who = lambda p: one("select name || ', ' || role x from person where person_id = %s", p)
        for t in after:
            with open(os.path.join(l["folder"], "after", t.replace("_", "-") + ".csv"), "wb") as h: stream(c, t, None, h)
        proof = dict(name=s["name"], slug=s["slug"], database=s["db"], destroyed_at=datetime.now().astimezone().isoformat(timespec="seconds"), destroyed_by=who(by), exported_at=l["made_at"].isoformat(timespec="seconds"), confirmed_at=l["opened_at"].isoformat(timespec="seconds"), confirmed_by=who(l["opened_by"]), export=l["folder"], manifest_sha256=l["mark"], entries=one("select count(*) x from part"), records=one("select count(*) x from (select 1 from part group by source, record_key) y"), patients=one("select count(distinct record_key) x from part where source = 'patients'"), log_lines=one("select count(*) x from log"), after=[t.replace("_", "-") + ".csv" for t in after], earlier=[r["folder"] for r in c.execute("select folder from leaving where stopped_at is not null order by 1")])
    old = dict(s); cli.drop(s["slug"], keep=True); proof["checked"] = {who_: refused(old, who_) for who_ in ("owner", "app")}
    if not all(proof["checked"].values()): raise No("The database was dropped and something still opens it. Somebody has to look at that now")
    with open(os.path.join(l["folder"], "PROOF.txt"), "w", encoding="utf-8") as h: h.write(proof_words(proof))
    s.clear(); s.update(slug=proof["slug"], name=proof["name"], destroyed=proof); settings.save(s); return proof
def refused(s, who):
    try:
        with db.connect(s, who): return ""
    except psycopg.OperationalError as e: return str(e).strip().splitlines()[-1].split("FATAL:")[-1].strip()[:200]
def proof_words(p):
    day = lambda t: datetime.fromisoformat(t).strftime("%B %-d, %Y at %-I:%M %p")
    return f"""Proof that {p['name']} was destroyed here

Destroyed  {day(p['destroyed_at'])}, by {p['destroyed_by']}
Exported   {day(p['exported_at'])}
Confirmed  {day(p['confirmed_at'])}, by {p['confirmed_by']}, who opened the export and typed its check word

What was here: {p['entries']:,} entries in {p['records']:,} records about {p['patients']:,} patients, and {p['log_lines']:,} lines of who opened or changed what.
The export's manifest has the checksum {p['manifest_sha256']}.

The database {p['database']} and its two logins were dropped. Afterward both logins were tried and turned away:
{chr(10).join(f'  {k}: {v}' for k, v in p['checked'].items())}

The export itself is still at {p['export']}. It's the agency's, so somebody has to say when that copy goes too.
What moved after the export, like who read what, is in its after folder: {', '.join(p['after']) or 'nothing did'}.
{"Exports that were made earlier and called off are copies too, and they're still here: " + ', '.join(p['earlier']) if p['earlier'] else 'No other export of this agency was ever made here.'}
"""

def main(a):
    if len(a) != {"export": 2, "load": 4, "destroy": 2}.get(a[0] if a else None): sys.exit(__doc__)
    if a[0] == "export": folder, l = export(settings.load(a[1])); print(f"{len(l)} files, {sum(r['lines'] for r in l if r['file'].startswith('history/')):,} entries. It's in {folder}")
    if a[0] == "load":
        got = load(a[1], a[2], a[3]); [print(f"{'same     ' if r['same'] else 'DIFFERENT'} {r['lines']:>9,} {r['theirs']:>9,}  {r['file']}") for r in got["files"]]
        print(f"\n{'Every file is the same' if got['same'] else 'They are NOT the same'}: {len(got['files'])} files, {got['seconds']} seconds. Sign-ins are in {settings.path(a[2])}"); sys.exit(not got["same"])
    if a[0] == "destroy":
        s = settings.load(a[1]); why = stands_in_the_way(s)
        if why: sys.exit(f"{why}. Nothing was destroyed.")
        if input(f"This destroys {s['name']} for good. Type its name: ") != s["name"] or input("Type DESTROY to do it: ") != "DESTROY": sys.exit("Nothing was destroyed.")
        print(proof_words(destroy(s, "CODY", s["name"])))
if __name__ == "__main__":
    try: main(sys.argv[1:])
    except No as e: sys.exit(f"{e}.")
    except FileNotFoundError as e: sys.exit(f"There's nothing at {e.filename}, so nothing was done.")
