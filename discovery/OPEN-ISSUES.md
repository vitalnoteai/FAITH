# Coverage to keep in view

These are interview and research topics, not a fixed sequence or a checklist to present to Cody. Q08 is first. Keep the stable issue IDs when moving a topic into a working document. If an issue is already answered, trace the resolution instead of asking again.

| ID | What the CTO should investigate | Decision to surface when needed |
|---|---|---|
| O01 | Organizational priorities, tradeoffs and what happens when no option satisfies all constraints | Q08. Whose priorities apply, who can change them and how FAITH challenges ineffective priorities |
| O02 | Complete SHP offering by function, data network, service obligation and buyer value | Acceptable partner delivery and equivalent replacement evidence, including surveys and national benchmarks |
| O03 | Current systems, supported vendor interfaces, agreements, export rights, update timing, read and write methods | First environment for demonstration, required integrations, acceptable degradation and limits |
| O04 | Cross-source patient identity, records, conflicting dates, drafts, offline edits, pending signatures and acknowledgments | Which role decides conflicts, what counts as resolution and when an issue reopens |
| O05 | Governing logic, applicable federal, state, accreditation, payer and local rules | How interpreted changes are approved, disputed and communicated, especially when guidance conflicts |
| O06 | Twin boundaries, instance hierarchy, state semantics and cross-twin consistency | Which distinctions belong in separate models, which are comparisons, and how to represent unknown facts |
| O07 | Matrix scale, higher-order effects, directionality, invalidation and causal uncertainty | What can be shown as exploratory, recommended, established or retired |
| O08 | Patient-specific needs, goals, preferences, functional maintenance, progression, evidence burden and safety | Limits of clinical guidance, clinical decision ownership and review of unsupported scenarios |
| O09 | Reimbursement gap detection, underpayment and overpayment, accounting, financial reconciliation, commercial payer variation | What each role sees and what actions are permissible at each stage |
| O10 | Role workspaces, mobile, desktop, embedded use, offline operation, alerts and accessibility | Designing a first shift, critical decisions and verification for each user, including the patient or caregiver |
| O11 | Organization charts, qualifications, coverage, escalations, workflow imports, video demonstrations and uncertain branches | Permissions to alert, assign, draft, commit, cancel, escalate, acknowledge and reverse |
| O12 | Fair comparison across individuals and locations, case mix, disparate effects, privacy and coaching | Acceptable employee-level evaluation, correction rights, transparency and disclosure |
| O13 | Public benchmarks, discovery tests, data rights, transferability and any proposed cross-customer learning | Acceptable use of comparative information, thresholds and evidence needed for new claims |
| O14 | Market, growth, referral, workforce, logistics, capacity, contracts and financial simulations | Which real management decisions and time horizons must be supported |
| O15 | Technical alternatives, deployment, reliability, build environments, test data, staffing and cost scenarios | Founder constraints on resources, portability, time and risk that research cannot settle |
| O16 | Pricing, packaging, buyer procurement, customer onboarding, service costs, support, exit and profit | What an agency should purchase and what recurring service Vitalnote will commit to deliver |
| O17 | Demonstrations and tests using public and synthetic resources, real-world dependencies and unresolved claims | Decisions on live access, independent review, who assesses what, and what Wes should receive |
| O18 | Pilot operations, participating roles, data-use boundaries, support, training, incidents, rollback, stop and expansion criteria | Founder decision points and commitments requiring a partner or another authorized party |
| O19 | Master specification coverage, deferred choices, research status, IP mapping and final artifact review | Authority to consolidate documents, then separately whether and when to engineer |

## Consider these cases while designing questions

- Two patients can each be served individually. Both plans rely on the same nurse at the same hour. Compare the joint schedule and show the effect on every other commitment.
- A field clinician corrects a chart in HCHB. The change reaches another system late. A prior acknowledgment concerns a superseded version. Reconcile by identity, version and evidence before closing anything.
- A financial projection changes while patient evidence remains identical. Reassess the financial obligation without creating a new clinical need.
- A branch’s measure improves after an intervention while another team absorbs extra work. Compare total effort, case mix, unresolved outcomes, patient consequences and reliability before recommending transfer.
- A published change has a later effective date. Identify duties for the preparation period, the effective period and any affected open work. Check whether users implemented the change and what followed.

These are examples for discovery. No outcome, workflow permission or threshold becomes policy through inclusion here.


## Added at checkpoint 0008

These come from reading the whole package against current rules and vendors. The original list above is unchanged. FINDINGS.md explains each one.

| ID | What the CTO should investigate | Decision to surface when needed | Extends |
|---|---|---|---|
| O20 | How the Medicare patient survey is delivered. Only an approved independent vendor may run it | Partner with an approved vendor or seek approval, and what buyers are told until then | O02 |
| O21 | Data partners with ties to competitors. Homecare Homebase lists SHP as a strategic partner and Forcura is now Mosai | First route to real data, and whether any design may depend on one vendor | O03 |
| O22 | Pre-claim and postpayment review, documentation requests and audits | How far FAITH goes in preparing, sending and tracking review packets | O05 O09 |
| O23 | The fixed set of outcomes used to judge priorities | What is in it, who can change it, and who hears that a priority isn't working | O01 |
| O24 | Referred patients who aren't admitted yet | What FAITH may know, keep and show about them | O06 |
| O25 | State law on automated comparisons and work assignments | What FAITH may show or recommend about one clinician, by state | O12 |
| O26 | The simulated agency | How realistic it must be and who judges it | O17 |
| O27 | Patent timing and disclosure | What may be shown or offered outside Vitalnote, and when | O19 |
| O28 | Official quality and payment measures by name. Definitions are now in registers/MEASURES-ADDED.csv. CMS risk adjustment and benchmark files are still needed | Research. No decision unless two official methods conflict | O02 O05 |
| O29 | Older documents that conflict with later decisions, and IDs that mean two things | Settled at consolidation. Proposed dispositions are in registers/COVERAGE-MAP.csv | O19 |
| O30 | Physicians and allowed practitioners, who order care, sign and certify | Whether they use FAITH directly or are reached through channels they already use | O10 |
| O31 | State inspection, accreditation and plans of correction | Whether readiness for these belongs in the first complete product | O05 |

## Added at checkpoint 0010

These come from your answer to Question 8. FINDINGS.md explains each one.

| ID | What the CTO should investigate | Decision to surface when needed | Extends |
|---|---|---|---|
| O32 | Authority above the top leader. The chain of command ends at the person being judged, and an agency picks its own governing body | Q09. Who FAITH answers to when the finding is about the top leader, and who governs the outcomes used to judge leaders | O01 O11 O23 |
| O33 | Findings that start legal duties, such as unpaid work, overpayments, fraud or known harm | Who receives them, how fast, and when counsel is brought in | O05 O09 |
| O34 | Antitrust limits on comparing competing agencies, above all on wages, prices and costs | What a comparison may show, and the smallest group it can use | O13 |
| O35 | Where improvement work becomes research on people | Research for counsel. A decision only if FAITH runs trials across agencies | O13 O17 |
| O36 | How closely to look at work activity to find hidden work and fatigue | How far FAITH looks, what employees are told, and who can see personal objectives | O12 O25 |
| O37 | A history nobody can change, and the duty to return or destroy patient data when a contract ends | What FAITH keeps after a customer leaves | O16 |
| O38 | How to estimate an organization's potential, find turning points and hold down false discoveries | Mostly research. The share of false leads you'll accept is yours to set | O07 O13 |
| O39 | Who checks FAITH's own advice | Whether Vitalnote is held to the same protected history as leaders | O17 |
| O40 | Clinical predictions that could make FAITH a medical device | Which ones belong in the first product, and the review path | O08 |

**What Question 8 settled in older issues.** O01 is settled except for the top of the chain, which is now O32. O06 no longer asks for a final set of twins, only a starting set and who approves a new one. O07 has its aims and still needs a method. O14 has its areas and time ranges and still needs lengths. O23 is settled in principle, and the yardstick follows the five levels.

## Added at checkpoint 0011

These come from your answer to Question 9. FINDINGS.md explains each one.

| ID | What the CTO should investigate | Decision to surface when needed | Extends |
|---|---|---|---|
| O41 | Price and independence. A price that rises with what FAITH finds gives Vitalnote a stake in its own findings | Q10. Whether price can ever depend on the money FAITH finds | O16 |
| O42 | The end of the route. Everyone with authority has seen a serious finding, or the reviewer agrees, and nothing changes | What FAITH and Vitalnote do then, and whether either one ever reports outside the agency | O33 |
| O43 | What a customer needs in place before going live, such as an independent reviewer in an owner-run agency. Without one, a protected finding about the owner has nowhere to go | Whether it's required, who signs the contract, and who has to know before it's canceled | O11 O16 O32 |
| O44 | Selling to and advising agencies that compete in the same market | Whether both can be customers, and what FAITH may tell each one | O13 O34 |
| O45 | Who stands behind advice on strategy, contracts, purchases and money | How far that advice goes, and whether licensed people review the largest decisions | O15 O16 |

**What Question 9 settled in older issues.** O32 is settled for who hears findings about the top leader. Who can add to the outcomes leaders are judged on is still open. O11 is settled for one action: FAITH moves a finding by itself to the next person on the route the agency set up, its independent reviewer included. O39 now also covers who confirms the value FAITH claims. O33 gains the triggers for the protective route and the question of which reviews counsel directs. O16 loses the price question to O41 and keeps packaging, support and which agencies come first.

## Updated at checkpoint 0012

**What Question 10 settled in older issues.** O41 is settled for now. FAITH's record of its own value stays a report and doesn't set the price (Q10-A). O16 takes back what the price is based on, along with packaging, support and which agencies come first. O11 is Question 11.

## Added at checkpoint 0013

These come from your answer to Question 11. FINDINGS.md explains each one.

| ID | What the CTO should investigate | Decision to surface when needed | Extends |
|---|---|---|---|
| O46 | People's jobs. FAITH counts the time it returns and learns from the staff whose work it may take over | What FAITH shows a leader when its work touches someone's job, whether it ever recommends cutting a position, and what staff hear before they teach it | O12 O36 |
| O47 | Who answers when an automatic action goes wrong. The agency signed for it, Vitalnote built it and FAITH did it. Some insurers now exclude AI | How responsibility is split in the contract, and what has to be insured before the first automatic action | O16 O45 |
| O48 | Readiness. Authority depends on demonstrated reliability, and nobody has said who judges it, how much proof is enough or who signs a restart | Q12. Who decides FAITH is ready to do a job on its own | O11 O17 O39 |

**What Question 11 settled in older issues.** O11 is settled in principle: the kinds of authority, who can sign, the last check and what FAITH can never do. What's left is which actions start where, and whether a standing authorization could ever cover authorizing a claim. My proposal is registers/ACTION-CATALOG.csv. O04 gains nine stages with their own proof, and the clinician settles clinical truth. O06 has one twin settled for good, FAITH's own. O39 now covers FAITH's view of its own ability along with its advice and its value claims. O18 gains a rule: a pilot needs a practiced manual way for every job that can't wait.

## Added at checkpoint 0014

These come from your answer to Question 12. FINDINGS.md explains each one.

| ID | What the CTO should investigate | Decision to surface when needed | Extends |
|---|---|---|---|
| O49 | What never stays quiet. FAITH keeps far more than it says, and what it holds may count as what the agency knows | What's on that list, who can change it, and whether a person looks at a sample of the rest | O33 |
| O50 | What counts as a material change to a claim after a person authorized it | Which changes need a new authorization. Until that's decided, FAITH stops for any change | O09 O11 |
| O51 | Who holds Vitalnote's key. Somebody qualified has to stand behind the minimum for clinical safety, security, compliance and reliability | Who that is, one person or several, and what happens before they're hired | O15 O48 |

**What Question 12 settled in older issues.** O48 is settled for who decides: two keys, restarts included. What's left is the actual minimum for each kind of action. O11 no longer asks whether a standing authorization could cover authorizing a claim, because a person authorizes each one. What's left is the 60 actions, one evaluation at a time. O46 is settled for what a person hears when FAITH changes their work. What staff hear before they teach FAITH, and whether FAITH ever recommends cutting a position, is open. O47 has a draft of who answers for what, with six parties kept apart. Who carries the loss is open. O26 no longer asks whether to build the simulated agency. How real it has to be and who judges it is open. O05 now has eight kinds of guidance and a rule against inventing permission. O27 has a confidential invention register. O39 has eight independent checks to build in, and still needs someone outside. O21 is Question 13.

## Added at checkpoint 0015

These come from your answer to Question 13. FINDINGS.md explains each one.

| ID | What the CTO should investigate | Decision to surface when needed | Extends |
|---|---|---|---|
| O52 | Sources whose terms forbid keeping a copy, or want everything destroyed when an agreement ends. FAITH depends on remembering | Whether FAITH uses a source like that. Until you decide, it doesn't rely on one for anything it has to remember | O21 O37 |
| O53 | Who may connect their own software to FAITH, competitors included, and what that makes Vitalnote in law. Counsel goes first | Who may connect, for what and on what terms | O21 O44 |
| O54 | National record networks. Several home health charts already belong to one | Whether Vitalnote joins one itself or goes through each agency's chart | O21 |
| O55 | A connection only one customer needs, and the order connections get built in | Who pays for it, and how the next one gets picked | O15 O16 |

**What Question 13 settled in older issues.** O21 is settled for the design: no part of FAITH may depend on one vendor, and every legitimate way in is designed from the start. What's left are facts only a vendor or an agency can give, and when to approach one, which takes your OK. O03 is settled for the design too. The first live connection at each agency is the richest source it's already allowed to use. O17 is settled for what Wes receives. Who checks it independently before he sees it is open. O06 has a second twin settled for good, the one for each agency's information. O04 now has a rule for which source governs a question, and a mismatch starts a question before anyone calls it an error. Who settles a disagreement that isn't clinical is open. O10 has all 23 ways to use FAITH in the design. Whose shift comes first is open. O13 has fresher public numbers than I'd said. O16 gains the cost of connections. O26 has 44 parts written out for the simulated world. Who judges it is open. O37 is narrower: changing charts isn't leaving FAITH, so the history stays as far as the old contract allows. What stays after an agency leaves FAITH is open.

## Added at checkpoint 0016

These come from your answer to Question 14. FINDINGS.md explains each one.

| ID | What the CTO should investigate | Decision to surface when needed | Extends |
|---|---|---|---|
| O56 | The protections. Thirty-nine drafts have been through your ten checks, and a clinician, a pharmacist and counsel haven't seen them | Which ones you approve, one at a time. Who keeps the list, how one gets changed or dropped, and what counts as validated for Vitalnote's own | O49 O51 |
| O57 | The window is closing and nobody qualified can be reached. Federal rules don't require anyone to be awake, and some states don't either | What FAITH may do then, and what an agency must have in place before a protection like that is turned on | O33 O42 |
| O58 | More urgent work than the agency has people for | Who can call an emergency for the whole organization, what changes while it lasts, and who ends it | O43 |

**What Question 14 settled in older issues.** O49 is settled for the design. Every agency inherits the same minimum, can add to it and can't loosen it, FAITH's judgment covers the rest, and people read samples of what stayed quiet. Which protections you approve moved to O56. O07 has one rule now: thirteen things kept apart, with no score. O33 keeps its question about who receives the urgent ones, and gains a first draft of what sets each one off (registers/PROTECTIONS.csv). O40 matters more than it did, because every protection about a patient's body needs a device review first. O42 is narrower. When the person in charge is part of the problem, FAITH goes around them. What happens when everyone has seen it and nothing changes is still open. O43 now also asks what an agency needs in place at night.

## Added at checkpoint 0017

These come from your two messages about texting patients, sent while Question 15 was open. specs/17 explains each one.

| ID | What the CTO should investigate | Decision to surface when needed | Extends |
|---|---|---|---|
| O59 | How far FAITH goes in talking with a patient by itself. A short approved list is safe and stiff. A real back-and-forth helps more people and can go wrong in more ways | Which one, for which subjects, and who approves what it can say | O08 O10 O40 |
| O60 | What a patient can change about her own visits. The clinical manager answers for assignments, and ordered care has to happen | Which changes need nobody's yes: the time, the day, the clinician or none of them | O11 |
| O61 | Whether an agency can start with the patient line before the rest of FAITH. It has the least to connect | Whether it can start or be sold by itself, and what it has to say when a reply needs a part of FAITH that isn't there | O16 O18 |

**What your texting note settled in older issues.** O10 has its first real answer: patients get one line for texts, with a call or a helper for anyone who can't use them. What else they see is open. O11 gains eleven actions (ACT-61 to ACT-71), none approved. O57 matters more than it did, because every text can bring back an answer at 2 a.m. O36 gains a hard one: whether a patient's word that nobody came should be used to check a visit record.

## Added at checkpoint 0018

These come from your answer to Question 15. specs/18 to specs/20 explain each one.

| ID | What the CTO should investigate | Decision to surface when needed | Extends |
|---|---|---|---|
| O62 | What FAITH may do when nobody answers. You settled that it uses every step already authorized, and no agency has a list yet | What goes on the list, row by row. The hardest one is a message a clinician writes ahead of time for one named danger | O11 O57 |
| O63 | The emergency words. They have to be right for someone bleeding, someone having a stroke and someone who can't read | Who approves them, in which languages, what sets them off, and how long FAITH waits before its call starts ringing | O40 O51 |
| O64 | What FAITH may hear and read. You want it to take in every conversation. Consent law, labor law and trust all have a say | Q16. What happens to people's words, and who can open them | O36 O37 |

**What Question 15 settled in older issues.** O57 is settled. FAITH uses every appropriate, legal, already authorized step and never gains authority, and whatever needs somebody qualified stays off until someone's there (Q15-A, D105, D106). What goes on the list moved to O62. O17 and O26 are settled for what Wes gets to do. Who checks the product before he sees it, and who judges how real the simulation is, are open. O06 has another answer: communication doesn't need a twin of its own, by my reading (HH-600). O10 has first drafts of 27 workspaces. Whose shift comes first is open. O11 gains seventeen actions (ACT-72 to ACT-88), none approved. O12, O25 and O36 matter more now, because administration will be able to see who follows through. O16 gains two costs: who pays for nights at a small agency, and what phones and texts cost. O15 gains whose name goes on the phone account, which telecom counsel answers first. O37 now covers calls, messages and faxes, and a hold that stops deleting. O43 gains one more thing an owner-run agency needs: a named person above the administrator at night. O56 is up to 42 drafts. O58 is one of the rows on the night list. You kept O59 and O60 for decisions of their own (D112), and O61 is still open.

## Updated at checkpoint 0019

**What Question 16 settled in older issues.** O64 is settled for what FAITH learns from conversations between people. It uses the clinical record, and it doesn't listen to calls (Q16-A). What's left of O64 is who may open staff conversations in FAITH, and that goes with O12, O25 and O36. O37 no longer has recordings or transcripts of calls to keep. O04 gains one closing rule: a contact with a patient is settled when the note is in the chart. O19 matters more than it did. You told me to stay focused on what FAITH is, and FAITH's own mechanism register is still unread (DEP13).

## Updated at checkpoint 0020

**What your direction changed.** It settles no issue by itself. The 53 issue numbers that still carry a decision are spread over the 56 rows of QUESTIONS.md, and every row now has an ID and names the rule that would settle it (RULES.md). Eleven issue numbers aren't on any row. O01, O03, O23, O41, O49 and O57 are settled. O06, O14, O28 and O35 are research that's mine. What's left of O21 is when to approach a vendor, which takes your OK each time. From here on, anything new goes under an existing rule and comes to you only if that rule can't answer it (D116).
