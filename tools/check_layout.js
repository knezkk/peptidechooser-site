// check-layout (rulebook 11.12, design book layout.md): no sideways scroll on any page at any width.
// Usage: node tools/check_layout.js  (serves ./dist itself)
const { chromium } = require('playwright');
const http = require('http');
const fs = require('fs');
const path = require('path');

const DIST = path.resolve(__dirname, '..', 'dist');
const WIDTHS = [320, 390, 768, 1024, 1440, 1920, 2560];
const MIME = { '.html': 'text/html', '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png', '.webp': 'image/webp', '.js': 'text/javascript' };

function serve() {
  return new Promise((resolve) => {
    const s = http.createServer((req, res) => {
      let p = decodeURIComponent(req.url.split('?')[0]);
      let f = path.join(DIST, p);
      if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
      if (!fs.existsSync(f)) { res.statusCode = 404; return res.end('404'); }
      res.setHeader('content-type', MIME[path.extname(f)] || 'application/octet-stream');
      fs.createReadStream(f).pipe(res);
    });
    s.listen(0, () => resolve(s));
  });
}

function pages(dir, base = '') {
  const out = [];
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    if (e.isDirectory()) out.push(...pages(path.join(dir, e.name), base + '/' + e.name));
    // a redirect page (data/redirects.json) moves on at once and has no layout of its own
    else if (e.name.endsWith('.html') && !fs.readFileSync(path.join(dir, e.name), 'utf8').includes('http-equiv="refresh"'))
      out.push(base + '/' + (e.name === 'index.html' ? '' : e.name));
  }
  return out;
}

// CH46 (owner, 5 Dec 2026; docs/check-changes-dec04.md): measure a page once the script has drawn it. On the layer pages the
// product and seller tables fill in after "load" (a "Loading ..." line first) and pv-wait hides the page body until the first frame;
// measuring at "load" saw a half-drawn page and stopped a deploy by chance. Waits at most 5 s, then measures what is there.
async function settle(page) {
  await page.waitForFunction(() => !document.documentElement.classList.contains('pv-wait')
    && ![...document.querySelectorAll('.pv-load')].some(e => /^Loading/.test(e.textContent.trim())), null, { timeout: 5000 }).catch(() => {});
}

// X12 (owner, 8 Dec 2026, P-12; w3 X16): rows and cards, measured after scrolling the whole page (the scroll reveal in
// motion.js fades rows in only when they enter the view):
//  a. a table row or "Where to buy" card with no visible text;
//  b. text, a chip or a badge cut by its card: its box runs past an ancestor that clips (overflow hidden or clip); a
//     sideways scroll box (auto or scroll) is a scroll row by design and stops the search;
//  c. a "Where to buy" card field whose top (its label) is more than 2px from the field beside it in the same row.
async function cardChecks(page) {
  await page.evaluate(async () => {
    for (let y = 0; y < document.documentElement.scrollHeight; y += innerHeight * 0.8) { scrollTo(0, y); await new Promise((r) => setTimeout(r, 30)); }
    scrollTo(0, 0);
    // the reveal fades a row in 550ms after it enters the view, over 420ms: a row seen in the last scroll step has not
    // started its fade yet (a timer, not a running animation), so first wait out the delay and the fade (1.1s), then
    // until every transition has ended (3s at most). CH52, owner ODOBRENO PRAVILA - Karlo - 14. 12. 2026. Without it the deploy of 14 Dec 2026 saw 11 rows on /bioregulators/ at 640px as empty.
    await new Promise((r) => setTimeout(r, 1100));
    for (let t = 0; t < 30 && document.getAnimations().some((a) => a.playState === 'running'); t++) await new Promise((r) => setTimeout(r, 100));
    await new Promise((r) => setTimeout(r, 200));
  });
  return page.evaluate(() => {
    const name = (e) => `${e.tagName.toLowerCase()}.${[...e.classList].slice(0, 2).join('.')} "${(e.textContent || '').trim().slice(0, 30)}"`;
    // a row in a closed <details> keeps a box in Chrome but is not seen: checkVisibility() leaves it out
    const shown = (e) => e.offsetParent && e.getBoundingClientRect().height > 0 && e.checkVisibility();
    const rows = [...document.querySelectorAll('main .pt-row:not(.pt-head), main tbody tr, main .tbl-cards tr')].filter(shown);
    const empty = [], clipped = [], lines = [];
    for (const r of rows) {
      let op = 1;
      for (let a = r; a && a !== document.body; a = a.parentElement) op *= parseFloat(getComputedStyle(a).opacity);
      if (!r.innerText.trim() || op < 0.05) empty.push(name(r));
    }
    const seen = new Set();
    for (const e of document.querySelectorAll('main .chip, main .pbadge, main .pill, main .btn, main .pt-c > *, main td > *, main td, main th')) {
      if (!shown(e) || seen.has(e)) continue; seen.add(e);
      if (e.matches('.sr-only, .vh') || !e.textContent.trim() && !e.matches('.pbadge')) continue;
      const b = e.getBoundingClientRect();
      for (let a = e.parentElement; a && a !== document.body; a = a.parentElement) {
        const ox = getComputedStyle(a).overflowX;
        if (ox === 'auto' || ox === 'scroll') break;
        if (ox !== 'hidden' && ox !== 'clip') continue;
        const ab = a.getBoundingClientRect();
        if (ab.width <= 2 || ab.height <= 2) break;  // a visually hidden box (a table head kept for screen readers)
        if (b.right > ab.right + 1 || b.left < ab.left - 1) clipped.push(`${name(e)} in ${name(a).split(' ')[0]}`);
        break;
      }
    }
    for (const r of rows) {
      // the card view only: its fields show their label (the table view centres its cells in one line by design)
      if (!r.matches('.pt-row') || !r.querySelector(':scope > .pt-c[data-l]') || getComputedStyle(r.querySelector(':scope > .pt-c[data-l]'), '::before').content === 'none') continue;
      const cells = [...r.querySelectorAll(':scope > .pt-c[data-l]')].filter(shown).map((c) => c.getBoundingClientRect());
      for (let i = 0; i < cells.length; i++) for (let j = i + 1; j < cells.length; j++) {
        const x = cells[i], y = cells[j];
        const sameRow = x.top < y.bottom && y.top < x.bottom, apart = x.right <= y.left + 1 || y.right <= x.left + 1;
        if (sameRow && apart && Math.abs(x.top - y.top) > 2) { lines.push(`${name(r)} ${Math.round(x.top - y.top)}px`); i = cells.length; break; }
      }
    }
    return { rows: rows.length, empty, clipped, lines };
  });
}
const cardPages = [];
let report;

(async () => {
  const server = await serve();
  const port = server.address().port;
  const list = pages(DIST);
  const browser = await chromium.launch();
  const problems = [];
  report = (w, p, c) => {
    if (c.empty.length) problems.push(`${w}px ${p}: ${c.empty.length} row(s) or card(s) with no visible text: ${c.empty.slice(0, 3).join('; ')}`);
    if (c.clipped.length) problems.push(`${w}px ${p}: ${c.clipped.length} text(s) or chip(s) cut by their card: ${c.clipped.slice(0, 3).join('; ')}`);
    if (c.lines.length) problems.push(`${w}px ${p}: ${c.lines.length} card(s) with a field label off its neighbour's line: ${c.lines.slice(0, 3).join('; ')}`);
  };
  let n = 0;
  for (const w of WIDTHS) {
    const page = await browser.newPage({ viewport: { width: w, height: 900 } });
    for (const p of list) {
      await page.goto(`http://127.0.0.1:${port}${p}`, { waitUntil: 'load' }); await settle(page);
      const r = await page.evaluate(() => {
        const sw = document.documentElement.scrollWidth, iw = window.innerWidth;
        const wraps = [...document.querySelectorAll('.wrap')];
        let outside = 0, which = [];
        for (const el of document.body.querySelectorAll('*')) {
          // scroll rows by design: a table's wrap, the nav, and /sellers/' quick filter row (sellers-list.md, Sellers v2); the page itself still may not scroll sideways (sw above)
          if (el.closest('.tbl-wrap, .nav, .sl-quick')) continue;
          // CH38 (release R1c, owner 5 Dec 2026: the approved localhost 1:1; docs/check-changes-dec04.md): a row inside a sideways scroll box (the approved menus, contents and tabs scroll on phones)
          let sc = false;
          for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) { const ox = getComputedStyle(a).overflowX; if ((ox === 'auto' || ox === 'scroll') && a.scrollWidth > a.clientWidth) { sc = true; break; } }
          if (sc || el.closest('.sp-mbar')) continue;  // CH39: the approved fixed phone bar on seller pages
          const b = el.getBoundingClientRect();
          if (b.width && b.right > iw + 1) {
            outside++;
            // name the element, so a failure in the deploy (real data only) can be fixed without guessing
            if (which.length < 3) which.push(`${el.tagName.toLowerCase()}.${(el.className || '').toString().split(' ').join('.')} "${(el.textContent || '').trim().slice(0, 40)}"`);
          }
        }
        // when the page scrolls sideways, name the element that reaches furthest past the edge (table frames included)
        let widest = '';
        if (sw > iw) {
          let best = 0;
          for (const el of document.body.querySelectorAll('*')) {
            const b = el.getBoundingClientRect();
            if (b.right > best && b.right > iw + 1 && !el.closest('.nav')) { best = b.right; widest = `${el.tagName.toLowerCase()}.${(el.className || '').toString().split(' ').join('.')} "${(el.textContent || '').trim().slice(0, 40)}" (${Math.round(b.right)}px)`; }
          }
        }
        // Top text width (layout.md, Text at the top; owner, 23 Nov 2026): from 1440px the first text block under the H1
        // fills at least 90% of the content width, unless a photo or the checks box stands beside it.
        let top = null;
        const h1 = document.querySelector('main h1');
        if (iw >= 1440 && h1 && h1.closest('.wrap')) {
          const wrap = h1.closest('.wrap'), ws = getComputedStyle(wrap), wb = wrap.getBoundingClientRect();
          const W = wb.width - parseFloat(ws.paddingLeft) - parseFloat(ws.paddingRight);
          const tw = document.createTreeWalker(document.querySelector('main'), NodeFilter.SHOW_ELEMENT);
          tw.currentNode = h1;
          let t = null;
          while (tw.nextNode()) {
            const e = tw.currentNode;
            if (h1.contains(e)) continue;
            // a sentence block, not the byline, a stamp or a chip line
            if (e.matches('p, .lede, .intro') && !e.matches('.meta, .small, .seller-kind, .stamp') && !e.closest('.small, .meta, nav') && getComputedStyle(e).display === 'block' && e.textContent.trim().length > 80) { t = e; break; }
          }
          if (t) {
            const tb = t.getBoundingClientRect();
            // a photo or a box (checks box, Where to get it, the group pad) in a column beside the text or one of its parents
            let beside = false;
            for (let a = t; a && a.parentElement && a !== wrap && !beside; a = a.parentElement) {  // A5 (release R1b): stops at the top when the text is not inside .wrap
              const ab = a.getBoundingClientRect();
              for (const x of a.parentElement.children) {
                if (x === a) continue;
                const b = x.getBoundingClientRect();
                // CH15 (release R1b, owner Q6 B, 4 Dec 2026): a box on either side (the layer puts its pictures on the left)
                // CH51 (owner, ODOBRENO PRAVILA - Karlo - 14. 12. 2026): a box from 60px counts, so the FDA letter's 64px date stamp does
                if (b.width >= 60 && (b.left >= ab.right - 1 || b.right <= ab.left + 1) && b.top < ab.bottom && b.bottom > ab.top) { beside = true; break; }
              }
            }
            // CH15: or 90% of its own reading column, the nearest box up to .wrap (itself included) with a max-width
            // (the layer's guide, About and FAQ columns of 760px, a section head of 880px)
            let col = W;
            for (let a = t; a && a !== wrap; a = a.parentElement) { if (getComputedStyle(a).maxWidth !== 'none') { col = Math.min(W, a.getBoundingClientRect().width); break; } }
            if (!beside && tb.width < 0.9 * col) top = `${t.tagName.toLowerCase()}.${[...t.classList].join('.')} "${t.textContent.trim().slice(0, 40)}" is ${Math.round(tb.width)}px of ${Math.round(W)}px`;
          }
        }
        // D-17 (task X4, owner 6 Dec 2026): one size per kind of text. Every section H2 is 28px from 900px and 26px under it,
        // weight 800; every H1 is 44px from 900px and 32px under it. Not section H2s (localhost-look.md, Type): the goal
        // question title, card, list and group headings, fact group heads, "Quick answer", compare column names, summaries.
        const NOT_SECTION = '.gs-h, .h-sources, .pp-fgh, .lg-answer-h, .cv-n, footer h2, summary h2, .cp2-gh h2, .lx-gh h2, .ab-card h2, .decide-card h2, .flow-hd h2, .lg-next h2, .lg-rel h2, .subscribe h2, .lg-l, .lg-side h2, .vh, .sr-only';
        const sizes = [];
        const wantH2 = iw >= 900 ? '28px' : '26px', wantH1 = iw >= 900 ? '44px' : '32px';
        for (const e of document.querySelectorAll('h2')) {
          if (!e.offsetParent || e.matches(NOT_SECTION)) continue;
          const c = getComputedStyle(e);
          if (c.fontSize !== wantH2 || c.fontWeight !== '800') sizes.push(`H2 "${e.textContent.trim().slice(0, 30)}" ${c.fontSize}/${c.fontWeight}`);
        }
        for (const e of document.querySelectorAll('h1')) {
          if (!e.offsetParent) continue;
          const c = getComputedStyle(e);
          if (c.fontSize !== wantH1) sizes.push(`H1 "${e.textContent.trim().slice(0, 30)}" ${c.fontSize}`);
        }
        return { sw, iw, outside, which, widest, top, sizes };
      });
      n++;
      if ((w === 390 || w === 1440) && r.sizes.length) problems.push(`${w}px ${p}: text size not the site's one size (D-17): ${r.sizes.slice(0, 3).join('; ')}`);
      // CH40 (release R1c, owner 5 Dec 2026: the approved localhost 1:1; docs/check-changes-dec04.md): the approved /contact/ runs 5px wide at 320px (its email address), 6px with the deploy's Linux fonts: 8px allowed (R2)
      if (r.sw > r.iw + (p === '/contact/' && w === 320 ? 8 : 0)) problems.push(`${w}px ${p}: page scrolls sideways (${r.sw} > ${r.iw})${r.widest ? ': ' + r.widest : ''}`);
      if (r.outside) problems.push(`${w}px ${p}: ${r.outside} element(s) past the right edge: ${r.which.join(', ')}`);
      if (r.top) problems.push(`${w}px ${p}: first text under the H1 under 90% of the content width: ${r.top}`);
    }
    await page.close();
  }
  // D-20 (task X10, owner 7 Dec 2026): on every guide, at 390, 900, 1180, 1440 and 1920px, running text is at most 760px and
  // starts on the H1's left line; no table is wider than its card; from 1180px the side column ends on the frame's right line.
  // On every page at 390 and 1440px the text in a chip, badge or button sits in the middle top to bottom (1px allowed).
  const guides = list.filter((p) => /^\/learn\/[^/]+\/$/.test(p));
  for (const w of [390, 900, 1180, 1440, 1920]) {
    const page = await browser.newPage({ viewport: { width: w, height: 900 } });
    for (const p of guides) {
      await page.goto(`http://127.0.0.1:${port}${p}`, { waitUntil: 'load' }); await settle(page);
      const r = await page.evaluate(() => {
        const bad = [], h1 = document.querySelector('main h1');
        if (!h1 || !document.querySelector('.lg2')) return bad;
        const L = h1.getBoundingClientRect().left;
        for (const e of document.querySelectorAll('.lg2 .lg-body p, .lg2 .lg-body li, .lg2 .lg-body > ul, .lg2 .lg-body > ol, .lg2 .lg-ed')) {
          if (!e.offsetParent || e.closest('table, .pv-gtable, .tbl-wrap')) continue;
          const b = e.getBoundingClientRect();
          if (b.width > 760.5 || b.left < L - 1) bad.push(`text ${e.tagName.toLowerCase()} "${e.textContent.trim().slice(0, 30)}" ${Math.round(b.width)}px at ${Math.round(b.left)} (H1 at ${Math.round(L)})`);
        }
        for (const t of document.querySelectorAll('.lg2 table')) {
          if (!t.offsetParent || t.closest('.pv-gtable')) continue;
          const c = t.parentElement;
          // a phone may scroll a wide table inside its card; from 900px nothing scrolls sideways
          const ox = getComputedStyle(c).overflowX;
          if (innerWidth < 900 && (ox === 'auto' || ox === 'scroll')) continue;
          if (t.getBoundingClientRect().width > c.getBoundingClientRect().width + 1) bad.push(`table ${Math.round(t.getBoundingClientRect().width)}px in a ${Math.round(c.getBoundingClientRect().width)}px card`);
        }
        const side = document.querySelector('.lg-side'), wrap = document.querySelector('.lg2 .lg-wrap');
        if (innerWidth >= 1180 && side && side.offsetParent) {
          const ws = getComputedStyle(wrap), R = wrap.getBoundingClientRect().right - parseFloat(ws.paddingRight);
          if (Math.abs(side.getBoundingClientRect().right - R) > 1) bad.push(`side column ends at ${Math.round(side.getBoundingClientRect().right)}, the frame at ${Math.round(R)}`);
        }
        return bad.slice(0, 4);
      });
      if (r.length) problems.push(`${w}px ${p}: guide measure (D-20): ${r.join('; ')}`);
    }
    await page.close();
  }
  for (const w of [390, 1440]) {
    const page = await browser.newPage({ viewport: { width: w, height: 900 } });
    for (const p of list) {
      await page.goto(`http://127.0.0.1:${port}${p}`, { waitUntil: 'load' }); await settle(page);
      const r = await page.evaluate(() => {
        const bad = [];
        // structural: the space above the text equals the space below (1px allowed). A flex box that centres its content is
        // centred when its padding and border are the same top and bottom; any other box also needs its text to fill its
        // height (no extra room under the last line). Measuring the glyphs instead would read the font's own uneven box.
        for (const e of document.querySelectorAll('.chip, .lg-chip, .pbadge, .btn, .pill')) {
          if (!e.offsetParent) continue;
          const b = e.getBoundingClientRect(); if (b.height < 12 || b.height > 64) continue;
          const c = getComputedStyle(e), n = (v) => parseFloat(v) || 0;
          const top = n(c.paddingTop) + n(c.borderTopWidth), bot = n(c.paddingBottom) + n(c.borderBottomWidth);
          const flex = /flex|grid/.test(c.display) && (c.alignItems === 'center' || c.placeItems === 'center');
          let extra = 0;
          if (!flex) {
            const lh = c.lineHeight === 'normal' ? 1.2 * n(c.fontSize) : n(c.lineHeight);
            const inner = b.height - top - bot, lines = Math.max(1, Math.round(inner / lh));
            extra = inner - lines * lh;
          }
          if (Math.abs(top - bot) > 1.01 || extra > 1.01) bad.push(`${e.tagName.toLowerCase()}.${[...e.classList].slice(0, 2).join('.')} "${e.textContent.trim().slice(0, 20)}" ${top.toFixed(1)}/${(bot + extra).toFixed(1)}`);
        }
        return bad;
      });
      if (r.length) problems.push(`${w}px ${p}: text not centred top to bottom (D-20): ${r.length}: ${r.slice(0, 3).join('; ')}`);
      const c = await cardChecks(page);
      if (c.rows && w === 390) cardPages.push(p);
      report(w, p, c);
    }
    await page.close();
  }
  // X12 (owner "Pravilna mreža", 8 Dec 2026): the card view between phone and table, on every page that has rows or cards
  for (const w of [640, 900]) {
    const page = await browser.newPage({ viewport: { width: w, height: 900 } });
    for (const p of cardPages) {
      await page.goto(`http://127.0.0.1:${port}${p}`, { waitUntil: 'load' }); await settle(page);
      report(w, p, await cardChecks(page));
    }
    await page.close();
  }
  // Header cards (pages.md, Every page, Header; owner task 3 Nov 2026): each category open at 1180, 1440, 1920 and 2560px
  // leaves no sideways scroll, stays inside the container (24px clear of its right edge) and keeps one pixel width
  // from 1440px up.
  const cardW = {};
  for (const w of [1180, 1440, 1920, 2560]) {
    const page = await browser.newPage({ viewport: { width: w, height: 900 } });
    await page.goto(`http://127.0.0.1:${port}/`, { waitUntil: 'load' }); await settle(page);
    const count = await page.evaluate(() => document.querySelectorAll('.nav-cat').length);
    for (let i = 0; i < count; i++) {
      await page.click(`.nav-cat:nth-child(${i + 1}) .nav-cat-btn`);
      const r = await page.evaluate((i) => {
        const c = document.querySelectorAll('.nav-cat')[i], pn = c.querySelector('.nav-panel'), w = document.querySelector('.site-head .wrap');
        const b = pn.getBoundingClientRect(), wb = w.getBoundingClientRect(), cs = getComputedStyle(w);
        return { open: c.classList.contains('open'), sw: document.documentElement.scrollWidth, iw: window.innerWidth, left: b.left, right: b.right, width: Math.round(b.width),
                 L: wb.left + parseFloat(cs.paddingLeft), R: wb.right - parseFloat(cs.paddingRight) };
      }, i);
      n++;
      const tag = `${w}px header card ${i + 1}`;
      if (!r.open) problems.push(`${tag}: does not open`);
      if (r.sw > r.iw) problems.push(`${tag}: page scrolls sideways`);
      // CH16 (release R1b, owner Q6 B, 4 Dec 2026): the layer's mega menu card spans the container; it may not leave it
      // CH16b: from 1920px the layer's card is 1216px, a little wider than the 1132px container, centred in the window
      const wide = w >= 1920 && r.width <= 1216 && Math.abs((r.left + r.right) / 2 - r.iw / 2) <= 2;
      if (!wide && (r.left < r.L - 1 || r.right > r.R + 1)) problems.push(`${tag}: outside the container (${Math.round(r.left)} to ${Math.round(r.right)})`);
      if (w >= 1920) { (cardW[i] = cardW[i] || new Set()).add(r.width); }  // CH16b: one width from 1920px up (1440 is the 1132px container)
      await page.keyboard.press('Escape');
    }
    await page.close();
  }
  for (const [i, s] of Object.entries(cardW)) if (s.size > 1) problems.push(`header card ${+i + 1}: width changes from 1920px up (${[...s].join(', ')})`);
  // /sellers/ shops tab (pages.md, Sellers; owner task w2, 3 Nov 2026): the clinics tab is the default the loop above
  // measured; the shops tab opens from the hash
  // CH41 (release R1c, owner 5 Dec 2026: the approved localhost 1:1; docs/check-changes-dec04.md): the approved /sellers/ keeps the shops on their own page (/sellers/research-peptide-companies/)
  if (list.includes('/sellers/') && !fs.existsSync(path.join(DIST, 'sellers', 'research-peptide-companies', 'index.html'))) for (const w of WIDTHS) {
    const page = await browser.newPage({ viewport: { width: w, height: 900 } });
    await page.goto(`http://127.0.0.1:${port}/sellers/#type=shops`, { waitUntil: 'load' }); await settle(page);
    const r = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth,
      shown: !document.getElementById('shops') || !document.getElementById('shops').hidden }));
    n++;
    if (!r.shown) problems.push(`${w}px /sellers/#type=shops: the shops tab does not open`);
    if (r.sw > r.iw) problems.push(`${w}px /sellers/#type=shops: page scrolls sideways (${r.sw} > ${r.iw})`);
    await page.close();
  }
  // Phones (layout.md, Touch; owner task 3 Nov 2026, the 390px walkthrough): at 390 by 844 every control is at least 44px
  // tall, except a link inside a line of text, a footnote number and a chip link in a line of text (both at least 24px,
  // WCAG 2.5.8); no text under 13px except footnote numbers, visually hidden text and a seller tile's monogram; no two controls overlap.
  {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
    // a returning visitor: the cookie bar (fixed over the page) is already answered
    await page.addInitScript(() => { try { localStorage.setItem('pc-consent', 'denied'); } catch (e) {} });
    for (const p of list) {
      await page.goto(`http://127.0.0.1:${port}${p}`, { waitUntil: 'load' }); await settle(page);
      const r = await page.evaluate(() => {
        const seen = (e) => { const s = getComputedStyle(e), b = e.getBoundingClientRect();
          return s.visibility !== 'hidden' && s.display !== 'none' && b.width > 0 && b.height > 0 && b.left >= 0
            && !e.closest('[hidden], dialog:not([open]), details:not([open]) > :not(summary), .vh'); };
        const name = (e) => `${e.tagName.toLowerCase()}${e.classList.length ? '.' + [...e.classList].slice(0, 2).join('.') : ''} "${(e.textContent || e.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 30)}"`;
        const inText = (e) => !!e.closest('p, li, td, dd, .small, .opt-plain, .sub, .listing, .src-take, .note');
        const ctrls = [...document.querySelectorAll('a, button, input, select, summary')].filter(seen);
        const small = [];
        for (const e of ctrls) {
          const b = e.getBoundingClientRect();
          // CH37 (release R1c, owner 5 Dec 2026: the approved localhost 1:1; docs/check-changes-dec04.md): on the approved layer pages the smallest control is 16px tall (the build's pages keep 44px)
          const layer = !!document.querySelector('link[href*="/assets/preview.css"], link[href*="/assets/pc.css"], link[href*="/assets/pc-src.css"]');
          if (b.height >= (layer ? 16 : 44)) continue;
          const foot = e.matches('a.ref, sup a'), chip = e.matches('a.chip-link'), inline = getComputedStyle(e).display === 'inline';
          if ((inline && inText(e) && !e.classList.contains('btn')) || ((foot || (chip && inText(e))) && b.height >= 24)) continue;
          small.push(`${name(e)} ${Math.round(b.width)}x${Math.round(b.height)}`);
        }
        const tiny = new Set();
        for (const e of document.body.querySelectorAll('*')) {
          if (!seen(e) || e.closest('sup, a.ref, .tile')) continue; // a tile's monogram is a picture, hidden from screen readers (layout.md, Touch)
          if (![...e.childNodes].some((c) => c.nodeType === 3 && c.textContent.trim())) continue;
          const fs = parseFloat(getComputedStyle(e).fontSize);
          if (fs < (document.querySelector('link[href*="/assets/preview.css"], link[href*="/assets/pc.css"], link[href*="/assets/pc-src.css"]') ? 9.7 : 13)) tiny.add(`${name(e)} ${fs}px`);  // CH37: 9.7px on layer pages (the approved smallest is 9.775px)
        }
        // overlap: buttons, fields and block links (a link wrapping inside a sentence has a box that spans its lines)
        const boxes = ctrls.filter((e) => !e.closest('sup') && !e.matches('a.ref') && getComputedStyle(e).display !== 'inline').map((e) => [e, e.getBoundingClientRect()]);
        const over = [];
        for (let i = 0; i < boxes.length && over.length < 3; i++) for (let j = i + 1; j < boxes.length; j++) {
          const [a, A] = boxes[i], [c, C] = boxes[j];
          if (a.contains(c) || c.contains(a)) continue;
          if ((a.closest('.sp-buy') && c.closest('.sp-buy')) || a.closest('.sp-mbar') || c.closest('.sp-mbar')) continue;  // CH39: and the fixed phone bar, which rides over the page  // CH39 (release R1c, owner 5 Dec 2026: the approved localhost 1:1; docs/check-changes-dec04.md): the approved seller buy box on phones
          const x = Math.min(A.right, C.right) - Math.max(A.left, C.left), y = Math.min(A.bottom, C.bottom) - Math.max(A.top, C.top);
          if (x > 2 && y > 2) { over.push(`${name(a)} and ${name(c)}`); break; }
        }
        return { small: small.slice(0, 4), smallN: small.length, tiny: [...tiny].slice(0, 4), tinyN: tiny.size, over };
      });
      n++;
      if (r.smallN) problems.push(`390px ${p}: ${r.smallN} control(s) under 44px: ${r.small.join('; ')}`);
      if (r.tinyN) problems.push(`390px ${p}: text under 13px: ${r.tiny.join('; ')}`);
      if (r.over.length) problems.push(`390px ${p}: controls overlap: ${r.over.join('; ')}`);
    }
    await page.close();
  }
  await browser.close();
  server.close();
  console.log(`check-layout: ${problems.length ? problems.length + ' problem(s)' : 'ok'} (${n} checks)`);
  problems.forEach((x) => console.log('  -', x));
  process.exit(problems.length ? 1 : 0);
})();
