# CAP-93 When nobody answers

First draft, checkpoint 0018. This is row CAP-93 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

When the people who should help can't be reached, keeps using every step the agency agreed to, faster and wider as time runs out, and never one it didn't agree to.

**Carries** HH-223, HH-226, HH-227, HH-536 to HH-538, HH-588 to HH-590. **Also serves** HH-076, HH-186, HH-385, HH-499, HH-500, HH-507, HH-508.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Coverage, on-call and contact lists (DAT-33) | Needs outside confirmation | Often on paper or in one person's head. |
| Coverage: who can really answer right now, and the last test that proved it (DAT-59) | Unavailable | Nobody keeps this today. A schedule says who should answer. FAITH would keep the test calls and what came of them. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Patient registration: name, birth date, phones, address, language and contacts (DAT-54) | Needs outside confirmation | Every chart has to hold it, because nobody gets admitted without it. A standard admission message or patient record carries it where a live connection is allowed. The referral packet has an earlier copy, often with whatever number the hospital had. |
| What staff, patients and families report to FAITH (DAT-35) | Unavailable | Doesn't exist until people use FAITH. |
| Ambulance runs and lift assists (DAT-52) | Needs outside confirmation | A national format exists. When a crew helps someone up and leaves, the chart never hears about it unless the patient or family says so. |

**3. Integrations.** Phones and texts (INT-46, INT-47), the nurse line (INT-72), dispatch numbers, pharmacies, and the people she named.

**4. Permissions.** Only what's on the agency's agreed list, for that kind of danger, until the date it gets looked at again.

**5. Data contracts.** Takes in the danger, the time left, the list and who's been tried. Gives out the next step, everyone who knows, and a record of every try.

**6. Processing logic**

1. Start from the latest useful start.
2. Work out each person's share of the time.
3. Go one at a time only if there'd still be time when every one of them failed.
4. Otherwise call them side by side.
5. The first to say what she'll do has it, and the rest are told by name.
6. Plan ahead for the eleven kinds of trouble you named and the fifteen more in the register.
7. After each miss, pick the step that can still do the most good.
8. Go louder and wider as time shrinks, inside the list.
9. Say plainly that nobody was reached, to everyone on the route.
10. Never do the clinical part.
11. In the morning, show what was tried and close the hole.

**7. Dependencies.** Has to exist first: Escalation and acceptance (CAP-31); Protections every agency inherits (CAP-69); Knowing who's really there to answer (CAP-91). Works alongside: Enough to do it all, and the last moment to act (CAP-18); Checking someone can take it (CAP-20); Finding out before asking (CAP-70); When it could be an emergency (CAP-92); Getting each message there (CAP-94). From outside: each agency's acceptance policy, escalation policy, organization chart, delegated authority, ownership and conflict of interest disclosures (DEP14); current coverage, on-call and contact lists at each agency (DEP35); a qualified person who answers, at every agency, every hour (DEP44); a written emergency protocol, approved by clinical leadership at Vitalnote and at each agency (DEP54). Build layer 9 of 10.

**8. Validation.** The same Saturday night at a hundred simulated agencies with different lists, holes and luck.

**9. Decision boundaries.** FAITH may: use every step on the list, in whatever order fits the time. FAITH never does this: add a step, give clinical advice, tell more people than she needs, or quit while an agreed step is left.

**10. Failure conditions.** The list is three years old. Four nurses each think another one has it. FAITH keeps calling and nobody can do a thing, because nothing was ever agreed to.

**11. User experience.** 9:52 p.m. Nobody has Mary yet. Tried Dana, Luis and the nurse line. Ringing now: the clinical manager and the doctor's covering partner. Still on the list: her daughter and the night pharmacy. She's due a dose at 11.

**12. Exceptions.** Three emergencies at once, a patient who says leave me alone, a family that says she's fine, a storm, and a person on the list who's part of the problem.

**13. Monitoring.** Escalations that failed (WM-127), and help that started after the latest useful start (WM-97).

**14. Security.** Every extra person told is one more who knows her business, so it goes wide only for danger.

**15. Auditability.** Each try, when, by what way, what came back, and why the next step got picked.

**16. Recovery.** Stand everyone down by name once somebody has her.

**17. Acceptance tests.** The tests for HH-223, HH-226, HH-227, HH-536 to HH-538, HH-588 to HH-590 in registers/REQUIREMENTS.csv, and this one: It's 9:40 on a Saturday, there's a second blood thinner, a dose at eleven and six steps on the list. Fail five. The sixth is under way before eleven, nobody unlicensed told her what to take, and the record says so in plain words.

## What it needs to see

| | |
|---|---|
| The least it can work with | On-call lists (DAT-33) |
| What full strength takes | What people tell FAITH (DAT-35); patient registration (DAT-54); proof of who can answer (DAT-59) |
| Other places to look | Anyone who knows where a person really is tonight. |
| How late is too late | Before the window closes, less what the next step takes. |
| How the information gets checked | The phone company's record beside FAITH's. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Patient registration a day old. |
| Late information | Degraded | Patient registration two days late. |
| A copy of the chart's database | Partly supported | Patient registration a few hours behind. |
| A direct chart connection | Partly supported | Patient registration about an hour behind. |
| Things go wrong | Degraded | Patient registration three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The agency's clinical leadership, in daylight. |
| What has to stay true | The list is signed and in date. |
| When a person steps in | Always, the moment one answers. |
| When it's cut back or stopped | It used a step nobody approved, or left one unused. |
| What happens to unfinished work | The record goes to the administrator with the steps that are left. |
| Who can change, take back or restore it | The agency's clinical leadership. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every order things can fail in. |
| A real agency | Who picks up on a real Saturday. |
| Access someone has to grant | The nurse line, and the practices' night numbers. |
| Independent validation | A review of every night it ran. |
| A licensed or qualified professional | A clinician and counsel on each line of the list. |

## Where it stands

- Open decisions: O33, O42, O58, O62. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: The nurse line, and the practices' night numbers.
- Actions it would carry out, none approved: ACT-74, ACT-75, ACT-76, ACT-77.
- Invention entries: INV-52, INV-58. Confidential.
- Earlier work it carries: Ed4-H02.
- Built, simulated or approved: no.
