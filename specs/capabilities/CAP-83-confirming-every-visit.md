# CAP-83 Confirming every visit

First draft, checkpoint 0018. This is row CAP-83 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Keeps a record for every visit of who said yes, to which version of it, how they said it and whether it still counts.

**Carries** HH-196, HH-228, HH-550 to HH-552, HH-554 to HH-556, HH-564. **Also serves** HH-105, HH-150, HH-219, HH-532, HH-548, HH-549.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| What staff, patients and families report to FAITH (DAT-35) | Unavailable | Doesn't exist until people use FAITH. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Electronic visit verification records (DAT-20) | Needs outside confirmation | Each state picks its own system for Medicaid visits. Some publish a specification anyone can build to. |
| Fax, phone and text delivery records (DAT-21) | Inferred | They show a send. They don't show that the right person read it. |
| Prior authorizations and payer decisions (DAT-22) | Needs outside confirmation | Electronic routes start for many plans on January 1, 2027. Original Medicare isn't included. Others still use portals and fax. |

**3. Integrations.** The chart's schedule, read, and written where that's allowed (INT-16, INT-19), visit verification (INT-33), and every way a patient or clinician can answer.

**4. Permissions.** Whoever takes a yes writes it down under their own name. Only an authorized person can say yes for her.

**5. Data contracts.** Takes in the visit, its order and each answer. Gives out one record for the visit with three yeses and five facts (REC-20).

**6. Processing logic**

1. Give every version of a visit its own number.
2. Ask the clinician to accept it, and the patient to agree to a window.
3. Take a yes from anywhere: a text, a call, the last visit, a helper or another system.
4. Check that whoever answered may speak for her.
5. Read the schedule back and compare all three.
6. When something changes, work out which yeses still count.
7. Ask again only when it's a change she'd care about.
8. Keep no answer, never arrived, refused, canceled, moved, can't be reached and in the hospital apart.
9. Keep confirmed, completed, documented, verified and billable apart.
10. When ordered care is missed, try to reschedule, tell the practitioner and write down what the miss could do to her.

**7. Dependencies.** Has to exist first: Authority (CAP-28); One record of every conversation (CAP-80); Knowing who to reach and how (CAP-81). Works alongside: Scheduling (CAP-33); Electronic visit verification (CAP-39); Booking and moving visits with the patient (CAP-77); Understanding what was said (CAP-82). From outside: Homecare Homebase data and embedded access (DEP01); current coverage, on-call and contact lists at each agency (DEP35). Build layer 9 of 10.

**8. Validation.** A thousand simulated visits with changes, helpers and silence, checked against what each person really agreed to.

**9. Decision boundaries.** FAITH may: ask, record, compare, and show what's missing. FAITH never does this: count silence as a yes, carry an old yes to a new version, or call a visit completed because it was confirmed.

**10. Failure conditions.** Her son says yes for her and she never knew. A yes for Thursday with Dana gets counted for a new nurse at a new hour. The chart says one time and the calendar on her refrigerator says another.

**11. User experience.** Thu 1 to 3, Dana, wound care. Mary said yes by phone Tue 4:12, taken by Luis. Dana accepted. The chart matches.

**12. Exceptions.** A patient who loses track of days, two disciplines in one hour, a visit added the same day, a facility that answers for her, and a language nobody on duty speaks.

**13. Monitoring.** Visits fully confirmed by the evening before (WM-129), yeses that stopped counting (WM-130), confirmed missed visits (M02.04) and trips to an empty house (WM-113).

**14. Security.** A confirmation never says why she needs the visit.

**15. Auditability.** Six facts on each yes, and every version of the visit.

**16. Recovery.** Put back the last version everyone agreed to, then call whoever was told something else.

**17. Acceptance tests.** The tests for HH-196, HH-228, HH-550 to HH-552, HH-554 to HH-556, HH-564 in registers/REQUIREMENTS.csv, and this one: Take one visit through its order, a yes by phone, a new time, a new nurse and a hospital stay. At every point the record says who agreed to what, and nothing shows as fully confirmed without all three.

## What it needs to see

| | |
|---|---|
| The least it can work with | The schedule and finished visits (DAT-11) |
| What full strength takes | Orders and signatures (DAT-13); fax, phone and text receipts (DAT-21); what people tell FAITH (DAT-35) |
| Other places to look | The clinician, the patient and the calendar on her refrigerator. |
| How late is too late | The evening before, and minutes on the day itself. |
| How the information gets checked | The chart's schedule, read back, and a sample of patients asked. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old; orders and signatures in part, and a day old. |
| Late information | Degraded | The schedule and finished visits two days late; orders and signatures two days late. |
| A copy of the chart's database | Partly supported | The schedule and finished visits a few hours behind; orders and signatures a few hours behind. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | The schedule and finished visits three days old; orders and signatures three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The clinical manager. |
| What has to stay true | The schedule was read in the last few minutes, and it's written down which changes need a new yes. |
| When a person steps in | A refusal, silence after the second ask, a clinician she won't accept, or an answer from someone who may not speak for her. |
| When it's cut back or stopped | Something shows as confirmed and nobody agreed to it. |
| What happens to unfinished work | The scheduler gets the unconfirmed ones, soonest first. |
| Who can change, take back or restore it | The clinical manager. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every kind of answer and change, in every order. |
| A real agency | How often a yes really means yes. |
| Access someone has to grant | A way to read the schedule often, and write to it. |
| Independent validation | Schedulers checking a sample blind. |
| A licensed or qualified professional | Counsel on who may agree for a patient. |

## Where it stands

- Open decisions: O04, O60. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: A way to read the schedule often, and write to it.
- Actions it would carry out, none approved: ACT-80, ACT-81.
- Invention entries: INV-53. Confidential.
- Built, simulated or approved: no.
