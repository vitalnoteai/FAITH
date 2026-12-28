"""Owner email uses an isolated agency. No message leaves this process."""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import pytest
from faith import cli, db, host, owner, settings, web

MAIL = "owner@example.org"
ORIGIN = "https://faith.example.org"
FIRST = "test only first password"
WORD = "three blue roses ١٢٣٤"


@pytest.fixture
def agency(monkeypatch):
    slug = f"mail{os.getpid()}"
    s = cli.make(slug, "Practice")
    try:
        with db.connect(s, "owner") as c:
            cli.start(c, "2026-06-16", "unused")
        s["shape"] = host.shape(s)
        cli.finish(s, "unused")
        host.first(s, FIRST)
        monkeypatch.setattr(host.engine, "ensure", lambda *a, **k: None)
        monkeypatch.setenv("FAITH_OWNER_EMAIL", MAIL)
        monkeypatch.setenv("FAITH_MAIL_FROM", "faith@example.org")
        monkeypatch.setenv("FAITH_PUBLIC_URL", ORIGIN)
        monkeypatch.setenv("RESEND_API_KEY", "simulated")
        web.fails.clear()
        yield s
    finally:
        cli.drop(slug)


def configured(s):
    return host.ready(s["slug"], None)


def sql(s, q):
    with db.connect(s, "owner") as c:
        r = c.execute(q)
        if r.description:
            return r.fetchone()


def accept(monkeypatch):
    sent = []
    monkeypatch.setattr(owner, "send", lambda *a: sent.append(a) or True)
    return sent


def test_setup_and_recovery(agency, monkeypatch):
    sent = accept(monkeypatch)
    s = configured(agency)
    app = web.make(s["slug"])
    client = app.test_client()
    assert client.get("/health").status_code == 200
    assert client.get("/start", query_string=dict(who="cody", key=FIRST)).status_code == 410
    assert client.post("/sign-in", data=dict(login="cody", password=FIRST)).status_code == 401
    assert "/owner/request" in client.get("/sign-in").text
    owner.deliver(s)
    owner.deliver(configured(s))
    assert len(sent) == 1 and sent[0][:3] == (MAIL, "faith@example.org", ORIGIN)
    token = sent[0][-1]
    assert token not in str(sql(s, "select * from owner_link")) + str(settings.load(s["slug"]))
    with db.connect(s) as c:
        assert not c.execute("select has_table_privilege('owner_mailbox','select') as ok").fetchone()["ok"]
    url = "/owner/password"
    for _ in range(2):
        r = client.get(url)
        assert "no-store" in r.headers["Cache-Control"] and r.headers["Referrer-Policy"] == "no-referrer"
        assert not r.headers.get("Set-Cookie") and "/static/owner.js" in r.text
    assert client.post(url, data=dict(token=token, password="short", again="short")).status_code == 400
    assert sql(s, "select confirmed_at from owner_mailbox")["confirmed_at"] is None
    data = dict(token=token, password=WORD, again=WORD)
    assert client.post(url, data=data, headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
    assert client.post(url, data=data).status_code == 302
    assert client.get("/workspace").status_code == 200
    assert sql(s, "select confirmed_at from owner_mailbox")["confirmed_at"]
    assert owner.profile(s, dict(person_id="CODY", signed_in="CODY"))["address"] == MAIL
    assert not owner.profile(s, dict(person_id="EMP-001", signed_in="CODY"))
    assert not owner.profile(s, dict(person_id="EMP-001", signed_in="EMP-001"))
    assert MAIL in client.get("/account/preferences").text
    assert app.test_client().post(url, data=data).status_code == 410
    assert app.test_client().post("/sign-in", data=dict(login="cody", password=WORD)).status_code == 302
    assert app.test_client().post("/sign-in", data=dict(login="cody", password=WORD[:-4]+"1234")).status_code == 401
    configured(s)
    owner.deliver(s)
    assert len(sent) == 1
    sql(s, "update owner_mailbox set attempted_at=now()-interval '6 minutes'")
    ask = app.test_client()
    r = ask.post("/owner/request", data=dict(email="other@example.org"))
    owner.deliver(s)
    assert len(sent) == 1
    assert r.data == ask.post("/owner/request", data=dict(email=MAIL), headers={"Host":"bogus.example.org"}).data
    owner.deliver(s)
    assert len(sent) == 2 and sent[1][:3] == sent[0][:3]
    assert client.get("/workspace").status_code == 200
    new = dict(token=sent[1][-1], password="four red roses", again="four red roses")
    assert ask.post(url, data=new).status_code == 302
    assert client.get("/workspace").status_code == 302
    assert sql(s, "select count(*) n from session")["n"] == 1


@pytest.mark.parametrize("email", [True, False])
def test_two_simultaneous_submissions_only_issue_one_session(agency, email, monkeypatch):
    if email:
        sent = accept(monkeypatch)
        owner.deliver(configured(agency))
        data = dict(token=sent[0][-1])
    else:
        data = dict(who="cody", key=FIRST)
    app = web.make(agency["slug"])
    meet = Barrier(2)
    def redeem(n):
        client = app.test_client()
        meet.wait()
        word = WORD + str(n)
        r = client.post("/owner/password" if email else "/start", data=dict(data, password=word, again=word))
        return r.status_code, bool(client.get_cookie("faith_session"))
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(redeem, range(2))) == [(302, True), (410, False)]
    assert sql(agency, "select count(*) n from session")["n"] == 1


def test_expiry_queue_failure_and_cooldown(agency, monkeypatch):
    s = configured(agency)
    monkeypatch.setattr(owner, "send", lambda *a: False)
    owner.deliver(s)
    assert not sql(s, "select * from owner_link")
    assert sql(s, "select outcome, pending from owner_mailbox") == dict(outcome="failed", pending=True)
    sent = accept(monkeypatch)
    owner.deliver(s)
    assert not sent
    sql(s, "update owner_mailbox set attempted_at=now()-interval '3 minutes'")
    owner.deliver(s)
    client = web.make(s["slug"]).test_client()
    sql(s, "update owner_link set expires=now()")
    assert client.post("/owner/password", data=dict(token=sent[0][-1], password=WORD, again=WORD)).status_code == 410
    client.post("/owner/request", data=dict(email=MAIL))
    owner.deliver(s)
    assert len(sent) == 1
    monkeypatch.setenv("FAITH_OWNER_EMAIL", "other@example.org")
    with pytest.raises(SystemExit, match="differs"):
        configured(s)
    monkeypatch.delenv("FAITH_OWNER_EMAIL")
    with pytest.raises(SystemExit, match="disabled"):
        host.ready(s["slug"], FIRST)


def test_resend_uses_https_and_fragment(monkeypatch):
    captured = {}
    class Connection:
        def __init__(self, host, timeout):
            assert host == "api.resend.com" and 0 < timeout <= 10
        def request(self, method, path, data, headers):
            assert method == "POST" and path == "/emails" and headers["Authorization"] == "Bearer simulated"
            captured.update(json.loads(data))
        def getresponse(self):
            return self
        status = 200
        def read(self, size):
            return b'{"id":"example"}'
        def close(self):
            pass
    monkeypatch.setenv("RESEND_API_KEY", "simulated")
    monkeypatch.setattr(owner.http.client, "HTTPSConnection", Connection)
    assert owner.send(MAIL, "faith@example.org", ORIGIN, "sample")
    assert captured["to"] == [MAIL] and ORIGIN + "/owner/password#sample" in captured["text"]


def test_static_requests_skip_database(agency, monkeypatch):
    client = web.make(agency["slug"]).test_client()
    client.set_cookie("faith_session", "not-a-session")
    monkeypatch.setattr(db, "connect", lambda *a, **kw: pytest.fail("static request touched database"))
    assert client.get("/static/ui.js").status_code == 200
    assert client.get("/static/missing").status_code == 404

def test_retires_only_shared_credentials(agency):
    from werkzeug.security import generate_password_hash
    with db.connect(agency, "owner") as c:
        c.execute("""insert into person(person_id,name,role,kind,login,password_hash) values
            ('EMP-001','A','RN','person','emp-001',%s), ('EMP-002','B','RN','person','emp-002',%s)""",
                  (generate_password_hash("shared"), generate_password_hash("unique")))
    settings.save(dict(agency, staff_password="shared"))
    s = configured(agency)
    assert s["founder_password"] is True and "staff_password" not in s
    assert sql(s, "select password_hash from person where person_id='EMP-001'")["password_hash"] is None
    assert sql(s, "select password_hash from person where person_id='EMP-002'")["password_hash"]
