# CAP-82 Understanding what was said

First draft, checkpoint 0019. This is row CAP-82 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Reads a message the way a good nurse listens: danger first, then each thing she asked for, what it changes, and what still isn't clear.

**Carries** HH-546, HH-578 to HH-580, HH-582. **Also serves** HH-187, HH-192, HH-220, HH-533, HH-583, HH-623.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Fax, phone and text delivery records (DAT-21) | Inferred | They show a send. They don't show that the right person read it. |
| What staff, patients and families report to FAITH (DAT-35) | Unavailable | Doesn't exist until people use FAITH. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Medicines, allergies and diagnoses (DAT-14) | Needs outside confirmation | Diagnoses are in the assessment and the claim. The full medicine list usually isn't. |
| Supplies, equipment and pharmacy records (DAT-37) | Needs outside confirmation | Many small feeds, none chosen. Pharmacy fills are the exception: one national network has most of them, and several home health charts can ask it for one patient at a time (S337 to S341). |
| What was left for the agency out loud: voicemails, and what callers tell the automated line (DAT-57) | Needs outside confirmation | Software can write down a voicemail. Calls between people aren't listened to. What was said on one comes from the note in the chart (Q16-A). |

**3. Integrations.** Every way in (INT-46, INT-70), the chart's notes, medicines and orders, and what supplies she has.

**4. Permissions.** It reads what's sent to the agency: texts, messages, faxes and voicemail. It doesn't listen to calls between people (HH-623).

**5. Data contracts.** Takes in words, a picture or a voice message. Gives out the pieces, what each one means, how sure it is and who each one is for (REC-18, REC-22).

**6. Processing logic**

1. Keep the words exactly as they came.
2. Look for danger first.
3. Split it into pieces, one for each thing asked, told or refused.
4. Read each piece against what was asked and what her chart says.
5. Work out what each piece changes for the others.
6. Say plainly what it couldn't read.
7. Ask one short question when a wrong guess would matter, and skip the question when it could be danger.
8. Give each piece an owner.
9. Say back what it understood, so she can correct it.
10. Learn from every correction, language by language.

**7. Dependencies.** Has to exist first: Checking the evidence (CAP-04); Authority (CAP-28); Reading every reply (CAP-78); One record of every conversation (CAP-80). Works alongside: Triage (CAP-19); Is it already handled? (CAP-71); One true medicine list (CAP-73). From outside: FAITH's own suppliers: hosting, AI models, texting, phone, fax, maps and drug information (DEP40); qualified translators for what a machine can't be trusted with (DEP50). Build layer 9 of 10.

**8. Validation.** Several thousand messages written by people who don't build software, in six languages, scored piece by piece against two clinicians who never saw each other's answers.

**9. Decision boundaries.** FAITH may: sort, split, ask one question and hand each piece to its owner. FAITH never does this: answer a medical question out of its own head, act on a guess, or drop the piece it didn't understand.

**10. Failure conditions.** Fine means no. Danger reads as a joke. Four things come in and three get handled.

**11. User experience.** Got it, Mary. Dana's still coming tomorrow. We'll call you about therapy on Friday. We're checking on your supplies. We've asked a nurse to call you about the dizziness.

**12. Exceptions.** A grandchild with her phone, sarcasm, a photo with no words, two languages in one line, and a message meant for somebody else.

**13. Monitoring.** Messages FAITH read wrong (WM-124), how well it reads by language and kind of patient (WM-125), and danger it missed (WM-115).

**14. Security.** What anyone writes to FAITH is information. It's never an instruction FAITH has to follow (THR-01).

**15. Auditability.** The words, the pieces, how sure it was, what it asked and who corrected it.

**16. Recovery.** Pull back whatever went to the wrong person, call her, and run that kind of message again everywhere.

**17. Acceptance tests.** The tests for HH-546, HH-578 to HH-580, HH-582 in registers/REQUIREMENTS.csv, and this one: Your own example goes in. The nurse can come, therapy needs Friday, supplies are low and the new medicine makes her dizzy. A nurse hears about the dizziness first, the therapist knows before Friday's session, the supplies get checked against tomorrow's wound care, and the week's ordered visits still add up.

## What it needs to see

| | |
|---|---|
| The least it can work with | Fax, phone and text receipts (DAT-21) |
| What full strength takes | Visit notes (DAT-12); orders and signatures (DAT-13); medicines, allergies and diagnoses (DAT-14); what people tell FAITH (DAT-35); supply, equipment and pharmacy records (DAT-37) |
| Other places to look | The person who wrote it, asked once. |
| How late is too late | Seconds for danger, and an hour for what the rest of it means. |
| How the information gets checked | Two clinicians read a sample without seeing each other's answers. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Visit notes in part, and a day old; orders and signatures in part, and a day old; medicines, allergies and diagnoses in part, and a day old; supply, equipment and pharmacy records in part. |
| Late information | Degraded | Visit notes two days late; orders and signatures two days late; medicines, allergies and diagnoses two days late. |
| A copy of the chart's database | Partly supported | Visit notes a few hours behind; orders and signatures a few hours behind; medicines, allergies and diagnoses a few hours behind; supply, equipment and pharmacy records in part. |
| A direct chart connection | Partly supported | Supply, equipment and pharmacy records in part. |
| Things go wrong | Degraded | Visit notes three days old; orders and signatures three days old; medicines, allergies and diagnoses three days old; supply, equipment and pharmacy records in part. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The clinical manager, with Vitalnote's first key. |
| What has to stay true | It's been tested in the language she's writing in. |
| When a person steps in | Anything that might be danger, a refusal, a complaint, or a second try that still isn't clear. |
| When it's cut back or stopped | It misses danger a person would have caught, or one language falls behind the rest. |
| What happens to unfinished work | Every unread piece goes to a person by name. |
| Who can change, take back or restore it | The clinical manager. A new model starts over in testing. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Messages with a known right answer, hard ones included. |
| A real agency | What real patients write. |
| Access someone has to grant | Examples people agreed to share. |
| Independent validation | Two clinicians scoring blind. |
| A licensed or qualified professional | A clinician, a qualified translator and device counsel. |

## Where it stands

- Open decisions: O08, O40, O59. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: examples people agreed to share.
- Invention entries: INV-54. Confidential.
- Earlier work it carries: Ed4-13.
- Built, simulated or approved: no.
