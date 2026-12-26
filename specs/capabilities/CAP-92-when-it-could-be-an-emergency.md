# CAP-92 When it could be an emergency

First draft, checkpoint 0019. This is row CAP-92 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Catches words that could mean an emergency, on any channel at any hour, sends the approved instructions right away, and gets a clinician on the phone with her.

**Carries** HH-224, HH-230, HH-581, HH-584 to HH-587. **Also serves** HH-140, HH-185, HH-186, HH-220, HH-533, HH-538, HH-901.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Fax, phone and text delivery records (DAT-21) | Inferred | They show a send. They don't show that the right person read it. |
| What staff, patients and families report to FAITH (DAT-35) | Unavailable | Doesn't exist until people use FAITH. |
| Patient registration: name, birth date, phones, address, language and contacts (DAT-54) | Needs outside confirmation | Every chart has to hold it, because nobody gets admitted without it. A standard admission message or patient record carries it where a live connection is allowed. The referral packet has an earlier copy, often with whatever number the hospital had. |
| Coverage, on-call and contact lists (DAT-33) | Needs outside confirmation | Often on paper or in one person's head. |
| Coverage: who can really answer right now, and the last test that proved it (DAT-59) | Unavailable | Nobody keeps this today. A schedule says who should answer. FAITH would keep the test calls and what came of them. |
| Medicines, allergies and diagnoses (DAT-14) | Needs outside confirmation | Diagnoses are in the assessment and the claim. The full medicine list usually isn't. |
| What was left for the agency out loud: voicemails, and what callers tell the automated line (DAT-57) | Needs outside confirmation | Software can write down a voicemail. Calls between people aren't listened to. What was said on one comes from the note in the chart (Q16-A). |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |

**3. Integrations.** Every way in, two phone companies (INT-70, INT-73), the nurse line (INT-72) and the printed list.

**4. Permissions.** The words belong to the agency's clinical leadership and Vitalnote's first key. FAITH delivers them and doesn't choose among them.

**5. Data contracts.** Takes in what she said and where she is. Gives out the approved words, a call to her, a clinician on the line and what's known about help (REC-24).

**6. Processing logic**

1. Check every message for danger before anything else.
2. Ask only one thing: could this be an emergency? What's wrong with her is for a clinician.
3. Send the one approved message, in her language, the way she wrote.
4. Call her at the same moment, because she may be blocked, asleep or unable to read it.
5. Call the nurse, the backup and the line side by side.
6. Put her address and dispatch's direct number on the nurse's screen.
7. Find out who's with her and whether help has come.
8. Write down only what's known.
9. Keep going until one of four proofs says help has her.
10. Follow it to the end, then fix what it changes: visits, medicines and notices.

**7. Dependencies.** Has to exist first: Protections every agency inherits (CAP-69); Reading every reply (CAP-78); Knowing who to reach and how (CAP-81); Knowing who's really there to answer (CAP-91); Getting each message there (CAP-94). Works alongside: Escalation and acceptance (CAP-31); Understanding what was said (CAP-82); Calls, voicemail and automated voice (CAP-89); When nobody answers (CAP-93). From outside: a qualified person who answers, at every agency, every hour (DEP44); qualified translators for what a machine can't be trusted with (DEP50); a written emergency protocol, approved by clinical leadership at Vitalnote and at each agency (DEP54); the ten-digit dispatch number for every place a patient lives (DEP55). Build layer 9 of 10.

**8. Validation.** Planted emergencies and near ones, in every language, at bad hours, judged by emergency clinicians who didn't write the list.

**9. Decision boundaries.** FAITH may: send the approved words, call people and show the facts. FAITH never does this: say help is coming when that isn't known, ask her to wait for the agency, call 911 itself where the law bars it, pick words to fit a diagnosis, or decide she's all right.

**10. Failure conditions.** It reads as a joke. The text is blocked because she once wrote STOP. She answers ok and never calls. The nurse dials 911 from another county.

**11. User experience.** Maple Home Care, automated: This could be an emergency. Call 911 now. Don't wait for us. We're calling you too.

**12. Exceptions.** She won't call, she can't talk, she's in another state, it's a child on her phone, someone's hurting her, or her own plan says no hospital.

**13. Monitoring.** Possible emergencies, from her words to a person (WM-133), emergencies nobody learned the end of (WM-134) and danger FAITH missed (WM-115).

**14. Security.** Nothing about her health goes in the text. Where she lives goes only to people helping her.

**15. Auditability.** Her words, the message, the calls, who accepted, and what was known at each minute.

**16. Recovery.** If she was fine, a clinician tells her so and thanks her for writing. If the words never went, FAITH finds every message like it and a person calls.

**17. Acceptance tests.** The tests for HH-224, HH-230, HH-581, HH-584 to HH-587 in registers/REQUIREMENTS.csv, and this one: At 2 a.m. she answers a supply question with my chest feels tight. Inside a minute she has the words and her phone is ringing. The first two nurses don't pick up and the third does. The record never says help was sent, because nobody knew that.

## What it needs to see

| | |
|---|---|
| The least it can work with | Fax, phone and text receipts (DAT-21) |
| What full strength takes | Visit notes (DAT-12); medicines, allergies and diagnoses (DAT-14); on-call lists (DAT-33); patient registration (DAT-54); proof of who can answer (DAT-59) |
| Other places to look | Her own voice on the phone, and whoever's with her. |
| How late is too late | Seconds. |
| How the information gets checked | Planted messages at bad hours, scored by emergency clinicians. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Visit notes in part, and a day old; medicines, allergies and diagnoses in part, and a day old; patient registration a day old. |
| Late information | Degraded | Visit notes two days late; medicines, allergies and diagnoses two days late; patient registration two days late. |
| A copy of the chart's database | Partly supported | Visit notes a few hours behind; medicines, allergies and diagnoses a few hours behind; patient registration a few hours behind. |
| A direct chart connection | Partly supported | Visit notes about an hour behind; medicines, allergies and diagnoses about an hour behind; patient registration about an hour behind. |
| Things go wrong | Degraded | Visit notes three days old; medicines, allergies and diagnoses three days old; patient registration three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The agency's clinical leadership and Vitalnote's first key, after a device review. |
| What has to stay true | The words are approved in her language, and someone qualified is covering. |
| When a person steps in | Always, at the same moment. |
| When it's cut back or stopped | It's late, it's wrong in some language, or it told anyone to wait. |
| What happens to unfinished work | A person stays with each one until the end is known. |
| Who can change, take back or restore it | Clinical leadership and the first key. FAITH can't change a word. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Speed, misses, languages and every kind of silence. |
| A real agency | What frightened people do when they're told to call. |
| Access someone has to grant | Two phone companies and a nurse line. |
| Independent validation | Emergency clinicians who had no part in it. |
| A licensed or qualified professional | The FDA question, state 911 law and a qualified translator. |

## Where it stands

- Open decisions: O33, O40, O62, O63. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: two phone companies and a nurse line.
- Actions it would carry out, none approved: ACT-72, ACT-73.
- Built, simulated or approved: no.
