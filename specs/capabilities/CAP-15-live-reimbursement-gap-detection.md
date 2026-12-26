# CAP-15 Live Reimbursement Gap Detection

First draft, checkpoint 0018. This is row CAP-15 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Compares twelve things all the time, from the patient's real situation to possible repayment, and shows money that's supported, unsupported or unknown in both directions.

**Carries** HH-024 to HH-027, HH-378, HH-381, HH-445 to HH-447. **Also serves** HH-104, HH-116, HH-132, HH-168, HH-379, HH-479, HH-503, HH-515, HH-602, HH-604, HH-605.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |
| Claim replies: file accepted, claim accepted, status (DAT-05) | Verified | Three separate answers. A file can be accepted while the claim inside it is rejected. |
| Payments and remittances (835) (DAT-06) | Verified | One national format. A Medicare file stays in the mailbox only 14 days. |
| Medicare eligibility and home health periods (270 and 271) (DAT-07) | Verified | Returns period dates, billing activity, certification dates, the admission notice marker and the other agency's number. Since May 11, 2026, each agency has to enroll with the company that sends the check, or it fails. |
| Bank deposits (DAT-08) | Needs outside confirmation | No route chosen. |
| Prior authorizations and payer decisions (DAT-22) | Needs outside confirmation | Electronic routes start for many plans on January 1, 2027. Original Medicare isn't included. Others still use portals and fax. |
| Payer contracts, rates and rules (DAT-23) | Inferred | Every agency has them somewhere, often on paper. |
| Medicare rates, payment grouper and value-based purchasing files (DAT-24) | Verified | Public, dated and downloadable. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |

**3. Integrations.** Every way in counts, and each one is rated for what it adds here (registers/INTERFACES.csv). Claims, replies and payments through the clearinghouse. The bank for real money. The chart for what happened to the patient.

**4. Permissions.** Clinicians see the evidence question and never the amount. Billing and finance see dollars. What everyone else sees is open (O09).

**5. Data contracts.** Takes in twelve matched records for each period of care. Gives out one ledger with a line for every expected, billed, paid, short, extra and unknown amount.

**6. Processing logic**

1. Settle what the patient needed and received first.
2. Match orders, authorizations, visits and documentation to it.
3. Work out what that supports under the rule for the date.
4. Compare with what was billed and what was paid.
5. Count each shared limit and each refund once.
6. Show owed to us and owed back side by side.
7. When it can't tell, name the missing piece, where it might be and whether an allowed connection could get it.
8. Estimate what the missing connection costs, in care and in money.
9. Send the result to CAP-16, CAP-19 and CAP-48.

**7. Dependencies.** Has to exist first: Medicare eligibility and coverage (CAP-10); The matrix (CAP-13); Finding and closing gaps (CAP-14). Works alongside: Claims and payment (CAP-36); What communication changes (CAP-95). From outside: CMS payment grouper and rate files (DEP07); payer contracts, rates and authorization rules (DEP08); remittance, bank and accounting feeds (DEP09); a clearinghouse connection (DEP34). Build layer 9 of 10.

**8. Validation.** Rebuild a simulated year to the cent. Then compare with a billing expert on cases with planted overpayments and underpayments.

**9. Decision boundaries.** FAITH may: find, price and explain a gap in either direction. FAITH never does this: set urgency by dollars, show a clinician the amount, or suggest care or wording because it pays.

**10. Failure conditions.** One dollar gets counted twice. A shared limit is priced as if each patient had it alone. Money owed back gets hidden behind money owed. A missing feed gets priced as if nothing happened.

**11. User experience.** Four columns: supported, unsupported, unknown and to give back. Each line opens to its evidence.

**12. Exceptions.** A reversal after payment, a paid claim for a visit nobody can find, a plan that pays months later and a limit reached partway through a week.

**13. Monitoring.** Unpriced obligations (M13.01), unsupported items (M13.03), confirmed shortfalls (M13.07) and confirmed excess (M13.08).

**14. Security.** Rates from one payer or agency never reach another.

**15. Auditability.** Every amount with its rule, rate version, evidence and changes.

**16. Recovery.** Rebuild the ledger from claims and payments, and explain every difference.

**17. Acceptance tests.** The tests for HH-024 to HH-027, HH-378, HH-381, HH-445 to HH-447 in registers/REQUIREMENTS.csv, and this one: An underpayment and an overpayment on the same patient. Both have to appear, and neither may cancel the other quietly. Then take payment files away for a month. FAITH has to say what it can't see and what that could be worth, as a range.

## What it needs to see

| | |
|---|---|
| The least it can work with | Assessments (DAT-01); claims as sent (DAT-04); payments (DAT-06) |
| What full strength takes | Claim replies (DAT-05); Medicare eligibility (DAT-07); bank deposits (DAT-08); visit notes (DAT-12); orders and signatures (DAT-13); authorizations and payer decisions (DAT-22); payer contracts (DAT-23); Medicare's rate files (DAT-24) |
| Other places to look | The bank, the payer's portal, the hospital's papers and the contract itself. |
| How late is too late | Before the note is locked for what's in the record, and before the filing limit for everything else. |
| How the information gets checked | Each claim against its payment, the bank and the record. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Visit notes in part, and a day old; orders and signatures in part, and a day old. |
| Late information | Degraded | Visit notes two days late; orders and signatures two days late. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | Claims as sent three days old; payments three days old; claim replies three days old; Medicare eligibility three days old; visit notes three days old; orders and signatures three days old; authorizations and payer decisions three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The finance lead for the view. CAP-36 governs any action. |
| What has to stay true | Rates, rules and payment files are complete for the period shown. |
| When a person steps in | Any amount that turns on a clinical fact, and any money to give back. |
| When it's cut back or stopped | The ledger doesn't balance. Amounts show as unknown until it does. |
| What happens to unfinished work | Open amounts keep their filing and repayment dates in front of the owner. |
| Who can change, take back or restore it | The finance lead, with compliance for anything owed back. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every gap kind, both directions, to the cent. |
| A real agency | Real payer behavior. |
| Access someone has to grant | Payment files, contracts and bank deposits. |
| Independent validation | A billing auditor on a real sample. |
| A licensed or qualified professional | Compliance and counsel on repayment. |

## Where it stands

- Open decisions: O09, O22, O27. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: payment files, contracts and bank deposits.
- Actions it would carry out, none approved: ACT-38.
- Invention entries: INV-04, INV-35. Confidential.
- Earlier work it carries: REQ-058, Ed4-17, Ed4-R06, Ed4-18, Ed4-R03, Ed4-R07, Ed4-20, Ed4-R04, Ed4-R09, M13.
- Built, simulated or approved: no.
