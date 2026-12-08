"""The preview layer over a built site (release R1, owner decision 4 Dec 2026, option A).

python3 tools/preview_layer/run.py dist/ [--site-json data/site.json] [--log <file>]

Runs after build.py and before tools/check.py and check_layout.js. It turns build.py's dist/ into the localhost preview
the owner approved (Claude outputs/homepage-preview-2026-11-25/), in the pack's order (PACK-README.md):
1. preview.js from its sources (js-src/), then preview.css, preview.js, pv-sources.css, pv-table.json and the images
   into dist/assets/;
2. _patch.py on the home page (the step the pack's base snapshot already carried), with data/site.json;
3. the scripts in ORDER, each through strict.py (every replace on a page counted; a call site that never found its
   target fails the build unless optional.txt names it);
4. the PREVIEW banner removed from every page (it never reaches the build);
5. linkfix, always last; then the small art3d copies (-320, -160) deleted.
The scripts run from a scratch copy of this folder, so a script that rewrites one of its JSON files (peplist writes
_peps.json) never touches the repo. Data snapshots: data_snapshots.py (w2, block D1) runs first when it exists;
until then the pack's frozen JSON is used.
"""
import hashlib, glob, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("PL_REPO", os.path.dirname(os.path.dirname(HERE)))  # the repo, for steps that read guides.py (learnindex, X15)
SNAPSHOT = False
ORDER = ["newpairs", "dirs", "pairpage", "patch_pages", "faq_goals", "peplist", "presets", "peppage", "customcmp",
         "legalpage", "letterspage", "sellerpage", "sellersplit", "clinicpages", "learncopy", "learnbody", "learnpage",
         "learnurls", "learnindex", "planfilter", "legaldocs", "aboutpages", "goalstep", "navfoot", "newtab",
         "megaicons", "iconswap", "redirects"]  # then release_fixes, the banner, then linkfix
# Release R1c (owner, 5 Dec 2026): every page as the approved localhost, seller pages included (sellerpage.py runs).
BANNER = [re.compile(r'<div class="pv-banner"[^>]*>.*?</div>', re.S),
          re.compile(r'<div style="background:#0f1d2b;color:#ffe066;[^"]*"><span class="pvb-l">.*?</div>', re.S)]


def die(msg):
    raise SystemExit("preview layer: " + msg)


def args():
    a = sys.argv[1:]
    if not a:
        die("usage: run.py dist/ [--site-json data/site.json] [--log file]")
    dist, sj, log = os.path.abspath(a[0]), "data/site.json", None
    if "--site-json" in a:
        sj = a[a.index("--site-json") + 1]
    if "--from-snapshot" in a:  # proof only: the pack's base snapshot, whose home already carries _patch.py
        global SNAPSHOT
        SNAPSHOT = True
    if "--log" in a:
        log = a[a.index("--log") + 1]
    if not os.path.isfile(os.path.join(dist, "index.html")):
        die(f"{dist} has no index.html; run build.py first")
    return dist, os.path.abspath(sj), log


def scratch():
    """A copy of this folder to run from, with the pack's paths from the assistant's machine pointed at it."""
    w = tempfile.mkdtemp(prefix="preview_layer_")
    shutil.copytree(HERE, w, dirs_exist_ok=True, ignore=shutil.ignore_patterns("tests", "__pycache__"))
    fixes = {"clinicpages.py": [("'/tmp/_cl_data.json'", repr(os.path.join(w, "_cl_data.json"))),
                                ("'/tmp/_cl_out.json'", repr(os.path.join(w, "_cl_out.json")))]}  # also the two inside the node -e script
    for f, pairs in fixes.items():
        p = os.path.join(w, f)
        s = open(p, encoding="utf-8").read()
        for old, new in pairs:
            if old not in s:
                die(f"{f}: path to fix not found: {old}")
            s = s.replace(old, new)
        open(p, "w", encoding="utf-8").write(s)
    left = [f for f in glob.glob(os.path.join(w, "*.py")) if re.search(r"/mnt/user-data|/home/claude", open(f).read())
            and os.path.basename(f) not in ("run.py", "data_snapshots.py")]  # both name the old path only to replace it
    if left:
        die("paths from the assistant's machine left in " + ", ".join(map(os.path.basename, left)))
    return w


def preview_js(w):
    """js-src/build.sh, first block: the sources joined in place of sections 2 and 3."""
    s2 = open(os.path.join(w, "js-src", "preview.js.bak"), encoding="utf-8").read()
    a, b = "  /* ---------- 2. Quiz", "  /* ---------- 4. Footer"
    if a not in s2 or b not in s2:
        die("preview.js.bak lost its section marks")
    A, B = s2.index(a), s2.index(b)
    part = lambda n: open(os.path.join(w, "js-src", n), encoding="utf-8").read()
    out = s2[:A] + part("new_quiz.js") + part("new_table.js") + part("new_sellers.js") + s2[B:] + part("new_goalstep.js")
    # owner Q1 A (R2, 5 Dec 2026): the preview leftover "Preview only: on the live site this view lives at ..." goes, as the
    # banner did; and the page shows what the script rebuilds only once it has run (loadfix below)
    for cut in ("+\n      '<p class=\"pt-url\">Preview only: on the live site this view lives at <code></code></p></div></div></div>';",
                '\n    $(".pt-url code").textContent = "peptidechooser.com" + livePath();'):
        if out.count(cut) != 1:
            die("preview.js: the pt-url line to remove not found once: " + cut[:60])
        out = out.replace(cut, "+ '</div></div></div>';" if cut.startswith("+") else "")
    if "pt-url" in out:
        die("preview.js: pt-url left")
    out += '\n/* release R2: what the script rebuilt is ready; the waiting rule (loadfix) lets go */\nrequestAnimationFrame(function () { document.documentElement.classList.remove("pv-wait"); });\n'
    open(os.path.join(w, "preview.js"), "w", encoding="utf-8").write(out)
    subprocess.run(["node", "--check", os.path.join(w, "preview.js")], check=True)
    status_icons(w, out)


def status_icons(w, js):
    """X5 (6 Dec 2026, owner rule D-6: one icon, one meaning): every status the table and the seller list can show
    (TYPES, TIERS) has a BMAP row, its icon key a GI row, its file in gen/, and no file serves two statuses."""
    def obj(name):
        m = re.search(r"var " + name + r" = (\{.*?\}|\[.*?\]);\n", js, re.S)
        if not m:
            die("preview.js: " + name + " not found")
        return m.group(1)
    types = re.findall(r'\["[a-z-]+", "([^"]+)", "chip-', obj("TYPES"))
    tiers = re.findall(r'\["([^"]+)", "pt-v-', obj("TIERS"))
    bmap = dict(re.findall(r'"([^"]+)": \["[^"]*", "([a-z]+)", "b-', obj("BMAP")))
    gi = dict(re.findall(r'([a-z]+): "([a-z-]+)"', obj("GI")))
    if len(types) < 7 or len(tiers) < 4:
        die("preview.js: TYPES or TIERS not read")
    seen = {}
    for label in types + tiers:
        k = bmap.get(label)
        if not k or k not in gi:
            die("table status without an icon row: " + label)
        f = gi[k]
        if not os.path.isfile(os.path.join(w, "gen", "icon-" + f + ".webp")):
            die("table status icon file missing: icon-" + f + ".webp (" + label + ")")
        if f in seen and seen[f] != label:
            die("one icon, two meanings: icon-" + f + ".webp is " + seen[f] + " and " + label)
        seen[f] = label


def copy_assets(w, dist):
    a = os.path.join(dist, "assets")
    for f in ("preview.css", "preview.js", "pv-sources.css", "pv-table.json"):
        shutil.copy2(os.path.join(w, f), a)
    for src, dst, pat in (("art3d", "art3d", "*.webp"), ("art3d_new", "art3d", "*.webp"), ("photos", "photos", "*.jpg"),
                          ("gen", "gen", "*.webp")):
        os.makedirs(os.path.join(a, dst), exist_ok=True)
        files = glob.glob(os.path.join(w, src, pat))
        if not files:
            die(f"no {pat} in {src}/")
        for f in files:
            shutil.copy2(f, os.path.join(a, dst))
    for f in ("apple-touch-icon.png", "icon-512.png"):
        shutil.copy2(os.path.join(w, "gen", f), a)


KEEP = {}      # page -> its last content while it was a built page (not a redirect stub)
RESTORED = []  # (step, page) a step turned into a redirect and run.py put back


def is_stub(s):
    return "<title>Moved</title>" in s[:400] or 'http-equiv="refresh"' in s[:800]


def keep_pages(dist, step=None):
    """after each step: a page that was built and is now a redirect stub is put back (owner answers Q3 A and Q4 A,
    4 Dec 2026: the release turns no live page into a redirect); every other built page's content is remembered"""
    for p in glob.glob(os.path.join(dist, "**", "*.html"), recursive=True):
        rel = os.path.relpath(p, dist)
        if rel.split(os.sep)[0] == "out":
            continue
        s = open(p, encoding="utf-8").read()
        if is_stub(s):
            if step and rel in KEEP:
                open(p, "w", encoding="utf-8").write(KEEP[rel])
                RESTORED.append((step, rel))
        else:
            KEEP[rel] = s


def strict(w, name, argv, logs, dist=None):
    log = os.path.join(w, f"_strict_{name}.json")
    r = subprocess.run([sys.executable, os.path.join(w, "strict.py"), os.path.join(w, name + ".py"), log, *argv], cwd=w)
    if r.returncode:
        die(f"{name} failed (exit {r.returncode})")
    logs[name] = json.load(open(log))
    # R1c: the approved copy's redirect pages are the release's too (no page is put back; keep_pages only remembers)


def unbanner(dist):
    n = 0
    for p in glob.glob(os.path.join(dist, "**", "*.html"), recursive=True):
        s = open(p, encoding="utf-8").read()
        t = s
        for rx in BANNER:
            t = rx.sub("", t)
        if t != s:
            open(p, "w", encoding="utf-8").write(t)
            n += 1
        if "PREVIEW" in re.sub(r"<script.*?</script>", "", t, flags=re.S) and re.search(r"PREVIEW[^<]{0,40}not the live site", t):
            die(f"PREVIEW banner left in {os.path.relpath(p, dist)}")
    return n


# Release R2 (owner Q1 A, 5 Dec 2026): the page must not jump while preview.js rebuilds the chooser and the goal table, and the
# home hero picture loads first. Nothing changes once the script has run: the waiting rule needs html.pv-wait, which the
# script removes at its end (and which lets go by itself after 5 s if the script never runs); the hidden parts load their pictures once shown.
WAIT = '<script>document.documentElement.classList.add("pv-wait")</script>'
WAIT_CSS = ('\n/* release R2 (loadfix): nothing jumps while preview.js rebuilds the page; only with html.pv-wait, which the script removes */\n'
            '@keyframes pv-go{to{visibility:visible}}'
            'html.pv-wait main *,html.pv-wait footer,html.pv-wait footer *{visibility:hidden;animation:pv-go 0s 5s forwards;background-image:none!important}'
            'html.pv-wait main h1,html.pv-wait main h1 *,html.pv-wait main .hero-clinic{visibility:visible;animation:none}'
            '.pt-table:has(>.pv-load:only-child){min-height:150vh}\n')  # the goal table keeps its room while its rows load
HERO = '<link rel="preload" as="image" href="/assets/gen/hero.webp?v=g6" fetchpriority="high">'
BOOT = ('<script>addEventListener("load",()=>setTimeout(()=>document.body.append(Object.assign(document.createElement("script"),'
        '{src:"/assets/preview.js"}))))</script>')
PV_TAG = re.compile(r'<script src="/assets/preview\.js[^"]*" defer></script>')
GSAP = '<script defer src="https://cdnjs.cloudflare.com/ajax/libs/gsap/'


def loadfix(dist):
    n = {"wait": 0, "hero": 0, "order": 0}
    css = open(os.path.join(dist, "assets", "preview.css"), encoding="utf-8").read()
    if "/assets/gen/hero.webp?v=g6" not in css:
        die("loadfix: the hero picture address changed in preview.css")
    open(os.path.join(dist, "assets", "preview.css"), "w", encoding="utf-8").write(css + WAIT_CSS)
    for p in glob.glob(os.path.join(dist, "**", "*.html"), recursive=True):
        s = open(p, encoding="utf-8").read()
        t = s
        tag = PV_TAG.search(t)
        if tag and GSAP in t and t.index(GSAP) < tag.start():
            # preview.js does not use gsap: it runs before the two CDN files instead of waiting for them (defer keeps order)
            t = t[:tag.start()] + t[tag.end():]
            i = t.index(GSAP)
            t = t[:i] + tag.group(0) + t[i:]
            n["order"] += 1
        if tag and ('id="where"' in t or 'id="goals"' in t):
            t = t.replace("</head>", WAIT + "</head>", 1)
            n["wait"] += 1
            # the goal page's first H1 (built, then hidden by the script under its own .pt-h1 copy) takes the same size, so
            # the first paint already shows the page's largest text (it is hidden once the script has run)
            t = t.replace('<section class="section home-sec" id="where"><div class="wrap"><h1>',
                          '<section class="section home-sec" id="where"><div class="wrap"><h1 class="pt-h1">', 1)
        if 'class="hero hero-clinic"' in t:
            t = t.replace("</head>", HERO + "</head>", 1)
            # home: preview.js starts once the page has loaded, so the hero picture is not kept waiting behind it
            m = PV_TAG.search(t)
            if not m:
                die("loadfix: home has no preview.js tag")
            t = t[:m.start()] + BOOT + t[m.end():]
            # Q3 A (owner, 5 Dec 2026): the sellers' check list (window.PV_CHECKS, grows with the data) moves into its own file, so
            # home stays under 64 KB; defer runs it before "load", so it is there before preview.js starts. Nothing on the page changes.
            ck = re.search(r'<script>window\.PV_CHECKS=.*?;</script>\n?', t)
            if not ck:
                die("loadfix: home has no PV_CHECKS script")
            body = ck.group(0)[len("<script>"):].rstrip("\n")[:-len("</script>")]
            open(os.path.join(dist, "assets", "pv-checks.js"), "w", encoding="utf-8").write(body + "\n")
            v = hashlib.sha1(body.encode()).hexdigest()[:8]
            t = t[:ck.start()] + f'<script src="/assets/pv-checks.js?v={v}" defer></script>\n' + t[ck.end():]
            n["hero"] += 1
        if t != s:
            open(p, "w", encoding="utf-8").write(t)
    if not (n["wait"] and n["hero"] and n["order"]):
        die(f"loadfix found nothing to do somewhere: {n}")
    return n


# Task X1 (owner "napravi", 5 Dec 2026): Google stops following our own filter links and stops indexing data files.
# 1. Every link to /compare/?a=, /compare/?b= or /fda-warning-letters/?sub= gets rel="nofollow" (any rel it has kept); the
#    look and the links stay as they are, and robots.txt blocks none of it (Google still sees their canonical).
# 2. _headers: X-Robots-Tag: noindex on every .json file the site serves (Google may still fetch them to render pages).
FILTER_A = re.compile(r'<a\b([^>]*?\bhref="/(?:compare/\?[ab]=|fda-warning-letters/\?sub=)[^"]*"[^>]*)>')


def _nofollow(m):
    attrs = m.group(1)
    r = re.search(r'\brel="([^"]*)"', attrs)
    if r:
        if "nofollow" in r.group(1).split():
            return m.group(0)
        attrs = attrs[:r.start()] + 'rel="' + (r.group(1) + " nofollow").strip() + '"' + attrs[r.end():]
    else:
        attrs += ' rel="nofollow"'
    return "<a" + attrs + ">"


def crawlfix(dist):
    n = {}
    for p in glob.glob(os.path.join(dist, "**", "*.html"), recursive=True):
        s = open(p, encoding="utf-8").read()
        t, k = FILTER_A.subn(_nofollow, s)
        if t != s:
            open(p, "w", encoding="utf-8").write(t)
            kind = os.path.relpath(p, dist).split(os.sep)[0]
            n[kind] = n.get(kind, 0) + len(FILTER_A.findall(s))
    js = sorted("/" + os.path.relpath(f, dist).replace(os.sep, "/") for f in glob.glob(os.path.join(dist, "**", "*.json"), recursive=True))
    win = os.path.join(dist, "windows")
    whole = os.path.isdir(win) and all(f.endswith(".json") for f in os.listdir(win))
    rules = (["/windows/*"] if whole else []) + [f for f in js if not (whole and f.startswith("/windows/"))]
    h = os.path.join(dist, "_headers")
    old = open(h, encoding="utf-8").read() if os.path.isfile(h) else ""
    if "X-Robots-Tag" not in old:
        die("crawlfix: _headers lost its pages.dev rule")
    open(h, "w", encoding="utf-8").write(old.rstrip("\n") + "\n# data files the pages read: fetched by Google, never indexed (task X1)\n"
                                        + "".join(f"{r}\n  X-Robots-Tag: noindex\n" for r in rules))
    if not js:
        die("crawlfix: no .json file found")
    return n, len(rules)


GSAP_TAGS = re.compile(r'<script defer src="https://cdnjs\.cloudflare\.com/ajax/libs/gsap/[^"]+"></script>\n?')
MOTION_TAG = re.compile(r'/assets/motion\.js(\?v=[0-9a-f]+)?')


def motionfix(dist):
    """X9 (owner Q19 C, 7 Dec 2026): the scroll reveal runs on the layer's own motion.js, so GSAP (two cdnjs files, about
    115 KB) loads only where home.js still uses it (Home). Every page then points at the new motion.js by its content hash."""
    src = open(os.path.join(HERE, "motion.js"), encoding="utf-8").read()
    open(os.path.join(dist, "assets", "motion.js"), "w", encoding="utf-8").write(src)
    v = hashlib.sha1(src.encode()).hexdigest()[:8]
    n = {"gsap_dropped": 0, "gsap_kept": 0}
    for p in glob.glob(os.path.join(dist, "**", "*.html"), recursive=True):
        s = open(p, encoding="utf-8").read()
        t = MOTION_TAG.sub("/assets/motion.js?v=" + v, s)
        if GSAP_TAGS.search(t):
            if "/assets/home.js" in t:
                n["gsap_kept"] += 1
            else:
                t = GSAP_TAGS.sub("", t)
                n["gsap_dropped"] += 1
        if t != s:
            open(p, "w", encoding="utf-8").write(t)
    return n


CSS_LINK = re.compile(r'<link rel="stylesheet" href="/assets/([a-z-]+)\.css(\?v=[0-9a-z]+)?">\n?')
CSS_SETS = {("tokens", "bundle", "site", "preview"): "pc", ("tokens", "bundle", "site", "pv-sources", "preview"): "pc-src"}


def onecss(dist):
    """X9 (owner Q19 C, 7 Dec 2026): a page that loads the four or five site stylesheets gets one file instead, the same
    files joined in the same order (pc.css, or pc-src.css with pv-sources.css), at the place of the first link. Run last,
    after every step that writes CSS. Any other set of stylesheets is left as it is."""
    files = {}
    for names, out in CSS_SETS.items():
        body = "".join(open(os.path.join(dist, "assets", f + ".css"), encoding="utf-8").read().rstrip("\n") + "\n" for f in names)
        open(os.path.join(dist, "assets", out + ".css"), "w", encoding="utf-8").write(body)
        files[names] = '<link rel="stylesheet" href="/assets/%s.css?v=%s">\n' % (out, hashlib.sha1(body.encode()).hexdigest()[:8])
    n = {"pc": 0, "pc-src": 0, "left": 0}
    for p in glob.glob(os.path.join(dist, "**", "*.html"), recursive=True):
        s = open(p, encoding="utf-8").read()
        if "</head>" not in s:
            continue
        head = s[:s.index("</head>")]
        links = list(CSS_LINK.finditer(head))
        names = tuple(m.group(1) for m in links)
        if names not in files:
            n["left"] += 1
            continue
        h = head[:links[0].start()] + files[names] + "".join(head[a.end():b.start()] for a, b in zip(links, links[1:])) + head[links[-1].end():]
        open(p, "w", encoding="utf-8").write(h + s[len(head):])
        n[CSS_SETS[names]] += 1
    return n


def check_misses(logs):
    opt = {}
    p = os.path.join(HERE, "optional.txt")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            if line.strip() and not line.startswith("#"):
                key, _, why = line.partition(" ")
                opt[key] = why.strip()
    fail, perpage = [], []
    for name, sites in logs.items():
        for site, c in sites.items():
            key = f"{name}:{site}"
            if c["hit"] == 0 and c["miss"] and key not in opt:
                fail.append(f"{key} never found: {c['what']!r}")
            elif c["hit"] and c["miss"]:
                perpage.append(f"{key} hit {c['hit']}, missed {c['miss']}: {c['what'][:60]!r}")
    return fail, perpage


def main():
    dist, sj, logf = args()
    w = scratch()
    # data first (w2, block D1, PR #252): pv-table.json, brand_prices.json and the layer's own data files from this build's
    # data/site.json, never the pack's frozen copies (they are only the base for the goal labels and their order)
    snap_out = os.path.join(w, "_snapshots")
    r = subprocess.run([sys.executable, os.path.join(HERE, "data_snapshots.py"), w, snap_out, "--dist", dist,
                        "--base-table", os.path.join(HERE, "pv-table.json"), "--python", sys.executable], cwd=os.path.dirname(os.path.dirname(HERE)))
    if r.returncode:
        die("data_snapshots.py failed (exit %d)" % r.returncode)
    for f in os.listdir(snap_out):
        shutil.copy2(os.path.join(snap_out, f), os.path.join(w, f))
    preview_js(w)
    copy_assets(w, dist)
    logs = {}
    home = open(os.path.join(dist, "index.html"), encoding="utf-8").read()
    if not SNAPSHOT:
        if "window.PV_STATS" in home:
            die("index.html already carries the layer; run build.py again first")
        strict(w, "_patch", [os.path.join(dist, "index.html"), sj], logs)
    for name in ORDER:
        argv = [dist, os.path.join(w, "patch.py")] if name == "patch_pages" else [dist]
        strict(w, name, argv, logs, dist)
    # release fixes (owner answers to R1 Q1, 4 Dec 2026): rule 8, title and description lengths, sitemap, tool canonicals
    repo = os.path.dirname(os.path.dirname(HERE))
    changes = os.path.join(os.path.dirname(os.path.abspath(logf)) if logf else w, "release-fixes.json")
    strict(w, "release_fixes", [dist, repo, changes], logs)
    nb = unbanner(dist)
    lf = loadfix(dist)
    cf = crawlfix(dist)
    strict(w, "linkfix", [dist], logs, dist)
    small = glob.glob(os.path.join(dist, "assets", "art3d", "*-320.webp")) + glob.glob(os.path.join(dist, "assets", "art3d", "*-160.webp"))
    for f in small:
        os.remove(f)
    mf = motionfix(dist)
    oc = onecss(dist)
    # last: sitemap dates from each deployed page's own content (<main>), against the live dates (w2, block D3, 6 Dec 2026)
    r = subprocess.run([sys.executable, os.path.join(repo, "tools", "lastmod_stable.py"), dist], cwd=repo)
    if r.returncode:
        die("lastmod_stable.py failed (exit %d)" % r.returncode)
    fail, perpage = check_misses(logs)
    report = [f"preview layer: {len(ORDER) + 2} steps, banner removed from {nb} pages, {len(small)} small art3d copies deleted",
              f"pages a step turned into a redirect, put back: {len(RESTORED)}"] + [f"  {s}: {p}" for s, p in RESTORED] + [
              f"per-page replaces (hit on some pages, missed on others): {len(perpage)}"] + ["  " + x for x in perpage]
    if logf:
        open(logf, "w", encoding="utf-8").write("\n".join(report + ["never found: %d" % len(fail)] + ["  " + x for x in fail]) + "\n")
    print(report[0]); print("loadfix:", lf); print("crawlfix (nofollow links per page type, header rules):", cf)
    print("motionfix:", mf); print("onecss:", oc)
    shutil.rmtree(w, ignore_errors=True)
    if fail:
        die("%d replaces never found their target:\n  " % len(fail) + "\n  ".join(fail))


if __name__ == "__main__":
    main()
