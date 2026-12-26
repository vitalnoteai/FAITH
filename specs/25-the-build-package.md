# 25. The build package

Living draft, checkpoint 0030. Covers F01, F03, F09, F11 and F12. This is the page an engineer opens first. It ties every part of the product to its spec, requirements, capability, screens, data and tests, says what order to build in, and says plainly what isn't here yet. **Engineering isn't authorized.** This gets the repository ready for it and starts nothing.

## Settled

- The repository has to hold everything needed to engineer the pilot (D146), with ADAPT and the whole product counted in (D147), and a full agency's worth of data (D148).
- Everything is built, tested and launched on made-up patients, for under 100 dollars a month (D140, D141). Real patients start with a signed contract (D142).
- The phone and tablet screens follow design edition 1.1 (D145, HH-721), the desktop screens follow editions 1.2 and 1.3 (D149, HH-723), and the workflow, patient and family screens follow edition 1.3 (D151, HH-725).
- One codebase, and a separate private setup for each agency (D143, HH-718).
- One made-up patient goes through every part first, then the whole agency (D118, HH-717).

## Where everything is

| Part | What it does | Spec | Capabilities | Requirements | Desktop screens | Workflow screens | Still missing |
|---|---|---|---|---|---|---|---|
| Intake | Reads the packet, runs the four voices and starts the patient's record | specs/23 | CAP-105 CAP-35 CAP-10 | HH-695 to HH-701 | 4 | RF01 RF02 RF03 RF04 | A drawing of the question to the office. The document's ten checks and four voices put into RF01 and RF02 |
| ADAPT | Sorts what the clinician enters into every section, asks about what is missing and carries the signed note to the chart | specs/22 | CAP-96 CAP-97 CAP-98 CAP-99 CAP-100 CAP-34 CAP-23 | HH-625 to HH-650 | 8 | ADP1 ADP2 ADP3 ADP4 | Drawings of the visits that aren't nursing, the brief, and signing. Homecare Homebase's own section names, which Cody or an agency gives in their own words. Counsel on signing |
| Tracking | Watches every open item, date and measure | specs/24 | CAP-102 CAP-103 CAP-104 | HH-655 to HH-671 | 15 | CN01 CN02 CN03 | Medicare's numbers for expected function, and a drawing of the comparison. Drawings of the locked goal, the 31 days and supplies before a visit |
| FAITH's translation | Turns one fact into the right words for each job | specs/24 | CAP-101 CAP-11 CAP-21 | HH-651 to HH-654 | 5 | None | A drawing of the four voices in one row |
| Orders | Matches each order to the visit behind it and follows the signature | specs/24 | CAP-32 CAP-104 | HH-675 HH-689 HH-105 HH-125 | 1 | None | A drawing of unsigned orders by doctor and age |
| Communications | Sends what has been approved and finds a person when someone is needed | specs/18 | CAP-80 to CAP-95 | HH-536 to HH-624 | 10 | PF01 PF02 PF03 PF04 PF05 PF06 PF07 PF08 | A supplier, only when an agency's contract needs one |
| Reimbursement | Finds what would stop a claim while it can still be fixed | specs/11 | CAP-15 CAP-36 CAP-37 CAP-107 | HH-670 HH-673 HH-683 HH-684 HH-685 | 12 | None | Medicare's rate files and grouper loaded. A drawing of the record request |
| Business development | Follows each referral from promise to outcome | specs/23 | CAP-106 | HH-702 to HH-712 | 3 | BD01 BD02 BD03 | Drawings of the partner page's two halves, promised starts and each day's referrals. Counsel on how partner pages may be used |
| Leadership | Ranks what matters by harm, deadline and size | specs/24 | CAP-103 CAP-41 CAP-22 | HH-664 HH-665 HH-666 HH-724 | 11 | BD04 BD05 BD06 | Drawings of the five things to fix and of the patient list a gauge opens |
| Medicare comparison | Shows Medicare's published numbers with their dates, beside our patients' real change | specs/24 | CAP-107 CAP-06 CAP-57 | HH-668 HH-669 | 5 | None | Medicare's public files loaded, and a drawing of its number beside ours |
| Safety and authority | Checks every action before it happens | specs/12 | CAP-28 CAP-29 CAP-69 | HH-029 HH-211 HH-215 | 6 | None | Signers for the 42 protections before a real patient |
| Behind every part | Sign-in, setup, connections, workflows, testing, recovery and the states every screen shares | specs/07 | CAP-01 CAP-02 CAP-07 CAP-51 CAP-53 CAP-56 CAP-65 CAP-66 | HH-713 to HH-723 HH-725 to HH-728 | 33 | None | Drawings of the day an agency's chart is down, and of an agency leaving |

registers/PRODUCT-PARTS.csv has the same table with every design screen and data file. Each requirement's test is in registers/REQUIREMENTS.csv, and the capability page has the seventeen parts of its engineering specification.

## The screens

| Edition | Governs | Where | Listed in |
|---|---|---|---|
| 1.1 clinician | The clinician's phone and tablet, 35 screens at three sizes | docs/design/faith/1.1-clinician | registers/DESIGN-SCREENS.csv |
| 1.3 workflow | 25 screens at four sizes: referral review, patient needs, ADAPT, partners, where work waits, patients and families | docs/design/faith/1.3/boards | registers/WORKFLOW-SCREENS.csv |
| 1.3 desktop | The 110 desktop screens an agency may see. Also the logo, fonts, icons and sizes | docs/design/faith/1.3/desktop | registers/DESKTOP-SCREENS.csv |
| 1.2 desktop | Three screens that are Vitalnote's own: EX05, AS01 and AS06. The rest is kept as history | docs/design/faith/1.2-desktop | registers/DESKTOP-SCREENS.csv |

Each desktop screen is tied to its part of the product and its capabilities in registers/DESKTOP-SCREENS.csv. For each one the package gives a path, a rule, an exception and a test example, and edition 1.2's ENGINEERING.md has fifteen scenes that cross screens. A CL number means the same subject in both editions at a different size, so say the edition with it.

**Layout from the boards, content from the document.** The designers of 1.3 didn't have the product document or the gap list, and their README says so. Two boards use names that match ours and mean something else. RF01's ten checks are intake paperwork, and the document's are what Medicare and the patient need. RF02's four voices are four people, and the document's are documentation, order, clinician and twins. Build the layout and put the document's content in it. registers/WORKFLOW-SCREENS.csv says what changes on each of the 25.

**What the screens don't show yet.** registers/DESIGN-GAPS.csv has 27 rows. One is drawn, which is everything patients and families see, 10 are partly drawn, 14 aren't drawn and two are settled. Each row says what's left. The words, data and tests for all of them are written.

**Three things to know when building from the boards**

- The sidebar shows every workspace so a reviewer can look around. In the product each person gets only what their job allows, and the rest never arrives.
- Eleanor, Mara, Nora and the North branch numbers are the design's own examples. The build runs on data/made-up-agency, which has four branches.
- Vitalnote's revenue, costs and invention names appear on EX05, AS01 and AS06, in edition 1.2 only. They belong in Vitalnote's own workspace and never in an agency's app (DSG-26).

## The order to build in

Twelve steps. Each one ends with something running that can be shown, and none starts on the promise of the one before. registers/BUILD-ORDER.csv has the capabilities, requirements and data for each.

| Step | What gets built | Done when |
|---|---|---|
| 1. The base | One app and one database with an identity for every person and every part of FAITH. The shared records. A loader for the made-up agency and a clock that can be set to any day. A log of every read, change and refusal. A count of AI use | Two made-up agencies run from one codebase and neither can reach the other. Set the clock to June 15, 2026 and nothing later shows |
| 2. The rule library | Every visit type, skilled need, chart section and payer rule as data with a start date, an end date and a source. Dates are worked out by plain code, never by a model | Every window comes out right on both sides of its limit, for all 1,000 patients, with no AI running |
| 3. Intake | The referral record, page reading, the ten checks, the four voices at the referral, one question to the office, the 48-hour clock and the first brief | Ruth's three items open and close on their days. Then the packet mistakes are scored against the key |
| 4. ADAPT | The brief, entries on the device, sorting, questions, scores before the comparison, review, signature and sync. The clinician's screens follow edition 1.1, and dictation follows 1.3 | No sentence without an entry, no number changed and every planted gap asked about. A day with no signal loses nothing |
| 5. Tracking and the needs list | The needs list for each patient, skilled needs one by one, function against expected, and success locked at the start | Day 21 shows what the walk-through says it shows, worked out from her record |
| 6. Between the visits | Orders, schedule, approvals, medicines, supplies, hospital stays, recertification, discharge and the 31 days | The planted mistakes of these kinds are found, and the ones that only look wrong stay quiet |
| 7. Claims and denials | What would stop a claim, codes with the words behind them, record requests, denials with the missing piece, and a person authorizing | Each held claim names one missing thing, and the money ties out to the penny |
| 8. Messages | Approved messages, replies and finding a person. No real phone is used | Ruth's day 12 runs from the calf to the closed item, with every stage proved apart |
| 9. Business development | Openings, promises, the daily referral view, the partner page in two halves and the one shared line | The four offices with poor packets and the three with sicker patients come out as the key has them, and neither gets blamed for the other |
| 10. Leaders and Medicare | Where it's stuck, one action with a date, Medicare's published numbers beside the agency's own, and SHP's items on the same data | North's cause is found from the counts, and no staff name reaches a leader |
| 11. The whole agency | All 1,000 patients, every flag scored, every failure staged, every role signed in | Every kind of flag has its caught, missed and false counts. At least 8 of 10 are real for each kind |
| 12. The exam and the first agency | The outside cases once, for the release. Then an empty copy of the same code for the agency that signs | The exam has at least 100 outside cases and its result is on file. Ruth runs on the new setup, and is then cleared out |

specs/07 sorts the capabilities into ten layers by what leans on what. This order cuts through those layers from top to bottom, because Ruth needs a thin piece of nearly every part. The rule that joins them: a step can use the first version of an earlier capability, and never one that doesn't exist yet.

**Nothing outside FAITH changes** until cutting back and recovery work (CAP-51). On made-up patients that means every message, claim and order goes to a stand-in.

## What it's built from

Ordinary parts that run anywhere (HH-720): a standard PostgreSQL database, a packaged app, plain file storage and a sign-in that isn't tied to one host. Three pieces are left open on purpose, with different ways to do each. The engineer picks at step 1 and writes down why.

| Choice | One way | Another | A third | What should decide it |
|---|---|---|---|---|
| Screens on the clinician's device | A web app that installs and works offline. One codebase for phone, tablet and desktop | A native app for each kind of device. Best control of storage and the microphone, twice the work | A web app inside a thin native shell. One codebase, with native storage and microphone | Whether a full day in the West branch with no signal survives on a mid-range phone. My pick is the third if the first fails that test |
| Rules | Tables with dates, read by plain code | A rules engine off the shelf | Code with a version for each rule | Whether a clinician can read a rule and sign it. My pick is the first |
| Work that waits, retries and has deadlines | A job table in the same PostgreSQL | A queue service on the host | A workflow engine | Whether it survives a crash and runs on both hosts. My pick is the first, because it adds nothing to move later |

Four things don't get a choice:

1. Dates, counts, sums and rule checks are plain code. A model never works out a deadline.
2. A model never decides what's allowed. A separate part with fixed logic does (HH-342).
3. No fact shows without its source, its time and how old it is.
4. Money fields, partner results and staff names are left out of a screen's data when that person can't see them. Hiding them on the page isn't enough.

## The records

registers/DATA-CONTRACTS.csv has every field of the thirty-five shared records. Ten are new with this checkpoint: Visit entry, Note section, Note line, Note version, Function comparison, Skilled need on a patient, Need line, Referral, Referral check and AI call (REC-26 to REC-35). registers/DATA-MODEL.csv has the kinds of thing they describe.

## The made-up agency

data/made-up-agency holds a whole agency, from the first referral on February 2, 2026 until the last episode is paid and closed (HH-713). Its README says what's in each folder. registers/MADE-UP-AGENCY.csv takes the 59 kinds of source data one at a time and says which file holds it, or why none does.

| What | How many |
|---|---|
| Patients | 1,000 |
| Visits made | 21,676 |
| Visits missed or refused | 596 |
| Documents | 31,438 |
| Orders | 1,411 |
| Assessments | 2,387 |
| Claims | 2,193 |
| Staff | 134 |
| Referral offices | 25 |
| Payers | 6 |
| Records about the operation around the patients | 50,926 |
| Records FAITH may read, in all | 132,346 |
| Patients with a planted mistake | 400 |
| Planted mistakes | 776 |
| Kinds of mistake | 24 |
| Clean patients who look wrong | 333 |
| Things about them that only look wrong | 555 |
| Questions ADAPT should ask | 2,806 |

Of the 59 kinds of source data, 46 are filled, 6 are real public files that still have to be loaded, 2 are FAITH's own and fill when it runs, and 5 aren't in it, each with the reason.

**How it's meant to be used**

- Load each record at its known_at time. Set the clock to any day, and nothing later exists yet (HH-716).
- FAITH never opens answer-key. Only the scorer does (HH-714).
- The scorer gives three counts for each kind of flag: caught, missed and false. registers/FLAGS.csv has the 24 real kinds and the 13 that only look wrong (HH-715).
- data/made-up-agency/build/generate.py makes the same agency again, record for record, and verify.py checks it with code that shares nothing with the generator.

**What it can't tell you.** The people who wrote the rules also wrote these patients, so doing well here proves FAITH does what we meant and nothing about real care. No outside clinician has judged how real it reads (OD-36). The notes come from a few hundred phrases put together many ways, so real notes will be stranger.

## The second agency, made by someone else

Juniper Shoals is a made-up agency Cody brought from an outside source (D152). It sits in the FAITH repository at GitHub, in tests/fixtures/juniper-shoals-v2 on main, and not in this one. One command there checks it and rebuilds its database (HH-726).

| | Ours | Juniper Shoals |
|---|---|---|
| Patients on service | About 360 on the busiest day | 1,000 on November 30, 2026 |
| Patients in all | 1,000 | 4,821 |
| Visits made | 21,676 | 116,075 |
| Visits run | February to October 2026 | April 2025 to November 2026 |
| Assessments | The ten function items | The full form |
| Staff | 134 | 280 |
| What clinicians dictated | Yes | No |
| Answer key | Yes | No. Its notes name two planted problems: 374 claim lines for visits that were never completed, and 199 repeated referrals |

They do different jobs. Ours has the answers, so it scores FAITH. Theirs is bigger, laid out differently and built by someone else, so it shows whether FAITH holds up on records we didn't write. registers/OUTSIDE-AGENCY.csv takes the 59 kinds of source data one at a time: it has 21, part of 20, and none of 18.

## Faxing in a patient and working him by hand

Cody can fax a made-up referral and chart that patient himself, all the way through (D154, HH-727). Nothing about it is scripted. The patient goes into the running made-up agency beside the other 1,000, with the same staff, caseloads, schedule and payers (D155).

**Two ways in, one path after that.** A real fax number that only receives, or the same packet dropped into the fax inbox on screen. The inbox works from step 3 and costs nothing. The number runs about a dollar a month and under a cent a page at one company's list price (S462), and Cody says yes before it's bought.

**A real number can get a real person's fax by mistake.** So it takes faxes only from numbers on a short list, and only with MADE UP printed on the pages. Anything else is held unread and deleted, and Cody is told that one came.

**He can be anyone.** Intake, nurse, therapist, aide, doctor, biller or manager, one at a time, seeing only what that person sees. Stand-ins play whoever he isn't: the doctor who signs in a few days, the payer that answers and the pharmacy. He can take over any of them.

**The clock is his.** Next visit, next day, or any date. Every deadline, reminder and stand-in follows it. He can save his place, go back to it, or start over.

**He keeps adding to it.** When the platform is finished it's running on the whole made-up agency, and Cody keeps putting more in to test it, with no code (HH-728).

| What he adds | How |
|---|---|
| Patients and referrals | Fax, the inbox, typing one in, or a file with many |
| Records | Documents, visits, orders, staff, offices, payers, claims and messages, one at a time or from a file |
| Processes | A new rule, visit type, form, message, approval or step in a workflow, set up on a screen as data with a start date |
| What FAITH should catch | If he writes down the right answer, that patient becomes a test that runs every time from then on |

Everything he adds carries his name, the time and a batch, so one batch can be taken back out. The first 1,000 patients are scored by themselves against their answer key, and his are scored against the answers he wrote. After each new process the earlier tests run again, so he sees right away if it broke something.

| After step | What he can do with his patient |
|---|---|
| 3. Intake | Fax the packet, see the ten checks and the four voices, send the one question, and accept or decline |
| 4. ADAPT | Chart the start of care and every visit on a phone |
| 5 and 6 | See the needs list, orders, schedule, skilled needs, function, recertification, discharge and the 31 days |
| 7. Claims and denials | Clear the claim, authorize it and work a denial |
| 8. Messages | Text the patient and call the doctor's office, all stand-ins |
| 10. Leaders and Medicare | Open him from a leader's gauge |

data/practice-referral has a seven-page packet for Virgil Stonebraker, with problems planted in it, and a guide with what FAITH should catch and a story to chart. FAITH never reads the guide.

## What isn't here yet

An engineer can start step 1 without any of these. The last column says which step needs each one.

| What's missing | What it holds up | Where it comes from | Needed by |
|---|---|---|---|
| Drawings for 14 things the document added, and the rest of 10 that are partly drawn (registers/DESIGN-GAPS.csv) | How those parts look. What they do, their data and their tests are written | A next edition of the design, or the builder's proposal for Cody to approve | Step 3 for the question to the office, step 4 for the visits that aren't nursing |
| The exact numbers for expected function | Expected scores for everyone but Ruth. The method is read (registers/RULES.csv), and Medicare prints the numbers too rounded to use | One free spreadsheet from Medicare, named in data/medicare/README.md. It can't be opened from this workspace | Step 5 |
| The wage index, the comorbidity lists and the grouper | Exact payment for a real address and diagnosis. The 2027 rates, all 432 weights and thresholds and the function points are in data/medicare. The made-up claims use invented amounts and say so. Juniper Shoals' 2026 thresholds don't match how Medicare says they changed, so they aren't used for payment | Free files from Medicare, named in data/medicare/README.md | Step 7 |
| The exact words of each rule, and a qualified person's yes to each reading | Trust in any window. 48 rules are read again and dated in registers/RULES.csv. State rules and payer contracts aren't | The rule text itself, copied in as each rule is built | Step 2 |
| At least 100 cases written by clinicians, coders and billers who didn't build it | The release exam. data/made-up-agency/exam has the form they fill in | People who aren't on the project (OD-36) | Step 12 |
| What an approved partner may write into Homecare Homebase | The approved connection. Side by side needs nobody's yes | Homecare Homebase | The first agency |
| A clinical signer for each of the 42 protections | Real patients only. All 42 are on for the made-up agency | A nurse, a pharmacist or a lawyer, line by line | The first agency |

## Points that need a staged scene

The made-up records cover most of the 23 points between visits. These can't sit in a file, because they're events. Each is a short scene someone runs on purpose, and the requirement's own test says how.

| Scene | Requirement |
|---|---|
| The chart goes down at 7 a.m. for a day | HH-691 |
| An agency leaves and wants everything back | HH-692 |
| The drafting model stops in the middle of a visit | HH-650 |
| The same visit is edited on two devices with no signal | HH-643 |
| The device loses its connection for a day and then syncs | HH-642 |
| The route to the chart fails halfway through 50 notes | HH-637 |
| AI use passes 75 dollars, and then 90 | HH-719 |
| One office tries to open another office's patients | HH-705 |

## What can be said about it

Until a contract measures it, one sentence: on 1,000 made-up patients, FAITH caught this many of the planted problems and raised this many false alarms (HH-722). Nobody says it improves outcomes, saves time or money, or beats SHP.

## Still open

- The choices in the table above, which the engineer makes at step 1.
- Passing marks for ADAPT's sorting (specs/22). The clinical lead sets them before the first scored run.
- Whether the sizes of the made-up agency change. They're marked Added in the document, so Cody can change any of them, and the generator takes the new number.

## Requirements that live here

HH-713 to HH-723, HH-725 to HH-728. Full text, tests and status are in registers/REQUIREMENTS.csv.
