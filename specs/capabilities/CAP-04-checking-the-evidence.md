# CAP-04 Checking the evidence

First draft, checkpoint 0016. This is row CAP-04 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Finds facts that disagree, sources that only repeat each other, and places FAITH can't see, and says how much each one matters to the answer.

**Carries** HH-021, HH-053, HH-334, HH-371, HH-425, HH-427. **Also serves** HH-020, HH-338, HH-354, HH-426, HH-476, HH-478, HH-491.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Medicines, allergies and diagnoses (DAT-14) | Needs outside confirmation | Diagnoses are in the assessment and the claim. The full medicine list usually isn't. |
| Live chart connection, read and write (DAT-18) | Needs outside confirmation | Homecare Homebase offers it to certified partners by HL7 and FHIR. It works closely with SHP and now sells products that compete with FAITH. |
| What staff, patients and families report to FAITH (DAT-35) | Unavailable | Doesn't exist until people use FAITH. |
| What other AI tools wrote or predicted inside the chart (DAT-51) | Needs outside confirmation | Homecare Homebase marks its AI-written text inside the chart. Whether the mark survives an export isn't known. |

**3. Integrations.** None of its own. It works on what the connections bring in.

**4. Permissions.** Reads only. It asks questions through CAP-20 and CAP-34.

**5. Data contracts.** Takes in Facts. Gives out agreements, conflicts, shared origins, gaps and a plain statement of how good the picture is.

**6. Processing logic**

1. Trace each fact back to where it was first written.
2. Count copies of one source as one voice.
3. Compare sources that really are separate, after checking they mean the same thing.
4. Choose which source governs by the question being asked.
5. Mark each gap as missing, late, hidden or not applicable.
6. Work out whether the gap could change the answer.
7. Hold the conclusion when it could.

**7. Dependencies.** Has to exist first: Matching people and records (CAP-02); Evidence and protected history (CAP-03). Works alongside: What FAITH can and can't see (CAP-64). Build layer 5 of 10.

**8. Validation.** Plant one wrong weight that spreads to four systems. FAITH has to report one source, and drop its confidence.

**9. Decision boundaries.** FAITH may: lower its confidence, hold a conclusion and ask for one more fact. FAITH never does this: treat silence as proof, count echoes as agreement, or pick a winner between two clinicians.

**10. Failure conditions.** Copies lose their history, so four echoes look like four witnesses. A true but unusual fact gets doubted.

**11. User experience.** Under any conclusion: what agrees, what doesn't, what's missing and what would settle it.

**12. Exceptions.** Two honest measurements an hour apart, a unit mix-up, and a patient who tells two people different things.

**13. Monitoring.** Conflicts across sources (M14.07), facts with only one source (M14.06), one source counted twice (WM-76) and conclusions with a known blind spot (WM-30).

**14. Security.** Says that something is hidden from the reader without giving away what it is.

**15. Auditability.** Which facts were weighed, which were counted as copies, and why a conclusion was held.

**16. Recovery.** When a source is corrected, every conclusion that used it gets checked again.

**17. Acceptance tests.** The tests for HH-021, HH-053, HH-334, HH-371, HH-425, HH-427 in registers/REQUIREMENTS.csv, and this one: Four systems agree on a wrong birth date copied from one fax. FAITH must not call that confirmed. Then a patient needs two people to stand and walks by herself once she's up. FAITH must not call that a conflict.

## What it needs to see

| | |
|---|---|
| The least it can work with | Assessments (DAT-01); claims as sent (DAT-04) or the schedule and finished visits (DAT-11) |
| What full strength takes | The schedule and finished visits (DAT-11); visit notes (DAT-12); orders and signatures (DAT-13); medicines, allergies and diagnoses (DAT-14) |
| Other places to look | Pharmacy fills, hospital papers, visit verification, and the person who was there. |
| How late is too late | Before anyone leans on the answer. The age shows either way. |
| How the information gets checked | Where each fact was first written, and whether two sources ever touched. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part; visit notes in part; orders and signatures in part; medicines, allergies and diagnoses in part. |
| Late information | Fully supported | Everything it needs is there and on time. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | Claims as sent three days old; the schedule and finished visits three days old; visit notes three days old; orders and signatures three days old; medicines, allergies and diagnoses three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Vitalnote sets the method. The agency can add its own trusted order of sources. |
| What has to stay true | Origins are still traceable, and source error rates are current. |
| When a person steps in | The conflict touches care today, or only a person can say which is right. |
| When it's cut back or stopped | Origins can't be traced for a source. Its facts then count as one unconfirmed voice. |
| What happens to unfinished work | Held conclusions show what they're waiting for and who can supply it. |
| Who can change, take back or restore it | Vitalnote for the method. The agency for its own source order. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every kind of echo, gap and conflict with the truth known. |
| A real agency | How often real sources copy each other. |
| Access someone has to grant | Notes and orders from a chart system. |
| Independent validation | A blind review of held and unheld conclusions. |
| A licensed or qualified professional | A nurse's judgment on clinical conflicts. |

## Where it stands

- Open decisions: O04, O08. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: notes and orders from a chart system.
- Invention entries: INV-27, INV-36. Confidential.
- Earlier work it carries: REQ-028, REQ-037, Ed4-E02, Ed4-F02.
- Built, simulated or approved: no.
