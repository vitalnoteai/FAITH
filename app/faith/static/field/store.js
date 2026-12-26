// What this device keeps, and how. One drawer for each person, locked with their own code (AES-GCM, and a key made from the code by PBKDF2).
// A write is on the device before a screen says it's saved. Nothing that hasn't been sent is ever deleted here.
// Over a plain connection the browser won't lock anything, so nothing is stored, and the app says so.
export let safe = !!(globalThis.crypto && crypto.subtle && globalThis.indexedDB)
/** At a desk nothing is stored in the browser at all. Each change goes to the office as it's made. */
export const memoryOnly = () => { safe = false }
const enc = new TextEncoder(), dec = new TextDecoder(), ROUNDS = 600000
let db = null, key = null, mem = new Map(), memOut = [], seq = 0
const done = (r) => new Promise((yes, no) => { r.onsuccess = () => yes(r.result); r.onerror = () => no(r.error) })
const finished = (tx) => new Promise((yes, no) => { tx.oncomplete = () => yes(); tx.onabort = tx.onerror = () => no(tx.error || new Error('The device is out of room.')) })
async function base(name) { const r = indexedDB.open(name, 1); r.onupgradeneeded = () => { for (const s of ['meta', 'kv']) r.result.createObjectStore(s); r.result.createObjectStore('out', { autoIncrement: true }) }; return done(r) }
const lockWith = async (code, salt) => crypto.subtle.deriveKey({ name: 'PBKDF2', hash: 'SHA-256', salt, iterations: ROUNDS }, await crypto.subtle.importKey('raw', enc.encode(code), 'PBKDF2', false, ['deriveKey']), { name: 'AES-GCM', length: 256 }, false, ['wrapKey', 'unwrapKey'])
const seal = async (v) => { const iv = crypto.getRandomValues(new Uint8Array(12)); return { iv, data: await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key, enc.encode(JSON.stringify(v))) } }
const open_ = async (x) => x && JSON.parse(dec.decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: x.iv }, key, x.data)))

export const last = () => { try { return JSON.parse(localStorage.getItem('faith_device')) } catch { return null } }          // whose device this is: a staff number and a name, no patient
export const deviceId = () => { let d = localStorage.getItem('faith_device_id'); if (!d) localStorage.setItem('faith_device_id', d = 'device-' + Math.random().toString(36).slice(2, 10)); return d }
export async function known(who) { if (!safe) return false; const d = await base('faith-' + who.id), m = await done(d.transaction('meta').objectStore('meta').get('lock')); d.close(); return !!m }
export async function make(who, code) {
  if (!safe) return true
  db = await base('faith-' + who.id); key = await crypto.subtle.generateKey({ name: 'AES-GCM', length: 256 }, true, ['encrypt', 'decrypt'])
  const salt = crypto.getRandomValues(new Uint8Array(16)), iv = crypto.getRandomValues(new Uint8Array(12)), wrapped = await crypto.subtle.wrapKey('raw', key, await lockWith(code, salt), { name: 'AES-GCM', iv })
  const tx = db.transaction('meta', 'readwrite'); tx.objectStore('meta').put({ salt, iv, wrapped }, 'lock'); await finished(tx); mine(who); navigator.storage?.persist?.(); return true
}
export async function unlock(who, code) {
  if (!safe) return true
  const d = await base('faith-' + who.id), m = await done(d.transaction('meta').objectStore('meta').get('lock'))
  try { key = await crypto.subtle.unwrapKey('raw', m.wrapped, await lockWith(code, m.salt), { name: 'AES-GCM', iv: m.iv }, { name: 'AES-GCM', length: 256 }, true, ['encrypt', 'decrypt']) } catch { d.close(); return false }
  db = d; mine(who); return true
}
const mine = (who) => localStorage.setItem('faith_device', JSON.stringify({ id: who.id, name: who.name, role: who.role }))
export const lock = () => { key = null; db?.close(); db = null }
export const ready = () => !safe || !!key

export async function get(name) { return safe ? open_(await done(db.transaction('kv').objectStore('kv').get(name))) : structuredClone(mem.get(name)) }
/** Everything in one go or nothing: named values, and rows for the way out. */
export async function write(values = {}, rows = []) {
  if (!safe) { for (const [k, v] of Object.entries(values)) v === undefined ? mem.delete(k) : mem.set(k, structuredClone(v)); memOut.push(...rows.map((r) => ({ seq: ++seq, ...structuredClone(r) }))); return }
  const v = await Promise.all(Object.entries(values).map(async ([k, x]) => [k, x === undefined ? undefined : await seal(x)])), o = await Promise.all(rows.map(seal))
  const tx = db.transaction(['kv', 'out'], 'readwrite', { durability: 'strict' }); for (const [k, x] of v) x === undefined ? tx.objectStore('kv').delete(k) : tx.objectStore('kv').put(x, k); for (const x of o) tx.objectStore('out').add(x); await finished(tx)
}
/** What's waiting to go, oldest first. */
export async function waiting() {
  if (!safe) return structuredClone(memOut)
  const s = db.transaction('out').objectStore('out'), [keys, rows] = await Promise.all([done(s.getAllKeys()), done(s.getAll())]); return Promise.all(rows.map(async (r, i) => ({ seq: keys[i], ...await open_(r) })))
}
/** The office has these. Only then do they leave the device. */
export async function sent(seqs) { if (!safe) { memOut = memOut.filter((r) => !seqs.includes(r.seq)); return } const tx = db.transaction('out', 'readwrite'); for (const s of seqs) tx.objectStore('out').delete(s); await finished(tx) }
/** The office said no to this one, and why. It stays. */
export async function mark(r, why) { const { seq: s, ...rest } = r; rest.why = why; if (!safe) { memOut = memOut.map((x) => x.seq === s ? { seq: s, ...rest } : x); return } const x = await seal(rest), tx = db.transaction('out', 'readwrite'); tx.objectStore('out').put(x, s); await finished(tx) }
export async function room() { const e = await navigator.storage?.estimate?.(); return e?.quota ? { left: e.quota - e.usage, low: e.quota - e.usage < 20e6 } : null }
