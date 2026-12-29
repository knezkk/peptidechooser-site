// Visit and click counting (Google Analytics 4), only after "Accept". Built 29 Dec 2026.
// Nothing is loaded from Google and nothing is sent until the visitor accepts.
(function () {
  var tag = document.currentScript, id = tag.getAttribute('data-ga'), site = tag.getAttribute('data-site');
  var KEY = 'pfx-consent';
  // a device marked on /not-counted/ is never counted and never asked
  var skip = /(?:^|; )pfx_skip=1/.test(document.cookie);
  // preview addresses are never counted; the notice still shows there so it can be checked
  var live = location.hostname === site || location.hostname === 'www.' + site;
  var loaded = false;
  function get() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function put(v) { try { localStorage.setItem(KEY, v); } catch (e) {} }
  window.dataLayer = window.dataLayer || [];
  function gtag() { window.dataLayer.push(arguments); }
  function load() {
    if (loaded || skip) return;
    loaded = true;
    window['ga-disable-' + id] = false;
    gtag('consent', 'default', { ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied', analytics_storage: 'granted' });
    gtag('js', new Date());
    gtag('config', id, { allow_google_signals: false, allow_ad_personalization_signals: false });
    if (!live) return;
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + id;
    document.head.appendChild(s);
  }
  function stop() {
    window['ga-disable-' + id] = true;
    loaded = false;
    document.cookie.split(';').forEach(function (c) {
      var n = c.split('=')[0].trim();
      if (!/^_ga/.test(n)) return;
      ['', ';domain=' + location.hostname, ';domain=.' + site].forEach(function (d) {
        document.cookie = n + '=;expires=Thu, 01 Jan 1970 00:00:00 GMT;path=/' + d;
      });
    });
  }
  // a click on a button that leads to a seller: /out/<seller>/ or /out/<seller>/<page>/
  function onClick(e) {
    if (e.type === 'auxclick' && e.button !== 1) return;
    var a = e.target.closest && e.target.closest('a[href^="/out/"]');
    if (!a || !loaded) return;
    var path = a.getAttribute('href');
    gtag('event', 'seller_click', {
      seller: path.split('/')[2], out_path: path, from_page: location.pathname,
      placement: a.closest('table') ? 'table' : 'card', transport_type: 'beacon'
    });
  }
  document.addEventListener('click', onClick);
  document.addEventListener('auxclick', onClick);

  var box = document.getElementById('ck');
  function show(on) { if (box) box.hidden = !on; }
  document.addEventListener('click', function (e) {
    var t = e.target.closest && e.target.closest('[data-ck]');
    if (!t) return;
    var v = t.getAttribute('data-ck');
    if (v === 'open') { show(true); box.querySelector('button').focus(); return; }
    put(v);
    if (v === 'yes') load(); else stop();
    show(false);
  });
  if (get() === 'yes') load();
  else if (get() !== 'no' && !skip) show(true);
})();
