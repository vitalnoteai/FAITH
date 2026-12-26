# CAP-22 Displays and gauges

First draft, checkpoint 0023. This is row CAP-22 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Gives each role a tactical display it can read in seconds, where every gauge opens step by step to the people, evidence, causes, options and results behind it.

**Carries** HH-028, HH-362, HH-170, HH-434, HH-440, HH-724. **Also serves** HH-044, HH-063, HH-064, HH-450, HH-472, HH-495, HH-501, HH-557, HH-559.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |
| Payments and remittances (835) (DAT-06) | Verified | One national format. A Medicare file stays in the mailbox only 14 days. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |

**3. Integrations.** Runs in a browser and on phones and tablets. Embedded versions go through CAP-23. All 23 ways to use FAITH are in registers/SURFACES.csv.

**4. Permissions.** Each role sees its own work. A leader can open a team's view. Opening one person's detail takes a reason.

**5. Data contracts.** Takes in measures, findings and explanations. Gives out a view with the age of every number and six connections: evidence, contributing factors, trend, relationships, what can be done and what happened after.

**6. Processing logic**

1. Put what's urgent and can still change first.
2. Show the number, its direction, its age and whether it arrived live.
3. Say what FAITH can't see from here.
4. Leave a number out when it can't be trusted, and say so.
5. Open one level at a time.
6. Let the person act from where they're looking.
7. Remember the layout they chose.

**7. Dependencies.** Has to exist first: Measures (CAP-42); Privacy, security and walls between customers (CAP-53). Works alongside: Explanations people can use (CAP-21); The visit board, and whether tomorrow's ready (CAP-85). Build layer 8 of 10.

**8. Validation.** Time to notice, time to understand and wrong moves, compared with the screens people use now, on the same cases.

**9. Decision boundaries.** FAITH may: arrange, highlight and hide what isn't useful right now. FAITH never does this: hide a safety item to keep the screen clean, or show a number without its age.

**10. Failure conditions.** Everything is red, so nothing is. A stale number looks live. Two screens disagree.

**11. User experience.** One glance says what's wrong. One tap says why. The next tap does something about it.

**12. Exceptions.** Color blindness, a cracked phone, sunlight, gloves, a wall screen in a room with visitors.

**13. Monitoring.** Display opening time (M12.16), filter response time (M12.17), staff time FAITH takes (WM-44) and false alerts per visit (M26.03).

**14. Security.** Wall screens show no patient names. Screens lock, and nothing is stored on a lost phone.

**15. Auditability.** What each person had on screen when they decided.

**16. Recovery.** If the display fails, a plain list with the same work takes its place.

**17. Acceptance tests.** The tests for HH-028, HH-362, HH-170, HH-434, HH-440, HH-724 in registers/REQUIREMENTS.csv, and this one: Put twelve gauges in front of a tired scheduler. She has to find the one patient who needs a call in under ten seconds. Freeze one feed. Every gauge that leans on it has to stop looking live inside its own limit.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | FAITH's own records (DAT-38) |
| Other places to look | Paper, for a power failure. |
| How late is too late | Whatever the reader's decision needs. The age is always on the screen. |
| How the information gets checked | The same number matches on every screen, and real users read it against a clock. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The agency sets views by role. Each person can adjust their own. |
| What has to stay true | Numbers behind the gauges pass their checks. |
| When a person steps in | A leader asks for detail on one employee. |
| When it's cut back or stopped | A gauge's source fails. The gauge goes gray and says so. |
| What happens to unfinished work | Work open on a screen is saved and comes back. |
| Who can change, take back or restore it | The agency for layout. Vitalnote for what a gauge means. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Speed, load and layout with made-up data. |
| A real agency | Whether it helps during a real shift. |
| Access someone has to grant | None for FAITH's own screens. |
| Independent validation | An outside usability and accessibility test. |
| A licensed or qualified professional | A clinical safety review of anything urgent. |

## Where it stands

- Open decisions: O10. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: None for FAITH's own screens.
- SHP items it replaces: SHP-01, SHP-68, SHP-76.
- Earlier work it carries: REQ-077, REQ-080, HUD-01, HUD-02, HUD-03, HUD-04, HUD-05, HUD-06, HUD-07, HUD-08, HUD-09, HUD-10, HUD-11, HUD-12, Ed4-05, Ed4-06, Ed4-07, Ed4-09, Ed4-H03, Ed4-10, Ed4-H09, Ed4-H10, Ed4-14.
- Built, simulated or approved: no.
