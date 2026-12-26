# 17. The patient line

Living draft, checkpoint 0018. Covers F01, F03, F05, F08, F10 and F11. It comes from the two messages you sent about texting patients while Question 15 was open. Your answer to that question made it one part of FAITH Communications (specs/18). "The patient line" is a working name, and the real one is yours to pick. Findings and protections are in specs/16, authority in specs/12, connections in specs/06.

## Settled

- Texting with patients is a whole system of its own inside FAITH, tied to every other part (D93, HH-523).
- It starts from the details entered when a patient is registered. Nobody types them again (D94, HH-524).
- All she has to do is confirm and opt in. One reply does both (D94, HH-525).
- After that, routine texts run by themselves (D94, HH-526).
- They cover supply orders, refills, schedule changes, visit confirmations and other small things like them. The list stays open (D96, HH-527).
- Clinicians can text patients through it (D95, HH-528).
- Visits can be scheduled, moved and confirmed through it (D95, HH-530, HH-531).
- It's one component of FAITH Communications, and calls work the same way as texts (D97, D98, HH-539, HH-545).
- A visit is fully confirmed only when the patient or her representative, the clinician and the governing schedule all agree (D99, HH-551).
- No kind of text is approved to go out by itself yet. Each one gets its own evaluation (D52, D112, HH-377, HH-621).

## The whole thing

```mermaid
flowchart TD
  A[Registration<br/>name, phone, language, contacts] --> B[Check the number<br/>is it hers, can it take a text?]
  B --> C[Intake asks. Then one text:<br/>confirm and opt in]
  C -->|YES| D[Routine texts, by themselves<br/>visits, changed times, supplies, refills]
  C -->|No, or can't text| E[The same service by call,<br/>by a helper or by a person]
  F[A clinician texts from FAITH<br/>the agency's number, never her own] --> G
  D --> G[The patient, or a helper she named]
  E --> G
  G -->|Writes back, at any hour| H[Every reply gets read<br/>danger first]
  H -->|A visit time| I[Book, move or confirm<br/>patient, clinician and chart agree]
  H -->|Supplies or a refill| J[Check her list and orders,<br/>then order]
  H -->|Something new| K[Medicine list, twins and matrix]
  H -->|A question, or can't tell| L[Her clinician or the office]
  H -->|Danger| M[Approved words, a call to her<br/>and a clinician, all at once<br/>specs/19]
  H -->|STOP| N[Everything automatic stops]
```

## One patient, start to finish

Made up. Mary comes home from the hospital on a Monday.

| When | What happens |
|---|---|
| Mon 2:10 pm | Intake registers her and asks on the phone: is it all right to text you at this number? She says sure |
| 2:14 | She gets one text and answers YES. That's all she ever has to do |
| 4:30 | "Dana plans to see you Tue between 10 and 12." She writes back: can she come after lunch, my daughter wants to be here |
| 4:31 | FAITH offers 1 to 3 or 3 to 5. She picks 1 to 3. It fits Dana's route and the order, the chart takes it, and only then does Mary hear that she's set |
| Tue 1:05 | Dana texts from her tablet that she's running 20 minutes behind |
| Fri 10:00 | "Anything new since our last visit?" She answers 1, a new medicine. FAITH opens the medicine check, and a nurse calls her before lunch |
| Next Thu | "Do you have enough to last until Jan 9?" She answers 2. The order goes for approval, and she hears when it's coming |

Look at Friday. In Question 15, FAITH learned about a second blood thinner at 9:40 on a Saturday night, with nobody to call. One plain question on Friday morning would've turned it up while the office was open. She's the one person who knows about a new bottle the minute it comes in the door.

## Signing her up

1. **Registration feeds it.** Name, birth date, phones, address, language and contacts come from wherever the agency registers patients: a live feed, the database copy, a daily list or the referral packet. An agency with none of those types a name and a number once.
2. **FAITH checks the number.** Is it a cell or a landline? Did it change hands? Is it on another patient's record too?
3. **Intake asks her first,** on the call they're already making. It takes five seconds, and it matters. The federal exemption for health care texts covers only a number the patient provided (S140), and what comes with a referral can be the hospital's old copy or her daughter's cell.
4. **One text confirms it and opts her in.** Her YES proves the number works and turns everything on.
5. **No answer?** The nurse asks at the first visit and saves the agency's number in her phone, so she'll know it's real.
6. **Something wrong?** She can fix an address, a language or a contact by telling the nurse or through a secure link, and the correction goes to intake for the chart.
7. **Helpers.** She can name a daughter or a neighbor, say what they may hear about, and that person says yes from their own phone.

If she says no, a person calls her like today. Care never depends on a yes (HH-525).

Each contact is in one of seven states: not asked, asked, on, paused, stopped, wrong number or ended. Paused is for a hospital stay. Ended is for discharge or death, and it happens the same minute FAITH learns of either one. In one health system's records, texts were still going to people who had died (S353).

## What goes out by itself

**The test: would anything bad happen if she never read it?** If the answer's no, a text is fine. If the answer's yes, it isn't a routine text, and a person has to hear her voice (HH-221, my proposal). It's how you'd sort calls at the desk. "Your ride's at 2" can go on a sticky note. "Your potassium's 6.8" can't.

| Kind | What sets it off | What FAITH checks right before | What she can answer | Action |
|---|---|---|---|---|
| Sign-up | A new registration | The number, and that intake asked | Yes or stop | ACT-61 |
| Visit reminder and confirmation | Tomorrow's visits | Still on, still that time, nobody else has asked | Yes, another time, can't | ACT-12, ACT-62 |
| Changed time, running late, different clinician | The schedule moved | The change is real, and the clinician knows | That works, or it doesn't | ACT-63 |
| Other times to pick from | She can't make it | Same clinician, order still met, time held | A, B, C, or call me | ACT-64 |
| Supplies | What should be left is running low | The order is active, and nothing's on the way | Enough, low, out | ACT-65 |
| Refills | A refill is coming due | The medicine is still on her list and isn't a controlled one | Have it, need help, told to stop it | ACT-66 |
| Anything new | A few days since anyone saw her, a doctor's visit or a hospital stay | Someone's there to take the answer | New medicine, fall, hospital, nothing | ACT-67 |
| Storms, holidays, closed office | The agency says so | Who has a visit, power or oxygen at stake that day | I'm fine, or call me | ACT-70 |
| Getting ready | A visit or a blood draw tomorrow | It's in the order, word for word | Got it, or a question | Not written yet |
| Her doctor's appointment | The visit Medicare needs is coming up (S09) | The date, from the doctor's office | Going, can't, need a ride | Not written yet |

**Checked again the second before it goes.** Is she still our patient? In the hospital? Is the visit still at that time? Is it still her number? Did she stop? A schedule can change while a text is on its way out the door.

**One conversation a day.** FAITH starts one a day at most, whichever part of it wants to reach her, and puts everything for that day in it. Signing up, answering her and news about today's visit don't count against that. The federal limit for exempt health care texts is tighter, one text a day and three a week (S140), so anything past it rests on her yes. That's one more reason to keep proof of it (HH-191).

**What never goes in a text that sends itself:** a medicine, a diagnosis, a result, why the visit is needed, money, or a request for her Medicare number.

## When a clinician texts

A nurse with a question about tomorrow shouldn't have to use her own phone. She opens the patient in FAITH and types, talks or taps a ready-made line. It goes out from the agency's number with her first name and role.

- **The patient never sees her own number** (HH-528).
- **One thread for each patient** (HH-529). The automatic texts, the clinicians' texts and the replies all sit in one place. When Dana's off Thursday, whoever covers can see what Dana promised.
- **After hours it goes to whoever's on duty.** Dana's phone stays quiet. If she does answer at 9 pm, that's work, and FAITH counts it so she gets paid (HH-131, HH-154).
- **Anything private goes by a secure link,** pictures of a wound included.
- **She decides what belongs in the chart.** FAITH asks. It never writes the note for her.
- **Other languages.** A machine can handle a time or a yes. Anything critical gets checked by a qualified human translator first (HH-192). Here's why: "once" means eleven in Spanish.
- **After STOP,** automatic texts end. A clinician can still pick up the phone.

## Booking and moving visits

Picture a Sunday at 7 pm. Dana has seven patients on Monday. Today that's seven calls and four voicemails. Here she puts them in order and taps once. Six texts and one automated call go out. An hour later five have said yes, one wants the afternoon and one hasn't answered. FAITH moves the afternoon one, checks the drive and shows her the new route. She makes one call.

I looked for a number on how long nurses spend making those calls and didn't find a good one. The simulated agency and a short time study will have to measure it (WM-112).

**Confirmed means three yeses** (HH-532): hers, the clinician's and the chart's, each read back from where it lives. Until then FAITH uses smaller words: asked for, offered, held, agreed, written. If the chart won't take changes from FAITH, the scheduler gets it with one tap, and Mary hears "we're checking" until it's done.

**A no isn't a schedule change.** If she writes that she doesn't want anybody this week, an ordered visit is about to be missed (PRO-05). A person talks with her that day. Two asks with no answer go the same way.

What she could change by herself is my proposal and your decision (PRP-17, HH-219, O60):

| She asks for | By herself? | Why |
|---|---|---|
| Another time that day, same clinician | Yes, if the clinician's day still works | Nothing about her care changes |
| Another day that week, same clinician | Yes, if every ordered visit still fits and the spacing holds | A dressing every 48 hours can't slide to 72 |
| A different clinician | A person | The clinical manager answers for assignments (HH-143) |
| To skip one | A person, that day | It's ordered care, and she may not feel well |
| The first visit, or one with a deadline | A person | The clock belongs to a rule (S03) |
| Anything inside the hour | A person calls | Too close to trust a text |

## Reading what comes back

People answer automated texts with things nobody planned for. At one large health system, patients sent 38,395 replies in two years, and about 43 percent were nothing the system understood. Those people got a note telling them to call the call center (S353). FAITH can't do that. Every reply gets read as it lands and goes somewhere (HH-533). And what she says becomes part of what FAITH knows about her, marked as her own words (HH-534).

| She writes | What it is | Where it goes |
|---|---|---|
| "yes" | An answer | The visit, the order or the refill |
| "can she come at 3" | A change | Other times (CAP-77) |
| "what time is she coming" | A question on the approved list | FAITH answers |
| "should I still take the water pill" | A clinical question | Her clinician |
| "got new pills from the heart doctor" | Something new | The medicine check (CAP-73), in her own words |
| "yes but my chest feels tight" | An answer and a danger | The emergency words and a person, at once (specs/19). The yes can wait |
| "stop texting me" | Stop | Everything automatic ends |
| "who is this" | Maybe a wrong number | Nothing more goes out until a person knows |
| "he passed away in June" | A death | Everything stops, and a person calls the family |
| A thumbs up to "which time works?" | Can't tell | A person |

**Danger comes first, before anything else gets sorted.** The automatic answer never repeats what she wrote, because the person holding the phone may be the one hurting her.

**Who picks up at 2 a.m.** You settled this in Question 15. Anything that could be an emergency gets the approved words and a call right away, and a clinician is called at the same moment (HH-585, HH-586). Nothing that invites an answer goes out in hours when nobody's there to take one (HH-592). specs/19 has the rest of the night.

**What FAITH may say back by itself** is a short approved list, my proposal (PRP-18, HH-220, O59): who's coming, when, how to change it, what to have ready, when supplies come, the office number, how to stop, and how to check that it's really the agency. Everything else goes to a person. The other choice is a real back-and-forth inside limits, which helps more people and can go wrong in more ways.

## Supplies and refills

**Supplies.** FAITH works out what should be left from the orders, the visits and the last delivery, and asks before she runs low. Her yes comes before anything ships. Medicare's rule for equipment suppliers works that way, and it accepts an automated text as the ask (HH-189, S347, S348). If she goes through ten days of dressings in four, a nurse hears, because the wound may be getting worse.

**Refills aren't as small as they look.** One study found 1.5 percent of prescriptions a doctor had stopped got filled again anyway (S358). A cheerful reminder about one of those puts a stopped pill back in her organizer. So the medicine has to pass a check against her current list before any text goes (HH-222), controlled medicines stay with a person, and the text gives her a third answer: I was told to stop it.

## For people who can't text, or don't want to

About 1 in 20 people over 65 has only a landline or no phone at all, and 78 percent have a smartphone (S356, S357). Home health patients are older and sicker than that. So everything here also comes as an automated call she can answer by pressing a number, through a helper she names, or from a person (HH-535). FAITH keeps comparing the two groups. If people who don't text start missing more visits, that's a problem to fix (RSK-77).

## What it gives the rest of FAITH, and what it gets

| Part | What the line gives it | What it gives the line |
|---|---|---|
| Twins and matrix | What she says, set beside what every system says. A fall nobody charted, or a hospital stay nobody sent word of | Who she is today, so nothing goes to someone in a hospital bed |
| One true medicine list | New bottles, sooner than any feed | The check before a refill text |
| Protections and triage | The first word of trouble | Which replies can't wait |
| Scheduling and capacity | Real answers about tomorrow | Times that work |
| Live Reimbursement Gap Detection | Ordered visits that happen, and the doctor's visit Medicare needs, kept | Which ones are at risk |
| Workforce | Evening calls taken away, and texting time counted as work | Who's on duty |
| Gauges and tactical screens | Visits nobody has confirmed, and replies with nobody's name on them | What to show first |
| Patient survey | She knows when someone's coming. Medicare's survey asks about exactly that, in the communication measure that feeds the star rating (S18) | What patients complain about |
| FAITH's own twin | What it told patients, and what it missed in their replies | When to step back |

## What's already for sale

Texting by itself isn't new, and some agencies already have part of this.

| Company | What its public pages say | What I didn't find there |
|---|---|---|
| Homecare Homebase | Three automatic texts. The patient can confirm a visit (S360, S361) | Writing back with a question, or a clinician texting. A competitor says it does neither (S365) |
| Axxess | Texts the day before and the day of a visit, with a number to call (S362) | Replies. The page is from 2021 |
| WellSky | An app with two-way messages, photos, video and daily check-ins (S364) | Plain texts, or moving a visit |
| QliqSOFT | Two-way texts, consents, confirming and moving visits, translation (S363) | Supplies, refills, and what moves to each chart |
| BloomText | Two-way texts from a separate number (S365) | Any link to the chart |
| CitusHealth | Chat with the family by secure link (S366) | Sign-up, supplies or moving a visit |
| CareXM | Check-ins, and nurse triage around the clock (S367) | Results with numbers, or a price |

None of the pages I read describes a system where her answer changes anything else: holds the wrong refill, starts the medicine check, keeps the week's orders whole or tells the nurse the wound is getting worse. That's the part to be best at.

It also means one patient could hear from two senders. The agency picks one before going live (ACV-37).

## What the law and the phone companies ask

| Subject | What it means here | Requirement |
|---|---|---|
| Her yes | Proof of what she was told and what she said. Courts may differ on what counts, so I'd get it for each kind of text (S343) | HH-191 |
| Size and number | For exempt health care texts: 160 characters, one a day, three a week, the agency's name and number, and STOP that works at once (S140) | HH-147 |
| STOP | Since November 25, 2026, one stop can end just one kind of text (S342). I'd still end everything, then offer to keep visit times | HH-218 |
| Privacy | Reminders count as treatment (S345). Say little, and reach her another way if she asks (S346) | HH-193 |
| The company that carries the texts | Signs a privacy agreement if it stores them (S351) | HH-194 |
| The phone companies | Each agency's number gets registered first, or texts get filtered (S368) | DEP48 |
| Refill reminders | Only for a medicine she's currently prescribed, and nobody can pay more for one than it costs to send (S349) | HH-190 |
| Medical devices | Appointment reminders aren't one, and FDA doesn't plan to enforce its rules on simple medicine reminders (S352). Advice, and spotting danger, need a device review (S90) | HH-136 |
| Saying it's automated | Every automatic text says so. Some states require more when AI is involved (S137, S138) | HH-148 |

I'm not a lawyer. Counsel has to go through this list, state by state, before any agency uses it (DEP22).

## What the evidence shows

- **Visit reminders work.** In seven trials, 78.6 percent kept a clinic appointment after a text and 67.8 percent without one. Texts did about as well as calls (S354). Those were clinics, not homes.
- **Medicine reminders worked in the trials,** and the median patient was 39 (S355). Nobody should promise the same for an 82-year-old with eleven bottles.
- **Real supply texts can look like scams.** The government tells people on Medicare to hang up on strangers offering supplies (S359). One number she already knows, that never asks for money or her Medicare number, is the answer to that.

## How it's tested

Eight scenes, SIM-62 to SIM-69: sign-up day, a nurse's route by text, a day of replies nobody planned for, a refill for something that was stopped, two patients who want the same ten o'clock, a number that belongs to someone else now, a chart that's texting too, and a stolen sign-in. Twelve measures follow it, WM-110 to WM-121. The one I'd watch first is danger in a reply that FAITH missed (WM-115).

Simulation can prove the rules hold. It can't show how many real patients say yes, how fast they answer or what they'll really write.

## Sample texts

Made up, and every automatic one fits in a single text of 160 characters. A clinician, counsel and patients over 75 should fix the words before anyone uses them.

| | Text | Length |
|---|---|---|
| Sign-up | Automated text from Maple Home Care for Mary. Reply YES to confirm your number and get texts on visits, supplies and refills. STOP for none. Call 555-0142 | 154 |
| Visit | Automated text from Maple Home Care: Dana plans to see you Tue between 1 and 3. Reply 1 if that works, 2 for another time. Call 555-0142. STOP to end | 149 |
| Other times | Automated, Maple Home Care: Dana can come Thu 1 to 3, Thu 3 to 5 or Fri 9 to 11. Reply A, B or C, or D and we'll call you. Call 555-0142. STOP to end | 149 |
| Confirmed | Automated, Maple Home Care: You're set. Dana will be there Thu between 1 and 3. Something change? Reply CHANGE or call 555-0142. STOP to end | 140 |
| Supplies | Automated, Maple Home Care: Do you have enough supplies to last until Jan 9? Reply 1 for yes, 2 for running low, 3 for out. Call 555-0142. STOP to end | 150 |
| Refill | Automated, Maple Home Care: A refill is due. Reply 1 if you have it, 2 if you need help getting it, 3 if you were told to stop it. Call 555-0142. STOP to end | 157 |
| Anything new | Automated, Maple Home Care: Anything new since our visit? Reply 1 new medicine, 2 a fall, 3 ER or hospital, 4 nothing new. Call 555-0142. STOP to end | 149 |
| After a worrying reply | Automated line, Maple Home Care. We got your message and we're asking a nurse to call you. If it could be an emergency, call 911 now. Don't wait for us. | 152 |
| After STOP | Automated, Maple Home Care: Stopped. No more automated texts. Want visit times only? Reply VISITS. You can always call 555-0142 | 127 |
| From a clinician | Hi Mary, it's Dana, your nurse from Maple Home Care. I'm running about 20 minutes behind. See you by 10:40. | 107 |

## Where I read between your lines

- **"They can schedule visits"** I took to mean clinicians and patients both.
- **"Confirm and opt in"** I made one reply.
- **"It automates all of that"** starts after the agency has approved each kind once, words included (D52).
- **Intake asks first.** You didn't mention that step. It's one question on a call they already make, and it's what makes the first text safe to send.
- **My additions:** patients choose the kinds, and a call or a helper can stand in for texts. Two more started as mine, and you settled them in Question 15: clinicians' own numbers stay hidden, and confirmed takes three yeses.
- **Saturday night stays out of this.** A text telling her to call before tonight's pills fails the test above, so it isn't a routine text. What FAITH does on a night like that is in specs/19.

## Open

- How far FAITH goes in talking with a patient by itself (O59, PRP-18).
- What a patient can change by herself (O60, PRP-17).
- Whether an agency can start with the patient line before the rest of FAITH (O61). It needs a patient list, a schedule and a phone number, and it doesn't need a chart vendor's yes to begin.
- Who approves the emergency words, and which words from her set them off (O63).
- Whether a patient's word on a visit that never happened should be used to check the record. It's strong evidence, and it's about staff (O36).
- How long threads are kept (O37), and what texts, calls and number checks cost (O16).

## Next to add

- Which registration fields each chart can really send.
- Real prices for texts, calls and number checks.
- Words for getting ready and for the doctor's appointment, and an action for each.
- Each state's rules on texts and on saying that AI is involved.

## Requirements that live here

HH-218 to HH-222, HH-523 to HH-535. Full text, tests and status are in registers/REQUIREMENTS.csv.
