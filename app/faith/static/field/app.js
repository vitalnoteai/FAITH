// The shell of the phone and tablet app: the header, the tabs, what's beside the page, the lock, and getting from one screen to the next (design 1.1, shell.js).
import { $, D, act, add, area, ask, av, b, between, btn, card, caption, closeSheet, col, color, cut, div, field, flex, fresh, from, h, hint, icon, item, lead, lg, muted, onChange, row, section, sheet, show, square, stack, state, t, tag, tap, toast, val, views, wire, refresh } from './kit.js'
import * as d from './data.js'
import * as store from './store.js'
import { look, stop } from './mic.js'
import { SAYS, bar, current, day, differs, doorTo, enter, enterLate, inbox, handed, keepTime, kindOf, link, me, noteState, signedStop, steps, place, shut, signedNote, stillOpen, to, today } from './visit.js'
import { LINKS, goals, plan } from './chart.js'
import { filterResults, mismatch } from './inbox.js'

const differing = (x) => (x.c.medicines || []).filter(differs).length, asking = () => { const L = stillOpen([...(d.it.pack.sent || []), ...d.it.out.filter((r) => r.kind === 'ask').map((r) => ({ ...r.body, waiting: true }))].filter((m) => m.kind === 'Handoff')), no = L.filter((m) => m.cant).length, n = L.filter((m) => !m.taken && !m.cant).length; return no ? `${no} couldn\'t be taken` : n ? `${n} waiting on an answer` : 'Nothing waiting on an answer' }, handTo = () => { const v = current() || today().find((y) => y.may_open); return v ? to('CL12', v.id) : () => { state.queue = 'Messages'; go('INBOX') } }
const lastNote = (x) => (x.c.documents || []).filter((y) => y.visit_id && y.dated).sort((a, z) => a.dated < z.dated ? 1 : -1)[0]
const LOGO = '/static/horizontal.svg', GLOBAL = ['FD01', 'WEEK', 'STOP', 'PATIENTS', 'INBOX', 'OFFER', 'MORE', 'INDEX', 'SYNC'], small = () => innerWidth < 700
let page = 'FD01', arg = '', prev = [], x = {}, asleep = true, touched = Date.now(), gate = ''
const chartPage = (p = page) => /^CL/.test(p) && !['CL08', 'CL12'].includes(p), VISITS = ['PREP', 'ARRIVAL', 'MISSED', 'VISIT', 'VITALS', 'ASSESS', 'SCORES', 'TASKS', 'REPORT', 'SIGNED', 'MARA', 'CL08', 'SECT', 'REVIEW', 'SIGN', 'DONE', 'PLACE', 'RECONNECT']

/** What this screen is about: the visit, its patient, and the chart that's on the device. */
function about(p, a) {
  const [id, sub] = a.split('/'), y = { page: p, id, sub, sub0: a }
  if (p === 'CONFLICT') { y.m = mismatch(a); y.pid = y.m?.patient } else if (p === 'THREAD') y.pid = d.it.pack.inbox.find((i) => i.id === a)?.patient
  else { live(y, 'v', () => d.visit(id)); y.pid = y.v?.patient || (d.it.pack.patients.some((q) => q.id === id) ? id : undefined) }
  if (y.pid) { live(y, 'p', () => d.patient(y.pid)); live(y, 'c', () => d.chart(y.pid)) } return y
}
/** Looked up each time it's asked for. The office can answer while a question is up, and a yes is about the visit the way it is now, and not the way it was when the page was drawn. */
const live = (y, k, f) => { let was; Object.defineProperty(y, k, { enumerable: true, get: () => was = f() || was }) }
function go(where, replace = false) {
  const [p, ...r] = String(where).split('/'), a = r.join('/'); if (!views[p]) return go('FD01', true)
  if (`${p}/${a}` !== `${page}/${arg}` && !replace) prev.push(`${page}/${arg}`)
  if (state.listening) stop(); page = p; arg = a; delete state.more; delete state.read; closeSheet(); const hash = '#' + p + (a ? '/' + a : ''); if (location.hash !== hash) history.replaceState(null, '', hash)
  render(); $('toast').textContent = ''; D.querySelector('.content')?.focus({ preventScroll: true }); const at = D.querySelector('.side .rail-link.active'), s = at?.closest('.side'); if (at && s.scrollHeight > s.clientHeight) s.scrollTop = Math.max(0, at.offsetTop - s.offsetTop - s.clientHeight / 2)          // the menu opens where you are
}
const back = () => go(prev.pop() || (chartPage() && page !== 'CL01' ? to('CL01', x.pid) : 'FD01'), true)
wire(go, () => { const at = (s) => D.querySelector(s)?.scrollTop || 0, a = at('.content'), s = at('.side'), el = D.activeElement, k = el?.dataset?.key, i = el?.selectionStart, j = el?.selectionEnd; render(); if (D.querySelector('.content')) D.querySelector('.content').scrollTop = a; if (D.querySelector('.side')) D.querySelector('.side').scrollTop = s; if (k) { const n = D.querySelector(`[data-key="${CSS.escape(k)}"]`); if (n) { n.focus({ preventScroll: true }); try { n.setSelectionRange(i, j) } catch {} } } }, (e, again) => {
  if (e.taken) return; if (e.signed) { const v = d.visit(e.visit); return signedStop(v, to('CL10', v.patient), () => act(again)) }
  if (!e.unkept) throw e
  refresh(); sheet('That isn\'t saved', lead('This device is out of room, so it couldn\'t be written down. If you typed it, it\'s still in its box.'), muted('Take some pictures or videos off the device, then save it again.'), btn('OK', closeSheet, 'primary'))
})

function navigation() {
  const on = page === 'PATIENTS' || chartPage() ? 'PATIENTS' : ['INBOX', 'THREAD', 'MARA', 'CONFLICT', 'OFFER'].includes(page) ? 'INBOX' : ['MORE', 'INDEX', 'SYNC', 'RECONNECT'].includes(page) ? page : 'FD01'
  return h('<nav class="nav" aria-label="Main">' + [['calendar', 'Today', 'FD01'], ['users', 'Patients', 'PATIENTS'], ['message', 'Inbox', 'INBOX'], ['grid', 'Tasks', 'INDEX']].map(([i, l, g]) => t(tap([icon(i, 25), l], g, on === g ? 'active' : '', '', on === g ? 'aria-current="page"' : ''))).join('') + '</nav>')
}
const syncLabel = (s, c) => [div('sync-label', [icon(c === 'mint' ? 'sync' : 'alert', 20), 'Sync']), s]
function header() {
  const [s, c] = link()
  const sync = tap(syncLabel(s, c), 'SYNC', 'status ' + c)
  const settings = square(av(d.person().name), 'MORE', 'My settings', 'Settings')
  return h(`<header class="top"><img alt="FAITH" src="${LOGO}">${navigation()}${div('flex topright', [sync, settings])}</header>`)
}
// A chart may have several stops. Choose the visit before entering its note.
function visitTab(note = false) {
  const list = x.v ? [x.v] : d.visits().filter((v) => v.patient === x.pid)
  const choices = note ? list.filter((v) => v.may_open && !d.missed(v)) : list
  const open = (v) => note ? to('CL08', v.id) : v.may_open && !today().includes(v) ? enterLate(v) : enter(v)
  if (choices.length < 2) return choices.length ? open(choices[0]) : null
  return () => sheet(note ? 'Choose a visit note' : 'Choose a visit', choices.map((v) =>
    item('calendar', v.name, [d.day(v.date), v.start && d.hm(v.start), v.id].filter(Boolean).join(' · '), open(v))))
}
function subject() {
  const goBack = square(icon('back', 26), back, 'Go back', 'Back', 'back square')
  const name = x.p?.name || 'A patient', bits = chartPage() || !x.v ? `${x.pid || ''}${x.p?.born ? ` · born ${+x.p.born.slice(5, 7)}/${+x.p.born.slice(8, 10)}/${x.p.born.slice(0, 4)}` : ''}` : `${x.pid} · ${d.person().role === 'AIDE' ? 'Aide' : d.person().role} visit ${d.day(x.v.date)}`
  const T = [['Visit', visitTab()], ['Chart', x.pid && to('CL01', x.pid)], ['Note', visitTab(true)]], on = chartPage() ? 'Chart' : ['CL08', 'SECT', 'SIGN', 'PLACE'].includes(page) ? 'Note' : 'Visit'
  if (page === 'MARA' || page === 'CONFLICT') {          // one thing seen twice: what was decided at the bedside, and what the chart says
    const w = page === 'MARA' ? x.v : d.visit(x.m?.visit || '') || d.visits().find((y) => y.patient === x.pid), m = page === 'CONFLICT' ? x.m : (x.c?.['mismatch-visit'] || []).find((y) => y.state === 'open')
    return [div('detailbar', [goBack, av(name), div('col fill', [h(`<h2>${t(name)}</h2>`), muted(w ? `${d.day(w.date)} · ${w.name}` : bits)])]), div('tab', [tap('Decision', w && d.arrived(w) ? to('MARA', w.id) : () => toast('You aren\'t in a visit with this patient, so there\'s no decision to record.'), page === 'MARA' ? 'active' : '', '', `aria-pressed="${page === 'MARA'}"`), tap('Compare', m ? to('CONFLICT', m.key) : () => toast('Nothing in this chart disagrees right now.'), page === 'CONFLICT' ? 'active' : '', '', `aria-pressed="${page === 'CONFLICT'}"`)])]
  }
  return [div('detailbar', [goBack, av(name), div('col fill', [h(`<h2>${t(name)}</h2>`), muted(bits)])]), div('tab', T.filter(([, g]) => g).map(([n, g]) => tap(n, g, n === on ? 'active' : '', '', `aria-pressed="${n === on}"`)))]
}
const rail = (g, i, title, s) => tap([color(icon(i, 23), 'cyan'), col(b(title), s ? muted(s) : '')], g, 'rail-link' + (g === `${page}${arg ? '/' + arg : ''}` ? ' active' : ''), '', g === `${page}${arg ? '/' + arg : ''}` ? 'aria-current="true"' : '')
function side() {
  if (['FD01', 'WEEK', 'STOP', 'PREP', 'ARRIVAL', 'MISSED'].includes(page)) return stack(day(x), btn([icon('users'), ' My patients'], 'PATIENTS'))
  if (chartPage() && x.pid) return stack(lg('Patient chart'), rail(to('CL01', x.pid), 'user', 'Overview'), LINKS.map(([id, i, n]) => rail(to(id, x.pid), i, n)))
  if (['INBOX', 'THREAD', 'MARA', 'CONFLICT', 'OFFER'].includes(page)) { const L = inbox().slice(0, 7); return stack(lg('Team inbox'), rail('INBOX', 'message', 'All work'), L.map((i) => rail(doorTo(i), i.kind === 'message' ? 'users' : 'file', i.patient ? d.name(i.patient) : i.title, i.kind === 'offer' ? `${d.day(i.about.day)}, ${i.about.town || i.about.branch}` : i.title))) }
  if (!x.v) return stack(lg('Workspace'), [['FD01', 'calendar', 'Today'], ['PATIENTS', 'users', 'My patients'], ['SYNC', 'sync', 'Sync status'], ['MORE', 'settings', 'Preferences'], ['INDEX', 'layers', 'Find a task']].map((a) => rail(...a)), hint('Made-up patients', 'Nobody here is real.', 'cyan'))
  return stack(lg(kindOf(x.v)), col(b(d.name(x.v.patient)), muted(`${x.v.name} · ${d.day(x.v.date)}`)), bar(x.v), rail(to('VISIT', x), 'grid', 'Visit overview'), steps(x.v).map(([p, i, n, s]) => rail(place(p, x), i, n, s)), btn('Open patient chart', to('CL01', x.pid)))
}
function aside() {
  if (page === 'STOP') return stack(lg('Route notes'), hint('Schedule only', 'The appointment and the chart are separate. The chart opens from your patients.', 'cyan'))
  if (['FD01', 'WEEK', 'PREP', 'ARRIVAL', 'MISSED'].includes(page)) { const T = today(), v = x.v || current(), times = T.map((y) => y.start).filter(Boolean).sort(); return stack(lg('Shift overview'), card(caption('Today\'s visits'), lg(T.length ? `${times.length} of ${T.length} with a start time` : 'None scheduled'), times.length ? row('First start', d.hm(times[0])) : '', times.length > 1 ? row('Last start', d.hm(times.at(-1))) : ''), v ? section(d.name(v.patient), item('calendar', 'Visit details', v.name, to('PREP', v.id), 'mint'), item('users', 'Care team', handed(v, 'Hand something over')[0], to('CL12', v.id))) : '', hint('Reminder', 'Being on the schedule doesn\'t start a visit. It starts when you check in at the home.', 'cyan')) }
  if ((page === 'CONFLICT' || page === 'MARA') && x.pid) { const m = x.m || (x.c?.['mismatch-visit'] || []).find((y) => y.state === 'open'), o = x.c && plan(x); return stack(lg('Source record'), card(b(d.name(x.pid)), muted(x.v ? `${d.day(x.v.date)} · ${x.v.name}` : `${x.pid}${m?.date ? ` · ${d.day(m.date)}` : ''}`), o ? lead(`${o.kind}, ${d.day(o.taken)}`) : '', m ? col(muted('Owner'), b(m.who)) : ''), m ? hint('Conflict open', 'Both entries stay as they were written. A correction goes beside the first one.', 'amber') : hint('Nothing disagrees', 'What you record here goes in the note in their words.', 'cyan'), page === 'MARA' && m ? btn('Compare versions', to('CONFLICT', m.key)) : btn('Open the chart', to('CL01', x.pid))) }
  if (x.pid && x.c) { const r = (x.c.reading || []).at(-1), g = goals(x); const v = x.v || d.visits().find((y) => y.patient === x.pid && d.arrived(y)), now = v && v.may_open && d.arrived(v) && d.note(v.id).lines.filter((l) => l.section === 'assessment').map((l) => l.text).join('. '); return stack(lg('Chart context'), g ? card(caption('Goals on the plan of care'), lead(g), muted(`${plan(x).kind} · ${d.day(plan(x).taken)}`)) : '', now ? div('evidence', [b('This visit'), lead(cut(now, 160))]) : r ? div('evidence', [b(`Last readings, ${d.day(r.date)}`), lead([r.values.bp && `Blood pressure ${r.values.bp}`, r.values.pulse && `pulse ${r.values.pulse}`, r.values.oxygen && `oxygen ${r.values.oxygen}%`, r.values.pain != null && `pain ${r.values.pain}`].filter(Boolean).join(', '))]) : '', section('Evidence', v && v.may_open && v.type !== 'AIDE' && d.arrived(v) ? item('activity', 'Readings', d.note(v.id).lines.some((l) => l.section === 'vital_signs') ? 'Saved' : 'Enter readings', to('VITALS', v.id)) : item('note', 'Last note', lastNote(x) ? `${lastNote(x).author}, ${d.day(lastNote(x).dated)}` : 'None yet', to('CL09', x.pid)), item('meds', 'Medication list', differing(x) ? `${differing(x)} don't match` : `${(x.c.medicines || []).length} on it`, to('CL07', x.pid), differing(x) ? 'amber' : 'cyan')), muted(`${x.pid} · as of ${d.age(d.it.pack.now)}`)) }
  return stack(lg('My shift'), col(muted('Clinician'), b(me())), col(muted('Branch'), b(d.person().branch || 'All')), section('Shortcuts', item('clock', 'Schedule', `${today().length} assigned visits`, 'FD01'), item('users', 'Handoff', asking(), handTo())), muted('Made-up patients only.'))
}
const say = (v) => typeof v === 'function' ? v(x) : v, NEEDS_VISIT = new Set([...VISITS])
function screen() {
  const s = views[page]
  if (NEEDS_VISIT.has(page) && !x.v) return [hint('This visit isn\'t on this device', 'It may be finished, or it belongs to another day.', 'cyan'), 'Back to my day', 'FD01']
  if ((chartPage() || page === 'CL12') && !x.pid) return [hint('This patient isn\'t one of yours', '', 'cyan'), 'Back to patients', 'PATIENTS']
  if ((chartPage() || page === 'CL12') && !x.c) { if (d.it.link !== 'offline' && !state['got:' + x.pid]) { state['got:' + x.pid] = true; d.fetchChart(x.pid).then(() => { x = about(page, arg); refresh() }).catch((e) => { state.no = e.says || 'It needs signal.'; refresh() }) } return [state.no || d.it.link === 'offline' ? hint('This chart isn\'t on this device', state.no || 'Only today\'s charts are here. This one needs signal.', 'amber', btn('Try again', () => { delete state['got:' + x.pid]; delete state.no; refresh() })) : muted('Getting the chart…'), 'Back to patients', 'PATIENTS'] }
  if (VISITS.includes(page) && !['PREP', 'ARRIVAL', 'MISSED', 'RECONNECT'].includes(page) && !x.v.may_open) return [hint('You can\'t open this visit', x.v.why_not), 'Back to my day', 'FD01']
  if (['VITALS', 'ASSESS', 'TASKS', 'MARA', 'SIGNED', 'CL08', 'SECT'].includes(page) && shut(x)) return [signedNote(x), 'Back to the visit', () => go(to('VISIT', x))]
  return [s.renderer(x), say(s.label), s.go]
}
function render() {
  fresh(); D.documentElement.style.fontSize = d.it.large ? '115%' : '100%'
  if (asleep || !d.it.pack) return gate_()
  x = about(page, arg); d.closeUp(x.v && VISITS.includes(page) && !['PLACE', 'DONE'].includes(page) ? x.v.id : null); d.it.here = x.v && VISITS.includes(page) ? x.v.id : x.pid ? 'chart:' + x.pid : page === 'OFFER' && arg ? 'offer:' + arg : null; from(d.it.here ? d.work(d.it.here).box : state)          // what's typed on a visit or a chart is kept on the device as it's typed
  const s = views[page], name = typeof s.title === 'function' && NEEDS_VISIT.has(page) && !x.v ? 'The visit' : say(s.title), [body, label, to_] = screen(), bare = GLOBAL.includes(page) || (page === 'THREAD' || page === 'CONFLICT') && !x.pid
  D.title = `${name} · FAITH`
  $('app').innerHTML = t([header(), h('<div class="workspace"><aside class="side">'), side(), h('</aside><main class="pane">'), bare ? '' : subject(), h('<div class="content" tabindex="-1">'), stack(page === 'FD01' ? '' : div('between', [h(`<h1>${t(name)}</h1>`), ['INBOX', 'PATIENTS'].includes(page) && d.person().branch !== 'All' ? tag(d.person().branch) : '']), body), h('</div>'), label ? div('barfoot', btn(label, typeof to_ === 'function' ? () => to_(x) : to_, 'primary')) : '', h('</main><aside class="aside">'), aside(), h('</aside></div>'), navigation()])
  if (page === 'PATIENTS' || page === 'INDEX') filterResults()
}
onChange((k) => {
  if (!d.it.here) return
  const w = d.work(d.it.here)
  if (k === 'note' && w.box.fix && !val('note').trim()) { delete w.box.fix; refresh() }
  w.about ||= d.about(d.it.here)
  d.typed()
  if (k === 'note' && page === 'CL08' && $('noteState')) {
    $('noteState').textContent = noteState(x)
    if ($('noteSync')) $('noteSync').hidden = !!val('note').trim()
    D.querySelector('.pane .barfoot button').textContent = views.CL08.label(x)
  }
})

// ---- The lock. Nothing about a patient is on the screen until the code is in
let who = null, wrong = 0, busy = false, whole = true, cleared = null, elsewhere = false, unsent = [], reads = null, before = null, foreign = '', agency = ''
const things = (n) => `${n} ${n === 1 ? 'thing' : 'things'}`
function gate_() {
  const cover = (...z) => { $('app').innerHTML = t([h(`<header class="top"><img alt="FAITH" src="${LOGO}"></header>`), h('<div class="workspace"><main class="pane"><div class="content gate" tabindex="-1">'), stack(...z), h('</div></main></div>')]); const i = D.querySelector('.gate input'); if (i && D.activeElement !== i) i.focus() }
  const code = (l, k) => h(`<label>${l}<input data-key="${k}" type="password" inputmode="numeric" autocomplete="off" maxlength="12" class="code" value=""></label>`)
  from(state)
  if (gate === 'office') return cover(h('<h1>This is for visits</h1>'), lead('Clinicians and aides do their visits here. Your own work is on the office side.'), btn('Open the office side', () => { location.href = '/' }, 'primary'))
  if (gate === 'ended') return cover(h('<h1>This device was cleared</h1>'), lead('It was set up for a trial of FAITH, and the office has cleared that trial for good.' + (whole ? ' Everything the trial kept here is gone.' : '')), whole ? '' : hint('Close your other FAITH tabs', 'One of them still has some of the trial open. The rest goes once it\'s closed and you open FAITH again.'), store.last() && store.last().copy !== cleared ? hint('Other work is still here', `What ${store.last().name} hasn't sent yet wasn't part of the trial. It's still on this device, locked.`) : '', btn('Sign in', () => { location.href = '/sign-in' }, 'primary'))
  if (gate === 'unsent') return cover(h('<h1>Something here never reached the office</h1>'), lead('This device was used for a trial of FAITH, and the office has cleared that trial for good. What\'s listed here was written on this device and never got there.'), section('', unsent.map((u) => row(u.who.name, things(u.had)))), unsent.map((u) => btn(unsent.length > 1 ? `Read ${u.who.name}'s first` : 'Read it first', () => { reads = { who: u.who }; gate = 'reading'; render() }, 'primary')), btn('Erase it', erase), btn('Decide later', () => start(true), 'plain'))
  if (gate === 'reading' && !reads.rows) return cover(h('<h1>Read it first</h1>'), lead(`It opens with the code ${reads.who.name} picked.`), code('The code', 'code'), btn('Open', readIt, 'primary'), wrong ? hint('That code didn\'t match', `${wrong} ${wrong === 1 ? 'try' : 'tries'} so far.`) : '', btn('Go back', () => start(), 'plain'))
  if (gate === 'reading') return cover(h('<h1>What never got there</h1>'), lead('Write down anything about a real person somewhere safe. It\'s gone from this device once it\'s erased.'), reads.rows.map((r) => card(muted([r.name, r.half ? 'Typed, and never sent' : `${d.day(r.at)}, ${d.hm(r.at)}`].filter(Boolean).join(' · ')), lead(r.body?.text || r.body?.words || SAYS[r.kind] || 'Something entered'))), btn('Erase it', erase, 'primary'), btn('Go back', () => start(), 'plain'))
  if (gate === 'cut') return cover(h('<h1>Could not load your schedule</h1>'), lead('Check your connection and try again. Your work on this device is still here.'), btn('Try again', wake, 'primary'))
  if (!who) return cover(h('<h1>Sign in first</h1>'), lead(gate === 'updated' ? 'FAITH was updated, and it needs signal once before it opens again. Everything you wrote is still on this device, locked with your code.' : gate === 'offline' ? 'There\'s no signal, and nobody has set this device up yet.' : 'Connect to the internet and sign in to set up this device. After setup, you can open saved visits offline.'), btn('Sign in', () => { location.href = '/sign-in' }, 'primary'))
  if (gate === 'older') return cover(h('<h1>Welcome back</h1>'), lead(`${who.name}, FAITH was updated. Put in the code you've been using, and everything on this device comes along.`), before.had ? hint(`${things(before.had)} here ${before.had === 1 ? 'hasn\'t' : 'haven\'t'} reached the office`, 'They go as soon as you\'re in.', 'cyan') : '', code('Your code', 'code'), btn(busy ? 'Opening…' : 'Open', openOlder, 'primary'), wrong ? hint(wrong > 4 ? 'Wait a moment, then try again' : 'That code didn\'t match', `${wrong} ${wrong === 1 ? 'try' : 'tries'} so far.`) : '', btn('I don\'t know that code', () => ask('Start with a new code?', `${before.had ? `${things(before.had)} that never reached the office` : 'What\'s here'} can't be opened without the old one. It stays on this device, locked.`, 'Pick a new code', () => { gate = 'new'; wrong = 0; render() }), 'plain'))
  if (gate === 'new') return cover(h('<h1>Lock this device</h1>'), lead(`${who.name}, choose a code with at least six digits. You’ll use it to open your saved visits on this device, even offline.`), foreign ? hint(foreign === '?' ? 'Older work here doesn\'t say whose it is' : 'Older work here isn\'t from this agency', `${foreign === '?' ? 'FAITH can\'t tell which agency it was written for.' : `It was written for ${foreign}.`} It stays on this device, locked with the code it had, and none of it goes here.`) : '', code('New code', 'code'), code('Confirm code', 'code2'), btn(busy ? 'Setting up…' : 'Set my code', setCode, 'primary'), muted('FAITH can\'t look this code up. If you forget it, what hasn\'t been sent from this device can\'t be opened.'), store.safe ? '' : hint('This connection can\'t be locked', 'Nothing will be stored on this device, so keep the page open until everything is sent.'))
  cover(h('<h1>Welcome back</h1>'), lead(who.name), elsewhere ? hint('FAITH is open in another tab', 'One tab at a time has your work open. Put your code in to carry on in this one.', 'cyan') : '', d.inHands() ? hint('Keep this page open', 'This device is out of room, so what you typed last is only on this page. Put your code in and it\'s still in its box.', 'red') : '', code('Your code', 'code'), btn(busy ? 'Opening…' : 'Open', openCode, 'primary'), wrong ? hint(wrong > 4 ? 'Wait a moment, then try again' : 'That code didn\'t match', `${wrong} ${wrong === 1 ? 'try' : 'tries'} so far.`) : '', btn('Someone else is using this device', () => sheet('Someone else?', lead(`${who.name}'s work stays here, locked. Sign in as yourself to set up your own.`), btn('Sign in', () => { location.href = '/sign-in' }, 'primary')), 'plain'))
}
const read = (k) => D.querySelector(`[data-key="${k}"]`)?.value || ''
async function setCode() { const a = read('code'), z = read('code2'); if (busy) return; if (!/^\d{6,}$/.test(a)) return toast('Use six numbers or more.'); if (/^(\d)\1+$/.test(a) || '01234567890123456789'.includes(a) || '98765432109876543210'.includes(a)) return toast('Pick one that\'s harder to guess.'); if (a !== z) return toast('The two don\'t match.'); busy = true
  const m = await d.whoami().catch(() => null); if (m && (m.id !== who.id || m.copy !== who.copy)) return location.reload()          // somebody else signed in while this was on the screen
  let ok = true; try { ok = await store.make(who, a) } catch { return toast('This device is out of room. Free some space, then set your code.') } finally { busy = false } if (!ok) return location.reload(); await wake() }
async function openCode() { if (busy) return; busy = true; if (wrong > 4) await new Promise((r) => setTimeout(r, Math.min(30, 2 ** (wrong - 4)) * 1000)); let ok; try { ok = await store.unlock(who, read('code')) } finally { busy = false } if (ok === null) return location.reload(); if (!ok) { wrong++; return render() } wrong = 0; await wake() }
/** The drawer this device had before the update. Its own day says whose it is and which agency it was written for. */
async function openOlder() { if (busy) return; busy = true; let r; try { if (wrong > 4) await new Promise((y) => setTimeout(y, Math.min(30, 2 ** (wrong - 4)) * 1000)); r = await store.bring(who, read('code'), (p, n) => p ? p.agency === agency && p.me?.id === who.id && p.me.name === who.name : !n) } catch { return toast('This device is out of room. Free some space, then open it.') } finally { busy = false }
  if (r === false) { wrong++; return render() } wrong = 0; if (r !== true) { foreign = r || ''; gate = 'new'; return render() } if (!await store.unlock(who, read('code'))) return location.reload(); await wake() }
D.addEventListener('keydown', (e) => { if (e.key === 'Enter' && asleep && e.target.matches('.code')) { e.preventDefault(); gate === 'new' ? (e.target.dataset.key === 'code' ? D.querySelector('[data-key="code2"]').focus() : setCode()) : gate === 'reading' ? readIt() : gate === 'older' ? openOlder() : openCode() } })
D.addEventListener('input', () => { touched = Date.now(); const l = views[page]?.label, m = D.querySelector('.barfoot .primary'); if (typeof l === 'function' && m && x?.v && (page === 'REPORT' || !shut(x))) m.textContent = say(l) }); D.addEventListener('pointerdown', () => { touched = Date.now() })
/** What the trial left unsent goes only when somebody says so. */
const erase = () => ask('Erase it for good?', `${things(unsent.reduce((n, u) => n + u.had, 0))} that never reached the office. Nobody can get it back.`, 'Erase it', async () => { whole = true; for (const c of new Set(unsent.map((u) => u.who.copy))) { cleared = c; if (!await store.wipe(c)) whole = false } unsent = []; reads = null; wrong = 0; gate = 'ended'; render() })
async function readIt() { if (busy) return; busy = true; let r; try { if (wrong > 4) await new Promise((y) => setTimeout(y, Math.min(30, 2 ** (wrong - 4)) * 1000)); r = await store.readUnsent(reads.who, read('code'), d.unwent) } finally { busy = false } if (!r) wrong++; else { reads.rows = r; wrong = 0 } render() }
async function wake() { elsewhere = false; await d.wake(who); delete state.code; delete state.code2; if (!d.it.pack) { d.it.pack = null; $('app').innerHTML = t(div('content gate', stack(h('<h1>Getting your day</h1>'), muted('Your visits and their charts are coming down to this device.')))); try { await d.whoami(); await d.pull() } catch (e) { if (e.someone) return location.reload(); if (e.out) { who = null; gate = '' } else gate = 'cut'; return render() } } asleep = false; look().then(() => refresh()); store.room().then((r) => { state.room = r }); store.older(who).then((o) => { state.older = o; if (o && page === 'SYNC') refresh() }).catch(() => {}); const [p, ...r] = location.hash.slice(1).split('/'); go(views[p] ? [p, ...r].join('/') : 'FD01', true); d.sync() }
const shutIt = () => { asleep = true; closeSheet(); $('toast').textContent = ''; d.asleep(); store.lock(); gate = 'code'; render() }
const sleep = () => { stop(); return d.flush().catch(() => {}).finally(shutIt) }
store.onLeave(() => { elsewhere = true; return sleep() }); D.addEventListener('faith:taken', () => { if (asleep) return; stop(); elsewhere = true; shutIt() })          // one tab at a time
D.addEventListener('faith:lost', () => { if (!asleep) sheet('Keep this page open', lead('This browser just cleared everything FAITH kept on this device. What\'s on your screen is still here, and nowhere else until it\'s sent.'), btn('OK', closeSheet, 'primary')) })
D.addEventListener('faith:lock', () => sleep()); addEventListener('storage', (e) => { if (e.key === 'faith_device' && asleep && who && store.last()?.copy !== who.copy) location.reload() })          // another tab made this device over to another copy
D.addEventListener('faith:ended', (e) => { cleared = e.detail.copy; unsent = e.detail.unsent || []; stop(); asleep = true; closeSheet(); d.asleep(); store.lock(); who = null; gate = unsent.length ? 'unsent' : 'ended'; for (const k of Object.keys(state)) delete state[k]; render() })
D.addEventListener('faith:out', async () => { await d.flush().catch(() => {}); if (d.loose() && !state.outAnyway) return ask('Sign out anyway?', 'This device is out of room, so what you typed and didn\'t save can\'t be kept. Signing out loses it.', 'Sign out', () => { state.outAnyway = true; D.dispatchEvent(new Event('faith:out')) })
  delete state.outAnyway; let ok = false; try { await d.whoami(); const f = new FormData(); f.set('csrf', d.it.csrf); await fetch('/sign-out', { method: 'POST', body: f, redirect: 'manual' }); ok = true } catch {} await sleep(); if (ok) location.href = '/sign-in' })
const CHARTING = ['VITALS', 'ASSESS', 'SCORES', 'TASKS', 'REPORT', 'SIGNED', 'MARA', 'CL08', 'SECT', 'REVIEW', 'SIGN']; setInterval(() => { if (!asleep && x.v && CHARTING.includes(page)) d.spend(x.v.id, 5); keepTime() }, 5e3)
const MINUTES = 15          // after this long without a touch the charts are locked again
setInterval(() => { if (!asleep && Date.now() - touched > MINUTES * 60e3 && !state.listening) sleep(); else if (!asleep && !D.hidden && (d.it.out.some((r) => !r.why) || d.unsaid().length || Date.now() - d.it.got > 300e3)) d.sync() }, 30e3)

d.onData(() => { if (asleep) return; const el = D.activeElement; if (el?.matches?.('input,textarea') || $('sheet').open) { const s = D.querySelector('.status'); if (s) { const [n, c] = link(); s.className = 'status ' + c; s.innerHTML = t(syncLabel(n, c)) } } else refresh() })
addEventListener('hashchange', () => { if (!asleep && location.hash.slice(1) !== `${page}${arg ? '/' + arg : ''}`) go(location.hash.slice(1) || 'FD01') })
addEventListener('online', () => { if (!asleep) d.sync(true) }); addEventListener('offline', () => { if (!asleep) { d.it.link = 'offline'; refresh() } })
D.addEventListener('visibilitychange', () => { if (!asleep) { if (D.hidden) d.flush().catch(() => {}); else d.sync() } }); addEventListener('pagehide', () => { if (!asleep) d.flush().catch(() => {}) })
addEventListener('beforeunload', (e) => { if (asleep ? d.inHands() : !store.safe && (d.it.out.length || d.unsaved()) || d.it.full && d.loose()) e.preventDefault() })
let compact = small(); addEventListener('resize', () => { if (small() !== compact) { compact = small(); closeSheet(); refresh() } })
visualViewport?.addEventListener('resize', () => { const v = visualViewport; if (v.scale > 1.01) return; const k = v.height < innerHeight - 140; $('app').style.height = k ? Math.floor(v.height) + 'px' : ''; $('app').classList.toggle('keyboard', k); if (k && D.activeElement?.matches('textarea,input')) D.activeElement.scrollIntoView({ block: 'nearest' }) })

async function start(later = false) {
  try { document.cookie = `faith_w=${matchMedia('(max-width:1119px)').matches || matchMedia('(pointer:coarse)').matches ? 'touch' : 'desk'}; path=/; max-age=31536000; samesite=strict` } catch {}
  navigator.serviceWorker?.register('/field/sw.js', { scope: '/field' }).catch(() => {})
  let had = store.last(), m = null, off = false; reads = null; wrong = 0
  try { m = await d.whoami() } catch (e) { off = !e.out }
  if (!off) {
    const f = await d.forget(m?.copy); unsent = f.unsent; if (unsent.length && !later) { gate = 'unsent'; return render() }
    if (later && f.gone.includes(had?.copy)) had = null          // its drawer waits, and nobody goes on working in it
    else if (f.mine) { whole = f.whole; cleared = had.copy; gate = 'ended'; return render() }
    if (had && f.gone.includes(had.copy)) return location.reload()          // the answer was slow, and another tab got there first
  }
  if (m && !m.clinician) { gate = 'office'; return render() }
  who = m || (had && (off || true) ? had : null); if (!who) { gate = off ? 'offline' : ''; return render() }
  gate = ''; if (!store.safe) { if (!m) { who = null; return render() } return wake() }
  gate = await store.known(who) ? 'code' : 'new'; before = gate === 'new' ? await store.older(who).catch(() => null) : null; agency = m?.agency
  if (gate === 'new' && !m) { who = null; gate = before ? 'updated' : 'offline' } else if (before) gate = 'older'; render()
}
start()
