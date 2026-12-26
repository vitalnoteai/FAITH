# CAP-55 Vitalnote's own books

First draft, checkpoint 0023. This is row CAP-55 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Shows Vitalnote what each capability and customer costs to build, run, connect and support, without showing patient data or touching a finding.

**Carries** HH-301, HH-344, HH-465, HH-617, HH-719. **Also serves** HH-302.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Vitalnote's costs, time and invoices (DAT-39) | Inferred | Vitalnote has them. Splitting them by capability has to be designed in. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |

**3. Integrations.** Vitalnote's accounting, cloud and support tools.

**4. Permissions.** Vitalnote's leaders. Customers see only their own price and use.

**5. Data contracts.** Takes in cost and use by capability, by connection and by customer. Gives out margin, cost for each patient, support load, what the next customer on the same connection costs, what calls, texts and coverage cost for each patient, and what growth would take.

**6. Processing logic**

1. Tag every cost with a capability and customer.
2. Split shared costs by a written rule.
3. Compare with price.
4. Show what gets cheaper with size and what doesn't.
5. Keep it on the far side of a one-way wall.

**7. Dependencies.** Has to exist first: FAITH's own twin (CAP-12); Privacy, security and walls between customers (CAP-53). Build layer 5 of 10.

**8. Validation.** Trace ten random costs from the bill to the report. Try to reach a finding from the business side. It has to fail.

**9. Decision boundaries.** FAITH may: count, compare and forecast. FAITH never does this: send a price, margin or renewal date to the part that makes findings.

**10. Failure conditions.** Support time isn't recorded. A cheap feature turns out to be the expensive one.

**11. User experience.** One page a month: what each part costs, what it brings in and what's getting worse.

**12. Exceptions.** A customer that wants its calls written down, which can double the phone bill, a customer in a pilot, a free feature, and a vendor that changes its price. One customer that needs a connection nobody else will ever use (O55).

**13. Monitoring.** The thirteen in registers/VITALNOTE-MEASURES.csv, feature cost (M27.10) and setup effort (M27.09).

**14. Security.** No patient data, ever.

**15. Auditability.** Every allocation rule and change.

**16. Recovery.** Recalculate from the bills.

**17. Acceptance tests.** The tests for HH-301, HH-344, HH-465, HH-617, HH-719 in registers/REQUIREMENTS.csv, and this one: Give the finding part the renewal date by accident. The build has to fail.

## What it needs to see

| | |
|---|---|
| The least it can work with | Vitalnote's costs (DAT-39) |
| What full strength takes | FAITH's own records (DAT-38) |
| Other places to look | Invoices and time records. |
| How late is too late | A month. |
| How the information gets checked | The bank statement. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The founder. |
| What has to stay true | Costs are tagged, and the wall passes its test. |
| When a person steps in | Any price or product decision. |
| When it's cut back or stopped | The wall test fails. |
| What happens to unfinished work | Untagged costs show as untagged. |
| Who can change, take back or restore it | The founder. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Allocation and the wall. |
| A real agency | Real costs at real size. |
| Access someone has to grant | Vitalnote's own books. |
| Independent validation | An accountant. |
| A licensed or qualified professional | None. |

## Where it stands

- Open decisions: O15, O16. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: Vitalnote's own books.
- Invention entries: INV-20. Confidential.
- Earlier work it carries: DOC-11.
- Built, simulated or approved: no.
