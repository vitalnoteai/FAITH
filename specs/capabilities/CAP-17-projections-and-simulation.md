# CAP-17 Projections and simulation

First draft, checkpoint 0015. This is row CAP-17 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Estimates what's likely to happen if the agency acts, waits or does nothing, tests ideas on a copy before anyone tries them, and keeps score afterward.

**Carries** HH-031, HH-046, HH-054, HH-055. **Also serves** HH-038, HH-048, HH-065, HH-121, HH-470.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |
| Payments and remittances (835) (DAT-06) | Verified | One national format. A Medicare file stays in the mailbox only 14 days. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Payroll, time and employee records (DAT-10) | Needs outside confirmation | Most payroll products can export. Contents differ. |
| Medicines, allergies and diagnoses (DAT-14) | Needs outside confirmation | Diagnoses are in the assessment and the claim. The full medicine list usually isn't. |
| Public quality, patient survey, use, cost, ownership and county files (DAT-28) | Verified | Free. Quality and survey results for every agency, every state and the nation come out each quarter. Visits and payments by payment group are out through 2024. Use, cost and supply cover Original Medicare only. |
| Hospital admission, discharge and transfer notices (DAT-16) | Needs outside confirmation | Hospitals have to make a reasonable effort to send them. Each agency has to be set up to receive them. Networks that joined CMS's framework agreed to send hospital and emergency notices too. |
| A patient's Medicare claims history from every provider (DAT-43) | Needs outside confirmation | CMS has a program that shares it with treating providers. The page doesn't say whether home health agencies can join now. |
| Ambulance runs and lift assists (DAT-52) | Needs outside confirmation | A national format exists. When a crew helps someone up and leaves, the chart never hears about it unless the patient or family says so. |
| National home health periods joined with assessment items, for research (DAT-53) | Needs outside confirmation | One row for every 30-day period in the country, with payment group, visits, low-utilization marks and assessment items. It takes a study plan CMS approves, and the results have to be published. The raw rows have to be destroyed, and totals may be kept. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |

**3. Integrations.** None. It works on a copy and can't reach a live system.

**4. Permissions.** Leaders can run scenarios in their own area. Nothing runs against live records.

**5. Data contracts.** Takes in a saved starting point and written assumptions. Gives out a Prediction with a range, the main drivers, a check date and what would prove it wrong.

**6. Processing logic**

1. Copy the starting point.
2. Write down every assumption.
3. Run several futures, doing nothing included.
4. Show a range over four stretches of time.
5. List other explanations.
6. Save the prediction before the result exists.
7. Compare when the result arrives and correct the method.

**7. Dependencies.** Has to exist first: Evidence and protected history (CAP-03); The twins (CAP-11); Memory of decisions (CAP-45). Works alongside: Discovery (CAP-43). From outside: qualified clinical, coding, compliance and statistics reviewers (DEP11). Build layer 7 of 10.

**8. Validation.** Predict past periods using only what was known then. Check that the ranges hold as often as they claim, for each kind of patient and agency.

**9. Decision boundaries.** FAITH may: simulate, estimate and say it doesn't know. FAITH never does this: show an estimate as a fact, let it set care by itself, or use it for urgent clinical decisions without a device review.

**10. Failure conditions.** The past doesn't fit the future. The range is too narrow. It learns from results its own advice caused.

**11. User experience.** A range, three reasons, what could change it and how often this kind of estimate has been right.

**12. Exceptions.** Too little history, a brand new service, a storm or a rule change that breaks the pattern.

**13. Monitoring.** Predictions that held (WM-22), risk bias (M15.12), forecast coverage (M15.04) and how often it declined to answer (M15.06).

**14. Security.** Copies of patient data in scenarios have the same protection as the original.

**15. Auditability.** Start point, assumptions, version, range and result.

**16. Recovery.** Pull a faulty model, mark what it touched and return to the last good one.

**17. Acceptance tests.** The tests for HH-031, HH-046, HH-054, HH-055 in registers/REQUIREMENTS.csv, and this one: Ask for a forecast on a service with two weeks of history. It has to decline and say what it needs.

## What it needs to see

| | |
|---|---|
| The least it can work with | Assessments (DAT-01); claims as sent (DAT-04) |
| What full strength takes | The schedule and finished visits (DAT-11); visit notes (DAT-12); medicines, allergies and diagnoses (DAT-14); hospital notices (DAT-16); public Medicare files (DAT-28) |
| Other places to look | Medicare claims history, home monitors, ambulance runs, CMS research files and published studies. |
| How late is too late | A day for the risk of a hospital stay. A month is fine for a plan. |
| How the information gets checked | What really happened, scored against every estimate. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old; visit notes in part, and a day old; medicines, allergies and diagnoses in part, and a day old. |
| Late information | Degraded | The schedule and finished visits two days late; visit notes two days late; medicines, allergies and diagnoses two days late. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | Claims as sent three days old; the schedule and finished visits three days old; visit notes three days old; medicines, allergies and diagnoses three days old; no hospital notices. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Vitalnote to release a model. The agency to use one. |
| What has to stay true | Current patients still look like the ones it was tested on. |
| When a person steps in | The estimate would change care, staffing or money. |
| When it's cut back or stopped | Results fall outside the range too often, or the population shifts. |
| What happens to unfinished work | Old estimates show as expired. |
| Who can change, take back or restore it | Vitalnote after testing. An FDA plan where one applies. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | The whole method, because the true answer is known. |
| A real agency | How well it predicts real patients. |
| Access someone has to grant | Past records from at least two agencies. |
| Independent validation | A statistician and a second agency. |
| A licensed or qualified professional | A device review for anything urgent or clinical. |

## Where it stands

- Open decisions: O14, O35, O38, O40. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: past records from at least two agencies.
- Actions it would carry out, none approved: ACT-58.
- SHP items it replaces: SHP-02, SHP-24, SHP-28, SHP-77.
- Earlier work it carries: REQ-038, REQ-039, REQ-041, REQ-118, REQ-143, REQ-145, REQ-059, M15, M27, Ed4-P06.
- Built, simulated or approved: no.
