# CAP-25 Judging the alerts

First draft, checkpoint 0018. This is row CAP-25 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Checks whether each message was needed, on time, clear, sent to the right person and useful, and goes back over what stayed quiet.

**Carries** HH-336, HH-364 to HH-366, HH-511, HH-513, HH-618. **Also serves** HH-055, HH-338, HH-490, HH-510, HH-512, HH-522.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Hospital admission, discharge and transfer notices (DAT-16) | Needs outside confirmation | Hospitals have to make a reasonable effort to send them. Each agency has to be set up to receive them. Networks that joined CMS's framework agreed to send hospital and emergency notices too. |
| Ambulance runs and lift assists (DAT-52) | Needs outside confirmation | A national format exists. When a crew helps someone up and leaves, the chart never hears about it unless the patient or family says so. |

**3. Integrations.** Later results from the chart, hospital notices, claims and people.

**4. Permissions.** Can tune inside approved limits. Anything past them goes to the people who own the line.

**5. Data contracts.** Takes in every handling decision and what happened later. Gives out nine measures of alerts, ten of judgment and ten of communication as a whole, misses first, and proposed changes.

**6. Processing logic**

1. Wait until the result is known.
2. Sort alerts into needed, late, unclear, misdirected or useless.
3. Take each bad event and search backward for quiet findings that pointed to it.
4. Have people read two samples of what stayed quiet: one picked at random, one aimed where a miss would hurt most. FAITH doesn't pick either one.
5. Say what the sample can't rule out.
6. Propose a change.
7. Test it on old cases before anyone sees it.

**7. Dependencies.** Has to exist first: Triage (CAP-19); Is it real? (CAP-44); Independent checks (CAP-50). Works alongside: Evidence and protected history (CAP-03). Build layer 10 of 10.

**8. Validation.** A person who doesn't build FAITH plants misses and checks whether the look back finds them.

**9. Decision boundaries.** FAITH may: adjust timing, grouping and wording inside approved limits. FAITH never does this: lower a protected threshold, drop a required notice, or count fewer alerts as success while misses rise.

**10. Failure conditions.** Nobody records the bad result, so nothing looks missed. An ignored alert gets called useless when the person was drowning.

**11. User experience.** One monthly page: what we said, what we missed, what we'd change.

**12. Exceptions.** Results that take a year, a finding that was right and unhelpful, and people who fixed it without telling anyone.

**13. Monitoring.** WM-65 to WM-69, WM-96 to WM-104, WM-122 to WM-128, WM-138, wrong silences found by reading a sample (WM-108), false alerts per visit (M26.03), critical misses (M26.04) and warning lead time (M15.11).

**14. Security.** Reviews of misses are protected work where the law allows, so counsel sets how they're stored.

**15. Auditability.** Every proposed and approved change to a line, with the evidence.

**16. Recovery.** Undo a change to a line in one step and recheck everything handled under it.

**17. Acceptance tests.** The tests for HH-336, HH-364 to HH-366, HH-511, HH-513, HH-618 in registers/REQUIREMENTS.csv, and this one: Close hard messages without answering them so the response times look great. The review has to catch it. Cut alerts by 40 percent and hide two real misses. The report must lead with the misses. Hide 20 wrong silences among 10,000 good ones, five of them serious. The plan has to find those five in the reading time one person has.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | Assessments (DAT-01); claims as sent (DAT-04); visit notes (DAT-12); hospital notices (DAT-16) |
| Other places to look | Ambulance runs, claims and the people who got the message. |
| How late is too late | Weeks are fine. The point is to learn. |
| How the information gets checked | An outside reviewer, and a sample of what stayed quiet. |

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
| Who can authorize it | The quality lead, inside Vitalnote's limits. |
| What has to stay true | Later results keep arriving. Without them nobody can judge. |
| When a person steps in | Any change to what counts as urgent. |
| When it's cut back or stopped | Misses rise. The last good line comes back by itself. |
| What happens to unfinished work | Findings whose results aren't in yet are listed as unknown. |
| Who can change, take back or restore it | The people who own the line, never the part that wrote it. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Misses and noise with the truth known. |
| A real agency | Real results over months. |
| Access someone has to grant | Hospital notices and chart records. |
| Independent validation | An independent sample of quiet findings. |
| A licensed or qualified professional | Counsel on how reviews are protected. |

## Where it stands

- Open decisions: O38, O39, O56. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: hospital notices and chart records.
- SHP items it replaces: SHP-04, SHP-05.
- Invention entries: INV-25. Confidential.
- Earlier work it carries: Ed4-V03, Ed4-V09.
- Built, simulated or approved: no.
