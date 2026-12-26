# CAP-88 Handing over without dropping anything

First draft, checkpoint 0019. This is row CAP-88 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

When a shift ends, someone leaves or a job moves, gives every open conversation and promise a new name the same hour, with what the next person needs to know.

**Carries** HH-572. **Also serves** HH-131, HH-141, HH-506, HH-541, HH-596.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Coverage, on-call and contact lists (DAT-33) | Needs outside confirmation | Often on paper or in one person's head. |
| Payroll, time and employee records (DAT-10) | Needs outside confirmation | Most payroll products can export. Contents differ. |
| Sign-in and access records (DAT-46) | Inferred | Most agencies have a sign-in system, and its logs belong to them. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |

**3. Integrations.** The schedule (INT-19), payroll and staff records (INT-34), and the staff directory and sign-in (INT-45).

**4. Permissions.** The next person has to be allowed to see it, and says yes before it's theirs.

**5. Data contracts.** Takes in everything one person had open. Gives out a short handoff for each thing, and its new owner.

**6. Processing logic**

1. Notice the change: off shift, on leave, moved or gone.
2. List every thread, promise, job and alarm that was hers.
3. Pull out what can't wait until morning.
4. Find who's on, allowed and has room.
5. Write the short version: who, what's going on, what was promised, what's next, what to watch for.
6. Ask them to take it, and to say back anything that could hurt someone.
7. Keep the first person on it until the next one says yes.
8. Tell the patient who has her now, if she'd notice.
9. Close the old person's access when they leave for good.

**7. Dependencies.** Has to exist first: Escalation and acceptance (CAP-31); One record of every conversation (CAP-80). Works alongside: Checking someone can take it (CAP-20); Talking inside the agency (CAP-86); Knowing who's really there to answer (CAP-91). From outside: payroll, timekeeping and human resources records (DEP18); current coverage, on-call and contact lists at each agency (DEP35). Build layer 9 of 10.

**8. Validation.** A simulated year of shift changes, leaves and resignations. Nothing may sit without a name past the hour it moved.

**9. Decision boundaries.** FAITH may: prepare the handoff, offer it and remind. FAITH never does this: move a protected concern this way, give someone work they haven't taken, or lose the first person's notes.

**10. Failure conditions.** She resigns on Friday, payroll knows Friday and FAITH finds out Monday. What only she knew goes out the door with her.

**11. User experience.** Evening handoff from Dana, 3 open. Mary: dizzy since Tuesday's new pill. Doctor's office called at 3, no answer yet. Needs a call back by 7.

**12. Exceptions.** A nurse let go on the spot, a death, two branches merging, and a nurse who's handing over to herself tomorrow.

**13. Monitoring.** Promises kept on time (WM-126), and pending handoffs past deadline (M19.10).

**14. Security.** Access closes the same hour someone leaves, everywhere FAITH is.

**15. Auditability.** What was handed over, by whom, who took it and what they said back.

**16. Recovery.** Give it back to whoever had it last if they're still on, and to their supervisor if they aren't.

**17. Acceptance tests.** The tests for HH-572 in registers/REQUIREMENTS.csv, and this one: End a nurse's job at noon with 22 patients, nine promises and three open conversations. By 12:05 she can't sign in, and every one of them has someone who said yes or a supervisor's name on it.

## What it needs to see

| | |
|---|---|
| The least it can work with | On-call lists (DAT-33); FAITH's own records (DAT-38) |
| What full strength takes | Payroll and staff records (DAT-10); visit notes (DAT-12); sign-in records (DAT-46) |
| Other places to look | The person leaving, and their supervisor. |
| How late is too late | The hour someone goes off. |
| How the information gets checked | The next person says it back. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Visit notes in part, and a day old. |
| Late information | Degraded | Visit notes two days late. |
| A copy of the chart's database | Partly supported | Visit notes a few hours behind. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | Visit notes three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The clinical manager, ahead of time. |
| What has to stay true | The schedule and staff list change when the job does. |
| When a person steps in | Says yes before it's theirs. |
| When it's cut back or stopped | A handoff goes to somebody who isn't there. |
| What happens to unfinished work | It goes to the supervisor by name. |
| Who can change, take back or restore it | The clinical manager. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every kind of change of hands. |
| A real agency | What was only ever in her head. |
| Access someone has to grant | The schedule, and staff records. |
| Independent validation | Nurses rating real handoffs. |
| A licensed or qualified professional | Counsel on access after someone leaves. |

## Where it stands

- Open decisions: O11, O36, O64. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: The schedule, and staff records.
- Actions it would carry out, none approved: ACT-85.
- Earlier work it carries: Ed4-H02, Ed4-WCASE, CTO-W08.
- Built, simulated or approved: no.
