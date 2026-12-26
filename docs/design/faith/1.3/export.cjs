const fs=require('fs')
const sizes=[[1600,1000,'Desktop'],[1180,820,'Tablet-Landscape'],[820,1180,'Tablet-Portrait'],[390,844,'Phone']]
require('./browser.cjs')(async(p,load)=>{
 let records=[]
 for(let [width,height,key] of sizes) for(let audience of ['Agency','Patient-Family']){
  await p.setViewportSize({width,height});await p.emulateMedia({media:'screen'})
  await load('FAITH-'+audience+'.html')
  let output=await p.evaluate(async({width,height,key})=>{
   const st=document.styleSheets[0]
   for(let i=st.cssRules.length-1;i>=0;i--){
     let r=st.cssRules[i];if(r.type!==4)continue
     let rules=matchMedia(r.conditionText).matches?[...r.cssRules].map(q=>q.cssText):[]
     st.deleteRule(i);for(let t of rules.reverse())st.insertRule(t,i)
   }
   let pre=document.createElement('style')
   document.head.append(pre)
   pre.textContent= `
    *{print-color-adjust:exact;-webkit-print-color-adjust:exact}
    .workNav{align-self:stretch}.workNav,.topline{position:static;height:auto;overflow:visible}
    #mainFrame{min-height:${height}px;grid-template-rows:var(--bar) 1fr}
    .art{position:relative;overflow:hidden;break-after:page;background:var(--bg);break-inside:avoid}
    .art:last-child{break-after:auto}
    .art>#mainFrame,.art>.legend{position:absolute;top:0;left:0;width:${width}px}
    .legend{padding:${width>700?'19px 24px':'16px'};background:#0c1f30;border-top:4px solid #49dfed}
    .lgHead{display:flex;align-items:center;flex-wrap:wrap;gap:9px 15px;padding-bottom:12px;border-bottom:1px solid var(--line)}
    .lgHead strong{font:700 1.1875rem Manrope}.lgHead span:last-child{margin-left:auto;font-size:15px;color:var(--muted)}
    .explain{display:grid;gap:16px;grid-template-columns:${width>1300?'1fr 1.25fr 1.2fr 1.2fr':width>700?'1fr 1fr':'1fr'};padding-top:16px}
    .explain p{font-size:16px;color:#d6e3f0;margin-top:4px}
    .devices{display:flex;gap:12px;margin-top:15px;flex-wrap:wrap}
    .devices span{padding:6px 11px;border-radius:6px;font-size:15px;font-weight:700;background:#18384d;color:#8aecff}
    .devices span.current{background:#1b4b49;color:var(--mint)}
    `
   let book=document.createElement('div'),data=[],css=''
   for(let b of Object.values(pages)){
    draw(b.id);await document.fonts.ready
    let root=el('mainFrame')
    for(let e of root.querySelectorAll('textarea'))e.style.height=Math.max(e.offsetHeight,e.scrollHeight+6)+'px'
    for(let e of root.querySelectorAll('input[type=time]')){let v=e.value;e.type='text';e.value=v}
    let h=Math.ceil(root.scrollHeight/4)*4
    root.style.height=h+'px'
    let footer=document.createElement('footer')
    footer.className='legend'
    const row=(t,v)=>'<div><strong class="cyan">'+safe(t)+'</strong><p>'+safe(v)+'</p></div>'
    footer.innerHTML='<div class="lgHead">'+pill(b.id)+'<strong>'+safe(b.title)+'</strong><span>'+safe(b.role)+' · '+width+' px</span></div><div class="explain">'+(width>700?row('Source',b.source)+row('Interaction',b.rule)+row('Exception',b.edge)+row('Acceptance test',b.test):row('Interaction',b.rule))+'</div><div class="devices">'+[['Desktop','Desktop'],['Tablet-Landscape','Wide tablet'],['Tablet-Portrait','Tablet'],['Phone','Phone']].map(([id,v])=>'<span data-size="'+id+'" class="'+(key===id?'current':'')+'">'+v+'</span>').join('')+'</div>'
    document.body.append(footer)
    const total=Math.ceil((h+footer.offsetHeight+5)/4)*4
    let linkRects=[]
    for(let n of footer.querySelectorAll('[data-size]')){
      let r=n.getBoundingClientRect()
      if(n.dataset.size!==key)linkRects.push([n.dataset.size,b.id,r.x,r.y,r.right,r.bottom])
    }
    for(let n of root.querySelectorAll('button[onclick]')){
     let t=n.getAttribute('onclick')?.match(/^go\(['"]([A-Z0-9]{4})['"]\)$/)?.[1]
     if(!pages[t]||t===b.id)continue
     let r=n.getBoundingClientRect();if(r.width)linkRects.push([key,t,r.x,r.y,r.right,r.bottom])
    }
    let sheet=document.createElement('div')
    sheet.className='art';sheet.style.cssText='height:'+total+'px;width:'+width+'px;page:board'+b.id+';'
    let copy=root.cloneNode(true)
    copy.id='artFrame'
    for(let [i,f] of [...copy.querySelectorAll('textarea,input,select')].entries())f.value=root.querySelectorAll('textarea,input,select')[i].value
    footer.style.top=h+'px'
    sheet.append(copy,footer);book.appendChild(sheet)
    css+='@page board'+b.id+'{size:'+width+'px '+total+'px;margin:0}\n'
    data.push({id:b.id,h,width,total,key,linkRects})
    root.style.height=''
   }
   document.body.replaceChildren(book)
   for(let n of book.querySelectorAll('#artFrame'))n.id='mainFrame'
   pre.textContent+=css
   await document.fonts.ready;await Promise.all([...document.images].map(im=>im.decode()))
   const problems=[...book.querySelectorAll('.art,#mainFrame,.legend')].filter(e=>e.scrollWidth-e.clientWidth>1||e.scrollHeight-e.clientHeight>1).map(e=>[e.className||e.id,e.scrollWidth-e.clientWidth,e.scrollHeight-e.clientHeight])
   return {data,problems}
  },{width,height,key})
  let prefix=key+'-'+audience
  console.log(prefix,output.data.length,JSON.stringify(output.problems.slice(0,5)))
  records.push(...output.data)
  await p.pdf({width:width+'px',height:height+'px',path:prefix+'.pdf',preferCSSPageSize:true,printBackground:true,tagged:false,timeout:90000})
 }
 fs.writeFileSync('prints.json',JSON.stringify(records))
})
