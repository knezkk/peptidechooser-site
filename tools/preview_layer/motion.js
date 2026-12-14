// Scroll reveal without GSAP (task X9, owner Q19 C, 7 Dec 2026). The same motion as the GSAP version it replaces:
// headings and short table rows fade in and rise by --motion-rise over --motion-reveal, --motion-stagger apart, with
// power2.out (cubic-bezier(.215,.61,.355,1)), once, when their top passes 92% of the window. What is already in or above
// the window shows on load; with a hash, or on a hash change, everything shows at once. The run.py step writes this
// file over the base build's motion.js and drops the two GSAP scripts from every page that does not load home.js.
document.addEventListener('DOMContentLoaded', function () {
  var d = document.documentElement;
  if (!d.classList.contains('motion') || !('IntersectionObserver' in window)) return;
  window.pcMotion = true;
  var css = getComputedStyle(d), ms = function (n) { return parseFloat(css.getPropertyValue('--motion-' + n)) || 0; };
  var rise = parseFloat(css.getPropertyValue('--motion-rise')) || 0, dur = ms('reveal'), gap = ms('stagger');
  // table rows rise only in tables of up to 25 rows (design/site-polish, 2 Nov 2026); without :has they are not pre-hidden
  var sel = '.sec-hd, .criteria li, .creators li';
  try { if (document.querySelector('.tbl tbody:not(:has(> tr:nth-child(26))) > tr')) sel += ', .tbl tbody:not(:has(> tr:nth-child(26))) > tr'; } catch (e) {}
  var all = [].slice.call(document.querySelectorAll(sel));
  var show = function (els) { els.forEach(function (el) { el.style.transition = 'none'; el.style.opacity = '1'; el.style.transform = 'none'; }); };
  if (location.hash) { show(all); return; }
  var io;
  window.addEventListener('hashchange', function () { if (io) io.disconnect(); show(all); });
  var later = all.filter(function (el) { return el.getBoundingClientRect().top >= innerHeight; });
  show(all.filter(function (el) { return later.indexOf(el) < 0; }));
  if (!later.length) return;
  later.forEach(function (el) { el.style.transform = 'translateY(' + rise + 'px)'; });
  var ease = 'cubic-bezier(.215,.61,.355,1)';
  io = new IntersectionObserver(function (entries) {
    var n = 0;
    entries.forEach(function (e) {
      if (!e.isIntersecting) return;
      var el = e.target; io.unobserve(el);
      if (getComputedStyle(el).opacity === '1' && el.style.transform === 'none') return;
      el.style.transition = 'opacity ' + dur + 'ms ' + ease + ' ' + (n * gap) + 'ms, transform ' + dur + 'ms ' + ease + ' ' + (n * gap) + 'ms';
      n++;
      requestAnimationFrame(function () { el.style.opacity = '1'; el.style.transform = 'none'; });
    });
  }, { rootMargin: '0px 0px -8% 0px' });
  later.forEach(function (el) { io.observe(el); });
});
