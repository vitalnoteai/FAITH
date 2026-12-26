from pathlib import Path
import json,fitz,csv
screens=json.load(open('catalog.json'));sizes=json.load(open('dimensions.json'))
mapping={'FD01':'FD01 CL02 OP05','WEEK':'CL02 OP05','STOP':'FD01 OP05','PATIENTS':'OP09 CL01','PREP':'FD01 CM01','ARRIVAL':'FD01','VISIT':'FD02 CL02','VITALS':'FD02 CL08','ASSESS':'FD02 CL08','CL08':'CL08 FD03','CL12':'CL12 OP07','REVIEW':'FD05 CL08','DONE':'FD05 CL12','INBOX':'CM04 CL02','THREAD':'CM06 CL12','MARA':'FD02 CL08','CONFLICT':'CL08 IN02','SYNC':'FD03 ST08','RECONNECT':'FD04 ST06','MORE':'AC04','INDEX':'DS02'}
text=['# Clinician screens','', 'Each page number applies to all three PDF sets. The PNGs expand scrollable content at the original layout width. The HTML uses the actual device viewport.', '', '| Page | Screen | Source boards | Phone | Portrait | Landscape |','|---|---|---|---|---|---|']
with open('mapping.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['Page','Screen ID','Title','Earlier boards','Task','Action','Review check'])
 for i,s in enumerate(screens):
  k=s['id'];ref=mapping.get(k,k)
  w.writerow([i+1,k,s['title'],ref,s['goal'],s['action'],s['check']])
  text.append(f"| {i+1} | {k} · {s['title']} | {ref} | "+' | '.join(f'[Open](boards/{d}/{k}.png)' for d in sizes)+' |')
Path('SCREENS.md').write_text('\n'.join(text)+'\n')
for key,r in sizes.items():
 d=fitz.open('FAITH-'+key+'.pdf')
 out=Path('boards')/key
 out.mkdir(parents=True,exist_ok=True)
 for p,s in zip(d,screens):
  z=2 if key=='Phone' else 4/3
  p.get_pixmap(matrix=fitz.Matrix(z,z)).save(out/(s['id']+'.png'))
 assert len(list(out.glob('*.png')))==35
 print(key,'OK')
