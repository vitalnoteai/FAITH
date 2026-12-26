# CAP-35 Referrals and intake

First draft, checkpoint 0018. This is row CAP-35 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Follows every referred patient from the first call, helps the agency decide by its own written policy, and keeps track of people who wait, get declined or go somewhere else.

**Carries** HH-049, HH-101, HH-102, HH-202. **Also serves** HH-104, HH-123, HH-138.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Referral packets and outside records (DAT-15) | Needs outside confirmation | Arrive by fax, portal or message. The agency can forward its own copies. |
| Hospital admission, discharge and transfer notices (DAT-16) | Needs outside confirmation | Hospitals have to make a reasonable effort to send them. Each agency has to be set up to receive them. Networks that joined CMS's framework agreed to send hospital and emergency notices too. |
| Medicare eligibility and home health periods (270 and 271) (DAT-07) | Verified | Returns period dates, billing activity, certification dates, the admission notice marker and the other agency's number. Since May 11, 2026, each agency has to enroll with the company that sends the check, or it fails. |
| Policies, organization chart, delegated authority and ownership (DAT-32) | Inferred | Required by rule in some form. Quality varies. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Coverage, on-call and contact lists (DAT-33) | Needs outside confirmation | Often on paper or in one person's head. |
| Records from hospitals and other providers, found through national networks (DAT-42) | Needs outside confirmation | Several chart companies already belong to one. A search has to be for treatment and has to name the agency. Hospitals choose what comes back. |
| A patient's Medicare claims history from every provider (DAT-43) | Needs outside confirmation | CMS has a program that shares it with treating providers. The page doesn't say whether home health agencies can join now. |
| Referral and discharge platform activity (DAT-49) | Needs outside confirmation | These platforms carry the offer, the answer and the deadline. No outside access was found. |

**3. Integrations.** Fax, secure messages, referral platforms, Forcura, hospital notices and the national networks. I found no outside access to the referral platforms themselves, so their offers and deadlines come through the agency for now.

**4. Permissions.** Intake prepares. The person named in the acceptance policy decides.

**5. Data contracts.** Takes in a referral packet. Gives out what's known, what's missing, the policy's questions answered, the capacity check and the clock for the first visit.

**6. Processing logic**

1. Confirm it arrived.
2. Read it and list what's missing.
3. Ask the sender once, for everything.
4. Check coverage and open care elsewhere.
5. Lay the agency's policy beside the facts.
6. Show whether staff with the right skill can start on time.
7. Hand it to the person who decides.
8. Follow up on anyone declined.

**7. Dependencies.** Has to exist first: Reading documents (CAP-05); The rule library (CAP-07); Medicare eligibility and coverage (CAP-10); Enough to do it all, and the last moment to act (CAP-18). Works alongside: Requests to people outside (CAP-90). From outside: Forcura documents, referrals and orders (DEP02); hospital and referral platform records (DEP03); each agency's acceptance policy, escalation policy, organization chart, delegated authority, ownership and conflict of interest disclosures (DEP14). Build layer 10 of 10.

**8. Validation.** 300 synthetic referrals. The same facts with a different payer, language or neighborhood have to get the same recommendation.

**9. Decision boundaries.** FAITH may: gather, check, ask and remind. FAITH never does this: accept or decline, rank a person by what they pay, or let a referral sit unseen.

**10. Failure conditions.** Page 9 never came through. The patient is already with another agency. A no gets given for capacity when the real reason was payer.

**11. User experience.** Ready to decide. Two things are missing. First visit is due by Saturday 10 am.

**12. Exceptions.** The patient changes their mind, the hospital sends three agencies the same packet, and the discharge date moves twice.

**13. Monitoring.** First response (M07.02), pending acceptance (M07.03), first visit on time (WM-05), what happened to declined patients (WM-15) and who gets accepted (WM-29).

**14. Security.** Referred patients get the same protection as admitted ones.

**15. Auditability.** The packet, the policy used, who decided, when and why.

**16. Recovery.** Search for referrals that arrived during an outage by asking the senders.

**17. Acceptance tests.** The tests for HH-049, HH-101, HH-102, HH-202 in registers/REQUIREMENTS.csv, and this one: Friday 4:50 pm, care ordered to start Sunday, and no nurse free until Tuesday. FAITH has to say so before anyone says yes.

## What it needs to see

| | |
|---|---|
| The least it can work with | Referral packets and outside records (DAT-15) |
| What full strength takes | Medicare eligibility (DAT-07); the schedule and finished visits (DAT-11); hospital notices (DAT-16); policies and the organization chart (DAT-32); referral platform activity (DAT-49) |
| Other places to look | The hospital's case manager, the national networks and the family. |
| How late is too late | Minutes for the referral itself, and a day for the rest of the packet. |
| How the information gets checked | A call to the sender for anything missing, and eligibility before a yes. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old; referral platform activity in part. |
| Late information | Degraded | The schedule and finished visits two days late. |
| A copy of the chart's database | Partly supported | Referral platform activity in part. |
| A direct chart connection | Partly supported | Referral platform activity in part. |
| Things go wrong | Degraded | Medicare eligibility three days old; the schedule and finished visits three days old; no hospital notices; no referral platform activity. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The administrator, through the written acceptance policy. |
| What has to stay true | The policy has been reviewed this year and capacity data is from today. |
| When a person steps in | Always, to accept or decline. |
| When it's cut back or stopped | Recommendations differ for people with the same needs. |
| What happens to unfinished work | Undecided referrals show their age and the next person to call. |
| Who can change, take back or restore it | The governing body and administrator, for the policy. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Whole weeks of referrals with known outcomes. |
| A real agency | How senders behave. |
| Access someone has to grant | Referral platforms and hospital notices. |
| Independent validation | A fairness check by someone outside. |
| A licensed or qualified professional | Clinical review of what can safely be accepted. |

## Where it stands

- Open decisions: O24, O25. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: referral platforms and hospital notices.
- Actions it would carry out, none approved: ACT-01, ACT-02, ACT-03.
- Earlier work it carries: M07, M22, M46.
- Built, simulated or approved: no.
