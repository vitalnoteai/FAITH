// The day on this device: what came from the office, what the clinician has entered, and what's still to be sent.
// An entry is written down before anything reads it, and never changes. A note is a version: the entries in order, and what the clinician placed, picked, answered and opened.
import * as store from './store.js'
import { load, draft, split } from './adapt.js'

export const it = { pack: null, works: {}, out: [], link: 'starting', why: '', paused: false, busy: false, tried: '', got: 0, large: false, desk: false }
const HOLD = 72 * 3600e3          // how long charts stay on a device that hasn't heard from the office. What hasn't been sent stays until it is
let bump = () => {}, soon, writes = Promise.resolve()
export const onData = (f) => { bump = f }

// ---- Time. The agency's own clock, carried on from when the office last answered
const iso = (ms) => new Date(ms).toISOString().slice(0, 19)
export const now = () => iso(Date.now() + (it.pack?.offset || 0)), today = () => now().slice(0, 10)
const utc = (s) => new Date(String(s).slice(0, 10) + 'T00:00:00Z'), say = (d, o) => d.toLocaleDateString('en-US', { timeZone: 'UTC', ...o })
export const day = (s) => s ? say(utc(s), { month: 'short', day: 'numeric' }) : '', long = (s) => say(utc(s), { weekday: 'short', month: 'long', day: 'numeric' }), weekday = (s) => say(utc(s), { weekday: 'short' }) + ' ' + +String(s).slice(8, 10)
export const days = (a, z) => Math.round((utc(z) - utc(a)) / 864e5), plus = (s, n) => iso(+utc(s) + n * 864e5).slice(0, 10)
export const hm = (s) => { const m = /T(\d\d):(\d\d)/.exec(s || ''); return m ? `${+m[1] % 12 || 12}:${m[2]} ${+m[1] < 12 ? 'AM' : 'PM'}` : '' }
export const Age = (s) => { const a = age(s); return a && a[0].toUpperCase() + a.slice(1) }
export const age = (s) => { if (!s) return ''; const n = days(s, today()); return n === 0 ? (hm(s) ? `today, ${hm(s)}` : 'today') : n === 1 ? 'yesterday' : n < 0 ? day(s) : n < 14 ? `${n} days ago` : day(s) }
export const at = (visit, clock) => `${visit.date > today() ? visit.date : today()}T${clock}:00`

// ---- Looking things up
export const visits = () => it.pack?.visits || [], visit = (id) => visits().find((v) => v.id === id)
export const patient = (id) => it.pack?.patients.find((p) => p.id === id) || { id, name: 'A patient' }, name = (id) => patient(id).name
export const chart = (id) => it.pack?.charts[id]
export const person = () => it.pack?.me
export const work = (id) => it.works[id] ||= { visit: id, entries: [], say: {}, base: null, made: '', form: {}, box: {} }
export const waitingFor = (id) => it.out.filter((r) => r.visit === id)
export const arrived = (v) => it.works[v.id]?.arrived || v.arrived, leftAt = (v) => it.works[v.id]?.left || v.left_at, missed = (v) => it.works[v.id]?.missed || v.status === 'missed'
export const twoOf = (v) => (v?.heads.length || 0) > 1
const cache = new Map()
export function note(id) {
  const w = it.works[id] || { entries: [], say: {} }, k = JSON.stringify([w.entries.map((e) => [e.n, e.text]), w.say]); let c = cache.get(id)
  if (!c || c.k !== k) cache.set(id, c = { k, note: draft(w.entries, w.say, visit(id).ask) }); const had = w.base && visit(id)?.versions?.find((x) => x.id === w.base)?.lines?.short
  return had && same(w) === w.made ? { ...c.note, lines: c.note.lines.map((l, i) => { const s = had.find((x) => x.line === i); return s ? { ...l, text: s.text } : l }) } : c.note          // what a drafter shortened stays with its version (HH-650)
}
const same = (w) => JSON.stringify([w.entries.map((e) => [e.n, e.uid]), ['placed', 'picked', 'not_done', 'struck'].map((k) => w.say[k] && Object.keys(w.say[k]).length ? w.say[k] : 0), ...(it.desk ? [Object.keys(w.say.opened || {}).sort()] : [])])          // a desk keeps nothing, so which parts were opened has to reach the office too
/** The version in front of the clinician: signed, or changed since. */
export function standing(v) {
  const w = it.works[v.id]; if (w && w.made && same(w) !== w.made && w.entries.length) return { signed: null, again: !!w.signed || !!v.versions.some((x) => x.signed_by) }
  const h = v.versions.find((x) => x.id === (w?.base || v.heads[0])), s = w?.signed && w.signed.version === w.base ? w.signed : null
  return { signed: s?.at || h?.signed_at || null, state: h?.signed_by ? h.chart_state : s ? 'waiting' : null, why: h?.proof_of_arrival?.why, placed: { ...(h?.proof_of_arrival?.placed || {}), ...(w?.placed || {}) }, version: w?.base || v.heads[0] || null, again: false }
}

// ---- Writing it down
const uid = () => `${store.deviceId()}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 9)}`
/** On the device first. The promise is kept once it's really on the disk. */
export function keep(rows = [], more = {}) {
  const works = structuredClone(it.works), r = structuredClone(rows)
  writes = writes.catch(() => {}).then(async () => { await store.write({ works, ...more }, r); it.out = await store.waiting() })
  return writes
}
let typing
export const typed = () => { clearTimeout(typing); typing = setTimeout(() => keep().catch(full), 350) }          // what's still in a box, kept as they type
export const flush = () => { clearTimeout(typing); return keep() }
const full = () => { it.why = 'This device is out of room. Nothing is lost, but free some space before you go on.'; bump() }
export async function post(kind, id, body = {}, when = now()) { const r = { uid: uid(), kind, visit: id, at: when, body }; await keep([r]); later(); return r.uid }
export async function enter(id, text, how = 'type', key = null, box = null) {
  const w = work(id), said = String(text).trim(); if (!said) return null
  const e = { n: Math.max(0, ...w.entries.map((x) => x.n)) + 1, uid: uid(), at: now(), how, text: said }
  if (key) { const old = w.form[key]; if (old) { if (old.text === said) return old.n; strike(w, old.n) } w.form[key] = { n: e.n, text: said }; if (old) carry(w, old, e) }
  w.entries.push(e); w.touched = Date.now(); if (box) delete w.box[box]; await keep([{ uid: e.uid, kind: 'entry', visit: id, at: e.at, body: { text: said, how } }]); later(); return e.n
}
/** The same words again, corrected. What the clinician had placed by hand stays where they put it. */
function carry(w, old, e) {
  const was = w.entries.find((x) => x.n === old.n), now_ = new Map(split(e.text).map(([a, b]) => [e.text.slice(a, b), a])); if (!was || !w.say.placed) return
  for (const [a, b] of split(was.text)) { const at_ = now_.get(was.text.slice(a, b)), s = w.say.placed[`${old.n}:${a}`]; if (s && at_ != null) w.say.placed[`${e.n}:${at_}`] = s }
}
const strike = (w, n) => { w.touched = Date.now(); w.say.struck = [...new Set([...(w.say.struck || []), n])] }
/** Takes an entry out of the note. The entry itself stays, the way a line through a word leaves the word. */
export async function takeOut(id, n, key) { const w = work(id); strike(w, n); if (key) delete w.form[key]; for (const [k, f] of Object.entries(w.form)) if (f.n === n) delete w.form[k]; await keep(); later() }
export async function putBack(id, n) { const w = work(id); w.say.struck = (w.say.struck || []).filter((x) => x !== n); w.touched = Date.now(); await keep(); later() }
export async function decide(id, what, key, v) { const w = work(id), d = { ...(w.say[what] || {}) }; if (v === undefined) delete d[key]; else d[key] = v; w.say[what] = d; w.touched = Date.now(); await keep(); if (what !== 'opened') later() }
export async function opened(id, s) { const w = work(id); w.say.opened = { ...(w.say.opened || {}), [s]: now() }; await keep() }

/** How long the charting takes (HH-649). It counts only while a charting screen is in front and someone has touched it in the last minute. Each version carries what's been spent since the one before. */
let last = Date.now(); if (typeof document !== 'undefined') for (const k of ['pointerdown', 'keydown', 'input']) document.addEventListener(k, () => { last = Date.now() }, true)
export const spend = (id, n) => { if (!document.hidden && Date.now() - last < 60e3 && it.works[id]?.entries && !standing(visit(id)).signed) { const w = work(id); w.secs = (w.secs || 0) + n; w.spent = (w.spent || 0) + n } }
export const spent = (v) => Math.max(it.works[v.id]?.spent || 0, v.versions.reduce((n, x) => n + (x.from_device?.seconds || 0), 0))
const taken = (w) => { const n = w.secs || 0; w.secs = 0; return n }
/** A version of the note, if anything changed since the last one. */
function snap(id, signing = false) {
  const w = work(id), k = same(w); if (!w.entries.length || (k === w.made && !signing)) return null
  const r = { uid: uid(), kind: 'version', visit: id, at: now(), body: { entries: w.entries.map(({ n, uid: u }) => ({ n, uid: u })), changes_from: w.base, decided: { ...structuredClone(w.say), form: Object.fromEntries(Object.entries(w.form).filter(([, f]) => w.entries.some((e) => e.n === f.n)).map(([k, f]) => [k, f.n])) }, seconds: taken(w) } }
  w.base = r.uid; w.made = k; return r
}
export async function sign(id) {
  const w = work(id), v = snap(id, true), when = now(), lines = note(id).lines, s = { uid: uid(), kind: 'sign', visit: id, at: when, body: { version: w.base, checksum: sha(JSON.stringify(lines.map((l) => [l.section, l.text]))), seconds: taken(w) } }
  w.signed = { version: w.base, at: when }; w.placed = {}; delete w.box.open; await keep(v ? [v, s] : [s]); later(0)
}
export function sha(text) {          // SHA-256, so it works where the browser's own doesn't
  const K = [], H = []; for (let n = 2, i = 0; i < 64; n++) { let p = true; for (let f = 2; f * f <= n; f++) if (n % f === 0) { p = false; break } if (p) { if (i < 8) H[i] = (Math.sqrt(n) * 2 ** 32) | 0; K[i++] = (Math.cbrt(n) * 2 ** 32) | 0 } }
  const m = [...new TextEncoder().encode(text)], bits = m.length * 8; m.push(128); while (m.length % 64 !== 56) m.push(0); for (let i = 7; i >= 0; i--) m.push(Math.floor(bits / 2 ** (8 * i)) & 255)
  const r = (x, n) => (x >>> n) | (x << (32 - n))
  for (let o = 0; o < m.length; o += 64) {
    const w = []; for (let i = 0; i < 64; i++) w[i] = i < 16 ? (m[o + 4 * i] << 24) | (m[o + 4 * i + 1] << 16) | (m[o + 4 * i + 2] << 8) | m[o + 4 * i + 3] : (w[i - 16] + (r(w[i - 15], 7) ^ r(w[i - 15], 18) ^ (w[i - 15] >>> 3)) + w[i - 7] + (r(w[i - 2], 17) ^ r(w[i - 2], 19) ^ (w[i - 2] >>> 10))) | 0
    let [a, b, c, d, e, f, g, h] = H; for (let i = 0; i < 64; i++) { const x = (h + (r(e, 6) ^ r(e, 11) ^ r(e, 25)) + ((e & f) ^ (~e & g)) + K[i] + w[i]) | 0, y = ((r(a, 2) ^ r(a, 13) ^ r(a, 22)) + ((a & b) ^ (a & c) ^ (b & c))) | 0; h = g; g = f; f = e; e = (d + x) | 0; d = c; c = b; b = a; a = (x + y) | 0 }
    ;[a, b, c, d, e, f, g, h].forEach((x, i) => { H[i] = (H[i] + x) | 0 })
  }
  return H.map((x) => (x >>> 0).toString(16).padStart(8, '0')).join('')
}

// ---- To the office and back
export const later = (ms = 1200) => { clearTimeout(soon); soon = setTimeout(() => sync(), ms) }
async function call(url, body) {
  const r = await fetch(url, body ? { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Csrf': it.csrf }, body: JSON.stringify(body), redirect: 'manual' } : { redirect: 'manual' })
  if (r.type === 'opaqueredirect' || r.status === 401) throw Object.assign(new Error('Sign in again to send.'), { out: true })
  const j = await r.json().catch(() => ({})); if (!r.ok) throw Object.assign(new Error(j.why || 'The office didn\'t answer.'), { code: r.status, says: j.why }); return j
}
/** One thing that only works with a signal, like a call. It's never kept for later: a call that goes out an hour late isn't the call somebody asked for. */
export async function live(path, body = {}) {
  if (it.paused || !navigator.onLine) throw new Error('There\'s no signal here, so the call can\'t go from FAITH.')
  try { await whoami(); const j = await call(path, body); setTimeout(() => sync(true), 0); return j } catch (e) { throw e.says || e.out ? e : new Error('The office didn\'t answer. Try again when there\'s a signal.') }
}
export const whoami = async () => { const m = await call('/field/api/me'); it.csrf = m.csrf; return m }
/** Notes with changes no version holds yet. A version is made once the clinician has paused for a minute, so a visit leaves a few versions and not one for every tap. Entries themselves go right away. */
export const unsaid = (all = false) => Object.keys(it.works).filter((id) => { const w = it.works[id]; return visit(id) && w.entries.length && same(w) !== w.made && (all || Date.now() - (w.touched || 0) > 60e3) })
export async function sync(force = false) {
  if (it.busy || !store.ready() || !it.me) return; if (it.paused || !navigator.onLine) { link('offline'); return }
  it.busy = true; bump()
  try {
    const m = await whoami(); if (m.id !== it.me.id) { link('someone', `${m.name} is signed in here now. ${it.me.name}'s work stays on this device until they sign in again.`); return }
    const made = unsaid(force).map((id) => snap(id)).filter(Boolean); if (made.length) await keep(made)
    await writes; let moved = false
    for (let again = true; again;) {
      const go = (await store.waiting()).filter((r) => !r.why).slice(0, 200); again = go.length === 200; if (!go.length) break
      const { got } = await call('/field/api/sync', { device: store.deviceId(), batch: go.map(({ uid, kind, visit, at, body }) => ({ uid, kind, visit, at, body })) }), by = new Map(got.map((g) => [g.uid, g])), fine = []
      for (const r of go) { const g = by.get(r.uid); if (!g) continue; if (g.state === 'refused') await store.mark(r, g.why); else { fine.push(r.seq); learned(r, g) } }
      if (fine.length) await store.sent(fine); moved = true; it.out = await store.waiting()
    }
    if (moved || force || !it.pack || Date.now() - it.got > 300e3) await pull()
    it.tried = now(); link('online')
  } catch (e) { it.tried = now(); if (e.out) link('out', e.message); else if (e.says) link('online', e.says); else link('offline') } finally { it.busy = false; bump() }
}
const link = (s, why = '') => { it.link = s; it.why = why; bump() }
function learned(r, g) {
  const w = it.works[r.visit]; if (!w) return
  if (r.kind === 'scores' && g.comparison) w.compared = g.comparison
}
let pack = '/field/api/pack'
export const from = (url) => { pack = url; it.desk = true }          // the desk asks for one visit
const told = new Set()
export async function pull() {
  const p = await call(pack); if (p.words !== it.words?.version) { it.words = await call('/field/words.json'); load(it.words); cache.clear(); await store.write({ words: it.words }) }
  // The made-up agency's clock stands still until somebody moves it. The device's own keeps going from where it was, and never runs backward by itself.
  p.offset = it.pack?.now === p.now ? it.pack.offset : Date.parse(p.now + 'Z') - Date.now(); it.csrf = p.csrf; delete p.csrf; for (const [i, c] of Object.entries(it.more || {})) p.charts[i] ||= c; it.pack = p; it.got = Date.now(); merge(); await keep([], { pack: p, got: it.got })
  const fresh = (p.inbox || []).filter((i) => i.kind === 'message' && !i.here && !told.has(i.id)); for (const i of fresh) { told.add(i.id); await keep([{ uid: uid(), kind: 'got', visit: i.patient, at: now(), body: { message: i.id, did: 'here' } }]) } if (fresh.length) later()          // it reached this device. That's all it proves
}
/** What another device sent comes in only when nothing here is waiting. If both changed, both stay and the clinician picks. */
function merge() {
  for (const v of visits()) {
    const w = it.works[v.id], quiet = !waitingFor(v.id).length && (!w || !w.entries.length || same(w) === w.made); if (!quiet || twoOf(v)) continue
    const h = v.versions.find((x) => x.id === v.heads[0]); if (w?.base && w.base === v.heads[0]) { if (h?.signed_by) w.placed = {}; continue }
    if (!h && !v.entries.length) continue
    const words = new Map(v.entries.map((e) => [e.uid, e])), k = work(v.id); k.entries = h ? h.entries.filter((e) => words.has(e.uid)).map((e) => ({ ...words.get(e.uid), n: e.n })) : v.entries.map((e, i) => ({ ...e, n: i + 1 })); const { form, ...said_ } = structuredClone(h?.decided || {}); k.say = said_; k.base = h?.id || null; k.made = h ? same(k) : ''; k.form = Object.fromEntries(Object.entries(form || {}).flatMap(([y, n]) => { const e = k.entries.find((z) => z.n === n); return e ? [[y, { n, text: e.text }]] : [] })); k.signed = h?.signed_by ? { version: h.id, at: h.signed_at } : null
  }
  for (const [id, w] of Object.entries(it.works)) if (!visit(id) && !waitingFor(id).length && !Object.values(w.box).some(Boolean)) delete it.works[id]          // finished, sent and off the list
}
/** A yes or a no to an offered visit. It needs signal, because the office has to be sure nobody else took it. */
export async function answer(offer, said, words) { if (it.paused || !navigator.onLine) throw new Error('offline'); await whoami(); const { got } = await call('/field/api/sync', { device: store.deviceId(), batch: [{ uid: uid(), kind: 'offer', visit: 'offer', at: now(), body: { offer, said, words } }] }); await pull(); bump(); return got[0] }
/** A chart that isn't one of today's. */
export async function fetchChart(pid) { const j = await call('/field/api/chart/' + encodeURIComponent(pid)); (it.more ||= {})[pid] = j.chart; it.pack.charts[pid] = j.chart; await store.write({ pack: it.pack }); bump() }
export async function resend(all = false) { for (const r of await store.waiting()) if (r.why && (all || all === r.uid)) await store.mark(r, undefined); it.out = await store.waiting(); await sync(true) }
export async function pause(on) { it.paused = on; await store.write({ paused: on }); if (on) link('offline'); else await sync(true) }

/** Off the disk, after the code is in. */
export async function wake(who) {
  it.me = who; it.works = (await store.get('works')) || {}; it.pack = (await store.get('pack')) || null; it.words = (await store.get('words')) || null; it.paused = !!(await store.get('paused')); it.large = !!(await store.get('large')); it.got = (await store.get('got')) || 0; it.out = await store.waiting(); if (it.words) load(it.words)
  if (it.pack && Date.now() - it.got > HOLD) { it.pack.charts = {}; it.pack.patients = it.pack.patients.filter((p) => it.out.some((r) => visit(r.visit)?.patient === p.id)); it.pack.old = true; for (const v of it.pack.visits) { v.brief = null; v.comparison = null } await store.write({ pack: it.pack }) }
}
export const large = async (on) => { it.large = on; await store.write({ large: on }) }
export const asleep = () => { it.pack = null; it.works = {}; it.out = []; it.me = null; it.more = {}; cache.clear(); clearTimeout(soon) }
