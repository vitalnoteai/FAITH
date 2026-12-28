"""The same isolated answer for the agency rehearsal and the outside exam."""
from datetime import datetime
from . import cases

LATE = {"first-visit", "resumption", "transfer-record", "recertification", "discharge-summary", "notice-of-admission", "therapy-reassessment", "aide-supervision-skilled", "aide-supervision-unskilled", "order-late"}          # a date a rule sets, so doing it late is worth saying after it's done
SAME = {"first-visit": "first_visit_late", "visits": "ordered_visit_not_made", "missed-visit-note": "ordered_visit_not_made"}          # a date and a flag that say one thing

def says(p, ag, stage=""):
    """What FAITH would tell somebody about this patient today: every open flag, every date that was missed, every claim that has to wait and, while it's still a referral, every question about it.
    Each one is a line of its own, the way staff would see it. Three short weeks are three lines, and a person has to say something about each."""
    m, out, flagged = p.made, [], set()
    from faith.engine.lines import CLOSES
    def name(w):
        if isinstance(w, dict): return w.get("role") or w.get("name") or ""
        if isinstance(w, list): return ", ".join(name(x) for x in w)
        return str(w or "")

    def add(kind, what, who, closes, since, due=None, records=(), evidence=None):
        if not what: return
        sources = []
        for src, key in records:
            rec = p.get(src, key)
            # The generated record key contains the case number. Keep the within-chart
            # reference stable if an otherwise identical case is assigned a new number.
            local = str(key).replace(p.id + "-", "")
            for ident in (rec and rec.get("source_ids")) or [f"{src}/{local}"]:
                if ident and ident not in sources: sources.append(ident)
        item = dict(kind=kind, what=what, who=name(who), closes=closes or "", since=str(since or "")[:10])
        if due: item["due"] = str(due)
        if sources: item["sources"] = sources
        if evidence: item["evidence"] = evidence
        if item not in out: out.append(item)

    # These are the same tasks used by the agency desks. Never use the writer's answers.
    for r in m["concern"]:
        b = r.body.get("chart_alert")
        if b and r.body["state"] != "closed":
            add(b["kind"], b["sentence"], b["owner"], b["closes"], b["at"], b["due"], [("documents", b["document"])])
    for r in m["plan-answer"]:
        b = r.body
        if b["pays"] != "first" or b["state"] not in ("ask now", "waiting for an answer", "approval ran out", "visits past approval"): continue
        w = b.get("waiting") or {}
        docs = [("documents", w["document"])] if w.get("document") else []
        for auth in (b.get("auth_id"), w.get("auth_id")):
            if auth: docs.append(("authorizations", auth))
        deadlines = [str(d) for d in (w.get("before_visit"), w.get("due"), b.get("ask_by")) if d]
        add("authorization", b["next"], b["who"], "Written approval covering the visit or a documented decision on the request",
            w.get("reported") or w.get("asked") or b.get("ask_by") or p.today,
            min(deadlines, key=lambda d: d + "T23:59" if len(d) == 10 else d, default=None), docs)
    for r in m["denial-line"]:
        b = r.body
        if b["state"] in ("won", "over", "let stand"): continue
        filed = b["appealed"]
        step = "Track the filed appeal" if filed else "Review the denial and record the next step"
        due = b.get("appeal_due") if not filed else None
        if due: step += f". Appeal deadline {due}"
        add("denial", f"Claim denied for {b['reason']}. {step}.", b["owner"],
            "The payer's decision or a documented decision to let the denial stand", b["denied"], due, [("denials", r.key)])
    for r in m["need-line"]:
        b = r.body
        if b["kind"] not in ("booking", "note") or b["state"] == "done": continue
        due = b["by_when"]["at"]
        if b["kind"] == "note" and (not due or str(due)[:10] > str(p.today)): continue
        add("booking" if b["kind"] == "booking" else "unsigned-note",
            f"{b['what']}. {b['why']}", b["from_whom"], b["closed_by"]["needs"], b.get("opened_at") or due, due,
            [b["record"]] if b.get("record") else [])
    for k, rows in m.items():
        if not k.startswith("mismatch-"): continue
        for r in rows:
            b = r.body
            if b["state"] != "open": continue
            flagged.add(b.get("check"))
            docs = [("documents", x["doc_id"]) for x in b.get("pages") or [] if x.get("doc_id")]
            add(b["flag"], b["sentence"], b.get("who") or b.get("person"), b.get("closes_with"), b.get("opened_at"), b.get("due"), docs)
    for r in m["clock"]:
        b = r.body
        if SAME.get(b["limit"] or b["name"].split(",")[0].split(" ")[-1]) in {x["kind"] for x in out}: continue
        reminder = b["limit"] in ("order-reminder-1", "order-reminder-2")
        if reminder and b["state"] in ("due soon", "overdue") and b.get("due") and b["due"][:10] <= str(p.today):
            add(b["limit"], b["name"] + ". Follow up with the signing office.", b["who"],
                "Record the reminder or receive the signed order", b["due"], b["due"], b["based_on"])
        elif b["state"] == "overdue" or b["state"] == "done late" and b["limit"] in LATE:
            if b.get("evidence") == "unverified":
                what = f"{b['name']} is unverified. Due {b['due'][:10]}. {b['why']}"
            else:
                what = f"{b['name']}: " + (f"was due {b['due'][:10]}" + (f", {b['late_by']} late" if b.get("late_by") else "") if b.get("due") else b.get("why", "")) + (f". {b['why']}" if b.get("why") else "")
            add(b["limit"] or b["name"], what, b.get("who") or b.get("owner"), CLOSES.get(b["limit"]) or b.get("settles"),
                b.get("due"), b.get("due"), b.get("based_on") or [], b.get("evidence"))
    for r in m["referral-check"] if stage.lower() == "referral" else ():
        b = r.body
        if b["result"] != "met" and b.get("missing") and not any(c and b["check_id"].endswith("-" + c) for c in flagged): add("referral-check:" + b["question"], f"{b['question']}: " + "; ".join(b["missing"]), name(b.get("goes_to")), None, b.get("opened_at"))
    for r in m["claim-check"]:
        for x in r.body["checks"]:
            if x["state"] in ("missing", "can't tell") and not (x["id"] == "diagnosis" and "diagnosis_not_in_doctors_record" in {y["kind"] for y in out}):
                add("claim-check:" + x["id"], f"{x['name']}: {x['says']}", x.get("who"), x.get("what"), x.get("since"),
                    records=[x["record"]] if x.get("record") else [])
    return out

def answer(rows, staff=None):
    """FAITH works each case alone, in memory, with the clock on the day the writer named. Nothing is saved to any agency and no other case is in the room."""
    from faith import engine
    from faith.rules import library
    staff = staff or cases.Staff(); lib = library.starting(); base = cases.agency_parts(staff); out = []
    for r in rows:
        at = datetime.fromisoformat(cases.a_day(r["as_of"]) + "T23:59"); l = sorted([*base, *cases.parts(r, staff)], key=lambda x: x[0]); ag = engine.build([(w, i, s, k, p, b, body) for i, (w, s, k, p, b, body) in enumerate(l, 1)], at, lib); engine.work(ag); p = ag.patients[r["case_id"]]
        out.append(dict(case_id=r["case_id"], as_of=at.date().isoformat(), says=says(p, ag, cases.the_stage(r["visit_type_or_stage"])), couldnt=sorted(p.bad)))
    return out
