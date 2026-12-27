"""When the agency would have known each part of a record (HH-716).

A referral is received on Monday and decided on Tuesday. On Monday nobody knows the decision, so one record is stored as
parts, each with the moment it became known. A day with no time means the end of that day for something that happened,
and 7 in the morning for something planned. Where the made-up data has no date for a fact, the choice is written here.
"""
import re
from datetime import date, datetime, timedelta

ALWAYS = datetime(2000, 1, 1)
FULL = re.compile(r"\d{4}-\d\d-\d\d(T\d\d:\d\d(:\d\d)?)?")

def end(v, days=0):
    """The moment something that happened on this day or at this time was known."""
    if "T" in v:
        return datetime.fromisoformat(v) + timedelta(days=days)
    return datetime.combine(date.fromisoformat(v) + timedelta(days=days), datetime.max.time()).replace(second=0, microsecond=0)

# Nobody has these on the schedule that morning
UNPLANNED = {"PRN", "FOLLOWUP", "TRANSFER", "TRANSFER_DC", "DEATH"}

def start_of(v):
    return datetime.fromisoformat(v[:10] + "T00:00")

def plan(v):
    return datetime.fromisoformat(v[:10] + "T07:00")

def month_end(m):
    y, n = map(int, m.split("-"))
    return datetime(y + (n == 12), n % 12 + 1, 1) - timedelta(minutes=1)

def quarter_end(q):
    y, n = q.split(" Q")
    return month_end(f"{y}-{int(n) * 3:02d}")

class Context:
    """Facts from other files that say when a field became known."""
    def __init__(self, rows):
        self.referral = {r["patient_id"]: r for r in rows("operations/referrals.jsonl")}
        self.visit = {}; self.last = {}; self.first = {}; self.began = {}
        for b in ("north", "south", "east", "west"):
            for v in rows(f"patients/{b}-visits.jsonl"):
                k = end(v["synced_at"] or v["date"]); p = v["patient_id"]
                self.visit[v["visit_id"]] = k
                self.last[p] = max(k, self.last.get(p, k)); self.first[p] = min(k, self.first.get(p, k)); self.began[p, v["episode"]] = min(k, self.began.get((p, v["episode"]), k))
        self.stays = {}
        for r in rows("operations/hospital-stays.jsonl"): self.stays.setdefault(r["patient_id"], []).append((r["from"], r["to"], end(r["agency_learned"])))
        self.gone = {r["patient_id"]: end(r["discharged"]) for r in rows("operations/after-discharge.jsonl")}
        self.paid = {}
        for r in rows("operations/remittances.jsonl"):
            self.paid.setdefault(r["claim_id"], []).append(end(r["paid"]))
        self.denied = {r["claim_id"]: end(r["denied"]) for r in rows("operations/denials.jsonl")}

    def scheduled(self, v):
        """When a visit went on the schedule. The data has no booking time, so the choice is that a week's schedule is set by its Monday, and never before
        what the visit depends on: the referral's decision, the admission that began this stretch of care, or the return from a hospital."""
        p, d = v["patient_id"], v["date"]; day = date.fromisoformat(d); monday = start_of((day - timedelta(days=day.weekday())).isoformat())
        needs = [end(self.referral[p]["decided_at"])]
        if self.began[p, v["episode"]] != self.visit[v["visit_id"]]: needs.append(self.began[p, v["episode"]])
        needs += [max(learned, end(to)) for start, to, learned in self.stays.get(p, []) if to and start <= d and to <= d]
        return max(monday, min(max(needs), start_of(d)), end(self.referral[p]["decided_at"]))

def parts(source, r, c):
    """Yields (known_at, {fields}) for one record."""
    r = {k: v for k, v in r.items() if k != "made_up"}
    later = []
    def take(when, *names, **instead):
        got = {n: r.pop(n) for n in names if n in r}
        got.update(instead)
        if got and any(v is not None for v in got.values()):
            later.append((when, got))
    p = r.get("patient_id")
    s = source.split("/")[-1].rsplit(".", 1)[0]
    if source.startswith("agency/"):
        when = end(r["completed"]) if s == "training" else end(r["last_checked"]) if s == "credentials" else ALWAYS
    elif source.startswith("patients/"):
        s = s.split("-", 1)[1]
        if s == "patients":
            when = end(c.referral[p]["received_at"])
            st = r["status"]
            take(end(c.referral[p]["decided_at"]) if st.startswith("Declined") else c.gone.get(p) or c.last.get(p) or end(c.referral[p]["decided_at"]), "status")
            take(c.first.get(p, when), "home_hazards")
        elif s == "documents":
            when = end(r["known_at"])
            if r.get("signed_at") and end(r["signed_at"]) > when and r["signed_at"][:10] > r["known_at"][:10]:
                take(end(r["signed_at"]), "signed_at")
        elif s == "visits":
            # The week's schedule is known ahead. How a visit went is known when it syncs.
            done = end(r["synced_at"] or r["date"]); when = c.scheduled(r)
            if r["status"] != "scheduled" and (r["visit_type"] in UNPLANNED or when >= done):
                when = done
            elif r["status"] != "scheduled":
                later.append((done, {k: r.get(k) for k in ("status", "visit_type", "start", "end", "miles", "synced_at", "note_id", "assessment_id", "missed_reason")}))
                r = {k: r[k] for k in ("visit_id", "patient_id", "episode", "day", "visit_type", "also", "discipline", "role", "staff_id", "date")} | {"status": "scheduled"}
                if r["visit_type"] == "NOT_ADMITTED":
                    r["visit_type"] = "SOC"
        elif s == "visit-entries":
            when = c.visit[r["visit_id"]]
        elif s == "assessments":
            when = end(r["completed"]); take(end(r["sent_to_medicare"]), "sent_to_medicare", "medicare_reply")
        else:  # orders
            when = end(r["taken"]); take(end(r["sent"]), "sent") if r["sent"] else None
            take(end(r["signed"]), "signed") if r["signed"] else None
    elif s == "referrals":
        when = end(r["received_at"])
        take(end(r["decided_at"]), "decision", "decided_at", "decided_by", "decline_reason")
        # An admission can fail at the first visit, so the decision first reads Accepted
        if later and later[0][1].get("decision") == "Accepted, not admitted":
            later[0][1]["decision"] = "Accepted"; later.append((max(later[0][0] + timedelta(minutes=1), c.last.get(p) or end(r["first_visit"])), {"decision": "Accepted, not admitted"}))
        if r.get("first_visit"):
            take(max(end(r["first_visit"]), c.first.get(p, ALWAYS)), "first_visit")
    elif s == "claims":
        i = r["claim_id"]; st = r.pop("status"); paid = r.pop("paid_cents")
        when = max([end(r["to"])] + [c.visit[v] for v in r["visit_ids"] if v in c.visit])
        r["status"] = "On hold" if st == "On hold" else "Not sent yet"
        if r["sent"]:
            sent = max(end(r["sent"]), when); r.pop("sent_", None)
            later.append((sent, {"sent": r["sent"], "status": "Sent"})); r["sent"] = None
        if i in c.denied:
            later.append((c.denied[i], {"status": "Denied"}))
        if i in c.paid:
            later.append((max(c.paid[i]), {"status": st if st != "Denied" else "Denied", "paid_cents": paid}))
    elif s == "denials":
        when = end(r["denied"]); final = r["outcome"]; r["outcome"] = "Open"
        if r["appealed"]:
            take(end(r["appealed"]), "appealed")
        if final != "Open":
            later.append((max(c.paid[r["claim_id"]]), {"outcome": final}))
    elif s == "after-discharge":
        when = end(r["discharged"])
        if r["follow_up_call"]: take(end(r["follow_up_call"]), "follow_up_call")
        if r["unplanned_hospital_stay"]: take(end(r["unplanned_hospital_stay"]), "unplanned_hospital_stay")
        take(end(r["watch_ends"]), "home_at_31_days")
    elif s == "authorizations":
        when = end(r["asked"]); r["answered"] and take(max(when, end(r["answered"])), "answered", "answer", "approved_visits", "first_day", "last_day")
    elif s == "hospital-stays":
        when = end(r["agency_learned"])
        if r["to"]: take(max(when, end(r["to"])), "to")
        take(max([when] + [x[0] for x in later]), "expected_back")
    elif s == "record-requests":
        when = end(r["asked"]); take(end(r["sent"]), "sent")
        take(end(r["due"]), "outcome")  # no answer date in the data, so it shows from the due date
    elif s in ("complaints", "incidents", "infections"):
        when = end(r["opened"])
        if r["closed"]: take(end(r["closed"]), "closed")
    elif s == "supplies":
        when = end(r["ordered"]); take(end(r["arrived"]), "arrived") if r["arrived"] else None
    elif s == "medicines":
        when = end(c.referral[p]["received_at"]); take(c.first.get(p, when), "in_the_home")
        if end(r["last_filled"]) > when: take(end(r["last_filled"]), "last_filled")
    elif s == "on-call":
        when = plan(r["date"]); take(end(r["tested_at"]), "tested_at") if r["tested_at"] else None
    elif s == "referral-platform":
        when = end(r["at"]); take(when + timedelta(minutes=r["we_answered_in_minutes"] or 0), "result", "we_answered_in_minutes")
    elif s == "after-hours-calls":
        when = end(r["at"]); take(when + timedelta(minutes=r["answered_in_minutes"] or 0), "answered_in_minutes", "outcome")
    elif s == "lab-and-imaging":
        when = end(r["in_chart_at"])
    elif s == "electronic-visit-verification":
        when = end(r["end"])
    elif s in ("time-off",):
        when = plan(r["from"])
    elif s == "open-capacity":
        when = plan(r["week_of"])
    elif s == "payroll-weeks":
        when = end(r["week_of"], 6)
    elif s in ("ledger", "patient-survey-by-month"):
        when = month_end(r["month"])
    elif s in ("budget", "last-year-by-month"):
        when = ALWAYS  # a budget and last year's numbers are known before the year starts
    elif s == "medicare-reports":
        when = quarter_end(r["period"])
    else:
        for f in ("at", "sent", "checked_at", "checked", "made", "paid", "date"):
            if r.get(f):
                when = end(r[f]); break
        else:
            raise ValueError("No rule for when this file is known: " + source)
    yield when, r
    yield from later

# Dates that are allowed to be later than the moment they're known, because they're plans or limits
PLANNED = {"appeal_due", "due", "follow_up_at", "clock", "next_try", "needed_by", "home_on", "ordered_start", "promised_start", "last_day", "first_day", "expires", "ends",
           "watch_ends", "to", "week_of", "birth_date"}

# In a note or an order, a later date is a plan only when these words lead into it
PLAN_WORDS = re.compile(r"(certification( \d{4}-\d\d-\d\d to)?|start on|planned to end on) $", re.I)

def leaks(source, when, body):
    """Dates inside a part that are later than the moment the part is known."""
    if when == ALWAYS:
        return []
    out = []
    for k, v in body.items():
        if k in PLANNED or k == "date" and body.get("status") == "scheduled":
            continue
        for m in FULL.finditer(str(v)):
            t = m.group(0)
            late = datetime.fromisoformat(t) > when if "T" in t else t > when.date().isoformat()
            if late and not PLAN_WORDS.search(str(v)[:m.start()]):
                out.append((source, k, t))
    return out
