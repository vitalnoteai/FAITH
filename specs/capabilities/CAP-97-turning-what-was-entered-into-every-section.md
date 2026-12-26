# CAP-97 Turning what was entered into every section

First draft, checkpoint 0023. This is row CAP-97 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Takes what the clinician taps, types or says once, and sorts it into every section that visit needs, with where each line came from.

**Carries** HH-625, HH-627 to HH-629, HH-639, HH-640, HH-644 to HH-647. **Also serves** HH-004, HH-142, HH-316, HH-441, HH-053.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Medicines, allergies and diagnoses (DAT-14) | Needs outside confirmation | Diagnoses are in the assessment and the claim. The full medicine list usually isn't. |
| Referral packets and outside records (DAT-15) | Needs outside confirmation | Arrive by fax, portal or message. The agency can forward its own copies. |
| OASIS specifications and the CMS validation tool (DAT-25) | Verified | Public and final for version E2. |
| Patient registration: name, birth date, phones, address, language and contacts (DAT-54) | Needs outside confirmation | Every chart has to hold it, because nobody gets admitted without it. A standard admission message or patient record carries it where a live connection is allowed. The referral packet has an earlier copy, often with whatever number the hospital had. |

**3. Integrations.** Inside FAITH's own app on the work device. The microphone, for dictation only.

**4. Permissions.** The clinician on the visit. Nobody else can add a line to their draft.

**5. Data contracts.** Takes in entries with a time, a way (tap, type, dictate) and the words. Gives out sections, each line tied to its entry and its origin. The mock agency's visit-entries files have this shape.

**6. Processing logic**

1. Keep the entry exactly as given.
2. Split what was said into single facts.
3. Sort each fact into its area.
4. Mark the origin: seen, measured, done, told, or carried forward with its first date.
5. When a number was corrected out loud, keep the last one and show the first.
6. Write the section in plain words from those facts only.
7. Have a separate check match every sentence and every number to an entry.
8. Block any sentence with nothing under it.
9. Turn each empty section the visit needs into one question.

**7. Dependencies.** Has to exist first: Evidence and protected history (CAP-03); The rule library (CAP-07); Privacy, security and walls between customers (CAP-53). Works alongside: FAITH inside other software, on phones and offline (CAP-23); Documentation integrity (CAP-34); Checking the note while still in the home (CAP-98); Review, signature and into the chart (CAP-100). From outside: FAITH's own suppliers: hosting, AI models, texting, phone, fax, maps and drug information (DEP40). Build layer 4 of 10.

**8. Validation.** 30,000 spoken and typed entries in the made-up agency, scored line by line against the key: right section, right origin, no number changed.

**9. Decision boundaries.** FAITH may: sort, shorten and put into sentences what the clinician gave. FAITH never does this: add a finding, a number or a reason nobody entered, or fill an empty section.

**10. Failure conditions.** It drops a not. It hears fifteen as fifty. It puts what the daughter said in the nurse's mouth.

**11. User experience.** She talks while she packs up. The sections fill in, and two come back as questions before she reaches the door.

**12. Exceptions.** Words in another language, a noisy room, an aide's task list and a visit that wasn't finished.

**13. Monitoring.** Lines moved by the clinician, sentences blocked, numbers changed (which has to be zero) and questions nobody answered.

**14. Security.** Entries stay on the device until they're sent, locked. The AI company keeps nothing, by contract.

**15. Auditability.** The entry, the draft, the check and the final line, side by side.

**16. Recovery.** Rebuild any section from its entries.

**17. Acceptance tests.** The tests for HH-625, HH-627 to HH-629, HH-639, HH-640, HH-644 to HH-647 in registers/REQUIREMENTS.csv, and this one: Leave out one section on 100 visits and plant 100 invented sentences. All 100 sections come back as questions, and all 100 sentences are blocked.

## What it needs to see

| | |
|---|---|
| The least it can work with | Patient registration (DAT-54) |
| What full strength takes | Visit notes (DAT-12); medicines, allergies and diagnoses (DAT-14); referral packets and outside records (DAT-15); OASIS specifications (DAT-25) |
| Other places to look | The clinician's own words. |
| How late is too late | While the clinician is still in the home. |
| How the information gets checked | Every sentence is matched to an entry by a separate check. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Visit notes in part; medicines, allergies and diagnoses in part. |
| Late information | Fully supported | Everything it needs is there and on time. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Fully supported | Everything it needs is there and on time. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The director of nursing and a therapist lead, for clinical content. |
| What has to stay true | The check runs apart from the model that writes. |
| When a person steps in | A line can't be placed, or two entries disagree. |
| When it's cut back or stopped | One sentence reaches a clinician with nothing entered behind it. |
| What happens to unfinished work | The entries stay, and the clinician writes the sections by hand. |
| Who can change, take back or restore it | The clinical lead, with someone who didn't build it. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every visit in the made-up agency, in three ways of talking, with numbers corrected out loud. |
| A real agency | Whether it holds up with real accents and real noise. |
| Access someone has to grant | None beyond the agency's yes. |
| Independent validation | Clinicians who didn't build it write and score cases. |
| A licensed or qualified professional | A nurse signs off on the clinical content. |

## Where it stands

- Open decisions: O05, O08, O26. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: None beyond the agency's yes.
- Built, simulated or approved: no.
