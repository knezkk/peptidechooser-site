import re, sys, html as H
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
orig = s
def must(old, new, count=1):
    global s
    if old not in s: raise SystemExit("NOT FOUND: " + old[:80])
    s = s.replace(old, new, count)

def ic(d): return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' + d + '</svg>'
I = {
 "hair": ic('<path d="M7 3c2 3-2 6 0 9s-2 6 0 9"/><path d="M12 3c2 3-2 6 0 9s-2 6 0 9"/><path d="M17 3c2 3-2 6 0 9s-2 6 0 9"/>'),
 "skin": ic('<path d="M12 3c3 4 6 7.5 6 11a6 6 0 0 1-12 0c0-3.5 3-7 6-11z"/>'),
 "weight": ic('<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M8.5 10a3.5 3.5 0 0 1 7 0"/><path d="M12 10l1.6-1.6"/>'),
 "muscle": ic('<path d="M3 10v4M6.5 7v10M17.5 7v10M21 10v4M6.5 12h11"/>'),
 "recovery": ic('<circle cx="12" cy="12" r="9"/><path d="M12 8v8M8 12h8"/>'),
 "gh": ic('<path d="M4 18l6-6 4 4 6-8"/><path d="M15 8h5v5"/>'),
 "testo": ic('<circle cx="10" cy="14" r="5"/><path d="M14 10l6-6M15 4h5v5"/>'),
 "libido": ic('<path d="M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.5-7 10-7 10z"/>'),
 "longevity": ic('<path d="M7 3h10M7 21h10M8 3c0 5 8 5 8 9s-8 4-8 9M16 3c0 5-8 5-8 9s8 4 8 9"/>'),
 "sleep": ic('<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>'),
 "energy": ic('<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>'),
 "clinic": ic('<rect x="3" y="6" width="18" height="14" rx="2"/><path d="M9 6V4h6v2M12 10v6M9 13h6"/>'),
 "vial": ic('<path d="M9 3h6M10 3v6l-4 9a2 2 0 0 0 2 3h8a2 2 0 0 0 2-3l-4-9V3"/><path d="M7.5 15h9"/>'),
 "compare": ic('<rect x="3" y="4" width="7" height="16" rx="1.5"/><rect x="14" y="4" width="7" height="16" rx="1.5"/>'),
 "az": ic('<path d="M4 18 8 6l4 12M5.5 14h5M14 6h6l-6 12h6"/>'),
 "law": ic('<path d="M12 3v18M5 7h14M7 7l-3 7a3 3 0 0 0 6 0zM17 7l-3 7a3 3 0 0 0 6 0zM8 21h8"/>'),
 "letter": ic('<path d="M6 3h9l4 4v14H6z"/><path d="M15 3v4h4M9 12h7M9 16h7"/>'),
 "book": ic('<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 19V5M8 7h7"/>'),
 "shield": ic('<path d="M12 3 5 6v6c0 4.5 3 7.5 7 9 4-1.5 7-4.5 7-9V6z"/><path d="m9 12 2 2 4-4"/>'),
 "info": ic('<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/>'),
 "mail": ic('<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>'),
 "money": ic('<circle cx="12" cy="12" r="9"/><path d="M15 9.5c-.5-1-1.6-1.5-3-1.5-1.7 0-3 .8-3 2s1.3 1.7 3 2 3 .8 3 2-1.3 2-3 2c-1.4 0-2.5-.5-3-1.5M12 6v2M12 16v2"/>'),
}
def link(href, label, icon, sub=""):
    sm = f'<small class="pv-s">{sub}</small>' if sub else ''
    return f'<li><a class="pv-link" href="{href}"><span class="pv-ic">{I[icon]}</span><span class="pv-tw"><span class="pv-t">{label}</span>{sm}</span></a></li>'
def rows(title, items, cls=""): return f'<div class="pv-box {cls}"><p class="pv-bh">{title}</p><ul class="pv-rows">' + "".join(items) + "</ul></div>"
def logo(slug, name, line): return f'<li><a class="pv-link" href="/sellers/{slug}/"><img class="pv-logo" src="/assets/logos/{slug}.png" alt="" width="34" height="34"><span class="pv-tw"><span class="pv-t">{name}</span><small class="pv-s">{line}</small></span></a></li>'
def pep(name, chip, txt, href="#where"): return f'<li><a class="pv-row" href="{href}"><span class="pv-t">{name}</span><span class="chip {chip}">{txt}</span></a></li>'
def qa(href, t, sub=""): return '<li><a class="pv-link pv-letter" href="%s"><span class="pv-tw"><span class="pv-t">%s</span><small class="pv-s">%s</small></span></a></li>' % (href, t, sub)
def plain(t, sub=""): return f'<li class="pv-plain"><span class="pv-t">{t}</span>' + (f'<small class="pv-s">{sub}</small>' if sub else '') + '</li>'
def box(title, items): return f'<div class="pv-box"><p class="pv-bh">{title}</p><ul>' + "".join(link(*x) for x in items) + "</ul></div>"
def cta(ctx, label, href, head="Start here"): return f'<div class="nav-side pv-cta"><p class="nav-h{' pv-cq' if head != 'Start here' else ''}">{head}</p><p class="pv-ctx">{ctx}</p><a class="btn btn-ink" href="{href}">{label}</a></div>'

goal_panel = ('<div class="nav-panel-in"><div class="pv-groups">'
 + box("Hair and skin", [("/hair/","Hair loss","hair","Finasteride from $25/mo"),("/skin/","Skin","skin","GHK-Cu serum from $12.95")])
 + box("Body", [("/muscle/","Muscle growth","muscle","TRT from $115/mo"),("/recovery/","Healing and joints","recovery","BPC-157, TB-500"),("/growth-hormone/","Growth hormone","gh","Sermorelin, CJC-1295")])
 + box("Drive and aging", [("/libido/","Sex drive","libido","Sildenafil from $25/mo"),("/longevity/","Longevity and aging","longevity","Epitalon, NAD+")])
 + box("Weight", [("/weight-loss/","Weight loss","weight","Compounded GLP-1 from $49/mo")])
 + box("Hormones", [("/testosterone/","Testosterone","testo","Compounded from $53/mo")])
 + box("Sleep and energy", [("/sleep/","Sleep","sleep","DSIP"),("/energy/","Energy","energy","MOTS-c, NAD+")])
 + '</div>' + cta("Answer 8 short questions about your goal. We show the products that fit you, with real prices.", "Find your peptide", "#quiz", "What peptides should you take?") + '</div>')
import os as _os, json as _json, datetime as _dt
_PV = _os.path.dirname(_os.path.abspath(__file__)) if "__file__" in globals() else _os.getcwd()  # the layer folder (run.py runs the steps from it)
_NONPEP = {"finasteride", "minoxidil", "tadalafil", "vardenafil", "sildenafil", "progesterone", "testosterone", "glutathione", "ibutamoren", "nad-plus"}
def _chip(it):
    k = it["st"][0][0] if it.get("st") else "neutral"; l = it["st"][0][1] if it.get("st") else "Not approved"
    return {"ok": "chip-ok", "info": "chip-info", "warn": "chip-warn"}.get(k, "chip-neutral"), l
try:
    _SEO = _json.load(open(_PV + "/pep_seo.json")); _IT = {i["slug"]: i for i in _json.load(open(_PV + "/_peps.json"))["items"]}
    _top = sorted((s_ for s_ in _SEO if s_ not in _NONPEP and s_ in _IT), key=lambda s_: -((_SEO[s_].get("name") or 0) + (_SEO[s_].get("alias_v") or 0)))[:5]
    MOST = [pep(H.escape(_IT[s_]["name"]), *_chip(_IT[s_]), href="/peptides/%s/" % s_) for s_ in _top]
except Exception:
    MOST = [pep("BPC-157","chip-neutral","Not approved","/peptides/bpc-157/"),pep("Semaglutide","chip-ok","FDA approved","/peptides/semaglutide/")]
def _short(subj):
    if re.search(r"False|Misleading", subj, re.I): return "False claims"
    if re.search(r"Compounding|Adulterat|CGMP", subj, re.I): return "Quality problems"
    if re.search(r"Unapproved|Unlawful", subj, re.I): return "Unapproved drugs"
    return "Other drug rules"
NEWEST = []
try:
    _f = open(_os.path.join(ROOT, "fda-warning-letters", "index.html"), encoding="utf-8").read()
    for _tr in re.findall(r"<tr[^>]*data-year[^>]*>.*?</tr>", _f, re.S)[:3]:
        _td = re.findall(r"<td[^>]*>(.*?)</td>", _tr, re.S)
        _co = H.unescape(re.sub(r"<[^>]+>", "", re.search(r'<span class="name">(.*?)</span>', _td[1], re.S).group(1))).strip()
        _co = re.split(r",? (?:Inc\.|LLC|dba )| ?/", _co)[0].strip()
        _u = re.search(r'href="(https://www\.fda\.gov[^"]+)"', _tr).group(1); _k = _u.rstrip("/").rsplit("/", 1)[-1]
        _sub = "%s · %s" % (re.sub(r"<[^>]+>", "", _td[0]).strip(), _short(H.unescape(re.sub(r"<[^>]+>", "", _td[2]))))
        NEWEST.append('<li><a class="pv-link pv-letter" href="/fda-warning-letters/#l-%s"><span class="pv-tw"><span class="pv-t">%s</span><small class="pv-s">%s</small></span></a></li>' % (_k, H.escape(_co), _sub))
except Exception:
    NEWEST = [plain("See every letter")]
sellers_panel = ('<div class="nav-panel-in"><div class="pv-groups">'
 + box("Sellers", [("/sellers/online-clinics/","Online clinics","clinic","A doctor prescribes, a pharmacy ships"),("/sellers/research-peptide-companies/","Research peptide companies","vial","Sold for lab use, not for people"),("/compare/clinics/","Compare clinics","compare","Two clinics, side by side"),("/fda-warning-letters/","FDA warning letters","letter","Check a seller before you buy")])
 + rows("Top-rated online clinics", [logo("winona","Winona","From $39/mo"),logo("mydrhank","MyDrHank","From $25/mo"),logo("dudemeds","DudeMeds","From $45/mo")])
 + rows("Newest FDA warning letters", NEWEST)
 + '</div>' + cta("Answer a few questions and we match you with sellers that pass our checks.", "Find your peptide", "#quiz") + '</div>')
pep_panel = ('<div class="nav-panel-in"><div class="pv-groups">'
 + ('<div class="pv-box"><p class="pv-bh">Peptides</p><ul>' + link("/peptides/","List of peptides","az","FDA approved, compounded, injections")
   + link("/compare/peptides/","Compare peptides","compare","Two peptides, side by side") + link("/learn/are-peptides-legal-in-the-us/","Legal status","law","Stage by stage") + '</ul></div>')
 + rows("Most searched peptides", MOST)
 + rows("Quick answers", [qa("/learn/what-are-peptides/","What are peptides?","The basics in plain words"),qa("/learn/are-peptides-safe/","Are peptides safe?","Approved, compounded, research use"),qa("/learn/peptides-vs-steroids/","Are peptides steroids?","What each is, what is legal"),qa("/learn/is-bpc-157-legal/","Is BPC-157 legal?","What the FDA and HHS decided")])
 + '</div>' + cta("Not sure which peptide is right for you? The quiz narrows it down to three.", "Find your peptide", "#quiz") + '</div>')
learn_panel = ('<div class="nav-panel-in"><div class="pv-groups">'
 + box("Topics", [("/learn/#t-basics","Peptide basics","book"),("/learn/#t-legal","Legal and safety","law"),("/learn/#t-weight","Weight loss","weight"),("/learn/#t-hair","Hair loss","hair"),("/learn/#t-skin","Skin","skin"),("/learn/#t-muscle","Muscle and recovery","muscle"),("/learn/#t-longevity","Longevity","longevity"),("/learn/#t-libido","Sex drive","libido"),("/learn/#t-buying","Buying and checks","vial"),("/learn/","All guides","az")])
 + rows("Start with these", [qa("/learn/what-are-peptides/","What are peptides?","The basics in plain words"),qa("/learn/are-peptides-safe/","Are peptides safe?","Approved, cosmetic and research use"),qa("/learn/are-peptides-legal-in-the-us/","Are peptides legal?","The status of each kind"),qa("/learn/what-an-fda-warning-letter-means/","What an FDA warning letter means","And what happens next")])
 + rows("Most read", [qa("/learn/peptides-for-skin-what-works/","Peptides for skin","What has evidence"),qa("/learn/peptides-for-hair-loss-what-works/","Peptides for hair loss","What works and what is marketing"),qa("/learn/best-peptides-for-muscle-growth/","Peptides for muscle growth","What the evidence shows"),qa("/learn/best-peptides-for-weight-loss/","Peptides for weight loss","What is FDA approved")])
 + '</div>' + cta("Skip the reading: answer a few questions and get your best three options.", "Find your peptide", "#quiz") + '</div>')
about_panel = ('<div class="nav-panel-in"><div class="pv-groups">'
 + box("About us", [("/how-we-rate/","How we rate","shield"),("/about/","About","info"),("/contact/","Contact","mail"),("/disclosure/","How we make money","money")])
 + rows("Our five checks", [plain("1. Lab reports"),plain("2. No FDA letter"),plain("3. Found in a state registry"),plain("4. Legal pages"),plain("5. Fresh prices")], "pv-checks")
 + rows("Independent", [plain("Every price checked and dated"),plain("Every claim links to its source"),plain("hello@peptidechooser.com")])
 + '</div>' + cta("See how we pick the best option for your goal.", "Find your peptide", "#quiz") + '</div>')

for pid, new in [("nav-p-goal", goal_panel), ("nav-p-sellers", sellers_panel), ("nav-p-peptides", pep_panel), ("nav-p-learn", learn_panel), ("nav-p-about", about_panel)]:
    m = re.search(r'(<div class="nav-panel nav-card" id="%s">)(<div class="nav-panel-in">.*?</div></div>)(</div></li>)' % pid, s, re.S)
    if not m: raise SystemExit("panel " + pid)
    s = s[:m.start(2)] + new + s[m.end(2):]

# notice bar: removed from the home page (27 Nov)
s = re.sub(r'<div class="notice"><div class="wrap"><p>.*?</p></div></div>', '', s, count=1, flags=re.S)

# header CTA
must('<div class="head-cta"><a class="btn btn-ink" href="/sellers/">Find a seller</a></div>', '<div class="head-cta"><a class="btn btn-ink" href="#quiz">Find your peptide</a></div>')

# title
s = re.sub(r'<title>.*?</title>', '<title>Best Peptides in 2026: Compared by Goal and Price | Peptide Chooser</title>', s, count=1, flags=re.S)

# hero
must('<h1 class="hero-h1">Best peptides in 2026, compared by goal</h1>', '<h1 class="hero-h1">Best Peptides in 2026</h1>')
s = re.sub(r'<p class="hero-lede">.*?</p>', '<p class="hero-lede">Finish the quiz to find the right peptide for your problem.</p>', s, count=1, flags=re.S)
m = re.search(r'<div class="pep-box">.*?</div>', s, re.S); pep = m.group(0); s = s[:m.start()] + s[m.end():]

# step 2 heading
s = re.sub(r'<h2>Compare the options<span class="goal-t">: [^<]*</span></h2><a class="step-legal" href="#legal"><strong>Is it legal today\?</strong></a>',
           '<h2>Answer a few questions<span class="goal-t">: Hair loss</span></h2>', s, count=1)

# where section
s = re.sub(r'<div class="sec-hd"><div><h2>Where to get it</h2><p>.*?</p></div></div>',
  '<div class="sec-hd"><div><h2>Where to Buy Peptides: Best Peptide Companies in 2026</h2><p>Filter by what you need. Every name opens our page on that seller, with every check and its source.</p></div></div>', s, count=1, flags=re.S)
extra = ('<div class="sf-field"><label for="pv-goal">Problem</label><select class="input" id="pv-goal"><option>Any problem</option><option>Hair loss</option><option>Skin</option><option>Weight loss</option><option>Muscle growth</option><option>Healing and joints</option><option>Sex drive</option><option>Longevity and aging</option><option>Growth hormone</option><option>Sleep</option><option>Energy</option><option>Testosterone</option></select></div>'
 '<div class="sf-field"><label for="pv-sol">Solution</label><select class="input" id="pv-sol"><option>Any solution</option><option>FDA approved</option><option>Pharmacy-made (compounded)</option><option>Cosmetic</option><option>Research use only</option></select></div>'
 '<div class="sf-field"><label for="pv-loc">Ships to</label><select class="input" id="pv-loc"><option>All US states</option><option>California</option><option>Florida</option><option>New York</option><option>Texas</option><option>Other state…</option></select></div>')
must('<div class="cf-panel" id="where-fbody" hidden>', '<div class="cf-panel" id="where-fbody" hidden>' + extra)
s = s.replace('<label for="where-min">Minimum checks</label>', '<label for="where-min">Minimum legit score</label>', 1)
s = s.replace('<option value="">Any</option><option value="">Any substance</option>', '<option value="">Any substance</option>', 1)
m = re.search(r'(<table class="tbl tbl-cards tbl-where".*?</table></div>)', s, re.S)
if m: s = s[:m.end()] + '<div class="pv-more-row"><a class="btn btn-line" href="/sellers/">See all peptide shops and clinics</a></div>' + s[m.end():]

# compare section -> simplified
s = re.sub(r'<div class="sec-hd"><div><h2>Compare by goal</h2><p>.*?</p></div></div>',
  '<div class="sec-hd"><div><h2>Best Peptides by Goal and FDA Approval</h2></div></div>', s, count=1, flags=re.S)
s = re.sub(r'<div class="sec-hd grp-hd"><div><h3>By approval</h3><p>.*?</p></div></div>', '<div class="sec-hd grp-hd"><div><h3>By FDA approval</h3></div></div>', s, count=1, flags=re.S)
s = re.sub(r'(<ul class="goal-cards grp-cards">.*?</ul>)', lambda mm: re.sub(r'<span class="small">[^<]*</span>', '', mm.group(1)), s, count=1, flags=re.S)

# remove everything below the shops section (Karlo, 25 Nov 17:11)
i=s.find('<section class="section home-sec" id="compare">'); j=s.find('</main>')
if i<0 or j<0: raise SystemExit('cut')
cut=s[i:j]; keep=''.join(re.findall(r'<script[^>]*>.*?</script>', cut, re.S))
s=s[:i]+keep+s[j:]
basics=None
# (old) basics section before legal; rename legal H2
_b = '<section class="section home-sec pv-basics" id="what"><div class="wrap"><div class="sec-hd"><div><h2>What are peptides?</h2></div></div>' + pep + '</div></section>\n'


# footer numbers from data/site.json (same source build.py uses)
import json, os, datetime
_sj = sys.argv[2] if len(sys.argv) > 2 else None
if _sj and os.path.isfile(_sj):
    _d = json.load(open(_sj, encoding="utf-8")); _c = _d.get("counts") or {}
    _t = datetime.datetime.fromisoformat((_d.get("pulled_at") or "").replace("Z", "+00:00")) if _d.get("pulled_at") else None
    _st = {"sellers": _c.get("sellers"), "plans": _c.get("plans"), "letters": _d.get("letters_all_total"),
           "checked": (_t.strftime("%b ") + str(_t.day)) if _t else None, "year": _t.year if _t else None,
           "sub": (_d.get("newsletter") or {}).get("buttondown", "")}
    # hero-lede-gone: the sentence under the H1 now shows when you hover a goal
    must('<p class="hero-lede">Finish the quiz to find the right peptide for your problem.</p>', '')
    must('</head>', '<script>window.PV_STATS=' + json.dumps(_st) + ';</script>\n</head>')
    _ck = {x["seller_slug"]: "".join("1" if x.get(k) else "0" for k in ["score_lab_testing", "score_no_fda_letter", "score_registered_company", "score_legal_pages", "score_fresh_prices"]) for x in (_d.get("seller_profiles") or [])}
    must('</head>', '<script>window.PV_CHECKS=' + json.dumps(_ck, separators=(",", ":")) + ';</script>\n</head>')

# assets
must('</head>', '<link rel="stylesheet" href="/assets/preview.css">\n</head>')
must('</body>', '<script src="/assets/preview.js" defer></script>\n</body>')
must('<body data-pt="home">', '<body data-pt="home"><div style="background:#0f1d2b;color:#ffe066;font:600 13px/1 system-ui;padding:8px 16px;text-align:center"><span class="pvb-l">PREVIEW 25 Nov 2026 — not the live site. Built from Karlo\'s video notes.</span><span class="pvb-s">PREVIEW — not the live site</span></div>')
open(p, "w", encoding="utf-8").write(s)
print("ok", len(orig), "->", len(s))
