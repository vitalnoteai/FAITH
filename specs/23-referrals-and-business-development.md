# 23. Referrals and business development

Living draft, checkpoint 0026. Covers F05, F06, F07 and F10. From Cody's document of 2026-12-24, pages 13 to 18, written so it can be built. Nothing here is built, and engineering isn't authorized.

## Settled

- The patient's record starts when the referral arrives, and what intake learns goes with the patient into the home (D129, D137, HH-695).
- FAITH says what the referral needs, what's missing, what the provider's documentation says against what the order says, and what the skilled need is against what's documented (D129).
- Documentation quality shows in the data (D130), and so do how many referrals come in each day, to which branch and from whom (D131).
- Leaders can see which providers send good packets and which patients do well, fairly (D132), and the weak spots on the business development side show as plainly as the clinical ones (D133).
- A partner's record never shows when a patient is being accepted, and nothing here ties a referral to anything of value (HH-700, HH-708).

## Reading a referral

Ten checks, each one met, not met or can't tell, with the page behind it (HH-696).

| Check | What it needs | A mismatch it would show | Who settles it |
|---|---|---|---|
| Face-to-face visit | 90 days before to 30 days after the start, about the main reason for home health, by someone allowed to do it, with the note itself (HH-697) | The note is about blood pressure and the referral is for a hip | The office or the hospital |
| Skilled need | Part-time nursing, PT or speech, or a continuing need for OT, supported by the record | The order says nursing, and nothing says what for | The provider |
| Homebound | Both of Medicare's tests, with real detail | The order says homebound, and a note says driving to work | The provider, then the first clinician |
| The order | Disciplines, how often, how long, treatments | The note describes a wound, and the order is therapy only | The provider |
| Diagnoses | A main reason that fits the care and is specific enough to bill | The code on the order isn't in the note | The coder, then the provider |
| Medicines | One complete list | The hospital list has a blood thinner the office list doesn't | An intake nurse, the same hour |
| Who will sign | A practitioner who'll follow the patient and sign the plan | The hospital doctor referred, and nobody has agreed to follow | Intake |
| Payer | Active, in network, approved, with visits | A start planned before the approval | The authorization clerk |
| Getting there safely (Added) | Address, phone, contact, language, hazards, equipment, supplies | Oxygen ordered and no supplier named | Intake |
| Other care (Added) | No other agency, hospice or open episode | Still open with another agency | Intake |

## What happens to a gap

| The gap | Where it goes | How fast |
|---|---|---|
| Makes the first visit unsafe | A nurse | At once |
| The provider owes it | One question by the route that office uses | Same day |
| Only the home can answer it | A line on the first visit's brief | Before the door |
| Anything else | Intake's own list | Before the first visit |

An open gap doesn't hold up care the patient needs. It holds up the claim (HH-698).

**How FAITH asks a provider (HH-699).** It says what the two documents say and where each says it, and asks which is right. It always allows neither. It never writes the answer it hopes for and never mentions payment. The office answers in its own words on its own record.

Before a question can go out, plain code checks five things: both sources are quoted, no diagnosis or service is proposed that isn't in one of them, neither is offered, no payment word appears, and no other question to that office about this patient is waiting. If any fails, a person rewrites it.

## Accepting or declining

The screen shows what the patient needs, the caseload, the staffing and the staff's skills, set against the agency's written policy (HH-700). It doesn't show payer amounts or the partner's results, and those fields aren't sent to that screen at all, so nobody can find them in the page. A person decides. A no keeps its reason, and the office hears the same day (HH-701).

FAITH watches the pattern. If acceptance drops for one group, by payer, diagnosis, age or how sick they are, the administrator and compliance are told (HH-709).

## The daily referral view

Referrals today has one line for each branch: received, accepted, declined, waiting and why, started within 48 hours, and started late (HH-702). Branch opens to offices, office opens to patients, and patient opens to the four voices. There's one set of records underneath, so the counts always add up.

## The partner page

Two halves that never become one grade (HH-703).

| The packet | The episodes |
|---|---|
| Share complete on arrival | What happened to those patients against what was expected for patients like them |
| What's most often missing | Unplanned hospital stays |
| How often the order and the note disagree | Visits ordered that were done |
| Days to an answer | Left with what they needed |

Fair means all of these, or the number doesn't show (HH-704):

- Fewer than 20 finished episodes shows the patients and no rate.
- Results sit against what's expected for that mix, with Medicare's own adjustment where there is one. Where there isn't, the difference in patients shows and nobody is ranked.
- The hospital, the referring doctor and the doctor who signs are counted apart.
- A gap we caused, such as a late start, moves to our side.
- The page never says a doctor's patients failed.

What a leader takes from it is one fix for one office, counted again a month later (HH-705). An office only ever sees its own patients.

## One line both sides share

What was promised, what arrived, whether we had the staff, when we started, how the patient did (HH-706). It shows weakness on both sides.

| Business development side | Clinical and office side |
|---|---|
| Start dates promised with no staff open | Slow answers to a referral |
| Services promised that we don't offer | First visits past 48 hours or the ordered date |
| The same office's packets keep arriving incomplete | Openings nobody told business development about |
| Many referrals that can't be admitted | Declines with no clear reason |

Before promising, business development sees live openings by area, discipline and day, with the age of that answer (HH-707). Before an office visit it sees the one thing to bring up and the real openings, and it never looks up a patient (HH-693). Once a week both leads get the same five referrals where the promise and the result were furthest apart, and agree on one change (HH-710). A person hears about a pattern in their own work first, the same as a nurse does (HH-666).

## Documentation quality

Six counts, the same way for referrals, visits and orders (HH-711): complete on arrival, mismatches among the four voices and what kind, time to fix and who was waited on, changed after signing and why, share carried forward, and whether skilled need and progress show in the clinician's own findings.

They sit beside how the patient did and are never mixed into it.

| | Did as expected or better | Did worse than expected |
|---|---|---|
| Record complete | Learn from it | Look at the care |
| Record incomplete | Fix the record | Look at both, care first |

## Closing the loop

When an episode closes, what it taught goes back to where it started: one change for the partner, whether the promise held, and one question for the next patient like this one (HH-712). A person approves each lesson. Nothing that identifies a patient goes to an office that doesn't already care for them.

## What it reads and writes

| Record | What it's for |
|---|---|
| Referral (REC-33) | The packet, the promise, the decision, the clock and whose side each gap is on |
| Referral check (REC-34) | One of the ten, with its page and its four voices |
| Need line (REC-32) | Each gap, as part of the patient's one needs list |
| Promise (REC-22) | What business development told the office |
| Outside request (REC-25) | The question to the office, until it's answered |

## How it gets tested

The made-up agency has 1,000 referrals from 25 offices. Four offices send poor packets and three send sicker patients, and answer-key/office-truth.csv says which. Some offices send only a few referrals. 34 patients were declined with a reason, and 34 were seen and not admitted. 33 starts were promised in a week with nobody open.

| What has to come out | From |
|---|---|
| The four poor senders are found from their packets, and none of the three with sicker patients is called poor | referrals, documents, office-truth |
| No rate shows for an office under 20 finished episodes | referrals, patients |
| 34 notes about the wrong problem and 33 dated outside the window are found | documents, planted-mistakes |
| 24 visit notes dated after the start, and inside 30 days, stay quiet | looks-wrong-but-is-fine |
| All 33 empty promises show on both sides' line | promises, open-capacity |

## Still open

- How partner pages may be used and shared, and what may be shared with a hospital or office about results (O13, counsel).
- Whether the limits on questions to a provider, taken from hospital coding practice, fit home health (counsel).
- Paying business development staff on any of these numbers stays out of the first version.
- The referral desk's screens are OP02 to OP04 and RF01 to RF04. Business development has OP10, EX02, EX07 and BD01 to BD03. The ten checks on RF01 are the designers' examples, and the ten on this page replace them. Still to draw: the question to the office, the partner page's two halves, promised starts and each day's referrals (DSG-05 to DSG-07, DSG-17 to DSG-19).

## Requirements that live here

HH-695 to HH-712. Full text, tests and status are in registers/REQUIREMENTS.csv.
