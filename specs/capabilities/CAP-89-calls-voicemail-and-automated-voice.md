# CAP-89 Calls, voicemail and automated voice

First draft, checkpoint 0019. This is row CAP-89 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Carries calls through the agency's own number, catches voicemail nobody picked up, and uses an automated voice only where it's allowed and somebody wants it.

**Carries** HH-199, HH-200, HH-231, HH-545, HH-901 to HH-903. **Also serves** HH-147, HH-185, HH-187, HH-528, HH-540, HH-546, HH-623.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Phone records: who called, when, how long, and what went unanswered (DAT-56) | Needs outside confirmation | Every phone system keeps a log. Which ones share it with other software, and how fast, is up to each company and its plan. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Coverage, on-call and contact lists (DAT-33) | Needs outside confirmation | Often on paper or in one person's head. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Patient registration: name, birth date, phones, address, language and contacts (DAT-54) | Needs outside confirmation | Every chart has to hold it, because nobody gets admitted without it. A standard admission message or patient record carries it where a live connection is allowed. The referral packet has an earlier copy, often with whatever number the hospital had. |
| What was left for the agency out loud: voicemails, and what callers tell the automated line (DAT-57) | Needs outside confirmation | Software can write down a voicemail. Calls between people aren't listened to. What was said on one comes from the note in the chart (Q16-A). |

**3. Integrations.** The agency's phone company (INT-70), a second one (INT-73), and interpreters and relay calls (INT-74).

**4. Permissions.** Her yes before an automated voice calls, except in an emergency. Nothing listens to a call between people.

**5. Data contracts.** Takes in who called, when and how long, and what a caller told the automated line. Gives out an answered call, a line in the thread, and one question to the clinician when the chart shows no note.

**6. Processing logic**

1. Show the agency's name and number on every call out.
2. Use the number to guess who's calling, and check before saying anything private.
3. Answer every call, or say truthfully who will and when.
4. Give a relay call, or anyone who asks, to a person right away.
5. Say it's automated in the first sentence.
6. Keep the facts of each call and nothing of what was said.
7. After a call with a patient, look in the chart for the note.
8. When the shift ends with no note, ask the clinician once.
9. Put every voicemail in front of a person, with a clock on it.
10. Never ring an emergency line with a machine.
11. For 911, open the phone's own dialer.

**7. Dependencies.** Has to exist first: One record of every conversation (CAP-80); Knowing who to reach and how (CAP-81); Getting each message there (CAP-94). Works alongside: Clinicians and patients texting (CAP-76); Reading every reply (CAP-78); Understanding what was said (CAP-82); Knowing who's really there to answer (CAP-91). From outside: a texting and phone company that signs a privacy agreement (DEP49); each agency's phone company, for a record of its calls, its voicemail and a way to send calls somewhere else (DEP51); counsel's answer on listening to, recording and writing down calls, state by state (DEP52); telecom counsel (DEP56). Build layer 9 of 10.

**8. Validation.** Two hundred simulated callers: hard of hearing, angry, lost, in a hurry, on a relay, and pretending to be someone else.

**9. Decision boundaries.** FAITH may: connect, route, take a message, and read out words that were approved. FAITH never does this: keep someone from a person, listen to or record a call between people, pass for a person, or call 911 itself where the law bars it.

**10. Failure conditions.** The machine hangs up on a relay call. A frightened patient gets a menu. Dispatch sees the office's address when the nurse is 30 miles away.

**11. User experience.** Maple Home Care, automated line. Tell me what you need, or say nurse and I'll get you one.

**12. Exceptions.** A caller who can't speak, a threat, a reporter, a family fighting over who decides, and a doctor calling back from a blocked number.

**13. Monitoring.** Time to a real answer by group (WM-128), times someone had to say it twice (WM-138), and what communication costs for each patient (WM-139).

**14. Security.** A voice doesn't prove who someone is. Access, money and addresses never change on a call until the agency calls back the number on file.

**15. Auditability.** Every call in and out, who took it and how long it ran. What it was about comes from the chart.

**16. Recovery.** Send calls to people, and call back everyone the line let down.

**17. Acceptance tests.** The tests for HH-199, HH-200, HH-231, HH-545, HH-901 to HH-903 in registers/REQUIREMENTS.csv, and this one: Call one agency's number 200 ways. Everyone who asks for a person gets one, all ten relay calls get answered, and no call between two people leaves a recording or a transcript.

## What it needs to see

| | |
|---|---|
| The least it can work with | The phone log (DAT-56) |
| What full strength takes | Visit notes (DAT-12); on-call lists (DAT-33); patient registration (DAT-54) |
| Other places to look | Whoever picked up. |
| How late is too late | While they're still on the line. |
| How the information gets checked | Test calls by people the staff don't know. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Visit notes in part, and a day old; patient registration a day old. |
| Late information | Degraded | Visit notes two days late; patient registration two days late. |
| A copy of the chart's database | Partly supported | Visit notes a few hours behind; patient registration a few hours behind. |
| A direct chart connection | Partly supported | Visit notes about an hour behind; patient registration about an hour behind. |
| Things go wrong | Degraded | Visit notes three days old; patient registration three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The administrator, with counsel. |
| What has to stay true | Somebody's there to take what the line can't. |
| When a person steps in | The caller asks, sounds worried or isn't making sense. |
| When it's cut back or stopped | Someone in trouble couldn't get past it. |
| What happens to unfinished work | Every call goes straight to people. |
| Who can change, take back or restore it | The administrator, with counsel on the words. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Voices, accents, noise and bad lines. |
| A real agency | How older patients take to an automated voice. |
| Access someone has to grant | The agency's phone company, and a signed privacy agreement. |
| Independent validation | People with hearing and speech loss trying it. |
| A licensed or qualified professional | Telecom counsel, state recording laws and labor counsel. |

## Where it stands

- Open decisions: O16, O40. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: The agency's phone company, and a signed privacy agreement.
- Actions it would carry out, none approved: ACT-78, ACT-79, ACT-88.
- Built, simulated or approved: no.
