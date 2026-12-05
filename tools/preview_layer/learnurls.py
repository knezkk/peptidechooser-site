# Learn URL clean-up (local preview, owner Dec 2 2026; live needs ODOBRENO SEO).
# Renames and merges as 301s: the page moves (or is merged), the old address becomes a noindex stub that points to the new one,
# every internal link, canonical, structured data and sitemap entry switches, and _redirects_learn.txt lists the server 301s for the live host.
import sys, os, re, glob, shutil, json
R = sys.argv[1]; SITE = 'https://peptidechooser.com'
RENAME = {
 '/learn/best-peptides-for-muscle-growth/': '/learn/peptides-for-muscle-growth/',
 '/learn/bpc-157-prescription-online/': '/learn/peptide-clinics-online/',
 '/learn/how-to-check-a-peptide-seller/': '/learn/where-to-buy-peptides/',
 '/learn/semaglutide-vs-tirzepatide-price/': '/learn/tirzepatide-and-semaglutide-cost/',
}
MERGE = {
 '/learn/cheapest-bpc-157-per-mg/': '/peptides/bpc-157/',
 '/learn/compounded-vs-brand-glp-1/': '/learn/compounded-semaglutide-price/',
 '/learn/injectable-peptides-for-hair-growth/': '/learn/peptides-for-hair-loss-what-works/',
 '/learn/ozempic-vs-wegovy-price/': '/compare/ozempic-vs-wegovy/',
 '/compare/finasteride-vs-minoxidil/': '/learn/finasteride-vs-minoxidil/',
}
# new address, new title (local; live title changes need ODOBRENO SEO)
TITLE = {
 '/learn/peptides-for-muscle-growth/': ('Best peptides for muscle growth: what the evidence shows', 'Peptides for muscle growth: what the evidence shows',
     'Best peptides for muscle growth: what the evidence in people shows.', 'Peptides for muscle growth: what the evidence in people shows.'),
 '/learn/peptide-clinics-online/': ('BPC-157 prescription online: clinics and prices (2026)', 'Peptide clinics online: BPC-157 plans, prices and rules',
     'BPC-157 on prescription online: the clinics, their prices and the rules.', 'Peptide clinics online: BPC-157 plans, their prices and the rules.'),
 '/learn/where-to-buy-peptides/': ('How to check a peptide seller yourself in ten minutes', 'Where to buy peptides: check the seller first',
     'How to check a peptide seller yourself, in ten minutes.', 'Where to buy peptides: how to check a seller in ten minutes.'),
 '/learn/tirzepatide-and-semaglutide-cost/': ('Semaglutide vs tirzepatide: price at online clinics', 'Tirzepatide and semaglutide cost at online clinics',
     'Semaglutide vs tirzepatide: what online clinics charge for each.', 'Tirzepatide and semaglutide: what online clinics charge for each.'),
}
# Release R1 (owner Q4 A, 4 Dec 2026): the 8 live /learn/ addresses stay; a slug never changes once live (site rule 3.2).
# A renamed guide keeps its old address with the new wording; a merged guide stays a page of its own. Only merges of
# addresses that are not live guides remain.
LIVE = {'/learn/best-peptides-for-muscle-growth/', '/learn/bpc-157-prescription-online/', '/learn/how-to-check-a-peptide-seller/',
        '/learn/semaglutide-vs-tirzepatide-price/', '/learn/cheapest-bpc-157-per-mg/', '/learn/compounded-vs-brand-glp-1/',
        '/learn/injectable-peptides-for-hair-growth/', '/learn/ozempic-vs-wegovy-price/'}
IN_PLACE = {old: TITLE[new] for old, new in RENAME.items() if old in LIVE}
RENAME = {o: n for o, n in RENAME.items() if o not in LIVE}
MERGE = {o: n for o, n in MERGE.items() if o not in LIVE}
TITLE = {o: t for o, t in IN_PLACE.items()}  # link texts below follow the new wording on the old address
for old, (ot, nt, oh, nh) in IN_PLACE.items():
    s_ = open(os.path.join(R, old.strip('/'), 'index.html'), encoding='utf-8').read()
    if oh not in s_ and ot not in s_:
        sys.exit('learnurls: neither the old title nor the old heading on ' + old)
    open(os.path.join(R, old.strip('/'), 'index.html'), 'w', encoding='utf-8').write(s_.replace(oh, nh).replace(ot, nt))
# stubs that already exist keep pointing straight at the final address (no chains)
OLD_STUBS = {'/learn/fda-warning-letters-peptides-2026/': '/learn/fda-warning-letters-peptides/',
             '/learn/best-peptides-for-hair-growth/': '/learn/peptides-for-hair-loss-what-works/',
             '/learn/how-we-check-sellers/': '/how-we-rate/'}
def stub(to): return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Moved</title><meta name="robots" content="noindex"><link rel="canonical" href="{SITE}{to}">'
                      f'<meta http-equiv="refresh" content="0; url={to}"></head><body><p>This page moved: <a href="{to}">{SITE}{to}</a></p></body></html>')
P = lambda u: os.path.join(R, u.strip('/'), 'index.html')
ALL = {**RENAME, **MERGE}
# 1. move renamed pages, then stub every old address
for old, new in RENAME.items():
    os.makedirs(os.path.dirname(P(new)), exist_ok=True)
    s = open(P(old), encoding='utf-8').read()
    s = s.replace(SITE + old, SITE + new)          # canonical, og:url, BreadcrumbList, Article
    if new in TITLE:
        ot, nt, oh, nh = TITLE[new]
        s = s.replace(oh, nh).replace(ot, nt)
    open(P(new), 'w', encoding='utf-8').write(s)
for old, new in {**ALL, **OLD_STUBS}.items():
    open(P(old), 'w', encoding='utf-8').write(stub(new))
# 2. every link on the site goes straight to the final address
pat = re.compile(r'(href="|href=\'|"url":\s*"' + re.escape(SITE) + r'|<loc>' + re.escape(SITE) + r')(' + '|'.join(re.escape(o) for o in {**ALL, **OLD_STUBS}) + r')(#[^"\'<]*)?')
n = 0
for f in glob.glob(f'{R}/**/*.html', recursive=True):
    t = open(f, encoding='utf-8').read()
    if '<title>Moved</title>' in t[:300]: continue
    u = pat.sub(lambda m: m.group(1) + {**ALL, **OLD_STUBS}[m.group(2)] + (m.group(3) or ''), t)
    for new, (ot, nt, oh, nh) in TITLE.items():
        u = re.sub(r'(<a [^>]*href="' + re.escape(new) + r'"[^>]*>(?:<[^>]+>)*)' + re.escape(ot), lambda m: m.group(1) + nt, u)
    # a page never links to itself as a related item after a merge
    if u != t: open(f, 'w', encoding='utf-8').write(u); n += 1
# 3. sitemaps: drop moved/merged addresses, add renamed ones
for f in glob.glob(f'{R}/sitemap*.xml'):
    x = open(f, encoding='utf-8').read(); y = x
    for old, new in {**ALL, **OLD_STUBS}.items():
        if new in RENAME.values() and f.endswith('sitemap-guide.xml'):
            y = y.replace(f'<loc>{SITE}{old}</loc>', f'<loc>{SITE}{new}</loc>')
        else:
            y = re.sub(r'<url><loc>' + re.escape(SITE + old) + r'</loc>.*?</url>', '', y, flags=re.S)
    if y != x: open(f, 'w', encoding='utf-8').write(y)
# 4. server 301s for the live host
red = ''.join(f'{o} {n_} 301\n' for o, n_ in {**ALL, **OLD_STUBS}.items())
open(os.path.join(R, '_redirects_learn.txt'), 'w').write(red)
print('learn urls: renamed', len(RENAME), 'merged', len(MERGE), 'pages relinked', n)
# 5. /fda-warning-letters/ sits under Sellers in the menu, so its breadcrumb says so too (address unchanged)
f = os.path.join(R, 'fda-warning-letters', 'index.html')
if os.path.isfile(f):
    s = open(f, encoding='utf-8').read(); t = s
    s = s.replace('<a href="/">Home</a><span aria-hidden="true">/</span><span aria-current="page">FDA warning letters</span>',
                  '<a href="/">Home</a><span aria-hidden="true">/</span><a href="/sellers/">Sellers</a><span aria-hidden="true">/</span><span aria-current="page">FDA warning letters</span>', 1)
    s = s.replace('{"@type": "ListItem", "position": 2, "name": "FDA warning letters", "item": "https://peptidechooser.com/fda-warning-letters/"}',
                  '{"@type": "ListItem", "position": 2, "name": "Sellers", "item": "https://peptidechooser.com/sellers/"}, {"@type": "ListItem", "position": 3, "name": "FDA warning letters", "item": "https://peptidechooser.com/fda-warning-letters/"}', 1)
    open(f, 'w', encoding='utf-8').write(s)
    print('letters breadcrumb under Sellers:', s != t)
