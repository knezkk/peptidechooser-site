"""Last build step: every internal link must reach a page and, when it names a #section, that section.
Known fixes first, then any link whose #section does not exist on the target keeps the page and drops the #section.
Also adds a version to generated image URLs so browsers load the new pictures."""
import os, re, sys, html
R = sys.argv[1]
JSIDS = {'quiz', 'goal-q'}
pages = {}
for d, _, fs in os.walk(R):
    for f in fs:
        if f.endswith('.html'):
            pages[os.path.join(d, f)] = None
ids = {}
def getids(p):
    if p not in ids:
        ids[p] = set(re.findall(r'\bid="([^"]+)"', open(p, errors='ignore').read()))
    return ids[p]
def target(path, cur):
    if path == '':
        return cur
    for c in (R + path + ('index.html' if path.endswith('/') else ''), R + path + '/index.html', R + path):
        if os.path.isfile(c):
            return c
    return None
VER = 'g5'
n_fix = n_drop = 0
for p in pages:
    rel = '/' + os.path.relpath(p, R)
    if rel.startswith(('/out/', '/_')):
        continue
    h = open(p, errors='ignore').read()
    o = h
    # peptide pages: FAQ "More" links point at sections that are now one facts table
    if rel.startswith('/peptides/'):
        h = re.sub(r'href="#(uses|research|safety|legal)"', 'href="#facts"', h)
    # seller checks for one substance: the peptide page lists who sells it
    def sub_fix(m):
        s = m.group(1)
        t = R + f'/peptides/{s}/index.html'
        if os.path.isfile(t):
            return f'href="/peptides/{s}/#sold"' if 'sold' in getids(t) else f'href="/peptides/{s}/"'
        return 'href="/sellers/"'
    h = re.sub(r'href="/sellers/#substance=([a-z0-9-]+)"', sub_fix, h)
    h = h.replace('href="/hair/#clinics"', 'href="/hair/#where"')
    # every real page gets the shared design and menu script
    if 'http-equiv="refresh"' not in h and '/assets/preview.css' not in h and '</head>' in h:
        h = h.replace('</head>', '<link rel="stylesheet" href="/assets/preview.css?v=c1">\n</head>', 1)
    # generic: drop a #section that does not exist on the target page
    def fix(href0):
        global n_drop
        href = html.unescape(href0)
        if href.startswith(('http', 'mailto:', 'tel:', 'javascript:')) or '#' not in href:
            return href0
        path, _, frag = href.partition('#')
        if not frag or frag in JSIDS:
            return href0
        t = target(path.split('?')[0], p)
        if not t or not t.endswith('.html') or frag in getids(t):
            return href0
        n_drop += 1
        return path or '#main'
    body = re.split(r'(<script.*?</script>)', h, flags=re.S)
    body = [b if b.startswith('<script') else re.sub(r'(<a\b[^>]*?\bhref=")([^"]*)(")', lambda m: m.group(1) + fix(m.group(2)) + m.group(3), b) for b in body]
    h = ''.join(body)
    # new generated pictures: version the URLs so a cached old picture is not shown
    # product pictures: add a 2x file so they stay sharp on retina screens
    h = re.sub(r'(/assets/art3d/([a-z-]+)-480\.webp) 480w', r'\1 480w, /assets/art3d/\2-960.webp 960w', h)
    h = re.sub(r'(/assets/(?:art3d|photos|gen)/[A-Za-z0-9_.-]+\.(?:webp|jpg|png))(?!\?)', r'\1?v=' + VER, h)
    if h != o:
        n_fix += 1
        open(p, 'w').write(h)
# product names in the price table link to a peptide page only where one exists
peps = sorted(d for d in os.listdir(os.path.join(R, 'peptides')) if os.path.isfile(os.path.join(R, 'peptides', d, 'index.html')))
js = os.path.join(R, 'assets', 'preview.js'); t = open(js).read()
if not t.startswith('window.PV_PEPS'):
    open(js, 'w').write('window.PV_PEPS=' + repr(peps).replace("'", '"') + ';\n' + t)
print(f'linkfix: {n_fix} pages changed, {n_drop} missing #sections dropped')
