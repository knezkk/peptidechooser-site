"""Sitemap dates that move only when a page's own content changes (queue block D3, owner 6 Dec 2026).

    python3 tools/lastmod_stable.py dist [--live live-lastmod.json] [--today YYYY-MM-DD]

The last step on the deployed pages (after the preview layer, tools/preview_layer/run.py). Google: do not change a page's
date unless its content changed substantially (developers.google.com/search/docs/fundamentals/gen-ai-attribution-
factuality, 24 Nov 2026). Before this step every deploy moved about 310 of 345 dates, because the fingerprint covered the
whole page: one price in the mega menu or a count in the footer changed every page.

For every URL in dist/sitemap-*.xml:
- the fingerprint is the page's own content: the words inside <main>, without scripts, styles and dates (a "Checked
  Dec 6, 2026" stamp alone is not a change). Header, mega menu, footer and cookie panel are outside <main>. Prices and
  facts of the page itself (its table, its plans) are inside, so they still count.
- the date is the live date when the live fingerprint is the same, else --today (the build's data date).
- a live entry written before this rule (no "v": 2) keeps its date once and gets the new fingerprint, so the switch
  does not move every date one more time.
- learn guides (/learn/<guide>/) keep the date the layer gives them (learnindex.py), as before.
Then the sitemap files, the index and dist/lastmod.json are written with the same dates (check.py: sitemap = lastmod).
"""
import hashlib
import json
import os
import re
import sys
from html import unescape
from pathlib import Path

SITE = "https://peptidechooser.com"
VERSION = 2
_MONTHS = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?"
DATES = re.compile(rf"\b\d{{1,2}} {_MONTHS} \d{{4}}\b|\b{_MONTHS} \d{{1,2}}, \d{{4}}\b|\b\d{{4}}-\d{{2}}-\d{{2}}\b")
URL = re.compile(r"<url><loc>" + re.escape(SITE) + r"(/[^<]*)</loc><lastmod>([^<]*)</lastmod></url>")


def own_print(html):
    """The page's own words (inside <main>, else the body) without scripts, styles and dates, as a short fingerprint."""
    m = re.search(r"<main\b[^>]*>(.*)</main>", html, re.S | re.I)
    part = m.group(1) if m else html
    part = re.sub(r"<(script|style|head|template|svg)\b.*?</\1>", " ", part, flags=re.S | re.I)
    text = " ".join(unescape(re.sub(r"<[^>]+>", " ", part)).split())
    return hashlib.sha256(DATES.sub("", text).encode("utf-8")).hexdigest()[:16]


def fixed(path):
    """A learn guide keeps the date the layer gives it (block D3, point 3)."""
    return path.startswith("/learn/") and path != "/learn/"


def page_file(dist, path):
    f = dist / path.strip("/") / "index.html" if path != "/" else dist / "index.html"
    return f if f.is_file() else None


def data_day(root):
    """The build's data date (build.py DATA_CHECKED): the later of site.json's checked and pulled_at."""
    try:
        d = json.loads((root / "data" / "site.json").read_text(encoding="utf-8"))
        return max(str(d.get("checked") or ""), str(d.get("pulled_at") or "")[:10]) or None
    except (OSError, ValueError):
        return None


def stable(dist, live, today):
    """New sitemap dates and lastmod marks: {path: {"h", "d", "v"}}; and how many dates moved."""
    marks, moved = {}, []
    for f in sorted(dist.glob("sitemap-*.xml")):
        for path, day in URL.findall(f.read_text(encoding="utf-8")):
            page = page_file(dist, path)
            h = own_print(page.read_text(encoding="utf-8")) if page else ""
            old = live.get(path) or {}
            if fixed(path):
                d = day
            elif old.get("d") and (old.get("h") == h and old.get("v") == VERSION or old.get("v") != VERSION):
                d = old["d"]  # same own content; or a mark from before this rule, kept once
            else:
                d = today
            if old.get("d") and d != old["d"]:
                moved.append(path)
            marks[path] = {"h": h, "d": d, "v": VERSION}
    return marks, moved


def write(dist, marks):
    ns = 'xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'
    index = []
    for f in sorted(dist.glob("sitemap-*.xml")):
        x = f.read_text(encoding="utf-8")
        y = URL.sub(lambda m: f"<url><loc>{SITE}{m.group(1)}</loc><lastmod>{marks[m.group(1)]['d']}</lastmod></url>", x)
        if y != x:
            f.write_text(y, encoding="utf-8")
        days = [marks[p]["d"] for p, _ in URL.findall(y)]
        if days:
            index.append(f"<sitemap><loc>{SITE}/{f.name}</loc><lastmod>{max(days)}</lastmod></sitemap>")
    (dist / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><sitemapindex {ns}>{"".join(index)}</sitemapindex>\n',
                                      encoding="utf-8")
    (dist / "lastmod.json").write_text(json.dumps(marks, indent=0, sort_keys=True) + "\n", encoding="utf-8")


def main(argv):
    args, opts, i = [], {}, 0
    while i < len(argv):
        if argv[i] in ("--live", "--today"):
            opts[argv[i][2:]] = argv[i + 1]
            i += 2
        else:
            args.append(argv[i])
            i += 1
    if len(args) != 1:
        sys.exit(__doc__)
    dist = Path(args[0])
    live_f = opts.get("live") or os.environ.get("LIVE_LASTMOD")
    live = {}
    if live_f and Path(live_f).is_file():
        try:
            live = json.loads(Path(live_f).read_text(encoding="utf-8"))
        except ValueError:
            live = {}
    today = opts.get("today") or data_day(Path(__file__).resolve().parents[1])
    if not today:
        sys.exit("lastmod_stable: no --today and no date in data/site.json")
    marks, moved = stable(dist, live, today)
    write(dist, marks)
    print(f"lastmod_stable: {len(marks)} sitemap pages, {len(moved)} dates moved to {today}"
          + (f" ({', '.join(moved[:8])}{', ...' if len(moved) > 8 else ''})" if moved else "")
          + ("" if live else "; no live dates, every page dated " + today))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
