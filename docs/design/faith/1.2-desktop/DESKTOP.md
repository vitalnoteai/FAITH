# Desktop design contract

This release keeps the Safekeeping 01 SVG paths. Use the horizontal signature in the expanded header, the symbol in the compact header and the endorsed Vitalnote AI lockup at sign-in. Manrope carries the headings. Inter carries controls, body text and tabular numbers. The logo is outlined artwork.

## Reading and control dimensions

| Element | Standard | Large |
| --- | --- | --- |
| Root | 16 px | 18 px |
| Main title | 34 px | 38.25 px |
| Section heading | 20–24 px | 22.5–27 px |
| Default body | 17 px | 19.125 px |
| Table body / supporting text | 16 / 15 px | 18 / 16.875 px |
| Screen navigation | 17 px bold, 52 px minimum height | 19.125 px bold, 52 px minimum height |
| Encounter tabs | 18 px bold, 54 px minimum height | 20.25 px bold, 54 px minimum height |
| Default action | 16 px bold, 46 px minimum height | 18 px bold, 46 px minimum height |
| Standard table row | 56 px minimum | Grows with content |

The sizes are CSS pixels. Child elements can wrap and grow. Charts use their own coordinate systems. The text size setting changes the rem base for the open session. It leaves the application viewport at native scale. Browser zoom remains available.

## Layout

* At 1400 px or wider, reserve 224 px for the labeled navigation and 78 px for the header. At 1600 px the default content area is 1328 px wide after gutters.
* From 1024 to 1399 px, use an 82 px icon rail with accessible labels and titles. Keep workspace search in the header. Use 16 px horizontal gutters through 1160 px and 24 px above it.
* Use the content width to decide which sections fit side by side. Reflow secondary detail below the list when the columns become too narrow. Keep overflow within a table when necessary. Avoid horizontal document scrolling.
* Retain vertical scrolling for longer documents. PDF and PNG exports expand to their full content height. The lower engineering strip belongs only to the PDF.
* Use text for status and units. Pair color with a label, indicator or selected border. A status badge describes state. Placement and button styling distinguish actions.

## Shift and clinical record

CL02 starts at 11:15 AM CT on December 23. The clinician has five scheduled visits and four separate duties. The selected appointment or duty changes the detail panel. Resume visit always refers to the active encounter. The left rail provides direct shortcuts, and the directory gives reviewers access to role-specific examples.

| View | State and ownership |
| --- | --- |
| EV01 | Bind Eleanor Brooks, patient PT-014, episode 72, nursing visit 1046 and J. Kim, RN. Show saved sections, unfinished documentation, open medication review and therapy follow-up. |
| EV02 | Keep time, each measurement and unit together. Reject missing or nonnumeric examples. Preserve other edits and show the last saved set. The prototype illustrates entry checks only. |
| EV03 | Separate the patient’s report from the nurse’s observation. Preserve the selected change and the draft when switching tabs. |
| EV04 | Keep the note unsigned. If a saved reading or assessment changes, mark the narrative for review. Block saving the narrative until pending source edits are saved. |
| EV05 | Review arrival and proposed departure. Confirm departure separately from signature, chart acceptance and handoff. Requesting a handoff leaves responsibility with the sender until acceptance. |

The 08:15 branch schedule is a distinct morning example. Its pending and proposed slots can differ from the later shift snapshot. CM01 confirms a particular visit revision only when the patient or authorized proxy, clinician and chart agree. Separate Eleanor's 1045 therapy request from her 1046 nursing confirmation. Mara Cole’s Case 014 is distinct from patient PT-014. The examples for Liam Ford and Joan Lane use PT-052 and PT-073 respectively.

Clinical record tabs keep one patient together for the Eleanor, Nora and Mara examples. Admission and return are explicitly labeled with the patient name. Directory links, sidebar shortcuts and related screens let a reviewer inspect different sample contexts. Do not carry an active draft between patients in an implementation.

## Implementation boundaries

The prototype reproduces selected interface states locally. It makes no service calls or external changes. Use the existing domain contract in ENGINEERING.md when binding real data. Resolve the active identity, patient, episode, order, encounter revision and current privileges before applying changes. Recheck the source revision when saving. On a conflict, preserve the local edit and use ST06 for comparison. Keep a local save, a server receipt, signature, outbound delivery and recipient acceptance distinguishable.

The browser review shell intentionally allows inspection of multiple roles. Restrict production routing and information to the current actor and permitted context. Use the test example on each sheet as a starting point for implementation tests. Clinical, financial and operational examples are fictional. No example value establishes a clinical threshold, payer rule or standing order.

