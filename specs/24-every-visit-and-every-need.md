# 24. The whole episode: every visit, every need and the points between

Living draft, checkpoint 0028. Covers F03, F04, F05, F06, F08, F09 and F10. From Cody's document of 2026-12-24, pages 6, 7, 20 to 22, 25 to 39 and 46 to 50, written so it can be built. Nothing here is built, and engineering isn't authorized.

## Settled

- For each patient FAITH compares what the documentation says, what the order is, what the clinician says and what the twins say it should be (D128).
- It covers every visit type and every kind of skilled need (D135).
- It shows what each patient needs, and where the agency is stuck (D136).
- It runs from before the referral to 31 days after discharge (D137), and the points between the visits are part of it (D138).
- Comparison numbers come from Medicare directly, shown as published (D139).
- The clinician always decides what's true about the patient.

## The four voices

| Voice | Where it comes from | What it can't do |
|---|---|---|
| Documentation | Notes, hospital papers, results, other disciplines | Prove something happened that nobody wrote |
| Order | Signed orders and the plan of care | Change by itself. A new order changes it |
| Clinician | What the person in the home says and scores today | Settle what the order meant |
| Twins | The rule in force that day, the plan's rules, the published formula | Say what's true about the patient |

They're compared at five stages: referral, visit, order change, claim and discharge (HH-651). Agreement stays quiet. Disagreement opens one item (HH-652). If the patient or family says something different, that's its own line in their own words (HH-654).

**Making one item out of a mismatch**, in order:

1. Are they about the same thing, the same day and the same part of the day? If not, both can be true, and nothing opens.
2. Has it already been settled in the record? If so, nothing opens.
3. Do other mismatches come from the same cause? Then it's one item with that cause.
4. Is it a safety question? Then a nurse hears now, whatever else happens.
5. Who can settle it? The kind of question decides (HH-653).
6. What would close it? Only the record can.

| Kind of question | Who gets it |
|---|---|
| What's true about the patient | The clinician |
| What was ordered, or what the provider's own note says | The provider's office |
| Coverage or a claim | The biller |
| Two clinicians disagree, or a deadline passed | The care manager |
| The rule itself is unclear | The agency's reviewer, then counsel |

registers/FLAGS.csv has the 24 kinds of mismatch planted in the made-up agency, how to find each one from the records, and 13 things that only look wrong. Eight of every ten flags of a kind have to be real, or that kind stops interrupting people until it's fixed (HH-671). Missed ones are counted too. A notice a rule requires always goes out.

## Every visit

registers/VISIT-TYPES.csv holds the eight points where Medicare wants an assessment or a record and thirteen other kinds of visit, each with what sets it off, who may do it, the window, what it has to have, what it changes and what happens if it's late (HH-655, HH-657).

The close calls, worked out by plain code and confirmed by a clinician (HH-656):

| What happened | What it means |
|---|---|
| In the hospital under observation, however long | Not a transfer. No resumption is due |
| Admitted 24 hours or more, not only for tests, expected back | Transfer, not discharged. Visits on hold |
| Home on days 56 to 60 | One visit can be the resumption and the recertification both |
| Home before day 56 | Resumption within 2 days. Recertification is still days 56 to 60 from the original start |
| Still in the hospital past day 60 | A new start of care when they're home |
| Recertification missed | Do it as soon as it's found, write why, ask the Medicare contractor. Never discharge and readmit to reset the clock |

The recertification window always counts from the original start. A return never moves it.

## Every skilled need

registers/SKILLED-NEEDS.csv holds seventeen kinds Medicare describes, plus the answer for when nothing fits (HH-658). Each need on a patient is tracked by itself (REC-31), and every visit asks whether the reason we're here is still true (HH-659). Four rules hold everywhere:

- Not improving is never by itself a reason to stop (HH-660).
- One need can end while another goes on. The wound closed and the new diabetes teaching didn't.
- Occupational therapy counts as the qualifying need only once it's continuing.
- When nothing matches, FAITH says this doesn't match a known kind of skilled need, asks Medicare's own questions and sends it to a named reviewer (HH-661). That isn't the same as not covered, and care doesn't stop.

## What each patient needs

One list for each patient, six things on each line: what, why, by when, from whom, what's in the way and what closes it (REC-32, HH-662). It redraws from the visits, orders, needs, payer and goals whenever one of them changes. An empty list with a source nobody has checked says can't tell, and when that source was last read (HH-663).

## Where it's stuck

Every open or late line, added up five ways: branch, step, discipline, office or payer, and who has it now (HH-664). Three things stay apart, because they're usually different people: who has it, where it began and what's in the way. Counts always sit against the number of patients, or the biggest branch always looks worst. It ends in one sentence, one action with a name and a date, and the same count again on that date (HH-665).

**Clicking a gauge (HH-724).** A leader's first view is numbers. Clicking a gauge opens the patients who make it up, the list adds up to the number, and each patient opens to the records behind it (D150). Every opening is logged.

**Who sees a name (HH-666).** The patient's team sees who has each piece of work. A pattern about a person reaches that person first, and their manager 2 business days later, or at once when a patient could be harmed. Leaders above that see the step, the branch and the count.

## What a successful episode is

Set for each patient at the start and locked (HH-667).

| The patient | Success is |
|---|---|
| Expected to improve | Reaching the function Medicare's formula expects |
| Needs help staying stable | Staying stable |
| Declining | The comfort, safety and support goals they chose |

For everyone it also looks at unplanned hospital stays, whether ordered visits were done, and whether they left with what they needed. Each shows by itself. Nothing is called successful until 31 days after discharge. Changing the goal later takes a clinician's reason, and the old one stays.

## Function against expected, and Medicare's numbers

Ten function items, each 1 to 6, add up to 10 to 60 (HH-668). Medicare publishes the formula for what's expected at discharge. FAITH shows it only after the clinician has scored. Ruth starts at 34, is expected to reach 45.2 and leaves at 49.

Medicare's published numbers show exactly as published, with their period and date, beside the agency's own patients' real change (HH-669). The two are never blended, and one customer's data never goes into another's comparison.

**The payer twin (HH-670).** For each plan: whether approval is needed and when, the first block of visits, when to ask for more, how it pays, denial reasons and the last day to appeal. agency/payers.csv has six made-up ones, no two alike. Clinicians see what the plan needs and never the money.

## The 23 points between the visits

Where things fall through today. Each has an owner and a way to close, and Cody can drop any of them by its part number (N3-P083 to N3-P105).

| Point | What FAITH does | Requirement |
|---|---|---|
| Eligibility | Checks at referral, before each period and when the month changes, and shows the date | HH-672 |
| Approvals | Counts visits used against approved, and starts the next request early from signed notes | HH-673 |
| Scheduling | Compares ordered, scheduled and done every day | HH-674 |
| Unsigned orders | Follows each by age and doctor, one reminder path for each office | HH-675 |
| Care coordination | One shared list of open concerns | HH-676 |
| Medicines | Three lists side by side, and a nurse settles each difference with the prescriber | HH-677 |
| Supplies | Lists what the plan needs before the visit, and whether it's in the home | HH-678 |
| Hospital admission | Holds visits once a person confirms, sends the transfer summary, tracks the stay | HH-679 |
| Coming home | Opens the 48-hour clock and compares before and after | HH-680 |
| Recertification | Opens the five-day window with the four voices | HH-681 |
| Discharge | Tracks goals, notices, instructions and the next doctor visit | HH-682 |
| Coding | Shows the words behind each code, and a coder decides | HH-683 |
| Record requests | Prepares the packet and tracks every date | HH-684 |
| Denials | Ties each one to the missing piece and sends the lesson back | HH-685 |
| Patient survey | Reads the approved company's results and never coaches | HH-686 |
| Complaints and incidents | Opens a private case with the right owner | HH-687 |
| Family's words | Keeps them as said, with someone who has to answer | HH-688 |
| Doctors asked too often | Groups questions for one doctor about one patient. Urgent ones go alone | HH-689 |
| Learning the rules | Explains the rule in the moment, and nobody has a secret file | HH-690 |
| The chart is down | Shows the last known schedule and safety facts with their age | HH-691 |
| The agency leaves | Gives everything back in a usable form and destroys our copy with proof | HH-692 |
| Before a referral | One fix for that office, and real openings | HH-693 |
| After the last visit | Stays open 31 days, and until money, record requests and results are settled | HH-694 |

## How it gets tested

| What | The made-up agency has |
|---|---|
| Each assessment point and visit type | At least 30 of each |
| Each kind of skilled need | At least 30 of each, and 32 cases that fit nothing |
| Returns | Every day from 55 to 61 |
| Mistakes | 400 patients with one to three each, 776 in all, 24 kinds |
| Patients who only look wrong | 333 patients, 13 kinds |
| Where it's stuck | Four branches, and the true story of each in answer-key/branch-truth.csv |
| People not expected to improve | 286 |

Every date rule runs twice, the day before the limit and the day after it. The rule version comes from the date of the event and never from today.

## Still open

- The four voices, needs list, skilled need and where it's stuck have boards now, RF02, CN01, CN02 and BD04. The voices on RF02 are four people, and the four on this page replace them. CN03 compares function with the plan's own goal. The comparison with what Medicare expects still has to be drawn (DSG-08 to DSG-11, DSG-20).
- Medicare's published numbers for expected function have to be loaded before anyone but Ruth can be compared.
- The rules behind these visits and needs were read again on 2026-12-25 and are in registers/RULES.csv. Where that register is more exact than registers/VISIT-TYPES.csv or registers/SKILLED-NEEDS.csv, build from RULES. The exact words still get copied in and approved, and state rules haven't been read.
- What counts as a major change belongs to each agency's own policy. agency/policies.csv has a made-up one.
- State rules for overseeing practical nurses and assistants (HH-657) need the first states named (O05).

## Requirements that live here

HH-651 to HH-694. Added on 2026-12-25: HH-724. Full text, tests and status are in registers/REQUIREMENTS.csv.
