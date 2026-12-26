// A visit at a desk. The entries, versions, rules and sorting are the phone's own (static/field), so both make the same note.
// Nothing is kept in this browser. Each change goes to the office as it's made, and the page won't let go of one that hasn't arrived.
import * as store from '../field/store.js'
import * as d from '../field/data.js'
import { $, h, t, esc, tap, val, set, from, onChange, handlers, state, toast, closeSheet, cut } from '../field/kit.js'
import { look } from '../field/mic.js'
export { d, h, t, esc, tap, val, set, state, toast, closeSheet, cut }

const el = $('work'), VID = el.dataset.visit, URLS = JSON.parse(el.dataset.urls), ICONS = JSON.parse($('icons').textContent)
let page = el.dataset.screen, screens = {}, kit = {}, ready = false, busy = ''
export const icon = (n, size = 20) => h((ICONS[n] || ICONS.file).replace(/width="\d+" height="\d+"/, `width="${size}" height="${size}"`))
export const v = () => d.visit(VID), pid = () => v().patient, chart = () => d.chart(pid()) || {}, all = (s) => chart()[s] || [], work = () => d.work(VID), note = () => d.note(VID), url = (s) => URLS[s], x = () => ({ v: v(), pid: pid(), c: chart(), p: d.patient(pid()) })
export const at = (clock) => `${v().date}T${clock}:00`, clock = () => d.now().slice(11, 16)

/** The dialog, in this edition's own frame. */
export function modal(title, ...body) { $('sheet').innerHTML = t(kit.modal(title, body)); if (!$('sheet').open) $('sheet').showModal(); ($('sheet').querySelector('[autofocus],textarea,input:not([type=radio]),select') || $('sheet').querySelector('button'))?.focus() }
export const ask = (title, says, label, f) => modal(title, h(`<p>${t(says)}</p>`), kit.pair(kit.btn('Cancel', closeSheet), kit.btn(label, f, 'primary')))

const wait = (ms) => new Promise((r) => setTimeout(r, ms))
/** To the office now, and back with how it stands. */
export async function send() { for (let i = 0; i < 100 && d.it.busy; i++) await wait(60); await d.sync(true); for (let i = 0; i < 100 && d.it.busy; i++) await wait(60); return !d.it.out.length }
let later
/** Sends what a press didn't: which parts were read. A moment after, so opening five parts is one trip. */
export const soon = () => { clearTimeout(later); later = setTimeout(() => { if (d.unsaid(true).length) send() }, 300) }
/** One press: do it, send it, show it. says: what to tell them once the office has it. */
export async function act(f, says, then) {
  if (busy) return; busy = 'Saving…'; el.setAttribute('aria-busy', 'true')
  try { const no = await f(); if (no) return fail(no.key, no.says); const ok = await send(), bad = d.it.out.find((r) => r.why); busy = ''; if (then && ok) then(); else refresh(); toast(bad ? bad.why : ok ? says : 'Not sent yet. Keep this page open. It goes when the connection is back.') } finally { busy = ''; el.removeAttribute('aria-busy') }
}
export function fail(key, says) { const i = key && el.querySelector(`[data-key="${key}"]`), e = el.querySelector('[data-error]'); if (i) { i.setAttribute('aria-invalid', 'true'); i.focus() } if (e) e.textContent = says; toast(says) }

const KEPT = new Set(['departure', 'arrivalTime', 'spoke', 'open', 'at', 'fix'])
export const typed = () => Object.entries(work().box).some(([k, y]) => !KEPT.has(k) && typeof y === 'string' && y.trim() && !k.startsWith('ask:'))
export const clear = (...keys) => { for (const k of keys) delete work().box[k] }
export function go(s, more) {
  if (more) Object.assign(work().box, more)
  if (screens[s]) { page = s; history.pushState({ s }, '', URLS[s]); refresh(); scrollTo(0, 0); return }
  if (!URLS[s]) return toast('That page isn\'t open to you.')
  if (typed()) return modal('Something isn\'t saved', h('<p>What you typed here hasn\'t been saved. Leaving this page drops it.</p>'), kit.pair(kit.btn('Stay here', closeSheet, 'primary'), kit.btn('Leave without saving', () => { work().box = {}; go(s) })))
  if (!d.unsaid(true).length && !d.it.out.length) return void (location.href = URLS[s]); return send().then((ok) => ok ? void (location.href = URLS[s]) : toast('Not sent yet. Keep this page open. It goes when the connection is back.'))
}
export function refresh() {
  handlers.length = 0; if (!ready) return; from(work().box); const s = screens[page]; document.title = `${s.title(x())} · FAITH`; el.dataset.screen = page
  el.innerHTML = t(v().heads.length > 1 && s.edits !== false ? kit.frame(page, two()) : s.draw(x()))
  for (const a of document.querySelectorAll('.stage,.workArea')) if (a.dataset.page) a.dataset.page = page
}
/** Two devices, two versions. Only the clinician who made the visit picks. */
function two() {
  const E = new Map(v().entries.map((e) => [e.uid, e])), H = v().versions.filter((y) => v().heads.includes(y.id)), said = H.map((y) => y.entries.filter((e) => !(y.decided?.struck || []).includes(e.n)).map((e) => E.get(e.uid)?.text).filter(Boolean))
  return kit.group(kit.note('This visit was charted in two places', 'Both are kept. Pick the one that\'s right, and the other stays readable. What\'s marked is only in that version.', 'warn'), ...H.map((y, i) => kit.panel(`${y.from_device?.device === store.deviceId() ? 'This computer' : 'Another device'}, ${d.day(y.from_device?.at)}, ${d.hm(y.from_device?.at)}`, kit.chip(`${said[i].length} entries`), kit.group(...said[i].map((w) => h(`<p>${said.some((o, j) => j !== i && !o.includes(w)) ? `<mark>${esc(w)}</mark>` : esc(w)}</p>`))), kit.btn('Use this version', () => act(async () => { await d.post('pick', VID, { version: y.id }); const w = work(); w.entries = []; w.say = {}; w.base = null; w.made = ''; w.form = {} }, 'Done. The other version stays in the record.'), 'primary'))))
}

const CLASS = { ok: 'mint', no: 'warn' }
export async function start(made, how) {
  screens = made; kit = how; store.memoryOnly(); d.from('/field/api/pack?visit=' + encodeURIComponent(VID))
  const stop = (title, says) => { el.innerHTML = t(kit.note(title, says, 'warn')) }
  try { const me = await d.whoami(); await d.wake(me); await d.pull() } catch (e) { return stop('This visit can\'t open', e.says || 'The office didn\'t answer. Try the page again.') }
  if (!v()) return stop('This visit isn\'t yours', 'Only the clinician who makes a visit charts it. The patient\'s chart is still open to you.')
  await look(); ready = true; onChange((k) => { const s = screens[page]; s.typed?.(k) }); d.onData(() => { if (!busy && !$('sheet').open && !document.activeElement?.matches?.('#work input,#work textarea')) refresh() }); refresh()
  addEventListener('popstate', (e) => { const s = e.state?.s || Object.keys(screens).find((k) => location.pathname === new URL(URLS[k], location).pathname); if (screens[s]) { page = s; refresh() } })
  addEventListener('beforeunload', (e) => { if (d.it.out.length || d.unsaid(true).length || typed()) e.preventDefault() })
  setInterval(() => { if (page !== 'EV01') d.spend(VID, 5) }, 5e3)
  addEventListener('online', () => send().then(refresh)); setInterval(() => { if (d.it.out.some((r) => !r.why) && !d.it.busy) send().then(() => { if (!d.it.out.length) toast('The office has everything now.') }) }, 10e3)
}
