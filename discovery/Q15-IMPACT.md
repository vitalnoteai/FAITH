# What Question 15 changed

Checkpoint 0018 · 2026-12-24

I asked what FAITH may do when nobody qualified can be reached. You answered that, and then you gave me the system around it: one that connects everybody in the agency and everybody outside it, and follows what people say until it's done. For now you're calling it FAITH Communications. The answer is saved word for word in answers/Q15-2026-12-24.txt. registers/Q15-TRACE.csv splits it into 120 parts and ties all 114 written lines to a decision, a requirement and a place in the specs.

## What I had wrong

- **The question was too small.** I asked about one Saturday night. Most of what goes wrong on a night like that starts earlier, in a call somebody meant to return on Thursday.
- **My recommendation stopped too soon.** I had FAITH keep calling up the route. You had it use every step it was already allowed to use, faster and wider as time runs out (HH-536, HH-537).
- **I called people one at a time.** You said not to set an order that gets dangerous when time is short, so calls now go side by side when they have to (HH-590).
- **The patient line stood by itself.** It's one part of a bigger system now (HH-539).
- **Part of this was already yours.** Edition 4 had a section on coverage. It kept offered, received and accepted apart, and it wouldn't send anything urgent to a queue nobody was watching (Ed4-H02). I should've brought it forward sooner. It's credited in registers/INVENTIONS.csv and on the capability pages.

## What it settled

| Decision | In short |
|---|---|
| Q15-A | FAITH uses every appropriate, legal, already authorized step, and gets more urgent, more frequent, wider and broader as time runs out. It never gets more professional or clinical authority |
| D97 | One communication and coordination system for the whole organization, inside and out. The patient line is one part |
| D98 | Registration sets up each patient. One step to sign up, one number the agency owns, clinicians call and text without showing their own, and she never has to know who does what |
| D99 | A visit is fully confirmed when the patient or her representative, the clinician and the governing schedule agree. Every kind of no is kept apart |
| D100 | Managers see every visit, who's confirmed and what's at risk, and can ask whether tomorrow is ready |
| D101 | Staff get a complete place to communicate, set up for the job they really do |
| D102 | The same design reaches everyone outside, and each kind of message has one owner |
| D103 | FAITH works out what a message means, splits it into jobs and checks every one for danger |
| D104 | A possible emergency gets clear instructions right away, 911 included, and FAITH never claims help was sent unless that's verified |
| D105 | No fixed order that wastes the time she has. Eleven kinds of trouble are planned for |
| D106 | Whatever needs somebody qualified stays off until somebody qualified is there |
| D107 | Eleven stages, and none of them proves the next |
| D108 | Communication runs through every twin and the matrix. Two things moving together don't prove a cause |
| D109 | Live Reimbursement Gap Detection runs through every conversation, with care and rights first |
| D110 | One service for every channel, companies that can be swapped, and nothing out of date sent after an outage |
| D111 | It judges itself on ten things, and Wes can run the simulated agency himself |
| D112 | A direction for all of it, and no approval for any single action |

## Where each part of your answer went

| You asked for | What changed | Where |
|---|---|---|
| The patient experience | Eight facts set up at registration, one number, and calls and texts from FAITH | specs/17, specs/18, CAP-75, CAP-81 |
| Visit confirmation | Three yeses, a version on every visit, twenty different answers, and what each kind of change does to a yes | specs/18, registers/VISIT-STATES.csv, CAP-83, CAP-84 |
| What administration sees | A visit board, twelve facts on every visit and a straight answer about tomorrow | specs/18, CAP-85 |
| Inside the organization | First drafts of 27 workspaces, messages that have to land, and handing over | registers/WORKSPACES.csv, CAP-86 to CAP-88 |
| Outside the organization | One record for each partner and six answers for every request, on the connections from Question 13 | specs/06, CAP-90 |
| Understanding messages | Danger first, then every piece with a name on it | specs/18, CAP-82 |
| After hours, and Question 15 | The list agreed in daylight, calls side by side, and coverage that's been tested | specs/19, CAP-91 to CAP-93 |
| The whole lifecycle | Eleven stages and five side roads | registers/COMM-STAGES.csv, CAP-80 |
| Digital twins | Seven things compared for every responsibility. You left it to me whether communication needs a twin of its own, and I said no | specs/04, CAP-95 |
| Money | What a cancellation, a late signature or a call nobody returned does to payment | specs/11, CAP-95 |
| Engineering | One service, twelve ties on every event, fourteen functions and nine failures | specs/20, CAP-94 |
| Real costs | Published prices for a made-up agency, and who pays for each | registers/COMM-COSTS.csv |
| Judging itself, and the pilot | Twenty measures and fourteen scenes. The last scene is a day with Wes at the controls | specs/05, specs/07, registers/SIMULATION-SPECS.csv |

Sixteen capabilities are new, CAP-80 to CAP-95. Every spec and the product map changed.

## What I added past your examples

You told me to look for everything you hadn't listed.

- **55 kinds of communication** you didn't name, on top of the 57 you did. The surveyor at the front desk, the stop order nobody sent the pharmacy, the potassium of 6.8 sitting in an inbox (registers/COMMUNICATIONS.csv).
- **15 more ways a night goes wrong**, from an on-call list that's a week old to the person answering her phone being the one who's hurting her (registers/NOBODY-ANSWERS.csv).
- **Three draft protections.** PRO-40 is a message that could mean an emergency. PRO-41 is a way in that nobody's watching. PRO-42 is something a patient was promised that nobody has.
- **16 outside rules** nobody had written down, from automated voices to care by phone to when deleting has to stop (HH-195 to HH-200, HH-901 to HH-910).
- **Four traps with 911** that could cost a patient minutes (specs/19).

FINDINGS.md has the rest, FND-124 to FND-140.

## Conflicts this answer created

Thirty-two, all in registers/CONTRADICTIONS.csv. It also settled two older ones, CON-91 and CON-101. These fourteen aren't finished.

| What pulls apart | Where it stands |
|---|---|
| Use everything on the list, and nobody has written the list | Needs you (O62) |
| Emergency instructions the second they're needed, and urgent advice can make FAITH a medical device | Needs counsel, then you (O40, O63) |
| One message for every emergency, and someone bleeding needs different words from someone having a stroke | Needs you (O63) |
| FAITH covers every conversation, and staff can talk about their work without being watched | This is Question 16 (O64) |
| Promises get made on the phone, and listening needs everyone's yes in many states | This is Question 16 (O64) |
| No coverage, no capability, and small agencies need the help most | Needs you. Who pays is open (O16) |
| A name isn't coverage until it's tested, and testing wakes people up | Needs you (PRP-22) |
| Administration sees who follows through, and people have to be judged fairly | Needs you (O12, O25) |
| A yes ought to hold, and home health schedules change all day | Needs you (PRP-25) |
| FAITH finishes what it's authorized to finish, and nothing outside FAITH is authorized yet | Needs you, one action at a time (O11) |
| Every conversation gets followed, and every one can be asked for in a lawsuit | Needs counsel, then you (O37) |
| FAITH carries the calls, and that can make Vitalnote a phone company | Needs telecom counsel, then you (DEP56) |
| Patients learn one number, and whoever holds the account controls it | Needs you (PRP-26) |
| Make it easy for doctors' offices, and free help to people who refer can break the law | Needs counsel, then you (HH-909) |

## Where I read between your lines

Change any of these if I got it wrong. specs/18 and specs/19 list the rest.

- **The emergency words run even when nobody's covering.** You said a capability stays off without coverage, and you said she can't be left waiting. Those words send her to 911 and lean on nobody at the agency, so I let them run. Everything that promises a clinician stays off.
- **Danger skips the line, and findings about people don't.** When FAITH finds something about somebody's work, that person still hears first (D20). A patient in danger never waits for that.
- **"Previously authorized" became one written list for each agency,** agreed in daylight, with a date to look at it again.
- **"Appropriate coverage exists" became a surprise test.** I didn't see another way to know it does.
- **Communication has no twin of its own.** It's what passes between the twins. What I kept from the idea is one shared record of who promised what to whom.
- **An old STOP doesn't stop an emergency.** The phone company will block the text, so FAITH calls.
- **Restricting a way in means FAITH stops inviting answers.** She can still write at any hour, danger is still looked for, and she's told the truth about who's there.

## Dependencies it adds

Seven: each agency's phone company (DEP51), counsel's answer on listening to calls (DEP52), a yes before reading staff messages (DEP53), an approved emergency protocol (DEP54), the dispatch number for every place a patient lives (DEP55), telecom counsel (DEP56) and a second company that can carry calls and texts (DEP57). Ten new assumptions and sixteen new risks are in their registers.

## Earlier requirements

All 451 earlier requirements are still there. 111 were added: 87 from your answer, 16 from outside rules and 8 proposals. 14 were adjusted, most of them to point at what you settled.

## What it doesn't do

Nobody was contacted, no message was sent and nothing was built. None of the seventeen new actions is approved. The eleven texting actions, patients moving their own visits without limits, clinical conversations FAITH has by itself and any added professional authority are all right where they were (D112).

## Unresolved

Three new open issues, O62 to O64. O57 is settled. QUESTIONS.md lists all 56 decisions still to come and what waits on each one.

## Next

Question 16 asks what should happen to people's words when they talk on FAITH's lines.
