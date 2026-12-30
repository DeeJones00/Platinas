// Service worker do Platinas: o app funciona offline depois da primeira abertura.
// - Arquivos do app e guias: rede primeiro (sempre a versão nova), cache como reserva offline.
// - Imagens das cartas (Fandom/Wikia/Wikipedia/PSNProfiles) e do mapa de GTA VI: cache primeiro, em um cache separado que não é apagado nas atualizações.
const CACHE = 'platinas-v35';
const IMG = 'platinas-img';
const FILES = ['./', 'index.html', 'style.css', 'app.js', 'manifest.webmanifest', 'guides/index.json', 'data/psn.json', 'data/mapa-gta6.json', 'map.js', 'vendor/leaflet/leaflet.js', 'vendor/leaflet/leaflet.css', 'icons/logo.png', 'icons/logo-gta6.svg', 'icons/logo-witcher.svg', 'icons/icon-192.png', 'icons/icon-512.png'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((ks) => Promise.all(ks.filter((k) => k !== CACHE && k !== IMG).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});
self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (/\.nocookie\.net$|^upload\.wikimedia\.org$|^img\.psnprofiles\.com$|^gta6\.fbritoferreira\.com$/.test(url.hostname)) {
    e.respondWith(
      caches.open(IMG).then((c) =>
        c.match(req).then((hit) =>
          hit || fetch(req).then((r) => {
            if (r.ok || r.type === 'opaque') c.put(req, r.clone());
            return r;
          })
        )
      )
    );
    return;
  }
  if (url.origin !== location.origin) return;
  e.respondWith(
    fetch(req, { cache: 'no-cache' }) // sempre revalida (o GitHub Pages guarda 10 min no cache HTTP)
      .then((r) => {
        if (r.ok) {
          const copy = r.clone();
          caches.open(CACHE).then((c) => c.put(req, copy));
        }
        return r;
      })
      .catch(() => caches.match(req))
  );
});
