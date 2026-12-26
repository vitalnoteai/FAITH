# CAP-02 Matching people and records

First draft, checkpoint 0015. This is row CAP-02 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Decides whether two records are about the same person, visit, order or claim, and holds them apart when it can't be sure.

**Carries** HH-161. **Also serves** HH-004, HH-322, HH-423, HH-466.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |
| Medicare eligibility and home health periods (270 and 271) (DAT-07) | Verified | Returns period dates, billing activity, certification dates, the admission notice marker and the other agency's number. Since May 11, 2026, each agency has to enroll with the company that sends the check, or it fails. |
| Referral packets and outside records (DAT-15) | Needs outside confirmation | Arrive by fax, portal or message. The agency can forward its own copies. |
| Hospital admission, discharge and transfer notices (DAT-16) | Needs outside confirmation | Hospitals have to make a reasonable effort to send them. Each agency has to be set up to receive them. Networks that joined CMS's framework agreed to send hospital and emergency notices too. |
| Live chart connection, read and write (DAT-18) | Needs outside confirmation | Homecare Homebase offers it to certified partners by HL7 and FHIR. It works closely with SHP and now sells products that compete with FAITH. |
| Records from hospitals and other providers, found through national networks (DAT-42) | Needs outside confirmation | Several chart companies already belong to one. A search has to be for treatment and has to name the agency. Hospitals choose what comes back. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |

**3. Integrations.** Reads identity details from every connection. Sends nothing back until a records lead approves a correction.

**4. Permissions.** Works inside one agency only. A records lead can join or separate records. Nobody else can.

**5. Data contracts.** Takes in names, birth dates, addresses, phones, payer and chart numbers with their sources. Gives out a match with its reasons and strength, or a hold.

**6. Processing logic**

1. Compare several identifiers at once.
2. Weigh rare agreement more than common agreement.
3. Match on strong evidence only.
4. Hold close calls with both records side by side.
5. Keep a list of everything built on each match.
6. When a match is undone, recheck everything on that list.

**7. Dependencies.** Has to exist first: Evidence and protected history (CAP-03); One picture of health care (CAP-63). From outside: qualified clinical, coding, compliance and statistics reviewers (DEP11). Build layer 4 of 10.

**8. Validation.** Planted twins, sisters, name changes, typing errors and shared phones. Count wrong joins and missed joins separately, because a wrong join does more harm.

**9. Decision boundaries.** FAITH may: match when the evidence is strong, and hold when it isn't. FAITH never does this: guess between two people, or join records across agencies.

**10. Failure conditions.** Two patients become one, and a medicine list belongs to nobody. One patient becomes two, and half the history disappears.

**11. User experience.** Both records side by side, what agrees, what doesn't, and two choices: same person or not.

**12. Exceptions.** Newborns and temporary names, a payer ID shared by spouses, a patient who changed a name, and a chart number a vendor used twice.

**13. Monitoring.** Unresolved matches (M14.02), wrong-target attempts (M26.14) and how fast a correction reaches every copy (M48.03).

**14. Security.** Government ID numbers are stored apart, and screens show the last four digits only.

**15. Auditability.** Each match with its evidence, strength and time, and the person's name when a person decided.

**16. Recovery.** Separate the records, rebuild each history from the originals, and list every finding, message and action that used the wrong one.

**17. Acceptance tests.** The tests for HH-161 in registers/REQUIREMENTS.csv, and this one: Join two patients on purpose, let FAITH act on it for a day, then undo it. The list of what has to be fixed must be complete.

## What it needs to see

| | |
|---|---|
| The least it can work with | Assessments (DAT-01) or claims as sent (DAT-04) or the schedule and finished visits (DAT-11) |
| What full strength takes | Medicare eligibility (DAT-07); referral packets and outside records (DAT-15) |
| Other places to look | A payer's eligibility reply, the referral packet, or a call to the patient. |
| How late is too late | Before anything acts on the record. |
| How the information gets checked | Several identifiers that agree, from sources that didn't copy each other. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Fully supported | Everything it needs is there and on time. |
| Late information | Fully supported | Everything it needs is there and on time. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | Medicare eligibility three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The records lead sets the rules. Vitalnote sets the lowest strength allowed. |
| What has to stay true | Identifiers still arrive complete, and wrong joins stay at the agreed level. |
| When a person steps in | Identifiers disagree, or a match would change a medicine list, an allergy or a claim. |
| When it's cut back or stopped | Wrong joins pass the limit, or a source changes how it numbers people. |
| What happens to unfinished work | Held records wait in the records lead's list, oldest first, with what each one is blocking. |
| Who can change, take back or restore it | The records lead, for the agency. Vitalnote for the method, with testing first. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Known pairs, so wrong and missed joins can be counted exactly. |
| A real agency | How messy real identifiers are at one agency. |
| Access someone has to grant | None beyond CAP-01. |
| Independent validation | A blind check of a sample of matches. |
| A licensed or qualified professional | None. |

## Where it stands

- Open decisions: O04. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: None beyond CAP-01.
- Earlier work it carries: REQ-014, REQ-015, REQ-016, REQ-151, REQ-153, Ed4-P02, Ed4-P05.
- Built, simulated or approved: no.
