"""HH-674. Compare an explained missed visit with the gap FAITH actually named.

Keep the original patient-level count alongside this one. A short week after a
new admission is still a finding against the planted key, even when it has
nothing to do with an earlier missed visit. Only score.py opens the key.
"""
from collections import defaultdict
from faith import db

KIND = "missed_with_a_reason"


def separate(gap, visit):
    """Does the finding prove this documented miss wasn't one of its gaps?"""
    if gap.get("visit"):
        return gap["visit"] != visit["visit_id"]
    week = gap.get("week")
    if not week or not gap.get("discipline"):
        return False
    if gap["discipline"] != visit["discipline"] or not week[0] <= visit["date"] <= week[1]:
        return True
    # A week can have both an explained absence and an unexplained shortage.
    # Require the actual visit to be credited and the arithmetic to agree.
    credited = set(gap.get("missed_visits", ()))
    return (visit["visit_id"] in credited and len(credited) == gap.get("missed")
            and gap["count"] <= gap["ordered"] - gap["made"] - gap["missed"])


def compare(rows, cases, real, visits):
    gaps = defaultdict(list)
    for r in rows:
        b = r["body"]
        if r["source"].startswith("mismatch-") and b.get("flag") == "ordered_visit_not_made" and b["state"] == "open":
            gaps[r["patient_id"]].append(b)
    notes = {(v["patient_id"], v["note_id"]): v for v in visits
             if v["status"] == "missed" and v.get("missed_reason") and v.get("note_id")}
    patients = {case["patient_id"] for case in cases}
    raw = patients.intersection(gaps).difference(real)
    loud = set()
    events = unresolved = 0
    for case in cases:
        pid = case["patient_id"]
        evidence = [notes.get((pid, key)) for key in case["evidence"]]
        if not evidence or not all(evidence):
            unresolved += 1
            if pid in raw: loud.add(pid)
            continue
        events += 1
        if any(not separate(g, v) for g in gaps[pid] for v in evidence):
            loud.add(pid)
    def count(alarms):
        return dict(kind=KIND, planted=len(patients), stayed_quiet=len(patients - alarms))
    return dict(patient=count(raw), evidence=count(loud), events=events, unresolved=unresolved)


def missed_with_reason(s, rows, answers, real):
    """Return both counts on the same patients. Each case points to a missed-visit note."""
    cases = [case for case in answers if case["looks_like"] == KIND]
    patients = list({case["patient_id"] for case in cases})
    with db.connect(s, "owner") as c:
        visits = c.execute("""
            select merged(body order by known_at, part_id) as body from part join batch using (batch_id)
            where source = 'visits' and patient_id = any(%s) and added_by = 'FAITH-LOADER'
            group by patient_id, record_key
        """, (patients,)).fetchall()
    return compare(rows, cases, real, (r["body"] for r in visits))
