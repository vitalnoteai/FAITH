# CAP-65 Managing connections

First draft, checkpoint 0017. This is row CAP-65 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Lets an agency lay out the technology it has, see what each system could add, what it takes, what it costs and who has to say yes, and turn on new connections without rebuilding anything.

**Carries** HH-214, HH-414, HH-448, HH-452, HH-453. **Also serves** HH-158, HH-213, HH-412, HH-418, HH-447, HH-465, HH-471.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Vitalnote's costs, time and invoices (DAT-39) | Inferred | Vitalnote has them. Splitting them by capability has to be designed in. |
| Sign-in and access records (DAT-46) | Inferred | Most agencies have a sign-in system, and its logs belong to them. |
| Status pages, change notices and outage updates from connected systems (DAT-47) | Inferred | Vendors post them on their own terms and timing. WellSky did during its December 2026 outage. |
| The agency's contracts with its vendors, and interface terms (DAT-48) | Needs outside confirmation | Each agency holds its own. One Homecare Homebase contract from 2014 is public, and so are the outside developer terms of four chart companies. |

**3. Integrations.** The vendor registry, the agency's sign-in list and its vendor bills.

**4. Permissions.** The administrator owns the list. Only someone who can sign for the agency approves a connection. Counsel reads the terms.

**5. Data contracts.** Takes in the registry (33 kinds of system, 163 vendors and products so far) and the agency's own list. Gives out a plan: each connection, its state, what it needs, what it adds and what it costs.

**6. Processing logic**

1. Ask what systems the agency uses, and check the answer against its bills and sign-ins.
2. Match each one to the registry, and add what's new.
3. Answer six questions about each way in.
4. Work out what each connection would add and what stays dark without it.
5. Rank them by good done for patients, staff and money, against cost, time and the chance of a yes.
6. Walk the chosen one through its steps.
7. Compare what it added with what was expected.

**7. Dependencies.** Has to exist first: Displays and gauges (CAP-22); Setup at any size (CAP-56); The connector framework (CAP-62); What FAITH can and can't see (CAP-64). Works alongside: Live Reimbursement Gap Detection (CAP-15). From outside: practice systems and developer documents from each vendor (DEP39); each agency's own contracts with its vendors, and a person there who can sign for a connection (DEP41). Build layer 9 of 10.

**8. Validation.** Four simulated agencies with different systems, contracts and budgets. Experienced administrators rank the connections first, without seeing FAITH's list, and the two get compared.

**9. Decision boundaries.** FAITH may: research, compare, rank, and prepare a request for a person to send. FAITH never does this: contact a vendor, sign anything, or lean toward a connection Vitalnote earns from.

**10. Failure conditions.** A tool one branch bought never makes the list. The vendor's yes came with a limit nobody read. The ranking favors whatever is easiest.

**11. User experience.** The agency's whole setup on one page: what works, the reason for what doesn't, and the next best step.

**12. Exceptions.** A system nobody admits to using, a vendor in the middle of a sale, a contract with no end date, and an agency with no computer person.

**13. Monitoring.** What a connection was expected to add and what it added (WM-91), what it costs (WM-90) and setup hours (M27.09).

**14. Security.** Shows that a key exists, and never the key.

**15. Auditability.** Who approved each connection, on which terms, for which use and until when.

**16. Recovery.** Any connection turns off in one step, with everything that depends on it named first.

**17. Acceptance tests.** The tests for HH-214, HH-414, HH-448, HH-452, HH-453 in registers/REQUIREMENTS.csv, and this one: Enter nine systems, one of them made up on the spot. FAITH has to place all nine, say what it doesn't know about the new one and guess nothing.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38); vendor contracts (DAT-48) |
| What full strength takes | Sign-in records (DAT-46); vendor notices (DAT-47) |
| Other places to look | The agency's bills and its sign-in list. |
| How late is too late | Minutes for health, and a month for costs. |
| How the information gets checked | The administrator confirms the list is complete. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The administrator for the list. Someone who can sign for each connection. |
| What has to stay true | The list gets reviewed when a contract renews, someone leaves or a bill arrives from a new company. |
| When a person steps in | Any cost, any contract, and any contact with a vendor. |
| When it's cut back or stopped | A contract ends, a vendor objects, or the person who approved it leaves and nobody takes over. |
| What happens to unfinished work | Half-finished connections stay off, with the missing step named. |
| Who can change, take back or restore it | The agency for its own list and switches. Vitalnote for the registry. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | The whole process, with made-up agencies and labeled stand-in vendors. |
| A real agency | What agencies really have, and what they forget to mention. |
| Access someone has to grant | Vendor answers to the six questions, prices included. |
| Independent validation | An outside check of the rankings for favoritism. |
| A licensed or qualified professional | Counsel on contracts. |

## Where it stands

- Open decisions: O16, O21, O54, O55. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: vendor answers to the six questions, prices included.
- Earlier work it carries: REQ-097, DOC-05, Ed4-21, Ed4-I01.
- Built, simulated or approved: no.
