# CAP-90 Requests to people outside

First draft, checkpoint 0018. This is row CAP-90 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Follows everything the agency needs from doctors, hospitals, pharmacies, suppliers and payers, and everything they need from it, until it's settled.

**Carries** HH-573 to HH-577, HH-909. **Also serves** HH-125, HH-138, HH-146, HH-200, HH-318, HH-322.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Prior authorizations and payer decisions (DAT-22) | Needs outside confirmation | Electronic routes start for many plans on January 1, 2027. Original Medicare isn't included. Others still use portals and fax. |
| Supplies, equipment and pharmacy records (DAT-37) | Needs outside confirmation | Many small feeds, none chosen. Pharmacy fills are the exception: one national network has most of them, and several home health charts can ask it for one patient at a time (S337 to S341). |
| Fax, phone and text delivery records (DAT-21) | Inferred | They show a send. They don't show that the right person read it. |
| Referral packets and outside records (DAT-15) | Needs outside confirmation | Arrive by fax, portal or message. The agency can forward its own copies. |
| Referral and discharge platform activity (DAT-49) | Needs outside confirmation | These platforms carry the offer, the answer and the deadline. No outside access was found. |
| Claim replies: file accepted, claim accepted, status (DAT-05) | Verified | Three separate answers. A file can be accepted while the claim inside it is rejected. |

**3. Integrations.** Orders and doctors' offices (INT-20, INT-21), referrals (INT-22 to INT-25), authorizations (INT-10), supplies (INT-53), and fax or a person's call behind all of them.

**4. Permissions.** Each office gets only what it needs for this request. Nothing is offered to an office because it refers.

**5. Data contracts.** Takes in what's needed, from whom and by when. Gives out one request with every try, what's still owed and what waiting costs (REC-25).

**6. Processing logic**

1. Turn a need into one request with an owner here.
2. Check that nobody already asked, and that no answer is sitting unread in a portal.
3. Pick the way this office really answers.
4. Send the current version, and only what they need.
5. Prove it got there, then find out who has it.
6. Work back from the deadline to when to ask again.
7. Put together everything one office owes, so they hear from us once.
8. Show what waiting does to the patient, then the rules, then the money.
9. Try another way, then another person, then the covering partner.
10. Close it on what came back, and check that it answers the question.

**7. Dependencies.** Has to exist first: Connections to other systems (CAP-01); One record of every conversation (CAP-80); Knowing who to reach and how (CAP-81). Works alongside: Carrying out actions (CAP-29); Escalation and acceptance (CAP-31); Orders and signatures (CAP-32); Referrals and intake (CAP-35); Claims and payment (CAP-36); Authorizations and review packets (CAP-37); Getting each message there (CAP-94). From outside: Forcura documents, referrals and orders (DEP02); payer contracts, rates and authorization rules (DEP08); a clearinghouse connection (DEP34); FAITH's own suppliers: hosting, AI models, texting, phone, fax, maps and drug information (DEP40). Build layer 9 of 10.

**8. Validation.** A simulated month with eleven kinds of partner, each one slow, wrong or silent in its own way.

**9. Decision boundaries.** FAITH may: ask, remind, combine, and show who's stuck. FAITH never does this: sign for anyone, ring an office's emergency line with a machine, or keep asking an office that already answered.

**10. Failure conditions.** The fax went to a machine nobody checks. The signed order is in a portal and FAITH keeps asking for it. One office gets nine requests in a day from the same agency.

**11. User experience.** Dr. Patel's office owes us 4 things. The oldest is Mary's plan of care, faxed 6 days ago and opened in the portal Tuesday. Her claim can't go until it's signed. Next try: a portal note today, and a call tomorrow at 10.

**12. Exceptions.** A practice that closed, a doctor on leave, a hospital that merged, a payer who says it never came, and a request the patient doesn't want made.

**13. Monitoring.** How long outside partners take, and how many tries (WM-137), and unsigned order revisions (M04.04).

**14. Security.** Fax numbers and addresses are confirmed a second way before anything private goes.

**15. Auditability.** Every try, what was sent, the proof and who answered.

**16. Recovery.** If it went to the wrong office, tell privacy, get it back, and fix the address everywhere.

**17. Acceptance tests.** The tests for HH-573 to HH-577, HH-909 in registers/REQUIREMENTS.csv, and this one: Ask twelve offices for signatures. Four never answer, one signs in a portal nobody watches, and one signs the old version. FAITH says which is which and chases only what's still owed.

## What it needs to see

| | |
|---|---|
| The least it can work with | Orders and signatures (DAT-13) |
| What full strength takes | Claim replies (DAT-05); referral packets and outside records (DAT-15); fax, phone and text receipts (DAT-21); authorizations and payer decisions (DAT-22); supply, equipment and pharmacy records (DAT-37) |
| Other places to look | The partner's portal, their front desk and the mail. |
| How late is too late | Before the latest useful start on each deadline. |
| How the information gets checked | What came back is read against what was asked. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Orders and signatures in part, and a day old; supply, equipment and pharmacy records in part. |
| Late information | Degraded | Orders and signatures two days late. |
| A copy of the chart's database | Partly supported | Supply, equipment and pharmacy records in part. |
| A direct chart connection | Partly supported | Supply, equipment and pharmacy records in part. |
| Things go wrong | Degraded | Orders and signatures three days old; claim replies three days old; authorizations and payer decisions three days old; supply, equipment and pharmacy records in part. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Whoever owns each kind of request. |
| What has to stay true | The address was confirmed, and the request is still needed. |
| When a person steps in | A clinical question, an objection, or two tries with no answer. |
| When it's cut back or stopped | Something goes to the wrong office, or an office asks the agency to stop. |
| What happens to unfinished work | The list goes to records and billing, by deadline. |
| Who can change, take back or restore it | Whoever owns it, with compliance on anything given to a referral source. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Offices that answer the way offices do. |
| A real agency | How each office really works. |
| Access someone has to grant | Portals, fax lines, and each partner's own yes. |
| Independent validation | Offices asked whether it's better or worse than before. |
| A licensed or qualified professional | Counsel on the law against paying for referrals (S436). |

## Where it stands

- Open decisions: O21, O30, O54. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: portals, fax lines, and each partner's own yes.
- Actions it would carry out, none approved: ACT-83, ACT-84.
- Built, simulated or approved: no.
