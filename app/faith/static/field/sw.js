// Keeps the app itself on the device, so it opens with no signal. No patient is ever kept here: anything under /field/api goes to the office or nowhere.
const KEEP = 'faith-VERSION', FILES = [/*FILES*/]
self.addEventListener('install', (e) => e.waitUntil(caches.open(KEEP).then((c) => c.addAll(['/field', ...FILES].map((f) => new Request(f, { cache: 'reload' })))).then(() => self.skipWaiting())))
self.addEventListener('activate', (e) => e.waitUntil(caches.keys().then((all) => Promise.all(all.filter((k) => k.startsWith('faith-') && k !== KEEP).map((k) => caches.delete(k)))).then(() => self.clients.claim())))
self.addEventListener('fetch', (e) => {
  const u = new URL(e.request.url); if (e.request.method !== 'GET' || u.origin !== location.origin) return
  if (e.request.mode === 'navigate' && u.pathname === '/field') e.respondWith(caches.match('/field').then((r) => r || fetch(e.request)))
  else if (u.pathname.startsWith('/static/')) e.respondWith(caches.match(u.pathname).then((r) => r || fetch(e.request)))
})
