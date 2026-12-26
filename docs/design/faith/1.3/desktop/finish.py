"""Index each full-height desktop sheet and export uncropped screen PNGs."""
import json,fitz,collections
from pathlib import Path
s=fitz.open("raw.pdf")
boards=json.load(open('index.json'))
ids={b["id"]:i for i,b in enumerate(boards)}
assert len(s)==len(boards)==len(ids)==110,(len(s),len(boards))
links=collections.defaultdict(list)
for k,t,*xy in json.load(open('jumps.json')):
 links[k].append((t,fitz.Rect(*[v*.75 for v in xy])))
outline=[];last='';count=0
for i,b in enumerate(boards):
 p=s[i]
 assert b['id'] in p.get_text() and 'Acceptance test' in p.get_text() and len(p.get_text())>300,(i,b['id'])
 assert 'undefined' not in p.get_text() and 'NaN' not in p.get_text()
 assert abs(p.rect.width-1200)<1 and abs(p.rect.height-.75*b['sheetHeight'])<1,(p.rect,b['sheetHeight'])
 if last!=b['area']:
  last=b['area']
  outline.append([1,'Clinician workspace' if i==0 else 'Clinical records' if last=='Clinical' else last,i+1])
 outline.append([2,b['id']+'   '+b['title'],i+1])
 for a in p.get_links():p.delete_link(a)
 for dst,r in links[b['id']]:
  assert p.rect.contains(r),(b['id'],r)
  p.insert_link(dict(kind=fitz.LINK_GOTO,page=ids[dst],to=fitz.Point(0,0),**{'from':r}));count+=1
s.set_toc(outline,collapse=1)
s.set_metadata(dict(title='FAITH | Desktop design and engineering boards 1.3',author='Vitalnote AI',subject='Home Health · Desktop · Synthetic records'))
s.save('FAITH-Agency-Desktop.pdf',deflate=True,garbage=4)
pdf=fitz.open('FAITH-Agency-Desktop.pdf')
assert len(pdf)==110 and len(pdf.get_toc())==len(outline)
assert sum(len(p.get_links()) for p in pdf)==count
assert all(0<=a['page']<len(pdf) and a['kind']==fitz.LINK_GOTO for p in pdf for a in p.get_links())
print('Verified',len(pdf),'sheets and',count,'internal links',flush=True)
Path('boards').mkdir(exist_ok=True)
for i,b in enumerate(boards):
 p=pdf[i]
 img=p.get_pixmap(matrix=fitz.Matrix(4/3,4/3),clip=fitz.Rect(0,0,1200,b['uiHeight']*.75),alpha=False)
 img.save('boards/'+b['id']+'.png')
print('Exported 110 separate screens')

