# CAP-58 Reports and exports

First draft, checkpoint 0015. This is row CAP-58 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Delivers the same answers as documents, spreadsheets and data files, on a schedule or on request, with the evidence and date attached.

**Serves** HH-064, HH-098, HH-122. Another capability leads each of these.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |
| Payments and remittances (835) (DAT-06) | Verified | One national format. A Medicare file stays in the mailbox only 14 days. |

**3. Integrations.** Email with a secure link, shared folders, and file drops into an agency's own tools.

**4. Permissions.** The same rules as the screen. A report can't show more than its reader may see.

**5. Data contracts.** Gives out a file with its date, version, definitions, filters and what was left out.

**6. Processing logic**

1. Build it from the same numbers as the screen.
2. Check the reader's access when it's opened, not only when it's sent.
3. Mark drafts and estimates.
4. Say what changed since the last one.
5. Stop sending reports nobody opens.

**7. Dependencies.** Has to exist first: Displays and gauges (CAP-22); Measures (CAP-42); Privacy, security and walls between customers (CAP-53). Build layer 9 of 10.

**8. Validation.** Compare every number in a report with the screen it came from. Rebuild SHP's export files from the same patients.

**9. Decision boundaries.** FAITH may: build, schedule and deliver to people already allowed to see it. FAITH never does this: email patient details in the open, or quietly leave out bad news.

**10. Failure conditions.** A forwarded file outlives its access. Two reports with different dates disagree in a meeting.

**11. User experience.** Board packet, October. Nine pages. Two numbers changed since the draft, marked in the margin.

**12. Exceptions.** A board member who isn't staff, an auditor, a printer and a very old spreadsheet program.

**13. Monitoring.** Reports opened, reports nobody opens and numbers corrected after sending.

**14. Security.** Links expire. Files with patient details are encrypted.

**15. Auditability.** Who got what, when they opened it and which version.

**16. Recovery.** Take back a wrong report, send the right one and list who opened the first.

**17. Acceptance tests.** This one, on top of the tests for the requirements it serves: A leader loses access on Tuesday and opens Monday's link on Wednesday. It has to refuse.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | FAITH's own records (DAT-38) |
| Other places to look | The screen it came from. |
| How late is too late | The date of the snapshot is printed on it. |
| How the information gets checked | Counts that match the screen. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The person who owns the report. |
| What has to stay true | The numbers pass their checks that day. |
| When a person steps in | Before anything goes outside the agency. |
| When it's cut back or stopped | A number in it fails its check. The report waits and says why. |
| What happens to unfinished work | Late reports say they're late. |
| Who can change, take back or restore it | The report's owner. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every file format and access change. |
| A real agency | Whether agencies' own tools accept the files. |
| Access someone has to grant | None. |
| Independent validation | None required to start. |
| A licensed or qualified professional | None beyond privacy rules. |

## Where it stands

- Open decisions: O02. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: None.
- Actions it would carry out, none approved: ACT-54.
- SHP items it replaces: SHP-34, SHP-35, SHP-36, SHP-37, SHP-38, SHP-39, SHP-40, SHP-41, SHP-42, SHP-43, SHP-44, SHP-45, SHP-46, SHP-47, SHP-48, SHP-49, SHP-50, SHP-51, SHP-70.
- Earlier work it carries: REQ-078.
- Built, simulated or approved: no.
