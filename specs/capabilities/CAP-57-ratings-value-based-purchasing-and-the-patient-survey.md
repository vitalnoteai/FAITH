# CAP-57 Ratings, value-based purchasing and the patient survey

First draft, checkpoint 0015. This is row CAP-57 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Previews star ratings and value-based purchasing results, explains them, and brings in the patient survey from an approved vendor.

**Carries** HH-111 to HH-113, HH-169. **Also serves** HH-037, HH-130.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Official quality, value-based purchasing and star reports (DAT-03) | Verified | CMS delivers them there. A person with an approved account downloads them, and most come as spreadsheet-ready files. Five of them show the national rate beside the agency's own. |
| Medicare rates, payment grouper and value-based purchasing files (DAT-24) | Verified | Public, dated and downloadable. |
| Public quality, patient survey, use, cost, ownership and county files (DAT-28) | Verified | Free. Quality and survey results for every agency, every state and the nation come out each quarter. Visits and payments by payment group are out through 2024. Use, cost and supply cover Original Medicare only. |
| Patient survey results and comments (DAT-29) | Needs outside confirmation | Only an approved, independent vendor can run the Medicare survey. An agency gets its results from its vendor. A name comes with the answers only when that patient agreed. |
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |

**3. Integrations.** An approved survey vendor. CMS files each quarter, and the agency's own CMS reports, which carry national rates.

**4. Permissions.** Survey answers follow the vendor's rules on privacy and on who may contact patients. An answer is tied to a patient only when that patient agreed on the form (HH-169).

**5. Data contracts.** Takes in measures, weights, baselines and survey files. Gives out a preview with a range, what would move it and how it compared with the official result last time.

**6. Processing logic**

1. Pick the right year, size group and weights.
2. Calculate each measure.
3. Turn it into points.
4. Show the range.
5. Show which patients still on service could change it.
6. Compare with the official report when it comes.
7. Keep old and new survey questions apart.

**7. Dependencies.** Has to exist first: Public data and comparison groups (CAP-06); Measures (CAP-42). From outside: approved patient survey vendor (DEP04); national and state comparison data (DEP05); iQIES reports and CMS claims-based results (DEP15). Build layer 8 of 10.

**8. Validation.** Rebuild a published result from its inputs to the last decimal.

**9. Decision boundaries.** FAITH may: preview, explain and compare. FAITH never does this: run the Medicare survey, coach patients on answers, or mix survey versions.

**10. Failure conditions.** The baseline changed. The benchmark is preliminary. Ten surveys look like a trend.

**11. User experience.** Preview: between plus 1.2 and plus 2.1 percent. Two measures decide it.

**12. Exceptions.** Too few surveys, a new agency, a suppressed star and a measure removed for the year.

**13. Monitoring.** Preview error (M18.09), missing inputs (M18.10), response rate (M05.03) and suppressed ratings (M18.11).

**14. Security.** Survey comments can identify people, so they're limited and checked first.

**15. Auditability.** The inputs, weights and version behind each preview.

**16. Recovery.** Recalculate and show what changed.

**17. Acceptance tests.** The tests for HH-111 to HH-113, HH-169 in registers/REQUIREMENTS.csv, and this one: The CY 2026 weights and the smaller-agency group together. The preview has to use the right set.

## What it needs to see

| | |
|---|---|
| The least it can work with | Assessments (DAT-01); Medicare's rate files (DAT-24); public Medicare files (DAT-28) |
| What full strength takes | CMS's own reports (DAT-03); patient survey results (DAT-29) |
| Other places to look | The agency's own CMS reports, and its survey vendor's portal. |
| How late is too late | Each CMS release. FAITH says which one it used. |
| How the information gets checked | CMS's published score, when it comes out. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Patient survey results in part. |
| Late information | Fully supported | Everything it needs is there and on time. |
| A copy of the chart's database | Partly supported | Patient survey results in part. |
| A direct chart connection | Partly supported | Patient survey results in part. |
| Things go wrong | Degraded | Patient survey results in part. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The quality lead. |
| What has to stay true | Weights, baselines and the vendor's file are current. |
| When a person steps in | Before a preview goes to a board or a lender. |
| When it's cut back or stopped | It misses the official result by more than the agreed amount. |
| What happens to unfinished work | Late surveys are added and the change is shown. |
| Who can change, take back or restore it | Vitalnote for the method. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | The full calculation for every size and year. |
| A real agency | How close previews come to official results. |
| Access someone has to grant | A survey vendor's feed and the agency's CMS reports. |
| Independent validation | A measurement specialist. |
| A licensed or qualified professional | None beyond that. |

## Where it stands

- Open decisions: O02, O20. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: A survey vendor's feed and the agency's CMS reports.
- SHP items it replaces: SHP-09, SHP-10, SHP-11, SHP-12, SHP-13, SHP-52, SHP-53, SHP-54, SHP-55, SHP-56, SHP-57, SHP-58, SHP-59, SHP-60, SHP-61, SHP-62, SHP-63, SHP-64, SHP-65, SHP-66, SHP-67, SHP-71, SHP-73, SHP-80.
- Earlier work it carries: M18.
- Built, simulated or approved: no.
