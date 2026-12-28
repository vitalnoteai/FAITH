"""Check the two DNS records Railway gave this service. --apply creates missing records only."""
import argparse
import json
import os
import re
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def cloudflare(path, data=None):
    token = os.environ.get("CLOUDFLARE_API_TOKEN")
    if not token:
        raise SystemExit("Set CLOUDFLARE_API_TOKEN with Zone Read and DNS Edit for this zone.")
    request = Request("https://api.cloudflare.com/client/v4/" + path,
                      data=json.dumps(data).encode() if data else None,
                      headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    try:
        with build_opener(NoRedirect()).open(request, timeout=15) as response:
            body = json.load(response)
    except HTTPError as exc:
        raise SystemExit(f"Cloudflare returned HTTP {exc.code}. Recheck access and the records.") from None
    if not body.get("success") or body.get("result_info", {}).get("total_pages", 1) > 1:
        raise SystemExit("Cloudflare did not return a complete result.")
    return body["result"]


def plan(zone, target, verification):
    if not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", zone):
        raise SystemExit("Invalid zone.")
    if not re.fullmatch(r"[a-z0-9-]+\.up\.railway\.app", target):
        raise SystemExit("Expected the Railway CNAME target.")
    if not re.fullmatch(r"railway-verify=[a-f0-9]{64}", verification):
        raise SystemExit("Expected the Railway verification TXT value.")
    zones = cloudflare("zones?" + urlencode({"name": zone, "status": "active"}))
    if len(zones) != 1 or zones[0]["name"] != zone:
        raise SystemExit("Expected one active zone.")
    path = "zones/" + zones[0]["id"] + "/dns_records"
    records = [
        dict(type="TXT", name="_railway-verify.faith." + zone, content='"' + verification + '"', ttl=1),
        dict(type="CNAME", name="faith." + zone, content=target, proxied=False, ttl=1)
    ]
    missing = []
    for desired in records:
        current = cloudflare(path + "?" + urlencode({"name": desired["name"], "per_page": 100}))
        if not current:
            missing.append(desired)
            continue
        if len(current) != 1 or not matches(desired, current[0]):
            raise SystemExit(f"Conflict at {desired['name']}. Review existing DNS first.")
    return path, missing


def matches(desired, record):
    if any(record[k] != desired[k] for k in ("name", "type")):
        return False
    if desired["type"] == "CNAME":
        return not record.get("proxied") and record["content"].rstrip(".") == desired["content"]
    return record["content"].strip('"') == desired["content"].strip('"')


def main(apply):
    args = tuple(os.environ.get(k, "") for k in ("FAITH_ZONE", "RAILWAY_CNAME", "RAILWAY_VERIFY"))
    path, missing = plan(*args)
    if not missing:
        print("Both Cloudflare records match.")
        return
    for item in missing:
        print("Missing", item["type"], item["name"])
    if apply:
        cloudflare(path + "/batch", {"posts": missing})
        if plan(*args)[1]:
            raise SystemExit("Cloudflare has not confirmed both records.")
        print("Both Cloudflare records confirmed. Check public DNS and Railway TLS separately.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    main(parser.parse_args().apply)
