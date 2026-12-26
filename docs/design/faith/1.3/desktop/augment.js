// Extensions to the baseline reference boards. All records here are fictional.
function persona(b){
 const byRole={'Care manager':'A. Morgan','Scheduler':'L. Ortiz','Visiting nurse':'J. Kim, RN','Care coordinator':'M. Reed','Prescriber':'D. Park','Field clinician':'J. Kim, RN','Revenue integrity':'K. Scott','Interface lead':'R. Patel','Branch supervisor':'M. Chen','Safety lead':'K. Shah','Intake specialist':'R. Jones','Registration lead':'T. Quinn','Integration engineer':'R. Patel','Quality director':'M. Reed','Authorization lead':'A. Lopez','Assessment reviewer':'D. Wells'}
 const backup={CL:'K. Rivera',QA:'E. Torres',RV:'S. West',EX:'L. Clark',AD:'R. Gomez',AS:'M. Tran',CM:'A. Liu',IN:'E. James',WF:'D. Shah',ME:'M. Clark',AC:'A. Morgan',ST:'A. Morgan'}
 return byRole[b.role]||backup[b.id.slice(0,2)]||'J. Kim, RN'
}
const bFind=id=>boards.find(b=>b.id===id)
Object.assign(bFind('OP01'),{rule:'Open the branch schedule with current shift and pending owners visible. Review unassigned visits with coverage kept separate from confirmation.'})
Object.assign(bFind('CL01'),{links:'EV01 CL03 CL04 CM01 IN01'})
Object.assign(bFind('OP09'),{test:'Search for PT-014, confirm the episode and open Eleanor Brooks. Search for PT-029 and ensure the Eleanor details disappear before selecting Nora.',tools:'My team|Active episodes'})
let rosterFilter='',selectedPatient='PT-014'
function bindRoster(){
 const host=root.querySelector('.look'),rows=[...root.querySelectorAll('.tbl tbody tr')]
 host.className='personSearch';host.innerHTML=icon('search',22)+'<input aria-label="Find a patient" placeholder="Name or chart reference" type="search">'
 const input=host.querySelector('input'),panelBody=root.querySelector('.columns.cardpair .flow:last-child .pbody'),status=root.querySelector('.grid-scroll + .between'),details=panelBody.innerHTML
 const open=root.querySelector('.screen-title .primary')
 const entries={'PT-041':[1043,'K. Rivera','Review the chart window before offering Grace a new time.'],'PT-029':[1041,'D. Wells','The visit text failed. Check for an authorized callback before departure.'],'PT-052':[1042,'P. Lin','Liam asked about a new visit time. Keep the old window visible until resolved.'],'PT-062':[1048,'S. Park','Ava’s afternoon nursing visit is confirmed.'],'PT-038':[1044,'C. Hall','Awaiting a clinician response for the current visit window.']}
 function pick(tr){
  rows.forEach(r=>r.classList.toggle('selected',r===tr))
  const name=tr?.cells[0].textContent,ref=tr?.cells[1].textContent
  if(!tr){panelBody.innerHTML='<p>No patient selected.</p>';open.disabled=true;open.textContent='Open overview';return}
  selectedPatient=ref;open.disabled=false
  if(ref==='PT-014'){open.textContent='Open overview';panelBody.innerHTML=details;return}
  const [v,n,action]=entries[ref]
  open.textContent='Review confirmation'
  panelBody.innerHTML=stack(sub(name,ref+' · Visit '+v),row('Team','North'),row('Clinician',n),note('Visit follow-up',action),'<button class="btn" onclick="scVisit('+v+',true)">Review visit '+v+'</button>')
 }
 function filter(){
  rosterFilter=input.value
  const query=rosterFilter.toLowerCase().trim()
  rows.forEach(r=>r.hidden=![r.cells[0],r.cells[1]].some(c=>c.textContent.toLowerCase().includes(query)))
  const visible=rows.filter(r=>!r.hidden);pick(visible.find(r=>r.cells[1].textContent===selectedPatient)||visible[0])
  status.innerHTML='<span class="muted small">'+visible.length+' of 6 sample records</span>'+(query?'<button class="btn" onclick="this.closest(\'.panel\').querySelector(\'input\').value=\'\';this.closest(\'.panel\').querySelector(\'input\').dispatchEvent(new Event(\'input\'))">Clear search</button>':'')
 }
 rows.forEach(tr=>{tr.tabIndex=0;tr.onclick=()=>pick(tr);tr.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();pick(tr)}}})
 open.onclick=e=>{e.stopPropagation();if(!open.disabled){if(selectedPatient==='PT-014')go('CL01');else scVisit(entries[selectedPatient][0],true)}}
 input.value=rosterFilter;input.oninput=filter;filter()
}
function bindMeasures(){
 const box=root.querySelector('.look'),c=document.createElement('button')
 c.className='look';c.style.margin=0;c.innerHTML=box.innerHTML;c.onclick=()=>directory(true);box.replaceWith(c)
 root.querySelectorAll('.tbl tbody tr').forEach(r=>{
  const code=r.cells[0].innerText.trim()
  if(!metrics.records.some(m=>m.id===code))return
  r.tabIndex=0;r.onclick=()=>showMeasure(code);r.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();showMeasure(code)}}
 })
}
