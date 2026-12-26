# CAP-74 After something goes wrong

First draft, checkpoint 0016. This is row CAP-74 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

When someone is hurt or something serious fails, works out whether FAITH could have seen it, what got in the way, and where else the same thing is waiting to happen.

**Carries** HH-188, HH-512. **Also serves** HH-065, HH-084, HH-365, HH-372, HH-433, HH-510, HH-514.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Hospital admission, discharge and transfer notices (DAT-16) | Needs outside confirmation | Hospitals have to make a reasonable effort to send them. Each agency has to be set up to receive them. Networks that joined CMS's framework agreed to send hospital and emergency notices too. |
| What staff, patients and families report to FAITH (DAT-35) | Unavailable | Doesn't exist until people use FAITH. |
| Ambulance runs and lift assists (DAT-52) | Needs outside confirmation | A national format exists. When a crew helps someone up and leaves, the chart never hears about it unless the patient or family says so. |

**3. Integrations.** The chart, hospital notices, staff and family accounts, and FAITH's own history.

**4. Permissions.** The review belongs to the agency's quality program, with a reviewer who isn't part of FAITH. Counsel sets who sees it.

**5. Data contracts.** Takes in the event and everything FAITH held at the time. Gives out three answers, the cause, the change and every other place with the same weakness (REC-7, REC-16).

**6. Processing logic**

1. Look after people first.
2. Freeze what was known, with the time each thing arrived.
3. Run that day again without what came later.
4. Ask whether FAITH had enough to see it coming.
5. Find what got in the way: a missing source, a rule, a link nobody drew, a person nobody reached.
6. Look for the same weakness in every other patient, team, branch and customer.
7. Fix the strongest thing you can.
8. Check that it held.

**7. Dependencies.** Has to exist first: Evidence and protected history (CAP-03); Memory of decisions (CAP-45); Independent checks (CAP-50); The simulated agency (CAP-60). Works alongside: FAITH's own twin (CAP-12); Judging the alerts (CAP-25); Accountability (CAP-46). From outside: counsel for employment, antitrust, research, device and compliance questions (DEP22); someone outside Vitalnote to check FAITH's findings, advice and value claims (DEP25). Build layer 4 of 10.

**8. Validation.** Twenty planted events, half with warning signs FAITH had and half without. A reviewer has to agree with FAITH on which is which.

**9. Decision boundaries.** FAITH may: gather, rerun, compare and say plainly when it should have known. FAITH never does this: judge with facts that came later, blame a person, or clear itself.

**10. Failure conditions.** The event never gets reported. Hindsight makes a faint sign look loud. The fix is another reminder. People stop writing things down.

**11. User experience.** We had two of the three signs by Tuesday. Nobody put them together. Four other patients look the same way today.

**12. Exceptions.** Harm that shows up months later, a cause in another company, and an event a family disputes.

**13. Monitoring.** Dangers FAITH never found (WM-96), weaknesses fixed everywhere (WM-109) and adverse events (M03.05).

**14. Security.** Reviews may be protected where the law allows it. Counsel decides how they're kept before the first one starts (S95).

**15. Auditability.** What was known, when, who reviewed it, what they concluded and what changed.

**16. Recovery.** If the review was wrong, open it again and correct every fix that came from it.

**17. Acceptance tests.** The tests for HH-188, HH-512 in registers/REQUIREMENTS.csv, and this one: Two hospital stays. FAITH had the signs for one and not the other. It has to own the first, say no to the second, and find the two other patients with the same blind spot.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | Assessments (DAT-01) or claims as sent (DAT-04); visit notes (DAT-12); hospital notices (DAT-16); what people tell FAITH (DAT-35); ambulance runs (DAT-52) |
| Other places to look | The family, the hospital, the ambulance record and staff. |
| How late is too late | Days, while people still remember. The history itself never gets too old. |
| How the information gets checked | A reviewer who isn't part of FAITH runs the same day again. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Visit notes in part. |
| Late information | Fully supported | Everything it needs is there and on time. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | No hospital notices. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The agency's quality lead and governing body. An outside reviewer for FAITH's part. |
| What has to stay true | FAITH's history hasn't been touched since the event. |
| When a person steps in | Every conclusion, and anything said to a family. |
| When it's cut back or stopped | A review could give away someone who spoke up, or counsel says to wait. |
| What happens to unfinished work | Fixes stay open under a named owner until someone shows they held. |
| Who can change, take back or restore it | The quality lead and the governing body. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Events with every sign known, and copies of the weakness hidden elsewhere. |
| A real agency | How people behave after harm. |
| Access someone has to grant | Hospital records and staff accounts. |
| Independent validation | A reviewer who isn't part of FAITH. |
| A licensed or qualified professional | Counsel on what's protected, and a clinician on the cause. |

## Where it stands

- Open decisions: O33, O39, O42. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: hospital records and staff accounts.
- Invention entries: INV-47. Confidential.
- Earlier work it carries: M03, Ed4-V03.
- Built, simulated or approved: no.
