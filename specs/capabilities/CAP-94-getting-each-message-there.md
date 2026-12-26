# CAP-94 Getting each message there

First draft, checkpoint 0018. This is row CAP-94 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Carries texts, calls, faxes, mail and app messages through companies that can be swapped, proves what it can, and checks anything that had to wait before it goes.

**Carries** HH-229, HH-608, HH-609, HH-611 to HH-613, HH-908. **Also serves** HH-147, HH-436, HH-457, HH-458, HH-467, HH-526, HH-614, HH-901.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Fax, phone and text delivery records (DAT-21) | Inferred | They show a send. They don't show that the right person read it. |
| Phone records: who called, when, how long, and what went unanswered (DAT-56) | Needs outside confirmation | Every phone system keeps a log. Which ones share it with other software, and how fast, is up to each company and its plan. |
| Status pages, change notices and outage updates from connected systems (DAT-47) | Inferred | Vendors post them on their own terms and timing. WellSky did during its December 2026 outage. |
| Phone number checks: what kind of line it is, and whether it changed hands (DAT-55) | Verified | The FCC's database says whether a number was given up after a certain date. What kind of line it is comes from a paid look-up. |
| Vitalnote's costs, time and invoices (DAT-39) | Inferred | Vitalnote has them. Splitting them by capability has to be designed in. |

**3. Integrations.** A main text and phone company and a second one (INT-46, INT-73), fax, email (INT-48) and FAITH's own app (INT-62).

**4. Permissions.** Each agency's numbers and accounts are in its own name.

**5. Data contracts.** Takes in a message with who it's for, by when, and what it rests on. Gives out proof at each stage and one ending (REC-21).

**6. Processing logic**

1. Keep one shape for a message, whatever carries it.
2. Write down what has to stay true for it to be worth sending.
3. Give each one a key, so a retry can't send it twice.
4. Pick a company and a way that's working right now.
5. Send it, and read back what came of it.
6. Try another way before the time runs out.
7. When something's down, switch what can't wait and hold what can.
8. When it comes back, ask of each held message whether it's still true and still useful.
9. Send it, change it, hand it to a person or drop it, with the reason.
10. Test every way all day with messages to FAITH's own phones.

**7. Dependencies.** Has to exist first: Authority (CAP-28); Privacy, security and walls between customers (CAP-53); The connector framework (CAP-62). Works alongside: Cutting back, downtime and recovery (CAP-51); Managing connections (CAP-65); Knowing who to reach and how (CAP-81). From outside: FAITH's own suppliers: hosting, AI models, texting, phone, fax, maps and drug information (DEP40); each agency's texting number registered with the phone companies, in the agency's own name (DEP48); a texting and phone company that signs a privacy agreement (DEP49); telecom counsel (DEP56); a second company that can carry calls and texts (DEP57). Build layer 8 of 10.

**8. Validation.** Nine kinds of failure on one simulated Monday, then a count of everything lost, doubled or untrue.

**9. Decision boundaries.** FAITH may: choose the company and the way, retry, hold and drop. FAITH never does this: send something that stopped being true, send it twice, or say delivered when all it knows is sent.

**10. Failure conditions.** The phone company says delivered and the phone was off. A retry sends two. A text sits in their line for hours, then goes.

**11. User experience.** Patients never see this part. The board says texts have been slow since 1:40, and nothing urgent is waiting.

**12. Exceptions.** A company that changes its terms, a number that's been reported as spam, a storm, and a patient whose phone is roaming in another state.

**13. Monitoring.** Out-of-date messages stopped, and the ones that got out (WM-141), and what communication costs for each patient (WM-139).

**14. Security.** A separate key for each agency and each company. Nothing private stays at the company longer than it has to.

**15. Auditability.** Every try, every receipt, and every held message with its ending.

**16. Recovery.** Switch companies, recount what was owed, and call whoever was missed.

**17. Acceptance tests.** The tests for HH-229, HH-608, HH-609, HH-611 to HH-613, HH-908 in registers/REQUIREMENTS.csv, and this one: Hold 200 messages through a four-hour outage. Afterward not one says something that stopped being true, none goes twice, and every one has an ending and a reason.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | Fax, phone and text receipts (DAT-21); vendor notices (DAT-47); the phone log (DAT-56) |
| Other places to look | A phone in somebody's hand. |
| How late is too late | Minutes for a failure, and seconds for danger. |
| How the information gets checked | Test messages to FAITH's own phones, all day. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Vitalnote, with each agency. |
| What has to stay true | Two ways work for anything a patient's safety rests on. |
| When a person steps in | FAITH can't tell whether it's still true. |
| When it's cut back or stopped | An old message gets out, or one goes twice. |
| What happens to unfinished work | The list of who's still owed something goes to people. |
| Who can change, take back or restore it | Vitalnote, and each agency for its own accounts. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Outages, doubles, delays and bad receipts. |
| A real agency | What phone companies really do on a bad day. |
| Access someone has to grant | An account with two of them. |
| Independent validation | Load and failure tests by someone outside. |
| A licensed or qualified professional | Telecom counsel. |

## Where it stands

- Open decisions: O15, O16, O55. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: An account with two of them.
- Actions it would carry out, none approved: ACT-87.
- Invention entries: INV-59. Confidential.
- Earlier work it carries: Ed4-F02.
- Built, simulated or approved: no.
