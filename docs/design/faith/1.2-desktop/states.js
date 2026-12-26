// Cross-product interaction patterns shown with synthetic data.
;(()=>{
const page=(n,title,role,route,purpose,action,tools,html,source,rule,edge,test,links,refs)=>add({id:'ST0'+n,area:'States',title,role,path:'/patterns/'+route,purpose,action,tools,html,source,rule,edge,test,links,refs})
const box=(body,style='',cl='')=>'<div class="'+cl+'" style="'+style+'">'+body+'</div>'
const flex=(s,style='')=>box(s,style,'flex'),between=(a,b,style='')=>box(a+b,style,'between')
const tone=(s,c='muted')=>'<span class="'+c+'">'+s+'</span>'
const cap=t=>box(t,'','eyebrow'),muted=t=>box(t,'','muted small'),headline=s=>box(s,'','big')
const lines=(...a)=>a.map(t=>row(...t)).join('')
const badge=(i,c='cyan',size=38)=>box(icon(i,0.51*size),'display:grid;place-items:center;flex:none;border-radius:10px;background:color-mix(in srgb,currentColor 10%,transparent);width:'+size+'px;height:'+size+'px',c)
const inset=(s,c='line')=>box(s,'padding:15px 17px;background:var(--well);border:1px solid var(--'+c+');border-radius:10px')
const focus=s=>box(s,'outline:2px solid var(--lime);outline-offset:3px;border-radius:6px;display:inline-block')
const key=s=>'<kbd style="display:inline-flex;align-items:center;justify-content:center;padding:3px 8px;border:1px solid #4a6378;border-bottom-width:2px;border-radius:6px;min-width:27px;color:#dceaf5;background:#172f43;font:12px/1.35 ui-monospace,monospace">'+s+'</kbd>'
const shell=(h,footer='')=>box(h+(footer?box(footer,'padding:14px 22px;border-top:1px solid var(--line);background:#091827'):''),'overflow:hidden;background:var(--surface);border:1px solid #37566d;border-radius:15px;box-shadow:0 18px 58px #010a1577')
const active='Care manager',sch='Scheduler',lead='Reporting analyst'
const state=(label,meta,sym,c,title,desc,foot)=>panel(label,stack(flex(badge(sym,c,44)+box('<b>'+title+'</b>','line-height:1.3;font-size:17px')),box(desc,'min-height:62px;line-height:1.5;color:#cddbe7'),foot),tag(meta,c))
const shimmer=()=>box([85,54,72].map(n=>box('','width:'+n+'%;height:8px;border-radius:3px;background:#263d50')).join(''),'display:grid;gap:8px;padding:3px 0')
page(1,'Queue states',active,'queue','Show the difference between no work, incomplete evidence and a failed request.','Refresh queue','My shift',
grid(3,
state('Loading','In progress','refresh','cyan','Checking assignments','Loading the duty list for your current shift. We will announce the result when it arrives.',shimmer()),
state('Empty','Checked 08:15','check','mint','No open assignments','All expected records arrived. No tasks remain in your assigned queue for this shift.',btn('View completed tasks')),
state('Filtered','2 filters','filter','violet','No matching tasks','No open tasks match both “Therapy” and “Before 09:00”. Other tasks may need attention.',btn('Clear both filters')),
state('Partial','Missing row','alert','warn','Roster incomplete','47 of 48 expected visits arrived. Current coverage is unavailable while the missing row is checked.',btn('Review feed issue')),
state('Stale','Last good 08:00','clock','warn','Showing prior coverage','At 08:00, 42 of 48 visits were staffed. The schedule feed has since stopped updating.',btn('Open prior snapshot')),
state('Unavailable','Request failed','close','red','Could not load tasks','Your request did not complete. Retry or use the branch fallback if the work is time-sensitive.',flex(btn('Retry')+btn('See fallback'))))+
note('Keep the current filter and focus','Announce one status change per request. A timed-out result cannot replace a newer successful load.'),
'Queue request ID · Filter scope · Expected roster · Last verified snapshot','Use an empty state only after a complete query. Retry the same authorized scope and preserve active filters.','If a refresh fails, date the last valid snapshot and disable actions that require current coverage.','Remove one expected visit. The queue must not say empty or calculate a new coverage rate using 47 rows.','OP01 ST08 ST02','F03 F07 F10 M11 M32 M33 M35')
const result=(glyph,title,detail,badgeText,selected=false)=>between(flex(badge(glyph,selected?'cyan':'muted',36)+sub(title,detail)),selected?key('Enter'):tag(badgeText),'padding:10px 17px;min-height:63px;border-bottom:1px solid var(--line);'+(selected?'background:#0e3647;box-shadow:inset 3px 0 var(--cyan)':''))
page(2,'Search and commands',sch,'search','Find a permitted visit or command without leaving the current queue or losing the active selection.','Open selection','Keyboard help',
cols(1.75,1,shell(
box(between(flex(tone(icon('search',23),'cyan')+'<span style="font-size:22px">visit<span style="border-right:2px solid var(--cyan);padding-left:2px"></span></span>'),key('Esc')),'padding:20px;border-bottom:1px solid var(--line)')+
box(flex(tag('All','cyan')+tag('Commands')+tag('Workspaces')+tag('Visits')),'padding:16px 18px')+
box(cap('Commands · North branch'),'padding:2px 18px 9px')+
result('calendar','Open visit schedule','Dec 23  /  All disciplines','',true)+result('check','Review visit confirmations','Three confirmed · five need follow-up','Command')+
box(cap('Matching visits'),'padding:19px 18px 9px')+
result('home','Eleanor Brooks  /  Nursing','Visit 1046 · Dec 23 · 11:00–12:00','Confirmed')+
result('home','Eleanor Brooks  /  Therapy','Dec 23 · 13:00–14:00','Awaiting reply')+
result('home','Grace Bell  /  Nursing','Dec 23 · 09:30–10:30','Review time'),
between(flex(key('↑')+key('↓')+muted('Move selection')),flex(key('Enter')+muted('Open')+key('Esc')+muted('Return'))))+
note('Return to the selected row','Closing search restores the original shift, queue filters and keyboard focus.'),
panel('Keyboard controls',lines(['Open search',flex(key('Ctrl')+' + '+key('K'))],['Open on Mac',flex(key('⌘')+' + '+key('K'))],['Change category',key('Tab')],['Move through results',flex(key('↑')+key('↓'))],['Open highlighted result',key('Enter')],['Close dialog',key('Esc')]))+
panel('Search scope',stack(sub('North branch · Scheduler','Current assignment and purpose'),inset(flex(badge('shield','mint')+sub('Access checked','Search and open'))),note('Switch roles deliberately','Clear query history and suggestions when the role or organization changes.')))),
'Active role · Authorized search index · Selected row · Focus origin','Open a labeled dialog, keep focus inside and announce result count. Recheck access when opening the highlighted item.','Cancel superseded requests. Return an identical no-match response for unknown and inaccessible records.','Type rapidly, delay the first response, then press Escape. Restore the triggering row and prevent stale results.','OP05 CM01 ST03','F03 F10 M32 M33 M36 M44')
page(3,'Access and privacy',sch,'permissions','Recover from a changed role or expired grant without revealing excluded records.','Return to workspace','Switch role',
cols(1.46,1,
shell(box(stack(badge('lock','cyan',56),headline('This view is unavailable.'),box('Your current workspace does not allow this view. Check your role or return to the schedule.','max-width:476px;font-size:16px;color:#c7d7e5'),inset(lines(['Organization','North branch'],['Current role','Scheduler'],['Access checked','08:15 CT'])),muted('Support reference  /  184–72  ·  No record details required.')),'padding:26px'),between(btn('Contact support'),flex(btn('Switch role')+focus(btn('Return to schedule','primary')))))+
note('The previous view has been cleared','Names, results, previews and recent selections from the old role are no longer available.'),
panel('On a shared display',stack(inset(flex(badge('bell','muted')+sub('FAITH • New update','Sign in to review your workspace.'))),sub('Neutral notification','No names, visit times or case details.'),row('Preview setting',tag('Private','mint'))))+
panel('Restricted report',stack(between(sub('Availability','Current reporting period'),tag('Suppressed','violet')),note('A comparison is unavailable','This selection does not meet the reporting rules. Broaden the time range or return to a permitted summary.'),row('Rows and totals',tag('Hidden')),btn('Reset report filters')))),
'Role grant revision · Workspace · Access receipt · Disclosure profile','Clear sensitive content before fetching new permissions. Return to a verified destination on role loss.','Use the same screen for absent and denied links. Remove protected data from hidden markup, history and live regions.','Revoke access with a preview open. Back, search, keyboard focus and cached export must reveal no record hints.','AD02 QA05 ST02','F03 F07 F10 M32 M36 M44')
const invalid=(caption,value,message,focused=false)=>box(
box(caption,'margin-bottom:4px;color:#d2dfeb;font-size:12px')+
between('<span>'+value+'</span>',tone(icon('alert',17),'red'),'min-height:41px;padding:7px 12px;background:var(--well);border:1px solid var(--red);border-radius:7px;'+(focused?'outline:2px solid var(--lime);outline-offset:2px':''))+
box(message,'margin-top:6px','small red'))
page(4,'Form validation',sch,'validation','Correct an invalid request while retaining valid fields and a clear path back to the first error.','Check request','Save draft|Discard',
cols(1.58,1,panel('Visit change request',stack(
note('Two fields need attention','Review the end time and contact method. Your draft is saved and the existing visit is unchanged.','red'),
grid(2,field('Visit date','Dec 23, 2026'),field('Service','Physical therapy')),
grid(2,field('Start time · CT','13:00'),invalid('End time · CT','12:30','Enter a time after 13:00.',true)),
invalid('Contact method','Text to family number','No texting permission is on file for this number. Choose a verified contact.'),
field('Reason for change','Patient requested a later arrival.'),
between(muted('Draft 61 · saved at 08:14'),flex(btn('Cancel')+btn('Check request','primary')))),tag('Draft','cyan')),
panel('Validation summary',stack(inset(flex(badge('alert','red')+sub('01   End time','Jump to the requested window'))),inset(flex(badge('alert','red')+sub('02   Contact method','Jump to permitted channels'))),row('Scheduling checks',tag('Waiting','warn')),row('Messages sent','None')))+
panel('What happens next',stack(sub('1   Recheck availability','Confirm the clinician and travel window.'),sub('2   Review the proposed change','Verify the contact and message before sending.'),note('Keep the original time','A draft cannot replace the last confirmed schedule.')))),
'Draft 61 · Local calendar · Visit revision · Contact permissions','Focus the error summary on failed submit. Its links move to labeled fields with associated correction text.','Persist valid entries. If a lookup fails, show a retry for that field and keep the request unsubmitted.','Fix time only and submit again. Retain one contact error, all valid entries and the unchanged original visit.','OP05 ST05 ST06','F03 F10 F11 M08 M34 M36 M37')
page(5,'Release confirmation',lead,'confirm-release','Review the recipient and exact disclosure before releasing an aggregate report.','Review audience','Return to draft',
cols(1.45,1,shell(box(stack(
between(flex(badge('shield','cyan',44)+sub('RELEASE REVIEW','One-time delivery  /  Revision 5')),icon('close')),
headline('Share this report with A. Reed?'),
box('A. Reed will receive a secure workspace link to the selected report. The message will not include an attachment.','color:#cedcea;font-size:15px'),
inset(stack(sub('Timely response · Q3 2026','North branch only · PDF · 1 aggregate row'),row('Recipient','A. Reed · Quality reviewer'),row('Expires','Dec 24 · 08:15 CT'),row('Identifiable records',tag('Excluded','mint')))),
note('Check the recipient now','You can revoke access to the link later. You cannot recall information the recipient has already seen.','warn')),'padding:24px'),
between(muted('No message sent'),flex(focus(btn('Cancel'))+btn('Share secure link','primary')))),
panel('Preflight checks',lines(['Report version',tag('Current','mint')],['Recipient scope',tag('Verified','mint')],['Disclosure rules',tag('Passed','mint')],['Recurring delivery',tag('Off')]))+
panel('After confirmation',stack(
inset(flex(badge('clock','warn')+sub('Checking delivery','Receipt pending · no resend'))),
inset(flex(badge('check','mint')+sub('Link delivered','Delivery receipt saved • unread'))),
note('Recipient access is checked again','If the grant expires, revoke the link and notify the report owner.')))),
'Report v5 · Branch-only preview · Recipient grant · Delivery intent','Default focus to Cancel. Recheck recipient, authorized report revision and policy before creating a single intent.','If the audience changes, invalidate the preview. An unknown delivery outcome requires a status lookup.','Confirm twice while delaying the receipt. One eligible recipient receives one link, with no automatic second send.','QA07 AD06 ST03','F03 F07 F10 M35 M36 M37 M44')
const proposal=(who,when,value,hint,tone,iconName)=>inset(stack(
between(flex(badge(iconName,tone)+sub(who,when)),tag(hint,tone)),
box(value,'font:700 25px var(--heading)',''+tone)))
page(6,'Concurrent changes',sch,'edit-conflict','Resolve a concurrent schedule edit while preserving the original, local draft and current source.','Review current version','Keep draft',
cols(1.56,1,
panel('Another scheduler updated this visit',stack(
note('Your draft is still here','The schedule changed at 08:14 CT. Review version 8 before continuing. Nothing was sent.','warn'),
row(sub('Original window  /  Version 7','Dec 23 · Opened at 08:10 CT'),'13:00–14:00'),
grid(2,proposal('Your draft','08:12 CT','14:30–15:30','Local','violet','edit'),proposal('Source v8','08:14 CT','14:00–15:00','Current','cyan','refresh')),
lines(['Assigned clinician','No change'],['Requested duration','60 min • unchanged'],['Patient response',tag('Needs reconfirmation','warn')]),
between(btn('Discard local draft'),btn('Review version 8','primary'))),tag('Visit 1078','cyan')),
panel('Activity',stack(flex(badge('file')+sub('08:10  /  Source opened','Read version 7')),flex(badge('edit','violet')+sub('08:12  /  Draft saved','Retained in your workspace')),flex(badge('refresh','cyan')+sub('08:14  /  Source changed','Schedule version 8')),flex(badge('alert','warn')+sub('08:15  /  Write stopped','Older revision detected'))))+
panel('Next decision',stack(sub('Keep the current source','Close the draft after explicit confirmation.'),sub('Prepare a revised request','Check conflicts and consent against version 8.'),note('Responses are version-specific','The previous acceptance cannot verify either changed time.')))),
'Visit 1078 · Base v7 · Local edit 61B · Current schedule v8','Reject an old base revision. Keep the draft and let the scheduler inspect the new source before reapplying edits.','If a newer version arrives during comparison, invalidate the proposed merge and restart against the latest revision.','Create v9 while v8 is open. No draft overwrites v9 and no old response confirms the revised window.','OP05 CM01 ST04','F03 F05 F10 M08 M35 M37 M38')
const alertItem=(ico,c,title,detail,time,cue,active=false)=>between(
flex(badge(ico,c,40)+sub(title,detail),'gap:14px'),
box(tag(cue,c)+box(time,'margin-top:5px','small muted'),'text-align:right'),
'min-height:82px;border-bottom:1px solid var(--line);padding:12px 18px;'+(active?'background:#113246;box-shadow:inset 3px 0 var(--cyan)':''))
page(7,'Notifications and interruptions',active,'alerts','Keep a time-sensitive update visible while preserving the interrupted task and its owner.','Open update','My shift|Filter',
inset(between(flex(badge('bell','warn',42)+sub('Follow-up needed before 08:25 CT','Callback evidence remains unresolved. Your current draft has been saved.')),flex(btn('See update','primary')+btn('Return to draft'))),'warn')+
cols(1.45,1,
flush('Notification center',
box(flex(tag('Needs action','cyan')+tag('Updates')+tag('Seen')),'padding:14px 18px;border-bottom:1px solid var(--line)')+
alertItem('phone','warn','Unverified callback','CB-204  /  Review contact · version 4','08:12 CT','By 08:25',true)+
alertItem('file','cyan','New result assigned','Overnight review · accepted by team','08:11 CT','By 08:35')+
alertItem('users','violet','Coverage change','Backup route needs confirmation','08:08 CT','By 08:45')+
alertItem('calendar','cyan','Confirm start date','New intake · waiting for availability','08:02 CT','By 09:00')+
box(between(muted('4 distinct duties'),muted('Sorted by next review')),'padding:16px 18px'),tag('4 open','warn')),
panel('Unverified callback',stack(sub('A. Morgan  /  Current owner','Branch supervisor is the backup.'),lines(['Time remaining',tag('10 min','warn')],['Next backup check','08:20 CT'],['Message opened',tag('Seen','cyan')],['Outcome evidence',tag('Missing','warn')]),note('A call attempt is recorded','Confirm what happened through the alternate contact channel. Opening the alert does not resolve the task.'),flex(btn('Review evidence','primary')+btn('View history'))),tag('CB-204'))),
'CB-204 v4 · Duty clock · Contact log · Notification receipt · 08:15 CT','Announce a material change once per duty revision. Restore the interrupted task and focus after review.','A missed acceptance window routes to the named backup. Acknowledgment never proves resolution.','Replay the same event three times. Keep one active alert. A material new revision must alert again.','OP07 OP08 ST02','F10 F11 M08 M31 M38 M52 M58')
const step=(num,name,meta,stat,c)=>between(flex(box(num,'font:bold 13px/32px monospace;width:32px;text-align:center;background:#153248;border-radius:50%;flex:none','cyan')+sub(name,meta)),tag(stat,c),'min-height:67px;border-bottom:1px solid var(--line)')
page(8,'Desktop recovery',active,'recovery','Resume an interrupted shift after connectivity returns without repeating external actions.','Check pending receipt','See fallback',
inset(between(flex(badge('refresh','cyan',42)+sub('Reconnected at 08:19 CT · Checking work','The connection dropped at 08:16. Your current selections are preserved.')),tag('Read-only until verified','warn')),'cyan')+
cols(1.55,1,
panel('Restore this workspace',stack(
box(step('01','Recheck session and branch','North · care manager · renewed at 08:19','Verified','mint')+
step('02','Refresh the roster','48 of 48 scheduled visits · 08:19 CT','Current','mint')+
step('03','Find the handoff receipt','Request 71 · submitted at 08:16 CT','Checking','warn')+
step('04','Compare draft with current duty','Local note · original version 5','Waiting','violet')+
step('05','Restore the selected task','Assigned work · open items · row 2','Pending','mute')),
note('Do not resend the handoff','The request may have reached the server. Check its existing receipt before offering a retry.','warn')),bTag('2 of 5 complete')),
panel('During the interruption',stack(
sub('08:16  /  Network unavailable','Online changes were paused.'),
sub('08:17  /  Read-only snapshot','Last verified update shown with its original time.'),
sub('08:18  /  Fallback ready','Use the branch call tree for time-sensitive work.')))+
panel('If recovery stalls',stack(inset(flex(badge('phone','warn')+sub('On-call supervisor','Branch duty directory · North'))),note('Keep the duty active','If no receipt can be verified, record the fallback contact and escalate the unresolved request.')))),
'Session grant · Roster watermark · Handoff intent 71 · Draft base v5','Restore access before data. Check prior receipts and compare revisions before resuming the exact selection.','If authority changed during the outage, purge the prior view, isolate the draft and return to a permitted workspace.','Drop the connection after server acceptance. Reconnect with one handoff and no duplicate notification.','FD03 FD04 AD06 ST01','F03 F10 F12 M08 M35 M36 M37 M44')
function bTag(s){return tag(s,'cyan')}
})();
