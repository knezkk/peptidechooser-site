# Learn guides on one template (proposal, local preview).
# Top: breadcrumb, topic chip, H1, one meta line, the quick answer with one button, "On this page".
# Body unchanged in wording; sources become small numbers that show the source on hover; the list is folded at the end.
import sys, os, re, glob, html as H
R = sys.argv[1]
def tx(h): return re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', ' ', h or ''))).strip()
TOPIC = {  # slug -> (topic key, label)
 'what-are-peptides': 'basics', 'are-peptides-safe': 'basics', 'peptides-vs-steroids': 'basics',
 'are-peptides-legal-in-the-us': 'legal', 'is-bpc-157-legal': 'legal', 'what-research-use-only-means': 'legal', 'what-is-a-503a-pharmacy': 'legal', 'what-an-fda-warning-letter-means': 'legal', 'fda-warning-letters-peptides': 'legal', 'peptides-for-muscle-growth': 'muscle', 'peptide-clinics-online': 'buying', 'where-to-buy-peptides': 'buying', 'tirzepatide-and-semaglutide-cost': 'weight',
 'peptides-for-hair-loss-what-works': 'hair', 'ghk-cu-for-hair': 'hair', 'injectable-peptides-for-hair-growth': 'hair', 'finasteride-vs-minoxidil': 'hair',
 'peptides-for-skin-what-works': 'skin', 'copper-peptide-serum': 'skin',
 'best-peptides-for-weight-loss': 'weight', 'compounded-semaglutide-price': 'weight', 'compounded-vs-brand-glp-1': 'weight', 'ozempic-vs-wegovy-price': 'weight', 'semaglutide-vs-tirzepatide-price': 'weight', 'compounded-tirzepatide-price': 'weight',  # queue X8b, 7 Dec 2026
 'sermorelin-cost': 'muscle', 'is-retatrutide-fda-approved': 'weight',  # queue X14, 8 Dec 2026

 'best-peptides-for-muscle-growth': 'muscle', 'peptides-for-recovery-and-joints': 'muscle', 'bpc-157-vs-tb-500': 'muscle', 'bpc-157-prescription-online': 'muscle', 'cheapest-bpc-157-per-mg': 'buying',
 'longevity-peptides-epitalon-mots-c-nad': 'longevity', 'peptides-for-libido-what-is-approved': 'libido',
 'how-to-check-a-peptide-seller': 'buying', 'how-to-read-a-coa': 'buying', 'online-clinic-vs-research-shop': 'buying', 'peptide-seller-checks-by-the-numbers': 'buying'}
TL = {'basics': 'Peptide basics', 'legal': 'Legal and safety', 'hair': 'Hair loss', 'skin': 'Skin', 'weight': 'Weight loss and GLP-1', 'muscle': 'Muscle and recovery',
      'longevity': 'Longevity', 'libido': 'Sex drive', 'buying': 'Buying and checks'}
done = 0
for f in sorted(glob.glob(f'{R}/learn/*/index.html')):
    sl = f.split('/')[-2]; s = open(f, encoding='utf-8').read()
    if '<article class="page guide"><div class="wrap prose">' not in s or 'lg2' in s: continue
    m0 = s.index('<article class="page guide">'); m1 = s.index('</article>', m0) + len('</article>'); A = s[m0:m1]
    h1 = re.search(r'<h1>(.*?)</h1>', A, re.S).group(1)
    date = (re.search(r'Checked ([A-Z][a-z]{2} \d{1,2}, \d{4})', A) or [None, ''])[1]
    # sources: titles for the hover on each number
    src_sec = (re.search(r'<section class="guide-sources".*?</section>', A, re.S) or [None])[0] or ''
    stitle = {}
    for n, li in re.findall(r'<li id="src-(\d+)"[^>]*>(.*?)</li>', src_sec, re.S):
        b = tx((re.search(r'<p class="src-t">(.*?)</p>', li, re.S) or [None, li])[1]).replace(' · ', ': ', 1)
        stitle[n] = b[:150]
    def refsub(mm):
        n = mm.group(1)
        t = stitle.get(n, f'Source {n}')
        return f'<sup class="lg-ref"><a class="ref tt" href="#src-{n}" data-n="{n}" data-tt="{H.escape(t, quote=True)}" aria-label="Source {n}: {H.escape(t, quote=True)}">{n}</a></sup>'
    A2 = re.sub(r'\s*<a class="ref" href="#src-(\d+)" data-n="\d+">[^<]*</a>', refsub, A)
    # merge neighbouring numbers: <sup>1</sup><sup>2</sup> -> <sup>1, 2</sup>
    A2 = re.sub(r'</a></sup>\s*,?\s*<sup class="lg-ref">', '</a><span aria-hidden="true">,</span>', A2)
    # X10 (owner, 7 Dec 2026): a cluster of numbers may break between its numbers, so it never pushes a word alone to a new line
    A2 = A2.replace('</a><span aria-hidden="true">,</span><a class="ref', '</a><span aria-hidden="true">,</span><wbr><a class="ref')
    # keep the number with the word before it, so it never starts a line
    A2 = re.sub(r'([^\s<>]+)(<sup class="lg-ref">.*?</sup>)', r'<span class="nw">\1\2</span>', A2)
    short = (re.search(r'<section class="short-answer"[^>]*><h2[^>]*>.*?</h2>(.*?)</section>', A2, re.S) or [None, ''])[1]
    after_short = A2[A2.index('</section>', A2.index('class="short-answer"')) + 10:] if 'class="short-answer"' in A2 else A2
    # split the body at "What to do next"
    k = after_short.find('<h2>What to do next</h2>')
    end_rel = after_short.find('<section class="related"')
    body = after_short[:k] if k >= 0 else after_short[:end_rel]
    nxt = after_short[k + len('<h2>What to do next</h2>'):] if k >= 0 else ''
    faq = (re.search(r'<section class="pv-faq2.*?</details>\s*</div></div></section>', after_short, re.S) or [None])[0] or ''
    if faq: nxt = nxt.replace(faq, ''); body = body.replace(faq, '')
    nxt = nxt[:nxt.find('<section class="related"')] if '<section class="related"' in nxt else nxt
    btns = re.findall(r'<a class="btn [^"]*" href="[^"]*">.*?</a>', nxt)
    cta = btns[0].replace('btn btn-ink', 'btn btn-action').replace('btn btn-line', 'btn btn-action') if btns else ''
    nxt_rest = re.sub(r'<div class="btn-row">.*?</div>', '', nxt, count=1, flags=re.S).strip()
    rel = (re.search(r'<section class="related".*?</section>', A2, re.S) or [None])[0] or ''
    rel_items = re.findall(r'<li><a href="([^"]+)">(.*?)</a></li>', rel)
    # body headings get ids for "On this page"
    toc = []
    def hid(mm):
        t = tx(mm.group(1)); i = re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')[:60]
        toc.append((i, t)); return f'<h2 id="{i}">{mm.group(1)}</h2>'
    body = re.sub(r'<h2>(.*?)</h2>', hid, body)
    # X10 step 4: a clinic table's "Checked" date goes under its price, so the table fits the 760 px card
    def checked_under(tm):
        t = tm.group(0)
        if '<th>Checked</th>' not in t and not re.search(r'<th[^>]*>Checked</th>', t): return t
        t = re.sub(r'<th[^>]*>Checked</th>', '', t, count=1)
        def row(rm):
            r = rm.group(0); c = re.search(r'<td data-l="Checked">(.*?)</td>', r, re.S)
            if not c: return r
            r = r.replace(c.group(0), '', 1)
            return re.sub(r'(<td data-l="Per month">.*?)(</td>)', lambda x: x.group(1) + f'<span class="sub lg-chk">Checked {c.group(1).strip()}</span>' + x.group(2), r, count=1, flags=re.S)
        return re.sub(r'<tr>.*?</tr>', row, t, flags=re.S)
    body = re.sub(r'<table class="tbl[^"]*">.*?</table>', checked_under, body, flags=re.S)
    # X10 step 8: facts for the side column, from this page's own clinic tables (price guides)
    prices = [float(x.replace(',', '')) for x in re.findall(r'<td data-l="Per month"><span class="num">\$([\d,.]+)</span>', body)]
    clinics = set(re.findall(r'<tr><td><a class="name" href="/sellers/([^/"]+)/"', body))
    def usd(v): return ('${:,.0f}'.format(v)) if v == int(v) else ('${:,.2f}'.format(v))
    facts = ''
    if prices:
        facts = ('<section class="lg-facts" aria-labelledby="facts-h"><h2 id="facts-h" class="lg-side-h">Key facts</h2><dl>'
                 f'<dt>Price range</dt><dd>{usd(min(prices))} to {usd(max(prices))} a month</dd>'
                 f'<dt>Clinics compared</dt><dd>{len(clinics)}</dd>' + (f'<dt>Checked</dt><dd>{date}</dd>' if date else '') + '</dl></section>')

    # X10, owner 8 Dec 2026 ("b plus c"): no numbers in the running text. B: each paragraph or list is followed by one quiet
    # line naming its sources ("Sources: Embody, FDA drug label for Wegovy"), each name linking to its entry in the list at
    # the end. C: in a table the price itself links to its source. The full numbered list at the end stays.
    REF = re.compile(r'<sup class="lg-ref">(.*?)</sup>', re.S)
    def nums(h): return [n for m in REF.finditer(h) for n in re.findall(r'data-n="(\d+)"', m.group(1))]
    def unmark(h):
        h = re.sub(r'<span class="nw">([^<]*)(<sup class="lg-ref">.*?</sup>)</span>', r'\1\2', h, flags=re.S)
        return REF.sub('', h)
    def srcline(ns):
        seen, items = set(), []
        for n in ns:
            name = stitle.get(n, f'Source {n}').split(': ')[0].strip()
            if name.count('(') > name.count(')'): name = name[:name.rfind(' (')].strip()  # a cut inside brackets drops the bracket
            if name.lower() in seen: continue
            seen.add(name.lower()); items.append((n, name))
        if not items: return ''
        shown = items[:5]
        links = ', '.join(f'<a href="#src-{n}">{H.escape(nm)}</a>' for n, nm in shown)
        more = f', <a href="#sources">and {len(items) - 5} more</a>' if len(items) > 5 else ''
        return f'<p class="lg-srcline">{"Sources" if len(items) > 1 else "Source"}: {links}{more}</p>'
    def price_links(t):
        t = re.sub(r'(<span class="num">[^<]*</span>)<sup class="lg-ref"><a class="ref tt" href="#src-(\d+)"[^>]*>\d+</a>.*?</sup>',
                   lambda m: f'<a class="lg-pl" href="#src-{m.group(2)}">{m.group(1)}</a>', t, flags=re.S)
        return unmark(t)
    def sources_b(h):
        out, pos = [], 0
        for m in re.finditer(r'<table\b.*?</table>|<(p|ul|ol)\b[^>]*>.*?</\1>', h, re.S):
            out.append(h[pos:m.start()]); blk = m.group(0); pos = m.end()
            if blk.startswith('<table'): out.append(price_links(blk)); continue
            ns = nums(blk); out.append(unmark(blk) + srcline(ns))
        out.append(h[pos:]); return ''.join(out)
    words = len(tx(body + short).split()); mins = max(2, round(words / 220))  # read time from the text, not the source lines
    body = sources_b(body)
    short = sources_b(short)
    nsrc = len(stitle)
    topic = TOPIC.get(sl, 'basics')
    top = (f'<header class="lg-top"><a class="lg-chip lg-t-{topic}" href="/learn/#t-{topic}">{TL[topic]}</a><h1>{h1}</h1>'
           f'<p class="lg-meta">Checked {date} · {mins} min read' + (f' · <a href="#sources">{nsrc} sources</a>' if nsrc else '') + '</p></header>'
           + (f'<section class="lg-answer lg-t-{topic}" aria-labelledby="answer-h"><h2 id="answer-h" class="lg-answer-h">Quick answer</h2><div class="lg-answer-b">{short}</div>'
              + (f'<div class="lg-answer-cta">{cta}</div>' if cta else '') + '</section>' if short else '')
           + (f'<nav class="lg-toc lg-toc-top" aria-label="On this page"><span class="lg-toc-h">On this page</span><ul>' + ''.join(f'<li><a href="#{i}">{H.escape(t)}</a></li>' for i, t in toc) + '</ul></nav>' if len(toc) > 2 else ''))
    nexth = (f'<section class="lg-next lg-t-{topic}" aria-labelledby="next-h"><h2 id="next-h">What to do next</h2>'
             + (f'<div class="btn-row">{"".join(btns)}</div>' if btns else '') + nxt_rest + '</section>') if (btns or nxt_rest) else ''
    relh = ('<section class="lg-rel" aria-labelledby="related-h"><h2 id="related-h">Related guides</h2><ul>'
            + ''.join(f'<li><a href="{h}"><span class="lg-rel-t">{t}</span><span aria-hidden="true">→</span></a></li>' for h, t in rel_items) + '</ul></section>') if rel_items else ''
    srch = ''
    if src_sec:
        ol = re.search(r'<ol.*?</ol>', src_sec, re.S).group(0)
        srch = (f'<section class="lg-src" id="sources" aria-labelledby="sources-h"><details><summary><h2 id="sources-h">Sources</h2><span class="lg-src-n">{nsrc}</span>'
                '<span class="lg-src-s">Every number in the text links here</span></summary>' + ol + '</details></section>')
    ed = (f'<p class="lg-ed">Written and checked by the <a href="/about/">Peptide Chooser editorial team</a>. Checked {date}. '
          'We cite official sources and our own seller data, and we do not give doses. '
          'We use AI tools to help draft and edit; every fact comes from our data or a source we link. <a href="/how-we-rate/#how-we-write">How we write</a></p>')
    side_toc = (f'<nav class="lg-toc-side" aria-label="On this page"><h2 class="lg-side-h">On this page</h2><ul>' + ''.join(f'<li><a href="#{i}">{H.escape(t)}</a></li>' for i, t in toc) + '</ul></nav>') if len(toc) > 2 else ''
    side = f'<aside class="lg-side">{side_toc}{facts}</aside>' if (side_toc or facts) else ''
    # the side column stands beside the text only: a full-width part (the "Where to buy" table) closes the grid before it
    cut = body.find('<div class="pv-gtable')
    b1, b2 = (body[:cut], body[cut:]) if cut >= 0 else (body, '')
    grid = (f'<div class="lg-grid"><div class="lg-main">{top}<div class="prose lg-body">{b1}</div></div>{side}</div>' if side
            else f'{top}<div class="prose lg-body">{b1}</div>')
    rest = f'<div class="prose lg-body lg-wide">{b2}</div>' if b2 else ''
    newA = (f'<article class="page guide lg2"><div class="wrap lg-wrap">{grid}{rest}{nexth}{faq}{relh}{srch}{ed}</div></article>')
    s = s[:m0] + newA + s[m1:]
    # sources open themselves when someone follows a number
    if 'lg-src-open' not in s:
        s = s.replace('</body>', '<script id="lg-src-open">(function(){function o(){if(/^#src-/.test(location.hash)){var d=document.querySelector(".lg-src details");if(d)d.open=true;var t=document.querySelector(location.hash);if(t)t.scrollIntoView({block:"center"});}}window.addEventListener("hashchange",o);function side(e){var a=e.target.closest&&e.target.closest(".lg-ref .tt");if(a){var r=a.getBoundingClientRect(),w=Math.min(280,innerWidth-32),x=Math.max(16,Math.min(r.left,innerWidth-16-w));a.style.setProperty("--tl",(x-r.left)+"px");}}document.addEventListener("mouseover",side);document.addEventListener("focusin",side);document.addEventListener("click",function(e){var a=e.target.closest&&e.target.closest("a.ref");if(a){var d=document.querySelector(".lg-src details");if(d)d.open=true;}});o();})();</script>\n</body>', 1)
    if "/assets/preview.css" not in s: s = s.replace("</head>", "<link rel=\"stylesheet\" href=\"/assets/preview.css?v=c1\">\n</head>", 1)
    open(f, 'w', encoding='utf-8').write(s); done += 1
print('learn guides on the template:', done)
