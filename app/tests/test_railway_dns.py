import pytest
from host import railway_dns as dns


def test_plan_batch_and_repeat(monkeypatch):
    monkeypatch.setenv("FAITH_ZONE", "example.org")
    monkeypatch.setenv("RAILWAY_CNAME", "test.up.railway.app")
    monkeypatch.setenv("RAILWAY_VERIFY", "railway-verify=" + "a" * 64)
    posted = []

    def fake(path, data=None):
        if path.startswith("zones?"):
            return [dict(id="zone", name="example.org")]
        if data:
            assert path == "zones/zone/dns_records/batch"
            posted.extend(data["posts"])
            return {}
        return [r for r in posted if "name=" + r["name"] + "&" in path]
    monkeypatch.setattr(dns, "cloudflare", fake)
    dns.main(False)
    assert not posted
    dns.main(True)
    dns.main(True)
    assert len(posted) == 2 and posted[1]["proxied"] is False
    assert posted[0]["name"] == "_railway-verify.faith.example.org"
    posted.pop(0)
    posted[0]["proxied"] = True
    with pytest.raises(SystemExit, match="Conflict"):
        dns.main(True)
    assert len(posted) == 1
