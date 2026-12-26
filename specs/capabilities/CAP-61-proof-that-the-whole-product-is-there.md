# CAP-61 Proof that the whole product is there

First draft, checkpoint 0023. This is row CAP-61 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Ties every decision to a requirement, a specification, a test and a result, shows what replaces SHP and by how much, and keeps the record of inventions.

**Carries** HH-001, HH-002, HH-033, HH-034, HH-160, HH-399, HH-404, HH-408, HH-409, HH-468 to HH-473, HH-515, HH-517, HH-721 to HH-723, HH-725. **Also serves** HH-068, HH-405, HH-407, HH-463.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| The simulated agency (DAT-41) | Unavailable | Has to be built. CMS synthetic claims give a shape and little home health detail. |

**3. Integrations.** The code repository and the test system, once you authorize engineering.

**4. Permissions.** You decide when the product is ready, what goes live and who may see an invention.

**5. Data contracts.** Holds decisions, requirements, capabilities, tests, results, the 80 SHP items with ten answers each (registers/SHP-ROUTES.csv) and the invention register, each linked to the next.

**6. Processing logic**

1. Refuse a requirement with no specification.
2. Refuse a specification with no test.
3. Refuse a claim with no result.
4. Compare with SHP on the same patients.
5. Let Wes run it from every seat and under every information condition.
6. Label everything he sees as one of seven things.
7. Show what's proven, simulated or untested.
8. Note who thought of each new mechanism.

**7. Dependencies.** Has to exist first: Independent checks (CAP-50); The simulated agency (CAP-60). From outside: patent filing records and patent counsel (DEP12); FAITH GitHub repository and mechanism register (DEP13); a second, independent agency (DEP17). Build layer 4 of 10.

**8. Validation.** Pick any three decisions at random and follow each to a test. Break one link and see that the check fails.

**9. Decision boundaries.** FAITH may: check, report and hold a release. FAITH never does this: mark something complete because it was built, drop scope quietly, or say an idea is patented.

**10. Failure conditions.** The list says done and nobody ran the test. Two documents disagree. A demo shows an invention before counsel sees it. A demo screen gets repeated somewhere as a fact about a vendor.

**11. User experience.** What's proven, what's simulated, what's finished on our side, who has said yes, what a contract still has to settle, what it costs and what's waiting on you.

**12. Exceptions.** A decision that changes after building starts, a test that passes by luck and an SHP feature nobody uses.

**13. Monitoring.** Requirements with no test, tests with no result, and SHP items matched and beaten.

**14. Security.** The invention register is confidential and has its own access.

**15. Auditability.** The whole chain, with dates and names.

**16. Recovery.** Rebuild the links from the records themselves.

**17. Acceptance tests.** The tests for HH-001, HH-002, HH-033, HH-034, HH-160, HH-399, HH-404, HH-408, HH-409, HH-468 to HH-473, HH-515, HH-517, HH-721 to HH-723, HH-725 in registers/REQUIREMENTS.csv, and this one: Add a requirement with no capability. The check has to fail.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38); the simulated agency (DAT-41) |
| What full strength takes | FAITH's own records (DAT-38); the simulated agency (DAT-41) |
| Other places to look | The code, the tests and the decision history. |
| How late is too late | Updated with each release. |
| How the information gets checked | Someone from outside the team repeats the test. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The founder. |
| What has to stay true | The links are complete and the results are current. |
| When a person steps in | To release, to show anyone outside, and to call the product ready. |
| When it's cut back or stopped | The chain breaks. |
| What happens to unfinished work | Anything unproven is listed as unproven. |
| Who can change, take back or restore it | The founder. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | The whole chain, and SHP's work done on made-up patients. |
| A real agency | A side-by-side with SHP at a real agency. |
| Access someone has to grant | An agency that uses SHP and agrees. |
| Independent validation | An outside judge of the comparison. |
| A licensed or qualified professional | Patent counsel. |

## Where it stands

- Open decisions: O02, O17, O18, O19, O27, O29. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: An agency that uses SHP and agrees.
- Actions it would carry out, none approved: ACT-59.
- Earlier work it carries: REQ-001, REQ-002, REQ-003, REQ-005, REQ-006, REQ-007, REQ-009, REQ-010, REQ-070, REQ-091, REQ-093, REQ-094, REQ-098, REQ-099, REQ-100, REQ-159, REQ-160, DOC-01, DOC-02, DOC-12, DOC-13, DOC-14, DOC-16, DOC-24, Ed4-01, Ed4-22, Ed4-26, Ed4-27, Ed4-V07, Ed4-V06, Ed4-V10.
- Built, simulated or approved: no.
