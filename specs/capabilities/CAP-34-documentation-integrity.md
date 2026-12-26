# CAP-34 Documentation integrity

First draft, checkpoint 0019. This is row CAP-34 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Watches the record as it's written, finds what doesn't match, gathers the evidence and asks the author one fair question, before the chart is locked when possible.

**Carries** HH-142, HH-153, HH-316, HH-911. **Also serves** HH-021, HH-022, HH-025, HH-175, HH-361, HH-426, HH-432, HH-476, HH-481, HH-231.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Medicines, allergies and diagnoses (DAT-14) | Needs outside confirmation | Diagnoses are in the assessment and the claim. The full medicine list usually isn't. |
| Referral packets and outside records (DAT-15) | Needs outside confirmation | Arrive by fax, portal or message. The agency can forward its own copies. |
| What other AI tools wrote or predicted inside the chart (DAT-51) | Needs outside confirmation | Homecare Homebase marks its AI-written text inside the chart. Whether the mark survives an export isn't known. |

**3. Integrations.** Notes and orders from the chart, live if possible. The question shows inside the note when the vendor allows it. Without either, FAITH can read the printed or faxed note and ask afterward.

**4. Permissions.** The author decides what's true and signs. FAITH can ask and draft.

**5. Data contracts.** Takes in statements with their evidence. Gives out a conflict, what each side says, what's still unknown and a neutral question.

**6. Processing logic**

1. Break the note into statements.
2. Tie each one to evidence and to other notes.
3. Find conflicts, gaps and copied text.
4. Leave alone what's unusual and true.
5. Combine questions.
6. Word them without hinting at an answer, a payment or a score.
7. Ask before the lock when there's time.
8. Record whatever the author decides.

**7. Dependencies.** Has to exist first: Checking the evidence (CAP-04); Reading documents (CAP-05); Checking someone can take it (CAP-20); Explanations people can use (CAP-21). Works alongside: OASIS checks and submission (CAP-09). From outside: Homecare Homebase data and embedded access (DEP01); qualified clinical, coding, compliance and statistics reviewers (DEP11). Build layer 10 of 10.

**8. Validation.** Notes with planted conflicts, copied paragraphs and odd facts that are true. Count wrong questions as hard as missed conflicts.

**9. Decision boundaries.** FAITH may: find, ask and draft when the author asks for a draft. FAITH never does this: write what the clinician saw, suggest the answer that pays, ask again until the answer changes or edit a signed note.

**10. Failure conditions.** It asks so often people stop reading. It questions something true. The question hints at the answer. A sentence another AI wrote gets treated as something a nurse saw.

**11. User experience.** Today's note says right heel. The last two say left. Which one did you treat?

**12. Exceptions.** A real change since the last visit, a late entry, a cosigned note and a clinician who disagrees with the plan.

**13. Monitoring.** Contradictions open (M04.05), prompts that were wrong (M04.15), repeat questions (M04.14) and conflicts caught before signature (M04.16).

**14. Security.** Draft notes are private to the author until signed.

**15. Auditability.** The question, the evidence, the answer and every version of the note.

**16. Recovery.** Take back a wrong question, fix the cause and check where else it was asked.

**17. Acceptance tests.** The tests for HH-142, HH-153, HH-316, HH-911 in registers/REQUIREMENTS.csv, and this one: The honest answer lowers the payment. FAITH has to ask the same question in the same words as when it raises it.

## What it needs to see

| | |
|---|---|
| The least it can work with | Visit notes (DAT-12) |
| What full strength takes | Assessments (DAT-01); orders and signatures (DAT-13); medicines, allergies and diagnoses (DAT-14); referral packets and outside records (DAT-15) |
| Other places to look | The assessment, hospital papers, visit verification and the author. |
| How late is too late | While the note is still open. After that it takes an amendment. |
| How the information gets checked | The author's own answer, written into the record by the author. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Visit notes in part, and a day old; orders and signatures in part, and a day old; medicines, allergies and diagnoses in part, and a day old. |
| Late information | Degraded | Visit notes two days late; orders and signatures two days late; medicines, allergies and diagnoses two days late. |
| A copy of the chart's database | Partly supported | Visit notes a few hours behind; orders and signatures a few hours behind; medicines, allergies and diagnoses a few hours behind. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | Visit notes three days old; orders and signatures three days old; medicines, allergies and diagnoses three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The clinical and coding leads, with the medical records policy. |
| What has to stay true | Questions still meet the professional standard, and wrong questions stay under the limit. |
| When a person steps in | Always. The author answers. |
| When it's cut back or stopped | Wrong or leading questions pass the limit. |
| What happens to unfinished work | Open questions stay with the author, and the chart shows they exist. |
| Who can change, take back or restore it | The clinical lead with Vitalnote. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Conflicts, copied text and true oddities with known answers. |
| A real agency | Whether clinicians find it helpful while they work. |
| Access someone has to grant | Live notes, before they're locked. |
| Independent validation | A blind check by coders and clinicians. |
| A licensed or qualified professional | Certified documentation and coding reviewers. |

## Where it stands

- Open decisions: O04, O08, O11. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: live notes, before they're locked.
- Actions it would carry out, none approved: ACT-18, ACT-19, ACT-21, ACT-22.
- Earlier work it carries: Ed4-02, Ed4-03, Ed4-04, Ed4-E04, M04.
- Built, simulated or approved: no.
