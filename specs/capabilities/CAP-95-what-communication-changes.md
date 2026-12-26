# CAP-95 What communication changes

First draft, checkpoint 0019. This is row CAP-95 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Compares what was expected, said, understood, agreed, written and done, finds patterns in it, and says what each open conversation means for care, the rules and the money.

**Carries** HH-601 to HH-607, HH-624. **Also serves** HH-013, HH-024, HH-025, HH-056, HH-210, HH-599.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Prior authorizations and payer decisions (DAT-22) | Needs outside confirmation | Electronic routes start for many plans on January 1, 2027. Original Medicare isn't included. Others still use portals and fax. |
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |
| Claim replies: file accepted, claim accepted, status (DAT-05) | Verified | Three separate answers. A file can be accepted while the claim inside it is rejected. |
| Payments and remittances (835) (DAT-06) | Verified | One national format. A Medicare file stays in the mailbox only 14 days. |
| Payroll, time and employee records (DAT-10) | Needs outside confirmation | Most payroll products can export. Contents differ. |
| Fax, phone and text delivery records (DAT-21) | Inferred | They show a send. They don't show that the right person read it. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Medicines, allergies and diagnoses (DAT-14) | Needs outside confirmation | Diagnoses are in the assessment and the claim. The full medicine list usually isn't. |

**3. Integrations.** None of its own. It reads the twins, the chart, the visit records and the money path.

**4. Permissions.** Money findings go to people who handle money. A clinician never sees dollars beside care.

**5. Data contracts.** Takes in threads, visits, orders, claims and costs. Gives out a four-part answer for each open item, and leads with their other explanations.

**6. Processing logic**

1. Ask four things of every open item: care, the day, the rules and the money.
2. Say nothing when the answer is nothing, which is most of the time.
3. Compare seven things for each responsibility and mark where they part.
4. Work back from a deadline to the last day a message could still save it.
5. When she cancels, work out what care she's owed, whether it can move, what it does to payment and who can use the time.
6. Look for patterns in who, when and which way.
7. List the other explanations, and how to test each one.
8. Set sixteen results beside a fair comparison, before and after.
9. Take what it cost off what it was worth.
10. Put care and rights first every time.

**7. Dependencies.** Has to exist first: The matrix (CAP-13); Live Reimbursement Gap Detection (CAP-15); One record of every conversation (CAP-80). Works alongside: Finding and closing gaps (CAP-14); Discovery (CAP-43); What FAITH is worth (CAP-54); The visit board, and whether tomorrow's ready (CAP-85). From outside: remittance, bank and accounting feeds (DEP09); ledger, payables and budget (DEP20); someone at the customer who can confirm value (DEP24). Build layer 10 of 10.

**8. Validation.** Plant five real causes and five look-alikes in simulated agencies, then see which ones FAITH calls causes.

**9. Decision boundaries.** FAITH may: point out, estimate, propose a test and show its math. FAITH never does this: ask for a visit to protect a payment, call a link a cause, or count the same saved visit twice.

**10. Failure conditions.** A pattern that comes from sicker patients gets blamed on texting. A short week gets chased as lost money.

**11. User experience.** 14 late first visits since October, 11 of them from one hospital that sends the wrong phone number. It could also be sicker patients or weekend discharges. Worth a test: call the family's number first for two weeks.

**12. Exceptions.** A patient who refuses, a payer with its own rules, a branch too small to judge, and a pattern that's really about one person.

**13. Monitoring.** What FAITH Communications is worth, after its cost (WM-140), and false leads (WM-31).

**14. Security.** Each department sees its own piece.

**15. Auditability.** The seven answers, the four parts, the test and the result.

**16. Recovery.** Take back the finding, tell whoever used it, and put the number right.

**17. Acceptance tests.** The tests for HH-601 to HH-607, HH-624 in registers/REQUIREMENTS.csv, and this one: Cancel one wound visit and one last-week therapy visit the same morning. The four answers differ, care comes first in both, and neither one suggests a visit she doesn't need.

## What it needs to see

| | |
|---|---|
| The least it can work with | The schedule and finished visits (DAT-11); FAITH's own records (DAT-38) |
| What full strength takes | Claims as sent (DAT-04); claim replies (DAT-05); payments (DAT-06); payroll and staff records (DAT-10); visit notes (DAT-12); orders and signatures (DAT-13); medicines, allergies and diagnoses (DAT-14); authorizations and payer decisions (DAT-22) |
| Other places to look | The biller and the finance lead. |
| How late is too late | Days for a deadline, and months for a pattern. |
| How the information gets checked | A second person reruns the numbers. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part; visit notes in part; orders and signatures in part; medicines, allergies and diagnoses in part. |
| Late information | Fully supported | Everything it needs is there and on time. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Fully supported | Everything it needs is there and on time. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The administrator, with compliance and the finance lead. |
| What has to stay true | The finance lead has agreed how value gets counted. |
| When a person steps in | Decides what to do with any pattern, above all one that's about a person. |
| When it's cut back or stopped | It nudges care toward money. |
| What happens to unfinished work | It stays a lead. |
| Who can change, take back or restore it | The administrator, with compliance. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Known causes, and look-alikes with no cause at all. |
| A real agency | Whether fixing a message fixes a result. |
| Access someone has to grant | Claims, payments and costs. |
| Independent validation | Someone who didn't build it rerunning the numbers. |
| A licensed or qualified professional | Counsel and a biller on anything about payment. |

## Where it stands

- Open decisions: O09, O38, O39. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: claims, payments and costs.
- Invention entries: INV-56, INV-57. Confidential.
- Built, simulated or approved: no.
