/* C.F. Note Service Worker — GitHub Pages offline cache */
const CACHE_NAME = "cfnote-v1";
const PRECACHE_ASSETS = [
  "./",
  "./index.html",
  "./mistakes.html",
  "./exam.html",
  "./%E7%AC%AC1%E7%AB%A0_%E8%B4%A2%E5%8A%A1%E7%AE%A1%E7%90%86%E6%A6%82%E8%AE%BA_%E4%BA%A4%E4%BA%92%E7%89%88.html",
  "./%E7%AC%AC2%E7%AB%A0_%E8%B4%A7%E5%B8%81%E6%97%B6%E9%97%B4%E4%BB%B7%E5%80%BC_%E4%BA%A4%E4%BA%92%E7%89%88.html",
  "./%E7%AC%AC3%E7%AB%A0_%E9%95%BF%E6%9C%9F%E7%AD%B9%E8%B5%84%E6%96%B9%E5%BC%8F_%E4%BA%A4%E4%BA%92%E7%89%88.html",
  "./%E7%AC%AC4%E7%AB%A0_%E8%B5%84%E6%9C%AC%E7%BB%93%E6%9E%84%E5%86%B3%E7%AD%96_%E4%BA%A4%E4%BA%92%E7%89%88.html",
  "./%E7%AC%AC5%E7%AB%A0_%E6%8A%95%E8%B5%84%E5%86%B3%E7%AD%96%EF%BC%88%E5%8E%9F%E7%90%86%2B%E5%AE%9E%E5%8A%A1%EF%BC%89_%E4%BA%A4%E4%BA%92%E7%89%88.html",
  "./%E7%AC%AC6%E7%AB%A0_%E8%90%A5%E8%BF%90%E8%B5%84%E6%9C%AC%E7%AE%A1%E7%90%86_%E4%BA%A4%E4%BA%92%E7%89%88.html",
  "./%E7%AC%AC7%E7%AB%A0_%E5%88%A9%E6%B6%A6%E5%88%86%E9%85%8D_%E4%BA%A4%E4%BA%92%E7%89%88.html",
  "./manifest.json",
  "./icons/icon-192.png",
  "./icons/icon-512.png",
  "./icons/apple-touch-icon-180.png"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(PRECACHE_ASSETS))
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys
          .filter((key) => key !== CACHE_NAME)
          .map((key) => caches.delete(key))
      )
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  event.respondWith(
    caches.match(req, { ignoreSearch: true }).then((cached) => {
      if (cached) return cached;
      return fetch(req).then((resp) => {
        if (resp && resp.status === 200 && resp.type === "basic") {
          const copy = resp.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
        }
        return resp;
      });
    })
  );
});
