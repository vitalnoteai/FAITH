/* What the pages' buttons do in the browser. The markup says what it wants with data- attributes, so no page carries its own script.
   data-open="id"  data-close  data-href  data-filter="#table"  data-ask="words"  data-toggle="group" data-show="#a,#b"
   data-text-size  data-find="/find"  data-copy="#id"  data-print  data-pick="field=value"  data-say
   data-load="/address" (a list that's read by itself, with its own state)  data-again (reads it again)  data-with="key=value" (sent with every list on the page) */
(() => {
  const $ = s => document.querySelector(s), all = s => [...document.querySelectorAll(s)]
  const cookie = (k, v, days = 365) => { document.cookie = `${k}=${v}; path=/; max-age=${days * 86400}; samesite=strict` }
  const get = k => (document.cookie.match('(?:^|; )' + k + '=([^;]*)') || [])[1]

  // Phone and tablet, or desktop. The first page after sign-in uses it to pick the right design.
  const touch = matchMedia('(max-width:1119px)').matches || matchMedia('(pointer:coarse)').matches ? 'touch' : 'desk'
  if (get('faith_w') !== touch) { cookie('faith_w', touch); if (document.body.dataset.fits && document.body.dataset.fits !== touch) location.reload() }

  let hide
  const say = (t, ms = 4200) => { const s = $('#snack') || $('#notice'); if (!s) return; s.textContent = t; clearTimeout(hide); hide = setTimeout(() => s.textContent = '', ms) }
  window.faithSay = say
  if ($('#snack')?.textContent) say($('#snack').textContent)

  const make = (tag, cls, ...kids) => { const x = document.createElement(tag); if (cls) x.className = cls; x.append(...kids.filter(k => k)); return x }
  const button = (words, run, cls = 'btn') => { const x = make('button', cls, words); x.type = 'button'; x.onclick = run; return x }

  // Access can end while a page is open (ST03). The page is wiped first and asked about after, so nothing stays on the screen, in a box, in a list or in what a screen reader would say
  const mark = document.body.dataset.mark, shutAll = () => { document.body.replaceChildren(); document.title = 'FAITH'; try { Object.keys(sessionStorage).forEach(k => /^(typed|sent|place) /.test(k) && sessionStorage.removeItem(k)) } catch { } }
  const wipe = to => { shutAll(); location.replace(to) }
  const progress = $('[data-clock]')
  if (progress) {
    const checkDay = async () => {
      try {
        const response = await fetch('/clock/status', { cache: 'no-store' })
        if (response.redirected || response.status === 403) return wipe('/')
        if (!response.ok) throw new Error()
        const status = await response.json()
        if (status.day !== progress.dataset.clock) return location.replace('/more?day=changed')
        if (status.state === 'working') return setTimeout(checkDay, 2000)
        progress.textContent = status.state === 'ready'
          ? 'The lists for this day are ready.'
          : 'The update stopped. Open My day to try again.'
      } catch {
        progress.textContent = 'Could not check the update. Open My day to check again.'
      }
    }
    checkDay()
  }
  if (mark) {
    let asking; const still = async () => {
      if (asking || document.hidden) return; asking = true
      try { const r = await fetch(`/still?mark=${mark}&patient=${encodeURIComponent(document.body.dataset.patient || '')}`, { headers: { Accept: 'application/json' } }), y = r.redirected || !r.ok ? { out: true } : await r.json(); if (y.out) wipe('/'); else if (!y.ok) wipe('/patterns/permissions?cleared=yes') } catch { } finally { asking = false }          // no line means nobody can say, and a page that was theirs a minute ago stays
    }
    setInterval(still, 60000); addEventListener('focus', still); document.addEventListener('visibilitychange', still); window.faithStill = still
  }
  addEventListener('pageshow', e => { if (e.persisted) { shutAll(); location.reload() } })          // the back button asks the server again, and never shows a page the browser kept

  let came = null          // where the keyboard was when something opened on top
  const open = id => { const d = document.getElementById(id); if (!d) return; if (!d.open && !$('dialog[open]')) came = document.activeElement; all('dialog[open]').forEach(x => x !== d && x.close()); if (!d.open) d.showModal(); d.querySelector('[autofocus],input:not([type=hidden]),textarea,select')?.focus() }
  const shut = el => el.closest('dialog')?.close()

  document.addEventListener('click', e => {
    const t = e.target.closest('[data-open],[data-close],[data-href],[data-text-size],[data-copy],[data-print],[data-toggle],[data-pick]')
    if (e.target.matches('dialog')) { e.target.close(); return }
    if (!t || t.disabled) return
    const d = t.dataset
    if ('close' in d) return shut(t)
    if (d.pick) { const f = t.closest('form,[data-form]'); d.pick.split('&').forEach(p => { const [k, v] = p.split('='); const i = f.elements ? f.elements[k] : f.querySelector(`[name="${k}"]`); if (i) { i.value = decodeURIComponent(v); i.dispatchEvent(new Event('input', { bubbles: true })) } }); f.querySelectorAll(`[data-pick^="${d.pick.split('=')[0]}="]`).forEach(b => b.setAttribute('aria-pressed', b === t)); return }
    if (d.toggle) { all(`[data-toggle="${d.toggle}"]`).forEach(b => { const on = b === t; b.setAttribute('aria-pressed', on); (b.dataset.show || '').split(',').filter(Boolean).forEach(s => all(s).forEach(x => { x.hidden = !on; x.querySelectorAll('input[type=radio]').forEach(i => { if (i.disabled = !!i.closest('[hidden]')) i.checked = false }) })) }); return }          // a choice nobody can see isn't sent
    if (d.open) { e.preventDefault(); return open(d.open) }
    if ('textSize' in d) { const h = document.documentElement, big = h.dataset.type === 'large' || h.dataset.size === 'large'; if (big) { delete h.dataset.type; delete h.dataset.size } else h.dataset.type = h.dataset.size = 'large'; cookie('faith_text', big ? 'normal' : 'large'); all('[data-text-size][aria-pressed],.sizeSwitch,.iconbox[data-text-size]').forEach(b => b.setAttribute('aria-pressed', !big)); return say(big ? 'Standard text on' : 'Larger text on') }
    if (d.copy) { const x = $(d.copy); navigator.clipboard?.writeText(x.value ?? x.innerText).then(() => say('Copied'), () => say('Select it and copy by hand')); return }
    if ('print' in d) return print()
    if (d.href && !e.target.closest('a,button:not([data-href]),input,label,select')) { if (e.ctrlKey || e.metaKey) window.open(d.href); else location.href = d.href }
  })
  document.addEventListener('keydown', e => {
    const typing = e.target.matches('input,textarea,select,[contenteditable]')
    if (e.key === 'Enter' && e.target.matches('tr[data-href],[role=button][data-href]')) location.href = e.target.dataset.href
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); if (!$('dialog[open]')) open('finder'); return }
    if (typing || $('dialog[open]')) return
    if (e.key === '/') { e.preventDefault(); open('finder') }
    if (e.key === '?' || e.key === 'F1') { e.preventDefault(); open('guide') }
  })
  all('tr[data-href]').forEach(r => r.tabIndex = 0)

  // On a narrow page the part someone just picked is below the list, so go to it
  if (innerWidth < 960) $('[data-come-here]')?.scrollIntoView({ block: 'start' })

  // Nothing typed is lost. What's in a box when the page goes away comes back with the page, marked as not saved. When FAITH says no to a form, the same form opens again with what was in it
  const spot = 'typed ' + document.body.dataset.csrf + ' ' + location.pathname, again = get('faith_again'); let sent = null
  if (!document.body.dataset.csrf) try { Object.keys(sessionStorage).forEach(k => k.startsWith('typed ') && sessionStorage.removeItem(k)) } catch { }          // signed out: nothing stays
  else {
    const tick = i => /^(checkbox|radio)$/.test(i.type), name = i => [i.form.getAttribute('action'), i.name, tick(i) ? i.value : ''].join(' ')
    const boxes = () => all('input[name],select[name],textarea[name]').filter(i => i.form?.method === 'post' && !/^(hidden|file|password|submit)$/.test(i.type))
    const touched = i => tick(i) ? i.checked !== i.defaultChecked : i.options ? i.value !== ([...i.options].find(o => o.defaultSelected) || i.options[0])?.value : i.value !== i.defaultValue
    const show = i => { for (let h; h = i.closest('[hidden][id]');) { const b = all('[data-toggle]').find(b => (b.dataset.show || '').split(',').includes('#' + h.id)); b?.click(); if (!b || h.hidden) break } }
    /** What needs attention, at the top of the form, with a link to each box and the words beside it (ST04). The good answers stay as they were typed. */
    const list = (f, told, wrong) => {
      const names = Object.keys(wrong).filter(n => f.elements[n]), top = make('div', 'note red st-fix', make('b', '', names.length === 1 ? 'One thing needs attention' : `${names.length} things need attention`), make('p', '', told)); top.setAttribute('role', 'alert'); top.tabIndex = -1
      const ul = make('ol', 'st-fixes'); names.forEach((n, x) => {
        const i = f.elements[n] instanceof RadioNodeList ? f.elements[n][0] : f.elements[n], id = i.id || (i.id = `fix-${n}`), label = i.closest('label')?.querySelector('span')?.textContent || i.getAttribute('aria-label') || n, say_ = make('small', 'st-wrong red', wrong[n]); say_.id = `${id}-why`
        const a = make('a', '', make('b', '', label), wrong[n] === told ? '' : ' ' + wrong[n]); a.href = '#' + id; a.onclick = e => { e.preventDefault(); show(i); i.focus() }; ul.append(make('li', '', a)); i.setAttribute('aria-invalid', 'true'); i.setAttribute('aria-describedby', say_.id); i.after(say_)
        i.addEventListener('input', () => { i.removeAttribute('aria-invalid'); i.removeAttribute('aria-describedby'); say_.remove() }, { once: true })
      }); top.append(ul); f.prepend(top); show(top); return top
    }
    const bring = (was, back, told, wrong) => {
      let left = 0
      was.boxes.filter(x => back || !x.sent).forEach(x => boxes().filter(i => name(i) === x.name).forEach(i => {
        if (x.sent) show(i)
        if (i.disabled) return; if (tick(i)) i.checked = x.value; else i.value = x.value; if (!x.sent && touched(i)) left++ }))
      const d = back && was.sheet && document.getElementById(was.sheet), f = back && (d ? [...d.querySelectorAll('form')] : [...document.forms]).find(f => f.getAttribute('action') === was.form)
      if (wrong && f && Object.keys(wrong).some(n => f.elements[n])) { const n = list(f, told, wrong); say(''); if (d) open(was.sheet); n.focus(); n.scrollIntoView({ block: 'center' }) }
      else if (d) { const n = make('div', 'note warn', make('b', '', told)); n.setAttribute('role', 'alert'); (f || d.querySelector('.overlayBody')).prepend(n); show(n); say(''); open(was.sheet); n.scrollIntoView({ block: 'center' }) }
      else if (left) say([told, 'There\'s something you typed here that isn\'t saved yet.'].join(' ').trim(), 8000)
    }
    const line_ = 'sent ' + document.body.dataset.csrf; let gone = null
    try {
      const was = JSON.parse(sessionStorage.getItem(spot) || '{"boxes":[]}'); Object.keys(sessionStorage).forEach(k => k.startsWith('typed ') && (k === spot || !k.startsWith('typed ' + document.body.dataset.csrf + ' ')) && sessionStorage.removeItem(k))
      const told = $('#snack')?.textContent || ''; let wrong = null; try { wrong = JSON.parse(decodeURIComponent(get('faith_wrong') || '')) } catch { } if (get('faith_wrong')) cookie('faith_wrong', '', 0)
      const one = JSON.parse(sessionStorage.getItem(line_) || 'null'); if (one && (get('faith_did') || '').split('.').includes(one.once)) sessionStorage.removeItem(line_); else gone = one
      bring(was, !!again, told, wrong)
      // A press whose answer never came back. FAITH is asked what came of it before anybody sends it again (ST08)
      if (gone) {
        const box = make('div', 'note warn st-gone'), put = (tone, title, words, ...more) => { box.className = `note ${tone} st-gone`; box.replaceChildren(make('b', '', title), make('p', '', words), ...more) }; box.setAttribute('role', 'alert'); ($('.stage,#mainFrame main') || document.body).prepend(box)
        const what = gone.words ? `“${gone.words}”` : 'Your last press', done = () => { try { sessionStorage.removeItem(line_) } catch { } }
        const ask = async () => {
          put('warn', 'Checking what came of your last press', `The answer to ${what} never got back to this page. Don't send it again yet.`)
          let r; try { const x = await fetch('/receipt/' + gone.once); r = await x.json() } catch { put('warn', 'No connection yet', `FAITH can't tell if ${what} went through. Don't send it again until it can.`, button('Check again', ask)); return }
          if (r.state === 'done') { done(); put('mint', `It went through at ${r.at}`, `${r.said || ''} Nothing has to be sent again.`.trim()) }
          else if (r.state === 'working') put('warn', 'FAITH is still working on it', 'Don\'t send it again.', button('Check again', ask))
          else if (r.state === 'broke') { done(); put('red', 'FAITH can\'t tell if it finished', `Look for what ${what} was meant to do before you do it again.`) }
          else { done(); const here = gone.path === location.pathname; put('warn', r.state === 'no' ? 'FAITH turned it down' : 'It never reached FAITH', (r.said ? r.said + ' ' : '') + (here ? 'Nothing was saved. What you typed is still in the form.' : 'Nothing was saved.')); if (here) bring(was, true, 'This didn\'t reach FAITH. Nothing was saved.', null) }
        }; ask(); addEventListener('online', () => box.isConnected && ask(), { once: true })
      }
    } catch { }
    if (again) cookie('faith_again', '', 0)
    addEventListener('pagehide', () => { const kept = boxes().filter(touched).map(i => ({ name: name(i), value: tick(i) ? i.checked : i.value, sent: i.form === sent })); try { kept.length || sent ? sessionStorage.setItem(spot, JSON.stringify({ boxes: kept, sheet: sent?.closest('dialog')?.id, form: sent?.getAttribute('action') })) : sessionStorage.removeItem(spot) } catch { } })
  }

  // A file let go anywhere on a page with a drop box goes in the box. Without this the browser opens the file and leaves the page
  const packet = $('.dropzone input[type=file]')
  if (packet) {
    const file = e => [...(e.dataTransfer?.types || [])].includes('Files')
    document.addEventListener('dragover', e => { if (file(e)) e.preventDefault() })
    document.addEventListener('drop', e => { if (!file(e)) return; e.preventDefault(); const one = new DataTransfer(), all_ = e.dataTransfer.files; if (!all_.length) return; one.items.add(all_[0]); packet.files = one.files; packet.focus(); say(all_.length > 1 ? 'One packet at a time. FAITH took the first one.' : all_[0].name + ' is ready. Press Take it in.') })
  }

  // One press is one press
  document.addEventListener('submit', e => {
    const f = e.target
    if (f.dataset.ask && !f.dataset.sure) {
      e.preventDefault()
      let d = $('#sure'); if (!d) { d = document.createElement('dialog'); d.id = 'sure'; d.innerHTML = '<div class="overlayBody modalBody"><p class="sure-words"></p><div class="flex actions sure-row"><button type="button" class="btn action primary yes">Yes, do it</button><button type="button" class="btn action" data-close>Not now</button></div></div>'; document.body.append(d) }
      d.querySelector('.sure-words').textContent = f.dataset.ask; d.querySelector('.yes').onclick = () => { f.dataset.sure = 1; d.close(); f.requestSubmit(f._by) }; f._by = e.submitter; d.showModal(); return
    }
    if (f.method === 'post') { if (f.dataset.sent) return e.preventDefault(); sent = f; f.dataset.sent = 1; if (/^\/(clock|place\/\d+\/back)$/.test(f.getAttribute('action'))) setTimeout(() => say('Working out every patient for that day. It can take a minute.', 9e4), 1200); if (f.elements.once && !f.elements.once_words) { const w = make('input'); w.type = 'hidden'; w.name = 'once_words'; w.value = (e.submitter?.textContent || '').trim().slice(0, 60); f.append(w) } setTimeout(() => delete f.dataset.sent, 8000); try { if (f.elements.once) sessionStorage.setItem('sent ' + document.body.dataset.csrf, JSON.stringify({ once: f.elements.once.value, path: location.pathname, words: (e.submitter?.textContent || '').trim().slice(0, 60) })) } catch { } }
  })

  // Filter the rows of a table or list as someone types. A filter that hides every row says it's the filter, so nobody takes it for an empty list (ST01)
  if (!location.hash) $('[data-first]')?.focus({ preventScroll: true, focusVisible: true })          // where the keyboard starts, without moving the page

  all('[data-filter]').forEach(i => {
    const run = () => {
      const q = i.value.toLowerCase().trim(), rows = all(i.dataset.filter + ' tbody tr,' + i.dataset.filter + ' [data-row]'); let n = 0; rows.forEach(r => { const text = (r.textContent + " " + (r.dataset.terms || "")).toLowerCase(); const hit = r.dataset.terms ? q.split(/\s+/).every(word => text.includes(word)) : text.includes(q); r.hidden = !hit; n += hit }); const c = $(i.dataset.count || '#none'); if (c) c.textContent = n + ' of ' + rows.length
      const list = $(i.dataset.filter), at = list?.closest('table,.grid-scroll') || list; if (!at) return; list.querySelectorAll('.tool-group').forEach(panel => { panel.hidden = !panel.querySelector('[data-row]:not([hidden])') }); i._none?.remove(); i._none = null
      if (q && rows.length && !n) { i._none = make('div', 'st-none', make('b', '', `Nothing matches “${i.value.trim()}”`), make('p', 'muted small', `${rows.length} ${rows.length === 1 ? 'is' : 'are'} on this list. Your filter hides ${rows.length === 1 ? 'it' : 'all of them'}.`), button('Clear the filter', () => { i.value = ''; run(); i.focus() })); i._none.setAttribute('role', 'status'); at.after(i._none) }
    }
    i.addEventListener('input', run); if (i.value) run()
  })
  all('a[data-focus]').forEach(a => a.addEventListener('click', e => { const i = document.getElementById(a.dataset.focus); if (i) { e.preventDefault(); i.focus(); i.scrollIntoView({ block: 'center' }) } }))
  all('select[data-go]').forEach(s => s.addEventListener('change', () => { if (s.value) location.href = s.value }))
  all('select[data-send],input[data-send]').forEach(s => s.addEventListener('change', () => s.form.requestSubmit()))

  // The finder: patients, visits, screens and commands (ST02). It's in the box that opens over a page and on the search page itself
  const DOES = { text: () => $('[data-text-size]')?.click(), print: () => print(), guide: () => open('guide'), lock: () => $('#account form[action="/lock"]')?.requestSubmit() }
  all('[data-find]').forEach(root => {
    const box = root.querySelector('input[type=search]'), out = root.querySelector('[role=listbox]'), count = root.querySelector('[role=status]'), chips = [...root.querySelectorAll('[data-group]')], sheet = root.closest('dialog'); let wait, turn = 0, asked = null, found = [], on = 0, group = '', more = false
    const pick = n => { const l = [...out.querySelectorAll('[role=option]')]; on = l.length ? (n + l.length) % l.length : 0; l.forEach((a, i) => a.setAttribute('aria-selected', i === on)); l[on] ? box.setAttribute('aria-activedescendant', l[on].id) : box.removeAttribute('aria-activedescendant'); l[on]?.scrollIntoView({ block: 'nearest' }) }
    const go = f => { if (f.does) { sheet?.close(); DOES[f.does]?.() } else location.href = f.href }
    const draw = () => {
      const l = found.filter(f => !group || f.group === group), id = box.id; out.replaceChildren(); let was = ''
      l.forEach((f, i) => { if (f.group !== was) { was = f.group; const g = make('div', 'st-group', was); g.setAttribute('role', 'presentation'); out.append(g) } const a = make('a', 'pickLine', root.querySelector(`template[data-ico="${f.kind}"]`)?.content.cloneNode(true), make('span', 'sub', make('b', 'name', f.name), make('span', 'muted small', f.under)), make('span', 'chip mute', f.kind), make('kbd', 'st-key', 'Enter')); a.id = `${id}-${i}`; a.setAttribute('role', 'option'); a.tabIndex = -1; if (f.href) a.href = f.href; else a.href = '#'; a.onclick = e => { if (f.does) { e.preventDefault(); go(f) } }; a.onmousemove = () => on !== i && pick(i); out.append(a) })
      const none = group && found.length ? `No ${group.toLowerCase()} match. ${found.length} elsewhere.` : 'No matches. Try another name.'; if (!l.length) out.append(make('div', 'muted st-zero', none)); count.textContent = !l.length ? none : `${l.length} ${l.length === 1 ? 'match' : 'matches'}` + (more && (!group || group === 'Patients') ? ' shown. More patients match, so keep typing.' : ''); pick(0)
    }
    const look = async () => {
      const mine = ++turn; asked?.abort(); asked = new AbortController(); const slow = setTimeout(() => { if (mine === turn) count.textContent = 'Looking' }, 350)          // a later question cancels an earlier one, so a slow answer never lands on top
      try { const r = await fetch('/find?q=' + encodeURIComponent(box.value), { headers: { Accept: 'application/json' }, signal: asked.signal }), l = await r.json(); if (mine !== turn) return; found = l; more = r.headers.get('X-More') === 'yes'; draw() }
      catch (e) { if (mine !== turn || e.name === 'AbortError') return; found = []; out.replaceChildren(make('div', 'st-zero', make('b', '', 'The search didn\'t come back'), make('p', 'muted small', 'What you typed is still here.'), button('Try again', look))); count.textContent = 'The search didn\'t come back' } finally { clearTimeout(slow) }
    }
    const stop = () => { turn++; asked?.abort(); clearTimeout(wait); box.value = ''; found = []; out.replaceChildren(); count.textContent = ''; group = ''; chips.forEach(c => c.setAttribute('aria-pressed', !c.dataset.group)) }
    box.addEventListener('input', () => { clearTimeout(wait); wait = setTimeout(look, 160) })
    box.addEventListener('keydown', e => {
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); pick(on + (e.key === 'ArrowDown' ? 1 : -1)) }
      else if (e.key === 'Enter') { e.preventDefault(); out.querySelectorAll('[role=option]')[on]?.click() }
      else if (e.key === 'Escape') { e.preventDefault(); if (sheet) return sheet.close(); stop(); (came?.isConnected ? came : $('.stage a,.stage button'))?.focus() }
    })
    chips.forEach((c, i) => { c.addEventListener('click', () => { group = c.dataset.group; chips.forEach(x => x.setAttribute('aria-pressed', x === c)); draw() }); c.addEventListener('keydown', e => { const n = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (n) { const x = chips[(i + n + chips.length) % chips.length]; x.focus(); x.click() } }) })
    if (!sheet) all('[data-open-pick]').forEach(b => b.addEventListener('click', () => out.querySelectorAll('[role=option]')[on]?.click()))
    if (sheet) { new MutationObserver(() => { if (sheet.open && !out.children.length) look() }).observe(sheet, { attributes: true }); sheet.addEventListener('close', () => { stop(); if (came?.isConnected && !$('dialog[open]')) came.focus() }) } else { box.addEventListener('focus', e => { if (e.relatedTarget && !root.contains(e.relatedTarget)) came = e.relatedTarget }); look() }
  })

  // Lists that are read one by one, each with its own state (ST01). A late answer never replaces a newer one, a failed one keeps the last good list and says how old it is, and one line says how the whole reading went
  const lists = all('[data-load]'); if (lists.length) {
    const told = $('#lists-told'), about = new Map(lists.map(x => [x, { turn: 0 }])); let round = 0
    const read = async x => {
      const a = about.get(x), mine = ++a.turn; a.ask?.abort(); a.ask = new AbortController(); const stop = setTimeout(() => a.ask.abort(), +x.dataset.wait || 20000), here = x.contains(document.activeElement) ? document.activeElement.dataset.keep : null; x.setAttribute('aria-busy', 'true')
      try {
        const u = new URL(x.dataset.load, location.origin); all('[data-with][aria-pressed=true]').forEach(b => u.searchParams.append(...b.dataset.with.split('=')))
        const r = await fetch(u, { headers: { 'X-List': '1' }, signal: a.ask.signal }); if (mine !== a.turn) return 'old'; if (r.redirected) return wipe('/'); if (!r.ok) throw r.status
        const h = await r.text(); if (mine !== a.turn) return 'old'; x.innerHTML = h; a.good = x.querySelector('[data-at]')?.dataset.at || 'a moment ago'; x.querySelector(`[data-keep="${here}"]`)?.focus(); return x.querySelector('[data-state]')?.dataset.state || 'whole'
      } catch { if (mine !== a.turn) return 'old'; const t = $(a.good ? '#list-old' : `#${x.id}-failed`); if (a.good) { if (!x.querySelector('.st-old')) { const n = t.content.cloneNode(true); n.querySelectorAll('[data-good]').forEach(y => y.textContent = a.good); (x.querySelector('.pbody') || x).prepend(n); x.querySelectorAll('[data-now]').forEach(y => { y.setAttribute('aria-disabled', 'true'); y.classList.add('off') }) } return 'old list' } const n = t.content.cloneNode(true); n.querySelectorAll('[data-name]').forEach(y => y.textContent = x.dataset.name); x.replaceChildren(n); return 'failed' }
      finally { clearTimeout(stop); if (mine === a.turn) x.removeAttribute('aria-busy') }
    }
    const readAll = async (l = lists) => { const mine = ++round, got = await Promise.all(l.map(read)); if (mine !== round || !told) return; const n = s => got.filter(x => x === s).length, bad = n('failed') + n('old list'), part = n('part'); told.textContent = `${got.length - bad} of ${got.length} ${got.length === 1 ? 'list' : 'lists'} read.` + (part ? ` ${part} ${part === 1 ? 'has' : 'have'} something missing.` : '') + (bad ? ` ${bad} couldn't be read.` : '') }
    document.addEventListener('click', e => { const b = e.target.closest('[data-again]'), w = e.target.closest('[data-with]'); if (e.target.closest('[aria-disabled=true]')) return e.preventDefault(); if (e.target.closest('[data-clear]')) { all('[data-with]').forEach(x => x.setAttribute('aria-pressed', 'false')); readAll() } else if (w) { const on = w.getAttribute('aria-pressed') !== 'true'; all(`[data-with="${w.dataset.with}"]`).forEach(x => x.setAttribute('aria-pressed', on)); readAll() } else if (b) readAll(b.closest('[data-load]') ? [b.closest('[data-load]')] : lists) })
    readAll(); window.faithLists = readAll
  }
})()
