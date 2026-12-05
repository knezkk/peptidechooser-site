import asyncio,os,json,re,glob
exec(open('/home/claude/rootsrv.py').read())
OUT="/home/claude/shots48"; os.makedirs(OUT,exist_ok=True)
R=[]
def ok(n,c,x=""): R.append((n,bool(c),x))
H1={"hair": "Best peptides for hair growth in 2026", "skin": "Best peptides for skin in 2026", "weight-loss": "Best peptides for weight loss in 2026", "muscle": "Best peptides for muscle growth in 2026", "recovery": "Best peptides for healing and recovery in 2026", "libido": "Best peptides for sex in 2026", "longevity": "Best longevity peptides in 2026", "growth-hormone": "Best HGH peptides in 2026", "sleep": "Best peptides for sleep in 2026", "energy": "Best peptides for energy in 2026", "testosterone": "Best peptides for testosterone in 2026"}
GOALS={"hair":"Hair loss","skin":"Skin","weight-loss":"Weight loss","muscle":"Muscle growth","recovery":"Healing and joints","libido":"Sex drive","longevity":"Longevity and aging","growth-hormone":"Growth hormone","sleep":"Sleep","energy":"Energy","testosterone":"Testosterone"}
# static checks over every page
pages=glob.glob(ROOT+'/**/*.html',recursive=True)
bad_cta=[p for p in pages if 'Find a seller</a></div>' in open(p).read()]
ok("C4 every page: header button is 'Find your peptide' (0 pages left with 'Find a seller')", not bad_cta, bad_cta[:3])
navbad=[]
for p in pages:
    s=open(p).read(); a=s.find('aria-controls="nav-p-sellers"'); b=s.find('aria-controls="nav-p-peptides"')
    if a>=0 and b>=0 and b>a: navbad.append(p)
ok(f"C5 every page with a menu: Peptides before Sellers ({len(pages)} pages scanned)", not navbad, navbad[:3])
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); errs=[]; bad404=[]
        for w,h,t in [(1267,728,False),(390,844,True)]:
            for g,l in GOALS.items():
                pg = await b.new_page(viewport={"width":w,"height":h}, has_touch=t, is_mobile=t); pg.on("pageerror", lambda e: errs.append(g+': '+str(e)))
                pg.on("response", lambda r: bad404.append(r.url) if r.status==404 and not r.url.endswith('.ico') else None)
                await pg.route("**/*", route); await pg.goto(f"https://pv.local/{g}/", wait_until="load"); await pg.wait_for_timeout(1500)
                await pg.evaluate("document.querySelectorAll('[class*=cookie]').forEach(e=>e.remove())")
                info = await pg.evaluate("""(()=>{const w=document.getElementById('where'); const sec=[...document.querySelectorAll('main section')].map(s=>s.id||s.className.split(' ')[0]);
                  const th=(document.querySelector('#where .pt-head')||document.querySelector('#where .pt-table')||{getBoundingClientRect:()=>({top:9999})}).getBoundingClientRect().top;
                  return {h2:(w&&w.querySelector('h1, h2')||{}).innerText, goal:(document.querySelector('input[data-k=goal]:checked')||{}).value, band:(document.querySelector('.pt-band-top')||{}).innerText||'', rows:document.querySelectorAll('#where .pt-row:not(.pt-head)').length, empty:!!document.querySelector('#where .pt-empty'),
                   sec, th:Math.round(th), clinics:!!document.getElementById('clinics'), opts:!!document.querySelector('#options .decide, #options'), imgs:[...document.images].filter(i=>i.complete&&i.naturalWidth===0&&i.getAttribute('src')).map(i=>i.getAttribute('src')).slice(0,3),
                   checks:[...document.querySelectorAll('#where .pt-score')].filter(e=>/Not checked/.test(e.innerText)).length, wide:document.documentElement.scrollWidth<=innerWidth+1}})()""")
                ok(f"{w} /{g}/ table title is the researched keyword", info['h2']==H1[g], info['h2'])
                ok(f"{w} /{g}/ table filtered to the goal", info['goal']==g, info['goal'])
                ok(f"{w} /{g}/ shows rows or a clear empty message", info['rows']>0 or info['empty'], info['rows'])
                ok(f"{w} /{g}/ table comes before the explanations", info['sec'].index('where') < min([info['sec'].index(x) for x in ['options','goal-sec','legal','faq'] if x in info['sec']] or [99]), info['sec'])
                ok(f"{w} /{g}/ old clinic table removed", not info['clinics'])
                hh = await pg.evaluate("""(()=>{const v=[...document.querySelectorAll('h1')].filter(e=>e.offsetParent!==null); const h=v[0]; const sd=h&&h.closest('.sec-hd'); const nx=sd&&sd.nextElementSibling;
                   const tb=document.querySelector('#where .pt-table'); const fq=document.getElementById('faq'), og=document.getElementById('other-goals-sec');
                   const after=[...document.querySelectorAll('section.section')].filter(s=>!s.hidden&&s.id!=='where'&&s.id!=='where-old').map(s=>s.id);
                   return {n:v.length, t:h?h.innerText:'', p:sd?sd.querySelectorAll('p').length:-1, below: after, fqn: fq?fq.querySelectorAll('details.faq-item').length:0, fqBelow: !!fq&&!!tb&&fq.getBoundingClientRect().top>tb.getBoundingClientRect().bottom, ldn: (()=>{try{return [...document.querySelectorAll('script[type="application/ld+json"]')].map(s=>JSON.parse(s.textContent)).filter(j=>j['@type']==='FAQPage')[0].mainEntity.length}catch(e){return -1}})()}})()""")
                ok(f"{w} /{g}/ one page title, the researched keyword", hh['n']==1 and hh['t']==H1[g], hh)
                ok(f"{w} /{g}/ no text between the title and the table", hh['p']==0, hh)
                ok(f"{w} /{g}/ below the table only the FAQ, then Other goals", hh['below']==['faq','other-goals-sec'] and hh['fqBelow'], hh['below'])
                ok(f"{w} /{g}/ FAQ has 9+ questions and the FAQ schema matches", hh['fqn']>=9 and hh['ldn']==hh['fqn'], (hh['fqn'], hh['ldn']))
                if w>1000: ok(f"{w} /{g}/ table starts on the first screen", info['th']<h-60, info['th'])
                ok(f"{w} /{g}/ no broken images", not info['imgs'], info['imgs'])
                ok(f"{w} /{g}/ every seller has its checks", info['checks']==0, info['checks'])
                ok(f"{w} /{g}/ no sideways scroll", info['wide'])
                og = await pg.evaluate("[...document.querySelectorAll('h2')].map(e=>e.innerText).filter(t=>/other goals/i.test(t))")
                ok(f"{w} /{g}/ heading reads 'Other goals'", og==["Other goals"], og)
                if g=="hair" and w>1000:
                    await pg.screenshot(path=f"{OUT}/hair-{w}.png")
                    # owner Q1 A (R2, 5 Dec 2026): the "Preview only: on the live site this view lives at ..." line is gone, so the
                    # three C2 address checks that read it now check that it stays gone
                    async def path(): return await pg.evaluate("document.querySelector('.pt-url') ? 'pt-url shown' : 'gone'")
                    await pg.locator('.pt-fh[data-f=states]').click(); await pg.wait_for_timeout(300)
                    await pg.locator('input[data-k=states][value=CT]').check(force=True); await pg.wait_for_timeout(500)
                    ok("C2 one state: no preview address line", (await path())=="gone", await path())
                    await pg.locator('.pt-fh[data-f=type]').click(); await pg.wait_for_timeout(300)
                    await pg.locator('input[data-k=type][value=fda-approved]').check(force=True); await pg.wait_for_timeout(500)
                    ok("C2 two filters: no preview address line", (await path())=="gone", await path())
                    await pg.locator('input[data-k=states][value=CT]').uncheck(force=True); await pg.wait_for_timeout(500)
                    ok("C2 one FDA status: no preview address line", (await path())=="gone", await path())
                    await pg.locator('input[data-k=goal][value=weight-loss]').check(force=True); await pg.wait_for_timeout(1500)
                    ok("C1 picking another goal opens that goal's page and keeps the filter", "/weight-loss/" in pg.url and "type=fda-approved" in pg.url, pg.url)
                await pg.close()
            # sellers
            pg = await b.new_page(viewport={"width":w,"height":h}, has_touch=t, is_mobile=t); pg.on("pageerror", lambda e: errs.append('sellers: '+str(e)))
            await pg.route("**/*", route); await pg.goto("https://pv.local/sellers/", wait_until="load"); await pg.wait_for_timeout(1800)
            await pg.evaluate("document.querySelectorAll('[class*=cookie]').forEach(e=>e.remove())")
            q = lambda js: pg.evaluate(js)
            n0 = await q("document.querySelectorAll('.sl-table .pt-row:not(.pt-head)').length")
            ok(f"{w} C6 sellers: first 25 rows, then Show more", n0==25 and await q("!document.querySelector('.sl-more').hidden"), n0)
            ok(f"{w} C6 sellers: no counts like '56 online clinics'", not await q("/\\b\\d+ online clinics|\\d+ research-use shops|\\d+ of \\d+ sellers/.test(document.querySelector('main').innerText)"))
            ok(f"{w} C6 sellers: no lab shops by default", await q("![...document.querySelectorAll('.sl-table .pt-row')].some(r=>/Not linked/.test(r.innerText))"))
            ok(f"{w} C6 sellers: paid buttons go through /out/ with rel=sponsored", await q("[...document.querySelectorAll('.sl-table .pv-buy-aff')].every(a=>/\\/out\\//.test(a.getAttribute('href'))&&/sponsored/.test(a.rel))"))
            ok(f"{w} C6 sellers: no arrows on buttons", await q("![...document.querySelectorAll('.sl-table .pv-buy')].some(a=>/→/.test(a.innerText))"))
            ok(f"{w} C6 sellers: no broken images", await q("![...document.images].some(i=>i.complete&&i.naturalWidth===0&&i.getAttribute('src'))"))
            if t: await pg.evaluate("document.querySelector('#sellers .pt-sidebtn').click()"); await pg.wait_for_timeout(300)
            await pg.locator('#sellers input[data-k=goal][value=hair]').check(force=True); await pg.wait_for_timeout(500)
            ok(f"{w} C6 goal filter: every row sells for hair loss", await q("[...document.querySelectorAll('.sl-table .pt-row:not(.pt-head)')].every(r=>/Hair loss/.test(r.innerText))"))
            await pg.locator('#sellers input[data-k=goal][value=""]').check(force=True); await pg.wait_for_timeout(500)
            await pg.locator('#sellers .pt-fh[data-f=states]').click(); await pg.wait_for_timeout(300)
            n1 = await q("document.querySelectorAll('.sl-table .pt-row:not(.pt-head)').length")
            await pg.locator('#sellers input[data-k=states][value=AR]').check(force=True); await pg.wait_for_timeout(500)
            ok(f"{w} C6 state filter: state in the address", "state=ar" in pg.url, pg.url)
            await pg.locator('#sellers input[data-k=states][value=AR]').uncheck(force=True); await pg.wait_for_timeout(400)
            await pg.locator('#sl-sort').select_option("price"); await pg.wait_for_timeout(400)
            pr = await q("[...document.querySelectorAll('.sl-table .pt-row:not(.pt-head) .sl-from b')].map(b=>parseFloat(b.innerText.replace(/[$,]/g,'')))")
            ok(f"{w} C6 cheapest first really is cheapest first", pr==sorted(pr) and len(pr)>5, pr[:6])
            await pg.locator('#sl-q').fill("mydrhnk"); await pg.wait_for_timeout(500)
            ok(f"{w} C6 search with a typo finds MyDrHank", await q("[...document.querySelectorAll('.sl-table .pt-row:not(.pt-head)')].some(r=>/MyDrHank/.test(r.innerText))"))
            await pg.locator('#sl-q').fill(""); await pg.wait_for_timeout(400)
            await pg.evaluate("document.getElementById('sl-shops').click()"); await pg.wait_for_timeout(500)
            ok(f"{w} C6 lab toggle shows shops, not linked", await q("!!document.querySelector('.sl-table .pt-band-lab') && [...document.querySelectorAll('.sl-table .pt-band-lab ~ .pt-row')].every(r=>!r.querySelector('.pv-buy'))"))
            ok(f"{w} C6 no sideways scroll", await q("document.documentElement.scrollWidth<=innerWidth+1"))
            await pg.evaluate("document.getElementById('sellers').scrollIntoView()"); await pg.wait_for_timeout(300)
            await pg.screenshot(path=f"{OUT}/sellers-{w}.png")
            await pg.close()
        ok("no script errors", not errs, errs[:4])
        ok("no missing files (404)", not [u for u in bad404 if 'pv.local' in u], list(set(bad404))[:5])
        await b.close()
        fails=[r for r in R if not r[1]]
        print("\n".join("FAIL "+n+"  "+str(x)[:200] for n,c,x in fails)); print("passed",len(R)-len(fails),"of",len(R))
asyncio.run(main())
