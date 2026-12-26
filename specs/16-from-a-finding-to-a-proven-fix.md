# 16. From a finding to a proven fix

Living draft, checkpoint 0018. Covers F05, F07, F08, F10 and F12, and it governs the whole product. It comes from Question 14. What happens when nobody answers is specs/19. Triage and the twins are in specs/04, people and escalation in specs/02, accountability in specs/10 and FAITH's own twin in specs/13.

## Settled

- For every condition it finds, FAITH works out what always has to happen and sees that it does (Q14-A, HH-477).
- How sure FAITH is never counts as proof. Earlier work counts only when it reaches this risk (Q14-A, HH-478).
- FAITH finds out what it can before it asks a person, and never delays care to do it (Q14-A, HH-479).
- Every agency starts with the same minimum protections. It can add to them or tighten them, never loosen one (D82, HH-483, HH-484).
- The protections cover the seventeen kinds of risk you named, and that list stays open (D82, HH-485).
- When a rule says someone has to be told, they're told (D82, HH-487).
- FAITH looks for danger nobody listed, and can raise protection by itself. It can't lower it (D83, HH-488, HH-489).
- Thirteen things get weighed and kept apart. No score, no made-up cutoff (D84, HH-491).
- Time is counted backward from the result, with room for a second try (D85, HH-494).
- Too much urgent work for the people there is one emergency for the whole agency (D86, HH-500).
- People see the few things that need them. FAITH works on why there were so many (D87, HH-501, HH-502).
- Nine facts separate a message that was made from a problem that's proved fixed (D88, HH-505).
- FAITH is never the only judge of its own safety (D89, HH-514).
- None of the protections is approved yet (D91, HH-519).

## The question changed

I had asked what should always reach a person. You asked what should always happen.

In an emergency department, nobody's job is to make sure a potassium got phoned in. The job is to keep her heart from stopping. The call is one piece of that, along with the EKG, the calcium, the repeat lab and somebody asking why it was high in the first place. A department that only tracked calls could have a perfect record and a dead patient.

So a protection doesn't say "alert." It says what has to be true at the end and which of six duties it carries on the way there: report it now, know about it, say you have it, have someone qualified judge it, fix it, prove it's fixed (HH-486).

## How one finding moves

```mermaid
flowchart TD
  A[Something is found] --> B[What always has to happen?<br/>Protections and their duties]
  B --> C[Find out first<br/>while the clock runs]
  C --> D{Does earlier work<br/>reach this risk?}
  D -->|All six yes| E[No new task.<br/>A required notice still goes]
  D -->|Any no or can't tell| F{Can FAITH settle it<br/>inside its authority?}
  F -->|Yes| G[FAITH does it]
  F -->|No| H[One named person who can,<br/>by the latest useful start]
  G --> I[Follow the problem to proof]
  H --> I
  E --> J[Look at the whole group:<br/>what keeps causing it?]
  I -->|Fixed and proved| J
  I -->|Failed, came back,<br/>nobody there, or undone| C
  J --> K[A change that stops it]
```

## Does the fix reach the problem?

You caught me on this. My example said a daughter was clearing out old bottles and FAITH was 97 percent sure she had it handled. She'd handled something else.

It's the same mistake as charting that you treated the patient's pain when what you treated was somebody else's fever. So FAITH asks six questions about any earlier work. All six have to be yes. Can't tell counts as no.

| Question | The daughter threw out old bottles | A nurse sorted it out Thursday morning, after Monday's fill | The second pill was filled Friday |
|---|---|---|---|
| Is it this risk? | No. Those were old medicines | Yes, both blood thinners by name | Yes |
| Did it come after the risk began? | Yes | Yes. Filled Monday, fixed Thursday | No. The nurse came first |
| Does it cover all of it? | No. Both new pills are still there | Yes, both bottles and the organizer | No |
| Could that person settle it? | Not a choice between two prescriptions | Yes. She reached both prescribers | Yes, for what was there Thursday |
| Did somebody see it or say so? | No. FAITH worked it out | Yes, it's in her note | Only for Thursday |
| Is it still true? | It never was | Yes. No new fill since | No |
| **Answer** | **Not handled. A clinician hears** | **Handled. No new task** | **Open again, and it says why** |

Two times matter for each side: when the danger started and when FAITH heard about it, when the fix happened and when FAITH heard about that. News from Monday that lands Thursday afternoon can still be old news. Only the times things happened decide it (HH-481).

The shared record for this is called Earlier work (REC-14). It holds the six answers with their evidence, so anyone can see why FAITH let something rest.

## Finding out first

Every kind of problem has a written list of what FAITH finds out before it asks anyone (HH-480). Yours is the one for medicines. Drafts for every protection are in registers/PROTECTIONS.csv.

| Kind of problem | What FAITH tries to learn first |
|---|---|
| Two medicines that may clash | Which ones, why each was prescribed, whether they go together, whether one replaces the other, when each was prescribed and filled, what she's taking, who manages them, whether the prescribers know, whether someone qualified has sorted it out since, how long is left |
| A visit that may be missed | Whether it was made and hasn't synced, who else could go, what this visit was for |
| A claim that may be wrong | The visit, the order and the payment side by side, and every other claim with the same cause |
| A patient nobody can reach | Whether the hospital has her, who saw her last, who has a key |
| A note that doesn't match | A late sync, a wrong clock, a correction made openly, what the item really means |

**Don't wait for the feed.** Several home health charts can already ask a national network what a patient has had filled, with the date and the pharmacy (S337 to S341). It runs about a day behind pickup, and it answers when somebody asks. So one look at admission misses the refill in week three, and even a daily notice can lose to a pill that's taken twice a day. FAITH asks again on a schedule and after any hospital stay or new prescriber. When the next dose is close, the fastest source is still a person looking in the organizer.

**Or ask her.** She's the first to know when a new bottle comes in the door. The patient line can ask on a Friday morning whether anything's new, and her answer starts the medicine check (HH-534, specs/17). It won't catch everyone. It costs one text, and it needs no pharmacy network.

Three limits hold it back. FAITH looks only where it's allowed to. Calling a patient or an outside office takes its own permission. And the clock never stops for FAITH's sake: at the latest useful start it speaks with whatever it has, gaps included (HH-479, HH-496).

## The time that's really left

**Latest useful start = when the result is needed, minus finding someone, telling them, looking into it, orders, travel, supplies, doing it, and a second try.**

It's how you'd plan a transfer to a cath lab. Nobody plans from the moment the artery has to be open. You plan from there back through the helicopter, the packaging, the accepting doctor and the chance that the first crew can't fly.

An example, made up. Her next Eliquis is at 8 p.m.

| Piece | Minutes, slow end |
|---|---|
| Find a nurse who can act | 20 |
| Explain it and get a yes | 5 |
| Call the daughter about the organizer | 15 |
| Get an answer from a prescriber | 60 |
| Drive there | 40 |
| Supplies | 0 |
| Reset the organizer | 20 |
| Room for a second try | 45 |
| **Total** | **205** |

So the latest useful start is 4:35 p.m. If the news lands at 3:10, somebody has to hear within 85 minutes. A warning at 7:59 would be on time by the clock and worthless to her.

Rules for the software:

- Use the slow end of every range. Learn the ranges from this agency's own history, and call them guesses until there is one (ASM-47).
- Pieces that can run side by side do. A second try never gets cut to make the numbers work.
- Work it out again whenever anything changes: a call-out, a closed office, snow, a new dose time (HH-495).
- Show what's lost at each step of waiting, in words.
- When it's already too late, say so. Then change the goal to what can still be saved.

## More urgent work than people

Thirty urgent problems and room for ten. You wouldn't run a bus crash as thirty separate patients who each deserve your full attention. You'd call it, send for more crews and make sure nobody lies there untagged.

FAITH does the same (HH-500):

1. Check that it's real. Some of the thirty may already be handled, and some can move without harm.
2. Say it once: this is an emergency for the whole agency, here's what's short and here's when the first window closes.
3. Set at least two whole plans side by side. For each one, show who gets help now, who waits, what keeps each of them safe meanwhile and what's lost for good.
4. Ask for what would change the picture: another branch, a contractor, a leader who can see patients, a county emergency office.
5. Keep all thirty names in sight until each one has an ending.

There's no score. FAITH puts the work in order by asking what can't be undone if it waits, when that happens, whether help would change it and what the help takes. Then it says that out loud, and leaders choose. Danger to a person always comes ahead of money (HH-025).

| | Plan A | Plan B |
|---|---|---|
| Who's helped now | The six who could be hurt tonight, then four with a dose due | The six tonight, then the four nearest each other |
| Who waits | Twenty, three of them past a deadline | Twenty, one of them past a deadline |
| What keeps them safe | A call within two hours, and a neighbor for the two who live alone | The same calls, with one nurse on the phone all evening |
| Lost for good | One wound sets back about a week | A new patient goes to another agency |
| What would change it | Two more nurses by 6 | One nurse by 8 |

I'm proposing three names for strain, agreed ahead of time: normal, stretched and crisis (PRP-16, HH-217). Hospitals plan for disasters this way (S327). Who gets to call it, and what changes then, is open (O58).

## The message and the problem are two things

| | About the message | About the problem |
|---|---|---|
| Facts | Made, delivered, received, acknowledged | Accepted, investigated, acted on, resolved, proved to have worked |
| What it shows | Someone was told | Something changed |
| Who can prove it | The phone, the screen, the person | Evidence from outside whoever did the work |

A problem can be solved over the phone while its message sits unread, and a message can get a thumbs up while the problem gets worse. FAITH follows the problem (HH-505, HH-506).

**Four signs that it isn't over** (HH-507):

| Sign | What FAITH does |
|---|---|
| The fix was done and nothing changed | Opens it again with everything already tried. It won't send the same fix a second time and hope |
| Nobody can be reached | Moves up before the window closes, calls side by side when time is short, and shows who was tried. When the route runs out, it uses every step the agency agreed to ahead of time (specs/19) |
| It came back | Looks for the cause, along with every other time it happened |
| Something new undid the answer | Rechecks everything that was built on it |

**Who's next** depends on four things together: the real chain of command, who has room, what the rules ask for and how much time is left (HH-508). With twenty minutes left, FAITH skips the steps that can't finish, where policy allows it, and says which ones.

## What always has to happen

There are 42 draft protections: my first twelve, one of them split in two, 26 that I'd left out and three from Question 15. Each has been through your ten checks in registers/PROTECTIONS.csv. A rule requires 21 of them, a rule requires part of 17, two are law in some states, and two come from decisions you've already made. **None is approved**, and software isn't allowed to load one that isn't (HH-519).

| Protection | Does a rule require it? | What sets the clock |
|---|---|---|
| **Danger to a person** | | |
| PRO-01 Someone could be badly hurt before anyone would find out in time | Partly | The harm itself. Minutes or hours |
| PRO-02 Signs of abuse, neglect or someone using a patient for money | Required | Now, or the state's limit |
| PRO-14 A patient nobody can reach | Partly | Hours, set by what she's at risk for |
| PRO-15 A critical result nobody has acted on, or a test that never came back | Partly | The result. A dangerous one is now |
| PRO-16 A patient who talks about dying or suicide, or threatens someone | Partly | Now |
| PRO-17 Something a patient can't go without is running out or has stopped | Partly | The day it runs out, minus delivery |
| PRO-28 An infection that could spread | Required | Before the next home on that route |
| PRO-29 A hazard in the home | Partly | Set by the hazard |
| PRO-31 A death or serious injury a device may have had a part in | Required | 10 work days. Others checked today |
| PRO-32 A recall that reaches a patient | Partly | The notice |
| PRO-37 A disaster, a power loss or an evacuation | Required | While roads are open |
| PRO-40 A message that could mean an emergency | Partly | Seconds for the words. The agency's own limit for a voice |
| **Care that isn't going right** | | |
| PRO-03 A change in a patient's condition that should change the plan | Required | How fast she's changing |
| PRO-04 A serious problem with a patient's medicines | Required | Her next dose |
| PRO-05 Ordered care that won't happen in time | Required | The end of the ordered day |
| PRO-18 A treatment that isn't working | Required | Before the next round of the same treatment |
| PRO-19 A patient goes into the hospital or comes home, and nobody here knows | Partly | 48 hours, sooner if a medicine changed |
| PRO-20 Care given without a valid order | Required | Before it's given again |
| PRO-21 Someone giving care who isn't allowed to | Required | Before their next visit |
| PRO-30 A caregiver who can't go on, or isn't there | Partly | The first thing the plan needs them for |
| PRO-33 A serious event nobody expected | Required | People first, then days |
| **Money and the truth of the record** | | |
| PRO-06 Money that may have to go back, in any amount | Required | 60 days from when it's identified |
| PRO-08 Signs that a record or a claim isn't true | Partly | The same day, and before any claim built on it |
| PRO-35 An official letter with a clock that nobody has opened | Required | The date on the letter, minus the work |
| **What patients and staff are owed** | | |
| PRO-07 Work that may not have been paid | Required | The next payday |
| PRO-10 A deadline set by law or contract that's about to be missed | Required | The date, minus the work left |
| PRO-11 A complaint from a patient or family | Required | The agency's policy, or now if there's danger |
| PRO-13 A person who says FAITH is wrong about them | Your decision | A first answer the same day |
| PRO-22 Losing care without the notice she's owed, or for a reason the rules don't allow | Required | Two days before care ends |
| PRO-23 A patient's choice that isn't being followed | Required | Before the next visit |
| PRO-24 A group of patients getting less than others for no clinical reason | Partly | Before the next round of decisions |
| PRO-25 A worker in danger on the job | In some states | Now, or before the next visit there |
| PRO-26 An employee killed or badly hurt at work | Required | 8 or 24 hours |
| PRO-27 Retaliation against someone who spoke up | Required | Before the change takes effect |
| PRO-42 Something a patient was promised that nobody has | Partly | The day it was promised for |
| **Information and systems** | | |
| PRO-09 Patient information somewhere it shouldn't be | Required | Now. 60 days is the outer limit |
| PRO-34 Two people's records mixed together | Partly | Before the next dose, visit or claim |
| PRO-36 A cyberattack or outage that care depends on | Partly | Before the next dose or visit that needs it |
| PRO-41 A way in that nobody's watching | In some states | Before the wait hurts anyone already in it |
| **The agency and FAITH** | | |
| PRO-12 FAITH broke a limit, reached someone with a mistake, or lost sight of something it watches | Your decision | Now for harm. Before the next decision for a blind spot |
| PRO-38 Not enough people for what's urgent | Partly | Before the first window closes |
| PRO-39 The agency itself in trouble | Partly | The lapse date, minus the fix |

**Up, never down.** FAITH can raise protection by itself when things get worse. That means it looks more often, tells someone sooner or holds itself back. It doesn't mean stopping anyone else's work, because that takes a person's yes. Whatever FAITH raises, a person can bring back to normal. Nobody can bring it below the minimum (HH-489).

**The list gets tested too.** For each line, FAITH keeps what it caught, what got past it and what it cost people in time (WM-107). It proposes changes. People make them (HH-490).

## What keeps causing it

Every nurse knows the shelf that never has the right catheter. Somebody finds one down the hall, the patient gets it, and nobody ever fixes the shelf. In one study, nurses solved 92 percent of the problems they ran into on the spot, so the cause stayed put (S330).

FAITH looks at the whole group, the handled ones included (HH-502). For your 47 medicine problems it would ask what they share, what they cost, what they did to patients, which steps feed them and what would stop them. Then it lists changes with the strong ones first (S328):

| How strong | What it does | Example, made up |
|---|---|---|
| Strong | Takes the cause away | The hospital sends one list, and it says what was stopped |
| Middle | Makes the right thing easier than the wrong one | The old refill cancels itself when a new blood thinner is filled |
| Weak | Counts on people to remember | A reminder, a class, a new policy, a second signature |

Most of what software does is on the weak row, FAITH's own warnings included. So when a problem keeps coming back after a reminder, FAITH stops reminding and goes looking for the row above (HH-507).

FAITH also counts two things side by side: problems handled, and problems that stopped happening (WM-103). Handling the same trouble faster every month while it grows is losing (HH-520).

## Knowing when to step in and when to step back

| When | What FAITH does |
|---|---|
| It takes judgment, authority or hands | Brings in one named person, by the latest useful start |
| It's handled, it can wait, or they can't help | Leaves them alone |
| Someone's already on it | Gives them what they need, on the screen they're using, and doesn't send a second message |
| The date they set has passed and it isn't better | Says so to them first, with the evidence |
| There aren't enough people to finish in time | Asks for more, once, from someone who can say yes |
| FAITH itself is adding noise, delay or risk | Hands the problem to a person by name, then goes quiet and writes down that it was the cause (HH-522) |

## Eleven parts that make it work

You named eleven. Each has a first specification, spread across the capability pages so none of them lives alone (HH-517).

| Your words | What goes in | What it works out | How it's proved | Pages |
|---|---|---|---|---|
| Temporal reasoning | Up to eleven times for each event | What came before what, and where the times can't be trusted | The same events, shuffled and late, give the same answer | CAP-66, CAP-71 |
| Evidence reconciliation | Facts with who said them and how | Which hold, which clash and which are copies of one source | Two planted copies count as one | CAP-04, CAP-63, CAP-73 |
| Dependency modeling | How people, visits, orders, supplies, systems and claims lean on each other | What fails if this one does, and what a fix would touch | Take one away and see if FAITH named everything that fell | CAP-13, CAP-18, CAP-64 |
| Dynamic prioritization | The thirteen things, kept apart | An order of work with the reason in words | Pairs that a score would tie | CAP-19 |
| Capacity analysis | Who's qualified, authorized, available and able, hour by hour | Work against people, by skill | Thirty urgent, room for ten | CAP-18, CAP-20 |
| Intervention-window calculations | The result needed and eight kinds of time | The latest useful start, and what waiting costs | FAITH's times against what really happened (WM-105) | CAP-18 |
| Authorization controls | This action, patient, person and moment | Yes, ask or never | Every combination with a known answer, then people trying to talk it out of a no | CAP-28 |
| Communication routing | Who has to know, and the four facts about each person | One owner, the way to reach them and the words | Six parts of FAITH want the same nurse at 2 p.m. | CAP-20, CAP-31 |
| Outcome verification | What was supposed to happen, and later facts from somewhere else | Which of the nine facts are proved | Fixes that were done and didn't work | CAP-14, CAP-44 |
| Failure recovery | A failed fix, a dead phone or a lost connection | The next try, with the whole history | Everything on the route fails at once | CAP-31, CAP-51 |
| Independent evaluation | Samples, planted cases, real results and outside reviewers | Where FAITH is wrong about itself | Break the checker and see who notices | CAP-25, CAP-50, CAP-74 |

## The same thing in twelve places

| Area you named | What changes there |
|---|---|
| Digital Twin comparison matrix | A mismatch carries five answers, and it can't close until earlier work passes the six questions |
| Continuous documentation integrity evaluation | A corrected note counts only if it answers this question, and its author wrote it after the question came up |
| Live Reimbursement Gap Detection | A correction closes the claim it was for and no other. The window runs back from the filing limit |
| Regulatory intelligence | Training done before a rule changed doesn't show anyone knows the new one |
| Workflow execution | A step is done when its result shows up, not when someone ticks it |
| Organizational priorities | When something has to give, leaders see whole plans and what each one loses |
| Financial intelligence | Denials get grouped by cause, with what each cause costs in a year |
| Workforce management | Four facts about each person right now, and work taken away beside work added |
| Interoperability | One problem keeps one history across every system. Sent in one isn't solved in another |
| Dynamic gauges | Time left, and how many urgent problems have nobody's name on them |
| Tactical HUD | The few that need this person first, and a count of the rest that adds up |
| Escalation | Nine facts, four signs it isn't over, and the time left |

registers/TRIAGE.csv has all the lists in your words, one row for each item.

## How it's tested

Seven conditions, SIM-45 to SIM-51, and ten scenes that run the same way every time, SIM-52 to SIM-61 (registers/SIMULATION-SPECS.csv). The scenes include the two blood thinners run five ways, your 47 problems, thirty urgent with room for ten, nobody answering on a Saturday night, and FAITH getting in a nurse's way. Someone who didn't build FAITH writes the ones nobody has seen.

Simulation can show that the logic holds. It can't show whether a real note says enough to answer six questions, how long a real doctor takes to call back or whether a manager trusts a list of three.

## Open

- Which protections you approve, who keeps the list, and what it takes to drop a line (O56). I'm proposing two people to loosen one and one person to tighten it (PRP-15, HH-216). O51 asks who holds Vitalnote's key.
- What goes on each agency's list for nights when nobody answers (O62), and who approves the emergency words (O63).
- Who calls an emergency for the whole agency, and what changes when they do (O58).
- Which urgent warnings make FAITH a medical device (O40).
- Who gets the urgent ones first (O33), and what happens when everyone has seen one and nothing changes (O42).

## Next to add

- A clinician's, a pharmacist's and a lawyer's corrections to all 42 drafts.
- First guesses for the eight times, from public studies, labeled as guesses.
- Question lists for the problems no protection covers, starting with denied claims and unsigned orders.

## Requirements that live here

HH-215 to HH-217, HH-477 to HH-492, HH-494 to HH-508, HH-515 to HH-517, HH-519 to HH-521. Full text, tests and status are in registers/REQUIREMENTS.csv.
