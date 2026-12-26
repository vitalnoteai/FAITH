const assert=require('node:assert/strict')
require('./browser.cjs')(async(p,load)=>{
  let all=[]
  for(let k of ['desktop/FAITH-Desktop.html','clinician/FAITH-Clinician.html']){
   await load(k)
   const isDesk=k.startsWith('desktop')
   const sizes=isDesk?[[1024,768],[1280,800],[1366,768],[1440,900],[1600,1000],[1920,1080]]:[[360,800],[390,844],[820,1180],[1180,820]]
   for(const [width,height] of sizes)for(let large of [false,true]){
    await p.setViewportSize({width,height})
    const r=await p.evaluate(async({isDesk,large})=>{
     let known=isDesk?deskList.map(b=>b.id):catalog,errs=[]
     for(let id of known){
      if(isDesk){document.documentElement.dataset.type=large?'large':'default';render(id)}
      else{fixture(id);if(large){state.large=true;render()}}
      await document.fonts.ready
      const parts=document.querySelectorAll(isDesk?'.mast,.viewport,.authPage':'.content,.top,.pane')
      for(let e of parts){
       if(e.scrollWidth-e.clientWidth>2)errs.push([id,e.className,e.scrollWidth-e.clientWidth])
      }
     }
     return {count:known.length,errs}
    },{isDesk,large})
    all.push({k,width,height,large,...r})
    if(r.errs.length)console.log(width,large,r.errs.length,r.errs.slice(0,3))
   }
  }
  console.log('checked',all.reduce((n,r)=>n+r.count,0),'layouts')
  require('fs').writeFileSync('baseline-checks.json',JSON.stringify(all))
  assert.equal(all.some(t=>t.errs.length),false)
})
