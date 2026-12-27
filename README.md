# FAITH Home Health

Checkpoint 0030 · 2026-12-25 · Owner: Cody Burgamy, Vitalnote AI

FAITH Home Health by Vitalnote AI. Everything needed to build it is here, and the build has started. Every patient in this repository is made up.

**Where the build stands.** All 12 steps in specs/25-the-build-package.md are in **app** and run: the base, the rule library, intake, ADAPT, tracking with the needs list, the work between visits, claims with denials, messages, business development, the leaders' pages with Medicare's measures, the whole agency run from the screens, and the outside exam with a new agency's own copy. One thing the last step needs hasn't happened: nobody outside has written the 100 exam cases. No real patient is allowed in. app/README.md says how to start it, what was tested and what wasn't.

## Start here

1. **discovery/product** holds Cody's document of 2026-12-24, FAITH Home Health: the complete product. It defines the whole product, and it wins wherever an older page differs.
2. **discovery/CURRENT.md** says where things stand and what waits on Cody.
3. **specs/25** is the build package. An engineer starts there: every part of the product with its spec, requirements, screens, data and tests, the order to build in, and what isn't here yet.
4. **specs/22 to 24** hold ADAPT, referrals and business development, and the whole episode.
5. **data/made-up-agency** is a whole made-up home health agency to build and test on, with its answer key. A second one, made by someone else, is in the FAITH repository at GitHub (registers/OUTSIDE-AGENCY.csv).
6. **registers/RULES.csv** has the federal rules with their limits and dates, and **data/medicare** has Medicare's 2027 numbers.
7. **specs/21** follows one made-up patient, Ruth, all the way through. She's the first test of the product, and she isn't the product.
8. **docs/design** is the master for design. **docs/design/faith/1.3** has the newest: open FAITH-Agency.html or FAITH-Patient-Family.html in a browser, or DIRECTORY.md for the index. **docs/design/faith/1.1-clinician** has the clinician's phone and tablet screens. **docs/design/faith/1.2-desktop** is kept for three screens that are Vitalnote's own. **registers/DESIGN-GAPS.csv** says what's still to draw.
9. **discovery/NOTE-3-IMPACT.md** has the check for conflicts, where the older specs read differently now, and notes for whoever builds it.
10. **discovery/RULES.md** has the ten rules as Cody confirmed them. **registers/OPEN-LEDGER.csv** says where each of the 195 open IDs stands and who it waits on.
11. **discovery/QUESTIONS.md** lists the 56 decisions and where each one stands.
12. **discovery/FINDINGS.md** lists what the handoff package missed and where each item stands.
13. **specs/00-whole-product-map.md** shows how every part connects.
14. **specs/09 to 13** hold the thinking behind all of it, from the answers to Questions 8, 9, 11 and 12: judging and improving, accountability, money and growth, authority and automation, and FAITH's own Digital Twin.
15. **specs/06, 14 and 15** hold how FAITH works with any mix of technology, from the answer to Question 13: connections, FAITH's own picture of health care, and getting an agency connected.
16. **specs/16** holds how a finding becomes a proven fix, from the answer to Question 14, and registers/PROTECTIONS.csv holds the 42 draft protections behind it. All 42 are on for the made-up agency since checkpoint 0021, and none is signed for a real patient.
17. **specs/18 to 20** hold FAITH Communications, from the answer to Question 15: how everyone in and around an agency reaches each other and follows through (18), what FAITH does when nobody answers (19) and how it's built (20). The answer to Question 16 put the clinical record at its center: FAITH learns what was said from the chart, and it doesn't listen to calls.
18. **specs/17** holds the patient line, which is one part of that: how patients sign up, hear from the agency and write back, and how clinicians text them and settle visit times. It comes from Cody's note between questions.
19. **specs/capabilities** turns all of it into 107 engineering specifications, one page each. They're first drafts and don't authorize building.

## What's inside

| Folder | Contents |
|---|---|
| discovery | Cody's document of 2026-12-24 with its text, the checkpoint, the ten rules, questions left, interview record, full answers, decision log, open issues, proposals, findings, and the briefs and impact notes for each question |
| specs | Twenty-five living specifications, the whole-product map and 107 capability pages |
| data/made-up-agency | 1,000 made-up patients and the whole operation around them, the programs that make and check it, the answer key and an empty exam folder. Its README says how to read it |
| data/practice-referral | A made-up referral packet to fax, and a guide to charting that patient through the whole episode |
| data/medicare | Medicare's own 2027 rates, payment groups, function points and quality data cutoffs, and the four files still to get |
| registers | Rules with their limits and dates, requirements with tests, sources, added measures, hidden signals, financial areas, Vitalnote's own measures, authority, the action catalog, trouble, removable work, automation value, FAITH's own twin, triage, disruptions, source data, shared records, capabilities, conflicts, possible inventions, vendors, ways in and the ledger of every open ID, connections and their tests, FAITH's own picture of health care, what each capability needs to see, failures, security controls, the simulated world, steps to going live, the draft protections, every kind of communication with its stages, channels, costs and what to do when nobody answers, the answers a visit can have, a workspace for each role, the traces for Questions 8, 9, 11, 12, 13, 14, 15 and 16 and for the note on texting patients, assumptions, dependencies, risks, SHP replacement and the coverage map |
| docs/design | The master for design, exactly as Cody sent it: edition 1.1 for the clinician's phone and tablet, 1.2 and 1.3 for the desktop, and 1.3 for the workflow, patient and family screens. Each has its own checksum list |

## How the record works

- **Decisions are append-only.** A correction gets a new dated row that names the one it replaces.
- **Four things stay separate:** what Cody decided, what outside rules require, what is proposed, and what is still open.
- **A proposal stays a proposal** until Cody answers it. Dispositions in the coverage map are proposals too.
- **Every requirement has a test**, and every test is a design until it's run.
- **The number at the top of each spec** is the checkpoint where it last changed.
- **Rule summaries aren't rule text.** Read the source again before building from it.
- **Four labels say what we know:** verified, inferred, unavailable or needs outside confirmation.
- **Twelve states say how far a connection has come,** from identified to retired. Nothing is past the second one today, and nothing simulated is ever shown as real.
- **Reports cover the work Cody asked for** and where it stands. What waits on him is listed once, in discovery/CURRENT.md and the ledger (D144).
- **The design master is kept exactly as sent.** Nothing under docs/design is edited here, and a new edition arrives as a new folder.
- **The document wins.** Where Cody's document of 2026-12-24 and an older page differ, the document governs. Where his earlier words are more specific and the document doesn't touch them, both are read together, and discovery/NOTE-3-IMPACT.md lists each case.
- **Made-up patients only** until a contract is signed, its health privacy agreements are in place and that agency has its own setup.
- **A protection governs no real patient** until a nurse, pharmacist or lawyer has signed that one line. All 42 are on for the made-up agency, and Cody can change any one.
- **Vendors marked "named only"** haven't been looked into. Nobody has been contacted.

## ID guide

| Prefix | Meaning | File |
|---|---|---|
| D, Q | Founder decisions and interview questions | discovery/DECISIONS.csv |
| F01 to F12 | Product scope from the master prompt | discovery/SCOPE.csv |
| O | Open issues | discovery/OPEN-ISSUES.md |
| PRP | Proposals | discovery/PROPOSALS.md |
| FND | Findings | discovery/FINDINGS.md |
| HH, TST | Requirement and its matching test. HH-001 to HH-100 and HH-301 to HH-728 are your decisions. HH-101 to HH-200 and HH-901 on are outside rules, and HH-201 to HH-231 began as proposals | registers/REQUIREMENTS.csv |
| S | Sources | registers/SOURCES.csv |
| ASM, DEP, RSK | Assumptions, dependencies, risks | registers |
| SHP | Items FAITH has to replace | registers/SHP-REPLACEMENT.csv |
| OM, WM | Official and working measures added since the handoff | registers/MEASURES-ADDED.csv |
| HR | Examples of work, risk and failing oversight that reports miss | registers/HIDDEN-REALITY.csv |
| FA | Financial and growth areas from Question 9 | registers/FINANCIAL-AREAS.csv |
| VM | What Vitalnote tracks about its own business | registers/VITALNOTE-MEASURES.csv |
| AF, AC | Factors that decide authority, and situations that change it | registers/AUTHORITY.csv |
| ACT | Home health actions, the usual authority proposed for each and when a person steps in. None is approved | registers/ACTION-CATALOG.csv |
| AX | Kinds of trouble an automatic action can run into | registers/ACTION-TROUBLE.csv |
| UW | Kinds of work FAITH looks to remove | registers/UNNECESSARY-WORK.csv |
| AV | Criteria for whether an automation is worth it | registers/AUTOMATION-VALUE.csv |
| FT, FP, FS, FJ | Facts about FAITH, parts of FAITH, its thirteen states and its own judgment, held in its own twin | registers/FAITH-TWIN.csv |
| PRO | Draft protections, each through ten checks. None is approved | registers/PROTECTIONS.csv |
| TRG | How findings get handled, what to weigh, what to ask before interrupting someone, how the time left is counted, and how messages are judged | registers/TRIAGE.csv |
| DIS | Kinds of disruption and the manual way through each | registers/DISRUPTIONS.csv |
| DAT | Kinds of source data, who controls each one and what we can say about it | registers/DATA-SOURCES.csv |
| REC | Fields in the thirty-five records every capability shares | registers/DATA-CONTRACTS.csv |
| CAP | Capabilities and their engineering specifications | registers/CAPABILITIES.csv, specs/capabilities |
| CON | Conflicts between decisions, rules and earlier work, and where each one stands | registers/CONTRADICTIONS.csv |
| SYS | Kinds of outside system | registers/SYSTEM-KINDS.csv |
| VEN | Vendors and products | registers/VENDORS.csv |
| WIN | Ways into each vendor, with your six questions answered as far as public pages go | registers/WAYS-IN.csv |
| MET | Ways to exchange information | registers/CONNECTION-METHODS.csv |
| CDF | Facts every connector has to state | registers/CONNECTOR-DEFINITION.csv |
| INT | Connections, one row each, with their state | registers/INTERFACES.csv, registers/REIMBURSEMENT-PATHS.csv |
| CST | The twelve states and what proves each one | registers/CONNECTION-STATES.csv |
| CTT | Tests every connector has to pass | registers/CONNECTOR-TESTS.csv |
| ENT | Kinds of thing in FAITH's own picture of health care | registers/DATA-MODEL.csv |
| TRM | Code sets | registers/TERMINOLOGY.csv |
| SAU | Which source governs which question | registers/SOURCE-AUTHORITY.csv |
| ITW | What the twin of an agency's information tracks | registers/INFORMATION-TWIN.csv |
| SRF | Ways to use FAITH | registers/SURFACES.csv |
| SIM | Parts of the simulated world | registers/SIMULATION-SPECS.csv |
| FLM | Ways a connection can fail | registers/FAILURE-MODES.csv |
| SEC, THR | Security controls at every connection, and threats worked through | registers/SECURITY-CONTROLS.csv, registers/CONNECTION-THREATS.csv |
| ACV | Steps to going live at one agency | registers/ACTIVATION.csv |
| COM | Every kind of communication, inside and out, with who it's between, how fast, which way and what silence costs | registers/COMMUNICATIONS.csv |
| CSG | Eleven stages of anything communicated, and five side roads | registers/COMM-STAGES.csv |
| CHN | Ways to reach someone, what each can prove and who it leaves out | registers/COMM-CHANNELS.csv |
| VST | Answers a visit can have, what each kind of change does to a yes, and five facts that never stand in for each other | registers/VISIT-STATES.csv |
| ESC | Ways a night can go wrong, and what FAITH does next | registers/NOBODY-ANSWERS.csv |
| WSP | A workspace for each role, first drafts | registers/WORKSPACES.csv |
| CCT | What communication costs, and who pays | registers/COMM-COSTS.csv |
| Q08-P, Q09-P, Q11-P, Q12-P, Q13-P, Q14-P, Q15-P, Q16-P | Parts of each answer and where each one went | registers/Q08-TRACE.csv, registers/Q09-TRACE.csv, registers/Q11-TRACE.csv, registers/Q12-TRACE.csv, registers/Q13-TRACE.csv, registers/Q14-TRACE.csv, registers/Q15-TRACE.csv, registers/Q16-TRACE.csv |
| N1-P | Parts of Cody's note on texting patients, sent between questions, and where each one went | registers/NOTE-1-TRACE.csv |
| N2-P | Parts of Cody's direction to group what's open by rule, and where each one was carried out | registers/NOTE-2-TRACE.csv |
| FD, CL and named screens such as VISIT and SYNC | The 35 phone and tablet screens | registers/DESIGN-SCREENS.csv |
| CL, EV, OP, CM, IN, WF, ME, QA, RV, EX, AD, AS, AC and ST with two numbers | The 113 desktop screens | registers/DESKTOP-SCREENS.csv |
| RF, CN, ADP, BD and PF with numbers | The 25 workflow screens in design 1.3 | registers/WORKFLOW-SCREENS.csv |
| DSG | What the product needs on a screen, and whether a design shows it yet | registers/DESIGN-GAPS.csv |
| FLG | The 24 kinds of mistake planted in the made-up agency, how to find each one, and 13 things that only look wrong | registers/FLAGS.csv |
| AREA | The fifteen areas of a visit note, and what each discipline does with them | registers/CHART-SECTIONS.csv |
| MU, EMP, DOC, REF, PAY and RFL | People, offices and payers in the made-up agency. None is real | data/made-up-agency |
| N3-P | Parts of Cody's document of 2026-12-24, each with its page. The ones marked Added can be dropped by number | registers/NOTE-3-TRACE.csv |
| Answer 1 to Answer 10 | The ten answers in Cody's document, logged as D118 to D127 | discovery/DECISIONS.csv |
| OD | The 56 decisions numbered at checkpoint 0020, each with where it stands now | discovery/QUESTIONS.md |
| Rule 1 to Rule 10 | Rules that each settle a group of open decisions. Cody confirmed all ten on 2026-12-24 (D118) | discovery/RULES.md, registers/OPEN-LEDGER.csv |
| MAP | Historical items and what happens to each | registers/COVERAGE-MAP.csv |
| M01.01 style | Metric in the Edition 4 registry | baseline/handoff-0007/references/edition4 |
| Ed4- | Section of the Edition 4 definition | same |
| DOC- | Document in the older version 0.4 set | baseline/handoff-0007/references/historical-v0.4 |
| MECH- | Mechanism in the FAITH GitHub register, not included here | none |

VISIT-TYPES, SKILLED-NEEDS and PRODUCT-PARTS go by name, BUILD-ORDER by step and MADE-UP-AGENCY by kind of data. Three older registers have no ids of their own because they follow another list row by row: DATA-DEPENDENCY by capability, INTEGRATION-MATRIX by kind of data and SHP-ROUTES by SHP item.

Edition 4 also used F01, F02 and other short codes for its own sections. They always carry the Ed4 prefix here so they can't be confused with product scope.

## Picking this up in a new chat

Say: "Read AGENTS.md, then keep building from specs/25-the-build-package.md at the next step." Pages that point to the baseline folder, registers/INVENTIONS.csv or the GitHub move plan mean files that are kept outside this repository.
