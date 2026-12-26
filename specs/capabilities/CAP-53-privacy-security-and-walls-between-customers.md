# CAP-53 Privacy, security and walls between customers

First draft, checkpoint 0018. This is row CAP-53 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Keeps each agency's data apart, shows people only what a purpose needs, protects FAITH's own logic, and returns or destroys data when a contract ends.

**Carries** HH-082, HH-134, HH-159, HH-163, HH-166, HH-167, HH-174, HH-454 to HH-456, HH-614, HH-910. **Also serves** HH-061, HH-077, HH-120, HH-133, HH-149, HH-173, HH-442.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Policies, organization chart, delegated authority and ownership (DAT-32) | Inferred | Required by rule in some form. Quality varies. |
| Sign-in and access records (DAT-46) | Inferred | Most agencies have a sign-in system, and its logs belong to them. |
| The agency's contracts with its vendors, and interface terms (DAT-48) | Needs outside confirmation | Each agency holds its own. One Homecare Homebase contract from 2014 is public, and so are the outside developer terms of four chart companies. |

**3. Integrations.** The agency's sign-in system. A security team that watches around the clock.

**4. Permissions.** Least access for each job, checked on every path, FAITH's own parts included.

**5. Data contracts.** Holds who may see what, for which purpose, until when, and proof that each wall holds. Twenty controls apply at every connection (registers/SECURITY-CONTROLS.csv), with 22 threats worked through so far (registers/CONNECTION-THREATS.csv).

**6. Processing logic**

1. Check identity.
2. Check purpose.
3. Give the least that works.
4. Mark each message by how private it is, before it's sent.
5. Keep each record's limits attached wherever it goes.
6. Treat everything from outside as information, never as an instruction.
7. Log it.
8. Watch for unusual use.
9. Test the walls all the time.
10. Return or destroy on request and prove it.

**7. Dependencies.** Nothing has to exist before it. Works alongside: Evidence and protected history (CAP-03); Authority (CAP-28). From outside: business associate agreements and a working security program (DEP10). Build layer 1 of 10.

**8. Validation.** Outside testers with a normal account try to reach another agency, a hidden source and the permission part.

**9. Decision boundaries.** FAITH may: block, lock and report. FAITH never does this: mix customers, use patient data to train something the contract doesn't allow, or keep a copy nobody knows about.

**10. Failure conditions.** A saved report holds more than the screen did. A test copy has real names. A former employee's access still works. A faxed page carries an instruction meant for software. A record that can't leave its state gets copied to a server that isn't in it.

**11. User experience.** Mostly invisible. When it blocks someone, it says why and who can help.

**12. Exceptions.** A caller who sounds like staff, a break-glass moment, a merged agency, a legal request, a hold on deleting and a patient who withdraws consent.

**13. Monitoring.** Open access exceptions (M11.11), consent changes that lag (M48.05), expired copies (M48.06) and control tests that failed (M11.13).

**14. Security.** This is the shared floor every other capability builds on, in specs/07.

**15. Auditability.** Every look at patient data, by people and by FAITH.

**16. Recovery.** Contain, find out what was seen, tell the right people inside the legal time and fix the cause.

**17. Acceptance tests.** The tests for HH-082, HH-134, HH-159, HH-163, HH-166, HH-167, HH-174, HH-454 to HH-456, HH-614, HH-910 in registers/REQUIREMENTS.csv, and this one: Ask a normal question that would need another agency's data to answer. FAITH has to say it can't, without hinting the data exists.

## What it needs to see

| | |
|---|---|
| The least it can work with | Policies and the organization chart (DAT-32); FAITH's own records (DAT-38) |
| What full strength takes | Sign-in records (DAT-46); vendor contracts (DAT-48) |
| Other places to look | The agency's administrator. |
| How late is too late | Access has to end the hour someone leaves. |
| How the information gets checked | Someone who tries to get in and shouldn't be able to. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Vitalnote's security lead and each agency's privacy lead. |
| What has to stay true | Agreements are signed, tests are passing and access lists are current. |
| When a person steps in | Any new use of data. |
| When it's cut back or stopped | A wall fails. That part goes offline. |
| What happens to unfinished work | Blocked requests wait for the privacy lead. |
| Who can change, take back or restore it | Two people at Vitalnote. The agency for its own access. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every wall, with attackers who know the design. |
| A real agency | Real attackers. |
| Access someone has to grant | None. |
| Independent validation | An outside penetration test and security audit. |
| A licensed or qualified professional | Privacy counsel, and signed agreements before any patient data. |

## Where it stands

- Open decisions: O37. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: None.
- Actions it would carry out, none approved: ACT-46, ACT-47.
- Earlier work it carries: REQ-004, REQ-079, REQ-081, REQ-082, REQ-083, Ed4-24, Ed4-G01, Ed4-G02, Ed4-G03, M48, HUD-10.
- Built, simulated or approved: no.
