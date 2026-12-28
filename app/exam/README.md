# The outside exam

For a separate rehearsal with a CSV and a companion event stream, see [synthetic practice](SYNTHETIC-PRACTICE.md). Only the independent exam described below can count toward a release.

These cases come from nurses, therapists, coders and billers who didn't build FAITH, at least 100 for each release (HH-714). The rules for writers and the columns are in data/made-up-agency/exam/README.md. This page says how to type the records, and how the exam is run.

## For writers

Open data/made-up-agency/exam/case-form.csv in any spreadsheet. One row is one case.

**The patient story** has to say how old the patient is and who pays: Medicare, Medicare Advantage or Medicaid. If two of them do, say which is second, like "Medicare, with Medicaid second".

**The records** go in one cell, one record to a line. Each line is a day, a bar, what it is, a bar and the words. A time beside the day is optional. Write the day like 2026-06-02, 6/2/2026 or June 2, 2026. With slashes the month comes first, so 02/06/2026 is February 6. A line that begins with a word belongs to the record above it, so keep bars and days off the front of those. To start a new line inside a cell press Alt and Enter, or Option and Enter on a Mac.

```
2026-06-01 | Referral | Heart failure. Skilled nursing and physical therapy. Home on 2026-06-01.
2026-06-01 | Hospital discharge summary | In hospital 2026-05-27 to 2026-06-01 for heart failure. Discharged home.
2026-06-01 | Visit note from the ordering office | She was seen in person on 2026-06-01 for heart failure. She needs skilled nursing at home.
2026-06-02 09:00 | Visit, RN, first visit | Blood pressure 132/74, pulse 78. Taught her to weigh herself each morning.
2026-06-02 | Plan of care | Skilled nursing 1 a week for 8 weeks. I50.9 Heart failure. Signed 2026-06-05.
2026-06-03 | Notice of admission | Sent
2026-06-09 | Missed visit, RN | She was at her heart doctor. The doctor was told.
```

| What it is | What FAITH reads in the words |
|---|---|
| Referral | Why home health, the services, and any of "home on", "start", "accepted" and "declined" with a day. "Not accepted yet" if nobody has decided |
| Visit note from the ordering office, or Face-to-face | The words, and the day the doctor saw the patient, like "Seen in person on 2026-05-28". If it gives none, it's the day of the line. A birth date or the next visit isn't taken for it |
| Hospital discharge summary, Hospital medicine list, Office medicine list, Office problem list, Home health referral order, Referral cover sheet, Patient instructions, Transfer summary, Notice that care is ending, Coordination note | The words as they are. A phone call is a Coordination note |
| Page, and its name | Any other page in the chart, like "Page, Face sheet" |
| Visit, and who made it | The note, and "not signed" if it wasn't. RN, LPN, PT, PTA, OT, COTA, ST, MSW or aide. RN 2 is a second nurse. Add first visit (or SOC), evaluation, reassessment, recertification, resumption (or ROC), PRN, aide supervision, discharge or discharge from one service when it's one of those. When a therapist's last visit isn't the end of all care, write "discharge from one service" |
| Missed visit, and whose | Why, and who was told. If somebody went and nobody was home, it's a missed visit |
| Planned visit, and whose | Nothing. It can be later than the day FAITH looks |
| Plan of care (or 485), Order, Recertification order, Resume care | How often each service comes, the diagnoses with their codes, the certification, and whether it was sent and signed |
| Notice of admission | "Sent 2026-06-03", and what Medicare said: accepted, rejected or no answer yet. "Not sent" if it wasn't. "Sent" alone means Medicare accepted it |
| Hospital stay | The first and last day, and why. "Still there" if it hasn't ended, and "observation" if it was only that. The day of the line is the day the agency found out, unless the words give another |
| Coverage check | "Active. No other agency and no hospice", "Not active", "Another agency has her open", "On hospice" or "Switched to Medicare Advantage" |
| Approval | "12 visits approved, 2026-06-02 to 2026-07-30", "Denied" or "Asked, no answer yet". It's one count for all services together |
| Claim | The first and last day, and "Sent 2026-07-02", "Not sent" or "On hold". If it came back, "Sent 2026-07-02. Denied 2026-07-20 for no signed order" |
| Discharge from care | Nothing. The line's day is the day care ended |

**How often** is a number of visits a week and a number of weeks: "Skilled nursing 1 a week for 8 weeks", "PT 2w4" or "SN daily for 5 days". FAITH can't use "every other week", "monthly", "1 to 2 a week" or "9 visits over 9 weeks", and it asks when it sees them.

**Sent and signed** need a whole day with its year: "Sent 2026-06-03. Signed 2026-06-05." or "Not sent" and "Not signed". Only the doctor's signature counts on an order. An order that says nothing about it was sent the day it was written, and wasn't signed.

**Codes** need their dots, like I50.9, with the diagnosis after each one.

**Function scores** go in the visit note, all ten or none, each 1 to 6 (01 to 06 is fine): `Function scores: eating 5, oral hygiene 5, toileting hygiene 4, roll left right 4, lying to sitting 3, sit to stand 3, chair transfer 3, toilet transfer 3, walk 10 feet 3, walk 50 feet 3.`

**Visit type or stage** is Referral, Claim or Discharge, or a kind of visit by its code or its name, like SOC or Routine nursing visit.

What you leave out counts as not done, the way it would in a chart. If a week has an ordered visit, put the visit in. Three things are taken as done unless you say otherwise, because they aren't about your patient: coverage was checked and is active, the assessment went to Medicare and was accepted, and everyone's license is current.

**FAITH says back what it took.** It takes a line only when it's sure what the line says. When it isn't, it sends the line back with a wording that works. For the rest, read what it says it heard for every line, and compare it with what you meant. If a day or something else that could matter wasn't used, it says "FAITH does nothing with" and your words. If that's part of the case, write it another way or tell the people running the exam.

## Running it

```
cd app
python3 -m exam check cases.csv            says what can't be read, and keeps nothing
python3 -m exam read cases.csv             says back how FAITH takes every line, so a wrong one can be caught before it counts
python3 -m exam take july-release cases.csv
python3 -m exam run july-release           FAITH works every case, and what it says is sealed. Run it again if it was cut short
python3 -m exam open july-release          the answers, beside what FAITH said
python3 -m exam finish july-release        the counts go in exam/results.csv
```

The founder can do all of it from the screen called The outside exam.

- Questions and answers are kept apart from the start. FAITH is only ever handed the questions.
- The answers don't open until FAITH's own are sealed, and after that the cases can't be run again. The same patient and records are turned away from any other exam, whatever number or name they come in with. A copy with its words changed isn't caught, so the writers' word still matters.
- What FAITH says is sealed only when its line is in results.csv. If the machine stops first, or the file can't be written, nobody has seen an answer, so the same command works the cases again. Opening and finishing work the same way: the line goes on file first, and doing it again never adds a second one.
- An answer can come after the case, by itself, until the answers are opened. Once it's in, it can't change.
- results.csv gets a line when FAITH's answers are sealed, another when the writers' are opened, and the last when the exam is finished. An exam that was opened and dropped still shows. The lines hold marks of the sealed files, so one that was changed afterward is caught. If results.csv can't be read, every page and command says which line is wrong, and nothing new goes on file until it's fixed. Saving it from Excel is fine.
- Code compares yes with no. A person says whether FAITH's line and the writer's sentence are the same problem. Until somebody does, a planted problem counts as missed and a flag on a clean case counts as false. Every line FAITH would show is judged by itself, and a chart it couldn't work out never counts as left alone.
- Left alone means FAITH said nothing at all. A case with nothing wrong that FAITH flagged is a false alarm, unless a person says every flag on it is true. Those are counted by themselves, as flag_was_true in results.csv, and are never called left alone.
- Every unsafe miss needs a person's own words before the exam can finish.
- The cases stay in FAITH's settings folder and never in this repository, which is public. Only counts go in results.csv.
- It counts for a release only with 100 cases, none of them practice, and between 5 and 7 in 10 with nothing wrong.

practice-cases.csv has six cases written by the people who built FAITH, to test this and to show a writer what one looks like. They prove nothing about FAITH.
