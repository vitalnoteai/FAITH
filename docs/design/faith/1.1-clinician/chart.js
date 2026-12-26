// Clinician record screens. Every event and draft here belongs to the PT-014 demo.
;(()=>{
  const strong=t=>'<div class="strong">'+t+'</div>'
  const sample=(title,body,button,key)=>()=>confirmDemo(title,body,button,()=>{
    state[key]=true
    refresh()
  })
  const track=(title,subtitle,tone='cyan')=>'<div style="border-left:4px solid var(--'+tone+');padding-left:14px">'+strong(title)+muted(subtitle)+'</div>'
  const event=(when,title,detail,tone='cyan')=>'<div style="display:grid;grid-template-columns:56px minmax(0,1fr);gap:10px"><b style="font-size:17px;font-variant-numeric:tabular-nums;color:var(--'+tone+')">'+when+'</b>'+track(title,detail,tone)+'</div>'
  const status=(name,detail)=>hint(name,detail,'mint')
  const patientQuote='“I want to feel comfortable walking out to my garden again.”'
  const followUp='What would you like to be able to do on the way to your garden?'
  const reviewQuestion='Which activity did you observe, and when did you observe it?'
  const correction='Eleanor prefers a morning visit. Her request applies to future therapy appointments.'
  const nonblank=(k,text)=>(state[k]??text).trim().length>0
  add('CL03','Episode timeline','Review what the team knew at a specific time on December 23.',()=>{
    const early=state.cutoff==='7:45 AM'
    return stack(
      choice('Dec 23 · Central time','cutoff',['7:45 AM','7:54 AM'],'7:54 AM'),
      card(
        ...(!early?[
          event('07:54','Nursing visit confirmed','Visit 1046 · 11 AM to noon','mint'),
          event('07:53','Mia confirmed','Scheduling permission verified.','mint'),
          event('07:49','J. Kim accepted','RN assignment · version 3'),
          event('07:46','Chart time changed','Previous time was 9 to 10 AM.','amber')]:[]),
        event('07:28','Therapy reminder sent','Awaiting a separate reply.'),
        event('07:10','Nursing time entered','9 to 10 AM · version 2')
      ),
      early?hint('Earlier snapshot','Confirmation was still pending at 7:45 AM.'):muted('Schedule history only. A confirmed visit still needs an arrival record.')
    )
  },'Compare visit times',()=>state.cutoff==='7:45 AM'
    ?confirmDemo('Visit 1046 · 7:45 AM','Only version 2 was on file. The requested window was 9 to 10 AM.','Return to timeline',()=>refresh())
    :confirmDemo('Visit 1046 · 7:54 AM','Version 2 requested 9 to 10 AM. Version 3 arrived at 7:46 AM and changed the window to 11 AM to noon.','Return to timeline',()=>refresh()),
    'Select 7:45 AM, then 7:54 AM. The later schedule and nursing confirmation appear only in the second snapshot.')

  add('CL04','Care plan','Record how Eleanor defines progress without replacing the active plan.',()=>stack(
    card(tag('Active plan · v4','mint'),'<div style="font-size:21px;font-weight:700;line-height:1.4">'+patientQuote+'</div>',muted('Eleanor · Dec 22 phone call')),
    area('Question for Eleanor','goalQuestion',followUp,3),
    section('Team review',
      row('Therapist','P. Lin, PT'),
      item('file','Schedule request','Order 286 · awaiting signature','CL06','amber')
    ),
    state.goalDraft?status('Proposal saved','Plan v4 remains active. Review the goal with Eleanor and the care team.'):muted('A proposal leaves the current plan in place.')
  ),'Save goal proposal',()=>{
    if(!nonblank('goalQuestion',followUp))return toast('Enter a question for Eleanor.')
    sample('Save a proposed goal?','This saves a local draft for team review. It does not change plan v4.','Save draft','goalDraft')()
  },'Save the goal proposal and reopen the plan. Keep v4 active and show who still needs to review the proposal.')

  add('CL05','OASIS review','Compare mobility evidence across settings and leave scoring with the assessor.',()=>stack(
    card(tag('Mobility · review open','amber'),
      track('Home visit · Dec 21','Eleanor reported walking indoors on her own.'),
      track('Therapy note · Dec 19','Staff documented help with a transfer in a different setting.','violet')),
    area('Question for the assessor','oasisText',reviewQuestion,3),
    state.oasisDraft?status('Question saved','Both dated entries are linked. The assessor still needs to review the response.'):muted('The activities and dates differ. Keep the original assessment response until the assessor reviews it.'),
    btn('View admission record','CL14')
  ),'Save assessor question',()=>{
    if(!nonblank('oasisText',reviewQuestion))return toast('Enter a question for the assessor.')
    sample('Save a question?','Attach both source entries to the question. No score or signed answer will change.','Save question','oasisDraft')()
  },'Inspect both dated observations. Save a question and confirm that the record contains no suggested assessment score.')

  add('CL06','Orders & signatures','Inspect the current therapy request and distinguish receipt from a verified signature.',()=>stack(
    card(tag('Signature pending','amber'),'<div class="large">Therapy visit time</div>',
      lead('Eleanor requested morning visits. The revised packet adds her preference and keeps the current frequency.'),
      muted('Order 286 · Version 2 · Episode 72')),
    section('Order history',
      row('Reviewer','D. Park'),
      row('Revised copy','8:05 AM'),
      row('First copy','7:40 AM'),
      item('calendar','Ordered frequency','Compare with completed visits','CL15')),
    muted('The prescriber signs in the source chart. The visit calendar has not changed.')
  ),'Compare order versions',()=>confirmDemo('Order 286','Version 1 omitted a preferred time. Version 2 adds mornings. A signature for version 1 cannot approve version 2.','Back to order',()=>refresh()),
    'Compare the packets. Leave the revised order unsigned and preserve the existing therapy schedule.')

  add('CL07','Medication review','Keep the medication list, patient report and actual use distinct.',()=>stack(
    card(tag('One discrepancy','amber'),'<div class="large">Medication B</div>',
      track('Discharge list · Dec 19','Listed on the hospital record.'),
      track('Agency chart · Dec 22','Marked inactive.','amber'),
      track('Patient report · Dec 23','Eleanor says she still takes it.','violet')),
    area('Question for D. Park','medQuestion','Which order is current for this medication?',2),
    state.medDraft?status('Review draft saved','The current order and patient report remain separate.'):muted('The active list stays unchanged until an authorized clinician reconciles the sources.'),
    btn('Review hospital return','CL17')
  ),'Prepare review request',()=>{
    if(!nonblank('medQuestion','Which order is current for this medication?'))return toast('Enter the discrepancy to review.')
    sample('Prepare a review request?','Attach the discharge list, current chart status and patient report. This draft stays in the demo.','Save draft','medDraft')()
  },'Save a clarification request. Do not mark the medication as reconciled or change the source list.')

  add('CL09','Source chart','Review a prior signed visit in the context of its original chart.',()=>stack(
    card(tag('Signed · read only','violet'),strong('Dec 21 · Visit 1031'),muted('J. Kim, RN · Signed version 6'),
      track('Signed note','“No time preference for therapy.”','amber'),
      track('Visit interview','“I’d like future visits in the morning.”')),
    hint('Different accounts','Review the original interview before preparing a correction.'),
    section('Linked records',item('file','Therapy order','Newer request · Dec 23','CL06'),
      item('calendar','Today’s schedule history','Visit 1046 · separate encounter','CL03'))
  ),'Prepare amendment','CL10','The signed December 21 visit remains read only. Its amendment must reference visit 1031, never today’s 1046.')

  add('CL10','Amendment draft','Prepare a dated proposal for an earlier signed note while retaining the original wording.',()=>stack(
    card(tag('Visit 1031 · Dec 21','violet'),
      track('Original note · v6','“No time preference for therapy.”','amber'),muted('J. Kim, RN · Original remains locked.')),
    area('Proposed clarification','amendText',correction,4),
    field('Reason for change','amendReason','Preference omitted in note'),
    state.amendSaved?status('Local draft saved','The signed original remains intact. No amendment was sent.'):muted('Submission requires a separate check in the source chart.'),
    btn('Compare with interview','CL09')
  ),'Review draft',()=>{
    if(!nonblank('amendText',correction)||!nonblank('amendReason','Preference omitted in note'))return toast('Enter a clarification and a reason.')
    sample('Visit 1031 · version 6','Keep the amendment draft with its original note reference. Save only to this demonstration.','Save draft','amendSaved')()
  },'Clear the reason and try to save. Restore it and save the proposal without modifying the original signed text.')

  add('CL11','Corrected result','Show the corrected result revision with a new review obligation.',()=>stack(
    hint('Review reopened','The lab corrected the collection time. The previous review applies only to the earlier report.','amber'),
    card(strong('Report EB-27 · Dec 22'),
      track('Current · version 2','Collection time corrected to 9:12 AM.','cyan'),
      track('Previous · version 1','Collection time recorded as 9:21 AM.','violet')),
    section('Responsibility',row('Current owner','J. Kim, RN'),row('Review','Open')),
    muted('Opening the correction preserves the open review. Only a verified disposition can close it.')
  ),'Inspect correction',()=>confirmDemo('Report EB-27 · v2','Source correction received Dec 23 at 9:40 AM. The revised collection time is 9:12 AM on Dec 22. J. Kim holds the review.','Back to result',()=>refresh()),
    'Open the correction and return. Version 2 stays under review with J. Kim, independent of the prior receipt.')

  add('CL13','Transition planning','Identify work that remains with the agency until the receiving service accepts it.',()=>stack(
    card(tag('Planning only','violet'),strong('Episode 72 · North branch'),lead('Eleanor wants a private call to discuss her next steps. Her daughter can arrange a time.')),
    section('Before transfer',
      item('file','Patient goals','Garden goal needs team review','CL04'),
      item('clock','Corrected result','EB-27 · J. Kim holds review','CL11','amber'),
      row('Receiver','Unassigned')),
    state.transitionDraft?status('Checklist saved','The episode is active. Transfer and discharge remain unconfirmed.'):muted('Review these items with A. Morgan, care manager. Open work stays with its current owner.')
  ),'Save planning checklist',sample('Save the checklist?','Record a local planning draft. The receiving service has not accepted a transfer.','Save checklist','transitionDraft'),
    'Save the checklist. Keep the current episode active, the receiver unassigned and the corrected result open.')

  add('CL14','Admission history','Revisit the admission evidence for the active episode and separate it from today’s visit.',()=>stack(
    card(tag('Episode 72 · prior record','mint'),strong('Initial assessment · Nov 30'),
      track('Referral packet · v2','Nursing and therapy requested.'),
      track('Home assessment','Eleanor requested private calls. Mia can assist with scheduling.','mint')),
    section('Follow-up records',
      item('home','Hospital return','Review the December transfer','CL17'),
      item('activity','Current assessment','Mobility evidence to clarify','CL05','amber'),
      item('file','Plan of care','Version 4 · active','CL04')),
    muted('The original admission is retained as history. Later updates have their own dates.')
  ),'Review current assessment','CL05','Open the current assessment from the admission history. Verify that no new admission or service start date is created.')

  add('CL15','Visit frequency','Compare ordered and verified nursing visits over time before preparing a renewal review.',()=>stack(
    card(tag('Order 214 · v3','cyan'),strong('Nursing · twice weekly'),
      ...[['Nov 30',2],['Dec 7',2],['Dec 14',1],['Dec 21',1]].map(([day,n])=>'<div style="display:grid;grid-template-columns:72px minmax(0,1fr) 56px;gap:10px;align-items:center"><span>'+day+'</span><div style="height:12px;border-radius:8px;background:var(--line)"><div style="height:100%;border-radius:8px;background:var(--'+(n===2?'mint':'cyan')+');width:'+n*50+'%"></div></div><b style="text-align:right">'+n+' of 2</b></div>'),
      muted('Verified visits by week. The current week is still open.')),
    hint('Dec 17 needs verification','A signed note has no matching visit receipt. Check the source before counting the visit.'),
    state.renewalDraft?status('Draft packet saved','The open check remains in the draft. No calendar change was made.'):section('Renewal',row('Review owner','A. Morgan'),row('Status','Draft only'))
  ),'Prepare renewal draft',sample('Prepare a draft?','Attach the current order and verified visits. Keep Dec 17 unresolved until staff confirm the source.','Save draft','renewalDraft'),
    'Review the week of Dec 14. Include just one verified occurrence and keep Dec 17 unresolved when preparing the draft.')

  const observations=[
    ['Dec 21','No entry','No measurement is available for this date. There is no inferred value.'],
    ['Dec 14','1.6 × 0.8 × 0.1','Visit 1024 · J. Kim, RN · 10:42 AM'],
    ['Dec 7','1.8 × 0.9 × 0.1','Visit 1018 · J. Kim, RN · 9:12 AM'],
    ['Nov 30','2.1 × 1.1 × 0.2','Visit 1009 · J. Kim, RN · 11:01 AM']
  ]
  add('CL16','Wound history','Inspect dated measurements at a single site while preserving gaps in the record.',()=>stack(
    card(tag('Site EB-1 · right ankle','cyan'),strong('Length × width × depth'),muted('Centimeters · ruler and probe'),
      '<svg width="100%" viewBox="0 0 290 114" role="img" aria-label="Length 2.1, 1.8 and 1.6 cm, followed by a missing observation" style="display:block;max-width:380px;margin:auto">'+
      '<path stroke="var(--line)" d="M8 28H208 M8 55H208 M8 82H208"/><path fill="none" stroke="var(--cyan)" stroke-width="3" d="M27 29L100 55L173 72"/>'+
      [[27,29,'2.1','Nov 30'],[100,55,'1.8','Dec 7'],[173,72,'1.6','Dec 14']].map(([x,y,t,day])=>'<circle cx="'+x+'" cy="'+y+'" r="5" fill="var(--cyan)"/><text x="'+x+'" y="'+(y-10)+'" font-size="18" fill="var(--ink)" text-anchor="middle" font-weight="700">'+t+'</text><text x="'+x+'" y="107" fill="var(--muted)" text-anchor="middle" font-size="16">'+day+'</text>').join('')+
      '<rect x="213" y="5" width="75" height="80" rx="8" fill="var(--amber)" opacity=".10"/><g fill="var(--amber)" font-size="16" text-anchor="middle"><text x="250" y="50">Missing</text><text x="250" y="107">Dec 21</text></g></svg>',
      muted('Length in centimeters over time.')),
    section('Source measurements',...observations.map(([date,value,detail],i)=>item(i?'file':'clock',date,i?value+' cm':value,()=>confirmDemo(date+' · right ankle',(i?value+' cm. ':'')+detail,'Back to history',()=>refresh()),i?'cyan':'amber')))
  ),'Review latest measurement',()=>confirmDemo('Dec 14 · Site EB-1','Length 1.6 cm, width 0.8 cm and depth 0.1 cm. Visit 1024. No later measurement is available.','Back to history',()=>refresh()),
    'Open Dec 21, then the latest available measurement. Show the gap before returning the Dec 14 result, without substituting zero.')

  add('CL17','Hospital return','Review the prior transfer and its associated follow-up in the correct episode.',()=>stack(
    card(tag('Episode 72 · history','cyan'),
      track('Dec 18 · Hospital admission','Transfer packet received.'),
      track('Dec 19 · Home discharge','Discharge summary and medication list received.'),
      track('Dec 21 · Services resumed','Signed home visit and agency receipt matched.','mint')),
    section('Still under review',
      item('file','Medication discrepancy','Compare all three sources','CL07','amber'),
      item('activity','Mobility assessment','Home and prior setting','CL05')),
    muted('New evidence after the return belongs to the same episode. Keep unresolved follow-up visible.')
  ),'Compare medications','CL07','Review the hospital return. Preserve both event dates and one active episode when opening the outstanding medication question.')
})();
