"""Legal status page (2 Dec 2026): every peptide on a 5-stage legal path, one table, FAQ, sources.
Usage: python3 legalpage.py <site folder>  (after peppage.py; reads _peps.json and the built peptide pages)
"""
import os, re, sys, json, html as H
root = sys.argv[1]; here = os.path.dirname(os.path.abspath(sys.argv[0]))
P = os.path.join(root, "learn", "are-peptides-legal-in-the-us", "index.html")
s = open(P, encoding="utf-8").read()
if "lg-rows" in s: sys.exit(0)
DD = json.load(open(os.path.join(here, "_peps.json"))); ITEMS = DD["items"]
HHS = {"bpc-157", "epitalon", "kpv", "mots-c", "semax", "tb-500"}
CHECKED = "Dec 2, 2026"

def page(slug):
    p = os.path.join(root, "peptides", slug, "index.html")
    return open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
def dd(pg, label):
    m = re.search(r"<dt>%s.*?</dt><dd>(.*?)</dd>" % re.escape(label), pg, re.S)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))).strip() if m else ""

# the 5 stages, from furthest to closest to a normal medicine
ST = [("ruo", "Research use only", "Sold \"for research use only\", not for people. Pharmacies may not make it."),
      ("trial", "In clinical trials", "A company is testing it as a medicine. Not approved yet."),
      ("review", "FDA review for pharmacies", "Pharmacies may make it on a prescription while the FDA decides."),
      ("pharm", "Pharmacy-made on prescription", "Licensed pharmacies may make it for one patient. Not FDA approved."),
      ("ok", "FDA approved", "An approved medicine. Legal with a prescription.")]
SI = {k: i for i, (k, _, _) in enumerate(ST)}

rows = []
for it in ITEMS:
    slug = it["slug"]; kinds = {k for k, _, _ in it["st"]}; pg = page(slug)
    fda = dd(pg, "FDA status"); comp = dd(pg, "Made by pharmacies")
    cos = "info" in kinds
    if "ok" in kinds: st, why = "ok", "FDA-approved medicine."
    elif any(l == "No longer sold" for _, l, _ in it["st"]): st, why = "ok", "Approved, but its brands are no longer sold."
    elif slug in HHS: st, why = "pharm", "Allowed under the HHS policy of Oct 30, 2026, with 10 conditions."
    elif slug == "sermorelin": st, why = "pharm", "Pharmacies make it on prescription; the approved brand left the market."
    elif "warn" in kinds or "pharmacies may compound while the FDA reviews" in comp: st, why = "review", "On the FDA list pharmacies may use while it reviews it (Oct 19, 2026)."
    elif "clinical trials" in fda.lower(): st, why = "trial", "In clinical trials; no approved product yet."
    elif cos and kinds == {"info"}: st, why = None, "Sold as a cosmetic ingredient in creams and serums."
    else:
        st = "ruo"
        why = ("On the FDA list of substances with safety concerns." if "safety concerns" in comp else
               "Nominated without enough data; pharmacies may not make it." if "without enough data" in comp else
               "Its nomination for pharmacies was withdrawn (Oct 19, 2026)." if "withdrawn" in comp else "Not approved for any use in people.")
    rows.append(dict(slug=slug, name=it["name"].split(" (")[0], st=st, cos=cos, why=why, ncl=it["ncl"], price=it["price"]))

order = {k: i for i, k in enumerate(["ok", "pharm", "review", "trial", "ruo", None])}
rows.sort(key=lambda r: (order[r["st"]], r["name"].lower()))
count = {k: sum(1 for r in rows if r["st"] == k) for k, _, _ in ST}; count["cos"] = sum(1 for r in rows if r["st"] is None)

CLR = {"ruo": "#8b95a1", "trial": "#7c5cc4", "review": "#c27c1a", "pharm": "#2f7fd0", "ok": "#0e7c4f"}
def meter(st):
    if st is None: return '<span class="lg-meter lg-cos" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span>'
    n = SI[st] + 1
    return '<span class="lg-meter" style="--c:%s" aria-hidden="true">%s</span>' % (CLR[st], "".join('<i class="on"></i>' if i < n else "<i></i>" for i in range(5)))
def label(st):
    return "Cosmetic" if st is None else dict((k, l) for k, l, _ in ST)[st]

# one row per stage, most legal first; the peptides sit under their stage as chips (no table, no filters)
def chip(r):
    return ('<a class="lg-chip" href="/peptides/%s/" title="%s">%s%s</a>'
            % (r["slug"], H.escape(r["why"], True), H.escape(r["name"]),
               ('<span class="lg-cl">%d clinic%s</span>' % (r["ncl"], "" if r["ncl"] == 1 else "s")) if r["ncl"] else ""))
GROUPS = [(k, l, d, CLR[k], SI[k] + 1) for k, l, d in reversed(ST)] + [(None, "Cosmetic", "Creams and serums. They do not need FDA approval.", "#5a87b8", 0)]
strip = '<div class="lg-rows">%s</div>' % "".join(
    '<section class="lg-row" style="--c:%s" id="stage-%s"><div class="lg-rh">%s<p class="lg-step">%s</p><h2 class="lg-l">%s</h2><p class="lg-d">%s</p>%s</div>'
    '<div class="lg-rb"><p class="lg-n"><b>%d</b> peptide%s</p><div class="lg-chips">%s</div></div></section>'
    % (c, k or "cosmetic", meter(k), ("Stage %d of 5" % n) if n else "Outside the drug path", l, d,
       ('<div class="lg-why"><p class="lg-wt">Why these peptides are here</p><p>%s</p></div>' % " ".join(sorted({H.escape(r["why"]) for r in rows if r["st"] == k}))) if k in ("ruo", "pharm", "review") else "",
       len([r for r in rows if r["st"] == k]), "" if len([r for r in rows if r["st"] == k]) == 1 else "s",
       "".join(chip(r) for r in rows if r["st"] == k))
    for k, l, d, c, n in GROUPS)
table = pills = ""
n_ok, n_ph = count["ok"], count["pharm"] + count["review"]
RUO_N = count["ruo"]
FAQ = [
 ("Are peptides legal in the US?", "It depends on the peptide. Of the %d peptides we track, %d are FDA-approved medicines you can get with a prescription. %d can be made by licensed pharmacies on a prescription. %d are sold only \"for research use\" and are not approved for people. <a href=\"#src-2\">[2]</a> <a href=\"#src-3\">[3]</a>" % (len(rows), n_ok, n_ph, RUO_N)),
 ("Are peptides illegal?", "Most are not illegal to own. What is not legal is selling an unapproved peptide as a medicine for people. That is why research shops label their vials \"not for human use\". The FDA sends warning letters to these sellers. <a href=\"/fda-warning-letters/\">FDA warning letters about peptides</a>"),
 ("Are peptides FDA approved?", "Some are. These %d are FDA approved: %s. <a href=\"/fda-approved/\">The full list of FDA-approved peptides</a>" % (n_ok, ", ".join(r["name"] for r in rows if r["st"] == "ok"))),
 ("Are peptides steroids?", "No. Peptides are short chains of amino acids. Anabolic steroids are a different type of hormone and are controlled substances in the US. Most peptides are not controlled substances, but many still need a prescription. <a href=\"/learn/peptides-vs-steroids/\">Peptides vs steroids</a>"),
 ("Do you need a prescription for peptides?", "Yes, for FDA-approved peptides and for peptides made by a pharmacy. A licensed doctor or an online clinic can write it. Peptide creams and serums do not need one. Research-use peptides are sold without one because they are not meant for people. <a href=\"/sellers/\">Compare online clinics</a>"),
 ("Is BPC-157 legal?", "BPC-157 is not FDA approved. Since Oct 30, 2026, HHS has said it will not act against licensed pharmacies that make it for one patient on a prescription, under 10 conditions. Research-use vials are still not approved for people. <a href=\"/learn/is-bpc-157-legal/\">Full answer: is BPC-157 legal?</a> <a href=\"#src-6\">[6]</a>"),
 ("Is retatrutide FDA approved?", "No. Retatrutide is an Eli Lilly medicine still in clinical trials. Lilly plans to apply for FDA approval in early 2027. Until then it is only legal inside a trial, and pharmacies may not make it. Vials sold online as \"reta\" are research-use products. <a href=\"https://lilly.com/news/stories/what-to-know-about-retatrutide\" rel=\"nofollow noopener\" target=\"_blank\">Eli Lilly</a>"),
 ("What are research peptides?", "Peptides sold \"for research use only\". The seller says they are for lab tests, not for people. They are not FDA approved, and nobody checks what is in the vial before it is sold. <a href=\"/learn/what-research-use-only-means/\">What research use only means</a>"),
 ("What are compounded peptides?", "Peptides made by a licensed pharmacy for one patient with a prescription. This is legal when the peptide is on an allowed list. Compounded peptides are not FDA approved, and the FDA does not test each batch. <a href=\"/learn/what-is-a-503a-pharmacy/\">What a 503A pharmacy is</a> <a href=\"#src-8\">[8]</a>"),
 ("Which peptides can pharmacies make right now?", "%s. <a href=\"#src-3\">[3]</a> <a href=\"#src-6\">[6]</a>" % ", ".join(r["name"] for r in rows if r["st"] in ("pharm", "review"))),
 ("What did RFK Jr. and HHS change for peptides?", "On Oct 30, 2026, HHS, led by Robert F. Kennedy Jr., said it will not act against licensed pharmacies that make six peptides on a prescription: BPC-157, Epitalon, KPV, MOTS-c, Semax and TB-500. Ten conditions apply. The peptides are still not FDA approved. <a href=\"#src-6\">[6]</a>"),
 ("Can I buy peptides online legally?", "Yes, from an online clinic. A doctor there writes a prescription and a licensed pharmacy sends the peptide. Research-use shops also sell online, but their vials are not meant for people. <a href=\"/sellers/\">Compare online clinics</a>"),
 ("Will I get in trouble for buying research peptides?", "The FDA warning letters we track went to companies that sell peptides, not to people who bought them. Research-use products are still not approved for people. <a href=\"#src-7\">[7]</a>"),
 ("Are peptides legal in my state?", "The FDA rules on this page apply in every state, including Texas, California and Florida. A state can add its own rules for pharmacies and clinics, so a clinic may not ship some peptides to every state."),
 ("Are peptides banned in sports?", "Many are. The World Anti-Doping Agency bans peptides that are not approved for people, such as BPC-157, at all times. Check each peptide's page before you compete."),
 ("Can a peptide's legal status change?", "Yes. In 2026 the FDA moved several peptides between its pharmacy lists, and HHS added a policy for six of them. We check the lists and update this page. Last checked %s." % CHECKED),
]
CHEV = '<span class="fq-ic" aria-hidden="true"><svg width="14" height="14" viewBox="0 0 14 14"><path d="M3 5l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span>'
faq = '<section class="section pv-faq2 lg-faq" id="faq"><div class="wrap"><div class="fq-main seller-sec faq"><h2>Questions about peptide laws</h2><div class="faq-list">%s</div></div></div></section>' % "".join(
    '<details class="faq-item"><summary><h3>%s</h3>%s</summary><div class="fq-a"><p>%s</p></div></details>' % (H.escape(q), CHEV, a) for q, a in FAQ)
ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"\s*\[\d+\]", "", re.sub(r"<[^>]+>", "", a)).strip()}} for q, a in FAQ]})

src = re.search(r'<section class="guide-sources".*?</section>', s, re.S).group(0)
hero = ('<section class="section lg-hero"><div class="wrap">'
        '<h1>Are peptides legal in the US? <span class="pp-h1s">Which peptides are FDA approved, pharmacy-made or research use only</span></h1>'
        '</div></section>')
body = ('<section class="section lg-sec" id="stages"><div class="wrap">%s'
        '<p class="lg-foot">The bar shows how close each peptide is to a normal medicine: from research use only (1 of 5) to FDA approved (5 of 5). Hover a stage to see why the peptides are there. Sources: FDA and HHS lists, checked %s.</p></div></section>' % (strip, CHECKED))
js = ('<script>(function(){var b=document.querySelectorAll(".lg-pills .pl-pill"),r=document.querySelectorAll(".lg-tbl tbody tr"),st=document.querySelectorAll(".lg-st");'
      'function go(f){b.forEach(function(x){x.classList.toggle("on",x.dataset.f===f)});r.forEach(function(t){t.hidden=!(f==="all"||t.dataset.st===f)});st.forEach(function(x){x.classList.toggle("on",x.dataset.f===f)});}'
      'b.forEach(function(x){x.addEventListener("click",function(){go(x.dataset.f)})});st.forEach(function(x){x.tabIndex=0;x.addEventListener("click",function(){go(x.classList.contains("on")?"all":x.dataset.f);document.getElementById("table").scrollIntoView({behavior:"smooth"})})});})();</script>')
ms = s.index("<main"); ms = s.index(">", ms) + 1; me = s.index("</main>")
crumb = re.search(r'<nav class="crumbs".*?</nav>', s[ms:me], re.S)
def keep(html_):
    # stop line breaks inside hyphenated names (MOTS-c, FDA-approved) and between a number and its word
    out = []
    for part in re.split(r'(<[^>]+>)', html_):
        if part.startswith('<'):
            out.append(part); continue
        part = re.sub(r'(?<![\w-])([A-Za-z0-9]+(?:-[A-Za-z0-9]+)+)(?![\w-])', r'<span class="nw">\1</span>', part)
        part = re.sub(r'\b(\d+) (?=\w)', '\\1\u00a0', part)
        out.append(part)
    return "".join(out)
body, faq, src = keep(body), keep(faq), keep(src)
s = s[:ms] + (crumb.group(0) if crumb else "") + hero + body + faq + '<section class="section lg-srcsec"><div class="wrap">%s<p class="pp-meta lg-meta"><a href="/about/">Peptide Chooser editorial team</a> · Checked %s · Not legal advice</p></div></section>' % (src, CHECKED) + s[me:]
title = "Are Peptides Legal in the US? Legal Status of Each Peptide (2026)"
meta = "Are peptides legal or illegal? See which of %d peptides are FDA approved, which pharmacies may make on a prescription, and which are research use only." % len(rows)
s = re.sub(r"<title>[^<]*</title>", "<title>%s</title>" % title, s, count=1)
s = s.replace("Are peptides legal in the US? Status by kind in 2026", "Are peptides legal in the US?")
s = re.sub(r'<meta name="description" content="[^"]*"', '<meta name="description" content="%s"' % meta, s, count=1)
s = re.sub(r'<meta property="og:title" content="[^"]*"', '<meta property="og:title" content="%s"' % title, s, count=1)
s = re.sub(r'"headline": "[^"]*"', '"headline": "%s"' % title, s, count=1)
s = s.replace("</head>", '<script type="application/ld+json">' + ld + "</script>\n</head>", 1)
# the site's ref format, not "[n]" (release R1: check-words reads "[n]" as a placeholder)
s, _n = re.subn(r'<a href="#src-(\d+)">\[\1\]</a>', r'<a class="ref" href="#src-\1" data-n="\1">Source</a>', s)
if not _n: raise SystemExit("legalpage: no [n] refs to convert")
open(P, "w", encoding="utf-8").write(s)
print("legal page:", len(rows), count)
