const fs=require('fs')
require('./browse.cjs')(async p=>{
 const ids=await p.evaluate(()=>deskList.map(b=>b.id));console.log('Boards',ids.length)
 if(process.argv[2]){
 for(let id of process.argv.slice(2)){await p.evaluate(k=>{render(k);return document.fonts.ready},id);await p.screenshot({path:'see-'+id+'.png'})}
 return
 }
 const report=[]
 for(let w of [1600,1440,1366,1280,1024,1920])for(let size of [16,18]){
 await p.setViewportSize({width:w,height:({1600:1000,1440:900,1366:768,1280:800,1024:768,1920:1080})[w]})
 let rec=await p.evaluate(async size=>{
 document.documentElement.dataset.type=size===18?'large':'default'
 let results=[]
 for(let b of deskList){
 render(b.id)
 await document.fonts.ready
 const issues=[],short=[],small=[],view=root.querySelector('.viewport')||root.firstElementChild
 let wide=view.scrollWidth-view.clientWidth
 const nodes=[...root.querySelectorAll('.stage *:not(svg *),.fullInner *:not(svg *)')]
 for(let el of nodes){
 let st=getComputedStyle(el),diff=el.scrollWidth-el.clientWidth,dH=el.scrollHeight-el.clientHeight
 if(el.clientWidth<1||el.clientHeight<1||el.nodeName==='svg'||el.tagName==='TEXTAREA')continue
 if((diff>2||dH>4&&st.overflowY==='hidden')&&st.overflowX!=='visible'&&el.tagName!=='INPUT')issues.push([el.className||el.tagName,diff,dH,el.textContent.slice(0,45)])
 if(parseFloat(st.fontSize)<14.9&&[...el.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()))small.push([el.className||el.tagName,st.fontSize,el.textContent.slice(0,20)])
 if((el.matches('button,a')&&!el.disabled)&&el.getBoundingClientRect().height<44)short.push([el.className,el.getBoundingClientRect().height])
 }
 results.push({id:b.id,invalid:/undefined|NaN|\[object Object\]/.test(root.innerText),height:view.scrollHeight,wide,issues,small,short})
 }
 return results
 },size)
 let sum=(k)=>rec.filter(b=>k==='wide'?b.wide>0:k==='invalid'?b.invalid:b[k].length).map(b=>b.id).join(',')
 console.log(w,size,'wide',sum('wide'),'invalid',sum('invalid'),'issues',sum('issues'),'short',sum('short'),'small',sum('small'))
 report.push({w,size,rec})
 fs.writeFileSync('qa.json',JSON.stringify(report))
 }
})
