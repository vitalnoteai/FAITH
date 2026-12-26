# What Question 8 changed

Checkpoint 0010 · 2026-12-23

You approved the recommended order and both additions, then made the thinking behind them a foundation for the whole product. The answer is saved word for word in answers/Q08-2026-12-23.txt. registers/Q08-TRACE.csv splits it into 48 parts and ties all 115 written lines to a decision, a requirement and a place in the specs.

## What it settled

| Decision | In short |
|---|---|
| Q08-A | The order for competing priorities, with regional and department leaders added. Referred patients count as people waiting. Priorities are judged on outcomes their owner can't change |
| D11 | Standards are the base. Every objective is judged on its purpose, at five levels. Benchmarks are never the ceiling |
| D12 | Check that a conflict is real before ranking anyone. Look ahead across every area. Find the last moment to act |
| D13 | Everyone counts, including people who never became patients |
| D14 | Look for what's hidden. Test good news. Say what isn't known |
| D15 | Leaders at every level are evaluated on a history they can't change. FAITH can recommend objectives. People decide |
| D16 | Save predictions and learn from them. Discoveries get tested, changed and retired |
| D17 | Seventeen answers for every affected person, wherever they work |
| D18 | No fixed number of twins, measures, states or examples anywhere in the product |

## Through the whole product

| Part | What changes |
|---|---|
| Sources and evidence | Payroll and time records, activity logs, ledgers and staff reports go from useful to necessary. Every fact and conclusion carries its blind spots |
| Governing rules | Standards now anchor how performance is judged. Six kinds of guidance stay apart. Seven new outside requirements |
| Twins | No final set. Prospective patients, objectives, leaders, limits, decisions and FAITH's own knowledge need a home |
| Matrix | Seventeen conditions kept apart. Combinations of three or more. New comparisons, such as accepted against declined |
| Gaps and closure | An objective that misses its purpose now shows up as a gap. Minimum Evidentiary Closure and Minimum State Closure keep their meaning. The search for changes that help several areas at once sits beside them (HH-041) |
| Live Reimbursement Gap Detection | A possible overpayment starts a tracked clock. Postponed costs and opportunities given up join the financial picture |
| Choosing between options | A conflict is tested first. Options carry consequences, risks and the last moment to act |
| Displays and work | Seventeen answers for each role, with the one thing that person can change shown first |
| Actions | No change to permissions. What FAITH may do is still open by action (O11) |
| Results and learning | Nine checks on good news. Seven tests on discoveries. Predictions compared with results |
| Workflows and simulation | Simulation becomes the only place to check estimates of potential and of roads not taken |
| Engineering, pilot and business | Open lists, protected history and separated duties. The buyer is one of the people being judged |

## Where each area you named was updated

| You asked for | Where |
|---|---|
| Master repository documentation | This file, INTERVIEW.md, DECISIONS.csv, CHANGELOG.md, registers/Q08-TRACE.csv |
| Product definition | specs/01, specs/09 |
| Computational architecture | specs/07, specs/04 |
| Governing logic | specs/03 |
| Decision hierarchy | specs/09 |
| Optimization framework | specs/09 |
| Digital Twin comparison matrix | specs/04 |
| Discovery mechanisms | specs/05, registers/HIDDEN-REALITY.csv |
| User experience requirements | specs/02 |
| Engineering specifications | specs/07, registers/REQUIREMENTS.csv |
| Verification methods | specs/07 and a test for every requirement |
| Other requirements and dependencies | specs/00, specs/06, specs/08 and the other registers |

## Earlier requirements and inventions

specs/09 lists the earlier mechanisms this builds on, such as the clock for remaining time to act and the checks against false wins. None was replaced.

All 69 earlier requirements are still there. Three moved from proposal to decision with wording that matches your answer (HH-201 to HH-203), one moved because your answer covers it (HH-204), and nine were adjusted to point to the new decisions. 44 were added: 34 from your answer, 7 from outside rules it brings in and 3 proposals.

## Conflicts, dependencies and new decisions

FINDINGS.md explains FND-26 to FND-36. OPEN-ISSUES.md holds O32 to O40. DEP18 to DEP23, RSK-16 to RSK-22 and ASM-14 to ASM-18 are new. QUESTIONS.md shows what your answer settled and what it opened.

One correction to my own work: I had a question asking you to choose a final set of twins. Your answer says there isn't one, so the question is gone and the design now has to accept new twins without a rebuild.

## Next

Question 9 asks who FAITH answers to when the finding is about the top leader.
