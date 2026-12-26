const custom={}
areaNames.EV='Encounter'
function safe(x){return String(x??'').replace(/[&<>"']/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]))}
let toastTime;
function toast(t){let s=document.getElementById('snack');s.textContent=t;clearTimeout(toastTime);toastTime=setTimeout(()=>s.textContent='',3600)}
function modal(title,html){
 const m=document.getElementById('modalbox')
 m.innerHTML='<div class="overlayHead"><h2 id="mTitle">'+safe(title)+'</h2><button class="iconbox" aria-label="Close" onclick="closeModal()">'+icon('close',22)+'</button></div><div class="overlayBody">'+html+'</div>'
 if(!m.open)m.showModal();m.scrollTop=0;
}
function closeModal(){document.getElementById('modalbox').close()}
