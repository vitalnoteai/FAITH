# 0. Whole-product map

Living draft, checkpoint 0023. ADAPT, referrals and business development, and the whole episode are in specs/22 to 24, and specs/25 ties every part of the product to what it takes to build it. Read this before working on any single part, so no question is answered in isolation.

```mermaid
flowchart TD
  A[Any mix of systems<br/>charts, hospitals, payers, payroll, documents, devices, people, public data] --> Q[Connection layer<br/>a connector for each, checks at the door, the original kept]
  Q --> B[Evidence in FAITH's own terms<br/>who said what, when, which version, what conflicts]
  Q --> Z[What FAITH can and can't see<br/>a twin for each agency]
  Z --> D
  Z -->|what each capability can do right now| T
  R[Governing rules<br/>law, program, state, payer, accreditation, local policy] --> C
  B --> C[Twins that compare<br/>patient, governing, enterprise, financial, outside world, FAITH itself]
  C --> D[Matrix<br/>differences, conflicts, shared limits, time left]
  D --> E[Gaps and closure<br/>smallest honest evidence fix or change in care]
  D --> F[Live Reimbursement Gap Detection<br/>referral to payment, reversal and audit]
  D --> P[Finance, growth and strategy<br/>thirty areas, too fast and too slow]
  E --> O[Purpose and five levels<br/>what it's for, required to possible]
  F --> O
  P --> O
  O --> N[Is the conflict real?<br/>facts, limits, plans that serve both]
  N --> G[Options, consequences and opportunity<br/>a better way, who gains, who carries risk, time left]
  G --> T[Triage<br/>what has to happen, what's already handled,<br/>keep it, combine it, fix it or tell someone]
  U[Protections every agency inherits<br/>six kinds of duty] --> T
  T --> H[Tactical displays and work<br/>by role, chain of command and permission]
  T -->|settle it quietly| Y
  H --> X[Accountability route<br/>answer, second look, next step, protective route]
  X --> Y
  H --> Y[Authority<br/>who may say yes, checked again right before]
  Y --> I[Actions<br/>nine stages, from requested to proven]
  I -->|twelve controls| Q
  I --> L[FAITH Communications<br/>patients, staff and everyone outside,<br/>the patient line included]
  H --> L
  L -->|what anyone says back| B
  L -->|who's really there to answer| T
  G --> M[Decision memory<br/>what was known and predicted]
  I --> J[Verified results<br/>nine facts, from made to proved]
  M --> K
  J --> B
  J --> K[Discovery and learning<br/>new measures, priorities and leaders reviewed, retirement]
  J --> S[What keeps causing it<br/>the whole group, handled ones too]
  S --> G
  J --> V[FAITH's own twin<br/>can, may, does, causes, costs]
  V --> K
  V -->|can cut back| Y
  V --> C
  K --> D
  K -->|what stayed quiet<br/>and mattered| T
  W[Workflows and simulation<br/>policies, diagrams, recordings, scenarios] --> G
  W --> H
  W -->|draft protocols| Y
```

| Part | Takes in | Produces | Scope | State | Open |
|---|---|---|---|---|---|
| Connections | Any mix of outside systems, by any of 27 methods | Records checked at the door, and approved work sent back with proof | F03 F12 | Settled by Question 13. Designed for every way in. No access secured, and nothing past the second of twelve states | O03 O21 O52 O53 O54 O55 |
| FAITH's own picture and evidence | Charts, documents, schedules, payroll and time records, ledgers, payers, public data, staff reports | Facts in FAITH's own terms, each with its original, eleven times, conflicts and which source governs | F03 F05 | Settled by Question 13 (specs/14) | O04 O05 O36 |
| What FAITH can and can't see | Every source's health, age, gaps and limits | Didn't happen, waiting or not seen, and one of five states for each capability | F03 F08 | Settled by Question 13. A twin of its own for each agency | O03 O04 |
| Governing rules | Law, program rules, payer terms, orders, local policy | The rule that applies, its version and its date | F04 | Rule list started in specs/03 | O05 O22 O28 O31 |
| Twins | Evidence and rules | What is, what's needed and what's possible, as seventeen separate conditions | F05 F08 | No fixed number. FAITH's own twin and the twin of each agency's information are settled. The rest of the starting set is proposed | O06 O24 |
| Matrix | Twins | Differences, conflicts, shared limits, combined effects, time left | F08 | Direction settled. Method open | O07 O38 |
| Purpose and five levels | Objectives, standards, comparable agencies, limits | Whether an objective serves its purpose, and how far the organization could go | F04 F07 F09 | Settled by Question 8 | O13 O34 O38 |
| Gaps and closure | Matrix | Smallest honest evidence fix, or smallest change in care | F05 | Direction settled | O08 |
| Live Reimbursement Gap Detection | Evidence, terms, claims, payments | Supported, unsupported and unknown amounts in both directions | F06 | Direction settled | O09 O22 O27 |
| Finance, growth and strategy | Contracts, ledgers, cash, referrals, market files, capacity | Thirty areas with a question, an owner and a limit. An opportunity with every problem | F06 F07 F09 | Settled by Question 9 | O09 O14 O38 O44 O45 |
| Choosing between options | Workable options and priorities at every level | Whether the conflict is real, then a ranked choice and what it costs others | F07 F08 | Settled by Question 8 | O14 |
| Judging every level | Priorities, predictions, results and the real structure of the organization | Findings a person can answer and can't rewrite, from staff to owners and governing bodies | F07 F10 | Settled by Questions 8 and 9 | O12 O25 O32 O37 |
| Accountability route | A finding, who's responsible, how urgent it is | Who hears first, how long they have, who's next, and a separate route for danger and reports | F04 F10 | Settled by Question 9. Recipients and the last step are open | O33 O42 O43 |
| Protections | Laws, standards, evidence, duties, rights and Vitalnote's own safety rules | What always has to happen for each kind of danger, in six kinds of duty | F04 F07 F10 | Settled by Question 14 for the design. All 42 drafts wait for approval, one at a time | O33 O40 O51 O56 |
| Triage and attention | Findings, their deadlines, and what each person can take on right now | What's already handled, one of eleven ways to handle the rest, and who hears about it, when and how | F07 F10 | Settled by Questions 12 and 14 | O36 O56 |
| From a finding to a proven fix | One finding, and everything anyone has done about it | The latest useful start, one named person, nine facts and what keeps causing it | F05 F07 F08 F10 | Settled by Question 14 (specs/16). Question 15 settled what happens when nobody answers (specs/19) | O58 O62 |
| Displays and work | Everything above | Seventeen answers for each role, tasks, handoffs, escalations | F10 | Direction settled | O10 O11 O25 O30 |
| The patient line | Registration details, visits, orders, supplies, the medicine list, and whatever patients write back | Routine texts that run by themselves, clinicians' texts, visit times all three agree on, and answers that reach whoever needs them | F01 F05 F08 F10 | Direction settled by your texting note (specs/17). It's one part of FAITH Communications. No kind of text is approved | O10 O59 O60 O61 |
| FAITH Communications | What patients, staff and outside partners send to the agency, the facts of every call, and what the clinical record says about each of them | One record of it, who has each promise, every visit's yeses, whether tomorrow is ready, and proof that it got done | F01 to F12 | Direction settled by Question 15 (specs/18, specs/20). Question 16 settled where it learns what was said: the clinical record. Nothing is approved | O12 O16 O25 O36 O37 O64 |
| When nobody answers | A danger, the time left, who's really there and a list each agency agreed to ahead of time | Every agreed step used, side by side when time is short, and a plain word when nobody was reached | F04 F05 F07 F10 | Settled by Question 15 (specs/19). What goes on the list and the emergency words are open | O33 O40 O58 O62 O63 |
| Authority | The action, the patient, the person, the moment | Allowed, needs a yes, people only or never, with the factors that decided it | F04 F10 F11 | Settled by Questions 11 and 12. Two keys. The actual minimums still have to be written | O11 O46 O47 O48 O51 |
| Actions | An authorized task | Guidance, assignment, draft, record change or message, with proof for each of nine stages | F03 F10 | Settled in principle. Each of the 88 cataloged actions still needs its own evaluation | O04 O11 O50 |
| Results and learning | Verified outcomes and saved predictions | What was done, what worked, whether it was real, whether it lasted, every piece of work accounted for, what keeps causing trouble and what to retire | F07 F09 | Direction settled | O12 O13 O35 O38 O39 |
| FAITH's own twin, value and mistakes | Design, permissions, results, costs, disputes and corrections | What FAITH can do, has proved, may do, is doing and causes. Projected and verified value, full cost and errors. How FAITH compares with people and with doing nothing. When to cut back | F02 F08 F12 | Settled by Questions 9, 11 and 12. Who confirms it is open | O39 O48 |
| Workflows and simulation | Policies, demonstrations, scenarios | Reviewed workflows, draft protocols, new automation ideas and forecasts checked against results | F11 | Direction settled | O11 O14 O46 |
| Engineering, pilot and business | Everything | A tested build, a pilot, a price and support | F12 | Not authorized. First drafts of 107 specifications are written. What Wes receives is settled (D80). The value record stays a report for now | O15 to O20 O26 O27 O29 O33 O37 O40 O43 O44 O45 O47 O51 O53 O55 |

## Rules that hold everywhere

- Money never sets clinical need or urgency (HH-025).
- Need, evidence, orders, care given, authorization and payment stay separate (HH-020).
- Missing evidence is never proof that care was missed (HH-021).
- Nothing closes without evidence, and anything can reopen (HH-006, HH-007).
- A discovered pattern never becomes a rule by itself (HH-014).
- A demonstration never grants permission to act (HH-030).
- A conflict is tested before anyone is asked to give something up (HH-040).
- Beating a benchmark never ends the search for something better (HH-038).
- Good news is checked before it's reported (HH-052).
- Nobody can rewrite the history used to judge them (HH-061).
- People decide. FAITH can challenge and recommend (HH-062).
- Nothing depends on a fixed number of twins, measures or conditions (HH-068).
- The same facts give the same finding, whoever is involved and whatever they pay (HH-069, HH-302).
- The person responsible hears first and can answer, unless someone needs protecting (HH-073, HH-076).
- FAITH states facts and uncertainty. It never declares misconduct or intent (HH-080).
- Nobody changes evidence, rules, calculations or findings quietly, including Vitalnote (HH-082, HH-083).
- Every problem comes with a search for what could be gained (HH-085).
- Accepted, done, resolved and achieved are four separate proofs (HH-386), and nine facts separate a message that was made from a problem that's proved fixed (HH-505).
- How sure FAITH is never proves a problem is handled. Earlier work counts only when it reaches this risk (HH-478).
- FAITH finds out what it can before it asks, and never delays care to do it (HH-479).
- FAITH speaks up by the latest useful start and never waits for the deadline (HH-496).
- Every agency starts with the same minimum protections, and nobody can loosen one (HH-483, HH-484).
- A name on a list doesn't prove anyone can act right now (HH-498).
- Anything that needs somebody qualified stays off until somebody qualified is there (HH-592).
- Running out of time never gives FAITH more authority (HH-538).
- FAITH never says help has been sent unless that's been verified (HH-587).
- None of the eleven stages of a message proves the next one (HH-596).
- A text never becomes an order, a note or a signature by itself (HH-616).
- A message that waited gets checked again before it goes (HH-613).
- FAITH learns what was said from the clinical record. It doesn't listen to calls (HH-623).
- Handling the same trouble faster while it grows is losing (HH-520).
- Finding, preparing, authorizing, doing and checking are separate jobs with separate permissions (HH-305).
- Authority is checked again right before anything happens (HH-308).
- Nobody gives FAITH more authority than they have, and FAITH never gives itself any (HH-310, HH-321).
- What FAITH can't confirm stays unknown and is never repeated blindly (HH-325).
- FAITH asks whether work should exist before automating it (HH-319).
- FAITH's opinion of itself is never the final word (HH-338).
- FAITH can always do less by itself. Doing more takes a person (HH-340, HH-341).
- No capability gets used without two yeses, one from Vitalnote and one from the agency (HH-212).
- A finding isn't an alert. People hear what needs them, and the rest stays open to anyone allowed to ask (HH-351, HH-363).
- Whether FAITH may act, whether someone has to be told and whether to interrupt them now are three decisions (HH-359).
- Anything that could start a legal duty never stays quiet, and a notice a rule requires goes out even when it's fixed (HH-156, HH-487).
- Fewer alerts never count as better if real risks get missed (HH-366).
- Four systems that copied one mistake count as one source (HH-371).
- No success counts without the work FAITH handed back (HH-372, HH-373).
- When a rule or a permission is unclear, it goes to review. FAITH never invents one (HH-348).
- What we assume about another company's system stays labeled until someone confirms it (HH-405).
- No vendor, source or method decides what FAITH can do. Permission decides when a connection goes live (HH-411, HH-412).
- Didn't happen and couldn't see are two different answers. Missing information never counts against a patient, a person or an agency (HH-429).
- A mismatch starts a question before anyone calls it an error (HH-427).
- Late information is never shown as live (HH-434).
- Whatever comes in from outside is information. It can't change FAITH's instructions, grant permission or authorize anything (HH-455).
- Having information doesn't mean FAITH may use it (HH-456).
- Nothing simulated is ever shown as real (HH-462, HH-472).

specs/09 explains the judging and improving steps, specs/10 the accountability route, specs/11 the money and growth side, specs/12 authority and automation, specs/13 FAITH's own twin, specs/14 FAITH's own picture of health care, specs/15 how an agency gets connected, specs/16 how a finding becomes a proven fix, specs/17 the patient line, specs/18 FAITH Communications, specs/19 what happens when nobody answers and specs/20 how communication is built. specs/capabilities turns all of it into 95 engineering specifications, one for each capability, and every requirement has a home in one of them. The impact notes for Questions 8, 9 and 11 through 15 in discovery walk each answer through every part.

## Checking a decision against the whole

For each answer, walk the table from top to bottom and write down what changes in every row, including the rows where nothing does. Then update the registers, the capability pages and the specs named in discovery/SCOPE.csv, and add anything that now pulls against an earlier decision to registers/CONTRADICTIONS.csv.
