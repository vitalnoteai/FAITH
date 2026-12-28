// The same as faith/adapt/__init__.py, on the device, from the same lists. It needs no signal and brings nothing in from outside.
// tests/test_step4_adapt.py runs both over every made-up visit and finds no difference. Change the words in rules/adapt-*.csv, never here.
let L = null, SMALL = new Map(), EXACT = new Map(), BY, ALWAYS, PLACED = new Map(), CLEAN = new Map(), PLAIN = new Map();
export function load(lists) { L = lists; for (const m of [PLACED, CLEAN, PLAIN]) m.clear(); index(); return L.version; }
export const version = () => L && L.version, sections = () => L.sections;

const rx = (p, flags = "i") => { const k = flags + p; let r = SMALL.get(k); if (!r) SMALL.set(k, r = new RegExp(p, flags)); r.lastIndex = 0; return r; };
const at = (p, text, i) => { const r = rx(p, "iy"); r.lastIndex = i; return r.exec(text); };
const keep = (map, k, make) => { let v = map.get(k); if (v === undefined) { if (map.size > 20000) map.clear(); map.set(k, v = make()); } return v; };
const words = (t) => t.trim() ? t.trim().split(/\s+/).length : 0;

function number(said) {
  const w = said.toLowerCase().split(/[\s-]+/).filter((x) => x !== "and"), got = [], out = []; let i = 0, k = 0;
  if (w.length === 1 && L.ones.indexOf(w[0]) >= 0 && L.ones.indexOf(w[0]) < 13) return said;
  while (i < w.length) {
    const x = w[i++], ten = L.tens.indexOf(x), one = L.ones.indexOf(x);
    if (ten >= 0) { let n = 10 * (ten + 2); const u = L.ones.indexOf(w[i]); if (u >= 1 && u < 10) { n += u; i++; } got.push(["n", n]); }
    else if (one >= 0) got.push(["n", one]); else got.push([x, 0]);
  }
  const last = () => out[out.length - 1];
  while (k < got.length) {
    let [kind, n] = got[k++];
    if (kind === "hundred" || kind === "thousand") {
      const size = kind === "hundred" ? 100 : 1000; n = (out.length ? parseFloat(out.pop()) : 1) * size;
      if (k < got.length && got[k][0] === "n" && got[k][1] < size) n += got[k++][1];
      out.push(n < 100000 ? String(Number(n.toPrecision(6))) : String(Math.trunc(n)));
    } else if (kind === "point") {
      let tail = ""; while (k < got.length && got[k][0] === "n" && got[k][1] < 10) tail += got[k++][1];
      if (tail) out.push((out.length && !last().includes(".") ? out.pop() : "0") + "." + tail);
    } else if (kind === "oh") {
      if (out.length && k < got.length && got[k][0] === "n" && got[k][1] < 10 && last().length === 1) out[out.length - 1] += "0" + got[k++][1];
    } else {
      const before = got[(k - 2 + got.length) % got.length];
      if (out.length && last().length === 1 && last() !== "0" && n >= 10 && n < 100 && before[0] === "n") out[out.length - 1] += n;
      else if (out.length && /^\d+$/.test(last()) && +last() >= 90 && +last() < 110 && n < 10 && before[0] === "n") out[out.length - 1] += "." + n;
      else out.push(String(n));
    }
  }
  return out.join(" ");
}

/** The same letters without their accents, so a name like Raúl is one word and not two. Only for finding things. What she wrote stays the way she wrote it. */
const fold = (t) => /^[\x00-\x7f]*$/.test(t) ? t : t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[\u2080-\u2089]/g, (c) => c.charCodeAt(0) - 0x2080);
export const plain = (text) => keep(PLAIN, text, () => fold(text).replace(rx(L.shorts, "g"), (m) => L.short[m.replace(/\s+/g, " ")]).replace(/\u2019/g, "'").toLowerCase()
  .replace(rx(L.spoken, "gi"), number).replace(/(\d) over (\d)/g, "$1/$2"));
const matches = (kind, text) => L.phrases[kind].some((p) => rx(p).test(text));

function index() {
  BY = new Map(); ALWAYS = [];
  L.words.forEach((row, i) => {
    const keys = new Set(); let all = false;
    for (const w of row[4].replace(/^\^+/, "").toLowerCase().trim().split(/\s+/)[0].split("/")) {
      const m = /^\w{1,3}/.exec(w); if (w.includes("#") || w.includes("&") || !m || (m[0].length < 3 && w[m[0].length] === "*")) { all = true; break; } keys.add(m[0]);
    }
    if (all) ALWAYS.push(i); else for (const k of keys) BY.has(k) ? BY.get(k).push(i) : BY.set(k, [i]);
  });
}

export const place = (text) => keep(PLACED, text, () => {
  const t = plain(text), best = new Map(), rows = new Set(ALWAYS);
  for (const k of t.match(/(?<!\w)\w{1,3}/g) || []) for (const i of BY.get(k) || []) rows.add(i);
  for (const i of [...rows].sort((a, b) => a - b)) {
    const [s, p, w, origin, why] = L.words[i]; if (!rx(p).test(t)) continue;
    const was = best.get(s); best.set(s, !was ? [w, origin, why, 0] : [Math.max(was[0], w), w > was[0] ? origin : was[1], w > was[0] ? why : was[2], Math.min(3, was[3] + 1)]);
  }
  for (const [s, p, w] of L.not) if (best.has(s) && rx(p).test(t)) { const b = best.get(s); best.set(s, [b[0] + w, b[1], b[2], b[3]]); }
  if (!best.size) return [null, 0, "unknown", "", null];
  const order = [...best].map(([s, b]) => [s, b[0] + b[3], L.sections.indexOf(s), b]).sort((a, b) => b[1] - a[1] || a[2] - b[2]), [s, w, , b] = order[0];
  return [s, w, b[1], b[2], order.length > 1 && w - order[1][1] <= L.close ? order[1][0] : null];
});

export function fixes(text) {
  const out = []; let from = 0; if (!rx(L.fixed).test(text)) return out;
  const kind = (x) => /^(left|right)$/i.test(x) ? "side" : rx(L.day).test(x) ? "day" : rx(L.nth).test(x) ? "nth" : "number", p = new RegExp(L.fix, "ig");
  for (;;) {
    p.lastIndex = from; const m = p.exec(text); if (!m) return out;
    const end = m.index + m[0].length, a = at(L.value, m[0], 0)[0], b = at(L.value, text.slice(end), 0)[0];
    if (kind(a) === kind(b) && a.toLowerCase() !== b.toLowerCase()) { out.push([m.index, end, a, b]); from = end; } else from = m.index + a.length;
  }
}

export const clean = (text) => keep(CLEAN, text, () => {
  let t = text; for (const [a, b] of fixes(text).reverse()) t = t.slice(0, a) + t.slice(b);
  return t.replace(rx(L.um, "gi"), "").replace(/\s+/g, " ").replace(/\s+([,.;:])/g, "$1").replace(/^[ ,;]+|[ ,;]+$/g, "");
});

/** Where someone's own words are quoted. A quote stays whole, so half of what a patient said never lands somewhere else. */
const quoted = (text) => [...text.matchAll(/(?<![^\s(])["\u201c](?=[\p{L}\p{N}_])[^"\u201d\n]*["\u201d]/gu)].map((m) => [m.index, m.index + m[0].length]);
function pieces(text, stops) {
  let at_ = [[0, 0]], extra = [0], joins = [false]; const taken = [...fixes(text), ...quoted(text)], first = Math.min(...[text.indexOf(","), text.indexOf(":")].filter((x) => x > 0), text.length), listing = place(clean(text.slice(0, first)))[1] >= 10;
  for (const m of text.matchAll(new RegExp(L.gap, "gi"))) {
    const s = m.index, e = s + m[0].length; if (e >= text.length || s <= at_[at_.length - 1][1] || taken.some(([a, b]) => a < e && e <= b)) continue;
    const said = m[0].replace(/[\s,]+/g, " ").trim().toLowerCase(), joined = !!said && said !== "and" && said !== "so", opens = !!at(L.opens, text, e), before = text.slice(at_[at_.length - 1][1], s);
    if (!(joined || m[0].includes(",") || opens) || (rx(L.holds).test(before) && !(joined && rx(L.ends).test(before)))) continue;
    at_.push([s, e]); joins.push(joined); extra.push(joined && !rx(L.only_um).test(said) ? -3 : opens && at(L.mine, text, e) ? -3 : joined ? 0 : opens && listing && text.includes(":") ? 6 : opens && stops ? 3 : opens ? 0 : listing ? 6 : 3);
  }
  if (at_.length === 1) return [[0, text.length]];
  at_ = at_.slice(0, 40); const cost = words(text) > 12 ? L.split : 8, n = at_.length, best = [[0, null, null]], ends = [...at_.slice(1).map((x) => x[0]), text.length];
  for (let j = 1; j <= n; j++) {
    best[j] = null;
    for (let i = Math.max(0, j - 12); i < j; i++) {
      if (!best[i]) continue;
      const here = clean(text.slice(at_[i][1], ends[j - 1])); let [s, w] = place(here); if (w < L.enough) s = null;
      if (!i && j < n && joins[j] && words(here) <= 5 && matches("attach", plain(here))) { s = "attach"; w = 9; }
      const v = best[i][0] + (s === null ? 0 : s !== best[i][2] ? Math.min(w, 12) : 3) - (i ? cost + extra[i] : 0);
      if (!best[j] || v > best[j][0]) best[j] = [v, i, s];
    }
  }
  const out = []; for (let j = n; j;) { const i = best[j][1]; out.push([at_[i][1], ends[j - 1]]); j = i; }
  return out.reverse();
}

export function split(text) {
  const hard = [], said = quoted(text); let from = 0;
  for (const m of text.matchAll(/[.!?](?=\s|$)|[;\n]|(?<=[.!?])["\u201d](?=\s|$)/g)) { if (said.some(([a, b]) => a < m.index && m.index < b - 1) || m[0] === "." && rx(L.title).test(text.slice(from, m.index))) continue; hard.push([from, /["\u201d]/.test(m[0]) ? m.index + 1 : m.index]); from = m.index + 1; }
  hard.push([from, text.length]);
  const trim = ([a, b]) => { const t = text.slice(a, b); return [a + at(L.lead, t, 0)[0].length, b - /[\s,;]*$/.exec(t)[0].length]; };
  return hard.map(trim).filter(([a, b]) => a < b).flatMap(([a, b]) => pieces(text.slice(a, b), hard.length > 2).map(([i, j]) => trim([a + i, a + j]))).filter(([a, b]) => a < b && /[\p{L}\p{N}]/u.test(text.slice(a, b)));          // a letter in any alphabet
}

function known(section, origin, text) {
  const t = plain(text);
  if (matches("told", t) && !["orders", "coordination", "signatures", "interventions"].includes(section)) return "told";
  if (matches("carried", t) && ["assessment", "skin", "diagnoses", "medicines"].includes(section)) return "carried";
  return origin === "seen" && (section === "assessment" || section === "skin") && /\d/.test(t) ? "measured" : origin;
}
const bare = (t) => plain(t).replace(/^[ .]+|[ .]+$/g, ""), up = (t) => /^(?!\u03bc|[a-z][A-Z]|mg\b)[a-z\u00e0-\u00f6\u00f8-\u00fe\u0100-\u017f\u03b1-\u03c9\u0430-\u045f]/.test(t) ? t[0].toUpperCase() + t.slice(1) : t;          // a capital \u00b5 looks just like an M, and \u00b5g must never read as Mg

export function sort(entries, visit = {}) {
  const lines = [], unsorted = [], dropped = [], listed = new Set((visit.diagnoses || []).map(bare));
  for (const e of entries) {
    const text = e.text.replace(/[\u00a0\u2000-\u200a\u202f\u3000]/g, " "); let last = null;
    for (const [a, b] of split(text)) {
      const raw = text.slice(a, b), said = clean(raw); for (const [i, j, x, y] of fixes(raw)) dropped.push({ n: e.n, said: x, kept: y, words: raw.slice(i, j).trim() });
      if (!said) continue;
      let [section, score, origin, why, maybe] = place(said);
      if (e.section) { section = e.section; score = 99; why = "entered there"; maybe = null; }
      else if (listed.has(bare(said))) { section = "diagnoses"; score = 99; origin = "carried"; why = "on the diagnosis list"; maybe = null; }
      const few = words(said) <= 5;
      if (last && !e.section && (score < L.enough || (few && matches("attach", plain(said)) && score < 9) || (few && score === 4))) { last.text += ". " + up(said); last.to = b; last.parts.push([a, b]); continue; }
      if (score < L.enough) { unsorted.push({ n: e.n, from: a, to: b, text: said }); last = null; continue; }
      last = { section, text: up(said), n: [e.n], origin: known(section, origin, said), why, maybe, sure: score >= L.sure && !maybe && words(said) <= L.long, parts: [[a, b]], from: a, to: b }; lines.push(last);
      if (last.origin === "carried") { const m = /\d{4}-\d\d-\d\d/.exec(said); last.first_dated = m ? m[0] : visit.listed_on || null; if (!last.first_dated) last.origin = "unknown"; }
    }
  }
  const two = twice(lines), held = new Set(two.flatMap((q) => q.lines));
  return { lines: lines.filter((l) => !held.has(l)), unsorted, dropped, two };
}

/** Every number in it that has a name: what it is, when it was taken (sitting, after walking), and the number. */
export function readings(text) {
  const t = plain(text), out = [];
  for (const [name, p] of L.things) {
    const M = [...t.matchAll(new RegExp(p, "gi"))]; let cut = 0, lead = "";
    M.forEach((m, i) => { // "142/80 sitting and 120/70 standing" is one of each, so a word goes with the number it's beside
      const end = m.index + m[0].length, z = M[i + 1]?.index, before = lead || t.slice(Math.max(cut, m.index - 12), m.index); let rest = t.slice(end).split(rx(L.next))[0]; if (z !== undefined) rest = rest.slice(0, z - end);
      lead = (z !== undefined && end + rest.length === z && rest.match(new RegExp(`(?:,|\\b(?:and|then|but)\\b)\\s*((?:${L.when}\\s*)+)$`, "i"))?.[1]) || "";
      rest = rest.slice(0, rest.length - lead.length); cut = end + rest.length; out.push([name, ((before + rest).match(new RegExp(L.when, "gi")) || []).join(" "), m[1]]);
    });
  }
  return out;
}

export function twice(lines) {
  const got = new Map(), out = [];
  for (const l of lines) for (const [what, when, v] of readings(l.text)) { const k = what + "|" + when; if (!got.has(k)) got.set(k, [what, when, []]); got.get(k)[2].push([v, l]); }
  for (const [key, [what, when, l]] of got) { const values = [...new Set(l.map((x) => x[0]))]; if (values.length > 1) out.push({ what, when, key, values, lines: [...new Set(l.map((x) => x[1]))], about: nums(l.map((x) => x[1])) }); }
  return out;
}
const num = (l) => (Array.isArray(l.n) ? l.n[0] : l.n), nums = (A) => [...new Set(A.map(num))].sort((a, b) => a - b);

export const needed = (visit) => L.sections.filter((s) => (visit.sections || []).includes(s));
const row = (kind, section, v) => L.asks.find((r) => r.kind === kind && (!r.section || r.section === section) && (r.visits === "*" || r.visits.split(" ").includes(v.type)) && (r.who === "*" || r.who.split(" ").includes(v.discipline)));

export function ask(got, visit) {
  const lines = got.lines, no = visit.not_done || {}, out = [], every = [...lines, ...got.two.flatMap((q) => q.lines)], full = new Set(every.map((l) => l.section)), bare = {}, has = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
  for (const [s, f, why] of [["assessment", (l) => matches("homebound", plain(l.text)), "Only how hard it is to leave home is here, and nothing about what was found."], ["interventions", (l) => L.things.some(([, p]) => rx(p).test(plain(l.text))), "Only a reading is here, and nothing about what was done."]])
    if (full.has(s) && every.filter((l) => l.section === s).every(f)) { bare[s] = why; full.delete(s); }          // something's there, and it doesn't answer what the section asks
  if (visit.type === "AIDE_SUP" && full.has("aide_plan")) full.add("narrative");
  const add = (kind, section, why, r, more = {}) => { r = r || row(kind, section, visit); if (r) out.push({ kind, section, question: r.question, why, order: +r.order, ...more }); };
  for (const q of got.two) { const V = q.values.slice(0, -1); add("two", q.lines[0].section, `${V.length < 2 ? "Both " : ""}${V.join(", ")} and ${q.values.at(-1)} were ${V.length > 1 ? "all " : ""}given for ${q.what}${q.when ? ", " + q.when : ""}.`, null, { values: q.values, what: q.what, when: q.when, key: q.key, about: q.about }); }
  const signs = lines.filter((l) => l.section === "vital_signs").map((l) => plain(l.text)).join(" "), thin = full.has("vital_signs") && !got.two.length && !/\d\/\d/.test(signs) && (signs.match(/\d+(?:\.\d+)?/g) || []).length < 3;
  if (thin && needed(visit).includes("vital_signs") && !has(no, "vital_signs")) add("empty", "vital_signs", "Only part of the vital signs was entered.");
  for (const s of needed(visit)) if (!full.has(s) && !has(no, s)) add("empty", s, bare[s] || "This kind of visit needs it, and nothing was entered.");
  if (L.skilled.includes(visit.type) && !has(no, "interventions") && !has(no, "need")) {
    const text = lines.filter((l) => !["vital_signs", "diagnoses", "signatures"].includes(l.section)).map((l) => plain(l.text)).join(". ");
    if (full.has("interventions") && !L.needs.some(([, p, who]) => who.includes(visit.discipline) && rx(p).test(text))) add("need", "interventions", "Nothing entered so far shows a skilled need.");
    const phrase = "A common phrase stands alone here, and it doesn't say what happened.";
    for (const s of needed(visit)) {
      const said = lines.filter((l) => l.section === s).map((l) => plain(l.text)), more = said.filter((t) => !matches("stock", t));
      if (!said.length || more.length === said.length || has(no, s) || s === "vital_signs") continue;
      if (s === "interventions") { const missing = ["did", "response"].find((k) => !more.some((t) => matches(k, t))); if (missing && !out.some((q) => q.kind === "need")) add("stock", s, phrase, row("stock", missing, visit)); }
      else if (!more.length) add("stock", s, phrase, row("empty", s, visit));
    }
  }
  for (const r of visit.rules || []) if (!has(no, r.section) && !(r.met && lines.some((l) => rx(r.met).test(plain(l.text))))) add("rule", r.section, r.why, r, { rule: r.rule ?? null });
  const pos = (s) => { const i = L.sections.indexOf(s); return i < 0 ? 5 : i; };
  return out.map((q, i) => [q, i]).sort((a, b) => a[0].order - b[0].order || pos(a[0].section) - pos(b[0].section) || a[1] - b[1]).map((x) => x[0]);
}

/** What a line says beside the number that was the wrong one, and the words that number was in, a run at a time. off is [[the thing, when it was taken, its wrong values]]. Nothing back when the two can't be told apart. */
function beside(text, off) {
  const fine = readings(text).filter((r) => !off.some(([what, when, v]) => r[0] === what && r[1] === when && v.includes(r[2]))), said = (s) => readings(s).some((r) => off.some(([what, , v]) => r[0] === what && v.includes(r[2])) && !fine.some((y) => y.join("|") === r.join("|"))); // one number can be wrong sitting and right standing
  const bits = text.split(/([,;.] | and )/i), all = bits.map((_, i) => i).filter((i) => i % 2 === 0), keep = all.filter((i) => !said(bits[i])), left = keep.map((i, n) => (n ? bits[i - 1] : "") + bits[i]).join("");
  const there = readings(left), gone = []; if (keep.length === all.length || said(left) || !fine.every((r) => there.some((y) => y[0] === r[0] && y[2] === r[2]))) return null;
  if (!left || /^taken at \d+:\d\d [AP]M$/.test(left)) return ["", [text]];
  for (const i of all) if (!keep.includes(i)) { if (gone.length && !keep.includes(i - 2)) gone[gone.length - 1] += bits[i - 1] + bits[i]; else gone.push(bits[i]); }
  return [left, gone];
}

export function draft(entries, say = {}, visit = {}) {
  const get = (k, d) => say[k] || d, placed = get("placed", {}), picked = get("picked", {}), opened = get("opened", {}), struck = get("struck", []), has = (o, k) => Object.prototype.hasOwnProperty.call(o, k); visit = { ...visit, not_done: get("not_done", {}) };
  const keep = entries.filter((e) => !struck.includes(e.n)), got = sort(keep, visit), dropped = got.dropped, two = [], when = Object.fromEntries(keep.map((e) => [e.n, e.at || ""])); let rest = got.unsorted, lines = [];
  const key = (l) => `${num(l)}:${l.from}`, every = new Map(got.two.flatMap((q) => q.lines.map((l) => [key(l), l]))), is = new Map([...every.keys()].map((k) => [k, {}])); // is: what each question makes of a line. in, off, both, loose, or still asked
  const said = (what, when) => (l) => new Set(readings(l.text).filter((r) => r[0] === what && r[1] === when).map((r) => r[2])), was = (at, l) => { const n = picked[at + " as of"]; return n == null || (Array.isArray(n) ? n.includes(num(l)) : num(l) <= n); }; // was: whether this line was on the page when they answered
  /** The numbers they said are right, and the lines they weren't asked about. */
  const right = (at, A, in_) => { const p = picked[at], fresh = A.filter((l) => !was(at, l)); return [new Set(p === "both" ? A.filter((l) => !fresh.includes(l)).flatMap((l) => [...in_(l)]) : [].concat(p)), fresh]; };
  /** The number they picked is gone, and only one they said was wrong is left. It doesn't slip back in. They say where it goes. */
  const alone = (at, A, in_) => { const [yes, after] = right(at, A, in_); return Array.isArray(picked[at + " as of"]) && !after.length && !A.some((l) => [...in_(l)].some((v) => yes.has(v))); };
  for (const q of got.two) {
    const in_ = said(q.what, q.when), vals = (A) => q.values.filter((v) => A.some((l) => in_(l).has(v))), say_ = (A, what) => { for (const l of A) is.get(key(l))[what] = true; };
    const all = q.lines.filter((l) => placed[key(l)] !== "out"), about = nums(all); // one they left out isn't one of the two any more
    const at = [q.key, q.what].find((k) => has(picked, k) && (k === q.key || picked[k] === "both" || q.values.includes(picked[k]))); // an answer from before step 12 didn't say when, so it counts where that number was asked about
    if (at === undefined) { if (vals(all).length > 1) { two.push({ ...q, values: vals(all), lines: all, about }); say_(all, "asked"); } continue; }
    const [yes, after] = right(at, all, in_), fresh = after.filter((l) => [...in_(l)].some((v) => !yes.has(v))), stays = all.filter((l) => [...in_(l)].every((v) => yes.has(v))); // an answer is about what was on the page when it was given. A reading that wasn't there is asked about again
    if (vals(all).length < 2) { if (alone(at, all, in_)) say_(all, "loose"); continue; }
    const again = all.filter((l) => fresh.includes(l) || stays.includes(l));
    if (fresh.length && vals(again).length > 1) { two.push({ ...q, values: vals(again), lines: again, about }); say_(again, "asked"); }
    for (const l of all) if (again.includes(l)) say_([l], "in"); else if ([...in_(l)].some((v) => yes.has(v))) say_([l], "both"); else (is.get(key(l)).off ||= []).push([q.what, q.when, [...in_(l)].sort(), [q.values.filter((v) => yes.has(v)), vals(again), [...yes].sort()].find((V) => V.length)?.join(" and ") || ""]);
  }
  for (const at of Object.keys(picked).filter((k) => k.includes("|") && has(picked, k + " as of") && !got.two.some((q) => q.key === k))) {
    const i = at.indexOf("|"), in_ = said(at.slice(0, i), at.slice(i + 1)), A = got.lines.filter((l) => in_(l).size);
    if (alone(at, A, in_)) { rest.push(...A.map((l) => ({ n: num(l), from: l.from, to: l.to, text: l.text }))); got.lines = got.lines.filter((l) => !A.includes(l)); }
  }
  for (const [k, l] of every) {
    const a = is.get(k); if (a.asked) continue;
    const at = { n: num(l), from: l.from, to: l.to }, two_ = a.both || a.loose ? null : a.off ? beside(l.text, a.off) : ["", []];
    if (!two_ || a.in && a.off && !two_[0]) { rest.push({ ...at, text: l.text }); continue; } // a number they picked and one they didn't, in one breath. They say it again, or place it
    const [left, gone] = two_; for (const [, , v, want] of a.off || []) dropped.push({ n: num(l), said: v.join(", "), kept: want, words: gone.join(", "), cut: gone });
    if (!a.off) got.lines.push(l);
    else if (L.things.some(([, p]) => rx(p).test(plain(left)))) got.lines.push({ ...l, text: up(left) }); // the other readings in that line still stand
    else if (left) rest.push({ ...at, text: left }); // words that may have been about the wrong number. They say where those go
  }
  for (const l of [...got.lines, ...rest]) {
    const to = placed[`${num(l)}:${l.from}`];
    if (to === "out") dropped.push({ n: num(l), said: l.text, kept: "", words: l.text });
    else if (L.sections.includes(to) && !l.section) lines.push({ section: to, text: up(l.text), n: [l.n], origin: "unknown", why: "placed by the clinician", maybe: null, sure: true, parts: [[l.from, l.to]], from: l.from, to: l.to, moved: true });
    else if (L.sections.includes(to)) lines.push({ ...l, section: to, why: "placed by the clinician", maybe: null, sure: true, moved: true });
    else if (l.section) lines.push(l);
  }
  rest = rest.filter((u) => !has(placed, `${u.n}:${u.from}`)); const pos = (s) => L.sections.indexOf(s), at_ = (l, s) => l.section === s;
  lines = lines.map((l, i) => [l, i]).sort(([a, i], [b, j]) => pos(a.section) - pos(b.section) || a.n[0] - b.n[0] || a.from - b.from || i - j).map((x) => x[0]);
  const note = { lines, unsorted: rest, dropped, two }; note.questions = ask(note, visit);
  const show = L.sections.filter((s) => needed(visit).includes(s) || lines.some((l) => at_(l, s)) || two.some((q) => q.lines.some((l) => at_(l, s)))), seen = (s) => !!opened[s] && lines.every((l) => !at_(l, s) || opened[s] >= when[l.n[0]]);
  note.sections = show.map((s) => [s, lines.filter((l) => at_(l, s)).length]).map(([s, n]) => [s, n, s === "interventions" && n > 0 && visit.not_done.need || ""]).map(([s, n, need]) => ({ section: s, n, opened: seen(s), answer: need || visit.not_done[s] || "", no_need: !!need, asks: note.questions.filter((q) => q.section === s).length }));
  note.left = [...(rest.length ? [{ kind: "unsorted", section: "", n: rest.length }] : []), ...note.questions.filter((q) => ["two", "empty", "need"].includes(q.kind)).map((q) => ({ kind: q.kind, section: q.section, n: 1 })), ...note.sections.filter((s) => !s.opened).map((s) => ({ kind: "open", section: s.section, n: 1 }))];
  return note;
}
