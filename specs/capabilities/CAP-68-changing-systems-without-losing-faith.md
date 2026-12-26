# CAP-68 Changing systems without losing FAITH

First draft, checkpoint 0016. This is row CAP-68 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Moves an agency from one chart, clearinghouse or supplier to another and keeps its history, work, knowledge and twins, as far as the old contract and the law allow.

**Carries** HH-466, HH-467. **Also serves** HH-061, HH-134, HH-161, HH-423, HH-458.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Claims as sent (837) (DAT-04) | Verified | One national format, with a line for every visit: date, length and discipline. Each clearinghouse has to say how a copy gets out. |
| Payments and remittances (835) (DAT-06) | Verified | One national format. A Medicare file stays in the mailbox only 14 days. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| The agency's own copy of its chart database (DAT-17) | Needs outside confirmation | Homecare Homebase has done this for some agencies, and consultants still help set it up. One public contract from 2014 gave a monthly extract on request and a full copy at the end. Who qualifies today, the price, whether notes are included and whether outside software may read it aren't public. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| The agency's contracts with its vendors, and interface terms (DAT-48) | Needs outside confirmation | Each agency holds its own. One Homecare Homebase contract from 2014 is public, and so are the outside developer terms of four chart companies. |
| Live chart connection, read and write (DAT-18) | Needs outside confirmation | Homecare Homebase offers it to certified partners by HL7 and FHIR. It works closely with SHP and now sells products that compete with FAITH. |

**3. Integrations.** The old system, the new one and FAITH, all three at once for a while.

**4. Permissions.** The agency decides to change. Counsel reads what the old contract says about leaving.

**5. Data contracts.** FAITH's own identity for every person, visit, order and claim, with the old number and the new one beside it.

**6. Processing logic**

1. Read the old contract's exit terms first.
2. Bring the full history over while the old system still answers.
3. Match old numbers to new ones, and hold the doubtful ones.
4. Run both side by side.
5. Recount everything, and read a sample.
6. Move open work last, each piece with a named owner.
7. Keep what may be kept, and destroy what has to be.

**7. Dependencies.** Has to exist first: Matching people and records (CAP-02); Evidence and protected history (CAP-03); Setup at any size (CAP-56); The connector framework (CAP-62); One picture of health care (CAP-63); Managing connections (CAP-65). From outside: FAITH's own suppliers: hosting, AI models, texting, phone, fax, maps and drug information (DEP40); each agency's own contracts with its vendors, and a person there who can sign for a connection (DEP41). Build layer 10 of 10.

**8. Validation.** Move a simulated agency between two made-up charts in the middle of a month. Every open duty, clock and dollar has to come out the other side once.

**9. Decision boundaries.** FAITH may: compare, match, recount, and warn about anything that hasn't moved. FAITH never does this: close the old system, drop a record that doesn't fit, or keep what the law or a contract says to return.

**10. Failure conditions.** The old vendor sends a copy without the notes. Half of an episode sits in each chart. The same patient ends up with two histories.

**11. User experience.** A countdown with three numbers: moved, checked, and still only in the old system.

**12. Exceptions.** The agency gets sold, goes through a bankruptcy, loses access early or changes charts in the middle of a survey.

**13. Monitoring.** What survives a chart change (WM-95), unresolved matches (M14.02) and anything counted twice.

**14. Security.** The copy on its way is encrypted, counted and destroyed once the move is proved.

**15. Auditability.** Where each record came from, its old number, its new number and who checked it.

**16. Recovery.** Keep the old source readable until the counts match. Go back to it if they don't.

**17. Acceptance tests.** The tests for HH-466, HH-467 in registers/REQUIREMENTS.csv, and this one: Change charts on the day a recertification, a payer deadline and a discharge all fall due. None may be lost or done twice.

## What it needs to see

| | |
|---|---|
| The least it can work with | Assessments (DAT-01); claims as sent (DAT-04) |
| What full strength takes | The agency's own database copy (DAT-17) or a live chart connection (DAT-18); vendor contracts (DAT-48) |
| Other places to look | Old files, claims, payments and printed records. |
| How late is too late | The whole history, before the old system closes. |
| How the information gets checked | Counts by type, and a sample a person reads side by side. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | No database copy or live chart connection. |
| Late information | Fully supported | Everything it needs is there and on time. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | No database copy or live chart connection. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The agency's top leader, with counsel. |
| What has to stay true | The old system still answers, and the counts keep matching. |
| When a person steps in | Records that don't match, a duty with no owner, or anything the old contract limits. |
| When it's cut back or stopped | Counts stop matching, or the old vendor objects. |
| What happens to unfinished work | Open work stays where it started until someone accepts it in the new place. |
| Who can change, take back or restore it | The agency and Vitalnote together. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Whole moves between stand-in charts, with planted losses. |
| A real agency | What an old vendor really hands over. |
| Access someone has to grant | Exit copies, and their format. |
| Independent validation | A count by someone outside the move. |
| A licensed or qualified professional | Counsel, on exit terms and how long to keep records. |

## Where it stands

- Open decisions: O21, O37. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: exit copies, and their format.
- Invention entries: INV-38. Confidential.
- Earlier work it carries: DOC-15, Ed4-H04.
- Built, simulated or approved: no.
