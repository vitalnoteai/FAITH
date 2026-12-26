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
SEES_MONEY = {"Founder", "Administrator", "Finance lead", "Billing lead", "Biller", "Coder"}
MAY_CHANGE = {"Founder": {"phone", "address"}, "Intake nurse": {"phone", "address"}, "Intake coordinator": {"phone", "address"}, "Scheduler": {"phone"}}
SEES_LOG = {"Founder", "Privacy officer", "Compliance lead", "Administrator"}

def strip(role, body):
    """Takes money out before anything is sent, for people whose job doesn't need it."""
    return body if role in SEES_MONEY else {k: v for k, v in body.items() if not k.endswith("_cents")}
