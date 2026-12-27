// HH-718. One phone and its tabs, open the whole time, while the office behind it runs a trial, clears it and goes to work, or while the signal, the phone's room or another tab gets in the way. The office's side is done by tests/test_step12_phone.py and test_step12_keeps.py.
const { cue, S, at, out, zz, text, says, kept, signIn, field, lock, setCode, code, waiting, note, state, sync, open, tap, run } = require('./phone_kit.cjs')
const NOTE = 'Wound on her left heel is open again, 3 cm.'

const go = {
  /** What's on it opens with the code while there's no signal, as it has to. With a signal it forgets, and the new agency's first nurse starts clean. */
  async forgets(c, p) {
    await signIn(p, S.trial); await field(p); await setCode(p); await p.waitForSelector('.status'); await sync(p); await p.evaluate(() => { location.hash = 'PATIENTS' }); await zz(600); out.sees = await text(p); await p.evaluate(() => navigator.serviceWorker.ready)
    const { nora } = await cue('clear'); await c.setOffline(true); await field(p); await code(p); await p.waitForSelector('.status'); await p.evaluate(() => { location.hash = 'PATIENTS' }); await zz(500); out.dark = await text(p)
    await c.setOffline(false); await says(p, /This device was cleared/); out.says = await text(p); out.kept = await kept(p); await p.reload(); await says(p, /Sign in first/); out.again = await text(p)
    await signIn(p, nora); await field(p); await says(p, /Lock this device/); out.hire = await text(p)
  },
  /** Tabs left open from the trial: one at work, one at the lock screen, and one that asked the office and got its answer late. None of them may touch what the new nurse writes. */
  async tabs(c, one) {
    await signIn(one, S.trial); await field(one); await setCode(one); await one.waitForSelector('.status'); await sync(one); const two = await c.newPage(); await field(two); await code(two); await two.waitForSelector('.status'); await lock(two); await says(two, /Welcome back/); await code(one); await one.waitForSelector('.status')
    const { nora, visit } = await cue('clear'); const slow = await c.newPage(); let answer; const asked = new Promise(y => { answer = y }); await slow.route('**/field/api/copy*', async r => { const x = await r.fetch(), body = await x.text(); await new Promise(y => answer({ body, let: y })); await r.fulfill({ response: x, body }) }); await field(slow); const late = await asked; out.told = late.body
    const p = await c.newPage(); await field(p); await says(p, /This device was cleared/); await says(one, /This device was cleared/); await says(two, /Sign in first/); out.awake = await text(one); out.kept = await kept(p)
    await signIn(p, nora); await field(p); await says(p, /Lock this device/); await setCode(p, '730264'); await p.waitForSelector('.status'); await sync(p); await c.setOffline(true); await note(p, visit, NOTE); out.wrote = await waiting(p); await c.setOffline(false); await c.route('**/field/api/sync', r => r.abort())
    late.let(); await says(slow, /Welcome back/); out.slow = await text(slow); await one.reload(); await says(one, /Welcome back/); await code(one, '481516'); await says(one, /That code didn't match/); await two.reload(); await says(two, /Welcome back/); out.after = await kept(p); out.still = await waiting(p)
    await c.unroute('**/field/api/sync'); out.sent = await sync(p); out.left = await waiting(p)
  },
  /** The one answer that says the trial is gone gets lost. The new nurse goes to work anyway, and the phone asks again the next time it opens. The trial's own page, never closed, gets nothing from the new agency and gives it nothing. */
  async lost(c, p) {
    await signIn(p, S.trial); await field(p); await setCode(p); await p.waitForSelector('.status'); await sync(p); const id = (await state(p)).visits[0]; await c.route('**/field/api/sync', r => r.abort()); await note(p, id, 'A practice note about Ruth Ellingsworth'); out.practice = await waiting(p); const { nora, visit } = await cue('clear'); await c.unroute('**/field/api/sync')
    let lose = true; await c.route('**/field/api/copy*', r => lose ? r.abort() : r.continue()); const two = await c.newPage(); await signIn(two, nora); out.open = await sync(p); out.stays = await waiting(p)
    out.refused = await p.evaluate(async () => { const l = JSON.parse(localStorage.getItem('faith_device')), h = { 'X-Faith-Copy': l.copy }; return [(await fetch('/field/api/pack', { headers: h })).status, (await fetch('/field/api/chart/MU-0001', { headers: h })).status, (await fetch('/field/api/pack')).status] })
    await field(two); await says(two, /Lock this device/); await setCode(two, '730264'); await two.waitForSelector('.status'); await sync(two); await c.setOffline(true); await note(two, visit, NOTE); out.both = await kept(two); await c.setOffline(false); lose = false; await two.reload(); await says(two, /never reached the office/); out.asks = await text(two); await tap(two, 'Decide later'); await says(two, /Welcome back/); out.later = await text(two)
    await two.reload(); await says(two, /never reached the office/); await tap(two, 'Erase it'); await says(two, /Erase it for good/); await two.click('#sheet .primary'); await says(two, /This device was cleared/); await says(p, /This device was cleared|never reached the office/); await p.reload(); await says(p, /Welcome back/); out.other = await text(p); await two.reload(); await says(two, /Welcome back/); out.kept = await kept(two)
    await code(two, '730264'); await two.waitForSelector('.status'); await sync(two); out.left = await waiting(two)
  },
  /** Two agencies at one address, one after the other. The second one's trial is cleared while the first one's nurse still has a note here that never went. */
  async shared(c, p) {
    await signIn(p, S.nora); await field(p); await setCode(p, '730264'); await p.waitForSelector('.status'); await sync(p); await c.setOffline(true); await note(p, S.visit, NOTE); await lock(p); await says(p, /Welcome back/); await c.setOffline(false); const { trial } = await cue('second')
    await signIn(p, trial); await field(p); await says(p, /Lock this device/); await setCode(p); await p.waitForSelector('.status'); await sync(p); out.two = await kept(p); await cue('clear second')
    await field(p); await says(p, /This device was cleared/); out.says = await text(p); out.kept = await kept(p); await cue('first'); await signIn(p, S.nora); await field(p); await says(p, /Welcome back/); await code(p, '730264'); await p.waitForSelector('.status'); out.back = await sync(p); out.left = await waiting(p)
  },
  /** Two tabs on "Lock this device" at once: the second code can't shut out what the first one locked. And a tab that won't let go of the trial is said out loud. */
  async codes(c, p) {
    await signIn(p, S.trial); await field(p); await says(p, /Lock this device/); const two = await c.newPage(); await field(two); await says(two, /Lock this device/); await setCode(p); await p.waitForSelector('.status'); await setCode(two, '730264'); await says(two, /Welcome back/); await code(two); await two.waitForSelector('.status'); out.same = true
    const held = await c.newPage(); await held.goto(at + '/static/symbol.svg').catch(() => {}); await held.goto(at + '/sign-in'); await held.evaluate(async () => { const n = (await indexedDB.databases()).map(x => x.name).find(n => n.startsWith('faith|')); window.held = await new Promise(y => { const r = indexedDB.open(n); r.onsuccess = () => y(r.result) }) })
    await cue('clear'); await p.reload(); await says(p, /This device was cleared/); out.holds = await text(p); await held.close(); await zz(500); await p.reload(); await says(p, /This device was cleared|Sign in first/); out.then = await text(p); out.kept = await kept(p)
  },
  /** A visit left open at a desk. */
  async desk(c, p) {
    await signIn(p, S.trial); await p.goto(at + '/field'); await setCode(p); await p.waitForSelector('.status'); await sync(p); const id = (await state(p)).visits[0]; await lock(p); out.id = id; const w = await c.newPage(); await w.setViewportSize({ width: 1400, height: 900 }); await w.goto(at + `/encounters/${id}/assessment`); for (let i = 0; i < 300 && !(await state(w)).visits.length; i++) await zz(100); out.before = (await state(w)).visits
    const { nora } = await cue('clear'); const n = await c.newPage(); await signIn(n, nora); out.desk = await sync(w); out.shows = await text(w)
    out.drawers = (await kept(w)).drawers.length
  },
  /** The trial is cleared while something written on this phone never got to the office. It's counted without a code, read with one, and erased only when somebody says so. */
  async unsent(c, p) {
    await signIn(p, S.trial); await field(p); await setCode(p); await p.waitForSelector('.status'); await sync(p); const id = (await state(p)).visits[0]; await c.setOffline(true); await note(p, id, NOTE); await lock(p); await says(p, /Welcome back/); const { nora } = await cue('clear'); await c.setOffline(false)
    await p.reload(); await says(p, /never reached the office/); out.asks = await text(p); await tap(p, 'Decide later'); await says(p, /Sign in first/); await p.reload(); await says(p, /never reached the office/); out.kept = await kept(p)
    await tap(p, 'Read it first'); await says(p, /The code/); await code(p, '730264'); await says(p, /didn't match/); await code(p); await says(p, /What never got there/); out.reads = await text(p); await tap(p, 'Erase it'); await says(p, /Erase it for good/); await p.click('#sheet .primary'); await says(p, /This device was cleared/); out.ends = await text(p); out.gone = await kept(p)
    await signIn(p, nora); await field(p); await says(p, /Lock this device/); out.next = await text(p)
  },
  /** The signal drops half way through an answer. That's no answer: her day and her words stay, and she can still get in. A day that was spoiled before this was fixed is asked for again. */
  async cut(c, p) {
    await signIn(p, S.trial); await field(p); await setCode(p); await p.waitForSelector('.status'); await sync(p); const id = (await state(p)).visits[0]; await open(p, id); await p.fill('[data-key=note]', 'Half typed: she fell on Tuesday'); await zz(700)
    const half = re => c.route(re, async r => { const x = await r.fetch(), b = await x.text(); out.cuts = (out.cuts || 0) + 1; await r.fulfill({ status: 200, contentType: 'application/json', body: b.slice(0, b.length >> 1) }) })
    await half('**/field/api/pack*'); out.pack = await sync(p); await c.unroute('**/field/api/pack*'); await half('**/field/api/me'); out.me = await sync(p); await p.reload(); await zz(800); out.opens = await text(p); await code(p); await p.waitForSelector('.status'); await open(p, id); out.box = await p.inputValue('[data-key=note]'); await c.unroute('**/field/api/me')
    await p.evaluate(async () => { const s = await import('/static/field/store.js'); await s.write({ pack: {} }) }); await half('**/field/api/pack*'); await lock(p); await says(p, /Welcome back/); await code(p); await says(p, /Your day didn't come down/); await c.unroute('**/field/api/pack*'); await tap(p, 'Try again'); await p.waitForSelector('.status'); out.day = (await state(p)).visits; await open(p, id); out.still = await p.inputValue('[data-key=note]')
  },
  /** The phone is full. Nothing shows as saved that isn't, her words stay in the box, even through the lock, and they go once there's room. */
  async full(c, p) {
    await signIn(p, S.trial); await field(p); await setCode(p); await p.waitForSelector('.status'); await sync(p); const id = (await state(p)).visits[0]; await c.setOffline(true); await open(p, id)
    await p.evaluate(() => { const T = IDBDatabase.prototype.transaction; window.fullUp = true; IDBDatabase.prototype.transaction = function (s, m, o) { const t = T.call(this, s, m, o); if (m === 'readwrite' && window.fullUp) queueMicrotask(() => { try { t.abort() } catch {} }); return t } })
    await p.fill('[data-key=note]', NOTE); await p.click('.barfoot .primary'); await says(p, /That isn't saved/); out.told = await text(p); await p.click('#sheet .primary'); out.page = await text(p); out.box = await p.inputValue('[data-key=note]'); out.waits = await waiting(p)
    await lock(p); await says(p, /Welcome back/); await code(p); await p.waitForSelector('.status'); await open(p, id); out.after_lock = await p.inputValue('[data-key=note]')
    await p.evaluate(() => { window.fullUp = false }); await p.click('.barfoot .primary'); await says(p, /Saved on this device/); out.saved = await text(p); await p.fill('[data-key=note]', 'Water pill not taken since Friday.'); await p.click('.barfoot .primary'); await zz(500); out.two = await waiting(p); await c.setOffline(false); out.sent = await sync(p); out.left = await waiting(p)
    await p.evaluate(() => { window.fullUp = true }); await p.fill('[data-key=note]', 'One more line'); await zz(600); await p.evaluate(() => { document.dispatchEvent(new Event('faith:out')) }); await says(p, /Sign out anyway/); await p.click('#sheet .primary'); await p.waitForURL('**/sign-in'); out.out = true
  },
  /** Two tabs, one nurse. The one she opens last has everything, and one that was asleep can't put its old copy back. */
  async twins(c, p) {
    await signIn(p, S.trial); await field(p); await setCode(p); await p.waitForSelector('.status'); await sync(p); const id = (await state(p)).visits[0]; await c.setOffline(true); await open(p, id); await p.fill('[data-key=note]', NOTE); await p.click('.barfoot .primary'); await says(p, /Saved on this device/); await p.fill('[data-key=note]', 'and she says it hur')
    const two = await c.newPage(); await two.goto(at + '/sign-in').catch(() => {}); await c.route('**/field/api/sync', r => r.abort()); await c.setOffline(false); await field(two); await code(two); await two.waitForSelector('.status'); await says(p, /open in another tab/); out.first = await text(p); await open(two, id); out.second = await text(two); out.box = await two.inputValue('[data-key=note]')
    const x = await c.newCDPSession(two); await two.evaluate(() => { window.woke = 0; document.addEventListener('resume', () => { window.woke++ }) }); await x.send('Page.setWebLifecycleState', { state: 'frozen' }); await p.bringToFront(); await code(p); await p.waitForSelector('.status'); await open(p, id); await p.fill('[data-key=note]', 'Water pill not taken since Friday.'); await p.click('.barfoot .primary'); await zz(700); out.wrote = await waiting(p)
    await x.send('Page.setWebLifecycleState', { state: 'active' }); await two.bringToFront(); await two.evaluate(async () => { const d = await import('/static/field/data.js'); await d.flush().catch(() => {}) }); await says(two, /open in another tab/); await p.bringToFront(); await p.reload(); await says(p, /Welcome back/); await code(p); await p.waitForSelector('.status'); await open(p, id); out.shows = await text(p)
    await c.unroute('**/field/api/sync'); out.sent = await sync(p); out.left = await waiting(p); out.versions = await p.evaluate(async () => { const d = await import('/static/field/data.js'); return d.visits()[0].versions.map(v => v.entries.length) })
  },
  /** One phone, two people. One's drawer never fills with the other's patients. */
  async stranger(c, p) {
    await signIn(p, S.trial); await field(p); await says(p, /Lock this device/); out.first = await text(p); const two = await c.newPage(); await two.goto(at + '/more'); await two.evaluate(async () => { const f = new FormData(); f.set('csrf', document.querySelector('[name=csrf]').value); await fetch('/sign-out', { method: 'POST', body: f }) }); await signIn(two, S.other)
    await setCode(p); await p.waitForFunction(n => document.body.innerText.includes(n) && /Lock this device/.test(document.body.innerText), S.names[1]); out.then = await text(p); out.kept = await kept(p); await setCode(p); await p.waitForSelector('.status'); await sync(p); await two.goto(at + '/more'); await two.evaluate(async () => { const f = new FormData(); f.set('csrf', document.querySelector('[name=csrf]').value); await fetch('/sign-out', { method: 'POST', body: f }) }); await signIn(two, S.trial)
    out.pull = await p.evaluate(async () => { const d = await import('/static/field/data.js'), was = d.it.pack.me.id; let says = ''; try { await d.pull() } catch (e) { says = e.message } return [was, says, d.it.pack.me.id, d.it.me.id] })
  },
  /** The browser throws out everything FAITH kept while she's charting. What's on the page stays, it's said, and it goes to the office from there. Then the other way: the phone only shut the drawer while the app slept. */
  async thrown(c, p) {
    await p.addInitScript(() => { const o = IDBFactory.prototype.open; window.dbs = []; IDBFactory.prototype.open = function (...a) { const r = o.apply(this, a); r.addEventListener('success', () => window.dbs.push(r.result)); return r } })
    await signIn(p, S.trial); await field(p); await setCode(p); await p.waitForSelector('.status'); await sync(p); const id = (await state(p)).visits[0]; await c.setOffline(true); await open(p, id); await p.evaluate(() => { const d = window.dbs.at(-1); d.close(); d.dispatchEvent(new Event('close')) }); await p.fill('[data-key=note]', 'She slept two hours'); await p.click('.barfoot .primary'); await says(p, /Saved on this device/); out.slept = await waiting(p)
    const x = await c.newCDPSession(p); await p.fill('[data-key=note]', NOTE); await zz(600); await x.send('Storage.clearDataForOrigin', { origin: at, storageTypes: 'indexeddb,local_storage' }); await says(p, /Keep this page open/); out.told = await text(p); await p.click('#sheet .primary'); out.box = await p.inputValue('[data-key=note]'); await p.click('.barfoot .primary'); await says(p, /on this page and nowhere else/); out.page = await text(p)
    await lock(p); await says(p, /Welcome back/); await code(p, '730264'); await says(p, /didn't match/); await code(p); await p.waitForSelector('.status'); await c.setOffline(false); out.sent = await sync(p); out.left = await waiting(p)
  },
}
run(go)
