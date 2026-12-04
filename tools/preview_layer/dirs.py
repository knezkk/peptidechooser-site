# Directory changes (local preview): what-are-peptides guide, FDA guide merge, /compare/peptides/ hub
import sys, os, re, json, glob, html as H
R = sys.argv[1]; SITE = 'https://peptidechooser.com'
PV = os.path.dirname(os.path.abspath(__file__))
def rd(p): return open(f'{R}/{p}').read()
def wr(p, s): os.makedirs(os.path.dirname(f'{R}/{p}'), exist_ok=True); open(f'{R}/{p}', 'w').write(s)
CHEV = '<span class="fq-ic" aria-hidden="true"><svg width="14" height="14" viewBox="0 0 14 14"><path d="M3 5l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span>'
def faq_html(title, qs):
    return ('<section class="section pv-faq2 lg-faq" id="faq"><div class="wrap"><div class="fq-main seller-sec faq"><h2>' + title + '</h2><div class="faq-list">'
            + ''.join(f'<details class="faq-item"><summary><h3>{q}</h3>{CHEV}</summary><div class="fq-a"><p>{a}</p></div></details>' for q, a in qs) + '</div></div></div></section>')
def faq_ld(qs):
    return json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub(r'<[^>]+>', '', a)}} for q, a in qs]})
def clone_head(s, path, title, desc, crumbs):
    url = SITE + path
    s = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', s, count=1, flags=re.S)
    s = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + H.escape(desc), s, count=1)
    s = re.sub(r'(og:title" content=")[^"]*', lambda m: m.group(1) + H.escape(title), s, count=1)
    s = re.sub(r'(og:description" content=")[^"]*', lambda m: m.group(1) + H.escape(desc), s, count=1)
    s = re.sub(r'(<link rel="canonical" href=")[^"]*', lambda m: m.group(1) + url, s, count=1)
    s = re.sub(r'(og:url" content=")[^"]*', lambda m: m.group(1) + url, s, count=1)
    bc = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + h} for i, (n, h) in enumerate(crumbs)]}
    s = re.sub(r'<script type="application/ld\+json">\{"@context": "https://schema.org", "@type": "BreadcrumbList".*?</script>', lambda m: '<script type="application/ld+json">' + json.dumps(bc) + '</script>', s, count=1, flags=re.S)
    nav = '<nav class="crumbs wrap" aria-label="Breadcrumb">' + '<span aria-hidden="true">/</span>'.join(f'<a href="{h}">{n}</a>' for n, h in crumbs[:-1]) + f'<span aria-hidden="true">/</span><span aria-current="page">{crumbs[-1][0]}</span></nav>'
    s = re.sub(r'<nav class="crumbs wrap" aria-label="Breadcrumb">.*?</nav>', lambda m: nav, s, count=1, flags=re.S)
    return s
def stub(to):
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Moved</title><meta name="robots" content="noindex"><link rel="canonical" href="{SITE}{to}">'
            f'<meta http-equiv="refresh" content="0; url={to}"></head><body><p>This page moved: <a href="{to}">{SITE}{to}</a></p></body></html>')
ref = lambda n: f' <a class="ref" href="#src-{n}" data-n="{n}">Source</a>'

# ---------- 1. /learn/what-are-peptides/ ----------
T = rd('learn/what-research-use-only-means/index.html')
P = '/learn/what-are-peptides/'
title = 'What Are Peptides? Types, Uses and Which Are FDA Approved (2026)'
desc = 'Peptides are short chains of amino acids that your body makes. See what they do, how peptide medicines differ from research peptides, and which are FDA approved.'
s = clone_head(T, P, title, desc, [("Home", "/"), ("Learn", "/learn/"), ("What are peptides?", P)])
body = f'''<article class="page guide"><div class="wrap prose">
<h1>What are peptides? What they are, what they do and which are legal.</h1>
<p class="small meta"><a href="/about/">Peptide Chooser editorial team</a>. Checked Dec 2, 2026.</p>
<section class="short-answer" aria-labelledby="short-h"><h2 id="short-h">Short answer</h2><p>Peptides are short chains of amino acids, the building blocks of proteins. Most have between 2 and 50 amino acids.{ref(1)} Your body makes thousands of them and uses them as signals between cells and organs.{ref(2)} Some peptides are approved medicines, such as insulin and semaglutide. Many sold online are labeled "research use only" and have not been tested in people.{ref(3)}</p></section>

<h2>How is a peptide different from a protein?</h2>
<p>Both are chains of amino acids. The difference is length. Peptides are short, from a few amino acids up to about 100, while proteins usually run from a few hundred to over a thousand.{ref(2)} The line between them is not exact, and scientists use the words loosely.</p>
<p>Two examples: oxytocin is a chain of 9 amino acids, and insulin is a chain of 51.</p>

<h2>What do peptides do in the body?</h2>
<p>Most peptides carry messages. A cell or gland releases one, and it tells other cells what to do. They help with digestion, trigger ovulation, control blood pressure and more. Insulin, the hormone that lets your body use sugar from your blood, is a peptide.{ref(4)}</p>
<p>Many peptide medicines copy a peptide your body already makes. Semaglutide and tirzepatide, for example, act like GLP-1, a gut hormone released after you eat. Our page on <a href="/weight-loss/">weight loss</a> compares them.</p>

<h2>What kinds of peptide products are there?</h2>
<p>Of the 52 peptides we track, 20 are FDA-approved medicines, 11 can be made by licensed pharmacies on a prescription, 17 are sold only "for research use", 2 are still in clinical trials and 2 are cosmetic ingredients.{ref(7)}</p>
<ul>
<li><b>FDA-approved medicines.</b> Tested in clinical trials and approved for a use, such as semaglutide for weight loss or bremelanotide for low sex drive. You need a prescription. See the <a href="/fda-approved/">list of FDA-approved peptides</a>.</li>
<li><b>Pharmacy-made (compounded).</b> A licensed pharmacy mixes the peptide for one patient on a doctor's prescription. Not FDA approved, but made under pharmacy rules. See <a href="/prescription/">compounded peptides</a>.</li>
<li><b>Research use only.</b> Vials sold by online shops "for lab use, not for people". No approval, no prescription and no dose on the label. See <a href="/learn/what-research-use-only-means/">what research use only means</a>.</li>
<li><b>Cosmetic peptides.</b> Ingredients in creams and serums, such as copper peptide (GHK-Cu). Cosmetics do not need FDA approval before they are sold.</li>
</ul>

<h2>Why are most peptide medicines injections?</h2>
<p>Your stomach acid and digestive enzymes break peptides down into single amino acids before they can work.{ref(5)} That is why most peptide medicines are given as a shot under the skin. A few come as pills or nasal sprays, made so that enough of the peptide gets through. Our page on <a href="/injections/">peptide injections</a> shows which injections are approved.</p>

<h2>Are peptides safe?</h2>
<p>It depends on the product. Approved peptide medicines have been through trials in people, and their label lists the known side effects.{ref(4)} Many peptides sold online have been studied only in labs or animals, not fully in people.{ref(6)} With a research vial you also cannot be sure what is inside. Our guide <a href="/learn/are-peptides-safe/">Are peptides safe?</a> goes through each kind.</p>

<h2>Are peptides steroids?</h2>
<p>No. Peptides are chains of amino acids. Steroids, such as testosterone and cortisol, have a ring-shaped structure. Being "not a steroid" does not make a product safe or proven to work.{ref(1)} See <a href="/learn/peptides-vs-steroids/">peptides vs steroids</a>.</p>

<h2>What about collagen peptides and supplements?</h2>
<p>Collagen peptides sold as powders are dietary supplements, not medicines. The FDA does not approve supplements before they are sold; the company is responsible for the label and for safety.{ref(1)}</p>

<h2>How do I get a peptide legally?</h2>
<p>For an approved or pharmacy-made peptide you need a prescription. A doctor can write one at a clinic or through an online clinic, and a licensed pharmacy fills it. Our <a href="/learn/are-peptides-legal-in-the-us/">legal status guide</a> shows where each peptide stands. None of this is medical or legal advice.</p>
<h2>What to do next</h2>
<div class="btn-row"><a class="btn btn-ink" href="/sellers/online-clinics/">See online clinics</a><a class="btn btn-line" href="/peptides/">List of peptides</a></div>

<section class="related" aria-labelledby="related-h"><h2 id="related-h" class="h-sources">Related guides</h2><ul><li><a href="/learn/are-peptides-legal-in-the-us/">Are peptides legal in the US? Legal status of each peptide</a></li><li><a href="/learn/are-peptides-safe/">Are peptides safe? Approved, cosmetic and research-use</a></li><li><a href="/learn/peptides-vs-steroids/">Peptides vs steroids: what each is and what is legal</a></li><li><a href="/learn/what-research-use-only-means/">What "research use only" means on a peptide label</a></li></ul></section>
<section class="guide-sources" aria-labelledby="sources-h"><h2 id="sources-h" class="h-sources">Sources</h2>
<ol class="small sources">
<li id="src-1" value="1">National Academy of Medicine, Health Basics: Peptides <a href="https://nam.edu/product/health-basics-peptides/" rel="nofollow">https://nam.edu/product/health-basics-peptides/</a></li>
<li id="src-2" value="2">Stanford Medicine, Peptides: what does the science say?, Aug 2026 <a href="https://med.stanford.edu/news/insights/2026/08/peptides-what-does-the-science-say.html" rel="nofollow">https://med.stanford.edu/news/insights/2026/08/peptides-what-does-the-science-say.html</a></li>
<li id="src-3" value="3">Harvard Health Publishing, Peptides: What they are, potential benefits, and safety concerns <a href="https://www.health.harvard.edu/staying-healthy/peptides-what-they-are-potential-benefits-and-safety-concerns" rel="nofollow">https://www.health.harvard.edu/staying-healthy/peptides-what-they-are-potential-benefits-and-safety-concerns</a></li>
<li id="src-4" value="4">PBS NewsHour, What are peptides, and are they safe? <a href="https://www.pbs.org/newshour/health/what-are-peptides-and-are-they-safe-heres-what-to-know" rel="nofollow">https://www.pbs.org/newshour/health/what-are-peptides-and-are-they-safe-heres-what-to-know</a></li>
<li id="src-5" value="5">University of Michigan Health Lab, Supplementing with peptides: good for extra pep or a needless step? <a href="https://medschool.umich.edu/health-lab/supplementing-peptides-good-extra-pep-or-needless-step" rel="nofollow">https://medschool.umich.edu/health-lab/supplementing-peptides-good-extra-pep-or-needless-step</a></li>
<li id="src-6" value="6">American Cancer Society, What are peptides? <a href="https://www.cancer.org/cancer/latest-news/what-are-peptides.html" rel="nofollow">https://www.cancer.org/cancer/latest-news/what-are-peptides.html</a></li>
<li id="src-7" value="7">Peptide Chooser, Are peptides legal in the US? Legal status of each peptide, checked Dec 2, 2026</li>
</ol></section>
</div></article>'''
QS = [
 ("What are peptides in simple terms?", "Peptides are short chains of amino acids, the same building blocks that make up proteins. Your body makes thousands of them and uses them to send signals between cells."),
 ("What do peptides do?", "Most peptides carry messages in the body. Insulin controls blood sugar, oxytocin helps with labor and GLP-1 tells your body it has eaten. Peptide medicines copy or block these signals."),
 ("Are peptides the same as proteins?", "No. Both are chains of amino acids, but peptides are shorter, usually 2 to 50 and up to about 100 amino acids. Proteins are longer, often hundreds of amino acids."),
 ("What are peptides used for?", "Approved peptide medicines treat diabetes, obesity, low sex drive, hormone problems and more. Peptides are also used in skin creams. Many other uses you see online, such as healing or anti-aging, are not proven in people."),
 ("Are peptides legal?", 'It depends on the peptide. FDA-approved peptides are legal with a prescription. Some others can be made by a licensed pharmacy on a prescription. Research-use-only peptides are not approved for people. See <a href="/learn/are-peptides-legal-in-the-us/">our legal status guide</a>.'),
 ("Do you need a prescription for peptides?", 'For peptide medicines, yes. A doctor has to prescribe them and a licensed pharmacy fills the prescription. Cosmetic creams and collagen supplements do not need one. <a href="/sellers/online-clinics/">Online clinics</a> can prescribe after a consultation.'),
 ("Are peptides steroids?", "No. Peptides are chains of amino acids; steroids such as testosterone have a ring-shaped structure. They work in different ways and are regulated separately."),
]
art_ld = json.dumps({"@context": "https://schema.org", "@type": "Article", "headline": "What are peptides? What they are, what they do and which are legal", "description": desc, "dateModified": "2026-12-02", "author": {"@type": "Organization", "name": "Peptide Chooser editorial team", "url": SITE + "/about/"}, "publisher": {"@id": SITE + "/#org"}, "mainEntityOfPage": SITE + P})
s = re.sub(r'<script type="application/ld\+json">\{"@context": "https://schema.org", "@type": "Article".*?</script>', lambda m: '<script type="application/ld+json">' + art_ld + '</script><script type="application/ld+json">' + faq_ld(QS) + '</script>', s, count=1, flags=re.S)
fq = faq_html("Questions about peptides", QS).replace('<section class="section pv-faq2 lg-faq" id="faq"><div class="wrap">', '<section class="pv-faq2 lg-faq wa-faq" id="faq">').replace('</div></div></div></section>', '</div></div></section>')
s = re.sub(r'<article class="page guide">.*?</article>', lambda m: body.replace('<section class="related"', fq + '<section class="related"', 1), s, count=1, flags=re.S)
wr('learn/what-are-peptides/index.html', s)
# learn hub: put it first
L = rd('learn/index.html')
card = '<li><h3><a href="/learn/what-are-peptides/">What are peptides? What they are, what they do and which are legal</a></h3><p>The basics: peptides vs proteins, the four kinds of peptide product and how to get one legally.</p><p class="small">5 min read · Checked Dec 2, 2026</p></li>'
L = L.replace('<h2 class="learn-topic" id="legal">Legal</h2>', '<h2 class="learn-topic" id="legal">Legal</h2>', 1)
m = re.search(r'(<h2 class="learn-topic" id="legal">.*?<ul class="guide-list">)', L, re.S)
if m: L = L.replace(m.group(1), m.group(1) + card, 1)
# ---------- 2. FDA letters guide stays a guide (owner, Dec 2 2026); the -2026 address points to it ----------
wr('learn/index.html', L)
wr('learn/fda-warning-letters-peptides-2026/index.html', stub('/learn/fda-warning-letters-peptides/'))
n = 0
for f in glob.glob(f'{R}/**/*.html', recursive=True):
    t = open(f).read()
    if 'Moved</title>' in t[:200]: continue
    u = t.replace('href="/learn/fda-warning-letters-peptides-2026/"', 'href="/learn/fda-warning-letters-peptides/"')
    if u != t: open(f, 'w').write(u); n += 1
# ---------- 3. /compare/peptides/ hub: featured pair, goal sections, a picker ----------
IT = {x['slug']: x for x in json.load(open(f'{PV}/_peps.json'))['items']}
NEWP = json.load(open(f'{PV}/_newpairs.json')) if os.path.exists(f'{PV}/_newpairs.json') else []
for np_ in NEWP:
    for k, v in np_['P'].items():
        if k not in IT: IT[k] = {'name': v['name'], 'alias': v['ing'], 'st': [[v['st'][0], v['st'][1], '']], 'slug': k}
VOL = {"semaglutide-vs-tirzepatide": 65000, "finasteride-vs-minoxidil": 8700, "ipamorelin-vs-sermorelin": 3600, "liraglutide-vs-semaglutide": 1700,
       "liraglutide-vs-tirzepatide": 920, "cjc-1295-vs-sermorelin": 810, "cjc-1295-vs-ipamorelin": 280, "mots-c-vs-nad-plus": 230,
       "acetyl-hexapeptide-8-vs-palmitoyl-pentapeptide-4": 100, "gonadorelin-vs-kisspeptin-10": 50, "bpc-157-vs-ghk-cu": 50, "bremelanotide-vs-tadalafil": 40, "ghk-cu-vs-tb-500": 10}
VOL.update({np_['slug']: np_['vol'] for np_ in NEWP})
def st(sl):
    s_ = IT[sl]['st'][-1] if sl == 'ghk-cu' else IT[sl]['st'][0]
    return ({"ok": "chip-ok", "info": "chip-info", "warn": "chip-warn"}).get(s_[0], "chip-neutral"), s_[1], s_[0]
def chip(sl): c, l, _ = st(sl); return f'<span class="chip {c}">{l}</span>'
def nm(sl): return IT[sl]['name']
def av(sl):
    n = IT[sl]['name']
    t = n.split('-')[0][:4] if '-' in n and len(n.split('-')[0]) <= 4 else re.sub(r'[^A-Za-z0-9+]', '', n.split()[0])[:2]
    return f'<span class="cp2-av cp2-av-{st(sl)[2]}" aria-hidden="true">{H.escape(t)}</span>'
def pairinfo(h):
    f = f'{R}{h}index.html'
    if not os.path.exists(f): return {}
    t = open(f, encoding='utf-8').read()
    if 'Moved</title>' in t[:300]:
        to = re.search(r'url=([^"]+)"', t); t = open(f'{R}{to.group(1)}index.html', encoding='utf-8').read() if to and os.path.exists(f'{R}{to.group(1)}index.html') else ''
    pick = re.search(r'<section class="cmp-verdict"[^>]*>.*?<p>(.*?)</p>', t, re.S)
    says = re.search(r'What the goal page says</th><td>(.*?)</td><td>(.*?)</td>', t, re.S)
    frm = re.search(r'Clinic plans from</th>\s*<td>(.*?)</td>\s*<td>(.*?)</td>', t, re.S)
    clean = lambda x: re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', ' ', x))).strip()
    out = {}
    if pick: out['pick'] = clean(pick.group(1))
    if says: out['says'] = (clean(says.group(1)), clean(says.group(2)))
    if frm: out['from'] = tuple(clean(x).split(' ')[0] if clean(x).startswith('$') else '' for x in frm.groups())
    return out
def summary(a, b):
    ka, kb = st(a)[2], st(b)[2]
    if ka == kb == 'ok': return 'Both FDA approved'
    if 'ok' in (ka, kb): return 'One is FDA approved'
    if ka == kb == 'info': return 'Both cosmetic ingredients'
    if 'warn' in (ka, kb): return 'Pharmacy-made only, no approved product' if 'neutral' not in (ka, kb) or True else ''
    return 'Neither is FDA approved'
GROUPS = [
 ("weight", "Weight loss", "/weight-loss/", "M4 12h16M12 4v16", [("semaglutide","tirzepatide","/compare/semaglutide-vs-tirzepatide/"),("liraglutide","semaglutide","/compare/liraglutide-vs-semaglutide/"),("liraglutide","tirzepatide","/compare/liraglutide-vs-tirzepatide/"),("wegovy","zepbound","/compare/wegovy-vs-zepbound/"),("mounjaro","zepbound","/compare/mounjaro-vs-zepbound/"),("ozempic","wegovy","/compare/ozempic-vs-wegovy/"),("ozempic","mounjaro","/compare/ozempic-vs-mounjaro/"),("rybelsus","ozempic","/compare/rybelsus-vs-ozempic/"),("foundayo","wegovy-pill","/compare/foundayo-vs-wegovy-pill/")]),
 ("grow", "Growth hormone", "/growth-hormone/", "", [("ipamorelin","sermorelin","/compare/ipamorelin-vs-sermorelin/"),("cjc-1295","sermorelin","/compare/cjc-1295-vs-sermorelin/"),("cjc-1295","ipamorelin","/compare/cjc-1295-vs-ipamorelin/"),("sermorelin","tesamorelin","/compare/sermorelin-vs-tesamorelin/"),("tesamorelin","ipamorelin","/compare/tesamorelin-vs-ipamorelin/")]),
 ("hair", "Hair and skin", "/hair/", "", [("finasteride","minoxidil","/learn/finasteride-vs-minoxidil/"),("acetyl-hexapeptide-8","palmitoyl-pentapeptide-4","/compare/acetyl-hexapeptide-8-vs-palmitoyl-pentapeptide-4/")]),
 ("heal", "Healing and recovery", "/recovery/", "", [("bpc-157","tb-500","/learn/bpc-157-vs-tb-500/"),("bpc-157","ghk-cu","/compare/bpc-157-vs-ghk-cu/"),("ghk-cu","tb-500","/compare/ghk-cu-vs-tb-500/")]),
 ("long", "Longevity, energy and focus", "/longevity/", "", [("semax","selank","/compare/semax-vs-selank/"),("mots-c","nad-plus","/compare/mots-c-vs-nad-plus/"),("epitalon","nad-plus","/compare/epitalon-vs-nad-plus/"),("epitalon","mots-c","/compare/epitalon-vs-mots-c/")]),
 ("sex", "Sex drive and testosterone", "/libido/", "", [("bremelanotide","tadalafil","/compare/bremelanotide-vs-tadalafil/"),("gonadorelin","kisspeptin-10","/compare/gonadorelin-vs-kisspeptin-10/")]),
]
GICON = {"weight": '<path d="M5 20h14l-2-11H7z"/><path d="M9 9a3 3 0 0 1 6 0"/>', "grow": '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
         "hair": '<path d="M7 3c2 3-2 6 0 9s-2 6 0 9M12 3c2 3-2 6 0 9s-2 6 0 9M17 3c2 3-2 6 0 9s-2 6 0 9"/>', "heal": '<path d="M12 21s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 11c0 5.5-7 10-7 10z"/>',
         "long": '<circle cx="12" cy="12" r="8"/><path d="M12 8v4l3 2"/>', "sex": '<path d="M12 20s-7-4.4-7-9.5A3.8 3.8 0 0 1 12 8a3.8 3.8 0 0 1 7 2.5C19 15.6 12 20 12 20z"/>'}
def card(a, b, h, top=False, big=False):
    i = pairinfo(h); fa, fb = (i.get('from') or ('', ''))
    side = lambda sl, fr: (f'<div class="cp2-side">{av(sl)}<b>{H.escape(nm(sl))}</b>' + (f'<small>{H.escape(IT[sl]["alias"])}</small>' if IT[sl]['alias'] else '<small>&nbsp;</small>')
                           + chip(sl) + (f'<span class="cp2-fr">Clinics from <b>{H.escape(fr if fr.endswith("/mo") else fr + "/mo")}</b></span>' if fr and big else '') + '</div>')
    FALLBACK = {'/learn/finasteride-vs-minoxidil/': 'A daily pill and a scalp treatment for hair loss, both FDA approved.', '/learn/bpc-157-vs-tb-500/': 'Two healing peptides sold as research-use vials; neither is approved for people.'}
    pick = FALLBACK.get(h) or i.get('pick', '') or next((np_.get('sub', '') for np_ in NEWP if h == f"/compare/{np_['slug']}/"), '')
    if not big and len(pick) > 120: pick = pick[:pick.rfind(' ', 0, 115)] + '…'
    vol = VOL.get(h.strip('/').split('/')[-1])
    return (f'<li class="cp2{" cp2-big" if big else ""}"><a href="{h}">'

            + f'<div class="cp2-vs">{side(a, fa)}<span class="cp2-x" aria-hidden="true">vs</span>{side(b, fb)}</div>'
            + f'<p class="cp2-sum">{summary(a, b)}</p>'
            + f'<p class="cp2-pick">{H.escape(pick)}</p>'

            + f'<span class="cp2-go">Compare {H.escape(nm(a))} and {H.escape(nm(b))} <span aria-hidden="true">→</span></span></a></li>')
items = []; secs = ''
for key, title, goal, _, prs in GROUPS:
    prs = sorted(prs, key=lambda p: -(VOL.get(p[2].strip('/').split('/')[-1]) or 0))
    for a, b, h in prs: items.append((f'{nm(a)} vs {nm(b)}', h))
    big = False
    cards = ''.join(card(a, b, h, top=(j == 0), big=(big and j == 0)) for j, (a, b, h) in enumerate(prs))
    secs += (f'<section class="cp2-g cp2-{key}" aria-labelledby="g-{key}"><div class="cp2-gh"><span class="cp2-gi"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{GICON[key]}</svg></span>'
             f'<h2 id="g-{key}">{title}</h2><span class="cp2-n">{len(prs)}</span><a class="cp2-gl" href="{goal}">All {title.lower().split(" and ")[0].split(",")[0]} options <span aria-hidden="true">→</span></a></div>'
             f'<ul class="cp2-list cp2-list-{len(prs) if not big else "big"}">{cards}</ul></section>')
# picker: any two peptides; a pair page when we have one, else the compare tool
pairs = {}
for key, title, goal, _, prs in GROUPS:
    for a, b, h in prs: pairs[f'{a}|{b}'] = h; pairs[f'{b}|{a}'] = h
opts = ''.join(f'<option value="{sl}">{H.escape(x["name"])}</option>' for sl, x in sorted(IT.items(), key=lambda kv: kv[1]['name'].lower()) if 'goals' in x)
picker = ('<form class="cp2-pick-f" id="cp2-f" action="/compare/" method="get" aria-label="Compare any two peptides">'
          '<label class="pv-sr" for="cp2-a">First peptide</label><select id="cp2-a" class="input" required><option value="">First peptide</option>' + opts + '</select>'
          '<span class="cp2-x cp2-x-s" aria-hidden="true">vs</span>'
          '<label class="pv-sr" for="cp2-b">Second peptide</label><select id="cp2-b" class="input" required><option value="">Second peptide</option>' + opts + '</select>'
          '<button class="btn btn-ink" type="submit">Compare</button></form>'
          '<script>(function(){var P=' + json.dumps(pairs) + ',f=document.getElementById("cp2-f");f.addEventListener("submit",function(e){e.preventDefault();var a=f.querySelector("#cp2-a").value,b=f.querySelector("#cp2-b").value;if(!a||!b||a===b)return;location.href=P[a+"|"+b]||("/compare/peptides/vs/?a="+a+"&b="+b);});})();</script>')
FQ = []
for a, b, h, q in [("semaglutide","tirzepatide","/compare/semaglutide-vs-tirzepatide/","What is the difference between semaglutide and tirzepatide?"),
                   ("ipamorelin","sermorelin","/compare/ipamorelin-vs-sermorelin/","Ipamorelin vs sermorelin: which is approved?"),
                   ("finasteride","minoxidil","/learn/finasteride-vs-minoxidil/","Finasteride vs minoxidil: which works for hair loss?"),
                   ("bpc-157","tb-500","/learn/bpc-157-vs-tb-500/","Is BPC-157 or TB-500 FDA approved?")]:
    i = pairinfo(h); s1, s2 = (i.get('says') or ('', ''))
    ans = f'{nm(a)}: {st(a)[1].lower()}' + (f'. {s1}' if s1 else '') + f' {nm(b)}: {st(b)[1].lower()}' + (f'. {s2}' if s2 else '') + (f' {i["pick"]}' if i.get('pick') else '')
    FQ.append((q, re.sub(r'\.\.', '.', ans) + f' <a href="{h}">Full comparison</a>'))
CHEVF = '<span class="fq-ic" aria-hidden="true"><svg width="14" height="14" viewBox="0 0 14 14"><path d="M3 5l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span>'
faqh = ('<section class="section pv-faq2 lg-faq" id="faq"><div class="wrap"><div class="fq-main seller-sec faq"><h2>Questions about peptide comparisons</h2><div class="faq-list">'
        + ''.join(f'<details class="faq-item"><summary><h3>{H.escape(q)}</h3>{CHEVF}</summary><div class="fq-a"><p>{a}</p></div></details>' for q, a in FQ) + '</div></div></div></section>')
C = rd('compare/index.html')
CP = '/compare/peptides/'
ctitle = 'Compare Peptides Side by Side: Semaglutide vs Tirzepatide and More (2026)'
cdesc = f'{len(items)} peptide comparisons by goal: semaglutide vs tirzepatide, ipamorelin vs sermorelin, BPC-157 vs TB-500 and more. FDA status, prices and which to pick.'
C = clone_head(C, CP, ctitle, cdesc, [("Home", "/"), ("Compare", "/compare/"), ("Compare peptides", CP)])
il = {"@context": "https://schema.org", "@type": "ItemList", "name": "Peptide comparisons", "numberOfItems": len(items), "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": t, "url": SITE + h} for i, (t, h) in enumerate(items)]}
fld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub(r'<[^>]+>', '', a)}} for q, a in FQ]}
main = ('<section class="section letters-hd cp-hero"><div class="wrap"><h1>Compare peptides <span class="pp-h1s">Two peptides side by side: FDA status, prices and which to pick</span></h1>'
        '<nav class="sl-switch" aria-label="Compare"><a href="/compare/peptides/" aria-current="page">Compare peptides<small>' + str(len(items)) + '</small></a><a href="/compare/">Compare clinics</a></nav>'
        + picker + '</div></section>'
        '<section class="section cp-sec"><div class="wrap">' + secs + '</div></section>' + faqh +
        '<script type="application/ld+json">' + json.dumps(il) + '</script><script type="application/ld+json">' + json.dumps(fld) + '</script>')
C = re.sub(r'(<main id="main">(?:<nav class="crumbs wrap".*?</nav>)?).*?(</main>)', lambda m: m.group(1) + main + m.group(2), C, count=1, flags=re.S)
C = re.sub(r'<script type="application/ld\+json">\{"@context": "https://schema.org", "@type": "ItemList".*?</script>(?=.*<main)', '', C, flags=re.S)
os.makedirs(f'{R}/compare/peptides', exist_ok=True)
wr('compare/peptides/index.html', C)
# /compare/ tool: label it as the clinics compare, with the switch
K = rd('compare/index.html')
K = K.replace('<h1>Compare any two plans or sellers</h1>', '<h1>Compare any two plans or sellers</h1><nav class="sl-switch" aria-label="Compare"><a href="/compare/peptides/">Compare peptides<small>' + str(len(items)) + '</small></a><a href="/compare/" aria-current="page">Compare clinics</a></nav>', 1)
wr('compare/index.html', K)
print('dirs ok: guide, merge links in', n, 'files, compare pairs', len(items))
