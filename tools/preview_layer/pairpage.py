# One comparison page design for every peptide pair (/compare/{a}-vs-{b}/), local preview.
# What a visitor wants to know, in this order: which one wins on what, the side-by-side facts, where to get each.
# Explanations sit in hover/tap tips, not in paragraphs. Data: the original pair pages, _peps.json, newpairs data.
import sys, os, re, json, glob, html as H
R = sys.argv[1]; SITE = 'https://peptidechooser.com'
PV = os.path.dirname(os.path.abspath(__file__)); E = H.escape
IT = {x['slug']: x for x in json.load(open(f'{PV}/_peps.json'))['items']}
NP = json.load(open(f'{PV}/_newpairs_full.json'))
def tx(h): return re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', ' ', h or ''))).strip()
def num(t):
    m = re.search(r'\$([\d,]+(?:\.\d+)?)', t or ''); return float(m.group(1).replace(',', '')) if m else None
CHIP = {'ok': 'chip-ok', 'warn': 'chip-warn', 'info': 'chip-info'}
def tip(t): return f'<span class="tt tt-i" tabindex="0" role="note" aria-label="{E(t, quote=True)}" data-tt="{E(t, quote=True)}">i</span>'
CHEV = '<span class="fq-ic" aria-hidden="true"><svg width="14" height="14" viewBox="0 0 14 14"><path d="M3 5l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span>'
GOALN = {"hair": "Hair loss", "skin": "Skin", "weight-loss": "Weight loss", "muscle": "Muscle", "recovery": "Healing", "libido": "Sex drive", "longevity": "Longevity",
         "growth-hormone": "Growth hormone", "sleep": "Sleep", "energy": "Energy", "testosterone": "Testosterone"}
TIPS = {
 'status': 'FDA approved: a product passed FDA review for a stated use. Pharmacy-made: a licensed pharmacy may make it for one patient on a prescription. Not approved: no approved product; often sold as research-use vials.',
 'use': 'What it is approved for, or what it is sold for when there is no approval, and what the evidence in people shows.',
 'forms': 'The forms sold by the clinics and shops we track, plus the form of any approved product.',
 'clinic': 'The cheapest monthly plan at the online clinics we track, membership included when shown. A doctor prescribes it.',
 'ncl': 'How many of the online clinics we track prescribe it.',
 'shop': 'The lowest price per mg at research-use shops. Their vials are labelled for lab use, not for people.',
 'letters': 'FDA warning letters we track that name this substance. The letters are about sellers and their advertising, not about the medicine itself.',
 'trial': 'The result of a trial that tested the two against each other in people.'}

# side effects: the "most common adverse reactions" line of each FDA label (highlights)
GI = ['nausea', 'diarrhea', 'vomiting', 'constipation', 'abdominal pain']
SE = {
 'wegovy': (['nausea', 'diarrhea', 'vomiting', 'constipation', 'abdominal pain', 'headache', 'fatigue', 'dyspepsia', 'dizziness', 'abdominal distension', 'eructation', 'flatulence', 'gastroenteritis', 'GERD', 'hair loss'], 'lbl_wegovy', 'Wegovy'),
 'zepbound': (['nausea', 'diarrhea', 'vomiting', 'constipation', 'abdominal pain', 'dyspepsia', 'injection site reactions', 'fatigue', 'hypersensitivity reactions', 'eructation', 'hair loss', 'GERD'], 'lbl_zepbound', 'Zepbound'),
 'mounjaro': (['nausea', 'diarrhea', 'decreased appetite', 'vomiting', 'constipation', 'dyspepsia', 'abdominal pain'], 'lbl_mounjaro', 'Mounjaro'),
 'ozempic': (['nausea', 'vomiting', 'diarrhea', 'abdominal pain', 'constipation'], 'lbl_ozempic', 'Ozempic'),
 'rybelsus': (['nausea', 'abdominal pain', 'diarrhea', 'decreased appetite', 'vomiting', 'constipation'], 'lbl_rybelsus', 'Rybelsus'),
 'liraglutide': (['nausea', 'diarrhea', 'constipation', 'vomiting', 'injection site reactions', 'headache', 'hypoglycemia', 'dyspepsia', 'fatigue', 'dizziness', 'abdominal pain'], 'lbl_saxenda', 'Saxenda'),
 'tesamorelin': (['joint pain', 'injection site redness', 'injection site itching', 'pain in arms or legs', 'swelling in the legs', 'muscle pain'], 'lbl_egrifta', 'Egrifta'),
 'bremelanotide': (['nausea', 'flushing', 'injection site reactions', 'headache', 'vomiting'], 'lbl_vyleesi', 'Vyleesi'),
 'foundayo': (['nausea', 'constipation', 'diarrhea', 'vomiting', 'dyspepsia', 'abdominal pain', 'headache', 'abdominal distension', 'fatigue', 'eructation', 'GERD', 'flatulence', 'hair loss'], 'lbl_foundayo', 'Foundayo'),
}
SE['orforglipron'] = SE['foundayo']; SE['semaglutide'] = SE['wegovy']; SE['tirzepatide'] = SE['zepbound']; SE['wegovy-pill'] = SE['wegovy']
BOXED = {k: 'Thyroid C-cell tumors' for k in ['wegovy', 'wegovy-pill', 'zepbound', 'mounjaro', 'ozempic', 'rybelsus', 'liraglutide', 'semaglutide', 'tirzepatide', 'foundayo', 'orforglipron']}
SAME = {'mounjaro-vs-zepbound': ('Is Mounjaro the same as Zepbound?', 'Same medicine', 'Both are tirzepatide from Eli Lilly, approved for different uses', 'zep'),
        'ozempic-vs-wegovy': ('Is Ozempic the same as Wegovy?', 'Same medicine', 'Both are semaglutide from Novo Nordisk, approved for different uses', 'drugsfda'),
        'foundayo-vs-wegovy-pill': ('Is Foundayo a peptide?', 'No', 'Orforglipron is a small molecule; the Wegovy pill is semaglutide, a peptide', 'foundayo_price'),
        'rybelsus-vs-ozempic': ('Is Rybelsus the same as Ozempic?', 'Same medicine', 'Both are semaglutide: Rybelsus a daily pill, Ozempic a weekly shot', 'drugsfda')}
SWITCH = {'semaglutide-vs-tirzepatide': ('Can I switch from semaglutide to tirzepatide?', 'Yes, but only through your prescriber, with a new prescription. Each medicine has its own dose steps on its FDA label, so your prescriber decides where you start. Do not take the two together: the labels say not to combine them with another GLP-1 medicine.{s:lbl_zepbound}')}
TITLES = {'semaglutide-vs-tirzepatide': ('Semaglutide vs Tirzepatide: Results, Side Effects and Price (2026)',
          'Tirzepatide led to more weight loss than semaglutide in a head-to-head trial. Compare FDA status, side effects from the labels, switching and clinic prices.')}
# ---------- 1. facts per substance, read from the original pair pages ----------
D = {}
ORIG = []
for f in sorted(glob.glob(f'{R}/compare/*-vs-*/index.html')):
    s = open(f, encoding='utf-8').read()
    if '<table class="cmp">' not in s or 'Moved</title>' in s[:300]: continue
    slug = f.split('/')[-2]
    t = s[s.find('<table class="cmp">'):s.find('</table>', s.find('<table class="cmp">'))]
    heads = re.findall(r'<th scope="col"><a class="name" href="/peptides/([^/]+)/">', t)
    if len(heads) != 2 or not all(h in IT for h in heads): continue
    ORIG.append((slug, heads[0], heads[1], s))
    rows = {tx(k): (a, b) for k, a, b in re.findall(r'<tr><th scope="row">(.*?)</th><td>(.*?)</td><td>(.*?)</td></tr>', t, re.S)}
    for i, sl in enumerate(heads):
        d = D.setdefault(sl, {})
        g = lambda k: rows[k][i] if k in rows else ''
        st = g('FDA status')
        if st:
            note = tx(re.sub(r'<a .*?</a>', '', re.sub(r'<span class="chip[^"]*">.*?</span>', '', st, count=1), flags=re.S))
            note = re.sub(r'\s*,\s*[A-Z][a-z]{2} \d+, \d{4}\s*$', '', note).replace(' .', '.').strip(' ,')
            d['stnote'] = '' if note.lower().startswith('an fda-approved product exists') else note
            m = re.search(r'href="(https?://[^"]+)"', st); d['fdasrc'] = H.unescape(m.group(1)) if m else d.get('fdasrc', '')
        if g('Lowest price at shops'): d['shop'] = tx(g('Lowest price at shops'))
        if g('Clinic plans from'): d['clinic'] = tx(g('Clinic plans from')).replace(' ,', ',')
        if g('Forms sold'): d['forms'] = tx(g('Forms sold'))
        if g('What the goal page says'): d['says'] = tx(g('What the goal page says'))
        if g('Guides') and 'No guide' not in g('Guides'): d['guides'] = re.findall(r'<a href="(/learn/[^"]+)">(.*?)</a>', g('Guides'))
    lt = re.search(r'FDA warning letters we track:(.*?)</p>', s, re.S)
    if lt:
        for n, nm_ in re.findall(r'>(\d+) letters?</a>\s*names?\s*([^,.]+)', lt.group(1)):
            for sl in heads:
                if IT[sl]['name'].lower().startswith(tx(nm_).lower()[:6]): D[sl]['letters'] = int(n)
# brands and newpair substances
for k, x in NP['P'].items():
    d = D.setdefault(k, {})
    d.setdefault('brand', k not in IT)
    d['np'] = x
# ---------- 1b. clinic plans per substance, from each peptide page's price table ----------
PLANS = {}
def plans(sl):
    if sl in PLANS: return PLANS[sl]
    f = f'{R}/peptides/{sl}/index.html'; out = []
    if os.path.exists(f):
        s_ = open(f, encoding='utf-8').read(); i = s_.find('id="sold"'); t = s_[i:s_.find('</table>', i)] if i > 0 else ''
        for row in re.findall(r'<tr data-s="[^"]*" data-clinic="([^"]+)">(.*?)</tr>', t, re.S):
            cl, h = row
            nm_ = tx((re.search(r'<td><a class="name"[^>]*>(.*?)</a></td>', h) or [None, cl])[1])
            plan = H.unescape((re.search(r'class="plan-cut" title="([^"]+)"', h) or [None, ''])[1])
            pm = [num(x) for x in re.findall(r'<span class="num">([^<]+)</span>', h)]
            out_ = (re.search(r'href="(/out/[^"]+)"', h) or [None, ''])[1]
            if pm and pm[-1]: out.append(dict(cl=cl, name=re.sub(r'\s*\(.*?\)', '', nm_), plan=plan, price=pm[-1], out=out_))
    PLANS[sl] = out; return out
def partner(ing_sl, brand=None):
    rows = [r for r in plans(ing_sl) if not brand or brand.lower() in r['plan'].lower()]
    paid = sorted([r for r in rows if r['out']], key=lambda r: r['price'])
    return (paid[0] if paid else None), len({r['cl'] for r in rows})
# ---------- 2. one record per item, the same shape for brands and substances ----------
def cheapest(ing_sl, brand=None):
    rows = [r for r in plans(ing_sl) if not brand or brand.lower() in r['plan'].lower()] if ing_sl else []
    return min(rows, key=lambda r: r['price']) if rows else None
def fix_from(r_, ing_sl, brand=None):
    m = cheapest(ing_sl, brand)
    if m and (not r_['cfrom'] or m['price'] < (num(r_['cfrom']) or 1e9)):
        r_['cfrom'] = f'${m["price"]:,.0f}/mo'; r_['cwho'] = f'{m["name"]}, {m["plan"]}'
    return r_
def item(k):
    d = D.get(k, {}); x = IT.get(k); npx = d.get('np')
    if x and not d.get('brand'):
        s0 = (x['st'][-1] if k == 'ghk-cu' else x['st'][0])
        clinic = d.get('clinic', '')
        cfrom = (re.match(r'(\$[\d,.]+/mo)', clinic) or [None, ''])[1] if clinic else ((x['price'][0] + '/mo') if x.get('price') else '')
        cwho = clinic.replace(cfrom, '').strip(' ,') if clinic else ''
        shop = d.get('shop', '')
        return fix_from(dict(k=k, name=x['name'], sub=x['alias'] or ', '.join(GOALN.get(g, g) for g in x['goals'][:2]), st=s0[0], stl=s0[1], stnote=d.get('stnote') or s0[2],
                    use=(npx or {}).get('use') or d.get('says') or ', '.join(x['extra']) or 'Not listed', use_is_label=bool((npx or {}).get('use')), how=(npx or {}).get('how') or d.get('forms', '') or ', '.join(x['forms']),
                    cfrom=cfrom, cwho=cwho, ncl=x.get('ncl', 0), shop=(re.match(r'(\$[\d.,]+/mg)', shop) or [None, ''])[1], shopn=shop.split('lowest of ')[-1] if 'lowest of' in shop else '',
                    letters=d.get('letters'), href=f'/peptides/{k}/', buy=f'/peptides/{k}/#sold', fdasrc=d.get('fdasrc', ''), guides=d.get('guides', []), pt=partner(k)), k)
    p = npx
    r_ = dict(k=k, name=p['name'], sub=f'{p["ing"]} · {p["maker"]}' if p.get('maker') else p['ing'], st=p['st'][0], stl=p['st'][1], stnote='',
                use=re.sub(r'\{s:\w+\}', '', p['use']), use_is_label=True, how=p['how'], cfrom=p['price'], cwho=p['price_note'], ncl=p['clinics'], shop='', shopn='', letters=None,
                href=f'/peptides/{p["ing_sl"]}/' if p['ing_sl'] else '/weight-loss/pills/', buy=f'/peptides/{p["ing_sl"]}/?plan={k}#sold' if p['ing_sl'] else '/weight-loss/pills/', fdasrc='', guides=[],
                pt=partner(p['ing_sl'], p['name']) if p['ing_sl'] else (None, 0), nocl=not p['ing_sl'])
    if r_['pt'][1]: r_['ncl'] = r_['pt'][1]
    if p['ing_sl']: fix_from(r_, p['ing_sl'], p['name'])
    return r_
# ---------- 3. who wins on what ----------
def wins(A, B, extra):
    out = []
    ka, kb = A['st'], B['st']
    if (ka == 'ok') != (kb == 'ok'):
        w = A if ka == 'ok' else B; out.append(('fda', 'FDA approved', w['name'], f'{w["name"]} has an approved product; {(B if w is A else A)["name"]} does not'))
    elif ka == kb == 'ok': out.append(('fda', 'FDA approved', 'Both', 'Both have an FDA-approved product'))
    else: out.append(('fda', 'FDA approved', 'Neither', 'Neither has an FDA-approved product'))
    if extra: out.append(('trial', extra[0], extra[1], extra[2]))
    pa, pb = num(A['cfrom']), num(B['cfrom'])
    if pa and pb and pa != pb:
        w, l = (A, B) if pa < pb else (B, A); out.append(('price', 'Cheaper at online clinics', w['name'], f'From {w["cfrom"]} against {l["cfrom"]}'))
    elif pa and not pb: out.append(('price', 'Sold by online clinics', A['name'], f'From {A["cfrom"]}; {B["name"]} is not sold by the clinics we track'))
    elif pb and not pa: out.append(('price', 'Sold by online clinics', B['name'], f'From {B["cfrom"]}; {A["name"]} is not sold by the clinics we track'))
    if A['ncl'] is not None and B['ncl'] is not None and A['ncl'] != B['ncl'] and (A['ncl'] or B['ncl']) and len(out) < 4:
        w, l = (A, B) if A['ncl'] > B['ncl'] else (B, A); out.append(('clinics', 'Easier to get', w['name'], f'{w["ncl"]} clinics prescribe it, against {l["ncl"]}'))
    la, lb = A['letters'], B['letters']
    if la is not None and lb is not None and la != lb and len(out) < 4:
        w, l = (A, B) if la < lb else (B, A); out.append(('letters', 'Fewer FDA warning letters', w['name'], f'{w["letters"]} letter{"s" if w["letters"] != 1 else ""} against {l["letters"]}'))
    return out[:4]
TRIAL = {
 'semaglutide-vs-tirzepatide': ('More weight loss in a head-to-head trial', 'Tirzepatide', '20.2% of body weight against 13.7% after 72 weeks (SURMOUNT-5)'),
 'wegovy-vs-zepbound': ('More weight loss in a head-to-head trial', 'Zepbound', '20.2% of body weight against 13.7% after 72 weeks (SURMOUNT-5)'),
 'ozempic-vs-mounjaro': ('Bigger drop in blood sugar and weight', 'Mounjaro', 'In a head-to-head trial in type 2 diabetes (SURPASS-2)')}
TRIAL_SRC = {'semaglutide-vs-tirzepatide': 'surmount5', 'wegovy-vs-zepbound': 'surmount5', 'ozempic-vs-mounjaro': 'surpass2'}
WIC = {'fda': '<path d="M12 3l8 3v6c0 4.5-3.4 8-8 9-4.6-1-8-4.5-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>', 'trial': '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
       'price': '<path d="M4 12l8-8h8v8l-8 8z"/><circle cx="16" cy="8" r="1.4"/>', 'clinics': '<rect x="3" y="5" width="18" height="15" rx="2"/><path d="M12 9v7M8.5 12.5h7"/>', 'letters': '<path d="M4 5h16v14H4z"/><path d="M4 6l8 6 8-6"/>'}
# ---------- 4. the page ----------
def av(it, cls=''):
    n = it['name']; t = n.split('-')[0][:4] if '-' in n and len(n.split('-')[0]) <= 4 else re.sub(r'[^A-Za-z0-9+]', '', n.split()[0])[:2]
    return f'<span class="cv-av {cls}" aria-hidden="true">{E(t)}</span>'
def chip(it): return f'<span class="chip {CHIP.get(it["st"], "chip-neutral")}">{E(it["stl"])}</span>'
def card(it, side):
    pt, nall = it.get('pt') or (None, 0)
    nall = max(nall, it.get('ncl') or 0)
    if it.get('nocl'):
        price = f'<p class="cv-p"><b class="tt" tabindex="0" data-tt="Self-pay price from {E(it["sub"].split(" · ")[-1])}, lowest dose. Not sold by the online clinics we track.">{E(it["cfrom"])}</b></p>'
        act = f'<a class="btn btn-line cv-go" href="/weight-loss/pills/">Compare GLP-1 pills</a>'
        return (f'<div class="cv-card cv-{side}">{av(it, "cv-av-" + side)}<h2 class="cv-n">{E(it["name"])}</h2><p class="cv-s">{E(it["sub"]) or "&nbsp;"}</p>'
                f'{chip(it)}{price}{act}</div>')
    if pt:
        price = f'<p class="cv-p"><b class="tt" tabindex="0" data-tt="Cheapest monthly plan at the online clinics we track, checked Nov 21, 2026. A doctor prescribes it.">{E(it["cfrom"] or "$%g/mo" % pt["price"])}</b></p>'
        act = (f'<a class="btn btn-action cv-go" href="{pt["out"]}" target="_blank" rel="sponsored noopener" data-ev="paid_link_click" data-ev-seller="{pt["cl"]}" data-ev-placement="compare card">'
               f'Get {E(it["name"])} at {E(pt["name"])}<span class="cv-go-p"> · ${pt["price"]:,.0f}/mo</span></a>'
               + (f'<a class="cv-all-l" href="{it["buy"]}">All {nall} clinic{"s" if nall != 1 else ""} with {E(it["name"])} <span aria-hidden="true">→</span></a>' if nall > 1 else '')
               + '<span class="cv-paid">Paid link</span>')
        return (f'<div class="cv-card cv-{side}">{av(it, "cv-av-" + side)}<h2 class="cv-n"><a href="{it["href"]}">{E(it["name"])}</a></h2><p class="cv-s">{E(it["sub"]) or "&nbsp;"}</p>'
                f'{chip(it)}{price}{act}</div>')
    if it['cfrom']:
        act = f'<a class="btn btn-action cv-go" href="{it["buy"]}">See clinics<span class="cv-go-n"> for {E(it["name"])}</span></a>'
        price = f'<p class="cv-p"><b class="tt" tabindex="0" data-tt="Cheapest monthly plan at the online clinics we track, checked Nov 21, 2026. A doctor prescribes it.">{E(it["cfrom"])}</b></p>'
    else:
        act = f'<a class="btn btn-line cv-go" href="{it["href"]}">About {E(it["name"])}</a>'
        price = '<p class="cv-p cv-p-none"><b class="tt" tabindex="0" data-tt="None of the online clinics we track sell it.">Not sold</b></p>'
    return (f'<div class="cv-card cv-{side}">{av(it, "cv-av-" + side)}<h2 class="cv-n"><a href="{it["href"]}">{E(it["name"])}</a></h2><p class="cv-s">{E(it["sub"]) or "&nbsp;"}</p>'
            f'{chip(it)}{price}{act}</div>')
def _forms(it):
    fs = [f.strip() for f in (it['how'] or '').split(',') if f.strip()]
    return fs if fs and all(len(f) <= 14 and ' ' not in f for f in fs) else []
def tw(A, B, key):
    """winner key and the difference line for numeric rows"""
    if key == 'clinic':
        a, b = num(A['cfrom']), num(B['cfrom'])
        if a and b and a != b: w = A if a < b else B; return w['k'], f'${abs(round(a - b)):,}/mo less'
        if a and not b: return A['k'], 'Only one sold by clinics'
        if b and not a: return B['k'], 'Only one sold by clinics'
    if key == 'ncl' and A['ncl'] is not None and B['ncl'] is not None:
        a, b = A['ncl'] or 0, B['ncl'] or 0
        if a != b: w = A if a > b else B; d = abs(a - b); return w['k'], f'{d} more clinic{"s" if d != 1 else ""}'
    if key == 'letters' and A['letters'] is not None and B['letters'] is not None and A['letters'] != B['letters']:
        w = A if A['letters'] < B['letters'] else B; d = abs(A['letters'] - B['letters']); return w['k'], f'{d} fewer letter{"s" if d != 1 else ""}'
    if key == 'status' and (A['st'] == 'ok') != (B['st'] == 'ok'):
        return (A if A['st'] == 'ok' else B)['k'], 'FDA approved'
    return None, ''
def bar(v, mx):
    return f'<span class="cv-bar" aria-hidden="true"><i style="width:{max(4, round(100 * v / mx)) if v else 0}%"></i></span>' if mx else ''
def cell(it, key, win, diff='', other=None, mx=0, raw=False):
    w = ' class="cv-win"' if win == it['k'] else ''
    if key == 'status': v = (f'<span class="chip {CHIP.get(it["st"], "chip-neutral")} tt" tabindex="0" data-tt="{E(it["stnote"], quote=True)}">{E(it["stl"])}</span>' if it['stnote'] else chip(it))
    elif key == 'use': v = E(re.sub(r'(\d) %', r'\1%', it['use']))
    elif key == 'forms' and not _forms(it): v = E(it['how'] or 'Not listed')
    elif key == 'forms':
        mine, oth = _forms(it), set(_forms(other)) if other else set()
        v = ''.join(f'<span class="cv-f{" cv-f-only" if oth and f not in oth else ""}">{E(f)}</span>' for f in mine) or '<span class="cv-na">Not listed</span>'
        only = [f for f in mine if f not in oth] if oth else []
        if only and other: v += f'<small class="cv-only">Only {E(it["name"])}: {E(", ".join(only))}</small>'
        v = f'<span class="cv-fs">{v}</span>' if mine else v
    elif key == 'clinic': v = (f'<b>{E(it["cfrom"])}</b>{bar(num(it["cfrom"]), mx)}' + (f'<small>{E(re.sub(r"\s*\(.*?\)", "", it["cwho"]))}</small>' if it['cwho'] else '')) if it['cfrom'] else '<span class="cv-na">Not sold</span>'
    elif key == 'ncl': v = f'<b>{it["ncl"]}</b>{bar(it["ncl"], mx)}' if it['ncl'] else '<span class="cv-na">None</span>'
    elif key == 'shop': v = (f'<b>{E(it["shop"])}</b>' + (f'<small>lowest of {E(it["shopn"])}</small>' if it['shopn'] else '')) if it['shop'] else '<span class="cv-na">Not listed</span>'
    elif key == 'letters': v = f'<b>{it["letters"]}</b>{bar(it["letters"], mx)}' if it['letters'] is not None else '<span class="cv-na">Not listed</span>'
    else: v = key
    tag = f'<span class="cv-tag"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>{E(diff or "Better")}</span>' if win == it['k'] else ''
    if raw: return v + (f'<span class="mx-d"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>{E(diff or "Better")}</span>' if win == it['k'] else '')
    return f'<td{w}>{v}{tag}</td>'
def same_val(key, it):
    if key == 'forms': return ('<span class="cv-fs">' + ''.join(f'<span class="cv-f">{E(f)}</span>' for f in _forms(it)) + '</span>') if _forms(it) else E(it['how'])
    return cell(it, key, None, raw=True)
def same_cell(key, it):
    if key == 'status': v = cell(it, 'status', None)[4:-5]
    elif key == 'forms': v = ('<span class="cv-fs">' + ''.join(f'<span class="cv-f">{E(f)}</span>' for f in _forms(it)) + '</span>') if _forms(it) else E(it['how'])
    else: v = cell(it, key, None)[4:-5]
    return f'<td colspan="2" class="cv-same"><span class="cv-same-l">Same for both</span>{v}</td>'
def build(slug, A, B, extra_rows=(), short=None, faq_extra=(), srcs_extra=(), keep_title=None):
    url = f'/compare/{slug}/'
    trial = TRIAL.get(slug)
    W = wins(A, B, trial)
    nm = {A['name']: A['k'], B['name']: B['k']}
    win_of = {w[0]: nm.get(w[2]) for w in W}
    used = []
    def ref(k):
        if k not in used: used.append(k)
        n = used.index(k) + 1; return f' <a class="ref" href="#src-{n}" data-n="{n}">Source</a>'
    QL = {'fda': 'FDA approved?', 'trial': 'Which works better?', 'price': 'Which is cheaper?', 'clinics': 'Easier to get?', 'letters': 'Fewer FDA warning letters?'}
    def qsub(w):
        if w[0] == 'price':
            a_, b_ = num(A['cfrom']), num(B['cfrom'])
            if a_ and b_:
                wi, lo = (A, B) if a_ < b_ else (B, A)
                return f'{E(wi["cfrom"])} vs {E(lo["cfrom"])} · <span class="qd">${abs(round(a_ - b_)):,}/mo less</span>'
        if w[0] == 'clinics':
            wi, lo = (A, B) if (A['ncl'] or 0) > (B['ncl'] or 0) else (B, A)
            return f'{wi["ncl"]} clinics vs {lo["ncl"]} · <span class="qd">{wi["ncl"] - lo["ncl"]} more</span>'
        if w[0] == 'letters':
            wi, lo = (A, B) if A['letters'] < B['letters'] else (B, A)
            return f'{wi["letters"]} vs {lo["letters"]} letters · <span class="qd">{lo["letters"] - wi["letters"]} fewer</span>'
        if w[0] == 'fda' and w[2] in ('Both', 'Neither'): return ''
        return E(w[3]) + (ref(TRIAL_SRC[slug]) if w[0] == 'trial' else '')
    wcards = ''.join(f'<li class="cv-w cv-q{" cv-q-tie" if w[2] in ("Both", "Neither") else ""}"><span class="cv-wk">{E(QL.get(w[0], w[1]))}</span>'
                     f'<b class="cv-wv">{E(w[2])}</b><span class="cv-wn">{qsub(w)}</span></li>' for w in W)
    if slug in SAME:
        q_, a_, n_, sk_ = SAME[slug]
        wcards = f'<li class="cv-w cv-q cv-q-same"><span class="cv-wk">{E(q_)}</span><b class="cv-wv">{E(a_)}</b><span class="cv-wn">{E(n_)}{ref(sk_)}</span></li>' + ''.join(re.findall(r'<li class="cv-w.*?</li>', wcards)[:3])
    groups = [('The basics', [('FDA status', 'status', 'status'), ('Approved for' if (A.get('use_is_label') or B.get('use_is_label')) else 'What it does', 'use', 'use'), ('How you take it', 'forms', 'forms')]),
              ('Price and where to get it', [('Online clinics from', 'clinic', 'clinic'), ('Clinics that prescribe it', 'ncl', 'ncl')]
               + ([('Research-use shops from', 'shop', 'shop')] if A['shop'] or B['shop'] else [])
               + ([('FDA warning letters', 'letters', 'letters')] if A['letters'] is not None or B['letters'] is not None else []))]
    rowmap = {'clinic': win_of.get('price'), 'ncl': win_of.get('clinics'), 'letters': win_of.get('letters'), 'status': win_of.get('fda')}
    body = ''
    for gname, rows in groups:
        body += f'<tr class="cv-gr"><th colspan="3" scope="colgroup">{E(gname)}</th></tr>'
        for label, key, tk in rows:
            same = ((key == 'status' and A['stl'] == B['stl']) or (key == 'forms' and ((_forms(A) and sorted(_forms(A)) == sorted(_forms(B))) or (A['how'] and A['how'] == B['how'])))
                    or (key == 'use' and A['use'] and A['use'] == B['use']) or (key in ('ncl', 'letters') and A[key] is not None and A[key] == B[key]))
            if same:
                body += f'<tr class="cv-r-same"><th scope="row">{E(label)}{tip(TIPS[tk])}</th>{same_cell(key, A)}</tr>'; continue
            wk, diff = tw(A, B, key)
            mx = {'clinic': max(num(A['cfrom']) or 0, num(B['cfrom']) or 0), 'ncl': max(A['ncl'] or 0, B['ncl'] or 0), 'letters': max(A['letters'] or 0, B['letters'] or 0)}.get(key, 0)
            body += f'<tr{" class=cv-r-diff" if wk else ""}><th scope="row">{E(label)}{tip(TIPS[tk])}</th>{cell(A, key, wk, diff, B, mx)}{cell(B, key, wk, diff, A, mx)}</tr>'
        if gname == 'The basics':
            body += '<tr class="cv-soon"><th scope="row">Side effects' + tip('From each FDA label, with the source.') + '</th><td colspan="2" class="cv-same"><span class="cv-na">Not listed yet</span></td></tr>'
            for k, x, y in extra_rows:
                xs = re.sub(r'\{s:(\w+)\}', lambda m: ref(m.group(1)), x); ys = re.sub(r'\{s:(\w+)\}', lambda m: ref(m.group(1)), y)
                cw = ['', '']; tg = ['', '']
                if 'head' in k.lower() and trial:
                    pa_, pb_ = re.search(r'([\d.]+)%', x), re.search(r'([\d.]+)%', y)
                    wi = 0 if trial[1] == A['name'] else 1 if trial[1] == B['name'] else -1
                    if wi >= 0:
                        d = f'{abs(float(pa_.group(1)) - float(pb_.group(1))):.1f} points more lost' if pa_ and pb_ else 'Better result'
                        cw[wi] = ' class="cv-win"'; tg[wi] = f'<span class="cv-tag"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>{d}</span>'
                body += f'<tr><th scope="row">{E(k)}{tip(TIPS["trial"]) if "head" in k.lower() else ""}</th><td{cw[0]}>{xs}{tg[0]}</td><td{cw[1]}>{ys}{tg[1]}</td></tr>'
    thead = (f'<thead><tr><td></td><th scope="col" class="cv-ca">{av(A, "cv-av-a")}<a href="{A["href"]}">{E(A["name"])}</a></th><th scope="col" class="cv-cb"><span class="cv-vs" aria-hidden="true">vs</span>{av(B, "cv-av-b")}<a href="{B["href"]}">{E(B["name"])}</a></th></tr></thead>')
    def fbtn(it):
        if it.get('nocl'): return '<a class="btn btn-line btn-sm" href="/weight-loss/pills/">Compare GLP-1 pills</a>'
        pt = (it.get('pt') or (None, 0))[0]
        if pt: return f'<a class="btn btn-action btn-sm" href="{pt["out"]}" target="_blank" rel="sponsored noopener">Get it at {E(pt["name"])}</a>'
        if it['cfrom']: return f'<a class="btn btn-action btn-sm" href="{it["buy"]}">See clinics</a>'
        return f'<a class="btn btn-line btn-sm" href="{it["href"]}">About {E(it["name"])}</a>'
    foot = f'<tfoot><tr><td></td><td>{fbtn(A)}</td><td>{fbtn(B)}</td></tr></tfoot>'
    _unused = (f'<tfoot><tr><td></td><td>{"<a class=\"btn btn-action btn-sm\" href=\"" + A["buy"] + "\">See clinics</a>" if A["cfrom"] else "<a class=\"btn btn-line btn-sm\" href=\"" + A["href"] + "\">About " + E(A["name"]) + "</a>"}</td>'
            f'<td>{"<a class=\"btn btn-action btn-sm\" href=\"" + B["buy"] + "\">See clinics</a>" if B["cfrom"] else "<a class=\"btn btn-line btn-sm\" href=\"" + B["href"] + "\">About " + E(B["name"]) + "</a>"}</td></tr></tfoot>')
    CK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    def short_n(it): return it['name'] if len(it['name']) <= 11 else it['name'][:4]
    def dpill(txt, kind, who=''):
        if kind == 'w' and who: return f'<span class="sdw sdw-{"a" if who == A["name"] else "b"}"><span class="sdw-n">{E(who)}</span><span class="sdw-d">{CK}{txt}</span></span>'
        return f'<span class="sd sd-{kind}">{txt}</span>'
    def val(it, key, win):
        if key == 'clinic': v = (f'<b>{E(it["cfrom"])}</b>' + (f'<small>{E(re.sub(r"\s*\(.*?\)", "", it["cwho"]))}</small>' if it['cwho'] else '')) if it['cfrom'] else '<span class="cv-na">Not sold</span>'
        elif key == 'ncl': v = f'<b>{it["ncl"] or 0}</b>' if it['ncl'] is not None else '<span class="cv-na">Not tracked</span>'
        elif key == 'letters': v = f'<b>{it["letters"]}</b>' if it['letters'] is not None else '<span class="cv-na">Not listed</span>'
        elif key == 'shop': v = (f'<b>{E(it["shop"])}</b>' + (f'<small>lowest of {E(it["shopn"])}</small>' if it['shopn'] else '')) if it['shop'] else '<span class="cv-na">Not listed</span>'
        elif key == 'forms':
            v = ('<span class="cv-fs">' + ''.join(f'<span class="cv-f">{E(f)}</span>' for f in _forms(it)) + '</span>') if _forms(it) else E(it['how'] or 'Not listed')
        elif key == 'status': v = (f'<span class="chip {CHIP.get(it["st"], "chip-neutral")} tt" tabindex="0" data-tt="{E(it["stnote"], quote=True)}">{E(it["stl"])}</span>' if it['stnote'] else chip(it))
        elif key == 'use': v = E(re.sub(r'(\d) %', r'\1%', it['use']))
        else: v = key
        return f'<td class="sv{" sv-w" if win else ""}" data-n="{E(it["name"])}">{v}</td>'
    srows = ''
    for gname, rows in groups:
        srows += f'<tr class="sg"><th scope="rowgroup">{E(gname)}</th><td class="sv"></td><td class="sv"></td><td class="sdc"></td></tr>'
        for label, key, tk in rows:
            same = ((key == 'status' and A['stl'] == B['stl']) or (key == 'forms' and ((_forms(A) and sorted(_forms(A)) == sorted(_forms(B))) or (A['how'] and A['how'] == B['how'])))
                    or (key == 'use' and A['use'] and A['use'] == B['use']) or (key in ('ncl', 'letters') and A[key] is not None and A[key] == B[key]))
            wk, diff = (None, '') if same else tw(A, B, key)
            if same: d = dpill('Same', 's')
            elif wk: d = dpill(E(diff) if diff != 'FDA approved' else 'Only one approved', 'w', (A if wk == A['k'] else B)['name'])
            elif key == 'forms' and _forms(A) and _forms(B):
                oa = [f for f in _forms(A) if f not in _forms(B)]; ob = [f for f in _forms(B) if f not in _forms(A)]
                d = ''.join(f'<span class="sdw sdw-{"a" if it is A else "b"}"><span class="sdw-n">Only {E(it["name"])}</span><span class="sd sd-o">{E(", ".join(o))}</span></span>' for it, o in ((A, oa), (B, ob)) if o) or dpill('Same', 's')
            else: d = '<span class="sd-none">No simple difference</span>'
            srows += f'<tr{" class=s-same" if same else ""}><th scope="row">{E(label)}{tip(TIPS[tk])}</th>{val(A, key, wk == A["k"])}{val(B, key, wk == B["k"])}<td class="sdc">{d}</td></tr>'
        if gname == 'The basics':
            sa, sb = SE.get(A['k']), SE.get(B['k'])
            def sev(it, se, other):
                if not se: return f'<td class="sv" data-n="{E(it["name"])}"><span class="cv-na">No FDA label</span></td>'
                ol = set(other[0]) if other else set()
                ch = ''.join(f'<span class="cv-f{" cv-f-u" if other and x not in ol else ""}">{E(x)}</span>' for x in se[0][:8])
                more = f'<small>+{len(se[0]) - 8} more on the label</small>' if len(se[0]) > 8 else ''
                lbl = f'<small>From the {E(se[2])} label{ref(se[1])}</small>' if se[2].lower() != it['name'].lower() else ref(se[1])
                return f'<td class="sv" data-n="{E(it["name"])}"><span class="cv-fs">{ch}</span>{more}{lbl}</td>'
            if sa or sb:
                if sa and sb:
                    sh = [x for x in sa[0] if x in sb[0]]
                    d = (f'<span class="sdw"><span class="sdw-n">Both</span><span class="sd sd-s">{E(", ".join(sh[:4]))}</span></span>' if sh else '')
                    if sa[0] == sb[0]: d = dpill('Same label', 's')
                else: d = dpill(f'Only {E((A if sa else B)["name"])} has an FDA label', 'o')
                srows += f'<tr><th scope="row">Most common side effects{tip("The most common side effects listed on each FDA label. Ask a doctor or pharmacist about your own risk.")}</th>{sev(A, sa, sb)}{sev(B, sb, sa)}<td class="sdc">{d}</td></tr>'
            else:
                srows += f'<tr class="s-soon"><th scope="row">Side effects{tip("Listed from FDA labels. Neither has an FDA label.")}</th><td class="sv" colspan="2"><span class="cv-na">Neither has an FDA label that lists side effects</span></td><td class="sdc"></td></tr>'
            ba, bb = BOXED.get(A['k']), BOXED.get(B['k'])
            if ba or bb:
                bw = lambda it, b_, se: f'<td class="sv" data-n="{E(it["name"])}">' + (f'<b class="bw">{E(b_)}</b>{ref(se[1]) if se else ""}' if b_ else '<span class="cv-na">None</span>') + '</td>'
                srows += f'<tr{" class=s-same" if ba == bb else ""}><th scope="row">FDA boxed warning{tip("The strongest warning the FDA puts on a label. For GLP-1 medicines it is about thyroid tumors seen in rodents; it is unknown whether they happen in people.")}</th>{bw(A, ba, sa)}{bw(B, bb, sb)}<td class="sdc">{dpill("Same", "s") if ba == bb else dpill("Only " + E((A if ba else B)["name"]), "o")}</td></tr>'
            for k, x, y in extra_rows:
                xs = re.sub(r'\{s:(\w+)\}', lambda m: ref(m.group(1)), x); ys = re.sub(r'\{s:(\w+)\}', lambda m: ref(m.group(1)), y)
                d = '<span class="sd-none">No simple difference</span>'; wa = wb = False
                if 'head' in k.lower() and trial:
                    pa_, pb_ = re.search(r'([\d.]+)%', x), re.search(r'([\d.]+)%', y)
                    wa, wb = trial[1] == A['name'], trial[1] == B['name']
                    if wa or wb:
                        nm_ = short_n(A if wa else B)
                        d = dpill(f'{abs(float(pa_.group(1)) - float(pb_.group(1))):.1f} points more lost' if pa_ and pb_ else 'Better result', 'w', (A if wa else B)['name'])
                srows += (f'<tr><th scope="row">{E(k)}{tip(TIPS["trial"]) if "head" in k.lower() else ""}</th><td class="sv{" sv-w" if wa else ""}" data-n="{E(A["name"])}">{xs}</td>'
                          f'<td class="sv{" sv-w" if wb else ""}" data-n="{E(B["name"])}">{ys}</td><td class="sdc">{d}</td></tr>')
    srows = re.sub(r'(<th scope="row">[^<]*?)(\S+)(<span class="tt tt-i"[^>]*>i</span>)', r'\1<span class="nw">\2\3</span>', srows)
    shead = (f'<thead><tr><td class="s-corner"></td><th scope="col" class="sh-a"><a href="{A["href"]}">{av(A, "cv-av-a")}<span>{E(A["name"])}</span></a></th>'
             f'<th scope="col" class="sh-b"><a href="{B["href"]}">{av(B, "cv-av-b")}<span>{E(B["name"])}</span></a></th><th scope="col" class="sdc">Difference</th></tr></thead>')
    sfoot = f'<tfoot><tr><td class="s-corner"></td><td>{fbtn(A)}</td><td>{fbtn(B)}</td><td class="sdc"></td></tr></tfoot>'
    table = (f'<div class="cv-tw st-w"><table class="st"><caption class="pv-sr">{E(A["name"])} and {E(B["name"])} side by side, with the difference</caption>'
             f'<colgroup><col class="c-l"><col class="c-v"><col class="c-v"><col class="c-d"></colgroup>{shead}<tbody>{srows}</tbody>{sfoot}</table></div>')
    _old_table = f'<div class="cv-tw"><table class="cv-t"><caption class="pv-sr">{E(A["name"])} and {E(B["name"])} side by side</caption>{thead}<tbody>{body}</tbody>{foot}</table></div>'
    # FAQ from facts
    def better():
        parts = []
        for w in W:
            if w[0] == 'fda': parts.append(w[3] + '.')
            elif w[0] == 'trial': parts.append(f'{w[1]}: {w[2]}, {w[3]}.' + ref(TRIAL_SRC[slug]))
            elif w[0] == 'price': parts.append(f'{w[1]}: {w[2]} ({w[3].lower()}).')
        return ' '.join(parts) + ' Which is right for you is a question for a doctor.'
    QS = [(f'Which is better, {A["name"]} or {B["name"]}?', better()),
          (f'Is {A["name"]} or {B["name"]} FDA approved?', f'{A["name"]}: {A["stl"].lower()}. {B["name"]}: {B["stl"].lower()}.' + (ref('fda_a') if False else '')),
          (f'Which is cheaper, {A["name"]} or {B["name"]}?', (f'At the online clinics we track, {A["name"]} starts at {A["cfrom"] or "no price (not sold)"} and {B["name"]} at {B["cfrom"] or "no price (not sold)"}, checked Nov 21, 2026.' + ref('ours')))]
    def topic(q):
        q = q.lower()
        if 'better' in q or 'stronger' in q: return 'better'
        if 'cheaper' in q: return 'cheaper'
        if 'fda approved' in q and ' or ' in q: return 'fda'
        return q
    fx = list(faq_extra) + ([SWITCH[slug]] if slug in SWITCH else [])
    for q, a in fx:
        a2 = re.sub(r'\{s:(\w+)\}', lambda m: ref(m.group(1)), a)
        hit = [i for i, x in enumerate(QS) if topic(x[0]) == topic(q)]
        if hit: QS[hit[0]] = (QS[hit[0]][0], a2)
        else: QS.append((q, a2))
    if SE.get(A['k']) and SE.get(B['k']):
        sa_, sb_ = SE[A['k']], SE[B['k']]
        QS.insert(3, (f'What are the side effects of {A["name"]} vs {B["name"]}?',
                      f'The most common side effects on both FDA labels are stomach and gut problems: {", ".join([x for x in sa_[0] if x in sb_[0]][:5])}.{ref(sa_[1])}{ref(sb_[1])} '
                      + (f'Both labels carry a boxed warning about thyroid C-cell tumors seen in rodents. ' if BOXED.get(A['k']) and BOXED.get(B['k']) else '') + 'A doctor or pharmacist can tell you what applies to you.'))
    faq = ('<section class="section pv-faq2 lg-faq cv-faq" id="faq"><div class="wrap"><div class="fq-main seller-sec faq"><h2>Questions about ' + E(A['name']) + ' and ' + E(B['name']) + '</h2><div class="faq-list">'
           + ''.join(f'<details class="faq-item"><summary><h3>{E(q)}</h3>{CHEV}</summary><div class="fq-a"><p>{a}</p></div></details>' for q, a in QS) + '</div></div></div></section>')
    SRC = dict(NP['SRC']); SRC['ours'] = ['Peptide Chooser', 'Online clinic prices, shop prices and FDA statuses we track, checked Nov 21, 2026', '']
    for it in (A, B):
        if it['fdasrc']: SRC[f'fda_{it["k"]}'] = ['FDA', f'FDA status source for {it["name"]}', it['fdasrc']]; ref(f'fda_{it["k"]}')
    ref('ours')
    srcs = ''.join(f'<li id="src-{i+1}" value="{i+1}">{E(SRC[k][0])}, {E(SRC[k][1])}' + (f' <a href="{E(SRC[k][2])}" rel="nofollow">{E(SRC[k][2])}</a>' if SRC[k][2] else '') + '</li>' for i, k in enumerate(used) if k in SRC)
    guides = {h: t for it in (A, B) for h, t in it['guides']}
    more = ''.join(f'<li><a href="{h}">{E(tx(t))}</a></li>' for h, t in list(guides.items())[:4])
    hero = (f'<section class="section cv-hero"><div class="wrap"><h1>{E(A["name"])} vs {E(B["name"])}</h1>'
            f'<div class="cv-cards">{card(A, "a")}<span class="cv-x" aria-hidden="true">vs</span>{card(B, "b")}</div>'
            + (f'<p class="cv-short">{re.sub(r"\{s:(\w+)\}", lambda m: ref(m.group(1)), short)}</p>' if short else '')
            + f'<ul class="cv-wins" aria-label="Who wins on what">{wcards}</ul></div></section>')
    main = (hero + f'<section class="section cv-sec"><div class="wrap"><h2 class="cv-h">Side by side</h2>{table}</div></section>' + faq
            + '<section class="section cv-src"><div class="wrap">' + (f'<section class="related" aria-labelledby="related-h"><h2 id="related-h" class="h-sources">Guides</h2><ul>{more}</ul></section>' if more else '')
            + f'<section class="guide-sources" aria-labelledby="sources-h"><h2 id="sources-h" class="h-sources">Sources</h2><ol class="small sources">{srcs}</ol></section>'
            + '<p class="cv-all"><a href="/compare/peptides/">All peptide comparisons</a></p></div></section>')
    f = f'{R}/compare/{slug}/index.html'
    s = open(f, encoding='utf-8').read()
    crumbs = [("Home", "/"), ("Compare", "/compare/"), ("Compare peptides", "/compare/peptides/"), (f'{A["name"]} vs {B["name"]}', url)]
    navh = '<nav class="crumbs wrap cv-crumbs" aria-label="Breadcrumb">' + '<span aria-hidden="true">/</span>'.join(f'<a href="{h}">{E(n)}</a>' for n, h in crumbs[:-1]) + f'<span aria-hidden="true">/</span><span aria-current="page">{E(crumbs[-1][0])}</span></nav>'
    s = re.sub(r'<nav class="crumbs wrap" aria-label="Breadcrumb">.*?</nav>', lambda m: navh, s, count=1, flags=re.S)
    s = re.sub(r'<script type="application/ld\+json">\{"@context": ?"https://schema.org", ?"@type": ?"BreadcrumbList".*?</script>', '', s, flags=re.S)
    bl = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + h} for i, (n, h) in enumerate(crumbs)]}
    s = s.replace('</head>', '<script type="application/ld+json">' + json.dumps(bl) + '</script>\n</head>', 1)
    s = re.sub(r'(<main id="main">).*?(</main>)', lambda m: m.group(1) + main + m.group(2), s, count=1, flags=re.S)
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": tx(a).replace(' Source', '')}} for q, a in QS]}
    s = re.sub(r'<script type="application/ld\+json">\{"@context": ?"https://schema.org", ?"@type": ?"FAQPage".*?</script>', '', s, flags=re.S)
    s = s.replace('</head>', '<script type="application/ld+json">' + json.dumps(ld) + '</script>\n</head>', 1)
    if slug in TITLES:
        t_, d_ = TITLES[slug]
        s = re.sub(r'<title>.*?</title>', f'<title>{E(t_)}</title>', s, count=1, flags=re.S)
        for pat in (r'(<meta name="description" content=")[^"]*', r'(og:description" content=")[^"]*'): s = re.sub(pat, lambda m: m.group(1) + E(d_), s, count=1)
        s = re.sub(r'(og:title" content=")[^"]*', lambda m: m.group(1) + E(t_), s, count=1)
    open(f, 'w', encoding='utf-8').write(s)
    return slug
done = []
for slug, a, b, s in ORIG:
    done.append(build(slug, item(a), item(b)))
for pr in NP['PAIRS']:
    if not os.path.exists(f'{R}/compare/{pr["slug"]}/index.html'): continue
    done.append(build(pr['slug'], item(pr['a']), item(pr['b']), extra_rows=[r for r in pr['rows'] if r[0] != 'Same ingredient?' or True], short=pr['short'], faq_extra=pr['faq']))
json.dump(done, open(f'{PV}/_pairslugs.json', 'w'))
print('comparison pages:', len(done))
# ---------- 6. data for the "compare any two" page (/compare/peptides/vs/) ----------
def intro(sl):
    f = f'{R}/peptides/{sl}/index.html'
    if not os.path.exists(f): return ''
    t = tx((re.search(r'<p class="pp-intro">(.*?)</p>', open(f, encoding='utf-8').read(), re.S) or [None, ''])[1])
    m = re.match(r'.+? is an? (?:peptide|medicine) used for (.+?)\.?$', t)
    if m: return 'Used for ' + m.group(1).rstrip('.') + '.'
    return re.split(r'(?<=\.)\s', t)[0] if t else ''
PD = {}
SRCALL = dict(NP['SRC'])
for k, x in IT.items():
    if 'goals' not in x: continue
    it = item(k)
    se = SE.get(k)
    pt, nall = it.get('pt') or (None, 0)
    use = it['use'] if it['use'] not in ('Not listed', '') and k in D else (intro(k) or it['use'])
    PD[k] = dict(k=k, n=it['name'], sub=it['sub'], st=it['st'], stl=it['stl'], stn=it['stnote'], use=re.sub(r'(\d) %', r'\1%', use), uselbl=bool(it.get('use_is_label')),
                 forms=[f.strip() for f in (it['how'] or '').split(',') if f.strip()], cf=it['cfrom'], cw=re.sub(r'\s*\(.*?\)', '', it['cwho'] or ''), ncl=it['ncl'],
                 shop=it['shop'], shopn=it['shopn'], let=it['letters'], href=it['href'], buy=it['buy'],
                 pt=(dict(out=pt['out'], n=pt['name'], p=pt['price'], cl=pt['cl']) if pt else None), nall=nall,
                 se=(dict(l=se[0], lbl=se[2], u=SRCALL[se[1]][2]) if se else None), bw=BOXED.get(k), g=x['goals'])
PAIRMAP = {}
for sl in done:
    a, b = sl.split('-vs-', 1) if sl.count('-vs-') == 1 else (None, None)
    if a in PD and b in PD: PAIRMAP[f'{a}|{b}'] = PAIRMAP[f'{b}|{a}'] = f'/compare/{sl}/'
json.dump(dict(items=PD, pairs=PAIRMAP), open(f'{PV}/_pepdata.json', 'w'))
print('custom compare items:', len(PD))
