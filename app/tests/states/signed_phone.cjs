// HH-643, HH-645. What she signs is what she read, and everything she wrote is in it. The office's side is done by tests/test_step12_signed.py.
const { cue, out, zz, text, says, lock, code, sync, open, tap, run, begin, tablet, again, go_, foot, fill, write, page, said, sheet, inSheet, lines, outbox, ready, sign, toOld, newCode, bringOld, desk, to, press, idle } = require('./phone_kit.cjs')
const HEEL = 'Left heel wound is 3 cm. She was too weak to stand alone.', FELL = 'She fell on Tuesday and told nobody.'
const content = async p => (await p.evaluate(() => document.querySelector('.content').innerText)).replace(/\s+/g, ' '), hash = p => p.evaluate(() => location.hash)
/** This device's clock runs on, and nobody touches it. */
const ahead = (p, min) => p.evaluate(m => { const o = Date.now.__o || Date.now, f = () => o() + m * 60000; f.__o = o; Date.now = f }, min)
const mine = (p, id) => p.evaluate(async id => { const d = await import('/static/field/data.js'), w = d.work(id), v = d.visit(id), n = d.note(id); return { signed: v ? d.standing(v) : null, say: w.say, over: w.over || {}, box: w.box, out: d.it.out.map(r => [r.kind, r.why || '']), heads: v?.heads.length, arrived: w.arrived || null, left: w.left || null, scores: w.scores || null, lines: [...n.lines, ...n.unsorted].map(l => l.text) } }, id)
const twice = async p => { await sync(p); await sync(p) }, person = (p, id) => p.evaluate(async id => (await import('/static/field/data.js')).visit(id).patient, id)
const scored = (p, id, n) => p.evaluate(async ([id, n]) => { const d = await import('/static/field/data.js'), v = d.visit(id), g = Object.fromEntries(Object.keys(v.scale.items).map(k => [k, n])); d.work(id).scores = g; await d.post('scores', id, { items: g }) }, [id, n])
const arrive = (p, id, at) => p.evaluate(async ([id, t]) => { const d = await import('/static/field/data.js'), v = d.visit(id); d.work(id).arrived = d.at(v, t); await d.post('arrive', id, { identified: true }, d.at(v, t)) }, [id, at])
/** A signed note, at the office. */
const signedNote = async (p, words = HEEL) => { const id = await begin(p); await write(p, id, words); await ready(p, id); await sync(p); await sign(p, id); await twice(p); return id }
const reopened = async (p, id) => { await go_(p, 'CL08/' + id); await tap(p, 'Change something'); await zz(300); await inSheet(p, 'Change it'); await zz(400) }
const placeAll = async (p, id) => { for (let i = 0; i < 20; i++) { await go_(p, 'PLACE/' + id); const b = p.locator('.content button', { hasText: "It's in the chart" }); if (!await b.count()) break; await b.first().click(); await zz(250) } await twice(p) }
const correct = async (p, pid, from, to_, why) => { await go_(p, 'CL10/' + pid); const a = p.locator('.content textarea').first(); await a.fill((await a.inputValue()).replace(from, to_)); await p.locator('.content input[data-key^="because:"]').fill(why); await foot(p); await zz(300); await inSheet(p, 'Sign the correction'); await zz(500) }
/** No room on this phone until window.fullUp is false again. */
const fullUp = p => p.evaluate(() => { const T = IDBDatabase.prototype.transaction; window.fullUp = true; IDBDatabase.prototype.transaction = function (s, m, o) { const t = T.call(this, s, m, o); if (m === 'readwrite' && window.fullUp) queueMicrotask(() => { try { t.abort() } catch {} }); return t } })
const hand = async (p, id, w) => { await go_(p, 'CL12/' + id); if (w) await p.locator('.content textarea').first().fill(w); await foot(p); await zz(300); await inSheet(p, 'Send'); await zz(900); await sync(p) }
const checkIn = async p => { await tap(p, 'Yes'); await p.locator('.content button', { hasText: 'Yes' }).nth(1).click(); await zz(200); await foot(p); await zz(600) }

run({
  /** Her last words are still in the box when she goes to sign. */
  async unsaved(c, p) {
    const id = await begin(p); await write(p, id, HEEL); await ready(p, id); await sync(p); await open(p, id); await fill(p, { note: 'Called Dr. Tarrow about the black edge' }); await zz(500); out.typing = await p.evaluate(() => document.getElementById('noteState').textContent)
    out.review = await page(p, 'REVIEW/' + id); out.sign = await page(p, 'SIGN/' + id); await foot(p); await zz(300); out.asked = [await sheet(p), (await mine(p, id)).signed.signed]; await tap(p, 'Open it'); await zz(400); out.there = [await hash(p), await p.inputValue('[data-key=note]')]; await foot(p); await zz(500); await ready(p, id); await sync(p); await sign(p, id); await twice(p); out.then = await mine(p, id); out.docs = (await cue('docs')).docs
  },
  /** Her other device's words come down while the note is in front of her, before the question and behind it. She signs what she's read. */
  async readfirst(c, p) {
    const id = await begin(p); await write(p, id, HEEL); await ready(p, id); await sync(p); const [t, q] = await tablet(), other = async w => { await write(q, id, w); await ready(q, id); await twice(q); await sync(p) }
    await go_(p, 'SIGN/' + id); await foot(p); await zz(200); out.asked = await sheet(p); await other(FELL); await inSheet(p, 'Sign'); await zz(900); out.no = [await said(p), (await mine(p, id)).signed.signed, await content(p)]; await foot(p); await zz(300); out.still = [await said(p), await sheet(p)]
    await tap(p, "I've read it"); await zz(200); out.read = await content(p); await foot(p); await zz(200); await inSheet(p, 'Sign'); await zz(700); await twice(p); await t.close(); out.then = await mine(p, id); out.docs = (await cue('docs')).docs
  },
  /** She corrects her signed note. Then she changes the note itself, and signs again. */
  async corrected(c, p) {
    const id = await signedNote(p), pid = await person(p, id); await go_(p, 'CL10/' + pid); const a = p.locator('.content textarea').first(), was = await a.inputValue(); await a.fill(was.replace('Left heel wound is 3 cm', 'RIGHT heel wound is 3 cm')); await p.locator('.content input[data-key^="because:"]').fill('Wrong side'); await c.setOffline(true); await foot(p); await zz(300); await inSheet(p, 'Sign the correction'); await zz(500)
    out.dark = [await page(p, 'CL08/' + id), await page(p, 'PLACE/' + id)]; await c.setOffline(false); await twice(p); out.note = await page(p, 'CL08/' + id); out.place = await page(p, 'PLACE/' + id); out.first = (await cue('docs')).docs
    await go_(p, 'CL08/' + id); await tap(p, 'Change something'); await zz(300); await inSheet(p, 'Change it'); await zz(400); await fill(p, { note: 'Lungs clear.' }); await foot(p); await zz(400); await ready(p, id); await sync(p); out.sign = await page(p, 'SIGN/' + id); await tap(p, 'Leave it out of the note'); await zz(500); out.out = await content(p); await tap(p, "Put it in the note's box"); await zz(400); out.box = await p.inputValue('[data-key=note]')
    await foot(p); await zz(400); await go_(p, 'CL08/' + id); await ready(p, id); await twice(p); await sign(p, id); await twice(p); out.then = await mine(p, id); out.after = await page(p, 'CL08/' + id); out.docs = (await cue('docs')).docs
  },
  /** A correction half written, and then the note changed and signed again instead. */
  async halfway(c, p) {
    const id = await signedNote(p), pid = await person(p, id); await go_(p, 'CL10/' + pid); await p.locator('.content textarea').first().fill('Assessment: The wound is on the right heel, I mixed them up.'); await zz(600); await go_(p, 'CL08/' + id); await tap(p, 'Change something'); await zz(300); await inSheet(p, 'Change it'); await zz(400); await fill(p, { note: 'Lungs clear.' }); await foot(p); await zz(400); await ready(p, id); await sync(p); await sign(p, id); await twice(p)
    await go_(p, 'SYNC'); await p.locator('.content button.item', { hasText: 'A correction' }).first().click(); await zz(400); out.at = await hash(p); out.page = await content(p); await tap(p, 'Use those words here'); await zz(400); out.box = await p.locator('.content textarea').first().inputValue(); out.sync = await page(p, 'SYNC')
  },
  /** Two devices answer what the family raised, one of them with no signal. */
  async lookedtwice(c, p) {
    const id = await begin(p); await p.evaluate(async id => { const d = await import('/static/field/data.js'); await d.post('report', id, { text: 'The calf is swollen', said_by: 'Family or a caregiver' }) }, id); await twice(p); const [t, q] = await tablet(); await c.setOffline(true)
    const answer = async (w, words) => { await go_(w, 'PREP/' + id); await w.locator('.content button.item', { hasText: 'calf is swollen' }).first().click(); await zz(300); await w.fill('#sheet textarea', words); await inSheet(w, 'Answer it'); await zz(700) }
    await answer(p, 'Calf is 4 cm bigger than the right and hot. Called Dr. Tarrow.'); await answer(q, 'Measured it. No swelling today.'); await sync(q); await c.setOffline(false); await twice(p); await t.close(); out.out = await outbox(p); await go_(p, 'PREP/' + id); await p.locator('.content button.item', { hasText: 'calf is swollen' }).first().click(); await zz(300); out.sheet = await sheet(p); out.office = await cue('answers')
  },
  /** Everything she'd decided in the old drawer, and what she did in the new one before she remembered the code. */
  async oldwork(c, p) {
    const id = await begin(p); await write(p, id, 'Left heel wound is 3 cm.'); await sync(p); await c.setOffline(true); await go_(p, `SECT/${id}/vital_signs`); await tap(p, "It wasn't done"); await p.fill('#sheet textarea', 'The cuff hurts her arm since the stroke'); await inSheet(p, 'Save the reason'); await zz(400); await write(p, id, 'Her son was drunk again.'); await tap(p, 'Review what you entered'); await zz(200); await p.locator('#sheet .card', { hasText: 'drunk' }).first().locator('button').first().click(); await zz(400); await write(p, id, 'Called Dr. Tarrow.'); out.had = await mine(p, id)
    await toOld(p); await c.setOffline(false); await newCode(p); await sync(p); await c.setOffline(true); await go_(p, 'ARRIVAL/' + id); await checkIn(p); await scored(p, id, 3); await write(p, id, 'Lungs clear.'); out.fresh = await mine(p, id); await bringOld(p); await zz(800); out.now = await mine(p, id); await c.setOffline(false); await twice(p); await twice(p); out.then = await mine(p, id); out.office = await cue('office'); out.drawers = await p.evaluate(async () => (await indexedDB.databases()).map(x => x.name))
  },
  /** A note signed with no signal in the old drawer, written down the way every phone did before step 12. The new one is empty. */
  async oldsigned(c, p) {
    const id = await begin(p); await c.setOffline(true); await write(p, id, HEEL); await ready(p, id); await sign(p, id); out.had = (await mine(p, id)).signed
    await p.evaluate(async id => { const d = await import('/static/field/data.js'), w = d.work(id); w.made = JSON.stringify([w.entries.map(e => [e.n, e.uid]), ['placed', 'picked', 'not_done', 'struck'].map(k => w.say[k] && Object.keys(w.say[k]).length ? w.say[k] : 0)]); await d.flush() }, id)
    await toOld(p); await c.setOffline(false); await newCode(p); await sync(p); await bringOld(p); await zz(800); out.now = await mine(p, id); await twice(p); await sync(p); out.then = await mine(p, id); out.office = await cue('office')
  },
  /** Scored on the phone with no signal. The tablet scored it another way, and that one was signed. */
  async rescored(c, p) {
    const id = await begin(p), [t, q] = await tablet(); await write(p, id, HEEL); await twice(p); await sync(q); await c.setOffline(true); await scored(p, id, 3); await scored(q, id, 5); await ready(q, id); await sync(q); await sign(q, id); await twice(q); await c.setOffline(false); await twice(p); await go_(p, 'SYNC'); await p.locator('.content button.item', { hasText: 'Function scores' }).first().click(); await zz(300); await inSheet(p, 'Use the ones on this device'); await zz(900); await twice(p); await twice(p); out.out = await outbox(p); out.signed = (await mine(p, id)).signed.signed; out.scores = await cue('scored')
    // and a few she'd scored here before all ten were in from the tablet
    await p.evaluate(async id => { const d = await import('/static/field/data.js'), w = d.work(id); delete w.scores; w.box['s:gait'] = 4; await d.flush() }, id); await twice(p); out.sync = await page(p, 'SYNC'); await t.close()
  },
  /** An aide's visit on a case no nurse is on. The person who has it is named, and the page asks for them. */
  async nonurse(c, p) {
    await cue('no nurse'); const id = await begin(p); await arrive(p, id, '07:00'); await twice(p); out.visit0 = await page(p, 'VISIT/' + id); out.page = await page(p, 'REPORT/' + id); await fill(p, { noticed: 'Left calf looks bigger than the right' }); await foot(p); await zz(2500); out.toast = await said(p); await twice(p); out.visit = await page(p, 'VISIT/' + id); out.report = await page(p, 'REPORT/' + id); out.note = await lines(p, id); out.went = (await cue('messages')).m
    out.empty = await page(p, 'TASKS/' + id); await p.evaluate(async id => { const d = await import('/static/field/data.js'); d.visit(id).tasks = { tasks: ['Help with a bath'], from: 'The plan of care', at: d.now() } }, id); await go_(p, 'TASKS/' + id); await tap(p, 'Not done'); await zz(200); await p.locator('#sheet input').first().fill('She said: not today, her daughter is coming at 2:00'); await inSheet(p, 'Save the reason'); await zz(500); out.task = await content(p)
  },
  /** The time in the box keeps up with the clock, and what it says when she presses is what's written down. One she typed stays. */
  async clock(c, p) {
    const id = await begin(p), work = f => p.evaluate(async ([id, f]) => (await import('/static/field/data.js')).work(id)[f] || null, [id, f]), box = k => p.inputValue(`[data-key=${k}]`), late = async (k, min) => { const was = await box(k); await ahead(p, min); for (let i = 0; i < 80 && await box(k) === was; i++) await zz(100); return [was, await box(k)] }
    await go_(p, 'ARRIVAL/' + id); out.arrived = await late('arrivalTime', 7); await checkIn(p); out.arrived.push(await work('arrived')); await go_(p, 'VITALS/' + id); await fill(p, { sys: '120', dia: '80' }); out.measured = await late('measured', 19); await foot(p); await zz(600); out.measured.push((await lines(p, id))[0])
    await go_(p, 'REVIEW/' + id); await p.evaluate(() => { const D0 = Date.now; let n = 0; Date.now = () => D0() + (n ? 60000 * 3 : 0); window.jump = () => { n = 1 } }); const was = await box('departure'); await p.evaluate(() => window.jump()); await foot(p); out.left = [was]; await zz(600); if (await sheet(p)) await p.click('#sheet .primary'); await zz(400); out.left.push(await work('left'))
  },
  /** She gets there after midnight, and she leaves after midnight. */
  async midnight(c, p) {
    const id = await begin(p); out.at = await p.evaluate(async id => { const d = await import('/static/field/data.js'), v = d.visit(id), D0 = v.date, t = (clock, after) => d.at(v, clock, after && `${D0}T${after}:00`); return { date: D0, plain: [t('07:00'), t('23:50')], morning: t('00:20'), evening: t('00:20', '17:40'), noon: t('00:20', '12:30'), late: t('08:10', '22:15'), wrong: t('06:10', '07:00'), early: t('11:00', '12:30') } }, id)
    await arrive(p, id, '17:40'); await ahead(p, 16 * 60 + 40); await go_(p, 'REVIEW/' + id); out.box = await p.inputValue('[data-key=departure]'); await foot(p); await zz(500); if (await sheet(p)) await p.click('#sheet .primary'); await zz(500); out.left = [await said(p), await p.evaluate(async id => (await import('/static/field/data.js')).work(id).left || null, id)]
    out.after = await p.evaluate(async id => { const d = await import('/static/field/data.js'), v = d.visit(id); return [d.now(), d.at(v, '00:05'), d.at(v, '07:00')] }, id)
  },
  /** The office answers about her scores and her arrival while "Sign this version" is up. Nothing in the note changed, so her yes is a yes. */
  async meanwhile(c, p) {
    const id = await begin(p); await c.setOffline(true); await write(p, id, HEEL); await ready(p, id); await go_(p, 'SIGN/' + id); await foot(p); await zz(200); out.asked = await sheet(p); await c.setOffline(false)
    await p.evaluate(async () => { const d = await import('/static/field/data.js'); for (let i = 0; i < 40 && (d.it.out.length || i < 2); i++) { await d.sync().catch(() => 0); await new Promise(r => setTimeout(r, 150)) } }); out.waiting = await outbox(p); out.still = await sheet(p); await inSheet(p, 'Sign'); await zz(600); for (let i = 0; i < 40 && /Sending/.test(out.toast = await said(p)); i++) await zz(200); await twice(p); out.then = (await mine(p, id)).signed; out.docs = (await cue('docs')).docs
  },
  /** One tap on another page after she signed. It can go back to a draft until the chart has it, and she's asked first. */
  async taps(c, p) {
    const id = await signedNote(p), pid = await person(p, id), bottles = async () => { await go_(p, 'CL07/' + pid); await tap(p, 'I checked the bottles in the home'); await zz(500); return sheet(p) }, signed = async () => (await mine(p, id)).signed; out.before = await signed(); out.asked = await bottles(); await inSheet(p, 'Cancel'); await zz(300); await twice(p); out.cancelled = await signed()
    await bottles(); await inSheet(p, 'Change it'); await zz(700); await twice(p); out.changed = await mine(p, id)
  },
  /** The chart has the note already. */
  async inchart(c, p) {
    const id = await signedNote(p), pid = await person(p, id), signed = async () => (await mine(p, id)).signed
    await placeAll(p, id); out.placed = await signed(); await go_(p, 'CL07/' + pid); await tap(p, 'I checked the bottles in the home'); await zz(500); out.inchart = await sheet(p); await inSheet(p, 'Correct this note'); await zz(400); out.there = await hash(p)
    await go_(p, 'REPORT/' + id); await fill(p, { noticed: 'Her daughter called: she is short of breath' }); await foot(p); await zz(1500); await twice(p); out.report = await page(p, 'REPORT/' + id); out.still = await signed(); out.concerns = (await cue('concerns')).n
  },
  /** Two handoffs: one's taken, then the other person can't. */
  async handoffs(c, p) {
    const id = await begin(p), hand = async w => { await go_(p, 'CL12/' + id); await p.locator('.content textarea').first().fill(w); await foot(p); await zz(300); await inSheet(p, 'Send'); await zz(900); await sync(p) }, says_ = async () => Object.fromEntries(await Promise.all([]).then(async () => { const L = []; for (const s of ['VISIT', 'REVIEW', 'DONE', 'CL12']) L.push([s, await page(p, `${s}/${id}`)]); return L })); await write(p, id, 'Left heel wound is 3 cm.')
    await p.evaluate(async id => { const d = await import('/static/field/data.js'); await d.post('ask', d.visit(id).patient, { kind: 'Records', words: 'Please send the discharge summary', to: null, to_name: 'Patient care manager', visit: id }) }, id); await twice(p); out.question = await says_()
    await hand('Please check her heel on Thursday'); out.one = await says_(); await cue('taken'); await twice(p); out.took = await says_(); await hand('Call her son about the bed rail today'); out.two = await says_(); await cue('cant'); await twice(p); out.cant = await says_()
  },
  /** Half a note in its box, and the phone in a drawer for four days. */
  async longaway(c, p) {
    const id = await begin(p); await sync(p); await open(p, id); await fill(p, { note: 'Her heel smells and the edge is black' }); await zz(700); await c.setOffline(true); await lock(p); await says(p, /Welcome back/); await ahead(p, 4 * 1440); await code(p); await p.waitForSelector('.status'); await zz(500); out.sync = await page(p, 'SYNC'); out.charts = await p.evaluate(async () => Object.keys((await import('/static/field/data.js')).it.pack.charts).length)
  },
  /** The office has a drafter on, and it shortens a line. She signs what the page says. */
  async drafter(c, p) {
    const id = await begin(p); await cue('drafter'); await write(p, id, 'The left heel wound is 3 cm. She was too weak to stand alone.'); await ready(p, id); await twice(p); out.read = await page(p, 'SIGN/' + id); await foot(p); await zz(200); await inSheet(p, 'Sign'); await zz(700); await twice(p); out.then = await mine(p, id); out.note = await page(p, 'CL08/' + id); out.docs = (await cue('docs')).docs
  },
  /** What the bottle says is on the page in her words, with no signal too, and it isn't told apart from the list by a guess. */
  async bottle(c, p) {
    const id = await begin(p); await arrive(p, id, '07:00'); await sync(p); const pid = await person(p, id), first = 'Lisinopril 40 mg twice a day, from her old doctor, filled in April', second = 'Lisinopril 20 mg daily, new bottle'; await go_(p, 'CL07/' + pid); await c.setOffline(true); await p.fill('[data-key^="found:"]', first); await tap(p, 'Add what I found'); await zz(500); out.dark = await content(p); await c.setOffline(false); await twice(p); out.out = await outbox(p); out.page = await page(p, 'CL07/' + pid); out.chart = await page(p, 'CL01/' + pid); out.office = await cue('medicine')
    await cue('settled'); await twice(p); out.settled = await page(p, 'CL07/' + pid); await go_(p, 'CL07/' + pid); await p.fill('[data-key^="found:"]', second); await tap(p, 'Add what I found'); await zz(500); await twice(p); out.again = await page(p, 'CL07/' + pid)
  },
  /** A page she typed on that isn't there any more. Her words can be read, and put somewhere that is. */
  async nowhere(c, p) {
    const id = await begin(p); await write(p, id, 'Left heel wound is 3 cm.'); await sync(p); await p.evaluate(async id => { const d = await import('/static/field/data.js'); Object.assign(d.work(id).box, { 'skip:vital_signs': 'The cuff is broken', 'skip:nothing_like_it': 'It smells like it did in March', 'looked:CON-GONE': 'The calf is 4 cm bigger', 'cmp:gait': 'She used the walker' }); await d.flush() }, id); out.sync = await page(p, 'SYNC'); out.review = await page(p, 'REVIEW/' + id)
    const row = async t => { await go_(p, 'SYNC'); await p.locator('.content button.item', { hasText: t }).first().click(); await zz(400) }; await row('The cuff is broken'); out.cuff = [await hash(p), await sheet(p)]; await row('It smells like it did'); out.smell = await sheet(p); await inSheet(p, 'Put it in the note'); await zz(400); out.there = [await hash(p), await p.inputValue('[data-key=note]')]; await row('The calf is 4 cm'); out.calf = await sheet(p); await inSheet(p, 'Throw it away'); await zz(300); await inSheet(p, 'Throw them away'); await zz(300); out.then = Object.keys((await mine(p, id)).box)
  },
  /** At her desk: the correction she made, a line from her phone while the note is open there, and a tap on a page that was open before she signed. */
  async desk_signed(c, p) {
    const id = await signedNote(p), pid = await person(p, id); await go_(p, 'CL10/' + pid); const a = p.locator('.content textarea').first(); await a.fill((await a.inputValue()).replace('Left heel wound is 3 cm', 'RIGHT heel wound is 3 cm')); await p.locator('.content input[data-key^="because:"]').fill('Wrong side'); await foot(p); await zz(300); await inSheet(p, 'Sign the correction'); await zz(500); await twice(p)
    const [c2, q] = await desk(); await to(q, id, 'adapt/review'); out.read = await text(q); await press(q, 'Change something'); await q.click('#sheet .primary'); await zz(500); out.card = await q.locator('.adp-list').innerText(); await press(q, 'Leave it as I signed it'); await zz(400); out.back = [await text(q), await q.locator('.adp-list').innerText()]; await press(q, 'Change something'); await q.click('#sheet .primary'); await zz(500); out.open = await text(q); await press(q, 'Leave it out'); await idle(q); await press(q, "Put it in the note's box"); await zz(400); out.box = await q.inputValue('[data-key=say]'); await q.evaluate(async id => { const d = await import('/static/field/data.js'), w = d.work(id), t = w.box.say; await d.enterAll(id, [{ text: t, how: 'type' }], ['say']) }, id); await ready(q, id); await sync(q); await to(q, id, 'adapt/review'); out.before = await text(q)
    await twice(p); await write(p, id, FELL); await ready(p, id); await twice(p); await sync(q); await zz(500); out.came = await text(q); await press(q, 'Sign this note'); await zz(300); out.no = [await said(q), await sheet(q)]; await press(q, "I've read it"); await zz(200); await press(q, 'Sign this note'); await q.click('#sheet .primary'); out.toast = await idle(q); out.docs = (await cue('docs')).docs
    await to(q, id, 'vitals'); await twice(p); out.late = await q.evaluate(async id => { const d = await import('/static/field/data.js'); try { await d.enter(id, 'Pain 4 of 10', 'tap', 'pain'); return 'it went in' } catch (e) { return e.signed ? 'signed' : String(e) } }, id); await c2.close()
  },
  /** The note is signed, the phone is full, and something changed. */
  async fullreport(c, p) {
    const id = await signedNote(p), words = 'Left calf is 4 cm bigger than the right and it hurts her'; await go_(p, 'REPORT/' + id); await fullUp(p); await fill(p, { noticed: words }); await tap(p, 'The patient'); await foot(p); await zz(900); out.sheet = await sheet(p); await inSheet(p, 'OK'); await zz(200); out.at = [await hash(p), await p.inputValue('[data-key=noticed]')]
    await p.evaluate(() => { window.fullUp = false }); await foot(p); await zz(900); await twice(p); out.report = await page(p, 'REPORT/' + id); out.box = (await mine(p, id)).box; out.still = (await mine(p, id)).signed.signed; out.concerns = (await cue('concerns')).n
  },
  /** A correction that only changes why something wasn't done, and then the note is changed. On the phone, and at her desk. */
  async reasons(c, p) {
    const id = await signedNote(p), pid = await person(p, id); await correct(p, pid, /Vital signs: Not done: [^\n]*/, 'Vital signs: Not done: The cuff was broken. I told the office', 'Wrong reason'); await twice(p); await reopened(p, id); await fill(p, { note: 'Lungs clear.' }); await foot(p); await zz(400); await ready(p, id); await twice(p); out.sign = await page(p, 'SIGN/' + id)
    const [c2, q] = await desk(); await to(q, id, 'adapt/review'); out.desk = await text(q); await press(q, 'Use that reason'); await idle(q); out.used = await text(q); out.there = (await mine(q, id)).say.not_done.vital_signs; await q.evaluate(async () => { const d = await import('/static/field/data.js'); await d.sync(true) }); await c2.close()
    await tap(p, 'Use that reason'); await zz(500); out.after = await content(p); out.here = (await mine(p, id)).say.not_done.vital_signs
  },
  /** The correction took the reason away, and says what was done. */
  async wasdone(c, p) {
    const id = await signedNote(p), pid = await person(p, id); await correct(p, pid, /Vital signs: Not done: [^\n]*/, 'Vital signs: Blood pressure 138/76, pulse 82, breathing 18, temperature 98.2, oxygen 95%', 'I did take them'); await twice(p); await reopened(p, id); await fill(p, { note: 'Lungs clear.' }); await foot(p); await zz(400); await ready(p, id); await twice(p); out.sign = await page(p, 'SIGN/' + id); await tap(p, 'Take that reason out'); await zz(500); out.out = await content(p); out.why = (await mine(p, id)).say.not_done.vital_signs || null
  },
  /** Everything's in the chart. Her correction is a line at the top, with no part's name in front of it. */
  async topline(c, p) {
    const id = await signedNote(p), pid = await person(p, id); await placeAll(p, id); await correct(p, pid, /^/, 'It was the RIGHT heel and not the left.\n', 'Wrong side'); await twice(p); out.place = await page(p, 'PLACE/' + id); out.waiting = (await mine(p, id)).signed; await placeAll(p, id); out.then = (await mine(p, id)).signed; out.done = await page(p, 'DONE/' + id)
  },
  /** A visit at 1 PM, and 2:15 typed with AM still picked. */
  async slip(c, p) {
    const id = await begin(p); out.at = await p.evaluate(async id => { const d = await import('/static/field/data.js'), v = d.visit(id), D = v.date, on = (t, from) => d.at(v, t, `${D}T${from}:00`); return { date: D, slip: on('02:15', '13:00'), slip2: on('08:15', '19:00'), night: on('00:10', '23:50'), long: on('06:30', '19:00') } }, id)
    await arrive(p, id, '13:00'); await ahead(p, 26 * 60); await go_(p, 'REVIEW/' + id); await fill(p, { departure: '02:15' }); await foot(p); await zz(500); out.said = await said(p); out.left = (await mine(p, id)).left
  },
  /** She opens a signed note, changes nothing, and goes on. Then she types in one and walks away. */
  async opened(c, p) {
    const id = await signedNote(p), pid = await person(p, id), bottles = async () => { await go_(p, 'CL07/' + pid); await tap(p, 'I checked the bottles in the home'); await zz(500); return sheet(p) }; await reopened(p, id); out.open = await content(p); await go_(p, 'VISIT/' + id); await go_(p, 'FD01'); out.box = (await mine(p, id)).box; out.asked = await bottles(); await inSheet(p, 'Cancel'); await zz(200)
    await reopened(p, id); await fill(p, { note: 'Her son called about the bed rail' }); await zz(500); await go_(p, 'FD01'); out.typed = await page(p, 'CL08/' + id); await tap(p, 'Typed, and not in this note'); await zz(300); out.sheet = await sheet(p); await inSheet(p, 'Change the note'); await zz(500); out.back = [await hash(p), await p.inputValue('[data-key=note]')]; await fill(p, { note: '' }); await zz(400)
    await go_(p, 'FD01'); await reopened(p, id); await placeAll(p, id); out.placed = await mine(p, id); out.inchart = await bottles(); out.still = (await mine(p, id)).signed
  },
  /** The note's in the chart, there's no signal, and she corrects it. */
  async darkfix(c, p) {
    const id = await signedNote(p), pid = await person(p, id); await placeAll(p, id); await c.setOffline(true); await correct(p, pid, 'Left heel', 'RIGHT heel', 'Wrong side'); out.place = await page(p, 'PLACE/' + id); out.review = await page(p, 'REVIEW/' + id); out.note = await page(p, 'CL08/' + id); await go_(p, 'PLACE/' + id); out.card = await p.locator('.content .card', { hasText: 'RIGHT heel' }).innerText(); await c.setOffline(false); await twice(p); out.after = await p.evaluate(() => 0) || await page(p, 'PLACE/' + id); await placeAll(p, id); out.then = (await mine(p, id)).signed
  },
  /** One of them can't take it. She hands it to somebody else, in other words. */
  async rehand(c, p) {
    await cue('a therapist'); const id = await begin(p), all = async () => { const o = {}; for (const s of ['VISIT', 'REVIEW', 'DONE', 'CL12']) o[s] = await page(p, `${s}/${id}`); return o }; await write(p, id, 'Left heel wound is 3 cm.'); await hand(p, id, 'Please check her heel on Thursday'); await hand(p, id, 'Call her son about the bed rail'); await cue('cant first'); await twice(p); out.cant = await all()
    await go_(p, 'CL12/' + id); await tap(p, 'Ask somebody else'); await zz(300); out.toast = await said(p); out.filled = await p.locator('.content textarea').first().inputValue(); out.to = await content(p); await hand(p, id, 'Dana here. Please look at the left heel on Thursday'); out.sent = await all(); await cue('taken rest'); await twice(p); out.took = await all(); out.messages = (await cue('messages')).m
  },
  /** Only the reason for a correction was typed, and the correction was signed on the other device. */
  async because(c, p) {
    const id = await signedNote(p), pid = await person(p, id), words = 'I wrote the left heel and it was the right one'; await go_(p, 'CL10/' + pid); await p.locator('.content input[data-key^="because:"]').fill(words); await zz(900); const [t, q] = await tablet(); await correct(q, pid, 'Left heel', 'RIGHT heel', 'Wrong side'); await twice(q); await t.close(); await twice(p)
    await go_(p, 'SYNC'); await p.locator('.content button.item', { hasText: words }).first().click(); await zz(400); out.there = [await hash(p), await content(p)]; await tap(p, 'Use those words here'); await zz(300); out.box = await p.locator('.content input[data-key^="because:"]').inputValue(); await p.locator('.content input[data-key^="because:"]').fill(''); await zz(400); out.sync = await page(p, 'SYNC')
  },
  /** The old drawer comes back: with words about a part she'd said wasn't done, and with words she wrote again. */
  async oldagain(c, p) {
    const id = await begin(p); await sync(p); await c.setOffline(true); await write(p, id, HEEL + ' Her son was there.'); await write(p, id, 'Lungs clear. Called Dr. Tarrow.'); await toOld(p); await c.setOffline(false); await newCode(p); await sync(p); await write(p, id, 'She was too weak to stand alone.'); await write(p, id, 'Lungs clear.'); await go_(p, `SECT/${id}/skin`); await tap(p, "It wasn't done"); await p.fill('#sheet textarea', 'She would not let me take the dressing off'); await inSheet(p, 'Save the reason'); await zz(600); await sync(p)
    await bringOld(p); await twice(p); out.then = await mine(p, id); out.skin = await page(p, `SECT/${id}/skin`); await ready(p, id); await twice(p); await sign(p, id); await twice(p); out.docs = (await cue('docs')).docs
  },
  /** The note is signed and in the chart under the new code. Then the old drawer comes back with a line it doesn't have. */
  async oldinchart(c, p) {
    const id = await begin(p); await sync(p); await c.setOffline(true); await write(p, id, FELL); await toOld(p); await c.setOffline(false); await newCode(p); await sync(p); await write(p, id, HEEL); await ready(p, id); await twice(p); await sign(p, id); await twice(p); await placeAll(p, id); out.placed = (await mine(p, id)).signed; await bringOld(p); await twice(p); out.then = await mine(p, id); out.pick = await page(p, 'RECONNECT/' + id); out.docs = (await cue('docs')).docs
  },
})
