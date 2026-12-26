# What Question 12 changed

Checkpoint 0014 · 2026-12-23

You approved the two keys and put a much larger design around them. Triage of everything FAITH finds becomes a foundation for the whole product, and so does treating people's attention as something that runs out. The answer also takes in what was left over from Question 11. It's saved word for word in answers/Q12-2026-12-23.txt. registers/Q12-TRACE.csv splits it into 100 parts and ties all 172 written lines to a decision, a requirement and a place in the specs.

## What it settled

| Decision | In short |
|---|---|
| Q12-A | Two keys. Vitalnote sets the minimum for each capability, and the agency's authorized person decides whether to use it there. FAITH can ask for more and cut itself back. It can't expand itself |
| D44 | Every kind of rule kept apart, with its source, place, dates and versions. When something's unclear it goes to review, and FAITH never invents permission |
| D45 | Thirteen states for FAITH's own twin. FAITH gets compared with people doing the work and with doing nothing |
| D46 | Triage of everything, organization-wide. Eleven ways to handle a finding, and most of them bother nobody |
| D47 | Attention is limited. Weigh the person's real capacity first. Acting, telling and interrupting are three decisions |
| D48 | Thirteen parts in an explanation, inside the software people already use. Anyone can check it, challenge it and open what stayed quiet |
| D49 | FAITH judges its own alerts and goes back over what it kept quiet. Fewer alerts never win if real risks get missed |
| D50 | No single score and no climb through levels. Eleven facts before anything is turned on, and a good record alone isn't enough |
| D51 | The part that does the work never controls how it's judged. Every piece of work is accounted for |
| D52 | A person authorizes every claim, and a material change starts over. Scheduling, charting and protocols each keep their human part. The 60 actions aren't approved |
| D53 | Live Reimbursement Gap Detection compares twelve things and runs through all of FAITH's reasoning |
| D54 | Every change is judged across all the twins, together with everything else in motion |
| D55 | FAITH says when there isn't enough to do it all. Accepted, done, resolved and achieved are four proofs |
| D56 | Every automation creates a dependency. Know what people could still do by hand, weigh a stop, and practice |
| D57 | Watch for fading skill. Tell people six things when their work changes. Pace change |
| D58 | Someone is answerable first. Records anyone can rebuild. A confidential invention register |
| D59 | FAITH runs its own governance, pays for itself after every cost and works at any size |
| D60 | Every requirement becomes an engineering specification. No assumed access. Built and tested in simulation first |
| D61 | It all belongs to the one complete product. Nothing sits off to the side |

## Every requirement has a specification now

You asked for seventeen parts for every capability. I sorted the whole product into 61 capabilities and wrote a first draft of each one: specs/capabilities, with the same content in registers/CAPABILITIES.csv. Every one of the 284 requirements has a page that carries it. So do all 80 SHP items, all 60 actions, all 31 possible inventions and every item from your earlier package that carries forward.

Three registers sit under them:

- **registers/DATA-SOURCES.csv** lists 41 kinds of source data and labels each one verified, inferred, unavailable or needing outside confirmation.
- **registers/DATA-CONTRACTS.csv** defines nine records every capability shares, field by field.
- **registers/CONTRADICTIONS.csv** gathers all 55 conflicts since Question 8, with where each one stands.

They're drafts. Your decisions are in them, and the limits, owners and tests past that are mine. Writing them doesn't start engineering.

The links between capabilities give a build order in nine layers that doesn't loop (specs/07). It would replace the old chain of 160 assignments, once you approve it.

**What you told me to preserve, and where each one is now:**

| You named | Where it lives |
|---|---|
| Dynamic gauges and tactical heads-up displays | CAP-22, and CAP-23 for the embedded version |
| Multidimensional Digital Twins | CAP-11, CAP-12 and CAP-13 |
| Continuous documentation integrity | CAP-34 |
| Live Reimbursement Gap Detection | CAP-15 |
| Regulatory intelligence | CAP-07 and CAP-08 |
| Workflow discovery, framework ingestion, flowchart uploads, authorized observation and video-based reconstruction | CAP-26, and CAP-27 for what they turn into |
| Organizational intelligence | CAP-41 to CAP-48 |
| Real-time recommendations | CAP-16, CAP-18 and CAP-21 |
| Continuous outcome evaluation | CAP-44, CAP-45 and CAP-54 |

**The records you asked me to keep up:** this note is the impact analysis. Conflicts are in registers/CONTRADICTIONS.csv. Decisions still open are in QUESTIONS.md, with what waits on each. What each capability has to prove is on its page, in parts 8 and 17 and the table of what simulation can't show. registers/Q12-TRACE.csv and the capability column in registers/REQUIREMENTS.csv run the line from your words to the specification.

## Conflicts this answer created

Nineteen, all in the register. These are the ones that aren't finished.

| What pulls apart | Where it stands |
|---|---|
| Bother people less, and what FAITH holds may count as what the agency knows | Needs counsel, then you (O49) |
| Compare FAITH with doing nothing, and that may be research on people | Needs counsel, then you (O35) |
| Weigh where people are and how loaded they are, and don't watch them without notice | Rules are in. How far to go needs you (O36) |
| Two keys and separate duties, and one owner in every seat | Needs you (O43) |
| Automation removes positions, and the agency still has to cope without FAITH | FAITH shows the gap. Whether it ever recommends a cut needs you (O46) |
| A material change needs a new authorization, and nobody has said what's material | Needs you (O50). Until then FAITH stops for any change |
| Show FAITH inside the software people use, and some vendors bar AI or competitors | **Question 13** (O21) |

Two were my mistakes. My action list read like a ladder, and I had every unknown going to a person. Both are fixed.

## Where I read between your lines

Change any of these if I got it wrong.

- **Both keys apply to every capability,** even when a person approves each action. Letting FAITH do it without that approval is a separate yes.
- **A person authorizing each claim** closes the question I'd left open about a standing authorization. It can't cover that step.
- **"Applicable" financial implications** depend on the job. A director sees cost. A nurse never sees dollars beside a care or charting question.
- **Unknown means FAITH doesn't act.** Whether a person hears about it is a separate decision.
- **The simulated agency is approved** as the way everything gets built and tested. Building it still waits for you to authorize engineering.
- **Writing engineering specifications is documentation.** The consolidated rewrite stays paused, and nothing gets built.
- **Restarts take the same two keys.**
- **When two rules collide,** FAITH uses the stricter one if both can be met, and asks if they can't. That's a proposal for O05.

## Through every part you named

| You said to carry it through | What changed | Where |
|---|---|---|
| Requirements | 76 added and 48 adjusted. Each one now names its capability | registers/REQUIREMENTS.csv |
| Architecture components | Thirteen new parts, a shared floor for security, audit and recovery, and 61 specifications | specs/07, specs/capabilities |
| Data models | Nine shared records with 120 fields. Every fact carries its age, its origin and a date to check it again | registers/DATA-CONTRACTS.csv, specs/04 |
| Workflows | Triage before anyone hears. Coverage gaps, four proofs, nine events for a claim, seven labels on a protocol | specs/04, specs/10, specs/11, specs/12 |
| Interfaces | Thirteen-part explanations, six connections behind each gauge, three buttons on every screen | specs/02 |
| Integrations | Four labels, what an agency's own files can do, and routes to compare | specs/06 |
| Acceptance criteria | A test for each new requirement and one more for each capability. Thirteen new planted cases and ten kinds of scenario | specs/07, specs/capabilities |
| Engineering dependencies | Four dependencies, six assumptions and nine risks added | registers/DEPENDENCIES.csv, ASSUMPTIONS.csv, RISKS.csv |

The matrix gained seven comparisons. FAITH's own twin gained thirteen states. Nineteen measures were added, WM-65 to WM-83.

**Your inventions.** Universal Gap Intelligence, Minimum Evidentiary Closure, Minimum State Closure and Live Reimbursement Gap Detection keep their names and meanings. All four are in the confidential register beside 27 others that may be new, with your words, what I added and what your earlier package already had.

## What simulation can't settle

You asked me to bring you these instead of quietly shrinking the product. None is needed today. Each capability page names its own.

| Decision that will come to you | What only it can show |
|---|---|
| Letting a real agency in, under signed agreements | Whether real records are this messy and tired people still use it |
| Asking each vendor, payer and hospital for access | What their systems really send, accept and confirm |
| Choosing an independent reviewer for the results | Whether we fooled ourselves |
| Paying counsel to read the rules, the contracts and the state differences | Whether FAITH may do it |
| Naming clinicians, coders and a statistician who didn't build it | Whether the clinical, coding and number work is right |
| Having a broker read the policies, exclusions included | Whether anyone would pay if it went wrong |

## Missing pieces I found

- Vitalnote's key needs a qualified person, and nobody is named (O51, DEP32).
- Matching people to records was in version 0.4 and had dropped out of the living requirements. It's back (HH-161).
- The agency's own files go further than I thought, and some agencies have had their own copy of their chart database (FND-71, FND-72).
- Coverage and on-call lists are often on paper, and escalation depends on them (DEP35).
- Medicare gives one year to file, and the package never said so (HH-157).

## Earlier requirements

All 208 earlier requirements are still there. 76 were added: 66 from your answer, 9 from outside rules it brings in and 1 proposal. 48 were adjusted, most of them only to point at the new decisions. HH-205 and HH-212 moved from proposal to decision.

## Unresolved

Three new open issues, O49 to O51, and what's left of O05, O11, O26, O46, O47 and O48. QUESTIONS.md lists all 44 decisions still to come and what waits on each one.

## Next

Question 13 asks what FAITH runs on first.
