// One synthetic RN encounter. All edits are isolated to this open document.
;(()=>{
const tabs=[['EV01','grid','Overview'],['EV02','activity','Vital signs'],['EV03','file','Assessment'],['EV04','edit','Visit note'],['EV05','check','Closeout']]
const records=[
['Nursing visit','overview','Check what is documented for this visit, outstanding work and current responsibility.','Continue charting','Assignment v3 · visit 1046 · episode 72 · check-in 11:04 CT','Navigate to the next unfinished section. Show the visit and episode on every tab.','Keep the existing visit and active drafts on tab changes. Limit other records to a verified patient context.','Edit a reading and return here. The affected draft shows unsaved changes without resetting other work.','EV02 EV03 EV04 EV05 CL01','F03 F05 F10 M04 M56 M58'],
['Vital signs','vitals','Review the observation time and enter numerical readings with their original units.','Save readings','Manual readings · observed 11:12 CT · J. Kim, RN','Check the timestamp and sample fields. Save a local draft and preserve each unit.','Flag missing or nonnumeric sample fields. Do not substitute a zero or overwrite another observation.','Remove a systolic value and save. The missing field is identified and all other values remain in the form.','EV01 EV03 EV04','F03 F05 F10 M05 M35 M57'],
['Visit assessment','assessment','Separate what Eleanor reported from observations made during the visit.','Save assessment','Patient report and RN observation · plan v4 · Dec 22 source call','Save report and observation separately. Require an explicit choice for the comparison.','Unknown change remains a valid choice. A new observation calls for a review of the narrative.','Edit the patient’s statement. The observed account and narrative remain unchanged. Flag the note for review.','EV01 EV04 CL04','F05 F10 M05 M57 M61 M66'],
['Skilled nursing narrative','note','Write an encounter note with source observations and outstanding work in view.','Save draft','Visit 1046 · J. Kim · manual observation · assessment draft','Preserve edits in this session. Saving a draft does not sign a note or transmit it.','After a source edit, show the discrepancy and retain the author’s wording pending review.','Save the narrative and change the observed text. Retain the saved note and require a new review.','EV02 EV03 EV05','F03 F05 F10 M35 M57 M67 M68'],
['Review & departure','closeout','Keep time in the home, chart completion and follow-up ownership separate.','Review departure','Arrival 11:04 CT · departure entry · task and draft state','Record a valid exit after explicit confirmation. Keep pending documentation and clinical responsibilities visible.','Block a missing exit or a time preceding arrival or the latest recorded observation.','Recording 11:48 AM gives 44 minutes on site. Signature, chart receipt and outstanding tasks remain open.','EV01 EV04 CL02','F03 F10 M08 M37 M38 M58']
]
const seed={time:'11:12',sys:'122',dia:'76',pulse:'74',spo:'97',temp:'98.4',rr:'16',report:'I made it to the porch with my walker.',observed:'Walked from the chair to the doorway with a walker. Paused once.',change:'Improved',note:'Eleanor reports walking to the porch with her walker. She wants to reach the garden again.\n\nObserved walking from the chair to the doorway with a walker. She paused once.\n\nTherapy timing remains unconfirmed. Follow up with P. Lin, PT.',exit:'11:48'}
const data={...seed},fields={EV02:['time','sys','dia','pulse','spo','temp','rr'],EV03:['report','observed','change'],EV04:['note']}
const saved={...seed,note:null}
let stale=false,departed='',requested=false
const group=(...s)=>'<div class="ev-group">'+s.join('')+'</div>'
const pair=(a,b)=>'<div class="ev-pair">'+a+b+'</div>'
const panel=(t,r,body,foot='',flush=false)=>'<section class="ev-panel"><div class="ev-title"><h2>'+t+'</h2>'+r+'</div>'+(flush?body:'<div class="ev-inner">'+body+'</div>')+(foot?'<div class="ev-actionbar">'+foot+'</div>':'')+'</section>'
const split=(a,b)=>'<div class="ev-split">'+a+b+'</div>'
const ico=(n,tone='')=>'<span class="ev-icon '+tone+'">'+icon(n,23)+'</span>'
const sub=t=>'<span class="ev-sub">'+t+'</span>'
const text=t=>'<div class="ev-txt">'+t+'</div>'
const bold=t=>'<strong>'+t+'</strong>'
const chip=(s,c='cyan')=>'<span class="ev-status '+c+'">'+s+'</span>'
const dim=t=>'<div class="ev-kicker">'+t+'</div>'
const metric=t=>'<div class="ev-metric">'+t+'</div>'
const bit=(a,b)=>'<div class="ev-bit"><span>'+a+'</span>'+bold(b)+'</div>'
const footer=t=>'<div class="ev-footer">'+icon('lock',18)+t+'</div>'
const btn=(label,action,style='')=>'<button type="button" class="ev-button '+style+'" onclick="'+action+'">'+label+'</button>'
const link=(label,id,style='')=>btn(label+' '+icon('arrow',20),"go('"+id+"')",style)
const alertBox=(title,body)=>'<div class="ev-alert"><span class="warn strong">'+title+'</span>'+sub(body)+'</div>'
const source=(title,body)=>'<div class="ev-source">'+dim(title)+text(safe(body))+'</div>'
const error='<div class="ev-error" role="alert"></div>'
const format=t=>{if(!t)return 'Missing time';const [h,m]=t.split(':');return (+h%12||12)+':'+m+(+h<12?' AM':' PM')}
const minutes=t=>Number(t.slice(0,2))*60+Number(t.slice(3,5))
const changed=id=>fields[id].some(k=>data[k]!==saved[k])
const status=id=>changed(id)?(id==='EV04'&&saved.note===null&&data.note===seed.note?'Unsigned draft':'Unsaved edits'):id==='EV04'&&stale?'Review changes':'Draft saved'
const ok=id=>!changed(id)&&!(id==='EV04'&&stale)
const stat=id=>'<span data-ev-state="'+id+'" class="ev-status '+(ok(id)?'mint':id==='EV04'&&stale?'warn':'cyan')+'">'+status(id)+'</span>'
const input=(k,label,unit='',disabled=false)=>'<label class="ev-label">'+label+'<span class="ev-unit"><input '+(disabled?'readonly ':'')+(unit?'type="text" inputmode="decimal" maxlength="8"':'type="time"')+' autocomplete="off" data-ev-key="'+k+'" value="'+safe(data[k])+'" oninput="evUpdate(this)">'+(unit?'<span>'+unit+'</span>':'')+'</span></label>'
const area=(k,label,rows=3)=>'<label class="ev-label">'+label+'<textarea data-ev-key="'+k+'" class="ev-editor '+(k==='note'?'ev-narrative':'')+'" rows="'+rows+'" maxlength="4000" oninput="evUpdate(this)">'+safe(data[k])+'</textarea></label>'
const task=(n,name,desc,state,action,tone='')=>'<button class="ev-row" type="button" onclick="'+action+'">'+ico(n,tone)+'<span>'+bold(name)+sub(desc)+'</span>'+state+icon('chevron',20)+'</button>'
const patient=()=>'<div class="ev-banner"><div class="ev-monogram">EB</div><div class="ev-identity"><h1>Eleanor Brooks</h1>'+sub('PT-014 &nbsp; · &nbsp; Episode 72')+'</div><div class="ev-block">'+bold('Skilled nursing · 1046')+sub('Dec 23 &nbsp; · &nbsp; 11 AM – noon CT')+'</div><div class="ev-block">'+bold('J. Kim, RN')+sub('Arrived at 11:04 AM')+'</div>'+chip(departed?'Departed '+format(departed):'In progress',departed?'cyan':'mint')+'</div>'
const nav=id=>'<nav aria-label="Nursing encounter" class="ev-tabs">'+tabs.map(([to,n,t])=>'<button type="button" '+(id===to?'aria-current="page" ':'')+'onclick="go(\''+to+'\')">'+icon(n,22)+t+'</button>').join('')+'</nav>'
const plan=()=>panel('Patient goal',link('View plan','CL04','plain'), '<div class="ev-voice">“I want to feel comfortable walking out to my garden again.”</div>'+sub('Eleanor · Dec 22 phone call · Plan v4'))
const med=()=>alertBox('Medication review open','The chart and patient report differ. J. Kim retains the review task.')
const user='<div class="ev-user"><span>JK</span><strong>J. Kim, RN</strong></div>'
const save=(label,id)=>btn(icon('check',20)+label,"evSave(this,'"+id+"')",'primary')
const goal='Therapy time unconfirmed. J. Kim owns follow-up until P. Lin accepts.'
function overview(){
 const n=Object.keys(fields).filter(ok).length
 return split(group(
 panel('Visit documentation',chip(n+' of 3 drafts saved',n===3?'mint':'cyan'),
 '<div class="ev-meter" style="margin:20px 20px 8px">'+Object.keys(fields).map(k=>'<i class="'+(ok(k)?'filled':'')+'"></i>').join('')+'</div>'+
 task('activity','Vital signs',format(data.time)+' · Manual readings',stat('EV02'),"go('EV02')")+
 task('file','Assessment','Mobility and patient report',stat('EV03'),"go('EV03')")+
 task('edit','Visit note','Skilled nursing narrative',stat('EV04'),"go('EV04')")+
 task('clock','Visit closeout','Review remaining work',chip(departed?'Departed':'Pending',departed?'mint':'warn'),"go('EV05')",'is-green'),
 link('Patient chart','CL01','plain')+link(departed?'Review visit':'Continue charting',departed?'EV05':Object.keys(fields).find(k=>!ok(k))||'EV05','primary'),true),
 footer('Session drafts stay unsigned. No chart transmission.')),
 group(plan(),panel('Outstanding work',chip('2 open','warn'),med()+source('Therapy · P. Lin, PT',requested?'Request waiting for acceptance. J. Kim still owns follow-up.':goal),dim('Due by 12:30 PM')+link('Review','EV05','plain'))))
}
function vitals(){
 return split(panel('Manual readings',stat('EV02'),
 '<div class="ev-data">'+input('time','Observed at · CT')+'<div>'+dim('Source')+text('Home visit · J. Kim, RN')+'</div></div>'+
 '<div class="ev-data">'+[['sys','Systolic','mmHg'],['dia','Diastolic','mmHg'],['pulse','Pulse','bpm'],['spo','Oxygen saturation','%'],['temp','Temperature','°F'],['rr','Respiratory rate','/ min']].map(a=>input(...a)).join('')+'</div>'+error,
 link('Open assessment','EV03','plain')+save('Save readings','EV02')),
 group(panel('Last saved readings',chip(format(saved.time),'cyan'),
 '<div class="ev-strip"><div>'+dim('Blood pressure')+metric(saved.sys+' / '+saved.dia)+sub('mmHg')+'</div><div>'+dim('Pulse')+metric(saved.pulse)+sub('bpm')+'</div></div>'+bit('SpO₂',saved.spo+'%')+bit('Temperature',saved.temp+' °F')+bit('Respiratory rate',saved.rr+' / min')),
 source('Observation history','Saving updates this session’s sample values. Any change to the readings flags the visit note for review.')))
}
function assessment(){
 return split(panel('Mobility assessment',stat('EV03'),
 dim('Change since prior visit')+'<div class="ev-chips" role="group" aria-label="Change since prior visit">'+['Improved','Same','Declined','Unknown'].map(t=>'<button type="button" aria-pressed="'+(data.change===t)+'" onclick="evChoice(this)">'+t+'</button>').join('')+'</div>'+
 area('report','In Eleanor’s words',2)+area('observed','Clinician observation',3)+error,
 link('Open visit note','EV04','plain')+save('Save assessment','EV03')),
 group(plan(),panel('Review with therapy','',source('P. Lin, PT','Discuss what walking to the garden would look like for Eleanor and how to track that goal.'),dim('Follow-up')+link('View tasks','EV05','plain'))))
}
function narrative(){
 return split(panel('Skilled nursing narrative',stat('EV04'),
 pair(user,dim('Visit 1046 · Dec 23'))+
 (stale||changed('EV02')||changed('EV03')?alertBox('Review the source changes','The narrative retains your wording. Verify it against the latest saved observations.'):'')+
 area('note','Visit note',8)+pair('<span class="ev-sub" data-ev-count>'+data.note.trim().split(/\s+/).filter(Boolean).length+' words</span>',dim('Unsigned · Session only'))+error,
 link('Review & closeout','EV05','plain')+save('Save draft','EV04')),
 group(panel('Source observations',chip('Saved','mint'),source('Patient report','“'+saved.report+'”')+source('Observed by J. Kim',saved.observed)+bit('Blood pressure',saved.sys+'/'+saved.dia+' mmHg'),dim('Visit 1046')+link('Compare','EV03','plain')),
 panel('Still open',link('Follow-up','EV05','plain'),text('Review the medication discrepancy and confirm the separate therapy time.')+dim('Owner · J. Kim'))))
}
function closeout(){
 return split(group(panel('Time in the home',chip(departed?'Departure recorded':'Review before exit',departed?'mint':'cyan'),
 '<div class="ev-close"><div>'+dim('Arrival · CT')+metric('11:04 AM')+'</div>'+input('exit','Departure · CT','',!!departed)+'</div>'+
 '<span data-ev-duration>'+duration()+'</span>'+error,
 dim('Dec 23 · Visit 1046')+(departed?link('My clinical day','CL02','primary'):btn('Review departure','evExit(this)','primary'))),
 panel('Documentation',link('Open note','EV04','plain'),bit('Vital signs',status('EV02'))+bit('Assessment',status('EV03'))+bit('Narrative',status('EV04'))+bit('Chart receipt','Not transmitted'))),
 group(panel('Outstanding work',chip('2 open','warn'),med()+source('Therapy follow-up',requested?'Awaiting acceptance by P. Lin. J. Kim retains ownership.':goal)+bit('Check by','12:30 PM CT')+btn(requested?'View request':'Prepare handoff','evHandoff()')),
 footer('Leaving the home does not sign the note, transmit a record or close outstanding work.')))
}
function duration(){const m=minutes(data.exit)-664;return m>0&&data.exit?bold(m+' minutes on site'):'Check departure time'}
function fail(root,k,text){
 const el=root.querySelector('[data-ev-key="'+k+'"]')
 if(el){el.setAttribute('aria-invalid','true');el.focus()}
 root.querySelector('.ev-error').textContent=text
}
function update(root,k){
 const section=Object.keys(fields).find(id=>fields[id].includes(k))
 if(section)root.querySelectorAll('[data-ev-state="'+section+'"]').forEach(n=>{n.outerHTML=stat(section)})
 const err=root.querySelector('.ev-error');if(err)err.textContent=''
}
window.evUpdate=el=>{
 const k=el.dataset.evKey,root=el.closest('.ev')
 data[k]=el.value
 el.removeAttribute('aria-invalid')
 if(k==='note')root.querySelector('[data-ev-count]').textContent=el.value.trim().split(/\s+/).filter(Boolean).length+' words'
 if(k==='exit')root.querySelector('[data-ev-duration]').innerHTML=duration()
 update(root,k)
}
window.evChoice=el=>{
 data.change=el.textContent
 el.parentElement.querySelectorAll('button').forEach(n=>n.setAttribute('aria-pressed',String(el===n)))
 update(el.closest('.ev'),'change')
}
window.evSave=(el,id)=>{
 const root=el.closest('.ev')
 for(const k of fields[id]){
  if(!data[k].trim())return fail(root,k,'Complete the highlighted field to save this example.')
  if(id==='EV02'&&k!=='time'&&!/^\d+(\.\d+)?$/.test(data[k]))return fail(root,k,'Enter a number using the unit shown.')
 }
 if(id==='EV02'&&(data.time<'11:04'||(departed&&data.time>departed)))return fail(root,'time','Choose a time within this visit.')
 if(id==='EV04'&&(changed('EV02')||changed('EV03')))return fail(root,null,'Save the source edits first, then review the narrative.')
 if(id!=='EV04'&&changed(id))stale=true
 if(id==='EV04')stale=false
 fields[id].forEach(k=>saved[k]=data[k])
 redraw();toast('Saved in this demo session')
}
window.evExit=el=>{
 if(departed)return
 if(!data.exit||minutes(data.exit)<=664||data.exit<saved.time||(data.time&&data.exit<data.time))return fail(el.closest('.ev'),'exit','Choose a time after arrival and no earlier than your last observation.')
 modal('Record departure?',group(text('Eleanor Brooks · Visit 1046')+text('11:04 AM to '+format(data.exit)+' CT · '+duration())+text('The note remains unsigned. J. Kim keeps both outstanding tasks.'),'<div class="ev">'+pair(btn('Cancel','closeModal()'),btn('Record departure','evConfirmExit()','primary'))+'</div>'))
}
window.evConfirmExit=()=>{departed=data.exit;closeModal();redraw();toast('Departure recorded in this session')}
window.evHandoff=()=>modal(requested?'Handoff pending':'Request a handoff?',group(text('P. Lin, PT · Reply requested by 12:30 PM')+text('Confirm the therapy time with Eleanor and review her goal of walking to the garden.')+text('J. Kim remains responsible until P. Lin accepts.'),'<div class="ev">'+pair(btn('Close','closeModal()'),requested?chip('Awaiting acceptance','warn'):btn('Simulate request','evOffer()','primary'))+'</div>'))
window.evOffer=()=>{requested=true;closeModal();redraw();toast('Simulated request · acceptance pending')}
const views=[overview,vitals,assessment,narrative,closeout]
records.forEach(([title,tail,purpose,action,source,rule,edge,test,links,refs],i)=>{
 const id=tabs[i][0]
 add({id,area:'Encounter',title,role:'Visiting nurse',path:'/encounters/:id/'+tail,purpose,action,tools:'',source,rule,edge,test,links,refs})
 custom[id]=()=>'<div class="ev">'+patient()+nav(id)+views[i]()+'</div>'
})
})()
