# CAP-51 Cutting back, downtime and recovery

First draft, checkpoint 0018. This is row CAP-51 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Notices when FAITH or something it needs isn't safe, steps down no more than it has to, gets people working by hand, and proves recovery before anything comes back.

**Carries** HH-151, HH-337, HH-340, HH-341, HH-387 to HH-391, HH-459, HH-195. **Also serves** HH-323, HH-335, HH-395, HH-457, HH-458, HH-467, HH-500, HH-522.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Coverage, on-call and contact lists (DAT-33) | Needs outside confirmation | Often on paper or in one person's head. |
| Payroll, time and employee records (DAT-10) | Needs outside confirmation | Most payroll products can export. Contents differ. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Live chart connection, read and write (DAT-18) | Needs outside confirmation | Homecare Homebase offers it to certified partners by HL7 and FHIR. It works closely with SHP and now sells products that compete with FAITH. |
| Status pages, change notices and outage updates from connected systems (DAT-47) | Inferred | Vendors post them on their own terms and timing. WellSky did during its December 2026 outage. |

**3. Integrations.** Health checks on every connection, and a phone tree that doesn't need FAITH or the internet.

**4. Permissions.** FAITH can always step down. Restoring takes the same two keys.

**5. Data contracts.** Holds a map of what depends on what in both directions: what FAITH leans on, and what the agency leans on FAITH for. Also how long each job can wait, the manual way, two people who can do it and the last practice.

**6. Processing logic**

1. Notice trouble.
2. Stop at once if someone could be hurt.
3. Otherwise work out what stopping would cause, and who has the hours and the skill to cover it today.
4. Step down one piece.
5. Hand unfinished work to named people.
6. Keep a list of everything done by hand.
7. When phones or systems are down in an emergency, use the second way to reach staff and officials, and name every patient and employee nobody has reached.
8. Reconcile before restarting.
9. Prove it, get both keys, bring it back slowly.

**7. Dependencies.** Has to exist first: FAITH's own twin (CAP-12); Carrying out actions (CAP-29); Escalation and acceptance (CAP-31); Getting a capability approved (CAP-49). Works alongside: People's skill and changing jobs (CAP-52); Getting each message there (CAP-94). From outside: people at each agency with time to approve, take over and practice (DEP29); FAITH's own suppliers: hosting, AI models, texting, phone, fax, maps and drug information (DEP40). Build layer 10 of 10.

**8. Validation.** Eleven kinds of disruption at the worst hour of the week, some at once, with one of the two trained people away.

**9. Decision boundaries.** FAITH may: step down, stop itself, hand over work and prepare the restart. FAITH never does this: restart itself, stay on because stopping looks bad, or hide how much was missed.

**10. Failure conditions.** The backup list is inside the system that's down. The person who knew the manual way was let go. Paper records and the system disagree for weeks.

**11. User experience.** Signature requests stopped at 2:10. Forty-one are waiting. Here's the list, in the order that matters.

**12. Exceptions.** The phone company down at the same time as FAITH, an outage during a storm, two vendors down at once, and a slow failure nobody calls an outage. A vendor that's back up and still won't let FAITH sign in.

**13. Monitoring.** Time from trouble to stepping down (WM-56), recoveries proven (WM-57), critical jobs with a practiced manual way (WM-60) and manual capacity against need (WM-79).

**14. Security.** Emergency access is short, logged and reviewed (M11.15).

**15. Auditability.** What stopped, why, who took over and what was reconciled.

**16. Recovery.** This is the recovery path. After each use, what went wrong gets fixed in the plan.

**17. Acceptance tests.** The tests for HH-151, HH-337, HH-340, HH-341, HH-387 to HH-391, HH-459, HH-195 in registers/REQUIREMENTS.csv, and this one: Turn everything off for a day with no warning at an agency that cut two office jobs last spring. Every job with a clock has to get done, or FAITH has to have said months ago that it wouldn't.

## What it needs to see

| | |
|---|---|
| The least it can work with | On-call lists (DAT-33); FAITH's own records (DAT-38) |
| What full strength takes | Payroll and staff records (DAT-10); the schedule and finished visits (DAT-11); vendor notices (DAT-47) |
| Other places to look | Paper, the phone tree and the supervisor's own list. |
| How late is too late | Before the outage. The list has to be fresh when everything stops. |
| How the information gets checked | A practice day. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old. |
| Late information | Degraded | The schedule and finished visits two days late. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | The schedule and finished visits three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | People approve the safety policy ahead of time. |
| What has to stay true | The manual way was practiced within the time the agency set. |
| When a person steps in | To restart, and to choose what waits when hands are short. |
| When it's cut back or stopped | It works the other way around: this is what does the stopping. |
| What happens to unfinished work | Named people get a list sorted by harm and deadline. |
| Who can change, take back or restore it | The agency and Vitalnote, for the policy. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every failure and combination, at full size. |
| A real agency | How long people really take by hand. |
| Access someone has to grant | Outage notices from vendors. |
| Independent validation | A watched drill at the agency. |
| A licensed or qualified professional | None beyond the agency's own emergency plan. |

## Where it stands

- Open decisions: O46, O51. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: outage notices from vendors.
- Actions it would carry out, none approved: ACT-56, ACT-57.
- Invention entries: INV-16, INV-29. Confidential.
- Earlier work it carries: REQ-084, REQ-128, DOC-10, DOC-15, Ed4-P05, Ed4-V01, Ed4-V08, M12, M47.
- Built, simulated or approved: no.
