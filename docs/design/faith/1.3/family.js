// Patient and proxy experiences. Local demonstration data only.
;(()=>{
const group='Patient & family'
const primary=[['PF01','Visits'],['PF04','My plan'],['PF03','Messages'],['PF05','Requests']]
const st={granted:true,therapy:null,reminders:true,news:[],draft:'Could we talk about my walking goal during the visit?',reply:'Private call',covered:true,goal:'',help:false,refill:false,supply:false,bill:[],format:'Standard print',language:'English',wrong:false,correction:false}
const box=(...items)=>'<div class="stack">'+items.join('')+'</div>'
const cols=(a,b)=>'<div class="split">'+a+b+'</div>'
const duo=(a,b)=>'<div class="halves">'+a+b+'</div>'
const actions=(...items)=>'<div class="actions">'+items.join('')+'</div>'
const pair=(a,b)=>'<div class="between">'+a+b+'</div>'
const well=html=>'<div class="well">'+html+'</div>'
const dim=t=>'<div class="muted small">'+safe(t)+'</div>'
const head=t=>'<h3>'+safe(t)+'</h3>'
const key=(n,c='cyan')=>'<span class="pf-key '+c+'">'+icon(n,24)+'</span>'
const line=(n,t,s,c)=>'<div class="pf-line">'+key(n,c)+detail(t,s)+'</div>'
const btn=(txt,call,type='secondary',n)=>button(txt,'pf.'+call,type,n)
const jump=(id,label,n,type='secondary')=>button(label,"go('"+id+"')",type,n)
const stamp=(t1,t2,c='cyan')=>'<div class="pf-stamp '+c+'"><strong>'+safe(t1)+'</strong><span>'+safe(t2)+'</span></div>'
const trail=a=>'<ol class="pf-trail">'+a.map(([title,sub,c])=>'<li class="pf-step pf-'+c+'"><span>'+(c==='mint'?icon('check',17):c==='cyan'?icon('clock',16):'')+'</span>'+detail(title,sub)+'</li>').join('')+'</ol>'
const input=(title,val,id)=>'<label class="pf-label">'+safe(title)+'<textarea id="pf-'+id+'" rows="3" maxlength="450">'+safe(val)+'</textarea></label>'
const select=(title,opts,selected,id)=>'<label class="pf-label">'+safe(title)+'<select id="pf-'+id+'">'+opts.map(t=>'<option'+(t===selected?' selected':'')+'>'+safe(t)+'</option>').join('')+'</select></label>'
const opt=id=>document.getElementById('pf-'+id).value.trim()
const contact=()=>btn('Call the office','phone()','secondary','phone')
const save=(text)=>{closeModal();refresh();toast(text)}
const modalForm=(title,...rows)=>modal(title,'<div class="pf-panel stack">'+rows.join('')+'</div>')
const pick=(what,act)=>actions(btn(what,act,'primary'),button('Cancel','closeModal()','secondary'))
function register(id,title,source,rule,edge,test,render){
 page({id,group,title,role:id==='PF08'?'Visitor':id==='PF02'?'Family scheduler':'Patient',source,rule,edge,test,render:()=>'<div class="pf-page stack">'+render()+'</div>'})
}
const mast=(id,title,sub,right='')=>heading(title,sub,right||jump('PF07','Account','user'))+tabs(primary,id)
const lock=()=>note('Scheduling access ended','This account no longer has permission to view visits. Contact the office if you need help.','warn')
const therapy=(proxy=false)=>{
 const reply=st.therapy
 const phase=reply?(reply.yes?'Reply received':'Change requested'):'Please reply'
 const msg=reply?reply.yes?'The office will check this time with the therapist and the schedule.':'You asked for '+reply.choice.toLowerCase()+'. The office will check availability.':'Does this time work for '+(proxy?'Eleanor':'you')+'?'
 return '<div class="pf-appointment">'+pair(pill(phase,reply?'cyan':'warn'),'<span class="muted small">Today · Central time</span>')+
 '<div class="pf-when">'+stamp('23','DEC')+'<div class="pf-window"><div class="big">1:00 – 2:00 PM</div><strong>Physical therapy</strong><div class="muted">P. Lin · Home visit</div></div></div>'+
 '<p>'+safe(msg)+'</p>'+
 (reply?box(note('Waiting for confirmation','The visit time has not changed. '+reply.by+' replied to the therapy request only.','cyan'),btn('Review reply','receipt()','secondary','file')):actions(btn('Yes, this works','answer('+proxy+',true)','primary','check'),btn('Ask for a change','answer('+proxy+',false)','secondary','clock')))+
 '</div>'
}
const morning=proxy=>card('Nursing visit',box(line('calendar','11:00 AM – noon','J. Kim · At home','mint'),
 trail([['Time agreed','Mia confirmed at 7:53 AM. The nurse and office agreed.','mint'],['Nurse arrived','11:04 AM · Wednesday, Dec 23','mint']]),
 dim('The therapy visit has its own time and separate reply.')),pill('In progress','mint'),btn('View time history','history()','ghost','clock'))
register('PF01','My visits','Visit 1045 and visit 1046 v3 · verified account · local schedule · arrival receipt','Record the response only for the selected therapy visit. Show who replied and keep the existing time until all three sources agree.','If a newer visit window arrives, retire the old request and show the latest offer before accepting a reply.','Request after 3 PM. Nursing still shows the 11:04 AM arrival. The therapy change remains unconfirmed.',()=>mast('PF01','Good morning, Eleanor','Wednesday, December 23 · Central time')+
 cols(box(card('Your next visit',therapy(false),'',pair(detail('Questions about your schedule?','North Home Health · Scheduling'),contact())),
 card('What matters to you',line('heart','Walk to my garden again','Discuss this goal with J. Kim today.','mint'),'',jump('PF04','Open my plan','arrow','ghost'))),
 box(morning(false),card('Your care team',box(line('user','J. Kim, RN','Your visiting nurse'),line('activity','P. Lin, PT','Your physical therapist')), '',jump('PF03','Message the team','message','ghost')))))
register('PF02','Eleanor’s visits','Independent family sign-in · scheduling permission from Eleanor · appointment receipts','Show only permitted schedule details and record Mia as the respondent. Keep care notes, private messages and charges outside this view.','Revocation closes the current account view and invalidates open scheduling actions and delayed reminders.','Remove Mia’s grant from Account, then reopen the family view. No upcoming visit or reply control remains.',()=>!st.granted?
 heading('Family access','Mia Brooks')+lock()+contact():
 heading('Eleanor’s visits','Mia Brooks · Helping Eleanor Brooks',pill('Scheduling only','violet'))+
 cols(card('Therapy visit',therapy(true),'',dim('Eleanor can see which time you requested and who replied.')),box(morning(true),card('Your access',box(line('calendar','Visits and scheduling','Review times and reply for Eleanor.','mint'),line('lock','Private to Eleanor','Care notes, direct messages and billing stay private.','violet')), '',contact()))))
function bubble(name,body,time,mine=false){
 return '<div class="pf-bubble'+(mine?' pf-mine':'')+'"><b>'+safe(name)+'</b><p>'+safe(body)+'</p>'+dim(time)+'</div>'
}
register('PF03','Messages','Team availability · private thread · delivery, read and reply events','Recheck the assigned inbox when sending. Keep sent, delivered, read and answered as independent events.','A coverage interruption preserves the draft and offers a phone route. Do not suggest that the message went through.','Type a draft and show the after-hours example. Return to office hours to find the draft intact. Send once and verify the receipt stops at queued.',()=>mast('PF03','My care team','Private messages · Eleanor Brooks')+
 cols(card('Nursing team',box(
 bubble('You','I’d like to talk about walking outside.','Yesterday, 4:10 PM · Delivered · Read at 4:16 PM',true),
 bubble('J. Kim, RN','Let’s go over your goal together at your next visit.','Yesterday, 4:22 PM · Replied'),
 ...st.news.map(x=>bubble('You',x.text,'Queued · '+x.reply+' requested',true)),
 st.covered?'':note('The inbox is closed','Your draft is saved. Call the office for the on-call team.','warn'),
 '<label class="pf-label">Message<textarea id="pf-draft" oninput="pf.write(this.value)" rows="3" maxlength="450" placeholder="Write your message">'+safe(st.draft)+'</textarea></label>',
 '<label class="pf-label">How should we reply?<select onchange="pf.prefer(this.value)">'+['Private call','Private message'].map(x=>'<option'+(x===st.reply?' selected':'')+'>'+x+'</option>').join('')+'</select></label>'),
 pill(st.covered?'Office open':'After hours',st.covered?'mint':'warn'),actions(st.covered?btn('Send message','send()','primary','send'):'',contact())),
 box(card('Message status',st.news.length?trail([['Queued','Waiting for the office inbox','cyan'],['Delivered','No receipt yet','muted'],['Read','No reader receipt yet','muted'],['Reply','Waiting for the team','muted']]):trail([['Delivered','Yesterday at 4:10 PM','mint'],['Read','Yesterday at 4:16 PM','mint'],['Answered','J. Kim replied at 4:22 PM','mint']]),pill(st.news.length?'Latest':'Yesterday','cyan')),
 card('When to expect a reply',box(detail('Office hours','Weekdays, 8 AM – 5 PM Central'),st.covered?dim('The team expects to reply by 5 PM today.'):dim('The team will review messages when the office reopens.'),note('If this cannot wait','Call the office. For an emergency, use local emergency services.','warn')),'',btn(st.covered?'Preview after hours':'Return to office hours','coverage()','ghost','clock')))))
register('PF04','My care plan','Plan v4 · patient priorities · therapist and nursing reports · education checklist','Keep updates in the patient’s words, pending review. An update does not replace the current goal.','A request for help leaves the education item open until the team checks understanding.','Send a new goal and request an explanation. The original goal and the unfinished instruction review stay visible.',()=>mast('PF04','My care plan','Eleanor Brooks · Updated December 23')+
 cols(box(card('My goal',box('<blockquote class="pf-quote">“I want to feel comfortable walking out to my garden again.”</blockquote>',line('user','Next conversation','Review the goal with J. Kim during today’s visit.'),st.goal?well(box(pill('Awaiting review','cyan'),detail('My update · Dec 23',st.goal))):''),pill('For discussion','cyan'),btn(st.goal?'Edit my update':'Share a change','goal()','primary','edit')),
 card('Getting around at home',box(line('activity','Today’s visit','You walked from the chair to the doorway with your walker and paused once.','mint'),line('calendar','Next therapy visit','P. Lin · 1:00 – 2:00 PM proposed. The time is still open.')),'',jump('PF01','Review my visits','calendar','ghost'))),
 box(card('My next steps',box('<div class="pf-progress"><i></i><i></i></div>',trail([['Choose a contact','Completed on Dec 21','mint'],['Review my instructions',st.help?'Explanation requested · Still open':'Discuss with my nurse','cyan']])),pill('1 of 2','mint'),st.help?pill('Waiting for my nurse','warn'):btn('Ask for an explanation','help()','secondary','message')),
 card('My contacts',box(detail('J. Kim, RN','Nursing questions'),detail('P. Lin, PT','Walking goals and progress')),'',jump('PF03','Contact my team','message','ghost')))))
register('PF05','Supplies and refills','Request 128 · patient item list · preferred pharmacy · verified team queues','Keep the supply order and refill review separate. Show the last receipt and avoid implying an order or delivery.','If a pharmacy or item cannot be matched, keep the request on hold and provide a phone option.','Submit the refill example twice. Only one receipt exists and the supply delivery date remains unknown.',()=>mast('PF05','Supplies and refills','Eleanor Brooks · Open requests')+
 duo(card('Supply kit',box(line('clipboard','Request 128','Received today at 8:12 AM'),trail([['Office received','Dec 23 · 8:12 AM','mint'],['Team review','Checking the items you need','cyan'],['Order placed','Waiting for review','muted'],['Delivery date','Not scheduled','muted']]),st.supply?note('Question received','The office has your request for an update.','cyan'):''),pill('In review','cyan'),st.supply?contact():btn('Ask for an update','askSupply()','secondary','message')),
 card('Medication refill',box(line('file',st.refill?'Request 129':'Request a review','From your current medication list','violet'),well(box(detail('Medication','Item A · List updated Dec 21'),detail('Preferred pharmacy','Current pharmacy on file'),detail('Reply by','Private phone call'))),st.refill?note('Request received','Your team still needs to review the request. No refill has been approved.','cyan'):note('What happens next','The team will check your medication list before contacting the pharmacy.','cyan')),pill(st.refill?'Received':'Draft',st.refill?'cyan':'muted'),st.refill?contact():btn('Review refill request','refill()','primary','arrow')))+
 card('Other questions',pair(jump('PF06','Costs and help','file'),contact())))
register('PF06','Costs and help','Dec 23 estimate · Dec 12 visit · statement 812 · adjustment and payment history','Identify the statement and amount being questioned before requesting help. Keep pending visit estimates separate.','When the plan response is unavailable, withhold the estimate and avoid showing a zero balance.','Question statement 812. The earlier balance remains $20 and today’s visit remains under review.',()=>heading('Costs and help','Eleanor Brooks · Billing office',jump('PF07','Account','user'))+
 cols(card('Earlier nursing visit',box(pair(detail('December 12','Statement 812 · Issued Dec 20'),'<span class="big mint">$20.00</span>'),'<div>'+row('Agreed visit amount','<b>$140.00</b>')+row('Your plan paid','<b>− $120.00</b>')+row('You paid','<b>$0.00</b>')+row('<b>Balance on this statement</b>','<b class="mint">$20.00</b>')+'</div>',
 ...st.bill.map(t=>note(t,'The billing team received your question. Your balance has not changed.','cyan'))),pill('Statement','mint'),actions(btn('Question the amount','cost(0)','primary','message'),btn('Financial help','cost(1)','secondary','user'))),
 box(card('Today’s nursing visit',box(line('clock','Waiting for your plan','December 23 · Estimate unavailable','warn'),dim('We need an updated response from your plan before we can estimate your share. This visit is separate from statement 812.'))),
 card('Speak with someone',detail('North Home Health','Ask for the billing office. Your private call preference is on file.'),'',contact()))))
const access=()=>card('Family access',box(line('users','Mia Brooks · Daughter',st.granted?'Can view and reply to visits':'Permission removed','violet'),
 '<div>'+[['Visits and scheduling',st.granted],['Care notes',false],['Private messages',false],['Bills and estimates',false]].map(([l,on])=>row(l,pill(on?'Allowed':'Private',on?'mint':'muted'))).join('')+'</div>',
 dim('Mia signs in with her own account. Removing access preserves her earlier confirmations.')),pill(st.granted?'Scheduling only':'Off','violet'),
 st.granted?actions(btn('Preview Mia’s view','preview()','secondary','calendar'),btn('Remove access','remove()','danger','lock')):contact())
register('PF07','Account and sharing','Patient-granted permissions · language and format preferences · communication consent','Let the patient review exactly what Mia can see, withdraw scheduling permission and choose accessible communication.','Disabling reminders leaves visits intact. Removing a family grant must suppress future deliveries and terminate access.','Withdraw the grant and open PF02. No schedule appears. Stop texts and verify the nursing visit is still present in PF01.',()=>heading('Account and sharing','Eleanor Brooks · Personal settings',jump('PF01','My visits','calendar'))+
 duo(box(access(),card('Private contact',box(line('phone','Private phone call','Mornings · Central time'),detail('Text reminders',st.reminders?'On · No details on the lock screen':'Off · Phone contact remains available')),'',btn(st.reminders?'Stop texts':'Review text opt-in','texts()','secondary','message'))),box(
 card('Accessible communication',box(select('Printed instructions',['Standard print','Large print','High contrast'],st.format,'format'),select('Preferred spoken language',['English','Spanish','Other language'],st.language,'lang'),button('Change text size','toggleSize()','secondary','settings'),dim('The office can arrange an interpreter or an accessible copy of your plan.')),'',actions(btn('Save choices','settings()','primary','check'),btn('Language help','language()','ghost','globe'))),
 card('More options',box(jump('PF06','Costs and assistance','file'),st.correction?pill('Correction request pending','cyan'):btn('Ask for a record correction','correction()','secondary','edit'),jump('PF08','Preview sign-in','lock'))))))
register('PF08','Sign in','Agency invitation · optional text opt-in · independent identity check · language support','Require verification before opening a private schedule. Text consent controls notifications only.','A wrong-number report stops messages to that destination without revealing whose invitation it was.','Open the public page. No patient name, appointment or account detail is visible. Report a wrong number to suppress the invitation.',()=>heading('Welcome to FAITH','North Home Health · Patient and family access')+
 cols(card('Sign in privately',box(line('shield','Use your own account','Family members sign in separately.','mint'),st.wrong?note('Number reported','This invitation is closed. Contact the office for help.','warn'):box(detail('Already set up?','Use the sign-in method you chose with the office.'),btn('Continue with a passkey','verify()','primary','lock')),
 well(box(detail('Need help signing in?','Use the office number on your welcome sheet.'),btn('Get language help','language()','secondary','globe')))), '',contact()),
 box(card('Text reminders',box(detail('Optional messages','Reply YES to the office text to receive reminders. Message rates may apply.'),detail('Stop or get help','Reply STOP to end reminders or HELP for assistance.'),dim('Text permission does not open your account. You can arrange visits by phone.'))),
 card('Wrong number?',dim('If you received an invitation by mistake, report it without signing in.'),'',st.wrong?pill('Reported','mint'):btn('Report wrong number','wrong()','secondary','phone')))))
const billing=['Question about statement 812','Assistance for statement 812']
window.pf={
 phone(){modalForm('Contact North Home Health',line('phone','Office and on-call team','Use the office number on your welcome sheet.'),dim('This example does not place a call.'),button('Done','closeModal()','secondary'))},
 history(){modalForm('Nursing time history',trail([['Office updated the visit','7:46 AM · 11:00 AM to noon','mint'],['J. Kim accepted','7:49 AM','mint'],['Mia Brooks confirmed','7:53 AM · Scheduling permission','mint'],['Office confirmed the time','7:54 AM · Dec 23','mint']]),dim('This history covers the nursing appointment only.'))},
 answer(proxy,yes){
  if(proxy&&!st.granted)return modalForm('Permission changed',lock())
  if(st.therapy)return pf.receipt()
  modalForm(yes?'Review your reply':'Ask for another time',detail('Physical therapy · Dec 23','1:00 – 2:00 PM Central · P. Lin'),yes?'':select('Preferred time',['After 3 PM today','Tomorrow morning','Tomorrow afternoon','Ask me by phone'],'After 3 PM today','choice'),
  dim('Replying as '+(proxy?'Mia Brooks for Eleanor':'Eleanor Brooks')+'. Only the therapy visit is affected.'),pick(yes?'Send my reply':'Send my request','confirm('+proxy+','+yes+')'))
 },
 confirm(proxy,yes){
  if(proxy&&!st.granted)return modalForm('Permission changed',lock())
  if(!st.therapy)st.therapy={yes,choice:yes?'1:00 – 2:00 PM works':opt('choice'),by:proxy?'Mia Brooks':'Eleanor Brooks'}
  save('Reply recorded for physical therapy')
 },
 receipt(){const t=st.therapy;if(t)modalForm('Therapy reply',detail(t.by,t.choice),dim('The office still needs to confirm with the therapist and check the schedule.'))},
 write(v){st.draft=v},prefer(v){st.reply=v},coverage(){st.covered=!st.covered;refresh()},
 send(){
  if(!st.covered)return toast('Inbox closed. Your draft is saved.')
  if(!st.draft.trim()){document.getElementById('pf-draft').focus();return toast('Write a message first')}
  st.news.push({text:st.draft.trim(),reply:st.reply});st.draft='';refresh();toast('Queued for the nursing team')
 },
 goal(){modalForm('Share a change',input('My update for today',st.goal||'I’d like to practice getting to my porch before trying the garden.','goal'),dim('Your nurse will review this with you. Your current plan stays in place.'),pick('Send for review','submitGoal()'))},
 submitGoal(){const s=opt('goal');if(!s)return document.getElementById('pf-goal').focus();st.goal=s;save('Update awaiting review')},
 help(){modalForm('Ask my nurse',detail('Review my instructions','Please go over the instructions with me.'),pick('Send question','commit("help")'))},
 askSupply(){modalForm('Supply kit · Request 128',detail('To the supply team','Can you tell me when to expect this kit?'),pick('Send question','commit("supply")'))},
 refill(){modalForm('Review refill request',detail('Item A · Pharmacy on file','The team will check the request and call you privately.'),dim('If the item or pharmacy looks wrong, call the office instead.'),pick('Send to my team','commit("refill")'))},
 cost(i){if(st.bill.includes(billing[i]))return modalForm('Request received',detail(billing[i],'The office has your request.'));modalForm(billing[i],detail('December 12 · $20.00',i?'I would like to ask about financial assistance.':'Please explain what my plan paid.'),dim('A billing specialist will contact you privately.'),pick('Ask for a call','bill('+i+')'))},
 bill(i){if(!st.bill.includes(billing[i]))st.bill.push(billing[i]);save('Sent to the billing office')},
 preview(){if(st.granted)go('PF02')},
 remove(){modalForm('Remove Mia’s access?',note('Your visits stay in place','Mia will lose schedule access and stop getting new reminders. Her earlier replies will stay in your history.','warn'),actions(btn('Remove access','revoke()','danger'),button('Keep access','closeModal()','secondary')))},
 revoke(){st.granted=false;save('Mia’s scheduling access has ended')},
 texts(){modalForm(st.reminders?'Stop text reminders?':'Receive reminders?',dim(st.reminders?'Visits will stay in place. You can still sign in and take private calls.':'The agency will send optional reminders. Message rates may apply. Reply STOP to opt out.'),pick(st.reminders?'Stop reminders':'I agree to reminders','toggleTexts()'))},
 toggleTexts(){st.reminders=!st.reminders;save('Text preference saved')},
 settings(){st.format=opt('format');st.language=opt('lang');refresh();toast('Communication choices saved')},
 language(){modalForm('Language support',line('globe','Ask for an interpreter','Call the office using the number on your welcome sheet and tell the team which language you prefer.'),contact())},
 correction(){modalForm('Request a correction',detail('Visit summary','December 21'),input('What needs to change?','Please check who can help with scheduling.','fix'),dim('Your original document stays in place during review.'),pick('Send for review','commit("correction")'))},
 wrong(){modalForm('Report this number?',dim('Further reminders to this number will stop. The office can check the contact information.'),pick('Report number','commit("wrong")'))},
 verify(){if(!st.wrong)modalForm('Example sign-in',dim('This demonstration uses sample accounts. Choose which verified view to open.'),btn('Open patient example','enter(false)','primary','user'),btn('Open family example','enter(true)','secondary','users'))},
 enter(proxy){closeModal();go(proxy?'PF02':'PF01')},
 commit(k){if(k==='correction'&&!opt('fix'))return document.getElementById('pf-fix').focus();if(['wrong','help','correction','refill','supply'].includes(k))st[k]=true;save(k==='wrong'?'Number reported':'Request received')}
}
})();
