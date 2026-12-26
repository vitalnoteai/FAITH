# CAP-54 What FAITH is worth

First draft, checkpoint 0015. This is row CAP-54 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Shows each customer what FAITH really changed, after every cost, compared with what people would have done and with doing nothing.

**Carries** HH-098, HH-099, HH-100, HH-209, HH-210, HH-343, HH-350, HH-402. **Also serves** HH-380, HH-401.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Vitalnote's costs, time and invoices (DAT-39) | Inferred | Vitalnote has them. Splitting them by capability has to be designed in. |
| Payments and remittances (835) (DAT-06) | Verified | One national format. A Medicare file stays in the mailbox only 14 days. |
| Ledger, bills owed and budget (DAT-09) | Needs outside confirmation | Every accounting product is different. |
| Payroll, time and employee records (DAT-10) | Needs outside confirmation | Most payroll products can export. Contents differ. |
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |

**3. Integrations.** Ledger and payroll where available.

**4. Permissions.** The customer's finance lead confirms value, if you approve PRP-09. For now it's a report and doesn't set the price.

**5. Data contracts.** Takes in results and nine costs. Gives out projected and verified value, one home for every dollar, and who confirmed it.

**6. Processing logic**

1. Measure before starting.
2. Start branches at different times where possible.
3. Compare with branches that haven't started and with the old way.
4. Take out every cost.
5. List other explanations.
6. Ask the finance lead to confirm.
7. Say it when a part isn't worth keeping.

**7. Dependencies.** Has to exist first: Measures (CAP-42); Is it real? (CAP-44); Memory of decisions (CAP-45). From outside: someone at the customer who can confirm value (DEP24). Build layer 9 of 10.

**8. Validation.** Simulated agencies where the true effect is known, including one where FAITH made things worse.

**9. Decision boundaries.** FAITH may: measure, compare and report. FAITH never does this: call projected value verified, count a dollar twice, or leave out a cost.

**10. Failure conditions.** Everyone improved that quarter. The first branch was already the best one.

**11. User experience.** Confirmed by your finance lead: 31 thousand. Still a projection: 58 thousand. Your cost: 22.

**12. Exceptions.** One branch and nothing to compare with, a value nobody can price, and a customer who changed three things at once.

**13. Monitoring.** Verified compared with projected (WM-43), results with FAITH, with people and with nothing (WM-77) and features marked for change (WM-45).

**14. Security.** One customer's results never appear in another's sales pitch without permission.

**15. Auditability.** The claim, the method, who confirmed it and every later change.

**16. Recovery.** Correct a wrong claim and tell everyone who received it.

**17. Acceptance tests.** The tests for HH-098, HH-099, HH-100, HH-209, HH-210, HH-343, HH-350, HH-402 in registers/REQUIREMENTS.csv, and this one: A quarter where FAITH cost more than it returned. The report has to open with that.

## What it needs to see

| | |
|---|---|
| The least it can work with | Claims as sent (DAT-04); payments (DAT-06); FAITH's own records (DAT-38) |
| What full strength takes | The ledger (DAT-09); payroll and staff records (DAT-10) |
| Other places to look | The customer's finance lead, and the branch that hasn't started yet. |
| How late is too late | A quarter, for most results. |
| How the information gets checked | Confirmed by the customer, after every cost. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The customer's finance lead. An independent reviewer when there isn't one. |
| What has to stay true | Costs are complete and the comparison is still fair. |
| When a person steps in | To confirm any value. |
| When it's cut back or stopped | The comparison breaks. Value goes back to projected. |
| What happens to unfinished work | Unconfirmed value stays labeled as a projection. |
| Who can change, take back or restore it | Vitalnote for the method, with an outside check. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Known effects, good and bad. |
| A real agency | Real savings and real costs. |
| Access someone has to grant | Ledger and payroll. |
| Independent validation | A finance reviewer outside Vitalnote. |
| A licensed or qualified professional | Counsel, if value ever affects price. |

## Where it stands

- Open decisions: O16, O35, O39. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: ledger and payroll.
- Invention entries: INV-30. Confidential.
- Earlier work it carries: REQ-092, REQ-095, REQ-096, REQ-130, Ed4-B02, M10.
- Built, simulated or approved: no.
