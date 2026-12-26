"""Generate one Markdown spec per view, the directory, and requirement crosswalks."""
from pathlib import Path
import json, csv, collections, re
rows=json.load(open('index.json'))
qa=json.load(open('qa.json'))
assert len(rows)==113 and len(qa)==12
assert all(len(run['rec'])==113 for run in qa)
for run in qa:
 for r in run['rec']:
  assert not any(r[k] for k in ['small','short','issues','wide','invalid']),(run['w'],run['size'],r)
specs=Path('screens')
specs.mkdir(exist_ok=True)
index={b['id']:b for b in rows}
refs=collections.defaultdict(list)
def save(name,data): Path(name).write_text(data.strip()+'\n',encoding='utf8')
def link(k):return f"[{k}](screens/{k}.md)"
directory=['# Desktop screen directory','','[Overview](README.md) · [Prototype](FAITH-Desktop.html) · [Engineering boards](FAITH-Desktop.pdf)','','The page number matches the engineering PDF. Each ID opens its implementation notes. A PNG shows the full vertical extent of the screen.']
last=''
for b in rows:
 k=b['id']
 for code in b['refs'].split():refs[code].append(k)
 if b['area']!=last:
  last=b['area']
  label='Clinician workspace' if b['page']==1 else 'Clinical records' if last=='Clinical' else last
  directory.extend(['',f'## {label}','','| Page | ID | Screen | Role | Review mode |','| --- | --- | --- | --- | --- |'])
 directory.append(f"| {b['page']} | {link(k)} | [{b['title']}](boards/{k}.png) | {b['role']} | {b['mode']} |")
 related=' · '.join(f"[{t} {index[t]['title']}]({t}.md)" for t in b['desktopLinks'])
 external=' '.join(t for t in b['links'].split() if t not in index)
 if external:related+='\n\nCross-device references in the 1.0 directory include '+external+'.'
 save(specs/(k+'.md'),f"""# {k} | {b['title']}

[Directory](../DIRECTORY.md) · [Prototype](../FAITH-Desktop.html#{k}) · [Engineering sheet {b['page']}](../FAITH-Desktop.pdf#page={b['page']})

{b['purpose']}

![{b['title']}](../boards/{k}.png)

| Detail | Design |
| --- | --- |
| Primary role | {b['role']} |
| Review mode | {b['mode']} |
| Proposed route | `{b['path']}` |
| Primary action | {b['action']} |
| Source | {b['source']} |
| Design references | {b['refs']} |

## Expected behavior

{b['rule']}

## Exception

{b['edge']}

## Acceptance example

{b['test']}

## Related views

{related}

See the [desktop contract](../DESKTOP.md) for resizing and prototype limits. The review mode describes the design artifact. Acceptance examples describe intended implementation behavior.
""")
save('DIRECTORY.md','\n'.join(directory))
save('TRACEABILITY.md','# Desktop traceability\n\nReferences are inherited design mappings. A reference does not authorize a mechanism.\n\n[Product scope](scope.csv) · [Mechanisms](mechanisms.md)\n\n| Reference | Desktop views |\n| --- | --- |\n'+'\n'.join('| '+code+' | '+' · '.join(link(k) for k in refs[code])+' |' for code in sorted(refs)))
with open('screens.csv','w',newline='',encoding='utf-8-sig') as out:
 cols=['page','id','title','area','role','mode','path','purpose','action','tools','source','rule','edge','test','links','refs']
 w=csv.DictWriter(out,fieldnames=cols,extrasaction='ignore');w.writeheader();w.writerows(rows)
save('VERIFICATION.md',"""# Desktop verification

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

These results describe Chromium rendering and selected interactions on simulated data. They do not establish clinical usability, keyboard or screen-reader conformance across browsers, EHR integration, or behavior under actual patient load. Before release, observe clinicians completing documentation, reassignment and late-result review on the agency’s representative hardware, including at increased OS text sizes and browser zoom. Recheck permissions, conflict handling and receipt status against the target systems.""")
print('Screen specs',len(rows),'layout checks',len(rows)*len(qa),'references',len(refs))

