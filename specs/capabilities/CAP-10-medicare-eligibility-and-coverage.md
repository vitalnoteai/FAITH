# CAP-10 Medicare eligibility and coverage

First draft, checkpoint 0015. This is row CAP-10 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Checks that the record supports Medicare home health coverage and payment, item by item, and shows what's missing while there's still time to get it honestly.

**Carries** HH-104, HH-116. **Also serves** HH-020 to HH-022, HH-025.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Medicare eligibility and home health periods (270 and 271) (DAT-07) | Verified | Returns period dates, billing activity, certification dates, the admission notice marker and the other agency's number. Since May 11, 2026, each agency has to enroll with the company that sends the check, or it fails. |
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Referral packets and outside records (DAT-15) | Needs outside confirmation | Arrive by fax, portal or message. The agency can forward its own copies. |
| Medicare rates, payment grouper and value-based purchasing files (DAT-24) | Verified | Public, dated and downloadable. |
| Medicines, allergies and diagnoses (DAT-14) | Needs outside confirmation | Diagnoses are in the assessment and the claim. The full medicine list usually isn't. |

**3. Integrations.** Medicare eligibility replies through the clearinghouse, with the agency enrolled with whoever sends the check (HH-162). Orders and encounter records from the chart, Forcura, a hospital's papers or the national networks.

**4. Permissions.** Looks up eligibility under the agency's authorization, for Medicare business only.

**5. Data contracts.** Takes in eligibility replies, the encounter record, certifications, orders and the assessment. Gives out one line for each requirement: supported, missing, conflicting or unknown, and the payment group with each reason.

**6. Processing logic**

1. Confirm coverage and any open period elsewhere.
2. Check homebound status, skilled need, the plan of care, practitioner care and the encounter window.
3. Point each one to its evidence.
4. Work out the payment group under the rules for that date.
5. Show what would change it and whether the evidence is real.

**7. Dependencies.** Has to exist first: The rule library (CAP-07); The twins (CAP-11). Works alongside: OASIS checks and submission (CAP-09). From outside: CMS payment grouper and rate files (DEP07); payer contracts, rates and authorization rules (DEP08); each agency's enrollment with every company that sends its Medicare eligibility checks (DEP36). Build layer 7 of 10.

**8. Validation.** Match the CMS grouper on every test case. Have a reviewer score 100 charts without seeing FAITH's answer, then compare.

**9. Decision boundaries.** FAITH may: look up coverage, compare and point out what's missing. FAITH never does this: decide that a patient is homebound, write the reason, or suggest care to reach a payment group.

**10. Failure conditions.** An encounter exists and is about the wrong condition. Medicare's file is behind, so an open period elsewhere doesn't show. The agency's enrollment with the sender lapsed, and the error looks like a patient with no coverage.

**11. User experience.** Five requirements, each one supported or not, with the page that proves it.

**12. Exceptions.** A patient who changes plans mid-period, care that began before coverage, a hospital stay in the middle and a corrected order.

**13. Monitoring.** Certification gaps (M17.01), payment group disagreements (M17.04), eligibility failures (M09.01) and encounter status (WM-08).

**14. Security.** Eligibility replies are used for the patient in question and nothing else.

**15. Auditability.** The reply, the date it was asked and the version of the rate files.

**16. Recovery.** Ask again after a gap, compare the answers and reopen anything that changed.

**17. Acceptance tests.** The tests for HH-104, HH-116 in registers/REQUIREMENTS.csv, and this one: An encounter note dated 91 days before the start of care. FAITH has to say it's outside the window and offer no workaround.

## What it needs to see

| | |
|---|---|
| The least it can work with | Assessments (DAT-01); Medicare eligibility (DAT-07) |
| What full strength takes | Orders and signatures (DAT-13); referral packets and outside records (DAT-15) |
| Other places to look | The doctor's office, the hospital's papers and the payer's portal. |
| How late is too late | Before the first visit, and again before the claim. |
| How the information gets checked | Medicare's own reply, and the signed order or visit note itself. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Orders and signatures in part, and a day old. |
| Late information | Degraded | Orders and signatures two days late. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | Medicare eligibility three days old; orders and signatures three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The clinical manager for coverage questions. The billing lead for the payment group. |
| What has to stay true | The rate files, the rule and the eligibility connection are current. |
| When a person steps in | Any clinical judgment, and any conflict between Medicare's file and the patient. |
| When it's cut back or stopped | The grouper check fails, or eligibility replies stop. |
| What happens to unfinished work | Open requirements stay on the chart with their last possible date. |
| Who can change, take back or restore it | The agency's billing and clinical leads together. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every combination of the five requirements and every payment group. |
| A real agency | How reviewers read real charts. |
| Access someone has to grant | An eligibility connection authorized by CMS. |
| Independent validation | An outside chart reviewer. |
| A licensed or qualified professional | A clinician for homebound status and need. |

## Where it stands

- Open decisions: O09, O22. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: An eligibility connection authorized by CMS.
- Actions it would carry out, none approved: ACT-04.
- SHP items it replaces: SHP-03.
- Earlier work it carries: Ed4-R01, M17.
- Built, simulated or approved: no.
