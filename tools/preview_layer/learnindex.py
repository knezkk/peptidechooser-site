# /learn/ hub (local preview): compact header, topic chips, "Start here" cards, colored topic groups of guide cards.
import sys, os, re, html as H
R = sys.argv[1]; here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, 'learnpage.py'), encoding='utf-8').read()
g = {}; exec(src[src.index('def tx'):src.index('done = 0')], {'re': re, 'H': H}, g)
TOPIC, TL, tx = g['TOPIC'], g['TL'], g['tx']
ORDER = ['basics', 'legal', 'weight', 'hair', 'skin', 'muscle', 'longevity', 'libido', 'buying']
LINE = {'basics': 'Start here: what peptides are, if they are safe and how they differ from steroids.',
        'legal': 'What the FDA allows, and what a label or a warning letter means.',
        'weight': 'Semaglutide and tirzepatide: brand, compounded and clinic prices.',
        'hair': 'What has evidence for hair loss, and what it costs.',
        'skin': 'Skin peptides in creams and serums, and what they were tested on.',
        'muscle': 'Muscle and injury peptides: the evidence and the FDA status.',
        'longevity': 'Epitalon, MOTS-c and NAD+: status and studies in people.',
        'libido': 'The approved medicine and the shop versions.',
        'buying': 'Clinics, pharmacies and shops: how to check one, and our numbers.'}
START = ['what-are-peptides', 'are-peptides-safe', 'are-peptides-legal-in-the-us', 'is-bpc-157-legal']
f = f'{R}/learn/index.html'; s = open(f, encoding='utf-8').read()
items = {}
for sl, title, desc in re.findall(r'<li><h3><a href="/learn/([^/]+)/">(.*?)</a></h3><p>(.*?)</p>', s, re.S):
    p = f'{R}/learn/{sl}/index.html'
    if not os.path.isfile(p): continue
    ps = open(p, encoding='utf-8').read()
    if 'http-equiv="refresh"' in ps or sl not in TOPIC: continue
    mins = (re.search(r'(\d+) min read', ps) or [None, ''])[1] or str(max(2, round(len(tx((re.search(r'<main.*?</main>', ps, re.S) or [''])[0]).split()) / 220)))
    chk = (re.search(r'Checked ([A-Z][a-z]{2} \d{1,2}, \d{4})', ps) or [None, ''])[1]
    items[sl] = dict(t=tx(title), d=tx(desc), m=mins, c=chk, k=TOPIC[sl])
# a guide main builds that the approved copy's hub does not list (queue X15, 8 Dec 2026): its card from guides.py, as main's hub
# shows it (title and line), so the guide is linked from /learn/ and lands in sitemap-guide.xml
sys.path.insert(0, os.environ.get('PL_REPO') or os.path.dirname(os.path.dirname(here))); import guides as _G
for _g in _G.GUIDES:
    sl = _g['slug']; p = f'{R}/learn/{sl}/index.html'
    if sl in items or sl not in TOPIC or not os.path.isfile(p): continue
    ps = open(p, encoding='utf-8').read()
    if 'http-equiv="refresh"' in ps: continue
    items[sl] = dict(t=_g['title'], d=_g['line'], m=(re.search(r'(\d+) min read', ps) or [None, '2'])[1],
                     c=(re.search(r'Checked ([A-Z][a-z]{2} \d{1,2}, \d{4})', ps) or [None, ''])[1], k=TOPIC[sl])
def card(sl, big=False):
    i = items[sl]; k = i['k']
    meta = ' · '.join(x for x in [f"{i['m']} min read" if i['m'] else '', f"checked {i['c']}" if i['c'] else ''] if x)
    chip = f'<span class="lx-chip">{TL[k]}</span>' if big else ''
    return (f'<li><a class="lx-card lg-t-{k}" href="/learn/{sl}/">{chip}<span class="lx-t">{H.escape(i["t"])}</span>'
            f'<span class="lx-d">{H.escape(i["d"])}</span><span class="lx-m">{meta}<span class="lx-go" aria-hidden="true">→</span></span></a></li>')
for sl in ('are-peptides-legal-in-the-us',):
    if sl in items: items[sl]['k'] = 'basics'
FIRST = ['what-are-peptides', 'are-peptides-safe', 'are-peptides-legal-in-the-us']
groups = {k: sorted([sl for sl in items if items[sl]['k'] == k], key=lambda x: (FIRST.index(x) if x in FIRST else 9)) for k in ORDER}
chips = '<li><a class="lx-all" href="/learn/">All topics <span>%d</span></a></li>' % len(items) + ''.join(f'<li><a class="lg-t-{k}" href="#t-{k}">{TL[k]} <span>{len(groups[k])}</span></a></li>' for k in ORDER if groups[k])
start = ''.join(card(sl, True) for sl in START if sl in items)
GOAL = {'basics': ('/peptides/', 'All peptides A to Z'), 'legal': ('/fda-approved/', 'FDA-approved peptides'), 'weight': ('/weight-loss/', 'Compare weight loss options'), 'hair': ('/hair/', 'Compare hair loss options'), 'skin': ('/skin/', 'Compare skin options'), 'muscle': ('/recovery/', 'Compare recovery options'), 'longevity': ('/longevity/', 'Compare longevity options'), 'libido': ('/libido/', 'Compare libido options'), 'buying': ('/sellers/', 'All sellers we check')}
ALIAS = {'basics': '', 'legal': 'legal', 'weight': 'glp1', 'hair': 'hair', 'buying': 'buying', 'muscle': 'body'}  # old hub anchors keep working
secs = ''.join(f'<section class="lx-group lg-t-{k}" id="t-{k}" aria-labelledby="t-{k}-h">' + (f'<span class="lx-alias" id="{ALIAS[k]}"></span>' if ALIAS.get(k) else '') + f'<div class="lx-gh"><h2 id="t-{k}-h"><span class="lx-dot" aria-hidden="true"></span>{TL[k]}</h2><p>{LINE[k]}</p><a class="lx-goal" href="{GOAL[k][0]}">{GOAL[k][1]} <span aria-hidden="true">→</span></a></div>'
               f'<ul class="lx-grid">{"".join(card(sl) for sl in groups[k])}</ul></section>' for k in ORDER if groups[k])
n = len(items)
new = (f'<section class="page learn lx"><div class="wrap">'
       f'<header class="lx-head"><h1>Peptide guides in plain words</h1>'
       f'<p class="lx-lede">{n} short guides to the questions people ask about peptides in the US. Each one links to its sources. No doses.</p>'
       f'<p class="lx-meta">By the <a href="/about/">Peptide Chooser editorial team</a></p></header>'
       f'<nav class="lx-topics" aria-label="Topics"><ul>{chips}</ul></nav>'
              f'{secs}</div></section>'
       '<script id="lx-filter">(function(){var A={hair:"t-hair",glp1:"t-weight",legal:"t-legal",buying:"t-buying",body:"t-muscle"};'
       'function f(){var h=location.hash.slice(1);h=A[h]||h;var g=document.querySelectorAll(".lx-group"),on=h&&document.getElementById(h)&&/^t-/.test(h);'
       'g.forEach(function(x){x.hidden=on&&x.id!==h;});document.querySelectorAll(".lx-topics a").forEach(function(a){var t=a.getAttribute("href").split("#")[1]||"";a.classList.toggle("is-on",on?t===h:!t);a.setAttribute("aria-current",(on?t===h:!t)?"true":"false");});'
       'if(on){document.querySelector(".lx-topics").scrollIntoView({block:"start"});var c=document.querySelector(".lx-topics a.is-on"),u=document.querySelector(".lx-topics ul");if(c&&u)u.scrollLeft=c.offsetLeft-16;}}'
       'document.addEventListener("click",function(e){var a=e.target.closest&&e.target.closest(".lx-all");if(a){e.preventDefault();history.pushState(null,"","/learn/");f();}});'
       'window.addEventListener("hashchange",f);window.addEventListener("popstate",f);f();})();</script>')
s2 = re.sub(r'<section class="page learn">.*?</section>\s*(</main>)', lambda m: new + ' ' + m.group(1), s, count=1, flags=re.S)
if '/assets/preview.css' not in s2: s2 = s2.replace('</head>', '<link rel="stylesheet" href="/assets/preview.css?v=c1">\n</head>', 1)
open(f, 'w', encoding='utf-8').write(s2)
print('learn hub:', n, 'guides in', sum(1 for k in ORDER if groups[k]), 'topics', 'OK' if s2 != s else 'NOT CHANGED')

# guide sitemap: only live guides, lastmod = the day the visible text last changed
sm = f'{R}/sitemap-guide.xml'
if os.path.isfile(sm):
    x = open(sm, encoding='utf-8').read()
    urls = re.findall(r'<url>.*?</url>', x, re.S)
    keep = []; seen = set()
    for u in urls:
        loc = re.search(r'<loc>https://peptidechooser.com(/[^<]*)</loc>', u).group(1)
        p = f'{R}{loc}index.html'
        if not os.path.isfile(p) or 'http-equiv="refresh"' in open(p, encoding='utf-8').read(): continue
        sl = loc.strip('/').split('/')[-1]
        if sl in items: u = re.sub(r'<lastmod>[^<]*</lastmod>', '<lastmod>2026-12-02</lastmod>', u)
        keep.append(u); seen.add(loc)
    for sl in items:
        if f'/learn/{sl}/' not in seen: keep.append(f'<url><loc>https://peptidechooser.com/learn/{sl}/</loc><lastmod>2026-12-02</lastmod></url>')
    open(sm, 'w', encoding='utf-8').write(x[:x.index('<url>')] + ''.join(keep) + '</urlset>')
    print('sitemap-guide:', len(keep), 'guides')
