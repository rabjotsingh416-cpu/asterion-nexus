const CACHE='nexus-shell-v1';
const SHELL=['/','/static/css/style.css','/static/js/offline.js','/static/js/app.js'];
self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(SHELL)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{if(e.request.method!=='GET'||new URL(e.request.url).origin!==self.location.origin)return;const p=new URL(e.request.url).pathname;if(!SHELL.includes(p))return;e.respondWith(fetch(e.request).catch(()=>caches.match(p)));});
