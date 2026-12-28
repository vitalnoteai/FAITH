// The inbox, messages, two sources that don't match, and settings (design 1.1, PATIENTS, INBOX, THREAD, CONFLICT, MORE and INDEX).
import { add, area, ask, av, b, between, btn, card, choice, col, cut, div, flex, h, hint, item, lead, muted, refresh, row, section, set, sheet, show, stack, state, tag, tap, toast, told, track, val, views, esc } from './kit.js'
import * as d from './data.js'
import { inbox, inboxRow, leftovers, me, refusal, syncSummary, tell, to } from './visit.js'
import { newest } from './chart.js'
import { canListen } from './mic.js'

// Keep search local. A filtered list must say when nothing matches, even without a connection.
const lookup = (label, key, prompt) => h('<label>' + esc(label) + '<input type="search" autocomplete="off" data-find data-key="' + key + '" placeholder="' + esc(prompt) + '" value="' + esc(val(key)) + '"></label>')
const match = (text, q) => text.toLowerCase().includes(q.trim().toLowerCase())
const result = (text, content, query, former = false) => h('<div data-result="' + esc(text) + '"' + (former ? ' data-off' : '') + (match(text, query) && (!former || query.trim()) ? '' : ' hidden') + '>' + content + '</div>')
const empty = (words) => h('<p class="muted" data-empty role="status" hidden>' + esc(words) + '</p>')
export function filterResults() {
  const field = document.querySelector('.content [data-find]')
  if (!field) return
  const pane = field.closest('.content'), q = field.value.trim()
  let found = false
  for (const el of pane.querySelectorAll('[data-result]')) {
    el.hidden = !match(el.dataset.result, q) || !q && el.hasAttribute('data-off')
    if (!el.hidden) found = true
  }
  for (const group of pane.querySelectorAll('.section')) group.hidden = !group.querySelector('[data-result]:not([hidden])')
  const note = pane.querySelector('[data-empty]')
  note.hidden = found
  if (!found && field.dataset.key === 'search') note.textContent = q ? 'No matching patients. Check the name or patient ID.' : 'No current patients assigned.'
  const more = pane.querySelector('[data-former]')
  if (more) more.hidden = !!q
}
document.addEventListener('input', (e) => { if (e.target.matches('[data-find]')) filterResults() })

add('PATIENTS', 'Patients', (x) => {
  const target = groups.Chart.includes(x.id) ? x.id : 'CL01', query = val('search')
  const on = new Set(d.visits().filter((v) => v.date === d.today()).map((v) => v.patient))
  const rank = (p) => on.has(p.id) ? 0 : /^(Discharged|Died|Declined|Not admitted)/.test(p.status || '') ? 2 : 1
  const patients = [...d.it.pack.patients].sort((a, z) => rank(a) - rank(z) || a.name.localeCompare(z.name))
  const former = patients.filter((p) => rank(p) === 2).length
  return stack(target !== 'CL01' ? b('Choose a patient for ' + (chartTasks[target] || taskName(target)).toLowerCase()) : '',
    lookup('Search my patients', 'search', 'Name or patient ID'),
    div('schedule', patients.map((p) => {
      const status = [p.id, p.status || 'On service', on.has(p.id) && 'Visit today', !d.chart(p.id) && 'Needs a connection'].filter(Boolean).join(' · ')
      return result(p.name + ' ' + status, item('user', p.name, status, to(target, p.id), p.status === 'In the hospital' ? 'amber' : 'cyan'), query, !state.more && rank(p) === 2)
    })),
    empty('No current patients assigned.'),
    former && !state.more ? btn('Show ' + former + ' no longer on service', () => { state.more = true; refresh() }, 'secondary', 'data-former') : '')
})

add('INBOX', 'Inbox', () => { const L = inbox(), M = L.filter((i) => i.kind === 'message'), W = L.filter((i) => i.kind !== 'message'), sent = d.it.pack.sent || [], q = state.queue === 'Messages', pick = (n) => tap(n, () => { state.queue = n; refresh() }, state.queue === n || n === 'All work' && !q ? 'active' : ''); return stack(div('tab', [pick('All work'), pick('Messages')]), q ? stack(section('To you', M.length ? M.map(inboxRow) : told('check', 'No messages', '', 'mint')), sent.length ? section('You asked', sent.slice(0, 12).map((m) => item('message', m.to || 'The office', cut(`${m.taken ? 'They have it' : m.seen ? 'Seen, not taken yet' : 'Not seen yet'} · ${m.words}`, 130), () => sheet(m.kind, lead(m.words), row('To', m.to), row('Sent', d.Age(m.at)), row('Taken', m.taken ? d.Age(m.taken) : 'Not yet')), m.taken ? 'mint' : 'cyan'))) : '') : stack(W.length ? section('Needs review', W.map(inboxRow)) : '', M.length ? section('Messages', M.map(inboxRow)) : '', L.length ? '' : told('check', 'No pending tasks or messages', '', 'mint'))) })
const msg = (x) => d.it.pack.inbox.find((i) => i.id === x.sub0)
const dueSays = (s) => /^\d{4}-/.test(s) ? [d.hm(s), d.day(s)].filter(Boolean).join(', ') : s
add('THREAD', 'Team message', (x) => { const m = msg(x); if (!m) return hint('That message isn\'t here any more', '', 'cyan'); const mine = d.it.out.filter((r) => r.kind === 'got' && r.body.message === m.id), yes = mine.find((r) => r.body.did === 'taken'), taken = m.taken || yes, bad = mine.filter((r) => r.why), said = mine.filter((r) => r.body.words && !r.why); if (!m.seen && !state['seen:' + m.id]) { state['seen:' + m.id] = true; d.post('got', m.patient, { message: m.id, did: 'seen' }) } return stack(flex(av(m.sent_by || 'FAITH'), col(b(m.sent_by || 'FAITH'), muted(`${m.title} · ${d.name(m.patient)}`))), div('bubble', [lead(m.words), muted(`${d.Age(m.at)}${m.due ? ` · wants an answer by ${dueSays(m.due)}` : ''}`)]), (m.yours || []).map((y) => div('bubble me', [lead(y.words), muted(`Sent ${d.age(y.at)}`)])), said.map((r) => div('bubble me', [lead(r.body.words), muted('Waiting to go')])), bad.map((r) => hint('The office said no to this', `${r.body.words ? `“${cut(r.body.words, 140)}” ` : ''}${r.why}`, 'amber', btn('See what to do', () => refusal(r)))), m.item ? asked(x, m, mine) : '', yes && !yes.why ? hint('You said you have this', 'They\'ll see that once it goes.', 'amber') : m.taken ? hint('You have this', 'It\'s yours now.', 'mint') : flex(btn('I have it', () => answer(x, m, 'taken')), btn('I can\'t take it', () => answer(x, m, 'can\'t'))), area(`Reply to ${(m.sent_by || 'FAITH').split(',')[0]}`, 'msg:' + m.id, '', 3), muted('Only the person who asked sees this.')) }, (x) => msg(x) ? 'Review reply' : 'Back to the inbox', (x) => { const m = msg(x); if (!m) return show('INBOX'); if (!val('msg:' + m.id).trim()) return toast('Write a reply first.'); return ask('Send this reply?', `Only ${m.sent_by || 'the person who asked'} gets it.`, 'Send reply', () => answer(x, m, m.taken ? 'taken' : 'seen')) })
/** A message about something being followed asks for more than a tap: say it back, say what you'll do and by when, and hold the visit if that's what it's about. */
function asked(x, m, mine) {
  const row_ = (did) => mine.find((r) => r.body.did === did && !r.why), sent = (did) => row_(did)?.body, goes = (did) => row_(did) ? ' · waiting to go' : '', back = m.back || sent('back')?.words, will = m.will || sent('will'), held = m.held || (sent('hold') && 'Waiting to go'), first = (m.sent_by || 'They').split(' ')[0], times = byTimes(), by = val('by:' + m.id, times[0][0])
  const did = [back && told('check', `You said it back${goes('back')}`, `“${back}”`, goes('back') ? 'amber' : 'mint'), will && told('check', `What you'll do, by ${dueSays(will.by)}${goes('will')}`, `“${will.words}”`, goes('will') ? 'amber' : 'mint'), held && told('check', goes('hold') ? 'You asked to hold the visit' : 'The visit is on hold', held, goes('hold') ? 'amber' : 'mint')].filter(Boolean), todo = [
    back ? '' : card(area('Say it back in your own words', 'back:' + m.id, '', 2), btn('Say it back', () => reply(x, m, 'back', 'back'))),
    will ? '' : card(area('What will you do?', 'will:' + m.id, '', 2), choice('By when', 'by:' + m.id, times, by), btn('That\'s my plan', () => reply(x, m, 'will', 'will', by))),
    !m.hold || !['PT', 'OT', 'ST', 'PTA', 'COTA'].includes(d.person().role) || held ? '' : btn('Hold the visit', () => ask('Hold the next visit?', 'It shows on the schedule for everyone until the result is in the chart and a nurse has read it.', 'Hold it', () => reply(x, m, 'hold')))].filter(Boolean)
  return stack(todo.length ? h(`<h3>What ${esc(first)} needs from you</h3>`) : '', did.length ? div('group', did) : '', todo)
}
const byTimes = () => { const n = d.now(), t = n.slice(0, 10), next = new Date(Date.parse(t + 'T00:00Z') + 864e5).toISOString().slice(0, 10); return [...(n.slice(11, 16) < '12:00' ? [[t + 'T12:00', 'Noon today']] : []), ...(n.slice(11, 16) < '17:00' ? [[t + 'T17:00', '5 PM today']] : []), [next + 'T09:00', '9 AM tomorrow'], [next + 'T12:00', 'Noon tomorrow']] }
const bare = (s) => s.toLowerCase().replace(/[^a-z0-9 ]+/g, ' ').replace(/ +/g, ' ').trim()
async function reply(x, m, did, box, by) {
  if (box) box += ':' + m.id; const w = box ? val(box).trim() : ''; if (box && bare(w).split(' ').length < (did === 'back' ? 3 : 2)) return toast(did === 'back' ? 'Say it in a few of your own words.' : 'Say what you\'ll do.'); if (did === 'back' && bare(m.words).includes(bare(w))) return toast('Those are the message\'s words. Say it in your own.')
  const u = await d.post('got', m.patient, { message: m.id, did, words: w, by }); if (box) set(box, ''); refresh(); tell(u, { back: 'Sent. They\'ll see your words.', will: 'Sent. They\'ll see what you said and when.', hold: 'Held. The schedule shows it.' }[did])
}
async function answer(x, m, did) { const w = val('msg:' + m.id).trim(); if (did === 'can\'t' && !w) return toast('Say why, so they know who to ask next.'); const u = await d.post('got', m.patient, { message: m.id, did, words: w }); m.seen ||= d.now(); set('msg:' + m.id, ''); refresh(); tell(u, did === 'taken' ? 'It\'s yours. They\'ll see that.' : 'Sent.') }

const V = { documentation: 'The note', order: 'The order', clinician: 'What the clinician says', twins: 'What the rest of the record shows' }
export const mismatch = (key) => { const i = d.it.pack?.inbox.find((y) => y.kind === 'mismatch' && y.id === key); if (i) return { ...i.about, key, patient: i.patient }; for (const c of Object.values(d.it.pack?.charts || {})) for (const s of ['mismatch-visit', 'mismatch-referral']) for (const m of c[s] || []) if (m.key === key) return m }
add('CONFLICT', 'Compare entries', (x) => { const m = x.m; if (!m) return hint('This one is settled, or its chart isn\'t on this device', '', 'cyan'); const A = Object.entries(m.four_voices), said = A.filter(([, v]) => !v.blank), quiet = A.filter(([, v]) => v.blank).map(([k]) => V[k].replace(/^What the /, 'the ').replace(/ (says|shows)$/, '').toLowerCase()); return stack(lead(m.sentence), said.map(([k, v]) => card(tag(V[k], k === 'documentation' ? 'mint' : k === 'order' ? 'violet' : 'amber'), lead(k === 'twins' ? v.says : `“${v.says}”`), muted([v.from === 'Medicare\'s twin' ? 'Medicare\'s rules' : v.from, v.at && d.day(v.at)].filter(Boolean).join(' · ')))), quiet.length ? muted(`Nothing about this from ${quiet.length > 1 ? quiet.slice(0, -1).join(', ') + ' or ' + quiet.at(-1) : quiet[0]}.`) : '', area('Proposed correction', 'should:' + m.key, '', 3, 'placeholder="What the note should say"'), muted(`Owner · ${m.who}. It closes with ${m.closes_with[0].toLowerCase()}${m.closes_with.slice(1).replace(/[.]?$/, '.')}`)) }, (x) => x.m ? 'Save proposed correction' : 'Back to the inbox', async (x) => { if (!x.m) return show('INBOX'); const k = 'should:' + x.m.key, fix = val(k).trim(); if (!fix) return toast('Write what the note should say.'); if (!d.chart(x.pid)) try { await d.fetchChart(x.pid) } catch { return toast('Its chart needs signal.') } const docs = (d.chart(x.pid)?.documents || []).filter((y) => y.visit_id === x.m.visit), n = newest(docs, docs.find((y) => y.author.startsWith(d.person().name + ','))); if (n) { set('amend:' + n.key, `${String(val('amend:' + n.key) || n.text).trim()}\n${fix}`); if (!val('because:' + n.key).trim()) set('because:' + n.key, 'Two parts of the chart didn\'t match'); set(k, ''); show(`CL10/${x.pid}/${n.key}`); return toast('Read it through, then sign the correction.') } set('ask:Handoff', [val('ask:Handoff').trim(), fix].filter(Boolean).join('\n')); set(k, ''); show(to('CL12', x.pid)); toast('Somebody else signed that note. Send them what it should say.') })

add('MORE', 'Settings and tools', () => { const m = d.person(); return stack(card(flex(av(m.name), col(b(me()), muted(`${m.branch && m.branch !== 'All' ? m.branch + ' branch' : 'All branches'} · ${d.it.pack.agency}`))), tag('Made-up patients', 'cyan')), section('Workspace', item('sync', 'Sync status', syncSummary(), 'SYNC'), item('settings', 'Reading size', d.it.large ? 'Larger · 115%' : 'Standard · 100%', async () => { await d.large(!d.it.large); refresh() }), item('mic', 'Dictation', canListen() ? 'This device can do it by itself' : 'Use the microphone on your keyboard', () => sheet('Dictation', lead('FAITH never records a conversation, and it keeps no sound.'), lead(canListen() ? 'This device turns speech into words by itself. The microphone is on only while its button says so.' : 'This browser would send the sound to a company outside, so FAITH doesn\'t use it. The microphone key on your phone\'s own keyboard works in every box.'))), item('layers', 'Find a task', 'Search visits, notes and patient charts', 'INDEX')), section('Account', item('file', 'My work history', 'Review patterns in my work · Needs a connection', () => { location.href = '/account/work' }), item('user', 'My account and the made-up clock', 'Opens the office side. Needs signal', () => { location.href = '/more' }), item('lock', 'Sign out of this device', 'Unsent work stays locked on this device', () => { const n = d.it.out.length + d.unsaid(true).length, typed = leftovers().length; sheet('Sign out?', lead([n ? `${n} ${n === 1 ? 'thing hasn\'t' : 'things haven\'t'} reached the office.` : 'Everything you saved has reached the office.', typed ? `${typed} ${typed === 1 ? 'thing' : 'things'} you typed ${typed === 1 ? 'was' : 'were'} never saved.` : '', n || typed ? 'What\'s here stays on this device, locked, until you sign in here again.' : ''].filter(Boolean).join(' ')), btn('Sign out', () => document.dispatchEvent(new CustomEvent('faith:out')), 'primary')) })), hint('Charts leave this device after three days without signal', 'Anything the office doesn\'t have yet stays here, locked.', 'cyan')) }, 'Lock this device', () => document.dispatchEvent(new CustomEvent('faith:lock')))
export const groups = { 'Day & arrival': ['FD01', 'WEEK', 'STOP', 'PATIENTS', 'PREP', 'ARRIVAL', 'MISSED'], 'In the home': ['VISIT', 'VITALS', 'ASSESS', 'SCORES', 'TASKS', 'REPORT', 'CL08', 'SIGNED', 'CL12', 'REVIEW', 'SIGN', 'DONE', 'PLACE'], Chart: ['CL01', 'CL03', 'CL04', 'CL05', 'CL06', 'CL07', 'CL09', 'CL10', 'CL11', 'CL13', 'CL14', 'CL15', 'CL16', 'CL17'], 'Messages & exceptions': ['INBOX', 'THREAD', 'OFFER', 'MARA', 'CONFLICT', 'SYNC', 'RECONNECT', 'MORE'] }
const taskName = (id) => ({ VISIT: 'Visit overview', ASSESS: 'Assessment', CL11: 'Results', REPORT: 'Report a change', MARA: 'Declined or deferred care', SIGN: 'Review and sign note', PLACE: 'Check chart delivery', CL12: 'Care team handoff', MISSED: 'Record missed visit' }[id] || views[id].title)
const chartTasks = { CL06: 'Orders and signatures', CL07: 'Medications', CL09: 'Visit history and notes', CL10: 'Correct a signed note' }
const queues = { THREAD: 'message', CONFLICT: 'mismatch', OFFER: 'offer' }
function eligible(id, v) {
  if (id === 'STOP') return true
  if (!v.may_open) return false
  if (id === 'ARRIVAL') return !d.leftAt(v) && v.status !== 'done' && (!d.arrived(v) || d.missed(v))
  if (d.missed(v)) return false
  if (id === 'DONE') return !!d.leftAt(v) || v.status === 'done'
  if (id === 'PLACE') return !!d.standing(v).signed
  if (id === 'SIGN' || id === 'REVIEW') return !!d.arrived(v) && !d.standing(v).signed
  if (id === 'TASKS') return v.type === 'AIDE'
  if (id === 'SCORES') return !!v.scored
  if (id === 'RECONNECT') return d.twoOf(v)
  if (id === 'MISSED') return !d.leftAt(v) && v.status !== 'done'
  if (id === 'VITALS') return v.ask.sections.includes('vital_signs')
  return v.type !== 'AIDE' || !['ASSESS', 'MARA', 'CL12'].includes(id)
}
function task(id) {
  const name = chartTasks[id] || taskName(id)
  if (['FD01', 'WEEK', 'PATIENTS', 'INBOX', 'MORE', 'SYNC'].includes(id)) return item('grid', name, '', id)
  if (groups.Chart.includes(id)) return item('user', name, 'Choose a patient', () => { state.search = ''; show(to('PATIENTS', id)) })
  const queue = queues[id], choices = queue ? d.it.pack.inbox.filter((y) => y.kind === queue) : d.visits().filter((v) => eligible(id, v))
  if (!choices.length) return ''
  return item(queue ? 'message' : 'calendar', name, queue ? 'Choose an item' : 'Choose a visit', () =>
    sheet(name, choices.map((v) => item(queue ? 'message' : 'calendar', v.patient ? d.name(v.patient) : v.sent_by || v.title,
      queue ? [v.title, cut(v.words || '', 64)].filter(Boolean).join(' · ') : [v.patient, d.day(v.date), v.start && d.hm(v.start), v.name].filter(Boolean).join(' · '), to(id, v.id)))))
}
add('INDEX', 'Find a task', () => {
  const q = val('taskSearch')
  return stack(lookup('Search tasks', 'taskSearch', 'Try medication, note or schedule'),
    Object.entries(groups).map(([title, ids]) => section(title, ids.map((id) => {
      const action = task(id)
      return action && result([title, taskName(id), chartTasks[id]].join(' '), action, q)
    }))), empty('No matching tasks are available. Try another word.'))
})
