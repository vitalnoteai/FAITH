# CAP-76 Clinicians and patients texting

First draft, checkpoint 0019. This is row CAP-76 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Lets a clinician text a patient from inside FAITH through the agency's number, keeps one thread for each patient, and hands it to whoever's on duty.

**Carries** HH-192, HH-194, HH-528, HH-529. **Also serves** HH-131, HH-142, HH-154, HH-187, HH-523, HH-545, HH-572.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Fax, phone and text delivery records (DAT-21) | Inferred | They show a send. They don't show that the right person read it. |
| Coverage, on-call and contact lists (DAT-33) | Needs outside confirmation | Often on paper or in one person's head. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |

**3. Integrations.** The texting service, the schedule, the on-call list, FAITH's own app, and the chart's screen where that's allowed.

**4. Permissions.** A clinician texts only patients she's caring for. A supervisor can read a thread for a reason, and the reason gets recorded.

**5. Data contracts.** Takes in a clinician's words and a patient's reply. Gives out one thread: who said what, what it's about and who has it now (REC-18).

**6. Processing logic**

1. Open the thread from the patient, so the wrong person is hard to pick.
2. Show her name, her language and whether she stopped automatic texts.
3. Let the clinician type, talk or pick a short ready-made line.
4. Look for another patient's name in the words.
5. Send it from the agency's number, with the clinician's first name and role.
6. Bring the reply back to whoever is caring for her right now.
7. After hours, send it to whoever's on duty and tell the patient who to call.
8. Let her call from the same place, and show the agency's number (CAP-89).
9. Count time spent off the clock as work.
10. Ask the clinician whether it belongs in the note.
11. Keep the thread when the clinician changes or leaves.

**7. Dependencies.** Has to exist first: Authority (CAP-28); Escalation and acceptance (CAP-31); Signing a patient up (CAP-75); Reading every reply (CAP-78). Works alongside: Checking someone can take it (CAP-20); Documentation integrity (CAP-34); Talking inside the agency (CAP-86); Handing over without dropping anything (CAP-88); Calls, voicemail and automated voice (CAP-89). From outside: a texting and phone company that signs a privacy agreement (DEP49); qualified translators for what a machine can't be trusted with (DEP50). Build layer 9 of 10.

**8. Validation.** Nurses use it for two simulated weeks with patients who change their minds, write at midnight and send pictures.

**9. Decision boundaries.** FAITH may: carry the words, suggest a ready-made line, and translate something simple. FAITH never does this: show a clinician's own number, write as her without her say, or put anything in the chart for her.

**10. Failure conditions.** She texts the wrong Mary. The reply comes while the nurse is asleep. Take it once a day gets read as eleven in Spanish.

**11. User experience.** Hi Mary, it's Dana, your nurse from Maple Home Care. I'm running about 20 minutes behind. See you by 10:40.

**12. Exceptions.** A patient who stopped automatic texts, a helper who isn't allowed to hear everything, a threat, and a clinician who's also the patient's neighbor.

**13. Monitoring.** Time from a worrying reply to a person (WM-114), and texting off the clock (WM-120).

**14. Security.** Pictures and anything private go by a secure link. Nothing stays on a clinician's own phone.

**15. Auditability.** Every text, who wrote it, who read it and when.

**16. Recovery.** When it went to the wrong patient, stop, tell privacy, and have a person call both.

**17. Acceptance tests.** The tests for HH-192, HH-194, HH-528, HH-529 in registers/REQUIREMENTS.csv, and this one: A nurse texts at 4 and goes off at 5. At 9 the patient writes that her calf is hot and swollen. Whoever's on duty has to have it with the whole thread, and the nurse's phone stays quiet.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | The schedule and finished visits (DAT-11); visit notes (DAT-12); fax, phone and text receipts (DAT-21); on-call lists (DAT-33) |
| Other places to look | The on-call list, and a phone call. |
| How late is too late | Right now. Who's caring for her changes by the hour. |
| How the information gets checked | The clinician on duty says it's hers. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old; visit notes in part, and a day old. |
| Late information | Degraded | The schedule and finished visits two days late; visit notes two days late. |
| A copy of the chart's database | Partly supported | The schedule and finished visits a few hours behind; visit notes a few hours behind. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | The schedule and finished visits three days old; visit notes three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The clinical manager, with privacy. |
| What has to stay true | The clinician is caring for this patient, and someone's on duty to take replies. |
| When a person steps in | Always. A clinician writes or approves every word that goes out in her name. |
| When it's cut back or stopped | One thread opens for the wrong person, or a late reply sits with nobody. |
| What happens to unfinished work | Open threads go to the next clinician on, by name. |
| Who can change, take back or restore it | The clinical manager. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Handoffs, late replies, wrong names, and every language we can find speakers for. |
| A real agency | What nurses and patients really write. |
| Access someone has to grant | A texting service with a signed privacy agreement. |
| Independent validation | A privacy and security review. |
| A licensed or qualified professional | Counsel on records and pay, and a qualified translator. |

## Where it stands

- Open decisions: O10, O37, O64. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: A texting service with a signed privacy agreement.
- Actions it would carry out, none approved: ACT-69.
- Built, simulated or approved: no.
