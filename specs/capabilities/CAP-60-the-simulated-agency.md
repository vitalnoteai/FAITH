# CAP-60 The simulated agency

First draft, checkpoint 0023. This is row CAP-60 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Gives FAITH a whole made-up agency to work in, with patients, staff, payers, systems, trouble and known answers, so everything can be tested before anyone real is involved.

**Carries** HH-032, HH-205, HH-406, HH-407, HH-460, HH-461, HH-518, HH-619, HH-620, HH-713 to HH-717, HH-726 to HH-728. **Also serves** HH-031, HH-121, HH-391, HH-393, HH-419, HH-433, HH-462, HH-469, HH-470, HH-501, HH-523.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| The simulated agency (DAT-41) | Unavailable | Has to be built. CMS synthetic claims give a shape and little home health detail. |
| Medicare rates, payment grouper and value-based purchasing files (DAT-24) | Verified | Public, dated and downloadable. |
| OASIS specifications and the CMS validation tool (DAT-25) | Verified | Public and final for version E2. |
| Public quality, patient survey, use, cost, ownership and county files (DAT-28) | Verified | Free. Quality and survey results for every agency, every state and the nation come out each quarter. Visits and payments by payment group are out through 2024. Use, cost and supply cover Original Medicare only. |

**3. Integrations.** Labeled stand-ins for the chart, Forcura, hospitals, payers, fax, phones, payroll and more, fifteen kinds so far (registers/SIMULATION-SPECS.csv). Each can accept, refuse, stay silent, answer late or answer twice. A real connector can take a stand-in's place with nothing else changed.

**4. Permissions.** Nothing in it can reach a live system. People who don't build FAITH plant the errors.

**5. Data contracts.** Holds patients, staff, visits, claims and events, each with a hidden truth. Everything it makes is marked as simulated and can't be mixed with real results.

**6. Processing logic**

1. Set the truth.
2. Let the records drift from it the way real ones do.
3. Pick one of six information conditions.
4. Run ten kinds of scenario, seventeen connection conditions and seven test conditions, alone or together.
5. Replay the set scenes, from two blood thinners to a night when nobody answers.
6. Let someone run the agency for a day: call out a nurse, answer as a patient, break the phones.
7. Hide errors.
8. Let FAITH work.
9. Compare with the truth.
10. Write down what simulation can't show.

**7. Dependencies.** Nothing has to exist before it. From outside: qualified clinical, coding, compliance and statistics reviewers (DEP11). Build layer 1 of 10.

**8. Validation.** People who run agencies look at it without being told what's fake, and say what gives it away.

**9. Decision boundaries.** FAITH may: create, run and score. FAITH never does this: pass a simulated result off as a real one, or let a builder see the planted answers.

**10. Failure conditions.** Made-up patients are too tidy. FAITH learns the simulation instead of the work.

**11. User experience.** A control panel: choose the day, the trouble and the size, and watch. Step in as any patient or employee.

**12. Exceptions.** Several bad things at once, a rule change midweek and an agency that ignores every warning.

**13. Monitoring.** How often experts spot what's fake, coverage of the ten kinds and errors FAITH never found.

**14. Security.** No real patient details, including as a starting point.

**15. Auditability.** Every run, its settings, versions and planted errors.

**16. Recovery.** Start again from the same settings and get the same day.

**17. Acceptance tests.** The tests for HH-032, HH-205, HH-406, HH-407, HH-460, HH-461, HH-518, HH-619, HH-620, HH-713 to HH-717, HH-726 to HH-728 in registers/REQUIREMENTS.csv, and this one: Everyone's wrong on one evening: FAITH, a nurse and the hospital, with nobody picking up. Then one month with all ten kinds of scenario at least once and 50 planted errors. Then the same month again under all six information conditions, with what each one caught, missed and caught late.

## What it needs to see

| | |
|---|---|
| The least it can work with | The simulated agency (DAT-41) |
| What full strength takes | Medicare's rate files (DAT-24); OASIS specifications (DAT-25); public Medicare files (DAT-28); the simulated agency (DAT-41) |
| Other places to look | Experienced staff, who say what's wrong with it. |
| How late is too late | Refreshed whenever a rule or a form changes. |
| How the information gets checked | Nurses, billers and schedulers who can't tell it from a real one. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The founder authorizes building it. |
| What has to stay true | Experts still find it realistic, and planted answers stay hidden. |
| When a person steps in | To judge realism. |
| When it's cut back or stopped | Answers leak to the building team. |
| What happens to unfinished work | Unfinished runs are thrown away. |
| Who can change, take back or restore it | Vitalnote, with outside reviewers for realism. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | This is the simulation. |
| A real agency | Everything it can't imagine. |
| Access someone has to grant | None. |
| Independent validation | Outside judges of realism. |
| A licensed or qualified professional | Clinicians who check the patients make sense. |

## Where it stands

- Open decisions: O26, O15. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: None.
- Actions it would carry out, none approved: ACT-58.
- Invention entries: INV-39. Confidential.
- Earlier work it carries: REQ-008, REQ-040, REQ-085, REQ-087, REQ-088, REQ-089, Ed4-V03, Ed4-V05.
- Built, simulated or approved: no.
