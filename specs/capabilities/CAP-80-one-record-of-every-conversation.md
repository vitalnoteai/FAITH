# CAP-80 One record of every conversation

First draft, checkpoint 0019. This is row CAP-80 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Keeps every text, call, message, fax and request in one record, tied to the patient, the visit, the people and the promise it led to, and follows each one until something is settled.

**Carries** HH-539 to HH-541, HH-595 to HH-598, HH-610, HH-616, HH-622, HH-623. **Also serves** HH-006, HH-125, HH-231, HH-324, HH-482, HH-505, HH-506, HH-529, HH-911.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Fax, phone and text delivery records (DAT-21) | Inferred | They show a send. They don't show that the right person read it. |
| Phone records: who called, when, how long, and what went unanswered (DAT-56) | Needs outside confirmation | Every phone system keeps a log. Which ones share it with other software, and how fast, is up to each company and its plan. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Staff messages in other tools, such as Teams or a messaging app (DAT-58) | Needs outside confirmation | Microsoft documents a way to read Teams messages once an administrator approves it. Other tools differ. Personal phones are out of reach, and should be. FAITH doesn't read these tools. It learns what it needs from the record (Q16-A). |

**3. Integrations.** Every way in and out an agency turns on (registers/COMM-CHANNELS.csv), through the connectors in specs/14. The clinical record, through the chart's own connection.

**4. Permissions.** People see only the conversations their job needs. FAITH keeps the facts of a call and never the sound of it (HH-623).

**5. Data contracts.** Takes in one event for each thing that happens to a message. Gives out a thread, the promises in it and where each one stands (REC-21, REC-22).

**6. Processing logic**

1. Give each thing that happens its own record: who, when, and how FAITH knows.
2. Tie it to the patient, the agency, the visit, the episode, the people, the partner, the thread, the workflow, the job, the permission, the deadline and the result.
3. Keep the original words beside anything FAITH worked out from them.
4. For a call between two people, keep only that it happened, and read what was said from the note in the chart.
5. Find the promises in it, who owes each one and who's waiting.
6. Move each one along eleven stages, only on evidence.
7. Look for the finished work in every connected system.
8. When a fact changes, find everyone who was told the old one.
9. Open it again if the trouble comes back.
10. Keep a message, an office fact, a chart entry and a signature as four kinds of record.

**7. Dependencies.** Has to exist first: Matching people and records (CAP-02); Evidence and protected history (CAP-03); Checking the evidence (CAP-04); Authority (CAP-28); Privacy, security and walls between customers (CAP-53). Works alongside: Finding and closing gaps (CAP-14); Escalation and acceptance (CAP-31); Getting each message there (CAP-94). From outside: each agency's phone company, for a record of its calls, its voicemail and a way to send calls somewhere else (DEP51); an administrator's yes, and labor counsel's, before FAITH reads any staff conversation (DEP53). Build layer 8 of 10.

**8. Validation.** A simulated month of mixed messages with an answer key. A reviewer picks 30 open items and checks all eight answers on each.

**9. Decision boundaries.** FAITH may: record, link, compare, and ask the one question that would settle something. FAITH never does this: turn a text into a note, an order or a signature, or call something done because somebody tapped ok.

**10. Failure conditions.** A call on a personal phone never makes it in. Two women named Mary Johnson share a thread. A thumbs up closes something nobody did.

**11. User experience.** Ask what happened with Mary's wound supplies and get one line. She asked Tuesday at 9:10, Luis took it at 9:40, it shipped Wednesday, and her daughter has it.

**12. Exceptions.** A protected concern, a complaint about the person asking, mail with the agency's lawyer, and a call that never got a note.

**13. Monitoring.** Promises kept on time (WM-126), things that should have been said and weren't (WM-123), and times someone had to say it twice (WM-138).

**14. Security.** One agency's conversations never touch another's, and every look is recorded.

**15. Auditability.** The original words, every link FAITH drew, who changed one, and each stage with its proof.

**16. Recovery.** Fix a wrong link, find who saw it that way, and check what got decided because of it.

**17. Acceptance tests.** The tests for HH-539 to HH-541, HH-595 to HH-598, HH-610, HH-616, HH-622, HH-623 in registers/REQUIREMENTS.csv, and this one: Follow one made-up wound order from the patient's text to the supplier, the nurse, the doctor and the claim. It's one story in one place, and each of the eight questions has an answer or a plain not known.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | Fax, phone and text receipts (DAT-21); the phone log (DAT-56); visit notes (DAT-12); the schedule and finished visits (DAT-11); orders and signatures (DAT-13) |
| Other places to look | The people who took the call, the phone bill and the chart itself. |
| How late is too late | Minutes for anything urgent, and a day for the rest. |
| How the information gets checked | A reviewer follows 30 open items by hand. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Visit notes in part, and a day old; the schedule and finished visits in part, and a day old; orders and signatures in part, and a day old. |
| Late information | Degraded | Visit notes two days late; the schedule and finished visits two days late; orders and signatures two days late. |
| A copy of the chart's database | Partly supported | Visit notes a few hours behind; the schedule and finished visits a few hours behind; orders and signatures a few hours behind. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | Visit notes three days old; the schedule and finished visits three days old; orders and signatures three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The administrator, with privacy. |
| What has to stay true | The ways people really talk are on the list, and each one says how far behind it is. |
| When a person steps in | Two systems disagree about what was promised, or a link might be to the wrong patient. |
| When it's cut back or stopped | A thread opens for someone who shouldn't see it, or links go to the wrong patient. |
| What happens to unfinished work | Open promises print as a list with a name beside each one. |
| Who can change, take back or restore it | The administrator, with privacy. Nobody can edit what already happened. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Whole weeks of calls, texts and faxes with a known answer for each. |
| A real agency | How often a call never reaches the chart. |
| Access someone has to grant | The phone company's records, and a yes for any staff tool. |
| Independent validation | A reviewer outside FAITH. |
| A licensed or qualified professional | Counsel on what's kept and for how long. |

## Where it stands

- Open decisions: O10, O37. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: The phone company's records, and a yes for any staff tool.
- Invention entries: INV-61. Confidential.
- Built, simulated or approved: no.
