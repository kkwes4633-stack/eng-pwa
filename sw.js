/* 英语学习台 · 离线缓存（改了页面就把 V 改一个数字，孩子那边会自动换新版） */
const V = 'eng-pwa-v31';
const CORE = ['./', './index.html', './manifest.json', './icon.png', './audio/textbook-uk.mp3', './audio/textbook-us.mp3'];
/* 开口页 225 句英美真人音源：用循环生成路径，避免硬编码 450 条 */
const TALK_AUDIO = (function(){
  const a=[];
  for(let i=0;i<225;i++){
    const n=String(i).padStart(3,'0');
    a.push('./audio/talk/'+n+'-uk.mp3', './audio/talk/'+n+'-us.mp3');
  }
  return a;
})();

self.addEventListener('install', e => {
  e.waitUntil((async () => {
    const c = await caches.open(V);
    await Promise.all(CORE.map(u => c.add(u).catch(() => {})));
    /* 音频批量较大，分批预缓存，避免一次性 450 个请求把安装拖住 */
    for(let i=0;i<TALK_AUDIO.length;i+=30){
      await Promise.all(TALK_AUDIO.slice(i,i+30).map(u => c.add(u).catch(() => {})));
    }
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys()
      .then(ks => Promise.all(ks.filter(k => k !== V).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET') return;
  const u = new URL(r.url);
  if (u.origin !== self.location.origin) return;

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
  if (r.headers.has('range') && /\/audio\//.test(u.pathname)) {
    e.respondWith((async () => {
      const c = await caches.open(V);
      const hit = await c.match(r.url.replace(/\?.*$/,''));
      if (hit) {
        try {
          const buf = await hit.arrayBuffer();
          const m = /bytes=(\d+)-(\d*)/.exec(r.headers.get('range')||'');
          const st = m ? parseInt(m[1],10) : 0;
          const en = (m && m[2]) ? parseInt(m[2],10) : buf.byteLength-1;
          const slice = buf.slice(st, Math.min(en, buf.byteLength-1));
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
    const c = await caches.open(V);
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
