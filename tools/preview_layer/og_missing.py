"""The share images the layer's pages name and dist/ does not hold (release R1b, 4 Dec 2026).

python3 tools/preview_layer/og_missing.py dist > list.json   then   python3 tools/og.py --pages list.json --out dist/assets/og

The deploy draws missing share images after the last build.py, before the layer; the pages the layer makes or renames
come after that, so this lists them for a second og.py run. Each item is the page's path and title as og.py reads them;
when og.py's own name for the path differs from the file the page names, the item's path is that file's name, so og.py
writes the file the page asks for."""
import glob, html, json, os, re, sys

R = sys.argv[1]
SITE = "https://peptidechooser.com"
out = []
for f in sorted(glob.glob(os.path.join(R, "**", "*.html"), recursive=True)):
    s = open(f, encoding="utf-8").read()
    m = re.search(r'<meta property="og:image" content="' + re.escape(SITE) + r'/assets/og/([^"/]+)\.png"', s)
    if not m or os.path.isfile(os.path.join(R, "assets", "og", m.group(1) + ".png")):
        continue
    rel = os.path.relpath(f, R).replace(os.sep, "/")
    path = "/" if rel == "index.html" else "/" + rel[: -len("index.html")] if rel.endswith("index.html") else "/" + rel
    own = "home" if path == "/" else path.strip("/").replace("/", "-")
    t = re.search(r"<title>(.*?)</title>", s, re.S)
    item = {"path": path if own == m.group(1) else "/" + m.group(1) + "/", "title": html.unescape(t.group(1)) if t else m.group(1)}
    if item not in out:
        out.append(item)
json.dump(out, sys.stdout)
