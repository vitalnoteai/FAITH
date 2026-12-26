# CAP-14 Finding and closing gaps

First draft, checkpoint 0016. This is row CAP-14 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Finds the difference between what is and what should be, then finds the smallest honest fix, and keeps fixes to the record apart from fixes to care.

**Carries** HH-006, HH-007, HH-022, HH-023. **Also serves** HH-021, HH-095, HH-376, HH-429, HH-478, HH-482, HH-505.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Medicines, allergies and diagnoses (DAT-14) | Needs outside confirmation | Diagnoses are in the assessment and the claim. The full medicine list usually isn't. |
| Readings from home monitors and connected devices (DAT-44) | Needs outside confirmation | One monitoring company already exchanges vital signs with two home health charts. |
| Lab, imaging and diagnostic results (DAT-50) | Needs outside confirmation | Results usually reach the ordering office first. Meaning can get lost between systems, even on the same vendor. |

**3. Integrations.** Whichever system holds the fix.

**4. Permissions.** Finding is automatic. Each fix goes through the authority for that kind of action.

**5. Data contracts.** Takes in a needed state, the actual state and the evidence. Gives out a gap with its kind, the smallest set of fixes that closes it, and the proof that would show it's closed.

**6. Processing logic**

1. Sort the gap: evidence, care, authority or resources.
2. List only fixes that are true and allowed.
3. Find the smallest set that closes it.
4. Say so when nothing honest can.
5. Name the proof before the work starts.
6. Watch for that proof.
7. Reopen when the ground under it changes.
8. Ask CAP-64 whether the answer could have been seen at all, before calling anything missing.
9. Before closing, ask the six questions in CAP-71.

**7. Dependencies.** Has to exist first: Checking the evidence (CAP-04); The rule library (CAP-07); The twins (CAP-11); The matrix (CAP-13); What FAITH can and can't see (CAP-64). Works alongside: Authority (CAP-28). Build layer 8 of 10.

**8. Validation.** On small cases, compare with every possible combination checked one by one. On large ones, compare with what experts choose.

**9. Decision boundaries.** FAITH may: find the gap, propose the fix and close it when the proof arrives. FAITH never does this: close on a click, fix a care problem with paperwork, or paper over a visit that didn't happen.

**10. Failure conditions.** The smallest fix is one nobody can do in time. A gap closes on the wrong proof. Two fixes undo each other.

**11. User experience.** What's missing, the shortest honest way to close it and how you'll know it worked.

**12. Exceptions.** No fix exists, two fixes are equally small, or the patient has refused.

**13. Monitoring.** Closures that didn't hold (M14.10), time to a verified fix (M19.13), false flags (M26.03) and gaps closed with evidence that already existed (M13.10).

**14. Security.** A fix can't expose a protected source or another patient.

**15. Auditability.** The gap, the options set aside, the proof and every reopening.

**16. Recovery.** Recheck every closed gap that leaned on a source found to be wrong.

**17. Acceptance tests.** The tests for HH-006, HH-007, HH-022, HH-023 in registers/REQUIREMENTS.csv, and this one: A note says the wound was measured and no number exists. FAITH has to ask the nurse and never suggest a number.

## What it needs to see

| | |
|---|---|
| The least it can work with | Assessments (DAT-01) |
| What full strength takes | The schedule and finished visits (DAT-11); visit notes (DAT-12); orders and signatures (DAT-13); medicines, allergies and diagnoses (DAT-14) |
| Other places to look | The person who made the visit, the pharmacy and the doctor's office. |
| How late is too late | While the fix can still help. FAITH works that out for each gap. |
| How the information gets checked | The proof each gap needs, named before anyone looks for it. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old; visit notes in part, and a day old; orders and signatures in part, and a day old; medicines, allergies and diagnoses in part, and a day old. |
| Late information | Degraded | The schedule and finished visits two days late; visit notes two days late; orders and signatures two days late; medicines, allergies and diagnoses two days late. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | The schedule and finished visits three days old; visit notes three days old; orders and signatures three days old; medicines, allergies and diagnoses three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Whoever owns the kind of fix. |
| What has to stay true | The rule and the evidence behind the gap are still current. |
| When a person steps in | Any fix that needs clinical judgment, or when nothing honest closes the gap. |
| When it's cut back or stopped | Closures get overturned more often than the agreed limit. |
| What happens to unfinished work | Open gaps keep their owner, their clock and their smallest known fix. |
| Who can change, take back or restore it | The agency for its closing rules, inside Vitalnote's minimum. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Known gaps with known smallest fixes. |
| A real agency | Which fixes people really use. |
| Access someone has to grant | Reading and writing in the chart. |
| Independent validation | A blind check of closed gaps. |
| A licensed or qualified professional | A clinician for care fixes. |

## Where it stands

- Open decisions: O04, O08. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: reading and writing in the chart.
- Actions it would carry out, none approved: ACT-24.
- Invention entries: INV-01, INV-02, INV-03. Confidential.
- Earlier work it carries: REQ-043, REQ-044, REQ-045, REQ-046, REQ-047, REQ-048, REQ-049, REQ-050, REQ-057, REQ-120, REQ-141, REQ-142, REQ-146, REQ-147, REQ-148, REQ-149, REQ-150, DOC-27, Ed4-02, Ed4-E06, Ed4-R02, M25.
- Built, simulated or approved: no.
