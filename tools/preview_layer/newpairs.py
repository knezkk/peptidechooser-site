# New comparison pages (local preview): brand GLP-1 pairs and three peptide pairs people search for.
# Facts come from FDA labels and press releases, the SURMOUNT-5 trial and our own price data (fresh at build time, R1b).
import sys, os, re, json, html as H
R = sys.argv[1]; SITE = 'https://peptidechooser.com'
PV = os.path.dirname(os.path.abspath(__file__))
IT = {x['slug']: x for x in json.load(open(f'{PV}/_peps.json'))['items']}
E = H.escape
# Release R1b (w2 Q1 A, 4 Dec 2026): the clinic prices of Zepbound and Mounjaro and the check date come from the build's data
# (brand_prices.json and pv-table.json, made by data_snapshots.py); the NovoCare and LillyDirect self-pay prices are the makers'
# own list prices, not in our data, and stay as written.
_BP = json.load(open(f'{PV}/brand_prices.json'))
for _b in ('Zepbound', 'Mounjaro'):
    if _b not in _BP: sys.exit(f'newpairs: no clinic plan for {_b} in brand_prices.json')
_usd = lambda x: ('${:,.0f}' if float(x) == int(x) else '${:,.2f}').format(x)
_seller = lambda b: re.sub(r' \(formerly [^)]*\)', '', _BP[b]['seller'])
_t = json.load(open(f'{PV}/pv-table.json'))['checked'][:10]
CHK = '%s %d, %s' % ('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[int(_t[5:7]) - 1], int(_t[8:10]), _t[:4])
ZEP, MOU = _usd(_BP['Zepbound']['from']), _usd(_BP['Mounjaro']['from'])
SRC = {
 'surmount5': ('American College of Cardiology', 'SURMOUNT-5: greater loss of weight and waist circumference with tirzepatide than semaglutide', 'https://www.acc.org/latest-in-cardiology/journal-scans/2025/07/10/09/09/surmount-5'),
 'surpass2': ('New England Journal of Medicine', 'Tirzepatide versus semaglutide once weekly in patients with type 2 diabetes (SURPASS-2)', 'https://www.nejm.org/doi/full/10.1056/NEJMoa2107519'),
 'zep': ('FDA', 'FDA approves new medication for chronic weight management (Zepbound)', 'https://www.fda.gov/news-events/press-announcements/fda-approves-new-medication-chronic-weight-management'),
 'zep_osa': ('Eli Lilly', 'Zepbound now available in a multi-dose KwikPen, Feb 23, 2026', 'https://investor.lilly.com/node/53951'),
 'drugsfda': ('FDA', 'Drugs@FDA: FDA-approved drugs', 'https://www.accessdata.fda.gov/scripts/cder/daf/'),
 'egrifta': ('FDA', 'EGRIFTA (tesamorelin) prescribing information', 'https://www.accessdata.fda.gov/drugsatfda_docs/label/2012/022505s004lbl.pdf'),
 'medline_tesa': ('MedlinePlus', 'Tesamorelin injection', 'https://medlineplus.gov/druginfo/meds/a611035.html'),
 'wegovy_cv': ('FDA', 'FDA approves first treatment to reduce risk of serious heart problems specifically in adults with obesity or overweight, Mar 8, 2024', 'https://www.fda.gov/news-events/press-announcements/fda-approves-first-treatment-reduce-risk-serious-heart-problems-specifically-adults-obesity-or'),
 'lbl_wegovy': ('FDA', 'WEGOVY (semaglutide) prescribing information', 'https://www.accessdata.fda.gov/drugsatfda_docs/label/2026/215256Orig1s029,%20218316Orig1s005lbl.pdf'),
 'lbl_zepbound': ('FDA', 'ZEPBOUND (tirzepatide) prescribing information', 'https://www.accessdata.fda.gov/drugsatfda_docs/label/2024/217806s003lbl.pdf'),
 'lbl_mounjaro': ('FDA', 'MOUNJARO (tirzepatide) prescribing information', 'https://www.accessdata.fda.gov/drugsatfda_docs/label/2026/215866Orig1s052lbl.pdf'),
 'lbl_ozempic': ('FDA', 'OZEMPIC (semaglutide) prescribing information', 'https://www.accessdata.fda.gov/drugsatfda_docs/label/2025/209637s035%2C209637s037lbl.pdf'),
 'lbl_rybelsus': ('FDA', 'RYBELSUS (semaglutide) tablets prescribing information', 'https://www.accessdata.fda.gov/drugsatfda_docs/label/2026/213051Orig1s030lbl.pdf'),
 'lbl_saxenda': ('FDA', 'SAXENDA (liraglutide) prescribing information', 'https://www.accessdata.fda.gov/drugsatfda_docs/label/2026/206321s025lbl.pdf'),
 'lbl_egrifta': ('FDA', 'EGRIFTA WR (tesamorelin) prescribing information', 'https://www.accessdata.fda.gov/drugsatfda_docs/label/2025/022505s020lbl.pdf'),
 'lbl_vyleesi': ('FDA', 'Drug Trials Snapshots: VYLEESI', 'https://www.fda.gov/drugs/drug-safety-and-availability/drug-trials-snapshots-vyleesi'),
 'lbl_foundayo': ('FDA', 'FOUNDAYO (orforglipron) prescribing information', 'https://www.accessdata.fda.gov/drugsatfda_docs/nda/2026/220934Orig1s000Lbl.pdf'),
 'foundayo_ok': ('FDA', 'FOUNDAYO approval letter, NDA 220934, Apr 1, 2026', 'https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/220934Orig1s000ltr.pdf'),
 'foundayo_price': ('Eli Lilly', 'FDA approves Lilly\'s Foundayo (orforglipron), Apr 1, 2026', 'https://investor.lilly.com/news-releases/news-release-details/fda-approves-lillys-foundayotm-orforglipron-only-glp-1-pill'),
 'ours': ('Peptide Chooser', 'Online clinic prices and FDA statuses we track, checked ' + CHK + '', ''),
}
# one entry per product in a pair
P = {
 'wegovy': dict(name='Wegovy', ing='Semaglutide', ing_sl='semaglutide', maker='Novo Nordisk', st=('ok', 'FDA approved'),
                use='Weight loss (chronic weight management); also, as the injection, to lower the risk of heart death, heart attack and stroke in adults with heart disease and obesity or overweight{s:wegovy_cv}',
                how='Weekly injection pen, or a daily pill', price='$149/mo', price_note='Wegovy pill at NovoCare Pharmacy; pens from $199 for the first 2 months', clinics=5),
 'zepbound': dict(name='Zepbound', ing='Tirzepatide', ing_sl='tirzepatide', maker='Eli Lilly', st=('ok', 'FDA approved'),
                  use='Weight loss (chronic weight management); also obstructive sleep apnea in adults with obesity{s:zep_osa}',
                  how='Weekly injection (pen or KwikPen)', price=ZEP + '/mo', price_note='Zepbound pen at ' + _seller('Zepbound'), clinics=_BP['Zepbound']['clinics']),
 'mounjaro': dict(name='Mounjaro', ing='Tirzepatide', ing_sl='tirzepatide', maker='Eli Lilly', st=('ok', 'FDA approved'),
                  use='Type 2 diabetes (blood sugar), not approved for weight loss on its own', how='Weekly injection pen', price=MOU + '/mo', price_note='at ' + _seller('Mounjaro') + '; most clinics sell Zepbound instead', clinics=_BP['Mounjaro']['clinics']),
 'ozempic': dict(name='Ozempic', ing='Semaglutide', ing_sl='semaglutide', maker='Novo Nordisk', st=('ok', 'FDA approved'),
                 use='Type 2 diabetes (blood sugar), not approved for weight loss on its own', how='Weekly injection pen', price='$349/mo', price_note='Ozempic pen at NovoCare Pharmacy, $199 for the first 2 months', clinics=4),
 'rybelsus': dict(name='Rybelsus', ing='Semaglutide', ing_sl='semaglutide', maker='Novo Nordisk', st=('ok', 'FDA approved'),
                  use='Type 2 diabetes (blood sugar), not approved for weight loss', how='Daily pill', price='', price_note='Not sold by the online clinics we track', clinics=0),

 'wegovy-pill': dict(name='Wegovy pill', ing='Semaglutide', ing_sl='semaglutide', maker='Novo Nordisk', st=('ok', 'FDA approved'),
                     use='Weight loss (chronic weight management) and lowering heart risk in adults with obesity or overweight{s:lbl_wegovy}', how='Daily pill', price='$149/mo', price_note='at NovoCare Pharmacy', clinics=5),
 'foundayo': dict(name='Foundayo', ing='Orforglipron', ing_sl='', maker='Eli Lilly', st=('ok', 'FDA approved'),
                  use='Weight loss (chronic weight management) in adults with obesity, or overweight with a weight-related health problem{s:foundayo_ok}', how='Daily pill, no food or water rules',
                  price='$149/mo', price_note='LillyDirect self-pay, lowest dose', clinics=None, peptide=False),
}
for sl in ['sermorelin', 'tesamorelin', 'ipamorelin', 'semax', 'selank']:
    x = IT[sl]; s0 = x['st'][0]
    P[sl] = dict(name=x['name'], ing=x['name'], ing_sl=sl, maker='', st=(s0[0], s0[1]), stnote=s0[2],
                 price=(x['price'][0] + '/mo') if x.get('price') else '', price_note=(f'at {x["ncl"]} online clinics' if x.get('ncl') else 'Not sold by the online clinics we track'), clinics=x.get('ncl', 0))
P['sermorelin'].update(use='None today: the approved brand was taken off the market years ago. Clinics prescribe a pharmacy-made version for growth hormone.', how='Injection (also tablets from some clinics)')
P['tesamorelin'].update(maker='Theratechnologies (Egrifta)', use='Reducing excess belly fat in people with HIV and lipodystrophy. It is not a weight-loss drug.', how='Daily injection')
P['ipamorelin'].update(use='None. On the FDA list of substances with safety concerns.', how='Injection (research-use vials)')
P['semax'].update(use='None. Sold for memory and focus, which has not been proven in people.', how='Nasal spray')
P['selank'].update(use='None. Sold for anxiety, which has not been proven in people.', how='Nasal spray')

PAIRS = [
 dict(slug='wegovy-vs-zepbound', a='wegovy', b='zepbound', vol=35600, goal=('/weight-loss/', 'weight loss'),
      sub='Semaglutide vs tirzepatide for weight loss: results, price and which to pick',
      short='Both are FDA-approved weekly shots for weight loss. In the only head-to-head trial, people on Zepbound lost more weight: 20.2% of body weight on average after 72 weeks, against 13.7% on Wegovy.{s:surmount5} Wegovy also comes as a daily pill and starts cheaper at the clinics we track.',
      rows=[('Head-to-head result', 'Lost 13.7% of body weight on average (72 weeks){s:surmount5}', 'Lost 20.2% of body weight on average (72 weeks){s:surmount5}')],
      pick_a=['You want a pill instead of a shot', 'Price matters most: plans start lower', 'You want the option with heart-risk approval'],
      pick_b=['You want the largest average weight loss in trials', 'You also have obstructive sleep apnea', 'Weekly shots are fine for you'],
      faq=[('Is Zepbound better than Wegovy?', 'In the SURMOUNT-5 trial of 751 adults with obesity and no diabetes, people on Zepbound lost 20.2% of body weight on average after 72 weeks, against 13.7% on Wegovy.{s:surmount5} "Better" also depends on price, side effects and whether you want a pill; a doctor can help you choose.'),
           ('Are Wegovy and Zepbound the same?', 'No. Wegovy is semaglutide (Novo Nordisk) and acts on one gut hormone, GLP-1. Zepbound is tirzepatide (Eli Lilly) and acts on two, GIP and GLP-1. Both are FDA approved for weight loss.{s:zep}'),
           ('Which is cheaper, Wegovy or Zepbound?', 'At the online clinics we track, Wegovy starts at $149 a month (the pill at NovoCare Pharmacy) and Zepbound at ' + ZEP + ' a month (the pen at ' + _seller('Zepbound') + '), checked ' + CHK + '.{s:ours}'),
           ('Can I switch from Wegovy to Zepbound?', 'Yes, but only through your prescriber, with a new prescription. Each brand has its own dose steps on its FDA label, so your prescriber decides where you start. Do not take the two together: the labels say not to combine them with another GLP-1 medicine.{s:lbl_zepbound}')]),
 dict(slug='mounjaro-vs-zepbound', a='mounjaro', b='zepbound', vol=23800, goal=('/weight-loss/', 'weight loss'),
      sub='Same medicine, two brands: what is different and which one you get',
      short='Mounjaro and Zepbound are the same medicine, tirzepatide, made by Eli Lilly. Mounjaro is approved for type 2 diabetes; Zepbound is approved for weight loss and sleep apnea with obesity.{s:zep} For weight loss, Zepbound is the one prescribed.',
      rows=[('Same ingredient?', 'Yes: tirzepatide', 'Yes: tirzepatide')],
      pick_a=['You have type 2 diabetes and need blood-sugar control', 'Your insurance covers it for diabetes'],
      pick_b=['You want a weight-loss prescription', 'You have obstructive sleep apnea and obesity', 'You pay out of pocket at an online clinic'],
      faq=[('Is Mounjaro the same as Zepbound?', 'Yes, they contain the same medicine, tirzepatide, from Eli Lilly. The FDA approved it as Mounjaro for type 2 diabetes and as Zepbound for weight management.{s:zep}'),
           ('Why do clinics prescribe Zepbound and not Mounjaro?', 'Zepbound is the brand approved for weight loss. Of the clinics we track, 5 sell Zepbound and 1 sells Mounjaro.{s:ours}'),
           ('Is Mounjaro or Zepbound cheaper?', 'At the clinics we track, Zepbound starts at ' + ZEP + ' a month and Mounjaro at ' + MOU + ' a month, checked ' + CHK + '.{s:ours}')]),
 dict(slug='ozempic-vs-wegovy', a='ozempic', b='wegovy', vol=9900, goal=('/weight-loss/', 'weight loss'),
      sub='Same medicine, two brands: diabetes or weight loss',
      short='Ozempic and Wegovy are the same medicine, semaglutide, made by Novo Nordisk. Ozempic is approved for type 2 diabetes; Wegovy is approved for weight loss and is given at higher doses.{s:drugsfda} Wegovy also comes as a pill.',
      rows=[('Same ingredient?', 'Yes: semaglutide', 'Yes: semaglutide')],
      pick_a=['You have type 2 diabetes', 'Your insurance covers it for diabetes'],
      pick_b=['You want a weight-loss prescription', 'You want a pill option', 'You want the heart-risk approval for people with excess weight'],
      faq=[('Is Ozempic the same as Wegovy?', 'Both contain semaglutide from Novo Nordisk. Ozempic is approved for type 2 diabetes and Wegovy for weight management, at higher doses.{s:drugsfda}'),
           ('Can I get Ozempic for weight loss?', 'Ozempic is not approved for weight loss on its own; Wegovy is. A doctor decides which one fits you.'),
           ('Which is cheaper, Ozempic or Wegovy?', 'At NovoCare Pharmacy both pens cost $199 for the first 2 months, then $349 a month; the Wegovy pill is $149 a month, checked ' + CHK + '.{s:ours} See also our <a href="/learn/ozempic-vs-wegovy-price/">Ozempic vs Wegovy price guide</a>.')]),
 dict(slug='ozempic-vs-mounjaro', a='ozempic', b='mounjaro', vol=9900, goal=('/weight-loss/', 'weight loss'),
      sub='Semaglutide vs tirzepatide for type 2 diabetes',
      short='Both are FDA-approved weekly shots for type 2 diabetes. Ozempic is semaglutide (Novo Nordisk); Mounjaro is tirzepatide (Eli Lilly). In a head-to-head trial in type 2 diabetes, tirzepatide lowered blood sugar and weight more than semaglutide.{s:surpass2}',
      rows=[('Head-to-head result', 'Less effect on blood sugar and weight than tirzepatide (SURPASS-2){s:surpass2}', 'More effect on blood sugar and weight than semaglutide (SURPASS-2){s:surpass2}')],
      pick_a=['Price matters: plans start lower at the clinics we track', 'You want the brand with more clinics selling it'],
      pick_b=['You want the larger effect on blood sugar and weight seen in trials', 'Your insurance covers it'],
      faq=[('Is Mounjaro stronger than Ozempic?', 'In the SURPASS-2 trial in people with type 2 diabetes, tirzepatide (Mounjaro) lowered blood sugar and body weight more than semaglutide (Ozempic).{s:surpass2}'),
           ('Can I switch from Ozempic to Mounjaro?', 'Yes, but only through your prescriber, with a new prescription. Each brand has its own dose steps on its FDA label, so your prescriber decides where you start. Do not take the two together.{s:lbl_mounjaro}'),
           ('Are Ozempic and Mounjaro approved for weight loss?', 'No, both are approved for type 2 diabetes. For weight loss, the same medicines are approved as Wegovy and Zepbound.'),
           ('Which is cheaper, Ozempic or Mounjaro?', 'At the clinics we track, Ozempic starts at $349 a month and Mounjaro at ' + MOU + ' a month, checked ' + CHK + '.{s:ours}')]),
 dict(slug='rybelsus-vs-ozempic', a='rybelsus', b='ozempic', vol=2400, goal=('/weight-loss/pills/', 'GLP-1 pills'),
      sub='Semaglutide as a daily pill or a weekly shot',
      short='Rybelsus and Ozempic are both semaglutide from Novo Nordisk, approved for type 2 diabetes. Rybelsus is a pill you take every day; Ozempic is a shot you take once a week.{s:drugsfda} Neither is approved for weight loss on its own.',
      rows=[('Same ingredient?', 'Yes: semaglutide', 'Yes: semaglutide')],
      pick_a=['You do not want injections', 'You can take a pill at the same time every day'],
      pick_b=['You prefer one shot a week to a daily pill', 'You want it from an online clinic'],
      faq=[('Is Rybelsus the same as Ozempic?', 'Both are semaglutide for type 2 diabetes. Rybelsus is a daily pill and Ozempic a weekly injection.{s:drugsfda}'),
           ('Is there a semaglutide pill for weight loss?', 'Yes: the Wegovy pill is approved for weight loss. Rybelsus is approved only for type 2 diabetes. See our <a href="/weight-loss/pills/">GLP-1 pills page</a>.'),
           ('Where can I get Ozempic online?', 'Of the clinics we track, 4 sell Ozempic; NovoCare Pharmacy starts at $199 for the first 2 months, then $349 a month.{s:ours}')]),
 dict(slug='sermorelin-vs-tesamorelin', a='sermorelin', b='tesamorelin', vol=7700, goal=('/growth-hormone/', 'growth hormone'),
      sub='Two growth-hormone-releasing peptides: FDA status, use and price',
      short='Both make your body release more growth hormone. Tesamorelin is FDA approved, as Egrifta, to reduce excess belly fat in people with HIV and lipodystrophy.{s:egrifta} Sermorelin has no approved product on the market; online clinics prescribe a pharmacy-made version.{s:ours}',
      rows=[('Approved product', 'None on the market', 'Egrifta{s:egrifta}')],
      pick_a=['You want a prescription from an online clinic', 'Price matters: plans from $89 a month'],
      pick_b=['You have HIV with excess belly fat (its approved use)', 'You want an FDA-approved product'],
      faq=[('Is tesamorelin better than sermorelin?', 'They are not tested against each other. Tesamorelin is approved only to reduce excess belly fat in people with HIV and lipodystrophy;{s:egrifta} sermorelin has no approved product on the market.{s:ours}'),
           ('Is tesamorelin used for weight loss?', 'No. Tesamorelin is not used to help with weight loss.{s:medline_tesa}'),
           ('Can I get sermorelin online?', 'Yes, with a prescription: 13 of the online clinics we track prescribe pharmacy-made sermorelin, from $89 a month, checked ' + CHK + '.{s:ours}')]),
 dict(slug='semax-vs-selank', a='semax', b='selank', vol=5100, goal=('/peptides/', 'peptides'),
      sub='Two nasal-spray peptides sold for focus and anxiety: what is legal',
      short='Neither is FDA approved. HHS said on Oct 30, 2026 it does not plan to act against licensed pharmacies that make Semax for one patient on a prescription, under 10 conditions; that is not approval.{s:ours} Selank may not be made by pharmacies: its nomination was withdrawn.{s:ours}',
      rows=[('Can a pharmacy make it?', 'Yes, for one patient on a prescription, under HHS conditions', 'No')],
      pick_a=['You want a prescription from an online clinic', 'Its claims (memory, focus) are studied, not proven'],
      pick_b=['Only sold as research-use vials, not for people', 'No legal prescription route in the US'],
      faq=[('Is Semax or Selank FDA approved?', 'No, neither is FDA approved.{s:ours}'),
           ('Can I get Semax legally?', 'Some online clinics prescribe pharmacy-made Semax: 5 of the clinics we track, from $129 a month, checked ' + CHK + '.{s:ours}'),
           ('Can I get Selank legally?', 'Not from a US pharmacy: its nomination was withdrawn, so pharmacies may not make it.{s:ours} It is sold only as research-use vials, which are not for people.')]),
 dict(slug='tesamorelin-vs-ipamorelin', a='tesamorelin', b='ipamorelin', vol=2900, goal=('/growth-hormone/', 'growth hormone'),
      sub='An approved growth-hormone peptide against one with FDA safety concerns',
      short='Tesamorelin is FDA approved, as Egrifta, to reduce excess belly fat in people with HIV and lipodystrophy.{s:egrifta} Ipamorelin has no approved product and is on the FDA list of substances with safety concerns.{s:ours}',
      rows=[('Approved product', 'Egrifta{s:egrifta}', 'None')],
      pick_a=['You have HIV with excess belly fat (its approved use)', 'You want an FDA-approved product'],
      pick_b=['Not recommended: no approved product and FDA safety concerns', 'Sold only as research-use vials'],
      faq=[('Is ipamorelin FDA approved?', 'No. It is on the FDA list of substances with safety concerns, and outsourcing pharmacies may not make it.{s:ours}'),
           ('What is tesamorelin approved for?', 'Reducing excess abdominal fat in people with HIV and lipodystrophy.{s:egrifta} It is not used for weight loss.{s:medline_tesa}')]),
]
PAIRS.append(dict(slug='foundayo-vs-wegovy-pill', a='foundayo', b='wegovy-pill', vol=2700, goal=('/weight-loss/pills/', 'GLP-1 pills'),
      sub='The two FDA-approved weight-loss pills: what is different',
      short='Both are daily pills approved for weight loss in adults with obesity or overweight. The Wegovy pill is semaglutide, a peptide. Foundayo is orforglipron, a small molecule, not a peptide, and it has no food or water rules.{s:foundayo_price} Both start at $149 a month self-pay.{s:foundayo_price}',
      rows=[('Is it a peptide?', 'No: orforglipron is a small molecule{s:foundayo_price}', 'Yes: semaglutide')],
      pick_a=['You do not want rules about food and water around your pill', 'You get it through LillyDirect'],
      pick_b=['You want the pill that is also approved to lower heart risk', 'You want a peptide from a clinic we track'],
      faq=[('Is Foundayo or Wegovy pill FDA approved?', 'Both are. The FDA approved Foundayo on April 1, 2026, for weight loss in adults with obesity, or overweight with a weight-related health problem.{s:foundayo_ok} The Wegovy pill is approved for weight loss and to lower heart risk.{s:lbl_wegovy}'),
           ('Is Foundayo a peptide?', 'No. Foundayo (orforglipron) is a small-molecule GLP-1 pill, not a peptide.{s:foundayo_price} The Wegovy pill is semaglutide, which is a peptide.'),
           ('How much does Foundayo cost?', 'Eli Lilly lists self-pay from $149 a month for the lowest dose, and as little as $25 a month with commercial insurance and its savings card.{s:foundayo_price}'),
           ('Can I take Foundayo with Wegovy?', 'No. The Foundayo label says not to use it with another GLP-1 medicine.{s:lbl_foundayo}')]))
CHEV = '<span class="fq-ic" aria-hidden="true"><svg width="14" height="14" viewBox="0 0 14 14"><path d="M3 5l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span>'
CHIP = {'ok': 'chip-ok', 'warn': 'chip-warn', 'info': 'chip-info'}
def av(p):
    n = P[p]['name']; t = n.split('-')[0][:4] if '-' in n else n[:2]
    return f'<span class="cp2-av" aria-hidden="true">{E(t)}</span>'
def side(p):
    x = P[p]
    return (f'<div class="cp2-side">{av(p)}<b>{E(x["name"])}</b><small>{(E(x["ing"]) + (" · " + E(x["maker"]) if x["maker"] else "")) if x["ing"] != x["name"] else (E(x["maker"]) or "&nbsp;")}</small>'
            f'<span class="chip {CHIP.get(x["st"][0], "chip-neutral")}">{E(x["st"][1])}</span>'
            + (f'<span class="cp2-fr">Clinics from <b>{E(x["price"])}</b></span>' if x['price'] else '<span class="cp2-fr">No online clinic</span>') + '</div>')
def build(pr):
    a, b = pr['a'], pr['b']; A, B = P[a], P[b]; slug = pr['slug']; url = f'/compare/{slug}/'
    used = []
    def cite(t):
        def f(m):
            k = m.group(1)
            if k not in used: used.append(k)
            n = used.index(k) + 1
            return f' <a class="ref" href="#src-{n}" data-n="{n}">Source</a>'
        return re.sub(r'\{s:(\w+)\}', f, t)
    title = f'{A["name"]} vs {B["name"]}: Differences, Results and Price (2026)'
    desc = re.sub(r'\{s:\w+\}', '', pr['short'])[:155].rsplit(' ', 1)[0] + '…'
    lk = lambda X: f'<a href="/peptides/{X["ing_sl"]}/">{E(X["ing"])}</a>' if X['ing_sl'] else E(X['ing'])
    rows = [('Active ingredient', lk(A), lk(B)),
            ('FDA status', f'<span class="chip {CHIP.get(A["st"][0], "chip-neutral")}">{E(A["st"][1])}</span>', f'<span class="chip {CHIP.get(B["st"][0], "chip-neutral")}">{E(B["st"][1])}</span>'),
            ('Approved for', A['use'], B['use']), ('How you take it', E(A['how']), E(B['how']))]
    if A['maker'] or B['maker']: rows.insert(1, ('Made by', E(A['maker'] or 'Not listed'), E(B['maker'] or 'Not listed')))
    rows += [(k, x, y) for k, x, y in pr['rows']]
    rows.append(('Online clinics from', (f'<b>{E(A["price"])}</b><small>{E(A["price_note"])}</small>' if A['price'] else f'<small>{E(A["price_note"])}</small>') + '{s:ours}',
                 (f'<b>{E(B["price"])}</b><small>{E(B["price_note"])}</small>' if B['price'] else f'<small>{E(B["price_note"])}</small>')))
    table = ('<div class="np-tw"><table class="np-t"><caption class="pv-sr">' + E(A['name']) + ' and ' + E(B['name']) + ' compared</caption><thead><tr><th scope="col"></th>'
             f'<th scope="col">{E(A["name"])}</th><th scope="col">{E(B["name"])}</th></tr></thead><tbody>'
             + ''.join(f'<tr><th scope="row">{k}</th><td data-l="{E(A["name"])}">{cite(x)}</td><td data-l="{E(B["name"])}">{cite(y)}</td></tr>' for k, x, y in rows) + '</tbody></table></div>')
    pick = ('<div class="np-picks">' + ''.join(f'<div class="np-pick"><p class="np-ph">Pick {E(P[k]["name"])} if</p><ul>' + ''.join(f'<li>{E(t)}</li>' for t in lst) + '</ul></div>'
                                              for k, lst in [(a, pr['pick_a']), (b, pr['pick_b'])]) + '</div>')
    faq_items = [(q, cite(ans)) for q, ans in pr['faq']]
    short = cite(pr['short'])
    srcs = ''.join(f'<li id="src-{i+1}" value="{i+1}">{E(SRC[k][0])}, {E(SRC[k][1])}' + (f' <a href="{SRC[k][2]}" rel="nofollow">{SRC[k][2]}</a>' if SRC[k][2] else '') + '</li>' for i, k in enumerate(used))
    others = [p for p in PAIRS if p['slug'] != slug][:4]
    rel = ''.join(f'<li><a href="/compare/{p["slug"]}/">{E(P[p["a"]]["name"])} vs {E(P[p["b"]]["name"])}</a></li>' for p in others)
    goal_href, goal_name = pr['goal']
    main = (f'<section class="section np-hero"><div class="wrap"><h1>{E(A["name"])} vs {E(B["name"])} <span class="pp-h1s">{E(pr["sub"])}</span></h1>'
            f'<p class="small meta"><a href="/about/">Peptide Chooser editorial team</a>. Checked Dec 2, 2026.</p>'
            f'<div class="np-vs cp2-big"><div class="cp2-vs">{side(a)}<span class="cp2-x" aria-hidden="true">vs</span>{side(b)}</div></div>'
            f'<section class="np-short" aria-labelledby="short-h"><h2 id="short-h">Short answer</h2><p>{short}</p></section></div></section>'
            f'<section class="section np-sec"><div class="wrap"><h2>{E(A["name"])} and {E(B["name"])} side by side</h2>{table}'
            f'<h2>Which to pick</h2>{pick}<p class="np-note">This compares facts, not your health. A doctor decides what fits you. None of this is medical advice.</p>'
            f'<div class="btn-row np-cta"><a class="btn btn-action" href="{goal_href}">See {E(goal_name)} options at online clinics</a><a class="btn btn-line" href="/compare/peptides/">All comparisons</a></div></div></section>'
            '<section class="section pv-faq2 lg-faq" id="faq"><div class="wrap"><div class="fq-main seller-sec faq"><h2>Questions about ' + E(A['name']) + ' and ' + E(B['name']) + '</h2><div class="faq-list">'
            + ''.join(f'<details class="faq-item"><summary><h3>{E(q)}</h3>{CHEV}</summary><div class="fq-a"><p>{ans}</p></div></details>' for q, ans in faq_items) + '</div></div></div></section>'
            '<section class="section np-src"><div class="wrap"><section class="related" aria-labelledby="related-h"><h2 id="related-h" class="h-sources">More comparisons</h2><ul>' + rel + '</ul></section>'
            '<section class="guide-sources" aria-labelledby="sources-h"><h2 id="sources-h" class="h-sources">Sources</h2><ol class="small sources">' + srcs + '</ol></section></div></section>')
    base = open(f'{R}/compare/index.html', encoding='utf-8').read()
    s = base
    s = re.sub(r'<title>.*?</title>', f'<title>{E(title)}</title>', s, count=1, flags=re.S)
    s = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + E(desc), s, count=1)
    s = re.sub(r'(og:title" content=")[^"]*', lambda m: m.group(1) + E(title), s, count=1)
    s = re.sub(r'(og:description" content=")[^"]*', lambda m: m.group(1) + E(desc), s, count=1)
    s = re.sub(r'(<link rel="canonical" href=")[^"]*', lambda m: m.group(1) + SITE + url, s, count=1)
    s = re.sub(r'(og:url" content=")[^"]*', lambda m: m.group(1) + SITE + url, s, count=1)
    crumbs = [("Home", "/"), ("Compare", "/compare/"), ("Compare peptides", "/compare/peptides/"), (f'{A["name"]} vs {B["name"]}', url)]
    nav = '<nav class="crumbs wrap" aria-label="Breadcrumb">' + '<span aria-hidden="true">/</span>'.join(f'<a href="{h}">{E(n)}</a>' for n, h in crumbs[:-1]) + f'<span aria-hidden="true">/</span><span aria-current="page">{E(crumbs[-1][0])}</span></nav>'
    s = re.sub(r'<nav class="crumbs wrap" aria-label="Breadcrumb">.*?</nav>', lambda m: nav, s, count=1, flags=re.S)
    s = re.sub(r'<script type="application/ld\+json">\{"@context": "https://schema.org", "@type": "(BreadcrumbList|ItemList|FAQPage)".*?</script>', '', s, flags=re.S)
    ld = [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + h} for i, (n, h) in enumerate(crumbs)]},
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub(r'<[^>]+>', '', ans).replace(' Source', '')}} for q, ans in faq_items]}]
    s = s.replace('</head>', ''.join('<script type="application/ld+json">' + json.dumps(x) + '</script>' for x in ld) + '\n</head>', 1)
    s = re.sub(r'(<main id="main">).*?(</main>)', lambda m: m.group(1) + main + m.group(2), s, count=1, flags=re.S)
    os.makedirs(f'{R}/compare/{slug}', exist_ok=True)
    open(f'{R}/compare/{slug}/index.html', 'w', encoding='utf-8').write(s)
for pr in PAIRS: build(pr)
json.dump(dict(P=P, PAIRS=PAIRS, SRC=SRC), open(f'{PV}/_newpairs_full.json', 'w'))
json.dump([dict(slug=p['slug'], a=p['a'], b=p['b'], vol=p['vol'], sub=p['sub'], P={k: dict(name=P[k]['name'], ing=P[k]['ing'], st=list(P[k]['st'])) for k in (p['a'], p['b'])}) for p in PAIRS], open(f'{PV}/_newpairs.json', 'w'))
print('new pairs:', len(PAIRS))
