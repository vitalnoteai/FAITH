# What Question 16 changed

Checkpoint 0019 · 2026-12-24

I asked what should happen to people's words when they talk on FAITH's lines. You told me FAITH uses the clinical record to get that information, and that I have to stay focused on what FAITH is. Both messages are saved word for word in answers/Q16-2026-12-24.txt. registers/Q16-TRACE.csv splits them into 4 parts and ties both lines to a decision, a requirement and a place in the specs.

## What I had wrong

- **The question.** I asked how FAITH should listen. It doesn't need to. What Mary says on the phone belongs in her chart, and the chart is what FAITH reads. Federal rules already define a clinical note as the written record of a contact with a patient (S448).
- **Where the communication parts got their facts.** Of the sixteen capabilities I added for FAITH Communications, one read visit notes. Nine do now (registers/DATA-DEPENDENCY.csv).
- **The picture.** The main diagram of FAITH Communications didn't have the clinical record in it. It does now (specs/18).
- **The cost.** I'd carried $472.50 a month for recording calls and having them written down, more than every other phone cost put together. It's out, and the service comes to $426.52 a month for the made-up agency.
- **The legal trouble I'd invited.** Consent to record in every state, labor law on reading staff talk, and software that writes down words nobody said. Most of that goes away when nothing listens.

## What it settled

| Decision | In short |
|---|---|
| Q16-A | FAITH uses the clinical record to get that information. None of my five options was chosen |
| D113 | Stay focused on what FAITH is |

## How it works now

| What happens | How FAITH learns what was said |
|---|---|
| A text, an email, a fax or a portal message comes to the agency | It was sent to the agency, so FAITH reads it (D103) |
| Somebody leaves a voicemail, or talks to the automated line | The same. It was left for the agency |
| Two people talk on a call through FAITH's number | FAITH keeps that it happened: who, when and how long. What was said comes from the note in the chart |
| A visit, or a word in the hallway | From the note, the order or the schedule change it led to |
| A clinician is carrying too much | From the schedule, the visits, the miles and the hour her notes get signed |

- A call leaves only the facts that it happened. No recording and no transcript is made of one (HH-623).
- A contact with a patient that turns up a symptom, a change or a treatment gets a clinical note. That's the federal rule (HH-911).
- Every communication capability says which record it reads and which gap it closes (HH-624).
- Listening to a call moved to the never list in the action catalog (ACT-88).
- When the chart shows nothing about a patient call by the end of the shift, FAITH asks the clinician once. That part is my proposal (PRP-28, HH-231).

specs/18 works the Friday call through, minute by minute, with nothing listening.

## Where a chart can have a hole

A chart holds what somebody wrote. In one small study of recorded home health visits, half the problems people talked about weren't in the chart (S441). I'd used that as a reason to listen. It's a reason for FAITH to do its own job. It sets the phone log, her texts, the pharmacy and the schedule beside the chart, and it raises what should be there and isn't (RSK-94). WM-142 counts patient contacts with no note, and SIM-84 tests a call nobody charted.

## Conflicts this answer created

Four, all in registers/CONTRADICTIONS.csv. It also settled CON-120, and changed how CON-119 stands.

| What pulls apart | Where it stands |
|---|---|
| FAITH learns what was said from the record, and the record only holds what somebody wrote | Settled in the design. A contact with no note is a gap FAITH raises |
| FAITH carries every call, and it doesn't listen to any of them | Settled by you |
| Her text to FAITH is in FAITH, and the chart is where clinical facts live | Settled in the design. Her clinician writes the note, and FAITH watches for it |
| Ask about a call nobody charted, and leave clinicians alone | Needs you (PRP-28) |

## Where I read between your lines

Change any of these if I got it wrong.

- **"All that information"** I took to mean what was said on a call, what's going on with the patient and how loaded a clinician is.
- **A text, a voicemail or words spoken to the automated line still get read,** because they were sent to the agency (D103). If voicemail should be left to people too, say so.
- **"The clinical record"** I took together with the other records FAITH is connected to, such as the schedule, orders, pharmacy fills and claims. You settled in Question 13 that no one system is the whole truth (D65).
- **"What FAITH is"** in one line is my wording: it reads the record, finds what's missing or doesn't match, and follows it to a proven fix. Your own mechanism register would say it in your terms, and I still haven't opened it (DEP13).
- **Staff messages inside FAITH** still get carried, so the work stays tied to the patient. FAITH doesn't mine them to learn about staff, and it doesn't read other chat tools such as Teams.

## Earlier requirements

All 562 earlier requirements are still there. 4 were added: 2 from your answer, 1 from an outside rule and 1 proposal. 3 were adjusted, all to take listening out.

## What it doesn't do

Nobody was contacted and nothing was built. Nothing is approved, and the one question to a clinician about a missing note is a proposal.

## Unresolved

What's left of O64 is who may open staff conversations in FAITH, and it goes with O12, O25 and O36. QUESTIONS.md lists all 56 decisions still to come and what waits on each one.

## Next

No new question is asked here. CURRENT.md says what happens next.
