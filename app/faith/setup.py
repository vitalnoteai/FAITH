"""An empty copy of FAITH for the next agency, tried with one made-up patient and then cleared (HH-718).

    python3 -m faith.setup open SLUG "Agency name" ["Branch: Town; Town" ...]     a database, logins, keys and settings of its own, the rules, the founder, and nobody else
    python3 -m faith.setup try SLUG                                               Ruth and the made-up people around her go in
    python3 -m faith.setup clear SLUG                                             every made-up thing goes, for good, and the copy is empty again with new keys
    python3 -m faith.setup look SLUG                                              what's in it, and what stands between it and a real patient
    python3 -m faith.setup name SLUG "Agency name"                                puts a mistyped agency name right

Clear only works on a copy with a trial in it. FAITH can't tell practice from real work, so if anybody wrote anything down after the trial went in, clear names it and stops until it's told that goes too (clear SLUG everything). A clear that says no puts everything back the way it was, even after one that was stopped partway.
If the machine stops halfway through any of these, the same command picks it up, and the app won't open the copy until it's finished.
Whether a trial is in there, and whether a database is this copy's to remove, is read from the database and never taken from a note about it.
Nothing here turns real patients on. That waits for the founder, the health privacy agreements and every line on the release page, and FAITH takes only made-up people until then."""
import contextlib, fcntl, json, os, secrets, shutil, sys
from datetime import datetime
import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb
from . import cli, db, loader, settings
from .schema import ROOT

DATA = os.path.join(ROOT, "data", "made-up-agency"); ONE = "MU-0001"          # Ruth, the patient in specs/21
STAY = {"library", "access_rule", "write_rule", "family_rule", "ai_limit", "agency_clock", "worked_state", "practice"}          # what a new copy starts with, besides the founder and FAITH's own parts
OURS = "payer rule"          # what the made-up agency agreed with its plans. A new agency writes down its own
class No(Exception): """Why it can't be done, in words."""

def tables(c): return [r["t"] for r in c.execute("select table_name t from information_schema.tables where table_schema = 'public' and table_type = 'BASE TABLE' order by 1").fetchall()]
def inside(s):
    """How many rows are in every table, counted as the owner, who sees them all. People are counted without the founder and FAITH's own parts."""
    with db.connect(s, "owner") as c:
        n = {t: c.execute(f'select count(*) n from "{t}"').fetchone()["n"] for t in tables(c)}; n["person"] = c.execute("select count(*) n from person where kind = 'person' and person_id <> 'CODY'").fetchone()["n"]; return n
def left(s): return {t: n for t, n in inside(s).items() if n and t not in STAY}
def names():
    """Every made-up person, office, doctor and plan the trial could leave behind, and Ruth's own name. Her number isn't here, because a new agency's first patient gets the same one."""
    out = set(); get = lambda n: loader.rows(DATA, n)
    for f, cols in (("agency/staff.csv", ("first", "last")), ("agency/practitioners.csv", ("name",)), ("agency/referral-offices.csv", ("name",)), ("agency/payers.csv", ("name",))): out |= {" ".join(r[c] for c in cols).replace("(made up)", "").strip() for r in get(f)}
    p = next(r for b in ("north", "south", "east", "west") for r in get(f"patients/{b}-patients.jsonl") if r["patient_id"] == ONE); return sorted(out - {"", "Traditional Medicare"} | {f"{p['first']} {p['last']}", p["last"]})
def traces(s, words=None):
    """Every table that still holds one of these names anywhere in it, read as plain text. A town or a branch the agency named itself isn't a trace of anybody."""
    own = json.dumps([s["name"], (s.get("setup") or {}).get("branches")], ensure_ascii=False); words = [w for w in words or names() if w not in own]
    with db.connect(s, "owner") as c: return sorted({f"{t}: {r['w']}" for t in tables(c) for r in c.execute(f'select distinct w from "{t}" x, unnest(%s::text[]) w where strpos(x::text, w) > 0', (words,)).fetchall()})

FIRST = "How this copy was set up"          # the batch an empty copy starts with: its branches
SAY = {"patients": ("patient", "patients"), "visits": ("visit", "visits"), "documents": ("page", "pages"), "note-version": ("note", "notes"), "orders": ("order", "orders"), "agency-setting": ("setting", "settings"), "staff": ("staff record", "staff records"), "practitioners": ("doctor", "doctors"),
    "referral-offices": ("office", "offices"), "payers": ("plan", "plans"), "referrals": ("referral", "referrals"), "claims": ("claim", "claims"), "person": ("person", "people"), "library": ("rule", "rules"), "import_run": ("import", "imports"), "preference": ("person's own settings", "people's own settings"),
    "set_aside": ("thing taken out", "things taken out"), "leaving": ("export", "exports"), "passkey": ("passkey", "passkeys"), "credentials": ("license or card", "licenses and cards"), "looked-at": ("thing looked into", "things looked into"), "workflow-draft": ("workflow draft", "workflow drafts"), "complaints": ("complaint", "complaints"), "incidents": ("incident", "incidents"), "outside": ("sign-in for a family or an office", "sign-ins for families and offices")}
FOLLOWS = STAY | {"part", "batch", "person", "worked_out", "log", "session", "family_session", "family_try", "care_team", "place", "notice", "did_once", "device_sent", "outside", "addition", "library_aside", "ai_use"}          # tables that only ever follow from something in another one, or that say who looked. A table that isn't here is counted, so a new one can't be forgotten
def written(c):
    """Everything in a copy that a person put there: not the trial, not how it was set up and not what FAITH worked out by itself. What it is, how many, and the names of the people in it. It goes by who wrote each thing down and never by its number, because an agency's first patient and its first nurse get the numbers Ruth and Dana had."""
    by = "from part p join batch b using (batch_id) join person w on w.person_id = b.added_by where (w.kind <> 'part of FAITH' or b.typed_by is not null) and not (b.name = %s and b.batch_id = (select min(batch_id) from batch))"; who = "from person where kind = 'person' and person_id <> 'CODY' and person_id not in (select record_key from part join batch using (batch_id) where source = 'staff' and added_by = 'FAITH-LOADER')"
    l = [("person", c.execute(f"select count(*) n {who}").fetchone()["n"], [r["name"] for r in c.execute(f"select name {who} order by person_id limit 4").fetchall()]), ("library", c.execute("select count(*) n from library where added_by is not null").fetchone()["n"], []), ("outside", c.execute("select count(*) n from person where kind in ('family', 'office')").fetchone()["n"], [])]
    for r in c.execute(f"select p.source, count(distinct p.record_key) n {by} group by 1 order by 1", (FIRST,)).fetchall():
        l.append((r["source"], r["n"], [x["n"] for x in c.execute(f"select distinct concat_ws(' ', p.body->>'first', p.body->>'last') n {by} and p.source = 'patients' and p.body ? 'last' limit 4", (FIRST,)).fetchall()] if r["source"] == "patients" else []))
    # the size the founder reads at isn't the agency's work
    l += [(x, c.execute(f'select count(*) n from "{x}"' + (" where person_id <> 'CODY'" if x == "preference" else "")).fetchone()["n"], []) for x in tables(c) if x not in FOLLOWS]; order = {"patients": 0, "person": 1}; return sorted([x for x in l if x[1]], key=lambda x: (order.get(x[0], 2), x[0]))
def told(l): return ", ".join(f"{n:,} {(SAY.get(what) or ((w := what.replace('-', ' ').replace('_', ' ')) + ' record', w + ' records'))[n != 1]}" + (f" ({', '.join(who)}{' and more' if n > len(who) else ''})" if who else "") for what, n, who in l)
def ours(s):
    with db.connect(s, "owner") as c: return written(c)
def newest(c):
    """A number that's different when anything a person can write is different, so a change to a patient who's already on the list isn't missed."""
    one = lambda q: c.execute(q).fetchone()["n"]
    return [one("select max(part_id) n from part join batch b using (batch_id) join person w on w.person_id = b.added_by where w.kind <> 'part of FAITH' or b.typed_by is not null"), one("select md5(string_agg(concat_ws('|', person_id, name, role, branch, active, login, password_hash), '~' order by person_id)) n from person"), *(one(f'select md5(string_agg(x::text, chr(10) order by x::text)) n from "{x}" x') for x in sorted({*tables(c)} - FOLLOWS | {"library"}))]
def list_of(s):
    """What clear names before anybody types a thing: what people wrote, and how it stood at that moment."""
    with db.connect(s, "owner") as c: return written(c), newest(c)

# ---- Whose database it is, and what state it's in
def admin(): return psycopg.connect(cli.ADMIN, autocommit=True)
def state(s):
    """What's really there, whatever the settings say. gone: nothing. theirs: something by that name that another copy's settings made. half: it was never finished. trial: Ruth is in it. used: people have been in it. ready: whole, and nobody has.
    Every login a copy makes carries that copy's own number from the moment it exists, and the database belongs to one of them."""
    with admin() as a:
        logins = a.execute("select rolname, shobj_description(oid, 'pg_authid') from pg_roles where rolname = any(%s)", ([s["owner"], s["app"]],)).fetchall(); base = a.execute("select pg_get_userbyid(datdba) from pg_database where datname = %s", (s["db"],)).fetchone()
    if not logins and not base: return "gone"
    if any(says != cli.mark(s) for _, says in logins) or base and (base[0] != s["owner"] or s["owner"] not in [n for n, _ in logins]): return "theirs"
    if not base: return "half"
    with db.connect(s, "owner") as c:
        if not c.execute("select to_regclass('public.person') is not null and to_regclass('public.batch') is not null as y").fetchone()["y"] or not c.execute("select 1 from person where person_id = 'CODY'").fetchone(): return "half"
        if in_trial(c): return "trial"
        return "used" if written(c) or c.execute("select 1 from log limit 1").fetchone() or c.execute("select 1 from session limit 1").fetchone() else "ready"
def in_trial(c): return bool(c.execute("select 1 from batch where added_by = 'FAITH-LOADER' limit 1").fetchone())          # it goes in with the records, all at once, so it's there exactly when they are
THEIRS = "There's already a database by that name, and these settings didn't make it. Nothing in it was touched. If it's somebody else's, pick another short name. If you put back an old settings file, put back the one that was here after the last clear"
def door(s, open):
    """Shuts the app out while it's counted and cleared, so nobody can write something down in between. Or lets it back in."""
    with admin() as a:
        a.execute(sql.SQL("alter role {} " + ("login" if open else "nologin")).format(sql.Identifier(s["app"])))
        if not open: a.execute("select pg_terminate_backend(pid) from pg_stat_activity where datname = %s and usename = %s", (s["db"], s["app"]))
@contextlib.contextmanager
def alone():
    """One of these commands at a time on this machine."""
    os.makedirs(settings.HOME, mode=0o700, exist_ok=True)
    with open(os.path.join(settings.HOME, ".setup-lock"), "w") as h:
        try: fcntl.flock(h, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError: raise No("Another setup command is still running. Let it finish first") from None
        yield

def build(slug, name, st, **more):
    """An empty copy: its database, logins, keys and settings, the rules and the founder. What it's in the middle of is in the settings from the first moment, so stopping anywhere leaves something the same command can finish."""
    founder = secrets.token_urlsafe(9); s = cli.make(slug, name, setup=st, branches=[n for n, _ in st["branches"]], **more)
    with db.connect(s, "owner") as c:
        cli.start(c, st["at"], founder, but=(OURS,), new=True); b = c.execute("insert into batch(name, added_by) values (%s, 'CODY') returning batch_id", (FIRST,)).fetchone()["batch_id"]
        for n, towns in st["branches"]: c.execute("insert into part (source, record_key, branch, known_at, body, batch_id) values ('branches', %s, %s, '2000-01-01', %s, %s)", (n, n, Jsonb(dict(branch=n, towns="; ".join(towns), manager=None)), b))
    cli.finish(s, founder); return s
def remove(s, how=("gone", "half", "ready")):
    """Takes away what this copy's own settings made, looked at once more right before. Never anything else, and never a copy that somebody has been in."""
    if (now := state(s)) not in how: raise No(THEIRS if now == "theirs" else "Somebody has been in this copy, so nothing was taken away")
    cli.drop(s["slug"], keep=True)
def back(s):
    """A clear that was stopped before anything went. The app is let back in first, and only then does the note say it's over, so a copy never looks fine while its app is locked out."""
    door(s, True); return note(s, working=None, was=None, old=None)
def note(s, **more): s["setup"] = {k: v for k, v in dict(s["setup"], **more).items() if v is not None}; settings.save(s); return s
def stamp(): return datetime.now().astimezone().isoformat(timespec="seconds")
def tidy(t): return " ".join((t or "").split())
def whole(s, how): return how in ("ready", "used") and bool(s.get("founder_password"))

def open_(slug, name, branches=(), at=None):
    if not (name := tidy(name)): raise No("An agency needs a name")
    b = [(tidy(n), [tidy(t) for t in x.split(";") if t.strip()]) for n, _, x in (v.partition(":") for v in branches or ["Main"])]; settings.path(slug)
    if not all(n for n, _ in b): raise No("Every branch needs a name. Write them like \"North: Brayford; Anstey\"")
    if len({n.casefold() for n, _ in b}) < len(b): raise No("Two branches have the same name. Put all of a branch's towns in one, like \"North: Brayford; Anstey\"")
    with alone():
        if os.path.exists(settings.path(slug)):          # an open that stopped partway
            if (settings.load(slug).get("setup") or {}).get("working") != "open": raise No(f"There's already an agency with that short name. Run python3 -m faith.setup look {slug} to see what's in it")
            s = settings.load(slug); how = state(s)
            if how == "theirs": raise No(THEIRS)
            if how == "used": return note(s, working=None)          # it was whole, and somebody has been in it since. It's only marked as finished
            remove(s)
        try: return note(build(slug, name, dict(opened=stamp(), at=at or datetime.now().strftime("%Y-%m-%dT%H:%M"), branches=b, tried=[], cleared=[], working="open")), working=None)
        except cli.Taken as e: raise No(THEIRS) from e

def mine(slug):
    s = settings.load(slug)
    if not s.get("setup"): raise No("This copy wasn't opened as a new one, so it's left alone")
    return s
def must_be_mine(s):
    how = state(s)
    if how == "theirs": raise No(THEIRS)
    return how

def try_(slug):
    """Ruth, from the made-up agency, with its staff, offices, doctors and plans. The four branches come with her, because her record names them."""
    from .rules import library
    with alone():
        s = mine(slug); st = s["setup"]
        if st.get("working") in ("open", "clear"): raise No(f"It was never finished being {'opened' if st['working'] == 'open' else 'cleared'}. Run that again first")
        how = must_be_mine(s)
        if how == "trial" and st.get("working") != "try": raise No("There's already a trial in it")
        if how in ("gone", "half"): raise No("Its database isn't there, or isn't whole")
        got = dict(records=0, parts=0)
        if how != "trial":
            s["staff_password"] = s.get("staff_password") or secrets.token_urlsafe(9); note(s, working="try")
            try:
                with db.connect(s, "owner") as c:
                    c.execute("lock table part, batch, person, library in share row exclusive mode")          # somebody writing at this moment either gets in first and is seen, or waits
                    if l := written(c): raise No(f"There's already something in it: {told(l)}. Ruth only goes into an empty copy, so open another one for the trial with a short name of its own, like {slug[:25]}_trial")
                    c.execute("delete from part"); c.execute("delete from batch"); loader.rule_library(c, {r["kind"] for r in library.seed()} - {OURS})
                    loader.people(c, DATA, s["staff_password"]); got = loader.load(c, DATA, "FAITH-LOADER", "Ruth and the made-up people around her", only=ONE); c.execute("update agency_clock set now_at = '2026-06-16T10:30'"); cli.first_place(c)
                    if got["leaks"]: raise No("Something would show before it happened, so nothing went in")
            except Exception: s.pop("staff_password", None); note(s, working=None); raise
        s["branches"] = None; note(s, working=None, tried=[*st["tried"], stamp()]); return dict(records=got["records"], parts=got["parts"])

def clear(slug, typed=None, everything=False, seen=None):
    """The database is dropped and made again from nothing, with new logins and a new session key, so a sign-in or a copied password from the trial opens nothing. Files the trial took out go too, and a phone that was in it forgets it the next time it has a signal.
    Then every table is counted and searched. everything: what people wrote down in it goes as well. seen: what they were told that is, so nothing goes that was written after they read the list."""
    with alone():
        s = mine(slug); st = s["setup"]
        if typed is not None and plain(typed) != plain(s["name"]): raise No(f"That isn't the agency's name, so nothing was cleared. It's {s['name']}")
        if st.get("working") == "open": raise No("It was never finished being opened. Open it again")
        how, again = must_be_mine(s), st.get("working") == "clear"
        if how == "trial": empty_out(s, everything, seen); s = settings.load(slug); how = "gone"
        elif not again:
            if st.get("working") == "try": s.pop("staff_password", None); note(s, working=None)          # Ruth never got in, so it's as it was
            raise No("Its database isn't there, or isn't whole" if how in ("gone", "half") else f"There's no trial in it. What's in it is the agency's own: {told(l)}" if (l := ours(s)) else "There's no trial in it, so there's nothing to clear")
        if how == "used" and whole(s, how): return note(s, working=None, was=None, old=None)          # it was cleared, and only the last note was missing. Somebody has been in it since, and what they did stays
        if not whole(s, how):
            old = s["setup"].get("old"); remove(s); shutil.rmtree(os.path.join(exports(), slug), ignore_errors=True)
            s = build(slug, s["name"], dict(s["setup"], at=datetime.now().strftime("%Y-%m-%dT%H:%M")), cleared_copies=list(dict.fromkeys([*s.get("cleared_copies", []), *([old["copy"]] if old and old.get("copy") else [])])))
        from .leave import refused          # the trial's own logins, tried once more
        st = s["setup"]; now, found = {t: n for t, n in left(s).items() if t not in ("part", "batch")}, traces(s); shut = {w: refused(st["old"], w) or anybody(s, w) for w in ("owner", "app")}
        if now or found or not all(shut.values()) or os.path.exists(os.path.join(exports(), slug)): raise No(f"It isn't empty: {now or found or shut or 'files it took out are still there'}. Run the same command again")
        return note(s, working=None, was=None, old=None, cleared=[*st["cleared"], dict(at=stamp(), was=st.get("was"), tables=len(inside(s)), old_logins=shut)])
ANY = "This database asks nobody on this machine for a password, so an old one proves nothing"
def anybody(s, who):
    """Some databases let anybody on the same machine in without looking at the password. Then the trial's old password still opens it, and so does any other."""
    from .leave import refused
    return "" if refused(dict(s, **{who + "_password": secrets.token_urlsafe(9)}), who) else ANY
def plain(t): return tidy(t).translate({0x2018: "'", 0x2019: "'", 0x201c: '"', 0x201d: '"', 0x2013: "-", 0x2014: "-"}).casefold()          # typed on a keyboard, a curly quote is a straight one
def unnamed(s, l): return f"Nothing was cleared. Since the trial went in, people wrote down {told(l)}. FAITH can't tell practice from your own work. If none of it is worth keeping, run python3 -m faith.setup clear {s['slug']} everything"
def empty_out(s, everything, seen):
    """The one step nothing comes back from. The app is shut out first and what people wrote is counted after that. If any of it hasn't been named and agreed to, the app is let back in and nothing has changed."""
    note(s, working="clear")
    try:
        door(s, False); l, at = list_of(s)
        if l and not everything: raise No(unnamed(s, l))
        if seen is not None and (l, at) != seen: raise No(f"Nothing was cleared. Something was written down or changed while you were typing. Now it's {told(l)}")
    except BaseException:
        from .leave import refused
        try: back(s)
        except psycopg.Error: refused(s, "app") or note(s, working=None)          # it can't be let back in right now. Unless it never went out, the note goes on saying so, and the next clear that says no does this
        raise
    was = left(s); note(s, was={t: was[t] for t in ("part", "log", "person", "session") if t in was}, old={k: s.get(k) for k in ("slug", "host", "port", "db", "owner", "app", "owner_password", "app_password", "copy")}); remove(s, ("trial",))
def exports():
    from . import leave
    return leave.HOME

def real(s):
    """What stands between this copy and a real patient. Nothing in this version turns them on, so this list is never empty."""
    n = left(s); made = sum(n.get(t, 0) for t in ("part", "person")) if traces(s) else 0
    with db.connect(s, "owner") as c: start = c.execute("select count(*) n from library l where source = %s and not exists (select 1 from library x where (x.kind, x.item_id) = (l.kind, l.item_id) and x.version > l.version)", (loader.UNSET,)).fetchone()["n"]
    return [w for w in (f"{made:,} made-up records and people are still in it" if made else "", f"{start} rules are still FAITH's starting numbers. The agency hasn't set its own" if start else "", "The database lets anybody on this machine in without a password" if anybody(s, "app") else "", "The founder hasn't said yes to real patients", "No health privacy agreement is on file with any company", "Nobody outside has tested FAITH", "The health privacy lawyer hasn't read the texts and calls") if w]

def warn(l): return "Everything in this copy goes for good" + (f", and so does what people wrote down since the trial went in: {told(l)}" if l else "") + ".\nWhat's still waiting on somebody's phone can't be counted from here. Have everyone who tried it open FAITH with a signal first.\n"
def look(slug):
    """What's in a copy and what stands between it and a real patient, for the person who opened it."""
    s = mine(slug); how = state(s); w = s["setup"].get("working"); says = {"gone": "Its database isn't there.", "half": "It was never finished.", "theirs": THEIRS + ".", "ready": "It's empty, and nobody has signed in yet.", "trial": "There's a trial in it.", "used": "There's no trial in it."}[how]
    out = [f"{s['name']}. {says}" + (f" It stopped partway. Run python3 -m faith.setup {w} {slug} again." if w else "")]
    if how in ("trial", "used", "ready"): l = ours(s); n = left(s); out += [f"Written down by people{' since the trial went in' if how == 'trial' else ''}: {told(l) or 'nothing'}.", f"Rows in it: {sum(n.values()):,} in {len(n)} tables.", "Before a real patient can go in:", *(f"  - {x}." for x in real(s))]
    return "\n".join(out)
def ask(slug, everything):
    """What goes is said before anybody types the name, and it's that list and nothing newer that goes."""
    s = mine(slug)
    if state(s) != "trial": return clear(slug)          # there's nothing of anybody's to agree to: it finishes one that was stopped, or says why there's nothing to clear
    seen = list_of(s); l = seen[0]
    if l and not everything:
        with alone():
            if s["setup"].get("working") == "clear": back(s)
        raise No(unnamed(s, l))
    return clear(slug, input(warn(l) + f"To clear it, type the agency's name, {s['name']}: "), everything, seen)
def name_(slug, to):
    if not (to := tidy(to)): raise No("An agency needs a name")
    with alone():
        s = mine(slug)
        if s["setup"].get("working"): raise No(f"It stopped partway. Run python3 -m faith.setup {s['setup']['working']} {slug} again first")
        must_be_mine(s); s["name"] = to; settings.save(s); return s
def main(a):
    if not a or len(a) < 2 or a[0] == "open" and len(a) < 3 or a[0] == "clear" and a[2:] not in ([], ["everything"]) or a[0] == "name" and len(a) != 3: sys.exit(__doc__)
    what = {"open": lambda: open_(a[1], a[2], a[3:]), "try": lambda: try_(a[1]), "clear": lambda: ask(a[1], a[2:] == ["everything"]), "look": lambda: look(a[1]), "name": lambda: name_(a[1], a[2])}.get(a[0])
    if not what: sys.exit(__doc__)
    r = what(); used = a[0] in ("open", "clear") and state(r) == "used"
    print("It was already finished, and somebody has been using it since. Nothing in it was changed." if used else {"open": f"It's empty and ready. The founder's sign-in is in {settings.path(a[1])}", "try": f"Ruth is in. Run FAITH_AGENCY={a[1]} python3 -m faith.serve", "clear": f"It's empty again, and every table was counted and searched. The founder has a new password. It's in {settings.path(a[1])}. If FAITH was running, stop it and start it again.", "look": r, "name": f"It's {isinstance(r, dict) and r['name']} now. If FAITH was running, stop it and start it again."}[a[0]])
    if a[0] == "clear" and not used and ANY in r["setup"]["cleared"][-1]["old_logins"].values(): print(ANY + ". Fix that before real work goes in.")
if __name__ == "__main__":
    try: main(sys.argv[1:])
    except (No, ValueError) as e: sys.exit(f"{e}.")
    except FileNotFoundError: sys.exit("There's no agency with that short name.")
    except psycopg.OperationalError as e: sys.exit(f"The database didn't answer, so nothing was done past that point. Run the same command again. ({str(e).strip().splitlines()[-1]})")
