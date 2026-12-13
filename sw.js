// BuyMemoZ（.210）：電波の無いお店でも開けるように。
// いつもネットを先に見る。つながらないときだけ、前に開いたときの控えを使う（更新が遅れないように）。
// 控えるのは、このサイトのページ・ファイルと supabase-js だけ。リストの中身の通信（POST）にはさわらない。
const C = 'bmz-1';
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET') return;
  const u = new URL(r.url);
  const same = u.origin === self.location.origin, lib = u.hostname === 'cdn.jsdelivr.net' && u.pathname.startsWith('/npm/@supabase/');
  if (!same && !lib) return;
  if (same && (u.searchParams.has('_') || u.searchParams.has('admin') || u.searchParams.has('colors'))) return;   // 更新の確認・管理用の画面は、いつもネットだけ
  const nav = r.mode === 'navigate';
  const key = nav ? u.origin + u.pathname : r;
  e.respondWith((async () => {
    try{
      const res = await fetch(r);
      if (res && (res.ok || (lib && res.type === 'opaque'))) { const copy = res.clone(); caches.open(C).then(c => c.put(key, copy)).catch(() => {}); }
      return res;
    }catch(err){
      const hit = await caches.match(key, {ignoreSearch: nav});
      if (hit) return hit;
      throw err;
    }
  })());
});
