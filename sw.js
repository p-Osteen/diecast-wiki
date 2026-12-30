// Keeps the wiki usable without internet: the list, and the pages of the releases in your collection.
const VERSION = 'dw-v1', IMAGES = 'dw-img1', BASE = new URL('./', self.location).href;
const SHELL = ['', 'css/style.css', 'css/page.css', 'js/site.js', 'js/search.js', 'js/app.js', 'js/car.js', 'js/counts.js', 'data/order.json', 'data/minigt.json', 'data/tarmac.json', 'data/poprace.json', 'data/almostreal.json', 'manifest.webmanifest', 'img/icons/icon.svg', 'img/icons/icon-192.png'].map(p => BASE + p);

self.addEventListener('install', e => { e.waitUntil(caches.open(VERSION).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())); });
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k.startsWith('dw-') && k !== VERSION && k !== IMAGES).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

// js/app.js asks for the pages of your collection to be kept. Done again only when the data or the collection has changed.
self.addEventListener('message', e => {
  const { save, mark } = e.data || {}; if (!Array.isArray(save)) return;
  e.waitUntil(caches.open(VERSION).then(async c => {
    const was = await c.match(BASE + 'saved-releases'); if (was && await was.text() === mark) return;
    for (let i = 0; i < save.length; i += 6) await Promise.all(save.slice(i, i + 6).map(async u => { const r = await fetch(u, { cache: 'no-cache' }); if (r.ok) await c.put(u, r); }));
    await c.put(BASE + 'saved-releases', new Response(mark));
  }).catch(() => {}));
});

const NOT_SAVED = `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>No internet | Diecast Wiki</title><script src="${BASE}js/site.js"></script><link rel="stylesheet" href="${BASE}css/style.css"></head><body><main class="wrap"><div class="empty" style="margin-top:32px"><p><b>No internet connection.</b></p><p>This page is not saved on this device. Reconnect to the internet to view it.</p><a class="btn" style="text-decoration:none" href="${BASE}">All releases</a></div></main></body></html>`;

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET' || !req.url.startsWith(BASE)) return;       // photos on other sites are left to the browser
  if (req.url.startsWith(BASE + 'img/')) {
    e.respondWith(caches.open(IMAGES).then(async c => {
      const hit = await c.match(req);
      const fresh = fetch(req).then(res => { if (res.ok) c.put(req, res.clone()); return res; });
      if (!hit) return fresh;
      e.waitUntil(fresh.catch(() => {}));
      return hit;
    }));
    return;
  }
  // Newest first; the saved copy is for when there is no internet
  e.respondWith(fetch(req).then(res => {
    if (res.ok) { const copy = res.clone(); caches.open(VERSION).then(c => c.put(req, copy)); }
    return res;
  }).catch(async () => await caches.match(req, { ignoreSearch: true })
    || (/\/(r|models)\//.test(req.url) ? new Response(NOT_SAVED, { headers: { 'content-type': 'text/html; charset=utf-8' } }) : await caches.match(BASE)) || Response.error()));
});
