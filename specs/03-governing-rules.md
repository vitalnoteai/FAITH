# 3. Governing rules

Living draft, checkpoint 0028. Covers F04. Summaries only. The rule text has to be read again before anything is built from it.

## Settled

- National standards and regulations are the base logic (D06).
- Law, program rules, state rules, payer terms, accreditation, professional guidance and local policy stay separate, each with its own date and reach (F04).
- A rule change tells each user what to do and by when. FAITH then checks it was done and whether it worked (D07).
- Governing standards also anchor how priorities, performance and competitiveness are judged (D11).
- Rules decide what FAITH may ever do. Some actions are never allowed, whatever the software can do or the customer wants (D31).
- Every rule carries its kind, source, place, reach, effective dates, versions and how a conflict gets settled (D44, HH-346).
- A rule change comes with seven things named: patients, employees, workflows, automations, connections, money and duties (D44, HH-347).
- When a rule or an authority is unclear, FAITH says so and sends it to the right review. It never invents permission (D44, HH-348).
- Having information doesn't mean FAITH may use it. Access, processing, sharing and each use are allowed separately, and the limits travel with the record (D75, HH-456).
- Every agency inherits the same minimum protections, drawn from law, governing bodies, national standards, clinical evidence, professional duty, patient rights and safety requirements Vitalnote has validated (D82, HH-483).
- An agency can add protections or make one stricter, inside its own authority. It can't loosen one (D82, HH-484).
- When a rule says someone has to be told, FAITH can't hold it back because it's sure, or because it reads the rule another way (D82, HH-487).

## Eight kinds of guidance, never mixed

Question 8 named six. Your answer to Question 12 splits two of them, so contracts and professional standards now stand on their own.

| Kind | What it is | Who can change it |
|---|---|---|
| Binding law | Statute, regulation, program rule, practitioner order | The authority that made it |
| Contract | Payer agreements, vendor terms, accreditation the agency chose | The parties, by agreement |
| Professional standard | Scope of practice, coding and documentation standards | The profession or its licensing body |
| Evidence-based recommendation | What good evidence says works | New evidence |
| Competitive benchmark | What others are doing | Nobody here. It moves on its own |
| Organizational objective | What leaders decided to aim for | The leader who owns it |
| Individual preference | What a patient or employee wants for themselves | That person |
| FAITH's own discovery | Something FAITH found | Testing, then a person |

Every screen, report and alert says which one it is showing (HH-039). Where a rule leaves room for choice, FAITH compares the choices.

## Kinds of authority

| Kind | Example | Can an agency trade it away? |
|---|---|---|
| Law and federal regulation | Conditions of Participation, HIPAA | No |
| Program rule | Quality reporting, value-based purchasing, pre-claim review | No, but the agency chooses among permitted options |
| State rule | Licensing, Medicaid, employment law on automated decisions | No |
| Practitioner order | Plan of care, visit frequency | Only the practitioner changes it |
| Payer contract | Authorization rules, timelines, rates | Leaders can renegotiate or accept the cost |
| Accreditation | Accreditor standards | The agency chose to be bound |
| Professional guidance | Clinical practice guidelines | Used with clinical judgment |
| Local policy | Acceptance, escalation, on-call | Leaders can change it within the law |

How conflicts between these are settled is open (O05).

**What every rule in the library has to carry (HH-346).** The exact words and where they're from. Which of the eight kinds it is. Where it applies, to whom and for which payers. The first and last service date it covers. Its version and what changed. Who read it and approved that reading. Test cases on both sides of every date and limit. Any rule it collides with, and how that was settled. registers/DATA-CONTRACTS.csv lists the fields.

**When two rules collide.** If both can be met, FAITH uses the stricter one. If they can't both be met, it stops and asks. That's a proposal for O05, and a person with the right training decides.

**When nobody's sure (HH-348).** A new nurse who can't read an order calls and asks. She doesn't guess, and she doesn't give the drug because nobody said no. FAITH does the same: it marks what's unclear, holds anything that depends on it and sends the question to whoever is qualified to answer.

## Conditions of Participation

42 CFR part 484. Section list checked against S08.

| Section | Subject | FAITH should be able to show | Requirement |
|---|---|---|---|
| 484.40, 484.45 | OASIS privacy and reporting | Each assessment sent on time and accurate (S50) | HH-109 HH-110 HH-124 |
| 484.50 | Patient rights | Choice, notice and permitted discharge reasons, told in plain language she understands (S05) | HH-108 HH-178 HH-187 |
| 484.55 | Comprehensive assessment | First visit, full assessment and updates on time, with every medicine reviewed for harm, clashes, duplicates and doses not taken (S03) | HH-102 HH-103 HH-175 |
| 484.58 | Discharge planning | Options shared and next provider informed (S51) | HH-123 |
| 484.60 | Care planning and coordination | Orders followed and changes reported (S04). Verbal orders taken only by authorized staff (S134) | HH-105 HH-146 |
| 484.65 | Quality program | Priorities addressed and evaluated. A problem that threatens someone's safety corrected right away. Adverse events tracked to their causes (S06) | HH-107 HH-188 |
| 484.70 | Infection prevention and control | Infections tracked and fed into the quality program (S54) | HH-126 |
| 484.75 | Skilled professional services | Qualified people under the right supervisor (S55) | HH-127 |
| 484.80 | Aide services | Training, assignment and supervision (S07, S133) | HH-106 HH-143 |
| 484.100 | Compliance with laws | Licenses and ownership disclosures kept current (S56) | HH-129 |
| 484.102 | Emergency preparedness | Patient emergency plans, contact tracking and yearly exercises (S57) | HH-128 |
| 484.105 | Organization and administration | Governing body duty and acceptance policy (S01). A clinical manager who answers for assignments, and leadership duties that stay inside the agency (S131, S132) | HH-101 HH-107 HH-143 HH-145 |
| 484.110 | Clinical records | Summaries, copies and retention on time, and every entry approved by its author (S48) | HH-122 HH-142 |
| 484.115 | Personnel qualifications | The right credential for each task (S49) | HH-127 |

## When a rule changes

A drug recall is a good model. The notice names the lot. Pharmacy finds every unit that has it, pulls the stock, calls the patients who already got it, and then checks that nothing was missed. FAITH treats a rule change that way (HH-347):

1. Compare the new text with the old and separate real changes from wording.
2. Find everything tied to it: patients, employees, workflows, automations, connections, money and duties.
3. Work back from the effective date to what has to happen this week.
4. Give each affected person their own short list. Nobody else hears about it.
5. Drop affected automations to preparing until they're tested again (HH-335).
6. Check that the change was made, then check that it worked.

An agency can finish step 6 on paper and still be doing it the old way in the field. That's why the last check looks at the work.

## Read again on December 25, 2026

registers/RULES.csv has 48 rules, each with its limit, when the clock starts, who may do it, the section, the date the text was current and the dates it's in force. 21 match Cody's document. For 11 the rule is more exact than the document, 14 aren't in it, and 2 are different:

- **Return from the hospital.** The regulation says 48 hours. The assessment manual, which the document follows, says 2 calendar days. FAITH tracks both and warns on the earlier one.
- **Supervising an aide when there's no skilled care.** It has to be the RN. The document allowed a therapist.

What changes in 2027:

| What | When | What FAITH has to do |
|---|---|---|
| Quality data is due by the 15th day of the second month after the quarter. It was four and a half months | First quarter of 2027, due May 17, 2027 | Count down to the new cutoff, and catch corrections before it |
| The reporting year becomes the calendar year | January 1, 2027 | Score 90 percent on the new year, with July to December 2026 as a short one |
| Patients with other payers count toward the 90 percent | Care that starts on or after January 1, 2027 | Go by the start of care date and not the assessment date |
| New payment rates, weights and low-visit thresholds | Periods ending on or after January 1, 2027 | Use data/medicare/2027 for those periods only |
| Palliative care is written in as skilled care | Visits on or after March 23, 2027 | Leave it off until then |

One change already took effect: since January 1, 2026, whoever does the face-to-face visit doesn't have to be the one who certifies.

The rules were read through a page reader that returns short quotes. Before one is built, its exact words get copied in and a qualified person approves the reading (HH-346).

## Payment, quality and review

| Subject | What matters now | Source | Requirement |
|---|---|---|---|
| Medicare certification | Homebound, skilled need, plan of care, practitioner care, face-to-face encounter | S09 | HH-104 |
| Notice of Admission | Accepted within 5 calendar days. The agency absorbs the penalty | S10 S53 | HH-115 |
| Payment model for 2027 | 2.1 percent update, temporary 3.0 percent reduction, recalculated weights and thresholds | S12 S13 S29 | HH-116 |
| Quality reporting | Assessments are required for every payer. Patients outside Medicare and Medicaid count toward the 90 percent rule when their care started on or after 2027-01-01, or the agency loses 2 points. The measures themselves still use only Medicare, Medicare Advantage and Medicaid patients | S14 S17 S69 S457 S458 | HH-109 |
| Value-based purchasing | The same eleven measures in 2026 and 2027. Up to 5 percent either way | S15 S16 S58 | HH-111 |
| Patient survey | Independent approved vendor. New questions since April 2026 | S11 S17 S18 | HH-112 HH-113 |
| Review Choice Demonstration | Six states now, California from 2027-01-18 if approved | S19 S20 | HH-114 |
| Prior authorization | Electronic route from payers starting 2027-01-01 | S22 | HH-117 |
| Enrollment freeze | New agencies blocked. Existing ones can add locations in the same state since November 13, 2026. Selling a majority within 36 months usually needs a new enrollment, which the freeze blocks | S21 S52 S109 S110 | HH-121 HH-139 |
| Privacy | New HIPAA Privacy rule | S23 | HH-120 |
| Fair use of care tools | Agencies must look for and reduce discrimination risk | S24 | HH-119 |
| Automated decisions about workers | State by state | S25 S139 | HH-118 |
| Electronic visit verification | Required for Medicaid home health since January 1, 2023. A December 2026 federal briefing suggests that states hold or deny claims with no matching record, and puts the middle result at 79 percent against a 95 percent target | S141 S142 S143 | HH-150 |

## Rules that apply because of what FAITH will do

Question 8 asks FAITH to find hidden work, judge leaders, compare competitors and warn early. Question 9 adds findings about owners, protected routes, growth advice and proof of FAITH's own value. Each one touches a rule.

| Subject | What it means here | Source | Requirement |
|---|---|---|---|
| Unpaid work | Work the agency knows about, or should, counts as work time | S82 S83 | HH-131 |
| Overpayments | Report and return within 60 days of identifying one, with up to 180 days to investigate | S84 | HH-132 |
| Governing body | The administrator reports to it. It answers for quality priorities and for findings of fraud or waste. Guidance says boards should ask whether bad news reaches them | S06 S76 S77 S125 | HH-107 HH-078 HH-208 |
| Compliance reporting | The compliance officer should have direct access to the board. Staff need a way to report without retaliation | S78 | HH-141, HH-207 proposed |
| Retaliation | The agency has to prevent it while a complaint is investigated. People who act to stop false claims are protected | S111 S112 | HH-141 |
| Reports the law requires | Staff who notice mistreatment, neglect, abuse or misuse of property report it at once to the agency and to authorities under state law | S111 | HH-140 |
| Reporting outside the agency | Good-faith disclosure to an oversight agency, an accreditor or one's own attorney is allowed. The government told billing companies in 1998 to write to the client within 30 days, then end the contract, report or both within 60 days if serious misconduct continues | S123 S126 | O42 |
| Competitor data | No federal safe harbor for sharing wages, prices or costs. In 2025 a pricing software company agreed to stop using rivals' private data in live advice | S87 S88 S89 S114 S115 | HH-133 |
| Referrals, partners and marketing | Paying or getting anything of value for referrals paid by federal programs is a felony | S113 | HH-138 |
| Buying, selling and expanding | The 36-month rule, the freeze, state licensing, and notice laws in thirteen states | S109 S110 S128 | HH-139 |
| Pooled patient data | Allowed by contract. Returned or destroyed at the end where feasible | S85 S86 | HH-134 |
| Watching work activity | Written notice in some states. No questions about health | S92 S93 S94 | HH-135 |
| Urgent clinical predictions | Likely a medical device function | S90 | HH-136 |
| Testing unproven care | May need research review | S91 | HH-137 |
| Protecting safety findings | Only some analysis can be shielded, and never the medical record itself | S95 | O33 |

**From Question 11.** Acting on its own brings FAITH under rules that reading and advising didn't.

| Subject | What it means here | Source | Requirement |
|---|---|---|---|
| Changing schedules | The clinical manager answers for patient and personnel assignments, and a nurse or other skilled professional assigns each aide | S131 S133 | HH-143 |
| Handing off leadership | Governing body, administrator and clinical manager duties can't go to another organization. Payroll and assessment transmission count as service contracts. Counsel has to say where FAITH falls | S131 S132 | HH-145 |
| Sending claims | The agency answers for each one. Indiana requires a person to review a claim before software submits it to the health plans its law covers. Medicaid is outside that law | S129 S136 | HH-144 |
| Signatures and dictated orders | A stamp isn't a signature. A note written by an AI scribe still needs its author's | S134 S135 | HH-142 HH-146 |
| Calls and texts to patients | One a day and three a week for exempt health care messages, with no billing or marketing in them, and only when the text costs her nothing. Everything else needs her consent | S140 S342 | HH-147 |
| Telling patients about AI | Texas requires written notice. Delaware bars AI from using a nurse's or doctor's title. Other states have their own versions | S137 S138 | HH-148 |
| Signing in | Every user needs a unique identity, and activity gets recorded | S147 | HH-149 |
| Working through an outage | Backup, recovery and an emergency plan are required. Testing the plan is addressable | S148 | HH-151 |
| Learning | A device function can change itself only inside a plan the FDA reviewed | S151 | HH-152 |

**From Question 12.** Triage, attention and keeping context bring in a few more.

| Subject | What it means here | Source | Requirement |
|---|---|---|---|
| Knowing something and staying quiet | Federal false claims law counts ignoring the truth, or being reckless about it, as knowing. What FAITH holds may count as what the agency knows | S171 | HH-156 |
| Questions about charting | A question can't mention payment or scores, can't lead, can't rest on old records alone and can't be repeated until the answer changes | S186 S187 | HH-153 |
| Reaching people after hours | Getting a message isn't work time. Acting on it is | S181 | HH-154 |
| Location and tracking | Some states require written notice before an employer tracks a vehicle an employee uses, and a few ask for consent. Phones need their own check | S182 | HH-155 |
| Filing on time | A Medicare claim has to be filed within a year of the service. An accepted file isn't an accepted claim | S172 S173 | HH-157 |
| Seeing only what's needed | Use and show the least patient information a purpose needs, whatever FAITH holds | S174 | HH-159 |
| Reaching another company's system | Vendor terms can bar AI use or competing products. The law on lockouts is still being argued | S175 S176 S177 | HH-158 |
| Jobs lost to automation | New York's layoff notice asks whether automation was a cause. Other proposals keep coming | S183 S184 | O46 |
| Inventions | Only people can be named as inventors | S185 | HH-160 |
| Matching the right person | Federal safety guidance says to catch near matches early and fix mixed records right away | S200 | HH-161 |

**From Question 13.** Connecting to everything brings in the rules about whose information it is and who may move it.

| Subject | What it means here | Source | Requirement |
|---|---|---|---|
| Cutting an agency off | Nobody who holds an agency's patient records can block it from them, even over an unpaid bill. That covers its vendors, and it covers Vitalnote | S212 | HH-163 |
| Telling an agency about a breach | A company holding patient information has to tell the agency without unreasonable delay, and within 60 days at most. The clock starts when it knew or should have known, so what FAITH's own logs showed may count | S295 | HH-174 |
| Becoming a network | Software that lets more than two unrelated organizations trade patient records can count as a health information network, with duties and penalties | S213 | HH-165 |
| Searching the national networks | Others have to answer only for treatment. Every search says its true purpose and names the agency. Lawsuits over misuse are under way | S239 S240 S241 | HH-164 |
| Substance use treatment | These records keep extra limits wherever they go, and can't support a case against the patient without consent or a court order | S246 | HH-166 |
| State walls | California requires software to wall off certain reproductive and gender-related care, limit who sees it and keep it from leaving the state. Other states have to be checked | S247 | HH-167 |
| Survey answers | An answer is tied to a patient only when that patient agreed on the form | S248 | HH-169 |
| Eligibility checks | Since May 11, 2026, each agency has to enroll with whoever sends its Medicare checks | S230 S231 | HH-162 |
| Records sent with a claim | One federal format, with an electronic signature that meets it, from May 26, 2028 | S244 | HH-168 |
| Records sent to Medicare's reviewers | CMS's own electronic channel, directly or through a handler CMS has approved | S235 S236 S237 | HH-172 |
| Software on a payer's screens | Federal guidance allows it, and the payer's own agreement can still forbid it | S250 | HH-171 |
| Vendor terms on copies | Some bar keeping a lasting copy. FAITH then keeps none | S215 S216 | HH-173 O52 |
| Accessibility | A named standard for agencies that take HHS money | S249 | HH-170 |

**From Question 14.** Looking hard at what must always happen turned up rules the package never named, and one it only measured.

| Subject | What it means here | Source | Requirement |
|---|---|---|---|
| Reviewing every medicine | Each full assessment covers all of a patient's medicines, including duplicates and drugs that aren't working. Only a qualified person can do it | S03 | HH-175 |
| A device that may have hurt someone | Home health groups are named among the places that report. A death goes to the FDA and the maker, and a serious injury to the maker, within 10 work days | S297 S298 | HH-176 |
| An employee killed or badly hurt | 8 hours for a death. 24 for a hospital stay, an amputation or the loss of an eye. The clock starts when anyone at the agency learns of it | S299 | HH-177 |
| Notice before care ends | Two days before Medicare coverage ends, or the agency pays for the extra days. Written notice before care is cut back | S322 S336 | HH-178 |
| Recalls | Carry out the notice at once and pass it on. The federal rule says should, and others may say must | S324 | HH-179 |
| A letter with a clock | 45 days for most Medicare record requests, 30 for a program integrity contractor | S323 | HH-180 |
| People barred from federal programs | They can't work on anything those programs pay for | S201 S325 | HH-181 |
| Staff safety | Connecticut asks for safety information at intake, monthly assessments and reports of threats. Care can't be refused just because of what intake turned up | S320 | HH-182 |
| Who answers at night | Federal guidance doesn't ask for a nurse at 2 a.m. Florida and New York do ask for round-the-clock access. Texas and Arkansas ask for less | S300 to S304 | HH-183 |
| Licensed judgment | California's law starts January 1, 2027, and home health coverage has to be checked. Washington bars AI from calling itself a nurse | S318 S319 | HH-184 |
| Calling 911 by machine | Indiana and Alabama bar it, and other states limit it | S305 to S307 | HH-185 |
| Warning about a threat | A health professional decides. HHS defers to their judgment, and it isn't written for software | S308 | HH-186 |
| Being understood | Plain language, her own language and a form she can use, at no cost to her | S05 | HH-187 |
| Adverse events | Tracked, traced to their causes and acted on, with a check that the change worked | S06 | HH-188 |

**From your texting note.** The patient line (specs/17) brings in seven more.

| Subject | What it means here | Source | Requirement |
|---|---|---|---|
| Her yes to texts | Proof of what she was told and what she said. Courts no longer have to follow the FCC on what counts, so the safe way is written consent for each kind | S140 S343 S344 | HH-191 |
| Stopping | Since November 25, 2026, one stop to an informational text can end just that kind. Exempt health care texts still have to stop at once | S140 S342 | HH-147 |
| Reaching her another way | Reasonable requests are honored, everywhere | S346 | HH-193 |
| The company that carries the texts | It signs a privacy agreement if it stores them | S351 | HH-194 |
| Other languages | A qualified human translator checks anything critical that a machine translated | S350 | HH-192 |
| Equipment and supplies | She says yes before anything ships. No more than 30 days ahead for the ask, and 10 for the delivery | S347 S348 | HH-189 |
| Refill reminders | Only for a medicine she's currently prescribed. Anyone who pays for them can't pay more than they cost | S349 | HH-190 |

Appointment reminders count as treatment, so HIPAA asks for no separate authorization (S345). They aren't a medical device either, and FDA says it won't enforce its device rules on simple medicine reminders (S352).

**From Question 15.** FAITH Communications (specs/18 to specs/20) reaches sixteen more.

| Subject | What it means here | Source | Requirement |
|---|---|---|---|
| Phones or systems down in an emergency | A second way to reach staff and officials, and the names of anyone nobody has reached | S57 S434 | HH-195 |
| Missed care | Try every way to reschedule. If that fails, tell the practitioner, write down what it could do to her and tell her. A frequency doesn't drop because staff are short | S372 | HH-196 |
| Her schedule | She hears promptly when it changes, and what she has in writing matches the plan | S372 S04 | HH-197 |
| Care by phone, video or monitoring | In the plan of care, on the claim under its own code, and never in place of an ordered visit | S374 S375 | HH-198 |
| Automated and AI voices | Her yes first, except in an emergency, and it says who's calling | S140 S381 | HH-199 |
| Emergency lines | No machine calls 911, or a hospital's or doctor's emergency line, for ordinary business | S140 | HH-200 |
| Calling 911 from FAITH | It goes out through the phone in her hand, with that phone's own location | S384 S385 | HH-901 |
| Relay calls | Taken like any other call | S393 | HH-902 |
| Listening to calls | Everyone's yes first, wherever the law asks for it. The company that listens can't use what it hears for itself | S383 S388 | HH-903 |
| Staff talking about work | An employer can't spy on it, or look like it's spying | S387 | HH-904 |
| Orders by text | A text isn't an order. Someone allowed to take it writes it, signs it, and the practitioner signs before the claim goes | S374 S134 | HH-905 |
| Driving | Nobody is asked to read or answer while driving | S426 | HH-906 |
| Personal phones | Paid back where the state asks for it | S427 | HH-907 |
| Carrying calls | Selling calling can make a company a phone provider, with 911 duties and fees | S384 S403 | HH-908 |
| Help for doctors' offices | The same for every office, whether or not it refers | S436 | HH-909 |
| When deleting has to stop | Once a lawsuit or an investigation can be seen coming, nothing that bears on it goes, automatic deletion included | S445 | HH-910 |

Federal recording law and state law don't match, and courts are split on software that listens (S383). You settled that FAITH doesn't listen to calls between people (Q16-A), so this now reaches only voicemail and callers who talk to the automated line.

**From Question 16.** Federal rules define a clinical note as a written, timed and dated notation of a contact with a patient, and the clinical record has to hold them (S448, S48). So a call or a visit that turns up a symptom, a change or a treatment gets a note from the person who had it (HH-911). That note is where FAITH learns what was said.

**Where the minimum comes from.** Each protection says which of your seven sources it rests on, and how firmly. Of the 42 drafts, a rule requires 21, a rule requires part of 17, two are law in some states and two come from your own decisions. That split matters when you go through them. You can change your own decisions. You can't change the 21 (registers/PROTECTIONS.csv).

**When an agency wants to go further.** It can shorten a clock, add a duty or add a protection. It can't use a stricter line to take away a patient's right or send someone past their license. FAITH shows what each added line costs in people's time, because every one makes the others a little easier to ignore (HH-484).

**Whose permission is it?** Think of a chart that comes over with a transfer. You can read it to treat him. You can't post it, sell it or use it to look up his neighbor. FAITH asks four questions about every record: may we see it, may we work with it, may we pass it on, and may we use it for this. A yes to one is never a yes to the next (HH-456).

A proposed federal rule, CRUSH, would tighten enrollment reporting to 30 days, look harder at ownership changes and match visit records before Medicaid pays (S144 to S146). It isn't in effect. FAITH tracks it as proposed and changes nothing yet.

Overtime rules for home care workers are moving. A federal proposal from July 2025 would loosen them (S107), and an agency has asked the Supreme Court to review a judgment of nearly 15 million dollars (S108).

## Dates ahead

| Date | What happens | Source |
|---|---|---|
| 2026-12-28 | Last day to answer comments on more changes to the texting rules | S342 |
| 2027-01-01 | 2027 payment rates, OASIS for every payer counts, payer electronic authorization begins, California automated decision rules due, Colorado act effective with enforcement paused | S12 S14 S17 S22 S25 |
| 2027-01-18 | Pre-claim review reaches California if approved | S19 |
| 2027-01-19 | HIPAA Privacy rule takes effect. Comments close on the proposed CRUSH rule | S23 S144 |
| 2027-01-01 | California's law on AI in licensed work takes effect. Whether it reaches home health agencies has to be checked | S318 |
| 2027-05 | Current six-month enrollment freeze runs out unless extended | S21 S109 |
| 2027-05-11 | Accessibility standard due for organizations with 15 or more employees that take HHS money | S249 |
| 2027-05-17 | First deadline under the shorter window for sending OASIS data, for assessments from January through March 2027. This comes from a trade report, and the rule text governs | S233 |
| 2027-07-01 | California bars discipline based only on automated systems | S25 |
| 2027-07 | HIPAA Security Rule overhaul now expected, after a delay | S149 |
| 2027-07-19 | HIPAA Privacy compliance due | S23 |
| 2027-10 | First star ratings on the new survey questions | S18 |
| 2028-05-10 | Accessibility standard due for smaller organizations | S249 |
| 2028-05-26 | Federal format for records sent with a claim | S244 |
| 2029-05-31 | Review Choice Demonstration scheduled to end | S20 |

## Open

- Who approves an interpretation, and what happens when two rules disagree (O05). The proposal above is mine.
- Which protections you approve, who keeps the list and what it takes to drop a line (O56).
- What goes on each agency's list for nights when nobody answers, state by state (O62).
- Voicemail and the automated line, once counsel has gone through each state's recording law (DEP52).
- Which calls need a clinical note, and how soon (HH-911). That's agency policy, with a clinician and counsel.
- What counts as a material change to an authorized claim (O50).
- How far FAITH goes with review packets (O22).
- State inspection and accreditation readiness (O31).
- Who receives findings that start a legal clock, when counsel is brought in, and which reviews counsel directs so they can stay privileged (O33).
- Whether FAITH or Vitalnote ever reports outside an agency (O42).
- How far a clinical manager's written limits can stretch before an automatic schedule change stops being hers. Counsel should answer it (O11).
- Who answers when an automatic action breaks a rule (O47).
- What counts as a patient's yes to a text, state by state. Counsel has to answer it (HH-191).
- Whether FAITH uses a source whose terms forbid keeping a copy (O52), and what letting other companies connect makes Vitalnote in law (O53).

## Next to add

- Medicaid and licensing rules for the first states, once you name them.
- The CY 2027 rule text itself, table by table.

## Requirements that live here

HH-017, HH-018, HH-039, HH-101 to HH-110, HH-114, HH-115, HH-119, HH-120, HH-122 to HH-124, HH-126 to HH-129, HH-131, HH-132, HH-134 to HH-137, HH-142 to HH-148, HH-150, HH-152 to HH-157, HH-159, HH-163, HH-166, HH-167, HH-169, HH-174 to HH-200, HH-346 to HH-348, HH-456, HH-902 to HH-907, HH-909, HH-911. Full text, tests and status are in registers/REQUIREMENTS.csv.
