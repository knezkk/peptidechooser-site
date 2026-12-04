"""Preview patch for every page of the local copy (section C, 29 Nov 2026).
Usage: python3 patch_pages.py <site folder> <path to patch.py>
- every page: header button "Find your peptide" -> /#quiz; menu order By goal, Peptides, Sellers
- the 11 goal pages: the new table (filtered to the goal) right under the title; explanations below it; old clinic table removed
- /sellers/: the new sellers table
Idempotent: a page already patched is skipped for the page-level part.
"""
import json as _json, os as _os
PAIRSLUGS = set(_json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_pairslugs.json')))) if _os.path.exists(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_pairslugs.json')) else set()
import os, re, sys, json

root, patch_py = sys.argv[1], sys.argv[2]
src = open(patch_py, encoding="utf-8").read()
ns = {'ROOT': root}
exec(src[:src.index("for pid, new in")].replace('import re, sys, html as H', 'import re, html as H').replace('p = sys.argv[1]', 'p = None').replace('s = open(p, encoding="utf-8").read()', 's = ""').replace('orig = s', ''), ns)
PANELS = {k: ns[v].replace('"#quiz"', '"/#quiz"').replace('href="#where"', 'href="/#where"') for k, v in
          [("nav-p-goal", "goal_panel"), ("nav-p-sellers", "sellers_panel"), ("nav-p-peptides", "pep_panel"), ("nav-p-learn", "learn_panel"), ("nav-p-about", "about_panel")]}
GOALS = {"hair": "Hair loss", "skin": "Skin", "weight-loss": "Weight loss", "muscle": "Muscle growth", "recovery": "Healing and joints", "libido": "Sex drive",
         "longevity": "Longevity and aging", "growth-hormone": "Growth hormone", "sleep": "Sleep", "energy": "Energy", "testosterone": "Testosterone"}
H1 = {"hair": "Best peptides for hair growth in 2026", "skin": "Best peptides for skin in 2026", "weight-loss": "Best peptides for weight loss in 2026", "muscle": "Best peptides for muscle growth in 2026", "recovery": "Best peptides for healing and recovery in 2026", "libido": "Best peptides for sex in 2026", "longevity": "Best longevity peptides in 2026", "growth-hormone": "Best HGH peptides in 2026", "sleep": "Best peptides for sleep in 2026", "energy": "Best peptides for energy in 2026", "testosterone": "Best peptides for testosterone in 2026"}
BANNER = ('<div class="pv-banner" style="background:#0f1d2b;color:#ffe066;font:600 13px/1 system-ui;padding:8px 16px;text-align:center">'
          '<span class="pvb-l">PREVIEW 29 Nov 2026 — not the live site.</span><span class="pvb-s">PREVIEW — not the live site</span></div>')

def block(s, start):
    """the balanced <tag ...>...</tag> that opens at index start"""
    tag = re.match(r"<([a-z0-9]+)", s[start:]).group(1)
    depth, i = 0, start
    for m in re.finditer(r"<(/?)%s\b[^>]*>" % tag, s[start:]):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return start, start + m.end()
    raise SystemExit("unbalanced " + tag)

def nav_order(s):
    a = s.find('<li class="nav-cat"><button type="button" class="nav-cat-btn" aria-expanded="false" aria-controls="nav-p-sellers">')
    b = s.find('<li class="nav-cat"><button type="button" class="nav-cat-btn" aria-expanded="false" aria-controls="nav-p-peptides">')
    if a < 0 or b < 0 or b < a: return s
    _, ae = block(s, a); _, be = block(s, b)
    if ae != b: return s
    return s[:a] + s[b:be] + s[a:ae] + s[be:]

def panels(s):
    for pid, new in PANELS.items():
        m = re.search(r'(<div class="nav-panel nav-card" id="%s">)(<div class="nav-panel-in">)' % pid, s)
        if not m: continue
        st, en = block(s, m.start(2))
        s = s[:st] + new + s[en:]
    return s

def assets(s, extra=""):
    if "/assets/preview.js" in s: return s
    s = s.replace("</head>", extra + '<link rel="stylesheet" href="/assets/preview.css?v=c1">\n</head>', 1)
    s = s.replace("</body>", '<script src="/assets/preview.js?v=c1" defer></script>\n</body>', 1)
    s = re.sub(r"(<body[^>]*>)", r"\1" + BANNER, s, count=1)
    return s

_home = open(os.path.join(root, "index.html"), encoding="utf-8").read()
DATA_JS = "".join(re.findall(r"<script>window\.PV_(?:CHECKS|STATS)=.*?;</script>\n?", _home))
import html as _H
def _src_li(m):
    attrs, inner = m.group(1), m.group(2)
    url_a = re.search(r'<a href="(https?://[^"]+)"([^>]*)>.*?</a>', inner, re.S)
    txt = re.sub(r"\s+", " ", _H.unescape(re.sub(r"<[^>]+>", "", inner))).strip()
    url = url_a.group(1) if url_a else (re.search(r"(https?://\S+)\s*$", txt).group(1) if re.search(r"(https?://\S+)\s*$", txt) else "")
    url = _H.unescape(url)
    left = txt[:txt.rfind(url)].rstrip(": ").rstrip() if url and url in txt else txt
    dm = re.search(r",\s*([A-Z][a-z]{2,8}\.? \d{1,2}, \d{4})$", left); date = dm.group(1) if dm else ""
    if dm: left = left[:dm.start()]
    c = left.find(", "); pub, title = (left[:c], left[c+2:]) if c > 0 else (left, "")
    if pub.strip().lower() in ("source", "") and url: pub = re.sub(r"^https?://(www\.)?", "", url).split("/")[0]
    short = re.sub(r"^https?://(www\.)?", "", url).rstrip("/"); short = short[:40] + "…" if len(short) > 42 else short
    n = (re.search(r'value="(\d+)"', attrs) or re.search(r'id="src-(\d+)"', attrs))
    n = n.group(1) if n else ""
    e = _H.escape
    rel = re.search(r'rel="([^"]*)"', url_a.group(2)).group(1) if url_a and re.search(r'rel="([^"]*)"', url_a.group(2)) else "nofollow"
    link = "" if not url else ('<a href="%s" rel="%s noopener" target="_blank" title="%s">%s<span aria-hidden="true"> ↗</span></a>' % (e(url), e(rel), e(url), e(short)) if url_a else '<span class="src-u" title="%s">%s</span>' % (e(url), e(short)))
    return ('<li%s><span class="src-n" aria-hidden="true">%s</span><div class="src-b"><p class="src-t"><b>%s</b>%s</p><p class="src-m">%s%s</p></div></li>'
            % (attrs, e(n), e(pub), ('<span class="src-dot" aria-hidden="true">·</span>' + e(title)) if title else "", ("<span>%s</span>" % e(date)) if date else "", link))
def sources(s):
    def ol(m):
        items = m.group(2); i = [0]
        def num(mm):
            i[0] += 1; a = mm.group(1)
            if 'value="' not in a: a = a + ' value="%d"' % i[0]
            return "<li%s>%s</li>" % (a, mm.group(2))
        items = re.sub(r"<li([^>]*)>(.*?)</li>", num, items, flags=re.S)
        items = re.sub(r"<li([^>]*)>(.*?)</li>", _src_li, items, flags=re.S)
        return '<ol class="small sources pv-src" data-pv="1">' + items + "</ol>"
    return re.sub(r'<ol class="small sources"(?: style="[^"]*")?>(.*?)</ol>', lambda m: ol(type("M", (), {"group": lambda self, k: {1: "", 2: m.group(1)}[k]})()), s, flags=re.S)

done = {"cta": 0, "nav": 0, "goal": 0, "sellers": 0}
for dp, _, fs in os.walk(root):
    for f in fs:
        if not f.endswith(".html"): continue
        p = os.path.join(dp, f); rel = os.path.relpath(p, root).replace(os.sep, "/")
        s = open(p, encoding="utf-8").read(); o = s
        s = s.replace('<div class="head-cta"><a class="btn btn-ink" href="/sellers/">Find a seller</a></div>', '<div class="head-cta"><a class="btn btn-ink" href="/#quiz">Find your peptide</a></div>')
        if s != o: done["cta"] += 1
        s = s.replace('<h2 class="h-sources">Compare other goals</h2>', '<h2 class="h-sources">Other goals</h2>')
        s = s.replace('<p class="nav-h">Start here</p><p class="pv-ctx">Not sure which goal fits? The quiz takes about a minute and ends with your best three options.</p>',
                      '<p class="nav-h pv-cq">What peptides should you take?</p><p class="pv-ctx">Answer 8 short questions about your goal. We show the products that fit you, with real prices.</p>')
        if '<ol class="small sources"' in s and 'pv-src' not in s:
            s = sources(s); done["src"] = done.get("src", 0) + 1
            if "/assets/preview.css" not in s and "/assets/pv-sources.css" not in s:
                s = s.replace("</head>", '<link rel="stylesheet" href="/assets/pv-sources.css?v=1">\n</head>', 1)
        n0 = s; s = nav_order(s)
        if s != n0: done["nav"] += 1
        g = rel.split("/")[0]
        if rel == g + "/index.html" and g in GOALS and "PV_GOAL" not in s:
            s = panels(s)
            hero = s.find('<section class="hero hero-goal')
            if hero < 0: raise SystemExit("no hero " + rel)
            hs, he = block(s, hero)
            h = s[hs:he]
            # the decision cards and the photo leave the top; the cards go below the table
            dec = ""
            d0 = h.find('<ul class="decide">')
            if d0 >= 0:
                ds, de = block(h, d0); dec = h[ds:de]; h = h[:ds] + h[de:]
            ph = h.find('<div class="goal-panel')
            if ph >= 0:
                ps, pe = block(h, ph); h = h[:ps] + h[pe:]
            table = '<section class="section home-sec" id="where"><div class="wrap"><h1>' + H1[g] + '</h1></div></section>'
            below = ('<section class="section goal-sec pv-explain" id="options"><div class="wrap"><div class="sec-hd"><div><h2>The options for ' + GOALS[g].lower() + ' explained</h2></div></div>' + dec + '</div></section>') if dec else ""
            # the old title and intro go below the table, as a section title (h2): the table title is the page h1
            h = re.sub(r"<h1([^>]*)>(.*?)</h1>", r'<h2 class="pv-oldh1"\1>\2</h2>', h, count=1, flags=re.S)
            h = h.replace('<section class="hero hero-goal goal-first">', '<section class="section goal-sec pv-about-goal" id="about-goal">', 1)
            s = s[:hs] + table + h + below + s[he:]
            c = s.find('id="clinics"')
            if c >= 0:
                cs = s.rfind("<section", 0, c); cs2, ce = block(s, cs); s = s[:cs2] + s[ce:]
            s = re.sub(r'<div class="notice"><div class="wrap"><p>.*?</p></div></div>', '', s, count=1, flags=re.S)
            s = assets(s, '<script>window.PV_GOAL=' + json.dumps(g) + ';window.PV_GOAL_LABEL=' + json.dumps(GOALS[g]) + ';window.PV_GOAL_H1=' + json.dumps(H1[g]) + ';</script>\n' + DATA_JS)
            done["goal"] += 1
        if rel == "peptides/index.html" and "/assets/preview.js" not in s:
            s = panels(s); s = assets(s)
            s = re.sub(r'<div class="notice"><div class="wrap"><p>.*?</p></div></div>', '', s, count=1, flags=re.S)
        if (re.fullmatch(r"(?:peptides|sellers)/[^/]+/index\.html", rel) or (rel.startswith("compare/") and rel.split("/")[1] in PAIRSLUGS) or rel in ("learn/are-peptides-legal-in-the-us/index.html", "fda-warning-letters/index.html", "compare/peptides/index.html", "compare/peptides/vs/index.html", "learn/what-are-peptides/index.html", "fda-approved/index.html", "prescription/index.html", "injections/index.html")) and "/assets/preview.js" not in s:
            s = panels(s); s = assets(s)
            s = re.sub(r'<div class="notice"><div class="wrap"><p>.*?</p></div></div>', '', s, count=1, flags=re.S)
        if rel == "sellers/index.html" and "/assets/preview.js" not in s:
            s = panels(s); s = assets(s); done["sellers"] += 1
            s = re.sub(r'<div class="notice"><div class="wrap"><p>.*?</p></div></div>', '', s, count=1, flags=re.S)
            s = re.sub(r'<p class="lede">\d+ online clinics that prescribe and ship, then \d+ research-use shops\.</p>', '<p class="lede">Online clinics that prescribe and ship, compared on price and our checks. Lab research shops are listed but not linked.</p>', s, count=1)
        if 'id="nav-p-peptides"' in s: s = panels(s)
        if s != o:
            open(p, "w", encoding="utf-8").write(s)
print(done)
