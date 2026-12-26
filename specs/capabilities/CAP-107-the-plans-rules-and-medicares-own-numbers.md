# CAP-107 The plan's rules and Medicare's own numbers

First draft, checkpoint 0023. This is row CAP-107 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Holds what each patient's plan asks for, works out what Medicare's formula expects, and shows Medicare's published numbers beside the agency's own, never blended.

**Carries** HH-668 to HH-670. **Also serves** HH-037, HH-111, HH-114, HH-116, HH-117, HH-133.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Official quality, value-based purchasing and star reports (DAT-03) | Verified | CMS delivers them there. A person with an approved account downloads them, and most come as spreadsheet-ready files. Five of them show the national rate beside the agency's own. |
| Medicare eligibility and home health periods (270 and 271) (DAT-07) | Verified | Returns period dates, billing activity, certification dates, the admission notice marker and the other agency's number. Since May 11, 2026, each agency has to enroll with the company that sends the check, or it fails. |
| Prior authorizations and payer decisions (DAT-22) | Needs outside confirmation | Electronic routes start for many plans on January 1, 2027. Original Medicare isn't included. Others still use portals and fax. |
| Payer contracts, rates and rules (DAT-23) | Inferred | Every agency has them somewhere, often on paper. |
| Medicare rates, payment grouper and value-based purchasing files (DAT-24) | Verified | Public, dated and downloadable. |
| Public quality, patient survey, use, cost, ownership and county files (DAT-28) | Verified | Free. Quality and survey results for every agency, every state and the nation come out each quarter. Visits and payments by payment group are out through 2024. Use, cost and supply cover Original Medicare only. |

**3. Integrations.** Medicare's public files, the agency's own Medicare reports and each payer's approvals.

**4. Permissions.** Clinicians see what a plan needs, never money. Billing, finance and leaders see money.

**5. Data contracts.** Takes in published files with their dates, plan rules and function scores. Gives out visits left, the expected score and Medicare's number with its period.

**6. Processing logic**

1. Load each file whole, with its date and checksum.
2. Hold every plan's rules with start and end dates.
3. Count visits against approvals.
4. Add the ten function items.
5. Work out the expected score from Medicare's published numbers.
6. Show it only after the clinician has scored.
7. Put the published number beside our patients' change.
8. Check our formula whenever Medicare's report differs.

**7. Dependencies.** Has to exist first: Public data and comparison groups (CAP-06); The rule library (CAP-07); The twins (CAP-11). Works alongside: Medicare eligibility and coverage (CAP-10); Live Reimbursement Gap Detection (CAP-15); Authorizations and review packets (CAP-37); Ratings, value-based purchasing and the patient survey (CAP-57). From outside: national and state comparison data (DEP05); CMS payment grouper and rate files (DEP07); payer contracts, rates and authorization rules (DEP08). Build layer 7 of 10.

**8. Validation.** Twenty expected scores worked by hand, and ten published numbers checked against the file.

**9. Decision boundaries.** FAITH may: load, count and work out what a published formula says. FAITH never does this: blend two sources, pool customers' data or change a published number.

**10. Failure conditions.** Last year's numbers get used. A plan changes its rule and tells nobody.

**11. User experience.** 49 against 45.2 expected. Medicare's own result for this patient isn't out yet.

**12. Exceptions.** Patients Medicare leaves out of the measure, and plans with no written rules.

**13. Monitoring.** Age of each file, approvals about to run out and differences from Medicare's reports.

**14. Security.** Contract rates open only for billing and finance.

**15. Auditability.** Which file and which version stood behind each number.

**16. Recovery.** Work any number again from the file it came from.

**17. Acceptance tests.** The tests for HH-668 to HH-670 in registers/REQUIREMENTS.csv, and this one: Load the same file twice and an older one after it. The page keeps the newest and says its date.

## What it needs to see

| | |
|---|---|
| The least it can work with | Public Medicare files (DAT-28) |
| What full strength takes | CMS's own reports (DAT-03); Medicare eligibility (DAT-07); authorizations and payer decisions (DAT-22); payer contracts (DAT-23); Medicare's rate files (DAT-24) |
| Other places to look | The plan's provider line, and Medicare's website. |
| How late is too late | Before the next approval runs out, and the day Medicare publishes. |
| How the information gets checked | Worked by hand on 20 patients. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The quality lead and the billing lead. |
| What has to stay true | The files are the current ones. |
| When a person steps in | Our formula and Medicare's report differ. |
| When it's cut back or stopped | An expected score is wrong for one hand-worked patient. |
| What happens to unfinished work | The last good number stays with its date. |
| Who can change, take back or restore it | The rule library owner. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Four plans with their own made-up rules, and hand-worked examples. |
| A real agency | Real plan rules and the agency's own reports. |
| Access someone has to grant | None for the public files. |
| Independent validation | Someone checks the formula against Medicare's report. |
| A licensed or qualified professional | Counsel on what a plan may ask for. |

## Where it stands

- Open decisions: O13, O28. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: None for the public files.
- Built, simulated or approved: no.
