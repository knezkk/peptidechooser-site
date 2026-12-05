"""Home: remove the 3D body figure from #goals and mark the chooser for the
goal-as-question-1 card (built by preview.js, styled in preview.css)."""
import sys,os,re
root=sys.argv[1]; p=os.path.join(root,'index.html'); h=open(p).read()
i=h.find('<div class="figure"')
if i<0: print('goalstep: no figure'); sys.exit(0)
d=0; j=i
for m in re.finditer(r'<(/?)div\b',h[i:]):
    d+= -1 if m.group(1) else 1
    if d==0: j=i+m.end(); j=h.find('>',j)+1; break
h=h[:i]+h[j:]
h=h.replace('class="chooser flow" id="goals"','class="chooser flow gs" id="goals"',1)
open(p,'w').write(h); print('goalstep: figure removed', j-i, 'chars')
