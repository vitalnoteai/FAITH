# CAP-29 Carrying out actions

First draft, checkpoint 0016. This is row CAP-29 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Does exactly what was approved, once, in FAITH's own name, and tracks nine stages until there's proof it worked.

**Carries** HH-149, HH-308, HH-322 to HH-326, HH-436 to HH-438. **Also serves** HH-005, HH-095, HH-171, HH-305, HH-412, HH-487.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Live chart connection, read and write (DAT-18) | Needs outside confirmation | Homecare Homebase offers it to certified partners by HL7 and FHIR. It works closely with SHP and now sells products that compete with FAITH. |
| Fax, phone and text delivery records (DAT-21) | Inferred | They show a send. They don't show that the right person read it. |
| Claim replies: file accepted, claim accepted, status (DAT-05) | Verified | Three separate answers. A file can be accepted while the claim inside it is rejected. |
| Payments and remittances (835) (DAT-06) | Verified | One national format. A Medicare file stays in the mailbox only 14 days. |
| Electronic visit verification records (DAT-20) | Needs outside confirmation | Each state picks its own system for Medicaid visits. Some publish a specification anyone can build to. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |

**3. Integrations.** Any system that lets FAITH write, send or file. Each one is tested for what it can prove.

**4. Permissions.** A fresh one-time permit for each action. Nothing standing. Reading, being told, drafting, adding, changing, sending and undoing are separate abilities, each with its own permission and proof.

**5. Data contracts.** Takes in an approved action with its exact content. Gives out nine stages with evidence, an undo plan and any part still unsettled.

**6. Processing logic**

1. Read the patient, evidence, version, permission and rule once more.
2. Get the permit.
3. Compare what's about to leave with what was approved, and go back to the person if it changed in a way that matters.
4. Do it once, under one identity.
5. Look for proof from the other side.
6. Mark unknown when there's none and go look.
7. If part of it failed, protect the patient first, then line up the rest.
8. Close when every system agrees.

**7. Dependencies.** Has to exist first: Connections to other systems (CAP-01); Matching people and records (CAP-02); Authority (CAP-28); What actions do together (CAP-30); Getting a capability approved (CAP-49). From outside: test systems and action receipts from each vendor (DEP28). Build layer 9 of 10.

**8. Validation.** Simulated systems that accept, refuse, stay silent, answer late and answer twice. No second effect, ever, and no false claim of success.

**9. Decision boundaries.** FAITH may: carry out the approved steps, try again when it's proven safe, and undo what it's allowed to undo. FAITH never does this: repeat an action it can't confirm, change the content after approval or call sent the same as done.

**10. Failure conditions.** The line drops after sending. The record changed between the check and the write. Half of a two-part job lands.

**11. User experience.** Asked, approved, sent, received, done, checked. One line that fills in as proof arrives.

**12. Exceptions.** A system that never answers, an approval that expires mid-job, and an undo that comes too late.

**13. Monitoring.** Unknown outcomes (WM-49), stopped by the last check (WM-50), repeat effects (WM-51), failed deliveries (M12.08), and what left compared with what was authorized (WM-94).

**14. Security.** Permits are single use and die in minutes. Content is sealed at approval.

**15. Auditability.** Who asked, who approved, what went out, what came back and when.

**16. Recovery.** After a crash, look up every open action at the other system before doing anything new.

**17. Acceptance tests.** The tests for HH-149, HH-308, HH-322 to HH-326, HH-436 to HH-438 in registers/REQUIREMENTS.csv, and this one: Cut the connection right after a claim leaves. FAITH has to say unknown, look it up and send nothing twice.

## What it needs to see

| | |
|---|---|
| The least it can work with | Fax, phone and text receipts (DAT-21); FAITH's own records (DAT-38) |
| What full strength takes | Claim replies (DAT-05); a live chart connection (DAT-18); visit verification records (DAT-20) |
| Other places to look | A person doing it by hand, and a call to confirm. |
| How late is too late | Right before the action. Anything older gets read again first. |
| How the information gets checked | The other system's own answer, matched to what was sent. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | No live chart connection. |
| Late information | Degraded | The chart can't show what's still on the devices. |
| A copy of the chart's database | Partly supported | No live chart connection. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | Claim replies three days old; no live chart connection. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Set for each kind of action (ACT-01 to ACT-60). |
| What has to stay true | The other system still behaves the way it did in testing. |
| When a person steps in | The outcome stays unknown past its window, or part of a job failed. |
| When it's cut back or stopped | Any second effect, or two unknowns in a row at one system. |
| What happens to unfinished work | Open actions go to the named owner with their stage and what's safe to do next. |
| Who can change, take back or restore it | The owner of that kind of action, with Vitalnote. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every stage, every failure and every order of events. |
| A real agency | What each outside system really returns. |
| Access someone has to grant | Write access and a test system from each vendor. |
| Independent validation | A security review of permits. |
| A licensed or qualified professional | None beyond the approval for each action. |

## Where it stands

- Open decisions: O04, O11, O47. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: write access and a test system from each vendor.
- Invention entries: INV-17. Confidential.
- Earlier work it carries: REQ-054, REQ-055, REQ-056, REQ-121, REQ-156, REQ-157, Ed4-P04, Ed4-P08, Ed4-P09.
- Built, simulated or approved: no.
