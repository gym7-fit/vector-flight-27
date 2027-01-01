// Offline-Speicher: Programmteile sofort, Flugzeuge beim ersten Laden
const C='vector-19',CORE=["LICENSE.txt", "data/welt-5fdcea07.png", "icon-180.png", "icon-192.png", "icon-512.png", "index.html", "lib/three.min.js", "manifest.webmanifest", "v19/airports.js", "v19/apron.js", "v19/boot.js", "v19/cabin.js", "v19/common.js", "v19/de.js", "v19/ext.js", "v19/fx.js", "v19/gfx.js", "v19/main.js", "v19/mats.js", "v19/ops.js", "v19/plan.js", "v19/planes.js", "v19/route.js", "v19/sound.js", "v19/sys.js", "v19/traffic.js", "v19/weather.js", "v19/world.js"];
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(CORE)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!=C&&x!='vector-daten').map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!='GET'||u.origin!=location.origin)return;const d=u.pathname.includes('/data/');
 if(e.request.mode=='navigate'){e.respondWith(fetch(e.request).then(r=>{const k=r.clone();caches.open(C).then(c=>c.put('./index.html',k));return r}).catch(()=>caches.match('./index.html')));return}
 e.respondWith(caches.match(e.request).then(m=>m||fetch(e.request).then(r=>{if(r.ok){const k=r.clone();caches.open(d?'vector-daten':C).then(c=>c.put(e.request,k))}return r})))});
