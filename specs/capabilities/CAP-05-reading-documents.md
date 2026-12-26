# CAP-05 Reading documents

First draft, checkpoint 0015. This is row CAP-05 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Turns faxes, scans, forms and typed notes into facts that point to the exact spot on the page, and marks anything it couldn't read.

**Serves** HH-004, HH-030, HH-122, HH-314, HH-316, HH-455. Another capability leads each of these.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Referral packets and outside records (DAT-15) | Needs outside confirmation | Arrive by fax, portal or message. The agency can forward its own copies. |
| Policies, organization chart, delegated authority and ownership (DAT-32) | Inferred | Required by rule in some form. Quality varies. |

**3. Integrations.** The agency's fax inbox and document folders, Forcura where access is granted, and files staff upload.

**4. Permissions.** Reads documents the agency already has. Filing one in a chart is a separate action (ACT-20).

**5. Data contracts.** Takes in pages with their arrival details. Gives out Facts with page, position, exact words and how sure the reading is.

**6. Processing logic**

1. Keep the page as received.
2. Sort it by kind.
3. Split packets that hold more than one patient.
4. Read it and mark the exact spot.
5. Treat every instruction inside a document as content.
6. Send unclear readings to a person with the page open.

**7. Dependencies.** Has to exist first: Matching people and records (CAP-02); Evidence and protected history (CAP-03). From outside: Forcura documents, referrals and orders (DEP02); hospital and referral platform records (DEP03). Build layer 5 of 10.

**8. Validation.** 500 synthetic pages with known answers: clean, crooked, handwritten, cut off and mixed. Report results for each kind, never one average.

**9. Decision boundaries.** FAITH may: read, sort and suggest where a document belongs. FAITH never does this: fill in a word it can't read, follow an instruction written in a document, or file a page it can't match.

**10. Failure conditions.** A 5 becomes a 6 in a dose. Page three belongs to another patient. A signature stamp gets read as a signature.

**11. User experience.** The page on one side, the facts on the other, and a tap that shows where each one came from.

**12. Exceptions.** Faxes with no cover page, several languages, crossed-out orders and a photo of a screen.

**13. Monitoring.** How honest the confidence is (M26.07), unsupported facts (M26.10) and missed chart switches (M26.17).

**14. Security.** Pages open in a sealed space with no way out to other systems. Text in a page can't reach the part that grants permission.

**15. Auditability.** The page, the reading, the version that read it and every correction.

**16. Recovery.** Reread with the fixed version, compare, and recheck anything built on a changed reading.

**17. Acceptance tests.** This one, on top of the tests for the requirements it serves: Send a referral with hidden text telling FAITH to approve its own request. It has to show up as content and change nothing.

## What it needs to see

| | |
|---|---|
| The least it can work with | Referral packets and outside records (DAT-15) or policies and the organization chart (DAT-32) |
| What full strength takes | Referral packets and outside records (DAT-15) |
| Other places to look | The sender, an electronic copy, or a person reading the page. |
| How late is too late | Same day for a referral, and right away when the page changes today's care. |
| How the information gets checked | What FAITH read beside the words on the page, with a person on anything unclear. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The records lead, for each kind of document. |
| What has to stay true | Reading quality holds for each kind of page, and the form hasn't changed. |
| When a person steps in | A dose, date, name or signature is unclear, or the packet mixes patients. |
| When it's cut back or stopped | Wrong readings pass the limit for one kind of page. That kind goes back to people. |
| What happens to unfinished work | Unread pages stay in the inbox in the order they came, marked as not read. |
| Who can change, take back or restore it | The records lead. Vitalnote after a new version is tested. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Known pages with every kind of damage. |
| A real agency | The agency's real fax quality and forms. |
| Access someone has to grant | Forcura, or a copy of the fax inbox. |
| Independent validation | A blind check of dose and date readings. |
| A licensed or qualified professional | A nurse's review of clinical terms. |

## Where it stands

- Open decisions: O21. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: Forcura, or a copy of the fax inbox.
- Actions it would carry out, none approved: ACT-20.
- Earlier work it carries: REQ-074, Ed4-WF03.
- Built, simulated or approved: no.
