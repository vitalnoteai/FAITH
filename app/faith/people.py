"""Patients and visits as lists, for any screen that needs them. The database already hides what the person may not see."""
from . import words

TONE = {"On service": "mint", "Starting": "cyan", "New referral": "cyan", "In the hospital": "red"}
HERE = ("On service", "In the hospital", "Starting", "New referral")

def roster(c):
    """Every patient this person may see, with where they are today. Call k.fresh() first."""
    return c.execute("""select record_key id, body->>'first' first, body->>'last' last, body->>'born' born, branch, (body->>'first_known')::timestamp first_known, body->>'status' status,
        (body->>'first_known')::timestamp > (select now_at from agency_clock) - interval '7 days' week from worked_out where source='patient-day' order by last, first, id""").fetchall()

class Rows(list):
    """A list that knows what's not in it. lost holds the visits that are on the day and whose patient record didn't come, so no page can call the day whole (ST01)."""
    lost = ()

def on_day(c, day, staff=None):
    """Everyone's visits for one day, or one person's, with the patient's name and address."""
    keys = [r["record_key"] for r in c.execute("select record_key from part where source='visits' and day = %s", (str(day),))]
    rows = [r for r in c.execute("select record_key, patient_id, body from record where source='visits' and record_key = any(%s)", (keys,)) if staff in (None, r["body"].get("staff_id")) and r["body"].get("date") == str(day)]
    folk = {r["record_key"]: r["body"] for r in c.execute("select record_key, body from record where source='patients' and record_key = any(%s)", ([r["patient_id"] for r in rows],))}
    here = lambda r: "last" in (folk.get(r["patient_id"]) or {}) and "first" in folk[r["patient_id"]]
    out = Rows(sorted((dict(r, first=folk[r["patient_id"]]["first"], last=folk[r["patient_id"]]["last"], address=folk[r["patient_id"]].get("address")) for r in rows if here(r)), key=lambda r: (r["body"].get("start") is None, r["body"].get("start") or "", r["record_key"])))
    out.lost = [r for r in rows if not here(r)]; return out

def status(c, pid):
    r = c.execute("select body->>'status' s from worked_out where source='patient-day' and record_key=%s", (pid,)).fetchone(); return r["s"] if r else "New referral"

def record_rows(c, pid):
    """Every record about one patient as it stands now, newest first."""
    return c.execute("select source, record_key, min(known_at) first_known, max(known_at) last_known, merged(body order by known_at, part_id) body from part where patient_id = %s group by source, record_key order by first_known desc, record_key desc", (pid,)).fetchall()

def names_of(c, pids):
    return {r["record_key"]: f"{r['f']} {r['l']}" for r in c.execute("select record_key, body->>'first' f, body->>'last' l from record where source='patients' and record_key = any(%s)", (list(set(pids)),))}
