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


def identity(profile):
    name = " ".join(str(profile.get("full_name") or "").split()).casefold()
    dob = str(profile.get("dob") or "").strip()
    if not name or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", dob):
        raise Wrong("The profile needs a full name and date of birth.")
    try:
        datetime.strptime(dob, "%Y-%m-%d")
    except ValueError as exc:
        raise Wrong("Check the date of birth on the profile.") from exc
    return name, dob


def face_identity(records):
    faces = []
    for line in records.splitlines():
        parts = line.split("|", 2)
        if len(parts) != 3 or not re.fullmatch(r"(?:page\s*,\s*)?face\s+sheet", parts[1].strip(), re.I):
            continue
        match = re.match(r"\s*full\s+name\s*[:=]?\s+(.+?)\s*,\s*dob\s*[:=]?\s+(\d{4}-\d{2}-\d{2})\s*(?:,|$)", parts[2], re.I)
        if not match: raise Wrong("Check the face sheet's full name and date of birth.")
        faces.append(identity({"full_name": match[1], "dob": match[2]}))
    if len(faces) != 1: raise Wrong("Each practice chart needs one face sheet.")
    return faces[0]


def diagnoses(data):
    """A separate provider list may be exported together or split into primary and secondary."""
    items = [x for x in [data.get("primary_home_diagnosis"), *(data.get("secondary") or [])] if x]
    grouped = data.get("diagnoses") or []
    if grouped and items:
        raise Wrong("Use one authoritative diagnosis list per hospital summary.")
    items = items or grouped
    if not isinstance(items, list) or any(not isinstance(x, dict) or not all(
            isinstance(x.get(k), str) and x[k].strip() for k in ("code", "label")) for x in items):
        raise Wrong("Each hospital diagnosis needs both a code and a label.")
    return items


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
    if face_identity(row["records"]) != identity(profile):
        raise Wrong("The face sheet and the source events belong to different charts")
    return dict(row, source_events=sorted(visible, key=lambda e: e["available_at"]), source_cutoff=cutoff.isoformat())


def allergy_updates(docs):
    """Keep the face sheet's wording, including an explicit none known, from its arrival onward."""
    for doc in docs:
        if doc["kind"].casefold() != "face sheet": continue
        match = re.search(r"(?:^|,\s*|\n)allergies\s*[:=]?\s+(.+?)(?=,\s*advance directive\b|\n|$)", doc["text"], re.I)
        if match:
            yield doc["known_at"], dict(allergies=match[1].strip(), allergy_source=doc["doc_id"])


def note_text(kind, data):
    """Recover a source observation even if a reduced spreadsheet lost its page."""
    if kind in ("call", "coordination"):
        text = data.get("text")
        if not isinstance(text, str) or not text.strip():
            raise Wrong("An incoming call or coordination record has no text.")
        return text.strip()
    # Never turn a medication, order or plan into a practitioner statement.
    if kind not in {"weight_check", "wound_check", "confirmation", "utilization"}:
        return None
    if not data or any(isinstance(v, (list, dict)) for v in data.values()):
        raise Wrong("Check the observation fields in the source record.")
    return ", ".join(k.replace("_", " ") + " " + str(v) for k, v in data.items() if v is not None)


def match_note(chart, pages, name, at, text):
    """Preserve conflicting versions. A matching copy at the same time adds no second document."""
    candidates = pages[name.casefold(), at]
    norm = lambda v: " ".join(v.split())
    matches = [doc for doc in candidates if norm(doc["text"]) == norm(text)]
    if len(matches) > 1:
        raise Wrong("The same observation appears on multiple pages at one time.")
    if matches: return matches
    patient = chart["patients"][0]["patient_id"]
    doc = dict(patient_id=patient, made_up=True, doc_id=f"{patient}-SOURCE-{len(chart['documents']) + 1}",
               kind=name, dated=at[:10], known_at=at, author="Source record", signed_at=None, text=text)
    chart["documents"].append(doc)
    candidates.append(doc)
    return [doc]


def enrich(chart, events):
    """Link only unambiguous documents. Preserve original words and source event IDs."""
    pages = defaultdict(list)
    for doc in chart["documents"]:
        pages[doc["kind"].casefold(), doc["known_at"][:16]].append(doc)
        if doc["kind"] == "Discharge summary":
            # In a source-backed chart a copy of the page alone is not a send log.
            doc["transmitted"] = False
    visits = defaultdict(list)
    for v in chart["visits"]:
        if v["start"]: visits[v["start"], v["discipline"]].append(v)
    tests = {a["assessment_id"]: a for a in chart["assessments"]}
    by_visit, plans = {}, defaultdict(list)
    for e in events:
        kind, d, at = e["type"], e["data"], e["available_at"][:16]
        name = MEDICATION_PAGE.get(d["source"]) if kind == "med_list" else PAGE.get(kind)
        if name:
            note = note_text(kind, d)
            matches = match_note(chart, pages, name, at, note) if note is not None else pages[name.casefold(), at]
            if len(matches) != 1:
                if kind == "hospital_summary": raise Wrong("Cannot match a unique hospital summary at its arrival time")
                if kind in ("med_list", "profile"):
                    raise Wrong("A medication list or face sheet could not be matched at its arrival time.")
                continue
            doc = matches[0]
            doc.setdefault("source_ids", []).append(e["id"])
            # A page's origin and a medication list's author may differ from
            # the practice agency's default referring physician.
            if origin := d.get("origin") or d.get("attending") or d.get("source"):
                doc["author"] = origin
            if kind == "hospital_summary":
                dx = diagnoses(d)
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
            matches = [dc for dc in chart["after-discharge"] if dc["discharged"] == at[:10]]
            if len(matches) > 1 or matches and matches[0].get("source_ids"):
                raise Wrong("Cannot identify one discharge on this day")
            if matches:
                matches[0].update(source_ids=[e["id"]], discharge_recorded_at=e["available_at"])
        if kind in ("coverage", "authorization_update"):
            for a in chart["authorizations"]:
                if a["answered"] == at[:10]: a["source_ids"] = [e["id"]]
    for dc in chart["after-discharge"]:
        for event, sent in discharge_evidence(dc, events, "discharge_summary"):
            data = event["data"]
            if data.get("status") not in ("sent", "delivered") or not isinstance(data.get("sent_to"), str) or not data["sent_to"].strip():
                continue
            # A receipt proves transmission, not a signed copy for the claims packet.
            chart["documents"].append(dict(
                patient_id=dc["patient_id"], made_up=True, kind="Discharge summary",
                doc_id=f"{dc['patient_id']}-SEND-{len(chart['documents']) + 1}",
                source_ids=[event["id"]], known_at=event["available_at"], dated=sent[:10],
                discharged=dc["discharged"], transmitted=True, sent_to=data["sent_to"],
                signed_at=None, author=data.get("source", ""), text=data.get("text", "")))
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


def discharge_evidence(dc, events, kind):
    """Require a link to the discharge itself and a completion known by receipt time."""
    if not dc.get("source_ids"): return
    for event in events:
        if event["type"] != kind: continue
        data = event["data"]
        if data.get("discharge_id") not in dc["source_ids"]: continue
        happened = data.get("sent_at" if kind == "discharge_summary" else "called_at")
        if not happened: continue
        try:
            when = datetime.fromisoformat(happened)
            if not datetime.fromisoformat(dc["discharge_recorded_at"]) <= when <= datetime.fromisoformat(event["available_at"]):
                continue
        except (TypeError, ValueError) as exc:
            raise Wrong("Use local timestamps for discharge evidence") from exc
        yield event, when.isoformat()


def discharge_updates(dc, events):
    """Import an agency call only when available. Office visits and outcome reports are separate."""
    for event, called in discharge_evidence(dc, events, "follow_up_call"):
        data = event["data"]
        if called[:10] > dc["watch_ends"] or data.get("status") != "completed": continue
        if not all(isinstance(data.get(field), str) and data[field].strip() for field in ("call_with", "call_words")):
            continue
        yield event["available_at"], dict(
            follow_up_call=called[:10], call_at=event["available_at"], call_with=data["call_with"],
            call_words=data["call_words"], call_by=data.get("call_by"), call_source=event["id"])
        return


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
