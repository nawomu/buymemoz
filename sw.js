// BuyMemoZ（.210）：電波の無いお店でも開けるように。
// ネットを先に見る。つながらないとき、または 2.5秒たっても来ないときは、前に開いたときの控えを出す（控えは裏で新しくする）。.382
// ?v= の付いた開き方（新しい版への入れかえ）は、控えを先に出さない。管理用の画面は、いつもネットだけ。
// 控えるのは、このサイトのページ・ファイルと supabase-js だけ。リストの中身の通信（POST）にはさわらない。
const C = 'bmz-1', LIB = 'https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(C).then(c => Promise.allSettled([c.add('./'), fetch(LIB, {mode: 'no-cors'}).then(r => c.put(new Request(LIB, {mode: 'no-cors'}), r))]))); });
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET') return;
  const u = new URL(r.url);
  const same = u.origin === self.location.origin, lib = u.hostname === 'cdn.jsdelivr.net' && u.pathname.startsWith('/npm/@supabase/');
  if (!same && !lib) return;
  if (same && (u.searchParams.has('_') || u.searchParams.has('admin') || u.searchParams.has('colors'))) return;
  if (same && /\/(cat|i18n)\/[^/]+\.js$/.test(u.pathname) && u.searchParams.get('v')) {   // .494：品物の辞書は、版（?v=）ごとに中身が変わらない。控えがあれば通信しない（お店の中でも待たない）。古い版の控えは消す
    e.respondWith(caches.match(r).then(h => h || fetch(r).then(res => { if (!res || !res.ok) throw new Error('http'); { const copy = res.clone(); e.waitUntil(caches.open(C).then(c => c.put(r, copy).then(() => c.keys()).then(ks => Promise.all(ks.filter(k => { const ku = new URL(k.url); return ku.pathname === u.pathname && ku.search !== u.search; }).map(k => c.delete(k))))).catch(() => {})); } return res; })).catch(err => caches.match(r, {ignoreSearch: true}).then(h => { if (h) return h; throw err; })));   // .498：新しい版が読めない時（圏外・.499：503 などの返事も）は、前の版の辞書を使う
    return; }
  const nav = r.mode === 'navigate';
  const key = nav ? u.origin + u.pathname : r;
  const net = fetch(r).then(async res => {
    if (res && (res.ok || (lib && res.type === 'opaque'))) { const copy = res.clone(); e.waitUntil(caches.open(C).then(c => c.put(key, copy)).catch(() => {})); }
    return res;
  });
  e.waitUntil(net.catch(() => {}));
  e.respondWith((async () => {
    const old = () => caches.match(key, {ignoreSearch: nav});
    const wait = (nav || lib) && !u.searchParams.has('v') ? new Promise(ok => setTimeout(ok, 2500)).then(old).then(h => h || net) : net;
    try{ return await Promise.race([net, wait]); }
    catch(err){ const hit = await old(); if (hit) return hit; if (nav) { const top = await caches.match('./'); if (top) return top; }   // .386：控えの無いページを圏外で開いたら、アプリを出す（ストア版は、ここで失敗すると落ちた扱いになる）
      throw err; }
  })());
});
