const fs=require('fs'),assert=require('node:assert/strict')
require('./browser.cjs')(async(p,load)=>{
 let result=[],index=[]
 for(let name of ['Agency','Patient-Family']){
  await load('FAITH-'+name+'.html')
  const records=await p.evaluate(()=>Object.values(pages).map(({render,...b})=>b))
  console.log(name,records.map(v=>v.id).join(' '));index.push(...records)
  for(let w of [1600,1366,1180,820,390,360,1024,1280])for(let size of [16,18]){
   await p.setViewportSize({width:w,height:1000})
   const rec=await p.evaluate(async size=>{
    document.documentElement.dataset.size=size===18?'large':'default';let arr=[]
    for(const b of Object.values(pages)){
     draw(b.id);await document.fonts.ready
     let issues=[]
     for(let e of document.querySelectorAll('#mainFrame *:not(svg *)')){
      if(!e.clientWidth||e.nodeName==='svg'||e.matches('input,textarea,select'))continue
      let delta=e.scrollWidth-e.clientWidth
      if(delta>2&&getComputedStyle(e).overflowX!=='auto')issues.push([String(e.className),delta,e.textContent.slice(0,22)])
      if(e.matches('button:not(:disabled)')&&e.offsetHeight<44)issues.push([e.className,'short',e.offsetHeight])
     }
     arr.push({id:b.id,issues,over:Math.max(0,document.documentElement.scrollWidth-innerWidth),height:el('mainFrame').offsetHeight,invalid:/undefined|NaN|\[object Object\]/.test(el('mainFrame').innerText)})
    }
    return arr
   },size)
   let bad=rec.filter(t=>t.issues.length||t.over||t.invalid)
   if(bad.length)console.log(w,size,JSON.stringify(bad).slice(0,260))
   result.push({w,size,rec})
  }
 }
 fs.writeFileSync('checks.json',JSON.stringify(result));fs.writeFileSync('index.json',JSON.stringify(index,null,2))
 await p.setViewportSize({width:1600,height:1000})
 await load('FAITH-Agency.html')
 for(let route of ['DESK','FIELD']){
 if(route==='FIELD')await p.setViewportSize({width:390,height:844})
 await p.evaluate(route=>go(route),route)
 const frame=p.frameLocator('#archive')
 await frame.locator(route==='DESK'?'.stage':'.content').waitFor()
 let sub=p.frames()[1]
 let data=await sub.evaluate(route=>route==='DESK'?deskList.map(b=>({id:b.id,title:b.title})):catalog.map(id=>({id,title:views[id].title})),route)
 console.log(route,data.length)
 assert.equal(data.length,route==='DESK'?110:35)
 fs.writeFileSync(route+'-index.json',JSON.stringify(data,null,2))
 if(route==='DESK'){
  const bad=await sub.evaluate(()=>{
   let out=[];for(let b of deskList){render(b.id);for(let a of document.querySelectorAll('a[href^="#"]'))if(!byId[a.hash.slice(1)])out.push(a.hash)
   if(!(' CL02 EV01 EV02 EV03 EV04 EV05 CL01 CL03 CL04 CL05 CL06 CL07 CL08 CL09 CL10 CL11 CL12 CL13 CL14 CL15 CL16 CL17 OP01 OP02 OP03 OP04 OP05 OP06 OP07 OP08 OP09 OP10 CM01 CM02 CM03 CM04 CM05 CM06 CM07 IN01 IN02 IN03 IN04 IN05 IN06 IN07 WF01 WF02 WF03 WF04 WF05 ME01 ME02 ME03 ME04 QA01 QA02 QA03 QA04 QA05 QA06 QA07 QA08 RV01 RV02 RV03 RV04 RV05 RV06 RV07 RV08 RV09 RV10 RV11 RV12 EX01 EX02 EX03 EX04 EX06 EX07 AD01 AD02 AD03 AD04 AD05 AD06 AD07 AD08 AD09 AD10 AD11 AS02 AS03 AS04 AS05 AC01 AC02 AC03 AC04 AC05 AC06 ST01 ST02 ST03 ST04 ST05 ST06 ST07 ST08 ').includes(' '+b.id+' '))out.push(b.id)
   if(root.querySelector('.mast')?.scrollWidth>1600)out.push('mast'+b.id)
   }render('EV04');return out
  });console.log('Visibility',bad.slice(0,20));assert.equal(bad.length,0)
  await frame.locator('.mastActions button').first().click()
 }else{await sub.evaluate(()=>fixture('CL08'));await frame.getByText('Dictate with ADAPT',{exact:false}).click()}
 await p.locator('[data-page=ADP1]').waitFor()
 console.log('Back to ADAPT from '+route)
 }
 console.log(result.reduce((n,x)=>n+x.rec.length,0),'layouts checked')
})
