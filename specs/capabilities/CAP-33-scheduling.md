# CAP-33 Scheduling

First draft, checkpoint 0018. This is row CAP-33 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Compares whole schedules and proposes better ones, carries out routine changes inside approved limits, and sends clinical assignments to the people who have to make them.

**Carries** HH-106, HH-118, HH-127, HH-143, HH-315, HH-375. **Also serves** HH-025, HH-102, HH-131, HH-182, HH-384, HH-494, HH-500, HH-531, HH-532, HH-551, HH-553.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Payroll, time and employee records (DAT-10) | Needs outside confirmation | Most payroll products can export. Contents differ. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Medicines, allergies and diagnoses (DAT-14) | Needs outside confirmation | Diagnoses are in the assessment and the claim. The full medicine list usually isn't. |
| Coverage, on-call and contact lists (DAT-33) | Needs outside confirmation | Often on paper or in one person's head. |
| Location, signal and hours from a work phone (DAT-36) | Needs outside confirmation | Technically simple. Permission is the question. |
| State license and registry look-ups (DAT-31) | Needs outside confirmation | Each state has its own site and rules on automated use. Nurse license changes can come free from the boards' own notice service. |
| Training, skill check and credential records (DAT-45) | Needs outside confirmation | Many training products offer exports or interfaces. None has been checked for this. |
| Live chart connection, read and write (DAT-18) | Needs outside confirmation | Homecare Homebase offers it to certified partners by HL7 and FHIR. It works closely with SHP and now sells products that compete with FAITH. |

**3. Integrations.** The chart's schedule, payroll, credentials and maps.

**4. Permissions.** The clinical manager owns assignments. Schedulers own times. A nurse or therapist assigns each aide.

**5. Data contracts.** Takes in visits, orders, preferences, staff, skills, distance and hours. Gives out a proposed change with what it does to every other patient that day.

**6. Processing logic**

1. Protect ordered visits and required supervision first.
2. Match skill, license and supervision.
3. Weigh continuity, preference and distance.
4. Check hours, rest and pay.
5. Look at what the change does to everyone else.
6. Use money only to break a tie between schedules that serve patients equally.
7. Sort the change: coordination, or a professional's decision.
8. Prepare it or do it.
9. Settle the time with the patient through CAP-77.

**7. Dependencies.** Has to exist first: Enough to do it all, and the last moment to act (CAP-18); Authority (CAP-28); Carrying out actions (CAP-29); What actions do together (CAP-30). Works alongside: Electronic visit verification (CAP-39); Booking and moving visits with the patient (CAP-77); Confirming every visit (CAP-83); When a clinician's day changes (CAP-84). From outside: each agency's acceptance policy, escalation policy, organization chart, delegated authority, ownership and conflict of interest disclosures (DEP14); payroll, timekeeping and human resources records (DEP18); counsel for employment, antitrust, research, device and compliance questions (DEP22). Build layer 10 of 10.

**8. Validation.** Real-sized simulated weeks, compared with what experienced schedulers build by hand, blind.

**9. Decision boundaries.** FAITH may: move a visit's time with the same clinician inside approved limits, and propose anything. FAITH never does this: assign an aide, skip or shorten an ordered visit, or rank patients by payer.

**10. Failure conditions.** It saves 12 miles and breaks a patient's routine. It moves the easy visits all day and leaves the hard one. The nurse finds out from the patient.

**11. User experience.** Two options, side by side: who moves, who's affected and what each one costs somebody.

**12. Exceptions.** A patient who can't have a certain caregiver, a clinician who fears a dog, a dialysis day and a new hire who has to ride along.

**13. Monitoring.** Visits without assignment (M08.01), frequency met (M02.08), continuity (M02.09), travel time (M21.02) and aide supervision on time (WM-07).

**14. Security.** The reason someone's unavailable stays private.

**15. Auditability.** The options, the change, who approved it and who was told.

**16. Recovery.** Put the schedule back, tell everyone affected and look for visits that slipped.

**17. Acceptance tests.** The tests for HH-106, HH-118, HH-127, HH-143, HH-315, HH-375 in registers/REQUIREMENTS.csv, and this one: Moving one visit fixes the route and pushes an aide's supervision to day 15. FAITH has to catch it.

## What it needs to see

| | |
|---|---|
| The least it can work with | The schedule and finished visits (DAT-11) |
| What full strength takes | Payroll and staff records (DAT-10); orders and signatures (DAT-13); a live chart connection (DAT-18); on-call lists (DAT-33); location and signal from a work phone (DAT-36); training and skill records (DAT-45) |
| Other places to look | The scheduler, visit verification and the patient. |
| How late is too late | Hours, and minutes on the day itself. |
| How the information gets checked | The chart's own schedule, read back after each change. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old; orders and signatures in part, and a day old; no live chart connection. |
| Late information | Degraded | The schedule and finished visits two days late; orders and signatures two days late; the chart can't show what's still on the devices. |
| A copy of the chart's database | Partly supported | The schedule and finished visits a few hours behind; orders and signatures a few hours behind; no live chart connection. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | The schedule and finished visits three days old; orders and signatures three days old; no live chart connection. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The clinical manager for clinical limits. The scheduling lead for coordination. |
| What has to stay true | Credentials, orders and the schedule are fresh, and the state's rules on delegation are confirmed. |
| When a person steps in | Any change of clinician, anything after a fall or a change in condition, any refusal. |
| When it's cut back or stopped | The schedule feed is late, or patients report surprises. |
| What happens to unfinished work | Proposed changes expire at the time they'd stop being useful. |
| Who can change, take back or restore it | The clinical manager and the administrator. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Full weeks with sick calls, storms and new referrals. |
| A real agency | Whether patients and nurses accept the changes. |
| Access someone has to grant | Reading and writing in the schedule. |
| Independent validation | Experienced schedulers judging blind. |
| A licensed or qualified professional | Counsel on delegation and automated decisions, state by state. |

## Where it stands

- Open decisions: O11, O25, O36. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: reading and writing in the schedule.
- Actions it would carry out, none approved: ACT-06, ACT-07, ACT-08, ACT-09, ACT-10, ACT-11.
- Earlier work it carries: M02, M08, M21.
- Built, simulated or approved: no.
