# CAP-66 Late, offline and out of order

First draft, checkpoint 0016. This is row CAP-66 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Keeps the right time on everything, evaluates news the moment it can be seen, keeps working without a signal, and works out what's still possible when the news came too late.

**Carries** HH-431 to HH-433, HH-435. **Also serves** HH-048, HH-064, HH-361, HH-434, HH-441, HH-481, HH-495.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Hospital admission, discharge and transfer notices (DAT-16) | Needs outside confirmation | Hospitals have to make a reasonable effort to send them. Each agency has to be set up to receive them. Networks that joined CMS's framework agreed to send hospital and emergency notices too. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |

**3. Integrations.** Every connection, and FAITH's own app on a managed device.

**4. Permissions.** Each device holds only that person's patients, for a limited time. Work that needs fresh facts waits for a signal.

**5. Data contracts.** Eleven times on every event, a line of waiting work on the device and another in the office.

**6. Processing logic**

1. Take the times from the source, and mark any that can't be right.
2. Evaluate on arrival, or on the device when there's no signal.
3. Work again through everything the late item touches.
4. Compare with the answer it would have given on time.
5. Say what can still be done, what was lost and how to prevent it.
6. Bring a person in when two people changed the same thing.

**7. Dependencies.** Has to exist first: Connections to other systems (CAP-01); One picture of health care (CAP-63). Works alongside: Finding and closing gaps (CAP-14); FAITH inside other software, on phones and offline (CAP-23); What FAITH can and can't see (CAP-64). Build layer 6 of 10.

**8. Validation.** Run one simulated month in order, shuffled and nine hours late. The final answers have to match, and every missed chance has to be listed with its cause.

**9. Decision boundaries.** FAITH may: evaluate, hold in line, send again safely, and mark an answer as late. FAITH never does this: show late news as live, guess a time, or overwrite what someone wrote offline.

**10. Failure conditions.** A tablet's clock is an hour off. A nurse syncs once a week. The correction arrives before the thing it corrects.

**11. User experience.** This is from Tuesday at 2:10. It reached FAITH this morning. The age sits beside the answer.

**12. Exceptions.** Daylight saving time, a visit that crosses midnight, two devices on one sign-in, a lost tablet, and a record with no time at all.

**13. Monitoring.** From the event to FAITH, stage by stage (WM-84), gaps in the order things arrived (M12.07), clashes after syncing (M12.14) and the oldest unfinished job (M12.06).

**14. Security.** What's on the device is encrypted and erases itself on time. A lost device is shut out at once.

**15. Auditability.** Every time on every event, including the first moment FAITH could have known.

**16. Recovery.** Waiting work survives a crash, and each item can go again without counting twice.

**17. Acceptance tests.** The tests for HH-431 to HH-433, HH-435 in registers/REQUIREMENTS.csv, and this one: A weight taken Monday reaches FAITH on Thursday, and she went to the hospital on Wednesday. FAITH has to give the answer Monday deserved, say what it might have changed and what to do now, and call none of it live.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | The schedule and finished visits (DAT-11); visit notes (DAT-12); hospital notices (DAT-16) |
| Other places to look | The device itself, and a call to the person holding it. |
| How late is too late | Nothing is too late to use. How late it was changes what can still be done. |
| How the information gets checked | The device and the office agree, item by item. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part; visit notes in part. |
| Late information | Fully supported | Everything it needs is there and on time. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | No hospital notices. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Vitalnote for the method. The agency for which work may happen offline. |
| What has to stay true | Device clocks are close to right, and the rules on the device haven't expired. |
| When a person steps in | Two people changed the same thing, or late news means someone has to be told. |
| When it's cut back or stopped | A device is lost, its rules expire, or its clock can't be trusted. |
| What happens to unfinished work | It waits on the device or in line, and the person can see that it hasn't gone. |
| Who can change, take back or restore it | The agency for what's allowed offline. Vitalnote for how it's stored. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Any delay, in any order, with the truth known. |
| A real agency | Real dead zones and real syncing habits. |
| Access someone has to grant | Event notices from chart vendors. |
| Independent validation | A field test by nurses on a rural route. |
| A licensed or qualified professional | Counsel, on when learning late counts as knowing. |

## Where it stands

- Open decisions: O03, O48, O56. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: event notices from chart vendors.
- Invention entries: INV-37. Confidential.
- Earlier work it carries: REQ-011, REQ-017, Ed4-E05, Ed4-I03.
- Built, simulated or approved: no.
