# CAP-56 Setup at any size

First draft, checkpoint 0023. This is row CAP-56 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Gets an agency running, from one owner with twelve people to many states, by reading what it already has and asking only what it can't work out.

**Carries** HH-071, HH-303, HH-403, HH-213, HH-451, HH-464, HH-718, HH-720. **Also serves** HH-008, HH-312, HH-400, HH-448, HH-471, HH-524.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Policies, organization chart, delegated authority and ownership (DAT-32) | Inferred | Required by rule in some form. Quality varies. |
| Coverage, on-call and contact lists (DAT-33) | Needs outside confirmation | Often on paper or in one person's head. |
| Payer contracts, rates and rules (DAT-23) | Inferred | Every agency has them somewhere, often on paper. |
| State license and registry look-ups (DAT-31) | Needs outside confirmation | Each state has its own site and rules on automated use. Nurse license changes can come free from the boards' own notice service. |
| Federal exclusion list (DAT-30) | Verified | A new full list every month. A name match has to be confirmed through the government's own search. |
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Sign-in and access records (DAT-46) | Inferred | Most agencies have a sign-in system, and its logs belong to them. |
| The agency's contracts with its vendors, and interface terms (DAT-48) | Needs outside confirmation | Each agency holds its own. One Homecare Homebase contract from 2014 is public, and so are the outside developer terms of four chart companies. |

**3. Integrations.** Uploads for setup and history, then the richest source the agency is already allowed to use (HH-213), plus its sign-in system. The 40 steps are in registers/ACTIVATION.csv.

**4. Permissions.** The administrator names who sets up what. Each person confirms their own part.

**5. Data contracts.** Takes in policies, charts, lists and files. Gives out the structure map, roles, routes, rules that apply and a list of what's still missing.

**6. Processing logic**

1. Read what's uploaded.
2. Draw the structure and its gaps.
3. List the technology in use with CAP-65.
4. Pick the first live source, and set an end date for anything uploaded by hand.
5. Mark anyone in two seats.
6. Pick rules by state, payer and service.
7. Suggest roles and routes.
8. Ask the few questions left.
9. Practice on made-up patients before real ones.

**7. Dependencies.** Has to exist first: Connections to other systems (CAP-01); Reading documents (CAP-05); The rule library (CAP-07); Privacy, security and walls between customers (CAP-53). Works alongside: Learning how work really gets done (CAP-26); Escalation and acceptance (CAP-31). From outside: business associate agreements and a working security program (DEP10); each agency's acceptance policy, escalation policy, organization chart, delegated authority, ownership and conflict of interest disclosures (DEP14); current coverage, on-call and contact lists at each agency (DEP35); standard files each agency already controls (DEP33); each agency's own contracts with its vendors, and a person there who can sign for a connection (DEP41). Build layer 6 of 10.

**8. Validation.** Set up a 12-person agency and a 40-branch one in simulation. Count hours, questions and mistakes.

**9. Decision boundaries.** FAITH may: read, draft and ask. FAITH never does this: guess an authority, start with an empty seat on a safety route or need custom code.

**10. Failure conditions.** The organization chart is two years old. The owner answers every question from memory at 9 pm. The temporary upload is still going a year later.

**11. User experience.** I read your 14 files. Here's your agency as I understand it. Seven things to confirm.

**12. Exceptions.** A merger, a new license, a management company and an agency with no written policies.

**13. Monitoring.** Setup hours (M27.09), changes made without new code (M27.11), first useful day and questions asked twice.

**14. Security.** No patient data before the agreements are signed.

**15. Auditability.** Who confirmed each part, and when.

**16. Recovery.** Redo one part without starting over.

**17. Acceptance tests.** The tests for HH-071, HH-303, HH-403, HH-213, HH-451, HH-464, HH-718, HH-720 in registers/REQUIREMENTS.csv, and this one: One person is owner, administrator and clinical manager. Setup has to flag it and name who reviews findings about them.

## What it needs to see

| | |
|---|---|
| The least it can work with | Policies and the organization chart (DAT-32) |
| What full strength takes | Payer contracts (DAT-23); license records (DAT-31); on-call lists (DAT-33); sign-in records (DAT-46); vendor contracts (DAT-48) |
| Other places to look | Bills, sign-in records and whoever's been there longest. |
| How late is too late | Before the first day, and whenever it changes. |
| How the information gets checked | Read back to the administrator, who corrects it. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The administrator. |
| What has to stay true | The structure map is confirmed at least as often as the agency's own policy says. |
| When a person steps in | To confirm every seat and route. |
| When it's cut back or stopped | A required seat is empty. The parts that need it stay off. |
| What happens to unfinished work | Missing parts stay listed, with what can't run until they're filled. |
| Who can change, take back or restore it | The administrator. The governing body for the top of the route. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Agencies of every shape and size. |
| A real agency | How long it takes a tired owner. |
| Access someone has to grant | The agency's files. |
| Independent validation | None required to start. |
| A licensed or qualified professional | Counsel for contracts. |

## Where it stands

- Open decisions: O16, O43. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: The agency's files.
- SHP items it replaces: SHP-78.
- Earlier work it carries: REQ-097, REQ-129, REQ-130, Ed4-B01, HUD-09.
- Built, simulated or approved: no.
