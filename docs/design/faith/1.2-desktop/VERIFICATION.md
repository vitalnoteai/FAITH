# Desktop verification

The release check covered 113 view IDs at six browser viewport sizes and two root text sizes, for 1,356 rendered layouts. Each row reports the number of views checked with each root. The raw results are recorded in [qa.json](qa.json).

| Viewport | Standard | Large |
| --- | --- | --- |
| 1024 × 768 | 113 | 113 |
| 1280 × 800 | 113 | 113 |
| 1366 × 768 | 113 | 113 |
| 1440 × 900 | 113 | 113 |
| 1600 × 1000 | 113 | 113 |
| 1920 × 1080 | 113 | 113 |

No main viewport had horizontal overflow. The checks recorded zero flagged clipped or overflowing containers, visible HTML copy below 15 px in the inspected content, rendered enabled action buttons or links under 44 px tall in that content, or missing-value markers. The test excludes SVG internals, hidden elements, dialog contents and native input text. Natural vertical scrolling is expected.

The interaction test covered the text setting, active encounter, missing reading error, draft retention, closeout confirmation, directory, roster search, selected visit transfer, measure lookup, example sign-in, schedule, confirmation queue, guide and browser history. The PDF checks covered page count, sheet boundaries, extracted labels, outline and 2,103 internal destinations. Each of the 113 screens has a separate raster export and a Markdown implementation note.

These results describe Chromium rendering and selected interactions on simulated data. They do not establish clinical usability, keyboard or screen-reader conformance across browsers, EHR integration, or behavior under actual patient load. Before release, observe clinicians completing documentation, reassignment and late-result review on the agency’s representative hardware, including at increased OS text sizes and browser zoom. Recheck permissions, conflict handling and receipt status against the target systems.
