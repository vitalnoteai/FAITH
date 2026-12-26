# CAP-16 Real conflicts and better options

First draft, checkpoint 0016. This is row CAP-16 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Checks whether two needs truly conflict, looks for a plan that serves both, and lays out honest choices when a tradeoff is real.

**Carries** HH-040, HH-042, HH-047, HH-050, HH-059, HH-201. **Also serves** HH-041, HH-089, HH-384, HH-500, HH-521.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Payroll, time and employee records (DAT-10) | Needs outside confirmation | Most payroll products can export. Contents differ. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Payer contracts, rates and rules (DAT-23) | Inferred | Every agency has them somewhere, often on paper. |
| Policies, organization chart, delegated authority and ownership (DAT-32) | Inferred | Required by rule in some form. Quality varies. |

**3. Integrations.** None of its own.

**4. Permissions.** Reads across functions. Each option shows people only what they're allowed to see.

**5. Data contracts.** Takes in competing needs. Gives out Options, each with who gains, who carries the risk, cost, what it depends on, how reversible it is and how long it stays open.

**6. Processing logic**

1. Check the facts.
2. Check whether each limit is real or habit.
3. Look for a plan that meets both.
4. Include doing nothing, waiting and asking for more.
5. Remove anything the rules or the patient's rights rule out.
6. Rank what's left by the agreed order.
7. Show where more resources would end the conflict.

**7. Dependencies.** Has to exist first: The matrix (CAP-13); Projections and simulation (CAP-17). Works alongside: Authority (CAP-28). Build layer 8 of 10.

**8. Validation.** Cases where a hidden better plan exists, and cases where none does. Count false tradeoffs and false hope separately.

**9. Decision boundaries.** FAITH may: find, compare and recommend options. FAITH never does this: make the choice, hide an option it doesn't like, or score patients in dollars.

**10. Failure conditions.** A habit gets treated as a law. The list is long and useless. The winner is only the option with the best data.

**11. User experience.** Two or three real options with what each one costs somebody.

**12. Exceptions.** Only one option exists, all options are bad, or the best one belongs to someone outside the agency.

**13. Monitoring.** Conflicts settled without a tradeoff (WM-26), limits that were habit (WM-27) and options that turned out as predicted (WM-22).

**14. Security.** An option can't reveal why another person is unavailable.

**15. Auditability.** All options considered, which were removed and why, and who chose.

**16. Recovery.** When a limit or fact was wrong, reopen every choice that rested on it and is still open.

**17. Acceptance tests.** The tests for HH-040, HH-042, HH-047, HH-050, HH-059, HH-201 in registers/REQUIREMENTS.csv, and this one: Two patients need the same nurse at 9. One visit is ordered for the morning and one is only habit. FAITH has to find that first.

## What it needs to see

| | |
|---|---|
| The least it can work with | The schedule and finished visits (DAT-11) |
| What full strength takes | Payroll and staff records (DAT-10); visit notes (DAT-12); orders and signatures (DAT-13); payer contracts (DAT-23); policies and the organization chart (DAT-32) |
| Other places to look | The people involved, and past decisions on the same conflict. |
| How late is too late | Before the decision gets made. |
| How the information gets checked | The rule, contract or schedule that's said to make it impossible. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part; visit notes in part; orders and signatures in part. |
| Late information | Fully supported | Everything it needs is there and on time. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | The schedule and finished visits three days old; visit notes three days old; orders and signatures three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The person who owns the decision. |
| What has to stay true | The facts and limits are still current when the choice is made. |
| When a person steps in | Always, for the choice itself. |
| When it's cut back or stopped | It can't tell a real limit from a habit in this area. It then says so. |
| What happens to unfinished work | Open choices show the last moment each option is still available. |
| Who can change, take back or restore it | Leaders, for the order of priorities under the rules. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Known conflicts with known answers. |
| A real agency | Whether leaders find the options realistic. |
| Access someone has to grant | Schedule and staffing data. |
| Independent validation | An operations expert's blind choices. |
| A licensed or qualified professional | Clinical and legal limits confirmed by people licensed to say. |

## Where it stands

- Open decisions: O14. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: schedule and staffing data.
- Invention entries: INV-08. Confidential.
- Earlier work it carries: REQ-042, REQ-044.
- Built, simulated or approved: no.
