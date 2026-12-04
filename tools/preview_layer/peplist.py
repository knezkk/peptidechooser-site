"""/peptides/ (1 Dec 2026): the list of all peptides, rebuilt from Karlo's video notes and our plan.
Search and filters on top, one row per peptide with what it is used for, a status chip that explains itself
on hover or tap, how it is sold, and a price with a green button only where online clinics sell it.
Usage: python3 peplist.py <site folder>
"""
import os, re, sys, json, html as H

root = sys.argv[1]
P = os.path.join(root, "peptides", "index.html")
s = open(P, encoding="utf-8").read()
if "pl-sec" in s:
    print("peptides list: already done"); sys.exit()
D = json.load(open(os.path.join(root, "assets", "pv-table.json")))

GOALS = {"weight-loss": "Weight loss", "muscle": "Muscle growth", "recovery": "Healing and joints", "hair": "Hair loss", "skin": "Skin",
         "libido": "Sex drive", "testosterone": "Testosterone", "growth-hormone": "Growth hormone", "longevity": "Longevity", "energy": "Energy", "sleep": "Sleep"}
# the uses of substances that have no goal page yet (plain labels; "studied" where nothing is approved)
EXTRA = {"afamelanotide": ["Light sensitivity (EPP)"], "aod-9604": ["Fat loss, studied"], "ara-290": ["Nerve pain, studied"], "dihexa": ["Memory, studied"],
         "elamipretide": ["Barth syndrome"], "ghrp-2": ["Growth hormone, studied"], "ghrp-6": ["Growth hormone, studied"], "glutathione": ["Antioxidant"],
         "ibutamoren": ["Growth hormone, studied"], "kpv": ["Inflammation, studied"], "ll-37": ["Immune system, studied"], "mecasermin": ["Growth in children"],
         "mgf": ["Muscle, studied"], "peg-mgf": ["Muscle, studied"], "oxytocin": ["Labor and delivery"], "progesterone": ["Hormone therapy"],
         "selank": ["Anxiety, studied"], "semax": ["Memory and focus, studied"], "thymosin-alpha-1": ["Immune system, studied"], "thymulin": ["Immune system, studied"],
         "triptorelin": ["Prostate cancer, early puberty"], "vardenafil": ["Erectile dysfunction"], "vip": ["Inflammation, studied"]}
# other names people search for (brand names and common short names)
ALIAS = {"semaglutide": "Wegovy, Ozempic, Rybelsus", "tirzepatide": "Mounjaro, Zepbound", "liraglutide": "Saxenda, Victoza", "bremelanotide": "Vyleesi",
         "tadalafil": "Cialis", "vardenafil": "Levitra", "finasteride": "Propecia", "minoxidil": "Rogaine", "somatropin": "HGH", "tesamorelin": "Egrifta",
         "afamelanotide": "Scenesse", "mecasermin": "Increlex", "hcg": "Pregnyl, Novarel", "oxytocin": "Pitocin", "testosterone": "TRT", "dsip": "DSIP",
         "ghk-cu": "Copper peptide", "nad-plus": "NAD+", "mgf": "MGF", "ibutamoren": "MK-677", "melanotan-2": "MT-2", "vip": "VIP",
         "palmitoyl-pentapeptide-4": "Matrixyl", "tb-500": "Thymosin beta-4 fragment", "acetyl-hexapeptide-8": "Argireline"}
SHORT = {"injection": "Injection", "pill": "Pill", "mouth": "Under tongue", "nasal": "Nasal", "topical": "Cream", "implant": "Implant", "patch": "Patch"}
FORM = {"injection": "Injection", "pill": "Pill or capsule", "mouth": "Dissolves in mouth", "nasal": "Nasal spray", "topical": "Cream, gel or serum", "implant": "Implant", "patch": "Patch"}
FRX = [("injection", r"\b(injection|injections|injectable|vial|vials|pen|pens|syringe|autoinjector)\b"), ("pill", r"\b(tablet|tablets|capsule|capsules|pill|pills)\b"),
       ("mouth", r"\b(odt|troche|troches|lozenge|lozenges|sublingual|drops|rapid dissolve)\b"), ("nasal", r"\bnasal"), ("topical", r"\b(cream|gel|serum|topical|foam|lotion)\b"),
       ("implant", r"\bimplant\b"), ("patch", r"\bpatch\b")]
def scan(x): x = x.lower(); return {k for k, rx in FRX if re.search(rx, x)}
# the approved product's own form, where no seller we track sells it in that form
APPROVED_FORMS = {"afamelanotide": {"implant"}, "elamipretide": {"injection"}, "mecasermin": {"injection"}, "triptorelin": {"injection"}, "vardenafil": {"pill"},
                  "oxytocin": {"injection"}, "hcg": {"injection"}, "somatropin": {"injection"}, "tesamorelin": {"injection"}, "liraglutide": {"injection"},
                  "progesterone": {"injection"}, "testosterone": {"patch"}, "bremelanotide": {"injection"}, "semaglutide": {"pill"}, "orforglipron": {"pill"}}
# research compounds we do not track sellers for yet: the form research shops sell them in
MARKET_FORMS = {"aod-9604": {"injection"}, "ara-290": {"injection"}, "ghrp-2": {"injection"}, "ghrp-6": {"injection"}, "ll-37": {"injection"}, "mgf": {"injection"},
                "peg-mgf": {"injection"}, "thymosin-alpha-1": {"injection"}, "thymulin": {"injection"}, "vip": {"injection", "nasal"}, "selank": {"nasal", "injection"},
                "dihexa": {"pill"}, "ibutamoren": {"pill"},
                # cosmetic ingredients: sold in skin creams and serums
                "acetyl-hexapeptide-8": {"topical"}, "palmitoyl-pentapeptide-4": {"topical"}}
STATUS = {"FDA approved": ("ok", "FDA approved"), "Pharmacy-made": ("warn", "Pharmacy-made"), "Cosmetic": ("info", "Cosmetic"),
          "Not approved": ("neutral", "Not approved"), "No approved product on the market": ("neutral", "No longer sold")}
SFILT = [("", "All"), ("ok", "FDA approved"), ("warn", "Pharmacy-made"), ("info", "Cosmetic"), ("neutral", "Not approved")]

def txt(h): return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", h))).strip()

g2s = {}
for g in D["goals"]:
    for sb in g["s"]: g2s.setdefault(sb, set()).add(g["g"])
checked = re.search(r"Checked ([A-Z][a-z]{2} \d{1,2}, \d{4})", s).group(1)
rows = re.findall(r'<tr data-group="([^"]*)" data-c="([^"]*)"[^>]*><td><a class="name" href="/peptides/([^/]+)/">(.*?)</a></td><td data-l="Status"><span class="chip [^"]*">(.*?)</span></td><td data-l="What it means">(.*?)</td><td class="num" data-l="Lowest price">(.*?)</td></tr>', s, re.S)
assert len(rows) > 40, len(rows)

items, seen = [], {}
for grp, c, slug, name, st, mean, price in rows:
    name, st, mean, price = txt(name), txt(st), txt(mean), txt(price)
    page = open(os.path.join(root, "peptides", slug, "index.html"), encoding="utf-8").read()
    main = page[page.index("<main"):page.index("</main>")]
    goals = set(re.findall(r'href="/(%s)/"' % "|".join(GOALS), main)) | g2s.get(slug, set())
    sub = D["subs"].get(slug)
    cl = [r for r in (sub["r"] if sub else []) if r["k"] == "clinic" and r.get("p")]
    old = {"oral": "pill"}
    forms = {old.get(x[5:], x[5:]) for x in c.split() if x.startswith("form-")}
    for r in (sub["r"] if sub else []): forms |= scan((r.get("d") or "") + " " + (r.get("it") or ""))
    forms |= scan(H.unescape(re.sub(r"<[^>]+>", " ", " ".join(re.findall(r"<table.*?</table>", main, re.S)))))
    forms |= APPROVED_FORMS.get(slug, set()) | MARKET_FORMS.get(slug, set())
    chip = STATUS.get(st, ("neutral", st))
    if slug in seen:   # GHK-Cu: one row, two statuses (cream, injection)
        it = seen[slug]
        it["st"].append((chip[0], chip[1], ("By injection: " if "injection" in name.lower() else "") + mean))
        it["forms"] = sorted(set(it["forms"]) | set(forms), key=list(FORM).index)
        continue
    nm = re.sub(r"\s*\((cream or serum|injection)\)$", "", name)
    nm = {"Delta sleep-inducing peptide": "DSIP (delta sleep-inducing peptide)"}.get(nm, nm)
    label = chip[1]
    if slug == "ghk-cu" and "cream" in name.lower(): mean = "As a cream or serum: " + mean
    pr = None
    if "/mo" in price: pr = ("$" + re.search(r"\$([\d,.]+)/mo", price).group(1), price.split(", ", 1)[1] if ", " in price else "")
    elif cl: pr = ("$%g" % min(r["p"] for r in cl), "")
    pcl = set(re.findall(r'<tr data-s="[^"]*" data-clinic="([^"]+)"', main))   # clinics in the page's own price table
    ncl = len({r["sl"] for r in cl} | pcl)
    if not pr and pcl:
        pp = [float(x.replace(",", "")) for x in re.findall(r'data-l="Per month"><span class="num">\$([\d.,]+)', main)]
        if pp: pr = ("$%g" % min(pp), "")
    al = ALIAS.get(slug, "")
    pm = re.match(r"^(.*?)\s*\((.+)\)$", nm)   # "TB-500 (thymosin beta-4 fragment 17-23)": the part in brackets goes under the name
    if pm: nm, al = pm.group(1), ALIAS.get(slug) or (pm.group(2)[:1].upper() + pm.group(2)[1:])
    if al and al.lower() in nm.lower(): al = ""
    al = ", ".join(al.split(", ")[:2])
    it = {"slug": slug, "name": nm, "alias": al, "goals": [g for g in GOALS if g in goals], "extra": EXTRA.get(slug, []) if not goals else [],
          "st": [(chip[0], label, mean)], "forms": sorted(set(forms), key=list(FORM).index), "price": pr, "ncl": ncl,
          "shop": "shop" in price and not pr}
    seen[slug] = it; items.append(it)

N = len(items)
def chip_html(k, label, mean, i, j):
    tid = "pl-tip-%d-%d" % (i, j)
    return ('<span class="pl-st"><button type="button" class="chip chip-%s pl-chip" aria-describedby="%s">%s</button>'
            '<span class="pl-tip" role="tooltip" id="%s">%s</span></span>' % (k, tid, H.escape(label), tid, H.escape(mean)))

def row(i, it):
    tg = ['<a class="pl-tag" href="/%s/">%s</a>' % (g, GOALS[g]) for g in it["goals"]] + ['<span class="pl-tag pl-tag-x">%s</span>' % H.escape(x) for x in it["extra"]]
    names = [GOALS[g] for g in it["goals"]] + it["extra"]
    k, used = 0, 0   # as many tags as fit one line (about 24 characters), the rest as "+N"
    while k < len(tg) and (k == 0 or used + len(names[k]) + 3 <= 24 - (4 if k + 1 < len(tg) else 0)):
        used += len(names[k]) + 3; k += 1
    goals = "".join(tg[:k]) + (('<span class="pl-tag pl-more" title="%s">+%d</span>' % (H.escape(", ".join(names[k:])), len(tg) - k)) if len(tg) > k else "")
    fs = [SHORT[f] for f in it["forms"]]
    forms = (H.escape(" · ".join(fs[:3])) + ((' <span class="pl-fmore">+%d</span>' % (len(fs) - 3)) if len(fs) > 3 else "")) or '<span class="pl-dash">—</span>'
    na = ""
    sold = ('<span class="pl-sold"><span class="pl-l">Sold by </span>%d clinic%s</span>' % (it["ncl"], "" if it["ncl"] == 1 else "s")) if it["ncl"] else ""
    sub2 = ""  # 2 Dec 2026: no line under the name; brand names stay searchable (data-q), clinics have their own filter
    data = {"g": " ".join(it["goals"]) or "other", "s": " ".join(k for k, _, _ in it["st"]), "f": " ".join(it["forms"]), "c": "1" if it["ncl"] else "0",
            "q": " ".join([it["name"], it["alias"], it["slug"]] + [GOALS[g] for g in it["goals"]] + it["extra"]).lower()}
    return ('<div class="pl-row" role="row" data-href="/peptides/%s/" %s>' % (it["slug"], " ".join('data-%s="%s"' % (k, H.escape(v)) for k, v in data.items())) +
            '<div class="pl-c pl-name" role="cell"><a href="/peptides/%s/" title="%s">%s</a>%s</div>' % (it["slug"], H.escape(it["name"]), H.escape(it["name"]), sub2) +
            '<div class="pl-c pl-use" role="cell"><span class="pl-lab">Used for</span><div class="pl-tags">%s</div></div>' % goals +
            '<div class="pl-c pl-stc" role="cell"><span class="pl-lab">Status</span><div class="pl-sts">%s</div></div>' % "".join(chip_html(k, l, m, i, j) for j, (k, l, m) in enumerate(it["st"])) +
            '<div class="pl-c pl-form%s" role="cell" title="%s"><span class="pl-lab">Sold as</span><span class="pl-ftx">%s%s</span></div>' % (" pl-form-none" if not it["forms"] else "", H.escape(", ".join(FORM[f] for f in it["forms"])), forms, na) +
            '<div class="pl-c pl-go" role="cell" aria-hidden="true"><svg width="16" height="16" viewBox="0 0 16 16"><path d="M6 3l5 5-5 5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></div></div>')

# counts for the filters and the answers below
cnt_g = {g: sum(1 for it in items if g in it["goals"]) for g in GOALS}
appr = [it for it in items if any(k == "ok" for k, _, _ in it["st"])]
sold = [it for it in items if it["ncl"]]
link = lambda it: '<a href="/peptides/%s/">%s</a>' % (it["slug"], H.escape(it["name"]))
uses = sorted(((cnt_g[g], GOALS[g], g) for g in GOALS if cnt_g[g]), reverse=True)

FAQ = [
    ("What are peptides used for?",
     "<p><b>On this list, the most common uses are %s.</b> Each row shows what that peptide is used for; the tags open our price comparison for that goal.</p>"
     "<p>Many peptides sold online are only studied for these uses. Their status shows whether the FDA approved them.</p>"
     % ", ".join('<a href="/%s/">%s</a> (%d)' % (g, l.lower(), n) for n, l, g in uses[:6])),
    ("Which peptides are FDA approved?",
     "<p><b>%d of the %d on this list have an FDA-approved product:</b> %s.</p><p>Approved means the FDA approved a product containing it for a stated use. Hover over or tap a status to see the details.</p>"
     % (len(appr), N, ", ".join(link(it) for it in appr))),
    ("Which peptides can I buy from online clinics?",
     "<p><b>%d on this list are sold by online clinics we track, with a prescription:</b> %s.</p>"
     "<p>Research-use shops sell many of the others, labelled not for people. We list those shops on each peptide page but do not link to them.</p>"
     % (len(sold), ", ".join(link(it) for it in sold))),
]
ld_faq = json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": txt(a)}} for q, a in FAQ]})

gopts = '<option value="">All uses</option>' + "".join('<option value="%s">%s (%d)</option>' % (g, l, cnt_g[g]) for g, l in GOALS.items() if cnt_g[g]) + \
        '<option value="other">Other uses (%d)</option>' % sum(1 for it in items if not it["goals"])
fopts = '<option value="">Any form</option>' + "".join('<option value="%s">%s</option>' % (k, v) for k, v in FORM.items())
spills = "".join('<button type="button" class="pl-pill" data-s="%s" aria-pressed="%s">%s<span>%d</span></button>'
                 % (k, "true" if not k else "false", l, N if not k else sum(1 for it in items if any(x == k for x, _, _ in it["st"]))) for k, l in SFILT)
CHEV = '<span class="fq-ic" aria-hidden="true"><svg width="14" height="14" viewBox="0 0 14 14"><path d="M3 5l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span>'

new = ('<section class="section pl-sec" id="peptides-list"><div class="wrap">'
       '<div class="pl-hero"><div><h1>List of peptides: what each is used for and if it\'s FDA approved</h1>'
       '<p class="pl-lede">All %d peptides we track, from FDA-approved medicines to research-only compounds.</p></div>'
       '<aside class="pl-quiz"><p class="pl-qh">What peptides should you take?</p><p>Answer 8 short questions about your goal. We show the products that fit you, with real prices.</p><a class="btn btn-ink btn-sm" href="/#quiz">Find your peptide</a></aside></div>'
       '<div class="pl-tools"><div class="pl-search"><label class="pv-sr" for="pl-q">Search a peptide</label>'
       '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 20 20"><circle cx="9" cy="9" r="6" fill="none" stroke="currentColor" stroke-width="2"/><path d="M14 14l4 4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>'
       '<input id="pl-q" class="input" type="search" placeholder="Search a peptide, brand or use, e.g. Ozempic" autocomplete="off"></div>'
       '<div class="pl-sel"><label class="pv-sr" for="pl-g">Used for</label><select id="pl-g" class="input">%s</select></div>'
       '<div class="pl-sel"><label class="pv-sr" for="pl-f">Sold as</label><select id="pl-f" class="input">%s</select></div>'
       '<label class="pl-chk"><input type="checkbox" id="pl-c"> Sold by online clinics</label></div>'
       '<div class="pl-pills" role="group" aria-label="Status">%s</div>'
       '<div class="pl-bar"><p class="pl-count" id="pl-count" aria-live="polite">%d peptides</p><button type="button" class="pl-clear" hidden>Clear filters</button></div>'
       '<div class="pl-table" role="table" aria-label="List of peptides"><div class="pl-row pl-head" role="row">'
       '<div class="pl-c" role="columnheader">Peptide</div><div class="pl-c" role="columnheader">Used for</div><div class="pl-c" role="columnheader">Status</div>'
       '<div class="pl-c" role="columnheader">Sold as</div><div class="pl-c" role="columnheader"><span class="pv-sr">Open</span></div></div>%s'
       '<p class="pl-empty" hidden>No peptide matches. <button type="button" class="pl-clear">Clear filters</button></p></div>'
       '</div></section>'
       '<section class="section pv-faq2 pl-faq" id="faq"><div class="wrap"><div class="fq-main seller-sec faq">'
       '<h2 id="faq-h">Questions about peptides</h2><div class="faq-list">%s</div>'
       '<p class="pl-note"><span class="stamp">Checked %s</span> Status: Drugs@FDA and the FDA lists of substances pharmacies may compound, with the source on each peptide\'s page. '
       'Sold as: the forms sold by the online clinics and shops we track, plus the form of the FDA-approved product. Prices are on each peptide\'s page. '
       '<a href="/how-we-rate/">How we check</a></p></div></div></section>'
       % (N, gopts, fopts, spills, N, "".join(row(i, it) for i, it in enumerate(items)),
          "".join('<details class="faq-item"%s><summary><h3>%s</h3>%s</summary><div class="fq-a">%s</div></details>' % (" open" if i == 0 else "", H.escape(q), CHEV, a) for i, (q, a) in enumerate(FAQ)),
          checked))

JS = r'''<script>(function(){var R=document.querySelector(".pl-sec");if(!R)return;
var q=R.querySelector("#pl-q"),g=R.querySelector("#pl-g"),f=R.querySelector("#pl-f"),c=R.querySelector("#pl-c"),pills=[].slice.call(R.querySelectorAll(".pl-pill")),rows=[].slice.call(R.querySelectorAll(".pl-row[data-q]")),
cnt=R.querySelector("#pl-count"),clr=[].slice.call(R.querySelectorAll(".pl-clear")),empty=R.querySelector(".pl-empty"),st="";
function norm(x){return (x||"").toLowerCase().replace(/[\s\-+().,]/g,"");}
function apply(push){var nq=norm(q.value),n=0;rows.forEach(function(r){var ok=(!nq||norm(r.dataset.q).indexOf(nq)>=0)&&(!g.value||(" "+r.dataset.g+" ").indexOf(" "+g.value+" ")>=0)&&(!f.value||(" "+r.dataset.f+" ").indexOf(" "+f.value+" ")>=0)&&(!c.checked||r.dataset.c==="1")&&(!st||(" "+r.dataset.s+" ").indexOf(" "+st+" ")>=0);r.hidden=!ok;if(ok)n++;});
cnt.textContent=n===rows.length?n+" peptides":n+" of "+rows.length+" peptides";empty.hidden=n>0;var any=q.value||g.value||f.value||c.checked||st;clr[0].hidden=!any;
pills.forEach(function(p){p.setAttribute("aria-pressed",p.dataset.s===st?"true":"false");});
if(push!==false){var u=new URLSearchParams();if(q.value)u.set("q",q.value);if(g.value)u.set("use",g.value);if(st)u.set("status",st);if(f.value)u.set("form",f.value);if(c.checked)u.set("clinic","1");var s=u.toString();history.replaceState(null,"",location.pathname+(s?"?"+s:""));}}
var p=new URLSearchParams(location.search);q.value=p.get("q")||"";g.value=p.get("use")||"";f.value=p.get("form")||"";c.checked=p.get("clinic")==="1";st=p.get("status")||"";
q.addEventListener("input",apply);[g,f,c].forEach(function(e){e.addEventListener("change",apply);});
pills.forEach(function(b){b.addEventListener("click",function(){st=b.dataset.s;apply();});});
clr.forEach(function(b){b.addEventListener("click",function(){q.value="";g.value="";f.value="";c.checked=false;st="";apply();q.focus();});});
R.addEventListener("click",function(e){var row=e.target.closest(".pl-row[data-href]");if(row&&!e.target.closest("a,button,.pl-tip")){location.href=row.dataset.href;return;}var b=e.target.closest(".pl-chip");R.querySelectorAll(".pl-st.on").forEach(function(x){if(!b||x!==b.parentNode)x.classList.remove("on");});if(b)b.parentNode.classList.toggle("on");});
document.addEventListener("keydown",function(e){if(e.key==="Escape")R.querySelectorAll(".pl-st.on").forEach(function(x){x.classList.remove("on");});});
apply(false);})();</script>'''

m0 = s.index("<main"); m0 = s.index(">", m0) + 1; m1 = s.index("</main>")
s = s[:m0] + new + s[m1:]
s = s.replace("</main>", "</main>" + JS, 1)
s = re.sub(r"<title>.*?</title>", "<title>List of Peptides: Uses and FDA Status (2026) | Peptide Chooser</title>", s, count=1, flags=re.S)
s = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="All %d peptides we track: what each is used for, whether it is FDA approved, how it is sold and the lowest price at online clinics. Search by name or brand.">' % N, s, count=1)
s = s.replace('"name": "Peptides and their FDA status"', '"name": "List of peptides"')
s = s.replace("</head>", '<script type="application/ld+json">' + ld_faq + "</script>\n</head>", 1)
open(P, "w", encoding="utf-8").write(s)
json.dump({"items": items, "goals": GOALS, "form": FORM, "checked": checked}, open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "_peps.json"), "w"))
print("peptides list:", N, "peptides,", len(appr), "approved,", len(sold), "sold by clinics")
