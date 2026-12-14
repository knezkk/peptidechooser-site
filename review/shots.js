// Review only (side branch): full-page and table shots of the X17 guides at the six guide widths, after scrolling so
// every faded row has shown. Not part of the site build.
const { chromium } = require('playwright');
const fs = require('fs');
const pages = ['compounded-tirzepatide-price', 'sermorelin-cost', 'is-retatrutide-fda-approved'];
const widths = [390, 640, 900, 1180, 1440, 1920];
(async () => {
  const b = await chromium.launch();
  fs.mkdirSync('review/x17', { recursive: true });
  for (const p of pages) for (const w of widths) {
    const ctx = await b.newContext({ viewport: { width: w, height: 900 }, deviceScaleFactor: w <= 640 ? 2 : 1 });
    const pg = await ctx.newPage();
    await pg.goto(`http://127.0.0.1:8799/learn/${p}/`, { waitUntil: 'networkidle' });
    const rej = pg.getByRole('button', { name: 'Reject' });
    if (await rej.count()) { try { await rej.first().click({ timeout: 3000 }); } catch (e) {} }
    const h = await pg.evaluate(() => document.body.scrollHeight);
    for (let y = 0; y < h; y += 300) { await pg.evaluate(v => window.scrollTo(0, v), y); await pg.waitForTimeout(120); }
    await pg.waitForTimeout(1200);
    await pg.evaluate(() => window.scrollTo(0, 0)); await pg.waitForTimeout(300);
    await pg.screenshot({ path: `review/x17/${p}-${w}-full.png`, fullPage: true });
    const box = await pg.evaluate(() => {
      const hd = [...document.querySelectorAll('*')].find(e => e.children.length === 0 && e.textContent.trim() === 'Price by dose');
      if (!hd) return null;
      let a = hd; while (a && !a.querySelector('.pt-band')) a = a.parentElement;
      if (!a) return null;
      const r = a.getBoundingClientRect();
      return { x: 0, y: Math.max(0, r.top + scrollY - 140), width: innerWidth, height: r.height + 260 };
    });
    if (box) await pg.screenshot({ path: `review/x17/${p}-${w}-table.png`, fullPage: true, clip: box });
    const m = await pg.evaluate(() => ({ sideways: document.documentElement.scrollWidth > innerWidth, desc: (document.querySelector('meta[name=description]') || {}).content, title: document.title, h1: (document.querySelector('h1') || {}).textContent }));
    console.log(p, w, JSON.stringify(m));
    await ctx.close();
  }
  await b.close();
})();
