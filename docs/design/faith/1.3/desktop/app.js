// Navigation and interaction layer for the desktop design review.
const ordering=['CL02','EV','CL','OP','CM','IN','WF','ME','QA','RV','EX','AD','AS','AC','ST']
const groupOf=id=>id.slice(0,2)
const orderOf=b=>ordering.indexOf(b.id==='CL02'?b.id:groupOf(b.id))
const deskList=boards.filter(b=>!b.phones).sort((a,b)=>orderOf(a)-orderOf(b)||a.id.localeCompare(b.id))
const byId=Object.fromEntries(deskList.map((b,i)=>{b.page=i+1;return [b.id,b]}))
const navSets=[
'CL01 Overview|CL03 Timeline|CL04 Care plan|CL06 Orders|CL15 Recertification|EV01 Nursing visit',
'CL08 Documentation|CL09 Chart review|CL10 Amendments|CL16 Wound history',
'CL05 OASIS|CL07 Medications|CL11 Corrections|CL12 Handoff|CL13 Transition',
'CL14 Owen Lewis · Admission|CL17 Joan Lane · Return from hospital',
'OP01 Handoff|OP07 Work queue|OP08 Escalations|OP09 Roster',
'OP02 Intake|OP03 Review|OP04 Registration|OP09 Patients',
'OP05 Schedule|OP06 Routing|OP10 Availability|CM01 Confirmations',
'CM01 Confirmations|CM02 Conversations|CM03 Consent|CM04 Callbacks|CM05 Changes|CM06 Team|CM07 Delivery',
'IN01 Patient twin|IN02 Evidence|IN03 Dependencies|IN04 Gaps|IN05 Discoveries|IN06 Scenarios|IN07 Data access',
'WF01 Library|WF02 Intake|WF03 Editor|WF04 Replay|WF05 Active procedure',
'ME01 Library|ME02 Definition|ME03 My workspace|ME04 Proposals',
'QA01 Programs|QA02 Receipts|QA03 Previews|QA04 Surveys|QA05 Benchmarks',
'QA06 Improvement|QA07 Reports|QA08 Complaints|QA01 Programs',
'RV01 Gaps|RV02 Deadlines|RV03 Authorizations|RV04 Pricing|RV05 Claims|RV06 Appeals',
'RV07 Reconciliation|RV08 Remittances|RV09 Reversals|RV10 Corrections|RV11 Balances|RV12 Aging',
'EX01 Overview|EX02 Referrals|EX03 Capacity|EX04 Workload|EX06 Forecast|EX07 Growth',
'AD01 Organization|AD02 Delegation|AD07 Sources|AD08 Permissions|AD10 Support|AD11 Incidents',
'AD03 Integrations|AD04 Connection|AD05 Identity|AD06 Reconciliation|AD09 Migration',
'AS02 Qualification|AS03 Recovery|AS04 Audit|AS05 Release',
'AC04 My profile|AC06 Agency setup|AD02 Access|AC05 Recovery',
'ST01 Queues|ST02 Search|ST03 Privacy|ST04 Validation|ST05 Release|ST06 Conflicts|ST07 Alerts|ST08 Recovery'
].map(line=>line.split('|').map(v=>[v.slice(0,4),v.slice(5)]))
const getTabs=id=>navSets.find(set=>set.some(([k])=>k===id))||[]
function tabset(id){
 const links=getTabs(id).map(([k,l])=>'<a href="#'+k+'" '+(k===id?'class="on" aria-current="page"':'')+'>'+l+'</a>').join('')
 return links?'<nav class="routeTabs" aria-label="Related views">'+links+'</nav>':''
}
const root=document.getElementById('root')
let currentID=byId[location.hash.slice(1)]?location.hash.slice(1):'CL02'
const largeText=()=>document.documentElement.dataset.type==='large'
const legacyZoom=x=>x.replace(/font-size:\s*([\d.]+)px/gi,(m,n)=>'font-size:'+Math.max(15,+n<=14?+n+3:+n<=18?+n+2:+n)/16+'rem')
function contentFor(b){
 if(custom[b.id])return custom[b.id]()
 const id=b.id,tabs=getTabs(id)
 const results=(b.tools||'').split('|').filter(t=>t&&!tabs.some(a=>a[1].toLowerCase()===t.toLowerCase())).map(t=>btn(safe(t))).join('')
 const title='<div class="screen-title"><div><div class="typehead">'+safe(areaNames[groupOf(id)])+'</div><h1>'+safe(b.title)+'</h1></div><div class="flex">'+results+(b.action?btn(safe(b.action),'primary'):'')+'</div></div>'
 return title+tabset(id)+'<div class="screenHTML flow">'+legacyZoom(b.html)+'</div>'
}
function railFor(b){
 const id=b.id,g=groupOf(id),area=areaNames[g]
 let active=id==='CL02'?'CL02':g==='CL'?'CL01':g==='EV'?'EV01':g==='CM'?'CM02':g==='OP'?(['OP05','OP06','OP10'].includes(id)?'OP05':['OP07','OP08'].includes(id)?'OP07':id==='OP09'?'OP09':'OP01'):g==='AS'?'AS02':g+'01'
 const link=([k,v,n])=>'<a href="#'+k+'" class="navlink" title="'+v+'" aria-label="'+v+'" '+(k===active?'aria-current="page"':'')+'>'+icon(n,23)+'<span>'+v+'</span></a>'
 let group1=[['CL02','My day','home'],['OP05','Schedule','calendar'],['OP09','Patients','users'],['CL01','Patient chart','file'],['EV01','Active visit','activity'],['OP07','Tasks','check'],['CM02','Messages','message']]
 let group2=[['OP01','Handoff','layers'],['ME01','Measures','chart'],['IN01','Intelligence','grid']]
 if(['CL05','CL07','CL11','CL12','CL13','CL08','CL09','CL10','CL16','CL14','CL17'].includes(id)){
  group1[3]=[id,'Patient chart','file'];group1[4]=['EV01','Brooks visit','activity'];active=id
 }
 if(['RV','QA','EX','AS','AD','ME','IN','WF'].includes(g)){
  group1=[['OP01','Handoff','home'],['OP07','Tasks','check'],['CM02','Messages','message'],['EX01','Leadership','chart'],['QA01','Quality','shield'],['RV01','Revenue','money'],['ME01','Measures','activity']]
  group2=[['IN01','Intelligence','grid'],['WF01','Workflows','layers'],['AD01','Settings','settings']]
 }
 if(!group1.concat(group2).some(r=>r[0]===active))group2[2]=[active,area,({RV:'money',QA:'check',AD:'settings',AS:'shield',WF:'layers',EX:'chart',AC:'user'})[g]||'grid']
 return '<aside class="workRail" aria-label="Workspaces"><div class="railTitle">Workspace</div>'+group1.map(link).join('')+'<div class="railTitle divided">Branch</div>'+group2.map(link).join('')+'<div class="bottomNav"><button class="navlink" title="All screens" aria-label="All screens" onclick="directory()">'+icon('menu',22)+'<span>All screens</span></button><button class="navlink" title="Screen guide" aria-label="Screen guide" onclick="guide()">'+icon('file',22)+'<span>Screen guide</span></button><div class="zoneMark" title="Simulated data">'+icon('shield',20)+'<span>Simulated data</span></div></div></aside>'
}
function mastFor(b){
 let clinical=groupOf(b.id)==='EV'||b.id==='CL02',who=persona(b),role=clinical?'Visiting nurse':b.role
 return '<header class="mast"><a href="#CL02" class="wordmark" aria-label="FAITH by Vitalnote AI"><img class="fullBrand" alt="FAITH" src="'+images.Horizontal+'"><img class="symbol" alt="FAITH" src="'+images.Symbol+'"></a><button class="orgswitch" aria-label="North branch" onclick="branchView()">'+icon('layers',23)+'<span>North branch</span>'+icon('down')+'</button><button class="quickFind" onclick="directory()" aria-label="Find screens or workflows">'+icon('search',22)+'<span>Find screens or workflows</span><kbd>⌘ K</kbd></button><div class="mastActions"><button class="iconbox" title="Change text size" aria-label="Larger text" aria-pressed="'+largeText()+'" onclick="toggleText()">Aa</button><button class="iconbox alerts" title="Notifications" aria-label="Notifications" onclick="go(\'ST07\')">'+icon('bell',24)+'</button><button class="people" onclick="profile()" aria-label="Account and display"><div class="avatar">'+who.split(' ').slice(0,2).map(word=>word[0]).join('')+'</div><div><b>'+who+'</b><small>'+safe(role)+'</small></div>'+icon('down',20)+'</button></div></header>'
}
function render(id){
 let b=byId[id];currentID=id
 document.title='FAITH · '+b.title+' · Desktop'
 if(b.full)root.innerHTML='<div class="authPage" id="'+id+'">'+legacyZoom(b.full.replace('<div class=""','<div class="fullInner"'))+'<div class="authBack flex"><button class="btn" onclick="directory()">All screens</button><button class="btn" onclick="guide()">Screen guide</button></div></div>'
 else root.innerHTML='<div class="desk">'+mastFor(b)+railFor(b)+'<main class="viewport" tabindex="-1" aria-label="'+safe(b.title)+'"><div class="stage" id="'+id+'">'+contentFor(b)+'</div></main></div>'
 if(!b.full) {
 const bridge={OP02:['RF01','Review intake'],OP03:['RF01','Ten checks'],CL01:['CN01','Patient needs'],CL04:['CN03','Function vs. plan'],EV01:['CN02','Skilled need'],EV04:['ADP1','Dictate with ADAPT'],EV05:['ADP4','ADAPT review'],EX01:['BD04','Bottlenecks'],EX02:['BD01','Partner profile'],EX07:['BD02','Promise review'],OP01:['BD04','Agency flow'],CL02:['ADP1','ADAPT'],OP09:['CN01','Eleanor’s needs']}[id]||['RF01','New workflows']
 const action=document.createElement('button')
 action.type='button';action.className='btn';action.textContent=bridge[1];action.onclick=()=>parent.postMessage('OPEN:'+bridge[0],'*')
 root.querySelector('.mastActions').prepend(action)
 }
 if(!custom[id]){
 root.querySelectorAll('span.btn').forEach(el=>{const c=document.createElement('button');c.className=el.className+' legacyAction';c.innerHTML=el.innerHTML;c.style.cssText=el.style.cssText;el.replaceWith(c)})
 root.querySelectorAll('.columns').forEach(el=>{
  if(el.firstElementChild?.classList.contains('stat'))el.classList.add('statsline')
  if(el.children.length===2&&el.firstElementChild.classList.contains('flow')&&el.lastElementChild.classList.contains('flow')&&parseFloat(el.style.gridTemplateColumns.split(',')[1])>1.25)el.classList.add('cardpair')
 })
 root.querySelectorAll('table.tbl').forEach(t=>{let s=document.createElement('div');s.className='grid-scroll';t.replaceWith(s);s.append(t)})
 if(id==='OP09')bindRoster()
 if(id==='ME01')bindMeasures()
 }
}
function go(id){
 if(!byId[id])return;closeModal()
 if(location.hash!=='#'+id)history.pushState(null,'','#'+id)
 render(id);window.scrollTo(0,0)
}
function redraw(){const el=root.querySelector('.viewport'),r=root.querySelector('.workRail'),y=el?.scrollTop||0,x=r?.scrollTop||0;render(currentID);if(el)root.querySelector('.viewport').scrollTop=y;if(r)root.querySelector('.workRail').scrollTop=x}
function toggleText(){let set=!largeText();document.documentElement.dataset.type=set?'large':'default';root.querySelector('[aria-label="Larger text"]')?.setAttribute('aria-pressed',set);toast(set?'Larger text on':'Standard text on')}
function itemLink(k,v,n='chevron'){return '<button class="sheetButton" onclick="go(\''+k+'\')">'+icon(n,22)+safe(v)+'</button>'}
function branchView(){modal('North branch','<div class="stack"><p>Home Health · Central time · Sample workspace</p>'+itemLink('OP01','Morning handoff','layers')+itemLink('OP10','Team availability','users')+itemLink('AC03','Choose workspace','grid')+'</div>')}
function profile(){modal('Account and display','<div class="stack"><button class="sheetButton" onclick="toggleText();closeModal()">Aa &nbsp; Use '+(largeText()?'standard':'larger')+' text</button>'+itemLink('AC04','Profile and preferences','user')+itemLink('AC01','Preview sign-in','lock')+'<p class="muted">Offline prototype with invented patient records. Edits reset on reload. No messages, chart changes or payments are sent.</p></div>')}
function directory(measures=false){
 let opts=[...new Set(deskList.map(b=>groupOf(b.id)))].map(k=>'<option value="'+k+'">'+areaNames[k]+'</option>').join('')
 modal(measures?'Measure definitions':'All desktop screens','<div class="router"><div class="flex"><input id="lookup" aria-label="Search" placeholder="'+(measures?'Search 581 proposed measures':'Search by name, role, workflow or screen ID')+'"><select aria-label="Filter by workspace" id="filterby"><option value="">All workspaces</option>'+opts+'</select></div><div class="rtMatches" id="results"></div></div>')
 const input=document.getElementById('lookup'),sel=document.getElementById('filterby'),out=document.getElementById('results')
 if(measures)sel.hidden=true
 function filter(){
 const terms=input.value.toLowerCase().trim().split(/\s+/)
 const matches=(measures?metrics.records:deskList).filter(b=>(!sel.value||sel.value===groupOf(b.id))&&terms.every(q=>[b.id,b.role,b.title,b.name,b.family,b.owner,b.purpose,b.source,b.operand,b.path,areaNames[groupOf(b.id)]].join(' ').toLowerCase().includes(q)))
 out.innerHTML=matches.map(b=>'<button class="shortcut" onclick="'+(measures?'showMeasure':'go')+'(\''+b.id+'\')"><span>'+b.id+'</span><span class="name">'+safe(b.title||b.name)+'</span><span class="muted">'+safe(b.family||areaNames[groupOf(b.id)])+'</span>'+icon('chevron')+'</button>').join('')||'<p style="padding:20px">No matches. Try another name or clear the filter.</p>';out.scrollTop=0
 }
 input.oninput=filter;sel.onchange=filter;input.onkeydown=e=>{if(e.key==='Enter')out.querySelector('button')?.click()};filter();input.focus()
}
function infoCells(rows){return rows.filter(a=>a[1]).map(([t,v])=>'<div class="guidebox"><b class="eyebrow">'+safe(t)+'</b><p>'+safe(v)+'</p></div>').join('')}
function showMeasure(key){
 const m=metrics.records.find(v=>v.id===key)
 modal(m.name,infoCells([['Registry',m.id+' · '+m.family+' · '+m.owner],['Definition',m.op+' · '+m.operand],['Denominator',m.denominator==='-'?'':m.denominator],['Input',m.source],['Action',m.action],['Status',m.status]])+'<button class="btn" onclick="directory(true)">All measures</button>')
}
function guide(action=''){
 const b=byId[currentID]
 let links=String(b.links||'').split(' ').filter(k=>byId[k])
 modal(action||b.id+' · '+b.title,infoCells([[b.role+'   /   '+b.id,b.purpose],['Route',b.path],['Source',b.source],['Expected behavior',b.rule],['Exception',b.edge],['Acceptance test',b.test],['Service area',b.area]])+'<div class="flex" style="flex-wrap:wrap">'+links.map(k=>itemLink(k,byId[k].title)).join('')+'</div><p class="muted small" style="margin-top:18px">'+(custom[currentID]?'This demonstration uses local sample data.':'This screen specifies layout and behavior. Action controls open the design notes or a related view.')+' Only the five visit tabs share a chart draft.</p>')
}
root.addEventListener('click',e=>{
 const a=e.target.closest('a[href^="#"]')
 if(a&&byId[a.hash.slice(1)]&&!e.ctrlKey&&!e.metaKey){e.preventDefault();go(a.hash.slice(1));return}
 const el=e.target.closest('.legacyAction')
 if(!el)return
 let act=el.textContent.trim(),b=byId[currentID]
 if(currentID==='ME01')return directory(true)
 let kick={CL01:'EV01',AC01:'AC02',AC02:'AC03',AC03:'CL02',AC05:'AC01',OP02:'OP03',OP03:'OP04'}
 if(currentID==='OP09'&&act==='Open episode 72')return go('CL01')
 if(currentID==='CL01'&&act==='Open chart')return modal('Eleanor Brooks',infoCells([['Patient record','PT-014 · Episode 72 · North branch'],['Assigned nurse','J. Kim, RN · Visit 1046']])+'<div class="stack">'+itemLink('CL03','Episode timeline')+itemLink('CL04','Active care plan')+itemLink('CL06','Orders and signatures')+itemLink('EV01','Nursing visit')+'</div>')
 if(currentID==='CL01'&&act==='View responsibilities')return go('CL04')
 if((act===b.action||b.full&&el.classList.contains('primary'))&&kick[currentID])return go(kick[currentID])
 const rel=String(b.links||'').split(' ').find(k=>byId[k]&&byId[k].title.toLowerCase()===act.toLowerCase())
 if(rel)return go(rel)
 guide(act)
})
window.addEventListener('popstate',()=>{closeModal();render(byId[location.hash.slice(1)]?location.hash.slice(1):'CL02')})
document.addEventListener('keydown',e=>{
 if(e.target.matches('input,textarea,select,[contenteditable]')||document.querySelector('dialog').open)return
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'||e.key==='/'){e.preventDefault();directory();return}
 if(e.key==='?'||e.key==='F1'){e.preventDefault();guide();return}
 if(e.altKey||e.ctrlKey||e.metaKey||!['ArrowLeft','ArrowRight'].includes(e.key))return
 let k=deskList.indexOf(byId[currentID])+(e.key==='ArrowLeft'?-1:1);if(deskList[k])go(deskList[k].id)
})
render(currentID)
