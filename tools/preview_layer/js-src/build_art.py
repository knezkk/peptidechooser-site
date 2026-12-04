import re,os,shutil
src='/home/claude/site'; dst='/home/claude/art'
shutil.rmtree(dst,ignore_errors=True); os.makedirs(dst)
s=open(src+'/index.html').read()
s=s.replace('href="/#quiz"','href="#quiz"').replace('href="/#where"','href="#where"')
refs=set(re.findall(r'(?:src|href|data-base|data-src)="(/[^"#?]+)',s))
for m in re.findall(r'srcset="([^"]+)"',s):
    for part in m.split(','):
        u=part.strip().split(' ')[0]
        if u.startswith('/'): refs.add(u)
need={r.lstrip('/') for r in refs if os.path.isfile(src+r)}
for d in ['assets/body/neutral-clay','assets/fonts']:
    for f in os.listdir(src+'/'+d): need.add(d+'/'+f)
need|={'assets/pv-table.json','search-index.json','sellers/home.json','assets/preview.css','assets/preview.js','assets/motion.js','assets/home.js','assets/nav.js'}
need={n for n in need if not n.endswith(('.html','.txt')) and os.path.isfile(src+'/'+n)}
s=re.sub(r'((?:src|href|data-base|data-src|content)=")/(assets|windows|search-index|sellers/home|site\.webmanifest)', r'\1\2', s)
s=re.sub(r'(srcset="[^"]*)', lambda m: m.group(1).replace(' /assets',' assets').replace('"/assets','"assets'), s)
s=s.replace('url(/assets','url(assets')
open(dst+'/index.html','w').write(s)
for n in need:
    os.makedirs(os.path.dirname(dst+'/'+n),exist_ok=True); shutil.copy(src+'/'+n,dst+'/'+n)
for f in ['sellers/home.json','assets/home.js','search-index.json','assets/pv-table.json']:
    t=open(dst+'/'+f).read()
    for l in set(re.findall(r'/assets/(logos/[^"\'\\ ]+)',t)):
        if os.path.isfile(src+'/assets/'+l): os.makedirs(dst+'/assets/logos',exist_ok=True); shutil.copy(src+'/assets/'+l,dst+'/assets/'+l)
    t=t.replace("'/sellers/home.json'","'sellers/home.json'").replace('"/sellers/home.json"','"sellers/home.json"').replace("'/search-index.json'","'search-index.json'").replace('"/search-index.json"','"search-index.json"')
    t=t.replace('"/assets/','"assets/').replace('"\\/assets\\/','"assets\\/').replace("'/assets/","'assets/")
    open(dst+'/'+f,'w').write(t)
print(sum(len(fs) for _,_,fs in os.walk(dst)),'files; abs left:',re.findall(r'"/(?:assets|windows)[^"]*"',s)[:3])
