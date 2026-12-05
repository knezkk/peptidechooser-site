import os,re,html,collections,sys
R='/home/claude/s8090'
pages={}
for d,_,fs in os.walk(R):
  for f in fs:
    if f.endswith('.html'):
      p=os.path.join(d,f); rel='/'+os.path.relpath(p,R).replace('index.html','')
      pages[rel]=p
ids={}
def getids(p):
  if p not in ids:
    h=open(p,errors='ignore').read(); ids[p]=set(re.findall(r'\bid="([^"]+)"',h))
  return ids[p]
JSIDS={'quiz','goal-q'}
bad=collections.defaultdict(set); badfrag=collections.defaultdict(set); n=0
for rel,p in pages.items():
  if rel.startswith('/out/') or rel.startswith('/_'): continue
  h=open(p,errors='ignore').read()
  h=re.sub(r'<script.*?</script>','',h,flags=re.S)
  for href in re.findall(r'<a\b[^>]*\bhref="([^"]*)"',h):
    href=html.unescape(href); n+=1
    if href.startswith(('http','mailto:','tel:','javascript:')) or href=='' : continue
    path,_,frag=href.partition('#')
    path=path.split('?')[0]
    if path=='': target=p
    else:
      if not path.startswith('/'): path=os.path.normpath(os.path.join(os.path.dirname(rel),path))+('/' if path.endswith('/') else '')
      cand=[R+path+('index.html' if path.endswith('/') else ''), R+path+'/index.html', R+path]
      target=next((c for c in cand if os.path.isfile(c)),None)
      if not target: bad[href].add(rel); continue
    if frag and target.endswith('.html') and frag not in getids(target) and frag not in JSIDS:
      badfrag[href if path else rel+'#'+frag].add(rel)
print('links',n,'pages',len(pages))
print('BROKEN PATHS',len(bad))
for k,v in sorted(bad.items(),key=lambda x:-len(x[1]))[:60]: print(' ',k,len(v),sorted(v)[:3])
print('BROKEN ANCHORS',len(badfrag))
for k,v in sorted(badfrag.items(),key=lambda x:-len(x[1]))[:60]: print(' ',k,len(v),sorted(v)[:3])
