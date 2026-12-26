// FAITH | Sample dictation, source comparison, clarification and draft review.
// No microphone permissions, transcript engine, storage or remote integration.
;(()=>{
 const route=[['ADP1','Dictate'],['ADP2','Sections'],['ADP3','Clarify'],['ADP4','Review']]
 const clips=[
   ['00:00','Patient report','Eleanor says she made it to the porch with her walker. She wants to walk to the garden again.','Eleanor reports walking to the porch with her walker. Her goal is to reach the garden again.','Patient’s words'],
   ['00:08','Vital signs','Blood pressure at eleven twelve was one twenty-two over seventy-six.','Blood pressure 122/76 mmHg at 11:12 AM.','Measurement'],
   ['00:14','Mobility','I watched her walk from the chair to the doorway with her walker. She paused once.','Walked from the chair to the doorway with a walker. Paused once.','RN observation'],
   ['00:22','Follow-up','We still need to confirm the one o’clock therapy visit. I’ll follow up with P. Lin.','The 1 PM therapy visit is unconfirmed. J. Kim, RN will follow up with P. Lin, PT.','Pending work']
 ]
 const states={cue:2,focus:2,sections:clips.map(a=>a[3]),response:'',entry:'',deferred:false,reviewed:false,saved:false,part:0,invalid:false}
 const s=states
 const tag=(t,c='cyan')=>pill(t,c)
 const fx=(label,code,type='secondary',ico)=>button(label,'adpAct('+code+')',type,ico)
 const jump=(to,l,cls='primary',ic='arrow')=>button(l,"go('ADP"+to+"')",cls,ic)
 const pack=(...els)=>'<div class="stack">'+els.join('')+'</div>'
 const pair=(...els)=>'<div class="between">'+els.join('')+'</div>'
 const mark=(ic,t,c='muted')=>'<div class="adp-mark small '+c+'">'+icon(ic,19)+'<span>'+t+'</span></div>'
 const para=t=>'<p class="adp-copy">'+safe(t)+'</p>'
 const split=(a,b)=>'<div class="adp-split">'+a+b+'</div>'
 const hero=(num,title,action)=>'<div class="adp-scope">'+heading(title,'Eleanor Brooks · PT-014 · Visit 1046',action)+tabs(route,'ADP'+num)+'</div>'
 const gapstatus=()=>s.response?tag('Answered','mint'):s.deferred?tag('Deferred','warn'):tag('1 question','warn')
 const source=i=>'<div class="adp-quote"><div class="adp-tagline">'+icon('mic',18)+'<b>Dictation · '+clips[i][0]+'</b></div>'+para('“'+clips[i][2]+'”')+'</div>'
 const timeline=(focus,mode=false)=>'<div class="adp-track">'+clips.map(([time,label,,__,kind],i)=>{
   const heights=Array.from({length:21},(_,j)=>Math.floor(8+((Math.sin((j+i*3)*.32)**2)*.55+.32)*(.44+.56*Math.cos((j-i)*.95)**2)*85))
   const bars=heights.map(h=>'<i style="height:'+h+'%"></i>').join('')
   return '<button class="adp-segment" aria-label="'+label+' at '+time+'" aria-pressed="'+(i===focus)+'" onclick="adpAct('+ (mode?60+i:10+i) +')"><span>'+bars+'</span><b>'+time+'</b></button>'
 }).join('')+'</div>'
 const main=()=>hero(1,'ADAPT dictation',jump(2,'View sections'))+split(
   pack(
    card('Sample dictation',pack(timeline(s.cue),pair(mark('mic','J. Kim, RN · 11:16 AM'),fx('Replay text','1','secondary','play'))),tag('00:30 · Captured','mint')),
    card('Transcript','<div class="adp-list">'+clips.map(([t,l,q],i)=>'<button class="adp-spoken" aria-pressed="'+(i===s.cue)+'" onclick="adpAct('+(10+i)+')"><b class="adp-stamp">'+t+'</b><span>'+safe(q)+'</span></button>').join('')+'</div>',tag('4 passages')),
   ),
   pack(
    card('Section preview',pack(pair('<h3>'+clips[s.cue][1]+'</h3>',tag(clips[s.cue][0])),para(s.sections[s.cue]),mark('link',clips[s.cue][4]+' · Source linked','mint')),tag((s.sections[s.cue]===clips[s.cue][3]?'Proposed':'Edited'),'cyan'),fx('Compare wording',20+s.cue,'secondary','layers')),
    card('Before you finish',pack(s.response?note('Assistance documented',s.response,'mint'):note('Level of assistance','The walker and distance are described. The help Eleanor needed is unclear.','warn'),jump(3,s.response?'Review answer':'Review question','secondary','edit')),gapstatus()),
    mark('lock','Sample transcript only. The microphone is off.')
   )
 )
 const runCompare=()=>hero(2,'Visit note sections',jump(3,s.response?'Review answer':'Review question'))+split(
   card('Proposed wording','<div class="adp-list">'+clips.map(([time,label,__,initial],i)=>'<button class="adp-compare" onclick="adpAct('+(30+i)+')" aria-pressed="'+(i===s.focus)+'"><span class="adp-line"><b>'+label+'</b><span class="adp-stamp">'+time+' '+icon('chevron',17)+'</span></span><span class="adp-copy">'+safe(s.sections[i])+'</span>'+(i===2?'<span class="adp-gap">'+gapstatus()+'<span>'+(s.response?safe(s.response):'Level of assistance missing')+'</span></span>':(initial!==s.sections[i]?tag('Edited','cyan'):''))+'</button>').join('')+'</div>',tag('4 sections')),
   pack(
    card('Source comparison',pack(source(s.focus),'<div class="adp-quote adp-proposed"><div class="adp-tagline">'+icon('file',18)+'<b>'+clips[s.focus][1]+'</b></div>'+para(s.sections[s.focus])+'</div>'),tag(s.sections[s.focus]===clips[s.focus][3]?'Draft':'Edited','mint'),pair(fx('Edit section',40+s.focus,'secondary','edit'),fx('Find passage',50+s.focus,'ghost','mic'))),
    mark('shield','Edits keep the original dictation and its timestamp.')
   )
 )
 const responseField=()=>'<div class="adp-entry"><label for="adp-answer">Your clarification</label><textarea id="adp-answer" placeholder="Describe the assistance you observed" rows="3" maxlength="420" oninput="adpEntry(this)" '+(s.invalid?'aria-invalid="true"':'')+'>'+safe(s.entry)+'</textarea><p class="red small" role="alert" id="adp-empty">'+(s.invalid?'Enter an observation or leave the question open.':'')+'</p></div>'
 const clarify=()=>hero(3,'Clarify mobility',jump(4,'Review draft','secondary','file'))+split(
    card('Missing detail',pack('<h2 class="adp-question">What assistance did Eleanor need to walk from the chair to the doorway?</h2>',para('The dictation mentions a walker. It does not say whether another person helped.'),responseField(),pair(fx('Use sample response',2,'ghost','plus'),mark('user','J. Kim, RN'))),gapstatus(),pair(fx('Defer question',3,'secondary','clock'),fx('Add to draft',4,'primary','check'))),
    pack(card('What you dictated',pack(source(2),'<div class="adp-context">'+detail('Device','Walker')+detail('Distance','Chair to doorway')+detail('Rest stops','One pause')+'</div>'),tag('Mobility')),
      s.response?note('Saved clarification',s.response,'mint'):note('If you’re unsure','Leave the question open. The draft keeps the original description and flags the missing detail.','cyan'))
 )
 const sectionText=i=>'<div class="adp-summary"><div class="adp-line"><h3>'+clips[i][1]+'</h3><button class="adp-link" aria-label="Source for '+clips[i][1]+'" onclick="adpAct('+(20+i)+')">'+icon('link',17)+' '+clips[i][0]+'</button></div>'+para(s.sections[i])+(i===2?(s.response?'<div class="adp-fill">'+mark('user','J. Kim, RN · Clarification','mint')+para(s.response)+'</div>':'<button class="adp-link warn" onclick="adpAct(5)">'+icon('alert',18)+(s.deferred?'Deferred · Review assistance':'Missing · Review assistance')+'</button>'):'')+'</div>'
 const review=()=>hero(4,'Review visit note',fx(s.saved?'Draft saved':'Save draft',6,'primary','check'))+split(
   card('Skilled nursing narrative','<div class="adp-list">'+clips.map((_,i)=>sectionText(i)).join('')+'</div>',tag('Unsigned','violet'),mark('file','Visit 1046 · Episode 72 · Dec 23')),
   pack(card('Review status',pack(
    '<div class="adp-progress" aria-label="Coverage of source details">'+[1,2,3,4,5].map(i=>'<i class="'+(i<5||s.response?'adp-done':'adp-pending')+'"></i>').join('')+'</div>',
    '<div>'+row('Source passages',tag('4 linked','mint'))+row('Clarification',gapstatus())+row('Nurse review',tag(s.reviewed?'Reviewed':'Pending',s.reviewed?'mint':'cyan'))+row('Chart receipt',tag('Not sent','violet'))+'</div>',
    s.response?fx(s.reviewed?'Review recorded':'Mark reviewed',7,'secondary','check'):jump(3,'Return to question','secondary','edit')
    ),tag(s.saved?'Saved here':'Draft',s.saved?'mint':'cyan')),
    note('Therapy visit still open','J. Kim owns the follow-up with P. Lin. Saving a note does not confirm the 1 PM visit.','warn'),
    mark('lock','Saved drafts stay in this session. No signature or chart transmission.')
   )
 )
 function compare(i){
   modal(clips[i][1],pack(source(i),detail('Draft wording',s.sections[i]),pair(fx('Edit section',40+i,'secondary','edit'),fx('Find passage',50+i,'ghost','mic'))))
 }
 function edit(i){
   modal('Edit '+clips[i][1].toLowerCase(),pack(source(i),'<div class="adp-entry"><label for="adp-revision">Draft wording</label><textarea id="adp-revision" rows="4" maxlength="420">'+safe(s.sections[i])+'</textarea><p id="adp-rev-error" class="red small" role="alert"></p></div>',pair(button('Cancel','closeModal()','secondary'),fx('Update section',70+i,'primary','check'))))
 }
 function resetReview(){s.saved=false;s.reviewed=false}
 function replay(){
   modal('Sample dictation',pack(pair(tag('Passage '+(s.part+1)+' of 4'),mark('mic','Text replay only')),timeline(s.part,true),source(s.part),note(clips[s.part][1],clips[s.part][3],'mint'),pair(fx('Start over',1,'secondary','refresh'),s.part===3?fx('See all sections',9,'primary','arrow'):fx('Next passage',8,'primary','arrow'))))
 }
 window.adpEntry=el=>{s.entry=el.value;s.invalid=false;el.removeAttribute('aria-invalid');document.getElementById('adp-empty').textContent=''}
 window.adpAct=k=>{
   if(k>=70){
     const field=document.getElementById('adp-revision'),v=field.value.trim()
     if(!v){document.getElementById('adp-rev-error').textContent='Keep the source wording or enter your revision.';field.focus();return}
     if(v!==s.sections[k-70]){s.sections[k-70]=v;resetReview()}
     closeModal();refresh();toast('Section updated · Original retained');return
   }
   if(k>=60){s.part=k-60;return replay()}
   if(k>=50){s.cue=k-50;closeModal();return go('ADP1')}
   if(k>=40)return edit(k-40)
   if(k>=30){s.focus=k-30;refresh();if(document.querySelector('.adp-split')?.clientWidth<881)compare(s.focus);return}
   if(k>=20)return compare(k-20)
   if(k>=10){s.cue=k-10;refresh();if(document.querySelector('.adp-split')?.clientWidth<881)compare(s.cue);return}
   if(k===1){s.part=0;replay()}
   if(k===2){s.entry='I stayed beside Eleanor for standby assistance. No hands-on support was given.';s.invalid=false;refresh();document.getElementById('adp-answer')?.focus()}
   if(k===3){modal('Defer question?',pack(para('The draft will show that the level of assistance is still open. J. Kim keeps the follow-up. Your text stays in this session for review.'),pair(button('Cancel','closeModal()','secondary'),fx('Keep open',0,'primary','clock'))));return}
   if(k===0){s.response='';s.deferred=true;s.invalid=false;resetReview();closeModal();go('ADP4')}
   if(k===4){
     if(!s.entry.trim()){s.invalid=true;refresh();document.getElementById('adp-answer')?.focus();return}
     s.response=s.entry.trim();s.invalid=false;s.deferred=false;resetReview();go('ADP4')
   }
   if(k===5)go('ADP3')
   if(k===6){s.saved=true;refresh();toast('Unsigned draft saved in this session')}
   if(k===7&&s.response){s.reviewed=true;refresh();toast('Review recorded locally · Still unsigned')}
   if(k===8){s.part=Math.min(3,s.part+1);replay()}
   if(k===9){closeModal();go('ADP2')}
 }
 const defs=[
 [main,'ADAPT dictation','Visit 1046 · J. Kim, RN · 30-second sample transcript','Map each timestamp to the corresponding draft section. A replay steps through four fixed passages.','Keep text entry available if recording is unavailable. This simulation never requests a microphone.','Select 00:14 and compare the mobility passage with the proposed wording. Confirm the transcript remains intact.'],
 [runCompare,'Visit note sections','Four phrases from the same dictation · Section revisions','Keep patient statements, observations, vital signs and follow-up separate. Show source text alongside each suggested section.','Preserve the original source and clear prior review on a changed draft.','Edit the follow-up. Reopen the source at 00:22 and verify the original speech remains unchanged.'],
 [clarify,'Clarify mobility','Mobility phrase at 00:14 · Clinician response','Ask only for the missing assistance detail. Attribute the answer to the clinician and permit deferral.','A walker does not establish independence. Empty answers cannot fill a missing detail.','Submit a blank answer, then defer. Verify the review shows an open question without an invented value.'],
 [review,'Review visit note','Visit 1046 · Four source links · Optional RN clarification','Show linked draft sections and unresolved duties. Saving a local draft is separate from review and signature.','Do not acknowledge an unanswered question as reviewed. Chart receipt remains absent in the prototype.','Add a clarification, mark reviewed, then change a section. Verify review resets and the note remains unsigned.']
 ]
 defs.forEach(([render,title,source,rule,edge,test],i)=>page({id:'ADP'+(i+1),group:'ADAPT',title,role:'Visiting nurse',source,rule,edge,test,render}))
})();
