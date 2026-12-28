# Checking the three engineering changes

Use a fresh local copy of the original fictional agency. The scorer moves the agency clock while it works. Keep the running practice agency separate. From the app folder, with PostgreSQL and FAITH_ADMIN set as in the [setup guide](../README.md), run

```sh
python3 -m faith.cli create checkup "Checkup" ../data/made-up-agency
python3 scorer/score.py flags checkup
python3 scorer/score.py offices checkup
python3 scorer/office_trial.py --seed 0 --runs 10
python3 scorer/office_trial.py --seed 0 --runs 10 --null
python3 scorer/office_replay.py checkup --seed 0
python3 scorer/office_replay.py checkup --seed 0 --control
```

Only the scorer reads the original key. The exported rows contain counts. The app displays the separate checks beside the original counts. It still uses the original scores and human judgments to decide which kinds may interrupt. No threshold or protection changed.

## Missed visits

All 96 planted problems in step 6 were detected. A single patient can have an explained absence and an unrelated shortfall after readmission. Comparing by patient treats that as a false alarm for the explained absence. The second check joins each answer's evidence to the visit note and compares the actual visit, discipline and week. When a week contains both kinds of absence, the visit must be credited and the shortfall must add up. An untraceable case prevents publication of the supplemental result.

All 165 absences could be linked. The comparison by visit cleared all 127 patients for those specific absences. The original comparison by patient cleared 126. Five additional charts with short weeks and seven with visits past approval remain visible.

## First visits

[RUL-01](../../registers/RULES.csv) uses 48 hours from referral or a later return home, or the ordered day. See [CMS survey guidance, G514](https://www.cms.gov/manuals/downloads/som107ap_b_hha.pdf#page=55). The [fixture verifier](../../data/made-up-agency/build/verify.py#L28-L29) compares calendar dates. The second check works from the original referral and completed assessment timestamps, independent of the rule engine. When only a return date exists, the simulation uses the last minute of that day as the latest possible starting time.

Of 1,000 referrals, 34 were declined. The first assessment preceded recorded receipt on 172 same-day charts. The on-time gauges exclude those conflicting timestamps and show how many need review. The clock check confirmed all 60 late starts, with no missed or false alerts. Twenty-seven were on the due date after the deadline. The original key matched 33 of 60.

With the original key, 23 of 24 kinds reached 80% precision. With the timestamp check for first visits, all 24 reached it. The score against the original key remains 775 of 776 planted problems caught, one missed and 41 additional flags. The missed problem concerns conflicting function scores.

## Referring offices

### Corrected referral benchmark

Step 9 uses a separate fictional year for the office comparison. The original builder gives three offices a higher-acuity label, but [its patient assignment](../../data/made-up-agency/build/agency.py#L89-L91) does not use it. The [corrected builder](referral_benchmark.py) uses the published profiles to assign patients before generating charts. The production code and original data are unchanged.

Run from `app` with a new directory and an unused test agency name. Keep this agency separate from the one used to score visit and alert counts. The office command restores the clock after scoring.

```sh
python3 -I scorer/referral_benchmark.py /tmp/faith-referrals-v2
python3 -m faith.cli create referrals_v2 "Referral benchmark" /tmp/faith-referrals-v2
python3 scorer/score.py offices-v2 referrals_v2 /tmp/faith-referrals-v2
python3 -m pytest --noconftest -q tests/test_referral_benchmark.py
```

The default seed is 20261228. The generator keeps all 1,000 patients, each patient's branch and template, the walkthrough patient and all referrals to the four poor senders. It reroutes 139 referrals. Each of the three higher-acuity offices receives 17 declining cases in 25 referrals. The other offices receive 53 in 925 combined. These are the simulator's three declining trajectories. This deliberately large difference tests whether FAITH can distinguish case mix from paperwork. Actual office prevalence and performance on subtle differences remain unknown.

The original chart builder regenerates the year, so derived dates, visits and documents may differ. The benchmark checks office, representative, practitioner and incoming fax links before publishing the manifest. Only the scorer opens the keys. It requires the same 25 office identities and the same two sets of expected offices in both years. It checks the entire loaded referral file, the 932 admissions, 34 declines and 34 assessments without admission, office volumes and missing computations. It returns a failure if any office is missed, added, confused with the other group or shown an outcome rate below 20 finished episodes.

| Office test | Original year | Corrected year, default seed |
|---|---:|---:|
| Poor senders identified | 4/4 | 4/4 |
| Higher-acuity offices identified | 1/3 | 3/3 |
| Extra labels in either group | 0 | 0 |
| Offices below 20 finished episodes with rates withheld | 12/12 | 10/10 |

The default run passed on the first attempt. Rebuilding it produced identical agency, patient and operations files. Two additional runs with `--seed 0` and `--seed 1` each gave the same counts. They vary referral assignments within the same design. Each needs its own destination and agency. The scorer rejected the original agency when paired with the corrected files.

The scorer records corrected runs as `offices-v2` in [results.csv](results.csv) when invoked with `--keep`. For the two safeguards against confusing groups and the small-office rule, the caught column counts offices that passed the safeguard. Use `offices` on the original agency to reproduce the earlier comparison. All of these are internal fictional tests. The outside exam is separate.

### Original year and controlled trials

The original comparison found all four poor-packet offices and one of three offices marked as having higher-acuity patients, with no false labels on either measure. All twelve offices below 20 finished episodes withheld outcome rates. Packet completeness still counts every arrival. A pattern must stand out among packets from a similar setting across the agency and within the branch. This second comparison uses the same data to screen out branch effects. The case mix check learns which referral reasons are associated with worse outcomes from other offices' patients.

The original [packet assignment](../../data/made-up-agency/build/agency.py#L142-L147) uses the packet label. Its patient assignment uses only branch, setting and sampling weight.

The separate trial starts at the inputs to the office analysis, after packet reading. Each run creates 25 randomly named offices with 40 referrals each. Four send packets with 60% gaps against 10% among controls. Three others send 80% higher-risk referral reasons against 20% among controls. The ten trials identified all 40 packet patterns and all 30 case mix patterns, with no false labels or confusion between the groups. Ten matched control trials identified none. These strong, balanced simulations do not establish sensitivity on small or irregular samples. The original office comparison and the outside release exam remain separate.

### Replaying the 1,000 fictional charts

The replay reads the original loader records in a read-only transaction. In memory, it changes the sending office and representative before running intake again. Each patient's branch, chart, paperwork and outcome stay the same. Each office keeps its volume. Three offices with 15 to 30 referrals receive about 70% of their referrals from the three declining trajectories in the simulation. The control assigns all referrals randomly within branch. Neither replay uses the original office key or deliberately concentrates missing paperwork.

On seed 0, FAITH identified all three higher-acuity offices and none in the control. Before branch matching, it also marked three offices for paperwork in the first run and two in the control. After branch matching both counts fell to zero.

The remaining uncertainty matters. In a separate sensitivity check, we reused the intake results, applied 100 random within-branch assignments (seeds 100 through 199) and repeated just the packet comparison. The number of offices flagged for paperwork fell from 177 to 23 across 2,500 office comparisons. Seventeen of the 100 runs still had at least one flag. With higher-acuity referrals concentrated as above, there were 24 packet flags across 2,500 comparisons, one for an assigned higher-acuity office. These are repeat uses of the same charts. A pattern calls for reviewing the paperwork before attributing a cause.
