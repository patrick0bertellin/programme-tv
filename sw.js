// Programme TV : cache de l'application + cache de la grille (6 h)
const APP = 'ptv-app-v10', DATA = 'ptv-data-v1', MAXAGE = 6*3600*1000;
const SHELL = ['./', 'index.html', 'manifest.webmanifest', 'icon-180.png', 'icon-512.png'];
self.addEventListener('install', e => { e.waitUntil(caches.open(APP).then(c => c.addAll(SHELL))); self.skipWaiting(); });
self.addEventListener('activate', e => { e.waitUntil(self.clients.claim()); });
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (u.hostname === 'xmltvfr.fr') { e.respondWith(grid(e.request)); return; }
  if (u.origin === location.origin) e.respondWith(fetch(e.request.mode==='navigate'?e.request.url:e.request,{cache:'no-cache'}).then(r => { const c = r.clone(); caches.open(APP).then(x => x.put(e.request, c)); return r; }).catch(() => caches.match(e.request)));
});
async function grid(req) {
  const cache = await caches.open(DATA), hit = await cache.match(req.url);
  const age = hit ? Date.now() - +(hit.headers.get('x-ptv-time') || 0) : Infinity;
  if (hit && age < MAXAGE && req.cache !== 'reload') return hit;
  try {
    const r = await fetch(req.url, { cache: 'no-store' });
    if (!r.ok) throw new Error(r.status);
    const body = await r.blob(), h = new Headers(r.headers); h.set('x-ptv-time', String(Date.now()));
    await cache.put(req.url, new Response(body, { headers: h }));
    return new Response(body, { headers: r.headers });
  } catch (err) {
    if (hit) { const h = new Headers(hit.headers); h.set('x-ptv-cache', '1'); return new Response(await hit.blob(), { headers: h }); }
    throw err;
  }
}
