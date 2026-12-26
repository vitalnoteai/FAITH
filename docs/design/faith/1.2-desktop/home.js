// Desktop shift review. Route examples follow the v1.1 fixture.
// A queued duty is distinct from a booked visit and does not increase the census.
;(()=>{
const day = [
 {who:'Iris Martin',at:'8:00 AM',until:'8:45 AM',task:'RN follow-up',status:'Completed',tone:'mint',lead:'Visit completed',info:'The morning follow-up is complete. No open work for Iris appears on your list.',icon:'check'},
 {who:'Ben Lewis',at:'9:30 AM',until:'10:15 AM',task:'Assessment',status:'Completed',tone:'mint',lead:'Assessment completed',info:'The morning assessment is complete. No open work for Ben appears on your list.',icon:'check'},
 {who:'Eleanor Brooks',at:'11:00 AM',until:'noon',task:'Skilled nursing',status:'In progress',tone:'cyan',lead:'Active visit',info:'Ask Eleanor about walking to her garden. Her 1 PM therapy visit still needs a separate reply.',icon:'calendar'},
 {who:'Owen Grant',at:'1:30 PM',until:'2:15 PM',task:'RN follow-up',status:'Call first',tone:'warn',lead:'Contact before travel',info:'Call through the agency before leaving for this visit. If the call is unanswered, keep the visit open for follow-up.',icon:'phone'},
 {who:'June Hart',at:'3:00 PM',until:'4:00 PM',task:'Recertification',status:'Confirmed',tone:'cyan',lead:'Afternoon visit',info:'Confirm the current plan and visit history in June’s source record before starting the recertification.',icon:'calendar'}
]
const duties = [
 {who:'Eleanor Brooks',task:'Care plan revision',status:'Changed',tone:'cyan',lead:'Walking goal',info:'One change is proposed. Compare it with the active plan and review the goal with Eleanor before responding.',action:'Compare plans',to:'CL04',icon:'activity'},
 {who:'Nora Ellis',task:'Medication list',status:'Changed',tone:'cyan',lead:'Check the active list',info:'The current chart and reported use differ for one item. Compare each source and flag the discrepancy for review.',action:'Compare sources',to:'CL07',icon:'file'},
 {who:'Mara Cole',task:'Dressing change',status:'Conflict',tone:'warn',lead:'Clarify the note',info:'An observation records a declined dressing change. A later copied sentence states that it was completed. Preserve each source.',action:'Review documentation',to:'CL08',icon:'edit'},
 {who:'Owen Grant',task:'Call before travel',status:'Open',tone:'violet',lead:'Contact before travel',info:'Call through the agency before leaving for this visit. If the call is unanswered, keep the visit open for follow-up.',action:'View visit',icon:'phone'}
]
const cases = [
 {who:'Nora Ellis',task:'Verify by phone',at:'8:20 AM',owner:'L. Ortiz',kind:'RN',window:'8:30 – 9:30 AM',lead:'Failed text',info:'The reminder failed at 7:20 AM. L. Ortiz needs to call Nora before D. Wells leaves for the visit.',tone:'warn',icon:'phone',to:'CM07',action:'Check delivery history'},
 {who:'Grace Bell',task:'Reconcile window',at:'8:30 AM',owner:'L. Ortiz',kind:'RN',window:'9:30 – 10:30 AM',lead:'Chart conflict',info:'Grace and K. Rivera agreed on 9:30 AM. The chart still shows 10 AM. Verify the correct time and request fresh agreement.',tone:'red',icon:'alert',to:'CM05',action:'Resolve time conflict'},
 {who:'Ana Rivera',task:'Confirm clinician',at:'8:45 AM',owner:'M. Reed',kind:'OT',window:'10:00 – 11:00 AM',lead:'Pending acceptance',info:'The patient has accepted the window. The covering clinician still needs to accept the current assignment.',tone:'violet',icon:'users',to:'CM01',action:'Review confirmations'},
 {who:'Eleanor Brooks',task:'Check therapy reply',at:'10:00 AM',owner:'L. Ortiz',kind:'PT',window:'1:00 – 2:00 PM',lead:'Awaiting reply',info:'The nursing visit is confirmed. Ask the scheduling proxy about the separate therapy visit and record a distinct reply.',tone:'cyan',icon:'message',to:'CM02',action:'Open conversation'},
 {who:'Sam Watts',task:'Arrange coverage',at:'10:30 AM',owner:'A. Morgan',kind:'RN',window:'2:00 – 3:30 PM',lead:'Backup required',info:'An absence at 8:02 AM left this visit open. Two assignments rely on the same backup nurse.',tone:'warn',icon:'clock',to:'OP06',action:'Compare available staff'}
]

const state={day:2,task:null,case:0,changes:false,early:false}
const button=(text,handler,cls='',attrs='')=>`<button type="button" class="fh-btn ${cls}" onclick="${handler}" ${attrs}>${text}</button>`
const jump=(to,t,i,primary=false)=>button(t+' '+icon(i,20),`go('${to}')`,primary?'fh-prime':'')
const pill=(s,t)=>`<span class="fh-chip" style="--tone:var(--${t})">${s}</span>`
const panel=(title,content,extra='')=>`<section class="fh-panel"><div class="fh-sub"><h2>${title}</h2>${extra}</div>${content}</section>`
function heading(op){
 const title=op?'Morning handoff':'My clinical day'
 const subtitle=op?'8:15 AM CT · 150 active patients':'11:15 AM CT · J. Kim, RN'
 const booked=state.day===2&&state.task===null
 const buttons=op?jump('ME03','Edit view','settings')+jump('OP05','Open schedule','calendar',true):booked?jump('CL01','Patient chart','file')+jump('EV01','Resume visit','arrow',true):jump('EV01','Resume Eleanor’s visit','arrow',true)
 return `<div class="fh-head"><div><h1>${title}</h1><p>Wednesday, Dec 23, 2026 · ${subtitle}</p></div><div class="fh-actions">${buttons}</div></div>`
}
function route(){
 const stops=day.map((v,i)=>`<button type="button" class="fh-stop" style="--tone:var(--${v.tone})" aria-pressed="${state.task===null&&state.day===i}" data-fh="day${i}" onclick="fhSelect('day',${i})">
   <span>${v.at}</span>
   <span class="fh-track"><span>${icon(i<2?'check':i===2?'activity':i===3?'phone':'calendar',18)}</span></span>
   <strong>${v.who}</strong>
   <span>${v.status}</span></button>`).join('')
 return `<section class="fh-route fh-panel"><div class="fh-progress"><h2>Today’s visits</h2><div><b>2</b> of 5 complete</div><div class="fh-bars" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></div></div><div class="fh-stops">${stops}</div></section>`
}
function metrics(){
 const values=[['Staffed visits',42,48,'6 need coverage','cyan','ME02'],['Visit confirmations',3,8,'5 need follow-up','mint','CM01'],['Team handoffs',9,12,'3 awaiting acceptance','warn','OP07']]
 return '<div class="fh-metrics">'+values.map(([t,n,d,note,tone,to])=>`<button class="fh-panel fh-metric" type="button" onclick="go('${to}')" style="--tone:var(--${tone})">
 <span class="fh-meter" aria-hidden="true"><svg viewBox="0 0 100 100"><circle cx="50" cy="50" r="44" fill="none" stroke="#273f53" stroke-width="8"/><circle cx="50" cy="50" r="44" pathLength="100" fill="none" stroke="currentColor" stroke-width="8" stroke-linecap="round" stroke-dasharray="${n/d*100} 100" transform="rotate(-90 50 50)"/></svg><b>${Math.round(n/d*100)}%</b></span>
 <span class="fh-measure"><strong>${t}</strong><span><b>${n}</b> of ${d}</span><span>${note}</span></span>${icon('chevron',22)}</button>`).join('')+'</div>'
}
function filter(op){
 const key=op?'early':'changes',on=state[key]
 return '<div class="fh-toggle" role="group" aria-label="Filter work">'+[op?'All 5':'All 4',op?'By 9 AM · 3':'Changes · 2'].map((t,i)=>button(t,`fhSelect('${key}',${i})`,'',`aria-pressed="${on===!!i}" data-fh="${key}${i}"`)).join('')+'</div>'
}
const symbol=v=>`<span class="fh-symbol" style="--tone:var(--${v.tone})">${icon(v.icon,23)}</span>`
function work(op){
 const prefix=op?'case':'task'
 const rows=(op?cases:duties).map((v,i)=>{
   if((op&&state.early&&i>=3)||(!op&&state.changes&&i>=2))return ''
   const body=op?`<strong>${v.who}</strong><span>${v.task}</span><span>${v.owner}</span><b class="${i===0?'warn':''}">${v.at}</b>`:`${symbol(v)}<span><strong>${v.task}</strong><span class="fh-patient">${v.who}</span></span>${pill(v.status,v.tone)}`
   return `<button type="button" class="fh-row ${op?'fh-case':'fh-duty'}" aria-pressed="${i===state[prefix]}" data-fh="${prefix}${i}" onclick="fhSelect('${prefix}',${i})">${body}${icon('chevron',21)}</button>`
 }).join('')
 const labels=op?'<div class="fh-case fh-labels"><span>Patient</span><span>Next step</span><span>Owner</span><span>Start by</span></div>':''
 const foot=op?'Sorted by action deadline · Central time':'Handoff received from A. Morgan at 8:00 AM'
 return panel(op?'Needs attention':'Assigned work',labels+rows+'<div class="fh-foot">'+icon(op?'clock':'check',19)+foot+'</div>',filter(op))
}
function detail(op){
 const task=!op&&state.task!==null,active=!op&&!task&&state.day===2
 const v=op?cases[state.case]:task?duties[state.task]:day[state.day]
 const title=op?'Next action':task?'Work details':active?'Current visit':'Visit details'
 const sub=op?v.kind+' visit · '+v.window:task?v.task:active?'PT-014 · Episode 72':v.task
 const facts=op?[['Assigned to',v.owner],['Start by',v.at+' CT']]:task?[['Assigned to','J. Kim, RN'],[v.who==='Owen Grant'?'Visit starts':'Record',v.who==='Mara Cole'?'Case 014':v.who==='Nora Ellis'?'PT-029':v.who==='Eleanor Brooks'?'PT-014':'1:30 PM CT']]:[['Visit window',v.at+' – '+v.until],active?['Arrived','11:04 AM CT']:['Clinician','J. Kim, RN']]
 const content=`<div class="fh-info" aria-live="polite">
 <div class="fh-person"><span>${v.who.split(' ').map(n=>n[0]).join('')}</span><div><h3>${v.who}</h3><p>${sub}</p></div></div>
 <dl>${facts.map(([l,r])=>`<div><dt>${l}</dt><dd>${r}</dd></div>`).join('')}</dl>
 <div class="fh-note" style="--tone:var(--${v.tone})"><strong>${icon(v.icon,21)}${op?v.task:active?'Skilled nursing':v.lead}</strong><p>${v.info}</p></div></div>`
 const action=v.to==='CM01' && window.scVisit ? button(v.action+' '+icon('arrow',20),'scVisit(1044,true)','fh-prime') : v.to?jump(v.to,v.action,'arrow',true):task?button('View visit '+icon('arrow'),"fhSelect('day',3)",'fh-prime'):active?jump('CL04','View care plan','arrow'):button('Return to active visit '+icon('arrow'),"fhSelect('day',2)")
 return panel(title,content+'<div class="fh-bottom">'+action+'</div>',pill(op?v.lead:v.status,v.tone))
}
window.fhSelect=(key,i)=>{
 if(key==='day')state.task=null
 if(key==='changes'&&i)state.task=0
 if(key==='early'&&i&&state.case>=3)state.case=0
 state[key]=['changes','early'].includes(key)?!!i:i
 redraw()
 const trigger=document.querySelector(`.stage [data-fh="${key}${i}"]`)
 trigger?.focus({preventScroll:true})
 if(trigger&&['case','task','day'].includes(key)){
   const detailPanel=trigger.closest('.fh-page').querySelector('.fh-grid > :last-child')
   if(detailPanel.getBoundingClientRect().top>=innerHeight-60)detailPanel.scrollIntoView({block:'nearest'})
 }
}
const render=op=>`<div class="fh-page ${op?'fh-manager':'fh-clinical'}">${heading(op)}${op?metrics():route()}<div class="fh-grid">${work(op)}${detail(op)}</div></div>`
custom.CL02=()=>render(false)
custom.OP01=()=>render(true)
Object.assign(boards.find(b=>b.id==='CL02'),{action:'Resume visit',tools:'Patient chart|Changes',links:'EV01 CL01 CL04 CL07 CL08',rule:'Keep booked visits separate from assigned work. Resume and chart actions stay bound to the active encounter. Filtering changes leaves the booked route intact.',test:'Select Owen Grant, then Changes. Two duties remain and five visits stay in order. Resume visit still opens encounter 1046.'})
Object.assign(boards.find(b=>b.id==='OP01'),{action:'Open schedule',tools:'Edit view|By 9 AM',links:'OP05 ME03 ME02 CM01 OP07 CM07 CM05 CM02 OP06',test:'Select Sam Watts, then filter to starts by 9 AM. Three actions remain. Nora Ellis is selected and coverage stays at 42 of 48.'})
})();
