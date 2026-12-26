# CAP-13 The matrix

First draft, checkpoint 0018. This is row CAP-13 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Compares every twin with every other one that matters, across people, places, payers and time, and finds what only shows up when three or more things are seen together.

**Carries** HH-011, HH-012, HH-016, HH-041, HH-043, HH-599. **Also serves** HH-010, HH-045, HH-382, HH-488, HH-515.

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
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |

**3. Integrations.** None of its own.

**4. Permissions.** Runs inside one agency. Shows each person only what their job allows.

**5. Data contracts.** Takes in twins. Gives out differences, conflicts, shared limits, combined effects and places where more stops helping.

**6. Processing logic**

1. Start from what changed.
2. Follow its links to whatever it could affect.
3. Compare pairs, then groups of three or more where the parts interact.
4. Test whether the plans that work alone still work together.
5. Record how many comparisons were made.
6. Pass on only what could change a decision.
7. For each responsibility, set seven things side by side: expected, said, understood, agreed, written down, what happened and what came of it.

**7. Dependencies.** Has to exist first: The twins (CAP-11). Works alongside: FAITH's own twin (CAP-12); Discovery (CAP-43); What communication changes (CAP-95). Build layer 7 of 10.

**8. Validation.** Plant three facts that are harmless in pairs and harmful together. Count how often FAITH finds them and how many false patterns come along.

**9. Decision boundaries.** FAITH may: compare, rank and ask for a closer look. FAITH never does this: present a link as a cause, or turn a pattern into a rule.

**10. Failure conditions.** Too many combinations to finish in time. A loop keeps feeding itself. One noisy source lights up everything.

**11. User experience.** One sentence that names the things involved and what happens when they meet.

**12. Exceptions.** Relationships that run in one direction only, effects that arrive weeks later, and limits shared by several patients.

**13. Monitoring.** Time to finish an update (M12.10), one-sided evidence (M14.06), false leads (WM-31) and problems found by adding up small signs (WM-72).

**14. Security.** A combined result can't reveal something the reader isn't allowed to see.

**15. Auditability.** What was compared, how many comparisons were run and what was set aside.

**16. Recovery.** Run it again from the same facts and get the same answer.

**17. Acceptance tests.** The tests for HH-011, HH-012, HH-016, HH-041, HH-043, HH-599 in registers/REQUIREMENTS.csv, and this one: Two safe schedules, one nurse and one storm. FAITH has to show that both can't happen. Then everyone agrees on Thursday, and two of them mean different weeks. It shows before the day comes.

## What it needs to see

| | |
|---|---|
| The least it can work with | Assessments (DAT-01); claims as sent (DAT-04) |
| What full strength takes | Payments (DAT-06); payroll and staff records (DAT-10); the schedule and finished visits (DAT-11); visit notes (DAT-12); orders and signatures (DAT-13) |
| Other places to look | Any twin that holds the same fact another way. |
| How late is too late | No older than the quickest decision it feeds allows. |
| How the information gets checked | Planted patterns, and results held back for testing. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part; visit notes in part; orders and signatures in part. |
| Late information | Fully supported | Everything it needs is there and on time. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | Claims as sent three days old; payments three days old; the schedule and finished visits three days old; visit notes three days old; orders and signatures three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Vitalnote for the method. Leaders choose what they want watched. |
| What has to stay true | The twins underneath are sound and results arrive in time to matter. |
| When a person steps in | A combination touches safety and FAITH isn't sure. |
| When it's cut back or stopped | It falls behind the clock. It then does urgent work first and says what it skipped. |
| What happens to unfinished work | Skipped comparisons are listed and finished later. |
| Who can change, take back or restore it | Vitalnote, with testing. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Combinations with known answers, at the scale of a large agency. |
| A real agency | Which combinations matter in real operations. |
| Access someone has to grant | Schedule, notes and payroll together. |
| Independent validation | A statistician on false patterns. |
| A licensed or qualified professional | A clinician on clinical combinations. |

## Where it stands

- Open decisions: O07, O38. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: schedule, notes and payroll together.
- Invention entries: INV-06. Confidential.
- Earlier work it carries: REQ-027, REQ-117, REQ-144, Ed4-T01.
- Built, simulated or approved: no.
