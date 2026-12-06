# Compare clinics: /compare/clinics/ hub, the clinic pair pages (same layout as the peptide pairs) and /compare/clinics/vs/ for any two clinics.
# One renderer (cmpcl.js) runs in Node for the pair pages and in the browser for "compare any two". Data: _clinicdata.json from sellerpage.py.
import sys, os, re, json, glob, subprocess, html as H
R = sys.argv[1]; SITE = 'https://peptidechooser.com'
PV = os.path.dirname(os.path.abspath(__file__)); E = H.escape
CD = json.load(open(f'{PV}/_clinicdata.json'))
for x in json.load(open(f'{R}/sellers/home.json')):
    sl = (re.search(r'href="/sellers/([^/]+)/"', x['h']) or [None, ''])[1]
    m = re.search(r'incl\. \$([\d,.]+) care', x['h'])
    if sl in CD and m and not CD[sl]['care']: CD[sl]['care'] = '$' + m.group(1) + '/mo'
PEPS = {x['slug']: x['name'] for x in json.load(open(f'{PV}/_peps.json'))['items']}
GOALS = {"hair": "Hair loss", "skin": "Skin", "weight-loss": "Weight loss", "muscle": "Muscle growth", "recovery": "Healing and joints", "libido": "Sex drive",
         "longevity": "Longevity", "growth-hormone": "Growth hormone", "sleep": "Sleep", "energy": "Energy", "testosterone": "Testosterone"}
src = open(f'{PV}/sellerpage.py', encoding='utf-8').read()
ICON = eval(re.search(r'^ICON = (\{.*?\})\n', src, re.S | re.M).group(1))
def tx(h): return re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', ' ', h or ''))).strip()
def nm(x): return re.sub(r'\s*\(.*?\)', '', x['n'])
# ---- pairs: the clinic pairs already on the site + the ones people search for (Manufactura, Dec 2, 2026)
SEARCHED = [('keeps', 'happy-head', 93), ('alloy', 'winona', 33), ('mochi-health', 'embody', 13), ('hone-health', 'maximus', 7)]
PAIRS = []
for d in sorted(glob.glob(f'{R}/compare/*-vs-*/')):
    sl = d.rstrip('/').split('/')[-1]
    for i in [m.start() for m in re.finditer('-vs-', sl)]:
        a, b = sl[:i], sl[i + 4:]
        AL = {'enhance-md': 'everprime'}; a, b = AL.get(a, a), AL.get(b, b)
        if a in CD and b in CD: PAIRS.append((sl, a, b, 0)); break
have = {p[0] for p in PAIRS}
for a, b, v in SEARCHED:
    sl = f'{a}-vs-{b}'
    if sl not in have: PAIRS.append((sl, a, b, v))
    else: PAIRS = [(s, x, y, v if s == sl else w) for s, x, y, w in PAIRS]
# pairs nobody searches for (the alphabetical Alan Meds vs … / Alloy vs … set) are retired: a redirect to the compare tool with both clinics picked.
# Local preview: a noindex refresh page. Live: the 301s in _redirects_clinic_pairs.txt (needs ODOBRENO SEO).
RETIRED = [p for p in PAIRS if not p[3]]
PAIRS = [p for p in PAIRS if p[3]]
red = []
for sl, a, b, _ in RETIRED:
    to = f'/compare/clinics/vs/?a={a}&b={b}'
    os.makedirs(f'{R}/compare/{sl}', exist_ok=True)
    open(f'{R}/compare/{sl}/index.html', 'w', encoding='utf-8').write(
        f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Moved</title><meta name="robots" content="noindex"><link rel="canonical" href="{SITE}/compare/clinics/">'
        f'<meta http-equiv="refresh" content="0; url={to}"></head><body><p>This comparison moved: <a href="{to}">{E(CD[a]["n"])} vs {E(CD[b]["n"])}</a></p></body></html>')
    red.append(f'/compare/{sl}/ {to} 301')
open(f'{PV}/_redirects_clinic_pairs.txt', 'w').write('\n'.join(red) + '\n')
print('retired clinic pairs:', len(RETIRED))
smf = f'{R}/sitemap-compare.xml'
if os.path.exists(smf):
    sm = open(smf, encoding='utf-8').read()
    for sl, a, b, _ in RETIRED: sm = re.sub(r'<url>(?:(?!</url>).)*?/compare/' + re.escape(sl) + r'/</loc>.*?</url>', '', sm, flags=re.S)
    add = ['/compare/clinics/'] + [f'/compare/{p[0]}/' for p in PAIRS]
    sm = sm.replace('</urlset>', ''.join(f'<url><loc>{SITE}{u}</loc></url>' for u in add if f'{SITE}{u}<' not in sm) + '</urlset>')
    open(smf, 'w', encoding='utf-8').write(sm)
PAIRMAP = {}
for sl, a, b, v in PAIRS: PAIRMAP[f'{a}|{b}'] = PAIRMAP[f'{b}|{a}'] = f'/compare/{sl}/'
# X5 (6 Dec 2026): the badges carry the same 3D icons as the seller page (iconswap.py SP_B), also where the browser draws
# them ("compare any two"); the line drawings in ICON were left on the pages the browser rebuilds
ICON3D = {'ok': 'shield-check', 'info': 'shield', 'warn': 'warning', 'letter': 'fda-letters', 'ruo': 'not-for-people'}
assert set(ICON3D) == set(ICON), 'clinicpages: a badge without a 3D icon: ' + str(set(ICON) ^ set(ICON3D))
ICON = {k: f'<img class="gi gi-b" src="/assets/gen/icon-{v}.webp?v=g6" alt="" width="18" height="18" loading="lazy" decoding="async">' for k, v in ICON3D.items()}
DATA = dict(items=CD, pairs=PAIRMAP, icons=ICON, goals=GOALS, subs=PEPS)
json.dump(DATA, open('/tmp/_cl_data.json', 'w'))
# ---- render every pair in Node with the same code the browser runs
js = ("const D=require('/tmp/_cl_data.json'),P=require(%s),out={};for(const [s,a,b] of %s){out[s]=P.render(a,b,D);}"
      "require('fs').writeFileSync('/tmp/_cl_out.json',JSON.stringify(out));") % (json.dumps(f'{PV}/cmpcl.js'), json.dumps([[s, a, b] for s, a, b, _ in PAIRS]))
subprocess.run(['node', '-e', js], check=True)
OUT = json.load(open('/tmp/_cl_out.json'))
CHEV = '<span class="fq-ic" aria-hidden="true"><svg width="14" height="14" viewBox="0 0 14 14"><path d="M3 5l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span>'
def head(s, path, title, desc, crumbs, noindex=False, canon=None):
    s = re.sub(r'<title>.*?</title>', f'<title>{E(title)}</title>', s, count=1, flags=re.S)
    for pat, val in ((r'(<meta name="description" content=")[^"]*', desc), (r'(og:title" content=")[^"]*', title), (r'(og:description" content=")[^"]*', desc),
                     (r'(<link rel="canonical" href=")[^"]*', SITE + (canon or path)), (r'(og:url" content=")[^"]*', SITE + path)):
        s = re.sub(pat, lambda m: m.group(1) + E(val), s, count=1)
    s = re.sub(r'<meta name="robots"[^>]*>\n?', '', s)
    if noindex: s = s.replace('</head>', '<meta name="robots" content="noindex, follow">\n</head>', 1)
    s = re.sub(r'<script type="application/ld\+json">\{"@context": ?"https://schema.org", ?"@type": ?"(BreadcrumbList|ItemList|FAQPage)".*?</script>\n?', '', s, flags=re.S)
    bl = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + h} for i, (n, h) in enumerate(crumbs)]}
    s = s.replace('</head>', '<script type="application/ld+json">' + json.dumps(bl) + '</script>\n</head>', 1)
    nav = '<nav class="crumbs wrap cv-crumbs" aria-label="Breadcrumb">' + '<span aria-hidden="true">/</span>'.join(f'<a href="{h}">{E(n)}</a>' for n, h in crumbs[:-1]) + f'<span aria-hidden="true">/</span><span aria-current="page">{E(crumbs[-1][0])}</span></nav>'
    if re.search(r'<nav class="crumbs wrap[^"]*" aria-label="Breadcrumb">', s): s = re.sub(r'<nav class="crumbs wrap[^"]*" aria-label="Breadcrumb">.*?</nav>', lambda m: nav, s, count=1, flags=re.S)
    else: s = s.replace('<main id="main">', nav + '<main id="main">', 1)
    return s
def faq_ld(QS): return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": tx(a)}} for q, a in QS]}) + '</script>'
def money(v): return f'${v:,.2f}' if v and v % 1 else f'${v:,.0f}'
TEMPLATE = open(f'{R}/compare/peptides/index.html', encoding='utf-8').read()
# ---- pair pages
done = 0
for sl, a, b, vol in PAIRS:
    A, B = CD[a], CD[b]; na, nb = nm(A), nm(B); url = f'/compare/{sl}/'
    f = f'{R}{url}index.html'
    old = open(f, encoding='utf-8').read() if os.path.exists(f) else ''
    lede = tx(re.search(r'<p class="lede">(.*?)</p>', old, re.S).group(1)) if old and re.search(r'<p class="lede">(.*?)</p>', old, re.S) else ''
    base = TEMPLATE
    title = f'{na} vs {nb}: Price, Care Fee and Safety Checks (2026)'
    lo = lambda x: money(x['lo']) + ' a month' if x['lo'] else 'no price shown'
    desc = f'{na} vs {nb}: our verdict ({A["v"][1]} vs {B["v"][1]}), lowest plans ({lo(A)} vs {lo(B)}), care fees, FDA letters and what each treats.'
    crumbs = [("Home", "/"), ("Compare", "/compare/"), ("Compare clinics", "/compare/clinics/"), (f'{na} vs {nb}', url)]
    s = head(base, url, title, desc, crumbs)
    # FAQ from facts
    def ver(x): return f'{nm(x)}: {x["v"][1].lower()}, {x["s"]} of {x["max"]} checks' + (f', FDA warning letter (newest {x["lastlet"]})' if x['nlet'] else '')
    QS = [(f'Is {na} or {nb} safer?', f'{ver(A)}. {ver(B)}. Checks are facts we hold about each clinic, not a medical opinion.'),
          (f'Which is cheaper, {na} or {nb}?', f'{na}: {lo(A)}. {nb}: {lo(B)}. Lowest plans, care fee included when shown, checked {A["checked"] or B["checked"]}.'),
          (f'Do {na} and {nb} charge a care fee?', f'{na}: ' + (f'{A["care"]}, included in the plan price.' if A['care'] else 'not shown on its price page.') + f' {nb}: ' + (f'{B["care"]}, included in the plan price.' if B['care'] else 'not shown on its price page.')),
          (f'Has the FDA sent {na} or {nb} a warning letter?', ' '.join(f'{nm(x)}: ' + (f'yes, newest {x["lastlet"]}.' if x['nlet'] else 'no letter we track.') for x in (A, B))),
          (f'Do {na} and {nb} ship to every state?', ' '.join(f'{nm(x)}: ' + (f'not to {x["notin"]}.' if x['nn'] else 'all 50 states, as its site shows.') for x in (A, B)))]
    faq = ('<section class="section pv-faq2 lg-faq cv-faq" id="faq"><div class="wrap"><div class="fq-main seller-sec faq"><h2>Questions about ' + E(na) + ' and ' + E(nb) + '</h2><div class="faq-list">'
           + ''.join(f'<details class="faq-item"><summary><h3>{E(q)}</h3>{CHEV}</summary><div class="fq-a"><p>{E(x)}</p></div></details>' for q, x in QS) + '</div></div></div></section>')
    rel = [p for p in PAIRS if p[0] != sl and (a in p[1:3] or b in p[1:3])][:6]
    relh = ''.join(f'<li><a href="/compare/{p[0]}/">{E(nm(CD[p[1]]))} vs {E(nm(CD[p[2]]))}</a></li>' for p in rel)
    main = (f'<section class="section cv-hero cvx"><div class="wrap"><h1>{E(na)} vs {E(nb)}</h1>'
            + (f'<p class="cv-short">{E(lede)}</p>' if lede else '') + OUT[sl] + '</div></section>' + faq
            + '<section class="section cv-src"><div class="wrap">' + (f'<section class="related" aria-labelledby="related-h"><h2 id="related-h" class="h-sources">More clinic comparisons</h2><ul>{relh}</ul></section>' if relh else '')
            + f'<p class="cv-all"><a href="/compare/clinics/">All clinic comparisons</a> · <a href="/compare/clinics/vs/?a={a}">Compare {E(na)} with another clinic</a></p></div></section>'
            + '<span id="new-tab" hidden>Opens in a new tab</span>')
    s = re.sub(r'(<main id="main">).*?(</main>)', lambda m: m.group(1) + main + m.group(2), s, count=1, flags=re.S)
    s = s.replace('</head>', faq_ld(QS) + '\n</head>', 1)
    os.makedirs(os.path.dirname(f), exist_ok=True); open(f, 'w', encoding='utf-8').write(s); done += 1
print('clinic pair pages:', done)
# ---- picker (shared by the hub and the vs page)
opts = ''.join(f'<option value="{k}">{E(nm(x))}</option>' for k, x in sorted(CD.items(), key=lambda kv: nm(kv[1]).lower()))
def picker(fid, a=''):
    return (f'<form class="cp2-pick-f cvx-f" id="{fid}" aria-label="Compare two clinics">'
            f'<label class="pv-sr" for="{fid}-a">First clinic</label><select id="cvx-a" class="input" required><option value="">First clinic</option>{opts}</select>'
            '<button type="button" class="cvx-swap" id="cvx-swap" aria-label="Swap the two clinics"><svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M7 7h12l-3-3M17 17H5l3 3" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>'
            f'<label class="pv-sr" for="{fid}-b">Second clinic</label><select id="cvx-b" class="input" required><option value="">Second clinic</option>{opts}</select>'
            '<button class="btn btn-ink" type="submit">Compare</button></form>')
# ---- /compare/clinics/vs/
P = '/compare/clinics/vs/'
s = head(TEMPLATE, P, 'Compare Two Online Clinics Side by Side | Peptide Chooser', 'Pick any two online clinics and see our verdict, checks, lowest plans, care fees, FDA letters and what each treats, side by side.',
         [("Home", "/"), ("Compare", "/compare/"), ("Compare clinics", "/compare/clinics/"), ("Compare two", P)], noindex=True, canon='/compare/clinics/')
main = (f'<section class="section cv-hero cvx"><div class="wrap"><h1 id="cvx-h1">Compare two clinics</h1>{picker("cvx-f")}'
        '<div id="cvx-root" aria-live="polite"><p class="cvx-empty">Pick two clinics above to see them side by side.</p></div></div></section><span id="new-tab" hidden>Opens in a new tab</span>'
        f'<script>window.PCLD={json.dumps(DATA, separators=(",", ":"))};</script><script>{open(f"{PV}/cmpcl.js", encoding="utf-8").read()}</script>')
s = re.sub(r'(<main id="main">).*?(</main>)', lambda m: m.group(1) + main + m.group(2), s, count=1, flags=re.S)
os.makedirs(f'{R}{P}', exist_ok=True); open(f'{R}{P}index.html', 'w', encoding='utf-8').write(s)
# ---- /compare/clinics/ hub: by goal, the best-rated clinics and ready-made matchups
RANK = {'ok': 4, 'info': 3, 'warn': 2, 'letter': 1}
def score(x): return (RANK[x['v'][0]], x['s'], -(x['lo'] or 9999))
HG = [('weight-loss', 'Weight loss', '/weight-loss/'), ('hair', 'Hair loss', '/hair/'), ('testosterone', 'Testosterone and TRT', '/testosterone/'),
      ('libido', 'Sex drive', '/libido/'), ('growth-hormone', 'Growth hormone and muscle', '/growth-hormone/'), ('longevity', 'Longevity and energy', '/longevity/')]
GIC = {'weight-loss': '<path d="M5 20h14l-1.5-11h-11z"/><path d="M9 9a3 3 0 016 0"/>', 'hair': '<path d="M5 13c0-5 3-9 7-9s7 4 7 9"/><path d="M8 13c1-3 2-5 4-6M12 13c.5-3 1.5-5 3-6M5 13v6M19 13v6"/>',
       'testosterone': '<circle cx="10" cy="14" r="5"/><path d="M14 10l6-6M15 4h5v5"/>', 'libido': '<path d="M12 20s-7-4.5-7-10a4 4 0 017-2.5A4 4 0 0119 10c0 5.5-7 10-7 10z"/>',
       'growth-hormone': '<path d="M4 20V10M9 20V4M14 20v-7M19 20V8"/>', 'longevity': '<path d="M12 3v3M12 18v3M3 12h3M18 12h3"/><circle cx="12" cy="12" r="5"/>'}
def cktip(x):
    S = {'No FDA letter': 'no FDA warning letter', 'Found in a state registry': 'company in a state registry', 'Legal pages': 'terms, privacy and refund pages', 'Fresh prices': 'prices checked recently'}
    h = [S.get(k, k) for k, ok in x['checks'] if ok]; m = [S.get(k, k) for k, ok in x['checks'] if not ok]
    return ' '.join(t for t in [('Has: ' + ', '.join(h) + '.') if h else '', ('Missing: ' + ', '.join(m) + '.') if m else ''] if t)
secs = ''; items = []
for g, title, gh in HG:
    cl = sorted([x for x in CD.values() if g in x['g'] and x['lo']], key=score, reverse=True)
    if len(cl) < 2: continue
    top = cl[:4]
    mk = []
    for i in range(len(top)):
        for j in range(i + 1, len(top)):
            x, y = top[i], top[j]; h = PAIRMAP.get(f'{x["sl"]}|{y["sl"]}') or f'/compare/clinics/vs/?a={x["sl"]}&b={y["sl"]}'
            mk.append((x, y, h))
    srch = [(CD[p[1]], CD[p[2]], f'/compare/{p[0]}/') for p in PAIRS if p[3] and g in CD[p[1]]['g'] and g in CD[p[2]]['g']]
    mk = srch + [m for m in mk if (m[0]['sl'], m[1]['sl']) not in {(s_['sl'], t_['sl']) for s_, t_, _ in srch}]
    for x, y, h in mk[:4]:
        if h.startswith('/compare/') and '/vs/' not in h: items.append((f'{nm(x)} vs {nm(y)}', h))
    def mini(x): return (f'<span class="ccl-m"><span class="ccl-mn">{E(nm(x))}</span><span class="sp-badge sp-b-{x["v"][0]} sp-badge-s">{ICON[x["v"][0]]}{E(x["v"][1])}</span>'
                         f'<span class="ccl-mc tt" data-tt="{E(cktip(x), quote=True)}">{x["s"]} of {x["max"]} checks</span><span class="ccl-mp"><small>from</small> {money(x["lo"])}<small>/mo</small></span></span>')
    cards = ''.join(f'<li><a class="ccl-pair" href="{h}">{mini(x)}<span class="cv-x ccl-x" aria-hidden="true">vs</span>{mini(y)}</a></li>' for x, y, h in mk[:4])
    best = ''.join(f'<li><a href="/sellers/{x["sl"]}/">{E(nm(x))}</a><span class="sp-badge sp-b-{x["v"][0]} sp-badge-s">{ICON[x["v"][0]]}{E(x["v"][1])}</span><span class="ccl-mp">from {money(x["lo"])}/mo</span></li>' for x in cl[:5])
    secs += (f'<section class="ccl-g ccl-g-{g}" aria-labelledby="g-{g}"><div class="cp2-gh"><span class="ccl-gi" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">{GIC.get(g, "")}</svg></span><h2 id="g-{g}">{E(title)}</h2><span class="cp2-n">{len(cl)} clinics</span>'
             f'<a class="cp2-gl" href="{gh}">All {E(title.lower().split(" and ")[0])} options <span aria-hidden="true">→</span></a></div>'
             f'<ul class="ccl-pairs">{cards}</ul></section>')
P = '/compare/clinics/'
QS = [('How do you compare online clinics?', 'For each clinic we run the same checks: no FDA warning letter, a company in a state business registry, terms, privacy and refund pages, and fresh prices. We add the lowest plan, the care fee, the plans it sells and the states it ships to.'),
      ('Which online clinics pass every check?', ', '.join(nm(x) for x in CD.values() if x['v'][0] == 'ok') + '. See each review for what that means.'),
      ('Is a cheaper clinic worse?', 'Not by itself. Check whether the plan is brand-name, generic or compounded, whether a care fee is included, and whether the FDA has written to the clinic.')]
s = head(TEMPLATE, P, 'Compare Online Clinics Side by Side: Prices, Care Fees and Checks (2026)',
         f'Compare {len(CD)} online clinics for weight loss, hair loss, testosterone and more: our verdict, lowest plans, care fees, FDA letters and the states they ship to.',
         [("Home", "/"), ("Compare", "/compare/"), ("Compare clinics", P)])
main = (f'<section class="section cv-hero cvx ccl-hub"><div class="wrap"><h1>Compare online clinics</h1><p class="ccl-lede">Pick two clinics, or start from your goal.</p>{picker("cvx-f")}'
        f'<div class="ccl-groups">{secs}</div></div></section>'
        + '<section class="section pv-faq2 lg-faq" id="faq"><div class="wrap"><div class="fq-main seller-sec faq"><h2>Questions about comparing clinics</h2><div class="faq-list">'
        + ''.join(f'<details class="faq-item"><summary><h3>{E(q)}</h3>{CHEV}</summary><div class="fq-a"><p>{E(x)}</p></div></details>' for q, x in QS) + '</div></div></div></section>'
        + '<script>(function(){var f=document.getElementById("cvx-f"),P=' + json.dumps(PAIRMAP) + ';f.addEventListener("submit",function(e){e.preventDefault();var a=f.querySelector("#cvx-a").value,b=f.querySelector("#cvx-b").value;if(!a||!b||a===b)return;location.href=P[a+"|"+b]||("/compare/clinics/vs/?a="+a+"&b="+b);});'
        + 'document.getElementById("cvx-swap").addEventListener("click",function(){var x=f.querySelector("#cvx-a"),y=f.querySelector("#cvx-b"),t=x.value;x.value=y.value;y.value=t;});})();</script>')
s = re.sub(r'(<main id="main">).*?(</main>)', lambda m: m.group(1) + main + m.group(2), s, count=1, flags=re.S)
il = {"@context": "https://schema.org", "@type": "ItemList", "name": "Clinic comparisons", "numberOfItems": len(items), "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": t, "url": SITE + h} for i, (t, h) in enumerate(items)]}
s = s.replace('</head>', '<script type="application/ld+json">' + json.dumps(il) + '</script>' + faq_ld(QS) + '\n</head>', 1)
os.makedirs(f'{R}{P}', exist_ok=True); open(f'{R}{P}index.html', 'w', encoding='utf-8').write(s)
# ---- point "Compare with another clinic" on the reviews to the new tool
n = 0
for sl in CD:
    f = f'{R}/sellers/{sl}/index.html'
    if not os.path.exists(f): continue
    t = open(f, encoding='utf-8').read(); t2 = re.sub(r'href="/compare/\?a=p\.' + re.escape(sl) + r'\.[^"]*"', f'href="/compare/clinics/vs/?a={sl}"', t)
    if t2 != t: open(f, 'w', encoding='utf-8').write(t2); n += 1
print('clinic hub + vs page; reviews relinked:', n, '; pairs:', len(PAIRS))
json.dump([p[0] for p in PAIRS], open(f'{PV}/_clpairslugs.json', 'w'))
