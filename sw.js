const C = 'orbis-v421', LIB = 'orbis-lib'; let pending = false;
/* LIB keeps the code libraries ORBIS needs to start. It is never cleared on an update, so opening the app does not depend on downloading them again. */
const bn = t => +(((t || '').match(/name="orbis-build" content="(\d+)"/) || [])[1]) || 0;
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(C).then(c => c.addAll([new Request('/', { cache: 'no-cache' }), '/icon-orbis-s-192.png'])).catch(() => { })); });
self.addEventListener('activate', e => { e.waitUntil((async () => { let had = false; for (const k of await caches.keys()) if (k !== C && k !== LIB) { had = true;
    try { const lib = await caches.open(LIB), oc = await caches.open(k); for (const rq of await oc.keys()) if (new URL(rq.url).hostname === 'cdn.jsdelivr.net' && !(await lib.match(rq))) { const rs = await oc.match(rq); if (rs) await lib.put(rq, rs); } } catch { }
    await caches.delete(k); } await self.clients.claim();
  /* an older version was running: tell open windows; the page refreshes quietly at a safe moment (no intro / welcome screen) */
  if (had) for (const w of await self.clients.matchAll({ type: 'window' })) { try { w.postMessage({ orbis: 'update' }); } catch { } } })()); });
self.addEventListener('fetch', e => {
  const r = e.request; if (r.method !== 'GET') return; const u = new URL(r.url);
  if (u.origin === location.origin && u.pathname.startsWith('/test')) return; /* the TEST copy is never cached */
  if (u.origin === location.origin && u.searchParams.has('vchk')) return; /* the version check must always see the live site, never the saved copy */
  if (u.origin === location.origin) {
    if (u.pathname.endsWith('.webmanifest') || /\/(icon|apple-touch)/.test(u.pathname)) { e.respondWith(fetch(r, { cache: 'no-cache' }).catch(() => caches.match(r))); return; }
    if (r.mode === 'navigate' || u.pathname === '/' || u.pathname.endsWith('.html')) {
      /* fetch the live version; fall back to the saved copy when the internet is slow or off */
      pending = false;
      e.respondWith((async () => {
        const c = await caches.open(C), key = u.pathname.startsWith('/pilot') ? '/pilot/' : '/', old = await c.match(key), oldTxt = old ? await old.clone().text() : null;
        const net = fetch(r.url, { cache: 'no-cache', credentials: 'same-origin' }).then(async res => {
          if (res.ok) { const copy = res.clone(), t = await res.clone().text();
            /* the web host can briefly serve an older copy after an update: never go back to an older build (stops refresh loops) */
            if (oldTxt !== null && bn(oldTxt) && bn(t) <= bn(oldTxt)) return res;
            await c.put(key, copy); /* PILOT: the pilot copy and the main copy are saved separately */
            if (oldTxt !== null && oldTxt !== t) { pending = true; const all = await self.clients.matchAll({ type: 'window' }); all.forEach(w => w.postMessage({ orbis: 'update' })); } }
          return res; }).catch(() => old);
        /* NET-FIRST: open the newest version when the internet answers within 1.5 s (so reopening ORBIS always shows the latest update); otherwise open the saved copy at once */
        if (old) { e.waitUntil(net.catch(() => { })); const quick = await Promise.race([net.then(async res => { if (!res || !res.ok || res === old) return null; try { const t = await res.clone().text(); return bn(t) >= bn(oldTxt) ? res : null; } catch { return null; } }).catch(() => null), new Promise(r => setTimeout(() => r(null), 1500))]); return quick || old; }
        return net;
      })());
      return;
    }
    e.respondWith(caches.match(r).then(m => m || fetch(r).then(res => { if (res.ok) { const cp = res.clone(); caches.open(C).then(c => c.put(r, cp)); } return res; })));
    return;
  }
  if (u.hostname === 'cdn.jsdelivr.net') {
    e.respondWith(caches.open(LIB).then(c => c.match(r).then(m => { const net = fetch(r).then(res => { c.put(r, res.clone()).catch(() => { }); return res; }).catch(() => m); return m || net; })));
  }
});

self.addEventListener('message', e => { if (e.data && e.data.orbis === 'check' && pending && e.source) e.source.postMessage({ orbis: 'update' }); });
self.addEventListener('push', e => {
  let d = {}; try { d = e.data ? e.data.json() : {}; } catch { d = { title: 'ORBIS', body: e.data ? e.data.text() : '' }; }
  e.waitUntil(self.registration.showNotification(d.title || 'ORBIS', { body: d.body || '', icon: '/icon-orbis-s-192.png', badge: '/icon-orbis-192.png', tag: d.tag || undefined, renotify: !!d.tag, data: { url: d.url || '/#punch', tag: d.tag || '', title: d.title || '', body: d.body || '' }, vibrate: [120, 60, 120] }));
});
self.addEventListener('notificationclick', e => {
  e.notification.close(); const U = new URL((e.notification.data && e.notification.data.url) || '/', self.location.origin); U.searchParams.set('n', '1'); const D = e.notification.data || {}; if (D.tag) { U.searchParams.set('go', String(D.tag)); if (D.tag === 'appr') { U.searchParams.set('gt', String(D.title || '').slice(0, 120)); U.searchParams.set('gb', String(D.body || '').slice(0, 160)); } } const url = U.href;
  e.waitUntil((async () => {
    const all = await clients.matchAll({ type: 'window', includeUncontrolled: true });
    try { const nc = await caches.open('orbis-nf'); await nc.put('/__nfgo', new Response(JSON.stringify({ tag: D.tag || '', title: D.title || '', body: D.body || '', url: U.pathname + U.hash, at: Date.now() }), { headers: { 'content-type': 'application/json' } })); } catch { }
    for (const c of all) if (c.url.startsWith(self.location.origin)) { try { c.postMessage({ t: 'nfgo' }); } catch { } try { await c.focus(); } catch { } return; }
    await clients.openWindow(url);
  })());
});
