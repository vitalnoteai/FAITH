# CAP-59 Keeping the agency ready for inspection

First draft, checkpoint 0017. This is row CAP-59 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Tracks the duties that keep an agency open: records, transfers, infection control, emergencies, licenses, disclosures, recalls, injury and device reports, staff safety and plans of correction.

**Carries** HH-122, HH-123, HH-126, HH-128, HH-129, HH-176, HH-177, HH-179, HH-181, HH-182. **Also serves** HH-107, HH-108, HH-140, HH-188, HH-192, HH-194, HH-485.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Federal exclusion list (DAT-30) | Verified | A new full list every month. A name match has to be confirmed through the government's own search. |
| State license and registry look-ups (DAT-31) | Needs outside confirmation | Each state has its own site and rules on automated use. Nurse license changes can come free from the boards' own notice service. |
| Policies, organization chart, delegated authority and ownership (DAT-32) | Inferred | Required by rule in some form. Quality varies. |
| Payroll, time and employee records (DAT-10) | Needs outside confirmation | Most payroll products can export. Contents differ. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Rule text: federal law, CMS guidance, state law (DAT-26) | Verified | Federal text is public. State rules have to be collected one state at a time. |
| Training, skill check and credential records (DAT-45) | Needs outside confirmation | Many training products offer exports or interfaces. None has been checked for this. |

**3. Integrations.** Exclusion lists, license boards, training records and the chart.

**4. Permissions.** The compliance lead owns the list. The administrator answers to inspectors. How much of this belongs in the first product is open (O31).

**5. Data contracts.** Takes in duties with dates and proof. Gives out what's due, what's proven, what's missing and a packet an inspector can follow.

**6. Processing logic**

1. List the duties that apply to this agency.
2. Tie each to its proof.
3. Warn while there's time to do it right.
4. Check names against exclusion lists.
5. Match recalls to patients.
6. Start the clock on a device or employee injury the moment anyone here knows.
7. Keep an emergency list by patient need that works offline.
8. Practice an inspection.
9. Help draft a correction and check that it held.

**7. Dependencies.** Has to exist first: The rule library (CAP-07); Escalation and acceptance (CAP-31); Privacy, security and walls between customers (CAP-53). From outside: qualified clinical, coding, compliance and statistics reviewers (DEP11); each agency's acceptance policy, escalation policy, organization chart, delegated authority, ownership and conflict of interest disclosures (DEP14). Build layer 8 of 10.

**8. Validation.** A mock inspection by someone who used to do them.

**9. Decision boundaries.** FAITH may: track, check public lists, remind and draft. FAITH never does this: backdate proof, answer an inspector, or decide that a name match is the same person.

**10. Failure conditions.** The proof exists and nobody can find it. A license lapsed in the one state nobody checks. The emergency list is on the server that lost power.

**11. User experience.** Ready in 41 of 44 areas. Three gaps, each with an owner and a date.

**12. Exceptions.** A surprise inspection, a move of offices, a nurse licensed in two states and an outbreak.

**13. Monitoring.** Duties due (M11.01), proof missing (M11.02), credentials at risk (M08.06), record requests on time (WM-17) and current emergency plans (WM-18).

**14. Security.** Inspection files are shared only with the people named.

**15. Auditability.** Each duty, its proof and who confirmed it.

**16. Recovery.** Rebuild the proof list from the original records.

**17. Acceptance tests.** The tests for HH-122, HH-123, HH-126, HH-128, HH-129, HH-176, HH-177, HH-179, HH-181, HH-182 in registers/REQUIREMENTS.csv, and this one: An evacuation order at 3 am. FAITH has to give a list of oxygen patients, on paper if the power is out.

## What it needs to see

| | |
|---|---|
| The least it can work with | The rules themselves (DAT-26); policies and the organization chart (DAT-32) |
| What full strength takes | Visit notes (DAT-12); the exclusion list (DAT-30); license records (DAT-31); training and skill records (DAT-45) |
| Other places to look | State sites, the training vendor and the personnel file. |
| How late is too late | Monthly for the exclusion list, and the day it changes for a license. |
| How the information gets checked | The government's own list, and the document itself. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Visit notes in part, and a day old. |
| Late information | Degraded | Visit notes two days late. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | Visit notes three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The administrator and compliance lead. |
| What has to stay true | The rule list and the agency's services are current. |
| When a person steps in | Any answer to an inspector and any name match. |
| When it's cut back or stopped | A source list stops updating. FAITH says checks are out of date. |
| What happens to unfinished work | Gaps stay open with their owner. |
| Who can change, take back or restore it | The compliance lead. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Inspections, outbreaks and evacuations. |
| A real agency | A real inspection. |
| Access someone has to grant | State license sites and training records. |
| Independent validation | A former surveyor. |
| A licensed or qualified professional | Counsel on serious findings. |

## Where it stands

- Open decisions: O31. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: state license sites and training records.
- Actions it would carry out, none approved: ACT-30, ACT-45.
- Earlier work it carries: M11, M45, M47, M48, M51.
- Built, simulated or approved: no.
