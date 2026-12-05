from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch()
    for w in [1440,1024,820,390]:
        pg=b.new_page(viewport={'width':w,'height':900},device_scale_factor=1)
        pg.goto('http://localhost:8090/',wait_until='networkidle')
        el=pg.wait_for_selector('#goal-q',timeout=5000)  # R2: on the home preview.js starts after load (CH45)
        r=pg.evaluate("""()=>[...document.querySelectorAll('.gs-opt')].map(e=>{const r=e.getBoundingClientRect();return Math.round(r.width)+'x'+Math.round(r.height)})""")
        print(w,sorted(set(r)))
        el.screenshot(path=f'/tmp/gq{w}.png')
    b.close()
