# FAITH Home Health | Desktop 1.2

**Vitalnote AI · Safekeeping 01 · December 25, 2026 · Design review**

This directory extends the Home Health desktop reference. It revises the original 100 desktop layouts and eight shared states. Five encounter views bring the desktop set to 113. The mobile and tablet designs remain in release 1.1. This package leaves the earlier releases intact.

[Screen directory](DIRECTORY.md) · [Desktop prototype](FAITH-Desktop.html) · [Engineering boards](FAITH-Desktop.pdf) · [Design contract](DESKTOP.md) · [Verification](VERIFICATION.md)

![FAITH desktop nursing visit](boards/EV01.png)

## Review the design

Open the HTML file locally in a desktop browser. Scripts, typefaces, logo outlines and example data are embedded. A file preview that disables scripts will not run the prototype. Use the PDF for a static review. Its outline groups the sheets by workspace. The side navigation, related screen IDs and applicable tabs link to corresponding pages.

| Task | Route through the design |
| --- | --- |
| Document an active visit | [My day](screens/CL02.md) → Resume visit → [Overview](screens/EV01.md) → [Vital signs](screens/EV02.md) → [Assessment](screens/EV03.md) → [Visit note](screens/EV04.md) → [Closeout](screens/EV05.md) |
| Review staffing | [Morning handoff](screens/OP01.md) → [Schedule](screens/OP05.md) → [Coverage](screens/OP06.md) |
| Check the therapy visit | [Confirmations](screens/CM01.md) → Eleanor Brooks, visit 1045 → compare with nursing visit 1046 |
| Verify a patient identity | [Patient roster](screens/OP09.md) → search PT-014 → Open overview → [Patient overview](screens/CL01.md) |
| Check a measure | [Measure library](screens/ME01.md) → Find a measure → M02.02 |
| Inspect a financial exception | [Gap review](screens/RV01.md) → [Claim readiness](screens/RV05.md) → [Remittance matching](screens/RV08.md) |

Use **Aa** for larger text. Use **All screens** or **Ctrl/Command + K** to search. Press **?** for the screen guide, **Esc** to dismiss a dialog and **←** or **→** to step through the boards when outside an input. Use a fragment such as `#EV04` to open a specific design.

## Interaction coverage

Nine screens demonstrate interactive workflows. These are CL02, EV01–05, OP01, OP05 and CM01. OP09 and ME01 also support search. The remaining 102 views are engineering references with working navigation and screen guides. Some reference controls open a related design or a specification. The example interactions do not implement an EHR, an authentication service or a live agency.

Each example is a snapshot. The five EV screens share one in-memory encounter. The initial shift, schedule and care manager examples illustrate separate points of view and times. Changes to the sample encounter never change other snapshots. Reloading resets the session. Use synthetic records only.

## Files for implementation

* [DESKTOP.md](DESKTOP.md) defines layout, type scale, workflow states and integration decisions. [ENGINEERING.md](ENGINEERING.md) preserves the earlier domain contract. Desktop 1.2 governs sizing and navigation for these views.
* [index.json](index.json) maps each ID to a proposed path, actor, screen size, dependencies, interaction, exception and acceptance example. The original links field retains some cross-device IDs. The desktopLinks array contains local destinations.
* [screens.csv](screens.csv) and [TRACEABILITY.md](TRACEABILITY.md) map views to the source requirements and mechanism references. The codes refer to the snapshots in [scope.csv](scope.csv) and [mechanisms.md](mechanisms.md).
* [tokens.json](tokens.json) records the desktop defaults. The assets folder includes vector logos, icons, locally embedded fonts and font licenses. [SOURCES.md](SOURCES.md) identifies the inputs inherited from 1.0.
* [boards](boards) contains a separate PNG for each design. Each [screen spec](screens) pairs the PNG with instructions and a test example. The PDF adds a review strip below each screen.

## Rebuild

The HTML build uses Node.js alone. Run `node build.cjs` from this directory. To regenerate the board exports and checks on Linux x64, install the listed Node development dependencies and PyMuPDF from requirements.txt. Run `npm test`, then `npm run render`. The reference environment used Node 24, Chromium 131 and PyMuPDF 1.26.6. Browser export is separate from the production application.

The recommended repository location is `docs/design/faith/1.2-desktop/`. Keep 1.0 and 1.1 as historical and device references. No software deployment, product approval or permission change is represented here.
