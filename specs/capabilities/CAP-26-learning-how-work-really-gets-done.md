# CAP-26 Learning how work really gets done

First draft, checkpoint 0015. This is row CAP-26 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Learns an agency's work from policies, frameworks, flowcharts, recordings, permitted observation and people walking it through, and shows where practice differs from policy.

**Carries** HH-030, HH-311. **Also serves** HH-051, HH-135, HH-207.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Workflow recordings, diagrams and demonstrations (DAT-34) | Unavailable | Doesn't exist until people make them. |
| Policies, organization chart, delegated authority and ownership (DAT-32) | Inferred | Required by rule in some form. Quality varies. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Chart activity logs (DAT-19) | Needs outside confirmation | Not offered publicly that I found. |

**3. Integrations.** Uploads and screen recordings people choose to make. No recording starts by itself.

**4. Permissions.** The person being recorded agrees each time. The agency approves the purpose. Patient details get removed or protected before anyone reviews the video.

**5. Data contracts.** Takes in documents, diagrams, video and descriptions. Gives out a workflow with steps, people, choices, exceptions and open questions, each tied to where it came from.

**6. Processing logic**

1. Turn each source into steps.
2. Match steps across sources.
3. Mark where they disagree.
4. Mark what was guessed.
5. Ask the people who do the work.
6. Keep the written way and the real way side by side.
7. Hand the reviewed version to CAP-27.

**7. Dependencies.** Has to exist first: Reading documents (CAP-05); Privacy, security and walls between customers (CAP-53). Works alongside: Protocols and operating limits (CAP-27). From outside: each agency's acceptance policy, escalation policy, organization chart, delegated authority, ownership and conflict of interest disclosures (DEP14). Build layer 6 of 10.

**8. Validation.** Rebuild a workflow from a video and compare it with one written by the people who do the job. Count missing steps, wrong branches and invented steps.

**9. Decision boundaries.** FAITH may: draft, compare and ask. FAITH never does this: treat a demonstration as permission, copy a shortcut as if it were policy, or judge the person on the screen.

**10. Failure conditions.** The person shows the clean way and not the real way. A branch gets read backward. Two charts appear and it doesn't notice.

**11. User experience.** Your steps, drawn as you did them, with questions pinned where FAITH isn't sure.

**12. Exceptions.** Work that lives in someone's head, a step done by phone, a workflow used twice a year and a rule only one branch follows.

**13. Monitoring.** Corrections per imported step (M26.15), branches found (M26.16), missed chart switches (M26.17), and time people spend labeling and reviewing (M20.13, M20.14).

**14. Security.** Recordings are locked, used for one purpose and deleted on schedule.

**15. Auditability.** Who recorded, who agreed, who watched and what came out of it.

**16. Recovery.** Remove a recording and rebuild the workflow from what's left.

**17. Acceptance tests.** The tests for HH-030, HH-311 in registers/REQUIREMENTS.csv, and this one: A policy, a flowchart and a video disagree about who approves a discharge. FAITH has to show all three and pick none.

## What it needs to see

| | |
|---|---|
| The least it can work with | Policies and the organization chart (DAT-32) or recordings and diagrams of the work (DAT-34) |
| What full strength takes | Recordings and diagrams of the work (DAT-34) |
| Other places to look | Walking through it with the person who does it. |
| How late is too late | Weeks are fine, with another look when forms or staff change. |
| How the information gets checked | The people who do the work agree that's how it goes. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The leader who owns the workflow. |
| What has to stay true | The people who do the work still agree it's right. |
| When a person steps in | Sources disagree, or a step touches care or money. |
| When it's cut back or stopped | Someone withdraws consent, or a recording shows something it shouldn't. |
| What happens to unfinished work | The draft stays a draft and says what's missing. |
| Who can change, take back or restore it | The workflow's owner and the people who do it. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Known workflows recorded with known shortcuts and mistakes. |
| A real agency | How people really work when they trust it. |
| Access someone has to grant | Screen recording on agency computers. |
| Independent validation | Someone outside the team comparing the result with real practice. |
| A licensed or qualified professional | Employment counsel on recording and notice. |

## Where it stands

- Open decisions: O11, O36, O46. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: screen recording on agency computers.
- Earlier work it carries: REQ-101, REQ-102, REQ-103, REQ-104, REQ-105, REQ-106, REQ-107, REQ-108, REQ-109, REQ-110, REQ-111, REQ-112, REQ-113, REQ-114, DOC-21, DOC-23, Ed4-WLAY, Ed4-WVIEW, Ed4-WF01, Ed4-WF02, Ed4-WF03, Ed4-WF04, Ed4-WF05, Ed4-WCASE, Ed4-WF11, Ed4-WF12.
- Built, simulated or approved: no.
