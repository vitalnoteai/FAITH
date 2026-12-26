# What Question 11 changed

Checkpoint 0013 · 2026-12-23

You agreed with the principles behind the recommendation and made them a foundation for the whole product. You also added a second one: FAITH gets a Digital Twin of itself. The answer is saved word for word in answers/Q11-2026-12-23.txt. registers/Q11-TRACE.csv splits it into 70 parts and ties all 196 written lines to a decision, a requirement and a place in the specs.

## What it settled

| Decision | In short |
|---|---|
| Q11-A | FAITH acts after a yes, or under authority a person gave ahead of time. Whoever decides doesn't have to do every step after |
| D30 | The aim: every administrative and operational job that's legal, authorized and worth automating. People keep the consequential decisions |
| D31 | Seven separate jobs, from finding a problem to proving it's fixed. At least eight kinds of authority, with no fixed number |
| D32 | Authority depends on this action, patient, person and moment. Twenty-one factors, checked again right before acting |
| D33 | Nobody can give more authority than they have. Showing FAITH how isn't permission. FAITH drafts the rules and people approve them |
| D34 | Orders, schedules, documentation and claims worked through. The same rules everywhere else |
| D35 | Look for work that shouldn't exist, and automation nobody thought of. FAITH can ask for authority and never take it |
| D36 | Seven safeguards, twenty kinds of trouble and nine stages with their own proof |
| D37 | What automations do together, and whether each one is worth it on twenty-five criteria |
| D38 | FAITH's own Digital Twin, in the matrix with the others. Seventeen facts and twenty-five parts |
| D39 | FAITH knows when it doesn't know enough, when things changed, when it's the problem and what happens without it |
| D40 | FAITH never certifies itself |
| D41 | FAITH can cut itself back. Five things it never does |
| D42 | What FAITH is worth to the customer and to Vitalnote, with nothing private crossing |
| D43 | It shapes the whole product, and nothing limits it to the examples |

## Contradictions, and where each one stands

| What pulls apart | Where it stands |
|---|---|
| Authority follows proven reliability, and nobody has said who judges it or how much is enough | Needs you. **Question 12** (O48) |
| FAITH learns work from staff, and may take it over | Needs you (O46) |
| FAITH acts, and a person or company has to answer for it | Needs you and counsel (O47) |
| I said a person sends every claim. You separated authorizing from sending | Settled your way. Indiana already requires a person's review for some claims (HH-144). Whether a standing authorization could cover authorizing a claim is open (O11) |
| Routine schedule changes run alone, and federal rules make the clinical manager answer for assignments | My reading: automatic changes stay inside limits she approved in writing, and aide assignments always go to the nurse or therapist. Counsel has to confirm how far that goes |
| Authority given ahead of time, and no lasting access | Settled in the design. The authorization is a rule on file. Access for each action is made fresh, used once and thrown away |
| FAITH drafts its own protocols, and never gives itself authority | My reading: every draft marks what would be new and what FAITH guessed, and only someone who already holds that authority can sign it |
| Keep removing human work, and keep people able to do it without FAITH | My reading: practice is kept for jobs that can't wait |
| FAITH stops itself when it isn't safe, and stopping can hurt | My reading: each automation names who takes over before it starts |
| FAITH's twin includes Vitalnote's business, and findings can never see money | Settled in the design. Information flows one way, and the agency and Vitalnote see different views |
| Fewer approvals, and real oversight | FAITH watches for both and recommends a better structure. People change it |
| Edition 4 starts with one low-risk effect, and your destination is every legal activity | My reading: that's where the pilot starts, and authority grows with proof |
| Check everything all the time, and most agencies are small | My reading: how deep each check goes follows the risk. It needs real costs (O16) |
| FAITH improves itself, and a medical device can't change freely | Written in (HH-152) |

## Where I read between your lines

Change any of these if I got it wrong, along with the ones marked as my reading above.

- **Four ways to remove work, in this order:** stop it, combine it, redesign it, then automate it.
- **Money in scheduling.** It can break a tie between two schedules that serve patients equally well. It can't move a visit a patient needs.
- **What FAITH can't read counts as unknown,** and unknown goes to a person.
- **A protocol pauses** when its review date passes and nobody reviewed it, or when its owner leaves with no backup.
- **Sixty actions have a proposed starting place** in registers/ACTION-CATALOG.csv. None is approved.

## Through the whole product

You said this has to influence twelve parts of the architecture. Here's what changed in each.

| Part you named | What changes | Where |
|---|---|---|
| Digital Twins | FAITH's own twin is settled. The other five each gain something | specs/04, specs/13 |
| Comparison matrix | Seven new comparisons, such as allowed against proven and did against landed | specs/04 |
| Computational mechanisms | Permission is worked out apart from reasoning. Every mechanism's health is watched in FAITH's twin | specs/07, specs/13 |
| Governing intelligence | Nine new rows for acting on its own, and one proposed federal rule to watch | specs/03 |
| Authorization structure | Eight kinds of authority, twenty-one factors, fifteen situations and a last check | specs/12 |
| Workflow intelligence | What FAITH learns becomes a draft protocol that people approve | specs/02, specs/12 |
| Automation capabilities | The permission ladder is settled in principle, and sixty actions have a proposed start | specs/06, specs/12 |
| Discovery mechanisms | Work that can end, and automation nobody asked for | specs/12 |
| Financial intelligence | Nine separate reimbursement steps. Hours returned aren't savings until a payment stops | specs/08, specs/11 |
| Verification systems | Nine stages replace a single done. Unknown is its own answer. Fourteen new planted cases | specs/07, specs/12 |
| Engineering architecture | Fifteen new parts for whoever designs it later | specs/07 |
| Commercial model | Insurance, a named responsible party, practiced manual ways and a staff agreement before the first automatic action | specs/08 |

Four more parts changed along with them:

- **Sources.** Each connection has to give FAITH its own identity, a version to check against and a receipt. Electronic visit records join the list.
- **Displays.** Views for approving, for owning a protocol, for taking over and for seeing what FAITH can do today.
- **Judging and accountability.** FAITH's own part in a problem gets judged, and it says when it's the cause.
- **Your inventions.** Universal Gap Intelligence, Minimum Evidentiary Closure, Minimum State Closure and Live Reimbursement Gap Detection keep their names and meanings. Closing a gap can now include carrying out the fix.

## Where each area you named was updated

| You asked for | Where |
|---|---|
| Requirements | registers/REQUIREMENTS.csv, HH-304 to HH-344 from your answer, HH-143 to HH-152 from outside rules, and HH-211 settled |
| Architectural relationships | specs/00, specs/04, specs/13 |
| Computational specifications | specs/07 (fifteen parts), specs/12 (how an action moves), specs/13 (the twin) |
| Decision models | specs/12, registers/AUTHORITY.csv |
| Permissions | specs/06, specs/12, registers/ACTION-CATALOG.csv |
| Workflows | specs/02, specs/12, registers/UNNECESSARY-WORK.csv |
| Interfaces | specs/02 (screens), specs/06 (connections) |
| Verification methods | specs/12 (nine stages), registers/ACTION-TROUBLE.csv, a test for every requirement and 16 new measures (WM-49 to WM-64) |
| Dependencies | registers/DEPENDENCIES.csv (DEP28 to DEP31), ASSUMPTIONS.csv, RISKS.csv |
| Cross-references | specs/00, discovery/SCOPE.csv, registers/COVERAGE-MAP.csv |

## Missing pieces I found

- Nobody has asked a vendor for a test system or a receipt FAITH can look up later (DEP28).
- Each agency needs people with time to approve, take over and practice (DEP29).
- No outside program signs off on a single AI task today (DEP30).
- Each state runs its own electronic visit system, and the package never said it was required (DEP31).
- Insurance for automatic actions has to be shown in writing (DEP27).

## Earlier requirements and inventions

All 156 earlier requirements are still there. 52 were added: 41 from your answer, 10 from outside rules it brings in and 1 proposal. 23 were adjusted, most of them only to point at the new decisions. HH-211 moved from proposal to decision. specs/12 and specs/13 each list the earlier work they build on.

Some of this answer may be new invention. Ask patent counsel before anyone outside Vitalnote hears about it (FND-64).

## Unresolved

Three new open issues, O46 to O48, and what's left of O11. FINDINGS.md explains FND-50 to FND-64. QUESTIONS.md has the full list of decisions still to come.

## Next

Question 12 asks who decides FAITH is ready to do a job on its own.
