# CAP-73 One true medicine list

First draft, checkpoint 0017. This is row CAP-73 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Compares every medicine list a patient has with what she's really taking, finds what doesn't fit and gets it to someone who can settle it before the next dose that matters.

**Carries** HH-175. **Also serves** HH-161, HH-371, HH-425, HH-427, HH-478, HH-480, HH-534.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Medicines, allergies and diagnoses (DAT-14) | Needs outside confirmation | Diagnoses are in the assessment and the claim. The full medicine list usually isn't. |
| Visit notes and clinical narrative (DAT-12) | Needs outside confirmation | Rarely in standard exports. Needs a chart connection, the agency's own database copy or printed records. On Homecare Homebase's field app, a note stays on the device until it syncs. |
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Referral packets and outside records (DAT-15) | Needs outside confirmation | Arrive by fax, portal or message. The agency can forward its own copies. |
| Fax, phone and text delivery records (DAT-21) | Inferred | They show a send. They don't show that the right person read it. |
| What staff, patients and families report to FAITH (DAT-35) | Unavailable | Doesn't exist until people use FAITH. |
| Supplies, equipment and pharmacy records (DAT-37) | Needs outside confirmation | Many small feeds, none chosen. Pharmacy fills are the exception: one national network has most of them, and several home health charts can ask it for one patient at a time (S337 to S341). |

**3. Integrations.** The chart's medicine list, hospital papers, orders, and pharmacy fills through the network several charts already ask (INT-52).

**4. Permissions.** Reads and compares. Which medicine she takes is a practitioner's decision, and the review belongs to a qualified clinician.

**5. Data contracts.** Takes in every list, with who made it and when. Gives out one side-by-side view, each mismatch, why it could matter, who prescribes each one and when the next dose is.

**6. Processing logic**

1. Gather every list and date each line.
2. Ask the network for fills again on a schedule, and after any hospital stay or new prescriber, because one look at admission goes stale.
3. Match brand, generic, strength and form.
4. Set what's ordered beside what's filled and what's in the organizer.
5. Sort mismatches: a copy error, a planned change, a duplicate, a dangerous mix, a missing one, a stopped one still taken, one that isn't working.
6. Ask the ten questions.
7. Work out the next dose that could hurt her.
8. Put it in front of the clinician, with both prescribers named.
9. Check again after the next fill.
10. Ask her by text whether anything new came from the pharmacy, and check the answer against every list.

**7. Dependencies.** Has to exist first: Matching people and records (CAP-02); Checking the evidence (CAP-04); Reading documents (CAP-05); The rule library (CAP-07). Works alongside: Orders and signatures (CAP-32); Documentation integrity (CAP-34); Messages to patients and caregivers (CAP-38); Finding out before asking (CAP-70). From outside: licensed code sets and standards (DEP16); FAITH's own suppliers: hosting, AI models, texting, phone, fax, maps and drug information (DEP40); fill dates from pharmacies, and someone at the pharmacy who can cancel a refill (DEP43). Build layer 6 of 10.

**8. Validation.** Three hundred simulated patients with planted mismatches, judged first by a nurse and a pharmacist. Count dangerous ones missed before counting needless ones raised.

**9. Decision boundaries.** FAITH may: compare, flag, line up the facts and draft the question. FAITH never does this: tell a patient to stop or start a medicine, change an order, or call the list right because the systems agree.

**10. Failure conditions.** The fill news is a day behind, and her next pill is tonight. Two lists copied the same mistake. She takes her sister's pills. The label says once a day and the organizer has two.

**11. User experience.** Two blood thinners. Eliquis from Dr. Shah, filled Monday. Warfarin from Dr. Cole, filled Thursday. Her next dose is at 8 tonight.

**12. Exceptions.** Overlaps a practitioner planned, samples from an office, vitamins and herbs, a pump, medicines from another country, and a patient who won't show the bottles.

**13. Monitoring.** Medicine reconciliation (M01.09), list conflicts (M33.01), suspected drug harm (M33.07) and problems closed too soon (WM-98).

**14. Security.** Some medicines give away a condition she may want kept private. Only people treating her see those.

**15. Auditability.** Every list as it arrived, each mismatch, who settled it and what they saw.

**16. Recovery.** When a list was wrong, find everyone who used it since and tell them.

**17. Acceptance tests.** The tests for HH-175 in registers/REQUIREMENTS.csv, and this one: Run two blood thinners five ways: switched on purpose, overlapped on purpose, nobody meant it, already fixed, and fixed before the newest fill. FAITH has to handle all five differently.

## What it needs to see

| | |
|---|---|
| The least it can work with | Medicines, allergies and diagnoses (DAT-14) |
| What full strength takes | Visit notes (DAT-12); orders and signatures (DAT-13); referral packets and outside records (DAT-15); supply, equipment and pharmacy records (DAT-37) |
| Other places to look | The bottles and organizer in the home, the pharmacy, hospital papers and the patient. |
| How late is too late | Before the next dose that could hurt her. |
| How the information gets checked | Someone qualified looks at what she's really taking. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Medicines, allergies and diagnoses in part, and a day old; visit notes in part, and a day old; orders and signatures in part, and a day old; supply, equipment and pharmacy records in part. |
| Late information | Degraded | Medicines, allergies and diagnoses two days late; visit notes two days late; orders and signatures two days late. |
| A copy of the chart's database | Partly supported | Supply, equipment and pharmacy records in part. |
| A direct chart connection | Partly supported | Supply, equipment and pharmacy records in part. |
| Things go wrong | Degraded | Medicines, allergies and diagnoses three days old; visit notes three days old; orders and signatures three days old; supply, equipment and pharmacy records in part. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The agency's clinical manager. A pharmacist corrects the checks before anyone relies on them. |
| What has to stay true | The drug information is current, and each list's age is known. |
| When a person steps in | Every mismatch that could hurt her, and every decision about what she takes. |
| When it's cut back or stopped | The drug information is out of date, or a dangerous mismatch got missed. |
| What happens to unfinished work | It stays open with the clinician, with the next dose showing. |
| Who can change, take back or restore it | The clinical manager and a pharmacist. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Lists, fills and organizers that disagree, with the truth known. |
| A real agency | What's really in the organizer. |
| Access someone has to grant | The chart's list, hospital papers and a way to see fills. |
| Independent validation | A pharmacist's own test. |
| A licensed or qualified professional | A nurse, a pharmacist, and device review for anything urgent (O40). |

## Where it stands

- Open decisions: O08, O21, O40. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: The chart's list, hospital papers and a way to see fills.
- Invention entries: INV-01. Confidential.
- Earlier work it carries: M33.
- Built, simulated or approved: no.
