"""Restart design for the four people sites (local preview only).

Reads the pass 9 pages kept in restart/src/<site>/ and writes the new layout into
local-preview/<site>/: a card home page (Mobbin 21), a megamenu built like the one on
peptidechooser.com, and one page per section instead of one long page.
All texts, prices and links come from the source pages; menu and card labels are in SITES.

Usage: python3 build_site.py            (all four sites)
Roll back: copy restart/src/<site>/ over local-preview/<site>/.
"""
import json
import copy
import os
import pathlib
import re
import hims
import stats
import prices
import articles
import paid
import shutil

from bs4 import BeautifulSoup

HERE = pathlib.Path(__file__).parent
SRC = HERE / "src"
OUT = HERE / os.environ.get("PFX_OUT", "out")   # staging; copy to local-preview/<site>/ once checked
ICONS = HERE / "icons"

SITES = {
    "skin": dict(
        tone="#a8734f", tone_d="#8a5a3a", bg="#f7f1e9", card="#efe6da", card_h="#e9ddce", line="#e2d6c7",
        ink="#1d1a17", soft="#6f655b", white="#fffdfa", shadow="80,50,20",
        pf="products", pf_label="Serums", cta="Compare serums",
        pages=dict(compare="/products/peptide-serums/", picks="/products/",
                   types="/peptides/", extra="/learn/price-per-ml/",
                   research="/learn/research/", faq="/learn/questions/"),
        extra_id="label",
        subs=[("/peptides/argireline/", "Argireline", "argireline", "What it is and the proof"),
              ("/peptides/matrixyl/", "Matrixyl", "matrixyl", "What it is and the proof")],
        sub_label="Peptides",
        labels=dict(compare=("Compare", "serums", "All serums in one table"),
                    picks=("Three to", "start with", "Our picks and why"),
                    types=("The 4", "types", "Skin peptides by what they do"),
                    extra=("Price", "per ml", "How to read the label"),
                    research=("The", "research", "Studies, in plain words"),
                    faq=("Questions", "people ask", "Short, plain answers")),
        extra_icon="price", transpose=True, see="See serum",
        ticks=("Peptide type", [("Signal", "Signal peptides (Matrixyl family)"), ("copper", "Copper peptides (GHK-Cu)"),
                                ("Argireline", "Argireline")], "Peptides inside"),
        promo=("Not sure where to start?", "Three serums we picked, each with the reason and the price."),
    ),
    "hair": dict(
        tone="#6f7d4f", tone_d="#566239", bg="#f4f2e9", card="#e9e7d8", card_h="#e0deca", line="#dcd9c6",
        ink="#1c1d17", soft="#66685a", white="#fdfdf8", shadow="50,60,20",
        pf="products", pf_label="Prices", cta="Compare prices",
        pages=dict(compare="/products/", picks="/products/",
                   types="/peptides/", extra="/compare/minoxidil-vs-peptides/",
                   research="/learn/research/", faq="/learn/questions/"),
        extra_id="vs",
        subs=[("/peptides/copper-peptides/", "Copper peptides", "copper", "What they are and the proof"),
              ("/concerns/postpartum-hair-loss/", "After pregnancy", "postpartum", "Hair loss after a baby")],
        sub_label="Topics",
        labels=dict(compare=("Compare", "prices", "All options in one table"),
                    picks=("Three ways", "to start", "Our picks and why"),
                    types=("Peptides in", "hair serums", "What is in the bottle"),
                    extra=("Peptides or", "minoxidil", "How they compare"),
                    research=("The", "research", "Studies, in plain words"),
                    faq=("Questions", "people ask", "Short, plain answers")),
        extra_icon="versus", transpose=False, see="See offer", ticks=None,
        promo=("Not sure where to start?", "Three ways to begin, each with the reason and the price."),
    ),
    "energy": dict(
        tone="#c0781a", tone_d="#96590c", bg="#faf4e8", card="#f2e8d3", card_h="#ecdfc4", line="#e6dac1",
        ink="#1f1a12", soft="#6e6452", white="#fffdf8", shadow="90,60,10",
        pf="clinics", pf_label="Clinics", cta="Compare clinics",
        pages=dict(compare="/clinics/", picks="/clinics/",
                   types="/treatments/", extra="/learn/fatigue-blood-tests/",
                   research="/learn/research/", faq="/learn/questions/"),
        extra_id="causes",
        subs=[("/peptides/mots-c/", "MOTS-c", "motsc", "What it is and the proof"),
              ("/peptides/ss-31/", "SS-31", "ss31", "What it is and the proof")],
        sub_label="Topics",
        labels=dict(compare=("Compare", "clinics", "All plans in one table"),
                    picks=("Three plans", "to compare", "Our picks and why"),
                    types=("What clinics", "sell", "The products, one by one"),
                    extra=("Causes and", "blood tests", "What a doctor checks first"),
                    research=("The", "research", "Studies, in plain words"),
                    faq=("Questions", "people ask", "Short, plain answers")),
        extra_icon="causes", transpose=False, see="See offer", ticks=None,
        promo=("Not sure where to start?", "Three clinic plans we picked, each with the reason and the price."),
    ),
    "men": dict(
        tone="#3f5f7a", tone_d="#2d475e", bg="#f2f4f5", card="#e4e9ed", card_h="#d9e0e6", line="#d5dde3",
        ink="#161b20", soft="#5b6670", white="#fcfdfe", shadow="20,40,60",
        pf="clinics", pf_label="Clinics", cta="Compare clinics",
        pages=dict(compare="/clinics/", picks="/clinics/",
                   types="/concerns/", research="/learn/research/", faq="/learn/questions/"),
        extra_id=None,
        subs=[("/concerns/muscle-growth/", "Muscle growth", "muscle", "What works and the proof"),
              ("/concerns/testosterone/", "Testosterone", "testosterone", "What works and the proof")],
        sub_label="Topics",
        labels=dict(compare=("Compare", "clinics", "All plans in one table"),
                    picks=("Three plans", "to compare", "One per goal, and why"),
                    types=("Peptides", "by goal", "What is sold for what"),
                    research=("The", "research", "Studies, in plain words"),
                    faq=("Questions", "people ask", "Short, plain answers")),
        extra_icon=None, transpose=False, see="See offer", ticks=None,
        promo=("Not sure where to start?", "Three clinic plans we picked, each with the reason and the price."),
    ),
}

# which source sections go on which new page
PAGE_SECTIONS = dict(compare=["compare", "about"], picks=["picks"], types=["types", "glance", "can"],
                     extra=["__extra__"], research=["research"], faq=["faq"])
import time
VER = str(int(time.time()))  # stops the browser showing an old stylesheet
HUBS = set()  # folder addresses that open a page on the site being built
FOLDER_NAMES = dict(products="Products", clinics="Clinics", learn="Learn", compare="Compare",
                    peptides="Peptides", concerns="Concerns", treatments="Treatments")


def soup_of(path):
    return BeautifulSoup(path.read_text(), "html.parser")


def inner(tag):
    return tag.decode_contents() if tag else ""


def two_tone(h):
    """<h2>All serums <em>compared</em></h2> -> inner html; em keeps the tone colour."""
    return inner(h).strip()


def icon(site, name):
    return f"/img/g-{name}.webp"


_SRC = {}


def _src(site):
    if site not in _SRC:
        _SRC[site] = prices.apply(site, soup_of(SRC / site / "index.html"))
    return _SRC[site]


def header(site, cfg):
    p, L = cfg["pages"], cfg["labels"]

    def mi(key, href=None, title=None, ic=None, sub=None):
        if key:
            a, b, sub = L[key]
            title, href = f"{a} {b}", p[key]
            ic = {"extra": cfg["extra_icon"], "faq": "answers"}.get(key, key)
        return (f'<a class="rs-mi" href="{href}"><img src="{icon(site, ic)}" alt="" width="48" height="48">'
                f'<span><b>{title}</b></span></a>')

    # the megamenu follows the folders of the URL plan: group 1 = /products/ or /clinics/ (prices),
    # group 2 = /peptides/ and /concerns/ (topic pages), group 3 = /learn/ and /compare/ (guides)
    def goal_item(g, phrase, n):
        pan = _src(site).find("section", id="picks").find(attrs={"data-panel": g})
        rows = pan.select(".pick")
        nums = [float(re.sub(r"[^0-9.]", "", r.select_one(".price .cnt").get_text()) or 0) for r in rows]
        monthly = "month" in " ".join(x.get_text() for x in pan.select(".price small")).lower()
        low = min(nums)
        frm = "$" + (f"{low:.2f}" if low % 1 else f"{int(low)}") + (" a month" if monthly else "")
        return (f'<a class="rs-mi" href="{p["picks"]}#pick-{g}"><img class="rs-ph" src="/img/{site}-tile{n}.jpg" alt="" width="48" height="48">'
                f'<span><b>{phrase}</b><small>{len(rows)} offers, from {frm}</small></span></a>')

    goals = "".join(goal_item(g, ph, n) for g, ph, n in hims.GOALS[site] if not g.startswith("/") and g != "three")
    folder = lambda u: u.strip("/").split("/")[0]
    if p["compare"] == p["picks"]:          # one folder page holds the picks and the full table
        col1 = mi("compare")
    elif p["picks"].count("/") == 2:         # the picks are the folder page, so they come first
        col1 = mi("picks") + mi("compare")
    else:
        col1 = mi("compare") + mi("picks")
    col1 += '<h5 class="rs-sub">By goal</h5>' + goals
    subs = "".join(mi(None, h, t, i, s) for h, t, i, s in cfg["subs"] if folder(h) != "compare")
    versus = "".join(mi(None, h, t, i, s) for h, t, i, s in cfg["subs"] if folder(h) == "compare")
    col2 = mi("types") + subs if folder(p["types"]) == folder(cfg["subs"][0][0]) else subs + mi("types")
    col3 = (mi("extra") if "extra" in p else "") + versus + mi("research") + mi("faq")
    return f"""<div class="rs-head" role="banner">
  <div class="rs-wrap rs-bar">
    <a class="rs-logo" href="/">peptidesfor<span>.{site}</span></a>
    <nav class="rs-nav" aria-label="Main">
      <button type="button" aria-expanded="false" aria-controls="rs-panel">{cfg['pf_label']}</button>
      <button type="button" aria-expanded="false" aria-controls="rs-panel">{cfg['sub_label']}</button>
      <button type="button" aria-expanded="false" aria-controls="rs-panel">Learn</button>
    </nav>
    <a class="rs-cta" href="{p['compare']}">{cfg['cta']}</a>
    <button type="button" class="rs-burger" aria-expanded="false" aria-controls="rs-panel">Menu</button>
  </div>
  <div class="rs-panel" id="rs-panel"><div class="rs-wrap"><div class="rs-box">
    <div><h4>{cfg['pf_label']}</h4>{col1}</div>
    <div><h4>{cfg['sub_label']}</h4>{col2}</div>
    <div data-hub="/learn/"><h4>Learn <a href="/learn/">All guides ›</a></h4>{col3}</div>
    <div class="rs-promo"><b>{cfg['promo'][0]}</b><p>{cfg['promo'][1]}</p><a href="{p['picks']}{'#pick-three' if p['picks'] == p['compare'] else ''}">{L['picks'][0]} {L['picks'][1]}</a></div>
  </div></div></div>
</div>"""


def theme_css(cfg):
    return (":root{" + "".join(f"--rs-{k.replace('_', '-')}:{cfg[k]};" for k in
            ("tone", "tone_d", "bg", "card", "card_h", "line", "ink", "soft", "white")) + f"--rs-shadow:{cfg['shadow']}" + "}")


def head(site, cfg, title, canonical, src_head):
    desc = src_head.find("meta", attrs={"name": "description"})
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{title}</title>
{desc if desc and canonical == '/' else ''}
<meta name="robots" content="noindex"/>
<link href="https://peptidesfor.{site}{canonical}" rel="canonical"/>
<link href="https://fonts.googleapis.com" rel="preconnect"/><link crossorigin="" href="https://fonts.gstatic.com" rel="preconnect"/>
<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600&amp;display=swap" rel="stylesheet"/>
<link href="/v5.css" rel="stylesheet"/><link href="/restart.css?v={VER}" rel="stylesheet"/>
<style>{theme_css(cfg)}</style>
</head>"""


def fix_links(html, site, cfg, here):
    """Old same-page anchors now live on other pages."""
    target = {}
    for key, ids in PAGE_SECTIONS.items():
        if key not in cfg["pages"]:
            continue
        for i in ids:
            i = cfg["extra_id"] if i == "__extra__" else i
            target[i] = cfg["pages"][key]
    target["quick"] = cfg["pages"]["faq"]

    def rep(m):
        pre, anchor = m.group(1), m.group(2)
        base = anchor.split("-")[0] if anchor not in target else anchor
        if anchor in target:
            url = target[anchor]
            return f'href="{url}"' if url != here else f'href="#{anchor}"'
        return m.group(0)

    html = re.sub(r'href="(/?)#([a-z0-9-]+)"', rep, html)
    return html.replace('src="img/', 'src="/img/').replace('href="v5.css"', 'href="/v5.css"')


NEXT = dict(compare=["picks", "types", "faq"], picks=["compare", "types", "faq"], types=["compare", "picks", "research"],
            extra=["compare", "types", "faq"], research=["types", "compare", "faq"])


def read_next(cfg, key):
    """Every page ends with the same 'Read next' row the guides already use."""
    items, seen = "", set()
    for k in NEXT.get(key, []):
        if k in cfg["pages"] and cfg["pages"][k] != cfg["pages"].get(key) and cfg["pages"][k] not in seen:
            seen.add(cfg["pages"][k])
            a, b, sub = cfg["labels"][k]
            items += f'<a href="{cfg["pages"][k]}"><b>{a} {b}</b><span>{sub}</span></a>'
    return f'<aside class="sidenext rs-next"><h2>Read next</h2><div class="nextrow">{items}</div></aside>'


def fix_text(html, cfg):
    """Wording that pointed at the old one-page layout ('above', 'home page') now points at the right page."""
    cmp_url = cfg["pages"]["compare"]
    html = html.replace("as in the comparison above", f'as in <a href="{cmp_url}">the comparison</a>')
    html = re.sub(r'<a([^>]*?)href="[^"]*"([^>]*)>The full comparison on the home page</a>',
                  rf'<a\1href="{cmp_url}"\2>The full comparison</a>', html)
    html = html.replace("more than any product on this page", "more than any product on this site")
    html = re.sub(r'the energy plans on our <a href="[^"]*">home page</a>',
                  f'the energy plans in <a href="{cmp_url}">our clinic comparison</a>', html)
    html = html.replace('<a class="solo" href="/">Home page</a>', '<a class="solo" href="/">Home and main pages</a>')
    return html


def crumbs(url, title):
    parts = [x for x in url.strip("/").split("/") if x]
    mid = FOLDER_NAMES.get(parts[0], parts[0].title()) if parts else ""
    if len(parts) == 1:  # a root page (About, Privacy ...) has no folder
        if parts[0] in FOLDER_NAMES or parts[0] == "treatments":  # a folder page shows the folder name, as its child pages do
            title = FOLDER_NAMES.get(parts[0], parts[0].title())
        return f'<p class="rs-crumbs"><a href="/">Home</a> <span>›</span> {title}</p>'
    if parts and f"/{parts[0]}/" in HUBS:
        mid = f'<a href="/{parts[0]}/">{mid}</a>'
    return f'<p class="rs-crumbs"><a href="/">Home</a> <span>›</span> {mid} <span>›</span> {title}</p>'


def transpose(table, cfg):
    """A short product table becomes one column per product (Mobbin 46); phones get one card per product."""
    heads = [th.get_text(" ", strip=True) for th in table.thead.find_all("th")]
    rows = []
    for tr in table.tbody.find_all("tr"):
        tds = tr.find_all("td")
        a = tds[0].find("a")
        badge = tds[0].find("span", class_="low")
        rows.append(dict(name=a.get_text(" ", strip=True), href=a["href"], rel=" ".join(a.get("rel", [])),
                         badge=badge.get_text(strip=True) if badge else "",
                         vals=[(td.find(class_="amt") or td).get_text(" ", strip=True) for td in tds[1:]]))
    n = len(rows)
    tick_col, tick_rows, tick_title = cfg["ticks"] or (None, [], "")
    groups = [("Price", [h for h in heads[1:] if h != tick_col])]
    yes = '<span class="rs-tick" role="img" aria-label="Yes"></span>'
    no = '<span class="rs-no" role="img" aria-label="No">–</span>'

    def val(r, h):
        v = r["vals"][heads.index(h) - 1]
        return f"<b>{v}</b>" if v.startswith("$") else v

    def has(r, token):
        return token.lower() in r["vals"][heads.index(tick_col) - 1].lower()

    def btn(r):
        rel = f' rel="{r["rel"]}"' if r["rel"] else ""
        return f'<a class="rs-pill" href="{r["href"]}"{rel}>{cfg["see"]}</a>'

    th = "".join(f'<th scope="col"><span class="rs-pname">{r["name"]}</span>'
                 + (f'<span class="rs-badge">{r["badge"]}</span>' if r["badge"] else '<span class="rs-badge rs-none"></span>')
                 + btn(r) + "</th>" for r in rows)
    body = ""
    cards = ["" for _ in rows]
    for title, cols in groups:
        body += f'<tr class="rs-sec"><th scope="rowgroup" colspan="{n + 1}">{title}</th></tr>'
        for h in cols:
            body += f'<tr><th scope="row">{h}</th>' + "".join(f"<td>{val(r, h)}</td>" for r in rows) + "</tr>"
            for i, r in enumerate(rows):
                cards[i] += f'<div class="rs-r"><span>{h}</span><span>{val(r, h)}</span></div>'
    if tick_rows:
        body += f'<tr class="rs-sec"><th scope="rowgroup" colspan="{n + 1}">{tick_title}</th></tr>'
        for token, label in tick_rows:
            body += f'<tr><th scope="row">{label}</th>' + "".join(f"<td>{yes if has(r, token) else no}</td>" for r in rows) + "</tr>"
            for i, r in enumerate(rows):
                cards[i] += f'<div class="rs-r"><span>{label}</span><span>{yes if has(r, token) else no}</span></div>'
    cards_html = "".join(
        f'<article class="rs-ccard"><b>{r["name"]}</b>'
        + (f'<span class="rs-badge">{r["badge"]}</span>' if r["badge"] else "") + cards[i] + btn(r) + "</article>"
        for i, r in enumerate(rows))
    return (f'<div class="rs-cmpwrap"><table class="rs-cmp"><thead><tr><td></td>{th}</tr></thead>'
            f'<tbody>{body}</tbody></table></div><div class="rs-cmpcards">{cards_html}</div>')


def section_html(sec, first, cfg):
    sec = copy.copy(sec)
    h2 = sec.find("h2")
    title = two_tone(h2) if h2 else ""
    if first and h2:
        h2.decompose()
    for x in sec.select(".info"):
        x.decompose()
    if cfg["transpose"] and sec.get("id") == "compare":
        box = sec.find(attrs={"data-table": True})
        table = sec.find("table")
        if box and table and len(table.tbody.find_all("tr")) <= 5:
            box.replace_with(BeautifulSoup(transpose(table, cfg), "html.parser"))
    return title, str(sec)


def footer(src):
    f = src.find("footer")
    return str(f) if f else ""


def page(site, cfg, src, key):
    url = cfg["pages"][key]
    ids = [cfg["extra_id"] if i == "__extra__" else i for i in PAGE_SECTIONS[key]]
    secs = [src.find("section", id=i) for i in ids]
    secs = [s for s in secs if s]
    title, first = section_html(secs[0], True, cfg)
    rest = "".join(section_html(s, False, cfg)[1] for s in secs[1:])
    # a page with its own measured search gets its own H1 (proposal, needs ODOBRENO SEO)
    title = H1_OVERRIDE.get((site, key), title)
    plain = BeautifulSoup(title, "html.parser").get_text(" ", strip=True).replace(" ?", "?")
    ic = icon(site, {"extra": cfg["extra_icon"], "faq": "answers"}.get(key, key))
    merged = cfg["pages"]["compare"] == cfg["pages"]["picks"]
    if merged and key == "picks":
        return
    if key == "picks":
        top = hims.picks_main(site, cfg, src, crumbs(url, plain), title, ic)
        first = rest = ""
    elif merged and key == "compare":
        top = hims.picks_main(site, cfg, src, crumbs(url, plain), title, ic)
        top = re.sub(r'<a class="hm-all".*?</a>', "", top, flags=re.S)
        top = top.replace('</div></div>\n  <img', f'<a class="hm-tab" href="#compare">{cfg["labels"]["compare"][2]}</a></div></div>\n  <img', 1)
        top += f'<div class="rs-wrap"><div class="hm-h hm-tableh"><h2>{cfg["labels"]["compare"][2]}</h2></div></div>\n{first}{rest}'
    else:
        top = (f'<div class="rs-wrap rs-phead"><div>{crumbs(url, plain)}<h1>{title}</h1></div>'
               f'<img class="rs-pic" src="{ic}" alt="" width="400" height="400"></div>\n{first}{rest}')
    if key == "types" and url.count("/") == 2:   # a folder page lists the pages of its folder (rule A-7 b)
        inside = [(h, t, sub) for h, t, _, sub in cfg["subs"] if h.startswith(url)]
        if inside:
            top += ('<div class="rs-wrap"><aside class="sidenext rs-next rs-infolder"><h2>' + FOLDER_NAMES.get(url.strip("/"), "") + ', one by one</h2><div class="nextrow">'
                    + "".join(f'<a href="{h}"><b>{t}</b><span>{sub}</span></a>' for h, t, sub in inside) + "</div></aside></div>")
    if key == "faq":
        top += (f'<div class="rs-wrap"><a class="hm-all" href="{cfg["pages"]["compare"]}"><img src="/img/{site}-band.jpg" alt="" width="1600" height="700">'
                f'<span><b>{cfg["cta"]}</b><small>Everything in one table, cheapest first</small></span><i aria-hidden="true">→</i></a></div>')
    body = f"""<body class="p8 p9 rs rs-{site} rs-page">
{header(site, cfg)}
<main>
{top}
{"" if "Read next" in first + rest else '<div class="rs-wrap">' + read_next(cfg, key) + "</div>"}
</main>
{footer(src)}
<script src="/v5.js"></script><script src="/restart.js?v={VER}"></script>
</body></html>"""
    html = head(site, cfg, f"{plain} | peptidesfor.{site}", url, src.head) + fix_text(fix_links(body, site, cfg, url), cfg)
    out = OUT / site / url.strip("/") / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html)


def home(site, cfg, src):
    p, L = cfg["pages"], cfg["labels"]
    h1 = src.find("h1")
    em = h1.find("em")
    tail = em.get_text(strip=True) if em else ""
    lead = h1.get_text(" ", strip=True)
    first = lead[: len(lead) - len(tail)].strip() if tail and lead.endswith(tail) else lead
    answer = src.select_one(".answer > p")
    band = src.find("img", src=re.compile(r"band"))
    band_alt = band.get("alt", "") if band else ""

    def big(key):
        a, b = L[key][:2]
        ic = {"extra": cfg["extra_icon"], "faq": "answers"}.get(key, key)
        return (f'<a class="rs-card" href="{p[key]}"><div class="rs-row"><span class="rs-t">{a} <em>{b}</em></span>'
                f'<span class="rs-go" aria-hidden="true">›</span></div><span class="rs-sub2">{L[key][2]}</span><img src="{icon(site, ic)}" alt="" width="150" height="150"></a>')

    def small(href, a, b, ic):
        return (f'<a class="rs-card" href="{href}"><span class="rs-t">{a} <em>{b}</em></span>'
                f'<img src="{icon(site, ic)}" alt="" width="64" height="64"><span class="rs-go" aria-hidden="true">›</span></a>')

    smalls = [small(h, "", t, i) for h, t, i, _ in cfg["subs"]]
    if "extra" in p:
        smalls.append(small(p["extra"], L["extra"][0], L["extra"][1], cfg["extra_icon"]))
    smalls.append(small(p["research"], *L["research"][:2], "research"))
    if len(smalls) not in (4, 6, 8):   # full rows only: 4 in a row, or 3 when there are 6
        smalls.append(small(p["faq"], *L["faq"][:2], "answers"))
    main = hims.home_main(site, cfg, src, first, tail, ''.join(big(k) for k in dict.fromkeys(sorted(['compare', 'picks', 'types'], key=lambda k: ['compare', 'picks', 'types'].index(k))) if not (k == 'picks' and p['picks'] == p['compare'])), ''.join(smalls), cfg['cta'])
    body = f"""<body class="p8 p9 rs rs-{site} rs-home">
{header(site, cfg)}
{main}
{footer(src)}
<script src="/restart.js?v={VER}"></script>
</body></html>"""
    html = head(site, cfg, src.title.get_text(), "/", src.head) + fix_links(body, site, cfg, "/")
    (OUT / site / "index.html").write_text(html)


# skin comparison: "peptide serum", 12,267 US searches a month (Manufactura, 26 Dec 2026)
# hub titles measured 26 Dec 2026 (seo-hub-titles-volumes-2026-12-26.csv); owner: "stavi ih na stranice", local only
H1_OVERRIDE = {("skin", "compare"): "Peptide serums <em>compared by price per ml</em>",
               ("skin", "picks"): "Peptide skincare products: <em>three serums to start with</em>",
               ("skin", "types"): "What are peptides in skincare? <em>The 4 types</em>",
               ("hair", "compare"): "Hair loss treatments and products <em>compared by price</em>",
               ("hair", "types"): "Peptides for hair loss: <em>which ones are in hair serums</em>",
               ("energy", "compare"): "Peptide clinics online: <em>NAD+ and sermorelin prices compared</em>",
               ("energy", "types"): "NAD+ therapy, sermorelin and <span style=\"white-space:nowrap\">MOTS-c:</span> <em>what clinics sell for energy</em>",
               ("men", "compare"): "Online TRT clinics and men’s health plans <em>compared by price</em>"}

# Pages kept for visitors but with no measured search of their own (SEO check 26 Dec 2026): noindex at launch.
NOINDEX_KEYS = {"skin": ["picks", "types", "extra", "research", "faq"], "hair": ["compare", "picks", "types", "extra", "research", "faq"],
                "energy": ["compare", "picks", "types", "research", "faq"], "men": ["types", "research", "faq"]}


def learn_hub(site, cfg, src):
    """Folder page for /learn/ (the plan gives a folder its hub once it has 3 pages)."""
    p, L = cfg["pages"], cfg["labels"]
    cards = ""
    for key, url in p.items():
        if url.startswith("/learn/"):
            a, b, sub = L[key]
            ic = {"extra": cfg["extra_icon"], "faq": "answers"}.get(key, key)
            cards += (f'<a class="rs-card" href="{url}"><div class="rs-row"><span class="rs-t">{a} <em>{b}</em></span>'
                      f'<span class="rs-go" aria-hidden="true">›</span></div><span class="rs-sub2">{sub}</span>'
                      f'<img src="{icon(site, ic)}" alt="" width="150" height="150"></a>')
    word = {"skin": "skin peptides", "hair": "hair peptides", "energy": "peptides for energy", "men": "peptides for men"}[site]
    body = f"""<body class="p8 p9 rs rs-{site} rs-page">
{header(site, cfg)}
<main>
<div class="rs-wrap rs-phead"><div><p class="rs-crumbs"><a href="/">Home</a> <span>›</span> Learn</p><h1>Guides to <em>{word}</em></h1></div><img class="rs-pic" src="{icon(site, "research")}" alt="" width="400" height="400"></div>
<section class="rs-wrap hm-sec hm-hub"><div class="rs-big">{cards}</div></section>
<div class="rs-wrap"><a class="hm-all" href="{p["compare"]}"><img src="/img/{site}-band.jpg" alt="" width="1600" height="700"><span><b>{cfg["cta"]}</b><small>Everything in one table, cheapest first</small></span><i aria-hidden="true">→</i></a></div>
</main>
{footer(src)}
<script src="/restart.js?v={VER}"></script>
</body></html>"""
    html = head(site, cfg, f"Guides to {word} | peptidesfor.{site}", "/learn/", src.head) + fix_links(body, site, cfg, "/learn/")
    out = OUT / site / "learn" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html)


def reshell(site, cfg, rel, src=None):
    """Existing pages (peptides, concerns, about ...) and articles keep their content and get the new header and theme."""
    src = src or soup_of(SRC / site / rel)
    for x in src.select("body > .mock, body > header, .bento"):
        x.decompose()
    nav = src.select_one("nav.crumbs")
    if nav:
        last = nav.find_all("li")[-1].get_text(" ", strip=True)
        here = "/" + rel.replace("index.html", "")
        ic = next((i for h, _, i, _ in cfg["subs"] if h == here), "types")
        if not hims.topic(src, site, cfg, here, crumbs(here, last), icon(site, ic)):
            nav.replace_with(BeautifulSoup(crumbs(here, last), "html.parser"))
    for link in src.find_all("link", href=re.compile(r"fonts.googleapis.com/css2")):
        link["href"] = "https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600&display=swap"
    css = src.new_tag("link", href="/restart.css?v=" + VER, rel="stylesheet")
    src.head.append(css)
    style = src.new_tag("style")
    style.string = theme_css(cfg)
    src.head.append(style)
    src.body["class"] = src.body.get("class", []) + ["rs", f"rs-{site}", "rs-sub"]
    src.body.insert(0, BeautifulSoup(header(site, cfg), "html.parser"))
    js = src.new_tag("script", src="/restart.js?v=" + VER)
    src.body.append(js)
    url = "/" + rel.replace("index.html", "")
    (OUT / site / rel).parent.mkdir(parents=True, exist_ok=True)
    (OUT / site / rel).write_text(fix_text(fix_links(str(src), site, cfg, url), cfg))


# /out/ pages. The seller's folder name is fixed by hand so an address never changes when a shop changes its own URL.
SELLER_SLUGS = {"theordinary.com": "the-ordinary", "ulta.com": "ulta", "us.medik8.com": "medik8", "goodmolecules.com": "good-molecules",
                "briogeohair.com": "briogeo", "ro.co": "ro", "struthealth.com": "strut-health", "hims.com": "hims", "buy.keeps.com": "keeps",
                "keeps.com": "keeps", "bywinona.com": "winona", "coreagerx.com": "coreage-rx", "lttl.com": "lttl", "healthrx.com": "healthrx",
                "bmimd.com": "bmimd", "mydrhank.com": "mydrhank", "tryeden.com": "eden", "bbhealthplus.com": "bodybuilding-health-plus",
                "galahealth.co": "gala-health", "rxspanmd.com": "rxspan-md", "wellorithm.com": "wellorithm", "rugiet.com": "rugiet",
                "precisiontelemed.com": "precision-telemed", "skinnyrx.com": "skinnyrx", "honehealth.com": "hone-health",
                "getpetermd.com": "peter-md", "maximustribe.com": "maximus", "maleexcel.com": "male-excel", "dudemeds.com": "dudemeds",
                "everprime.com": "everprime", "joineverprime.com": "everprime", "diviofficial.com": "divi", "biossance.com": "biossance"}
SELLER_NAMES = {"the-ordinary": "The Ordinary", "ulta": "Ulta Beauty", "medik8": "Medik8", "good-molecules": "Good Molecules", "briogeo": "Briogeo",
                "ro": "Ro", "strut-health": "Strut Health", "hims": "Hims", "keeps": "Keeps", "winona": "Winona", "coreage-rx": "CoreAge Rx",
                "lttl": "Lttl", "healthrx": "HealthRX", "bmimd": "bmiMD", "mydrhank": "MyDrHank", "eden": "Eden",
                "bodybuilding-health-plus": "Bodybuilding Health+", "gala-health": "Gala Health", "rxspan-md": "RxSpan MD",
                "wellorithm": "Wellorithm", "rugiet": "Rugiet", "precision-telemed": "Precision Telemed", "skinnyrx": "SkinnyRx",
                "hone-health": "Hone Health", "peter-md": "Peter MD", "maximus": "Maximus", "male-excel": "Male Excel", "dudemeds": "DudeMeds",
                "everprime": "EverPrime", "divi": "Divi", "biossance": "Biossance"}


def out_paths(urls):
    """One address per seller link: /out/<seller>/ when the site links one page of that seller, /out/<seller>/<page>/ when it
    links several. Sorted first, so the same links always get the same addresses."""
    by = {}
    for url in sorted(set(urls)):
        host = re.sub(r"^https?://(www\.)?", "", url).split("/")[0].lower()
        if host not in SELLER_SLUGS:
            raise SystemExit(f"/out/: no seller folder name for {host} ({url}); add it to SELLER_SLUGS")
        by.setdefault(SELLER_SLUGS[host], []).append(url)
    outs = {}
    for slug, us in by.items():
        if len(us) == 1:
            outs[us[0]] = f"/out/{slug}/"
            continue
        for url in us:
            tail = re.sub(r"^https?://[^/]+/?", "", url).split("?")[0].strip("/").split("/")[-1]
            tail = re.sub(r"\.html?$", "", tail)
            tail = re.sub(r"-(?:pimprod)?\d+$", "", tail)
            tail = re.sub(r"[^a-z0-9]+", "-", tail.lower()).strip("-")[:60].strip("-") or "home"
            path, n = f"/out/{slug}/{tail}/", 2
            while path in outs.values():
                path, n = f"/out/{slug}/{tail}-{n}/", n + 1
            outs[url] = path
    return outs


FAVICON = ('<link rel="icon" href="/favicon.ico" sizes="16x16 32x32 48x48">\n'
           '<link rel="icon" href="/icon-192.png" type="image/png" sizes="192x192">\n'
           '<link rel="apple-touch-icon" href="/apple-touch-icon.png">\n')


def out_page(url, name):
    e = url.replace("&", "&amp;").replace('"', "&quot;")
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Continue to {name}</title>\n'
            f'<meta name="robots" content="noindex,nofollow"><meta name="viewport" content="width=device-width,initial-scale=1">\n'
            f'<script>location.replace({json.dumps(url)});</script>\n'
            f'<meta http-equiv="refresh" content="0;url={e}"></head>\n'
            f'<body><p><a href="{e}" rel="nofollow noopener">Continue to {name}</a></p></body></html>\n')


def build(site):
    arts, hidden = articles.split(site)   # an article is left out of the launch build until its publish date
    cfg = dict(SITES[site])
    cfg["subs"] = cfg["subs"] + [(a["url"], a["menu"], a["icon"], a["menu_sub"]) for a in arts]
    HUBS.clear()
    HUBS.update({u for u in cfg["pages"].values() if u.count("/") == 2} | {"/learn/"})
    # nothing is deleted (owner's file rule, 28 Dec 2026): the copy writes over the last build
    shutil.copytree(SRC / site, OUT / site, dirs_exist_ok=True)
    src = prices.apply(site, soup_of(SRC / site / "index.html"))  # prices and dates from data/prices.json
    home(site, cfg, src)
    for key in cfg["pages"]:
        page(site, cfg, src, key)
    for f in sorted((SRC / site).glob("*/**/index.html")):
        reshell(site, cfg, str(f.relative_to(SRC / site)))
    for a in arts:
        first = SRC / site / SITES[site]["subs"][0][0].strip("/") / "index.html"   # theme and footer of a page already there
        reshell(site, cfg, a["url"].strip("/") + "/index.html", articles.soup(site, a, HUBS, soup_of(first)))
    learn_hub(site, cfg, src)
    for u in hidden:
        if (OUT / site / u.strip("/") / "index.html").exists():
            raise SystemExit(f"{site}{u} waits for its publish date but {OUT} holds it from an earlier build; build into a new PFX_OUT folder")
    # launch flag: which pages Google may index (the preview itself stays noindex everywhere)
    no = {cfg["pages"][k] for k in NOINDEX_KEYS[site] if k in cfg["pages"]}
    indexable = []
    for f in (OUT / site).rglob("index.html"):
        if (OUT / site / "out") in f.parents or f.parent.name == "not-counted":
            continue  # redirect pages and the /not-counted/ page of an earlier build in the same folder
        u = "/" + str(f.parent.relative_to(OUT / site)).replace(".", "") + "/"
        u = u.replace("//", "/")
        flag = "noindex,follow" if u in no else "index,follow"
        t = f.read_text()
        # the full-table page promises "all in one table": no rows folded away there
        if u == cfg["pages"]["compare"]:
            t = re.sub(r'<tr class="morerow">.*?</tr>', "", t, flags=re.S).replace("<tbody class=\"capped\"", "<tbody class=\"capped open\"").replace('class="capped"', 'class="capped open"')
            f.write_text(t)
        # each site has its own contact address (hello@ works since 26 Dec 2026)
        mail = f"hello@peptidesfor.{site}"
        link = f'<a href="mailto:{mail}">{mail}</a>'
        t2 = (t.replace("write to hello@peptidechooser.com, the shared inbox of Flywheel Solutions LLC. Put the site name in the subject line.", f"write to {link}.")
               .replace("write to hello@peptidechooser.com.", f"write to {link}.")
               .replace('<a href="/about/#contact">Contact</a>', link))
        # leftover draft notes go; the per ml example is true only where serums are priced per ml
        t2 = re.sub(r'<section[^>]*>(?:(?!</section>).)*?(?:Assumption to confirm with the owner before launch|This page is a draft\. The owner has not approved)(?:(?!</section>).)*?</section>', "", t2, flags=re.S)
        if site != "skin":
            t2 = t2.replace("such as the lowest price per ml.", "such as the lowest price.")
        # a site without a paid link says so; a site with one keeps the sentences written in src/
        t2 = t2 if paid.DATA[site] else t2.replace("Some buttons on this site are paid links. If you click one and buy, the seller may pay us a fee. You pay the same price. Every paid button carries the words “Paid link” under it.", "This site earns from paid links. If you click one and buy, the seller may pay us a fee. You pay the same price. Right now no link on this site is paid. When that changes, every paid button will carry the words “Paid link” under it.")
        # the Disclosure intro and the footer line say the same (ODOBRENO SEO - Karlo - 29. 12. 2026)
        t2 = t2 if paid.DATA[site] else (t2.replace("Some buttons on this site are paid links: if you buy, the seller may pay us a fee at no extra cost to you.", "This site earns from paid links: if you buy through one, the seller may pay us a fee at no extra cost to you. Right now no link on this site is paid.")
                .replace("Some links are paid links: we earn a fee if you buy, at no extra cost to you.", "This site earns from paid links: we earn a fee if you buy, at no extra cost to you. No link is paid yet."))
        if t2 != t:
            t = t2
            f.write_text(t)
        if "pfx-launch-robots" not in t:
            f.write_text(t.replace("</head>", f'<meta name="pfx-launch-robots" content="{flag}">\n</head>', 1))
        if flag.startswith("index"):
            indexable.append(u)
        # PFX_LAUNCH=1 builds the launch version: the real robots tag follows the flag
        if os.environ.get("PFX_LAUNCH") == "1":
            t = f.read_text()
            t2 = re.sub(r'<meta (?:name="robots" content="noindex"|content="noindex" name="robots")\s*/?>', f'<meta name="robots" content="{flag}"/>', t)
            if t2 == t:
                raise SystemExit(f"launch build: no robots tag to set in {f}")
            f.write_text(t2)
    # sitemap lists only the pages Google may index; robots.txt points to it
    base = f"https://peptidesfor.{site}"
    today = time.strftime("%Y-%m-%d")
    locs = "".join(f"  <url><loc>{base}{u}</loc><lastmod>{today}</lastmod></url>\n" for u in sorted(indexable, key=lambda x: (x.count("/"), x)))
    (OUT / site / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{locs}</urlset>\n')
    (OUT / site / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {base}/sitemap.xml\n")
    # Cloudflare Pages: the project's own pages.dev addresses (and every preview address) stay out of Google
    (OUT / site / "_headers").write_text("https://:project.pages.dev/*\n  X-Robots-Tag: noindex\nhttps://:version.:project.pages.dev/*\n  X-Robots-Tag: noindex\n" + stats.HEADERS)
    # every link that leaves the site opens in a new tab
    def _ext(m):
        tag = m.group(0)
        if "target=" in tag:
            return tag
        if "rel=" in tag:
            tag = re.sub(r'rel="([^"]*)"', lambda r: 'rel="' + " ".join(dict.fromkeys(r.group(1).split() + ["noopener"])) + '"', tag, 1)
        else:
            tag = tag[:-1] + ' rel="noopener">'
        return tag[:-1] + ' target="_blank">'
    # a link to a seller goes through /out/<seller>/ (one place to count clicks and, later, to hold the paid link);
    # links to sources (studies, FDA, a product page cited as proof) stay direct
    pages = [f for f in (OUT / site).rglob("*.html") if (OUT / site / "out") not in f.parents
             and f.name != "404.html" and f.parent.name != "not-counted"]
    seller_tag = r'<a\b(?=[^>]*\bnofollow\b)[^>]*\bhref="(https?://[^"]*)"[^>]*>'
    outs = out_paths(u for f in pages for u in re.findall(seller_tag, f.read_text()))
    tracked = {u: to for u, to in paid.links(site).items() if u in outs}
    plain = set()   # paid sellers that a page without paid links also links to
    for f in pages:
        t = f.read_text()
        paid_page = str(f.relative_to(OUT / site)) in paid.PAID_PAGES
        def _out(m):
            url, path = m.group(1), outs[m.group(1)]
            if url in tracked and not paid_page:
                path += "plain/"
                plain.add(url)
            return m.group(0).replace(f'href="{url}"', f'href="{path}"', 1)
        t2 = re.sub(r'<a\b[^>]*\bhref="https?://[^"]*"[^>]*>', _ext, t)
        t2 = re.sub(seller_tag, _out, t2)
        if paid_page:
            t2 = paid.label(t2, {outs[u] for u in tracked})
        t2 = articles.unlink(t2, hidden)
        t2 = stats.add(site, str(f.relative_to(OUT / site)), t2, VER)
        f.write_text(t2)
    for url, path in outs.items():
        d = OUT / site / path.strip("/")
        d.mkdir(parents=True, exist_ok=True)
        name = SELLER_NAMES.get(path.split("/")[2], path.split("/")[2])
        (d / "index.html").write_text(paid.out_page(tracked[url], name) if url in tracked else out_page(url, name))
        if url in plain:
            (d / "plain").mkdir(exist_ok=True)
            (d / "plain" / "index.html").write_text(out_page(url, name))
    # without a 404.html Cloudflare Pages answers every unknown address with the home page (a soft 404)
    (OUT / site / "404.html").write_text(
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Page not found</title>\n'
        '<meta name="robots" content="noindex"><meta name="viewport" content="width=device-width,initial-scale=1">\n'
        '<style>body{font:18px/1.5 system-ui,sans-serif;max-width:34em;margin:18vh auto;padding:0 24px;color:#1c1c1c}a{color:inherit}</style></head>\n'
        f'<body><h1>Page not found</h1><p>This address does not open a page. <a href="/">Go to the peptidesfor.{site} home page</a>.</p></body></html>\n')
    shutil.copy(HERE / "restart.css", OUT / site / "restart.css")
    shutil.copy(HERE / "restart.js", OUT / site / "restart.js")
    shutil.copy(HERE / "stats.css", OUT / site / "stats.css")
    shutil.copy(HERE / "stats.js", OUT / site / "stats.js")
    (OUT / site / "not-counted").mkdir(exist_ok=True)
    (OUT / site / "not-counted" / "index.html").write_text(stats.not_counted_page(site))
    for f in ICONS.glob(f"{site}-*.webp"):
        shutil.copy(f, OUT / site / "img" / ("g-" + f.name[len(site) + 1:]))
    # the icon in the browser tab, in Google results and on a phone's home screen
    for src_name, name in ((f"{site}.ico", "favicon.ico"), (f"{site}-192.png", "icon-192.png"), (f"{site}-apple.png", "apple-touch-icon.png")):
        shutil.copy(HERE / "favicons" / src_name, OUT / site / name)
    for f in (OUT / site).rglob("*.html"):
        t = f.read_text()
        if 'rel="icon"' not in t:
            f.write_text(t.replace("</head>", FAVICON + "</head>", 1))
    print(site, "pages:", 1 + len(cfg["pages"]), "+ reshelled:", len(list((SRC / site).glob("*/**/index.html"))),
          "+ articles:", len(arts), "waiting:", len(hidden))


if __name__ == "__main__":
    for s in SITES:
        build(s)
