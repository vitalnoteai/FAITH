const groups={'Day & arrival':['FD01','WEEK','STOP','PATIENTS','PREP','ARRIVAL'],'In the home':['VISIT','VITALS','ASSESS','CL08','CL12','REVIEW','DONE'],'Chart':['CL01',...links.map(x=>x[0])],'Messages & exceptions':['INBOX','THREAD','MARA','CONFLICT','SYNC','RECONNECT','MORE','INDEX']}
const catalog=Object.values(groups).flat()
const cases=['MARA','CONFLICT'],globalPages=['FD01','WEEK','STOP','PATIENTS','INBOX','MORE','INDEX','SYNC']
const mara=()=>cases.includes(page),isChart=()=>page.startsWith('CL')&&!['CL08','CL12'].includes(page),isHome=()=>globalPages.includes(page)
const sessionIn=()=>state.offline?'Offline':state.reconnecting?'Review':'Online'
function navigation(){
 let active=['PATIENTS'].includes(page)||isChart()?'PATIENTS':mara()||['INBOX','THREAD'].includes(page)?'INBOX':['MORE','INDEX','SYNC','RECONNECT'].includes(page)?'MORE':'FD01'
 return '<nav class="nav" aria-label="Main">'+[['calendar','Today','FD01'],['users','Patients','PATIENTS'],['message','Inbox','INBOX'],['grid','More','MORE']].map(([ic,l,d])=>tap(icon(ic,25)+l,d,active===d?'active':'','',active===d?'aria-current="page"':'')).join('')+'</nav>'
}
function appHeader(){
 let alert=state.offline||state.reconnecting
 return '<header class="top"><img alt="FAITH" src="'+logo+'">'+navigation()+div('flex topright',tap(icon(alert?'alert':'sync',22)+sessionIn(),'SYNC','status '+(alert?'amber':'mint'))+tap(av('JK'),'MORE','square','My settings'))+'</header>'
}
function subject(){
 let alternate=mara()
 return div('detailbar',tap(icon('back',26),back,'back square','Go back')+av(alternate?'MC':'EB')+div('col fill','<h2>'+(alternate?'Mara Cole':'Eleanor Brooks')+'</h2>'+muted(alternate?'Dec 22 · Visit 866':isChart()?'PT-014 · Episode 72':'PT-014 · RN 1046'))+(alternate?'':tap(icon('more'),'MORE','square','More options')))+
 (alternate?div('tab',tap('Decision','MARA',page==='MARA'?'active':'')+tap('Compare','CONFLICT',page==='CONFLICT'?'active':'')):div('tab',[['Visit',state.arrived?'VISIT':'PREP'],['Chart','CL01'],['Note','CL08']].map(([t,id])=>tap(t,id,(isChart()?t==='Chart':page==='CL08'?t==='Note':t==='Visit')?'active':'')).join('')))
}
const railLink=(id,n,title,s)=>tap(color(icon(n,23),'cyan')+col(b(title),s?muted(s):''),id,'rail-link'+(page===id?' active':''))
function side(){
 if(['FD01','WEEK','STOP','PREP','ARRIVAL'].includes(page))return stack(visits(),btn(icon('users')+' My patients','PATIENTS'))
 if(isChart())return stack(lg('Patient chart'),railLink('CL01','user','Overview'),...links.map(([d,i,t])=>railLink(d,i,t)))
 if(mara()||page==='INBOX'||page==='THREAD')return stack(lg('Team inbox'),railLink('INBOX','message','All work'),railLink('THREAD','users','P. Lin, PT','Therapy schedule'),railLink('MARA','file','Mara Cole','Note conflict'),railLink('CL11','activity','Eleanor Brooks','Corrected result'))
 if(['MORE','INDEX','SYNC','PATIENTS'].includes(page))return stack(lg('Workspace'),...([['FD01','calendar','Today'],['PATIENTS','users','My patients'],['SYNC','sync','Sync status'],['MORE','settings','Preferences'],['INDEX','layers','All screens']].map(a=>railLink(...a))),hint('Demo only','No live chart access. Use fictional information.','cyan'))
 return stack(lg('Visit 1046'),col(b('Eleanor Brooks'),muted('Dec 23 · 11 AM – noon')),progressBar(),railLink('VISIT','grid','Visit overview'),...vsteps().map(([d,i,t,s])=>railLink(d,i,t,s)),btn('Open patient chart','CL01'))
}
function aside(){
 if(mara())return stack(lg('Source record'),card(b('Mara Cole'),muted('Visit 866 · Dec 22'),lead('W2 · Left lower leg'),lead('Order revision 3')),hint('Conflict open','Keep the initial patient decision and subsequent copied text distinct.'),btn('Compare versions','CONFLICT'))
 if(page==='STOP')return stack(lg('Route notes'),hint('Schedule only','Appointment details and chart access are separate.','cyan'))
 if(['FD01','PREP','ARRIVAL','WEEK'].includes(page))return stack(lg('Shift overview'),card(caption('Nursing visits'),lg(state.departed?'3 of 5 complete':'2 of 5 complete'),row('Start','8 AM'),row('Last visit','3 PM')),section('Visit 1046',item('calendar','Agreement','All three matched','CL03','mint'),item('users','Care team','Therapy request','CL12')),hint('Reminder','The nursing visit and therapy visit have separate confirmation windows.','cyan'))
 if(['MORE','INBOX','INDEX','SYNC','PATIENTS'].includes(page))return stack(lg('My shift'),subField('Clinician','J. Kim, RN'),subField('Branch','North · Day shift'),section('Shortcuts',item('clock','Schedule','5 assigned visits','FD01'),item('users','Handoff','Therapy request','CL12')),muted('Simulated records only.'))
 return stack(lg('Chart context'),card(caption('Patient goal'),lead('“I want to feel comfortable walking out to my garden again.”'),muted('Eleanor · Dec 22')),div('evidence',b('This visit')+lead(esc(state.observed||'Walked to the doorway with a walker. Paused once.'))),section('Evidence',item('activity','Readings',state.vdone?'Saved draft':'Review values','VITALS'),item('meds','Medication list','Needs review','CL07','amber')),muted('PT-014 · Episode 72'))
}
function render(){
 handlers.length=0;D.documentElement.style.fontSize=state.large?'115%':'100%'
 const s=views[page];D.title=s.title+' · FAITH demo'
 let label=['FD01'].includes(page)?'':div('between','<h1>'+s.title+'</h1>'+(['INBOX','PATIENTS'].includes(page)?tag('North','cyan'):''))
 let content='<div class="content" tabindex="-1">'+stack(label,mobileBridge(),s.renderer())+'</div>'
 $('app').innerHTML=appHeader()+'<div class="workspace"><aside class="side">'+side()+'</aside><main class="pane">'+(isHome()?'':subject())+content+(s.primaryLabel?div('barfoot',btn(s.primaryLabel,s.primaryDestination,'primary')):'')+'</main><aside class="aside">'+aside()+'</aside></div>'+navigation()
 D.querySelector('.content').scrollTop=0;reflectSelection()
}
function fixture(id){
 for(let k of Object.keys(state))delete state[k]
 if(['VISIT','VITALS','ASSESS','CL08','CL12','REVIEW','DONE','SYNC','RECONNECT'].includes(id))state.arrived=true
 if(['VISIT','ASSESS','CL08','CL12','REVIEW','DONE','SYNC','RECONNECT'].includes(id))state.vdone=true
 if(['CL08','CL12','REVIEW','DONE','SYNC','RECONNECT'].includes(id)){state.adone=true;state.change='Improved'}
 if(['DONE','REVIEW','SYNC','RECONNECT'].includes(id))state.noteSaved=true
 if(id==='DONE')state.departed=true
 if(id==='SYNC')state.offline=true
 if(id==='RECONNECT')state.reconnecting=true
 if(id==='ARRIVAL'){state.idok='Yes';state.ready='Yes'}
 if(id==='ASSESS')state.change='Improved'
 prev=[];show(id,true)
}
window.addEventListener('hashchange',()=>{let id=location.hash.slice(1);if(views[id]&&page!==id)show(id)})
let compact=smallView()
window.addEventListener('resize',()=>{if(smallView()!==compact){let el=D.activeElement,key=el?.dataset?.key,start=el?.selectionStart,end=el?.selectionEnd;compact=smallView();closeSheet();refresh();if(key){let n=D.querySelector('[data-key='+key+']');if(n){n.focus();if(start!=null)n.setSelectionRange(start,end)}}}})
fixture(views[location.hash.slice(1)]?location.hash.slice(1):'FD01')
function reflectSelection(){
 D.querySelectorAll('.tab button').forEach(node=>node.setAttribute('aria-pressed',String(node.classList.contains('active'))))
 D.querySelectorAll('.rail-link.active,.visitrow.active').forEach(node=>node.setAttribute('aria-current','true'))
}
reflectSelection()
function keyboardFit(){
 const v=window.visualViewport
 if(!v||v.scale>1.01)return
 const keyboard=v.height<innerHeight-140
 $('app').style.height=keyboard?Math.floor(v.height)+'px':''
 $('app').classList.toggle('keyboard',keyboard)
 if(keyboard&&D.activeElement?.matches('textarea,input'))D.activeElement.scrollIntoView({block:'nearest'})
}
window.visualViewport?.addEventListener('resize',keyboardFit)

function mobileBridge(){
 const target=({CL01:['CN01','Review patient needs'],ASSESS:['CN03','Function against plan'],VISIT:['CN02','Skilled need review'],CL08:['ADP1','Dictate with ADAPT'],REVIEW:['ADP4','ADAPT draft review'],FD01:['RF01','Agency workflows'],MORE:['RF01','Agency workflows'],INDEX:['RF01','New workflows']})[page]
 if(!target)return ''
 return '<button style="width:100%;padding:11px 14px;min-height:48px;text-align:left;border:1px solid #326578;border-radius:10px;background:#10394c;color:#86edff;font-weight:700" onclick="parent.postMessage(\'OPEN:'+target[0]+'\',\'*\')">'+target[1]+' →</button>'
}
