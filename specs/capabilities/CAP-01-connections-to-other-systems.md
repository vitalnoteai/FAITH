# CAP-01 Connections to other systems

First draft, checkpoint 0018. This is row CAP-01 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Brings in records from each outside system by a route the agency is allowed to give, keeps them exactly as received, and sends approved changes back where a system allows it.

**Carries** HH-003, HH-005, HH-158, HH-162, HH-164, HH-173, HH-405, HH-411, HH-412, HH-415, HH-457, HH-458, HH-474. **Also serves** HH-149, HH-213, HH-308, HH-325, HH-432, HH-436, HH-437, HH-453.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| The agency's own copy of its chart database (DAT-17) | Needs outside confirmation | Homecare Homebase has done this for some agencies, and consultants still help set it up. One public contract from 2014 gave a monthly extract on request and a full copy at the end. Who qualifies today, the price, whether notes are included and whether outside software may read it aren't public. |
| Live chart connection, read and write (DAT-18) | Needs outside confirmation | Homecare Homebase offers it to certified partners by HL7 and FHIR. It works closely with SHP and now sells products that compete with FAITH. |
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |
| Claim replies: file accepted, claim accepted, status (DAT-05) | Verified | Three separate answers. A file can be accepted while the claim inside it is rejected. |
| Payments and remittances (835) (DAT-06) | Verified | One national format. A Medicare file stays in the mailbox only 14 days. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Referral packets and outside records (DAT-15) | Needs outside confirmation | Arrive by fax, portal or message. The agency can forward its own copies. |
| Hospital admission, discharge and transfer notices (DAT-16) | Needs outside confirmation | Hospitals have to make a reasonable effort to send them. Each agency has to be set up to receive them. Networks that joined CMS's framework agreed to send hospital and emergency notices too. |
| Electronic visit verification records (DAT-20) | Needs outside confirmation | Each state picks its own system for Medicaid visits. Some publish a specification anyone can build to. |
| Records from hospitals and other providers, found through national networks (DAT-42) | Needs outside confirmation | Several chart companies already belong to one. A search has to be for treatment and has to name the agency. Hospitals choose what comes back. |
| The agency's contracts with its vendors, and interface terms (DAT-48) | Needs outside confirmation | Each agency holds its own. One Homecare Homebase contract from 2014 is public, and so are the outside developer terms of four chart companies. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |

**3. Integrations.** Twenty-seven ways in, from live interfaces to a fax (registers/CONNECTION-METHODS.csv), and 69 connections with one row each (registers/INTERFACES.csv). Each is separate, with its own terms. Nothing signs in as a person.

**4. Permissions.** Four separate facts for each one: it can be built, it's allowed, it's proven, and it's on at this agency. Reading, adding and changing are approved one at a time. Counsel reads the terms on AI use, copies and competing products first.

**5. Data contracts.** Takes in the raw file or message with its source, route, arrival time and fingerprint. Gives out Facts, a Connection record with its state, and a daily count of what the source says it sent and what arrived.

**6. Processing logic**

1. Use the richest source the agency is already allowed to use.
2. Keep the original untouched.
3. Check the format and the count.
4. Give each record one identity, so a repeat can't count twice.
5. Translate codes and keep the source's own code beside them.
6. Put late and out-of-order records in their right place in time.
7. Compare counts and ages with the source and name what's missing.
8. Switch to the second way in when one fails, and say so.

**7. Dependencies.** Has to exist first: Matching people and records (CAP-02); Evidence and protected history (CAP-03); Privacy, security and walls between customers (CAP-53); The connector framework (CAP-62). From outside: Homecare Homebase data and embedded access (DEP01); Forcura documents, referrals and orders (DEP02); hospital and referral platform records (DEP03); remittance, bank and accounting feeds (DEP09); payroll, timekeeping and human resources records (DEP18); test systems and action receipts from each vendor (DEP28); standard files each agency already controls (DEP33); a clearinghouse connection (DEP34); each agency's enrollment with every company that sends its Medicare eligibility checks (DEP36); a way onto the national record networks (DEP37); each agency's own contracts with its vendors, and a person there who can sign for a connection (DEP41); people who look after connections every day (DEP42). Build layer 5 of 10.

**8. Validation.** Load one simulated month three ways: in order, shuffled and with repeats. All three have to end the same, and every record left out on purpose has to be named.

**9. Decision boundaries.** FAITH may: fetch on schedule, try again, and pause a feed that looks wrong. FAITH never does this: open a new route, widen its own access or work around a vendor's no.

**10. Failure conditions.** A feed goes quiet and looks like a calm week. A field gets renamed. A file stops halfway. A vendor changes how people sign in. A contract ends. All 49 worked out so far are in registers/FAILURE-MODES.csv.

**11. User experience.** One line for each source: last arrival, what's missing, what depends on it and who to call.

**12. Exceptions.** Late corrections, two systems that both claim the original, practice data mixed with real data, and a record the source deleted.

**13. Monitoring.** Interface health, age of the last update, completeness and repeats (M12.01 to M12.04), and gaps in the order things arrived (M12.07).

**14. Security.** Each connection has its own credentials, and the part of FAITH that reasons can't see them. Files are screened before anything opens them.

**15. Auditability.** Every file received, refused, tried again or sent, with its fingerprint and the agreement it came under.

**16. Recovery.** Reload from the last confirmed point. Repeats do no harm because each record has one identity. Gaps get filled from the source's own count.

**17. Acceptance tests.** The tests for HH-003, HH-005, HH-158, HH-162, HH-164, HH-173, HH-405, HH-411, HH-412, HH-415, HH-457, HH-458, HH-474 in registers/REQUIREMENTS.csv, and this one: Cut one feed for three days with no error message. FAITH has to notice the same day and name everything that depended on it.

## What it needs to see

| | |
|---|---|
| The least it can work with | Assessments (DAT-01) or claims as sent (DAT-04) or the schedule and finished visits (DAT-11) |
| What full strength takes | The schedule and finished visits (DAT-11); visit notes (DAT-12); orders and signatures (DAT-13); referral packets and outside records (DAT-15); hospital notices (DAT-16) |
| Other places to look | A second route for the same fact: claims for visits and hospital stays, the pharmacy for medicines. |
| How late is too late | Each source has its own limit, set by whatever needs it soonest. A hospital notice is worth the most in its first hours. |
| How the information gets checked | Counts, and a daily sample against the source's own list. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old; visit notes in part, and a day old; orders and signatures in part, and a day old. |
| Late information | Degraded | The schedule and finished visits two days late; visit notes two days late; orders and signatures two days late. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | The schedule and finished visits three days old; visit notes three days old; orders and signatures three days old; no hospital notices. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The administrator, or whoever holds that authority at the agency. The vendor too, where its system is involved. |
| What has to stay true | The agreement is in force, the credentials belong to FAITH, and counts match the source. |
| When a person steps in | A vendor refuses, terms change, counts stop matching, or two systems claim the same original. |
| When it's cut back or stopped | The agreement ends, credentials may have leaked, or records arrive for the wrong agency. |
| What happens to unfinished work | Anything that needed fresh records shows its age and waits for a person. |
| Who can change, take back or restore it | The agency, and the vendor for its own system. Restarting takes counts that match. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Shuffled, late, repeated, missing and corrupted files. Renamed fields. A vendor that says no. |
| A real agency | What real files look like on each chart system. |
| Access someone has to grant | Homecare Homebase, Forcura, hospitals, clearinghouses and payers. |
| Independent validation | A security review of each connection. |
| A licensed or qualified professional | Counsel's reading of each vendor's terms. |

## Where it stands

- Open decisions: O03, O21, O52, O54, O55. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: Homecare Homebase, Forcura, hospitals, clearinghouses and payers.
- SHP items it replaces: SHP-75.
- Earlier work it carries: REQ-011, REQ-012, REQ-071, REQ-072, REQ-073, DOC-04, DOC-05, DOC-29, Ed4-E01, Ed4-21, Ed4-I01, Ed4-I02, Ed4-P01.
- Built, simulated or approved: no.
