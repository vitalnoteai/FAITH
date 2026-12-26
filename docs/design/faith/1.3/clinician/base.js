const D=document,$=id=>D.getElementById(id),views={},state={},handlers=[],Demo='Training only',smallView=()=>innerWidth<700;
let page='FD01',lastpage='FD01',prev=[],notice,backStep=false
const add=(id,title,goal,renderer,primaryLabel='',primaryDestination='',acceptance='')=>{views[id]={id,title,goal,renderer,primaryLabel,primaryDestination,acceptance}}
const esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;')
const div=(c,s,style='')=>'<div class="'+c+'"'+(style?' style="'+style+'"':'')+'>'+s+'</div>',stack=(...x)=>div('stack',x.join('')),card=(...x)=>div('card',x.join('')),flex=(...x)=>div('flex',x.join('')),between=(a,b)=>div('between',a+b),col=(...x)=>div('col',x.join('')),grid=(a,b)=>div('grid2',a+b)
const icon=(n,s=24)=>'<svg aria-hidden="true" width="'+s+'" height="'+s+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="'+(glyph[n]||glyph['file'])+'"/></svg>'
const b=s=>'<b>'+s+'</b>',lead=t=>'<p class="lead">'+t+'</p>',muted=t=>div('muted',t),caption=s=>div('caption',s),lg=s=>div('large',s),color=(s,c='cyan')=>'<span class="'+c+'">'+s+'</span>',tag=(t,c='cyan')=>'<span class="tag '+c+'">'+t+'</span>',tick=(t,c='mint')=>flex(color(icon('check',22),c),b(t)),av=(n='EB')=>div('avatar'+(n==='MC'?' mara':''),n)
function act(d){if(typeof d==='function')return d();if(views[d])return show(d);throw Error('Invalid destination '+d)}
const tap=(html,d,cl='',label='',extra='')=>'<button type="button" class="'+cl+'" data-tap="'+(handlers.push(d)-1)+'" '+(label?'aria-label="'+esc(label)+'"':'')+' '+extra+'>'+html+'</button>'
const btn=(label,d,kind='secondary')=>tap(label,d,'action '+kind),square=(n,d,label)=>tap(icon(n),d,'square',label)
const row=(l,r)=>div('row','<span>'+l+'</span><span>'+r+'</span>'),section=(title,...html)=>div('section',(title?'<h3>'+title+'</h3>':'')+div('group',html.join('')))
const item=(n,t,s,d,c='cyan')=>tap(div('round '+c,icon(n,23))+col(b(t),s?muted(s):'')+color(icon('chevron',20),'chev'),d,'item')
const hint=(t,d,c='amber')=>div('hint '+c,flex(icon(c==='amber'||c==='red'?'alert':c==='mint'?'check':'file',21),b(t))+(d?'<p>'+d+'</p>':''))
const field=(l,k,v='',t='text')=>'<label>'+l+'<input autocomplete="off" data-key="'+k+'" type="'+t+'" value="'+esc(state[k]??v)+'"></label>'
const area=(l,k,v='',rows=3)=>'<label>'+l+'<textarea autocomplete="off" data-key="'+k+'" rows="'+rows+'" class="'+(k==='note'?'noteEdit':'')+'">'+esc(state[k]??v)+'</textarea></label>'
const choice=(l,k,a,v)=>col(b(l),div('choice',a.map(s=>tap(s,()=>{state[k]=s;refresh()},(state[k]??v)===s?'active':'','','aria-pressed="'+((state[k]??v)===s)+'"')).join('')))
function toast(s){$('toast').textContent=s;clearTimeout(notice);notice=setTimeout(()=>$('toast').textContent='',3100)}
function closeSheet(){if($('sheet').open)$('sheet').close()}
function sheet(t,h){$('sheet').innerHTML=stack(between('<h2 id="sheetTitle">'+t+'</h2>',square('close',closeSheet,'Close')),h);if(!$('sheet').open)$('sheet').showModal()}
function confirmDemo(t,d,l,f){sheet(t,stack(lead(d),muted('Simulation only. No patient record or message will change.'),btn(l,()=>{closeSheet();f()},'primary'),btn('Cancel',closeSheet,'plain')))}
function mark(s){state[s]=true;refresh();toast('Saved for this demo')}
D.addEventListener('click',e=>{let el=e.target.closest('[data-tap]');if(el){const d=handlers[+el.dataset.tap];if(el.closest('dialog'))closeSheet();act(d)}})
D.addEventListener('input',e=>{let k=e.target.dataset.key;if(!k)return;state[k]=e.target.value;state.dirty=true;if(['sys','dia','pulse','spo','temp','rr','measured'].includes(k))state.vdone=false;if(['observed','report'].includes(k))state.adone=false;if(k==='note'){state.noteSaved=false;if($('noteState'))$('noteState').innerText='Editing'}if(k==='search')D.querySelectorAll('[data-patient]').forEach(n=>n.hidden=!n.dataset.patient.toLowerCase().includes(state.search.toLowerCase()))})
function show(id,replace=false){
 if(!views[id])throw Error('Missing '+id)
 if(id!==page){if(!replace)prev.push(page);lastpage=page}
 page=id;closeSheet();if(location.hash!=='#'+id){try{history.replaceState(null,'','#'+id)}catch{}}
 render();$('toast').textContent='';let l=D.querySelector('.content');if(l)l.focus({preventScroll:true})
}
function refresh(){let top=D.querySelector('.content')?.scrollTop||0,side=D.querySelector('.side')?.scrollTop||0;render();if(D.querySelector('.content'))D.querySelector('.content').scrollTop=top;if(D.querySelector('.side'))D.querySelector('.side').scrollTop=side}
function back(){show(prev.pop()||'FD01',true)}
function reset(id='FD01'){for(const k of Object.keys(state))delete state[k];prev=[];show(id,true)}
