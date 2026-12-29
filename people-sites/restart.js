// Restart design: megamenu (opens like the one on peptidechooser.com) and phone menu.
(function () {
  var head = document.querySelector('.rs-head');
  if (!head) return;
  var btns = head.querySelectorAll('.rs-nav button, .rs-burger');
  var box = head.querySelector('.rs-box');
  // mark the menu item of the page we are on
  head.querySelectorAll('.rs-mi').forEach(function (a) { if (a.getAttribute('href') === location.pathname) { a.classList.add('rs-here'); a.setAttribute('aria-current', 'page'); } });
  function set(open, btn) {
    // show which column the pressed button belongs to
    var i = Array.prototype.indexOf.call(head.querySelectorAll('.rs-nav button'), btn);
    if (box) { if (open && i > -1) box.setAttribute('data-col', i + 1); else box.removeAttribute('data-col'); }
    document.body.classList.toggle('rs-open', open);
    btns.forEach(function (b) { b.setAttribute('aria-expanded', open && b === btn ? 'true' : 'false'); });
  }
  btns.forEach(function (b) {
    b.addEventListener('click', function (e) {
      e.stopPropagation();
      // a second click on the same button closes; another button keeps the menu open
      // with a mouse the menu is already open from hovering, so a click goes to the first page of that group
      if (mouse && b.closest('.rs-nav')) {
        var i = Array.prototype.indexOf.call(head.querySelectorAll('.rs-nav button'), b);
        var cols = box ? box.querySelectorAll(':scope > div:not(.rs-promo)') : [];
        var first = cols[i] && cols[i].querySelector('a.rs-mi');
        var hub = cols[i] && cols[i].getAttribute('data-hub');
        if (hub || first) { location.href = hub || first.getAttribute('href'); return; }
      }
      set(!(document.body.classList.contains('rs-open') && b.getAttribute('aria-expanded') === 'true'), b);
    });
  });
  // with a mouse, moving over a nav button opens its group; leaving the header closes it
  var byHover = null, timer;
  var mouse = !!(window.matchMedia && matchMedia('(hover: hover) and (pointer: fine)').matches);
  if (mouse) {
    head.querySelectorAll('.rs-nav button').forEach(function (b) { b.addEventListener('focus', function () { set(true, b); }); });
    head.querySelectorAll('.rs-nav button').forEach(function (b) {
      b.addEventListener('mouseenter', function () { clearTimeout(timer); if (b.getAttribute('aria-expanded') !== 'true') { set(true, b); byHover = b; } });
    });
    head.addEventListener('mouseenter', function () { clearTimeout(timer); });
    head.addEventListener('mouseleave', function () { timer = setTimeout(function () { byHover = null; set(false); }, 250); });
  }
  document.addEventListener('click', function (e) { if (!e.target.closest('.rs-panel')) set(false); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') set(false); });
  if (location.hash === '#menu') set(true, btns[0]);
})();

/* Goal tiles and tabs on the home page: one goal shown at a time */
(function () {
  var shop = document.querySelector('.hm-shop'); if (!shop) return;
  var tabs = shop.querySelectorAll('.hm-tab'), panels = shop.querySelectorAll('.hm-panel');
  if (!tabs.length) return;
  shop.classList.add('js');
  function show(id) {
    tabs.forEach(function (t) { t.setAttribute('aria-pressed', t.dataset.goal === id ? 'true' : 'false'); });
    panels.forEach(function (p) { p.classList.toggle('on', p.dataset.goal === id); });
  }
  tabs.forEach(function (t) { t.addEventListener('click', function () { show(t.dataset.goal); }); });
  document.querySelectorAll('a.hm-goal[data-goal]').forEach(function (a) {
    a.addEventListener('click', function (e) {
      e.preventDefault(); show(a.dataset.goal);
      var y = shop.getBoundingClientRect().top + window.scrollY - 110;
      window.scrollTo({ top: y, behavior: 'smooth' });
    });
  });
  var h = (location.hash || '').replace('#goal-', '');
  show(shop.querySelector('.hm-panel[data-goal="' + h + '"]') ? h : tabs[0].dataset.goal);
})();
