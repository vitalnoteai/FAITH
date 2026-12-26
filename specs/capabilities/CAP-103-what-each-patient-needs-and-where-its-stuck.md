# CAP-103 What each patient needs, and where it's stuck

First draft, checkpoint 0023. This is row CAP-103 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Keeps one list for each patient of everything needed, by when and from whom, and adds all the lists up to show the agency where work gets stuck.

**Carries** HH-662 to HH-667. **Also serves** HH-028, HH-069, HH-070, HH-073, HH-362, HH-384.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Payroll, time and employee records (DAT-10) | Needs outside confirmation | Most payroll products can export. Contents differ. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Referral packets and outside records (DAT-15) | Needs outside confirmation | Arrive by fax, portal or message. The agency can forward its own copies. |
| Hospital admission, discharge and transfer notices (DAT-16) | Needs outside confirmation | Hospitals have to make a reasonable effort to send them. Each agency has to be set up to receive them. Networks that joined CMS's framework agreed to send hospital and emergency notices too. |
| Prior authorizations and payer decisions (DAT-22) | Needs outside confirmation | Electronic routes start for many plans on January 1, 2027. Original Medicare isn't included. Others still use portals and fax. |
| Policies, organization chart, delegated authority and ownership (DAT-32) | Inferred | Required by rule in some form. Quality varies. |

**3. Integrations.** Everything FAITH already reads.

**4. Permissions.** A patient's team sees who has each piece of work. A pattern about a person follows the order in answer 1 (D118). Leaders above see the step, the branch and the count.

**5. Data contracts.** Takes in every rule, order and goal that applies. Gives out six things on each line, and five ways to add them up.

**6. Processing logic**

1. List what applies to this patient today.
2. Give each line its why, its deadline, its owner, what's in the way and what closes it.
3. Mark a source that hasn't been checked.
4. Redraw when anything changes.
5. Add up late and open lines by branch, step, discipline, office and holder.
6. Set each count against the number of patients.
7. Keep apart who has it, where it began and what's in the way.
8. Offer one action, and count again on its date.
9. Lock what success means at the start, and hold the result until day 31.

**7. Dependencies.** Has to exist first: The four voices (CAP-101); Every visit and every skilled need (CAP-102). Works alongside: The matrix (CAP-13); Displays and gauges (CAP-22); Purpose, five levels and potential (CAP-41); Accountability (CAP-46); The visit board, and whether tomorrow's ready (CAP-85). From outside: each agency's acceptance policy, escalation policy, organization chart, delegated authority, ownership and conflict of interest disclosures (DEP14). Build layer 8 of 10.

**8. Validation.** One branch counted by hand on five days, and a planted pattern in North.

**9. Decision boundaries.** FAITH may: list, add up and offer one action. FAITH never does this: show an empty list when it can't tell, rank staff or put a name on a leader's screen before its time.

**10. Failure conditions.** The big branch looks bad for being big. The person holding a late item gets blamed for where it started.

**11. User experience.** North learns about hospital discharges two days late, mostly from one hospital. Ask to be added to its notices. Intake lead, by Friday.

**12. Exceptions.** A manager covering two teams, small numbers, and a pattern about the leader who's looking.

**13. Monitoring.** Lines late, lines that said can't tell, and actions that worked.

**14. Security.** Names follow the job and the clock.

**15. Auditability.** Who saw a pattern, when, and what the person answered.

**16. Recovery.** Show any day's list as it was.

**17. Acceptance tests.** The tests for HH-662 to HH-667 in registers/REQUIREMENTS.csv, and this one: Make one nurse late four times. She sees it first, her manager sees it 2 business days later, and the leader never sees her name.

## What it needs to see

| | |
|---|---|
| The least it can work with | The schedule and finished visits (DAT-11); orders and signatures (DAT-13) |
| What full strength takes | Payroll and staff records (DAT-10); visit notes (DAT-12); referral packets and outside records (DAT-15); hospital notices (DAT-16); authorizations and payer decisions (DAT-22); policies and the organization chart (DAT-32) |
| Other places to look | The person who has the work. |
| How late is too late | Before the line's own deadline. |
| How the information gets checked | One branch counted by hand. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old; orders and signatures in part, and a day old; visit notes in part, and a day old. |
| Late information | Degraded | The schedule and finished visits two days late; orders and signatures two days late; visit notes two days late. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | The schedule and finished visits three days old; orders and signatures three days old; visit notes three days old; no hospital notices; authorizations and payer decisions three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The administrator. |
| What has to stay true | The organization's seats and the people in them are current. |
| When a person steps in | The person a pattern is about disagrees with it. |
| When it's cut back or stopped | A name reaches someone out of turn. |
| What happens to unfinished work | Each patient's list prints with owners. |
| Who can change, take back or restore it | The administrator, with the clinical lead. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | 360 patients on service at once in four branches, with a branch that has a known cause. |
| A real agency | Whether late work really falls. |
| Access someone has to grant | The agency's seats and policies. |
| Independent validation | An outside reviewer checks the fairness rule. |
| A licensed or qualified professional | Employment counsel on the pattern rule. |

## Where it stands

- Open decisions: O12, O25, O32. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: The agency's seats and policies.
- Invention entries: INV-01. Confidential.
- Built, simulated or approved: no.
