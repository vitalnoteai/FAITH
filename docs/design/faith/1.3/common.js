const pages={},page=b=>{if(pages[b.id])throw Error('Repeated screen');pages[b.id]=b}
const safe=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
Object.assign(paths,{mic:'M8 6a4 4 0 0 1 8 0v6a4 4 0 0 1-8 0zM5 11v1a7 7 0 0 0 14 0v-1M12 19v3m-3 0h6',pause:'M7 4v16h3V4zm7 0v16h3V4z',play:'M6 3v18l15-9z',stop:'M5 5h14v14H5z',send:'M3 3l18 9-18 9 3-9zM6 12h15',trend:'M3 18l7-8 4 4 7-9m-7 0h7v7',heart:'M12 21C6 16 2 13 2 8a5 5 0 0 1 10-1 5 5 0 0 1 10 1c0 5-4 8-10 13Z',flag:'M5 21V3q3-2 7 0t8 0v11q-4 2-8 0t-7 0',headphones:'M3 14v-2a9 9 0 0 1 18 0v2M3 14h5v7H3zm13 0h5v7h-5z',building:'M5 21V3h14v18M2 21h20M9 7h1m4 0h1M9 11h1m4 0h1m-4 10v-5h4v5',clipboard:'M9 4H5v17h14V4h-4M9 2h6v4H9ZM9 12h6m-6 4h5'})
function icon(k,size=21){return '<svg width="'+size+'" height="'+size+'" class="icon" fill="none" viewBox="0 0 24 24" aria-hidden="true" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"><path d="'+(paths[k]||paths.grid)+'"/></svg>'}
function heading(title,subtitle='',actions=''){return '<div class="pgHead"><div><h1>'+safe(title)+'</h1>'+(subtitle?'<div class="muted">'+safe(subtitle)+'</div>':'')+'</div>'+(actions?'<div class="actions">'+actions+'</div>':'')+'</div>'}
function tabs(items,active){return '<nav class="mytabs" aria-label="Sections">'+items.map(([k,t])=>'<button '+(active===k?'aria-current="page"':'')+' onclick="go(\''+k+'\')">'+safe(t)+'</button>').join('')+'</nav>'}
function card(t,body,right='',foot=''){return '<section class="box">'+(t?'<div class="boxHead"><h2>'+safe(t)+'</h2>'+right+'</div>':'')+'<div class="boxBody">'+body+'</div>'+(foot?'<div class="boxFoot">'+foot+'</div>':'')+'</section>'}
function button(label,action,type='secondary',ico=''){return '<button class="action '+type+'" onclick="'+safe(action)+'">'+(ico?icon(ico,20):'')+safe(label)+'</button>'}
function pill(label,color='cyan'){return '<span class="pill '+color+'">'+safe(label)+'</span>'}
function note(title,content,color='cyan'){return '<div class="note '+color+'"><strong>'+safe(title)+'</strong><p>'+safe(content)+'</p></div>'}
function row(a,b){return '<div class="pairRow"><div>'+a+'</div><div>'+b+'</div></div>'}
function detail(t,s){return '<div class="detail"><strong>'+safe(t)+'</strong><div class="small muted">'+safe(s)+'</div></div>'}
const el=id=>document.getElementById(id)
let toastId
function toast(s){el('notice').textContent=s;clearTimeout(toastId);toastId=setTimeout(()=>el('notice').textContent='',3400)}
function closeModal(){el('modal').close();el('modal').innerHTML=''}
function modal(title,html){const d=el('modal');d.innerHTML='<div class="modTop"><h2 id="mt">'+safe(title)+'</h2><button class="sq" onclick="closeModal()" aria-label="Close">'+icon('close')+'</button></div><div class="modalBody">'+html+'</div>';if(!d.open)d.showModal();d.scrollTop=0}
function toggleSize(){const r=document.documentElement;r.dataset.size=r.dataset.size==='large'?'default':'large';document.querySelectorAll('.sizeSwitch').forEach(n=>n.setAttribute('aria-pressed',r.dataset.size==='large'));toast(r.dataset.size==='large'?'Larger text on':'Standard text on')}

