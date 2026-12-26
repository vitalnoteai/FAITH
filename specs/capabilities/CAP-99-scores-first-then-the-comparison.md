# CAP-99 Scores first, then the comparison

First draft, checkpoint 0023. This is row CAP-99 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Lets the clinician score what they saw before anything can sway them, then shows where the rest of the record says something different.

**Carries** HH-633, HH-648. **Also serves** HH-040, HH-103, HH-109, HH-668.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| OASIS specifications and the CMS validation tool (DAT-25) | Verified | Public and final for version E2. |
| State license and registry look-ups (DAT-31) | Needs outside confirmation | Each state has its own site and rules on automated use. Nurse license changes can come free from the boards' own notice service. |

**3. Integrations.** The chart's assessment, by the agency's route.

**4. Permissions.** Only someone whose license allows that assessment can open it.

**5. Data contracts.** Takes in the score and the other disciplines' notes. Gives out both sides with dates, after the score is in.

**6. Processing logic**

1. Check the license against the visit.
2. Take the clinician's score.
3. Only then look at the other notes for the same thing in the last days.
4. Check whether both can be true: another day, another time of day, another item.
5. Show both sides word for word.
6. Take the answer: keep, change or both are true, with why.
7. Send it to the care manager only when two clinicians still disagree.

**7. Dependencies.** Has to exist first: The twins (CAP-11); Turning what was entered into every section (CAP-97). Works alongside: OASIS checks and submission (CAP-09); Real conflicts and better options (CAP-16); The four voices (CAP-101). From outside: Homecare Homebase data and embedded access (DEP01). Build layer 7 of 10.

**8. Validation.** Planted contradictions, and honest differences that look the same.

**9. Decision boundaries.** FAITH may: show both sides. FAITH never does this: show the comparison first, say which is right or show what a score is worth.

**10. Failure conditions.** The comparison flashes up early. The aide's note is about a bad night, and the score is about a usual day.

**11. User experience.** She scores toileting. Then: the aide has helped by hand on six visits in a row. She asks Ruth to show her, and learns about the nights.

**12. Exceptions.** No other notes yet, or the other note is older than the item allows.

**13. Monitoring.** Scores changed after the comparison, which way they moved, and pairs left standing with a reason.

**14. Security.** Nobody else sees a score before it's signed.

**15. Auditability.** The first score, the comparison and the final score.

**16. Recovery.** Show the first score for any assessment.

**17. Acceptance tests.** The tests for HH-633, HH-648 in registers/REQUIREMENTS.csv, and this one: Record the screen on 100 assessments. Nothing about the comparison appears before the score.

## What it needs to see

| | |
|---|---|
| The least it can work with | Visit notes (DAT-12) |
| What full strength takes | Assessments (DAT-01); the schedule and finished visits (DAT-11); OASIS specifications (DAT-25); license records (DAT-31) |
| Other places to look | Asking the other clinician. |
| How late is too late | Before the assessment is signed. |
| How the information gets checked | A trained reviewer scores the same patient. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Visit notes in part; the schedule and finished visits in part. |
| Late information | Degraded | Visit notes two days late; the schedule and finished visits two days late. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | Visit notes three days old; the schedule and finished visits three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The quality lead. |
| What has to stay true | Other disciplines' notes are in, or their absence shows. |
| When a person steps in | Two clinicians still disagree. |
| When it's cut back or stopped | Scores drift one way after comparisons, which would mean it's leading people. |
| What happens to unfinished work | The score stands as entered, and the comparison waits. |
| Who can change, take back or restore it | The quality lead, with a trained reviewer. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | 33 planted contradictions and the pairs that only look wrong. |
| A real agency | Whether scores agree better between clinicians. |
| Access someone has to grant | A route into the chart's assessment. |
| Independent validation | Trained OASIS reviewers. |
| A licensed or qualified professional | A nurse and a therapist sign off. |

## Where it stands

- Open decisions: O05, O12. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: A route into the chart's assessment.
- Built, simulated or approved: no.
