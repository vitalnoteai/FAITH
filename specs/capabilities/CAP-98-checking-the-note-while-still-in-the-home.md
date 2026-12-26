# CAP-98 Checking the note while still in the home

First draft, checkpoint 0023. This is row CAP-98 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Checks the visit against Medicare's rules and the patient's plan while the clinician can still ask, look or measure again.

**Carries** HH-630 to HH-632, HH-634, HH-641, HH-649, HH-650. **Also serves** HH-017, HH-104, HH-153, HH-378, HH-659, HH-670.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Prior authorizations and payer decisions (DAT-22) | Needs outside confirmation | Electronic routes start for many plans on January 1, 2027. Original Medicare isn't included. Others still use portals and fax. |
| Payer contracts, rates and rules (DAT-23) | Inferred | Every agency has them somewhere, often on paper. |
| OASIS specifications and the CMS validation tool (DAT-25) | Verified | Public and final for version E2. |
| Rule text: federal law, CMS guidance, state law (DAT-26) | Verified | Federal text is public. State rules have to be collected one state at a time. |

**3. Integrations.** The rule library and the payer twin, both kept on the device for days with no signal.

**4. Permissions.** The clinician sees what's missing. Money never shows.

**5. Data contracts.** Takes in the draft, the visit type, the date and the plan. Gives out one question for each thing missing, with its rule and dates.

**6. Processing logic**

1. Pick the rules in force on the visit date.
2. Pick this plan's own rules.
3. Compare the draft with what this visit type has to show.
4. Skip anything already answered.
5. Ask for the detail behind a stock phrase.
6. Ask whether a skilled need was shown, by its own test.
7. Keep each question free of the answer it would like.
8. Rank by safety first, then what can only be learned here, then the rest.

**7. Dependencies.** Has to exist first: The rule library (CAP-07); The twins (CAP-11); Turning what was entered into every section (CAP-97). Works alongside: OASIS checks and submission (CAP-09); Live Reimbursement Gap Detection (CAP-15); Every visit and every skilled need (CAP-102); The plan's rules and Medicare's own numbers (CAP-107). From outside: FAITH's own suppliers: hosting, AI models, texting, phone, fax, maps and drug information (DEP40). Build layer 7 of 10.

**8. Validation.** Every visit type run with one thing missing at a time, and clean visits to count false questions.

**9. Decision boundaries.** FAITH may: ask, and show the rule. FAITH never does this: suggest a score, a code, a phrase or a reason, or mention payment.

**10. Failure conditions.** It uses last year's rule. It asks for something already said. It asks nine questions and she stops reading.

**11. User experience.** Two short questions at the kitchen table, not nine corrections on Thursday.

**12. Exceptions.** AI off, a plan whose rules aren't known, and a visit cut short by an emergency.

**13. Monitoring.** Questions asked and answered, questions that were wrong, and corrections still needed after the visit.

**14. Security.** Same as the draft.

**15. Auditability.** Which rule, which version, what was asked and what was answered.

**16. Recovery.** Run the check again on any past visit with the rules of that day.

**17. Acceptance tests.** The tests for HH-630 to HH-632, HH-634, HH-641, HH-649, HH-650 in registers/REQUIREMENTS.csv, and this one: Date the same visit before and after a rule change. The question changes with the date.

## What it needs to see

| | |
|---|---|
| The least it can work with | The rules themselves (DAT-26) |
| What full strength takes | Visit notes (DAT-12); orders and signatures (DAT-13); authorizations and payer decisions (DAT-22); payer contracts (DAT-23); OASIS specifications (DAT-25) |
| Other places to look | The plan's own provider line. |
| How late is too late | Before the clinician leaves the home. |
| How the information gets checked | A second person reads the rule at its source. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Visit notes in part; orders and signatures in part. |
| Late information | Fully supported | Everything it needs is there and on time. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Fully supported | Everything it needs is there and on time. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The clinical lead and the compliance lead together. |
| What has to stay true | The rules on the device are the current ones. |
| When a person steps in | The rule is unclear, or the clinician says the question is wrong. |
| When it's cut back or stopped | It asks a leading question, or fewer than 8 of 10 questions of one kind are worth asking. |
| What happens to unfinished work | The visit finishes, and what's still open goes to the needs list. |
| Who can change, take back or restore it | The rule library owner, with a clinician. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | 21,000 visits with known gaps, and six payers with made-up rules. |
| A real agency | Whether it cuts corrections after the visit. |
| Access someone has to grant | The plan's own rules, from each agency. |
| Independent validation | Outside coders and nurses judge the questions. |
| A licensed or qualified professional | Counsel on whether a plan may add its own rules. |

## Where it stands

- Open decisions: O05, O08. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: The plan's own rules, from each agency.
- Built, simulated or approved: no.
