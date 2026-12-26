# CAP-24 Questions, challenges and the quiet list

First draft, checkpoint 0016. This is row CAP-24 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Lets anyone ask why they're seeing something, check the evidence, say it's wrong, and open findings FAITH decided not to push.

**Carries** HH-084, HH-363. **Also serves** HH-074, HH-077, HH-207, HH-493, HH-501, HH-513.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| What staff, patients and families report to FAITH (DAT-35) | Unavailable | Doesn't exist until people use FAITH. |

**3. Integrations.** Available on every FAITH screen and in the embed.

**4. Permissions.** Everyone can challenge what they're allowed to see. The quiet list shows each person only their own area.

**5. Data contracts.** Takes in a question or a challenge. Gives out an answer with evidence, a review with its result, and a list of quiet findings with why each one stayed quiet.

**6. Processing logic**

1. Show the evidence and the reasoning.
2. Take the challenge in the person's own words.
3. Check whether the new fact changes the answer.
4. Have a different part of FAITH review it.
5. Say what changed or why it didn't.
6. Fix the same mistake everywhere else it happened.

**7. Dependencies.** Has to exist first: Evidence and protected history (CAP-03); Checking the evidence (CAP-04); Displays and gauges (CAP-22). Works alongside: Independent checks (CAP-50). Build layer 9 of 10.

**8. Validation.** Send 100 challenges, half right and half wrong. Count how many right ones changed the answer and how many wrong ones didn't.

**9. Decision boundaries.** FAITH may: answer, reconsider and correct its own finding. FAITH never does this: argue, punish someone for asking, or change an answer because the person outranks someone.

**10. Failure conditions.** People stop bothering because nothing happens. The review repeats the first answer. Someone learns too much from the quiet list.

**11. User experience.** Why am I seeing this? This is wrong. What else is there? Three buttons, always in the same place.

**12. Exceptions.** A challenge with no evidence, one that would expose a source, and one that's really a report of harm.

**13. Monitoring.** Disputed findings that changed (WM-33), time to an answer and how often the quiet list gets opened.

**14. Security.** The name of whoever challenged stays out of view unless they say otherwise.

**15. Auditability.** The question, the evidence shown, the review and the outcome.

**16. Recovery.** Reopen every earlier challenge that turned on the same mistake.

**17. Acceptance tests.** The tests for HH-084, HH-363 in registers/REQUIREMENTS.csv, and this one: A nurse says the wound is on the other foot. FAITH has to check the source, fix its record and find where else it used the wrong foot.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | What people tell FAITH (DAT-35) |
| Other places to look | The person who raised it, and the original record. |
| How late is too late | A challenge gets a first answer the same day. |
| How the information gets checked | Someone who had no part in the first answer. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Always on. The agency can't remove the button. |
| What has to stay true | Someone other than the first reviewer looks at each challenge. |
| When a person steps in | The challenge turns on clinical truth, or someone reports harm. |
| When it's cut back or stopped | It never stops. If FAITH's part is down, challenges go to a person. |
| What happens to unfinished work | Each challenge shows who has it and when an answer is due. |
| Who can change, take back or restore it | Vitalnote. The agency chooses who reviews. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Right and wrong challenges with known answers. |
| A real agency | Whether staff really use it. |
| Access someone has to grant | None beyond FAITH's own screens. |
| Independent validation | A sample of closed challenges, checked blind. |
| A licensed or qualified professional | Clinicians on clinical disputes. |

## Where it stands

- Open decisions: O12, O56. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: None beyond FAITH's own screens.
- Earlier work it carries: Ed4-F02.
- Built, simulated or approved: no.
