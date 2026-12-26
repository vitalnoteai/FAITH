"""Where each patient is today and who sees them. Every list of patients reads this, so it's worked out once."""
from . import works

@works("patient-day")
def day(p, ag):
    i = p.info
    if not i: return
    away = any(not s.get("to") for s in p.all("hospital-stays")); seen = any(v.get("status") == "done" for v in p.all("visits")); yes = any(r.get("decision") == "Accepted" for r in p.all("referrals"))
    yield p.id, dict(status=i.get("status") or ("In the hospital" if away else "On service" if seen else "Starting" if yes else "New referral"), first=i["first"], last=i["last"], born=i["birth_date"], first_known=i.first_known.isoformat())

@works("patient-visits")
def visits(p, ag):
    v = [x for x in p.all("visits") if x.get("date")]; today = p.today.isoformat()
    done = max((x for x in v if x["status"] == "done" and x["date"] < today), key=lambda x: (x["date"], x.get("start") or ""), default=None)
    if v: yield p.id, dict(last_done=done and done.key, last=max((x["date"] for x in v if x["date"] < today), default=None), today=any(x["date"] == today for x in v), team=sorted({x["discipline"] for x in v if x.get("discipline")}))
