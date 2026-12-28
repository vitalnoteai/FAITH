// Keep the secret out of HTTP request URLs, access logs and referrers.
(() => {
  const form = document.getElementById('owner-password')
  const input = form.elements.token
  if (location.hash) {
    input.value = location.hash.slice(1)
    history.replaceState(null, '', location.pathname)
  }
  if (!/^[A-Za-z0-9_-]{43}$/.test(input.value)) {
    form.textContent = 'Open the complete link from your email or request a new one.'
  }
})()
