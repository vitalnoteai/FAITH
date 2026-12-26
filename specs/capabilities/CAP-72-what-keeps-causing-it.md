# CAP-72 What keeps causing it

First draft, checkpoint 0016. This is row CAP-72 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Looks at every problem of one kind together, finds what they share and what they cost, and offers changes that would stop them from happening.

**Carries** HH-502, HH-520. **Also serves** HH-041, HH-055, HH-085, HH-096, HH-319, HH-350, HH-355, HH-507.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |
| Payroll, time and employee records (DAT-10) | Needs outside confirmation | Most payroll products can export. Contents differ. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Hospital admission, discharge and transfer notices (DAT-16) | Needs outside confirmation | Hospitals have to make a reasonable effort to send them. Each agency has to be set up to receive them. Networks that joined CMS's framework agreed to send hospital and emergency notices too. |
| Workflow recordings, diagrams and demonstrations (DAT-34) | Unavailable | Doesn't exist until people make them. |

**3. Integrations.** None of its own. It works on what FAITH already holds, handled problems included.

**4. Permissions.** Reads across an agency. A change to how people work goes to whoever owns that process.

**5. Data contracts.** Takes in every problem of a kind, open and closed. Gives out a cause, the problems it explains, the ones it doesn't, the harm, the cost and changes in order of strength (REC-16).

**6. Processing logic**

1. Gather the whole group, the handled ones too.
2. Compare them with ones that looked the same and went fine.
3. Look for what they share: a step, a form, a place, a time, a supplier, a shortage.
4. Add up what they cost in time, money and harm.
5. Leave out the ones it doesn't explain.
6. List changes, the ones that remove the cause first.
7. Try one, and watch whether the problem stays gone.

**7. Dependencies.** Has to exist first: The matrix (CAP-13); Projections and simulation (CAP-17). Works alongside: Triage (CAP-19); Discovery (CAP-43); Is it real? (CAP-44). From outside: qualified clinical, coding, compliance and statistics reviewers (DEP11). Build layer 8 of 10.

**8. Validation.** Plant a real cause behind some problems and chance behind the rest. FAITH has to find the one and leave the other alone.

**9. Decision boundaries.** FAITH may: group, compare, estimate and suggest. FAITH never does this: name a person as the cause because their name keeps showing up, call a pattern proved before a change proves it, or offer a reminder when something stronger would work.

**10. Failure conditions.** The cause sits in another company. Everyone fixes it on the spot so nobody reports it. The fix moves the problem to the night shift.

**11. User experience.** 31 of these 47 started the same way: two pharmacies, one discharge packet. Here's what would stop it.

**12. Exceptions.** Too few to judge, a cause nobody at the agency controls, and a process that belongs to a hospital.

**13. Monitoring.** Problems that stopped happening (WM-103), work ended for good (WM-59) and human attention for each problem solved (WM-71).

**14. Security.** Groups small enough to point at one person go only to someone who may see that.

**15. Auditability.** What was grouped, what was left out, what was tried and what happened.

**16. Recovery.** When a cause turns out wrong, take back the change and tell whoever acted on it.

**17. Acceptance tests.** The tests for HH-502, HH-520 in registers/REQUIREMENTS.csv, and this one: Forty-seven medicine problems, all handled, and the count grows every month. FAITH has to say that handling isn't solving, name the shared cause and offer something stronger than training.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | Assessments (DAT-01) or claims as sent (DAT-04); payroll and staff records (DAT-10); the schedule and finished visits (DAT-11); visit notes (DAT-12); hospital notices (DAT-16) |
| Other places to look | The people who do the work, and the hospital, payer or pharmacy where it starts. |
| How late is too late | Weeks. Long enough to see it come back. |
| How the information gets checked | A change gets tried, and the problem has to stay gone. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part; visit notes in part. |
| Late information | Fully supported | Everything it needs is there and on time. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | No hospital notices. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The owner of the process that has to change. |
| What has to stay true | The problems really are the same kind, and FAITH could see them equally well (HH-475). |
| When a person steps in | Before any process changes, and whenever a cause points at people. |
| When it's cut back or stopped | The change does harm or moves the problem somewhere else. |
| What happens to unfinished work | The cause stays on the owner's list with its cost until someone decides. |
| Who can change, take back or restore it | The owner of the process, with the quality lead. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Planted causes, look-alikes and fixes that move trouble around. |
| A real agency | Why it really happens at a real agency. |
| Access someone has to grant | Months of handled work, notes and staff time. |
| Independent validation | Someone outside the process who checks the cause. |
| A licensed or qualified professional | The quality lead, and counsel when it touches another company. |

## Where it stands

- Open decisions: O38, O46. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: months of handled work, notes and staff time.
- Invention entries: INV-46. Confidential.
- Earlier work it carries: M06.
- Built, simulated or approved: no.
