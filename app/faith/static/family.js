/* Passkeys: the page asks FAITH for a challenge, the phone signs it, and an ordinary form carries the answer back. Nothing else on these pages needs a script of its own. */
(() => {
  const text = b => btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '')
  const bytes = t => Uint8Array.from(atob(t.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0))
  document.querySelectorAll('form[data-passkey]').forEach(f => {
    const b = f.querySelector('button'), told = f.querySelector('[role=status]'), say = t => { told.textContent = t; told.hidden = !t }
    if (!window.PublicKeyCredential || !window.isSecureContext) { b.disabled = true; b.title = 'This browser can\'t use a passkey here'; return say('This browser can\'t use a passkey here. A code works just as well.') }
    b.addEventListener('click', async e => {
      e.preventDefault(); if (b.disabled) return; b.disabled = true; say('')
      try {
        const r = await fetch(f.dataset.passkey, { method: 'POST', headers: { 'X-Csrf': f.elements.csrf.value } })
        if (!r.ok) throw 0
        const o = await r.json(); o.challenge = bytes(o.challenge); if (o.user) o.user.id = bytes(o.user.id); (o.excludeCredentials || []).forEach(x => x.id = bytes(x.id))
        const c = o.user ? await navigator.credentials.create({ publicKey: o }) : await navigator.credentials.get({ publicKey: o }), a = c.response, put = (k, v) => f.elements[k].value = v
        put('client', text(a.clientDataJSON)); if (o.user) put('attestation', text(a.attestationObject)); else { put('id', text(c.rawId)); put('data', text(a.authenticatorData)); put('signature', text(a.signature)) }
        f.submit()
      } catch { b.disabled = false; say(f.dataset.no) }
    })
  })
})()
