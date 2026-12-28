// HH-645. Every button does what it says, and every page says what's true, on a nurse's phone and at her desk. The office's side is done by tests/test_step12_screens.py.
const { cue, S, at, out, zz, text, sync, open, tap, run, begin, again, go_, foot, fill, write, page, said, sheet, inSheet, lines, outbox, ready, desk, to, press, idle } = require('./phone_kit.cjs')
/** What the page said, once it's done saying it's sending. */
const settled = async p => { for (let i = 0; i < 100; i++) { const t = await said(p); if (t && !/^Sending|^Saving/.test(t)) return t; await zz(60) } return said(p) }
const asks = (p, id) => p.evaluate(async id => (await import('/static/field/data.js')).note(id).questions.map(q => [q.section, q.kind, q.rule?.id || '']), id)
/** The office says no to one kind of thing, or to words like these. */
const refuse = (c, fits) => c.route('**/field/api/sync', async r => { const b = JSON.parse(r.request().postData()); for (const x of b.batch) if (fits(x)) { if (x.kind === 'entry') x.body.how = 'sung'; else x.body = { nothing: 1 } } await r.continue({ postData: JSON.stringify(b) }) }), calm = c => c.unroute('**/field/api/sync')
/** Changes what comes down from the office before the phone sees it. */
const inject = (c, f) => c.route('**/field/api/pack*', async r => { const x = await r.fetch(); let j; try { j = await x.json() } catch { return r.fulfill({ response: x }) } if (j.visits) f(j); await r.fulfill({ response: x, json: j }) })

// Use a page-local clipboard so a test never touches the computer's clipboard.
async function clipboard(p) {
  await p.evaluate(() => {
    window.copies = []
    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: {
      writeText: async s => { if (window.blockCopy) throw new Error('Clipboard blocked'); window.copies.push(s) }
    } })
    document.execCommand = () => false
  })
}
async function copyBox(p, section, deny = false) {
  const button = p.locator('.content [data-copy-section="' + section + '"]')
  const shown = await p.locator('#ehr-' + section).textContent()
  await p.evaluate(block => { window.blockCopy = block; window.copies = [] }, deny)
  await button.click()
  await zz(160)
  return p.evaluate(async shown => {
    const d = await import('/static/field/data.js'), v = d.visit(d.it.here)
    return { shown, writes: window.copies, selected: getSelection().toString(), signed: !!d.standing(v).signed,
      placed: d.waitingFor(v.id).some(r => r.kind === 'placed'), feedback: document.getElementById('toast').textContent }
  }, shown)
}

run({
  /** Open and copy only the section in front of the clinician. Remaining sections still block signing. */
  async copyreview(c, p) {
    const id = await begin(p)
    await c.setOffline(true)
    await clipboard(p)
    await write(p, id, 'Blood pressure 128/72, pulse 74, breathing 18, temperature 98.2, oxygen 97%. Lungs clear. Left heel wound is 3 cm. Changed the dressing. Next visit check the heel again.')
    await ready(p, id)
    await p.evaluate(async id => {
      const d = await import('/static/field/data.js')
      for (const s of ['vital_signs', 'skin']) await d.decide(id, 'opened', s)
    }, id)
    await open(p, id)
    await tap(p, 'Review & copy')
    await p.waitForSelector('.ehrBox')
    out.first = await text(p)
    out.firstCopy = await copyBox(p, 'vital_signs')
    out.remaining = await p.evaluate(async id => (await import('/static/field/data.js')).note(id).left, id)
    out.afterFirst = await text(p)
    out.lastCopy = await copyBox(p, 'skin')
    out.afterLast = await text(p)
    out.atReview = await p.evaluate(id => location.hash === '#SIGN/' + id, id)
    out.changes = (await outbox(p)).filter(([kind]) => ['sign', 'placed'].includes(kind))
  },
  /** One offline entry, one conflicting value, a correction and the section review. */
  async adapt(c, p) {
    const id = await begin(p), section = s => 'SECT/' + id + '/' + s
    await c.setOffline(true)
    await write(p, id, 'Blood pressure 128/72. Blood pressure 138/72. Left heel wound is 3 cm.')
    out.draft = await text(p)
    out.count = await p.locator('.content .item', { hasText: 'Vital signs' }).first().innerText()
    out.first = section((await asks(p, id))[0][0])
    await foot(p); out.opened = await p.evaluate(() => location.hash)
    await go_(p, section('vital_signs'))
    out.unresolved = await p.locator('[data-copy-section="vital_signs"]').count()
    await tap(p, '128/72')
    await p.waitForFunction(() => !document.querySelector('.content .hint .choice'))
    out.vitals = await text(p)
    await clipboard(p)
    out.vitalsCopy = await copyBox(p, 'vital_signs')
    await go_(p, section('skin')); out.skin = await text(p)
    out.manualCopy = await copyBox(p, 'skin', true)
    out.skinCopy = await copyBox(p, 'skin')
    await p.click('.addDetail summary'); await fill(p, { 'detail:skin': 'No drainage today.' })
    out.pending = await copyBox(p, 'skin')
    await tap(p, 'Save in this section')
    await p.locator('.content .item', { hasText: 'No drainage today' }).waitFor()
    const updated = p.locator('[data-copy-section="skin"]')
    out.updatedLabel = await updated.innerText()
    out.updateVisible = await updated.evaluate(b => b.getBoundingClientRect().top >= b.closest('.content').getBoundingClientRect().top - 1)
    await p.locator('.content .item', { hasText: 'No drainage today' }).click()
    await inSheet(p, 'Change what I said')
    await fill(p, { note: 'No drainage observed.' }); await foot(p)
    await p.waitForFunction(() => document.querySelector('[data-key=note]').value === '')
    out.after = await p.evaluate(async id => {
      const d = await import('/static/field/data.js')
      return { entries: d.work(id).entries.map(e => e.text), skin: d.note(id).lines.filter(l => l.section === 'skin').map(l => l.text), two: d.note(id).two.length, signed: d.standing(d.visit(id)).signed }
    }, id)
    await go_(p, 'SIGN/' + id)
    out.correctedCopy = await copyBox(p, 'skin')
  },
  /** The signal goes while a question is open, and comes back while the next one is. Its buttons still work. */
  async dropped(c, p) {
    const id = await begin(p); await go_(p, 'VITALS/' + id); await tap(p, "weren't taken"); await p.fill('#sheet textarea', 'She pulled her arm away'); await c.setOffline(true); await zz(400); out.open = await sheet(p); await inSheet(p, 'Save the reason'); await zz(500); out.reason = await p.evaluate(async id => (await import('/static/field/data.js')).work(id).say.not_done, id)
    await write(p, id, 'Left heel wound is 3 cm.'); out.left = await ready(p, id); await go_(p, 'SIGN/' + id)
    await clipboard(p)
    out.beforeSign = await copyBox(p, 'vital_signs')
    await foot(p); await zz(200); await c.setOffline(false); await zz(1500); await p.click('#sheet .primary'); await zz(500); await sync(p); await sync(p); out.signed = [await outbox(p), await text(p)]
    await p.locator('.content .item', { hasText: 'Transfer to chart' }).first().click()
    await p.waitForSelector('.content button:has-text("Copy")')
    out.transfer = await text(p)
    await go_(p, 'CL08/' + id)
    out.signedCopy = await copyBox(p, 'vital_signs')
    await go_(p, 'PLACE/' + id); out.afterCopy = await text(p)
    // A double tap should send a single handoff.
    await go_(p, 'CL12/' + id); await p.locator('.content button.item').first().click(); await zz(200); out.who = await sheet(p); await inSheet(p, 'Patient care manager'); await zz(200); await fill(p, { 'ask:Handoff': 'Please look at the heel on Thursday' }); await foot(p); await p.evaluate(() => { const b = document.querySelector('#sheet .primary'); b.click(); b.click() }); await zz(700); await sync(p); out.toast = await settled(p)
  },
  /** With no signal nothing says it's sent. With signal, only once the office has it. When the office says no, that's what it says. */
  async sending(c, p) {
    const id = await begin(p), fell = 'She fell this morning and hit her head'; await c.setOffline(true); await go_(p, 'REPORT/' + id); await fill(p, { noticed: fell }); await foot(p); await zz(400); out.dark = await said(p); out.report = await page(p, 'REPORT/' + id); out.visit = await page(p, 'VISIT/' + id)
    await go_(p, 'CL12/' + id); await p.locator('.content button.item').first().click(); await zz(200); await inSheet(p, 'Patient care manager'); await zz(200); await fill(p, { 'ask:Handoff': 'Please look at the heel' }); await foot(p); await p.click('#sheet .primary'); await zz(400); out.handoff = [await said(p), await text(p)]
    await c.setOffline(false); await sync(p); await sync(p); out.gone = await outbox(p); out.report2 = await page(p, 'REPORT/' + id); out.visit2 = await page(p, 'VISIT/' + id); out.handoff2 = await page(p, 'CL12/' + id)
    // the office is slow. it isn't sent until it's there
    let let_; const held = new Promise(y => { let_ = y }); await c.route('**/field/api/sync', async r => { await held; await r.continue() }); await go_(p, 'REPORT/' + id); await fill(p, { noticed: 'Her left calf is hot' }); await foot(p); await zz(700); out.slow = await said(p); let_(); out.then = await settled(p); await calm(c)
    await refuse(c, x => x.kind === 'report'); await go_(p, 'REPORT/' + id); await fill(p, { noticed: 'Now she is short of breath' }); await foot(p); out.no = await settled(p); await calm(c); out.report3 = await page(p, 'REPORT/' + id); out.visit3 = await page(p, 'VISIT/' + id); await go_(p, 'REPORT/' + id); await tap(p, 'See what to do'); await zz(200); out.sheet = await sheet(p); await inSheet(p, 'Put it back in its box'); await zz(500); out.box = await p.inputValue('[data-key=noticed]'); await foot(p); await zz(300); out.again = await settled(p); out.left = await outbox(p); out.report4 = await page(p, 'REPORT/' + id)
  },
  /** The office says no to a line, and then to her signature. Neither can be missed, and she can't sign without the line. */
  async refused(c, p) {
    const id = await begin(p); await write(p, id, 'Left heel wound is 3 cm.'); await ready(p, id); await sync(p); await refuse(c, x => /smell/.test(x.body?.text || '')); await write(p, id, 'Called Dr. Tarrow about the smell.'); await ready(p, id); await sync(p); await sync(p); out.can = await page(p, 'SIGN/' + id); await foot(p); await zz(300); out.sheet = await sheet(p); out.visit = await page(p, 'VISIT/' + id); out.review = await page(p, 'REVIEW/' + id); await calm(c)
    await go_(p, 'SIGN/' + id); await tap(p, 'The office doesn'); await zz(200); await inSheet(p, 'Send it again'); await zz(900); await sync(p); await sync(p); out.fixed = await outbox(p); await ready(p, id); await refuse(c, x => x.kind === 'sign'); await go_(p, 'SIGN/' + id); await foot(p); await zz(200); await p.click('#sheet .primary'); out.sign = await settled(p); await calm(c); await zz(300); out.done = await page(p, 'REVIEW/' + id)
    await p.evaluate(async id => { const d = await import('/static/field/data.js'), v = d.visit(id); d.work(id).left = d.at(v, '08:10'); await d.post('leave', id, {}, d.at(v, '08:10')) }, id); await sync(p); out.inbox = await page(p, 'INBOX'); out.day = await page(p, 'FD01'); await tap(p, "A note isn't signed"); await zz(400); out.opened = await p.evaluate(() => location.hash); out.opens = await text(p); out.note = await page(p, 'CL08/' + id)
  },
  /** An emptied box takes out what was in it, and a mistyped number is said, not dropped. */
  async boxes(c, p) {
    const id = await begin(p); await go_(p, 'VITALS/' + id); await fill(p, { pain: '7' }); await foot(p); await zz(400); const a = await lines(p, id); await go_(p, 'VITALS/' + id); await fill(p, { pain: '' }); await foot(p); await zz(400); out.pain = [a, await lines(p, id), await said(p)]; await go_(p, 'VITALS/' + id); await foot(p); await zz(300); out.empty = await said(p)
    await go_(p, 'ASSESS/' + id); await fill(p, { observed: 'Left heel wound is 3 cm' }); await foot(p); await zz(400); const b = await lines(p, id); await go_(p, 'ASSESS/' + id); await fill(p, { observed: '' }); await foot(p); await zz(400); out.seen = [b, await lines(p, id)]
    out.slips = []; for (const s of ['98-6', '9..8', '98e']) { await go_(p, 'VITALS/' + id); await fill(p, { pulse: '72', temp: '' }); await p.focus('[data-key=temp]'); await p.keyboard.type(s, { delay: 20 }); await foot(p); await zz(300); out.slips.push([await said(p), await p.inputValue('[data-key=temp]'), await lines(p, id)]) }
  },
  /** Two questions in one part each keep their own words. */
  async questions(c, p) {
    const id = await begin(p); await write(p, id, 'Changed the dressing on her left heel. Her blood sugar was 48 and I called the doctor. She fell twice last night.'); out.asks = await asks(p, id); const at_ = 'SECT/' + id + '/medicines', keys = () => p.evaluate(() => Object.fromEntries([...document.querySelectorAll('[data-key^="answer:"]')].map(e => [e.dataset.key, e.value])))
    await go_(p, at_); out.keys = await keys(); const [a, b] = Object.keys(out.keys); await fill(p, { [a]: 'She takes a water pill' }); await zz(500); await go_(p, 'VITALS/' + id); await go_(p, at_); out.one = await keys(); await fill(p, { [b]: 'I saw all nine bottles' }); await zz(500); out.sync = await page(p, 'SYNC'); await tap(p, 'I saw all nine'); await zz(400); out.at = await p.evaluate(() => location.hash); out.both = await keys(); await tap(p, 'Add it to the note'); await zz(500); out.saved = await lines(p, id); out.left = await keys()
  },
  /** She says a thing wasn't done, and then does it. The note says it was done, and nothing she didn't say. */
  async overturned(c, p) {
    const id = await begin(p); await go_(p, `SECT/${id}/interventions`); await tap(p, "It wasn't done"); await p.fill('#sheet textarea', 'She was asleep when I came'); await inSheet(p, 'Save the reason'); await zz(400); await write(p, id, 'Changed the dressing on her left heel and taught her daughter how.'); const said_ = () => p.evaluate(async id => { const d = await import('/static/field/data.js'), w = d.work(id); return [w.say.not_done, w.over || {}, d.note(id).sections.filter(s => s.section === 'interventions').map(s => [s.n, s.answer, s.no_need])] }, id); out.done = await said_()
    out.part = await page(p, `SECT/${id}/interventions`); out.sign = await page(p, 'SIGN/' + id); await go_(p, `SECT/${id}/interventions`); await tap(p, "It still wasn't done"); await zz(400); out.back = await said_(); await tap(p, 'Take that back'); await zz(300); await sync(p); await sync(p); await again(p); out.later = await said_()
  },
  /** What she said took nobody skilled is one thing, and a thing that wasn't done is another. */
  async need(c, p) {
    const id = await begin(p); await write(p, id, 'Emptied the trash can.'); await p.evaluate(async id => { const d = await import('/static/field/data.js'); for (let u; (u = d.note(id).unsorted[0]);) await d.decide(id, 'placed', `${u.n}:${u.from}`, 'interventions') }, id); out.asks = await asks(p, id); await go_(p, `SECT/${id}/interventions`); await tap(p, 'There was no skilled need today'); await zz(300); if (await sheet(p)) { await p.fill('#sheet textarea', 'Only here to drop off supplies'); await inSheet(p, 'Save the reason') } await zz(400); out.say = await p.evaluate(async id => (await import('/static/field/data.js')).work(id).say.not_done, id); out.sign = await page(p, 'SIGN/' + id); out.part = await page(p, `SECT/${id}/interventions`)
    await ready(p, id); await sync(p); await go_(p, 'SIGN/' + id); await foot(p); await zz(200); await p.click('#sheet .primary'); await zz(500); await sync(p); await sync(p); out.left = await outbox(p)
  },
  /** An aide's tasks. The reason typed for the first is never offered for the second. */
  async tasks(c, p) {
    await inject(c, j => { for (const v of j.visits) Object.assign(v, { discipline: 'HHA', type: 'AIDE', scored: false, tasks: { tasks: ['Bath in the tub', 'Dress', 'Light lunch'], from: 'Dana Greyling, RN', at: v.date + 'T06:00:00' } }) }); const id = await begin(p), knee = 'Her knee hurt too much to get in the tub', no = n => p.locator('.content .card').nth(n).locator('button', { hasText: 'Not done' }).click()
    await go_(p, 'TASKS/' + id); await no(0); await zz(200); await p.fill('#sheet input', knee); await zz(100); await p.locator('#sheet [aria-label=Close]').click(); await zz(200); await no(1); await zz(200); out.second = await p.inputValue('#sheet input'); await inSheet(p, 'Patient said no'); await zz(300); out.sync = await page(p, 'SYNC'); await go_(p, 'TASKS/' + id); await no(0); await zz(200); out.first = await p.inputValue('#sheet input'); await inSheet(p, 'Save the reason'); await zz(400); out.lines = await lines(p, id); out.after = await page(p, 'SYNC')
  },
  /** The day after. A visit's times are on the visit's own day. */
  async yesterday(c, p) {
    const id = await begin(p); await write(p, id, 'Left heel wound is 3 cm.'); await sync(p); await cue('next day'); await sync(p); await go_(p, 'ARRIVAL/' + id); await fill(p, { arrivalTime: '08:05' }); await tap(p, 'Yes'); await p.locator('.choice').nth(1).locator('button', { hasText: 'Yes' }).click(); await foot(p); await zz(500); await go_(p, 'REVIEW/' + id); await fill(p, { departure: '16:10' }); await foot(p); await zz(300); if (await sheet(p)) await p.click('#sheet .primary'); await zz(500); await sync(p); await sync(p); out.left = await outbox(p)
    out.times = await p.evaluate(async () => { const d = await import('/static/field/data.js'), v = { date: '2026-05-09' }; return [d.at(v, '16:10', d.at(v, '08:05')), d.at(v, '00:20', d.at(v, '22:40')), d.at(v, '07:00', d.at(v, '08:05'))] })
  },
  /** A tap that was a mistake comes back off, and a walk that comes out takes its cane with it. */
  async therapy(c, p) {
    await inject(c, j => { for (const v of j.visits) Object.assign(v, { discipline: 'PT', scored: false }) }); const id = await begin(p); await go_(p, 'ASSESS/' + id); await tap(p, 'A cane'); await zz(150); out.on = await p.evaluate(() => [...document.querySelectorAll('.content [aria-pressed=true], .content [aria-checked=true]')].map(b => b.innerText)); await tap(p, 'A cane'); await zz(150); out.off = await p.evaluate(() => [...document.querySelectorAll('.content [aria-pressed=true], .content [aria-checked=true]')].map(b => b.innerText)); await fill(p, { observed: 'Tired today' }); await foot(p); await zz(400); out.saved = [await said(p), await lines(p, id)]
    await go_(p, 'ASSESS/' + id); await fill(p, { walk: '40' }); await tap(p, 'A cane'); await foot(p); await zz(400); out.walk = await lines(p, id); await go_(p, 'ASSESS/' + id); await fill(p, { walk: '' }); await foot(p); await zz(400); out.none = [await said(p), await lines(p, id)]
  },
  /** Two corrections of one note. The second starts from the first. */
  async corrected(c, p) {
    await begin(p); const [k, t] = await p.evaluate(async () => { const d = await import('/static/field/data.js'); await d.fetchChart('MU-0001'); const me = d.person().name, n = d.chart('MU-0001').documents.find(y => y.author?.startsWith(me + ',') && y.kind.startsWith('Visit note')); return [n.key, n.text] }), box = k => `[data-key="amend:${k}"]`, why = k => `[data-key="because:${k}"]`, send = async () => { await foot(p); await zz(200); if (await sheet(p)) { await p.click('#sheet .primary'); await zz(500) } }
    await c.setOffline(true); await go_(p, 'CL10/MU-0001/' + k); await p.fill(box(k), t + '\nThe wound was 5 cm, not 3.'); await p.fill(why(k), 'I read the ruler wrong'); await send(); out.toast = await said(p); out.waits = await page(p, 'CL09/MU-0001'); await go_(p, 'CL10/MU-0001/' + k); out.second = [await text(p), await p.locator(box(k)).count()]
    await c.setOffline(false); await sync(p); await sync(p); out.gone = await outbox(p); await p.evaluate(async () => { const d = await import('/static/field/data.js'); await d.fetchChart('MU-0001') }); await go_(p, 'CL10/MU-0001/' + k); out.newer = await p.evaluate(() => [...document.querySelectorAll('.content textarea')].map(e => [e.dataset.key, e.value])); const n = out.newer[0]?.[0].slice(6); await p.fill(box(n), out.newer[0][1] + '\nIt was the right heel.'); await p.fill(why(n), 'Wrong side'); await send(); await zz(400); await sync(p); await sync(p); out.left = await outbox(p)
    out.docs = await p.evaluate(async () => { const d = await import('/static/field/data.js'); await d.fetchChart('MU-0001'); return d.chart('MU-0001').documents.filter(y => y.replaces || /5 cm, not 3/.test(y.text)).map(y => [y.key, y.replaces || null, /5 cm, not 3/.test(y.text), /right heel/.test(y.text)]) }); out.old = [k, t]
    // only taking words out is a change too, and sync says so
    const [k2, t2] = await p.evaluate(async () => { const d = await import('/static/field/data.js'), me = d.person().name, n = d.chart('MU-0001').documents.filter(y => y.author?.startsWith(me + ',') && y.kind.startsWith('Visit note') && !y.replaces); return [n.at(-1).key, n.at(-1).text] }); await go_(p, 'CL10/MU-0001/' + k2); if (await p.locator(box(k2)).count()) { await p.fill(box(k2), t2.slice(0, 40)); await zz(600); out.sync = [t2.slice(0, 40), await page(p, 'SYNC')] }
  },
  /** The office says no to a corrected reading. Throwing the correction away leaves the reading it was for. */
  async thrown(c, p) {
    const id = await begin(p); await go_(p, 'VITALS/' + id); await fill(p, { sys: '182', dia: '104' }); await foot(p); await zz(300); await sync(p); out.first = await lines(p, id); await refuse(c, x => /188/.test(x.body?.text || '')); await go_(p, 'VITALS/' + id); await fill(p, { sys: '188' }); await foot(p); await zz(300); await sync(p); await sync(p); await calm(c); out.no = await outbox(p); await go_(p, 'SYNC'); await p.locator('.content button.item', { hasText: 'Something you entered' }).first().click(); await zz(200); await inSheet(p, 'Throw it away'); await zz(200); await p.click('#sheet .primary'); await zz(500)
    out.then = await lines(p, id); await go_(p, 'VITALS/' + id); out.box = await p.inputValue('[data-key=sys]'); await sync(p); await sync(p); await zz(300); await sync(p); out.left = await outbox(p); await again(p); await sync(p); out.later = await lines(p, id)
  },
  /** What Sync calls the things she typed, and what signing out says about them. */
  async named(c, p) {
    const id = await begin(p); await go_(p, 'CL12/' + id); await fill(p, { 'ask:Handoff': 'Please look at the heel wound' }); await zz(300); await open(p, id); await fill(p, { note: 'Half a line' }); await zz(500); out.sync = await page(p, 'SYNC'); await tap(p, 'Please look at the heel'); await zz(400); out.at = [await p.evaluate(() => location.hash), await p.inputValue('[data-key="ask:Handoff"]')]
    await go_(p, 'MORE'); await tap(p, 'Sign out'); await zz(200); out.out = await sheet(p); await p.locator('#sheet [aria-label=Close]').click(); await go_(p, 'MARA/' + id); await fill(p, { what: 'BP cuff on the left arm', maraWords: 'It hurts' }); await tap(p, 'Declined'); await foot(p); await zz(400); for (const noticed of ['INR was 4.1 at the clinic', 'Dr. Tarrow never called back', "I couldn't wake her at first", 'She is confused']) { await go_(p, 'REPORT/' + id); await fill(p, { noticed }); await foot(p); await zz(500) } out.lines = await lines(p, id)
  },
  /** Two offers and a mismatch in one inbox. Words for one never turn up on the other, and a proposed correction never writes over the one she'd started. */
  async inbox(c, p) {
    await inject(c, j => { const day = j.now.slice(0, 10), offer = (id, visit_type) => ({ kind: 'offer', id, title: 'A visit is offered to you', words: 'A made-up offer', patient: null, visit: null, at: j.now, about: { ...(j.inbox.find(y => y.kind === 'offer')?.about || {}), id, day, visit_type, town: 'Brayford', branch: 'North', until: day + 'T18:00:00' } }); j.inbox.push(offer('made-up-offer-1', 'NURSE'), offer('made-up-offer-2', 'NURSE'), { kind: 'mismatch', id: 'made-up-pair', title: 'Two parts of the chart don\'t match', words: 'A made-up pair', patient: 'MU-0001', visit: null, at: j.now, about: { sentence: 'The note says 3 cm and the photo says 5.', four_voices: { documentation: { says: '3 cm', from: 'The note' } }, who: 'Dana Greyling', closes_with: 'A corrected note' } }) })
    await begin(p); const box = p.locator('.content textarea'); await go_(p, 'OFFER/made-up-offer-1'); await box.fill('Only after 2 in the afternoon'); await zz(400); await go_(p, 'OFFER/made-up-offer-2'); out.other = await box.inputValue(); await go_(p, 'OFFER/made-up-offer-1'); out.kept = await box.inputValue(); out.sync = await page(p, 'SYNC')
    const k = await p.evaluate(async () => { const d = await import('/static/field/data.js'); await d.fetchChart('MU-0001'); const me = d.person().name; return d.chart('MU-0001').documents.find(y => y.author?.startsWith(me + ',') && y.kind.startsWith('Visit note')).key }), A = `[data-key="amend:${k}"]`, B = `[data-key="because:${k}"]`; await go_(p, 'CL10/MU-0001/' + k); await p.fill(A, 'I had started on this. The heel was the left one.'); await p.fill(B, 'I wrote the wrong side'); await zz(500)
    await p.evaluate(async k => { const d = await import('/static/field/data.js'); d.it.pack.inbox.find(y => y.id === 'made-up-pair').about.visit = d.chart('MU-0001').documents.find(y => y.key === k).visit_id }, k); await go_(p, 'CONFLICT/made-up-pair'); await box.first().fill('The wound was 5 cm.'); await foot(p); await zz(500); if (await sheet(p)) { out.sheet = await sheet(p); await p.click('#sheet .primary'); await zz(500) } await go_(p, 'CL10/MU-0001/' + k); out.draft = [await p.inputValue(A), await p.inputValue(B)]
  },
  /** At her desk. A part she's opened can take another line, and the note can still be signed. */
  async desk_opened(c, p) {
    const id = await begin(p); await write(p, id, 'Left heel wound is 3 cm. Changed the dressing on her left heel.'); await ready(p, id); await sync(p); await sync(p); const [c2, q] = await desk(), left = () => q.evaluate(async id => (await import('/static/field/data.js')).note(id).left.map(l => l.kind + ' ' + l.section), id)
    await to(q, id, 'adapt/sections'); await q.locator('.adp-compare', { hasText: 'Skin' }).first().click(); await zz(1200); await press(q, 'Add to section'); await q.fill('#sheet textarea', 'Yellow drainage around the edge'); await q.click('#sendit'); await idle(q); await zz(1300); await to(q, id, 'adapt/review'); out.review = await text(q); if (await q.locator('#work button', { hasText: /^Open skin/i }).count()) { await q.locator('#work button', { hasText: /^Open skin/i }).first().click(); await zz(2000) } out.left = await left()
    // the line came from a device whose clock runs ahead
    await write(p, id, 'Her right heel is red too.'); await p.evaluate(async id => { const d = await import('/static/field/data.js'); for (const e of d.work(id).entries.slice(-1)) e.at = '2026-12-31T23:00:00'; await d.opened(id, 'skin'); return 1 }, id); out.ahead = await p.evaluate(async id => (await import('/static/field/data.js')).note(id).left.filter(l => l.kind === 'open' && l.section === 'skin').length, id); await c2.close()
  },
  /** At her desk. The office says no to one line, and she's told what it was, everywhere, until she does something about it. */
  async desk_refused(c, p) {
    const id = await begin(p), [c2, q] = await desk(); await to(q, id, 'note'); await refuse(c2, x => /smell/.test(x.body?.text || '')); await q.fill('[data-key=narrative]', 'Called Dr. Tarrow about the smell.'); await press(q, 'Save draft'); out.toast = await idle(q); await calm(c2); out.pages = []; for (const n of ['Overview', 'Vital signs', 'Closeout']) { await press(q, n, 'nav'); await zz(200); out.pages.push(await text(q)) }
    await press(q, 'Vital signs', 'nav'); await q.fill('[data-key=pulse]', '72'); await press(q, 'Save readings'); out.next = await idle(q); await press(q, 'Closeout', 'nav'); await press(q, 'Read it and sign'); await zz(700); out.leaves = [await sheet(q), q.url()]; await inSheet(q, 'Stay here'); await zz(200); await press(q, 'Send it again'); out.again = await idle(q); await zz(300); out.clean = await text(q); await press(q, 'Closeout', 'nav'); await press(q, 'Read it and sign'); await q.waitForURL(/adapt/); out.url = q.url(); await zz(800); out.adapt = await text(q); await c2.close()
  },
  /** At her desk. Half a set of scores, a dialog closed by mistake, and a press while the last one is still saving. None of it goes missing. */
  async desk_typed(c, p) {
    const id = await begin(p), [c2, q] = await desk(), cuff = 'She was shouting and would not let me near her with the cuff'; await to(q, id, 'assessment'); const n = await q.locator('.ev-score').count(); for (let i = 0; i < n - 1; i++) await q.locator('.ev-score').nth(i).locator('button').nth(1).click(); await zz(300); await press(q, 'Closeout', 'nav'); await press(q, 'Read it and sign'); await zz(900); out.scores = [n, await sheet(q), q.url()]; await q.keyboard.press('Escape'); await zz(200); await q.evaluate(async id => { const w = (await import('/static/field/data.js')).work(id); for (const k of Object.keys(w.box)) if (/^s:/.test(k)) delete w.box[k] }, id)
    await press(q, 'Vital signs', 'nav'); await press(q, "weren't taken"); await q.fill('#sheet textarea', cuff); await q.keyboard.press('Escape'); await zz(200); await press(q, "weren't taken"); out.kept = await q.inputValue('#sheet textarea'); await q.click('#sendit'); await idle(q); out.reason = await q.evaluate(async id => (await import('/static/field/data.js')).work(id).say.not_done, id)
    let hold; const h = new Promise(y => { hold = y }); await c2.route('**/field/api/sync', async r => { await h; await r.continue() }); await press(q, 'Vital signs', 'nav'); await q.fill('[data-key=pulse]', '72'); await press(q, 'Save readings'); await zz(300); await press(q, 'Closeout', 'nav'); await press(q, 'Prepare handoff'); await q.fill('#sheet textarea', 'Call her daughter about the water pill'); await q.click('#sendit'); await zz(400); hold(); await idle(q); await zz(1500); await idle(q); await zz(500); out.sent = await q.evaluate(async () => (await import('/static/field/data.js')).it.out.length); out.page = await text(q); await c2.close()
  },
  /** At her desk. A visit where she could only write down why nothing was done can still be read and signed. */
  async desk_reasons(c, p) {
    const id = await begin(p), [c2, q] = await desk(); await to(q, id, 'vitals'); await press(q, "weren't taken"); await q.fill('#sheet textarea', 'Refused everything, was shouting'); await q.click('#sendit'); await idle(q); await to(q, id, 'adapt/review'); out.review = await text(q)
    await to(q, id, 'vitals'); await q.fill('[data-key=pain]', '7'); await press(q, 'Save readings'); await idle(q); await q.fill('[data-key=pain]', ''); await press(q, 'Save readings'); out.cleared = [await idle(q), await lines(q, id)]; await q.fill('[data-key=temp]', '98-6'); await press(q, 'Save readings'); out.slip = [await idle(q), await lines(q, id)]; await c2.close()
  },
  /** She's been and gone, and comes back to the visit from an old link. */
  async departed(c, p) {
    const id = await begin(p), hash = () => p.evaluate(() => location.hash); out.first = await page(p, 'PREP/' + id); await foot(p); await zz(300); out.toarrive = await hash(); await tap(p, 'Yes'); await p.locator('.content button', { hasText: 'Yes' }).nth(1).click(); await zz(200); await foot(p); await zz(600); out.inside = await page(p, 'PREP/' + id)
    await p.evaluate(async id => { const d = await import('/static/field/data.js'), v = d.visit(id), t = d.at(v, '08:20'); d.work(id).left = t; await d.post('leave', id, {}, t) }, id); await sync(p); out.prep = await page(p, 'PREP/' + id); await foot(p); await zz(400); out.sum = [await hash(), await page(p, 'ARRIVAL/' + id)]; await foot(p); await zz(400); out.sum2 = await hash()
  },
})
