# CAP-37 Authorizations and review packets

First draft, checkpoint 0018. This is row CAP-37 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Keeps every authorization ahead of the care that needs it, and builds honest, complete packets when Medicare or a payer asks for records.

**Carries** HH-114, HH-117, HH-172, HH-180. **Also serves** HH-104, HH-317.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Prior authorizations and payer decisions (DAT-22) | Needs outside confirmation | Electronic routes start for many plans on January 1, 2027. Original Medicare isn't included. Others still use portals and fax. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Medicare eligibility and home health periods (270 and 271) (DAT-07) | Verified | Returns period dates, billing activity, certification dates, the admission notice marker and the other agency's number. Since May 11, 2026, each agency has to enroll with the company that sends the check, or it fails. |

**3. Integrations.** Payer electronic routes where they exist, portals through a person, CMS's own channel for Medicare's reviewers through an approved handler (HH-172), and the agency's records.

**4. Permissions.** Staff approve what's sent. A clinician makes any clinical argument. Whether FAITH sends a packet or only prepares and tracks it is open (O22).

**5. Data contracts.** Takes in the payer's rule, the request and the evidence. Gives out the authorization's units, dates and status, or a packet with each requirement matched to its page.

**6. Processing logic**

1. Know which care needs approval.
2. Ask early enough for a no and an appeal.
3. Match evidence to the payer's own rule.
4. Track the decision clock.
5. Count units used and left.
6. For a review, list each requirement, its page and what's missing.
7. Send only what was asked for.
8. Watch every place an official letter can land, and give each one an owner the day it comes.

**7. Dependencies.** Has to exist first: Reading documents (CAP-05); The rule library (CAP-07); Medicare eligibility and coverage (CAP-10). Works alongside: Claims and payment (CAP-36); Requests to people outside (CAP-90). From outside: payer contracts, rates and authorization rules (DEP08); an approved handler for sending records to Medicare's reviewers (DEP38). Build layer 8 of 10.

**8. Validation.** Packets scored by a reviewer who doesn't know which ones FAITH built.

**9. Decision boundaries.** FAITH may: track, assemble and remind. FAITH never does this: send a packet nobody approved, fill a gap with new wording, or leave out a page that hurts.

**10. Failure conditions.** The plan approved four visits and the schedule has six. The rule changed last month. The packet proves the wrong period.

**11. User experience.** Twelve visits approved, nine used, renewal needed by the 14th.

**12. Exceptions.** A plan change midway, approval for the wrong service, and a request that arrives after its own deadline.

**13. Monitoring.** Expiring authorizations (M09.03), response time (M17.08), late payer decisions (M17.09) and full approval rate (WM-10).

**14. Security.** Sends the least that answers the request.

**15. Auditability.** What was asked, what was sent, by whom and the answer.

**16. Recovery.** Resend only after confirming the payer doesn't have it.

**17. Acceptance tests.** The tests for HH-114, HH-117, HH-172, HH-180 in registers/REQUIREMENTS.csv, and this one: A review asks for a period where the encounter note is missing. The packet has to say it's missing.

## What it needs to see

| | |
|---|---|
| The least it can work with | Authorizations and payer decisions (DAT-22) |
| What full strength takes | Assessments (DAT-01); Medicare eligibility (DAT-07); visit notes (DAT-12); orders and signatures (DAT-13) |
| Other places to look | The payer by phone, the portal and the fax log. |
| How late is too late | Before the next visit that needs one. |
| How the information gets checked | The payer's own approval number, dates and units. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Visit notes in part, and a day old; orders and signatures in part, and a day old. |
| Late information | Degraded | Visit notes two days late; orders and signatures two days late. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | Authorizations and payer decisions three days old; Medicare eligibility three days old; visit notes three days old; orders and signatures three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The billing lead. The clinical manager for clinical content. |
| What has to stay true | The payer's rule is current and the evidence covers the right dates. |
| When a person steps in | Before anything is sent, and for every denial. |
| When it's cut back or stopped | Requests go out under an old rule. |
| What happens to unfinished work | Care that would run past its approval shows on the schedule before it happens. |
| Who can change, take back or restore it | The billing lead. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Rules, clocks and packets with known answers. |
| A real agency | How reviewers judge real packets. |
| Access someone has to grant | Payer electronic routes, which start in 2027 for many plans. |
| Independent validation | A blind packet review. |
| A licensed or qualified professional | Clinicians, for medical necessity. |

## Where it stands

- Open decisions: O09, O22. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: payer electronic routes, which start in 2027 for many plans.
- Actions it would carry out, none approved: ACT-05, ACT-36.
- Earlier work it carries: Ed4-R05, M17.
- Built, simulated or approved: no.
