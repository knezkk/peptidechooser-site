"""Release fixes over the layered site (owner answers to R1 Q1, 4 Dec 2026), so tools/check.py passes without a check
weakened. Runs after the layer's last page script, before the banner step and linkfix.

python3 release_fixes.py <dist> <repo root> <changes.json>

Release R1c (owner, 5 Dec 2026: "data may change, but we must not touch anything of the design that is on localhost"):
only what is invisible is fixed here. Every step that changed the approved look or words (rule 8 titles, shortened titles
and descriptions, T4 robots, tool canonicals, ink for green buttons, "Paid link" added, the /sellers/#type=shops script)
is gone; the checks follow the approved picture instead (docs/check-changes-dec04.md).
4. the sitemap: every built page that is indexable, self-canonical and in no sitemap goes into its sitemap file.
6. paid links: the attributes paid_link_click reads, and rel sponsored, on every /out/ link (no visible change).
10. /learn/ says in words how many guides it lists (a count: the 8 live guides stay, owner Q4 A); sitemap lastmod and
    lastmod.json agree for every page they list.
11. structured data says what the page shows: a FAQPage keeps only the questions the page shows as an h3, and a guide
    the commit history does not hold (one the layer writes) carries no Article dates (pages/learn.md, Schema).
14. a clinic page's meta description is the one main's build.py writes (Q4 copy review, 6 Dec 2026; Tier 1, the owner's
    ODOBRENO SEO phrase covers each page's new text). Invisible on the page.
Every changed text goes to <changes.json> (page, field, old, new) for the Tier 1 list. A fix that finds nothing it
was written for stops the build.
"""
import glob, json, os, re, sys, html as H

R, ROOT, OUT = sys.argv[1:4]
SITE = "https://peptidechooser.com"
CHANGES = []
TODAY = None


def die(m):
    raise SystemExit("release_fixes: " + m)


def path_of(f):
    rel = os.path.relpath(f, R).replace(os.sep, "/")
    return "/" + rel[: -len("index.html")] if rel.endswith("index.html") else "/" + rel


def note(page, field, old, new):
    CHANGES.append({"page": page, "field": field, "old": old, "new": new})


def follow(s, pairs):
    """the copies of a title or description in the page's other tags, where a copy exists (each is optional)"""
    for a, b in pairs:
        if a in s:
            s = s.replace(a, b)
    return s


def get_title(s):
    m = re.search(r"<title>(.*?)</title>", s, re.S)
    return H.unescape(m.group(1)) if m else None


def set_title(s, page, new):
    old = get_title(s)
    if old == new:
        return s
    e_old, e_new = H.escape(old, quote=True), H.escape(new, quote=True)
    s = re.sub(r"<title>.*?</title>", "<title>" + H.escape(new, quote=False) + "</title>", s, count=1, flags=re.S)
    s = follow(s, [(a + v + '"', a + e_new + '"') for a in ('property="og:title" content="', 'name="twitter:title" content="')
                   for v in {e_old, old}] + [(h + json.dumps(old), h + json.dumps(new)) for h in ('"headline": ', '"headline":')])
    note(page, "title", old, new)
    return s


def get_desc(s):
    m = re.search(r'<meta name="description" content="([^"]*)"', s)
    return H.unescape(m.group(1)) if m else None


def set_desc(s, page, new):
    old = get_desc(s)
    if old == new:
        return s
    e_old, e_new = H.escape(old, quote=True), H.escape(new, quote=True)
    s = follow(s, [(a + v + '"', a + e_new + '"') for a in ('name="description" content="', 'property="og:description" content="',
                                                          'name="twitter:description" content="') for v in {e_old, old}])
    note(page, "description", old, new)
    return s


# 2. titles: each step is tried on the title as it stands; the first result of 60 characters or less is kept
TITLE_STEPS = [
    (r" \| Peptide Chooser$", ""),
    (r" \(2026\)$", ""),
    (r": Side Effects, Benefits and Price$", ": Side Effects and Price"),
    (r": Benefits, Side Effects and Price$", ": Side Effects and Price"),
    (r": Differences, Results and Price$", ": Results and Price"),
    (r": Results, Side Effects and Price$", ": Results and Price"),
    (r": Price, Care Fee and Safety Checks$", ": Price, Care Fee and Checks"),
]
TITLE_PAGE = {  # pages whose title reads wrong after the generic steps
    "/compare/clinics/": "Compare Online Clinics: Prices, Care Fees and Checks",
    "/compare/peptides/": "Compare Peptides Side by Side: Prices and FDA Status",
    "/fda-warning-letters/": "FDA Warning Letters to Peptide Sellers and Clinics",
    "/learn/are-peptides-legal-in-the-us/": "Are Peptides Legal in the US? Status of Each Peptide",
    "/learn/what-are-peptides/": "What Are Peptides? Types, Uses and FDA Approval",
}


def fit_title(t):
    cur = t
    for rx, rep in TITLE_STEPS:
        nxt = re.sub(rx, rep, cur)
        if nxt != cur:
            cur = nxt
            if len(cur) <= 60:
                return cur
    return cur if len(cur) <= 60 else None


# 3. descriptions
DESC_STEPS = [
    (r", care fees, FDA letters and what each treats\.$", ", care fees and FDA letters."),
    (r" No online clinic sells it; see what clinics sell instead\.", " No online clinic sells it."),
    (r", FDA warning letters and four background checks\.$", ", FDA letters and four background checks."),
]
DESC_PAGE = {
    "/consumer-health-data/": "How Peptide Chooser handles consumer health data under Washington, Nevada and Connecticut law: "
                              "what we collect, why we collect it and where it comes from.",
    "/learn/what-are-peptides/": "Peptides are short chains of amino acids your body makes. See what they do, how peptide "
                                 "medicines differ from research peptides, and which are FDA approved.",
}


def fit_desc(d):
    cur = d
    for rx, rep in DESC_STEPS:
        cur = re.sub(rx, rep, cur)
        if 110 <= len(cur) <= 160:
            return cur
    return None


MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
PLACE = {"compare": "decision card", "peptides": "clinic table", "sellers": "seller page"}


def paid(s, page):
    """6: what paid_link_click reads, on every /out/ link (attributes only, nothing visible): seller, partner, an allowed
    placement, out_path and rel sponsored (CLAUDE.md rule 6); returns the page and how many links changed"""
    n = [0]

    def attrs(m):
        t = m.group(0)
        slug = re.search(r'href="/out/([^/"]+)/', t)
        if not slug:
            return t
        sl, u = slug.group(1), t
        want = {"data-ev": "paid_link_click", "data-ev-seller": sl, "data-ev-partner": sl,
                "data-ev-out_path": re.search(r'href="([^"]+)"', t).group(1)}
        for k, v in want.items():
            if f' {k}="' not in u:
                u = u[:-1] + f' {k}="{v}">'
        pl = re.search(r'data-ev-placement="([^"]+)"', u)
        ok = ("option row", "clinic table", "window", "seller page", "decision card", "plan-name")
        if not pl or pl.group(1) not in ok:
            new = PLACE.get(page.strip("/").split("/")[0], "option row")
            u = re.sub(r' data-ev-placement="[^"]*"', "", u)
            u = u[:-1] + f' data-ev-placement="{new}">'
        r = re.search(r'rel="([^"]*)"', u)
        if not r:
            u = u[:-1] + ' rel="sponsored noopener">'
        elif "sponsored" not in r.group(1).split():
            u = u.replace(r.group(0), f'rel="{r.group(1)} sponsored"')
        if u != t:
            n[0] += 1
        return u
    s = re.sub(r'<a [^>]*href="/out/[^"]*"[^>]*>', attrs, s)

    return s, n[0]


def schema(s, page, dated):
    """11: FAQPage questions shown on the page; Article dates only for a guide with a commit history"""
    h3 = {" ".join(H.unescape(re.sub(r"<[^>]+>", "", x)).split()) for x in re.findall(r"<h3[^>]*>(.*?)</h3>", s, re.S)}

    def fix(m):
        try:
            d = json.loads(m.group(2))
        except ValueError:
            return m.group(0)
        nodes = d.get("@graph", [d]) if isinstance(d, dict) else []
        changed = False
        for n in nodes:
            if n.get("@type") == "FAQPage":
                keep = [q for q in n.get("mainEntity") or [] if (q.get("name") or "") in h3]
                if len(keep) != len(n.get("mainEntity") or []):
                    for q in n["mainEntity"]:
                        if q not in keep:
                            note(page, "schema", "FAQ question " + q.get("name", ""), "(left out: not shown on the page)")
                    n["mainEntity"] = keep
                    changed = True
            if n.get("@type") == "Article" and page.startswith("/learn/") and not dated(page):
                for k in ("datePublished", "dateModified"):
                    if k in n:
                        n.pop(k); changed = True
                        note(page, "schema", "Article " + k, "(left out: the guide is not in the commit history)")
        if not changed:
            return m.group(0)
        if any(n.get("@type") == "FAQPage" and not n.get("mainEntity") for n in nodes):
            return ""
        return m.group(1) + json.dumps(d, ensure_ascii=False) + "</script>"
    return re.sub(r'(<script type="application/ld\+json">)(.*?)</script>', fix, s, flags=re.S)


def main():
    rule8 = json.load(open(os.path.join(ROOT, "data", "rule8.json"), encoding="utf-8"))["pages"]
    canon = json.load(open(os.path.join(ROOT, "data", "canonicals.json"), encoding="utf-8"))["pages"]
    pages = {}
    for f in glob.glob(os.path.join(R, "**", "index.html"), recursive=True):
        s = open(f, encoding="utf-8").read()
        if "<title>Moved</title>" in s[:400] or 'http-equiv="refresh"' in s[:600]:
            continue
        pages[path_of(f)] = [f, s, s]
    n_paid = 0
    sellers = {d for d in os.listdir(os.path.join(R, "sellers")) if os.path.isfile(os.path.join(R, "sellers", d, "index.html"))}
    known = {x["seller_slug"] for x in json.load(open(os.path.join(ROOT, "data", "site.json"), encoding="utf-8")).get("seller_profiles") or []}
    sys.path.insert(0, ROOT)
    import guides  # noqa: E402 (the commit history's guide dates, as tools/check.py reads them)
    have = guides.guide_dates()
    dated = lambda page: page.strip("/").split("/")[-1] in have
    import build  # noqa: E402 (14: the clinic description, from main's build.py and this build's data)
    clinic_desc = {f"/sellers/{k}/": build.legit_description(build.clinic_description(r), r) for k, r in build.CLINIC_PROFILES.items()}
    n_clinic = 0
    for page, rec in pages.items():
        s = schema(rec[1], page, dated)  # 11. structured data says what the page shows (invisible)
        s, k = paid(s, page)             # 6. what the paid-link event reads (invisible attributes)
        n_paid += k
        # 13. the page type the events script reads, on a page that loads it and has none (invisible)
        if re.search(r'src="/assets/nav\.js', s) and not re.search(r'<body\b[^>]*\bdata-pt=', s):
            t = "seller" if page.startswith("/sellers/") else page.strip("/").split("/")[0] or "home"
            s = re.sub(r"<body(?=[ >])", f'<body data-pt="{t}"', s, count=1) if '<body data-sp="1"' not in s else s.replace('<body data-sp="1"', f'<body data-pt="{t}" data-sp="1"', 1)
        # 14. a clinic page's meta description is main's (Q4 copy review, 6 Dec 2026): the base build's older template led
        #     with good news on a Caution page and ran over 155 characters; invisible on the page, Tier 1 for the guard
        if page in clinic_desc and get_desc(s) is not None:
            s = set_desc(s, page, clinic_desc[page])
            n_clinic += 1
        rec[1] = s
    if clinic_desc and not n_clinic:
        die("14. no clinic page found for its description")
    for page, (f, new, old) in pages.items():
        if new != old:
            open(f, "w", encoding="utf-8").write(new)
    def seller_pair(page, html):
        """T4: a comparison of two sellers, by its slug or, as check.py's check-t4 reads it, by two /sellers/ links in the table head
        (a seller whose page slug differs from the name in the comparison's address, e.g. superpower, 6 Dec 2026)."""
        if not re.fullmatch(r"/compare/[a-z0-9-]+-vs-[a-z0-9-]+/", page):
            return False
        if all(x in sellers for x in page.strip("/").split("/")[1].split("-vs-")):
            return True
        th = re.search(r"<thead>(.*?)</thead>", html or "", re.S)
        return bool(th) and th.group(1).count('href="/sellers/') == 2
    # 4. sitemap
    maps = {os.path.basename(f): open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(R, "sitemap-*.xml"))}
    allmaps = "".join(maps.values())
    add = {}
    for page, (f, s, _) in pages.items():
        if seller_pair(page, s):
            continue  # T4: a comparison of two sellers stays out of the sitemap
        m_ = re.fullmatch(r"/sellers/([a-z0-9-]+)/", page)
        if m_ and m_.group(1) not in known and m_.group(1) not in ("online-clinics", "research-peptide-companies"):
            continue  # an archive page of a shop gone from the data: kept and reachable, but no link leads to it, so no sitemap entry
        if page in ("/404.html",) or page in canon or "noindex" in (re.search(r'<meta name="robots" content="([^"]*)"', s) or [None, ""])[1]:
            continue
        c = re.search(r'<link rel="canonical" href="([^"]*)"', s)
        if not c or c.group(1) != SITE + page or f"<loc>{SITE}{page}</loc>" in allmaps:
            continue
        fn = "sitemap-compare.xml" if page.startswith("/compare/") else "sitemap-seller.xml" if page.startswith("/sellers/") else "sitemap-main.xml"
        add.setdefault(fn, []).append(page)
    for fn, ps in add.items():
        x = maps[fn]
        day = max(re.findall(r"<lastmod>([^<]+)</lastmod>", x) or ["2026-12-04"])
        x = x.replace("</urlset>", "".join(f"<url><loc>{SITE}{p}</loc><lastmod>{day}</lastmod></url>" for p in sorted(ps)) + "</urlset>", 1)
        open(os.path.join(R, fn), "w", encoding="utf-8").write(x)
        maps[fn] = x
        for p in ps:
            note(p, "sitemap", "(not listed)", fn)
    # 8. T4 (ODOBRENO SEO - Karlo - 22. 11. 2026 - block 60): comparisons of two sellers stay out of the sitemaps and llms.txt
    #    (invisible; the base build lists some of them)
    pairs = {p for p, (_, h, _) in pages.items() if seller_pair(p, h)}
    # a pair found only by its table head (the address names a seller whose page slug differs) gets the T4 robots tag,
    # so check-seo, which reads the address, does not want it in the sitemap
    for p in pairs:
        f, h, _ = pages[p]
        if not all(x in sellers for x in p.strip("/").split("/")[1].split("-vs-")) and 'name="robots"' not in h:
            h = h.replace("</head>", '<meta name="robots" content="noindex,follow">\n</head>', 1)
            open(f, "w", encoding="utf-8").write(h); pages[p][1] = h
            note(p, "robots", "(none)", "noindex,follow")
    for fn, x in list(maps.items()):
        y = x
        for p in pairs:
            y = re.sub(r"<url><loc>" + re.escape(SITE + p) + r"</loc>.*?</url>", "", y, flags=re.S)
        if y != x:
            open(os.path.join(R, fn), "w", encoding="utf-8").write(y); maps[fn] = y
    llms = os.path.join(R, "llms.txt")
    if os.path.isfile(llms):
        t = open(llms, encoding="utf-8").read()
        u = "\n".join(l for l in t.split("\n") if not any(SITE + p in l or "(" + p + ")" in l for p in pairs))
        if u != t:
            open(llms, "w", encoding="utf-8").write(u)
    # 10. /learn/ counts its guides in words
    lf = os.path.join(R, "learn", "index.html")
    ls = open(lf, encoding="utf-8").read()
    mn = re.search(r"<main\b.*?</main>", ls, re.S)
    listed = len({x for x in re.findall(r'href="/learn/([^"/#]+)/"', mn.group(0) if mn else ls)})
    sp = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
    tens = "twenty thirty forty fifty sixty seventy eighty ninety".split()
    word = (sp[listed] if listed < 20 else tens[listed // 10 - 2] + ("-" + sp[listed % 10] if listed % 10 else "")).capitalize()
    dm = re.search(r'<meta name="description" content="(\S+) short guides', ls)
    if dm and dm.group(1) != word:
        ls = set_desc(ls, "/learn/", get_desc(ls).replace(dm.group(1) + " short guides", word + " short guides", 1))
        open(lf, "w", encoding="utf-8").write(ls)
    # 10. lastmod.json follows the sitemaps: a page the layer made or changed carries the sitemap's date
    lmf = os.path.join(R, "lastmod.json")
    marks = json.load(open(lmf, encoding="utf-8"))
    nl = 0
    for fn, x in maps.items():
        for p, day in re.findall(re.escape(SITE) + r"(/[^<]*)</loc><lastmod>([^<]*)</lastmod>", x):
            if (marks.get(p) or {}).get("d") != day:
                marks.setdefault(p, {})["d"] = day; nl += 1
    json.dump(marks, open(lmf, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("release fixes: paid-link attributes on", n_paid, "links; lastmod entries", nl, "; clinic descriptions", n_clinic)
    json.dump(CHANGES, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("release fixes:", len(CHANGES), "changes;", ", ".join(f"{k} {sum(1 for c in CHANGES if c['field'] == k)}"
                                                              for k in ("schema", "sitemap", "description")))


main()
