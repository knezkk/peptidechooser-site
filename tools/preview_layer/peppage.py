"""Every peptide page (1 Dec 2026): one template for all 52.
Order: hero (name, other names, status, what it is used for, at-a-glance card with our drawing),
where to get it (clinic plans, or the clinic-sold options for the same goal), jump links,
the existing price, shop, evidence, letters and facts blocks, a FAQ built from the page's own facts, sources.
Usage: python3 peppage.py <site folder>   (run after peplist.py, which writes _peps.json)
"""
import os, re, sys, json, html as H

root = sys.argv[1]
here = os.path.dirname(os.path.abspath(sys.argv[0]))
DD = json.load(open(os.path.join(here, "_peps.json")))
ITEMS = {it["slug"]: it for it in DD["items"]}
NONPEP_G = {"finasteride", "minoxidil", "tadalafil", "vardenafil", "progesterone", "testosterone", "glutathione", "ibutamoren", "nad-plus", "sildenafil"}
GOALS, FORM = DD["goals"], DD["form"]
SHORT = {"injection": "Injection", "pill": "Pill", "mouth": "Under tongue", "nasal": "Nasal spray", "topical": "Cream", "implant": "Implant", "patch": "Patch"}
CHEV = '<span class="fq-ic" aria-hidden="true"><svg width="14" height="14" viewBox="0 0 14 14"><path d="M3 5l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span>'

def block(s, start):
    tag = re.match(r"<([a-z0-9]+)", s[start:]).group(1)
    depth = 0
    for m in re.finditer(r"<(/?)%s\b[^>]*>" % tag, s[start:]):
        depth += -1 if m.group(1) else 1
        if depth == 0: return start, start + m.end()
    raise SystemExit("unbalanced " + tag)

def txt(h): return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", h))).strip()
def one(p, s):
    m = re.search(p, s, re.S); return m.group(1) if m else ""

def drawings(it):
    """our own product drawings (assets/art.svg) for how this peptide is sold"""
    k = {x for x, _, _ in it["st"]}; f = set(it["forms"]); out = []
    if "info" in k: out.append("serum-dropper")
    if "ok" in k:
        if it["slug"] in ("orforglipron", "finasteride", "tadalafil", "vardenafil", "sildenafil", "progesterone"): out.append("pill-bottle")
        if it["slug"] == "minoxidil": out.append("foam-bottle")
        if "injection" in f or "implant" in f: out.append("pen-brand" if it["slug"] in ("semaglutide", "tirzepatide", "liraglutide", "bremelanotide", "tesamorelin", "somatropin") else "vial-brand")
        if "pill" in f or "mouth" in f: out.append("pill-bottle")
        if "topical" in f and "info" not in k: out.append("foam-bottle" if it["slug"] == "minoxidil" else "cream-tube")
    elif "warn" in k: out.append("vial-compounded")
    if "neutral" in k: out.append("vial-research")
    if not out: out.append("vial-research")
    seen = []; [seen.append(x) for x in out if x not in seen]
    return seen[:2]

CONTENT = json.load(open(os.path.join(here, "pep_content.json")))
SEO = json.load(open(os.path.join(here, "pep_seo.json")))  # Google search volumes, Manufactura 2 Dec 2026
KIND = {"vial-compounded": "compounded", "vial-research": "research", "serum-dropper": "cosmetic", "cream-tube": "cosmetic"}
def art3d(ids, cls="pp-3d"):
    """our pre-rendered 3D product pictures (assets/art3d), same keys as the old drawings"""
    return "".join('<img class="%s" src="/assets/art3d/%s-480.webp" srcset="/assets/art3d/%s-240.webp 240w, /assets/art3d/%s-480.webp 480w" sizes="(max-width: 759px) 180px, 240px" width="240" height="240" alt="" loading="lazy" decoding="async">' % (cls, i, i, i) for i in ids)

def art(ids, size=96):
    return "".join('<span class="pp-draw"><svg width="%d" height="%d" viewBox="0 0 56 56" aria-hidden="true"><use href="/assets/art.svg#%s"/></svg></span>' % (size, size, i) for i in ids)

def chips(it):
    return "".join('<span class="chip chip-%s">%s</span>' % (k, H.escape(l)) for k, l, _ in it["st"])

def price_line(it):
    if not it["price"]: return ""
    return "From <b>%s</b>/mo%s" % (it["price"][0], (" at %d online clinic%s" % (it["ncl"], "" if it["ncl"] == 1 else "s")) if it["ncl"] else "")

# peptides with no goal of ours: the goal, or the clinic-sold peptide, closest to what it is used for
ALT_GOAL = {"aod-9604": "weight-loss", "ara-290": "recovery", "ghrp-2": "growth-hormone", "ghrp-6": "growth-hormone", "ibutamoren": "growth-hormone",
            "mgf": "muscle", "peg-mgf": "muscle", "acetyl-hexapeptide-8": "skin", "palmitoyl-pentapeptide-4": "skin"}
ALT_PEP = {"dihexa": ["semax"], "selank": ["semax"], "vip": ["kpv"], "ll-37": ["kpv", "glutathione"], "thymosin-alpha-1": ["kpv", "glutathione"], "thymulin": ["kpv", "glutathione"]}
def sold_alts(it):
    """clinic-sold peptides a visitor can actually buy instead: same goal first (approved first), else the closest ones"""
    gs = list(it["goals"]) or ([ALT_GOAL[it["slug"]]] if it["slug"] in ALT_GOAL else [])
    c = [x for x in DD["items"] if x["slug"] != it["slug"] and x["ncl"] and set(x["goals"]) & set(gs)]
    c.sort(key=lambda x: (0 if gs[0] in x["goals"] else 1, 0 if any(k == "ok" for k, _, _ in x["st"]) else 1, -x["ncl"]))
    if not c: c = [ITEMS[s_] for s_ in ALT_PEP.get(it["slug"], []) if s_ in ITEMS and ITEMS[s_]["ncl"]]
    return c[:3]

def alternatives(it):
    if it["ncl"] or not it["goals"]: return []
    c = [x for x in DD["items"] if x["slug"] != it["slug"] and x["ncl"] and set(x["goals"]) & set(it["goals"])]
    c.sort(key=lambda x: (0 if any(k == "ok" for k, _, _ in x["st"]) else 1, -len(set(x["goals"]) & set(it["goals"])), -x["ncl"]))
    return c[:3]

def alt_card(x):
    return ('<a class="pp-alt" href="/peptides/%s/"><span class="pp-alt-art pp-art-%s">%s</span><span class="pp-alt-b"><span class="pp-alt-n">%s</span><span class="pp-alt-s">%s</span>'
            '<span class="pp-alt-p">%s</span></span><span class="pl-btn">Compare prices</span></a>'
            % (x["slug"], KIND.get(drawings(x)[0], "brand"), art3d(drawings(x)[:1], "pp-alt-img"), H.escape(x["name"]), chips(x), price_line(x)))

def uses_html(it):
    return "".join('<a class="pl-tag" href="/%s/">%s</a>' % (g, GOALS[g]) for g in it["goals"]) + \
           "".join('<span class="pl-tag pl-tag-x">%s</span>' % H.escape(x) for x in it["extra"])

def uses_words(it):
    w = [GOALS[g].lower() for g in it["goals"]] + [x.replace(", studied", "").lower() for x in it["extra"]]
    return ", ".join(w[:-1]) + (" and " if len(w) > 1 else "") + w[-1] if w else ""

# lowest monthly plan = the lowest price in the page's own clinic list (same number the page shows)
for slug, it in ITEMS.items():
    p = os.path.join(root, "peptides", slug, "index.html")
    if not os.path.isfile(p): continue
    w = open(p, encoding="utf-8").read()
    w = w[w.find('id="where"'):]; w = w[:w.find("</section>")]
    nums = [float(x) for x in re.findall(r'<span class="num">\$([\d.,]+)/mo</span>', w.replace(",", ""))]
    if nums and (not it["price"] or min(nums) < float(it["price"][0].strip("$").replace(",", ""))):
        it["price"] = ["$%g" % min(nums), ""]
    # the clinic price table: lowest of any plan, and lowest FDA-approved (brand) plan
    it["lo"] = it["lo_ok"] = None
    if it["ncl"] and 'id="sold"' in open(p, encoding="utf-8").read():
        t = open(p, encoding="utf-8").read(); t = t[t.find('id="sold"'):]; t = t[:t.find("</section>")]
        allp, okp = [], []
        for r in re.findall(r"<tr data-s=.*?</tr>", t, re.S):
            m = re.search(r'data-l="Per month"><span class="num">\$([\d.,]+)', r)
            if not m: continue
            v = float(m.group(1).replace(",", "")); allp.append(v)
            if "chip-ok" in r: okp.append(v)
        for li in re.findall(r"<li>.*?</li>", w, re.S):
            m = re.search(r'<span class="num">\$([\d.,]+)/mo', li)
            if m and "chip-warn" not in li and "chip-neutral" not in li: okp.append(float(m.group(1).replace(",", "")))
        if allp: it["lo"] = min(allp)
        if okp: it["lo_ok"] = min(okp)
        if it["lo"] is not None: it["price"] = ["$%g" % it["lo"], ""]

done = 0
for slug in sorted(os.listdir(os.path.join(root, "peptides"))):
    p = os.path.join(root, "peptides", slug, "index.html")
    if not os.path.isfile(p) or slug not in ITEMS: continue
    s = open(p, encoding="utf-8").read()
    if "pp-hero" in s: continue
    it = ITEMS[slug]; name = H.escape(it["name"])
    hs, he = block(s, s.index('<section class="hero hero-goal seller-pg pep-pg">'))
    hero = s[hs:he]
    status_p = one(r'(<p class="pep-status">.*?</p>)', hero)
    intro = one(r'<p class="intro">(.*?)</p>', hero)
    checked = one(r"Checked ([A-Z][a-z]{2} \d{1,2}, \d{4})", hero)
    where = ""
    if 'id="where"' in hero:
        ws, we = block(hero, hero.rfind("<div", 0, hero.index('id="where"')))
        where = re.sub(r"<h2>Where to get it</h2>", "", hero[ws:we], count=1)
    facts = dict((txt(a), b) for a, b in re.findall(r"<li><span>(.*?)</span><span>(.*?)</span></li>", s, re.S))
    rx = txt(facts.get("Prescription needed", ""))
    has_list = "where-list" in where and it["ncl"] > 0
    alts = alternatives(it)

    # ---------- parts of the old page we keep ----------
    def sec(id_):
        i = s.find('<section class="section pep-sold" id="%s">' % id_)
        if i < 0: return ""
        a, b = block(s, i); return s[a:b]
    sold, shops = sec("sold"), sec("shops")
    ev_rows = re.findall(r'<tr><td><a class="name" href="/([a-z-]+)/">(.*?)</a>.*?</td><td data-l="Evidence in people">(.*?)</td><td data-l="What the goal page says">(.*?)</td></tr>', s, re.S)
    let_rows = re.findall(r'<tr><td class="num">.*?</tr>', s[s.find('id="letters"'):][:40000], re.S) if 'id="letters"' in s else []
    n_let = len(re.findall(r'<td class="num">', s[s.find('id="letters"'):s.find('id="letters"') + 60000])) if 'id="letters"' in s else 0
    m = re.search(r"(\d+) FDA warning letters? names?", s); n_let = int(m.group(1)) if m else n_let
    guides = re.findall(r'<li><a href="(/learn/[^"]+|/compare/[^"]+)">(.*?)</a></li>', s)
    seen = set(); guides = [g for g in guides if not (g[0] in seen or seen.add(g[0]))]
    old_src = one(r'<ol class="small sources[^"]*"[^>]*>(.*?)</ol>', s)
    presc = one(r'<section class="section" id="prescription">.*?<p>(.*?)</p>', s)
    comp = re.sub(r'<span class="chip[^"]*">.*?</span>\s*', "", facts.get("Pharmacy compounding", "") or facts.get("HHS compounding policy", ""), count=1).strip()
    C = CONTENT.get(slug) or {}
    approved = any(k == "ok" for k, _, _ in it["st"])
    nsrc = len(re.findall(r"<li\b", old_src))
    def ref(n):  # content source n (1-based) -> footnote after the old sources
        return ' <a class="ref" href="#src-%d" data-n="%d">Source</a>' % (nsrc + n, nsrc + n) if n else ""  # the site's ref format (release R1: "[n]" reads as a placeholder)
    def tip(text, label="What does this mean?"):
        text = re.sub(r"^(By injection|As a cream or serum): \1:", r"\1:", text, flags=re.I)
        text = re.sub(r"^(By injection): By injection:", r"\1:", text)
        return '<button class="pp-q" type="button" aria-label="%s" data-pp-tip="%s">?</button>' % (label, H.escape(text, True))
    GRADE_TIP = {"Strong": "FDA approval for this use, or several large trials in people.", "Some": "At least one randomised controlled trial in people.",
                 "Small": "Only small or uncontrolled studies in people.", "Animals only": "Only studies in animals or cells, not in people.",
                 "None": "No published studies.", "Not rated yet": "We have not rated the evidence for this peptide yet."}
    GRADE_CLS = {"Strong": "ok", "Some": "ok", "Small": "warn", "Animals only": "neutral", "None": "neutral", "Not rated yet": "neutral"}
    def grade(g): return '<span class="chip chip-%s pp-grade">%s</span>%s' % (GRADE_CLS.get(g, "neutral"), H.escape(g), tip(GRADE_TIP.get(g, ""), "What %s means" % g))
    ev = C.get("evidence") or ("Strong" if approved else "Not rated yet")
    ev_line = C.get("evidence_line") or ("FDA approved for at least one use." if approved else "We have not summarised the research yet.")
    st_html = "".join('<span class="chip chip-%s">%s</span>%s' % (k, H.escape(l), tip(mn, "What %s means" % l)) for k, l, mn in it["st"])
    SHORT_ST = {"ok": "FDA approved.", "warn": "Not FDA approved. Licensed pharmacies may make it on a prescription.", "info": "Sold as a cosmetic ingredient, not as a drug.", "neutral": "Not FDA approved for any use."}
    st_line = SHORT_ST.get(it["st"][0][0], "") if it["st"] else ""
    if not approved and it["ncl"] and {k for k, _, _ in it["st"]} <= {"neutral", "warn"}: st_line = "Not FDA approved. Licensed pharmacies may make it on a prescription."
    if {k for k, _, _ in it["st"]} == {"info", "neutral"}: st_line = "Sold as a cosmetic ingredient. As an injection it is not FDA approved."
    elif len(it["st"]) > 1: st_line = " ".join(SHORT_ST.get(k, "") for k, _, _ in it["st"])
    if it["ncl"] and it["price"]: legal = "Yes, on a prescription from %d online clinic%s we track, from %s/mo." % (it["ncl"], "" if it["ncl"] == 1 else "s", it["price"][0])
    elif approved: legal = "Yes, on a prescription from your doctor. No online clinic we track sells it."
    else: legal = "Not as an approved medicine. No online clinic we track sells it."
    what1 = C.get("what", "").split(". ")[0].rstrip(".") + "." if C.get("what") else ("%s is a %s%s." % (name, "medicine" if it["slug"] in NONPEP_G else "peptide", (" used for " + uses_words(it)) if uses_words(it) else ""))

    # ================= layout v5 (2 Dec 2026): one fact table + buy card, then prices, FAQ, sources =================
    aka = ('<p class="pp-aka">Also called %s</p>' % H.escape(it["alias"])) if it["alias"] else ""
    wd = C.get("wada")
    # buy card (right, sticky): the 3 cheapest clinic plans, or what to do instead
    # parse each clinic row on its own, so extra chips (FDA letter, Compounded) can never shift the columns
    wl = []
    if has_list:
        for li in re.findall(r'<li><span class="where-who">.*?</li>', where, re.S):
            m_n = re.search(r'<a class="name" href="([^"]+)">(.*?)</a>', li, re.S)
            m_s = re.search(r'<span class="sub">(.*?)</span></span>', li, re.S)
            m_p = re.search(r'<span class="num">(.*?)</span>', li, re.S)
            m_b = re.search(r'(<a [^>]*class="btn [^"]*"[^>]*>.*?</a>)', li, re.S)
            if not (m_n and m_p and m_b): continue
            sub = m_s.group(1) if m_s else ""
            chips = re.findall(r'(<(?:a|span) class="chip[^"]*"[^>]*>[^<]*</(?:a|span)>)', li)
            sub_txt = re.sub(r'<[^>]+>', "", re.sub(r'<span class="chip[^"]*">[^<]*(</span>)?', "", sub)).strip()
            seen = set(); chips = [c for c in chips if not (re.sub(r"<[^>]+>", "", c) in seen or seen.add(re.sub(r"<[^>]+>", "", c)))]
            wl.append((m_n.group(1), m_n.group(2), sub_txt, m_p.group(1), m_b.group(1), chips))
    if wl:
        rows = "".join('<li><span class="pb-w"><a href="%s">%s</a><span class="pb-s">%s</span>%s</span><span class="pb-p">%s</span>%s</li>'
                       % (u, n, sb, ('<span class="pb-c">%s</span>' % "".join(ch)) if ch else "", pr,
                          re.sub(r'class="btn ([^"]*)"', lambda m: 'class="btn %s pb-btn"' % m.group(1).replace(" pb-btn", ""), a))
                       for u, n, sb, pr, a, ch in wl[:3])
        buyc = '<p class="pb-h">Cheapest plans at online clinics</p><ul class="pb-list">%s</ul><a class="pb-all" href="#sold">All %d clinics and prices</a>' % (rows, it["ncl"])
    elif approved:
        buyc = '<p class="pb-h">Where to get it</p><p class="pb-t">No online clinic we track sells it. It is a prescription medicine, so your doctor can prescribe it.</p>'
    else:
        buyc = '<p class="pb-h">Where to get it</p><p class="pb-t">No online clinic we track sells it.%s</p>' % (" Research-use shops sell it labelled not for people; we don't link to them." if (shops or sold) else "")
    side = ('<aside class="pp-side"><div class="pp-card" id="buy"><div class="pp-art pp-art-%s">%s</div><div class="pb">%s</div></div></aside>'
            % (KIND.get(drawings(it)[0], "brand"), art3d(drawings(it)[:1]), buyc))

    # approved alternative (every peptide that is not FDA approved)
    def mini(x):
        return ('<a class="pp-mini" href="/peptides/%s/"><img src="/assets/art3d/%s-240.webp" width="44" height="44" alt="" loading="lazy"><span class="pm-n">%s</span><span class="pm-p">%s</span></a>'
                % (x["slug"], drawings(x)[0], H.escape(x["name"]), ("from %s/mo" % x["price"][0]) if x["price"] else "doctor's prescription"))
    g0 = it["goals"][0] if it["goals"] else None
    ap = []
    if approved:
        alt_v = ""
    else:
        ap = sorted([x for x in DD["items"] if g0 and g0 in x["goals"] and any(k == "ok" for k, _, _ in x["st"])], key=lambda x: (-x["ncl"], x["name"]))
        alt_v = ('<div class="pp-minis">%s</div>' % "".join(mini(x) for x in ap[:3])) if ap else \
                H.escape("There is no FDA-approved peptide for %s. A doctor can tell you which approved treatments fit you." % (GOALS[g0].lower() if g0 else "its uses"))

    # one fact table: 4 groups, the same rows on every page
    uses_v = " ".join('<span class="pp-use">%s%s</span>' % (('<a href="/%s/">%s</a>' % (u["goal"], GOALS[u["goal"]])) if u.get("goal") in GOALS else H.escape(u.get("label", "")),
                       '<span class="chip chip-%s">%s</span>' % (GRADE_CLS.get(u["grade"], "neutral"), u["grade"])) for u in C["uses"]) if C.get("uses") else (uses_html(it) or "We list no use for it yet.")
    if C.get("studies"):
        res_v = '<ul class="pp-rl">%s</ul>' % "".join('<li><b>%s</b> <span class="pp-rm">%s · %s</span><br>%s%s</li>' % (H.escape(x["name"]), H.escape(x["n"]), H.escape(x["time"]), H.escape(x["result"]), ref(x.get("src"))) for x in C["studies"])
        if C.get("not_studied"): res_v += '<p class="pp-rn">Not studied: %s</p>' % H.escape(C["not_studied"])
    else:
        res_v = '<span class="pp-empty">Not summarised yet.</span>'
    sf = C.get("safety")
    if sf:
        saf_v = ("" if sf["human_data"] else '<p class="pp-warn">No safety data from large studies in people.</p>') + \
                '<p><b>Common:</b> %s%s</p><p><b>Serious:</b> %s</p>%s' % (H.escape(sf["common"]), ref(sf.get("src")), H.escape(sf["serious"]), ('<p><b>Who should not use it:</b> %s</p>' % H.escape(sf["who_not"])) if sf.get("who_not") else "")
    else:
        saf_v = '<span class="pp-empty">Not summarised yet.%s</span>' % (" The FDA label lists them." if approved else " There is no FDA review of its safety.")
    how_v = H.escape(C["route"]) if C.get("route") else ("%s. %s" % (", ".join(FORM.get(f, f) for f in it["forms"]) or "Not tracked", "The FDA label sets the dose." if approved else "No tested dose for people; we don't give doses."))
    lg = next((g for g in guides if "legal" in g[0]), None)
    G = [("Benefits and results", [
            ("Benefits (used for)", uses_v, "What people use it for, with how strong the evidence is in people."),
            ("Evidence in people", '%s %s' % (grade(ev), H.escape(ev_line)), ""),
            ("Results in studies", res_v, ""),
            ("Side effects", saf_v, ""),
            ("How it is taken", how_v, "We only say how it is taken. We never give doses for peptides that are not approved.")]),
         ("Is %s legal?" % name, [
            ("FDA status", '<span class="pp-chips">%s</span> %s' % (st_html, H.escape(" ".join(mn for _, _, mn in it["st"]))), "")] +
            [(k2, re.sub(r'<span class="chip[^"]*">.*?</span>\s*', "", facts[k2], count=1).strip(), "") for k2 in ("FDA approval", "Approved brands", "Shortage list", "HHS compounding policy") if facts.get(k2)] + [
            ("Made by pharmacies", comp or "We have no note on this.", "Licensed pharmacies can make (compound) some drugs for one patient on a prescription."),
            ("Prescription", H.escape(rx) or "Not stated", "")] +
            ([("On prescription today", presc, "")] if presc else []) + [
            ("Sport (WADA)", (H.escape(wd["text"]) + ref(wd.get("src"))) if wd else "Not checked yet.", "The anti-doping list that tested athletes must follow."),
            ("FDA warning letters", ('%d letter%s to sellers name it. <a href="/fda-warning-letters/?sub=%s">See them</a>' % (n_let, "" if n_let == 1 else "s", slug)) if n_let else "No FDA warning letter we track names it.", "Letters the FDA sent to companies selling it. They are about the sellers, not the people who bought it.")] +
            ([("Read more", '<a href="%s">%s</a>' % lg, "")] if lg else [])),
         ("Price and where to buy", [
            ("Price at online clinics", ('<b>%d</b> we track, from <b>%s/mo</b>. <a href="#sold">All prices</a>' % (it["ncl"], it["price"][0])) if it["ncl"] and it["price"] else "None we track.", "Online clinics that prescribe it and ship it to you, from the ones we check."),
            ("Sold as", H.escape(", ".join(FORM.get(f, f) for f in it["forms"])) or "Not tracked yet", "Every form we have seen it sold in, by clinics or shops.")] +
            ([("FDA-approved alternative", alt_v, "Peptides for the same goal that the FDA has approved.")] if not approved else []) + [
            ("Quality", 'Depends on the seller, not the peptide. <a href="/sellers/#substance=%s">Seller checks</a> · <a href="/learn/how-to-read-a-coa/">How to read a COA</a>%s'
                        % (slug, (' · <a href="/fda-warning-letters/?sub=%s">%d FDA warning letter%s</a>' % (slug, n_let, "" if n_let == 1 else "s")) if n_let else ""), "What is in a vial depends on who makes it.")])]
    table = '<div class="pp-ft">%s</div>' % "".join(
        '<section class="pp-fg"><h2 class="pp-fgh">%s</h2><dl>%s</dl></section>' % (gh, "".join('<div class="pp-fr"><dt>%s%s</dt><dd>%s</dd></div>' % (k, tip(t, "About " + k) if t else "", v) for k, v, t in rows))
        for gh, rows in G)
    intro = H.escape(C["what"]) if C.get("what") else H.escape(what1)
    sa = sold_alts(it) if not it["ncl"] else []
    if sa:
        buyc += '<p class="pb-h pb-h2">Online clinics sell these instead</p><div class="pp-minis">%s</div>' % "".join(mini(x) for x in sa)
    elif not it["ncl"]:
        buyc += '<p class="pb-t pb-t2">We track no clinic-sold option for what it is used for. <a href="/#quiz">Find a peptide for your goal</a></p>'
    if not approved and ap and not sa:
        buyc += '<p class="pb-h pb-h2">FDA-approved options for %s</p><div class="pp-minis">%s</div>' % (GOALS[g0].lower(), "".join(mini(x) for x in ap[:3]))
    LBL = {("info",): "Cosmetic", ("neutral",): "Not approved", ("warn",): "Not approved", ("ok",): "FDA approved"}
    def hchip(k, l, mn):
        lab = l
        if len(it["st"]) > 1: lab = l + (" (cream)" if k == "info" else " (injection)" if "injection" in mn.lower() else "")
        return '<button type="button" class="chip chip-%s pp-hc" aria-label="%s" data-pp-tip="%s">%s</button>' % (k, H.escape(lab), H.escape(re.sub(r"^(By injection|As a cream or serum): ", "", mn), True), H.escape(lab))
    if not approved and it["ncl"] and len(it["st"]) == 1:
        hchips = hchip(*it["st"][0]) + '<button type="button" class="chip chip-warn pp-hc" aria-label="Pharmacy-made" data-pp-tip="Licensed pharmacies make it for one patient on a prescription. That is not FDA approval.">Pharmacy-made on prescription</button>'
    else:
        hchips = "".join(hchip(*x) for x in it["st"])
    hero = ('<section class="section pp-pdp"><div class="wrap pp-pdp-g">'
            '<div class="pp-pic pp-art-%s">%s</div>'
            '<div class="pp-info"><p class="pp-eyebrow"><a href="/peptides/">Peptides</a>%s</p><h1>%s<span class="pp-h1s">%s, legal status and price</span></h1>%s'
            '<p class="pp-status">%s</p><p class="pp-intro">%s</p>'
            '<div class="pb" id="buy">%s</div>'
            '<p class="pp-meta"><a href="/about/">Peptide Chooser editorial team</a> · Checked %s · Not medical advice</p></div></div></section>'
            % (KIND.get(drawings(it)[0], "brand"), art3d(drawings(it)[:1], "pp-pic-img").replace('sizes="(max-width: 759px) 180px, 240px"', 'sizes="(max-width: 759px) 240px, 480px"'), (" · " + GOALS[g0]) if g0 else "", name, ("Side effects, benefits" if (SEO.get(slug, {}).get("side") or 0) >= (SEO.get(slug, {}).get("benefits") or 0) else "Benefits, side effects"), aka, hchips, intro, buyc, C.get("checked", checked)))
    # release R1 (owner Q1 A, 4 Dec 2026): the book's status line with its source link stays on every peptide page
    # (pages/peptide.md, check-parts), under the status chips, without its chip (the chips above carry it)
    if status_p and re.search(r'rel="nofollow">(?:FDA source|Source)</a>', status_p):
        hero = hero.replace('<p class="pp-intro">', re.sub(r'<span class="chip[^"]*">[^<]*</span>\s*', '', status_p, count=1) + '<p class="pp-intro">', 1)
    top = hero + '<section class="section pp-sec pp-facts" id="facts"><div class="wrap"><h2>%s at a glance</h2>%s</div></section>' % (name, table)
    if shops and sold:
        shops = re.sub(r'<div class="sec-hd"><div><h2>(.*?)</h2>', r'<details class="pp-ai pp-shops"><summary><span>\1: %d shops, not linked</span>%s</summary><div class="sec-hd"><div>' % (len(re.findall(r"<tr><td><a class=\"name\"", shops)) or 10, CHEV), shops, count=1)
        shops = shops.replace("</div>\n</section>", "</details></div>\n</section>", 1) if "</div>\n</section>" in shops else shops.replace("</div></section>", "</details></div></section>", 1)
    prices = (sold + shops).replace('class="section pep-sold"', 'class="section pp-sec pep-sold"') if (sold or shops) else ""
    quality = read = ""
    # ---------- 12 FAQ: 8 fixed questions, each from a section above ----------
    def first(htmltext): return txt(htmltext)
    Q = [("What is %s?" % it["name"], "<p>%s </p>" % (H.escape(C["what"]) if C.get("what") else H.escape(what1))),
         ("What are the benefits of %s?" % it["name"], "<p>%s <a href=\"#uses\">More</a></p>" % (H.escape(", ".join([GOALS[u["goal"]] if u.get("goal") in GOALS else u.get("label", "") for u in C["uses"]])) + "." if C.get("uses") else (H.escape(uses_words(it)[:1].upper() + uses_words(it)[1:]) + "." if uses_words(it) else "We list no use for it yet."))),
         ("Does %s work?" % it["name"], "<p><b>Evidence in people: %s.</b> %s <a href=\"#research\">The research</a></p>" % (ev, H.escape(ev_line))),
         ("What are the side effects of %s?" % it["name"], "<p>%s <a href=\"#safety\">More</a></p>" % (H.escape(sf["common"]) + ("" if sf["human_data"] else " There is no safety data from large studies in people.") if sf else ("The FDA label lists them." if approved else "There is no FDA review of its safety."))),
         ("Is %s legal and FDA approved?" % it["name"], "<p><b>%s.</b> %s <a href=\"#legal\">More</a></p>" % (H.escape(" / ".join(l for _, l, _ in it["st"])), st_line)),
         ("Do I need a prescription for %s?" % it["name"], "<p>%s</p>" % (H.escape(rx) or "We have no answer for this one yet.")),
         ("How much does %s cost?" % it["name"], "<p>%s</p>" % (("From %s/mo at the online clinics we track. <a href=\"#sold\">All prices</a>" % it["price"][0]) if it["price"] else "No online clinic we track sells it, so we show no monthly price.")),
         ("Where can I buy %s?" % it["name"], "<p>%s <a href=\"#buy\">Where to get it</a></p>" % H.escape(legal))]
    faq = ('<h2 id="faq-h">Questions about %s</h2><div class="faq-list">%s</div>'
           % (name, "".join('<details class="faq-item"><summary><h3>%s</h3>%s</summary><div class="fq-a">%s</div></details>' % (H.escape(q), CHEV, a) for q, a in Q)))
    faq_html = '<section class="section pp-sec pv-faq2 pp-faq" id="faq"><div class="wrap"><div class="fq-main seller-sec faq">%s</div></div></section>' % faq
    ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": txt(a).replace(" More", "")}} for q, a in Q]})

    # ---------- 13 sources ----------
    extra = "".join('<li id="src-%d">%s, %s: <a href="%s" rel="nofollow">%s</a></li>' % (nsrc + i + 1, H.escape(o), H.escape(t), H.escape(u), H.escape(u.split("//")[1][:60])) for i, (o, t, u) in enumerate(C.get("sources", [])))
    # sources: same markup and look as every other page (pv-src)
    def src_new(n, o, t, u):
        short = re.sub(r"^https?://(www\.)?", "", u).rstrip("/"); short = short[:40] + "…" if len(short) > 42 else short
        return ('<li value="%d" id="src-%d"><span class="src-n" aria-hidden="true">%d</span><div class="src-b"><p class="src-t"><b>%s</b><span class="src-dot" aria-hidden="true">·</span>%s</p>'
                '<p class="src-m"><span>Read %s</span><a href="%s" rel="nofollow noopener" target="_blank" title="%s">%s<span aria-hidden="true"> ↗</span></a></p></div></li>'
                % (n, n, n, H.escape(o), H.escape(t), H.escape(C.get("checked", "")), H.escape(u), H.escape(u), H.escape(short)))
    extra = "".join(src_new(nsrc + i + 1, o, t, u) for i, (o, t, u) in enumerate(C.get("sources", [])))
    src_html = ('<section class="section pp-sec" id="sources"><div class="wrap"><section class="pep-sources" aria-labelledby="sources-h"><h2 id="sources-h" class="h-sources">Sources</h2>'
                '<ol class="small sources pv-src" data-pv="1">%s%s</ol></section></div></section>' % (old_src, extra))
    jump = '<nav class="pp-jump" aria-label="On this page"><div class="wrap"><ul>%s</ul></div></nav>' % "".join('<li><a href="#%s">%s</a></li>' % (i, l) for i, l in
            [("facts", "At a glance"), ("sold" if sold else "shops", "Prices"), ("faq", "Questions"), ("sources", "Sources")] if i not in ("sold", "shops") or (sold or shops))
    ms, me = s.index("<main"), s.index("</main>")
    s = s[:hs] + top + prices + quality + read + faq_html + src_html + s[me:]
    NONPEP = {"finasteride", "minoxidil", "tadalafil", "vardenafil", "progesterone", "testosterone", "glutathione", "ibutamoren", "nad-plus"}
    tname = it["name"].split(" (")[0]
    SV = SEO.get(slug, {})
    nv = SV.get("name") or 0; pv = SV.get("peptide") or 0; av = SV.get("alias_v") or 0
    brand = it["alias"].split(",")[0].strip() if it["alias"] and SV.get("alias") not in (None, "vip", "trt", "mgf") and av >= max(1000, 0.3 * nv) else ""
    pep_word = not brand and slug not in NONPEP and "peptide" not in tname.lower() and (pv >= 0.2 * nv if nv else True)
    side_first = (SV.get("side") or 0) >= (SV.get("benefits") or 0)
    topics = "Side Effects, Benefits" if side_first else "Benefits, Side Effects"
    head_t = "%s%s%s" % (tname, (" (%s)" % brand) if brand else "", " Peptide" if pep_word else "")
    title = "%s: %s and Price (2026)" % (head_t, topics)
    if len(title) > 65: title = "%s: %s and Price" % (head_t, topics)
    if len(title) > 65: title = "%s: %s and Price" % (head_t, topics.split(", ")[0])
    meta = ("%s: what it is, benefits, side effects and if it is FDA approved. %s Checked %s." % (tname,
            ("Prices at %d online clinics from %s a month." % (it["ncl"], it["price"][0])) if it["ncl"] and it["price"] else "No online clinic sells it; see what clinics sell instead.",
            C.get("checked", checked)))
    s = re.sub(r"<title>[^<]*</title>", "<title>%s</title>" % H.escape(title), s, count=1)
    s = re.sub(r'<meta name="description" content="[^"]*"', '<meta name="description" content="%s"' % H.escape(meta, True), s, count=1)
    s = re.sub(r'<meta property="og:title" content="[^"]*"', '<meta property="og:title" content="%s"' % H.escape(title, True), s, count=1)
    s = re.sub(r'<meta property="og:description" content="[^"]*"', '<meta property="og:description" content="%s"' % H.escape(meta, True), s, count=1)
    s = s.replace("</head>", '<script type="application/ld+json">' + ld + "</script>\n</head>", 1)
    open(p, "w", encoding="utf-8").write(s)
    done += 1
print("peptide pages:", done)
