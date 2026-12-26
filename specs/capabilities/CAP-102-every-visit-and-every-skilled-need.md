# CAP-102 Every visit and every skilled need

First draft, checkpoint 0023. This is row CAP-102 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Knows every kind of visit and every kind of skilled need, what each one has to show, when it's due and when it ends, and says so when a case fits nothing.

**Carries** HH-655 to HH-661. **Also serves** HH-039, HH-103, HH-104, HH-106, HH-127, HH-346.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| OASIS specifications and the CMS validation tool (DAT-25) | Verified | Public and final for version E2. |
| Rule text: federal law, CMS guidance, state law (DAT-26) | Verified | Federal text is public. State rules have to be collected one state at a time. |

**3. Integrations.** The rule library, the schedule and the notes.

**4. Permissions.** A clinician confirms which one applies.

**5. Data contracts.** Takes in events, orders and findings. Gives out the visit type due, its window, and each skilled need as true, ending, ended or not known. registers/VISIT-TYPES.csv and registers/SKILLED-NEEDS.csv are the starting content.

**6. Processing logic**

1. Watch for what sets each visit off.
2. Count each window from the right day.
3. Handle the close calls: observation, days 56 to 60 and stays past day 60.
4. Match the findings to each known need.
5. Track every need by itself.
6. Ask at each visit whether the reason is still true.
7. Say it plainly when nothing matches, and send it to a named reviewer.
8. Keep what the reviewer decided as a new pattern, with its rule and date.

**7. Dependencies.** Has to exist first: The rule library (CAP-07); The twins (CAP-11). Works alongside: When a rule changes (CAP-08); OASIS checks and submission (CAP-09); Checking the note while still in the home (CAP-98); The four voices (CAP-101). From outside: qualified clinical, coding, compliance and statistics reviewers (DEP11). Build layer 7 of 10.

**8. Validation.** At least 30 of every visit type, every assessment point and every need, and 32 cases that fit nothing.

**9. Decision boundaries.** FAITH may: show the rule, the window and the closest match. FAITH never does this: force a match, call a case not covered or end care.

**10. Failure conditions.** It counts from the resumption. It treats a night under observation as a transfer. It ends care because nobody improved.

**11. User experience.** Home on day 58. This visit can be the resumption and the recertification both. Confirm?

**12. Exceptions.** Two needs at once, a need that turns into another, and a payer with its own list.

**13. Monitoring.** Windows missed, needs that ended with visits still going, and cases that fit nothing.

**14. Security.** Same as the chart.

**15. Auditability.** The rule, its version, the choice shown and who confirmed it.

**16. Recovery.** Work any past episode again with the rules of its day.

**17. Acceptance tests.** The tests for HH-655 to HH-661 in registers/REQUIREMENTS.csv, and this one: Bring made-up patients home on each day from 55 to 61. Every choice is right.

## What it needs to see

| | |
|---|---|
| The least it can work with | The schedule and finished visits (DAT-11); the rules themselves (DAT-26) |
| What full strength takes | Assessments (DAT-01); visit notes (DAT-12); orders and signatures (DAT-13); OASIS specifications (DAT-25) |
| Other places to look | The clinician and the calendar. |
| How late is too late | Before the window closes. |
| How the information gets checked | Someone who didn't build it counts the days. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old; visit notes in part, and a day old; orders and signatures in part, and a day old. |
| Late information | Degraded | The schedule and finished visits two days late; visit notes two days late; orders and signatures two days late. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | The schedule and finished visits three days old; visit notes three days old; orders and signatures three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The clinical lead. |
| What has to stay true | The rules have been read at the source and dated. |
| When a person steps in | Two rules both seem to fit, or none does. |
| When it's cut back or stopped | One window is counted wrong. |
| What happens to unfinished work | Dates already worked out stay, marked with the rule version. |
| Who can change, take back or restore it | The rule library owner, with a clinician and compliance. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every type, every edge and every need. |
| A real agency | The agency's own policy for a major change. |
| Access someone has to grant | None beyond the chart route. |
| Independent validation | A trained OASIS reviewer. |
| A licensed or qualified professional | Counsel when a rule is unclear. |

## Where it stands

- Open decisions: O05, O08. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: None beyond the chart route.
- Built, simulated or approved: no.
