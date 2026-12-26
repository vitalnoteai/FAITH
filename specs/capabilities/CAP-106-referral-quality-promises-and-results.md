# CAP-106 Referral quality, promises and results

First draft, checkpoint 0023. This is row CAP-106 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Shows where referrals come from, how complete they are, what was promised and how those patients did, fairly to both sides.

**Carries** HH-702 to HH-712. **Also serves** HH-086, HH-087, HH-090, HH-133.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Ledger, bills owed and budget (DAT-09) | Needs outside confirmation | Every accounting product is different. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Referral packets and outside records (DAT-15) | Needs outside confirmation | Arrive by fax, portal or message. The agency can forward its own copies. |
| Public quality, patient survey, use, cost, ownership and county files (DAT-28) | Verified | Free. Quality and survey results for every agency, every state and the nation come out each quarter. Visits and payments by payment group are out through 2024. Use, cost and supply cover Original Medicare only. |
| Policies, organization chart, delegated authority and ownership (DAT-32) | Inferred | Required by rule in some form. Quality varies. |
| Referral and discharge platform activity (DAT-49) | Needs outside confirmation | These platforms carry the offer, the answer and the deadline. No outside access was found. |

**3. Integrations.** Intake's record, the schedule and the finished episodes.

**4. Permissions.** Business development, clinical leads and leaders. An office sees only its own patients.

**5. Data contracts.** Takes in referrals, promises, openings and results. Gives out the daily view, a page for each partner in two halves, and one shared line for each referral.

**6. Processing logic**

1. Count each day's referrals by branch and office.
2. Score each packet on what was missing.
3. Set each episode against what was expected for that patient.
4. Show no rate under 20.
5. Move a gap we caused to our side.
6. Line up promise, arrival, staff, start and result.
7. Show real openings before a promise.
8. Offer one fix for one office, and check it in a month.
9. Watch for one group being turned away.
10. Bring five referrals to the weekly review.

**7. Dependencies.** Has to exist first: Measures (CAP-42); Reading the referral (CAP-105). Works alongside: Public data and comparison groups (CAP-06); Purpose, five levels and potential (CAP-41); Accountability (CAP-46); Financial and growth advice (CAP-48); The visit board, and whether tomorrow's ready (CAP-85). From outside: each agency's acceptance policy, escalation policy, organization chart, delegated authority, ownership and conflict of interest disclosures (DEP14); counsel for employment, antitrust, research, device and compliance questions (DEP22). Build layer 9 of 10.

**8. Validation.** Four offices that send poor packets, three that send sicker patients and four with few referrals, all with a key.

**9. Decision boundaries.** FAITH may: count, compare and offer one fix. FAITH never does this: blend the halves into a grade, tie a partner to anything of value or show a partner's result when a patient is being accepted.

**10. Failure conditions.** The office that sends the sickest patients looks the worst. A late start of ours gets counted against the hospital.

**11. User experience.** This office's packets are missing the visit note 6 times out of 10. Ask if their staff can attach it when they fax the order.

**12. Exceptions.** A new office, a merged practice, and a doctor who moves.

**13. Monitoring.** Fixes that worked, promises kept and acceptance by group.

**14. Security.** Offices never see each other.

**15. Auditability.** Every number opens to its patients, and each page view is kept.

**16. Recovery.** Work a page again after a correction.

**17. Acceptance tests.** The tests for HH-702 to HH-712 in registers/REQUIREMENTS.csv, and this one: Compare all 25 pages with the key, then sign in as one office and try to reach another.

## What it needs to see

| | |
|---|---|
| The least it can work with | Referral packets and outside records (DAT-15); the schedule and finished visits (DAT-11) |
| What full strength takes | Assessments (DAT-01); the ledger (DAT-09); public Medicare files (DAT-28); policies and the organization chart (DAT-32); referral platform activity (DAT-49) |
| Other places to look | The office itself. |
| How late is too late | A week for the daily view, and a month for a pattern. |
| How the information gets checked | Every number is opened and counted. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part; referral platform activity in part. |
| Late information | Fully supported | Everything it needs is there and on time. |
| A copy of the chart's database | Partly supported | Referral platform activity in part. |
| A direct chart connection | Partly supported | Referral platform activity in part. |
| Things go wrong | Degraded | No referral platform activity. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The administrator, after counsel. |
| What has to stay true | Counsel has confirmed how partner pages may be used. |
| When a person steps in | A finding is about one person, or counsel's line is close. |
| When it's cut back or stopped | A page is used to turn away sicker patients or to reward referrals. |
| What happens to unfinished work | The daily counts go on without the partner pages. |
| Who can change, take back or restore it | The administrator, with compliance. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | 25 offices, six business development staff and 33 promises with nobody open. |
| A real agency | Whether packets really get better. |
| Access someone has to grant | Finished episodes at a real agency. |
| Independent validation | An outside reviewer checks the fairness rules. |
| A licensed or qualified professional | Counsel on kickbacks, pay and what may be shared. |

## Where it stands

- Open decisions: O12, O13, O14, O24. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: finished episodes at a real agency.
- Built, simulated or approved: no.
