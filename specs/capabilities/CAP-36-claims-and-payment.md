# CAP-36 Claims and payment

First draft, checkpoint 0018. This is row CAP-36 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Builds each claim from what was done and proved, gets a person's authorization, sends it, and follows it through every reply until the money and the record agree.

**Carries** HH-115, HH-132, HH-144, HH-157, HH-317, HH-374, HH-168, HH-171, HH-198. **Also serves** HH-024, HH-026, HH-325, HH-436, HH-438, HH-479, HH-502, HH-503.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |
| Claim replies: file accepted, claim accepted, status (DAT-05) | Verified | Three separate answers. A file can be accepted while the claim inside it is rejected. |
| Payments and remittances (835) (DAT-06) | Verified | One national format. A Medicare file stays in the mailbox only 14 days. |
| Medicare eligibility and home health periods (270 and 271) (DAT-07) | Verified | Returns period dates, billing activity, certification dates, the admission notice marker and the other agency's number. Since May 11, 2026, each agency has to enroll with the company that sends the check, or it fails. |
| Bank deposits (DAT-08) | Needs outside confirmation | No route chosen. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |

**3. Integrations.** The billing system and clearinghouse. A payer's own screens only where its terms allow software, and in FAITH's own name (HH-171). Records sent with a claim follow the federal format from May 26, 2028 (HH-168).

**4. Permissions.** Nine steps with nine permissions. A named person authorizes every claim.

**5. Data contracts.** Takes in visits, orders, the assessment and rates. Gives out a claim, its evidence list, an authorization tied to that exact version, and its status through nine kinds of event.

**6. Processing logic**

1. Check the evidence.
2. Put care given by phone, video or monitoring on its own line, when it's in the plan, and never count it as a visit.
3. Build the claim.
4. Have a separate part check it.
5. Get a person's authorization for that exact version.
6. Look again right before sending, and match it to the version that was authorized.
7. Send once.
8. Track file, claim and payment separately.
9. Stop and ask again after a material change.
10. Match the money to the bank.
11. Start the clock on anything to give back.

**7. Dependencies.** Has to exist first: Medicare eligibility and coverage (CAP-10); Live Reimbursement Gap Detection (CAP-15); Authority (CAP-28); Carrying out actions (CAP-29). Works alongside: Electronic visit verification (CAP-39). From outside: CMS payment grouper and rate files (DEP07); payer contracts, rates and authorization rules (DEP08); remittance, bank and accounting feeds (DEP09); a clearinghouse connection (DEP34). Build layer 10 of 10.

**8. Validation.** A simulated year of claims with rejections, repeats, reversals and lost replies. Every claim ends in a known state.

**9. Decision boundaries.** FAITH may: prepare, send what's authorized, look up and match exact payments. FAITH never does this: authorize a claim, change one after it's authorized, or call an accepted file a paid claim.

**10. Failure conditions.** The file is accepted and the claim inside is rejected. Teaching calls from the plan never make it onto the claim. A fix creates a duplicate. The filing year ends while it waits.

**11. User experience.** 41 ready for you. 3 held, and why. 2 changed since you approved them.

**12. Exceptions.** A claim already paid for another agency, a payer that pays outside the file, a corrected assessment after billing.

**13. Monitoring.** First submission acceptance (M09.06), stuck claims with days left (WM-83), overdue filings (M09.09), unmatched deposits (M09.15) and denials by cause (M09.07).

**14. Security.** Rates and payments are limited to billing and finance. The authorizer signs in as themselves.

**15. Auditability.** The version authorized, by whom, on what evidence, and every reply.

**16. Recovery.** After an outage, ask the payer what it has before sending anything.

**17. Acceptance tests.** The tests for HH-115, HH-132, HH-144, HH-157, HH-317, HH-374, HH-168, HH-171, HH-198 in registers/REQUIREMENTS.csv, and this one: The visit count changes one hour after authorization. The claim has to stop and go back.

## What it needs to see

| | |
|---|---|
| The least it can work with | Claims as sent (DAT-04); claim replies (DAT-05); payments (DAT-06) |
| What full strength takes | Assessments (DAT-01); Medicare eligibility (DAT-07); bank deposits (DAT-08); the schedule and finished visits (DAT-11); orders and signatures (DAT-13) |
| Other places to look | The payer's portal, the bank and the paper remittance. |
| How late is too late | Before the filing limit. Medicare's payment files leave the mailbox after 14 days. |
| How the information gets checked | Every claim matched to a reply, a payment and a deposit. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old; orders and signatures in part, and a day old. |
| Late information | Degraded | The schedule and finished visits two days late; orders and signatures two days late. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | Claims as sent three days old; claim replies three days old; payments three days old; Medicare eligibility three days old; the schedule and finished visits three days old; orders and signatures three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The person the agency names to authorize claims. Counsel for states that require a person's review. |
| What has to stay true | The rate files, payer rules and evidence are current, and the authorization matches the version. |
| When a person steps in | Every authorization, and anything uncertain. |
| When it's cut back or stopped | A repeat claim, a pattern of rejections or a mismatch at the bank. |
| What happens to unfinished work | Held claims stay with the billing lead, sorted by days left to file. |
| Who can change, take back or restore it | The billing lead and administrator. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | The full cycle, to the cent, with every reply. |
| A real agency | How each payer really behaves. |
| Access someone has to grant | Clearinghouse and payer connections. |
| Independent validation | A billing audit of a real sample. |
| A licensed or qualified professional | Compliance and counsel on repayments and state review rules. |

## Where it stands

- Open decisions: O09, O11, O47, O50. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: clearinghouse and payer connections.
- Actions it would carry out, none approved: ACT-31, ACT-32, ACT-33, ACT-34, ACT-35, ACT-37, ACT-39, ACT-40.
- Earlier work it carries: Ed4-R08, Ed4-R04, Ed4-R05, M09.
- Built, simulated or approved: no.
