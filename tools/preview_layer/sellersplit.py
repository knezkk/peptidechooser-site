# Split /sellers/ into /sellers/online-clinics/ and /sellers/research-peptide-companies/ (local preview)
import sys, os, re, json, glob
R = sys.argv[1]
src = open(f'{R}/sellers/index.html').read()
home = json.load(open(f'{R}/sellers/home.json'))
def slug(x): m = re.search(r'/sellers/([^/]+)/', x['h']); return m.group(1) if m else ''
ncl = sum(1 for x in home if x['t'] == 'clinic'); nsh = sum(1 for x in home if x['t'] == 'shop')
SITE = 'https://peptidechooser.com'
SWITCH = lambda cur: ('<nav class="sl-switch" aria-label="Seller type">'
  f'<a href="/sellers/online-clinics/"{" aria-current=\"page\"" if cur=="c" else ""}>Online clinics<small>{ncl}</small></a>'
  f'<a href="/sellers/research-peptide-companies/" class="sl-sw-lab"{" aria-current=\"page\"" if cur=="s" else ""}>Research peptide companies<small>{nsh}</small></a></nav>')
PAGES = {
 'online-clinics': dict(t='c', title='Online Peptide Clinics: Prices and Checks (2026)',
   desc=f'{ncl} online peptide clinics compared. A US doctor prescribes, a licensed pharmacy ships. See prices, what each clinic offers and our checks.',
   h1='Online peptide clinics', sub='Clinics that prescribe peptides online and ship to your door', crumb='Online clinics'),
 'research-peptide-companies': dict(t='s', title='Research Peptide Companies: Checks and FDA Letters (2026)',
   desc=f'{nsh} research peptide companies checked: lab tests, FDA warning letters and red flags. Sold for lab use only. See the legal way to get each peptide.',
   h1='Research peptide companies', sub='Lab-use-only shops, with our checks and FDA letters', crumb='Research peptide companies'),
}
def build(key, P):
    s = src
    url = f'{SITE}/sellers/{key}/'
    s = re.sub(r'<title>.*?</title>', f'<title>{P["title"]}</title>', s, 1, re.S)
    s = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + P['desc'], s, 1)
    s = re.sub(r'(og:title" content=")[^"]*', lambda m: m.group(1) + P['title'], s, 1)
    s = re.sub(r'(og:description" content=")[^"]*', lambda m: m.group(1) + P['desc'], s, 1)
    s = s.replace('<link rel="canonical" href="https://peptidechooser.com/sellers/">', f'<link rel="canonical" href="{url}">')
    s = s.replace('og:url" content="https://peptidechooser.com/sellers/"', f'og:url" content="{url}"')
    s = s.replace('<span aria-current="page">Sellers</span></nav>', f'<a href="/sellers/">Sellers</a><span aria-hidden="true">/</span><span aria-current="page">{P["crumb"]}</span></nav>', 1)
    s = s.replace('{"@type": "ListItem", "position": 2, "name": "Sellers", "item": "https://peptidechooser.com/sellers/"}]}',
                  '{"@type": "ListItem", "position": 2, "name": "Sellers", "item": "https://peptidechooser.com/sellers/"}, {"@type": "ListItem", "position": 3, "name": "%s", "item": "%s"}]}' % (P['crumb'], url))
    want = 'clinic' if P['t'] == 'c' else 'shop'
    items = [x for x in sorted(home, key=lambda x: x['n'].lower()) if x['t'] == want]
    il = {"@context": "https://schema.org", "@type": "ItemList", "name": P['h1'], "numberOfItems": len(items),
          "itemListElement": [{"@type": "ListItem", "position": i+1, "name": re.sub(r'<[^>]+>', '', re.search(r'class="name"[^>]*>(.*?)</a>', x['h']).group(1)).strip() if re.search(r'class="name"[^>]*>(.*?)</a>', x['h']) else x['n'], "url": f'{SITE}/sellers/{slug(x)}/'} for i, x in enumerate(items)]}
    s = re.sub(r'<script type="application/ld\+json">\{"@context": "https://schema.org", "@type": "ItemList".*?</script>', lambda m: '<script type="application/ld+json">' + json.dumps(il) + '</script>', s, 1, re.S)
    hero = (f'<h1>{P["h1"]} <span class="pp-h1s">{P["sub"]}</span></h1>' + SWITCH(P['t']))
    if P['t'] == 's':
        hero += ('<div class="sl-ruo" role="note"><p><b>Research use only.</b> These shops sell peptides for lab tests, not for people. '
                 'They are not FDA approved and we don\'t link to them.</p><a class="sl-ruo-btn" href="/sellers/online-clinics/">See legal online clinics</a></div>')
    # main's /sellers/ head since wave 1 (live): H1 "Where to buy peptides" and two ledes (release R1, owner Q3 A, 4 Dec 2026)
    s = re.sub(r'<h1>(?:Peptide sellers we track|Where to buy peptides)</h1>(?:\s*<p class="lede">.*?</p>)+', lambda m: hero, s, 1, re.S)
    st = re.search(r'<p class="letters-stamp"><span class="stamp">(.*?)</span></p>', s)
    if st:
        s = s.replace(st.group(0), '', 1)
        s = s.replace('</a></nav>', '</a><span class="sl-sw-date">' + st.group(1) + '</span></nav>', 1)
    os.makedirs(f'{R}/sellers/{key}', exist_ok=True)
    open(f'{R}/sellers/{key}/index.html', 'w').write(s)
for k, P in PAGES.items(): build(k, P)
# hub: add the two-way switch under the H1
hub = re.sub(r'<h1>(Peptide sellers we track|Where to buy peptides)</h1>', lambda m: m.group(0) + SWITCH(''), src, 1)
open(f'{R}/sellers/index.html', 'w').write(hub)
# internal links
n = 0
for f in glob.glob(f'{R}/**/*.html', recursive=True):
    t = open(f).read(); u = t.replace('href="/sellers/#clinics"', 'href="/sellers/online-clinics/"').replace('href="/sellers/?shops=1"', 'href="/sellers/research-peptide-companies/"')
    if u != t: open(f, 'w').write(u); n += 1
print('sellersplit ok', ncl, nsh, 'links fixed in', n)
