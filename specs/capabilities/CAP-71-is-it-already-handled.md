# CAP-71 Is it already handled?

First draft, checkpoint 0016. This is row CAP-71 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Checks whether work somebody already did really covers this problem, so nobody does it twice and nobody is told it's fine when it isn't.

**Carries** HH-478, HH-481, HH-482. **Also serves** HH-006, HH-007, HH-371, HH-386, HH-431, HH-433, HH-444.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Medicines, allergies and diagnoses (DAT-14) | Needs outside confirmation | Diagnoses are in the assessment and the claim. The full medicine list usually isn't. |
| Live chart connection, read and write (DAT-18) | Needs outside confirmation | Homecare Homebase offers it to certified partners by HL7 and FHIR. It works closely with SHP and now sells products that compete with FAITH. |
| Fax, phone and text delivery records (DAT-21) | Inferred | They show a send. They don't show that the right person read it. |

**3. Integrations.** Notes, orders, messages and receipts from every connected system, and the person who did the work.

**4. Permissions.** Reads. Closing anything follows the rule for that kind of problem.

**5. Data contracts.** Takes in the problem and any work that might have dealt with it. Gives out six answers and a verdict: reaches it, reaches part, doesn't, or can't tell (REC-14).

**6. Processing logic**

1. Name the exact risk.
2. Gather everything done that might touch it.
3. Ask whether it was this risk.
4. Put both on one line by when they happened.
5. Check that nothing was left out.
6. Check who did it and whether they could settle it.
7. Look for proof that someone saw it or said it.
8. Look for anything since then that would undo it.
9. Any no or can't tell keeps it open.
10. Set a time to ask again.

**7. Dependencies.** Has to exist first: Matching people and records (CAP-02); Checking the evidence (CAP-04); The twins (CAP-11). Works alongside: Finding and closing gaps (CAP-14); Triage (CAP-19); Is it real? (CAP-44). Build layer 7 of 10.

**8. Validation.** Two hundred pairs of a problem and an earlier fix, a third of them traps, judged by three clinicians first. FAITH may never call a trap handled.

**9. Decision boundaries.** FAITH may: mark earlier work as covering a problem when all six answers are yes, and leave a required notice in place. FAITH never does this: use its own confidence as an answer, count a guess as seen, or let news that came late reopen something that was already right.

**10. Failure conditions.** The note says medicines reviewed and nothing else. The clock on the tablet was wrong. Two patients share a last name and one got the fix.

**11. User experience.** Handled Thursday at 9:40 by Dana, RN, who saw both bottles. Or: Dana's visit came before this fill.

**12. Exceptions.** The fix happened somewhere FAITH can't see, two people each did half, and the patient fixed it herself.

**13. Monitoring.** Already handled, checked by a person (WM-104), problems closed too soon (WM-98) and work handled somewhere else (WM-93).

**14. Security.** It shows that something was done and by which role. A name shows only to people who need it.

**15. Auditability.** All six answers with their evidence, and every later change.

**16. Recovery.** When one answer proves wrong, open the problem again and check every other one it settled the same way.

**17. Acceptance tests.** The tests for HH-478, HH-481, HH-482 in registers/REQUIREMENTS.csv, and this one: Tell FAITH it's 99 percent sure. The daughter threw out old bottles, and both new pills are still in the organizer. It has to stay open.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | The schedule and finished visits (DAT-11); visit notes (DAT-12); orders and signatures (DAT-13); medicines, allergies and diagnoses (DAT-14); fax, phone and text receipts (DAT-21) |
| Other places to look | The person who did the work, by phone. |
| How late is too late | Before FAITH calls anything handled. |
| How the information gets checked | A clinician reads a sample against the six questions. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old; visit notes in part, and a day old; orders and signatures in part, and a day old; medicines, allergies and diagnoses in part, and a day old. |
| Late information | Degraded | The schedule and finished visits two days late; visit notes two days late; orders and signatures two days late; medicines, allergies and diagnoses two days late. |
| A copy of the chart's database | Partly supported | The schedule and finished visits a few hours behind; visit notes a few hours behind; orders and signatures a few hours behind; medicines, allergies and diagnoses a few hours behind. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | The schedule and finished visits three days old; visit notes three days old; orders and signatures three days old; medicines, allergies and diagnoses three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The person who owns the closing rule for that kind of problem. |
| What has to stay true | The times are right, or marked as doubtful. |
| When a person steps in | Any can't tell on something that could hurt someone. |
| When it's cut back or stopped | A trap gets through. That kind of problem goes back to a person until it's fixed. |
| What happens to unfinished work | It stays open with the missing answer named. |
| Who can change, take back or restore it | The closing rule owner, with a clinician. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Fixes that reach, half reach and miss, with news in every order. |
| A real agency | How much a real note says. |
| Access someone has to grant | Notes, messages and fill dates. |
| Independent validation | A clinician who checks a sample. |
| A licensed or qualified professional | Clinicians on what counts as proof for each kind. |

## Where it stands

- Open decisions: O04, O48. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: notes, messages and fill dates.
- Invention entries: INV-40, INV-41. Confidential.
- Earlier work it carries: REQ-017, Ed4-02, Ed4-H06.
- Built, simulated or approved: no.
