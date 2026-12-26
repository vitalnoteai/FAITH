# CAP-08 When a rule changes

First draft, checkpoint 0015. This is row CAP-08 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Notices a change in a rule, model, field, payer method or connected system, works out everything it touches, and follows the change until it's done and shown to work.

**Carries** HH-018, HH-120, HH-335, HH-347. **Also serves** HH-110, HH-152.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Rule text: federal law, CMS guidance, state law (DAT-26) | Verified | Federal text is public. State rules have to be collected one state at a time. |
| Medicare rates, payment grouper and value-based purchasing files (DAT-24) | Verified | Public, dated and downloadable. |
| OASIS specifications and the CMS validation tool (DAT-25) | Verified | Public and final for version E2. |
| Payer contracts, rates and rules (DAT-23) | Inferred | Every agency has them somewhere, often on paper. |
| Accreditation and professional standards (DAT-27) | Unavailable | Many are licensed. Vitalnote holds no license today. |
| Policies, organization chart, delegated authority and ownership (DAT-32) | Inferred | Required by rule in some form. Quality varies. |
| Status pages, change notices and outage updates from connected systems (DAT-47) | Inferred | Vendors post them on their own terms and timing. WellSky did during its December 2026 outage. |

**3. Integrations.** Watches rule sites, vendor notices, payer bulletins and file layouts.

**4. Permissions.** Reads public sources. Telling staff and changing workflows go through CAP-19 and CAP-27.

**5. Data contracts.** Takes in the old and new version. Gives out a list with seven parts: patients, employees, workflows, automations, connections, money and duties affected, each with an owner and a date.

**6. Processing logic**

1. Compare the new text with the old.
2. Separate real changes from wording.
3. Find everything tied to the changed part.
4. Work back from the effective date to today.
5. Give each affected person their own short list.
6. Drop affected automations to preparing until they're tested again.
7. Check the change was made, then check that it worked.

**7. Dependencies.** Has to exist first: The rule library (CAP-07); FAITH's own twin (CAP-12). Works alongside: Getting a capability approved (CAP-49). From outside: OASIS specifications and program measure specifications (DEP06); CMS payment grouper and rate files (DEP07); qualified clinical, coding, compliance and statistics reviewers (DEP11). Build layer 5 of 10.

**8. Validation.** Replay the last three years of home health rule changes and compare the lists with what specialists say was affected.

**9. Decision boundaries.** FAITH may: find, list, remind and step its own automations down. FAITH never does this: decide what an unclear rule means, or change a protocol by itself.

**10. Failure conditions.** The change was announced somewhere FAITH doesn't watch. Two changes land on the same day. The agency changes the form and nobody changes the habit.

**11. User experience.** What changed, what it means for you, what to do and by when. Nothing at all for people it doesn't touch.

**12. Exceptions.** A change that reaches back in time, one that's blocked in court, and different dates for different payers.

**13. Monitoring.** Policy changes waiting (M11.06), time to requalify (M11.12) and work still running under the old rule.

**14. Security.** Alerts about a change can't carry a link that asks for a password.

**15. Auditability.** Who learned what, when, what they did and whether it worked.

**16. Recovery.** If the wrong date was used, find every decision made under it and correct each one.

**17. Acceptance tests.** The tests for HH-018, HH-120, HH-335, HH-347 in registers/REQUIREMENTS.csv, and this one: Change one assessment item for January 1. By December 1 every affected person must have their own list, and nobody else may hear about it.

## What it needs to see

| | |
|---|---|
| The least it can work with | The rules themselves (DAT-26) |
| What full strength takes | Medicare's rate files (DAT-24); OASIS specifications (DAT-25); vendor notices (DAT-47) |
| Other places to look | Payer bulletins, trade press and the first rejected claim. |
| How late is too late | Days. The clock starts when the notice is posted. |
| How the information gets checked | The final text beside the notice, and test cases run before and after. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The compliance lead owns the response. Each manager owns their part. |
| What has to stay true | The watched sources are complete and checked on schedule. |
| When a person steps in | The meaning or the date is uncertain, or the change touches a clinical decision. |
| When it's cut back or stopped | A watched source goes quiet or moves. FAITH says it's blind there. |
| What happens to unfinished work | Every unfinished part stays open with its owner, even after the date passes. |
| Who can change, take back or restore it | The compliance lead for the plan. Vitalnote for the sources it watches. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Real past changes replayed against a simulated agency. |
| A real agency | How long an agency really needs to change a habit. |
| Access someone has to grant | Payer bulletins behind sign-ins. |
| Independent validation | An outside check that nothing was missed. |
| A licensed or qualified professional | Counsel or a consultant for meaning. |

## Where it stands

- Open decisions: O05, O28. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: payer bulletins behind sign-ins.
- Earlier work it carries: REQ-025, REQ-026, REQ-127, REQ-140, Ed4-25.
- Built, simulated or approved: no.
