"""Route charted calls and recorded changes into the agency's concern workflow.

This reads documents at the time their words became available. It never listens
to a phone, sends a reply or calls a charted statement proof that help arrived.
"""
import re
from datetime import timedelta
from functools import lru_cache
from hashlib import sha256
from .. import messages
from ..rules.library import NoRule
from .lines import clinician, desk, person, text


CALLS = {"coordination note", "call note", "phone note", "telephone note", "telephone encounter"}
CHECKS = {"weight check", "wound check"}
TITLES = {
    "chart-emergency": "Possible emergency in a charted call. Care manager to confirm the handoff to the nurse on call now",
    "chart-urgent": "A charted change needs a nurse to call back",
    "chart-weight": "Have a nurse review the recorded weight increase and edema",
    "chart-wound": "Have a nurse review the larger wound measurement with redness and new drainage",
}
PROOF = "A nurse documents the review, what was found and what was done"
EMERGENCY_PROOF = "Evidence that help reached them or a nurse's documented conversation establishing it was not an emergency"
NURSES = ("RN", "Patient care manager", "Director of nursing")
SYMPTOM = r"(?:chest pain|shortness of breath|weakness|fever|bleeding|falls?|dizziness|swelling|pain)"


@lru_cache(maxsize=256)
def call_kind(words):
    """Use the patient line's danger rules. A chart can also contain a review
    of an old fall or an explicit negative. Limit normalization to that phrase
    so a second, current report still reaches the nurse.
    """
    t = re.sub(r"\b(no|denies|without)\s+(?:new|current|recent|further)\s+", r"\1 ", words, flags=re.I)
    t = re.sub(r"\b(?:history of|previous|prior|last (?:month|year)['’]s)\s+(?:a\s+)?falls?\b", " ", t, flags=re.I)
    t = re.sub(r"\b(?:fall|fell)\s+last (?:month|year)\b", " ", t, flags=re.I)
    t = re.sub(rf"\b(no|denies|without) ({SYMPTOM}) or (?:new )?({SYMPTOM})\b",
               r"\1 \2. \1 \3", t, flags=re.I)
    t = re.sub(rf"\b{SYMPTOM}(?:,? (?:is|has|now|was))? (?:resolved|gone|absent)\b", " ", t, flags=re.I)
    # A service name is not a report of poisoning. A documented repeat check
    # with reduced swelling is not a second report of deterioration.
    t = re.sub(r"\bpoison(?: control)? (?:cent(?:er|re)|hotline|line)\b", " ", t, flags=re.I)
    t = re.sub(r"\b(?:repeat|follow-up|follow up) weight[, ]+(?:is )?down \d+(?:\.\d+)? (?:lbs?|pounds?|kg)"
               r"[, ]+(?:with |and )?(?:less|decreased|reduced) (?:swelling|edema)\b", " ", t, flags=re.I)
    found = messages.danger(t)
    if found["emergency"]: return "chart-emergency"
    if found["worry"]: return "chart-urgent"


def change(kind, words):
    """Compare the two observations on the same page, in the same units.
    Require the accompanying observations to be explicit. No clinical cutoff
    or inference about a missing value.
    """
    cols = [s.strip().lower().replace("_", " ") for s in re.split(r"[,;\n]", words)]

    def value(field):
        hits = [m[1] for s in cols if (m := re.fullmatch(field + r"(?:\s*[:=]\s*|\s+)(.+)", s))]
        return hits[0] if len(hits) == 1 else ""

    def increased(before, after):
        a, b = value(before), value(after)
        return re.fullmatch(r"\d+(?:\.\d+)?", a) and re.fullmatch(r"\d+(?:\.\d+)?", b) and float(b) > float(a)

    if kind == "weight check" and increased("prior lb", "current lb") and value("edema") in ("yes", "true", "present", "new"):
        return "chart-weight"
    if (kind == "wound check" and increased("prior area cm2", "area cm2")
            and value("redness") in ("yes", "true", "present", "new") and value("drainage") == "new"):
        return "chart-wound"


def deadline(ag, kind, at):
    if kind == "chart-emergency": return at
    try:
        if kind == "chart-urgent":
            return at + timedelta(minutes=ag.rules.limit("reply-now", at.date()).data["amount"])
        return ag.rules.due("concern-answer", at, at.date())
    except NoRule:
        return at  # missing rule must never defer escalation


def versions(p):
    """Keep earlier evidence when a later edit changes or removes the words.
    Saving unrelated fields or signing the page is not another call.
    """
    for doc in p.all("documents"):
        data = {}
        for at, part in doc.parts:
            if not ("kind" in part or "text" in part) and data:
                data.update(part)
                continue
            previous = data.get("kind"), data.get("text")
            data.update(part)
            if (data.get("kind"), data.get("text")) == previous: continue
            source = (data.get("kind") or "").strip().lower()
            if source in CALLS | CHECKS and data.get("text"):
                yield doc, at, source, data.copy()


def handoff_key(key):
    return "CHART-" + sha256(key.encode()).hexdigest()[:32]


def alerts(p, ag):
    """A duplicate import at the same instant is one observation. A new call,
    even with the same words, needs its own proof. An unrelated concern, an
    expired timer and discharge cannot answer it.
    """
    seen = {(str(r["recognized_at"]["came"]), r["what_she_said"]) for r in p.all("emergency")
            if (r["recognized_at"] or {}).get("came") and not r.key.startswith("EMG-CHART-")}
    seen.update((str(r["at"]), r["words"]) for r in p.all("concern-report") if r["how"] == "The patient line")
    for d, at, source, version in versions(p):
        stamp, words = at.isoformat(), version["text"].strip()
        if not words or (stamp, words) in seen or (not (at.second or at.microsecond) and (text(at), words) in seen): continue
        kind = call_kind(words) if source in CALLS else change(source, words)
        if not kind: continue
        seen.add((stamp, words))
        if not (at.second or at.microsecond): stamp = text(at)
        # A corrected note cannot inherit the answer to the earlier words.
        mark = sha256((stamp + "\n" + words).encode()).hexdigest()[:20]
        key = f"{p.id}:chart:{d.key}:{mark}"
        w = p.get("concern-work", key)
        accepted = w and w["owner"] and person(ag, w["owner"])
        urgent = kind in ("chart-emergency", "chart-urgent")
        emergency = kind == "chart-emergency"
        response = p.get("emergency", "EMG-" + handoff_key(key)) if emergency else None
        nurse = not emergency and clinician(p, ag, "SN")
        owner = accepted or (nurse if nurse and nurse["role"] in NURSES else desk(ag, "Patient care manager", p.branch))
        closes = EMERGENCY_PROOF if emergency else PROOF
        due = deadline(ag, kind, at)
        proof = w and w["chart_review"]
        closed = None
        if response:
            if end := response["ended"]:
                closed = dict(at=end["at"], by=end["by"], words=end["words"])
            if current := response["has_her"]:
                accepted = owner = person(ag, current["person"]) or owner
        elif (proof and proof.get("document") == d.key and proof.get("role") in NURSES and w["closed_at"] and str(w["closed_at"]) >= stamp
                and w["closed_by"] and w["did"] and (not emergency or proof.get("outcome") in (*messages.PROOFS, "not one"))):
            closed = dict(at=w["closed_at"], by=w["closed_by"], words=w["did"])
        state = "closed" if closed else "overdue" if ag.now > due else "open"
        report = dict(key=d.key, words=words, said_by=version.get("author"), taken_by=None, role=None, at=stamp, visit=version.get("visit_id"),
                      how=version["kind"], document=d.key, not_same=None, answer=None)
        title = TITLES[kind] if not response else "Follow the emergency until the nurse documents the outcome"
        due_at = due.isoformat() if due.second or due.microsecond else text(due)
        alert = dict(kind=kind, title=title, sentence=f"{title}. {version['kind']}, {stamp}. “{words}”",
                     document=d.key, owner=owner["role"],
                     emergency=response and response.key, closes=closes, at=stamp, due=due_at)
        yield key, dict(patient=p.id, concern=key, where=None, what=[version["kind"]], urgent=[title] if urgent else [],
                        words=words, reports=[report], owner=owner, accepted=bool(accepted),
                        why_them="The nurse or care manager reviewing the chart", opened_at=stamp, last_at=stamp,
                        due=due_at, state=state, closed=closed or None, again=None, maybe=[],
                        notes=w and w["notes"] or [], chart_alert=alert)
