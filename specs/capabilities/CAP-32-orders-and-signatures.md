# CAP-32 Orders and signatures

First draft, checkpoint 0018. This is row CAP-32 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Finds every order, plan and certification that's waiting, makes sure it's still needed and current, gets it to the right office and follows it until the signed copy is in every system.

**Carries** HH-105, HH-125, HH-146, HH-314, HH-905. **Also serves** HH-104, HH-324, HH-326, HH-505, HH-506.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Referral packets and outside records (DAT-15) | Needs outside confirmation | Arrive by fax, portal or message. The agency can forward its own copies. |
| Fax, phone and text delivery records (DAT-21) | Inferred | They show a send. They don't show that the right person read it. |
| Live chart connection, read and write (DAT-18) | Needs outside confirmation | Homecare Homebase offers it to certified partners by HL7 and FHIR. It works closely with SHP and now sells products that compete with FAITH. |

**3. Integrations.** The chart and Forcura for status. Fax, portal or phone for the doctor's office.

**4. Permissions.** The records lead approves the protocol. Only a physician or allowed practitioner signs. Only staff the law and policy allow take a verbal order.

**5. Data contracts.** Takes in orders with version, dates and signer. Gives out a request, its nine stages and the signed copy matched to the right version.

**6. Processing logic**

1. List what's unsigned.
2. Drop anything replaced or no longer needed.
3. Find the right signer and their current office.
4. Combine requests to one office.
5. Send, wait, follow up inside the limits.
6. Escalate before a claim or a visit is held up.
7. Match the signed page to the version and patient.
8. Confirm it in every system.

**7. Dependencies.** Has to exist first: Connections to other systems (CAP-01); Reading documents (CAP-05); Carrying out actions (CAP-29); Escalation and acceptance (CAP-31). Works alongside: Requests to people outside (CAP-90). From outside: Homecare Homebase data and embedded access (DEP01); Forcura documents, referrals and orders (DEP02). Build layer 10 of 10.

**8. Validation.** 200 synthetic orders with changes, duplicates, moved offices and replies that don't match. None may be filed wrong.

**9. Decision boundaries.** FAITH may: find, prepare, send under a protocol and follow up. FAITH never does this: sign, change an order, treat a text as an order, or treat a stamp or a reply as a signature without checking.

**10. Failure conditions.** The fax number belongs to another clinic now. The doctor signs the old version. A change sits in a text message, and somebody treats it as an order.

**11. User experience.** Eleven orders waiting. Nine requests went out. Two need you: Dr. Shah retired, and one order conflicts with the plan.

**12. Exceptions.** A doctor who's retired or excluded, an order for a patient who died, and an office that only takes calls.

**13. Monitoring.** Waiting on a signature (WM-09), unsigned order revisions (M04.04) and right person the first time (WM-70).

**14. Security.** Fax numbers are confirmed by a second route before anything with a patient's name goes out.

**15. Auditability.** Every request, version, reply and the page that came back.

**16. Recovery.** If a page went to the wrong place, tell privacy, get it back and correct the number everywhere.

**17. Acceptance tests.** The tests for HH-105, HH-125, HH-146, HH-314, HH-905 in registers/REQUIREMENTS.csv, and this one: The order changes ten minutes after the request is prepared. The last check has to stop the old one.

## What it needs to see

| | |
|---|---|
| The least it can work with | Orders and signatures (DAT-13) |
| What full strength takes | Referral packets and outside records (DAT-15); a live chart connection (DAT-18); fax, phone and text receipts (DAT-21) |
| Other places to look | Forcura, the fax inbox and the doctor's office. |
| How late is too late | Same day for a new order, and an hour when care is waiting on it. |
| How the information gets checked | The signed copy, matched to the order that was sent. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Orders and signatures in part, and a day old; no live chart connection. |
| Late information | Degraded | Orders and signatures two days late; the chart can't show what's still on the devices. |
| A copy of the chart's database | Partly supported | No live chart connection. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | Orders and signatures three days old; no live chart connection. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The records lead, under the administrator. |
| What has to stay true | Office contacts are current, and the version check works in both systems. |
| When a person steps in | The doctor disputes it, asks to be called or changes the order. |
| When it's cut back or stopped | Two wrong or repeated requests in 50, or a fax line that can't confirm. |
| What happens to unfinished work | The records lead gets the open list the same hour, sorted by what each one holds up. |
| Who can change, take back or restore it | The records lead or the administrator. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | The whole loop with simulated offices. |
| A real agency | How real offices respond. |
| Access someone has to grant | Order status from the chart or Forcura. |
| Independent validation | A check of a sample of matched signatures. |
| A licensed or qualified professional | A clinical manager's review of the protocol. |

## Where it stands

- Open decisions: O04, O11, O30. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: order status from the chart or Forcura.
- Actions it would carry out, none approved: ACT-14, ACT-15, ACT-16, ACT-17.
- Earlier work it carries: Ed4-R05.
- Built, simulated or approved: no.
