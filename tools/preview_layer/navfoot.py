# Header and footer (local preview, owner Dec 2 2026): "About" leaves the main menu; the about pages move to a footer column
# and to a small row at the bottom of the phone menu. Runs on every page.
import sys, os, re, glob
R = sys.argv[1]
def li_block(s, i):
    """the balanced <li>...</li> that opens at index i"""
    depth = 0
    for m in re.finditer(r'<(/?)li\b[^>]*>', s[i:]):
        depth += -1 if m.group(1) else 1
        if depth == 0: return i + m.end()
    return -1
META = ('<li class="nav-meta"><a href="/about/">About</a><a href="/how-we-rate/">How we rate</a>'
        '<a href="/disclosure/">How we make money</a><a href="/contact/">Contact</a></li>')
ABOUT_COL = ('<nav class="foot-col" aria-labelledby="foot-about-h"><h2 class="foot-h" id="foot-about-h">About us</h2><ul class="foot-links">'
             '<li><a href="/about/">About</a></li><li><a href="/how-we-rate/">How we rate</a></li><li><a href="/disclosure/">How we make money</a></li>'
             '<li><a href="/sources/">Sources</a></li><li><a href="/corrections/">Corrections</a></li><li><a href="/contact/">Contact</a></li></ul></nav>')
LEGAL_COL = ('<nav class="foot-col" aria-labelledby="foot-data-h"><h2 class="foot-h" id="foot-data-h">Data and legal</h2><ul class="foot-links">'
             '<li><a href="/fda-warning-letters/">FDA warning letters</a></li>'
             '<li><a href="/fda-warning-letters/feed.xml" target="_blank" rel="noopener" aria-describedby="new-tab">FDA warning letters feed<span class="ext-ic" aria-hidden="true"> ↗</span></a></li>'
             '<li><a href="/privacy/">Privacy</a></li><li><a href="/terms/">Terms of use</a></li>'
             '<li><a href="/consumer-health-data/">Consumer health data</a></li>'
             '<li><button type="button" class="foot-ck" data-ck-open>Cookie preferences</button></li></ul></nav>')
n = f_ = 0
for f in glob.glob(f'{R}/**/*.html', recursive=True):
    s = open(f, encoding='utf-8').read(); t = s
    i = s.find('aria-controls="nav-p-about"')
    if i > 0:
        j = s.rfind('<li class="nav-cat">', 0, i); k = li_block(s, j)
        if j > 0 and k > 0: s = s[:j] + META + s[k:]; n += 1
    s2 = re.sub(r'<nav class="foot-col" aria-labelledby="foot-trust-h">.*?</nav><nav class="foot-col" aria-labelledby="foot-data-h">.*?</nav>', ABOUT_COL + LEGAL_COL, s, count=1, flags=re.S)
    if s2 != s: s = s2; f_ += 1
    if s != t: open(f, 'w', encoding='utf-8').write(s)
print('menu without About:', n, 'pages; footer About us column:', f_, 'pages')
