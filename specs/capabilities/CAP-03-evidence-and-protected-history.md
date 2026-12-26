# CAP-03 Evidence and protected history

First draft, checkpoint 0015. This is row CAP-03 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Keeps every fact with where it came from, when it was true, when it was written down and what replaced it, so anyone allowed to can rebuild what FAITH knew at any moment.

**Carries** HH-004, HH-061, HH-083, HH-353, HH-354, HH-397. **Also serves** HH-065, HH-134, HH-159, HH-338, HH-424, HH-431.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Live chart connection, read and write (DAT-18) | Needs outside confirmation | Homecare Homebase offers it to certified partners by HL7 and FHIR. It works closely with SHP and now sells products that compete with FAITH. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |

**3. Integrations.** Fed by every connection. Exports a complete, checkable record for a review or a legal request.

**4. Permissions.** Anyone can add. Nobody can change or remove. Taking patient data out at the end of a contract is a separate approved job.

**5. Data contracts.** Holds Facts, Rules, Findings, Options, Permissions, Actions, Results, Predictions, Messages, Connections, Translations and Matches, the twelve shared records in specs/07. Every one points to its evidence.

**6. Processing logic**

1. Store the original and the fact drawn from it.
2. Record up to eleven times, from when it happened to when the result was proved, and mark any the source didn't give.
3. Put a correction beside the original.
4. Give each fact an expiry or a recheck date.
5. Answer what was known on this date with only what had arrived by then.

**7. Dependencies.** Has to exist first: Privacy, security and walls between customers (CAP-53). Works alongside: Matching people and records (CAP-02). Build layer 2 of 10.

**8. Validation.** Pick 100 past conclusions at random and rebuild each one from the stored facts and versions. All 100 have to come out the same.

**9. Decision boundaries.** FAITH may: mark a fact as old, replaced or disputed. FAITH never does this: delete, edit or reorder history, or show an old fact as current.

**10. Failure conditions.** A correction overwrites the original. A clock is wrong. History grows too slow to search. A copy outside the protected store gets changed.

**11. User experience.** Every number opens to its source, and a slider shows the record as it stood on any date.

**12. Exceptions.** Corrections that arrive months late, records with no time on them, a legal hold and a patient's request to amend the record.

**13. Monitoring.** Decisions that can be rebuilt (M14.13), statements that trace to a source (M14.05) and changes with no explanation (WM-46).

**14. Security.** The store sits apart from the people and parts it judges. Vitalnote staff can't change a customer's history.

**15. Auditability.** The store is the audit record. Reading it is logged too.

**16. Recovery.** Restore from a protected copy, then prove nothing changed by checking the fingerprints in order.

**17. Acceptance tests.** The tests for HH-004, HH-061, HH-083, HH-353, HH-354, HH-397 in registers/REQUIREMENTS.csv, and this one: Change one old value directly in the database. The next check has to find it and name the row.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | FAITH's own records (DAT-38) |
| Other places to look | The source itself, if a stored copy fails its check. |
| How late is too late | Nothing is too late to keep. FAITH marks when it arrived. |
| How the information gets checked | Fingerprints, in order, against a protected copy. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Nobody turns this off. The agency decides who may read what. |
| What has to stay true | Fingerprints check out, clocks agree and copies match. |
| When a person steps in | A legal hold, a request to amend a record, or a contract ending. |
| When it's cut back or stopped | Fingerprints don't match. New conclusions stop until the reason is known. |
| What happens to unfinished work | New facts wait in order and get added once the store is sound. |
| Who can change, take back or restore it | Vitalnote and an outside reviewer together. A single administrator can't. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Rebuilding any past day exactly, and catching a planted change. |
| A real agency | How long search takes with years of real records. |
| Access someone has to grant | Version history from chart vendors (DEP26). |
| Independent validation | A security test aimed at changing history. |
| A licensed or qualified professional | Counsel, on how long to keep what. |

## Where it stands

- Open decisions: O37. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: version history from chart vendors (DEP26).
- Earlier work it carries: REQ-013, REQ-017, REQ-018, REQ-019, REQ-020, REQ-024, REQ-029, REQ-030, REQ-078, REQ-131, DOC-17, Ed4-P07, Ed4-P03.
- Built, simulated or approved: no.
