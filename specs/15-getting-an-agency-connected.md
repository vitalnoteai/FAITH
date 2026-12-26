# 15. Getting an agency connected, and keeping it that way

Living draft, checkpoint 0023. Covers the agency's side of F03, F11 and F12. It comes from Question 13. How connections work inside is specs/06.

## Settled

- An agency can lay out the technology it uses and see, for each system, what can connect, what's allowed, what's healthy, what's missing, what it costs and what it would add (D73, HH-448).
- The first live connection is the richest source that agency is already allowed to use (D74, HH-213).
- Uploading by hand stays for five uses and is never a permanent daily job (D74, HH-451).
- New connections add to what FAITH can do without rebuilding anything the agency already has (D73, HH-452).
- An agency that changes charts keeps its FAITH history, workflows, knowledge, evaluations and twins, as far as they can be moved and are authorized (D78, HH-466).
- Wes can enter his own organization's systems and see exactly what a live pilot would take (D80, HH-471).

## Where to start at an agency

It's like walking into a scene. You don't wait for the monitor you wish you had. You take the best information that's already there, and you know what it can't tell you.

| Source, richest first | What it gives | What to know before counting on it |
|---|---|---|
| A live connection the agency already has, or can turn on | Nearly everything, both ways, once a device syncs | It takes the vendor's yes. Terms may bar competing products |
| Its own copy of the chart database | Nearly the whole chart, hours behind, read only | Whether the notes are in it, and whether the contract lets FAITH read it |
| A data warehouse it already built | Whatever somebody cared about enough to load | What got left out, and who still maintains it |
| Files that send themselves | Schedule, visits, assessments, claims and payments, a day behind | Someone has to set up the timetable once |
| Its clearinghouse, Medicare and payers | Money and coverage, and hospital notices from the networks | It never sees inside a visit |
| Documents and fax | Anything on paper | A person checks whatever's unclear |

Two agencies on the same chart can start in different places, because one has a database copy and the other doesn't. FAITH picks from what's really there and says why (HH-213).

**What that means on paper.** I worked out what each of the 107 capabilities could do under six conditions (registers/DATA-DEPENDENCY.csv). The delays are my planning numbers, and nothing has been run.

| Condition | Full strength | Running on less |
|---|---|---|
| Everything connected | 107 | 0 |
| Limited access: files, payers and public data | 35 | 72 |
| Everything connected, and field work arrives two days late | 57 | 50 |
| A copy of the chart's database, a few hours behind | 72 | 35 |
| A direct chart connection | 88 | 19 |
| A week when things go wrong | 41 | 66 |

Read the second row carefully. Most of the 35 are FAITH running itself: rules, permissions, records and reports. The ones closest to the patient weaken first. The database copy is worth a lot, because it moves 37 capabilities to full strength without any vendor letting FAITH write anything. The medicine list stays short even with a direct connection, because a new fill only shows when somebody asks the pharmacy network again (DEP43). Six of the nineteen that still run on less with a direct connection belong to FAITH Communications. They lean on supply and pharmacy records, and on chart facts that are an hour old. On limited access only two of the sixteen communication capabilities hold full strength, because the rest read the chart (Q16-A).

## Uploading by hand

You named five uses: history, setup, checking, exceptions and places with little infrastructure. Anywhere else, an upload somebody has to repeat gets three things the day it starts: an end date, the route that replaces it and the name of whoever is chasing that route. When the date passes, it shows as overdue where both the agency and Vitalnote can see it (HH-451, WM-89).

My first plan for a pilot had someone making files every day. That's off the table as a lasting answer.

## The connection screen

One page holds the agency's whole setup. For each system it shows fifteen things (D73):

| About the connection | About what it does | About what to do next |
|---|---|---|
| Vendor connections available | Workflows it supports | What's needed to set it up |
| Information the agency can already reach | Reading and writing, separately | License and running costs |
| Permissions still needed | How fresh the information is | Other ways to get the same thing |
| Whether it's healthy | What's missing | What it would add |
| Risks from what's missing | | What it could be worth, in care and money |
| | | What to do first, and why |

**Every capability shows one of five states,** with the reason and what would change it (HH-450): fully supported, partly supported, degraded, unavailable or waiting for authorization. specs/04 explains how FAITH works that out.

**Setting it up shouldn't take a computer person.** FAITH asks what the agency uses, checks the answer against its vendor bills and sign-in list, and marks anything it doesn't recognize as unknown. The test is an administrator at a twelve-person agency doing it with nobody from Vitalnote in the room (HH-448).

**Advice about what to buy next can't follow our money.** If Vitalnote earns from setting up a connection, the part of FAITH that ranks connections never sees that number, and the screen says so when it's true. That's my proposal, and it needs your yes (PRP-13, HH-214).

## Going live, one step at a time

registers/ACTIVATION.csv has 49 steps in seven stages. Eleven need your written OK, starting with naming the agency.

| Stage | What gets settled |
|---|---|
| 1. Know the place | Every system, every contract, the first source, and what each capability will be on day one |
| 2. Get the papers | Your OK, the agency's agreement, letters to vendors, enrollments, licenses, insurance and notices |
| 3. Make it safe | FAITH's own accounts, a security review for each connection, restricted records and a practiced plan for a leaked key |
| 4. Prove it | A week of counts, fifty records checked by hand, the real delay, the blind spots, and a silent run |
| 5. Ready the people | Owners, backups, who really answers at night, the manual way practiced, and staff who can say back what changes |
| 6. Turn it on | Both keys, one ability at one branch, an end date for hand uploads and a stop anyone can use |
| 7. Change or leave | A chart switch with nothing lost, and a clean goodbye |

**The patient line has four steps of its own** (ACV-37 to ACV-40). Find out what the chart already texts to patients, and pick one sender. Register the agency's number with the phone companies, and sign an agreement with the company that carries the texts. Approve each kind of text, word for word. Name somebody to take replies for every hour that texts go out.

**FAITH Communications adds nine** (ACV-41 to ACV-49). Write down every way in, personal phones included, and call each number to check. Put the agency's own name on its phone account. Get telecom counsel's answer. Tell staff and patients in writing what FAITH keeps about calls and messages, and that it doesn't listen to calls. Agree on the list for nights when nobody answers. Approve the emergency words in every language the agency serves. Look up dispatch's direct number for each patient. Pass three surprise test calls at bad hours. Then spend a day with the phones off, using the printed list, so the first real outage isn't the practice run.

## Changing charts without starting over

Agencies change charts, get bought and split up. When that happens, FAITH keeps its own number for every person, visit, order and claim, and hangs the old number and the new one beside it (HH-423).

1. Read the old contract's exit terms before anyone gives notice.
2. Bring the full history over while the old system still answers.
3. Run both side by side and recount.
4. Move open work last, one piece at a time, each with a person who says yes.
5. Mark every trend line with the day the switch happened, so nobody mistakes a new form for a better outcome.
6. Keep what may be kept, and destroy what has to be.

HIPAA keeps a vendor from cutting an agency off from its own records, even over a bill (S212). It doesn't say how fast or in what form. In the one Homecare Homebase contract I could read, the agency got a full copy at the end (S206). Each agency's own contract has to be read, by counsel.

## What Wes can work out for his own organization

He describes what he has: the chart, the clearinghouse, payroll, the hospitals that send patients, the contracts he can find. FAITH gives back, for each system, the ways in, the permission each one needs, what it would cost as a range until someone quotes it, who has to do what, and which capabilities would be at full strength on the first day. Anything FAITH doesn't know says unknown, with the name of whoever would (HH-471).

He shouldn't need to enter a patient, a password or anything confidential to get that answer.

## Open

- Whether going live waits for an independent reviewer at an owner-run agency (O43).
- Who gets an urgent finding during the silent run (O33), and who helps a small agency cover its nights (O16). You settled that anything needing somebody qualified stays off until someone is there (D106).
- What Vitalnote charges for a connection, and who pays when only one customer needs it (O16, O55).
- What stays in FAITH after an agency leaves for good (O37).
- When a specific agency becomes the next decision (O18, O21).

## Next to add

- The setup questions themselves, tested on five made-up agencies.
- A plain letter an agency can send its vendor. Counsel reads it first.

## Requirements that live here

HH-213, HH-448, HH-451, HH-452, HH-466, HH-471. Full text, tests and status are in registers/REQUIREMENTS.csv.
