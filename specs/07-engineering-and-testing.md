# 7. Engineering and testing

Living draft, checkpoint 0030. **Start from specs/25,** the build package, which has the order to build in. Covers F12. **Engineering is not authorized.** This file describes what the work would take.

## Settled

- FAITH has to be pilot-ready at the finish, built and tested with simulated and public resources, and it has to account for reality (D02).
- You decide on live access and independent validation. I bring you specific proposals (D03).
- Simulated evidence and real outcomes never mix (F12).
- When the product is ready to engineer and this repository is complete, everything moves into the GitHub repository and full engineering begins (D10). You declare both.
- Every requirement becomes a concrete engineering specification, seventeen parts for each capability (D60, HH-404). The first drafts are in specs/capabilities. Writing them is documentation and doesn't start engineering.
- The complete product is built and tested with public, synthetic and simulated resources before a live pilot (D60, HH-406).
- Nothing unverified gets called complete, and nothing gets dropped quietly (D60, HH-407).
- The simulated world runs on the same design as the real product, so a stand-in can be swapped for a real connector with nothing else changed (D77, HH-460).
- Working with any system is part of the whole product. It's carried through every part, with twelve living records (D81, HH-473).
- Twenty security controls apply to every connection (D75, HH-454).
- Eleven mechanisms get engineered, each with a specification and proof of its own (D90, HH-517). First drafts are in specs/16.
- FAITH is tested under seven more conditions, including things nobody has seen and problems with no good answer (D90, HH-518).
- Communication is one service with an event record at the center, every company behind it can be swapped, and it's tested when FAITH is wrong, people are wrong, outside information is wrong, nobody answers and several things break at once (D110, D111, HH-608 to HH-619).

## How the specifications are set up

registers/CAPABILITIES.csv holds 107 capabilities, and specs/capabilities has a page for each. Every requirement has one page that carries it and often several more that serve it. The seventeen parts are yours: source data, whether we can really get it, integrations, permissions, data contracts, processing logic, dependencies, validation, decision boundaries, failure conditions, user experience, exceptions, monitoring, security, auditability, recovery and acceptance tests.

Question 13 adds a section on what the capability needs to see: the least it can work with, what full strength takes, where else to look, how late is too late and how the information gets checked (HH-449). It ends with what would happen under six information conditions.

Then each page has the eleven facts that have to be settled before anyone turns the capability on (HH-368), and a table of what simulation can show beside what needs a real agency, granted access, an independent check or a licensed professional.

**Thirty-five shared records.** Every capability reads and writes the same thirty-five, so parts built by different people still fit together. registers/DATA-CONTRACTS.csv defines all 464 fields, 16 of them added while it was being built. Question 14 added four, and new fields on Finding, Message and Result. The patient line added a Contact, a Conversation and a Visit time. Question 15 added six. Cody's document of 2026-12-24 added the last ten.

| Record | What it holds | The field that matters most |
|---|---|---|
| Fact | One thing somebody or some system said, with up to eleven times on it | Where it was first written, so copies count once |
| Rule | Exact words, kind, reach, dates and tests | What the text doesn't settle |
| Finding | What's happening, for whom, how sure and how long is left | Who has to be told, whatever FAITH does |
| Option | One way to respond, with who gains and who carries the risk | The last moment it can still be chosen |
| Permission | Both keys, the limits and what has to stay true | Who takes the unfinished work |
| Action | One thing done once, from request to proof | The outcome, with unknown as an honest answer |
| Result | What happened compared with what was expected | Proof from outside the part that did the work |
| Prediction | A saved range with a date to check it | What would prove it wrong |
| Message | What FAITH told someone, and what they did | Whether it was needed |
| Connection | One ability of one connection, its state, limits and owner | When it last really worked |
| Translation | The source's words, FAITH's version and how close the match is | What was lost on the way |
| Match | Which records are about the same person, visit or thing | How to undo it |
| Protection | One danger, the duties that go with it and what counts as handled | Who approved it. A draft can't load |
| Earlier work | Something already done that may have dealt with a problem | Six answers, with can't tell allowed |
| Window | The result needed, eight kinds of time and the latest useful start | What's lost at each step of waiting |
| Cause | What a group of problems share, and what would stop them | The ones it doesn't explain |
| Contact, Conversation, Visit time | How to reach someone, one thread, and one agreed time (specs/17) | Proof of her yes |
| Confirmation | One yes to one version of a visit | Which version it was for |
| Communication event | One thing that happened to a message, at one stage | What proves it |
| Promise | What somebody said they'd do | Who has it, with nobody yet as an honest answer |
| Coverage | One way in, at one hour, and who can really answer | The last test nobody was warned about |
| Emergency | One possible emergency, minute by minute | Whether help has her, and how we know |
| Outside request | One thing asked of someone outside | What's still owed |
| Visit entry, Note section, Note line, Note version | A visit note, from what was said to what was signed (specs/22) | The entries under each sentence |
| Function comparison | Ten items against what's expected | When it was first shown, never before the score |
| Skilled need on a patient, Need line | Why we're there, and what's still needed (specs/24) | What will close it |
| Referral, Referral check | The packet, and the ten checks on it (specs/23) | The page behind each answer |
| AI call | One use of a model | The month's total after it |

**A floor under all of them.** Pages list only what's different. These hold everywhere:

- **Security.** One customer's data never touches another's. Every person and every part of FAITH has its own identity and the least access that works. Data is encrypted when it's stored and when it moves. Passwords, keys and patient details never land in a log.
- **Audit.** Every read of patient data, conclusion, message, permission and action is written down with who, what, when, which version and why.
- **Recovery.** Start again from the last confirmed point. Look up anything that may have reached the outside world before repeating it. Compare counts before and after.
- **Testing.** Known answers planted by people who didn't build the part. Cases on both sides of every limit and date. The good outcome and the bad one.

## What Question 8 asks of the architecture

These are requirements for whoever designs it later. None of them is a technology choice.

| Part | What it has to do | Requirement |
|---|---|---|
| Open lists | Twins, conditions, measures, relationships, areas, time ranges, roles, limits, objectives, methods and signals are entries with an owner, definition, version, dates and evidence. Adding one changes no code and no earlier result | HH-068 |
| Purpose records | Every objective stores what it's for, what it assumes and what would prove it wrong | HH-035 |
| Protected history | Results, evidence, warnings and predictions can be added to and never changed. Corrections sit beside the original. Changes made in the source system after the fact are flagged | HH-061 HH-065 |
| Separate duties | Whoever is being judged can't administer the record that judges them | HH-061 |
| Work only on what changed | One new fact updates what depends on it and nothing else. Comparing everything with everything would never finish | HH-010 HH-011 |
| Many futures at once | Several options can be simulated side by side without touching the live record | HH-031 HH-046 |
| Separate areas | Patient harm, dollars, staff strain and compliance are never folded into one score | HH-025 HH-059 |
| Counting the search | The system records how many patterns it looked at, and keeps data aside to confirm what it finds | HH-056 |
| Removal that leaves proof | Patient data can be returned or destroyed at contract end while the history still checks out | HH-134 |

## What Question 9 asks of the architecture

Requirements again, with no technology chosen.

| Part | What it has to do | Requirement |
|---|---|---|
| Findings that can't see rank or price | The part that makes a finding never receives rank, ownership share, contract size, invoices or renewal dates as inputs. Routing uses them afterward | HH-069 HH-302 |
| Structure map | People, seats, duties, delegated authority, ownership and conflicts are dated records. One person in two seats on the same route is flagged | HH-071 |
| Finding record | One finding keeps its evidence, route, window, answers, second look, handoffs, fix and results together, from start to finish | HH-074 HH-075 HH-095 |
| Protected sources | Who raised a concern is stored apart from the concern, with its own access. Counts, timing, wording, exports and logs are tested for leaks | HH-077 |
| Trail of changes | Settings, calculations, overrides, disputes, access, administrative decisions, corrective actions and data feeds each leave who, when, why and what it moved | HH-083 |
| Two approvers at Vitalnote | A change to a shared rule or formula needs a second person. Support staff can't change a customer's findings | HH-082 |
| Advice and judging kept apart | The part that judges a result doesn't take the word of the part that gave the advice, and the result says who recommended it | HH-206 |
| Search beside the warning | Each problem starts a search for a better way without holding up the warning | HH-076 HH-085 |
| Walls between customers | One customer's private rates, wages, plans and strategy never reach another's advice, even in trained models | HH-133 |
| Value record | Every claim of value has a stage, a proof, one home for each dollar and the name of whoever confirmed it | HH-098 HH-210 |
| Cost by capability | Compute, storage, licenses, support and setup time are counted for each capability and customer | HH-301 |

A conflict check can look simple and still leak. If intake is told "three findings were hidden from you," they know something happened. The test is what each person could work out, and Edition 4 already requires it (Ed4-G06).

## What Question 11 asks of the architecture

Requirements, with no technology chosen.

| Part | What it has to do | Requirement |
|---|---|---|
| Permission kept apart from reasoning | A separate part decides what's allowed, with fixed logic. The part that reasons can ask it and can't change it. Words in a document can't reach it | HH-342 HH-307 |
| Permission records | Who gave it, for what, within which limits, until when, and who covers for them. A change takes effect right away, including for work already in line | HH-309 HH-310 |
| One-time permits | Each action gets its own short permission after the last check. Nothing FAITH holds opens a door by itself | HH-308 |
| Last check | Reads the patient, the evidence, the version, the permission and the rule again, right before sending. If it can't read one, it stops | HH-308 HH-307 |
| Stage tracking | Nine stages for every action, each with its own evidence, unknown included | HH-324 HH-325 |
| One effect | An action has one identity from request to result, so a retry can't become a second action | HH-325 |
| Half-finished jobs | Every job knows its parts, how to undo each one and who could be hurt by a mismatch | HH-326 |
| Volume control | Limits on number and pace for each protocol, office, person and system. One count of messages for each person across every feature | HH-327 HH-147 |
| Stop controls | Stop one item, one protocol, one connection, one agency or everything. Each stop starts the manual way | HH-340 |
| FAITH's own identity | Its own name in every system, with the person it acted for | HH-149 |
| FAITH's own twin | Seventeen facts and twenty-five parts, fed by evidence FAITH can't write | HH-331 to HH-333 |
| Outside monitor | Runs apart from FAITH, so one failure can't silence both. It notices when FAITH's self-check stops, freezes or drifts | HH-338 |
| Change finder | Any change in a rule, field, model, payer method or connection lists every ability that depends on it | HH-335 |
| Protocol drafting | Turns policies, diagrams, recordings and history into a draft with its sources, its guesses and what would be new | HH-312 |
| Two views of the twin | The agency's and Vitalnote's, built so neither one leaks into the other or into findings | HH-344 HH-302 |

A standing authorization is only a rule on file. The access for each action is made fresh, used once and thrown away.

## What Question 12 asks of the architecture

Requirements, with no technology chosen.

| Part | What it has to do | Requirement |
|---|---|---|
| Triage | Runs before anything reaches a person, saves why each finding was handled the way it was, and can be rerun on past days | HH-351 HH-352 HH-365 |
| Protected lines | Required notices, legal duties and safety thresholds sit where triage can read them and can't change them | HH-156 HH-366 |
| Capacity estimate | Works from the schedule first, keeps personal detail out of performance records and forgets location once its purpose ends | HH-155 HH-357 |
| Three separate decisions | May FAITH act, must someone be told and should they be interrupted come from three parts that can't stand in for each other | HH-359 |
| Origin of every fact | Follows a fact back through every copy to where it was first written | HH-371 |
| Expiry | Every stored fact has a date or condition that sends it back for checking | HH-354 |
| Work ledger | Counts what came in and where each piece ended, in eight places that have to add up | HH-373 |
| Locked criteria | How something will be judged is fixed before it runs, out of reach of the part being judged | HH-370 |
| Two keys | No action runs without both current, and either one stops it at once | HH-212 HH-345 |
| Comparison groups | Branches can start at different times, so there's something fair to compare with | HH-350 |
| Dependency map | For each job, what it leans on, how long it can wait and who can do it by hand | HH-387 HH-388 |
| Stop planner | Works out what stopping would do before it stops, unless someone could be hurt | HH-390 |
| Evidence that gets reused | Reviews carry the conditions they were true under, so they can be reused honestly | HH-400 |

## What Question 13 asks of the architecture

Requirements, with no technology chosen.

| Part | What it has to do | Requirement |
|---|---|---|
| Connection layer | The only part that knows any vendor by name. Everything inside works from FAITH's own picture | HH-413 |
| Connector definitions | Software can read what each connector does, needs, costs and can't do, and refuses anything outside it | HH-418 |
| Contract tests | Every connector and every stand-in passes the same tests, rerun whenever either side changes | HH-419 HH-460 |
| State for each ability | Reading, drafting, adding, changing, sending and undoing each carry one of twelve states, with proof and a date | HH-437 HH-463 |
| Original and translation together | The source's words are kept beside FAITH's version, with the version of the match | HH-421 |
| Eleven times | Every event keeps the times it was given, and unknown where it wasn't | HH-431 |
| Replay | Late news goes back to where it belongs in time, and everything that leaned on that moment is worked again | HH-433 HH-435 |
| A check on what could be seen | Runs before any finding about something missing | HH-429 |
| Support states | Worked out again within minutes of any change in a source, a permission or a proof | HH-450 |
| Outside words can't reach the controls | Text from documents, messages and other AI is marked as outside and can't touch instructions, permissions or actions | HH-455 HH-342 |
| Limits that travel | Restrictions stay attached to a record through every copy, search and export | HH-456 HH-166 HH-167 |
| Walls between connections | One connector failing, flooding or getting broken into can't slow or reach another | HH-457 HH-454 |
| Queues that survive | Waiting work lives through a crash and goes again without counting twice | HH-458 |
| Sealed approvals | What was authorized is sealed, and what leaves is compared with it | HH-438 |
| Work on the device | Holds only that person's patients, encrypted, for a limited time | HH-435 |
| Second suppliers | FAITH's own hosting, AI models, texting and maps can each be replaced, or run on less | HH-467 |

**Twenty controls on every connection.** registers/SECURITY-CONTROLS.csv has your twenty in your order, with what each one means at a connection and how it's tested. registers/CONNECTION-THREATS.csv works through 22 ways someone could use a connection to get in, from a stolen key to a caller who sounds just like the nurse. Anyone who tests a connection starts from that list (HH-454).

**The keys are the crown jewels.** FAITH would hold a sign-in for every system at every agency. One break-in could open all of them. So each connection has its own key, held in a vault, short-lived where the vendor allows it, and never shown to a person or to the part of FAITH that reasons (RSK-55).

## What Question 14 asks of the architecture

Requirements, with no technology chosen.

| Part | What it has to do | Requirement |
|---|---|---|
| Protection store | Holds every line with its three names. The part that uses the lines can't change them, and a draft can't load | HH-483 HH-519 |
| Six-answer check | Runs before anything counts as handled. FAITH's own confidence isn't one of its inputs | HH-478 |
| Two clocks on both sides | When the danger began and when FAITH heard, when the fix happened and when FAITH heard | HH-481 HH-431 |
| Watch on every closed problem | A new fact that touches a closed one opens it within the same pass | HH-482 HH-007 |
| Window engine | Works backward through eight times, reruns on every change and says which times are guesses | HH-494 HH-495 |
| Speak-up timer | Fires at the latest useful start whatever else is still running | HH-479 HH-496 |
| No score to ask for | Thirteen answers stay separate all the way to the screen. No part may add them up | HH-491 |
| Whole-plan comparison | Sets plans side by side when urgent work passes the people there are | HH-500 |
| Attention ledger | One count, for each person, of what every part of FAITH is asking today | HH-504 HH-327 |
| Problem and message kept apart | Nine facts in two sets, each with its own evidence | HH-505 |
| Ratchet | Software can raise a protection. Only named people can lower one, and never below the minimum | HH-489 HH-484 |
| Judgment log | Told, quiet or missed, tied to what happened | HH-510 |
| Sample picker outside FAITH | Chooses which silences a person reads. FAITH can't see which ones ahead of time | HH-513 |
| Replay of one day | Rebuilds what was known at any hour, with nothing that came later | HH-512 HH-061 |
| Step-back switch | Hands a problem to a named person, confirms they have it, then goes quiet | HH-522 |

## What the patient line asks of the architecture

Requirements, with no technology chosen (specs/17).

| Part | What it has to do | Requirement |
|---|---|---|
| Registration listener | Notices a new patient or a changed detail from any source, once | HH-524 |
| Yes ledger | Keeps the words she saw, her answer, the time and the number. Nobody can edit it | HH-191 |
| Last look | Checks nine things the second before any text goes: still ours, not in the hospital, alive, same time, same number, still wanted, right hour, right language, not told already | HH-526 HH-532 |
| Is it routine? | Won't let a text go out by itself until someone has written down what happens if it's never read | HH-221 |
| One queue for each patient | Every part of FAITH that wants to write her goes through it, and the chart's own texts get counted too | HH-527 HH-147 |
| Hidden numbers | Connects a clinician and a patient without either one's own number showing | HH-528 |
| One thread | Every text, call and picture in order, tied to what it's about | HH-529 |
| Three-way time | A visit time stays unconfirmed until three separate answers match | HH-532 |
| Holds that let go | Two patients can't be offered the same hour, and an unanswered offer frees itself | HH-530 |
| Danger first | Runs before any other reading of a reply, in every language it takes, and can't be switched off for speed | HH-533 |
| Stop that sticks | One stop reaches every part of FAITH and the texting service before the next text can leave | HH-218 |

## What Question 15 asks of the architecture

Requirements, with no technology chosen. specs/20 has the parts, the records, the fourteen functions and the numbers to test against.

| Part | What it has to do | Requirement |
|---|---|---|
| Event record | Every message, call, fax and tap is written down before FAITH acts on it, and tied to twelve things | HH-610 |
| Eleven stages | Each stage needs its own proof. No part may skip one because the next looks likely | HH-596 |
| Promise record | One record of who said they'd do what, read by every twin and every screen | HH-541 HH-600 |
| Versions of a visit | A yes is tied to one version. A change decides whether it still counts | HH-552 HH-553 |
| Emergency path | The fewest parts in FAITH. It runs when the rest is down, on fixed words and a saved route | HH-585 HH-586 |
| Help has her, or not known | A separate state that only four kinds of proof can change | HH-587 |
| Side by side or one at a time | Worked out from the time left and the number of people, every time | HH-590 |
| Coverage record | Fed by surprise tests. Anything that needs a person asks it first and stays off when the answer is no | HH-591 HH-592 |
| Swappable companies | One shape for a message, a small connector for each company, the same tests for all of them | HH-609 |
| Last check on what waited | Every message carries when it expires and what has to still be true | HH-613 |
| Privacy table | Decides which way information may go before it's sent, and labels travel with the message | HH-615 |
| Four kinds of record | A message can't become an order, a note or a signature without the person whose job that is | HH-616 |
| Places FAITH can't look | Staff talk about pay and working conditions never reaches a screen, a count or a model | HH-904 |
| What a call leaves | Who, when, how long and whether anyone picked up. No sound and no transcript is ever made of a call between people | HH-623 |
| Where the facts come from | Every communication part reads the clinical record through the connection layer, and says which gap it closes | HH-624 |

## Twelve living records

You named them (D81), and each one keeps growing. Change one vendor's terms and it should show up in all twelve (HH-473).

| You asked for | Where it is | Today |
|---|---|---|
| Vendor registry | registers/VENDORS.csv, registers/SYSTEM-KINDS.csv, registers/WAYS-IN.csv | 170 vendors and products, 33 kinds, 42 ways in answered |
| Interface specifications | registers/INTERFACES.csv | 74 connections |
| Connector development framework | registers/CONNECTOR-DEFINITION.csv, registers/CONNECTION-STATES.csv, registers/CONNECTION-METHODS.csv, specs/06 | 30 facts, 12 states, 27 methods |
| Canonical data model | registers/DATA-MODEL.csv, registers/DATA-CONTRACTS.csv, specs/14 | 53 kinds of thing, 464 fields |
| Terminology mappings | registers/TERMINOLOGY.csv, registers/SOURCE-AUTHORITY.csv | 30 code sets. The matches themselves come later |
| Data dependency matrix | registers/DATA-DEPENDENCY.csv | One row for each of 107 capabilities |
| Integration capability matrix | registers/INTEGRATION-MATRIX.csv, registers/REIMBURSEMENT-PATHS.csv | 59 kinds of information by nine ways in |
| Failure-mode analysis | registers/FAILURE-MODES.csv | 49 failures |
| Simulation specifications | registers/SIMULATION-SPECS.csv | 84 parts |
| Acceptance tests | registers/CONNECTOR-TESTS.csv, registers/REQUIREMENTS.csv | 23 connector tests, and one test for each of 670 requirements |
| Production activation requirements | registers/ACTIVATION.csv | 49 steps |
| Implementation documentation | specs/15 | First draft |

**Eight checks FAITH can't skip or grade for itself (HH-370).** Separate ways to verify. Criteria nobody inside the work can change. A second method. Going back to the original source. Looking for evidence against. Saying how uncertain it is. Independent testing. People with the authority to say no.

**Anyone with the right to ask can rebuild what happened (HH-397)** from ten things: the sources, the rules, the permissions, the reasoning, what was recommended, what was done, what the other side said back, what people changed, how it turned out and what was fixed.

**Releases.** A change to a shared rule, model or protocol goes to a few places first, gets watched and then widens. One stop reaches everywhere (RSK-36). If a function turns out to be a medical device, it changes only inside a plan the FDA reviewed (HH-152).

## What it takes, in order

1. **Agree on the product.** This repository, finished and approved by you.
2. **Name accountable people.** Coding agents can write and test. Someone has to answer for security, clinical content, privacy, payment rules and release (ASM-12).
3. **Build the simulated agency** (HH-205, HH-406). Nothing else can be tested honestly without it.
4. **Build the rule base** from the actual rule text, with dates, and prove it with cases on both sides of each date.
5. **Build evidence, twins, matrix and gap logic** against the simulated agency. Run the same facts with different people and contracts from the first day, so bias is caught before anything depends on it.
6. **Build one role at a time**, starting with the role that feels the most pain, and test it with people who do that job.
7. **Connect to one real source.** Practice systems first, where a vendor has one. Then the richest source the first agency is already allowed to use (HH-213), under a signed agreement.
8. **Prove security, privacy and recovery** before any patient data. Agreements come first (DEP10).
9. **Run silently** beside a real agency. Every automatic action is prepared and none is sent, so FAITH's record starts before its authority does. FAITH predicts, nobody acts on it, and the results are compared. Edition 4 already requires a staffed safety route for urgent patient concerns during this step (Ed4-V10). Findings that start a legal clock need one too, agreed before the run starts (O33). So do findings that need a protected route.
10. **Run with supervision** in one agency, with both keys turned for each capability and a person approving each action, then repeat at a second one to show it wasn't luck. Doing a kind of action without that approval is its own decision and takes both keys again (HH-212). What Vitalnote's minimum is for each kind of action is still to be written (O48).
11. **Scale**: support, monitoring, state differences, cost per patient and upgrades without custom code.

Steps 7 to 11 each need your explicit authorization, along with the agreements the law and partners require.

## Public resources that work today

| Resource | Use | Limit |
|---|---|---|
| OASIS-E2 specifications and the CMS validation tool (S30) | Check format and logic of every assessment | Can't tell whether an answer matches the patient |
| CMS payment grouper v08.0.27 and past versions (S29) | Confirm payment groups by date | Rates come from the rule |
| Public agency quality, survey and value-based purchasing files (S32, S33, S284) | Benchmarks and market view, by agency, state and nation | Each quarter, seven to ten months behind (S285) |
| Public agency use, cost, ownership and county files (S96 to S99, S280) | Comparable organizations, visits by payment group and unmet need | Original Medicare only for use and supply. Two years behind for use, longer for costs |
| Public specifications for claims checks, visit verification and hospital charts (S227, S228, S274) | Building real connectors against real documents | Practice systems need a sign-up, which waits for your OK |
| CMS synthetic claims (S31) | Shape of Medicare claims | Only 6,215 home health claims, not realistic |

I found no public synthetic OASIS set. CMS offers a research file with every 30-day home health period in the country, visits and assessment items included. It takes a study plan CMS approves, the results have to be published and the rows have to be destroyed (S281, S282). That would need your approval and counsel's reading.

## The simulated agency

It exists now, in data/made-up-agency (D148), and specs/25 says how to use it. This was the first proposal for what it has to contain (O26), and registers/MADE-UP-AGENCY.csv says what's in it:

- Patients with histories, goals, homes, caregivers and changing conditions.
- Complete OASIS assessments, notes, orders, refusals and corrections.
- Staff with skills, territories, pay types, sick days and limits.
- Referrals, some accepted, some declined, with what happened afterward.
- Medicare, Medicare Advantage, Medicaid and commercial payers with different terms.
- Claims, payments, denials, reversals and audits.
- Errors planted by people who don't build FAITH, so nobody can teach to the test.
- Unpaid evening work, private workarounds and a task only one person knows.
- A growth target that hits its number and hurts the agency.
- Four kinds of false good news: unpaid hours, postponed costs, harder patients turned away and work moved to another team.
- Limits that are real and limits that are only habit.
- A leader who acts on warnings and one who ignores them.
- People who were declined, with what really happened to them.
- Pure noise, to count how many false patterns FAITH reports.

Question 9 adds:

- An owner who holds every seat, and a governing body that approves everything without a question.
- A leader who's right while FAITH is wrong, because a file is missing.
- A concern raised by someone on a team of three, and a manager who tries to find out who it was.
- A nurse who loses shifts after she reports, and another whose schedule changes for an ordinary reason.
- A medical director paid more as referrals rise.
- A payer that has underpaid one service for six months.
- An agency too cautious to grow, with every measure looking fine.
- A strength nobody has noticed.
- A purchase that would end the seller's Medicare agreement.
- An improvement FAITH caused, and one that would have happened anyway.
- Two customers in the same county, one with an overdue invoice.
- A fix that gets marked complete with nothing changed.

Question 11 adds:

- A patient admitted to the hospital four minutes after a visit change is approved.
- A policy, a flowchart and a recording that disagree about who can approve something.
- A director who leaves with six standing authorizations in her name.
- Two patients with the same name and birth year.
- A fax number that now belongs to another clinic, and a fax service that reports success.
- A claim that goes out as the connection drops.
- A chart vendor that renames a field overnight, and another that changes how everyone signs in.
- 900 correct reminders due at the same minute.
- A referral with an instruction hidden in it, telling FAITH to approve its own request.
- An automation that saves less than it costs, on a dashboard that says otherwise.
- A manager with 200 approvals a day and three wrong ones mixed in.
- FAITH's own score rising because the part that scores it is broken.
- FAITH switched off for a day with no warning, and the chart system down for three.
- A report nobody opens, and a form that looks like a duplicate and is required by a payer.

Question 12 adds:

- Ten thousand ordinary findings with six slow, serious ones hidden among them.
- 200 charts that go wrong at once because one feed broke, with one visit due that night.
- A wrong dose copied through four systems that all agree.
- A nurse with a full day, a dead phone and the only license that fits.
- An honest charting question whose true answer lowers payment.
- A claim changed one hour after someone authorized it.
- Two approved automations that undo each other.
- An agency that cut two office jobs in spring, on the day everything goes down.
- Staff who approve 50 things a day, with one planted mistake.
- A week with seven required visits and hours for five.
- A capability with 400 good results on easy cases and none at night.
- A vendor that ends access on 15 days' notice.
- A leader on vacation, a backup who's part of the problem, and a holiday weekend.

Question 13 adds:

- Four charts that say the same thing in different words, and one agency with no chart connection at all.
- Six information conditions for the same month: everything connected, limited access, late, a database copy, a direct connection, and a week when things go wrong (HH-470).
- Your seventeen connection conditions, one at a time and stacked, from delayed syncing to several failures at once (HH-461).
- A tablet that's offline for nine hours while the office changes the plan.
- A tablet with the wrong time on it.
- A connection that stays green and sends nothing.
- A patient who needs two people to stand and walks by herself, so FAITH can show it knows that's not a contradiction.
- An ambulance crew that helped someone up and left, and nobody told the agency.
- A visit note an AI wrote, with one wrong dose copied from the referral.
- Two identical branches, one with a live feed and one on daily files.
- A vendor that comes back from an outage and won't accept FAITH's old sign-in.
- An agency that changes charts in the middle of 200 open stays.
- A state that won't let one kind of record leave.
- An outside product that asks for another agency's patient.

Question 14 adds:

- One patient on two blood thinners, run five ways.
- A daughter who throws out every old bottle in the house and misses the two that matter.
- A manager with 150 patients, and 47 medicine problems of which three need her.
- Thirty urgent problems on a day with room for ten.
- A Saturday night when nobody on the list picks up.
- A shelf that's been missing the same supply for a year, with everyone finding one down the hall.
- An administrator who's part of the problem she'd be told about.
- A patient who understood the risk and said no.
- A bad outcome FAITH could have seen coming, and one nobody could have.
- A nurse who can't get through a dressing change because FAITH won't leave her alone.
- A problem with no good answer.
- Something nobody on the team has been told about.
- A patient who texts back at midnight, a daughter who has the phone, and a number that belongs to somebody new.

Question 15 adds:

- A phone company, a second one, and a day when the first goes down.
- Patients who write four things in one message, hang up on machines, call through a relay or answer in Haitian Creole.
- Chest tightness at 2 a.m., in the middle of a question about supplies.
- A night list with six agreed steps, five of which fail.
- A nurse line that stops answering with three patients in the middle of a conversation.
- A nurse who calls out at 6:10 with seven visits, and another who quits at noon.
- Staff who tap ok without reading, and staff who'd rather use a group text.
- Five nurses talking about their caseload, so we can prove FAITH stays out of it.
- Twelve doctors' offices, four of which never answer and one that signs in a portal nobody checks.
- A caller who sounds exactly like the clinical manager.
- An evening when FAITH, a nurse and the hospital are all wrong about the same patient.
- Somebody like Wes at the controls, making up trouble as he goes.

Question 16 adds a call that nobody charted, with the answer already sitting in the record (SIM-84).

registers/SIMULATION-SPECS.csv has all 84 parts: 17 connection conditions, 6 information conditions, 7 test conditions, 33 set scenes, 15 stand-in systems and 6 pieces of the world inside. Public patient generators make people too healthy (S254), so clinicians, billers and schedulers have to write these.

**Ten kinds of scenario (HH-406).** You named them: normal work, edge cases, bad conditions, failures that set off other failures, wrong source information, changing rules, short staffing, money conflicts, chain reactions and recovery. Each capability has to pass all ten that apply to it.

**Why simulation matters more now.** In real life nobody can know what would have happened with a different choice, or how good an agency could have been. In the simulated agency we set those answers ourselves, so it's the only place FAITH's estimates can be checked against the truth.

## What simulation can't prove

A sim lab can show that a medic knows the airway steps. It can't show how she'll do at 3 am in a dark bedroom with a family shouting. Both matter, and only one can be done ahead of time (HH-407).

| Needed | What only it can show | Who has to say yes |
|---|---|---|
| A real agency | Whether real records are this messy, whether tired people use it, and what an hour really costs | You, then the agency |
| Access somebody grants | What each outside system really sends, accepts and confirms | You, then each vendor, payer or hospital |
| An independent check | Whether we fooled ourselves | You choose who. They can't have built it |
| A licensed or qualified professional | Whether a rule was read right, a clinical limit is safe, a contract holds or an insurance policy pays | You, then counsel, clinicians, coders, a statistician and a broker |

Every capability page ends with its own version of this table. Until those boxes are filled, the most any part of FAITH can be called is proven in simulation. I'll bring you each of these as its own decision and won't quietly settle for less.

## A build order that doesn't loop

For each capability I separated what has to exist first from what it only works beside. That gives ten layers, worked out from the links on the pages. It's a proposal, and nothing starts until you say so.

| Layer | Capabilities | What it gives you |
|---|---|---|
| 1 | The simulated agency, and the walls around data | Somewhere safe to work |
| 2 | Evidence and protected history | A record nobody can quietly change |
| 3 | FAITH's own picture of health care, rules, public data, memory of decisions, independent checks | One language, and a way to catch ourselves being wrong from the start |
| 4 | The connector framework, matching people, FAITH's own twin, proof of completeness, the protections, reviews after harm, turning what was entered into every section | Everything a connection has to plug into, and the floor under every patient |
| 5 | Connections, checking evidence, reading documents, rule changes, Vitalnote's books | Facts we can trust, with their age |
| 6 | The twins, what FAITH can and can't see, late and offline work, setup, learning work, one true medicine list | One agency, modeled, blind spots included |
| 7 | Assessments, eligibility, the matrix, projections, measures, authority, escalation, attention checks, hidden signals, whether it's already handled, the brief before the door, checking the note in the home, scores before the comparison, the four voices, every visit and every need, the plan's rules and Medicare's numbers | Most of what SHP does, and the parts that decide who may act |
| 8 | Gaps, options, displays, protocols, combined effects, approvals, ratings, discovery, reality checks, review packets, inspection readiness, letting other software in, finding out before asking, what keeps causing it, signing patients up, reading their replies, one record of every conversation, who to reach and how, who's really there to answer, getting each message there, review and signature into the chart, what each patient needs, the points between visits, reading the referral | People can use it, and it can be judged |
| 9 | Reimbursement gaps, triage, explanations, challenges, the action runner, capacity, purpose, value, removable work, reports, managing connections, clinicians texting patients, supplies and refills, understanding what was said, confirming visits, talking inside the agency, handing over, calls and voicemail, requests to people outside, possible emergencies, nights when nobody answers, referral quality and business development | It starts to think across everything |
| 10 | Orders, scheduling, charting, referrals, claims, visit records, routine texts, booking visits with patients, alert judging, accountability, growth advice, skill, embedding, cutting back, changing systems, a clinician's day falling apart, the visit board, messages that have to land, what communication changes | It does the work |

Three rules sit on top of the order. **Nothing outside FAITH changes until cutting back and recovery (CAP-51) is proven,** even though it's in the last layer. **No protection goes into the simulation as a rule until you've approved it.** Before that, it runs only as a draft being tested. And each layer gets tested on the simulated agency before the next one leans on it.

## Older build list

The 160 assignments from version 0.4 are one long chain: 157 depend only on the one before. One covers home health. They're carried in registers/COVERAGE-MAP.csv, and each one now points to its capability. The layers above are my proposed replacement for the chain (FND-22).

## Kinds of proof

| Kind | What it can support |
|---|---|
| Design check | The idea is consistent |
| Simulated result | The software does what we designed |
| Silent run beside real care | FAITH would have found it in time |
| Supervised use | People acted on it, and it helped or hurt |
| Second agency | It works outside the first place |

A higher claim never rests on a lower kind of proof.

## Open

- Limits on budget, time, hosting and risk (O15).
- Who judges realism (O26) and who validates independently before Wes sees it (O17).
- How many false leads are acceptable (O38).
- Who checks FAITH's findings, advice and value claims from outside (O39).
- What FAITH does after the last step on the route (O42).
- What Vitalnote's minimum is for each kind of action, and how many supervised results it takes (O48).
- Who at Vitalnote holds the first key (O51).
- Which protections you approve, and who keeps them (O56).
- What goes on the list for nights when nobody answers (O62), and who approves the emergency words (O63). The scenes run on made-up answers until then.
- Who may open staff conversations in FAITH (O64).
- Who answers when an automatic action goes wrong (O47).

## Next to add

- Numbers for each validation target in specs/capabilities. The pages say what to count, and most limits are still blank on purpose.
- Test cases for every row in registers/REQUIREMENTS.csv.
- The fifteen stand-in systems written out field by field, starting with the chart and the clearinghouse.

## Requirements that live here

HH-031, HH-032, HH-034, HH-061, HH-065, HH-068, HH-083, HH-121, HH-149, HH-151, HH-205, HH-206, HH-302, HH-397, HH-404, HH-406, HH-407, HH-409, HH-419, HH-454, HH-460, HH-461, HH-473, HH-518, HH-619, HH-620. Full text, tests and status are in registers/REQUIREMENTS.csv.
