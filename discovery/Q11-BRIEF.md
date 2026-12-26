# Question 11 brief · What FAITH may do outside itself

Status: answered 2026-12-23. You agreed with the principles and widened them a great deal. Two parts of the recommendation changed: FAITH can send a claim once a person has authorized it, and routine schedule changes inside approved limits can run by themselves. Logged as Q11-A and D30 to D43. specs/12 and specs/13 hold the result. The text below is kept as it was asked.

## The decision

When FAITH is ready to do something outside itself, who has to say yes?

Outside means changing another system, such as the chart or the schedule. It also means reaching someone, such as a doctor's office, a patient or a payer, or speaking for a person.

## Why it comes next

Every part of the product ends in someone doing something. FAITH can already watch, guide and move its own findings along the route an agency set up. Everything past that has been open since the handoff. How deep the connections go, what the pilot can do and what counts as a medical device all depend on it.

## An example

Friday at 3 pm, FAITH has three fixes ready:

1. A doctor's office hasn't signed an order. The reminder is written.
2. Two visits should trade places so a new patient is seen in time.
3. A visit note says left leg. The wound is on the right.

## What the rules already say

- Every chart entry has to be reviewed and approved by the person who wrote it (S48). That's now HH-142, whatever you decide here.
- The agency answers for every Medicare claim sent in its name, including by an agent (S129).
- Some states treat software that assigns work as an employment decision (S25).
- Software that acts on urgent clinical decisions is likely a medical device (S90).
- What FAITH can write into Homecare Homebase depends on its partner program (S40).

## What your earlier work already says

- Each kind of action needs its own permission (F10, HH-029), and a demonstration never grants one (F11, HH-030).
- Edition 4 allows one separately approved, low-risk effect, such as creating a review task. It leaves signatures, judgments, attestations, billing decisions and unusual overrides to people (Ed4-WF09).
- Edition 4 also covers how to send an action once and prove it landed (Ed4-P04, Ed4-P09).
- Version 0.4 starts read-only. Question 3 calls for work in both directions.

## Recommendation

**Work the way a paramedic works under protocols.** Some things are done on a standing order. Some need a call to medical control. Some are out of scope no matter who's on the phone.

| | What it covers | Friday's example |
|---|---|---|
| Standing order | One exact action, low risk and easy to undo, that the agency signed for ahead of time. It has limits, an off switch and a record | The signature reminder goes out |
| Call first | Anything else outside FAITH. The person who owns it sees exactly what will change and says yes | The visit swap waits for the scheduler |
| Out of scope | Signing, attesting, clinical judgment, and sending a claim without a person | The note goes back to the nurse who wrote it |

Inside itself, FAITH stays free to watch, compare, draft and move its own findings along their route.

It can start with no standing orders at all. An agency adds one when it trusts one. An agency can always be stricter, and never looser than the law.

**Why.** If people have to approve everything, they stop reading. Clinicians override most drug ordering warnings, including critical ones, and it gets worse as the number grows (S130). If nobody has to approve, a wrong note or message is out before anyone sees it.

**What it costs.** Someone has to write each standing order, own it and review it. A bad one can repeat a mistake many times, so each one needs a limit and has to stop itself when errors climb (RSK-32).

## Alternatives

| Option | Why someone would choose it | What it costs |
|---|---|---|
| FAITH never touches anything outside itself | Fastest to launch and easiest to trust. No write access to negotiate | People retype every fix. It gives up most of the two-way work from Question 3 |
| A person approves every action, every time | The simplest rule to explain. Nothing leaves unseen | By the hundredth tap, nobody is reading (ASM-25, RSK-31) |
| FAITH acts first and people review afterward | The least work and the fastest | Mistakes are out before anyone looks. It can't cover chart entries, and the agency still answers for every claim |

## What each answer changes

- **Recommended.** HH-211 and PRP-10 are settled. FAITH needs a library of standing orders, an approval view, limits, an off switch and a record of every action. Connections can start read-only and deepen.
- **Never outside.** Connections stay read-only. HH-005 narrows, and FAITH proves a fix by watching the other system change.
- **Every time.** The approval view becomes one of the busiest screens in the product and has to be tested for people who stop reading.
- **Act first.** Medical device review, insurance and contracts all get heavier. The rule on chart entries still blocks part of it.

## Where it reaches in the product

- **Permission ladder** in specs/06.
- **Displays.** What a person sees before saying yes.
- **Connections.** Read or write, for each source (O21).
- **Protected history.** Who approved what, and under which standing order.
- **Pilot.** What FAITH can do on the first day (O18).
- **State law** on software that assigns work (O25).

## What it opens next

- Which actions could be on standing order first.
- Who at an agency can sign one.
- What proves an action landed (O04).
