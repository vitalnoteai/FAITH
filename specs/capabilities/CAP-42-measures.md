# CAP-42 Measures

First draft, checkpoint 0015. This is row CAP-42 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Calculates every official and working measure from the evidence, explains who and what moved it, and shows what's uncertain.

**Carries** HH-015, HH-037, HH-130, HH-204, HH-383, HH-475. **Also serves** HH-016, HH-055, HH-113, HH-468.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Official quality, value-based purchasing and star reports (DAT-03) | Verified | CMS delivers them there. A person with an approved account downloads them, and most come as spreadsheet-ready files. Five of them show the national rate beside the agency's own. |
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |
| Payments and remittances (835) (DAT-06) | Verified | One national format. A Medicare file stays in the mailbox only 14 days. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Medicare rates, payment grouper and value-based purchasing files (DAT-24) | Verified | Public, dated and downloadable. |
| Public quality, patient survey, use, cost, ownership and county files (DAT-28) | Verified | Free. Quality and survey results for every agency, every state and the nation come out each quarter. Visits and payments by payment group are out through 2024. Use, cost and supply cover Original Medicare only. |

**3. Integrations.** None of its own. It checks itself against official CMS reports when they come out.

**4. Permissions.** Each person sees the measures for their own area. Comparing individuals follows state law and the agency's rules.

**5. Data contracts.** Takes in Facts and a versioned definition. Gives out a value with its count, who was left out, its range, its age and what moved it.

**6. Processing logic**

1. Use the definition in force for the period.
2. Count who belongs and who's left out, with reasons.
3. Calculate.
4. Adjust for patient mix with the official method where there is one.
5. Show how sure it is.
6. Break down what moved it.
7. Compare with the official result later and explain any difference.

**7. Dependencies.** Has to exist first: Public data and comparison groups (CAP-06); The rule library (CAP-07); The twins (CAP-11). From outside: national and state comparison data (DEP05); OASIS specifications and program measure specifications (DEP06); CMS payment grouper and rate files (DEP07); iQIES reports and CMS claims-based results (DEP15). Build layer 7 of 10.

**8. Validation.** Rebuild official results from the same assessments and claims. Any difference has to be explained, line by line.

**9. Decision boundaries.** FAITH may: calculate, explain and flag a number it doesn't trust. FAITH never does this: change a definition quietly, mix old and new versions, or rank people on numbers too small to mean anything.

**10. Failure conditions.** The denominator drops the hard patients. A definition changed in January and the trend line hides it.

**11. User experience.** 78 percent, up 3. Two therapists and a change in who gets referred explain most of it.

**12. Exceptions.** Fewer than 20 patients, a measure CMS suspends, late corrections and patients who moved between branches.

**13. Monitoring.** Difference from official results (M16.15, M18.09), missing inputs (M18.10) and corrections after publishing.

**14. Security.** Small groups are hidden when a person could be recognized.

**15. Auditability.** The definition, the version, everyone counted and everyone left out.

**16. Recovery.** Recalculate from the evidence and tell everyone who used the wrong number.

**17. Acceptance tests.** The tests for HH-015, HH-037, HH-130, HH-204, HH-383, HH-475 in registers/REQUIREMENTS.csv, and this one: Feed it one quarter of simulated assessments with a known official answer. It has to match to the decimal.

## What it needs to see

| | |
|---|---|
| The least it can work with | Assessments (DAT-01); claims as sent (DAT-04); public Medicare files (DAT-28) |
| What full strength takes | CMS's own reports (DAT-03); Medicare's rate files (DAT-24) |
| Other places to look | The agency's own CMS reports, and public files. |
| How late is too late | A month for most. The period always shows. |
| How the information gets checked | CMS's official number for the same period. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Vitalnote for definitions. The agency for which ones it uses. |
| What has to stay true | The official specification is current and inputs are complete. |
| When a person steps in | A number will be used to judge someone. |
| When it's cut back or stopped | It can't match the official method. The number shows as a draft. |
| What happens to unfinished work | Late records are added, and the change is shown. |
| Who can change, take back or restore it | Two people at Vitalnote, with an outside check. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every formula, limit and version. |
| A real agency | Agreement with official CMS reports. |
| Access someone has to grant | The agency's CMS reports. |
| Independent validation | A measurement specialist. |
| A licensed or qualified professional | Clinical review of risk factors. |

## Where it stands

- Open decisions: O12, O28. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: The agency's CMS reports.
- SHP items it replaces: SHP-06, SHP-07, SHP-08, SHP-14, SHP-15, SHP-16, SHP-17, SHP-18, SHP-19, SHP-20, SHP-21, SHP-22, SHP-23, SHP-25, SHP-26, SHP-27.
- Earlier work it carries: REQ-104, Ed4-H04, Ed4-11, Ed4-12, Ed4-REG, Ed4-H07, Ed4-H08, Ed4-CALC, M03, M06, M10, M46.
- Built, simulated or approved: no.
