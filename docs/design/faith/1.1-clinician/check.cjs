const fs=require('fs')
require('./runtime.cjs')(async p=>{
let res={},err=[],all=[]
for(let [width,height] of [[320,680],[699,970],[1119,820],[360,800],[390,844],[430,932],[844,390],[700,1024],[768,1024],[820,1180],[1024,768],[1120,820],[1180,820],[1366,1024]]){
 await p.setViewportSize({width,height})
 let z=await p.evaluate(()=>{
 let m=[],out=[],examples=[]
 for(let size of [false,true])for(let id of catalog){
 fixture(id);if(size){state.large=true;refresh()}
 let container=document.querySelector('.content'),app=document.querySelector('#app'),pr=s=>out.push([id,size,...s]),target=n=>n.getBoundingClientRect()
 if(innerWidth===390&&!size)examples.push({id,title:views[id].title,goal:views[id].goal,check:views[id].acceptance,action:views[id].primaryLabel})
 let w=Math.max(app.scrollWidth,document.documentElement.scrollWidth)
 if(w>innerWidth+1)pr(['page',w-innerWidth])
 if(container.clientHeight<95&&innerHeight>600)pr(['pane',container.clientHeight])
 if(document.querySelectorAll('.nav').length!==2)pr(['nav error'])
 if(app.innerText.match(/undefined|\[object Object\]|NaN|">/))pr(['text glitch'])
 for(let n of document.querySelectorAll('#app button,#app input,#app textarea')){
 let r=target(n);if(!r.width)continue
 let a=handlers[+n.dataset.tap];if(n.tagName==='BUTTON'&&typeof a!=='function'&&!views[a])pr(['route',a])
 if(r.width<47.95||r.height<51.95)pr(['tap',n.outerHTML.slice(0,65),r.width,r.height])
 if(parseFloat(getComputedStyle(n).fontSize)<15)pr(['small type',n.className])
 }
 for(let n of document.querySelectorAll('.workspace,.content,.card,.day,.nav,.item,.row,.side,.detailbar,.top,.group,.stack,.choice,.aside,.tab,.rail-link,.btn,.action,.phone,.visitrow')){
 if(n.clientWidth&&n.scrollWidth>n.clientWidth+2)pr(['width',n.className,n.scrollWidth-n.clientWidth,n.innerText.slice(0,20)])
 }
 m.push([id,size,container.clientHeight,container.scrollHeight])
 }
 return {out,m,examples}
 })
 if(z.examples.length)fs.writeFileSync('catalog.json',JSON.stringify(z.examples,null,2))
 res[width]=z.m;err.push(...z.out.map(r=>[width,...r]));console.log(width,z.out.length,JSON.stringify(z.out.slice(0,2)))
}
fs.writeFileSync('errors.json',JSON.stringify(err));fs.writeFileSync('geometry.json',JSON.stringify(res))
})
