// Keeps the app's own files, so it opens at once and can say clearly when the server is out of reach.
// Nothing from /api is ever kept: an old stock figure or an old failed list must never look like today's.
const SHELF = "dawarok-app-1";
self.addEventListener("install", (e) => { e.waitUntil(caches.open(SHELF).then((c) => c.add(new Request("/", { cache: "reload" }))).then(() => self.skipWaiting())); });
self.addEventListener("activate", (e) => { e.waitUntil(caches.keys().then((all) => Promise.all(all.filter((k) => k.startsWith("dawarok-") && k !== SHELF).map((k) => caches.delete(k)))).then(() => self.clients.claim())); });

async function newestPage(request) {
  const shelf = await caches.open(SHELF);
  try { const r = await fetch(request, { cache: "no-cache" }); if (r.ok) await shelf.put("/", r.clone()); return r; }
  catch (e) { const old = await shelf.match("/"); if (old) return old; throw e; }
}
async function builtFile(request) { // file names in /assets change with every build, so a kept copy is never out of date
  const shelf = await caches.open(SHELF), old = await shelf.match(request); if (old) return old;
  const r = await fetch(request);
  if (r.ok) { await shelf.put(request, r.clone()); const all = (await shelf.keys()).filter((k) => new URL(k.url).pathname.startsWith("/assets/")); for (const k of all.slice(0, Math.max(0, all.length - 40))) await shelf.delete(k); }
  return r;
}
self.addEventListener("fetch", (e) => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin || u.pathname.startsWith("/api/")) return;
  if (e.request.mode === "navigate" && u.pathname === "/") e.respondWith(newestPage(e.request));
  else if (u.pathname.startsWith("/assets/")) e.respondWith(builtFile(e.request));
});
