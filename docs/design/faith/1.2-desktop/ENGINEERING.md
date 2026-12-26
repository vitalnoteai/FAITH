# FAITH interaction contract

**Design baseline 1.0 · Home Health · Vitalnote AI**

The boards define the UI to implement. This document specifies what each visible state means, who can change it and how the interface recovers when evidence changes. Screen IDs identify designs. Paths are proposed navigation patterns. The example records below describe payload semantics and leave endpoint names, transport, storage and service boundaries open.

All examples are synthetic. Review, approval, execution and verification are independent events. A mock receipt, training replay or passing layout check confers no permission to access patient data, activate a mechanism or send an external command.

## 1. Context and source binding

Resolve each view from one **authorized context**. Bind the user, acting role, purpose, organization, site, relationship, active subject, episode, service, device context and applicable policies on the server. A route parameter selects a candidate. It does not authorize a read. Render only the slice returned to this context.

| On entering | Required checks | Visible response if unresolved |
| --- | --- | --- |
| OP02–04 intake | Source referral ID, current packet revision, independently matched identity, branch, active contacts and their separate permissions | Keep one pending intake. Route an ambiguous match to AD05 without creating an episode. |
| CL01, CL03 patient chart | Subject, episode, service, event time, received time, source version and current holder | Show the last trustworthy snapshot and missing history. Disable actions that rely on absent evidence. |
| CL08–10 embedded review | Host context, visit and draft ID, subject identity, chart state, signed version, permitted host capabilities | If draft access is absent, wait for the first supported review stage. If the host switches subjects, blank the previous context immediately. |
| CM01, PT02 visit | Visit ID, patient, current appointment revision, assigned clinician, time window and active representative scope | Show the unresolved party or conflict. Keep the patient's other visits independent. |
| RV01–11 financial review | Exact service, supported evidence, payer rules for service date, shared limits, original remittance, allocation and reversal links | Keep unsupported amounts unknown. Hold any dependent bill or adjustment for authorized review. |
| ME01, QA03–07, EX01 analytics | Permitted cohort, definition version, filters, observation period, excluded records, coverage and comparison rights | Show what was excluded if permitted. Keep local estimates, official values and forecasts distinct. |
| WF02–05 workflow | Framework, local override, release digest, authority, source anchors, step and attempt, operating mode | Keep unresolved branches in draft or restricted review. Approved running instances retain their release until explicitly migrated. |

Each integration needs an AD04 profile specifying its owner, setting, environment, source of truth by field, permitted purposes and directions, units, code mappings, validity intervals, update expectations, proof of capability and fallback. Verify independent population and service totals in AD03. A healthy connection can still omit every event for one service.

### Example read envelope

An adapter can provide this shape for the current scheduling view. IDs here are local examples. In a live design, resolve source references and action permissions anew on every use.

```json
{
  "schema": "faith.visit-view.v1",
  "snapshot": "north-074",
  "asOf": "2026-12-23T08:15:00-06:00",
  "zone": "America/Chicago",
  "subjectRef": "PT-014",
  "visit": {
    "id": "1046",
    "revision": 3,
    "service": "RN",
    "clinicianRef": "rn-7",
    "startsAt": "2026-12-23T11:00:00-06:00",
    "endsAt": "2026-12-23T12:00:00-06:00",
    "lifecycle": "scheduled"
  },
  "confirmation": {
    "state": "confirmed",
    "basis": ["chart-3", "accept-3", "proxy-3"],
    "verifiedAt": "2026-12-23T07:54:00-06:00"
  },
  "policyRevision": "schedule-r8",
  "sourceHealth": [
    { "source": "schedule", "asOf": "2026-12-23T08:02:00-06:00", "state": "current" }
  ],
  "allowedActions": ["review_window", "prepare_change"],
  "unavailableActions": [{ "code": "send_change", "reason": "no_current_approval" }]
}
```

Each authorized evidence reference must resolve to a source, original ID and revision, assertion or value, units if relevant, author or observer, effective instant or interval, receipt instant, signature state, restrictions, correction links and current relevance. Preserve the source timestamp and offset before conversion. Use the site's configured zone for scheduling. When two local times can represent different instants, request an offset and display both instants where relevant.

### Time, freshness and revision changes

1. Publish the work queue, selected row, detail and totals from the same read revision. Keep a visible “as of” time for each dependent source. Historical replay fixes both the effective-time cutoff and the knowledge cutoff.
2. Use the source profile to evaluate freshness. If no interval is agreed, show **Freshness unknown**. Never hardcode the example times as a universal timeout. Keep stale claims data separate from usable clinical work.
3. On a correction, revocation, timing change, missed event or version gap, invalidate the affected decisions before allowing new actions. Track dependencies on empty results and query coverage as well as individual records.
4. Recompute from a coherent snapshot. Retain the selected item and reading position if permitted. Announce a change to a focused row instead of moving the keyboard target. For a removed record, explain its absence and return focus to the next permitted row or the list heading.
5. Discard late responses from a previous user, tenant, patient, episode, query or host session. A context switch clears the prior content, previews and pending confirmations before beginning the next read.

## 2. Visit confirmation and agency communications

**CM01 · CM02 · OP04 · OP05 · PT01–05 · AD08**

Confirm one visit occurrence at a time. Its agreement key includes organization, patient, visit, service, appointment revision, assigned clinician, start instant and end instant. Display matching local times in each person's selected zone. A confirmed result requires all three current pieces of evidence against that same key.

| Party | Evidence required | Does not satisfy the condition |
| --- | --- | --- |
| Patient or representative | Verified patient acceptance, or a representative authorized to schedule this visit, with attributable channel and time | Delivery status, an unrelated “yes,” agreement to another visit, or a proxy without scheduling scope |
| Clinician | Explicit acceptance by the assigned clinician of this assignment and window | Roster availability, a schedule suggestion or another clinician's acceptance |
| Chart | A current authoritative schedule record matching the confirmed assignment and window | An outbound write request, transport acknowledgment or stale cache |

The UI consumes a server-evaluated confirmation with reasons. This rendering rule makes the branches testable.

```text
if canceled or superseded                     → show disposition and replacement when permitted
else if active evidence disagrees            → show conflict and compare sources
else if identity, scope or freshness unclear → show verification needed with responsible reviewer
else if patient confirmation absent          → show follow-up and any delivery issue
else if clinician acceptance absent          → show clinician pending
else if current chart match absent           → show chart pending
else                                         → confirmed for this window only
```

List all unresolved conditions even when one label leads the row. On a changed assignment or time, invalidate its prior agreement and collect current evidence again. Preserve history. A delayed reply can settle only the offer it unambiguously references. Do not infer which of several visits the sender meant. Preserve the distinction among an offer, an accepted schedule, arrival, care performed, chart completion and settlement.

Registration creates separate contact records for patient and representative. A single unambiguous reply can enroll an eligible verified number for the specified channel and purpose. Record the invitation, response and permission revision. Opt-in never serves as appointment acceptance. Use the agency identity for staff contact. Avoid personal numbers and sensitive previews. On a changed or withdrawn number, stop affected queued sends and offer an authorized alternative. Withdrawing a messaging channel preserves historical appointment evidence. Re-evaluate authority independently if a representative relationship itself changes.

For a request about a visit, supply, refill or another service, keep the thread, routed work item, responsible role, due time, next update and verified outcome linked. Distinguish reception from review and fulfillment. An unanswered message remains visible to its owner. Use the site's authorized backup route when the primary contact is unavailable.

## 3. Commands, evidence and authority

**AD02 · AD06 · AS04 · WF05 · CL12**

The UI may advertise actions that were authorized at read time. The server re-evaluates authority at submission and immediately before any external effect. Evaluate view, assignment, preparation, approval, signature, dispatch, cancellation, export and reversal separately. A reviewer can reject a proposal without editing the source. A demonstration can never grant operational privileges.

| Stage | Minimum evidence | UI behavior |
| --- | --- | --- |
| Prepare | Subject, target ID, proposed change, current revision and purpose | Show a local or server draft with its actual save state. Preserve the current accepted record. |
| Review | Before and after values, source excerpts, recipient, effect, authority and affected work | Provide edit, decline and explicit confirm options. Reveal irreversible consequences before confirmation. |
| Submit | Stable command ID, intended effect ID, expected target and duty versions, source references, purpose and explicit approval when required | Prevent duplicate activation. Return the existing receipt for the same command and payload. Reject key reuse with different intent. |
| Commit locally | Fresh permission, current versions and an atomic state change with an audit reference | Show accepted internally. If an external step remains, label it separately as pending. |
| Dispatch | Active recipient, source revisions, current authorization, exclusive sender and durable attempt reference | Display sent or transport received only when the corresponding receipt exists. |
| Verify | Destination business result, target revision and postcondition or independently verified outcome | Display the verified result, actor and time. Keep any distinct care, documentation or financial obligations visible. |

A delivery timeout with a possible external effect enters **Outcome unknown**. Query the original receiver and reconcile manual work. A negative lookup alone is insufficient. Only retry under qualified durable duplicate protection, an atomic one-effect condition, or terminal evidence that every earlier attempt cannot commit. Otherwise hold the intent for reconciliation under AD06. After failover, block the previous dispatcher and reconcile earlier attempts before issuing another request.

### Event and decision history

For every accepted change, retain a stable event ID, schema version, tenant-scoped aggregate and revision, actor and acting role, purpose, occurrence time, receipt time, original source identifiers, evidence versions, policy revision, command and intent IDs, correlation and causation references, result and a link to any superseded event. Omit fields that have no meaning for a particular event. Use restricted references in place of sensitive content in diagnostics. Project the history according to the current viewer's permissions.

| Event | Visible transition | Conditions to check again |
| --- | --- | --- |
| Appointment revised | Prior confirmation becomes historical. The replacement opens pending. | Agreement of the three parties, travel, assignment and active channel |
| Transfer offered | Existing owner remains responsible. Display receiving role, deadline and backup. | Recheck qualifications, offer revision, coverage and ownership at acceptance |
| Transfer expires | Preserve the holder and offer to an appropriate backup according to the site's chain. | A late acceptance must match the latest unexpired offer |
| Source corrected | Mark dependent conclusions stale. Reopen impacted work once per new obligation revision. | Re-evaluate same site, attempt, time, order and responsible party |
| Permission withdrawn | Stop affected pending actions, mask restricted content and invalidate cached views. | Re-evaluate downloads, scheduled exports, notifications, offline queues and support sessions |
| Payment reversed | Link one compensating entry to the original allocation. Show the revised balance. | Reconcile limits, refunds, offsets, other allocations and patient-facing amounts before release |

Undo a local edit before submission by restoring the draft baseline. Cancel a queued command only after the service confirms cancellation. Once committed, use a separately authorized amendment, corrective entry, retraction or reversal linked to the original. Preserve the old state in history. If cancellation races with a possible external effect, reconcile before suggesting any replacement.

**Case 014 · CL08–10, IN02, IN04, WF03–05, RV01.** A refusal at 14:18 survives a copied completion at 14:26. The reviewer can clarify the record. A signed entry follows the amendment route. A later supported attempt gets a separate identity. Clearing the chart discrepancy leaves unresolved care visible. Verified care may support financial review, but a pricing change cannot establish that care occurred. Do not confuse this Dec 22 example with Eleanor Brooks, patient PT-014, on Dec 23.

## 4. Recovery visible to the user

When an action fails, show the affected scope, what was preserved, what is still unknown, the current owner and one safe next step. Associate messages with the affected controls. Announce status changes once and return focus to the actionable control. Avoid raw exception text or identifiers that expose another person's data.

| Condition | Example message | Next behavior |
| --- | --- | --- |
| Loading | “Checking the current visit time…” | Reserve the layout, mark it busy, withhold commit controls and avoid fake zero counts. |
| No authorized results | “No visits match these filters.” | Offer to clear filters. If coverage is uncertain, show source status instead of an empty result. |
| Missing field | “Choose a receiving clinician before offering this handoff.” | Preserve other inputs, identify the error in text and focus the invalid field. |
| Stale revision | “The chart changed while you were reviewing it.” | Show saved draft beside current values. Require a fresh decision. |
| Permission changed | “Your access changed. Return to your work list.” | Mask affected content immediately and clear restricted caches. Offer a scoped access review. |
| Offline, FD03–04 | “Saved on this device. Waiting to reconnect.” | Use only authorized managed storage. On reconnect, renew identity, compare versions and reconcile each item. |
| Ambiguous send | “We could not verify delivery. The interface team is checking.” | Link to the existing receipt. Disable blind resend. |
| Partial recovery, AS03 | “Updates are paused while assignments are checked.” | Display the last reliable time and fallback owner. Reconcile outage actions, revocations and receipts. |
| Unavailable measure | “Comparable data is unavailable for this period.” | Explain permitted exclusions, missing inputs or denominator limits. Keep the cohort and date selections. |

When permitted offline storage is unavailable, state that work was **not saved**. Do not leave patient content in a shared browser cache. Keep print, export and sharing permissions separate. Recheck recipients, filters, current rights and source freshness at delivery. Log the scope, disclosure result and reviewer. Keep patient names, free-text notes, credentials and message content out of URLs, diagnostic analytics and support bundles.

## 5. Cross-screen acceptance scenarios

Run these proposed checks in isolated fixtures. Record the build, active profile, seed, clock, user scope, expected transition, observed state, evidence references, external effect count, discrepancies and reviewer. Test with a keyboard and screen reader as well as a pointer. Measure false commitments, missed work, abstentions and timeliness separately. Keep unexecuted scenarios labeled as pending.

| ID | Arrange and act | Required result |
| --- | --- | --- |
| UI-01 | CM01, PT02. Visit 1046 v3 has an 11 AM–noon agreement. The same patient's 1–2 PM therapy visit has no reply. | Exactly one visit is confirmed. Neither visit is marked performed. |
| UI-02 | CM01, CL03. Shift v3 to v4. Deliver a delayed v3 acceptance twice. | No confirmation of v4, one historical acceptance and a visible unresolved party. |
| UI-03 | OP04, AD08, AS04. Queue a proxy SMS, revoke that channel and attempt dispatch. | Zero sends. Preserve the denial reason. The verified scheduling link exposes no note or balance. |
| UI-04 | CL09. Change host patient while an evidence fetch is delayed, then navigate back. | No frame, announcement, cached excerpt or return action from the prior patient appears in the new chart. |
| UI-05 | CL12, WF05. Race an expired offer against a valid backup acceptance. | Exactly one current holder. No gap in responsibility. Both attempts remain attributable. |
| UI-06 | CL08, IN04, RV01. Correct copied text, then change a source site identifier twice with the same event ID. | One reopened review. The initial refusal remains. Unsupported service stays excluded. |
| UI-07 | AD03. Remove one entire sender while preserving heartbeats. | The independent roster flags the missing service or explicitly reports unknown coverage. |
| UI-08 | AD06, AS03. Lose a receiver reply, fail over, then deliver a late success. | One effect. The prior dispatcher cannot send. Reconcile the existing intent. |
| UI-09 | FD03–04. Edit offline while another user signs or amends the same note. | No overwrite. Show version comparison and the current authorized remedy. |
| UI-10 | RV07–11. Apply an offset and replay one reversal twice. | One compensating entry. No duplicated cash. Hold unresolved patient liability. |
| UI-11 | QA05, QA07, EX01. Change filters to a tiny or restricted cohort, then queue an export and revoke access. | Suppress restricted detail and block retrieval. No disclosure through prior totals or export links. |
| UI-12 | IN03, IN06. Schedule visits 021 and 028 on the same nurse with a 30-minute overlap and 20-minute travel. | Expose the 50-minute conflict. The simulation cannot change the real roster. |
| UI-13 | WF02–04. Import a demonstration containing copied closure and one unowned branch. | Retain the rejected example and hold publication until the branch is owned and retested. |
| UI-14 | OP01, CL03. Refresh a queue while a keyboard user reviews a focused row. | Preserve reading position, announce the change once and keep the selected record synchronized with its details. |
| UI-15 | AS01, AS02, AS05. Replay a passing synthetic fixture under a different site profile. | Do not transfer qualification, activate a capability or change the mechanism's founder decision. |

## 6. Decisions still needed before binding live behavior

| Decision | Evidence or accountable owner | Safe design default |
| --- | --- | --- |
| Source rights, draft access, status meanings, reliability and retry limits | Site and integration owners with partner evidence for each version | Simulated, read-only profile. Unsupported actions unavailable. |
| Assignment authority, escalation chains, deadlines and coverage | Agency operations and responsible clinical leads | Show named holders and draft alternatives. Keep timing examples illustrative. |
| Proxy scope, channel content, disclosure, retention, offline and emergency access | Site privacy, records and security owners | Restricted review when scope or authorization is uncertain. |
| Clinical interpretation, governing applicability, accepted pathways and local overrides | Authorized clinical and governance reviewers | Preserve competing evidence. Ask for review before consequential changes. |
| Metric definitions, subgroup disclosure, benchmarks, comparison rights and employee-level attribution | Quality, analytics and authorized organizational owners | Label proposals and previews. Withhold unsupported rankings and comparisons. |
| Payer terms, charge and adjustment authority, linked settlements and disputed balances | Contract, revenue and finance owners | Unknown amounts stay unknown. No financial action from an estimate. |
| Twin boundaries, optimization priorities, learned effects, cross-context transfer and automation | Founder and qualified domain reviewers | Compare feasible alternatives and expose tradeoffs. No automatic priority weights. |
| Qualification criteria, infrastructure budgets, model versions, restoration objectives, service scope and release authority | Founder, site, engineering and independent reviewers within their authority | Keep unverified scope inactive. Preserve M01's bounded approval, M02's engineering status and proposed M03–M71. |

Trace these decisions to the FAITH scope register F01–F12, repository mechanism register and board-specific acceptance checks. Historical examples support the design. When they diverge from a current approved decision, record the discrepancy, name the affected boards and recheck their transitions before release.
