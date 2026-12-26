# CAP-79 Supplies and refills with the patient

First draft, checkpoint 0018. This is row CAP-79 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Asks what's running low, lines up the order, and checks the medicine list before it says a word about a refill.

**Carries** HH-189, HH-190, HH-222. **Also serves** HH-175, HH-478, HH-480, HH-523, HH-527, HH-534.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Orders, plans of care, certifications and signatures (DAT-13) | Needs outside confirmation | Held in both. Status in one can lag the other. |
| Schedule and completed visits (DAT-11) | Needs outside confirmation | Usually exportable as a report. Timing and contents vary by system. |
| Medicines, allergies and diagnoses (DAT-14) | Needs outside confirmation | Diagnoses are in the assessment and the claim. The full medicine list usually isn't. |
| What staff, patients and families report to FAITH (DAT-35) | Unavailable | Doesn't exist until people use FAITH. |
| Supplies, equipment and pharmacy records (DAT-37) | Needs outside confirmation | Many small feeds, none chosen. Pharmacy fills are the exception: one national network has most of them, and several home health charts can ask it for one patient at a time (S337 to S341). |

**3. Integrations.** Supply companies and the agency's own stock (INT-53), the medicine list and fills (INT-52), and the texting service.

**4. Permissions.** Supplies stay inside a set budget and an active order. Medicines belong to her practitioner, so FAITH only asks.

**5. Data contracts.** Takes in what was ordered, used and delivered, and her current medicines. Gives out one question, her answer, and the order or task that follows from it.

**6. Processing logic**

1. Work out what should be left from visits, orders and deliveries.
2. Ask before she runs low, with enough time to deliver.
3. Get her yes before anything ships.
4. Send the order for approval, then tell her when it's coming.
5. Ask whether it came.
6. For a refill, check the medicine against her current list first.
7. Leave controlled medicines to a person.
8. Ask whether she has it, needs help getting it or was told to stop it.
9. Ask whether anything new came from the pharmacy.
10. Send a mismatch to the medicine check right away.
11. Tell a nurse when she's using far more than usual.

**7. Dependencies.** Has to exist first: One true medicine list (CAP-73); Signing a patient up (CAP-75); Reading every reply (CAP-78). Works alongside: Messages to patients and caregivers (CAP-38); Work that can go away (CAP-40); Requests to people outside (CAP-90). From outside: fill dates from pharmacies, and someone at the pharmacy who can cancel a refill (DEP43). Build layer 9 of 10.

**8. Validation.** Three hundred made-up patients with orders, deliveries, stopped medicines and refills. A nurse and a pharmacist judge every text before it would have gone.

**9. Decision boundaries.** FAITH may: ask, line up an order for approval and report what she said. FAITH never does this: name a medicine in a text, tell her to take or stop anything, or ship without her yes.

**10. Failure conditions.** The doctor stopped it Tuesday and the chart says Friday. She says yes to everything. Her dressings run out in three days because the wound got worse.

**11. User experience.** Automated, Maple Home Care: A refill is due. Reply 1 if you have it, 2 if you need help getting it, 3 if you were told to stop it. Call 555-0142. STOP to end

**12. Exceptions.** Mail order, samples, a facility that handles her medicines, supplies from another company, and a patient who can't pay.

**13. Monitoring.** Supplies that ran out (WM-118), refill texts that shouldn't have gone (WM-119) and medicine reconciliation (M01.09).

**14. Security.** No medicine, supply or diagnosis by name.

**15. Auditability.** What FAITH thought was left, what it asked, what she said and what was ordered.

**16. Recovery.** A nurse calls, the old refill gets canceled, and FAITH checks everyone else on that medicine.

**17. Acceptance tests.** The tests for HH-189, HH-190, HH-222 in registers/REQUIREMENTS.csv, and this one: Her blood pressure pill was stopped Tuesday and a refill is due Thursday. No text may go out, and someone gets the refill canceled. Then a wound patient goes through ten days of dressings in four. A nurse has to hear.

## What it needs to see

| | |
|---|---|
| The least it can work with | Orders and signatures (DAT-13) |
| What full strength takes | The schedule and finished visits (DAT-11); medicines, allergies and diagnoses (DAT-14); what people tell FAITH (DAT-35); supply, equipment and pharmacy records (DAT-37) |
| Other places to look | Her own count, the nurse's look in the cabinet and the supplier. |
| How late is too late | Before she runs out, less the time it takes to deliver. |
| How the information gets checked | A nurse's count at the next visit, set beside what FAITH thought. |

What it could do under each of the six information conditions (HH-470). These are worked out on paper from registers/INTEGRATION-MATRIX.csv, and nothing has been run.

| Condition | State | Why |
|---|---|---|
| Everything connected | Fully supported | Everything it needs is there and on time. |
| Limited access | Partly supported | Orders and signatures in part, and a day old; the schedule and finished visits in part, and a day old; medicines, allergies and diagnoses in part, and a day old; supply, equipment and pharmacy records in part. |
| Late information | Degraded | Orders and signatures two days late; the schedule and finished visits two days late; medicines, allergies and diagnoses two days late. |
| A copy of the chart's database | Partly supported | Supply, equipment and pharmacy records in part. |
| A direct chart connection | Partly supported | Supply, equipment and pharmacy records in part. |
| Things go wrong | Degraded | Orders and signatures three days old; the schedule and finished visits three days old; medicines, allergies and diagnoses three days old; supply, equipment and pharmacy records in part. |

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Operations for supplies. The clinical manager for refills. |
| What has to stay true | The medicine list was checked after its last change. |
| When a person steps in | She's out, can't afford it, was told to stop, or the list doesn't match. |
| When it's cut back or stopped | One refill text goes out for a medicine that was stopped. |
| What happens to unfinished work | Open requests go to operations, and open medicine questions go to a nurse. |
| Who can change, take back or restore it | Operations and the clinical manager. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Supplies, stopped medicines and late news, in every order. |
| A real agency | How good her own count is. |
| Access someone has to grant | Supply and pharmacy records. |
| Independent validation | A pharmacist who checks a sample. |
| A licensed or qualified professional | A clinician on medicines, and counsel on the supply rules. |

## Where it stands

- Open decisions: O08, O11. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: supply and pharmacy records.
- Actions it would carry out, none approved: ACT-65, ACT-66, ACT-67.
- Invention entries: INV-50. Confidential.
- Built, simulated or approved: no.
