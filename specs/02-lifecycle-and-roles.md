# 2. Service lifecycle and roles

Living draft, checkpoint 0019. Covers F10 and F11.

## Settled

- Every applicable role gets a configurable tactical display. Each gauge leads to people, evidence, rule, freshness, options, time left and results (F10).
- Escalation follows each organization's real chain of command, and FAITH checks whether it was on time, went to the right person and fixed the problem (Q04, Q08-A).
- Priorities exist at every level: enterprise, region, branch, department and individual. FAITH checks them against each other (Q08-A, HH-044).
- Prospective patients count as much as patients on service. So do people who were declined, delayed, redirected or overlooked (D13).
- Every affected person gets seventeen answers for their own role (D17). Findings, answers and opportunities come through the same displays (HH-063, HH-064).
- Findings about people at any level go to that person first, unless someone needs protecting (Q09-A, D20, D21).
- FAITH learns workflows from policies, diagrams, recordings and manual modeling. A demonstration grants no authority (F11). FAITH can turn what it learned into a draft protocol for a person to approve (D33).
- A person can decide once and let FAITH carry out the steps that follow. Signatures, clinical judgment and other consequential decisions stay with people (Q11-A, D31).
- Human attention is a limited resource. FAITH weighs whether a person is needed, whether they can act and whether now is the time before it asks for anything (D46, D47).
- When a person is needed, they get thirteen things in a short form, inside the software they already use where that's possible and allowed (D48).
- People can see why something reached them, check it, challenge it and open what FAITH kept quiet (D48, HH-363).
- When FAITH changes someone's work, that person is told six things (D57, HH-394).
- Every way people and other systems can use FAITH is planned from the first day, 23 so far, with the list left open (D70, HH-439).
- Every screen fits the person's role, authority, place, device, current activity, workload and the decision in front of them (D70, HH-440).
- People work where they already work, and nobody types the same thing twice because FAITH exists (D70, HH-441).
- Delayed information is never shown as live (D68, HH-434).
- The person FAITH reaches ends up with less work, not more (D86, HH-497).
- Qualified, authorized, available and able to do it right now are four separate facts, and a name on paper proves none of them (D86, HH-498).
- People see the few things that need them, and a count of the rest that adds up to the whole (D87, HH-501).
- Escalation follows the real chain of command, who has room, what the rules ask for and how much time is left (D88, HH-508).
- Patients confirm, move and ask about visits through one line, and clinicians text them through it (D93 to D96, specs/17).
- That line is part of FAITH Communications, which gives every employee a place to talk, ask and hand off that fits the real job (D97, D101, HH-567, HH-568).
- A Patient Care Manager can see every visit for any day, who's confirmed, what's at risk and what needs her, and get a straight answer on whether tomorrow is ready (D100, HH-557 to HH-565).
- When a clinician's day changes, FAITH works out who's affected, which yeses still count and what else has to be arranged (D99, HH-553).
- When someone goes off shift or leaves, every open conversation and promise gets a new name the same hour (D101, HH-572).

## The home health lifecycle

Each stage is a place where work can be missed, delayed or unsupported. Clocks come from the sources shown.

| Stage | What happens | Clock or rule | FAITH's part | Open |
|---|---|---|---|---|
| Before referral | Someone needs home health and nobody has asked for it | None | Estimate unmet need by area, never by name (HH-049) | O24 |
| Referral | A hospital, clinic or facility asks for care | Decision follows the written acceptance policy (S01) | Gather the packet, find what's missing, show capacity honestly and how long the person can safely wait | O24 |
| Acceptance | Intake accepts or declines | Same policy for every patient (S01) | Record the reason and what happened to anyone declined, and compare who gets accepted with who doesn't (WM-29) | O24 |
| Coverage | Eligibility, authorization and benefits are checked | Payer decisions within 72 hours or 7 days where the federal rule applies (S22) | Track requests, partial approvals and expirations | O09 |
| First visit | A clinician confirms immediate needs and eligibility | Within 48 hours of referral or return home, or the ordered date (S03) | Warn while there is time to find staff | O01 |
| Face-to-face | A permitted practitioner sees the patient for the main reason for care | 90 days before to 30 days after start of care (S09) | Track the record itself, including what it says | O30 |
| Full assessment | OASIS and the comprehensive assessment | Within 5 calendar days of start of care (S03). Sent to CMS within 30 days of completion (S50) | Check edition, logic and agreement with the chart | O28 |
| Admission notice | The agency files the notice with Medicare | Accepted within 5 calendar days after start of care (S10, S53) | Track rejections against the original clock | |
| Plan of care | The practitioner orders care and signs | Reviewed at least every 60 days and when the patient changes (S04) | Match orders, visits and goals. Track unsigned orders | O30 |
| Visits | Nurses, therapists, aides and social workers deliver care | Ordered frequency and duration (S04). Medicaid home health also needs electronic visit verification (S141) | Keep three yeses for each visit (HH-551). Compare what was ordered, scheduled, done and written, and match the visit record (HH-150) | O04 |
| Supervision | A nurse or therapist checks aide care | Every 14 days with skilled care, every 60 without (S07) | Track what's due and what was found | |
| Change in condition | Decline, new problem, refusal or hospital stay | Alert the practitioner promptly (S04). Reassess within 48 hours of return home or on the ordered date (S03) | Connect the change to orders, risk, schedule and payment | O08 |
| Payment period | Medicare pays by 30-day period | Low-utilization thresholds are recalculated each year (S12) | Show payment effects to finance only, never beside a clinical question | O09 |
| Recertification | Care continues past 60 days | Reassess in the last 5 days of the period (S03) and recertify at least every 60 days (S09) | Show what evidence supports continuing | O30 |
| Discharge or transfer | Goals met, patient choice, or needs the agency can't meet | Permitted reasons only (S05). Summary within 5 business days, or 2 for a transfer (S48) | Confirm the next provider has what it needs (S51) | |
| Claim | The final claim goes out | Pre-claim or postpayment review in covered states (S19). Indiana wants a person to review some claims before software sends them (S136) | Hold unsupported items, link the review decision, and send it once a person has authorized it (HH-317) | O11 O22 |
| Payment and audit | Payment, denial, appeal, refund or audit | Deadlines vary by payer and program | Reconcile to the cent and reopen when facts change | O09 |
| Survey | An approved vendor surveys patients | Independent vendor only (S11) | Bring results back and connect them to care within confidentiality rules | O20 |
| Quality and payment year | Public ratings and value-based purchasing | 90 percent OASIS rule (S17) and up to 5 percent either way (S16) | Project early and explain what moved | O28 |
| Improvement | The quality program tests changes | Governing body duty (S06) | Show whether each priority worked | O23 |

Medicaid, Medicare Advantage and commercial plans change several of these clocks. Each needs its own row set.

## How many people get missed

Homecare Homebase estimates that 4.3 million referred patients a year are never admitted, and that about 64 percent of referrals turn into admissions (S104). It's a vendor's number with no published method. In a later report from the same company, 63.3 percent of providers said they turn referrals down (S106). WellSky reports that acceptance rose 5.3 percent over the past year while patients got sicker (S105). The exact figure isn't settled. Any version of it is large enough that these people have to show up in every plan.

What FAITH can learn about them is limited. A referral source may share what happened afterward only for certain purposes and when both sides had a relationship with the patient (S86).

## What each person sees

All seventeen answers from your list, in four groups (HH-063). The first line on screen is the one thing that person can still change. The rest opens from there.

| Group | Answers |
|---|---|
| What's going on | What's happening. Why. Why it matters. What evidence supports it. Which requirements apply |
| What it means for you | How it affects you and everyone else. What you can do within your authority. What else you could choose |
| What to do and by when | When to step in. How much time is left. What's likely to follow. What has to be sorted out first. Who else is needed |
| Did it work | Was it done. Did it work. Did it last. What's next |

The same event reads differently for each person. A nurse calls in sick:

- **Scheduler:** three visits need cover by noon, and one of them can't move.
- **Field nurse:** one extra stop at 2 pm, eleven minutes away, with wound supplies already in the car.
- **Clinical manager:** one patient has been declining for three visits. Keep her visit today.
- **Biller:** nothing to do unless the visit is missed.
- **Branch director:** fourth sick call this month in the same territory. Look at the workload.

## Before FAITH interrupts anyone

A charge nurse doesn't call the trauma team for every abnormal lab. She knows who's in a room, who's already behind and who can do something about it. FAITH does that work before it sends anything (HH-357, HH-358).

It starts with one person's real situation: how much they already have, how many things they're holding at once, how often they've been pulled away, who else is on, what only they can do, what they'd have to put down, where they are, whether they're driving, whether they have a signal, whether they're on the clock and who's on call. registers/TRIAGE.csv has all twelve, with what each one can't be used for.

Then it answers your eleven questions. They come down to four:

| Question | What it settles |
|---|---|
| Does this need a person at all? | FAITH may be able to fix it, or somebody already has |
| Is this the right person? | They have to be able and allowed to do something about it |
| Is now the right time? | How long is left, what they'd stop doing, and whether it can wait for their next visit or break |
| Does someone have to be told anyway? | A rule, a contract or a policy may require it, fixed or not |

**Four facts, checked apart (HH-498).** The on-call list says Maria. She's licensed. She's authorized. She's also in surgery with her own knee. Paper got two out of four right.

| Fact | How FAITH knows | What it isn't |
|---|---|---|
| Qualified | License, training and skill checks | A job title |
| Authorized | The structure map and today's delegations | Being good at it |
| Available | The schedule, the coverage list and whether she's answering | A name on a list |
| Able, right now | How far away she is, what she'd have to put down, what she's already carrying | Willing |

Whoever is responsible on paper still is. FAITH just doesn't wait for them to fail before it finds someone who can act.

**Eleven situations you named (HH-499).** registers/TRIAGE.csv has a row for each. A few change the plan the most:

- **A nurse is already in the home.** She's the closest help there is, so she gets it before she leaves, and nobody else gets paged.
- **The patient says no.** Somebody makes sure she understood, her practitioner hears, and FAITH stops asking. It comes up again only if something changes.
- **The person who'd get the message helped cause the problem.** Someone else judges it. They still get to answer.
- **There's nobody left to send.** That's one emergency for the whole agency, and it goes up as one (specs/16).

**Location is personal.** FAITH works from the schedule first. Using a phone's location needs notice or consent where the state asks for it, and it's never used to score anyone (HH-155). **After hours counts as work.** Getting a message isn't work. Having to act on it is, so FAITH waits for paid time, finds whoever is on duty or sends the minutes to payroll (HH-154).

Here's one finding handled for three people. The names and numbers are made up.

- **Friday, 4:20 pm.** A discharge summary says the water pill was doubled. The agency's list still has the old dose.
- **The field nurse** is drawing up insulin. FAITH waits eleven minutes and puts it at the top of her next stop.
- **The clinical manager** gets nothing. The nurse has it, and the visit is tonight.
- **The pharmacy question** never reaches a person. FAITH already matched the new prescription and wrote down where it came from.

If the nurse's visit had been Monday, the clinical manager would have heard at 4:20.

**A manager with 150 patients.** You described her: hospital stays, call-outs, missed visits, doctors calling back, late notes, family complaints and tomorrow's schedule, all at once. FAITH should be taking things off her desk. Here's her morning with your numbers, and 47 medicine problems across the agency:

| How many | Where they stand | What she sees |
|---|---|---|
| 29 | Already handled, and proved | A number she can open |
| 9 | Settled in approved ways | A number she can open |
| 6 | A qualified clinician has each one | Six names, one line each |
| 3 | Need her | What FAITH found, the evidence, what to do, the other choices and the time left |

The four rows always add up to 47. If one of the 29 comes undone at noon, she has four (HH-501). Meanwhile FAITH is working out why there were 47 in the first place (HH-502).

FAITH also counts what every part of itself is asking of her. Six good reasons to message one person at 2 p.m. become one message, with the one that can't wait on top (HH-504). At the end of the month it shows work taken away beside work added, for her and for every other role (WM-100).

## What a person gets when they're needed

Thirteen parts, shortest form first (HH-360). Seven were already in the seventeen answers. Six are new, and they're the ones that save a phone call.

| Already in the seventeen | New with Question 12 |
|---|---|
| What's happening | What's already been tried, by anyone |
| Why it matters | What FAITH already finished |
| The evidence | What's still open |
| What to do | What each alternative would lead to |
| The alternatives | What waiting costs, and when |
| The real deadline | How sure FAITH is, and what would change its mind |
| What it means for care, money and operations | |

It reads like a good handoff:

> Approve the on-call nurse for Sunday morning. Mrs. A came home today, and her first visit is due by Sunday at 4. Two nurses said no. The order and supplies are ready. The other choices are the sister branch, or a call tonight and a visit Monday, which misses the deadline. After noon tomorrow nobody is on call. The hospital's medicine list may be out of date.

**The money part depends on the job.** A director sees cost. A nurse never sees dollars beside a care or charting question (HH-025, HH-153). That line is my reading of "applicable," and you can change it.

**Gauges open the same way.** One look gives the number, its direction and its age. From there each gauge connects to six things: the evidence, what's contributing, the trend, what it's related to, what can be done and what happened after (HH-362).

**What stayed quiet is one tap away.** Every screen has the same three buttons: why am I seeing this, this is wrong, and what else is there. The last one opens findings in that person's own area that FAITH decided not to push, with the reason for each (HH-363).

## Every way to use FAITH

You listed 23, and registers/SURFACES.csv has a row for each: who uses it, what it's for, what it adapts to, what happens with no signal and whether it needs somebody else's yes. They come down to five kinds.

| Kind | Which ones | What has to hold |
|---|---|---|
| FAITH's own screens | Desktop, web, phone, tablet, workstation, command center, tactical displays, gauges and dashboards | The same answer on every one |
| Inside someone else's software | Embedded in the chart, point of care | The vendor's yes, and the patient on screen is the patient acted on |
| Talking, hearing and sending | Voice, notifications, documents, pictures | It works with gloves on and a patient listening |
| Teaching FAITH the work | Drawing a workflow, uploading a flowchart or protocol, recording a task with permission | Showing it never grants permission to do it (HH-030) |
| Everyone else | Patients and caregivers, enterprise administrators, other companies' software, and whoever manages connections | Each sees only what's theirs. What patients see is open (O10), and so is who may connect (O53) |

**Patients and caregivers get a line of their own (specs/17).** They don't download anything. Registration starts it, they say yes once, and after that it's one number that tells them who's coming, asks what they're running low on and listens to what they write back (HH-523 to HH-535). A clinician texts or calls them from the same number, so nobody has to hand out her own. When a patient writes something that could be an emergency, specs/19 takes over.

**It bends to the moment.** A nurse with her hands in a wound gets one line and a sound. The same nurse at her kitchen table at 7 pm gets the list. Seven things decide which: role, authority, place, device, what she's doing, how loaded she is and what she has to decide (HH-440). Where she is comes from the schedule first (O36).

**One place to write it.** If the answer already lives in the chart, FAITH reads it there. If FAITH needs something the chart can't hold, it asks once and puts a copy where the chart keeps such things, when that's allowed. An agency where people chart twice has been handed a second job (HH-441).

**Everything shows its age.** "Live" means FAITH saw it as it happened. Anything else says when it happened and when it got here. A frozen feed has to stop looking live inside its own time limit (HH-434).

**Working with no signal.** FAITH's own app holds today's patients, limited and encrypted, checks a few things on the device and sends the rest later. On Homecare Homebase's field app, a visit can stay on the device until it syncs (S204), so live help there needs FAITH on the device or inside the app (O03).

**Built for everyone from the start.** Federal rules now name an accessibility standard for organizations that take HHS money, due May 11, 2027 for those with 15 or more employees and a year later for smaller ones (S249). Whether each agency is covered is for counsel. FAITH builds to it either way (HH-170).

## Where each person's conversations live

You asked for a workspace that fits each person's real role, duties, patients, authority and work (HH-568). registers/WORKSPACES.csv has a first draft for 27 roles: what it opens to, which conversations are theirs, who they can reach in one step, what may interrupt them, what happens after hours, what they don't see and where their open work goes when they leave. They're words so far, with no screens drawn.

Three things hold for all of them.

- **It starts from the work.** A nurse opens the patient and talks from there, so nobody has to say which Mary they mean.
- **One buzz has to earn itself.** It's hers, it can't wait, and she isn't driving (HH-906). Everything else is there when she looks.
- **Nobody's stuck with a private pile.** When she's off, what she owed people belongs to someone by name.

specs/18 has the visit board, tomorrow's answer and how an important message gets followed until people are doing it.

## Leaders are users too

Leaders at every level get findings about their own priorities and decisions, with room to answer. How FAITH judges is in specs/09, and the route a finding takes is in specs/10. One finding looks different to each person on that route:

- **The leader it's about:** what FAITH found, the evidence, what's likely to follow, other options, what could be gained by fixing it, how long there is to answer, and five ways to answer.
- **The next authorized person:** the same finding, the leader's answer, what FAITH changed because of it and how much time is left.
- **Governing body member:** what has reached them, what was answered, what stays open and whether past fixes worked. They can also see when something was held back and by whom.
- **Independent reviewer:** only the findings sent to them, with the full history of each one.
- **Whoever raised the concern:** that it was received, that someone with authority has it, and what was decided, without exposing them to anyone else.

Business opportunities reach the leader who owns that area, ranked by size, certainty and time left. Most wait for the regular review, so nobody drowns in ideas (RSK-29).

## Who says yes to what

Every role now has a second question on its screen: what's waiting for your yes, and what's running in your name. Four views come out of Question 11.

- **The person approving.** Exactly what will change, for whom, what FAITH isn't sure about, whether it can be undone and how long is left. Similar items come grouped, and the unusual one stands out.
- **The protocol owner.** Every standing authorization they signed, how often it ran, what it got wrong, when it ends and a stop button that works right away.
- **The person who takes over.** When FAITH stops something, they get the list, the deadlines and the manual steps the same hour (HH-340).
- **Anyone who depends on FAITH.** What FAITH can and can't do here today, in one line, before they count on it (HH-339).

An example with made-up numbers. On Monday the records lead sees one line: 31 requests went out over the weekend, 29 landed, 1 is unknown and 1 was refused. She opens the last two and leaves the rest alone.

The clinical manager's screen matters most for scheduling, because federal rules make that person answerable for assignments (HH-143). FAITH can't fill that seat, and neither can Vitalnote (HH-145).

## A way for staff to speak up

Hidden work is easiest to find by asking the person doing it. Proposed in PRP-06: anyone can tell FAITH that the record doesn't match what's really happening, and their name goes only to those who need it. Federal compliance guidance expects a way to report without retaliation (S78). Question 9 settles that sources are protected (HH-077, HH-141). Whether staff can report to FAITH directly still needs your yes (HH-207).

Question 11 adds one more reason to have it. FAITH will ask people to show it how they work, and some of what it learns may change their jobs. Once their job changes, they're told six things: what changed, why, what FAITH does now, what's still theirs, when they have to step in and how to report a problem or push back (HH-394). What they hear before they teach FAITH anything is still open (O46).

## Staying sharp

A medic who hasn't intubated in two years isn't the same medic. The better FAITH gets, the less people practice. So it offers short cases with no help from FAITH, teaches from real mistakes with the names removed, and makes review mean something by mixing in cases where the recommendation is wrong (HH-393). Results are for the person and the educator. They never feed discipline. How FAITH watches for fading skill is in specs/13.

## Roles

Edition 4 drew example layouts for twelve roles (Ed4 p115). Federal rules define fourteen agency roles (S49). Putting the two together shows who still has no designed view:

| Has an example layout | No designed view yet |
|---|---|
| Patient or proxy, field clinician, care manager, intake and scheduling, quality director, revenue integrity, finance director, privacy and compliance, workflow designer, technical operations, clinical safety lead, plan operations | Physician or allowed practitioner, administrator, clinical manager, licensed practical nurse, therapist, therapy assistant, home health aide, medical social worker, OASIS and coding reviewer, biller, contract and payer lead, department, branch and regional leaders, chief executive, owner, governing body, independent reviewer, business development, human resources and payroll |

registers/WORKSPACES.csv now drafts what most of the right column would open to. One layout for field clinician hides real differences. A nurse, a physical therapist and an aide make different decisions, carry different authority and chart different things.

## Open

- Which actions each role can approve, and which ones FAITH starts with (O11). My proposal is in registers/ACTION-CATALOG.csv.
- What staff hear before they teach FAITH work it may take over (O46).
- Which protections you approve, and who keeps the list (O56).
- What goes on each agency's list for nights when nobody answers (O62), and who approves the emergency words (O63).
- Who may open staff conversations in FAITH (O64, with O12, O25 and O36). You settled that FAITH doesn't listen to calls or mine staff talk (Q16-A).
- Who calls an emergency for the whole agency, and what changes when they do (O58).
- Whether physicians use FAITH directly (O30). Either way, FAITH tracks every order, plan and certification until it comes back signed (HH-125).
- What a patient or caregiver sees beyond the texts in specs/17 (O10), how far FAITH goes in talking with them (O59) and what they can change by themselves (O60). Advice sent straight to patients may be a medical device function (O40).
- Who can add to the outcomes leaders are judged on (O32).
- Who receives urgent and protected findings, and how fast (O33).
- Who can see an employee's personal objectives and work activity (O36).
- How FAITH works without a connection in the field (O10).

## Next to add

- One real shift for each role: what they open first, what interrupts them and what they can't leave undone.
- Exceptions for every stage above. Visits have twenty so far, from a refusal to nobody at the door (registers/VISIT-STATES.csv). The other stages need theirs.
- What one day of approvals looks like for a scheduler, a biller and a clinical manager, with the number of taps counted.

## Requirements that live here

HH-008, HH-009, HH-028, HH-030, HH-044, HH-049, HH-063, HH-125, HH-170, HH-207, HH-357, HH-358, HH-360, HH-362, HH-363, HH-393, HH-394, HH-434, HH-439 to HH-441. Full text, tests and status are in registers/REQUIREMENTS.csv.
