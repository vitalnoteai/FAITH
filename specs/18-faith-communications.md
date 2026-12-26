# 18. FAITH Communications

Living draft, checkpoint 0019. Covers F01 to F12, because everything in an agency passes through somebody telling somebody. It comes from your answer to Question 15, and your answer to Question 16 put the clinical record back at the center of it. The name is for now, as you said. The patient line (specs/17) is one part of this. What happens when nobody answers is specs/19, and how it's built is specs/20.

## Settled

- FAITH Communications is one system that connects the whole organization, inside and out (D97, HH-539).
- Registration sets up each patient, signing up takes one step, and she never has to know how the agency is organized (D98, HH-542 to HH-547).
- A visit is fully confirmed when the patient or her representative, the clinician and the governing schedule all agree, and every yes belongs to one version of the visit (D99, HH-551, HH-552).
- Administration sees every visit, who's confirmed, what's at risk and whether tomorrow is ready (D100, HH-557 to HH-566).
- Every employee gets a place to talk, ask and hand off that fits the real job (D101, HH-567 to HH-572).
- The same design reaches everyone outside, on the connection layer from Question 13 (D102, HH-573 to HH-577).
- FAITH understands what a message means, splits it into jobs and checks every message for danger first (D103, HH-578 to HH-583).
- FAITH learns what was said, and what's going on with a patient, from the clinical record and the other records it's connected to. It doesn't listen to conversations between people (Q16-A, HH-623).
- Every part of this says which record it reads and which gap it closes (D113, HH-624).
- Every message can be followed through eleven stages, and none of them proves the next (D107, HH-595 to HH-598).
- Live Reimbursement Gap Detection runs through all of it, with care and rights first (D109, specs/11).
- None of the actions here is approved. You kept each one for its own decision (D112, HH-621).

## What it's like

The closest thing you already know is dispatch. A call comes in, somebody owns it, and the crew says en route, on scene, transporting and clear. Keying up the radio doesn't finish the run. The run is over when the patient has been handed to someone who can take care of her.

FAITH Communications runs the whole agency that way. A nurse saying "I'll check on that" is a call that's been taken. FAITH writes down who has it, watches the clock, reads the record to see when it's done, and looks again next week to see whether it stayed fixed. A lot goes wrong after the message lands. Somebody said it, somebody heard it, and nobody had it.

```mermaid
flowchart TD
  subgraph IN[Anyone, any way]
    P[Patients and families]
    S[Staff]
    O[Doctors, hospitals, pharmacies,<br/>suppliers, payers]
  end
  CR[(The clinical record<br/>and the other records FAITH reads)]
  IN --> D{Could this be<br/>an emergency?}
  D -->|Yes| E[Approved words, a call to her<br/>and a clinician, all at once<br/>specs/19]
  D -->|Every message| U[What it means,<br/>read against her record]
  CR --> U
  U --> K[Promises<br/>who has it, by when, what done looks like]
  K --> H[The right person, the right way,<br/>at a time they can take it]
  H --> W[The work gets done,<br/>and it's written in the record]
  W --> CR
  CR --> V[FAITH reads the record:<br/>is it there, and did it last?]
  V -->|Missing, came back,<br/>or news undid it| K
  K <--> T[Twins, matrix and money path]
```

## Where FAITH learns things

The chart is where an agency keeps what's true about a patient, and it's where FAITH learns it. You said so after I asked Question 16, and it governs this whole spec (Q16-A, D113). I'd asked what FAITH should do with people's words when they talk on its lines. Your answer was that it uses the clinical record.

| What happens | How FAITH learns what was said |
|---|---|
| A text, an email, a fax or a portal message comes to the agency | It was sent to the agency, so FAITH reads it (D103) |
| Somebody leaves a voicemail, or talks to the automated line | The same. It was left for the agency |
| Two people talk on a call through FAITH's number | FAITH keeps that it happened: who, when and how long. What was said comes from the note in the chart |
| A visit, or a word in the hallway | From the note, the order or the schedule change it led to |
| A clinician is carrying too much | From the schedule, the visits, the miles and the hour her notes get signed |

**The Friday call.** Made up. Dana calls Mary at 4:50 about a visit time, and Mary says she's been dizzy since a new pill. It assumes the agency's chart can ask the pharmacy network about fills (DEP43). Nothing listens to the call.

| When | What FAITH has | Where it came from |
|---|---|---|
| Thursday | A prescription filled Wednesday that isn't on her medicine list | The pharmacy network, a day behind, set beside the chart (CAP-73) |
| Thursday | A medicine question open, with Dana's name on it | The mismatch (specs/16) |
| Friday 4:56 | A six-minute call between Dana and Mary | The phone log |
| Friday 5:02 | "Dizzy since starting the new pill. Will call the doctor." | Dana's note in the chart, in her words |
| Friday 5:03 | Dizzy, a new pill, a fall risk, and no doctor told yet | The note, set beside the rest of her record |

FAITH knew about the pill a day before the call, from the record. The note told it about the dizziness. Dana wrote that note because a contact with a patient gets one. Federal rules define a clinical note as a written, timed and dated notation of a contact with a patient (S448, HH-911).

**When the note isn't there** (PRP-28, HH-231). Say Dana's next call came in and she never wrote it. By the end of her shift FAITH has a call with a patient and nothing in the chart to go with it. That's a gap, and finding gaps is what FAITH does. It asks Dana once: "You and Mary talked for six minutes at 4:50. Nothing's in her chart yet." The medicine question from Thursday is open either way, so Mary isn't waiting on that reminder.

**What this takes off the table.** No recording, no transcript, no consent script at the start of every call and no doubled phone bill. FAITH doesn't read staff talk to find out who's worn down either. Eight visits a day for three weeks is on the schedule.

**Where it could fail.** A chart holds what somebody wrote. In one small study of recorded home health visits, half the problems people talked about weren't in the chart (S441). FAITH handles that the way it handles everything else. It sets the record beside what's around it, and treats what should be there and isn't as a gap (HH-429, RSK-94).

## What passes between people in a day

FAITH covers every way people in an agency pass something along (HH-540). registers/COMMUNICATIONS.csv lists 112 so far in 17 areas. You named 57 of them, and 55 turned up while I worked through a day at an agency. Each one says who it's between, what starts it, how fast it has to move, the best way to send it, whether it's fit for an ordinary text, what proves it worked and what silence costs. The list stays open (HH-622).

| Area | How many | For example |
|---|---|---|
| Everyday patient matters | 15 | Visits, supplies, refills, teaching, complaints, a storm |
| When a patient isn't okay | 8 | Chest pain, a fall, a new medicine, nobody at the door |
| Caregivers and families | 5 | News from a daughter, or a caregiver who can't come |
| Visits and the schedule | 9 | Call-outs, running late, three disciplines on one day |
| The clinical team | 9 | Handoffs, what the aide saw, a second look at a wound |
| Doctors and other practitioners | 8 | Changes in condition, orders, signatures, who's covering |
| Hospitals and other facilities | 6 | Referrals, missing records, admissions, coming home |
| Pharmacies and labs | 5 | Was it filled, stop the old one, the result that never came |
| Supplies and equipment | 4 | Orders, wrong deliveries, oxygen, recalls |
| Referral sources and the community | 5 | Yes or no to a referral, food, rides, heat |
| Payers | 7 | Coverage, approvals running out, records, denials |
| Claims and money | 5 | What's holding up a claim, a bill she doesn't understand |
| Staff | 7 | Assignments, pay, injuries, something wrong at work |
| The whole agency | 7 | Rules that changed, a morning huddle, a tornado |
| Government and the public | 4 | A surveyor at the desk, reports the law wants |
| After hours | 4 | Overnight messages, swaps, nobody covering |
| FAITH and the systems around it | 4 | FAITH is down, or it told someone something wrong |

## One message, all the way through

This is your example. It's made up from here on. Mary has a wound visit with Dana tomorrow and therapy with Sam on Thursday. FAITH sends the evening reminder, and she writes back at 7:42 p.m.:

> Yes, the nurse can come tomorrow, but I need therapy moved to Friday. I'm almost out of wound supplies, and my new medicine has been making me dizzy.

Four things are in there. Hand them to four departments separately and each one might get done, and nobody would notice that they touch each other.

| Piece | By itself | What it does to the others |
|---|---|---|
| The nurse can come | A yes to tomorrow's visit, version 3. Dana accepted it this morning and the chart matches, so it's fully confirmed | Tomorrow is somebody's chance to look into the dizziness and the wound |
| Therapy to Friday | A request. The order is for two visits this week, and Friday keeps both | Sam shouldn't stand up a dizzy patient without knowing about it |
| Almost out of supplies | An order to place, once somebody approves it | Tomorrow's dressing change needs some, and a delivery takes two days. Dana has to bring one |
| New medicine, dizzy | A change in how she is, and a medicine nobody at the agency knew about | A fall could be next. The plan, tomorrow's visit and Friday's session may all change |

| When | What happens |
|---|---|
| 7:42 | It lands. In seconds FAITH checks it for danger. Dizzy with a new medicine goes to a nurse tonight. Whether dizzy belongs on the emergency list is a question for clinicians (O63) |
| 7:43 | Luis is on call. He gets her words, her medicine list, her last blood pressure and one more fact: no new medicine is on file. He says "calling her now" |
| 7:43 | Mary hears back: "Got it. Dana's still coming tomorrow. We'll text you Friday times for therapy. We're checking on your supplies. We've asked a nurse to call you about the dizziness. If it feels like an emergency, call 911 now. Don't wait for us." |
| 7:51 | Luis talks with her. What he asks and what he tells her is his to decide, on his license. He calls the covering doctor |
| 8:10 | Luis has charted the call and put the new medicine on her list. FAITH reads that from the chart. Dana's visit now says what to check and what to bring, and Sam will see it before Friday |
| 8:12 | Mary gets two times on Friday and picks one. Sam's day fits it, the week still has two visits, and the chart takes it |
| Next day, noon | The supplies ship. Dana used the dressing she brought |
| Friday | The box is there. Therapy happened |
| The next Tuesday | FAITH looks again. Is she still dizzy? Is the list the same in every system? Did the order Luis took get signed? Only then does it close, one piece at a time |

She wrote one text. Nobody asked her to call another number, and nobody told her twice. A single conversation can reach several departments, other patients, the money and tomorrow's plan, and FAITH follows it into each one (HH-579).

## The patient's side

**Eight things about reaching her** go on file at registration (HH-542): her number, who she is, who may speak for her, what she's allowed, her language, what makes it usable for her, how she likes to be reached, and any limits. Each one says where it came from and when somebody checked. What's missing goes to intake by name.

**One step, and no app** (HH-543). The sign-up in specs/17 already works that way. Anything private opens through a secure link with a quick check of who's there.

**One number she knows** (HH-544). Calls and texts come from it and go to it. At some phone companies an agency can text from the office number it already has (S406). It's worth having the name show up too, because about eight in ten adults don't usually answer a number they don't know (S390).

**Clinicians call from FAITH as well as text** (HH-545). Showing the agency's number instead of the nurse's own is allowed unless it's done to deceive (S386).

**She never picks a department** (HH-546). She says it, and FAITH works out where it goes. When she asks for a person she gets one.

**A call can stand in for a text, and a person for a machine.** More than half of people 75 and older have disabling hearing loss (S394). Calls that come through a relay service get taken like any other call (HH-902).

## Every visit

**When a clinician sets her schedule,** FAITH can settle it with each patient the way that patient agreed to (HH-548). She can say yes, ask for a change, say what doesn't work, ask for a call or bring up something nobody asked about (HH-549). Every visit keeps its own record of all of it, and the record is always current (HH-550).

**Fully confirmed takes three yeses** (HH-551): the patient or someone allowed to speak for her, the clinician, and whichever schedule governs. FAITH keeps six facts on each yes: who gave it, to what, when, how, to which version of the visit, and whether anything has changed since (HH-552).

**A yes somebody already has counts.** If Dana set Thursday while she was in the living room, she taps once. FAITH carries it everywhere it's allowed to write, and says who has to put it in the places it can't (HH-555).

**A yes belongs to one version of the visit.** Think of a consent form. A yes to one procedure doesn't cover another. Which changes need a new yes is my proposal (PRP-25, HH-228):

| What changed | Does her yes still count? | Who has it next |
|---|---|---|
| A new time inside the window she agreed to | Her yes still counts | Nobody |
| A new time outside that window | Ask again | System inside approved limits |
| A different day | Ask again, and check the order first | Clinical manager when the order doesn't fit |
| A different clinician | Tell her who before anyone comes. Ask again if she'd asked for someone | Clinical manager |
| A different discipline | It's another visit. The old yes doesn't carry over | Scheduler |
| A different address | Ask again, and find out why | Clinical manager |
| What the visit is for changed | Her yes to the time still counts. She needs to know what's different | Nobody |
| The order behind it changed | Hold it until someone has read the new order | Clinical manager |
| Another visit that day moved next to it | Her yes still counts, unless they collide | Scheduler if they clash |
| Something changed about her | Her yes to the time counts. Whether that's soon enough is a new question | Her clinician |

**A visit that isn't a plain yes has 20 different answers so far** (HH-556, registers/VISIT-STATES.csv). Lumping them together as "patient not home" is how a stroke gets charted as a scheduling problem. Each one in the register says what it means for her care, the day, the rules and the money.

| Answer | What it means | What FAITH does | Who has it next |
|---|---|---|---|
| Fully confirmed | The patient or her representative, the clinician and the schedule all show the same visit | Leaves everyone alone, and watches for changes | Nobody |
| Asked, no answer yet | She's been asked, and there's still time | Waits the time this patient usually takes, then tries another way | Nobody, until the time she needs runs short |
| She said yes, and the clinician hasn't | Two of three | Asks the clinician, then the scheduler | Clinician, then scheduler |
| Everyone agrees, and the chart doesn't show it | The yeses are real and the schedule is behind | Writes it where that's allowed, or hands the scheduler one tap | Scheduler |
| No response | She got it and didn't answer | Tries another way, then her helper, then a person. Goes sooner for someone who lives alone or just came home | Scheduler, or the clinical manager when she's at risk |
| Failed delivery | It never got to her, so she hasn't been asked | Sends it another way, and checks the number | Scheduler |
| Refusal | She doesn't want this care | Never files it as a schedule change. Gets her clinician to call that day | Her clinician |
| Cancellation | This one visit is off, at her request | Works out four things: what care is owed, whether it can move, what it does to payment, who can use the time | Scheduler, or the clinical manager when it can't move |
| Rescheduling | She wants the visit at another time | Offers times that pass every test | System inside approved limits, or the scheduler |
| Nobody can reach her | Every way has been tried, and nobody has heard her voice | Checks for a hospital stay, calls whoever she named, finds out who has a key, and gets a person to decide about sending someone | Clinical manager |
| In the hospital | She's an inpatient, or in the emergency room | Stops every message to her, tells everyone who was coming, and watches for the day she goes home | Clinical manager |
| Somewhere else for now | She's at her daughter's, in rehab or out of town | Asks where and for how long, then hands it to a person | Clinical manager |
| Somebody else answered | A yes came back, and it may not be hers | Doesn't repeat anything back. A person calls | Her clinician, or privacy |
| She can't decide for herself today | Confused, very sick, or someone else holds that right | Goes to her representative, and tells her clinician if it's new | Her clinician |
| The agency can't cover it | A call-out, no one with the skill, or the day ran out | Looks for cover while there's still time to drive, then tells her before the time passes | Scheduler, then clinical manager |
| Clinician came, nobody answered the door | The visit was confirmed, and she didn't come to the door | Calls her, her helpers and whoever has the key, while the clinician looks and listens | Clinical manager, right now |
| It isn't safe to go | Weather, a weapon, an animal, a threat, or something contagious | Tells the next person going there, and finds another way to reach her | Clinical manager |
| The order changed or ended | The visit on the schedule isn't the one that's ordered now | Holds it, and asks the nurse who took the order | Clinical manager |
| The payer hasn't approved it | The care is ordered and nobody has agreed to pay | Tells the authorization lead with the days left. The care question goes to the clinical manager, with no dollars beside it | Authorization lead and clinical manager |
| She died | Nobody should ever text this number about a visit again | Stops everything the same minute, and a person calls the family | Clinical manager |

**Five facts that never stand in for each other** (HH-564):

| Fact | What it means | How FAITH knows |
|---|---|---|
| Confirmed | Three sides agreed that it will happen | The three yeses |
| Completed | A clinician was with the patient and gave care | Visit times, the patient, and location where it's allowed |
| Documented | The clinician wrote it, and it says what was done | A signed note that's in the chart |
| Verified | Something apart from the note agrees that it happened | Visit verification, the patient, the supplies used, or the schedule |
| Billable | Needed, ordered, covered, done, written and signed | The plan and orders signed before the claim goes (S374), and coverage in force |

**When ordered care gets missed,** Medicare's guidance says to try every way to reschedule, and if that fails, to tell the practitioner, write down what the miss could do to her and explain it to her. A frequency doesn't get lowered because staff are short (HH-196, S372).

**Three people on one day** (HH-554). Nursing, physical therapy and occupational therapy each keep their own yes. She gets one message and gives three answers, and FAITH looks for two people on the doorstep at once before she has to point it out.

## When a clinician's day falls apart

Dana calls out at 6:10 a.m. with seven visits. Today somebody opens a spreadsheet and starts dialing. Here's what FAITH does by 6:15 (HH-553, CAP-84):

1. It puts the seven in order by what each patient loses by waiting. Mary's wound has to be done by noon. Mr. Ellis has an IV due at 11.
2. For each one it finds who's licensed, trained for it, close, rested and inside their hours.
3. It shows whole plans side by side, with what each costs patients, staff and overtime.
4. **The clinical manager picks.** Assigning people is hers (HH-143).
5. It tells each patient who's coming and when, and asks again only where the old yes stopped counting.
6. Dana's open conversations go to someone by name, so nobody texts into silence.

Full-time home health nurses whose number of visits swung the most from day to day were 50 percent more likely to quit in one large study (S398). Keeping the schedule steady is a retention plan too, and that study can't prove one causes the other.

## What a Patient Care Manager sees

She opens FAITH and sees every patient for today, tomorrow or whatever dates she picks, once each (HH-558). In one look she knows who's confirmed, which clinicians are, who isn't, who asked for a change, which messages failed, which visits are at risk and what still needs somebody (HH-559). She can slice it by employee, discipline, branch, territory, date, status, urgency or anything else, and a count tells her if the filter is hiding something urgent (HH-560).

**Twelve things on every visit** (HH-561). For Mary's:

| | |
|---|---|
| The appointment | Wed 10 to 12, wound care, version 3 |
| The clinician | Dana, accepted 8:05 this morning |
| Her answer | Yes |
| Who gave it | Mary |
| How | Text |
| When | 7:42 p.m. |
| Does the chart agree? | Yes, read back at 7:44 |
| Last contact | 7:51 p.m., Luis, by phone. His note says dizziness |
| What doesn't match | A medicine she's taking that wasn't on the list |
| What's next | Check what Luis wrote, and bring a dressing |
| Who has it | Dana |
| How long is left | 14 hours |

**She can open it** and see the whole story in order, with the source behind each fact (HH-562). A complaint about the nurse, a safety report or a protected record stays closed to people who shouldn't see it, and the page says something is held back and who to ask.

**"Are we ready for tomorrow?"** (HH-565). Made up, for one branch at 5 p.m.:

| Part | The answer |
|---|---|
| **In short** | **Not ready. 41 of 44 visits are settled, and 3 need you** |
| What FAITH can't see | Dana's tablet hasn't checked in since 2:10 |
| Schedule | 44 visits, read from the chart at 4:55 |
| Confirmations | 41 have all three yeses |
| Staffing | 9 clinicians on. Nobody has Mr. Ellis |
| Clinical priorities | Two can't slip: Mr. Ellis's IV by 11, and Mary's wound |
| Authorizations | Mr. Boone's ends at midnight. The request went in Tuesday and nobody's answered |
| Open conversations | Two patients are waiting on an answer. Each has a name beside it |
| Travel | Every route works. Sam has 6 minutes to spare after Mary |
| Room to spare | Three nurse hours after 2 p.m., none before noon |
| Money at stake | One visit that may not be paid, and one week that comes up short if Mr. Ellis is missed. Dollars show only to people who may see them |
| What to do | Ask Luis about Mr. Ellis: he's 12 minutes away, signed off on IVs, and would run 40 minutes over. Move Mary's therapy an hour. Call the payer in the morning about Mr. Boone, and decide whether the visit goes ahead |

The next night FAITH scores what it said against what happened (WM-131). If nobody grades it, it's only a confident guess.

**It finishes what it's allowed to finish first** (HH-566). Nothing outside FAITH is approved yet, so for now the work comes ready to go and a person taps.

**On following through** (HH-563). Leaders can see what was promised, what was done and what got in the way. The person sees it before the boss does and can answer it (D20). A dead phone and a bad habit can't be allowed to look the same. What leaders may use it for is still open (O12, O25, O36).

## Inside the agency

Your fourteen kinds are all here (HH-567): one to one, departments, patient teams, branches, assignments, directives, scheduling, handoffs, on call, announcements, policy changes, education, compliance and emergencies. An administrator can reach one person, a discipline, a branch, several departments or everybody (HH-569).

**Talk that turns into work** (HH-571). Two nurses figure out why the dressing on Mr. Boone's heel won't stay on, and one of them says she'll call the supplier. FAITH puts her name and a time on that and keeps it tied to Mr. Boone. It closes when the new dressing is on him and holding. A year from now, anyone who's allowed to look can see why it changed.

**It has to be quicker than a group text.** Across 30 studies, health workers used their own phones for work where the official way fell short. Care got faster and more personal. It also cost them money and evenings, put patients' information on personal phones and kept news out of the record (S424). If FAITH takes one more tap, the group text wins.

**Every role opens to its own work** (HH-568). There's a first draft for 27 roles in registers/WORKSPACES.csv. Five of them:

| Role | Opens to | What may interrupt them | What they don't see |
|---|---|---|---|
| Registered nurse in the field | Today's patients in order, who's confirmed, and anything one of them wrote overnight | Danger to her own patient, or a change to her next stop. Everything waits while she drives (HH-906) | Dollars, complaints about her until she's asked for her side, and other nurses' patients |
| Home health aide | Today's patients, the assigned tasks, and one big button: something's wrong | Safety, theirs or the patient's | Anything in the chart past their tasks |
| Scheduler | Open visits, unconfirmed visits, call-outs and who's free | A call-out, or a clinician at a locked door | Why a patient needs the visit, past what it takes to cover it |
| Clinical manager (patient care manager) | The board: tomorrow, what needs her, and a count of the rest | Only what she alone can decide, in time to decide it | Dollars beside a care question (HH-025) |
| Biller | Claims that are ready, stuck or answered | A filing limit inside the week | A patient's private messages, unless one supports the claim |

**Messages that have to land** (HH-570). A leader changes how wound photos get taken and tells 140 people. FAITH answers your seven questions: who should have it, who does, who said so, who had questions, what it asked people to do, whether they did it, and whether anything changed. Two weeks later it might say 138 have it, 131 said it back and 96 are doing it, and the usual reason is that the photo won't load on older tablets. The 96 is the number that matters.

**Handing over** (HH-572). When a shift ends or somebody quits, every conversation and every promise gets a new name the same hour. The first person keeps it until the next one says yes. At nine hospitals, a standard way of handing off went with 23 percent fewer medical errors and took no longer (S380). Nobody has shown the same in home health.

**What FAITH stays out of.** Staff can talk to each other about pay, hours and working conditions without being watched. That's federal labor law (HH-904, S387). It doesn't read, sort or count that talk, and it doesn't listen to calls. What it needs to know about how staff are doing is in the schedule and the record (Q16-A).

**The road.** Nothing asks a clinician to read or answer while she's driving (HH-906). It waits until she's parked, or goes to someone who isn't.

## Outside the agency

Each responsibility gets followed for its whole life, from a referral or an order to a claim, a denial and what finally got paid (HH-574). There's one record for each partner, and six answers for every request: what was asked, who got it, what's still owed, what's been tried, when to follow up and what waiting costs (HH-575).

| Partner | What usually moves | How it usually gets lost |
|---|---|---|
| Doctors and other practitioners | Changes in condition, orders, signatures, certification | The fax goes to a pile. In one survey 47 percent of doctors spent under a minute on a plan before signing it, and 78.3 percent rarely or never called with a question (S391) |
| Hospitals | Referrals, records, admissions, coming home | 60 percent of home health clinicians in one state said the hospital sent too little to guide care (S437) |
| Pharmacies | Was it filled, stop the old one, tonight's dose | Nobody tells the pharmacy a medicine was stopped |
| Referral sources | Yes or no, start date, how she's doing | They hear nothing and send the next one elsewhere |
| Labs | Orders, pickups, results | A result that never comes, and nobody notices |
| Suppliers | Orders, shortages, wrong items | It shipped, to her old address |
| Equipment companies | Oxygen, beds, pumps, recalls | The number on the machine rings an office that closed at five |
| Payers | Coverage, approvals, records, denials, short payments | The approval runs out on a Sunday |
| Clearinghouses | Claims and replies | The file was accepted and the claim inside it wasn't |
| Community resources | Food, rides, heat, housing | She was referred, and nobody asked whether she got it |
| Other health care organizations | Moving in, moving out, sharing a patient | Two agencies, one patient, and neither knows |

**It runs on the connection layer you settled in Question 13** (HH-576). Moving an office from fax to its portal changes nothing above the connection.

**One owner for each kind of message** (HH-577). If the chart already sends visit reminders, either it keeps that job or FAITH takes it. Whoever has it is written down, and everyone else's version is off or watched, so she never hears twice or hears two different times.

**No favors for referrals.** What a doctor's office gets is what caring for shared patients takes, and it's the same whether or not they refer (HH-909, S436).

## Eleven stages

You asked for all eleven to be kept apart (HH-596). The proof for each is in registers/COMM-STAGES.csv.

| Stage | What proves it | What it doesn't prove |
|---|---|---|
| 1. Made | The words, who and when | That anyone will ever see it |
| 2. Sent | A receipt from the company that carries it, or a call that was placed | That it got there. A fax to a wrong number still says success |
| 3. Delivered | The phone company says so, a portal shows it, or someone there says it's in | That the person it's for has it. A daughter may have the phone |
| 4. Received | They opened it in FAITH or a portal, or it's their voice on the phone | That they took it in. An ordinary text can't even show this much (S392) |
| 5. Understood | They said it back in their own words, or what they did next fits it (S400, S439) | That they'll do it |
| 6. Acknowledged | A tap, a thumbs up, an ok | That they read it, agree or will act. In one study, opening an alert didn't make follow-up more likely (S293) |
| 7. Accepted | Their own words, with a time | That they've started |
| 8. Done | Evidence from the place the work happened | That it fixed anything |
| 9. Resolved | The closing rule for that kind of problem is met (O04) | That it'll stay gone |
| 10. Verified | Evidence from outside whoever did the work | That it lasted |
| 11. Still holding | A later look, on a date picked ahead of time | That the cause is gone. Handled and stopped are two counts (HH-520) |

Five side roads:

| | What it means | How FAITH finds out |
|---|---|---|
| Never arrived | It bounced, was blocked, or went to a phone that's off | The carrier's status and test messages to FAITH's own phones |
| Out of date | What it says stopped being true, or stopped mattering | It rechecks everything a message rested on when any of it changes |
| Two versions out at once | Two people, or two systems, told someone two different things | It compares what each person was last told with what's true now |
| Undone by news | A settled answer rested on something that isn't true anymore | It goes back over everything built on the old fact (HH-482) |
| Open again | It came back, or it was never fixed | It watches after it closes, for as long as that kind of problem usually takes to come back |

FAITH checks every connected system for the finished work before asking anyone about it (HH-597). If the supplier's portal shows it delivered, it comes off the nurse's list.

## What it does for the rest of FAITH

- **The twins.** Communication lives inside the twins that already exist, with one shared record of promises. You asked me to decide whether it needs a twin of its own, and my answer is no. The reasoning, and what would change my mind, is in specs/04 (HH-600).
- **The matrix.** For each responsibility it sets seven things side by side: expected, said, understood, agreed, written down, what happened and what came of it (HH-599).
- **Discovery.** Your five questions, from missed visits to burnout, are in specs/04 with what the outside evidence says about each and what would test it (HH-601).
- **Money.** What a canceled visit, a late signature or a wrong phone number does to payment is in specs/11 (HH-602 to HH-607).
- **Triage.** Everything said adds to what FAITH knows. Only what needs a person takes a person's attention (HH-583).

## What's already for sale

| Company | What its public pages say | What I didn't find there |
|---|---|---|
| Zingage | Answers an agency's phone around the clock, covers call-outs and writes the change to the schedule. Built for home care (S416) | Links to home health's largest charts. A review site said they were still coming (S417) |
| Flexbone | Takes referral calls, confirms visits, chases unsigned orders and works Homecare Homebase's screens (S419) | A partnership with Homecare Homebase, or accuracy numbers |
| CareBestie | AI calls to home health patients. Its own report covers 20,000 calls at five agencies (S418) | Better outcomes. The report says it can't show them |
| TigerConnect | Secure staff messages. About 600 people at one hospice send more than 12,000 on a weekday (S415) | What happened after a message was read |
| Homecare Homebase | Three automatic texts to patients (S360, S361) | The rest of specs/17 has the detail |

One review compared nine AI scheduling tools for home health and described none of them as confirming visits with patients (S417). I read public pages only, so take this as a first look. I didn't find a product that follows a promise from what a patient said, through the chart, the supplier, the doctor and the claim, to proof that it's fixed.

## What the law asks

| Subject | What it means here | Requirement |
|---|---|---|
| Missed and refused care | Try to reschedule, tell the practitioner, write down the effect, tell her | HH-196 |
| Her schedule | She hears about changes promptly, and what she has in writing is right | HH-197 |
| Care by phone, video or monitoring | It's in the plan of care and listed on the claim, and it never replaces an ordered visit (S374, S375) | HH-198 |
| Automated voices | Only with her yes, except in an emergency. It says who's calling (S140, S381) | HH-199 |
| Emergency lines | No machine calls 911, a hospital's emergency line or a doctor's emergency line for ordinary business | HH-200 |
| Relay calls | Answered like any other call (S393) | HH-902 |
| A contact with a patient | It gets a clinical note, written, timed and dated (S448) | HH-911 |
| Listening | FAITH doesn't listen to calls between people. Voicemail and the automated line follow each state's rules (S383) | HH-623, HH-903 |
| Staff talking about work | Not watched, and never made to look watched (S387) | HH-904 |
| A text about an order | It isn't an order until someone allowed to take it writes it down (S374) | HH-905 |
| Off the clock | Answering work messages is work (S401) | HH-154 |
| Personal phones | Paid back where the state asks for it (S427) | HH-907 |

I'm not a lawyer. Counsel has to go through every line (DEP22, DEP52, DEP56).

## What the evidence shows

- **A failed call can go with a bad outcome.** Among high-risk heart failure patients at one agency, a nurse's failed try to reach the doctor's office went with a readmission rate 9.7 points higher. For low-risk patients there was no clear difference (S369). It shows a link and can't prove a cause.
- **Late first visits often start with a phone.** In 48,497 episodes at one agency, 33.5 percent had a first nursing visit more than two days after the hospital. Where the notes gave a reason, no answer at the door or phone was the most common, at 46.3 percent (S370).
- **What gets said doesn't always get written down.** In recorded home health visits at one agency, half the problems patients and nurses talked about weren't in the chart (S441). In 28 of 32 malpractice claims over care by phone, the call was poorly written down (S442). That's why a call with no note is a gap FAITH raises.
- **Lists go stale.** At teaching hospitals about 14 percent of pages went to the wrong doctor, and nearly half of those needed an answer right away (S378).
- **More messages can hurt.** On days when hospital clinicians handled 61 messages, the odds of an order on the wrong patient were 10 percent higher than on days with none (S379).
- **Some people wait longer.** At one large system, patients who prefer Spanish waited 8.4 hours for a first answer, and patients who prefer English waited 4.0 (S397). That's why WM-125 and WM-128 split by language.

## How it's tested

SIM-70 to SIM-83 are the scenes, from your four-part message to a day with Wes at the controls. WM-122 to WM-141 are the measures, starting with messages nobody needed and things that should have been said and weren't. Your ten things to judge are in registers/FAITH-TWIN.csv (HH-618).

Simulation can prove that nothing gets dropped, doubled or sent late in a made-up month. It can't show whether real staff leave the group text, or what real patients write.

## What Wes gets to do

He runs a made-up agency for a day (HH-620, SIM-83). He watches every department, opens any visit, answers as a patient or a nurse, calls somebody out, breaks the phones and makes up trouble nobody planned for. Everything he starts ends with a result or a name beside it, and everything simulated says so. Nobody has contacted him.

## Where I read between your lines

- **"Whether the organization became more effective"** is the last of your eight questions, and it takes weeks or months to answer. FAITH says not yet until it can.
- **"Document an appropriate confirmation once."** I had whoever took the yes put a name on it, so there's someone to ask.
- **"Which appointment version."** I gave every visit version a number. The ten kinds of change are mine.
- **"Communicating with patients appropriately."** I kept that to what was promised, what was done and what got in the way. FAITH doesn't grade anyone's tone.
- **"A recognizable agency-owned telephone number."** I took owned literally. My proposal is that the agency's name is on the account and the number leaves with the agency (PRP-26).
- **"All that information"** in your answer to Question 16 I took to mean what was said on a call, what's going on with the patient and how loaded a clinician is. A text or a voicemail left for the agency still gets read, because it was sent to FAITH.
- **You didn't mention** driving, pay for evening messages, relay calls, doctors' office gifts or staff talking about work. The law did.

## Open

- Who may open staff conversations in FAITH (O64, with O12, O25 and O36).
- How long a clinician has to chart a call before FAITH asks, and which calls need a note (PRP-28).
- What a patient can change about her own visits (O60), and how far FAITH goes in talking with her by itself (O59).
- What leaders may use the follow-through picture for (O12, O25, O36).
- How long conversations are kept (O37), and what all of it costs an agency (O16, registers/COMM-COSTS.csv).
- Whether the patient line can start before the rest (O61).

## Next to add

- What the phone systems agencies really use can hand over (DEP51).
- What each chart will take back when a visit is confirmed somewhere else (DEP01).
- The rest of the 27 workspaces, with someone who does each job.
- Real counts of calls, texts, faxes and voicemails at one agency, once that's allowed.

## Requirements that live here

HH-228, HH-231, HH-539 to HH-580, HH-582, HH-583, HH-595 to HH-598, HH-621 to HH-624. Full text, tests and status are in registers/REQUIREMENTS.csv.
