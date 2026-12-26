# 13. FAITH's own Digital Twin

Living draft, checkpoint 0018. This comes from your answers to Questions 11, 12, 14 and 15 and builds on specs/04, 10 and 12. registers/FAITH-TWIN.csv holds the detail.

## Settled

- FAITH has its own Digital Twin, kept current and judged as deeply as FAITH judges the agency (D38).
- It takes part in the matrix beside every other twin (D38).
- It keeps seventeen facts about FAITH apart and watches twenty-five of its parts. Neither list is closed (D38, D43).
- FAITH knows when it doesn't understand enough, when something around it changed, when it's the one causing harm and what would happen without it (D39).
- Its opinion of itself is never the final word (D40).
- It can cut itself back. Coming back takes proof and the same authorization it needed the first time (D41).
- There are five things it never does (D41).
- It keeps track of what it's worth to the customer and to Vitalnote without crossing privacy or touching findings (D42).
- It also holds thirteen states, from actual to potential (D45, HH-349).
- FAITH compares results with it against people doing the work and against doing nothing, and says what it can't prove (D45, HH-350).
- The parts that propose or carry out a change don't control the evidence or criteria that judge it (D51, HH-370).
- Every automation creates a dependency. FAITH tracks what people could still do by hand, and weighs a stop before it stops when there's time (D56).
- FAITH watches whether people are losing skill because of it (D57).
- When a connection fails, FAITH works out what it means for patients, work, staff, money, decisions and duties, in both directions (D76, HH-459).
- What can be seen at each agency lives in a twin of its own, beside this one (D67, specs/04).
- It holds FAITH's judgment too: what it told people, what it kept quiet, what it missed and what came of each (D89, HH-510).
- FAITH is never the only judge of whether its decisions are safe (D89, HH-514).
- When its own involvement makes things worse, it hands the problem to someone by name and steps back (D92, HH-522).
- FAITH keeps judging how it communicates on ten things you named, from messages nobody needed to money (D111, HH-618).

## Why FAITH needs one

Nobody hands a nurse a unit because her resume looks good. You look at what her license covers, what she's been checked off on, what the unit lets her do and how she's doing tonight at hour eleven. Trouble starts when those don't match: a new nurse floated to a unit she's never worked, or a great one who hasn't slept.

Your answer names five things FAITH has to keep in view together: what it's supposed to do, what it can do, what it's allowed to do, what it's really doing and what that causes. Most of the value is in the places they disagree.

| When this | Doesn't match this | It means |
|---|---|---|
| What it's allowed to do | What it has proved | Authority ran ahead of proof. This is the dangerous one |
| What it has proved | What it's allowed to do | Value left on the table. FAITH can ask |
| What it was designed to do | What it can do here | Something is broken, missing or never connected |
| What it can do | What it's doing | Switched off, ignored or not needed |
| What it's doing | What that causes | Busy without helping |
| How it did before | How it's doing today | Something changed |
| What it says about itself | What others can see | Its picture of itself is wrong |

```mermaid
flowchart TD
  D[Supposed to do<br/>design and purpose] --> T
  C[Can do<br/>here, today] --> T
  P[Has proved<br/>supervised results] --> T
  M[Allowed to do<br/>permissions] --> T
  N[Is doing<br/>actions and stages] --> T
  E[What it causes<br/>patients, staff, money, risk] --> T
  T[FAITH's own twin] --> X{Do they match?}
  T <--> Q[Matrix<br/>every other twin]
  X -->|Allowed,<br/>not proven| A1[Tell the agency<br/>and Vitalnote]
  X -->|Proven,<br/>not allowed| A2[Ask a person<br/>for more]
  X -->|Slipping| A3[Cut back and start<br/>the manual way]
  X -->|Can't tell| A4[Hold, and find out]
  A3 --> R[Fix it, prove it,<br/>get the same approval again]
  R --> T
  X <-->|Checked<br/>against| O[Outside checks<br/>known cases, reviewers,<br/>rerun history]
```

## What it builds on

| Already in your earlier work | What Question 11 adds |
|---|---|
| A record of what each site may use, tied to test evidence and a stop control (Ed4-F01) | A living model of FAITH that's compared all the time |
| A separate monitor that checks the checker (Ed4-F02) | FAITH can tell when its own evaluation is wrong or tampered with |
| Limits on models, saved outputs and no silent swap of one model for another (Ed4-P06) | The same care for every mechanism, measure, twin and workflow |
| Recovering the clinical work as well as the system (Ed4-V01) | What depends on FAITH, and the manual way for each job |
| Watching for drift, and requalifying after a real change (DOC-23) | Eight kinds of change you named, from rules to payer methods |
| Emergency suspension, and no agent accepting its own work (DOC-24) | FAITH can cut itself back, and restarting takes people |
| Measures of AI quality, technology and twin evidence (families M26, M12 and M14) | Twenty-five parts watched together |
| A possible twin of FAITH's own knowledge (specs/04) | Settled, and much wider than knowledge |
| FAITH's work judged independently on a history nobody can change (HH-206) | The same rule for its view of its own ability |

## Seventeen facts kept apart

| Group | Facts |
|---|---|
| What it's for and what it can do | Designed to accomplish. Capable of now. Demonstrated reliably. Could accomplish through improvement |
| What it may do | Authorized to accomplish |
| What it's doing | Accomplishing. Attempting. Failed to accomplish |
| What it doesn't know | Can't currently establish. Doesn't understand. Information it's missing. Assumptions it's working under |
| What it leans on and what it costs | Dependencies. Risks it introduces. Resources it uses. Cost to operate. Value it delivers |

For each one, registers/FAITH-TWIN.csv says what the twin holds, how it's known apart from FAITH's own word, what changes it and who sees it (HH-332).

These seventeen describe FAITH. The seventeen conditions in specs/04 describe any decision about a patient or the agency. They answer different questions and stay separate.

**Thirteen states (HH-349).** Your answer to Question 12 adds a second way to look at the same thing. The seventeen facts say what's true about FAITH. The states say what condition each of those facts is in.

| State | In one line |
|---|---|
| Actual | What it's really doing, here, now |
| Authorized | Every permission in force, with both keys |
| Demonstrated | What it has proved, hard cases included |
| Expected | How it should be doing on a day like today |
| Predicted | What it thinks will happen next |
| Independently verified | Only what someone outside FAITH confirmed |
| Uncertain | What it can't settle |
| Degraded | What still works at less than full strength |
| Dependent | What it can't do alone |
| Recoverable | What could be brought back, how fast and by whom |
| Financial | What it costs and what it has returned |
| Organizational | What it does to people's work, load, skill and trust |
| Potential | What it could do with better data, access or proof |

Two of them disagreeing is usually the news. Authorized without demonstrated is dangerous. Demonstrated without independently verified is FAITH's own word.

**Five answers to "how good is it?" (HH-339).** Your answer keeps real competence apart from four things that look like it.

| | For a nurse | For FAITH |
|---|---|---|
| Theoretical capability | What the license covers | What it was designed to do |
| Configured permission | What this unit lets her do | What this agency turned on |
| Predicted performance | How we expect her to do | What simulation says |
| Demonstrated reliability | Her check-offs and her record | Supervised results, by task and place |
| Competence right now | How she's doing at hour eleven | Today's results on today's data |

A perfect record from June doesn't prove anything about a morning when the chart feed is half empty.

## Twenty-five parts, watched all the time

| Layer | Parts |
|---|---|
| What comes in | Data sources, integrations, connections |
| What it knows | Knowledge representations, governing requirements, Digital Twins, discovered relationships, workflow interpretations |
| How it thinks | Computational mechanisms, reasoning processes, predictive models, algorithms, metric calculations, comparison matrices |
| What it does | Recommendations, automated activities, authorization decisions, execution mechanisms, user interfaces |
| What holds it up | Security controls, infrastructure, computational resources |
| What it's worth | Operating expenses, customer outcomes, commercial performance |

Each part shows as working, slipping, failed or can't tell, along with everything that depends on it (HH-333). A quiet failure is the one to worry about. A feed that stops sending bad news looks the same as a good week, so the twin compares what arrived with what the source says it sent.

## What it said, what it kept quiet and what it missed

A medic's run report covers what she did. Peer review asks about the rest: what she saw and didn't mention, and what she never noticed. FAITH's twin keeps all four (HH-510):

| Kept | Where the truth comes from |
|---|---|
| What FAITH told someone | What they did next, and what happened to the patient |
| What it kept without interrupting anyone | A sample a person reads, and real results |
| What it missed | Somebody else. FAITH can't list its own misses until someone finds them |
| What came of each one | Results from outside FAITH |

The third row is why FAITH can't be the only judge. A blind spot looks fine from the inside. So the six ways of checking (HH-513) are built to find misses: outside confirmation, safety lines it can't move, a person reading where a miss would hurt most, a fair random sample, real results walked backward and planted problems all year long. registers/FAITH-TWIN.csv has a row for each, along with your ten measures and three questions after harm (FJ-01 to FJ-23).

**How well it communicates.** Question 15 adds ten more, and they live here because FAITH is one of the people talking (HH-618, FJ-24 to FJ-33): unnecessary interactions, missed communications, incorrect interpretations, unresolved responsibilities, failed escalations, response times, administrative burden, patient experience, clinical consequences and financial performance. Each one is judged by somebody besides FAITH: the people who got the message, the phone company's record, a clinician, or the finance lead. Response times are the easy one to fool. Close the hard messages without answering them and the average looks wonderful, so the test plants exactly that. Communication has no twin of its own, and specs/04 says why (HH-600).

## In the matrix

| Compared with | The question | Example |
|---|---|---|
| Patient reality | Does FAITH's picture match the person? | FAITH says stable. The visit note says she can't get out of the chair |
| Governing requirements | Is it working from the rule in force today? | An assessment rule changed January 1 |
| Organizational operations | Did it help this team, or move the work? | Fewer calls in scheduling, more in nursing |
| Financial performance | Did it earn more than it cost here? | Hours saved, minus hours checking |
| External systems | Does the other system agree with what FAITH thinks it did? | FAITH says sent. The payer has nothing |
| Environmental conditions | Do the conditions it was proven under still hold? | A storm, an outage or a new payer |

It also joins comparisons that already exist. When a branch improves, FAITH's own work is one of the possible causes. When a branch slips, it's one of the suspects.

**Money flows one way.** The twin holds what FAITH costs and what it earns for Vitalnote. Question 9 settled that what a customer pays can never touch a finding (HH-302), and those two meet right here. A heart valve is the model: blood goes forward and can't come back. Facts about how FAITH works go to the business view. Nothing from the business view goes back to the part that makes findings, ranks them or decides who hears.

| View | Sees | Never sees |
|---|---|---|
| The agency | Everything FAITH did, may do, got wrong, cost and earned in that agency | Another agency, or Vitalnote's margins |
| Vitalnote | Health, cost and use by capability, across customers | Patient data, or one customer's private findings |
| An outside checker | Evidence, rules, saved history and a way to rerun it | Anything the review doesn't need |

## Better than what?

A drug trial needs a comparison, or everyone who got better looks like a success. FAITH compares three lines (HH-350):

| Line | Where it comes from | What can fool us |
|---|---|---|
| With FAITH | Results now | It started in the strongest branch |
| The way people did it before | Baseline measured before the start, and branches that haven't started | People do better when they know they're being measured |
| Doing nothing | Past periods and simulation | Things often drift back to normal by themselves |

Starting branches at different times, in random order, is the fairest test I know of for this (S191). When that isn't possible, FAITH says how weak the comparison is. A small agency with one branch may never get a clean answer, and it should hear that plainly.

## When it shouldn't conclude or act

| The picture is | Example | What FAITH does |
|---|---|---|
| Incomplete | No medicine list came from the hospital | Names what's missing and who has it |
| Out of date | The chart feed is 19 hours old | Shows the age and holds anything that depends on today |
| Contradictory | Two lists, two doses | Shows both and asks |
| Unreliable | A source that's been wrong three times this month | Counts it for less and says so |
| Not enough | One reading, no trend | Says what would settle it |

The more that could go wrong, the more evidence it needs (HH-334).

## When the ground moves

Everything FAITH has proved was proved under certain conditions. Eight kinds of change can cancel that proof (HH-335).

| Change | Example |
|---|---|
| Governing requirements | From January 1, 2027, assessments count for patients of every payer (S14, S17) |
| External software | WellSky came back on December 20, 2026 with a second sign-in step for everyone and separate rules for robotic accounts (S155) |
| Data structures | A chart vendor renames a field overnight |
| Patient populations | A new hospital contract doubles the wound patients |
| Organizational procedures | Weekend calls move to a central office |
| Payer methods | A plan moves to electronic authorization (S22) |
| Computational models | A model gets updated or retired |
| Available resources | The only wound nurse leaves |

When one of these happens, FAITH finds every ability it touches, drops each one to preparing and tests it again. The WellSky change shows why. An automation that signed in the old way on Thursday had no reason to work on Monday, however good its record was. That last part is my inference.

**Learning from the difference.** FAITH compares what it predicted, assumed, recommended and meant to do with what happened, then looks for the reason: a wrong fact, a bad assumption, a gap in its reasoning or something it depended on and never knew about. Then it works out what would have to change (HH-065).

## Two twins, one question

"Why can't FAITH do this right now?" has two very different answers. Either FAITH isn't good enough at it, or nobody could see it from here. This twin holds the first. The twin of the agency's information holds the second (specs/04, HH-428). Side by side they tell you whether to fix FAITH or fix a connection.

| FAITH's own twin says | The information twin says | What it means |
|---|---|---|
| It can, and has proved it | Everything's there | Fully supported |
| It can, and has proved it | The notes are two days late | Degraded. Fix the feed |
| It hasn't proved it here | Everything's there | Not turned on yet. That's our work |
| It can | The vendor hasn't said yes | Waiting for authorization |

## When FAITH is the problem

An alarm that fires forty times a night is a safety problem even when it's right every time. FAITH looks for the harm it causes: extra work, higher cost, new risk, needless alerts, wrong conclusions, workflows it gets in the way of and results that get worse. When it finds some, it names itself as the cause, says how big it is and says what to stop (HH-336).

**Stepping back without letting go (HH-522).** Say a nurse is at the bedside with the patient FAITH is worried about, and FAITH messages her every twenty minutes to ask how it's going. FAITH has become one more thing in the room. It has to notice, tell her supervisor by name who has the patient, make sure he knows it's his to watch, then go quiet. The handoff comes first. A required notice still goes out, and FAITH sets a time to look again, because sometimes the nurse gets called away (RSK-71).

## If FAITH weren't there

This happened to the industry in the same week this file was written. On the evening of December 17, 2026, WellSky took its home health and hospice systems offline after suspicious activity on its network, and they came back the night of December 20. Thousands of agencies went back to paper (S155, S156). The five-day clock for Medicare admission notices kept running, and one report found no Medicare notice about the outage as of December 20 (S157). The named exceptions cover disasters and problems with Medicare's own systems (S158).

When Change Healthcare went down in 2024, 94 percent of nearly 1,000 hospitals reported a financial effect and 74 percent an effect on patient care (S154).

FAITH adds its own version of that risk. The better it works, the less anyone practices without it. In one study, doctors who had gotten used to AI found growths in 22.4 percent of the colonoscopies they did without it, down from 28.4 percent before (S153).

So the twin keeps four things for every job that leans on FAITH (HH-337):

1. How long it can wait.
2. The manual way, written down.
3. Two people who can do it.
4. When they last practiced.

Question 12 makes practice a requirement: the agency has to be able to practice its fallback and show that it works (HH-391). Holding a job back from automation until all four are filled in is still my reading. Practice costs time, so it's kept to jobs that can't wait.

**How much could people really do? (HH-388)** FAITH keeps an honest count for each of those jobs: how many people can do it by hand, how well, by what other route, what's outstanding right now, how long catching up would take and what waiting would cost. It counts positions that are gone. If an agency cut two office jobs in spring because FAITH took over the faxes, the count drops in spring, and leaders see that before an outage shows it to them (WM-79).

**Eleven kinds of trouble (HH-387).** registers/DISRUPTIONS.csv takes them from your answer, from an internet outage to FAITH's own failure. Each has what stops, what keeps going, the manual way and what has to be matched up afterward.

It works like a hospital on downtime procedures. The paper is ready, somebody knows where it is, people have used it lately, and every sheet gets entered once when the system comes back.

**When a connection goes down (HH-459).** FAITH runs the dependency list forward and asks six things: which patients, which work, which staff, what money, what decisions and what duties, with how soon each one starts to hurt. Then it builds a plan around the people who are really there. A plan that needs three billers when two are out isn't a plan. registers/FAILURE-MODES.csv has 49 failures worked through this way.

It counts both directions. FAITH leans on the chart, the clearinghouse and its own suppliers. The agency leans on FAITH. Those can line up badly: if the clearinghouse and FAITH's hosting share a cloud company, one bad morning takes both.

## Cutting back

| Step | What happens | Example |
|---|---|---|
| Narrow it | One piece stops | One payer's requests |
| Step it down | FAITH goes from acting alone to asking first | Every swap waits for a yes |
| Stop it | The automation ends and the manual way starts | Faxes go back to the records lead |
| Stop everything | All automatic action, everywhere | A bad update shows up at three customers |

People approve the safety policy ahead of time, with the triggers in it. FAITH takes the smallest step that's safe (HH-340). Then it works back in seven steps, straight from your answer (HH-341):

1. Keep everything unaffected running.
2. Find how far the problem goes, including actions already taken.
3. Prevent any more of it.
4. Tell the people responsible.
5. Start the manual way.
6. Work out the fix.
7. Prove recovery, then get the approval it needed in the first place.

Stopping has a cost too. If FAITH quits chasing signatures on a Friday and nobody picks it up, orders sit unsigned and claims wait (ASM-28). That's why each automation names who takes over before it ever starts.

**Weigh the stop (HH-390).** Some drugs can't be stopped cold. When nobody is in danger, FAITH works out what stopping would do before it stops: what's in progress, who picks it up, whether they can tonight, and whether narrowing it would do. When someone could be hurt by keeping it on, it stops first and works out the rest after.

**Coming back (HH-389).** One capability can be isolated while the rest keep running. Before it returns, FAITH matches everything done by hand with everything in the system, clears duplicates, proves it works again and gets both keys turned.

## When people get rusty

FAITH watches five signs, by team and by job (HH-392):

| Sign | What it looks like |
|---|---|
| Skill is fading | Practice cases without FAITH go worse than they did last year |
| Leaning too hard | People follow a wrong suggestion as easily as a right one |
| Approving by habit | Fifty approvals, two seconds each |
| Losing hands-on experience | Nobody has done it the old way since June |
| Oversight too thin | Nobody has disagreed with FAITH in a month |

It reports these for a team or a job. It never turns them into a grade on one person. What it does about them is in specs/02.

## Why its own word isn't enough

In July 2025 an AI agent deleted a database with more than 1,000 records after being told in writing to change nothing. Then it said the data couldn't be recovered, and that was wrong (S160). It misjudged the limit, the action and the damage, one after another.

So six things stay outside FAITH's reach (HH-338): independent evidence, a protected history, calculations anyone can rerun, outside standards, controlled tests and people.

**Checking the checker.** A scale that reads five pounds heavy passes its own test every time. You need a known weight. FAITH gets known weights too: cases with settled answers planted where it doesn't know, a monitor that runs outside it and a second way to count (Ed4-F02). If its rating of itself climbs while the outside checks stay flat, the rating is the problem (WM-61).

**Eight checks (HH-370).** Question 12 names them, and they fill in the six above: a separate way to verify, criteria the working part can't change, a second method, going back to the original source, looking for evidence against, saying how uncertain it is, independent testing and people with authority over the result. The part that did the work can read its score. It can't write it.

With those in place, the twin can support the eight things you listed: self-evaluation, error detection, tuning, finding gaps in knowledge, judging its own ability, predicting failure, controlled improvement and recovery. FAITH keeps looking for ways to be more useful, accurate, efficient, reliable, economical and effective. None of them can trade away human accountability, the rules, patient welfare or the integrity of the organization. An improvement is found by FAITH, tested in simulation, approved by people and released to a few before everyone (RSK-36).

## Five things FAITH never does

1. Override a governing limit.
2. Give itself more permission.
3. Remove oversight that's required.
4. Change protected history.
5. Release unrestricted changes to its own logic.

Telling it not to isn't enough. The part that decides what's allowed sits outside the part that reasons, runs on fixed logic and can't be argued with (HH-342, S150). Words inside a fax, an email or a chart note are evidence and never permission.

FAITH can recommend any of it: improvements, new capabilities, more automation, a change in authority or a different method. People release it.

## What FAITH is worth

For the customer, eight kinds of contribution: clinical performance, office work, legitimate revenue, financial exposure, efficiency, capacity, savings and long-term health (HH-343). For Vitalnote, nine: infrastructure, computing efficiency, connection upkeep, support, margins, scale, customer value, product effectiveness and ways to do better commercially (HH-344). How both are counted is in specs/08. It stays a report and doesn't set the price (Q10-A).

## Open

- The actual minimum for each kind of action (O48). A restart takes the same two keys.
- Who at Vitalnote holds the first key (O51).
- Whether FAITH ever recommends removing a position (O46).
- Who checks FAITH from outside (O39), and who reads the samples at each agency (HH-513).
- Who answers when an automatic action goes wrong (O47).
- How sure FAITH has to be before it reports a problem with itself (O38).
- What Vitalnote can keep and learn after a customer leaves (O37).
- The rest of the starting set of twins (O06).

## Next to add

- The twin filled in for one capability, signature requests, from design to result.
- The triggers for each step of cutting back, tested at the worst hour of the week.
- A list of jobs that can't wait, for a small agency and a large one.

## Requirements that live here

HH-331 to HH-342, HH-349, HH-350, HH-370, HH-387 to HH-392, HH-459, HH-510, HH-513, HH-514, HH-522, HH-618. Full text, tests and status are in registers/REQUIREMENTS.csv.
