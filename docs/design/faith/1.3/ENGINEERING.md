# Interaction and integration contract

## Binding the new views

The IDs identify drawings. Paths and review states are proposals. Preserve the current agency, team, role, subject, service, referral or visit, revision and observation time on transitions that stay in the same record. Revalidate access before retrieving a linked record. The examples are independent snapshots. Do not use names, display initials, time alone or a short numeric suffix to join real records.

| Existing launch point | Extension | Integration requirement |
| --- | --- | --- |
| OP02, OP03 | RF01–RF04 | Pass the referral key and revision. Keep both original receipt and later correction. |
| CL01, patient roster, clinician chart | CN01 | Pass the selected patient and episode. Show the assessed source and assignment on each need. |
| EV01, clinician visit | CN02 | Keep clinical judgment separate from payment impact. A prompt asks for facts. |
| CL04, clinician assessment | CN03 | Match activity, unit, device, setting, observation date and plan revision. |
| EV04, clinician CL08 | ADP1–ADP4 | Carry the current note version, encounter and author. Keep source passages available. |
| EV05, clinician review | ADP4 | Recheck unresolved prompts, review status, signature and chart receipt separately. |
| EX02, EX07 | BD01–BD03 | Scope to the partner, cohort, commitment, owner and relevant receipt. |
| OP01, EX01 | BD04–BD06 | Allow an accountable leader to follow a queue count into an owned action and a measured result. |
| Patient invitation and communication | PF01–PF08 | Separate patient, family and public flows. Deliver only authorized fields to each session. |

## Before intake implementation

The intake panel demonstrates ten proposed checks covering identity, packet, service order, clinical review, service area, payer inquiry, requested start, contact, patient preference and nurse availability. The four proposed perspectives are the patient, referring team, intake nurse and scheduler. Confirm the authoritative definitions, evidence requirements, applicability, precedence and approval owner. Keep a missing answer visible. Never interpret an absent reply as agreement.

The example starts at receipt on December 23 at 7:42 AM CT. At December 24, 8:42 AM, 25 hours have elapsed and 23 remain. A revised contact at 8:02 AM on the first day does not reset the example clock. The contact check is due in 18 minutes. The requested start, review target and earlier assigned task are distinct. Resolve real start events, due events, time zones, exclusions, pauses, exceptions and escalation policy against the authoritative requirements before activating the timer. With an unresolved start, display the missing source and assign a review instead of inventing a deadline.

## Evidence and review

* Keep a need’s current owner, next deadline, status, source revision, disputed evidence and explicit closure proof. An assignment cannot close a need. A requested handoff leaves ownership with the sender until a recipient accepts it.
* A skilled-need review links the clinical concern, intervention actually provided, patient response and follow-up. Missing information remains unknown. The prompt may be deferred or answered in the clinician’s own words.
* Functional comparisons use observations matched to a dated care-plan target. A patient report, a direct observation and a target are distinct evidence types. A walker provides no human assistance level. Shortfall on distance can coexist with meeting a pause target.
* A documentation draft must preserve the transcript passage, timestamp, speaker, proposed section, revision, clinician edits, unanswered questions and review state. Reopen affected review after a source change. Support unavailable recording, failed transcription, abandoned capture, stale source, resumed drafts and revision conflicts. Check consent and site policy before any future recording. Retention and deletion rules require site decisions.
* For a partner promise retain the original due time, actual outcome, first qualifying receipt, exception and recovery owner. A late correction does not rewrite the missed commitment. Business users receive only permitted relationship information.
* For bottleneck views preserve the definition of a waiting case, current stage, count, overdue subset, oldest wait and accountable lead. Measure the effect on downstream queues and avoid claiming causation from an isolated before/after example.

## Patient and family access

For each action resolve the signed-in actor, represented patient, grant scope, version and effective interval. Recheck the permission before sending a reply. On revocation, clear protected content, close stale actions and retain prior receipts as history. A scheduling grant permits scheduling only. Text reminder consent, identity verification and access are distinct. A visit confirmation needs the current patient or authorized family response, clinician acceptance and matching chart version. A proposed change must not silently move a different visit.

A queued message, delivery, staff review, action and resolution have different states. Show the available staffed contact route, including after hours. A supply or refill request cannot imply approval or dispatch. Keep a financial estimate separate from a statement and from the result of a dispute.

## Release separation

Build the agency application from an allowlist of public-facing view contracts and permitted metrics. This snapshot contains 110 legacy desktop views and 581 candidate measures. Keep supplier financials, internal research records, engineering deployment effort and vendor operating costs out of all customer-facing responses, including previews, search, exports and caches. Internal access requires a distinct workspace, identity checks and an independent policy evaluation. The design package contains no internal board payload. Physical separation in this export cannot verify production enforcement.

## Layout and build

The parent UI uses Manrope headings and Inter body text. Standard text is 17 CSS px with a 16 px root. The larger setting uses an 18 px root. Default actions are at least 48 px high and section tabs are 52 px on desktop and 48 px on compact layouts. Details can reflow below a queue. The document and print exports use the entire vertical extent instead of scaling long pages down. The compact header exposes the design index, text toggle and screen guide.

Use Node 24 with `node build.cjs` to generate the two HTML files. To reproduce the visual checks on Linux x64, install the development dependencies from package.json and PyMuPDF from requirements.txt. Run `npm test` then `npm run boards`. The PDF renderer assumes Chromium 131. The desktop and clinician subdirectories contain the source workspaces embedded at build time. The application examples do not need network access to run.
