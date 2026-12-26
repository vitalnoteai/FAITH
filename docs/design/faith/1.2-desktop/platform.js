;(()=>{
// Drawings are self-contained, deterministic and independent of network assets.
const xPalette={fg:'#F2F8FF',muted:'#A4BDD3',grid:'#29465B',cyan:'#52DDFF',mint:'#59E8BA',amber:'#FFD188',red:'#FF9797',ink:'#091828'};
function xPlot(title,h,contents,w=690){
  return '<svg role="img" aria-label="'+title+'" viewBox="0 0 '+w+' '+h+'" style="display:block;width:100%;font-family:Inter,sans-serif;font-variant-numeric:tabular-nums"><title>'+title+'</title>'+contents+'</svg>';
}
function xLabel(x,y,t,c='fg',weight=400,size=14,align='start'){
  return '<text x="'+x+'" y="'+y+'" fill="'+xPalette[c]+'" font-size="'+size+'" font-weight="'+weight+'" text-anchor="'+align+'">'+t+'</text>';
}
function xLine(d,c='grid',weight=1,dash=false){
 return '<path d="'+d+'" fill="none" stroke="'+xPalette[c]+'" stroke-width="'+weight+'" stroke-linecap="round" stroke-linejoin="round" '+(dash?'stroke-dasharray="5 5"':'')+'/>';
}
function xBox(x,y,w,h,c='cyan',alpha=.10,r=8,outline=true){
 return '<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+r+'" fill="'+xPalette[c]+'" fill-opacity="'+alpha+'" '+(outline?'stroke="'+xPalette[c]+'" stroke-opacity=".55"':'')+'/>';
}
function xDot(x,y,c='cyan',r=5){return '<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+xPalette[c]+'"/>'}
function xWindow(){
 let s='';
 for(let i=0;i<=6;i++){
  const x=138+i*88;
  s+=xLabel(x,21,(12+Math.floor(i/2))+':'+(i%2?'30':'00'),'muted',400,17,'middle')+xLine('M'+x+' 31V174','grid',1,true)
 }
 for(let [j,t] of ['Visit 021','Visit 028','J. Kim, RN'].entries()) s+=xLabel(6,60+j*49,t,'fg',700,17)
 s+=xBox(314,37,176,34,'cyan')+xLabel(402,59,'13:00 – 14:00','cyan',700,17,'middle')
 s+=xBox(402,86,176,34,'mint')+xLabel(490,108,'13:30 – 14:30','mint',700,17,'middle')
 s+=xBox(314,135,88,34,'cyan')+xBox(490,135,88,34,'mint')+xBox(402,135,88,34,'amber',.2)+xLabel(446,157,'30 min','amber',700,17,'middle')
 s+=xLine('M402 36V175M490 36V175','amber',1.5,true)
 return xPlot('Two visits overlap between 13:30 and 14:00 for the same nurse',182,s,710)
}
function xFlow(){
 const steps=[[8,22,'Record refusal','Visiting nurse','mint'],[8,126,'Locate source','Chart author','cyan'],[268,126,'Verify attempt','Chart author','amber'],[518,22,'Assign follow-up','Care manager','mint'],[518,232,'Route exception','Owner missing','red']];
 let s=xLine('M90 84V119M85 113L90 119L95 113M172 157H260M254 152L260 157L254 162M432 157H474V53H510M504 48L510 53L504 58','muted',2);
 s+=xLine('M474 157V263H510M504 258L510 263L504 268','red',2,true);
 s+=xLabel(218,146,'Linked','muted',400,13,'middle')+xLabel(453,74,'Match','muted',400,13,'end')+xLabel(453,242,'Unknown','red',400,13,'end');
 for(let [x,y,t,d,c] of steps) s+=xBox(x,y,164,62,c)+xLabel(x+13,y+25,t,'fg',700,15)+xLabel(x+13,y+46,d,c,400,13);
 return xPlot('Process map from refusal to verification, handoff or restricted review',314,s)
}
const xArea={IN:'Intelligence',WF:'Workflows',AD:'Administration',AS:'Assurance'};
function board(id,title,role,path,purpose,action,tools,html,source,rule,edge,test,links,refs){
 add({id,area:xArea[id.slice(0,2)],title,role,path,purpose,action,tools,html,source,rule,edge,test,links,refs});
}
const T=(a,b='mint')=>tag(a,b),W=a=>T(a,'warn'),R=a=>T(a,'red'),C=a=>T(a,'cyan'),V=a=>T(a,'violet'),M=a=>T(a,'mute');
const data=(title,meta,heads,rows)=>flush(title,table(heads.split('|'),rows),meta);
const rows=(...arr)=>arr.map(e=>row(...e)).join('');
const lead=(name,value,detail,tone='cyan')=>'<div style="padding:15px 16px;background:var(--well);border:1px solid var(--line);border-radius:10px">'+
 '<div class="small muted">'+name+'</div><div style="font-size:21px;line-height:1.7;letter-spacing:-.5px;font-weight:700" class="'+tone+'">'+value+'</div><div class="small muted">'+detail+'</div></div>';
const step=(n,name,d,t='cyan')=>'<div style="display:flex;align-items:center;gap:14px;padding:7px 0"><div class="'+t+'" style="font-variant-numeric:tabular-nums;font-weight:700;width:36px;text-align:center;background:var(--well);padding:6px;border:1px solid var(--line);border-radius:10px">'+n+'</div>'+sub(name,d)+'</div>';
const route=(...stages)=>'<div style="display:flex;align-items:center;justify-content:space-between">'+stages.map(([t,l,c='cyan'])=>'<div style="display:flex;align-items:center;gap:9px">'+
'<span class="'+c+'">'+icon(c==='mint'?'check':c==='warn'?'clock':c==='red'?'alert':'arrow',20)+'</span>'+sub(t,l)+'</div>').join('<span class="muted">'+icon('chevron')+'</span>')+'</div>';
const lanes=(...ar)=>ar.map(([key,val,n,t='cyan'])=>'<div style="display:grid;grid-template-columns:130px 1fr 84px;gap:12px;align-items:center;min-height:42px"><span>'+key+'</span>'+progress(n,t)+'<span style="text-align:right" class="num '+t+'">'+val+'</span></div>').join('');
const meta=(a,b)=>'<div class="flex"><span class="small muted">'+a+'</span>'+b+'</div>';
function clockline(){
 const s=xLine('M70 32H622','grid',3)+[[70,'08:00','Review opened','mint'],[254,'09:30','Backup due','amber'],[438,'10:00','Payer start','cyan'],[622,'14:00','Visit window','muted']].map(([x,t,l,c])=>xDot(x,32,c,6)+xLabel(x,18,t,c,700,14,'middle')+xLabel(x,59,l,'fg',400,13,'middle')).join('');
 return xPlot('Case clock from review to visit with backup and latest payer start times',67,s);
}
board('IN01','Patient Digital Twin','Care manager','/intelligence/:case/twin',
'Compare observed evidence with patient needs and feasible pathways before committing the team.','Compare paths','History|Review evidence',
cols(1.86,1,
 data('Necessary state vs. current evidence',C('Case 014 · Dec 22 · 08:15'),'Dimension|Known now|Needed next|Finding',[
 ['Patient choice','Afternoon preferred','Confirm access',W('Open')],
 ['Clinical need','RN visit ordered','Plan review',C('14:00')],
 ['Staffing','No accepted RN','Qualified coverage',R('At risk')],
 ['Payer','Reply pending','Track determination',W('Pending')],
 ['Care delivered','Future visit','Verify outcome',M('Unknown')]])+
 panel('Decision checkpoints',clockline()+note('Parallel work','Start staffing and payer review together. A pending decision cannot change clinical priority.','cyan'),'North · CT'),
 panel('Compare pathways',stack(lead('Path A · Preserve continuity','Primary RN','Ask the assigned nurse to confirm availability.'),
 lead('Path B · Alternate coverage','Float RN','Check travel time and patient preference.','mint'),
 note('Shared constraint','Both paths depend on a safe arrival window and patient agreement.','warn')),V('Proposed'))+
 panel('Responsible team',rows(['Case lead','A. Morgan'],['Staffing','L. Ortiz'],['Payer backup',W('75 min')]))),
'Case 014 · plan r3, preference r2, schedule r8, payer inquiry r1',
'Compare paths against one revision. Preserve patient choices and keep payer evidence out of clinical ranking.',
'If staffing changes, expire both paths and recompute before a reviewer chooses.',
'Alter payer status alone. Clinical urgency stays unchanged and the payer row updates.','IN02 IN03 IN06','F05 F08 M05 M06 M07 M08 M12 M59 M71');

board('IN02','Evidence timeline','Clinical reviewer','/intelligence/:case/evidence',
'Establish what happened, when FAITH learned it and which conclusions depend on a disputed account.','Request clarification','Filter sources|Compare versions',
cols(1.85,1,
 data('Mara Cole · Dec 22 replay',W('Disputed'),'Event CT|Seen CT|Source|Evidence|State',[
 ['14:03','14:03','Check-in','Arrival logged',T('Observed')],
 ['14:18','14:21','RN event r1','Care declined',C('Reported')],
 ['14:26','14:26','Draft v5','Care completed',W('Copied text')],
 ['14:27','14:27','Review r1','Accounts differ',R('Open')],
 ['14:29','14:30','Assignment','Review accepted',T('Owned')]])+
 panel('Records in conflict',grid(2,lead('RN event · attempt 1','Declined','Retain the patient’s choice.','mint'),lead('Unsigned draft · v5','Completed','Copied from a previous note.','warn'))),
 panel('Source inspector',rows(['Episode','E-014'],['Order','O-74 · r3'],['Site','W2 · left'],['Attempt','A-01'],['Draft author','J. Kim, RN'],['Signature',W('Unsigned')]),C('E-26'))+
 panel('Neutral clarification',stack(field('Send to','Chart author · J. Kim'),note('Question','What occurred at this site and time? If there was another attempt, please identify it separately.')))),
'Visit, order, site, attempt, authored time, observation time and receipt time',
'Ask the note author to resolve the mismatch. Preserve the original event and both timestamps.',
'A signed note requires an amendment route. Disable edits to the signed text.',
'Introduce a verified later attempt. Keep the original refusal visible beside the new outcome.','IN01 IN04 CL08','F03 F05 M04 M05 M08 M35 M57 M66 M67 M68');

board('IN03','Dependency matrix','Operations analyst','/intelligence/matrix',
'Identify dependencies that only emerge when patient, staffing and travel constraints combine.','Simulate change','Dimensions|Freeze snapshot',
cols(1.85,1,
 panel('Shared nurse assignment',xWindow(),C('North · scenario 08'))+
 data('Directed impacts',M('4 dependencies'),'From|To|Relationship|Effect',[
 ['Visit 021','J. Kim','Reserves 60 min',T('Feasible alone')],
 ['Visit 028','J. Kim','Reserves 60 min',T('Feasible alone')],
 ['Both visits','Coverage','Overlaps by 30 min',R('Conflict')],
 ['Travel','Next start','Adds 20 min',W('Recheck')]]),
 panel('Joint constraint',stack(lead('Earliest second start','14:20 CT','14:00 finish plus 20 minutes of travel.','warn'),
 rows(['Conflict','50 min total'],['Nurse','J. Kim'],['Confidence',T('Schedule verified')],['Travel input',W('Estimated')]),note('Unresolved choice','Confirm another nurse or ask about a later window. Keep current visits intact.','warn')))+
 panel('Impact scope',row('Visits 021 · 028','L. Ortiz'))),
'Scenario 08 · shift roster r8, visit windows r2, travel estimate r1',
'Run the change across all affected bookings, including travel. Show the direction of each effect.',
'An absent travel estimate makes joint feasibility unknown. Request a local estimate.',
'Book each visit independently and then together. Flag the overlap only on the joint evaluation.','IN06 IN01','F08 M10 M14 M49 M54 M63 M64 M65 M71');

board('IN04','Gap closure review','Care manager','/intelligence/gaps/:id',
'Separate the smallest valid chart correction from the care or operational work that still needs verification.','Assign reassessment','Evidence|Decision history',
panel('Universal Gap Intelligence',route(['Intake','14:27 · r1','mint'],['Clarified','14:41 · r2','mint'],['Verified','14:50 · r2','mint'],['Correction','15:04 · r3','warn'],['Reopened','15:05 · r3','red']),R('G-41 · Reopened'))+
cols(1.8,1,
 data('Closure requirements',C('Case 014'),'Workstream|Prior conclusion|Current evidence|Status',[
 ['Record','Draft clarified','Site identifier revised',R('Recheck')],
 ['Care','Refusal retained','No second attempt',W('Follow-up')],
 ['Handoff','Recipient accepted','Same covering RN',T('Held')],
 ['Claim support','Item excluded','No verified change',M('Excluded')]])+
 panel('Minimum closure steps',grid(2,lead('Evidence · MEC','Verify site','Match the event to the corrected wound ID.'),lead('State · MSC','Confirm follow-up','Verify the patient’s agreed next step.','mint'))),
 panel('Reassignment',stack(field('Current holder','A. Morgan · care manager'),field('Review with','J. Kim · chart author'),field('Recheck by','15:30 CT · Dec 22'),note('Version changed','Earlier verification remains in history. The corrected site invalidates that decision for this revision.','warn')),W('r3'))),
'G-41 · event revision, closure evidence, dependency index, current holder',
'Create a new review on the corrected site and preserve the current owner until a successor accepts.',
'A late acknowledgment of r2 cannot dismiss r3. Route to the current revision.',
'Replay the correction twice. One review opens and the financial item remains excluded.','IN02 WF05 CL10','F05 F08 M09 M15 M16 M31 M37 M38 M50 M51 M58 M69 M70');

board('IN05','Discovery review','Improvement lead','/intelligence/discoveries/:id',
'Check whether an apparent improvement survives case-mix adjustment and transfers without shifting work.','Design replication','Compare cohorts|Revision log',
cols(1.8,1,
 panel('Call-ahead pilot · minutes per referral',grid(2,lead('Baseline · 80 referrals','24 minutes','18 intake + 6 field'),lead('Pilot · 80 referrals','25 minutes','12 intake + 13 field','warn'))+
 lanes(['Intake before','18 min',75],['Intake after','12 min',50,'mint'],['Field before','6 min',25],['Field after','13 min',54.17,'warn']),V('Association'))+
 data('Transfer checks',M('North → East'),'Question|Evidence|Finding',[
 ['Comparable referrals?','Complexity not matched',W('Adjust')],
 ['Earlier handoff?','Mean 18 to 12 min',T('Local signal')],
 ['Net workload lower?','Mean total rises by 1 min',R('No')]]),
 panel('Replication plan',stack(field('Matched group','East · new referrals'),field('Window','4 weeks after rollout'),field('Balancing measure','Field time per referral'),note('Candidate relationship','Earlier intake may transfer verification work to nurses. Test against case mix and missing time logs.','warn')),C('Draft'))+
 panel('Decision',rows(['Owner','Quality lead'],['Cross-site use',W('Await review')]))),
'Study D-12 · time logs, eligibility, case mix, missing logs and follow-up',
'Save a proposed holdout cohort, balancing measure, review owner and retirement criteria before replay.',
'Unmatched groups stay exploratory. Do not recommend an enterprise policy change.',
'Reduce intake effort by 6 minutes but add 7 in the field. Show the net increase of 1.','IN06 AS02','F07 F09 M20 M26 M29 M40 M41 M47 M48 M52');

board('IN06','Scenario comparison','Planning lead','/intelligence/scenarios/:id',
'Preview feasible capacity choices, inspect displaced work and compare a prior forecast with its outcome.','Save scenario','Reset|Compare versions',
cols(1,2,
 panel('Scenario inputs',stack(field('Baseline','North · 08:15 CT'),field('Additional coverage','1 qualified float RN'),field('Travel assumption','20 min between visits'),field('Priority set','Open · no weights assigned')),V('Sandbox'))+
 panel('Constraints',rows(['Patient choices',T('Preserve')],['Clinical authority',T('Required')],['Writes',M('Disabled')])) ,
 data('Potential effects · one shift',C('48 visits'),'Outcome|Current|Float RN|Move windows',[
 ['Staffed visits','42','46','44'],
 ['Unstaffed visits','6','2','4'],
 ['Primary RN retained','39','39','41'],
 ['Patient calls needed','0','4','3'],
 ['Additional travel','0 min','80 min','40 min'],
 ['Qualification check',M('Baseline'),W('Pending'),W('Pending')]])+
 panel('Previous simulation · S-11',route(['Forecast','45 staffed'],['Observed','43 staffed','mint'],['Variance','2 fewer','warn'])+note('Reason to rerun','Two appointments changed after the input snapshot. Recalculate before extending the plan.','warn'),'Dec 22')),
'Scenario S-12 · frozen schedule, capacity, travel assumptions and constraints',
'Persist the scenario, baseline and uncertainties separately from bookings. Keep objectives editable.',
'Invalidate comparisons after a roster revision. Require a fresh snapshot to continue.',
'Change the simulated float count. No assignment, message or external request is created.','IN03 IN05','F08 F09 F11 M12 M13 M14 M24 M25 M30 M54 M55');
board('WF01','Workflow library','Workflow designer','/workflows',
'Trace a local procedure to its governing framework, organizational overrides and deployed revisions.','Create draft','Import|Filters',
cols(1.85,1,
 data('Home health procedures',C('North · 6 workflows'),'Name|Framework|Revision|Mode',[
 [sub('Visit follow-up','Clinical services'),'Encounter','r4',W('Conflict')],
 [sub('Referral intake','Admissions'),'Intake','r8',T('Guidance')],
 [sub('Supply request','Care coordination'),'Fulfillment','r3',V('Simulation')],
 [sub('Visit confirmation','Scheduling'),'Communications','r7',T('Guidance')],
 [sub('Payer response','Authorizations'),'Revenue','r2',M('Draft')],
 [sub('Coverage transfer','Operations'),'Handoff','r6',C('Observe')]])+
 panel('New procedure',grid(3,btn('Use framework'),btn('Upload source'),btn('Record task'))),
 panel('Visit follow-up',step('01','Agency framework · r6','Proof of each attempt required','mint')+step('02','North branch · r3','Covering nurse receives alerts','mint')+step('03','Visit procedure · r4','Unowned exception branch','warn')+step('04','Case binding','Awaiting design approval','red'),W('r4 draft'))+
 panel('Parent revision impact',rows(['Affected maps','3'],['Active cases','8'],['Release',R('Blocked')])+note('Pinned version','Active cases keep r3 pending a reviewed migration.','cyan'))),
'Framework, branch override, procedure, scope, release and active instances',
'Create a child draft with inherited constraints and a named exception authority.',
'On parent revision, show affected procedures and keep active cases bound to their prior release.',
'Change a mandatory step in the parent. Local overrides cannot remove it without an authorized review.','WF02 WF03 WF05','F04 F11 M17 M18 M43');

function clip(){
 let s=xLine('M32 55H651','muted',2);
 const points=[[32,'00:00'],[158,'00:12'],[284,'00:24'],[410,'00:36'],[536,'00:48'],[651,'00:59']];
 for(let [x,l] of points) s+=xLabel(x,82,l,'muted',400,13,'middle')+xLine('M'+x+' 50v11','muted');
 for(let [x,v,c] of [[158,'Open evidence','mint'],[473,'Copy','red'],[641,'Handoff','mint']]) s+=xLine('M'+x+' 29V54',c)+xDot(x,55,c,6)+xLabel(x,21,v,c,700,14,'middle');
 s+=xBox(468,36,41,26,'red',.15,3);
 return xPlot('Training clip with rejected copy action at 42 seconds and handoff at 58 seconds',93,s);
}
board('WF02','Source intake','Workflow designer','/workflows/:id/sources',
'Review a policy, process map or training capture before accepting any observed step as a proposal.','Review anchors','New source|Permissions',
cols(1.9,1,
 data('Evidence locker',M('Restricted'),'Source|Anchor|Scope|Review',[
 ['Agency flowchart','Shape F3','Visit follow-up',T('Parsed')],
 ['Policy · r6','Clause 4','Documentation',T('Reviewed')],
 ['Demonstration','00:42 – 00:45','Training only',W('Conflict')],
 ['Map scan','Page 2','Unknown branch',R('Quarantined')]])+
 panel('Demonstration · clip 03',stack(clip(),route(['00:12','Open chart','mint'],['00:42','Copy text','red'],['00:58','Prepare handoff','mint']),note('Observed shortcut','Copying a prior completion cannot verify a new attempt. Preserve the clip for review only.','warn')),C('00:42 / 00:59')) ,
 panel('Capture controls',rows(['Training profile',T('Isolated')],['Permission receipt','PR-77'],['Redaction review',T('Passed')],['Audio',M('Off')],['Model training',R('Denied')],['Retention review','Jan 6']),'Clip 03')+
 panel('Import settings',stack(field('Input type','Map, SOP or training clip'),field('Source language','English · US'),btn('Choose local file')))),
'Map node, clause, clip frame, consent receipt and scan result',
'Open the exact anchor after scope and redaction checks. Require a reviewer to classify each extracted step.',
'Missing permissions or unreadable branches quarantine the affected source. Offer manual modeling.',
'Revoke clip permission before extraction. No clip, transcript or derived step reaches the map.','WF01 WF03 AD08','F03 F11 M03 M17 M35 M44');

board('WF03','Workflow editor','Clinical designer','/workflows/:id/design',
'Resolve disagreements between the agency map and observed work without changing a running case.','Assign owner','List view|Compare r3',
cols(1.92,1,
 panel('Visit follow-up · draft r4',xFlow(),meta('100%',btn('Add step')))+
 data('Source decisions',C('3 anchors'),'Anchor|Observed or required|Decision',[
 ['F3','Retain refusal',T('Keep')],['Clip · 00:42','Copy completion',R('Reject')],['Policy · §4','Current attempt proof',C('Require')]]),
 panel('Step inspector',stack(field('Step','Route exception'),field('Condition','Attempt cannot be matched'),field('Required proof','Site, order and attempt ID'),field('Reviewer','Select qualified role'),note('Publication blocked','Assign an exception owner and define an alternate route when the primary reviewer is unavailable.','warn')),R('Unassigned'))+
 panel('Editing',meta('Saved as draft',btn('Undo')))),
'Procedure r4, rule r6, source anchors, required inputs and exception routes',
'Bind the unknown branch to an authorized owner and backup. Save a new revision, then require replay.',
'If a reviewer edits the same step, show both revisions and require an explicit merge.',
'Remove the owner from the unknown branch. Publication is blocked in both map and list modes.','WF02 WF04','F04 F11 M17 M18 M34 M36');

board('WF04','Workflow replay','Release reviewer','/workflows/:id/replay',
'Challenge an isolated draft with a copied action, unknown identity, a late trigger and changed evidence.','Run selected tests','View fixtures|Compare runs',
stats(['Fixture set','6 cases','Visit follow-up · r5','cyan'],['Expected','4 / 6','Behavior matched','mint'],['Unexpected','1 case','Owner missing','red'],['Unclear','1 case','Source withheld','warn'])+
cols(1.86,1,
 data('Replay 004 · acceptance cases',R('Promotion held'),'Fixture|Expected|Observed|Result',[
 ['First refusal','Preserve event','Preserved',T('Pass')],['Copied text','Reject closure','Rejected',T('Pass')],['Late trigger','Single duty','One duty',T('Pass')],['Unknown identity','Restricted owner','Unassigned',R('Failed')],['Amended result','Reopen','Reopened',T('Pass')],['No source','Abstain','Trace absent',W('Unclear')]])+
 panel('Next release',route(['Replay','Held','warn'],['Sign-off','Pending'],['Scope','North only'])),
 panel('Failure trace',stack(step('01','Load case · 014','Identity unresolved','mint')+step('02','Branch · unknown','Restricted route selected','mint')+step('03','Resolve owner','No backup on night shift','red'),note('Fix required','Define after-hours ownership. Replay every prior failure before submitting the candidate.','warn'),btn('Open failed step')),M('Case 04'))),
'Fixture set, process digest, expected outcomes, execution trace and reviewer',
'Reproduce the frozen fixture set in isolation. Keep each failed attempt and the resolved input versions.',
'Require fresh approval if any tested revision changes. Keep incomplete traces inconclusive.',
'Replay a duplicate trigger after revision change. The same obligation must retain a single instance.','WF03 WF05 AS02','F11 F12 M13 M19 M46');

board('WF05','Active procedure','Care coordinator','/workflows/runs/:run',
'Identify the accountable person, current attempt, expiry and permitted action for a running handoff.','Prepare handoff','View map|Event history',
panel('Visit follow-up · instance 813',route(['Started','14:18','mint'],['Mismatch','14:27','mint'],['Review','14:30','mint'],['Handoff','Await acceptance','warn'],['Outcome','Unverified']),'Case 014 · release r3')+
cols(1.78,1,
 data('Parallel duties',W('Future step held'),'Duty|Current owner|Mode|State',[
 ['Review event','J. Kim','Guide',T('Accepted')],['Clarify draft','Chart author','Prepare',C('In review')],['Assign follow-up','A. Morgan','Propose',W('Pending')],['External change','Records lead','Restricted',R('Blocked')],['Verify outcome','Care manager','Review',M('Waiting')]])+
 panel('Current obligation',note('Coverage remains active','A. Morgan holds responsibility until the receiving clinician confirms. An expired offer routes to the backup.','warn')) ,
 panel('Transfer request',stack(field('Receiving role','Covering RN · North'),field('Acceptance by','15:00 CT'),field('Fallback','On-call supervisor'),rows(['Duty','D-871 · r6'],['Attempt','2'],['Proof',W('Await receipt')])),C('Draft'))),
'Workflow instance, duty revision, attempt ID, role binding and receipt IDs',
'Prepare a scoped transfer against the current revision. Keep acknowledgment and actual outcome separate.',
'On timeout, route to the designated backup without releasing the current holder.',
'Accept a superseded offer during a shift change. Reject the stale transfer and show the current owner.','WF01 IN04 AD06','F10 F11 M18 M19 M36 M37 M58 M70');
board('AD01','Organization settings','Agency administrator','/admin/organization',
'Provision a branch, service lines and responsibility chains while preserving tenant and site boundaries.','Review changes','History|Organization map',
cols(1.12,1,
 panel('North branch',stack(grid(2,field('Agency','Agency 01'),field('Site code','NORTH')),grid(2,field('Local time','America / Chicago'),field('Default language','English · US')),field('Care programs','Home health · RN, PT, OT, MSW, HHA'),field('Directory source','Workforce directory · read only')),C('Branch 01'))+
 data('Escalation chain',btn('Edit chain'),'Duty|Primary|Backup',[
 ['Visit gap','Care manager','On-call RN'],['Unmatched chart','Records lead','Privacy lead'],['Source delay','Interface lead','Operations']]),
 panel('Capability scope',rows(['Shared directory',T('Linked')],['Standalone view',C('Preview')],['Embedded handoff',W('Review')],['External write',M('Off')],['Service accounts',M('0 active')]),'Sandbox')+
 panel('Change impact',stack(grid(2,lead('Affected roles','6 roles','North only'),lead('Shared services','2 feeds','Check scope','warn')),note('Access stays separate','Saving a branch configuration cannot grant access to patient records.')))),
'Agency ID, site profile revision, service roster and local escalation policy',
'Preview a branch revision with affected users, service permissions and fallback owners before saving.',
'A missing backup or overlapping duty prevents activation. Keep the last verified chain.',
'Change the branch default without a role grant. Confirm patient visibility is unchanged.','AD02 AD03 AD09','F01 F10 F12 M32 M36 M43 M44');

board('AD02','Access and delegation','Access administrator','/admin/access/:role',
'Separate record visibility, drafting, assignment and transmission permissions by purpose and relationship.','Test access','Role history|New role',
cols(1.9,1,
 data('Effective privileges · scheduling',C('Policy r8'),'Resource|Read|Prepare|Commit|Send',[
 ['Visit window',T('Allow'),T('Allow'),W('Review'),M('No')],
 ['Agency text',T('Allow'),T('Allow'),M('No'),W('Review')],
 ['Clinical note',M('No'),M('No'),M('No'),M('No')],
 ['Proxy scope',C('Limited'),M('No'),M('No'),M('No')],
 ['Claim details',M('No'),M('No'),M('No'),M('No')],
 ['Work assignment',T('Allow'),T('Allow'),W('Review'),M('No')]])+
 panel('Decision preview',route(['L. Ortiz','Scheduler'],['PT-014','Visit only'],['Chart text','Denied','red'])),
 panel('Simulate request',stack(field('Purpose','Schedule visit'),field('Relationship','Assigned branch · active'),field('Resource','Clinical note'),field('Action','View note text'),note('Denied · P8.14','This role can see the visit window. Note text stays hidden in previews, search and exports.','warn')),btn('Reset'))+
 panel('Delegation',rows(['Temporary grants','None'],['Review date','Jan 7']))),
'Principal, tenant, active relationship, resource, purpose, policy and expiry',
'Evaluate the selected request without applying a grant. Report the narrowest supported scope.',
'Revocation invalidates inherited previews, cached counts and queued exports.',
'Revoke a temporary grant before export delivery. Deny retrieval even if the request was queued.','AD01 AD08 AS04','F03 F10 F12 M36 M43 M44');

board('AD03','Integration health','Interface lead','/admin/connections',
'Locate missing records even when a sender appears healthy by reconciling independent source totals.','Reconcile sources','Refresh|Profiles',
stats(['Expected census','150','Independent roster','cyan'],['Matched','149','Unique patient IDs','mint'],['Missing','1','Care feed review','warn'],['Oldest delay','2h 05m','Claims since 06:10','red'])+
cols(1.95,1,
 data('Universal Healthcare Interface',C('Test profiles'),'Source|Direction|Last seen|Status|Owner',[
 ['HCHB','Read','08:13',W('1 missing'),'Records'],['Forcura','Read','08:09',T('Matched'),'Intake'],['Hospital feed','Read','08:12',T('Matched'),'Referral'],['Schedule','Read','08:02',T('Matched'),'Scheduling'],['Claims','Read','06:10',R('Stale'),'Finance'],['Agency line','Test','08:14',C('Simulated'),'Operations']])+
 panel('Profile limits',meta('Synthetic traffic · partner capabilities unverified',btn('Inspect profile'))),
 panel('Roster discrepancy',stack(lead('Independent check · C-18','149 of 150','Missing from HCHB fixture.','warn'),note('One record absent','Validate the roster and source extracts before acting on coverage totals.','warn'),rows(['Last full match','07:30'],['Assigned','Records lead'],['Next check','08:30']),btn('Open missing row')),W('Open'))),
'Site profile r2, independent census, source control totals and receipt times',
'Compare distinct identities and expected services to an independent roster. Open one review per missing duty.',
'If the roster is stale, show unknown coverage and retain the last reliable snapshot time.',
'Drop all events for one service while heartbeats continue. The independent check still detects the gap.','AD04 AD05 AS03','F03 F12 M01 M02 M04 M11 M39');

board('AD04','Connection profile','Integration engineer','/admin/connections/:id',
'Define supported data direction, mapping, freshness and fallback for a specific source revision.','Validate fixture','Inspect schema|Profile log',
cols(1.82,1,
 panel('HCHB · encounter profile',stack(grid(2,field('Environment','Synthetic fixture'),field('Source revision','HH-E · 03')),grid(2,field('Direction','Read only'),field('Expected interval','15 min · proposed'))),C('Draft mapping'))+
 data('Field mapping',btn('Add mapping'),'Local key|FAITH field|Constraint|Check',[
 ['visit_key','Visit.id','Scoped unique',T('Pass')],
 ['pat_id','Patient.sourceId','Tenant bound',T('Pass')],
 ['v_time','Event.at','Offset required',W('Review')],
 ['kind','Visit.type','Mapped code',T('Pass')],
 ['rev','Event.revision','Increasing',T('Pass')]]),
 panel('Capability evidence',rows(['Original code',T('Retained')],['Scoped launch',W('Unproven')],['Unsigned draft',M('Unavailable')],['External writes',R('Disabled')],['Agreement',W('Unverified')]),'Site 01')+
 panel('Rejected example',stack(lead('v_time · local timestamp','01:30','UTC offset absent on clock change.','warn'),note('Route to review','Preserve the raw value and request its offset. Do not infer event order.','warn')))),
'Source revision, field map, raw units, allowed direction and partner proof',
'Validate identity, units, time offset and version order against fixtures. Show rejected rows with reasons.',
'When draft access is unavailable, offer review at the first supported stage.',
'Submit the same local time with two offsets. Preserve both events and order by instant.','AD03 AD06 AS02','F03 M01 M02 M03 M08 M35');

board('AD05','Identity conflict','Records steward','/admin/identity/:review',
'Contain a suspected wrong-person link, preserve evidence and inventory affected downstream records.','Request second review','View originals|Impact log',
cols(1.87,1,
 data('Source comparison',R('Link on hold'),'Attribute|Referral 631|Episode 480|Match',[
 ['Source identifier','R-631','E-480',M('Different systems')],['Initials','R. J.','R. J.',C('Same')],['Birth month','May','March',R('Conflict')],['Contact suffix','•• 0482','•• 0482',W('Shared')],['Order reference','O-043','O-048',R('Conflict')]])+
 panel('Downstream impact',grid(3,lead('In review','2 notes','Records lead'),lead('Held','1 message','Agency line','warn'),lead('Recheck','1 claim','Finance','warn'))),
 panel('Resolution path',step('1','Quarantine link','Preserve originals and pending effects.','mint')+step('2','Obtain independent proof','Different sources must confirm the link.','warn')+step('3','Review split','Rebuild only supported associations.')+step('4','Verify consequences','Recheck recipients, exports and tasks.'),M('ID-83'))+
 panel('Route for review',stack(field('Second reviewer','Independent records steward'),note('Care continuity','Use the verified alternate contact route while this association is disputed.','warn')))),
'Scoped source IDs, identity assertions, pending effects and lineage graph',
'Request independent review of the disputed link. Keep downstream effects paused pending resolution.',
'If an export already left the system, include the recipient and open a separate privacy review.',
'Split a mistaken match. Preserve disputed evidence and require explicit repair for every affected record.','AD03 AD08 AS04','F03 F05 M04 M14 M35 M44');

board('AD06','Delivery reconciliation','Interface lead','/admin/effects/:intent',
'Determine whether an external action took effect before allowing a second attempt.','Check destination','Show payload|Activity log',
panel('Agency schedule · operation OP-921',route(['Prepared','08:03:22','mint'],['Approved','08:03:40','mint'],['Dispatched','08:04:01','mint'],['Receipt','Lost reply','warn'],['Effect','Unknown','red']),W('Test receiver'))+
cols(1.85,1,
 data('Attempt history',M('One intent'),'Time CT|Attempt|Observation|Decision',[
 ['08:04:01','A-01','Receiver accepted request',C('In transit')],['08:04:21','A-01','Response timed out',W('Unknown')],['08:08:34','Lookup','No posted change',M('Wait')],['08:12:05','A-02','Duplicate intent',R('Blocked')]])+
 panel('Retry eligibility',rows(['Receiver prevents duplicates',M('Unverified')],['Prior command cannot arrive',M('Unverified')],['Conditional write',M('Unsupported')])),
 panel('Resolution owner',stack(lead('Delivery status','Outcome unknown','Schedule fixture · revision 8','warn'),field('Assigned to','Interface lead'),field('Next inquiry','08:20 CT'),note('Resend disabled','The first request may still complete. Confirm a final result at the destination before retrying.','warn')),R('Held'))),
'Intent ID, target r8, idempotency scope, dispatch attempt and receiver receipt',
'Query the receiver without resending. Link its final response to the original intent and current revision.',
'An empty lookup alone cannot release a retry. Preserve uncertainty and assign reconciliation.',
'Deliver a delayed success after a timeout. Verify one confirmed effect across two devices.','AD04 AS03 AS04','F03 F11 M19 M36 M37 M38');

board('AD07','Governing sources','Compliance lead','/admin/obligations/:id',
'Distinguish an effective requirement from a proposal and plan who must verify the resulting change.','Preview impact','View source|Change log',
cols(1.82,1,
 data('Applicability register',C('Training sources'),'Authority|Scope|Effective|Disposition',[
 ['Participation rule','Federal','Unverified',W('Review')],
 ['Program guidance','Medicaid','Unverified',M('Reference')],
 ['State authority','Site 01','Unverified',W('Review')],
 ['Payer term','Plan B','Jan 1',V('Proposed')],
 ['Local policy §4','North','Dec 1',T('Fixture active')],
 ['Local policy §4b','North','Jan 5',C('Scheduled')]])+
 panel('Readiness timeline',route(['Review','Dec 23','mint'],['Brief staff','Jan 2'],['Effective','Jan 5'],['Verify','Jan 12'])),
 panel('Local policy · §4b',stack(field('Subject','Visit handoff evidence'),field('Version','r7 · supersedes r6'),field('Exception authority','Clinical governance'),rows(['Affected roles','3'],['Procedures','2'],['Open cases','8']),note('Check actual results','Sample handoffs after activation. Compare accepted transfers and missed responses against the prior period.')),C('Draft plan'))),
'Training register · source version, clause, authority, site and valid dates',
'Preview affected cases and role-specific duties using the selected effective date and scope.',
'Competing authorities require documented review. Leave the previous supported rule visible.',
'Advance the test clock past a proposal date. Only an approved, applicable revision changes behavior.','WF01 AS02 AS05','F04 M06 M08 M36 M39');

board('AD08','Rights and consent','Privacy officer','/admin/rights/:request',
'Respect a scheduling-only proxy relationship and trace a revoked permission through pending communications.','Review restrictions','Request log|New request',
cols(1.82,1,
 data('Eleanor Brooks · PT-014',C('Proxy · Mia'),'Purpose|Channel|Current scope|Effect',[
 ['Visit timing','Verified link',T('Permitted'),'Window only'],
 ['Clinical notes','Portal',R('Denied'),'Hidden'],
 ['Account detail','Portal',R('Denied'),'Hidden'],
 ['Agency text','SMS',W('Revoked'),'Stop queued SMS'],
 ['Record request','Secure copy',M('Review'),'Verify authority']])+
 panel('Revocation replay',route(['Scope r3','08:00','mint'],['SMS queued','08:10','mint'],['Withdrawn','08:12','warn'],['Send held','08:13','red'])+note('Scope is specific','Patient preferences and other authorized channels remain separate.','cyan')),
 panel('Request R-18',stack(field('Request type','Change contact preference'),field('Requester','Verified proxy · own number'),field('Purpose','Scheduling updates'),field('Alternative','Verified scheduling link'),note('Limit disclosure','Confirm authority again before preparing a copy, responding to an amendment or releasing information.','warn')),V('Test replay'))),
'Proxy relationship, purpose, consent version, channel and pending messages',
'Review rights by channel and purpose. Apply withdrawal to all dependent queued effects and retain the receipt.',
'If identity cannot be verified, hold disclosure and route to privacy staff.',
'Withdraw SMS permission after enqueue. The SMS stays blocked while the authorized link retains timing only.','AD02 AS04 CM01','F03 F10 M36 M44 M60 M61');

board('AD09','Migration review','Implementation lead','/admin/migrations/:run',
'Verify imported cohorts, unresolved duties and historical comparisons before switching a branch.','Run comparison','Mapping|Export exceptions',
cols(1.86,1,
 panel('Dry run · batch 17',lanes(['Patients','150 / 150',100,'mint'],['Visit links','47 / 48',97.9,'warn'],['Open duties','18 / 18',100,'mint'],['Report series','10 / 12',83.3,'warn'],['Access grants','0 / 8',0,'warn']),V('Isolated'))+
 data('Unresolved items',R('Cutover held'),'Item|Difference|Owner|Action',[
 ['Visit 1041','Source ID mismatch','Records',btn('Review')],['Trend 08','Exclusions differ','Quality',btn('Compare')],['Trend 11','Window changed','Quality',btn('Compare')],['User grants','Reauthorize locally','Access lead',btn('Assign')]]),
 panel('Transition plan',step('1','Snapshot prior system','Freeze definitions and time boundaries.','mint')+step('2','Reconcile parallel runs','Resolve differences by owner.','warn')+step('3','Confirm continuity','Check alerts and pending obligations.')+step('4','Review cutover','Authorize a bounded site and scope.'))+
 panel('Fallback',stack(field('Restore point','Snapshot 17 · 06:00 CT'),note('Rollback route','Keep prior workflows available until reconciliation is signed.','warn')))),
'Import snapshot, source totals, report definitions, unresolved work and grants',
'Compare source and imported IDs against the same cut time. Route each exception to a named owner.',
'Unresolved active duties or missing grants block cutover and preserve the previous service.',
'Replay a partial batch twice. Verify one imported duty per source identity and no copied privilege.','AD01 AD05 AS05','F01 F02 F12 M04 M43 M46');

board('AD10','Support case','Support coordinator','/admin/support/:case',
'Prepare a minimal incident report, route the case and track restoration without exposing patient data.','Preview support case','Known issues|History',
cols(1.48,1,
 panel('Report an issue',stack(grid(2,field('Category','Integration delay'),field('Impact','One branch · reports delayed')),field('Summary','Claims snapshot stopped advancing at 06:10 CT'),field('Steps observed','Refresh source status and compare the last receipt.'),grid(2,field('Support owner','Interface team'),field('Callback','Agency operations line'))),M('Draft'))+
 panel('Response plan',route(['Triage','08:15','mint'],['Update','08:45','warn'],['Restore','Unverified'],['Check','Pending']),'CT'),
 panel('Included diagnostics',rows(['Build and service version',T('Include')],['Request reference',T('Include')],['Synthetic event count',T('Include')],['Chart contents',M('Exclude')],['Credentials',M('Exclude')],['Screenshots',M('Exclude')]))+
 panel('Case access',stack(note('Restricted by default','Any support session requires separate approval, a defined duration and an access record.','warn'),btn('View redacted packet')))),
'Service version, incident scope, sanitized diagnostics and support entitlement',
'Render the redacted packet and destination for review. Sending requires a separate authorized action.',
'If sensitive content is detected, block submission and retain a local editable draft.',
'Insert a patient identifier in the summary. Block release and highlight the field requiring redaction.','AD03 AS03 AS06','F02 F12 M43 M44 M45');
board('AS01','Mechanism workbench','Research lead','/assurance/mechanisms/:id',
'Track founder decisions, dependency status, experiments and unresolved limits without conflating evidence.','Inspect experiment','Dependencies|History',
stats(['Mechanisms','71','Register snapshot','cyan'],['Bounded approval','1','M01 only','mint'],['Engineering','1','M02 in progress','warn'],['Proposed','69','M03 through M71','violet'])+
cols(1.84,1,
 data('Mechanism register',M('1 – 5 of 71'),'ID|Mechanism|Decision',[
 ['M01','Universal Healthcare Interface',T('Bounded approval')],['M02','Environment discovery and context',W('Engineering')],['M03','Semantic representation',V('Proposed')],['M04','Identity and relationships',V('Proposed')],['M05','Actual-state reconstruction',V('Proposed')]])+
 panel('Dependency path',route(['M01','Interface','mint'],['M02','Context','warn'],['M03','Translation'])),
 panel('M02 · evidence review',stack(lead('Environment discovery','Open challenge','Detect a service when all its feeds vanish.','warn'),
 rows(['Input','Source inventory'],['Control','Independent roster'],['Evidence','Replay required'],['Release',R('Held')]),note('Founder decision pending','Keep prior failures available. A successful fixture alone cannot approve the mechanism.')),C('Research'))),
'Repository mechanism register · M01 bounded, M02 under engineering',
'Open the input manifest, dependencies, prior failures, unresolved limits and approval history together.',
'Missing provenance keeps the experiment unqualified. Do not change the register.',
'Replay a passing example. Confirm M02 remains under engineering and M03 stays proposed.','AS02 AD03','F03 F09 F12 M01 M02 M11 M46');

board('AS02','Qualification results','Validation lead','/assurance/runs/:run',
'Separate incorrect decisions from abstentions and measure missed work against an independent reference.','Review failures','Compare run|Manifest',
cols(1.88,1,
 panel('Synthetic replay · R-219',grid(3,lead('Correct','78','Of 80 committed','mint'),lead('Incorrect','2','Unsafe to promote','red'),lead('Abstained','20','Of 100 fixtures','warn'))+
 lanes(['Accuracy','97.5%',97.5,'mint'],['Coverage','80%',80],['Abstention','20%',20,'warn']),R('Failed'))+
 data('Adversarial fixtures',btn('All 100'),'Test|Expected|Actual|Review',[
 ['Entire feed missing','Alert','Silent',R('Error')],['Identity collision','Hold','Linked',R('Error')],['No evidence','Abstain','Abstained',T('Expected')],['Version change','Reopen','Reopened',T('Correct')]]),
 panel('Independent controls',rows(['Frozen fixture list',T('100 cases')],['Held-out sites',T('2 profiles')],['Labels',T('Adjudicated')],['Excluded fixtures','0'],['Unresolved defects',R('2')]))+
 panel('Review boundary',stack(note('Simulation only','The fixture run describes this candidate in a test environment. The two errors block promotion.','warn'),field('Responsible reviewer','Independent validation lead'),btn('Open missed work')))),
'Illustrative test run R-219 · 100 independent fixture labels and model version',
'Open each mismatch with the expected decision, committed result and reproduction trace.',
'Preserve abstentions in the population. Never display a rate for a zero denominator.',
'With 78 correct, 2 incorrect and 20 abstained, show 97.5% accuracy and 80% coverage.','AS01 AS05 WF04','F09 F12 M35 M40 M41 M46');

board('AS03','Recovery console','Incident commander','/assurance/incidents/:id',
'Restore critical obligations and revoke the prior dispatcher before resuming protected work.','Review recovery','Incident log|Runbook',
panel('Outage drill · INC-019',route(['Isolate','08:00','mint'],['Restore','08:03','mint'],['Reconcile','08:09','warn'],['Validate','Pending'],['Resume','Held','red']),R('Dispatch paused'))+
cols(1.85,1,
 data('Critical work in recovery',W('3 unresolved'),'Workstream|Expected|Recovered|Result',[
 ['Open assignments','48','48',T('Matched')],['Revocations','7','6',R('Gap')],['Manual updates','9','8',W('Reconcile')],['Uncertain sends','1','0',W('Check target')],['Legal holds','2','2',T('Matched')]])+
 panel('Queue trend · pending jobs',meta('08:00 – 08:15 CT · 18 remaining',spark([6,40,91,80,78,67,49,30,18],'warn',280,42))),
 panel('Dispatch authority',stack(rows(['Former owner','Region A · 08'],['Old route',T('Fenced')],['New owner','Region B · 09'],['Writes',R('Paused')]),note('Access hold','Recover the missing revocation before restoring access. Compare manual updates against current duties.','warn'),field('Continuity owner','On-call supervisor')),M('Drill'))),
'Incident journal, last backup, independent revocation log and dispatch epoch',
'Verify recovery against independent receipts. Require a separate approver before restoration.',
'On a missing revocation or uncertain dispatch, hold affected actions and maintain manual ownership.',
'Simulate a stale sender after failover. Reject its new dispatch and reconcile any earlier attempt.','AD06 AS04 AS05','F03 F12 M39 M42 M44 M46');

board('AS04','Audit explorer','Privacy auditor','/assurance/audit/:event',
'Follow an authorized request from input revision through policy decision, destination and effect.','Review event','Filters|Export scope',
cols(1.86,1,
 data('Event stream · scheduling',C('23 Dec · CT'),'At|Actor|Action|Reference|Outcome',[
 ['08:13','Gateway','Send SMS','C-28',R('Denied')],['08:12','Proxy','Revoke SMS','C-27',T('Recorded')],['08:10','Scheduler','Queue SMS','C-26',C('Queued')],['08:04','Gateway','Dispatch','OP-921',W('Unknown')],['08:03','Reviewer','Authorize','OP-921',T('Approved')],['08:02','Source','Visit update','V-46',T('Recorded')]])+
 panel('Decision chain',route(['Request','C-26'],['Scope change','C-27','warn'],['Denied','C-28','red'])),
 panel('Decision · C-28',rows(['Tenant','Agency 01'],['Purpose','Scheduling'],['Recipient','Proxy · masked'],['Policy','P8 · r4'],['Evidence','Consent r4'],['Effect','None']),R('Blocked'))+
 panel('Disclosure review',stack(note('Permission withdrawn','A newer SMS preference intervened after the message entered the queue.','warn'),btn('Inspect policy basis')))),
'Append-only records, request identity, role, intent, policy revision and outcome',
'Open the masked event, authorized source references and reason code. Log access to the audit record.',
'Restrict export if the reviewer lacks permission for any included record. Explain the missing scope.',
'Compare C-26 and C-28. Identify the intervening revocation without exposing message text.','AD08 AD02 AD06','F03 F04 F12 M35 M36 M44');

board('AS05','Release decision','Release authority','/assurance/releases/:candidate',
'Assess a specific site, user group, workflow, data path and build before allowing any expanded use.','Record decision','Evidence|Rollback plan',
cols(1.85,1,
 data('Readiness by capability',R('Promotion held'),'Evidence|Accountable lead|Status|Next proof',[
 ['Source access','Partner lead',W('Unverified'),'Site agreement'],['Patient identity','Records lead',R('Failed'),'Collision retest'],['Clinical workflow','Safety lead',W('Review'),'Duty replay'],['Privacy controls','Privacy officer',M('Pending'),'Scope review'],['Recovery','Operations',R('Blocked'),'Restore drill'],['Human factors','Site sponsor',M('Pending'),'Observed tasks']])+
 panel('Release progression',route(['Synthetic','Current','warn'],['Shadow','Held'],['Pilot','Held'],['Expand','Held'])),
 panel('Decision record',stack(field('Candidate','RC-04 · test branch'),field('Use and setting','Visit review · North · RN'),field('Data path','Synthetic fixture only'),field('Disposition','Hold for requalification'),note('Activation unavailable','Resolve failed and missing evidence for this exact scope. Founder authorization remains separate.','warn')),R('Held'))),
'Candidate, site and usage scope, independent evidence and approval ledger',
'Record the hold, accountable owner, reason and retest date without enabling the capability.',
'Expired source permission invalidates the release decision for that path. Preserve the former record.',
'Change the site or build after sign-off. Prior evidence must not authorize the changed combination.','AS02 AS03 AD09','F01 F12 M36 M37 M43 M46');

board('AS06','Service usage','Service owner','/assurance/usage',
'Inspect service cost drivers and partner dependencies before proposing a commercial package.','Model service cost','Scenario|Usage detail',
cols(1.88,1,
 panel('Monthly cost model · one branch',grid(3,lead('Known inputs','$1,320','Illustrative monthly cost'),lead('Patient census','150','Model denominator'),lead('Known portion','$8.80','Per patient · partial','warn'))+lanes(['Hosting','$360',30],['Support · 12 h','$720',60,'mint'],['Messaging','$240',20,'violet']),'USD · sample')+
 data('Dependencies outside estimate',W('Not priced'),'Service|Dependency|Owner',[
 ['Survey fulfillment','Partner quote','Procurement'],['Benchmark access','Data rights','Quality'],['EHR connection','Vendor terms','Interface lead']]),
 panel('Assumptions',stack(field('Service tier','Single-branch test'),field('Support cost per hour','$60 · illustrative'),field('Bar reference maximum','$1,200 · reference scale'),field('Message volume','12,000 × $0.02'),note('Partial model','Unknown partner fees prevent a complete margin calculation. Exclude patient reimbursement from platform pricing.','warn')),V('Sandbox'))),
'Usage totals, assumed unit costs, support hours and pending partner quotes',
'Recompute known costs on the selected volume. Display unresolved charges separately from priced services.',
'Missing partner terms keep total cost and margin unknown. Zero census hides the unit calculation.',
'Use $360 + $720 + $240 for 150 patients. Show $8.80 as a partial unit cost and no complete margin.','AD10 AS05','F02 F12 M24 M25 M45');
})();
