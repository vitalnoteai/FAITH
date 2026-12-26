# FAITH Home Health · Clinician touch edition 1.1

**Vitalnote AI · Safekeeping 01 · December 24, 2026**

[Interactive prototype](FAITH-Clinician.html) · [Phone](FAITH-Phone.pdf) · [Tablet portrait](FAITH-Tablet-Portrait.pdf) · [Tablet landscape](FAITH-Tablet-Landscape.pdf) · [Screen index](SCREENS.md) · [Engineering contract](ENGINEERING.md)

This edition revises the clinician experience in the Home Health reference. Use its full-size boards for the phone and tablet interaction patterns previously illustrated by CL01–17 and FD01–05. Other product areas remain in the preceding package. Keep the selected identity, permission boundaries and approval gates from that baseline.

## Try it

Open the self-contained HTML in a browser that allows JavaScript. No install or account is required. The prototype reflows to its window and device orientation. For a static walkthrough open a PDF at page width. There is one view per page. Where the user would scroll in the app, the PDF extends that page. The app keeps its navigation and primary action at the edges of the live viewport.

1. On **My day**, open Eleanor Brooks. Check the time and choose **Check in**. Confirm both questions to record the example arrival.
2. Select **Continue visit**. Enter the illustrated measurements, save and choose a response under **Assessment**. Return to **Note**, edit the narrative and save a draft. Rotate the device or resize the window.
3. Open **Chart**, review orders and medications, then return to **Visit**. Open **Follow-up** and review a handoff. The original clinician remains responsible pending acceptance. Record a departure in **Visit closeout**.
4. Select the connection control in the header. Simulate a lost connection, open a draft and restore the connection. Compare revisions before preparing a review. This demonstrates the intended interaction with temporary in-memory data.
5. Under **Inbox**, open Mara Cole’s separate prior-day visit. Compare her reported refusal with carried-forward wording. A proposed correction leaves the care issue open.
6. Under **More**, use **Reading size** for a larger type sample or **Screen directory** to jump to a prefilled screen. Opening another example clears current edits. Direct HTML fragments such as `#CL08`, `#VITALS`, `#MARA` and `#SYNC` open those same practice states on page load.

## Interpretation

- Screen IDs are design references. A screen reachable from the directory is a saved demonstration state. In a product the access context, valid appointment, identity match and workflow state must be verified independently.
- Every measurement, assignment, time, quotation, message, name, address, receipt and status is illustrative. **Use fictional data only.** No information is transmitted. Nothing here signs a document, writes an EHR record, sends a message, schedules care or supplies treatment advice. Edits exist in this browser session only, and disappear on reload.
- The portrait and landscape boards show different uses of available space. Tablet portrait keeps a schedule or chart rail beside the current task. Wide landscape adds source context. A 10-inch tablet with a narrower split window can still use the two-pane layout.
- The main view, assessment and note editor share patient context. The active assignment, patient and encounter belong together. Keyboard focus, safe insets, real device comfort, screen-reader behavior, large-text reflow and offline durability need validation with users on physical hardware.

## Package structure

The repository path is `docs/design/faith/1.1-clinician/`. This is an additive documentation set. Each screen has three PNG exports under `boards/`, searchable PDF versions, a task and a review check in [catalog.json](catalog.json). The [route map](mapping.csv) traces each screen to earlier design boards.

Shared controls live in `base.js`. Field workflows live in `field.js` and chart details in `chart.js`. The responsive shell is in `shell.js` and `app.css`. The assets directory contains the selected wordmark and local Inter and Manrope files with their licenses. The browser document embeds all required runtime assets.

Rebuild from this folder with Node.js and `node build.cjs`. The provided development dependencies and Linux Chromium runtime support the test and export scripts. Use `npm test` for browser geometry and interaction checks. Run `npm run boards` with Python 3 and PyMuPDF available to regenerate the PDF and image sets. See [QA.md](QA.md) for exact coverage and limitations.
