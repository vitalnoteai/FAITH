"""Finalize full-scroll boards. Keep a single screen per page with bookmarks and title."""
import fitz,json,os
from pathlib import Path
screens=json.load(open('catalog.json'));sizes=json.load(open('dimensions.json'))
for key,records in sizes.items():
    src=fitz.open(key+'.pdf')
    assert len(src)==len(screens)==35
    toc=[]
    for i,(p,s) in enumerate(zip(src,screens)):
        t=p.get_text()
        assert len(t)>130 and 'More' in t and 'undefined' not in t and '[object' not in t
        r=records[s['id']]
        assert abs(p.rect.width-.75*r['w'])<=1 and abs(p.rect.height-.75*r['height'])<=1
        toc.append([1,f"{i+1:02d}   {s['title']}",i+1])
    src.set_toc(toc)
    src.set_metadata({'title':'FAITH · '+key.replace('-',' ')+' · Clinical field edition 1.1','author':'Vitalnote AI','subject':'Simulated clinician screens · one view per page'})
    src.xref_set_key(src.pdf_catalog(),'OpenAction',f'[{src[0].xref} 0 R /FitH {src[0].rect.height}]')
    src.xref_set_key(src.pdf_catalog(),'PageLayout','/OneColumn')
    src.save('FAITH-'+key+'.pdf',garbage=4,deflate=True)
    d=fitz.open('FAITH-'+key+'.pdf')
    assert len(d)==len(d.get_toc())==35
    print(key,len(d),len(d.get_toc()))
