;(()=>{
const section=(area,prefix)=>(n,title,role,path,purpose,action,tools,body,source,rule,edge,test,links,refs)=>add({id:prefix+String(n).padStart(2,'0'),area,title,role,path,purpose,action,tools,...(Array.isArray(body)?{phones:body}:{html:body}),source,rule,edge,test,links,refs})
const cl=section('Clinical','CL'),fd=section('Field','FD'),pt=section('Patient','PT')
const bar=(l,r,st='')=>'<div style="display:flex;justify-content:space-between;align-items:center;gap:12px;'+st+'">'+l+r+'</div>'
const muted=t=>'<div class="muted small">'+t+'</div>', txt=(t,cl='')=>'<div class="'+cl+'">'+t+'</div>', h=t=>'<div class="big" style="letter-spacing:-.6px;line-height:1.25">'+t+'</div>'
const box=(body,tone='')=>'<div style="background:'+(tone?'color-mix(in srgb,var(--'+tone+') 8%,var(--well))':'var(--well)')+';border:1px solid '+(tone?'color-mix(in srgb,var(--'+tone+') 45%,var(--line))':'var(--line)')+';padding:14px 16px;border-radius:11px">'+body+'</div>'
const time=(t,head,detail,tone='cyan')=>'<div style="display:grid;grid-template-columns:65px 10px 1fr;gap:12px;min-height:64px"><span class="mono small muted" style="padding-top:2px">'+t+'</span><div style="height:100%;width:10px;background:linear-gradient(90deg,transparent 4px,var(--line) 4px 6px,transparent 6px);margin:6px 0 0"><div style="width:9px;height:9px;background:var(--'+tone+');border-radius:50%;margin-left:.5px"></div></div><div><b>'+head+'</b>'+muted(detail)+'</div></div>'
const label=t=>'<div class="small muted" style="font-weight:700;letter-spacing:1.2px;text-transform:uppercase">'+t+'</div>'
const path=(labels,current)=>'<div style="display:flex;gap:5px">'+labels.map((a,i)=>'<div style="flex:1;border-top:4px solid var(--'+(i<current?'mint':i===current?'cyan':'line')+');padding-top:9px;font-size:13px;color:var(--'+(i===current?'cyan':i<current?'mint':'muted')+')">'+a+'</div>').join('')+'</div>'
const line=(l,t,c='')=>row(l,txt(t,c)), steps=(a)=>a.map(([l,t,c])=>line(l,t,c)).join('')
const call=(l,b,t='')=>box('<div style="font-weight:700;margin-bottom:6px">'+l+'</div>'+b,t)
const cmp=(a,b)=>grid(2,a,b)
const ri='Field clinician', rn='Visiting nurse',cm='Care manager', ps='Patient'
const tap=(t,main=true)=>'<div style="border-radius:10px;padding:12px 10px;min-height:46px;background:'+(main?'linear-gradient(109deg,#55eafd,#9affc1);color:#042230':'#122c40;color:#f3faff;border:1px solid #39586d')+';font-size:15px;text-align:center;font-weight:700">'+t+'</div>'
const phone=(n,t,cap,name,inner,foot='',minor='')=>[n+'   /   '+t,label(cap)+h(name)+inner+(foot?'<div style="margin-top:auto">'+tap(foot)+(minor?'<div style="padding-top:9px">'+tap(minor,false)+'</div>':'')+'</div>':'')]
const tile=(ic,a,b,c='cyan')=>bar('<div class="flex"><span class="'+c+'">'+icon(ic,21)+'</span>'+sub(a,b)+'</div>',icon('chevron',17),'min-height:60px;padding:9px 12px;border-radius:10px;border:1px solid #294258;background:#102438')
const slot=(t,a,b,c='cyan')=>'<div style="padding:14px 16px;border-radius:10px;border-left:4px solid var(--'+c+');background:#11293c">'+txt(t,c+' strong')+'<div style="margin-top:6px">'+sub(a,b)+'</div></div>'
const words=t=>'<div style="font-size:16px;line-height:1.45">'+t+'</div>'
const circle=(ic,c='mint')=>'<div class="'+c+'" style="width:66px;height:66px;display:grid;place-items:center;border-radius:50%;background:color-mix(in srgb,currentColor 10%,transparent)">'+icon(ic,32)+'</div>'
const check=(l,s='On',c='mint')=>row(l,tag(s,c))
const context=(name,ref,detail,state,c='cyan')=>bar('<div class="flex">'+icon('user',22)+sub(name,ref)+'</div>','<div class="flex">'+muted(detail)+tag(state,c)+'</div>','min-height:77px;padding:12px 20px;background:linear-gradient(95deg,#123246,#0c1e2c);border-radius:13px;border:1px solid #2b5063')
cl(14,'Admission assessment',rn,'/admissions/:referralId/assessment','Validate the initial home assessment against the referral before starting the admission review.','Review assessment','Save draft|Source packet',
context('Owen Lewis','RF-0321   ·   Referral v2   ·   North branch','Dec 24   ·   09:20 CT','Initial visit in progress')+
cols(1.65,1,
panel('First visit  /  clinical findings',stack(path(['Identity','History','Assessment','Plan','Disposition'],2),
cmp(field('Assessment time','Dec 24  ·  09:20 CT'),field('Visiting clinician','J. Kim, RN')),
field('Patient’s priority','“I want to get around my home on my own.”'),
cmp(field('Observed mobility','Uses a walker indoors'),field('Evidence source','Direct observation')),
field('Help available at home','Patient reports evening support. Hours unconfirmed.'),
call('Open assessment item','Reconcile the hospital list with the patient’s current medication record.','warn')),
tag('Draft · v1','violet')),
panel('Referral to admission',time('Dec 23','Referral accepted','Capacity confirmed after intake review.','mint')+time('08:50','Identity verified','Confirmed with the patient at home.','mint')+time('09:20','Initial assessment','J. Kim is recording current findings.')+steps([['Order packet','Matched','mint'],['Contact preference','Private call'],['Medication review','Open','warn'],['Admission decision','Pending']]),'RF-0321')+
note('Admission needs a separate decision','Confirm the assessment, patient choice and applicable requirements before recording a start of care.')),
'Referral v2 · Orders · Initial visit · Direct observations · Patient account','Review opens unresolved assessment items and their source versions. Only a verified disposition records admission.','If a corrected referral changes the order, keep current observations and reopen the affected checks.','Save a partial assessment and reload. Restore clinician entries without creating an admission or final start date.','OP03 OP04 CL05 CL07','F03 F04 F05 F10 M04 M05 M06 M57')
const visitGrid=(name,rows,c)=>bar('<b style="min-width:96px">'+name+'</b>',rows.map(([t,a])=>'<div style="width:21%;padding:12px 5px;text-align:center;border-radius:8px;background:#102e40"><div class="small muted">'+t+'</div><div class="'+c+' big">'+a+'</div></div>').join(''))
cl(15,'Frequency and recertification',cm,'/patients/:patientId/plan/:planId/renewal','Compare ordered frequency, visits performed and the next proposed plan before renewal.','Prepare review packet','Prior periods|View orders',
context('Eleanor Brooks','PT-014   ·   Episode 72   ·   Plan v4','Review as of Dec 23','Renewal pending','warn')+
cols(1.66,1,
panel('Nursing visits by week',stack(
label('Weeks beginning   ·   Visit counts'),
visitGrid('Ordered',[['Nov 30',2],['Dec 7',2],['Dec 14',2],['Dec 21',2]],'cyan'),
visitGrid('Performed',[['Nov 30',2],['Dec 7',2],['Dec 14',1],['Dec 21',1]],'mint'),
muted('The week of Dec 21 is in progress. Today’s visit is scheduled and has no delivery record yet.'),
note('One visit needs review','Dec 17 has a signed note but no matching visit receipt. Confirm the event with the assigned nurse.','warn')),
'Order 214  ·  v3')+
box(bar(sub('Next period  ·  Proposed','Nursing twice weekly for 2 weeks  ·  4 proposed visits'),tag('Unsigned','violet'))),
panel('Recertification review',stack(bar(ring(60,'3 / 5','cyan',86),sub('Packet readiness','3 verified items of 5')),steps([['Patient goals reviewed','Verified','mint'],['Assessment attached','Verified','mint'],['Plan history linked','Verified','mint'],['Visit reconciliation','Open','warn'],['Prescriber signature','Waiting']]),field('Review owner','A. Morgan   ·   Dec 24'),muted('The proposed frequency stays separate from the active orders and appointment calendar.')),'Draft v5')),
'Order 214 v3 · Plan v4 · Visit evidence · Renewal packet · Signature receipts','Create a draft packet linked to the reviewed period. Require authorized signature and effective dates to activate it.','Missing visit evidence opens a reconciliation task. Preserve the prior period and identify any still-active order.','Edit the proposed frequency while a signature is pending. Reject an old receipt and keep the calendar unchanged.','CL04 CL06 CL08 OP05','F03 F04 F05 M06 M08 M35 M37 M66')
const plot='<svg viewBox="0 0 640 142" role="img" aria-label="Length in centimeters, Dec 1 3.4, Dec 8 3.1, Dec 15 3.2, Dec 22 missing" style="display:block;width:100%;height:auto">'+
[0,1,2,3].map((v)=>'<path stroke="#294357" d="M40 '+(16+v*30)+'H625"/><text x="4" y="'+(21+v*30)+'" font-size="17" fill="#aac2d9">'+(3.5-.2*v).toFixed(1)+'</text>').join('')+
'<path stroke="#49dcff" stroke-width="3" d="M89 31L242 76L395 61" fill="none"/>'+
[31,76,61].map((y,i)=>'<circle cx="'+(89+153*i)+'" cy="'+y+'" r="5" fill="#49dcff" stroke="#071b2a" stroke-width="2"/><text x="'+(89+153*i)+'" y="'+(y-11)+'" fill="#c3f8ff" text-anchor="middle" font-weight="700" font-size="17">'+['3.4','3.1','3.2'][i]+'</text>').join('')+
'<rect x="482" width="130" y="8" height="101" rx="8" fill="#352f24"/><text x="547" y="62" text-anchor="middle" fill="#ffc476" font-size="17">Missing</text>'+
['Dec 1','Dec 8','Dec 15','Dec 22'].map((s,i)=>'<text x="'+(89+153*i)+'" y="132" text-anchor="middle" fill="#adc2d7" font-size="17">'+s+'</text>').join('')+'</svg>'
cl(16,'Wound measurement history',rn,'/patients/:patientId/wounds/:siteId','Compare like measurements at a single site and keep missing observations visible.','Review site history','Change site|View order',
context('Mara Cole','Case 014   ·   Site W2   ·   Left lower leg','Skilled nursing  ·  Dec 22','Latest measurement missing','warn')+
cols(1.76,1,
panel('Length in centimeters',plot,'Same site and method')+
flush('Nursing observations',table(['Date','Length','Width','Depth','Source'],[
['Dec 22','Unknown','Unknown','Unknown',tag('No entry','warn')],['Dec 15','3.2 cm','1.4 cm','0.2 cm','Visit 851'],['Dec 8','3.1 cm','1.5 cm','0.2 cm','Visit 833'],['Dec 1','3.4 cm','1.5 cm','0.3 cm','Visit 818']]),'W2 · cm'),
panel('Selected observation',stack(label('Last measured   ·   Dec 15'),h('3.2 × 1.4 × 0.2 cm'),muted('Length × width × depth   ·   Ruler and depth probe'),steps([['Site confirmed','W2','mint'],['Source','Visit 851'],['Recorded by','J. Kim, RN'],['Time observed','10:15 CT']]),btn('Inspect original entry')),'W2')+
note('Dec 22  /  Visit 866','The patient declined a dressing change. This does not establish whether a measurement was taken. Check the visit entry separately.','warn')),
'Site W2 · Laterality · Measurement method and units · Visit IDs · Observed times','Open the dated source behind each point. Compare only a verified site, method and unit across observations.','With unclear laterality or a changed measurement method, split the series and request a source review.','Remove Dec 22 measurements and add an entry for another site. W2 must show a gap with no zero or inferred trend.','CL08 CL03 FD02','F03 F05 F07 M05 M08 M33 M57 M66')
cl(17,'Return from hospital',cm,'/episodes/:episodeId/resumption','Reconcile the transfer, new instructions and patient preferences before resuming service.','Review return plan','Hospital record|Contact team',
context('Joan Lane','PT-073   ·   Episode 61   ·   Hospital stay 782','Dec 29   ·   North branch','Return under review','warn')+
cols(1.7,1,
panel('Episode continuity',stack(path(['Home care','Hospital stay','Discharge','Return review','Resumed'],3),cmp(sub('Entered hospital','Dec 26  ·  18:20 CT'),sub('Hospital discharge','Dec 29  ·  10:10 CT')),muted('The hospital feed arrived at 10:32. The care team verified the patient’s location at 10:45.')),'Episode 61')+
flush('Before and after transfer',table(['Item','Before admission','After discharge','Review'],[
['Location','Home','Home',tag('Verified','mint')],['Medication list','Dec 24 · v3','Dec 29 · v4',tag('Reconcile','warn')],['Visit plan','Prior order','Updated packet',tag('Review','warn')],['Patient choice','Morning visits','Morning visits',tag('Verified','mint')],['Pending result','Duty 81','Still pending',tag('Track','cyan')]]),'Same patient'),
panel('Resumption review',stack(field('Receiving clinician','K. Rivera, RN'),field('Proposed assessment','Dec 29 · 2:30 PM CT'),row('Patient reply',tag('Requested','cyan')),row('Current duty holder','A. Morgan'),note('Service remains on hold','Verify the revised order, patient readiness and any open handoff. A discharge notice alone cannot resume visits.','warn'),btn('Inspect transfer packet')),'Return 782')),
'Hospital events · Transfer packet · Episode 61 · Patient reply · Duty 81','Review links the return to the verified episode. Record service resumption only after an authorized disposition.','A corrected discharge time invalidates a stale appointment proposal. Keep the duty holder until acceptance.','Replay a late admission event after discharge. Preserve both dates, one episode and the outstanding result.','CL07 CL12 CL13 OP05','F03 F05 F08 F10 M04 M08 M38 M58 M59')
fd(5,'Visit closeout',rn,'/field/visits/:visitId/close','Separate departure, documentation, source receipt and the receiving team’s obligations.','Record departure','',[
phone('01','Visit exit','PT-014   ·   Visit 1046','End the visit',box(sub('Eleanor Brooks','Nursing visit · Dec 23'))+check('Arrived','11:04 AM')+field('Departed  ·  Central time','11:48 AM')+note('44 minutes at home','Recording departure leaves chart review and assigned follow-up open.'),'Record departure','Correct a time'),
phone('02','Documentation','Visit 1046   ·   J. Kim, RN','Review the record',tile('clock','Departure recorded','11:48 AM  ·  Source receipt 746','mint')+tile('file','Signed note','Version 5  ·  Amendment pending','warn')+tile('edit','Draft amendment','Review your proposed change')+muted('Check the latest note in the source chart before submitting your amendment.'),'Review in chart','Save for later'),
phone('03','Remaining work','Visit 1046   ·   Departure saved','Two items to track',slot('Documentation','Amendment submitted','Source acknowledgment pending','warn')+slot('Care plan','Discuss the garden goal','J. Kim holds this until acceptance.','cyan')+note('Next review at 12:30 PM','Both items stay in your work list after you leave the visit.'),'View my work','Return to rounds')
],'Visit 1046 · Arrival and departure receipts · Note v5 · Amendment · Duty owner','Save a distinct departure event and check the source acknowledgment. Keep unresolved work in the assigned queue.','If the recorded exit precedes arrival, flag both times for review and preserve the draft without computing duration.','Record departure twice while the amendment is pending. Show one 44-minute interval and the two open duties.','FD01 FD04 CL10 CL12','F03 F05 F10 M35 M37 M56 M58 M66')
pt(9,'Sign-in and language help',ps,'/help/access','Get language support or account help before signing in, without exposing a private record.','Call for help','',[
phone('01','Sign-in problem','Account help','Can’t sign in?',words('Try another way to sign in or get help from the office.')+tile('lock','Try again','Use your usual sign-in method')+tile('phone','Call the office','Get help with account access')+tile('globe','Choose a language','Español and more')+muted('You can ask for help by phone without opening a record.'),'Call for help'),
phone('02','Language choice','Language   /   Idioma','Choose a language',check('English','Current')+tile('globe','Español','Spanish')+tile('message','Other languages','Ask for an interpreter')+tile('users','Communication support','Ask about relay or other help')+muted('This changes the help page on this device. You can save a preference after signing in.'),'Continue in English'),
phone('03','Interpreter access','Ayuda   /   Español','¿Necesita ayuda?',circle('phone','cyan')+words('Llame a la oficina y pida un intérprete. Diga “Necesito ayuda en español”.')+box(sub('Ayuda para iniciar sesión','No comparta su contraseña.'))+muted('La oficina verificará su identidad antes de hablar de su cuenta.'),'Llamar a la oficina','Cambiar idioma')
],'Public language resources · Approved support number · Access recovery method','Open the verified public support route in the selected language. Account access requires a separate identity check.','If a translation is unavailable, present the interpreter route without showing private text or requesting a password.','Compare help for an unknown user and an expired invitation. The page reveals no account, visit or patient identity.','PT01 PT08','F03 F10 M01 M44 M60 M61')
})();
