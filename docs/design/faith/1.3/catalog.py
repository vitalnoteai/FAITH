from pathlib import Path
import csv,json,fitz,collections
screens=json.load(open('index.json'))
layouts=json.load(open('checks.json'))
runs=json.load(open('baseline-checks.json'))
assert len(screens)==25 and len({s['id'] for s in screens})==25
assert len(layouts)==32 and sum(len(r['rec']) for r in layouts)==400
assert all(not any(b[k] for k in ['over','issues','invalid']) for r in layouts for b in r['rec'])
assert sum(r['count'] for r in runs)==1600 and not any(r['errs'] for r in runs)
assert len(json.load(open('desktop/measures.json'))['records'])==581
links={'RF01':'OP02 · OP03','RF02':'OP03','RF03':'OP02 · OP03','RF04':'OP03','CN01':'CL01 · OP09','CN02':'EV01 · VISIT','CN03':'CL04 · ASSESS','ADP1':'EV04 · CL08','ADP2':'EV04 · CL08','ADP3':'EV04 · CL08','ADP4':'EV05 · REVIEW','BD01':'EX02','BD02':'EX07','BD03':'EX02 · EX07','BD04':'OP01 · EX01','BD05':'EX03 · OP06','BD06':'EX04 · QA06','PF01':'PT02 · CM01','PF02':'PT03 · CM03','PF03':'PT04 · CM02','PF04':'PT06 · CL04','PF05':'PT05 · CM04','PF06':'PT07 · RV11','PF07':'PT08 · CM03','PF08':'PT01 · PT09'}
devices=['Desktop','Tablet-Landscape','Tablet-Portrait','Phone']
Path('screens').mkdir(exist_ok=True)
routes=['# Workflow design directory','','[Overview](README.md) · [Review book](FAITH-Workflow-Boards.pdf) · [Screen coverage](FAITH-Workflow-Coverage.csv)','','Each name opens a behavior spec. Page numbers link to the matching PDF layout. PT codes refer to early patient concepts. They are not routes in the clinician workspace.','','| Screen | Title | Related views | Desktop | Wide tablet | Tablet | Phone |','| --- | --- | --- | --- | --- | --- | --- |']
with open('FAITH-Workflow-Coverage.csv','w',newline='',encoding='utf-8-sig') as output:
 w=csv.writer(output)
 w.writerow(['Review ID','Workflow','Title','Review role','Related existing views','Desktop page','Landscape tablet page','Portrait tablet page','Phone page','Data source','Expected behavior','Exception','Acceptance example','Source gap reconciliation'])
 for i,b in enumerate(screens):
  k=b['id'];title=b['title'];category=b['group'];pages=[i+1+25*j for j in range(4)]
  caption='Confirm proposed intake definitions and clock against source register.' if k.startswith('RF') else 'Source register row pending. Review ID only.'
  w.writerow([k,category,title,b['role'],links[k],*pages,b['source'],b['rule'],b['edge'],b['test'],caption])
  routes.append(f"| {k} | [{title}](screens/{k}.md) | {links[k]} | "+' | '.join(f'[{p}](FAITH-Workflow-Boards.pdf#page={p})' for p in pages)+' |')
  app='Patient-Family' if k.startswith('PF') else 'Agency'
  imgs=' · '.join(f'[{name}](../boards/{name}/{k}.png)' for name in devices)
  for name in devices:assert Path(f'boards/{name}/{k}.png').is_file()
  Path(f'screens/{k}.md').write_text(f"""# {k} | {title}

[Directory](../DIRECTORY.md) · [Interactive view](../FAITH-{app}.html#{k}) · [PDF](../FAITH-Workflow-Boards.pdf#page={pages[0]})

{category} · {b['role']} · Related views {links[k]}

{imgs}

![{title}](../boards/Desktop/{k}.png)

## Source

{b['source']}

## Expected behavior

{b['rule']}

## Exception

{b['edge']}

## Acceptance example

{b['test']}

{caption}
""")
Path('DIRECTORY.md').write_text('\n'.join(routes)+'\n')
for name,count in [('FAITH-Workflow-Boards.pdf',100),('desktop/FAITH-Agency-Desktop.pdf',110)]:
 doc=fitz.open(name)
 assert len(doc)==count
 for p in doc:
  for dest in p.get_links():assert dest['kind']==fitz.LINK_GOTO and 0<=dest['page']<count
 print(name,count,sum(len(p.get_links()) for p in doc))
print(len(screens),'specifications and coverage entries')

