# About section on one template (local preview, owner Dec 2 2026).
# One side menu across the six pages, a short header (label, H1, lede, one meta line), and the content in cards where it is a list:
# /about/ stat cards and do / do-not cards, /how-we-rate/ numbered check cards, /disclosure/ the promise first, /contact/ one email card.
import sys, os, re, json, html as H
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textkey import lookup  # release R1: old copy keys match with numbers and dates dropped, today's numbers carried
R = sys.argv[1]
COPY = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'aboutcopy.json'), encoding='utf-8'))
def enc(h):
    h = re.sub(r'<a href="([^"]+)">([^<]*)</a>', r'{\2|\1}', h)
    return re.sub(r'<strong>([^<]*)</strong>', r'**\1**', h)
def dec(t):
    t = re.sub(r'\{([^|{}]+)\|([^{}]+)\}', r'<a href="\2">\1</a>', t)
    return re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', t)
miss = []
PAGES = [('/about/', 'About'), ('/how-we-rate/', 'How we rate'), ('/disclosure/', 'How we make money'), ('/sources/', 'Sources'), ('/corrections/', 'Corrections'), ('/contact/', 'Contact')]
CK = '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>'
NO = '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path d="M7 7l10 10M17 7L7 17" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>'
LEGAL = [('/privacy/', 'Privacy policy'), ('/terms/', 'Terms of use'), ('/consumer-health-data/', 'Consumer health data')]
def nav(cur):
    grp, name = (LEGAL, 'Legal') if cur in dict(LEGAL) else (PAGES, 'About us')
    return (f'<nav class="ab-nav" aria-label="{name}"><p class="ab-nav-h">{name}</p><ul>'
            + ''.join(f'<li><a href="{u}"' + (' aria-current="page"' if u == cur else '') + f'>{t}</a></li>' for u, t in grp) + '</ul></nav>')
def section(body, h2):
    """the <h2>h2</h2> and everything after it up to the next h2"""
    m = re.search(r'<h2>' + re.escape(h2) + r'</h2>(.*?)(?=<h2>|$)', body, re.S)
    return m
done = 0
for url, label in PAGES + LEGAL:
    f = os.path.join(R, url.strip('/'), 'index.html')
    if not os.path.isfile(f): continue
    s = open(f, encoding='utf-8').read()
    m = re.search(r'<section class="page( sources-page)?"><div class="wrap prose">(.*?)</div></section>\s*</main>', s, re.S)
    if not m: sys.exit('aboutpages: no page body on ' + url)
    body = m.group(2).strip()
    left = dict(COPY.get(url.strip('/'), {}))
    def cp(mm):
        k = enc(mm.group(3))
        ok, new = lookup(left, k)
        if ok is not None: left.pop(ok); return f'<{mm.group(1)}{mm.group(2)}>{dec(new)}</{mm.group(1)}>'
        return mm.group(0)
    body = re.sub(r'<(p|li)((?: [^>]*)?)>(.*?)</\1>', cp, body, flags=re.S)
    miss += [(url, k[:60]) for k in left]
    if url == '/disclosure/':
        body = body.replace('<h1>Affiliate and medical disclosure</h1>', '<h1>How we make money</h1>', 1)

    h1 = re.search(r'<h1>(.*?)</h1>', body, re.S).group(1); body = body.replace(re.search(r'<h1>.*?</h1>', body, re.S).group(0), '', 1)
    lede = ''
    lm = re.search(r'<p class="lede">.*?</p>', body, re.S)
    if lm: lede = lm.group(0); body = body.replace(lede, '', 1)
    if url == '/disclosure/' and not lede: lede = '<p class="lede">Some links on this site pay us. Here is how that works, and what it never changes.</p>'
    meta = ''
    mm = re.search(r'<p class="small meta">(.*?)</p>', body, re.S)
    if mm: meta = mm.group(1); body = body.replace(mm.group(0), '', 1)
    if url == '/about/':
        # what we track -> stat cards
        t = section(body, 'What we track')
        if t:
            cards = ''.join(f'<li><a class="ab-stat" href="{h}"><span class="ab-n">{n}</span><span class="ab-l">{H.unescape(lbl).strip()}</span><span class="ab-d">{tx.strip()}</span></a></li>'
                            for h, n, lbl, tx in re.findall(r'<li><a href="([^"]+)">(\d+) ([^<]+)</a>([^<]*)</li>', t.group(1)))
            rest = re.sub(r'<ul>.*?</ul>', '', t.group(1), count=1, flags=re.S)
            body = body.replace(t.group(0), f'<h2>What we track</h2><ul class="ab-stats">{cards}</ul>{rest}', 1)
        # what we do / do not do -> two cards side by side
        a, b = section(body, 'What we do'), section(body, 'What we do not do')
        if a and b:
            ua = re.search(r'<ul>(.*?)</ul>', a.group(1), re.S).group(1); ub = re.search(r'<ul>(.*?)</ul>', b.group(1), re.S).group(1)
            ua = ua.replace('<li>', f'<li><span class="ab-ic ab-yes">{CK}</span><span>').replace('</li>', '</span></li>')
            ub = ub.replace('<li>', f'<li><span class="ab-ic ab-no">{NO}</span><span>').replace('</li>', '</span></li>')
            pair = (f'<div class="ab-pair"><section class="ab-card"><h2>What we do</h2><ul class="ab-list">{ua}</ul></section>'
                    f'<section class="ab-card"><h2>What we do not do</h2><ul class="ab-list">{ub}</ul></section></div>')
            extra_b = re.sub(r'<ul>.*?</ul>', '', b.group(1), count=1, flags=re.S)
            body = body.replace(b.group(0), extra_b, 1).replace(a.group(0), pair, 1)
    if url == '/how-we-rate/':
        names = ['Lab reports', 'No FDA letter', 'Found in a state registry', 'Legal pages', 'Fresh prices']
        for i, nm in enumerate(names, 1):
            cm = re.search(r'<h3>' + re.escape(nm) + r'</h3>(.*?)(?=<h3>|<h2>)', body, re.S)
            if not cm: continue
            who = 'Shops only' if nm == 'Lab reports' else 'Shops and clinics'
            body = body.replace(cm.group(0), f'<section class="ab-check"><span class="ab-cn" aria-hidden="true">{i}</span><div><h3>{nm}</h3><p class="ab-who">{who}</p>{cm.group(1).strip()}</div></section>', 1)
        body = re.sub(r'(<section class="ab-check">.*</section>)', r'<div class="ab-checks">\1</div>', body, count=1, flags=re.S)
        write = ('<h2 id="how-we-write">How we write our pages</h2>'
                 '<p>We use AI tools to help us write. They draft and edit text, turn our data into plain sentences and check wording against our sources.</p>'
                 '<ul><li>Every fact on a page comes from our own data (prices, lab reports, checks, FDA letters) or from a source we link next to it.</li>'
                 '<li>AI does not decide a rating, a check or an FDA status. Those come from our data and the rules on this page.</li>'
                 '<li>We do not give doses, and no page is written to sell a product.</li></ul>'
                 '<p>We use AI because it lets a small team keep hundreds of prices, checks and letters current and written in plain words. '
                 'If you find an error, tell us and we fix it on our <a href="/corrections/">corrections page</a>.</p>')
        body = body.replace('<h2>Corrections</h2>', write + '<h2>Corrections</h2>', 1)
    if url == '/disclosure/':
        promise = ('<div class="ab-promise"><p><strong>Commissions never change our ratings, rankings or which products we list.</strong> '
                   'Sellers without an affiliate program are rated and listed on the same terms, and paid links are labeled where they appear.</p></div>')
        body = promise + re.sub(r'<p>Paid links are labeled where they appear\. Commissions do not affect our ratings.*?</p>', '', body, count=1, flags=re.S)
    if url == '/contact/':
        body = body.replace('<div class="btn-row"><a class="btn btn-ink" href="mailto:hello@peptidechooser.com">Email hello@peptidechooser.com</a></div>',
                            '<a class="ab-mail" href="mailto:hello@peptidechooser.com"><span class="ab-mail-l">Email us</span><span class="ab-mail-a">hello@peptidechooser.com</span><span class="ab-mail-s">We answer within a few working days.</span></a>', 1)
    eb = 'Legal' if url in dict(LEGAL) else 'About us'
    head = (f'<header class="ab-head"><p class="ab-eyebrow">{eb}</p><h1>{h1}</h1>{lede.replace("class=\"lede\"", "class=\"ab-lede\"")}'
            + (f'<p class="ab-meta">{meta}</p>' if meta else '') + '</header>')
    extra = ' sources-page' if m.group(1) else ''
    new = f'<section class="page ab{extra}"><div class="wrap ab-grid">{nav(url)}<div class="ab-main prose">{head}{body}</div></div></section>\n</main>'
    s = s[:m.start()] + new + s[m.end():]
    if url == '/disclosure/':
        s = re.sub(r'<title>Affiliate and medical disclosure', '<title>How we make money', s, count=1)
        s = s.replace('content="Affiliate and medical disclosure', 'content="How we make money').replace('"name": "Affiliate and medical disclosure"', '"name": "How we make money"')
    if '/assets/preview.css' not in s: s = s.replace('</head>', '<link rel="stylesheet" href="/assets/preview.css?v=c1">\n</head>', 1)
    open(f, 'w', encoding='utf-8').write(s); done += 1
print('about pages on the template:', done, 'copy not matched:', miss)
if miss: sys.exit('aboutpages: %d approved paragraphs found no paragraph on the page' % len(miss))
