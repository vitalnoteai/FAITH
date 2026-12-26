# CAP-63 One picture of health care

First draft, checkpoint 0015. This is row CAP-63 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Holds FAITH's own way of describing people, places, care, coverage, money and work, and translates every source into it without losing what the source said.

**Carries** HH-420 to HH-424, HH-426, HH-476. **Also serves** HH-004, HH-161, HH-413, HH-425.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Medicines, allergies and diagnoses (DAT-14) | Needs outside confirmation | Diagnoses are in the assessment and the claim. The full medicine list usually isn't. |
| OASIS specifications and the CMS validation tool (DAT-25) | Verified | Public and final for version E2. |
| Lab, imaging and diagnostic results (DAT-50) | Needs outside confirmation | Results usually reach the ordering office first. Meaning can get lost between systems, even on the same vendor. |
| What other AI tools wrote or predicted inside the chart (DAT-51) | Needs outside confirmation | Homecare Homebase marks its AI-written text inside the chart. Whether the mark survives an export isn't known. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |

**3. Integrations.** None of its own. Every connector translates into it.

**4. Permissions.** A terminology owner approves each match between a source's word and FAITH's. Nobody edits a source's words.

**5. Data contracts.** Forty-seven kinds of thing (registers/DATA-MODEL.csv), thirty code sets (registers/TERMINOLOGY.csv) and a Translation record for every match.

**6. Processing logic**

1. Keep the source's words and code.
2. Find the standard code, and say whether it means exactly the same thing.
3. Keep the vendor's own field when nothing fits.
4. Mark what kind of statement it is: seen, stated, inferred, predicted or proved.
5. Tie it to the right person, visit and place.
6. Save every step, so it can be walked back.

**7. Dependencies.** Has to exist first: Evidence and protected history (CAP-03). From outside: licensed code sets and standards (DEP16). Build layer 3 of 10.

**8. Validation.** Send the same visit through three charts that use different words. All three have to mean the same thing at the end, with each original still readable.

**9. Decision boundaries.** FAITH may: translate with approved matches, and hold what doesn't fit. FAITH never does this: throw a field away because it has no home, round off a meaning, or change the original.

**10. Failure conditions.** Two vendors use one word for two things. A unit is missing. A code set changes in October, and old records get read by the new one.

**11. User experience.** The source's words and FAITH's side by side, with how close the match is.

**12. Exceptions.** Handwriting, local abbreviations, a diagnosis written only in words, a value with no unit, and text an AI wrote.

**13. Monitoring.** Translations that changed an answer (WM-88), facts that trace to a source (M14.05) and a weekly count of fields that don't fit anywhere yet.

**14. Security.** A translated fact keeps every limit the original had, substance use records included.

**15. Auditability.** Each match, its version, who approved it and every answer that used it.

**16. Recovery.** Fix the match, translate the originals again and recheck every answer that changed.

**17. Acceptance tests.** The tests for HH-420 to HH-424, HH-426, HH-476 in registers/REQUIREMENTS.csv, and this one: One system says a wound is 4 by 3 with no unit. Another says 4 centimeters long. FAITH may not fill in the first one's unit. It asks.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | OASIS specifications (DAT-25) |
| Other places to look | Whoever publishes the code set. |
| How late is too late | Before the start date of each new code set. |
| How the information gets checked | A person who does that work reads both versions. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Vitalnote's terminology owner, with a clinician for clinical terms and a biller for billing codes. |
| What has to stay true | Code sets are current and licensed, and every match is inside its recheck date. |
| When a person steps in | A match isn't exact, and the difference could change care or money. |
| When it's cut back or stopped | A code set expires, or a source starts using a code in a new way. |
| What happens to unfinished work | Records stay in the source's own words, marked as not translated yet. |
| Who can change, take back or restore it | The terminology owner and a second person who does that work. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Any number of charts that say the same thing differently, with the truth known. |
| A real agency | The odd words and habits of a real agency. |
| Access someone has to grant | Vendor field lists. |
| Independent validation | A second terminologist checks a sample without seeing the first answer. |
| A licensed or qualified professional | Clinicians and coders for meaning. Counsel and licensors for code sets. |

## Where it stands

- Open decisions: O04, O05, O21. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: vendor field lists.
- Earlier work it carries: REQ-016, REQ-104, REQ-111, DOC-04, Ed4-P02.
- Built, simulated or approved: no.
