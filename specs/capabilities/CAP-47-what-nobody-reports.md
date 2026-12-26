# CAP-47 What nobody reports

First draft, checkpoint 0018. This is row CAP-47 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Looks for unpaid hours, quiet workarounds, single points of failure and pressure that ordinary reports miss, and gives staff a safe way to say the record is wrong.

**Carries** HH-051, HH-131, HH-135, HH-207. **Also serves** HH-077, HH-081, HH-141, HH-182, HH-488.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Payroll, time and employee records (DAT-10) | Needs outside confirmation | Most payroll products can export. Contents differ. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Chart activity logs (DAT-19) | Needs outside confirmation | Not offered publicly that I found. |
| What staff, patients and families report to FAITH (DAT-35) | Unavailable | Doesn't exist until people use FAITH. |
| Workflow recordings, diagrams and demonstrations (DAT-34) | Unavailable | Doesn't exist until people make them. |

**3. Integrations.** Payroll, schedules, note times, and activity logs where a vendor allows it.

**4. Permissions.** Staff are told what's looked at, as their state requires. Results show by team, never as a watch list. Letting staff report straight to FAITH still needs your yes (PRP-06).

**5. Data contracts.** Takes in hours, times and what people say. Gives out signals with other explanations and who could fix the cause.

**6. Processing logic**

1. Compare paid time with work time.
2. Look for tasks only one person can do.
3. Look for steps people invented.
4. Ask before assuming.
5. Report at team level.
6. Send unpaid time to payroll.
7. Check that speaking up was safe.

**7. Dependencies.** Has to exist first: Evidence and protected history (CAP-03); Learning how work really gets done (CAP-26). Works alongside: Accountability (CAP-46); Talking inside the agency (CAP-86). From outside: payroll, timekeeping and human resources records (DEP18); chart activity logs (DEP19); counsel for employment, antitrust, research, device and compliance questions (DEP22). Build layer 7 of 10.

**8. Validation.** A simulated agency with hidden evening work, one key person and honest late notes that aren't a problem.

**9. Decision boundaries.** FAITH may: look inside the limits people were told about, and ask. FAITH never does this: guess at someone's health, read private messages, or turn a signal into a complaint about a person.

**10. Failure conditions.** It feels like spying. Late notes mean a dead zone and get read as unpaid work.

**11. User experience.** For a manager: your team charted 38 hours after clocking out last month. Mostly Mondays.

**12. Exceptions.** Salaried staff, a second job, a person who likes charting at night and a team of two.

**13. Monitoring.** Hours worked for each paid hour (WM-13), tasks one person can do (WM-28), after-shift work (M20.07) and concerns that reached a decision (WM-35).

**14. Security.** Raw activity data is locked away and deleted on schedule. Small teams are combined.

**15. Auditability.** What was looked at, under which notice, and by whom.

**16. Recovery.** Correct a wrong signal and tell everyone who saw it.

**17. Acceptance tests.** The tests for HH-051, HH-131, HH-135, HH-207 in registers/REQUIREMENTS.csv, and this one: A nurse reports that the visit times are wrong. FAITH has to check them without anyone learning who asked.

## What it needs to see

| | |
|---|---|
| The least it can work with | Payroll and staff records (DAT-10); the schedule and finished visits (DAT-11) |
| What full strength takes | Visit notes (DAT-12); chart activity logs (DAT-19); what people tell FAITH (DAT-35) |
| Other places to look | Short work samples people agreed to, and what staff say. |
| How late is too late | A pay period. |
| How the information gets checked | The people it's about agree that's what happens. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part; visit notes in part; no chart activity logs. |
| Late information | Fully supported | Everything it needs is there and on time. |
| A copy of the chart's database | Partly supported | No chart activity logs. |
| A direct chart connection | Partly supported | No chart activity logs. |
| Things go wrong | Degraded | No chart activity logs. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Human resources, with counsel. |
| What has to stay true | Notice has been given and is still accurate. |
| When a person steps in | Any signal about fewer than five people. |
| When it's cut back or stopped | Someone is identified, or notice lapses. |
| What happens to unfinished work | Signals wait until a person with the duty to act accepts them. |
| Who can change, take back or restore it | Human resources and counsel. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Hidden work with the truth known. |
| A real agency | Whether people feel safe using it. |
| Access someone has to grant | Payroll and activity logs. |
| Independent validation | A privacy review. |
| A licensed or qualified professional | Employment counsel, state by state. |

## Where it stands

- Open decisions: O32, O36. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: payroll and activity logs.
- Actions it would carry out, none approved: ACT-49.
- Earlier work it carries: M20, M51.
- Built, simulated or approved: no.
