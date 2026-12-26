const staffMenu=[['RF01','Referral review','clipboard'],['CN01','Patient needs','heart'],['ADP1','ADAPT','mic'],['BD01','Partners','building'],['BD04','Agency flow','chart']]
const patMenu=[['PF01','Visits','calendar'],['PF03','Messages','message'],['PF04','Care plan','heart'],['PF05','Requests','clipboard'],['PF06','Costs and help','file'],['PF07','Sharing','users']]
let current=Object.keys(pages)[0],focusGroup=''
const firstId=audience==='staff'?'RF01':'PF01'
const printable=()=>document.body.classList.contains('exports')
const selectedKey=k=>k.startsWith('BD')?(Number(k.slice(2))>3?'BD04':'BD01'):k.startsWith('PF')?k:k.startsWith('ADP')?'ADP1':k.startsWith('RF')?'RF01':'CN01'
function headerFor(b){
 const id=b.id,staff=audience==='staff',outside=id==='PF08',proxy=id==='PF02'
 let who=staff?(id.startsWith('ADP')?'J. Kim, RN':id.startsWith('CN')?'A. Morgan':id.startsWith('RF')?'R. Jones':selectedKey(id)==='BD04'?'L. Clark':'M. Chen'):(proxy?'Mia Brooks':'Eleanor Brooks')
 const face=who.split(' ').slice(0,2).map(n=>n[0]).join('')
 let m=staff?staffMenu:outside?[]:proxy?[['PF02','Visits','calendar']]:patMenu
 function nav(k,label,i){return '<button class="navBtn" title="'+safe(label)+'" aria-label="'+safe(label)+'" onclick="go(\''+k+'\')" '+(k===selectedKey(id)?'aria-current="page"':'')+'>'+icon(i,23)+'<span>'+label+'</span></button>'}
 const topButton='<button class="sq" title="Screen guide" aria-label="Screen guide" onclick="guide()">'+icon('file',23)+'</button>'
 const switcher='<button class="sq mobileNav" aria-label="Design index" onclick="directory()">'+icon('menu',25)+'</button>'
 return '<header class="topline"><button class="logoBtn" aria-label="FAITH" onclick="go(\''+(outside||proxy?id:firstId)+'\')"><picture><source media="(min-width:931px) and (max-width:1220px)" srcset="'+mark+'"><img src="'+brand+'" alt="FAITH"></picture></button><strong class="org">'+(staff?'North branch':'North Home Health')+'</strong><button class="hFind" onclick="directory()">'+icon('search')+'Design index<span>Ctrl K</span></button><button aria-pressed="'+(document.documentElement.dataset.size==='large')+'" class="sq sizeSwitch" title="Change text size" aria-label="Larger type" onclick="toggleSize()">Aa</button>'+topButton+switcher+(outside?'':'<div class="ident"><div class="face">'+face+'</div>'+detail(who,staff?b.role:proxy?'Scheduling only':'My account')+'</div>')+'</header>'+
  '<aside class="workNav">'+(m.length?'<div class="navHdr">'+(staff?'Workspaces':'My care')+'</div>'+m.map(a=>nav(...a)).join(''):'')+
  (staff?'<div class="sep"></div><div class="navHdr">Full views</div>'+nav('DESK','Desktop','grid')+nav('FIELD','Clinician app','activity'):'')+
  '<div class="navEnd"><button class="navBtn" aria-label="Design index" title="Design index" onclick="directory()">'+icon('menu',22)+'<span>Design index</span></button><button class="navBtn" aria-label="View design notes" title="Screen guide" onclick="guide()">'+icon('file',22)+'<span>Screen guide</span></button><div class="navFlag">'+icon('shield',20)+'<span>Sample data</span></div></div></aside>'
}
function layout(id){
 const b=pages[id];current=id
 return headerFor(b)+'<main class="workArea" aria-label="'+safe(b.title)+'" data-page="'+id+'">'+b.render()+'</main>'
}
function draw(id){
 if(archives[id]){
 current=id;el('mainFrame').hidden=true;el('mainFrame').style.display='none'
 const frame=el('archive');frame.srcdoc=new TextDecoder().decode(Uint8Array.from(atob(archives[id]),x=>x.charCodeAt(0)));frame.hidden=false
 document.title='FAITH · '+(id==='DESK'?'Agency desktop':'Clinician app');return}
 if(!pages[id])id=pages[firstId]?firstId:Object.keys(pages)[0]
 el('archive').hidden=true;el('archive').removeAttribute('srcdoc')
 el('mainFrame').hidden=false;el('mainFrame').style.display=''
 el('mainFrame').innerHTML=layout(id);document.title='FAITH · '+pages[id].title
}
function go(k){if(!pages[k]&&!archives[k])return;closeModal();if(location.hash!=='#'+k)history.pushState(null,'','#'+k);draw(k);scrollTo(0,0)}
function refresh(){let y=scrollY;draw(current);scrollTo(0,y)}
function directory(){
 let all=Object.values(pages).concat(Object.keys(archives).map(k=>({id:k,title:k==='DESK'?'Agency desktop · 110 views':'Clinician app · 35 views',group:'Existing designs'})))
 modal('Design index','<div class="stack"><input id="lookup" placeholder="Find a screen or workflow" aria-label="Search designs" type="search"><div id="choices"></div></div>')
 let input=el('lookup')
 function filter(){
 let out='',group=''
 for(let b of all.filter(b=>[b.title,b.id,b.group,b.role].join(' ').toLowerCase().includes(input.value.trim().toLowerCase()))){
 if(b.group!==group)out+='<h3 class="cyan" style="margin-block:20px 8px">'+safe(group=b.group)+'</h3>'
 out+='<button class="pickLine" onclick="go(\''+b.id+'\')"><span class="muted">'+b.id+'</span>'+safe(b.title)+icon('chevron')+'</button>'}
 el('choices').innerHTML=out||'No matching screens.'
 }
 input.oninput=filter;input.onkeydown=e=>{if(e.key==='Enter')el('choices').querySelector('button')?.click()};filter();input.focus()
}
function guide(){
 const b=pages[current]
 modal(b.id+' · '+b.title,'<div class="stack">'+[['Workspace',b.group+' · '+b.role],['Source',b.source],['Interaction',b.rule],['Exception',b.edge],['Acceptance example',b.test]].map(([t,s])=>'<div><h3 class="cyan">'+t+'</h3><p style="margin-top:5px">'+safe(s)+'</p></div>').join('')+note('Design review','All examples use fictional data. Actions stay in this session. Reload to reset.','violet')+'</div>')
}
window.addEventListener('popstate',()=>{closeModal();draw(location.hash.slice(1));scrollTo(0,0)})
window.addEventListener('message',e=>{if(e.source===el('archive').contentWindow&&typeof e.data==='string'&&e.data.startsWith('OPEN:')&&pages[e.data.slice(5)])go(e.data.slice(5))})
document.addEventListener('keydown',e=>{if(el('modal').open||e.target.matches('input,textarea,select,summary,[contenteditable]'))return;if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'||e.key==='/'){e.preventDefault();directory()}if(e.key==='?')guide()})
draw(location.hash.slice(1))

