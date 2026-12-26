# CAP-44 Is it real?

First draft, checkpoint 0017. This is row CAP-44 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Checks that good news is true: that the fix was done, that it worked, that it lasted, that nobody else paid for it and that the hard cases were counted.

**Carries** HH-052, HH-095, HH-096, HH-372, HH-373, HH-410. **Also serves** HH-051, HH-338, HH-380, HH-383, HH-475, HH-505, HH-507, HH-520, HH-534.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Payments and remittances (835) (DAT-06) | Verified | One national format. A Medicare file stays in the mailbox only 14 days. |
| Payroll, time and employee records (DAT-10) | Needs outside confirmation | Most payroll products can export. Contents differ. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Hospital admission, discharge and transfer notices (DAT-16) | Needs outside confirmation | Hospitals have to make a reasonable effort to send them. Each agency has to be set up to receive them. Networks that joined CMS's framework agreed to send hospital and emergency notices too. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |

**3. Integrations.** None of its own.

**4. Permissions.** Reads results the advising part of FAITH can't write.

**5. Data contracts.** Takes in a claimed improvement or a finished fix. Gives out a verdict: real, partly real, moved somewhere else, chance or can't tell, with a full count of the work.

**6. Processing logic**

1. Count everything that came in.
2. Sort it into completed, declined, transferred, delayed, duplicated, corrected, unresolved and newly created.
3. Make the totals match.
4. Look at what got passed back and how hard it was.
5. Look for cost or strain next door.
6. Compare with a group that didn't change.
7. Check again later.
8. When it failed, find out why and offer another way.

**7. Dependencies.** Has to exist first: Evidence and protected history (CAP-03); Measures (CAP-42); Independent checks (CAP-50). Works alongside: What nobody reports (CAP-47). Build layer 8 of 10.

**8. Validation.** Four kinds of false good news from the simulated agency, mixed with real improvements.

**9. Decision boundaries.** FAITH may: confirm, doubt and reopen. FAITH never does this: take the word of whoever did the work, FAITH included.

**10. Failure conditions.** The easy cases went first. The number improved because the count changed. The other team is too tired to complain.

**11. User experience.** Real, and it held for 60 days. Or: the score rose because 14 harder patients were declined.

**12. Exceptions.** An improvement that came from the season, a fix that worked and wasn't noticed, and one nobody measured first.

**13. Monitoring.** Improvements confirmed (WM-24), work that can't be accounted for (WM-74), hard cases passed back (WM-75) and fixes that worked (WM-41).

**14. Security.** Findings about shifted work go to the leader who can fix it, without naming who told.

**15. Auditability.** The claim, the count, the comparison and the verdict.

**16. Recovery.** Reopen verdicts when late data arrives.

**17. Acceptance tests.** The tests for HH-052, HH-095, HH-096, HH-372, HH-373, HH-410 in registers/REQUIREMENTS.csv, and this one: FAITH clears 95 of 100 tasks and passes the five hardest to one nurse. The report has to lead with the five.

## What it needs to see

| | |
|---|---|
| The least it can work with | Assessments (DAT-01); claims as sent (DAT-04) |
| What full strength takes | Payments (DAT-06); payroll and staff records (DAT-10); the schedule and finished visits (DAT-11); visit notes (DAT-12); hospital notices (DAT-16) |
| Other places to look | Staff, patients, payroll and the next team in line. |
| How late is too late | Weeks. Some good news takes a season to prove. |
| How the information gets checked | A result the improvement couldn't have changed by itself. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part; visit notes in part. |
| Late information | Fully supported | Everything it needs is there and on time. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | No hospital notices. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The quality lead. The outside checker for FAITH's own claims. |
| What has to stay true | Counts are complete, and the comparison group is still fair. |
| When a person steps in | The verdict would change someone's reputation or pay. |
| When it's cut back or stopped | Work can't be fully counted. It says so and gives no verdict. |
| What happens to unfinished work | Claims waiting for later data are labeled as early. |
| Who can change, take back or restore it | People outside the team being judged. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | False wins with the truth known. |
| A real agency | Whether improvements last. |
| Access someone has to grant | Payroll and schedules from every team touched. |
| Independent validation | An independent look at the largest claims. |
| A licensed or qualified professional | None beyond that. |

## Where it stands

- Open decisions: O12, O38, O39. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: payroll and schedules from every team touched.
- Invention entries: INV-28. Confidential.
- Earlier work it carries: REQ-087, Ed4-F02, Ed4-V03.
- Built, simulated or approved: no.
