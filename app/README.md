# FAITH app

**Founder practice.** Open Practice agency to follow one saved patient through the referral desk, visits, billing and discharge. To review a separate batch without adding patients to the agency, choose [Review synthetic charts](exam/SYNTHETIC-PRACTICE.md). Only fictional records are allowed.


All 12 steps: the base, the rule library, intake, ADAPT, tracking with the needs list, what happens between the visits, claims and denials, messages, business development, the leaders' pages with Medicare's measures, the whole agency run from the screens, and the outside exam with a new agency's own copy. The exam hasn't been taken, because nobody outside has written its cases yet. Made-up patients only.

## What works

- Sign-in, My day, Morning handoff, Patients, the chart, the timeline, New today and the log, built from the designs with their logo, colors, type and icons.
- A gauge opens the patients behind it (HH-724).
- Sign in as Cody or any of the 134 made-up staff. Cody can work as anyone.
- The whole made-up agency is loaded: 1,000 patients and 132,346 records.
- Cody sets the day. FAITH sees only what the agency knew by then.
- Each job sees only its own patients and records, and the database enforces it. Money is taken out before a page is sent.
- Every read, change and refusal is logged, and the log can't be rewritten.
- AI use is counted before each call. It tells Cody at 75 dollars in a month and stops at 90. Step 1 uses no AI.
- Each agency has its own database, passwords and keys, from the same code.

### The rule library (step 2)

- 126 rules are kept as data in `faith/rules/`: time limits, visit types, skilled needs, chart sections and payer rules. Each has a start date, an end date and where it came from. Adding a version never erases the old one, so a date in May is judged by May's rule.
- Plain code in `faith/engine/` works out every date for every patient and says which rule it used and what it counted from. No AI runs.
- A chart shows what's late, what's due soon and what needs a person to decide. A clinician can settle a close call there, change it later, and see who decided.
- A question about how the agency works, such as where wound photos are kept, shows once on the home screen with how many patients wait on it.
- Each skilled need is found from the orders and the notes, with the words behind it. When nobody who can meet a need is ordered, the chart says so.
- Saving something reworks only that patient, in about 0.03 seconds. A record that can't be read stops that one patient's dates, and their chart says so in red.
- Governing sources (AD07), the lock screen, proving it's you, choosing a workspace, your profile and session recovery are built from the designs.

### Intake (step 3)

- Drop a referral packet, a PDF with text in it, on the referral page. FAITH reads it on this computer, fills in the registration, and says which page each answer came from. A page it can't read goes to a person.
- Ten checks run on every packet: the face-to-face visit, skilled need, homebound, the order, diagnoses, medicines, who will sign, the payer, getting there safely and other care. Each one is met, not met or can't tell, with the page's own words under it. No AI runs. The words it looks for are in `faith/rules/packet-words.csv`, so a nurse can read and correct them.
- When two records disagree, the four voices page shows what the documents, the order, the clinician and the twins each say, with a date and a source. One person owns it and it has a deadline. A gap never blocks the first visit.
- The 48-hour clock counts from the referral or the day the patient got home, whichever the rule names.
- One question can go to a doctor's office about two pages that don't match. It quotes both, never leads, never mentions payment and always allows neither. It's a stand-in, so nothing leaves FAITH. A person writes down what comes back.
- Saying yes picks a nurse or therapist with an opening that day whose license is in date and whose skills fit. Saying no needs a reason and writes a letter to the office.
- The page where someone says yes or no shows no plan, no price and no partner results (HH-700).
- The registration, the invitation preview and the first visit's form are built. The first visit opens with what only the home can answer.

### ADAPT (step 4)

- Clinicians and aides open `/field` on a phone or tablet. It holds their day, the visit, the note, the chart, the inbox and a screen directory. All 35 screens of design 1.1 are built, plus eight the work needed: the ten function scores, signing, the signed note, one section, an aide's tasks and report, a missed visit, and where to put each part in the chart.
- It works with no signal. Each entry is locked with the clinician's own code and kept on the device until the office says it has it. Turning the device off mid-sentence loses nothing, and sending something twice lands once.
- Say or type the visit the way you'd tell the next clinician. FAITH sorts it into the chart's sections in your words. Every line points to the entry it came from. A number you take back out loud is dropped and shown. Two numbers with no correction become a question.
- Each empty section gets one plain question. A question never leads, never names a score or a code, and never mentions money. Nothing is written in a section nobody spoke about.
- A clinician scores the ten function items before FAITH shows what anyone else wrote (HH-633).
- Signing waits until every section has been opened. A signature belongs to one version of the words. A correction goes beside the first note, with a reason, and only its author can make it.
- The same visit charted on two devices keeps both, and only its clinician picks.
- Each kind of visit opens with its own parts, for nurses, therapists, social workers and aides.
- The office sees the brief, the visit workspace, the four voices of a visit and what doesn't match in the notes (ADP1 to ADP4, EV01 to EV05). A question goes to one person, and the asker keeps it until it's taken.
- No sound is taken unless the clinician taps the microphone, and it shows while it's on. Turning speech into words is left to the device.
- FAITH never asks for a password to the chart. A clinician copies each section over, or an approved connection carries it. Both are stand-ins here.
- AI drafting is off. `faith/adapt/draft.py` is the one place it plugs in, and a checker blocks any word or number that no entry holds.

### Tracking and the needs list (step 5)

- Every patient on service has one list of what's still needed. Each line says what, who, by when, from whom, why it's needed, what's in the way and what closes it. FAITH works the list out again from the record every time something changes. Nobody keeps it by hand.
- A line closes when the record shows the thing was done. A done line stays on the list for 14 days with the record that closed it.
- Each skilled need is asked about again as the visits go on. When the chart shows a need has ended and visits continue, FAITH asks the clinician. "Not improving" is never the reason, and a clinician who types only that is told why Medicare doesn't accept it.
- Care that fits none of the known skilled needs goes to a named reviewer, and never to the biller.
- What success means for the episode is set early and then locked. Changing it takes a reason, and the first one stays on the page.
- Function is shown against the plan: distance walked, help needed, and the ten scores with Medicare's expected score at discharge. The numbers in Medicare's 2026 formula are in `faith/rules/medicare-function-2026.csv`. When an answer the formula needs isn't in the record, the page lists what's missing and gives no score.
- If the chart stops answering, or one record can't be read, the page says so first. A list that can't be whole never looks like an empty one.
- The patient twin, the evidence timeline, the dependency matrix, gap closure, the care plan, corrected results, wound history and assigned work are built from the designs (IN01 to IN04, CL04, CL11, CL16, OP07).
- Handing work over keeps it with the first person until the second one takes it.

### Between the visits (step 6)

- The schedule shows each day by clinician, with the hours they already have, the driving between homes and the visits nobody has taken. A visit that was ordered or planned and never made shows as a gap until someone fills it or gives the reason.
- For each gap FAITH lists who can go and says why the others can't: the license, a skill, the day already full, time off. Each offer waits for a yes. Two people can be asked and only the first yes takes the visit. Nobody sees the patient's name or number before they say yes.
- The next request to a plan opens when the number of visits left reaches the plan's own mark. It comes with the signed notes the plan asks for, and a person sends it.
- The hospital's list, the office's list and what's in the home sit side by side, one line for each medicine. A question to the doctor names the medicine and never suggests the answer.
- An order keeps its history: sent, reminded, signed. A question to a doctor goes once, to one person, with a day it's due.
- When someone goes into the hospital, FAITH asks the office to hold the visits. It never cancels one itself. The page follows the stay through the visit after they're home.
- A renewal shows its five-day window and what's missing from the packet. A discharge shows what has to be done first, then watches for 31 days.
- Coverage is checked at the referral, at each new period and when the month turns. A change goes to the people who bill.
- Anyone who works with a patient can say what they noticed. FAITH puts reports about the same thing together, and a nurse's review has a backup if nobody answers.
- A complaint or an incident opens only for the person who owns it and for compliance. Everyone else sees that one exists, or nothing.
- The schedule, the day's staffing, who can take a visit, the concern review, orders, medicines, the doctor's questions, the hospital path, the renewal, the discharge and the handoff are built from the designs (OP05, OP06, OP08, CL06, CL07, CL12, CL13, CL15, CL17). Five pages had no design and were drawn to match: the approvals, the coverage checks, the concerns list, a case, and the orders to sign.

### Claims and denials (step 7)

- Every claim is checked piece by piece in one fixed order: the signed plan, the orders, the assessment, the face-to-face visit, the notes, the diagnoses, the plan's approval and, for Medicaid, the clock-in record the state matches. A held claim names the one thing it waits on first, and who has it.
- A claim goes only after a named person says yes to it. The yes covers what that person looked at. If a visit, a date, a code, the payer or the amount changes, the yes is out. A line break doesn't end it.
- A file that arrived isn't an accepted claim, and an accepted claim isn't a payment. Each of the nine steps shows by itself, with the days left to file.
- Beside each diagnosis are the provider's own words for it, or the word none. FAITH never offers a different code. A coder decides, and the claim hears it.
- FAITH works out Medicare's payment group from Medicare's own files. When an answer the group needs isn't in the record, it shows a question mark and a range.
- Each denial says which piece was missing and who had it, or shows the proof that the payer was wrong. The reason goes back to the desk where it began, with no money in it and nobody blamed.
- An appeal shows its last day, what's in the packet and what isn't. It's filed once, on a yes for those very pages.
- When Medicare asks for records, the packet is put together from the chart. It's due a week before Medicare's own date, a missing page is named at the top, and it doesn't go without a name on it.
- Every deposit is matched to the payments behind it, and the claims, the payers' notices, the bank and the books have to agree to the cent. One cent off shows as one cent and says where.
- A payment that has to go back needs two people. Whoever writes it down can't be the one who releases it.
- Money that could come in and money that may have to go back are listed apart and never added together. FAITH never says how many visits a payment level needs and never asks for a visit to protect one.
- Only the people who handle money see dollars. A nurse or a scheduler sees what's missing.
- A nurse with a note nobody signed can sign a statement that it's theirs, dated the day they sign it. Nobody can sign it for them.
- RV01 to RV12 are built from the designs. Six pages had no design and were drawn to match: the claims list, the diagnoses, the denials list, the record requests, one request and its packet, and the page that shows whether the totals agree.

### Messages (step 8)

- Every message starts as something that has to happen, and FAITH keeps that apart from the words, the sending and the answer. Sent, delivered, opened, understood, promised, done and checked are seven different proofs. One never stands in for another.
- When a nurse finds something that can't wait, like a sore, swollen leg after hip surgery, FAITH asks what she wants done, times the call to the surgeon, and writes the message to the therapist from the chart. The therapist can't just press OK. FAITH shows what they agreed to do and asks for it back in their own words. The item closes when the result is read and someone has seen the patient again.
- A visit is confirmed only when the patient, the clinician and the schedule agree on the same version of the same time. Change any one of them and the yes no longer counts for the new time. It stays on file as a yes to the old one.
- The scheduler and the clinical manager see who has said yes, who hasn't, and what to do next for each visit. When a patient has several visits in one day, one text asks about all of them, and "all but B" settles the others and leaves B.
- A patient can write back in their own words. FAITH splits "I'm fine with Tuesday but I'm almost out of gauze and I got dizzy" into three things with three owners, and the dizziness goes first. Plain word lists do this, never AI. A yes with a condition on it isn't a yes. Words the lists don't know go to a person within the hour.
- A complaint is read by the people who handle one. The database itself keeps it from the nurse it may be about, on every page, on the phone and in every table. The nurse only sees that something is held back, and who to ask. Anything clinical in the same message goes to the care manager in the same hour, so somebody hurt by a nurse isn't called back by that nurse.
- Words that could be an emergency get 911 words back at once, and FAITH calls the nurse, then the backup, then the manager until a person has it. Nobody at FAITH decides it was nothing.
- Texts never carry a medicine, a result, a reason for a visit or money. Those are said on a call. A call never keeps what was said, only who called, when and whether anyone picked up. A nurse's own number never shows.
- Yes to texts, no to texts and wrong numbers are each kept with the words they came in. A helper hears about visits, or everything, or nothing, as the patient decides, and it can be taken back at any time.
- When a nurse calls out, their whole day opens in order of who can't wait. Nobody tells a patient about a new time until someone has said yes to it.
- Patients and helpers have their own pages: visits, messages, the plan in plain words, requests, costs and who may see what. They sign in with a texted code or a passkey. The database itself refuses them anything but their own line.
- From the phone, a clinician can call through the agency's number, write down the answer once, and tell a patient they're running late.
- CM01 to CM07 and PF01 to PF08 are built from the designs. The page for a danger message, who covers the line tonight, a patient's rights request, one piece of work from start to finish, the finding with every proof under it, and the practice agency had no design and were drawn to match.

### Business development (step 9)

- Every referring office has one page with two halves that are never blended into a grade. One half is the packet: how many came complete, what's missing most, how often the order and the note disagree, and how long an answer takes. The other is the patients: how they did beside patients who came for the same reason.
- An office with fewer than 20 finished episodes shows no share at all. A gap the agency caused, like a late first visit, counts on the agency's side and never against the office.
- Each office gets one request, in one sentence, only when the same gap comes back. The same count is taken again a month later and the page says whether it worked.
- Before anyone promises a start, they see what the scheduler says is really open by service and day, and how old that answer is. If nobody has posted openings, the page says it can't tell.
- Each referral has one line that business development and clinical both read: what was promised, what arrived, whether there was staff, when care started and how the patient did. Once a week both leads see the same five where the promise and the result were furthest apart, and agree on one change.
- When an episode closes, FAITH writes down what it taught. After a clinical lead approves it, the office's page shows the one change, and the next nurse to see a patient like that one gets one question before the visit. Neither says whose episode it came from.
- If one group of patients starts being turned away more often, the administrator and compliance are told, with the referrals behind it.
- An office can sign in and see its own patients, where each one stands and what FAITH is waiting on them for. The database refuses it every other office's patients.
- How good the record is gets counted the same way for referrals, visits and orders, and it's shown beside how patients did and never mixed into it.
- No page here has a place for a gift, a meal, a payment or a favor, and nobody's pay is tied to referrals.
- BD01 to BD03, EX02, EX07 and OP10 are built from the designs. Seven pages had no design and were drawn to match: each day's referrals, openings before a promise, the week's five, the record beside the care, who the agency says yes to, what each episode taught, and the office's own page.

### Leaders and Medicare (step 10)

- A leader's first page has five numbers and what needs a decision. Every number opens to the visits or patients that make it, the list adds up to the number, and each time somebody opens one it's written down.
- FAITH counts every line that's waiting or was late, by branch, by what it is and by who it waits on. It says a branch stands out only when the same thing happened at least five times, happened half again as often as in the other branches, and luck wouldn't explain it after allowing for how many things were looked at.
- For what stands out, it lists what the records show and what they can't show, and it never names a staff member. A leader picks something to try and says who has it. Two weeks later the same count is taken again and the page says whether it came down.
- If the same thing keeps happening in one person's work, that person sees it first, with the records, the rule and where the rule comes from, and can say what got in the way. Their manager sees it two business days later with that answer beside it. When a patient could be harmed, the manager sees it the same day. Nobody above the manager gets a name.
- Everyone can open "Your work" and see everything FAITH holds with their name on it. It matches the database. A complaint or an incident about them is the one thing the page says it leaves out.
- A branch whose schedule never arrived is left out of the totals and named. If the counts themselves don't run, the page says so, because no count and a count of nought aren't the same.
- Every measure is in one library, 29 that FAITH counts today and 563 that are only written down as ideas. An idea says "Not counted here yet" and never shows a number.
- Leaders can lay one day's schedule beside two other choices, look six weeks ahead at cash, see what seemed to help and check a change for as long as they said they would. A what-if moves no visit and nobody else sees it.
- Quality has Medicare's own measures counted from the record, what each one rests on, which assessments haven't gone or came back, the survey answers, and the 80 things the old quality company did with where each one stands here.
- EX01, EX03, EX04, EX06, BD04 to BD06, IN05, IN06, ME01 to ME04 and QA01 to QA07 are built from the designs. Seven pages had no design and were drawn to match: the lines behind a count, the patients behind a measure, the patients behind a quality count, the visits behind a workload count, the patients in a comparison, your own work, and the 80 things the old quality company did.

### The whole agency (step 11)

- Ruth runs from her referral to day 79 with no hands on the database: intake, the visits, the missed medicine, the calf, the surgeon's order, the insurance change, her discharge and the claim.
- A packet can be worked the same way. The practice packet comes in by fax, the ten checks match its guide, and the patient is worked through one start of care, nursing and therapy visits, a call to the doctor on day 9, a discharge and a claim, all from the screens. A fax from a number that isn't on the list, or without MADE UP on its pages, is held unread.
- Cody can add to the agency with nobody writing code: a patient, a visit, an order, a payer or a person typed in, up to 500 from a file, a new visit type or payer rule, and a new step in intake. Each goes in as one batch with a name and a time on it, and one batch can be taken back out. One bad line means none of it goes in.
- Another system's export comes in through a folder of small mapping files a person can read. What FAITH didn't read is listed by table and field, and nothing it brought is live until somebody says yes. Juniper Shoals, an agency somebody else made up, came in this way as its own agency.
- An agency that leaves gets everything back in plain files, opens it, loads it somewhere empty and compares. Then its copy is destroyed, with a dated proof. Complaints, incidents and the log go to the compliance lead, because no other job opens them. The person who confirms the export can't be somebody the founder signed in this week.
- Every kind of flag has three counts, caught, missed and false. When fewer than 8 of 10 are real, the kind moves to a quiet list and stops interrupting people. A protection or a notice a rule requires never goes quiet, whatever its count.
- When the chart is down, everyone still has the last known schedule, addresses, allergies and high-risk medicines, each with its age. When it's back, each visit written in FAITH meanwhile is held beside the chart's copy, and a person settles the ones that differ.
- Pressing a button twice, or again after the line dropped, does the thing once. A form that changed under somebody keeps what they typed and shows both versions. A list that didn't come whole says so and is never called empty.
- Starting work, changing jobs and leaving each happen on a page, and what somebody can see follows their job that minute. Nobody can do it for themselves. A license that has ended, or was never written down, stops new visits. Only the founder gives the jobs that open private cases, and a password that replaces somebody's own is told to the compliance lead and the privacy officer.
- Each of the ten outside connections has a page that says what it is today, a stand-in, and what it would take to make it real.
- AD01 to AD06, AD09 to AD11, AC06, IN07, WF01 to WF04, AS02 to AS05, QA08, ST01 to ST06 and ST08 are built from the designs. These had no design and were drawn to match: adding, batches, what FAITH should catch, leaving, whether the flags were real, people, one person, the 42 protections, the day the chart is down, supplies, writing down an order, and what goes to Medicare.

### The outside exam and a new agency (step 12)

- People who didn't build FAITH can write cases in a spreadsheet, in plain sentences. The guide is in [exam/README.md](exam/README.md), with six examples. A file with a line FAITH can't read is turned away whole, and it says which line and how to fix it. Before the exam runs, the page says back in plain words how FAITH took each line, so a line that was read wrong can be seen.
- The founder's page called "The outside exam" takes the file in, has FAITH work each case on the day its writer named, and seals what FAITH said. Only then do the writers' answers open. After that the same cases can't be run again, under that name or another one. Sealing, opening and finishing each put a line on file, so an exam that was opened and dropped still shows, and a file that was changed after it was sealed is caught.
- A person reads both sides of each case and says whether FAITH's line is the problem the writer meant. Until somebody does, a planted problem counts as missed. Every unsafe miss needs somebody's own words before the exam can finish.
- An exam counts for a release with 100 outside cases or more, about 6 in 10 of them with nothing wrong. **None have been written yet, so this hasn't been met.** The six on file are the builders' own and never count.
- One command opens an empty copy for a new agency, with its own database, logins, keys and settings. Another puts Ruth in to try it. A third clears it, checks every table for every made-up name, and changes every key, so nothing from the trial opens anything afterward.
- FAITH can't tell practice from real work, so clearing stops if anybody wrote anything down since the trial went in. It says how many patients, visits, notes and settings there are and names the people, and it clears nothing until it's told those go too.
- If the machine stops partway through opening, trying or clearing, the same command finishes the job, and nobody can sign in until it has. It reads what's really in the database first. A copy somebody has worked in, or one that belongs to another set of settings, is left alone.
- A phone that was in the trial forgets it the next time it opens with a signal. If something written on it never reached the office, it says how many things and whose first, and somebody reads them with their code or erases them. Each copy of FAITH has its own locked drawer on a phone, so clearing one never touches a note somebody wrote for another.
- On a phone, saved means it's really on the phone. If the phone is out of room, FAITH says it isn't saved and the words stay in their box. An answer that's cut off by a weak signal changes nothing. One tab at a time has a nurse's work open, so two can't write over each other. If the browser throws out what FAITH kept, what's on the screen stays and FAITH says to keep the page open until it's sent.
- Words typed and not saved stay in their box through a lock, a restart and the next day, and the Sync page lists them with whose visit they're from. If the office can't take one thing, the rest still goes, and the note says which line the office doesn't have. When a visit was charted on two devices, she picks one and every word of the other stays readable. Nothing says sent until the office has it, and a second set of scores that's different is shown beside the first.
- A phone set up before step 12 opens with the code it had and brings everything along. If somebody picked a new code, the old one still opens the older work from the Sync page.
- A new agency starts with FAITH's numbers for 8 rules that are up to each agency, like how fast an order goes out for signature. They're marked as nobody's policy yet.
- Real patients stay off. No command or page here turns them on.


## Start it

It needs Python 3.13, PostgreSQL 16 and pdftotext (the poppler-utils package on Linux, poppler on a Mac).

```
cd app
pip install -r requirements.txt
export FAITH_ADMIN="host=127.0.0.1 user=ADMIN password=... dbname=postgres"
python3 -m faith.cli create marlow "Marlow Home Health (made up)" ../data/made-up-agency
FAITH_AGENCY=marlow FAITH_HTTP=1 python3 -m faith.serve
```

Open http://127.0.0.1:8080. The sign-ins are in ~/.faith/marlow.json on your computer and never in this repository. FAITH_HTTP=1 is only for your own computer. Leave it off anywhere else, so sign-in needs a secure connection. The phone app also needs one on anything but this computer, because a browser won't lock or store charts without it.

### A copy for a new agency

```
python3 -m faith.setup open quillfeather "Quillfeather Home Health" "Coast: Brayford; Anstey" "Hills: Tarn Edge"
python3 -m faith.setup try quillfeather       Ruth and the made-up people around her go in
FAITH_AGENCY=quillfeather FAITH_HTTP=1 python3 -m faith.serve
python3 -m faith.setup clear quillfeather     asks for the agency's name, and then every made-up thing goes
python3 -m faith.setup clear quillfeather everything     the same, along with what people wrote down during the trial
python3 -m faith.setup name quillfeather "The right name"     puts a mistyped name right
python3 -m faith.setup look quillfeather      what's in it, and what stands between it and a real patient
```

Only a copy opened this way can be cleared, and only while a trial is in it, so it won't touch the practice agency or one that never had a trial. Stop the app before clearing and start it again after, because the one that was running still has the old keys.

### Railway and owner email

See [the Railway guide](host/RAILWAY.md) for DNS, the settings volume, owner email confirmation, recovery and release checks. The hosted practice agency keeps date controls available while it recalculates. Open My day once the lists are ready.

### At an address on the internet, from one Windows computer

This runs the practice agency in Docker and gives it an address through the Cloudflare account that owns the domain. There's no hosting bill. It's up while that computer is on, awake and online. In PowerShell:

```
$env:FAITH_ADDRESS='faith.example.com'; irm https://raw.githubusercontent.com/vitalnoteai/FAITH/main/app/host/setup.ps1 | iex
```

- It looks for Docker Desktop and offers to install it, builds FAITH and the made-up agency, opens Cloudflare's own page for a yes, points the address at this computer and opens the page where the founder picks a password. Run it again any time to pick up where it stopped or to update FAITH. It deletes nothing except the key Cloudflare gave it for the whole domain, once it's done with it.
- FAITH calls out to Cloudflare and visitors come back in that way, so no port on the computer or the router is opened. On that computer it's also at http://localhost:8748.
- The founder's first password opens one page, where they pick their own. After that it's no good. If they forget theirs, `$env:FAITH_KEY='a new one, 16 characters or more'` in front of the same line gives them a new first password.
- The settings are in the FAITH-review folder in the user's own folder. The logins and the database are in Docker's own storage.
- If a later FAITH keeps things in a different shape, it won't open the old copy and says so. `FAITH_AGENCY=another` in the .env file builds a fresh one beside it.
- It has only made-up people in it. It isn't set up for real ones.

Any other host that runs containers can use the same package: `python -m faith.host` with `FAITH_AGENCY`, `FAITH_ADMIN`, `FAITH_FIRST_PASSWORD` and a folder that's kept at `/data`. The top of host.py says what each one is.

## Tests

```
python3 tests/run.py                       every test, four groups at a time
python3 tests/run.py test_step2_windows.py one file
```

It makes its own copies of the made-up agency and removes them when it ends. The test that keeps two agencies apart also needs one called test_b, built from a copy of data/made-up-agency/build with a different seed in agency.py.

There are 1,741 tests. On December 28, 2026, 1,740 of them passed in one run on step 12's code, in a little over two hours. Then the setup commands were typed by hand from a fresh copy, and `try` put Ruth in and ended in an error anyway. It's fixed, the last test types every one of them, and the seven files that use what changed passed again.

Before that, a second AI that hadn't written step 11 tried to break it, and the tests ran on all of it joined together. These are the mistakes that mattered, and each one now has a test that fails without its fix:

- The export for an agency that's leaving, and the log of who opened what, both told the administrator that a private case existed and who had it. That job can't open those cases.
- One person could give both yeses where two people are needed, by signing in as somebody whose password they had just made.
- A nurse whose license was never written down could still be booked, because only an ended license stopped it.
- Patients from an import showed before anybody said yes to it, and its staff could have signed in.
- Taking a batch back out left behind the visits charted on its patients. It now says what it would leave, and takes a charted visit whole or not at all.
- If the database stopped halfway down a page, the page could show a short list that looked finished, and work out a share from it.

I also broke the code on purpose in 40 places to see whether the tests notice, and they noticed 38. The other two change nothing I could find a person would see: the browser puts the cursor back by itself, and two pages use the same words.

A full run takes over an hour with three groups at a time when the computer has other work. Each group needs about 1.2 GB of memory, and the database restarts if the computer runs out, so use a smaller -j on a small one.

| Step | Done when | Result |
|---|---|---|
| 1 | Two agencies run from one codebase and neither can reach the other | Passed |
| 1 | Set the clock to June 15, 2026 and nothing later shows | Passed, and on three other days |
| 1 | The answer key can't be read by any part of FAITH | Passed |
| 1 | AI cost tells and stops at the right call | Passed, and with 12 calls at once |
| 1 | The same tests on a second kind of host (HH-720) | **Not run in full.** The package was built and run in Docker on December 28, 2026, with its database on another machine, and 575 of its pages were opened as 30 different jobs with none failing. The tests themselves haven't been run inside it |
| 2 | Every window comes out right on both sides of its limit, for all 1,000 patients, with no AI running | Passed. A second count, written apart from the first, agrees on about 13,500 dates |
| 3 | Ruth's three items open and close on their days | Passed. The order, the medicines and the face-to-face visit open May 4 and close May 5 |
| 3 | The packet mistakes are scored against the key | 198 of 198 caught on the first run, 0 missed |
| 4 | No sentence without an entry | Passed for all 21,676 visits, on the device and in the office |
| 4 | No number changed | Passed. 100 of 100 invented facts were blocked when a stand-in for an AI slipped them in |
| 4 | Every planted gap asked about | Passed. Every section left out the first time gets a question, for every visit |
| 4 | A day with no signal loses nothing | Passed. A whole branch's day offline, two dead batteries each, every word in the office once and in order |
| 4 | All 35 screens match the boards at three sizes (HH-721) | Built and compared side by side. **A person who didn't build it still has to sign that they match** |
| 4 | Charting takes 22 minutes and not 40 | **Not tested.** That's Cody's estimate. FAITH now times every visit, so it can be |
| 5 | Day 21 shows what the walk-through says it shows, worked out from her record | Passed. When the walk-through's story is acted out on her chart, all six lines show with the right dates. Two more show that the walk-through doesn't have, and both are in her record |
| 5 | The expected score agrees with Medicare's own numbers | Passed. 20 cases worked out by hand from Medicare's file match to four decimals |
| 5 | A chart that stops answering never looks like an empty list (HH-663) | Passed |
| 6 | The planted mistakes of these kinds are found, and the ones that only look wrong stay quiet | Caught all 96. The visit check linked 165 documented absences across 127 patients. All 127 stayed quiet for those absences. The original comparison still gives 126 because it counts another gap on the same chart. Five shortfalls and seven visits beyond approval remain flagged outside the key. |
| 6 | The request to the plan opens before the last approved visit, for all 33 patients whose visits ran past (HH-673) | Passed |
| 6 | Only a yes moves a visit, and nobody learns who the patient is before that (HH-676) | Passed |
| 7 | Each held claim names one missing thing | Passed on three days of the year. On May 25, 61 claims are held: 17 for an order, 17 for a signed plan, 14 for an assessment, 6 for the face-to-face visit, 2 for an approval, 2 for a note, and 1 each for the payment group, the clock-in record and a diagnosis |
| 7 | The money ties out to the penny | Passed. Claims, notices, the bank and the books agree, counted from both ends, and moving one payment by a cent shows one cent |
| 7 | Each of the 24 record packets is ready a week early and none goes without a name (HH-684) | Passed. Three packets come up short a face-to-face visit, and the page says so first |
| 7 | The 33 diagnoses no provider wrote show the word none (HH-683) | Passed |
| 7 | Ten claims in a file, three turned down (HH-157) | Passed. Seven wait on the payer, three on somebody here, each with its own count of days |
| 7 | The payment group agrees with Medicare's own program | 202 of Medicare's 211 published cases match. The other nine test how that program turns away a bad date or a blank field, which FAITH reads from its own record |
| 8 | Ruth's day 12 runs from the calf to the closed item | Passed on her chart: the finding, the call to the surgeon, the order, the message to her therapist, the scan, the result and the visit where someone looks again |
| 8 | Every stage is proved apart | Passed. Take one proof away and only its own stage goes blank |
| 8 | A visit counts as confirmed only when all three agree on one version (HH-551, HH-552) | Passed. Every way to take one yes away leaves it unconfirmed |
| 8 | Emergencies in a patient's own words (HH-581) | See the two exams below. No list catches everything, so words nobody knows go to a person |
| 8 | Four hours with no phone company and 200 messages waiting (HH-612) | Passed. None went late with something that had stopped being true |
| 8 | A complaint stays from the nurse it may be about (HH-562) | Passed on 16 pages, the nurse's phone and three tables. I first hid it page by page and missed three places, so now the database holds it back |
| 8 | A patient or helper can reach only their own record | Passed through the pages and straight at the database, for every table |
| 8 | Twenty people over 75 sign up without help (HH-543), and ten kinds of real phones show the name (HH-544) | **Not tested.** Both need real people and real phones |
| 8 | A thousand messages in six languages (HH-580) | **Not tested.** 20 were tried. The danger words were written in English and Spanish, and no translator has checked them |
| 9 | The four offices with poor packets come out as the key has them | Passed on both fictional years. All four were identified from unresolved gaps with no extra labels. |
| 9 | The three offices with sicker patients come out as the key has them | Passed on the [corrected referral benchmark](scorer/README.md#corrected-referral-benchmark). Three of three matched with no extra labels. The original year still matches one of three because it never assigned patients by the intended mix. |
| 9 | Neither gets blamed for the other | Passed in both directions on the corrected year. |
| 9 | No share under 20 finished episodes (HH-704) | Passed for all 10 small offices on the corrected year and all 12 on the original. |
| 9 | An office reaches only its own patients (HH-705) | Passed through the pages and straight at the database |
| 9 | Nobody is promised a start in a week with no openings without a warning (HH-707) | Passed. All 33 promises nobody could staff are found |
| 9 | Fewer patients of one kind accepted is noticed, and a normal month isn't (HH-709) | Passed on a planted drop, and quiet on three days of the year |
| 9 | Nothing about a patient leaves in a lesson (HH-712) | Passed. A name, a number or a date stops it before it's approved |
| 10 | North's cause is found from the counts | Passed. Late news from hospitals and too few therapists both stand out in North and in no other branch |
| 10 | No staff name reaches a leader | Passed on every page a leader can open, and straight at the database. The person's own manager sees a pattern in their work two business days after they do, or at once when a patient could be harmed |
| 10 | Every number opens to the patients behind it, and the list adds up | Passed for every number on the leaders' pages |
| 10 | A person can see everything FAITH holds about them (HH-690) | Passed for a nurse, checked record by record against the database. Complaints and incidents are the one thing left out, and the page says so |
| 11 | Every kind of flag has its caught, missed and false counts (HH-671, HH-715) | Passed for all 24 kinds |
| 11 | At least 8 of 10 are real for each kind | **23 of 24 against the planted key.** It counts calendar dates and recognizes 33 of 60 late first visits. A separate timestamp check confirmed all 60, which brings the count to 24 of 24 under the 48-hour rule. Same-day overruns stay on the chart without interrupting anyone. Both counts are preserved. |
| 11 | Take one rule out and only that kind's score drops (HH-715) | Passed for the four tried. Each went from 33 caught to 0 and no other kind changed |
| 11 | Push a kind under 8 of 10 and it stops interrupting. A protection doesn't (HH-671) | Passed |
| 11 | Ruth from referral to day 79 with no hands on the database (HH-717) | Passed, ten checks on her days, and nothing but the clock was moved. In three places her record doesn't follow the walk-through, and there the test holds FAITH to the record |
| 11 | The practice packet by fax, worked to day 79 (HH-727) | Passed, from the fax to 31 days after discharge, every step pressed on a screen or a phone. Whoever wrote the code had read the packet's guide, so it proves the steps join up and isn't a blind test |
| 11 | A packet Cody made up himself (HH-727) | **Not done.** It needs Cody's own packet |
| 11 | Every page about a patient opens, for the patients FAITH hadn't been tried on | Passed for 25 patients spread over the list on each of two days, more than 20 pages each. All 1,000 takes hours and hasn't been run |
| 11 | No sentence claims more than was measured (HH-722) | Passed for every file here and every page a buyer sees |
| 11 | A nurse who didn't build FAITH reads 100 flags on another agency's patients | **Not done.** It needs a nurse |
| 12 | The exam has at least 100 outside cases and its result is on file (HH-714) | **Not done.** Nobody outside has written a case yet. Everything around it works: six practice cases went in, FAITH's answers were sealed before the writers' opened, and a person's decisions were counted |
| 12 | FAITH can't see the answers, change its own or take the same cases twice | Passed, with two runs at once, a run that was stopped, files changed after sealing and the same case under a new number |
| 12 | Two agencies from one set of code share nothing (HH-718) | Passed. Different databases, logins and keys, and neither login opens the other |
| 12 | Every button works on a new agency's first day, with nobody in it | Passed for all 25 jobs once by hand, and for the founder in every run |
| 12 | Ruth runs on the new setup | Passed, the same ten checks as step 11 |
| 12 | And is then cleared out | Passed. Every table was searched for every made-up name, and the trial's passwords and sign-ins open nothing. The machine was stopped at 30 different moments of opening, trying and clearing, and the same command finished the job each time |
| 12 | A phone from the trial forgets it, and nothing else on the phone is touched | Passed in Chromium with up to five tabs open, an answer that came late, one that never came, and two agencies at one address. Not tried on a real phone |
| 12 | Nothing written on a phone is lost or shown as saved when it isn't (HH-642) | Passed in Chromium for six ways it went wrong before: a cut-off answer, a full phone, two tabs, two people on one phone, a browser that throws everything out, and a trial cleared while a note was waiting. Not tried in Safari or on a real phone |
| 12 | A nurse's words reach the office the way she wrote them, and every button and page on her phone and at her desk says what's true (HH-642, HH-643, HH-645) | Passed in 148 tests, most of them in Chromium, after nine AI reviewers found about 130 faults. Most had been there since step 4, and some came from fixing the ones before. FAITH was then pressed at random on one phone and on two at once, 80 or 90 presses a run, with signal coming and going, until it stopped losing anything |

`tests/test_every_button.py` signs in as each kind of job, opens every page they can reach and presses everything on it.

## Scored against the answer key

`python3 scorer/score.py flags AGENCY` is the only code that opens the key, and it isn't part of FAITH. Use `--keep` to append a run to `scorer/results.csv`. The [record checks](scorer/README.md) explain how to reproduce the latest results. The notes below describe earlier runs.

- Dates: all 289 planted mistakes were caught on the first run, and all 104 cases that only look wrong stayed quiet. It also raised 29 the key doesn't have. 27 are first visits past 48 hours by the clock, where the key counts whole days. Two are second recertifications with no record (MU-0666 and MU-0750). They were left in because the records support them.
- Referral packets (step 3): the first run caught all 198 planted mistakes of six kinds and missed none. All 146 cases that only look wrong stayed quiet. The 27 false ones are the same first visits as above. The words were written by looking at the made-up packets, which repeat the same sentences, so a real hospital's wording will do worse than this. Wording it doesn't know comes back as can't tell.
- Skilled needs: the first run missed 8 of 286 needs for watching a patient. One word rule was added and the third run missed none of any kind. It also finds 268 the key doesn't list, mostly with both an order and a note behind them. For 820 of 1,000 patients the whole list matches the key.
- ADAPT: every one of the 2,806 planted gaps gets a question. The run before that missed 4. Two were asked under another label, which the scorer now counts, and two led to a rule for a section that holds only a number or only how hard it is to leave home. Of 199,508 lines, 197,827 land in the section the key has, 807 in another one and 874 aren't found whole. That's 16 fewer than at step 4, since step 11 stopped cutting a line right after "her husband" or "the nurse", so who said a thing stays with it. It asks 415 questions the key doesn't call for, 277 of them about the plan of care. 330 of 337 numbers taken back out loud were caught, and the other 7 still need work.
- Is it still needed (step 5): FAITH asked about all 30 patients whose need ended while visits went on. It stayed quiet on all 41 who aren't improving and still need skilled care, and on all 11 whose wound closed while teaching goes on. None of its questions gave lack of improvement as the reason. FAITH was run several times while this was being built, and only the last run was kept.
- Between the visits (step 6): the first run caught 676 of 776 planted mistakes of every kind. The other 100 belong to later steps. It raised 44 the key doesn't have: the 29 first visits and second recertifications above, 8 patients short of an ordered visit, and 7 with visits past an approval. As it ships, it catches the same 676 and raises 41, because 3 patients short of a visit went quiet. 1 of the 127 visits missed for a good reason is still flagged.
- Claims and denials (step 7): the first run caught 742 of 776 planted mistakes of every kind. That adds the two kinds new in this step, all 33 notes never signed and all 33 diagnoses no provider wrote. Of the 34 missed, 33 are promises nobody could staff, which belong to step 9, and one is a pair of function scores that disagree. It raised the same 41 the key doesn't have as step 6 did. All 52 claims a payer denied by mistake were left alone.
- Messages (step 8): the same 742 of 776 caught and the same 41 the key doesn't have, so nothing in this step changed what FAITH finds in a chart.
- Business development (step 9): 775 of 776 planted mistakes caught, and the same 41 the key doesn't have. All 33 promises nobody could staff are caught, which was the last kind missing. The one still missed is a pair of function scores that disagree. The first time this was scored it said none of the 33 were caught. FAITH had them. The scorer only asked for the work done patient by patient, and this count is made across the whole agency. The scorer was fixed and both runs are on file.
- Offices (step 9). The first way of counting found 2 of the 4 poor senders and called one other office poor. It found 1 of the 3 with sicker patients and called eight others sicker. The second way holds hospital packets against hospital packets, and home against home, and counts a patient as sicker when people with that reason usually lose ground or end up in the hospital. It finds 3 of 4 with one false, and 1 of 3 with one false. I stopped there, because changing the count until the score looks right would only teach it these offices.
- Why the sicker ones are hard to see: half the offices sent 20 patients or fewer in the whole year. 23 of every 100 patients come for a reason that usually goes worse, so 20 patients bring 4 or 5 by chance alone. An office that size with twice the usual share would be noticed about one time in four. With 70 patients it's nine times in ten. FAITH says nothing when the count can't tell.
- After the count for step 9 was final, I searched a list of field names and it showed one sample row from the office answers. That one office's answer has been in front of me since. Nothing was changed because of it.
- Danger words in a text (step 8). I wrote 490 made-up texts in two sets, and kept the first score of each, before any word was changed because of it. On the first 320, the list alone sent 45 of 100 emergencies in English and 13 of 20 in Spanish straight to 911 words, and a person was told now for 98 and 20 of them. After the list was widened it was tried on 170 new ones: 33 of 65 in English and 10 of 15 in Spanish went straight to 911, and a person was told now for all 80. Six of the 90 that weren't emergencies got 911 words too. After widening again it catches 78 of those 80, but that's no longer a blind score. I wrote the texts and the list, so real patients will do worse than this.
- The whole agency (step 11): the same 775 of 776 caught, 1 missed and the same 41 the key doesn't have, with adding, imports, workflows and the rest in place. `python3 scorer/remove_one.py AGENCY` takes one rule out of a copy and scores what's left. For the four rules tried, that kind went from 33 caught to 0 and nothing else moved.
- The exam and the first agency (step 12): the same 775 of 776 caught, 1 missed and the same 41 the key doesn't have, so the new way of comparing medicines and the changes to notes didn't move what FAITH finds in a chart. These answers were written by the people who built FAITH. No score from outside exists yet.
- Copied vital signs: all 33 are caught now. Step 2's code caught 21, because an oxygen reading taken after suction was read as the first one.

## Known limits

- The outside exam has never been taken. It needs at least 100 cases from nurses, therapists, coders and billers who didn't build FAITH (OD-36).
- The clock doesn't run by itself. The founder moves it. On the hosted practice agency, Day & people stays available during recalculation. Another move replaces the pending date. My day waits for current results. A live agency needs a clock that runs, and that isn't built.
- The exam turns away the same patient and records a second time. It can't tell when somebody rewrites a case in other words, and nothing stops a person with the files from deleting them and the lines in results.csv together, except that the lines are in this repository's history.
- A phone from a trial opens the trial's charts with its own code until FAITH is opened on it with a signal, or for 72 hours. The clear command can't count what's still waiting on a phone, because the office never saw it. It says so, and the phone keeps it until somebody reads or erases it.
- A phone that's out of room can't write anything new down, even with a signal. FAITH says so, and it still sends what was saved before.
- A new agency's patients still get numbers that begin with MU-, for made up. That has to change before a real one.
- The guide for case writers was tried on six cases written by the people who built FAITH. Nobody else has tried to write one yet.
- Juniper Shoals, the agency somebody else made up, came in as its own agency. 733,009 of its 2,705,507 rows were read. Several large tables were left out for size, 19,870 attachments weren't opened, and orders written like "up to 3 a week, taper" weren't turned into visits. The page lists what was left out.
- A test script said yes to the Juniper Shoals import and settled its 122 unread items. A person hasn't. A nurse who didn't build FAITH still has to read 100 of its flags. Thousands of two kinds look wrong there: 4,821 say a visit has no note, and 1,088 say the chart disagrees about being homebound.
- Juniper Shoals takes about three minutes to work out after a change and 5 GB of memory, and many of its pages take 8 to 16 seconds.
- A flag kind that went quiet still shows in Measures, on paper pages and in the comparison during a visit. FAITH counts its wrong flags without being able to name the patient behind a missed one. One person's 20 answers could quiet a kind. Only four of the 24 kinds may go quiet at all, and which ones is my reading: the rest protect somebody or a rule requires them.
- After two people settle that two charts belong to two different patients, nothing shows on either chart yet, and FAITH doesn't say who already got a copy of the mixed-up one.
- The schedule board doesn't offer a visit to check on an aide, an as-needed visit or a therapist's oversight visit. FAITH says when each is due, and they go on the calendar from the Add page.
- A denial shows in the denials queue and not in that patient's own needs list.
- Whoever makes a first password sees it, so they could sign in with it before the person does. FAITH tells the compliance lead and the privacy officer each time one replaces a password somebody had, and the person finds theirs doesn't work. Sending it straight to the person needs a real text or email service.
- The founder can hand out any job, and could wait a week and then stand in for the administrator who confirms an export. On a real agency the founder shouldn't hold a sign-in that hands out jobs.
- Setup reviews and release proofs go by job, so the founder can do each one while working as somebody else. The log says whose hands they were.
- There's no form for a new kind of job and no temporary access. Who sees what changes only in the code, on purpose, and the page says so.
- Only the phone companies can be made to fail from the practice page. Fax, claims and the rest can't be shown down.
- Breach notices need a lawyer for their deadlines, and the page says so. A case about a private matter can be held back for a harmless reason when somebody's last name is an ordinary word.
- These numbers from step 11 are mine and nobody has approved them: 500 lines a file, a first password lasts 7 days and a person's own is at least 12 characters, a license is ending soon at 30 days, a connection is quiet when it's silent longer than any gap in 28 days, 20 answers before a count can quiet a kind, and a match is looked for over 14 days.
- An agency's own steps can go into referral intake only. The other five workflows are maps of what FAITH does today, to read and not to change. A step can't hold back the yes to a referral or the first visit.
- A step that's in place keeps its words after the policy it came from is taken back, and the next draft stops until somebody says what to do. A policy that's only a picture of a page wasn't tried.
- When a policy is uploaded, FAITH looks for patients' names and numbers in it with plain patterns, so a misspelled name gets through.
- The staged scene where an AI adds something nobody said uses a stand-in, because FAITH has no AI that drafts. The schedule kept for the day the chart goes down covers a week ahead.
- The step 11 pages weren't tried with only a keyboard, with a screen reader, in another browser or on a real phone.

- North's two causes are printed in the public test for this step, and I had seen the counts by branch before I picked the cutoffs. So this shows FAITH can count its way to them. It doesn't show it would find a cause nobody knows about.
- These numbers from step 10 are mine and nobody has approved them. A branch stands out at five or more, half again as often as the others, when luck would explain it less than 5 times in 100 after allowing for how many things were looked at. A branch with fewer than 20 patients shows no share. A person hears about a pattern at 4 late in 30 days, or 2 when a patient could be harmed. An action is counted again after 14 days. News of a discharge is late after one day.
- These too, for planning: four finished weeks set what's usual, a day off is a fifth of one person's week, a group of under three people hides its paid hours, two choices count as different at 5 minutes a visit, and a comparison needs 20 patients on each side.
- The cash forecast has no bank balance, taxes or loans in it, because none are on file. It leaves out claims that are on hold or denied, and says how many.
- What seemed to help was tried on 18 pairs of things over 506 finished patients, and none held up. The page says that in place of showing the best-looking one.
- A leader's saved what-if hides its dollars on the page from people who can't see money. Somebody reading the database directly as that person could still see them.
- Medicare's measures can't be shown before and after a change for hospital stays, because the data has no month for them. Every reply in the made-up data is "Accepted", so a rejection was tested by adding one, and Medicare's real wording may differ.
- A survey comment that names a staff member is hidden, and the page says it's hidden.
- Of the 80 things the old quality company did, 1 works here, 31 partly work and 48 don't yet. The page lists each one.
- The step 10 pages weren't tried on a real phone or with a screen reader.

- No real text, call or email goes out. The line, the phone companies and the people who answer are stand-ins, and every page that sends says so.
- Nobody has approved the words patients get, the danger words, the quiet way a patient can say they aren't safe at home, or what an oxygen, sugar or blood pressure number has to be before it counts as danger. The page for texting rules shows all eleven texting actions as not approved, and nothing in FAITH can approve them.
- What an office may see on its own page, and how an agency may use a partner page, still needs a lawyer (O13).
- These numbers from step 9 are mine and nobody has approved them: a gap is raised with an office after 3 times in 90 days, a request is judged after 30 days and 5 more packets, openings can be posted 4 weeks ahead, a note signed by the next day is on time, an office's page shows its last 30 days first, and its sign-in closes after 30 minutes with nobody using it.
- These numbers from step 8 are mine and nobody has approved them: a reply within the hour when it's about how someone feels, by 5 PM otherwise, another way tried after four hours, a nurse has 60 seconds to pick up an emergency before it moves on, and a complaint shows beside a visit for 30 days.
- With no signal, a phone can't tell a nurse that something they wrote may need a doctor. It shows after the next sync.
- The pages for patients are in English. Someone who needs another language gets an interpreter's name and never a machine's translation.
- There's nowhere yet to say that a patient is deaf or hard of hearing, so FAITH still offers a call as one of the ways to reach them.
- If a patient says in one message that a nurse hurt them and that they want to complain, the injury goes in the chart, where the care team reads it. The complaint stays held back.
- A question about three visits in one day takes two texts, because one can hold 160 letters.
- The product document says Ruth is expected to score 45.2 at discharge. Medicare's 2026 formula needs answers her record doesn't have. With likely ones it gives about 57.6. FAITH shows 45.2 as the chart's own number and says it can't check it.
- Ruth's made-up record doesn't follow the walk-through on every day. On day 21 her incision is 5.0 cm and still open, and the extra therapy order is taken on May 28. FAITH shows the record. The walk-through's version is tested by acting it out on a copy.
- These numbers from step 6 are mine and nobody has approved them: a concern is answered by the next business day and an urgent one the same day, a complaint or incident within 10 business days, an offer runs out after an hour, and the schedule runs 8 to 5.
- An office that sends patients to two branches can get a reminder from each.
- No hospital stay in the made-up data has a visit planned inside it, so the question about holding visits only comes up when someone records a stay. That was tested by recording one.
- These parts of step 6 weren't tested: the day 31 form when nobody knows if the patient is home, sending someone back to the hospital from that page, and the forms that pop up on the orders pages at phone and tablet size.
- Nothing is really sent. Claims, appeals, packets and replies go to stand-ins, and nothing in the made-up year has a money reversal or a patient's dispute, so those pages are empty until somebody starts one.
- The made-up agency has no commercial plan. Indiana's rule that a person reviews a commercial claim before software sends it was tested by adding one.
- What Medicare paid in the made-up year is invented. The answers Medicare's payment group needs aren't in the records either, so the group shows a question mark and the price is a range, before the local wage adjustment.
- 12 denials for visits above the approved number look like the plan's mistake by the record. 5 claims are held for a signature that belongs to the next claim. Both follow what's on file.
- How long a plan gives to file or appeal is in each contract, and no contract is on file. Medicare's own time limit for giving money back isn't in the rule library yet.
- These numbers from step 7 are mine and nobody has approved them: somebody asks when there's no word a claim arrived after 2 business days, a claim with no decision in 30 days goes on a list, and a filing limit is raised 60 days ahead.
- The finance lead can't be given an investigation, because that job has no Tasks page yet.
- These parts of step 7 weren't tested: the forms that pop up on the denial and approval pages were pressed by the tests and not looked at in pictures, and on a phone some long labels wrap to two lines.
- These numbers are mine and nobody has approved them: a wound counts as nearly closed at 0.6 of its first length, teaching counts as learned at two of three, watching a patient is asked about after about three weeks, a day holds eight hours and driving is 25 miles an hour.
- The needs list and the two pages beside it need signal. A phone keeps the count with no signal and can't open the list.
- The assigned work page scrolls sideways on a phone. The design only has it for desktop.
- The words ADAPT sorts by were written by reading the made-up notes, which repeat themselves. Real nurses will say things it doesn't know. Those lines wait under Not sorted yet, and it asks. No clinician has approved the word lists.
- Where the working app differs from the boards on purpose: buttons that said Save on a demo say Send when something is sent, no answer is picked ahead of time on a refusal, times carry no zone because the made-up agency has none on file, and each note shows its parts.
- Dictation was tested with a stand-in for the device's own speech. Nobody has tried it on a real phone.
- Charts leave a device after three days without the office, and it locks after 15 minutes. Both numbers are mine and nobody has approved them.
- A signature in FAITH doesn't replace the one in the chart until counsel, the chart company and the agency agree (HH-636).
- A faxed packet that's only a picture of a page can't be read yet. It goes to Intake as unread. No fax number is connected.
- The readers of the 50 questions (HH-699) were AI readers and not people. The last four found no question whose wording shows the answer FAITH wants. Three people still have to read them.
- When a hospital wrote the order, a question goes to the doctor following the patient at home unless a person picks another office.
- A decline can't be undone on a screen yet, and weekend openings aren't known.
- Eight or more made-up discharge summaries give an age one year off from the birth date. That's a flaw in the made-up data.
- An agency made before step 11 has to be made again, because who may see what changed.
- No qualified person has approved any rule's reading yet. The screen says so on each one.
- Business days skip weekends and not federal holidays, so a date can come out a day early and never late. State rules aren't in.
- On June 16, 278 patients on service wait on one answer, how often someone must check on an assistant's work, because state law and the agency's policy set it and neither is on file.
- 18 hip patients have nursing work in their plan and only therapy ordered. FAITH says nobody is ordered for it. That may be a flaw in the made-up data.
- Staff sign in with a password. Passkeys are built only for patients and helpers, and were tested with a stand-in for the phone's own lock.
- The 35 shared records exist as tables. The steps that own them fill them in.
- The made-up data doesn't say when a visit was booked. FAITH takes a week's schedule as known on its Monday, and gives a visit with no hour a place in the clinician's day.
- Record request results show from the due date, because the data has no answer date.
- Who sees what is a first draft from registers/WORKSPACES.csv, in faith/access.py.
- Nine made-up patients have a first visit logged hours before their referral. That's a flaw in the made-up data.
- The screens follow designs 1.1 (phone and tablet) and 1.3 (desktop), and nobody has signed them off yet. Buttons in the designs for later steps are left out until they work.
