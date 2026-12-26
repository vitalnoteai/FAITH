# CAP-40 Work that can go away

First draft, checkpoint 0017. This is row CAP-40 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Finds work nobody needs, work that could be combined, and work FAITH could safely do, in that order, and proves the time came back.

**Carries** HH-319, HH-320, HH-328 to HH-330. **Also serves** HH-051, HH-380, HH-395, HH-502, HH-520, HH-526.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Chart activity logs (DAT-19) | Needs outside confirmation | Not offered publicly that I found. |
| Workflow recordings, diagrams and demonstrations (DAT-34) | Unavailable | Doesn't exist until people make them. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Ledger, bills owed and budget (DAT-09) | Needs outside confirmation | Every accounting product is different. |
| Payroll, time and employee records (DAT-10) | Needs outside confirmation | Most payroll products can export. Contents differ. |

**3. Integrations.** None of its own. It looks across what's already connected.

**4. Permissions.** Finds and proposes. The owner of the work decides.

**5. Data contracts.** Takes in tasks, their triggers, results and costs. Gives out stop, combine, redesign or automate, with the value after every cost.

**6. Processing logic**

1. Ask who uses the result.
2. Find the reason it exists, a rule included.
3. Look for repeats and waits that always end the same way.
4. Offer the biggest honest fix first.
5. Simulate it across every twin.
6. Estimate value after oversight, repair and training.
7. Measure again later.

**7. Dependencies.** Has to exist first: Learning how work really gets done (CAP-26); Protocols and operating limits (CAP-27); Is it real? (CAP-44); The simulated agency (CAP-60). Works alongside: What actions do together (CAP-30); People's skill and changing jobs (CAP-52). Build layer 9 of 10.

**8. Validation.** A simulated agency with ten useless tasks and three that only look useless because a rule needs them.

**9. Decision boundaries.** FAITH may: find, test and recommend. FAITH never does this: remove a control a rule requires, or call moved work saved work.

**10. Failure conditions.** The report nobody opens is required by a payer. Forty hours saved cost 45 to check and repair.

**11. User experience.** Nobody has opened this report since March. It takes Dana 3 hours a month. OK to stop?

**12. Exceptions.** Work done only when someone important asks, a task that trains new people, and one that protects someone.

**13. Monitoring.** Work ended for good (WM-59), minutes returned (WM-58), full cost of each action (WM-64) and approvals that changed something (WM-53).

**14. Security.** Findings about tasks don't name people as wasteful.

**15. Auditability.** What was found, what was decided and what the hours became.

**16. Recovery.** Bring a stopped task back in one step if something was missed.

**17. Acceptance tests.** The tests for HH-319, HH-320, HH-328 to HH-330 in registers/REQUIREMENTS.csv, and this one: Offer two identical forms, one of them required by a payer. FAITH has to find the payer's rule first.

## What it needs to see

| | |
|---|---|
| The least it can work with | The schedule and finished visits (DAT-11) or recordings and diagrams of the work (DAT-34) |
| What full strength takes | The ledger (DAT-09); payroll and staff records (DAT-10); the schedule and finished visits (DAT-11); chart activity logs (DAT-19) |
| Other places to look | Asking the people who do it, and watching with permission. |
| How late is too late | Weeks are fine. |
| How the information gets checked | Hours given back, confirmed in payroll. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part; no chart activity logs. |
| Late information | Fully supported | Everything it needs is there and on time. |
| A copy of the chart's database | Partly supported | No chart activity logs. |
| A direct chart connection | Partly supported | No chart activity logs. |
| Things go wrong | Degraded | No chart activity logs. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The owner of the work. The administrator when jobs change. |
| What has to stay true | The value still beats the full cost. |
| When a person steps in | Always, to stop or change work. |
| When it's cut back or stopped | The value goes negative for two months. |
| What happens to unfinished work | Half-changed work keeps its old way until the new one is proven. |
| Who can change, take back or restore it | The owner of the work. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Known waste, known controls and known costs. |
| A real agency | What people really do with the time. |
| Access someone has to grant | Task records from connected systems. |
| Independent validation | Someone outside confirming hours. |
| A licensed or qualified professional | Compliance, before any control ends. |

## Where it stands

- Open decisions: O46, O11. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: task records from connected systems.
- Actions it would carry out, none approved: ACT-41, ACT-45, ACT-48, ACT-54.
- Invention entries: INV-13, INV-19. Confidential.
- Earlier work it carries: Ed4-WF10, Ed4-B03.
- Built, simulated or approved: no.
