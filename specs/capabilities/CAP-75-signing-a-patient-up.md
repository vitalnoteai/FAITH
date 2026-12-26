# CAP-75 Signing a patient up

First draft, checkpoint 0018. This is row CAP-75 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Takes a new patient's details from registration, checks the number, asks her once, and turns everything on when she says yes.

**Carries** HH-191, HH-193, HH-524, HH-525, HH-542, HH-543. **Also serves** HH-147, HH-187, HH-523, HH-535.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Patient registration: name, birth date, phones, address, language and contacts (DAT-54) | Needs outside confirmation | Every chart has to hold it, because nobody gets admitted without it. A standard admission message or patient record carries it where a live connection is allowed. The referral packet has an earlier copy, often with whatever number the hospital had. |
| Phone number checks: what kind of line it is, and whether it changed hands (DAT-55) | Verified | The FCC's database says whether a number was given up after a certain date. What kind of line it is comes from a paid look-up. |
| Referral packets and outside records (DAT-15) | Needs outside confirmation | Arrive by fax, portal or message. The agency can forward its own copies. |
| What staff, patients and families report to FAITH (DAT-35) | Unavailable | Doesn't exist until people use FAITH. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |

**3. Integrations.** The chart's registration feed or patient list, the referral packet, a number check and the texting service (INT-46, INT-67, INT-68).

**4. Permissions.** Intake asks before the first text goes. Her yes covers only the kinds she was told about.

**5. Data contracts.** Takes in a name, birth date, phones, address, language and contacts. Gives out one contact for each person, what they agreed to and proof of it (REC-17).

**6. Processing logic**

1. Pick up the new patient from registration, so nobody types her in twice.
2. Fill in eight things: her number, who she is, who may speak for her, what she's allowed, her language, what makes it usable for her, how she likes to be reached and any limits.
3. Check what kind of line it is and whether it changed hands.
4. Look for the same number on another patient.
5. Have intake ask on the call they're already making: is it all right to text you here?
6. Send one text that confirms the number and asks for her yes.
7. Turn on the kinds she agreed to.
8. If she doesn't answer, have the nurse ask at the first visit and save the number in her phone.
9. Offer a call in place of a text for a landline, or for anyone who'd rather.
10. Ask who else should hear, and about what, then get that person's yes too.
11. Keep the exact words, the time and the answer.
12. Send any correction she makes back to intake.

**7. Dependencies.** Has to exist first: Matching people and records (CAP-02); Authority (CAP-28); Privacy, security and walls between customers (CAP-53). Works alongside: Messages to patients and caregivers (CAP-38); Setup at any size (CAP-56); Knowing who to reach and how (CAP-81). From outside: Homecare Homebase data and embedded access (DEP01); FAITH's own suppliers: hosting, AI models, texting, phone, fax, maps and drug information (DEP40); each agency's texting number registered with the phone companies, in the agency's own name (DEP48); a texting and phone company that signs a privacy agreement (DEP49). Build layer 8 of 10.

**8. Validation.** A thousand made-up registrations with every kind of wrong number. Then twenty people over 75 try it cold, and someone watches where they get stuck.

**9. Decision boundaries.** FAITH may: ask once, remind once and turn on what she agreed to. FAITH never does this: make care depend on a yes, count silence as a yes, or tell a stranger whose number it used to be.

**10. Failure conditions.** The hospital's number is four years old. Two sisters share one phone. Her son said yes for her, and she never knew.

**11. User experience.** Automated text from Maple Home Care for Mary. Reply YES to confirm your number and get texts on visits, supplies and refills. STOP for none. Call 555-0142

**12. Exceptions.** Someone who can't decide for herself, a shared phone, a patient who lives in a facility, a home that isn't safe, and a person who writes in another language.

**13. Monitoring.** Patients signed up and why the rest aren't (WM-110), and numbers that were wrong (WM-111).

**14. Security.** The first text says nothing about her health. A wrong number learns the agency's name and a first name, and nothing else.

**15. Auditability.** What she was shown, what she answered, who asked, and every change since.

**16. Recovery.** Stop, tell privacy if a stranger got anything, and have a person find the right number.

**17. Acceptance tests.** The tests for HH-191, HH-193, HH-524, HH-525, HH-542, HH-543 in registers/REQUIREMENTS.csv, and this one: Register thirty patients, some with gaps in all eight things, and see who gets asked for each one. Twenty of them: one landline, one number that changed hands, one daughter's cell and one who answers in Spanish. Nobody types a name twice, every yes has proof, and the stranger learns nothing about her care.

## What it needs to see

| | |
|---|---|
| The least it can work with | Patient registration (DAT-54) |
| What full strength takes | Referral packets and outside records (DAT-15); what people tell FAITH (DAT-35); phone number checks (DAT-55) |
| Other places to look | The referral packet, the intake call and the nurse at the first visit. |
| How late is too late | Same day, so she's signed up before the first visit. |
| How the information gets checked | Her own yes, from that phone. |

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
| Who can authorize it | The administrator, with compliance and counsel on the wording. |
| What has to stay true | Intake asked her, and the words are the approved ones. |
| When a person steps in | No answer, a no, a question, or anyone who legally decides for her. |
| When it's cut back or stopped | A stranger gets a second text, or a yes can't be proved. |
| What happens to unfinished work | Anyone who isn't signed up goes on the call list, like today. |
| Who can change, take back or restore it | The administrator, with counsel on the words. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every kind of number, answer and language. |
| A real agency | How many really say yes. |
| Access someone has to grant | The chart's registration feed and a number check. |
| Independent validation | Older adults trying it cold. |
| A licensed or qualified professional | Counsel on consent, state by state. |

## Where it stands

- Open decisions: O10. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: The chart's registration feed and a number check.
- Actions it would carry out, none approved: ACT-61.
- Built, simulated or approved: no.
