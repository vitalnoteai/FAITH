// HH-642, HH-643, HH-645. A visit that's given to somebody else and back, a visit charted on two devices, and words in every alphabet. The office's side is done by tests/test_step12_refused.py.
const { cue, out, zz, text, says, code, sync, open, tap, run, begin, tablet, again, go_, foot, fill, write, page, said, sheet, inSheet, lines, outbox, ready, sign, toOld, newCode, bringOld } = require('./phone_kit.cjs')
const away = id => cue('away', { id }), back = id => cue('back', { id }), row = async (p, name, ...btns) => { await go_(p, 'SYNC'); await p.locator('.content button.item', { hasText: name }).first().click(); await zz(300); for (const b of btns) { await inSheet(p, b); await zz(500) } }
/** What the phone holds for one visit, and what the office does. */
const both = async (p, id) => { const mine = await p.evaluate(async id => { const d = await import('/static/field/data.js'), w = d.work(id), v = d.visit(id); return { link: d.it.link, out: d.it.out.map(r => [r.kind, r.why || '']), say: w.say, base: w.base, heads: v?.heads, signed: v && d.standing(v).signed } }, id); return { ...mine, lines: await lines(p, id), office: await cue('office') } }
const twice = async p => { await sync(p); await sync(p) }
/** The second device sent the words, and its version waits out the minute. */
const slow = async (p, id, t) => { await write(p, id, t); await zz(1700); await p.evaluate(async () => { const d = await import('/static/field/data.js'); for (let i = 0; i < 100 && d.it.busy; i++) await new Promise(r => setTimeout(r, 60)) }) }

run({
  /** Everything's refused. She says one line again, sends the rest again, and then something urgent. It all gets there. */
  async resend(c, p) {
    const id = await begin(p); await write(p, id, 'Left heel wound is 3 cm.'); await ready(p, id); await sync(p); await c.setOffline(true); await write(p, id, 'Blood pressure 88/50 standing.'); await ready(p, id); await sign(p, id); await away(id); await c.setOffline(false); await twice(p); await back(id); await sync(p); out.refused = await outbox(p)
    await row(p, 'Something you entered', 'Put it back in the note'); await foot(p); await zz(500); if (/Send them all again/.test(await page(p, 'SYNC'))) await tap(p, 'Send them all again'); await zz(1200); await go_(p, 'REPORT/' + id); await fill(p, { noticed: 'Left calf is swollen and hot' }); await foot(p); await zz(1500); await twice(p); out.then = await both(p, id); out.sync = await page(p, 'SYNC'); out.concerns = (await cue('concerns')).n
  },
  /** She throws the refused version away, and sends the signature that was on it again. */
  async resign(c, p) {
    const id = await begin(p); await write(p, id, 'Left heel wound is 3 cm. She was too weak to stand alone.'); await ready(p, id); await sync(p); await away(id); await sign(p, id); await sync(p); await back(id); await sync(p); out.refused = await outbox(p); if (out.refused.some(([k]) => k === 'version')) await row(p, 'A version of the note', 'Throw it away', 'Throw it away'); out.kinds = await outbox(p); if (out.kinds.some(([k]) => k === 'sign')) await row(p, 'Your signature', 'Send it again')
    await twice(p); await write(p, id, 'Called Dr. Tarrow.'); await ready(p, id); await sync(p); await sign(p, id); await twice(p); out.then = await both(p, id)
  },
  /** She throws a refused version away while the visit is off her list. */
  async ghost(c, p) {
    const id = await begin(p); await write(p, id, 'Left heel wound is 3 cm.'); await sync(p); await slow(p, id, 'Blood pressure 88/50 standing.'); await away(id); await sync(p); out.refused = await outbox(p); await row(p, 'A version of the note', 'Throw it away', 'Throw it away'); await back(id); await twice(p); await sync(p); out.back = await both(p, id); await write(p, id, 'Called Dr. Tarrow.'); await twice(p); out.then = await both(p, id)
  },
  /** A line the office refused gives its place to another, on this phone and on her tablet. Neither takes over what was decided about the first. */
  async numbers(c, p) {
    const id = await begin(p), fell = 'She fell on Tuesday and told nobody.'; await write(p, id, 'Left heel wound is 3 cm.'); await sync(p); await c.setOffline(true); await away(id); await write(p, id, 'Her son was drunk again.'); await p.evaluate(async id => { const d = await import('/static/field/data.js'), l = [...d.note(id).lines, ...d.note(id).unsorted].find(x => /drunk/.test(x.text)); await d.decide(id, 'placed', `${[].concat(l.n)[0]}:${l.from}`, 'out') }, id); await c.setOffline(false); await sync(p); await back(id); await sync(p); await row(p, 'Something you entered', 'Put it back in the note'); await fill(p, { note: fell }); await foot(p); await zz(500); out.phone = await lines(p, id); await twice(p); out.then = await both(p, id)
    // refused again, and taken out this time. Then a line on the tablet
    await away(id); await write(p, id, 'Blood pressure 88/50 standing.'); await sync(p); await back(id); await sync(p); await open(p, id); await tap(p, 'Review what you entered'); await zz(200); await p.locator('#sheet .card', { hasText: '88/50' }).locator('button').click(); await zz(400); await twice(p); const [t, q] = await tablet(); await write(q, id, 'Lungs clear.'); out.tablet = await lines(q, id); await twice(q); await twice(p); out.both = await both(p, id); await t.close()
  },
  /** What she left out, and why something wasn't done, stay said when a version is refused. */
  async decided(c, p) {
    const id = await begin(p); await write(p, id, 'Her son was drunk again. Left heel wound is 3 cm.'); await sync(p); await slow(p, id, 'Lungs clear.'); await go_(p, 'VITALS/' + id); await tap(p, "weren't taken"); await p.fill('#sheet textarea', 'She refused'); await inSheet(p, 'Save the reason'); await zz(400); await p.evaluate(async id => { const d = await import('/static/field/data.js'), l = [...d.note(id).lines, ...d.note(id).unsorted].find(x => /drunk/.test(x.text)); await d.decide(id, 'placed', `${[].concat(l.n)[0]}:${l.from}`, 'out') }, id)
    await away(id); await sync(p); await back(id); await twice(p); out.back = await both(p, id); await write(p, id, 'Called Dr. Tarrow.'); await twice(p); out.then = await both(p, id)
  },
  /** She got there, typed a line, and left without saving it. The next day the visit's still hers to finish. */
  async unsaved(c, p) {
    const id = await begin(p), fell = 'She fell on Tuesday and told nobody'; await go_(p, 'ARRIVAL/' + id); await tap(p, 'Yes'); await p.locator('.choice').nth(1).locator('button', { hasText: 'Yes' }).click(); await foot(p); await says(p, /Arrival saved/); await open(p, id); await fill(p, { note: fell }); await zz(600); await go_(p, 'REVIEW/' + id); await fill(p, { departure: '07:50' }); await foot(p); await zz(300); if (await sheet(p)) await p.click('#sheet .primary'); await zz(500); await twice(p); out.left = (await both(p, id)).out; out.visit = await cue('visit')
    await cue('a day'); await again(p); await sync(p); out.there = await p.evaluate(async () => (await import('/static/field/data.js')).visits().map(v => v.id)); out.inbox = await page(p, 'INBOX'); await open(p, id); out.box = await p.inputValue('[data-key=note]')
  },
  /** She checks in on a tablet with no signal, does the visit on her phone, and the tablet finds signal later. */
  async arrivals(c, p) {
    const id = await begin(p), [t, q] = await tablet(), on = (p, clock) => p.evaluate(async ([id, clock]) => { const d = await import('/static/field/data.js'), v = d.visit(id); d.work(id).arrived = d.at(v, clock); await d.post('arrive', id, { identified: true }, d.at(v, clock)) }, [id, clock]), score = (p, n) => p.evaluate(async ([id, n]) => { const d = await import('/static/field/data.js'), g = Object.fromEntries(Object.keys(d.visit(id).scale.items).map(k => [k, n])); d.work(id).scores = g; await d.post('scores', id, { items: g }) }, [id, n])
    await t.setOffline(true); await on(q, '07:05'); await score(q, 2); await on(p, '07:00'); await score(p, 5); await write(p, id, 'Left heel wound is 3 cm.'); await ready(p, id); await sync(p); await sign(p, id); await p.evaluate(async id => { const d = await import('/static/field/data.js'), v = d.visit(id); d.work(id).left = d.at(v, '07:25'); await d.post('leave', id, {}, d.at(v, '07:25')) }, id); await twice(p); out.phone = await both(p, id); out.visit = await cue('visit')
    await t.setOffline(false); await twice(q); out.later = await cue('visit'); out.tablet = [await outbox(q), await q.evaluate(async id => { const d = await import('/static/field/data.js'), v = d.visit(id); return [d.arrived(v), d.work(id).scores || v.scores.ten_items] }, id)]; await row(q, 'Function scores'); out.sheet = await sheet(q); await inSheet(q, 'Keep the ones at the office'); await zz(200); await q.click('#sheet .primary'); await zz(400); await twice(q); out.kept = [await outbox(q), await cue('scores')]; await t.close()
  },
  /** She scored on both. This time the ones on the tablet are right. */
  async rescored(c, p) {
    const id = await begin(p), [t, q] = await tablet(), score = (p, n) => p.evaluate(async ([id, n]) => { const d = await import('/static/field/data.js'), g = Object.fromEntries(Object.keys(d.visit(id).scale.items).map((k, i) => [k, i ? n : n + 1])); d.work(id).scores = g; await d.post('scores', id, { items: g }) }, [id, n]), has = p => p.evaluate(async id => { const d = await import('/static/field/data.js'); return d.work(id).scores || d.visit(id).scores.ten_items }, id)
    await t.setOffline(true); await score(q, 2); await score(p, 5); await twice(p); await t.setOffline(false); await twice(q); await row(q, 'Function scores', 'Use the ones on this device'); await twice(q); await twice(p); out.tablet = [await outbox(q), await has(q)]; out.phone = await has(p); out.page = await page(p, 'VISIT/' + id); out.office = await cue('scores'); await t.close()
  },
  /** She signs with no signal, and her tablet has added a line since. The way on is to read it and sign it, and never to send the same signature again. */
  async stale(c, p) {
    const id = await begin(p); await write(p, id, 'Left heel wound is 3 cm.'); await ready(p, id); await twice(p); const [t, q] = await tablet(); await c.setOffline(true); await sign(p, id); await write(q, id, 'Lungs clear.'); await twice(q); await t.close(); await c.setOffline(false); await twice(p); await sync(p); out.refused = await outbox(p); await row(p, 'Your signature'); out.first = await sheet(p); await inSheet(p, 'Pick one of the two'); await zz(400); await p.locator('.choice button', { hasText: 'Another device' }).first().click(); await zz(200); await foot(p); await zz(600); await twice(p); out.lines = await lines(p, id); out.picked = await outbox(p)
    // one that came in after the note had moved on
    await p.evaluate(async id => { const d = await import('/static/field/data.js'); await d.post('sign', id, { version: d.visit(id).versions.find(x => !d.visit(id).heads.includes(x.id)).id, checksum: 'old' }) }, id); await twice(p); out.late = await outbox(p); await row(p, 'Your signature'); out.sheet = await sheet(p); await inSheet(p, 'Read it and sign it'); await zz(400); out.page = await text(p); await ready(p, id); await sign(p, id); await twice(p); out.then = await both(p, id)
  },
  /** The office refused a version, and her day comes down while it's still waiting on her. What she has stays hers, and sending it again never leaves two versions of one nurse's own note. */
  async hers(c, p) {
    const id = await begin(p); await write(p, id, 'Left heel wound is 3 cm.'); await sync(p); await slow(p, id, 'Blood pressure 88/50 standing.'); await go_(p, `SECT/${id}/medicines`); await p.evaluate(async id => { await (await import('/static/field/data.js')).decide(id, 'not_done', 'medicines', 'She was asleep') }, id); await away(id); await sync(p); out.refused = await outbox(p); await back(id); await twice(p); out.back = await p.evaluate(async id => (await import('/static/field/data.js')).work(id).say.not_done || {}, id)
    await slow(p, id, 'Called Dr. Tarrow.'); await row(p, 'A version of the note', 'Send it again'); await twice(p); await write(p, id, 'Lungs clear.'); await twice(p); out.then = await both(p, id)
  },
  /** Names with accents, a small number, and words in other alphabets. The phone and the office read them the same, and she can sign. */
  async letters(c, p) {
    const id = await begin(p); await write(p, id, 'Her son Ra\u00fal helps her with the stairs. O\u2082 sat 91%. She said \u201c\u00c9sta pierna me duele\u201d twice. \u041d\u043e\u0433\u0430 \u0431\u043e\u043b\u0438\u0442. \u042f \u0443\u043f\u0430\u043b\u0430 \u0432\u0447\u0435\u0440\u0430.'); await write(p, id, '\u5979\u7684\u817f\u5f88\u75db'); out.where = await p.evaluate(async id => { const n = (await import('/static/field/data.js')).note(id); return [...n.lines, ...n.unsorted].map(l => [l.section || null, l.text]) }, id); out.left = await ready(p, id); await sign(p, id); out.toast = [await said(p), await sheet(p)]; await twice(p); out.then = await both(p, id)
  },
  /** An order adds a diagnosis while she's at the visit. Her phone asks for that part before she signs, and not the office after. */
  async asked(c, p) {
    const id = await begin(p); await write(p, id, 'She was too weak to stand alone. Pressure ulcer of left heel'); await ready(p, id); await sync(p); out.before = await lines(p, id); const parts = () => p.evaluate(async id => { const n = (await import('/static/field/data.js')).note(id); return [n.lines.map(l => [l.section, l.text]), n.left.map(l => [l.kind, l.section])] }, id); await cue('order'); await sync(p); out.after = await parts(); await go_(p, 'SIGN/' + id); out.sign = await text(p); await ready(p, id); await sign(p, id); await twice(p); out.then = await both(p, id)
  },
  /** The only thing in the note was a reason, and she takes it back. */
  async taken(c, p) {
    const id = await begin(p); await go_(p, 'VITALS/' + id); await tap(p, "weren't taken"); await p.fill('#sheet textarea', 'She refused'); await inSheet(p, 'Save the reason'); await zz(400); await twice(p); out.said = (await both(p, id)).say.not_done; await go_(p, `SECT/${id}/vital_signs`); await tap(p, 'Take that back'); await zz(400); await twice(p); await again(p); await twice(p); out.then = await both(p, id)
  },
  /** A line the office refused, that she's left out since, goes through at last. It's still left out. */
  async comesback(c, p) {
    const id = await begin(p); await write(p, id, 'Left heel wound is 3 cm.'); await sync(p); await away(id); await write(p, id, 'Her son was drunk again.'); await sync(p); await back(id); await sync(p); await open(p, id); await tap(p, 'Review what you entered'); await zz(200); await p.locator('#sheet .card', { hasText: 'drunk' }).locator('button').click(); await zz(400); await write(p, id, 'Lungs clear.'); await twice(p); await row(p, 'Something you entered', 'Send it again'); await twice(p); await again(p); await twice(p); out.then = await both(p, id)
  },
  /** She didn't know the old code, so she picked a new one. Then she remembered. */
  async oldcode(c, p) {
    const id = await begin(p), work = 'Real work: left heel wound is 3 cm.'; await c.setOffline(true); await write(p, id, work); await fill(p, { note: 'and half a sen' }); await zz(600)
    await toOld(p); await c.setOffline(false); await newCode(p); await sync(p); await write(p, id, 'Lungs clear.'); await sync(p)
    out.sync = await page(p, 'SYNC'); await bringOld(p, '111222'); out.wrong = [await text(p), await lines(p, id)]; await bringOld(p); await zz(1000); await twice(p); await twice(p); out.then = await both(p, id); out.after = await page(p, 'SYNC'); out.box = await p.evaluate(async id => (await import('/static/field/data.js')).work(id).box.note, id); out.drawers = await p.evaluate(async () => (await indexedDB.databases()).map(x => x.name)); await p.reload(); await says(p, /Welcome back/); await code(p, '730264'); await p.waitForSelector('.status'); out.next = await lines(p, id)
  },
  /** Only her words were refused. The version is written after, when the office would take it, and it'd wait for those words for good. */
  async standson(c, p) {
    const id = await begin(p); await away(id); await write(p, id, 'Left heel wound is 3 cm.'); await sync(p); out.first = await outbox(p); out.gone = await p.evaluate(async id => { const d = await import('/static/field/data.js'); try { d.spend(id, 1); return [!!d.visit(id), 'fine'] } catch (e) { return [!!d.visit(id), String(e)] } }, id); await back(id); await sync(p); await ready(p, id); await sign(p, id); await twice(p); out.then = await outbox(p); out.home = await page(p, 'FD01'); await p.locator('.content button', { hasText: 'The office said no' }).first().click(); await zz(400); out.sync = [await p.evaluate(() => location.hash), await page(p, 'SYNC')].join(' '); if (/Send them all again/.test(out.sync)) await tap(p, 'Send them all again'); else for (const [k] of out.then) await row(p, k === 'entry' ? 'Something you entered' : k === 'sign' ? 'Your signature' : 'A version of the note', 'Send it again'); await zz(900); await twice(p); await twice(p); out.last = await both(p, id)
  },
})
