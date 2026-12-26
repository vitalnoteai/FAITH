// Aggregate partner and agency examples. The source roles never receive a chart or patient name.
;(()=>{
const B=button, P=pill, I=icon, D=detail, C=card
const inner=(content,cl='stack')=>'<div class="'+cl+'">'+content+'</div>'
const within=(...children)=>inner(children.join(''))
const both=(a,b)=>inner(a+b,'split')
const line=(a,b)=>inner(a+b,'between')
const sub=s=>'<span class="muted small">'+s+'</span>'
const big=(s,tone='')=>'<strong class="big '+tone+'">'+s+'</strong>'
const link=(s,k,primary=false,ico='arrow')=>B(s,"go('"+k+"')",primary?'primary':'secondary',ico)
const status=(s,c)=>'<span class="bp-point"><i class="'+c+'"></i>'+s+'</span>'
const branch='North branch · Dec 23, 2026 · 8:15 AM CT'
const partners=[['BD01','Partner'],['BD02','Promises'],['BD03','Follow-up']]
const leaders=[['BD04','Bottlenecks'],['BD05','Coverage'],['BD06','Results']]
function register(i,title,role,source,rule,edge,test,body) {
 const id='BD0'+i
 page({id,group:'Growth & operations',title,role,source,rule,edge,test,render:()=>{
 const [h,s,a,work]=body()
 return '<div class="bp-root">'+heading(h,s,a)+tabs(i<=3?partners:leaders,id)+work+'</div>'
 }})
}
const sales='Business development', lead='Branch director'
const info=(t,s)=>'<div class="bp-info"><b>'+t+'</b>'+sub(s)+'</div>'
const ribbon=(...items)=>inner(items.map(([t,v,c,s])=>inner(sub(t)+big(v,c)+sub(s),'bp-key')).join(''),'bp-ribbon')
const bar=(amount,limit,tone='cyan')=>'<div class="bp-track"><i style="width:'+amount/limit*100+'%;background:var(--'+tone+')"></i></div>'
const marker=(n,title,line,tone='cyan')=>'<div class="bp-moment"><div class="bp-index '+tone+'">'+I(n,20)+'</div>'+D(title,line)+'</div>'
let promiseFilter=0,repair=false,focusStage=1,coverageTest=false,reviewed=false
const ref=[['Admitted',60,'mint'],['No capacity',9,'warn'],['Patient choice',6,'cyan'],['Outside service area',4,'violet'],['Outcome pending',3,'muted']]
const measures=[
 ['C17','Capacity update','Dec 23 · 8:00 AM','No receipt','15 min overdue','warn','L. Clark','A callback was promised to the discharge desk. Nursing availability still needs a second check.'],
 ['C16','Referral response','Dec 23 · 7:30 AM','7:42 AM','12 min late','warn','M. Reed','Response received at the intake desk. The original deadline stays visible.'],
 ['C15','Weekend availability','Dec 22 · 4:00 PM','3:48 PM','On time','mint','L. Clark','The weekend coverage summary reached the verified partner inbox.'],
 ['C14','Intake hours','Dec 22 · 9:00 AM','8:52 AM','On time','mint','M. Reed','The revised intake hours were acknowledged by the discharge desk.'],
 ['C13','Therapy coverage','Dec 21 · 3:00 PM','2:56 PM','On time','mint','L. Clark','The weekly therapy coverage notice was received.'],
 ['C18','Holiday hours','Dec 23 · 1:00 PM','No receipt','Upcoming','cyan','M. Reed','The discharge desk expects the final holiday hours by early afternoon.']
]
const highlights=[
 ['Intake','6',1,'1h 05m','M. Reed','Remove duplicate packets before routing the remaining intake files.','8:45 AM'],
 ['Coverage','13',7,'3h 10m','A. Morgan','Seven referrals passed the branch response target while waiting for a coverage decision.','8:30 AM'],
 ['Clinical review','8',2,'2h 25m','D. Wells','Two referrals need a second review of the source documents.','8:40 AM'],
 ['Outreach','9',2,'2h 10m','L. Ortiz','Check two missed callback windows with the covering coordinator.','8:45 AM'],
 ['First visit','5',0,'1h 15m','J. Kim','No response deadline has passed. Confirm the remaining windows with the assigned team.','9:00 AM']
]
window.bpInfo=(id)=>{
 if(id==='desk')return modal('Discharge desk',within(D('East Hospital · Care transitions','Partner EH-08 · Verified agency directory'),row('Partner contact','R. Ellis'),row('Account lead','L. Clark'),row('Desk hours','7 AM – 5 PM CT'),note('Contact preference','Call the verified desk about availability. Share only service-level information in partner outreach.','cyan'),B('Review promises',"closeModal();go('BD02')",'primary','arrow')))
 if(id==='basis')return modal('November referrals',within(D('East Hospital · All branches','Unique referrals received Nov 1–30, 2026'),...ref.map(([n,v])=>row(n,'<b>'+v+' · '+(100*v/82).toFixed(1)+'%</b>')),note('Disposition at close','One outcome per referral. Unknown outcomes stay pending. A patient choosing another provider is recorded separately from a capacity limit.','cyan')))
 if(id==='definition')return modal('Reading this queue',within(D('41 active referrals','Each appears once at its current step at 8:15 AM CT.'),D('Overdue','The next response time set by the branch has passed. The timer can differ by stage.'),D('Oldest wait','Elapsed time since entry into the current step. This is separate from the start-of-care deadline.'),D('Priority','The initial selection has the most overdue tasks. Patient-specific clinical priority stays with the care team.')))
 if(id==='evidence')return modal('Receipt history · C17',within(D('Source 01 · 7:10 AM','Care transitions desk requested a nursing availability update.'),D('Source 02 · 7:15 AM','L. Clark accepted an 8:00 AM callback deadline.'),D('Source 03 · 8:15 AM','No delivery receipt or verified callback appears in the contact log. Check the desk log before contacting the partner again.')))
 if(id==='compare')return modal('Comparison method',within(D('North branch · Morning intake','Dec 7–11 and Dec 14–18. The same 8 AM to noon window was used in both weeks.'),D('Eligible referrals','20 unique complete packets per week. One observation per packet. Only packets with a valid start and acknowledgement were included.'),D('Workload check','Sum of extra coordinator minutes logged in each window. The maximum agreed increase was 10 minutes.'),note('Evidence limit','These are two small historical samples. A change in staffing or case mix may also explain the difference.','warn')))
 const m=measures[id]
 if(!m)return
 return modal(m[0]+' · '+m[1],within(P(m[4],m[5]),row('Promised by',m[2]),row('Receipt',m[3]),row('Responsible',m[6]),note('Partner log',m[7],'cyan')))
}
window.bpFilter=n=>{promiseFilter=n;refresh()}
window.bpStage=n=>{focusStage=n;refresh();if(matchMedia('(max-width:1020px)').matches)document.querySelector('.bp-summary')?.scrollIntoView({block:'start'})}
function change(k){if(k===0)repair=true;if(k===1)coverageTest=true;if(k===2)reviewed=true}
window.bpApply=k=>{change(k);closeModal();refresh();toast(['Callback plan saved locally','Coverage test drafted locally','Review saved locally'][k])}
window.bpConfirm=k=>{
 const cfg=[
 ['Plan a callback','L. Clark · By 8:30 AM','Check the desk log first. If the update is still missing, call the verified discharge desk and give the next update time.','The original 8 AM promise stays overdue until a receipt is verified.','Save plan'],
 ['Draft a coverage test','A. Morgan · 8:30–10:00 AM','Pair one backup scheduler with the North coverage queue. Review the four overdue nursing decisions first.','No staff schedule changes. Check remaining overdue tasks and intake delays at 10 AM.','Save draft'],
 ['Continue observation','M. Reed · Review Dec 28','Repeat the same intake comparison for another week. Audit any change in total coordination time.','Keep the result under review. This action does not change the branch workflow.','Save review']
 ][k]
 modal(cfg[0],within(D(cfg[1],cfg[2]),note('Local review',cfg[3],'cyan'),B(cfg[4],'bpApply('+k+')','primary','check')))
}
const flag=(done,label,k)=>done?P(label,'mint'):B(['Plan callback','Draft test','Continue review'][k],'bpConfirm('+k+')','primary',k===0?'phone':k===1?'plus':'check')
register(1,'Referral partner',sales,'East Hospital · EH-08 · November close and current partner contact log',
'Separate closed-period referral dispositions from current promises. Link directly to the overdue callback.',
'Missing placement outcomes remain pending. The partner role receives only aggregate dispositions and administrative contacts.',
'Open the November breakdown. Confirm 82 unique referrals with 60 admitted, 9 capacity losses, 6 patient choices, 4 outside area and 3 pending.',()=>{
 const chart=inner(ref.map(([t,v,c])=>'<div class="bp-barline"><b>'+t+'</b>'+bar(v,82,c)+'<b class="'+c+'">'+v+'</b></div>').join(''),'bp-barlist')
 return ['East Hospital','Referral partner · EH-08 · All branches',link('Review promises','BD02',true),
 within(ribbon(['Referrals','82','ink','November close'],['Admitted','60','mint','73.2% of referrals'],['Capacity losses','9','warn','11.0% of referrals'],['Still pending','3','cyan','Placement unknown']),
 both(within(C('Referral outcomes',chart,'November 2026',line(sub('One outcome per referral'),B('View breakdown',"bpInfo('basis')",'ghost','chart'))),
 C('Next partner review',line(D('Monday, Dec 28 · 10:00 AM CT','Review the nine capacity declines with the discharge desk.'),P('L. Clark','cyan')))),
 within(C('Partner contact',within('<div class="bp-contact"><span>'+I('building',26)+'</span>'+D('Care transitions','R. Ellis · Discharge desk')+'</div>',line(D('L. Clark','Account lead'),B('Desk details',"bpInfo('desk')",'secondary','phone')))),
 C('Follow-up due',within(D('Nursing capacity update','Dec 23 · Promised by 8:00 AM CT'),note(repair?'Callback planned for 8:30 AM':'No receipt at 8:15 AM','L. Clark owns the update. Confirm whether the desk received a reply.','warn')),P('Overdue','warn'),link('Open follow-up','BD03')))))]
})
register(2,'Partner promises',sales,'East Hospital · Dec 21–23 partner ledger · Central time',
'Compare the original promise with verified receipt time. Show unresolved, late and upcoming items separately.',
'A missing receipt cannot be interpreted as a completed contact. Later delivery keeps the original deadline.',
'Filter to Exceptions. Only C17 and C16 remain. C18 is upcoming and excluded from the five due commitments.',()=>{
 const rows=measures.map((m,i)=>({m,i})).filter(({m})=>!promiseFilter||m[5]===['','warn','mint','cyan'][promiseFilter])
 const filters=inner(['All 6','Exceptions 2','On time 3','Upcoming 1'].map((t,n)=>'<button aria-pressed="'+(n===promiseFilter)+'" onclick="bpFilter('+n+')">'+t+'</button>').join(''),'bp-filters')
 const content='<div class="bp-ledger"><div class="bp-cols bp-tablehead"><span>Commitment</span><span>Promised by</span><span>Received</span><span>Result</span><span></span></div>'+rows.map(({m,i})=>'<button class="bp-cols" onclick="'+(i===0?"go(\'BD03\')":'bpInfo('+i+')')+'">'+info(m[1],m[0]+' · '+m[6])+'<span><small>Promised by</small>'+m[2]+'</span><span><small>Received</small>'+m[3]+'</span><span>'+P(m[4],m[5])+'</span>'+I('chevron')+'</button>').join('')+'</div>'
 return ['Promises and outcomes','East Hospital · Dec 21–23 · Central time',link('Open overdue item','BD03',true),
 within(C('Contact commitments',within(filters,content),P('3 of 5 on time','mint'),sub('Five commitments were due by 8:15 AM. One upcoming update is excluded from the on-time rate.')))]
})
register(3,'Overdue partner update',sales,'Commitment C17 · Desk request, acceptance and contact receipts',
'Keep the original deadline visible. Save a named callback plan separately from the actual delivery receipt.',
'Check the contact log first to avoid a duplicate call. Never convert a draft or unanswered call into a verified contact.',
'Save the callback plan. The updated plan is due at 8:30 AM and the 8:00 AM commitment remains 15 minutes overdue.',()=>{
 const events=[['7:10 AM','Desk requested an update','East Hospital asked about nursing availability.','message','cyan'],['7:15 AM','Callback promised','L. Clark agreed to reply by 8:00 AM.','check','mint'],['7:50 AM','Coverage review pending','The scheduler still needed to verify the route.','clock','cyan'],['8:00 AM','Response deadline passed','No verified callback or delivery receipt.','alert','warn'],['8:15 AM',repair?'Callback plan saved':'Contact log checked',repair?'L. Clark will follow up by 8:30 AM.':'No new receipt. L. Clark retains responsibility.','file','violet']]
 return ['Nursing capacity update','East Hospital · C17 · Dec 23, 2026',flag(repair,'Plan saved',0),
 both(C('Commitment history',inner(events.map(([time,title,desc,ico,tone])=>marker(ico,time+' · '+title,desc,tone)).join(''),'bp-events'),P('15 min overdue','warn'),B('Review sources',"bpInfo('evidence')",'ghost','file')),
 within(C('Promise vs. receipt',row('Promised','<b>8:00 AM CT</b>')+row('Received','<b class="warn">Unverified</b>')+row('Owner','<b>L. Clark</b>')),
 C(repair?'Callback plan':'Proposed callback',within(D('By 8:30 AM CT','Check the desk log. If the partner is still waiting, call with the next update time.'),note('Keep the original deadline','A plan to call does not establish that a response was received.','cyan')),P(repair?'Saved':'Draft',repair?'mint':'violet'),link('All promises','BD02'))))]
})
register(4,'Agency bottlenecks',lead,'North branch · Active referrals and next response deadlines at 8:15 AM CT',
'Count each active referral once. Select a stage to inspect the oldest wait, overdue count, action owner and review time.',
'Exclude stale feeds from comparison. Incomplete timestamps require separate reconciliation before ranking.',
'Select Outreach. Show 9 waiting, 2 overdue, L. Ortiz and an 8:45 AM review. The branch total stays 41.',()=>{
 const m=highlights[focusStage]
 const chart=inner(highlights.map(([label,n,o],i)=>'<button class="bp-stage" onclick="bpStage('+i+')" aria-pressed="'+(focusStage===i)+'"><b>'+label+'</b><div class="bp-track"><i style="width:'+o/13*100+'%;background:var(--warn)"></i><i style="width:'+(n-o)/13*100+'%;background:var(--cyan)"></i></div><strong>'+n+'</strong><span class="'+(o?'warn':'mint')+'">'+o+' overdue</span></button>').join(''),'bp-stages')
 return ['Where work is waiting',branch,link('Review coverage','BD05',true),
 within(ribbon(['Active referrals','41','ink','Across five steps'],['Past due','12','warn','Response deadlines'],['In coverage','7 of 12','warn','Overdue referrals'],['Oldest wait','3h 10m','cyan','Coverage review']),
 both(C('Current step',within(inner(status('Overdue','warn')+status('Within time','cyan'),'actions'),chart),'41 referrals',B('How counts work',"bpInfo('definition')",'ghost','file')),
 inner(C(m[0],within(note(m[2]?'Next action':'On track',m[5],m[2]?'warn':'mint'),inner(row('Waiting','<b>'+m[1]+'</b>')+row('Oldest wait','<b>'+m[3]+'</b>')+row('Owner','<b>'+m[4]+'</b>')+row('Review by','<b>'+m[6]+'</b>'),'bp-list')),P(m[2]+' overdue',m[2]?'warn':'mint'),focusStage===1?link('See causes','BD05'):B('Review criteria',"bpInfo('definition')",'ghost','file')),'bp-summary')))]
})
register(5,'Coverage constraints',lead,'North coverage desk · 13 active requests · Assignment and route review',
'Show which decision is blocking each group. Propose a time-bounded local test with an owner, target and side-effect check.',
'A test draft never alters staffing or authorizes a visit. Missing comparison data keeps the effect unknown.',
'Draft a test and confirm the staffing decision remains unchanged. Seven overdue tasks persist until new receipts arrive.',()=>{
 const reasons=[['Nursing availability','4 overdue of 6',4,6],['Travel window','2 overdue of 4',2,4],['Therapy coverage','1 overdue of 3',1,3]]
 const chart=inner(reasons.map(([t,h,n,tot])=>inner(line('<b>'+t+'</b>',sub(h))+'<div class="bp-slots" aria-hidden="true">'+Array.from({length:tot},(_,i)=>'<i class="'+(i<n?'warn':'cyan')+'"></i>').join('')+'</div>','bp-reason')).join(''),'bp-reasons')
 return ['Coverage constraints',branch,flag(coverageTest,'Draft saved',1),
 both(within(C('Why referrals are waiting',within(chart,inner(status('Overdue','warn')+status('Within time','cyan'),'actions')),P('7 overdue','warn'),sub('Each block is one referral. The assigned team recorded one primary constraint per referral.')),
 C('Decision needed',D('Can a second scheduler cover the morning review?','A. Morgan will confirm availability before any reassignment. Start with the four overdue nursing decisions.'))),
 within(C('Coverage test',within(D('A. Morgan · 8:30–10:00 AM','Pair a backup scheduler with the coverage desk for 90 minutes.'),inner(row('Overdue now','<b>7</b>')+row('Target at 10 AM','<b>3 or fewer</b>')+row('Intake limit','<b>1 overdue</b>'),'bp-list'),note('Check for displaced work','Pause if the intake backlog exceeds one overdue response. No result has been recorded yet.','cyan')),P(coverageTest?'Draft saved':'Proposed','violet')),
 C('Prior test',D('Morning intake · Dec 14–18','Compare the result with the extra work it created.'),'',link('Review intake result','BD06'))))]
})
register(6,'Intervention results',lead,'North intake desk · Dec 7–11 and Dec 14–18 · Twenty matched-window referrals in each period',
'Compare the observed change with the target and added workload. Keep the next review open until there is enough evidence to decide.',
'Missing timestamps or burden data leave the result unverified. Do not attribute a change to a trial without causal evidence.',
'Verify 15 of 20 versus 18 of 20 on time, a 15 percentage point gain and a 6 minute increase in extra coordination time.',()=>{
 const pairChart=(t,s,v,c)=>inner(line(D(t,s),big(v+'%',c))+bar(v,100,c),'bp-period')
 return ['Did the intake change help?','North branch · Morning intake · Dec 7–18, 2026',flag(reviewed,'Review saved',2),
 both(within(C('Acknowledged within 30 minutes',within(pairChart('Before · Dec 7–11','15 of 20 referrals',75,'muted'),pairChart('Trial · Dec 14–18','18 of 20 referrals',90,'mint'),note('Target met in this sample','On-time responses increased by 15 percentage points. The local target was 90%.','mint')),'',B('Compare samples',"bpInfo('compare')",'ghost','chart')),
 C('Change tested',D('M. Reed · Intake coordinator','One person checked the unassigned intake queue every 15 minutes during the morning window.'))),
 within(C('Extra coordination time',inner(row('Before','<b>18 min</b>')+row('During trial','<b>24 min</b>')+row('Added time','<b class="mint">6 min</b>')+row('Maximum increase','<b>10 min</b>'),'bp-list')),
 C('Next decision',within(D('M. Reed · Dec 28','Repeat the check for another week and compare any shift in workload.'),note('Small sample','Staff availability and case mix may also explain the change. Keep monitoring before expanding.','warn')),P(reviewed?'Scheduled':'Review due','violet'),link('Current queue','BD04'))))]
})
})()
