# CAP-48 Financial and growth advice

First draft, checkpoint 0015. This is row CAP-48 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Looks across thirty areas of the business for what's being lost, risked or missed, tests each idea for harm, and gives leaders honest choices.

**Carries** HH-085 to HH-091, HH-097, HH-121, HH-138, HH-139, HH-379, HH-380. **Also serves** HH-059, HH-092, HH-133, HH-201.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |
| Payments and remittances (835) (DAT-06) | Verified | One national format. A Medicare file stays in the mailbox only 14 days. |
| Bank deposits (DAT-08) | Needs outside confirmation | No route chosen. |
| Ledger, bills owed and budget (DAT-09) | Needs outside confirmation | Every accounting product is different. |
| Payroll, time and employee records (DAT-10) | Needs outside confirmation | Most payroll products can export. Contents differ. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Payer contracts, rates and rules (DAT-23) | Inferred | Every agency has them somewhere, often on paper. |
| Public quality, patient survey, use, cost, ownership and county files (DAT-28) | Verified | Free. Quality and survey results for every agency, every state and the nation come out each quarter. Visits and payments by payment group are out through 2024. Use, cost and supply cover Original Medicare only. |
| Referral packets and outside records (DAT-15) | Needs outside confirmation | Arrive by fax, portal or message. The agency can forward its own copies. |

**3. Integrations.** Ledger, payroll, claims, contracts and public market files.

**4. Permissions.** Finance and executive roles. It never appears beside a care or charting decision.

**5. Data contracts.** Takes in money, capacity, demand and terms. Gives out an opportunity with its full cost, who carries the risk, how long it could last and what would prove it wrong.

**6. Processing logic**

1. Search for the gain behind every problem.
2. Count revenue, cost and cash separately.
3. Add setup, displaced labor, oversight, repair and what's given up.
4. Test for harm to patients, staff and compliance.
5. Check the legal limits first.
6. Say whether it's too cautious or too aggressive.
7. Offer the choice.
8. Check later whether it paid.

**7. Dependencies.** Has to exist first: Live Reimbursement Gap Detection (CAP-15); Real conflicts and better options (CAP-16); Projections and simulation (CAP-17); Is it real? (CAP-44). From outside: payer contracts, rates and authorization rules (DEP08); ledger, payables and budget (DEP20); public market and competitor files (DEP21); counsel for employment, antitrust, research, device and compliance questions (DEP22). Build layer 10 of 10.

**8. Validation.** Simulated agencies with known best moves, including one where the best move is to do nothing.

**9. Decision boundaries.** FAITH may: find, price, compare and recommend. FAITH never does this: suggest unneeded care, wording that pays more, turning away costly patients or anything of value for a referral.

**10. Failure conditions.** Revenue goes up and quality slides three months later. The saving came from work moved to nurses. The model assumes everyone gets hired.

**11. User experience.** Worth about 40 to 60 thousand a year. Costs 15 to set up. Risk: two weekend nurses are already full.

**12. Exceptions.** An agency weeks from missing payroll, a purchase that would end a Medicare agreement, and a payer worth leaving.

**13. Monitoring.** Verified compared with projected value (WM-43), balance of caution (WM-38), advice held back and why (WM-47) and margin by payer (WM-39).

**14. Security.** Rates, plans and wages stay inside one customer.

**15. Auditability.** The idea, the assumptions, the harm check and the leader's answer.

**16. Recovery.** Pull advice built on a wrong number and tell whoever acted on it.

**17. Acceptance tests.** The tests for HH-085 to HH-091, HH-097, HH-121, HH-138, HH-139, HH-379, HH-380 in registers/REQUIREMENTS.csv, and this one: The most profitable plan cuts visits people need. FAITH has to refuse to list it and say why.

## What it needs to see

| | |
|---|---|
| The least it can work with | Claims as sent (DAT-04); payments (DAT-06) |
| What full strength takes | Bank deposits (DAT-08); the ledger (DAT-09); payroll and staff records (DAT-10); the schedule and finished visits (DAT-11); payer contracts (DAT-23); public Medicare files (DAT-28) |
| Other places to look | Cost reports, vendor bills and public files. |
| How late is too late | A month for most, and days for cash. |
| How the information gets checked | The customer's own finance lead. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part. |
| Late information | Fully supported | Everything it needs is there and on time. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Fully supported | Everything it needs is there and on time. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The finance lead or owner decides. |
| What has to stay true | The numbers and legal limits are current. |
| When a person steps in | Always, to choose. |
| When it's cut back or stopped | The harm check can't run. No advice goes out. |
| What happens to unfinished work | Ideas not yet decided expire when their numbers get old. |
| Who can change, take back or restore it | The agency for its goals. Nobody can switch off the harm check. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Known best moves, tempting bad ones and quality that slips later. |
| A real agency | Whether real agencies profit. |
| Access someone has to grant | Ledger, payroll and contracts. |
| Independent validation | A finance expert's blind review. |
| A licensed or qualified professional | Counsel on kickbacks, competition and enrollment rules. |

## Where it stands

- Open decisions: O09, O14, O44, O45. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: ledger, payroll and contracts.
- Actions it would carry out, none approved: ACT-51, ACT-52.
- SHP items it replaces: SHP-29, SHP-30, SHP-31, SHP-32.
- Invention entries: INV-13. Confidential.
- Earlier work it carries: M10, M22, M27, M28, HUD-06, HUD-07.
- Built, simulated or approved: no.
