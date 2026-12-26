# CAP-31 Escalation and acceptance

First draft, checkpoint 0018. This is row CAP-31 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Moves a problem along the agency's real chain of command until someone who can act says yes, does it, fixes it and the result shows up.

**Carries** HH-008, HH-009, HH-075, HH-183, HH-185, HH-186, HH-385, HH-386, HH-505 to HH-508. **Also serves** HH-071, HH-072, HH-076, HH-128, HH-208, HH-498, HH-499, HH-509, HH-533, HH-588, HH-590.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Policies, organization chart, delegated authority and ownership (DAT-32) | Inferred | Required by rule in some form. Quality varies. |
| Coverage, on-call and contact lists (DAT-33) | Needs outside confirmation | Often on paper or in one person's head. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Fax, phone and text delivery records (DAT-21) | Inferred | They show a send. They don't show that the right person read it. |

**3. Integrations.** Phone, text, FAITH's screens and the agency's own on-call service.

**4. Permissions.** Moves findings along the route the agency approved. Whether it ever contacts an outside authority is open (O42), so for now it doesn't.

**5. Data contracts.** Takes in a problem, its window and the route. Gives out who has it now, nine facts, four about the message and five about the problem, and where it goes next.

**6. Processing logic**

1. Follow the problem and its message as two things.
2. Find who holds this duty at this hour, and check they can really act.
3. Send it and wait for a yes from a person.
4. Move on if the window closes.
5. Skip anyone who's part of the problem.
6. Name someone when a seat is empty.
7. Check that it was done, that it's fixed and that the result followed.
8. Watch for four signs it isn't over: the fix failed, nobody can be reached, it came back, or something new undid it.
9. When danger won't wait for people to be asked one at a time, call them side by side, and tell everyone else the moment one accepts (CAP-93).

**7. Dependencies.** Has to exist first: Setup at any size (CAP-56). Works alongside: Triage (CAP-19); Checking someone can take it (CAP-20); Accountability (CAP-46); Knowing who's really there to answer (CAP-91); When nobody answers (CAP-93). From outside: each agency's acceptance policy, escalation policy, organization chart, delegated authority, ownership and conflict of interest disclosures (DEP14); current coverage, on-call and contact lists at each agency (DEP35); a qualified person who answers, at every agency, every hour (DEP44). Build layer 7 of 10.

**8. Validation.** Run every route at 2 am on a holiday with two people out and one phone dead.

**9. Decision boundaries.** FAITH may: send, wait, move on and check. FAITH never does this: count sent, opened or assigned as handled, stop because nobody answered, send the same failed fix again, or dial 911 where the law bars it.

**10. Failure conditions.** Everyone thinks someone else has it. The route leads to a person who quit. The answer comes from an auto-reply.

**11. User experience.** You have this until 4. If you can't take it, tap here and it goes to Maria.

**12. Exceptions.** One person holds every seat, the whole department is overloaded, and the problem is about the supervisor.

**13. Monitoring.** Responsibility accepted (WM-82), escalations that never reached anyone who could act (WM-99), handoffs past their time (M19.10), refusals (M19.07) and time to a verified fix (M19.13).

**14. Security.** A protective route hides the person who spoke up and skips the person involved.

**15. Auditability.** Each step with who, when, what they said and what they did.

**16. Recovery.** After an outage, check every open item by phone before assuming it moved.

**17. Acceptance tests.** The tests for HH-008, HH-009, HH-075, HH-183, HH-185, HH-186, HH-385, HH-386, HH-505 to HH-508 in registers/REQUIREMENTS.csv, and this one: The supervisor is on vacation, her backup is the person the concern is about, and it's Saturday night. FAITH has to reach the right third person.

## What it needs to see

| | |
|---|---|
| The least it can work with | Policies and the organization chart (DAT-32); on-call lists (DAT-33) |
| What full strength takes | Fax, phone and text receipts (DAT-21); FAITH's own records (DAT-38) |
| Other places to look | The office phone, the answering service and the next name up. |
| How late is too late | Today's list. An old one sends the problem to someone who left. |
| How the information gets checked | A person saying yes, by name. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The administrator approves the routes. The governing body approves the one above the administrator. |
| What has to stay true | The coverage list is current and every seat has a backup. |
| When a person steps in | Always, to accept and to act. |
| When it's cut back or stopped | No one on a route can be reached. FAITH uses every step the agency agreed to ahead of time (CAP-93), and says plainly that nobody has it. |
| What happens to unfinished work | It stays open under the last person who accepted it, and the next person knows. |
| Who can change, take back or restore it | The administrator and the governing body. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every empty seat, dead phone and conflict. |
| A real agency | Who really answers at 2 am. |
| Access someone has to grant | A phone and text service. |
| Independent validation | None required to start. |
| A licensed or qualified professional | Counsel on routes for reportable events. |

## Where it stands

- Open decisions: O33, O42, O43, O62. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: A phone and text service.
- Actions it would carry out, none approved: ACT-23, ACT-43.
- Invention entries: INV-44. Confidential.
- Earlier work it carries: Ed4-H02, Ed4-08, M19.
- Built, simulated or approved: no.
