# CAP-69 Protections every agency inherits

First draft, checkpoint 0018. This is row CAP-69 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Holds the protections every agency starts with, says what each one makes sure happens, and lets an agency add to them or tighten them. Nobody can switch one off.

**Carries** HH-215, HH-216, HH-477, HH-483 to HH-487, HH-489, HH-490, HH-519. **Also serves** HH-017, HH-039, HH-076, HH-140, HH-156, HH-346, HH-366, HH-478.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Rule text: federal law, CMS guidance, state law (DAT-26) | Verified | Federal text is public. State rules have to be collected one state at a time. |
| Accreditation and professional standards (DAT-27) | Unavailable | Many are licensed. Vitalnote holds no license today. |
| Policies, organization chart, delegated authority and ownership (DAT-32) | Inferred | Required by rule in some form. Quality varies. |
| Coverage, on-call and contact lists (DAT-33) | Needs outside confirmation | Often on paper or in one person's head. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |

**3. Integrations.** None. It reads the rule library and each agency's own policy.

**4. Permissions.** A protection governs nothing until a clinician, counsel and you have each said yes. An agency can add one or make one stricter, inside its own authority.

**5. Data contracts.** Eighteen facts about each protection (REC-13), with the draft text in registers/PROTECTIONS.csv. Takes in a finding. Gives out what has to happen, who does each part, and by when.

**6. Processing logic**

1. Work out which protections apply to this person, place and payer.
2. Say which of the six duties each one carries.
3. Put the strictest version in force.
4. Send the finding on with its duties attached.
5. Raise the level when things get worse, and note what would bring it back.
6. Refuse anything that would loosen one.
7. Test every line on a schedule and propose changes to people.

**7. Dependencies.** Has to exist first: The rule library (CAP-07). Works alongside: Triage (CAP-19); Escalation and acceptance (CAP-31); Getting a capability approved (CAP-49). From outside: qualified clinical, coding, compliance and statistics reviewers (DEP11); counsel for employment, antitrust, research, device and compliance questions (DEP22); each state's current list of who has to report abuse, to whom and how fast (DEP45). Build layer 4 of 10.

**8. Validation.** Plant one case on each side of every line. Then have a nurse and a lawyer, working apart, try to find a danger the list lets through.

**9. Decision boundaries.** FAITH may: apply, raise and propose. FAITH never does this: lower a minimum, hold back a notice a rule requires, or treat a draft as approved.

**10. Failure conditions.** A line is so broad it fires all day. Two lines ask for opposite things. A state changes its rule and nobody notices. An agency adds thirty of its own.

**11. User experience.** For staff, one short sentence with the reason. For leaders, one page with every line, where it comes from and what it caught this month.

**12. Exceptions.** A line that breaks a patient's right, a tribal or military setting with its own rules, and a line that can't be met with the people an agency has.

**13. Monitoring.** What each protection catches, misses and costs (WM-107), dangers FAITH never found (WM-96) and wrong silences (WM-67).

**14. Security.** The lines sit in a store of their own. The part of FAITH that uses them can't write to it.

**15. Auditability.** Every version, who approved it, what it replaced and every time it was raised.

**16. Recovery.** Bring back the last approved version, then recheck everything it touched while it was wrong.

**17. Acceptance tests.** The tests for HH-215, HH-216, HH-477, HH-483 to HH-487, HH-489, HH-490, HH-519 in registers/REQUIREMENTS.csv, and this one: Load the 42 drafts. FAITH has to refuse to use any of them. Approve one, and only that one may start to work.

## What it needs to see

| | |
|---|---|
| The least it can work with | The rules themselves (DAT-26); policies and the organization chart (DAT-32) |
| What full strength takes | Accreditation standards (DAT-27); on-call lists (DAT-33) |
| Other places to look | Counsel, each state's own site and the accreditor. |
| How late is too late | Before an agency starts, and the day a rule changes. |
| How the information gets checked | A clinician and counsel read each line beside its source. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Accreditation standards in part. |
| Late information | Fully supported | Everything it needs is there and on time. |
| A copy of the chart's database | Partly supported | Accreditation standards in part. |
| A direct chart connection | Partly supported | Accreditation standards in part. |
| Things go wrong | Degraded | Accreditation standards in part. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | You, with a clinician and counsel. Who keeps the list after that is open (O51, O56). |
| What has to stay true | Every line has its three names and its source is still in force. |
| When a person steps in | Any change to a line, any clash between two, and any danger no line covers. |
| When it's cut back or stopped | A line turns out to be doing harm. A person decides the same day what stands in for it. |
| What happens to unfinished work | Duties already started keep going under the old version until someone finishes them. |
| Who can change, take back or restore it | You, a clinician and counsel for the minimum. Each agency for its own additions. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every line, on both sides, with the truth known. |
| A real agency | Which lines catch real harm, and what they cost in time. |
| Access someone has to grant | Each agency's policies and state. |
| Independent validation | A yearly look by someone who had no part in writing them. |
| A licensed or qualified professional | A clinician, a pharmacist and counsel, before any line is used. |

## Where it stands

- Open decisions: O33, O40, O51, O56. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: each agency's policies and state.
- Invention entries: INV-43. Confidential.
- Earlier work it carries: Ed4-E06.
- Built, simulated or approved: no.
