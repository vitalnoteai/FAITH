# CAP-67 Letting other software use FAITH

First draft, checkpoint 0015. This is row CAP-67 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Lets an agency's other tools ask FAITH a question, hand it facts or hear when something changes, under the same limits a person would have.

**Carries** HH-165, HH-442. **Also serves** HH-149, HH-302, HH-415, HH-455.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Policies, organization chart, delegated authority and ownership (DAT-32) | Inferred | Required by rule in some form. Quality varies. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Sign-in and access records (DAT-46) | Inferred | Most agencies have a sign-in system, and its logs belong to them. |
| The agency's contracts with its vendors, and interface terms (DAT-48) | Needs outside confirmation | Each agency holds its own. One Homecare Homebase contract from 2014 is public, and so are the outside developer terms of four chart companies. |

**3. Integrations.** FAITH's own published interfaces, for asking, sending, hearing and acting.

**4. Permissions.** The agency approves each outside product by name, for named uses. Each one signs in as itself.

**5. Data contracts.** Gives out the same Findings, Results and Facts a person in that role could see, each with its age and evidence.

**6. Processing logic**

1. Check who's asking, for which agency and for what.
2. Give the least that answers.
3. Attach the age, the evidence and the limits.
4. Treat anything it sends as a claim to check.
5. Count its use.
6. Cut it off without touching anyone else.

**7. Dependencies.** Has to exist first: Authority (CAP-28); Privacy, security and walls between customers (CAP-53); The connector framework (CAP-62); One picture of health care (CAP-63). From outside: counsel for employment, antitrust, research, device and compliance questions (DEP22). Build layer 8 of 10.

**8. Validation.** A made-up outside product tries to read another agency's patient, grant itself a permission and flood FAITH with requests. All three fail, and the agency hears about it.

**9. Decision boundaries.** FAITH may: answer, accept facts for checking, and send notices. FAITH never does this: let an outside product change a rule, a permission or a finding, or carry data from one agency to another.

**10. Failure conditions.** A partner keeps what it was only allowed to read. A helpful add-on asks for everything. A competitor learns how FAITH works by asking it ten thousand questions.

**11. User experience.** One page listing each outside product, what it may see, what it asked for this week and an off switch.

**12. Exceptions.** Two AI agents talking to each other, a tool the agency built for itself, and a vendor that gets bought by a competitor.

**13. Monitoring.** Requests refused, by product and reason, access nobody has used, and access exceptions still open (M11.11).

**14. Security.** Its own identity, its own limits and no shared keys. An answer carries no more than the person behind the request could see.

**15. Auditability.** Every question, every answer and every refusal.

**16. Recovery.** Cut off one product, then show exactly what it received.

**17. Acceptance tests.** The tests for HH-165, HH-442 in registers/REQUIREMENTS.csv, and this one: Connect a second product that asks in a different way. It has to get the same answer as the first, and nothing extra.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | Sign-in records (DAT-46) |
| Other places to look | A person opening FAITH. |
| How late is too late | Each outside product says how fresh it needs to be, and FAITH says how old the answer is. |
| How the information gets checked | A second product getting the same answer. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The agency for its own tools. Which kinds of company may connect at all is yours to decide (O53). |
| What has to stay true | The agreement is in force, and counsel's answer about legal status still fits how FAITH is used. |
| When a person steps in | A new kind of use, a new company, or a request that crosses organizations. |
| When it's cut back or stopped | The agreement ends, the product misuses what it gets, or its key may have leaked. |
| What happens to unfinished work | Requests in progress get a clear refusal, and the agency sees what stopped. |
| Who can change, take back or restore it | The agency for its own list. You and counsel for who's eligible. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Made-up outside products, friendly and hostile. |
| A real agency | Which tools agencies want connected first. |
| Access someone has to grant | The other company's yes to its side. |
| Independent validation | A security team that tries to get in. |
| A licensed or qualified professional | Counsel, on what this makes Vitalnote in law. |

## Where it stands

- Open decisions: O21, O53. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: The other company's yes to its side.
- Earlier work it carries: DOC-29, Ed4-21.
- Built, simulated or approved: no.
