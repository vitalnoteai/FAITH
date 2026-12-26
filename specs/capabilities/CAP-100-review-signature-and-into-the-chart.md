# CAP-100 Review, signature and into the chart

First draft, checkpoint 0023. This is row CAP-100 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Walks the clinician through every section, takes one signature on one version and carries the note into the chart by the allowed route.

**Carries** HH-635 to HH-638, HH-642, HH-643. **Also serves** HH-142, HH-149, HH-164, HH-322, HH-361, HH-431.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Live chart connection, read and write (DAT-18) | Needs outside confirmation | Homecare Homebase offers it to certified partners by HL7 and FHIR. It works closely with SHP and now sells products that compete with FAITH. |
| Chart activity logs (DAT-19) | Needs outside confirmation | Not offered publicly that I found. |
| Location, signal and hours from a work phone (DAT-36) | Needs outside confirmation | Technically simple. Permission is the question. |
| Sign-in and access records (DAT-46) | Inferred | Most agencies have a sign-in system, and its logs belong to them. |

**3. Integrations.** Three routes into Homecare Homebase or any other chart: an approved connection, side by side, or files after the sync.

**4. Permissions.** The clinician signs. The agency and the chart company allow the route. Counsel says whether a signature in ADAPT can stand.

**5. Data contracts.** Takes in the reviewed sections. Gives out one signed version, its route and its arrival.

**6. Processing logic**

1. Hold signing until every section has been opened.
2. Show what's carried forward and what's still empty.
3. Take the signature on that exact version.
4. Keep it on the device until it's sent.
5. Send once by the route the agency has.
6. Wait for proof that it arrived.
7. Show stuck when it doesn't.
8. Keep both when two versions exist, and let the clinician pick.

**7. Dependencies.** Has to exist first: Connections to other systems (CAP-01); Turning what was entered into every section (CAP-97); Checking the note while still in the home (CAP-98). Works alongside: FAITH inside other software, on phones and offline (CAP-23); Carrying out actions (CAP-29); Documentation integrity (CAP-34); Late, offline and out of order (CAP-66). From outside: Homecare Homebase data and embedded access (DEP01); each agency's own contracts with its vendors, and a person there who can sign for a connection (DEP41). Build layer 8 of 10.

**8. Validation.** Notes sent through three stand-in routes with failures planted, and a day with no signal.

**9. Decision boundaries.** FAITH may: carry a signed note and report where it is. FAITH never does this: sign for anyone, sign everything at once, log in as a clinician or overwrite a version.

**10. Failure conditions.** The chart takes half the note. The device dies in the driveway. The visit syncs twice.

**11. User experience.** Nine sections, each opened, one signature, and a line that says it's in the chart.

**12. Exceptions.** The patient can't sign. The clinician quits before signing. The chart is down.

**13. Monitoring.** Notes waiting, notes stuck, time from the visit to the chart, and changes after signing.

**14. Security.** The device is locked, and lost devices are wiped.

**15. Auditability.** Every version, who signed it, when and from which device.

**16. Recovery.** Send again without a second copy, and bring back any version.

**17. Acceptance tests.** The tests for HH-635 to HH-638, HH-642, HH-643 in registers/REQUIREMENTS.csv, and this one: Fail the route halfway through 50 notes. None is lost, none is doubled and every one shows its true state.

## What it needs to see

| | |
|---|---|
| The least it can work with | Visit notes (DAT-12) |
| What full strength takes | A live chart connection (DAT-18); chart activity logs (DAT-19); location and signal from a work phone (DAT-36); sign-in records (DAT-46) |
| Other places to look | Placing the sections by hand. |
| How late is too late | Before the visit goes on a claim. |
| How the information gets checked | The chart shows the note, once. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Visit notes in part; no live chart connection; no chart activity logs. |
| Late information | Fully supported | Everything it needs is there and on time. |
| A copy of the chart's database | Partly supported | No live chart connection; no chart activity logs. |
| A direct chart connection | Partly supported | No chart activity logs. |
| Things go wrong | Degraded | No live chart connection; no chart activity logs. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The administrator, with the chart company's yes. |
| What has to stay true | The route's permission is still in force. |
| When a person steps in | Two versions exist, or the chart refuses the note. |
| When it's cut back or stopped | A note lands in the wrong chart, or twice. |
| What happens to unfinished work | The signed note stays with its status until someone places it. |
| Who can change, take back or restore it | The administrator, with Vitalnote's integration owner. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every route, every failure and a day in the West branch with no signal. |
| A real agency | How a real chart answers. |
| Access someone has to grant | Homecare Homebase's yes to an approved connection. |
| Independent validation | An outside security check. |
| A licensed or qualified professional | Counsel on signatures. |

## Where it stands

- Open decisions: O04, O21. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: Homecare Homebase's yes to an approved connection.
- Built, simulated or approved: no.
