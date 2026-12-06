"""Replace the remaining line illustrations with the generated clay icons (same set as the home quiz and megamenu).
UI controls (chevrons, search, close, arrows, rss, stars) stay as line icons."""
import os, re, sys
R = sys.argv[1]; V = 'g6'
def img(k, s=24, cls='gi'):
    return f'<img class="{cls}" src="/assets/gen/icon-{k}.webp?v={V}" alt="" width="{s}" height="{s}" loading="lazy" decoding="async">'
SVG = r'<svg\b.*?</svg>'
SP_T = [('Lowest', 'price-tag'), ('Care fee', 'care-fee'), ('What you get', 'package'), ('Products', 'products'), ('Ships', 'map-pin'),
        ('FDA letter', 'fda-letters'), ('Company', 'building'), ('Lab report', 'coa'), ('For people', 'not-for-people')]
SP_B = {'sp-b-ok': 'shield-check', 'sp-b-info': 'shield', 'sp-b-warn': 'warning', 'sp-b-letter': 'fda-letters', 'sp-b-ruo': 'not-for-people'}
GOALS = [('Weight', 'weight-loss'), ('Hair and skin', 'hair'), ('Hair', 'hair'), ('Testosterone', 'testosterone'), ('Sex drive', 'libido'),
         ('Growth hormone', 'growth-hormone'), ('Longevity', 'longevity'), ('Healing', 'recovery'), ('Skin', 'skin'), ('Sleep', 'sleep'), ('Energy', 'energy')]
n = 0
for d, _, fs in os.walk(R):
    if '/out' in d: continue
    for f in fs:
        if not f.endswith('.html'): continue
        p = os.path.join(d, f); h = open(p, errors='ignore').read(); o = h
        # seller facts: icon chosen by the tile's own label, the first words after the icon (X5, 6 Dec 2026: the old
        # rule took the first map label found anywhere in the next 200 characters, so "Company" got the next tile's "FDA letter")
        def spt(m):
            after = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h[m.end():m.end() + 200])).strip()
            k = next((k for lab, k in SP_T if after.startswith(lab)), None)
            if not k: raise SystemExit('iconswap: seller fact without a map row: ' + after[:40] + ' (' + p + ')')
            return f'<span class="sp-t-ic gi-wrap">{img(k, 28)}</span>'
        h = re.sub(r'<span class="sp-t-ic">' + SVG + r'</span>', spt, h, flags=re.S)
        def spb(m):
            cls = m.group(1); k = next((v for c, v in SP_B.items() if c in cls), None)
            return f'<span class="{cls}">{img(k, 18, "gi gi-b")}' if k else m.group(0)
        h = re.sub(r'<span class="(sp-badge[^"]*)">' + SVG, spb, h, flags=re.S)
        h = re.sub(r'<span class="ab-ic ab-yes">' + SVG + '</span>', f'<span class="ab-ic ab-yes gi-wrap">{img("yes", 22)}</span>', h, flags=re.S)
        h = re.sub(r'<span class="ab-ic ab-no">' + SVG + '</span>', f'<span class="ab-ic ab-no gi-wrap">{img("no", 22)}</span>', h, flags=re.S)
        h = re.sub(r'(<span class="ccl-yn ccl-y"[^>]*>)' + SVG, lambda m: m.group(1) + img('yes', 20), h, flags=re.S)
        h = re.sub(r'(<span class="ccl-yn ccl-n"[^>]*>)' + SVG, lambda m: m.group(1) + img('no', 20), h, flags=re.S)
        def gi(m):
            after = re.sub(r'<[^>]+>', ' ', h[m.end():m.end() + 120])
            for lab, k in GOALS:
                if lab in after: return f'<span class="{m.group(1)} gi-wrap" aria-hidden="true">{img(k, 32)}</span>'
            return m.group(0)
        h = re.sub(r'<span class="((?:ccl|cp2)-gi)"(?: aria-hidden="true")?>' + SVG + '</span>', gi, h, flags=re.S)
        h = h.replace('<a class="brand" href="/"><img src="/assets/logo.svg" alt="" width="50" height="20">', '<a class="brand" href="/"><img src="/assets/gen/logo-mark.webp?v=g6" alt="" width="50" height="20" class="brand-3d">')
        if h != o:
            n += 1; open(p, 'w').write(h)
print('iconswap:', n, 'pages')
