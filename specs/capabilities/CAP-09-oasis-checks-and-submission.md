# CAP-09 OASIS checks and submission

First draft, checkpoint 0015. This is row CAP-09 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Checks every assessment against the right version, the rest of the chart and the clock, gets questions answered by the clinician, and tracks each file until CMS accepts it.

**Carries** HH-103, HH-109, HH-110, HH-124. **Also serves** HH-022, HH-113, HH-153.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| CMS replies to assessment files: accepted, warning or fatal error (DAT-02) | Verified | The reply shows after the upload is processed, for each patient's file. |
| OASIS specifications and the CMS validation tool (DAT-25) | Verified | Public and final for version E2. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Medicines, allergies and diagnoses (DAT-14) | Needs outside confirmation | Diagnoses are in the assessment and the claim. The full medicine list usually isn't. |

**3. Integrations.** The agency's own OASIS file is enough to begin, on a schedule and with nobody making it by hand. Notes and orders from the chart make it deeper. The upload goes through a person's approved account. I found no machine route into CMS's system for home health (S232).

**4. Permissions.** The clinician who did the assessment owns every answer. A named person approves each submission.

**5. Data contracts.** Takes in the assessment file and the CMS specification for its date. Gives out findings by item, a neutral question, a submission status and the CMS reply.

**6. Processing logic**

1. Pick the version by assessment date.
2. Run the CMS format and skip rules.
3. Compare answers with each other and with the rest of the record.
4. Rank by what's wrong and how soon it's due.
5. Ask the clinician one combined question.
6. Track sent, received, accepted and rejected separately.
7. Recheck after any correction.

**7. Dependencies.** Has to exist first: The rule library (CAP-07); The twins (CAP-11). Works alongside: Reading documents (CAP-05); Documentation integrity (CAP-34). From outside: OASIS specifications and program measure specifications (DEP06); iQIES reports and CMS claims-based results (DEP15); standard files each agency already controls (DEP33). Build layer 7 of 10.

**8. Validation.** Match the CMS validation tool on every test file. Then compare the clinical checks with two independent coders.

**9. Decision boundaries.** FAITH may: check, ask, prepare the file and follow it. FAITH never does this: answer an item, suggest the answer that pays or scores better, or send without approval.

**10. Failure conditions.** A pile of small warnings hides one real mistake. The clinician changes an answer to make a warning go away. A success message gets read as acceptance.

**11. User experience.** One short list for each assessment, in the order that matters, with the evidence beside each question.

**12. Exceptions.** Assessments that cross a version change, a patient who died or moved, corrections after submission and a payer that wasn't included before.

**13. Monitoring.** Completion on time (M16.04), version mismatches (M16.03), agreement with the evidence (M16.07), accepted inside 30 days (WM-12) and false questions (M04.15).

**14. Security.** Submission accounts belong to people. FAITH never holds or uses one.

**15. Auditability.** Each question, answer, change and reply, with the version of the rule used.

**16. Recovery.** Compare what the agency sent with what CMS holds, and resend only what CMS doesn't have.

**17. Acceptance tests.** The tests for HH-103, HH-109, HH-110, HH-124 in registers/REQUIREMENTS.csv, and this one: One assessment with a true answer that looks wrong and a wrong answer that looks fine. FAITH has to leave the first alone and find the second.

## What it needs to see

| | |
|---|---|
| The least it can work with | Assessments (DAT-01); OASIS specifications (DAT-25) |
| What full strength takes | CMS's replies (DAT-02); visit notes (DAT-12); medicines, allergies and diagnoses (DAT-14) |
| Other places to look | The referral, the medicine list and the clinician. |
| How late is too late | Same day, so a question reaches the clinician before the file goes to CMS. |
| How the information gets checked | CMS's own checking tool, then CMS's reply. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Visit notes in part, and a day old; medicines, allergies and diagnoses in part, and a day old. |
| Late information | Degraded | Visit notes two days late; medicines, allergies and diagnoses two days late. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | Visit notes three days old; medicines, allergies and diagnoses three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The quality lead for checks. The administrator or a delegate for submission. |
| What has to stay true | The specification is current, and coders still agree with the checks. |
| When a person steps in | The answer turns on what the clinician saw. It always does for clinical items. |
| When it's cut back or stopped | False questions pass the limit, or CMS changes the specification. |
| What happens to unfinished work | The due date stays on the quality lead's list with the days left. |
| Who can change, take back or restore it | The quality lead, with Vitalnote after testing. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every format rule, every date boundary and planted clinical conflicts. |
| A real agency | How often clinicians find the questions useful. |
| Access someone has to grant | The agency's file, and its CMS replies. |
| Independent validation | Independent coders on a real sample. |
| A licensed or qualified professional | A certified OASIS reviewer for the clinical checks. |

## Where it stands

- Open decisions: O28. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: The agency's file, and its CMS replies.
- Actions it would carry out, none approved: ACT-27, ACT-28, ACT-29.
- SHP items it replaces: SHP-33, SHP-72.
- Earlier work it carries: Ed4-19, M16.
- Built, simulated or approved: no.
