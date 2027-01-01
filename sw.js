// Offline-Speicher: Programmteile sofort, Flugzeuge beim ersten Laden
const C='vector-16c',CORE=["LICENSE.txt", "data/welt-4b66e62e.bin", "icon-180.png", "icon-192.png", "icon-512.png", "index.html", "lib/three.min.js", "manifest.webmanifest", "v16c/airports.js", "v16c/boot.js", "v16c/cabin.js", "v16c/common.js", "v16c/de.js", "v16c/ext.js", "v16c/fx.js", "v16c/gfx.js", "v16c/main.js", "v16c/mats.js", "v16c/planes.js", "v16c/sound.js", "v16c/traffic.js", "v16c/weather.js", "v16c/world.js"];
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(CORE)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!=C&&x!='vector-daten').map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!='GET'||u.origin!=location.origin)return;const d=u.pathname.includes('/data/');
 if(e.request.mode=='navigate'){e.respondWith(fetch(e.request).then(r=>{const k=r.clone();caches.open(C).then(c=>c.put('./index.html',k));return r}).catch(()=>caches.match('./index.html')));return}
 e.respondWith(caches.match(e.request).then(m=>m||fetch(e.request).then(r=>{if(r.ok){const k=r.clone();caches.open(d?'vector-daten':C).then(c=>c.put(e.request,k))}return r})))});
