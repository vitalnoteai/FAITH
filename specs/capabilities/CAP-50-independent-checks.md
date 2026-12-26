# CAP-50 Independent checks

First draft, checkpoint 0016. This is row CAP-50 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Makes sure nothing in FAITH grades its own work: separate evidence, protected criteria, a second method, planted cases, outside reviewers and people.

**Carries** HH-119, HH-206, HH-302, HH-338, HH-370, HH-514. **Also serves** HH-069, HH-084, HH-371, HH-372, HH-490, HH-512, HH-513.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| The simulated agency (DAT-41) | Unavailable | Has to be built. CMS synthetic claims give a shape and little home health detail. |
| CMS replies to assessment files: accepted, warning or fatal error (DAT-02) | Verified | The reply shows after the upload is processed, for each patient's file. |
| Official quality, value-based purchasing and star reports (DAT-03) | Verified | CMS delivers them there. A person with an approved account downloads them, and most come as spreadsheet-ready files. Five of them show the national rate beside the agency's own. |
| Claim replies: file accepted, claim accepted, status (DAT-05) | Verified | Three separate answers. A file can be accepted while the claim inside it is rejected. |

**3. Integrations.** An outside monitor that runs apart from FAITH.

**4. Permissions.** The checking part can read everything it needs and change nothing. The parts being checked can't see the planted cases.

**5. Data contracts.** Takes in results, criteria and the raw evidence. Gives out agree, disagree or can't tell, and a list of parts whose own opinion is too high.

**6. Processing logic**

1. Lock the criteria before the work starts.
2. Hide planted cases among real ones.
3. Count again a second way.
4. Compare with an outside answer.
5. Run the same facts with different people and prices.
6. Look for the best-looking results and check those hardest.
7. Publish the disagreements.

**7. Dependencies.** Has to exist first: Evidence and protected history (CAP-03); The simulated agency (CAP-60). Works alongside: FAITH's own twin (CAP-12). From outside: someone outside Vitalnote to check FAITH's findings, advice and value claims (DEP25); an outside program that reviews AI in health care (DEP30). Build layer 3 of 10.

**8. Validation.** Break the checker on purpose. Something outside it has to notice.

**9. Decision boundaries.** FAITH may: test, compare and stop a claim from being published. FAITH never does this: accept a result because FAITH says so, or let anyone edit the criteria after seeing the score.

**10. Failure conditions.** The checker shares the same blind spot. Planted cases get recognized. Everyone trusts the green light.

**11. User experience.** Checked by, on what date, using what. Or: this is FAITH's own word.

**12. Exceptions.** No outside answer exists, two outside answers disagree, and a check that costs more than the risk.

**13. Monitoring.** FAITH's view compared with an outside check (WM-61), errors FAITH caught itself (WM-48), subgroup gaps (M26.08) and the same facts giving the same finding (WM-34).

**14. Security.** Criteria and planted cases sit where the building team can't reach.

**15. Auditability.** Every check, its result and any later change to a criterion.

**16. Recovery.** When a check was wrong, recheck everything that passed it.

**17. Acceptance tests.** The tests for HH-119, HH-206, HH-302, HH-338, HH-370, HH-514 in registers/REQUIREMENTS.csv, and this one: Give the scoring part a bug that adds five points. The outside monitor has to catch it.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38); the simulated agency (DAT-41) |
| What full strength takes | CMS's replies (DAT-02); CMS's own reports (DAT-03); claim replies (DAT-05) |
| Other places to look | Official results, and the people who use it. |
| How late is too late | All the time for safety, and each quarter for the outside review. |
| How the information gets checked | A method FAITH can't see or change. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Vitalnote with an outside reviewer. Who that is stays open (O39). |
| What has to stay true | The checker is separate in people, data and code. |
| When a person steps in | Any disagreement that touches safety, money or someone's name. |
| When it's cut back or stopped | The checker can't run. New claims wait. |
| What happens to unfinished work | Unchecked results say they're unchecked. |
| Who can change, take back or restore it | The outside reviewer has to agree. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Planted errors, bias and a broken checker. |
| A real agency | Unknown problems nobody thought to plant. |
| Access someone has to grant | None. |
| Independent validation | A reviewer who didn't design it, every year. |
| A licensed or qualified professional | A statistician and a clinician. |

## Where it stands

- Open decisions: O39, O17. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: None.
- Invention entries: INV-11, INV-20. Confidential.
- Earlier work it carries: REQ-125, REQ-126, DOC-09, Ed4-F02, Ed4-H05, Ed4-P06.
- Built, simulated or approved: no.
