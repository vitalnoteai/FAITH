# CAP-23 FAITH inside other software, on phones and offline

First draft, checkpoint 0015. This is row CAP-23 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Puts FAITH's help where people already work, keeps the same answer everywhere, and keeps working through a dead zone.

**Carries** HH-064, HH-361, HH-439, HH-441. **Also serves** HH-005, HH-006, HH-149, HH-435, HH-440.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Live chart connection, read and write (DAT-18) | Needs outside confirmation | Homecare Homebase offers it to certified partners by HL7 and FHIR. It works closely with SHP and now sells products that compete with FAITH. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |

**3. Integrations.** The chart's embedded frame or app slot where a vendor offers one. FAITH's own screens everywhere else, planned for all 23 ways people and systems can use it.

**4. Permissions.** The vendor allows the embed. The agency turns it on. The person still signs in as themselves.

**5. Data contracts.** Takes in the patient or task on screen. Gives out the few items that matter for it, and keeps a line of offline work with the time each piece was done.

**6. Processing logic**

1. Read which patient is open.
2. Show only what fits that moment.
3. Save work on the phone when the signal drops.
4. Send it in order when it comes back.
5. If the chart changed meanwhile, show both and ask.
6. Confirm the problem is gone in the chart, whichever screen was used.

**7. Dependencies.** Has to exist first: Connections to other systems (CAP-01); Explanations people can use (CAP-21); Displays and gauges (CAP-22); Privacy, security and walls between customers (CAP-53). From outside: Homecare Homebase data and embedded access (DEP01). Build layer 10 of 10.

**8. Validation.** One shift with the signal cut six times. Nothing lost, nothing sent twice, nothing filed under the wrong patient.

**9. Decision boundaries.** FAITH may: show, save and send its own notes. FAITH never does this: overwrite a newer chart entry, or cover up part of the chart.

**10. Failure conditions.** The embed shows the last patient's items. A vendor's update breaks the frame. Two phones edit the same thing offline. Staff end up typing the same thing in two places.

**11. User experience.** A small strip beside the visit note. Nothing pops over the note while she's typing.

**12. Exceptions.** Shared tablets, a patient's home with no signal for three hours, and a vendor that allows reading and no buttons. On Homecare Homebase's field app a visit can stay on the device until it syncs (S204), so live help there needs FAITH on the device too.

**13. Monitoring.** Offline conflicts (M12.14), the same answer in every place, and use by screen.

**14. Security.** Offline data is encrypted, limited to today's patients and erased when the shift ends.

**15. Auditability.** Where each piece of work was done, offline or not, with both times.

**16. Recovery.** Send again from the phone's saved line of work. Anything unclear goes to the person who did it.

**17. Acceptance tests.** The tests for HH-064, HH-361, HH-439, HH-441 in registers/REQUIREMENTS.csv, and this one: Open one patient in the chart, switch fast to another and tap a FAITH item. It has to act on the patient on screen or refuse.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | A live chart connection (DAT-18) |
| Other places to look | FAITH's own screens, a text or paper. |
| How late is too late | Seconds while someone is charting. Offline, as long as the device holds. |
| How the information gets checked | The same answer in the chart, on the phone and at the desk. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | No live chart connection. |
| Late information | Degraded | The chart can't show what's still on the devices. |
| A copy of the chart's database | Partly supported | No live chart connection. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | No live chart connection. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The vendor and the agency. |
| What has to stay true | The embed passes its test after each vendor update. |
| When a person steps in | Offline work conflicts with a newer entry. |
| When it's cut back or stopped | The wrong patient shows once. The embed goes off everywhere until it's fixed. |
| What happens to unfinished work | Work waits on the phone, and the person sees that it hasn't been sent. |
| Who can change, take back or restore it | The agency. The vendor for its own frame. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Dead zones, fast patient switching and vendor updates in a copy of a chart screen. |
| A real agency | Whether it helps inside the real app. |
| Access someone has to grant | Embedded access to each chart system. |
| Independent validation | A security test of the embed and the phone. |
| A licensed or qualified professional | None required. |

## Where it stands

- Open decisions: O10, O21. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: embedded access to each chart system.
- Earlier work it carries: Ed4-I03, DOC-28.
- Built, simulated or approved: no.
