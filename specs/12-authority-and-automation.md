# 12. Authority and automation

Living draft, checkpoint 0019. This comes from your answers to Questions 11 and 12 and reaches every other spec. registers/Q11-TRACE.csv and registers/Q12-TRACE.csv tie each line of the answers to what it requires.

## Settled

- FAITH grows toward doing every administrative and operational job that's legal, authorized and within what it can do reliably, safely and at a sensible cost (D30).
- Finding a problem, working out a fix, recommending it, preparing it, authorizing it, doing it and proving it worked are seven separate jobs (D31).
- A person who makes a decision doesn't have to carry out every step after it (Q11-A).
- Some authority always stays with people, and some actions are never allowed, whoever asks (D31).
- Authority is worked out for this action, this patient, this person and this moment, and checked again right before anything happens (D32).
- Nobody can give FAITH more authority than they have. Showing it how, uploading a procedure or repeating a task gives it none (D33, HH-311).
- Each agency sets its own limits inside the rules. FAITH drafts them and people approve them (D33).
- FAITH looks for work that can go away and for automation nobody thought of. It can ask for more authority and never take it (D35).
- Nine stages, from requested to proven effective, each need their own proof (D36).
- Every automation has to earn its place, by itself and in combination with the rest (D37).
- Two keys. Vitalnote sets the minimum for each capability in five kinds of requirement. The person or governing authority at the agency decides whether FAITH may use it there (Q12-A).
- FAITH can recommend more authority and restrict itself. It can't expand its own authority (Q12-A).
- Autonomy is never one score and never a ladder. Each capability is judged in its own circumstances (D50).
- May FAITH act, does someone have to be told and should they be interrupted now are three decisions (D47).
- A person authorizes every claim. A material change needs a new authorization (D52).
- Scheduling coordination is separate from decisions that belong to qualified professionals (D52).
- None of the 88 cataloged actions is approved. Each gets its own evaluation (D52, HH-377). That includes the eleven texting actions, patients changing their own visits, clinical conversations FAITH has by itself and any added professional authority (D112, HH-621).
- As time runs out FAITH can get louder, faster and wider with what it's already allowed to do. It never gets more authority for it (Q15-A, HH-537, HH-538).
- A capability that needs somebody qualified stays off until that person is really there (D106, HH-592).
- FAITH does the paperwork of its own governance (D59).
- Every kind of outside action gets controls built for it, the way a claim does (D69, HH-438).
- Nothing that comes in from outside can grant permission or authorize anything (D75, HH-455).
- No list in this file is closed (D43).

## What it builds on

| Already in your earlier work | What Question 11 adds |
|---|---|
| Teach, observe, prepare or act within limits, set step by step (Ed4-WF09) | Eight kinds of authority, room for more, and the same rules in every function |
| One separately approved, low-risk effect to start with (Ed4-WF09) | Where it's headed: everything the law allows, once it's proven and authorized |
| A permission tied to one exact action and checked again before use (Ed4-G06) | Twenty-one things that permission depends on |
| A check for new records right before sending (Ed4-P08) | The same check for patient condition, permissions, rules and the agency itself |
| Action states, with an unknown outcome kept as its own state (Ed4-P04) | Nine stages, each with different evidence |
| No second effect from one approval (Ed4-P09) | Partial success, and what many actions do together |
| Recovering from a wrong-patient decision (Ed4-P05) | Recovery planned for every kind of action before it runs |
| Improving a workflow without hiding new work (Ed4-WF10) | Asking whether the work should exist |
| A matched workflow isn't permission to run it (DOC-28) | Kept, and widened to demonstrations, procedures and habits |

Edition 4 starts with one low-risk effect. Your answer sets the destination far past that. The two fit together if the pilot starts small and authority grows as proof does, one capability and one set of circumstances at a time. Question 12 settles how.

## Seven jobs that stay separate

Think of a code. One person reads the monitor, one calls for the drug, one draws it up, one gives the order, one pushes it and one watches for the effect. A nurse might do several of those on the same night. They're still different jobs, and each one can go wrong in its own way.

| Job | The question | Who does it | What shows it was done right |
|---|---|---|---|
| Identify | What's wrong, missing or possible? | FAITH or staff | The evidence, and what it might have missed |
| Work out the fix | What would solve it? | FAITH, with people | Options compared, doing nothing included |
| Recommend | What should we do? | FAITH | Reason, benefit and risk, in front of the right person |
| Prepare | What exactly would happen? | FAITH | The finished draft, with every change visible |
| Authorize | Who says yes? | A person with that authority, now or ahead of time | Name, limits, time and version |
| Do it | Did it go out as approved? | FAITH or a person | What happened matches what was approved |
| Check it | Is the problem gone? | A person, or a part of FAITH that didn't do it | The other system's record and the result itself |

A person can say yes once and let FAITH carry out the rest. The clinical manager approves moving a patient to mornings. FAITH changes the schedule, tells the patient, tells the nurse and confirms all three.

## Kinds of authority

| Kind | What FAITH may do | Example |
|---|---|---|
| Observe | Watch what it's allowed to see | An order has been out for signature six days |
| Identify | Spot what's wrong, missing or possible | That order was replaced on Tuesday |
| Recommend | Say what to do, with evidence, alternatives, benefits and consequences | Send the new version and drop the old one |
| Prepare | Build the whole thing for someone to review | The request, addressed and ready |
| Act after approval | Do it once a person says yes | The records lead taps send |
| Act under standing authorization | Do it alone when every condition is met | Requests like this go out under a protocol she signed |
| People only | Get everything ready and stop | The doctor signs the order |
| Never | Refuse, whoever asks | Signing in as the nurse |

Eight is where your answer starts. More can be added without changing code (HH-306). Some that might come up: two people have to approve, FAITH acts unless someone stops it within an hour, or a permission that exists only during a declared emergency. Those are ideas, and none is approved.

These eight say what's allowed. Nobody climbs them. A capability can be trusted to act alone on one kind of patient and be people only on the next, and it can stay that way for good (HH-367).

The same job can sit in a different row on a different day. A visit change on a quiet Tuesday can run under a standing authorization. The same change for a patient who fell that morning waits for the clinical manager.

## How an action moves

```mermaid
flowchart TD
  A[Something needs doing] --> B{Should this work<br/>exist at all?}
  B -->|No| Z[Suggest ending it.<br/>The owner decides]
  B -->|Yes| C[FAITH prepares it]
  C --> D{What kind of authority?<br/>Twenty-one factors}
  D -->|Never| X[Refused, and on record]
  D -->|People only| P[Everything ready.<br/>A person does it]
  D -->|Needs a yes| Y[The person with<br/>that authority decides]
  D -->|Standing authorization,<br/>both keys current| K{Last check.<br/>Has anything changed?}
  Y -->|Yes| K
  Y -->|No| N[Kept with the reason]
  K -->|Changed or unknown| S[Held. Triage decides<br/>if a person needs to hear]
  S -->|Needs a person| Y
  S -->|Not needed anymore| N
  K -->|Still right| G[One-time permission<br/>for this action only]
  G --> H[Done once,<br/>in FAITH's own name]
  H --> V{Proof from<br/>the other side?}
  V -->|Yes| W[Verified, then checked later:<br/>did it help?]
  V -->|Can't tell| U[Unknown. Look it up<br/>and don't repeat it]
  V -->|Only part of it| R[Protect the patient first,<br/>then settle the rest]
  U --> V
  R --> V
```

## Twenty-one things FAITH weighs

registers/AUTHORITY.csv has all twenty-one, what FAITH checks for each and what stops the action. They come down to five questions.

| Question | What goes into it |
|---|---|
| Is it allowed? | Governing requirements, federal, state and local rules, scope of practice, agency policy, contracts, exceptions |
| Who holds the authority? | Hierarchy and responsibilities, identity and credentials, what was delegated |
| What does this patient need and want? | Their circumstances, their preferences and consent, necessity and urgency |
| Do we know enough? | How complete and reliable the information is, confidence in the action, FAITH's own record at it |
| What could happen? | Money, resources, downstream effects, whether it can be undone, time left to step in, what's going on today |

The first two can't be outweighed. No amount of confidence or savings makes a forbidden action allowed. Anything FAITH can't read counts as unknown, and unknown means FAITH doesn't act. Whether a person hears about it is a separate decision, below. The last question decides how much proof the others need. A reminder that can be taken back needs less than a claim.

## Two keys

Think about how a paramedic gets to give a drug alone. The state sets what the license allows. A course and a set of check-offs show she can do it. Then her own medical director says yes, here, on this service. Take any one away and she calls for an order (S169). FAITH works the same way (Q12-A, HH-212).

Both keys apply to every capability, whether a person approves each action or FAITH does it alone. Turning them for one kind of work, or with a person approving, says nothing about doing it alone. That's a separate yes.

**Vitalnote's key: is it good enough for anyone? (HH-345)**

| Kind of minimum | What it asks | Example: signature requests |
|---|---|---|
| Technical | Does it work the way it was designed to, on these systems? | It reads the current version from both the chart and the document system |
| Operational | Can real people live with it? | Offices can answer in the way they already do |
| Safety | What's the worst it could do, and what stops it? | Wrong patient, wrong office. Two identifiers and a confirmed number |
| Reliability | Does it keep working on a bad day? | Nights, outages, and an office that never replies |
| Evidence | How do we know, and who checked? | Simulated and supervised results, confirmed by someone who didn't build it |

The numbers behind each row still have to be written for each kind of action (O48). Who at Vitalnote stands behind them isn't decided (O51).

**The agency's key: do we want it here?** It belongs to the person or governing authority who already holds that authority. They see what FAITH would do, how it did, what's different about this agency and what they'd be saying yes to. No is a fine answer, and so is yes for one branch.

**The keys stay in the lock.** FAITH keeps checking that everything both sides said yes to is still true. If a rule changes, a person leaves or results slip, it steps down the same hour. It can ask for more. It can always do less. It can never turn either key itself.

## A good record isn't enough

A new nurse with 400 perfect blood pressures hasn't shown you she can run a code. FAITH has to pass six more tests before anyone turns a key (HH-369):

1. **How bad were the misses?** Two late reminders and one wrong patient aren't the same record.
2. **Were the causes fixed,** or only the results?
3. **Has it seen different conditions?** Other payers, other branches, short staffing, a storm.
4. **Did the tests look like real work,** with messy records and tired people?
5. **Did someone else confirm it?**
6. **How do people do at the same job?** Perfect isn't the bar, and neither is almost as good.

And a receipt isn't a result. A payer's system saying "received" shows a file arrived. It doesn't show that the right thing happened.

**Eleven facts before anything is turned on (HH-368).** What FAITH may do. Who can authorize it. What proves it can. What has to stay true. What information it needs. How it could fail. When a person steps in. When it stops. What happens to unfinished work. Who can change, take back or restore it. How it's measured. specs/capabilities has a first draft for all 68. None is approved.

## Act, tell, interrupt

These sound like one decision. They're three (HH-359).

| Decision | The question | Who sets the rule |
|---|---|---|
| Act | Is FAITH allowed to do this? | Both keys, and the last check |
| Tell | Does somebody have to know, whatever FAITH did? | Law, contracts and agency policy |
| Interrupt | Does it have to be right now? | The clock, and what the person is doing |

FAITH can be allowed to fix something and still owe someone a call. It can owe someone a notice that waits for Friday's summary. When FAITH has already fixed it, telling people comes in four sizes:

| Size | When | Example |
|---|---|---|
| Nothing sent | It's fixed, it's small and nobody is owed a notice | A typo in a form number |
| On record | Somebody may want to look later | A duplicate request withdrawn |
| In the regular summary | The pattern matters more than any one of them | Forty visit times moved inside approved limits |
| Right now | Someone has to know, fixed or not | A document reached the wrong office |

**FAITH can raise protection by itself. It can't raise its own authority (HH-489).** Those sound close, so here's the line. Raising protection means looking more often, telling someone sooner or holding back its own automatic work. All of that asks more of FAITH. Stopping a nurse's visit, freezing a payment or changing somebody's plan asks something of other people, and it still takes a person's yes (HH-211).

**Some things only a person may decide, whatever the clock says.** Warning a family or the police about a serious threat is a health professional's call (HH-186). Several states bar a machine from dialing 911 (HH-185). California is about to require that licensed judgment stays with licensed people (HH-184). So when time is short and nobody answers, FAITH can't step into the gap. You settled what it does do in Question 15: everything the agency agreed to ahead of time, faster and wider as the clock runs, and never a step past that (HH-536 to HH-538, specs/19).

## Checked again at the last second

Pharmacy checks the drug, and you still check the patient, the drug, the dose, the route and the time at the bedside. Things change between the order and the bed. FAITH does the same thing right before it acts (HH-308).

- **2:06 pm.** The scheduler approves moving a visit to 4 pm.
- **2:10 pm.** The hospital feed shows the patient was admitted.
- **2:11 pm.** FAITH's last check sees it, stops the change and tells the scheduler why.

If the approval were a stamp on the job, a nurse would have driven to an empty house. Any permission can be taken back at any time, and each one keeps a record of who gave it, for what and what FAITH did with it.

**A standing authorization is a protocol.** A paramedic's protocol says what can be done and when. It doesn't leave the drug box unlocked. FAITH holds no lasting access. After the last check, each action gets its own short permission, good for that one action and gone afterward. Edition 4 already asked for this (Ed4-G06), and the government's 2026 advice on AI agents says the same: no standing access while idle, short permissions checked at each use, and the part that decides what's allowed kept separate from the part that reasons (S150).

## When real life changes who's in charge

registers/AUTHORITY.csv also has the fifteen situations you named (AC-01 to AC-15), with an example, what stops the action and a test for each. These are the mistakes to design against:

- Someone leaves, and permissions keep running in their name.
- The same person ends up approving the work and checking it.
- An emergency rule stays on after the emergency ends.
- Two people with real authority disagree, and the software picks one so it can keep moving.
- Daytime permissions run at 2 am.

In every one of them FAITH stops and goes to whoever holds the authority at that hour (HH-309).

**How authority passes down.** The governing body and the administrator sit at the top, and each person can pass along part of what they hold. FAITH's limits are never wider than the limits of the person who signed, and they shrink the moment that person's do (HH-310).

## Setting the rules without burying people

FAITH reads what already exists: policies, organization charts, diagrams, recordings, past activity and the rules that apply. Then it writes a draft protocol in plain words, short enough to read before signing. The numbers here are made up.

| Part | Example: signature requests |
|---|---|
| What FAITH could do | Send a request to the ordering doctor's office |
| When | The order has been unsigned for 5 days, it's the current version, and no reply is waiting |
| Limits | One every 3 days, 4 at most for each order, 40 a day across the agency |
| It stops when | The order changes, the office objects, the fax fails twice, or 2 of any 50 go wrong |
| When it stops | The records lead gets the list the same hour |
| Already required | A physician or allowed practitioner signs. Every request is on record |
| New compared with today | FAITH would send without asking. Today a person sends each one |
| Assumed | Offices read their faxes the same day |
| Taken from habit | The policy says "regular follow-up." The 3 days come from what staff did last year |
| Evidence | 214 supervised requests, 209 right, 5 to an old number, all caught |
| Still uncertain | How offices with two locations sort their faxes |
| Likely effects | Fewer calls for the records lead. More paper at three busy clinics |
| Signed by | The records lead, inside what the administrator gave her |
| Ends | In 12 months, or when she changes jobs |

There's a catch. FAITH is writing its own permission slip. So every draft carries seven labels: already required, new, assumed, taken from habit, evidence, uncertain and likely effects (HH-376). Anything the sources disagree about is left off. The person who signs has to hold that authority already, and only that person can approve or change the working version (HH-312).

After it's signed, FAITH keeps comparing the protocol with the rules, the results and what people really do. It says whether the protocol still fits, still works, is still current and is still worth it (HH-313).

## Four jobs from start to finish

**Doctors' orders (HH-314).** FAITH finds what's unsigned, confirms a signature is still needed, checks the version, finds the right office, sends one request, watches for a reply, escalates when nobody answers and confirms the signed copy in every connected system. The doctor signs. A September 2026 trade report named unsigned orders as a top reason claims wait. Agencies with orders in place were paid in about 14 days, compared with 30 to 45 for agencies chasing signatures (S167).

**Scheduling (HH-315, HH-375).** FAITH compares whole schedules against need, urgency, continuity, orders, preferences, skills, distance, availability, pay, workload and money. Then it sorts each change into one of two piles:

| Coordination | A professional's decision |
|---|---|
| A new time, same clinician, inside what the patient agreed to | Which clinician a patient needs |
| Confirming, reminding, rerouting | Assigning or changing an aide (HH-143) |
| Offering an open shift to people already checked off for it | Skipping, shortening or delaying an ordered visit |
| Finding who's free | Who can safely wait on a short day |

The left side can run by itself inside limits the clinical manager approved. The right side always goes to a person. Counsel still has to say, state by state, how far written limits can stretch, whether a manager can sign for a whole branch, and what counts as a person being meaningfully involved. Money can break a tie between two schedules that serve patients equally well. It can't move a visit a patient needs (HH-090).

**Clinical documentation (HH-316).** The note says left leg and the photo shows the right. FAITH gathers both, says what it can't tell and asks which leg was treated, without hinting. The nurse decides and signs. Every version stays.

**Reimbursement (HH-317).** Nine steps, each with its own authorization:

| Step | Who does it |
|---|---|
| Find a legitimate opportunity | FAITH |
| Decide whether the evidence is enough | FAITH checks the record. A clinician settles anything clinical |
| Prepare the claim | FAITH |
| Evaluate it | A part of FAITH that didn't prepare it |
| Authorize it | A person the agency names |
| Send it | FAITH, once it's authorized |
| Watch the decision | FAITH |
| Reconcile the payment | FAITH when everything matches. A person when it doesn't |
| Fix a discrepancy | FAITH prepares it. Whoever owns that kind of fix approves it |

I had recommended that a person send every claim. You separated authorizing from sending, so the judgment stays with a person and the clicking goes away. Question 12 confirms it: a properly authorized person authorizes each claim, and a material change means asking again (HH-374). That closes the question of a standing authorization for authorizing claims. What counts as material is open (O50). specs/11 follows a claim through nine kinds of event.

**Everything else (HH-318).** The same rules cover clinical, administrative, operational, financial, regulatory, workforce, business development, quality and executive work. registers/ACTION-CATALOG.csv lists 88 home health actions with the usual kind of authority I'd propose for each, when it goes back to a person, who authorizes it, what has to be true first, how to undo it and what proves it landed. You said each one stays subject to its own evaluation, so nothing in it is approved (HH-377).

| Usual kind, proposed | Actions | For example |
|---|---|---|
| Observe, identify or recommend | 2 | Check an assessment for errors |
| Prepare | 10 | Draft wording for a visit note |
| Act after approval | 34 | Send a signature request, ask a patient to confirm a visit |
| Act under standing authorization | 19 | Look up eligibility, move a finding along the agency's route, stop texts when a patient asks |
| People only | 18 | Accept a patient, sign an order, authorize a claim |
| Never | 5 | Sign as a person, change history, listen to a call |

**Eleven came from your texting note** (ACT-61 to ACT-71): asking a new patient to opt in, asking about visits, supplies and refills, offering another time, answering a simple question, carrying a clinician's text, and stopping. You asked for them to run by themselves. They can, once each one has been approved at an agency, words included (HH-526). A patient's stop never waits for anyone.

"Usual" matters there. Moving a visit an hour is routine on Tuesday and a clinical question for a patient who fell that morning, so every row also says when a person has to step in.

**Seventeen came from Question 15** (ACT-72 to ACT-88). Six are for emergencies: sending the approved words, calling her with them, calling several people at once, bringing in the nurse line, telling someone she named, and asking for someone to check on her. The rest carry routine calls, clinicians' confirmations, agency notices, requests to outside offices, handing conversations over, turning off a line nobody's watching and sending what waited through an outage. The last one, listening to a call, is on the never list now. You settled that FAITH learns what was said from the clinical record (Q16-A). None of the others is approved.

An emergency action has to be approved ahead of time or it's no use. That's why five of the six are drafted as standing authorizations with the words fixed in advance. Asking the police to check on someone stays with a person (S308).

## Work that shouldn't exist

Before FAITH automates a task, it asks whether anyone needs it. Automating a report nobody reads only makes more of it. So it looks for the biggest fix first: stop it, combine it with something else, redesign it, and only then automate it (HH-319).

registers/UNNECESSARY-WORK.csv has your fourteen kinds, with what each looks like in an agency, the first question to ask and what has to stay. Some work looks useless and isn't. A second signature may be there because a rule splits two duties. FAITH finds the reason before it suggests ending anything.

**Finding what nobody asked for (HH-320).** FAITH looks for steps that repeat, waits that always end the same way, approvals that never change anything and fixes people invented on their own. For each one it checks whether automation could work, builds the workflow, runs it in simulation, follows the effects through every twin and estimates what it's worth after all its costs. Then a person decides.

**What it does to people's jobs.** If FAITH gives a billing office ten hours a week back, somebody decides what those hours become. Staff will wonder about that before they teach FAITH anything, and lack of staff trust is already the largest gap providers name in adopting AI (S166). Question 12 settles what a person hears when their work changes (HH-394) and counts displaced labor as a cost (HH-380). What staff hear before they teach FAITH, and whether FAITH ever recommends cutting a position, is still open (O46).

## From requested to proven

Your nine conditions, using one signature request (HH-324):

| Stage | What it means here | What proves it |
|---|---|---|
| Requested | The protocol or a person asked for it | The request on record |
| Approved | Someone with authority said yes, now or ahead of time | Name, limits and version |
| Initiated | FAITH started | The attempt, with its own number |
| Transmitted | The fax left | The fax service's report |
| Received | The right office has it | Their system or a person there says so |
| Accepted | They agree it's theirs to sign | A reply or a portal status |
| Completed | The doctor signed | The signed order |
| Verified | The right version is in the chart | The chart itself |
| Proven effective | Nothing is waiting on it anymore | The claim it held up has moved |

A fax report proves transmitted and nothing past it. If the number was wrong, it still says success.

**The claim's rule, for every action (HH-438).** A person authorizes one exact version of a claim, and FAITH compares what's about to leave with that version. Other actions get the same treatment, each with its own idea of what matters.

| Action | What gets sealed at approval | What sends it back to a person |
|---|---|---|
| A claim | Every line, date, code and amount | Any change, until you decide what's material (O50) |
| A signature request | The order's version, the doctor and the office | A newer version, or a new office number |
| A visit change | Patient, clinician, day and window | She's in the hospital, or the clinician changed |
| An authorization request | Service, units, dates and the records attached | A new order, or a record added after approval |
| A message to a patient | The words, the person and the number | She opted out, or the number changed |

**Twelve controls before any connection writes** are in specs/06 (HH-436). Reading, being told, drafting, adding, changing, sending and undoing are separate abilities. A vendor that lets FAITH read a schedule hasn't said anything about changing one (HH-437).

**When FAITH can't tell (HH-325).** Unknown is its own answer. If the line drops after a claim goes out, FAITH doesn't call it sent and doesn't send it again. It asks the payer's system. If that can't answer, a person does, while there's still time.

**When half of it works (HH-326).** The visit moved and the patient's text failed. The patient comes first, so someone calls. Then FAITH lines up the schedule, the route and the visit record, and closes the job when they all agree.

**Seven safeguards on every action (HH-322).**

| Safeguard | The check |
|---|---|
| Patient identification | Two identifiers, every time |
| Data integrity | Nothing changed, cut off or mixed up along the way |
| Authorization | Still allowed right now |
| Execution | Only what was approved, once |
| Synchronization | Every system ends up with the same answer |
| Accountability | FAITH's own name on it, with the name of who approved it |
| Verification | Proof from somewhere other than the part that did it |

**Twenty kinds of trouble (HH-323).** registers/ACTION-TROUBLE.csv takes all twenty from your answer. Each has a home health example, how FAITH notices it, what it does first, who it tells and what proves it's settled.

## What automations do together

One reminder is fine. Nine hundred at 8 am Monday jam the fax line, bury a clinic that gets sixty of them and pull staff into answering replies all morning. Every one of them was correct.

It has happened in another field. In 2012 a trading firm's software sent more than 4 million orders in 45 minutes while trying to fill 212, and the firm lost over 460 million dollars. Ninety-seven internal emails had warned about the error before the market opened (S159).

FAITH checks six things before a batch and while it runs: how many, how often, who's on the receiving end, whether the people and systems there can absorb it, what the actions compete for and what depends on them (HH-327). A patient who gets a text from scheduling, one from nursing and one from intake got three texts from one agency, so FAITH keeps one count for each person across every feature. For patients, federal limits apply too (HH-147).

## Is it worth it?

Your twenty-five criteria are in registers/AUTOMATION-VALUE.csv with where each number comes from and how it can mislead (HH-328).

| Question | Criteria |
|---|---|
| Does it do the job? | Accuracy, reliability, effectiveness, processing time |
| What does it take from people? | Human time saved, oversight, approval burden, employee impact |
| What does it fix, and what does it break? | Errors prevented, errors introduced, repeated work, unintended consequences, patient impact |
| What if it goes wrong? | Regulatory exposure, financial exposure, cost of correction, cost of failure |
| What does it bring in? | Revenue generated or protected, actual expenses reduced, capacity recovered |
| What does it cost to have? | Implementation, execution, maintenance |
| Is it worth keeping? | Return on the investment, long-term sustainability |

Say an automation saves 40 hours a month, and staff spend 30 hours checking it and 15 fixing it. A dashboard would show 40 hours saved. The agency lost five.

FAITH also compares it with other ways to reach the same goal: a better form, a fix at the source, a person, a different vendor or dropping the task.

**Too many approvals, and too few (HH-329).** Clinicians override most drug ordering warnings (S130). And when computer advice is wrong, people follow it into 26 percent more wrong decisions than people working without it (S152). So an approval nobody reads can be worse than none. FAITH watches both ends.

| Sign | What it points to |
|---|---|
| 200 approvals a day, each open for two seconds | Too many. Nobody is reading |
| An approval that has never changed anything | It may not be needed |
| Everything piles up on one person every Friday | The wrong person or the wrong time |
| A risky action with nobody checking the results | Too little |
| Patients or payers find the mistakes first | Too little |

When the evidence supports it, FAITH recommends a better structure (HH-330). If the better structure would give FAITH more authority, the recommendation says so in its first line.

**FAITH does its own paperwork (HH-400).** It gathers the evidence for each key, points out what changed since last time, reuses reviews that still hold, drops steps that never change anything, groups decisions that belong together and sends people only the part that needs them. Two keys and eleven facts should cost the person signing a few minutes. If they cost an afternoon, the design is wrong. specs/08 covers what governing costs.

## Where the law sets limits

| When FAITH | The rule | Requirement |
|---|---|---|
| Changes a schedule | The clinical manager answers for patient and personnel assignments. A nurse or other skilled professional assigns each aide (S131, S133) | HH-143 |
| Compares or assigns staff | Some states regulate software that does this. California's rule turns partly on company size and on whether a person is meaningfully involved (S25, S139) | HH-118 |
| Sends a claim | The agency answers for every claim sent in its name (S129). Since July 2026, Indiana requires a person to review a claim before software submits it to the health plans that law covers (S136) | HH-144 HH-317 |
| Takes work off a leader | The jobs of the governing body, administrator and clinical manager can't be handed off (S131, S132) | HH-145 |
| Prepares a verbal order | Only authorized staff can accept one, and they sign, date and time it (S134) | HH-146 |
| Calls or texts a patient | Limits on number, length, content, consent and opting out (S140, S342). Proof of every yes (S343) | HH-147 HH-191 |
| Talks to patients, or helps with their care | Some states require notice, and at least one bars AI from using a nurse's or doctor's title (S137, S138) | HH-148 |
| Signs in to another system | Every user has its own identity, and activity is recorded (S147) | HH-149 |
| Moves a Medicaid home health visit | The electronic visit record has to match (S141 to S143) | HH-150 |
| Goes down, or something it needs does | A plan to keep critical work going is required (S148) | HH-151 |
| Learns | A medical device function changes itself only inside a plan the FDA reviewed (S151) | HH-152 |
| Finds something urgent | Some states bar automatic calls to 911 (S305 to S307), and warning others about a threat is a professional's decision (S308) | HH-185 HH-186 |
| Comes near a licensed task | Some states say software can't do it alone or stand in for that judgment (S318, S319) | HH-184 |

I'm not a lawyer, and counsel has to confirm each one (DEP22).

## Open

- The actual minimum for each kind of action (O48), and who at Vitalnote holds that key (O51).
- Each of the 88 actions, one evaluation at a time (O11).
- What a patient can change about her own visits (O60), and what FAITH may say to her by itself (O59).
- What counts as a material change to an authorized claim (O50).
- What goes on each agency's list for nights when nobody answers, row by row (O62), and who approves the emergency words (O63).
- Which protections you approve, and who keeps the list (O56).
- What FAITH shows when its work touches someone's job, and what staff hear first (O46).
- Who answers when an automatic action goes wrong (O47).
- What evidence closes each kind of action (O04).
- What each state requires (O25).

## Next to add

- One capability taken through both keys on paper, starting with signature requests.
- One protocol written from draft to retirement in the simulated agency.
- For each source, which of the nine stages it can prove (ASM-27).
- The action catalog reviewed by a scheduler, a biller, a records lead and a clinical manager.

## Requirements that live here

HH-211, HH-212, HH-304 to HH-330, HH-345, HH-359, HH-367 to HH-369, HH-374 to HH-377, HH-400, HH-438. Full text, tests and status are in registers/REQUIREMENTS.csv.
