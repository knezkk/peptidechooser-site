"""Release fixes over the layered site (owner answers to R1 Q1, 4 Dec 2026), so tools/check.py passes without a check
weakened. Runs after the layer's last page script, before the banner step and linkfix.

python3 release_fixes.py <dist> <repo root> <changes.json>

1. rule 8: a page in data/rule8.json keeps its live title and H1 (owner: /peptides/bremelanotide/ keeps both); a layer
   subtitle inside the H1 moves out under it, same class.
2. titles within 20-60 characters: the shortenings in TITLE_STEPS, in order, until one fits; og:title, twitter:title
   and an Article headline that equal the title follow it.
3. descriptions within 110-160 characters: DESC_STEPS, and DESC_PAGE for a page that needs its own words.
4. the sitemap: every built page that is indexable, self-canonical and in no sitemap goes into its sitemap file.
5. the query-string tools /compare/clinics/vs/ and /compare/peptides/vs/: canonical to themselves and noindex, follow.
6. paid buttons (CLAUDE.md rule 6, check-parts, check-events): a green button that is not an /out/ link becomes btn-ink;
   every /out/ link carries paid_link_click, its seller, partner, an allowed placement and out_path, rel sponsored, and a
   green button with plain text gets "Paid link" right under it.
7. (dropped in R1b: the compare pages keep the approved picture; check-parts reads their check date, CH2)
8. T4 (ODOBRENO SEO - Karlo - 22. 11. 2026 - block 60): a comparison of two sellers is noindex, follow and stays out of
   the sitemap and llms.txt.
9. (dropped in R1b: the header keeps "/#quiz"; check-parts allows links into Home's quiz, CH12)
10. /learn/ says in words how many guides it lists; sitemap lastmod and lastmod.json agree for every page they list.
11. structured data says what the page shows: a FAQPage keeps only the questions the page shows as an h3, and a guide
    the commit history does not hold (one the layer writes) carries no Article dates (pages/learn.md, Schema).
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
    """6: the paid-link rules on one page; returns the page and how many buttons changed"""
    n = [0]

    def nonpaid(m):
        t = m.group(0)
        if 'href="/out/' in t:
            return t
        n[0] += 1
        return t.replace("btn btn-action", "btn btn-ink", 1)
    s = re.sub(r'<(a|button)\b[^>]*class="btn btn-action[^"]*"[^>]*>', nonpaid, s)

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

    def under(m):
        if m.group(3) or m.group(4):
            return m.group(0)
        n[0] += 1
        return m.group(0) + '<span class="paid">Paid link</span>'
    s = re.sub(r'<(\w+)([^>]*class="btn btn-action[^"]*"[^>]*)>[^<]*(?:<span class="paid">([^<]*)</span>)?</\1>(?:<span class="paid">([^<]*)</span>)?', under, s)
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
    used_title, used_desc = set(), set()
    sellers = {d for d in os.listdir(os.path.join(R, "sellers")) if os.path.isfile(os.path.join(R, "sellers", d, "index.html"))}
    site = json.load(open(os.path.join(ROOT, "data", "site.json"), encoding="utf-8"))
    pulled = (site.get("pulled_at") or "")[:10]
    pulled_txt = (MON[int(pulled[5:7]) - 1] + " " + str(int(pulled[8:10])) + ", " + pulled[:4]) if pulled else None
    n_paid = n_author = n_t4 = 0
    sys.path.insert(0, ROOT)
    import guides  # noqa: E402 (the commit history's guide dates, as tools/check.py reads them)
    have = guides.guide_dates()
    dated = lambda page: page.strip("/").split("/")[-1] in have
    t4 = set()
    for page, rec in pages.items():
        s = rec[1]
        # 11. structured data
        s = schema(s, page, dated)
        # 6. paid buttons
        s, k = paid(s, page)
        n_paid += k
        # 8. T4: two sellers compared
        m = re.fullmatch(r"/compare/([a-z0-9-]+)-vs-([a-z0-9-]+)/", page)
        if m and m.group(1) in sellers and m.group(2) in sellers:
            rob = re.search(r'<meta name="robots" content="([^"]*)"', s)
            if not rob or "noindex" not in rob.group(1):
                s = re.sub(r'<meta name="robots"[^>]*>\n?', "", s).replace("</head>", '<meta name="robots" content="noindex,follow">\n</head>', 1)
                note(page, "robots", rob.group(1) if rob else "(index)", "noindex,follow (T4, as live)")
                n_t4 += 1
            t4.add(page)
        # 1. rule 8
        if page in rule8:
            keep = rule8[page]
            if keep.get("title") and get_title(s) != keep["title"]:
                s = set_title(s, page, keep["title"])
            m = re.search(r"<h1([^>]*)>(.*?)</h1>", s, re.S)
            if m and keep.get("h1"):
                inner = m.group(2)
                sub = re.search(r'<span class="pp-h1s">(.*?)</span>', inner, re.S)
                bare = re.sub(r'<span class="pp-h1s">.*?</span>', "", inner, flags=re.S)
                text = H.unescape(re.sub(r"<[^>]+>", "", bare)).strip()
                if sub and text == keep["h1"]:
                    s = s[:m.start()] + f"<h1{m.group(1)}>{bare.strip()}</h1>" + f'<p class="pp-h1s">{sub.group(1)}</p>' + s[m.end():]
                    note(page, "h1", H.unescape(re.sub(r"<[^>]+>", "", inner)), keep["h1"] + " (subtitle under the H1)")
                elif text != keep["h1"]:
                    s = s[:m.start()] + f"<h1{m.group(1)}>{H.escape(keep['h1'], quote=False)}</h1>" + s[m.end():]
                    note(page, "h1", H.unescape(re.sub(r"<[^>]+>", "", inner)), keep["h1"])
        # 2. title
        t = get_title(s)
        if t and page not in rule8:
            if page in TITLE_PAGE and len(t) > 60:
                s = set_title(s, page, TITLE_PAGE[page]); used_title.add(page)
            elif len(t) > 60:
                n = fit_title(t)
                if not n:
                    die(f"no shorter title for {page}: {t!r}")
                s = set_title(s, page, n)
        # 3. description
        d = get_desc(s)
        if d is not None and not (110 <= len(d) <= 160):
            if page in DESC_PAGE:
                s = set_desc(s, page, DESC_PAGE[page]); used_desc.add(page)
            else:
                n = fit_desc(d)
                if not n:
                    die(f"no description within 110-160 for {page} ({len(d)}): {d!r}")
                s = set_desc(s, page, n)
        rec[1] = s
    for k in set(TITLE_PAGE) - used_title:
        die(f"title fix for {k} found nothing to fix")
    for k in set(DESC_PAGE) - used_desc:
        die(f"description fix for {k} found nothing to fix")
    # 12. /sellers/#type=shops (old links, check_layout.js): the shops are on their own list page now; the hub sends the
    #     hash there before it draws (owner Q8 B keeps the two list pages)
    if "/sellers/" in pages and "/sellers/research-peptide-companies/" in pages:
        s = pages["/sellers/"][1]
        js = '<script>if(/(^#|&)type=shops/.test(location.hash))location.replace("/sellers/research-peptide-companies/"+location.hash);</script>'
        if js not in s:
            pages["/sellers/"][1] = s.replace("</title>", "</title>" + js, 1)
            note("/sellers/", "script", "(none)", "#type=shops opens /sellers/research-peptide-companies/")
        # on the shops list page the shops section is the open one (the hub's copied tab script would close it)
        r = pages["/sellers/research-peptide-companies/"][1]
        keep = ('<script>(function(){var s=document.getElementById("shops");if(!s)return;s.hidden=false;'
                'new MutationObserver(function(){if(s.hidden)s.hidden=false;}).observe(s,{attributes:true,attributeFilter:["hidden"]});})();</script>')
        if keep not in r:
            pages["/sellers/research-peptide-companies/"][1] = r.replace("</body>", keep + "\n</body>", 1)
    # 5. the query-string tools
    for page in ("/compare/clinics/vs/", "/compare/peptides/vs/"):
        if page not in pages:
            die(f"{page} is not built")
        s = pages[page][1]
        s2 = re.sub(r'(<link rel="canonical" href=")[^"]*', lambda m: m.group(1) + SITE + page, s, count=1)
        s2 = re.sub(r'(<meta property="og:url" content=")[^"]*', lambda m: m.group(1) + SITE + page, s2, count=1)
        s2 = re.sub(r'<meta name="robots"[^>]*>\n?', "", s2)
        s2 = s2.replace("</head>", '<meta name="robots" content="noindex, follow">\n</head>', 1)
        if s2 == s:
            die(f"{page}: nothing changed")
        note(page, "canonical", "the hub page", SITE + page + " with noindex, follow (a tool page)")
        pages[page][1] = s2
    for page, (f, new, old) in pages.items():
        if new != old:
            open(f, "w", encoding="utf-8").write(new)
    # 4. sitemap
    maps = {os.path.basename(f): open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(R, "sitemap-*.xml"))}
    allmaps = "".join(maps.values())
    add = {}
    for page, (f, s, _) in pages.items():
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
    # 8. T4 pages leave the sitemaps and llms.txt
    for fn, x in list(maps.items()):
        y = x
        for p in t4:
            y = re.sub(r"<url><loc>" + re.escape(SITE + p) + r"</loc>.*?</url>", "", y, flags=re.S)
        if y != x:
            open(os.path.join(R, fn), "w", encoding="utf-8").write(y); maps[fn] = y
    llms = os.path.join(R, "llms.txt")
    if os.path.isfile(llms):
        t = open(llms, encoding="utf-8").read(); u = t
        for p in t4:
            u = "\n".join(l for l in u.split("\n") if SITE + p not in l and "(" + p + ")" not in l)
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
    print("release fixes: paid buttons", n_paid, "author lines", n_author, "T4 noindex", n_t4, "lastmod entries", nl)
    json.dump(CHANGES, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("release fixes:", len(CHANGES), "changes;", ", ".join(f"{k} {sum(1 for c in CHANGES if c['field'] == k)}"
                                                              for k in ("title", "description", "h1", "canonical", "sitemap")))


main()
