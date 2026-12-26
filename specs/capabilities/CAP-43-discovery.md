# CAP-43 Discovery

First draft, checkpoint 0016. This is row CAP-43 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Searches for patterns, measures and better ways nobody asked about, tests whether each one is real and useful, and retires the ones that stop working.

**Carries** HH-013, HH-014, HH-056, HH-057, HH-067, HH-488. **Also serves** HH-041, HH-055, HH-320.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |
| Payments and remittances (835) (DAT-06) | Verified | One national format. A Medicare file stays in the mailbox only 14 days. |
| Payroll, time and employee records (DAT-10) | Needs outside confirmation | Most payroll products can export. Contents differ. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Public quality, patient survey, use, cost, ownership and county files (DAT-28) | Verified | Free. Quality and survey results for every agency, every state and the nation come out each quarter. Visits and payments by payment group are out through 2024. Use, cost and supply cover Original Medicare only. |
| National home health periods joined with assessment items, for research (DAT-53) | Needs outside confirmation | One row for every 30-day period in the country, with payment group, visits, low-utilization marks and assessment items. It takes a study plan CMS approves, and the results have to be published. The raw rows have to be destroyed, and totals may be kept. |

**3. Integrations.** None. It works on a copy, away from live decisions.

**4. Permissions.** Runs inside one customer. Learning across customers needs each contract to allow it.

**5. Data contracts.** Takes in history. Gives out leads with evidence, other explanations, seven tests and a confidence level.

**6. Processing logic**

1. Set some data aside before looking.
2. Search and count every pattern tried.
3. Test each lead on the data set aside.
4. Look for simpler explanations.
5. Try it on another branch or period.
6. Say who could use it and how.
7. Recheck on a schedule.
8. Retire what fades.
9. Look for danger nobody listed: something new, a link nobody drew, harm that builds up, fixes that fight and small things that add up.

**7. Dependencies.** Has to exist first: Projections and simulation (CAP-17); Measures (CAP-42). Works alongside: The matrix (CAP-13); Independent checks (CAP-50). From outside: qualified clinical, coding, compliance and statistics reviewers (DEP11). Build layer 8 of 10.

**8. Validation.** Data with 20 real patterns and 2,000 false ones. Count both what it found and what it made up.

**9. Decision boundaries.** FAITH may: search, test and suggest. FAITH never does this: turn a pattern into a rule, change care or judge a person with it.

**10. Failure conditions.** It searches long enough to find something in noise. A pattern stands in for race, language or poverty.

**11. User experience.** Something we noticed, how sure we are and what else could explain it.

**12. Exceptions.** A pattern true only in winter, one caused by FAITH's own advice, and one people already knew.

**13. Monitoring.** False leads (WM-31), leads that held up later, and time from lead to use.

**14. Security.** Patterns drawn from few people are blocked before anyone sees them.

**15. Auditability.** Every search, how many tries it took and what was thrown away.

**16. Recovery.** Withdraw a lead, find where it was used and undo it.

**17. Acceptance tests.** The tests for HH-013, HH-014, HH-056, HH-057, HH-067, HH-488 in registers/REQUIREMENTS.csv, and this one: Give it pure noise. The right answer is that it found nothing. Then a blood pressure pill, a salt substitute, a stomach bug and a skipped lab in one patient. The right answer is to say something.

## What it needs to see

| | |
|---|---|
| The least it can work with | Assessments (DAT-01); claims as sent (DAT-04) |
| What full strength takes | Payments (DAT-06); payroll and staff records (DAT-10); the schedule and finished visits (DAT-11); visit notes (DAT-12); public Medicare files (DAT-28) |
| Other places to look | CMS research files, published studies and ideas from staff. |
| How late is too late | Months of history matter more than today's record. |
| How the information gets checked | Patterns tested again on data held back. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part; visit notes in part. |
| Late information | Fully supported | Everything it needs is there and on time. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Fully supported | Everything it needs is there and on time. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Vitalnote releases a finding. The agency decides what to do with it. |
| What has to stay true | The pattern still holds and nothing simpler explains it. |
| When a person steps in | Before anything changes because of it. |
| When it's cut back or stopped | False leads pass the agreed rate. |
| What happens to unfinished work | Leads in testing are marked as leads. |
| Who can change, take back or restore it | Vitalnote with a statistician. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Finding planted patterns and ignoring noise. |
| A real agency | Whether findings hold at a second agency. |
| Access someone has to grant | A year of real records. |
| Independent validation | A statistician who didn't build it. |
| A licensed or qualified professional | Research and device review where they apply. |

## Where it stands

- Open decisions: O13, O35, O38. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: A year of real records.
- Earlier work it carries: REQ-059, REQ-060, REQ-086, REQ-125, REQ-143, M25.
- Built, simulated or approved: no.
