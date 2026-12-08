/* 全科学习台 · 离线缓存
   改页面 → 只改 V 一个数字，孩子端自动换新版；
   音频单独放一个桶（A），换页面版本时不会重下 4MB 音频。 */
const V = 'eng-pwa-v49';
const A = 'eng-pwa-audio-v1';
const CORE = ['./', './index.html', './manifest.json', './icon.png', './data/course/index.json'];
/* 开口页 225 句英音真人音源：只缓存英音 */
const TALK_AUDIO = (function(){
  const a=[];
  for(let i=0;i<225;i++) a.push('./audio/talk/'+String(i).padStart(3,'0')+'-uk.mp3');
  return a;
})();

self.addEventListener('install', e => {
  e.waitUntil((async () => {
    const c = await caches.open(V);
    await Promise.all(CORE.map(u => c.add(u).catch(() => {})));
    /* 音频批量较大，分批预缓存，避免一次性 225 个请求把安装拖住 */
    if (await caches.has(A) === false) {
      const ca = await caches.open(A);
      /* 先把旧版本桶里已下好的音频搬过来，升级时不用重下 */
      const olds = (await caches.keys()).filter(k => k !== V && k !== A);
      for (const ok of olds) {
        try {
          const co = await caches.open(ok);
          const keys = await co.keys();
          for (const req of keys) {
            if (req.url.indexOf('/audio/') < 0) continue;
            const res = await co.match(req);
            if (res) await ca.put(req, res).catch(() => {});
          }
        } catch (_) {}
      }
      /* 只补搬不到的部分 */
      const have = new Set((await ca.keys()).map(x => x.url.replace(/\?.*$/, '')));
      const need = TALK_AUDIO.filter(u => !have.has(new URL(u, self.location.href).href));
      for (let i = 0; i < need.length; i += 30) {
        await Promise.all(need.slice(i, i + 30).map(u => ca.add(u).catch(() => {})));
      }
      const speak = './audio/textbook-uk.mp3';
      if (!have.has(new URL(speak, self.location.href).href)) await ca.add(speak).catch(() => {});
    }
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys()
      /* 只清页面缓存的历史版本；音频桶保留，避免每次升级重下 */
      .then(ks => Promise.all(ks.filter(k => k !== V && k !== A).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET') return;
  const u = new URL(r.url);
  if (u.origin !== self.location.origin) return;
  const isAudio = u.pathname.indexOf('/audio/') >= 0;

  // 打开页面：先联网拿最新版，网慢或没网 2.5 秒后就用手里的缓存
  if (r.mode === 'navigate') {
    e.respondWith((async () => {
      const c = await caches.open(V);
      try {
        const net = await Promise.race([
          fetch(r, { cache: 'no-store' }),
          new Promise((_, rej) => setTimeout(() => rej(new Error('slow')), 2500))
        ]);
        if (net && net.ok) c.put('./index.html', net.clone());
        return net;
      } catch (err) {
        const hit = (await c.match('./index.html')) || (await c.match('./')) || (await c.match(r));
        return hit || new Response(
          '<!doctype html><meta charset="utf-8"><body style="font-family:sans-serif;padding:40px;line-height:2">' +
          '<h3>现在是离线状态</h3>联网打开一次，之后就能离线用了。</body>',
          { headers: { 'Content-Type': 'text/html; charset=utf-8' } }
        );
      }
    })());
    return;
  }

  // 音频 Range 请求：优先从预缓存里切片返回 206，保证离线/免重复下载；缓存没有再走网络
  if (r.headers.has('range') && isAudio) {
    e.respondWith((async () => {
      const c = await caches.open(A);
      const hit = await c.match(r.url.replace(/\?.*$/,''));
      if (hit) {
        try {
          const buf = await hit.arrayBuffer();
          const m = /bytes=(\d+)-(\d*)/.exec(r.headers.get('range')||'');
          const st = Math.min(m ? parseInt(m[1],10) : 0, buf.byteLength-1);
          const en = (m && m[2]) ? Math.min(parseInt(m[2],10), buf.byteLength-1) : buf.byteLength-1;
          const slice = buf.slice(st, en+1);
          return new Response(slice, { status:206, headers:{
            'Content-Type': hit.headers.get('Content-Type')||'audio/mpeg',
            'Content-Range': 'bytes '+st+'-'+(st+slice.byteLength-1)+'/'+buf.byteLength,
            'Accept-Ranges': 'bytes', 'Content-Length': String(slice.byteLength)
          }});
        } catch(e){}
      }
      try { return await fetch(r); }
      catch(e){ return new Response('', { status:504, statusText:'offline' }); }
    })());
    return;
  }

  // 其它资源：有缓存就先给，同时后台悄悄更新
  e.respondWith((async () => {
    const c = await caches.open(isAudio ? A : V);
    const hit = await c.match(r);
    if (hit) {
      fetch(r).then(n => { if (n && n.ok) c.put(r, n); }).catch(() => {});
      return hit;
    }
    try {
      const n = await fetch(r);
      if (n && n.ok) c.put(r, n.clone());
      return n;
    } catch (e2) {
      return new Response('', { status: 504, statusText: 'offline' });
    }
  })());
});
