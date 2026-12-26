# 22. ADAPT

Living draft, checkpoint 0026. Covers F01, F03, F04, F05, F06 and F10. From Cody's document of 2026-12-24, pages 8 to 10 and 19 to 25, written so it can be built. Nothing here is built, and engineering isn't authorized.

## Settled

- ADAPT, the tracking and FAITH are one product, with one login, one patient record and one price (D117, HH-625).
- The clinician puts in the assessment and the visit summary once. ADAPT writes every section, checked against Medicare's rules and the plan's while the visit is going on, and the clinician confirms it (D134).
- It works for every visit type and every kind of skilled need (D135). specs/24 has those.
- The clinician's phone and tablet screens follow design edition 1.1 (D145, HH-721), the desktop visit follows screens EV01 to EV05 (D149, HH-723), and dictation, sections, the missing question and the review follow ADP1 to ADP4 in edition 1.3 (D151, HH-725).
- No stock phrase passes as the whole story, no score or code is ever suggested because it would pass or pay, and nothing gets filled in that nobody entered (HH-628, HH-632, HH-634).

## What it is, in one picture

```mermaid
flowchart LR
  B[Brief before the door] --> E[Tap, type or dictate]
  E --> S[Sort into sections]
  S --> K[Check every sentence against its entries]
  K --> Q[Ask about what's missing]
  Q --> E
  K --> F[Scores first, then the comparison]
  F --> R[Open each section and review]
  R --> G[Sign one version]
  G --> C[To the chart, with proof it arrived]
```

Think of a trauma scribe who writes only what's called out, reads it back, and asks for the one thing nobody said. The scribe never adds a finding.

## One visit, step by step

| Step | What happens | What it reads | What it writes | Screens | Requirements |
|---|---|---|---|---|---|
| 1. The brief | Why this patient has home health, what changed, today's order, the last clinician's plan and intake's open question | Schedule, last notes, orders, medicines, supplies, referral | Nothing | FD01 PREP | HH-626 HH-678 HH-688 |
| 2. Enter | Taps, types or dictates. Each entry is kept word for word | The visit and its type | Visit entry (REC-26) | ARRIVAL VISIT VITALS ASSESS | HH-627 HH-644 |
| 3. Sort | Splits what was said into single facts, puts each in its section and marks where it came from | The entries | Note line (REC-28) | VISIT CL08 | HH-627 HH-629 HH-639 |
| 4. Check the writing | Something other than the writer matches every sentence and number to an entry | Lines and entries | Check result on each line | None. It runs underneath | HH-646 HH-645 |
| 5. Check the rules | What this visit type has to show, and what this plan asks for | The rule library, the plan's rules | A question on a section (REC-27) | VISIT CL08 | HH-628 HH-630 HH-631 HH-632 HH-641 |
| 6. Score | The clinician scores. Then the comparison shows | The score, other disciplines' notes | Function comparison (REC-30) | ASSESS CL05 | HH-633 HH-648 HH-668 |
| 7. Review | Every section gets opened | The draft | Opened time on each section | REVIEW CL08 | HH-635 |
| 8. Sign | One person signs one version | The version | Note version (REC-29) | REVIEW DONE | HH-636 |
| 9. To the chart | Goes by the agency's route and comes back as arrived or stuck | The signed version | State and proof | DONE SYNC | HH-637 HH-638 |

## How a sentence gets into a note

This is the part that has to be right, so here are the rules in order. They hold for any model.

1. The entry is saved exactly as given, with its time, before anything reads it.
2. A model may split, sort and shorten. It gets the entries, the list of sections and nothing else from the chart except what's marked as carried forward.
3. Each sentence comes back with the numbers of the entries under it. A sentence with none is thrown out before anyone sees it.
4. Plain code compares every number, side, date, dose and the words no, not and denies between the sentence and its entries. Any difference blocks the sentence.
5. A second check, never the model that wrote it, reads the sentence against its entries and says supported or blocked.
6. A blocked sentence goes back once. If it fails again, the clinician sees their own words in a list called not sorted yet, and places them.
7. When a clinician corrects a number out loud, the last one counts and the first stays visible. When two numbers stand with no correction, ADAPT asks (HH-645).
8. The origin comes from how it was said. She says she fell is told by the patient. Wound 3 by 2 is measured. A line from an earlier visit is carried forward, with its first date (HH-629).

What it looks like with the made-up data. An occupational therapist dictates: "let me see set up the bathroom routine in a new order to save energy and corrected the reach. Tolerated 30 minutes with two rests uh dressed the upper body with set-up only and the lower body with a reacher". That becomes one line under interventions, marked done, and one line under assessment, marked measured. The filler goes. The 30, the two and the only have to survive.

## When ADAPT asks, and when it stays quiet

| It asks when | Example | It doesn't ask when |
|---|---|---|
| A section this visit needs is empty (HH-628) | How did she do with the walker on the step? | The clinician already said it wasn't done, and why |
| A stock phrase stands alone (HH-632) | What did you do, and how did she respond? | The detail is right beside the phrase |
| No skilled need shows (HH-641) | What did today need a nurse for? | One of the known needs is shown by a finding |
| Two values for one thing (HH-645) | 128 or 138 on the blood pressure? | The clinician corrected it out loud |
| The rule needs something this visit didn't cover (HH-630) | Was the medicine list checked against the bottles? | The rule wasn't in force on the visit date |
| The plan needs something (HH-631) | This plan reviews progress before the next approval. How far did she walk today? | The plan's rule isn't known. Then it says not known |

Questions come in order: safety first, then what can only be learned in the home, then the rest. A question never contains the answer it hopes for, never names a score or a code, and never mentions money.

## The fifteen areas

registers/CHART-SECTIONS.csv has each one, where ADAPT gets it, and what nursing, therapy, aides and social work each do with it (HH-639). registers/VISIT-TYPES.csv says which areas each visit needs (HH-640). Homecare Homebase's own names and answer lists belong to that company. An agency matches these fifteen to its own chart during setup, in its own words.

An aide's visit is different. It's a list of assigned tasks, each done or not done, and one place to report a change (HH-647).

## Signing, and getting into the chart

| Route | What the clinician does | Whose permission | What ADAPT shows |
|---|---|---|---|
| Approved connection | Reviews and signs, and the note lands in the chart | The chart company, and the agency | Sent, arrived or stuck, with the chart's own proof |
| Side by side | Finishes in ADAPT, then places each section in the chart | The agency, after reading its chart contract | Each section, ready to place, and a tick when it's placed |
| Files after the sync | Works in the chart as usual | The agency | Checks after the visit, labeled that way |

The made-up agency runs side by side first, because it needs nobody's yes. ADAPT never logs in with a clinician's password, on any route (HH-638). Until counsel, the chart company and the agency say a signature in ADAPT can stand, the clinician signs in the chart (HH-636).

## No signal

The visit, the forms and the rules already on the device keep working (HH-642). Facts from other people show how old they are. A finished visit waits on the device, marked as waiting, and is never deleted before it's sent. If the same visit comes in twice, both stay and the clinician picks (HH-643, screens CONFLICT and RECONNECT). A supervisor can't pick for them.

## When a part of it is down

| What's down | What still works | What the clinician sees |
|---|---|---|
| The drafting model | Entries, rule checks, review, signing | Drafting is off, said before the visit. They fill in the sections (HH-650) |
| The second check | Everything but drafted sentences | Their own words in each section |
| The rule library | Entry, drafting, review | Which checks couldn't run, by name |
| The chart connection | Everything up to signing | Waiting, with the time it last tried |
| The device's signal | Everything already on it | Ages on anything from someone else |

## What it costs to run

For made-up patients, one practice visit is six live checks on the small model and one draft on the larger one. 300 a month comes to about 23 dollars (the document, page 65). Every call writes an AI call record (REC-35), and practice stops at 90 dollars in a month (HH-719). If the small model can't do the live checks, 300 visits cost about 63 dollars, so that gets tested first.

## How it gets tested

Everything runs against the made-up agency. patients/*-visit-entries.jsonl has what each clinician tapped, typed or said on 21,676 visits. answer-key/adapt-expected.jsonl has, for each visit, the clean meaning of every line, the section it belongs in, where it came from, which numbers were corrected out loud and what ADAPT should ask.

| What's measured | How | What stops the build |
|---|---|---|
| Right section | Each line against the key | Under the target the clinical lead sets before the first run |
| Right origin | Each line against the key | The same |
| Nothing made up | Every sentence has an entry, and 100 invented sentences are planted | One gets through |
| No number, side or not changed | Compared by plain code | One gets through |
| The right questions | Against the 2,806 the key says to ask | A gap nobody asks about, or a leading question |
| Quiet on complete visits | Questions asked on visits with nothing missing | More than 2 in 10 of one kind |
| Scores before the comparison | The recording of the screen | The comparison shows first, once |

Real accents, real noise and whether it saves time can't be tested on made-up visits. Time gets measured with the first contract (HH-649).

## Still open

- Still to draw: how each line is known, words not sorted yet, sections opened before signing, the brief, and any visit that isn't a nursing visit (DSG-01 to DSG-04).
- Whether a signature in ADAPT can stand in the chart. Counsel, the chart company and the agency each have a say.
- What an approved partner may write back into Homecare Homebase isn't published (O21, DEP01).
- The passing marks for right section and right origin. The clinical lead sets them before the first scored run.
- How well it hears a real accent in a noisy room. Made-up dictation is text, so sound gets its first test with people reading made-up visits out loud.

## Requirements that live here

HH-625 to HH-650. Full text, tests and status are in registers/REQUIREMENTS.csv.
