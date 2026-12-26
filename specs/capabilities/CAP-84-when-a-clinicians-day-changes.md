# CAP-84 When a clinician's day changes

First draft, checkpoint 0018. This is row CAP-84 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

When a nurse calls out, runs behind or hands a visit over, works out who's affected, which yeses still count and what has to be arranged, in the order it matters.

**Carries** HH-553. **Also serves** HH-118, HH-143, HH-228, HH-315, HH-500, HH-555.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Coverage, on-call and contact lists (DAT-33) | Needs outside confirmation | Often on paper or in one person's head. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| State license and registry look-ups (DAT-31) | Needs outside confirmation | Each state has its own site and rules on automated use. Nurse license changes can come free from the boards' own notice service. |
| Location, signal and hours from a work phone (DAT-36) | Needs outside confirmation | Technically simple. Permission is the question. |
| Training, skill check and credential records (DAT-45) | Needs outside confirmation | Many training products offer exports or interfaces. None has been checked for this. |

**3. Integrations.** The schedule (INT-19), the on-call and float list, drive times (INT-54), and license and skill records (INT-43, INT-44).

**4. Permissions.** The clinical manager assigns. FAITH lays out the choices.

**5. Data contracts.** Takes in the change and the day's visits. Gives out a list by patient, who could take each one and what to tell whom.

**6. Processing logic**

1. Take the news however it comes: a call, a text or a tap.
2. List every visit, handoff and promise she had today.
3. Put them in order by what each patient loses by waiting.
4. Find who's licensed, skilled, close, rested and within hours for each one.
5. Check the order, the payer and what the patient has asked for.
6. Show whole plans side by side, with what each costs patients, staff and overtime.
7. When the clinical manager picks one, tell each patient who's coming and when.
8. Ask again only where a yes stopped counting.
9. Give her open conversations to someone by name.
10. Look at the whole thing again at noon.

**7. Dependencies.** Has to exist first: Enough to do it all, and the last moment to act (CAP-18); Confirming every visit (CAP-83). Works alongside: Checking someone can take it (CAP-20); Scheduling (CAP-33); Booking and moving visits with the patient (CAP-77); Handing over without dropping anything (CAP-88). From outside: Homecare Homebase data and embedded access (DEP01); payroll, timekeeping and human resources records (DEP18). Build layer 10 of 10.

**8. Validation.** Fifty simulated bad mornings, judged by schedulers who haven't seen FAITH's plan.

**9. Decision boundaries.** FAITH may: sort, suggest, and get every message ready. FAITH never does this: assign a clinician, stretch anyone past safe hours, or lean on somebody to come in.

**10. Failure conditions.** The replacement isn't signed off on wound vacs. A patient hears two different times. The seventh patient gets forgotten because he never texts back.

**11. User experience.** Dana's out today, 7 visits. 2 can't wait: Mary (wound, by noon) and Mr. Ellis (IV, by 11). 3 can move to tomorrow and still meet the order. 2 need a yes from the patient first.

**12. Exceptions.** A storm, two call-outs at once, a nurse hurt on the road, a patient who'll only take one nurse, and a car with the supplies still in it.

**13. Monitoring.** Confirmed missed visits (M02.04), rescheduled visits (M02.06) and yeses that stopped counting (WM-130).

**14. Security.** Why she's out stays between her and her manager.

**15. Auditability.** What was known at 6:10, the plans FAITH showed, which one got picked and how it went.

**16. Recovery.** Go back to the last good day sheet and call every patient on it.

**17. Acceptance tests.** The tests for HH-553 in registers/REQUIREMENTS.csv, and this one: It's 6:10 a.m. and a nurse with seven visits is out. By 6:15 the scheduler has them in order, with who could take each one. By eight every ordered visit has a person or a decision, and nobody has heard two different times.

## What it needs to see

| | |
|---|---|
| The least it can work with | The schedule and finished visits (DAT-11); on-call lists (DAT-33) |
| What full strength takes | Orders and signatures (DAT-13); license records (DAT-31); location and signal from a work phone (DAT-36); training and skill records (DAT-45) |
| Other places to look | The clinician who called out, and the scheduler's memory. |
| How late is too late | Minutes. The first visit may be at eight. |
| How the information gets checked | A scheduler checks the plan before anyone is told. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old; orders and signatures in part, and a day old. |
| Late information | Degraded | The schedule and finished visits two days late; orders and signatures two days late. |
| A copy of the chart's database | Partly supported | The schedule and finished visits a few hours behind; orders and signatures a few hours behind. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | The schedule and finished visits three days old; orders and signatures three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The clinical manager. |
| What has to stay true | The staff list, skills and hours are current. |
| When a person steps in | Always picks the plan. |
| When it's cut back or stopped | It suggests somebody who isn't allowed to do the visit. |
| What happens to unfinished work | The printed route goes to the scheduler, most urgent first. |
| Who can change, take back or restore it | The clinical manager. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every kind of bad morning. |
| A real agency | Who really says yes at 6:15. |
| Access someone has to grant | Schedule, payroll and skill records. |
| Independent validation | Schedulers judging the plans blind. |
| A licensed or qualified professional | Counsel on hours, rest and pay. |

## Where it stands

- Open decisions: O14, O36, O58. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: schedule, payroll and skill records.
- Built, simulated or approved: no.
