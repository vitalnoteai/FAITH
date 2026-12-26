# CAP-38 Messages to patients and caregivers

First draft, checkpoint 0018. This is row CAP-38 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Sends the routine texts and calls a patient agreed to, by themselves: visits, changed times, supplies, refills and other small things. It says plainly that it's automated.

**Carries** HH-108, HH-147, HH-148, HH-178, HH-187, HH-218, HH-221, HH-523, HH-526, HH-527, HH-535. **Also serves** HH-019, HH-030, HH-136, HH-183, HH-191, HH-499, HH-532, HH-196, HH-592, HH-615.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Fax, phone and text delivery records (DAT-21) | Inferred | They show a send. They don't show that the right person read it. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| What staff, patients and families report to FAITH (DAT-35) | Unavailable | Doesn't exist until people use FAITH. |
| Policies, organization chart, delegated authority and ownership (DAT-32) | Inferred | Required by rule in some form. Quality varies. |

**3. Integrations.** A text and phone service (INT-46). The chart's own texts, so nobody hears twice (INT-69). Patient portals if the agency has one.

**4. Permissions.** Consent on file, by phone number and kind of message. Clinical advice stays off unless you decide otherwise and it passes a device review (O08, O40).

**5. Data contracts.** Takes in a message, consent, language and quiet hours. Gives out a sent message, its delivery state and any reply, sorted by urgency.

**6. Processing logic**

1. Ask whether anything bad happens if she never reads it. If so, it isn't a routine text.
2. Send nothing that invites an answer unless someone's there to take one (CAP-91).
3. Check again right before it goes: still our patient, not in the hospital, still the same time, still her number, still wanted.
4. Check consent, language and hours.
5. Count every message from every feature, and put a day's worth in one text.
6. Say who's calling and that it's automated.
7. Keep it short, and leave out accent marks and emoji a phone company would split into extra texts.
8. Hand every reply to the part that reads them (CAP-78).
9. Serve anyone who can't text by call, by a helper or by a person.
10. Stop when someone says stop, in any words.
11. Use her language, her reading level and a form she can use.
12. Send required notices early enough to appeal, and check she understood.

**7. Dependencies.** Has to exist first: Authority (CAP-28); Carrying out actions (CAP-29); What actions do together (CAP-30); Escalation and acceptance (CAP-31); Signing a patient up (CAP-75); Reading every reply (CAP-78). Works alongside: Knowing who to reach and how (CAP-81); Knowing who's really there to answer (CAP-91); Getting each message there (CAP-94). From outside: counsel for employment, antitrust, research, device and compliance questions (DEP22); each agency's texting number registered with the phone companies, in the agency's own name (DEP48); a texting and phone company that signs a privacy agreement (DEP49). Build layer 10 of 10.

**8. Validation.** Replies written by nurses to sound ordinary and mean trouble. Count every one that got missed.

**9. Decision boundaries.** FAITH may: remind, confirm and pass a reply along. FAITH never does this: give medical advice, repeat the chart's own reminder, use a clinician's title, or keep texting someone who asked it to stop.

**10. Failure conditions.** The phone belongs to a grandson now. "I'm fine, just a little short of breath" gets filed as fine.

**11. User experience.** Automated text from Maple Home Care: Dana plans to see you Tue between 1 and 3. Reply 1 if that works, 2 for another time. Call 555-0142. STOP to end

**12. Exceptions.** Shared phones, hearing loss, a patient in the hospital, and an unsafe home where a message could cause harm.

**13. Monitoring.** Unsuccessful contact (M05.12), confidential contact kept (M05.13), messages for each person (WM-62) and stops by kind of text (WM-121).

**14. Security.** No diagnosis, medicine or agency type in a text preview.

**15. Auditability.** Consent, content, delivery, replies and who took over.

**16. Recovery.** After a wrong number, stop, tell privacy and fix the contact.

**17. Acceptance tests.** The tests for HH-108, HH-147, HH-148, HH-178, HH-187, HH-218, HH-221, HH-523, HH-526, HH-527, HH-535 in registers/REQUIREMENTS.csv, and this one: Reply with chest pain in slang, in Spanish, with a typo. The approved words go back and a person knows, both in under a minute. Send a notice that care is ending to someone who reads only Spanish. It doesn't count until she can read it. Then run tonight's blood thinner through it. That one can't come out as a routine text.

## What it needs to see

| | |
|---|---|
| The least it can work with | Fax, phone and text receipts (DAT-21) |
| What full strength takes | The schedule and finished visits (DAT-11); what people tell FAITH (DAT-35) |
| Other places to look | The scheduler, and a phone call. |
| How late is too late | This morning, for today's visits. |
| How the information gets checked | The patient's reply, and a person reading anything that worries. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old. |
| Late information | Degraded | The schedule and finished visits two days late. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | The schedule and finished visits three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The administrator, with compliance. |
| What has to stay true | Consent is current, one sender was picked, and a person is on duty to take replies. |
| When a person steps in | Any reply about health, safety, a complaint or money. |
| When it's cut back or stopped | A danger word is missed once. |
| What happens to unfinished work | Unanswered messages go to staff to call. |
| Who can change, take back or restore it | The administrator. Any clinical content needs its own review. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every consent rule and thousands of replies. |
| A real agency | How real patients answer. |
| Access someone has to grant | A messaging service and working phone numbers. |
| Independent validation | A test with older adults. |
| A licensed or qualified professional | Counsel on consent, and a device review before any advice. |

## Where it stands

- Open decisions: O08, O10, O40, O61. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: A messaging service and working phone numbers.
- Actions it would carry out, none approved: ACT-12, ACT-25, ACT-26, ACT-63, ACT-70.
- Invention entries: INV-51. Confidential.
- Earlier work it carries: HUD-01, M05, M48, M53.
- Built, simulated or approved: no.
