import asyncio
exec(open('/home/claude/rootsrv.py').read())
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--ignore-certificate-errors'])
    for u in ['','menopause/','weight-loss/pills/','compare/','search/','sellers/everprime/tirzepatide/']:
      pg=await b.new_page(viewport={'width':1440,'height':900},ignore_https_errors=True); await pg.route("**/*",route)
      await pg.goto('https://pv.local/'+u); await pg.wait_for_timeout(700)
      await pg.evaluate("document.querySelectorAll('#cookie,#ck-set').forEach(e=>e.remove())")
      res=[]
      for t in ['By goal','Peptides','Sellers','Learn']:
        await pg.click(f'.nav-cat-btn:has-text("{t}")'); await pg.wait_for_timeout(350)
        r=await pg.evaluate("(()=>{const p=[...document.querySelectorAll('.nav-panel')].find(x=>x.getBoundingClientRect().height>100);if(!p)return 'nopanel';const b=p.getBoundingClientRect();const e=document.elementFromPoint(b.x+b.width/2,b.y+60);return p.contains(e)?'ok':'HIDDEN'})()")
        res.append(t+':'+r)
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(200)
      print(u or 'home',res)
      if u=='hair/': await pg.click('.nav-cat-btn:has-text("Sellers")'); await pg.wait_for_timeout(400); await pg.screenshot(path='/tmp/mm_sell.png')
      await pg.close()
    await b.close()
asyncio.run(main())
