# FAITH | Workflow design review 1.3

**Vitalnote AI · Home Health · December 25, 2026**

[Agency prototype](FAITH-Agency.html) · [Patient and family prototype](FAITH-Patient-Family.html) · [Workflow boards](FAITH-Workflow-Boards.pdf) · [Screen directory](DIRECTORY.md) · [Coverage](FAITH-Workflow-Coverage.csv)

## Start at intake

The first decision is whether Owen Lewis has a workable next step. Open [Referral review](screens/RF01.md) and select **3 open**. The corrected contact number, Owen’s preference and a nurse’s availability remain unresolved. Assign the contact check and compare the four accounts. The assignment stays open. The 9 AM follow-up comes before the end of the example 48-hour clock.

This package contains 17 staff workflow screens and eight patient and family screens. Each has a desktop, landscape tablet, portrait tablet and phone layout. The workflow PDF has 100 full-height pages. Use its bookmarks or select a device below a design to compare the same screen at another size.

### Scope and status

The six supplied priorities and the available Edition 4 product definition informed these drawings. The 25 screen IDs are a design breakdown. They do not establish a one-to-one match with the reported gap register. The register itself and the newer product document were unavailable for review. Its 14 extensions and 11 new screens still need row-level reconciliation. The coverage table records the related existing view and the review question for each design without assigning an unverified source ID.

The ten intake checks, four participants and receipt-based clock are proposed examples. Verify those definitions before implementing intake at step 3. Earlier work can continue. The illustrated threshold is an example agency target. It cannot establish an applicable legal or clinical deadline.

## Open a workflow

Open either HTML file in a browser that allows local JavaScript. Both work offline. Use the design index to select a screen or type the ID. The menu icon opens the index on compact screens. **Aa** changes the text size. The document icon opens the source, behavior, exception and test. Use the browser’s Back action to return to a previous design. The examples reset on reload.

| Area | Starting point | Review task |
| --- | --- | --- |
| Intake | [RF01](screens/RF01.md) | Filter unresolved checks, compare voices, inspect both deadlines and save a pending disposition. |
| Patient needs | [CN01](screens/CN01.md) | Inspect the evidence, prepare a question for the nurse and compare function against the plan. |
| ADAPT | [ADP1](screens/ADP1.md) | Select the 00:14 phrase. Compare wording, answer or defer the missing assistance question and review the unsigned draft. |
| Referral partners | [BD01](screens/BD01.md) | Compare a commitment with the receipt. Open the missed callback and assign follow-up. |
| Leadership | [BD04](screens/BD04.md) | Identify the largest overdue queue, inspect constraints and check outcomes for an earlier change. |
| Patients and families | [PF01](screens/PF01.md) | Request a therapy time, inspect the family view and remove scheduling permission without altering the nursing visit. |

## Existing views

The agency file incorporates the revised 110-view desktop reference and 35-view clinician prototype. On desktop, use **Full views** in the left rail. On a phone or tablet use the design index. The new header actions in the earlier layouts open the associated workflow. Use the standalone parent HTML for these links. The embedded desktop and clinician views are built from the source in this directory.

The [agency desktop PDF](desktop/FAITH-Agency-Desktop.pdf) contains the revised desktop layouts. It supersedes the mixed-audience desktop export for agency review. Keep earlier releases as historical internal materials. Do not distribute them as an agency package.

## Data and boundaries

All records are fictitious. The ADAPT example replays the text of four sample passages. It does not record audio, perform real-time transcription, sign a record or transmit a chart. The clinician and agency scenarios illustrate different snapshots. Moving between design examples does not transfer a live patient, draft or assignment. Messages, handoffs and permission changes are local simulations.

The patient and family file has its own UI code and fixtures. The design index deliberately lets a reviewer inspect multiple personas. No design file implements authentication or enforces server permissions. Production routes must resolve rights independently and retrieve only authorized data. The internal commercial, research and service-cost boards are outside this package.

## Developer handoff

[Interaction contract](ENGINEERING.md) · [Verification](VERIFICATION.md) · [Screen metadata](index.json) · [Desktop references](desktop/index.json) · [Clinician references](clinician/catalog.json)

Place the included directory under `docs/design/faith/1.3/`. The package is an additive design reference. No remote repository or deployment has been changed. See the interaction contract before wiring a screen to a service.
