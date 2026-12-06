# Seller profiles (/sellers/{slug}/): one template for online clinics and shops (local preview).
# Verdict on top (same labels as the sellers tables), the checks as cards, what it sells, how it works,
# FDA letters, similar sellers, FAQ and sources at the bottom. Shops get a "get it legally" box with affiliate clinics.
import sys, os, re, json, glob, html as H
R = sys.argv[1]; SITE = 'https://peptidechooser.com'
PV = os.path.dirname(os.path.abspath(__file__))
home = json.load(open(f'{R}/sellers/home.json'))
peps = {x['slug']: x for x in json.load(open(f'{PV}/_peps.json'))['items']}
GOALN = {"hair": "Hair loss", "skin": "Skin", "weight-loss": "Weight loss", "muscle": "Muscle growth", "recovery": "Healing and joints", "libido": "Sex drive",
         "longevity": "Longevity", "growth-hormone": "Growth hormone", "sleep": "Sleep", "energy": "Energy", "testosterone": "Testosterone", "menopause": "Menopause"}
def tx(h): return re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', ' ', h or ''))).strip()
def first(rx, s, g=1, fl=re.S):
    m = re.search(rx, s, fl); return m.group(g) if m else ''
# ---- the table rows of every seller, for similar sellers and the "get it legally" box
ROW = {}
for x in home:
    h = x['h']; sl = first(r'href="/sellers/([^/]+)/"', h) or x['n']
    letters = tx(first(r'data-l="FDA letters">(.*?)</td>', h))
    ROW[sl] = dict(sl=sl, n=tx(first(r'class="name"[^>]*>(.*?)</a>', h)), t=x['t'], s=x['s'], max=4 if x['t'] == 'clinic' else 5,
                   logo=first(r'<img src="([^"]+)"', h), ini=tx(first(r'<span class="tile[^"]*"[^>]*>([A-Z0-9]{1,3})</span>', h)),
                   frm=tx(first(r'data-l="From">(.*?)(?:<br|</td>)', h)), let=bool(letters) and letters.lower() != 'none',
                   out=first(r'href="(/out/[^"]+)"', h), g=x.get('g') or [], u=x.get('u') or [],
                   miss=tx(first(r'class="sub missing">Missing: (.*?)</span>', h)))
def verdict(r):
    if r['let']: return ('letter', 'FDA warning letter', 'The FDA sent this seller a warning letter. Read what it said before you buy.')
    if r['s'] >= r['max']: return ('ok', 'Verified', 'Passes every check we run.')
    if r['s'] >= r['max'] - 1: return ('info', 'No red flags', 'Passes all but one check.')
    return ('warn', 'Caution', 'Fails %d of our %d checks. Be careful.' % (r['max'] - r['s'], r['max']))
ICON = {'ruo': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.5l7.5 3v6c0 4.8-3.2 8.6-7.5 10-4.3-1.4-7.5-5.2-7.5-10v-6z" fill="currentColor"/><path d="M8.3 12.2l2.5 2.4 4.9-5" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>','ok': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2l2.4 2.1 3.2-.3.9 3.1 2.8 1.6-1 3 1 3-2.8 1.6-.9 3.1-3.2-.3L12 22l-2.4-2.1-3.2.3-.9-3.1-2.8-1.6 1-3-1-3 2.8-1.6.9-3.1 3.2.3z" fill="currentColor"/><path d="M8 12.2l2.7 2.6L16.2 9" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
        'info': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.5l7.5 3v6c0 4.8-3.2 8.6-7.5 10-4.3-1.4-7.5-5.2-7.5-10v-6z" fill="currentColor"/><path d="M8.3 12.2l2.5 2.4 4.9-5" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
        'warn': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l10 18H2z" fill="currentColor"/><path d="M12 10v4.5" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/><circle cx="12" cy="17.6" r="1.3" fill="#fff"/></svg>',
        'letter': '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10" fill="currentColor"/><path d="M12 7v6" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/><circle cx="12" cy="16.6" r="1.3" fill="#fff"/></svg>'}
CHECK_IC = {'Lab reports': '🧪', 'No FDA letter': '🏛', 'Found in a state registry': '🏢', 'Legal pages': '📄', 'Fresh prices': '🏷'}
CK_SVG = {True: '<svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="10" fill="currentColor"/><path d="M6 10.3l2.6 2.5L14 7.4" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
          False: '<svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="10" fill="currentColor"/><path d="M7 7l6 6M13 7l-6 6" stroke="#fff" stroke-width="2" stroke-linecap="round"/></svg>'}
CHEV = '<span class="fq-ic" aria-hidden="true"><svg width="14" height="14" viewBox="0 0 14 14"><path d="M3 5l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span>'
def logo(r, size):
    if r.get('logo'): return f'<span class="sp-logo sp-logo-{size}"><img src="{r["logo"]}" alt="" width="{size}" height="{size}" loading="lazy"></span>'
    return f'<span class="sp-logo sp-logo-{size} sp-ini" aria-hidden="true">{H.escape(r.get("ini") or r["n"][:2].upper())}</span>'
def badge(v, small=False): return f'<span class="sp-badge sp-b-{v[0]}{" sp-badge-s" if small else ""}">{ICON[v[0]]}{v[1]}</span>'
def mini(r, btn=True):
    v = verdict(r)
    act = (f'<a class="btn btn-action btn-sm" href="{r["out"]}" target="_blank" rel="sponsored noopener">Visit {H.escape(r["n"])}</a>' if btn and r['out'] else
           f'<a class="btn btn-line btn-sm" href="/sellers/{r["sl"]}/">See profile</a>')
    return (f'<li class="sp-mini"><a class="sp-mini-top" href="/sellers/{r["sl"]}/">{logo(r, 40)}<span><b>{H.escape(r["n"])}</b>'
            f'<small>{r["s"]} of {r["max"]} checks{(" · from " + H.escape(r["frm"])) if r["frm"] else ""}</small></span></a>{badge(v, True)}{act}</li>')
def legal_clinics(goals, subs=(), exclude=''):
    c = [r for r in ROW.values() if r['t'] == 'clinic' and r['out'] and not r['let'] and r['s'] >= r['max'] - 1 and r['sl'] != exclude]
    pr = lambda r: float(re.sub(r'[^\d.]', '', r['frm'].split('/')[0]) or 9e9) if r['frm'] else 9e9
    c.sort(key=lambda r: (-len(set(r['u']) & set(subs)), -len(set(r['g']) & set(goals)), -r['s'], pr(r)))
    return c[:3]

# ---- price rank among clinics (lowest monthly plan)
def pnum(t):
    m = re.search(r'\$([\d,]+(?:\.\d+)?)', t or ''); return float(m.group(1).replace(',', '')) if m else None
CL_PRICES = sorted(x for x in (pnum(r['frm']) for r in ROW.values() if r['t'] == 'clinic') if x)
SH_PRICES = sorted(x for x in (pnum(r['frm']) for r in ROW.values() if r['t'] == 'shop') if x)
def cheaper_than(v, arr):
    if not v or not arr: return None
    return round(100 * sum(1 for x in arr if x > v) / len(arr))
TILE = {  # small line icons
 'price': '<path d="M4 12l8-8h8v8l-8 8z"/><circle cx="16" cy="8" r="1.4"/>',
 'fee': '<rect x="3" y="6" width="18" height="12" rx="2"/><path d="M3 10h18"/>',
 'rx': '<rect x="6" y="3" width="12" height="18" rx="2"/><path d="M9 8h6M9 12h6M9 16h3"/>',
 'map': '<path d="M9 4l-5 2v14l5-2 6 2 5-2V4l-5 2z"/><path d="M9 4v14M15 6v14"/>',
 'fda': '<path d="M12 3l8 3v6c0 4.5-3.4 8-8 9-4.6-1-8-4.5-8-9V6z"/>',
 'lab': '<path d="M9 3h6M10 3v6l-5 9a2 2 0 0 0 2 3h10a2 2 0 0 0 2-3l-5-9V3"/>',
 'co': '<path d="M4 21V7l8-4 8 4v14"/><path d="M9 21v-6h6v6"/>',
 'box': '<path d="M3 7l9-4 9 4-9 4z"/><path d="M3 7v10l9 4 9-4V7"/>'}
def tip(t): return f'<span class="tt tt-i" tabindex="0" role="note" aria-label="{H.escape(t, quote=True)}" data-tt="{H.escape(t, quote=True)}">i</span>'
EXPL = {
 'Lowest plan': 'The cheapest monthly plan on its price page, with the monthly membership included when the clinic shows one. The % compares it with the cheapest plan at every other clinic we track.',
 'Lowest price': 'The lowest price per mg among its listings: the price divided by the amount in the vial. The % compares it with every other shop we track.',
 'Care fee': 'Many online clinics charge a monthly fee for the doctor: the online visit, messages and follow-ups. It can be inside the plan price or on top of it. "Not shown" means its price page does not say, so ask before you pay.',
 'What you get': 'Brand: the FDA-approved medicine from its maker, e.g. Wegovy. Generic: an FDA-approved copy of a brand. Compounded: mixed by a pharmacy for you; legal on a prescription, but not FDA approved.',
 'Ships to': 'States where the clinic says it takes patients. A clinic can only treat you in a state where its doctors are licensed.',
 'FDA letters': 'A warning letter is the FDA telling a company it broke drug rules, for example by selling unapproved drugs or making false claims. It is not a court ruling.',
 'Company': 'The company behind the brand, found in a state business register or named in an FDA letter. A seller we cannot match to a company is harder to hold to account.',
 'Products': 'Listings on its site, and how many different substances they cover.',
 'Lab reports': 'Certificates of analysis (COA) the shop publishes. One report tests one batch, not the vial you get.',
 'For people?': 'Research-use vials are labelled for lab use only. They are not approved for people, have no dose and no doctor behind them.'}
VEXPL = {'ok': 'Verified: passes every one of our checks.', 'ruo': 'Verified shop: passes every one of our checks. Its vials are still for lab use only, not for people.',
         'info': 'No red flags: passes all but one of our checks.', 'warn': 'Caution: fails two or more of our checks.',
         'letter': 'FDA warning letter: the FDA has warned this seller. Shown whatever the other checks say.'}
CHIP_TIP = {'Generic': 'An FDA-approved copy of a brand-name medicine.', 'Compounded': 'Mixed by a licensed pharmacy for one patient on a prescription. Legal, but not FDA approved.',
            'Brand-name': 'The FDA-approved medicine from its maker.', 'Brand': 'The FDA-approved medicine from its maker.',
            'Seller does not say': 'The clinic does not say whether this is brand, generic or compounded.', 'Yes': 'A lab report (COA) for this substance is on the shop\'s site.',
            'No': 'We found no lab report for this substance on the shop\'s site.'}
SUB_TIP = {'no other clinic': 'No other clinic we track sells the same medicine, kind and form.', 'form not stated': 'The clinic does not say the form (shot, pill, cream), so we cannot compare it.'}
def tile(ic, k, v, note, tone=''):
    return (f'<li class="sp-t {tone}"><span class="sp-t-ic"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{TILE[ic]}</svg></span>'
            f'<span class="sp-t-k">{k}{tip(EXPL[k]) if k in EXPL else ""}</span><b class="sp-t-v">{v}</b>' + (f'<span class="sp-t-n">{note}</span>' if note else '') + '</li>')

TP = {k: v for k, v in json.load(open(f'{PV}/trustpilot.json')).items() if not k.startswith('_')} if os.path.exists(f'{PV}/trustpilot.json') else {}
STAR = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M10 1.8l2.5 5.3 5.8.7-4.3 4 1.1 5.7L10 14.7l-5.1 2.8 1.1-5.7-4.3-4 5.8-.7z" fill="currentColor"/></svg>'
def tp_html(sl, name):
    t = TP.get(sl)
    if not t:
        return ('<span class="sp-tp sp-tp-empty" title="Trustpilot rating will show here"><span class="sp-tp-stars">' + STAR * 5 + '</span>'
                '<span>Trustpilot rating: coming soon</span></span>')
    full = int(round(t['score'] * 2)) / 2
    stars = ''.join(f'<i class="{"on" if i + 1 <= full else "half" if i + .5 == full else ""}">{STAR}</i>' for i in range(5))
    return (f'<a class="sp-tp" href="{t["url"]}" target="_blank" rel="nofollow noopener"><span class="sp-tp-stars">{stars}</span>'
            f'<b>{t["score"]:.1f}</b><span>on Trustpilot · {t["count"]:,} reviews</span></a>')

done = 0; CD = {}
for f in sorted(glob.glob(f'{R}/sellers/*/index.html')):
    sl = f.split('/')[-2]; s = open(f, encoding='utf-8').read()
    if 'class="seller-top"' not in s or sl not in ROW: continue
    r = ROW[sl]; m0 = s.index('<main'); m0 = s.index('>', m0) + 1; m1 = s.index('</main>'); M = s[m0:m1]
    name = tx(first(r'<h1>(.*?) review</h1>', M)) or r['n']; nm = H.escape(name)
    kind = tx(first(r'<p class="seller-kind">(.*?)</p>', M))
    clinic = r['t'] == 'clinic'; ruo = 'Research-use' in kind
    intro = tx(first(r'<p class="intro seller-answer">(.*?)</p>', M))
    checked = first(r'Checked ([A-Z][a-z]{2} \d+, \d{4})', first(r'(<p class="small meta">.*?</p>)', M))
    notin = tx(first(r'<p class="not-in">Not available in: (.*?)</p>', M))
    nn = len([x for x in notin.split(',') if x.strip()]) if notin else 0
    checks = [(tx(k), cls == 'met', tx(re.sub(r'<div class="company-ledger">.*', '', ln, flags=re.S))) for cls, k, ln in re.findall(r'<li class="(met|unmet)"><span class="check-key">(.*?)</span><span class="check-line">(.*?)</span></li>', M, re.S)]
    ck = {k: (ok, re.sub(r'^(Met|Not met): ', '', ln)) for k, ok, ln in checks}
    legit = re.search(r'<section class="seller-sec legit" id="legit".*?</section>', M, re.S).group(0)
    lp = ' '.join(tx(p) for p in re.findall(r'<p>(.*?)</p>', legit, re.S))
    company = tx(first(r'<span>Name</span><span>(.*?)</span>', legit)); cstate = tx(first(r'<span>State</span><span>(.*?)</span>', legit))
    reg_src = tx(first(r'<span>Found in</span><span>(.*?)</span>', legit))
    main_sec = first(r'(<section class="seller-sec" id="(?:plans|sells)".*?</section>)', M)
    let_sec = first(r'(<section class="seller-sec" id="fda-letters".*?</section>)', M)
    faqs = re.findall(r'<div class="faq-item"><h3>(.*?)</h3><p>(.*?)</p></div>', M, re.S)
    sims = [x for x in re.findall(r'<a href="/sellers/([^/]+)/">', first(r'(<nav class="seller-similar".*?</nav>)', M)) if x in ROW]
    cmp_href = first(r'<a class="btn btn-line" href="(/compare/\?[^"]+)"', M)
    v = verdict(r)
    if ruo and v[0] == 'ok': v = ('ruo', 'Verified shop', 'Passes every check we run. Its vials are still not for people.')
    missing = [k for k, ok, _ in checks if not ok and not (r['let'] and k == 'No FDA letter')]
    said = tx(first(r'<p class="fw-said"><b>What the FDA said:</b> (.*?)</p>', let_sec)) or tx(first(r'<tbody><tr><td class="num">[^<]*</td><td>(.*?)</td>', let_sec))
    if len(said) > 170: said = said[:said.rfind(' ', 0, 165)] + '…'
    nlet = len(re.findall(r'<tr><td class="num">', let_sec))
    lastlet = first(r'<tbody><tr><td class="num">([^<]*)</td>', let_sec)
    meds = first(r'prescribes (.*?)\. ', intro)
    goals_txt = ', '.join(GOALN.get(g, g) for g in r['g'][:3]).lower()
    # ----- numbers
    if clinic:
        lo = pnum(first(r'the lowest is (\$[\d,.]+) a month', intro)); np_ = int(first(r'It has (\d+) plans?', intro) or 0)
        care = first(r'(\$[\d,]+ a month for care included)', intro + ' ' + lp)
        # owner Q5 A (6 Dec 2026): a $0 care fee in the data (the build writes "no separate care fee") means the plan price includes care
        incl = not care and 'no separate care fee' in intro + ' ' + lp
        ncomp = first(r'(All \d+ are|\d+ plans? (?:is|are)|The plan is) compounded', lp)
        nbrand = first(r'(\d+) plans? (?:is|are) brand-name', lp)
        rows_kind = re.findall(r'<td data-l="What it is"><span class="chip chip-\w+">([^<]+)</span>', main_sec)
        ngen = sum(1 for x in rows_kind if x == 'Generic'); ncm = sum(1 for x in rows_kind if x == 'Compounded'); nbr = sum(1 for x in rows_kind if 'Brand' in x)
        pct = cheaper_than(lo, CL_PRICES)
    else:
        lo = pnum(first(r'prices from (\$[\d.,]+)/mg', intro)); npd = first(r'It lists (\d+) products', intro); nsub = first(r'across (\d+) substances', intro)
        nlab = first(r'Lab reports: (\d+)', intro); newest = first(r'the newest dated ([A-Z][a-z]{2} \d+, \d{4})', intro)
        pct = cheaper_than(lo, SH_PRICES)
    # ----- one-line summary ("our take")
    if clinic:
        take = (f'{nm} is an online clinic' + (f' that prescribes {H.escape(meds)}' if meds else f' for {goals_txt}' if goals_txt else '') + '. '
                + (f'Plans start at <b>${lo:,.0f} a month</b>' + (f', cheaper than {pct}% of the clinics we track' if pct is not None and pct >= 50 else '') + '. ' if lo else '')
                + ('The FDA has sent it a warning letter, so read what it said before you sign up.' if r['let'] else
                   'It passes every check we run.' if r['s'] >= r['max'] else
                   f'It passes {r["s"]} of our {r["max"]} checks; we could not confirm {", ".join(missing).lower()}.'))
    else:
        take = (f'{nm} is a {"research-use peptide shop" if ruo else "supplement and cosmetics shop"}' + (f' with {npd} products' if npd else '') + '. '
                + (f'Prices start at <b>${lo:g} per mg</b>. ' if lo else '')
                + ('The FDA has sent it a warning letter. ' if r['let'] else 'It passes every check we run. ' if r['s'] >= r['max'] else f'It passes {r["s"]} of our {r["max"]} checks. ')
                + ('Its vials are sold for lab use only, not for people.' if ruo else ''))
    # ----- tiles
    T = []
    if clinic:
        T.append(tile('price', 'Lowest plan', f'${lo:,.0f}/mo' if lo else 'Not shown', (f'Cheaper than {pct}% of clinics' if pct is not None and pct >= 50 else f'Pricier than {100 - pct}% of clinics' if pct is not None else ''), 'sp-good' if pct and pct >= 50 else ''))
        T.append(tile('fee', 'Care fee', H.escape(care.replace(' a month for care included', '/mo, included')) if care else 'Included' if incl else 'Not shown', 'Doctor visits and messages' if care else 'In the plan price' if incl else 'Ask before you pay', '' if care or incl else 'sp-warn'))
        T.append(tile('rx', 'What you get', f'{np_} plan{"s" if np_ != 1 else ""}' if np_ else '—', ', '.join(x for x in [f'{nbr} brand' if nbr else '', f'{ngen} generic' if ngen else '', f'{ncm} compounded' if ncm else ''] if x)))
        T.append(tile('map', 'Ships to', f'{50 - nn} of 50 states' if nn else 'All 50 states', 'Check your state below' if nn else '', 'sp-warn' if nn > 10 else 'sp-good' if not nn else ''))
        T.append(tile('fda', 'FDA letters', f'{nlet} letter{"s" if nlet != 1 else ""}' if r['let'] else 'None', f'Newest {lastlet}' if r['let'] else f'As of {checked}', 'sp-bad' if r['let'] else 'sp-good'))
        reg = ck.get('Found in a state registry', (False,))[0]
        T.append(tile('co', 'Company', H.escape(company) if company else 'Not found', (H.escape(cstate) + (', state registry' if reg else ', named by the FDA')) if company else 'Not in a state registry', 'sp-good' if reg else 'sp-warn'))
    else:
        T.append(tile('price', 'Lowest price', f'${lo:g}/mg' if lo else 'Not shown', f'Cheaper than {pct}% of shops' if pct is not None and pct >= 50 else '', 'sp-good' if pct and pct >= 50 else ''))
        T.append(tile('box', 'Products', npd or '—', f'{nsub} substances' if nsub else ''))
        T.append(tile('lab', 'Lab reports', nlab or 'None', f'Newest {newest}' if newest else 'None found', 'sp-good' if nlab else 'sp-warn'))
        T.append(tile('fda', 'FDA letters', f'{nlet} letter{"s" if nlet != 1 else ""}' if r['let'] else 'None', f'Newest {lastlet}' if r['let'] else f'As of {checked}', 'sp-bad' if r['let'] else 'sp-good'))
        T.append(tile('co', 'Company', H.escape(company) if company else 'Not found', H.escape(cstate) if company else 'Not in a state registry', '' if company else 'sp-warn'))
        T.append(tile('fee', 'For people?', 'No' if ruo else 'Supplements', 'Labelled for lab use only' if ruo else 'Not FDA approved medicines', 'sp-bad' if ruo else ''))
    # ----- good to know / watch out (only facts we hold)
    good, bad = [], []
    if not r['let']: good.append('No FDA warning letter')
    else: bad.append(f'FDA warning letter{"s" if nlet > 1 else ""}' + (f', newest {lastlet}' if lastlet else ''))
    if ck.get('Found in a state registry', (False,))[0]: good.append(f'Registered company: {H.escape(company)}' + (f' ({H.escape(cstate)})' if cstate else '') if company else 'Found in a state business registry')
    else: bad.append('Not found in a state business registry' + (f' (the FDA letter names {H.escape(company)})' if company else ''))
    if ck.get('Legal pages', (False,))[0]: good.append('Terms, privacy and refund pages')
    else: bad.append('Missing terms, privacy or refund pages')
    if clinic:
        if pct is not None and pct >= 50: good.append(f'Lowest plan cheaper than {pct}% of clinics')
        if nbr: good.append(f'{nbr} brand-name plan{"s" if nbr > 1 else ""} (FDA approved)')
        if ngen: good.append(f'{ngen} generic plan{"s" if ngen > 1 else ""}')
        if not care and not incl: bad.append('Care fee not shown on its price page')
        if ncm: bad.append(f'{ncm} compounded plan{"s" if ncm > 1 else ""}: not FDA approved')
        if nn: bad.append(f'Not available in {nn} state{"s" if nn > 1 else ""}')
    else:
        if nlab: good.append(f'{nlab} lab reports, newest {newest}' if newest else f'{nlab} lab reports')
        else: bad.append('No lab reports found')
        if ruo: bad.append('Research use only: not for people, no dose, no doctor')
    if not ck.get('Fresh prices', (True,))[0]: bad.append('Prices not checked recently')
    pc = ('<div class="sp-pc"><div class="sp-pc-g"><p class="sp-pc-h">Good to know</p><ul>' + ''.join(f'<li>{x}</li>' for x in good) + '</ul></div>'
          '<div class="sp-pc-b"><p class="sp-pc-h">Watch out for</p><ul>' + (''.join(f'<li>{x}</li>' for x in bad) or '<li class="sp-none">Nothing we found</li>') + '</ul></div></div>')
    # ----- hero: name and verdict left, price and action right
    if clinic:
        buy = (f'<div class="sp-buy"><p class="sp-buy-k">Plans from</p><p class="sp-buy-p">' + (f'${lo:,.0f}<small>/mo</small>' if lo else '—') + '</p>'
               f'<p class="sp-buy-n">{"Care fee " + H.escape(care.replace(" a month for care included", "/mo included")) if care else "Care fee included" if incl else "Care fee not shown"}{tip(EXPL["Care fee"])}</p>'
               + (f'<a class="btn btn-action sp-go" href="{r["out"]}" data-ev="paid_link_click" data-ev-seller="{sl}" data-ev-placement="seller hero" target="_blank" rel="sponsored noopener">Visit {nm}</a><span class="sp-paid">Paid link. It does not change our verdict.</span>' if r['out'] else '<p class="sp-paid">We have no link to this clinic.</p>')
               + (f'<a class="sp-buy-l" href="{cmp_href}">Compare with another clinic</a>' if cmp_href else '') + '</div>')
    else:
        alt0 = legal_clinics(set(r['g']) | {g for u in r['u'] for g in peps.get(u, {}).get('goals', [])}, r['u'])
        buy = ('<div class="sp-buy sp-buy-ruo"><p class="sp-buy-k">' + ('Research use only' if ruo else 'Not linked') + '</p>'
               f'<p class="sp-buy-t">{"We never link to research-use shops. A clinic can prescribe a legal option." if ruo else "We do not link to this shop. A clinic can prescribe a medicine."}</p>'
               '<a class="btn btn-action sp-go" href="#legal">See legal options</a></div>')
    chk_tip = ' · '.join(('✓ ' if ok else '✗ ') + k for k, ok, _ in checks) + '. How we rate: one point per check we can confirm.'
    said_html = f'<p class="sp-said"><b>What the FDA said:</b> {H.escape(said)} <a href="#fda-letters">Read the letter</a></p>' if r['let'] and said else ''
    hero = (f'<section class="sp-hero"><div class="wrap sp-hero-in"><div class="sp-id">{logo(r, 72)}<div class="sp-id-t">'
            f'<p class="sp-kind">{"Online clinic" if clinic else H.escape(kind)} · checked {checked}</p><h1>{nm} review</h1>'
            f'<div class="sp-vrow"><span class="tt tt-w" tabindex="0" data-tt="{H.escape(VEXPL[v[0]], quote=True)}">{badge(v)}</span><span class="sp-score tt tt-w" tabindex="0" data-tt="{H.escape(chk_tip, quote=True)}"><b>{r["s"]}</b> of {r["max"]} checks <span class="sp-bar" aria-hidden="true">{"".join('<i class="on"></i>' if ok else '<i></i>' for _, ok, _ in checks)}</span></span></div>'
            f'<p class="sp-tpw">{tp_html(sl, name)}</p><p class="sp-take">{take}</p>' + said_html
            + f'</div></div>{buy}</div></section>')
    # ----- sections
    what = main_sec
    what = re.sub(r'<section class="seller-sec" id="(?:plans|sells)" aria-labelledby="[^"]*">\s*<h2 id="[^"]*">.*?</h2>\s*<p class="small seller-lede">(.*?)</p>',
                  lambda m: f'<section class="sp-sec" id="what" aria-labelledby="what-h"><h2 id="what-h">{nm + " cost and plans" if clinic else "What " + nm + " sells"}</h2><p class="sp-sub">{m.group(1)}</p>', what, count=1, flags=re.S)
    what = re.sub(r'<p class="small seller-note">Prices are per month.*?</p>', '<p class="sp-fine">Per month, membership included when the clinic shows one. Cheapest elsewhere: the same medicine, kind and form at another clinic we track.</p>', what, flags=re.S)
    what = re.sub(r'<p class="small seller-note">Per mg is the price.*?</p>', '<p class="sp-fine">Per mg is the price divided by the stated amount.</p>', what, flags=re.S)
    what = re.sub(r'<span class="chip (chip-\w+)">([^<]+)</span>', lambda m: (f'<span class="chip {m.group(1)} tt" tabindex="0" data-tt="{H.escape(CHIP_TIP[m.group(2)], quote=True)}">{m.group(2)}</span>' if m.group(2) in CHIP_TIP else m.group(0)), what)
    what = re.sub(r'<span class="sub">(no other clinic|form not stated)</span>', lambda m: f'<span class="sub tt" tabindex="0" data-tt="{H.escape(SUB_TIP[m.group(1)], quote=True)}">{m.group(1)}</span>', what)
    what = what.replace('<th scope="col">Cheapest elsewhere</th>', '<th scope="col">Cheapest elsewhere' + tip('The lowest regular monthly price for the same medicine, kind and form at another clinic we track.') + '</th>')
    nrows = what.count('<tr><td')
    if nrows > 6:
        what = what.replace('</table></div>', '</table></div><button type="button" class="btn btn-line sp-showall" onclick="this.closest(\'.sp-sec\').classList.add(\'sp-all\');this.remove()">Show all %d</button>' % nrows, 1)
    overview = (f'<section class="sp-sec sp-over" id="overview" aria-labelledby="over-h"><h2 id="over-h">{nm} at a glance</h2>'
                f'<ul class="sp-tiles">{"".join(T)}</ul>{pc}</section>')
    lets = ''
    if let_sec:
        lets = re.sub(r'<section class="seller-sec" id="fda-letters" aria-labelledby="fda-letters-h">\s*<h2 id="fda-letters-h">FDA warning letters</h2>\s*<p class="small seller-lede">.*?</p>',
                      f'<section class="sp-sec sp-letters" id="fda-letters" aria-labelledby="fda-letters-h"><h2 id="fda-letters-h">FDA warning letters to {nm}</h2>', let_sec, count=1, flags=re.S)
    def crow(x):
        vv = verdict(x)
        act = (f'<a class="btn btn-action btn-sm" href="{x["out"]}" target="_blank" rel="sponsored noopener">Visit</a>' if x['out'] else f'<a class="btn btn-line btn-sm" href="/sellers/{x["sl"]}/">Profile</a>')
        return (f'<li class="sp-alt"><a class="sp-alt-n" href="/sellers/{x["sl"]}/">{logo(x, 40)}<span><b>{H.escape(x["n"])}</b><small>{x["s"]}/{x["max"]} checks</small></span></a>'
                f'{badge(vv, True)}<span class="sp-alt-p">{("from " + H.escape(x["frm"])) if x["frm"] else ""}</span>{act}</li>')
    if clinic:
        alts = [ROW[x] for x in sims][:3]
        alt_html = (f'<section class="sp-sec" id="alternatives" aria-labelledby="alt-h"><h2 id="alt-h">{nm} alternatives</h2>'
                    '<ul class="sp-alts">' + ''.join(crow(x) for x in alts) + '</ul><p class="sp-more-l"><a href="/sellers/online-clinics/">All online clinics</a></p></section>')
        legal_html = ''
    else:
        legal_html = (f'<section class="sp-sec sp-legal" id="legal" aria-labelledby="legal-h"><h2 id="legal-h">{"Get it legally instead" if ruo else "Want a prescription instead?"}</h2>'
                      '<p>' + ('A US clinician checks you online, then a licensed pharmacy ships what you are prescribed. ' if True else '') + '<a href="/learn/what-research-use-only-means/">What research use only means</a></p>'
                      '<ul class="sp-alts">' + ''.join(crow(x) for x in alt0) + '</ul><p class="sp-more-l"><a href="/sellers/online-clinics/">All online clinics</a></p></section>')
        alts = [ROW[x] for x in sims][:3]
        alt_html = (f'<section class="sp-sec" id="alternatives" aria-labelledby="alt-h"><h2 id="alt-h">Similar shops</h2>'
                    '<ul class="sp-alts">' + ''.join(crow(x) for x in alts) + '</ul></section>')
    # ----- FAQ: the questions people search, answered from our facts
    QS = [(f'Is {name} legit?', f'{name} passes {r["s"]} of our {r["max"]} checks' + (f'; it is missing {", ".join(missing).lower()}' if missing else '') + '. '
           + ('The FDA has sent it a warning letter. ' if r['let'] else 'We found no FDA warning letter to it. ') + f'Our verdict: {v[1]}.'
           + (' Its vials are sold for lab use only, not for people.' if ruo else ''))]
    if clinic:
        if lo: QS.append((f'How much does {name} cost?', f'Plans start at ${lo:,.0f} a month' + (f' ({np_} plans on its price page)' if np_ else '') + '. ' + (f'The care fee is {care.replace(" a month for care included", " a month, included")}.' if care else 'Care is included in the plan price.' if incl else 'The care fee is not shown on its price page.')))
        QS.append((f'Does {name} charge a membership or care fee?', (f'Yes: {care.replace(" a month for care included", " a month")}, included in the plan prices above.' if care else 'No. Care is included in the plan prices above.' if incl else f'{name} does not show a care fee on its price page. Ask before you pay.')))
        if meds: QS.append((f'What does {name} prescribe?', f'{meds}.' + (f' {ncm} of its plans are compounded: made by a pharmacy and not FDA approved.' if ncm else '')))
        QS.append((f'Does {name} ship to every state?', f'No. It does not take patients in {notin}.' if notin else 'Yes, as far as its site shows, it takes patients in all 50 states.'))
    else:
        QS.append((f'What does {name} sell?', f'{npd} products across {nsub} substances, from ${lo:g} per mg.' if npd and lo else tx(dict(faqs).get(f'What does {name} sell?', '')) or 'See the table above.'))
        QS.append((f'Does {name} have lab reports?', f'Yes: {nlab} lab reports, the newest dated {newest}. A lab report tests one batch, not every vial.' if nlab else 'We found no lab reports on its site.'))
        if ruo: QS.append((f'Is it legal to buy from {name}?', 'Research-use peptides are sold for lab use, not for people, and are not FDA approved. The FDA sends warning letters to sellers, not to buyers. For a legal option, an online clinic can prescribe after a consultation.'))
    if sl in TP: QS.insert(1, (f'What do customers say about {name}?', f'{name} has a {TP[sl]["score"]:.1f} out of 5 rating on Trustpilot from {TP[sl]["count"]:,} reviews, as of {TP[sl]["date"]}. Reviews there are written by customers; we do not check them.'))
    QS.append((f'Has the FDA sent {name} a warning letter?', (f'Yes: {nlet} letter{"s" if nlet > 1 else ""}, the newest on {lastlet}.' + (f' {said}' if said else '')) if r['let'] else f'No. We found no FDA warning letter to {name} as of {checked}.'))
    faq = ('<section class="section pv-faq2 lg-faq sp-faq" id="faq"><div class="wrap"><div class="fq-main seller-sec faq"><h2>Questions about ' + nm + '</h2><div class="faq-list">'
           + ''.join(f'<details class="faq-item"><summary><h3>{H.escape(q)}</h3>{CHEV}</summary><div class="fq-a"><p>{H.escape(a)}</p></div></details>' for q, a in QS) + '</div></div></div></section>')
    srcs = [f'FDA, warning letter to {nm} <a href="{u}" rel="nofollow">{u}</a>' for u in re.findall(r'<a href="(https://www\.fda\.gov/[^"]+)"[^>]*>FDA letter', let_sec)]
    if not let_sec: srcs.append('FDA, Warning letters <a href="https://www.fda.gov/inspections-compliance-enforcement-and-criminal-investigations/compliance-actions-and-activities/warning-letters" rel="nofollow">https://www.fda.gov/inspections-compliance-enforcement-and-criminal-investigations/compliance-actions-and-activities/warning-letters</a>')
    if reg_src and 'FDA letter' not in reg_src: srcs.append(H.escape(reg_src.split(': ', 1)[-1]) + ', business registry record')
    srcs.append(f'Peptide Chooser, How we rate peptide products and sellers, checked {checked}')
    sources = ('<section class="section sp-src"><div class="wrap"><section class="guide-sources" aria-labelledby="sources-h"><h2 id="sources-h" class="h-sources">Sources</h2><ol class="small sources">'
               + ''.join(f'<li id="src-{i+1}" value="{i+1}">{x}</li>' for i, x in enumerate(srcs)) + '</ol></section></div></section>')
    mbar = (f'<div class="sp-mbar">{logo(r, 40)}<span><b>{nm}</b>{badge(v, True)}</span>'
            f'<a class="btn btn-action" href="{r["out"]}" target="_blank" rel="sponsored noopener">Visit {nm}</a></div>') if clinic and r['out'] else ''
    body = '<div class="wrap sp-body">' + overview + (legal_html if not clinic else '') + what + lets + alt_html + '</div>'
    new = hero + body + faq + sources + mbar
    s = s[:m0] + new + s[m1:]
    ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": tx(a)}} for q, a in QS]})
    s = re.sub(r'<script type="application/ld\+json">\{"@context": ?"https://schema.org", ?"@type": ?"FAQPage".*?</script>', lambda m: '<script type="application/ld+json">' + ld + '</script>', s, count=1, flags=re.S)
    if 'data-sp=' not in s: s = s.replace('<body', '<body data-sp="1"', 1)
    if clinic:
        pl = []
        for row in re.findall(r'<tr>(<td><span class="cell-pic"><span class="thumb.*?)</tr>', s[s.find('cost and plans'):], re.S)[:60]:
            pl.append(dict(n=tx(first(r'<span class="name">(.*?)</span>', row)), k=tx(first(r'<td data-l="What it is">(.*?)</td>', row)), p=pnum(tx(first(r'<td class="num" data-l="Per month">(.*?)</td>', row)))))
        CD[sl] = dict(sl=sl, n=name, logo=r['logo'], ini=r['ini'], v=list(v[:2]), s=r['s'], max=r['max'], lo=lo, pct=pct, care=(care.replace(' a month for care included', '/mo') if care else ''),
                      np=np_, nbr=nbr, ngen=ngen, ncm=ncm, nn=nn, notin=notin, nlet=nlet if r['let'] else 0, lastlet=lastlet if r['let'] else '', said=said if r['let'] else '',
                      co=company, cst=cstate, reg=bool(ck.get('Found in a state registry', (False,))[0]), legal=bool(ck.get('Legal pages', (False,))[0]), fresh=bool(ck.get('Fresh prices', (True,))[0]),
                      checks=[[k, ok] for k, ok, _ in checks], g=r['g'], u=r['u'], out=r['out'], checked=checked, tp=TP.get(sl), plans=pl)
    # owner Q5 A (6 Dec 2026): the approved base writes "no care fee" for a $0 care fee in the description; the plan price includes care
    if clinic and incl: s = s.replace(', no care fee.', ', care included.').replace(', no care fee;', ', care included;')
    open(f, 'w', encoding='utf-8').write(s); done += 1
print('seller profiles:', done)
json.dump(CD, open(f'{PV}/_clinicdata.json', 'w'))
print('clinic data:', len(CD))
