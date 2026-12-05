# Legal pages (local preview, owner Dec 3 2026; text to be reviewed by a lawyer before it goes live):
# /terms/ (Terms of use), /consumer-health-data/ (Washington, Nevada and Connecticut consumer health data privacy policy),
# privacy policy additions (Do Not Track and Global Privacy Control; how we tell you about changes; effective date),
# and a Cookie settings panel with an Analytics switch on every page.
import sys, os, re, glob
R = sys.argv[1]; SITE = 'https://peptidechooser.com'
OP = 'Flywheel Solutions, LLC, 81990 Overseas Highway, Ste. 202, Islamorada, FL 33036, USA'
MAIL = '<a href="mailto:hello@peptidechooser.com">hello@peptidechooser.com</a>'
TERMS = f'''<h1>Terms of use</h1>
<p class="lede">The rules for using peptidechooser.com. By using the site, you agree to them.</p>
<p class="small meta">Effective Dec 3, 2026</p>
<h2>Who we are</h2>
<p>Peptide Chooser is operated by {OP}. "We" and "us" mean Flywheel Solutions, LLC. "You" means anyone who uses the site.</p>
<h2>What this site is</h2>
<p>Peptide Chooser compares peptide products, the companies that sell them and the online clinics that prescribe them. We publish facts with their sources: FDA status, prices, lab reports and FDA warning letters. We do not sell, make or ship any product.</p>
<h2>Not medical advice</h2>
<p>Everything on this site is general information. It is not medical advice, diagnosis or treatment, and it does not create a doctor-patient relationship. We do not give doses. Do not start, stop or combine any treatment without talking to a licensed clinician. In an emergency, call 911.</p>
<p>Some products listed on this site are not approved by the FDA, and some are sold as "research use only", which means they are not meant for people. Listing a product or a seller is not a recommendation to use it.</p>
<h2>Prices and information from others</h2>
<p>Prices, plans, lab reports and other details come from sellers, clinics and public records. We show the date we last checked each one. They can change or be wrong after that date, so check with the seller before you buy. We are not responsible for what a seller or clinic sells, says or does.</p>
<h2>Links to other sites and paid links</h2>
<p>Links to other sites open pages we do not control. Some of these links are paid links: if you buy through one, the seller may pay us a commission. Paid links are labeled, and they never change our ratings. <a href="/disclosure/">How we make money</a> explains this in full. Any purchase is between you and the seller, under the seller's own terms.</p>
<h2>How you may use the site</h2>
<p>You may read, share and link to our pages for personal use. You may not:</p>
<ul>
<li>copy or republish our data, ratings or text in bulk, or use automated tools to collect it, without our written permission;</li>
<li>use the site in a way that breaks the law or harms the site or other people;</li>
<li>try to get into parts of the site or our systems that are not public.</li>
</ul>
<h2>Our content</h2>
<p>The text, data, ratings, design and logo on this site belong to us or are used with permission. Facts from public sources, such as FDA records, stay public. If you quote us, link to the page you quote.</p>
<h2>No warranty</h2>
<p>We work to keep the site accurate and up to date, but we provide it "as is" and "as available". To the extent the law allows, we make no promise that the site is complete, error-free or always available.</p>
<h2>Limit of liability</h2>
<p>To the extent the law allows, we are not liable for any indirect, incidental or consequential loss, or for any loss that comes from a product, seller or clinic you find through the site. If we are found liable anyway, our total liability to you is limited to $100.</p>
<h2>Corrections</h2>
<p>If you find an error, email {MAIL} with your source. We check it and list confirmed fixes on our <a href="/corrections/">corrections page</a>.</p>
<h2>Changes to these terms</h2>
<p>We may change these terms. When we do, we update the date at the top of this page and, for a material change, show a notice on the site for at least 30 days. The terms in force on the day you use the site apply to that use.</p>
<h2>Law and disputes</h2>
<p>The laws of the State of Florida, USA, apply to these terms, without regard to conflict-of-law rules. Any dispute goes to the state or federal courts in Florida, unless the law where you live gives you the right to bring it elsewhere.</p>
<h2>Contact</h2>
<p>{MAIL} · {OP}</p>'''
CHD = f'''<h1>Consumer health data privacy policy</h1>
<p class="lede">How we handle consumer health data under the laws of Washington (My Health My Data Act), Nevada and Connecticut.</p>
<p class="small meta">Effective Dec 3, 2026</p>
<h2>What consumer health data we collect</h2>
<p>We do not ask for health information, and you cannot enter any on this site. Some ordinary website data may still count as consumer health data under these laws, because it can show an interest in a health topic:</p>
<ul>
<li>the pages you visit on topics such as weight loss, hair loss, skin or sex drive, and the buttons you click there, including paid links;</li>
<li>information you choose to put in an email to us.</li>
</ul>
<h2>Why we collect it</h2>
<ul>
<li>To count visits and see which pages help people, so we can improve them.</li>
<li>To count clicks on paid links, so we can report them to affiliate networks.</li>
<li>To answer your email.</li>
</ul>
<h2>Where it comes from</h2>
<p>From you: your browser, when you use the site, and your emails. Page visits and clicks are collected only after you turn analytics on, with "Accept" on our cookie notice or in "Cookie preferences". Until then we collect none of it.</p>
<h2>What we share, and with whom</h2>
<ul>
<li>Page visits and clicks: with Google (Google Analytics), our analytics provider, which processes them for us.</li>
<li>When you click a paid link: the address of the page you clicked from goes to the affiliate network and the seller. It carries nothing about you.</li>
<li>Emails: with our email providers, which store them for us.</li>
</ul>
<p>We do not sell consumer health data, and we do not use it for advertising.</p>
<h2>Your rights and how to use them</h2>
<p>You can ask us to confirm whether we collect or share your consumer health data, to see it, to get a list of everyone we shared it with, to delete it, and to withdraw your consent. Email {MAIL}. We answer within 45 days. If we say no, you can appeal by replying to our answer; if the appeal does not resolve it, you can contact your state's attorney general.</p>
<p>You can also withdraw consent at any time: open "Cookie preferences" at the bottom of any page and switch analytics off.</p>'''
PRIV_ADD = ('<h2>Do Not Track and Global Privacy Control</h2>'
            '<p>We do not sell or share personal information and we do not track you across other websites, so a Do Not Track or Global Privacy Control signal from your browser has nothing to switch off. '
            'Analytics stay off until you turn them on yourself, with "Accept" on the cookie notice or the switch in "Cookie preferences" at the bottom of every page.</p>'
            '<h2>Consumer health data</h2>'
            '<p>Residents of Washington, Nevada and Connecticut: our <a href="/consumer-health-data/">consumer health data privacy policy</a> explains how these laws apply to us.</p>')
PRIV_CHANGES = ('<h2>Changes to this policy</h2>'
                '<p>When we change this policy, we update the date at the top. For a material change, we show a notice on the site for at least 30 days before it takes effect, and we never use data we already hold in a new way without asking you first.</p>')
def make(slug, title, desc, html, crumb):
    base = open(os.path.join(R, 'privacy', 'index.html'), encoding='utf-8').read()
    s = re.sub(r'<title>.*?</title>', f'<title>{title} | Peptide Chooser</title>', base, count=1, flags=re.S)
    s = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{desc}">', s, count=1)
    s = s.replace(f'{SITE}/privacy/', f'{SITE}/{slug}/')
    s = re.sub(r'(<meta property="og:title" content=")[^"]*', r'\g<1>' + title, s, count=1)
    s = re.sub(r'(<meta property="og:description" content=")[^"]*', r'\g<1>' + desc, s, count=1)
    s = s.replace('"name": "Privacy", "item"', f'"name": "{crumb}", "item"')
    s = re.sub(r'<span aria-current="page">Privacy[^<]*</span>', f'<span aria-current="page">{crumb}</span>', s, count=1)
    s = re.sub(r'(<main id="main">).*?(</main>)', lambda m: m.group(1) + f'\n<section class="page"><div class="wrap prose">\n{html}\n</div></section>\n' + m.group(2), s, count=1, flags=re.S)
    os.makedirs(os.path.join(R, slug), exist_ok=True)
    open(os.path.join(R, slug, 'index.html'), 'w', encoding='utf-8').write(s)
make('terms', 'Terms of use', 'The rules for using Peptide Chooser: not medical advice, prices from sellers, paid links, our content and the law that applies.', TERMS, 'Terms of use')
make('consumer-health-data', 'Consumer health data privacy policy', 'How Peptide Chooser handles consumer health data under Washington, Nevada and Connecticut law.', CHD, 'Consumer health data')
# privacy policy additions
f = os.path.join(R, 'privacy', 'index.html'); s = open(f, encoding='utf-8').read()
if 'Global Privacy Control' not in s:
    s = s.replace('<h2>Paid links</h2>', PRIV_ADD + '<h2>Paid links</h2>', 1)
    s = s.replace('<h2>Contact</h2>', PRIV_CHANGES + '<h2>Contact</h2>', 1)
    s = s.replace("You can change your mind by clearing the site's data in your browser; the notice will then appear again.", 'You can change your mind at any time with "Cookie preferences" at the bottom of every page.')
    s = re.sub(r'Last updated Nov 12, 2026', 'Last updated Dec 3, 2026 · Effective Dec 3, 2026', s, count=1)
    open(f, 'w', encoding='utf-8').write(s)
# Cookie settings on every page: a footer button opens a panel with an Analytics switch (off until the visitor turns it on and saves).
# Nothing is decided for the visitor: no automatic reject or accept from browser signals.
PANEL = ('<div class="ck-set" id="ck-set" hidden role="dialog" aria-modal="true" aria-labelledby="ck-set-h"><div class="ck-box">'
         '<div class="ck-top"><h2 id="ck-set-h">Cookie preferences</h2><button type="button" class="ck-x" id="ck-x" aria-label="Close">&times;</button></div>'
         '<p>Manage how Peptide Chooser uses cookies. Essential cookies are always on. You can change this at any time from "Cookie preferences" at the bottom of every page.</p>'
         '<div class="ck-row"><div><strong>Essential</strong><span>One value that remembers your choice. The site needs it to work.</span></div><span class="ck-sw ck-dis"><input type="checkbox" checked disabled role="switch" aria-label="Essential, always on"><span aria-hidden="true"></span></span></div>'
         '<div class="ck-row"><label for="ck-an"><strong>Analytics</strong><span>Google Analytics counts visits and clicks so we can see which pages help. No ads, no selling of data.</span></label>'
         '<span class="ck-sw"><input type="checkbox" id="ck-an" role="switch"><span aria-hidden="true"></span></span></div>'
         '<div class="ck-btns"><button type="button" class="btn btn-ink btn-sm" id="ck-save">Save preferences</button></div>'
         '<p class="ck-more"><a href="/privacy/">Privacy policy</a> · <a href="/consumer-health-data/">Consumer health data</a></p>'
         '</div></div>'
         '<script id="ck-set-js">(function(){var p=document.getElementById("ck-set"),sw=document.getElementById("ck-an"),last=null;'
         'function cur(){try{return localStorage.getItem("pc-consent");}catch(e){return null;}}'
         'function open(e){if(e)e.preventDefault();last=document.activeElement;sw.checked=cur()==="yes";p.hidden=false;sw.focus();}'
         'function close(){p.hidden=true;if(last&&last.focus)last.focus();}'
         'document.addEventListener("click",function(e){var t=e.target.closest&&e.target.closest("[data-ck-open]");if(t)open(e);});'
         'document.getElementById("ck-x").addEventListener("click",close);'
         'p.addEventListener("click",function(e){if(e.target===p)close();});'
         'document.addEventListener("keydown",function(e){if(e.key==="Escape"&&!p.hidden)close();});'
         'document.getElementById("ck-save").addEventListener("click",function(){var v=sw.checked?"yes":"no";try{localStorage.setItem("pc-consent",v);}catch(e){}'
         'var b=document.getElementById("cookie");if(b)b.hidden=true;'
         'if(v==="yes"){if(window.pcLoadGA)pcLoadGA();}else{if(window.gtag)gtag("consent","update",{analytics_storage:"denied"});'
         'document.cookie.split(";").forEach(function(c){var n=c.split("=")[0].trim();if(/^_ga/.test(n)){var h=location.hostname.split(".");for(var i=0;i<h.length;i++){var d=h.slice(i).join(".");document.cookie=n+"=;expires=Thu, 01 Jan 1970 00:00:00 GMT;path=/;domain="+d;}document.cookie=n+"=;expires=Thu, 01 Jan 1970 00:00:00 GMT;path=/";}});}'
         'close();});})();</script>')
n = 0
for f in glob.glob(f'{R}/**/*.html', recursive=True):
    s_ = open(f, encoding='utf-8').read(); t = s_
    if 'id="cookie"' not in s_: continue
    if 'id="ck-set"' not in s_:
        s_ = s_.replace('<div class="cookie" id="cookie"', PANEL + '<div class="cookie" id="cookie"', 1)
        # the notice gets a third button that opens the same settings
        s_ = s_.replace('data-consent="no">Reject</button></div>', 'data-consent="no">Reject</button><button class="btn btn-line btn-sm ck-set-btn" type="button" data-ck-open>Manage preferences</button></div>', 1)
    if s_ != t: open(f, 'w', encoding='utf-8').write(s_); n += 1
# sitemap
sm = os.path.join(R, 'sitemap-trust.xml')
if os.path.isfile(sm):
    x = open(sm, encoding='utf-8').read()
    for slug in ('terms', 'consumer-health-data'):
        if f'{SITE}/{slug}/' not in x: x = x.replace('</urlset>', f'<url><loc>{SITE}/{slug}/</loc><lastmod>2026-12-03</lastmod></url></urlset>')
    x = re.sub(r'(<loc>{}/privacy/</loc><lastmod>)[^<]*'.format(re.escape(SITE)), r'\g<1>2026-12-03', x)
    open(sm, 'w', encoding='utf-8').write(x)
print('legal docs: terms + consumer health data written; cookie settings on', n, 'pages')
