# CAP-52 People's skill and changing jobs

First draft, checkpoint 0015. This is row CAP-52 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Watches whether people are losing skill or approving by habit, supports practice, tells each person six things when their work changes, and paces change to what the place can absorb.

**Carries** HH-392 to HH-395. **Also serves** HH-329, HH-388, HH-391.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Payroll, time and employee records (DAT-10) | Needs outside confirmation | Most payroll products can export. Contents differ. |
| Workflow recordings, diagrams and demonstrations (DAT-34) | Unavailable | Doesn't exist until people make them. |
| Training, skill check and credential records (DAT-45) | Needs outside confirmation | Many training products offer exports or interfaces. None has been checked for this. |

**3. Integrations.** The agency's training records if it has them.

**4. Permissions.** Results show by team. Practice results never feed discipline.

**5. Data contracts.** Takes in practice results, approval patterns and changes in work. Gives out a warning, a practice case, a six-part notice and a pace for change.

**6. Processing logic**

1. Measure skill before FAITH takes over a job.
2. Watch five signs of fading.
3. Offer short practice on real-looking cases.
4. Tell people what changed, why, what FAITH does, what's theirs, when to step in and how to object.
5. Look at every change in progress before starting another.
6. Slow down when people are full.

**7. Dependencies.** Has to exist first: Questions, challenges and the quiet list (CAP-24); The simulated agency (CAP-60). Works alongside: Work that can go away (CAP-40); Cutting back, downtime and recovery (CAP-51). Build layer 10 of 10.

**8. Validation.** Simulated staff who drift into approving everything. FAITH has to notice before a wrong one gets through.

**9. Decision boundaries.** FAITH may: notice, teach and suggest a slower pace. FAITH never does this: use practice scores against someone, or make a change without telling the people it touches.

**10. Failure conditions.** Practice becomes one more chore. The one person who still knows the old way retires.

**11. User experience.** Three-minute case. No help from FAITH. See how you'd handle it.

**12. Exceptions.** A new hire who never learned the old way, a part-time nurse and a job that no longer exists.

**13. Monitoring.** Skill kept without FAITH (WM-80), harmful reliance (M26.12), approvals that changed something (WM-53) and training coverage (M11.07).

**14. Security.** Individual results are open to that person and the educator only.

**15. Auditability.** Notices given, practice offered and what changed because of it.

**16. Recovery.** If a notice was wrong or late, correct it and ask what people did in between.

**17. Acceptance tests.** The tests for HH-392 to HH-395 in registers/REQUIREMENTS.csv, and this one: Slip one wrong recommendation into 50 right ones. Count who catches it, before and after six months.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | Training and skill records (DAT-45) |
| Other places to look | Supervisors, and the person themselves. |
| How late is too late | A month. |
| How the information gets checked | A practice case done without help. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The agency's educator and team leaders. |
| What has to stay true | Practice cases still look like real work. |
| When a person steps in | Any decision about a person's job. |
| When it's cut back or stopped | Practice results get used for discipline. The feature stops there. |
| What happens to unfinished work | Changes that people weren't told about don't start. |
| Who can change, take back or restore it | The agency. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Drift, fading and pacing in made-up teams. |
| A real agency | Whether real people keep their skill. |
| Access someone has to grant | Training records. |
| Independent validation | An educator outside the team. |
| A licensed or qualified professional | Employment counsel on job changes. |

## Where it stands

- Open decisions: O46. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: training records.
- SHP items it replaces: SHP-79.
- Earlier work it carries: DOC-30, Ed4-H11.
- Built, simulated or approved: no.
