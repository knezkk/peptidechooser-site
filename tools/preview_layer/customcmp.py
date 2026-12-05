# "Compare any two peptides": /compare/peptides/vs/?a=x&b=y renders the same layout as the pair pages, in the browser.
# Data: _pepdata.json written by pairpage.py. Not indexed (one URL, many combinations); canonical to the hub.
import sys, os, re, json, html as H
R = sys.argv[1]; SITE = 'https://peptidechooser.com'
PV = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(f'{PV}/_pepdata.json'))
E = H.escape
# facts read from the finished peptide pages (built after pairpage.py)
def tx(h): return re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', ' ', h or ''))).strip()
for k, x in D['items'].items():
    f = f'{R}/peptides/{k}/index.html'
    pg = open(f, encoding='utf-8').read() if os.path.exists(f) else ''
    GN = {"hair": "hair loss", "skin": "skin", "weight-loss": "weight loss", "muscle": "muscle growth", "recovery": "healing", "libido": "sex drive", "longevity": "longevity",
          "growth-hormone": "growth hormone", "sleep": "sleep", "energy": "energy", "testosterone": "low testosterone"}
    if not x.get('uselbl'):
        t = tx((re.search(r'<p class="pp-intro">(.*?)</p>', pg, re.S) or [None, ''])[1])
        m = re.match(r'.+? is an? (?:peptide|medicine) used for (.+?)\.?$', t)
        gl = [GN.get(g, g) for g in x['g']]
        gtxt = ('Used for ' + (', '.join(gl[:-1]) + ' and ' + gl[-1] if len(gl) > 1 else gl[0]) + '.') if gl else ''
        x['use'] = ('Used for ' + m.group(1).rstrip('.') + '.') if m else (gtxt or x['use'])
        x['use'] = re.sub(r' and (\w+) and ', r', \1 and ', x['use']); x['use'] = re.sub(r'(?<!low )testosterone\.$', 'low testosterone.', x['use'])
        if x['st'] != 'ok' and x['use'] and 'evidence' not in x['use']: x['use'] += ' Not FDA approved for this.'
    x['forms'] = [f_ for f_ in x['forms'] if f_.lower() not in ('unknown', 'not stated')]
    if x['let'] is None:
        m = re.search(r'FDA warning letters<button class="pp-q".*?</dt><dd>(.*?)</dd>', pg, re.S)
        if m:
            d = tx(m.group(1))
            if d.startswith('No FDA warning letter'): x['let'] = 0
            else:
                n = re.search(r'(\d+)', d)
                if n: x['let'] = int(n.group(1))
src = open(f'{R}/compare/peptides/index.html', encoding='utf-8').read()
P = '/compare/peptides/vs/'
title = 'Compare Two Peptides Side by Side | Peptide Chooser'
desc = 'Pick any two peptides and see FDA status, side effects from FDA labels, clinic prices and the difference, side by side.'
s = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', src, count=1, flags=re.S)
s = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + E(desc), s, count=1)
s = re.sub(r'(og:title" content=")[^"]*', lambda m: m.group(1) + E(title), s, count=1)
s = re.sub(r'(og:description" content=")[^"]*', lambda m: m.group(1) + E(desc), s, count=1)
s = re.sub(r'(og:url" content=")[^"]*', lambda m: m.group(1) + SITE + P, s, count=1)
# canonical stays on the hub; keep the page out of the index
s = s.replace('</head>', '<meta name="robots" content="noindex, follow">\n</head>', 1)
s = re.sub(r'<script type="application/ld\+json">\{"@context": ?"https://schema.org", ?"@type": ?"(ItemList|FAQPage)".*?</script>', '', s, flags=re.S)
crumbs = [("Home", "/"), ("Compare", "/compare/"), ("Compare peptides", "/compare/peptides/"), ("Compare two", P)]
nav = '<nav class="crumbs wrap cv-crumbs" aria-label="Breadcrumb">' + '<span aria-hidden="true">/</span>'.join(f'<a href="{h}">{n}</a>' for n, h in crumbs[:-1]) + f'<span aria-hidden="true">/</span><span aria-current="page">{crumbs[-1][0]}</span></nav>'
s = re.sub(r'<nav class="crumbs wrap[^"]*" aria-label="Breadcrumb">.*?</nav>', lambda m: nav, s, count=1, flags=re.S)
opts = ''.join(f'<option value="{k}">{E(x["n"])}</option>' for k, x in sorted(D['items'].items(), key=lambda kv: kv[1]['n'].lower()))
picker = ('<form class="cp2-pick-f cvx-f" id="cvx-f" aria-label="Compare two peptides">'
          '<label class="pv-sr" for="cvx-a">First peptide</label><select id="cvx-a" class="input" required><option value="">First peptide</option>' + opts + '</select>'
          '<button type="button" class="cvx-swap" id="cvx-swap" aria-label="Swap the two peptides"><svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M7 7h12l-3-3M17 17H5l3 3" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>'
          '<label class="pv-sr" for="cvx-b">Second peptide</label><select id="cvx-b" class="input" required><option value="">Second peptide</option>' + opts + '</select>'
          '<button class="btn btn-ink" type="submit">Compare</button></form>')
main = (f'<section class="section cv-hero cvx"><div class="wrap"><h1 id="cvx-h1">Compare two peptides</h1>{picker}'
        f'<div id="cvx-root" aria-live="polite"><p class="cvx-empty">Pick two peptides above to see them side by side.</p></div></div></section>'
        f'<span id="new-tab" hidden>Opens in a new tab</span>'
        f'<script>window.PCMP={json.dumps(D, separators=(",", ":"))};</script><script>{open(f"{PV}/cmpvs.js", encoding="utf-8").read()}</script>')
s = re.sub(r'(<main id="main">).*?(</main>)', lambda m: m.group(1) + main + m.group(2), s, count=1, flags=re.S)
os.makedirs(f'{R}{P}', exist_ok=True)
open(f'{R}{P}index.html', 'w', encoding='utf-8').write(s)
print('custom compare page:', len(D['items']), 'peptides,', len(D['items']) * (len(D['items']) - 1) // 2, 'combinations')
