# Architecture ideas still open to review

Preserve the purpose behind these ideas. The founder requested consolidation and continuous matrix comparison. The following taxonomy, count and implementation technique have not been approved.

## Twin families proposed in the last design discussion

| Candidate family | Scope to account for even if regrouped |
|---|---|
| Patient | Clinical, functional, psychological, environmental, social and therapeutic needs, patient objectives, care, documentation and outcomes |
| Governing | Applicable laws, rules, professional guidance, contracts, authority and local policy by date and circumstance |
| Enterprise | Individual employees, roles, departments, branch structure, leadership, workforce, operations, resources, logistics, capacity and workflows |
| Financial | Revenue, costs, coverage, reimbursement, profitability, obligations, settlement, contracts and financial sustainability |
| External environment | Markets, referral networks, peers, competition, transport, community resources, demographics and outside dependencies |

Test whether evidence, compliance, quality, workflow, risk or other concepts need their own twin, a perspective on a twin or a derived comparison. Clinical and financial conclusions can use shared evidence without sharing decision authority.

## The 46 candidate representations from the last design discussion

| Group | Terms |
|---|---|
| Reality and evidence | Historical, baseline, actual, documented, reported, verified, inferred, unknown, conflicting |
| Necessity and obligation | Required, necessary, authorized, preferred, intended, prescribed, contracted, desired |
| Resources and execution | Available, allocated, committed, reserved, planned, scheduled, in progress, completed, confirmed, blocked, overdue |
| Futures and alternatives | Expected, predicted, counterfactual, simulated, currently attainable, potentially attainable, optimal, sustainable, degraded, recovery |
| Results and effectiveness | Realized, residual, improved, deteriorated, maintained, recurrent, unintended, emerging |

Examples of issues to resolve include the distinction between what people say and what is verified, the same event viewed at different points in time, a target with several legitimate alternatives and an outcome the software cannot observe. Some terms may be dimensions, evidence qualifiers or computed relationships rather than stored states. Do not implement a fixed 46-by-46 table by default.

## Matrix reasoning

Explore a directional comparison with an explicit subject, context, time window, units, governing versions, source identity, completeness, uncertainty, method and user action. Consider dependencies involving more than two variables, contention for shared capacity, conflicting objectives, unseen work, duplicate impacts and feedback. Evaluate which comparisons make sense. A measured zero, missing evidence, an inapplicable test and a conflict have different meanings.

Consider temporal graphs, sparse multidimensional representations, constraint satisfaction, incrementally recomputed dependencies, forecasts, scenario branches and comparison of feasible tradeoffs. Use the simplest defensible approach for each decision. Treat resource constraints as facts about feasibility. They do not erase needs. Model remaining time to start an intervention, competing tasks and the consequences of delay. Distinguish a useful lead from a proven causal explanation.

## Unresolved authority

Monitoring, guidance and organization-specific escalation are established directions. Whether software may change schedules, make assignments, send messages, write records, submit claims, or otherwise initiate external effects remains open by action and context. An observed workflow cannot grant permission. No operational permissions arise from this handoff.


## Proposed at checkpoint 0008

None of these is approved. Each needs your answer or a later decision.

**PRP-01 · Count referred patients as people waiting for care.** A staffing plan that opens room for referrals is also a plan about who gets seen sooner. Show who would wait, for how long and why, under the agency's acceptance policy. Part of Q08.

**PRP-02 · Judge priorities on outcomes the person who set them can't change.** Keep one fixed set covering patient results, time to care, staff strain, compliance and money. If FAITH scored a priority with that priority's own weights, every priority would look successful. Part of Q08.

**PRP-03 · Give every measure an explanation record.** Add fields for comparison group, responsibility, case mix, uncertainty, time left to act and what can still change. This is how D04 becomes something engineers can build.

**PRP-04 · Build a simulated agency before anything else is tested.** Patients, assessments, visits, staff, referrals, payers, claims and payments that behave like a real agency, with errors planted by people who don't build FAITH.

## Status after Question 8

| Proposal | Status |
|---|---|
| PRP-01 | Approved in Q08-A |
| PRP-02 | Approved in Q08-A. The fixed set of outcomes is now an independently governed one that can grow (D15, D18) |
| PRP-03 | Covered by your own words in the answer (D12, D17). Every field it proposed is in there |
| PRP-04 | Still waiting on you |
| Twin families above | A starting point only. No number is final (D18) |

## Proposed at checkpoint 0010

None of these is approved.

**PRP-05 · Hold FAITH to the same standard as leaders.** FAITH's predictions and advice go into the same protected history, where the customer can see how often it was right, wrong or harmful. Nobody at Vitalnote can change it. Without this, FAITH would be grading its own work.

**PRP-06 · Give staff a protected way to tell FAITH what the record misses.** Hidden work is easiest to find by asking the person doing it. Reports are checked and answered, and names go only to those who need them.

**PRP-07 · Name an authority above the top leader.** The leader sees a finding first and can answer it. After a set time it goes to the governing body, or to an outside reviewer when the leader and the governing body are the same person. This is Question 9.

## Status after Question 9

| Proposal | Status |
|---|---|
| PRP-05 | Settled by the answer (D23). FAITH's own work gets the same independence and the same protected history. Who checks it from outside is open (O39) |
| PRP-06 | Partly covered. Sources are protected (D21). Whether staff can report to FAITH directly still needs your yes |
| PRP-07 | Approved in Q09-A, with a window set by circumstances and a protective route that can go around the person involved |
| PRP-04 | Still waiting on you. Question 9 adds more cases it has to hold |

## Proposed at checkpoint 0011

Neither of these is approved.

**PRP-08 · Keep price apart from findings.** Price follows the size of the agency, in bands set once a year. Verified value gets reported and never billed on. This is Question 10.

**PRP-09 · Let the customer confirm the value.** FAITH can project value and gather the proof. The customer's own finance lead accepts, changes or rejects each item before it counts as verified. Without this, FAITH would be grading its own work a second time.

## Status after Question 10

| Proposal | Status |
|---|---|
| PRP-08 | Partly approved, for now. The value record stays a report and never sets the bill (Q10-A). Price by agency size and yearly bands weren't answered and move to O16 |
| PRP-09 | Still waiting on you. A report also has to be right, so someone at the customer should confirm it |

## Proposed at checkpoint 0012

Not approved.

**PRP-10 · Let FAITH work under standing orders.** FAITH can prepare anything and moves freely inside itself. It acts outside itself only when a person with authority says yes, one at a time or ahead of time through a standing order the agency signs for one exact, low-risk action. Signing, attesting, clinical judgment and sending claims always need a person. This is Question 11.

## Status after Question 11

| Proposal | Status |
|---|---|
| PRP-10 | Approved in Q11-A, with two changes in your words. FAITH can send a claim once a person has authorized it. Routine schedule changes inside approved limits can run by themselves |

## Proposed at checkpoint 0013

Neither of these is approved.

**PRP-11 · Two keys before FAITH works alone.** Vitalnote sets the least proof each kind of action needs and won't unlock it below that. Then the person at the agency who holds that authority decides whether to turn it on, and can ask for more. Coming back after a problem takes both keys again. This is Question 12.

**A starting place for 60 actions.** registers/ACTION-CATALOG.csv proposes who authorizes each one, what has to be true first, how to undo it and what proves it landed. It's my answer to what's left of O11, ready for you to change.

## Status after Question 12

| Proposal | Status |
|---|---|
| PRP-11 | Approved in Q12-A, inside a much larger design. The actual minimum for each kind of action is open (O48), and so is who at Vitalnote holds the key (O51) |
| PRP-04 | Settled by the answer (D60). The simulated agency is how everything gets built and tested before a live pilot, once you authorize engineering. Who judges whether it's real enough is open (O26) |
| The 60 actions | Not approved. Each one gets its own evaluation (D52, HH-377) |

## Proposed at checkpoint 0014

Not approved.

**PRP-12 · Start on what each agency already controls.** FAITH's first real connection is the files an agency can already produce: assessments, claims, payments, eligibility, schedules and payroll. Where an agency can get its own copy of its chart database, FAITH reads that too. It's read-only. Applications to chart vendors go in at the same time, so the slow yes is already on its way. This is Question 13.

**The drafts in specs/capabilities.** They carry your decisions. Everything past that, such as a limit, a number, an owner or a test, is my first draft and yours to change.

## Status after Question 13

| Proposal | Status |
|---|---|
| PRP-12 | Replaced by the answer. No first source decides what FAITH can do. Each agency starts with the richest source it's already allowed to use, and files made by hand are never a lasting plan (Q13-A, D74, HH-213, HH-451). Applications to vendors still need your OK, one at a time |
| The drafts in specs/capabilities | Still drafts. There are 68 now, and each one says what it needs to see |

## Proposed at checkpoint 0015

Not approved.

**PRP-13 · Keep what Vitalnote earns away from FAITH's advice about connections.** FAITH will tell agencies which connection is worth adding next, and Vitalnote may earn from setting one up or from a partner. The part that gives the advice never sees what we'd earn, and the screen says so whenever we'd earn anything. You already decided that what a customer pays never changes a finding (D19). This carries it over to advice (HH-214).

## Status after Question 14

| Proposal | Status |
|---|---|
| The twelve protections in Q14-BRIEF.md | Not approved. Each one went through your ten checks, and most came out reworded (registers/PROTECTIONS.csv, Q14-IMPACT.md) |
| The drafts in specs/capabilities | Still drafts. There are 74 now |

## Proposed at checkpoint 0016

Not approved.

**PRP-14 · The longer list.** Go from the twelve protections to the 39 in registers/PROTECTIONS.csv: the twelve reworded, one of them split in two, and 26 I'd left out. A yes to this approves the list to review and none of the lines on it. Those come one at a time, after a clinician, a pharmacist and counsel have corrected them (HH-215, HH-519).

**PRP-15 · Two people to loosen one, one person to tighten it.** Anyone with the authority can add a protection or make it stricter. Loosening or dropping one takes two people, one of them a clinician or counsel, a written reason and a waiting period. The week after a protection embarrasses somebody is the worst week to change it (HH-216).

**PRP-16 · Three names for strain.** Normal, stretched and crisis, each with its own signs and its own changes, agreed before the bad day. Hospitals plan for disasters this way (S327). Using it for one agency's bad Tuesday is my idea (HH-217).

## Proposed at checkpoint 0017

Not approved. These are the safety parts of the patient line (specs/17). You asked for the line itself, and the lines below are mine.

**PRP-17 · What a patient can change by herself.** The time of a visit, on that day or that week, when the clinician stays the same, the order is still met and no deadline is touched. Skipping a visit, changing the clinician or anything inside the hour goes to a person (HH-219, O60).

**PRP-18 · What FAITH may say back by itself.** A short list the agency and a clinician approved: who's coming, when, how to change it, what to have ready, when supplies come, how to stop and how to check that it's real. Symptoms, medicines and whether to worry go to a clinician (HH-220, O59).

**PRP-19 · Three safety lines for texts that send themselves.** A text goes out by itself only when nothing bad happens if it's never read. STOP ends all of them at once, with one last text that offers to keep visit times. And no refill text goes out until the medicine passes a check against her current list, with controlled medicines left to a person (HH-218, HH-221, HH-222).

## Status after Question 15

| Proposal | Status |
|---|---|
| The recommendation in Q15-BRIEF.md | Half of it is yours now. Whatever needs somebody qualified stays off until they're there (D106). You went past the rest: FAITH uses every authorized step, faster and wider, and calls people side by side when time is short (Q15-A, D105) |
| PRP-14 | Not approved. The list is at 42 now |
| PRP-17 | Not approved. You kept patients changing their own visits for a decision of its own (D112) |
| PRP-18 | Not approved. You kept clinical conversations FAITH has by itself for a decision of their own (D112) |
| PRP-19 | Not approved. One part is clearer: the emergency words can go by text, because a call and a clinician go at the same moment (HH-221, HH-585) |
| The drafts in specs/capabilities | Still drafts. There are 95 now |

## Proposed at checkpoint 0018

Not approved. You set the direction for all of these in Question 15. The lines below are how I'd do each one.

**PRP-20 · The night list.** What FAITH may do when nobody answers is one written page for each agency, agreed in daylight, with a name beside every row and a date to look at it again. FAITH uses everything on it and adds nothing. It works like a protocol book (HH-223, O62).

**PRP-21 · One emergency message.** The same short words for every possible emergency: call 911 now, don't wait for us, we're calling you. A phone call starts at the same time, in case she can't read or once wrote STOP. Picking between messages would mean deciding what's wrong with her (HH-224, O63).

**PRP-22 · Coverage that's been tested.** A name on a schedule doesn't count. Somebody who can act has to answer a test at a bad hour, without warning, and again after any change. As few tests as will prove it, spread around and paid as work (HH-225).

**PRP-23 · One name on it.** When several people are called at once, the first one to say what she'll do has it, and the rest are told by name to stand down (HH-226).

**PRP-24 · One at a time only while there's time to be wrong.** FAITH calls people in order as long as there'd still be time if every one of them failed. After that it calls everyone left, side by side (HH-227).

**PRP-25 · A yes belongs to one version of a visit.** If who, when, what or where changes in a way she'd care about, FAITH asks again. A new time inside the window she agreed to doesn't count as that. Ten kinds of change are worked out in registers/VISIT-STATES.csv (HH-228, O60).

**PRP-26 · The number belongs to the agency.** The agency's name goes on every phone number and account, and they leave with it. Vitalnote gives up some hold on its customers, and it's the right promise to make (HH-229).

**PRP-27 · The dispatch number where she lives.** Each patient's record keeps the ten-digit number for emergency dispatch in her county, tested before anyone needs it. A nurse who dials 911 from her own house gets her own county (HH-230).

## Status after Question 16

| Proposal | Status |
|---|---|
| The recommendation in Q16-BRIEF.md | Not chosen, and neither were the four alternatives. FAITH uses the clinical record, and it doesn't listen to calls (Q16-A) |
| The drafts in specs/capabilities | Still drafts. Nine of the sixteen communication pages read visit notes now |

## Proposed at checkpoint 0019

Not approved. You set the direction, and the line below is how I'd do one part of it.

**PRP-28 · One question about a call nobody charted.** A call on FAITH's line leaves the facts that it happened. When the chart shows nothing about a patient call by the end of the shift, FAITH asks the clinician once. After that it's a count she sees before anyone else does. How long to wait, and which calls need a note, is each agency's to set (HH-231).

## Where each open proposal sits at checkpoint 0020

None of these is approved. You asked for every open decision to be grouped by the rule that would settle it (D114), so each proposal that's still open now sits under one. A yes to the rule does what the last column says and nothing more. PRP-08 is here because its second half was never answered.

| Proposal | Rule | What a yes to that rule would do |
|---|---|---|
| PRP-06 | Rule 6 | Approved by a yes to the rule. Staff can tell FAITH what the record misses, and their names go only to people who need them. |
| PRP-08 | Rule 10 | The open half is approved by a yes to the rule: price by agency size, in bands set once a year. |
| PRP-09 | Rule 4 | Approved by a yes to the rule. The customer's own finance lead confirms value before it counts. |
| PRP-13 | Rule 9 | Approved by a yes to the rule. |
| PRP-14 | Rule 8 | A yes approves the list as the one to review. It approves no line on it. |
| PRP-15 | Rule 8 | Approved by a yes to the rule. One qualified person to tighten, two to loosen. |
| PRP-16 | Rule 5 | The rule says who calls an emergency and who ends it. The three names for strain are still yours to approve. |
| PRP-17 | Rule 3 | Same as OD-24. You kept it. |
| PRP-18 | Rule 2 | Same as OD-23. You kept it. |
| PRP-19 | Rule 3 | Approved by a yes to the rule. The three safety lines are the test applied to texts. |
| PRP-20 | Rule 3 | Approved by a yes to the rule as the way the list is made. Its rows are in OD-08. |
| PRP-21 | Rule 2 | Approved by a yes to the rule. One message for every possible emergency. The words themselves are in OD-09. |
| PRP-22 | Rule 5 | Approved by a yes to the rule. A name counts after an answered test. |
| PRP-23 | Rule 5 | Approved by a yes to the rule. The first person to say what she'll do has it, and the rest are told by name. |
| PRP-24 | Rule 5 | Approved by a yes to the rule. In order while there's time for every call to fail, then everyone at once. |
| PRP-25 | Rule 3 | Approved by a yes to the rule. |
| PRP-26 | Rule 9 | Approved by a yes to the rule. Telecom counsel still goes first (CON-139). |
| PRP-27 | Rule 3 | The dispatch number for where she lives goes in her record. County dispatch centers have to supply and confirm them. |
| PRP-28 | Rule 6 | Approved by a yes to the rule. |

## Where each open proposal stands at checkpoint 0021

Cody confirmed the ten rules on 2026-12-24 (D118), so each proposal a rule covered is approved as that rule's section in RULES.md described it. PRP-14, PRP-17 and PRP-18 take their answer from answers 2 and 3 (D119, D120), and for PRP-17 that answer differs from the proposal: she asks, and a scheduler confirms. None of this approves an action, a message or a protection for use with a real patient.

| Proposal | Rule | Where it stands now | What is left |
|---|---|---|---|
| PRP-06 | Rule 6 | Answered by the rule | Nothing |
| PRP-08 | Rule 10 | Answered by the rule | Nothing |
| PRP-09 | Rule 4 | Answered by the rule | Nothing |
| PRP-13 | Rule 9 | Answered by the rule | Nothing |
| PRP-14 | Rule 8 | Answered in part by the rule. The rest comes from the ten answers. Answer 2: the longer list is the list, and all 42 lines are on for the made-up agency | Nothing |
| PRP-15 | Rule 8 | Answered by the rule | Nothing |
| PRP-16 | Rule 5 | Answered in part by the rule. The rest comes from the ten answers. No answer names them. Normal, stretched and crisis stay as working names on the made-up agency | Nothing that blocks. The three names are working names you can change |
| PRP-17 | Rule 3 | Answered in part by the rule. The rest comes from the ten answers. Answer 3: she asks, and a scheduler confirms | Nothing |
| PRP-18 | Rule 2 | Answered in part by the rule. The rest comes from the ten answers. Answer 3: approved messages only in the first version | Nothing |
| PRP-19 | Rule 3 | Answered by the rule | Nothing |
| PRP-20 | Rule 3 | Answered by the rule | Nothing |
| PRP-21 | Rule 2 | Answered by the rule | Nothing |
| PRP-22 | Rule 5 | Answered by the rule | Nothing |
| PRP-23 | Rule 5 | Answered by the rule | Nothing |
| PRP-24 | Rule 5 | Answered by the rule | Nothing |
| PRP-25 | Rule 3 | Answered by the rule | Nothing |
| PRP-26 | Rule 9 | Answered by the rule | Nothing |
| PRP-27 | Rule 3 | An outside person | The outside party has to act. The rule says how |
| PRP-28 | Rule 6 | Answered by the rule | Nothing |
