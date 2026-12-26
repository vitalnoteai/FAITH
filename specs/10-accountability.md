# 10. Accountability and oversight

Living draft, checkpoint 0019. This comes from your answer to Question 9 and builds on specs/09. Question 11 adds automation, which is in specs/12, and FAITH's own twin, in specs/13. Question 12 adds four separate proofs, coverage gaps and who answers for what. registers/Q09-TRACE.csv ties each line of the answer to what it requires.

## Settled

- The same facts give the same finding, whoever is involved and whatever they pay (D19).
- Every level is evaluated, including owners, governing bodies and the governance structure itself (D19, HH-070).
- The responsible person hears first, gets a window that fits the circumstances, and can answer, challenge or fix the problem (Q09-A, D20, HH-073).
- What isn't resolved moves to the next authorized step. When the top leader is also the governing body, an independent reviewer takes it (Q09-A, HH-208).
- Immediate danger, suspected unlawful activity and required reports take their own route, and can go around the person involved (D21, HH-076).
- FAITH watches whether oversight works (HH-078). It never declares misconduct, intent or an unsupported legal conclusion (D22, HH-080).
- Customers keep real authority. Nobody can quietly change evidence, rules, calculations or findings, and FAITH answers for its own work the same way (D23).
- Business choices and protective concerns are handled at different levels (D25).
- Accepted, done, resolved and achieved are proved separately, and a failed fix gets its own investigation (D26, D55).
- Escalation works through absences, weekends, dead phones and conflicts of interest (D55, HH-385).
- Someone is answerable before any capability is turned on, and six parties' responsibilities stay apart (D58, HH-396).
- Missing, late or disconnected information never becomes a finding about a person. The finding waits until FAITH knows whether it could have seen the answer (D67, HH-429).
- When the person in charge is part of the problem, required reports and independent escalation go around them (D88, HH-509).
- Nine facts are proved separately, from a message that was made to a problem that's proved fixed (D88, HH-505).

## What it builds on

| Already in your earlier work | What Question 9 adds |
|---|---|
| Escalation with one owner until the next person accepts (Q04, Ed4-H06) | The same rule for findings about people, at every level |
| Work that keeps its stages, timers and receipts even after a crash (Ed4-WF08) | Stages for the answer, the second look and the next authorized step |
| Tamper-evident records with separate audit access, and approved high-impact changes (Ed4-G03) | Settings, calculations, overrides, access and data feeds join the record |
| Tests that hidden information can't leak through counts, timing or logs (Ed4-G06) | The same tests protect whoever spoke up |
| Checks for manipulated measures, and no discipline from a score alone (Ed4-H03) | Eight explanations for a bad result, and no claim about intent |
| Reviewers kept separate from the build team (DOC-19) | FAITH's live work gets the same separation |
| Leaders evaluated on a history they can't change (D15) | Owners, governing bodies, Vitalnote and FAITH too |

The original package never mentions retaliation, conflicts of interest or a governing body. Those are new.

## From finding to fix

When a nurse may have made a medication error, the nurse hears first, with the chart open. Sometimes the chart is wrong. If the problem is real and nothing changes, the manager hears next, with the nurse's side attached. If a patient is crashing, nobody waits for any of that. FAITH works the same way for a scheduler, a chief executive or an owner.

1. **Check it again.** Evidence, other explanations, how sure, who's affected, how long is left.
2. **Pick the route.** Ordinary or protective, before anyone is told.
3. **The responsible person hears first.** They get the evidence, the areas affected, what's likely to follow, other options, suggested fixes and the window.
4. **They answer.** They can add evidence, explain their reasoning, point out what FAITH missed, challenge the analysis or fix it (HH-074).
5. **FAITH takes a second look.** The finding changes, stands or is withdrawn, with the reason. The original stays beside it. If they still disagree, a person decides with both sides in front of them.
6. **It moves up** if it isn't resolved, keeps doing harm or outlasts its window. The answer goes with it, and a dispute doesn't stop the clock (HH-075).
7. **The fix is checked twice.** Was it done, and did it work?
8. **If it failed,** FAITH finds out why before suggesting anything else (HH-096).

```mermaid
flowchart TD
  F[Finding<br/>checked again] --> Q{Does someone need<br/>protecting first?}
  Q -->|No| P[Responsible person<br/>hears first]
  Q -->|Yes| S[Protective route<br/>someone with the duty to act,<br/>and nobody who may be involved]
  P --> A[They answer]
  A --> L[FAITH takes a second look]
  L -->|Withdrawn| W[Kept with its correction<br/>and stops counting]
  L -->|Stands and gets fixed| V
  L -->|Not resolved,<br/>or harm goes on| N
  P -->|Window closes| N[Next authorized person<br/>gets both sides]
  N --> G[Governing body, or an independent<br/>reviewer when it's the same person]
  N --> V[Was it done?<br/>Did it work? Did it last?]
  G --> V
  S --> V
  G -->|Nobody acts| O[Not decided yet<br/>O42]
  V -->|Yes| C[Closed, and reopens<br/>if the evidence changes]
  V -->|No| R[Find out why<br/>and look again at the goal]
  R --> F
```

**How long someone has to answer.** Your answer says circumstances decide. This is the method I propose:

> Time to answer = last moment to act, minus the time the next person needs

The first window has to close while the next person can still do something. For a visit due Sunday, a scheduler might have until Friday night. For a growth goal that's wearing people down, an executive might have three weeks. If there isn't room for one to answer before the other has to act, FAITH tells both at once.

**When the evidence would give someone away.** Fair process says show the evidence. Confidentiality says protect the source. FAITH tells the responsible person that something was held back, and the next authorized person sees it (HH-077). If a patient is at risk, the facts that protect the patient go out right away, without the source.

**When FAITH was wrong.** The finding stays in the history with its correction and stops counting for or against anyone (HH-084).

## Who hears next

| The finding is about | Hears first | Then | If that doesn't work |
|---|---|---|---|
| Someone on staff | That person | Their supervisor | The next leader up, or compliance |
| A manager, department or branch leader | That leader | The leader they answer to | The executive above both |
| An executive | That executive | The governing body | An independent reviewer |
| An owner who runs the agency | The owner | The independent reviewer | Open (O42) |
| The compliance lead | That person | The chief executive and the governing body | An independent reviewer |
| Someone outside, such as a medical director, contractor or partner | The leader who owns that relationship | Compliance | The governing body |
| One member of the governing body | That member | The rest of the governing body | An independent reviewer |
| The whole governing body | The governing body | An independent reviewer | Open (O42) |
| FAITH or Vitalnote | Anyone can raise it | A reviewer who had no part in it | An outside checker (O39) |

- Each organization's own policy fills in the names. FAITH flags anyone who appears twice on the same route (HH-071).
- Federal guidance says the compliance officer should be able to reach the board directly (S78), so the compliance lead can see where any finding about a leader stands.
- **An independent reviewer** doesn't own, work for or depend on the agency, and had no part in what's being reviewed. It could be a lawyer, accountant or compliance consultant with no other business there, or someone several small agencies share. Vitalnote can't be the reviewer, because it sells to the agency. The government's own test for independent reviewers is a good model (S127). They sign a privacy agreement before seeing anything about a patient.
- **If an owner-run agency won't name one,** every review of that leader is marked as not independent. You approved that with the recommendation. Whether it's enough to let them go live is open (O43).

**Two routes that never wait on each other (HH-590).** A finding about somebody's work goes in order: that person first, with time to answer (D20, D21). Danger to a patient goes to whoever can act, side by side when that's what the clock calls for (specs/19). If one event sets off both, the patient's side runs right now and the other keeps its own pace. Nobody gets judged faster because a patient was in trouble, and no patient waits while somebody writes an answer.

**When the person isn't there (HH-385).** The chart says call the supervisor. It's Saturday, she's in Mexico, and her backup is the person the concern is about. These are the nine gaps you named:

| Gap | What FAITH does |
|---|---|
| Someone's out | Uses today's coverage list, confirmed each day |
| Vacation | Knows who has the authority in the meantime, and for how much |
| Weekend | Follows the weekend route, which is often shorter |
| Holiday | Checks ahead of time that every seat is filled |
| After hours | Goes to whoever is on call, and counts the work (HH-154) |
| Supervisor can't be reached | Waits only as long as the window allows, then moves on |
| Department is buried | Says so to the next level up, and asks for help by name |
| Message failed | Tries another way, and a person calls when time is short |
| Conflict of interest | Skips that person and doesn't say why to anyone who doesn't need to know |

An empty seat on a safety route is a problem before anything goes wrong, so FAITH raises it when it appears.

## The protective route

| What FAITH sees | Example | Who has to know | Source |
|---|---|---|---|
| Immediate danger | A patient is alone, confused and out of insulin | Clinical manager and practitioner, now | S04 |
| Possible mistreatment, neglect, abuse or misuse of property | A visit note describes unexplained bruising | The agency and the state's authority. The person who noticed has the duty (HH-140) | S111 |
| Suspected unlawful activity | Signed visits the patient says never happened | Compliance. Anyone who may be involved isn't warned first | S78 S125 |
| Money that may have to go back | Paid claims with no signed order | Billing compliance, with the 60-day clock running (HH-132) | S84 |
| Work nobody paid for | Charting every night after the shift | Payroll and human resources (HH-131) | S82 |
| Possible retaliation | A nurse loses her Saturdays the week after she reports something | Someone outside that chain of command (HH-141) | S111 S112 |

In a small agency the owner may also be the compliance lead. Protected findings about that person go straight to the independent reviewer, which is one more reason to have one.

You asked FAITH to act on suspected unlawful activity and also never to draw a legal conclusion on its own. The two fit this way: FAITH states the facts, names the rule that may apply and asks for someone qualified. It never calls it fraud.

The full trigger list, the speed for each one and who receives it still have to be written with counsel. Some reviews may need to run under a lawyer's direction so people can speak openly (O33).

**Following through (HH-563).** Administration can now see whether schedules get set, patients get told and promises get kept. The person sees it before the boss does, FAITH shows what got in the way, and a phone with no signal can't look like a habit. FAITH stays out of what staff say to each other about pay and working conditions (HH-904).

**Protecting people who speak up.** After someone raises a concern, FAITH compares changes in their schedule, pay, duties or job with similar staff who didn't. Timing alone proves nothing, so it goes out as a question (HH-080). On a team of three the source may be easy to guess, and FAITH says so before the person reports.

**When she's the one in charge.** The administrator's name is on an abuse report and on a billing finding, and she's also on every route. FAITH can't let her be first to see either one, slow it down or close it (HH-509). A required report still gets made by the person who has that duty. The finding goes to the governing body, or to the independent reviewer when she's that too. Whether an owner-run agency has to name one before it starts is open (O43).

**A required notice isn't FAITH's to skip.** You said it plainly: when a rule mandates a communication, FAITH's confidence doesn't count. A fax that went to the wrong office, got shredded in ten minutes and hurt nobody still goes to the privacy officer, because deciding it's harmless is her job (HH-487).

## Five kinds of situation

You asked for different levels of notice, review, urgency and escalation, with business choices left to leaders (HH-091). The levels below are a proposal to test.

| Kind | Hears first | Speed | If nothing happens | Can a leader decline? |
|---|---|---|---|---|
| Missed financial opportunity | Leader who owns that area | Next regular review, or sooner if the chance is closing | Kept and rechecked. It doesn't move up by itself (HH-092) | Yes |
| Strategy that isn't working | Leader who set it | Once the evidence is strong enough to act on | Moves up when it hurts patients, staff or a limit the plan was given | Yes, until then |
| Operational deficiency | Whoever runs that process | Days, set by the work at risk | Their manager | They choose how to fix it |
| Patient safety concern | Clinician and clinical manager | Right away | The next clinical authority, by the clock | No |
| Possible rule violation | Compliance. The responsible person too, unless they may be involved | Same day, or sooner with a legal clock | Governing body, independent reviewer or counsel | No |

When a finding fits two kinds, it takes the safer route (HH-072).

## Eight explanations for a bad result

Nurses know this idea as just culture (S119). People aren't blamed for failures they couldn't control, and ignoring a clear risk on purpose isn't excused. FAITH gives leaders the same fairness and holds them to the same line.

| Explanation | What points to it | What usually helps |
|---|---|---|
| A reasonable decision that turned out badly | It made sense on what was known that day | Learning from it |
| Incomplete information | Something was missing or late, and the leader didn't know | Fixing how information reaches them |
| A difference in professional judgment | Qualified people would split on it | A talk between peers |
| Ineffective management | Similar situations keep going badly under one leader, after counting what they were given | Coaching or support |
| A recurring deficiency | It happens whoever is in charge | Changing the system |
| Disregard of credible evidence | They were shown it and gave no reason | The next authorized step |
| Potential misconduct | Records keep conflicting in one party's favor | The protective route and a qualified person |
| Failed governance | Everyone did their part and nothing stopped it | The governing body, or the independent reviewer |

More than one can be true. FAITH shows how well each one fits, what supports it and what would rule it out (HH-079). People decide.

## Is oversight working?

An agency can have every name filled in on the escalation chart and still have nobody answer. Hospitals find that out by running a mock code. FAITH can check two ways:

- **What happens to real concerns.** Where they stop, how long they sit, who closed them and whether anything changed (WM-32, WM-35).
- **Practice runs.** A clearly marked test finding goes through the route on a schedule, and FAITH records whether it reached the end. This one is my suggestion.

Signs the oversight itself is failing:

- Concerns close with a note and the problem continues.
- The same finding reaches the top twice.
- Findings get withdrawn right after a call.
- One person holds three seats on the same route.
- The board packet never has bad news in it.
- People stop reporting.

FAITH judges what happened to a concern. It doesn't guess at anyone's politics or motives (HH-080). The sixteen examples from your answer are HR-27 to HR-42 in registers/HIDDEN-REALITY.csv, and that list stays open (HH-081).

## What customers control, and what nobody can do quietly

| Customers decide | It goes on the record | Nobody can |
|---|---|---|
| Which measures and alerts to show | Every change to a setting or calculation, with both versions | Change a past result |
| Local targets, and limits stricter than the rule | Every override and its reason | Loosen a rule that isn't theirs |
| Roles, coverage and escalation contacts | Every change to who can see what | Take oversight off a route |
| Whether to follow business advice | Every dispute and how it ended | Redefine a calculation to hide a bad quarter |
| Correcting a wrong record | The original beside the correction | Delete or bury a finding |
| Exporting their data and ending the contract | What stopped, when and who did it | See who reported a concern without a need to know |

Turning FAITH off, cutting a data feed or narrowing someone's access is allowed. It's never quiet. Whoever oversees that person is told (HH-083). Hiding an alert from one screen doesn't hide the finding from the people who oversee it.

The same holds at Vitalnote. Nobody there can change a customer's evidence or findings, even if the customer asks. A change to a shared rule or formula needs a second approver, gets a version and shows what it moved (Ed4-G03, HH-082).

## FAITH answers for itself

- Every finding can be reviewed, corrected, disputed, reconsidered and verified. A wrong one is corrected everywhere it was used, and the people affected are told (HH-084).
- FAITH looks for its own bias by rank, branch, payer, region, patient group and contract size. Before each release, matched cases run with only the person, their rank or the contract changed. The findings have to match (HH-069, WM-34).
- FAITH now gives strategic advice and judges how it turned out. Those are two jobs. When FAITH recommended something, the result says so, and someone with no part in the advice confirms it (HH-206). Outside reviewers follow the same rule: they can't have designed what they review (S127).
- What a customer pays never reaches the part of FAITH that makes findings (HH-302).
- When FAITH's own work is the problem, it says so and names what to stop (HH-336). It can cut itself back, and it can't bring itself back (HH-340, HH-341).

**Who answers for what (HH-396).** Before a capability is turned on, each of these is filled in with a name:

| Party | Answers for | Doesn't answer for |
|---|---|---|
| Vitalnote | The minimum, the design, the testing, honest reporting and fixing what breaks | Clinical judgment, or how the agency runs its business |
| The agency | Choosing to use it, its own limits, accurate information, people who can take over | How FAITH was built and tested |
| Licensed professionals | Their judgment, their notes and their signatures | What FAITH did without them |
| Administrators | Authority, coverage, staffing and following the rules | A clinician's judgment |
| Vendors | Their own systems, notices and terms | What FAITH does with correct data |
| Outside systems and payers | Their own records and decisions | What anyone sent them |

It's a draft for counsel. It says who does what. It doesn't say who pays when something goes wrong, which is still open (O47).

**When an automatic action goes wrong.** FAITH stops that kind of action, finds every other time it ran and tells the people affected. The record shows who authorized it, under what limits, what FAITH checked at the last second and what it missed. The eight explanations for a bad result apply here too. If the chart feed was sixteen hours old, the manager who signed a sound protocol may have done nothing wrong. Who carries the cost between the agency and Vitalnote isn't decided (O47).

## Accepted, done, resolved, achieved

You said an alert being sent, acknowledged or assigned doesn't establish resolution. So there are four proofs, and FAITH keeps checking until it has all of them (HH-386). Question 14 opens them up into nine: made, delivered, received and acknowledged are about the message. Accepted, investigated, acted on, resolved and proved to have worked are about the problem (HH-505). The four below are the ones that decide whether it's over.

| Question | What proves it | What doesn't |
|---|---|---|
| Did someone accept it? | A person who can act said yes | It was sent, opened or assigned |
| Was it done? | The change shows in the source record, the schedule or the ledger | Somebody checked a box |
| Is the problem gone? | What was wrong isn't wrong anymore | The task closed |
| Did it get the result we wanted? | What it was meant to move has moved, the improvement is real (HH-052) and it holds later | The problem went quiet |

Giving a drug is a good comparison. The order was taken, the dose was given, the pressure came up and the patient went home. Each one can happen without the next.

Acknowledged, explained, completed and closed are all recorded. None of them closes a finding (HH-095).

**When a fix fails,** FAITH asks five things (HH-096):

1. Was it really carried out?
2. What did it depend on that nobody checked?
3. Which assumption was wrong, including FAITH's own?
4. What else could work?
5. Is this still the right goal?

An agency adds a Friday intake nurse twice and first visits still slip. The hospital discharges at 6 pm, after the shift ends. The fix was fine and the hour was wrong.

A fix that keeps failing has usually been the weak kind: a reminder, a class, another signature. The third time a problem comes back, FAITH stops sending the same thing and looks for something that takes the cause away (HH-507, specs/16).

## Open

- The trigger list, speeds and recipients for the protective route (O33).
- What FAITH does when everyone with authority has seen a serious finding and nothing changes, and whether FAITH or Vitalnote ever reports outside the agency (O42).
- What a customer must have in place before going live, such as an independent reviewer, and who can sign or cancel (O43).
- Which actions FAITH starts with, and under whose authority (O11).
- Which protections you approve, and who keeps the list (O56).
- What goes on each agency's list for nights when nobody answers (O62).
- What leaders may do with what they can see about who follows through (O12, O25, O36), and who may open staff conversations in FAITH (O64).
- Who answers when an automatic action goes wrong (O47).
- Who checks FAITH from outside (O39).
- Who can add to the outcomes leaders are judged on (O32).
- What FAITH may show about one person, by state (O12, O25).

## Next to add

- The route worked out for four kinds of agency: owner-run, a corporate chain, a nonprofit with a board, and part of a hospital system.
- One finding walked through every step with real times.
- One automatic action that goes wrong, walked from the first sign to the last person told.
- The closing evidence for the ten most common findings (O04).

## Requirements that live here

HH-069 to HH-082, HH-084, HH-095, HH-096, HH-140, HH-141, HH-208, HH-385, HH-386, HH-396, HH-509. Full text, tests and status are in registers/REQUIREMENTS.csv.
