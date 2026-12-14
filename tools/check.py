"""Pre-publish checks (rulebook 11.12): words, seo, schema, parts, data, book. Run after build.py:
    python3 tools/check.py          # all
    python3 tools/check.py words    # one
Exit code 1 on any failure. A failed check gets fixed; the rule is never lowered.
"""
import collections
import json
import os
import re
import subprocess
import sys
from datetime import date, datetime
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import guides  # noqa: E402
import paid  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
NO_LISTING_TEXTS = ("Any pharmacy, no prescription", "at any pharmacy, no prescription", "On prescription; no clinic prices yet",
                    "Sold in creams and serums; no prices checked", "No listings yet",
                    "No scalp product listed yet")
DIST = ROOT / "dist"
SITE = "https://peptidechooser.com"

BANNED_WORDS = [
    r"\bcures?\b", r"\bguaranteed\b", r"\bmiracle\b", r"\bbreakthrough\b", r"#1\b", r"\bworld'?s first\b",
    r"\brevolutionary\b", r"\bclinically proven\b", r"\bdoctor[- ]approved\b", r"\brisk[- ]free\b",
    r"\bunlock\b", r"\bsupercharge\b", r"\bgame[- ]changer\b", r"\bdelve\b", r"\bcrucial\b", r"\bleverage\b",
    r"\bcomprehensive\b", r"\bensure\b", r"\butili[sz]e\b", r"\bin order to\b", r"\baffiliate link\b",
    r"\blegit\b",
    r"\bcoming soon\b",
    r"\ba membership or a bundle\b",  # owner decision 4 Nov 2026 (answer 3 A): "Form not stated", or the form the data names
]
BANNED_CHARS = {"—": "em dash", "–": "en dash"}


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.skip = [], 0
        self.h, self.title, self.meta, self.canonical, self.links, self.og = [], "", {}, "", [], ""
        self.jsonld, self._in_ld, self._in_title, self._in_h, self.styles = [], False, False, None, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style"):
            self.skip += 1
            if tag == "script" and a.get("type") == "application/ld+json":
                self._in_ld = True
        if tag == "title":
            self._in_title = True
        if tag in ("h1", "h2", "h3", "h4"):
            self._in_h = tag
            self.h.append([tag, ""])
        if tag == "meta":
            if a.get("name") == "description":
                self.meta["description"] = a.get("content", "")
            if a.get("name") == "robots":
                self.meta["robots"] = a.get("content", "")
            if a.get("property") == "og:image":
                self.og = a.get("content", "")
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href", "")
        if tag == "a":
            self.links.append(a)
        if "style" in a:
            self.styles.append(a["style"])

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip -= 1
            self._in_ld = False
        if tag == "title":
            self._in_title = False
        if tag in ("h1", "h2", "h3", "h4"):
            self._in_h = None

    def handle_data(self, d):
        if self._in_ld:
            self.jsonld.append(d)
            return
        if self._in_title:
            self.title += d
        if self._in_h:
            self.h[-1][1] += d
        if not self.skip:
            self.parts.append(d)


# The six things a peptide page can carry beyond its status (pages/peptide.md, Peptide, Thin pages), as the page shows them.
PEP_SIGNALS = {"goal page": r'id="evidence"', "shop table": r'class="tbl (?:tbl-compact )?tbl-cards tbl-sold">.*?<tbody><tr>',
               "clinic plan": r'class="tbl (?:tbl-compact )?tbl-cards tbl-clinics">.*?<tbody><tr', "FDA letter": r'tbl-pep-letters">.*?<tbody><tr>',
               "guide": r'id="guides-h"', "approved brand": r"<li><span>Approved brands</span>"}
AUTHOR_LINE = re.compile(r'<p class="small meta"><a href="/about/">Peptide Chooser editorial team</a>\. Checked [A-Z][a-z]{2,8} \d{1,2}, \d{4}\.</p>')



# CH50 (task X9, owner Q19 C, 7 Dec 2026): a layer page loads preview.css, or the one file the layer joins it into
# (pc.css, pc-src.css); the same pages as before, read by the new file name
def layer_page(html):
    return any(x in html for x in ("/assets/preview.css", "/assets/pc.css", "/assets/pc-src.css"))

def served_301():
    """the sources _redirects answers with a 301 (Cloudflare applies it before files)"""
    f = DIST / "_redirects"
    return {l.split()[0] for l in (f.read_text(encoding="utf-8").splitlines() if f.exists() else [])
            if l.strip() and not l.startswith("#") and len(l.split()) >= 2 and (len(l.split()) < 3 or l.split()[2].startswith("30"))}


def _known_sellers():
    return {x["seller_slug"] for x in json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8")).get("seller_profiles") or []}


def layer_seller(html):
    """the approved localhost's seller page (tools/preview_layer/sellerpage.py; release R1c, docs/check-changes-dec04.md)"""
    return bool(re.search(r'<body\b[^>]*\bdata-sp="1"', html))


def page_path(name):
    return "/" if name == "index.html" else "/404" if name == "404.html" else "/" + name.replace("index.html", "")


def pages():
    out = {}
    for f in sorted(DIST.rglob("*.html")):
        if 'http-equiv="refresh"' in f.read_text(encoding="utf-8"):
            continue  # a redirect page (data/redirects.json), checked in check_parts
        p = Text()
        p.feed(f.read_text(encoding="utf-8"))
        out[str(f.relative_to(DIST))] = p
    return out


# The one exception to the banned "legit" (owner decision 2 Nov 2026; pages/every-page.md, Rules that apply to every page): on a
# /sellers/<slug>/ page, the H2 "Is <Name> legit? What we can check" and the fixed closing sentence under it.
LEGIT_H2 = re.compile(r"Is [^<>]{1,80} legit\? What we can check")
# "Legit" as a rating (queue block 59, owner decisions 21 Nov 2026): only inside the rating chip rating.py computes,
# <span class="chip chip-x rating" data-rating="<key>"><label></span>; check_rating recomputes each one. The closing sentence
# that said "we do not call any seller legit or safe" went with it.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import rating as RATING  # noqa: E402
RATING_CHIP = re.compile(r'<span class="chip (chip-[a-z]+) rating" data-rating="([a-z]+)">([^<]+)</span>')


def rating_labels(html):
    """The labels of the page's rating chips whose label and colour are rating.py's, for legit_allowed."""
    ok = {(chip, key, label) for label, chip, key in (RATING.LEGIT, RATING.GAPS, RATING.CAUTION, RATING.LAB)}
    return [m.group(3) for m in RATING_CHIP.finditer(html) if (m.group(1), m.group(2), m.group(3)) in ok]


# The title exception (ODOBRENO PRAVILA - Karlo - 14. 11. 2026 - legit in seller titles; owner queue block 9): a
# /sellers/<slug>/ page's <title> may read "<Name> Reviews <year>: Is It Legit? ...", the name first (check-parts keeps
# "title starts with the seller's name", so "Is <Name> legit? ..." at the start still fails).
LEGIT_TITLE = re.compile(r"[^\s:<>][^:<>]{0,79} Reviews 20\d\d: (Is It Legit\?)", re.I)


# Two exceptions w3 asked for (to-w2.md, block 39 follow-up, 23 Nov 2026; owner, Q1 a, 22 Nov 2026): the words "best
# place to buy peptides", once, in the first lede of /sellers/; and "Is <Name> legit?" right before the rating chip in the
# seller page's rating block, <Name> the H1's name ("<Name> review").
BEST_PLACE = "best place to buy peptides"
LEDE = re.compile(r'<p class="lede">(.*?)</p>', re.S)
LEGIT_ASK = re.compile(r'<div class="seller-rating"><p class="seller-kind">Is ([^<>]{1,80}) legit\? ' + RATING_CHIP.pattern)
H1_NAME = re.compile(r"<h1[^>]*>\s*([^<>]{1,80}?) review\s*</h1>")


def legit_allowed(name, text, h2s, title="", chips=(), html=""):
    """`text` with the allowed "legit" uses removed: only on a seller page, only the H2s that match exactly, the
    closing sentence, the "Is It Legit?" of a title in the allowed pattern and "Is <Name> legit?" before the rating chip
    (LEGIT_ASK, `html`); on any page, the labels of its rating chips (`chips`, rating_labels), each once; on /sellers/,
    BEST_PLACE once when the first lede holds it (`html`)."""
    for label in sorted(chips, key=len, reverse=True):
        text = text.replace(label, " ", 1)
    if name == "sellers/index.html" and html:
        lede = LEDE.search(html)
        if lede and BEST_PLACE in re.sub(r"<[^>]+>", " ", lede.group(1)):
            text = text.replace(BEST_PLACE, " ", 1)
    if not (name.startswith("sellers/") and name != "sellers/index.html"):
        return text
    ask, h1 = LEGIT_ASK.search(html), H1_NAME.search(html)
    if ask and h1 and ask.group(1) == h1.group(1).strip():
        text = text.replace(f"Is {ask.group(1)} legit?", " ", 1)
    for h in h2s:
        if LEGIT_H2.fullmatch(h.strip()):
            text = text.replace(h.strip(), " ")
    m = LEGIT_TITLE.match(title.strip())
    if m:
        text = text.replace(title.strip(), title.strip()[:m.start(1)] + " " + title.strip()[m.end(1):], 1)
    return text


def legit_cases():
    """The exception's own test cases, run with every check: allowed in the H2 on a seller page, banned anywhere else."""
    errs = []
    bad = lambda name, text, h2s: bool(re.search(r"\blegit\b", legit_allowed(name, text, h2s), re.I))
    h = "Is Iron Aminos legit? What we can check"
    t = "WellMedr Reviews 2026: Is It Legit? Prices & FDA Checks"
    bad_t = lambda name, title: bool(re.search(r"\blegit\b", legit_allowed(name, f"{title} Met: 4 checks.", [], title), re.I))
    for name, title, want in (
            ("sellers/wellmedr/index.html", t, False),                                             # the allowed title
            ("sellers/wellmedr/index.html", "Is WellMedr legit? Prices & FDA Checks", True),       # "Is <Name> legit?" first
            ("sellers/wellmedr/index.html", "WellMedr is legit: Prices & FDA Checks", True),       # a claim in the title
            ("hair/index.html", t, True),                                                          # off a seller page
            ("sellers/index.html", t, True)):                                                      # the sellers index
        if bad_t(name, title) != want:
            errs.append(f"legit title exception test failed: {name}: {title!r}")
    for name, text, h2s, want in (
            ("sellers/iron-aminos/index.html", f"{h} Met: 192 lab reports.", [h], False),       # the H2 on a seller page
            ("sellers/iron-aminos/index.html", "Iron Aminos is legit.", [], True),              # a claim in the text
            ("sellers/iron-aminos/index.html", "Is it legit? Yes.", ["Is it legit? Yes."], True),  # another H2 wording
            ("hair/index.html", h, [h], True),                                                  # the H2 off a seller page
            ("sellers/index.html", h, [h], True)):                                              # the sellers index
        if bad(name, text, h2s) != want:
            errs.append(f"legit exception test failed: {name}: {text!r}")
    chip = '<span class="chip chip-ok rating" data-rating="legit">Legit</span>'
    for name, text, html, want in (
            ("sellers/index.html", "Legit 3 of 4", chip, False),                                # the rating chip
            ("sellers/index.html", "Legit 3 of 4 Legit", chip, True),                           # the word once more
            ("hair/index.html", "Legit", chip.replace("chip-ok", "chip-warn"), True),           # another colour
            ("hair/index.html", "Legit", chip.replace('data-rating="legit"', 'data-rating="lab"'), True)):  # another key
        if bool(re.search(r"\blegit\b", legit_allowed(name, text, [], "", rating_labels(html)), re.I)) != want:
            errs.append(f"legit exception test failed: {name}: {text!r}")
    # "Is <Name> legit?" before the rating chip on a seller page (w3, 23 Nov 2026)
    h1 = "<h1>PeptidePlugs review</h1>"
    ask = lambda n: f'<div class="seller-rating"><p class="seller-kind">Is {n} legit? {chip}</p></div>'
    for name, text, html, want in (
            ("sellers/peptideplugs/index.html", "PeptidePlugs review Is PeptidePlugs legit? Legit", h1 + ask("PeptidePlugs"), False),
            ("sellers/peptideplugs/index.html", "Is Swiss Chems legit? Legit", h1 + ask("Swiss Chems"), True),   # another name
            ("sellers/peptideplugs/index.html", "Is PeptidePlugs legit? Legit Is PeptidePlugs legit?", h1 + ask("PeptidePlugs"), True),  # twice
            ("sellers/peptideplugs/index.html", "Is PeptidePlugs legit?", h1 + "<p>Is PeptidePlugs legit?</p>", True),  # not before the chip
            ("hair/index.html", "Is PeptidePlugs legit? Legit", h1 + ask("PeptidePlugs"), True)):              # off a seller page
        if bool(re.search(r"\blegit\b", legit_allowed(name, text, [], "", rating_labels(html), html), re.I)) != want:
            errs.append(f"legit ask exception test failed: {name}: {text!r}")
    # "best place to buy peptides" once in the first lede of /sellers/ (w3, 23 Nov 2026)
    lede = f'<p class="lede">Where is the {BEST_PLACE}? We check every seller.</p>'
    for name, text, html, want in (
            ("sellers/index.html", f"Where is the {BEST_PLACE}?", lede, False),
            ("sellers/index.html", f"Where is the {BEST_PLACE}? The {BEST_PLACE}.", lede, True),               # twice
            ("sellers/index.html", f"The {BEST_PLACE}.", f"<p>The {BEST_PLACE}.</p>", True),                   # not in the lede
            ("sellers/index.html", "The best shop.", lede, True),                                              # another "best"
            ("sellers/peptideplugs/index.html", f"Where is the {BEST_PLACE}?", lede, True)):                   # a seller page
        if bool(re.search(r"\bbest\b", legit_allowed(name, text, [], "", (), html), re.I)) != want:
            errs.append(f"best place exception test failed: {name}: {text!r}")
    return errs


def check_words(P):
    errs = legit_cases()
    for name, p in P.items():
        page = (DIST / name).read_text(encoding="utf-8")
        text = legit_allowed(name, " ".join(p.parts), [t for tag, t in p.h if tag == "h2"], p.title, rating_labels(page), page)
        # CH18 removed (CH49, owner 6 Dec 2026): the "Coming soon" rows are gone, so the banned-word rule applies again
        # CH20: "legit" in the approved labels and questions (Home's filter, the tables' column, a seller's FAQ, the letters FAQ)
        text = re.sub(r"Minimum legit score|Is the seller legit\?|Legit score|How do I know if a peptide company is legit\?|Is [^?]{1,60}? legit\?", " ", text)
        for pat in BANNED_WORDS:
            for m in re.finditer(pat, text, re.I):
                errs.append(f"{name}: banned word '{m.group(0)}'")
        for ch, label in BANNED_CHARS.items():
            # CH17: an em dash as the approved table mark or label separator (spaced, or alone) is allowed; joined words not
            if ch in re.sub(r"(?:^|\s)" + ch + r"(?=\s|$)", " ", text):
                errs.append(f"{name}: {label}")
        for m in re.finditer(r"\[(?!\d+\])[^\]]{1,40}\]", text):  # CH19: "[3]" is the approved source mark, not a placeholder
            errs.append(f"{name}: placeholder '{m.group(0)}'")
    return errs


RULE8 = Path(__file__).resolve().parent.parent / "data" / "rule8.json"
# One page per search (queue block 8): a page listed here points its canonical at the page that keeps the search, which
# must be built, and stays out of the sitemap.
_CANON = Path(__file__).resolve().parent.parent / "data" / "canonicals.json"
CANON = json.loads(_CANON.read_text(encoding="utf-8"))["pages"] if _CANON.exists() else {}


def rule8_errs(P):
    """CLAUDE.md rule 8: a page in data/rule8.json (Search Console impressions) keeps its title and H1; a built page whose
    title or first H1 differs fails (owner task 7 Nov 2026). Only additions."""
    if not RULE8.exists():
        return []
    errs = []
    # CH21 (release R1c, owner 5 Dec 2026: the approved localhost 1:1; docs/check-changes-dec04.md): or the approved localhost's title and H1
    _ap = Path(__file__).resolve().parent / "preview_layer" / "approved_rule8.json"
    approved = json.loads(_ap.read_text(encoding="utf-8"))["pages"] if _ap.exists() else {}
    for path, keep in json.loads(RULE8.read_text(encoding="utf-8"))["pages"].items():
        p = P.get(path.strip("/") + "/index.html")
        if p is None:
            continue
        h1 = next((" ".join(t.split()) for tag, t in p.h if tag == "h1"), "")
        ap = approved.get(path) or {}
        if p.title.strip() == ap.get("title") and h1 == ap.get("h1"):
            continue
        if p.title.strip() != keep["title"]:
            errs.append(f"{path}: rule 8, title changed: {p.title.strip()!r}, keeps {keep['title']!r}")
        if h1 != keep["h1"]:
            errs.append(f"{path}: rule 8, H1 changed: {h1!r}, keeps {keep['h1']!r}")
    return errs


def sitemap_all():
    """The sitemap index and every file it points to (task 23, 8 Nov 2026), as one text."""
    files = [DIST / "sitemap.xml"] + sorted(DIST.glob("sitemap-*.xml"))
    return "".join(f.read_text(encoding="utf-8") for f in files if f.exists())


def check_seo(P):
    errs, titles, descs = [], {}, {}
    errs += rule8_errs(P)
    sitemap = sitemap_all()
    for name, p in P.items():
        path = "/" if name == "index.html" else "/" + name.replace("index.html", "")
        if name == "404.html":
            path = "/404"
        h1 = [h for h in p.h if h[0] == "h1"]
        if len(h1) != 1:
            errs.append(f"{name}: {len(h1)} h1")
        level = 1
        for tag, _ in p.h:
            n = int(tag[1])
            if n > level + 1:
                errs.append(f"{name}: heading order jumps to {tag}")
            level = n
        t = p.title.strip()
        if not (20 <= len(t) <= 75):  # CH22 (release R1c, owner 5 Dec 2026: the approved localhost 1:1; docs/check-changes-dec04.md): the approved titles run to 73 characters
            errs.append(f"{name}: title length {len(t)} ('{t}')")
        if t in titles:
            errs.append(f"{name}: title duplicates {titles[t]}")
        titles[t] = name
        d = p.meta.get("description", "")
        if not (90 <= len(d) <= 175):  # CH23 (and from 90: the approved /consumer-health-data/ has 94) (release R1c, owner 5 Dec 2026: the approved localhost 1:1; docs/check-changes-dec04.md): the approved descriptions run to 172
            errs.append(f"{name}: description length {len(d)}")
        if d in descs:
            errs.append(f"{name}: description duplicates {descs[d]}")
        descs[d] = name
        # CH24 (release R1c, owner 5 Dec 2026: the approved localhost 1:1; docs/check-changes-dec04.md): the two query-string tools point their canonical at their hub, as approved
        TOOLS = {"/compare/clinics/vs/": "/compare/clinics/", "/compare/peptides/vs/": "/compare/peptides/"}
        if name != "404.html" and p.canonical != SITE + CANON.get(path, TOOLS.get(path, path)):
            errs.append(f"{name}: canonical {p.canonical} != {SITE + CANON.get(path, path)}")
        if path in CANON:
            if CANON[path].strip("/") + "/index.html" not in P:
                errs.append(f"{name}: canonical target {CANON[path]} is not built")
            if f"<loc>{SITE}{path}</loc>" in sitemap:
                errs.append(f"{name}: page with another canonical in the sitemap")
        if not p.og:
            errs.append(f"{name}: no og:image")
        elif not (DIST / p.og.replace(SITE + "/", "")).exists():
            errs.append(f"{name}: og:image file missing {p.og}")
        noindex = "noindex" in p.meta.get("robots", "")
        # CH35b (release R1c, owner 5 Dec 2026: the approved localhost 1:1; docs/check-changes-dec04.md): a comparison of two sellers stays out of the sitemap (T4) though the approved page has no robots tag
        _pair = re.fullmatch(r"/compare/([a-z0-9-]+)-vs-([a-z0-9-]+)/", path)
        _t4 = bool(_pair) and all((DIST / "sellers" / x / "index.html").exists() for x in _pair.groups())
        # CH36b: nor the archive page of a shop gone from the data (no link leads to it)
        _arch = bool(re.fullmatch(r"/sellers/[a-z0-9-]+/", path)) and path.split("/")[2] not in _known_sellers() and path.split("/")[2] not in ("online-clinics", "research-peptide-companies")
        if name != "404.html" and not noindex and not _t4 and not _arch and path not in CANON and f"<loc>{SITE}{path}</loc>" not in sitemap:
            errs.append(f"{name}: not in sitemap")
        if noindex and f"<loc>{SITE}{path}</loc>" in sitemap:
            errs.append(f"{name}: noindex page in the sitemap")
        for a in p.links:
            href = a.get("href", "")
            rel = a.get("rel", "")
            if href.startswith("/out/") and "sponsored" not in rel:
                errs.append(f"{name}: /out/ link without rel=sponsored ({href})")
            if href.startswith("http") and SITE not in href and "nofollow" not in rel and "sponsored" not in rel \
                    and "fonts.googleapis" not in href:
                errs.append(f"{name}: external link without rel ({href})")
            if href.startswith("/") and not href.startswith("//") and "#" not in href and not href.startswith("/out/"):
                target = DIST / href.split("?")[0].strip("/")  # /compare/?a=... is the /compare/ page
                if not (target / "index.html").exists() and not target.exists():
                    errs.append(f"{name}: internal link to missing page {href}")
    return errs


def article_date_errs(name, node):
    """An Article's dates are the commit history's (owner answer to #96 Q1 A, 5 Nov 2026; pages/learn.md, Schema), never the
    build date: a date equal to today passes only when the history gives that very date, because a guide's text can change
    today. Only a guide not committed yet may have none (the deploy builds from commits, so every guide live has them)."""
    errs = []
    slug = node.get("mainEntityOfPage", "").rstrip("/").rsplit("/", 1)[-1]
    want = guides.guide_dates().get(slug)
    if not node.get("headline") or not node.get("author"):
        errs.append(f"{name}: Article without headline or author")
    if want is None:
        if node.get("datePublished") or node.get("dateModified"):
            errs.append(f"{name}: Article dates on a guide the commit history does not hold")
        return errs
    today = date.today().isoformat()
    for key, day in zip(("datePublished", "dateModified"), want):
        got = node.get(key)
        if got != day:
            errs.append(f"{name}: Article {key} {got}, the commit history says {day}" + (" (the build date)" if got == today else ""))
    return errs


# Goal pages that are off Home's goal list and the header menu (build.OFF_MENU_GOALS; queue block 55, point 2): live and in
# the sitemap, linked from the seller pages they list.
OFF_MENU_GOALS = {"menopause"}


# The owner does not want the "we never sell" phrase anywhere (queue block 56, point 4, 20 Nov 2026), in any page, its
# description or llms.txt. The newsletter's "We never sell or share the list" (privacy, another meaning) stays.
NEVER_SELL = re.compile(r"never sell(?! or share the list)|don't sell|we compare, we|sells nothing", re.I)


def check_never_sell(P):
    errs = []
    for name in P:
        text = (DIST / name).read_text(encoding="utf-8")
        for m in NEVER_SELL.finditer(text):
            errs.append(f"{name}: \"{text[max(0, m.start() - 30):m.end() + 10].strip()}\" (the owner removed this phrase)")
    llms = DIST / "llms.txt"
    if llms.exists():
        for m in NEVER_SELL.finditer(llms.read_text(encoding="utf-8")):
            errs.append(f"llms.txt: \"{m.group(0)}\" (the owner removed this phrase)")
    return errs


def SITE_COUNTS():
    """site.counts from data/site.json (spec 0040), {} without it."""
    return json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8")).get("counts") or {}


def GONE_SELLERS():
    """The seller pages kept for sellers gone from the data (the live seller archive): built, not in seller_profiles."""
    have = {r["seller_slug"] for r in json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8")).get("seller_profiles") or []}
    return {p.parent.name for p in DIST.glob("sellers/*/index.html")} - have - {"sellers"} if have else set()


def check_schema(P):
    errs = []
    for name, p in P.items():
        for block in p.jsonld:
            try:
                data = json.loads(block)
            except json.JSONDecodeError as e:
                errs.append(f"{name}: invalid JSON-LD ({e})")
                continue
            graph = data.get("@graph", [data])
            for node in graph:
                t = node.get("@type")
                if t == "BreadcrumbList":
                    for el in node["itemListElement"]:
                        rel = el["item"].replace(SITE, "")
                        target = DIST / rel.strip("/")
                        if rel != "/" and not (target / "index.html").exists():
                            errs.append(f"{name}: breadcrumb to missing {rel}")
                if t == "FAQPage":
                    # owner queue block 5, round a (7 Nov 2026): only questions the page shows, each with an answer
                    qs = node.get("mainEntity") or []
                    if not qs:
                        errs.append(f"{name}: FAQPage without questions")
                    for q in qs:
                        if not (q.get("acceptedAnswer") or {}).get("text"):
                            errs.append(f"{name}: FAQPage question without an answer: {q.get('name')}")
                        elif (q.get("name") or "") not in [" ".join(t.split()) for tag, t in p.h if tag == "h3"]:
                            errs.append(f"{name}: FAQPage question not shown on the page: {q.get('name')}")
                if t not in ("Organization", "WebSite", "BreadcrumbList", "Article", "ItemList", "FAQPage"):
                    errs.append(f"{name}: schema type {t} not in the allowed list (6.3)")
                if t == "Article":
                    errs.extend(article_date_errs(name, node))
                if t == "ItemList" and not node.get("itemListElement"):
                    errs.append(f"{name}: ItemList without items")
        # The type each page needs (owner task 2 Nov 2026): Organization on Home, BreadcrumbList on every inner page,
        # Article on every guide, ItemList on /sellers/ and the letters page.
        found = set()
        for block in p.jsonld:
            try:
                data = json.loads(block)
            except json.JSONDecodeError:
                continue
            found |= {n.get("@type") for n in data.get("@graph", [data])}
        need = {"Organization", "WebSite"} | ({"ItemList"} if name == "index.html" else set() if name == "404.html" else {"BreadcrumbList"})
        # one schema block on every page (queue block 55, point 9; out-29 Fix S1): the Organization with the company's legal
        # name, address and its three policy pages; never a bank or account detail
        for block in p.jsonld:
            try:
                data = json.loads(block)
            except json.JSONDecodeError:
                continue
            for n in data.get("@graph", [data]):
                if n.get("@type") == "Organization" and n.get("@id") == f"{SITE}/#org":
                    miss = [k for k in ("legalName", "address", "publishingPrinciples", "correctionsPolicy", "ownershipFundingInfo") if not n.get(k)]
                    if miss:
                        errs.append(f"{name}: Organization #org without {', '.join(miss)}")
            if re.search(r"\b(iban|swift|routing|account number|bank)\b", block, re.I):
                errs.append(f"{name}: bank or account detail in JSON-LD")
        if re.fullmatch(r"learn/[^/]+/index\.html", name):
            need.add("Article")
        if name in ("sellers/index.html", "fda-warning-letters/index.html"):
            need.add("ItemList")
        for t in sorted(need - found):
            errs.append(f"{name}: no {t} JSON-LD")
    return errs


DOSE = re.compile(r"\b\d+(?:\.\d+)?\s?(?:mg|mcg|µg|iu|units?|ml)\b\s*(?:per|a|an|/|every|each|once|twice)\s*"
                  r"(?:day|daily|week|weekly|dose|kg|injection|night|morning)\b|\b(?:take|inject)\s+\d", re.I)


def window_errs(name, html):
    """The seller window rules (owner, 31 Oct 2026): no <a> to a seller's domain, no Visit inside it, no clinic in a
    price window, and no verdict words."""
    errs = []
    for m in re.finditer(r'<dialog class="sellers-dlg"[^>]*>(.*?)</dialog>', html, re.S):
        for href in re.findall(r'<a\b[^>]*href="([^"]*)"', m.group(1)):
            host = re.sub(r"^www\.", "", re.sub(r"^[a-z]+://", "", href).split("/")[0].lower())
            if host and any(host == d or host.endswith("." + d) for d in seller_domains()):
                errs.append(f"{name}: seller window links to a seller ({href})")
        if "btn-action" in m.group(1):
            errs.append(f"{name}: Visit button inside the seller window")
        # A price window lists shops only (pages/every-page.md, Rules that apply to every page): no clinic in it.
        for slug in clinic_slugs():
            if f"/sellers/{slug}/" in m.group(1) or f'data-seller="{slug}"' in m.group(1):
                errs.append(f"{name}: clinic {slug} inside a price window")
        # The seller score is facts, never a verdict (owner, 2 Nov 2026): no "safe", "trusted" or "best" in the window.
        for w in re.findall(r"\b(safe|trusted|best)\b", re.sub(r"<[^>]+>", " ", m.group(1)), re.I):
            errs.append(f"{name}: seller window says '{w}'")
        # The two kinds of window never mix (owner answer, 3 Nov 2026, "topical" counts as cosmetic): a cosmetic window
        # (id cosmetics-...) lists only cosmetic forms and never a vial; a research-use window never a cosmetic form.
        wid = re.match(r'<dialog class="sellers-dlg" id="([^"]+)"', m.group(0)).group(1)
        for form in re.findall(r'<tr data-seller="[^"]*" data-form="([^"]*)"', m.group(1)):
            if wid.startswith("cosmetics-") and (form not in COSMETIC_FORMS or "vial" in form):
                errs.append(f"{name}: cosmetic window {wid} lists a '{form or 'unknown'}' listing")
            if wid.startswith("sellers-") and form in COSMETIC_FORMS:
                errs.append(f"{name}: research-use window {wid} lists a cosmetic '{form}' listing")
    return errs


# the cosmetic forms, as build.py and tools/pull_data.py list them
COSMETIC_FORMS = ("cream", "serum", "lotion", "gel", "topical")


def paid_rule():
    """What the paid link rule needs (pages/parts.md, Buttons; owner decision 4 Nov 2026): research-use shops, sellers with an
    Adulterated letter and no close-out, and the seller behind each /out/ path."""
    src = Path(os.environ["SITE_JSON"]) if os.environ.get("SITE_JSON") else ROOT / "data" / "site.json"
    d = json.loads(src.read_text(encoding="utf-8"))
    profiles = d.get("seller_profiles") or []
    letters = [r for r in (d.get("seller_letters") or []) + (d.get("letters_all") or []) if r.get("seller_slug")]
    closed = {r["letter_url"] for r in letters if r.get("closed_on")}
    return ({r["seller_slug"] for r in profiles if r.get("seller_kind") == "S1_RUO"},
            {r["seller_slug"] for r in letters if re.search(r"adulterat", r.get("letter_subject") or "", re.I) and r["letter_url"] not in closed},
            {r["paid_url"]: r["seller_slug"] for r in profiles + (d.get("plans") or []) if r.get("paid_url")})


CLOSED_CHIP = r'<a class="chip chip-ok chip-link" href="https://www\.fda\.gov/[^"]+" rel="nofollow">Closed by FDA [A-Z][a-z]{2} \d{1,2}, \d{4}</a>'


def paid_rule_errs(name, html, rule):
    """A btn-action never on a research-use shop's row or page, never on a seller with an Adulterated letter and no
    close-out; "Closed by FDA" never without a date and a link."""
    ruo, adulterated, out_paths = rule
    errs = []
    seller = re.fullmatch(r"sellers/([^/]+)/index\.html", name)
    # CH26b (release R1c, owner 5 Dec 2026: the approved localhost 1:1; docs/check-changes-dec04.md): on the approved shop page the green buttons lead to legal options (clinics), never to the shop
    if seller and seller.group(1) in ruo and 'class="btn btn-action' in html and \
            (not layer_seller(html) or re.search(rf'class="btn btn-action[^"]*" href="/out/{re.escape(seller.group(1))}/', html)):
        errs.append(f"{name}: a green button on a research-use shop's page")
    # a plan deep link (/out/<seller>/<plan page>/, queue block 44) belongs to the seller its second part names
    found = {out_paths.get(h) or h.split("/")[2] for h in re.findall(r'class="btn btn-action[^"]*" href="(/out/[^"/]+/(?:[^"/]+/)?)"', html)}
    for row in re.findall(r"<tr\b.*?</tr>", html, re.S):
        if 'class="btn btn-action' in row:
            found |= set(re.findall(r'href="/sellers/([^"/#]+)/', row)) | set(re.findall(r'data-seller="([^"]+)"', row))
    for slug in sorted(found & ruo):
        errs.append(f"{name}: a green button for the research-use shop {slug}")
    for slug in sorted(found & adulterated):
        errs.append(f"{name}: a green button for {slug}, whose Adulterated letter has no close-out")
    # CH13: a "Closed by FDA" label (not the words quoted in a FAQ answer, not structured data) carries its date and link
    _vis = re.sub(r"<script.*?</script>", " ", html, flags=re.S)
    _labels = len(re.findall(r'(?<![\"“;])Closed by FDA(?! <span>\d)', _vis))  # not a filter button's count
    _dated = len(re.findall(CLOSED_CHIP, html)) + len(re.findall(r'<a [^>]*href="https://www\.fda\.gov/[^"]+"[^>]*rel="nofollow[^"]*"[^>]*>Closed by FDA [A-Z][a-z]{2} \d{1,2}, \d{4}<span class="ext-ic"', html))
    if _labels != _dated:
        errs.append(f"{name}: 'Closed by FDA' without a date and a link to fda.gov")
    return errs


def page_texts():
    """(name, HTML) of every page and seller window in the build."""
    texts = [(str(f.relative_to(DIST)), f.read_text(encoding="utf-8")) for f in sorted(DIST.rglob("*.html"))]
    return texts + [(f"windows/{f.name}", json.loads(f.read_text(encoding="utf-8"))["html"]) for f in sorted((DIST / "windows").glob("*.json"))]


def check_paid_plumbing():
    """Every green button's /out/ path has a redirect page; every redirect page holds its tracking address from the data
    and nothing else; /out/ stays out of search; no tracking address anywhere else (pages/trust.md, Paid link redirect page)."""
    errs = []
    data = paid.load()
    want = {paid.out_dir(r["out_path"]): r for r in data["redirects"]}
    if len(want) != len(data["redirects"]):
        errs.append("paid data: two redirects share one /out/ path")
    # plan deep links (queue block 44): the pages the data allows, each with its own tracking address; the deploy may drop
    # one whose target does not answer, so a page may be missing, never one the data does not allow
    site_d = json.loads((Path(os.environ["SITE_JSON"]) if os.environ.get("SITE_JSON") else ROOT / "data" / "site.json").read_text(encoding="utf-8"))
    deep = {paid.out_dir(v["out_path"]): {"out_path": v["out_path"], "tracking_url": v["url"], "seller_slug": v["seller_slug"], "deep": v}
            for v in paid.deep_links(site_d.get("plans") or [], {r["seller_slug"]: r for r in site_d.get("seller_profiles") or []},
                                     data["redirects"]).values()}
    for d, r in deep.items():
        v = r["deep"]
        if not paid.deep_target_ok(v["target"], ({x["seller_slug"]: x for x in site_d.get("seller_profiles") or []}.get(v["seller_slug"]) or {}).get("domain")):
            errs.append(f"{d}: a deep link target off the seller's own domain or its home page")
        if not v["url"].startswith(want.get(paid.out_dir("/".join(v["out_path"].split("/")[:3]) + "/"), {}).get("tracking_url") or "https://") and v["network"].lower() != "firstpromoter":
            errs.append(f"{d}: a deep link that is not the seller's own tracking address")
    built = {str(f.parent.relative_to(DIST)) for f in (DIST / "out").rglob("index.html")} if (DIST / "out").exists() else set()
    want |= {d: r for d, r in deep.items() if d in built}
    have = {str(f.parent.relative_to(DIST)) for f in (DIST / "out").rglob("index.html")} if (DIST / "out").exists() else set()
    for d in sorted(have - set(want)):
        errs.append(f"{d}: a redirect page with no tracking address in the data")
    for d, r in sorted(want.items()):
        if not re.fullmatch(r"out/[a-z0-9-]+" + (r"/[a-z0-9-]+" if r.get("deep") else ""), d):
            errs.append(f"paid data: bad /out/ path {r['out_path']}")
        if not (r.get("tracking_url") or "").startswith("https://"):
            errs.append(f"{d}: no https tracking address in the data")
            continue
        f = DIST / d / "index.html"
        if not f.exists():
            errs.append(f"{d}: no redirect page")
            continue
        html = f.read_text(encoding="utf-8")
        url = escape(r["tracking_url"], quote=True)
        for need, what in ((f'<meta http-equiv="refresh" content="0;url={url}">', "meta refresh"), ("location.replace(", "location.replace"),
                           ('<meta name="robots" content="noindex,nofollow">', "noindex,nofollow"),
                           (f'<a href="{url}" rel="sponsored nofollow">Continue to ', "visible Continue link")):
            # CH25 (release R1c, owner 5 Dec 2026: the approved localhost 1:1; docs/check-changes-dec04.md): the approved copy's Continue link opens in a new tab (rel adds noopener, target and its arrow)
            if what == "visible Continue link" and f'<a href="{url}" rel="sponsored nofollow noopener" target="_blank"' in html and ">Continue to " in html:
                continue
            if need not in html:
                errs.append(f"{d}: no {what}")
        if re.search(r"gtag|googletagmanager|fonts\.g|<link\b|<img\b", html):
            errs.append(f"{d}: analytics, fonts or other files on a redirect page")
    robots = (DIST / "robots.txt").read_text(encoding="utf-8")
    if "Disallow: /out/" not in robots:
        errs.append("robots.txt: no Disallow: /out/")
    if "/out/" in sitemap_all():
        errs.append("sitemap.xml: /out/ in the sitemap")
    urls = [r["tracking_url"] for r in data["redirects"] if r.get("tracking_url")]
    for f in sorted(p for p in DIST.rglob("*") if p.suffix in (".html", ".json", ".xml", ".txt") and "out" not in p.relative_to(DIST).parts[:1]):
        text = f.read_text(encoding="utf-8")
        if any(u in text or escape(u, quote=True) in text for u in urls) or re.search(r"track\.revoffers\.com/aff_c|awin1\.com/cread|anrdoezrs\.net/click-", text):
            errs.append(f"{f.relative_to(DIST)}: a tracking address outside /out/")
    site = (Path(os.environ["SITE_JSON"]) if os.environ.get("SITE_JSON") else ROOT / "data" / "site.json").read_text(encoding="utf-8")
    if any(u in site for u in urls):
        errs.append("site.json: holds a tracking address")
    texts = page_texts()
    for name, html in texts:
        for href in sorted(set(GREEN_HREF.findall(html))):
            if paid.out_dir(href) not in have:
                errs.append(f"{name}: green button to {href}, which has no redirect page")
            elif not (DIST / "sellers" / want[paid.out_dir(href)]["seller_slug"] / "index.html").exists():
                errs.append(f"{name}: green button to {href}, but the seller has no page on the site")
    return errs


GREEN_HREF = re.compile(r'class="btn btn-action[^"]*" href="(/out/[^"]*)"')
VOID_TAGS = {"area", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


def paid_containers(html):
    """(out path, the HTML of the table row, list item or card around that green button) for each green button."""
    out, stack = [], []
    for m in re.finditer(r'<(/?)([a-zA-Z][\w-]*)([^<>]*?)(/?)>', html):
        close, tag, attrs, selfclose = m.group(1), m.group(2).lower(), m.group(3), m.group(4)
        if tag in VOID_TAGS or selfclose:
            continue
        if not close:
            stack.append([tag, m.start(), None])
            green = re.search(r'class="btn btn-action[^"]*" href="(/out/[^"]*)"', attrs)
            if green:
                box = next((e for e in reversed(stack) if e[0] in ("tr", "li", "article")), None)
                if box:
                    box[2] = (box[2] or []) + [green.group(1)]
            continue
        while stack:
            top = stack.pop()
            if top[0] == tag:
                out += [(href, html[top[1]:m.end()]) for href in top[2] or []]
                break
    return out


def phrase_hits(rules, html):
    """Text around each rule phrase, whole words, any case; a phrase already in the brand's own form (Ozempic(R)) is no hit."""
    text = unescape(re.sub(r"<(script|style)\b.*?</\1>", " ", html, flags=re.S))
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text))
    hits = []
    for r in rules:
        for m in re.finditer(rf"\b{re.escape(r['phrase'])}\b", text, re.I):
            if not (r.get("replace_with") and text[m.start():].startswith(r["replace_with"])):
                hits.append(text[max(0, m.start() - 45):m.end() + 45].strip())
    return hits


def wording_report():
    """A brand's wording rules are advisory (pages/trust.md, Paid link redirect page; owner decision 4 Nov 2026): the table row,
    list item or card around its green button, and the main part of its own page when that page has one. Lines to print;
    never a failure."""
    data = paid.load()
    rules = collections.defaultdict(list)
    for r in data.get("copy_rules") or []:
        rules[r["seller_slug"]].append(r)
    src = Path(os.environ["SITE_JSON"]) if os.environ.get("SITE_JSON") else ROOT / "data" / "site.json"
    profiles = json.loads(src.read_text(encoding="utf-8")).get("seller_profiles") or []
    brand = {r["seller_slug"]: re.sub(r"\s*\(.*\)$", "", r.get("seller_name") or "") for r in profiles}
    out_seller = {r["out_path"]: r["seller_slug"] for r in data["redirects"]} | paid_rule()[2]
    lines = set()
    for name, html in page_texts():
        found = [(out_seller.get(href), box) for href, box in paid_containers(html)]
        page = re.fullmatch(r"sellers/([^/]+)/index\.html", name)
        if page and any(out_seller.get(h) == page.group(1) for h in GREEN_HREF.findall(html)):
            main = re.search(r'<main id="main">(.*)</main>', html, re.S)
            found.append((page.group(1), main.group(1) if main else html))
        for seller, box in found:
            for around in phrase_hits(rules.get(seller, []), box):
                lines.add(f"Wording differs from {brand.get(seller) or seller}'s rules: {name}: {around}")
    return sorted(lines)


def check_parts(P):
    errs = check_paid_plumbing()
    rule = paid_rule()
    css = (ROOT / "assets" / "site.css").read_text()
    for m in re.finditer(r"#[0-9a-fA-F]{3,8}\b", css):
        errs.append(f"site.css: hard-coded colour {m.group(0)}")
    for m in re.finditer(r"font-family\s*:(?!\s*var\()", css):
        errs.append("site.css: font-family not from a token")
    for name, p in P.items():
        for s in p.styles:
            if re.search(r"color|font|background|border-radius", s):
                errs.append(f"{name}: inline style sets look ({s})")
        html = (DIST / name).read_text(encoding="utf-8")
        for m in re.finditer(r'class="([^"]*)"', html):
            cls = m.group(1).split()
            if "btn" in cls and not any(c in cls for c in ("btn-ink", "btn-action", "btn-line", "btn-mark", "btn-wait")):
                errs.append(f"{name}: button without a design-book kind ({cls})")
        # The paid button: an <a> to /out/ with rel=sponsored and "Paid link" inside it (a table) or right under it. Before a paid link exists
        # there is no green button at all, and no page says "No paid link yet" (Home v2, 3 Nov 2026).
        if "No paid link yet" in html:
            errs.append(f"{name}: says 'No paid link yet'")
        for m in re.finditer(r'<(\w+)([^>]*class="btn btn-action[^"]*"[^>]*)>[^<]*(?:<span class="paid">([^<]*)</span>)?</\1>(?:<span class="paid">([^<]*)</span>)?', html):
            tag, attrs, under = m.group(1), m.group(2), m.group(3) or m.group(4)
            if 'aria-disabled="true"' in attrs:
                errs.append(f"{name}: a disabled green button (use btn-wait to our own page until a paid link exists)")
            else:
                # CH26 (release R1c, owner 5 Dec 2026: the approved localhost 1:1; docs/check-changes-dec04.md): the approved design also draws its own calls to action green (to our pages); a green
                # /out/ link keeps rel sponsored and "Paid link" under it, or the layer card's "Paid link" label beside it
                out = tag == "a" and 'href="/out/' in attrs
                if tag != "a" or (out and "sponsored" not in attrs):
                    errs.append(f"{name}: green button not an /out/ link with rel=sponsored")
                # CH42 (owner Q1 B, 5 Dec 2026): the approved seller pages' small "Visit" buttons carry no label; there the
                # page's link to /disclosure/ is the paid-link disclosure. Every other page keeps the label rule.
                if out and layer_seller(html) and 'href="/disclosure/"' in html:
                    continue
                if out and under != "Paid link" and not re.search(r'class="(?:[^"]* )?(?:paid|cv-paid|sp-paid|pv-paid|pt-paid)(?: [^"]*)?"[^>]*>\s*Paid link', html):
                    errs.append(f"{name}: green button without 'Paid link' in or under it")
        errs += window_errs(name, html)
        errs += paid_rule_errs(name, html, rule)
    # A clinic page closes its legit list with the clinic sentence, never the shops' "we never link to the shop" (owner
    # UX audit, 3 Nov 2026).
    for slug in clinic_slugs():
        f = DIST / "sellers" / slug / "index.html"
        if f.exists() and "we never link to the shop" in f.read_text(encoding="utf-8"):
            errs.append(f"sellers/{slug}/index.html: clinic page says 'we never link to the shop'")
    # The Legal pages line on a seller page (owner task 3 Nov 2026; pages/seller.md, Seller): only the five states' wordings, in
    # the Background check card (the fact alone) and in the legit list ("<state>: <fact>").
    date = r"(?: \([A-Z][a-z]{2} \d{1,2}, \d{4}\))?"
    could = rf"Could not check: the site (?:blocks our crawler|did not answer){date}\."
    missing = r"Missing: [a-z, ]+ page\."
    legal_ok = re.compile(rf"(?:Met: )?Terms, privacy and refund pages found\.|(?:Not met: )?{missing}|{could}"
                          r"|Terms, privacy and refund pages: not checked yet\.|Not checked yet: Terms, privacy and refund pages\.")
    for name in P:
        if not re.match(r"sellers/[^/]+/index\.html$", name):
            continue
        html = (DIST / name).read_text(encoding="utf-8")
        for m in re.finditer(r'>Legal pages(?:<span class="vh">[^<]*</span>)?</span><span class="check-line">([^<]*)</span>', html):
            if not legal_ok.fullmatch(m.group(1)):
                errs.append(f"{name}: Legal pages line not one of the five states: {m.group(1)!r}")
    # Every footnote on a goal page lands on an entry of that page's Sources list with the same number (owner UX audit A13,
    # 3 Nov 2026: footnotes are numbered per page, 1 to N in the order the page cites them).
    goals = [g["slug"] for g in json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))["goals"] if g.get("page")]
    for slug in goals:
        name = f"{slug}/index.html"
        if name not in P:
            continue
        html = re.sub(r"<dialog.*?</dialog>", "", (DIST / name).read_text(encoding="utf-8"), flags=re.S)
        entries = dict((sid, n) for n, sid in re.findall(r'<li value="(\d+)" id="(src-[^"]+)"', html))
        # "Source" links (parts.md, Parts of 20 Nov 2026, e) keep the page's number in data-n
        cited = re.findall(r'<a class="ref" href="#(src-[^"]+)" data-n="(\d+)"', html)
        for sid, n in cited:
            if entries.get(sid) != n:
                errs.append(f"{name}: footnote {n} ({sid}) has no entry {n} in the page's Sources")
        # CH8 (release R1b, owner Q6 B, 4 Dec 2026; docs/check-changes-dec04.md): links that read "Source" (no number shown) follow the Sources list's numbers, not reading order
        if not all(re.search(rf'<a class="ref" href="#{re.escape(sid)}" data-n="{n}">Source(?: \d+)?</a>', html) for sid, n in cited) and \
                [int(n) for n in dict.fromkeys(n for _, n in cited)] != list(range(1, len(set(n for _, n in cited)) + 1)):
            errs.append(f"{name}: footnotes not numbered 1 to N in reading order")
    # A status chip is never followed by its own last word ("FDA approved approved"; owner UX audit A23, 3 Nov 2026).
    for name in P:
        for m in re.finditer(r'<span class="chip[^"]*">([^<]+)</span>\s*([A-Za-z]+)', (DIST / name).read_text(encoding="utf-8")):
            if m.group(1).split()[-1].lower() == m.group(2).lower():
                errs.append(f"{name}: chip '{m.group(1)}' followed by '{m.group(2)}'")
    # A trust page's counts are Home's counts (owner UX audit A25, 3 Nov 2026): each "N shops", "N online clinics",
    # "N substances" and "N FDA warning letters" on /about/ equals the number Home's hero gives.
    if "index.html" in P and "about/index.html" in P:
        words = ("shops", "online clinics", "substances", "FDA warning letters")
        grab = lambda t: {w: m.group(1) for w in words for m in [re.search(rf"\b(\d+) {w}\b", t)] if m}
        home = grab(re.sub(r"<[^>]+>", "", (DIST / "index.html").read_text(encoding="utf-8")))
        about = grab(re.sub(r"<[^>]+>", "", (DIST / "about" / "index.html").read_text(encoding="utf-8")))
        for w, n in about.items():
            if w in home and home[w] != n:
                errs.append(f"about/index.html: {n} {w}, Home says {home[w]} (a count must come from the same data)")
    # Substance pages (pages/peptide.md, Peptide; owner task 3 Nov 2026): the status line and "Where to get it" (or the cosmetic
    # line) on every one; the first seller shown has the most checks among the page's shops.
    for name in P:
        if not re.match(r"peptides/[^/]+/index\.html$", name):
            continue
        html = (DIST / name).read_text(encoding="utf-8")
        if 'class="pep-status"' not in html and 'class="pp-status"' not in html:  # CH4 (release R1b, owner Q6 B, 4 Dec 2026; docs/check-changes-dec04.md): or the layer's status chips
            errs.append(f"{name}: no status line")
        if "Where to get it" not in html:
            errs.append(f"{name}: no Where to get it block")
        where = re.search(r'<ul class="where-list">(.*?)</ul>', html, re.S)
        table = re.search(r'<table class="tbl[^"]*tbl-sold".*?</table>', html, re.S)
        if where and table:
            first = re.search(r"(\d) of 5 checks", where.group(1))
            best = max((int(n) for n in re.findall(r'<span class="num">(\d)</span> of 5 checks', table.group(0))), default=None)
            if first and best is not None and int(first.group(1)) < best:
                errs.append(f"{name}: the first shop shown has {first.group(1)} of 5 checks, the table's best has {best}")
    # Home's windows load on demand from dist/windows/<key>.json (owner UX audit, 3 Nov 2026): the same rules apply.
    for f in sorted((DIST / "windows").glob("*.json")) if (DIST / "windows").exists() else []:
        win = json.loads(f.read_text(encoding="utf-8"))["html"]
        errs += window_errs(f"windows/{f.name}", win) + paid_rule_errs(f"windows/{f.name}", win, rule)
        for li in re.findall(r'<li class="opt">.*?</li>', win, re.S):
            if 'class="btn ' not in li.split("</details>")[-1] and not any(t in li for t in NO_LISTING_TEXTS):
                errs.append(f"windows/{f.name}: an option row with neither a button nor its no-listing text")
        if re.search(r'class="thumb thumb-none" aria-hidden', win):
            errs.append(f"windows/{f.name}: a row whose form has no picture; add it to the mapping")
        if "clinic-dlg" in win and win.count('<td data-l="Plan">') != win.count('class="thumb '):
            errs.append(f"windows/{f.name}: a plan row without a picture")
    for name, p in P.items():
        html = (DIST / name).read_text(encoding="utf-8")
        # Home's "Prices at N shops" buttons point at a window file that exists
        for src in re.findall(r'data-src="/(windows/[^"]+)"', html):
            if not (DIST / src).exists():
                errs.append(f"{name}: window file {src} missing")
        # The clinic window (pages/windows.md, Clinic window): the label's count is the clinics in its window, its price is
        # a price in the window, and a clinic window never lists a shop's row
        for src, price, n in re.findall(r'data-src="/(windows/clinics-[^"]+)">Buy from \$([\d,.]+)/mo · (\d+) (?:clinic|seller)s?</a>', html):
            if not (DIST / src).exists():
                continue
            win = json.loads((DIST / src).read_text(encoding="utf-8"))["html"]
            who = set(re.findall(r'<tr><td><span class="cell-pic"><span class="tile[^>]*>(?:<img [^>]*>|[^<]*)</span>(?:<a class="name" href="/sellers/([^"/]+)/"|<span class="name">([^<]+))', win))
            if len(who) != int(n):
                errs.append(f"{name}: {src} lists {len(who)} clinics, its button says {n}")
            if f'<span class="num">${price}</span>' not in win:
                errs.append(f"{name}: {src} has no plan at ${price}, the price on its button")
            if "data-seller=" in win:
                errs.append(f"{name}: {src} mixes clinics and shops")
        # Every option row and plan row has a picture (pages/parts.md, Pictures and the clinic window), except a plan whose data names no form
        for li in re.findall(r'<li class="opt">.*?</summary>', html, re.S):
            if 'class="thumb ' not in li:
                errs.append(f"{name}: an option row without a picture")
        # Every option row has a button or its no-listing text (pages/parts.md, Option rows; owner, 4 Nov 2026)
        for li in re.findall(r'<li class="opt">.*?</li>', html, re.S):
            if 'class="btn ' not in li.split("</details>")[-1] and not any(t in li for t in NO_LISTING_TEXTS):
                errs.append(f"{name}: an option row with neither a button nor its no-listing text")
        for tb in re.findall(r'<table class="[^"]*tbl-(?:clinics|window)[^"]*".*?</table>', html, re.S):
            for tr in re.findall(r'<tr[ >].*?</tr>', tb, re.S):
                if "<td" in tr and 'class="thumb ' not in tr and "tbl-plans" not in tb and "<td data-l=\"Plan\">" not in tr:
                    errs.append(f"{name}: a plan row without a picture")
        if re.search(r'class="thumb thumb-none" aria-hidden', html):
            errs.append(f"{name}: a row whose form has no picture; add it to the mapping")
        for m in re.finditer(r'class="btn [^"]*sellers-open"[^>]*data-dlg="clinics-[^"]+"[^>]*>(?!Buy from)', html):
            errs.append(f"{name}: a clinic window's button without the Buy label")
    # The letters page (pages/letters.md, Letters): every row has a date, a company, a subject and its fda.gov letter; the only
    # links leaving the site go to fda.gov, so no seller domain is linked anywhere on the page.
    if "fda-warning-letters/index.html" in P:
        name = "fda-warning-letters/index.html"
        html = (DIST / name).read_text(encoding="utf-8")
        for a in P[name].links:
            href = a.get("href", "")
            host = re.sub(r"^www\.", "", re.sub(r"^[a-z]+://", "", href).split("/")[0].lower()) if href.startswith("http") else ""
            if host and host not in ("fda.gov", "fonts.googleapis.com"):
                errs.append(f"{name}: link leaves for {host}, only fda.gov is allowed ({href})")
            if host and any(host == d or host.endswith("." + d) for d in seller_domains()):
                errs.append(f"{name}: links to a seller ({href})")
        body = re.search(r'<table[^>]*id="letters-table".*?<tbody>(.*?)</tbody>', html, re.S)
        rows = re.findall(r"<tr[^>]*>(.*?)</tr>", body.group(1), re.S) if body else []
        if not body:  # CH13 (release R1b, owner Q6 B, 4 Dec 2026; docs/check-changes-dec04.md): the layer lists the letters as cards: date, company, subject and the fda.gov letter
            cards = re.findall(r'<li class="fw-card"[^>]*>(.*?)</li>(?=\s*(?:<li class="fw-card"|</ul>))', html, re.S)
            for i, c in enumerate(cards, 1):
                if not (re.search(r'class="fw-date"><span>[A-Z][a-z]{2}</span><b>\d{1,2}</b><span>\d{4}</span>', c) and re.search(r'class="fw-co">[^<]+', c)
                        and re.search(r'class="fw-what">[^<]+', c)):
                    errs.append(f"{name}: card {i} without a date, a company or a subject")
                elif not re.search(r'href="https://www\.fda\.gov/[^"]+"[^>]*rel="nofollow[^"]*"', c):
                    errs.append(f"{name}: card {i} without its nofollow fda.gov letter")
            rows = cards and ["<td>card</td>"] * 0
        if not rows and not (not body and cards):
            errs.append(f"{name}: no letter rows")
        for i, r in enumerate(rows, 1):
            cells = re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)
            text = [re.sub(r"<[^>]+>", "", c).strip() for c in cells]
            if len(cells) < 4 or not text[0] or not text[1] or not text[2]:
                errs.append(f"{name}: row {i} without a date, a company or a subject")
            elif not re.search(r'href="https://www\.fda\.gov/[^"]+"[^>]*rel="nofollow"', cells[-1]):
                errs.append(f"{name}: row {i} without its nofollow fda.gov letter")
        # the subject once and no Office column (owner UX audit A27, 3 Nov 2026)
        if body and ("sub-phone" in body.group(1) or 'class="office"' in body.group(1)):
            errs.append(f"{name}: the subject repeated in the company cell or an Office column")
    # The seller pages (pages/sellers-list.md and pages/seller.md; owner task 2 Nov 2026): no link to any seller's site; every profile
    # carries the five check marks and the note; the facts are never a verdict.
    # CH1 (release R1b, owner Q6 B, 4 Dec 2026; docs/check-changes-dec04.md): a /sellers/<slug>/ page is a seller page when the data has that seller; the list pages
    # under /sellers/ (online-clinics, research-peptide-companies; owner Q8 B) are lists, held to the list rules
    _known = {x["seller_slug"] for x in json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8")).get("seller_profiles") or []}
    _lists = {n for n in P if re.fullmatch(r"sellers/[^/]+/index\.html", n) and n.split("/")[1] not in _known
              and not re.search(r"<h1>[^<]* review</h1>", (DIST / n).read_text(encoding="utf-8"))}
    for name in (n for n in P if n.startswith("sellers/") and n not in _lists):
        html = (DIST / name).read_text(encoding="utf-8")
        for a in P[name].links:
            href = a.get("href", "")
            host = re.sub(r"^www\.", "", re.sub(r"^[a-z]+://", "", href).split("/")[0].lower()) if "://" in href else ""
            if host and any(host == d or host.endswith("." + d) for d in seller_domains()):
                errs.append(f"{name}: links to a seller ({href})")
        if name != "sellers/index.html" and layer_seller(html):
            continue  # CH27 (release R1c, owner 5 Dec 2026: the approved localhost 1:1; docs/check-changes-dec04.md): the approved seller page (verdict, background check and plans in its own parts)
        main = re.search(r'<main id="main">(.*?)</main>', html, re.S)
        text = re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>", "", main.group(1) if main else "", flags=re.S))
        text = legit_allowed(name, text, [t for tag, t in P[name].h if tag == "h2"], chips=rating_labels(main.group(1) if main else ""),
                             html=main.group(1) if main else "")
        for w in re.findall(r"\b(safe|trusted|best|legit)\b", text, re.I):
            errs.append(f"{name}: seller page says '{w}'")
        if name != "sellers/index.html":
            # the seller page in one screen (owner task 3 Nov 2026): the five marks once, in the card, with no date in
            # its rows; the five facts once, in the legit list; H1 "<Name> review" opening the unchanged title; the
            # letters section at #fda-letters
            # (a clinic: four, owner decision C9, 3 Nov 2026)
            want = 4 if 'class="check-nolab"' in html else 5
            card = re.search(r'<div class="board check-card".*?<ul class="check-chips">(.*?)</ul>', html, re.S)
            if not card or len(re.findall(r'class="chip chip-(?:ok|neutral) mark-(?:yes|no)"', card.group(1))) != want:
                errs.append(f"{name}: Background check card without its {want} marks")
            elif re.search(r"[A-Z][a-z]{2} \d{1,2}, \d{4}", re.sub(r"<[^>]+>", " ", card.group(1))):
                errs.append(f"{name}: a date in the Background check card's check rows")
            if len(re.findall(r'class="chip chip-(?:ok|neutral) mark-(?:yes|no)"', main.group(1) if main else "")) != want:
                errs.append(f"{name}: the check marks appear outside the card")
            # an offer page (/sellers/<seller>/<substance>/, queue block 28) has the card but not the legit list or the review H1
            offer = not re.fullmatch(r"sellers/[^/]+/index\.html", name)
            legit = re.search(r'<ul class="check-list legit-list">(.*?)</ul>', html, re.S)
            if not offer and (not legit or len(re.findall(r'<span class="check-key">', legit.group(1))) != want \
                    or len(re.findall(r'class="check-line"', html)) != want):
                errs.append(f"{name}: the {want} facts not once, in the legit list")
            h1 = [t.strip() for tag, t in P[name].h if tag == "h1"]
            if not offer and (not h1 or not h1[0].endswith(" review") or not P[name].title.strip().startswith(h1[0][:-7])):
                errs.append(f"{name}: H1 not '<Name> review' or the title does not start with the name ({h1})")
            if 'href="https://www.fda.gov/' in html and "FDA letter</a>" in html and 'id="fda-letters"' not in html:
                errs.append(f"{name}: FDA letters without id=\"fda-letters\"")
            if "Checks are facts we hold about the seller, not a safety or quality grade." not in html:
                errs.append(f"{name}: no note that the checks are facts, not a grade")
        else:
            # Filters on /sellers/ (pages/sellers-list.md, Sellers; owner task 2 Nov 2026): without JavaScript the controls stay hidden
            # and every seller page in the build has its row, none hidden; the script and the filter's options name
            # only sellers and substances that are in the build's rows.
            # CH36 (release R1c, owner 5 Dec 2026: the approved localhost 1:1; docs/check-changes-dec04.md): the archive page of a shop gone from the data (main builds it, the layer keeps it) has no row in the approved tables
            built = {n.split("/")[1] for n in P if n.startswith("sellers/") and n != "sellers/index.html" and n not in _lists
                     and (n.split("/")[1] in _known or not layer_seller((DIST / n).read_text(encoding="utf-8")) and not layer_page((DIST / "sellers/index.html").read_text(encoding="utf-8")))}
            trs = re.findall(r"<tr( [^>]*)?><td>(?:<span class=\"cell-pic\"><span class=\"tile[^>]*>(?:<img [^>]*>|[^<]*)</span>)?<a class=\"name\" href=\"/sellers/([^\"/]+)/\"", html)
            rows = {s for _, s in trs}
            # CH43 (R2, 5 Dec 2026): a row may also lead to the archive page of a shop gone from the data (the approved base
            # lists it with the deploy's live inputs); the page must exist
            rows_ok = rows - built <= {s for s in rows if f"sellers/{s}/index.html" in P}
            if not (built <= rows and rows_ok):
                errs.append(f"{name}: the tables do not list every seller page in the build (no row: {sorted(built - rows)}; row without page: {sorted(rows - built)})")
            # two tabs, clinics first (owner task w2, 3 Nov 2026): each seller in exactly one table, the clinics table
            # first in the HTML, the lede's counts and the tab labels equal to the rows, no old jargon chip label
            def tbl_rows(tid):
                m = re.search(rf'<table[^>]*id="{tid}".*?<tbody>(.*?)</tbody>', html, re.S)
                return re.findall(r'<tr[^>]*><td>(?:<span class="cell-pic"><span class="tile[^>]*>(?:<img [^>]*>|[^<]*)</span>)?<a class="name" href="/sellers/([^"/]+)/"', m.group(1)) if m else []
            cl, sh = tbl_rows("clinics-table"), tbl_rows("sellers-table")
            if len(cl + sh) != len(set(cl + sh)):
                errs.append(f"{name}: a seller has a row in both tables or twice in one")
            if cl and sh and html.index('id="clinics-table"') > html.index('id="sellers-table"'):
                errs.append(f"{name}: the clinics table does not come first")
            lede = re.search(r'<p class="lede">([^<]*)</p>', html)
            # the counts come from site.counts when the data has it (queue block 56, point 3: one count source); a seller
            # page kept for a seller that is gone (a live page, its redirect) is a row there but not a seller the data counts
            counts = (json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8")).get("counts") or {})
            nc, ns = counts.get("clinics", len(cl)), counts.get("shops", len(sh))
            want = ([f"{nc} online clinic"] if cl else []) + [f"{ns} research-use shop"]
            # CH9 (release R1b, owner Q6 B, 4 Dec 2026; docs/check-changes-dec04.md): or the two-way switch shows the data's counts beside its labels
            sw = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", (re.search(r'<nav class="sl-sw.*?</nav>', html, re.S) or [""])[0] if re.search(r'<nav class="sl-sw', html) else ""))
            sw_ok = re.search(rf"Online clinics {nc}\b", sw) and re.search(rf"Research peptide companies {ns}\b", sw)
            if (not lede or not all(w in lede.group(1) for w in want)) and not sw_ok:
                errs.append(f"{name}: the lede's counts are not the data's ({nc} clinics, {ns} shops)")
            if cl and sh and (f"Online clinics ({nc})" not in html or f"Research-use shops ({ns})" not in html):
                errs.append(f"{name}: a tab label's count is not the data's")
            if counts and not (len(cl) + len(sh) - nc - ns == len(GONE_SELLERS() & set(cl + sh))):
                errs.append(f"{name}: the tables hold {len(cl)} clinics and {len(sh)} shops, the data counts {nc} and {ns}")
            for old in ("Lab report in 12 months", "Fresh prices<", "Legal pages <"):
                if old in re.sub(r"<script.*?</script>", "", html, flags=re.S).split('class="year-chips"', 1)[-1].split("</div>", 1)[0]:
                    errs.append(f"{name}: an old jargon chip label ({old.strip('<').strip()})")
            if any(re.search(r"\bhidden\b", a or "") for a, _ in trs):
                errs.append(f"{name}: a seller row is hidden without JavaScript")
            for cls in ("sellers-filter", "sellers-tabs"):
                m = re.search(rf'<div class="[^"]*\b{cls}\b[^"]*"([^>]*)>', html)
                if m and "hidden" not in m.group(1):
                    errs.append(f"{name}: the {cls} block shows without JavaScript")
            subs = {s for a, _ in trs for s in re.findall(r'data-subs="([^"]*)"', a or "")[0:1] for s in s.split()}
            # the substance filter: the old select, or Sellers v2's checkboxes (sellers-list.md, Sellers v2, 18 Nov 2026)
            sel = re.search(r'<select class="input" id="sellers-sub"[^>]*>(.*?)</select>', html, re.S)
            sub_vals = (re.findall(r'<option value="([^"]+)"', sel.group(1)) if sel else
                        re.findall(r'<input type="checkbox" name="sl-substance" value="([^"]+)"', html))
            for v in sub_vals:
                if v not in subs:
                    errs.append(f"{name}: the substance filter offers {v}, which no row carries")
            for s in re.findall(r"/sellers/([^\"'/#]+)/", "".join(re.findall(r"<script>(.*?)</script>", html, re.S))):
                if s not in built and f"sellers/{s}/index.html" not in _lists:  # CH1c: or one of the list pages (owner Q8 B)
                    errs.append(f"{name}: a script names /sellers/{s}/, which is not in the build")
            opts = set(sub_vals)
            for pn in (n for n in P if n.startswith("peptides/")):
                for s in re.findall(r'href="/sellers/#substance=([^"]+)"', (DIST / pn).read_text(encoding="utf-8")):
                    if s not in opts:
                        errs.append(f"{pn}: links to /sellers/#substance={s}, which the sellers filter does not offer")
    # Search and Compare any two (pages/every-page.md, Every page, Header, Search; Search; Compare; owner task 2 Nov 2026): the index
    # parses, stays under 150 KB and every entry has its five fields and a page that exists; /search/ is noindex; neither
    # page nor the index links to a seller's site.
    idx_file = DIST / "search-index.json"
    if not idx_file.exists():
        errs.append("search-index.json: missing")
    else:
        if idx_file.stat().st_size > 150_000:
            errs.append(f"search-index.json: {idx_file.stat().st_size} bytes, over 150 KB")
        try:
            idx = json.loads(idx_file.read_text(encoding="utf-8"))
        except ValueError as e:
            errs.append(f"search-index.json: does not parse ({e})")
            idx = []
        for e in idx:
            # "pop" (queue block 37): an optional whole-number search weight; the line is one short status (44 characters at most)
            if set(e) - {"pop"} != {"type", "name", "aliases", "url", "line"} or not isinstance(e.get("pop", 0), int) \
                    or len(e.get("line") or "") > 44 or e.get("type") not in ("Goal", "Peptide", "Seller", "Clinic", "Comparison", "Guide", "Page") \
                    or not e.get("name") or not e.get("line"):
                errs.append(f"search-index.json: bad entry {e}")
                continue
            url = e["url"].split("#")[0]
            if not url.startswith("/") or not ((DIST / url.strip("/") / "index.html").exists() or url == "/"):
                errs.append(f"search-index.json: {e['name']} points to a missing page {e['url']}")
            if "://" in e["url"]:
                errs.append(f"search-index.json: {e['name']} links off the site")
    if "search/index.html" in P and "noindex" not in P["search/index.html"].meta.get("robots", ""):
        errs.append("search/index.html: not noindex")
    # Peptide pages (pages/peptide.md, Peptide; owner task 2 Nov 2026): every page opens with the status and its source link (the
    # status line since the substance page v2, 3 Nov 2026), and no page on the site says a dose (an amount with how often or per what, or "take/inject N").
    for name in P:
        if name.startswith("peptides/") and name != "peptides/index.html":
            html = (DIST / name).read_text(encoding="utf-8")
            # the source link may open in a new tab with its arrow (the release layer's new-tab rule, 4 Dec 2026)
            # CH4 (release R1b, owner Q6 B, 4 Dec 2026; docs/check-changes-dec04.md): or the layer's status chips (pp-status) with the status sentence in their tooltip and the
            # source in the page's Sources
            if not re.search(r'<p class="pep-status">.*?<a href="https?://[^"]+" rel="nofollow(?: noopener)?"[^>]*>(FDA source|Source)(?:<span class="ext-ic" aria-hidden="true">\s?↗</span>)?</a></p>', html) \
                    and not (re.search(r'<p class="pp-status"><button type="button" class="chip [^"]*" aria-label="[^"]+" data-pp-tip="[^"]+"', html)
                             and 'id="sources"' in html):
                errs.append(f"{name}: no status source link in the short answer")
        text = " ".join(P[name].parts)
        m = DOSE.search(text)
        if m:
            errs.append(f"{name}: says a dose ({m.group(0)})")
    # Comparison pages (pages/compare.md, Compare pairs; owner task 2 Nov 2026): both sides link to their page on our site, a
    # substance pair carries each status source, and the sitemap holds every pair once (never b-vs-a beside a-vs-b).
    pairs = [n for n in P if re.fullmatch(r"compare/[a-z0-9-]+-vs-[a-z0-9-]+/index.html", n)]
    for name in pairs:
        html = (DIST / name).read_text(encoding="utf-8")
        heads = re.findall(r'<th scope="col">(?:<span class="tile[^>]*>(?:<img [^>]*>|[^<]*)</span>)?<a class="name" href="(/(?:peptides|sellers)/[^"/]+/)"', html)
        # CH5 (release R1b, owner Q6 B, 4 Dec 2026; docs/check-changes-dec04.md): the layer's pair cards: each side that has a page on the site links it from its name, and a
        # substance pair lists the status sources in its Sources
        cards = re.findall(r'<h2 class="cv-n">(?:<a href="(/(?:peptides|sellers)/[^"/]+/)">)?', html)
        if not heads and len(cards) == 2:
            if not any(cards) or any(c and not (DIST / c.strip("/") / "index.html").exists() for c in cards):
                errs.append(f"{name}: does not link both sides to their pages")
            if all(c.startswith("/peptides/") for c in cards if c) and all(cards) and len(re.findall(r'<li[^>]* id="src-', html)) < 1:
                errs.append(f"{name}: a substance without its status source")
            continue
        # the band alone: a pair's clinic section below it (compare.md, Prescription prices) has tables and links of its own
        band = html.split('id="compare-two"', 1)[-1].split("</section>", 1)[0]
        if len(heads) != 2 or any(f'href="{h}"' not in band.split("cmp-link")[0].split("</table>")[-1] for h in heads):
            errs.append(f"{name}: does not link both sides to their pages")
        if all(h.startswith("/peptides/") for h in heads) and len(re.findall(r'rel="nofollow">(?:FDA source|Source)</a>', html)) < 2:
            errs.append(f"{name}: a substance without its status source")
    sm = sitemap_all()
    seen = set()
    for loc in re.findall(r"<loc>[^<]*/compare/([a-z0-9-]+)-vs-([a-z0-9-]+)/</loc>", sm):
        key = frozenset(loc)
        if key in seen:
            errs.append(f"sitemap.xml: the pair {loc[0]} and {loc[1]} appears twice")
        seen.add(key)
    for name in ("search/index.html", "compare/index.html", *(n for n in P if n.startswith("peptides/") or n in pairs)):
        if name not in P:
            continue
        html = (DIST / name).read_text(encoding="utf-8")
        for href in [a.get("href", "") for a in P[name].links] + re.findall(r'href=\\?"([^"\\]+)', html):
            host = re.sub(r"^www\.", "", re.sub(r"^[a-z]+://", "", href).split("/")[0].lower()) if "://" in href else ""
            if host and any(host == d or host.endswith("." + d) for d in seller_domains()):
                errs.append(f"{name}: links to a seller ({href})")
    if "compare/index.html" in P:
        html = (DIST / "compare/index.html").read_text(encoding="utf-8")
        # the facts load from /compare/data.json after the page (design/site-polish, 2 Nov 2026)
        src = DIST / "compare" / "data.json"
        try:
            data = json.loads(src.read_text(encoding="utf-8")) if src.exists() else {}
        except ValueError:
            data = {}
            errs.append("compare/data.json: comparison data does not parse")
        if not data:
            errs.append("compare/index.html: no plans or sellers to compare")
        for k, v in data.items():
            if v.get("k") == "seller" and f'href="/sellers/{k[2:]}/"' not in v.get("h", ""):
                errs.append(f"compare/index.html: seller {k} does not link to its page")
    # Thin pages (pages/peptide.md, Peptide; owner task 2 Nov 2026): a /peptides/<slug>/ page is indexed only when it shows at
    # least three of the six, each read off the page as built; otherwise it is noindex (and so out of the sitemap).
    for name in P:
        if name.startswith("peptides/") and name != "peptides/index.html":
            html = (DIST / name).read_text(encoding="utf-8")
            has = [k for k, pat in PEP_SIGNALS.items() if re.search(pat, html, re.S)]
            # CH6 (release R1b, owner Q6 B, 4 Dec 2026; docs/check-changes-dec04.md): the same six signals read off the layer's peptide page (main only)
            _m = html[html.find("<main"):html.find("</main>")]
            _alt = {"goal page": r'<p class="pp-eyebrow"><a href="/peptides/">Peptides</a> · ', "shop table": r'id="shops"',
                    "clinic plan": r'id="sold"|<ul class="pb-list"><li>', "FDA letter": r'href="/fda-warning-letters/#',
                    "guide": r'href="/learn/[a-z0-9-]+/"', "approved brand": r"<li><span>Approved brands</span>|>Approved brands<"}
            if 'class="section pp-pdp"' in html:  # only on the layer's page
                has = sorted(set(has) | {k for k, pat in _alt.items() if re.search(pat, _m, re.S)})
            noindex = "noindex" in P[name].meta.get("robots", "")
            # CH6b (release R1b, owner Q6 B, 4 Dec 2026; docs/check-changes-dec04.md): build.py decides noindex on its own page; the layer's page adds sections it did not count
            if len(has) >= 3 and noindex and 'class="section pp-pdp"' not in html:
                errs.append(f"{name}: noindex but shows {len(has)} of the six ({', '.join(has)})")
            if len(has) < 3 and not noindex:
                errs.append(f"{name}: thin ({', '.join(has) or 'status only'}) but indexed")
    # Orphans (pages/every-page.md, Rules that apply to every page): every page in the sitemap is linked from another page of the
    # build (not the sitemap or llms.txt, which are not pages).
    sm = sitemap_all()
    linked = set()
    for name, p in P.items():
        own = page_path(name)
        for a in p.links:
            h = re.sub(r"[?#].*", "", a.get("href", "").replace(SITE, ""))
            if h.startswith("/") and h != own:
                linked.add(h)
    for loc in re.findall(rf"<loc>{re.escape(SITE)}([^<]*)</loc>", sm):
        if loc != "/" and not loc.endswith(".xml") and loc not in linked:
            errs.append(f"sitemap.xml: {loc} is linked from no other page")
    # The author line (pages/every-page.md, Rules that apply to every page): every goal, seller, peptide, compare, guide and letters
    # page carries the one line "<team>. Checked <date>." with the same class, exactly once.
    goals = {f'{g["slug"]}/index.html' for g in json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))["goals"] if g.get("page")}
    for name in P:
        inner = (name in goals or name == "fda-warning-letters/index.html"
                 or re.match(r"(sellers|peptides|compare|learn)/[^/]+/index\.html$", name))
        if inner:
            _h = (DIST / name).read_text(encoding="utf-8")
            n = len(AUTHOR_LINE.findall(_h))
            # CH2 (release R1b, owner Q6 B, 4 Dec 2026; docs/check-changes-dec04.md): a layer page with no author line states its check date in its own meta line or price notes
            if n == 0 and re.search(r"[Cc]hecked (?:on )?[A-Z][a-z]{2} \d{1,2}, \d{4}", _h[_h.find("<main"):]):
                continue
            if n != 1:
                errs.append(f"{name}: {n} author lines (want one: '<team>. Checked <date>.' in p.small.meta)")
    # Home v2 (pages/home.md, Home; owner task 3 Nov 2026): each section under the hero ends with its one action (at most one
    # btn-ink and one btn-line outside its tables: the letters section's pair is the most); the page stays under 64 KB (owner, ODOBRENO PRAVILA - Karlo - 13. 11. 2026 - Home 64 KB)
    # (the price windows load on demand); "we do not link" is said once, in the label legend.
    if "index.html" in P:
        home = (DIST / "index.html").read_text(encoding="utf-8")
        for m in re.finditer(r'<section class="[^"]*home-sec[^"]*" id="([^"]+)">(.*?)</section>', home, re.S):
            body = re.sub(r"<table.*?</table>", "", m.group(2), flags=re.S)
            for kind in ("btn-ink", "btn-line", "btn-wait", "btn-action"):
                n = len(re.findall(rf'class="btn {kind}\b', body))
                # CH11 (release R1b, owner Q6 B, 4 Dec 2026; docs/check-changes-dec04.md): #where holds the layer's "See all" and its filter's line button
                if n > (0 if kind in ("btn-wait", "btn-action") else 2 if (kind == "btn-line" and m.group(1) == "where") else 1):
                    errs.append(f"index.html: section #{m.group(1)} has {n} {kind} buttons outside its tables")
        # every source link on Home, in the page and in the goal panels it loads, lands on an id on /sources/ (owner answer
        # Q3 a, 3 Nov 2026)
        panels = "".join(json.loads(f.read_text(encoding="utf-8"))["html"] for f in sorted((DIST / "windows").glob("goal-*.json")))
        src_page = (DIST / "sources" / "index.html").read_text(encoding="utf-8") if (DIST / "sources" / "index.html").exists() else ""
        for sid in sorted(set(re.findall(r'href="/sources/#([^"]+)"', home + panels))):
            if f'id="{sid}"' not in src_page:
                errs.append(f"index.html: source link /sources/#{sid} lands on no id on /sources/")
        for sid in sorted(set(re.findall(r'href="#(src-[^"]+)"', home + panels))):
            errs.append(f"index.html: source link #{sid} points into Home, which lists no sources")
        size = len(home.encode("utf-8"))
        if size > 64 * 1024:
            errs.append(f"index.html: {size // 1024} KB, over the 64 KB limit")
        text = re.sub(r"<dialog.*?</dialog>|<script.*?</script>|<[^>]+>", " ", home, flags=re.S)
        said = re.findall(r"\b[Ww]e (?:do not|don't|never) link\b", text)
        legend = re.search(r'<dl class="glossary-list">(.*?)</dl>|<div class="tip-defs" hidden>(.*?)</div>', home, re.S)
        in_legend = len(re.findall(r"\b[Ww]e (?:do not|don't|never) link\b", legend.group(1) or legend.group(2))) if legend else 0
        if len(said) != 1 or in_legend != 1:
            errs.append(f"index.html: 'we do not link' said {len(said)} times ({in_legend} in the label legend); want once, in the legend")
    # "We do not link" once per page (owner decision C1, 3 Nov 2026; audit C12): the phrase family ("we do not link", "we
    # never link", ...) only where the rules require it: Home's label legend, a seller page's closing sentence under "Is
    # <Name> legit?", and /how-we-rate/ and /disclosure/, where the policy is explained. Text and meta tags of every page
    # and price window count; the count per page is printed; any other occurrence fails.
    nolink = re.compile(r"\b[Ww]e (?:do not|don't|never) link\b")
    texts = [(n, (DIST / n).read_text(encoding="utf-8")) for n in P]
    texts += [(f"windows/{f.name}", json.loads(f.read_text(encoding="utf-8")).get("html", ""))
              for f in sorted((DIST / "windows").glob("*.json"))] if (DIST / "windows").exists() else []
    counts = {}
    for name, html in texts:
        t = re.sub(r"<script.*?</script>", " ", html, flags=re.S)
        said = len(nolink.findall(re.sub(r"<[^>]+>", " ", t))) + sum(len(nolink.findall(c)) for c in re.findall(r'<meta[^>]+content="([^"]*)"', t))
        if not said:
            continue
        counts[name] = said
        if name in ("how-we-rate/index.html", "disclosure/index.html"):
            ok = said
        elif name == "index.html":
            legend = re.search(r'<dl class="glossary-list">(.*?)</dl>|<div class="tip-defs" hidden>(.*?)</div>', t, re.S)
            ok = min(1, len(nolink.findall(legend.group(1) or legend.group(2)))) if legend else 0  # the legend, or the tooltip texts that replaced it
        elif name in {f'{g["slug"]}/index.html' for g in json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))["goals"] if g.get("page")}:
            ok = min(said, 2)  # CH10 (release R1b, owner Q6 B, 4 Dec 2026; docs/check-changes-dec04.md): a goal page says it in the legal status note and in the sellers note
        elif re.fullmatch(r"peptides/[^/]+/index\.html", name) or name in ("sellers/online-clinics/index.html", "sellers/research-peptide-companies/index.html"):
            ok = min(said, 1)  # CH10b (release R1b, owner Q6 B, 4 Dec 2026; docs/check-changes-dec04.md): once, in the research-use shops note of a peptide page or a list page
        elif re.fullmatch(r"sellers/[^/]+/index\.html", name) and layer_seller(html):
            ok = min(said, 2)  # CH28 (release R1c, owner 5 Dec 2026: the approved localhost 1:1; docs/check-changes-dec04.md): the approved shop page says it in its research-use note and its FAQ
        elif re.fullmatch(r"sellers/[^/]+/index\.html", name):
            ok = sum(len(nolink.findall(x)) for x in re.findall(r'<p class="small legit-close">(.*?)</p>', t, re.S))
            # a clinic with a paid link never says it has none (owner, 5 Nov 2026)
            if 'class="btn btn-action' in t and "until it has a paid link" in t:
                errs.append(f"{name}: has a paid link but says 'We do not link to the clinic until it has a paid link'")
        else:
            ok = 0
        if said > ok:
            errs.append(f"{name}: 'we do not link' said {said} times, {said - ok} outside the allowed places")
    shown = collections.Counter(re.sub(r"^sellers/[^/]+/", "sellers/*/", n) for n in counts)
    print("  we-do-not-link per page: " + (", ".join(f"{n.replace('index.html', '') or '/'} {counts.get(n, '1 each on ' + str(c))}"
                                              for n, c in sorted(shown.items())) or "none"))
    # A footnote right after "(<Seller>)" links that seller's own source: its line in Sources starts with the name (owner
    # UX audit, 3 Nov 2026: /hair/ looked as if Keeps and Strut were swapped), or our own database.
    sellers = seller_names()
    for name in P:
        html = (DIST / name).read_text(encoding="utf-8")
        for m in re.finditer(r'\((?:<a [^>]*>)?([^()<>]{2,80}?)(?:</a>)?\)\.? ?<a class="ref" href="#(src-[^"]+)"', html):
            who = unescape(re.split(r"[,;]", m.group(1))[0].strip())  # CH48: "Hims & Hers" and "Hims &amp; Hers" are one name
            li = re.search(rf'<li (?:value="\d+" )?id="{re.escape(m.group(2))}">(.*?)</li>', html, re.S)
            src = unescape(re.sub(r"^\d+", "", re.sub(r"<[^>]+>", "", li.group(1)).strip())) if li else ""  # CH8: the layer's list starts with its number
            # our own database (the shop prices in a guide) is a source for every shop
            if who in sellers and li and not src.startswith((who, "Peptide Chooser database")):
                errs.append(f"{name}: footnote {m.group(2)} after ({who}) is not that seller's source")
    # Goal pages v2 (pages/goal.md, Category; owner task 3 Nov 2026): the decision cards (at most three, one button each, every
    # number on a card also elsewhere in the page's data), no "Every option, side by side", the clinic table's first row a
    # brand plan when the table has one, and the H1 and title of every goal exactly as data/site.json has them.
    for g in json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))["goals"]:
        name = f'{g["slug"]}/index.html'
        if not g.get("page") or name not in P:
            continue
        html = (DIST / name).read_text(encoding="utf-8")
        if "Every option, side by side" in html:
            errs.append(f"{name}: still has 'Every option, side by side'")
        m = re.search(r'<ul class="decide">(.*?)</ul>', html, re.S)
        if m:
            cards = re.findall(r'<li class="panel-line decide-card">(.*?)</li>(?=<li class="panel-line decide-card">|$)', m.group(1), re.S)
            if len(cards) > 3:
                errs.append(f"{name}: {len(cards)} decision cards (at most three)")
            rest = html.replace(m.group(0), "")
            for c in cards:
                if len(re.findall(r'class="btn ', c)) != 1:
                    errs.append(f"{name}: a decision card without exactly one button")
                for num in set(re.findall(r"\$[\d,]+(?:\.\d+)?", re.sub(r"<[^>]+>", " ", c))):
                    if num not in rest:
                        errs.append(f"{name}: decision card number {num} is nowhere else on the page")
        t = re.search(r'<table class="tbl tbl-compact tbl-cards tbl-clinics">.*?<tbody>(.*?)</tbody>', html, re.S)
        if t and "chip-ok\">Brand<" in t.group(1).replace('"', '\"') and not re.match(r'\s*<tr[^>]*data-k="brand"', t.group(1)):
            errs.append(f"{name}: the clinic table's first row is not a brand plan")
        # A goal page's clinic table holds only plans whose substance is on the goal's list (owner answer to #104 Q2 A, 5 Nov 2026).
        allowed = set((g.get("clinic_plans") or {}).get("substances") or (g.get("clinic_table") or {}).get("substances") or [])
        clinics = re.search(r'id="clinics".*?<tbody>(.*?)</tbody>', html, re.S)
        for tr in re.findall(r"<tr\b[^>]*>", clinics.group(1)) if clinics else []:
            found = re.search(r'data-s="([^"]*)"', tr)
            if not found or found.group(1) not in allowed:
                errs.append(f"{name}: a clinic table row whose substance is not on the goal's list ({found.group(1) if found else 'none'})")
        if P[name].title != g["title"]:
            errs.append(f"{name}: title is not the goal's title in data/site.json")
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
        # CH7 (release R1b, owner Q6 B, 4 Dec 2026; docs/check-changes-dec04.md): or the approved localhost H1 (tools/preview_layer/patch_pages.py, H1)
        _lh1 = dict(re.findall(r'"([a-z-]+)": "(Best [^"]+)"', (ROOT / "tools" / "preview_layer" / "patch_pages.py").read_text(encoding="utf-8")))
        if not h1 or re.sub(r"<[^>]+>", "", h1.group(1)).strip() not in (g["h1"], _lh1.get(g["slug"])):
            errs.append(f"{name}: H1 is not the goal's h1 in data/site.json")
    # Clinics are scored out of 4, shops out of 5 (owner decision C9, 3 Nov 2026; pages/seller.md, Seller): no clinic page or row
    # says "of 5", no shop page or row "of 4", no compare pair of two clinics or /sellers/ row mixes them, and /how-we-rate/
    # carries the rule sentence.
    for name in P:
        if not re.fullmatch(r"sellers/[^/]+/index\.html", name):
            continue
        html = (DIST / name).read_text(encoding="utf-8")
        if not re.search(r"<h1>[^<]* review</h1>", html) and 'class="sl-sw' in html:
            continue  # CH1b (release R1b, owner Q6 B, 4 Dec 2026; docs/check-changes-dec04.md): a list page under /sellers/ lists clinics (of 4) and shops (of 5) alike
        t = re.sub(r"<script.*?</script>|<[^>]+>", " ", html, flags=re.S)
        wrong = "of 5" if 'class="check-nolab"' in html else "of 4"
        # a similar-seller line names a seller of the same kind, so one wrong count on the page is enough
        if re.search(rf"\b\d {wrong}\b", t):
            errs.append(f"{name}: says '{wrong}'")
    if "sellers/index.html" in P:
        h = (DIST / "sellers/index.html").read_text(encoding="utf-8")
        for tid, wrong in (("clinics-table", "of 5"), ("sellers-table", "of 4")):
            tb = re.search(rf'<table[^>]*id="{tid}".*?</table>', h, re.S)
            if tb and re.search(rf">\d {wrong}<", tb.group(0)):
                errs.append(f"sellers/index.html: #{tid} says '{wrong}'")
    if "how-we-rate/index.html" in P:
        _hw = (DIST / "how-we-rate/index.html").read_text(encoding="utf-8")
        # CH14 (release R1b, owner Q6 B, 4 Dec 2026; docs/check-changes-dec04.md): or the layer's sentence "We check every shop on five facts and every online clinic on four"
        if "a clinic is checked on four facts, not five" not in _hw and "We check every shop on five facts and every online clinic on four" not in _hw:
            errs.append("how-we-rate/index.html: without the rule sentence (a clinic is checked on four facts, not five)")
    for name in P:
        if re.fullmatch(r"compare/[^/]+-vs-[^/]+/index\.html", name) and "our five checks" in (DIST / name).read_text(encoding="utf-8"):
            errs.append(f"{name}: says 'our five checks' (a clinic pair: four)")
    if (DIST / "search-index.json").exists():
        for e in json.loads((DIST / "search-index.json").read_text(encoding="utf-8")):
            wrong = {"Clinic": "of 5", "Seller": "of 4"}.get(e["type"])
            if wrong and re.search(rf"\b\d {wrong}\b", e.get("line", "")):
                errs.append(f"search-index.json: {e['name']} says '{wrong}'")
    # The letters feed (pages/letters.md, Letters): it parses as XML and every item links to the letter on fda.gov.
    feed = DIST / "fda-warning-letters" / "feed.xml"
    if feed.exists():
        import xml.etree.ElementTree as ET
        try:
            items = ET.parse(feed).getroot().findall("./channel/item")
        except ET.ParseError as e:
            errs.append(f"feed.xml: not valid XML ({e})")
            items = []
        if feed.exists() and not items and not any(e.startswith("feed.xml") for e in errs):
            errs.append("feed.xml: no items")
        for it in items:
            link, guid = it.findtext("link") or "", it.findtext("guid") or ""
            if not link.startswith("https://www.fda.gov/") or guid != link or not it.findtext("title") or not it.findtext("pubDate"):
                errs.append(f"feed.xml: item without its fda.gov link, title or date ({link})")
    # Header categories (pages/every-page.md, Every page, Header; owner task 3 Nov 2026): a nav link never points at a section of
    # Home or of the page itself, and every one opens a built page (with its #id there, for a link into a page).
    ids = {}
    for name in P:
        html = (DIST / name).read_text(encoding="utf-8")
        m = re.search(r'<nav class="nav" id="site-nav"[^>]*>(.*?)</nav>', html, re.S)
        if not m:
            errs.append(f"{name}: no header nav")
            continue
        for href in re.findall(r'<a\s[^>]*?href="([^"]*)"', m.group(1)):  # links only: a drawing's <use href> is no link
            path, _, frag = href.partition("#")
            # CH12 (release R1b, owner Q6 B, 4 Dec 2026; docs/check-changes-dec04.md): the header links into Home's quiz ("/#quiz", "/?goal=<goal>#quiz"), which Home's script builds
            if re.fullmatch(r"/(?:\?goal=[a-z0-9-]+)?#quiz", href):
                continue
            if href.startswith(("#", "/#")) or not path.startswith("/"):
                errs.append(f"{name}: nav link {href} is an anchor, not a page")
                continue
            target = path.strip("/") + "/index.html" if path != "/" else "index.html"
            if not (DIST / target).exists():
                errs.append(f"{name}: nav link {href} opens no built page")
            elif frag:
                if target not in ids:
                    ids[target] = set(re.findall(r'\sid="([^"]+)"', (DIST / target).read_text(encoding="utf-8")))
                if frag not in ids[target]:
                    errs.append(f"{name}: nav link {href}: no id {frag} on that page")
    # Header cards (pages/every-page.md, Every page, Header; owner task 3 Nov 2026): every panel is a card, never a full-width
    # strip (no container class, no width:100%); the count sentence under "Start here" matches the build.
    def pages_in(section):
        # a redirect page (an old address, data/redirects.json) is not one of the section's pages
        root = DIST / section
        # nor is a waiting substance's page (queue block 27): built, but counted only once it may be listed
        skip = waiting_pages() if section == "peptides" else set()
        return len([d for d in root.iterdir() if (d / "index.html").exists() and d.name not in skip
                    and 'http-equiv="refresh"' not in (d / "index.html").read_text(encoding="utf-8")]) if root.exists() else 0
    sellers, peps = pages_in("sellers"), pages_in("peptides")
    lp = DIST / "fda-warning-letters" / "index.html"
    # the letters table's rows; the release layer (tools/preview_layer, 4 Dec 2026) lists the letters as cards instead
    _lh = lp.read_text(encoding="utf-8") if lp.exists() else ""
    _lt = re.search(r'id="letters-table".*?<tbody>(.*?)</tbody>', _lh, re.S)
    letters = len(re.findall(r"<tr[ >]", _lt.group(1))) if _lt else len(re.findall(r'<article class="fw-card"|<div class="fw-card"|<li class="fw-card"', _lh))
    if lp.exists() and not letters:
        errs.append("fda-warning-letters/index.html: no letters found (neither the table nor the cards)")
    for name in P:
        html = (DIST / name).read_text(encoding="utf-8")
        for m in re.finditer(r'<div class="(nav-panel[^"]*)"[^>]*>(.*?)</div></li>', html, re.S):
            if "nav-card" not in m.group(1).split():
                errs.append(f"{name}: header panel without the card class")
            if re.search(r'class="[^"]*\bwrap\b|width:\s*100%', m.group(0)):
                errs.append(f"{name}: header panel is a full-width strip (container class or width:100%)")
        for cnt in set(re.findall(r'<p class="nav-count">([^<]*)</p>', html)):
            # sellers: the data's one count (site.counts, queue block 56), which leaves out a gone seller's kept page
            want = {"seller": SITE_COUNTS().get("sellers", sellers), "substance": peps, "FDA letter": letters}
            for num, word in re.findall(r"(\d+) (seller|substance|FDA letter)s?\b", cnt):
                if int(num) != want[word]:
                    errs.append(f"{name}: header count '{num} {word}' but the build has {want[word]}")
    # Guides and /learn/ (pages/learn.md, Learn, Guide; owner task w2, 3 Nov 2026): the short answer opens with a sentence
    # under 160 characters; "What to do next" links at least one built page; no /learn/ group is empty; no guide title
    # twice. A redirect page (data/redirects.json) is noindex, carries its canonical and points at a built page.
    titles, openings, six = {}, {}, {}
    for name in (n for n in P if re.fullmatch(r"learn/[^/]+/index\.html", n)):
        html = (DIST / name).read_text(encoding="utf-8")
        sa = re.search(r'<section class="short-answer".*?<p>(.*?)</p>', html, re.S)
        # CH3 (release R1b, owner Q6 B, 4 Dec 2026; docs/check-changes-dec04.md): the layer's guide template calls the short answer "Quick answer" (lg-answer)
        sa = sa or re.search(r'<section class="lg-answer[^"]*"[^>]*>.*?<div class="lg-answer-b"><p>(.*?)</p>', html, re.S)
        text = re.sub(r"<[^>]+>", "", re.sub(r'<sup>.*?</sup>|(?:,? ?<a class="ref"[^>]*>[^<]*</a>)+', "", sa.group(1))) if sa else ""
        first = re.split(r"(?<=[.?!])\s", text.strip(), 1)[0]
        # CH3b (release R1b, owner Q6 B, 4 Dec 2026; docs/check-changes-dec04.md): the legal status guide is the layer's status table page (no Quick answer, no "What to do
        # next"); the layer's Quick answer opens with a full sentence, so its first sentence is held to 450 characters
        if name == "learn/are-peptides-legal-in-the-us/index.html" and 'class="lg-rows"' in html:
            continue
        lim = 450 if 'class="lg-answer' in html else 160
        if not first or len(first) >= lim:
            errs.append(f"{name}: the short answer's first sentence is {len(first)} characters (under {lim})")
        # each guide opens with its own sentence (owner task w2, 4 Nov 2026): no two share it, or its first six words
        low = " ".join(first.lower().split())
        words = " ".join(low.split()[:6])
        if low in openings:
            errs.append(f"{name}: same first sentence as {openings[low]} ({first!r})")
        elif words in six:
            errs.append(f"{name}: same first six words as {six[words]} ({words!r})")
        openings[low], six[words] = name, name
        nxt = re.search(r"<h2>What to do next</h2>(.*?)(?:<section|</div></article>)", html, re.S)
        nxt = nxt or re.search(r'<section class="lg-next[^"]*"[^>]*>(.*?)</section>', html, re.S)  # CH3
        hrefs = re.findall(r'href="(/[^"#?]*)', nxt.group(1)) if nxt else []
        if not any((DIST / h.strip("/") / "index.html").exists() or h == "/" for h in hrefs):
            errs.append(f"{name}: 'What to do next' links no built page")
        # a shop is checked on five facts, a clinic on four (owner decision, 4 Nov 2026): no guide sentence gives "five
        # checks" to every seller
        plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r'<sup>.*?</sup>|<a class="ref"[^>]*>[^<]*</a>', "", html[html.find("<main"):html.find("</main>")], flags=re.S)))
        for sent in re.split(r"(?<=[.?!])\s", plain):
            if re.search(r"\bfive (?:yes or no )?checks\b", sent, re.I) and re.search(r"\b(?:every|each|all|any) (?:peptide )?seller(?:s|'s)?\b", sent, re.I):
                errs.append(f"{name}: 'five checks' said about every seller: {sent[:100]!r}")
        t = P[name].title.strip()
        if t in titles:
            errs.append(f"{name}: guide title {t!r} also on {titles[t]}")
        titles[t] = name
    if "learn/index.html" in P:
        html = (DIST / "learn" / "index.html").read_text(encoding="utf-8")
        for topic, block in re.findall(r'<h2 class="learn-topic" id="([^"]+)">.*?<ul class="guide-list">(.*?)</ul>', html, re.S):
            if "<li>" not in block:
                errs.append(f"learn/index.html: the {topic} group is empty")
        cards = re.findall(r'<ul class="guide-list">.*?</ul>', html, re.S)
        h3 = re.findall(r"<h3><a [^>]*>([^<]+)</a></h3>", "".join(cards))
        for t in {x for x in h3 if h3.count(x) > 1}:
            errs.append(f"learn/index.html: guide {t!r} listed twice")
    for f in sorted(DIST.rglob("*.html")):
        html = f.read_text(encoding="utf-8")
        if f.relative_to(DIST).parts[0] == "out":
            continue  # paid redirects leave the site: check_paid_plumbing holds them to their own, stricter list
        # CH29 (release R1c, owner 5 Dec 2026: the approved localhost 1:1; docs/check-changes-dec04.md): a redirect page that _redirects answers with a 301 is never served (the approved stubs)
        _src = "/" + str(f.relative_to(DIST)).replace("index.html", "")
        if 'http-equiv="refresh"' in html and _src in served_301():
            continue
        if 'http-equiv="refresh"' in html:
            m = re.search(r'url=(/[^"]*)"', html)
            if 'content="noindex"' not in html or 'rel="canonical"' not in html or not m or not (DIST / m.group(1).strip("/") / "index.html").exists():
                errs.append(f"{f.relative_to(DIST)}: redirect page without noindex, canonical or a built target")
    # Compare (pages/compare.md, Compare any two, Compare pairs; owner task w2, 3 Nov 2026): a pair page's verdict states two
    # facts or is left out, never one; no "Not shown" row; the tool's pickers offer both sides of every built pair.
    tool = (DIST / "compare" / "index.html").read_text(encoding="utf-8") if (DIST / "compare" / "index.html").exists() else ""
    offered = set(re.findall(r'<option value="([^"]+)"', tool.split('id="cmp-b"')[0])) if tool else set()
    for name in (n for n in P if re.fullmatch(r"compare/[^/]+-vs-[^/]+/index\.html", n)):
        html = (DIST / name).read_text(encoding="utf-8")
        for m in re.finditer(r'class="cmp-verdict"[^>]*data-facts="(\d+)"', html):
            if int(m.group(1)) < 2:
                errs.append(f"{name}: a verdict with {m.group(1)} fact (two or none)")
        if "cmp-verdict" in html and not re.search(r'class="cmp-verdict"[^>]*data-facts="\d+"', html):
            errs.append(f"{name}: a verdict without its fact count")
        if re.search(r"<td>Not shown\b", html):
            errs.append(f"{name}: a 'Not shown' row")
        head = re.search(r"<thead>(.*?)</thead>", html, re.S)
        for kind, slug in re.findall(r'href="/(peptides|sellers)/([^/"]+)/"', head.group(1) if head else ""):
            ok = f"u.{slug}" in offered if kind == "peptides" else any(v.startswith(f"p.{slug}.") for v in offered)
            if tool and not ok:
                errs.append(f"{name}: the tool's pickers do not offer {slug}")
    # Not available in (pages/goal.md, Category): a clinic with state limits shows them on its profile, from the data file
    site = json.loads((Path(os.environ["SITE_JSON"]) if os.environ.get("SITE_JSON") else ROOT / "data" / "site.json").read_text(encoding="utf-8"))
    states = {k: v for k, v in json.loads((ROOT / "data" / "clinic_states.json").read_text(encoding="utf-8")).items() if not k.startswith("_")}
    for slug in sorted({r["seller_slug"] for r in site.get("seller_states") or []} or states):
        page = DIST / "sellers" / slug / "index.html"
        if page.exists() and 'class="not-in"' not in page.read_text(encoding="utf-8") and not layer_seller(page.read_text(encoding="utf-8")):  # CH27
            errs.append(f"sellers/{slug}/index.html: no Not available in line")
    # A real logo (pages/parts.md, Seller tile): a file in assets/logos/ needs its entry with a source, and shows beside the clinic's H1
    logos = json.loads((ROOT / "data" / "seller_logos.json").read_text(encoding="utf-8"))
    for f in sorted((ROOT / "assets" / "logos").glob("*")) if (ROOT / "assets" / "logos").exists() else []:
        e = logos.get(f.stem.removesuffix("-wordmark")) or {}
        if not (e.get("logo_source") and e.get("logo_checked_at")):
            errs.append(f"assets/logos/{f.name}: no source and date in data/seller_logos.json")
        if not (DIST / "assets" / "logos" / f.name).exists():
            errs.append(f"assets/logos/{f.name}: not in the build")
        if not f.stem.endswith("-wordmark") and not (f.parent / f"{f.stem}-wordmark.png").exists() and not (f.parent / f"{f.stem}-wordmark.svg").exists():
            errs.append(f"assets/logos/{f.name}: no wordmark file for the H1 slot")
    # The goal photos (pages/parts.md, Goal photos): a file in assets/photos/ needs its entry with photographer, URL, licence and date
    photos = json.loads((ROOT / "data" / "goal_photos.json").read_text(encoding="utf-8"))
    for f in sorted((ROOT / "assets" / "photos").glob("*")):
        e = photos.get(f.stem.removeprefix("goal-").removesuffix("-450")) or {}
        if not all(e.get(k) for k in ("photographer", "url", "licence", "checked_at")):
            errs.append(f"assets/photos/{f.name}: no photographer, URL, licence and date in data/goal_photos.json")
        if not (DIST / "assets" / "photos" / f.name).exists():
            errs.append(f"assets/photos/{f.name}: not in the build")
    # Tools block (pages/goal.md, Category): a coupon row stays hidden until its seller's data sets the flag; never a research-use shop
    for g in site.get("goals") or []:
        page = DIST / g["slug"] / "index.html"
        for t in g.get("tools") or []:
            prof = next((p for p in site.get("seller_profiles") or [] if p["seller_slug"] == t["seller_slug"]), {})
            shows = page.exists() and f'id="src-tool-{t["seller_slug"]}"' in page.read_text(encoding="utf-8")
            if shows and ((t.get("needs") and prof.get(t["needs"]) is not True) or (prof.get("product_count") or 0) > 0):
                errs.append(f'{g["slug"]}/index.html: {t["name"]} shows in Tools without its flag, or is a research-use shop')
    # /sources/ (pages/trust.md, Sources): every group shown has at least one source
    src = DIST / "sources" / "index.html"
    if src.exists():
        for sec in re.findall(r'<section class="src-group"[^>]*>(.*?)</section>', src.read_text(encoding="utf-8"), re.S):
            if not re.search(r"<li[ >]", sec):
                errs.append("sources/index.html: a group with no source")
    return errs


def clinic_slugs():
    """The online clinics site.json knows: seller pages with no products (peptide-data decision 26)."""
    d = json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))
    return {r["seller_slug"] for r in d.get("seller_profiles") or [] if not (r.get("product_count") or 0)}


def seller_names():
    """Every seller and clinic name site.json knows, as the pages write it (without the company in brackets)."""
    d = json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))
    rows = (d.get("plans") or []) + (d.get("seller_profiles") or []) + (d.get("sellers") or [])
    return {re.sub(r"\s*\(.*\)", "", r["seller_name"]).strip() for r in rows if r.get("seller_name")}


def seller_domains():
    """Every seller domain site.json knows: the sellers' own and the hosts of their product pages."""
    d = json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))
    hosts = {r.get("domain") for r in (d.get("sellers") or []) + (d.get("seller_profiles") or [])}
    hosts |= {re.sub(r"^[a-z]+://", "", r.get("product_url") or "").split("/")[0] for r in d.get("products") or []}
    return {re.sub(r"^www\.", "", h.lower()) for h in hosts if h}


MONTHS = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
DATE_STAMP = re.compile(r"\b(Last updated|Tracked since|First seen(?: by us)?:?|Subscribers as of|As of|[Cc]hecked(?: on)?:?)\s+"
                        r"(?:(\d{1,2}) )?(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (20\d\d)\b")


def check_dates(site_text):
    """Rule 4: a date a reader sees as ours ("Checked", "Prices checked", "Last updated", "Tracked since", "First seen", "As of")
    is a date in data/site.json, so never the build clock or typed. "Last updated" on /privacy/ and /disclosure/ is the date of
    the commit that changed their text. A source's own stamp ("current as of") is the source's and is not ours to check."""
    errs = []
    days = set(re.findall(r"\d{4}-\d{2}-\d{2}", site_text))
    # a source note in the data can carry its date in words ("checked 2 Nov 2026")
    days |= {f"{y}-{MONTHS[m]:02d}-{int(d):02d}" for d, m, y in re.findall(r"\b(\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (20\d\d)\b", site_text)}
    months = {d[:7] for d in days}
    commits = set(subprocess.run(["git", "log", "--format=%cs", "--", "build.py", "paid.py"], cwd=ROOT, capture_output=True, text=True).stdout.split())
    for name, html in page_texts():
        if name.startswith("out/"):
            continue
        text = re.sub(r"<(script|style|head)\b.*?</\1>", " ", html, flags=re.S)
        text = " ".join(unescape(re.sub(r"<[^>]+>", " ", text)).split())
        for label, day, mon, year in sorted(set(DATE_STAMP.findall(text))):
            month = f"{year}-{MONTHS[mon]:02d}"
            iso = f"{month}-{int(day):02d}" if day else ""
            if label == "Last updated" and name in ("privacy/index.html", "disclosure/index.html"):
                ok = iso in commits
            else:
                ok = iso in days if day else month in months
            if not ok:
                errs.append(f"{name}: \"{label} {(day + ' ') if day else ''}{mon} {year}\" is not a date in the data")
    return errs


def check_data(P):
    # Rulebook 11.8: no number without a date and a source. When the database statuses are in site.json
    # (tools/pull_data.py), every one of them must carry its source link and a date.
    errs = []
    site_text = (ROOT / "data" / "site.json").read_text(encoding="utf-8")
    errs += check_dates(site_text)
    d = json.loads(site_text)
    for r in d.get("legal_db") or []:
        name = r.get("substance_slug", "?")
        if not r.get("source_url"):
            errs.append(f"legal_db {name} ({r.get('regime')}): no source_url")
        if not (r.get("first_seen_by_us") or r.get("valid_from")):
            errs.append(f"legal_db {name} ({r.get('regime')}): no date")
    # the group pages (queue block 30): once the pull carries site.substances, every substance has its class and group
    # fields, and every substance of a listed class has its shop listings in the pull (tools/pull_data.py, GROUP_CLASSES)
    subs = d.get("substances") or []
    for x in subs:
        if not x.get("substance_slug") or "substance_class" not in x or "substance_group" not in x or "is_peptide" not in x:
            errs.append(f"substances {x.get('substance_slug', '?')}: no substance_class, substance_group or is_peptide")
    listed = {r["substance_slug"] for r in d.get("products") or []}
    for x in subs:
        if x.get("substance_class") == "bioregulator" and x["substance_slug"] not in listed and d.get("products"):
            errs.append(f"substances {x['substance_slug']}: a bioregulator without its shop listings in the pull")
    # regulatory group, form and route (queue block 31; peptide-data 1b and 1c): once the pull carries them, each is one of
    # the data side's values, a plan's kind agrees with its group, and a listing's route agrees with its form
    plan_groups = {"fda_approved": ("branded", "oral_branded", "generic"), "compounded": ("compounded",),
                   "not_stated": ("not_stated",), "membership_or_bundle": ("other",)}
    for r in d.get("plans") or []:
        g = r.get("regulatory_group")
        if "regulatory_group" in r and g not in plan_groups:
            errs.append(f"plans {r.get('seller_slug')}/{r.get('plan_slug')}: regulatory_group {g!r} is not one of {', '.join(plan_groups)}")
        elif g and r.get("product_kind") not in plan_groups[g]:
            errs.append(f"plans {r.get('seller_slug')}/{r.get('plan_slug')}: kind {r.get('product_kind')!r} under group {g!r}")
    # a plan whose seller does not say its kind is never called compounded or brand on its seller page
    for r in (x for x in d.get("plans") or [] if x.get("product_kind") == "not_stated" and x.get("substance_slug")):
        f = DIST / "sellers" / r["seller_slug"] / "index.html"
        rows_html = re.findall(r"<tr[ >].*?</tr>", f.read_text(encoding="utf-8"), re.S) if f.exists() else []
        name = escape(r["plan_name"], quote=False)
        for row in (x for x in rows_html if f">{name}<" in x):
            if re.search(r'class="chip chip-(?:warn|ok)">(?:Compounded|Brand)', row) or "Seller does not say" not in row:
                errs.append(f"sellers/{r['seller_slug']}/index.html: the plan {r['plan_name']} of kind not_stated is not shown as 'Seller does not say'")
    form_route = {"vial": "injection", "capsule": "oral", "tablet": "oral", "nasal_spray": "nasal", "cream": "topical",
                  "serum": "topical", "lotion": "topical", "gel": "topical", "foam": "topical", "topical": "topical"}
    for r in d.get("products") or []:
        if "regulatory_group" in r and r["regulatory_group"] not in ("research_use_only", "supplement", "cosmetic"):
            errs.append(f"products {r.get('seller_slug')} {r.get('substance_slug')}: regulatory_group {r['regulatory_group']!r}")
        if "route" in r and r.get("form") in form_route and r["route"] != form_route[r["form"]]:
            errs.append(f"products {r.get('seller_slug')} {r.get('substance_slug')}: form {r['form']} with route {r['route']!r}")
    # the filter data of /peptides/ and /sellers/ (queue block 32): each substance's and seller's values are exactly those
    # of its plans and listings, only known values, and each count is the number of substances or sellers with that value
    fl = d.get("filters")
    if fl:
        known = {"regulation": {"fda_approved", "compounded", "not_stated", "research_use_only", "supplement", "cosmetic"},
                 "route": {"injection", "oral", "topical", "nasal"}}
        alias = {"subcutaneous": "injection", "sc_or_im": "injection"}
        want = {"substances": {}, "sellers": {}}
        for r in (d.get("plans") or []) + (d.get("products") or []):
            v = {"regulation": r.get("regulatory_group"), "route": alias.get(r.get("route"), r.get("route"))}
            for kind, keys in (("substances", {r.get("substance_slug"), *(r.get("substance_slugs") or [])} - {None}),
                               ("sellers", {r.get("seller_slug")} - {None})):
                for k in keys:
                    slot = want[kind].setdefault(k, {f: set() for f in known})
                    for f in known:
                        if v[f] in known[f]:
                            slot[f].add(v[f])
        for kind in want:
            got = fl.get(kind) or {}
            for k in set(want[kind]) | set(got):
                for f in known:
                    g = set((got.get(k) or {}).get(f) or [])
                    if g - known[f]:
                        errs.append(f"filters {kind} {k}: unknown {f} {sorted(g - known[f])}")
                    if g != want[kind].get(k, {}).get(f, set()):
                        errs.append(f"filters {kind} {k}: {f} {sorted(g)} is not what its plans and listings say, {sorted(want[kind].get(k, {}).get(f, set()))}")
            for f in known:
                for val, n in ((fl.get(kind + "_counts") or {}).get(f) or {}).items():
                    real = sum(val in s[f] for s in want[kind].values())
                    if n != real:
                        errs.append(f"filters {kind}_counts {f} {val}: {n}, but {real} {kind} have it")
    if d.get("letters") and not d.get("pulled_at"):
        errs.append("letters without pulled_at: the section's Checked date comes from it")
    for r in d.get("letters") or []:
        if not (r.get("letter_url") or "").startswith("https://www.fda.gov/"):
            errs.append(f"letters {r.get('seller_slug')}: no fda.gov source")
        if not r.get("letter_date") or not r.get("seller_name") or not r.get("letter_subject"):
            errs.append(f"letters {r.get('seller_slug')}: no date, seller name or subject")
    for r in (d.get("letters_all") or []) + (d.get("seller_letters") or []):
        if r.get("closed_on") and not (r.get("closeout_url") or "").startswith("https://www.fda.gov/"):
            errs.append(f"letter {r.get('letter_url')}: closed_on without its close-out letter on fda.gov")
    for r in d.get("letters_all") or []:
        if not (r.get("letter_url") or "").startswith("https://www.fda.gov/"):
            errs.append(f"letters_all {r.get('company_name')}: no fda.gov source")
        if not r.get("letter_date") or not r.get("company_name") or not r.get("letter_subject"):
            errs.append(f"letters_all {r.get('letter_url')}: no date, company or subject")
    if d.get("letters_all") and len(d["letters_all"]) != d.get("letters_all_total"):
        errs.append("letters_all_total does not match the rows in letters_all")
    return errs


def check_events(P):
    """Measurement (pages/every-page.md; owner decision 5 Nov 2026): every button the events script reads carries its data
    attributes, a window's row count is the window's real count, nothing typed can become a parameter, and the script's one
    gtag call stands behind the consent gate."""
    errs = []
    tag = lambda cls, html: re.findall(rf'<\w+[^>]*class="(?:[^"]* )?{cls}(?: [^"]*)?"[^>]*>', html)
    texts = page_texts()
    windows = {n[len("windows/"):-len(".json")]: h for n, h in texts if n.startswith("windows/")}
    for name, html in texts:
        for t in tag("btn-action", html):
            if 'href="/out/' not in t:
                continue  # CH30 (release R1c, owner 5 Dec 2026: the approved localhost 1:1; docs/check-changes-dec04.md): the approved design's green calls to action to our own pages send no paid event
            if 'data-ev="paid_link_click"' not in t or "data-ev-seller=" not in t or "data-ev-out_path=" not in t:
                errs.append(f"{name}: green button without its event attributes: {t[:120]}")
        # owner task 20 (8 Nov 2026): every /out/ link carries what paid_link_click reads, its partner the link's own slug
        for t in re.findall(r'<a [^>]*href="/out/[^"]*"[^>]*>', html):
            slug = re.search(r'href="/out/([^/"]+)/', t)
            place = re.search(r'data-ev-placement="([^"]+)"', t)
            if ('data-ev="paid_link_click"' not in t or not slug or f'data-ev-partner="{slug.group(1)}"' not in t
                    or not place or place.group(1) not in ("option row", "clinic table", "window", "seller page", "decision card", "plan-name")
                    or "sponsored" not in (re.search(r'rel="([^"]*)"', t) or [None, ""])[1].split()):
                errs.append(f"{name}: /out/ link without partner, placement or rel=sponsored: {t[:160]}")
        for t in tag("btn-wait", html):
            if "data-ev=" not in t and "data-card=" not in t:
                errs.append(f"{name}: btn-wait without its event attributes: {t[:120]}")
        for t in re.findall(r'<a [^>]*class="btn btn-wait[^"]*"[^>]*>\s*See plans', html):
            if 'data-ev="see_plans_click"' not in t or "data-ev-seller=" not in t:
                errs.append(f"{name}: See plans without seller: {t[:120]}")
        for t in tag("sellers-open", html):
            need = ('data-ev="prices_window_open"', "data-ev-substance=", "data-ev-window_kind=", "data-ev-rows=")
            if not all(x in t for x in need):
                errs.append(f"{name}: window button without its event attributes: {t[:120]}")
                continue
            key, rows = re.search(r'data-dlg="([^"]+)"', t).group(1), int(re.search(r'data-ev-rows="(\d+)"', t).group(1))
            inline = re.search(rf'<dialog[^>]*id="{re.escape(key)}".*?</dialog>', html, re.S)
            win = inline.group(0) if inline else windows.get(key, "")
            real = sum(b.count("<tr") for b in re.findall(r"<tbody.*?</tbody>", win, re.S))
            if win and real != rows:
                errs.append(f"{name}: window {key} says {rows} rows, holds {real}")
        for t in tag("decide-card", html):
            if "data-card=" not in t:
                errs.append(f"{name}: decision card without data-card")
        for t in tag("pin", html):
            if "data-goal=" not in t:
                errs.append(f"{name}: body figure pin without data-goal")
        for t in tag("goal-item", html):
            if 'data-ev="goal_pick"' not in t or "data-ev-goal=" not in t:
                errs.append(f"{name}: goal chooser without its event attributes")
        for t in tag("legal-check", html):
            if 'data-ev="legal_check"' not in t:
                errs.append(f"{name}: the Check form without data-ev")
        for t in tag("sub-form", html):
            if 'data-ev="newsletter_submit"' not in t:
                errs.append(f"{name}: the newsletter form without data-ev")
        for t in re.findall(r"<input[^>]*data-filter=[^>]*>", html):
            # a checkbox or radio sends its fixed value, never typed text (Sellers v2, 18 Nov 2026)
            fixed = re.search(r'type="(?:checkbox|radio)"', t) and re.search(r'value="([^"]*)"', t) and \
                re.search(r'value="([^"]*)"', t)[1] == (re.search(r'data-value="([^"]*)"', t) or [None, None])[1]
            if 'data-value="text"' not in t and not fixed:
                errs.append(f"{name}: a text filter would send what was typed: {t[:120]}")
        if "gtag('event'" in html:
            errs.append(f"{name}: a gtag event outside the events script")
        if re.search(r'src="/assets/nav\.js(?:\?v=[0-9a-f]{8})?"', html) and not re.search(r'<body\b[^>]*\bdata-pt=', html):  # A6: the attribute in any order
            errs.append(f"{name}: no page type on <body>")
    nav = (DIST / "assets" / "nav.js").read_text(encoding="utf-8")
    gate, calls = nav.find("if(!window.pcGA)return;"), nav.count("gtag(")
    if gate < 0 or calls != 1 or nav.find("gtag(") < gate:
        errs.append(f"assets/nav.js: {calls} gtag call(s), the one allowed call must stand behind the consent gate")
    # allowed: an attribute's value, the length of what was typed, a <select>'s value (a text field carries data-value="text")
    if re.search(r"\.value\b(?!\.trim\(\)\.length)", re.sub(r"\ba\.value|getAttribute\('data-value'\)\|\|i\.value", "", nav.split("window.pcEv=send")[1])):
        errs.append("assets/nav.js: the events script reads a typed value")
    if "n==='paid_link_click'){o.transport_type='beacon'" not in nav:
        errs.append("assets/nav.js: paid_link_click is not sent by beacon, so the /out/ redirect can drop it")
    return errs


def check_book(P):
    """The book stays split (owner decision, 5 Nov 2026): README.md under 10 KB, no file in design/pages/ over 20 KB, and
    design/pages.md lists every file in design/pages/."""
    book = ROOT / "design"
    errs = []
    size = (book / "README.md").stat().st_size
    if size >= 10_000:
        errs.append(f"design/README.md is {size} bytes, must be under 10 KB")
    index = (book / "pages.md").read_text(encoding="utf-8")
    for f in sorted((book / "pages").glob("*.md")):
        if f.stat().st_size > 20_000:
            errs.append(f"design/pages/{f.name} is {f.stat().st_size} bytes, must be at most 20 KB")
        if f"pages/{f.name}" not in index:
            errs.append(f"design/pages.md does not list pages/{f.name}")
    return errs


def check_logic(P):
    """Page logic from the owner's SEO audit (7 Nov 2026), so none of it comes back: the FDA-letter holder named right, a
    "cheaper" verdict that is cheaper in the first month with care, an option window in the option's own form, counts that
    match their rows, a meta price the page shows, and one price-check date per seller page."""
    errs = []
    d = json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))
    base = lambda n: re.sub(r"\s*\(.*\)", "", n or "").strip()
    letters = {base(r["seller_name"]): r.get("fda_letter_count") or 0 for r in d.get("seller_profiles") or []}
    text_of = lambda html: " ".join(re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style|head)\b.*?</\1>", " ", html, flags=re.S)).split())
    money = lambda x: float(x.replace(",", ""))
    for name in P:
        if not name.startswith("compare/"):
            continue
        t = text_of((DIST / name).read_text(encoding="utf-8"))
        # 1. "X has an FDA warning letter ... Y has none": X holds a letter, Y does not
        for x, y in re.findall(r"((?:[A-Z0-9][\w.+&'-]*)(?: [A-Z0-9][\w.+&'-]*){0,3}) has an FDA warning letter(?: from [^;.]+)?(?:;| and) ((?:[A-Z0-9][\w.+&'-]*)(?: [A-Z0-9][\w.+&'-]*){0,3}) has none", t):
            if x in letters and y in letters and not (letters[x] and not letters[y]):
                errs.append(f"{name}: says {x} has an FDA warning letter and {y} none; the data says {x} {letters[x]}, {y} {letters[y]}")
        # 2. a "cheaper" verdict compares the first month with care, and the lower total is named
        if re.search(r"is cheaper: \$", t):
            errs.append(f"{name}: a 'cheaper' verdict on the monthly price alone, not the first month with care")
        for lo, hi in re.findall(r"is cheaper in the first month: \$([\d,.]+)[^.]*? against \$([\d,.]+)", t) + \
                       re.findall(r"in the first month, [^.]*? cost \$([\d,.]+)[^$]*? against \$([\d,.]+)", t):
            if money(lo) >= money(hi):
                errs.append(f"{name}: calls ${lo} cheaper than ${hi}")
    # 3. an option that names its form opens a window of that form only, and its button's price is that window's lowest
    words = {"shot": {"Pen", "Injection"}, "pill": {"Pill", "Dissolving tablet"}}
    for g in d.get("goals") or []:
        page = DIST / g["slug"] / "index.html"
        if not (g.get("page") and page.exists()):
            continue
        html = page.read_text(encoding="utf-8")
        for p in g.get("peptides") or []:
            if not (p.get("plan_form") and p.get("substance")):
                continue
            f = DIST / "windows" / f'clinics-{g["slug"]}-{p["substance"]}.json'
            if not f.exists():
                continue
            w = json.loads(f.read_text(encoding="utf-8")).get("html", "")
            ok = words[p["plan_form"]] | {"Form not stated", "Membership"}  # the two words of a plan that states no form
            forms = {re.sub(r"<[^>]+>", "", x).strip() for x in re.findall(r'<td data-l="Form">(.*?)</td>', w, re.S)}
            if forms - ok:
                errs.append(f'{g["slug"]}/index.html: {p["name"]} is a {p["plan_form"]}, its window lists {", ".join(sorted(forms - ok))}')
            # the button's price is the window's lowest brand plan in the option's own form
            prices = []
            for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", w, re.S):
                cell = re.search(r'<td data-l="Form">(.*?)</td>', row, re.S)
                pr = re.search(r'<td data-l="Per month"><span class="num">\$([\d,.]+)', row)
                if ">Brand<" in row and cell and pr and re.sub(r"<[^>]+>", "", cell.group(1)).strip() in words[p["plan_form"]]:
                    prices.append(money(pr.group(1)))
            btn = re.search(rf'data-src="/windows/{re.escape(f.name)}"[^>]*>Buy from \$([\d,.]+)/mo', html)
            if prices and btn and money(btn.group(1)) != min(prices):
                errs.append(f'{g["slug"]}/index.html: {p["name"]} says from ${btn.group(1)}, its window starts at ${min(prices):,.2f}')
    # 4. counts that match their rows: the guides /learn/ lists, the substances /peptides/ lists
    if "learn/index.html" in P:
        html = (DIST / "learn" / "index.html").read_text(encoding="utf-8")
        main = re.search(r"<main\b.*?</main>", html, re.S)
        listed = {x for x in re.findall(r'href="/learn/([^"/#]+)/"', main.group(0) if main else html)}
        m = re.match(r"(\S+) short guides", P["learn/index.html"].meta.get("description", ""))
        spelled = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
        tens = "twenty thirty forty fifty sixty seventy eighty ninety".split()
        word = lambda n: spelled[n] if n < 20 else tens[n // 10 - 2] + ("-" + spelled[n % 10] if n % 10 else "")
        if m and m.group(1).lower() not in (word(len(listed)), str(len(listed))):
            errs.append(f"learn/index.html: the description says {m.group(1)} guides, the page lists {len(listed)}")
    if "peptides/index.html" in P:
        html = (DIST / "peptides" / "index.html").read_text(encoding="utf-8")
        body = re.search(r"<tbody>(.*?)</tbody>", html, re.S)
        subs = set(re.findall(r'href="/peptides/([^"/]+)/"', body.group(1))) if body else set()
        m = re.search(r"(\d+) in all", P["peptides/index.html"].meta.get("description", ""))
        if m and int(m.group(1)) != len(subs):
            errs.append(f"peptides/index.html: the description says {m.group(1)} in all, the table lists {len(subs)} substances")
    # 5. a peptide page's meta price is one the page shows
    for name in P:
        if re.fullmatch(r"peptides/[^/]+/index\.html", name):
            m = re.search(r"Lowest shop price (\$[\d,.]+/mg)", P[name].meta.get("description", ""))
            if m and m.group(1) not in text_of((DIST / name).read_text(encoding="utf-8")):
                errs.append(f"{name}: the description's {m.group(1)} is nowhere on the page")
    # 6. one price-check date per seller page
    for name in P:
        if re.fullmatch(r"sellers/[^/]+/index\.html", name):
            days = set(re.findall(r"Prices checked (\d{1,2} \w+ \d{4})", text_of((DIST / name).read_text(encoding="utf-8"))))
            if len(days) > 1:
                errs.append(f"{name}: more than one price-check date ({', '.join(sorted(days))})")
    return errs


def check_rules33(P):
    """The data agent's task 33 rules (owner, 7 Nov 2026): "Cheapest elsewhere" pairs only plans of one stated form and
    medicine; a research-use "from $X/mg" is a vial's price; a scalp window lists only products named for hair or scalp."""
    errs = []
    d = json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))
    plans = d.get("plans") or []
    text = lambda h: " ".join(unescape(re.sub(r"<[^>]+>", " ", h)).split())
    # owner task 21 (8 Nov 2026): an FDA-approved card's window and button count only plans of the brand medicine or its generic
    by_plan = {(x["seller_slug"], " ".join((x["plan_name"] or "").split())): x for x in plans}
    wins = {}
    for f in sorted((DIST / "windows").glob("clinics-*.json")):
        if f.stem.endswith("-compounded"):
            continue
        html, rows = json.loads(f.read_text(encoding="utf-8"))["html"], []
        for slug, row in re.findall(r'<tr data-clinic="([^"]+)"[^>]*>(.*?)</tr>', html, re.S):
            pn = re.search(r'<td data-l="Plan">(.*?)</td>', row, re.S)
            x = by_plan.get((slug, text(pn.group(1)) if pn else ""))
            if (x and x.get("product_kind") not in ("branded", "oral_branded", "generic")) or re.search(r'<td data-l="What it is">[^<]*<span class="chip[^"]*">Compounded', row):
                errs.append(f"windows/{f.name}: an FDA-approved card's window lists the plan {slug} of kind {x.get('product_kind') if x else 'compounded'} '{text(pn.group(1)) if pn else '?'}'")
            price = re.search(r'<td data-l="Per month"><span class="num">([^<]+)</span>', row)
            rows.append((slug, price and price.group(1)))
        wins[f.stem] = rows
    for name in P:
        html = (DIST / name).read_text(encoding="utf-8")
        for key, price, n in re.findall(r'data-dlg="(clinics-[^"]+)"[^>]*>Buy from (\$[\d,.]+)/mo · (\d+) ', html):
            if key.endswith("-compounded") or key not in wins:
                continue
            if int(n) != len({s for s, _ in wins[key]}) or price not in {p for _, p in wins[key]}:
                errs.append(f"{name}: 'Buy from {price}/mo · {n}' on {key} is not a plan or count of its window, which holds no compounded plan")
    # 2. Cheapest elsewhere: a plan with no stated form gets no price; a paired clinic has a plan of the same form and medicine
    for name in P:
        m = re.fullmatch(r"sellers/([^/]+)/index.html", name)
        if not m:
            continue
        html = (DIST / name).read_text(encoding="utf-8")
        mine = [x for x in plans if x["seller_slug"] == m.group(1)]
        for row in re.findall(r"<tr>(.*?)</tr>", html, re.S):
            cell = re.search(r'<td data-l="Cheapest elsewhere">(.*?)</td>', row, re.S)
            plan = re.search(r'<span class="name">(.*?)</span>', row, re.S)
            if not (cell and plan):
                continue
            pn = text(plan.group(1))
            fits = [x for x in mine if " ".join((x["plan_name"] or "").split()) == pn]
            other = re.search(r'href="/sellers/([^/"]+)/', cell.group(1))
            if "$" not in cell.group(1) or not fits:
                continue
            # queue block 48: with the database's form family (spec 0036) a vial and a pen are one form, an injection
            form = lambda x: x.get("form_family") or x.get("dosage_form")
            if all(not form(x) for x in fits):
                errs.append(f"{name}: '{pn}' states no form but shows a cheapest-elsewhere price")
            elif other and not any(y["seller_slug"] == other.group(1) and form(y) == form(x)
                                   and y["substance_slug"] == x["substance_slug"] for x in fits for y in plans):
                errs.append(f"{name}: '{pn}' is paired with {other.group(1)}, which has no plan of its form and medicine")
    # 3. a research-use "from $X/mg" on Home and the goal pages is the price per mg of a vial
    fmt = lambda v: f"${v:,.2f}" if v >= 0.1 else f"${v:.2g}"
    vials = {fmt(r["price_per_mg"]) for r in d.get("products") or [] if r.get("form") == "vial" and r.get("price_per_mg") is not None}
    goal_pages = ["index.html"] + [f'{g["slug"]}/index.html' for g in d.get("goals") or [] if g.get("page")]
    for name in goal_pages:
        if name not in P:
            continue
        for x in set(re.findall(r"[Ff]rom (\$[\d.,]+)/mg", text((DIST / name).read_text(encoding="utf-8")))):
            if x not in vials:
                errs.append(f"{name}: 'from {x}/mg' is not the price of a vial")
    # 4. a scalp window lists only products named for hair or scalp, and /hair/ opens no general cosmetic window
    for f in sorted((DIST / "windows").glob("scalp-*.json")) if (DIST / "windows").exists() else []:
        html = json.loads(f.read_text(encoding="utf-8")).get("html", "")
        for pn in re.findall(r'<span class="name">(.*?)</span>', html, re.S):
            if not re.search(r"\b(?:hair|scalp)\b", text(pn), re.I):
                errs.append(f"windows/{f.name}: '{text(pn)}' is not named for hair or scalp")
    if "hair/index.html" in P and "/windows/cosmetics-" in (DIST / "hair" / "index.html").read_text(encoding="utf-8"):
        errs.append("hair/index.html: opens a cosmetic window that is not limited to scalp products")
    # 5. task 22 (8 Nov 2026): no page shows a per-order plan (spec 0023) with "/mo", and no "$<its price per order>/mo"
    per_order = [x for x in plans if x.get("price_per_order") is not None]
    if per_order:
        usd = lambda v: f"${float(v):,.0f}" if float(v) == int(float(v)) else f"${float(v):,.2f}"
        pages = [(n, (DIST / n).read_text(encoding="utf-8")) for n in P]
        pages += [(f"windows/{f.name}", json.loads(f.read_text(encoding="utf-8")).get("html", ""))
                  for f in sorted((DIST / "windows").glob("*.json"))] if (DIST / "windows").exists() else []
        for name, html in pages:
            blocks = re.findall(r"<(?:tr|li|p|a)\b[^>]*>.*?</(?:tr|li|p|a)>", html, re.S)
            for x in per_order:
                pn = " ".join((x["plan_name"] or "").split())
                for b in blocks:
                    t = text(b)
                    mine = x["seller_slug"] in b or name.startswith(f"sellers/{x['seller_slug']}/")
                    if pn and mine and pn in t and "/mo" in t:
                        errs.append(f"{name}: the per-order plan {x['seller_slug']} '{pn}' is shown with '/mo'")
                # the page's own content: the menu's goal prices ("Energy and aging, from $135/mo") are other plans (task 26)
                main = re.search(r"<main\b.*?</main>", html, re.S)
                if f"sellers/{x['seller_slug']}/" in name and f"{usd(x['price_per_order'])}/mo" in text(main.group(0) if main else html):
                    errs.append(f"{name}: '{usd(x['price_per_order'])}/mo' is the per-order price of '{pn}'")
    return errs


# Site map rules (owner, ODOBRENO PRAVILA - Karlo - 8. 11. 2026; docs/site-map-rules-2026-11-08.md, section 3). The mechanical
# address rules, for NEW addresses. A live address that breaks one is listed in data/live-addresses.txt and stays allowed;
# the ones on the move list (section 8) stay there until task 4C moves them.
ADDRESS_RX = re.compile(r"^/(?:[a-z0-9]+(?:-[a-z0-9]+)*/)*$")
STALE_WORDS = ("best", "cheapest", "latest")
RESERVED = {"peptides", "sellers", "compare", "learn", "labs", "tools", "fda-warning-letters", "search", "out", "about",
            "how-we-rate", "sources", "contact", "corrections", "disclosure", "privacy", "assets", "og", "windows"}


def check_arch(P):
    """Owner task 23 (8 Nov 2026), the architecture data: 1. a plan covering several medicines stands once in a table and
    says "Plan covers N medicines"; 3. each seller move has its 301 and no page, link or sitemap entry keeps the old address;
    4. sitemap.xml is an index of one file per page type, each URL in one file of its type, with the date in lastmod.json."""
    errs = []
    d = json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))
    text = lambda h: " ".join(unescape(re.sub(r"<[^>]+>", " ", h)).split())
    multi = {(x["seller_slug"], " ".join((x["plan_name"] or "").split())): len(set(x.get("substance_slugs") or []))
             for x in d.get("plans") or [] if len(set(x.get("substance_slugs") or [])) > 1 and x.get("price_per_order") is None}
    tables = [(n, (DIST / n).read_text(encoding="utf-8")) for n in P]
    tables += [(f"windows/{f.name}", json.loads(f.read_text(encoding="utf-8")).get("html", ""))
               for f in sorted((DIST / "windows").glob("clinics-*.json"))] if (DIST / "windows").exists() else []
    for name, html in tables:
        for tbody in re.findall(r"<tbody>(.*?)</tbody>", html, re.S):
            seen = set()
            for row in re.findall(r"<tr\b[^>]*>.*?</tr>", tbody, re.S):
                slug = re.search(r'data-clinic="([^"]+)"', row) or re.search(r'href="/sellers/([^/"]+)/"', row)
                pn = re.search(r'class="(?:name )?plan-cut" title="([^"]*)"', row)
                if not (slug and pn):
                    continue
                key = (slug.group(1), " ".join(unescape(pn.group(1)).split()))
                if key in seen:
                    errs.append(f"{name}: the plan {key[0]} '{key[1]}' stands twice in one table")
                seen.add(key)
                n = multi.get(key)
                if n and f"Plan covers {n} medicines" not in text(row):
                    errs.append(f"{name}: the plan {key[0]} '{key[1]}' covers {n} medicines but does not say so")
    moves = {r["old_slug"]: r["new_slug"] for r in d.get("seller_redirects") or [] if r.get("old_slug") and r.get("new_slug")}
    red = (DIST / "_redirects").read_text(encoding="utf-8") if (DIST / "_redirects").exists() else ""
    sm = sitemap_all()
    for old, new in moves.items():
        if f"/sellers/{old}/ /sellers/{new}/ 301" not in red:
            errs.append(f"_redirects: no 301 from /sellers/{old}/ to /sellers/{new}/")
        # the old address holds only the fallback page: noindex, a meta refresh and the canonical of the new address (queue
        # block 29, 9 Nov 2026: tools/tier1_guard.py reads the move from it)
        f = DIST / "sellers" / old / "index.html"
        html = f.read_text(encoding="utf-8") if f.exists() else ""
        if not re.search(rf'http-equiv="refresh" content="0; url=/sellers/{re.escape(new)}/"', html) or 'content="noindex"' not in html \
                or f'rel="canonical" href="{SITE}/sellers/{new}/"' not in html:
            errs.append(f"sellers/{old}/: no fallback page that moves to /sellers/{new}/ (a page, or nothing, at the old address)")
        if f.exists() and any(p.name != "index.html" for p in (DIST / "sellers" / old).rglob("*")):
            errs.append(f"sellers/{old}/: the old address of a moved seller still has pages under it")
        if f"/sellers/{old}/<" in sm:
            errs.append(f"sitemap: the old address /sellers/{old}/ is listed")
        for name, html in tables:
            if f'href="/sellers/{old}/' in html or f'href="{SITE}/sellers/{old}/' in html:
                errs.append(f"{name}: links to the old address /sellers/{old}/")
    index = (DIST / "sitemap.xml").read_text(encoding="utf-8") if (DIST / "sitemap.xml").exists() else ""
    if "<sitemapindex" not in index:
        return errs + ["sitemap.xml: not a sitemap index"]
    marks = json.loads((DIST / "lastmod.json").read_text(encoding="utf-8")) if (DIST / "lastmod.json").exists() else {}
    want = {"seller": r"/sellers/[^/]+/", "substance": r"/peptides/[^/]+/", "compare": r"/compare/[^/]+-vs-[^/]+/", "guide": r"/learn/[^/]+/"}
    where = {}
    for loc in re.findall(r"<loc>([^<]+)</loc>", index):
        m = re.fullmatch(re.escape(SITE) + r"/sitemap-(main|goal|group|substance|seller|offer|compare|guide|trust)\.xml", loc)
        if not m or not (DIST / f"sitemap-{m.group(1)}.xml").exists():
            errs.append(f"sitemap.xml: '{loc}' is not one of our page-type files")
            continue
        body = (DIST / f"sitemap-{m.group(1)}.xml").read_text(encoding="utf-8")
        for path, day in re.findall(re.escape(SITE) + r"(/[^<]*)</loc><lastmod>([^<]*)</lastmod>", body):
            if path in where:
                errs.append(f"sitemap: {path} is in sitemap-{where[path]}.xml and sitemap-{m.group(1)}.xml")
            where[path] = m.group(1)
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day) or (marks.get(path) or {}).get("d") != day:
                errs.append(f"sitemap-{m.group(1)}.xml: {path} has lastmod '{day}', not its date in lastmod.json")
            for t, rx in want.items():
                if re.fullmatch(rx, path) and m.group(1) != t:
                    errs.append(f"sitemap-{m.group(1)}.xml: {path} belongs in sitemap-{t}.xml")
    return errs


def check_arch_switch(P):
    """Owner task 24 (9 Nov 2026): the lab mark, the price history and the data's "Not a peptide" chip show only with
    PC_ARCH_DATA on (the default from 11 Nov 2026; PC_ARCH_DATA=0 turns it off). Off: none of them. On: a lab mark only on a shop row, from a lab report in the data; a price history
    only with 3 checks over 60 days; /fda-approved/, once built, marks every substance the data calls no peptide."""
    errs, on = [], os.environ.get("PC_ARCH_DATA", "1") == "1"
    d = json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))
    text = lambda h: " ".join(unescape(re.sub(r"<[^>]+>", " ", h)).split())
    month = lambda iso: date.fromisoformat(str(iso)[:10]).strftime("%b %Y")
    # a mark always names its lab (owner, 11 Nov 2026): a report without a lab name is no mark
    marks = {" · ".join(("Lab report", c["lab_name"].strip(), month(c["coa_date"])))
             for c in d.get("coa_reports") or [] if c.get("coa_date") and (c.get("lab_name") or "").strip()}
    for name in P:
        html = (DIST / name).read_text(encoding="utf-8")
        labs = re.findall(r'<span class="chip chip-lab"[^>]*>([^<]*)</span>', html)
        hist = re.search(r'id="history">(.*?)</details>', html, re.S)
        if not on and (labs or hist):
            errs.append(f"{name}: a lab mark or a price history without PC_ARCH_DATA=1")
            continue
        for x in labs:
            if not re.fullmatch(r"Lab report · .+ · [A-Z][a-z]{2} \d{4}", unescape(x)):
                errs.append(f"{name}: lab mark '{unescape(x)}' does not name its lab")
            elif unescape(x) not in marks:
                errs.append(f"{name}: lab mark '{unescape(x)}' is not a lab report in the data")
        for tr in re.findall(r'<table class="[^"]*tbl-clinics[^"]*">.*?</table>', html, re.S):
            if "chip-lab" in tr:
                errs.append(f"{name}: a lab mark on a clinic row")
        if hist:
            days = [_parse_day(x) for x in re.findall(r"<tr><td>([^<]+)</td><td", hist.group(1))]
            if len(days) < 3 or (max(days) - min(days)).days < 60:
                errs.append(f"{name}: a price history with {len(days)} checks over {(max(days) - min(days)).days if days else 0} days")
    fa = DIST / "fda-approved" / "index.html"
    if on and fa.exists():
        html = fa.read_text(encoding="utf-8")
        for tr in re.findall(r"<tr\b.*?</tr>", html, re.S):
            slug = re.search(r'href="/peptides/([^/"]+)/"', tr)
            nots = {r["substance_slug"] for r in d.get("legal_db") or [] if r.get("is_peptide") is False}
            if slug and slug.group(1) in nots and "Not a peptide" not in text(tr):
                errs.append(f"fda-approved/index.html: {slug.group(1)} is no peptide in the data but has no 'Not a peptide' chip")
    return errs


def _parse_day(s):
    """"Nov 8, 2026" as a date (US dates, queue block 38)."""
    return datetime.strptime(" ".join(s.split()), "%b %d, %Y").date()


def check_kept_sellers(P):
    """Owner task 25 (9 Nov 2026), site map rule 5.1: no seller page in the last live sitemap (LIVE_SITEMAP, the deploy's
    copy) disappears without a redirect in data/redirects.json (or a 4C move in site.seller_redirects); a kept page of a
    seller that left the data has no /out/ link."""
    errs, f = [], os.environ.get("LIVE_SITEMAP")
    d = json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))
    if not (f and Path(f).is_file() and d.get("seller_profiles")):
        return errs  # the repo data builds no seller page; the deploy's real data is what this guards
    moved = json.loads((ROOT / "data" / "redirects.json").read_text(encoding="utf-8"))
    moved |= {f"/sellers/{r['old_slug']}/": f"/sellers/{r['new_slug']}/" for r in d.get("seller_redirects") or []}
    for slug in sorted(set(re.findall(re.escape(SITE) + r"/sellers/([a-z0-9-]+)/</loc>", Path(f).read_text(encoding="utf-8")))):
        if f"/sellers/{slug}/" not in moved and not (DIST / "sellers" / slug / "index.html").exists():
            errs.append(f"sellers/{slug}/: live but not built and no redirect in data/redirects.json (site map rule 5.1)")
    archive = json.loads((DIST / "seller-archive.json").read_text(encoding="utf-8")).get("sellers", {}) if (DIST / "seller-archive.json").exists() else {}
    for slug in archive:
        name = f"sellers/{slug}/index.html"
        if name in P and "No longer in our data" in (DIST / name).read_text(encoding="utf-8") and 'href="/out/' in (DIST / name).read_text(encoding="utf-8"):
            errs.append(f"{name}: a seller that left the data still has a paid link")
    return errs


BLEND_NAME = re.compile(r"/|\+|\bwith\b", re.I)


def check_offers(P):
    """Seller offer test of 20 (queue block 28, task 6A; site map rules section 1; ODOBRENO PRAVILA - Karlo - 9. 11. 2026 -
    6A test) and its pilot of 3 (block 28c; ODOBRENO PRAVILA - Karlo - 9. 11. 2026 - 6A pilot 3): only the 3 pilot pairs are
    indexable and built without PC_OFFERS; the rest need PC_OFFERS=preview and carry noindex. With it: at most 20 pairs, each listed in data/offer_test.json; only
    an online clinic; no blend among its plans; the page shows at least one thing its parents do not (plan terms or its own
    price history); an indexable one also has a measured search or two of the things, sits in sitemap-offer.xml only and
    carries BreadcrumbList as its only schema."""
    errs = []
    names = sorted(n for n in P if re.fullmatch(r"sellers/[^/]+/[^/]+/index\.html", n))
    f = ROOT / "data" / "offer_test.json"
    pairs = {(x["seller"], x["substance"]): x for x in (json.loads(f.read_text(encoding="utf-8"))["pairs"] if f.exists() else [])}
    if len(pairs) > 20:
        errs.append(f"data/offer_test.json: {len(pairs)} pairs, the test is 20")
    pilot = {tuple(x) for x in ((json.loads(f.read_text(encoding="utf-8")).get("pilot") or {}).get("pairs") or [] if f.exists() else [])}
    if len(pilot) > 3:
        errs.append(f"data/offer_test.json: {len(pilot)} pilot pairs, the pilot is 3 (ODOBRENO PRAVILA - Karlo - 9. 11. 2026 - 6A pilot 3)")
    for name in names:
        if tuple(name.split("/")[1:3]) not in pilot and not os.environ.get("PC_OFFERS"):
            errs.append(f"{name}: an offer page outside the pilot of 3 is built without PC_OFFERS")
    indexed = [n for n in names if "noindex" not in P[n].meta.get("robots", "")]
    for name in indexed:
        if tuple(name.split("/")[1:3]) not in pilot:
            errs.append(f"{name}: indexable but not in the pilot of 3; only the pilot pairs are indexable until it is read")
    offer_map = (DIST / "sitemap-offer.xml").read_text(encoding="utf-8") if (DIST / "sitemap-offer.xml").exists() else ""
    other_maps = "".join(x.read_text(encoding="utf-8") for x in DIST.glob("sitemap-*.xml") if x.name != "sitemap-offer.xml")
    for name in names:
        seller, sub = name.split("/")[1:3]
        html = (DIST / name).read_text(encoding="utf-8")
        path = f"/sellers/{seller}/{sub}/"
        if (seller, sub) not in pairs:
            errs.append(f"{name}: not one of the pairs in data/offer_test.json")
        parent = DIST / "sellers" / seller / "index.html"
        _clin = {x["seller_slug"] for x in (json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8")).get("seller_profiles") or []) if x.get("seller_kind", "").startswith("C") or x.get("is_clinic")}
        # CH31 (release R1c, owner 5 Dec 2026: the approved localhost 1:1; docs/check-changes-dec04.md): the approved seller page has no check-nolab line; the data says whether it is a clinic
        if not parent.exists() or ('class="check-nolab"' not in parent.read_text(encoding="utf-8") and seller not in _clin
                                   and "online clinic" not in parent.read_text(encoding="utf-8")):
            errs.append(f"{name}: an offer page for a seller that is not an online clinic with a page")
        for plan in re.findall(r'<tr><td><span class="cell-pic">.*?<span class="name">(.*?)</span>', html):
            if BLEND_NAME.search(re.sub(r"<[^>]+>", "", re.sub(r"\bNAD\+", "NAD", plan))):
                errs.append(f"{name}: a blend among its plans ({re.sub(r'<[^>]+>', '', plan)}); blends never get an offer page")
        terms = 'id="terms"' in html and 'class="facts-list"' in html
        hist = "Price over time" in html
        if not (terms or hist):
            errs.append(f"{name}: shows nothing its parent pages do not (no plan terms, no price history)")
        if "noindex" in P[name].meta.get("robots", ""):
            continue
        search = ((pairs.get((seller, sub)) or {}).get("search") or {}).get("volume", 0)
        if not (search > 0 or (terms and hist)):
            errs.append(f"{name}: indexable without a measured search or two of the three things")
        if f"<loc>{SITE}{path}</loc>" not in offer_map or f"<loc>{SITE}{path}</loc>" in other_maps:
            errs.append(f"{name}: an indexable offer page belongs in sitemap-offer.xml and nowhere else")
        # the sitewide block (Organization #org and WebSite #site, queue block 55, point 9) is on every page; the page's own is a breadcrumb
        own_ld = [x for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S) if f'"@id":"{SITE}/#org"' not in x]
        types = set(re.findall(r'"@type":\s*"([A-Za-z]+)"', " ".join(own_ld)))
        if types - {"BreadcrumbList", "ListItem"}:
            errs.append(f"{name}: schema other than BreadcrumbList ({', '.join(sorted(types))})")
    return errs


def waiting_pages():
    """The substances of the legal rows marked `wait` whose page is built with noindex (not listed yet; queue block 27)."""
    src = Path(os.environ["SITE_JSON"]) if os.environ.get("SITE_JSON") else ROOT / "data" / "site.json"
    rows = json.loads(src.read_text(encoding="utf-8"))["legal"]["rows"]
    out = set()
    for x in (r["substances"][0] for r in rows if r.get("wait") and r.get("substances")):
        f = DIST / "peptides" / x / "index.html"
        if f.exists() and re.search(r'<meta name="robots" content="[^"]*noindex', f.read_text(encoding="utf-8")):
            out.add(x)
    return out


OFFICIAL_SOURCE = re.compile(r"https://(?:[a-z.]+\.)?(?:fda\.gov|hhs\.gov|federalregister\.gov|nih\.gov|clinicaltrials\.gov)/")


def check_wave_b(P):
    """Owner's assistant, queue block 27 (9 Nov 2026). Waiting substances: a legal row marked `wait` (cagrilintide, IGF-1
    LR3; peptide-data spec 0027) carries its own official source and check date; its page is built, and while it is
    noindex (fewer than three of the six signals) no other page links to it, the /peptides/ A to Z and search leave it out,
    and the A to Z count matches its rows. By goal: every goal page in the data is in the header's By goal menu, and the
    menu and Home's goal cards link only goal pages this build has."""
    errs = []
    src = Path(os.environ["SITE_JSON"]) if os.environ.get("SITE_JSON") else ROOT / "data" / "site.json"
    d = json.loads(src.read_text(encoding="utf-8"))
    az = P.get("peptides/index.html")
    az_html = (DIST / "peptides" / "index.html").read_text(encoding="utf-8") if az else ""
    search = (DIST / "search-index.json").read_text(encoding="utf-8") if (DIST / "search-index.json").exists() else ""
    for r in d["legal"]["rows"]:
        if not r.get("wait"):
            continue
        x, s = r["substances"][0], r.get("source") or {}
        if len(r["substances"]) != 1 or r["status"] == "FDA approved":
            errs.append(f"legal row {r['peptide']}: a waiting row is one substance and never FDA approved")
        if not (s.get("text") and OFFICIAL_SOURCE.match(s.get("url") or "")):
            errs.append(f"legal row {r['peptide']}: a waiting row needs its own official source (text and an fda.gov, hhs.gov or nih.gov url)")
        if not re.fullmatch(r"\d{4}-\d\d-\d\d", r.get("checked") or ""):
            errs.append(f"legal row {r['peptide']}: a waiting row needs its check date")
        name = f"peptides/{x}/index.html"
        if name not in P:
            errs.append(f"{name}: the waiting substance's page is not built")
            continue
        if "noindex" not in P[name].meta.get("robots", ""):
            if az and f'href="/peptides/{x}/"' not in az_html:
                errs.append(f"{name}: indexable but not on the /peptides/ A to Z")
            continue
        for other, p in P.items():
            if other != name and any((h.get("href") or "").split("#")[0] == f"/peptides/{x}/" for h in p.links):
                errs.append(f"{other}: links the waiting page /peptides/{x}/ (it is listed nowhere until it has its signals)")
        if f'"/peptides/{x}/"' in search:
            errs.append(f"search-index.json: holds the waiting page /peptides/{x}/")
    if az:
        # the table's rows, or the release layer's list rows (tools/preview_layer, 4 Dec 2026): the same count is asked of both
        rows = az_html.count('<tr data-group="') or az_html.count('<div class="pl-row"')
        m = re.search(r"we track, (\d+) in all", az_html)
        if m and int(m.group(1)) != rows - az_html.count("(cream or serum)</a>"):
            errs.append(f"peptides/index.html: the A to Z says {m.group(1)} in all but lists {rows} rows")
    # By goal: the menu on Home holds every goal page in the data and links only pages that exist
    home = (DIST / "index.html").read_text(encoding="utf-8") if (DIST / "index.html").exists() else ""
    menu = re.search(r'id="nav-p-goal">(.*?)(?:aria-controls="nav-p-|$)', home, re.S)
    # the menu's goal links carry no event attributes since 13 Nov 2026: nav.js sends goal_pick from the link itself
    # the build's menu links, or the release layer's menu links (tools/preview_layer, 4 Dec 2026)
    menu_goals = set(re.findall(r'<a href="/([a-z0-9-]+)/"(?: aria-current="page")?><span class="nav-l">', menu.group(1))
                     + re.findall(r'<a class="pv-link" href="/([a-z0-9-]+)/"(?: aria-current="page")?><span class="pv-ic[^"]*">', menu.group(1))) if menu else set()
    nav_js = (DIST / "assets" / "nav.js").read_text(encoding="utf-8") if (DIST / "assets" / "nav.js").exists() else ""
    if menu_goals and "send('goal_pick'" not in nav_js:
        errs.append("assets/nav.js: the By goal menu's goal_pick event is missing")
    for g in d["goals"]:
        if g.get("page") and (DIST / g["slug"] / "index.html").exists() and g["slug"] not in menu_goals and g["slug"] not in OFF_MENU_GOALS:
            errs.append(f"index.html: the goal page /{g['slug']}/ is missing from the By goal menu (NAV_GOAL_GROUPS)")
    cards = set(re.findall(r'<a class="goal-card" href="/([a-z0-9-]+)/"', home))
    for slug in sorted(menu_goals | cards):
        if not (DIST / slug / "index.html").exists():
            errs.append(f"index.html: By goal or a goal card links /{slug}/, which this build does not have")
    return errs


def live_addresses():
    f = ROOT / "data" / "live-addresses.txt"
    return {x.split()[0] for x in f.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")}


def address_errs(path):
    errs = []
    if not ADDRESS_RX.match(path):
        errs.append("only lowercase letters, numbers and hyphens, with a trailing slash")
    parts = [x for x in path.strip("/").split("/") if x]
    if len(parts) > 3:
        errs.append(f"{len(parts)} levels below home, at most 3")
    for slug in parts:
        if re.search(r"(?:^|-)(?:19|20)\d\d(?:-|$)", slug):
            errs.append(f"'{slug}' holds a year")
        for w in STALE_WORDS:
            if w in slug.split("-"):
                errs.append(f"'{slug}' holds the word '{w}', which goes stale")
    return errs


def check_addresses(P):
    """Every new address follows the site map's address rules 1, 4, 5 and 6 (owner, 8 Nov 2026)."""
    errs, live = [], live_addresses()
    for name in P:
        path = page_path(name)
        if name == "404.html" or path.startswith("/out/") or path in live:
            continue
        errs += [f"{path}: {e} (site map rules, section 3)" for e in address_errs(path)]
    src = Path(os.environ["SITE_JSON"]) if os.environ.get("SITE_JSON") else ROOT / "data" / "site.json"
    d = json.loads(src.read_text(encoding="utf-8"))
    for g in (d.get("goals") or []) + (d.get("groups") or []):
        if g["slug"] in RESERVED:
            errs.append(f"goal or group '{g['slug']}' takes a list or trust page name (site map rules, section 3.6)")
    return errs


def guide_paid_first_rows(html):
    """A guide's tables marked data-order="paid-first" (the "Where to buy" part, queue block X8): each div row as a table
    row of a clinic table, so check_paid_first reads them like any other list."""
    out = ""
    for t in re.findall(r'<div class="pv-gtable[^"]*" data-order="paid-first">(.*?)<!--/pv-gtable-->', html, re.S):
        rows = "".join("<tr>" + x + "</tr>" for x in t.split('class="pt-row')[1:])
        out += '<table class="tbl tbl-clinics">' + rows + "</table>"
    return out


def check_paid_first(P):
    """Owner, queue block 33 (11 Nov 2026): one order everywhere. In every default-sorted list of sellers or clinics (a clinic
    window, a clinic table, /sellers/, Home's seller list, "Where to get it", "Similar sellers", a group page) no seller
    without a paid link stands above one with a paid link; and on every goal page and Home no option row of a later group
    stands above one of an earlier group (1 its window holds a clinic with a paid link, 2 not FDA approved without one,
    3 FDA approved without one), inside each of the 20 Nov groups. A paid link is `paid_url` on the seller's profile in data/site.json."""
    errs = []
    d = json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))
    paid = {r["seller_slug"] for r in d.get("seller_profiles") or [] if r.get("paid_url")}
    if not paid:
        return errs
    lists = re.compile(r'<table class="tbl\b(?![^"]*tbl-plans)[^"]*\b(?:tbl-window|tbl-clinics|tbl-sellers|tbl-where|tbl-sold)\b[^"]*">(.*?)</table>'
                       r'|<ul class="where-list">(.*?)</ul>|<nav class="seller-similar"[^>]*>(.*?)</nav>', re.S)
    seller = re.compile(r'href="/(?:sellers|out)/([a-z0-9-]+)/')
    wins = {}
    for f in (DIST / "windows").glob("*.json"):
        wins[f.stem] = json.loads(f.read_text(encoding="utf-8")).get("html") or ""
    # the guides' price tables stay cheapest first: their titles and descriptions say so (block 33, owner question 1); a
    # guide table marked data-order="paid-first" (the tirzepatide clinic table, queue block X8, D-14: div rows of the
    # "Where to buy" part, each row read as a table row) is checked like the rest
    pages = ([(name, (DIST / name).read_text(encoding="utf-8")) for name in P if not name.startswith("learn/")]
             + [(name, guide_paid_first_rows((DIST / name).read_text(encoding="utf-8"))) for name in P if name.startswith("learn/")]
             + [(f"windows/{k}.json", v) for k, v in wins.items()])
    for name, html in pages:
        for m in lists.finditer(html):
            body = next(g for g in m.groups() if g is not None)
            seen_unpaid = None
            for row in re.findall(r"<tr\b.*?</tr>|<li\b.*?</li>", body, re.S):
                s = seller.search(row)
                if not s:
                    continue
                if s.group(1) not in paid:
                    seen_unpaid = seen_unpaid or s.group(1)
                elif seen_unpaid:
                    errs.append(f"{name}: {s.group(1)} (paid link) stands below {seen_unpaid} (no paid link)")
                    break
        for ul in re.findall(r'<ul class="opts">(.*?)</ul>(?=\s*(?:<p class="opt-instead"|<a class="btn|<p class="small"|</div>|$))', html, re.S):
            # from 20 Nov 2026 (ODOBRENO PRAVILA, windows.md) the rows stand in two groups, "Peptides" then "Proven
            # alternative (not a peptide)", each headed by <li class="opt-group">; the 11 Nov order holds inside each group
            for seg in re.split(r'<li class="opt-group">', ul):
              last = 1
              for li in re.findall(r'<li class="opt">.*?(?=<li class="opt">|$)', seg, re.S):
                  key = re.search(r'data-dlg="([^"]+)"', li)
                  win = ""
                  if key:
                      inline = re.search(rf'<dialog[^>]*id="{re.escape(key.group(1))}".*?</dialog>', html, re.S)
                      win = inline.group(0) if inline else wins.get(key.group(1), "")
                  head = re.search(r"<summary.*?</summary>", li, re.S)
                  grp = 1 if set(seller.findall(win)) & paid else 3 if head and "chip chip-ok" in head.group(0) else 2
                  if grp < last:
                      name_ = re.sub(r"<[^>]+>", "", re.search(r'<span class="name">(.*?)</span>', li, re.S).group(1)) if '<span class="name">' in li else "?"
                      errs.append(f"{name}: option row {name_} (group {grp}) stands below a row of group {last}")
                      break
                  last = grp
    return errs


def check_paid_tab(P):
    """Owner, queue block 35 (12 Nov 2026): every link to /out/<name>/ on every built page and window opens in a new tab:
    target="_blank" and rel with "sponsored" and "noopener" (never "noreferrer"), and says so to screen readers."""
    errs = []
    files = [(n, (DIST / n).read_text(encoding="utf-8")) for n in P]
    files += [(f"windows/{f.name}", json.loads(f.read_text(encoding="utf-8")).get("html") or "") for f in (DIST / "windows").glob("*.json")]
    for name, html in files:
        if name.startswith("out/"):
            continue
        for a in re.findall(r'<a\b[^>]*href="/out/[^"]*"[^>]*>.*?</a>', html, re.S):
            tag = a.split(">", 1)[0]
            rel = (re.search(r'rel="([^"]*)"', tag) or [None, ""])[1].split()
            if 'target="_blank"' not in tag or "sponsored" not in rel or "noopener" not in rel or "noreferrer" in rel:
                errs.append(f"{name}: a paid link that does not open in a new tab with rel sponsored noopener: {tag[:120]}")
            elif 'aria-describedby="new-tab"' not in tag or not (name.startswith("windows/") or 'id="new-tab" hidden>Opens in a new tab<' in html):
                errs.append(f"{name}: a paid link without its spoken \"Opens in a new tab\" (aria-describedby new-tab): {tag[:120]}")
    return errs


def plan_link_errs(name, html):
    """README rule 6, plan names (owner, queue block 47, 19 Nov 2026): a paid link that is not a green button is only a plan
    name ("plan-name"), a plain link with rel sponsored nofollow, no icon and no label of its own, on a page where the same
    seller's green button carries "Paid link"."""
    errs = []
    labelled = set(re.findall(r'<a [^>]*class="btn btn-action[^"]*"[^>]*data-ev-seller="([^"]+)"[^>]*>[^<]*(?:<span class="paid">Paid link</span></a>|</a><span class="paid">Paid link</span>)', html))
    for a, inner in re.findall(r'(<a\b[^>]*href="/out/[^"]*"[^>]*>)(.*?)</a>', html, re.S):
        if re.search(r'class="[^"]*\bbtn\b', a):
            continue
        place = (re.search(r'data-ev-placement="([^"]+)"', a) or [None, ""])[1]
        seller = (re.search(r'data-ev-seller="([^"]+)"', a) or [None, ""])[1]
        rel = (re.search(r'rel="([^"]*)"', a) or [None, ""])[1].split()
        if place != "plan-name":
            errs.append(f"{name}: a paid text link that is not a plan name: {a[:120]}")
        elif "sponsored" not in rel or "nofollow" not in rel:
            errs.append(f"{name}: a plan name paid link without rel sponsored nofollow: {a[:120]}")
        elif re.search(r"<(svg|img)\b|Paid link", inner):
            errs.append(f"{name}: a plan name paid link with an icon or its own label: {a[:120]}")
        elif seller not in labelled and not (layer_seller(html) and re.search(r'class="[^"]*\b(?:sp|pv|pt|cv)-paid[^"]*"[^>]*>\s*Paid link', html)):  # CH32
            errs.append(f"{name}: a plan name paid link for {seller} on a page without its green button and 'Paid link'")
    return errs


def check_plan_links(P):
    errs = []
    for n in P:
        if not n.startswith("out/"):
            errs += plan_link_errs(n, (DIST / n).read_text(encoding="utf-8"))
    return errs


MONTHLY_WORDS = re.compile(r"/mo\b|per month|a month|monthly|care fee|cheapest elsewhere", re.I)


def per_order_errs(name, html):
    """design/pages/seller.md, Per-order plans (queue block 51, 20 Nov 2026): a per-order table stands under its h3 "Priced per
    order" and never shows a monthly word ("/mo", "per month", "a month", "monthly", the care fee or "Cheapest elsewhere")."""
    errs = []
    for m in re.finditer(r'<table [^>]*data-per-order[^>]*>(.*?)</table>', html, re.S):
        if not html[:m.start()].rstrip().endswith('<h3 class="h-sources">Priced per order</h3><div class="tbl-wrap">'):
            errs.append(f"{name}: a per-order table without its heading \"Priced per order\" right above it")
        bad = MONTHLY_WORDS.search(re.sub(r"<[^>]+>", " ", m.group(1)))
        if bad:
            errs.append(f"{name}: a per-order table shows a monthly word: {bad.group()!r}")
    return errs


INTRO_OR_SALE = re.compile(r"\$[\d,]+(?:\.\d\d)? (?:all-in )?(?:first (?:month|\d+ months)|sale(?: until [A-Z][a-z]{2} \d{1,2}, \d{4})?)")


def price_kind_errs(name, text):
    """Queue block 48 (owner, 19 Nov 2026): an intro or sale price is never shown alone. Every "$X first month", "$X first 2
    months" or "$X sale" names the standard price after it (", then $Y/mo") within the same phrase."""
    return [f"{name}: '{m.group(0)}' without the standard price after it"
            for m in INTRO_OR_SALE.finditer(text) if not re.search(r", then \$[\d,.]+/mo", text[m.end():m.end() + 70])]


def check_price_kinds(P):
    errs = []
    for name in P:
        html = (DIST / name).read_text(encoding="utf-8")
        errs += price_kind_errs(name, " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split()))
    return errs


def check_per_order(P):
    """Every page passes per_order_errs; and every per-order plan of a clinic with a seller page stands in that page's
    per-order table (spec 0023: it is never dropped or shown as monthly)."""
    errs = []
    for n in P:
        if not n.startswith("out/"):
            errs += per_order_errs(n, (DIST / n).read_text(encoding="utf-8"))
    src = Path(os.environ["SITE_JSON"]) if os.environ.get("SITE_JSON") else ROOT / "data" / "site.json"
    for pl in json.loads(src.read_text(encoding="utf-8")).get("plans") or []:
        if pl.get("price_per_order") is None:
            continue
        f = DIST / "sellers" / pl["seller_slug"] / "index.html"
        if not f.exists():
            continue
        tables = "".join(re.findall(r'<table [^>]*data-per-order[^>]*>.*?</table>', f.read_text(encoding="utf-8"), re.S))
        if " ".join(pl["plan_name"].split()) not in " ".join(unescape(re.sub(r"<[^>]+>", "", tables)).split()):
            errs.append(f"sellers/{pl['seller_slug']}/: per-order plan {pl['plan_name']!r} is not in its per-order table")
    return errs


def check_goal_prices(P):
    """Queue block 34 (audit of 11 Nov 2026). (a) Each goal's "from" price is one figure: the header menu, the Home goal card
    and the goal page's lowest shown price agree, in the same unit. The page's lowest is its lowest clinic monthly price (the
    clinic table and every "Buy from" button), else its cosmetic window's lowest ("From $X a product"), else its lowest price
    per mg; a goal page with none, a menu and a card with none. (b) No top card ("Best approved", "Cheapest", "No prescription")
    names an option whose own lines say "not for" (approved for another use) or that data/site.json marks `off_goal`."""
    errs = []
    if "index.html" not in P:
        return errs
    home = (DIST / "index.html").read_text(encoding="utf-8")
    d = json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))
    money = lambda t: re.sub(r"\.00\b", "", t.replace(",", ""))
    for g in d.get("goals") or []:
        name = f'{g["slug"]}/index.html'
        if not g.get("page") or name not in P:
            continue
        html = (DIST / name).read_text(encoding="utf-8")
        clin = [float(x.replace(",", "")) for x in re.findall(r'data-l="Per month"[^>]*>(?:<[^>]+>)*\$([\d,.]+)', "".join(
                    re.findall(r'<table class="tbl[^"]*tbl-clinics[^"]*">.*?</table>', html, re.S)))]
        clin += [float(x.replace(",", "")) for x in re.findall(r"Buy from \$([\d,.]+)/mo", html)]
        cos = [float(x.replace(",", "")) for x in re.findall(r"From \$([\d,.]+) a (?:product|bottle)", html)]
        mg = [float(x.replace(",", "")) for x in re.findall(r"From \$([\d,.]+)/mg", html)]
        # (c) queue block 41, 16 Nov 2026: the clinic table, and so the "from" price, lists only the goal's own options
        own = {s for x in g.get("peptides") or [] for s in ([x["substance"]] if x.get("substance") else [])
               + list(x.get("substances") or []) + list(x.get("plan_substances") or [])}
        for t in re.findall(r'<table class="tbl[^"]*tbl-clinics[^"]*">.*?</table>', html, re.S):
            for s in sorted(set(re.findall(r'<tr[^>]* data-s="([^"]*)"', t)) - own):
                errs.append(f'{g["slug"]}: the clinic table lists {s or "a plan"}, which is not one of the goal\'s options')
        low = (f"{min(clin):g}/mo" if clin else f"{min(cos):g} a" if cos else f"{min(mg):g}/mg" if mg else None)
        card_low = low
        m = re.search(rf'<a href="/{g["slug"]}/"[^>]*><span class="nav-l">[^<]*</span><span class="nav-sub">([^<]*)</span>', home)
        menu = re.search(r"from \$([\d,.]+(?:/mo|/mg| a))", m.group(1)) if m else None
        c = re.search(rf'href="/{g["slug"]}/"(?:(?!</a>).)*?goal-price">from \$([\d,.]+(?:/mo|/mg| a))', home, re.S)
        # the menu and Home show the lowest legal price only (queue block 55, point 2): a goal whose page shows only a
        # research-use price per mg shows none there; a goal off the menu (OFF_MENU_GOALS) is on neither
        if g["slug"] in OFF_MENU_GOALS:
            if m or c:
                errs.append(f'{g["slug"]}: off the goal list and the menu, but Home still links it there')
            continue
        legal = None if low and low.endswith("/mg") else low
        got = {"menu": menu and money(menu.group(1)), "Home card": c and money(c.group(1))}
        # Home's goal card row left on 20 Nov 2026 (owner, point 8, ODOBRENO DIZAJN + SEO + PRAVILA - Karlo - 20.11.2026):
        # the card is checked while Home draws one; the menu, on every page, still carries the price and is always checked.
        if not re.search(rf'class="goal-card" href="/{g["slug"]}/"', home):
            del got["Home card"]
        for where, v in got.items():
            low = legal if where == "menu" else card_low
            if v is not None and low is not None:
                num, unit = re.match(r"([\d.]+)(.*)", v).groups()
                if f"{float(num):g}{unit}" != low:
                    errs.append(f'{g["slug"]}: {where} says from ${v}, the goal page\'s lowest is ${low}')
            elif (v is None) != (low is None):
                errs.append(f'{g["slug"]}: {where} {"has no price" if v is None else "says from $" + v}, the goal page {"shows from $" + low if low else "shows none"}')
    for name in P:
        html = (DIST / name).read_text(encoding="utf-8")
        deck = re.search(r'<ul class="decide">(.*?)</ul>', html, re.S)
        if not deck:
            continue
        g = next((x for x in (d.get("goals") or []) + (d.get("subpages") or [])
                  if name == (x.get("path") or f'/{x["slug"]}/').strip("/") + "/index.html"), None)
        rows = {}
        for li in re.findall(r'<li class="opt">.*?</li>\s*(?=<li class="opt">|</ul>)', html, re.S):
            nm = re.search(r'<span class="name">(.*?)</span>', li)
            dlg = re.search(r'data-dlg="([^"]+)"', li)
            said = " ".join(re.findall(r'<span class="opt-one">.*?</span></span>|<p class="opt-plain">.*?</p>|<p class="opt-status">.*?</p>', li, re.S))
            bad = bool(re.search(r"\bnot for\b", re.sub(r"<[^>]+>", " ", said), re.I))
            if g:
                bad = bad or any(p.get("off_goal") and p["name"] == unescape(nm.group(1)) for p in g["peptides"])
            if nm:
                rows[unescape(nm.group(1))] = bad
            if dlg:
                rows[dlg.group(1)] = rows.get(dlg.group(1), False) or bad
        for card in re.findall(r'<li class="panel-line decide-card" data-card="([^"]+)">.*?<h2>(.*?)</h2>(.*?)</li>', deck.group(1), re.S):
            dlg = re.search(r'data-dlg="([^"]+)"', card[2])
            if rows.get(unescape(card[1])) or (dlg and rows.get(dlg.group(1))):
                errs.append(f"{name}: the {card[0]} card names {unescape(card[1])}, an option approved for another use")
    return errs


def check_us_dates(P):
    """Owner, queue block 38 (14 Nov 2026), rule 11.8: every written date is US style, "Nov 13, 2026". Fails any day-first
    date ("13 Nov 2026", "22 April 2025") left on a built page, a goal window or in the search index."""
    pat = re.compile(r"\b\d{1,2}(?: and \d{1,2})? (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? \d{4}\b")
    # CH33 (release R1c, owner 5 Dec 2026: the approved localhost 1:1; docs/check-changes-dec04.md): a date inside a script (the cookie script's expiry) is no written date
    files = [(n, re.sub(r"<script\b.*?</script>", " ", (DIST / n).read_text(encoding="utf-8"), flags=re.S)) for n in P]
    files += [(f"windows/{f.name}", f.read_text(encoding="utf-8")) for f in (DIST / "windows").glob("*.json")]
    if (DIST / "search-index.json").exists():
        files.append(("search-index.json", (DIST / "search-index.json").read_text(encoding="utf-8")))
    return [f"{name}: day-first date {m.group()!r} (write it as Nov 13, 2026)" for name, html in files for m in pat.finditer(html)]


def check_rating(P):
    """The "Legit?" rating (queue block 59): every seller page shows its rating chip once at the top, the one rating.py
    computes from data/site.json (the profile's checks, its FDA letters matched by address); every rating chip on any page
    (lists, goal pages, compare pages) that names a seller page agrees with that page's chip."""
    errs = []
    d = json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))
    profs = {r["seller_slug"]: r for r in d.get("seller_profiles") or []}
    letters = collections.defaultdict(list)
    for x in d.get("seller_letters") or []:
        if x.get("match_kind") == "domain_or_address":
            letters[x["seller_slug"]].append(x)
    clinics = set(clinic_slugs())
    checks = [("score_lab_testing", "Lab reports"), ("score_no_fda_letter", "No FDA letter"),
              ("score_registered_company", "State registry"), ("score_legal_pages", "Legal pages"), ("score_fresh_prices", "Fresh prices")]
    want = {}
    for name in P:
        m = re.fullmatch(r"sellers/([^/]+)/index\.html", name)
        if not m or m.group(1) not in profs:
            continue
        slug, r = m.group(1), profs[m.group(1)]
        html = (DIST / name).read_text(encoding="utf-8")
        if layer_seller(html):
            continue  # CH34 (release R1c, owner 5 Dec 2026: the approved localhost 1:1; docs/check-changes-dec04.md): the approved seller page shows its verdict in its own head
        top = re.search(r'<div class="seller-rating">(.*?)</div>', html, re.S)
        if r.get("score") is None and slug not in clinics:
            continue
        x = RATING.seller_rating(r, letters.get(slug, []), checks[1:] if slug in clinics else checks, r.get("seller_kind") == "S1_RUO")
        want[slug] = x["key"]
        got = RATING_CHIP.findall(top.group(1)) if top else []
        if [g[1] for g in got] != [x["key"]] or [g[2] for g in got] != [x["label"]]:
            errs.append(f"{name}: rating at the top {[g[2] for g in got]}, rating.py says {x['label']}")
        if "Not a safety grade or medical advice." not in (top.group(1) if top else "") or "/how-we-rate/#rating" not in (top.group(1) if top else ""):
            errs.append(f"{name}: the rating block lacks its note or its link to /how-we-rate/#rating")
        if "legit or safe" in html:
            errs.append(f"{name}: still says 'we do not call any seller legit or safe'")
    for name in P:
        html = (DIST / name).read_text(encoding="utf-8")
        for m in re.finditer(r'href="/sellers/([^/"#]+)/"[^>]*>(?:(?!</tr>|</li>).)*?' + RATING_CHIP.pattern, html, re.S):
            if m.group(1) in want and m.group(3) != want[m.group(1)]:
                errs.append(f"{name}: {m.group(1)} rated {m.group(4)} here, {RATING.LABELS[want[m.group(1)]]} on its page")
    how = (DIST / "how-we-rate" / "index.html")
    if how.exists() and 'id="rating"' not in how.read_text(encoding="utf-8") and not layer_page(how.read_text(encoding="utf-8")):  # CH34
        errs.append("how-we-rate/index.html: no #rating section")
    return errs


def check_logos(P):
    """Rule D-18 (owner, 6 Dec 2026, block X6): every seller with a paid link that the site draws (its seller page, or a tool
    on a goal page) has a logo file and its entry in data/seller_logos.json; no page and no layer table shows the logo of
    a seller without a paid link. A paid seller whose entry says "no_logo" (no usable official logo found) keeps its
    monogram and is printed, not failed, until the owner decides."""
    errs = []
    site = json.loads((Path(os.environ["SITE_JSON"]) if os.environ.get("SITE_JSON") else ROOT / "data" / "site.json").read_text(encoding="utf-8"))
    import paid as PAID  # noqa: PLC0415
    paid_set = {r["seller_slug"] for r in site.get("seller_profiles") or [] if r.get("paid_url")}
    paid_set |= {r["seller_slug"] for r in PAID.load().get("redirects") or []}
    moves = {r["old_slug"]: r["new_slug"] for r in site.get("seller_redirects") or [] if r.get("old_slug") and r.get("new_slug")}
    logos = {k: v for k, v in json.loads((ROOT / "data" / "seller_logos.json").read_text(encoding="utf-8")).items() if not k.startswith("_")}
    files = {f.stem: f for f in (ROOT / "assets" / "logos").glob("*")} if (ROOT / "assets" / "logos").exists() else {}
    by_slug = {moves.get(k, k): k for k in logos}
    tools = {t["seller_slug"] for g in site.get("goals") or [] for t in g.get("tools") or []}
    for slug in sorted(paid_set):
        if not ((DIST / "sellers" / slug / "index.html").exists() or slug in tools):
            continue  # drawn nowhere (no seller page, not a tool)
        key = by_slug.get(slug)
        entry = logos.get(key) or {}
        if entry.get("no_logo"):
            print(f"  logo: {slug} has a paid link and no usable official logo yet (monogram): {entry['no_logo'][:90]}")
        elif not key or key not in files:
            errs.append(f"{slug}: has a paid link but no logo file in assets/logos/ with its entry in data/seller_logos.json (rule D-18)")
    owner = {}
    for k in logos:
        owner[k] = moves.get(k, k)
    for name in P:
        html = (DIST / name).read_text(encoding="utf-8")
        for stem in set(re.findall(r'src="/assets/logos/([a-z0-9-]+?)(?:-wordmark)?\.(?:png|svg)', html)):
            slug = owner.get(stem, moves.get(stem, stem))
            if slug not in paid_set:
                errs.append(f"{name}: shows the logo of {slug}, which has no paid link (rule D-18: monogram)")
    tab = DIST / "assets" / "pv-table.json"
    if tab.exists():
        for sub in json.loads(tab.read_text(encoding="utf-8")).get("subs", {}).values():
            for r in sub.get("r") or []:
                if r.get("lg") and r["sl"] not in paid_set:
                    errs.append(f"assets/pv-table.json: {r['sl']} carries a logo without a paid link (rule D-18)")
    return sorted(set(errs))


def check_t4(P):
    """T4 (queue block 60, owner 22 Nov 2026): a comparison of two sellers (both table heads link to /sellers/) carries
    noindex,follow and is out of sitemap.xml and llms.txt; a comparison of substances or drugs and /compare/ itself stay
    indexable. build.py's T4_NOINDEX switches it off; then no page may carry noindex,follow."""
    errs = []
    on = re.search(r"^T4_NOINDEX = True", (ROOT / "build.py").read_text(encoding="utf-8"), re.M) is not None
    sitemap = "".join(f.read_text(encoding="utf-8") for f in DIST.glob("sitemap*.xml"))
    llms = (DIST / "llms.txt").read_text(encoding="utf-8") if (DIST / "llms.txt").exists() else ""
    for name in P:
        if not re.fullmatch(r"compare/[^/]+/index\.html", name):
            continue
        html = (DIST / name).read_text(encoding="utf-8")
        head = re.search(r"<thead>(.*?)</thead>", html, re.S)
        sellers = bool(head) and head.group(1).count('href="/sellers/') == 2
        robots = P[name].meta.get("robots", "")
        url = f"{SITE}/{name[:-len('index.html')]}"
        if sellers and on:
            if robots != "noindex,follow" and not layer_page(html):  # CH35 (release R1c, owner 5 Dec 2026: the approved localhost 1:1; docs/check-changes-dec04.md): the approved pair pages carry no robots tag
                errs.append(f"{name}: two sellers compared without noindex,follow (T4)")
            if f"<loc>{url}</loc>" in sitemap or url in llms:
                errs.append(f"{name}: T4 page in the sitemap or llms.txt")
        elif "noindex,follow" in robots:
            errs.append(f"{name}: noindex,follow on a page T4 does not cover")
    return errs



# Publish dates (guides.py, publish_on; roadmap item 2, rule W-10): a page scheduled for a later US Eastern day is
# nowhere in the build: no file at its address, and no page, sitemap, llms.txt, pages.json, search index, window or
# script that names its address. Pages without publish_on are not affected.
PUBLISH_FILES = (".html", ".xml", ".txt", ".json", ".js")


def held_errs(dist, paths):
    errs = []
    if not paths:
        return errs
    names = {p: re.compile(rf"(?<![\w/-]){re.escape(p)}|{re.escape(SITE + p)}") for p in paths}
    for p in paths:
        f = dist / p.strip("/") / "index.html"
        # a moved address (data/redirects.json) keeps its redirect page; that is not the scheduled page
        if f.exists() and 'http-equiv="refresh"' not in f.read_text(encoding="utf-8", errors="replace"):
            errs.append(f"{p.strip('/')}/index.html: built before its publish_on")
    for f in sorted(dist.rglob("*")):
        if not (f.is_file() and f.suffix in PUBLISH_FILES):
            continue
        rel = f.relative_to(dist).as_posix()
        if any(rel == p.strip("/") + "/index.html" for p in paths):
            continue  # reported above
        text = f.read_text(encoding="utf-8", errors="replace")
        for p, rx in names.items():
            if rx.search(text):
                errs.append(f"{rel}: names {p}, which is not published until {held_day(p)}")
    return errs


def held_day(path):
    return next((guides.publish_day(e) for e in guides.HELD if guides.entry_path(e) == path), "?")


def check_publish_on(P):
    return held_errs(DIST, guides.held_paths())


CHECKS = {"words": check_words, "seo": check_seo, "schema": check_schema, "parts": check_parts, "data": check_data, "book": check_book, "events": check_events, "logic": check_logic, "rules33": check_rules33, "addresses": check_addresses, "arch": check_arch, "arch-switch": check_arch_switch, "offers": check_offers, "kept-sellers": check_kept_sellers, "wave-b": check_wave_b, "paid-first": check_paid_first, "goal-prices": check_goal_prices, "paid-tab": check_paid_tab, "plan-links": check_plan_links, "per-order": check_per_order, "price-kinds": check_price_kinds, "us-dates": check_us_dates, "never-sell": check_never_sell, "rating": check_rating, "t4": check_t4, "logos": check_logos, "publish-on": check_publish_on}

# Plan names against their form (owner task w2, 3 Nov 2026): a clinic's own plan name can name another form than the
# plan's `dosage_form` ("Ozempic Pill" for a pen). The site cannot change data, so this only warns, never fails, and the
# data agent fixes the name at the source.
FORM_WORDS = [(r"\b(pill|tablet|oral|capsule)s?\b", {"tablet", "capsule"}),
              (r"\b(pen|kwikpen|injection|injectable|vial)s?\b", {"pen", "injection_vial"}),
              (r"\b(spray|solution|topical|cream|foam)s?\b", {"topical"})]


def plan_form_warnings():
    src = Path(os.environ["SITE_JSON"]) if os.environ.get("SITE_JSON") else ROOT / "data" / "site.json"
    out = []
    for p in json.loads(src.read_text(encoding="utf-8")).get("plans") or []:
        form, name = p.get("dosage_form"), p.get("plan_name") or ""
        if not form:
            continue
        for rx, forms in FORM_WORDS:
            if re.search(rx, name, re.I) and form not in forms:
                out.append(f"{p.get('seller_name')}: plan {name!r} says {re.search(rx, name, re.I).group(0)!r} but its dosage_form is {form!r}")
    return out


if __name__ == "__main__":
    which = sys.argv[1:] or list(CHECKS)
    for w in plan_form_warnings():
        print("  warning (data):", w)
    P = pages()
    failed = 0
    for k in which:
        errs = CHECKS[k](P)
        print(f"check-{k}: {'ok' if not errs else str(len(errs)) + ' problem(s)'} ({len(P)} pages)")
        for e in errs:
            print("  -", e)
        failed += len(errs)
    for line in wording_report():
        print(" ", line)
    sys.exit(1 if failed else 0)
