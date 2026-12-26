const fs=require('fs')
const screens=[[390,844,'Phone'],[820,1180,'Tablet-Portrait'],[1180,820,'Tablet-Landscape']]
require('./runtime.cjs')(async p=>{
const dimensions={}
for(let [w,h,key] of screens){
 await p.setViewportSize({width:w,height:h});await p.emulateMedia({media:'screen'})
 let r=await p.evaluate(async({w,h})=>{
   const bucket=document.createElement('div'),rows={};let css=''
   let mainCss=D.styleSheets[0];for(let i=mainCss.cssRules.length-1;i>=0;i--){let r=mainCss.cssRules[i];if(r.type===4){let selected=matchMedia(r.conditionText).matches?[...r.cssRules].map(x=>x.cssText):[];mainCss.deleteRule(i);for(let c of selected.reverse())mainCss.insertRule(c,i)}}
   for(let id of catalog){
    fixture(id)
    let pane=document.querySelector('.content')
    for(let e of document.querySelectorAll('textarea'))e.style.height=e.scrollHeight+6+'px'
    let height=Math.ceil((h+Math.max(0,...[...document.querySelectorAll('.content,.side,.aside')].map(e=>e.scrollHeight-e.clientHeight))+4)/4)*4
    let app=document.querySelector('#app')
    app.style.height=height+'px'
    let clone=app.cloneNode(true)
    for(let el of clone.querySelectorAll('input')){if(el.type==='time'){el.type='text';el.value=el.defaultValue}}
    for(let [i,el] of [...clone.querySelectorAll('textarea')].entries()){el.value=app.querySelectorAll('textarea')[i].value}
    let frame=D.createElement('section');frame.style='width:'+w+'px;height:'+height+'px;position:relative;overflow:hidden;break-after:page;page:p'+id;clone.style.position='absolute';clone.style.inset='0';clone.style.width=w+'px';clone.dataset.id=id;frame.appendChild(clone);bucket.appendChild(frame)
    css+='@page p'+id+'{size:'+w+'px '+height+'px;margin:0;}\n'
    rows[id]={w,h,height}
    app.style.height=''
   }
   let style=document.createElement('style');style.textContent=css+'*{-webkit-print-color-adjust:exact;print-color-adjust:exact} body{margin:0}section:last-child{break-after:auto!important}';document.head.append(style)
   document.body.replaceChildren(bucket);await document.fonts.ready;await Promise.all([...document.images].map(x=>x.decode()))
   return rows
 },{w,h})
 dimensions[key]=r
 await p.pdf({width:w+'px',height:h+'px',path:key+'.pdf',printBackground:true,preferCSSPageSize:true,tagged:false,timeout:120000})
 console.log('Printed',key);await p.reload();await p.evaluate(()=>document.fonts.ready)
}
fs.writeFileSync('dimensions.json',JSON.stringify(dimensions,null,2))
})
