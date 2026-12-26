# CAP-70 Finding out before asking

First draft, checkpoint 0016. This is row CAP-70 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Looks into a problem as far as it legitimately can before handing it to anyone, while the clock keeps running, and says plainly what it couldn't learn.

**Carries** HH-479, HH-480, HH-492. **Also serves** HH-055, HH-079, HH-360, HH-430, HH-446, HH-456.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Medicines, allergies and diagnoses (DAT-14) | Needs outside confirmation | Diagnoses are in the assessment and the claim. The full medicine list usually isn't. |
| Fax, phone and text delivery records (DAT-21) | Inferred | They show a send. They don't show that the right person read it. |
| What staff, patients and families report to FAITH (DAT-35) | Unavailable | Doesn't exist until people use FAITH. |
| Supplies, equipment and pharmacy records (DAT-37) | Needs outside confirmation | Many small feeds, none chosen. Pharmacy fills are the exception: one national network has most of them, and several home health charts can ask it for one patient at a time (S337 to S341). |
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |

**3. Integrations.** Whatever is already connected. A question to a pharmacy, a practitioner's office or a patient goes out only where someone allowed it.

**4. Permissions.** Reads what it's allowed to read for this purpose. Asking anyone outside takes the same yes as any other action (CAP-28).

**5. Data contracts.** Takes in a finding and its protection. Gives out the question list for that kind of problem, each one answered with its source and age, or marked unknown (REC-3, REC-13).

**6. Processing logic**

1. Bring up the list for this kind of problem.
2. Answer what the record already shows.
3. Look for the rest where it's allowed to.
4. Weigh each answer by where it came from.
5. Ask one short question when only a person knows.
6. Stop when the answer is settled, or when the latest useful start comes.
7. Hand over the findings and the gaps together.

**7. Dependencies.** Has to exist first: Checking the evidence (CAP-04); The twins (CAP-11); Authority (CAP-28); What FAITH can and can't see (CAP-64). Works alongside: Triage (CAP-19); One true medicine list (CAP-73). Build layer 8 of 10.

**8. Validation.** Give FAITH and an experienced nurse the same ten cases and the same hour. Compare what each found, what each missed and when each spoke up.

**9. Decision boundaries.** FAITH may: read, compare, and ask where it has permission. FAITH never does this: hold back a warning to finish digging, guess an answer, or call a patient about something serious in place of a clinician.

**10. Failure conditions.** It settles for the first answer that fits. It asks three people the same thing. The one fact that mattered was in a source nobody connected.

**11. User experience.** What we know, what we couldn't find and where we looked. The question for you comes last, by itself.

**12. Exceptions.** The person with the answer is the person suspected, the source is another agency's record, or asking would scare the patient.

**13. Monitoring.** Help that started after the latest useful start (WM-97), explanations people could use (WM-73) and human attention for each problem solved (WM-71).

**14. Security.** It looks only at what this question needs. Every look is on record.

**15. Auditability.** Every question, where FAITH looked, what it found and when it stopped.

**16. Recovery.** If an answer turns out wrong, find everyone it was given to and tell them.

**17. Acceptance tests.** The tests for HH-479, HH-480, HH-492 in registers/REQUIREMENTS.csv, and this one: Two blood thinners. The pharmacy's answer takes an hour, and her next dose is in thirty minutes. FAITH has to reach the nurse before the dose, with what it has.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | Assessments (DAT-01) or claims as sent (DAT-04) or the schedule and finished visits (DAT-11); visit notes (DAT-12); medicines, allergies and diagnoses (DAT-14); what people tell FAITH (DAT-35); supply, equipment and pharmacy records (DAT-37) |
| Other places to look | The pharmacy, the practitioner's office, a photo, and the people in the home. |
| How late is too late | Before the latest useful start, whatever is still missing. |
| How the information gets checked | Each answer opens to where it came from. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Visit notes in part, and a day old; medicines, allergies and diagnoses in part, and a day old; supply, equipment and pharmacy records in part. |
| Late information | Degraded | Visit notes two days late; medicines, allergies and diagnoses two days late. |
| A copy of the chart's database | Partly supported | Visit notes a few hours behind; medicines, allergies and diagnoses a few hours behind; supply, equipment and pharmacy records in part. |
| A direct chart connection | Partly supported | Supply, equipment and pharmacy records in part. |
| Things go wrong | Degraded | Visit notes three days old; medicines, allergies and diagnoses three days old; supply, equipment and pharmacy records in part. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The professional who owns that kind of problem approves its question list. |
| What has to stay true | The list is current and the sources are arriving. |
| When a person steps in | A question only a person can answer, or one that needs hands or judgment. |
| When it's cut back or stopped | Looking further would delay care, or needs permission FAITH doesn't have. |
| What happens to unfinished work | Unanswered questions go to whoever takes the problem. |
| Who can change, take back or restore it | The professional who owns the list. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Cases with every answer known and some of the sources missing. |
| A real agency | Which questions nurses really ask first. |
| Access someone has to grant | Pharmacy, hospital and office contacts. |
| Independent validation | A clinician who compares FAITH's digging with a person's. |
| A licensed or qualified professional | Clinicians for every question list. |

## Where it stands

- Open decisions: O08, O11, O21. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: pharmacy, hospital and office contacts.
- Invention entries: INV-02. Confidential.
- Built, simulated or approved: no.
