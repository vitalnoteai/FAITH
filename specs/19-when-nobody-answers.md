# 19. When nobody answers

Living draft, checkpoint 0018. Covers F04, F05, F07, F08, F10 and F12. This is your answer to Question 15 worked all the way down: what FAITH does at night, on weekends and whenever the people who should help can't be reached. The system it runs on is specs/18, windows and protections are specs/16, and authority is specs/12.

## Settled

- When nobody qualified can be reached, FAITH uses every appropriate, legal step the agency already authorized, and doesn't stop while one is left (Q15-A, HH-536).
- As time runs out it can get more urgent, more frequent, wider and broader. It never gets more professional or clinical authority (HH-537, HH-538).
- Every message is checked for danger, on any channel, at any hour, whatever it was about (D103, HH-581).
- For a possible emergency she's told to call 911 at once, in approved words, and never to wait for the agency (D104, HH-585).
- FAITH never says help has been sent unless that's been verified (D104, HH-587).
- There's no fixed order that wastes the time she has. Calls go side by side when that's what it takes (D105, HH-590).
- Anything that needs somebody qualified stays off until somebody qualified is there (D106, HH-592).
- If coverage fails later, open conversations get looked after first (D106, HH-593).
- Nothing below is approved. What goes on the night list is yours (O62), and so are the emergency words (O63).

## What you decided, in your own world

A medic at 2 a.m. can't raise medical control. She doesn't turn into a doctor. She opens the protocol book and uses all of it: every drug in the box, every skill on her card, a second unit, a closer hospital. She keeps trying to raise somebody the whole time. The one thing she won't do is give a drug that isn't in the box, because the people who wrote that book did it in daylight, with time to think.

FAITH works the same way. The protocol book is a written list each agency agrees to ahead of time (PRP-20, HH-223). Everything on it gets used. Nothing gets added at night.

## What could go on the night list

This is my draft of the box. Every row needs your yes before any agency can see it, and then each agency's.

| Step | When it helps | What has to be ready first | Where it stands |
|---|---|---|---|
| Send the approved emergency words, by text and by voice | Anything that could be an emergency | The words, in each language, approved by clinicians | ACT-72, ACT-73. O63 |
| Call several people on the route at once | Danger that can't wait its turn | A list somebody has tested | ACT-74 |
| Bring in a contracted nurse line | Nobody from the agency picks up | An agreement, licenses for her state, and a practiced handoff | ACT-75 |
| Put the covering doctor's night number in front of whoever can call | A medicine or a symptom only a prescriber can settle | Night numbers for each practice, tested | A person makes the call (HH-200) |
| Tell someone she named that nobody can reach her | She's gone quiet | Names on file, and what each one may hear | ACT-76 |
| Ask a clinician whether to send someone to check on her | Nobody has heard her voice, and she's at risk | Dispatch's direct number where she lives (HH-230) | ACT-77. People only |
| Show the nurse which pharmacy is open | A dose tonight and a locked door | Late hours for pharmacies nearby | Inside FAITH |
| Wake the clinical manager early and put her first on the morning list | It'll still matter at seven | Nothing | Inside FAITH |
| Go past the top of the route | Everyone on it is out of reach | A named person above the administrator (HH-208) | Settled for findings about people. Open for this |
| Call it an emergency for the whole agency | Several at once, or no staff | Who's allowed to call it (O58) | Open |
| Ask county or state emergency officials for help | A disaster | Their numbers, and the list of who's at risk (HH-128) | People only |
| **Send a holding message a clinician wrote ahead of time for one named danger** | A second blood thinner, a dose at 11, and nobody has picked up | The words for that danger from a licensed clinician, an answer on the FDA question, and counsel's yes | **Not drafted. The hardest one on the list** |

Look at the last row. It's the only step here that could keep Mary from taking the second pill when not one person answers. It's also the closest any of them comes to medical advice. A clinician could write it in daylight: don't take tonight's pills until you've talked with a nurse or a pharmacist, and here are two numbers. Holding a dose can hurt people too, so it would have to be one danger at a time. I'd want a physician, a pharmacist, device counsel and you in on that one.

## One at a time, or side by side

FAITH calls people one after another only while there'd still be time if every one of them failed (PRP-24, HH-227). The clock it uses is the latest useful start from specs/16, which leaves room to do something once somebody answers. The whole time, it keeps working out which authorized ways are left and how much good each one can still do (HH-588).

| Until the latest useful start | People to try | One at a time would take | So |
|---|---|---|---|
| 3 hours | 4, about 10 minutes each | 40 minutes | One at a time |
| 45 minutes | 4 | 40 minutes | One at a time, and it's close. FAITH switches the moment one runs long |
| 25 minutes | 4 | 40 minutes | Side by side, all four |
| A possible emergency | Anyone | | All at once. 911 waits for none of them |

**The first one to say what she'll do has it** (PRP-23, HH-226). Picking up isn't accepting. Everyone else hears by name who has it, inside a minute. The reason is an old study of abnormal scans: sending the same alert to two clinicians roughly doubled the odds that nobody followed up (S293).

**Going wide has a price.** It wakes people, and each one is another person who knows her business. So it's for danger.

**This doesn't touch the other route.** When FAITH finds something about a person's work, that person still hears first and gets time to answer (D20, D21). Danger to a patient never stands in that line.

```mermaid
flowchart TD
  A[Something can't wait] --> B{Could it be an emergency?}
  B -->|Yes| C[Approved words by text and by voice<br/>Call the nurse, the backup and the line together<br/>Keep checking: does help have her?]
  B -->|No| D{Would there still be time<br/>if everyone failed, one by one?}
  D -->|Yes| E[One at a time]
  D -->|No| F[Side by side]
  E --> G{Did someone say what they'll do?}
  F --> G
  G -->|Yes| H[Their name goes on it<br/>Everyone else is told]
  G -->|No| I[The step on the agreed list<br/>that can still do the most good]
  I --> G
  I -->|The list is empty| J[Say plainly that nobody was reached,<br/>what she's facing and what was tried.<br/>Keep calling]
  H --> K[Did it work? Look again]
```

## The first minutes of a possible emergency

Made up. FAITH had asked Mary about supplies that afternoon.

| Time | What happens |
|---|---|
| 2:03:10 | She answers: "running low and my chest feels tight" |
| 2:03:15 | FAITH asks one question: could this be an emergency? It doesn't work out what's wrong with her |
| 2:03:20 | The approved words go out in her language. Her phone starts to ring with the same words, in case she can't read them or once wrote STOP |
| 2:03:20 | Luis is on call, and his phone rings. So does Rosa's, his backup |
| 2:04 | Nobody yet. The nurse line starts ringing beside them |
| 2:05 | Rosa says "I've got her, calling now." Luis and the nurse line are told she has it |
| 2:06 | Mary's daughter picks up. She has 911 on the other phone |
| 2:07 | Rosa's screen has the address, the direct number for dispatch in Mary's county, her medicines, her allergies and what she wrote |
| 2:19 | The daughter says the crew is in the living room. That's the first proof |
| By 8:00 | The day team knows. Her visits are on hold, her practitioner has heard, and FAITH is watching for which hospital has her. The supplies can wait, and they're still on the list |

**What FAITH says at 2:04 if someone asks whether help is on the way:** "We told her to call 911 at 2:03. We don't know yet that she did. Luis and Rosa are being called now."

**Four things count as knowing help has her** (HH-587):

1. She says a crew is with her.
2. Someone who's there says so.
3. Dispatch confirms it to a person.
4. The hospital has her.

An ok doesn't count, and neither does a thumbs up, a delivered text or a son across town who's sure she's fine. Her saying "I called" tells FAITH she called. It keeps asking until somebody's there.

**One thing I'd want tested on real phones.** A call that rings while she's trying to dial 911 could get in her way. So the automated call is short, it doesn't ring again once she says she's calling or somebody's with her, and emergency clinicians set how long to wait before it starts (RSK-92, O63).

**It stays open after the ambulance leaves.** If a crew helped her up and left her home, a nurse calls her. In one study of lift assists, 21 percent had an emergency visit within 14 days (S277).

## Four traps with 911

You know most of these from the other side of the radio.

1. **The nurse calls from her own house.** With few exceptions a 911 call can't be moved to another town or state. So each patient's record keeps the ten-digit number for dispatch where she lives, tested before anyone needs it (PRP-27, HH-230, S385).
2. **An app that places the call itself can show the wrong address.** Internet calling shows the address it was registered to (S385). When someone uses FAITH to call 911, it opens the phone's own dialer (HH-901).
3. **STOP blocks everything.** Once she's texted STOP, the phone company won't carry anything from that number, emergency words included (S425). That's why a call always goes out too.
4. **Some states bar software from calling 911** (S305, S306). FAITH tells her to call, and gets a person to call when she can't (HH-185).

## Twenty-six kinds of trouble

You named eleven (HH-589). Each has a planned next step.

| Trouble | What FAITH does next | What it never does |
|---|---|---|
| Unanswered calls | Leaves one short message, counts her as not reached and moves on by the time that's left | Count a voicemail as telling somebody |
| Failed messages | Switches ways at once, and tests its own phones | Say she was told |
| Unavailable physicians | Asks the service for the covering doctor, says plainly it's urgent, and has a nurse decide what can wait | Pick a dose, or tell her to hold a medicine |
| Patients who stop responding | Calls her, calls whoever she named, asks who has a key, and gets a person to decide on a welfare check | Decide she fell asleep |
| Patients who cannot communicate effectively | Uses her profile first, then an interpreter or relay, then a helper. Short words, one thing at a time | Ask a child to interpret when it isn't an emergency (S350, S393) |
| Unreliable connectivity | Sends less, tries voice, tries a landline, then a neighbor or whoever is closest | Send the same thing ten times |
| Absent caregivers | Finds out what only she does, and when the next one's due, then goes to the backup in the plan | Assume a neighbor can do it |
| Conflicting information | Takes the more dangerous one as true until somebody sees her | Average them |
| Unavailable transportation | Looks for who's already close, a phone or video look, and county help | Promise a ride |
| Simultaneous emergencies | Tells every one of them to call 911 if it could be an emergency, spreads the rest across everyone who can act, and calls it one emergency for the agency | Put them in a line |
| Insufficient organizational resources | Uses everything on the agreed list, says so in plain words, and tells whoever can bring more | Do the clinical part itself |

Fifteen more turned up while I worked through bad nights:

| Trouble | What FAITH does next | What it never does |
|---|---|---|
| The on-call list is wrong | Treats two misses as a sign the list is wrong, and goes to the clinical manager for the real one | Keep calling the same number |
| Somebody picks up and can't act | Asks one question: can you take this now? A no is as good as no answer | Count a hello as covered |
| Two people both have it | Puts one name on it and tells the other in the same minute | Leave them to sort it out |
| Everyone was told, and nobody has it | Shows it as nobody's until one person says it's theirs | Treat five thumbs up as an answer |
| She won't call 911 | Gets a clinician on the phone with her, now | Argue with her, or call in her name |
| 911 was called from the wrong place | Gives whoever's calling the direct number for dispatch where she lives | Dial 911 for them from its own line |
| She texted STOP last month | Calls her. The phone company blocks texts after STOP, whatever they say (S425) | Assume the emergency words went through |
| The pharmacy is closed until Monday | Finds one that's open, and asks the nurse whether tonight matters | Tell her to borrow, skip or split a pill |
| The nurse line has never heard of her | Hands over the short version: who she is, what's wrong now, medicines, allergies, what's been tried, how to reach her and her practitioner | Send the whole chart |
| The person who answers may be the one hurting her | Says nothing about the worry, and gets a trained person to handle it by voice | Repeat what she wrote |
| The family says she's fine | Asks whether they're looking at her right now | Close it on their word alone |
| The ambulance came and left her there | Keeps it open, and asks a nurse to call her within the hour. After a lift assist, 21 percent had an emergency visit within 14 days in one study (S277) | Call it over because a crew came |
| FAITH is down | The standing message, the forwarded line and the printed list take over without it | Come back and send what it was holding |
| It's a quiet night, and the line is dead | Tests itself all night. No calls isn't good news until a test call gets through | Report a quiet night it didn't check |
| An off-duty nurse steps up | Takes the help, writes down that she's working, and makes sure she's allowed to do this part | Ask her because she always says yes |

registers/NOBODY-ANSWERS.csv adds who hears, what had to be ready beforehand and what it costs when it isn't.

## Knowing who's really there

**A name on a schedule isn't coverage.** Way in by way in, FAITH counts it only after somebody who can act has answered a test nobody warned them about, at a bad hour (PRP-22, HH-225). Then again on a schedule, and after any change. A sleepy hello with no way into the chart doesn't pass.

| Where it stands | What that means | What patients hear |
|---|---|---|
| Covered | Tested, and there's room for one more | Who to call, and about how long |
| Covered by backup | The first person's out and the second passed a test | The same |
| Limited | Someone's there and can't do everything, or can't take more | What they can help with, and where to go for the rest |
| Not covered | Nobody, or nobody who passed | The truth, and to call 911 for an emergency |

**One page for the whole agency** (HH-594). Made up, for one branch on a Friday night:

| Way in | Until 5 | 5 to 8 a.m. | If they vanish |
|---|---|---|---|
| Main number | Front desk | Dana, tested 5:20 | Luis, then the nurse line |
| Texts | Each patient's nurse | The nurse line, tested 5:31 | Dana |
| Staff questions | The clinical manager | Dana | The clinical manager at home |
| Orders fax | Records | **Not watched until 8.** The cover sheet says so | Not needed |
| Supplier's emergency line | Supplies desk | The supplier's own, tested Tuesday | 911 for oxygen trouble |

**What stays off without it** (HH-592):

| Works with nobody there | Waits until somebody who can act is covering |
|---|---|
| The approved emergency words, and the automated call that carries them | Night warnings about medicines |
| Truthful answers about who's there and when | Texts that ask her how she feels |
| Things nobody has to act on until morning | Protections that promise a clinician tonight |
| Writing down what she said and handing it over at 8 | Anything that says a nurse will call |

**When it fails at 1 a.m.** (HH-593). The nurse line stops answering with three patients in the middle of a conversation. In order: each of the three gets a person by name, the backup plan starts, FAITH says what's missing, and the administrator hears why. Nothing new goes out that invites an answer. It comes back on after two good tests.

**What it takes to be covered.** One seller's article puts a contracted nurse line at $18 to $30 a call, or $3,500 to $12,000 a month flat (S412). At my made-up 200-patient agency with 60 calls a month, paying by the call would run $1,080 to $1,800. An agency's own nurses cost on-call pay and sleep. Several small agencies could share one. Which of those Vitalnote helps with, and who pays, is open (O16).

## Saturday night, one more time

This is the scene from Question 15. It's 9:40. FAITH learns that a second blood thinner was filled for Mary, and she takes her pills at 11. The latest useful start is 10:30. Say you and the agency had approved six steps on the list.

| Time | What happens |
|---|---|
| 9:40 | Four people to try at ten minutes each would end at 10:20 and leave ten minutes for everything else. So Dana, Luis, the clinical manager and the nurse line all ring at once |
| 9:50 | Nobody. FAITH works out what's left on the list and picks the step that can still do the most good |
| 9:52 | It reaches her daughter Ana, who Mary named, and says only that the agency needs to talk with her mother tonight. Ana's ten minutes away and going |
| 10:03 | The nurse line calls back. Their nurse is licensed in Mary's state. "I'll call her now." She has the short version: both bottles, who prescribed them, kidney numbers, allergies, and the covering doctor's night line |
| 10:09 | She's on with Mary and Ana. What to take tonight is between the nurse, the doctor and Mary |
| 10:35 | The nurse writes down what the doctor said. Everyone who was being called is told it's handled, by name |
| Sunday | FAITH looks again. Is the old refill canceled? Does every list match? Did the order get signed? |

**And if she hadn't called back?** FAITH would have used every step that was left, kept ringing, and said so in plain words to everyone on the route: nobody qualified has Mary, she takes both at 11, and here's what was tried. It wouldn't have told her what to skip. That's the honest limit of your answer, and it's why the last row of the list deserves its own conversation.

## Words for a bad night

Made up. Nobody has approved any of them. Emergency clinicians, a qualified translator for each language and counsel have to go over every one.

| For | Words | Length |
|---|---|---|
| Could be an emergency, by text | Maple Home Care, automated: This could be an emergency. Call 911 now. Don't wait for us. We're calling you too. | 111 |
| Worrying, and not on the emergency list | Automated line, Maple Home Care. We got your message and we're asking a nurse to call you. If it could be an emergency, call 911 now. Don't wait for us. | 152 |
| Nobody's there to take an answer | Automated, Maple Home Care: Nobody can read this until 8. If it could be an emergency, call 911 now. For a nurse tonight call 555-0142 | 134 |
| To someone she named | Maple Home Care: We're trying to reach Mary and can't. Can you check on her and have her call us? 555-0142 | 106 |

The same thing by voice: "This is an automated call from Maple Home Care. You wrote something that could be an emergency. Hang up and call 911 now. Don't wait for us."

To staff, inside FAITH: "Mary J. needs a nurse by 10:30. Dana and Luis didn't answer. Can you take it? Say what you'll do." And when somebody does: "Rosa has Mary J. You're clear."

**Why one message for every emergency** (PRP-21, HH-224). Picking between a bleeding message and a stroke message means deciding what's wrong with her. That's a clinical judgment, and it might also be what turns this into a medical device (O40). Call 911 now is right for both. The rest of the words belong to the clinician who's calling her.

**Why the list of danger words stays short.** One health system cut its phone nurses' red flag list from 84 symptoms to 39. Before, 68 percent of calls were passed on as emergencies and 12.5 percent were. After, the wait on a true emergency fell from 77 seconds to 22 (S395). A list that catches everything buries the one that matters. Both kinds of mistake get counted (WM-115, WM-133).

## What the law asks

| Subject | What it means here | Requirement |
|---|---|---|
| Being reachable | Florida and New York want nursing or professional advice around the clock. Federal guidance counts the hours an agency is open (S300 to S304) | HH-183 |
| 911 | Some states bar automatic calls. An app that carries calls has duties of its own (S384) | HH-185, HH-901 |
| Texts and calls with no consent on file | There's an exception for emergencies (S140) | HH-199 |
| Warning family or police | A health professional makes that call (S308) | HH-186 |
| Advice to patients | Software that gives it can be a medical device. FDA says it doesn't intend to enforce its rules on some simple tools (S90, S352) | HH-136 |
| A nurse's title | At least one state bars software from using it (S438) | HH-148 |
| Paying people who are called | Time spent answering is work (S401) | HH-154 |
| When systems are down | A second way to reach staff and officials (S57, S434) | HH-195 |

I'm not a lawyer. Counsel has to confirm each of these, state by state (DEP22).

## What the evidence shows

- **Waiting for your own doctor costs time.** When people with heart attack symptoms called their family doctor first, the usual delay before the hospital was 120 minutes. Otherwise it was 74 (S431).
- **Patients aren't good judges of this.** In 93 percent of 91 offices, the patient decided whether an after-hours call was an emergency. About one call in ten never reached the doctor because of it. Doctors who read those calls later thought half were emergencies, and they didn't agree with each other either (S422).
- **AI misses emergencies too.** A widely used health chatbot rated more than half of the cases doctors called emergencies as less urgent than they were (S371). That's a different product, and it's why FAITH never decides that she's fine.
- **People can follow every step and still fail her.** In New Zealand, a frail woman who lived alone didn't answer three planned checks over two days. Staff followed the not-home steps each time. She was found about 27 hours after the first knock and died (S420). It's why a knock nobody answers goes to a person, right then (VST-16, ESC-04).
- **Texts with a nurse behind them can work.** In one COVID program a nurse called within about 30 minutes when a patient texted that she was short of breath, and patients in the program had 66 percent lower odds of dying within 60 days. They weren't assigned by chance (S423).
- **Phone companies go down.** In February 2024 a national cell network was out for about 12 hours, and more than 25,000 calls to 911 never got through (S389). Anything a patient's safety rests on needs two ways out.

## How it's tested

SIM-57, SIM-71, SIM-72, SIM-76, SIM-79, SIM-80 and SIM-81. The measures are escalations that failed (WM-127), coverage that passed a surprise test (WM-132), minutes from her words to a person (WM-133), and emergencies nobody learned the end of (WM-134). Three new draft protections cover it: PRO-40, PRO-41 and PRO-42.

Simulation can show that FAITH uses every agreed step in time and never one that isn't there. It can't show who picks up on a real Saturday, or what a frightened person does when a machine tells her to call 911.

## Where I read between your lines

- **"Legally permissible"** I took state by state.
- **"Previously authorized"** I turned into one written list for each agency, with a date it gets looked at again.
- **"Clear emergency instructions"** I made one fixed message, so FAITH never has to choose.
- **"Continue evaluating whether assistance was established."** The four proofs are mine.
- **The emergency words run even when nobody's covering.** You said a capability stays restricted without coverage, and you also said she can't be left waiting. The words send her to 911 and lean on nobody at the agency, so I let them run. Everything that promises a clinician stays off. Tell me if you see it differently.
- **"Qualified coverage."** The surprise test is mine. You said the capability stays restricted until coverage exists, and I didn't see another way to know that it does.
- **"Tell someone she named"** shares that something's wrong. It says only that the agency needs to reach her.

## Open

- What goes on the night list, row by row (O62). The holding message is the hard one.
- Who approves the emergency words, in how many languages, and which words set them off (O63).
- Who can call an emergency for the whole agency (O58).
- Whether spotting danger in a message makes FAITH a medical device (O40).
- What an owner-run agency needs above it before nights can be turned on (O43).
- Who pays for coverage (O16).

## Next to add

- The emergency words with clinicians' corrections, then in each language.
- Each state's after-hours and 911 rules, once the states are named.
- What a real nurse line needs from an agency before the first call.
- How dispatch centers want to be called about a patient in their county.

## Requirements that live here

HH-223 to HH-227, HH-230, HH-536 to HH-538, HH-581, HH-584 to HH-594, HH-901. Full text, tests and status are in registers/REQUIREMENTS.csv.
