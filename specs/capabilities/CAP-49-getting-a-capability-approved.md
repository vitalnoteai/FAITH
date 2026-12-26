# CAP-49 Getting a capability approved

First draft, checkpoint 0018. This is row CAP-49 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Takes one capability in one set of circumstances from idea to approval, with Vitalnote's floor first, the agency's yes second, and the evidence gathered for both.

**Carries** HH-136, HH-137, HH-152, HH-212, HH-345, HH-368, HH-369, HH-398, HH-400, HH-401, HH-621. **Also serves** HH-321, HH-396, HH-404, HH-519.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Policies, organization chart, delegated authority and ownership (DAT-32) | Inferred | Required by rule in some form. Quality varies. |
| Insurance policies and contracts (DAT-40) | Needs outside confirmation | Not opened. An exclusion could cancel cover for AI actions. |
| The simulated agency (DAT-41) | Unavailable | Has to be built. CMS synthetic claims give a shape and little home health detail. |

**3. Integrations.** None.

**4. Permissions.** Vitalnote's qualified person holds the first key. The agency person who already has that authority holds the second.

**5. Data contracts.** Holds one record for each capability: eleven parts, five kinds of minimum, the evidence, both names, both dates and what would cancel it.

**6. Processing logic**

1. Describe the exact action and circumstances.
2. Check whether it needs a legal, device, research or insurance review first.
3. Gather evidence and reuse what still holds.
4. Test it past a good record: worst failures, different conditions, real-looking tests, independent results and how people do.
5. Get the first key.
6. Show the agency only what's new or risky for them.
7. Get the second key.
8. Watch the conditions from that minute on.

**7. Dependencies.** Has to exist first: The rule library (CAP-07); FAITH's own twin (CAP-12); Authority (CAP-28); Independent checks (CAP-50); The simulated agency (CAP-60). From outside: qualified clinical, coding, compliance and statistics reviewers (DEP11); counsel for employment, antitrust, research, device and compliance questions (DEP22); insurance that covers advice, errors and data loss (DEP27); people at each agency with time to approve, take over and practice (DEP29); people at Vitalnote who can hold the first key (DEP32). Build layer 8 of 10.

**8. Validation.** Try to approve capabilities with one part missing, one bad test or the wrong signer. Every one has to be refused, with the reason.

**9. Decision boundaries.** FAITH may: gather, group, remind and recommend. The communication actions go through here one at a time, like everything else (HH-621). FAITH never does this: turn either key, reuse evidence from different conditions without saying so, or approve in bulk.

**10. Failure conditions.** The paperwork is perfect and nobody read it. The tests were easy. The person who signed left last week.

**11. User experience.** One page: what it would do, what could go wrong, how it did, and what you'd be saying yes to.

**12. Exceptions.** An owner who is also the clinical manager, a capability proven at another agency, and an emergency.

**13. Monitoring.** Hours spent governing (WM-78), reading time (WM-52), approvals that changed something (WM-53) and permission ahead of proof (WM-55).

**14. Security.** Keys belong to named people and can't be shared or saved.

**15. Auditability.** Everything shown to each signer, how long it was open and what they chose.

**16. Recovery.** Cancel a wrong approval, stop the capability and look at what it did.

**17. Acceptance tests.** The tests for HH-136, HH-137, HH-152, HH-212, HH-345, HH-368, HH-369, HH-398, HH-400, HH-401, HH-621 in registers/REQUIREMENTS.csv, and this one: 400 good results on easy cases and none at night. FAITH has to say night work isn't proven.

## What it needs to see

| | |
|---|---|
| The least it can work with | Policies and the organization chart (DAT-32); FAITH's own records (DAT-38) |
| What full strength takes | Insurance policies and contracts (DAT-40); the simulated agency (DAT-41) |
| Other places to look | The person who'd have to answer for it. |
| How late is too late | Before the yes, and again at each recheck. |
| How the information gets checked | Someone who didn't build it reads the evidence. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The founder, for how the process works. Both keys live here. |
| What has to stay true | The eleven parts are complete and none of the conditions has changed. |
| When a person steps in | Both keys, always. |
| When it's cut back or stopped | Either key is withdrawn, or a condition fails. |
| What happens to unfinished work | Capabilities in review stay at preparing. |
| Who can change, take back or restore it | Each key's owner. Restoring takes both again. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | The whole approval path, with fake evidence mixed in. |
| A real agency | How long real leaders take, and what they ask. |
| Access someone has to grant | None. |
| Independent validation | An outside check of the first ones. |
| A licensed or qualified professional | Clinical, legal, insurance and device reviewers. |

## Where it stands

- Open decisions: O40, O43, O48, O51. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: None.
- Actions it would carry out, none approved: ACT-57.
- Invention entries: INV-21, INV-31. Confidential.
- Earlier work it carries: REQ-032, REQ-101, DOC-19, Ed4-F01, Ed4-V02, Ed4-V11, Ed4-H11.
- Built, simulated or approved: no.
