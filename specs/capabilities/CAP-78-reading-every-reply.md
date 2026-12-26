# CAP-78 Reading every reply

First draft, checkpoint 0019. This is row CAP-78 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Reads each reply as it lands, looks for danger first, and gets it to something or someone that can handle it.

**Carries** HH-220, HH-533, HH-534, HH-547. **Also serves** HH-136, HH-148, HH-478, HH-505, HH-523, HH-581, HH-585, HH-592.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Fax, phone and text delivery records (DAT-21) | Inferred | They show a send. They don't show that the right person read it. |
| Coverage, on-call and contact lists (DAT-33) | Needs outside confirmation | Often on paper or in one person's head. |
| What staff, patients and families report to FAITH (DAT-35) | Unavailable | Doesn't exist until people use FAITH. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Medicines, allergies and diagnoses (DAT-14) | Needs outside confirmation | Diagnoses are in the assessment and the claim. The full medicine list usually isn't. |

**3. Integrations.** The texting and phone service, the on-call list, and every part of FAITH that's waiting for an answer.

**4. Permissions.** FAITH answers from a short list the agency approved. Everything else goes to a person.

**5. Data contracts.** Takes in a text, a voice message or a picture. Gives out what it means, how sure FAITH is and who has it now (REC-18).

**6. Processing logic**

1. Look for danger before anything else, in any language and any spelling. If it could be an emergency, it goes to CAP-92 that second.
2. Split a reply that says more than one thing (CAP-82).
3. Sort it: an answer, a change, a question, something new, a worry, stop, wrong person, someone has died, a complaint or can't tell.
4. Send danger to a person at once, by voice.
5. Answer only what's on the approved list.
6. Give something new to the part of FAITH that needs it, marked as her words.
7. Stop texts at once for a stop, a wrong number, a hospital stay or a death.
8. Send can't tell to a person.
9. Never repeat back what she wrote about being hurt.

**7. Dependencies.** Has to exist first: Checking the evidence (CAP-04); Authority (CAP-28); Escalation and acceptance (CAP-31). Works alongside: Triage (CAP-19); Is it already handled? (CAP-71); Understanding what was said (CAP-82); When it could be an emergency (CAP-92). From outside: a qualified person who answers, at every agency, every hour (DEP44); qualified translators for what a machine can't be trusted with (DEP50). Build layer 8 of 10.

**8. Validation.** Thousands of replies written by nurses, older adults and people who speak other languages, with danger hidden in the ordinary ones. Count the misses first.

**9. Decision boundaries.** FAITH may: sort, answer from the approved list, stop texts and wake the right person. FAITH never does this: give medical advice, decide she's fine, or leave a reply with nobody's name on it.

**10. Failure conditions.** "I'm ok, just can't lay flat." A thumbs up to a question that wasn't yes or no. The person holding the phone is the one hurting her.

**11. User experience.** Automated line, Maple Home Care. We got your message and we're asking a nurse to call you. If it could be an emergency, call 911 now. Don't wait for us.

**12. Exceptions.** Voice messages, pictures, emoji, two people on one phone, a joke, and a reply to last week's text.

**13. Monitoring.** Time from a worrying reply to a person (WM-114), danger in a reply that FAITH missed (WM-115), and news the patient told us first (WM-117).

**14. Security.** The answer to a worrying reply says nothing about what she wrote, because someone else may be reading.

**15. Auditability.** The reply, what FAITH took it to mean, how sure it was, who got it and when.

**16. Recovery.** When a meaning was wrong, call her, then look for every other reply that was read the same way.

**17. Acceptance tests.** The tests for HH-220, HH-533, HH-534, HH-547 in registers/REQUIREMENTS.csv, and this one: Two hundred replies with ten dangerous ones hidden, two of them in Spanish and one that starts with yes. All ten reach a person in under a minute, and a person gets everything FAITH can't place.

## What it needs to see

| | |
|---|---|
| The least it can work with | Fax, phone and text receipts (DAT-21) |
| What full strength takes | Medicines, allergies and diagnoses (DAT-14); on-call lists (DAT-33); what people tell FAITH (DAT-35) |
| Other places to look | A person on duty reading the thread. |
| How late is too late | Seconds for danger. The rest can wait for the next look. |
| How the information gets checked | A person reads a sample, and planted replies. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Medicines, allergies and diagnoses in part, and a day old. |
| Late information | Degraded | Medicines, allergies and diagnoses two days late. |
| A copy of the chart's database | Partly supported | Medicines, allergies and diagnoses a few hours behind. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | Medicines, allergies and diagnoses three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The clinical manager, with Vitalnote on what FAITH looks for. |
| What has to stay true | Someone qualified is on duty to take what FAITH can't, and a test has proved it (CAP-91). |
| When a person steps in | Anything about health, safety, money, a complaint or a death, and anything it can't tell. |
| When it's cut back or stopped | One dangerous reply gets missed. Every reply goes to a person until it's fixed. |
| What happens to unfinished work | Unread replies go to the person on duty, possible danger first. |
| Who can change, take back or restore it | The clinical manager and Vitalnote. What counts as danger takes a clinician. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every kind of reply we can think of, and some written by people who don't tell us. |
| A real agency | What real patients write. |
| Access someone has to grant | A texting service. |
| Independent validation | Someone outside who plants replies. |
| A licensed or qualified professional | A clinician on danger words, and a device review of the danger check. |

## Where it stands

- Open decisions: O08, O40, O59, O63. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: A texting service.
- Actions it would carry out, none approved: ACT-68, ACT-71.
- Invention entries: INV-50. Confidential.
- Built, simulated or approved: no.
