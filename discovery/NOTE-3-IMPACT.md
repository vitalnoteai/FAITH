# Note 3 · What Cody's document of 2026-12-24 changed

Status: loaded at checkpoint 0021. No conflict was found that needs Cody, so by answer 10 the documents are ready. Engineering is not authorized. Logged as D117 to D143.

## What came in

Cody attached a 71-page file, FAITH Home Health: the complete product, with one line of his own: "Should Anwser a lot" (your message of 2026-12-24). The file is saved unchanged in discovery/product (SHA-256 0703c302e4b123a751e1a9d4b1033418de1f122aa0e8a294b3ddcf5d6f4733b9) with its text beside it (SHA-256 c13fc800e5bb372f07db777748c79512e0b08a761eb8fcd677f3f35c17c9ded4). His line is in discovery/answers/Note-3-2026-12-24.txt (SHA-256 cfa5d96453358d25655958f55a348872fa1481916b9abe4b28704fef29de80f4).

The file has four kinds of statement, and this repository keeps them apart the same way:

| Kind | How the file marks it | How it's recorded here |
|---|---|---|
| Cody's own words | Quotation marks with his name | D128 to D143, each with the words and the page |
| The ten answers | Confirmed by Cody on December 24, wording by the authors | D118 to D127, word for word from pages 4 and 5. Cody can change any one by its number |
| Added | The word Added | registers/NOTE-3-TRACE.csv, 31 rows, each with its own number. Cody can drop any one |
| The design | Everything else | registers/NOTE-3-TRACE.csv, 48 sections, each with its page and the closest earlier spec |

registers/NOTE-3-TRACE.csv has 106 parts in all.

## The check for conflicts

Every answer, and every design statement that touches something Cody said earlier, was read against the saved answers in discovery/answers, the earlier rows of discovery/DECISIONS.csv and the registers. A difference counts as a conflict only when the two can't both be carried out. None was found.

Twelve places need the new document and the earlier words read together. This is how each one is recorded. If a reading is wrong, name its number and it changes.

| # | Your document | What you said before | How both stand |
|---|---|---|---|
| 1 | "A kind that falls below that stops interrupting people until it's fixed." (your document, page 4) | "When a governing requirement mandates communication, FAITH cannot suppress that communication based on its own confidence or interpretation." (Question 14) and "Preserve mandatory notification requirements and protected safety thresholds." (Question 12) | The 8 of 10 bar governs a kind of flag FAITH chooses to raise. A notice a rule requires, and each of the 42 protections, keeps going out while that kind of flag is fixed. Answer 4 says the same thing in its last line: "safety flags are judged first by what they miss" (your document, page 4) |
| 2 | "then to their manager 2 business days later, or immediately if a patient could be harmed" (your document, page 4) | "an appropriate response window determined by the actual circumstances" (Question 9) and "Immediate patient safety concerns, suspected unlawful activity, mandatory reporting obligations and other time-sensitive circumstances must follow their applicable emergency, protective and reporting pathways without inappropriate delays." (Question 9) | Two business days is the ordinary window for a pattern about one person. Possible harm to a patient is immediate. Suspected lawbreaking and required reports keep their own protected route from Question 9, and that route doesn't go to the person first when the person is the concern |
| 3 | "It isn't a prediction." (your document, page 7) | "FAITH must preserve its original predictions, assumptions, recommendations, alternatives, evidence and decision context." (Question 8) | A twin holds what is and what should be. A prediction FAITH makes is kept apart from both, labeled as predicted, saved and checked against what happened. One kind stays off: "Anything that predicts when a patient will get worse stays switched off until device counsel clears it." (your document, page 12) |
| 4 | "If its one server fails, FAITH is down until it's restored, and clinicians work in their usual chart." (your document, page 66) | "Engineer isolated failure containment, redundant pathways, safe degradation, durable queues, duplicate prevention, data reconciliation, recovery verification and controlled restoration." (Question 13) | The design keeps all eight. The starter setup is one size of it, for the first 10 patients, with the agency's own chart as the way through an outage. See the first building note below |
| 5 | "on the hosts Cody has now" (your document, page 5) | "During development, create a comprehensive simulated healthcare ecosystem that exercises the same architecture intended for production." (Question 13) | Both hold under the document's own rule: "FAITH should be built from ordinary parts that run anywhere" (your document, page 68). See the second building note below |
| 6 | "Leadership sees up to five things to fix" (your document, page 11) | "Do not scope the architecture to staffing, census growth, patient outcomes, the examples provided, any predetermined number of Digital Twins, any predetermined number of metrics or any artificially limited set of computational states." (Question 8) | Five is how many show first. The rest are one step away, and anything a rule or a protection requires still reaches its person. The same goes for the three lessons at the end of an episode |
| 7 | "FAITH doesn't rank staff" (your document, page 10) | "An agency should be able to discontinue Strategic Healthcare Programs (SHP), retain every applicable home health capability and do the work significantly better." (your master prompt) | FAITH keeps each clinician's results against a fair expectation, shown to that clinician first and then to the manager. What it doesn't make is a list of staff from best to worst. SHP-06, SHP-07 and SHP-08 stay on the replacement list in that shape. A leader above the manager sees the step, the branch and the count, and a name when the manager raises it |
| 8 | "the smallest piece of proof that would settle this one thing" (your document, page 7) | Minimum Evidentiary Closure and Minimum State Closure are kept by name with their own meanings (F05, F06, specs/04) | Both names stay, each with its own meaning: an evidence gap goes to the first, and a gap in care or operations goes to the second. The document's sentence says what the two share |
| 9 | "There's no pilot before a contract." (your document, page 53) | "The objective is a pilot-ready product with a credible, actionable implementation pathway." (Question 13) and "He should be able to identify his organization's existing technology environment and understand precisely what would be required to transition FAITH into a live pilot." (Question 13) | The pilot is the first 10 patients at one branch, inside the first signed contract. Wes still gets the whole product running on the made-up agency (D80). The document doesn't say which agency signs first |
| 10 | "Patients ask to move a visit and a scheduler confirms, and FAITH doesn't hold open conversations with patients in the first version." (your document, page 4) | "they can schedule visits and change times and confirms etc" (your texting note) and "Preserve those decisions for individual evaluation." (Question 15) | These are the two decisions you kept for yourself, now made for the first version. All of FAITH Communications stays in the design under Rule 7 |
| 11 | "The comparison pool should be medicares data directly not an interpretation of it." (your document, page 52) | "Maintain the objective of completely replacing SHP while substantially exceeding its clinical, financial, operational, regulatory, analytical and organizational capabilities." (Question 13) | Both hold, with one consequence to know. Comparisons with other agencies are as current as Medicare publishes them, and SHP's own customer pool is fresher than that. FAITH's picture of the agency's own patients is live. The 16 SHP items that QUESTIONS.md ties to OD-32 carry that note |
| 12 | "the clinician just confirms it" (your document, page 19) | "Preserve required human authorship, clinical judgment, authentication, signatures and professional accountability." (Question 12) | Both hold under the document's own design. The clinician enters the findings and the scores first, an empty section comes back as a question and "It's never filled in." (your document, page 19), every section has to be opened, and the clinician signs. Whether a draft that was reviewed and signed counts as the clinician's own note under each rule is on the document's list for counsel, as signing in ADAPT |

## What you changed yourself

These aren't conflicts. Newer words of yours replace a proposal of mine or an earlier line of your own.

- **The first build.** My Rule 7 started with the Patient Care Manager's morning. Yours starts with one made-up patient, all the way through (D118, specs/21).
- **One codebase.** You first said to clone the repository for each contract, were shown both ways, and chose one codebase with a separate private setup for each agency (D143).
- **The 42 protections and the 19 actions.** You had kept each one for your own evaluation. All 42 are on, and the 19 run alone, on the made-up agency only. Each still has its own line, and none is approved for a real patient (D119, D120).
- **The word pilot.** Older pages use it for a trial before any sale. It now means the first 10 patients at one branch, inside the first signed contract (D123, D140).
- **Where comparison data comes from.** My answer under Rule 1 had customers' pooled results as a second step. Yours is Medicare's data directly, and pooling isn't needed (D139).

## Where the older specs read differently now

Specs 00 to 20, the 566 requirements and the 95 capability pages were written before the document and were not rewritten. The document sits on top of them. Where a line below differs from an older page, read the older page this way.

| Older page | What it says | Read it as |
|---|---|---|
| specs/01 and registers/SHP-REPLACEMENT.csv | Comparisons may later come from customers' pooled results | Medicare's published files and the agency's own Medicare reports. No pooling (D139) |
| specs/02 | Roles and a first draft of each workspace | The document's parts and screens on pages 8 to 11, with ADAPT as the part that writes |
| specs/04 | A starting set of twin families | Nine twins on pages 7 and 8, a list that isn't fixed, with the four voices as the comparison every part runs |
| specs/07 | Build layers for the capabilities | Ruth first, then the whole made-up agency of about 1,000 patients, then an exam on cases the builders never saw (specs/21) |
| specs/08 | A pilot before a sale, and price still open | No pilot before a contract. A yearly price by size band, and a contract page with that agency's own hosting and AI at cost (D123, D124) |
| specs/10 | A response window that fits the circumstances | The same, with two business days as the ordinary window for a pattern about one person (D118) |
| specs/12 and registers/ACTION-CATALOG.csv | None of the 88 actions is approved | The 19 run alone on made-up patients only. None is approved for a real patient (D120) |
| specs/16 and registers/PROTECTIONS.csv | None of the 42 protections is approved | All 42 are on for the made-up agency. A nurse, pharmacist or lawyer signs each before a real patient (D119) |
| specs/17 and specs/18 | Patients moving their own visits, and FAITH answering by itself, are undecided | She asks and a scheduler confirms. Approved messages only in the first version (D120) |
| specs/19 and registers/NOBODY-ANSWERS.csv | The night list is a draft | The draft list is used on made-up patients only, under the same limits as the 19 (D120) |
| specs/20 and registers/COMM-COSTS.csv | A monthly cost for the made-up agency's messages | What an agency of that size would pay. Nothing is sent to a real phone before a contract, and the agency that wants texting pays for it at cost |
| specs/09 and specs/05 | No number for false alarms | At least 8 of every 10 flags real, for each kind of flag, with misses counted too (D121) |
| specs/15 | Each agency starts with the richest source it's allowed to use | The same. The route goes on that agency's contract page: an approved connection, side by side, or files |

## Your named inventions, and where the document carries them

The document uses two of the names. The others are there by what they do. All of them stay preserved by name in this repository (F05, F06) and in registers/INVENTIONS.csv, and the names should travel with the document into any talk with the patent lawyer.

| Name | In the document | Pages |
|---|---|---|
| Universal Gap Intelligence | Not named. The four voices do its work for one patient, and the comparison of a promise with what happened does it for staffing, capacity and business development | 6 and 7 |
| Minimum Evidentiary Closure and Minimum State Closure | Named together | 7 |
| Live Reimbursement Gap Detection | Not named. The Reimbursement part and the money twin: what would stop a claim, found while it can still be fixed | 8 to 10 |
| Digital twins that compare | Nine twins, and the list isn't fixed | 7 and 8 |
| The multidimensional matrix | Not named. The same comparison at every stage, added up for leadership | 7 |
| Workflow routing | Each mismatch goes to the one person who can settle it | 6 and 7 |
| Tactical displays | Not named. What each person sees first, and the screens | 8 to 11 |
| Discovery and learning | Lessons from each episode, each approved by a person, and FAITH's own twin of whether it was right | 8 and 44 |
| Simulation | The made-up agency | 60 to 63 |

## Notes for whoever builds it

These are mine. The document doesn't say them, and none is a decision.

1. **The starter setup needs an alarm that comes from outside it.** A server that's down can't say so. For the first 10 real patients on one server, something that doesn't run on that server has to tell the agency that FAITH is down, so nobody takes a quiet screen for good news (D39, D67). The document already lists the restore test.
2. **Nothing in the build may lean on a feature only one host has.** Building runs on Supabase and Railway and real agencies run on Amazon's cloud. Sign-in is the part most likely to tie FAITH to one host, so it's built against an open standard from the first day.
3. **The move into the GitHub repository waits until that repository is private.** This repository holds registers/INVENTIONS.csv and the product document. Putting them in a public repository would publish them (D10, D126). Claude is not a lawyer, and patent counsel has to say what the time already spent in public means.
4. **The five state names aren't here.** The document says the FAITH repository already defines five states for how fresh a fact is and that those names stand. That repository wasn't opened, so this one uses the document's plain words until the two are joined: live, how old, in conflict, can't tell.
5. **Eight of ten needs enough cases to mean something.** With 30 planted cases of one kind, a measured 8 of 10 could really be anywhere from about 6 to 9 of 10. That's enough to stop a bad flag. It isn't proof of a good one until a kind has a few hundred cases behind it.
6. **No requirement or test was written from the document.** The parts it adds, ADAPT above all, have a page in the document and a row in the trace. They didn't have requirements with tests at checkpoint 0021. Cody asked for them on 2026-12-25 (D147), and they're HH-625 to HH-722 in specs/22 to 25.

## What stays open

Of the 195 IDs, 104 need nothing more. 7 wait on Cody, 26 on counsel, 51 on an outside person and 7 on the first contract. registers/OPEN-LEDGER.csv has each one.

The document says two things are left that only Cody can do. This repository counts four, because two more sit inside his own answers:

1. Call the patent lawyer before January 11 (answer 8, OD-51, DEP12).
2. Make the FAITH repository private (answer 9, OD-54, DEP13). The register stays closed and the move under D10 waits until then.
3. Name the backup who holds Vitalnote's key (answer 5, OD-40, DEP32).
4. Say the words that start engineering (OD-56).

## What was not checked

- The FAITH GitHub repository and its invention register were not opened, as answer 9 directs.
- The filing receipts were not seen. The dates are the document's, and the lawyer confirms them.
- That Cody confirmed the ten answers is recorded as the document states it. This chat didn't see the short form he answered.
- The document's sources on pages 69 to 71 were not read again here. By its own account several are older editions.
- Prices and costs are the document's estimates from list prices. Nothing was quoted.
- The text was taken from the file by machine and its tables read in reading order. The picture on page 2 was read by eye.
- No vendor, agency, lawyer or other person was contacted, and nothing was built.

## What changed in this repository

- New: discovery/product (the file and its text), discovery/answers/Note-3-2026-12-24.txt, this note, registers/NOTE-3-TRACE.csv and specs/21.
- Appended: discovery/DECISIONS.csv (D117 to D143), discovery/INTERVIEW.md (Note 3) and discovery/PROPOSALS.md (where each open proposal stands).
- Updated: registers/OPEN-LEDGER.csv (seven new columns, the first eight untouched), discovery/QUESTIONS.md, discovery/RULES.md (a new top, the rest untouched), discovery/CURRENT.md, README.md and CHANGELOG.md.
- Status only: registers/CONTRADICTIONS.csv, registers/PROTECTIONS.csv, registers/ACTION-CATALOG.csv, registers/NOBODY-ANSWERS.csv, four rows of registers/DEPENDENCIES.csv and the 20 requirements that rested on a proposal.
- Untouched: specs 00 to 20, the capability pages, the wording of every requirement, every other register and the original package in baseline.
