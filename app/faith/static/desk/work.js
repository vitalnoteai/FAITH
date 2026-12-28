// A visit at a desk. The entries, versions, rules and sorting are the phone's own (static/field), so both make the same note.
// Nothing is kept in this browser. Each change goes to the office as it's made, and the page won't let go of one that hasn't arrived.
import * as store from '../field/store.js'
import * as d from '../field/data.js'
import { $, h, t, esc, tap, val, set, from, onChange, fresh, state, toast, closeSheet, cut } from '../field/kit.js'
import { clockFor, copy, keepTime, SAYS, signedStop } from '../field/visit.js'
import { look } from '../field/mic.js'
export { d, h, t, esc, tap, val, set, state, toast, closeSheet, cut }

const el = $('work'), VID = el.dataset.visit, URLS = JSON.parse(el.dataset.urls), ICONS = JSON.parse($('icons').textContent)
let page = el.dataset.screen, screens = {}, kit = {}, ready = false, busy = ''
export const icon = (n, size = 20) => h((ICONS[n] || ICONS.file).replace(/width="\d+" height="\d+"/, `width="${size}" height="${size}"`))
export const v = () => d.visit(VID), pid = () => v().patient, chart = () => d.chart(pid()) || {}, all = (s) => chart()[s] || [], work = () => d.work(VID), note = () => d.note(VID), url = (s) => URLS[s], x = () => ({ v: v(), pid: pid(), c: chart(), p: d.patient(pid()) })
export const at = (clock, after) => d.at(v(), clock, after), clock = () => clockFor(v())          // empty when it's being written up on another day

/** The dialog, in this edition's own frame. */
export function modal(title, ...body) { $('sheet').innerHTML = t(kit.modal(title, body)); if (!$('sheet').open) $('sheet').showModal(); ($('sheet').querySelector('[autofocus],textarea,input:not([type=radio]),select') || $('sheet').querySelector('button'))?.focus() }
export const ask = (title, says, label, f) => modal(title, h(`<p>${t(says)}</p>`), kit.pair(kit.btn('Cancel', closeSheet), kit.btn(label, f, 'primary')))

const wait = (ms) => new Promise((r) => setTimeout(r, ms))
const waiting = () => d.it.out.filter((r) => !r.why), refused = () => d.it.out.filter((r) => r.why)
/** To the office now, and back with whether anything's still on its way. */
export async function send() { for (let i = 0; i < 100 && d.it.busy; i++) await wait(60); await d.sync(true); for (let i = 0; i < 100 && d.it.busy; i++) await wait(60); return !waiting().length }
let later, next = false, since = false
/** Sends what a press didn't: which parts were read. A moment after, so opening five parts is one trip. */
export const soon = () => { clearTimeout(later); later = setTimeout(() => { if (d.unsaid(true).length) send() }, 300) }
/** One press: do it, send it, show it. says: what to tell them once the office has it. */
export async function act(f, says, then, again) {
  if (busy) { if (busy === says || next) return toast('Still saving the last one. Press that again in a moment.'); next = true; while (busy) await wait(60); next = false }          // something else that was pressed waits its turn. It isn't dropped
  const had = new Set(refused().map((r) => r.uid)); had.delete(again); busy = says || 'Saving…'; el.setAttribute('aria-busy', 'true')
  try { await news(); const no = await f(); if (no) return fail(no.key, no.says); const ok = await send(), bad = refused().find((r) => !had.has(r.uid) && (r.kind !== 'version' || !refused().some((y) => y.kind === 'entry'))); busy = ''; if (then && ok && !bad) then(); else refresh(); toast(bad ? `The office said no. ${bad.why}` : ok ? says : d.it.why || 'Not sent yet. Keep this page open. It goes when the connection is back.') } catch (e) { if (!e.signed) throw e; refresh(); signedStop(v(), () => { location.href = url('CL10') }, () => act(f, says, then, again), since) } finally { busy = ''; el.removeAttribute('aria-busy') }
}
/** What the phone or another page did comes in before this page says anything on top of it. */
async function news() { if (waiting().length || d.it.busy) return; const had = d.standing(v()); await d.pull().catch((e) => { if (e.taken) throw e }); const st = d.standing(v()); since = !!st.signed && !had.signed && !had.again }
export function fail(key, says) { const i = key && el.querySelector(`[data-key="${key}"]`), e = el.querySelector('[data-error]'); if (i) { i.setAttribute('aria-invalid', 'true'); i.focus() } if (e) e.textContent = says; toast(says) }

const KEPT = new Set(['departure', 'arrivalTime', 'measured', 'spoke', 'open', 'at', 'fix', 'sig', 'hand:due', 'hand:to'])
export const typed = () => Object.entries(work().box).some(([k, y]) => !KEPT.has(k) && (typeof y === 'number' || typeof y === 'string' && y.trim()) && !k.startsWith('ask:'))
export const clear = (...keys) => { for (const k of keys) delete work().box[k] }
/** A signed note she opened to change stays open on the next page too. Nothing's kept in this browser, so the address says it. */
const address = (s) => URLS[s] + (work().box.open && d.standing(v()).signed ? '#open' : '')
export function go(s, more) {
  if (more) Object.assign(work().box, more)
  delete state.read; if (screens[s]) { page = s; history.pushState({ s }, '', address(s)); refresh(); scrollTo(0, 0); return }
  if (!URLS[s]) return toast('That page isn\'t open to you.')
  if (typed()) return modal('Something isn\'t saved', h('<p>What you typed here hasn\'t been saved. Leaving this page drops it.</p>'), kit.pair(kit.btn('Stay here', closeSheet, 'primary'), kit.btn('Leave without saving', () => { work().box = {}; go(s) })))
  if (refused().length) return modal('The office said no to something', ...refused().map((r) => h(`<p>${esc(says(r))}</p>`)), kit.pair(kit.btn('Stay here', closeSheet, 'primary'), kit.btn('Leave without it', async () => { for (const r of refused()) await d.letGo(r); go(s) })))
  if (!d.unsaid(true).length && !waiting().length) return void (location.href = address(s)); return send().then((ok) => !ok ? toast(d.it.why || 'Not sent yet. Keep this page open. It goes when the connection is back.') : refused().length ? go(s) : void (location.href = address(s)))
}
const says = (r) => { const w = r.body?.text || r.body?.words; return `${SAYS[r.kind] || 'Something you entered'}${w ? `: “${cut(w, 240)}”` : '.'} ${r.why}` }
/** What the office said no to, on top of whatever page is open. It's nowhere but here, so it stays until somebody says what to do with it. */
const refusals = () => { const L = refused().filter((r) => !['version', 'sign'].includes(r.kind)); return (L.length ? L : refused().slice(0, 1)).map((r) => { const w = r.body?.text || r.body?.words; return h(`<div data-refused>${t(kit.group(kit.note('The office said no to this', says(r), 'warn'), kit.pair(kit.btn('Send it again', () => act(() => d.resend(r.uid), 'The office has it now.', null, r.uid)), w ? kit.btn('Copy the words', () => copy(w)) : '', kit.btn('Throw it away', () => ask('Throw it away?', 'It never reached the office, and nobody can get it back.', 'Throw it away', () => act(() => d.letGo(r), 'It\'s gone. The note is the way the office has it.'))))))}</div>`) }) }
export function refresh() {
  fresh(); if (!ready) return; from(work().box); if (location.hash === '#open' && !work().box.open) history.replaceState(history.state, '', location.pathname + location.search); const s = screens[page]; document.title = `${s.title(x())} · FAITH`; el.dataset.screen = page
  el.innerHTML = t(refusals()) + t(v().heads.length > 1 && s.edits !== false ? kit.frame(page, two()) : s.draw(x()))
  for (const a of document.querySelectorAll('.stage,.workArea')) if (a.dataset.page) a.dataset.page = page
}
/** Two devices, two versions. Only the clinician who made the visit picks. */
function two() {
  const E = new Map(v().entries.map((e) => [e.uid, e])), H = v().versions.filter((y) => v().heads.includes(y.id)), said = H.map((y) => y.entries.filter((e) => !(y.decided?.struck || []).includes(e.n)).map((e) => E.get(e.uid)?.text).filter(Boolean))
  return kit.group(kit.note('This visit was charted in two places', 'Both are kept. Pick the one that\'s right, and the other stays readable. What\'s marked is only in that version.', 'warn'), ...H.map((y, i) => kit.panel(`${y.from_device?.device === store.deviceId() ? 'This computer' : 'Another device'}, ${d.day(y.from_device?.at)}, ${d.hm(y.from_device?.at)}`, [kit.chip(`${said[i].length} ${said[i].length === 1 ? 'entry' : 'entries'}`), ' ', y.signed_by ? kit.chip(`Signed ${d.hm(y.signed_at)}`, 'mint') : ''], kit.group(...said[i].map((w) => h(`<p>${said.some((o, j) => j !== i && !o.includes(w)) ? `<mark>${esc(w)}</mark>` : esc(w)}</p>`))), kit.btn('Use this version', () => act(async () => { try { await d.pick(VID, y.id) } catch (e) { if (!e.says) throw e; return { says: e.says } } }, 'Done. The other version stays in the record.'), 'primary'))))
}

const CLASS = { ok: 'mint', no: 'warn' }
export async function start(made, how) {
  screens = made; kit = how; store.memoryOnly(); d.from('/field/api/pack?visit=' + encodeURIComponent(VID))
  const stop = (title, says) => { el.innerHTML = t(kit.note(title, says, 'warn')) }
  try { const me = await d.whoami(); await d.wake(me); await d.pull(); if (location.hash === '#open' && v() && d.standing(v()).signed) work().box.open = true } catch (e) { return stop('This visit can\'t open', e.says || 'The office didn\'t answer. Try the page again.') }
  if (!v()) return stop('This visit isn\'t yours', 'Only the clinician who makes a visit charts it. The patient\'s chart is still open to you.')
  await look(); ready = true; onChange((k) => { const s = screens[page]; s.typed?.(k) }); d.onData(() => { if (!busy && !$('sheet').open && !document.activeElement?.matches?.('#work input,#work textarea')) refresh() }); refresh()
  addEventListener('popstate', (e) => { const s = e.state?.s || Object.keys(screens).find((k) => location.pathname === new URL(URLS[k], location).pathname); if (screens[s]) { page = s; delete state.read; refresh() } })
  addEventListener('beforeunload', (e) => { if (d.it.out.length || d.unsaid(true).length || typed()) e.preventDefault() })
  setInterval(() => { if (page !== 'EV01') d.spend(VID, 5); keepTime() }, 5e3)
  const look_ = () => { if (!document.hidden && !busy) news().then(() => { if (!busy && !$('sheet').open && !document.activeElement?.matches?.('#work input,#work textarea')) refresh() }).catch(() => {}) }; addEventListener('focus', look_); document.addEventListener('visibilitychange', look_)          // back from the phone, or from another tab
  addEventListener('online', () => send().then(refresh)); setInterval(() => { if (waiting().length && !d.it.busy) send().then((ok) => { if (ok && !refused().length) toast('The office has everything now.') }) }, 10e3)
}
