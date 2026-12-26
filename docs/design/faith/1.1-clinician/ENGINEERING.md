# FAITH · Clinician phone and tablet contract

Use this addendum for clinician touch layouts in place of the reduced phone triptychs in FD01–FD05 and the desktop density of CL01–CL17 in edition 1.0. Retain the original desktop designs, patient and proxy screens, evidence rules and Safekeeping 01 identity. Match tasks by purpose. The demo splits several original boards into individual views. Its screen IDs identify practice views, not production endpoints.

## Readability at the point of care

Use the available width in CSS pixels. Render at native scale. Keep patient identity, current task, save state and primary action reachable while the clinician scrolls or enters text. Never reduce the whole canvas to fit a device.

| Available width | Layout |
|---|---|
| Below 700 px | One task pane. Use labeled bottom navigation, a patient header and local Visit, Chart and Note tabs where applicable. Keep the action clear of the home indicator. |
| 700–1119 px | Move navigation to the top. Keep the visit list or task context alongside the editor. Let each pane scroll independently. Keep evidence accessible from the selected task. |
| 1120 px and above | Add a contextual panel for related evidence and outstanding work. The center pane remains the editing surface. Changing selection must update all panes together. |

Nominal sizes at a 16 px browser root follow `app.css`. Respect increased text size and device safe areas.

| Element | Type | Touch area |
|---|---|---|
| Body, form inputs and narrative | Inter 18 px, narrative 19 px | Inputs at least 54 px tall |
| Supporting text and state | 16 px, compact badges 15 px | Read-only badges carry no hidden action |
| Visit, Chart, Note | Bold 17 px on phones, 18 px on tablets | At least 52 px tall |
| Main destinations | Bold 16 px phone, 16–18 px tablet, 15 px on narrow phones | 66 px phone, 54–64 px tablet |
| Primary action | Bold 17–19 px | At least 56 px tall |

Use at least 48 × 52 px for icon buttons. Support full-row taps on visit entries. Pair a filled selection and visible edge with an accessible current or selected state. Keep keyboard focus visible. At short heights, let the work pane scroll past the keyboard. Preserve a single reachable navigation set, the active field, its label and recovery text.

## Charting and trust boundaries

The prototype uses synthetic records and an in-memory JavaScript object. Edits survive navigation within the open demo. Reset or reload discards them. Sample values, times and confirmations are fixtures. Do not enter real information. A simulated save, offline queue, handoff or receipt supplies no evidence of a real-world action.

Production implementation requires these independent controls.

- **Identity.** Resolve organization, user, role, patient, episode, visit and source revision before reading or writing. A screen fragment grants no access. On lock, timeout, reassignment or patient change, conceal prior details and reject late responses for the previous context.
- **Observation.** Keep the patient's words, observed findings, entered time, source, units and author distinct. Never seed a real encounter with demo values or a prior visit's conclusions. Missing measurements remain unknown. A correction preserves the original and its history.
- **Responsibility.** Track appointment agreement, arrival, care performed or declined, departure, draft, signature, external receipt and follow-up separately. Transfer ownership only on authorized acceptance of the current request. An earlier refusal remains visible after a later attempt.
- **Persistence.** Confirm durable storage before claiming a local save. Protect permitted offline drafts per user and device. On reconnect, verify authority and record revision, reconcile uncertain delivery, prevent duplicate effects and route signed-record changes through amendment review. Display the last verified source time and any unconfirmed outcome.

## Handoff checks

These are acceptance scenarios for implementation review. Record the device, viewport, text scale, input method, build, observed result and remaining defects.

1. Open FD01 at 390 px, then compare 699/700 and 1119/1120 px. Rotate while typing in CL08. Keep the same patient, draft and insertion point. Verify the keyboard cannot cover the final narrative line or trap the save action.
2. At 320 px and with enlarged text, check destination names, tabs, form errors and action labels. Test keyboard and screen-reader order, current selection, close and return focus. Keep all work accessible without horizontal page scrolling.
3. For Eleanor Brooks, PT-014, visit 1046, try an unverified arrival. Confirm the block. Enter a valid time, clear one vital, save a narrative and record departure. A missing reading cannot become zero. Departure leaves unsigned work and an unaccepted handoff open.
4. Open Mara Cole's earlier case 014 from the patient list. Compare the original refusal with copied wording. Saving a proposed correction must leave the care follow-up open and Eleanor's draft untouched.
5. In the integrated product, interrupt a save, revoke the assignment, then reconnect. Verify no cross-user disclosure, duplicate transmission or overwrite of a newly signed source. Exercise recovery with authorized test accounts and simulated records.
