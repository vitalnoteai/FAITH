# CAP-85 The visit board, and whether tomorrow's ready

First draft, checkpoint 0019. This is row CAP-85 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Shows a manager every visit for any day, what needs a person, and a straight answer to whether the branch is ready for tomorrow.

**Carries** HH-557 to HH-563, HH-565, HH-566. **Also serves** HH-064, HH-084, HH-434, HH-491, HH-501.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Coverage, on-call and contact lists (DAT-33) | Needs outside confirmation | Often on paper or in one person's head. |
| Location, signal and hours from a work phone (DAT-36) | Needs outside confirmation | Technically simple. Permission is the question. |
| Prior authorizations and payer decisions (DAT-22) | Needs outside confirmation | Electronic routes start for many plans on January 1, 2027. Original Medicare isn't included. Others still use portals and fax. |
| Supplies, equipment and pharmacy records (DAT-37) | Needs outside confirmation | Many small feeds, none chosen. Pharmacy fills are the exception: one national network has most of them, and several home health charts can ask it for one patient at a time (S337 to S341). |
| Payroll, time and employee records (DAT-10) | Needs outside confirmation | Most payroll products can export. Contents differ. |
| What staff, patients and families report to FAITH (DAT-35) | Unavailable | Doesn't exist until people use FAITH. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |

**3. Integrations.** It shows on the tactical HUD, FAITH's desktop app and the chart's own screen where that's allowed (INT-18).

**4. Permissions.** Each person sees the patients, the branch and the dollars their job allows. What leaders may use it for is open (O12, O25, O36).

**5. Data contracts.** Takes in visits, answers, staffing, authorizations, open conversations, drives and money. Gives out a board, a count of what a filter hides, and a readiness answer in ten parts.

**6. Processing logic**

1. Load every visit for the dates she picks, once each.
2. Put twelve facts on each one.
3. Say at risk in words, with the reason.
4. Do everything FAITH is authorized to do before showing it as a problem.
5. Put what needs her first, with how long is left.
6. Filter any way she likes, and count anything urgent the filter hides.
7. Open a visit to its whole history, and say so when something is held back.
8. For tomorrow, answer yes, no or not yet, part by part.
9. Say what can't be seen before anything else.
10. Save the answer and score it against what happened.

**7. Dependencies.** Has to exist first: Displays and gauges (CAP-22); One record of every conversation (CAP-80); Confirming every visit (CAP-83). Works alongside: Enough to do it all, and the last moment to act (CAP-18); Triage (CAP-19); When a clinician's day changes (CAP-84); Knowing who's really there to answer (CAP-91). From outside: Homecare Homebase data and embedded access (DEP01); payroll, timekeeping and human resources records (DEP18). Build layer 10 of 10.

**8. Validation.** A manager who's never seen it looks for ten seconds and says how many visits need her. Then 20 simulated evenings, each answer set beside the next day.

**9. Decision boundaries.** FAITH may: show, sort, explain and recommend. FAITH never does this: give a person a score, let a filter hide something urgent, or say ready when it can't see.

**10. Failure conditions.** The board is calm because a feed stopped. She trusts it, and the branch opens with a hole in it.

**11. User experience.** Tomorrow, East branch: not ready. 41 of 44 visits are settled. 3 need you: Mr. Ellis has no nurse, Mary's therapy overlaps her wound visit, and one authorization ends tonight. Can't see Dana's tablet since 2:10.

**12. Exceptions.** A holiday, a branch with no schedule feed, a visit she isn't allowed to open, and a manager covering two branches.

**13. Monitoring.** What FAITH said about tomorrow, against what happened (WM-131), and visits fully confirmed by the evening before (WM-129).

**14. Security.** Dollars show only to those who may see them. Every look at a patient is recorded.

**15. Auditability.** What the board showed at any minute, and why.

**16. Recovery.** The last good view, with its age, and a printed list.

**17. Acceptance tests.** The tests for HH-557 to HH-563, HH-565, HH-566 in registers/REQUIREMENTS.csv, and this one: Ask it at 5 p.m. on 20 simulated days, run each next day and compare. Then stop one feed without telling anyone and see whether the answer changes.

## What it needs to see

| | |
|---|---|
| The least it can work with | The schedule and finished visits (DAT-11) |
| What full strength takes | Payroll and staff records (DAT-10); visit notes (DAT-12); orders and signatures (DAT-13); authorizations and payer decisions (DAT-22); on-call lists (DAT-33); location and signal from a work phone (DAT-36); supply, equipment and pharmacy records (DAT-37) |
| Other places to look | Each branch's scheduler. |
| How late is too late | The evening before, and then the last hour. |
| How the information gets checked | The next day. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old; visit notes in part, and a day old; orders and signatures in part, and a day old; supply, equipment and pharmacy records in part. |
| Late information | Degraded | The schedule and finished visits two days late; visit notes two days late; orders and signatures two days late. |
| A copy of the chart's database | Partly supported | The schedule and finished visits a few hours behind; visit notes a few hours behind; orders and signatures a few hours behind; supply, equipment and pharmacy records in part. |
| A direct chart connection | Partly supported | Supply, equipment and pharmacy records in part. |
| Things go wrong | Degraded | The schedule and finished visits three days old; visit notes three days old; orders and signatures three days old; authorizations and payer decisions three days old; supply, equipment and pharmacy records in part. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The administrator. |
| What has to stay true | Every source it leans on says how old it is. |
| When a person steps in | Decides what to do about whatever is left. |
| When it's cut back or stopped | It called a day ready that wasn't, for a reason it could have seen. |
| What happens to unfinished work | The printed day sheet and the last good board. |
| Who can change, take back or restore it | The administrator. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Whole branches whose tomorrow is already known. |
| A real agency | Whether managers trust it, and whether they should. |
| Access someone has to grant | The schedule, staffing and authorization feeds. |
| Independent validation | Branch managers setting it beside their own read. |
| A licensed or qualified professional | Labor counsel on anything that shows one person's work. |

## Where it stands

- Open decisions: O09, O12, O25, O36. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: The schedule, staffing and authorization feeds.
- Invention entries: INV-60. Confidential.
- Earlier work it carries: Ed4-08, HUD-04.
- Built, simulated or approved: no.
