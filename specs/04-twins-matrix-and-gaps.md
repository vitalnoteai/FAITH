# 4. Twins, matrix, gaps and reimbursement

Living draft, checkpoint 0023. Covers F05, F06 and F08. How options are judged is in specs/09, findings about people in specs/10, money and growth in specs/11, authority in specs/12, FAITH's own twin in specs/13 and the facts underneath all of it in specs/14.

## Settled

- The patient is the source of clinical reality (F05).
- Several digital twins compare with each other continuously (Q05).
- The twins feed a matrix that compares in many directions at once, including three or more factors (Q06).
- Need, evidence, orders, care given, authorization and payment stay separate (F05).
- Universal Gap Intelligence, Minimum Evidentiary Closure, Minimum State Closure and Live Reimbursement Gap Detection are preserved by name (F05, F06).
- Money never sets clinical need or urgency (F06).
- There is no final set of twins, conditions or comparisons. New ones can be added, changed or retired (D18).
- Seventeen conditions stay apart for every applicable decision (D12, HH-045).
- Every conclusion carries its own blind spots (D14, HH-053).
- Every financial recommendation is checked against the whole matrix before anyone sees it (D25, HH-089).
- Every gap comes with a search for the opportunity in closing it (D24, HH-085).
- FAITH has its own Digital Twin, and it takes part in the matrix like the others (D38, HH-331).
- When the picture isn't good enough for a conclusion or an action, FAITH holds there (D39, HH-334).
- FAITH processes everything that applies and uses the least human attention that still gets the result. A finding becomes an alert only when a person is needed (D46, HH-351).
- Evidence carries across shifts, visits, episodes and departments, with its age, and old information never passes for current (D46, HH-353, HH-354).
- Several systems repeating one source count as one source (D51, HH-371).
- Live Reimbursement Gap Detection compares twelve things and feeds all of FAITH's reasoning (D53, HH-378).
- Each agency's information has a twin of its own, linked to all the others (D67, HH-428).
- FAITH knows the difference between something that didn't happen and something it couldn't see. Missing information never becomes a finding about care, a person or the agency (D67, HH-429).
- A mismatch starts a question. It isn't an error until FAITH has checked what each side means (D66, HH-427).
- Every capability always shows one of five states: fully supported, partly supported, degraded, unavailable or waiting for authorization (D73, HH-450).
- Whatever arrives, through any connection, goes through the same triage (D71, HH-443).
- Thirteen things get weighed for every finding and kept apart. There's no risk score and no made-up cutoff (D84, HH-491).
- Every finding gets five answers: what's happening, what isn't known, what's been dealt with, what FAITH can settle and what takes a person (D84, HH-492).
- Nothing FAITH observes is wasted. It feeds the twins and turns up when it matters to another decision (D84, HH-493).
- FAITH looks for danger nobody put on a list (D83, HH-488).
- Communication is part of every twin. The matrix keeps comparing what was expected, said, understood, agreed, written down, what happened and what came of it (D108, HH-599).
- Two things that move together aren't proof that one causes the other (D108, HH-601).

## How the parts work together

Think of a patient on several monitors. Each monitor shows one part of the truth. The clinical judgment comes from reading them against each other: a normal blood pressure means something different when the heart rate is 140 and the skin is cool. The twins are the monitors. The matrix is the reading across them. A gap is the moment two of them disagree.

1. A fact changes anywhere: a visit, an order, a rule, a schedule, a payment.
2. Every twin that depends on it updates and says how sure it is.
3. The matrix compares the affected twins and finds what no longer agrees. Before it calls anything missing, it asks whether FAITH could have seen it from here (HH-429).
4. FAITH decides which kind of gap it is: the evidence is incomplete, the care is incomplete, the authority is missing, the resource is missing, or two sources disagree.
5. It looks for the smallest honest fix. Evidence gaps go to Minimum Evidentiary Closure. Care or operations gaps go to Minimum State Closure.
6. If the fix competes with something else, FAITH first checks whether the conflict is real, then ranks what's left in the approved order (specs/09).
7. Triage decides what happens to it: keep it, combine it, fix it, or tell someone, and whom (HH-352).
8. A person with authority acts, or FAITH does under an authorization that person gave. Authority is checked once more right before anything happens (HH-308).
9. The result comes back as new evidence, and so does whatever can't be confirmed (HH-325).
10. Later, FAITH goes back over what it kept quiet and asks whether any of it mattered (HH-365).

## Triage

**Before the sorting.** FAITH looks up what always has to happen for this kind of finding (specs/16), then weighs your thirteen: how bad, how likely, how soon, whether it can be undone, which way it's moving, what isn't known, how good the evidence is, what's different about this patient, what's already under way, what gets worse if this goes first, who and what is free, what the rules ask for, and what comes of acting or not acting.

They stay apart on purpose. A potassium of 6.8 in a man who feels fine and a cough in a woman who can't lie flat might add up to the same number on somebody's scale. They're not the same patient, and nobody good treats the number (HH-491).

An emergency department sees everyone who walks in. Most people wait, some get treated in a hallway chair, and one goes straight to a room. The skill is in the sorting, and in going back to the waiting room to look again. FAITH sorts every finding the same way.

| Handling | What it means | An example |
|---|---|---|
| Keep it as context | Stored with its facts, shown to nobody | Her daughter is moving away in the spring |
| Test another conclusion with it | Makes FAITH more or less sure of something else | Fewer dressings used than a healing wound would need |
| Watch it | Checked on a schedule, with a line that would change it | Weight up a pound in two days with heart failure |
| Link it | Joined to findings from other people, places or times | Three patients of one new nurse have late notes |
| Use it later | Shapes the next plan with no message today | This doctor's office answers on Tuesdays |
| Show it inside existing work | Waits until the person is already there | At the next visit, ask about the bathroom rug |
| Fix it | Settled inside authority FAITH already has | A duplicate signature request is withdrawn |
| Combine it | Several findings, one recommendation | Six scheduling problems with one cause |
| Assign it | Somebody's job, with a date | A license that expires in 60 days |
| Escalate it | A person has to act inside a window | A first visit is due tomorrow with no nurse |
| Send it now | Waiting could hurt someone | A patient is alone, confused and out of insulin |

These eleven come from your answer. The list stays open (HH-352). registers/TRIAGE.csv has what would change each one.

**Small things that add up.** Weight up a pound. A missed call. A refill that didn't happen. Each one is nothing by itself, and together they look like a patient going into failure on a weekend. FAITH looks for the sum as well as the parts (HH-355).

**One cause, many alarms.** When a feed breaks, 200 charts look wrong at once. FAITH reports the feed. It still keeps each patient's own risk, owner, required notice and deadline in view inside that one report, because one of the 200 may have a visit due tonight (HH-356).

**Every connection, one waiting room.** A new connection can bring thousands of items on its first morning. They all go through this same sorting, so one problem seen by three systems reaches a person once (HH-443, HH-444). FAITH also looks for whether somebody already took care of it. If the doctor's office signed the order in its own portal an hour ago, nobody needs a reminder about it.

**What always has to happen.** Anything that could start a legal duty goes to someone who can act on it, however small it looks, because what FAITH holds may count as what the agency knows (HH-156, S171). For the rest, there are 42 draft protections, each saying which of six duties it carries. None is approved yet (O56, specs/16).

**Is it already handled?** Before FAITH asks anyone for anything, it looks for work somebody already did and asks six questions about it. Was it this risk? Did it come after the risk began? Did it cover all of it? Could that person settle it? Did somebody see it or say so? Is it still true? All six have to be yes. How sure FAITH feels isn't one of them (HH-478).

**Five answers that don't decide each other (HH-516).** Is it worth watching? Worth understanding? Worth telling someone? Worth doing something about? Worth a person dropping everything? A daughter moving away in the spring is a yes to the first one only. A fax to the wrong office that got shredded in ten minutes needs telling, and there's nothing left to do.

**Small things nobody asked about (HH-488).** Here's one patient, made up. She takes a blood pressure pill. She switched to a salt substitute because her sister told her to. She's had a stomach bug for two days, and Tuesday's lab got put off. Any medic can see where her potassium is going. Each piece sits in a different place, and no list has a line for it. FAITH looks for five kinds of danger like that: new ones, links nobody drew, harm that builds up, fixes that fight each other, and small things that add up.

## What FAITH keeps, and for how long it's true

A medication list from March can point you to a question. You still don't give a drug off it. Everything FAITH keeps carries seven facts: where it came from, how reliable that source has been, what it's relevant to, how uncertain it is, how old it is, the situation it was true in, and when it expires or gets checked again (HH-354).

Context follows the patient and the work across shifts, visits, episodes and departments. Use is another matter. Each person and each purpose gets only what it needs, even when FAITH holds more (HH-353, HH-159).

**Four voices or one?** The hospital, the referral, the chart and the pharmacy all list the same dose, and it's wrong, because three of them copied the first. That's one source heard four times. FAITH traces each fact to where it was first written and counts copies once (HH-371).

## Twins to start with

Your answer settles that there's no fixed number. These five are a proposed starting point, and the design has to accept more without a rebuild (HH-068). The starting set still needs your review (O06).

| Family | What it holds | What Question 8 adds | What Question 9 adds |
|---|---|---|---|
| Patient | Needs, choices, goals, care, documentation, outcomes | Referred patients who aren't admitted yet, and those who were declined, delayed or redirected | Nothing about money. A patient's expected margin stays out (HH-090) |
| Governing | Rules by date, place, payer and person | Six kinds of guidance kept apart, now eight, and which ones anchor a judgment | Who has a duty to report, how fast and to whom. Limits on referrals, deals and shared advice |
| Enterprise | People, roles, branches, workload, skills, resources | Every objective with its purpose, leadership at each level, real and assumed limits, hidden work | Who answers to whom, ownership, delegated authority, conflicts of interest, and whether oversight works |
| Financial | Cost, coverage, claims, payment, obligations | Costs that were postponed, opportunities given up, money that may have to go back | Contracts, cash, capital, cost to serve each payer, and what FAITH itself has cost and earned the agency |
| Outside world | Referral sources, market, transport, community resources, competitors | Comparable organizations, unmet need, where declined referrals went | Market demand, possible partners and purchases, and what the agency does better than anyone nearby |

**A sixth is settled: FAITH itself (D38).** Question 8 pointed at a twin of FAITH's own knowledge, and Question 9 added its bias, cost and value. Question 11 makes it a full twin: what FAITH was designed to do, can do, has proved, may do, is doing, has failed at, doesn't know, depends on, costs and causes. specs/13 describes it.

**A seventh is settled: what each agency's systems can and can't show (D67).** You asked me to decide whether this belongs in a twin of its own or inside the ones we have. I made it its own, one for each agency, for five reasons.

1. It's about something different. The other twins describe patients, rules, people, money, the market and FAITH. This one describes the agency's sources of information.
2. Every other twin has to ask it the same thing: could I have seen this?
3. It covers systems FAITH isn't connected to, which FAITH's own twin has no reason to hold.
4. It lasts when FAITH changes. A rural county with no hospital notices stays that way through any update.
5. Keeping "can FAITH do it" apart from "can anyone see it from here" shows which one is the real problem. Mixed together, a missing feed looks like a weak product, and a weak product hides behind a missing feed.

It's yours to overturn. registers/INFORMATION-TWIN.csv has the nineteen things it tracks, in your order.

**Does communication need a twin of its own?** You asked me to work that out in Question 15 (D108). I say no, for four reasons (HH-600).

1. A twin is about something: a patient, an agency, a payer, FAITH. Communication is what passes between them. A neuro exam tells you a great deal, and it isn't a second patient.
2. It would copy the people. A communication twin would need its own Mary, its own Dana and its own Thursday visit, and copies drift apart.
3. Every question you listed needs the other twins anyway. Whether shaky confirmations cause missed visits is about visits and patients.
4. One part really is new: a record of who promised what to whom. Every twin reads the same one (REC-22).

So each twin holds what it was told and what it believes, and FAITH's own twin holds how well FAITH communicates.

| Twin | What communication puts in it |
|---|---|
| Patient | What she's been told, what she understood, what she agreed to, what she asked for, and how to reach her |
| Workforce and organization | Who has which promise, who's covering, what each person is carrying, and where handoffs drop |
| Information environment | Which channels work right now, and which contacts the record doesn't show yet |
| Revenue | Which dollar is waiting on whose answer, and how long is left |
| Compliance | Who had to be told, by when, and the proof |
| Outside world | How each doctor's office, hospital and supplier really answers |
| FAITH itself | What it said, what it read wrong and what it cost people to hear from it |

**What would change my mind.** Run the same simulated month both ways. If a separate twin finds something the others miss, it gets built. You can also just overturn me.

One more is worth testing as a twin of its own:

- **Decisions.** What was known, predicted and chosen, compared with what happened. Question 9 adds the finding, the answer to it and each step it took. Question 11 adds who authorized each action, under what limits and what was true at the last check.

**What Question 11 adds to the other five.** Patient holds what each person agreed to, down to texts and calls. Governing holds which actions are never allowed and which ones need a person in each state. Enterprise holds who can approve what, who covers for them and which jobs lean on FAITH. Financial holds what each automation costs and returns. Outside world holds the health of the systems FAITH depends on.

**Conflict to settle at consolidation.** Version 0.4 reserves the name Digital Twin for the patient's prospective model and calls everything else a supporting model. Your answers to Q05 and Q08 govern, so the prospective patient model is one twin among several.

## Seventeen conditions, one patient

A woman with heart failure gets home from the hospital Friday at 4 pm, and the referral arrives the same hour.

| Condition | In this case |
|---|---|
| Actual | She's short of breath tonight and sleeping in a chair |
| Documented | The referral says stable |
| Verified | The hospital confirms her discharge weight and medicines |
| Unknown, missing, conflicting | Nobody knows if her daughter can help. Two medicine lists disagree |
| Required and necessary | A nurse visit by Sunday at 4 pm. Her weight and medicines checked sooner |
| Authorized and permissible | The order covers nursing. Her plan approved three visits. A nurse has to make the first one (S03) |
| Expected | Seen by Saturday, she should settle at home |
| Predicted | With today's staffing, the first visit lands on Monday |
| Desired | She wants to stay home and sleep in her own bed |
| Currently attainable | The on-call nurse can see her Sunday morning |
| Potentially attainable | Saturday morning, if a second on-call nurse is added |
| Optimal | A call tonight, a visit Saturday morning and medicines settled the same day |
| Sustainable | A weekend rotation staff can keep up all year |
| Alternative or counterfactual | The sister branch takes her. Looking back, what a call on Friday would have changed |
| Realized | Seen Sunday at 10 am, water pill corrected, no hospital stay in 30 days |
| Residual | Her daughter still hasn't been taught the warning signs |
| Emerging | Third Friday evening referral this month from that hospital with the wrong medicine list |

A finding about a person isn't one of these conditions. Found, answered, looked at again, moved up, acted on and checked are steps in a piece of work, and they sit beside the conditions (specs/10).

Mixing any two of these causes real errors. If documented passes for actual, nobody calls her tonight. If currently attainable passes for potentially attainable, nobody asks for the second nurse.

The seventeen sort into four kinds, which keeps the model simple without losing any of them. The 46 terms in PROPOSALS.md fit the same way.

| Kind | Conditions | Where it belongs |
|---|---|---|
| A situation | Actual, required and necessary, authorized and permissible, realized | Stored in a twin with a date |
| How sure we are | Documented, verified, unknown or missing or conflicting | Attached to each fact |
| A possible future | Expected, predicted, desired, currently and potentially attainable, optimal, sustainable, alternative | Kept apart from facts, always labeled |
| A comparison | Residual, emerging | Worked out from the others |

The sorting is a working idea. The seventeen conditions are settled.

## What FAITH can see, and what it can't

A pulse oximeter that reads nothing on a cold finger hasn't told you the patient has no oxygen. It told you about the finger. Good clinicians know which one they're looking at before they act. Most software doesn't, and it writes down a missed visit because a tablet never synced.

When something FAITH expected isn't there, it gives one of three answers (HH-429):

| Answer | What has to be true | Example, made up |
|---|---|---|
| It didn't happen | The source was working, complete and on time, and something separate agrees | No visit on Tuesday. The schedule, the visit record and the patient all say so |
| It's waiting | FAITH knows where it is | Four visits are on a tablet that hasn't synced since 9:10 |
| It couldn't be seen from here | No source that would show it is connected, working and allowed | She went to a hospital that doesn't send notices |

Only the first one can lead to a finding about care, a person or the agency. The other two lead to a question or a phone call.

**A payer reads it differently, and FAITH says both.** Medicare treats what isn't written as unsupported. So FAITH can say "we can't tell whether this happened" about the care and "the record doesn't support billing it today" about the claim, side by side (HH-446).

**What a gap costs.** When a source slips, FAITH names what that weakens, which patients and staff it touches, where else the answer might be and what would get better information (HH-430). Hospital stays, for one, show up in notices, in claims and in what the family says.

### Five states for every capability

Two twins decide it together. FAITH's own twin knows what FAITH can do and has proved. The agency's information twin knows what can be seen right now.

| State | What it means |
|---|---|
| Fully supported | Everything it wants is there, on time and checked |
| Partly supported | It has the least it needs, and something that would make it better is missing |
| Degraded | It normally has what it needs, and something is late, thin or failing right now |
| Unavailable | It has less than the least it needs |
| Waiting for authorization | The information or the action could be reached, and somebody hasn't said yes |

For each of the 107 capabilities, registers/DATA-DEPENDENCY.csv says the least it can work with, what full strength takes, where else to look, how late is too late and how the information gets checked (HH-449).

## A mismatch starts a question

You gave the example: a patient who needs two people to transfer can still walk alone once she's standing. I had called that a contradiction. It isn't, and CMS scores the two separately (S202, S203).

So when two sources seem to disagree, FAITH works through this before it uses the word error (HH-427):

1. Do both items mean the same thing? Walking and getting up don't.
2. Were they true at the same moment? A bad morning and a good afternoon can both be real.
3. What do the assessment rules say about scoring it?
4. What does this patient's own record show over the last few visits?
5. Is one of them a copy of something older?
6. If it's still unclear, who could settle it with one question?

The answer is one of three: they truly conflict, they're both true, or there isn't enough to tell. Which source governs depends on the question being asked (specs/14).

## Matrix comparisons

Every comparison carries its subject, time window, units, rule version, sources, completeness, uncertainty, method and the action it supports. These four answers have to look different on screen: a true zero, missing evidence, does not apply, and in conflict.

Comparisons that matter most in home health:

- Visits ordered against scheduled, done and documented.
- Two patients, one nurse, one hour.
- What the assessment says against what the notes and the patient say.
- A signed order against the version now in force.
- What care supports against what the record supports and what the payer will accept.
- One branch's gain against the work it moved to another team.
- A leader's priority against the purpose it was meant to serve.
- Three or more conditions that each look fine and add up to trouble, such as a new nurse, a long drive and a payer that caps visits.
- Patients accepted against patients declined.
- What staff say is happening against what the record says.
- What FAITH predicted against what happened.

Question 9 adds these:

- A finding against the answer to it, and both against what followed.
- The same facts with a different person, rank or contract. The finding shouldn't move (HH-069).
- What was reported upward against everything on record.
- Concerns raised against concerns decided.
- Changes to someone's schedule or pay before and after they spoke up, beside similar staff (HH-141).
- What a payer pays against all the work it causes.
- A leader's reasons at the time against whether those reasons still hold (HH-092).
- Chances taken against chances passed up.
- Value FAITH projected against value the customer verified.

Question 11 adds these:

- What FAITH is allowed to do against what it has proved it can do (HH-332).
- What FAITH did against what the other system shows (HH-325).
- What was true when someone approved an action against what's true right now (HH-308).
- All the automatic actions due this hour against the people, phone lines and systems that have to absorb them (HH-327).
- How work gets done with FAITH against how it would get done without it (HH-337).
- An automated task against every other way to reach the same goal, including dropping it (HH-328).
- FAITH's rating of itself against what an outside check found (HH-338).

Question 12 adds these:

- What FAITH kept quiet against what happened later (HH-365).
- The organization with FAITH against how people did it before, and against doing nothing (HH-350).
- What's required this week against the people and hours there are (HH-384).
- Work FAITH finished against work it handed back (HH-372).
- What people could do by hand today against what depends on FAITH (HH-388).
- Several systems that agree against where each one got the fact (HH-371).
- What each message asked of a person against what it changed (HH-364).

Question 13 adds these:

- What should have arrived against what did, by branch, person and day (HH-428).
- What each connection promised against what it delivers (HH-416).
- What FAITH would have said on time against what it said late (HH-433).
- What a capability needs against what can be seen right now (HH-450).
- What an agency can't see against what that costs, in care and in money (HH-447).
- What left FAITH against what a person authorized (HH-438).
- The same month under different information conditions (HH-470).

Question 14 adds these:

- When a danger began against when somebody last dealt with it (HH-481).
- What each fix was for against what's wrong now (HH-478).
- The latest useful start against who could really start by then (HH-494, HH-498).
- All the urgent work against all the people, hour by hour (HH-500).
- Problems handled against problems that stopped happening (HH-520).
- What FAITH told people, kept quiet and missed, against what came of each (HH-510).

The patient line adds these:

- What she told us against what every system says: a new bottle, a fall, a night in the emergency room (HH-534).
- The visit time she was last told against the time the clinician and the chart have (HH-532).
- What should be left in her supply closet against what she says is left (HH-527).
- Patients who text against patients who don't, on missed visits, supplies and refills (HH-535).

Question 15 adds these:

- For each responsibility: expected, said, understood, agreed, written down, what happened and what came of it (HH-599).
- What each person was last told against what's true now (HH-598).
- Promises made against promises kept, by who, when and what got in the way (HH-541).
- Who the schedule says is covering against who really answered the last test (HH-591).
- What FAITH said about tomorrow against what happened (HH-565).
- How people were reached against how fast they answered, by language, hour and payer (HH-603).

Question 16 adds one more: a contact with a patient against the note about it (HH-231, HH-911). A call with no note is a gap like any other, and FAITH never reads an empty chart as nothing happened (HH-429).

The matrix also searches for changes that would help several objectives at once, including ones nobody asked about: a duplicate form, an idle afternoon in the next territory, a handoff that adds two days (HH-041).

**Seven answers, one responsibility.** Everyone agreed Mary's visit would be Thursday. Dana meant this Thursday. Mary meant next Thursday, after her daughter gets back. Nobody lied and nobody forgot. Here's what the matrix sees on Tuesday (HH-599):

| Expected | Said | Understood | Agreed | Written down | Happened | What came of it |
|---|---|---|---|---|---|---|
| Two visits this week | "See you Thursday" | Not known | Yes, both of them | Thursday the 7th | Not yet | Not yet |

The third box is the one people skip. FAITH leaves it as not known until something shows it: she says it back, or what she does next fits. Here she told Luis on Monday that her daughter gets back Wednesday the 13th and she wants her there Thursday. That doesn't fit the 7th, so somebody asks before anyone drives.

**Your five questions about communication (HH-601).** Each one is a lead. I looked for what's already known outside.

| You asked whether | What I found | What else could explain it | How to test it |
|---|---|---|---|
| Shaky confirmations lead to missed visits | In seven clinic trials, 78.6 percent kept an appointment after a text and 67.8 percent without one (S354). Those weren't home visits | Patients who don't answer may be sicker, or already in the hospital | Confirm every visit three ways, starting branches at different times |
| Scheduling practices lead to hospital stays | Dementia patients who saw the most different nurses had higher odds of going back to the hospital (S44). So did diabetes patients first seen on days 3 to 7 (S45). Both studies watched and didn't assign anyone | Sicker patients have messier schedules | Compare similar patients, then steady the schedule in one group |
| Slow doctors' offices lead to lost payment | Agencies with orders in place were paid in about 14 days, and 30 to 45 when they had to chase signatures. That came from people a trade paper interviewed (S167) | Late requests from our side look just like slow offices | Follow each held claim back to the day we asked |
| Repeated supply requests show an inventory problem | Nothing outside | The wound's getting worse, the order is too small, or the supplier ships short | Split them by item, by supplier and by patient |
| Communication failures lead to burnout | Home health nurses with the biggest swings in daily visits were more likely to quit (S398, S399). Nothing I found ties it to messages | Heavy caseloads cause both | Follow late messages and quitting by team, and change one at a time |

For each one FAITH answers your six: what's happening, why it may be, who it touches, what it costs, what could be done, and whether doing it helped.

**Eight checks on financial advice.** Before a financial recommendation leaves the matrix, it's compared across clinical, regulatory, ethical, operational, workforce, patient, financial and strategic effects. If any check fails, the advice is held with the reason. The questions are in specs/11.

**FAITH is one of the things compared.** When a branch improves or slips, FAITH's own work is one of the possible causes, and it's tested like any other. What FAITH costs and earns for Vitalnote sits in its twin too. Nothing about a customer's price or contract reaches the part that makes findings (HH-302).

**A gap can be an opening.** Universal Gap Intelligence compares what is, what's needed and what's recorded, in both directions. An opportunity is the distance between what's happening and what could happen, so it uses the same comparison. The meaning of the term doesn't change.

## Live Reimbursement Gap Detection

For every payment obligation it answers five questions, in this order:

1. What does the care actually given support?
2. What does the record support today?
3. What could an honest clarification change?
4. What do the payer's terms predict?
5. What was submitted, decided and settled?

**Twelve things it compares, all the time (HH-378).**

| What's real | What's written and allowed | What's paid |
|---|---|---|
| The patient's actual circumstances | Documentation | Reimbursement eligibility |
| Clinical evidence | Orders | Submitted claims |
| Medical necessity | Services authorized | Payment received |
| Services delivered | Coverage requirements | Possible repayment |

The left column decides. What the patient needed and received sets what payment can be supported. A perfect chart for a visit that didn't happen supports nothing (HH-381). What it finds goes everywhere FAITH reasons, workflow changes and staffing included. The eleven kinds of finding and what an improvement really costs are in specs/11.

**The same six questions work for money (HH-503).** Billing corrected a claim in March, and April's claim has the same mistake. The March fix was real, and it doesn't touch April. A note amended on Tuesday can't answer a question that came up Wednesday. And the window isn't the filing limit. It's the filing limit less the time to get the answer, fix the claim, get it authorized and have it accepted, with room for one rejection (HH-494).

**It checks itself for bad incentives.** If FAITH's own questions keep nudging charts toward higher payment, or its advice slowly moves visits toward the number that pays, FAITH has to see that and say it (HH-381).

Rules:

- It finds overpayment and unsupported charges as readily as underpayment. A possible overpayment starts a tracked clock (HH-132).
- Shared limits, refunds and offsets are counted once (HH-026).
- Unknown amounts stay unknown (HH-027). FAITH says what's missing, where it might be and whether an allowed connection could get it (HH-446, specs/11).
- Pre-claim review is its own state between documentation and claim where it applies (HH-114).
- The dollar effect never appears beside a clinical question (HH-025, RSK-11).

## Open

- The rest of the starting set of twins, and who approves a new one (O06). FAITH's own and the agency's information are settled.
- How the matrix scales and when it stops at a lead instead of a conclusion (O07).
- Limits on clinical guidance (O08).
- What each role sees of a payment gap, and when (O09).
- Which protections you approve, and who keeps the list (O56).
- How sure FAITH has to be before it raises a danger nobody listed (O07, O38).
- How long context is kept (O37).
- How much of one customer's market the matrix may use when another customer competes there (O44).

## Next to add

- One worked case through every twin, using Case 014 from Edition 4 and the heart failure patient above.
- The exact closing evidence for the ten most common gaps (O04).

## Requirements that live here

HH-006, HH-007, HH-010 to HH-012, HH-019 to HH-027, HH-041, HH-045, HH-053, HH-116, HH-202, HH-351 to HH-356, HH-371, HH-378, HH-381, HH-427 to HH-430, HH-443, HH-444, HH-450, HH-493, HH-599 to HH-601. Full text, tests and status are in registers/REQUIREMENTS.csv.
