// What every phone test needs: a browser that stays open while the office behind it changes, and cues for the office's side, which the Python file that runs it does. This prints a cue and waits for a line back.
const { chromium } = require('playwright'), rl = require('readline').createInterface({ input: process.stdin }), came = [], waits = []; rl.on('line', l => waits.length ? waits.shift()(l) : came.push(l))
const line = () => came.length ? Promise.resolve(came.shift()) : new Promise(y => waits.push(y)), cue = async (name, more = {}) => { console.log(JSON.stringify({ cue: name, ...more })); return JSON.parse(await line()) }
const S = JSON.parse(process.argv[2]), at = `http://localhost:${S.port}`, out = { errors: [] }, zz = ms => new Promise(r => setTimeout(r, ms))
const text = async p => (await p.evaluate(() => document.body.innerText)).replace(/\s+/g, ' '), says = (p, re) => p.waitForFunction(re => new RegExp(re).test(document.body.innerText), re.source)
const kept = p => p.evaluate(async () => ({ drawers: (await indexedDB.databases()).map(x => x.name).sort(), whose: JSON.parse(localStorage.getItem('faith_device') || 'null')?.name || null, owners: JSON.parse(localStorage.getItem('faith_owners') || '[]').map(x => x.name) }))
const signIn = async (p, [login, password]) => { await p.goto(at + '/sign-in'); await p.fill('[name=login]', login); await p.fill('[name=password]', password); await p.click('form button:not([type=button])'); await p.waitForLoadState() }
const field = p => p.goto(at + '/field'), lock = p => p.evaluate(() => document.dispatchEvent(new Event('faith:lock')))
const setCode = async (p, c = '481516') => { await p.fill('[data-key=code]', c); await p.fill('[data-key=code2]', c); await p.click('.gate .action.primary') }, code = async (p, c = '481516') => { await p.fill('[data-key=code]', c); await p.click('.gate .action.primary') }
const waiting = p => p.evaluate(async () => (await (await import('/static/field/store.js')).waiting()).map(r => r.body.text).filter(Boolean)), note = (p, v, t) => p.evaluate(async ([v, t]) => { const d = await import('/static/field/data.js'); await d.enter(v, t); await new Promise(r => setTimeout(r, 300)) }, [v, t])
const state = p => p.evaluate(async () => { const d = await import('/static/field/data.js'); return { link: d.it.link, why: d.it.why, visits: d.visits().map(v => v.id) } }), sync = async p => { await p.evaluate(async () => { const d = await import('/static/field/data.js'); for (let i = 0; i < 100 && d.it.busy; i++) await new Promise(r => setTimeout(r, 60)); await d.sync(true) }); return state(p) }
const open = async (p, id) => { await p.evaluate(id => { location.hash = 'FD01'; setTimeout(() => { location.hash = 'CL08/' + id }, 60) }, id); await p.waitForSelector('[data-key=note]') }, tap = (p, words) => p.locator('button', { hasText: words }).first().click()
const start = async (dir, desk) => { const c = await chromium.launchPersistentContext(dir, { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: !desk }); c.setDefaultTimeout(40000); c.on('page', p => p.on('pageerror', e => out.errors.push(String(e.stack || e).slice(0, 600)))); return c }
/** A nurse who's just set this device up, and the visit in front of them. */
const begin = async p => { await signIn(p, S.trial); await field(p); await setCode(p); await p.waitForSelector('.status'); return (await sync(p)).visits[0] }
/** The same nurse on a second device. */
const tablet = async () => { const c = await start(S.phone + '-tablet'), p = await c.newPage(); await begin(p); return [c, p] }
const again = async p => { await p.reload(); await says(p, /Welcome back/); await code(p); await p.waitForSelector('.status') }
const go_ = async (p, h) => { await p.evaluate(h => { location.hash = 'FD01'; setTimeout(() => { location.hash = h }, 60) }, h); await zz(300) }, foot = p => p.click('.barfoot .primary'), fill = async (p, o) => { for (const [k, v] of Object.entries(o)) await p.fill(`[data-key="${k}"]`, v) }
const write = async (p, id, t) => { await open(p, id); await fill(p, { note: t }); await foot(p); await zz(500) }, page = async (p, h) => { await go_(p, h); return text(p) }
const said = p => p.evaluate(() => (document.getElementById('toast') || document.getElementById('snack')).textContent), sheet = p => p.evaluate(() => document.getElementById('sheet').open ? document.getElementById('sheet').innerText.replace(/\s+/g, ' ') : ''), inSheet = (p, w) => p.locator('#sheet button', { hasText: w }).first().click()
const lines = (p, id) => p.evaluate(async id => { const n = (await import('/static/field/data.js')).note(id); return [...n.lines, ...n.unsorted].map(l => l.text) }, id)
const outbox = p => p.evaluate(async () => (await import('/static/field/data.js')).it.out.map(r => [r.kind, r.why || '']))
/** Everything a start of care needs before it can be signed, the way the app records it. */
const ready = (p, id) => p.evaluate(async id => { const d = await import('/static/field/data.js'), v = d.visit(id); if (!d.arrived(v)) { d.work(id).arrived = d.at(v, '07:00'); await d.post('arrive', id, { identified: true }, d.at(v, '07:00')) }
  if (v.scored && !d.work(id).scores && !v.scores) { const g = Object.fromEntries(Object.keys(v.scale.items).map(k => [k, 5])); d.work(id).scores = g; await d.post('scores', id, { items: g }) }
  for (let e; (e = d.note(id).left.find(l => ['empty', 'need'].includes(l.kind)));) await d.decide(id, 'not_done', e.kind === 'need' ? 'need' : e.section, 'Not today, she was too tired')
  for (let u; (u = d.note(id).unsorted[0]);) await d.decide(id, 'placed', `${u.n}:${u.from}`, 'narrative')
  await new Promise(r => setTimeout(r, 1100)); for (const s of d.note(id).sections) await d.opened(id, s.section); return d.note(id).left }, id)
const sign = async (p, id) => { await go_(p, 'SIGN/' + id); await foot(p); await zz(200); if (await sheet(p)) await p.click('#sheet .primary'); await zz(600) }
/** This device's drawer the way every phone kept it before step 12, and FAITH updated since. */
const toOld = async p => { await lock(p); await says(p, /Welcome back/)
  await p.evaluate(async () => { const done = r => new Promise((y, n) => { r.onsuccess = () => y(r.result); r.onerror = () => n(r.error) }), name = (await indexedDB.databases()).map(x => x.name).find(n => n.startsWith('faith|')), d = await done(indexedDB.open(name)), r = indexedDB.open('faith-EMP-001', 1); r.onupgradeneeded = () => { for (const s of ['meta', 'kv']) r.result.createObjectStore(s); r.result.createObjectStore('out', { autoIncrement: true }) }; const o = await done(r); for (const s of ['meta', 'kv', 'out']) { const S = d.transaction(s).objectStore(s), [k, x] = await Promise.all([done(S.getAllKeys()), done(S.getAll())]), tx = o.transaction(s, 'readwrite'); k.forEach((q, i) => { if (q !== 'holder' && q !== 'typed') s === 'out' ? tx.objectStore(s).add({ iv: x[i].iv, data: x[i].data }) : tx.objectStore(s).put(x[i], q) }); await new Promise(y => { tx.oncomplete = y }) } d.close(); o.close(); await done(indexedDB.deleteDatabase(name)); const w = JSON.parse(localStorage.faith_device); delete w.copy; localStorage.faith_device = JSON.stringify(w); localStorage.removeItem('faith_owners') }) }
/** She didn't know the old code, so she picked a new one. */
const newCode = async p => { await p.goto(p.url()); await p.reload(); await says(p, /FAITH was updated/); await tap(p, "I don't know that code"); await zz(200); await inSheet(p, 'Pick a new code'); await zz(300); await setCode(p, '730264'); await p.waitForSelector('.status') }
/** And then she remembered it. */
const bringOld = async (p, c = '481516') => { if (!await sheet(p)) { await go_(p, 'SYNC'); await tap(p, 'Open it with the old code'); await zz(200) } await p.fill('[data-key=oldCode]', c); await inSheet(p, 'Open it'); await zz(1500) }
// ---- Her desk
const desk = async () => { const c = await chromium.launchPersistentContext(S.phone + '-desk', { viewport: { width: 1280, height: 900 } }); c.setDefaultTimeout(20000); const q = await c.newPage(); q.on('pageerror', e => out.errors.push('desk ' + String(e).slice(0, 200))); await signIn(q, S.trial); return [c, q] }
const to = async (q, id, at_) => { await q.goto(`${at}/encounters/${id}/${at_}`); await q.waitForFunction(() => document.querySelector('#work button')); await zz(400) }, press = async (q, w, scope = '#work') => { await q.locator(`${scope} button`, { hasText: w }).first().click(); await zz(150) }
const idle = async q => { for (let i = 0; i < 100 && await q.evaluate(() => document.getElementById('work').hasAttribute('aria-busy')); i++) await zz(100); await zz(200); return said(q) }
/** Runs the step it was asked for, and says what happened. */
const run = async go => {
  const c = await start(S.phone, S.step === 'desk'), p = await c.newPage()
  try { await go[S.step](c, p) } catch (e) { out.stopped = String(e).slice(0, 700); out.at = await Promise.all(c.pages().map(async p => (await text(p).catch(() => '')).slice(0, 160))) }
  console.log(JSON.stringify({ cue: 'done', ...out })); await c.close(); process.exit(0)
}
module.exports = { chromium, cue, S, at, out, zz, text, says, kept, signIn, field, lock, setCode, code, waiting, note, state, sync, open, tap, run, start, begin, tablet, again, go_, foot, fill, write, page, said, sheet, inSheet, lines, outbox, ready, sign, toOld, newCode, bringOld, desk, to, press, idle }
