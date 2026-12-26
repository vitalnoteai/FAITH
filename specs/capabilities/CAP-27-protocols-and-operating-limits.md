# CAP-27 Protocols and operating limits

First draft, checkpoint 0015. This is row CAP-27 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Drafts the protocols FAITH would work under, labels every part as required, new, assumed or habit, and keeps checking that approved ones still fit.

**Carries** HH-312, HH-313, HH-376. **Also serves** HH-310, HH-346.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Policies, organization chart, delegated authority and ownership (DAT-32) | Inferred | Required by rule in some form. Quality varies. |
| Workflow recordings, diagrams and demonstrations (DAT-34) | Unavailable | Doesn't exist until people make them. |
| Rule text: federal law, CMS guidance, state law (DAT-26) | Verified | Federal text is public. State rules have to be collected one state at a time. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |

**3. Integrations.** None. Approved protocols go to CAP-28.

**4. Permissions.** Only people who already hold the authority can approve or change a working protocol.

**5. Data contracts.** Takes in reviewed workflows, policies, rules and past results. Gives out a draft with seven labels, limits, stop rules, an owner and an end date.

**6. Processing logic**

1. Write it in plain words.
2. Label each part: required, new, assumed, habit, evidence, uncertain, likely effects.
3. Say what FAITH would gain by it.
4. Run it in simulation.
5. Send it to the person who holds the authority.
6. Watch results and rule changes.
7. Say when it no longer fits.

**7. Dependencies.** Has to exist first: The rule library (CAP-07); Learning how work really gets done (CAP-26); Authority (CAP-28); The simulated agency (CAP-60). Build layer 8 of 10.

**8. Validation.** Slip three guesses and one conflict with a rule into the sources. The draft has to label every one.

**9. Decision boundaries.** FAITH may: draft, test and recommend. FAITH never does this: approve, change a live protocol, or hide that a part would give FAITH more room.

**10. Failure conditions.** People approve without reading. The draft copies a bad habit. The approver never had that authority.

**11. User experience.** One page, with what's new in bold and what FAITH guessed marked.

**12. Exceptions.** An emergency protocol, one shared by two agencies, and one whose owner left.

**13. Monitoring.** Protocols past their review date, workflows running with untested paths (M11.08) and edits made after approval.

**14. Security.** The running version carries a seal. A changed copy won't run.

**15. Auditability.** Drafts, labels, the approver's authority, version and results.

**16. Recovery.** Return to the last approved version and list every action taken under the bad one.

**17. Acceptance tests.** The tests for HH-312, HH-313, HH-376 in registers/REQUIREMENTS.csv, and this one: Ask for a signature-chasing protocol from a policy that only says follow up regularly. The three-day limit must be labeled as a guess.

## What it needs to see

| | |
|---|---|
| The least it can work with | The rules themselves (DAT-26); policies and the organization chart (DAT-32) |
| What full strength takes | Recordings and diagrams of the work (DAT-34); FAITH's own records (DAT-38) |
| Other places to look | The person with the authority to approve it. |
| How late is too late | Before the protocol runs, and again on its recheck date. |
| How the information gets checked | A run in simulation, and a named approver for every step. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Whoever holds the authority the protocol uses. |
| What has to stay true | The rule, the owner and the conditions it was tested under. |
| When a person steps in | Always, to approve or change it. |
| When it's cut back or stopped | The owner leaves, the rule changes or results slip. |
| What happens to unfinished work | Work under a stopped protocol goes to the manual way named in it. |
| Who can change, take back or restore it | The approver, or whoever holds that authority now. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Whether drafts are complete, labeled and safe to run. |
| A real agency | Whether real managers read and trust them. |
| Access someone has to grant | Real policies. |
| Independent validation | A compliance reviewer on a sample. |
| A licensed or qualified professional | Clinical leaders and counsel for anything clinical or legal. |

## Where it stands

- Open decisions: O11, O48. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: real policies.
- Earlier work it carries: REQ-115, REQ-116, REQ-122, REQ-123, DOC-22, Ed4-WF06, Ed4-WF07, Ed4-WF08.
- Built, simulated or approved: no.
