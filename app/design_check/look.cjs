// Puts a finished screen beside its design and says how they differ.
//   node look.cjs --design DESIGN_FOLDER --app http://127.0.0.1:8080 --login cody:PASSWORD [--be PERSON] [--day 2026-06-16T10:30] [--out FOLDER] [--sizes 1440x1000,820x1180,390x844] OP01=/ CL01=/patients/MU-0001
// DESIGN_FOLDER is a copy of docs/design/faith with edition 1.3 built (see README.md here).
// For each screen and size it saves SID-WIDTH.png (design left, app right) and prints: pieces the design has that the app doesn't,
// the other way round, text styles that differ, sideways overflow, and buttons too small to press.
const { chromium } = require('playwright'), fs = require('fs'), path = require('path')
const a = process.argv.slice(2), opt = {}, screens = []
for (let i = 0; i < a.length; i++) a[i].startsWith('--') ? opt[a[i].slice(2)] = a[++i] : screens.push(a[i])
const out = opt.out || 'look', sizes = (opt.sizes || '1440x1000').split(',').map(s => s.split('x').map(Number))
const D = path.resolve(opt.design || 'design'), flow = /^(RF|CN|ADP|BD)/, fam = /^PF/
const page_ = id => 'file://' + (flow.test(id) ? D + '/1.3/FAITH-Agency.html' : fam.test(id) ? D + '/1.3/FAITH-Patient-Family.html' : D + '/1.3/desktop/FAITH-Desktop.html') + '#' + id
const read = () => {
  const root = document.querySelector('.stage,.workArea,.authPage,.famPage,main') || document.body, bag = {}, style = {}, small = [], frames = {}
  const see = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 }
  root.querySelectorAll('*').forEach(e => {
    if (!see(e) || e.closest('svg') && e.tagName !== 'svg' || e.closest('dialog')) return
    let t = e.tagName.toLowerCase(); if (t === 'a' || t === 'button' || t === 'span' && e.classList.contains('btn')) t = 'press'
    const k = t + [...e.classList].filter(c => !/^(on|selected|legacyAction|ico)$/.test(c)).sort().map(c => '.' + c).join(''); bag[k] = (bag[k] || 0) + 1
    if (e.classList.length && !style[k]) { const s = getComputedStyle(e); style[k] = [s.fontFamily.split(',')[0], s.fontSize, s.fontWeight, s.color, s.backgroundColor, s.borderRadius, s.padding, s.display].join(' | ') }
    if (t === 'press') { const r = e.getBoundingClientRect(); if (r.height < 32 || r.width < 32) small.push(e.innerText.trim().slice(0, 30) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height)) }
  })
  const wide = [...document.querySelectorAll('body *')].filter(e => see(e) && !e.closest('.grid-scroll,.routeTabs,.workRail,dialog,svg,.workNav,[class*=scroll]') && e.getBoundingClientRect().right > innerWidth + 2).map(e => e.tagName + '.' + e.className).slice(0, 5)
  return { bag, style, small: [...new Set(small)].slice(0, 8), wide, cut: document.documentElement.scrollWidth > innerWidth + 2 }
}
;(async () => {
  fs.mkdirSync(out, { recursive: true }); const b = await chromium.launch(), app = await b.newContext({ bypassCSP: true }), des = await b.newContext(), p = await app.newPage(), q = await des.newPage(), bad = []
  p.on('console', m => m.type() === 'error' && bad.push(m.text())); p.on('pageerror', e => bad.push(String(e)))
  const [login, pw] = (opt.login || 'cody:').split(/:(.*)/)
  await p.goto(opt.app + '/sign-in'); await p.fill('[name=login]', login); await p.fill('[name=password]', pw); await Promise.all([p.waitForNavigation(), p.click('form .btn.primary')])
  const send = (url, form) => p.evaluate(([u, f]) => fetch(u, { method: 'POST', body: new URLSearchParams({ ...f, csrf: document.body.dataset.csrf || document.querySelector('[name=csrf]').value }) }).then(r => r.status), [url, form])
  if (opt.day) { const [d, t] = opt.day.split('T'); await send('/clock', { day: d, time: t || '23:59' }) }
  if (opt.be) await send('/be', { person: opt.be })
  for (const s of screens) for (const [w, h] of sizes) {
    const [id, u] = s.split(/=(.*)/); await app.addCookies([{ name: 'faith_w', value: opt.touch || 'desk', url: opt.app }])
    await p.setViewportSize({ width: w, height: h }); await q.setViewportSize({ width: w, height: h })
    const r = await p.goto(opt.app + u); await q.goto(page_(id)); await q.waitForTimeout(250); await p.waitForTimeout(250); await p.evaluate(() => document.fonts.ready)
    for (const x of [p, q]) await x.addStyleTag({ content: '.viewport,.workArea,.stage{overflow:visible!important;height:auto!important}.desk,#mainFrame{height:auto!important;min-height:100vh}' }).catch(() => {})
    const mine = await p.evaluate(read), its = await q.evaluate(read), one = await q.screenshot({ fullPage: true }), two = await p.screenshot({ fullPage: true })
    const f = `${out}/${id}-${w}.png`, m = await b.newPage(); await m.setViewportSize({ width: w * 2 + 24, height: 400 })
    await m.setContent(`<body style="margin:0;background:#fff;display:flex;gap:24px;align-items:flex-start"><img src="data:image/png;base64,${one.toString('base64')}" width=${w}><img src="data:image/png;base64,${two.toString('base64')}" width=${w}>`); await m.waitForTimeout(150); await m.screenshot({ path: f, fullPage: true }); await m.close()
    console.log(`\n== ${id} at ${w}  ${u}  ${r.status()}  ${f}`)
    const missing = Object.keys(its.bag).filter(k => !mine.bag[k]), more = Object.keys(mine.bag).filter(k => !its.bag[k]), diff = Object.keys(its.style).filter(k => mine.style[k] && mine.style[k] !== its.style[k])
    if (missing.length) console.log(' design has, app does not:', missing.slice(0, 40).join('  '))
    if (more.length) console.log(' app has, design does not:', more.slice(0, 40).join('  '))
    for (const k of diff.slice(0, 14)) { const x = its.style[k].split(' | '), y = mine.style[k].split(' | '); console.log(`  ${k}: ` + ['font', 'size', 'weight', 'color', 'back', 'round', 'pad', 'display'].map((n, i) => x[i] !== y[i] ? `${n} ${x[i]} -> ${y[i]}` : '').filter(Boolean).join(', ')) }
    if (mine.cut || mine.wide.length) console.log(' TOO WIDE:', mine.wide.join('  ')); if (mine.small.length) console.log(' small buttons:', mine.small.join('; '))
  }
  if (bad.length) console.log('\nBROWSER ERRORS:', [...new Set(bad)].join('\n')); await b.close()
})()
