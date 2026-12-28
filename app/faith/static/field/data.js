// The day on this device: what came from the office, what the clinician has entered, and what's still to be sent.
// An entry is written down before anything reads it, and never changes. A note is a version: the entries in order, and what the clinician placed, picked, answered and opened.
import * as store from './store.js'
import { load, draft, split } from './adapt.js'

export const it = { pack: null, works: {}, out: [], link: 'starting', why: '', paused: false, busy: false, tried: '', got: 0, large: false, desk: false, full: false }
const HOLD = 72 * 3600e3          // how long charts stay on a device that hasn't heard from the office. What hasn't been sent stays until it is
let bump = () => {}, soon, writes = Promise.resolve(), good = {}, round = 0, inHand = null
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
/** A time on the visit's own day, whatever day it's written down on. after: when she got there, so leaving goes by that day, and a visit that runs past midnight ends the next one.
 * Somebody who gets there after midnight is there the day after the visit's date. That's only so while it's still about that time: one written down the next morning is about the visit's own day. */
export const at = (visit, clock, after = '') => {
  if (after) { const day_ = after.slice(0, 10), x = `${day_}T${clock}:00`, y = `${plus(day_, 1)}T${clock}:00`; return x <= after && Date.parse(y + 'Z') - Date.parse(after + 'Z') < 12 * 3600e3 ? y : x }          // AM picked for PM always comes out twelve hours too long, so nothing that long is taken for a night visit
  const next = `${plus(visit.date, 1)}T${clock}:00`; return clock < '06' && Math.abs(Date.parse(now() + 'Z') - Date.parse(next + 'Z')) <= 3 * 3600e3 ? next : `${visit.date}T${clock}:00`
}
/** {part: words}, from a signed note or a correction to one. A line with no part's name in front goes with the part above it. The office cuts it the same way (faith/field.py). */
export function partsOf(text, first = 'narrative') {
  const by = new Map(Object.entries(it.pack.sections).map(([s, n]) => [n, s])), out = {}; let on = first
  for (let l of String(text || '').split('\n')) { const i = l.indexOf(':'), s = i > 0 && by.get(l.slice(0, i)); if (s) { on = s; l = l.slice(i + 1) } if (l.trim()) out[on] = on in out ? `${out[on]}\n${l.trim()}` : l.trim() }
  return out
}

// ---- Looking things up
export const visits = () => it.pack?.visits || [], visit = (id) => visits().find((v) => v.id === id)
export const patient = (id) => it.pack?.patients.find((p) => p.id === id) || { id, name: 'A patient' }, name = (id) => patient(id).name
export const chart = (id) => it.pack?.charts[id]
export const person = () => it.pack?.me
export const work = (id) => it.works[id] ||= blank(id)
export const waitingFor = (id) => it.out.filter((r) => r.visit === id)
export const arrived = (v) => it.works[v.id]?.arrived || v.arrived, leftAt = (v) => it.works[v.id]?.left || v.left_at, missed = (v) => it.works[v.id]?.missed || v.status === 'missed' && !it.works[v.id]?.arrived          // she got in after all, and the office hasn't heard yet
export const twoOf = (v) => (v?.heads.length || 0) > 1
const cache = new Map()
export function note(id) {
  const w = it.works[id] || { entries: [], say: {} }, k = JSON.stringify([w.entries.map((e) => [e.n, e.text]), w.say]), { ask } = visit(id); let c = cache.get(id)
  if (!c || c.k !== k || c.ask !== ask) cache.set(id, c = { k, ask, note: draft(w.entries, w.say, ask) }); const had = short(id, w)
  return had ? { ...c.note, lines: c.note.lines.map((l, i) => { const s = had.find((x) => x.line === i); return s ? { ...l, own: l.text, text: s.text } : l }) } : c.note          // what a drafter shortened stays with its version (HH-650)
}
/** What one version of the note says, from the lines the office has. */
export function noteOf(v, y) { const E = new Map(v.entries.map((e) => [e.uid, e])), n = draft((y?.entries || []).filter((e) => E.has(e.uid)).map((e) => ({ ...E.get(e.uid), n: e.n })), y?.decided || {}, v.ask), had = y?.lines?.short || []; return { ...n, lines: n.lines.map((l, i) => { const s = had.find((z) => z.line === i); return s ? { ...l, own: l.text, text: s.text } : l }) } }
/** What a drafter shortened in the version that's here, when nothing has changed since. */
const short = (id, w) => w.base && same(w) === w.made && (visit(id)?.versions?.find((x) => x.id === w.base)?.lines?.short || w.short?.version === w.base && w.short.lines) || null
/** The correction that stands on a visit's signed note: one that's on its way from here, or the one the office has. A signature that took its place ends it. */
export function corrected(v) {
  const r = it.out.filter((y) => y.kind === 'amend' && !y.why && y.body.document?.startsWith(v.id + '-')).at(-1), c = r ? { doc: `${r.body.document.split('-C')[0]}-C${r.uid.slice(-7)}`, at: r.at, why: r.body.why, text: r.body.text, waiting: true } : v.corrected || null
  return c && it.works[v.id]?.signed?.over === c.doc ? null : c
}
/** Is there anything in this note at all? A reason why something wasn't done is something, even with no other word entered. */
export const any = (w) => !!w && (w.entries.length > 0 || ['placed', 'picked', 'not_done', 'struck'].some((k) => w.say[k] && Object.keys(w.say[k]).length > 0))
/** The lines a version of this note would hold. One the office wouldn't take, and that's been taken out here since, isn't in it. */
const held = (w) => { const no = new Set(refused(w.visit, 'entry').map((r) => r.uid)), off = new Set(w.say.struck || []); return no.size && off.size ? w.entries.filter((e) => !(no.has(e.uid) && off.has(e.n))) : w.entries }
/** What was decided about these lines. What was decided about any other line isn't this version's to say. */
const trim = (E, say) => { const has = new Set(E.map((e) => e.n)), { struck, placed } = say; return { ...say, ...(struck ? { struck: struck.filter((n) => has.has(n)) } : {}), ...(placed ? { placed: Object.fromEntries(Object.entries(placed).filter(([k]) => has.has(+k.split(':')[0]))) } : {}) } }
/** A version in one line of text, to tell whether two are the same. */
const shape = (E, say) => { const s = trim(E, say), list = (x) => x && Object.keys(x).length ? Object.entries(x).sort(([a], [b]) => a < b ? -1 : 1) : 0; return JSON.stringify([E.map((e) => [e.n, e.uid]), ...['placed', 'picked', 'not_done'].map((k) => list(s[k])), s.struck?.length ? s.struck : 0, ...(it.desk ? [list(say.opened)] : [])]) }
const same = (w) => shape(held(w), w.say)          // a desk keeps nothing, so which parts were opened has to reach the office too
/** The way it was said before step 12, for a phone that still has it written down that way. */
const once = (w) => JSON.stringify([w.entries.map((e) => [e.n, e.uid]), ['placed', 'picked', 'not_done', 'struck'].map((k) => w.say[k] && Object.keys(w.say[k]).length ? w.say[k] : 0)])
/** Is there something in this note that no version holds? A note that was emptied changed too. */
const changed = (w) => !!w && w.touched !== 0 && (any(w) || !!w.base) && same(w) !== w.made
/** The newest version somebody signed. */
export const lastSigned = (v) => [...v.versions].reverse().find((y) => y.signed_by)
/** The version in front of the clinician: signed, or changed since. */
export function standing(v) {
  const w = it.works[v.id]; if (w && w.made && (any(w) || w.base) && same(w) !== w.made) return { signed: null, again: !!w.signed || !!v.versions.some((x) => x.signed_by) }
  const h = v.versions.find((x) => x.id === (w?.base || v.heads[0])), inChart = !!h?.signed_by && h.chart_state === 'arrived', fixing = !!h?.signed_by && ['arrived', 'sent'].includes(h.chart_state) && !!corrected(v)?.waiting, s = w?.signed && w.signed.version === w.base && !it.out.some((r) => r.why && r.kind === 'sign' && r.body.version === w.base) ? w.signed : null          // a signature the office refused isn't one
  return { signed: s?.at || h?.signed_at || null, state: h?.signed_by ? fixing ? 'waiting' : h.chart_state : s ? 'waiting' : null, inChart, fixing, why: h?.proof_of_arrival?.why, version: w?.base || v.heads[0] || null, again: false }
}
/** A signed note nobody has opened to change. Once the chart has it, it isn't changed any more. It's corrected. */
export const shut = (v) => { const st = standing(v); return !!st.signed && (st.inChart || !it.works[v.id]?.box.open) }
/** She opened a signed note and went somewhere else without changing it. It's still signed, and the next change asks her again. here: the visit she's still working on. */
export const closeUp = (here) => { for (const [id, w] of Object.entries(it.works)) if (w.box.open && id !== here) { const v = visit(id); if (v && standing(v).signed) delete w.box.open } }

// ---- Writing it down
/** Words the office's database can hold, and that both sides cut in the same places. Half of a picture character, or a mark only a computer uses, comes in with a paste. */
export const clean = (s) => String(s).replace(/[\ud800-\udbff](?![\udc00-\udfff])|(?<![\ud800-\udbff])[\udc00-\udfff]/g, '\ufffd').replace(/\r\n?|[\u0085\u2028\u2029\v\f]/g, '\n').replace(/[\u0000-\u0008\u000e-\u001f\ufeff]/g, '')
const tidy = (x) => typeof x === 'string' ? clean(x) : Array.isArray(x) ? x.map(tidy) : x && typeof x === 'object' ? Object.fromEntries(Object.entries(x).map(([k, v]) => [clean(k), tidy(v)])) : x
/** What somebody typed on a visit's pages and hasn't saved: [[box, words]]. A tap that only picks something, or a time, isn't words. */
const TAPS = new Set(['keep', 'open', 'spoke', 'fix', 'idok', 'ready', 'missWhy', 'saidBy', 'sig', 'decision', 'change', 'decisionTime', 'measured', 'departure', 'arrivalTime', 'due', 'hand:due', 'hand:to', 'fixtime', 'fixtime:left', 'at', 'by', 'cutoff', 'site'])
export const left = (w) => Object.entries(w?.box || {}).filter(([k, v]) => !TAPS.has(k) && !/^(chg|by):|^ask:.*:to$/.test(k) && (typeof v === 'string' ? v.trim() : typeof v === 'number'))
const mine = (w) => left(w).length > 0 || changed(w)          // something of hers here that no version holds
/** Her words that aren't in any row on the way out: what's still in a box, and the reasons in a version the office doesn't have. rows: what's waiting for that visit. */
export const unwent = (w, rows) => [...left(w).map(([, v]) => String(v)), ...(changed(w) || rows.some((r) => r.kind === 'version') ? Object.values(w.say?.not_done || {}) : [])]
const uid = () => `${store.deviceId()}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 9)}`
const blank = (id) => ({ visit: id, entries: [], say: {}, base: null, made: '', form: {}, box: {} })
/** On the device first. The promise is kept once it's really on the disk. When it can't be written, what was changed is taken back, so the screen never shows something as saved that isn't. What's still in a box stays in the box. */
export function keep(rows = [], more = {}) {
  const works = structuredClone(it.works), r = structuredClone(rows), turn = round
  writes = writes.catch(() => {}).then(async () => {
    if (turn !== round) throw unkept()          // it was made on top of something that couldn't be written
    try { const all = [...it.out, ...r]; await store.write({ works, ...more }, r, Object.entries(works).reduce((n, [id, w]) => n + unwent(w, all.filter((x) => x.visit === id)).length, 0)) } catch (e) { if (e.taken || !it.me) throw e; round++; back(); if (!it.full) { it.full = true; bump() } throw unkept() }
    good = works; if (it.full) { it.full = false; bump() } it.out = await store.waiting()
  })
  return writes
}
const unkept = () => Object.assign(new Error('This device is out of room.'), { unkept: true })
/** The way it was when it was last written down. The boxes are the ones on the screen, so they stay the same ones. */
function back() { for (const [id, w] of Object.entries(it.works)) { const { box, ...was } = structuredClone(good[id] || blank(id)); for (const k of Object.keys(w)) if (k !== 'box') delete w[k]; Object.assign(w, was); for (const [k, v] of Object.entries(box)) w.box[k] ??= v } }
let typing, first = 0
/** What's still in a box, kept as they type: at the first pause, and every two seconds for somebody who doesn't pause. */
export const typed = () => { clearTimeout(typing); first ||= Date.now(); typing = setTimeout(() => flush().catch(() => {}), Math.max(0, Math.min(350, first + 2000 - Date.now()))) }
export const flush = () => { clearTimeout(typing); first = 0; return keep() }
/** Words in a box that aren't on the disk. */
const unwritten = () => Object.entries(it.works).flatMap(([id, w]) => Object.entries(w.box).filter(([k, v]) => typeof v === 'string' && v.trim() && good[id]?.box?.[k] !== v).map(([k, v]) => [id, k, v]))
export const loose = () => unwritten().length > 0, unsaved = () => Object.values(it.works).some(mine), inHands = () => !!inHand
if (typeof document !== 'undefined') document.addEventListener('faith:lost', () => { store.onlyHere({ works: it.works, pack: it.pack, words: it.words, got: it.got, paused: it.paused, large: it.large }, it.out); it.lost = true; bump(); sync(true) })
/** Whose visit a page is about, kept with the words. The visit can come off the list before the words are saved, and a line with nobody's name on it helps nobody. */
export const about = (id) => { const v = visit(id), p = v?.patient || id.replace(/^chart:/, ''), n = it.pack?.patients.find((x) => x.id === p)?.name; return n ? { who: n, patient: p, ...(v ? { date: v.date, name: v.name } : {}) } : it.works[id]?.about }
export const row = (kind, id, body = {}, when = now()) => ({ uid: uid(), kind, visit: id, at: when, body })
export async function post(kind, id, body = {}, when = now()) { const r = row(kind, id, body, when); await keep([r]); later(); return r.uid }
/** A signed note doesn't go back to a draft because of a tap on some other page. Nothing changes until she's been asked, and a yes opens it. */
const locked = (id) => { const v = visit(id); if (v && it.works[id] && shut(v)) throw Object.assign(new Error('This note is signed.'), { signed: true, visit: id }) }
export const enter = async (id, text, how = 'type', key = null, box = null, instead = null) => (await enterAll(id, [{ text, how, key, instead }], box ? [box] : []))[0] ?? null
/** Rows, and the boxes their words came from. The boxes are empty once it's kept, and back the way they were when it couldn't be. */
export async function keepFrom(id, rows, boxes) {
  const { box } = work(id), was = boxes.filter((k) => k in box).map((k) => [k, box[k]]); for (const [k] of was) delete box[k]
  try { await keep(rows) } catch (x) { for (const [k, v] of was) box[k] = v; throw x } if (rows.length) later()
}
/** One line or several, in one go. boxes are the ones the words came from: empty once it's kept, and back the way they were when it couldn't be.
 * more: rows that go with it. An entry carries what it takes the place of, so a reading that was corrected can't come back on another device as if it still stood. */
export async function enterAll(id, list, boxes = [], more = []) {
  locked(id)
  const w = work(id), rows = [...more], out = []
  for (const { text, how = 'type', key = null, instead = null, into = null } of list) {
    const said = clean(text).trim(), old = key ? w.form[key] : null, dead = old && (leftOut(w, old.n) || note(id).dropped.some((y) => y.cut && y.n === old.n)); if (!said) { out.push(null); continue } if (old?.text === said && !dead) { out.push(old.n); continue }
    const e = { n: number(w), uid: uid(), at: now(), how, text: said }, off = [old && w.entries.find((x) => x.n === old.n), instead && w.entries.find((x) => x.uid === instead || x.n === instead)].filter(Boolean)
    if (old) strike(w, old.n); if (key) w.form[key] = { n: e.n, text: said }; if (old && !dead) carry(w, old, e); if (instead && off.length > (old ? 1 : 0)) gone(w, off.at(-1).n)          // said again, corrected, in one step
    if (into) w.say.placed = { ...w.say.placed, ...Object.fromEntries(split(said).map(([a]) => [`${e.n}:${a}`, into])) }          // she tapped it on a page that's about one part
    w.entries.push(e); w.touched = Date.now(); out.push(e.n); rows.push({ uid: e.uid, kind: 'entry', visit: id, at: e.at, body: { text: said, how, ...(key ? { key } : {}), ...(off.length ? { instead: off.map((x) => x.uid) } : {}) } })
  }
  if (!rows.length && !boxes.some((k) => k in w.box)) return out; if (w.entries) over(id, w, out)
  await keepFrom(id, rows, boxes); return out
}
/** The next line's number. One that was used is never used again, so what was decided about a line that's gone can't land on a new one. */
const number = (w) => w.top = Math.max(w.top || 0, 0, ...w.entries.map((x) => x.n), ...(w.say.struck || [])) + 1
/** Why something wasn't done is over once it's been done: there are new words in that part, and nothing's left to ask about it. The reason is kept beside it, so one tap says it again. */
function over(id, w, ns) {
  const no = w.say.not_done, ask = visit(id)?.ask; if (!no || !ask) return
  for (const s of Object.keys(no)) { if (s === 'need') continue; const { [s]: why, ...rest } = w.say.not_done, n = draft(w.entries, { ...w.say, not_done: rest }, ask); if (n.lines.some((l) => l.section === s && l.n.some((y) => ns.includes(y))) && !n.questions.some((q) => q.section === s && ['empty', 'rule'].includes(q.kind))) { w.say.not_done = rest; w.over = { ...(w.over || {}), [s]: why } } }
}
/** Nothing of this entry is in the note any more: it's struck out, or every fact in it was left out. */
export const leftOut = (w, n) => (w.say.struck || []).includes(n) || ((e) => !e || split(e.text).every(([a]) => w.say.placed?.[`${n}:${a}`] === 'out'))(w.entries.find((x) => x.n === n))
/** The same words again, corrected. What the clinician had placed by hand stays where they put it. */
function carry(w, old, e) {
  const was = w.entries.find((x) => x.n === old.n), now_ = new Map(split(e.text).map(([a, b]) => [e.text.slice(a, b), a])); if (!was || !w.say.placed) return
  for (const [a, b] of split(was.text)) { const at_ = now_.get(was.text.slice(a, b)), s = w.say.placed[`${old.n}:${a}`]; if (s && at_ != null) w.say.placed[`${e.n}:${at_}`] = s }
}
const strike = (w, n) => { w.touched = Date.now(); w.say.struck = [...new Set([...(w.say.struck || []), n])] }
/** Takes an entry out of the note. The entry itself stays, the way a line through a word leaves the word. */
const gone = (w, n) => { strike(w, n); for (const [k, f] of Object.entries(w.form)) if (f.n === n) delete w.form[k] }
export async function takeOut(id, n, key) { locked(id); const w = work(id); gone(w, n); if (key) delete w.form[key]; await keep(); later() }
export async function putBack(id, n) { locked(id); const w = work(id); w.say.struck = (w.say.struck || []).filter((x) => x !== n); w.touched = Date.now(); await keep(); later() }
/** A line from the version she didn't pick, put in this one. It's the same entry, with a number of its own here. */
export async function bring(id, uid_) { locked(id); const w = work(id), e = visit(id)?.entries.find((x) => x.uid === uid_); if (!e || w.entries.some((x) => x.uid === uid_)) return; const { key, instead, ...line } = e, n = number(w); w.entries.push({ ...line, n }); over(id, w, [n]); w.touched = Date.now(); await keep(); later() }
export async function decide(id, what, key, v) { if (what !== 'opened') locked(id); const w = work(id), d = { ...(w.say[what] || {}) }; if (v === undefined) delete d[key]; else d[key] = typeof v === 'string' ? clean(v) : v; w.say[what] = d; if (what === 'placed' && v) over(id, w, [+key.split(':')[0]]); if (what === 'not_done' && w.over) { const { [key]: was, ...rest } = w.over; w.over = rest } w.touched = Date.now(); await keep(); if (what !== 'opened') later() }
/** Which number is right, or every one that is. The answer is about the entries that were in the question on her page. One that came in since is asked about. */
export async function choose(id, q, v) { locked(id); const w = work(id); w.say.picked = { ...w.say.picked, [q.key]: v, [q.key + ' as of']: q.about }; w.touched = Date.now(); await keep(); later() }
/** She's looking at this part now, so she's seen every line in it. A line from a device whose clock runs ahead is seen too. */
export async function opened(id, s) { const w = work(id); w.say.opened = { ...(w.say.opened || {}), [s]: [now(), ...w.entries.map((e) => String(e.at || '').slice(0, 19))].sort().at(-1) }; if (it.desk) w.touched = Date.now(); await keep() }

/** How long the charting takes (HH-649). It counts only while a charting screen is in front and someone has touched it in the last minute. Each version carries what's been spent since the one before. */
let last = Date.now(); if (typeof document !== 'undefined') for (const k of ['pointerdown', 'keydown', 'input']) document.addEventListener(k, () => { last = Date.now() }, true)
export const spend = (id, n) => { if (!document.hidden && Date.now() - last < 60e3 && it.works[id]?.entries && visit(id) && !standing(visit(id)).signed) { const w = work(id); w.secs = (w.secs || 0) + n; w.spent = (w.spent || 0) + n } }
export const spent = (v) => Math.max(it.works[v.id]?.spent || 0, v.versions.reduce((n, x) => n + (x.from_device?.seconds || 0), 0))
const taken = (w) => { const n = w.secs || 0; w.secs = 0; return n }
const refused = (id, ...kinds) => it.out.filter((r) => r.why && r.visit === id && kinds.includes(r.kind))
/** A version of the note, if anything changed since the last one. */
function snap(id, signing = false) {
  const w = work(id), k = same(w), E = held(w); if (!any(w) && !w.base || (k === w.made && !signing)) return null; stepBack(w)
  const r = { uid: uid(), kind: 'version', visit: id, at: now(), body: { entries: E.map(({ n, uid: u }) => ({ n, uid: u })), changes_from: w.base, decided: { ...structuredClone(trim(E, w.say)), form: Object.fromEntries(Object.entries(w.form).filter(([, f]) => E.some((e) => e.n === f.n)).map(([k, f]) => [k, f.n])) }, seconds: taken(w) } }
  w.base = r.uid; w.made = k; return r
}
export async function sign(id) {
  const old = refused(id, 'version', 'sign'), w = work(id), lines = note(id).lines, had = short(id, w), over_ = corrected(visit(id))?.doc, v = snap(id, true), when = now()          // the lines first: what she signs is what was on the page, and a new version starts out as her own words
  const s = { uid: uid(), kind: 'sign', visit: id, at: when, body: { version: w.base, checksum: sha(JSON.stringify(lines.map((l) => [l.section, l.text]))), seconds: taken(w), ...(over_ ? { over: over_ } : {}) } }; if (had) w.short = { version: w.base, lines: had }
  w.signed = { version: w.base, at: when, ...(over_ ? { over: over_ } : {}) }; delete w.box.open; await keep(v ? [v, s] : [s]); await drop(old); later(0); return s.uid
}
/** Something the office said no to, and the person whose it is has read why. Back in the box to be said another way, or thrown away because they said so. */
const MADE = { arrive: 'arrived', leave: 'left', missed: 'missed', scores: 'scores', settle: 'settled', sign: 'signed' }          // what the visit says because of a row
export async function letGo(r, again) {
  const w = it.works[r.visit], L = standsOn(r); if (w) {
    const e = r.kind === 'entry' && w.entries.find((x) => x.uid === r.uid); let was = null
    if (e) {
      const stood = !(w.say.struck || []).includes(e.n), stays = (n) => { w.say.struck = (w.say.struck || []).filter((y) => y !== n) }; gone(w, e.n); stays(e.n); w.entries = w.entries.filter((x) => x !== e); w.top = Math.max(w.top || 0, e.n); for (const k of Object.keys(w.say.placed || {})) if (k.startsWith(e.n + ':')) delete w.say.placed[k]
      if (stood) for (const u of r.body.instead || []) { const x = w.entries.find((y) => y.uid === u); if (!x) continue; was ||= x; stays(x.n); if (r.body.key) w.form[r.body.key] ??= { n: x.n, text: x.text } }          // what it was meant to take the place of still stands
    }
    if (MADE[r.kind]) delete w[MADE[r.kind]]; if (L.length > 1 || r.kind === 'version') rebase(w, L); if (Array.isArray(w.told)) w.told = w.told.filter((y) => y.uid !== r.uid)
    if (again) { const had = w.box.note?.trim(); w.box.note = [had, r.body.text].filter(Boolean).join(' '); if (was && !had) w.box.fix = was.uid } await keep()
  }
  await drop(L); if (w && changed(w)) later()
}
/** This row, and everything here that stands on it: a version on a line or on another version, and a signature on a version. When it goes, they go. Left behind, they'd name something that's nowhere, and the office would wait for it for good. */
const standsOn = (r) => { const L = [r]; for (let i = 0; i < L.length; i++) for (const x of it.out) if (!L.includes(x) && x.visit === r.visit && rests_(x).includes(L[i].uid)) L.push(x); return L }
const rests_ = (r) => r.kind === 'version' ? [r.body.changes_from, ...r.body.entries.map((e) => e.uid)].filter(Boolean) : r.kind === 'sign' ? [r.body.version] : []
/** The note goes back to the newest version that isn't one of these. What's in it stays, and if that's more than the version says, it's a change again. */
function rebase(w, L) {
  for (let r; r = L.find((x) => x.kind === 'version' && x.uid === w.base);) w.base = r.body.changes_from; if (w.signed && L.some((x) => x.kind === 'version' && x.uid === w.signed.version)) delete w.signed
  const h = w.base && (visit(w.visit)?.versions.find((x) => x.id === w.base) || it.out.find((x) => x.uid === w.base)?.body); w.made = h ? shape(h.entries, h.decided || {}) : ''; w.touched = Date.now()
}
/** These rows are over: a newer version took their place, or somebody said to throw one away. */
export async function drop(rows) { if (!rows.length) return; await store.sent(rows.map((r) => r.seq)); it.out = await store.waiting() }
/** A version the office refused isn't something the next one can be a change from. */
function stepBack(w) { for (let r; r = it.out.find((x) => x.why && x.kind === 'version' && x.uid === w.base);) w.base = r.body.changes_from }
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
const ME = '/field/api/me'
async function call(url, body) {
  const mine = it.me?.copy && url !== ME ? { 'X-Faith-Copy': it.me.copy } : {}          // the office answers only for its own copy, so a page left open from another one can't read or send a thing
  const r = await fetch(url, body ? { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Csrf': it.csrf, ...mine }, body: JSON.stringify(body), redirect: 'manual' } : { headers: mine, redirect: 'manual' })
  if (r.type === 'opaqueredirect' || r.status === 401) throw Object.assign(new Error('Sign in again to send.'), { out: true })
  const j = await r.json().catch(() => null); if (!r.ok) throw Object.assign(new Error(j?.why || 'The office didn\'t answer.'), { code: r.status, says: j?.why })
  if (!j) throw new Error('The answer was cut off.')          // the signal went half way through. That's no answer, and nothing here changes for it
  return j
}
/** One thing that only works with a signal, like a call. It's never kept for later: a call that goes out an hour late isn't the call somebody asked for. */
export async function live(path, body = {}) {
  if (it.paused || !navigator.onLine) throw new Error('There\'s no signal here, so the call can\'t go from FAITH.')
  try { await whoami(); const j = await call(path, body); setTimeout(() => sync(true), 0); return j } catch (e) { throw e.says || e.out ? e : new Error('The office didn\'t answer. Try again when there\'s a signal.') }
}
export const whoami = async () => { const m = await call(ME); it.csrf = m.csrf; return m }
/** Which copies of FAITH on this device were cleared for good? here: the one that's answering. The rest are asked about each time the app starts, so an answer that got lost is asked for again. Only a plain yes from the office counts. No answer, or an odd one, changes nothing here.
 * Gives back the ones that were, whether the device was still set up with one of them, and whether every bit of them is gone. */
export async function forget(here) {
  const out = { gone: [], mine: false, whole: true, unsent: [] }; if (it.desk) return out
  for (const was of new Set([...await store.copies(), it.me?.copy, store.last()?.copy])) if (was && was !== here) {
    try { const r = await fetch('/field/api/copy?was=' + encodeURIComponent(was), { redirect: 'manual' }); if (!r.ok || (await r.json()).cleared !== true) continue } catch { continue }
    out.gone.push(was); out.mine ||= store.last()?.copy === was; const had = store.safe ? await store.unsent(was) : []; if (had.length) { out.unsent.push(...had); continue }          // somebody looks at that first
    if (store.safe && !await store.wipe(was)) out.whole = false
  }
  return out
}
/** The copy this page is working in was cleared. Everything here goes, and the page says so. */
async function ended(here) { const mine = it.me?.copy; if (!mine || mine === here) return false; await writes.catch(() => {}); const f = await forget(here); if (!f.gone.includes(mine)) return false; asleep(); document.dispatchEvent(new CustomEvent('faith:ended', { detail: { copy: mine, unsent: f.unsent } })); return true }
/** Notes with changes no version holds yet. A version is made once the clinician has paused for a minute, so a visit leaves a few versions and not one for every tap. Entries themselves go right away. */
export const unsaid = (all = false) => Object.keys(it.works).filter((id) => { const w = it.works[id]; return changed(w) && (all || Math.abs(Date.now() - (w.touched || 0)) > 60e3) })          // either way, because a clock that was set back would never get there
let running = null, next = null
/** One row, on its way now. Gives back the row when it's still here, with why if the office said no, and nothing when the office has it. */
export async function send(uid) { let r; for (let i = 0; i < 3; i++) { await sync().catch(() => {}); r = it.out.find((y) => y.uid === uid); if (!r || r.why || it.link !== 'online') break } return r }
/** To the office and back. One at a time: asked for again in the middle, it goes once more after. */
export function sync(force = false) {
  if (!running) return running = trip(force).finally(() => { running = null })
  return force ? next ||= running.catch(() => {}).then(() => { next = null; return sync(true) }) : running
}
async function trip(force) {
  if (!store.ready() || !it.me) return; if (it.paused || !navigator.onLine) { link('offline'); return }
  it.busy = true; const went = new Set()
  try {
    bump(); await rests(); const m = await whoami(); if (!it.me) return; if (it.me.copy && m.copy !== it.me.copy) { if (!await ended(m.copy)) link('someone', `${m.agency} answers at this address now, and this was written for another agency. It stays here, and none of it goes to them.`); return }
    if (m.id !== it.me.id) { link('someone', `${m.name} is signed in here now. ${it.me.name}'s work stays on this device until they sign in again.`); return }
    if (it.desk && it.pack && unsaid(true).length && Date.now() - it.got > 3e3) await pull()          // what the phone or another page did comes first
    const ids = unsaid(force), old = ids.flatMap((id) => refused(id, 'version', 'sign')), made = ids.map((id) => snap(id)).filter(Boolean); if (made.length) await keep(made).then(() => drop(old)).catch(ignore)
    await writes.catch(() => {}); let moved = false
    for (let again = true; again;) {
      const go = (await store.waiting()).filter((r) => !r.why && !went.has(r.uid)).slice(0, 200); again = go.length === 200; if (!go.length) break
      let held_ = false, news = false; const { got } = await call('/field/api/sync', { device: store.deviceId(), batch: go.map(({ uid, kind, visit, at, body }) => ({ uid, kind, visit, at, body: tidy(body) })) }), by = new Map(got.map((g) => [g.uid, g])), fine = []
      for (const r of go) { went.add(r.uid); const g = by.get(r.uid); if (!g) continue; if (g.state === 'later') { late.set(r.uid, (late.get(r.uid) || 0) + 1); held_ = true; continue } if (g.state === 'refused') await store.mark(r, g.why); else { fine.push(r.seq); if (learned(r, g)) news = true } }
      if (news) await store.write({ pack: it.pack }).catch(ignore); if (fine.length) await store.sent(fine); moved = true; it.out = await store.waiting(); await rests(); if (held_) break          // what comes after may stand on it, so the rest goes next time, in order
    }
    if (moved || force || !it.pack || Date.now() - it.got > 300e3) await pull(); await orphans()
    it.tried = now(); link('online'); if (it.out.some((r) => !r.why && !went.has(r.uid))) later()          // written down while this was going
  } catch (e) { if (!it.me || e.taken) return; if (e.out && await ended()) return; it.tried = now(); if (e.unkept) link('online'); else if (e.out) link('out', e.message); else if (e.says) link('online', e.says); else if (e.code >= 500) link('trouble', 'The office had a problem on its side. Everything is still on this device, and it goes again by itself.'); else link('offline') } finally { it.busy = false; bump() }
}
/** What stands on something the office refused can't go either: a version on a line, a signature on a version. It says so, and waits beside it. */
async function rests() {
  for (let more = true; more;) {
    more = false; const no = new Set(it.out.filter((r) => r.why).map((r) => r.uid))
    for (const r of it.out) if (!r.why && rests_(r).some((u) => no.has(u))) { try { await store.mark(r, 'It stands on something the office didn\'t take.') } catch (e) { if (e.taken) throw e; return } more = true }          // with no room to say so, the rest still goes, and that makes room
    if (more) it.out = await store.waiting()
  }
}
/** Something the office keeps waiting for, and it's nowhere: not here, and not there. Nothing should leave a visit like that. If it ever is, the line goes again and the note is put together again, and what comes after it isn't held up. */
const late = new Map()
async function orphans() {
  for (const r of [...it.out]) {
    const v = visit(r.visit), w = it.works[r.visit]; if (r.why || !v || !w || (late.get(r.uid) || 0) < 3 || !rests_(r).length) continue
    const have = new Set([...v.versions.map((x) => x.id), ...v.entries.map((x) => x.uid), ...it.out.map((x) => x.uid)]), lost = rests_(r).filter((u) => !have.has(u)); if (!lost.length) continue
    const L = standsOn(r); rebase(w, L); if (w.base && !have.has(w.base)) { w.base = null; w.made = '' }
    await keep(w.entries.filter((e) => !have.has(e.uid)).map((e) => ({ uid: e.uid, kind: 'entry', visit: r.visit, at: e.at, body: { text: e.text, how: e.how || 'type' } }))); await drop(L); later()
  }
}
const link = (s, why = '') => { it.link = s; it.why = why; bump() }
function learned(r, g) {
  const on = g.chart_state && visits().flatMap((v) => v.versions).find((y) => y.id === g.version), fixed = r.kind === 'amend' && g.corrected && visits().find((v) => String(r.body.document).startsWith(v.id + '-'))
  if (on) Object.assign(on, { chart_state: g.chart_state, proof_of_arrival: g.proof_of_arrival }); if (fixed) fixed.corrected = g.corrected; const news = !!on || !!fixed          // what's in the chart now, the way the office worked it out. The day that comes next says it too, and the signal can go before that does
  if (r.kind === 'looked' && g.both) (it.both ||= new Set()).add(r.uid)          // somebody else answered it another way, so it's still open
  const w = it.works[r.visit]; if (!w) return news
  if (r.kind === 'scores' && g.comparison) w.compared = g.comparison
  if (r.kind === 'version' && g.short && w.base === r.uid) w.short = { version: r.uid, lines: g.short }
  if (r.kind === 'report' && g.to && Array.isArray(w.told)) w.told = w.told.map((y) => y.uid === r.uid ? { ...y, to: g.to } : y)          // who really has it, the way the office says
  return news
}
let pack = '/field/api/pack'
export const from = (url) => { pack = url; it.desk = true }          // the desk asks for one visit
const told = new Set(), ignore = (e) => { if (e.taken) throw e }
export async function pull() {
  const p = await call(pack); if (it.me && !it.desk && p.me.id !== it.me.id) throw Object.assign(new Error('Somebody else is signed in here now.'), { someone: true })          // never one person's patients in another's drawer
  if (it.desk && it.pack && !p.visits.length) throw Object.assign(new Error(), { says: 'This visit isn\'t yours any more. It may have been given to somebody else. Copy anything here you still need.' })
  if (p.words !== it.words?.version) { it.words = await call('/field/words.json'); load(it.words); cache.clear(); await store.write({ words: it.words }).catch(ignore) }
  // The made-up agency's clock stands still until somebody moves it. The device's own keeps going from where it was, and never runs backward by itself.
  p.offset = it.pack?.now === p.now ? it.pack.offset : Date.parse(p.now + 'Z') - Date.now(); it.csrf = p.csrf; delete p.csrf; for (const [i, c] of Object.entries(it.more || {})) p.charts[i] ||= c; it.pack = p; it.got = Date.now(); merge(); await keep([], { pack: p, got: it.got }).catch(ignore)          // a day that won't fit is still a day to work from, and the screen says it isn't kept
  if (it.full) return
  const fresh = (p.inbox || []).filter((i) => i.kind === 'message' && !i.here && !told.has(i.id)); for (const i of fresh) { told.add(i.id); await keep([{ uid: uid(), kind: 'got', visit: i.patient, at: now(), body: { message: i.id, did: 'here' } }]) } if (fresh.length) later()          // it reached this device. That's all it proves
}
/** What the office has about a visit counts over what this device remembers saying, once nothing of it is on the way. Two devices can both say when she got there. */
function theirs(v, w) {
  const going = (...k) => it.out.some((r) => r.visit === v.id && !r.why && k.includes(r.kind)); if (v.arrived && !going('arrive')) delete w.arrived; if (v.left_at && !going('leave')) delete w.left
  if (v.scores?.ten_items && !going('scores', 'settle')) { delete w.scores; if (v.comparison) delete w.compared; if (Object.keys(v.scores.settled || {}).length) delete w.settled }
  if (v.scores?.ten_items) for (const k of Object.keys(w.box)) if (/^s:/.test(k)) delete w.box[k]          // she scored it on the other device, so what's half done here isn't work any more
  if (!going('missed')) delete w.missed; if (!going('medicine')) delete w.bottles; if (w.short && v.versions.some((x) => x.id === w.short.version)) delete w.short
}
/** Nothing here is different from the version it started from but which parts were opened. */
const onlyRead = (w) => { if (!w.made || !w.base) return false; const [a, b] = [w.made, same(w)].map((x) => JSON.stringify(JSON.parse(x).slice(0, 5))); return a === b }
/** What another device sent comes in only when nothing here is waiting. If both changed, both stay and the clinician picks. */
function merge() {
  for (const v of visits()) {
    const w = it.works[v.id]; if (twoOf(v)) continue; const read = it.desk && w && onlyRead(w) && w.base !== v.heads[0] && !it.out.some((r) => r.visit === v.id) ? w.say.opened : null; if (read) { theirs(v, w); adopt(v); w.say.opened = Object.fromEntries([...new Set([...Object.keys(read), ...Object.keys(w.say.opened || {})])].map((s) => [s, [read[s], w.say.opened?.[s]].filter(Boolean).sort().at(-1)])); w.touched = Date.now(); continue }          // at a desk, the only thing that's hers here is which parts she's read. That goes with the newer note, and nothing splits in two
    if (w) theirs(v, w); if (w && (any(w) || w.base) && (it.out.some((r) => r.visit === v.id && (!r.why || r.kind === 'version')) || changed(w))) continue          // she has something here the office doesn't. A version it refused is hers until she says what to do with it
    const has = new Set(v.entries.map((e) => e.uid)), lost = w?.base && !v.versions.some((x) => x.id === w.base); if (!lost) delete w?.nowhere; else if ((w.nowhere = (w.nowhere || 0) + 1) > 2) { const h = v.versions.find((x) => x.id === v.heads[0]), on = h?.entries.every((e) => w.entries.some((x) => x.uid === e.uid)); w.base = on ? h.id : null; w.made = on ? shape(h.entries, h.decided || {}) : ''; w.touched = Date.now(); delete w.nowhere; continue }          // three days in a row without it: it's gone. What she has here goes again as a version of its own
    if (w && (lost || w.entries.some((e) => !has.has(e.uid) && !it.out.some((r) => r.uid === e.uid)))) continue          // this answer left the office before something from here got there. The next one has it
    if (v.versions.length || v.entries.length) adopt(v)
  }
  for (const [id, w] of Object.entries(it.works)) if (!visit(id) && id !== it.here && !waitingFor(id).length && !mine(w)) delete it.works[id]; else w.about = about(id)          // finished, sent and off the list. Never one that still holds something of hers
}
/** The note the way the office has it: its newest version, and any line no version holds, because the device it was written on died first. That line shows, and it goes in with whatever version is made here next. */
function adopt(v) {
  const h = v.versions.find((x) => x.id === v.heads[0]), E = new Map(v.entries.map((e) => [e.uid, e])), k = work(v.id), { form, ...said } = structuredClone(trim(h?.entries || [], h?.decided || {})), signed = h?.signed_by ? { version: h.id, at: h.signed_at } : null, inOne = new Set(v.versions.flatMap((x) => x.entries.map((e) => e.uid)))
  if ((h || k.made) && k.base === (h?.id || null) && same(k) === k.made && v.entries.every((e) => inOne.has(e.uid) || k.entries.some((x) => x.uid === e.uid))) { k.signed = signed; return }          // it's the one that's here. Whether it's signed is what the office says, now that nothing is on its way there
  k.entries = (h?.entries || []).filter((e) => E.has(e.uid)).map((e) => ({ ...E.get(e.uid), n: e.n })); k.say = said; delete k.over; k.base = h?.id || null; k.touched = 0; k.top = Math.max(k.top || 0, 0, ...k.entries.map((e) => e.n))
  k.form = Object.fromEntries(Object.entries(form || {}).flatMap(([y, n]) => { const e = k.entries.find((z) => z.n === n); return e ? [[y, { n, text: e.text }]] : [] })); k.signed = signed; k.made = h ? same(k) : ''
  const L = v.entries.filter((x) => !inOne.has(x.uid)).sort((p, q) => p.at < q.at ? -1 : p.at > q.at ? 1 : p.uid < q.uid ? -1 : 1).map(({ key, instead, ...line }) => { const e = { ...line, n: number(k) }; k.entries.push(e); return { key, instead: instead || [], e } })
  for (const { instead } of L) for (const u of instead) { const x = k.entries.find((y) => y.uid === u); if (x) k.say.struck = [...new Set([...(k.say.struck || []), x.n])] }          // once they're all in: two devices' clocks can put a correction before what it corrects
  for (const { key, e } of L) if (key && !(k.say.struck || []).includes(e.n)) k.form[key] = { n: e.n, text: e.text }
}
const straight = async (kind, id, body) => { await whoami(); return (await call('/field/api/sync', { device: store.deviceId(), batch: [row(kind, id, tidy(body))] })).got[0] }
/** One of two versions. The office checks both, so it needs signal, and nothing here changes until the office says yes. */
export async function pick(id, version) {
  const no = (says) => { throw Object.assign(new Error(says), { says }) }, was = work(id).base; if (it.paused || !navigator.onLine) no('This one needs signal, so the office can check both.')
  await sync(true); if (it.out.some((r) => r.visit === id && !r.why) || unsaid(true).includes(id)) no('Something you wrote here hasn\'t reached the office yet. Pick once it has.')
  if (version === was) version = work(id).base          // hers has grown by what she wrote since
  if (!visit(id)?.heads.includes(version)) no('This note changed since you opened the page. Look at both again.')
  let g; try { g = await straight('pick', id, { version }) } catch (e) { no(e.says || 'The office didn\'t answer. Nothing here changed, and both are still here.') } if (g.state !== 'kept') no(g.why || 'The office didn\'t take that. Both are still here.')
  await drop(refused(id, 'version', 'sign', 'pick')); it.got = 0; await pull().catch(() => {}); bump()          // when the signal goes right here, the next sync brings it in
}
/** A yes or a no to an offered visit. It needs signal, because the office has to be sure nobody else took it. */
export async function answer(offer, said, words) { if (it.paused || !navigator.onLine) throw new Error('offline'); const g = await straight('offer', 'offer', { offer, said, words }); await pull(); bump(); return g }
/** A chart that isn't one of today's. */
export async function fetchChart(pid) { const j = await call('/field/api/chart/' + encodeURIComponent(pid)); (it.more ||= {})[pid] = j.chart; it.pack.charts[pid] = j.chart; await store.write({ pack: it.pack }).catch(ignore); bump() }
/** Sends something again, and whatever on the same visit was waiting on it. */
export async function resend(which = true) { const L = await store.waiting(), one = L.find((r) => r.uid === which); for (const r of L) if (r.why && (which === true || r.uid === which || one && r.visit === one.visit && r.seq > one.seq)) { try { await store.mark(r, undefined) } catch (e) { if (e.taken) throw e; it.full = true; bump(); throw unkept() } const w = it.works[r.visit]; if (w) w.touched = Date.now() } it.out = await store.waiting(); await sync(true) }          // a line that was left out while the office wouldn't have it is in the note again, still left out, and that's a change
export async function pause(on) { it.paused = on; await store.write({ paused: on }); if (on) link('offline'); else await sync(true) }

/** Off the disk, after the code is in. */
export async function wake(who) {
  it.me = who; it.works = (await store.get('works')) || {}; good = structuredClone(it.works); it.pack = (await store.get('pack')) || null; if (!it.pack?.visits || !it.pack.charts || !it.pack.patients) it.pack = null; it.words = (await store.get('words')) || null; it.paused = !!(await store.get('paused')); it.large = !!(await store.get('large')); it.got = (await store.get('got')) || 0; it.out = await store.waiting(); if (it.words) load(it.words)
  for (const [id, w] of Object.entries(it.works)) fit(id, w)
  if (it.pack && Date.now() - it.got > HOLD) { const hers = new Set([...it.out.map((r) => r.visit), ...Object.entries(it.works).filter(([, w]) => mine(w)).map(([id]) => id)].map((id) => visit(id)?.patient || id.replace(/^chart:/, ''))); it.pack.charts = {}; it.pack.patients = it.pack.patients.filter((p) => hers.has(p.id)); it.pack.old = true; for (const v of it.pack.visits) { v.brief = null; v.comparison = null } await store.write({ pack: it.pack }).catch(ignore) }
  if (inHand?.who === who.id + who.copy) { for (const [id, k, v] of inHand.boxes) work(id).box[k] = v; inHand = null }
}
export const large = async (on) => { it.large = on; await store.write({ large: on }) }
/** Work written down by an earlier FAITH, the way this one keeps it. */
function fit(id, w) { w.visit ||= id; w.say ||= {}; w.box ||= {}; w.form ||= {}; w.entries ||= []; for (const e of w.entries) e.text = clean(e.text); if (w.made && w.made === once(w)) w.made = same(w); return w }
/** What was in the drawer from before the update, once somebody remembers its code. Its rows go to the office the way they would have, and words in its boxes go back in their boxes. */
export async function bringIn({ rows, works }) {
  const here = new Set(it.out.map((r) => r.uid)), out = rows.filter((r) => !here.has(r.uid)).map(({ seq, why, ...r }) => r), add = [], over = new Set()
  for (const [id, was] of Object.entries(works || {})) {
    const w = fit(id, was), k = it.works[id], went = out.filter((r) => r.visit === id); if (!k) { it.works[id] = { ...blank(id), ...w }; continue }
    const behind = !any(k) || k.base === w.base || went.some((r) => r.kind === 'version' && r.body.changes_from === k.base)          // the new one holds nothing the old one doesn't
    if (behind && !mine(k) && !waitingFor(id).length) { if (mine(w) || went.length) it.works[id] = { ...blank(id), ...w, box: { ...k.box, ...w.box } }; continue }          // so the old one goes on where it was
    for (const [b, y] of left(w)) k.box[b] = k.box[b] && typeof y === 'string' && k.box[b] !== y ? `${k.box[b]}\n${y}` : k.box[b] ?? y
    if (Array.isArray(w.told)) k.told = [...w.told, ...(Array.isArray(k.told) ? k.told : [])]; k.secs = (k.secs || 0) + (w.secs || 0); for (const f of ['arrived', 'left', 'missed', 'scores', 'settled', 'compared', 'bottles']) if (k[f] === undefined && w[f] !== undefined) k[f] = w[f]
    if (!any(w)) continue; const v = visit(id); if (went.some((r) => r.kind === 'sign') || v && standing(v).signed) { if (!went.some((r) => r.kind === 'sign') && covers(id, k, w)) { for (const r of went) if (['entry', 'version'].includes(r.kind)) over.add(r.uid) } else if (changed(w)) add.push(asIs(w)); continue }          // one of them is signed, and nothing goes in under a signature. The old one goes as it is, and she picks between the two
    join(id, k, w); for (const r of went) if (r.kind === 'version') over.add(r.uid)          // what they held is in this note now, and its next version has it
  }
  await keep([...out.filter((r) => !over.has(r.uid)), ...add]); later(0)
}
/** The last thing that was in it, as a version of its own. */
const asIs = (w) => ({ uid: uid(), kind: 'version', visit: w.visit, at: now(), body: { entries: w.entries.map(({ n, uid: u }) => ({ n, uid: u })), changes_from: w.base, decided: { ...structuredClone(w.say), form: Object.fromEntries(Object.entries(w.form).map(([k, f]) => [k, f.n])) }, seconds: 0 } })
const bits = (x) => split(x.text).map(([a, b]) => [a, x.text.slice(a, b).trim().replace(/[.!?]+$/, '').toLowerCase()])
/** Which part of a note each sentence is in: {"3:0": a part, "out" when she left it out, or nothing when it isn't sorted}. Null when the visit isn't here to say which parts there are. */
function where(id, y) {
  const asks = visit(id)?.ask; if (!asks) return null; const n = draft(y.entries, y.say, asks), at = new Map(), put = (m, from, to, s) => { const e = y.entries.find((x) => x.n === m); if (e) for (const [a] of bits(e)) if (a >= from && a < to) at.set(`${m}:${a}`, s) }
  for (const l of n.lines) { const [m, ...more] = [].concat(l.n); for (const [a, b] of l.parts || [[l.from, l.to]]) put(m, a, b, l.section); for (const o of more) put(o, 0, Infinity, l.section) }
  for (const [key, s] of Object.entries(y.say.placed || {})) if (s === 'out') { const [m, a] = key.split(':').map(Number), e = y.entries.find((x) => x.n === m); if (e) { const next = split(e.text).map(([c]) => c).find((c) => c > a); put(m, a, next ?? Infinity, 'out') } }
  return at
}
/** The same words in the same part. When either one isn't sorted, or was left out by hand, the words are enough. */
const alike = (p, q) => !p || !q || p === q || p === 'out' || q === 'out'
/** Whether everything the old drawer's note says is in the one that's here already, in the same parts. */
const covers = (id, k, w) => {
  const off = (y) => new Set(y.say.struck || []), P = where(id, w), Q = where(id, k), here = k.entries.filter((e) => !off(k).has(e.n)).flatMap((e) => bits(e).map(([a, t]) => [t, Q?.get(`${e.n}:${a}`)])).filter(([, s]) => s !== 'out')
  return w.entries.every((e) => off(w).has(e.n) || bits(e).every(([a, t]) => { const p = P?.get(`${e.n}:${a}`); return p === 'out' || here.some(([u, q]) => u === t && alike(p, q)) })) && Object.entries(w.say.not_done || {}).every(([s, y]) => (k.say.not_done || {})[s] === y)
}
/** Two notes she wrote on one device, before and after a new code, made into one. Nothing either one says is lost, and what the newer one decided stands. */
function join(id, k, w) {
  const P = where(id, w), Q = where(id, k), had = new Map(), keyed = new Set(Object.values(w.form).map((f) => f.n))
  for (const x of k.entries) for (const [a, t] of bits(x)) had.set(t, [...(had.get(t) || []), `${x.n}:${a}`])
  const n = new Map(), off = new Set(w.say.struck || []), fresh = new Set(); for (const e of w.entries) { const x = k.entries.find((y) => y.uid === e.uid); if (x) n.set(e.n, x.n); else { const m = number(k); n.set(e.n, m); fresh.add(m); k.entries.push({ ...e, n: m }) } }
  for (const x of off) if (n.has(x)) strike(k, n.get(x))
  for (const [key, s] of Object.entries(w.say.placed || {})) { const [x, a] = key.split(':'), to = `${n.get(+x)}:${a}`; if (n.has(+x) && !(k.say.placed || {})[to]) k.say.placed = { ...k.say.placed, [to]: s } }
  const asks = visit(id)?.ask; for (const e of w.entries) {          // what she wrote again under the new code is in the note once
    const m = n.get(e.n); if (!fresh.has(m) || off.has(e.n) || keyed.has(e.n)) continue; const B = bits(e), mate = ([a, t]) => (had.get(t) || []).find((key) => alike(P?.get(`${e.n}:${a}`), Q?.get(key))), twice = (b) => !!mate(b);          // said about two parts, it's two lines
    if (!B.some(twice)) continue; if (B.every(twice)) strike(k, m)
    else if (asks) { const one = draft([{ ...e, n: m }], {}, asks); for (const l of [...one.lines, ...one.unsorted]) { const L = B.filter(([a]) => l.parts ? l.parts.some(([y]) => y === a) : a >= l.from && a < l.to); if (L.length && L.every(twice)) k.say.placed = { ...k.say.placed, [`${m}:${l.from}`]: 'out' } } }          // a line at a time. A sentence that goes with the one before it is part of that line, and it isn't lost with it
    for (const y of B.filter(twice)) { const s = (w.say.placed || {})[`${e.n}:${y[0]}`], key = mate(y); if (s && s !== 'out' && !Q?.get(key)) k.say.placed = { ...k.say.placed, [key]: s } }          // where she'd put it by hand, when the new one doesn't know where it goes
  }
  for (const [key, y] of Object.entries(w.say.picked || {})) if (!/ as of$/.test(key) && !(k.say.picked || {})[key]) k.say.picked = { ...k.say.picked, [key]: y, [key + ' as of']: ((u) => [...n].filter(([m]) => Array.isArray(u) ? u.includes(m) : m <= (u ?? Infinity)).map(([, m]) => m))(w.say.picked[key + ' as of']) }          // about the same lines. One the newer note has is asked about
  for (const [key, f] of Object.entries(w.form)) { const m = n.get(f.n), now_ = k.form[key]; if (!m || now_?.n === m) continue; const e = k.entries.find((y) => y.n === m), was = now_ && k.entries.find((y) => y.n === now_.n); if (was && was.at >= e.at) { if (fresh.has(m)) strike(k, m); continue } if (was) strike(k, was.n); k.form[key] = { n: m, text: f.text } }          // one box, and the later words are the ones in it
  const ask = visit(id)?.ask; for (const [s, why] of Object.entries(w.say.not_done || {})) { if ((k.say.not_done || {})[s]) continue; if (ask && draft(k.entries, k.say, ask).lines.some((l) => l.section === s)) k.over = { [s]: why, ...k.over }; else k.say.not_done = { ...k.say.not_done, [s]: why } }
  over(id, k, [...fresh])          // and a part she'd said wasn't done, that the old one has words about, asks her which it is
  k.touched = Date.now()
}
/** Locked. What's typed and wouldn't go on the disk waits on this page, for the same person's code. */
export const asleep = () => { if (it.me && loose()) inHand = { who: it.me.id + it.me.copy, boxes: unwritten() }; good = {}; it.full = false; it.pack = null; it.works = {}; it.out = []; it.me = null; it.more = {}; it.got = 0; cache.clear(); clearTimeout(soon); clearTimeout(typing) }
