# 14. FAITH's own picture of health care

Living draft, checkpoint 0023. Covers the data side of F03, F04, F05 and F08. It comes from Question 13. Connections are in specs/06, twins in specs/04 and the shared record layouts in specs/07.

## Settled

- FAITH keeps its own lasting picture of health care that belongs to no vendor (D65, HH-420). The vendor never decides how FAITH understands care.
- Translating a record never loses the original, its clinical meaning, its setting or its limits (D65, HH-421).
- Standard codes are used where they fit, and a vendor's own fields are kept where they don't (D65, HH-422).
- Nothing that matters to care or operations gets thrown away because it doesn't fit (D65, HH-424).
- No system is the whole truth. Which source governs depends on the question (D66, HH-425).
- What someone saw, what someone wrote, what got worked out, what's predicted and what was proved are kept apart, and conflicting ones are all kept (D66, HH-426).
- Every event keeps up to eleven times (D68, HH-431).
- Late information still gets the answer it would have gotten on time, plus what the delay cost (D68, HH-433).
- Whether something is already handled depends on when things happened, never on when the news arrived (Q14-A, HH-481).
- Every communication is one event tied to twelve things, and messages, office information, clinical documentation and signatures stay four kinds of record (D110, HH-610, HH-616).

## Why FAITH needs its own picture

A paramedic, a triage nurse and a cardiologist describe the same man three ways. The chart keeps all three, and a good attending still ends up with one patient in her head. Software usually can't do that. It copies whichever system it's plugged into, and when the system changes, its understanding goes with it.

So FAITH holds one description of the patient, the visit, the order, the claim and everything else, and each source gets translated into it. Two charts that say the same thing differently end up meaning the same thing inside FAITH. When an agency changes charts, the picture stays (specs/15).

registers/DATA-MODEL.csv has 53 kinds of thing so far, in five groups, with how each is identified, what it connects to, the closest standard and what that standard misses.

| Group | Examples | Something the standards leave out |
|---|---|---|
| People | Patient, caregiver, clinician, employee, doctor | What the caregiver can lift, and how worn out they are |
| Care | Referral, stay, visit, assessment, order, goal, home | She tried the door twice and nobody answered |
| Money | Coverage, authorization, claim, payment, contract | Which deposit also covers another claim |
| The organization | Team, seat, schedule, policy, vendor, connection | One person fills three seats |
| The wider world | Rule, market, survey answer, ambulance call, event | The lift assist nobody mentioned |

One row in the register is called "doesn't fit yet." Anything meaningful that has no home goes there whole, and a weekly count shows how much is piling up.

## Translating without losing anything

Each translation keeps four things: the original, FAITH's version, the version of the translation and what got lost. Anyone can walk a value on a screen back to the words it came from.

| Step | What can go wrong | What FAITH does |
|---|---|---|
| Read the source's word or code | One word means two things on two systems | Keeps the word, and looks at who sent it |
| Find the standard code | The closest match is broader or narrower | Says so. Close is never treated as the same |
| Check the unit | There isn't one | Asks. It never guesses |
| Keep what doesn't fit | A field with no home gets dropped | It's kept in the vendor's own terms |
| Attach the limits | A restriction gets left behind | Limits travel with the record (HH-456) |

registers/TERMINOLOGY.csv lists 30 code sets with who keeps each one, how often it changes, whether it needs a license and what to watch for. Claim formats, billing codes, denial codes and doctors' procedure codes are licensed. Diagnosis codes and Medicare's own procedure codes aren't (S256, S257). Several of the free ones are marked as not checked.

**Who a record belongs to.** FAITH matches more than patients. The same nurse can have two employee numbers, an agency can have two provider numbers after a purchase, and one visit can sit in three systems. Matches need strong evidence, close ones wait for a person, and a wrong one can be undone everywhere it spread (HH-161, HH-423).

## Which source governs

It depends on what you're asking. If you want to know how much pain she's in, you ask her. If you want to know whether the claim was paid, she's the wrong person to ask, and so is the chart. registers/SOURCE-AUTHORITY.csv works through 32 questions this way. A few of them:

| Question | FAITH looks first to | Because | It stops governing when |
|---|---|---|---|
| What is she feeling right now? | The patient | Nobody else can feel it | It's hours old, or she can't say |
| What is she supposed to be taking? | The prescriber's current signed order | It's the instruction | A newer order comes |
| What is she really taking? | The bottles and the patient, checked by a nurse | Orders don't swallow pills | The next fill or change |
| Was the visit made? | The clinician's signed note, with the visit record | She was there | It gets corrected |
| Were we paid? | The bank for the money, the payment file for the reason | Paid on paper isn't money | A take-back |
| Is she in the hospital? | The hospital | It knows who's in the bed | Discharge |
| Did she say yes to this visit? | Her own answer, or someone allowed to speak for her | It's her yes to give | The visit changes in a way she'd care about |
| Who's on call right now? | The last person who passed a test | A list is a plan | The next test, or a swap |
| What was said on a call between two people? | The note in the chart, written by the person who was on it | She was there, and the record is hers to write | The patient remembers it differently, or the note came days later |

Saying which record governs isn't the same as deciding care. The clinician decides what's true about the patient and what to do. FAITH decides which record to lean on, says why, and shows the others.

**A mismatch starts a question.** You corrected me on this one, and the correction became the rule. I had written that "walks by herself" and "needs two people to move her" contradict each other. They don't. Walking is scored once she's already standing, and getting up is a separate item (S202, S203). Two people can haul a man out of a recliner who then walks to the kitchen alone. So before FAITH calls anything an error, it checks what each item means, when each was true, what the assessment rules say and what this patient's own record shows (HH-427, specs/04).

## Five kinds of statement

| Kind | Example, made up | How far FAITH trusts it |
|---|---|---|
| Observed | The nurse counted 24 breaths a minute at 10:15 | As far as the person and the method |
| Stated | The note says she sleeps in a recliner | Somebody said so. It still has to be checked against other evidence |
| Inferred | Sleeping upright may mean fluid | It's reasoning, and it's shown as reasoning |
| Predicted | A one in four chance of a hospital stay this month | It gets scored later |
| Proved | She wasn't admitted, and the hospital confirms it | The strongest, and still open to correction |

**Text another AI wrote is a statement nobody saw.** Chart companies are adding AI-written notes now (S258). Until a clinician checks it, FAITH counts it as a claim and never as a second witness (RSK-59). I don't know yet whether the vendor's mark on that text survives when it leaves the chart (DAT-51).

## Eleven times

One weight can have eleven different times on it, and most software keeps one or two.

| Time | Example, made up |
|---|---|
| Happened | She started gaining Sunday |
| Observed | Monday, 9:10 am, on her kitchen scale |
| Documented | Monday, 9:15 am |
| Signed | Monday, 6:40 pm |
| Synced from the device | Tuesday, 7:05 am |
| Received by FAITH | Tuesday, 7:06 am |
| Evaluated | Tuesday, 7:06 am |
| Could act | Monday, 9:15 am, if anyone had seen it |
| Had to act | By Wednesday night, going by her last two flare-ups |
| Acted | Tuesday, 10:30 am. The doctor changed her water pill |
| Proved | Friday. Her weight is back down and she's home |

Nothing in that row of times is guessed. If the source didn't send one, it says unknown. A clock that can't be right gets marked, because a tablet set to the wrong hour can make good care look late (ASM-44).

The gap between "could act" and "evaluated" is the one worth staring at. Here it's about 22 hours, and all of it is a tablet that didn't sync. That's something an agency can fix (WM-84).

**When the news comes too late,** FAITH answers five things: what it would have said on time, what that might have changed, what can still be done, who has to be told, and what caused the delay. It never shows the late answer as live (HH-434).

## Keeping history straight

- A correction sits beside the original. Both keep their times (specs/07).
- Records that arrive out of order get put in their right place, and everything built on them is worked again.
- Any past day can be rebuilt with only what was known then (HH-061).
- Each translation has a version. When one is fixed, FAITH lists every past answer it would change (WM-88).

## Twenty-six new shared records

specs/07 started with nine shared records. Question 13 added a Connection, a Translation and a Match. Question 14 added a Protection, an Earlier work, a Window and a Cause. The patient line adds a Contact, a Conversation and a Visit time. Question 15 adds a Confirmation, a Communication event, a Promise, a Coverage record, an Emergency and an Outside request. Cody's document of 2026-12-24 adds ten more, for the visit note, function, needs, referrals and AI use (specs/25). The full layouts, 448 fields across all thirty-five, are in registers/DATA-CONTRACTS.csv.

| Record | What it holds |
|---|---|
| Connection | Which system, which ability, its state, its limits, its owner and when it last worked |
| Translation | The original, FAITH's version, how close the match is, who approved it and what was lost |
| Match | Which records are about the same person, visit or thing, why, and how to undo it |
| Protection | One danger, its six possible duties, what counts as handled, what undoes that and who approved it |
| Earlier work | Something already done, when it happened, when FAITH heard, and six answers about whether it reaches this problem |
| Window | The result needed, eight kinds of time, the latest useful start and what waiting costs |
| Cause | What a group of problems share, what they cost, and the changes that would stop them |
| Contact, Conversation, Visit time | How to reach someone with proof of her yes, one thread for each patient, and a time all three sides agree on (specs/17) |
| Confirmation | One yes, whose it is, which version of the visit it was for, and whether it still counts |
| Communication event | One thing that happened to one message, its stage, its proof and its twelve ties |
| Promise | What somebody said they'd do, who has it, by when and what done looks like |
| Coverage | One way in, at one hour, who can really answer and the last test |
| Emergency | One possible emergency, minute by minute, and what's known about help |
| Outside request | One thing asked of someone outside, every try and what's still owed |
| Visit entry | One thing the clinician tapped, typed or said, in their own words, never changed |
| Note section | One of the fifteen areas on one visit, whether it's needed, and the question open on it |
| Note line | One sentence, the entries under it, how it's known and what checked it |
| Note version | One signed version, its route to the chart and the proof it arrived |
| Function comparison | The ten items, their total, what's expected, and when it was first shown |
| Skilled need on a patient | One need, whether it's still true, and what shows it |
| Need line | What's needed, why, by when, from whom, what's in the way and what closes it |
| Referral | The packet, the promise, the decision, the 48 hours and whose side each gap is on |
| Referral check | One of the ten checks, its page and its four voices |
| AI call | What asked, how much was read and written, and the month's total |

## Open

- Who settles a conflict between two sources when it isn't a clinical question (O04).
- Which states, which decides the state rules and codes (O05).
- What stays when an agency leaves (O37).
- Whether a source that bars copies can feed this picture at all (O52).

## Next to add

- The first full set of matches: assessment items, claim lines and visit types, each checked by someone who does that work.
- A license check on the code sets marked as not checked.

## Requirements that live here

HH-420 to HH-426, HH-431, HH-433, HH-476. Full text, tests and status are in registers/REQUIREMENTS.csv.
