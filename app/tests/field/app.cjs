// The phone app in a real browser, with a real office behind it that can be switched off.
//   node app.cjs SCENARIO setup.json      setup: { app, python, agency, port, password, people, lines, out }
// Leaves result.json at the end: what each device believes it did. The test compares that with the office's own records.
const { chromium } = require('playwright'), fs = require('fs'), path = require('path'), { spawn, execFileSync } = require('child_process')
const S = JSON.parse(fs.readFileSync(process.argv[3])), at = `http://localhost:${S.port}`, CODE = '481516', wait = (ms) => new Promise((r) => setTimeout(r, ms)), seen = { errors: [], external: [] }
let office
async function open() { office = spawn(S.python, ['-m', 'faith.serve'], { cwd: S.app, env: { ...process.env, FAITH_AGENCY: S.agency, PORT: String(S.port), FAITH_HTTP: '1' }, stdio: 'ignore' }); for (let i = 0; i < 80; i++) { try { if ((await fetch(at + '/sign-in')).ok) return } catch {} await wait(150) } throw new Error('the office never opened') }
async function close() { const p = office; office = null; if (p) { p.kill('SIGKILL'); await new Promise((r) => p.once('exit', r)) } }

class Device {          // one browser with its own disk
  constructor(login, name = login, size = [390, 844]) { this.login = login; this.name = name; this.size = size; this.dir = path.join(S.out, 'disk-' + name) }
  async start(init) {
    this.c = await chromium.launchPersistentContext(this.dir, { viewport: { width: this.size[0], height: this.size[1] }, hasTouch: true, isMobile: true, permissions: ['clipboard-read', 'clipboard-write'] }); if (init) await this.c.addInitScript(init)
    this.p = this.c.pages()[0] || await this.c.newPage(); this.p.setDefaultTimeout(60000); this.p.on('pageerror', (e) => seen.errors.push(`${this.name}: ${String(e.stack || e).slice(0, 420)}`)); this.p.on('request', (r) => { if (!r.url().startsWith(at) && !/^(blob|data|about):/.test(r.url())) seen.external.push(r.url()) }); return this
  }
  async signIn() { const p = this.p; await p.goto(at + '/sign-in'); await p.fill('[name=login]', this.login); await p.fill('[name=password]', S.password); await Promise.all([p.waitForNavigation(), p.click('form button:not([type=button])')]); await p.goto(at + '/field'); await p.fill('[data-key=code]', CODE); await p.fill('[data-key=code2]', CODE); await p.click('.gate .action.primary'); await p.waitForSelector('.status'); await p.evaluate(() => navigator.serviceWorker.ready.then(() => 1)); await this.settled(); return this }
  async unlock(code = CODE) { await this.p.goto(at + '/field'); await this.p.fill('[data-key=code]', code); await this.p.click('.gate .action.primary'); await this.p.waitForSelector('.status'); return this }
  /** Until the office has everything this device can send. */
  async settled() { for (let i = 0; i < 400; i++) { if (await this.run((x, { d }) => !d.it.busy && d.it.link === 'online' && !d.it.out.some((r) => !r.why))) return; await wait(150) } throw new Error(this.name + ' never settled: ' + JSON.stringify(await this.run((x, { d }) => [d.it.busy, d.it.link, d.it.why, d.it.out.length]))) }
  /** Pulls the plug: the browser is killed where it stands, with no chance to save. */
  async die() { const mine = execFileSync('pgrep', ['-f', '--', `--user-data-dir=${this.dir}`]).toString().trim().split('\n'); for (const n of mine) try { process.kill(+n, 'SIGKILL') } catch {} await this.c.close().catch(() => {}); for (const f of ['SingletonLock', 'SingletonCookie', 'SingletonSocket']) fs.rmSync(path.join(this.dir, f), { force: true }) }
  async stop() { await this.c.close() }
  run(f, x) { return this.p.evaluate(`(async (x) => { const d = await import('/static/field/data.js'), k = await import('/static/field/kit.js'), v = await import('/static/field/visit.js'), s = await import('/static/field/store.js'); return (${f})(x, { d, k, v, s }) })(${JSON.stringify(x ?? null)})`) }
  go(h) { return this.p.evaluate((h) => { location.hash = h }, h).then(() => wait(120)) }
}
/** A whole visit through the same functions the buttons call: arrive, say it, answer what's asked, open every part, leave, sign. */
const DO = async ({ id, lines, minute }, { d }) => {
  const v = d.visit(id), t = (m) => `${d.it.pack.now.slice(0, 11)}${String(8 + Math.floor((minute + m) / 60)).padStart(2, '0')}:${String((minute + m) % 60).padStart(2, '0')}:00`; if (!v.may_open) return { id, shut: v.why_not }
  d.work(id).arrived = t(0); await d.post('arrive', id, {}, t(0)); if (v.scored) { const g = Object.fromEntries(Object.keys(v.scale.items).map((k) => [k, 4])); d.work(id).scores = g; await d.post('scores', id, { items: g }) }
  for (const s of lines[v.discipline] || lines.SN) await d.enter(id, s)
  for (let i = 0; i < 12; i++) { const n = d.note(id), q = n.questions[0], two = n.two[0]; if (!q && !two) break; if (two) await d.choose(id, two, two.values[0]); else await d.decide(id, 'not_done', q.section, q.section === 'interventions' && n.lines.some((y) => y.section === q.section) ? 'No skilled need today' : 'Not needed today') }
  for (const u of d.note(id).unsorted) await d.decide(id, 'placed', `${u.n}:${u.from}`, 'narrative')
  for (const s of d.note(id).sections) await d.opened(id, s.section); d.work(id).left = t(35); await d.post('leave', id, {}, t(35)); await d.sign(id)
  const w = d.work(id); return { id, patient: v.patient, arrived: t(0), left: t(35), entries: w.entries.map((e) => ({ uid: e.uid, at: e.at, text: e.text })), version: w.base, lines: d.note(id).lines.map((l) => [l.section, l.text]), left_over: d.note(id).questions.length }
}
const each = async (list, n, f) => { const q = [...list], out = []; await Promise.all(Array.from({ length: n }, async () => { while (q.length) out.push(await f(q.shift())) })); return out }

const SCENARIOS = {
  /** HH-642. Everybody loads their day, the signal goes, every device is killed twice in the middle of the day, and then the signal comes back. */
  async offline() {
    await open(); const all = await each(S.people, 4, async (login) => { const dev = await new Device(login).start(); await dev.signIn(); const ids = await dev.run((x, { d }) => d.visits().filter((v) => v.date === d.today()).map((v) => v.id)); await dev.stop(); return { dev, ids, did: [], waited: [] } }); await close()
    await each(all, 4, async (o) => {
      const cut = [Math.ceil(o.ids.length / 3), Math.ceil(o.ids.length * 2 / 3)]; await (await o.dev.start()).unlock()
      for (const [i, id] of o.ids.entries()) {
        if (cut.includes(i)) { await o.dev.run(async (x, { d }) => { const v = d.visits().find((y) => y.may_open); if (v) { k_: d.work(v.id).box.note = 'Half a sentence when the battery'; await d.flush() } }); await o.dev.die(); await (await o.dev.start()).unlock(); o.half = await o.dev.run((x, { d }) => Object.values(d.it.works).some((w) => w.box.note === 'Half a sentence when the battery')); await o.dev.run(async (x, { d }) => { for (const w of Object.values(d.it.works)) delete w.box.note; await d.flush() }) }
        o.did.push(await o.dev.run(DO, { id, lines: S.lines, minute: i * 45 })) }
      if (o.ids.length < 2) { await o.dev.die(); await (await o.dev.start()).unlock(); o.half = true }
      o.waited = await o.dev.run((x, { d }) => ({ n: d.it.out.length, link: d.it.link, says: document.querySelector('.status').textContent })) ; await o.dev.stop()
    })
    await open(); await each(all, 4, async (o) => { await (await o.dev.start()).unlock(); await o.dev.run((x, { d }) => d.sync(true)); await o.dev.settled(); o.refused = await o.dev.run((x, { d }) => d.it.out.map((r) => [r.kind, r.visit, r.why])); await o.dev.run((x, { d }) => d.sync(true)); await o.dev.stop() }); await close()
    return all.map(({ dev, ids, did, waited, refused, half }) => ({ login: dev.login, ids, did, waited, refused, half }))
  },
  /** HH-643. One clinician, two devices, both with no signal, the same visit. Then both come back, and the clinician picks on the screen. */
  async two() {
    await open(); const [a, b] = [await new Device(S.people[0], 'phone').start(), await new Device(S.people[0], 'tablet', [820, 1180]).start()]; await a.signIn(); await b.signIn(); const id = await a.run((x, { d }) => d.visits().find((v) => v.may_open && !v.scored && v.date === d.today() && !d.arrived(v)).id); await close()
    const one = await a.run(DO, { id, lines: S.lines, minute: 0 }), two = await b.run(DO, { id, lines: { ...S.lines, SN: S.other, PT: S.other, OT: S.other, ST: S.other, MSW: S.other, AIDE: S.other }, minute: 0 }); await open()
    for (const x of [a, b, a]) { await x.run((y, { d }) => d.sync(true)); await x.settled() } await a.go('RECONNECT/' + id); const shown = await a.p.textContent('.content'); for (const [w, h] of [[390, 844], [820, 1180], [1180, 820]]) { await a.p.setViewportSize({ width: w, height: h }); await wait(150); const more = await a.p.evaluate(() => { const c = document.querySelector('.content'); return c.scrollHeight - c.clientHeight }); if (more > 0) await a.p.setViewportSize({ width: w, height: h + more }); await wait(100); await a.p.screenshot({ path: path.join(S.out, `RECONNECT-${w}.png`) }) } await a.p.setViewportSize({ width: 390, height: 844 }); await a.p.locator('.content .choice button', { hasText: 'Another device' }).click(); await a.p.click('.barfoot .action.primary'); await a.p.waitForFunction(() => location.hash.startsWith('#CL08')); await a.settled(); const after = await a.run((x, { d }) => d.note(x).lines.map((l) => l.text).join('. '), id)
    const heads = await a.run((x, { d }) => d.visit(x).heads, id), all = await a.run((x, { d }) => d.visit(x).versions.map((v) => v.id), id); await a.stop(); await b.stop(); await close(); return { id, one, two, shown, heads, all, after }
  },
  /** HH-644. A visit open for an hour by the device's own clock, the microphone never touched. Then dictation by its button, on a stand-in for the device's own speech. */
  async quiet() {
    await open(); const x = await new Device(S.people[0]).start(() => {
      window.heard = { mic: 0, recorder: 0, audio: 0, started: 0, stopped: 0, live: 0, local: [] }; Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false })
      const md = navigator.mediaDevices; if (md) for (const k of ['getUserMedia', 'getDisplayMedia']) md[k] = async () => { window.heard.mic++; throw new Error('no') }
      window.MediaRecorder = class { constructor() { window.heard.recorder++ } }; for (const k of ['AudioContext', 'webkitAudioContext', 'OfflineAudioContext']) window[k] = class { constructor() { window.heard.audio++ } }
      window.SpeechRecognition = window.webkitSpeechRecognition = class extends EventTarget { static async available(o) { return o.processLocally ? 'available' : 'unavailable' } start() { window.heard.started++; window.heard.live++; window.heard.local.push(this.processLocally); window.mic = this; this.onstart?.() } stop() { this.end() } abort() { this.end() } end() { if (!this.over) { this.over = true; window.heard.stopped++; window.heard.live--; this.onend?.() } } say(t) { this.onresult?.({ resultIndex: 0, results: [Object.assign([{ transcript: t }], { isFinal: true })] }) } }
    }); await x.signIn(); const id = await x.run((y, { d }) => d.visits().find((v) => v.may_open && v.type !== 'AIDE' && !d.arrived(v)).id)
    await x.run(async (y, { d }) => { d.work(y).arrived = d.now(); await d.post('arrive', y) }, id); const t0 = await x.p.evaluate(() => Date.now()); await x.p.clock.install(); for (const h of ['VISIT', 'VITALS', 'ASSESS', 'CL08']) { await x.go(`${h}/${id}`); await x.p.clock.runFor(16 * 60e3); await x.p.mouse.move(10, 10) ; if (await x.p.locator('.gate input').count()) { await x.p.fill('[data-key=code]', CODE); await x.p.click('.gate .action.primary'); await x.p.waitForSelector('.status') } } const hour = await x.p.evaluate((t0) => ({ ...window.heard, minutes: (Date.now() - t0) / 60e3 }), t0)
    await x.go('CL08/' + id); await x.p.evaluate(() => document.querySelector('.mic')?.click()); await x.p.clock.runFor(300).catch(() => {}); const on = await x.p.evaluate(() => ({ live: window.heard.live, says: document.querySelector('.mic')?.textContent, on: document.querySelector('.mic')?.classList.contains('on') })); await x.p.evaluate(() => window.mic?.say('Lungs clear')); await x.p.evaluate(() => document.querySelector('.mic')?.click()); await x.p.clock.runFor(300).catch(() => {})
    const off = await x.p.evaluate(() => ({ ...window.heard, on: document.querySelector('.mic')?.classList.contains('on'), box: document.querySelector('[data-key=note]')?.value })); await x.p.evaluate(() => document.querySelector('.mic')?.click()); await x.p.clock.runFor(300).catch(() => {}); await x.go('FD01'); await x.p.clock.runFor(300).catch(() => {}); const left = await x.p.evaluate(() => window.heard.live); await x.stop(); await close(); return { hour, on, off, left }
  },
  /** Every screen at one size, every button on it, one at a time from a fresh start of that screen. Each has to do something a person can see. */
  async buttons() {
    await open(); const x = await new Device(S.people[0], 'b' + S.size[0], S.size).start(); await x.signIn(); const p = x.p, dead = [], ids = {}; let pressed = 0
    const [v, pid] = await x.run((y, { d }) => { const v = d.visits().find((v) => v.may_open && (!y || v.type === y)); return [v.id, v.patient] }, S.type || null); await x.run(async (y, { d }) => { const w = d.work(y); if (!d.arrived(d.visit(y))) { w.arrived = d.now(); await d.post('arrive', y) } if (!w.entries.length) { await d.enter(y, 'Lungs clear. Changed the dressing on the right heel'); await d.enter(y, 'Blood pressure 138/76, no wait, 128/76') } }, v)
    let left = null, went = {}; p.on('request', (r) => { if (r.isNavigationRequest() && r.frame() === p.mainFrame()) left = r })          // a button that opens a page at the office
    const screens = await x.run((y, { d, k }) => Object.keys(k.views)), where = await x.run((y, { d }) => ({ msg: d.it.pack.inbox.find((i) => i.kind === 'message')?.id, bad: d.it.pack.inbox.find((i) => i.kind === 'mismatch')?.id }))
    await x.go('ASSESS/' + v); const boxes = await p.textContent('.content')          // what was said into the note has to show beside the empty boxes
    const LOOK = () => { const s = document.querySelector('#sheet'); return JSON.stringify([location.href, document.querySelector('#app').innerHTML, s.open, s.innerHTML, document.querySelector('#toast').textContent, document.documentElement.style.fontSize]) }
    for (const id of screens) {
      if (S.only && !S.only.includes(id)) continue; const arg = ['FD01', 'WEEK', 'PATIENTS', 'INBOX', 'MORE', 'INDEX', 'SYNC'].includes(id) ? '' : id === 'THREAD' ? where.msg : id === 'CONFLICT' ? where.bad : id === 'SECT' ? v + '/assessment' : id.startsWith('CL') && !['CL08', 'CL12'].includes(id) ? pid : v, home = id + (arg ? '/' + arg : ''); ids[id] = 0
      const fresh = async () => { await p.evaluate(() => { document.querySelector('#sheet').close(); location.hash = 'FD01' }); await wait(25); await p.evaluate((h) => { location.hash = h; document.querySelector('#toast').textContent = '' }, home); await wait(40) }
      await x.run((y, { d }) => d.it.paused && d.pause(false)); await fresh(); const n = await p.evaluate(() => [...document.querySelectorAll('#app button,#app a')].filter((b) => b.offsetParent && !b.closest('.top,.side,.aside,nav')).length), wide = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth); if (wide > 0) dead.push([id, 'wider than the screen by ' + wide])
      const small = await p.evaluate(() => [...document.querySelectorAll('#app button')].filter((b) => b.offsetParent && (b.getBoundingClientRect().height < 43.5 || b.getBoundingClientRect().width < 43.5)).map((b) => (b.getAttribute('aria-label') || b.textContent).slice(0, 30))); if (small.length) dead.push([id, 'too small to tap: ' + small.join(', ')])
      for (let i = 0; i < n; i++) {
        if (i) await fresh(); const press = (i) => { const b = [...document.querySelectorAll('#app button,#app a')].filter((b) => b.offsetParent && !b.closest('.top,.side,.aside,nav'))[i]; if (!b || b.disabled) return null; const t = (b.getAttribute('aria-label') || b.textContent).trim().slice(0, 50), on = b.classList.contains('active'); if (/Sign out|made-up clock/.test(t)) return [t, true]; b.click(); return [t, on] }
        const was = await p.evaluate(LOOK), r = (left = null, await p.evaluate(press, i)); if (!r) continue; await wait(40); if (left) { const to = await left.response(); await p.waitForURL((u) => u.pathname !== '/field'); went[r[0]] = [new URL(left.url()).pathname, to.status()]; if (to.status() !== 200) dead.push([id, `${r[0]} answered ${to.status()}`]); pressed++; ids[id]++; await x.unlock(); continue } let now = await p.evaluate(LOOK).catch(() => 'gone'); if (now === was && !r[1]) { await wait(500); now = await p.evaluate(LOOK).catch(() => 'gone') } pressed++; ids[id]++
        if (now === was && !r[1]) dead.push([id, r[0]]); if (await p.locator('.gate').count()) { await p.fill('[data-key=code]', CODE); await p.click('.gate .action.primary'); await p.waitForSelector('.status') }
        const inner = await p.evaluate(() => document.querySelector('#sheet').open ? [...document.querySelectorAll('#sheet button')].length : 0); for (let j = 0; j < inner; j++) { if (j) { await fresh(); await p.evaluate(press, i); await wait(40) } const w2 = await p.evaluate(LOOK), t2 = await p.evaluate((j) => { const b = document.querySelectorAll('#sheet button')[j]; if (!b) return null; const t = (b.getAttribute('aria-label') || b.textContent).trim(); if (/^Sign( out| in)?$|Sign the correction/.test(t)) return ''; b.click(); return t }, j); if (!t2) continue; await wait(60); if (await p.evaluate(LOOK) === w2) { await wait(500); if (await p.evaluate(LOOK) === w2) dead.push([id, `${r[0]} > ${t2.slice(0, 40)}`]) } pressed++ }
      }
    } await x.stop(); await close(); return { dead, pressed, ids, screens, boxes, went }
  },
  /** The desktop half. One visit done from start to signature on the screens themselves, then every button on every one of them, one at a time from a fresh page. */
  async desk() {
    await open(); const b = await chromium.launch(), c = await b.newContext({ viewport: { width: 1440, height: 900 } }), p = await c.newPage(), dead = [], ids = {}; let pressed = 0; p.setDefaultTimeout(30000)
    // Capture each plain-text write in this page only, including during the button sweep.
    await p.addInitScript(() => {
      Object.defineProperty(navigator, 'clipboard', { value: { writeText: async text => {
        if (window.denyCopy) throw new DOMException('Clipboard blocked', 'NotAllowedError')
        window.copies.push(text)
      } } })
      window.copies = []
      document.execCommand = () => false
    })
    p.on('pageerror', (e) => seen.errors.push(String(e.stack || e).slice(0, 420))); p.on('request', (r) => { if (!r.url().startsWith(at) && !/^(data|blob|about):/.test(r.url())) seen.external.push(r.url()) }); p.on('response', (r) => { if (r.status() >= 400) seen.errors.push(`${r.status()} ${r.url()}`) })
    await p.goto(at + '/sign-in'); await p.fill('[name=login]', S.people[0]); await p.fill('[name=password]', S.password); await Promise.all([p.waitForNavigation(), p.click('form button:not([type=button])')])
    const quiet = async () => { for (let i = 0; i < 300; i++) { if (await p.evaluate(() => { const e = document.getElementById('work'); return document.readyState === 'complete' && (!e || (!e.hasAttribute('aria-busy') && !/Opening the visit/.test(e.textContent))) }).catch(() => false)) return; await wait(60) } throw new Error('never settled: ' + p.url()) }
    const go = async (u) => { await p.goto(at + u); await quiet() }, press = async (t, where = 'main') => { await p.locator(`${where} button:visible`).filter({ hasText: t }).first().click(); await wait(60); await quiet() }, fill = (k, v) => p.locator(['id', 'name', 'data-key'].map((a) => `[${a}="${k}"]:visible`).join()).first().fill(v)
    const V = `/encounters/${S.visit}`; const did = {}
    const copyVitals = async (deny = false) => {
      const button = p.locator('[data-copy-section="vital_signs"]')
      const shown = await p.locator('.adp-quick').filter({ has: button }).locator('.adp-copy').innerText()
      await p.evaluate(block => { window.copies = []; window.denyCopy = block }, deny)
      await button.click()
      await p.waitForFunction(msg => document.querySelector('#toast,#snack')?.textContent.includes(msg), deny ? 'Copy manually' : 'Copied')
      return p.evaluate(async shown => {
        const { d, v, x } = await import('/static/desk/work.js'), { places } = await import('/static/field/visit.js')
        return { shown, writes: window.copies, selected: getSelection().toString(), signed: !!d.standing(v()).signed, placed: places(x()).some(y => y.on) }
      }, shown)
    }
    if (S.whole) {
      await go(V + '/overview'); await press('Record arrival'); await fill('when', S.arrived); await p.locator('#who').check(); await press('Record arrival', '#sheet')
      await go(V + '/vitals'); for (const [k, v] of Object.entries(S.signs)) await fill(k, v); await press('Save readings'); await go(V + '/assessment'); await press('Improved'); await fill('report', S.report); await fill('observed', S.observed); await press('Save assessment')
      await go(V + '/note'); await fill('narrative', S.narrative); await press('Save draft'); await go(V + '/closeout'); await press('Patient signed'); await press('Save', '.ev-panel'); await fill('departure', S.left); await press('Review departure'); await press('Record departure', '#sheet')
      await go(V + '/adapt/dictate'); await fill('say', S.said); await press('Review & sign', '#work nav')
      did.unsaved = await p.locator('#work').innerText()
      did.unsavedCopies = await p.locator('#work [data-copy-section]').count()
      await press('Resume unsaved entry'); did.resumed = await p.locator('[data-key=say]').inputValue()
      await press('Add to the note')
      for (let i = 0; i < 12; i++) { await go(V + '/adapt/questions'); const a = p.locator('main textarea:visible'); if (!await a.count()) { const two = p.locator('main .adp-split button:visible').filter({ hasText: /^\s*\d/ }); if (!await two.count()) break; await two.first().click(); await quiet(); continue } await a.fill(S.answer); await press('Add to draft') }
      await go(V + '/adapt/review')
      did.before = await p.locator('main').innerText()
      did.boxes = await p.locator('.adp-quick').count()
      for (let i = 0; i < 20; i++) {
        const unopened = p.locator('.adp-quick [data-copy-section]', { hasText: 'Open & copy' })
        if (!await unopened.count()) break
        const before = await unopened.count()
        await unopened.first().click()
        await p.waitForFunction(n => [...document.querySelectorAll('.adp-quick [data-copy-section]')].filter(b => b.textContent.includes('Open & copy')).length === n - 1, before)
      }
      did.openedHere = await p.evaluate(() => [location.pathname, window.copies.length])
      did.ready = await p.locator('#work').innerText()
      await wait(900)
      await quiet()
      await press('Sections', '#work nav'); await press('Vital signs', '.adp-list')
      did.sectionCopy = await copyVitals()
      await press('Review & sign', '#work nav')
      did.manualCopy = await copyVitals(true)
      did.draftCopy = await copyVitals()
      await press('Sign this note'); await press(/^\s*Sign\s*$/, '#sheet'); did.after = await p.locator('main').innerText(); await c.request.get(at + '/'); did.stored = await p.evaluate(async () => ({ local: Object.keys(localStorage), bases: (await indexedDB.databases()).map((x) => x.name), caches: await caches.keys() }))
      did.signedCopy = await copyVitals()
    }
    const LOOK = () => JSON.stringify([location.href, document.querySelector('main').innerHTML, [...document.querySelectorAll('dialog')].map((d) => [d.open, d.open ? d.innerHTML : '']), document.querySelector('#toast,#snack')?.textContent, document.documentElement.style.fontSize, document.activeElement?.id]), look = () => p.evaluate(LOOK).catch(() => 'gone')
    const PICK = (i) => { const all = [...document.querySelectorAll('main button,main a')].filter((e) => e.offsetParent), e = all[i]; if (!e) return null; const t = (e.getAttribute('aria-label') || e.textContent).trim().replace(/\s+/g, ' ').slice(0, 50), here = e.getAttribute('aria-current') || e.getAttribute('aria-selected') === 'true' || e.getAttribute('aria-pressed') === 'true' || e.classList.contains('active') || e.classList.contains('selected'); return e.disabled ? [t, true, e.title] : [t, !!here] }
    for (const u of S.pages) {
      await go(u); ids[u] = 0; const n = await p.evaluate(() => [...document.querySelectorAll('main button,main a')].filter((e) => e.offsetParent).length), wide = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth); if (wide > 0) dead.push([u, 'wider than the screen by ' + wide])
      for (let i = 0; i < n; i++) {
        if (i) await go(u); await p.evaluate(() => { addEventListener('submit', (e) => { if (!e.defaultPrevented) { e.preventDefault(); document.title = 'sent' } }) }); const was = await look(), r = await p.evaluate(PICK, i); if (!r) continue; if (r.length === 3) { if (!r[2]) dead.push([u, `off, and doesn't say why: ${r[0]}`]); continue }
        if (/^Sign |^Sign$|Send/.test(r[0])) { ids[u]++; pressed++; continue }          // sent for real by the whole visit above and by the office's own tests
        await p.evaluate((i) => { [...document.querySelectorAll('main button,main a')].filter((e) => e.offsetParent)[i].click() }, i).catch(() => {}); let now; for (let k = 0; k < 25; k++) { await wait(40); now = await look(); if (now !== was || await p.title().catch(() => '') === 'sent') break } ids[u]++; pressed++
        if (now === was && !r[1] && await p.title() !== 'sent' && !await p.evaluate(() => !!document.querySelector(':invalid:focus'))) dead.push([u, r[0]])
        const inner = await p.evaluate(() => document.querySelector('#sheet')?.open ? document.querySelectorAll('#sheet button').length : 0).catch(() => 0)
        for (let j = 0; j < inner; j++) { if (j) { await go(u); await p.evaluate((i) => { [...document.querySelectorAll('main button,main a')].filter((e) => e.offsetParent)[i].click() }, i); await wait(80) } const w2 = await look(), t2 = await p.evaluate((j) => { const b = document.querySelectorAll('#sheet button')[j]; if (!b) return null; const t = (b.getAttribute('aria-label') || b.textContent).trim(); if (/^Sign$/.test(t)) return ''; const on = b.classList.contains('active') || b.getAttribute('aria-pressed') === 'true'; b.click(); return on ? '' : t }, j); if (!t2) continue; pressed++; let same = true; for (let k = 0; k < 25 && same; k++) { await wait(40); same = await look() === w2 } if (same) dead.push([u, `${r[0]} > ${t2.slice(0, 40)}`]) }
      }
    } await b.close(); await close(); return { dead, pressed, ids, did }
  },
  /** Saving something on the desk brings the person back to the page they were on, with one line that says what happened. */
  async lands() {
    await open(); const b = await chromium.launch(), p = await (await b.newContext({ viewport: { width: 1440, height: 900 } })).newPage(); p.setDefaultTimeout(60000); p.on('pageerror', (e) => seen.errors.push(String(e.stack || e).slice(0, 420)))
    await p.goto(at + '/sign-in'); await p.fill('[name=login]', S.people[0]); await p.fill('[name=password]', S.password); await Promise.all([p.waitForNavigation(), p.click('form button:not([type=button])')])
    await p.goto(at + S.page); await p.waitForLoadState('load'); await Promise.all([p.waitForNavigation({ timeout: 120000 }), p.click(S.press)]); await p.waitForLoadState('load')
    const u = new URL(p.url()), r = { at: u.pathname + u.search, text: await p.locator('body').innerText() }; await b.close(); return r
  },
  /** What's left on the device when it's locked, and what a wrong code gets. */
  async locked() {
    await open(); const x = await new Device(S.people[0]).start(); await x.signIn(); const names = await x.run((y, { d }) => d.it.pack.patients.map((q) => q.name)), id = await x.run((y, { d }) => d.visits().find((v) => v.may_open).id); await x.run(async (y, { d }) => { await d.enter(y, 'Zebra words nobody else would write') }, id); await x.settled(); await x.p.evaluate(() => document.dispatchEvent(new CustomEvent('faith:lock'))); await x.p.waitForSelector('.gate input')
    const page = await x.p.evaluate(() => document.documentElement.outerHTML), kept = await x.p.evaluate(async () => { const out = []; for (const { name } of await indexedDB.databases()) { const db = await new Promise((r) => { const q = indexedDB.open(name); q.onsuccess = () => r(q.result) }); for (const s of db.objectStoreNames) { const all = await new Promise((r) => { const q = db.transaction(s).objectStore(s).getAll(); q.onsuccess = () => r(q.result) }); out.push(JSON.stringify(all, (k, v) => v instanceof ArrayBuffer ? new TextDecoder('latin1').decode(v) : ArrayBuffer.isView(v) ? new TextDecoder('latin1').decode(v) : v)) } db.close() } for (const c of await caches.keys()) for (const r of await (await caches.open(c)).keys()) out.push(r.url); out.push(JSON.stringify({ ...localStorage })); return out })
    await x.p.fill('[data-key=code]', '999999'); await x.p.click('.gate .action.primary'); await x.p.waitForSelector('.hint'); const wrong = await x.p.textContent('.gate'); await x.p.reload(); await x.p.waitForSelector('.gate input'); const again = await x.p.textContent('body'); await x.stop(); await close()
    const disk = names.filter((n) => { try { execFileSync('grep', ['-rlaF', '--', n, x.dir]); return true } catch { return false } }); return { names, page, kept: kept.join('\n'), wrong, again, disk }
  },
}
;(async () => { fs.mkdirSync(S.out, { recursive: true }); let r; try { r = await SCENARIOS[process.argv[2]]() } catch (e) { r = { failed: String(e.stack || e).slice(0, 1500) } } await close(); fs.writeFileSync(path.join(S.out, 'result.json'), JSON.stringify({ ...seen, result: r })); process.exit(0) })()
