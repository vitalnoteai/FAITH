# CAP-105 Reading the referral

First draft, checkpoint 0023. This is row CAP-105 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Reads the packet the moment it arrives, says what the referral needs and what's missing, and gets each gap to the person who can fill it before the first visit.

**Carries** HH-695 to HH-699, HH-700, HH-701. **Also serves** HH-049, HH-101, HH-102, HH-104, HH-153, HH-202.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Medicare eligibility and home health periods (270 and 271) (DAT-07) | Verified | Returns period dates, billing activity, certification dates, the admission notice marker and the other agency's number. Since May 11, 2026, each agency has to enroll with the company that sends the check, or it fails. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Medicines, allergies and diagnoses (DAT-14) | Needs outside confirmation | Diagnoses are in the assessment and the claim. The full medicine list usually isn't. |
| Referral packets and outside records (DAT-15) | Needs outside confirmation | Arrive by fax, portal or message. The agency can forward its own copies. |
| Rule text: federal law, CMS guidance, state law (DAT-26) | Verified | Federal text is public. State rules have to be collected one state at a time. |
| Records from hospitals and other providers, found through national networks (DAT-42) | Needs outside confirmation | Several chart companies already belong to one. A search has to be for treatment and has to name the agency. Hospitals choose what comes back. |
| Referral and discharge platform activity (DAT-49) | Needs outside confirmation | These platforms carry the offer, the answer and the deadline. No outside access was found. |

**3. Integrations.** Fax, the referral platform, secure email and the chart.

**4. Permissions.** Intake decides. FAITH lays out the facts.

**5. Data contracts.** Takes in the packet, page by page. Gives out ten checks, each met, not met or can't tell, with the page behind it.

**6. Processing logic**

1. Start the patient's record.
2. Read each page and name what it is.
3. Check the ten things a referral needs.
4. Lay the four voices side by side.
5. Send anything unsafe to a nurse now.
6. Group what the office owes into one question that doesn't lead.
7. Put what only the home can answer on the first brief.
8. Show the accept facts with no payment and no partner result.
9. Start the 48-hour clock.
10. Keep a decline with its reason, and tell the office.

**7. Dependencies.** Has to exist first: Reading documents (CAP-05); The rule library (CAP-07); The four voices (CAP-101). Works alongside: Medicare eligibility and coverage (CAP-10); Referrals and intake (CAP-35); One true medicine list (CAP-73); Between the visits (CAP-104). From outside: hospital and referral platform records (DEP03); each agency's acceptance policy, escalation policy, organization chart, delegated authority, ownership and conflict of interest disclosures (DEP14). Build layer 8 of 10.

**8. Validation.** 1,000 made-up packets with known mistakes, misspelled names and late pages.

**9. Decision boundaries.** FAITH may: read, compare and prepare a question. FAITH never does this: accept or decline, write the answer into a question or hold up care the patient needs.

**10. Failure conditions.** The fax is upside down. The visit note is real and about the wrong thing. The name is spelled two ways.

**11. User experience.** Three things open. The note is about blood pressure, not the hip. The blood thinner is on one list only. The order says therapy only.

**12. Exceptions.** A phone referral with no paper, a patient open with another agency, and an office that answers neither.

**13. Monitoring.** Hours from arrival to a complete packet, questions sent and answered, and first visits past 48 hours.

**14. Security.** The packet opens only for intake, the first clinician and billing.

**15. Auditability.** Each page, when it came, what was read from it and who decided.

**16. Recovery.** Read a packet again after a fix, and show what changed.

**17. Acceptance tests.** The tests for HH-695 to HH-699, HH-700, HH-701 in registers/REQUIREMENTS.csv, and this one: Send 100 packets in an hour, ten of them with the same mistake. All ten are caught before the hour ends.

## What it needs to see

| | |
|---|---|
| The least it can work with | Referral packets and outside records (DAT-15) |
| What full strength takes | Medicare eligibility (DAT-07); orders and signatures (DAT-13); medicines, allergies and diagnoses (DAT-14); the rules themselves (DAT-26); records from national networks (DAT-42); referral platform activity (DAT-49) |
| Other places to look | A call to the office that sent it. |
| How late is too late | Before the first visit, 48 hours at the most. |
| How the information gets checked | An intake nurse reads the same packet. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Orders and signatures in part, and a day old; medicines, allergies and diagnoses in part, and a day old; referral platform activity in part. |
| Late information | Degraded | Orders and signatures two days late; medicines, allergies and diagnoses two days late. |
| A copy of the chart's database | Partly supported | Referral platform activity in part. |
| A direct chart connection | Partly supported | Referral platform activity in part. |
| Things go wrong | Degraded | Medicare eligibility three days old; orders and signatures three days old; medicines, allergies and diagnoses three days old; no records from national networks; no referral platform activity. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The administrator, for the acceptance policy. |
| What has to stay true | The policy for accepting patients is written and current. |
| When a person steps in | The packet can't be read, or anything looks unsafe. |
| When it's cut back or stopped | A page lands in the wrong patient's record. |
| What happens to unfinished work | Packets wait in the order they came. |
| Who can change, take back or restore it | The intake lead, with compliance. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every kind of packet mistake the document names, from 25 offices with their own habits. |
| A real agency | How often it reads real faxes right. |
| Access someone has to grant | The fax or platform feed. |
| Independent validation | Outside intake nurses judge a sample. |
| A licensed or qualified professional | Counsel on how a question to a doctor may be worded. |

## Where it stands

- Open decisions: O05, O24. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: The fax or platform feed.
- Built, simulated or approved: no.
