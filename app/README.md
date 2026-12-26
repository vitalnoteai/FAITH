# FAITH app

Step 1 of 12, the base. Made-up patients only.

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

28 of 28 passed on December 25, 2026. They need two agencies made only for testing, test_a and test_b. Build test_b from a copy of data/made-up-agency/build with a different seed in agency.py.

```
python3 -m pytest tests
```

| Done when | Result |
|---|---|
| Two agencies run from one codebase and neither can reach the other | Passed |
| Set the clock to June 15, 2026 and nothing later shows | Passed, and on three other days |
| The answer key can't be read by any part of FAITH | Passed |
| AI cost tells and stops at the right call | Passed, and with 12 calls at once |
| The same tests on a second kind of host (HH-720) | **Not run.** Docker isn't running here, so the package file isn't tested either |

## Known limits

- The 35 shared records exist as tables. The steps that own them fill them in.
- Today's schedule shows that morning, with no visit times, because the made-up data doesn't say when a visit was booked or for what hour. There's no schedule for later days yet.
- Record request results show from the due date, because the data has no answer date.
- Who sees what is a first draft from registers/WORKSPACES.csv, in faith/access.py.
- Nine made-up patients have a first visit logged hours before their referral. That's a flaw in the made-up data.
- The screens follow designs 1.1 (phone and tablet) and 1.3 (desktop), and nobody has signed them off yet. Buttons in the designs for later steps are left out until they work.
