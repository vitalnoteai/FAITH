# Version history

## Somewhere to look at it · 2026-12-28

- The practice agency can run at an address on the internet from one Windows computer, with one line to paste (app/README.md). It builds itself, starts again by itself, and opens no port.
- The founder gets a link that opens one page, where they pick their own password. It works once.
- The package file had never been run. It was missing three lists that some pages read, and it could only use a database on the same machine. Both are fixed, and tests check them now.
- Moving the day works out all 1,000 patients again, about half a minute. The page now says so while it's happening, and a copy that has just started does it before anybody is let in.
- "New today" took four seconds because the database checked who may see every record before it looked at the date. It takes a twentieth of a second now.
- The full run of every test caught two mistakes. The patient and family pages had stopped telling browsers to keep no copy, and "Who's watching" broke by day in a branch with nobody in it. That branch also said "Covered". It says "Not covered" now. All three are fixed, each with a test.
- The hosted copy now works out a new day behind the page. For those seconds three pages showed the day before's results under the new date, so they wait now.
- A change that's turned down after giving the password again goes back to its own page with what was typed. It was lost before.
- A sign-in name nobody has locks after five wrong tries like a real one, so a stranger can't tell which names are real.
- "Plan the visits" and "Write down an order" were an error when they were opened from search before any patient.

## Step 12 of 12, the exam and the first agency · 2026-12-27

- The outside exam is built and hasn't been taken. Cases come in as a spreadsheet, FAITH's answers are sealed before the writers' open, and a person decides whether each one was caught (HH-714). It needs 100 cases from people who didn't build FAITH, and there are none yet (OD-36).
- One command opens an empty copy for a new agency from the same code. Ruth was walked through one with no hands on the database, and then it was cleared and every table was searched for every made-up name (HH-717, HH-718).
- A function score written as a number in one discipline's note is now held against the same score in another's.
- Every job was walked through a copy with nobody in it, the way a new agency starts, and every button was pressed. The page about each outside connection broke when there were no patients. It's fixed, and a test now does that walk.
- A second look at both turned up 16 problems, and each one now has a test. The worst: a run could be overwritten by a slower one, the same cases could be taken again under another name, a visit typed a little differently was filed as a page and never counted, and clearing a copy would have wiped an agency's own work without a word.
- A second reviewer then found ways to lose real work that the first one hadn't: a tab left open from a trial could wipe a new nurse's unsent note, and running the open or clear command a second time could destroy an agency's database. The phone's storage and the setup command were rewritten so what belongs to one copy can't be reached from another, and every way in is now a test.
- A third reviewer found 13 more. On a phone, a weak signal at the wrong moment could empty a nurse's day and keep them out, a full phone said saved when it wasn't, and two open tabs could drop a line from a note before it was signed. Most of that had been there since step 4. In the setup command, a clear that was stopped partway could leave an agency's work locked, with destroying it the only way on. All 13 are fixed, each with a test.
- The outside exam's reader was tried with about 240 lines the way nurses, therapists, coders and billers type them. Lines it can't be sure of go back to the writer with wordings that work. It also showed what FAITH's own reader was missing, and that's fixed: "1 time per week", "1wk9", "every other day" and "once a month" now count as saying how often, "2 to 3 times a week" is no longer read as 2, and a function score typed with a zero in front is read.
- Three more reviewers used the phone app the way nurses do: they locked it halfway through a sentence, gave a visit to somebody else and back, charted one visit on two devices, and pressed buttons in the wrong order. They found about 45 faults between them, and nearly all had been in the app since step 4. The worst: words typed and not saved were gone the next day, "Send it again" could leave a visit where nothing else ever reached the office while the phone said it was on its way, a signature could be sent for a note that had changed, and picking one of two versions could drop a line from both. All of them are fixed, each with a test.
- A seventh reviewer looked at what a signature covers, and found 15 more. A note could be signed while the last sentence was still in its box. Words from her tablet could be signed before she'd read them. A signed note could undo its own correction, so the wrong heel came back. One tap on the medicines page turned a signed note back into a draft. A visit that ran past midnight ended before it began, and a time box still showed the time the page was opened. A score changed after signing never reached the assessment, and a bottle with a new dose didn't reopen a medicine somebody had settled. All 15 are fixed, each with a test.
- Those fixes turned up four more. The second answer to one worry replaced the first one when they came minutes apart. A signature that arrived early held back the very words it was waiting for. An agency taken down and made again under the same name could show the first one's work. A care she was refused was written down without its time. They're fixed, each with a test.
- An eighth reviewer took the seventh's fixes apart and found 15 more. Words about a change in a patient vanished if the phone was full when they were sent. AM picked for PM saved a 13-hour visit without a question. A tick made before a correction counted for the corrected words. An old drawer could undo a signature on a note the chart already had. A handoff somebody couldn't take stayed "still yours" after somebody else took it. Digoxin 0.125 mg and 125 mcg read as different, and Percocet 5-325 and 10-325 read as the same. Looking for others like that last one turned up a worse one: ".125 mg", written without its zero, was read as 125 mg. All of it is fixed, each with a test.
- A ninth reviewer looked only at those fixes and found ten more. A part ticked with the old wording could count as the corrected wording, because FAITH went by two devices' clocks. Now each tick says which words it's for. A handoff nobody took disappeared when she handed over something else. "Not done:" in her own sentence was read as the reason a part wasn't done. "Hold if BP below 100/60" was read as a dose. All ten are fixed, each with a test.
- Two more reviewers came next. One read every word and the other did whole visits, from the door to a correction. They found 22 more, and closing those turned up a handful that neither had seen. PM picked for AM at the door couldn't be put right, and it held up everything after it. A visit charted the next morning was given that morning's times. Picking the right blood pressure dropped the pulse that was in the same line. A part taken out by a correction never said to take it out of the chart. An aide couldn't correct a signed note at all. Two pages open at one desk could split a note in two. The phone's first page said nothing was waiting when the office had refused something. All of it is fixed, each with a test.
- One more reviewer looked at those fixes and found eight, five of them serious. When she said which of two numbers was right, FAITH kept the answer by the name of the thing, so an answer about her sitting pressure settled the standing one, "both are right" brought back a number she'd already said was wrong, and a third reading that came in while her page was open was covered by an answer about the first two. Now an answer is kept with exactly the readings it was about. A tick at the desk could also stand for corrected words when she'd copied the old ones, and "with meals" and "at bedtime" counted as the same dose. All eight are fixed, each with a test.
- Then FAITH was pressed at random until those questions came up over and over, and that caught one the last fixes had put in. When she'd opened a part to look it over, said which of two readings was right and then took one of them out, the office turned the whole note down. It's fixed, with a test. The first page of the phone also said nothing was waiting right above "The office said no", and the desk said a blood pressure wasn't taken when it was in the note. Both say what's true now.
- Typing the README's own commands on a fresh copy found one more: `try` put Ruth in and then ended in an error, because the tests had only called what's behind it. `leave`, `connector` and `serve` also ended in an error when they were typed with something missing, and now they say what they need. One test types every setup command from here on.
- All of these reviewers were AI, set up fresh so they hadn't seen the work. No nurse has tried the phone app yet.
- Medicine lines are now compared dose by dose, with 458 pairs of made-up lines to hold it to. The way it was before said two different doses were the same for 11 of 60 pairs, and called 16 of 50 matching pairs different. On pairs it hadn't been fitted to, the new one missed 1 of 50 and stopped for 5 of 60 that did match. Those six are fixed, and so are the two kinds the last reviewer found, so all 458 are right now, and that's no longer a blind number. When it isn't sure it says they don't match, and a nurse looks. A pharmacist hasn't read the pairs.
- Then FAITH was pressed at random, thousands of times, on one phone and on two at once, with signal that came and went and visits taken away and given back. That found two more, and they're fixed too.
- "µg" at the start of a line was given a capital, and a capital µ looks just like an M, so micrograms read as milligrams. That was in FAITH from step 4 until now. Names with accents and words in other alphabets are also read the same way on the phone and at the office.
- A phone set up before this step opens with the code it had, and brings everything on it along. If somebody picks a new code, the old one still opens the older work, from the Sync page.
- Real patients stay off.

## Step 11 of 12, the whole agency · 2026-12-27

- Ruth runs from referral to day 79 from the screens alone, and so does a packet that comes in by fax (HH-717, HH-727).
- Cody can add patients, visits, orders, payers, people, visit types, payer rules and intake steps with nobody writing code, and take any batch back out. Another system's export comes in through small mapping files, and an agency that leaves gets everything back before its copy is destroyed (HH-692).
- Every kind of flag has its three counts. A kind that's wrong too often goes quiet, and a protection never does (HH-671, HH-715).
- The day the chart is down, two people changing one visit, a button pressed twice, a list that came short and a phone with no signal each have a page or a rule for it, and eight of these can be staged and watched (HH-691).
- People, sign-ins, licenses, branches, connections, mixed-up charts, incidents and releases each have a page. Screens AD01 to AD06, AD09 to AD11, AC06, IN07, WF01 to WF04, AS02 to AS05, QA08, ST01 to ST06 and ST08 come from edition 1.3.
- Fixed: a hospital stay with no start date could take a patient off the lists. A menu or tab could lead to a page that doesn't exist, because one page's number means something else on the next. The finance lead's claims list led to charts that job can't open.
- A reviewer who didn't write this step got past it 15 ways, and each one is closed with a test: the administrator's export carried complaints and incidents that job can't open, the log said who had one, the founder working as somebody else counted as a second person, a nurse with no license on file could be scheduled, people from an import showed before anybody said yes to it, and a batch taken back out left things behind, with the people in it still signed in.

## Step 10 of 12, leaders and Medicare · 2026-12-27

- A leader's numbers open to the patients behind them, and FAITH counts where work gets stuck, what's behind it and whether an action worked. A pattern in one person's work goes to that person first and never to anyone above their manager by name. Everyone can see all FAITH holds about their own work (HH-664 to HH-666, HH-690, HH-724).
- Planning: one library of measures, a day laid beside two other choices, six weeks of cash, and what seemed to help. Quality: Medicare's measures from the record, what hasn't gone or came back, the survey, and the 80 things the old quality company did (HH-669, HH-686).
- Screens EX01, EX03, EX04, EX06, BD04 to BD06, IN05, IN06, ME01 to ME04 and QA01 to QA07 come from edition 1.3. Seven pages had no design and were drawn to match.
- Fixed: the renewal page broke for a patient whose next plan waited for the doctor, since step 6. The markets page broke in an agency with no referrals yet. Something written just before the practice clock went back could be left out from then on.

## Step 9 of 12, business development · 2026-12-27

- Each referring office has a page in two halves, the packet and the patients, never blended (HH-703, HH-704). One request for one office is counted again a month later, and an office signs in and sees only its own patients (HH-705). Openings before a promise, the shared line, each day's referrals, the week's five, who the agency says yes to, the record beside the care and what each episode taught are built (HH-702, HH-706 to HH-712). Screens BD01 to BD03, EX02, EX07 and OP10 come from edition 1.3. Seven pages had no design and were drawn to match.
- The finish line isn't fully met. 3 of the 4 offices with poor packets are found and 1 of the 3 with sicker patients. None of those three is blamed for its packets. app/README.md says why.
- All 33 starts promised in a week with nobody to staff them are found, which step 7 left for this one.
- Fixed: the denial page broke for a patient who also had an order out for signature. The letter to the payer had one of FAITH's own side notes in it.

## Step 8 of 12, messages · 2026-12-27

- Ruth's day 12 runs from the sore calf to the closed item, with each proof kept apart (HH-582 to HH-586). A visit is confirmed only when the patient, the clinician and the schedule agree on one version (HH-551, HH-552). Texts and replies, danger words, the 911 path, coverage, callbacks, several visits in one text, a nurse calling out, running late, permissions and helpers are built (HH-536 to HH-624). Screens CM01 to CM07 and PF01 to PF08 come from edition 1.3.
- Patients and helpers have their own sign-in, and the database refuses them everything but their own line.
- Nothing reaches a real phone. Nobody has approved the words, and the page that lists them says so.
- Two blind exams of the danger words are in app/README.md with their first scores.

## Step 7 of 12, claims and denials · 2026-12-26

- Every claim is checked in one order and a held one names the one thing it waits on. A named person says yes to each, and the yes ends if the claim changes. Coding, denials, appeals, record requests, deposits, reversals, disputes and the money totals are built (HH-025, HH-144, HH-150, HH-157, HH-317, HH-374, HH-446, HH-604, HH-673, HH-683 to HH-685). Screens RV01 to RV12 come from edition 1.3. Six pages had no design and were drawn to match.
- Medicare's grouper, weights and thresholds are in the rule library, from Medicare's own files. 202 of its 211 published cases match, and the other nine test how its program handles bad input. data/medicare/README.md says what came from where.
- First score against the answer key: 742 of 776 planted mistakes caught. 33 of the 34 missed belong to step 9.
- A nurse can sign a dated statement for a note nobody signed.

## Step 6 of 12, between the visits · 2026-12-26

- The schedule and who can take a visit, approvals from plans, medicine lists, orders and signatures, questions to doctors, hospital stays, renewals, discharges, coverage checks, concerns, and complaints and incidents are built (HH-672 to HH-682, HH-687 to HH-689). Screens OP05, OP06, OP08, CL06, CL07, CL12, CL13, CL15 and CL17 come from edition 1.3. Five pages had no design and were drawn to match.
- First score against the answer key: 676 of 776 planted mistakes caught, and the other 100 belong to later steps. 126 of the 127 visits missed for a good reason stayed quiet.
- Fixed on the way: saving on some desktop pages dropped the person on Today and not back where they were. A question from another desk to the same office counts again (HH-699).

## Step 5 of 12, tracking and the needs list · 2026-12-26

- Every patient on service has one list of what's still needed, worked out again from the record each time something changes. The patient twin, the evidence timeline, the dependency matrix, gap closure, the care plan, corrected results, wound history and assigned work are built (IN01 to IN04, CL04, CL11, CL16, OP07).
- FAITH asks whether each skilled need is still there, and lack of improvement is never the reason.

## Step 4 of 12, ADAPT · 2026-12-26

- The clinician's phone and tablet app is built: all 35 screens of edition 1.1, at three sizes, working with no signal (HH-625 to HH-650, HH-721, HH-435). The visit form, the note's four voices and the desktop chart pages ADP1 to ADP4 and EV01 to EV05 are built from edition 1.3.
- ADAPT sorts what a clinician says into the chart's sections in their own words, asks about what's missing, and never adds a word or changes a number. It runs on plain code, on the device and in the office, and both give the same answer on all 21,676 visits.
- AI drafting has a switch and it's off. It needs a key and would cost money.
- registers/DATA-CONTRACTS.csv gained four fields, for note versions and the function comparison.

## Step 3 of 12, intake · 2026-12-26

- A referral packet dropped in as a PDF is read, checked ten ways and turned into a patient. Four voices, the 48-hour clock, the yes or no, one question to the office, the registration and the first visit's form are built (HH-651 to HH-654, HH-695 to HH-701, HH-727).
- First score against the answer key: 198 of 198 planted packet mistakes caught, and all 146 that only look wrong stayed quiet.
- registers/DATA-CONTRACTS.csv gained ten fields for referrals and questions to an office.

## 0030 · 2026-12-25

- Added HH-728, 670 in all: the platform runs on the whole made-up agency, and Cody keeps adding data and processes to test it (D155).
- Corrected specs/25: his faxed patients go into that agency and not a separate one.
- No source added, 462 in all. Engineering is not authorized by this change.

## 0029 · 2026-12-25

- Added HH-727, 669 in all: Cody faxes in a made-up referral and charts that patient himself through the whole episode (D154). specs/25 has how it works.
- Added data/practice-referral, with a seven-page packet and a guide.
- Added one source, 462 in all. Engineering is not authorized by this change.

## 0028 · 2026-12-25

- Read 48 federal rules again at free official pages and added registers/RULES.csv (D153).
- Added data/medicare with Medicare's 2027 rates, 432 payment groups, function points and quality data cutoffs.
- Added registers/GITHUB-MAP.csv, registers/GITHUB-MAIN.csv and discovery/GITHUB-MOVE.md: one file on main gets replaced, three get lines added, and nothing is deleted.
- Added eleven sources, S451 to S461, 461 in all. Updated specs 03, 24 and 25.
- No requirement changed. Nothing went to GitHub. Engineering is not authorized.

## 0027 · 2026-12-25

- Merged data/synthetic-agency-v2 into main in the FAITH repository at GitHub, as Cody asked (D152, commit 0127229). It adds the Juniper Shoals made-up agency and changes no existing file.
- Added registers/OUTSIDE-AGENCY.csv: of the 59 kinds of source data it has 21, part of 20 and none of 18.
- Added HH-726, 668 in all. Updated the build package.
- Nothing else went to GitHub, and the mechanism register wasn't opened. Engineering is not authorized.

## 0026 · 2026-12-25

- Saved design 1.3 at docs/design/faith/1.3. 358 files, byte for byte, each matching the package's own checksum list (D151).
- Added registers/WORKFLOW-SCREENS.csv for its 25 new screens, with what the builder changes on each.
- Scored the 27 design gaps against it: one drawn, 10 partly drawn, 14 not drawn and two settled.
- registers/DESKTOP-SCREENS.csv names the board to build each desktop screen from.
- Added HH-725, 667 in all, and brought HH-721 and HH-723 up to date. Updated specs/22 to 25.
- Nothing in the package was run, changed or built from. Engineering is not authorized.

## 0025 · 2026-12-25

- Cody settled DSG-27: leaders can click a gauge and see the patients behind it (D150).
- Added HH-724 with its test, 666 in all. Updated specs/24 and 25, the design gaps, the product parts and the build order.
- The design files weren't edited. Engineering is not authorized.

## 0024 · 2026-12-25

Cody sent the desktop design.

- Saved FAITH Home Health Desktop 1.2 at docs/design/faith/1.2-desktop. 323 files, byte for byte, each matching the package's own checksum list. It's the master for the desktop (D149), and edition 1.1 stays the master for phone and tablet.
- Added registers/DESKTOP-SCREENS.csv, with its 113 screens tied to the product and its capabilities.
- Added registers/DESIGN-GAPS.csv, 27 rows on what the product needs that neither design shows yet.
- Added HH-723, 665 in all, and brought HH-721's note up to date. No other requirement changed.
- Added desktop screens to registers/PRODUCT-PARTS.csv, with a row for what sits behind every part. Updated specs/22 to 25.
- The package carries a list of mechanism names from the public register. Nothing was written from it, and the register wasn't opened.
- Nothing in the package was run, changed or built from. Engineering is not authorized.

## 0023 · 2026-12-25

Cody asked whether the made-up agency's patient data was ready, and whether ADAPT and the whole product were factored in. Neither was. Both are now.

- Added data/made-up-agency: 1,000 patients, 21,676 visits, 31,438 documents, 2,193 claims and the operation around them, 132,346 records in all, with an answer key, the program that makes it and a separate program that checks it.
- Added 98 requirements from Cody's document of 2026-12-24, each with a test, 664 in all. No earlier requirement changed.
- Added twelve capabilities, 107 in all, and ten shared records, thirty-five in all with 448 fields.
- Added specs/22 (ADAPT), specs/23 (referrals and business development), specs/24 (every visit, every need and the points between) and specs/25 (the build package). Twenty-five living specs now.
- Added registers for visit types, skilled needs, chart areas, flags, product parts, the build order and what the made-up agency holds.
- Logged D146 to D148 and saved Cody's two messages word for word.
- Updated counts and pointers in specs/00, 04, 07, 14, 15 and 21 and in discovery/NOTE-3-IMPACT.md.
- Not here yet: design edition 1.0, Medicare's published function numbers and rate files, each rule read again at its source, and the outside exam cases. specs/25 says which step needs each one.
- The invention register at GitHub wasn't opened. Nobody outside was contacted and nothing was uploaded. Engineering is not authorized.

## 0022 · 2026-12-24

Cody sent the clinician design and said to put it in the master for design.

- Saved FAITH Home Health · Clinician touch edition 1.1 at docs/design/faith/1.1-clinician, the path its own README names. 142 files, byte for byte, each matching the package's own checksum list.
- Recorded it as the master for design for the clinician's phone and tablet screens (D145). It leaves the desktop designs, the patient and proxy screens, the evidence rules and the identity with edition 1.0, which is not in this repository.
- Added registers/DESIGN-MASTER.csv, and registers/DESIGN-SCREENS.csv with its 35 screens and the closest part of the product document for each.
- Saved Cody's note of 19:16 word for word and logged it as D144: a report covers the work he asked for.
- Nothing in the package was run, changed or built from. No requirement, spec or other register changed. Engineering is not authorized.

## 0021 · 2026-12-24

Cody sent one file that defines the whole product. It was loaded, checked against everything he said before, and no conflict was found that needs him.

- Saved the 71-page file unchanged with its checksum, its text beside it, and his one line word for word.
- Logged D117 to D143: the file as the product definition, the ten answers as the document words them, and his own words of December 24.
- Traced 106 parts of the file to a page and to where each sits here: 48 sections of the design, 31 things marked Added that he can drop, the ten answers and his own words.
- The ten rules are confirmed in the document's wording. Rule 7 starts with one made-up patient, not the care manager's morning.
- Gave each of the 195 IDs where it stands now, what's left and who it waits on. 104 need nothing more, 7 wait on Cody, 26 on counsel, 51 on an outside person and 7 on the first contract.
- Settled 50 more conflicts, 130 of 146 in all. 16 are open: 15 for counsel and 1 for the first contract.
- Turned all 42 protections on for the made-up agency, 19 of the 88 actions and the draft night list on for made-up patients only. None is approved for a real patient.
- Added specs/21, Ruth's walk-through, as the first thing to build. Twenty-one living specs now.
- Wrote discovery/NOTE-3-IMPACT.md: twelve places where the document and his earlier words are read together, where the older specs read differently, his named inventions and where the document carries them, and notes for whoever builds it.
- Updated the status of the 20 requirements that rested on a proposal. No requirement's wording, no capability page and no earlier spec changed. 566 requirements and 450 sources, as before.
- The invention register wasn't opened. No vendor, agency, lawyer or other person was contacted, and nothing was built.
- By answer 10 the documents are ready. Engineering is not authorized, and four things wait on Cody: the patent lawyer, making the repository private, the backup key holder and the words that start engineering.

## 0020 · 2026-12-24

Cody changed how the rest of discovery runs. One question at a time stops, and every open decision is grouped by the rule that would settle it.

- Saved the 10:40 direction word for word, traced its 16 parts and logged D114 to D116. No Question 17 was asked.
- Numbered the 56 decisions in QUESTIONS.md, OD-01 to OD-56.
- Placed 195 open IDs, each once: 56 decisions, 66 conflicts, 19 proposals and 54 dependencies (registers/OPEN-LEDGER.csv).
- Wrote ten rules in discovery/RULES.md, each with the question, a recommendation, the other ways to do it and every ID it touches. Seven come before engineering and three before the pilot.
- 177 IDs sit under a rule. Seven fit none. Cody's own words had already settled eleven conflicts, and each is quoted.
- A yes to all ten would leave 73 settled, 27 with a part still his, 24 waiting on counsel, 50 on an outside party and 3 on the pilot.
- The checker now recounts what's open from the registers and fails if an ID is missing, doubled or under the wrong rule, or if a quote of Cody's is off by a letter.
- No requirement, specification or product register changed. Nothing is approved.
- No vendor, agency or anyone else was contacted, and nothing was built.
- The ten rules are waiting on Cody.

## 0019 · 2026-12-24

Question 16 answered, and the question itself was the wrong one. FAITH learns what was said from the clinical record. It doesn't listen to calls.

- Saved both messages word for word and traced them, in 4 parts, to decisions, requirements and specs.
- Logged Q16-A and D113.
- Put the clinical record at the center of specs/18 and specs/20, with the Friday call worked through and nothing listening. Updated twelve other specs.
- Rewired the communication capabilities to read the chart. Nine of the sixteen read visit notes now, and one did before.
- Moved listening to a call to the never list in the action catalog. Still 88 actions, and none is approved.
- Took recording calls out of the cost. The made-up agency's service comes to $426.52 a month.
- Added 2 requirements from the answer, 1 from an outside rule and 1 proposal, each with a test. 566 in all. Three earlier ones were adjusted.
- Added one scene to the simulated world, 84 in all, and one question of which source governs (32).
- Grew conflicts to 146 (4 from this). One older conflict is settled.
- Added one working measure (193 with the official ones), 3 sources (450 in all), 1 assumption and 1 risk.
- Added findings FND-141 to FND-146. New proposal: PRP-28.
- No vendor, agency or anyone else was contacted, and nothing was built.
- No question is pending.

## 0018 · 2026-12-24

Question 15 answered. FAITH gets a communication and coordination system for the whole organization, called FAITH Communications for now, and the patient line becomes one part of it.

- Saved the answer word for word and traced all 114 written lines, in 120 parts, to decisions, requirements and specs.
- Logged Q15-A and D97 to D112. Settled O57.
- Added specs/18 on FAITH Communications, specs/19 on when nobody answers and specs/20 on how it's built. Updated every other spec and the product map.
- Added 87 requirements from the answer, 16 from outside rules and 8 proposals, each with a test. 562 in all.
- Added sixteen capabilities, 95 in all, from one record of every conversation to what communication changes.
- Added six shared records, 25 in all with 356 fields. No earlier field changed its number.
- Added seven registers: 112 kinds of communication, 11 stages and 5 side roads, 23 channels, 35 answers, changes and facts about a visit, 26 kinds of trouble when nobody answers, 27 workspaces and 19 costs.
- Added 17 actions to the catalog, 88 in all, and three draft protections, 42 in all. None is approved.
- Added fourteen scenes to the simulated world, 83 in all, and nine steps to going live, 49 in all.
- Added four kinds of source data (59), five connections (74), seven vendors (170), eight failures (49), four threats (22) and four questions of which source governs (31).
- Grew conflicts to 142 (32 from this) and possible inventions to 61. Two older conflicts are settled.
- Added 20 working measures (192 with the official ones), 79 sources (447 in all), 10 assumptions, 7 dependencies and 16 risks.
- Added findings FND-124 to FND-140 and open issues O62 to O64. New proposals: PRP-20 to PRP-27.
- Worked out whether communication needs a Digital Twin of its own. Claude's answer is no, and it's Cody's to overturn (specs/04).
- Credited Edition 4 for the coverage rule it already had (Ed4-H02).
- No vendor, agency, phone company or anyone else was contacted, and no message was sent.
- Q16 is pending.

## 0017 · 2026-12-23

Texting patients becomes a system of its own. Question 15 was open when the note came in, and it still is.

- Saved both messages word for word and traced them, in 13 parts, to decisions, requirements and specs.
- Logged D93 to D96.
- Added specs/17 on the patient line: sign-up from registration, texts that run by themselves, clinicians texting patients, booking and moving visits, reading replies, supplies and refills. Updated thirteen other specs and the product map.
- Added 13 requirements from the note, 6 from outside rules and 5 proposals, each with a test. 451 in all.
- Added five capabilities, 79 in all: signing a patient up, clinicians and patients texting, booking and moving visits, reading every reply, and supplies and refills.
- Added 11 actions to the catalog, 71 in all. None is approved.
- Added three shared records, 19 in all with 284 fields. No earlier field changed.
- Added eight scenes to the simulated world, 69 in all, and four steps to going live, 40 in all.
- Added two kinds of source data (55), three connections (69), three vendors (163), one way in (42), two failures (41) and two threats (18). Read the public pages of seven companies that already text patients.
- Grew conflicts to 110 (12 from this) and possible inventions to 51.
- Added 12 working measures (172 with the official ones), 27 sources (368 in all), 4 assumptions, 3 dependencies and 6 risks.
- Added findings FND-116 to FND-123 and open issues O59 to O61. New proposals: PRP-17 to PRP-19.
- Updated the rule on stopping texts, which changed on November 25, 2026 (S342).
- No vendor, agency, phone company or anyone else was contacted, and no text was sent.
- Q15 is pending, the same as before.

## 0016 · 2026-12-23

Question 14 answered. The question changed from what should reach a person to what always has to happen, and that now governs the whole product.

- Saved the answer word for word and traced all 70 written lines, in 74 parts, to decisions, requirements and specs.
- Logged Q14-A and D82 to D92.
- Added specs/16 on getting from a finding to a proven fix. Updated every other spec and the product map.
- Put each of Claude's twelve proposed protections through the answer's ten checks, reworded most of them, split one in two and added 26 that were missing. 39 drafts are in registers/PROTECTIONS.csv, and none is approved.
- Added 46 requirements from the answer, 14 from outside rules and 3 proposals, each with a test. 427 in all.
- Added six capabilities, 74 in all: protections, finding out first, whether it's already handled, what keeps causing it, one true medicine list and what happens after something goes wrong.
- Added four shared records, 16 in all with 248 fields. No earlier field changed its number. One was renamed (REC-9.08).
- Added 72 rows to the triage register, 23 to FAITH's own twin and 17 to the simulated world. Added three steps to going live, 36 in all.
- Grew conflicts to 98 (23 from this answer) and possible inventions to 48.
- Added 14 working measures (160 with the official ones), 45 sources (341 in all), 7 assumptions, 5 dependencies and 10 risks.
- Added findings FND-100 to FND-115 and open issues O56 to O58. New proposals: PRP-14 to PRP-16.
- Corrected Claude's own example: a daughter throwing out old bottles says nothing about two new pills.
- Corrected the record on pharmacy fills. Several home health charts can already ask for them.
- Found that no requirement mentioned medicines, and added the review federal rules require (HH-175).
- No vendor, agency, nurse line or anyone else was contacted.
- Q15 is pending.

## 0015 · 2026-12-23

Question 13 answered. FAITH belongs to no vendor. Every way in is designed from the start, and permission decides when each one goes live.

- Saved the answer word for word and traced all 405 written lines, in 127 parts, to decisions, requirements and specs.
- Logged Q13-A and D62 to D81.
- Added specs/14 on FAITH's own picture of health care and specs/15 on getting an agency connected. Rewrote specs/06. Updated every other spec and the product map.
- Added 66 requirements from the answer, 13 from outside rules and 1 proposal, each with a test. 364 in all. HH-213 moved from proposal to decision.
- Added seven capabilities, 68 in all. Every page now says what the capability needs to see and how it does under six information conditions.
- Added 23 registers: the vendor inventory (160 vendors and products), kinds of system (33), ways in (41), ways to exchange information (27), connector facts (30), connections (66), states (12), connector tests (23), FAITH's own picture of health care (47 kinds of thing), code sets (30), which source governs (26), the twin of an agency's information (19), ways to use FAITH (23), the simulated world (44), failures (39), security controls (20), threats (16), steps to going live (33), what each capability needs, how each kind of data can arrive, what each connection adds to Live Reimbursement Gap Detection, how each SHP item gets matched, and the trace.
- Worked all 80 SHP items again on the answer's ten questions. The old count of 45 and 14 is replaced.
- Gave each agency's information a twin of its own, which the answer left to Claude.
- Corrected five things Claude had wrong: the walking example, the SHP count, when a live chart would catch a problem, how old public comparison files are, and a plan that had someone making files every day.
- Grew the shared records to twelve and 176 fields, source data to 53 kinds, conflicts to 75 (20 from this answer) and possible inventions to 39.
- Added 12 working measures (146 with the official ones), 95 sources (296 in all), 9 assumptions, 7 dependencies and 13 risks.
- Added findings FND-81 to FND-99 and open issues O52 to O55.
- Replaced by the answer: PRP-12. New: PRP-13.
- Found that nothing required Vitalnote to tell an agency about a breach, and added it (HH-174).
- No vendor, agency or anyone else was contacted.
- Q14 is pending.

## 0014 · 2026-12-23

Question 12 answered. Two keys approved, inside a design for triage, human attention, independent checks, resilience and governance. Every requirement now has an engineering specification in first draft.

- Saved the answer word for word and traced all 172 written lines, in 100 parts, to decisions, requirements and specs.
- Logged Q12-A and D44 to D61.
- Wrote 61 capability specifications in specs/capabilities, each with the seventeen parts, the eleven facts and what simulation can and can't show. registers/CAPABILITIES.csv holds the same content.
- Updated every spec and the product map. No separate document holds a decision by itself.
- Added 66 requirements from the answer, 9 from outside rules and 1 proposal, each with a test. 284 in all. HH-205 and HH-212 moved from proposal to decision.
- Added registers for triage (60 rows), disruptions (11 kinds), source data (41 kinds, each labeled), shared records (9 records and 120 fields), conflicts (55 since Question 8) and possible inventions (31, confidential).
- Added thirteen states to FAITH's own twin and, for each of the 60 actions, when it goes back to a person. Took the ladder out of the action list and specs/06.
- Added 19 working measures (134 with the official ones), 31 sources (201 in all), 6 assumptions, 4 dependencies and 9 risks.
- Added findings FND-65 to FND-80 and open issues O49 to O51.
- Restored a requirement on matching people to records that version 0.4 had and the living set didn't (HH-161).
- Approved: PRP-11, with changes, and PRP-04. New: PRP-12.
- The question list now says what waits on each decision.
- Q13 is pending.

## 0013 · 2026-12-23

Question 11 answered. It adds a full authority and automation design, and a Digital Twin of FAITH itself.

- Saved the answer word for word and traced all 196 written lines to decisions, requirements and specs.
- Logged Q11-A and D30 to D43.
- Added specs/12 on authority and automation and specs/13 on FAITH's own Digital Twin. Updated every other spec and the product map.
- Added 41 requirements from the answer, 10 from outside rules and 1 proposal, each with a test. 208 in all. HH-211 moved from proposal to decision.
- Added registers for authority (21 factors and 15 situations), trouble (20 kinds), removable work (14 kinds), automation value (25 criteria), FAITH's own twin (17 facts and 25 parts) and a proposed action catalog (60 home health actions).
- Added 16 working measures (115 with the official ones), 40 sources (170 in all), 4 assumptions, 4 dependencies and 7 risks.
- Added findings FND-50 to FND-64 and open issues O46 to O48.
- Approved with changes: PRP-10. New: PRP-11.
- Settled the open question about a twin of FAITH's own. There is one.
- Q12 is pending.

## 0012 · 2026-12-23

Question 10 answered. FAITH's record of its own value stays a report and doesn't set the price, for now.

- Logged Q10-A as confirmed for now. HH-209 moved from proposal to decision.
- Price by agency size, yearly bands and a guarantee weren't answered. They stay open under O16.
- Added HH-142, a federal rule that every chart entry is approved by the person who wrote it, and HH-211, a proposal for Question 11. 156 in all, each with a test.
- Added 2 sources (130 in all), 1 assumption and 2 risks, all about what FAITH may do outside itself.
- Q11 is pending.

## 0011 · 2026-12-23

Question 9 answered. It adds accountability at every level, financial and growth intelligence, and FAITH as a business.

- Saved the answer word for word and traced all 118 written lines to decisions, requirements and specs.
- Logged Q09-A and D19 to D29.
- Added specs/10 on accountability and oversight and specs/11 on finance, growth and strategy. Updated every other spec and the product map.
- Added 35 requirements from the answer, 4 from outside rules and 2 proposals, each with a test. 154 in all. HH-206 and HH-208 moved from proposal to decision.
- Added registers/FINANCIAL-AREAS.csv with the answer's thirty areas and registers/VITALNOTE-MEASURES.csv with its thirteen items for Vitalnote.
- Added the answer's sixteen signs of failing leadership or oversight to registers/HIDDEN-REALITY.csv, now 42.
- Added 17 working measures (99 with the official ones), 20 sources (128 in all), 6 assumptions, 4 dependencies and 8 risks.
- Added findings FND-37 to FND-49 and open issues O41 to O45.
- Approved: PRP-07. Settled by the answer: PRP-05. New: PRP-08 and PRP-09.
- Corrected the enrollment freeze dates. The extension started November 13, 2026, and agencies have been able to add locations again since that day.
- Q10 is pending.

## 0010 · 2026-12-23

Question 8 answered. It becomes a foundation for the whole product.

- Saved the answer word for word and traced all 115 written lines to decisions, requirements and specs.
- Logged Q08-A and D11 to D18.
- Added specs/09 on how FAITH judges and improves an organization, and updated every other spec.
- Added 34 requirements from the answer, 7 from outside rules it brings in and 3 proposals, each with a test. 113 in all.
- Added registers/HIDDEN-REALITY.csv, which turns the answer's 26 examples into things FAITH can look for.
- Added 13 working measures, 33 sources (108 in all), 5 assumptions, 6 dependencies and 7 risks.
- Added findings FND-26 to FND-36 and open issues O32 to O40.
- Approved: PRP-01 and PRP-02. Covered by the answer: PRP-03. New: PRP-05 to PRP-07.
- Corrected the open question about a final set of twins. There isn't one.
- Added discovery/QUESTIONS.md, which lists every decision that still needs Cody and what Claude can research alone.
- Q09 is pending.

## 0009 · 2026-12-23

Fills in what the first review found missing. No founder decision changed.

- Logged D10, the order for moving from discovery to engineering.
- Added a status for each of the 25 findings.
- Read the four Medicare participation sections that were listed and not yet read: infection control, skilled services, compliance with laws and emergency preparedness.
- Added requirements HH-125 to HH-130 with tests, 69 in all.
- Added registers/MEASURES-ADDED.csv with 51 official measures and 18 working ones.
- Recorded how value-based purchasing points and both star ratings are calculated.
- Moved seven SHP items from not defined to partly defined. Nine remain. The matrix now shows the status at handoff beside the current one.
- Added 22 sources, 75 in all.
- Q08 still pending.

## 0008 · 2026-12-23

Claude picks up discovery from the handoff package.

- Read all 48 files in the package. All 47 listed in the manifest match their checksums.
- Kept the original package unchanged in baseline/handoff-0007.
- Logged D08 (how we work together) and D09 (what the documentation spans).
- Added 25 findings, open issues O20 to O31 and proposals PRP-01 to PRP-04.
- Added 53 sources, 63 requirements with tests, 13 assumptions, 17 dependencies and 15 risks.
- Compared 80 SHP items with the package.
- Gave 399 historical items a proposed disposition.
- Started the eight living specifications and the whole-product map.
- Q08 asked again with two proposed corrections. Still pending.

## 0007 · 2026-12-23

Handoff package as received. Q01 to Q07 confirmed. Q08 pending.
