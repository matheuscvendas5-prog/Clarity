/* Clarity service worker — deliberately small.
 *
 * 1) Share Target: Android sends "Share → Clarity" as a POST to /share-target. A static site
 *    cannot receive a POST, so this worker catches it, parks the shared text/file in a cache
 *    ON THE DEVICE and opens the app, which reads it once and deletes it (src/lib/share.ts).
 * 2) Offline: if a page load fails, show a short "sem conexão" page.
 *
 * It never caches /api responses or pages with user data.
 */
const SHARE_CACHE = "clarity-share-v1";
const SHELL_CACHE = "clarity-shell-v1";
const OFFLINE_URL = "/offline.html";

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(SHELL_CACHE).then((cache) => cache.add(OFFLINE_URL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((key) => key !== SHARE_CACHE && key !== SHELL_CACHE).map((key) => caches.delete(key))))
      .then(() => self.clients.claim()),
  );
});

async function receiveShare(request) {
  try {
    const form = await request.formData();
    const text = ["title", "text", "url"].map((key) => form.get(key)).filter((value) => typeof value === "string" && value.trim()).join("\n");
    const file = form.getAll("file").find((item) => item instanceof File && item.size > 0) || null;
    const cache = await caches.open(SHARE_CACHE);
    await cache.delete("/__share/file");
    if (file) {
      await cache.put("/__share/file", new Response(file, { headers: { "Content-Type": file.type || "application/octet-stream" } }));
    }
    const meta = { text, fileName: file ? file.name : "", fileType: file ? file.type : "", at: Date.now() };
    await cache.put("/__share/meta", new Response(JSON.stringify(meta), { headers: { "Content-Type": "application/json" } }));
  } catch {
    // A failed share must still open the app.
  }
  return Response.redirect("/?share=1", 303);
}

self.addEventListener("fetch", (event) => {
  const request = event.request;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  if (request.method === "POST" && url.pathname === "/share-target") {
    event.respondWith(receiveShare(request));
    return;
  }
  if (request.method === "GET" && url.pathname === "/share-target") {
    event.respondWith(Response.redirect("/", 303));
    return;
  }
  if (request.mode === "navigate") {
    event.respondWith(fetch(request).catch(() => caches.match(OFFLINE_URL)));
  }
});
