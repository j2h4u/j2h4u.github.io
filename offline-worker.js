const assets = /* OFFLINE_ASSETS */ [];
const cacheName = "contact-card-" + "BUILD_VERSION";
const shell = "/?extended";
const assetURLs = new Set(assets.map(path => new URL(path, self.location.origin).href));

self.addEventListener("install", event => {
  event.waitUntil((async () => {
    const cache = await caches.open(cacheName);
    await cache.addAll(assets.map(path => new Request(path, { cache: "reload" })));
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", event => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) {
      if (key.startsWith("contact-card-") && key !== cacheName) await caches.delete(key);
    }
    await self.clients.claim();
  })());
});

self.addEventListener("fetch", event => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== "GET" || url.origin !== self.location.origin) return;

  if (request.mode === "navigate" && url.pathname === "/") {
    event.respondWith((async () => {
      try {
        const response = await fetch(request);
        if (response.ok) return response;
      } catch {}
      return (await (await caches.open(cacheName)).match(shell)) || Response.error();
    })());
  } else if (assetURLs.has(request.url)) {
    event.respondWith((async () => {
      return (await (await caches.open(cacheName)).match(request)) || fetch(request);
    })());
  }
});
