"""Stable, permission-filtered starting points shared by Home, both menus and search."""
from flask import g
from . import access

# Only link to a specific record after the user chooses it. A task can also have
# a more specific entry than the associated screen, such as the PDF form.
GROUPS = (
    ("Daily work", (
        ("OP01", "Home", "home", "today morning handoff"),
        ("OP09", "Patients", "users", "search find patient chart record roster"),
        ("OP05", "Visit schedule", "calendar", "schedule visits calendar"),
        ("OP02", "Referrals", "clipboard", "intake referral queue"),
        ("OP07", "Assigned tasks", "check", "my work handoff"),
        ("CL08", "My visit notes", "file", "adapt write dictate draft sign chart documentation"),
        ("CM02", "Messages", "message", "inbox conversations"),
        ("updates", "Chart updates", "activity", "new today recent changes records"),
        ("ST07", "Notifications", "bell", "alerts"),
    )),
    ("Patient care", (
        ("packet", "Upload a referral PDF", "file", "intake packet new referral import fax"),
        ("CN01", "Review patient needs", "heart", "open tasks patient overdue"),
        ("IN03", "Check staff availability", "calendar", "coverage compare visits workload days off"),
        ("IN02", "Review chart history", "clock", "evidence changes conflict audit"),
        ("CL07", "Compare medications", "file", "medication reconciliation drugs"),
        ("orders", "Unsigned orders", "file", "order signature overdue"),
        ("visits", "Today’s visits", "calendar", "missed complete visits"),
        ("OP06", "Visit coverage", "calendar", "schedule staff missed visits routing"),
        ("OP10", "Staff availability", "users", "team roster"),
        ("CM01", "Visit confirmations", "check", "confirm schedule"),
        ("CM04", "Callback requests", "message", "calls messages"),
        ("CNS", "Patient concerns", "alert", "complaints"),
        ("SPL", "Supplies", "layers", "equipment"),
    )),
    ("Billing and payments", (
        ("CLM", "Claims", "file", "billing submit claims"),
        ("DNL", "Denials and appeals", "alert", "billing denied claims"),
        ("RV02", "Authorizations", "clock", "approval deadlines"),
        ("RV01", "Billing issues", "money", "reimbursement gaps"),
        ("RRL", "Record requests", "file", "documentation"),
        ("RV12", "Unpaid balances", "money", "receivables aging"),
        ("RVT", "Payment totals", "chart", "revenue"),
    )),
    ("Reports and quality", (
        ("EX01", "Agency performance", "chart", "leadership overview reports"),
        ("BD04", "Work delays", "clock", "bottlenecks agency flow overdue"),
        ("ME01", "Performance measures", "activity", "metrics indicators reports"),
        ("QA01", "Quality reports", "shield", "programs submissions"),
        ("EX04", "Staff workload", "users", "visits"),
        ("EX02", "Referral sources", "building", "leadership partners relationships"),
        ("RDY", "Daily referrals", "clipboard", "referral days"),
        ("OPN", "Available openings", "calendar", "capacity"),
        ("PRF", "Weekly referral review", "layers", "week five"),
    )),
    ("Practice agency", (
        ("addpatient", "Add a practice patient", "users", "new patient create register enter manually"),
        ("review", "Review synthetic charts", "file", "upload import csv batch review synthetic patient charts"),
        ("ADD", "Import practice data", "layers", "add records patients file templates"),
        ("BAT", "Review past imports", "layers", "batches"),
        ("PRC", "Simulate calls and messages", "message", "practice agency patient journey"),
        ("SCN", "Practice scenarios", "layers", "staged scenes"),
        ("switch", "Switch staff role", "user", "test work as employee"),
        ("clock", "Set practice date and time", "calendar", "clock day people"),
    )),
    ("Account and administration", (
        ("AC04", "Profile and preferences", "user", "account settings password"),
        ("PPL", "Staff accounts", "users", "people access"),
        ("AD01", "Agency settings", "settings", "organization"),
        ("AD03", "Connections", "layers", "integrations"),
        ("AD07", "Agency rules", "file", "sources policy"),
        ("WF01", "Workflows", "layers", "procedures"),
        ("log", "Activity log", "shield", "audit history"),
        ("ai", "AI spending", "chart", "cost limit"),
    )),
)
TOOLS = {key: (title, icon, words, group) for group, rows in GROUPS for key, title, icon, words in rows}
NOTE_SCREENS = {"CL08", "ADP1", "ADP2", "ADP3", "ADP4", "EV01", "EV02", "EV03", "EV04", "EV05"}
PICK_PATIENT = {"CN01", "CN02", "CN03", "CL01", "CL03", "CL07", "WKS", "WOR", "COD", "IN01", "IN02", "CM03"}


def destination(k, key):
    if key == "OP01": return "/"
    if key == "IN01" and k.may_open(key) and k.may_open("OP09"): return "/patients"
    if key == "updates": return "/new" if k.may("patients") else None
    if key in ("switch", "clock"):
        return ("/more#staff-role" if key == "switch" else "/more") if g.me["real_role"] == "Founder" else None
    if key == "review": return "/practice/review" if g.me["real_role"] == "Founder" and k.may_open("PRC") else None
    if key == "log": return "/log" if g.me["role"] in access.SEES_LOG else None
    if key == "ai": return "/ai" if g.me["role"] == "Founder" else None
    if key in ("orders", "visits"): return "/list/" + key if k.may(key) and k.may("patients") else None
    if key == "packet":
        return "/operations/referrals?upload=1" if k.may_open("OP02") and all(k.may_write(x) for x in ("referrals", "patients", "documents", "faxes")) else None
    if key == "addpatient":
        return "/practice/add/patients" if k.may_open("ADD") and k.may_write("patients") and k.may_write("referrals") else None
    if not k.may_open(key): return None
    if key == "CM02": return "/communications/inbox"
    if key in NOTE_SCREENS: return "/my/visit-notes"
    if key in PICK_PATIENT and k.may_open("OP09"): return "/patients?for=" + key
    return k.url(key, patientId=None)


def groups(k):
    for group, items in GROUPS:
        links = [(key, label, icon, words, url) for key, label, icon, words in items if (url := destination(k, key))]
        if links: yield group, links


def rail(k, sid, link):
    """A role keeps the same primary navigation when switching between screens."""
    daily = ["OP01", "OP09", "OP05", "OP02", "OP07", "CM02"]
    role = g.me["role"]
    if role == "Business development": daily = ["OP01", "RDY", "OPN", "PRF", "CM02"]
    elif role in ("Biller", "Billing lead", "Finance lead", "Coder"): daily = ["OP01", "CLM", "DNL", "RV02", "OP07", "OP09"]
    extra = ["EX01", "BD04", "CLM", "QA01", "updates"]
    if role == "Founder": extra = ["EX01", "BD04", "CLM", "PRC", "switch"]
    # Keep the referral decision independent of reimbursement, including menu links.
    if sid in {"OP02", "OP03", "RF01", "RF02", "RF03", "RF04"}:
        daily = [key for key in daily if key not in ("CLM", "DNL", "RV02")]
        extra = [key for key in extra if key not in ("CLM", "DNL", "RV02")]
    def build(keys):
        return [link(key, *TOOLS[key][:2], href, sid == key or key == "updates" and href == "/new" and sid == "new")
                for key in keys if (href := destination(k, key))]
    return build(daily), build([key for key in extra if key not in daily][:5])
