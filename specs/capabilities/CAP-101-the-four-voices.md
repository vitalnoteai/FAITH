# CAP-101 The four voices

First draft, checkpoint 0023. This is row CAP-101 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Puts the documentation, the order, the clinician and the twins side by side at every stage, and sends each disagreement to the one person who can settle it.

**Carries** HH-651 to HH-654, HH-671. **Also serves** HH-004, HH-006, HH-010, HH-019, HH-063, HH-334.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| OASIS assessments, as the file sent to CMS (DAT-01) | Verified | Two chart systems show agency staff making the file themselves. The format is set by CMS. Homecare Homebase still has to be confirmed. It names the discipline that did the assessment and never the person. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Referral packets and outside records (DAT-15) | Needs outside confirmation | Arrive by fax, portal or message. The agency can forward its own copies. |
| Rule text: federal law, CMS guidance, state law (DAT-26) | Verified | Federal text is public. State rules have to be collected one state at a time. |
| What staff, patients and families report to FAITH (DAT-35) | Unavailable | Doesn't exist until people use FAITH. |

**3. Integrations.** Whatever brings in the notes, orders and packets. The rule library.

**4. Permissions.** Each person sees the items their job can settle, and the voices behind them.

**5. Data contracts.** Takes in facts with a source, an author and a date. Gives out one item: four voices, one sentence, one owner and what closes it.

**6. Processing logic**

1. Collect what each voice says about one thing.
2. Check that they mean the same item on the same day.
3. Stay quiet when they agree.
4. Say in one sentence what doesn't match.
5. Find the cause, so three mismatches with one cause make one item.
6. Pick who can settle it by the kind of question.
7. Send a safety question to a nurse at the same time.
8. Close only when the record shows the answer.
9. Keep every kind's score, real and false.

**7. Dependencies.** Has to exist first: Checking the evidence (CAP-04); The rule library (CAP-07); The twins (CAP-11). Works alongside: Finding and closing gaps (CAP-14); Real conflicts and better options (CAP-16); Questions, challenges and the quiet list (CAP-24); Judging the alerts (CAP-25); Escalation and acceptance (CAP-31). From outside: Homecare Homebase data and embedded access (DEP01); qualified clinical, coding, compliance and statistics reviewers (DEP11). Build layer 7 of 10.

**8. Validation.** All 24 kinds of planted mistake, and hundreds of clean patients that look wrong.

**9. Decision boundaries.** FAITH may: compare, ask and route. FAITH never does this: decide what's true about a patient, or close an item because someone clicked it away.

**10. Failure conditions.** It calls a different day a contradiction. It sends the doctor's question to the nurse. It opens four items for one missing note.

**11. User experience.** The order says therapy only. The hospital note says the incision is draining. One line, both sources, and the office's name beside it.

**12. Exceptions.** A missing voice, a patient who disagrees with the record, and a rule nobody can read clearly.

**13. Monitoring.** Real and false for each kind, missed problems, days to settle and items opened again.

**14. Security.** A person sees only what their job allows, even inside an item.

**15. Auditability.** What each voice said, who was asked, what they answered and what closed it.

**16. Recovery.** Take back a wrong item everywhere it went.

**17. Acceptance tests.** The tests for HH-651 to HH-654, HH-671 in registers/REQUIREMENTS.csv, and this one: Run the whole made-up agency. Score every kind against the key.

## What it needs to see

| | |
|---|---|
| The least it can work with | Visit notes (DAT-12); orders and signatures (DAT-13) |
| What full strength takes | Assessments (DAT-01); referral packets and outside records (DAT-15); the rules themselves (DAT-26); what people tell FAITH (DAT-35) |
| Other places to look | Asking whoever can settle it. |
| How late is too late | Before the next visit or the claim, whichever comes first. |
| How the information gets checked | The record itself shows the answer. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Visit notes in part, and a day old; orders and signatures in part, and a day old. |
| Late information | Degraded | Visit notes two days late; orders and signatures two days late. |
| A copy of the chart's database | Fully supported | Everything it needs is there and on time. |
| A direct chart connection | Fully supported | Everything it needs is there and on time. |
| Things go wrong | Degraded | Visit notes three days old; orders and signatures three days old. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The administrator and the clinical lead. |
| What has to stay true | The sources for all four voices are in, or the gap shows. |
| When a person steps in | The voices can't be settled by anyone on the list. |
| When it's cut back or stopped | A kind of flag falls below 8 real in 10. A notice a rule requires and the 42 protections keep going. |
| What happens to unfinished work | Open items keep their owner and print as a list. |
| Who can change, take back or restore it | The clinical lead for the content, and someone outside the build for the scoring. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | 1,000 patients, 400 of them with mistakes and a key. |
| A real agency | How often it's right on messy charts. |
| Access someone has to grant | A route into notes and orders. |
| Independent validation | Outside nurses, therapists, coders and billers. |
| A licensed or qualified professional | Device counsel on the comparison itself. |

## Where it stands

- Open decisions: O04, O06, O08. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: A route into notes and orders.
- Invention entries: INV-01, INV-02, INV-03. Confidential.
- Built, simulated or approved: no.
