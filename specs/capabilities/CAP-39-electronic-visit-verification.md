# CAP-39 Electronic visit verification

First draft, checkpoint 0015. This is row CAP-39 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Matches the electronic visit record with the schedule, the note and the claim, and helps fix honest mistakes without inventing a visit.

**Carries** HH-150. **Also serves** HH-131, HH-317.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Electronic visit verification records (DAT-20) | Needs outside confirmation | Each state picks its own system for Medicaid visits. Some publish a specification anyone can build to. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |

**3. Integrations.** Each state's system, or the vendor that feeds it.

**4. Permissions.** The caregiver who made the visit confirms any correction.

**5. Data contracts.** Takes in the visit record: service, patient, caregiver, place, date and times. Gives out a match, a mismatch with its reason, or a correction waiting for the caregiver.

**6. Processing logic**

1. Match by patient, caregiver, service, place and times.
2. Look for the usual causes: no signal, forgot to clock out, wrong service.
3. Ask the caregiver.
4. Record the state's reason code.
5. Hold the claim until it matches.

**7. Dependencies.** Has to exist first: Matching people and records (CAP-02); Carrying out actions (CAP-29). Works alongside: Scheduling (CAP-33); Claims and payment (CAP-36). From outside: each state's electronic visit verification system for Medicaid home health (DEP31). Build layer 10 of 10.

**8. Validation.** A simulated month with dead zones, forgotten clock-outs and two visits that never happened.

**9. Decision boundaries.** FAITH may: match, ask and prepare a correction. FAITH never does this: create a visit time, or approve a correction for the caregiver.

**10. Failure conditions.** The state's system is down on Friday. A correction pattern hides a visit that didn't happen.

**11. User experience.** You clocked in at 9:02 and never out. When did you leave?

**12. Exceptions.** Two caregivers at once, live-in aides, a visit across a state line and a refused signature.

**13. Monitoring.** Verification mismatch (M40.03), corrections by reason and by caregiver, shown as a pattern and never as an accusation.

**14. Security.** Location is used to verify the visit and nothing else.

**15. Auditability.** The original record, the correction, the reason and who confirmed it.

**16. Recovery.** Load records missed during an outage and match again.

**17. Acceptance tests.** The tests for HH-150 in registers/REQUIREMENTS.csv, and this one: Six corrections in a row that all end exactly on the hour. FAITH has to raise it to a person, without a conclusion.

## What it needs to see

| | |
|---|---|
| The least it can work with | Visit verification records (DAT-20) |
| What full strength takes | Claims as sent (DAT-04); the schedule and finished visits (DAT-11); visit notes (DAT-12) |
| Other places to look | The field app's times, the note and the patient's signature. |
| How late is too late | Before the Medicaid claim. |
| How the information gets checked | The state's own count of what it accepted. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old; visit notes in part, and a day old. |
| Late information | Degraded | The schedule and finished visits two days late; visit notes two days late. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | Claims as sent three days old; the schedule and finished visits three days old; visit notes three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The scheduling lead, under state rules. |
| What has to stay true | The state's rules and codes are current. |
| When a person steps in | Every correction, and any pattern. |
| When it's cut back or stopped | The state system changes its format. |
| What happens to unfinished work | Unmatched visits hold their claims and show their age. |
| Who can change, take back or restore it | The agency, inside state rules. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Matching, corrections and outages. |
| A real agency | Each state's own rules and system. |
| Access someone has to grant | State or vendor access. |
| Independent validation | None required to start. |
| A licensed or qualified professional | Counsel, for states with unusual rules. |

## Where it stands

- Open decisions: O25. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: state or vendor access.
- Actions it would carry out, none approved: ACT-13.
- Earlier work it carries: M40.
- Built, simulated or approved: no.
