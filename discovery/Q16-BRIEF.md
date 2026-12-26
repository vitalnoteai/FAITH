# Question 16 brief · What happens to people's words

Status: answered 2026-12-24. You didn't choose any of these. FAITH uses the clinical record to get that information, and you told me to stay focused on what FAITH is. The question was the wrong one, and the example below assumes something that isn't how FAITH works. Logged as Q16-A and D113. discovery/Q16-IMPACT.md walks through it.

## The decision

When people talk on FAITH's lines, what should happen to their words?

FAITH's lines means calls and voicemail with patients, families, doctors and partners, and messages between staff.

## Why it comes next

You want FAITH to take in every call, voicemail and staff conversation (D97). It can't start until somebody decides what becomes of those words: what gets kept, who can open it and where FAITH stays out. Until then it listens to nothing (ACT-88). Five of the new capabilities lean on what FAITH hears or reads (CAP-80, CAP-82, CAP-86, CAP-89, CAP-92), and writing down calls is the biggest phone cost in the design.

## An example

Made up. It's 4:50 on a Friday. Dana calls Mary about a visit time. Mary mentions she's been dizzy since the new pill, and Dana says she'll look into it. Then her next call comes in, and nobody writes it down.

That night Dana types to another nurse inside FAITH: "I can't keep doing eight visits a day."

The first one could put Mary on the floor by Sunday. The second one is Dana's own business, and she needs to be able to say it to somebody.

## What's already settled

- FAITH takes in calls, voicemail, staff conversations and team discussions (D97).
- Anyone who's authorized can open a visit and see its whole story (D100), and the history stays when people leave (D101).
- When a message holds several things, the original gets preserved. Those are your words (D103).
- Everyone on a call agrees before anything listens, wherever the law asks for it (HH-903). Staff talk about pay and working conditions isn't watched (HH-904).
- A finding about someone's work goes to that person first (D20).

## What we know

- **What gets said doesn't always get written down.** In recorded home health visits at one agency, half the problems patients and nurses talked about weren't in the chart. It's a small study, 22 recordings (S441). In 28 of 32 malpractice claims over care by phone, the call was poorly written down (S442).
- **Being watched costs something.** Among workers who knew they were monitored, 39 percent planned to look for another job. For everyone else it was 21. A review of many studies found no sign that monitoring improved performance (S444). In a small home health study, some nurses worried about supervisors going through the recordings (S447).
- **People go around it.** Across 30 studies, health workers used their own phones where the official way fell short (S424).
- **The law is unsettled.** California and a number of other states want everyone's yes before software listens to a call, and courts are split on AI that does (S383). An employer can't spy on staff who are talking together about their work, or look like it's spying (S387).
- **Nobody has to keep the sound.** HIPAA doesn't ask anyone to record a call, or to keep the recording once it's written down (S443). Once a lawsuit can be seen coming, deleting has to stop (S445).
- **Software sometimes writes down words nobody said.** It was about 1 percent of transcripts in one study, and more for people with aphasia (S446).
- **It costs more than the rest of the phone bill.** For the made-up agency, about $427 a month without it and $899 with it (registers/COMM-COSTS.csv).

## Recommendation

**FAITH hears the work, and private messages stay private.**

1. It listens to calls with patients, families, doctors and partners when everyone on the line has said yes. If Mary says no, Dana still calls her, and picks what it was about from a short list afterward.
2. When the call ends, Dana sees what FAITH heard: dizzy since the new pill, you said you'd check. She fixes it or taps yes, and it's a promise with her name and a time on it.
3. Whatever is about Mary goes in Mary's thread, for the people taking care of her. The written words stay. The sound gets deleted after Dana has checked them, unless there's a hold.
4. Patient teams, assignments, handoffs and announcements are work, so FAITH reads those too.
5. Private messages between staff are closed to FAITH. If one turns into work, either person can hand it over with a tap.
6. A manager who wants to read a conversation she wasn't part of gives a reason. It's logged and the people in it are told, unless telling them would put someone in danger or counsel says otherwise.
7. FAITH never scores anyone's tone, mood or attitude.

**Why.** You've worked both sides of this. The radio and the dispatch line are recorded, everybody knows it, and nobody calls that spying. What's said in the cab stays in the cab, and crews need that. The record that lasts is the report the medic wrote and signed. This draws the same three lines. I drew them by place because software can't leave a message alone for what it says without reading it first. And FAITH doesn't need Dana's message to know she's overloaded. Eight visits a day is on the schedule.

**What it costs.** The phone bill about doubles. Calls start with somebody saying that FAITH is listening, and some patients will say no. FAITH will also miss what's only said in private. If a nurse tells a friend she's scared of a patient's son, FAITH never hears it unless one of them hands it over.

**Where it could fail.** People talk about patients in private because it's quicker. I'd have the phone itself ask before it sends, "Is this about a patient? Put it in her thread?", with nothing leaving the phone. Labor counsel would have to look at that too.

**Two things you'd be changing.** You said to preserve the original communication. A text is its own original. For a call, this keeps the written version Dana checked and lets the recording go. If you want the sound kept too, say so. You also named employee conversations as something FAITH takes in. This keeps one kind of them closed, the private message between two people, unless one of them hands it over. If you want your words taken literally, that's the first alternative below.

## Alternatives

| Option | Why someone would choose it | What it costs, and what can go wrong |
|---|---|---|
| FAITH hears all of it, private messages too, and shows people only the work | Nothing gets missed, even a promise made at 9 at night | Staff have to take our word for it. Software has to read a message to decide it's private, and labor counsel may not allow it |
| Keep everything, and administration can open it | The whole record is there for a complaint, a lawsuit or training, and it's the easiest to explain | The group text comes back. Everything kept can be asked for in court |
| FAITH knows only what people hand it | No listening, no consent to ask for, no added phone cost, and staff trust it from the first day | It depends on Dana having thirty seconds at 4:50 on a Friday. That's the hole you asked FAITH to close |
| FAITH listens live, speaks up before anyone hangs up, and keeps nothing without a yes | It catches the dizziness while Mary's still on the line, and there's no transcript for anyone to go through | If Dana says no or drops the call, it's gone. Nobody can go back later and see what was said, and you asked for every interaction to be traceable (D107) |
| Each agency picks, inside the law | States differ, and so do agencies. A place with a union may need its own answer | Vitalnote builds and tests several versions, and a nurse who works for two agencies gets two sets of promises |

## What each answer changes

- **Work yes, private no.** Sign-up gets one more question, and work conversations and private ones are built as two separate places.
- **Hears all of it.** Labor counsel goes first, and staff get written notice of exactly what's read.
- **Keep everything.** Administration needs a way to search, storage grows, and someone has to manage what courts can ask for.
- **Only what's handed over.** The cost of writing down calls drops out, and the short lists after a call have to be very good.
- **Listen live.** FAITH has to be right in seconds, with no second look.
- **Each agency picks.** It becomes a setting, a contract term and more tests.

## What a yes doesn't do

It doesn't turn on any listening. That action still gets its own evaluation, along with counsel state by state, labor counsel and each agency's yes (ACT-88, DEP52, DEP53). It doesn't decide how long anything's kept (O37) or what leaders may show about one employee (O12, O25). I'm not a lawyer, and counsel has to confirm every legal line here.

## What it opens next

- How long words and recordings are kept, and what sets off a hold (O37).
- What leaders may use the follow-through picture for (O12, O25).
- What goes on the night list (O62) and who approves the emergency words (O63).
