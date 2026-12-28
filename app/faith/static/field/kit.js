// The design's own building blocks (docs/design/faith/1.1-clinician/base.js), under their own names. Words from a chart are escaped here, so no screen has to remember to.
import glyph from './glyph.js'
export const D = document, $ = (id) => D.getElementById(id)
export class Html { constructor(s) { this.s = s } toString() { return this.s } }
export const esc = (s) => String(s ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;').replaceAll("'", '&#39;')
export const h = (s) => new Html(s), t = (x) => x instanceof Html ? x.s : Array.isArray(x) ? x.map(t).join('') : x == null || x === false || x === true ? '' : esc(x)
export const cut = (s, n = 90) => { s = String(s ?? ''); return s.length <= n ? s : s.slice(0, s.lastIndexOf(' ', n) > n / 2 ? s.lastIndexOf(' ', n) : n).replace(/[\s.,;:]+$/, '') + '…' }
export const views = {}, handlers = new Map(), state = {}
let count = 0          // every button has its own number, for good. A question that's open while the page behind it is drawn again keeps its buttons
/** Before a page is drawn again: the old page's buttons go, and an open question's stay. */
export const fresh = () => { const sheet = $('sheet'), stay = new Set(sheet?.open ? [...sheet.querySelectorAll('[data-tap]')].map((e) => +e.dataset.tap) : []); for (const k of handlers.keys()) if (!stay.has(k)) handlers.delete(k) }
const put = (go) => { handlers.set(++count, go); return count }
export const add = (id, title, renderer, label = '', go = '') => { views[id] = { id, title, renderer, label, go } }

export const div = (c, s, style = '') => h(`<div class="${c}"${style ? ` style="${style}"` : ''}>${t(s)}</div>`)
export const stack = (...x) => div('stack', x), card = (...x) => div('card', x), flex = (...x) => div('flex', x), between = (a, b) => div('between', [a, b]), col = (...x) => div('col', x), grid = (...x) => div('grid2', x)
export const icon = (n, s = 24) => h(`<svg aria-hidden="true" width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="${glyph[n] || glyph.file}"/></svg>`)
export const b = (s) => h(`<b>${t(s)}</b>`), lead = (s) => h(`<p class="lead">${t(s)}</p>`), muted = (s) => div('muted', s), caption = (s) => div('caption', s), lg = (s) => div('large', s)
export const color = (s, c = 'cyan') => h(`<span class="${c}">${t(s)}</span>`), tag = (s, c = 'cyan') => h(`<span class="tag ${c}">${t(s)}</span>`), tick = (s, c = 'mint') => flex(color(icon('check', 22), c), b(s))
export const initials = (n) => String(n || '').split(/\s+/).filter(Boolean).slice(0, 2).map((x) => x[0]).join('').toUpperCase(), av = (n) => div('avatar', initials(n))
export const tap = (html, go, cl = '', label = '', extra = '') => h(`<button type="button" class="${cl}" data-tap="${put(go)}" ${label ? `aria-label="${esc(label)}"` : ''} ${extra}>${t(html)}</button>`)
export const btn = (label, go, kind = 'secondary', extra = '') => tap(label, go, 'action ' + kind, '', extra)
export const square = (symbol, go, label, caption = label, cls = 'square') => tap([symbol, caption], go, cls, label)
export const row = (l, r) => h(`<div class="row"><span>${t(l)}</span><span${typeof r === 'string' && r.length < 16 ? ' class="keep"' : ''}>${t(r)}</span></div>`)
export const section = (title, ...x) => div('section', [title ? h(`<h3>${t(title)}</h3>`) : '', div('group', x)])
export const item = (n, title, s, go, c = 'cyan') => tap([div('round ' + c, icon(n, 23)), col(b(title), s ? muted(s) : ''), color(icon('chevron', 20), 'chev')], go, 'item')
export const told = (n, title, s, c = 'cyan') => div('item', [div('round ' + c, icon(n, 23)), col(b(title), s ? muted(s) : '')])          // the same row when there's nowhere to go
export const hint = (title, d, c = 'amber', ...more) => div('hint ' + c, [flex(icon(c === 'amber' || c === 'red' ? 'alert' : c === 'mint' ? 'check' : 'file', 21), b(title)), d ? h(`<p>${t(d)}</p>`) : '', more.length ? div('stack compact hintmore', more) : ''])
export const track = (title, s, c = 'cyan') => h(`<div class="track ${c}"><div class="strong">${t(title)}</div>${t(muted(s))}</div>`)
export const event = (when, title, s, c = 'cyan') => h(`<div class="event"><b class="${c}">${t(when)}</b>${t(track(title, s, c))}</div>`)

// What someone is typing is in the drawer: the open visit's own, kept on the device as they go, or this screen's.
let drawer = state
export const from = (o) => { drawer = o || state }, val = (k, v = '') => drawer[k] ?? v, set = (k, v) => { drawer[k] = v; changed(k) }
let changed = () => {}
export const onChange = (f) => { changed = f }
// A number is typed as text with the number keys up. A box that's only for numbers hands back nothing at all when a finger slips, so nobody could say what was wrong with it.
export const field = (l, k, v = '', type = 'text', extra = '') => h(`<label>${t(l)}<input autocomplete="off" data-key="${k}" type="${type === 'number' ? 'text' : type}" ${type === 'number' ? 'inputmode="decimal" maxlength="8"' : ''} value="${esc(val(k, v))}" ${extra}></label>`)
export const area = (l, k, v = '', rows = 3, extra = '') => h(`<label>${t(l)}<textarea autocomplete="off" data-key="${k}" rows="${rows}" ${extra}>${esc(val(k, v))}</textarea></label>`)
/** off: a second tap on the same one takes it back. */
export const choice = (l, k, a, v, then, off) => col(l ? b(l) : '', div('choice', a.map((x) => { const [val_, name] = Array.isArray(x) ? x : [x, x], on = val(k, v) === val_; return tap(name, () => { set(k, on && off ? '' : val_); then ? then(val_) : refresh() }, on ? 'active' : '', '', `aria-pressed="${on}"`) })))

let notice
export function toast(s) { const n = $('toast') || $('snack'); n.textContent = s; clearTimeout(notice); notice = setTimeout(() => { n.textContent = '' }, Math.max(3100, s.length * 55)) }
export const closeSheet = () => { if ($('sheet').open) $('sheet').close() }
export function sheet(title, ...x) { $('sheet').innerHTML = t(stack(between(h(`<h2 id="sheetTitle">${t(title)}</h2>`), square(icon('close'), closeSheet, 'Close')), ...x)); if (!$('sheet').open) $('sheet').showModal() }
export const ask = (title, says, label, f) => sheet(title, lead(says), btn(label, f, 'primary'), btn('Cancel', closeSheet, 'plain'))

let show_ = () => {}, refresh_ = () => {}, failed = (e) => { throw e }
export const wire = (s, r, f = failed) => { show_ = s; refresh_ = r; failed = f }, show = (...x) => show_(...x), refresh = () => refresh_()
/** What a button does. If it can't be done, it's said, and nothing after it happens. */
export async function act(go) { try { return await (typeof go === 'function' ? go() : show(go)) } catch (e) { failed(e, go) } }
const going = new Set()          // a second tap on the same button before the first is done isn't a second time
D.addEventListener('click', (e) => { const el = e.target.closest('[data-tap]'), n = +el?.dataset.tap; if (el && !el.disabled && handlers.has(n) && !going.has(n)) { const go = handlers.get(n); if (el.closest('dialog')) closeSheet(); going.add(n); act(go).finally(() => going.delete(n)) } })
D.addEventListener('input', (e) => { const k = e.target.dataset?.key; if (k) set(k, e.target.value) })
