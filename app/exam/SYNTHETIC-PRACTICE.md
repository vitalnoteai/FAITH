# Rehearse a synthetic chart with its original evidence

Work from the app folder with its Python dependencies installed. Keep inputs and results outside the repository. Use made-up records only.

    python -m exam.practice /path/to/practice.csv /path/to/checkpoints.jsonl /path/to/new-results.json

This local command runs the same in-memory checks as an ordinary question. It never opens an exam, changes the release ledger, signs in to an agency or sends anything. It refuses an existing output path. A completed run can still report unfinished checks in the output. Inspect each case's `couldnt` list.

## What to supply

Use the ordinary question columns with a unique case ID, SYNTHETIC in the license column and blank answer columns. Supply one local JSON object per line with `id`, `patient_id`, `available_at`, `type` and `data`. Use local ISO timestamps through the same review day as the question. Each event ID must be unique. Include one profile and one review per person. The stream must stop at each person's review. Keep later outcomes in a separate file.

The projected question must contain only what was known at that review. Its face sheet starts with `full name <fictional name>, dob <YYYY-MM-DD>,`. The reader matches that pair to the profile and refuses ambiguous matches. Each source-backed hospital summary needs a unique page at its arrival time. Keep the projected visit times and disciplines consistent with the corresponding visit events.

## What survives the import

- The original summary text stays available. Provider diagnoses come from `hospital_summary.primary_home_diagnosis` and `secondary`, each with a code and label. A plan alone cannot supply that evidence. Prior function is labeled separately from current ability.
- Face sheet allergy text becomes available when the sheet arrives. Medication lists keep the source and original statements. Hospital, office, pharmacy and patient reports can disagree. A refill alone does not establish possession or use.
- Assessments keep the supplied function observations by name. The existing ten-item score remains on its original scale. Unscored observations never silently become points.
- Visit and order evidence retains the corresponding source IDs. A later matching confirmation can settle a scheduling disagreement. A matching appeal receipt changes the follow-up task. A paid remittance can resolve the corresponding denial in a single-claim chart. This imports evidence without posting a transaction.
- The response gives an owner, closure evidence, a deadline where known, and source references where available. A charted emergency is assigned for immediate confirmation. In the agency simulator an authorized reviewer can initiate the existing emergency handoff. Evidence of the outcome is required to close it.

## Boundaries

The practice form uses a day-end evaluation clock and mock agency details. The command enriches the supplied question with the corresponding events. It cannot reconstruct an omitted diagnosis from the reduced CSV on its own. A subsequent note on the same patient may be relevant to an open task, but unrelated text or discharge alone does not prove resolution. Examine the source and record a linked review in the appropriate workflow.

Keep synthetic regression results separate from the independently authored release exam. A release score requires unseen cases and the usual independent review.
