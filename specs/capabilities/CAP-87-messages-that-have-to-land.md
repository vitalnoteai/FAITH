# CAP-87 Messages that have to land

First draft, checkpoint 0018. This is row CAP-87 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Follows an important message past sent and seen, until people are doing what it asked or someone knows why they aren't.

**Carries** HH-570. **Also serves** HH-324, HH-505, HH-569, HH-596.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Payroll, time and employee records (DAT-10) | Needs outside confirmation | Most payroll products can export. Contents differ. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Training, skill check and credential records (DAT-45) | Needs outside confirmation | Many training products offer exports or interfaces. None has been checked for this. |

**3. Integrations.** FAITH's own app, email and phones (INT-47), training records (INT-44), and whatever shows the new thing being done.

**4. Permissions.** It goes to the sender's own people. Each person sees where they stand first, then their supervisor.

**5. Data contracts.** Takes in the message, who it's for, what it asks and by when. Gives out who has it, who understood, who asked something, who's doing it and whether anything changed.

**6. Processing logic**

1. Ask the sender three things: who has to know, what they should do differently and how you'd see it.
2. Build the list from today's staff, with people on leave and new hires included.
3. Send it the way each person will see it, in paid time.
4. Ask for it back in their own words when a mistake would hurt someone.
5. Collect questions and answer them for everyone.
6. Turn it into jobs with names.
7. Look at the work itself to see who's doing it.
8. Go back to the ones who aren't and ask what's in the way.
9. Show how many do it now beside how many tapped ok.

**7. Dependencies.** Has to exist first: Talking inside the agency (CAP-86). Works alongside: Learning how work really gets done (CAP-26); People's skill and changing jobs (CAP-52). From outside: payroll, timekeeping and human resources records (DEP18). Build layer 10 of 10.

**8. Validation.** Send twenty simulated notices, half of them badly written. FAITH has to show which ones changed nothing, and why.

**9. Decision boundaries.** FAITH may: send, remind, ask, and look at the work. FAITH never does this: count a tap as understanding, or call someone careless when the message was the problem.

**10. Failure conditions.** 140 people tap ok and nothing changes. The one who was on leave makes the mistake.

**11. User experience.** New rule for wound photos: 138 of 140 have it, 131 said it back, 96 are doing it. The usual reason: the photo won't load on older tablets.

**12. Exceptions.** Someone on leave, contract staff, a rule that changes again next week, and a message that turns out to be wrong.

**13. Monitoring.** Messages that landed, against messages that got a tap (WM-136).

**14. Security.** A notice about one person never goes to a group.

**15. Auditability.** The words, the list, each person's answer and the work afterward.

**16. Recovery.** Send the correction to everyone who got the first one, and check who already acted on it.

**17. Acceptance tests.** The tests for HH-570 in registers/REQUIREMENTS.csv, and this one: Announce a rule to 140 simulated people in three branches. Two weeks later FAITH says who's doing it, and a reviewer reading the notes agrees.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | Payroll and staff records (DAT-10); visit notes (DAT-12); training and skill records (DAT-45) |
| Other places to look | Supervisors, and a look at the work. |
| How late is too late | Before the rule takes effect. |
| How the information gets checked | A reviewer reads the notes themselves. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Visit notes in part. |
| Late information | Fully supported | Everything it needs is there and on time. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Fully supported | Everything it needs is there and on time. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The leader who sends it. |
| What has to stay true | There's a way to see the new thing being done. |
| When a person steps in | Answers the questions, and talks with anyone who isn't doing it. |
| When it's cut back or stopped | It gets used to keep score on people. |
| What happens to unfinished work | Supervisors finish by hand from the list. |
| Who can change, take back or restore it | The sender. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | People who tap without reading, and people who read it and disagree. |
| A real agency | What really changes a habit. |
| Access someone has to grant | Training and staff records. |
| Independent validation | Someone outside the branch checking the work. |
| A licensed or qualified professional | Counsel, when a notice changes someone's terms of work. |

## Where it stands

- Open decisions: O12, O36. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: training and staff records.
- Actions it would carry out, none approved: ACT-82.
- Built, simulated or approved: no.
