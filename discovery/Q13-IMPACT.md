# What Question 13 changed

Checkpoint 0015 · 2026-12-23

You decided that no vendor, data source or first connection gets to shape FAITH. Every way in is designed from the start, and permission decides when each one goes live. That reached every part of the product, because every part gets its information from somewhere. The answer is saved word for word in answers/Q13-2026-12-23.txt. registers/Q13-TRACE.csv splits it into 127 parts and ties all 405 written lines to a decision, a requirement and a place in the specs.

## What I had wrong

- **My example.** I said "walks by herself" and "took two people to move her" contradict each other. They don't. Medicare scores walking once she's standing, and getting up is its own item. You caught it, and the rule for handling a mismatch now starts from your example (HH-427).
- **The 45 and 14.** Wrong in both directions. The assessment file never names the clinician, so 36 items run in full on files. I had also set aside 18 survey items that mostly need the agency's own survey vendor to send its results. Across every legitimate way in, 74 of the 80 have what they need (FND-82).
- **"It would catch it at 3:05."** A nurse's note can sit on her tablet until it syncs, and nobody else can see it before then (FND-85).
- **Public comparison numbers.** I said one to three years behind. Quality and survey files are seven to ten months behind (FND-83).
- **Files every day.** My plan had a person making them, and you ruled that out as a lasting answer. Anything done by hand now carries an end date (HH-451).

## What it settled

| Decision | In short |
|---|---|
| Q13-A | FAITH belongs to no vendor. Being able to connect, being allowed to, proving it works and turning it on are four separate facts |
| D62 | Connections live in a layer of their own. 33 kinds of system, your named vendors as targets, and an inventory that keeps growing |
| D63 | All 27 ways to exchange information, with eight facts about each. No standard is assumed to carry everything |
| D64 | One framework for every connector, with a definition software can read. A vendor's change stays inside its own connector |
| D65 | FAITH keeps its own picture of health care, with the original beside every translation |
| D66 | No system is the whole truth. The question decides which source governs, and a mismatch starts a question |
| D67 | What each agency's systems can and can't show is tracked all the time. Didn't happen and couldn't see are two answers |
| D68 | Eleven times on every event. Late news gets its own answer, and it's never shown as live |
| D69 | Connections work both ways where they're allowed to, with twelve controls on anything going out |
| D70 | All 23 ways to use FAITH are planned, inside the software people already use wherever possible |
| D71 | One triage for everything, whichever connection it came through |
| D72 | Every way in is judged by what it adds to Live Reimbursement Gap Detection, and FAITH prices what an agency can't see |
| D73 | One screen for managing connections, and five states for every capability |
| D74 | Every legitimate way into Homecare Homebase, Forcura and the rest. The first live source is the richest one already allowed |
| D75 | Twenty security controls at every connection. Outside words never give permission, and having information isn't permission to use it |
| D76 | Every connection will fail someday. The rest keeps working, and the manual plan fits the people really there |
| D77 | The practice world and the real one share a design. Stand-ins are labeled, nothing about a vendor is made up, and every ability carries one of twelve states |
| D78 | One design at every size. Changing charts doesn't mean losing FAITH |
| D79 | All 80 SHP items worked again on your ten questions |
| D80 | Wes gets the whole product running in a simulated agency, under six conditions, with everything labeled for what it is |
| D81 | It goes through every document. It doesn't authorize outside contact, applications, live access, contracts or engineering |

## What you asked me to decide

You left it to me whether the information environment is a twin of its own or part of the others. I made it a twin of its own, one for each agency. It describes the agency's sources, which none of the others do, and every other twin has to ask it the same question: could I have seen this? It also keeps two problems apart. When FAITH can't do something, you can tell whether FAITH isn't good enough yet or nobody could see it from there. specs/04 has all five reasons. It's yours to overturn.

## The 80 SHP items, worked again

| Information available | Full | Partly | Needs an approved vendor | No outside data needed |
|---|---|---|---|---|
| Files, payers and public data | 36 | 40 | 1 | 3 |
| The same, plus a schedule that sends itself | 55 | 21 | 1 | 3 |
| A copy of the chart's database, or a direct connection | 58 | 18 | 1 | 3 |
| Every legitimate way in, survey results included | 74 | 2 | 1 | 3 |

Sixteen of the 74 lean on comparison numbers older than SHP's. The two that stay partly short are the national comparison database (SHP-74) and proven predictions (SHP-77). registers/SHP-ROUTES.csv answers your ten questions for each item. It's all on paper, and nothing has been run.

## Through all 23 areas you named

| You said to carry it through | What changed | Where |
|---|---|---|
| Complete product definition | FAITH works with whatever an agency has, and every SHP item answers ten questions | specs/00, specs/01 |
| Enterprise architecture | A new layer around the outside of the product map, one design at every size, and each agency kept apart from the next | specs/00, specs/07, specs/08 |
| System architecture | Sixteen new parts, from a connector layer to second suppliers for FAITH itself | specs/07 |
| Data architecture | FAITH's own picture of health care: 47 kinds of thing, twelve shared records and 176 fields | specs/14, registers/DATA-MODEL.csv, registers/DATA-CONTRACTS.csv |
| Integration architecture | Rewritten. 27 ways in, 66 connections, 30 facts for each connector and twelve controls going out | specs/06 |
| Digital Twin architecture | A twin for each agency's information, linked to the rest | specs/04, specs/13 |
| Matrix comparison logic | Seven new comparisons, and a check on what could be seen before anything counts as missing | specs/04 |
| Clinical intelligence | A mismatch starts a question. Each question has a source that governs it, and the clinician still decides care | specs/04, specs/14, registers/SOURCE-AUTHORITY.csv |
| Financial intelligence | What it costs an agency not to see, in both directions | specs/11 |
| Regulatory intelligence | Thirteen rules that come with connecting to everything | specs/03 |
| Live Reimbursement Gap Detection | All 66 connections rated against your twelve comparisons. 49 feed at least one | registers/REIMBURSEMENT-PATHS.csv, specs/11 |
| Documentation integrity | Five kinds of statement kept apart, and text an AI wrote is a claim until a person checks it | specs/14, CAP-34 |
| Workflow architecture | Nobody types the same thing twice because of FAITH, and every kind of action has its own idea of what matters | specs/02, specs/12 |
| Intelligent triage | One waiting room for every connection. FAITH notices when somebody already handled it | specs/04, CAP-19 |
| User interfaces | 23 ways to use FAITH, seven things a screen adapts to, and everything shows its age | specs/02, registers/SURFACES.csv |
| Security and privacy | Twenty controls, sixteen threats, and limits that stay attached to a record | specs/07, specs/03 |
| Governance and autonomy | A sealed approval compared with what's about to leave, for every kind of action | specs/12 |
| Infrastructure | Queues that survive a crash, work on the device, and a second supplier or a safe way to run on less | specs/07, DEP40 |
| Testing and validation | 23 connector tests and 44 parts for the simulated world | specs/07, registers/CONNECTOR-TESTS.csv, registers/SIMULATION-SPECS.csv |
| Deployment | Twelve states for each ability, and 33 steps to going live at one agency | specs/15, registers/ACTIVATION.csv |
| Implementation | Where an agency starts, the connection screen, and what Wes can work out for his own organization | specs/15 |
| Commercial scalability | What each connection costs, and what the next customer on it costs | specs/08 |
| Maintenance and future expansion | Versions, tests and a way back for every connector, and changing charts without starting over | specs/06, specs/15 |

The twelve living records you named are listed in specs/07 with what's in each one today. Seven new capabilities carry the work, CAP-62 to CAP-68. All 68 pages now say what the capability needs to see and how it does under six conditions.

## Conflicts this answer created

Twenty, all in registers/CONTRADICTIONS.csv. These are the ones that aren't finished.

| What pulls apart | Where it stands |
|---|---|
| FAITH remembers, and some vendors' terms bar keeping a copy | Needs you (O52). Until then FAITH doesn't use a source like that for anything it has to remember |
| Support every way in, and each one costs money to keep running | Needs you (O55) |
| FAITH recommends connections, and Vitalnote may earn from them | Needs you (PRP-13) |
| Other companies' software can connect, and some of them compete with us | Needs counsel, then you (O53) |
| History survives a change of charts, and records go back when a contract ends | What stays after an agency leaves FAITH needs you (O37) |

## Where I read between your lines

Change any of these if I got it wrong.

- **Never discard, and collect only what's needed.** FAITH doesn't drop anything it was allowed to receive. It asks only for what a named purpose needs.
- **Which record governs, and who decides care.** FAITH picks the record to rely on for a question. The clinician decides what's true about the patient and what to do.
- **Missing never counts against anyone, and Medicare doesn't pay for what isn't written.** FAITH says both, side by side: we can't tell whether it happened, and the record doesn't support billing it today.
- **Software on another company's screens** runs only in FAITH's own name, with written permission. It never borrows a person's sign-in.
- **The richest authorized source** is ranked by how much it holds, how fresh it is, what its terms allow and what it takes to start.
- **Hand uploads outside your five uses** get an end date, a route that replaces them and a name.
- **The five support states** needed definitions, and the six conditions needed delays. Both are mine (specs/04, specs/15).
- **I added eight facts** to your 22 for each connector, such as whether FAITH may keep a copy and who to call at 3 am.
- **Independence covers our own suppliers,** hosting and AI models included.
- **A comparison between branches** has to allow for how well FAITH could see each one. That follows from what you said about missing information (HH-475).
- **Signing up for a vendor's practice system** counts as contacting the vendor, so it waits for your OK.

## Missing pieces I found

- **Nothing in the package, or in my own requirements, said Vitalnote has to tell an agency about a breach.** Federal rules do, within 60 days at most, and the clock starts when we should have known (HH-174).
- Medicare eligibility checks fail now unless the agency has enrolled with whoever sends them (HH-162).
- Letting other companies connect could make Vitalnote a health information network in law (HH-165).
- When an ambulance crew helps someone up and leaves, nobody tells the agency, and 21 percent had an emergency visit within 14 days in one study (FND-93).
- A vendor can come back from an outage while FAITH is still locked out (HH-458).

FINDINGS.md has the rest, FND-81 to FND-99.

## Earlier requirements

All 284 earlier requirements are still there. 80 were added: 66 from your answer, 13 from outside rules it brings in and 1 proposal. 56 were adjusted, most of them only to point at the new decisions. HH-213 moved from proposal to decision and says something different now.

## What it doesn't do

Nobody was contacted, nothing was signed up for and nothing was built. Of 66 connections, 56 have a place in the design and 10 are only identified. None is further along than that. Of the 33 steps to going live at an agency, five need your OK.

## Unresolved

Four new open issues, O52 to O55, and what's left of O03, O04, O13, O16, O17, O21, O26 and O37. QUESTIONS.md lists all 47 decisions still to come and what waits on each one.

## Next

Question 14 asks what should always reach a person, even when FAITH is sure it's handled.
