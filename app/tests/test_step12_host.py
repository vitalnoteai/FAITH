"""The practice agency at an address on the internet (faith/host.py, host/). It's built on the first start, kept after that, and the founder gets in with a password that's good once."""
import os, re, subprocess, sys
import psycopg, pytest
from conftest import Person
from faith import cli, db, host, serve, settings, web

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); TOP = os.path.dirname(APP); SLUG = f"host{os.getpid() % 10000}"; FIRST, OWN = "a-first-password-1234", "seven quiet herons"
read = lambda *p: open(os.path.join(*p), encoding="utf-8").read()

@pytest.fixture(scope="module")
def up():
    yield host.ready(SLUG, FIRST)
    if os.path.exists(settings.path(SLUG)): cli.drop(SLUG)
def door(): web.fails.clear(); return web.make(SLUG).test_client()
def new(word): host.ready(SLUG, word); return door()
def count(q, *a):
    with db.connect(settings.load(SLUG), "owner") as c: return c.execute(q, a).fetchone()["n"]

def test_the_first_start_builds_it_and_the_next_one_keeps_what_people_did(up, capsys):
    assert count("select count(distinct record_key) n from part where source = 'patients'") == 1000 and count("select count(*) n from worked_out") > 1000          # worked out before anybody is let in
    with db.connect(up, "owner") as c: c.execute("insert into place (name, clock_at, part_id, aside, team, saved_by) select 'Mine', now_at, 0, '{}', '[]', 'CODY' from agency_clock")
    made = settings.load(SLUG)["copy"]; capsys.readouterr(); host.ready(SLUG, FIRST); said = capsys.readouterr().out
    assert "Building" not in said and "new first password" not in said and settings.load(SLUG)["copy"] == made and count("select count(*) n from place where name = 'Mine'") == 1

def test_the_link_opens_one_page_and_works_once(up):
    c = new("the-second-first-word"); link = "/start?who=cody&key=the-second-first-word"
    for _ in range(3): r = c.get(link); assert r.status_code == 200 and "Pick your own password" in r.get_data(as_text=True) and not r.headers.get("Set-Cookie") and "no-store" in r.headers["Cache-Control"]          # a mail program that looks at it first uses nothing up
    form = dict(who="cody", key="the-second-first-word")
    for pw, again, why in (("short", "short", "at least 12"), (OWN, OWN + "x", "don't match"), ("the-second-first-word",) * 2 + ("Pick one nobody else has seen",), ("codyburgamy1234",) * 2 + ("isn't your name",)):
        r = c.post("/start", data=dict(form, password=pw, again=again)); assert r.status_code == 400 and why.replace("'", "&#39;") in r.get_data(as_text=True).replace("'", "&#39;"), pw
    r = c.post("/start", data=dict(form, password=OWN, again=OWN)); assert r.status_code == 302 and r.headers["Location"] == "/" and c.get("/patients").status_code == 200
    late = door(); r = late.get(link); t = r.get_data(as_text=True); assert r.status_code == 410 and "any more" in t; r = late.post("/start", data=dict(form, password="another good one", again="another good one")); assert r.status_code == 410 and late.get("/patients").status_code == 302
    assert door().post("/sign-in", data=dict(login="cody", password=OWN)).status_code == 302 and door().post("/sign-in", data=dict(login="cody", password="the-second-first-word")).status_code == 401

def test_a_link_is_no_way_around_the_sign_in_page(up):
    c = new("the-third-first-word"); s = settings.load(SLUG)
    for u in ("/start", "/start?who=cody", "/start?who=cody&key=wrong", "/start?who=nobody&key=the-third-first-word", f"/start?who=emp-001&key={s['staff_password']}"): assert c.get(u).status_code == 410, u          # somebody's everyday password doesn't open it either
    for _ in range(6): r = c.get("/start?who=cody&key=wrong")
    assert "Too many tries" in r.get_data(as_text=True) and c.get("/start?who=cody&key=the-third-first-word").status_code == 410; web.fails.clear(); assert c.get("/start?who=cody&key=the-third-first-word").status_code == 200
    with db.connect(s, "owner") as x: x.execute("update person set first_until = now() - interval '1 minute' where person_id = 'CODY'")
    t = c.get("/start?who=cody&key=the-third-first-word"); assert t.status_code == 410 and "ran out" in t.get_data(as_text=True)

def test_a_new_first_password_replaces_a_forgotten_one_and_signs_everybody_out_of_it(up):
    c = new("the-fourth-first-word"); c.post("/start", data=dict(who="cody", key="the-fourth-first-word", password=OWN, again=OWN)); assert c.get("/patients").status_code == 200
    host.ready(SLUG, "the-fourth-first-word"); assert c.get("/patients").status_code == 200          # the same one again, on every restart, changes nothing
    host.ready(SLUG, "the-fifth-first-word"); assert c.get("/patients").status_code == 302 and door().post("/sign-in", data=dict(login="cody", password=OWN)).status_code == 401
    p = Person(settings.load(SLUG), "cody", "the-fifth-first-word"); assert p.r.status_code == 302 and p.get("/patients").headers["Location"] == "/first-password"

def test_it_wont_open_a_copy_it_doesnt_fit_or_take_a_weak_first_password(up):
    s = settings.load(SLUG); settings.save(dict(s, shape="older"))
    try:
        with pytest.raises(SystemExit, match="nothing in it changed"): host.ready(SLUG, FIRST)
    finally: settings.save(s)
    for w in (None, "", "fifteen letters"):
        with pytest.raises(SystemExit, match="at least 16"): host.ready(SLUG, w)

def test_a_build_that_was_cut_off_is_started_over(capsys):
    slug = SLUG + "c"; cli.make(slug, "Cut off")          # the database and its settings, and no founder yet
    try: s = host.ready(slug, FIRST); assert "cut off" in capsys.readouterr().out and s["founder_password"] and s["name"] == host.NAME
    finally: cli.drop(slug)

def test_its_database_can_be_on_another_machine(monkeypatch):
    slug = SLUG + "d"; at = psycopg.conninfo.conninfo_to_dict(cli.ADMIN); monkeypatch.setattr(cli, "ADMIN", psycopg.conninfo.make_conninfo(**dict(at, host="localhost", port=at.get("port") or 5432)))
    s = cli.make(slug, "Elsewhere")
    try: assert (s["host"], int(s["port"])) == ("localhost", int(at.get("port") or 5432))
    finally: cli.drop(slug)

def test_answers_reach_the_browser_as_they_were_written(up, monkeypatch):
    c = door()
    for u in ("/sign-in", "/static/ui.js", "/field/sw.js", "/start", "/patients"): r = c.get(u); h = r.headers["Cache-Control"]; assert "no-transform" in h and ("private" in h or "no-store" in h) and "public" not in h and "noindex" in r.headers["X-Robots-Tag"], u
    got = {}; monkeypatch.setattr(serve, "serve", lambda app, **k: got.update(k)); monkeypatch.setenv("FAITH_AGENCY", SLUG)
    for plain, scheme in (("1", "http"), ("", "https")): monkeypatch.setenv("FAITH_HTTP", plain); serve.run(); assert got["url_scheme"] == scheme

def test_the_package_has_everything_faith_reads_and_nothing_it_mustnt():
    df, code = read(APP, "Dockerfile"), "".join(read(d, f) for d, _, fs in os.walk(os.path.join(APP, "faith")) for f in fs if f.endswith(".py"))
    asked = set(re.findall(r'"registers", "([A-Z-]+\.csv)"', code)); assert len(asked) >= 7 and not {f for f in asked if f"registers/{f}" not in df}
    let_in = [l[1:] for l in read(APP, "Dockerfile.dockerignore").splitlines() if l.startswith("!")]; assert "*" in read(APP, "Dockerfile.dockerignore").splitlines()
    assert set(re.findall(r"^COPY (?:--\S+ )*(data/\S+)", df, re.M)) == {x for x in let_in if x.startswith("data")} == {f"data/made-up-agency/{x}" for x in ("agency", "patients", "operations")} and not any(w in l for l in [*let_in, *re.findall("^COPY.*", df, re.M)] for w in ("answer-key", "exam", "tests", "docs", "score.py"))
    assert re.search(r"^USER faith$", df, re.M)

def test_only_the_door_reaches_out_and_no_port_opens_to_the_network():
    y, ps = read(APP, "host", "compose.yaml"), read(APP, "host", "setup.ps1"); assert re.findall(r"^\s+ports: (.*?)\s+#", y, re.M) == ['["127.0.0.1:${FAITH_PORT:-8748}:8080"]'] and y.count("ports:") == 1 and 'profiles: ["door"]' in y
    assert not re.search(r"\b(down|prune|volume rm|Remove-Item|--volumes|drop)\b", ps) and "cert.pem" in ps and ps.isascii()          # setup never deletes anything but the key to the whole domain, once it's done with it
    assert not re.search(r"PASSWORD[=:]\s*['\"]?[A-Za-z0-9]{8}", y + ps)

def test_typed_without_its_settings_it_says_what_it_needs():
    r = subprocess.run([sys.executable, "-m", "faith.host"], cwd=APP, env={k: v for k, v in os.environ.items() if k != "FAITH_AGENCY"}, capture_output=True, text=True, timeout=60); assert r.returncode == 1 and "FAITH_FIRST_PASSWORD is" in r.stderr and "Traceback" not in r.stderr
