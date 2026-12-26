# 20. How FAITH Communications is built

Living draft, checkpoint 0019. Covers F03, F04, F10 and F12. It's the engineering side of specs/18 and specs/19, written so a coding agent could start from it once you say so. Nothing here is built, priced with a company or approved. The connection rules it follows are in specs/06, the records in specs/14 and testing in specs/07.

## Settled

- One service carries every channel, with the same thread, rules, proof and history whichever way a message came (D110, HH-608).
- Any phone, text, fax or email company can be swapped, and FAITH depends on none of them (D110, HH-609).
- One central record of events ties every message to twelve things (HH-610).
- It has all fourteen functions you named, and it's built for the nine kinds of failure you named (HH-611, HH-612).
- Anything held during an outage gets checked before it goes (HH-613).
- Messages, office information, clinical documentation and signatures stay four kinds of record (HH-616).
- A call leaves only the facts that it happened. FAITH keeps no recording and no transcript of one, and reads what was said from the chart (Q16-A, HH-623).
- It runs through the whole product, and your examples don't set its limits (D112, HH-622).

## The parts

```mermaid
flowchart TD
  subgraph W[Ways in and out, each behind a connector that can be swapped]
    T1[Text and phone company A]
    T2[Text and phone company B]
    FX[Fax and email]
    AP[FAITH's app and desktop]
    CH[Chart screens, portals,<br/>partners' systems]
  end
  W --> LOG[(Event log<br/>written before anything else happens)]
  LOG --> D[Danger check<br/>a model and a plain word list, side by side]
  D -->|Could be| EP[Emergency path<br/>the fewest parts, runs by itself]
  LOG --> UN[What it means, piece by piece,<br/>read against the record]
  UN --> PR[(Promises)]
  PR --> WHO[Who, which way and when]
  CV[(Coverage)] --> WHO
  CV --> EP
  WHO --> LAST{Last check before it leaves<br/>still true? still wanted? allowed this way?}
  CN[(Consent and the privacy table)] --> LAST
  LAST --> W
  EP --> W
  CR[(The clinical record and other connected records,<br/>read through the connection layer)] --> UN
  CR --> PR
  PR <--> TW[Twins, matrix, triage and money path]
```

**Written down first.** Every event goes into the log before FAITH does anything about it. If something crashes, the log says exactly where it stopped, so nothing gets lost and nothing gets done twice.

**The emergency path is the crash cart.** You don't lock a crash cart in the pharmacy. This path has the fewest parts of anything in FAITH, and it runs when the rest is down: the fixed approved words, both phone companies, the route saved ahead of time, and a plain list of danger words working beside the model. If the model fails, the list still catches chest pain. If the list misses slang, the model may catch it. Either one is enough to set it off.

**The record is where the facts come from.** What a message means is read against the patient's chart, and whether a promise got done is read from the chart, the schedule or whichever system the work happened in. A call between two people adds only the fact that it happened (HH-623).

**The last check happens right before a message leaves.** What was true when it was written may not be true now. It's the same pause as reading the label a third time at the bedside.

## One event, tied to twelve things

You named the twelve (HH-610): the patient, the agency, visits, episodes, employees, outside parties, conversations, workflows, responsibilities, permissions, deadlines and outcomes. Ask about the same phone call from any of those sides and it turns up. A tie nobody can make yet is marked not tied yet, and a person can finish it.

Six new shared records (registers/DATA-CONTRACTS.csv):

| Record | What it holds | Fields |
|---|---|---|
| Confirmation (REC-20) | One yes: whose, to which version of the visit, how, who heard it, and whether it still counts | 12 |
| Communication event (REC-21) | One thing that happened to a message, at one stage, with its proof and everything it's tied to | 14 |
| Promise (REC-22) | One thing somebody said they'd do: who has it, by when, what done looks like and what it's holding up | 13 |
| Coverage (REC-23) | One way in, at one hour: who's watching, what they can do, and the last test | 11 |
| Emergency (REC-24) | One possible emergency, minute by minute, with what's known about help | 11 |
| Outside request (REC-25) | One thing asked of someone outside, with every try and what's still owed | 11 |

Threads and replies from specs/17 (REC-17 to REC-19) stay as they were.

## The fourteen functions

| Function | What it does | How it's tested | If it stops |
|---|---|---|---|
| Communication routing | Gets each message to whoever holds that job right now | 100 messages meant for nine departments, none of them naming one | Everything goes to a named person at the front desk |
| Identity resolution | Works out who's writing or calling, and never trusts a number by itself | A son, a stranger with her old number, and a good fake | Nothing private goes out until a person checks |
| Consent management | Knows what she agreed to, for which number and which kind, with proof | Take back one yes out of four | Nothing automatic goes out |
| Natural-language interpretation | Splits a message into pieces and says how sure it is | Thousands of messages in six languages, scored piece by piece | The plain word list keeps watching for danger, and people read the rest |
| Message prioritization | Danger first, then time left, then everything else | Ten dangers in a thousand messages about parking | Anything about health first, then in the order it came |
| Scheduling reconciliation | Reads the schedule back and compares three yeses | One change in ten refused by the chart | The scheduler calls |
| Workflow orchestration | Turns pieces into jobs with owners and an order | Your four-part message | A printed list of open promises, by name |
| Escalation | Finds the next step that can still finish in time | The route failed in twelve different orders | The printed route |
| Delivery verification | Says how far each message really got | A phone that's off, and a company that says delivered | It shows sent and claims nothing more |
| Transaction reconciliation | Checks FAITH's record against the other side's | An order FAITH says it sent and the office never got | People compare counts the next morning |
| Auditability | Keeps every event, and lets nobody edit one | Try to change yesterday | FAITH stops sending. It doesn't act without a record |
| Data retention | Keeps each kind as long as it should, and proves what was deleted | One agency's rule against another's | Nothing gets deleted |
| Offline operation | Holds what a clinician writes with no signal, and shows its age | A day in a valley with one bar | The phone |
| Failure recovery | Switches, recounts, and rechecks everything held | A four-hour outage with 200 messages waiting | The printed list, and calls |

## Every channel

registers/COMM-CHANNELS.csv has all 23, with what each one leaves out, how it fails, what it costs and what works with no signal.

| Channel | Best for | What it can prove | Next way |
|---|---|---|---|
| Ordinary text | Times, yes or no, please call us, call 911 | That a phone company took it, and sometimes that it reached the phone | An automated call, then a person |
| Picture text | Nothing by default. A patient may send one anyway | The same as a text | A secure link |
| Business text with the agency's name on it (RCS) | The same as a text, with the agency's name showing and sometimes proof it was opened | That it was opened, when her phone allows it | An ordinary text |
| Secure link opened from a text | Pictures, forms, anything private, longer answers | That someone with that phone and the right answer opened it | A call from her nurse |
| Secure message between staff | Patient teams, questions, handoffs, photos | Sent, delivered and opened, with times | A call, then the next person |
| Phone call between people, through the agency's number | Bad news, anything urgent, anything with feeling in it, teaching | Who called, when, how long, and that somebody picked up | A text, then someone at the door |
| Automated voice calling out | Visit times and supply checks for people who can't text, and the emergency words | That someone or a machine answered, and which button or words came back | A person calls |
| Automated voice answering calls | Finding out who's calling and what about, at any hour, and getting them to someone | What the caller told it | A person picks up |
| Voicemail | A name, a number and please call back | That a message was left, and how long it is | A text, then another call |
| Ordinary email | Office matters, marketing people signed up for, families who ask for it | That it left, and sometimes that it bounced | A call |
| Secure clinical email and encrypted email | Doctors, hospitals and payers who already use it | That it arrived, on some systems | Fax, then a call |
| Electronic fax | Orders, signatures, records, anyone who has nothing else | That a machine answered at that number and took every page | The office's portal, then a call |
| Notification on FAITH's phone app | Something needs you, open FAITH | That it reached the phone, and that she opened FAITH | A call |
| FAITH on a desktop | Boards, queues and long work | What was opened, by whom and when | The phone app |
| Screens inside the chart | Reaching people where they already work | What was opened | FAITH's own screen |
| Patient portal | Records, forms and longer teaching, for people who already use one | That someone signed in and opened it | A text or a call |
| Document exchange | Referral packets, signed orders, discharge papers | That the other system took it | Fax |
| Electronic requests to payers and clearinghouses | Eligibility, authorizations, claims and payments | Taken, turned down or paid, in codes | The payer's website, then a call |
| Video | A look at a wound, a family meeting, an interpreter who signs | Who joined, and for how long | A phone call |
| Relay and captioned calls | People who are deaf, hard of hearing or have trouble speaking | That the call was made | Text, or video with a sign language interpreter |
| Paper in the home and the mail | The folder, the calendar on the refrigerator, legal notices | That it was handed over, or mailed | Her nurse replaces it |
| In person | Everything important | Nothing, until somebody writes it down | Whoever heard it writes one line |
| The printed list and phone tree | The day everything else is down | Who called whom, on paper | Someone drives there |

## Swapping companies

Every company sits behind the same small connector: send this, tell me what happened, hand me what came in. What makes one company different stays inside its own connector. Moving to another means writing one connector and running the same tests against it.

**Two companies for anything a patient's safety rests on.** That's my recommendation, and the reason is February 2024, when one bad change took a national cell network down for about 12 hours (S389). A second company behind the same network could go down with the first, so it has to be checked for that.

**Who holds the account?** Telecom counsel has to answer this before it's chosen (HH-908). Three ways:

| Design | What's good | What's hard |
|---|---|---|
| **A.** The agency keeps its phone company, and FAITH connects to it | Nothing about their phones changes, and Vitalnote carries nothing | Some phone systems share very little |
| **B.** Each agency has its own account with a calling service, in its own name, and FAITH runs it for them | Full records, both directions, and the number is theirs | One more contract for the agency to sign |
| **C.** Vitalnote holds the accounts and agencies pay Vitalnote | One bill, easiest to sell | It may make Vitalnote a phone company, with registration, fees, 911 duties and filings (S384, S403) |

I'd offer A and B, and stay away from C until counsel says it's safe. In all three the number belongs to the agency (PRP-26, HH-229). A simple move to another company is supposed to finish in one business day, and other moves in up to four (S429).

## When things break

Your nine (HH-612). Each is worked through in registers/FAILURE-MODES.csv.

| What breaks | What FAITH does | Where |
|---|---|---|
| Disconnected devices | Her tablet keeps what she wrote and marks it waiting. The office sees how long she's been dark | FLM-11 |
| Failed deliveries | Counts it as not told, and tries another way before time runs out | FLM-40 |
| Delayed synchronization | Puts late news at the time it happened, then works out what it changes | FLM-12, FLM-14 |
| Duplicated messages | One key for each message, so a retry can't send or do anything twice | FLM-30 |
| Outdated responses | A yes counts for the version it was given to. An old yes doesn't move a new visit | FLM-41 |
| Reassigned telephone numbers | Checks the number before the first text and on a schedule. Any doubt stops the texts | SIM-67 |
| Conflicting appointment versions | Shows both, says which schedule governs, and tells nobody a time until they match | FLM-19, FLM-41 |
| Communication provider outages | Safety traffic moves to the second company. The rest waits | FLM-42 |
| Simultaneous system failures | The emergency path, the printed list and named people | FLM-39, SIM-79, SIM-81 |

**What was held gets questioned before it goes** (HH-613). Every message carries two extra lines from the moment it's written: when it stops being worth sending, and what has to still be true. Texts come back after four hours, at 1 p.m.:

| Waiting since 9 | What's true now | What happens to it |
|---|---|---|
| Dana will be there between 10 and 12 | She's been and gone | Dropped |
| Can you do Thursday 1 to 3? | Still open | Sent |
| Your supplies ship today | They ship tomorrow | Changed, then sent |
| We're running 20 minutes late | It's three hours old | Dropped, and a person makes sure she wasn't left waiting |
| From Mary: that new pill makes me dizzy | She's had no answer for four hours | A nurse has it first, with how late it is |

The phone company gets a time limit on every message too, because an old one can sit in their line and leave from there (S392).

## Which way information may go

A first draft for privacy and counsel to correct (HH-615). She can ask for another way, and FAITH honors it (HH-193).

| What it says | Ordinary text | Secure link or app | A person's voice |
|---|---|---|---|
| Who's coming and when, running late, office closed | Yes | Yes | Yes |
| Supplies are on the way, a refill is due | Yes, without naming them | Yes | Yes |
| This could be an emergency, call 911 | Yes, with a call at the same time | Not alone | Yes |
| A medicine's name or dose | Only if she asked for it that way | Yes | Yes |
| A diagnosis or a test result | Only if she asked for it that way | After someone has told her | First |
| A wound photo or a form | No | Yes | |
| A door code, or where the key is | No | Yes | To the right person |
| Money, a card or a Medicare number | Never asked for | A secure page | A call back to the number on file |
| Care is ending | No | Not by itself | With the paper notice in her hands |
| HIV, substance use treatment, mental health and other records with extra protection | Never | Only with the right permission (HH-167) | With care |
| Abuse, suicide, a death | Never | No | Always, from someone trained |

An ordinary text isn't private from the phone company or from whoever's holding the phone. That's why the first column is short.

## Four kinds of record

| Kind | For example | How it becomes another kind |
|---|---|---|
| Message | "Running 20 minutes late" | It doesn't, by itself |
| Office information | The visit moved to 3 | The scheduler or an approved rule records it |
| Clinical documentation | She's dizzy when she stands | A clinician writes it in her own note, in her own words |
| Needs a professional's signature | A new dose | Someone allowed to take the order writes it, signs it, and the practitioner signs (HH-905, S374) |

A doctor texts "double the water pill." FAITH shows it as a message, and as a question for the nurse. It can't show up anywhere as an order.

## What gets kept

How long each kind of record stays is open (O37). You settled what FAITH takes in: it reads what's sent to it and what's written in the record, and it doesn't listen to calls between people (Q16-A). Four facts follow.

- **A call leaves its facts.** Who, when, how long and whether anyone picked up. What was said comes from the note in the chart (HH-623). HIPAA doesn't ask anyone to record a call (S443).
- **A voicemail is a message.** It was left for the agency, so FAITH reads it. Software that turns speech into text sometimes adds words nobody said, about 1 percent of the time in one study, and more often for people with aphasia (S446). So the sound stays beside the words, and whoever picks it up plays it (RSK-93).
- **Some deleting has to stop.** Once a lawsuit or an investigation can be seen coming, nothing that bears on it may go, automatic deletion included (S445). Every deletion clock has a hold, and counsel says what sets it off (HH-910).
- **The chart has its own clock.** Medicare keeps a home health record at least 5 years after discharge, and a state can ask for more (S48). A thread isn't the chart.

## The ten safeguards

You named all ten (HH-614).

| Safeguard | What it means here | Where |
|---|---|---|
| HIPAA | A signed agreement with any company that keeps messages, and the least information that does the job | HH-194, HH-159 |
| Phone and consent rules | Proof of each yes, limits by state, and stops that work at once | HH-147, HH-191, HH-199, HH-200 |
| Confidentiality | Nothing private on a locked screen, and another way when she asks | HH-193 |
| Secure sign-in | Work sign-in for staff, a quick check for patients, and a call back to the number on file before anything changes | SEC-05, THR-19 |
| Permission by role | People see the conversations their job needs | SEC-02, HH-568 |
| Walls between customers | One agency's messages, keys and numbers never touch another's | SEC-01 |
| Labels on information | Each message is marked by how private it is before it's sent | SEC-09, HH-615 |
| Encryption | Everywhere FAITH holds or moves it. An ordinary text is out of FAITH's hands once it leaves | SEC-08 |
| Sensitive records | Extra permission, and some never leave the voice or the room | HH-166, HH-167 |
| Emergency procedures | specs/19, and a second way to reach staff and officials | HH-195 |

## How fast, and how big

My planning numbers. They're where testing starts, and none of them is a promise.

| What | Number |
|---|---|
| Approved words on their way after a possible emergency lands | 10 seconds, and never more than a minute |
| A clinician's phone ringing | The same moment |
| Anything about her health in front of a person or its owner | 1 minute |
| A change showing on every screen | 1 minute |
| Noticing a phone company has stopped delivering | 5 minutes, from test messages that never stop |
| Safety messages on the second company | 5 minutes, and both at once for an emergency |

**Size.** One hospice's 600 staff send about 20 messages each on a weekday (S415). At that rate a 60-person agency sends 1,200 a day. A thousand agencies that size would send 1.2 million, about 33 a second across a ten-hour day, and maybe 330 a second if they bunched up tenfold. Ordinary systems handle that. Getting each one right will be harder.

## What it costs

Published list prices, with made-up amounts for a 200-patient agency. Volume, contracts and taxes will change them (registers/COMM-COSTS.csv).

| What | Published price | How many a month | A month |
|---|---|---|---|
| Texts to patients, sent | $0.0083 plus about $0.0042 to the phone company | 3,600 texts, 1.3 pieces each | $58.50 |
| Texts from patients | $0.0083, and up to $0.0035 to the phone company | 1,800 texts | $21.24 |
| Calls between clinicians and patients | $0.0140 to the patient, $0.0040 to the clinician's app | 5,000 minutes | $90.00 |
| Calls coming in | $0.0085, plus $0.0040 to whoever takes it | 4,000 minutes | $50.00 |
| The agency's name showing on calls | $0.12 | 1,000 calls | $120.00 |
| Automated voice | $0.0140 for the call and $0.07 for the voice | 400 minutes | $33.60 |
| Phone numbers | $1.15, plus $0.75 for emergency calling | 5 numbers | $9.50 |
| Registering to text | $10, after about $64 once | 1 use | $10.00 |
| Checking numbers | $0.008 for the kind of line, $0.02 for whether it changed hands | 60 new patients checked both ways, 200 rechecked | $5.68 |
| Fax | $0.007, plus the line | 4,000 pages | $28.00 |
| **A month, for the service** | | | **$426.52** |

Recording calls and having them written down would have added $472.50 a month, more than everything else in the table put together. It isn't in the design. FAITH learns what was said from the chart (Q16-A).

Everything the phone company doesn't bill for:

| Falls on | What | Published price | A month |
|---|---|---|---|
| People and coverage | A contracted nurse line, by the call | $18 to $30 | $1,080.00 to $1,800.00 |
| People and coverage | A contracted nurse line, flat rate | $3,500 to $12,000 | $3,500.00 to $12,000.00 |
| People and coverage | On-call pay for the agency's own nurses | Set by each agency | Not known |
| People and coverage | Interpreters | Not looked up | Not known |
| People and coverage | Someone to own it at the agency | Set by each agency | Not known |
| Vitalnote | The software that reads messages | Not priced | Not known |
| Vitalnote | A second phone and text company, on standby | Not priced | Not known |
| Vitalnote | Support people who answer at night | Not priced | Not known |

The people cost more than the messages.

## The order to build it in

Layers from the build order across all of FAITH. Everything in a layer can start once the one before it stands.

| Layer | Parts |
|---|---|
| 8 | One record of every conversation (CAP-80); Knowing who to reach and how (CAP-81); Knowing who's really there to answer (CAP-91); Getting each message there (CAP-94) |
| 9 | Understanding what was said (CAP-82); Confirming every visit (CAP-83); Talking inside the agency (CAP-86); Handing over without dropping anything (CAP-88); Calls, voicemail and automated voice (CAP-89); Requests to people outside (CAP-90); When it could be an emergency (CAP-92); When nobody answers (CAP-93) |
| 10 | When a clinician's day changes (CAP-84); The visit board, and whether tomorrow's ready (CAP-85); Messages that have to land (CAP-87); What communication changes (CAP-95) |

If only three things worked, I'd want them to be the event log, coverage and the emergency path. Everything else can be done by phone for a while.

## How it's tested

Every requirement here has a test in registers/REQUIREMENTS.csv. The ones that matter most: hold 200 messages through a four-hour outage and see whether one wrong thing goes out (SIM-79), run all nine failures on one Monday (HH-612), send 500 fake emergencies with one real one behind them (THR-22), and take one nurse off the night list without telling FAITH (SIM-80).

Simulation can't show what phone companies really do on a bad day, how a real phone rings during a 911 call, or how counsel reads design B.

## Open

- Who may open staff conversations in FAITH (O64).
- Who holds the phone account (HH-908, DEP56).
- How long messages, calls and faxes are kept (O37).
- Where FAITH runs, on which models, and who watches it at night (O15).
- Real prices, once you approve asking for quotes (O16).

## Next to add

- The exact shape of each message and receipt, channel by channel.
- How many times each kind of message gets retried, and how far apart.
- Which phone systems agencies really use, and what each one shares.
- Results of a load test on the simulated agency.

## Requirements that live here

HH-229, HH-608 to HH-617, HH-908, HH-910. Full text, tests and status are in registers/REQUIREMENTS.csv.
