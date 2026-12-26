# The made-up home health agency

Nobody in here is real. Every patient, clinician, doctor, office, company, phone number and dollar was invented for FAITH, and every record says so in its made_up field. No employer's record, form or screen went into it. The state is called Marlow, and it doesn't exist.

It's a whole agency's worth of data, from the first referral on February 2, 2026 until the last episode is paid and closed: who was referred, who was seen, what was written, ordered, billed, paid and denied, who was on call, what the phones and fax machine did, and what Medicare sent back.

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

About 360 patients are on service on the busiest day, spread over four branches. Referrals run from February 2 to June 28, 2026. The last visits are in October, and money and follow-up run on after that.

## What's in each folder

| Folder | What it holds | May FAITH read it? |
|---|---|---|
| agency | Branches, 134 staff with licenses and training, payers and their rules, 25 referral offices, 60 practitioners, policies and vendor contracts | Yes |
| patients | One set of files for each branch: patients, documents, visits, what the clinician entered on each visit, assessments and orders | Yes |
| operations | Everything around the patients, from referrals and authorizations to claims, cash, payroll, on-call, faxes, messages, complaints and Medicare's reports | Yes |
| answer-key | What's really wrong, what only looks wrong, what ADAPT should have written and asked, and the truth about each branch and office | **Never.** Only the scorer opens it |
| exam | The form for cases written by people who didn't build FAITH. It's empty until they write them | Never. Used once for each release |
| build | The programs that make the agency and check it | No need |

FIELDS.csv lists every field in every file with its type, how often it's filled and one example. registers/MADE-UP-AGENCY.csv matches the files to FAITH's 59 kinds of source data.

## Reading it

- Files ending in jsonl have one record on each line. Files ending in csv open in any spreadsheet.
- known_at is the moment the agency would have had that record. To replay a day, leave out everything later. Records without known_at carry their own date, such as received_at, filed or synced_at.
- IDs join the files: MU- is a patient, EMP- staff, DOC- a practitioner, REF- an office, PAY- a payer, RFL- a referral. A visit is the patient's ID and V and a number.
- Phone numbers use 555-01 numbers, which are set aside for fiction.
- MU-0001 is the patient in specs/21.

## Making it again

```
python3 -I build/generate.py some-empty-folder
python3 -I build/verify.py some-empty-folder
```

It needs Python 3 and nothing else. The same program always makes the same agency, and SHA256SUMS has the checksum of every file. verify.py was written apart from the generator. It works out all 24 kinds of planted mistake again from the records alone and compares them with the key, both ways.

## What it isn't

- Payment amounts are invented. They tie out from claim to payment to bank to ledger, and they don't follow Medicare's rates.
- Expected function is empty for everyone but MU-0001 until Medicare's published numbers are loaded.
- The assessments hold the ten function items and the timing. The other OASIS items aren't filled.
- Claims and payments say what an 837 and an 835 would say. They aren't in those file formats.
- The notes come from a few hundred phrases put together many ways. Real notes are messier.
- No outside clinician has judged how real it reads.
