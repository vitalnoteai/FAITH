# CAP-77 Booking and moving visits with the patient

First draft, checkpoint 0018. This is row CAP-77 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Asks patients about their visits, offers times that still meet the orders, and calls a visit confirmed only when the patient, the clinician and the chart agree.

**Carries** HH-219, HH-530 to HH-532, HH-197, HH-548, HH-549. **Also serves** HH-105, HH-143, HH-315, HH-375, HH-382, HH-523, HH-196, HH-228, HH-551.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Live chart connection, read and write (DAT-18) | Needs outside confirmation | Homecare Homebase offers it to certified partners by HL7 and FHIR. It works closely with SHP and now sells products that compete with FAITH. |
| Coverage, on-call and contact lists (DAT-33) | Needs outside confirmation | Often on paper or in one person's head. |
| What staff, patients and families report to FAITH (DAT-35) | Unavailable | Doesn't exist until people use FAITH. |
| Location, signal and hours from a work phone (DAT-36) | Needs outside confirmation | Technically simple. Permission is the question. |

**3. Integrations.** The chart's schedule, read, and written where that's allowed (INT-16, INT-19), drive times (INT-54) and the texting service.

**4. Permissions.** A clinician can move her own visits inside limits the clinical manager wrote down. A patient can move the time and nothing else until you decide more (O60).

**5. Data contracts.** Takes in the visits, orders, hours, drive times and her answer. Gives out one time with three yeses, or a question for a person (REC-19).

**6. Processing logic**

1. Read tomorrow's visits, and the order behind each one.
2. Let the clinician set her day in one step.
3. Ask every patient about a window, by whatever way she's agreed to.
4. Take any of five answers: yes, another time, that doesn't work, call me, or something nobody asked about.
5. Offer other times that keep the same clinician and still meet the order.
6. Hold each time while an offer is out.
7. Check the drive, the hours, the deadlines and what it does to everyone else that day.
8. Write the change to the chart where it's allowed, or hand it to the scheduler with one tap.
9. Read the chart back.
10. Call it confirmed only when all three show the same time.
11. Treat a no, or two asks with no answer, as a question about her care.
12. Keep her written schedule true, and tell her about a change before anyone's at the door.

**7. Dependencies.** Has to exist first: Enough to do it all, and the last moment to act (CAP-18); Authority (CAP-28); Carrying out actions (CAP-29); Signing a patient up (CAP-75); Reading every reply (CAP-78). Works alongside: Scheduling (CAP-33); Messages to patients and caregivers (CAP-38); Electronic visit verification (CAP-39); Confirming every visit (CAP-83). From outside: Homecare Homebase data and embedded access (DEP01); each agency's acceptance policy, escalation policy, organization chart, delegated authority, ownership and conflict of interest disclosures (DEP14); counsel for employment, antitrust, research, device and compliance questions (DEP22). Build layer 10 of 10.

**8. Validation.** Real-sized weeks with patients who say yes, no, later and nothing, set beside the same weeks settled by phone.

**9. Decision boundaries.** FAITH may: ask, offer, hold and move a time inside approved limits. FAITH never does this: drop an ordered visit, count silence as a yes, change who gives the care, or say confirmed when it's only been asked for.

**10. Failure conditions.** Two patients take the same ten o'clock. The chart never got the change. She says yes to a time her daughter can't make.

**11. User experience.** Automated, Maple Home Care: Dana can come Thu 1 to 3, Thu 3 to 5 or Fri 9 to 11. Reply A, B or C, or D and we'll call you. Call 555-0142. STOP to end

**12. Exceptions.** The first visit, a recertification window, a dialysis day, a visit within the hour, a wound that can't wait, and a patient who loses track of days.

**13. Monitoring.** Visits settled without a phone call (WM-112), trips to an empty house (WM-113), the same time in all three places (WM-116) and frequency met (M02.08).

**14. Security.** A text never says why the visit is needed.

**15. Auditability.** Every time offered, held, picked, written and read back, with who said yes.

**16. Recovery.** Put the last agreed time back, call her, and check every other visit that day.

**17. Acceptance tests.** The tests for HH-219, HH-530 to HH-532, HH-197, HH-548, HH-549 in registers/REQUIREMENTS.csv, and this one: Seven patients on one route. One wants the afternoon, one says no more visits, one doesn't answer, and two pick the same time. Every ordered visit still happens or has a person's name on it.

## What it needs to see

| | |
|---|---|
| The least it can work with | The schedule and finished visits (DAT-11) |
| What full strength takes | Orders and signatures (DAT-13); a live chart connection (DAT-18); on-call lists (DAT-33); what people tell FAITH (DAT-35); location and signal from a work phone (DAT-36) |
| Other places to look | The scheduler, the clinician and the patient. |
| How late is too late | Minutes on the day itself, and hours the day before. |
| How the information gets checked | The chart's own schedule, read back after each change. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old; orders and signatures in part, and a day old; no live chart connection. |
| Late information | Degraded | The schedule and finished visits two days late; orders and signatures two days late; the chart can't show what's still on the devices. |
| A copy of the chart's database | Partly supported | The schedule and finished visits a few hours behind; orders and signatures a few hours behind; no live chart connection. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | The schedule and finished visits three days old; orders and signatures three days old; no live chart connection. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The clinical manager, in writing. |
| What has to stay true | The orders are current, and the schedule was read in the last few minutes. |
| When a person steps in | A change of clinician, a skipped visit, a deadline or a no. |
| When it's cut back or stopped | Someone is told she's confirmed and nobody comes. |
| What happens to unfinished work | Held times are let go, and the scheduler gets the list. |
| Who can change, take back or restore it | The clinical manager. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Thousands of days with changes, conflicts and silence. |
| A real agency | How often patients answer, and how fast. |
| Access someone has to grant | A way to write to the chart's schedule. |
| Independent validation | Schedulers judging the offers blind. |
| A licensed or qualified professional | Counsel on how far written limits go. |

## Where it stands

- Open decisions: O04, O11, O60. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: A way to write to the chart's schedule.
- Actions it would carry out, none approved: ACT-62, ACT-63, ACT-64.
- Invention entries: INV-49. Confidential.
- Built, simulated or approved: no.
