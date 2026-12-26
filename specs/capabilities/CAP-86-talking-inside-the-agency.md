# CAP-86 Talking inside the agency

First draft, checkpoint 0019. This is row CAP-86 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Gives every employee one place to ask, answer, talk something over and hand it off, set up for the job they really do.

**Carries** HH-567 to HH-569, HH-571, HH-904, HH-906, HH-907. **Also serves** HH-131, HH-135, HH-154, HH-155, HH-159, HH-506.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Payroll, time and employee records (DAT-10) | Needs outside confirmation | Most payroll products can export. Contents differ. |
| Coverage, on-call and contact lists (DAT-33) | Needs outside confirmation | Often on paper or in one person's head. |
| Sign-in and access records (DAT-46) | Inferred | Most agencies have a sign-in system, and its logs belong to them. |
| Staff messages in other tools, such as Teams or a messaging app (DAT-58) | Needs outside confirmation | Microsoft documents a way to read Teams messages once an administrator approves it. Other tools differ. Personal phones are out of reach, and should be. FAITH doesn't read these tools. It learns what it needs from the record (Q16-A). |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |

**3. Integrations.** FAITH's own app and desktop (INT-62), messages to staff (INT-47), the staff directory and sign-in (INT-45), and other chat tools where an administrator says yes (INT-71).

**4. Permissions.** Everyone sees their own patients, teams and jobs. FAITH stays out of talk about pay and working conditions.

**5. Data contracts.** Takes in who people are, what they're doing and what they write. Gives out threads tied to a patient or a problem, with the jobs in them.

**6. Processing logic**

1. Set up each workspace from the person's role, patients and duties.
2. Start a conversation from the patient or the problem.
3. Send it to a person, a team, a discipline, a branch or everyone.
4. Buzz someone only when it's theirs and can't wait.
5. Hold it for anyone who's driving or off the clock, and find who can take it now.
6. Turn a request into a job with a name and a time.
7. Keep the talk, the jobs and the result together.
8. Leave staff talk about their work conditions alone.
9. Say when something belongs in the chart.

**7. Dependencies.** Has to exist first: Authority (CAP-28); Privacy, security and walls between customers (CAP-53); One record of every conversation (CAP-80). Works alongside: Checking someone can take it (CAP-20); FAITH inside other software, on phones and offline (CAP-23); Knowing who to reach and how (CAP-81); Getting each message there (CAP-94). From outside: payroll, timekeeping and human resources records (DEP18); an administrator's yes, and labor counsel's, before FAITH reads any staff conversation (DEP53). Build layer 9 of 10.

**8. Validation.** A simulated month where staff may use anything they like. Count what still goes outside, and ask them why.

**9. Decision boundaries.** FAITH may: carry, sort, remind and point out who has it. FAITH never does this: read, sort or count what staff tell each other about pay or conditions, buzz someone who's driving, or put a clinical fact in the chart by itself.

**10. Failure conditions.** It takes one more tap than a group text, so the group text wins. Everyone gets everything and stops looking.

**11. User experience.** Luis, to Mary's team: the wound supplies are in. Dana, can you take them tomorrow? Dana: yes, I'll have them at 1.

**12. Exceptions.** Contract staff, a new hire on her first day, a union campaign, an employee who's also a patient, and somebody on leave.

**13. Monitoring.** Staff messages for each person, on and off the clock (WM-135), work added and taken away by role (WM-100), and interruptions per clinical hour (M20.08).

**14. Security.** Work sign-in only. A lost phone is shut out in a minute, and nothing stays on it.

**15. Auditability.** Who said what about a patient or a problem, and who opened it.

**16. Recovery.** Pull back a message that went to the wrong group, and tell privacy if it had a patient in it.

**17. Acceptance tests.** The tests for HH-567 to HH-569, HH-571, HH-904, HH-906, HH-907 in registers/REQUIREMENTS.csv, and this one: Sign in as each of the roles in registers/WORKSPACES.csv on the same morning. Nobody sees a patient who isn't theirs, everyone finds what's waiting in one look, and five nurses' talk about their caseload shows up nowhere.

## What it needs to see

| | |
|---|---|
| The least it can work with | FAITH's own records (DAT-38) |
| What full strength takes | Payroll and staff records (DAT-10); visit notes (DAT-12); on-call lists (DAT-33); sign-in records (DAT-46) |
| Other places to look | The staff phone list. |
| How late is too late | A new hire's first morning. |
| How the information gets checked | Someone signs in as each role. |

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
| Who can authorize it | The administrator, with labor counsel. |
| What has to stay true | Staff know in plain words what FAITH reads and what it doesn't. |
| When a person steps in | Always. People do the talking. |
| When it's cut back or stopped | A manager can see something FAITH promised to stay out of. |
| What happens to unfinished work | The printed phone list. |
| Who can change, take back or restore it | The administrator. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | A made-up staff with real habits. |
| A real agency | Whether people drop the group text. |
| Access someone has to grant | The staff directory, and the administrator of any chat tool. |
| Independent validation | Staff asked by someone who isn't their boss. |
| A licensed or qualified professional | Labor counsel, state by state. |

## Where it stands

- Open decisions: O10, O36, O64. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: The staff directory, and the administrator of any chat tool.
- Built, simulated or approved: no.
