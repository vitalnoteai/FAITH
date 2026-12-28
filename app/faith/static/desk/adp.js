// ADAPT at a desk: ADP1 to ADP4 (docs/design/faith/1.3/adapt.js). The design's own pieces, under their own names.
// The words are the clinician's. Rules sort them, and nothing here writes a sentence.
import { soon, d, h, t, esc, val, state, toast, closeSheet, cut, tap, icon, v, pid, all, work, note, url, x, modal, ask, act, fail, go, refresh, clear, start } from './work.js'
import { against, blockers, changedSince, copy, copyReview, copyLabel, elsewhere, kindOf, leaveOut, LONG, loose, me, NAMES, origin, places, putBack, reads, receipt, sayWhy, sentFor, stillOpen, stop_, throwAway, ticked, whyNot, written } from '../field/visit.js'
import { split as cutUp } from '../field/adapt.js'
import { canListen, listen } from '../field/mic.js'

const div = (c, ...s) => h(`<div class="${c}">${t(s)}</div>`), pack = (...s) => div('stack', ...s), pair = (...s) => div('between', ...s), split = (a, b) => div('adp-split', a, b)
const pill = (s, c = 'cyan') => h(`<span class="pill ${c}">${t(s)}</span>`), button = (l, f, type = 'secondary', ico = '', extra = '') => tap([ico ? icon(ico, 20) : '', l], f, 'action ' + type, '', extra), jump = (to, l, type = 'primary', ico = 'arrow') => button(l, () => go('ADP' + to), type, ico)
const card = (title, body, right = '', foot = '') => h(`<section class="box">${title ? `<div class="boxHead"><h2>${t(title)}</h2>${t(right)}</div>` : ''}<div class="boxBody">${t(body)}</div>${foot ? `<div class="boxFoot">${t(foot)}</div>` : ''}</section>`)
const told = (title, says, c = 'cyan') => h(`<div class="note ${c}"><strong>${t(title)}</strong><p>${t(says)}</p></div>`), row = (a, b) => h(`<div class="pairRow"><div>${t(a)}</div><div>${t(b)}</div></div>`), detail = (a, b) => h(`<div class="detail"><strong>${t(a)}</strong><div class="small muted">${t(b)}</div></div>`)
const mark = (ic, s, c = 'muted') => h(`<div class="adp-mark small ${c}">${t(icon(ic, 19))}<span>${t(s)}</span></div>`), para = (s) => h(`<p class="adp-copy">${t(s)}</p>`), error = (id = '') => h(`<p class="red small" role="alert" data-error${id}></p>`)
const stepButton = (label, step, back = false) => button(h(`<span class="tool-caption">${esc(label)}</span>`), step, back ? 'ghost sqr flip' : 'ghost sqr', 'chevron', `aria-label="${esc(label)}"`)
const modal_ = (title, body) => [h(`<div class="modTop"><h2>${t(title)}</h2><button class="sq" type="button" aria-label="Close" data-close>${t(icon('close'))}<span class="tool-caption">Close</span></button></div>`), div('modalBody', pack(...[body].flat()))]
const TABS = [['ADP1', 'Enter note'], ['ADP2', 'Sections'], ['ADP3', 'Questions'], ['ADP4', 'Review & sign']]
const hero = (id, title, action) => { const p = d.patient(pid()); return div('adp-scope', h(`<div class="pgHead"><div><h1>${t(title)}</h1><div class="muted">${esc(`${p.name} · ${p.id} · ${kindOf(v())}, ${d.day(v().date)}`)}</div></div><div class="actions">${t(action)}</div></div>`), h(`<nav class="mytabs" aria-label="Visit documentation">${t(TABS.map(([k, l]) => tap(l, () => go(k), '', '', k === id ? 'aria-current="page"' : '')))}</nav>`)) }
const entry = (id, l, rows, now = '', hold = '') => h(`<div class="adp-entry"><label for="${id}">${t(l)}</label><textarea id="${id}" data-key="${id}" rows="${rows}" maxlength="8000" placeholder="${esc(hold)}">${esc(val(id, now))}</textarea>${t(error())}</div>`)
const short = (e) => d.hm(e.at).replace(/ [AP]M/, ''), shut = () => d.shut(v()), entryOf = (n) => work().entries.find((e) => e.n === n), signedNow = () => d.standing(v()).signed

// ---- What was said, cut into single facts, and where each one went
/** Every fact in every entry that's in the note, in the order it was said. */
function passages() {
  const N = note(), off = work().say.struck || [], out = []
  for (const e of work().entries) { if (off.includes(e.n)) continue
    for (const [a, b] of cutUp(e.text)) { const l = N.lines.find((y) => y.n.some((n) => (n?.n ?? n) === e.n) && (y.from === a && y.n.length === 1 || (y.parts || []).some(([f, g]) => a < g && f < b) && y.n[0] === e.n)), two = N.two.find((q) => q.lines.some((y) => y.n[0] === e.n && y.from < b && a < y.to)), gone = N.dropped.find((y) => y.n === e.n && (y.cut || [y.words]).some((w) => e.text.slice(a, b).includes(w)))
      out.push({ e, from: a, to: b, text: e.text.slice(a, b), line: l, two, loose: N.unsorted.some((u) => u.n === e.n && u.from < b && a < u.to), gone: !l && !two && gone }) } }
  return out
}
const area = (p) => p.line ? NAMES()[p.line.section] : p.two ? 'Two numbers' : p.gone ? 'Left out' : 'Not placed yet'
const quote = (e, a = 0, z = 0) => div('adp-quote', h(`<div class="adp-tagline">${t(icon(e.how === 'dictate' ? 'mic' : 'edit', 18))}<b>${esc(`${{ dictate: 'Dictation', tap: 'Tapped', type: 'Typed' }[e.how] || 'Entered'} · ${d.hm(e.at)}`)}</b></div>`), para(z ? h(`“${esc(e.text.slice(0, a))}<mark>${esc(e.text.slice(a, z))}</mark>${esc(e.text.slice(z))}”`) : `“${e.text}”`))
function track(P, on, f) {
  const o = Math.floor(on / 4) * 4
  return h(`<div class="flex wrap">${t(P.slice(o, o + 4).map((p, i) => tap(
    `${i + o + 1}. ${area(p)}`, () => f(o + i), 'action ' + (o + i === on ? 'primary' : 'secondary'),
    `Entry ${i + o + 1}, ${area(p)}, ${d.hm(p.e.at)}`, `aria-pressed="${o + i === on}"`)))}</div>`)
}
const pages = (P, on, f) => P.length > 4 ? h(`<div class="flex pager">${t([button('Earlier', () => f(Math.max(0, Math.floor(on / 4) * 4 - 4)), 'ghost', '', on < 4 ? 'disabled title="These are the first ones"' : ''), h(`<span class="muted small">${Math.floor(on / 4) * 4 + 1} to ${Math.min(P.length, Math.floor(on / 4) * 4 + 4)} of ${P.length}</span>`), button('Later', () => f(Math.min(P.length - 1, Math.floor(on / 4) * 4 + 4)), 'ghost', '', Math.floor(on / 4) * 4 + 4 >= P.length ? 'disabled title="These are the last ones"' : '')])}</div>`) : ''

// ---- Questions. What's not sorted is a question too: where does it go?
const keyOf = (q) => q.kind === 'loose' ? `${q.u.n}:${q.u.from}` : `${q.kind}:${q.section}:${q.key || ''}:${q.rule?.id || ''}`
const required = (q, n = note()) => q.kind === 'loose' || n.left.some((l) => l.kind === q.kind && l.section === q.section)
function questions() {
  const n = note(), loose = n.unsorted.map((u) => ({ kind: 'loose', u, question: 'Which section should include this entry?', why: 'Choose a section or leave it out. The original entry stays on file.' }))
  return [...loose, ...n.questions.filter((q) => required(q, n)), ...n.questions.filter((q) => !required(q, n))]
}
const put = (q) => !!state['put:' + keyOf(q)]
const howmany = () => {
  const q = questions(), count = q.filter((a) => required(a)).length
  return count ? pill(`${count} required`, 'warn') : q.length ? pill(`${q.length} optional`) : pill('None open', 'mint')
}
const first = (s) => questions().findIndex((q) => q.section === s), openQ = (i) => { state.q = Math.max(0, i); go('ADP3') }
const moving = (key, text) => modal('Choose a section', para(`“${text}”`), h(`<div class="flex wrap">${t(v().ask.sections.concat(['coordination', 'supplies', 'incidents'].filter((s) => !v().ask.sections.includes(s))).map((s) => button(NAMES()[s], () => act(() => d.decide(v().id, 'placed', key(), s), `In ${NAMES()[s].toLowerCase()} now.`))))}</div>`), button('Leave it out of the note', () => act(() => d.decide(v().id, 'placed', key(), 'out'), 'Left out. It stays in what you entered.'), 'ghost'))

// ---- ADP1
function dictate() {
  const P = passages(), on = Math.min(P.length - 1, state.cue ?? P.length - 1), p = P[on], pick = (i) => { state.cue = i; refresh(); if (innerWidth < 1000) document.querySelector('[data-preview]')?.scrollIntoView({ block: 'nearest' }) }, live = state.listening === 'say', Q = questions(), q = Q[0]
  const composer = shut() ? pack(mark('lock', 'This note is signed. Use Review & sign to see available changes.'), ...typedAfter()) : h(`<div class="stack say">${t([entry('say', live ? 'Listening. Your words land here as text' : P.length ? 'Add another entry' : 'Type or dictate your visit note', P.length ? 3 : 6, '', 'Record what you observed, what you did and how the patient responded.'), pair(canListen() ? button(live ? 'Stop the microphone' : 'Dictate', () => { if (!live) work().box.spoke = true; listen('say', (w) => { work().box.say = `${val('say')}${val('say') && !/\s$/.test(val('say')) ? ' ' : ''}${w}` }) }, live ? 'primary' : 'secondary', live ? 'stop' : 'mic') : mark('mic', 'Dictation is unavailable in this browser. Type your note here.'), button('Add to the note', () => act(async () => { const s = val('say').trim(); if (!s) return { key: 'say', says: 'Enter text before adding it to the note.' }; await d.enter(v().id, s, work().box.spoke ? 'dictate' : 'type'); clear('say', 'spoke'); state.cue = undefined }, 'Added to the note.'), 'primary', 'plus'))])}</div>`)
  return [hero('ADP1', 'ADAPT visit note', jump(2, 'View sections')), split(pack(
    card('Visit entries', pack(composer, P.length ? pack(track(P, on, pick), pair(mark(p.e.how === 'dictate' ? 'mic' : 'edit', `${me()} · ${d.hm(p.e.at)}`), h(`<div class="flex">${t([pages(P, on, pick), button('Review entries', () => { state.part = 0; replay() }, 'secondary', 'file')])}</div>`))) : para('Add the visit details, check the suggested sections and answer required questions before signing.')), P.length ? pill(`${P.filter((y) => y.line).length} of ${P.length} in note`) : pill('No entries')),
    P.length ? card('Original wording', h(`<div class="adp-list scrolls">${t(P.map((y, i) => tap([h(`<b class="adp-stamp">${short(y.e)}</b>`), h(`<span>${esc(y.text)}</span>`)], () => pick(i), 'adp-spoken', '', `aria-pressed="${i === on}"`)))}</div>`), pill(`${P.length} passage${P.length === 1 ? '' : 's'}`)) : ''),
  pack(p ? h(`<div data-preview>${t(card('Section in the note', pack(pair(h(`<h3>${esc(area(p))}</h3>`), pill(short(p.e))), para(p.line?.text || p.text), p.line ? mark('link', `${origin(p.line)} · Source linked`, 'mint') : mark('alert', p.two ? 'You gave two numbers for the same thing.' : p.gone ? 'It isn\'t in the note, and it stays in what you entered.' : 'FAITH isn\'t sure which part this belongs in.', 'warn')), pill(p.line?.moved ? 'You placed it' : p.line ? 'Suggested section' : p.gone ? 'Excluded' : 'Needs review', p.line ? 'cyan' : 'warn'), button('Compare wording', () => compare(p), 'secondary', 'layers')))}</div>`) : '',
    shut() ? card('Signed note', jump(4, 'Review signed note')) : card('Next step', pack(q ? told(q.kind === 'loose' ? 'Not placed yet' : q.section ? NAMES()[q.section] : 'Two numbers', q.kind === 'loose' ? `“${cut(q.u.text, 90)}”` : q.question, 'warn') : told('No open questions', P.length ? 'Check your note before signing.' : 'Add an entry to begin.'), q ? button('Answer questions', () => openQ(0), 'secondary', 'edit') : P.length ? jump(4, 'Review note') : ''), howmany()),
    mark('lock', live ? 'The microphone is on. No sound is kept, only the words.' : 'The microphone is off. Only text is saved.')))]
}
/** Its place in the note right now. Something another device sent can come in while a question is up, and then the number isn't the same. */
const key = (p) => { const e = work().entries.find((y) => y.uid === p.e.uid); return `${e ? e.n : p.e.n}:${p.line?.from ?? p.from}` }
const compare = (p) => modal(area(p), quote(p.e, p.from, p.to), detail('In the note', p.line ? p.line.text : 'Not in the note'), ...tools(p))
const tools = (p) => shut() ? [] : [h(`<div class="flex wrap">${t([button('Edit wording', () => edit(p), 'secondary', 'edit'), button('Move it', () => moving(() => key(p), p.text), 'secondary', 'layers'), p.line?.moved ? button('Put it back', () => act(() => d.decide(v().id, 'placed', key(p)), 'Back where the rules put it.'), 'ghost') : '', button('Leave it out', () => act(() => d.decide(v().id, 'placed', key(p), 'out'), 'Left out. It stays in what you entered.'), 'ghost')])}</div>`)]
/** A change is a new entry in the clinician's own words, in the same place. The first one stays where it was written. */
function edit(p) {
  const k = 'revision:' + key(p); modal(`Edit ${area(p).toLowerCase()}`, quote(p.e, p.from, p.to), words_('revision', k, 'Your wording', 4, p.line?.text || p.text), h('<p class="red small" role="alert" id="revNo"></p>'), pair(cancel(k), h('<button type="button" class="action primary" id="sendit">Update section</button>')))
  document.getElementById('sendit').onclick = () => { const s = document.getElementById('revision').value.trim(); if (!s) { document.getElementById('revNo').textContent = 'Keep the wording or enter your own.'; return } closeSheet(); if (s === (p.line?.text || p.text)) return clear(k); const to = p.line?.section
    act(async () => { const n = await d.enter(v().id, s, 'type', null, k); if (to) for (const [a] of cutUp(entryOf(n).text)) await d.decide(v().id, 'placed', `${n}:${a}`, to); await d.decide(v().id, 'placed', key(p), 'out') }, 'Updated. What you said first is kept.') }
}
function replay() { const P = passages(), i = Math.min(state.part || 0, P.length - 1), p = P[i]; modal('Review entries', pair(pill(`${i + 1} of ${P.length}`), mark('mic', 'Text only. No sound is kept')), track(P, i, (n) => { state.part = n; replay() }), quote(p.e, p.from, p.to), told(area(p), p.line?.text || p.text, p.line ? 'mint' : 'warn'), pair(button('Start over', () => { state.part = 0; replay() }, 'secondary', 'refresh'), i === P.length - 1 ? jump(2, 'See all sections') : button('Next', () => { state.part = i + 1; replay() }, 'primary', 'arrow'))) }

// Both review screens copy the same wording as the note. A signed correction can add or remove sections.
const reviewWords = () => shut() ? reads(x()) : written(x())
const reviewSections = (S, W) => S.concat(W.filter(([k]) => !S.some((s) => s.section === k)).map(([section]) => ({ section, opened: true })))
function copyHold(section) {
  if (!v().may_open || d.twoOf(v())) return 'Review the current version before copying.'
  if (state.listening) return 'Finish dictating before copying.'
  if (pendingEntry()) return 'Finish your unsaved entry before copying.'
  if (d.waitingFor(v().id).some((r) => r.why && ['entry', 'version', 'sign', 'amend'].includes(r.kind))) return 'Resolve the rejected change before copying.'
  if (section && !signedNow() && state.read?.id === v().id && changedSince(x()).includes(section)) return 'Review this change before copying.'
  if (section && note().two.some((q) => q.lines.some((l) => l.section === section))) return 'Resolve the conflicting readings before copying.'
  const c = d.corrected(v())
  if (c?.waiting) return 'Wait for the correction to sync before copying.'
  if (c && !shut()) {
    const { missing, still, why } = against(x())
    if (missing.length || still.length || why.length) return 'Review the previous correction under Review & sign before copying.'
  }
  return ''
}
function quickBox(section, words) {
  const label = NAMES()[section], patient = pid(), signed = shut(), hold = copyHold(section)
  const actionLabel = copyLabel(v(), section, words)
  const copyNow = () => {
    if (document.querySelector('#work[aria-busy]')) return toast('Wait for the current change to finish, then copy.')
    if (!v()?.may_open || v().patient !== patient) return toast('Reopen this visit before copying.')
    const current = reviewWords().find(([k]) => k === section)?.[1]
    const text = document.querySelector(`[data-copy-text="${CSS.escape(section)}"]`)
    if (copyHold(section) || signed !== shut() || words !== current || text?.textContent !== words) {
      refresh()
      return toast('This note changed. Review the latest wording before copying.')
    }
    return copyReview(v(), section, words, () => {
      if (!text.isConnected) return toast('Review the current section and copy again.')
      const range = document.createRange(), selection = window.getSelection()
      range.selectNodeContents(text)
      selection?.removeAllRanges()
      selection?.addRange(range)
      toast('Copy manually with Ctrl+C or Command+C.')
    }, () => { if (text.isConnected) refresh(); soon() })
  }
  const action = hold ? mark('alert', hold, 'warn') : button(actionLabel, copyNow, 'secondary', '', `data-copy-section="${esc(section)}" aria-label="${actionLabel} ${esc(label)}"`)
  return div('adp-quick', h(`<p class="adp-copy" data-copy-text="${esc(section)}">${esc(words)}</p>`),
    div('adp-line', pill(signed ? 'Signed' : 'Draft', signed ? 'mint' : 'violet'), action))
}

// ---- ADP2
const answered = (s) => s.answer ? [told(s.no_need ? 'No skilled need today' : 'Not done', s.answer), shut() ? '' : button('Take that back', () => act(() => d.decide(v().id, 'not_done', s.no_need ? 'need' : s.section), 'Taken back. The question is open again.'), 'ghost')] : []
/** What's typed in a dialog is kept until it's sent, or somebody cancels. Escape only closes it. */
const words_ = (id, k, l, rows, now = '') => h(`<div class="adp-entry"><label for="${id}">${t(l)}</label><textarea id="${id}" data-key="${esc(k)}" rows="${rows}" maxlength="4000">${esc(val(k, now))}</textarea></div>`), cancel = (k) => button('Cancel', () => { clear(k); closeSheet() })
const linesOf = (s) => passages().filter((p) => p.line?.section === s)
function sections() {
  const N = note(), W = reviewWords(), S = reviewSections(N.sections, W), on = S.find((s) => s.section === state.sec) || S[0]; if (!S.length) return [hero('ADP2', 'Visit note sections', jump(1, 'Start note')), told('Nothing is in the note yet', 'Say or type what happened, and each fact shows up in its own section here.')]
  if (!signedNow() && d.any(work()) && !on.opened) d.opened(v().id, on.section).then(soon)
  const L = linesOf(on.section), li = Math.min(state.line || 0, Math.max(0, L.length - 1)), p = L[li], turn = (n) => { state.line = (li + n + L.length) % L.length; refresh() }, words = Object.fromEntries(W), qs = (s) => N.questions.filter((q) => q.section === s)
  const show = (s) => { state.sec = s; state.line = 0; refresh(); if (innerWidth < 1000) document.querySelector('[data-source]')?.scrollIntoView({ block: 'start', behavior: 'smooth' }) }
  return [hero('ADP2', 'Visit note sections', questions().length ? jump(3, 'Answer questions') : jump(4, 'Review & sign')), split(
    card(shut() ? 'Signed sections' : 'Proposed wording', h(`<div class="adp-list">${t(S.map((s) => {
      const w = words[s.section], q = qs(s.section), e = L.length && s === on ? L[0].e : linesOf(s.section)[0]?.e
      return tap([h(`<span class="adp-line"><b>${esc(NAMES()[s.section])}</b><span class="adp-stamp">${e ? short(e) : ''} ${t(icon('chevron', 17))}</span></span>`),
        h(`<span class="adp-copy">${esc(w ? cut(w, 130) : 'Nothing here.')}</span>`),
        q.length ? h(`<span class="adp-gap">${t(pill(q.length > 1 ? `${q.length} questions` : '1 question', 'warn'))}<span>${esc(q[0].question)}</span></span>`) : !s.opened && s !== on && !signedNow() ? h('<span class="adp-gap quiet"><span>Not opened yet</span></span>') : ''],
      () => show(s.section), 'adp-compare', '', `aria-pressed="${s === on}"`)
    }))}</div>`), pill(`${S.length} sections`)),
    pack(h(`<div data-source>${t(words[on.section] ? card(NAMES()[on.section], quickBox(on.section, words[on.section]), pill('Copy to EHR')) : '')}</div>`),
      card('Source comparison', p ? pack(L.length > 1 ? h(`<div class="between"><h3>${esc(NAMES()[on.section])}</h3>${t(h(`<div class="flex">${t([stepButton('Previous fact', () => turn(-1), true), h(`<span class="muted small">${li + 1} of ${L.length}</span>`), stepButton('Next fact', () => turn(1))])}</div>`))}</div>`) : '', quote(p.e, p.from, p.to), h(`<div class="adp-quote adp-proposed"><div class="adp-tagline">${t(icon('file', 18))}<b>${esc(NAMES()[on.section])} · ${esc(origin(p.line))}</b></div>${t(para(p.line.text))}</div>`), ...tools(p), ...answered(on)) : pack(...(on.answer ? answered(on) : [para('Nothing is in this section yet.')])), pill(p?.line.moved ? 'You placed it' : p || on.answer ? 'Original entry' : 'Empty', p || on.answer ? 'mint' : 'warn'), pair(qs(on.section).length ? button('Answer the question', () => openQ(first(on.section)), 'primary', 'edit') : shut() ? '' : button('Add to section', () => add_(on.section), 'secondary', 'plus'), p ? button('Find passage', () => { state.cue = passages().findIndex((y) => key(y) === key(p)); go('ADP1') }, 'ghost', 'mic') : '')),
      mark('shield', 'A change keeps what you said first, and the time you said it.')))]
}
function add_(s) { if (shut()) return toast('This note is signed. Use Review & sign to see available changes.'); const k = 'more:' + s; modal(`Add to ${NAMES()[s].toLowerCase()}`, words_('more', k, 'What do you want to add?', 4), pair(cancel(k), h('<button type="button" class="action primary" id="sendit">Add it</button>'))); document.getElementById('sendit').onclick = () => { const w = document.getElementById('more').value.trim(); if (!w) return toast('Enter text before adding it to the note.'); closeSheet(); act(async () => { const n = await d.enter(v().id, w, 'type', null, k); for (const [a] of cutUp(entryOf(n).text)) await d.decide(v().id, 'placed', `${n}:${a}`, s) }, 'Added.') } }

// ---- ADP3
function clarify() {
  const Q = questions(), i = Math.min(state.q || 0, Math.max(0, Q.length - 1)), q = Q[i], head = hero('ADP3', q ? { loose: 'Place an entry', two: 'Conflicting readings', need: 'Skilled care needed' }[q.kind] || `Clarify ${NAMES()[q.section].toLowerCase()}` : 'Questions', jump(4, 'Review draft', 'secondary', 'file'))
  if (!q) return [head, split(card('No open questions', para(work().entries.length ? 'There are no more questions about the entries in this note.' : 'Questions show up once there\'s something in the note.'), pill('Done', 'mint'), pair(jump(2, 'See the sections', 'secondary', 'layers'), jump(4, 'Review the note'))), told('Before signing', 'Review your entries and verify the wording of each section.'))]
  const id = 'answer:' + keyOf(q), L = q.kind === 'loose' ? [{ e: entryOf(q.u.n), from: q.u.from, to: q.u.to }] : q.kind === 'two' ? note().two.find((y) => y.key === q.key).lines.map((l) => ({ e: entryOf(l.n[0]), from: l.from, to: l.to })) : linesOf(q.section).slice(0, 4), step = (n) => { state.q = (i + n + Q.length) % Q.length; refresh() }, live = state.listening === id, next = () => { state.q = Math.min(i, Math.max(0, questions().length - 1)); refresh(); if (!questions().length) go('ADP4') }
  const choose = q.kind === 'loose' ? h(`<div class="flex wrap">${t(v().ask.sections.concat(['coordination', 'supplies', 'incidents'].filter((s) => !v().ask.sections.includes(s))).map((s) => button(NAMES()[s], () => act(() => d.decide(v().id, 'placed', keyOf(q), s), `In ${NAMES()[s].toLowerCase()} now.`, next))).concat(button('Leave it out', () => act(() => d.decide(v().id, 'placed', keyOf(q), 'out'), 'Left out. It stays in what you entered.', next), 'ghost')))}</div>`)
    : q.kind === 'two' ? h(`<div class="flex wrap">${t(q.values.map((y) => button(y, () => act(() => d.choose(v().id, q, y), `The note says ${y}. ${q.values.length > 2 ? 'The others stay' : 'The other stays'} in what you entered.`, next))).concat(button(q.values.length > 2 ? 'They\'re all right' : 'Both are right', () => act(() => d.choose(v().id, q, q.values), 'They\'re all in the note.', next), 'ghost')))}</div>`) : [entry(id, 'Your answer', 3, '', 'In your own words'), pair(canListen() ? button(live ? 'Stop the microphone' : 'Dictate', () => listen(id, (w) => { work().box[id] = `${val(id)}${val(id) ? ' ' : ''}${w}` }), 'ghost', live ? 'stop' : 'mic') : q.rule ? button('Which rule asks for this', () => modal(q.rule.name, para(q.why), row('Version', q.rule.version), row('In force from', q.rule.starts_on ? `${d.day(q.rule.starts_on)}, ${q.rule.starts_on.slice(0, 4)}` : 'Before FAITH\'s records'), row('Source', q.rule.source), q.rule.where ? mark('file', q.rule.where) : ''), 'ghost', 'file') : '', mark('user', me())), q.kind === 'need' ? button('There was no skilled need today', () => reason('need', 'No skilled need today', next), 'ghost') : ['empty', 'rule'].includes(q.kind) ? button('It wasn\'t done', () => reason(q.section, 'It wasn\'t done', next), 'ghost') : '']
  const putOff = button('Defer question', () => modal('Defer question?', para('The draft will show it\'s still open, and it stays on your list. Required questions still block signing.'), pair(button('Cancel', closeSheet), button('Keep it open', () => { state['put:' + keyOf(q)] = true; state.q = Q.findIndex((item) => !put(item)); if (state.q === -1) { state.q = 0; go('ADP4') } else refresh(); toast('Question left open. You can return from Review.') }, 'primary', 'clock'))), 'secondary', 'clock')
  return [head, split(card(q.kind === 'loose' ? 'Not placed yet' : q.kind === 'two' ? 'Which one is right?' : 'Missing detail', pack(h(`<h2 class="adp-question">${esc(q.question)}</h2>`), para(q.why), mark('file', required(q) ? 'Required before signing' : 'Optional clarification'), choose), h(`<div class="flex">${t([Q.length > 1 ? stepButton('Previous question', () => step(-1), true) : '', pill(put(q) ? 'Deferred' : `${i + 1} of ${Q.length}`, 'warn'), Q.length > 1 ? stepButton('Next question', () => step(1)) : ''])}</div>`), ['loose', 'two'].includes(q.kind) ? putOff : pair(putOff, button('Add to draft', () => act(async () => { const s = val(id).trim(); if (!s) return { key: id, says: 'Enter an answer, or leave the question open.' }; const n = await d.enter(v().id, s, work().box.spoke ? 'dictate' : 'type'); clear(id, 'spoke'); if (q.section && !note().lines.some((l) => l.n[0] === n && l.section === q.section)) for (const [a] of cutUp(entryOf(n).text)) await d.decide(v().id, 'placed', `${n}:${a}`, q.section) }, 'Added to the note.', next), 'primary', 'check'))),
    pack(card('What you said', L.length ? pack(...L.map((p) => quote(p.e, p.from, p.to))) : para('Nothing you said or tapped is about this yet.'), q.section ? pill(NAMES()[q.section]) : ''), told('If you\'re not sure', 'Leave it open. The draft keeps what you said and shows what\'s missing.')))]
}
function reason(s, title, then) { const k = 'reason:' + s; modal(title, words_('words', k, 'Why, in your own words', 3), pair(cancel(k), h('<button type="button" class="action primary" id="sendit">Save the reason</button>'))); document.getElementById('sendit').onclick = () => { const w = document.getElementById('words').value.trim(); if (!w) return toast('A reason goes in the note.'); closeSheet(); act(async () => { await d.decide(v().id, 'not_done', s, w); clear(k) }, 'The note will say so, and why.', then) } }

// ---- ADP4
// Desk forms do not persist after leaving the visit. Reopen the exact field before signing.
const pendingEntry = () => d.left(work()).find(([k]) => k === 'say' || /^(answer|more|revision|reason):/.test(k))
function unfinished() {
  const pending = pendingEntry()
  if (!pending) return null
  const [k, text] = pending, resume = () => {
    if (k === 'say') return go('ADP1')
    const i = questions().findIndex((q) => k === 'answer:' + keyOf(q))
    if (i !== -1) return openQ(i)
    if (k.startsWith('more:')) return add_(k.slice(5))
    if (k.startsWith('reason:') && questions().some((q) => k === 'reason:' + (q.kind === 'need' ? 'need' : q.section))) return reason(k.slice(7), 'Reason for this entry', refresh)
    const p = passages().find((y) => k === 'revision:' + key(y))
    if (p) return edit(p)
    modal('Unsubmitted text', para(text), para('This question or entry has changed. Copy any text you still need before discarding it.'),
      pair(button('Copy text', () => copy(text)), button('Discard text', () => ask('Discard this text?', 'This cannot be undone.', 'Discard', () => { clear(k); refresh() }))))
  }
  return button('Resume unsaved entry', resume, 'primary', 'edit')
}
const typedAfter = () => shut() ? loose(x()).map((l) => pack(told('Typed, and not in this note', `${l.name}: “${cut(l.words, 160)}”`, 'warn'), h(`<div class="flex wrap">${t([button('Copy', () => copy(l.words)), button('Throw it away', () => ask('Throw these words away?', 'Nobody can get them back.', 'Throw them away', () => { throwAway(l); refresh() }), 'ghost')])}</div>`))) : []
function review() {
  const N = note(), st = d.standing(v()), opened = st.signed && !shut(), W = reviewWords(), fixed = d.corrected(v()), diff = st.signed ? [] : changedSince(x()), Q = questions(), stop = blockers(x(), true), P = passages(), linked = P.filter((p) => p.line).length, S = N.sections, seen = S.filter((s) => s.opened).length, side = d.it.pack.route === 'side by side', [r, , c] = receipt(st), unread = S.filter((s) => !s.opened), mine = stillOpen(sentFor(v()).filter((m) => m.kind === 'Handoff')).filter((m) => !m.taken)
  const unsaved = !st.signed && unfinished()
  if (!d.any(work())) return [hero('ADP4', 'Review visit note', unsaved || jump(1, 'Start note')), told(unsaved ? 'Unsaved entry' : 'No visit note yet', unsaved ? 'Resume your entry and add it to the draft before leaving this page.' : 'Type or dictate the visit details first.', unsaved ? 'warn' : 'cyan')]
  const PL = st.signed && !opened && side ? places(x()) : [], tick = (y) => act(async () => { await ticked(x(), y) }, y.gone ? 'It\'s out of the chart.' : 'Chart placement confirmed.'), other = d.twoOf(v()) ? [] : elsewhere(x())
  const hold = copyHold()
  const summary = ({ section }) => {
    const w = W.find(([k]) => k === section)?.[1], q = first(section), e = linesOf(section)[0]?.e, y = PL.find((p) => p.k === section)
    const header = div('adp-line', h(`<h3>${esc(NAMES()[section])}</h3>`), diff.includes(section) ? pill('Changed', 'warn') : '',
      e ? tap([icon('link', 17), ' View entry'], () => { state.sec = section; state.line = 0; go('ADP2') }, 'adp-link', `Where ${NAMES()[section]} came from`) : '')
    return div('adp-summary', header, w && !hold ? quickBox(section, w) : para(w || 'Nothing here.'),
      q >= 0 ? tap([icon('alert', 18), `${put(Q[q]) ? 'Deferred' : 'Open'} · ${cut(Q[q].question, 80)}`], () => openQ(q), 'adp-link warn') : '',
      y?.old && !y.gone ? told('The chart still says', `${stop_(y.old)} Take that out, and put this in.`, 'warn') : '',
      y && w ? pair(y.on ? mark('check', `In the chart, ${d.hm(y.on)}`, 'mint') : mark('clock', 'Not in the chart yet', 'warn'),
        y.on || fixed?.waiting ? '' : button("It's in the chart", () => tick(y), 'primary', 'check')) : '')
  }
  const sign = () => changedSince(x()).length ? (refresh(), toast('The note changed while this page was open. Read what\'s marked, then sign.')) : ask('Sign this version', `You're signing as ${d.person().name}, ${LONG[d.person().role] || d.person().role}. The signature belongs to this version only.`, 'Sign', () => act(async () => { if (d.standing(v()).signed) return refresh(), { says: `This note was signed somewhere else, at ${d.hm(d.standing(v()).signed)}. Read it here.` }; if (changedSince(x()).length || pendingEntry() || blockers(x()).length) return refresh(), { says: 'Something changed just now, so it isn\'t signed. Read it again.' }; await d.sign(v().id) }, 'Signed.'))
  const reopen = () => ask('Change a signed note?', 'It goes back to a draft, and you sign it again. The one you signed is kept.', 'Change it', () => { work().box.open = true; refresh() }), fix = url('CL10')
  const how = st.signed ? [st.inChart ? fix ? button('Correct this note', () => go('CL10'), 'secondary', 'edit') : url('CL09') ? button('View chart note', () => go('CL09'), 'secondary', 'file') : '' : shut() ? button('Change something', reopen, 'secondary', 'edit') : button('Leave it as I signed it', () => { delete work().box.open; d.flush(); refresh() }, 'secondary', 'check'), st.state === 'stuck' ? button('Send it again', () => act(async () => { await d.post('again', v().id, { version: st.version }) }, 'Delivery requested again.'), 'primary', 'refresh') : ''] : unsaved || (
    Q.some((q) => required(q, N)) ? button('Answer required questions', () => openQ(0), 'primary', 'edit')
      : !d.arrived(v()) ? button('Review arrival', () => go('EV01'), 'primary', 'clock')
      : v().scored && !(work().scores || v().scores) ? button('Enter function scores', () => go('EV03'), 'primary', 'file')
      : unread.length ? button(`Open ${NAMES()[unread[0].section].toLowerCase()}`, () => { state.sec = unread[0].section; state.line = 0; go('ADP2') }, 'primary', 'file')
      : stop.length ? button('Review visit closeout', () => go('EV05'), 'secondary', 'file') : button('Sign this note', sign, 'primary', 'edit'))
  return [hero('ADP4', 'Review visit note', button('Back to the visit', () => go('EV05'), 'secondary', 'arrow')), split(
    card(`${kindOf(v())} note`, pack(
      hold ? told('Before you copy', hold, 'warn') : W.length ? told('Copy to EHR', shut() ? 'Paste each section into the matching patient and visit. Verify the wording in the EHR.' : 'Paste each section into the matching EHR field. If you edit it, copy it again.') : '',
      h(`<div class="adp-list">${t(reviewSections(S, W).map(summary))}</div>`)), opened ? pill('Open to change', 'warn') : st.signed ? pill(`Signed ${d.hm(st.signed)}`, 'mint') : pill('Unsigned', 'violet'), mark('file', `${v().name} · ${me()} · ${d.day(v().date)}`)),
    pack(...typedAfter(), ...PL.filter((y) => y.gone).map((y) => card(`Take ${NAMES()[y.k].toLowerCase()} out of the chart`, pack(para(`“${y.old}”`), para('Your note doesn\'t say this any more, so it can\'t stay in the chart.'), button('It\'s out of the chart', () => tick(y), 'primary', 'check')))), diff.length ? card('The note changed while this page was open', pack(para('Something came in from another device. Read what\'s marked before you sign.'), button('I\'ve read it', () => { state.read = null; refresh() }, 'secondary', 'check'))) : '', fixed ? told(`You corrected this note ${d.age(fixed.at)}`, `Because: ${stop_(fixed.why)}${shut() ? '' : ' What you sign now takes the place of that correction, so this note has to say what\'s true now.'}`, shut() ? 'cyan' : 'warn') : '', fixed && !shut() ? (({ missing, still, why }) => card('Next to your correction', pack(...why.flatMap((y) => [detail(`${NAMES()[y.section]}: ${whyNot(y)}`, [y.why, y.now && (y.why ? `This note says: ${y.now}` : y.now)].filter(Boolean).join(' · ')), y.said ? button(`Open ${NAMES()[y.section].toLowerCase()}`, () => { state.sec = y.section; state.line = 0; go('ADP2') }, 'secondary', 'file') : button(y.why ? 'Use that reason' : 'Take that reason out', () => act(() => sayWhy(x(), y), 'Changed.'), 'secondary')]), missing.length ? detail('It says this, and this note doesn\'t', missing.join(' ')) : '', missing.length ? button('Put it in the note\'s box', () => { putBack(x(), missing, 'say'); go('ADP1') }, 'secondary', 'edit') : '', ...still.flatMap((l) => [detail('It took this out, and this note still says it', l.text), button('Leave it out', () => act(() => leaveOut(x(), l), 'Left out. It stays in what you entered.'), 'secondary')]), !missing.length && !still.length && !why.length ? para('Everything in the correction is in this note.') : '')))(against(x())) : '', card('Review status', pack(detail(d.name(pid()), `${pid()} · ${v().name} · ${d.day(v().date)}`), h(`<div class="adp-progress" role="img" aria-label="${seen} of ${S.length} sections opened">${S.map((s) => `<i class="${s.opened ? 'adp-done' : 'adp-pending'}"></i>`).join('')}</div>`), div('', row('Entries in note', pill(`${linked} of ${P.length}`, linked === P.length ? 'mint' : 'cyan')), row('Questions', howmany()), row('Sections opened', pill(`${seen} of ${S.length}`, seen === S.length ? 'mint' : 'warn')), st.signed ? row('Chart receipt', pill(r, c === 'amber' ? 'warn' : c)) : ''), !st.signed && stop.length ? told('Before you can sign', stop.map((y) => y[0]).join('. ') + '.', 'warn') : '', how), pill(st.signed ? 'Signed' : st.again ? 'Changed after signing' : 'Draft', st.signed ? 'mint' : 'cyan')),
      other.length ? card('In the version you didn\'t pick', pack(...other.flatMap((e) => [detail(`${d.day(e.at)}, ${d.hm(e.at)}`, e.text), shut() ? '' : button('Add it to this note', () => act(() => d.bring(v().id, e.uid), 'It\'s in this note now. Check where it went.'), 'secondary', 'edit')]))) : '', mine.map((m) => told(m.cant ? `${m.to || 'They'} can't take it` : `Still waiting on ${m.to || 'an answer'}`, `“${cut(m.words, 140)}” ${m.cant ? 'It\'s still yours. Ask somebody else.' : 'It\'s yours until they take it.'} Signing the note doesn't close it.`, 'warn')), st.signed && !opened && side ? told('Confirm chart placement', 'After checking each section in the EHR, select “It’s in the chart.” Copying alone does not confirm placement. Follow your agency’s signature process.') : '', mark('lock', st.signed ? 'Any change after this makes a new version, and it needs a new signature.' : `Check the wording against your entries. Signing applies only to this version.`)))]
}

const page = (title, body) => ({ title: () => `${title}, ${d.patient(pid()).name}`, draw: () => !v().may_open ? told('You can\'t open this visit', v().why_not, 'warn') : body(), typed: (k) => { const e = document.querySelector('[data-error]'); if (e) e.textContent = ''; document.querySelector(`[data-key="${CSS.escape(k)}"]`)?.removeAttribute('aria-invalid') } })
start({ ADP1: page('ADAPT visit note', dictate), ADP2: page('Visit note sections', sections), ADP3: page('Questions', clarify), ADP4: page('Review visit note', review) }, { modal: modal_, btn: (l, f, c) => button(l, f, c || 'secondary'), pair, group: pack, panel: card, chip: pill, frame: (id, b) => [hero(id, 'Two versions', ''), b], note: told })
