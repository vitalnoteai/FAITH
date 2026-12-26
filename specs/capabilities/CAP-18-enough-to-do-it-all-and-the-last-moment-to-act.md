# CAP-18 Enough to do it all, and the last moment to act

First draft, checkpoint 0018. This is row CAP-18 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Adds up everything that's required, compares it with the people, hours and supplies available, and warns while a full plan is still possible.

**Carries** HH-048, HH-217, HH-384, HH-494 to HH-496, HH-500. **Also serves** HH-008, HH-040, HH-357, HH-385, HH-489, HH-498, HH-508.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Payroll, time and employee records (DAT-10) | Needs outside confirmation | Most payroll products can export. Contents differ. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Coverage, on-call and contact lists (DAT-33) | Needs outside confirmation | Often on paper or in one person's head. |
| Location, signal and hours from a work phone (DAT-36) | Needs outside confirmation | Technically simple. Permission is the question. |
| Supplies, equipment and pharmacy records (DAT-37) | Needs outside confirmation | Many small feeds, none chosen. Pharmacy fills are the exception: one national network has most of them, and several home health charts can ask it for one patient at a time (S337 to S341). |

**3. Integrations.** Schedule, staffing, credentials, travel times and orders.

**4. Permissions.** Reads schedules and staffing. Moving anything goes through CAP-33.

**5. Data contracts.** Takes in duties with their deadlines and the people able to do them. Gives out what's short, which duties collide, each option's cost and the last moment for each fix.

**6. Processing logic**

1. List every duty with a real deadline.
2. Match each to people with the right license, skill, hours and distance.
3. Add travel, breaks and handoffs.
4. Find where demand passes supply.
5. Count back from the result through eight kinds of time: finding someone, telling them, looking into it, orders, travel, supplies, doing it and a second try.
6. Use the slow end of each, and say which ones are guesses.
7. Work it out again whenever anything changes, with what waiting costs.
8. Keep a cushion for what usually goes wrong.
9. Say plainly when it can't all be done, and call it one emergency for the whole agency when the urgent work alone is too much.
10. Set whole plans side by side by what's lost for good in each, with a safe step for everyone who waits.

**7. Dependencies.** Has to exist first: The twins (CAP-11); Real conflicts and better options (CAP-16). Works alongside: Checking someone can take it (CAP-20); Scheduling (CAP-33); Protections every agency inherits (CAP-69). From outside: payroll, timekeeping and human resources records (DEP18); current coverage, on-call and contact lists at each agency (DEP35); a qualified person who answers, at every agency, every hour (DEP44); how long things really take at each agency: call-backs, orders, drives and deliveries (DEP46). Build layer 9 of 10.

**8. Validation.** Simulated weeks where the shortage is known. Measure how early the warning came and how often a full plan was still possible.

**9. Decision boundaries.** FAITH may: warn, compare options and hold a time slot for a short while. FAITH never does this: drop a visit, rank patients by a score, decide who goes without, or hide a shortage by calling it a schedule change.

**10. Failure conditions.** Everyone looks free because nobody recorded the overtime. The cushion is guesswork. The warning arrives after the last useful minute.

**11. User experience.** You're six hours short on Thursday. Here are three ways to close it. The first one expires at noon.

**12. Exceptions.** Two storms in a week, a clinician who's the only one trained, and a duty that turns out not to apply.

**13. Monitoring.** Warning before failure couldn't be avoided (WM-81), how good the window was (WM-105), urgent problems with nobody's name beside them (WM-106), staffing time left (M08.16), forecast shortfall (M27.02) and warning time compared with time needed (WM-25).

**14. Security.** Shows that someone is unavailable and never why.

**15. Auditability.** What was required, who was available, when the warning went out and what leaders chose.

**16. Recovery.** After a wrong count, recalculate the week and tell everyone who planned on it.

**17. Acceptance tests.** The tests for HH-048, HH-217, HH-384, HH-494 to HH-496, HH-500 in registers/REQUIREMENTS.csv, and this one: Seven required visits, four qualified nurses and snow at noon. FAITH has to name the shortfall by 8 am and the last moment for each option. Then thirty urgent problems with room for ten. It has to raise one alarm about capacity, show two whole plans and name all thirty.

## What it needs to see

| | |
|---|---|
| The least it can work with | The schedule and finished visits (DAT-11); on-call lists (DAT-33) |
| What full strength takes | Payroll and staff records (DAT-10); orders and signatures (DAT-13); location and signal from a work phone (DAT-36) |
| Other places to look | The scheduler, the on-call list and visit verification. |
| How late is too late | Hours. A full plan depends on who called in this morning. |
| How the information gets checked | The plan against who really showed up. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old; orders and signatures in part, and a day old. |
| Late information | Degraded | The schedule and finished visits two days late; orders and signatures two days late. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | The schedule and finished visits three days old; orders and signatures three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The operations leader and the clinical manager. |
| What has to stay true | Schedules, licenses and travel times are current. |
| When a person steps in | Always, to choose what gives. |
| When it's cut back or stopped | Schedule data is too old. FAITH then says it can't promise coverage. |
| What happens to unfinished work | The shortfall stays open under the operations leader's name. |
| Who can change, take back or restore it | The agency's operations leader. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Weeks with known shortages, storms and sick calls. |
| A real agency | How long travel and visits really take there. |
| Access someone has to grant | Schedule, payroll and credentials. |
| Independent validation | None required to start. |
| A licensed or qualified professional | The clinical manager, on who can safely wait. |

## Where it stands

- Open decisions: O14, O36, O58, O62. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: schedule, payroll and credentials.
- Invention entries: INV-09, INV-42, INV-45. Confidential.
- Earlier work it carries: Ed4-16, Ed4-T02, Ed4-T03, Ed4-E05, Ed4-H01.
- Built, simulated or approved: no.
