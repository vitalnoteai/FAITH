# CAP-64 What FAITH can and can't see

First draft, checkpoint 0016. This is row CAP-64 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Keeps a living picture of each agency's information: what's connected, what each source really shows, how old it is, what's missing and what that weakens, so a blind spot never turns into a finding.

**Carries** HH-428 to HH-430, HH-449, HH-450. **Also serves** HH-020, HH-053, HH-333, HH-427, HH-434, HH-459, HH-479, HH-493.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Sign-in and access records (DAT-46) | Inferred | Most agencies have a sign-in system, and its logs belong to them. |
| Status pages, change notices and outage updates from connected systems (DAT-47) | Inferred | Vendors post them on their own terms and timing. WellSky did during its December 2026 outage. |
| The agency's contracts with its vendors, and interface terms (DAT-48) | Needs outside confirmation | Each agency holds its own. One Homecare Homebase contract from 2014 is public, and so are the outside developer terms of four chart companies. |

**3. Integrations.** A check on every connection that doesn't go through the connection itself, and each vendor's status page.

**4. Permissions.** Reads only. Each agency sees its own picture. Vitalnote sees counts and ages, and no patient.

**5. Data contracts.** Takes in Connection records, counts, ages and gaps. Gives out what can be seen and how well, and one of five support states for every capability.

**6. Processing logic**

1. List every system the agency uses, connected or not.
2. Compare what should have arrived with what did, using something independent.
3. Give every gap one of three answers: it didn't happen, it's waiting, or it couldn't be seen from here.
4. Follow the gap to every capability, patient and deadline that leans on it.
5. Look for the answer somewhere else.
6. Say what would make the picture better.
7. Work out each capability's state again.

**7. Dependencies.** Has to exist first: Connections to other systems (CAP-01). Works alongside: Checking the evidence (CAP-04); FAITH's own twin (CAP-12). From outside: people who look after connections every day (DEP42). Build layer 6 of 10.

**8. Validation.** Hide one branch's visits while the connection stays green. FAITH has to say it can't see them, and accuse nobody.

**9. Decision boundaries.** FAITH may: hold or soften a finding, change a capability's state, and ask for the missing piece. FAITH never does this: call silence a missed visit, show old news as new, or hide a blind spot because it looks bad.

**10. Failure conditions.** The only list of expected visits comes from the same broken feed. Everyone gets used to the gap warning. A source sends blanks and calls it a success.

**11. User experience.** A strip across the top of every screen: what FAITH can't see right now, and which answers that touches.

**12. Exceptions.** Things no system ever records, such as the neighbor who helped her up. A source that's right and three days late. Two sources that are really one.

**13. Monitoring.** Findings that were really blind spots (WM-85), hours in each support state (WM-86), service groups nobody can see (M12.18) and complete sources (M12.03).

**14. Security.** Says that something is hidden from this reader when that's allowed, and never what it is.

**15. Auditability.** What could be seen at any moment, so a later reader knows what FAITH could have known.

**16. Recovery.** When the feed comes back, every finding held or softened during the gap gets worked again.

**17. Acceptance tests.** The tests for HH-428 to HH-430, HH-449, HH-450 in registers/REQUIREMENTS.csv, and this one: Stop payment files for two weeks and hospital notices from one county. Every capability has to show the right state, and no clinician may be blamed for anything in the gap.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | Sign-in records (DAT-46); vendor notices (DAT-47) |
| Other places to look | The outside monitor, the vendor's status page and the person who noticed. |
| How late is too late | Minutes. It has to know before the people relying on it do. |
| How the information gets checked | A planted gap it has to find. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The agency, with its first connection. It can't be turned off while FAITH makes findings. |
| What has to stay true | Something independent says what should have arrived, for each source that matters. |
| When a person steps in | A blind spot touches care today, or the only way to know is to ask someone. |
| When it's cut back or stopped | It runs as long as FAITH does. If it fails, new findings wait. |
| What happens to unfinished work | Held findings show what they're waiting for. |
| Who can change, take back or restore it | Vitalnote for the method. The agency for what it expects from each source. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every kind of gap with the truth known, under all six information conditions. |
| A real agency | The gaps a real agency lives with and never noticed. |
| Access someone has to grant | Status notices and expected counts from vendors. |
| Independent validation | A reviewer who plants gaps and counts what FAITH missed. |
| A licensed or qualified professional | A nurse, on which gaps are dangerous. |

## Where it stands

- Open decisions: O03, O04, O36. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: status notices and expected counts from vendors.
- Invention entries: INV-32, INV-33, INV-34. Confidential.
- Earlier work it carries: REQ-028, Ed4-E01, Ed4-21, Ed4-I01.
- Built, simulated or approved: no.
