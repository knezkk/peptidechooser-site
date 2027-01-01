"""The layer's base build (release R1c, owner, 5 Dec 2026: "data may change, but we must not touch anything of the
design that is on localhost").

python3 tools/preview_layer/base.py dist

The approved localhost is the layer over build.py of preview/nov20 (commit BASE). Main's build.py has changed words and
parts since (wave 1 titles, seller head D, ...), so this step builds that commit's code with this build's data and puts
it under the layer:
1. a git worktree of BASE (the deploy checks out the full history), with this build's data/site.json and data/paid.json;
2. its build.py, with the same LIVE_* inputs, gives the base pages;
3. dist/ (main's build) gives only what the base does not build: main's pages since, and the archive pages of shops gone
   from the data, put into the base as main builds them (the layer then gives them its frame);
4. a shop gone from the data keeps its row on /sellers/ and its column on /compare/, but not its old price;
5. _redirects: the base's rules, then main's rules for sources the base has no rule for.
dist/ is then the composed base, ready for run.py.
"""
import os, re, shutil, subprocess, sys, tempfile

BASE = "2c97c9c"  # preview/nov20, the build under the owner's approved localhost (homepage-preview-2026-11-25)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))


def die(m):
    raise SystemExit("preview layer base: " + m)


def approved_files():
    out = set()
    for line in open(os.path.join(HERE, "target-manifest.sha256"), encoding="utf-8"):
        p = line.split(None, 1)
        if len(p) == 2:
            out.add(p[1].strip().lstrip("./"))
    if not out:
        die("target-manifest.sha256 lists no files")
    return out


def logos(wt):
    """Rule D-18 (owner, 6 Dec 2026, block X6): the base draws a real logo for every seller with a paid link and the monogram
    for every seller without one. The base's own build.py (BASE) shows a logo for any entry in data/seller_logos.json, so it
    gets main's logo files and only the entries of sellers with a paid link today (an entry is keyed by the slug the logo
    was saved under; a moved seller is found by its new slug)."""
    import json
    sj = json.load(open(os.path.join(ROOT, "data", "site.json"), encoding="utf-8"))
    pj = os.path.join(ROOT, "data", "paid.json")
    paid = {p["seller_slug"] for p in sj.get("seller_profiles") or [] if p.get("paid_url")}
    if os.path.isfile(pj):
        paid |= {r["seller_slug"] for r in json.load(open(pj, encoding="utf-8")).get("redirects") or []}
    moves = {r["old_slug"]: r["new_slug"] for r in sj.get("seller_redirects") or [] if r.get("old_slug") and r.get("new_slug")}
    entries = json.load(open(os.path.join(ROOT, "data", "seller_logos.json"), encoding="utf-8"))
    keep = {k: v for k, v in entries.items() if k.startswith("_") or moves.get(k, k) in paid}
    json.dump(keep, open(os.path.join(wt, "data", "seller_logos.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    src, dst = os.path.join(ROOT, "assets", "logos"), os.path.join(wt, "assets", "logos")
    os.makedirs(dst, exist_ok=True)
    for f in os.listdir(src):
        shutil.copy2(os.path.join(src, f), os.path.join(dst, f))
    print(f"preview layer base: logos for {sum(1 for k in keep if not k.startswith('_'))} sellers with a paid link "
          f"(left out, no paid link: {', '.join(sorted(k for k in entries if not k.startswith('_') and k not in keep)) or 'none'})")


def design(wt):
    """Option B (task X9, owner, 6 Dec 2026): the base builds with main's design book files (design/tokens.json and
    design/bundle.css), so a part that moves out of the layer into the book reaches the pages. Their compiled values were
    the same as the base's when this started (7 Dec 2026); each round adds what it moves."""
    for f in ("tokens.json", "bundle.css"):
        shutil.copy2(os.path.join(ROOT, "design", f), os.path.join(wt, "design", f))


def kept_titles(wt):
    """The base's build.py reads its own data/rule8.json. A page added to main's list since (marked "kept") keeps its live
    title in the base too; the base's own entries stay as they are."""
    import json
    from pathlib import Path
    kept = json.loads((Path(ROOT) / "data" / "rule8.json").read_text(encoding="utf-8"))["pages"]
    f = Path(wt) / "data" / "rule8.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    d["pages"].update({k: v for k, v in kept.items() if v.get("kept") and k not in d["pages"]})
    f.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")


def old_prices_off(base, gone):
    """A shop gone from the data (locked, closed) keeps its page, its row on /sellers/ and its column on /compare/, but its last
    price is not a price of today: the row says "unknown" and the column "Unknown", the words both already use for a shop
    without a price, and the row leaves the price sort and the "Prices this month" filter."""
    import json
    done = []
    f = os.path.join(base, "sellers", "index.html")
    html = open(f, encoding="utf-8").read()

    def row(m):
        tr = m.group(0)
        slug = re.search(r'href="/sellers/([^/"]+)/"', tr)
        if not slug or slug.group(1) not in gone:
            return tr
        tr, n = re.subn(r'(<td class="num sl-from"[^>]*>).*?(</td>)', r"\1unknown\2", tr, count=1, flags=re.S)
        head, rest = tr.split(">", 1)
        head, k = re.subn(r'data-m="[^"]*"', 'data-m=""', head)
        if not n or not k:
            die(f"/sellers/: the row of {slug.group(1)} has no price cell to clear")
        head = re.sub(r'data-c="([^"]*)"', lambda c: 'data-c="' + " ".join(w for w in c.group(1).split() if w != "fresh") + '"', head)
        done.append(slug.group(1))
        return head + ">" + rest

    open(f, "w", encoding="utf-8").write(re.sub(r"<tr\b.*?</tr>", row, html, flags=re.S))
    f = os.path.join(base, "compare", "data.json")
    if os.path.isfile(f):
        d = json.load(open(f, encoding="utf-8"))
        for slug in gone:
            for c in (d.get("s." + slug) or {}).get("c") or []:
                if c[0] == "Per mg":
                    c[1] = "Unknown"
        open(f, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False))
    return sorted(done)


def main():
    dist = os.path.abspath(sys.argv[1])
    if not os.path.isfile(os.path.join(dist, "index.html")):
        die("run build.py first")
    tmp = tempfile.mkdtemp(prefix="pl_base_")
    wt = os.path.join(tmp, "base")
    r = subprocess.run(["git", "worktree", "add", "--detach", wt, BASE], cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        die("cannot check out " + BASE + ": " + r.stderr.strip())
    try:
        for f in ("site.json", "paid.json"):
            src = os.path.join(ROOT, "data", f)
            if os.path.isfile(src):
                shutil.copy2(src, os.path.join(wt, "data", f))
        logos(wt)
        design(wt)
        kept_titles(wt)
        r = subprocess.run([sys.executable, "build.py"], cwd=wt, capture_output=True, text=True)
        if r.returncode:
            die("the base build failed:\n" + (r.stdout + r.stderr)[-2000:])
        base = os.path.join(wt, "dist")
        approved = approved_files()
        added = []
        for d, _, fs in os.walk(dist):
            for f in fs:
                rel = os.path.relpath(os.path.join(d, f), dist).replace(os.sep, "/")
                if os.path.exists(os.path.join(base, rel)):
                    continue
                # main's file the base does not build: a page the approved copy does not have (main's pages since), or one
                # the base cannot build any more (a shop gone from the data keeps main's archive page), kept as main builds it
                if True:
                    os.makedirs(os.path.dirname(os.path.join(base, rel)), exist_ok=True)
                    shutil.copy2(os.path.join(d, f), os.path.join(base, rel))
                    if rel.endswith("index.html"):
                        added.append("/" + rel[: -len("index.html")] + ("" if rel not in approved else "  (approved copy has it; the base no longer builds it)"))
        # a shop gone from the data keeps main's archive page (the live one), also where the base builds its own older archive
        # page from the live archive (the deploy's live inputs make it do so; R2, 5 Dec 2026)
        import json
        sj = json.load(open(os.path.join(ROOT, "data", "site.json"), encoding="utf-8"))
        known = {s.get("seller_slug") for s in sj.get("sellers") or []} | {p.get("seller_slug") for p in sj.get("seller_profiles") or []}
        sd = os.path.join(dist, "sellers")
        for slug in (sorted(os.listdir(sd)) if os.path.isdir(sd) else []):
            page = os.path.join(sd, slug, "index.html")
            if slug not in known and os.path.isfile(page) and "No longer in our data" in open(page, encoding="utf-8").read() and os.path.isfile(os.path.join(base, "sellers", slug, "index.html")):
                shutil.copy2(page, os.path.join(base, "sellers", slug, "index.html"))
                added.append(f"/sellers/{slug}/  (gone from the data: main's archive page over the base's)")
        gone = {x for x in (os.listdir(sd) if os.path.isdir(sd) else []) if x not in known and os.path.isfile(os.path.join(sd, x, "index.html"))
                and "No longer in our data" in open(os.path.join(sd, x, "index.html"), encoding="utf-8").read()}
        cleared = old_prices_off(base, gone)
        print(f"preview layer base: old prices off /sellers/ for {len(cleared)} of {len(gone)} shops gone from the data: {', '.join(cleared) or 'none'}")
        # redirects: the base's, then main's for sources the base has no rule for
        rb, rm = os.path.join(base, "_redirects"), os.path.join(dist, "_redirects")
        lines = open(rb, encoding="utf-8").read().rstrip("\n").split("\n") if os.path.isfile(rb) else []
        have = {l.split()[0] for l in lines if l.strip() and not l.startswith("#")}
        more = [l for l in (open(rm, encoding="utf-8").read().split("\n") if os.path.isfile(rm) else [])
                if l.strip() and not l.startswith("#") and l.split()[0] not in have]
        open(rb, "w", encoding="utf-8").write("\n".join(lines + more) + "\n")
        shutil.rmtree(dist)
        shutil.copytree(base, dist)
        open(os.path.join(tmp, "added.txt"), "w").write("\n".join(sorted(added)))
        print(f"preview layer base: {BASE} built with this data; main's pages the approved copy does not have: {len(added)}")
        for p in sorted(added):
            print("  ", p)
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", wt], cwd=ROOT, capture_output=True)
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
