# Question 8 brief · Competing priorities

Status: answered 2026-12-23. The recommendation and both corrections were approved and made a foundation for the whole product. The answer is in answers/Q08-2026-12-23.txt and Q08-IMPACT.md shows what it changed. The rest of this file is kept as it was asked.

## The decision

When two workable plans compete, whose priorities decide between them, and does FAITH check whether those priorities are working?

## What the example leaves out

One staffing plan keeps patients with the same nurse and cuts overtime. The other opens room for new referrals. It reads like patients against growth. The research points to patient risk on both sides.

- Patients with the least consistent nurses had higher odds of going back to the hospital than those with the most consistent. Odds ratio 1.33, one agency, dementia patients (S44).
- Patients whose first visit came on days 3 to 7 had higher odds than those seen within 2 days. Odds ratio 1.28, diabetes patients, national data (S45).
- Only 54 percent of Medicare patients discharged with a home health referral had a visit within 14 days (S46).

Both comparisons are observational and cover different patients, so the two ratios can't be weighed against each other. They do show that either plan can cost someone a hospital stay.

Rules that already narrow the choice:

- Referral decisions follow a written policy applied the same way to every referred patient (S01).
- An accepted patient's first visit is due within 48 hours of the referral or return home, or on the ordered start date (S03).
- Patients already on service get the visits their orders call for (S04).
- The governing body has to make sure quality priorities are addressed and evaluated for effectiveness (S06).

## Recommendation: ranked priorities, checked against results

![Order for choosing between two workable plans. Rules and patient needs remove options, leaders rank what is left, a person decides, and fixed outcomes show whether the priority worked.](Q08-order.png)

1. Binding rules remove options.
2. Patient needs, rights, choices, safety and clinical authority remove options. A real conflict goes to an authorized person.
3. Executive priorities rank what is left.
4. Branch leaders adjust within the room they're given.
5. Each person's own goals break ties in their own work. They can't move someone else's patients or hours.

Two corrections to the earlier version:

- **PRP-01.** Referred patients count as people waiting for care. Every plan shows who would wait, for how long and why.
- **PRP-02.** Priorities are judged on a fixed set of outcomes that the person who set them can't change.

How the check works. Each priority is recorded with its owner, its start date and what it's supposed to improve. FAITH compares that expectation with what happened, using a fair comparison and showing uncertainty and side effects. The owner decides whether to change it. FAITH never changes it.

A familiar version: a medic works the protocol on scene, the medical director owns it, and run review shows whether it's helping patients. Compliance with a sepsis bundle shows it was tried. Survival shows whether it worked.

## Alternatives

| Option | Why someone would choose it | What it costs |
|---|---|---|
| Follow the priorities as given. FAITH ranks by the agency's settings and never questions them | Fastest to build, easiest to explain, no friction with the executive who buys it | It carries out a bad priority perfectly and nobody finds out from FAITH |
| Let FAITH set the priorities. It learns the order from outcomes and leaders can override it | Adapts fastest and takes politics out of the ranking | Needs outcome history from many agencies, which won't exist at launch. It also moves authority the regulation gives the governing body (S01) |
| Rank nothing. FAITH shows each tradeoff and a person decides every time | Clearest authority and good for early trust | A scheduler faces dozens of these a day, and branches drift apart, which strains the rule to treat referrals consistently (S01) |

## What each answer changes

- **Yes, with the corrections.** HH-201, HH-202 and HH-203 become settled. FAITH needs a record of priorities, a fixed outcome set and a review path.
- **Yes, without PRP-01.** Referrals stay a capacity number. FAITH still has to apply the acceptance policy, and leaders won't see who waited.
- **Yes, without PRP-02.** Leaders choose how their own priorities are judged. FAITH should then say on screen that the review isn't independent.
- **One of the alternatives.** HH-201 is rewritten and the review path is dropped or replaced.

## Where it reaches in the product

- **Patient twin** gains referred patients who aren't admitted yet (O24).
- **Governing twin** supplies the acceptance policy, the 48-hour clock, the orders and the notice rules.
- **Enterprise twin** holds each priority with its owner, scope, dates and expected effect.
- **Financial twin** prices the options and stays out of steps 1 and 2.
- **Matrix** compares whole plans, since each patient's visit can look fine alone while the plan fails together.
- **Measures already defined:** M02.07 start of care delay, M02.09 continuity, M07.08 admission wait, M07.15 demand lost to capacity, M08.08 overtime, M20.07 after-shift work.
- **Measures still needed:** effect of a priority on the fixed outcomes, referral wait by level of need, and staff strain that works for per-visit pay (ASM-01).
- **Displays.** A scheduler sees which priority ranked the options. An executive sees whether the priority is working.
- **Permissions.** Only the owner of a priority can change it, and the change is recorded.
- **Law.** Recommending who works which visit falls under California's rules from 2027 (S25, O25).
- **Tests.** TST-012, TST-025, TST-101, TST-105, TST-118 and TST-201 to TST-203.

## What it opens next

One at a time, after Q08:

- What happens when no plan meets every requirement, and who breaks the tie.
- Who hears that an executive's priority isn't working.
- What goes into the fixed outcome set and who can change it.
