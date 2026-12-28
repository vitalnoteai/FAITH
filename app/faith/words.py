"""Plain words for what's in the record, so a screen never shows a file's own field names."""
import csv, os
from datetime import datetime, timedelta
from .schema import ROOT

with open(os.path.join(ROOT, "registers", "VISIT-TYPES.csv"), encoding="utf-8") as h:
    VISIT = {r["visit_type"]: r["name"] for r in csv.DictReader(h)}
with open(os.path.join(ROOT, "registers", "SKILLED-NEEDS.csv"), encoding="utf-8") as h: NEEDS = list(csv.DictReader(h))
BRANCHES = ["North", "South", "East", "West"]          # One running copy serves one agency, and web.make puts that agency's own branches here
def digits(t):
    """A keyboard in another language can type a number in its own digits, which look right and aren't the ones a date is made of. The number stays the same."""
    return t if not isinstance(t, str) or t.isascii() else "".join(str(int(x)) if x.isdecimal() else x for x in t)
DISCIPLINE = {"SN": "Skilled nursing", "PT": "Physical therapy", "OT": "Occupational therapy", "ST": "Speech therapy", "AIDE": "Home health aide", "MSW": "Social work"}
SOURCE = {"visits": ("Visits", "calendar"), "visit-entries": ("What was charted", "edit"), "documents": ("Documents", "file"), "orders": ("Orders & signatures", "check"), "assessments": ("Assessments", "chart"),
          "medicines": ("Medicines", "plus"), "referrals": ("Referral", "users"), "hospital-stays": ("Hospital stays", "activity"), "lab-and-imaging": ("Lab & imaging", "activity"), "home-readings": ("Home readings", "activity"),
          "supplies": ("Supplies", "layers"), "patient-messages": ("Messages with the patient", "message"), "claims": ("Claims", "money"), "authorizations": ("Approvals", "shield"), "faxes": ("Faxes", "mail"),
          "after-hours-calls": ("After-hours calls", "phone"), "after-discharge": ("The 31 days after", "home"), "incidents": ("Incidents", "alert"), "complaints": ("Complaints", "alert"), "infections": ("Infections", "alert"),
          "denials": ("Denials", "alert"), "remittances": ("Payments", "money"), "claim-replies": ("Claim replies", "money"), "eligibility-checks": ("Coverage checks", "shield"), "promises": ("Promises made", "check"),
          "ambulance-runs": ("Ambulance runs", "alert"), "phone-number-checks": ("Phone checks", "phone"), "admission-notices": ("Notice to Medicare", "mail"), "electronic-visit-verification": ("Visit verification", "check"),
          "record-requests": ("Record requests", "file"), "chart-activity": ("Chart activity", "clock"), "partner-fix": ("Requests to offices", "message"), "partner-week": ("The week's one change", "check"), "partner-call": ("Calls owed to offices", "phone"), "staff": ("Your staff record", "user"), "credentials": ("Licenses and cards", "shield"), "training": ("Training", "check"), "time-off": ("Time off", "calendar"), "payroll-weeks": ("Pay by week", "money"), "sign-ins": ("Sign-ins to the chart", "lock"), "staff-messages": ("Messages with other staff", "message"),
          "on-call": ("On call", "phone"), "pattern-answer": ("What you answered", "edit"), "own-pattern": ("Patterns in your work", "activity"), "leader-action": ("Actions a leader took on", "check"), "message": ("Messages in FAITH", "message"), "clock": ("Dates being counted", "clock"), "need-line": ("What a patient needs next", "layers"), "partner-seat": ("Office sign-ins", "lock"), "open-capacity": ("Openings posted", "calendar"), "flag-judgment": ("Whether a flag was real", "check"), "quiet-line": ("What FAITH keeps quiet", "layers"), "flag-kind": ("Kinds of flag", "shield"), "outage": ("Times the chart stopped", "activity"), "outage-match": ("Visits matched to the chart", "check"), "visit-draft": ("Changes typed and not saved", "edit"), "report-share": ("Reports shared", "file"), "step-work": ("Our own steps on a referral", "check"), "workflow-source": ("Sources for a workflow", "file"), "workflow-words": ("Words from a source", "file"), "workflow-piece": ("Lines from a source", "file"), "workflow-draft": ("Workflow drafts", "layers"), "workflow-step": ("Steps in a draft", "layers"), "workflow-clash": ("Steps two people changed", "layers"), "workflow-run": ("Workflow runs", "activity"), "workflow-yes": ("Yeses to a draft", "check")}
CARE = "visits visit-entries documents orders assessments medicines referrals hospital-stays lab-and-imaging home-readings supplies patient-messages".split()
SCORES = [("eating", "Eating"), ("oral_hygiene", "Oral hygiene"), ("toileting_hygiene", "Toileting"), ("roll_left_right", "Roll left and right"), ("lying_to_sitting", "Lying to sitting"), ("sit_to_stand", "Sit to stand"),
          ("chair_transfer", "Chair transfer"), ("toilet_transfer", "Toilet transfer"), ("walk_10_feet", "Walk 10 feet"), ("walk_50_feet", "Walk 50 feet")]

def source(s): return SOURCE.get(s, (s.replace("-", " ").capitalize(), "file"))

def nice_day(v):
    try: d = datetime.fromisoformat(str(v)[:10])
    except ValueError: return str(v)
    return f"{d:%b} {d.day}, {d:%Y}"

def clock_time(value):
    """Portable hour without a leading zero, including noon and midnight."""
    return value.strftime("%I:%M %p").lstrip("0")

def dollars(cents): return "not on file" if cents is None else f"{'-' if cents < 0 else ''}${abs(cents) / 100:,.2f}"
def short_day(v): return nice_day(v).rsplit(",", 1)[0]
def low(t): return t if not t or t[1:2].isupper() or t.split()[0].endswith("'s") else t[0].lower() + t[1:]          # inside a sentence: an intake nurse, and still an RN, and still Parkinson's
def a(t): return f"{'an' if t[:1].lower() in 'aeiou' or t[:1] in 'FHLMNRSX' and t[1:3].isupper() else 'a'} {t}"          # an LPN and an RN, the way they're said

def visit(b):
    """Title, line under it, tag, tone."""
    s = b.get("status"); t = VISIT.get(b.get("visit_type"), b.get("visit_type") or "Visit")
    tag, tone = {"done": ("Done", "mint"), "missed": ("Missed", "red")}.get(s, ("To do", "cyan"))
    return t, DISCIPLINE.get(b.get("discipline"), b.get("discipline") or ""), tag, tone

def record(src, b, names):
    """The two lines a closed record shows, with a tag when one matters."""
    who = names.get(b.get("staff_id") or b.get("taken_by"), "")
    if src == "visits":
        t, d, tag, tone = visit(b); return t, " · ".join(x for x in (short_day(b.get("date", "")), who or d) if x), tag, tone
    if src == "documents": return b.get("kind", "Document"), " · ".join(x for x in (nice_day(b.get("dated", "")), b.get("author")) if x), "" if b.get("signed_at") else "Not signed", "amber"
    if src == "orders": return b.get("kind", "Order"), "Taken " + nice_day(b.get("taken", "")), "Signed" if b.get("signed") else "Needs signature", "mint" if b.get("signed") else "amber"
    if src == "assessments": return b.get("reason_name", "Assessment"), " · ".join(x for x in (nice_day(b.get("completed", "")), who) if x), f"Function {b['function_total']}" if b.get("function_total") else "", "cyan"
    if src == "medicines":
        if b.get("stopped"): return b["medicine"], "Stopped " + nice_day(b["stopped"]), "Stopped", ""
        if b.get("settled"): return b.get("now") or b["medicine"], "Settled with the doctor", "", ""
        odd = b.get("on_hospital_list") != b.get("on_office_list"); return b.get("medicine", "Medicine"), "On one list and not the other" if odd else "Lists agree", "Check" if odd else "", "amber"
    if src == "claims": return "Claim " + short_day(b.get("from", "")) + " to " + short_day(b.get("to", "")), b.get("claim_id", ""), b.get("status", ""), {"Paid": "mint", "Paid on appeal": "mint", "Denied": "red", "On hold": "amber"}.get(b.get("status"), "cyan")
    if src == "referrals": return "Referral", "Received " + nice_day(b.get("received_at", "")), b.get("decision") or "Waiting", "mint" if b.get("decision") == "Accepted" else "amber"
    if src == "visit-entries": return VISIT.get(b.get("visit_type"), "Visit"), nice_day((b.get("entries") or [{}])[0].get("at", "")), "", "cyan"
    if src == "hospital-stays": return b.get("kind", "Hospital stay"), "From " + nice_day(b.get("from", "")) + (" to " + nice_day(b["to"]) if b.get("to") else ""), "" if b.get("to") else "In hospital", "red"
    first = next((str(b[k]) for k in ("what", "item", "test", "kind", "about", "text", "result") if b.get(k)), source(src)[0])
    when = next((nice_day(b[k]) for k in ("date", "at", "asked", "ordered", "opened", "checked_at", "checked", "sent", "paid", "denied", "discharged") if b.get(k)), "")
    return first[:90], when, "", "cyan"

SKIP = {"patient_id", "visit_id", "doc_id", "order_id", "assessment_id", "claim_id", "note_id", "branch", "visit_ids", "text", "entries", "function_scores", "diagnoses", "frequencies", "also", "synced_at", "known_at"}

def facts(b, names):
    """Whatever's left of a record, in readable pairs."""
    out = []
    for k, v in b.items():
        if k in SKIP or v in (None, "", []): continue
        if isinstance(v, bool): v = "Yes" if v else "No"
        elif isinstance(v, list): v = ", ".join(", ".join(map(str, x.values())) if isinstance(x, dict) else str(x) for x in v)
        elif k == "visit_type": v = VISIT.get(v, v)
        elif k == "discipline": v = DISCIPLINE.get(v, v)
        elif isinstance(v, str) and v in names: v = names[v]
        elif isinstance(v, str) and len(v) >= 10 and v[4:5] == "-" and v[7:8] == "-": v = nice_day(v) + (", " + clock_time(datetime.fromisoformat(v)) if "T" in v else "")
        elif k.endswith("_cents"): v = f"${v / 100:,.2f}"
        out.append((k.replace("_cents", "").replace("_id", "").replace("_", " ").capitalize(), v))
    return out

LATER = {("orders", "sent"): ("Order sent", "cyan"), ("orders", "signed"): ("Order signed", "mint"), ("documents", "signed_at"): ("Document signed", "mint"), ("referrals", "decision"): ("Referral decided", "mint"), ("referrals", "first_visit"): ("First visit made", "mint"),
         ("assessments", "sent_to_medicare"): ("Assessment sent to Medicare", "cyan"), ("claims", "sent"): ("Claim sent", "cyan"), ("claims", "paid_cents"): ("Claim paid", "mint"), ("claims", "status"): ("Claim changed", "amber"), ("hospital-stays", "to"): ("Left the hospital", "mint"),
         ("patients", "status"): ("Status changed", "amber"), ("patients", "phone"): ("Phone number changed", "amber"), ("patients", "address"): ("Address changed", "amber"), ("supplies", "arrived"): ("Supply arrived", "mint"), ("authorizations", "answered"): ("Approval answered", "mint"),
         ("after-discharge", "home_at_31_days"): ("The 31 days ended", "mint"), ("after-discharge", "follow_up_call"): ("Follow-up call", "cyan"), ("denials", "appealed"): ("Denial appealed", "amber")}

def event(src, first, body, whole, names):
    """One line on the timeline, or None for parts nobody needs to see there."""
    if src in ("visit-entries", "chart-activity", "electronic-visit-verification", "medicines", "phone-number-checks"): return None
    if src == "visits":
        if body.get("status") == "scheduled": return None
        t, d, tag, tone = visit(whole); return f"{t}: {tag.lower()}", names.get(whole.get("staff_id"), d) + (". " + whole["missed_reason"] if whole.get("missed_reason") else ""), tone
    if first:
        t, sub, tag, tone = record(src, whole, names); label = source(src)[0]
        return ({"patients": "Patient added", "orders": f"Order taken: {t}", "assessments": f"Assessment: {t}", "referrals": "Referral received"}.get(src) or (t if src == "documents" else f"{label}: {t}"), "" if src in ("patients", "referrals") else sub, "red" if src == "hospital-stays" else "cyan")
    for k in body:
        if (src, k) in LATER:
            t, tone = LATER[(src, k)]; v = body[k]
            return t, (record(src, whole, names)[0] if src in ("orders", "documents", "assessments", "supplies", "claims") else "") or (str(v) if k in ("status", "decision", "phone") else ""), tone
    return None

# A: the license or registry each job works under. license_for() in schema.py says the same in the database, and a test holds them together
LICENSE = {"RN": "Registered nurse license", "LPN": "Practical nurse license", "PT": "Physical therapist license", "PTA": "Physical therapist assistant license", "OT": "Occupational therapist license", "COTA": "Occupational therapy assistant license", "ST": "Speech therapist license", "MSW": "Social worker license", "AIDE": "Home health aide registry"}
TITLE = {"RN": "Registered nurse", "LPN": "Practical nurse", "PT": "Physical therapist", "PTA": "Physical therapist assistant", "OT": "Occupational therapist", "COTA": "Occupational therapy assistant", "ST": "Speech therapist", "MSW": "Social worker", "AIDE": "Home health aide"}          # A
