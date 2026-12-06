#!/usr/bin/env python3
"""Build the GitHub Pages PWA bundles for Seed to Supper.

Produces two independent, self-contained folders:
  app/   the customer build, for buyers to add to their home screen
  demo/  the demo build with example data, for the free preview link

Conventions kept:
  - every path is relative (./), so project subfolders on GitHub Pages work
  - the service worker cache version is bumped on every build
  - the SW script is injected at the real closing </body>, found with rfind,
    so a JS template string inside the page cannot be mistaken for it
  - atomic writes through a temp file and os.replace
"""
import os, re, shutil, datetime, hashlib

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'pwa')
SRC_PNG = os.path.join(OUT, '_src', 'png')
STAMP = datetime.datetime.now().strftime('%Y%m%d-%H%M')

APP_DIR = 'app-d5d141d8'   # unguessable on purpose: this is the paid product
BUILDS = [
    {
        'dir': APP_DIR,
        'src': 'Seed-to-Supper.html',
        'name': 'Seed to Supper',
        'short': 'Seed to Supper',
        'desc': 'Your frost dates become a real sowing calendar, a square foot bed plan and a week by week job list. Works offline.',
        'demo': False,
    },
    {
        'dir': 'demo',
        'src': 'Seed-to-Supper-DEMO.html',
        'name': 'Seed to Supper demo',
        'short': 'Seed to Supper',
        'desc': 'Try the garden and planting planner with a season already filled in. Nothing to install, nothing to sign up for.',
        'demo': True,
    },
]

ETSY = 'https://dreamstodone.etsy.com'


def write(path, text):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(text)
    os.replace(tmp, path)


def manifest(b):
    return (
        '{\n'
        '  "name": "%s",\n'
        '  "short_name": "%s",\n'
        '  "description": "%s",\n'
        '  "start_url": "./",\n'
        '  "scope": "./",\n'
        '  "display": "standalone",\n'
        '  "orientation": "any",\n'
        '  "background_color": "#fdf6fb",\n'
        '  "theme_color": "#fdf6fb",\n'
        '  "lang": "en",\n'
        '  "categories": ["lifestyle", "productivity", "utilities"],\n'
        '  "icons": [\n'
        '    { "src": "./icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any" },\n'
        '    { "src": "./icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any" },\n'
        '    { "src": "./icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable" }\n'
        '  ]\n'
        '}\n' % (b['name'], b['short'], b['desc'])
    )


def service_worker(cache_name):
    return """/* Seed to Supper service worker.
   Cache name carries the build stamp, so every deploy replaces the old files.
   Bump it (rebuild) before redeploying or returning visitors keep the old page. */
var CACHE = '%s';
var FILES = [
  './',
  './index.html',
  './manifest.webmanifest',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/icon-maskable-512.png',
  './icons/apple-touch-icon.png'
];

self.addEventListener('install', function (e) {
  self.skipWaiting();
  e.waitUntil(
    caches.open(CACHE).then(function (c) {
      return Promise.all(FILES.map(function (f) {
        return c.add(new Request(f, { cache: 'reload' })).catch(function () { /* one missing file must not break install */ });
      }));
    })
  );
});

self.addEventListener('activate', function (e) {
  e.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.map(function (k) { return k === CACHE ? null : caches.delete(k); }));
    }).then(function () { return self.clients.claim(); })
  );
});

/* Navigations: try the network first so a new deploy is picked up, fall back to
   the cached page when there is no signal. Everything else: cache first. */
self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  if (req.mode === 'navigate') {
    e.respondWith(
      fetch(req).then(function (res) {
        var copy = res.clone();
        caches.open(CACHE).then(function (c) { c.put('./index.html', copy); });
        return res;
      }).catch(function () {
        return caches.match('./index.html').then(function (r) { return r || caches.match('./'); });
      })
    );
    return;
  }

  e.respondWith(
    caches.match(req).then(function (hit) {
      return hit || fetch(req).then(function (res) {
        if (res && res.status === 200 && res.type === 'basic') {
          var copy = res.clone();
          caches.open(CACHE).then(function (c) { c.put(req, copy); });
        }
        return res;
      }).catch(function () { return hit; });
    })
  );
});
""" % cache_name


HEAD_INJECT = """<link rel="manifest" href="./manifest.webmanifest">
<link rel="apple-touch-icon" href="./icons/apple-touch-icon.png">
<link rel="icon" type="image/png" sizes="32x32" href="./icons/favicon-32.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="apple-mobile-web-app-title" content="Seed to Supper">
"""

SW_SCRIPT = """<script>
/* Register the service worker so the page keeps working with no signal.
   Guarded, because the same file also opens straight from disk. */
(function () {
  if (!('serviceWorker' in navigator)) return;
  if (location.protocol !== 'http:' && location.protocol !== 'https:') return;
  window.addEventListener('load', function () {
    navigator.serviceWorker.register('./sw.js').catch(function () { /* offline use is a bonus, never a blocker */ });
  });
})();
</script>
"""

DEMO_RIBBON = """<style>
#demoBar{position:fixed;left:0;right:0;bottom:calc(84px + env(safe-area-inset-bottom));z-index:55;
  display:flex;align-items:center;justify-content:center;gap:10px;flex-wrap:wrap;
  padding:9px 14px;margin:0 10px;border-radius:14px;
  background:var(--panel);border:1px solid var(--line);box-shadow:0 6px 22px rgba(30,10,40,.16);
  font-size:.82rem;color:var(--ink)}
#demoBar b{font-weight:800}
#demoBar a{font-weight:800;white-space:nowrap}
#demoBar button{border:0;background:transparent;color:var(--ink2);font-size:.78rem;cursor:pointer;
  line-height:1;padding:6px 8px;min-height:32px}
@media(min-width:900px){#demoBar{bottom:96px;margin:0 auto;max-width:620px}}
@media print{#demoBar{display:none}}
body.has-demo-bar{padding-bottom:calc(170px + env(safe-area-inset-bottom))}
@media(min-width:900px){body.has-demo-bar{padding-bottom:190px}}
</style>
<div id="demoBar">
  <span><b>This is the demo.</b> It is filled with an example season, and you can change anything.</span>
  <a href="%s" target="_blank" rel="noopener">Get your own copy</a>
  <button type="button" id="demoHide" aria-label="Hide this message">Hide</button>
</div>
<script>
(function(){
  document.body.classList.add('has-demo-bar');
  var h=document.getElementById('demoHide');
  if(h) h.addEventListener('click',function(){
    document.getElementById('demoBar').style.display='none';
    document.body.classList.remove('has-demo-bar');
  });
})();
</script>
""" % ETSY


def build(b):
    d = os.path.join(OUT, b['dir'])
    icons = os.path.join(d, 'icons')
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(icons)

    html = open(os.path.join(BASE, b['src']), encoding='utf-8').read()

    # head additions go right before </head>
    i = html.rfind('</head>')
    assert i > 0, 'no closing head tag'
    html = html[:i] + HEAD_INJECT + html[i:]

    # the real closing body tag, found from the end so a JS string cannot match
    j = html.rfind('</body>')
    assert j > 0, 'no closing body tag'
    tail = SW_SCRIPT + (DEMO_RIBBON if b['demo'] else '')
    html = html[:j] + tail + html[j:]

    if b['demo']:
        html = html.replace('<title>Seed to Supper ✦ Garden &amp; Planting Planner</title>',
                            '<title>Seed to Supper demo ✦ Garden &amp; Planting Planner</title>')

    write(os.path.join(d, 'index.html'), html)
    write(os.path.join(d, 'manifest.webmanifest'), manifest(b))
    cache = 'seed-to-supper-%s-%s' % (b['dir'], STAMP)
    write(os.path.join(d, 'sw.js'), service_worker(cache))
    write(os.path.join(d, '.nojekyll'), '')

    for f in ['icon-192.png', 'icon-512.png', 'icon-maskable-512.png', 'apple-touch-icon.png', 'favicon-32.png']:
        shutil.copyfile(os.path.join(SRC_PNG, f), os.path.join(icons, f))

    size = sum(os.path.getsize(os.path.join(rt, fn)) for rt, _, fs in os.walk(d) for fn in fs)
    return cache, size


if __name__ == '__main__':
    results = []
    for b in BUILDS:
        cache, size = build(b)
        results.append((b['dir'], cache, size))
    # top level .nojekyll so GitHub Pages serves every file as is
    write(os.path.join(OUT, '.nojekyll'), '')
    for d, c, s in results:
        print('%-6s cache=%-34s %6.1f KB' % (d, c, s / 1024))
