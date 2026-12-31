// Service worker do Platinas: o app funciona offline depois da primeira abertura.
// - Arquivos do app e guias: rede primeiro (sempre a versão nova), cache como reserva offline.
// - Imagens das cartas (Fandom/Wikia/Wikipedia/PSNProfiles): cache primeiro, em um cache separado que não é apagado nas atualizações.
const CACHE = 'platinas-v54';
const IMG = 'platinas-img';
const MAPA = 'platinas-mapa', MAPA_MAX = 800; // imagens dos mapas: guarda so as ultimas, para nao encher o aparelho
const FILES = ['./', 'index.html', 'style.css', 'app.js', 'manifest.webmanifest', 'guides/index.json', 'data/psn.json', 'data/trofeus.json', 'data/mapa-gta6.json', 'data/mapa-witcher3-white_orchard.json', 'data/mapa-witcher3-velen.json', 'data/mapa-witcher3-skellige.json', 'data/mapa-witcher3-kaer_morhen.json', 'data/mapa-witcher3-toussaint.json', 'data/mapa-witcher3-mil_contos.json', 'data/mapa-witcher3-ilha_neblina.json', 'data/mapa-witcher3-vizima.json', 'data/mapa-avalon-guampas.json', 'data/mapa-avalon-fortaleza.json', 'data/mapa-avalon-guampas-lista.json', 'data/mapa-avalon-sanatorio.json', 'data/mapa-avalon-cuanacht.json', 'data/mapa-avalon-espadas.json', 'data/mapa-avalon-sarras.json', 'map.js', 'vendor/leaflet/leaflet.js', 'vendor/leaflet/leaflet.css', 'icons/logo.png', 'icons/trofeus/p.webp', 'icons/trofeus/g.webp', 'icons/trofeus/s.webp', 'icons/trofeus/b.webp', 'icons/logo-gta6.svg', 'icons/logo-witcher.svg', 'icons/logo-avalon.svg', 'icons/logo-patapon.svg', 'icons/icon-192.png', 'icons/icon-512.png'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((ks) => Promise.all(ks.filter((k) => k !== CACHE && k !== IMG && k !== MAPA).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});
self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (/\.nocookie\.net$|^upload\.wikimedia\.org$|^img\.psnprofiles\.com$|^cdn\.cloudflare\.steamstatic\.com$|^(www\.)?powerpyx\.com$|^files\.vgtimes\.com$/.test(url.hostname)) {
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
  if (url.hostname === 'gta6.fbritoferreira.com' || (url.origin === location.origin && url.pathname.includes('/mapas/'))) {
    e.respondWith(
      caches.open(MAPA).then((c) =>
        c.match(req).then((hit) =>
          hit || fetch(req).then((r) => {
            if (r.ok) e.waitUntil(c.put(req, r.clone()).then(() => c.keys()).then((ks) => Promise.all(ks.slice(0, Math.max(0, ks.length - MAPA_MAX)).map((k) => c.delete(k)))).catch(() => {}));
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
