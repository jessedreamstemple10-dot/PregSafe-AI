/* PregSafe prototype service worker (v20): offline-capable static app.
   Navigations network-first (fresh HTML when online), static assets cache-first,
   except JS/CSS which are network-first (stale scripts after a deploy are a
   real hazard: a cache-first app.js once masked the #scan deep-link update).
   Bump CACHE name when core files change materially.
   v16: dark/light theme + assistant slot tracker (styles.css/app.js/index.html).
   v17: header nav always visible (Home icon link; responsive wrap).
   v18: deep-link hashes #scan/#professionals for home tab strip (app.js).
   v19: cache refresh (v18 install caught a stale same-second app.js copy).
   v20: network-first for .js/.css + cache update. */
var CACHE = "pregsafe-prototype-v20";
var CORE = [
  "./",
  "./index.html",
  "./styles.css",
  "./data.js",
  "./brands.js",
  "./bnf-notes.js",
  "./nb-model.js",
  "./nb.js",
  "./assistant-core.js",
  "./config.js",
  "./app.js",
  "../assets/logo.svg"
];

self.addEventListener("install", function (event) {
  event.waitUntil(
    caches.open(CACHE).then(function (cache) {
      return Promise.allSettled(CORE.map(function (u) { return cache.add(u); }));
    }).then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener("activate", function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.filter(function (k) { return k !== CACHE; }).map(function (k) { return caches.delete(k); }));
    }).then(function () { return self.clients.claim(); })
  );
});

self.addEventListener("fetch", function (event) {
  var request = event.request;
  if (request.method !== "GET") return;
  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request).then(function (response) {
        var copy = response.clone();
        caches.open(CACHE).then(function (cache) { cache.put("./index.html", copy); });
        return response;
      }).catch(function () {
        return caches.match("./index.html").then(function (hit) { return hit || caches.match("./"); });
      })
    );
    return;
  }
  // Scripts/styles: network-first so code updates land immediately;
  // fall back to cache when offline.
  var reqUrl = new URL(request.url);
  if (/\.(js|css)$/.test(reqUrl.pathname)) {
    event.respondWith(
      fetch(request).then(function (response) {
        if (response.ok && reqUrl.origin === self.location.origin) {
          var copy = response.clone();
          caches.open(CACHE).then(function (cache) { cache.put(request, copy); });
        }
        return response;
      }).catch(function () { return caches.match(request); })
    );
    return;
  }
  event.respondWith(
    caches.match(request).then(function (hit) {
      if (hit) return hit;
      return fetch(request).then(function (response) {
        if (response.ok && new URL(request.url).origin === self.location.origin) {
          var copy = response.clone();
          caches.open(CACHE).then(function (cache) { cache.put(request, copy); });
        }
        return response;
      });
    })
  );
});
