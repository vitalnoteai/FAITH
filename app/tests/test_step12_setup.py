# last: it opens and drops agencies of its own, and needs the machine's attention for Ruth's walk
"""HH-718 and the end of step 12: a new agency's copy from the same code, tried with Ruth and then cleared.

A new copy has a database, logins, keys and settings of its own. Ruth goes in and is walked with no hands on the database (HH-717). Then every made-up thing goes, and each table is counted and searched for every made-up name."""
import json, os, re, subprocess, sys
from datetime import datetime
import psycopg, pytest
from werkzeug.security import generate_password_hash
from conftest import Person, turn
from faith import cli, db, leave, line, loader, settings, setup, web
import test_every_button as T

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SLUGS = [f"new{os.getpid() % 10000}{x}" for x in "ab"]

@pytest.fixture(scope="module", autouse=True)
def ours():
    """This file is about the lock itself, so it has the machine's setup command to itself the whole way."""
    with turn(): yield
@pytest.fixture(scope="module")
def two():
    """Two new agencies from this one set of code."""
    out = [setup.open_(SLUGS[0], "Quillfeather Home Health", ["Coast: Brayford; Anstey", "Hills: Tarn Edge"]), setup.open_(SLUGS[1], "Marrowstone Home Health")]
    yield out
    for x in SLUGS:
        if os.path.exists(settings.path(x)): cli.drop(x)
def again(s): return settings.load(s["slug"])

def test_every_command_the_readme_lists_works_when_its_typed():
    """Every other test calls what's behind a command. Here each one is typed the way the README has it, and none of them may end in Python's own error."""
    slug, name = SLUGS[0][:-1] + "t", "Thornbury Home Health"; readme = open(os.path.join(APP, "README.md"), encoding="utf-8").read(); listed = set(re.findall(r"^python3 -m faith\.setup (\w+)", readme, re.M)); done = set()
    def typed_(*a, answer="", code=0, m="faith.setup", **env):
        r = subprocess.run([sys.executable, "-m", m, *a], cwd=APP, env={k: v for k, v in dict(os.environ, **env).items() if v is not None}, input=answer, capture_output=True, text=True, timeout=300); said = r.stdout + r.stderr
        assert r.returncode == code and "Traceback" not in said, (a, said[-900:]); done.add(a[0] if a and m == "faith.setup" and not code else None); return said
    try:
        assert "It's empty and ready" in typed_("open", slug, name, "Coast: Brayford; Anstey") and "nobody has signed in yet" in typed_("look", slug) and f"Ruth is in. Run FAITH_AGENCY={slug}" in typed_("try", slug) and "There's a trial in it" in typed_("look", slug)
        assert "It's empty again" in typed_("clear", slug, answer=name + "\n") and "nothing to clear" in typed_("clear", slug, code=1) and "It's Thornbury Home Care now" in typed_("name", slug, "Thornbury Home Care") and "Thornbury Home Care. " in typed_("look", slug)
        assert done - {None} == listed == {"open", "try", "look", "clear", "name"}          # one the README adds has to be typed here too
        for m, use in (("faith.setup", "faith.setup open SLUG"), ("faith.cli", "faith.cli create SLUG"), ("faith.leave", "faith.leave export SLUG"), ("faith.connector", "faith.connector load MAPPING"), ("exam", "exam check"), ("faith.serve", "FAITH_AGENCY=slug")): assert use in typed_(code=1, m=m, FAITH_AGENCY=None)          # typed with nothing after it, a command says how it's used
        nobody = "nobody" + slug; assert "no agency with that short name" in typed_(m="faith.serve", code=1, FAITH_AGENCY=nobody)
        for m, *a in (("faith.setup", "look", nobody), ("faith.cli", "drop", nobody), ("faith.leave", "export", nobody), ("faith.leave", "load", "/no/such/folder", nobody, "Nobody"), ("faith.connector", "look", "juniper-shoals", "/no/such/folder"), ("exam", "check", "/no/such.csv")): typed_(*a, m=m, code=1)
        assert not os.path.exists(settings.path(nobody))
    finally: cli.drop(slug)

def test_a_new_copy_starts_with_the_rules_the_founder_and_nobody_else(two):
    for s, branches in zip(two, (2, 1)):
        n = setup.inside(s); assert (n["person"], n["part"], n["care_team"], n["session"], n["worked_out"], n["log"]) == (0, branches, 0, 0, 0, 0) and n["library"] > 100 and n["access_rule"] > 1000 and setup.traces(s) == []
    p = Person(two[0], "cody", two[0]["founder_password"]); assert "Quillfeather" in p.text("/more") and "No patients here yet." in p.text("/patients") and p.get("/patients/MU-0001").status_code == 404 and p.get("/operations/schedule").status_code == 200
    with db.connect(two[0], "owner") as c:
        assert not c.execute("select 1 from library where kind = 'payer rule'").fetchone()          # what the made-up agency agreed with its plans stays there
        assert not c.execute("select 1 from library where source like 'Agency policy%'").fetchone() and (n := c.execute("select count(*) n from library where source = %s and approved_by is null and exact_words is null", (loader.UNSET,)).fetchone()["n"]) == 8          # and so do its policies. The numbers stay as a start, and say nobody here has set them
    assert any(x.startswith("8 rules are still FAITH's starting numbers") for x in setup.real(two[0])) and "Written down by people: nothing." in (l := setup.look(SLUGS[0])) and "The founder hasn't said yes to real patients" in l and "{" not in l

def test_a_branch_with_nobody_in_it_never_says_somebody_has_the_line(two):
    """By day the line goes to the branch's patient care manager. A new agency hasn't got one, at ten in the morning or at ten at night."""
    with db.connect(two[1], "owner") as c:
        for hour in (10, 22):
            v = line.covered(c, "North", datetime(2026, 12, 28, hour)); assert v["state"] == "Not covered" and v["who"] is None and v["missing"] and v["why"], hour
            assert all(x is None for x in v["route"].values()), (hour, v["route"])

def test_every_button_works_on_the_first_day_when_nobody_is_in_it():
    """The made-up agency has a thousand patients, so a page that breaks when there are none never broke there. This copy has a founder and nobody else, and everything the founder can reach is opened and pressed."""
    slug = SLUGS[0][:-1] + "e"; s = setup.open_(slug, "Emptyfold Home Health")
    try: wrong, pages, presses = T.walk(Person(s, "cody", s["founder_password"])); print(pages, "pages", presses, "presses"); assert not wrong and pages > 400, "\n".join(map(str, wrong[:20]))
    finally: cli.drop(slug)

def test_two_agencies_share_the_code_and_nothing_else(two):
    a, b = two; assert not {a[k] for k in ("db", "owner", "app", "owner_password", "app_password", "session_key", "founder_password")} & {b[k] for k in ("db", "owner", "app", "owner_password", "app_password", "session_key", "founder_password")}
    for who in ("app", "owner"):          # each login, tried on the other one's database
        with pytest.raises(psycopg.OperationalError): psycopg.connect(host=a["host"], port=a["port"], dbname=b["db"], user=a[who], password=a[who + "_password"], connect_timeout=5)
    with db.connect(a) as c:
        for q in (f"create extension dblink", f"select * from {b['db']}.public.part", f"set role {b['app']}", "select pg_read_file('/etc/passwd')", "copy (select 1) to program 'id'"):
            with pytest.raises(psycopg.Error): c.execute(q)
            c.rollback()
    p = Person(a, "cody", a["founder_password"]); t = p.c.get_cookie("faith_session").value; other = web.make(b["slug"]).test_client(); other.set_cookie("faith_session", t); assert other.get("/patients").status_code == 302          # signed in to one is a stranger at the other
    assert other.post("/sign-in", data=dict(login="cody", password=a["founder_password"])).status_code != 302 or other.get("/patients").status_code == 302
    for u in ("/patients?agency=" + b["slug"], "/more?slug=" + b["slug"], f"/patients/..%2f{b['slug']}"): assert "Marrowstone" not in p.text(u)
    assert "Marrowstone" not in p.c.get("/patients", headers={"Host": b["slug"] + ".example", "X-Forwarded-Host": b["slug"], "X-Agency": b["slug"]}).get_data(as_text=True)

def test_ruth_runs_on_the_new_copy_with_no_hands_on_the_database(two):
    got = setup.try_(SLUGS[0]); assert got["parts"] > 5000; s = again(two[0])
    with db.connect(s, "owner") as c: assert [r["p"] for r in c.execute("select distinct patient_id p from part where patient_id is not null").fetchall()] == ["MU-0001"] and not c.execute("select 1 from part where patient_id is null and body::text ~ 'MU-[0-9]{4}' limit 1").fetchone()
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short", "tests/test_step11_ruth.py"], cwd=APP, env=dict(os.environ, FAITH_A=SLUGS[0], PYTHONDONTWRITEBYTECODE="1"), capture_output=True, text=True, timeout=900)
    assert r.returncode == 0 and re.search(r"\d+ passed", r.stdout) and "skipped" not in r.stdout, r.stdout[-3000:]
    with pytest.raises(setup.No, match="already a trial in it"): setup.try_(SLUGS[0])
    assert setup.ours(s) == []          # everybody who was in it only looked, and moved the clock
    assert any("made-up records" in x for x in setup.real(s)) and setup.traces(s)

def test_then_every_made_up_thing_is_gone_and_the_trials_keys_open_nothing(two):
    s = again(two[0]); p = Person(s, "emp-001", s["staff_password"]); assert p.get("/patients/MU-0001").status_code == 200; token = p.c.get_cookie("faith_session").value
    with pytest.raises(setup.No, match="isn't the agency's name"): setup.clear(SLUGS[0], "Marrowstone Home Health")
    assert setup.left(s).get("part", 0) > 5000          # a wrong name cleared nothing
    new = setup.clear(SLUGS[0], "Quillfeather  Home Health"); n = setup.inside(new); start = setup.inside(two[1])
    assert {t for t, x in n.items() if x and t not in setup.STAY} == {"part", "batch"} and n["part"] == 2 and {t: n[t] for t in setup.STAY} == {t: start[t] for t in setup.STAY} and setup.traces(new) == []
    c = web.make(SLUGS[0]).test_client(); c.set_cookie("faith_session", token); assert c.get("/patients").status_code == 302          # the nurse who was signed in during the trial
    for login, word in (("emp-001", s["staff_password"]), ("cody", s["founder_password"])): c.post("/sign-in", data=dict(login=login, password=word)); assert c.get("/patients").status_code == 302, login
    for who in ("app", "owner"):
        with pytest.raises(psycopg.OperationalError): db.connect(s, who)
    assert Person(new, "cody", new["founder_password"]).get("/patients").status_code == 200 and "staff_password" not in new and new["setup"]["cleared"][-1]["was"]["part"] > 5000 and new["session_key"] != s["session_key"] and not any("made-up" in x for x in setup.real(new))
    assert setup.real(new)          # empty isn't the same as allowed. Real patients still wait for people to say yes

def test_only_a_copy_opened_as_a_new_one_can_be_cleared(a):
    before = setup.inside(a)["part"]
    for f in (setup.clear, setup.try_):
        with pytest.raises(setup.No, match="left alone"): f(a["slug"])
    assert setup.inside(a)["part"] == before
    with pytest.raises(setup.No, match="already an agency"): setup.open_(a["slug"], "Another")

# ---- What the reviewer got past the first version of this

def put(s, source, key, body, pid=None, branch="Main"):
    with db.connect(s, "owner") as c: b = c.execute("insert into batch(name, added_by) values ('Typed in', 'CODY') returning batch_id").fetchone()["batch_id"]; c.execute("insert into part (source, record_key, patient_id, branch, known_at, body, batch_id) select %s, %s, %s, %s, now_at, %s, %s from agency_clock", (source, key, pid, branch, json.dumps(body), b))
def hire(s, name="Nora Ashbridge", key="EMP-001", login="nora", word="made-up-pass-1", branch="Main"):
    with db.connect(s, "owner") as c: c.execute("insert into person(person_id, name, role, branch, kind, login, password_hash) values (%s, %s, 'RN', %s, 'person', %s, %s)", (key, name, branch, login, generate_password_hash(word)))

def test_an_agencys_own_work_is_never_cleared_without_being_named(two):
    """This one is in use and was never tried. The other was tried, and somebody added a patient of their own to the trial."""
    s = again(two[1]); hire(s); put(s, "patients", "MU-0001", dict(patient_id="MU-0001", first="Their", last="Own", branch="Main"), "MU-0001"); n = setup.inside(s)["part"]
    with pytest.raises(setup.No, match=r"no trial in it. What's in it is the agency's own: 1 patient \(Their Own\), 1 person \(Nora Ashbridge\)"): setup.clear(SLUGS[1], "Marrowstone Home Health")
    assert setup.inside(s)["part"] == n and not any("made-up records" in x for x in setup.real(s))          # and its own first patient, whose number is the one Ruth had, isn't taken for her
    with pytest.raises(setup.No, match="already something in it"): setup.try_(SLUGS[1])
    setup.try_(SLUGS[0]); s = again(two[0]); put(s, "patients", "MU-0002", dict(patient_id="MU-0002", first="Their", last="Own", branch="North"), "MU-0002", "North"); hire(s, key="EMP-900", login="own", branch="North"); n = setup.inside(s)["part"]
    with pytest.raises(setup.No, match=r"Nothing was cleared. Since the trial went in, people wrote down 1 patient \(Their Own\), 1 person \(Nora Ashbridge\)"): setup.clear(SLUGS[0], "Quillfeather Home Health")
    seen = setup.list_of(s); put(s, "visits", "V-1", dict(visit_id="V-1", patient_id="MU-0001"), "MU-0001", "North")
    with pytest.raises(setup.No, match="while you were typing. Now it's .*1 visit"): setup.clear(SLUGS[0], "Quillfeather Home Health", True, seen)          # they agreed to a list, and it's longer now
    assert setup.inside(s)["part"] == n + 1 and Person(again(s), "own", "made-up-pass-1").get("/patients").status_code == 200          # and it's as it was, with everybody let back in

def test_clearing_stopped_halfway_is_picked_up_and_what_the_trial_took_out_goes_too(two, monkeypatch):
    """The copy from the test before, whose own things are now named and let go. The machine stops at each step in turn."""
    out = os.path.join(leave.HOME, SLUGS[0], "20260616-1"); os.makedirs(out); open(os.path.join(out, "patients.csv"), "w").write("MU-0001,Ruth\n"); old = again(two[0]); real = cli.make, cli.finish
    def dies(*a, **k): raise KeyboardInterrupt
    monkeypatch.setattr(cli, "make", dies)
    with pytest.raises(KeyboardInterrupt): setup.clear(SLUGS[0], "Quillfeather Home Health", True)
    with pytest.raises(setup.No, match="never finished"): setup.try_(SLUGS[0])
    with pytest.raises(SystemExit, match="never finished being cleared"): web.make(SLUGS[0])          # nobody gets into it halfway
    monkeypatch.setattr(cli, "make", real[0]); monkeypatch.setattr(cli, "finish", dies)
    with pytest.raises(KeyboardInterrupt): setup.clear(SLUGS[0], "Quillfeather Home Health")
    monkeypatch.setattr(cli, "finish", real[1]); new = setup.clear(SLUGS[0], "Quillfeather Home Health"); assert setup.traces(new) == [] and new["setup"]["cleared"][-1]["was"]["part"] > 5000 and not {"working", "was"} & {k for k, v in new["setup"].items() if v} and old["copy"] in new["cleared_copies"] and not os.path.exists(os.path.dirname(out))
    p = Person(new, "cody", new["founder_password"]); assert p.get("/patients").status_code == 200 and "Quillfeather" in p.text("/more")
    with pytest.raises(setup.No, match="nothing to clear"): setup.clear(SLUGS[0], "Quillfeather Home Health")
    monkeypatch.setattr(cli, "finish", dies); slug = SLUGS[0] + "c"          # and the same for opening one
    try:
        with pytest.raises(KeyboardInterrupt): setup.open_(slug, "Tansy  Ridge Home Health", ["Coast: Ellingsworth Falls"])
        monkeypatch.setattr(cli, "finish", real[1]); s = setup.open_(slug, "Tansy  Ridge Home Health", ["Coast: Ellingsworth Falls"]); assert s["name"] == "Tansy Ridge Home Health" and setup.traces(s) == []          # a town that happens to have a made-up patient's name isn't that patient
    finally: monkeypatch.setattr(cli, "finish", real[1]); cli.drop(slug)

def test_nothing_an_agency_did_goes_because_a_command_was_run_twice_or_from_the_wrong_place(tmp_path, monkeypatch):
    """The second reviewer lost an agency's patients and staff in five ways, and each one is here."""
    slug = SLUGS[0][:-1] + "d"; name = "Marrow Creek Home Health"; home = settings.HOME; s = setup.open_(slug, name)
    count = lambda: setup.inside(again(s))["part"]
    try:
        hire(s, name="Ida Fennimore"); put(s, "patients", "MU-0001", dict(patient_id="MU-0001", first="Their", last="Own", branch="Main"), "MU-0001"); n = count()
        monkeypatch.setattr(settings, "HOME", str(tmp_path / "another-machine"))          # somebody else picks the same short name, with settings of their own and the same database
        for _ in range(2):
            with pytest.raises(setup.No, match="these settings didn't make it. Nothing in it was touched"): setup.open_(slug, "Somebody Else")
        assert not os.path.exists(settings.path(slug)); os.makedirs(settings.HOME, exist_ok=True); settings.create(slug, "Somebody Else", setup=dict(working="clear", tried=[], cleared=[], branches=[["Main", []]], opened="", at="2026-06-16"))          # and even settings that say they were in the middle of clearing it
        with pytest.raises(setup.No, match="these settings didn't make it"): setup.clear(slug, "Somebody Else", True)
        monkeypatch.setattr(settings, "HOME", home); assert count() == n and setup.state(s) == "used"
        s["setup"]["working"] = "open"; settings.save(s)          # it stopped right before its last line, and people used it. Opening it again only finishes it
        with pytest.raises(SystemExit, match="never finished being opened"): web.make(slug)
        assert setup.open_(slug, name)["copy"] == s["copy"] and count() == n and "working" not in again(s)["setup"]
        s = again(s); s["setup"]["working"] = "clear"; settings.save(s); assert setup.clear(slug, name)["copy"] == s["copy"] and count() == n          # and the same for clearing
        s = again(s); s["setup"]["working"] = "try"; settings.save(s)          # a trial that never went in
        with pytest.raises(setup.No, match="1 patient"): setup.try_(slug)
        with pytest.raises(setup.No, match="agency's own: 1 patient"): setup.clear(slug, name, True)
        with pytest.raises(setup.No, match="Somebody has been in this copy"): setup.remove(again(s))          # the last look, right before anything is taken away
        assert count() == n and web.make(slug)
    finally: monkeypatch.setattr(settings, "HOME", home); cli.drop(slug)
def test_a_clear_that_cant_start_changes_nothing_and_one_that_stops_lets_nobody_in(monkeypatch):
    slug = SLUGS[0][:-1] + "f"; name = "Alder Fold Home Health"; setup.open_(slug, name); setup.try_(slug); s = settings.load(slug); real = cli.ADMIN, cli.drop
    try:
        monkeypatch.setattr(cli, "ADMIN", "host=127.0.0.1 port=1 user=nobody dbname=postgres")
        with pytest.raises(psycopg.OperationalError): setup.clear(slug, name)
        monkeypatch.setattr(cli, "ADMIN", real[0]); assert "working" not in settings.load(slug)["setup"] and Person(s, "emp-001", s["staff_password"]).get("/patients").status_code == 200
        def dies(*a, **k): raise KeyboardInterrupt
        monkeypatch.setattr(cli, "drop", dies)
        with pytest.raises(KeyboardInterrupt): setup.clear(slug, name)
        monkeypatch.setattr(cli, "drop", real[1])
        with pytest.raises(psycopg.OperationalError): db.connect(s, "app")          # an app that was already running can't write anything down while it's half cleared
        with pytest.raises(SystemExit, match="never finished being cleared"): web.make(slug)
        put(s, "patients", "MU-0002", dict(patient_id="MU-0002", first="Their", last="Own", branch="North"), "MU-0002", "North")          # somebody got one in anyway. The next try finds it, stops, and opens the door again
        with pytest.raises(setup.No, match=r"1 patient \(Their Own\)"): setup.clear(slug, name)
        assert Person(settings.load(slug), "emp-001", s["staff_password"]).get("/patients").status_code == 200
        monkeypatch.setattr(leave, "refused", lambda old, who: "" if old["copy"] == s["copy"] else "no")          # a login from the trial that still opens something means it isn't finished
        with pytest.raises(setup.No, match="It isn't empty"): setup.clear(slug, name, True)
        monkeypatch.undo(); assert settings.load(slug)["setup"]["working"] == "clear"
        new = setup.clear(slug, name, True); assert setup.traces(new) == [] and all(new["setup"]["cleared"][-1]["old_logins"].values()) and s["copy"] in new["cleared_copies"] and "old" not in new["setup"]
        left = settings.path(slug) + ".999999.abcd1234.new"; open(left, "w").write("{}"); settings.save(new); assert not os.path.exists(left)          # half a save, with passwords in it, from a machine that stopped
    finally: monkeypatch.undo(); cli.drop(slug)

# ---- What the third reviewer got past it, each one from the command itself

def typed(monkeypatch, words, first=lambda: None):
    """What somebody types when they're asked, and what they were asked."""
    asked = []; monkeypatch.setattr("builtins.input", lambda p: (asked.append(p), first(), words)[-1]); return asked
def test_a_clear_that_was_stopped_never_leaves_the_work_locked_away(monkeypatch, capsys):
    slug = SLUGS[0][:-1] + "g"; name = "St. Brennan\u2019s Home Health"; setup.open_(slug, name); setup.try_(slug); s = settings.load(slug); real = cli.drop, setup.door; put(s, "patients", "MU-0002", dict(patient_id="MU-0002", first="Their", last="Own", branch="North"), "MU-0002", "North")
    def dies(*a, **k): raise KeyboardInterrupt
    def in_(): return Person(settings.load(slug), "emp-001", s["staff_password"]).get("/patients").status_code
    try:
        asked = typed(monkeypatch, "st. brennan's home  health"); monkeypatch.setattr(cli, "drop", dies)
        with pytest.raises(KeyboardInterrupt): setup.main(["clear", slug, "everything"])
        assert "1 patient (Their Own)" in asked[0] and name in asked[0] and "somebody's phone" in asked[0]          # a straight quote is fine where the name has a curly one
        with pytest.raises(psycopg.OperationalError): db.connect(s, "app")
        monkeypatch.setattr(cli, "drop", real[0])
        with pytest.raises(setup.No, match="Nothing was cleared"): setup.main(["clear", slug])
        assert len(asked) == 1 and in_() == 200 and "working" not in settings.load(slug)["setup"] and setup.told(setup.ours(s)) == "1 patient (Their Own)"          # saying no put it all back
        def half(s_, open): real[1](s_, open) if not open else (_ for _ in ()).throw(psycopg.OperationalError("gone"))          # the database goes away right as the app is let back in
        monkeypatch.setattr(setup, "door", half); typed(monkeypatch, "Somebody Else")
        with pytest.raises(setup.No, match="while you were typing"): setup.clear(slug, name, True, ([], []))
        assert settings.load(slug)["setup"]["working"] == "clear"          # it never looks fine while the app is locked out
        monkeypatch.setattr(setup, "door", real[1])
        with pytest.raises(setup.No, match="Nothing was cleared"): setup.main(["clear", slug])
        assert in_() == 200
        def edit(): put(s, "patients", "MU-0002", dict(patient_id="MU-0002", allergies="Penicillin", phone="555-0199"), "MU-0002", "North")
        typed(monkeypatch, name, edit)
        with pytest.raises(setup.No, match="written down or changed while you were typing"): setup.main(["clear", slug, "everything"])          # the same patient, with something new about them
        typed(monkeypatch, "Somebody Else")
        with pytest.raises(setup.No, match="It's St. Brennan"): setup.main(["clear", slug, "everything"])
        assert in_() == 200; c = web.make(slug).test_client(); typed(monkeypatch, name); capsys.readouterr(); setup.main(["clear", slug, "everything"]); said = capsys.readouterr().out; new = settings.load(slug)
        assert settings.path(slug) in said and "stop it and start it again" in said and setup.traces(new) == []
        r = c.post("/sign-in", data=dict(login="cody", password=new["founder_password"])); assert r.status_code == 503 and "Stop FAITH and start it again" in r.get_data(as_text=True)          # an app nobody restarted says what's wrong
        monkeypatch.setattr(leave, "refused", lambda old, who: ""); assert any("without a password" in x for x in setup.real(new))
    finally: monkeypatch.undo(); cli.drop(slug)
def test_every_no_says_what_to_do_next(monkeypatch, capsys):
    slug = SLUGS[0][:-1] + "h"
    for b in (["North: Brayford", " north : Anstey"], [" : Brayford"], ["North: Brayford", ""]):
        with pytest.raises(setup.No, match="Two branches have the same name|Every branch needs a name"): setup.open_(slug, "Fennel Home Health", b)
    with pytest.raises(ValueError, match="2 to 31"): setup.open_("a", "Fennel Home Health")
    assert not os.path.exists(settings.path(slug)); s = setup.open_(slug, "Fenel Home Health", ["North: Brayford"])
    try:
        setup.main(["name", slug, "Fennel  Home Health"]); assert "Fennel Home Health now" in capsys.readouterr().out; s = settings.load(slug); p = Person(s, "cody", s["founder_password"]); assert "Fennel Home Health" in p.text("/more") and "Fenel" not in p.text("/more")
        assert p.post("/account/preferences", size="Large").status_code == 302 and rows_of(s, "preference") == 1; setup.try_(slug)          # the size the founder reads at doesn't stand in the way of a trial
        def never(p): raise AssertionError("asked before looking")
        asked = typed(monkeypatch, "Fennel Home Health"); setup.main(["clear", slug]); assert len(asked) == 1; monkeypatch.setattr("builtins.input", never)
        with pytest.raises(setup.No, match="nothing to clear"): setup.main(["clear", slug])
        s = settings.load(slug); hire(s); put(s, "patients", "MU-0001", dict(patient_id="MU-0001", first="Their", last="Own", branch="North"), "MU-0001", "North")
        with pytest.raises(setup.No, match="agency's own: 1 patient"): setup.main(["clear", slug])
        with pytest.raises(setup.No, match=f"open another one for the trial.*{slug}_trial"): setup.main(["try", slug])
        with pytest.raises(setup.No, match=f"faith.setup look {slug}"): setup.open_(slug, "Another")
    finally: monkeypatch.undo(); cli.drop(slug)
def rows_of(s, t):
    with db.connect(s, "owner") as c: return c.execute(f'select count(*) n from "{t}"').fetchone()["n"]
def test_two_machines_with_one_database_never_take_each_others_agency(tmp_path, monkeypatch):
    slug = SLUGS[0][:-1] + "i"; home, there = settings.HOME, str(tmp_path / "another-machine"); create = settings.create; first = []
    def both(*a, **k):          # the first machine finishes while the second is between looking and making
        s = create(*a, **k)
        if settings.HOME == there and not first: settings.HOME = home; first.append(setup.open_(slug, "First Home Health")); settings.HOME = there
        return s
    monkeypatch.setattr(settings, "create", both); monkeypatch.setattr(settings, "HOME", there)
    try:
        with pytest.raises(setup.No, match="these settings didn't make it"): setup.open_(slug, "Second Home Health")
        assert not os.path.exists(settings.path(slug)); create(slug, "Second Home Health")
        with pytest.raises(cli.Taken, match="belongs to another copy of FAITH"): cli.drop(slug)
        assert setup.state(first[0]) == "ready" and os.path.exists(settings.path(slug))
    finally: monkeypatch.setattr(settings, "HOME", home); cli.drop(slug)
