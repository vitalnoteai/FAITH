/* What the pages' buttons do in the browser. The markup says what it wants with data- attributes, so no page carries its own script.
   data-open="id"  data-close  data-href  data-filter="#table"  data-ask="words"  data-toggle="group" data-show="#a,#b"
   data-text-size  data-find="/find"  data-copy="#id"  data-print  data-pick="field=value"  data-say */
(() => {
  const $ = s => document.querySelector(s), all = s => [...document.querySelectorAll(s)]
  const cookie = (k, v, days = 365) => { document.cookie = `${k}=${v}; path=/; max-age=${days * 86400}; samesite=strict` }
  const get = k => (document.cookie.match('(?:^|; )' + k + '=([^;]*)') || [])[1]

  // Phone and tablet, or desktop. The first page after sign-in uses it to pick the right design.
  const touch = matchMedia('(max-width:1119px)').matches || matchMedia('(pointer:coarse)').matches ? 'touch' : 'desk'
  if (get('faith_w') !== touch) { cookie('faith_w', touch); if (document.body.dataset.fits && document.body.dataset.fits !== touch) location.reload() }

  let hide
  const say = t => { const s = $('#snack') || $('#notice'); if (!s) return; s.textContent = t; clearTimeout(hide); hide = setTimeout(() => s.textContent = '', 4200) }
  window.faithSay = say
  if ($('#snack')?.textContent) say($('#snack').textContent)

  const open = id => { const d = document.getElementById(id); if (!d) return; all('dialog[open]').forEach(x => x !== d && x.close()); if (!d.open) d.showModal(); d.querySelector('[autofocus],input:not([type=hidden]),textarea,select')?.focus() }
  const shut = el => el.closest('dialog')?.close()

  document.addEventListener('click', e => {
    const t = e.target.closest('[data-open],[data-close],[data-href],[data-text-size],[data-copy],[data-print],[data-toggle],[data-pick]')
    if (e.target.matches('dialog')) { e.target.close(); return }
    if (!t || t.disabled) return
    const d = t.dataset
    if ('close' in d) return shut(t)
    if (d.pick) { const f = t.closest('form,[data-form]'); d.pick.split('&').forEach(p => { const [k, v] = p.split('='); const i = f.elements ? f.elements[k] : f.querySelector(`[name="${k}"]`); if (i) { i.value = decodeURIComponent(v); i.dispatchEvent(new Event('input', { bubbles: true })) } }); f.querySelectorAll(`[data-pick^="${d.pick.split('=')[0]}="]`).forEach(b => b.setAttribute('aria-pressed', b === t)); return }
    if (d.toggle) { all(`[data-toggle="${d.toggle}"]`).forEach(b => { const on = b === t; b.setAttribute('aria-pressed', on); (b.dataset.show || '').split(',').filter(Boolean).forEach(s => all(s).forEach(x => x.hidden = !on)) }); return }
    if (d.open) { e.preventDefault(); return open(d.open) }
    if ('textSize' in d) { const h = document.documentElement, big = h.dataset.type === 'large' || h.dataset.size === 'large'; if (big) { delete h.dataset.type; delete h.dataset.size } else h.dataset.type = h.dataset.size = 'large'; cookie('faith_text', big ? 'normal' : 'large'); all('[data-text-size][aria-pressed],.sizeSwitch,.iconbox[data-text-size]').forEach(b => b.setAttribute('aria-pressed', !big)); return say(big ? 'Standard text on' : 'Larger text on') }
    if (d.copy) { const x = $(d.copy); navigator.clipboard?.writeText(x.value ?? x.innerText).then(() => say('Copied'), () => say('Select it and copy by hand')); return }
    if ('print' in d) return print()
    if (d.href && !e.target.closest('a,button:not([data-href]),input,label,select')) { if (e.ctrlKey || e.metaKey) window.open(d.href); else location.href = d.href }
  })
  document.addEventListener('keydown', e => {
    const typing = e.target.matches('input,textarea,select,[contenteditable]')
    if (e.key === 'Enter' && e.target.matches('tr[data-href],[role=button][data-href]')) location.href = e.target.dataset.href
    if (typing || $('dialog[open]')) return
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k' || e.key === '/') { e.preventDefault(); open('finder') }
    if (e.key === '?' || e.key === 'F1') { e.preventDefault(); open('guide') }
  })
  all('tr[data-href]').forEach(r => r.tabIndex = 0)

  // One press is one press
  document.addEventListener('submit', e => {
    const f = e.target
    if (f.dataset.ask && !f.dataset.sure) {
      e.preventDefault()
      let d = $('#sure'); if (!d) { d = document.createElement('dialog'); d.id = 'sure'; d.innerHTML = '<div class="overlayBody modalBody"><p class="sure-words"></p><div class="flex actions sure-row"><button type="button" class="btn action primary yes">Yes, do it</button><button type="button" class="btn action" data-close>Not now</button></div></div>'; document.body.append(d) }
      d.querySelector('.sure-words').textContent = f.dataset.ask; d.querySelector('.yes').onclick = () => { f.dataset.sure = 1; d.close(); f.requestSubmit(f._by) }; f._by = e.submitter; d.showModal(); return
    }
    if (f.method === 'post') { if (f.dataset.sent) return e.preventDefault(); f.dataset.sent = 1; setTimeout(() => delete f.dataset.sent, 8000) }
  })

  // Filter the rows of a table or list as someone types
  all('[data-filter]').forEach(i => {
    const run = () => { const q = i.value.toLowerCase().trim(); let n = 0; const rows = all(i.dataset.filter + ' tbody tr,' + i.dataset.filter + ' [data-row]'); rows.forEach(r => { const hit = r.textContent.toLowerCase().includes(q); r.hidden = !hit; n += hit }); const c = $(i.dataset.count || '#none'); if (c) c.textContent = n + ' of ' + rows.length }
    i.addEventListener('input', run); if (i.value) run()
  })
  all('select[data-go]').forEach(s => s.addEventListener('change', () => { if (s.value) location.href = s.value }))
  all('select[data-send],input[data-send]').forEach(s => s.addEventListener('change', () => s.form.requestSubmit()))

  // The finder: patients and screens
  const box = $('#find-words'), out = $('#find-out'); let wait, turn = 0
  if (box) {
    const look = async () => {
      const mine = ++turn
      try {
        const r = await fetch('/find?q=' + encodeURIComponent(box.value), { headers: { Accept: 'application/json' } }), found = await r.json(); if (mine !== turn) return
        out.replaceChildren(...found.map(f => { const a = document.createElement('a'); a.className = 'shortcut pickLine'; a.href = f.href; const k = document.createElement('span'); k.textContent = f.kind; const n = document.createElement('span'); n.className = 'name'; n.textContent = f.name; const u = document.createElement('span'); u.className = 'muted'; u.textContent = f.under; a.append(k, n, u); return a }))
        if (!found.length) out.textContent = 'No matches. Try another name.'
      } catch { out.textContent = 'No connection right now.' }
    }
    box.addEventListener('input', () => { clearTimeout(wait); wait = setTimeout(look, 160) })
    box.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); out.querySelector('a')?.click() } })
    document.getElementById('finder')?.addEventListener('toggle', e => { if (e.newState !== 'closed') look() }); new MutationObserver(() => { if (document.getElementById('finder').open && !out.children.length) look() }).observe(document.getElementById('finder'), { attributes: true })
  }
})()
