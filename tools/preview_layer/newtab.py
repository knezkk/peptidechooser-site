"""Link target rule (2 Dec 2026): pages on peptidechooser.com open in the same tab; anything that leaves the site
(fda.gov, PubMed, clinic /out/ links, RSS) opens in a new tab with rel="noopener", a visible ↗ and a spoken
"opens in a new tab" (WCAG G201). Usage: python3 newtab.py <site folder>"""
import os, re, sys
root = sys.argv[1]
NT = '<span id="new-tab" hidden>Opens in a new tab</span>'
def fix(a_open, inner):
    h = re.search(r'href="([^"]*)"', a_open); h = h.group(1) if h else ""
    ext = (h.startswith("http") and "peptidechooser.com" not in h) or h.startswith("/out/") or h.endswith(".xml")
    if not ext:
        if 'target="_blank"' in a_open and h.startswith("/"):
            a_open = a_open.replace(' target="_blank"', "")
        return a_open, inner
    if 'target="_blank"' not in a_open: a_open = a_open[:-1] + ' target="_blank">'
    m = re.search(r'rel="([^"]*)"', a_open)
    if m:
        rel = m.group(1).split()
        if "noopener" not in rel: a_open = a_open.replace(m.group(0), 'rel="%s"' % " ".join(rel + ["noopener"]))
    else: a_open = a_open[:-1] + ' rel="noopener">'
    if "aria-describedby" not in a_open: a_open = a_open[:-1] + ' aria-describedby="new-tab">'
    if "↗" not in inner and "btn" not in a_open and "<img" not in inner and "<svg" not in inner:
        inner = inner + '<span class="ext-ic" aria-hidden="true"> ↗</span>'
    return a_open, inner
n = 0
for dp, _, fs in os.walk(root):
    for f in fs:
        if not f.endswith(".html"): continue
        p = os.path.join(dp, f); s = open(p, encoding="utf-8").read(); o = s
        s = re.sub(r'(<a\s[^>]*>)(.*?)(</a>)', lambda m: "".join(fix(m.group(1), m.group(2))) + m.group(3), s, flags=re.S)
        if 'aria-describedby="new-tab"' in s and 'id="new-tab"' not in s: s = s.replace("</body>", NT + "\n</body>", 1)
        if s != o: open(p, "w", encoding="utf-8").write(s); n += 1
print("new-tab rule applied to", n, "pages")
