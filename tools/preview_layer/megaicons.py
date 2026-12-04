"""Megamenu: replace the line icons with the generated clay icons (same set as the home goal question)."""
import os,re,sys
R=sys.argv[1]
M={'/hair/':'hair','/skin/':'skin','/muscle/':'muscle','/recovery/':'recovery','/growth-hormone/':'growth-hormone','/libido/':'libido',
 '/longevity/':'longevity','/weight-loss/':'weight-loss','/testosterone/':'testosterone','/sleep/':'sleep','/energy/':'energy','/menopause/':'menopause',
 '/peptides/':'peptides-list','/compare/peptides/':'compare','/learn/are-peptides-legal-in-the-us/':'legal','/sellers/online-clinics/':'clinics',
 '/sellers/research-peptide-companies/':'research','/compare/clinics/':'compare-clinics','/fda-warning-letters/':'fda-letters',
 '/learn/#t-basics':'basics','/learn/#t-legal':'legal','/learn/#t-weight':'weight-loss','/learn/#t-hair':'hair','/learn/#t-skin':'skin',
 '/learn/#t-muscle':'muscle','/learn/#t-longevity':'longevity','/learn/#t-libido':'libido','/learn/#t-buying':'buying','/learn/':'guides'}
pat=re.compile(r'(<a class="pv-link" href="([^"]+)"><span class="pv-ic)">(.*?)</span>',re.S)
n=0;miss=set()
for d,_,fs in os.walk(R):
  for f in fs:
    if not f.endswith('.html'): continue
    p=os.path.join(d,f); h=open(p).read()
    def rep(m):
      global n
      k=M.get(m.group(2))
      if not k: miss.add(m.group(2)); return m.group(0)
      n+=1
      return f'{m.group(1)} pv-ic3d"><img src="/assets/gen/icon-{k}.webp?v=g5" alt="" width="36" height="36" loading="lazy" decoding="async"></span>'
    h2=pat.sub(rep,h)
    if h2!=h: open(p,'w').write(h2)
print('megaicons:',n,'icons; unmapped:',sorted(miss))
