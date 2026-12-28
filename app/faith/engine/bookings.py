"""Compare three explicit statements about the same scheduled visit.

The chart can carry a time the patient accepted before the schedule feed does.
A later confirmation for the same calendar slot supersedes the earlier one.
Never move the visit or assume that a missing reply means agreement.
"""
import re
from datetime import datetime

TIME = re.compile(r"(?:^|[,;\n])\s*(patient|clinician|calendar)\s*[:=]?\s*(\d{4}-\d\d-\d\d[T ]\d\d:\d\d)(?=\s*(?:[,;\n.]|$))", re.I)


def unresolved(p):
    latest = {}
    for page in sorted(p.all("documents"), key=lambda r: (r.first_known, r.key)):
        if (page["kind"] or "").casefold() != "confirmation": continue
        matches = TIME.findall(page["text"] or "")
        try:
            times = {role.lower(): datetime.fromisoformat(t) for role, t in matches}
        except ValueError:
            continue
        if len(times) != 3 or len(matches) != 3: continue
        latest[times["calendar"]] = page, times
    for slot, (page, times) in latest.items():
        if len(set(times.values())) == 1: continue
        detail = ", ".join(f"{role} {times[role]:%Y-%m-%d %H:%M}" for role in ("patient", "clinician", "calendar"))
        yield page, min(times.values()), detail
