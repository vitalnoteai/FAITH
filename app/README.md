# FAITH app

Steps 1 and 2 of 12: the base and the rule library. Made-up patients only.

## What works

- Sign-in, My day, Morning handoff, Patients, the chart, the timeline, New today and the log, built from the designs with their logo, colors, type and icons.
- A gauge opens the patients behind it (HH-724).
- Sign in as Cody or any of the 134 made-up staff. Cody can work as anyone.
- The whole made-up agency is loaded: 1,000 patients and 132,346 records.
- Cody sets the day. FAITH sees only what the agency knew by then.
- Each job sees only its own patients and records, and the database enforces it. Money is taken out before a page is sent.
- Every read, change and refusal is logged, and the log can't be rewritten.
- AI use is counted before each call. It tells Cody at 75 dollars in a month and stops at 90. Step 1 uses no AI.
- Each agency has its own database, passwords and keys, from the same code.

### The rule library (step 2)

- 125 rules are kept as data in `faith/rules/`: time limits, visit types, skilled needs, chart sections and payer rules. Each has a start date, an end date and where it came from. Adding a version never erases the old one, so a date in May is judged by May's rule.
- Plain code in `faith/engine/` works out every date for every patient and says which rule it used and what it counted from. No AI runs.
- A chart shows what's late, what's due soon and what needs a person to decide. A clinician can settle a close call there, change it later, and see who decided.
- A question about how the agency works, such as where wound photos are kept, shows once on the home screen with how many patients wait on it.
- Each skilled need is found from the orders and the notes, with the words behind it. When nobody who can meet a need is ordered, the chart says so.
- Saving something reworks only that patient, in about 0.03 seconds. A record that can't be read stops that one patient's dates, and their chart says so in red.
- Governing sources (AD07), the lock screen, proving it's you, choosing a workspace, your profile and session recovery are built from the designs.

## Start it

It needs Python 3.13 and PostgreSQL 16.

```
cd app
pip install -r requirements.txt
export FAITH_ADMIN="host=127.0.0.1 user=ADMIN password=... dbname=postgres"
python3 -m faith.cli create marlow "Marlow Home Health (made up)" ../data/made-up-agency
FAITH_AGENCY=marlow FAITH_HTTP=1 python3 -m faith.serve
```

Open http://127.0.0.1:8080. The sign-ins are in ~/.faith/marlow.json on your computer and never in this repository. FAITH_HTTP=1 is only for your own computer. Leave it off anywhere else, so sign-in needs a secure connection.

## Tests

```
python3 tests/run.py                       every test, four groups at a time
python3 tests/run.py test_step2_windows.py one file
```

It makes its own copies of the made-up agency and removes them when it ends. The test that keeps two agencies apart also needs one called test_b, built from a copy of data/made-up-agency/build with a different seed in agency.py.

199 of 199 passed on December 26, 2026, in about three minutes.

| Step | Done when | Result |
|---|---|---|
| 1 | Two agencies run from one codebase and neither can reach the other | Passed |
| 1 | Set the clock to June 15, 2026 and nothing later shows | Passed, and on three other days |
| 1 | The answer key can't be read by any part of FAITH | Passed |
| 1 | AI cost tells and stops at the right call | Passed, and with 12 calls at once |
| 1 | The same tests on a second kind of host (HH-720) | **Not run.** Docker isn't running here, so the package file isn't tested either |
| 2 | Every window comes out right on both sides of its limit, for all 1,000 patients, with no AI running | Passed. A second count, written apart from the first, agrees on about 13,500 dates |

`tests/test_every_button.py` signs in as each kind of job, opens every page they can reach and presses everything on it.

## Scored against the answer key

`python3 scorer/score.py flags AGENCY` is the only code that opens the key, and it isn't part of FAITH. Every run is kept in `scorer/results.csv`, the first one included.

- Dates: all 289 planted mistakes were caught on the first run, and all 104 cases that only look wrong stayed quiet. It also raised 29 the key doesn't have. 27 are first visits past 48 hours by the clock, where the key counts whole days. Two are second recertifications with no record (MU-0666 and MU-0750). They were left in because the records support them.
- Skilled needs: the first run missed 8 of 286 needs for watching a patient. One word rule was added and the third run missed none of any kind. It also finds 268 the key doesn't list, mostly with both an order and a note behind them. For 820 of 1,000 patients the whole list matches the key.

## Known limits

- No qualified person has approved any rule's reading yet. The screen says so on each one.
- Business days skip weekends and not federal holidays, so a date can come out a day early and never late. State rules aren't in.
- On June 16, 278 patients on service wait on one answer, how often someone must check on an assistant's work, because state law and the agency's policy set it and neither is on file.
- 18 hip patients have nursing work in their plan and only therapy ordered. FAITH says nobody is ordered for it. That may be a flaw in the made-up data.
- Alerts aren't sent yet, passkeys aren't built, and sign-in uses a password.
- The 35 shared records exist as tables. The steps that own them fill them in.
- Today's schedule shows that morning, with no visit times, because the made-up data doesn't say when a visit was booked or for what hour. There's no schedule for later days yet.
- Record request results show from the due date, because the data has no answer date.
- Who sees what is a first draft from registers/WORKSPACES.csv, in faith/access.py.
- Nine made-up patients have a first visit logged hours before their referral. That's a flaw in the made-up data.
- The screens follow designs 1.1 (phone and tablet) and 1.3 (desktop), and nobody has signed them off yet. Buttons in the designs for later steps are left out until they work.
