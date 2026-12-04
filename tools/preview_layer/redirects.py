# Server 301s for every live URL that the release removes (w3 T1, 4 Dec 2026).
# 1) the learn-guide moves from _redirects_learn.txt go into _redirects;
# 2) every old seller-vs-seller compare page that is now a meta-refresh page gets a 301 to its target;
# 3) NOT for seller pages: owner decision 23 Nov 2026 (w2 #249, Q1 A) - shops that leave the data keep their
#    archive pages, made by the build from LIVE_SELLER_ARCHIVE; no redirect to /sellers/.
# Fails the build when a source is missing, so nothing is skipped silently.
import os, re, sys
R = sys.argv[1]
red_p = os.path.join(R, '_redirects')
if not os.path.exists(red_p): raise SystemExit('redirects: _redirects missing')
lines = open(red_p).read().rstrip('\n').split('\n')
have = {l.split()[0] for l in lines if l.strip() and not l.startswith('#')}
add = []
def built(src):
    """a real page in the build (not a redirect stub) keeps its address: no 301 over it (owner answers Q3 A and Q4 A,
    4 Dec 2026: the release turns no live page into a redirect)"""
    f = os.path.join(R, src.strip('/'), 'index.html')
    return os.path.isfile(f) and 'http-equiv="refresh"' not in open(f, errors='ignore').read(3000)
def rule(src, dst):
    if src not in have and not built(src):
        add.append(f'{src} {dst} 301'); have.add(src)
lp = os.path.join(R, '_redirects_learn.txt')
if not os.path.exists(lp): raise SystemExit('redirects: _redirects_learn.txt missing')
for l in open(lp):
    p = l.split()
    if len(p) >= 2: rule(p[0], p[1])
n_cmp = 0
cdir = os.path.join(R, 'compare')
for d in sorted(os.listdir(cdir)):
    f = os.path.join(cdir, d, 'index.html')
    if '-vs-' not in d or not os.path.isfile(f): continue
    h = open(f, errors='ignore').read(3000)
    m = re.search(r'http-equiv="refresh" content="0;\s*url=([^"]+)"', h)
    if m:
        rule(f'/compare/{d}/', m.group(1).replace('&amp;', '&')); n_cmp += 1
# since Q3 A the seller-vs-seller pages stay built pages (run.py puts back any a step turned into a redirect), so finding
# none is the expected case; a refresh page left in compare/ still gets its 301 above
open(red_p, 'w').write('\n'.join(lines + add) + '\n')
print(f'redirects: +{len(add)} rules ({n_cmp} compare pages)')
