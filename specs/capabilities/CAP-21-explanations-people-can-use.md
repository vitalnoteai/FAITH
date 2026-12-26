# CAP-21 Explanations people can use

First draft, checkpoint 0016. This is row CAP-21 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Turns a finding into something a busy person can act on: thirteen parts, shortest form first, in words that fit the job.

**Carries** HH-063, HH-360. **Also serves** HH-015, HH-064, HH-073, HH-153, HH-492, HH-501.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |

**3. Integrations.** Displays, messages, reports and embedded screens all use the same explanation.

**4. Permissions.** The reader's role decides which parts show. Dollars never show beside a care or charting question.

**5. Data contracts.** Takes in a finding, its options and its reader. Gives out thirteen parts with links to evidence, and the same answer in every place it appears.

**6. Processing logic**

1. Lead with what to do and by when.
2. Say why in one sentence.
3. Name what's already been tried or finished.
4. Offer the real alternatives and what each leads to.
5. Say what's uncertain.
6. Keep the rest one tap away.
7. Check that the words match the evidence.

**7. Dependencies.** Has to exist first: Finding and closing gaps (CAP-14); Real conflicts and better options (CAP-16). Works alongside: Enough to do it all, and the last moment to act (CAP-18); Triage (CAP-19); Displays and gauges (CAP-22). Build layer 9 of 10.

**8. Validation.** Give it to people who do the job. Can they say what to do, by when and why after ten seconds?

**9. Decision boundaries.** FAITH may: choose the order, the length and the words. FAITH never does this: hide uncertainty, soften danger, lead a clinician toward an answer or use a dollar figure to push care.

**10. Failure conditions.** The words are right and the reader still can't act. A model adds a detail nobody can find in the record. The deadline shown is the wrong one.

**11. User experience.** Call Dr. Lee before 3. Mrs. Diaz's new dose conflicts with her list. I already checked the pharmacy.

**12. Exceptions.** A reader with low vision, another language, a phone with one bar, and a finding that has to hide part of its evidence.

**13. Monitoring.** Explanations people could use (WM-73), harmful reliance (M26.12), unsupported facts (M26.10) and clear communication (M05.04).

**14. Security.** Says when something was held back to protect a source, without saying what.

**15. Auditability.** The exact words shown, to whom, on which screen and which evidence was behind them.

**16. Recovery.** Correct the explanation, tell everyone who saw the old one and ask whether they acted on it.

**17. Acceptance tests.** The tests for HH-063, HH-360 in registers/REQUIREMENTS.csv, and this one: Remove one source fact. The sentence that used it has to change or disappear.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | FAITH's own records (DAT-38) |
| Other places to look | The evidence behind the finding, opened step by step. |
| How late is too late | As current as the finding it explains. The age always shows. |
| How the information gets checked | Whether the person could say it back and do it. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Vitalnote for the format. The agency for local wording. |
| What has to stay true | Every sentence still traces to evidence. |
| When a person steps in | The message carries bad news, a legal issue or a dispute. |
| When it's cut back or stopped | Unsupported statements pass the limit. FAITH falls back to fixed wording. |
| What happens to unfinished work | Old explanations are marked as replaced. |
| Who can change, take back or restore it | Vitalnote, after testing with people in that role. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Whether every sentence traces to evidence, for thousands of cases. |
| A real agency | Whether tired people understand it at 5 pm. |
| Access someone has to grant | Embedded screens. |
| Independent validation | A usability test run by someone outside the team. |
| A licensed or qualified professional | Clinical and compliance review of wording. |

## Where it stands

- Open decisions: O10, O50. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: embedded screens.
- Earlier work it carries: REQ-075, REQ-076, DOC-07, Ed4-04, Ed4-H06.
- Built, simulated or approved: no.
