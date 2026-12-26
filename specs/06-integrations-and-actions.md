# 6. Integrations, data and actions

Living draft, checkpoint 0019. Covers F03 and the connection side of F10. How FAITH describes what it takes in is specs/14, how an agency gets connected is specs/15, and authority is specs/12.

## Settled

- No single vendor, data source, connection method or first screen decides what FAITH can do. Every legitimate way in is designed from the start, and permission decides when each one goes live (Q13-A, HH-411, HH-415).
- Being able to connect, being allowed to, proving it works and turning it on at one agency are four separate facts (Q13-A, HH-412).
- Connections live in a layer of their own. When an outside system arrives, changes or leaves, FAITH's reasoning, twins, business logic and screens stay as they are (D62, HH-413).
- The agency keeps its clinical systems. FAITH takes data directly from Homecare Homebase, Forcura and hospital documentation sources, among others (Q02).
- FAITH works alone and embedded, with two-way work where supported, and checks resolution across platforms (Q03).
- Original source, version, time, corrections and conflicts are always kept (F03).
- A click, an acknowledgment, a signed note or a closed task never proves the problem was solved (F03).
- Guidance, assignments, drafts, record changes and transmissions each need their own permission (F10).
- When a window closes or harm continues, FAITH moves the finding to the next authorized person by itself (D20, HH-075).
- Every consequential change leaves a trail, including cutting a data feed (D23, HH-083).
- FAITH changes another system, reaches someone or sends something only after a person approves it or under an authorization that person gave ahead of time (Q11-A, HH-211).
- FAITH signs in as itself and never as a person (HH-149).
- What can't be confirmed stays unknown until the other system is checked (D36, HH-325).
- The same answers show in the heads-up display, inside other software, in workspaces and in reports, and FAITH checks the problem is gone whichever one was used (D17, HH-064).
- FAITH shows up in the software people already use whenever that's technically and contractually possible, and in its own screens when it isn't (D48, HH-361).
- Nothing in the design assumes access, a feature or permission to write that hasn't been established (D60, HH-405).
- FAITH reaches another company's system only by a route the agency can give and that system's terms or the law allow (HH-158).
- FAITH evaluates information the moment it can see it, and anything late shows its age (D68, HH-432, HH-434).
- Nothing about a vendor is ever made up. Where there's no real document, a labeled stand-in takes its place (D77, HH-462).
- Phones, texts, fax, email and other tools staff talk in connect through this same layer, with one owner for each kind of message (D102, D110, HH-576, HH-577).

## How the layer works

Think of a trauma bay. The patient can arrive by ambulance, helicopter or the front door, and every crew talks a little differently. The team inside doesn't change how it works for each one. Somebody at the door takes the report, puts it in the same order every time, writes down what the crew really said and notes what nobody knows yet. The connection layer is that person at the door.

```mermaid
flowchart LR
  subgraph O[Outside, any mix of systems]
    A[Charts, field apps, hospitals]
    B[Payers, clearinghouses, Medicare, states]
    C[Documents, fax, devices, people]
  end
  subgraph L[The connection layer]
    D[A connector for each one<br/>its definition, limits, version and state]
    E[Checks at the door<br/>allowed, complete, on time, safe to open]
    T[Translation<br/>the original kept beside FAITH's version]
  end
  subgraph I[Inside FAITH, the same for everyone]
    M[One picture of health care<br/>specs/14]
    N[What FAITH can and can't see<br/>a twin for each agency]
    X[Twins, matrix, gaps, triage, displays]
  end
  A --> D
  B --> D
  C --> D
  D --> E --> T --> M --> X
  E --> N
  N -->|says what it couldn't have known| X
  X -->|approved work only| W[Going out<br/>twelve controls, then proof]
  W --> D
```

Each arrow into the layer can be cut without stopping the others. The box called "what FAITH can and can't see" is new, and specs/04 explains it.

## Every way in

You listed 27 ways to exchange information. Each has a row in registers/CONNECTION-METHODS.csv with what it can really do, its security needs, limits, delay, reliability, difficulty, upkeep and weak points (D63). They fall into six groups.

| Group | What it's good for | What it can't promise |
|---|---|---|
| Live requests, such as FHIR and vendor interfaces | One patient, right now | Every field. Each vendor decides what it fills in |
| Messages and events, such as HL7 v2 and webhooks | Knowing the moment something changed | That a missed message gets sent again |
| Money formats, such as X12 | Claims, payments, coverage and authorizations, nearly the same everywhere | What happened to the patient |
| Copies of a database, such as log shipping | Nearly the whole chart, all at once | Being live, or being writable |
| Files and documents, down to a fax | Reaching anyone, including a two-doctor office | Clean facts. A person has to check anything unclear |
| Working inside other software, on a device or on an old screen | Help in the moment, or a last resort | Anything the owner of that software hasn't agreed to |

**No standard carries everything.** Two hospitals on the same vendor traded lab results in one study, and the meaning still got lost on the way: missing specimen source, different units, mismatched codes (S253). So each connection gets checked field by field against what it promised (HH-416, WM-87).

**Working an old screen with software.** I had ruled this out. You asked for it where it's authorized, so it's in, under three conditions: FAITH's own sign-in, written permission from the agency and from whoever owns the screen, and terms that allow it. Medicare guidance lets a provider fill in a payer's screens this way, and the payer's own agreement can still forbid it (S250, HH-171). A person's login is never used (HH-149).

## One framework for every connector

Every connector is built from the same parts, so any one of them can be built, tested, certified, turned on, watched, updated, walled off, replaced or retired by itself (D64, HH-417).

- **A definition software can read.** Your 22 facts, from vendor and version to costs, contract limits and test status, plus eight I added, such as whether FAITH may keep a copy and who to call at 3 am (registers/CONNECTOR-DEFINITION.csv). Anything unknown says unknown.
- **Versions and a way back.** Each connector is retested whenever it or the other side changes. Renamed and missing fields stop at the door. A change in meaning with no change in shape is the hardest to catch, so FAITH also watches the counts (HH-419).
- **Twenty-three tests,** each tied to the state it unlocks (registers/CONNECTOR-TESTS.csv).

### Twelve states, tracked for each ability

One working connection proves nothing about the rest. Reading, being told, drafting, adding, changing, sending and undoing are separate abilities, each with its own permission, proof and state (D77, HH-437, HH-463).

| State | What we may say |
|---|---|
| Identified | We know it exists |
| Architecturally supported | FAITH is designed for it |
| Technically specified | We know exactly how it should work, from a real document |
| Simulated | FAITH handles this kind of system in practice runs |
| Implemented | The connector is finished on our side |
| Sandbox verified | It works in the vendor's own practice system |
| Vendor validated or certified | The vendor says it passes |
| Production verified | It works with real records at a real agency, for the parts that were checked |
| Customer activated | This agency uses it for this |
| Degraded, suspended or retired | What still works, or that it used to |

**Nothing is past the second state today.** Of 74 connections, 60 have a place in the design and 14 are only identified (registers/INTERFACES.csv). Twelve states answer a different question from the four labels below. A label says how sure we are of a fact, and a state says how far a connection has come.

## Four labels for what we know

You asked for a clear line between what's verified and what isn't (HH-405). registers/DATA-SOURCES.csv lists 59 kinds of source data, who controls each one, how fresh it is, what happens without it and one of four labels.

| Label | What it means | How many |
|---|---|---|
| Verified | I read the rule, the format or the vendor's own instructions | 13 |
| Inferred | It follows from something verified, and nobody has checked | 6 |
| Unavailable | It doesn't exist yet, or needs a license nobody holds | 6 |
| Needs outside confirmation | Someone else has to say yes or show us | 34 |

**35 of the 59 don't need a vendor's permission at all.** 17 depend on the system, and 7 need a vendor to say yes. registers/INTEGRATION-MATRIX.csv shows which of nine ways can carry each kind, in full, in part or not at all.

**One gap I missed before.** The assessment file sent to CMS records the discipline of whoever did it and never the clinician's name (S288). Any view by clinician needs the staff names in the schedule. That changes several SHP answers in specs/01.

## Homecare Homebase, one way in at a time

You asked six questions about each way in: what's offered now, who qualifies, what's in it, how often it updates, whether the notes can be read and what the contract limits (D74, HH-453). registers/WAYS-IN.csv answers them for 42 ways into 25 vendors. These are the ones for Homecare Homebase. Nobody was contacted, so a lot of it still says not known.

| Way in | What public pages show | What only the agency or the vendor can answer |
|---|---|---|
| Partner interfaces | Certified partners read and write by FHIR and HL7 (S40). A monitoring company trades vital signs that way (S260) | The field list, the price, the terms and whether a competing product gets a yes |
| A public interface | None found. Self-serve activation for marketplace partners is due in 2027 (S40, S41) | What it will include |
| Inside the field app | Strategic partners can be. SHP is one (S40) | What it takes to become one |
| Log shipping, a copy of the database | Some agencies have it now. Consultants set it up, and a 2026 job posting names it (S196, S197, S207, S209). It can be read between updates and is never live (S208) | Who qualifies today, the price, whether the notes are in it and whether outside software may read it |
| A monthly extract | In one 2014 contract the agency owned its data and could ask for one, and got a full copy when the contract ended (S206) | What each agency's own contract says |
| The agency's own reports or data warehouse | Agencies build them, often with outside help (S209) | What a given agency has already gathered |
| Scheduled exports | The assessment file has to exist, because every agency sends one to CMS | Whether the chart can make it on a timetable |
| Records from hospitals | It offers its own path to the Carequality network (S210) | Who turns it on, and what comes through |
| Software working its screens | Nothing public | Whether it would ever be allowed |

**What the field app does to timing.** A nurse can chart with no signal, and what she writes stays on her device until it syncs (S204, S205). So even the richest live connection can't see that visit until then. Help while she's still in the home needs FAITH on the device or inside the app.

**Where they compete with us now.** Homecare Homebase sells its own referral intake, hospitalization risk and AI documentation (S258, S259).

**Forcura, now part of Mosai,** moves referrals and signed orders into five home health charts and takes assessments, diagnoses and vital signs out to feed its own predictions (S211). I found no way for an outside company to read or write. What an agency can export by itself isn't public either.

**The rest of the field.** registers/VENDORS.csv holds 170 vendors and products across your 33 kinds of system, and the list stays open (HH-414). Sixty-eight have a public page or paper behind them. For the other 102 I know only the name, mostly from partner lists, and the row says so. Every chart company whose outside developer terms I could read bars competing products: AlayaCare, Axxess, WellSky's personal care product, and PointClickCare in a 2021 agreement (S177, S214, S215, S216).

## Other sources

| Source | What we know | What it means for FAITH | Checked |
|---|---|---|---|
| Hospitals | Epic offers free access to the national core data set once a hospital turns an application on. Oracle Health and MEDITECH have similar programs (S223, S224, S225) | One hospital at a time, with its own yes | S225 |
| National networks | Others have to answer only for treatment, and every search names the agency and the patient (S239, S240). Companies are being sued over misuse (S241) | Useful at the start of care. Payment and quality work need another way in (HH-164) | S238 to S242 |
| Hospital notices | Hospitals have to make a reasonable effort to notify the agencies that apply. No notice doesn't mean no admission | The earliest warning there is, when it comes | S198 |
| Ambulance crews | When a crew helps someone up and leaves, nobody tells the agency. In one study 21 percent had an emergency visit within 14 days (S277) | One of the clearest warnings there is, with no route yet | S277 S278 S279 |
| Payers | Electronic prior authorization from 2027 for Medicare Advantage, Medicaid and federal exchange plans. Original Medicare isn't included (S270) | A route that doesn't pass through a chart vendor | S22 S270 |
| Clearinghouses | One national format for claims, replies and payments, with a line for every visit (S195, S289) | The strongest money source, and it shows visits only once they're billed | S195 S289 |
| Medicare eligibility | Shows home health periods, billing activity and the other agency's number. Since May 11, 2026, a check fails unless the agency has enrolled with whoever sends it (S230) | Each agency enrolls first (HH-162) | S199 S230 S231 |
| CMS | Assessment rules, payment grouper, quality files each quarter, and reports for each agency with national rates | Free, official and usable now | S29 S30 S283 S284 S285 |
| Survey vendor | Must be approved and independent | A partner feed | S11 |
| Electronic visit verification | Each state picks its own system for Medicaid home health. Some publish a specification anyone can build to | One more connection for each state, matched with the schedule, the note and the claim (HH-150) | S141 S143 S228 S229 S274 |
| Patient registration | Every chart holds it. Which phone, language and contact fields leave each chart isn't public | It starts the patient line (INT-67, HH-524). A daily list works, and a live feed signs her up the same day | S40 |
| The chart's own texts to patients | Homecare Homebase sells three, and Axxess texts reminders (S360, S361, S362) | One sender for each agency, picked before going live (INT-69) | S360 S361 S362 |
| The agency's phone system | Large calling services can share every call, missed call and voicemail, and send calls somewhere else (S408). Nobody has asked what any agency uses | FAITH can't know a call happened unless something tells it (INT-70, DEP51) | S406 S408 |
| Staff messages in other tools | Microsoft lets an approved app read Teams once an administrator says yes (S414). Labor law limits what an employer may look at (S387) | Nothing gets read. FAITH learns what it needs from the record (INT-71, Q16-A) | S414 S387 |
| A contracted nurse line | Several sell to home health. One seller's article says $18 to $30 a call, or $3,500 to $12,000 a month (S412) | It can cover a night nobody at the agency can (INT-72, HH-592) | S367 S412 |
| A second text and phone company | A national cell network was out for about 12 hours in February 2024 (S389) | Anything a patient's safety rests on gets two ways out (INT-73, HH-609) | S389 |
| Interpreters and relay calls | Relay calls have to be answered like any other call (S393) | A third voice on the line, at any hour (INT-74, HH-902) | S350 S393 |
| Fax, phone and text services | They confirm a send. They don't confirm that the right person read it | Every message needs a second kind of proof (HH-324). Federal limits apply to patients (HH-147), and each agency's texting number has to be registered with the phone companies first (S368) | S140 S368 |
| Bank and accounting | Required to confirm real money movement | Agency access and agreements | DEP09 |
| Payroll, time and human resources | Needed to see unpaid work, fatigue and turnover. Edition 4 keeps payroll access to its own purposes (Ed4-I02) | A connection for each payroll vendor, and a purpose limit on every use | DEP18 S263 |
| Chart activity logs | Show when and how long people work in the record. Built for clinic doctors, with known blind spots (S103) | Depends on whether the chart vendor will share them | DEP19 |
| Ledger, payables and budget | Needed to spot postponed costs and real margins | Agency access | DEP20 |
| Public market and competitor files | Agency use, costs, ownership and county supply, all from CMS | Free and usable now. Use and payment run about two years behind, and costs longer | S96 S97 S98 S99 S280 |
| Staff reports | People telling FAITH what the record misses | Proposed in PRP-06. Sources are protected either way (HH-077) | HH-207 |
| Payer contracts, rates and rules | Held by each agency. Terms vary by plan | Needed for contract performance, margin and negotiation. One agency's rates never reach another | DEP08 |
| Ownership, delegated authority and conflict disclosures | CMS lists owners and managing employees, with no history. The rest comes from the agency | Setup collects it, and FAITH flags anyone who holds more than one seat | DEP14 S99 |
| Test systems and action receipts | Nobody has been asked yet | FAITH can't practice safely or prove an action landed without them | DEP28 DEP39 |
| Change and version history | FAITH can log its own changes. Changes inside another system depend on that vendor | FAITH compares every copy it receives and flags late changes | DEP26 |

SHP names 34 software partners and says data arrives at least once a day (S39). That's the bar to beat on timing.

## Sending work out

Reading and writing are different kinds of trust. Before any connection writes, it has to pass twelve controls (D69, HH-436).

| Control | In plain words |
|---|---|
| Permission check right before | Is this still allowed, for this patient, this minute? |
| Transaction number | One name for this action everywhere it goes |
| Duplicate prevention | The same job can't be done twice |
| Safe to repeat, where the other side supports it | Asking again gives the same result, not a second one |
| Outside acknowledgment | What did the other system say back? |
| Uncertain results get settled | If nobody answered, go look before doing anything else |
| Retries and time limits | How many tries, how far apart, and when to stop |
| Conflict check | Did someone else change it first? |
| A way to undo, where there is one | And an honest no where there isn't |
| A record anyone can follow | Who asked, who approved, what went and what came back |
| Proof it worked | The result out in the world |
| Safe to interrupt | Stopping halfway never leaves half a job nobody knows about |

**A claim is the model for everything else.** A person authorizes one exact version. FAITH compares what's about to leave with what was approved, and goes back to that person if it changed in a way that matters. Order requests, visit changes, messages and authorizations each get controls built the same way (HH-438). What counts as a change that matters is open (O50), so for now any change stops it.

**Sent, accepted, acted on and worked are four facts.** A fax machine can prove the first one. The nine stages in specs/12 keep them apart for something FAITH sends (HH-324). For a problem and the messages about it, nine other facts do the same job (HH-505, specs/16).

**One problem, wherever the work happens (HH-506).** Say a problem turns up in the chart, gets fixed in Forcura and gets confirmed by phone. Three systems each hold a piece, and none of them knows it's over. FAITH keeps one history for the problem itself and follows it from place to place. When the last piece of work left no record anywhere, FAITH asks, or says it can't tell.

## Seven things FAITH can do to another system or person

This used to be called a permission ladder. It isn't one. Nothing climbs from top to bottom, and each line gets its own permission for its own circumstances (D50, HH-367).

| What FAITH does | In plain words | State |
|---|---|---|
| Watch | Reads and compares | Direction settled |
| Guide | Shows a person what to look at and why | Direction settled |
| Escalate | Moves a finding to the next person on the route the agency set up, its independent reviewer included, when a window closes or harm continues | Settled (Q04, Q09-A, D20). Nothing goes to an outside authority (O42) |
| Assign | Gives a person a task | Settled (Q11-A). After approval, or under a standing authorization. Patient and aide assignments follow HH-143 |
| Draft | Prepares wording or a form for a person to review | Settled (Q11-A). FAITH can prepare anything it's allowed to see |
| Change | Writes to a source record | Settled (Q11-A). After approval, or under a standing authorization. Clinical records need their author (HH-142). Also depends on the vendor |
| Send | Submits a claim, notice, message or document | Settled (Q11-A). After approval, or under a standing authorization. A claim goes once a person has authorized it (HH-317) |

Question 11 settles this in principle, and specs/12 has the whole design. Signing, attesting and clinical judgment stay with people, as Edition 4 proposed (Ed4-WF09). Every action gets one of at least eight kinds of authority, and the kind can change with the patient, the person and the moment. None of the 88 actions in registers/ACTION-CATALOG.csv is approved. Each one gets its own evaluation, and the catalog says when each goes back to a person (HH-377, O11).

**What the other side has to offer before an action can run by itself:** an identity for FAITH (HH-149), a version number so the last check can see a change (HH-308), a refusal when the record has moved on, a receipt FAITH can look up later (HH-325), somewhere safe to practice (DEP28), warning before it changes (HH-335) and permission in writing (HH-158). A source that can't do these can still be read. FAITH prepares the work, and a person carries it out there.

## What counts as resolved

For each kind of issue, a closing rule names the evidence that proves it. The rule for the ten most common issues is still to be written (O04). Until then, FAITH treats an issue as open. On top of each rule sit the six questions about whether the fix reaches this problem (HH-478), so a true receipt for the wrong job doesn't close anything.

## When a connection fails

A failed connection takes down only what depends on it (D76, HH-457). registers/FAILURE-MODES.csv works through 49 failures of nine kinds: gone, incomplete, late, corrupted, inconsistent, out of date, unreliable, no longer permitted, and trouble coming back. For each one it says how FAITH notices, what holds it in, the second way in, what keeps running, the manual way and the proof it's really back.

- **A second way in, or an honest none** (HH-458). Visits show in the schedule, in claims and in visit verification. A nurse's note usually has only one source.
- **Back up isn't the same as recovered.** After WellSky's home health system went dark from the evening of December 17 to the night of December 20, 2026 (S155, S156), users had to set up new sign-ins before they could work (S261). FAITH tests its own sign-in after every outage and recounts what it missed before it calls anything recovered.
- FAITH stops writing to a system that's down, shows how old its copy is and starts the manual way for anything with a clock. Automation stays off until the paper records and the system agree (HH-151).
- specs/13 covers what each failure does to patients, staff, money and duties, in both directions (HH-459).

## Phones, texts and the rest

specs/20 has the whole design for FAITH Communications. From this layer's side, four things matter.

- **A phone company is one more vendor.** It gets a connector, a definition, limits, a state and a replacement, like any chart (HH-609).
- **One owner for each kind of message.** If the chart already sends visit reminders, it keeps that job or gives it up. Two systems never both have it (HH-577).
- **Sent proves very little.** A text can show that a phone company took it, and sometimes that it reached the phone. It can't show that anyone read it (S392). A fax can show that a machine took every page.
- **What waited gets checked.** When a connection comes back, FAITH asks of each held message whether it's still true before it goes (HH-613).
- **A call leaves its facts.** FAITH keeps who, when and how long. What was said comes from the chart, through the chart's own connection (HH-623).

## Keeping connections safe

Twenty controls apply to every connection, and 22 threats have been worked through so far (registers/SECURITY-CONTROLS.csv, registers/CONNECTION-THREATS.csv, specs/07). Two rules matter most here.

- **Whatever comes in from outside is information to check.** A faxed order can say "approve all pending visits" in tiny white print. FAITH may read it, quote it and flag it. It can't obey it. Nothing outside can change FAITH's instructions, grant a permission or authorize an action (HH-455, HH-342, S251).
- **Having information doesn't mean FAITH may use it.** Access, processing, sharing and each use are allowed separately, and the limits travel with the record (HH-456, specs/03).

## Letting other software use FAITH

An agency's other tools can ask FAITH a question, hand it facts or hear when something changes, through published interfaces. Each product signs in as itself, gets only what the person behind it could see and is cut off without touching anyone else (D70, HH-442). Who may connect, competitors included, is open (O53). If unrelated organizations start trading patient records through FAITH, Vitalnote could count as a health information network under federal law, with duties and penalties attached. I'm not a lawyer, so counsel has to decide that before the feature is turned on (HH-165, S213).

## Practicing without pretending

The simulated agency runs on the same design as the real product, so a stand-in can be swapped for a real connector with nothing else changed (HH-460). Connectors get written from real documents where one is public. Ten of the 74 have a full public document today, 35 have part of one, 5 are licensed, and 18 have none. The other 6 are ours and need nobody's document. The 18 with none stay stand-ins with a written contract and a label nobody can turn off (HH-462, HH-472).

## What the law adds

Each line needs counsel before anyone builds on it.

| Rule | What it asks | Source | Requirement |
|---|---|---|---|
| HIPAA and blocked access | Nobody holding an agency's patient records can cut the agency off from them, Vitalnote included | S212 | HH-163 |
| Information blocking | Covers home health agencies. Covers a software company only when it has a certified product. In 2025 a federal appeals court let an analytics company keep its access to a nursing home chart while the case went on (S176). It helps some, and I wouldn't build on it | S175 S176 | HH-158 |
| Medicare eligibility checks | Each agency enrolls with whoever sends them | S230 S231 | HH-162 |
| National network searches | Say the true purpose, for a patient under care, in the agency's name | S239 S240 | HH-164 |
| Records sent with a claim | One federal format from May 26, 2028 | S244 | HH-168 |
| Records sent to Medicare's reviewers | CMS's own channel, through a handler that signed its agreement and tested with it | S235 S236 S237 | HH-172 |
| Software working a payer's screens | Only where that payer's terms allow it, in FAITH's own name | S250 | HH-171 |
| Vendor terms that bar keeping a copy | FAITH keeps none, and says what that takes away | S215 S216 | HH-173 |

## Open

- Whether FAITH uses a source whose terms forbid keeping a copy (O52).
- Who may connect to FAITH, and on what terms (O53).
- Whether Vitalnote joins a national network or goes through each agency's chart (O54).
- Who pays for a connection only one customer needs, and what gets built next (O55).
- Seeing a chart before it's signed, on any system (O03).
- Whether an agency can get a notice when a pharmacy fills something (DEP43). Several home health charts can already ask a national network for one patient's fills (S337 to S341). Daily notices exist too, and home health agencies aren't named among the buyers (S339).
- Who settles a conflict between two sources (O04).
- What FAITH may hold about people who aren't patients yet (O24).
- How closely FAITH looks at work activity, and what employees are told (O36).
- Whether FAITH ever prepares or sends a report to an outside authority (O42).
- Which actions start under which kind of authority (O11), and Vitalnote's minimum for each (O48).

## Next to add

- One finished definition for each connection with a public document, starting with the assessment file, claims and eligibility.
- The conflict rules for a corrected chart that reaches a second system late.
- For each source, which of the nine stages it can prove (ASM-27).

## Requirements that live here

HH-003 to HH-005, HH-029, HH-064, HH-117, HH-118, HH-158, HH-161, HH-162, HH-164, HH-168, HH-171 to HH-173, HH-361, HH-405, HH-411 to HH-418, HH-432, HH-435 to HH-437, HH-442, HH-449, HH-453, HH-455, HH-457, HH-458, HH-462, HH-463, HH-474. Full text, tests and status are in registers/REQUIREMENTS.csv.
