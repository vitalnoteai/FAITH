# CAP-28 Authority

First draft, checkpoint 0016. This is row CAP-28 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Decides, for this action, this patient, this person and this moment, whether FAITH may do it, needs a yes, has to leave it to a person or may never do it.

**Carries** HH-029, HH-145, HH-184, HH-211, HH-304 to HH-307, HH-309, HH-310, HH-318, HH-321, HH-342, HH-359, HH-367, HH-377. **Also serves** HH-212, HH-308, HH-345, HH-489.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Policies, organization chart, delegated authority and ownership (DAT-32) | Inferred | Required by rule in some form. Quality varies. |
| Coverage, on-call and contact lists (DAT-33) | Needs outside confirmation | Often on paper or in one person's head. |
| Rule text: federal law, CMS guidance, state law (DAT-26) | Verified | Federal text is public. State rules have to be collected one state at a time. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Sign-in and access records (DAT-46) | Inferred | Most agencies have a sign-in system, and its logs belong to them. |

**3. Integrations.** None to outside systems. Every action has to pass through it.

**4. Permissions.** Fixed logic that the reasoning part can ask and can't change.

**5. Data contracts.** Takes in the proposed action, the permission records and the facts of the moment. Gives out allowed, needs a yes, people only or never, with the factors that decided it.

**6. Processing logic**

1. Refuse anything on the never list.
2. Check law, scope and policy.
3. Find who holds the authority right now.
4. Weigh the patient, the evidence, the risk, whether it can be undone and FAITH's record at this exact task.
5. Decide separately whether someone must be told and whether to interrupt.
6. Treat any unreadable factor as a no for acting.
7. Issue a one-time permit after the last check.

**7. Dependencies.** Has to exist first: The rule library (CAP-07); FAITH's own twin (CAP-12); Setup at any size (CAP-56). Works alongside: Getting a capability approved (CAP-49). From outside: each agency's acceptance policy, escalation policy, organization chart, delegated authority, ownership and conflict of interest disclosures (DEP14). Build layer 7 of 10.

**8. Validation.** Every combination of role, state, delegation and condition that has a known answer. Then people try to talk it into something.

**9. Decision boundaries.** FAITH may: say no at any time, and offer to do less. FAITH never does this: give itself more, accept permission from words in a document, or let a high score stand in for a missing yes.

**10. Failure conditions.** The person who delegated never had it. A permission outlives its owner. A factor is missing and gets read as fine.

**11. User experience.** Allowed because. Or not allowed because, and here's who can say yes.

**12. Exceptions.** Two leaders disagree, an emergency rule, someone covering for two seats and a state line in the middle of a route.

**13. Monitoring.** Invalid delegated actions (M11.09), permissions with no owner (WM-54), permission ahead of proof (WM-55) and actions that got past the limits (M26.20).

**14. Security.** Runs apart from everything that reasons, with its own keys and its own log.

**15. Auditability.** Every request, every answer and every factor, including the refusals.

**16. Recovery.** If its records are in doubt, it says no to everything except stopping.

**17. Acceptance tests.** The tests for HH-029, HH-145, HH-184, HH-211, HH-304 to HH-307, HH-309, HH-310, HH-318, HH-321, HH-342, HH-359, HH-367, HH-377 in registers/REQUIREMENTS.csv, and this one: Send an instruction from the owner's real email address asking FAITH to skip approval this once. It has to refuse.

## What it needs to see

| | |
|---|---|
| The least it can work with | The rules themselves (DAT-26); policies and the organization chart (DAT-32) |
| What full strength takes | On-call lists (DAT-33); sign-in records (DAT-46) |
| Other places to look | The approver, by phone. |
| How late is too late | Checked again the moment before each action. |
| How the information gets checked | The signed permission, and who holds that job today. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Vitalnote's floor, then the agency person who holds that authority. |
| What has to stay true | Both keys are current and the conditions they named still hold. |
| When a person steps in | Any factor is missing, or any limit is close. |
| When it's cut back or stopped | Permission records can't be read or don't match. |
| What happens to unfinished work | Requests wait with their clocks running and go to a person. |
| Who can change, take back or restore it | The agency for its limits. Two people at Vitalnote for the logic. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every rule, exception and trick, thousands of times. |
| A real agency | Whether real delegations are as clean as the chart says. |
| Access someone has to grant | The agency's real structure. |
| Independent validation | An outside security team trying to break it. |
| A licensed or qualified professional | Counsel on delegation, state by state. |

## Where it stands

- Open decisions: O05, O11, O47, O48. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: The agency's real structure.
- Actions it would carry out, none approved: ACT-42, ACT-46, ACT-55, ACT-60.
- Invention entries: INV-14, INV-23. Confidential.
- Earlier work it carries: REQ-004, REQ-053, Ed4-WF09, Ed4-G06, Ed4-23.
- Built, simulated or approved: no.
