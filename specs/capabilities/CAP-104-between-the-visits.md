# CAP-104 Between the visits

First draft, checkpoint 0023. This is row CAP-104 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Follows the 23 points in an episode where things fall through today, from eligibility to the 31 days after discharge, each with an owner.

**Carries** HH-672 to HH-694. **Also serves** HH-005, HH-008, HH-105, HH-125, HH-172, HH-175, HH-180.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Medicare eligibility and home health periods (270 and 271) (DAT-07) | Verified | Returns period dates, billing activity, certification dates, the admission notice marker and the other agency's number. Since May 11, 2026, each agency has to enroll with the company that sends the check, or it fails. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Medicines, allergies and diagnoses (DAT-14) | Needs outside confirmation | Diagnoses are in the assessment and the claim. The full medicine list usually isn't. |
| Hospital admission, discharge and transfer notices (DAT-16) | Needs outside confirmation | Hospitals have to make a reasonable effort to send them. Each agency has to be set up to receive them. Networks that joined CMS's framework agreed to send hospital and emergency notices too. |
| Fax, phone and text delivery records (DAT-21) | Inferred | They show a send. They don't show that the right person read it. |
| Prior authorizations and payer decisions (DAT-22) | Needs outside confirmation | Electronic routes start for many plans on January 1, 2027. Original Medicare isn't included. Others still use portals and fax. |
| Patient survey results and comments (DAT-29) | Needs outside confirmation | Only an approved, independent vendor can run the Medicare survey. An agency gets its results from its vendor. A name comes with the answers only when that patient agreed. |
| Supplies, equipment and pharmacy records (DAT-37) | Needs outside confirmation | Many small feeds, none chosen. Pharmacy fills are the exception: one national network has most of them, and several home health charts can ask it for one patient at a time (S337 to S341). |
| Records from hospitals and other providers, found through national networks (DAT-42) | Needs outside confirmation | Several chart companies already belong to one. A search has to be for treatment and has to name the agency. Hospitals choose what comes back. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |

**3. Integrations.** Payers and the clearinghouse, the fax and order system, hospital notices, supply companies and the survey company's results.

**4. Permissions.** Each point has its own owner. A person authorizes anything that leaves the agency.

**5. Data contracts.** Takes in what happened at each point. Gives out one open line for whoever owns it, with what closes it.

**6. Processing logic**

1. Watch each of the 23 points.
2. Know what should happen next and by when.
3. Compare what happened with what should have.
4. Put one line on the owner's list.
5. Group what goes to the same office.
6. Hold visits when a patient is in the hospital and a person confirms.
7. Close each line on proof.
8. Send what was learned back to where it began.

**7. Dependencies.** Has to exist first: The four voices (CAP-101); Every visit and every skilled need (CAP-102). Works alongside: Medicare eligibility and coverage (CAP-10); Orders and signatures (CAP-32); Scheduling (CAP-33); Claims and payment (CAP-36); Authorizations and review packets (CAP-37); One true medicine list (CAP-73); Requests to people outside (CAP-90). From outside: Homecare Homebase data and embedded access (DEP01); a clearinghouse connection (DEP34). Build layer 8 of 10.

**8. Validation.** Planted mistakes at the points the made-up agency covers, and a set scene for each of the others.

**9. Decision boundaries.** FAITH may: track, prepare and remind. FAITH never does this: send a record, move a visit or change a medicine without the person whose job it is.

**10. Failure conditions.** The hospital never calls. Two reminders go to one office. The supply company says shipped and means printed.

**11. User experience.** Three orders from Dr. Carrowick are waiting. One reminder, all three names.

**12. Exceptions.** A patient with two payers, an office that only takes fax, and a month when the plan changed.

**13. Monitoring.** Days late at each point, and points where nothing was heard at all.

**14. Security.** Complaints and incidents open only for their owner and compliance.

**15. Auditability.** Each point's history, with who moved it and on what proof.

**16. Recovery.** Rebuild a patient's timeline from the record.

**17. Acceptance tests.** The tests for HH-672 to HH-694 in registers/REQUIREMENTS.csv, and this one: Take one made-up patient through all 23 points with a mistake at each. All 23 reach the right owner.

## What it needs to see

| | |
|---|---|
| The least it can work with | The schedule and finished visits (DAT-11); orders and signatures (DAT-13) |
| What full strength takes | Medicare eligibility (DAT-07); medicines, allergies and diagnoses (DAT-14); hospital notices (DAT-16); fax, phone and text receipts (DAT-21); authorizations and payer decisions (DAT-22); patient survey results (DAT-29); supply, equipment and pharmacy records (DAT-37); records from national networks (DAT-42) |
| Other places to look | A phone call to the office, the hospital or the family. |
| How late is too late | Different at each point, from an hour for a hospital stay to months for a survey. |
| How the information gets checked | Proof from the other side, not our own log. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old; orders and signatures in part, and a day old; medicines, allergies and diagnoses in part, and a day old; patient survey results in part; supply, equipment and pharmacy records in part. |
| Late information | Degraded | The schedule and finished visits two days late; orders and signatures two days late; medicines, allergies and diagnoses two days late. |
| A copy of the chart's database | Partly supported | Patient survey results in part; supply, equipment and pharmacy records in part. |
| A direct chart connection | Partly supported | Patient survey results in part; supply, equipment and pharmacy records in part. |
| Things go wrong | Degraded | The schedule and finished visits three days old; orders and signatures three days old; Medicare eligibility three days old; medicines, allergies and diagnoses three days old; no hospital notices; authorizations and payer decisions three days old; patient survey results in part; supply, equipment and pharmacy records in part; no records from national networks. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The owner of each point, then the administrator. |
| What has to stay true | Each point has a named owner today. |
| When a person steps in | Nobody owns the point, or its owner doesn't answer. |
| When it's cut back or stopped | A line reaches the wrong office. |
| What happens to unfinished work | The open lines print by owner. |
| Who can change, take back or restore it | The owner of that point, with Vitalnote. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Most of the 23, with known answers. The rest have to be staged. |
| A real agency | How long each really takes at one agency. |
| Access someone has to grant | The payer, fax and hospital connections. |
| Independent validation | None for most. Counsel on leaving an agency's data. |
| A licensed or qualified professional | The prescriber for medicines and the coder for codes. |

## Where it stands

- Open decisions: O04, O21, O50. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: The payer, fax and hospital connections.
- Built, simulated or approved: no.
