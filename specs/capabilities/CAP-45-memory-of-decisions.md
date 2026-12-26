# CAP-45 Memory of decisions

First draft, checkpoint 0015. This is row CAP-45 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Saves what was known, assumed, predicted and decided on the day, then compares it with what happened.

**Carries** HH-065, HH-092, HH-094. **Also serves** HH-061, HH-397.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Policies, organization chart, delegated authority and ownership (DAT-32) | Inferred | Required by rule in some form. Quality varies. |

**3. Integrations.** None.

**4. Permissions.** The person who decided can add to it. Nobody can rewrite it.

**5. Data contracts.** Holds nineteen facts for each decision, with the options set aside and a date to look again.

**6. Processing logic**

1. Save the picture as it was.
2. Save the choice, who made it and why.
3. Set a check date.
4. Watch the reasons, and speak up if one stops being true.
5. Compare the result with the prediction.
6. Separate a bad result from a bad decision.

**7. Dependencies.** Has to exist first: Evidence and protected history (CAP-03). Works alongside: Real conflicts and better options (CAP-16); Projections and simulation (CAP-17). Build layer 3 of 10.

**8. Validation.** Decisions with good reasoning and bad luck, and the reverse. It has to tell them apart.

**9. Decision boundaries.** FAITH may: record, remind and compare. FAITH never does this: judge a decision by its result alone, or show today's knowledge as if it was known then.

**10. Failure conditions.** Nobody writes down why. The memory reads like blame, so people stop deciding on record.

**11. User experience.** In March you chose this because the contract paid weekly. It pays monthly now. Still want it?

**12. Exceptions.** A decision made in a hallway, one made by someone who left, and one that was never really made.

**13. Monitoring.** Decisions whose reasons stopped holding (WM-42), predictions that held (WM-22) and decisions with no recorded reason.

**14. Security.** Strategy records are limited to the leaders involved.

**15. Auditability.** It's part of the protected history.

**16. Recovery.** Rebuild it from the protected history.

**17. Acceptance tests.** The tests for HH-065, HH-092, HH-094 in registers/REQUIREMENTS.csv, and this one: Change one assumption behind a six-month-old choice. The leader hears the same day.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | Policies and the organization chart (DAT-32) |
| Other places to look | Minutes, emails and the people who were there. |
| How late is too late | The day of the decision, before anyone knows how it turned out. |
| How the information gets checked | The dated record. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Leaders choose which decisions to keep here, beyond the required ones. |
| What has to stay true | The assumptions are written in a form FAITH can watch. |
| When a person steps in | To decide again. |
| When it's cut back or stopped | Nothing stops it. If it's down, decisions get added later and marked late. |
| What happens to unfinished work | Decisions waiting for a result keep their check date. |
| Who can change, take back or restore it | The agency for what's kept past the minimum. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Good choices with bad luck and bad choices with good luck. |
| A real agency | Whether leaders write down honest reasons. |
| Access someone has to grant | None. |
| Independent validation | None required to start. |
| A licensed or qualified professional | Counsel, on how these records could be used in a lawsuit. |

## Where it stands

- Open decisions: O37, O12. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: None.
- Earlier work it carries: Ed4-P07.
- Built, simulated or approved: no.
