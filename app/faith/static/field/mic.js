// Dictation. A browser's own speech recognition usually sends the sound to a company outside, so FAITH only offers it where the device can do it by itself.
// The microphone is on only while its button says so. No sound is kept or sent, only the words. The microphone on the phone's keyboard works in every box too.
import { refresh, state, toast } from './kit.js'
import { it, work } from './data.js'
const R = globalThis.SpeechRecognition || globalThis.webkitSpeechRecognition; let can = false, on = null
export const canListen = () => can
/** Asks the browser once. A browser run by a test crashes on the question, so it isn't asked there. */
export async function look() { try { can = !navigator.webdriver && !!R?.available && await R.available({ langs: ['en-US'], processLocally: true }) === 'available' } catch { can = false } }
export function stop() { if (on) { const r = on; on = null; state.listening = ''; r.stop() } }
export const finishDictation = () => on?.stop()  // Accept the final words until onend when stopping manually.
export function listen(key, add) {
  if (on) return finishDictation()
  const owner = it.here, r = on = new R(); r.lang = 'en-US'; r.processLocally = true; r.continuous = true; r.interimResults = false; state.listening = key
  // A result can arrive after stop() while a different patient's chart is open.
  r.onresult = (e) => { if (on !== r || owner !== it.here) return; for (let i = e.resultIndex; i < e.results.length; i++) if (e.results[i].isFinal) { add(e.results[i][0].transcript.trim()); if (it.here) work(it.here).box.spoke = key } refresh() }
  r.onerror = (e) => { toast(e.error === 'not-allowed' ? 'The microphone is off for FAITH. Typing works.' : 'Dictation stopped. Typing works.') }; r.onend = () => { if (on === r) { on = null; state.listening = ''; refresh() } }; r.start(); refresh()
}
document.addEventListener('visibilitychange', () => { if (document.hidden) stop() })
