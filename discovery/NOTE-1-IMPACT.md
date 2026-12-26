# What your texting note added

Checkpoint 0017 · 2026-12-23

You sent two messages while Question 15 was open. The first asked for automated texts to patients. The second said to treat it as a whole system in itself. They're saved word for word in answers/Note-1-2026-12-23.txt. registers/NOTE-1-TRACE.csv splits both messages into 13 parts and ties each one to a decision, a requirement and a place in the specs. The design is in specs/17.

## What it settled

| Decision | In short |
|---|---|
| D93 | Texting with patients is a whole system of its own inside FAITH, tied to every other part |
| D94 | Registration starts it. She confirms and opts in, and then it runs by itself |
| D95 | Clinicians can text patients through it. Visits get booked, moved and confirmed there |
| D96 | It covers supply orders, refills, schedule changes, visit confirmations and other small things like them |

## The five new parts

| Part | What it does |
|---|---|
| Signing a patient up (CAP-75) | Takes her details from registration, checks the number, asks once, keeps proof of her yes |
| Clinicians and patients texting (CAP-76) | One number, one thread, handed to whoever's on duty |
| Booking and moving visits (CAP-77) | Offers times that still meet the orders. Confirmed takes three yeses: hers, the clinician's and the chart's |
| Reading every reply (CAP-78) | Danger first, then everything else, and nothing left with nobody's name on it |
| Supplies and refills (CAP-79) | Asks before she runs low, and checks the medicine list before any refill text |

The texts that run by themselves were already started in CAP-38, and that page is a lot bigger now.

## What I had wrong or didn't have

- **One stop ended everything.** A federal rule changed on November 25, 2026, and one stop can now end just one kind of text (S342). I'd still stop them all, then offer to keep visit times.
- **I had visit reminders and not much else.** Supplies, refills, changed times and clinicians' texts were missing, and reading what comes back was two lines on a page.
- **I hadn't noticed that some charts already text patients.** Homecare Homebase and Axxess both do, so an agency has to pick one sender (ACV-37).

## Conflicts it created

Twelve, all in registers/CONTRADICTIONS.csv. These aren't finished.

| What pulls apart | How it's handled for now |
|---|---|
| She can write back at any hour, and nobody may be there | Until you answer Question 15, texts go out only in hours somebody takes replies |
| She moves her own visit, and the clinical manager answers for assignments | I'd start with the time only: same clinician, order still met, no deadline touched. Where the line sits is yours |
| She'll ask FAITH what to do, and FAITH doesn't give medical advice | It answers from a short approved list and hands over the rest. How far it goes is yours |
| Every text has to name the agency, and the name can give away what kind of care she gets | She agrees to it when she signs up, and nothing else private goes in. Counsel has to say whether that's enough |

## Where I read between your lines

They're in specs/17, near the end. The three that matter most: I took "they can schedule visits" to mean clinicians and patients both, I had intake ask her before the first text, and I kept Saturday night's blood thinner out of this because a text isn't safe enough for it.

## Earlier requirements

All 427 earlier requirements are still there. 24 were added: 13 from your note, 6 from outside rules and 5 proposals. 3 were adjusted.

## What it doesn't do

Nobody was contacted, no text was sent and nothing was built. No kind of text is approved to go out by itself.

## Unresolved

Three new open issues, O59 to O61, and more riding on O57. QUESTIONS.md lists all 52 decisions still to come.
