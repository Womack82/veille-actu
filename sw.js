/* Veille actu : toujours la version en ligne d'abord, la copie en memoire seulement hors connexion. */
const CACHE = "veille-actu-v1";
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET" || new URL(req.url).origin !== location.origin) return; // images des medias, polices : sans interception
  e.respondWith(
    fetch(req, { cache: "no-store" })
      .then(r => {
        if (r.ok && !req.url.includes("/txt/")) { const c = r.clone(); caches.open(CACHE).then(x => x.put(req, c)); }
        return r;
      })
      .catch(() => caches.match(req, { ignoreSearch: true }).then(r => r || Response.error()))
  );
});
