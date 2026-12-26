# Verification · Clinician touch edition 1.1

The check run used Chromium with a synthetic fixture for each of 35 screen IDs. The tested builds contained only static local assets. All results below apply to this design prototype.

| Test | Recorded result |
|---|---|
| Render matrix | 35 view IDs × 14 viewport sizes × 2 root type settings = 980 layouts checked |
| Viewports in CSS pixels | 320×680, 360×800, 390×844, 430×932, 699×970, 700×1024, 768×1024, 820×1180, 844×390, 1024×768, 1119×820, 1120×820, 1180×820, 1366×1024 |
| Layout checks | No reported horizontal overflow in the sampled containers. Visible buttons, inputs and textareas measured at least 48 × 52 CSS pixels. The test covers the default screen fixtures at 100% and 115% text. |
| Visit path | Check-in held with unanswered prompts. Verified sample check-in continued. An empty reading remained blocked. Completing the field opened the assessment. |
| Draft | Edited narrative retained across 390×844 to 1180×820 viewport change, save, Chart and Note transitions |
| Departure | Earlier exit time held. Valid exit preserved outstanding documentation. |
| Record separation | Opened the prior-day case. The central view excluded Eleanor’s name and a proposed correction left Eleanor’s narrative unchanged. |
| Reconnection | A single-version overwrite stayed blocked. Retaining both revisions returned to the practice draft. |
| Handoff and reset | Simulated request marked pending. Reset cleared the session fixture. |
| Print | Three 35-page reference sets verified for page count, layout dimensions and bookmarks. Each page corresponds to a separate individual PNG. |

The run has no live patient information, production chart writes or actual communications. It does not establish screen-reader quality, complete accessibility, verified clinical behavior, security or reliable offline persistence. Device testing should cover the home indicator, keyboard, in-car glare while parked, low vision, one-handed entry, touch with gloves and interruptions. The tablet uses simulated viewport changes, not physical rotation or a measured native app.

Test details are provided in `check.cjs`, `scenarios.cjs`, `check.log`, `scenarios.log`, `errors.json` and `geometry.json`. Each geometry row stores the ID, whether larger type was enabled, visible task pane height and full scroll height. Vertical scrolling is intentional. In the design PDFs the print compositor expands scrolling content to expose it.
