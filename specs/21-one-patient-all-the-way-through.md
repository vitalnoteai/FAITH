# 21. One patient, all the way through

Living draft, checkpoint 0023. Covers F01, F03, F08, F10 and F12. This is the walk-through from Cody's document of 2026-12-24, pages 40 to 45, kept here as the first thing to build. It is taken from the document and adds nothing to it. Ruth is made up, and so are her numbers. Nothing here is built, and engineering isn't authorized.

## Settled

- One made-up patient goes all the way through first, from before the referral to the action a manager takes. Then the whole made-up agency. That is Rule 7 as Cody confirmed it in answer 1 (D118).
- The span is Cody's: "From before the refferal all the way until successful discharge and episode" (your document, page 40) (D137).
- Every step runs the same comparison of four voices: "what the documentation says vs what the order is vs what the clinicians says it is vs what the digital twins say it should be" (your document, page 6) (D128).
- The clinician always decides what's true about the patient. FAITH never diagnoses, never decides how urgent something is and never recommends a number of visits.
- Ruth's page stays open to day 79, because an episode isn't called successful until 31 days after discharge.

## Who Ruth is

She's 78, lives with her husband, has traditional Medicare, and is going home after a hip fracture repair. The document calls her the first patient the product should be built around. The nurse on the first visit is Dana.

## The walk-through

| When | What happens | Part and screen | Who decides | What SHP would show |
|---|---|---|---|---|
| Two weeks before she falls | Business development visits the hospital's case managers with one thing to bring up: packets from this unit often arrive with an old clinic note in place of the hospital doctor's note. They leave a one-page list of what home health needs. FAITH holds only the relationship: who was seen, what was asked for, what was promised, and how last month's patients did. It also shows what the agency can really take that week. Nursing has room, and therapy is tight in the north branch. | Business development, Referral partners | Business development and the clinical lead | Past results for this referral source, if the agency's chart sends them |
| She falls and has surgery | Nothing. Until a referral arrives, FAITH knows nothing about her and doesn't go looking. | None | Nobody | Not stated in the document |
| The referral | The case manager asks, "Can you start her Tuesday?" The screen shows a nurse open Tuesday and the first therapy opening on Thursday, so the promise is a nurse Tuesday and therapy Thursday, and it's written down. The packet arrives and the four voices are laid side by side. Three items open. | Intake, Referral desk | The intake nurse, the hospital and the doctor who'll follow her | Nothing yet. It has no assessment to check |
| Day 1 | Dana opens the brief: hip repair, incision to look at, blood thinner to confirm, one question left from intake about stairs. Dana does the assessment and enters it during the visit. ADAPT fills the sections and two come back as questions. Dana answers both and then enters the function scores, which add up to 34 of 60. Only then does the Medicare twin show what Medicare's published formula expects for someone like Ruth at discharge: 45.2. Dana reviews each section and signs, and the note goes to the chart. Billing sees that the notice to Medicare is due by day 6. The care manager sees that Ruth started on time. | ADAPT, Visit | Dana | Checks on the finished assessment. In some chart software those can appear before it's sent. In others, Dana may already have left the house |
| Days 3 to 9 | The therapist finds Ruth can't manage the porch step and writes it. The aide helps her with toileting by hand on every visit. ADAPT gives each of them only their own sections. The plan of care is signed on day 8, and that item closes. | ADAPT and Orders | Each clinician, and the doctor who signs | Not stated in the document |
| Day 12 | Ruth's calf is swollen and sore. The nurse there enters what's seen and calls the surgeon from the home. FAITH had the call summary ready and drafted the surgeon's new order for a same-day scan, for the nurse to confirm and sign. It passed the nurse's message to the therapist, who held the next visit, and it kept the item open until the result was in the chart. The scan was clear. | ADAPT, Orders and Communications | The nurse and the surgeon | A hospital risk level, based on the last assessment |
| Day 21 | The voices disagree about toileting. The nurse sees it before leaving, asks Ruth to show how she does it, and finds she manages in the morning and needs help at night. The note says that, and the aide plan changes to evening visits after the doctor agrees. Her function is now 41, about four points short of what's expected. The care manager gets one line and calls the therapist. They decide she needs more visits, and why, and ask for the order. | Tracking, My patients | The nurse, the therapist, the care manager and the doctor | Scores from the start assessment. The next full one is weeks away, so this gap wouldn't show there |
| Day 30 | The first 30-day claim is ready except for one thing: the order for the extra visits isn't signed. Claims names it, the office gets one reminder, and it's signed that afternoon. A biller authorizes the claim and FAITH may send it. If Ruth had a Medicare Advantage plan, the payer twin would have started asking for more visits on day 16, when four approved ones were left. | Reimbursement, Claims | The biller | Not stated in the document |
| Day 48 | Ruth gets Medicare's written notice at least two days before care ends. At the last visit the therapist enters the final function scores, which add up to 49. Then FAITH shows the comparison: 49 against 45.2 expected. The summary goes to her doctor within 5 business days, and Ruth gets a page a clinician approved. | ADAPT and Medicare comparison | The therapist | Ruth's result, and the agency's average next to other agencies |
| Days 49 to 79 | The episode isn't over. The 31 days, the final claim, any Medicare record request, the patient survey and Medicare's official result each stay open with their own way to close. | Tracking, Claims and Medicare | The care manager and billing | It wouldn't show that the referral was wrong, the calf, the night-time help or the late order |

## The four voices at the referral

| Voice | What it says |
|---|---|
| Documentation | The hospital's discharge note describes an incision with a little drainage and a new blood thinner. The office visit note attached is from 40 days ago and is about blood pressure. |
| Order | Physical therapy, 2 times a week. Nothing else. |
| Clinician | The intake nurse reads it and thinks nursing may be needed, but hasn't seen her. |
| Twins | The office visit isn't about the hip, so it doesn't support this referral. The hospital stay may. The blood thinner isn't on the order's medication list. |

The hospital is asked for the note from the doctor who cared for her there. The doctor who'll follow her gets one question that doesn't lead: "The order asks for physical therapy. The discharge note describes an incision with drainage and a new blood thinner. What services do you want ordered, if any others?" The medication question goes to an intake nurse the same hour, because it's a safety question. The doctor adds nursing, and the hospital sends the right note.

## The four voices on day 21

| Voice | What it says |
|---|---|
| Documentation | The aide has helped by hand on six visits in a row |
| Order | Aide twice a week for bathing and toileting |
| Clinician | Today's nurse writes that Ruth is safe with no help |
| Twins | Medicare scores what's usual, not her best day. These two can't both describe her usual. |

The care manager's line reads: "Ruth is behind where she should be, mostly walking. Therapy has 3 visits left on the order."

## What stays open after the last visit

| Still open | What FAITH does | Closes when |
|---|---|---|
| The 31 days | Shows a nurse's follow-up call on the list if the agency's policy has one, and records a hospital stay if the agency learns of it | Day 79, or later if Medicare's report shows something the agency didn't know |
| Final claim | Checks the last orders and notes are signed | Paid correctly, or a denial is settled |
| Medicare record request | Has the packet ready from the record | Answered, or the time to ask has passed |
| Patient survey | Nothing to Ruth. The approved company chooses who is surveyed | Results arrive for the agency as a whole |
| Medicare's official result | Waits for it and compares | It's in, and any difference is explained |

Ruth counts as met on Medicare's discharge function measure, because 49 is at or above 45.2. FAITH works that out from the published formula the same day. If Medicare's own report later differs, the official one stands and FAITH's formula gets checked.

When her page closes, FAITH writes up to three lessons from the record, and a person approves each one. The care manager sees that night-time help was found on day 21 and could have been asked about on day 1, so "Who helps at night?" is suggested for the start-of-care visit after a hip repair.

## If the scan hadn't been clear

Say Ruth is admitted on day 12 and comes home on day 17. FAITH shows the choices and the rule behind each, and a person confirms every one.

| Day | What's needed | What FAITH does |
|---|---|---|
| 12 | It isn't a transfer until she's admitted as an inpatient for 24 hours or more. Observation doesn't count, however long it lasts. | Tells the team, holds visits once the care manager confirms, and tracks her status |
| 13 to 14 | Transfer record within 2 days, transfer summary within 2 business days | Prepares both from the record. She's expected back, so she isn't discharged |
| 17 to 19 | Resumption visit within 2 days of getting home, with new orders | Opens the clock the moment the agency learns she's home, and puts the old and new medication lists side by side |
| After | The plan fits who she is now | Starts a new function comparison from the resumption scores. Recertification is still days 56 to 60 from her original start |

## What leadership sees from Ruth

Leadership doesn't get a story about Ruth. The Today screen shows what she has in common with others, and whether last month's fix worked. One of its lines: "Therapy starts run two days behind nursing in the north branch. The clinical lead has it."

## Where Ruth sits in the order of work

1. Ruth, all the way through, from before the referral to 31 days after discharge.
2. The whole made-up agency of about 1,000 patients, with mistakes planted in it and the right answers kept in a separate file.
3. An exam on cases written by people who didn't build FAITH.
4. Launch on the made-up agency, described as tested on made-up patients and as nothing more.
5. A signed contract. The health privacy agreements go in place and that agency gets its own setup.
6. That agency's first 10 patients at one branch. Before they start, Ruth runs all the way through on the new setup as a last test, and then she's cleared out.

## What Ruth can't show

She's one made-up patient. She can show that rules are applied with their dates, that nothing is filled in that wasn't entered, that a yes is asked for when it should be, and that every part hands off to the next. She can't show that real patients do better, that a real clinician saves time, or that FAITH beats SHP. Those wait for the first contract (OD-35, OD-48).

## Still open

- The Medicare rules behind each step were read from the sources the document lists on pages 69 to 71, and several are older editions. Each has to be read again at the source before it's built.
- Which parts of this the earlier specs already describe is mapped in discovery/NOTE-3-IMPACT.md. Specs 00 to 20 weren't rewritten.
- Requirements and tests for every step are in specs/22 to 25 (HH-625 to HH-722). Her records are MU-0001 in data/made-up-agency, and the whole agency around her is there too. She's one test of the product and not the product (D146).
