# The outside exam

Empty on purpose. These cases have to come from nurses, therapists, coders and billers who didn't build FAITH, at least 100 of them (HH-714). If the same people write the rules and the test, FAITH only proves it agrees with itself.

## Rules for writers

- Invent the patient. Don't start from a real chart, and don't change the name on one. A memory close enough for someone to recognize the person counts as real.
- No form, screen or question copied from an employer or a chart company.
- Write the answer before anyone runs FAITH on the case, and send it separately.
- Write some with nothing wrong. About 6 in 10 is right, and some of those should look wrong at first.
- Don't talk with the builders about a case until the release is scored.

## The form

case-form.csv has the columns. One row is one case.

| Column | What goes in it |
|---|---|
| case_id | EXAM- and a number |
| written_by_license | RN, PT, OT, ST, coder or biller. No name |
| patient_story | Age, reason for home health, home, helper, payer |
| records | The packet, orders, notes and scores FAITH would get, each with its date |
| as_of | The day FAITH looks |
| visit_type_or_stage | From registers/VISIT-TYPES.csv, or referral, claim or discharge |
| is_something_wrong | Yes or no |
| what_is_wrong | One sentence, or blank |
| who_can_settle_it | One job |
| what_closes_it | One line |
| would_missing_it_be_unsafe | Yes or no, and why |

## Using it

Once for each release. A person looks at every unsafe miss. After a case has been used and talked about, it moves to practice and a new one takes its place.
