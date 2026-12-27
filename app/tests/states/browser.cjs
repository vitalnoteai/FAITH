// The seven patterns in a real browser, with a line that's slow, that drops and that comes back. node browser.cjs setup.json SCENE prints what it saw as one line of JSON
const { chromium } = require('playwright'), fs = require('fs'), [file, scene] = process.argv.slice(2), S = JSON.parse(fs.readFileSync(file)), at = `http://localhost:${S.port}`, wait = ms => new Promise(r => setTimeout(r, ms))
const out = { errors: [] }
const go = (p, u) => p.goto(at + u, { waitUntil: 'load' }), told = p => p.evaluate(() => (document.querySelector('#snack')?.textContent || '')), text = p => p.evaluate(() => document.body.innerText)
async function person(b, login, size = [1600, 1000]) {
  const c = await b.newContext({ viewport: { width: size[0], height: size[1] } }); c.setDefaultTimeout(+process.env.WAIT || 110000); const p = await c.newPage(); p.on('pageerror', e => out.errors.push(String(e)))
  await go(p, '/sign-in'); await p.fill('[name=login]', login); await p.fill('[name=password]', login === 'cody' ? S.founder : S.password); await Promise.all([p.waitForNavigation(), p.click('form button')]); return p
}
const pressed = async (p, x) => { await Promise.all([p.waitForNavigation(), x.click()]); await p.waitForLoadState() }
const all = {
  // ST01. One list is cut off, one is late, and one never comes at all
  async lists(b) {
    const p = await person(b, S.login), L = '/patterns/queue', first = S.lists[0], second = S.lists[1]; let block = new Set([first]), late = {}, asked = [], broke = new Set()
    await p.route('**/patterns/queue/*', async r => { const k = new URL(r.request().url()).pathname.split('/').pop(); asked.push(r.request().url()); if (block.has(k)) return r.abort(); if (broke.has(k)) return r.fulfill({ status: 500, contentType: 'text/html', body: 'A page that broke' }); const x = late[k]; if (x) { delete late[k]; await wait(x.ms); return r.fulfill({ contentType: 'text/html', body: x.body }).catch(() => { }) } return r.continue() })
    await go(p, L); await p.evaluate(() => { window._told = []; new MutationObserver(() => window._told.push(document.querySelector('#lists-told').textContent)).observe(document.querySelector('#lists-told'), { childList: true, characterData: true, subtree: true }) }); const ready = () => p.waitForFunction(() => ![...document.querySelectorAll('[data-load]')].some(x => x.hasAttribute('aria-busy') || x.querySelector('.st-bars')))
    await ready(); const card = k => p.locator('#list-' + k); out.failed = await card(first).innerText(); out.told1 = await p.textContent('#lists-told')
    block.clear(); await card(first).locator('[data-again]').click(); await ready(); out.back = await card(first).innerText()
    broke = new Set([first]); await p.evaluate(() => window.faithLists()); await ready(); out.broke = await card(first).innerText(); broke.clear(); await p.evaluate(() => window.faithLists()); await ready()
    await p.click('[data-with="due=yes"]'); await ready(); out.filter = await p.getAttribute('[data-with="due=yes"]', 'aria-pressed'); asked.length = 0; out.good = await card(second).innerText()
    await card(second).locator('[data-keep]').first().focus(); out.kept = await p.evaluate(() => document.activeElement.dataset.keep); block = new Set([second]); await p.evaluate(() => { window._told.length = 0; return window.faithLists() }); await ready(); out.old = await card(second).innerText(); out.focus = await p.evaluate(() => document.activeElement.dataset?.keep); out.asked = asked.map(u => new URL(u).search); out.off = await card(second).locator('[data-now]').evaluateAll(l => l.map(x => x.getAttribute('aria-disabled')))
    out.said = await p.evaluate(() => window._told); const here = p.url(); if (out.off.length) await card(second).locator('[data-now]').first().click({ force: true }); await wait(300); out.stayed = p.url() === here
    block.clear(); late[second] = { ms: 1500, body: '<section data-state="empty">An old answer</section>' }; const slow = p.evaluate(() => { window.faithLists() }); await wait(300); await p.evaluate(() => { window.faithLists() }); await wait(2200); await slow; out.newest = await card(second).innerText(); out.filterstill = await p.getAttribute('[data-with="due=yes"]', 'aria-pressed')
  },
  // ST02. A slow first answer, a quick second one, and Escape
  async find(b) {
    const p = await person(b, S.login); await go(p, S.page); const row = p.locator(S.row).first(); await row.focus(); await row.evaluate(x => { x.dataset.here = 1; window.scrollTo(0, 40) }); const url = p.url(); let n = 0, answered = []
    await p.route('**/find?q=*', async r => { const q = new URL(r.request().url()).searchParams.get('q'); n++; if (q === S.q1) await wait(1600); try { await r.continue(); answered.push(q) } catch { } })
    await p.keyboard.press('Control+k'); out.role = await p.evaluate(() => { const d = document.querySelector('dialog[open]'); return [d.id, !!(d.getAttribute('aria-label') || d.getAttribute('aria-labelledby')), document.activeElement.type] })
    await p.keyboard.type(S.q1); await wait(260); await p.keyboard.type(S.q2.slice(S.q1.length), { delay: 10 }); const names = () => p.evaluate(() => [...document.querySelectorAll('dialog[open] [role=option] .name')].map(x => x.textContent))
    await p.waitForFunction(q => { const l = [...document.querySelectorAll('dialog[open] [role=option] .name')]; return l.length && l.every(x => x.textContent.toLowerCase().includes(q)) }, S.q2); out.quick = await names(); out.count = await p.textContent('dialog[open] [role=status]'); await wait(2000); out.after = await names(); out.active = await p.evaluate(() => { const i = document.querySelector('dialog[open] input[type=search]'), a = document.getElementById(i.getAttribute('aria-activedescendant')); return a?.getAttribute('aria-selected') })
    await p.fill('dialog[open] input[type=search]', S.q1); await wait(260); await p.keyboard.press('Escape'); await wait(200); out.closed = await p.evaluate(() => !document.querySelector('dialog[open]')); out.focus = await p.evaluate(() => document.activeElement.dataset.here); await wait(1900); out.stale = await p.evaluate(() => document.querySelectorAll('#finder [role=option]').length); out.same = p.url() === url
    await p.keyboard.press('Control+k'); await p.fill('dialog[open] input[type=search]', S.none); await p.waitForFunction(() => /No matches/.test(document.querySelector('dialog[open]').textContent)); out.none = await p.textContent('dialog[open] [role=status]'); await p.fill('dialog[open] input[type=search]', S.hidden); await wait(900); await p.waitForFunction(() => document.querySelector('dialog[open] [role=status]').textContent !== 'Looking'); out.hidden = await p.textContent('dialog[open] [role=status]')
  },
  // HH-691. A nurse's own phone while the chart is down, and then with no signal either
  async phone(b) {
    const p = await person(b, S.login, [390, 844]); await go(p, '/field'); await p.waitForSelector('input'); const i = p.locator('input'); for (let n = 0; n < await i.count(); n++) await i.nth(n).fill('246810'); await p.click("button:has-text('Set my code')")
    const says = w => p.waitForFunction(w => document.body.innerText.includes(w), w); await says('Open visit'); out.day = await text(p); await p.context().setOffline(true); await p.locator("button:has-text('Open visit'), a:has-text('Open visit')").first().click(); await says('Know before you go in'); out.visit = await text(p); await p.context().setOffline(false)
  },
  // ST03. A chart is open when the job changes in another tab
  async revoked(b) {
    const p = await person(b, 'cody'), be = (q, who) => q.evaluate(async who => { await fetch('/be', { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, body: new URLSearchParams({ csrf: document.body.dataset.csrf, person: who }) }) }, who)
    await go(p, '/more'); await be(p, S.yes); await go(p, S.chart); await go(p, S.chart + '/timeline'); out.before = (await text(p)).includes(S.name); await p.keyboard.press('Control+k'); await p.fill('dialog[open] input[type=search]', S.name.split(' ')[1]); await wait(1200); out.found = await p.evaluate(() => document.querySelectorAll('dialog[open] [role=option]').length)
    const q = await p.context().newPage(); await go(q, '/more'); await be(q, S.no)
    await p.bringToFront(); await p.evaluate(() => window.faithStill()).catch(() => { }); await p.waitForURL(/permissions\?cleared=yes/); await p.waitForLoadState(); const look = async () => ({ url: p.url().replace(at, ''), body: (await p.content()).includes(S.name), title: await p.title(), kept: await p.evaluate(() => JSON.stringify({ ...sessionStorage }) + JSON.stringify({ ...localStorage })), focus: await p.evaluate(() => document.activeElement.textContent.trim().slice(0, 80)) })
    out.after = await look(); await p.goBack().catch(() => { }); await wait(900); await p.waitForLoadState(); out.backed = await look(); await go(p, S.chart); out.asked = await look(); await p.keyboard.press('Control+k'); await p.fill('dialog[open] input[type=search]', S.name.split(' ')[1]); await wait(1200); out.search = await p.evaluate(() => [...document.querySelectorAll('dialog[open] [role=option]')].map(x => x.textContent)); out.caches = await p.evaluate(async () => (await caches.keys()).length)
  },
  // ST04. Two things wrong. One is fixed, and the other stays with every good answer
  async fix(b) {
    const p = await person(b, S.login); await go(p, `/patterns/validation?visit=${S.visit}`); const v = p.locator.bind(p), val = async () => Object.fromEntries(await p.evaluate(() => ['day', 'start', 'end', 'way', 'why'].map(n => [n, document.getElementById('v-' + n).value]))), sel = `.workHead button:has-text("Check it"),button[name=do][value=check]`
    await p.fill('#v-start', '15:00'); await p.fill('#v-end', '14:00'); await p.selectOption('#v-why', { index: 1 }); await pressed(p, v(sel).last()); out.focus1 = await p.evaluate(() => document.activeElement.id); out.wrong1 = await p.evaluate(() => [...document.querySelectorAll('.st-wrong')].map(x => x.id)); out.vals1 = await val(); out.said1 = await p.textContent('#fixes')
    await p.fill('#v-start', S.start); await p.fill('#v-end', S.end); await pressed(p, v(sel).last()); out.wrong2 = await p.evaluate(() => [...document.querySelectorAll('.st-wrong')].map(x => x.id)); out.vals2 = await val(); out.said2 = await p.textContent('#fixes'); await v('.st-jump').first().click(); out.jump = await p.evaluate(() => document.activeElement.id)
    out.tied = await p.evaluate(() => { const i = document.getElementById('v-way'); return [i.getAttribute('aria-invalid'), document.getElementById(i.getAttribute('aria-describedby'))?.textContent] })
  },
  // ST04 on the pages people work on. The form comes back open, with every good answer, and the first thing to fix is where the keyboard is
  async wrong(b) {
    const p = await person(b, S.login); await go(p, S.page); if (S.open) await p.locator(S.open).first().click(); const f = p.locator(S.form).first(); for (const [n, v] of Object.entries(S.fill)) { const i = f.locator(`[name="${n}"]`); if (await i.evaluate(x => x.tagName) === 'SELECT') await i.selectOption(v); else await i.fill(v) }
    await f.evaluate(x => { x.noValidate = true }); await pressed(p, f.locator('button[type=submit],button:not([type])').last()); await wait(300); out.url = p.url().replace(at, ''); out.top = await p.locator('.st-fix').first().innerText(); out.focus = await p.evaluate(() => document.activeElement.className); out.invalid = await p.evaluate(() => [...document.querySelectorAll('[aria-invalid=true]')].map(x => x.name)); out.vals = {}
    for (const n of Object.keys(S.fill)) out.vals[n] = await p.locator(S.form).first().locator(`[name="${n}"]`).inputValue(); await p.locator('.st-fix a').first().click(); out.jump = await p.evaluate(() => document.activeElement.name); out.sheet = await p.evaluate(() => document.querySelector('dialog[open]')?.id || null)
  },
  // ST05. The answer is slow, so it's pressed again, and once more after a reload
  async share(b) {
    const p = await person(b, S.login); await go(p, `/patterns/confirm-release?report=${S.report}&to=${S.to}`); out.focus = await p.evaluate(() => document.activeElement.textContent.trim()); let n = 0; await p.route('**/patterns/confirm-release', async r => { if (r.request().method() !== 'POST') return r.continue(); n++; await wait(1200); await r.continue() })
    const go_ = p.locator('form[action="/patterns/confirm-release"][method=post] button'); await p.evaluate(() => { const x = document.querySelector('form[action="/patterns/confirm-release"][method=post] button'); x.click(); x.click(); x.click() }); await p.waitForNavigation(); await p.waitForLoadState(); out.sent = n; out.said = await told(p); out.page = await text(p); out.left = await p.locator('form[action="/patterns/confirm-release"][method=post]').count()
  },
  // ST06. The visit moves in one tab while it's open in another
  async old(b) {
    const p = await person(b, S.login), q = await p.context().newPage(); q.on('pageerror', e => out.errors.push(String(e))); await go(p, S.page); await go(q, S.page); const move = async (x, start, end) => { const f = x.locator('form[action$="/move"]').first(); await f.locator('[name=start]').fill(start); await f.locator('[name=end]').fill(end); await pressed(x, f.locator('button').last()) }
    await move(q, ...S.theirs); out.theirs = await told(q); await move(p, ...S.mine); out.url = p.url().replace(at, ''); out.said = await told(p); out.page = await text(p)
  },
  // ST08. FAITH does the work, and the answer never gets back to the page
  async dropped(b) {
    const p = await person(b, S.login); await go(p, S.page); if (S.open) await p.locator(S.open).first().click(); const f = p.locator(S.form).first(); for (const [n, v] of Object.entries(S.fill)) { const i = f.locator(`[name="${n}"]`); if (await i.evaluate(x => x.tagName) === 'SELECT') await i.selectOption(v); else await i.fill(v) }
    let body, code; await p.route('**' + S.post, async r => { if (r.request().method() !== 'POST') return r.continue(); body = r.request().postData(); const c = p.context(), was = await c.cookies(), x = await r.fetch({ maxRedirects: 0 }); await c.clearCookies(); await c.addCookies(was); code = x.status(); await r.abort('connectionreset') }); f.locator('button').last().click({ noWaitAfter: true }).catch(() => { }); for (let i = 0; i < 300 && !code; i++) await wait(200); await wait(800); await p.unroute('**' + S.post); out.code = code
    await go(p, S.page); await p.waitForFunction(() => /went through|never reached|can.t tell|turned it down/i.test(document.querySelector('.st-gone')?.textContent || ''), null, { timeout: 60000 }); out.box = await p.innerText('.st-gone'); out.again = await p.evaluate(async ([u, body]) => { const r = await fetch(u, { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, body }); return [r.status, r.redirected] }, [S.post, body]); await go(p, '/patterns/recovery'); out.recovery = await text(p)
  },
}
;(async () => { const b = await chromium.launch(); try { await all[scene](b) } catch (e) { out.stopped = String(e.stack || e).slice(0, 900) } console.log(JSON.stringify(out)); await b.close() })()
