# CAP-96 The brief before the door

First draft, checkpoint 0023. This is row CAP-96 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Gives the clinician one short screen before each visit: why this patient has home health, what changed, what today's order says, what the last clinician planned and what intake still wants to know.

**Carries** HH-626. **Also serves** HH-063, HH-439, HH-441, HH-678, HH-688, HH-695.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Medicines, allergies and diagnoses (DAT-14) | Needs outside confirmation | Diagnoses are in the assessment and the claim. The full medicine list usually isn't. |
| Referral packets and outside records (DAT-15) | Needs outside confirmation | Arrive by fax, portal or message. The agency can forward its own copies. |
| Supplies, equipment and pharmacy records (DAT-37) | Needs outside confirmation | Many small feeds, none chosen. Pharmacy fills are the exception: one national network has most of them, and several home health charts can ask it for one patient at a time (S337 to S341). |
| Patient registration: name, birth date, phones, address, language and contacts (DAT-54) | Needs outside confirmation | Every chart has to hold it, because nobody gets admitted without it. A standard admission message or patient record carries it where a live connection is allowed. The referral packet has an earlier copy, often with whatever number the hospital had. |

**3. Integrations.** The chart, by whichever of the three routes the agency has. Intake's own record in FAITH.

**4. Permissions.** Only the clinician who has the visit, and whoever covers it.

**5. Data contracts.** Takes in the schedule, the last notes, the orders, the medicine list and intake's open questions. Gives out one brief with a source and an age on each line.

**6. Processing logic**

1. Find the visit and who has it.
2. Pull the reason for care from the plan.
3. List what changed since that discipline was last there.
4. Read today's order.
5. Read the last clinician's plan for the next visit.
6. Add intake's open question and any missing supply.
7. Put the age beside every line.
8. Say what couldn't be checked.

**7. Dependencies.** Has to exist first: Evidence and protected history (CAP-03); Reading documents (CAP-05); The twins (CAP-11). Works alongside: FAITH inside other software, on phones and offline (CAP-23); Scheduling (CAP-33); One true medicine list (CAP-73); Reading the referral (CAP-105). From outside: Homecare Homebase data and embedded access (DEP01). Build layer 7 of 10.

**8. Validation.** Fifty made-up briefs compared line by line with the record, ten of them with a late sync.

**9. Decision boundaries.** FAITH may: collect, order and date what's already in the record. FAITH never does this: tell the clinician what they'll find, or hide a line because it's old.

**10. Failure conditions.** The last visit never synced. The order changed an hour ago. The patient went to the hospital last night.

**11. User experience.** One screen before the car door opens. Hip repair, incision to look at, blood thinner to confirm, one question from intake about the stairs.

**12. Exceptions.** A first visit has no last clinician. An as-needed visit opens with the reason the patient called.

**13. Monitoring.** Briefs opened before the visit, and lines a clinician marked wrong.

**14. Security.** The brief leaves the device when the visit is handed to someone else.

**15. Auditability.** Which brief was shown, when, and what it was built from.

**16. Recovery.** Rebuild the brief from the record for any past visit.

**17. Acceptance tests.** The tests for HH-626 in registers/REQUIREMENTS.csv, and this one: Hand one visit to another nurse at the last minute. She gets the whole brief, and the first nurse no longer has it.

## What it needs to see

| | |
|---|---|
| The least it can work with | The schedule and finished visits (DAT-11); visit notes (DAT-12) |
| What full strength takes | Orders and signatures (DAT-13); medicines, allergies and diagnoses (DAT-14); referral packets and outside records (DAT-15); supply, equipment and pharmacy records (DAT-37); patient registration (DAT-54) |
| Other places to look | A call to the last clinician. |
| How late is too late | Before the clinician reaches the door. |
| How the information gets checked | The clinician marks any line that was wrong. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old; visit notes in part, and a day old; orders and signatures in part, and a day old; medicines, allergies and diagnoses in part, and a day old; supply, equipment and pharmacy records in part; patient registration a day old. |
| Late information | Degraded | The schedule and finished visits two days late; visit notes two days late; orders and signatures two days late; medicines, allergies and diagnoses two days late; patient registration two days late. |
| A copy of the chart's database | Partly supported | Supply, equipment and pharmacy records in part. |
| A direct chart connection | Partly supported | Supply, equipment and pharmacy records in part. |
| Things go wrong | Degraded | The schedule and finished visits three days old; visit notes three days old; orders and signatures three days old; medicines, allergies and diagnoses three days old; supply, equipment and pharmacy records in part; patient registration three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The clinical manager. |
| What has to stay true | The schedule and the last notes are no older than the brief says. |
| When a person steps in | Two sources disagree about something that affects safety. |
| When it's cut back or stopped | A brief shows another patient's fact. |
| What happens to unfinished work | The clinician still has the chart's own record. |
| Who can change, take back or restore it | The clinical manager, with Vitalnote. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every visit in the made-up agency, with late syncs and last-minute swaps. |
| A real agency | Whether it saves time in the car. |
| Access someone has to grant | A route into the agency's chart. |
| Independent validation | A nurse and a therapist from outside judge 50 briefs. |
| A licensed or qualified professional | None |

## Where it stands

- Open decisions: O05, O21. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: A route into the agency's chart.
- Built, simulated or approved: no.
