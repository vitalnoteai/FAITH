# CAP-30 What actions do together

First draft, checkpoint 0017. This is row CAP-30 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Watches what many approved actions add up to: how many, how fast, who gets them, what they compete for and whether anyone can absorb them.

**Carries** HH-327, HH-382. **Also serves** HH-012, HH-147, HH-488, HH-504, HH-527.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Fax, phone and text delivery records (DAT-21) | Inferred | They show a send. They don't show that the right person read it. |

**3. Integrations.** None of its own. It sits in front of CAP-29.

**4. Permissions.** Can slow, hold or stop a batch. It can't add actions.

**5. Data contracts.** Takes in planned and recent actions across every feature. Gives out a go, a pace or a hold, with the reason.

**6. Processing logic**

1. Count what's planned for each person, office, line and system.
2. Add what other parts of FAITH already sent.
3. Compare with what they can take.
4. Look for actions that undo or feed each other.
5. Watch for effects that arrive later.
6. Slow or stop before the limit.

**7. Dependencies.** Has to exist first: The matrix (CAP-13). Works alongside: Carrying out actions (CAP-29); Scheduling (CAP-33). Build layer 8 of 10.

**8. Validation.** 900 correct reminders due in the same minute. The clinic's line has to stay open and nothing urgent may wait behind them.

**9. Decision boundaries.** FAITH may: pace, group and hold. FAITH never does this: let a volume limit delay something urgent, or split a batch to get under a limit.

**10. Failure conditions.** Each feature counts only its own. A loop between two automations goes unseen. The pause itself causes a pileup.

**11. User experience.** Holding 610 reminders until 10 am because the clinic's fax line is full.

**12. Exceptions.** A shared fax line for three offices, a patient who's also an employee, and a storm day when normal limits don't fit.

**13. Monitoring.** Automated messages for each person (WM-62), duplicate delivery (M12.04) and work shifted to another role (M20.09).

**14. Security.** One customer's volume can't be seen or slowed by another's.

**15. Auditability.** What was held, for how long, why and what happened after.

**16. Recovery.** Stop everything of one kind in one step, then release it slowly.

**17. Acceptance tests.** The tests for HH-327, HH-382 in registers/REQUIREMENTS.csv, and this one: Three features text one patient on the same morning. She gets one message.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | The schedule and finished visits (DAT-11); fax, phone and text receipts (DAT-21) |
| Other places to look | The messaging company's own counts. |
| How late is too late | Minutes. Volume builds quickly. |
| How the information gets checked | FAITH's count against the other side's. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old. |
| Late information | Degraded | The schedule and finished visits two days late. |
| A copy of the chart's database | Partly supported | The schedule and finished visits a few hours behind. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | The schedule and finished visits three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The agency's operations leader sets the limits. Vitalnote sets the ceiling. |
| What has to stay true | Limits match what offices and patients say they can take. |
| When a person steps in | A hold would make something late, or a loop appears. |
| When it's cut back or stopped | Counts can't be trusted. Batches then wait for a person. |
| What happens to unfinished work | Held items go out in order of need when the hold ends. |
| Who can change, take back or restore it | The operations leader. Vitalnote for the ceiling. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Floods, loops and shared lines at full scale. |
| A real agency | What real clinics and patients can absorb. |
| Access someone has to grant | Delivery records from messaging vendors. |
| Independent validation | None required to start. |
| A licensed or qualified professional | Counsel on message limits. |

## Where it stands

- Open decisions: O11. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: delivery records from messaging vendors.
- Invention entries: INV-18. Confidential.
- Earlier work it carries: REQ-144.
- Built, simulated or approved: no.
