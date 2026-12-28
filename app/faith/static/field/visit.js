// A visit on the phone and the tablet, from the schedule to the signed note (design 1.1, screens FD01 to DONE, SYNC and RECONNECT, and the ones it left to draw).
import { add, ask, area, av, b, between, btn, card, caption, choice, col, color, cut, D, div, esc, field, flex, grid, h, hint, icon, item, lead, lg, muted, refresh, row, section, set, sheet, closeSheet, show, stack, state, tag, tap, tick, toast, told, square, track, val } from './kit.js'
import * as d from './data.js'
import * as store from './store.js'
import { listen, canListen, finishDictation } from './mic.js'
import { readings } from './adapt.js'

export const to = (p, x) => `${p}/${typeof x === 'string' ? x : x.v.id}`
export const NAMES = () => d.it.pack.sections, ICON = { vital_signs: 'activity', assessment: 'clip', skin: 'user', diagnoses: 'file', medicines: 'meds', interventions: 'check', plan_of_care: 'home', orders: 'file', narrative: 'note', signatures: 'edit', aide_plan: 'users', coordination: 'message', supplies: 'layers', incidents: 'alert' }
const ORIGIN = { seen: 'You saw it', measured: 'You measured it', done: 'You did it', told: 'The patient told you', carried: 'Carried forward', unknown: 'How it\'s known isn\'t clear' }
export const origin = (l) => l.origin === 'carried' ? `Carried forward from ${d.day(l.first_dated)}` : l.moved && l.origin === 'unknown' ? 'You placed it here' : ORIGIN[l.origin]
export const LONG = { RN: 'Registered nurse', LPN: 'Practical nurse', PT: 'Physical therapist', PTA: 'Physical therapy assistant', OT: 'Occupational therapist', COTA: 'Occupational therapy assistant', ST: 'Speech therapist', MSW: 'Social worker', AIDE: 'Home health aide' }
export const kindOf = (v) => v.type === 'AIDE' ? 'Aide visit' : { SN: 'Skilled nursing', PT: 'Physical therapy', OT: 'Occupational therapy', ST: 'Speech therapy', MSW: 'Social work' }[v.discipline] || v.name
export const me = () => { const m = d.person(); return `${m.name}, ${m.role === 'AIDE' ? 'aide' : m.role}` }
export const status = (v) => d.missed(v) ? ['Not made', 'amber'] : d.leftAt(v) || v.status === 'done' && !d.arrived(v) ? ['Departed', 'mint'] : d.arrived(v) ? ['In visit', 'mint'] : v.status === 'held' || v.brief?.hold ? ['On hold', 'amber'] : v.may_open ? ['To do', 'cyan'] : ['Not yours to open', 'amber']
const over = (v) => ['Departed', 'Not made'].includes(status(v)[0]), aide = (v) => v.type === 'AIDE'
export const today = () => { const t = (d.it.pack?.now || '').slice(0, 10); return d.visits().filter((v) => v.date === t || v.date === d.today()) }
export const late = () => d.visits().filter((v) => !today().includes(v))
export const current = () => today().find((v) => v.may_open && status(v)[0] === 'In visit') || today().find((v) => !over(v) && v.may_open && v.status !== 'held' && !v.brief?.hold)
const plan = (v) => v.planned?.[0] ? d.hm(v.planned[0]) + (v.planned[1] ? ` to ${d.hm(v.planned[1])}` : '') : ''          // the hours the office gave the patient
const when = (v) => d.hm(d.arrived(v) || v.start) || plan(v) || v.window || 'Time not set', short = (v) => d.hm(d.arrived(v) || v.start || v.planned?.[0]) || 'No time'
const yes = (v) => status(v)[0] === 'To do' && v.agreed ? v.agreed : null, TINT = { mint: 'mint', warn: 'amber', red: 'red', cyan: 'cyan' }          // where the patient's yes stands, the same words the office sees (HH-557)

/** What somebody typed is in its box until it's saved, and then the box is empty. So a box that holds anything holds something nobody has saved. */
const empty = (id, ...keys) => { const { box } = d.work(id); for (const k of keys) delete box[k]; d.typed() }
/** What the box on the screen says. A time that was filled in for her is the one she read, not the one it is by now. */
export const keepTime = () => { for (const e of D.querySelectorAll('[data-now]')) if (e !== D.activeElement && !val(e.dataset.key)) e.value = clock() }          // until she types one, the box keeps up with the clock in front of her
export const onPage = (k, v) => D.querySelector(`[data-key="${k}"]`)?.value ?? v
const spoken = (id, k) => d.work(id).box.spoke === k || d.work(id).box.spoke === true && k === 'note' ? 'dictate' : 'type'
const ONLY = 'It\'s on this page and nowhere else yet. Keep the page open until there\'s a signal.', keptHere = (what) => store.safe ? `${what} saved on this device.` : `${what} written down. ${ONLY}`
/** It says sent once it's left this device, and what's true until then. sent: what to say when the office has it. */
export function tell(uid, sent, wait = 'Saved. It goes as soon as there\'s signal.') {
  if (d.it.paused || !navigator.onLine) return toast(wait)
  toast('Sending…'); d.send(uid).then((r) => { if (d.it.me) toast(!r ? typeof sent === 'function' ? sent() : sent : r.why ? `The office said no. ${r.why}` : d.it.why ? `${store.safe ? 'Saved on this device.' : ONLY} ${d.it.why}` : wait) })
}
/** Her words, joined to a sentence FAITH started. Only an everyday capital comes down: never BP, Dr. or somebody's name. */
const up = (s) => s && s[0].toUpperCase() + s.slice(1), low = (s) => { const w = /^[A-Z][a-z']*(?![\w.])/.exec(s)?.[0], names = new Set([...d.it.pack.patients, ...Object.values(d.it.pack.charts || {}).flatMap((c) => [...(c.team || []), ...(c.orders || []).map((o) => ({ name: o.prescriber_name }))])].flatMap((p) => (p.name || '').split(/\s+/))); return w && !/^I('|$)/.test(w) && !names.has(w) ? w[0].toLowerCase() + s.slice(1) : s }

// ---- My day
const made = (v) => over(v) && !d.missed(v)          // she's been and gone. One that was marked not made can still be made
export const enter = (v) => !v.may_open ? to('STOP', v.id) : status(v)[0] === 'In visit' ? to('VISIT', v.id) : over(v) ? (d.missed(v) ? to('STOP', v.id) : to('DONE', v.id)) : v.may_open ? to('PREP', v.id) : to('STOP', v.id)
export function rows(list = today(), on = '') {
  if (!list.length) return card(muted('No visits are on your schedule for this day.'))
  return div('schedule', list.map((v) => { const [s, c] = status(v); return tap([div('time', short(v)), div('bullet ' + c, ''), div('col fill', [b(d.name(v.patient)), div('small ' + (c === 'amber' ? 'amber' : 'muted'), `${yes(v)?.name || s} · ${kindOf(v)}`)]), color(icon('chevron', 20), 'chev')], enter(v), 'visitrow' + (v.id === on ? ' active' : '')) }))
}
const head = () => div('day', [col(h('<h1>My day</h1>'), muted(d.long(d.today()))), square(icon('calendar'), 'WEEK', 'Open schedule', 'Schedule')])
// A documented miss closes a stop on the schedule. It never counts as care delivered.
export function shiftCounts(visits = today()) {
  const total = visits.length, completed = visits.filter(made).length, missed = visits.filter(d.missed).length
  return { total, completed, missed, open: total - completed - missed }
}
const meter = (n, total) => total ? div('bartrack', h(`<i style="width:${100 * n / total}%"></i>`)) : ''
export function progress() {
  const { total, completed, missed, open } = shiftCounts()
  if (!total) return ''
  return col(div('daycount', [b(`${completed} of ${total} visits made`), color(`${open} open`, 'muted')]), meter(completed, total),
    missed ? color(`${missed} marked not made`, 'amber') : '')
}
export const day = (x) => stack(head(), progress(), rows(today(), x?.v?.id || current()?.id || ''))
/** The card always leads to the work it names. Opening details never checks anyone in. */
export function next(detailed, tasks = inbox()) {
  const v = current()
  if (!v) {
    const offer = (title, what, action, go, iconName, tone = 'cyan') => div('next', [flex(color(icon(iconName, 21), tone), b(title)), h('<h2>' + esc(what) + '</h2>'), btn(action, go, 'primary')])
    const un = unsigned()[0], older = late().find((y) => y.may_open), held = today().find((y) => !over(y)), missed = today().find(d.missed)
    if (turnedDown().length) return offer('Sync needs attention', 'The office rejected a change', 'Review rejected changes', 'SYNC', 'sync', 'amber')
    if (un) return offer('Unsigned visit note', d.name(un.patient) + ' · ' + un.name, 'Review and sign note', to('SIGN', un.id), 'edit')
    if (older) return offer('Earlier visit · ' + d.day(older.date), d.name(older.patient), d.twoOf(older) ? 'Compare note versions' : 'Review earlier visit', enterLate(older), 'file')
    if (tasks.length) return offer('Inbox', tasks.length === 1 ? '1 item to review' : tasks.length + ' items to review', 'Open my inbox', () => { state.queue = tasks.some((i) => i.kind !== 'message') ? 'All work' : 'Messages'; show('INBOX') }, 'message')
    if (held) return offer(held.may_open ? 'Visit on hold' : 'Schedule only', d.name(held.patient), 'Open visit details', enter(held), 'calendar', 'amber')
    if (missed) return offer('Visit marked not made', d.name(missed.patient), 'Review missed visit', enter(missed), 'calendar', 'amber')
    return offer('My schedule', today().length ? 'Every visit today is done' : 'No visits today', 'View weekly schedule', 'WEEK', 'calendar', 'mint')
  }
  const [s, c] = status(v), active = s === 'In visit', p = d.patient(v.patient), why = v.brief?.order?.words || v.brief?.why?.words
  return div('next', [between(b(active ? 'Visit in progress' : 'Next visit'), tag(when(v), c)),
    col(h('<h2>' + esc(p.name) + '</h2>'), muted(kindOf(v) === v.name ? v.name : kindOf(v) + ' · ' + v.name)),
    yes(v) ? flex(color(icon(yes(v).state === 'confirmed' ? 'check' : 'clock', 21), TINT[yes(v).tone] || 'cyan'), div('small', yes(v).state === 'confirmed' ? 'Confirmed for this time' : yes(v).name + '. ' + yes(v).means)) : '',
    detailed && why ? div('evidence', [b('Today\'s order'), lead(why)]) : '', p.address ? flex(color(icon('pin', 21), 'cyan'), div('small', p.address)) : '',
    btn([active ? 'Resume visit' : 'Open visit details', icon('arrow', 22)], enter(v), 'primary')])
}
const TONE = { refused: ['alert', 'red'], 'two versions': ['layers', 'red'], stuck: ['alert', 'red'], unsigned: ['edit', 'amber'], waiting: ['sync', 'cyan'], message: ['message', 'cyan'], mismatch: ['alert', 'amber'], offer: ['calendar', 'violet'] }
export const doorTo = (i) => i.kind === 'refused' ? 'SYNC' : i.kind === 'two versions' ? to('RECONNECT', i.visit) : i.kind === 'message' ? to('THREAD', i.id) : i.kind === 'mismatch' ? to('CONFLICT', i.id) : i.kind === 'offer' ? to('OFFER', i.id) : ['waiting', 'stuck'].includes(i.kind) ? to('PLACE', i.visit) : to('REVIEW', i.visit)
/** Visits she's left today with nothing signed. The office may not have heard yet, and a signature it said no to isn't one. */
const unsigned = () => today().filter((v) => v.may_open && !d.missed(v) && !d.twoOf(v) && d.arrived(v) && d.leftAt(v) && !d.standing(v).signed)
/** What the office said no to, one line for each patient. None of it has got there, so it can't read as if nothing is waiting. */
const turnedDown = () => [...d.it.out.filter((r) => r.why).reduce((m, r) => { const k = d.visit(r.visit)?.patient || r.visit || ''; return m.set(k, [...(m.get(k) || []), r]) }, new Map())].map(([p, L]) => ({ kind: 'refused', id: 'refused:' + p, patient: d.it.pack.patients.some((y) => y.id === p) ? p : null, title: 'The office said no', words: L.length > 1 ? `${L.length} things you wrote aren't there. ${L[0].why}` : `${SAYS[L[0].kind] || 'Something you entered'} isn't there. ${L[0].why}` }))
export const inbox = () => {
  const live = d.it.pack.inbox.filter((i) => { const v = i.visit && d.visit(i.visit); return !(v && ['unsigned', 'waiting', 'two versions'].includes(i.kind) && (i.kind === 'unsigned' && d.standing(v).signed || d.waitingFor(i.visit).some((r) => !r.why))) }), has = new Set(live.filter((i) => i.kind !== 'message').map((i) => i.visit))
  return [...turnedDown(), ...unsigned().filter((v) => !has.has(v.id)).map((v) => ({ kind: 'unsigned', id: 'unsigned:' + v.id, visit: v.id, patient: v.patient, title: d.any(d.it.works[v.id]) ? 'A note isn\'t signed' : 'A visit has no note yet', words: `${v.name} on ${d.day(v.date)}` })), ...live]
}
export const inboxRow = (i) => item((TONE[i.kind] || TONE.message)[0], i.kind === 'message' ? i.sent_by || i.title : i.patient ? d.name(i.patient) : i.title, cut(i.kind === 'message' ? `${i.patient ? d.name(i.patient) + ' · ' : ''}${i.words}` : i.patient ? `${i.title} · ${i.words}` : i.words, 110), doorTo(i), i.kind === 'message' && i.taken ? 'mint' : (TONE[i.kind] || TONE.message)[1])
function attention(tasks) {
  if (!tasks.length) return ''
  return section('Needs attention · ' + tasks.length, tasks.slice(0, 3).map(inboxRow),
    tasks.length > 3 ? btn('View all in Inbox', () => { state.queue = 'All work'; show('INBOX') }, 'plain') : '')
}
add('FD01', 'My day', () => {
  const l = late().filter((v) => v.may_open), lost = leftovers().filter((y) => !y.go), tasks = inbox(), visits = today()
  const last = l.length || lost.length ? section('Earlier work', lost.map(leftRow), l.map((v) => item('file',
    d.twoOf(v) ? 'Compare note versions' : 'Review earlier visit', d.name(v.patient) + ' · ' + d.day(v.date), enterLate(v), 'amber'))) : ''
  const lic = d.it.pack?.license, gone = lic ? hint(lic.ends ? 'Your license on file has ended' : 'There\'s no license on file for you',
    (lic.ends ? 'Your ' + lic.what + ' expired ' + d.day(lic.ends) + '.' : 'We don\'t have your ' + lic.what + '.') + ' Contact human resources to update your license before scheduling new visits.', 'red') : ''
  const phone = innerWidth < 700
  return stack(chartDown(), phone ? head() : '', gone, next(!phone, tasks), attention(tasks),
    phone && visits.length ? stack(progress(), rows(visits, current()?.id)) : '', last)
})

export const enterLate = (v) => d.twoOf(v) ? to('RECONNECT', v.id) : to('REVIEW', v.id)
add('WEEK', 'My schedule', () => {
  const w = d.it.pack.week, t = w.some((x) => x.date === d.today()) ? d.today() : d.it.pack.now.slice(0, 10), on = state.dow || t, one = w.find((x) => x.date === on)
  const list = on === t ? rows(today().filter((v) => v.date === t), current()?.id) : one?.visits.length ? div('schedule', one.visits.map((v) => tap([div('time', d.hm(v.start) || 'No time'), div('bullet ' + (v.status === 'done' ? 'mint' : 'amber'), ''), div('col fill', [b(v.who), div('small muted', `${{ done: 'Done', missed: 'Not made', scheduled: 'To do' }[v.status] || v.status} · ${v.name}`)]), color(icon('chevron', 20), 'chev')], () => { state.other = v; show('STOP') }, 'visitrow'))) : hint(on > t ? 'Nothing is on the schedule yet' : 'No visits that day', on > t ? 'The schedule comes from the agency\'s chart.' : '', 'cyan')
  return stack(card(b(`${d.day(w[0].date)} to ${d.day(w[6].date)}`), div('days', choice('Select a day', 'dow', w.map((x) => [x.date, d.weekday(x.date)]), t))), list)
}, 'Return to today', 'FD01')
add('STOP', 'Schedule details', (x) => {
  const o = x.v ? { id: x.v.id, who: d.name(x.v.patient), patient: x.v.patient, name: x.v.name, start: x.v.start, end: x.v.end, status: status(x.v)[0], c: status(x.v)[1] } : state.other; if (!o) return hint('Pick a visit from the schedule', '', 'cyan')
  return stack(card(tag(x.v ? o.status : o.status === 'done' ? 'Done' : o.status === 'missed' ? 'Not made' : 'To do', o.c || (o.status === 'done' ? 'mint' : 'amber')), lg(o.who), lead(o.name), row('Time', o.start ? `${d.hm(o.start)}${o.end ? ' to ' + d.hm(o.end) : ''}` : 'Not set'), row('Clinician', me())),
    x.v && !x.v.may_open ? hint('You can\'t open this visit', x.v.why_not) : hint(x.v && d.arrived(x.v) && !d.leftAt(x.v) ? 'You\'re in this visit' : 'Schedule only', x.v && !d.leftAt(x.v) && !d.missed(x.v) ? d.arrived(x.v) ? 'Your note is under Today.' : 'You check in from Today when you get there.' : o.status === 'missed' || o.status === 'Not made' ? 'This visit wasn\'t made. The reason is in the chart.' : o.status === 'scheduled' ? 'Nothing is written for this visit yet.' : 'The note from this visit is in the chart.', 'cyan'), x.v && !x.v.may_open ? row('Who may do it', x.v.who_may) : '', x.v && d.missed(x.v) && x.v.may_open ? stack(btn('I got in after all', to('ARRIVAL', x)), muted('It opens the check-in. The reason you gave stays on the record.')) : '')
}, 'Return to schedule', () => show('FD01'))

// ---- Before the door
const said = (i, title, f, go) => f?.words ? item(i, title, h(`${muted(f.words)}<div class="muted aged">${[f.from, d.age(f.at)].filter(Boolean).join(' · ').replace(/[<&]/g, '')}</div>`), go || (() => sheet(title, lead(f.words), muted(`${f.from} · ${d.age(f.at)}`)))) : told(i, title, f?.why || 'FAITH can\'t tell.', 'muted')
/** The agency's number calls the patient, so nobody's own number is on their phone (HH-555). What they say about the visit is written down here, once, by the person who heard it. */
const calling = (v, p) => {
  const url = (x) => `/field/api/visit/${v.id}/${x}`, box = (...a) => sheet('Call through the agency', ...a, btn('Close', closeSheet, 'plain')), busy = (f, words) => { box(lead(words)); f().catch((e) => box(lead(e.message))) }
  const tell = (said, words) => btn(words, () => busy(async () => box(lead((await d.live(url('answer'), { said })).says)), 'Writing it down…'), said === 'yes' ? 'primary' : '')
  const go = () => busy(async () => { const r = await d.live(url('call')); box(lead(r.says), ...(r.up && r.may_answer ? [muted(`If they said something about ${d.day(v.date)}, ${plan(v)}, write it down once.`), tell('yes', 'They said yes to that time'), tell('another time', 'They want another time'), tell('can\'t', 'They canceled this visit'), tell('no', 'They don\'t want the care')] : [])) }, 'Calling…')
  sheet('Call through the agency', lead(`${p.name} sees the agency's number, not yours.`), muted('This is a made-up patient, so nothing is dialed. FAITH keeps who called, when, and whether anybody picked up. It never keeps what was said.'), btn([icon('phone', 21), ' Call now'], go, 'primary'), btn('Close', closeSheet, 'plain'))
}
/** One text that says who's late and by how much (HH-589). When it can't go, the call button is right there. */
const lateBy = (v, p) => { const send = (n) => { sheet('Running late', lead('Telling them…')); d.live(`/field/api/visit/${v.id}/late`, { minutes: n }).then((r) => r, (e) => ({ says: e.message })).then((r) => sheet('Running late', lead(r.says), r.sent ? '' : btn([icon('phone', 21), ' Call through the agency'], () => calling(v, p), 'primary'), btn('Close', closeSheet, 'plain'))) }
  sheet('Running late', lead(`How late will you be to ${p.name}?`), grid(...[15, 30, 45, 60].map((n) => btn(`${n} minutes`, () => send(n)))), muted('They get one text with your first name and the minutes. It never says why.'), btn('Close', closeSheet, 'plain')) }
/** The chart is down (HH-691). Everything on this device still works, and it says how old it is. */
const chartDown = () => { const t = d.it.pack.chart?.down; return t ? hint('The chart isn\'t answering', `What's here is what it said ${d.age(t)}, and what your team wrote in FAITH since. Make your visits and sign your notes as usual. They're kept, and they go to the chart when it's back.`) : '' }
/** What to know at the door, each with the last time anybody heard it. */
const safety = (v) => { const s = d.it.pack.safety?.[v.patient], heard = (t) => t ? `Last heard ${d.age(t)}` : 'Nobody wrote down when', low = (t) => t[0].toLowerCase() + t.slice(1); if (!s) return hint('Safety facts aren\'t on this device yet', 'They come with the next sync. Ask about allergies before you start.')
  return section('Know before you go in', told('alert', s.allergies ? `Allergies: ${s.allergies}` : 'No allergies are written down', s.allergies ? heard(s.allergies_at) : 'That isn\'t the same as none. Ask.', s.allergies === 'None known' ? 'cyan' : 'amber'),
    s.risky === null ? told('lock', 'High-risk medicines', 'Your job doesn\'t open medicines. Ask the nurse on the case.') : s.risky.length ? s.risky.map((m) => told('alert', m.words, `High-risk${m.group ? ', ' + m.group : ''} · ${low(heard(m.at))}`, 'red')) : told('clip', s.medicines ? 'No high-risk medicines' : 'No medicine list is on file', s.medicines ? `${s.medicines} on the list · ${low(heard(s.medicines_at))}` : 'Ask what they take before you start.', s.medicines ? 'cyan' : 'amber'),
    told('pin', s.address || 'No address on file', heard(s.address_at))) }
add('PREP', 'Visit details', (x) => {
  const { v } = x, p = d.patient(v.patient), k = v.brief, [s, c] = status(v), w = d.chart(v.patient)?.visits?.find((y) => y.visit_id === v.id)
  return stack(card(between(tag(s, c), muted(d.day(v.date))), lg(when(v)), lead(`${kindOf(v)} · ${me()}`), p.address ? flex(color(icon('pin'), 'cyan'), lead(p.address)) : '', btn([icon('phone', 21), ' Call through the agency'], () => calling(v, p)), s === 'To do' && v.date === d.today() ? btn([icon('clock', 21), ' I\'m running late'], () => lateBy(v, p)) : ''),
    before(v), safety(v), v.type === 'AIDE' ? taskCard(v) : k ? section('Before you go', said('home', 'Why home health', k.why, to('CL14', v.patient)), k.changed.map((f) => said('activity', 'What changed', f, to('CL03', v.patient))), said('clip', 'What the order says today', k.order, to('CL06', v.patient)), said('note', 'What the last clinician planned', k.last_plan, to('CL09', v.patient)), k.questions.map((f) => said('message', 'Still open from intake', f))) : hint('No brief for this visit', 'This device doesn\'t have it. It comes with the next sync.', 'cyan'),
    k?.missing?.length ? hint('Something hasn\'t come in yet', k.missing.join(' ')) : '',
    v.lesson ? hint('From the last patient like this one', v.lesson, 'cyan') : '',
    k?.plan ? hint('This plan', k.plan.words, 'cyan') : '',
    section('Scheduling details', row('Chart updated', d.Age(d.it.pack.now)), row('On the schedule since', w ? d.day(w.learned) : 'Not known'), row('Patient confirmation', v.agreed ? v.agreed.name : v.confirmed ? `Confirmed ${d.age(v.confirmed)}` : 'Not on record')),
    over(v) ? '' : btn('This visit isn\'t happening', to('MISSED', x), 'plain'))
}, (x) => made(x.v) ? 'Visit summary' : d.arrived(x.v) ? 'Back to the visit' : 'Check in', (x) => show(to(made(x.v) ? 'DONE' : d.arrived(x.v) ? 'VISIT' : 'ARRIVAL', x)))
/** What isn't in the home yet, what somebody raised since you were last here, and a visit that's on hold (HH-678, HH-688, HH-679). */
export const lacking = (v) => (v.brief?.supplies || []).filter((s) => !['there', 'fine'].includes(s.state)), raised = (v) => v.brief?.raised || []
const before = (v) => { const L = lacking(v), R = raised(v), k = v.brief?.hold; return [v.status === 'held' || k ? hint('Don\'t go yet', k?.words || 'This visit is on hold. Scheduling will tell you when it\'s back on.', 'red') : '', L.length ? section('Bring or ask about', L.map((s) => item('layers', s.item, s.words, () => sheet(s.item, lead(s.words), s.needed_by ? row('Needed by', d.day(s.needed_by)) : '', muted('The supply desk has this on its list too.')), 'amber'))) : '', R.length ? section('Raised since you were last here', R.map((r) => item('message', cut(r.words, 90), `${r.said_by || 'The team'} · ${d.age(r.at)}${r.count > 1 ? ` · said ${r.count} times` : ''} · ${r.answer || r.told ? 'answered' : r.owner ? `${r.owner} has it` : 'nobody has it yet'}`, () => sheet('What was raised', lead(r.words), row('From', r.said_by || 'The team'), row('When', d.Age(r.at)), row('Who has it', r.owner || 'Nobody yet'), (r.notes || []).map((n) => track([n.by, d.age(n.at)].filter(Boolean).join(' · '), n.words)), r.answer ? hint('The answer', r.answer, 'mint') : r.told ? hint('You looked into it', r.told, 'mint') : stack(hint('Not answered yet', 'Ask about it while you\'re there, and write down what they say.', 'amber'), aide(v) ? '' : area('What you found and what you did', 'looked:' + r.concern, '', 3), aide(v) ? '' : btn('Answer it', async () => { const k = 'looked:' + r.concern, t = val(k).trim(); if (!t) return toast('Write down what you found.'); const u = await d.post('looked', v.id, { concern: r.concern, text: t }); r.told = t; empty(v.id, k); closeSheet(); refresh(); tell(u, () => d.it.both?.has(u) ? 'Saved next to what the others wrote. It\'s still on the list.' : 'Answered. It\'s off the list.') }, 'primary'))), r.answer || r.told ? 'mint' : 'amber'))) : ''] }
export const clock = () => d.now().slice(11, 16)
const hours = (a, b) => (Date.parse(b.slice(0, 19) + 'Z') - Date.parse(a.slice(0, 19) + 'Z')) / 36e5
/** The time now, for a box that asks when something happened. For a visit that's being written up the next day, the time now is never the answer, so the box starts empty and names the day. */
export const clockFor = (v) => { const a = d.arrived(v), n = d.now(); return v.date === n.slice(0, 10) || a && hours(a, n) < 6 ? clock() : '' }
export const onDay = (v, label) => clockFor(v) ? label : `${label} on ${d.day(v.date)}`
/** What's odd about a time she got there, or nothing. A morning that was meant to be an evening comes out twelve hours off. */
export const oddArrival = (v, t) => { const p = v.planned?.[0]; return hours(d.now(), t) > 3 ? `It's ${d.hm(d.now())} now, so ${d.hm(t)} hasn't come yet.` : p && Math.abs(hours(p.slice(0, 16) + ':00', t)) >= 10 ? `This visit was planned for ${d.hm(p)}.` : '' }
/** What's odd about how long a visit was, or nothing. */
export const oddStay = (a, z) => hours(a, z) > 5 ? `That's a visit of ${Math.round(hours(a, z))} hours, from ${d.hm(a)} to ${d.hm(z)}.` : ''
/** Whether the times on this visit can still be changed here. A signature settles them. */
export const canFix = (v) => !!d.arrived(v) && !v.note_signed && !d.standing(v).signed && !d.missed(v)
/** Changes a time that was typed wrong. Gives back what's wrong with the new one, or nothing. */
export async function fixTime(v, what, clock_, why) {
  if (!clock_) return 'Enter a time.'; if (!why.trim()) return 'Say why it\'s changing, in a few words.'
  const a = d.arrived(v), z = d.leftAt(v), t = what === 'arrived' ? d.at(v, clock_) : d.at(v, clock_, a); if (what === 'arrived' && z && t >= z) return `You left at ${d.hm(z)}, and that's not after ${d.hm(t)}. Change the time you left first.`; if (what === 'left' && t <= a) return `You got there at ${d.hm(a)}, so you can't have left at ${d.hm(t)}.`
  d.work(v.id)[what] = t; await d.post(what === 'arrived' ? 'arrive' : 'leave', v.id, { fix: true, why: why.trim(), identified: true }, t)
}
const changeTime = (x, what) => { const was = what === 'arrived' ? d.arrived(x.v) : d.leftAt(x.v), [T, W] = what === 'left' ? ['fixtime:left', 'timewhy:left'] : ['fixtime', 'timewhy']; sheet(what === 'arrived' ? 'Change the arrival time' : 'Change the time you left', row('It says', `${d.hm(was)}${was.slice(0, 10) === x.v.date ? '' : `, ${d.day(was)}`}`), field('It should say', T, '', 'time'), field('Why it\'s changing', W, '', 'text', 'placeholder="I picked PM and meant AM"'), muted('The first time stays on the record, with your reason.'),
  btn('Change it', async () => { const no_ = await fixTime(x.v, what, val(T), val(W)); if (no_) { changeTime(x, what); return toast(no_) } empty(x.v.id, T, W); closeSheet(); refresh(); toast(keptHere('The new time')) }, 'primary'), btn('Cancel', () => { empty(x.v.id, T, W); closeSheet() }, 'plain')) }
const timeWrong = (x) => !canFix(x.v) ? '' : btn('A time is wrong', () => d.leftAt(x.v) ? sheet('Which one is wrong?', btn(`Arrival, ${d.hm(d.arrived(x.v))}`, () => changeTime(x, 'arrived')), btn(`Departure, ${d.hm(d.leftAt(x.v))}`, () => changeTime(x, 'left')), btn('Cancel', closeSheet, 'plain')) : changeTime(x, 'arrived'), 'plain')
add('ARRIVAL', 'Check in', (x) => made(x.v) ? hint('This visit is done', d.arrived(x.v) ? 'Its arrival is already recorded.' : 'It\'s already in the chart.', 'mint') : x.v.may_open ? stack(card(b(`${kindOf(x.v)} · ${d.name(x.v.patient)}`), field('Arrival time', 'arrivalTime', clockFor(x.v), 'time', clockFor(x.v) ? 'data-now' : ''), muted(d.long(x.v.date))), choice('Two identifiers verified?', 'idok', ['Yes', 'No']), choice('Ready for the visit?', 'ready', ['Yes', 'No']), val('idok') === 'No' || val('ready') === 'No' ? hint('Pause check-in', 'Keep care unstarted and call the care manager.') : muted('Confirm both answers before opening the visit.')) : hint('You can\'t open this visit', x.v.why_not),
  (x) => made(x.v) ? 'Visit summary' : 'Record arrival', async (x) => {
    if (made(x.v)) return show(to('DONE', x)); if (!x.v.may_open) return toast(x.v.why_not); const back = d.missed(x.v); if (d.arrived(x.v) && !back) return show(to('VISIT', x)); if (val('idok') !== 'Yes' || val('ready') !== 'Yes') return toast('Both checks must be confirmed first.'); const z = onPage('arrivalTime', val('arrivalTime', clockFor(x.v))); if (!z) return toast('Enter a time.')
    const t = d.at(x.v, z), go = async () => { const w = d.work(x.v.id); w.arrived = t; delete w.missed; await d.post('arrive', x.v.id, { identified: true, ...(back ? { after_all: true } : {}) }, t); empty(x.v.id, 'arrivalTime', 'idok', 'ready'); show(to('VISIT', x)); toast(keptHere('Arrival')) }, odd = oddArrival(x.v, t)
    return odd ? ask(`Did you get there at ${d.hm(t)}?`, `${odd} Check AM and PM.`, 'Yes, that\'s right', go) : go()
  })
add('MISSED', 'Visit not made', (x) => stack(card(b(d.name(x.v.patient)), muted(`${x.v.name} · ${d.day(x.v.date)}`)), choice('What happened?', 'missWhy', ['Patient said no', 'Nobody home', 'In the hospital', 'Appointment', 'Weather or roads', 'Something else']), val('missWhy') === 'Something else' ? field('Say what happened', 'missOther') : '', field('Who did you tell?', 'missTold', '', 'text', 'placeholder="Name, and when"'), area('What happens next', 'missPlan', '', 2), muted('The care manager sees this. The order still says what it says, so a missed visit gets looked at.')),
  'Record it', async (x) => {
    const why = val('missWhy') === 'Something else' ? val('missOther') : val('missWhy'); if (!why?.trim()) return toast('Say what happened.'); if (!val('missTold').trim()) return toast('Say who you told.')
    if (d.leftAt(x.v) || d.standing(x.v).signed) return toast('This visit was made. The time you left is on it, or the note is signed.'); d.work(x.v.id).missed = d.now(); await d.post('missed', x.v.id, { why, told: val('missTold'), plan: val('missPlan'), at_the_door: !!d.arrived(x.v) }); empty(x.v.id, 'missWhy', 'missOther', 'missTold', 'missPlan'); show('FD01'); toast('Saved. This visit is marked not made.')
  })

// ---- In the home
const words = (v, s) => d.note(v.id).lines.filter((l) => l.section === s), has = (v, s) => words(v, s).length > 0, no = (v, s) => d.work(v.id).say.not_done?.[s]
/** What she's told the nurse at this visit, and how far it got. */
const reports = (id) => { const L = d.it.works[id]?.told; return typeof L === 'string' ? [{ text: L }] : L || [] }, sentYet = (rows) => rows.find((r) => r?.why) ? 'no' : rows.some(Boolean) ? 'waiting' : 'sent', rowOf = (uid) => d.it.out.find((r) => uid && r.uid === uid), reported = (id) => { const L = reports(id); return L.length ? sentYet(L.map((y) => rowOf(y.uid))) : '' }
/** Who really has it. No nurse on the case means the care manager does, and saying "the nurse" would leave nobody looking. */
const nurse = (v) => v.tells && !v.tells.nurse ? 'the care manager' : 'the nurse', whoHas = (v, L) => L.map((y) => y.to).filter(Boolean).at(-1) || v.tells?.name || 'The nurse'
const done = (v, s) => has(v, s) || !!no(v, s)
const marked = (v) => (v.tasks?.tasks || []).filter((t) => d.work(v.id).form['task:' + t]).length
export function steps(v) {
  const w = d.work(v.id), n = d.note(v.id), st = d.standing(v), S = v.ask.sections, asks = n.questions.length, loose = n.unsorted.length
  const note = st.signed ? 'Signed' : !d.any(w) ? 'Nothing entered yet' : loose ? countOf(loose, 'detail') + ' to place' : asks ? `${asks} question${asks > 1 ? 's' : ''} to answer` : 'Draft · not signed', sign = ['SIGNED', 'edit', 'Patient\'s signature', done(v, 'signatures') ? words(v, 'signatures')[0]?.text || 'Couldn\'t sign' : 'Not recorded', done(v, 'signatures')]
  if (aide(v)) return [['TASKS', 'clip', 'Today\'s tasks', `${marked(v)} of ${v.tasks?.tasks.length || 0} marked`, marked(v) > 0 && marked(v) === (v.tasks?.tasks.length || 0)], ['REPORT', 'alert', 'Something changed?', { sent: `${whoHas(v, reports(v.id))} has it`, waiting: 'Waiting to go. If it can\'t wait, call', no: 'The office said no to it' }[reported(v.id)] || `Tell ${nurse(v)} the same day`, reported(v.id) === 'sent'], sign, ['REVIEW', 'check', 'Visit closeout', st.signed ? 'Signed' : 'Review and sign', !!st.signed]]
  const meds = d.chart(v.patient)?.medicines?.filter(differs).length || 0
  return [S.includes('vital_signs') && ['VITALS', 'activity', 'Vital signs', has(v, 'vital_signs') ? 'Saved' : no(v, 'vital_signs') ? 'Not taken' : 'Enter readings', done(v, 'vital_signs')],
    ['ASSESS', 'clip', ['PT', 'OT', 'ST'].includes(v.discipline) ? 'Tests and function' : v.discipline === 'MSW' ? 'What you talked about' : 'Assessment', has(v, 'assessment') ? 'Saved' : 'What you saw and heard', done(v, 'assessment')],
    v.scored && ['SCORES', 'chart', 'Function scores', w.scores || v.scores ? w.settled || Object.keys(v.scores?.settled || {}).length ? 'Scored and compared' : 'Scored' : '10 things to score', !!w.scores || !!v.scores], (S.includes('medicines') || v.discipline === 'SN') && ['CL07', 'meds', 'Medications', meds ? `${meds} to look at` : 'The three lists agree', !meds],
    ['CL08', 'note', 'ADAPT visit note', note, !!w.entries.length && !asks && !loose], sign, ['CL12', 'users', 'Follow-up', ...handed(v, 'Hand something over')], ['REVIEW', 'check', 'Visit closeout', st.signed ? 'Signed' : d.leftAt(v) ? 'Departure recorded' : 'Review and sign', !!st.signed]].filter(Boolean)
}
/** A bottle that was found after somebody had settled this medicine, or stopped it, and doesn't say the same. */
export const again = (m) => m.in_the_home === true && !!m.home_after && m.home_after === (m.settled?.at || m.stopped) && !!(m.home_apart || m.stopped)
export const differs = (m) => { if (again(m)) return true; if (m.settled || m.stopped) return false; if (m.in_the_home && m.home_apart) return true; const l = [m.on_hospital_list, m.on_office_list, m.in_the_home].filter((y) => y != null); return !!m.dose_apart || l.length > 1 && l.some((y) => y !== l[0]) }
export const sentFor = (v) => [...(d.it.pack.sent || []).filter((m) => m.visit === v.id), ...d.it.out.filter((r) => r.kind === 'ask' && r.body.visit === v.id).map((r) => ({ kind: r.body.kind, to: r.body.to_name, words: r.body.words, again: r.body.again, due: r.body.due, waiting: true, why: r.why }))]
/** One somebody can't take is over once it's been handed to somebody else. */
export const stillOpen = (L) => L.filter((m) => !(m.cant && L.some((y) => y !== m && y.kind === m.kind && (y.again === m.id || y.words === m.words && (y.waiting || y.at > m.at)))))
/** How the handoffs from this visit stand, in the same words on every page: [what it says, whether every one of them was taken]. A question to somebody isn't a handoff. */
export function handed(v, none = 'Nothing handed over') {
  const L = stillOpen(sentFor(v).filter((m) => m.kind === 'Handoff')), took = L.filter((m) => m.taken), cant = L.find((m) => m.cant), who = (m) => m.to || 'Somebody'; if (!L.length) return [none, false]
  if (L.some((m) => m.why)) return ['The office said no to it', false]; if (L.some((m) => m.waiting)) return ['Waiting to go', false]; if (cant) return [`${who(cant)} can\'t take it. It\'s still yours`, false]
  const wait = L.find((m) => !m.taken); return !wait ? [L.length > 1 ? `All ${L.length} were taken` : `${who(took[0])} has it`, true] : [L.length > 1 && took.length ? `${took.length} of ${L.length} taken. Waiting on ${who(wait)}` : `Waiting on ${who(wait)}. It\'s yours until then`, false]
}
export const place = (s, x) => s === 'CL07' ? to('CL07', x.v.patient) : to(s, x)
export function bar(v) {
  const need = v.ask.sections
  if (!need.length) return muted('No note sections requested')
  const written = new Set(d.note(v.id).lines.map((l) => l.section)), missing = need.filter((s) => !written.has(s))
  const explained = missing.filter((s) => no(v, s)).length, next = missing.find((s) => !no(v, s))
  const addressed = need.length - missing.length + explained
  return col(b(`${addressed} of ${need.length} note sections addressed`), meter(addressed, need.length),
    explained ? muted(`${explained} marked not done with a reason`) : '',
    d.standing(v).signed ? '' : muted(next ? `Next blank section · ${NAMES()[next] || next.replaceAll('_', ' ')}` : 'Review the note at visit closeout'))
}
const check = (v) => (d.chart(v.patient)?.clock || []).find((k) => /reassess/i.test(k.name) && k.due && (!k.who || k.who.includes(v.discipline)))
/** Words in this note that name a kind of trouble. FAITH points at them. Whether it's trouble is the clinician's to say. */
function trouble(x, t) {
  const going = d.it.out.some((r) => r.kind === 'start' && r.visit === x.v.id && r.body.kind === t.kind)
  if (t.over) return ''
  if (t.item) return item('flag', `${t.name} is being followed`, `${t.has || 'Nobody'} has it${t.due ? t.due.slice(11, 16) === '23:59' ? ` until the end of ${d.day(t.due)}` : ` until ${d.hm(t.due)}, ${d.day(t.due)}` : ''}`, () => { location.href = '/workflows/runs/' + encodeURIComponent(t.item) }, 'amber')
  if (going) return hint('This is waiting to go', 'It opens as soon as there\'s signal. If it can\'t wait, call the doctor now.', 'amber')
  return hint(t.doctor ? 'This may need a doctor today' : 'This may need somebody today', `“${t.words}”`, 'amber', btn('Follow it until it\'s over', () => ask(t.name, 'One item opens with your name on it. FAITH gets the call ready, and it stays open until the record shows it\'s over.', 'Open it', async () => { const u = await d.post('start', x.v.id, { kind: t.kind, words: t.words }); refresh(); tell(u, 'It\'s yours. The call is ready on its page.', 'Saved. It opens as soon as there\'s signal. If it can\'t wait, call the doctor now.') })))
}
function visitAction(x) {
  if (!d.arrived(x.v)) return ['Check in', to('ARRIVAL', x)]
  if (d.leftAt(x.v)) return ['Visit summary', to('DONE', x)]
  const step = steps(x.v).find(([id, , , , done]) => !done && !['CL12', 'REPORT', 'CL07'].includes(id))
  return step ? ['Next · ' + step[2], place(step[0], x)] : ['Review visit', to('REVIEW', x)]
}
add('VISIT', (x) => x.v.name, (x) => {
  const { v } = x, [s, c] = status(v), k = ['PT', 'OT', 'ST'].includes(v.discipline) && check(v)
  return stack(card(between(b(kindOf(v)), tag(s, c)), muted(d.arrived(v) ? `Arrived ${d.hm(d.arrived(v))} · ${me()}` : `${when(v)} · ${me()}`), bar(v)), k ? hint(`A therapist's reassessment is due ${d.day(k.due)}`, k.why, 'cyan') : '', notTaken(x), (v.trouble || []).map((t) => trouble(x, t)),
    section('Visit documentation', steps(v).map(([p, i, title, says, ok]) => item(i, title, says, place(p, x), p === 'CL07' && !ok ? 'amber' : ok ? 'mint' : 'cyan'))),
    aide(v) ? '' : btn('Record declined or deferred care', to('MARA', x), 'plain'), aide(v) ? '' : btn('Report a change or family concern', to('REPORT', x), 'plain'), v.rule ? btn('What this visit has to cover', () => sheet(v.name, lead(v.must_have), row('Who may do it', v.who_may), v.ask.rules.map((r) => row(r.rule.name, `version ${r.rule.version}`)), muted(`Rule library, version ${v.rule.version}, source ${v.rule.source}`)), 'plain') : '')
}, (x) => visitAction(x)[0], (x) => show(visitAction(x)[1]))

// Numbers somebody could mistype. These catch a slipped finger and nothing else. What a reading means is the clinician's to say.
const SIGNS = [['sys', 'Systolic · mmHg', 40, 300], ['dia', 'Diastolic · mmHg', 20, 200], ['pulse', 'Pulse · bpm', 20, 250], ['spo', 'SpO₂ · %', 40, 100], ['temp', 'Temp · °F', 80, 110], ['rr', 'Resp. / min', 4, 70], ['pain', 'Pain · 0 to 10', 0, 10], ['weight', 'Weight · pounds', 20, 900]]
/** What the clinician already said or wrote about these parts, outside this page's own boxes. An empty box beside "Saved" would look like a lost reading. */
export const already = (id, ...parts) => { const mine = new Set(Object.values(d.work(id).form).map((f) => f.n)); return d.note(id).lines.filter((l) => parts.includes(l.section) && !l.n.some((n) => mine.has(n))).map((l) => l.text.replace(/[.]?$/, '.')).join(' ') }
const inNote = (x, ...parts) => { const t = already(x.v.id, ...parts); return t ? hint('Already in your note', `${t} You don't have to enter these again.`, 'mint') : '' }
add('VITALS', 'Vital signs', (x) => {
  const s = boxes(x.v.id), f = (k) => field(SIGNS.find((y) => y[0] === k)[1], k, s[k] || '', 'number', 'data-form'), old = (d.chart(x.v.patient)?.reading || []).filter((r) => r.values.bp).at(-1), L = d.work(x.v.id).form
  return stack(inNote(x, 'vital_signs'), field(onDay(x.v, 'Measured at'), 'measured', s.measured || clockFor(x.v), 'time', s.measured || !clockFor(x.v) ? '' : 'data-now'), grid(f('sys'), f('dia')), grid(f('pulse'), f('spo')), grid(f('temp'), f('rr')), grid(f('pain'), f('weight')), old ? muted(`Last time, ${d.day(old.date)}: ${old.values.bp}, pulse ${old.values.pulse}, oxygen ${old.values.oxygen}%${old.values.pain != null ? `, pain ${old.values.pain}` : ''}.`) : muted('No earlier reading is on this device.'), muted('Leave a box empty if you didn\'t take it. Empty never turns into zero.'), L.signs || L.pain || L.weight ? !store.safe && d.waitingFor(x.v.id).length ? tag('On this page only', 'amber') : tag(store.safe ? 'Saved on this device' : 'Saved', 'mint') : btn('Vital signs weren\'t taken', () => skip(x, 'vital_signs', 'Why weren\'t they taken?'), 'plain'))
}, 'Save vital signs', async (x) => { const s = boxes(x.v.id), no_ = await saveSigns(x.v.id, (k) => val(k, s[k]), onPage('measured', val('measured', s.measured || clockFor(x.v)))); if (no_) return toast(no_.says); const n = d.note(x.v.id), F = d.work(x.v.id).form, own = ['signs', 'pain', 'weight'].map((k) => F[k]?.n), in_ = (l) => l.section === 'vital_signs' || own.includes([].concat(l.n)[0]), two = n.two.find((q) => q.lines.some(in_)), any_ = two || n.lines.some(in_) || n.unsorted.some(in_); if (no(x.v, 'vital_signs') && [...n.lines, ...n.two.flatMap((q) => q.lines)].some((l) => l.section === 'vital_signs')) await d.decide(x.v.id, 'not_done', 'vital_signs')          // pain is in another part of the note, and it's still a reading from this page
  show(two ? `SECT/${x.v.id}/${two.lines[0].section}` : any_ ? place('ASSESS', x) : to('VITALS', x)); toast(two ? `${keptHere('Readings')} There are two numbers for ${two.what} now. Say which is right.` : any_ ? keptHere('Readings') : 'Taken out of the note. What you entered first is kept.') })
/** Which of these boxes did she touch? A page can open with no reading in it, or an old one. What she didn't touch isn't something she took out. */
const touched = (id, ...keys) => keys.some((k) => d.work(id).box[k] !== undefined)
/** An empty page is still something to save when she emptied it: what was in those boxes comes out of the note. */
const clearing = (id, forms, keys) => forms.some((k) => d.work(id).form[k]) && touched(id, ...keys)
const settled_ = async (id, parts, boxes_) => { const list = [], had = d.work(id).form; for (const [key, says, keys, how] of parts) { if (had[key] && !touched(id, ...keys)) continue; if (says) list.push({ text: says, how, key }); else if (had[key]) await d.takeOut(id, had[key].n, key) } await d.enterAll(id, list, boxes_) }
/** Checks the readings, then writes them down as the clinician's own entries. The phone and the desk both come here. Gives back what's wrong, or nothing. */
export async function saveSigns(id, get, at) {
  const g = {}; for (const [k, name, lo, hi] of SIGNS) { const s = String(get(k) ?? '').trim(); if (!s) continue; const n = +s; if (!Number.isFinite(n) || n < lo || n > hi) return { key: k, says: `Check ${name.split(' · ')[0].toLowerCase()}. ${s} looks like a slip.` }; g[k] = String(n) }
  if (!g.sys !== !g.dia) return { key: g.sys ? 'dia' : 'sys', says: 'Blood pressure needs both numbers.' }; if (!Object.keys(g).length && !clearing(id, ['signs', 'pain', 'weight'], SIGNS.map((y) => y[0]))) return { key: 'sys', says: 'Nothing is entered yet.' }
  const t = [g.sys && `Blood pressure ${g.sys}/${g.dia}`, g.pulse && `pulse ${g.pulse}`, g.rr && `breathing ${g.rr}`, g.temp && `temperature ${g.temp}`, g.spo && `oxygen ${g.spo}%`].filter(Boolean).join(', ') + takenAt(at)
  const all = SIGNS.map((y) => y[0]).concat('measured')
  await settled_(id, [['signs', g.sys || g.pulse || g.rr || g.temp || g.spo ? t[0].toUpperCase() + t.slice(1) : '', all.filter((k) => !['pain', 'weight'].includes(k))], ['pain', g.pain && `Pain ${g.pain} of 10`, ['pain']], ['weight', g.weight && `Weight ${g.weight} pounds`, ['weight']]], all)
}
export const takenAt = (t) => t ? `, taken at ${d.hm('T' + t)}` : '', LIMITS = SIGNS
export function skip(x, s, q) { const k = 'skip:' + s; sheet(q || 'It wasn\'t done', area('Why, in your own words', k, '', 3), btn('Save the reason', async () => { const t = val(k).trim(); if (!t) return toast('A reason goes in the note.'); await d.decide(x.v.id, 'not_done', s, t); empty(x.v.id, k); refresh(); toast('The note will say it wasn\'t done, and why.') }, 'primary'), btn('Cancel', closeSheet, 'plain')) }

// What a therapist or a social worker measures. Each one turns into the same sentence every time, made only of what was tapped or typed.
const HELP = ['no help', 'set-up only', 'standby help', 'light help', 'hands-on help']
const TESTS = {
  PT: [['walk', 'How far did they walk? · feet', 'number'], ['aid', 'With', ['nothing', 'a cane', 'a walker']], ['help', 'And how much help', HELP], ['tug', 'Timed Up and Go · seconds', 'number'], ['steps', 'Steps climbed', 'number']],
  OT: [['upper', 'Dressing the upper body', HELP], ['lower', 'Dressing the lower body', HELP], ['bath', 'Bathing', HELP], ['toilet', 'Using the toilet', HELP]],
  ST: [['swallow', 'Safe swallows, out of 10', 'number'], ['named', 'Words found, out of 10', 'number']]
}
const SENTENCE = { walk: (g) => `Walked ${g.walk} feet${g.aid ? g.aid === 'nothing' ? ' with no device' : ' with ' + g.aid : ''}${g.help ? `${g.aid ? ' and' : ' with'} ${g.help}` : ''}`, tug: (g) => `Timed Up and Go ${g.tug} seconds`, steps: (g) => `Climbed ${g.steps} steps`, upper: (g) => `Dressed the upper body with ${g.upper}`, lower: (g) => `Dressed the lower body with ${g.lower}`, bath: (g) => `Bathed with ${g.bath}`, toilet: (g) => `Used the toilet with ${g.toilet}`, swallow: (g) => `Swallowed safely ${g.swallow} of 10 times`, named: (g) => `Found the word ${g.named} of 10 times` }
export const sentences = SENTENCE, tests = TESTS
const CHANGE = { Improved: 'Better than last visit', Same: 'Same as last visit', Declined: 'Worse than last visit', Unknown: 'Can\'t tell if anything changed since last visit' }
add('ASSESS', (x) => ['PT', 'OT', 'ST'].includes(x.v.discipline) ? 'Tests and function' : x.v.discipline === 'MSW' ? 'What you talked about' : 'Assessment', (x) => {
  const T = TESTS[x.v.discipline] || [], old = (d.chart(x.v.patient)?.reading || []).filter((r) => r.values.walked).at(-1), s = boxes(x.v.id)
  return stack(inNote(x, 'assessment', 'skin'), choice('Change since last visit', 'change', Object.keys(CHANGE).slice(0, 3), s.change, null, true), T.map(([k, l, a]) => a === 'number' ? field(l, k, s[k] || '', 'number') : choice(l, k, a, s[k], null, true)), x.v.discipline === 'PT' && old ? muted(`Last time, ${d.day(old.date)}: walked ${old.values.walked} feet.`) : '',
    area('Patient\'s words', 'report', s.report || '', 3, 'placeholder="What they said, the way they said it"'), area(T.length ? 'What you did and how they responded' : x.v.discipline === 'MSW' ? 'What you found and what you arranged' : 'Observed today', 'observed', s.observed || '', 4, 'placeholder="What you saw for yourself"'), muted('Record only what you observed. Anything left open comes back as a question.'), d.note(x.v.id).lines.length ? btn('See it in the note', to('CL08', x)) : '')
}, 'Save assessment', async (x) => { const s = boxes(x.v.id), no = await saveAssessment(x.v, (k) => val(k, s[k])); if (no) return toast(no.says); show(to('VISIT', x)); toast(keptHere('Assessment')) })
export async function saveAssessment(v, get) {
  const id = v.id, g = {}, T = TESTS[v.discipline] || []; for (const [k, , a] of TESTS[v.discipline] || []) { const s = String(get(k) ?? '').trim(); if (s) { if (a === 'number' && !(+s >= 0 && +s < 10000)) return { key: k, says: 'Check the number. It looks like a slip.' }; if (/swallow|named/.test(k) && +s > 10) return { key: k, says: 'That one is out of 10.' }; g[k] = a === 'number' ? String(+s) : s } }
  const change = get('change'), says = String(get('report') ?? '').trim(), saw = String(get('observed') ?? '').trim(); if (!g.walk && touched(id, 'walk') && !touched(id, 'aid', 'help')) { delete g.aid; if (v.discipline === 'PT') delete g.help }          // the walk came out, and what went with it does too
  if (!change && !says && !saw && !Object.keys(g).length && !clearing(id, ['observed', 'report', 'change', ...Object.keys(SENTENCE).map((k) => 'test:' + k)], ['observed', 'report', 'change', ...T.map((y) => y[0])])) return { key: 'observed', says: 'Nothing is entered yet.' }
  if (g.aid && !g.walk || g.help && !g.walk && v.discipline === 'PT') return { key: 'walk', says: 'How far did they walk?' }
  await settled_(id, [...Object.entries(SENTENCE).map(([k, f]) => ['test:' + k, g[k] && f(g), k === 'walk' ? ['walk', 'aid', 'help'] : [k], 'tap']), ['observed', saw, ['observed'], spoken(id, 'observed')], ['report', says && `Patient says "${says.replaceAll('"', '\'')}"`, ['report'], spoken(id, 'report')], ['change', change && CHANGE[change], ['change'], 'tap']], ['change', 'report', 'observed', 'spoke', ...T.map((y) => y[0])])
}
/** What's in the boxes, read back out of the entries they made. A page that opens later starts from here. */
export function boxes(id) {
  const w = d.work(id), f = w.form, out = {}, n = d.note(id), at_ = (L, k) => L.filter((l) => [].concat(l.n).includes(f[k].n)), kept_ = (k) => !['signs', 'pain', 'weight'].includes(k) || at_([...n.two.flatMap((q) => q.lines), ...n.unsorted], k).length ? f[k].text : at_(n.lines, k).map((l) => l.own || l.text).join(', '), T = (k) => f[k] && !d.leftOut(w, f[k].n) ? kept_(k) : '', pick          // what's still in the note from this page. A number that was changed somewhere else since isn't put back by it
  = (k, r, ...to_) => { const m = r.exec(T(k)); if (m) to_.forEach((y, i) => { if (m[i + 1]) out[y] = m[i + 1] }) }
  const N = '(\\d+(?:\\.\\d+)?)', num = (k, words_, ...to_) => pick(k, new RegExp(words_.replaceAll('#', N), 'i'), ...to_)
  num('signs', 'blood pressure #/#', 'sys', 'dia'); num('signs', 'pulse #', 'pulse'); num('signs', 'breathing #', 'rr'); num('signs', 'temperature #', 'temp'); num('signs', 'oxygen #', 'spo'); num('pain', 'pain #', 'pain'); num('weight', 'weight #', 'weight')
  const t = /taken at (\d+):(\d\d) ([AP])M/.exec(T('signs')); if (t) out.measured = `${String(+t[1] % 12 + (t[3] === 'P' ? 12 : 0)).padStart(2, '0')}:${t[2]}`
  if (T('observed')) out.observed = T('observed'); pick('report', /^Patient says "([^]*)"$/, 'report'); out.change = Object.keys(CHANGE).find((k) => CHANGE[k] === T('change')) || ''
  pick('test:walk', /^Walked (\d+(?:\.\d+)?) feet(?: with (no device|a cane|a walker))?(?: (?:and|with) (.+))?$/, 'walk', 'aid', 'help'); if (out.aid === 'no device') out.aid = 'nothing'
  for (const k of ['tug', 'steps', 'swallow', 'named']) pick('test:' + k, /(\d[\d.]*)/, k); for (const k of ['upper', 'lower', 'bath', 'toilet']) pick('test:' + k, / with (.+)$/, k); return out
}

const taskCard = (v) => section('Today\'s tasks', v.tasks?.tasks.length ? v.tasks.tasks.map((t) => told('clip', t, `Assigned · ${v.tasks.from}, ${d.age(v.tasks.at)}`)) : told('alert', 'No tasks are written down', `Call ${nurse(v)} before you start.`, 'amber'))
add('TASKS', 'Today\'s tasks', (x) => {
  const w = d.work(x.v.id), T = x.v.tasks; if (!T?.tasks.length) return hint('No tasks are written down for this patient', `Call ${nurse(x.v)} before you start. Do only what's on the plan.`)
  return stack(muted(`From ${T.from}, ${d.age(T.at)}. Do only what's on this list.`), T.tasks.map((t) => { const f = w.form['task:' + t], ok = f?.text === `${t}: done`; return card(between(b(t), f ? tag(ok ? 'Done' : 'Not done', ok ? 'mint' : 'amber') : ''), div('choice', [tap('Done', () => task(x, t, `${t}: done`), ok ? 'active' : '', '', `aria-pressed="${ok}"`), tap('Not done', () => sheet(`${t} wasn't done`, div('choice', ['Patient said no', 'Family did it', 'Not enough time', 'Not safe today'].map((r) => tap(r, () => task(x, t, `${t}: not done, ${r[0].toLowerCase()}${r.slice(1)}`), ''))), field('Or say why', 'why:' + t), btn('Save the reason', () => { const y = val('why:' + t).trim(); if (!y) return toast('Say why it wasn\'t done.'); return task(x, t, `${t}: not done, ${low(y)}`) }, 'primary')), f && !ok ? 'active' : '', '', `aria-pressed="${!!f && !ok}"`)]), f && !ok ? muted(up(f.text.slice(t.length + 2).replace(/^not done, /, ''))) : '') }))
}, 'Back to the visit', (x) => show(to('VISIT', x)))
const task = async (x, t, says) => { await d.enterAll(x.v.id, [{ text: says, how: 'tap', key: 'task:' + t, into: 'interventions' }], ['why:' + t]); refresh() }
add('REPORT', 'Something changed', (x) => { const how = reported(x.v.id), L = reports(x.v.id), rn = d.person().role === 'RN'; return stack(x.v.tells && !x.v.tells.nurse ? hint('No nurse is on this case', 'This goes to the patient care manager.', 'cyan') : '', lead(aide(x.v) ? `Tell ${nurse(x.v)} what\'s different today. Skin, swelling, pain, breathing, eating, mood, a fall, anything that isn\'t how it usually is.` : 'Write down what\'s different, or what they\'re worried about. It goes on this patient\'s one list, with anything the others already said about it.'), choice('Who noticed?', 'saidBy', [['me', 'I did'], ['The patient', 'The patient'], ['Family or a caregiver', 'Family']], 'me'), area('What was noticed', 'noticed', '', 4, 'placeholder="Left calf looks bigger than the right"'), micRow('noticed'), L.length ? hint({ sent: rn ? 'On the list' : `${whoHas(x.v, L)} has it`, waiting: 'Waiting to go', no: 'The office said no to this' }[how], `${L.map((y) => `“${y.text}”`).join(' ')}${how === 'waiting' ? ' It goes when there\'s signal. If it can\'t wait, call.' : how === 'no' ? ' ' + L.map((y) => rowOf(y.uid)?.why || '').join(' ').trim() : ''}`, how === 'sent' ? 'mint' : 'amber', ...L.map((y) => rowOf(y.uid)).filter((r) => r?.why).map((r) => btn('See what to do', () => refusal(r)))) : '', hint('If it can\'t wait, call', 'Trouble breathing, chest pain, a bad fall or bleeding that won\'t stop is 911 first, then the office.', 'red')) },
  (x) => d.person().role === 'RN' ? 'Put it on the list' : `Send it to ${nurse(x.v)}`, async (x) => { const t = val('noticed').trim(); if (!t) return toast('Say what changed.'); const id = x.v.id, w = d.work(id), rn = d.person().role === 'RN', by = val('saidBy', 'me'), r = d.row('report', id, { text: t, said_by: by === 'me' ? null : by }), went = { uid: r.uid, text: t }, says = () => tell(r.uid, () => rn ? 'It\'s on this patient\'s list.' : `${whoHas(d.visit(id) || x.v, reports(id))} has it.`, 'Saved. It goes as soon as there\'s signal. If it can\'t wait, call.')
    if (shut(x)) { w.told = [...reports(id), went]; await d.keepFrom(id, [r], ['noticed', 'saidBy', 'spoke']); d.later(0); show(to('VISIT', x)); return says() }          // the note is signed, and it stays signed. What changed after that still gets to somebody
    w.told = [...reports(id), went]
    await d.enterAll(id, [{ text: `${rn ? 'Raised' : `Told ${nurse(x.v)}`}: ${by === 'me' ? '' : by === 'The patient' ? 'the patient says ' : 'the family says '}${low(t)}`, how: spoken(id, 'noticed') }], ['noticed', 'saidBy', 'spoke'], [r]); show(to('VISIT', x)); says() })
add('OFFER', 'A visit is offered', (x) => { const i = d.it.pack.inbox.find((y) => y.kind === 'offer' && y.id === x.sub0), o = i?.about; if (!o) return hint('That offer is over', 'Somebody took it, it ran out, or scheduling took it back.', 'cyan', btn('Back to my day', 'FD01')); const mine = d.visits().filter((v) => v.date === o.day), run = d.it.pack.week.find((w) => w.date === o.day)?.visits.length
  return stack(card(between(tag('Waiting on you', 'violet'), muted(`Until ${d.hm(o.expires)}`)), lg(o.name), lead(`${d.long(o.day)}${o.start ? `, ${d.hm(o.start)} to ${d.hm(o.end)}` : ''}`), row('Where', o.town || `${o.branch} branch`), row('How long', `About ${o.minutes} minutes`), row('Driving', `About ${o.drive} minutes, estimated`), row('You\'ve seen them', o.seen ? `${o.seen} time${o.seen > 1 ? 's' : ''}` : 'Never'), row('Your day already has', `${mine.length || run || 0} visit${(mine.length || run || 0) === 1 ? '' : 's'}`), row('Sent by', o.sent_by || 'Scheduling')), hint(o.asked ? 'The patient said you\'re OK' : 'The patient hasn\'t been asked yet', o.asked ? 'Scheduling asked before sending this.' : 'Scheduling checks with them before the day changes.', o.asked ? 'mint' : 'amber'), muted('You see the name and the chart once you say yes. It isn\'t yours until then.'), area('Anything to tell scheduling', 'offerWords:' + i.id, '', 2), btn('I can\'t take it', () => settleOffer(i, 'no'))) },
  (x) => d.it.pack.inbox.some((y) => y.kind === 'offer' && y.id === x.sub0) ? 'Yes, I\'ll take it' : null, (x) => settleOffer(d.it.pack.inbox.find((y) => y.id === x.sub0), 'yes'))
let asking = false
async function settleOffer(i, said) { if (asking) return; asking = true; try { const k = 'offerWords:' + i.id, r = await d.answer(i.id, said, val(k)); if (r.state !== 'refused') set(k, ''); show('FD01'); toast(r.state === 'refused' ? r.why : said === 'yes' ? `It's yours. ${d.day(r.day)} is on your schedule.` : 'Scheduling knows you can\'t.') } catch (e) { toast(e.says || 'This one needs signal, because somebody else may take it first.') } finally { asking = false } }
/** What's on the visit already about the patient's signature, for the page to open with. */
const signedBy = (id) => { const f = d.work(id).form.sig?.text, m = /^Signed for the patient by ([^]+)$/.exec(f || ''), why = no({ id }, 'signatures'); return m ? { sig: 'other', sigWho: m[1] } : f ? { sig: f } : why ? { sig: 'none', sigWhy: why } : {} }
add('SIGNED', 'Patient\'s signature', (x) => { const s = signedBy(x.v.id), on = val('sig', s.sig); return stack(choice('What happened?', 'sig', [['Patient signed', 'Patient signed'], ['other', 'Someone signed for them'], ['none', 'Nobody could sign']], s.sig), on === 'other' ? field('Who signed?', 'sigWho', s.sigWho || '', 'text', 'placeholder="Name, and who they are"') : on === 'none' ? field('Why not?', 'sigWhy', s.sigWhy || '') : '', muted('This records what happened. The signature itself is taken where your agency takes it now.')) },
  'Save', async (x) => { const s = signedBy(x.v.id), no = await saveSignature(x.v.id, (k) => val(k, s[k])); if (no) return toast(no.says); empty(x.v.id, 'sig', 'sigWho', 'sigWhy'); show(to('VISIT', x)); toast(store.safe ? 'Saved on this device.' : `Written down. ${ONLY}`) })
export async function saveSignature(id, get) {
  const s = get('sig'), who = String(get('sigWho') ?? '').trim(), why = String(get('sigWhy') ?? '').trim(); if (!s) return { says: 'Pick what happened.' }
  if (s === 'none') { if (!why) return { key: 'sigWhy', says: 'Say why.' }; const f = d.work(id).form.sig; if (f) await d.takeOut(id, f.n, 'sig'); return void await d.decide(id, 'not_done', 'signatures', why) }
  if (s === 'other' && !who) return { key: 'sigWho', says: 'Say who signed.' }; await d.decide(id, 'not_done', 'signatures'); await d.enter(id, s === 'other' ? `Signed for the patient by ${who}` : s, 'tap', 'sig')
}
const looking = (x) => mismatchOf(x) && !val('decision') && !val('what').trim() && !val('maraWords').trim()
const mismatchOf = (x) => d.chart(x.v.patient)?.['mismatch-visit']?.find((m) => m.state === 'open')
add('MARA', 'Care decision', (x) => stack(card(field('Care you offered', 'what', '', 'text', 'placeholder="The dressing change"'), field('Observed at', 'decisionTime', clock(), 'time', 'data-now')), choice('What happened with it?', 'decision', ['Done', 'Declined', 'Deferred']), area('Patient\'s words', 'maraWords', '', 3), mismatchOf(x) && !val('decision') ? '' : val('decision') === 'Done' ? hint('Write what you did in the note', 'This page is for care that didn\'t happen.', 'cyan') : hint('The order still stands', 'Saying no today doesn\'t change the order. The note keeps their words, and a later try gets its own entry.'), mismatchOf(x) ? hint('Conflicting entry', mismatchOf(x).sentence) : ''),
  (x) => looking(x) ? 'Compare entries' : val('decision') === 'Done' ? 'Write it in the note' : 'Save the decision', async (x) => {
    if (looking(x)) return show(to('CONFLICT', mismatchOf(x).key))
    const w = val('what').trim(), s = val('decision'); if (!s) return toast('Pick what happened.'); if (s === 'Done') { const box = d.work(x.v.id).box, said = [w, val('maraWords').trim()].filter(Boolean).join('. '); if (said) box.note = [box.note?.trim(), said].filter(Boolean).join(' '); empty(x.v.id, 'what', 'decision', 'maraWords', 'decisionTime'); return show(to('CL08', x)) } if (!w) return toast('Say what it was.')
    const said_ = val('maraWords').trim(), t = onPage('decisionTime', val('decisionTime'))          // each one is its own entry. A second refusal doesn't take the place of the first
    await d.enterAll(x.v.id, [{ text: `Patient ${s === 'Declined' ? 'declined' : 'put off'} ${low(w)}${t ? `, at ${d.hm('T' + t)}` : ''}` }, ...(said_ ? [{ text: `Patient says "${said_.replaceAll('"', '\'')}"`, how: spoken(x.v.id, 'maraWords') }] : [])], ['what', 'decision', 'maraWords', 'decisionTime', 'spoke']); show(to('CL08', x)); toast('Saved. Their words are in the note.')
  })

// ---- The note
export function micRow(key) { return canListen() ? tap([icon('mic', 22), state.listening === key ? 'Microphone on. Tap to stop' : 'Dictate'], () => listen(key, (words_) => set(key, `${val(key)}${val(key) && !/\s$/.test(val(key)) ? ' ' : ''}${words_}`)), 'action mic' + (state.listening === key ? ' on' : '')) : '' }
export const HOW = { type: 'typed', tap: 'tapped', dictate: 'dictated' }
/** The line somebody opened, wherever it is by now. Another device's note can come in while the question is up, and then its place isn't the same. */
export const still = async (id, uid, f) => { const e = d.work(id).entries.find((y) => y.uid === uid); if (!e) { refresh(); return toast('The note changed while that was open. Look at it again.') } await f(e.n); refresh() }
export const everything = (x) => { const w = d.work(x.v.id), off = w.say.struck || []; sheet('Everything you entered', w.entries.length ? w.entries.map((e) => card(muted(`${d.hm(e.at)} · ${HOW[e.how]}${off.includes(e.n) ? ' · taken out of the note' : ''}`), lead(e.text), off.includes(e.n) ? btn('Put it back', () => still(x.v.id, e.uid, (n) => d.putBack(x.v.id, n))) : btn('Take it out of the note', () => still(x.v.id, e.uid, (n) => d.takeOut(x.v.id, n)), 'plain'))) : muted('Nothing yet.'), others(x), muted('An entry never changes. One you take out stays here.')) }
/** What's in a version of this note she didn't pick, and not in this one. It's hers too, so she can read it and add any line of it. */
export const elsewhere = (x) => { const has = new Set(d.work(x.v.id).entries.map((e) => e.uid)); return x.v.entries.filter((e) => !has.has(e.uid) && x.v.versions.some((y) => y.entries.some((z) => z.uid === e.uid && !(y.decided?.struck || []).includes(z.n)))) }
const others = (x) => { const L = d.twoOf(x.v) ? [] : elsewhere(x); return L.length ? section('In the version you didn\'t pick', L.map((e) => card(muted(`${d.day(e.at)}, ${d.hm(e.at)} · ${HOW[e.how]}`), lead(e.text), shut(x) ? '' : btn('Add it to this note', async () => { await d.bring(x.v.id, e.uid); refresh(); everything(x); toast('It\'s in this note now. Check where it went.') })))) : '' }
// The draft already includes conflicting readings in its questions.
const countOf = (n, word) => n + ' ' + word + (n === 1 ? '' : 's')
const questionTitle = (q) => q.kind === 'two' ? 'Conflicting ' + q.what + ' readings. Which one is right?' : q.question
const sectionPath = (x, s) => 'SECT/' + x.v.id + '/' + s
const openedCount = (n) => n.sections.filter((s) => s.opened).length + ' of ' + n.sections.length + ' sections opened'
export const parts = (x, n, asOpened) => n.sections.map((s) => {
  const text = n.lines.filter((y) => y.section === s.section).map((y) => y.text).join('. ')
  const reason = s.answer && ((s.no_need ? 'No skilled need today · ' : 'Not done · ') + s.answer)
  const conflict = n.questions.find((q) => q.section === s.section && q.kind === 'two')
  const status = asOpened ? (s.opened ? 'Opened' : 'Open to review') : conflict ? conflict.values.join(' or ') : cut(text) || reason || 'No details yet'
  const detail = s.asks ? countOf(s.asks, 'question') + ' · ' + status : status
  const tone = s.asks ? 'amber' : (asOpened ? s.opened : s.n || s.answer) ? 'mint' : 'cyan'
  return item(ICON[s.section], NAMES()[s.section], detail, sectionPath(x, s.section), tone)
})
/** A signed note is for reading. Changing it takes a tap, and then it isn't signed any more. */
/** What the signed note says now: her own wording, or the correction that stands on it. */
/** A tap that would undo a signature stops here. Until the chart has the note it can go back to a draft. After that it's corrected, and both are kept. */
export function signedStop(v, link, open_, since) {
  return d.standing(v).inChart ? sheet('This note is in the chart', lead('What you just did isn\'t in it. To change what the note says, correct it. The first one stays, and both say so.'), btn('Correct this note', link, 'primary')) : ask(since ? 'This note was signed somewhere else' : 'Change a signed note?', `${since ? `You signed it at ${d.hm(d.standing(v).signed)} on another device or page, after this one was opened. What you just did isn't in it. If you change it, it` : 'It'} goes back to a draft, and you sign it again. The one you signed is kept.`, 'Change it', () => { d.work(v.id).box.open = true; d.typed(); return open_() })
}
export const reads = (x) => { const c = d.standing(x.v).signed && d.corrected(x.v), w = written(x); return c ? Object.entries(d.partsOf(c.text, w[0]?.[0])) : w }
const mended = (x) => { const c = d.corrected(x.v); return c ? hint(c.waiting ? 'You corrected this, and it\'s waiting to go' : `You corrected this ${d.age(c.at)}`, `Because: ${c.why}`, 'cyan') : '' }
export const signedNote = (x) => { const st = d.standing(x.v), done = st.inChart, doc = (x.c?.documents || []).find((y) => y.visit_id === x.v.id), link = doc ? `CL10/${x.pid}/${doc.key}` : `CL10/${x.pid}`
  return stack(card(tag('Signed ' + d.hm(st.signed), 'mint'), mended(x), muted(me())), reviewSections(x), (d.it.pack.route === 'side by side' ? btn('Review EHR placement', to('PLACE', x)) : ''), loose(x).map((l) => item('edit', 'Typed, and not in this note', `${l.name}: “${cut(l.words, 90)}”`, () => typedAfter(x, l, link), 'amber')), done ? btn('Correct this note', link) : btn('Change something', () => ask('Change a signed note?', 'It goes back to a draft, and you sign it again. The one you signed is kept.', 'Change it', () => { d.work(x.v.id).box.open = true; d.flush(); closeSheet(); refresh() })), btn('Review what you entered', () => everything(x)), done ? muted(st.fixing ? 'The chart has the note the way it read before you corrected it. The correction goes with the next sync.' : 'It\'s in the chart. A correction goes beside it, with today\'s date.') : muted('It isn\'t in the chart yet, so you can still change it.')) }
export const shut = (x) => d.shut(x.v)
/** Something typed on this visit's pages that the signed note doesn't have. */
export const loose = (x) => leftovers().filter((l) => l.id === x.v.id && !/^(PREP|REPORT|MISSED|SCORES)/.test(l.go || ''))
export const throwAway = (l) => empty(l.id, ...l.keys)
const typedAfter = (x, l, link) => { const { inChart } = d.standing(x.v); sheet(l.name, lead(`“${l.words}”`), muted(inChart ? 'The note was signed without this, and it\'s in the chart. If it belongs there, correct the note.' : 'The note was signed without this.'), btn('Copy', () => copy(l.words)), inChart ? btn('Correct this note', link, 'primary') : btn('Change the note', () => { const { box } = d.work(x.v.id); if (!l.go) { empty(x.v.id, ...l.keys); box.note = [box.note?.trim(), l.words].filter(Boolean).join(' ') } box.open = true; d.typed(); show(l.go || to('CL08', x)) }, 'primary'), btn('Throw it away', () => ask('Throw these words away?', 'Nobody can get them back.', 'Throw them away', () => { empty(x.v.id, ...l.keys); refresh() }), 'plain')) }
/** What the office wouldn't take isn't in the note, so the note says so, and what to do about it is one tap away. */
const notTaken = (x, ...kinds) => { const L = d.it.out.filter((r) => r.why && (r.visit === x.v.id || r.body?.visit === x.v.id) && (r.kind !== 'report' || !aide(x.v))); return L.filter((r) => (r.kind !== 'version' || L.length === 1) && (!kinds.length || kinds.includes(r.kind))).map((r) => hint({ entry: 'The office didn\'t receive this entry', sign: 'Your signature didn\'t go through' }[r.kind] || `The office said no: ${SAYS[r.kind].toLowerCase()}`, `${r.body?.text || r.body?.words ? `“${cut(r.body.text || r.body.words, 140)}” ` : ''}${r.why}`, 'amber', btn('See what to do', () => refusal(r)))) }
/** The entry somebody is saying again, when that's what the box is for. */
export const fixing = (w) => w.box.fix && w.entries.find((e) => e.uid === w.box.fix || e.n === w.box.fix)
export const noteState = (x) => { const st = d.standing(x.v); return val('note').trim() ? 'Not saved yet' : st.signed ? 'Signed ' + d.hm(st.signed) : d.any(d.work(x.v.id)) ? 'Unsigned draft' : 'Nothing saved yet' }
function noteSync(v) {
  const out = d.waitingFor(v.id).filter((r) => ['entry', 'version', 'sign'].includes(r.kind))
  if (out.some((r) => r.why)) return color('Sync needs review', 'amber')
  if (d.twoOf(v)) return color('Two versions to compare', 'amber')
  if (out.length || d.unsaid(true).includes(v.id)) return store.safe ? 'Saved on device · Sync pending' : color('Keep this page open · Sync pending', 'amber')
  return d.work(v.id).base ? 'Draft synced with office' : ''
}
function noteNext(x) {
  const w = d.work(x.v.id)
  if (state.listening === 'note') return ['Stop dictation to review', finishDictation]
  if (val('note').trim() || !d.any(w)) return [fixing(w) ? 'Save correction' : 'Save and organize note']
  const n = d.note(x.v.id), u = n.unsorted[0], q = n.questions[0]
  if (d.twoOf(x.v)) return ['Compare note versions', to('RECONNECT', x)]
  if (u && q?.kind !== 'two') return ['Choose a section', () => locateDetail(x, u)]
  if (q) return ['Check ' + NAMES()[q.section].toLowerCase(), sectionPath(x, q.section)]
  return ['Review & copy', to('SIGN', x)]
}
const locateDetail = (x, u) => moving(x, d.work(x.v.id).entries.find((e) => e.n === u.n)?.uid, u.from, u.text)
add('CL08', 'ADAPT visit note', (x) => {
  const { v } = x, n = d.note(v.id), w = d.work(v.id), saved = d.any(w), fix = fixing(w)
  const heading = fix ? 'Correct this entry' : saved ? 'Add to the note' : aide(v) ? 'Visit details' : 'Assessment and visit summary'
  const prompt = aide(v) ? 'Describe the care provided and the patient’s response.' : canListen() ? 'Type or dictate your findings, care and the patient’s response.' : 'Describe your findings, care and the patient’s response.'
  const q = n.questions[0]
  return stack(div('noteStatus', [h('<span class="strong" id="noteState" role="status">' + esc(noteState(x)) + '</span>'), saved ? h('<span id="noteSync"' + (val('note').trim() ? ' hidden' : '') + '>' + noteSync(v) + '</span>') : '']),
    notTaken(x),
    fix ? hint('Editing an earlier entry', 'This takes the place of the earlier entry when you save. The original stays in your history.', 'cyan', btn('Keep both entries', () => { empty(v.id, 'fix'); refresh() })) : '',
    !saved ? muted('ADAPT organizes your entries by section and flags missing or conflicting details. You review the draft before signing.') : '',
    area(heading, 'note', '', saved && !fix ? 3 : 5, 'class="noteEdit" placeholder="' + esc(prompt) + '"'), micRow('note'),
    saved ? div('noteProgress', [b(openedCount(n)), meter(n.sections.filter((s) => s.opened).length, n.sections.length),
      n.questions.length ? color(countOf(n.questions.length, 'question') + ' · ' + questionTitle(q), 'amber') : '']) : '',
    n.unsorted.length ? section('Choose a section for each detail', n.unsorted.map((u) => item('alert', u.text, 'Choose section or exclude', () => locateDetail(x, u), 'amber'))) : '',
    saved && (q || n.unsorted.length) && written(x).length ? btn('Review & copy', to('SIGN', x)) : '',
    saved ? section('Review draft sections', parts(x, n)) : '',
    saved ? btn('Review what you entered', () => everything(x)) : '',
    d.it.pack.drafting ? muted(d.it.pack.drafting.says) : '', muted(me()))
}, (x) => noteNext(x)[0], async (x) => {
  const [, next] = noteNext(x)
  if (next) return typeof next === 'function' ? next() : show(next)
  const text = val('note').trim()
  if (!text) { D.querySelector('[data-key="note"]')?.focus(); return toast('Enter your visit details first.') }
  const id = x.v.id
  await d.enterAll(id, [{ text, how: spoken(id, 'note'), instead: d.work(id).box.fix }], ['note', 'spoke', 'fix'])
  refresh()
  if (d.it.here === id && !store.safe) toast(ONLY)
})
const moving = (x, uid, from, text) => sheet('Where does this go?', lead(`“${text}”`), div('choice wrap', x.v.ask.sections.concat(['coordination', 'supplies', 'incidents'].filter((s) => !x.v.ask.sections.includes(s) && !aide(x.v))).map((s) => tap(NAMES()[s], () => still(x.v.id, uid, async (n) => { await d.decide(x.v.id, 'placed', `${n}:${from}`, s); toast(`In ${NAMES()[s].toLowerCase()} now.`) }), ''))), btn('Leave it out of the note', () => still(x.v.id, uid, (n) => d.decide(x.v.id, 'placed', `${n}:${from}`, 'out')), 'plain'))
/** Says one thing again. Words already in the box and not saved don't get lost for it. */
/** What she said, without a number she's already said wasn't the right one. */
const asLeft = (x, e) => d.note(x.v.id).dropped.filter((y) => y.n === e.n && y.kept && y.words.length < e.text.length).flatMap((y) => y.cut || [y.words]).reduce((t, w) => t.replace(w, '').replace(/([,;.])\s*[,;.](?=\s)/, '$1').replace(/^[\s,;]+/, ''), e.text)
function sayAgain(x, e) {
  const y = d.work(x.v.id), had = (y.box.note || '').trim(), go = () => { y.box.note = asLeft(x, e); y.box.fix = e.uid; delete y.box.spoke; d.typed(); show(to('CL08', x)); toast('Edit the original entry below. Saving keeps the first version in your history.') }
  if (!had || had === e.text.trim() || fixing(y) === e) return had && had !== e.text.trim() ? show(to('CL08', x)) : go()
  sheet('You have words that aren\'t saved', lead(`“${cut(had, 240)}”`), btn('Save those first', async () => { await d.enterAll(x.v.id, [{ text: had, how: spoken(x.v.id, 'note'), instead: y.box.fix }], ['note', 'spoke', 'fix']); go() }, 'primary'), btn('Throw those away', go), btn('Cancel', closeSheet, 'plain'))
}
function lineSheet(x, l) {
  const w = d.work(x.v.id), e = w.entries.find((y) => y.n === l.n[0]), put = (...to_) => still(x.v.id, e.uid, (n) => d.decide(x.v.id, 'placed', `${n}:${l.from}`, ...to_))
  sheet('Where this came from', card(muted(`${d.hm(e.at)} · ${HOW[e.how]}`), lead(h(`“${lead(e.text.slice(0, l.from)).s.replace(/<\/?p[^>]*>/g, '')}<mark>${lead(e.text.slice(l.from, l.to)).s.replace(/<\/?p[^>]*>/g, '')}</mark>${lead(e.text.slice(l.to)).s.replace(/<\/?p[^>]*>/g, '')}”`))), row('How it\'s known', origin(l)), btn('Move to another section', () => moving(x, e.uid, l.from, l.text)), btn('Change what I said', () => sayAgain(x, e)), l.moved ? btn('Put it back where it was', () => put()) : '', btn('Leave it out of the note', () => put('out'), 'plain'))
}
/** Each question has its own box. Two about one part don't share. */
const boxOf = (q) => `answer:${q.section}:${q.kind}${q.rule ? ':' + q.rule.id : ''}`
function question(x, q) {
  const s = q.section, k = boxOf(q), box = d.work(x.v.id).box, old = 'answer:' + s; if (box[old] !== undefined && q.kind !== 'two') { box[k] ??= box[old]; delete box[old] } if (q.kind === 'two') return hint(questionTitle(q), q.why, 'amber', div('choice', q.values.map((y) => tap(y, async () => { await d.choose(x.v.id, q, y); refresh() }, ''))), btn(q.values.length > 2 ? 'They\'re all right' : 'Both are right', async () => { await d.choose(x.v.id, q, q.values); refresh() }, 'plain'), muted('Pick both when you took it more than once.'))
  return hint(q.question, q.why, 'amber', area('Your answer', k, '', 2), micRow(k), btn('Add it to the note', async () => { const t = val(k).trim(); if (!t) return toast('Nothing is written yet.'); await d.enterAll(x.v.id, [{ text: t, how: spoken(x.v.id, k) }], [k, 'spoke']); refresh() }), q.kind === 'need' ? btn('There was no skilled need today', () => skip(x, 'need', 'No skilled need today'), 'plain') : ['empty', 'rule'].includes(q.kind) ? btn('It wasn\'t done', () => skip(x, s), 'plain') : '', q.rule ? btn('Which rule asks for this', () => sheet(q.rule.name, lead(q.why), row('Version', q.rule.version), row('In force from', q.rule.starts_on ? d.day(q.rule.starts_on) + ', ' + q.rule.starts_on.slice(0, 4) : 'Before FAITH\'s records'), row('Source', q.rule.source), q.rule.where ? muted(q.rule.where) : ''), 'plain') : '')
}
// One entry can cover several sections. Show a correction beside the retained reading.
function correctionIn(y, facts) {
  if (!y.cut) return facts.some((z) => z.n.includes(y.n) && z.text.includes(y.kept))
  const source = readings(y.words), retained = y.kept.split(' and ')
  return facts.some((z) => readings(z.own || z.text).some(([name, , value]) =>
    retained.includes(value) && source.some(([what, , old]) => name === what && y.said.split(', ').includes(old))))
}
// Session-only reminder. A changed section needs a fresh copy. Nothing here records EHR delivery.
const copiedSections = new WeakMap()
const toOpen = (v, s) => !d.standing(v).signed && d.note(v.id).sections.some((part) => part.section === s && !part.opened)
export function copyLabel(v, section, words) {
  const prior = copiedSections.get(d.work(v.id))?.get(section)
  if (toOpen(v, section)) return 'Open & copy'
  return prior === undefined ? 'Copy' : prior === words ? 'Copy again' : 'Copy update'
}
// Only an explicit “Open & copy” opens a section. Signing and placement are separate actions.
export async function copyReview(v, section, words, fallback, redraw) {
  const opens = toOpen(v, section), work = d.work(v.id), signed = d.standing(v).signed
  if (!await copy(words, fallback)) return
  const current = d.visit(v.id)
  if (!current?.may_open || current.patient !== v.patient || d.work(v.id) !== work || d.twoOf(current) ||
      d.standing(current).signed !== signed || !reads({ v: current }).some(([s, text]) => s === section && text === words)) {
    return toast('The note changed. Review the current text before pasting.')
  }
  if (opens) await d.opened(v.id, section)
  if (!copiedSections.has(work)) copiedSections.set(work, new Map())
  copiedSections.get(work).set(section, words)
  redraw()
}
// A review box contains exactly one section, as it would read in the note. Keep UI text out of the clipboard.
function copyIssue(v, section) {
  if (d.twoOf(v)) return 'Compare the two note versions before copying.'
  if (d.note(v.id).questions.some((q) => q.section === section && q.kind === 'two')) return 'Resolve the conflicting readings before copying.'
  if (d.waitingFor(v.id).some((r) => r.why && ['entry', 'version', 'sign', 'amend'].includes(r.kind))) return 'Review the rejected changes before copying.'
  if (state.listening || unsavedOn({ v }).length) return 'Save your edits before copying.'
  if (d.corrected(v)?.waiting) return 'Wait for the correction to sync before copying.'
  if (!d.shut(v) && d.corrected(v)) {
    const a = against({ v })
    if (a.missing.length || a.still.length || a.why.length) return 'Review the previous correction before copying.'
  }
  return ''
}
function copySection(x, section, text) {
  const { id, patient } = x.v, signed = d.standing(x.v).signed, name = NAMES()[section] || section
  const label = copyLabel(x.v, section, text)
  return tap(label, () => {
    // Sync can replace the visit while an editor has focus. Never copy an older rendering.
    const v = d.visit(id)
    if (!v?.may_open || v.patient !== patient || d.it.here !== id || d.standing(v).signed !== signed ||
        !reads({ v }).some(([s, words]) => s === section && words === text)) {
      refresh()
      return toast('The note changed. Review this section again before copying.')
    }
    const issue = copyIssue(v, section)
    if (issue) return toast(issue)
    const box = D.getElementById('ehr-' + section)
    if (box?.textContent !== text) return toast('Review the current section before copying.')
    return copyReview(v, section, text, () => {
      if (box?.isConnected && box.textContent === text) D.getSelection()?.selectAllChildren(box)
      toast('Copy unavailable. Select the text and use your device’s Copy command.')
    }, () => { if (box.isConnected) refresh() })
  }, 'action secondary', label + ' ' + name, `data-copy-section="${esc(section)}"`)
}
const copyText = (s, words) => h(`<div class="adp-copy" id="ehr-${esc(s)}">${esc(words)}</div>`)
function reviewBox(x, s, words, label, changed = false) {
  const conflict = d.note(x.v.id).questions.some((q) => q.section === s && q.kind === 'two')
  return div('ehrBox', [
    between(b(label || NAMES()[s] || s), changed ? tag('Changed', 'amber') : conflict ? tag('Check readings', 'amber') : copySection(x, s, words)),
    copyText(s, words)
  ])
}
function sectionCopy(x) {
  const words = written(x).find(([s]) => s === x.sub)?.[1]
  if (!words || d.note(x.v.id).questions.some((q) => q.section === x.sub && q.kind === 'two')) return ''
  return reviewBox(x, x.sub, words, 'Draft for EHR')
}
function reviewSections(x, changed = []) {
  const parts = reads(x)
  if (!parts.length && !changed.length) return ''
  return div('ehrReview', [
    muted(d.standing(x.v).signed ? 'Copy each section into the matching EHR field.' : 'Unsigned draft · Paste each section into the matching EHR field. If you edit it, copy it again.'),
    parts.map(([s, words]) => reviewBox(x, s, words, '', changed.includes(s))),
    changed.filter((s) => !parts.some(([key]) => key === s)).map((s) => flex(caption(NAMES()[s]), tag('Taken out', 'amber')))
  ])
}
// An explicit section entry uses the same durable local queue as the general note.
function sectionEditor(x, section) {
  if (!section) return ''
  const s = section.section, k = 'detail:' + s, name = NAMES()[s]
  return h('<details class="addDetail"' + (val(k).trim() ? ' open' : '') + '><summary>Add to ' + esc(name) + '</summary>' +
    stack(area('New detail', k), micRow(k), btn('Save in this section', async () => {
      const id = x.v.id, text = val(k).trim()
      if (!text) return toast('Enter a detail first.')
      await d.enterAll(id, [{ text, how: spoken(id, k), into: s }], [k, 'spoke'])
      refresh()
      if (d.it.here === id) {
        // On a phone the editor may have scrolled the revised wording out of view.
        D.getElementById('ehr-' + s)?.closest('.ehrBox')?.scrollIntoView({ block: 'nearest' })
        toast(keptHere('Entry'))
      }
    })) + '</details>')
}
function nextSection(x) {
  const list = d.note(x.v.id).sections, at = list.findIndex((s) => s.section === x.sub)
  const next = [...list.slice(at + 1), ...list.slice(0, at)].find((s) => !s.opened)
  return next ? ['Review ' + NAMES()[next.section].toLowerCase(), sectionPath(x, next.section)] : ['Review before signing', to('SIGN', x)]
}
add('SECT', (x) => NAMES()[x.sub], (x) => {
  const n = d.note(x.v.id), s = x.sub, l = n.lines.filter((y) => y.section === s), q = n.questions.filter((y) => y.section === s), gone = n.dropped.filter((y) => y.kept && y.said), part = n.sections.find((y) => y.section === s), why = part?.no_need ? 'need' : s, not = no(x.v, why), was = !not && d.work(x.v.id).over?.[s]
  if (d.standing(x.v).signed == null && d.any(d.work(x.v.id))) d.opened(x.v.id, s)
  return stack(part ? muted(openedCount(d.note(x.v.id))) : '', sectionCopy(x), l.length ? section('Select an entry to review or correct it', l.map((y) => tap([div('round ' + (y.origin === 'unknown' && !y.moved ? 'amber' : 'cyan'), icon({ seen: 'search', measured: 'activity', done: 'check', told: 'message', carried: 'clock' }[y.origin] || 'edit', 23)), col(b(y.text), muted(origin(y))), color(icon('chevron', 20), 'chev')], () => lineSheet(x, y), 'item'))) : not || q.some((y) => y.kind === 'two') ? '' : card(muted('Nothing is in this part yet.')),
    not ? hint(why === 'need' ? 'No skilled need today' : 'Not done', not, 'cyan', btn('Take that back', async () => { await d.decide(x.v.id, 'not_done', why); refresh() }, 'plain')) : was ? hint('You\'d said this wasn\'t done', `“${was}” That's out of the note now, because something is written here.`, 'cyan', btn('It still wasn\'t done', async () => { await d.decide(x.v.id, 'not_done', s, was); refresh() }, 'plain')) : '', q.map((y) => question(x, y)), gone.filter((y) => correctionIn(y, l)).map((y) => muted(`You said ${y.said} and you said ${y.kept}. The note has ${y.kept}. The other one stays in what you entered.`)), sectionEditor(x, part), btn('Return to ADAPT note', to('CL08', x), 'plain'))
}, (x) => nextSection(x)[0], (x) => show(nextSection(x)[1]))

// ---- The scores, first by themselves
add('SCORES', 'Function scores', (x) => {
  const { v } = x, w = d.work(v.id), S = v.scale, got = w.scores || v.scores?.ten_items, cmp = w.compared || v.comparison, set_ = w.settled || v.scores?.settled || {}
  if (!v.scored) return hint('This visit has no function scores', '', 'cyan')
  if (got) return stack(hint('Your scores are in', `Finished on ${v.form || 'the form in force today'}.`, 'mint'), section('What you scored', Object.entries(S.items).map(([k, l]) => row(l, typeof got[k] === 'number' ? `${got[k]} · ${S.score[got[k]]}` : S.other[got[k]]))),
    !cmp ? hint('What others wrote shows after the office has your scores', 'It comes with the next sync. You can go on without it.', 'cyan') : cmp.length ? cmp.map((c) => hint(`${c.name}: you scored ${c.score}, ${c.means}`, '', 'amber', c.said.map((y) => track(`${y.who}, ${y.role} · ${d.day(y.date)}`, `“${y.words}”`, 'violet')), set_[c.item] ? muted({ kept: 'You kept your score.', changed: 'You changed your score.', 'both right': `Both are right: ${set_[c.item].why}` }[set_[c.item].did]) : [area('Why, in your own words', 'cmp:' + c.item, '', 2), btn('Keep my score', () => settle(x, c, 'kept')), btn('Both are right', () => settle(x, c, 'both right')), choice('Or change it to', 'chg:' + c.item, [6, 5, 4, 3, 2, 1].map((n) => [n, String(n)])), val('chg:' + c.item) ? btn(`Change it to ${val('chg:' + c.item)}`, () => settle(x, c, 'changed'), 'primary') : ''])) : hint('Nothing anyone wrote this week differs by much', 'FAITH looked at the notes from the last seven days.', 'mint'))
  return stack(lead('Score what the patient usually does, from what you saw today. What others wrote stays hidden until yours are in.'), Object.entries(S.items).map(([k, l]) => { const y = val('s:' + k); return card(b(l), div('choice', [6, 5, 4, 3, 2, 1].map((n) => tap(String(n), () => { set('s:' + k, n); refresh() }, y === n ? 'active' : '', `${n}, ${S.score[n]}`, `aria-pressed="${y === n}"`))), muted(typeof y === 'number' ? S.score[y] : y ? S.other[y] : '6 is no help, 1 is all of it done for them'), btn(y && typeof y !== 'number' ? 'Not tried' : 'It wasn\'t tried', () => sheet(`${l} wasn't tried`, Object.entries(S.other).map(([c, t]) => btn(t, () => { set('s:' + k, c); refresh() }))), 'plain')) }))
}, (x) => x.v.scored && !(d.work(x.v.id).scores || x.v.scores) ? 'My scores are final' : 'Back to the visit', async (x) => {
  const w = d.work(x.v.id); if (!x.v.scored || w.scores || x.v.scores) return show(to('VISIT', x)); const g = Object.fromEntries(Object.keys(x.v.scale.items).map((k) => [k, val('s:' + k)])), miss = Object.keys(g).filter((k) => !g[k]); if (miss.length) return toast(`${miss.length} still to score. ${x.v.scale.items[miss[0]]} is one.`)
  ask('Are these your own scores?', 'After this, FAITH shows what others wrote this week. You can still change a score, and the first one stays on record.', 'Yes, they\'re mine', async () => { w.scores = g; await d.post('scores', x.v.id, { items: g }); empty(x.v.id, ...Object.keys(g).map((k) => 's:' + k)); d.later(0); refresh() })
})
export async function settle(x, c, did) { const why = val('cmp:' + c.item).trim(); if (did !== 'kept' && !why) return toast('Say why, in your own words.'); const w = d.work(x.v.id), n = val('chg:' + c.item); w.settled = { ...(w.settled || x.v.scores?.settled || {}), [c.item]: { did, why, score: n } }; if (did === 'changed') w.scores = { ...(w.scores || x.v.scores.ten_items), [c.item]: n }; await d.post('settle', x.v.id, { items: { [c.item]: { did, why, score: n } } }); empty(x.v.id, 'cmp:' + c.item, 'chg:' + c.item); refresh() }

// ---- Closing it out
const oneOr = (s, one, many) => `${NAMES()[s]} ${/s$/.test(NAMES()[s]) ? many : one}`          // "Skin is empty", and "Vital signs are empty"
const leftSays = { unsorted: (y) => ['Choose a section for ' + countOf(y.n, 'detail'), 'CL08'], two: () => ['Confirm conflicting readings', null], empty: (y) => [oneOr(y.section, 'is empty', 'are empty'), null], need: () => ['Nothing shows what needed a skilled person', null], open: (y) => [oneOr(y.section, 'hasn\'t been opened', 'haven\'t been opened'), null] }
/** Her words on this visit that are still in a box. A signature says the note is finished, and it can't be while some of it isn't in it. */
const unsavedOn = (x) => leftovers().filter((l) => (l.id === x.v.id || l.keys.includes('found:' + x.v.id)) && l.name !== 'Visit not made').map((l) => [`Not saved yet, ${l.name[0].toLowerCase()}${l.name.slice(1)}: ${/^\d+ of/.test(l.words) ? l.words : `“${cut(l.words, 60)}”`}`, openLeft(l), 'Resume entry'])
// The signing checklist links to the first unopened section. Each one still has to be opened separately.
function remainingSteps(x, compact) {
  const left = d.note(x.v.id).left, unopened = left.filter((y) => y.kind === 'open')
  const steps = (compact ? left.filter((y) => y.kind !== 'open') : left).map((y) => {
    const [text, page] = leftSays[y.kind](y)
    return [text, page ? to(page, x) : sectionPath(x, y.section)]
  })
  if (compact && unopened.length) steps.push([countOf(unopened.length, 'section') + ' left to open', sectionPath(x, unopened[0].section), 'Review one at a time or use Open & copy below'])
  return steps
}
export const blockers = (x, compact = false) => [...unsavedOn(x), ...d.it.out.filter((r) => r.why && r.visit === x.v.id && ['entry', 'arrive', 'scores'].includes(r.kind)).map((r) => [r.kind === 'entry' ? `The office doesn't have “${cut(r.body.text, 60)}”` : `The office said no: ${SAYS[r.kind].toLowerCase()}`, () => refusal(r)]), ...remainingSteps(x, compact), ...(d.arrived(x.v) ? [] : [['Your arrival isn\'t recorded', to('ARRIVAL', x)]]), ...(x.v.scored && !(d.work(x.v.id).scores || x.v.scores) ? [['The ten function scores aren\'t in', to('SCORES', x)]] : []), ...(d.twoOf(x.v) ? [['There are two versions of this note', to('RECONNECT', x)]] : [])]
export const receipt = (st) => !st.signed ? ['Not sent yet', 'It goes after you sign', 'cyan'] : st.fixing ? ['Your correction isn\'t in the chart yet', d.it.pack.route === 'side by side' ? 'Once the office has it, place what changed' : 'It goes with the next sync', 'amber'] : st.state === 'arrived' ? ['In the chart', 'Every part is placed', 'mint'] : st.state === 'stuck' ? ['Stuck on the way', st.why || 'The chart didn\'t answer', 'red'] : st.state === 'sent' ? ['Sent', 'Waiting for the chart to say it has it', 'cyan'] : ['Not in the chart yet', d.it.pack.route === 'side by side' ? 'Copy each section and confirm placement' : 'It goes with the next sync', 'amber']
function chartStep(x, st, receiptInfo) {
  const [status, detail, tone] = receiptInfo
  const manual = d.it.pack.route === 'side by side'
  if (!st.signed) return item('sync', 'Chart receipt', 'Sign the note first', to('SIGN', x), tone)
  if (manual && !st.fixing && st.state !== 'stuck') {
    return st.state === 'arrived'
      ? item('check', 'Chart placement confirmed', 'Review the sections you marked as placed', to('PLACE', x), tone)
      : item('file', 'Transfer to chart', 'Copy each section and confirm placement', to('PLACE', x), 'amber')
  }
  return item('sync', 'Chart receipt', status + ' · ' + detail, to('PLACE', x), tone)
}
add('REVIEW', 'Visit closeout', (x) => {
  const { v } = x, n = d.note(v.id), st = d.standing(v), stop = blockers(x), r = receipt(st), t = d.leftAt(v)
  return stack(notTaken(x, 'arrive', 'leave', 'sign', 'scores', 'settle', 'ask'), card(row('Arrival', d.arrived(v) ? d.hm(d.arrived(v)) : 'Not recorded'), t ? row('Departure', d.hm(t)) : field(onDay(v, 'Departure'), 'departure', clockFor(v), 'time', clockFor(v) ? 'data-now' : ''), timeWrong(x)),
    section('Visit documentation', item('file', 'ADAPT visit note', st.signed ? `Signed ${d.hm(st.signed)}` : st.again ? 'Changed after you signed. Sign it again' : stop.length ? countOf(stop.length, 'step') + ' before you can sign' : 'Ready to sign', to('SIGN', x), st.signed ? 'mint' : 'amber'), chartStep(x, st, r), aide(v) ? '' : item('users', 'Handoff', handed(v)[0], to('CL12', x))),
    section(d.any(d.work(v.id)) ? openedCount(n) : 'Start documentation', n.sections.length && d.any(d.work(v.id)) ? parts(x, n, true) : item('note', 'Start ADAPT note', 'Add visit details', to('CL08', x), 'cyan')),
    muted('Recording departure saves the visit time. Review and sign the note separately.'))
}, (x) => d.leftAt(x.v) ? 'Visit summary' : 'Record departure', async (x) => {
  if (d.leftAt(x.v)) return show(to('DONE', x)); if (!d.arrived(x.v)) return show(to('ARRIVAL', x)); const a = d.arrived(x.v), z = onPage('departure', val('departure', clockFor(x.v))); if (!z) return toast('Enter the time you left.'); const t = d.at(x.v, z, a); if (t <= a) return sheet('One of these times is wrong', lead(`Departure must follow the arrival time. This visit says you got there at ${d.hm(a)}, and you picked ${d.hm(t)} for when you left.`), canFix(x.v) ? btn('Change the arrival time', () => changeTime(x, 'arrived'), 'primary') : '', btn('Pick another time', closeSheet, 'plain')); const go = async () => { d.work(x.v.id).left = t; await d.post('leave', x.v.id, {}, t); empty(x.v.id, 'departure'); show(to('DONE', x)) }
  if (t > d.now().slice(0, 16) + ':59') return ask('That time hasn\'t come yet', `It's ${d.hm(d.now())} now. With a real patient you'd record it when you leave. This one is made up, so you can go on.`, 'Go on, it\'s practice', go)
  return oddStay(a, t) ? ask('Is that right?', `${oddStay(a, t)} Check AM and PM on both.`, 'Yes, that\'s right', go) : go()
})
export const stop_ = (s) => /[.!?]["”]?$/.test(s) ? s : s + '.'
const writtenOf = (n) => { const stop = stop_; return n.sections.map((s) => { const l = n.lines.filter((y) => y.section === s.section).map((y) => stop(y.text)); if (s.answer) l.push(stop((s.no_need ? 'No skilled need today: ' : 'Not done: ') + s.answer)); return [s.section, l.join(' ')] }).filter((y) => y[1]) }
export const written = (x) => writtenOf(d.note(x.v.id))
const bare = (l) => (l || '').trim().replace(/[.!?]+$/, '').toLowerCase(), lines_ = (t) => t.split(/(?<=[.!?]["”)]?)(?<!\b(?:Dr|Mr|Mrs|Ms|St|Jr|Sr|pt|vs|e\.g|i\.e|a\.m|p\.m)\.)\s+|\n/i).map((l) => l.trim()).filter(Boolean)
/** The words and numbers of each short sentence, for asking whether two notes say the same thing. How it's punctuated, spaced or capitalized doesn't count, and every number does. A whole sentence has to be there: "No chest pain" doesn't say "chest pain". */
const pieces = (t) => String(t || '').split(/(?<=[.!?]["”)]?)\s+|\n/).map((y) => (y.toLowerCase().replace(/[’‘]/g, '\'').match(/\d+(?:[.,:/]\d+)*[%+]?|[\p{L}\p{M}']+|[<>≤≥~]|(?<![\p{L}\p{N}])-(?=\d)/gu) || []).join(' ')).filter(Boolean), holds = (N, t) => pieces(t).every((y) => N.has(y))
/** One part of a correction: the words, and why something in it wasn't done. A nurse writes "Not done:" in her own sentences too, so it's only the reason where the note she corrected gave one, or where that's all the part says.
 * no: the reasons in the note she corrected. own: that note's own lines. */
function apart(t, section, no, own) {
  const M = [...t.matchAll(/(?:^|\s)(Not done|No skilled need today): /g)].map((m) => { const at = m.index, rest = t.slice(at + m[0].length), key = m[1] === 'Not done' ? section : 'need', was = no[key]?.trim().replace(/[.!?]+$/, ''); return { at, rest, key, same: !!was && rest.toLowerCase().startsWith(was.toLowerCase()) && /^\s*([.!?]|\n|$)/.test(rest.slice(was.length)) ? was : '', hers: holds(own, lines_(t.slice(at))[0]) } })
  const m = M.filter((y) => y.same).at(-1) || M.filter((y) => !y.hers && (no[y.key] || !y.at)).at(-1); if (!m) return { said: t }
  const why = m.same || m.rest.split('\n')[0].trim(); return { key: m.key, why, said: [t.slice(0, m.at), m.rest.trimStart().slice(why.length).replace(/^[.!?]+/, '')].join('\n') }
}
/** What a correction says that this note doesn't, and what it took out that this note still says. She decides about both before she signs over it.
 * why: the same about reasons something wasn't done. {key, section, why: what the correction says, now: what this note says, said: this note says it was done}. */
export function against(x) {
  const c = d.corrected(x.v); if (!c) return null; const L = d.note(x.v.id).lines, no = d.work(x.v.id).say.not_done || {}, first = d.lastSigned(x.v), old = first?.decided?.not_done || {}, was = first ? d.noteOf(x.v, first).lines : []
  const key = (l) => `${[].concat(l.n)[0]}:${l.from}`, had = new Map(was.map((l) => [key(l), l])), own = (l) => l.own || l.text, ways = (l) => { const m = had.get(key(l)); return [...new Set([l.text, own(l), ...(m && own(m) === own(l) ? [m.text] : [])])] }          // a line can read two ways: her own words, and the shorter ones a drafter made of them. Either one is that line
  const bag = (A) => new Set(A.flatMap(pieces)), here = bag(L.flatMap(ways)), signed = bag(was.flatMap((l) => [l.text, own(l)])), P = Object.entries(d.partsOf(c.text, written(x)[0]?.[0])).map(([section, t]) => ({ section, key: section, t, ...apart(t, section, old, signed) })), says = bag(P.flatMap((y) => [y.t, y.said]))
  return { why: [...P.filter((y) => y.why && bare(no[y.key]) !== bare(y.why)).map(({ key: k, section, why }) => ({ key: k, section, why, now: no[k], said: k !== 'need' && !no[k] && L.some((l) => l.section === section) })), ...Object.keys(no).filter((k) => old[k] === no[k] && !P.some((y) => y.key === k && y.why)).map((k) => ({ key: k, section: k === 'need' ? 'interventions' : k, now: no[k] }))],
    missing: P.flatMap((y) => lines_(y.said)).filter((l) => !holds(here, l)), still: L.filter((l) => l.n && ways(l).some((y) => holds(signed, y)) && !ways(l).some((y) => holds(says, y))) }          // only what the signed note said can be taken out of it
}
export const leaveOut = (x, l) => { const e = d.work(x.v.id).entries.find((y) => y.n === [].concat(l.n)[0]); return e && still(x.v.id, e.uid, async (n) => { await d.decide(x.v.id, 'placed', `${n}:${l.from}`, 'out'); state.read = null }) }          // her own tap isn't something that changed behind her
/** The correction's reason, or none. */
export const sayWhy = async (x, y) => { await d.decide(x.v.id, 'not_done', y.key, y.why); state.read = null; refresh() }
export const whyNot = (y) => y.why ? y.said ? 'The correction says this wasn\'t done, and this note says it was' : y.now ? 'The correction gives another reason' : 'The correction says this wasn\'t done' : 'The correction took this reason out, and this note still gives it'
export const putBack = (x, L, key = 'note') => { const { box } = d.work(x.v.id); box[key] = [box[key]?.trim(), L.join(' ')].filter(Boolean).join('\n'); d.typed() }
/** The parts that don't read the way they did when she opened this page. Another device's lines can come in while she's reading, and she signs only what she's read. */
export function changedSince(x) {
  const now = Object.fromEntries(written(x)); if (state.read?.id !== x.v.id) { state.read = { id: x.v.id, says: now }; return [] }
  const was = state.read.says; return [...new Set([...Object.keys(was), ...Object.keys(now)])].filter((s) => was[s] !== now[s])
}
add('SIGN', 'Read it, then sign', (x) => {
  const st = d.standing(x.v), stop = blockers(x, true), m = d.person(), c = d.corrected(x.v), A = st.signed ? null : against(x), fresh_ = st.signed ? [] : changedSince(x)
  return stack(fresh_.length ? hint('The note changed while this page was open', `Read ${fresh_.length === 1 ? 'the part' : 'the parts'} marked “Changed” before you sign.`, 'amber', btn('I\'ve read it', () => { state.read = null; refresh() })) : '', !st.signed && c ? hint(`You corrected this note ${d.age(c.at)}`, `Because: ${stop_(c.why)} What you sign now takes the place of that correction, so this note has to say what's true now.`, 'amber', A.missing.length ? col(caption('The correction says this, and this note doesn\'t'), A.missing.map((l) => lead(l)), btn('Put it in the note\'s box', () => { putBack(x, A.missing); show(to('CL08', x)) })) : '', A.still.map((l) => col(caption('The correction took this out, and this note still says it'), lead(l.text), btn('Leave it out of the note', () => leaveOut(x, l)))), A.why.map((y) => col(caption(`${NAMES()[y.section]}: ${low(whyNot(y))}`), y.why ? lead(y.why) : '', y.now ? muted(y.why ? `This note says: ${y.now}` : y.now) : '', y.said ? btn(`Look at ${low(NAMES()[y.section])}`, `SECT/${x.v.id}/${y.section}`) : btn(y.why ? 'Use that reason' : 'Take that reason out', () => sayWhy(x, y)))), !A.missing.length && !A.still.length && !A.why.length ? muted('Everything in the correction is in this note.') : '') : st.signed ? mended(x) : '', st.signed ? hint(`Signed ${d.age(st.signed)}`, `${m.name}, ${m.role}. Any change after this makes a new version, and it needs a new signature.`, 'mint') : '', notTaken(x, 'sign', 'version'),
    reviewSections(x, fresh_), !st.signed && stop.length ? section('Before you can sign', stop.map(([t, go, next]) => item('alert', t, next || 'Open', go, 'amber'))) : '', muted('This is how it reads when signed. Check the details against your original entries.'), btn('Review what you entered', () => everything(x)))
}, (x) => d.standing(x.v).signed ? d.it.pack.route === 'side by side' ? 'Review EHR placement' : 'Check chart delivery' : blockers(x).length ? 'Review remaining steps' : 'Sign this note', (x) => {
  if (d.standing(x.v).signed) return show(to('PLACE', x)); const s = blockers(x); if (s.length) { D.querySelector('.content .section .item')?.focus(); return toast('Select a step under “Before you can sign” to finish it.') } const m = d.person()
  if (changedSince(x).length) { refresh(); return toast('The note changed while this page was open. Read what\'s marked, then sign.') }
  ask('Sign this version', `Sign the ${d.day(x.v.date)} visit note for ${d.name(x.v.patient)} as ${m.name}, ${LONG[m.role] || m.role}. This signs only the version you reviewed.`, 'Sign', async () => { if (changedSince(x).length || blockers(x).length) { refresh(); return toast('Something changed just now, so it isn\'t signed. Read it again.') } const u = await d.sign(x.v.id); show(d.leftAt(x.v) ? to('DONE', x) : to('REVIEW', x)); tell(u, 'Signed.', store.safe ? 'Signed on this device. The office checks it when there\'s signal.' : ONLY) })
})
add('DONE', 'Visit summary', (x) => {
  const { v } = x, end = d.leftAt(v) || over(v) && v.end, st = d.standing(v), r = receipt(st), gone = d.missed(v) || end, open_ = !st.signed || st.state !== 'arrived' || !gone
  return stack(notTaken(x), card(...(gone ? [tick(d.missed(v) ? 'Visit not made' : 'Departure recorded'), end ? lg(`${d.hm(d.arrived(v) || v.start)} to ${d.hm(end)}`) : ''] : [b('No departure yet'), d.arrived(v) ? lg(`Arrived ${d.hm(d.arrived(v))}`) : '', btn('Record it', to('REVIEW', x))]), muted(`${d.name(v.patient)} · ${v.name}`), d.spent(v) >= 60 ? row('Your charting took', `${Math.round(d.spent(v) / 60)} minutes`) : ''), open_ ? hint('Your work is still open', !st.signed ? 'The note isn\'t signed yet.' : st.state !== 'arrived' ? 'The note is signed. It isn\'t finished until the chart has it.' : 'The chart has the note. The time you left isn\'t recorded.') : hint('This visit is finished', 'Signed, and the chart has it.', 'mint'),
    section('Next steps', item('file', 'Review note', st.signed ? `Signed ${d.hm(st.signed)}` : 'Not signed', to('SIGN', x), st.signed ? 'mint' : 'cyan'), aide(v) ? '' : item('users', 'Handoff', handed(v)[0], to('CL12', x)), chartStep(x, st, r)))
}, 'Back to my day', 'FD01')
/** What's in the chart now, part by part, beside what the note says. {k: the part, words: what the note says now, on: when those words were placed, old: what the chart says and the note doesn't, gone: the note doesn't have this part any more}.
 * The office keeps the words she placed. A tick that's still on its way from here counts too. */
export function places(x) {
  const { v } = x, now_ = Object.fromEntries(reads(x)), h = d.lastSigned(v), p = h?.proof_of_arrival || {}, sq = (t) => String(t || '').split(/\s+/).filter(Boolean).join(' '), office = () => v.corrected ? d.partsOf(v.corrected.text, written(x)[0]?.[0]) : Object.fromEntries(writtenOf(d.noteOf(v, h)))
  const in_ = p.there ? { ...p.there } : Object.keys(p.placed || {}).length ? (() => { const o = office(); return Object.fromEntries(Object.entries(p.placed).filter(([k]) => o[k]).map(([k, at]) => [k, { at, words: o[k] }])) })() : {}          // ticked before FAITH kept the words: they were what the office's note says
  for (const r of d.it.out) if (r.kind === 'placed' && r.visit === v.id && !r.why) { const { section: k, out, words } = r.body; if (out) delete in_[k]; else in_[k] = { at: r.at, words: words ?? now_[k] ?? '' } }
  const of = { version: d.standing(v).version, over: d.corrected(v)?.doc || null }          // which paper these words are from, for as long as they're on the page
  return [...Object.entries(now_).map(([k, w]) => { const y = in_[k], ok = y && sq(y.words) === sq(w); return { k, of, words: w, on: ok ? y.at : null, old: y && !ok ? y.words : null } }), ...Object.keys(in_).filter((k) => !(k in now_)).map((k) => ({ k, of, old: in_[k].words, gone: true }))]
}
/** She put these words in the chart, or took a part out of it. The words go with the tick, so nobody has to work out later which ones they were. */
export const ticked = (x, y) => d.post('placed', x.v.id, { ...y.of, section: y.k, ...(y.gone ? { out: true } : { words: y.words }) })
add('PLACE', 'Chart transfer', (x) => {
  const st = d.standing(x.v), [t, s, c] = receipt(st), side = d.it.pack.route === 'side by side'; if (!st.signed) return hint('Sign the note first', '', 'cyan')
  if (!side) return stack(hint(t, s, c === 'cyan' ? 'cyan' : c), st.state === 'stuck' ? btn('Send it again', async () => { await d.post('again', x.v.id, { version: st.version }); d.later(0); toast('Trying again.') }, 'primary') : '')
  const c_ = d.corrected(x.v), first = Object.fromEntries(written(x)), P = places(x), out = P.filter((y) => y.gone), notYet = () => btn('Once the office has your correction', () => toast('It goes as soon as there\'s signal. Then confirm each updated section.'))
  const confirmed = P.filter((y) => y.on).length, complete = st.state === 'arrived' && confirmed === P.length
  const progress = P.length ? `${confirmed} of ${P.length} sections confirmed. ` : ''
  const how = complete ? 'Every part is placed.' : st.fixing ? 'Wait for your correction to sync, then update the affected sections.' : 'Copy each section into the matching patient and visit. Check it there before you confirm.'
  return stack(notTaken(x, 'placed'), hint(t, `${progress}${how} Sign in the agency chart too unless your agency accepts the FAITH signature.`, c), mended(x),
    P.filter((y) => !y.gone).map((y) => card(between(b(NAMES()[y.k]), y.on ? tag('In the chart', 'mint') : tag('To place', 'amber')), copyText(y.k, y.words), y.old ? hint('The chart still says', `${stop_(y.old)} Take that out, and put this in.`) : !y.on && c_ && first[y.k] && first[y.k] !== y.words ? muted(`Before you corrected it, this said: ${first[y.k]} If that's in the chart, take it out.`) : '', div('grid2', [copySection(x, y.k, y.words), y.on ? btn(`Placed ${d.hm(y.on)}`, () => toast('Placement already confirmed.')) : c_?.waiting ? notYet() : btn('It\'s in the chart', () => ticked(x, y).then(refresh), 'primary')]))),
    out.map((y) => card(between(b(NAMES()[y.k]), tag('Take it out', 'amber')), hint('The chart still says', y.old), muted('Your note doesn\'t say this any more, so it can\'t stay in the chart.'), c_?.waiting ? notYet() : btn('It\'s out of the chart', () => ticked(x, y).then(refresh), 'primary'))))
}, 'Back to my day', 'FD01')
export async function copy(s, onFailure = () => toast('Press and hold the words to copy them.')) {
  try {
    await navigator.clipboard.writeText(s)
    toast('Copied')
    return true
  } catch {
    // Older browsers may only allow copying a selection. Keep the review in view.
    const a = D.createElement('textarea'), focus = D.activeElement
    a.readOnly = true
    a.value = s
    a.style.cssText = 'position:fixed;top:0;left:0;opacity:0;pointer-events:none'
    let ok = false
    try {
      D.body.append(a)
      a.select()
      ok = D.execCommand('copy')
    } catch {} finally {
      a.remove()
      focus?.focus({ preventScroll: true })
    }
    if (ok) toast('Copied')
    else onFailure()
    return ok
  }
}

// ---- The signal, and two of something
export const SAYS = { arrive: 'Arrival', entry: 'Something you entered', version: 'A version of the note', sign: 'Your signature', leave: 'Departure', scores: 'Function scores', settle: 'The comparison', report: 'A change for the nurse', missed: 'A visit not made', placed: 'A part placed in the chart', again: 'Sending to the chart again', pick: 'The version you picked', ask: 'A question', got: 'An answer', amend: 'A correction', looked: 'What you found', medicine: 'A medicine', start: 'Something to follow' }
export const link = () => d.it.full ? ['No room', 'red'] : d.it.lost && d.it.out.length ? ['Keep open', 'red'] : d.it.link === 'offline' || d.it.paused ? ['Offline', 'amber'] : d.it.link === 'trouble' ? ['Not sent', 'amber'] : d.it.link === 'out' ? ['Sign in', 'amber'] : d.it.link === 'someone' ? ['Paused', 'amber'] : d.visits().some(d.twoOf) || d.it.out.some((r) => r.why) ? ['Review', 'amber'] : d.it.out.length ? ['Sending', 'mint'] : ['Online', 'mint']
// Where each box is, so words left in one can be found again.
const BOX = [[/^(note|narrative|say)$/, 'Visit note', 'CL08'], [/^(sys|dia|pulse|spo|temp|rr|pain|weight)$/, 'Vital signs', 'VITALS'], [/^(observed|report|walk|aid|help|tug|steps|upper|lower|bath|toilet|swallow|named)$/, 'Assessment', 'ASSESS'], [/^noticed$/, 'Something changed', 'REPORT'], [/^(what|maraWords)$/, 'Something refused', 'MARA'], [/^(answer|skip|reason):/, 'An answer', 'SECT'], [/^detail:/, 'A section entry', 'SECT'], [/^(more|revision):/, 'A note correction'], [/^hand:/, 'A handoff'], [/^sigW/, 'The signature', 'SIGNED'], [/^(s|cmp):/, 'Function scores', 'SCORES'], [/^miss/, 'Visit not made', 'MISSED'], [/^why(:|$)/, 'Today\'s tasks', 'TASKS'], [/^timewhy(:left)?$/, 'Why a time changed', 'REVIEW'], [/^looked:/, 'What you found', 'PREP'], [/^offerWords:/, 'Words to scheduling', 'OFFER'],
  [/^(amend|because):/, 'A correction', 'CL10'], [/^found:|^ask:About a medicine/, 'About a medicine', 'CL07'], [/^ask:About a result/, 'About a result', 'CL11'], [/^ask:Handoff/, 'Care handoff', 'CL12'], [/^ask:About the care plan/, 'About the care plan', 'CL04'], [/^ask:About the assessment/, 'About the assessment', 'CL05'], [/^ask:Before/, 'Before this care ends', 'CL13'], [/^ask:About the visit freq/, 'About the visit frequency', 'CL15'], [/^(msg|back|will):/, 'A reply', 'THREAD'], [/^should:/, 'A correction', 'CONFLICT']]
/** What was typed and never saved, on any visit or chart here: whose, on what page, and the words. */
const OWN = ['SECT', 'THREAD', 'CONFLICT', 'CL10', 'OFFER', 'TASKS', 'PREP']          // one page, and a box on it for each thing
export function leftovers() {
  const P = d.it.pack, asks = (id, k, sub) => /^detail:/.test(k) ? d.note(id).sections.find((s) => s.section === sub) : d.note(id).questions.find((q) => /^skip:/.test(k) ? sub === 'need' ? q.kind === 'need' : q.section === sub && ['empty', 'rule'].includes(q.kind) : boxOf(q) === k)
  /** Is that page still there, with this box on it? One that isn't can only be read, copied and thrown away. */
  const here = (page, id, sub, k) => { const v = d.visit(id); return ['OFFER', 'THREAD', 'CONFLICT'].includes(page) ? P.inbox.some((i) => i.id === sub) : page === 'SECT' ? !!v && !!asks(id, k, sub) : page === 'PREP' ? raised(v || {}).some((r) => r.concern === sub && !r.answer && !r.told) : page === 'TASKS' ? !!v?.tasks?.tasks.includes(sub) : page === 'SCORES' && /^cmp:/.test(k) ? (d.work(id).compared || v?.comparison || []).some((c) => c.item === sub) && !(d.work(id).settled || v?.scores?.settled || {})[sub] : page === 'CL10' ? (d.chart(id.slice(6))?.documents || []).some((y) => y.key === sub) : true }
  return Object.entries(d.it.works).flatMap(([id, w]) => {
    const v = d.visit(id), s = v ? boxes(id) : {}, by = new Map(), pid = /^chart:/.test(id) && id.slice(6), offer = /^offer:/.test(id), off = new Set(w.say?.struck || [])
    for (const [k, y] of d.left(w)) {
      const said = String(y).trim(); if (said === String(s[k] ?? '').trim() || w.entries.some((e) => !off.has(e.n) && e.text.trim() === said)) continue          // the page opened with these words in the box, and nobody changed them
      const [, name, page] = BOX.find(([r]) => r.test(k)) || [0, 'Something typed'], sub = k.split(':').slice(1).join(':'), g = name + (OWN.includes(page) ? '|' + sub : ''); if (!by.has(g)) by.set(g, { name, page, k, sub, words: [], keys: [] }); by.get(g).words.push(said); by.get(g).keys.push(k)
    }
    return [...by.values()].map(({ name, page, k, sub, words, keys }) => {
      const there = page && (pid ? P.patients.some((p) => p.id === pid) : offer || v?.may_open) && here(page, id, sub, k), today_ = page === 'CL12' && d.visits().find((y) => y.patient === pid && d.arrived(y) && y.may_open)
      return { id, name, who: v ? P.patients.find((p) => p.id === v.patient)?.name || w.about?.who || 'A patient' : pid && P.patients.find((p) => p.id === pid)?.name || (offer ? 'A visit you were offered' : w.about?.who || 'A visit that isn\'t here any more'), on: v?.date || w.about?.date, words: name === 'Function scores' && /^s:/.test(k) ? `${words.length} of 10 scored` : words.join(' '), keys, go: there ? page === 'SECT' ? `SECT/${id}/${asks(id, k, sub).section}` : page === 'THREAD' || page === 'CONFLICT' || page === 'OFFER' ? `${page}/${sub}` : page === 'CL10' ? `CL10/${pid}/${sub}` : today_ ? to('CL12', today_.id) : `${page}/${pid || id}` : null }
    })
  })
}
const openLeft = (l) => l.go || (() => sheet(l.name, lead(`“${l.words}”`), muted('The page this was typed on isn\'t here any more. Copy anything you still need.'), btn('Copy', () => copy(l.words), 'primary'), d.visit(l.id)?.may_open && l.name !== 'Function scores' ? btn('Put it in the note\'s box', () => { const { box } = d.work(l.id), w = l.words; empty(l.id, ...l.keys); box.note = [box.note?.trim(), w].filter(Boolean).join(' '); d.typed(); show(to('CL08', l.id)) }) : '', btn('Throw it away', () => ask('Throw these words away?', 'Nobody can get them back.', 'Throw them away', () => { empty(l.id, ...l.keys); refresh() }), 'plain')))
const leftRow = (l) => item('edit', `${l.who}${l.on ? ` · ${d.day(l.on)}` : ''}`, `${l.name}: ${/^\d+ of/.test(l.words) ? l.words : `“${cut(l.words, 90)}”`}`, openLeft(l), 'amber')
/** One thing the office said no to: why, the words, and every way on from there. */
export const refusal = (r) => { const said = r.body?.text || r.body?.words, back = said && boxFor(r), other = r.kind === 'scores' && d.visit(r.visit)?.scores?.ten_items, scale = other && d.visit(r.visit).scale, means = (y) => typeof y === 'number' ? String(y) : scale.other[y], v_ = d.visit(r.visit), sig = r.kind === 'sign' && v_?.may_open && (d.twoOf(v_) ? ['Pick one of the two', 'RECONNECT'] : ['Read it and sign it', 'SIGN']), apart = other ? Object.entries(r.body.items).filter(([k, y]) => String(other[k]) !== String(y)) : []; return sheet(SAYS[r.kind] || 'Something you entered', lead(r.why), said ? card(muted(d.hm(r.at)), lead(said)) : '', apart.length ? card(muted('Where the two are different'), apart.map(([k, y]) => row(scale.items[k], `${means(y)} here · ${means(other[k])} at the office`))) : '', muted('It stays on this device until you say what to do with it.'), apart.length ? btn('Use the ones on this device', async () => { await d.post('settle', r.visit, { items: Object.fromEntries(apart.map(([k, y]) => [k, { did: 'changed', score: y, why: 'Scored on another device at the same visit' }])) }); await d.letGo(r); d.later(0); refresh(); toast('These take the place of the others. Both stay in the record.') }, 'primary') : sig ? btn(sig[0], to(sig[1], r.visit), 'primary') : btn('Send it again', () => d.resend(r.uid), 'primary'), r.kind === 'entry' && d.visit(r.visit)?.may_open ? btn('Put it back in the note\'s box', async () => { await d.letGo(r, true); show(to('CL08', r.visit)); toast('Change it if you need to, then save it.') }) : back ? btn('Put it back in its box', async () => { const { box } = d.work(back.id); for (const [k, y] of Object.entries(back.box)) box[k] = [box[k]?.trim?.(), y].filter(Boolean).filter((z, i, a) => a.indexOf(z) === i).join('\n'); await d.letGo(r); d.typed(); show(back.go); toast('Change it if you need to, then send it.') }) : '', said ? btn('Copy the words', () => copy(said)) : '', btn(apart.length ? 'Keep the ones at the office' : 'Throw it away', () => ask(apart.length ? 'Keep the ones at the office?' : 'Throw it away?', apart.length ? 'The ones on this device go, and nobody can get them back.' : 'It never reached the office, and nobody can get it back.', apart.length ? 'Keep those' : 'Throw it away', async () => { await d.letGo(r); refresh() }), 'plain')) }
/** Where the words of a refused row came from: whose drawer, which boxes, and the page they're on. */
function boxFor(r) {
  const c = 'chart:' + r.visit, b_ = r.body, page = (k) => BOX.find(([y]) => y.test(k))?.[2]
  if (r.kind === 'amend') return { id: c, box: { ['amend:' + b_.document]: b_.text, ['because:' + b_.document]: b_.why }, go: `CL10/${r.visit}/${b_.document}` }
  if (r.kind === 'ask' && page('ask:' + b_.kind)) return { id: c, box: { ['ask:' + b_.kind]: b_.words }, go: `${page('ask:' + b_.kind)}/${b_.visit && d.visit(b_.visit) ? b_.visit : r.visit}` }
  if (r.kind === 'got' && d.it.pack.inbox.some((i) => i.id === b_.message)) return { id: c, box: { [`${{ back: 'back', will: 'will' }[b_.did] || 'msg'}:${b_.message}`]: b_.words }, go: 'THREAD/' + b_.message }
  if (d.visit(r.visit)?.may_open && r.kind === 'report') return { id: r.visit, box: { noticed: b_.text }, go: to('REPORT', r.visit) }
  if (d.visit(r.visit)?.may_open && r.kind === 'looked') return { id: r.visit, box: { ['looked:' + b_.concern]: b_.text }, go: to('PREP', r.visit) }
}
// Refusals need review. They are no longer in the queue that sends on its own.
export function syncQueue() {
  const bad = d.it.out.filter((r) => r.why), go = d.it.out.filter((r) => !r.why), soon = d.unsaid(true).length
  return { bad, go, soon, waiting: go.length + soon }
}
export function syncSummary() {
  const { waiting, bad } = syncQueue()
  return [waiting && `${waiting} waiting`, bad.length && `${bad.length} refused`].filter(Boolean).join(' · ') || 'Nothing waiting'
}
const draftOpen = () => { const v = current(), send = (d.it.out.some((r) => !r.why) || d.unsaid(true).length) && !d.it.paused && d.it.link !== 'offline'; return !send && v && d.arrived(v) && v.may_open ? v : null }
add('SYNC', 'Sync status', (x) => {
  const [s, c] = link(), { bad, go, soon, waiting } = syncQueue(), two = d.visits().filter(d.twoOf), L = leftovers(), n = {}; for (const r of go) n[r.kind] = (n[r.kind] || 0) + 1
  return stack(card(between(b('Device connection'), tag(s, c)), row('External chart', { 'side by side': 'You copy each part in', 'approved connection': 'FAITH sends it', 'files after the sync': 'FAITH reads its files' }[d.it.pack.route]), row('Last heard from the office', d.it.got ? d.Age(d.it.pack.now) : 'Never'), row('Waiting on this device', waiting ? `${waiting} to send` : 'Nothing'), bad.length ? row('Refused by office', color(`${bad.length} to review`, 'red')) : '', two.length ? row('Visits with two versions', color(two.length, 'amber')) : '', btn(d.it.paused ? 'Go back online' : 'Work with no signal', async () => { await d.pause(!d.it.paused); refresh() })),
    d.it.why ? hint(d.it.link === 'out' ? 'You\'re signed out' : 'Not sent', d.it.why, 'amber', d.it.link === 'out' ? btn('Sign in again', () => { location.href = '/sign-in' }, 'primary') : '') : d.it.full ? hint('This device is out of room', 'It can\'t write anything down until there\'s some space. What was saved before is still here, and it still goes to the office.', 'red') : !store.safe && d.it.out.length ? hint('Keep this page open', 'What you\'ve entered is on this page and nowhere else. It goes when there\'s signal.', 'red') : s === 'Offline' ? hint('Working offline', 'Everything you enter is kept on this device, locked with your code, and goes when there\'s signal. What others changed since then isn\'t here.') : go.length || bad.length ? '' : soon ? hint('Your last changes are still here', 'They go by themselves about a minute after your last tap, or right now if you send them.', 'cyan') : L.length ? hint('Everything you saved is at the office', 'What you typed and didn\'t save is below.') : hint('Nothing is waiting', 'The office has everything you\'ve entered.', 'mint'),
    L.length ? section('Typed, and never saved', L.map(leftRow)) : '',
    go.length ? section('Waiting to go', Object.entries(n).map(([k, y]) => row(SAYS[k], y > 1 ? String(y) : '1'))) : '',
    bad.length ? section('The office said no to these', bad.map((r) => item('alert', SAYS[r.kind], r.why, () => refusal(r), 'red'))) : '', bad.length > 1 ? btn('Send them all again', () => d.resend()) : '',
    state.older ? hint('Older work is on this device', `${state.older.had ? `${state.older.had} ${state.older.had === 1 ? 'thing in it' : 'things in it'} never reached the office. ` : ''}It's locked with the code you had before you picked this one.`, 'amber', btn('Open it with the old code', openOld)) : '',
    section('If a visit was charted twice', two.length ? two.map((v) => item('refresh', 'Compare two versions', `${d.name(v.patient)} · ${d.day(v.date)}`, to('RECONNECT', v.id), 'red')) : told('refresh', 'Nothing to compare', 'Every note has one version')), state.room?.low ? hint('This device is nearly full', 'Free some space. Nothing that hasn\'t been sent gets deleted.', 'red') : '')
}, () => draftOpen() ? 'Open visit draft' : 'Send now', async () => { const go = draftOpen(); if (go) return show(to('CL08', go.id)); if (d.it.paused || !navigator.onLine) return toast('There\'s no signal. It goes by itself when there is.'); await d.sync(true); refresh(); toast(d.it.out.some((r) => !r.why) || d.unsaid(true).length ? 'Still waiting.' : d.it.out.length ? 'The office said no to something. It\'s listed here.' : 'Up to date.') })
/** She said she didn't know the old code, picked a new one, and it's come back to her since. */
const openOld = () => sheet('The code you had before', h('<label>Your old code<input data-key="oldCode" type="password" inputmode="numeric" autocomplete="off" maxlength="12" class="code" value=""></label>'), btn('Open it', async () => {
  const code = D.querySelector('[data-key="oldCode"]')?.value || state.oldCode || ''; delete state.oldCode; const p = d.person(), had = await store.readOlder(p, code); if (had === false) return toast('That code didn\'t match. Nothing was changed.'); if (!had) { delete state.older; return refresh() }
  if (!had.pack && had.rows.length) return toast('It doesn\'t say which agency it was written for, so it stays where it is.')
  if (had.pack && (had.pack.agency !== d.it.pack.agency || had.pack.me?.id !== p.id || had.pack.me.name !== p.name)) return toast(`That was written for ${had.pack.agency}. It stays where it is, and none of it goes here.`)
  await d.bringIn(had); await store.dropOlder(p); delete state.older; refresh(); toast('It\'s here with the rest now, and it goes as soon as there\'s signal.') }, 'primary'))
const nameOf = (x, y, H) => y.id === d.work(x.v.id).base ? 'This device' : y.from_device?.device === store.deviceId() ? 'Your older work on this device' : H.length > 2 ? `Other device ${H.filter((z) => z.id !== d.work(x.v.id).base).indexOf(y) + 1}` : 'Another device'
const heads = ({ v }) => { const b = d.work(v.id).base; return v.versions.filter((y) => v.heads.includes(y.id)).sort((p, q) => (q.id === b) - (p.id === b)) }
add('RECONNECT', 'Reconcile draft', (x) => {
  const { v } = x; if (!d.twoOf(v)) return hint('There\'s one version of this note', 'Nothing to pick.', 'mint')
  const E = new Map(v.entries.map((e) => [e.uid, e])), H = heads(x), mine_ = d.work(v.id), words_ = (y) => y.id === mine_.base ? mine_.entries.filter((e) => !(mine_.say.struck || []).includes(e.n)).map((e) => e.text) : y.entries.filter((e) => !(y.decided?.struck || []).includes(e.n)).map((e) => E.get(e.uid)?.text).filter(Boolean), all = H.map(words_)
  return stack(hint(H.some((y) => y.id !== mine_.base && y.from_device?.device === store.deviceId()) ? 'This visit was charted twice' : 'This visit was charted on two devices', 'Both are kept. Pick the one that\'s right, and the other stays readable.'), H.map((y, i) => card(between(tag(nameOf(x, y, H), i ? 'violet' : 'cyan'), val('keep') === y.id ? tag('Picked', 'mint') : y.signed_by ? tag('Signed', 'mint') : ''), muted(`${d.day(y.from_device?.at)}, ${d.hm(y.from_device?.at)}`), all[i].map((w) => all.some((o, j) => j !== i && !o.includes(w)) ? h(`<p class="lead"><mark>${lead(w).s.replace(/<\/?p[^>]*>/g, '')}</mark></p>`) : lead(w)))), choice('Which one is right?', 'keep', H.map((y) => [y.id, nameOf(x, y, H)])), muted('What\'s marked is only in that version. Only you can pick.'))
}, (x) => { if (!d.twoOf(x.v)) return 'Back to the visit'; const k = heads(x).find((y) => y.id === val('keep')); return k ? `Use the one from ${nameOf(x, k, heads(x)).toLowerCase()}` : 'Pick a version first' }, async (x) => { const k = val('keep'); if (!d.twoOf(x.v)) return show(to('VISIT', x)); if (!k) return toast('Pick one first.'); try { await d.pick(x.v.id, k) } catch (e) { if (!e.says) throw e; refresh(); return toast(e.says) } empty(x.v.id, 'keep'); show(to('CL08', x)); toast('Done. The other version stays in the record.') })
