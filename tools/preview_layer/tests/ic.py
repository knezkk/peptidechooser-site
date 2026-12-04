from playwright.sync_api import sync_playwright
import sys
shots=[('hair','/hair/','.pbadge-i'),('seller','/sellers/amino-science/','.sp-t-ic'),('sellerb','/sellers/rxspan-md/','.sp-badge'),('about','/about/','.ab-ic'),('ccl','/compare/clinics/','.ccl-gi'),('cp2','/compare/peptides/','.cp2-gi')]
with sync_playwright() as p:
    b=p.chromium.launch()
    for w in [1440,820,390]:
        for tag,u,sel in shots:
            pg=b.new_page(viewport={'width':w,'height':1000})
            pg.goto('http://localhost:8090'+u,wait_until='networkidle')
            pg.evaluate("document.querySelectorAll('.cc-bar,#cookie,[class*=consent]').forEach(e=>e.remove())")
            info=pg.evaluate("""(s)=>{const e=[...document.querySelectorAll(s)];const imgs=[...document.querySelectorAll('img[src*="/assets/gen/icon-"]')];
              const broken=imgs.filter(i=>i.complete&&i.naturalWidth===0).length;
              const ov=document.documentElement.scrollWidth>innerWidth;
              return {n:e.length,broken,ov,first:e[0]?Math.round(e[0].getBoundingClientRect().width):0}}""",sel)
            print(w,tag,info)
            el=pg.query_selector(sel)
            if el:
                el.scroll_into_view_if_needed(); pg.wait_for_timeout(300)
                bb=el.bounding_box(); y=max(0,bb['y']-120)
                pg.screenshot(path=f'/tmp/ic_{tag}_{w}.png',clip={'x':0,'y':y,'width':w,'height':min(520,1000-y) if y<480 else 520})
            pg.close()
    b.close()
