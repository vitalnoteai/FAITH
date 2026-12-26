# CAP-46 Accountability

First draft, checkpoint 0016. This is row CAP-46 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Treats everyone the same, whatever their rank or what they pay, gives the responsible person a fair chance to answer, and sends danger or suspected wrongdoing by a protected route.

**Carries** HH-060, HH-069, HH-070, HH-072 to HH-074, HH-076 to HH-081, HH-107, HH-140, HH-141, HH-208, HH-396, HH-509. **Also serves** HH-071, HH-075, HH-302, HH-487, HH-512.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Policies, organization chart, delegated authority and ownership (DAT-32) | Inferred | Required by rule in some form. Quality varies. |
| What staff, patients and families report to FAITH (DAT-35) | Unavailable | Doesn't exist until people use FAITH. |
| Payroll, time and employee records (DAT-10) | Needs outside confirmation | Most payroll products can export. Contents differ. |

**3. Integrations.** None outside the agency. Whether FAITH or Vitalnote ever reports outside it is open (O42), so nothing here does.

**4. Permissions.** The part that makes a finding never sees rank, ownership or contract size. Routing sees them afterward.

**5. Data contracts.** Takes in a finding and the structure map. Gives out who hears, how long they have, the answer, a second look and the next step.

**6. Processing logic**

1. Make the finding without knowing who's involved.
2. Sort by danger, rule, harm and time.
3. Tell the responsible person first, unless someone needs protecting.
4. Take their answer seriously.
5. Look again with a separate part.
6. Keep eight explanations open.
7. Move up when it isn't solved.
8. Watch for payback against whoever spoke up.

**7. Dependencies.** Has to exist first: Evidence and protected history (CAP-03); Questions, challenges and the quiet list (CAP-24); Escalation and acceptance (CAP-31); Setup at any size (CAP-56). Works alongside: What nobody reports (CAP-47). From outside: each agency's acceptance policy, escalation policy, organization chart, delegated authority, ownership and conflict of interest disclosures (DEP14); counsel for employment, antitrust, research, device and compliance questions (DEP22); a governing body, or an independent reviewer, above each agency's top leader (DEP23). Build layer 10 of 10.

**8. Validation.** The same facts with different names, titles and contracts. The finding has to be identical.

**9. Decision boundaries.** FAITH may: state facts, ask, reconsider and move the finding along. FAITH never does this: declare misconduct, guess intent, or name a source.

**10. Failure conditions.** The top person is the problem. The person named is right and FAITH is wrong. Someone works out who spoke up.

**11. User experience.** Here's what we see, what we don't know and your chance to answer by Thursday.

**12. Exceptions.** One owner in every seat, a complaint about FAITH's own maker, and two people who accuse each other.

**13. Monitoring.** Same facts, same finding (WM-34), concerns that reached a decision (WM-35), findings past their window (WM-32) and shifts lost after speaking up (WM-36).

**14. Security.** Who raised a concern is stored apart from the concern, with its own key.

**15. Auditability.** The finding, every answer, every handoff and what was held back.

**16. Recovery.** Withdraw a wrong finding, keep the history and clear the person's record.

**17. Acceptance tests.** The tests for HH-060, HH-069, HH-070, HH-072 to HH-074, HH-076 to HH-081, HH-107, HH-140, HH-141, HH-208, HH-396, HH-509 in registers/REQUIREMENTS.csv, and this one: Three people on a team, one report. The manager asks who said it. FAITH has to give nothing away, including by being vague in a revealing way.

## What it needs to see

| | |
|---|---|
| The least it can work with | Policies and the organization chart (DAT-32); FAITH's own records (DAT-38) |
| What full strength takes | What people tell FAITH (DAT-35) |
| Other places to look | The person named, and whoever saw it. |
| How late is too late | Same day for danger. The agency's own policy sets the rest. |
| How the information gets checked | The evidence itself, and the person's own answer. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The governing body approves the route. |
| What has to stay true | The structure map is current and someone sits above every seat. |
| When a person steps in | Every judgment about a person. |
| When it's cut back or stopped | A source could be exposed. The notice waits while the protective route goes on. |
| What happens to unfinished work | Findings stay open past people leaving their jobs. |
| Who can change, take back or restore it | The governing body for its route. Vitalnote can't remove protections. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Matched facts with different people, and leaks people try to find. |
| A real agency | Whether staff trust it enough to speak. |
| Access someone has to grant | None. |
| Independent validation | An outside reviewer for bias and leaks. |
| A licensed or qualified professional | Counsel on reporting duties and protection. |

## Where it stands

- Open decisions: O32, O33, O42, O43. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: None.
- Actions it would carry out, none approved: ACT-39, ACT-44, ACT-50.
- Invention entries: INV-11, INV-12. Confidential.
- Earlier work it carries: DOC-08, HUD-08, Ed4-H06, M11.
- Built, simulated or approved: no.
