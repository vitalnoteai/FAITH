# Medicare's own numbers

Read on 2026-12-25 from free public pages. Nothing here is about a patient.

| File | What it holds | Source |
|---|---|---|
| 2027/payment-groups.csv | All 432 payment groups, each with its weight and low-visit threshold | S451, Table B11 |
| 2027/rates.csv | What Medicare pays for a 30-day period and for each kind of visit in 2027 | S452 |
| 2027/function-points.csv | Points for each function answer on the assessment | S451, Table 6 |
| 2027/function-levels.csv | Where low, medium and high function start for each clinical group | S451, Table 7 |
| 2027/quality-data-deadlines.csv | The four cutoffs for 2027 | S451, Table 19 |

**How it was checked.** The page reader pulled the payment groups out twelve at a time. Medicare builds every weight by adding a group amount, a timing amount and a comorbidity amount, so the pieces have to add up. All 432 do, to within one in the fourth decimal. The 38 thresholds that differ from the outside agency's 2026 list were looked up a second time, and all 38 came back the same.

**A worked example.** 1CC11 is a wound patient with high function needs in her first 30 days, from the community, with no added comorbidity. Her weight is 1.5010. Before the local wage adjustment her period pays 1.5010 times $2,092.69, which is $3,141.13. If she gets fewer than 4 visits, Medicare pays by the visit.

**What still has to come from Medicare as a file.** The pages link to these, and they can't be opened from this workspace. They're free to download in any browser.

| File | Why it's needed |
|---|---|
| Discharge function imputation and risk adjustment appendix (spreadsheet) | The exact numbers for expected function. The report prints them to two decimals, and one of them multiplies a squared score, so rounding alone could move an expected score by several points |
| CY 2027 wage index (zip) | The local wage adjustment |
| CY 2027 comorbidity adjustment lists (zip) | Which diagnoses add a low or high comorbidity amount |
| Home health grouper software and its diagnosis list | Which clinical group each main diagnosis falls in |

**Don't use the outside agency's 2026 thresholds for payment.** Medicare says 11 groups changed by one visit for 2027. Set against Juniper Shoals' 2026 list, 38 did. Medicare's own 2026 file hasn't been opened, so which one is off isn't settled.
