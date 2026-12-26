"""Who may see what. First drafts from registers/WORKSPACES.csv, held as data so a person can change them on a screen later.

all: every record. branch: the person's branch. mine: patients the person has seen or is seeing today. Nothing listed means
nothing is sent. The database enforces it, so a page can't show a row by mistake."""

CLINICAL = "patients documents visits visit-entries assessments orders medicines home-readings lab-and-imaging hospital-stays supplies patient-messages referrals".split()
WATCH = "complaints incidents infections after-hours-calls after-discharge ambulance-runs".split()
PLACES = "branches practitioners referral-offices payers policies".split()
PEOPLE = "staff credentials training time-off".split()
DESK = "on-call open-capacity".split()
MONEY = "claims claim-replies remittances denials record-requests authorizations eligibility-checks admission-notices electronic-visit-verification payer-visit-rates".split()
BOOKS = "bank-deposits ledger budget payroll-weeks".split()
GROWTH = "referral-platform promises office-visits-by-business-development referral-offices open-capacity".split()
LEAD = "last-year-by-month medicare-reports patient-survey-by-month quality-and-board-meetings vendor-notices vendor-contracts".split()
SYSTEM = "sign-ins chart-activity staff-messages phone-number-checks faxes".split()
EVERYTHING = sorted(set(CLINICAL + WATCH + PLACES + PEOPLE + DESK + MONEY + BOOKS + GROWTH + LEAD + SYSTEM))

# What FAITH works out and the 35 shared records are read by whoever may read the record they come from.
# LIKE[kind] = that record. A step that adds a kind adds its line here, and nobody sees the kind until it does.
LIKE = {**{k: "assessments" for k in "window skilled-need-on-a-patient need-line function-comparison note-section note-line note-version visit-entry finding option earlier-work fact need-standing episode-goal function function-answers".split()},
        **{k: "patients" for k in "contact emergency visit-time confirmation episode clock needs-list work-line".split()}, **{k: "patient-messages" for k in "message conversation communication-event".split()},
        **{k: "referrals" for k in "referral referral-check mismatch-referral first-brief intake-line".split()}, "promise": "promises", "outside-request": "faxes", "coverage": "on-call", "plan-answer": "authorizations", "patient-day": "patients", "not-worked-out": "patients", "patient-visits": "visits", "aide-tasks": "visits", "aide-plan": "visits", "mismatch-visit": "assessments", "brief": "assessments", "reading": "assessments", "wound": "assessments", "plan-proposal": "orders", "result-receipt": "lab-and-imaging"}
LEADS_ONLY = "rule permission action result prediction connection translation match protection cause ai-call agency-setting".split()

def g(scope, *lists):
    return {s: scope for l in lists for s in l}

FIELD = {**g("mine", CLINICAL), **g("branch", DESK), **g("all", PLACES)}
MANAGER = {**g("branch", CLINICAL, WATCH, DESK, PEOPLE, ["authorizations", "promises", "faxes"]), **g("all", PLACES)}
RULES = {
    "Founder": g("all", EVERYTHING),
    **{r: FIELD for r in ("RN", "LPN", "PT", "PTA", "OT", "COTA", "ST", "MSW")},
    "AIDE": g("mine", ["patients", "visits", "supplies"]),
    "Patient care manager": MANAGER, "Branch manager": {**MANAGER, **g("all", LEAD)},
    **{r: {**g("branch", ["referrals", "patients", "documents", "eligibility-checks", "faxes", "promises", "medicines", "phone-number-checks"], DESK), **g("all", PLACES)} for r in ("Intake nurse", "Intake coordinator")},
    "Scheduler": {**g("branch", ["patients", "visits", "patient-messages", "time-off", "staff"], DESK), **g("all", PLACES)},
    "Orders clerk": {**g("branch", ["patients", "orders", "documents", "faxes"]), **g("all", PLACES)},
    "Authorization clerk": {**g("branch", ["patients", "authorizations", "eligibility-checks", "visits", "orders"]), **g("all", PLACES)},
    **{r: {**g("all", MONEY, PLACES, ["patients", "visits", "orders", "assessments", "documents"])} for r in ("Biller", "Coder", "Billing lead")},
    "Finance lead": g("all", MONEY, BOOKS, LEAD, PLACES),
    "Business development": {**g("branch", GROWTH), **g("all", PLACES)},
    **{r: g("all", CLINICAL, WATCH, PLACES, PEOPLE, DESK, LEAD) for r in ("Director of nursing", "Quality lead")},
    "Administrator": g("all", EVERYTHING),
    **{r: g("all", CLINICAL, WATCH, PLACES, PEOPLE, SYSTEM) for r in ("Compliance lead", "Privacy officer")},
    "Human resources lead": g("all", PEOPLE, ["branches"]),
    "Information systems lead": g("all", ["sign-ins", "vendor-notices", "vendor-contracts", "branches"]),
    "Supply clerk": g("all", ["supplies", "branches"]),
}
for _r, _d in RULES.items():
    _d = RULES[_r] = dict(_d); _d.update({k: _d[v] for k, v in LIKE.items() if v in _d})
    if _r in ("Founder", "Administrator", "Compliance lead", "Privacy officer", "Director of nursing", "Quality lead", "Information systems lead"): _d.update({k: "all" for k in LEADS_ONLY})
KINDS = sorted(set(EVERYTHING + list(LIKE) + LEADS_ONLY))
RULES["Part of FAITH"] = g("all", KINDS)

# Who may add to which records. The scope works as it does above. Signing has its own checks on top, because a screen that lets
# someone write a record never means they may sign it.
CHARTING = "aide-plan visit-entry note-section note-line note-version visits visit-entries assessments medicines home-readings orders documents function-comparison skilled-need-on-a-patient need-line fact window infections incidents supplies lab-and-imaging".split()
TALKING = "message conversation communication-event contact confirmation visit-time patient-messages emergency after-hours-calls outside-request promise".split()
GOALS = "episode-goal function-answers plan-proposal result-receipt".split()          # what counts as success, and the answers Medicare's formula asks for. An assistant can't set either, or read a corrected result for the nurse
FRONT_DOOR = "referral referral-check referrals documents faxes patients eligibility-checks promises".split()
_office = {**g("branch", TALKING, FRONT_DOOR, CHARTING, GOALS, ["authorizations", "hospital-stays", "time-off", "open-capacity", "on-call", "earlier-work", "finding", "complaints"])}
WRITES = {
    "Founder": g("all", KINDS), "Part of FAITH": g("all", KINDS),
    **{r: g("mine", CHARTING, TALKING, ["earlier-work", "finding", "hospital-stays"], GOALS if r in ("RN", "PT", "OT", "ST") else []) for r in ("RN", "PT", "OT", "ST", "MSW", "LPN", "PTA", "COTA")},
    "AIDE": g("mine", ["visit-entry", "note-section", "note-line", "note-version", "visits", "visit-entries", "documents", "message", "fact"]),
    "Patient care manager": _office, "Branch manager": _office,
    **{r: g("all", TALKING, FRONT_DOOR, CHARTING, GOALS, ["authorizations", "hospital-stays", "earlier-work", "finding", "complaints", "quality-and-board-meetings", "permission"]) for r in ("Director of nursing", "Administrator")},
    **{r: g("branch", FRONT_DOOR, ["visits", "outside-request", "message", "conversation", "communication-event", "contact", "promise", "need-line", "hospital-stays"]) for r in ("Intake nurse", "Intake coordinator")},
    "Scheduler": {**g("branch", ["visits", "visit-time", "confirmation", "patients", "time-off", "open-capacity", "need-line"], TALKING)},
    "Orders clerk": g("branch", ["orders", "documents", "faxes", "outside-request", "promise", "need-line", "communication-event"]),
    "Authorization clerk": g("branch", ["authorizations", "eligibility-checks", "outside-request", "promise", "need-line", "communication-event"]),
    **{r: g("all", ["claims", "claim-replies", "denials", "record-requests", "authorizations", "eligibility-checks", "outside-request", "promise", "remittances"]) for r in ("Biller", "Coder", "Billing lead")},
    "Finance lead": g("all", ["claims", "denials", "remittances", "bank-deposits", "ledger"]),
    "Business development": g("branch", ["promises", "promise", "office-visits-by-business-development", "referral-platform"]),
    **{r: g("all", ["complaints", "incidents", "infections", "quality-and-board-meetings", "earlier-work", "finding", "protection", "permission", "record-requests", "documents"]) for r in ("Quality lead", "Compliance lead", "Privacy officer")},
    "Human resources lead": g("all", ["credentials", "training", "staff", "time-off"]),
    "Information systems lead": g("all", ["connection", "translation", "match", "sign-ins", "vendor-notices"]),
    "Supply clerk": g("all", ["supplies"]),
}
SEES_MONEY = {"Founder", "Administrator", "Finance lead", "Billing lead", "Biller", "Coder"}
MAY_CHANGE = {"Founder": {"phone", "address"}, "Intake nurse": {"phone", "address"}, "Intake coordinator": {"phone", "address"}, "Scheduler": {"phone"}}
SEES_LOG = {"Founder", "Privacy officer", "Compliance lead", "Administrator"}

def strip(role, body):
    """Takes money out before anything is sent, for people whose job doesn't need it."""
    return body if role in SEES_MONEY else {k: v for k, v in body.items() if not k.endswith("_cents")}
