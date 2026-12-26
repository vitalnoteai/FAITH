# Verification record

**Design review 1.3 · Synthetic data · Linux Chromium**

## What was exercised

| Area | Coverage | Result |
| --- | --- | --- |
| New layouts | 25 screens × 8 widths × 2 type sizes | 400 renders. No flagged horizontal overflow, enabled button below 44 px or missing-value markers. |
| Retained desktop | 110 screens × 6 widths × 2 type sizes | 1,320 header and viewport width checks passed. |
| Retained clinician app | 35 views × 4 sizes × 2 type sizes | 280 header and content width checks passed. |
| Navigation | Desktop visit note and clinician note to ADAPT | Both returned to the correct dictation design. The desktop directory contained 110 entries and all its rendered ID links resolved. |
| Export | 100 responsive pages and 110 retained desktop pages | Both sets verified. The workflow book includes 956 internal links. The desktop reference includes 2,026. |

New work was checked at widths of 360, 390, 820, 1024, 1180, 1280, 1366 and 1600 CSS px. Each static device page expands to show its entire scrollable content. Navigation links to another device in the PDF keep the selected view. The engineering notes are separate from the product interface.

The scenario checks exercised pending referral work, escalation without acceptance, required reason, a skilled-need clarification draft, missing function evidence, ADAPT answer validation, draft review without sign-off, partner follow-up, the leader coverage view, a patient request, a family-only schedule and grant removal. The baseline and scenario scripts can be rerun with the commands in [ENGINEERING.md](ENGINEERING.md).

## Limits of the checks

The supplied priorities identify six product areas. The source gap register was unavailable. Its individual rows, the 14-to-11 split and source test identifiers have not been verified. Each screen in [the coverage table](FAITH-Workflow-Coverage.csv) has a proposed acceptance example. These are design tests and examples, separate from the original product test suite.

The automated geometry checks cover the specified viewports, initial content and text sizes. They do not evaluate all dialog sizes, long translated labels, true assistive technology use or full browser compatibility. No real recording, EHR, partner, messaging, identity service, service authorization, security enforcement or production data was exercised. The work is ready for design review.
