const fs=require('fs')
require('./browse.cjs')(async p=>{
 await p.emulateMedia({media:'screen'})
 const base=[['CL02','Day'],['EV01','Visit'],['OP01','Handoff'],['OP05','Schedule'],['CM01','Confirmations'],['EV02','Readings'],['RV01','Revenue']]
 fs.mkdirSync('screens',{recursive:true})
 for(let [k,key] of base){
   await p.evaluate(id=>{render(id);return document.fonts.ready},k)
   await p.screenshot({path:'screens/FAITH-Desktop-'+key+'.png'})
 }
 const results=await p.evaluate(async printStyles=>{
  let list=[],jumps=[],output=document.createElement('div')
  const st=document.styleSheets[0]
  for(let i=st.cssRules.length-1;i>=0;i--){
   const r=st.cssRules[i]
   if(r.type===4){let a=matchMedia(r.conditionText).matches?[...r.cssRules].map(s=>s.cssText):[];st.deleteRule(i);for(let c of a.reverse())st.insertRule(c,i)}
  }
  const stylesheet=document.createElement('style')
  stylesheet.textContent=printStyles
  document.head.append(stylesheet)
  let css=''
  const w=1600,h=1000
  for(let b of deskList){
   const id=b.id
   render(id)
   await document.fonts.ready
   const app=root.firstElementChild
   for(let el of app.querySelectorAll('textarea'))el.style.height=Math.max(el.offsetHeight,el.scrollHeight+8)+'px'
   for(let el of app.querySelectorAll('input[type=time]')){let v=el.value;el.type='text';el.value=v}
   const layoutH=()=>Math.max(0,...[...app.querySelectorAll('.viewport,.workRail')].map(t=>t.scrollHeight-t.clientHeight),app.scrollHeight-h)
   let height=Math.ceil((h+layoutH()+4)/4)*4
   app.style.height=height+'px';app.style.width=w+'px'
   let targetSet=[...new Set(String(b.links||'').split(' ').filter(k=>!!byId[k]))]
   let hand=document.createElement('footer');hand.className='handoffStrip'
   hand.innerHTML='<div class="contractHead"><span>'+id+'</span><strong>'+safe(b.title)+'</strong><code>'+safe(b.path)+'</code><small>FAITH &nbsp; / &nbsp; Desktop 1.2 &nbsp; &nbsp; '+String(b.page).padStart(3,'0')+' &nbsp; / &nbsp; '+deskList.length+'</small></div><div class="contractCols">'+[['Source',b.source],['Interaction',b.rule],['Exception',b.edge],['Acceptance test',b.test]].map(([t,v])=>'<div><b>'+t+'</b><p>'+safe(v)+'</p></div>').join('')+'</div><div class="contractFoot">Related views'+targetSet.map(k=>'<a href="#'+k+'">'+k+'</a>').join('')+'<span>Requirements &nbsp; '+safe(b.refs)+'</span></div>'
   root.appendChild(hand)
   let finalHeight=Math.ceil((height+hand.getBoundingClientRect().height+6)/4)*4
   let page=document.createElement('section')
   page.className='sheetPage'
   page.style.height=finalHeight+'px';page.style.page='p'+id
   for(let el of root.querySelectorAll('a[href^="#"],button[onclick]')){
    let target=el.hash?.slice(1)||el.getAttribute('onclick')?.match(/go\(['"]([A-Z]{2}[0-9]{2})['"]\)/)?.[1]
    if(!byId[target]||target===id)continue
    let r=el.getBoundingClientRect()
    if(r.width>1&&r.height>1)jumps.push([id,target,r.x,r.y,r.right,r.bottom])
   }
   for(let a of root.querySelectorAll('a'))a.removeAttribute('href')
   let {html,full,phones,...obj}=b
   delete obj.body
   list.push({...obj,area:areaNames[groupOf(id)],uiHeight:height,sheetHeight:finalHeight,desktopLinks:targetSet,mode:custom[b.id]?'Interactive':(['OP09','ME01'].includes(b.id)?'Searchable':'Reference')})
   hand.style.top=height+'px';page.appendChild(app);page.appendChild(hand);output.appendChild(page)
   css+='@page p'+id+'{size:'+w+'px '+finalHeight+'px;margin:0;}\n'
  }
  stylesheet.textContent+=css
  document.body.replaceChildren(output)
  await document.fonts.ready;await Promise.all([...document.images].map(el=>el.decode()))
  const overflow=[...document.querySelectorAll('.sheetPage,.viewport,.workRail')].filter(t=>t.scrollHeight-t.clientHeight>1||t.scrollWidth-t.clientWidth>1).map(t=>[t.closest('.sheetPage').style.page,t.className,t.scrollHeight-t.clientHeight,t.scrollWidth-t.clientWidth])
  return {list,jumps,overflow}
 },fs.readFileSync('print.css','utf8'))
 console.log('Total boards',results.list.length,'links',results.jumps.length,'overflow',JSON.stringify(results.overflow).slice(0,320))
 fs.writeFileSync('index.json',JSON.stringify(results.list,null,2));fs.writeFileSync('jumps.json',JSON.stringify(results.jumps))
 if(results.overflow.length)throw Error('Review overflow before publishing')
 await p.pdf({width:'1600px',height:'1000px',printBackground:true,preferCSSPageSize:true,tagged:false,path:'raw.pdf',timeout:180000})
 console.log('PDF written')
})
