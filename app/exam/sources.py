"""Keep source evidence when an isolated synthetic question has a companion event feed.

The public exam takes the writer's CSV alone. A practice caller may supply a
snapshot for that same person. Never fill provider evidence from a plan, or
read future records, answer columns, a directory or an agency database.
"""
from collections import defaultdict
from datetime import datetime
import re

from .wording import Wrong, a_day

MEDICATION_PAGE = {"hospital": "Hospital medicine list", "office": "Office medicine list",
                   "patient": "Patient medicine list", "pharmacy": "Pharmacy profile"}
PAGE = {"hospital_summary": "Hospital discharge summary", "face_to_face": "Visit note from the ordering office",
        "profile": "Face sheet", "call": "Coordination note", "coordination": "Coordination note",
        "confirmation": "Confirmation", "utilization": "Utilization", "weight_check": "Weight check",
        "wound_check": "Wound check", "remittance": "Remittance", "appeal": "Appeal"}


def snapshot(question, patient_id, events, through):
    """Pair one already projected practice chart with its own events, as of a local cutoff."""
    from .cases import ASKED
    row = {k: question[k] for k in ASKED}
    if row["written_by_license"] != "SYNTHETIC" or not patient_id:
        raise Wrong("Companion events are for synthetic practice only")
    cutoff = datetime.fromisoformat(through)
    if cutoff.date().isoformat() != a_day(row["as_of"]):
        raise Wrong("Review day and event cutoff differ")
    seen = set()
    visible = []
    for e in events:
        if e["patient_id"] != patient_id or not e["id"] or e["id"] in seen:
            raise Wrong("Mixed patients or repeated source event")
        seen.add(e["id"])
        if datetime.fromisoformat(e["available_at"]) <= cutoff: visible.append(e)
    profiles = [e["data"] for e in visible if e["type"] == "profile"]
    if len(profiles) != 1: raise Wrong("One matching face sheet is required")
    profile = profiles[0]
    identity = f"full name {profile['full_name']}, dob {profile['dob']},"
    faces = [line.split(" | Page, Face sheet | ", 1)[1] for line in row["records"].splitlines() if " | Page, Face sheet | " in line]
    if len(faces) != 1 or not faces[0].startswith(identity):
        raise Wrong("The face sheet and the source events belong to different charts")
    return dict(row, source_events=sorted(visible, key=lambda e: e["available_at"]))


def allergy_updates(docs):
    """Keep the face sheet's wording, including an explicit none known, from its arrival onward."""
    for doc in docs:
        if doc["kind"].casefold() != "face sheet": continue
        match = re.search(r"(?:^|,\s*|\n)allergies\s*[:=]?\s+(.+?)(?=,\s*advance directive\b|\n|$)", doc["text"], re.I)
        if match:
            yield doc["known_at"], dict(allergies=match[1].strip(), allergy_source=doc["doc_id"])


def enrich(chart, events):
    """Link only unambiguous documents. Preserve original words and source event IDs."""
    pages = defaultdict(list)
    for doc in chart["documents"]:
        pages[doc["kind"].casefold(), doc["known_at"][:16]].append(doc)
    visits = defaultdict(list)
    for v in chart["visits"]:
        if v["start"]: visits[v["start"], v["discipline"]].append(v)
    tests = {a["assessment_id"]: a for a in chart["assessments"]}
    by_visit, plans = {}, defaultdict(list)
    for e in events:
        kind, d, at = e["type"], e["data"], e["available_at"][:16]
        name = MEDICATION_PAGE.get(d["source"]) if kind == "med_list" else PAGE.get(kind)
        if name:
            matches = pages[name.casefold(), at]
            if kind in ("coordination", "call"):
                matches = [v for v in matches if v["text"].strip() == d["text"].strip()]
            if len(matches) != 1:
                if kind == "hospital_summary": raise Wrong("Cannot match a unique hospital summary at its arrival time")
                continue
            doc = matches[0]
            doc.setdefault("source_ids", []).append(e["id"])
            # A page's origin and a medication list's author may differ from
            # the practice agency's default referring physician.
            if origin := d.get("origin") or d.get("attending") or d.get("source"):
                doc["author"] = origin
            if kind == "hospital_summary":
                dx = [x for x in [d.get("primary_home_diagnosis"), *(d.get("secondary") or [])] if x]
                doc["source_text"] = doc["text"]
                doc["provider_diagnoses"] = dx
                prior = d.get("prior_function")
                if prior and prior in doc["text"]:
                    doc["text"] = doc["text"].replace(prior, "Prior function before admission: " + prior, 1)
                if dx:
                    doc["text"] += "\nDiagnoses: " + "; ".join(f"{x['code']} {x['label']}" for x in dx) + "."
            if kind == "med_list": doc["medication_statements"] = d["items"]
            if kind == "profile": doc["allergy_statements"] = d.get("allergies", [])
        if kind == "visit" and d.get("actual_start"):
            join = visits[d["actual_start"], d["discipline"]]
            if len(join) != 1: raise Wrong("Cannot identify one visit from its time and discipline")
            v = join[0]
            by_visit[d["visit_id"]] = v
            v.update(end=d["actual_end"], synced_at=at, source_ids=[e["id"]])
        if kind == "order": plans[d["kind"].casefold(), d["sent_at"][:10]].append(e)
        if kind == "claim":
            for claim in chart["claims"]:
                if (claim["from"], claim["to"], claim["sent"]) == (d["period_from"], d["period_to"], at[:10]):
                    claim.update(source_ids=[e["id"]], external_claim=d["claim_id"])
        if kind == "discharge":
            for dc in chart["after-discharge"]:
                if dc["discharged"] == at[:10]: dc["source_ids"] = [e["id"]]
        if kind in ("coverage", "authorization_update"):
            for a in chart["authorizations"]:
                if a["answered"] == at[:10]: a["source_ids"] = [e["id"]]
    for o in chart["orders"]:
        matches = plans[o["kind"].casefold(), o["sent"]]
        if matches and len({e["data"]["order_id"] for e in matches}) == 1:
            o.update(source_ids=[e["id"] for e in matches], sent_at=matches[0]["data"]["sent_at"])
    for e in events:
        if e["type"] != "assessment": continue
        v = by_visit.get(e["data"]["visit_id"])
        if v and v["assessment_id"] in tests:
            # The 10-item score has a fixed denominator. Retain the other observations separately.
            tests[v["assessment_id"]].update(function_observations=e["data"]["function"], source_ids=[e["id"]])


def denial_changes(chart, denial):
    """Use an explicit matching denied remittance, appeal receipt and later paid remittance.

    An unrelated payment or a second claim must never resolve this denial.
    These are evidence transitions. No payment is posted.
    """
    if len(chart["claims"]) != 1: return
    linked = None
    for doc in sorted(chart["documents"], key=lambda x: x["known_at"]):
        if doc["kind"].casefold() not in ("appeal", "remittance"): continue
        fields = {k.casefold(): v.strip() for k, v in re.findall(r"(?:^|,\s*)(claim id|status|receipt) ([^,\n]+)", doc["text"], re.I)}
        key = fields.get("claim id")
        status = fields.get("status", "").casefold()
        when = doc["known_at"]
        expected = chart["claims"][0].get("external_claim")
        if not key or (expected and key != expected): continue
        if status == "denied" and when[:10] == denial["denied"] and doc["kind"].casefold() == "remittance":
            linked = key
            if doc.get("source_ids"): yield when, dict(source_ids=doc["source_ids"])
        elif linked == key:
            if doc["kind"].casefold() == "appeal" and fields.get("receipt"):
                yield when, dict(appealed=when[:10])
            elif doc["kind"].casefold() == "remittance" and status == "paid":
                yield when, dict(outcome="Paid")
