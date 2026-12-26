# CAP-81 Knowing who to reach and how

First draft, checkpoint 0018. This is row CAP-81 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Works out the right person, the right number and the right way for this news and this hour, whether it's a patient, a coworker or an office across town.

**Carries** HH-544, HH-615. **Also serves** HH-187, HH-193, HH-357, HH-385, HH-542, HH-573.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Patient registration: name, birth date, phones, address, language and contacts (DAT-54) | Needs outside confirmation | Every chart has to hold it, because nobody gets admitted without it. A standard admission message or patient record carries it where a live connection is allowed. The referral packet has an earlier copy, often with whatever number the hospital had. |
| Coverage, on-call and contact lists (DAT-33) | Needs outside confirmation | Often on paper or in one person's head. |
| What staff, patients and families report to FAITH (DAT-35) | Unavailable | Doesn't exist until people use FAITH. |
| Phone number checks: what kind of line it is, and whether it changed hands (DAT-55) | Verified | The FCC's database says whether a number was given up after a certain date. What kind of line it is comes from a paid look-up. |

**3. Integrations.** Registration (INT-67), number checks (INT-68), the staff directory (INT-45), the on-call list and the agency's phone system (INT-70).

**4. Permissions.** The agency approves a table of what may travel which way, with privacy and counsel. A patient can ask for another way.

**5. Data contracts.** Takes in who needs to know, what it's about and by when. Gives out a person, an address and a way, with the next best one behind it.

**6. Processing logic**

1. Start from the job and find who holds it right now.
2. Check that they're on, able and allowed.
3. Look up every way to reach them, and when each one last worked.
4. Rule out the ways this news can't travel.
5. Rule out anything they've said no to, unless it's an emergency.
6. Match the way to the time left and to how this person usually answers.
7. Show the agency's own name and number.
8. Have a second way ready before the first one goes.

**7. Dependencies.** Has to exist first: Matching people and records (CAP-02); Authority (CAP-28); Privacy, security and walls between customers (CAP-53); Setup at any size (CAP-56). Works alongside: Checking someone can take it (CAP-20); Signing a patient up (CAP-75). From outside: current coverage, on-call and contact lists at each agency (DEP35); FAITH's own suppliers: hosting, AI models, texting, phone, fax, maps and drug information (DEP40). Build layer 8 of 10.

**8. Validation.** A thousand made-up people with old numbers, shared phones, hearing loss and odd hours. Score who got reached, by which way and on which try.

**9. Decision boundaries.** FAITH may: pick the way, inside the table the agency approved. FAITH never does this: put a diagnosis or a result in an ordinary text unless she asked for it that way, show a clinician's own number, or guess at an address for anything private.

**10. Failure conditions.** The number belongs to a stranger now. Her daughter answers for her and doesn't say so. The doctor's fax machine moved in March.

**11. User experience.** Mary: text first. Calls after 10, and let it ring, she's slow to the phone. Her daughter Ana can hear about visits and supplies, and nothing else.

**12. Exceptions.** No phone, a phone someone else controls, a facility's front desk, a person who can't read, and an office that only takes faxes.

**13. Monitoring.** Numbers that were wrong (WM-111), time to a real answer by group (WM-128) and unsuccessful contact (M05.12).

**14. Security.** Contact details are patient information. Nobody changes one over the phone without a call back to the number on file (S402).

**15. Auditability.** Which way it picked, what it knew at the time and whether it worked.

**16. Recovery.** Fix the number where it started, then look at everything else that went there.

**17. Acceptance tests.** The tests for HH-544, HH-615 in registers/REQUIREMENTS.csv, and this one: Give it a lab result, a visit time, a diagnosis, a door code and a death, for five different people. Each one goes the way the table says, and nobody gets reached at a number that changed hands.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38); patient registration (DAT-54) |
| What full strength takes | On-call lists (DAT-33); what people tell FAITH (DAT-35); phone number checks (DAT-55) |
| Other places to look | Whoever at the front desk has called her for years. |
| How late is too late | Before the message has to go. |
| How the information gets checked | Somebody reaches her at it. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Patient registration a day old. |
| Late information | Degraded | Patient registration two days late. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | Patient registration three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The administrator, with privacy and counsel. |
| What has to stay true | The table is approved, and addresses were checked within the time the agency set. |
| When a person steps in | Nobody can be reached by any allowed way, or the news is bad. |
| When it's cut back or stopped | Something private reaches the wrong person. |
| What happens to unfinished work | A person calls. |
| Who can change, take back or restore it | The administrator, with privacy. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every mix of person, news, hour and way. |
| A real agency | Which numbers really work. |
| Access someone has to grant | A number checking service, and the phone company. |
| Independent validation | A privacy review of the table. |
| A licensed or qualified professional | Counsel on what may go by text, state by state. |

## Where it stands

- Open decisions: O10, O36. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: A number checking service, and the phone company.
- Built, simulated or approved: no.
