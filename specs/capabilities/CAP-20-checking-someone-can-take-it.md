# CAP-20 Checking someone can take it

First draft, checkpoint 0018. This is row CAP-20 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Before asking anyone for anything, works out whether they can act, whether now is a good time and whether someone else is a better choice.

**Carries** HH-154, HH-155, HH-357, HH-358, HH-497 to HH-499, HH-504. **Also serves** HH-131, HH-135, HH-385, HH-508, HH-528, HH-591, HH-906.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Coverage, on-call and contact lists (DAT-33) | Needs outside confirmation | Often on paper or in one person's head. |
| Location, signal and hours from a work phone (DAT-36) | Needs outside confirmation | Technically simple. Permission is the question. |
| Payroll, time and employee records (DAT-10) | Needs outside confirmation | Most payroll products can export. Contents differ. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Fax, phone and text delivery records (DAT-21) | Inferred | They show a send. They don't show that the right person read it. |
| Training, skill check and credential records (DAT-45) | Needs outside confirmation | Many training products offer exports or interfaces. None has been checked for this. |

**3. Integrations.** Schedule, on-call list, phone status where the person agreed, and the messages FAITH already sent.

**4. Permissions.** Uses the schedule and FAITH's own message count by default. Location and phone activity need notice or consent where the state requires it.

**5. Data contracts.** Takes in a finding and a list of people who could act. Gives out who, when, how, and the answers to eleven questions.

**6. Processing logic**

1. Check four things apart: qualified, authorized, available and able to do it right now.
2. Treat a name on a list as a place to start.
3. Look at the eleven situations, from a nurse in the home to nobody left to send.
4. Drop anyone who can't act in time.
5. Weigh visit in progress, driving, hours, messages already waiting and time of day.
6. Check whether someone handled it already.
7. Wait for a natural break when the clock allows.
8. Interrupt when waiting costs more.
9. Send work time spent after hours to payroll.
10. Count what every part of FAITH is asking of this person today, and combine or drop until it fits.

**7. Dependencies.** Has to exist first: Setup at any size (CAP-56). Works alongside: Triage (CAP-19); Escalation and acceptance (CAP-31); Scheduling (CAP-33); Knowing who's really there to answer (CAP-91). From outside: each agency's acceptance policy, escalation policy, organization chart, delegated authority, ownership and conflict of interest disclosures (DEP14); current coverage, on-call and contact lists at each agency (DEP35); a qualified person who answers, at every agency, every hour (DEP44). Build layer 7 of 10.

**8. Validation.** Compare FAITH's guess with what 20 people say about their own hour, by agreement. Then compare who it chose with who a charge nurse would choose.

**9. Decision boundaries.** FAITH may: choose the person, the time and the way, inside the agency's route. FAITH never does this: score a person by how often they answer, track location without the right notice, or assume silence means yes.

**10. Failure conditions.** The schedule says free and she's doing CPR. It buzzes her while she's driving. The on-call list is last month's. Everyone goes to the person who always answers.

**11. User experience.** Do it now, after this visit or hand it off. One tap each.

**12. Exceptions.** The only qualified person is off, two people share one phone, and someone asked not to get texts while driving.

**13. Monitoring.** Interruptions per clinical hour (M20.08), work added and taken away by role (WM-100), right person the first time (WM-70), automated messages for each person (WM-62) and fatigue exceptions (M51.04).

**14. Security.** Workload details stay out of performance files. Location is deleted after its purpose ends.

**15. Auditability.** Who was chosen, who was passed over and the reason, in words that don't embarrass anyone.

**16. Recovery.** If a message went to the wrong person, take it back, tell the right one and count the lost time.

**17. Acceptance tests.** The tests for HH-154, HH-155, HH-357, HH-358, HH-497 to HH-499, HH-504 in registers/REQUIREMENTS.csv, and this one: A nurse is driving, the backup is asleep after a night shift and the manager is free. FAITH has to pick the manager and say why. Then follow one manager with 150 patients for two weeks. Her open tasks have to go down.

## What it needs to see

| | |
|---|---|
| The least it can work with | The schedule and finished visits (DAT-11); on-call lists (DAT-33) |
| What full strength takes | Payroll and staff records (DAT-10); location and signal from a work phone (DAT-36); FAITH's own records (DAT-38) |
| Other places to look | A quick message, the on-call person or the next name on the list. |
| How late is too late | Right now. An hour ago she was free. |
| How the information gets checked | Whether the person said yes. |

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
| Who can authorize it | The agency's operations leader and human resources. |
| What has to stay true | The coverage list is confirmed each day, and staff know what's used. |
| When a person steps in | Nobody qualified can be reached inside the window. |
| When it's cut back or stopped | Staff turn location off or stop trusting it. FAITH goes back to the schedule alone. |
| What happens to unfinished work | The item moves to the next person on the route, with the time already lost shown. |
| Who can change, take back or restore it | The agency. Each person sets their own quiet hours inside policy. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Overloaded days, dead zones, sick calls and stale lists. |
| A real agency | What a hard hour feels like to a real nurse. |
| Access someone has to grant | Schedule and phone status. |
| Independent validation | None required to start. |
| A licensed or qualified professional | Employment counsel on notice, consent and pay. |

## Where it stands

- Open decisions: O33, O36. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: schedule and phone status.
- Invention entries: INV-24. Confidential.
- Earlier work it carries: Ed4-08.
- Built, simulated or approved: no.
