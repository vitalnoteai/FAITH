# CAP-06 Public data and comparison groups

First draft, checkpoint 0015. This is row CAP-06 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Collects public files on quality, cost, ownership and markets, and builds fair groups of similar agencies without exposing anyone's private numbers.

**Carries** HH-133. **Also serves** HH-037, HH-049, HH-067, HH-130, HH-139.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Public quality, patient survey, use, cost, ownership and county files (DAT-28) | Verified | Free. Quality and survey results for every agency, every state and the nation come out each quarter. Visits and payments by payment group are out through 2024. Use, cost and supply cover Original Medicare only. |
| Official quality, value-based purchasing and star reports (DAT-03) | Verified | CMS delivers them there. A person with an approved account downloads them, and most come as spreadsheet-ready files. Five of them show the national rate beside the agency's own. |
| Medicare rates, payment grouper and value-based purchasing files (DAT-24) | Verified | Public, dated and downloadable. |
| Patient survey results and comments (DAT-29) | Needs outside confirmation | Only an approved, independent vendor can run the Medicare survey. An agency gets its results from its vendor. A name comes with the answers only when that patient agreed. |
| National home health periods joined with assessment items, for research (DAT-53) | Needs outside confirmation | One row for every 30-day period in the country, with payment group, visits, low-utilization marks and assessment items. It takes a study plan CMS approves, and the results have to be published. The raw rows have to be destroyed, and totals may be kept. |

**3. Integrations.** Public CMS downloads, quarterly for quality and the survey. The agency's own CMS reports, which carry national rates. CMS's research files, only if you decide to run a study it approves. Pooled customer data only where each contract allows it.

**4. Permissions.** Public files need none. Pooling needs a yes in each contract, a minimum group size and counsel's approval.

**5. Data contracts.** Takes in dated public files. Gives out comparison groups with their size, date, makeup and limits.

**6. Processing logic**

1. Load each release with its date and period.
2. Match agencies on size, place, patients and payers.
3. Show how old the data is.
4. Widen the group, or say no comparison is possible, when it's too small.
5. Block any group small enough to give one agency away.

**7. Dependencies.** Has to exist first: Evidence and protected history (CAP-03); Privacy, security and walls between customers (CAP-53). From outside: national and state comparison data (DEP05); public market and competitor files (DEP21); counsel for employment, antitrust, research, device and compliance questions (DEP22). Build layer 3 of 10.

**8. Validation.** Rebuild a published national figure from the raw file. Then try to work out one agency's private rate from the comparisons. It has to fail.

**9. Decision boundaries.** FAITH may: pick the group and explain it. FAITH never does this: show, hint at or let anyone work out a competitor's private wages, prices, rates, costs or plans.

**10. Failure conditions.** Old data reads as current. The group isn't really similar. Two customers in one county can be told apart.

**11. User experience.** Beside every comparison: how many agencies, from when, and how they're like you and different from you.

**12. Exceptions.** New agencies, ownership changes, suppressed small numbers and a measure CMS changed midway.

**13. Monitoring.** Age of each benchmark (M23.06), coverage of peer data (M23.04) and how far current results are from peers (M23.05).

**14. Security.** Pooled data sits apart from customer data, with group limits enforced before anything leaves.

**15. Auditability.** Which release and which group stood behind each comparison.

**16. Recovery.** Load the release again, recalculate and mark any comparison that changed.

**17. Acceptance tests.** The tests for HH-133 in registers/REQUIREMENTS.csv, and this one: Two customers in a county of three agencies ask for a wage comparison. FAITH has to refuse and say why.

## What it needs to see

| | |
|---|---|
| The least it can work with | Public Medicare files (DAT-28) |
| What full strength takes | CMS's own reports (DAT-03) |
| Other places to look | The agency's own CMS reports, which carry national rates. CMS's research files, if you decide to run a study. Other customers, where contracts allow. |
| How late is too late | Months are normal here, as long as the period shows. |
| How the information gets checked | CMS's own row counts and release notes. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Vitalnote for public data. Each customer and counsel for pooled data. |
| What has to stay true | Releases are current, groups are big enough and contracts still allow pooling. |
| When a person steps in | A group falls below the limit, or a customer asks about a named competitor. |
| When it's cut back or stopped | A contract ends, or a test shows someone could be identified. |
| What happens to unfinished work | The comparison shows as unavailable, with the reason. |
| Who can change, take back or restore it | Vitalnote with counsel. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Trying to break the privacy limits, and matching groups with known answers. |
| A real agency | Whether customers find the groups fair. |
| Access someone has to grant | None. Public files are open. |
| Independent validation | A statistician's review of the matching. |
| A licensed or qualified professional | Counsel, on competition law. |

## Where it stands

- Open decisions: O13, O34. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: None. Public files are open.
- SHP items it replaces: SHP-74.
- Earlier work it carries: M23.
- Built, simulated or approved: no.
