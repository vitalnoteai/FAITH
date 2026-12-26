# CAP-11 The twins

First draft, checkpoint 0018. This is row CAP-11 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Keeps a living model of each patient, the agency, its money, the rules around it and the outside world, with what is, what's needed and what's possible held apart.

**Carries** HH-010, HH-019, HH-020, HH-045, HH-068, HH-493, HH-600. **Also serves** HH-049, HH-202, HH-353, HH-420, HH-428, HH-431, HH-534.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |
| Payments and remittances (835) (DAT-06) | Verified | One national format. A Medicare file stays in the mailbox only 14 days. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Medicines, allergies and diagnoses (DAT-14) | Needs outside confirmation | Diagnoses are in the assessment and the claim. The full medicine list usually isn't. |
| Policies, organization chart, delegated authority and ownership (DAT-32) | Inferred | Required by rule in some form. Quality varies. |
| Records from hospitals and other providers, found through national networks (DAT-42) | Needs outside confirmation | Several chart companies already belong to one. A search has to be for treatment and has to name the agency. Hospitals choose what comes back. |
| A patient's Medicare claims history from every provider (DAT-43) | Needs outside confirmation | CMS has a program that shares it with treating providers. The page doesn't say whether home health agencies can join now. |
| Readings from home monitors and connected devices (DAT-44) | Needs outside confirmation | One monitoring company already exchanges vital signs with two home health charts. |
| Lab, imaging and diagnostic results (DAT-50) | Needs outside confirmation | Results usually reach the ordering office first. Meaning can get lost between systems, even on the same vendor. |
| Ambulance runs and lift assists (DAT-52) | Needs outside confirmation | A national format exists. When a crew helps someone up and leaves, the chart never hears about it unless the patient or family says so. |

**3. Integrations.** None of its own. It's fed by facts and rules, and it asks CAP-64 what could and couldn't be seen.

**4. Permissions.** Each view shows only what that person's job needs.

**5. Data contracts.** Takes in Facts and Rules. Gives out the state of each thing in seventeen separate conditions, each with evidence, age and certainty.

**6. Processing logic**

1. Attach each fact to the person, visit, order or dollar it's about.
2. Update only what the fact touches.
3. Keep need, evidence, orders, care, authorization and payment apart.
4. Hold several acceptable paths and the patient's own choices.
5. Mark what's unknown as unknown.
6. Keep what nobody was told about too, and bring it up when another decision needs it.
7. Hold what each person was told, and what they believe, inside the twin it's about. Communication gets no twin of its own (HH-600).

**7. Dependencies.** Has to exist first: Matching people and records (CAP-02); Evidence and protected history (CAP-03); Checking the evidence (CAP-04); The rule library (CAP-07). Build layer 6 of 10.

**8. Validation.** Start from the same facts in different orders and reach the same twin. Then ask clinicians whether the picture matches the case they were given.

**9. Decision boundaries.** FAITH may: update the picture and say what it doesn't know. FAITH never does this: fill a gap with an average, or let one condition stand in for another.

**10. Failure conditions.** An order gets read as care given. A paid claim gets read as proof of need. Two twins drift apart. Somebody was told Thursday, and the twin says Friday.

**11. User experience.** People rarely see a twin. They see what it means for them, and they can open it.

**12. Exceptions.** A patient between agencies, someone referred and not yet admitted, and a discharge that gets reversed. Someone who went to an emergency department two counties away, or whom an ambulance crew helped up and left at home.

**13. Monitoring.** Stale pictures (M14.11), cases FAITH can't assess (M14.14) and patients missing from the picture (M14.01).

**14. Security.** The patient's twin and the agency's twin are stored so one can't reveal the other.

**15. Auditability.** Every state with the facts and rule behind it.

**16. Recovery.** Rebuild any twin from its facts and compare it with the saved copy.

**17. Acceptance tests.** The tests for HH-010, HH-019, HH-020, HH-045, HH-068, HH-493, HH-600 in registers/REQUIREMENTS.csv, and this one: Give the billing twin a paid claim for a visit nobody made. The patient's twin must not show the visit.

## What it needs to see

| | |
|---|---|
| The least it can work with | Assessments (DAT-01) |
| What full strength takes | Claims as sent (DAT-04); the schedule and finished visits (DAT-11); visit notes (DAT-12); orders and signatures (DAT-13); medicines, allergies and diagnoses (DAT-14); policies and the organization chart (DAT-32) |
| Other places to look | Hospital papers, home monitors, lab results, ambulance runs and the family. |
| How late is too late | It depends on the decision. A wound needs today, and a margin can wait a month. |
| How the information gets checked | Several separate sources, and a person who has seen the patient. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old; visit notes in part, and a day old; orders and signatures in part, and a day old; medicines, allergies and diagnoses in part, and a day old. |
| Late information | Degraded | The schedule and finished visits two days late; visit notes two days late; orders and signatures two days late; medicines, allergies and diagnoses two days late. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | Claims as sent three days old; the schedule and finished visits three days old; visit notes three days old; orders and signatures three days old; medicines, allergies and diagnoses three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Vitalnote for the design. The agency for which twins it uses. |
| What has to stay true | Facts are current enough for the question asked. |
| When a person steps in | Two conditions conflict and the answer affects care. |
| When it's cut back or stopped | Rebuilt and saved copies don't match. |
| What happens to unfinished work | Anything that leans on a doubtful twin says so and waits. |
| Who can change, take back or restore it | Vitalnote, with testing. New twins can be added without new code. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Whole patients whose true condition is known at every hour. |
| A real agency | Whether the picture matches a real person at home. |
| Access someone has to grant | Live chart data. |
| Independent validation | A blind comparison by clinicians. |
| A licensed or qualified professional | A nurse or therapist for clinical meaning. |

## Where it stands

- Open decisions: O06, O24. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: live chart data.
- Invention entries: INV-05, INV-06. Confidential.
- Earlier work it carries: REQ-021, REQ-022, REQ-023, REQ-102, REQ-132, REQ-133, REQ-134, REQ-136, REQ-137, REQ-138, REQ-139, DOC-03, DOC-18, DOC-25, DOC-26, Ed4-15, Ed4-MAP, Ed4-E03, M14, M01.
- Built, simulated or approved: no.
