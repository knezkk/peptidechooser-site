// Behaviour of the second design pass (22 Dec 2026): nothing moves on scroll; opening things takes 180 ms.
// v5 behaviour, plain JS, no libraries. Everything here is an extra: with JavaScript off the page shows
// every text, every table row and every pick panel, with the photos and bars at full size.
(function () {
  var doc = document.documentElement;
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var stat = location.search.indexOf('static') > -1;
  var still = reduce || stat;
  function $$(s, r) { return [].slice.call((r || document).querySelectorAll(s)); }

  // 3. (i) notes: hover and focus in CSS; tap or click here. Kept inside the screen.
  function place(info) {
    var tip = info.querySelector('.tip'); tip.style.left = '0px';
    var r = tip.getBoundingClientRect(), vw = doc.clientWidth, shift = 0;
    if (r.right > vw - 16) shift = vw - 16 - r.right;
    if (r.left + shift < 16) shift = 16 - r.left;
    tip.style.left = shift + 'px';
  }
  function closeTips() { $$('.info.open').forEach(function (o) { o.classList.remove('open'); o.querySelector('button').setAttribute('aria-expanded', 'false'); }); }
  $$('.info').forEach(function (info) {
    var b = info.querySelector('button');
    b.setAttribute('aria-expanded', 'false');
    b.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = !info.classList.contains('open');
      closeTips();
      if (open) { info.classList.add('open'); b.setAttribute('aria-expanded', 'true'); place(info); }
    });
    info.addEventListener('mouseenter', function () { place(info); });
    b.addEventListener('focus', function () { place(info); });
  });
  document.addEventListener('click', closeTips);
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') { closeTips(); closeMenu(); } });

  // 4. Phone menu.
  var burger = document.querySelector('.burger'), menu = document.getElementById('phonemenu');
  function closeMenu() { if (!burger) return; burger.setAttribute('aria-expanded', 'false'); menu.classList.remove('open'); }
  if (burger && menu) {
    burger.addEventListener('click', function () {
      var open = burger.getAttribute('aria-expanded') !== 'true';
      burger.setAttribute('aria-expanded', String(open)); menu.classList.toggle('open', open);
    });
    $$('a', menu).forEach(function (a) { a.addEventListener('click', closeMenu); });
  }

  // 5. Goal switch above the picks: shows one panel of three rows. All panels are in the HTML.
  $$('[data-switch]').forEach(function (wrap) {
    var chips = $$('.chip', wrap), panels = $$('.picks[data-panel]', wrap.parentNode);
    function show(id) {
      chips.forEach(function (c) { c.setAttribute('aria-pressed', String(c.getAttribute('data-show') === id)); });
      panels.forEach(function (p) {
        var on = p.getAttribute('data-panel') === id;
        p.classList.toggle('on', on);
      });
    }
    chips.forEach(function (c) { c.addEventListener('click', function () { show(c.getAttribute('data-show')); }); });
    show(chips[0].getAttribute('data-show'));
  });

  // 6. Comparison tables: filter chips, sort by price inside each product group.
  $$('[data-table]').forEach(function (wrap) {
    var table = wrap.querySelector('table');
    var bodies = [].slice.call(table.tBodies);
    var count = wrap.querySelector('.count');
    function rows(b) { return [].slice.call(b.rows).filter(function (r) { return !r.classList.contains('grp') && !r.classList.contains('morerow'); }); }
    function update() {
      var n = 0;
      bodies.forEach(function (b) { var vis = rows(b).filter(function (r) { return !r.hidden; }).length; n += vis; b.hidden = vis === 0; });
      if (count) count.textContent = count.getAttribute('data-tpl').replace('{n}', n);
    }
    $$('.chip', wrap).forEach(function (chip) {
      chip.addEventListener('click', function () {
        $$('.chip', wrap).forEach(function (c) { c.setAttribute('aria-pressed', String(c === chip)); });
        var f = chip.getAttribute('data-filter');
        bodies.forEach(function (b) {
          rows(b).forEach(function (row) {
            row.hidden = !(f === 'all' || (' ' + row.getAttribute('data-goal') + ' ').indexOf(' ' + f + ' ') > -1);
          });
        });
        update();
      });
    });
    $$('th[data-sort] button', table).forEach(function (btn) {
      btn.addEventListener('click', function () {
        var th = btn.parentNode, idx = [].indexOf.call(th.parentNode.children, th);
        var asc = th.getAttribute('aria-sort') !== 'ascending';
        $$('th[aria-sort]', table).forEach(function (h) { h.removeAttribute('aria-sort'); });
        th.setAttribute('aria-sort', asc ? 'ascending' : 'descending');
        bodies.forEach(function (b) {
          rows(b).sort(function (a, c) {
            var x = parseFloat(a.cells[idx].getAttribute('data-v')), y = parseFloat(c.cells[idx].getAttribute('data-v'));
            if (isNaN(x)) return 1; if (isNaN(y)) return -1;
            return asc ? x - y : y - x;
          }).forEach(function (r) { b.appendChild(r); });
        });
      });
    });
  });

  // 7. On this page bar: marks the section on screen; its logo shows once the header is off screen.
  var links = $$('.toc a.c');
  var secs = links.map(function (a) { return document.getElementById(a.getAttribute('href').slice(1)); });
  var ticking = false;
  function onScroll() {
    ticking = false;
    var toc = document.querySelector('.toc'); if (toc) toc.classList.toggle('stuck', toc.getBoundingClientRect().top <= 0);
    var cur = -1, line = window.innerHeight * 0.35;
    secs.forEach(function (s, i) { if (s && s.getBoundingClientRect().top < line) cur = i; });
    links.forEach(function (a, i) { if (i === cur) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); });
    if (cur > -1 && links[cur].scrollIntoView && links[cur].parentNode.parentNode.scrollWidth > links[cur].parentNode.parentNode.clientWidth) {
      var ul = links[cur].parentNode.parentNode; ul.scrollLeft = links[cur].offsetLeft - 40;
    }
  }
  window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
  window.addEventListener('resize', onScroll);
  onScroll();

  // 8. FAQ accordion: smooth open and close. Plain <details>, so it works and reads without JS.
  $$('.faq details').forEach(function (d) {
    var sum = d.querySelector('summary'), ans = d.querySelector('.ans');
    sum.addEventListener('click', function (e) {
      if (still || !ans.animate) return;
      e.preventDefault();
      if (d.open) {
        var h = ans.offsetHeight;
        var a = ans.animate([{ height: h + 'px', opacity: 1 }, { height: '0px', opacity: 0 }], { duration: 180, easing: 'ease-out' });
        d.classList.add('closing');
        a.onfinish = function () { d.open = false; d.classList.remove('closing'); };
      } else {
        d.open = true;
        var h2 = ans.offsetHeight;
        ans.animate([{ height: '0px', opacity: 0 }, { height: h2 + 'px', opacity: 1 }], { duration: 180, easing: 'ease-out' });
      }
    });
  });

})();

/* round 2: sticky table header sits directly under the sticky bars above it */
(function () {
  function place() {
    var toc = document.querySelector('.toc');
    var tocH = 0;
    if (toc && getComputedStyle(toc).position === 'sticky') tocH = toc.offsetHeight - 1;
    document.querySelectorAll('[data-table]').forEach(function (dt) {
      var top = tocH, tools = dt.querySelector('.tools');
      if (tools && getComputedStyle(tools).position === 'sticky') { tools.style.top = tocH + 'px'; var bg = dt, c; while (bg && ((c = getComputedStyle(bg).backgroundColor) === 'rgba(0, 0, 0, 0)' || c === 'transparent')) bg = bg.parentElement; if (bg) tools.style.backgroundColor = c; top = Math.floor(tocH + tools.getBoundingClientRect().height); }
      dt.querySelectorAll('thead th').forEach(function (th) { th.style.setProperty('--thtop', top + 'px'); });
      dt.setAttribute('data-thtop', top);
    });
  }
  /* square header corners while the header is stuck, so no row shows in the rounded corners */
  function stuck() {
    document.querySelectorAll('[data-table]').forEach(function (dt) {
      var t = dt.querySelector('table'); if (!t) return;
      dt.classList.toggle('thstuck', t.getBoundingClientRect().top < (+dt.getAttribute('data-thtop') || 0) - 1);
    });
  }
  place(); stuck();
  window.addEventListener('scroll', stuck, { passive: true });
  window.addEventListener('resize', place);
  window.addEventListener('load', place);
})();

/* click path start */
/* phone bar: shows once the answer card (with its offer) has left the screen, hides while the footer shows, closes for this visit */
(function () {
  var bar = document.querySelector('.stickybuy'), card = document.querySelector('.opening .offer') || document.querySelector('.answer-strip'), foot = document.querySelector('footer');
  if (!bar || !card || !('IntersectionObserver' in window)) return;
  var closed = false; try { closed = sessionStorage.getItem('stickybuy') === 'closed'; } catch (e) {}
  if (closed) { bar.remove(); return; }
  var cardOut = false, footIn = false, mq = window.matchMedia('(max-width: 719px)');
  function update() {
    var show = cardOut && !footIn && mq.matches && !closed;
    if (show && bar.hidden) { bar.hidden = false; requestAnimationFrame(function () { requestAnimationFrame(function () { bar.classList.add('on'); }); }); }
    if (!show && !bar.hidden) { bar.classList.remove('on'); bar.hidden = true; }
  }
  new IntersectionObserver(function (e) { cardOut = !e[0].isIntersecting && e[0].boundingClientRect.top < 0; update(); }).observe(card);
  if (foot) new IntersectionObserver(function (e) { footIn = e[0].isIntersecting; update(); }, { rootMargin: '0px 0px 80px 0px' }).observe(foot);
  if (mq.addEventListener) mq.addEventListener('change', update);
  bar.querySelector('.x').addEventListener('click', function () {
    closed = true; try { sessionStorage.setItem('stickybuy', 'closed'); } catch (e) {}
    bar.classList.remove('on'); bar.hidden = true;
  });
})();
/* click path end */
/* show all start */
/* part 29: 5 cheapest rows per price group, "Show all N" / "Show fewer". Runs after the sort and filter handlers above. */
(function () {
  var CAP = 5;
  function rows(b) { return [].slice.call(b.rows).filter(function (r) { return !r.classList.contains('grp') && !r.classList.contains('morerow'); }); }
  function cap(b) {
    var more = b.querySelector('tr.morerow');
    if (!more) return;
    if (more !== b.rows[b.rows.length - 1]) b.appendChild(more); // after a sort the button row goes back to the end (moved only then, so the button keeps focus)
    var live = rows(b).filter(function (r) { return !r.hidden; });
    live.forEach(function (r, i) { r.classList.toggle('xrow', i >= CAP); });
    rows(b).forEach(function (r) { if (r.hidden) r.classList.remove('xrow'); });
    more.hidden = live.length <= CAP;
    var btn = more.querySelector('button'), open = b.classList.contains('open');
    btn.setAttribute('aria-expanded', String(open));
    btn.querySelector('.lbl').textContent = open ? 'Show fewer' : 'Show all ' + live.length;
  }
  [].forEach.call(document.querySelectorAll('[data-table]'), function (wrap) {
    var bodies = [].filter.call(wrap.querySelectorAll('tbody'), function (b) { return b.querySelector('tr.morerow'); });
    if (!bodies.length) return;
    function all() { bodies.forEach(cap); }
    bodies.forEach(function (b) {
      b.querySelector('button.showall').addEventListener('click', function () {
        var btn = this;
        b.classList.toggle('open');
        cap(b);
        if (!b.classList.contains('open')) {
          var r = btn.getBoundingClientRect();
          if (r.top < 0 || r.bottom > window.innerHeight) btn.scrollIntoView({ block: 'center' });
        }
      });
    });
    [].forEach.call(wrap.querySelectorAll('th[data-sort] button, .chip'), function (el) { el.addEventListener('click', all); });
    all();
  });
})();
/* show all end */
/* pass 7 */
/* A link to a closed "About this page" row opens that row. */
(function () {
  function openTarget() {
    var id = location.hash.slice(1); if (!id) return;
    var e = document.getElementById(id);
    if (e && e.tagName === 'DETAILS' && !e.open) { e.open = true; e.scrollIntoView(); }
  }
  window.addEventListener('hashchange', openTarget);
  document.addEventListener('click', function (ev) {
    var a = ev.target.closest && ev.target.closest('a[href^="#"]'); if (!a) return;
    var e = document.getElementById(a.getAttribute('href').slice(1));
    if (e && e.tagName === 'DETAILS') e.open = true;
  });
  openTarget();
})();
