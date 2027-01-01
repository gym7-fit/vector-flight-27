// Offline-Speicher: Programmteile sofort, Flugzeuge beim ersten Laden
const C='vector-16b',CORE=["LICENSE.txt", "data/welt-4b66e62e.bin", "icon-180.png", "icon-192.png", "icon-512.png", "index.html", "lib/three.min.js", "manifest.webmanifest", "v16b/airports.js", "v16b/boot.js", "v16b/cabin.js", "v16b/common.js", "v16b/de.js", "v16b/ext.js", "v16b/fx.js", "v16b/gfx.js", "v16b/main.js", "v16b/mats.js", "v16b/planes.js", "v16b/sound.js", "v16b/traffic.js", "v16b/weather.js", "v16b/world.js"];
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(CORE)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!=C&&x!='vector-daten').map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!='GET'||u.origin!=location.origin)return;const d=u.pathname.includes('/data/');
 if(e.request.mode=='navigate'){e.respondWith(fetch(e.request).then(r=>{const k=r.clone();caches.open(C).then(c=>c.put('./index.html',k));return r}).catch(()=>caches.match('./index.html')));return}
 e.respondWith(caches.match(e.request).then(m=>m||fetch(e.request).then(r=>{if(r.ok){const k=r.clone();caches.open(d?'vector-daten':C).then(c=>c.put(e.request,k))}return r})))});
