"""Every internal link and file of a built people site must exist. Usage: python3 tools/check_links.py out"""
import pathlib, re, sys

root = pathlib.Path(sys.argv[1])
bad = total = 0
for site in sorted(p for p in root.iterdir() if p.is_dir()):
    for f in site.rglob("*.html"):
        for u in re.findall(r'(?:href|src)="(/[^"#?]*)', f.read_text()):
            total += 1
            t = site / u.lstrip("/")
            if not (t.is_file() or (t / "index.html").is_file()):
                bad += 1
                print(f"{site.name}: {f.relative_to(site)} -> {u}")
    for need in ("index.html", "sitemap.xml", "robots.txt", "_headers", "disclosure/index.html", "privacy/index.html"):
        if not (site / need).is_file():
            bad += 1
            print(f"{site.name}: {need} is missing")
print(f"{total} internal links checked, {bad} broken")
sys.exit(1 if bad else 0)
