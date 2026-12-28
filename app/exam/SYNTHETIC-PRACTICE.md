# Rehearse a synthetic chart with its original evidence

As the founder, open **Practice agency > Review synthetic charts**. Load the practice table and matching checkpoint events together. A table with JSON in a `source_events` column also works by itself. Select the fictional-records checkbox and choose **Review charts**. Open any patient to see the owner, supporting records and what will close each action. Check the incomplete count before relying on the output.

The screen reads up to 100 charts, 5,000 events and 8 MB per review. It records the review count in the audit log. Uploaded records and results stay out of the agency chart and the release ledger. Hand-offs remain simulated. For a saved practice episode, start a referral at the practice fax and use **Follow one patient** instead.

Tables may be CSV, TSV or semicolon-delimited. Use a unique `PRACTICE-` identifier per row. The companion file accepts UTF-8 JSON Lines or a JSON array. Each embedded array must belong to the same patient as its row. If the original provider export combines the hospital diagnoses, use one `diagnoses` array of code and label objects in place of the split fields. A conflicting pair of lists is rejected.

## Local command

Work from the app folder with its Python dependencies installed. Keep inputs and results outside the repository. Use made-up records only.

    python -m exam.practice /path/to/practice.csv /path/to/checkpoints.jsonl /path/to/new-results.json

This local command runs the same in-memory checks as an ordinary question. It never opens an exam, changes the release ledger, signs in to an agency or sends anything. It refuses an existing output path. The command exits with a failure status if any checks are unfinished. It preserves the report for investigation. Inspect each case's `couldnt` list.

Omit the middle argument for a single table with embedded records.

## What to supply

Use the ordinary question columns with a unique case ID, SYNTHETIC in the license column and blank answer columns. Supply one local JSON object per line with `id`, `patient_id`, `available_at`, `type` and `data`. Use local ISO timestamps through the same review day as the question. Each event ID must be unique. Include one profile and one review per person. The stream must stop at each person's review. Keep later outcomes in a separate file.

The projected question must contain only what was known at that review. Its face sheet starts with `full name <fictional name>, dob <YYYY-MM-DD>,`. The reader matches that pair to the profile and refuses ambiguous matches. Each source-backed hospital summary needs a unique page at its arrival time. Keep the projected visit times and disciplines consistent with the corresponding visit events.

## What survives the import

- The original summary text stays available. Provider diagnoses come from `hospital_summary.primary_home_diagnosis` and `secondary`, each with a code and label. A plan alone cannot supply that evidence. Prior function is labeled separately from current ability.
- Face sheet allergy text becomes available when the sheet arrives. Medication lists keep the source and original statements. Hospital, office, pharmacy and patient reports can disagree. A refill alone does not establish possession or use.
- Assessments keep the supplied function observations by name. The existing ten-item score remains on its original scale. Unscored observations never silently become points.
- Visit and order evidence retains the corresponding source IDs. A later matching confirmation can settle a scheduling disagreement. A matching appeal receipt changes the follow-up task. A paid remittance can resolve the corresponding denial in a single-claim chart. This imports evidence without posting a transaction.
- The response gives an owner, closure evidence, a deadline where known, and source references where available. A charted emergency is assigned for immediate confirmation. In the agency simulator an authorized reviewer can initiate the existing emergency handoff. Evidence of the outcome is required to close it.

## Evidence after discharge

Use the ID of the matching agency `discharge` event in `data.discharge_id` for each receipt. An action must happen between that discharge and the time its receipt becomes visible. Keep the action time separate from `available_at`.

| Event type | Fields inside `data` |
| --- | --- |
| `discharge_summary` | `discharge_id`, `status` of `sent` or `delivered`, `sent_at`, `sent_to` |
| `follow_up_call` | `discharge_id`, `status` of `completed`, `called_at`, `call_with`, `call_words` |

An office visit, outcome report, appointment or unsigned draft cannot establish delivery or an agency call. A passed deadline without evidence keeps the task visible as `unverified`. A documented late send retains its actual date. The transition screen can record a verified receipt without dispatching a duplicate or creating a signed copy for a claim.

## Boundaries

The practice form uses a day-end evaluation clock and mock agency details. The command enriches the supplied question with the corresponding events. It cannot reconstruct an omitted diagnosis from the reduced CSV on its own. A subsequent note on the same patient may be relevant to an open task, but unrelated text or discharge alone does not prove resolution. Examine the source and record a linked review in the appropriate workflow.

Keep synthetic regression results separate from the independently authored release exam. A release score requires unseen cases and the usual independent review.

## Missing pages and review times

The review keeps incoming calls, coordination notes, wound and weight observations, booking confirmations and utilization evidence from the companion record when a page is absent from the reduced table. The same text at the same time links to the original record once. An explicitly timed note later than the checkpoint will stop the review, even on the same calendar day. A future planned visit can still be included. The review time limits the evidence available. The day-end clock still determines which deadlines are shown.
