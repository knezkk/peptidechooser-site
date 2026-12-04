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
import glob, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SNAPSHOT = False
ORDER = ["newpairs", "dirs", "pairpage", "patch_pages", "faq_goals", "peplist", "presets", "peppage", "customcmp",
         "legalpage", "letterspage", "sellersplit", "clinicpages", "learncopy", "learnbody", "learnpage",
         "learnurls", "learnindex", "planfilter", "legaldocs", "aboutpages", "goalstep", "navfoot", "newtab",
         "megaicons", "iconswap", "redirects"]  # then release_fixes, the banner, then linkfix
# sellerpage.py is not run (owner answer Q3 A, 4 Dec 2026: the release undoes nothing live on main): it rewrites every
# seller page over main's seller head D, wave 1 rating block, Background check card and paid-link rules.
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
    open(os.path.join(w, "preview.js"), "w", encoding="utf-8").write(out)
    subprocess.run(["node", "--check", os.path.join(w, "preview.js")], check=True)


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
    # release R1b (owner's decisions on w4's open items, 4 Dec 2026): release.css after preview.css, and the footer
    # mark's right circle in clinic blue (no yellow in the interface)
    with open(os.path.join(a, "preview.css"), "a", encoding="utf-8") as f:
        f.write("\n" + open(os.path.join(w, "release.css"), encoding="utf-8").read())
    logo = os.path.join(a, "logo-dark.svg")
    t = open(logo, encoding="utf-8").read()
    if 'fill="#ffe066"' not in t:
        die("logo-dark.svg: the yellow circle to recolour is not there")
    open(logo, "w", encoding="utf-8").write(t.replace('fill="#ffe066"', 'fill="#0b5cad"'))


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
    if dist:
        keep_pages(dist, name)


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
    # the /out/ folder (paid-link redirects) is not the layer's: kept byte for byte (PACK-README, Known traps)
    out_dir = os.path.join(dist, "out")
    out_before = {os.path.relpath(p, out_dir): open(p, "rb").read()
                  for p in glob.glob(os.path.join(out_dir, "**", "*"), recursive=True) if os.path.isfile(p)}
    keep_pages(dist)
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
    strict(w, "linkfix", [dist], logs, dist)
    touched = 0
    for p in glob.glob(os.path.join(out_dir, "**", "*"), recursive=True):
        if os.path.isfile(p) and os.path.relpath(p, out_dir) not in out_before:
            os.remove(p); touched += 1
    for rel, b in out_before.items():
        f = os.path.join(out_dir, rel)
        if not os.path.isfile(f) or open(f, "rb").read() != b:
            os.makedirs(os.path.dirname(f), exist_ok=True)
            open(f, "wb").write(b); touched += 1
    small = glob.glob(os.path.join(dist, "assets", "art3d", "*-320.webp")) + glob.glob(os.path.join(dist, "assets", "art3d", "*-160.webp"))
    for f in small:
        os.remove(f)
    fail, perpage = check_misses(logs)
    report = [f"preview layer: {len(ORDER) + 2} steps, banner removed from {nb} pages, {len(small)} small art3d copies deleted",
              f"/out/ files put back as they were: {touched}",
              f"pages a step turned into a redirect, put back: {len(RESTORED)}"] + [f"  {s}: {p}" for s, p in RESTORED] + [
              f"per-page replaces (hit on some pages, missed on others): {len(perpage)}"] + ["  " + x for x in perpage]
    if logf:
        open(logf, "w", encoding="utf-8").write("\n".join(report + ["never found: %d" % len(fail)] + ["  " + x for x in fail]) + "\n")
    print(report[0])
    shutil.rmtree(w, ignore_errors=True)
    if fail:
        die("%d replaces never found their target:\n  " % len(fail) + "\n  ".join(fail))


if __name__ == "__main__":
    main()
