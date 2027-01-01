// Offline-Speicher: Programmteile sofort, Flugzeuge beim ersten Laden
const C='vector-15e',CORE=["LICENSE.txt", "data/welt-4b66e62e.bin", "icon-180.png", "icon-192.png", "icon-512.png", "index.html", "lib/three.min.js", "manifest.webmanifest", "v15e/boot.js", "v15e/cabin.js", "v15e/ext.js", "v15e/fx.js", "v15e/gfx.js", "v15e/main.js", "v15e/planes.js", "v15e/sound.js", "v15e/traffic.js", "v15e/weather.js", "v15e/world.js"];
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(CORE)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!=C&&x!='vector-daten').map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!='GET'||u.origin!=location.origin)return;const d=u.pathname.includes('/data/');
 if(e.request.mode=='navigate'){e.respondWith(fetch(e.request).then(r=>{const k=r.clone();caches.open(C).then(c=>c.put('./index.html',k));return r}).catch(()=>caches.match('./index.html')));return}
 e.respondWith(caches.match(e.request).then(m=>m||fetch(e.request).then(r=>{if(r.ok){const k=r.clone();caches.open(d?'vector-daten':C).then(c=>c.put(e.request,k))}return r})))});
