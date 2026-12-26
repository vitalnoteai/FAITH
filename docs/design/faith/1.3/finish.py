from pathlib import Path
import fitz,json,collections
frames=json.load(open('prints.json'))
index=json.load(open('index.json'))
meta={a['id']:a for a in index}
assert len(meta)==25 and len(frames)==100
out=fitz.open()
devices=['Desktop','Tablet-Landscape','Tablet-Portrait','Phone']
toc=[]
for dev in devices:
 toc.append([1,dev.replace('-',' '),len(out)+1])
 for group in ['Agency','Patient-Family']:
  doc=fitz.open(dev+'-'+group+'.pdf')
  assert len(doc)==(17 if group=='Agency' else 8)
  section=''
  for p in doc:
   data=frames[len(out)+p.number]
   assert data['key']==dev
   k=data['id']
   item=meta[k]
   text=p.get_text()
   assert k in text and 'Interaction' in text and 'NaN' not in text and 'undefined' not in text
   assert abs(p.rect.height-data['total']*.75)<1.2 and abs(p.rect.width-data['width']*.75)<1.2
   if section!=item['group']:
    section=item['group']
    toc.append([2,section,len(out)+p.number+1])
   toc.append([3,k+' · '+item['title'],len(out)+p.number+1])
  out.insert_pdf(doc,links=False)
loc={(r['key'],r['id']):i for i,r in enumerate(frames)}
count=0
for i,r in enumerate(frames):
 p=out[i]
 for k,tag,*rect in r['linkRects']:
  target=loc[k,tag];bounds=fitz.Rect(*[x*.75 for x in rect])
  assert p.rect.contains(bounds),(i,bounds)
  p.insert_link({'kind':fitz.LINK_GOTO,'from':bounds,'page':target,'to':fitz.Point(0,0)})
  count+=1
out.set_toc(toc,collapse=1)
out.set_metadata(dict(title='FAITH | Home Health workflow boards 1.3',author='Vitalnote AI',subject='Design review · Agency and patient experiences · Synthetic examples'))
out.save('FAITH-Workflow-Boards.pdf',garbage=4,deflate=True)
d=fitz.open('FAITH-Workflow-Boards.pdf')
assert len(d)==100 and sum(len(p.get_links()) for p in d)==count
assert all(a['kind']==fitz.LINK_GOTO and 0<=a['page']<100 for p in d for a in p.get_links())
print('Verified',len(d),'pages',count,'internal links',flush=True)
for i,p in enumerate(d):
 r=frames[i]
 folder=Path('boards')/r['key']
 folder.mkdir(parents=True,exist_ok=True)
 scale=4/3 if r['width']>1000 else 8/3
 p.get_pixmap(matrix=fitz.Matrix(scale,scale),clip=fitz.Rect(0,0,r['width']*.75,r['h']*.75),alpha=False).save(folder/(r['id']+'.png'))
print('Verified and exported',len(frames),'layouts')
