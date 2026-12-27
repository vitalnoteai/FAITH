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

**What came from Medicare as a file, on December 26, 2026.** These couldn't be opened from the first workspace. They can now, and they're free.

| File | Where FAITH keeps it | What it's for |
|---|---|---|
| Weights and low-visit thresholds, 2026 and 2027 | app/faith/rules/medicare/weights.csv | What a payment group is worth, and how few visits turn a period into pay by the visit |
| The home health grouper, October 2026 and January 2027 versions | app/faith/rules/medicare: diagnosis-codes, clinical-groups, comorbidity-groups, comorbidity-pairs and function-answers | Which payment group a period falls in. FAITH's own copy of the logic is run against the cases Medicare ships with it |
| Expected function at discharge, 2026 | app/faith/rules/medicare-function-2026.csv | The expected discharge score, to every decimal Medicare gives |
| Wage index, 2026 and 2027 | Not kept yet | The local wage adjustment. FAITH shows a price before it and says so |

They're on cms.gov, under Home Health PPS, on the pages for the grouper software, the case-mix weights and the wage index.

**Two things the files settled.** Every weight and threshold read off the page matches Medicare's own 2027 file, all 432 of them. And the 38 thresholds that differ from Juniper Shoals' 2026 list look like a real change between the years: Medicare's own 2026 and 2027 files also differ on 38 groups. Juniper Shoals' list isn't in this repository, so the 38 weren't matched name by name. FAITH goes by the date of the period: 2026's list for 2026, 2027's for 2027. The sentence in the final rule about 11 groups must be measured against something else, and FAITH doesn't use it.
