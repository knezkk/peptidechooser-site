"""FDA watch page (2 Dec 2026): /fda-warning-letters/ rebuilt as a seller check.
Seller search on top, three numbers and a monthly bar chart, the reasons in plain words as filters,
then one card per letter (letters to several shops on one day share a card), subscribe, FAQ, sources.
Reads the letters from the built page itself, so the data stays the site's own.
Usage: python3 letterspage.py <site folder>"""
import os, re, sys, json, html as H, collections, datetime

root = sys.argv[1]
P = os.path.join(root, "fda-warning-letters", "index.html")
s = open(P, encoding="utf-8").read()
if "fw-cards" in s: sys.exit(0)

def txt(x): return H.unescape(re.sub(r"<[^>]+>", "", x)).strip()

# seller pages: name -> slug (h1 is "<Name> review")
SELL = {}
for slug in os.listdir(os.path.join(root, "sellers")):
    f = os.path.join(root, "sellers", slug, "index.html")
    if not os.path.isfile(f): continue
    m = re.search(r"<h1[^>]*>([^<]*?) review</h1>", open(f, encoding="utf-8").read())
    if m and m.group(1).strip() not in SELL: SELL[m.group(1).strip()] = slug

SUBN = {v: txt(n).rsplit(" (", 1)[0] for v, n in re.findall(r'<option value="([^"]+)">([^<]*)</option>', s)}
SUBN["tb-500"] = "TB-500"

REASONS = [("claims", "False claims", "warn"),
           ("unapproved", "Unapproved drugs", "bad"),
           ("quality", "Quality problems", "info"),
           ("other", "Other drug rules", "sub")]
RL = {k: (l, c) for k, l, c in REASONS}
def reason(subj):
    if re.search(r"False|Misleading", subj, re.I): return "claims"
    if re.search(r"Compounding|Adulterat|CGMP", subj, re.I): return "quality"
    if re.search(r"Unapproved|Unlawful", subj, re.I): return "unapproved"
    return "other"
PLAIN = {"claims": "An online clinic or seller made claims about a drug that the FDA calls false or misleading.",
         "unapproved": "Sold drugs the FDA has not approved, labelled or marketed in a way that breaks the law.",
         "quality": "A pharmacy or maker produced drugs in conditions the FDA says do not meet quality rules.",
         "other": "The FDA says the company broke other drug rules, such as labelling or side-effect reporting."}

here = os.path.dirname(os.path.abspath(__file__))
SUMM = json.load(open(os.path.join(here, "letter_summaries.json")))
GSUM = json.load(open(os.path.join(here, "letter_groups.json")))
def key(u): return u.rstrip("/").rsplit("/", 1)[-1]
rows = []
for tr in re.findall(r"<tr[^>]*data-year[^>]*>.*?</tr>", s, re.S):
    tds = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
    date = txt(tds[0]); d = datetime.datetime.strptime(date, "%b %d, %Y").date()
    co = txt(re.search(r'<span class="name">(.*?)</span>', tds[1], re.S).group(1)).replace("\u2013", "-").replace("\u2014", "-")
    m = re.search(r'In our database: ([^<]+)', tds[1]); seller = txt(m.group(1)) if m else ""
    subj = txt(tds[2]) if len(tds) > 3 else ""
    url = re.search(r'href="(https://www\.fda\.gov[^"]+)"[^>]*>FDA letter', tr).group(1)
    cl = re.search(r'<a class="chip chip-ok chip-link" href="([^"]+)"[^>]*>([^<]+)</a>', tr)
    subs = re.search(r'data-subs="([^"]*)"', tr).group(1).split()
    rows.append(dict(d=d, date=date, co=co, seller=seller, slug=SELL.get(seller, ""), subj=subj, url=url,
                     closed=(cl.group(1), cl.group(2)) if cl else None, subs=subs, r=reason(subj)))
rows.sort(key=lambda r: r["d"], reverse=True)
N = len(rows); oldest = min(r["d"] for r in rows); YEAR = rows[0]["d"].year
n_year = sum(1 for r in rows if r["d"].year == YEAR); n_seller = sum(1 for r in rows if r["seller"])
rc = collections.Counter(r["r"] for r in rows)
CHECKED = re.search(r"Checked ([A-Z][a-z]{2} \d{1,2}, \d{4})", s).group(1)

# months: last 24 months up to the newest letter
months = []
y, mo = rows[0]["d"].year, rows[0]["d"].month
for _ in range(24):
    months.append((y, mo)); mo -= 1
    if mo == 0: y, mo = y - 1, 12
months.reverse()
mc = collections.Counter((r["d"].year, r["d"].month) for r in rows)
mx = max(mc[m] for m in months) or 1
peak = max(months, key=lambda m: mc[m])
bars = "".join('<span class="fw-bar%s" style="--h:%s" title="%s: %d letter%s"><i></i></span>'
               % (" fw-bar-peak" if m == peak else "", ("%d%%" % max(6, round(mc[m] / mx * 100))) if mc[m] else "2px", datetime.date(m[0], m[1], 1).strftime("%b %Y"), mc[m], "" if mc[m] == 1 else "s")
               for m in months)
peak_l = '<p class="fw-peak"><b>%d letters</b> in %s, the busiest month</p>' % (mc[peak], datetime.date(*peak, 1).strftime("%B %Y"))
axis = '<span>%s</span><span>%s</span>' % (datetime.date(*months[0], 1).strftime("%b %Y"), datetime.date(*months[-1], 1).strftime("%b %Y"))

# cards: letters with the same date and the same reason, to 3 or more companies, share one card
groups = []
for (d, r), g in collections.OrderedDict((k, list(v)) for k, v in __import__("itertools").groupby(rows, key=lambda x: (x["d"], x["r"]))).items():
    if len(g) >= 3: groups.append(g)
    else: groups.extend([[x] for x in g])

def chip_r(r): l, c = RL[r]; return '<span class="fw-tag fw-%s">%s</span>' % (c, l)
def chip_s(sb): return "".join('<a class="fw-tag fw-sub" href="/peptides/%s/">%s</a>' % (x, H.escape(SUBN.get(x, x))) if os.path.isdir(os.path.join(root, "peptides", x)) else '<span class="fw-tag fw-sub">%s</span>' % H.escape(SUBN.get(x, x)) for x in sb[:4])
def who(x):
    nm = H.escape(re.sub(r"/(?=www\.)", " / ", x["co"]))
    if x["slug"]: return '%s <a class="fw-in" href="/sellers/%s/#fda-letters">%s on Peptide Chooser</a>' % (nm, x["slug"], H.escape(x["seller"]))
    if x["seller"]: return '%s <span class="fw-in">%s in our database</span>' % (nm, H.escape(x["seller"]))
    return nm
def search_key(g): return H.escape(" ".join((x["co"] + " " + x["seller"]).lower() for x in g), True)

cards = []
for g in groups:
    x = g[0]; dd = x["d"]
    subs = []
    for y_ in g:
        for sb in y_["subs"]:
            if sb not in subs: subs.append(sb)
    attrs = 'data-q="%s" data-r="%s" data-y="%d" data-s="%s"%s' % (search_key(g), x["r"], dd.year, " ".join(subs), " data-closed" if any(y_["closed"] for y_ in g) else "")
    date = '<div class="fw-date"><span>%s</span><b>%d</b><span>%d</span></div>' % (dd.strftime("%b"), dd.day, dd.year)
    if len(g) == 1:
        closed = ('<a class="fw-tag fw-ok" href="%s" rel="nofollow">%s</a>' % (x["closed"][0], H.escape(x["closed"][1]))) if x["closed"] else ""
        body = ('<div class="fw-b"><h3 class="fw-co">%s</h3><p class="fw-what">%s</p><div class="fw-tags">%s%s%s</div></div>'
                % (who(x), H.escape(SUMM.get(key(x["url"]), PLAIN[x["r"]])), chip_r(x["r"]), chip_s(subs), closed))
        act = '<a class="btn btn-line btn-sm fw-read" href="%s" rel="nofollow" target="_blank">Read the letter<span class="vh"> to %s on fda.gov</span></a>' % (x["url"], H.escape(x["co"]))
    else:
        lis = "".join('<li id="l-%s" data-q="%s">%s <a href="%s" rel="nofollow" target="_blank">FDA letter</a></li>' % (key(y_["url"]), search_key([y_]), who(y_), y_["url"]) for y_ in g)
        body = ('<div class="fw-b"><h3 class="fw-co">%d companies on the same day</h3><p class="fw-what">%s</p><div class="fw-tags">%s%s</div>'
                '<details class="fw-more"><summary>See the %d companies</summary><ul>%s</ul></details></div>'
                % (len(g), H.escape(next((GSUM[key(y_["url"])] for y_ in g if key(y_["url"]) in GSUM), PLAIN[x["r"]])), chip_r(x["r"]), chip_s(subs), len(g), lis))
        act = ""
    cards.append('<li class="fw-card" id="l-%s" %s>%s%s%s</li>' % (key(x["url"]), attrs, date, body, act))

top_subs = [sb for sb, _ in collections.Counter(sb for r in rows for sb in r["subs"]).most_common(6)]
names = sorted({r["co"] for r in rows} | {r["seller"] for r in rows if r["seller"]} | set(SELL), key=str.lower)
dl = "".join('<option value="%s">' % H.escape(n, True) for n in names)
tracked = json.dumps(sorted({n.lower() for n in SELL}))

sub_block = re.search(r'<section class="subscribe".*?</section>', s, re.S).group(0)
sub_block = sub_block.replace("<h2 id=\"sub-h\">Get new letters</h2>", '<h2 id="sub-h">Get an email when the FDA writes to a peptide seller</h2>')

act_m = re.search(r'<form class="sub-form" action="([^"]+)"', s).group(1)
mini = ('<form class="fw-mail" action="%s" method="post" target="_blank" data-ev="newsletter_submit">'
        '<label class="vh" for="fw-email">Your email</label><input class="input" type="email" id="fw-email" name="email" autocomplete="email" required placeholder="Email me new letters">'
        '<button class="btn btn-ink" type="submit">Subscribe</button>'
        '<a class="fw-rss" href="/fda-warning-letters/feed.xml" title="RSS feed" aria-label="RSS feed"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M5 11a8 8 0 0 1 8 8M5 5a14 14 0 0 1 14 14"/><circle cx="6" cy="18" r="1.4" fill="currentColor"/></svg></a></form>') % act_m
hero = ('<section class="section lg-hero fw-hero"><div class="wrap">'
        '<h1>FDA warning letters to peptide sellers and clinics <span class="pp-h1s">A searchable database. Check a seller before you buy</span></h1>'
        '<div class="fw-top"><form class="fw-check" role="search" onsubmit="return false"><label class="vh" for="fw-q">Clinic or shop name</label>'
        '<i class="fw-ic" aria-hidden="true"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg></i>'
        '<input class="input" id="fw-q" list="fw-names" type="search" autocomplete="off" placeholder="Type a clinic or shop name">'
        '<datalist id="fw-names">%s</datalist></form>%s</div>'
        '<p class="fw-result" id="fw-result" aria-live="polite"></p>'
        '<div class="fw-stats"><div class="fw-stat"><b>%d</b><span>letters since %s</span></div><div class="fw-stat"><b>%d</b><span>in %d so far</span></div><div class="fw-stat"><b>%d</b><span>to sellers in our database</span></div>'
        '<div class="fw-chart">%s<div class="fw-bars" role="img" aria-label="FDA warning letters per month, last 24 months">%s</div><div class="fw-axis">%s</div></div></div>'
        '</div></section>') % (dl, mini, N, oldest.strftime("%b %Y"), n_year, YEAR, n_seller, peak_l, bars, axis)

all_subs = [sb for sb, _ in collections.Counter(sb for r in rows for sb in r["subs"]).most_common()]
sc = collections.Counter(sb for r in rows for sb in r["subs"])
years = sorted({r["d"].year for r in rows}, reverse=True)
yc = collections.Counter(r["d"].year for r in rows)
n_closed = sum(1 for r in rows if r["closed"])
filters = ('<div class="fw-filters" role="group" aria-label="Filter the letters">%s'
           '<label class="vh" for="fw-s">Substance</label><select class="fw-sel" id="fw-s"><option value="">All substances</option>%s</select>'
           '<label class="vh" for="fw-yr">Year</label><select class="fw-sel fw-sel-y" id="fw-yr"><option value="">All years</option>%s</select>'
           '<button type="button" class="fw-f fw-tog" data-k="c" data-v="1" aria-pressed="false">Closed by FDA <span>%d</span></button>'
           '<button type="button" class="fw-clear" id="fw-clear" hidden>Clear</button>'
           '<p class="fw-n" id="fw-n" aria-live="polite"></p></div>') % (
    "".join('<button type="button" class="fw-f fw-r fw-r-%s" data-k="r" data-v="%s" aria-pressed="false"><i aria-hidden="true"></i>%s <span>%d</span></button>' % (c, k, l, rc[k]) for k, l, c in REASONS if k != "other"),
    "".join('<option value="%s">%s (%d)</option>' % (sb, H.escape(SUBN.get(sb, sb)), sc[sb]) for sb in all_subs),
    "".join('<option value="%d">%d (%d)</option>' % (yy, yy, yc[yy]) for yy in years),
    n_closed)
listsec = ('<section class="section fw-sec" id="letters"><div class="wrap"><h2>Every letter, newest first</h2>%s'
           '<ol class="fw-cards" id="fw-cards">%s</ol><p class="fw-morewrap"><button type="button" class="btn btn-line" id="fw-all" hidden>Show all letters</button></p>'
           '<p class="fw-note">Company names are as the FDA lists them. Each summary is our plain-English reading of the letter itself; for a group, one letter is the example. The letter on fda.gov is the record.</p></div></section>') % (filters, "".join(cards))

FAQ = [
 ("What is an FDA warning letter?", "It is the FDA's formal notice that it found what it believes are significant violations of the law. The company has 15 business days to reply. Warning letters are public. <a href=\"/learn/what-an-fda-warning-letter-means/\">What an FDA warning letter means</a> · <a href=\"https://www.fda.gov/inspections-compliance-enforcement-and-criminal-investigations/warning-letters/about-warning-and-close-out-letters\" rel=\"nofollow\">What the FDA says</a>"),
 ("How do I check if a peptide seller has an FDA warning letter?", "Type the clinic or shop name in the search box at the top of this page. We list every FDA warning letter to a peptide seller, compounder or online clinic since %s." % oldest.strftime("%B %Y")),
 ("Does a warning letter mean a product is unsafe?", "Not always. Most letters are about how a company sold or advertised a product, such as selling an unapproved drug or making false claims. A letter does not withdraw the approval of an approved medicine."),
 ("What happens after an FDA warning letter?", "The company has 15 business days to reply and say how it will fix the problems. A warning letter is not a ban, so it can keep selling. If it does not fix them, the FDA can take stronger steps, such as a seizure or an injunction."),
 ("What is the difference between an FDA Form 483 and a warning letter?", "A Form 483 lists what an FDA inspector saw during an inspection, and it is handed over at the end of the visit. A warning letter comes later, after the FDA reviews the case, and says it found significant violations of the law. Warning letters are published; this page lists the ones sent to peptide sellers."),
 ("What is an FDA untitled letter?", "It is a lighter notice than a warning letter. The FDA sends it for violations that it does not judge serious enough for a warning letter. This page lists warning letters only."),
 ("How do I know if a peptide company is legit?", "Check three things: that it has no FDA warning letter (search above), that it sells on a prescription from a licensed doctor, and that the medicine comes from a licensed US pharmacy. Research-use shops do none of this. <a href=\"/learn/how-to-check-a-peptide-seller/\">How to check a peptide seller</a> · <a href=\"/sellers/\">Compare sellers</a>"),
 ("What is a close-out letter?", "The FDA sends it when it checks that the company fixed the problems in the warning letter. We show it next to the letter as \"Closed by FDA\"."),
 ("Why do so many letters name semaglutide and tirzepatide?", "%d of the %d letters name semaglutide and %d name tirzepatide. Many online clinics and shops sold copies of these weight-loss drugs, and the FDA wrote to the ones it says broke the rules." % (sum("semaglutide" in r["subs"] for r in rows), N, sum("tirzepatide" in r["subs"] for r in rows))),
]
CHEV = '<span class="fq-ic" aria-hidden="true"><svg width="14" height="14" viewBox="0 0 14 14"><path d="M3 5l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span>'
faq = ('<section class="section pv-faq2 lg-faq fw-faq" id="faq"><div class="wrap"><div class="fq-main seller-sec faq"><h2>Questions about FDA warning letters</h2><div class="faq-list">%s</div></div></div></section>'
       % "".join('<details class="faq-item"><summary><h3>%s</h3>%s</summary><div class="fq-a"><p>%s</p></div></details>' % (H.escape(q), CHEV, a) for q, a in FAQ))
ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": txt(a)}} for q, a in FAQ]})
subsec = ''
foot = ('<section class="section lg-srcsec fw-src"><div class="wrap"><h2 class="h-sources">Sources</h2><ol class="small sources pv-src"><li id="src-1" value="1"><span class="src-n" aria-hidden="true">1</span><div class="src-b"><p class="src-t"><b>FDA</b><span class="src-dot" aria-hidden="true">·</span>Warning letters, checked %s</p>'
        '<p class="src-m"><a href="https://www.fda.gov/inspections-compliance-enforcement-and-criminal-investigations/compliance-actions-and-activities/warning-letters" rel="nofollow noopener" target="_blank">fda.gov/…/warning-letters<span aria-hidden="true"> ↗</span></a></p></div></li>'
        '<li id="src-2" value="2"><span class="src-n" aria-hidden="true">2</span><div class="src-b"><p class="src-t"><b>FDA</b><span class="src-dot" aria-hidden="true">·</span>About warning and close-out letters</p>'
        '<p class="src-m"><a href="https://www.fda.gov/inspections-compliance-enforcement-and-criminal-investigations/warning-letters/about-warning-and-close-out-letters" rel="nofollow noopener" target="_blank">fda.gov/…/about-warning-and-close-out-letters<span aria-hidden="true"> ↗</span></a></p></div></li></ol>'
        '<p class="pp-meta lg-meta"><a href="/about/">Peptide Chooser editorial team</a> · Checked %s · Not legal advice</p></div></section>') % (CHECKED, CHECKED)

js = ('<script>(function(){var q=document.getElementById("fw-q"),res=document.getElementById("fw-result"),cards=[].slice.call(document.querySelectorAll(".fw-card")),'
      'fs=[].slice.call(document.querySelectorAll(".fw-f")),sel=document.getElementById("fw-s"),yr=document.getElementById("fw-yr"),clr=document.getElementById("fw-clear"),n=document.getElementById("fw-n"),all=document.getElementById("fw-all"),open=false,LIM=20,NL=%d,TR=%s;'
      'function act(k){return fs.filter(function(b){return b.dataset.k===k&&b.getAttribute("aria-pressed")==="true"}).map(function(b){return b.dataset.v})}'
      'function go(){var t=(q.value||"").trim().toLowerCase(),R=act("r"),S=sel.value?[sel.value]:[],Y=yr.value?[yr.value]:[],C=act("c").length,shown=0,hit=0,kc=0,first=null;'
      'cards.forEach(function(c){var ok=(!t||c.dataset.q.indexOf(t)>-1)&&(!R.length||R.indexOf(c.dataset.r)>-1)&&(!Y.length||Y.indexOf(c.dataset.y)>-1)&&(!S.length||S.some(function(x){return (" "+c.dataset.s+" ").indexOf(" "+x+" ")>-1}))&&(!C||c.hasAttribute("data-closed"));'
      'var lis=[].slice.call(c.querySelectorAll("li[data-q]")),m=lis.length&&t?lis.filter(function(l){return l.dataset.q.indexOf(t)>-1}):[];lis.forEach(function(l){l.classList.toggle("fw-hit",m.indexOf(l)>-1)});var dt=c.querySelector("details");if(dt)dt.open=!!(ok&&m.length);'
      'if(ok){kc++;hit+=lis.length&&t?m.length:(lis.length||1);if(!first)first=c}var vis=ok&&(open||t||R.length||S.length||Y.length||C||kc<=LIM);c.hidden=!vis;if(vis)shown++});'
      'all.hidden=open||t||R.length||S.length||Y.length||C||kc<=LIM;all.textContent="Show all "+NL+" letters";'
      'var F=R.length||S.length||Y.length||C;clr.hidden=!F;n.textContent=F?hit+" of "+NL+" letters":NL+" letters";'
      'if(t.length<2){res.className="fw-result";res.textContent="";return}'
      'if(hit){var d=first.querySelector(".fw-date");res.className="fw-result fw-bad";res.innerHTML="<b>"+hit+" FDA warning letter"+(hit>1?"s":"")+"</b> "+(hit>1?"match":"matches")+" \\u201c"+q.value.replace(/</g,"")+"\\u201d. Newest: "+d.children[0].textContent+" "+d.children[1].textContent+", "+d.children[2].textContent+". <a href=\\"#letters\\">See below</a>"}'
      'else{var tr=TR.some(function(x){return x.indexOf(t)>-1});res.className="fw-result fw-good";res.innerHTML=tr?"<b>No FDA warning letter</b> names \\u201c"+q.value.replace(/</g,"")+"\\u201d. We track this seller and check the FDA list every day.":"<b>No FDA warning letter</b> we track names \\u201c"+q.value.replace(/</g,"")+"\\u201d. Check the spelling, or the seller may not be in our database yet."}}'
      'try{var u=new URLSearchParams(location.search).get("q");if(u)q.value=u}catch(e){}q.addEventListener("input",go);sel.addEventListener("change",go);yr.addEventListener("change",go);clr.addEventListener("click",function(){fs.forEach(function(b){b.setAttribute("aria-pressed","false")});sel.value="";yr.value="";go()});fs.forEach(function(b){b.addEventListener("click",function(){b.setAttribute("aria-pressed",b.getAttribute("aria-pressed")==="true"?"false":"true");go()})});'
      'all.addEventListener("click",function(){open=true;go()});go();function hs(){var h=location.hash&&document.getElementById(location.hash.slice(1));if(!h)return;var c=h.closest(".fw-card");if(!c)return;c.hidden=false;var d=c.querySelector("details");if(d&&h!==c){d.open=true;h.classList.add("fw-hit")}c.classList.add("fw-flash");setTimeout(function(){h.scrollIntoView({block:"center"})},50)}hs();window.addEventListener("hashchange",hs);})();</script>') % (N, tracked)

ms = s.index("<main"); ms = s.index(">", ms) + 1; me = s.index("</main>")
s = s[:ms] + re.sub(r'<nav class="crumbs[^"]*"[^>]*>.*?</nav>', '', s[ms:me], flags=re.S) + s[me:]; me = s.index("</main>")
crumb = '<nav class="crumbs wrap" aria-label="Breadcrumb"><a href="/">Home</a><span aria-hidden="true">/</span><span aria-current="page">FDA warning letters</span></nav>'
s = re.sub(r'<nav class="crumbs[^"]*"[^>]*>.*?</nav>', "", s[:ms], flags=re.S) + crumb + hero + listsec + subsec + faq + foot + js + s[me:]
title = "FDA Warning Letters Database: Peptide Sellers and Clinics (%d)" % YEAR
meta = "Searchable database of FDA warning letters to peptide sellers and online clinics: %d letters since %s, why the FDA wrote, and a link to each letter." % (N, oldest.strftime("%Y"))
s = re.sub(r"<title>[^<]*</title>", "<title>%s</title>" % title, s, count=1)
s = re.sub(r'<meta name="description" content="[^"]*"', '<meta name="description" content="%s"' % meta, s, count=1)
s = re.sub(r'<meta property="og:title" content="[^"]*"', '<meta property="og:title" content="%s"' % title, s, count=1)
s = s.replace("</head>", '<script type="application/ld+json">' + ld + "</script>\n</head>", 1)
open(P, "w", encoding="utf-8").write(s)
print("letters page:", N, "cards", len(cards), dict(rc), "matched", n_seller, "seller pages", len(SELL))

# seller pages: plain-English summary under their letters, and a link to their result on this page
ns = 0
for slug in os.listdir(os.path.join(root, "sellers")):
    f = os.path.join(root, "sellers", slug, "index.html")
    if not os.path.isfile(f): continue
    t = open(f, encoding="utf-8").read()
    if 'id="fda-letters"' not in t or "fw-said" in t: continue
    a = t.index('id="fda-letters"'); b = t.index("</section>", a)
    sec = t[a:b]
    said = [SUMM.get(key(u)) or GSUM.get(key(u)) for u in re.findall(r'href="(https://www\.fda\.gov[^"]+)"', sec) if key(u) in SUMM or key(u) in GSUM]
    m = re.search(r"<h1[^>]*>([^<]*?) review</h1>", t); nm = m.group(1).strip() if m else slug
    add = "".join('<p class="fw-said"><b>What the FDA said:</b> %s</p>' % H.escape(x) for x in said)
    sec2 = sec.replace('<p class="small seller-note"><a href="/fda-warning-letters/">Every FDA warning letter to peptide sellers</a></p>',
                       add + '<p class="small seller-note"><a href="/fda-warning-letters/#l-%s">See %s on FDA watch</a> · <a href="/fda-warning-letters/">Every FDA warning letter to peptide sellers</a></p>' % (key(re.findall(r'href="(https://www\.fda\.gov[^"]+)"', sec)[0]), H.escape(nm)))
    if sec2 != sec:
        t = t[:a] + sec2 + t[b:]
        if "/assets/preview.css" not in t: t = t.replace("</head>", '<style>.fw-said{margin:12px 0 0;font-size:15px;line-height:1.5;max-width:760px}</style>\n</head>', 1)
        open(f, "w", encoding="utf-8").write(t); ns += 1
print("seller pages linked:", ns)
