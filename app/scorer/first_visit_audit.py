"""Check FLG-24 from the original records, independently of FAITH's clocks.

The fixture verifier compares dates. The written rule uses 48 hours, a later
return home or an ordered date. Keep the planted and timestamp counts separate.
This audit covers the simulation's one referral per patient, at year end.
"""
from collections import defaultdict
from datetime import datetime, time, timedelta

from faith import db


def origin(referral):
    start = referral["received_at"]
    home = referral.get("home_on")
    if home and datetime.fromisoformat(home) > datetime.fromisoformat(start):
        return home
    return start


def deadline(referral):
    end = lambda day: datetime.combine(datetime.fromisoformat(day).date(), time(23, 59))
    if referral.get("ordered_start"):
        return end(referral["ordered_start"])
    start = origin(referral)
    # As in the agency's independent window tests, a day alone has no known
    # hour. Use the last possible minute rather than assuming midnight.
    return (end(start) if len(start) == 10 else datetime.fromisoformat(start)) + timedelta(hours=48)


def compare(referrals, visits, raised, as_of):
    assessments = defaultdict(list)
    for v in visits:
        if v["status"] != "done" or v["visit_type"] not in ("SOC", "NOT_ADMITTED"):
            continue
        if not v.get("start"):
            raise ValueError("A completed assessment lacks its time. Cannot verify the 48-hour count.")
        pid, start = v["patient_id"], datetime.fromisoformat(v["start"])
        if start <= as_of:
            assessments[pid].append(start)
    seen, late = set(), set()
    early = declined = 0
    for r in referrals:
        pid = r["patient_id"]
        if pid in seen:
            raise ValueError("This audit needs one referral per patient")
        seen.add(pid)
        if r["decision"].startswith("Declined"):
            declined += 1
            continue
        start, due = datetime.fromisoformat(origin(r)), deadline(r)
        visit = min((t for t in assessments[pid] if t.date() >= start.date()), default=None)
        if visit and visit < start:
            early += 1
            continue
        if (visit or as_of) > due:
            late.add(pid)
    got = set(raised)
    return dict(referrals=len(seen), declined=declined, conflicting_times=early,
                counts=dict(kind="first_visit_late", planted=len(late), caught=len(late & got),
                            missed=len(late - got), false=len(got - late)))


def first_visits(s, raised):
    """Read only the loader's source records. A later addition can't change the reference."""
    with db.connect(s, "owner") as c:
        rows = c.execute("""
            select source, merged(body order by known_at, part_id) as body
              from part join batch using (batch_id)
             where added_by = 'FAITH-LOADER' and source in ('referrals', 'visits')
             group by source, patient_id, record_key
        """).fetchall()
        last = c.execute("select max(known_at) t from part join batch using (batch_id) where added_by = 'FAITH-LOADER'").fetchone()["t"]
    raw = lambda source: (r["body"] for r in rows if r["source"] == source)
    return compare(raw("referrals"), raw("visits"), raised, last)
