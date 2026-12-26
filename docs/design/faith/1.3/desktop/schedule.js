;(()=>{
// North branch, Dec 23. Patient, clinician and chart states belong to one visit.
const slots = [
  [1041,'Nora Ellis','RN','08:30–09:30','D. Wells',1,'Text failed','Call now','07:20','L. Ortiz · 08:20','The agency text failed. Confirm the number before retrying. A fallback call is assigned.'],
  [1042,'Liam Ford','PT','09:00–10:00','P. Lin',1,'Change','Offer time','07:53','M. Reed · 08:25','Liam requested a later visit. Check travel and availability, then offer a revised time.'],
  [1043,'Grace Bell','RN','09:30–10:30','K. Rivera',3,'Agreed','Reconcile','07:20','L. Ortiz · 08:30','The chart now says 10:00–11:00. Keep the earlier replies separate from the new revision.'],
  [1044,'Ana Rivera','OT','10:00–11:00','C. Hall',2,'Agreed','Get reply','07:45','M. Reed · 08:45','The patient agreed to this window. The therapist has not accepted the assignment.'],
  [1045,'Eleanor Brooks','PT','13:00–14:00','P. Lin',1,'No reply','Call by 10','07:28','L. Ortiz · 10:00','The nursing confirmation covers a different visit. A separate reply is needed for therapy.'],
  [1046,'Eleanor Brooks','RN','11:00–12:00','J. Kim',4,'Mia B.','Confirmed','07:53','Matched at 07:54','Mia has scheduling permission. Therapy visit 1045 still needs a reply by 10:00.'],
  [1047,'Leo West','OT','12:00–13:00','C. Hall',4,'Agreed','Confirmed','07:50','Matched at 07:54','The patient confirmed by phone. Arrival and service delivery remain separate checks.'],
  [1048,'Ava Green','RN','13:00–14:00','S. Park',4,'Agreed','Confirmed','07:50','Matched at 07:54','The patient accepted in a signed-in session. No visit activity has been recorded yet.']
].map(([id,name,role,time,staff,status,response,step,when,owner,why])=>({id,name,role,time,staff,status,response,step,when,owner,why}))
const stateLabels=['All visits','Patient reply','Clinician','Conflict','Confirmed']
const stateTone=['cyan','warn','violet','red','mint']
const roleLabel={RN:'Skilled nursing',PT:'Physical therapy',OT:'Occupational therapy'}
const getVisit=id=>slots.find(v=>v.id===id)
const periods={
  drive:['Driving time','car','muted','Travel estimate between assignments. Check the route before moving either visit.'],
  break:['Meal break','cup','muted','Rest period protected in the roster. Keep this time free of assignments.'],
  notes:['Chart review','file','muted','Reserved for review and documentation. This is not a patient visit.'],
  work:['Scheduled work','calendar','cyan','Scheduled team time. No patient confirmation is required.'],
  offer:['Proposed coverage','clock','violet','Two visits depend on J. Kim at 14:00. Compare alternatives before sending either offer.']
}
const glyph=n=>n==='car'||n==='cup'?'<svg width="21" height="21" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round" stroke-linecap="round"><path d="'+(n==='car'?'M3 11l3-7h12l3 7v8H3Zm0 0h18M6 15h2m8 0h2M5 19v2m14-2v2':'M3 8h14v6q0 5-5 5H8q-5 0-5-5ZM17 9h2a3 3 0 0 1 0 6h-2M7 3v2m6-2v2M3 22h15')+'"/></svg>':icon(n,21)
const agenda=[
  ['J. Kim','RN',[[30,60,'work','Rounds'],[90,45,'drive'],[180,60,1046],[240,60,'notes'],[300,45,'break'],[360,90,'offer','Sam Watts']]],
  ['K. Rivera','RN',[[90,60,1043],[150,45,'drive'],[195,60,'work','J. Wade'],[255,45,'break'],[300,150,'work','Clinic']]],
  ['P. Lin','PT',[[60,60,1042],[120,45,'drive'],[180,60,'work','Review'],[240,45,'break'],[300,60,1045],[360,45,'drive'],[405,60,'notes']]],
  ['D. Wells','RN',[[30,60,1041],[90,60,'work','Call'],[210,75,'work','R. Wells'],[285,45,'break'],[360,120,'work','Training']]],
  ['C. Hall','OT',[[120,60,1044],[180,45,'drive'],[240,60,1047],[300,60,'notes'],[360,45,'break']]],
  ['S. Park','RN',[[60,90,'work','Clinic'],[165,60,'notes'],[240,60,'break'],[300,60,1048],[360,45,'drive'],[405,90,'work','Rounds']]]
]
const hm=t=>String(Math.floor(t/60)+8).padStart(2,'0')+':'+String(t%60).padStart(2,'0')
const plan=agenda.flatMap(([staff,role,times],i)=>times.map(([start,duration,kind,label],j)=>{
  const visit=getVisit(kind), per=periods[kind], title=visit?.name||label||per[0],
    time=hm(start)+'–'+hm(start+duration),
    tone=visit?stateTone[visit.status]:(label==='R. Wells'?'mint':per[2]),
    status=visit?stateLabels[visit.status]:(label==='R. Wells'?'Confirmed':per[0])
  return {key:i*10+j,staff,role,start,duration,kind,visit,title,time,tone,status}
}))
let picked=plan.find(e=>e.kind==='offer'),discipline='', person='', queue=0, active=getVisit(1046)
const filtered=()=>plan.filter(e=>(!discipline||e.role===discipline)&&(!person||e.staff===person))
const current=()=>slots.filter(s=>!queue||queue===s.status)
const group=(label,names,counts,chosen,fn)=>`<div class="sc-tabs" role="group" aria-label="${label}">${names.map((n,i)=>`<button aria-pressed="${i===chosen}" onclick="${fn}(${i})">${n}<span>${counts[i]}</span></button>`).join('')}</div>`
const action=(text,fn,ico='arrow',primary=false)=>`<button class="btn ${primary?'primary':''}" onclick="${fn}">${text}${icon(ico,20)}</button>`
const heading=(title,link)=>`<header class="sc-title"><div><h1>${title}</h1><p>Wednesday, December 23, 2026 <span>·</span> 08:15 CT</p></div>${link}</header>`
const selectAgain=selector=>{redraw();document.querySelector('.sc-root '+selector)?.focus({preventScroll:true})}
window.scDiscipline=i=>{
  discipline=['','RN','PT','OT'][i];person=''
  if(!filtered().includes(picked))picked=filtered().find(e=>e.visit)||filtered()[0]
  selectAgain('.sc-tabs button[aria-pressed=true]')
}
window.scPerson=i=>{
  person=agenda[i]?.[0]||''
  if(!filtered().includes(picked))picked=filtered().find(e=>e.visit)||filtered()[0]
  selectAgain('.sc-filter select')
}
window.scPick=k=>{picked=plan.find(e=>e.key===k);selectAgain('.sc-slot[aria-pressed=true]')}
window.scQueue=k=>{queue=k;if(!current().includes(active))active=current()[0];selectAgain('.sc-tabs button[aria-pressed=true]')}
window.scVisit=(id,link=false)=>{active=getVisit(id);if(link){queue=0;go('CM01')}else{if(!current().includes(active))queue=0;selectAgain('.sc-entry[aria-pressed=true]')}}
window.scAgenda=()=>{picked=plan.find(e=>e.visit===active);discipline='';person='';go('OP05')}
const drawSlot=e=>{
  const {visit:v,kind:k,key,time,title,tone,status}=e
  const short=v?v.name.split(' ')[0]:title
  let label=v?short+' '+title.split(' ')[1][0]+'.':k==='notes'?'Notes':title
  if(k==='drive'||k==='break')label=glyph(periods[k][1])
  else if(v)label=`<span class="sc-long">${label}</span><span class="sc-short">${short}</span>`
  const desc=`${e.staff} · ${title} · ${time} CT · ${status}`
  return `<button class="sc-slot ${tone} sc-${k}" title="${desc}" aria-label="${desc}" aria-pressed="${e===picked}" onclick="scPick(${key})" style="left:calc(${e.start/5.4}% + 3px);width:calc(${e.duration/5.4}% - 6px)">${label}</button>`
}
const roster=staff=>{
  let roll=filtered().filter(e=>e.staff===staff)
  if(!roll.length)return ''
  const face=staff.split(' ').map(p=>p[0]).join('')
  return `<div class="sc-line">
    <div class="sc-person"><span>${face}</span><div><strong>${staff}</strong><small>${roll[0].role}</small></div></div>
    <div class="sc-track">${roll.map(drawSlot).join('')}</div></div>`
}
const details=()=>{
  const {visit:v,kind:k,title,time,duration,staff,role,tone,status}=picked, sam=k==='offer'
  const description=v?v.why:periods[k][3]
  const caption=v?v.owner:sam?'A. Morgan · Start by 10:30':'North branch'
  const next=v?action('Review confirmation',`scVisit(${v.id},true)`,'arrow',true):sam?action('Compare staff',"go('OP06')",'arrow',true):''
  return `<section class="sc-card sc-details" aria-live="polite">
    <div><div class="sc-pair"><h2>${title}</h2>${tag(sam?'Proposed':status,tone==='muted'?'mute':tone)}</div>
    <p>${time} CT · ${duration} min · ${role}${v?' · #'+v.id:''}</p>
    <p>${sam?'Backup only · ':''}${staff}${sam?' · 24 min drive':''}</p></div>
    <div><b class="${sam?'warn':''}">${sam?'Coverage needed':caption}</b><p>${description}</p></div>
    <div class="sc-next">${sam?'<span>'+caption+'</span>':''}${next}</div>
  </section>`
}
custom.OP05=()=>`<div class="sc-root">
  ${heading('Visit schedule',action('Visit confirmations',picked.visit?'scVisit('+picked.visit.id+',true)':"go('CM01')",'arrow'))}
  <div class="sc-toolbar">
    ${group('Discipline',['All staff','Nursing','PT','OT'],['','RN','PT','OT'].map(role=>agenda.filter(a=>!role||role===a[1]).length),['','RN','PT','OT'].indexOf(discipline),'scDiscipline')}
    <label class="sc-filter">${icon('user',21)}<select aria-label="Filter by clinician" onchange="scPerson(this.value)"><option value="-1">All clinicians</option>${agenda.map(([name,role],i)=>!discipline||role===discipline?`<option value="${i}" ${person===name?'selected':''}>${name}, ${role}</option>`:'').join('')}</select>${icon('down',19)}</label></div>
  <div class="sc-card">
    <div class="sc-overflow">
      <div class="sc-calendar">
       <div class="sc-line"><div class="sc-col">Clinician</div>
       <div class="sc-ticks">${Array.from({length:9},(_,i)=>'<span>'+hm(i*60)+'</span>').join('')}<span>17:00</span></div></div>
       ${agenda.map(a=>roster(a[0])).join('')}
      </div>
    </div>
    <div class="sc-legend">${[['mint','Confirmed'],['cyan','Planned'],['warn','Follow-up'],['red','Conflict'],['violet','Pending']].map(([c,l])=>'<span><i class="'+c+'"></i>'+l+'</span>').join('')}
    <span>${glyph('car')} Travel</span><span>${glyph('cup')} Break</span>${tag('Now 08:15','cyan')}</div>
  </div>
  ${details()}
</div>`
const records=v=>{
  if(v.id===1046)return [
    ['07:46','Chart updated','11:00–12:00 replaces the 09:00 slot.','cyan'],
    ['07:49','Nurse accepted','J. Kim accepted version 3.','cyan'],
    ['07:53','Mia Brooks confirmed','Signed in · Daughter · Scheduling only','cyan'],
    ['07:54','All three agree','Same visit, clinician and time on v3.','mint']]
  if(v.id===1043)return [
    ['07:20','Grace confirmed by phone','09:30–10:30 · Version 3','cyan'],
    ['07:22','K. Rivera accepted','09:30–10:30 · Version 3','cyan'],
    ['08:02','Chart time changed','10:00–11:00 · Version 4','red'],
    ['Open','New replies required','Earlier replies apply only to v3.','red']]
  return [
    ['Chart','Scheduled window',v.time+' · North branch','cyan'],
    ['Staff',v.staff+', '+v.role,v.status===2?'Awaiting acceptance.':'Accepted this window.',v.status===2?'violet':'cyan'],
    [v.when,v.response==='Agreed'?'Patient agreed':v.response,v.status===1?['Delivery failed · Call assigned.','Later visit requested.','','','Therapy request still open.'][v.id-1041]:'Accepted this window.',v.status===1?'warn':'cyan'],
    [v.status===4?'07:54':'Open',v.status===4?'All three agree':v.step,v.status===4?'Same visit, clinician and time.':v.owner,stateTone[v.status]]]
}
const receipt=v=>{
  const [link,fn]=({
    1046:['Review therapy visit','scVisit(1045)'],
    1045:['Open conversation',"go('CM02')"],
    1043:['Review conflict',"go('CM05')"],
    1041:['Check delivery',"go('CM07')"]
  })[v.id]||['See on schedule','scAgenda()']
  return `<section aria-live="polite" class="sc-card sc-receipt">
    <div class="sc-pair"><b class="muted">Visit ${v.id}${v.id===1046?' · v3':v.id===1043?' · v4':''}</b>${tag(stateLabels[v.status],stateTone[v.status])}</div>
    <h2>${v.name}</h2><p>${roleLabel[v.role]} · ${v.staff}, ${v.role}</p>
    <div class="sc-window">${icon('calendar',22)} ${v.time} CT <span>·</span> Dec 23</div>
    <div class="sc-events">${records(v).map(([when,label,sub,color])=>`<div class="sc-event ${color}"><time>${when}</time><i></i><div><b>${label}</b><p>${sub}</p></div></div>`).join('')}</div>
    <div class="sc-note">${v.why}</div>
    <div class="sc-pair">${action(link,fn,'arrow',true)}${v.id===1046?action('Mia’s reply',"go('CM02')",'message'):''}</div>
  </section>`
}
const visitRow=v=>`<button class="sc-layout sc-entry" aria-pressed="${v===active}" onclick="scVisit(${v.id})">
  <span><strong>${v.name}</strong><small>${v.role} · ${v.id}</small></span>
  <span>${v.time}<small>${v.staff}${v.status===2?' · Pending':''}</small></span>
  <span class="sc-response ${v.status===1?'warn':''}">${v.response}</span>
  <span class="sc-match ${v.status===3?'red':'muted'}">${v.status===3?'Conflict':'Match'}</span>
  <span class="${stateTone[v.status]}"><strong>${v.step}</strong></span>${icon('chevron',19)}</button>`
custom.CM01=()=>`<div class="sc-root">
  ${heading('Visit confirmations',action('View schedule','scAgenda()','calendar'))}
  ${group('Confirmation status',['All visits','Patient follow-up','Clinician pending','Chart conflict','Confirmed'],stateLabels.map((_,i)=>slots.filter(v=>!i||v.status===i).length),queue,'scQueue')}
  <div class="sc-confirm">
    <div class="sc-card sc-queue">
      <div class="sc-layout sc-labels" aria-hidden="true"><span>Patient</span><span>Window · CT</span><span class="sc-response">Reply</span><span class="sc-match">Chart</span><span>Next step</span></div>
      ${current().map(visitRow).join('')}
      <div class="sc-footer"><span>${current().length} of 8 visits</span><span>${icon('refresh',18)} Chart sync 08:02 CT</span></div>
    </div>${receipt(active)}
  </div>
  <p class="sc-caution">${icon('shield',20)} Confirmation applies to the visit window only. Arrival, care delivered and chart completion are tracked separately.</p>
</div>`
Object.assign(boards.find(b=>b.id==='OP05'),{
  action:'Compare staff',tools:'Visit confirmations|All clinicians',
  source:'North branch roster at 08:15 CT · 6 clinicians · Travel, breaks and open assignments',
  test:'Select PT, then Eleanor. Review confirmation opens visit 1045. Return to nursing and compare staff for Sam. No offer has been sent.'})
Object.assign(boards.find(b=>b.id==='CM01'),{
  action:'Review therapy visit',tools:'View schedule|Mia’s reply',links:'CM02 CM05 CM07 OP05',
  test:'Review therapy from visit 1046. Visit 1045 remains open. The confirmed filter shows three visits, including only Eleanor’s nursing visit.'})
})()
