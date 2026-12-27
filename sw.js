// Lets the game start without a network once it has been loaded.
//
// The game's own files (the page, the game archive, icons): network first, so that someone who is
// online always gets the newest version, with the last copy as the fallback.
// pygbag's runtime from its CDN (about 22 MB: Python for the browser): cache first, because its
// addresses carry a version number and never change.
//
// Change CACHE_VERSION when this file's logic changes, so that old caches are dropped.

const CACHE_VERSION = "v1";
const OWN_CACHE = `asteroids-own-${CACHE_VERSION}`;
const RUNTIME_CACHE = `asteroids-runtime-${CACHE_VERSION}`;
const RUNTIME_HOST = "pygame-web.github.io";
const NETWORK_TIMEOUT_MS = 5000;

// Files that must exist in the build; a test checks every name here.
const SHELL = [
  "./",
  "index.html",
  "src.tar.gz",
  "manifest.webmanifest",
  "favicon.png",
  "favicon.ico",
  "apple-touch-icon.png",
  "icon-192.png",
  "icon-512.png",
  "icon-maskable-512.png",
  "Audiowide-Regular.ttf",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(OWN_CACHE).then((cache) => cache.addAll(SHELL)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((names) =>
        Promise.all(
          names
            .filter((name) => name.startsWith("asteroids-") && ![OWN_CACHE, RUNTIME_CACHE].includes(name))
            .map((name) => caches.delete(name))
        )
      )
      .then(() => self.clients.claim())
  );
});

function withTimeout(promise, ms) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error("network timeout")), ms);
    promise.then(
      (value) => { clearTimeout(timer); resolve(value); },
      (error) => { clearTimeout(timer); reject(error); }
    );
  });
}

async function networkFirst(request) {
  const cache = await caches.open(OWN_CACHE);
  try {
    const response = await withTimeout(fetch(request), NETWORK_TIMEOUT_MS);
    if (response.ok) cache.put(request, response.clone());
    return response;
  } catch (error) {
    // ignoreSearch: ?level=4 and ?touch are the same page.
    const copy = await cache.match(request, { ignoreSearch: true });
    if (copy) return copy;
    if (request.mode === "navigate") {
      const page = await cache.match("index.html");
      if (page) return page;
    }
    throw error;
  }
}

async function cacheFirst(request) {
  const cache = await caches.open(RUNTIME_CACHE);
  const copy = await cache.match(request);
  if (copy) return copy;
  const response = await fetch(request);
  // An opaque response (from a plain script tag) can't be inspected, so it isn't kept here. The
  // page asks for those files again, as cors requests, once the game has loaded.
  if (response.ok && response.type === "cors") cache.put(request, response.clone());
  return response;
}

// A media element asks for a byte range, and so does pygbag's check that the browser lets the page
// play sound. Without an answer to it, pygbag waits for a "user action" that never fixes anything.
// Ranges are answered from a stored copy; with none stored the request goes to the network.
async function fromCache(request) {
  const copy = await (await caches.open(RUNTIME_CACHE)).match(request.url);
  if (!copy) return fetch(request);
  const wanted = /^bytes=(\d*)-(\d*)$/.exec(request.headers.get("range"));
  if (!wanted || (wanted[1] === "" && wanted[2] === "")) return copy;
  const bytes = await copy.arrayBuffer();
  const size = bytes.byteLength;
  const start = wanted[1] === "" ? Math.max(0, size - Number(wanted[2])) : Number(wanted[1]);
  const end = wanted[1] === "" || wanted[2] === "" ? size - 1 : Math.min(Number(wanted[2]), size - 1);
  if (start >= size || start > end) {
    return new Response(null, { status: 416, headers: { "Content-Range": `bytes */${size}` } });
  }
  return new Response(bytes.slice(start, end + 1), {
    status: 206,
    headers: {
      "Content-Type": copy.headers.get("Content-Type") || "application/octet-stream",
      "Content-Range": `bytes ${start}-${end}/${size}`,
      "Content-Length": String(end - start + 1),
    },
  });
}

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (request.headers.has("range")) {
    if (url.hostname === RUNTIME_HOST) event.respondWith(fromCache(request));
    return;
  }
  if (url.origin === self.location.origin) {
    event.respondWith(networkFirst(request));
  } else if (url.hostname === RUNTIME_HOST) {
    event.respondWith(cacheFirst(request));
  }
});

// On the first visit, the runtime is fetched before this worker is in charge, so the fetch handler
// never saw it. The page lists what it loaded and this stores whatever is missing.
self.addEventListener("message", (event) => {
  if (!event.data || event.data.type !== "keep-runtime") return;
  event.waitUntil(
    caches.open(RUNTIME_CACHE).then((cache) =>
      Promise.all(
        event.data.urls
          .filter((address) => new URL(address).hostname === RUNTIME_HOST)
          .map(async (address) => {
            if (await cache.match(address)) return;
            try {
              const response = await fetch(address, { mode: "cors" });
              if (response.ok) await cache.put(address, response);
            } catch (error) {
              // Offline, or the file is gone: try again on the next visit.
            }
          })
      )
    )
  );
});
