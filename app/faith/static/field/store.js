// What this device keeps, and how. One drawer for each person in each copy of FAITH, locked with their own code (AES-GCM, and a key made from the code by PBKDF2).
// A drawer carries the number of the copy it belongs to. Two agencies can answer at one address, one after the other, and the second one's first nurse can get the staff number the first one's had, so a staff number by itself is never enough to say whose work it is.
// A write is on the device before a screen says it's saved. Nothing that hasn't been sent is ever deleted here, but for one thing: when the office cleared a whole copy of FAITH for good, wipe() takes that copy's drawers and no others, and if one still holds something the office never got, somebody says so first.
// One tab at a time has a drawer open. The last one to open it writes its own mark inside, and every write looks for that mark in the same step, so a tab that was left behind can't put its old copy back over a newer one.
// Over a plain connection the browser won't lock anything, so nothing is stored, and the app says so.
export let safe = !!(globalThis.crypto && crypto.subtle && globalThis.indexedDB)
/** At a desk nothing is stored in the browser at all. Each change goes to the office as it's made. */
export const memoryOnly = () => { safe = false }
const enc = new TextEncoder(), dec = new TextDecoder(), ROUNDS = 600000
let db = null, key = null, held = null, again = null, mem = new Map(), memOut = [], seq = 0
const tab = Math.random().toString(36).slice(2); let me = tab          // the mark this tab leaves in a drawer it opens
const say = (what, detail) => document.dispatchEvent(new CustomEvent('faith:' + what, { detail }))
const done = (r) => new Promise((yes, no) => { r.onsuccess = () => yes(r.result); r.onerror = () => no(r.error) })
const finished = (tx) => new Promise((yes, no) => { tx.oncomplete = () => yes(); tx.onabort = tx.onerror = () => no(tx.error || new Error('The device is out of room.')) })
/** Opens a drawer. One that isn't there stays not there, unless somebody is setting it up. When another tab takes this copy off the device, this one lets go at once, and the page is told. */
async function base(name, make = false) {
  const r = indexedDB.open(name, 1); let missing = false
  r.onupgradeneeded = () => { if (!make) { missing = true; return r.transaction.abort() } for (const s of ['meta', 'kv']) r.result.createObjectStore(s); r.result.createObjectStore('out', { autoIncrement: true }) }
  let d; try { d = await done(r) } catch (e) { if (missing) return null; throw e }
  d.onversionchange = () => { d.close(); if (d === db) { key = null; db = null; say('ended', { copy: copyOf(name) }) } }
  d.onclose = () => { if (d === db) again = reopen(name) }; return d
}
/** The browser shut the drawer by itself. A phone does that to an app that slept, and then the drawer is still there. Or it threw out everything FAITH kept, to make room or because somebody cleared it. Then what's on the screen is all there is, and it's kept on this page until it's sent. */
async function reopen(name) {
  const d = await base(name).catch(() => null), m = d && await lockOf(d).catch(() => null); if (!key) return d?.close()          // locked in the meantime
  if (m && String(new Uint8Array(m.wrapped)) === String(new Uint8Array(held.wrapped))) { db = d; return }
  d?.close(); db = null; safe = false; say('lost')
}
/** This page keeps it now, and nothing else does. */
export const onlyHere = (values, rows) => { mem = new Map(Object.entries(structuredClone(values))); memOut = structuredClone(rows); seq = Math.max(0, ...rows.map((r) => r.seq || 0)) }
const box = async () => { await again; if (!db) throw new Error('This device is locked.'); return db }
/** A write, once this tab's own mark is seen in the drawer. */
async function put(stores, f) {
  const d = await box(), tx = d.transaction(['meta', ...stores], 'readwrite', { durability: 'strict' }), q = tx.objectStore('meta').get('holder'); let taken = false
  q.onsuccess = () => { if (q.result === me) return f(tx); taken = true; tx.abort() }
  try { await finished(tx) } catch (e) { if (!taken) throw e; if (d === db) { lock(); say('taken') } throw Object.assign(new Error('FAITH is open in another tab.'), { taken: true }) }
}
// The tab that's open now is asked to put its drawer away before this one opens it, so what somebody typed there a second ago is here too. One that's asleep can't answer, and isn't waited for.
const air = globalThis.BroadcastChannel ? new BroadcastChannel('faith') : null; let leave = async () => {}, heard = () => {}
export const onLeave = (f) => { leave = f }
air?.addEventListener('message', async ({ data: x }) => {
  if (x.to === tab) return heard(x.what)
  if (x.what !== 'open' || x.from === tab || !key || db?.name !== x.name) return
  air.postMessage({ to: x.from, what: 'here' }); await leave().catch(() => {}); lock(); air.postMessage({ to: x.from, what: 'gone' })
})
const alone = (name) => !air ? Promise.resolve() : new Promise((yes) => { let t = setTimeout(yes, 200); heard = (what) => { clearTimeout(t); if (what === 'gone') yes(); else t = setTimeout(yes, 4000) }; air.postMessage({ from: tab, what: 'open', name }) })
/** Puts this tab's mark in the drawer. A device with no room can't take one, and still has to open: then nothing can be written there by anybody. */
async function hold(d) { const tx = d.transaction('meta', 'readwrite'); tx.objectStore('meta').put(tab, 'holder'); me = tab; try { await finished(tx) } catch { me = await done(d.transaction('meta').objectStore('meta').get('holder')) } }
const lockWith = async (code, salt) => crypto.subtle.deriveKey({ name: 'PBKDF2', hash: 'SHA-256', salt, iterations: ROUNDS }, await crypto.subtle.importKey('raw', enc.encode(code), 'PBKDF2', false, ['deriveKey']), { name: 'AES-GCM', length: 256 }, false, ['wrapKey', 'unwrapKey'])
const seal = async (v) => { const iv = crypto.getRandomValues(new Uint8Array(12)); return { iv, data: await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key, enc.encode(JSON.stringify(v))) } }
const bag = async (r) => ({ ...await seal(r), hers: !['got', 'version'].includes(r.kind) })          // whether a person wrote it, which can be told without the code. A receipt and a list of entries are FAITH's own
const open_ = async (x) => x && JSON.parse(dec.decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: x.iv }, key, x.data)))

const read = (k, or) => { try { return JSON.parse(localStorage.getItem(k)) ?? or } catch { return or } }
export const last = () => read('faith_device', null)          // whose device this is: a staff number, a name and which copy of FAITH. No patient
export const deviceId = () => { let d = localStorage.getItem('faith_device_id'); if (!d) localStorage.setItem('faith_device_id', d = 'device-' + Math.random().toString(36).slice(2, 10)); return d }
const PRE = 'faith|', drawer = (who) => `${PRE}${who.copy || ''}|${who.id}`, copyOf = (n) => n.split('|')[1]
const owners = () => read('faith_owners', [])          // who has a drawer here, the last to open theirs first
/** Every drawer on this device, by what the browser says and by what was written down, because not every browser can say. */
const drawers = async () => [...new Set([...(indexedDB.databases ? (await indexedDB.databases()).map((x) => x.name) : []), ...owners().map(drawer)])].filter((n) => n?.startsWith(PRE))
export const copies = async () => safe ? [...new Set((await drawers()).map(copyOf))].filter(Boolean) : []
let seen = last()?.copy
/** Another tab made this device over to another copy of FAITH since this page looked. This page is about somebody who may not be here any more, so it writes nothing and starts again. */
const moved = (who) => { const now = last()?.copy; return now !== seen && now !== who.copy }
const mine = (who) => { const w = { id: who.id, name: who.name, role: who.role, copy: who.copy }; localStorage.setItem('faith_device', JSON.stringify(w)); localStorage.setItem('faith_owners', JSON.stringify([w, ...owners().filter((o) => drawer(o) !== drawer(w))])); seen = w.copy }
const lockOf = (d) => done(d.transaction('meta').objectStore('meta').get('lock'))
export async function known(who) { if (!safe) return false; const d = await base(drawer(who)); if (!d) return false; const m = await lockOf(d); d.close(); return !!m }
/** False when there's one already, or the device has moved on. A second code would shut out what the first one locked. */
export async function make(who, code) {
  if (!safe) return true
  if (moved(who)) return false
  const k = await crypto.subtle.generateKey({ name: 'AES-GCM', length: 256 }, true, ['encrypt', 'decrypt']), salt = crypto.getRandomValues(new Uint8Array(16)), iv = crypto.getRandomValues(new Uint8Array(12)), wrapped = await crypto.subtle.wrapKey('raw', k, await lockWith(code, salt), { name: 'AES-GCM', iv })
  const d = await base(drawer(who), true), tx = d.transaction('meta', 'readwrite'); held = { salt, iv, wrapped }; tx.objectStore('meta').add(held, 'lock'); tx.objectStore('meta').put(tab, 'holder'); me = tab; try { await finished(tx) } catch (e) { d.close(); if (await known(who)) return false; throw e }
  db = d; key = k; mine(who); navigator.storage?.persist?.(); return true
}
const openWith = async (m, code) => crypto.subtle.unwrapKey('raw', m.wrapped, await lockWith(code, m.salt), { name: 'AES-GCM', iv: m.iv }, { name: 'AES-GCM', length: 256 }, true, ['encrypt', 'decrypt']).catch(() => null)
/** True, false for a wrong code, or null when there's nothing here to open any more. */
export async function unlock(who, code) {
  if (!safe) return !held || !!await openWith(held, code)
  if (moved(who)) return null
  const d = await base(drawer(who)), m = d && await lockOf(d); if (!m) { d?.close(); return null }
  const k = await openWith(m, code); if (!k) { d.close(); return false }
  await alone(d.name); if (moved(who)) { d.close(); return null }
  await hold(d); db = d; key = k; held = m; mine(who); return true
}
export const lock = () => { key = null; db?.close(); db = null; again = null }
/** What in a cleared copy's drawers never reached the office: whose drawer, and how many things, words that were typed and never saved among them. It takes no code to count them, and it takes the code to read them. */
export async function unsent(copy) {
  const out = []; for (const n of (await drawers()).filter((x) => copyOf(x) === copy)) { const d = await base(n); if (!d) continue; const had = (await done(d.transaction('out').objectStore('out').getAll())).filter((x) => x.hers !== false).length + (await done(d.transaction('meta').objectStore('meta').get('typed')) || 0); d.close(); if (had) out.push({ who: owners().find((o) => drawer(o) === n) || { id: n.split('|')[2], name: 'Somebody', copy }, had }) } return out
}
/** Reads what never went, with that person's own code. False for a wrong one. The day that's with it gives the patients' names and nothing more. typed: finds the words on a visit that aren't in any of its rows. */
export async function readUnsent(who, code, typed = () => []) {
  const d = await base(drawer(who)), m = d && await lockOf(d); if (!m) { d?.close(); return [] } const k = await openWith(m, code); if (!k) { d.close(); return false }
  const read_ = async (x) => x && JSON.parse(dec.decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: x.iv }, k, x.data))), all = await done(d.transaction('out').objectStore('out').getAll()), [pack, works] = await Promise.all(['pack', 'works'].map(async (n) => read_(await done(d.transaction('kv').objectStore('kv').get(n))).catch(() => null))); d.close()
  const name = (id) => { const v = pack?.visits?.find((y) => y.id === id); return pack?.patients?.find((p) => p.id === (v?.patient || id))?.name || works?.[id]?.about?.who }
  const rows = await Promise.all(all.map(async (x) => { const r = await read_(x); return { ...r, name: name(r.visit), hers: x.hers !== false } }))
  return [...rows.filter((r) => r.hers), ...Object.entries(works || {}).flatMap(([id, w]) => typed(w, rows.filter((r) => r.visit === id)).map((text) => ({ name: name(id), body: { text }, half: true })))]
}
export const ready = () => !safe || !!key
// Before a drawer carried its copy's number it was called faith- and a staff number. One of those can still hold a note that never went. It opens with the code it always had, and what's in it moves to a drawer of the new kind.
const OLD = (who) => 'faith-' + who.id
/** Is there one, and how many things in it never went? */
export async function older(who) { if (!safe || !who) return null; const d = await base(OLD(who)); if (!d) return null; const m = await lockOf(d), had = m ? await done(d.transaction('out').objectStore('out').count()) : 0; d.close(); return m ? { had } : null }
/** Moves it over. False for a wrong code, null when there's nothing there, and the name of the agency it was written for when that isn't this one, or ? when it doesn't say: then it stays where it is. ours: is this day this person's, here? */
export async function bring(who, code, ours) {
  const d = await base(OLD(who)), m = d && await lockOf(d); if (!m) { d?.close(); return null } const k = await openWith(m, code); if (!k) { d.close(); return false }
  const read_ = async (x) => x && JSON.parse(dec.decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: x.iv }, k, x.data))), kv = d.transaction('kv').objectStore('kv'), [names, vals, rows] = await Promise.all([done(kv.getAllKeys()), done(kv.getAll()), done(d.transaction('out').objectStore('out').getAll())])
  const pack = await read_(vals[names.indexOf('pack')]).catch(() => null); if (!ours(pack, rows.length)) { d.close(); return pack?.agency || '?' }
  const kinds = await Promise.all(rows.map(async (x) => (await read_(x)).kind)), n = await base(drawer(who), true), tx = n.transaction(['meta', 'kv', 'out'], 'readwrite', { durability: 'strict' })
  tx.objectStore('meta').add(m, 'lock'); tx.objectStore('meta').put(tab, 'holder'); names.forEach((x, i) => tx.objectStore('kv').put(vals[i], x)); rows.forEach((x, i) => tx.objectStore('out').add({ ...x, hers: !['got', 'version'].includes(kinds[i]) }))
  try { await finished(tx) } finally { d.close(); n.close() }
  indexedDB.deleteDatabase(OLD(who)); return true          // all of it is in the new one now
}
/** The same drawer, for somebody who has a new one already: what's in it, in plain words, and it stays where it is. */
export async function readOlder(who, code) {
  const d = await base(OLD(who)), m = d && await lockOf(d); if (!m) { d?.close(); return null } const k = await openWith(m, code); if (!k) { d.close(); return false }
  const read_ = async (x) => x && JSON.parse(dec.decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: x.iv }, k, x.data))), kv = (n) => done(d.transaction('kv').objectStore('kv').get(n)).then(read_), all = await done(d.transaction('out').objectStore('out').getAll()), [pack, works] = await Promise.all(['pack', 'works'].map(kv)), rows = await Promise.all(all.map(read_)); d.close(); return { pack, works, rows }
}
export const dropOlder = (who) => new Promise((yes) => { const r = indexedDB.deleteDatabase(OLD(who)); r.onsuccess = r.onerror = r.onblocked = () => yes() })
/** One copy of FAITH off this device: its drawers, and whose they were. Another copy's are never touched, and whoever used the device before gets it back. True when it's all gone, and false while another tab still holds some of it. */
export async function wipe(copy) {
  if (!copy) return true
  if (db && copyOf(db.name) === copy) lock()
  const gone = await Promise.all((await drawers()).filter((n) => copyOf(n) === copy).map((n) => new Promise((yes) => { const r = indexedDB.deleteDatabase(n), t = setTimeout(() => yes(false), 4000); r.onsuccess = () => { clearTimeout(t); yes(true) }; r.onerror = () => { clearTimeout(t); yes(false) } })))
  if (!gone.every(Boolean)) return false
  const rest = owners().filter((o) => o.copy !== copy), put = (k, v) => v ? localStorage.setItem(k, JSON.stringify(v)) : localStorage.removeItem(k)
  put('faith_owners', rest.length && rest); if (last()?.copy === copy) put('faith_device', rest[0]); if (!last() && !rest.length) localStorage.removeItem('faith_device_id'); return true
}

export async function get(name) { return safe ? open_(await done((await box()).transaction('kv').objectStore('kv').get(name))) : structuredClone(mem.get(name)) }
/** Everything in one go or nothing: named values, and rows for the way out. typed: how many things are here that aren't in any row. It's a bare number, so it can be told without the code. */
export async function write(values = {}, rows = [], typed) {
  if (!safe) { for (const [k, v] of Object.entries(values)) v === undefined ? mem.delete(k) : mem.set(k, structuredClone(v)); memOut.push(...rows.map((r) => ({ seq: ++seq, ...structuredClone(r) }))); return }
  const v = await Promise.all(Object.entries(values).map(async ([k, x]) => [k, x === undefined ? undefined : await seal(x)])), o = await Promise.all(rows.map(bag))
  await put(['kv', 'out'], (tx) => { for (const [k, x] of v) x === undefined ? tx.objectStore('kv').delete(k) : tx.objectStore('kv').put(x, k); for (const x of o) tx.objectStore('out').add(x); if (typed !== undefined) tx.objectStore('meta').put(typed, 'typed') })
}
/** What's waiting to go, oldest first. */
export async function waiting() {
  if (!safe) return structuredClone(memOut)
  const s = (await box()).transaction('out').objectStore('out'), [keys, rows] = await Promise.all([done(s.getAllKeys()), done(s.getAll())]); return Promise.all(rows.map(async (r, i) => ({ seq: keys[i], ...await open_(r) })))
}
/** The office has these. Only then do they leave the device. */
export async function sent(seqs) { if (!safe) { memOut = memOut.filter((r) => !seqs.includes(r.seq)); return } await put(['out'], (tx) => { for (const s of seqs) tx.objectStore('out').delete(s) }) }
/** The office said no to this one, and why. It stays. */
export async function mark(r, why) { const { seq: s, ...rest } = r; rest.why = why; if (!safe) { memOut = memOut.map((x) => x.seq === s ? { seq: s, ...rest } : x); return } const x = await bag(rest); await put(['out'], (tx) => tx.objectStore('out').put(x, s)) }
export async function room() { const e = await navigator.storage?.estimate?.(); return e?.quota ? { left: e.quota - e.usage, low: e.quota - e.usage < 20e6 } : null }
