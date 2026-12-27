"""Who may see what. First drafts from registers/WORKSPACES.csv, held as data so a person can change them on a screen later.

all: every record. branch: the person's branch. mine: patients the person has seen or is seeing today. Nothing listed means
nothing is sent. The database enforces it, so a page can't show a row by mistake."""

CLINICAL = "patients documents visits visit-entries assessments orders medicines home-readings lab-and-imaging hospital-stays supplies patient-messages referrals".split()
PRIVATE = "complaints incidents".split()          # one case, for its owner and compliance only (HH-687)
WATCH = "infections after-hours-calls after-discharge ambulance-runs".split()
PLACES = "branches practitioners referral-offices payers policies".split()
PEOPLE = "staff credentials training time-off".split()
DESK = "on-call open-capacity".split()
MONEY = "claims claim-replies remittances denials record-requests authorizations eligibility-checks admission-notices electronic-visit-verification payer-visit-rates".split()
BOOKS = "bank-deposits ledger budget payroll-weeks".split()
GROWTH = "referral-platform promises office-visits-by-business-development referral-offices open-capacity".split()
LEAD = "last-year-by-month medicare-reports patient-survey-by-month quality-and-board-meetings vendor-notices vendor-contracts".split()
SYSTEM = "sign-ins chart-activity staff-messages phone-number-checks faxes".split()
EVERYTHING = sorted(set(CLINICAL + PRIVATE + WATCH + PLACES + PEOPLE + DESK + MONEY + BOOKS + GROWTH + LEAD + SYSTEM))

# What FAITH works out and the 35 shared records are read by whoever may read the record they come from.
# LIKE[kind] = that record. A step that adds a kind adds its line here, and nobody sees the kind until it does.
LIKE = {**{k: "assessments" for k in "window skilled-need-on-a-patient need-line function-comparison note-section note-line note-version visit-entry finding option earlier-work fact need-standing episode-goal function function-answers".split()},
        **{k: "patients" for k in "contact line-now emergency visit-time confirmation episode clock needs-list work-line".split()}, **{k: "patient-messages" for k in "message conversation communication-event".split()},
        **{k: "referrals" for k in "referral referral-check mismatch-referral first-brief intake-line".split()}, "promise": "patient-messages", "visit-yes": "visits", "visit-hold": "visits", "follow-line": "assessments", "trouble": "assessments", "outside-request": "faxes", "coverage": "on-call", "plan-answer": "authorizations", "patient-day": "patients", "not-worked-out": "patients", "patient-visits": "visits", "aide-tasks": "visits", "aide-plan": "visits", "mismatch-visit": "assessments", "brief": "assessments", "reading": "assessments", "wound": "assessments", "plan-proposal": "orders", "result-receipt": "lab-and-imaging",
    "visit-gap": "visits", "visit-offer": "visits", "approval-request": "authorizations", "medicine-line": "medicines", "supply-need": "supplies", "hospital-path": "hospital-stays", "coverage-check": "eligibility-checks", "doctor-question": "orders", "case-pattern": "quality-and-board-meetings", "plan-line": "vendor-contracts",
    **{k: "claims" for k in "claim-check claim-coming claim-due gap-line claim-work balance-work".split()}, **{k: "denials" for k in "denial-line appeal-work".split()}, **{k: "record-requests" for k in "record-packet packet-work".split()}, **{k: "bank-deposits" for k in "deposit-match money-tie money-work".split()}, "code-line": "orders", "code-work": "orders", "denial-lesson": "patients",
    **{k: "assessments" for k in "renewal way-out lesson episode-close mismatch-between mismatch-claim".split()}, **{k: "home-readings" for k in "concern concern-report concern-work".split()}}
LEADS_ONLY = "rule permission action result prediction connection translation match protection cause ai-call agency-setting effect-check looked-at".split()          # the last two are A's: what somebody saw when they asked where something ended up (AD06), and who looked at a setup step or a job's access (AC06, AD02)

def g(scope, *lists):
    return {s: scope for l in lists for s in l}

FIELD = {**g("mine", CLINICAL), **g("branch", DESK), **g("all", PLACES)}
MANAGER = {**g("branch", CLINICAL, WATCH, DESK, PEOPLE, ["authorizations", "promises", "faxes", "eligibility-checks"]), **g("all", PLACES)}
OPEN = [s for s in EVERYTHING if s not in PRIVATE]
RULES = {
    "Founder": g("all", OPEN),
    **{r: FIELD for r in ("RN", "LPN", "PT", "PTA", "OT", "COTA", "ST", "MSW")},
    "AIDE": g("mine", ["patients", "visits", "supplies", "visit-yes"]),
    "Patient care manager": MANAGER, "Branch manager": {**MANAGER, **g("all", LEAD)},
    **{r: {**g("branch", ["referrals", "patients", "documents", "eligibility-checks", "faxes", "promises", "medicines", "phone-number-checks"], DESK), **g("all", PLACES)} for r in ("Intake nurse", "Intake coordinator")},
    "Scheduler": {**g("branch", ["patients", "visits", "patient-messages", "time-off", "staff"], DESK), **g("all", PLACES)},
    "Orders clerk": {**g("branch", ["patients", "orders", "documents", "faxes"]), **g("all", PLACES)},
    "Authorization clerk": {**g("branch", ["patients", "authorizations", "eligibility-checks", "visits", "orders"]), **g("all", PLACES)},
    **{r: {**g("all", MONEY, PLACES, ["patients", "visits", "orders", "assessments", "documents", "faxes"])} for r in ("Biller", "Coder", "Billing lead")},
    "Finance lead": g("all", MONEY, BOOKS, LEAD, PLACES),
    "Business development": {**g("branch", GROWTH), **g("all", PLACES)},
    **{r: g("all", CLINICAL, WATCH, PLACES, PEOPLE, DESK, LEAD) for r in ("Director of nursing", "Quality lead")},
    "Administrator": g("all", OPEN),
    **{r: g("all", CLINICAL, WATCH, PLACES, PEOPLE, SYSTEM, ["record-requests"]) for r in ("Compliance lead", "Privacy officer")},
    "Human resources lead": g("all", PEOPLE, ["branches"]),
    "Information systems lead": g("all", ["sign-ins", "vendor-notices", "vendor-contracts", "branches"]),
    "Supply clerk": g("all", ["supplies", "branches", "patients"]),
}
RULES.update({r: {**FIELD, "after-discharge": "mine"} for r in ("RN", "LPN")})          # a nurse makes the call after discharge (HH-694), so they read it and write it
RULES["Compliance lead"] = {**RULES["Compliance lead"], **g("all", PRIVATE)}; RULES["Quality lead"] = {**RULES["Quality lead"], "incidents": "all"}; RULES["Compliance lead"]["case-pattern"] = "all"          # the made-up agency names the compliance lead as the owner of every complaint and the quality lead of every incident. Anyone else who owns a case can open that one
for _r, _d in RULES.items():
    _d = RULES[_r] = dict(_d); _d.update({k: _d[v] for k, v in LIKE.items() if v in _d})
    if _r in ("Founder", "Administrator", "Compliance lead", "Privacy officer", "Director of nursing", "Quality lead", "Information systems lead"): _d.update({k: "all" for k in LEADS_ONLY})
for _r in ("Intake nurse", "Intake coordinator"): RULES[_r]["supply-need"] = "branch"          # what's ordered for the first visit, and not what it cost (HH-700)
# Referral offices, promises and openings (step 9). Nobody who accepts a referral at the desk has these, so what an office's patients cost or how they did can't be found on that screen (HH-700)
PARTNERS = "partner promise-line mismatch-promise partner-five partner-fix partner-week partner-call partner-seat".split()
for _r, _s in {"Founder": "all", "Administrator": "all", "Director of nursing": "all", "Quality lead": "all", "Compliance lead": "all", "Branch manager": "branch", "Patient care manager": "branch", "Business development": "branch"}.items(): RULES[_r].update(g(_s, PARTNERS + ["referral-line"]))
for _r in ("Intake nurse", "Intake coordinator"): RULES[_r]["referral-line"] = "branch"          # the day's counts, and nothing about an office's results
for _d in RULES.values(): _d.update({"opening": _d["open-capacity"], "opening-desk": _d["open-capacity"]} if "open-capacity" in _d else {})
for _r in ("Founder", "Administrator", "Compliance lead"): RULES[_r]["acceptance"] = "all"          # the two people told when a group is being turned away (HH-709)
PAPER = "paper paper-line paper-group loop-line loop-lesson".split()          # how good the record is, and what each finished episode taught (HH-711, HH-712)
for _r, _s in {"Founder": "all", "Administrator": "all", "Director of nursing": "all", "Quality lead": "all", "Compliance lead": "all", "Branch manager": "branch", "Patient care manager": "branch"}.items(): RULES[_r].update(g(_s, PAPER))
TRYING = "scenario improvement report measure-idea".split()          # what a leader saves to compare, try or send. None of it changes a schedule, a chart or a claim
LEADING = "measure measure-rows stuck pattern action-check leader-action pattern-count team-week".split() + TRYING          # a leader's numbers, the rows behind each one, and what was tried (step 10). None of them holds a staff member's name except the person who took an action on
for _r, _s in {"Founder": "all", "Administrator": "all", "Director of nursing": "all", "Quality lead": "all", "Compliance lead": "all", "Branch manager": "branch", "Patient care manager": "branch"}.items(): RULES[_r].update(g(_s, LEADING))
for _d in RULES.values(): _d.update({"taught": _d["visits"]} if "visits" in _d else {})          # one question, with nobody's name in it
SURE = "miss-review recovery release support-case".split()          # D: what was found about each missed flag, coming back from an outage, a release, and a problem reported to support. The same seven jobs that read about FAITH itself read these
KINDS = sorted(set(EVERYTHING + list(LIKE) + LEADS_ONLY + PARTNERS + PAPER + ["referral-line", "opening", "opening-desk", "acceptance", "taught"] + LEADING + ["own-pattern", "pattern-answer"] + SURE + ["flag-kind", "flag-judgment", "quiet-line", "audit-review", "outage", "outage-match", "visit-draft", "report-share"]))
RULES["Part of FAITH"] = g("all", KINDS)

# Who may add to which records. The scope works as it does above. Signing has its own checks on top, because a screen that lets
# someone write a record never means they may sign it.
CHARTING = "aide-plan visit-entry note-section note-line note-version visits visit-entries assessments medicines home-readings orders documents function-comparison skilled-need-on-a-patient need-line fact window infections incidents supplies lab-and-imaging concern-report concern-work doctor-question visit-hold".split()
TALKING = "message conversation communication-event contact confirmation visit-time patient-messages emergency after-hours-calls outside-request promise".split()
GOALS = "episode-goal function-answers plan-proposal result-receipt".split()          # what counts as success, and the answers Medicare's formula asks for. An assistant can't set either, or read a corrected result for the nurse
FRONT_DOOR = "referral referral-check referrals documents faxes patients eligibility-checks promises".split()
_office = {**g("branch", TALKING, FRONT_DOOR, CHARTING, GOALS, ["authorizations", "hospital-stays", "time-off", "open-capacity", "on-call", "earlier-work", "finding", "visit-offer", "lesson", "episode-close", "after-discharge"])}
WRITES = {
    "Founder": g("all", KINDS), "Part of FAITH": g("all", KINDS),
    **{r: g("mine", CHARTING, TALKING, ["earlier-work", "finding", "hospital-stays"], GOALS if r in ("RN", "PT", "OT", "ST") else [], ["after-discharge"] if r in ("RN", "LPN") else []) for r in ("RN", "PT", "OT", "ST", "MSW", "LPN", "PTA", "COTA")},
    "AIDE": g("mine", ["visit-entry", "note-section", "note-line", "note-version", "visits", "visit-entries", "documents", "message", "fact", "conversation", "communication-event", "confirmation"]),          # an aide calls from the agency's number and writes down a yes, and still can't open the thread
    "Patient care manager": _office, "Branch manager": _office,
    **{r: g("all", TALKING, FRONT_DOOR, CHARTING, GOALS, ["authorizations", "hospital-stays", "earlier-work", "finding", "visit-offer", "lesson", "episode-close", "after-discharge", "quality-and-board-meetings", "permission"], ["claim-work", "appeal-work", "packet-work", "code-work", "balance-work", "money-work", "claims", "remittances", "bank-deposits"] if r == "Administrator" else []) for r in ("Director of nursing", "Administrator")},
    **{r: g("branch", FRONT_DOOR, ["visits", "outside-request", "message", "conversation", "communication-event", "contact", "promise", "need-line", "hospital-stays"]) for r in ("Intake nurse", "Intake coordinator")},
    "Scheduler": {**g("branch", ["visits", "visit-time", "visit-offer", "confirmation", "patients", "time-off", "open-capacity", "need-line", "concern-work"], TALKING)},
    "Orders clerk": g("branch", ["orders", "doctor-question", "documents", "faxes", "outside-request", "promise", "need-line", "communication-event"]),
    "Authorization clerk": g("branch", ["authorizations", "eligibility-checks", "outside-request", "promise", "need-line", "communication-event"]),
    **{r: g("all", ["claims", "claim-work", "claim-replies", "denials", "appeal-work", "record-requests", "packet-work", "code-work", "balance-work", "authorizations", "eligibility-checks", "outside-request", "promise", "remittances", "need-line", "communication-event"]) for r in ("Biller", "Coder", "Billing lead")},
    "Finance lead": g("all", ["claims", "claim-work", "denials", "appeal-work", "balance-work", "remittances", "bank-deposits", "ledger", "money-work"]),
    "Business development": g("branch", ["promises", "promise", "office-visits-by-business-development", "referral-platform"]),
    **{r: g("all", ["complaints", "incidents", "infections", "quality-and-board-meetings", "earlier-work", "finding", "protection", "permission", "record-requests", "packet-work", "documents"]) for r in ("Quality lead", "Compliance lead", "Privacy officer")},
    "Human resources lead": g("all", ["credentials", "training", "staff", "time-off"]),
    "Information systems lead": g("all", ["connection", "translation", "match", "sign-ins", "vendor-notices"]),
    "Supply clerk": g("all", ["supplies", "concern-work"]),
}
for _r in ("Compliance lead", "Privacy officer"): WRITES[_r] = {**WRITES[_r], **g("all", ["contact", "conversation", "promise", "communication-event"])}          # they answer for who hears what about a patient (AD08)
for _r, _s in {"Administrator": "all", "Director of nursing": "all", "Branch manager": "branch", "Patient care manager": "branch", "Business development": "branch"}.items(): WRITES[_r] = {**WRITES[_r], **g(_s, ["partner-fix", "partner-week", "partner-call", "partner-seat"])}
for _r, _s in {"Administrator": "all", "Director of nursing": "all", "Quality lead": "all", "Branch manager": "branch", "Patient care manager": "branch"}.items(): WRITES[_r] = {**WRITES[_r], "leader-action": _s}
for _r, _s in {"Administrator": "all", "Director of nursing": "all", "Quality lead": "all", "Compliance lead": "all", "Branch manager": "branch", "Patient care manager": "branch"}.items(): WRITES[_r] = {**WRITES[_r], **g(_s, TRYING)}
for _r in ("Intake nurse", "Intake coordinator"): WRITES[_r] = {**WRITES[_r], "supplies": "branch"}          # intake asks for what the first visit needs. Only the supply desk orders
for _r in ("Biller", "Billing lead", "Administrator"): WRITES[_r] = {**WRITES[_r], "admission-notices": "all"}          # the notice to Medicare that care started (HH-115)
RULES["Finance lead"]["scenario"] = WRITES["Finance lead"]["scenario"] = "all"          # a cash forecast is one too
WRITES["Founder"].pop("pattern-answer")          # only the person it's about answers for their own work (HH-666)
for _r, _s in {"Director of nursing": "all", "Branch manager": "branch", "Patient care manager": "branch"}.items(): WRITES[_r] = {**WRITES[_r], "loop-lesson": _s}          # a clinical lead approves what an episode taught
for _r, _d in RULES.items():          # anybody who works with a patient can say what they noticed, or report a complaint or an incident. Few can open one
    if "patients" in _d and _r in WRITES: WRITES[_r] = {**{s: _d["patients"] for s in ("concern-report", "complaints", "incidents")}, **WRITES[_r]}
# D: which flags may interrupt, what each person said about them, and FAITH's own records about itself (HH-671, HH-715). Whoever may read a line may read it on the quiet list, see why its kind is quiet and say if a flag was real.
# The desks that only ever see their own lines may say so about their own patients. The scheduler can't, because a reason can say what's in the chart
for _r, _d in RULES.items():
    if _r == "Part of FAITH": continue
    if "need-line" in _d: _d.update({"flag-kind": "all", "quiet-line": _d["need-line"], "flag-judgment": _d["need-line"]}); WRITES[_r] = {**WRITES.get(_r, {}), "flag-judgment": _d["need-line"]}
    if _r in ("Intake nurse", "Intake coordinator", "Orders clerk", "Authorization clerk"): _d.update({"flag-kind": "all", "flag-judgment": "branch"}); WRITES[_r] = {**WRITES[_r], "flag-judgment": "branch"}
    if "connection" in _d: _d.update({k: "all" for k in SURE}); _d.setdefault("flag-kind", "all")
    if _r in ("Founder", "Administrator", "Director of nursing", "Quality lead", "Compliance lead"): WRITES[_r] = {**WRITES[_r], **g("all", ["miss-review", "flag-kind"])}          # flag-kind: only to say a kind was fixed, so it's counted afresh. No screen lets anybody quiet one
    if _r in ("Founder", "Administrator", "Information systems lead", "Compliance lead", "Director of nursing"): WRITES[_r] = {**WRITES[_r], "recovery": "all"}
    if "connection" in _d: WRITES[_r] = {**WRITES[_r], **g("all", ["release", "support-case"])}
for _r in ("Founder", "Privacy officer", "Compliance lead", "Administrator"): RULES[_r]["audit-review"] = "all"; WRITES[_r] = {**WRITES[_r], "audit-review": "all"}
# Administration. The administrator can put a renewal on file, so somebody else can do it for the human resources lead. A branch's settings stay with the administrator. The second look at two charts takes a clinician or privacy (PRO-34)
WRITES["Administrator"] = {**WRITES["Administrator"], **g("all", ["credentials", "staff", "time-off", "agency-setting"])}
for _r in ("Administrator", "Information systems lead"): WRITES[_r] = {**WRITES[_r], "effect-check": "all"}
for _r in ("Director of nursing", "Privacy officer", "Compliance lead"): WRITES[_r] = {**WRITES[_r], "match": "all"}
for _r in ("Administrator", "Information systems lead", "Director of nursing", "Privacy officer", "Compliance lead", "Quality lead"): WRITES[_r] = {**WRITES[_r], "looked-at": "all"}
# What a patient, and the helper the patient named, may be handed about that one patient, field by field. They have no line in RULES or WRITES, so they can't
# read or write a record. family() in schema.py hands over these fields and nothing else. A dot reaches inside. Anything added here is seen by the people outside.
VISIT_TIMES = "date window status discipline role staff_name version facts.confirmed facts.made patient_yes.said patient_yes.who patient_yes.tie patient_yes.at patient_yes.version patient_yes.good versions.n versions.at versions.date versions.planned_start versions.planned_end answers.side answers.who answers.said answers.at answers.version"
FAMILY = {r: {s: f.split() for s, f in d.items()} for r, d in {
    "Patient": {"patients": "first last phone texting language needs_interpreter helper branch", "contact": "reaches may_hear_about state confirmed_at stopped.at language_and_form", "visit-yes": VISIT_TIMES + " patient_yes.words asked.at asked.landed asked.version", "visits": "date status discipline arrived left",
        "episode-goal": "words said.who said.words said.at started ended set_at", "orders": "kind taken signed frequencies", "supplies": "item ordered needed_by arrived", "medicines": "medicine last_filled stopped",
        "conversation": "words from_whom.who from_whom.name about.direction about.way about.kind about.group about.answers about.visit about.job about.medicine about.goal about.reply_by about.seq sent_at reached_phone_at", "communication-event": "thread stage happened_at", "emergency": "has_her.name has_her.at recognized_at.came tried_and_left.entry tried_and_left.hush ended",
        "promise": "came_from.entry came_from.words problem.kind problem.visit due.by has_it.seat has_it.name has_it.at state", "follow-line": "state ending.done.at ending.resolved.at", "balance-work": "dispute step at statement_day said_cents next_day owes_cents"},
    "Helper": {"patients": "first", "contact": "reaches may_hear_about state", "visit-yes": VISIT_TIMES, "visits": "arrived left"},
    # Somebody at a referring office: what they sent, where it stands and what we asked them. Never how a patient did: what may be shared about results is for counsel (O13)
    "Office": {"referral-line": "referral came status why started outcome decided_at", "patients": "first last", "outside-request": "words sent_at answered_at our_owner.name"}}.items()}
SEES_MONEY = {"Founder", "Administrator", "Finance lead", "Billing lead", "Biller", "Coder"}
MAY_CHANGE = {"Founder": {"phone", "address"}, "Intake nurse": {"phone", "address"}, "Intake coordinator": {"phone", "address"}, "Scheduler": {"phone"}}
LOG_OPEN = """(not (l.what = 'A private case' and not exists (select 1 from record r where r.source in ('complaints', 'incidents') and r.record_key = l.detail->>'case'))
    and not (l.what = 'Opened a private case' and not exists (select 1 from record r where r.source in ('complaints', 'incidents') and r.patient_id = l.patient_id)))"""          # an opening of a complaint or an incident is only listed for somebody who can open that case too (HH-687)
SEES_LOG = {"Founder", "Privacy officer", "Compliance lead", "Administrator"}

def strip(role, body):
    """Takes money out before anything is sent, for people whose job doesn't need it."""
    return body if role in SEES_MONEY else {k: v for k, v in body.items() if not k.endswith("_cents")}
# What Cody writes down that FAITH should catch. FAITH's own engine has no line for it, so the database never hands it over, and nobody else sees it (HH-728)
for _r in ("Founder", "Administrator", "Director of nursing", "Quality lead"):
    for _t in (RULES, WRITES): _t[_r] = {**_t[_r], **g("all", ["flag-draw", "flag-answer"])}          # the flags drawn for a nurse who didn't build FAITH, and what that nurse says (HH-726)
RULES["Founder"]["expected-answer"] = WRITES["Founder"]["expected-answer"] = "all"
WRITES["Administrator"] = {**WRITES["Administrator"], **g("all", ["staff", "practitioners", "referral-offices", "payers"])}          # an administrator adds people and places without code
# When the chart stopped and started again, which holds nothing about a patient, and each visit FAITH matched to the chart afterward (HH-691). Whoever schedules for a visit settles it
for _r, _d in RULES.items():
    if "visits" in _d: _d.update({"outage": "all", "outage-match": _d["visits"]})
for _r in ("Patient care manager", "Branch manager", "Director of nursing", "Administrator", "Scheduler"): WRITES[_r] = {**WRITES[_r], "outage-match": WRITES[_r]["visits"]}
# What somebody typed for a visit and hasn't saved (ST04, ST06), for whoever may move that visit, and who was handed a saved report (ST05), for whoever may already open reports
for _r, _d in RULES.items():
    if "visit-time" in WRITES.get(_r, {}): _d["visit-draft"] = WRITES[_r]["visit-time"]; WRITES[_r] = {**WRITES[_r], "visit-draft": WRITES[_r]["visit-time"]}
    if "report" in _d and "report" in WRITES.get(_r, {}): _d["report-share"] = _d["report"]; WRITES[_r] = {**WRITES[_r], "report-share": WRITES[_r]["report"]}
# The agency's own steps in intake (HH-728). Whoever may read a referral sees where its steps stand, and the referral desk does them. The database lets only the job that has a step, or the one behind it, write one down
for _r, _d in RULES.items():
    if "referrals" in _d: RULES[_r] = {**_d, **g(_d["referrals"], ["referral-step", "step-work"])}
for _r, _s in {"Founder": "all", "Administrator": "all", "Director of nursing": "all", "Patient care manager": "branch", "Branch manager": "branch", "Intake nurse": "branch", "Intake coordinator": "branch"}.items(): WRITES[_r] = {**WRITES[_r], "step-work": _s}
# Workflows (WF01 to WF04). These jobs draft. Three of them, the same ones who may add a version of a rule, say yes and put it in place, and never to a draft they had a hand in (may_say_yes in schema.py).
# FAITH's own engine has no line for a draft, so nothing anybody drafts reaches a patient's page
DRAFTS = ["Founder", "Administrator", "Director of nursing", "Quality lead", "Compliance lead"]; APPROVES = ["Founder", "Administrator", "Compliance lead"]
for _r in DRAFTS:
    RULES[_r] = {**RULES[_r], **g("all", ["workflow-source", "workflow-words", "workflow-piece", "workflow-draft", "workflow-step", "workflow-clash", "workflow-run", "workflow-yes"])}
    WRITES[_r] = {**WRITES[_r], **g("all", ["workflow-source", "workflow-words", "workflow-piece", "workflow-draft", "workflow-step", "workflow-clash", "workflow-run"] + (["workflow-yes"] if _r in APPROVES else []))}
