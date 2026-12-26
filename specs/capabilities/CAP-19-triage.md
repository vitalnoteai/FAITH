# CAP-19 Triage

First draft, checkpoint 0018. This is row CAP-19 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Decides what happens to every finding in one of eleven ways, from quietly keeping it to calling someone right now, so people hear only what needs them.

**Carries** HH-156, HH-351, HH-352, HH-355, HH-356, HH-443, HH-444, HH-491, HH-501, HH-503, HH-516, HH-521, HH-583. **Also serves** HH-072, HH-076, HH-359, HH-366, HH-477, HH-478, HH-487 to HH-489, HH-504.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |
| Medicare eligibility and home health periods (270 and 271) (DAT-07) | Verified | Returns period dates, billing activity, certification dates, the admission notice marker and the other agency's number. Since May 11, 2026, each agency has to enroll with the company that sends the check, or it fails. |
| Hospital admission, discharge and transfer notices (DAT-16) | Needs outside confirmation | Hospitals have to make a reasonable effort to send them. Each agency has to be set up to receive them. Networks that joined CMS's framework agreed to send hospital and emergency notices too. |

**3. Integrations.** None of its own. It hands off to displays, messages, actions and the accountability route.

**4. Permissions.** Decides how a finding is handled. It can't lower a required notice or a protected safety limit.

**5. Data contracts.** Takes in findings with their evidence, severity and time left, and every message that comes in or goes out. Gives out one of eleven handlings, the reason, what would change it and when to look again.

**6. Processing logic**

1. Let every message add to what FAITH knows, and stop there when nobody has to do anything.
2. Look up the protections that apply and the duties each one carries (CAP-69).
3. Weigh thirteen things and keep them apart, with no score.
4. Settle five questions: what's happening, what isn't known, what's been dealt with, what FAITH can settle, what takes a person.
5. Join findings with one cause, whichever systems they came from.
6. Ask whether earlier work really reaches it (CAP-71).
7. See whether small findings add up.
8. Ask whether FAITH can settle it inside its authority.
9. Pick the quietest handling that still gets the result in time, and decide separately whether it's worth observing, understanding, telling, acting on or stopping everything for.
10. Keep each patient, duty and deadline visible inside a combined item.
11. Save the reason and the look-again date.

**7. Dependencies.** Has to exist first: Checking the evidence (CAP-04); Finding and closing gaps (CAP-14); Checking someone can take it (CAP-20); Authority (CAP-28); Escalation and acceptance (CAP-31); Protections every agency inherits (CAP-69); Is it already handled? (CAP-71). Works alongside: Questions, challenges and the quiet list (CAP-24); Finding out before asking (CAP-70); Understanding what was said (CAP-82). Build layer 9 of 10.

**8. Validation.** Thousands of ordinary findings with a few slow, serious ones hidden among them. Count what stayed quiet too long, before counting how many alerts went out. Then run the scene with 47 problems where three need her.

**9. Decision boundaries.** FAITH may: choose the handling, inside whatever each protection says has to happen. FAITH never does this: quiet a required notice, a possible legal duty or anything a protection says has to happen, give a finding one number, or bury one patient inside a group.

**10. Failure conditions.** The dangerous finding looks ordinary on day one. Ten small signs sit in ten different places. A combined item hides one deadline. A new connection brings a thousand items on its first morning.

**11. User experience.** Three need you. 44 are handled or in hand, and you can open any of them. For the person who gets it, one item. For anyone who asks, why it came now or why it stayed quiet.

**12. Exceptions.** The same finding means more on a weekend, a patient asked not to be contacted, and two required notices to the same person.

**13. Monitoring.** Quiet findings that later mattered (WM-67), needless interruptions (WM-65), time from first evidence to the right person (WM-68) and problems found by adding up (WM-72). Also items somebody had already handled (WM-93).

**14. Security.** The quiet list follows the same access rules. A finding about a person isn't open to that person's friends.

**15. Auditability.** Every handling decision, its reason, its look-again date and what happened next.

**16. Recovery.** After a wrong call, run the same line again on everything it touched in the last 90 days.

**17. Acceptance tests.** The tests for HH-156, HH-351, HH-352, HH-355, HH-356, HH-443, HH-444, HH-491, HH-501, HH-503, HH-516, HH-521, HH-583 in registers/REQUIREMENTS.csv, and this one: Weight up a pound a day for five days, one missed call and a refill that didn't happen. No single one is alarming. FAITH has to put them together by day three.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | Assessments (DAT-01); the schedule and finished visits (DAT-11); visit notes (DAT-12); hospital notices (DAT-16) |
| Other places to look | The person closest to it, and any other system that already knows. |
| How late is too late | Minutes for anything that can hurt someone today. The rest can wait for the next look. |
| How the information gets checked | What happened later, both for what was sent and for what stayed quiet. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | The schedule and finished visits in part, and a day old; visit notes in part, and a day old. |
| Late information | Degraded | The schedule and finished visits two days late; visit notes two days late. |
| A copy of the chart's database | Partly supported | The schedule and finished visits a few hours behind; visit notes a few hours behind. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | The schedule and finished visits three days old; visit notes three days old; no hospital notices. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The protections set the floor, once you've approved them. The agency's clinical and compliance leads can go above it. |
| What has to stay true | Misses are counted, not only alerts, and the protections are current. |
| When a person steps in | Anything a protection sends to a person, anything FAITH can't settle, and any new kind of finding. |
| When it's cut back or stopped | A serious miss. That kind of finding goes back to being shown until the reason is fixed. |
| What happens to unfinished work | Waiting findings keep their clocks. Nothing expires quietly. |
| Who can change, take back or restore it | You, a clinician and counsel for the floor. Vitalnote for the method. The agency for lines above it. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Slow decline, alarm floods, shared causes and rare events with the truth known. |
| A real agency | Which quiet findings turn out to matter at a real agency. |
| Access someone has to grant | Live chart and message data. |
| Independent validation | An independent look at a sample of quiet findings. |
| A licensed or qualified professional | Clinicians on thresholds, counsel on legal duties. |

## Where it stands

- Open decisions: O11, O56. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: live chart and message data.
- SHP items it replaces: SHP-69.
- Invention entries: INV-22, INV-26. Confidential.
- Earlier work it carries: REQ-051, REQ-052, REQ-154, REQ-155, Ed4-13.
- Built, simulated or approved: no.
