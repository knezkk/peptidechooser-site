"""Page concept taken from Hims, in our design (25 Dec 2026).

Hims category page  -> our home:   headline + check list + buttons, cards, product row, how-it-works cards, questions.
Hims product page   -> our peptide and concern pages: picture left, title + short text + buttons + fold-out answers right,
                       then a row of sellers with prices (Hims sells one product; we list several sellers).
Only text that already exists in the source pages is used. URLs and folders stay as in the 19 Dec URL plan.
"""
import re
from urllib.parse import urlparse
from bs4 import BeautifulSoup


def _txt(el):
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip() if el else ""


def _own(td):
    """Cell text without the small notes (.low, .when, bar)."""
    c = BeautifulSoup(str(td), "html.parser")
    for x in c.select(".low, .when, .bar"):
        x.decompose()
    return _txt(c)


def _cell(tr, *labels):
    for lab in labels:
        td = tr.find("td", attrs={"data-label": lab})
        if td:
            return td
    return None


def card(badge, title, by, price, small, note, href, see):
    return (f'<article class="hm-card">'
            + (f'<span class="hm-badge">{badge}</span>' if badge else '<span class="hm-badge hm-none" aria-hidden="true"></span>')
            + f'<h3>{title}</h3>'
            + (f'<p class="hm-by"><span class="hm-mono" aria-hidden="true">{by.replace("Sold at ", "")[:1].upper()}</span>{by}</p>' if by else "")
            + (f'<p class="hm-note">{"No extra fees listed" if note.strip().lower() == "none listed" else note}</p>' if note else "")
            + f'<p class="hm-price"><b>{price}</b>' + (f' <small>{small}</small>' if small else "") + '</p>'
            + (f'<a class="hm-btn" href="{href}" rel="nofollow">{see}</a>' if href else "")
            + '</article>')


def cards_from_table(table, see, only_cheap=False, limit=None):
    """Rows of a price table -> seller cards. Returns [(group or '', [card html])]."""
    groups, cur, unit = [], ["", []], ""
    for tr in table.find_all("tr"):
        cls = tr.get("class") or []
        if "grp" in cls:
            cell = tr.find(["td", "th"])
            sp = cell.find("span")
            meta = _txt(sp)
            if sp:
                sp.extract()
            if cell.find("button") or _txt(cell).lower().startswith("show all"):
                continue
            cur = [_txt(cell), []]
            groups.append(cur)
            m = re.search(r"price (per \w+)", meta)
            unit = m.group(1) if m else ""
            continue
        if not tr.find("td") or tr.find("button") or len(tr.find_all("td")) < 3:
            continue
        if only_cheap and "cheap" not in cls:
            continue
        name_td = _cell(tr, "What you get", "Serum", "Product", "Plan") or tr.find("td")
        where = _cell(tr, "Where", "Seller", "Clinic")
        a = (where.find("a") if where else None) or tr.find("a", href=re.compile("^http"))
        href = a["href"] if a else ""
        by = _txt(where) if where else ("Sold at " + urlparse(href).netloc.replace("www.", "") if href else "")
        pay = _cell(tr, "You pay", "Price")
        price = _txt(pay.select_one(".amt") or pay) if pay else ""
        per = _cell(tr, "Per ml", "Per month")
        bits = [_txt(_cell(tr, "Pack or plan", "Size"))]
        num = lambda x: re.sub(r"[^0-9.]", "", x.split(" ")[0])
        if per is not None and per is not pay:
            v = _txt(per.select_one(".amt") or per)
            lab = per["data-label"].lower()
            if num(v) == num(price):
                bits.append(lab)
            else:
                bits.append(v if ("per" in v or "a month" in v) else v + " " + lab)
        elif unit and "a month" not in price and "per" not in price:
            bits.append(unit)
        fees = _cell(tr, "Extra fees")
        if fees:
            bits.append("Extra fees: " + _txt(fees).lower())
        typ = _cell(tr, "Peptide type", "Type")
        low, when = name_td.select_one(".low"), name_td.select_one(".when")
        note = when.decode_contents() if when else (_txt(typ) if typ else "")
        if not groups:
            groups.append(cur)
        cur[1].append(card(_txt(low), _own(name_td), by, price, " · ".join(b for b in bits if b), note, href, see))
    groups = [g for g in groups if g[1]]
    if limit:
        flat = [(g[0], c) for g in groups for c in g[1]][:limit]
        return [("", [card_.replace('<span class="hm-badge">', f'<span class="hm-group">{g}</span><span class="hm-badge">', 1) if g else card_
                      for g, card_ in flat])]
    return groups


LEGEND = ('<p class="hm-legend"><span class="hm-key hm-out" aria-hidden="true">↗</span> opens the seller’s own page, where you buy.'
          ' <span class="hm-key" aria-hidden="true">→</span> stays on this site.</p>')


def sellers_html(groups):
    out = []
    for name, cs in groups:
        if name:
            out.append(f'<h3 class="hm-grp">{name}</h3>')
        out.append(f'<div class="hm-row" style="--n:{min(len(cs), 4)}">{"".join(cs)}</div>')
    return "".join(out) + LEGEND


GOALS = {
    # (picks panel id or a page URL, phrase on the tile, photo number)
    "skin": [("lines", "Soften fine lines", 2), ("firm", "Firm up skin", 3), ("budget", "Spend under $25", 1), ("three", "Start with our three", 4)],
    "hair": [("temples", "Hold a receding hairline", 1), ("crown", "Fill in a thinning crown", 2), ("serums", "Fuller-looking hair", 4),
             ("/concerns/postpartum-hair-loss/", "Hair loss after a baby", 3)],
    "energy": [("ser", "Sermorelin plans", 2), ("nadinj", "NAD+ injections", 4), ("nadspray", "NAD+ nasal spray", 3),
               ("/learn/fatigue-blood-tests/", "Always tired? Check the causes first", 1)],
    "men": [("t", "Treat low testosterone", 3), ("hair", "Keep your hair", 4), ("rec", "Sermorelin for recovery", 1),
            ("/concerns/muscle-growth/", "Build muscle", 2)],
}


def goal_blocks(site, cfg, src, tiles_alt):
    """Hims logic: a goal tile, then straight to products with a price and a button to the seller."""
    picks = src.find("section", id="picks")
    tiles, tabs, panels = [], [], []
    for gid, phrase, photo in GOALS[site]:
        img = f'<img src="/img/{site}-tile{photo}.jpg" alt="{tiles_alt.get(f"/img/{site}-tile{photo}.jpg", "")}" width="1000" height="1000">'
        if gid.startswith("/"):
            tiles.append(f'<a class="hm-goal" href="{gid}">{img}<span class="hm-gt"><b>{phrase}</b><small>Prices and what works</small></span><span class="hm-ga" aria-hidden="true">→</span></a>')
            continue
        pan = picks.find(attrs={"data-panel": gid})
        rows = pan.select(".pick")
        cards, nums = [], []
        for r in rows:
            cells = r.select(".c")
            val = lambda lab: next((_txt(c.select_one(".v")) for c in cells if lab in _txt(c.select_one(".lab"))), "")
            cnt, sm = r.select_one(".price .cnt"), r.select_one(".price small")
            a = r.select_one("a.btn")
            nums.append(float(re.sub(r"[^0-9.]", "", _txt(cnt)) or 0))
            bits = " · ".join(x for x in (val("Size"), _txt(sm)) if x)
            what = val("What is in it") or val("Clinic")
            fees = val("Fees and terms")
            host = re.sub(r"^www[.]", "", a["href"].split("/")[2]) if a else ""
            if fees.strip().lower() == "none listed":
                fees = "No extra fees listed"
            by, note = (what, fees) if site in ("energy", "men") else (f"Sold at {host}" if host else "", what)
            cards.append(card(val("Why we picked"), _txt(r.find("h3")), by, _txt(cnt), bits, note, a["href"] if a else "", cfg["see"]))
        title = _txt(pan.select_one(".ptitle"))
        if ": " in title[:40] and len(title.split(": ", 1)[0].split()) <= 2:
            title = title.split(": ", 1)[1]
        monthly = "monthly" in title.lower() or "a month" in " ".join(_txt(r.select_one(".price small")) for r in rows).lower()
        low = min(nums)
        frm = "from $" + (f"{low:.2f}" if low % 1 else f"{int(low)}") + (" a month" if monthly else "")
        tiles.append(f'<a class="hm-goal" href="#goal-{gid}" data-goal="{gid}">{img}<span class="hm-gt"><b>{phrase}</b><small>{len(rows)} options, {frm}</small></span><span class="hm-ga" aria-hidden="true">↓</span></a>')
        tabs.append(f'<button type="button" class="hm-tab" data-goal="{gid}" aria-pressed="false">{phrase}</button>')
        panels.append(f'<div class="hm-panel" id="goal-{gid}" data-goal="{gid}"><h3 class="hm-ph">{phrase}</h3><p class="hm-pt">{title}</p>'
                      f'<div class="hm-row" style="--n:{min(len(cards), 4)}">{"".join(cards)}</div></div>')
    return "".join(tiles), "".join(tabs), "".join(panels)


def _pick_cards(site, cfg, pan):
    cards, nums = [], []
    for r in pan.select(".pick"):
        cells = r.select(".c")
        val = lambda lab: next((_txt(c.select_one(".v")) for c in cells if lab in _txt(c.select_one(".lab"))), "")
        cnt, sm = r.select_one(".price .cnt"), r.select_one(".price small")
        a = r.select_one("a.btn")
        nums.append(float(re.sub(r"[^0-9.]", "", _txt(cnt)) or 0))
        bits = " · ".join(x for x in (val("Size"), _txt(sm)) if x)
        what = val("What is in it") or val("Clinic")
        host = re.sub(r"^www[.]", "", a["href"].split("/")[2]) if a else ""
        by, note = (what, val("Fees and terms")) if site in ("energy", "men") else (f"Sold at {host}" if host else "", what)
        cards.append(card(val("Why we picked"), _txt(r.find("h3")), by, _txt(cnt), bits, note, a["href"] if a else "", cfg["see"]))
    return cards, nums


def picks_main(site, cfg, src, crumbs_html, h1_html, icon_src):
    """Picks page: a photo hero, then one row per goal (photo tile + three offers), not stacked tables."""
    picks = src.find("section", id="picks")
    alts = {i.get("src"): i.get("alt", "") for i in src.find_all("img")}
    lead = next((_txt(x) for x in picks.find_all("p") if not x.find_parent(attrs={"data-panel": True}) and "ptitle" not in (x.get("class") or []) and len(_txt(x)) > 40), "")
    photo = {g: (ph, n) for g, ph, n in GOALS[site]}
    names = {b.get("data-show"): _txt(b) for b in picks.select(".switch button")}
    rows, jump = [], []
    for pan in picks.select("[data-panel]"):
        gid = pan.get("data-panel")
        cards, nums = _pick_cards(site, cfg, pan)
        if not cards:
            continue
        title = _txt(pan.select_one(".ptitle"))
        if ": " in title[:40] and len(title.split(": ", 1)[0].split()) <= 2:
            title = title.split(": ", 1)[1]
        phrase, n = photo.get(gid, (names.get(gid, ""), None))
        monthly = "month" in " ".join(_txt(x) for x in pan.select(".price small")).lower()
        low = min(nums)
        frm = "from $" + (f"{low:.2f}" if low % 1 else f"{int(low)}") + (" a month" if monthly else "")
        jump.append(f'<a class="hm-tab" href="#pick-{gid}">{phrase}</a>')
        if gid == "three" or n is None:
            pic = f'<div class="hm-ptile hm-pic3"><img src="{icon_src}" alt="" width="400" height="400"><span class="hm-gt"><b>{phrase}</b><small>{len(cards)} options, {frm}</small></span></div>'
        else:
            src_i = f"/img/{site}-tile{n}.jpg"
            pic = f'<div class="hm-ptile"><img src="{src_i}" alt="{alts.get(src_i, "")}" width="1000" height="1000"><span class="hm-gt"><b>{phrase}</b><small>{len(cards)} options, {frm}</small></span></div>'
        rows.append(f'<section class="rs-wrap hm-prow" id="pick-{gid}">{pic}<div class="hm-pbody"><p class="hm-pt">{title}</p>'
                    f'<div class="hm-row" style="--n:{min(len(cards), 3)}">{"".join(cards)}</div></div></section>')
    split = f"/img/{site}-split.jpg"
    date = src.find(string=re.compile(r"Prices checked"))
    date_txt = str(date).strip().rstrip(".") if date else ""
    n_all = len([r for r in src.find("section", id="compare").find_all("tr") if len(r.find_all("td")) >= 3 and not r.find("button")]) if src.find("section", id="compare") else 0
    band = f"/img/{site}-band.jpg"
    return f"""<section class="rs-wrap hm-phero">
  <div>{crumbs_html}<h1>{h1_html}</h1><p class="hm-lead">{lead}</p><div class="hm-tabs">{"".join(jump)}</div></div>
  <img src="{split}" alt="{alts.get(split, "")}" width="1600" height="1200">
</section>
{"".join(rows)}
<div class="rs-wrap"><p class="hm-small">{date_txt}.</p>
<a class="hm-all" href="{cfg["pages"]["compare"]}"><img src="{band}" alt="{alts.get(band, "")}" width="1600" height="700"><span><b>{cfg["cta"]}</b><small>{"All " + str(n_all) + " in one table, cheapest first" if n_all else "Everything in one table, cheapest first"}</small></span><i aria-hidden="true">→</i></a></div>"""


def first_sentence(p):
    t = _txt(p)
    m = re.match(r"(.+?[.!?])(?=\s+[A-Z“(]|$)", t)
    return m.group(1) if m else t


def sentences(p):
    """Split a short paragraph into its sentences, keeping the inner HTML of each."""
    html = p.decode_contents().strip()
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z<“])", html)
    return [x for x in parts if x.strip()]


def home_main(site, cfg, src, h1_first, h1_tail, big, smalls, header_cta):
    p, L = cfg["pages"], cfg["labels"]
    answer = src.select_one(".answer > p")

    comp = src.find("section", id="compare")
    date = comp.select_one(".dateline")
    date_txt = date.find(string=True).strip() if date else ""
    table = comp.find("table")
    n_rows = len([r for r in table.find_all("tr") if len(r.find_all("td")) >= 3 and not r.find("button")])
    only_cheap = site != "skin"
    groups = cards_from_table(BeautifulSoup(str(table), "html.parser"), cfg["see"], only_cheap=only_cheap, limit=4)
    types = src.find("section", id="types")
    types_h2 = types.find("h2").decode_contents()
    how = "".join(f'<a class="hm-how" href="{p["types"]}"><span class="hm-n">{i + 1}</span><h3>{_txt(r.find("h3"))}</h3>'
                  f'<p>{first_sentence(r.find("p"))}</p></a>'
                  for i, r in enumerate(types.select(".row")[:4]))
    noun = {"skin": "peptide serums", "hair": "hair loss options", "energy": "energy clinic plans", "men": "clinic plans"}[site]
    lows = []
    for r in src.select("#picks .pick"):
        c = r.select_one(".price .cnt")
        if c:
            lows.append((float(re.sub(r"[^0-9.]", "", _txt(c)) or 0), "month" in _txt(r.select_one(".price small")).lower()))
    low, monthly = min(lows)
    low_txt = "$" + (f"{low:.2f}" if low % 1 else f"{int(low)}") + (" a month" if monthly else "")
    checks = "".join(f"<li>{x}</li>" for x in (
        f"{n_rows} {noun} compared in one table",
        f"Prices start at {low_txt}",
        f"Every price read on the seller’s own page. {date_txt}.",
        "Pick a goal and see three offers, each with the reason"))
    know = ('<details><summary>What should I know before I buy?</summary><div class="ans"><p>'
            + answer.decode_contents() + '</p></div></details>')
    faq = src.find("section", id="faq")
    faqs = know + "".join(str(d).replace(' open=""', "") for d in faq.find_all("details")[:4])
    band = src.find("img", src=re.compile(r"band"))
    picks_h2 = _txt(src.find("section", id="picks").find("h2"))
    tiles = {i["src"]: i.get("alt", "") for i in src.find_all("img", src=re.compile(r"tile\d"))}
    g_tiles, g_tabs, g_panels = goal_blocks(site, cfg, src, tiles)
    return f"""<main>
  <section class="rs-wrap hm-top">
    <h1><span>{h1_first}</span>{h1_tail}</h1>
    <div class="hm-side">
      <ul class="hm-checks">{checks}</ul>
      <div class="hm-cta"><a class="hm-btn" href="{p['compare']}">{header_cta}</a>{"" if p['picks'] == p['compare'] else f'<a class="hm-btn hm-ghost" href="{p["picks"]}">{L["picks"][0]} {L["picks"][1]}</a>'}</div>
    </div>
  </section>
  <div class="rs-wrap hm-goals">{g_tiles}</div>
  <section class="rs-wrap hm-sec hm-shop" id="shop">
    <div class="hm-h"><h2>Pick a goal, <em>see the prices</em></h2><a class="hm-btn" href="{p['compare']}{'#compare' if p['picks'] == p['compare'] else ''}">See all {n_rows}</a></div>
    <div class="hm-tabs" role="group" aria-label="Goal">{g_tabs}</div>
    {g_panels}
    <p class="hm-small">{date_txt}.</p>
  </section>
  <section class="rs-wrap hm-sec">
    <div class="hm-h"><h2>{types_h2}</h2><a class="hm-btn hm-ghost" href="{p['types']}">Read the guide</a></div>
    <div class="hm-hows" style="--n:{min(len(types.select('.row')), 4)}">{how}</div>
  </section>
  <section class="rs-wrap hm-sec hm-cats">
    <div class="hm-h"><h2>Read before <em>you buy</em></h2></div>
    <div class="rs-big">{big}</div>
    <div class="rs-small">{smalls}</div>
  </section>
  <div class="rs-wrap"><section class="rs-band">
    <img src="/img/{site}-band.jpg" alt="{band.get('alt', '') if band else ''}">
    <div class="rs-txt"><b>{picks_h2}</b><a href="{p['picks']}">See the picks</a></div>
  </section></div>
  <section class="rs-wrap hm-sec hm-faqsec">
    <div class="hm-h"><h2>{_txt(faq.find('h2'))}</h2><a class="hm-btn hm-ghost" href="{p['faq']}">All questions</a></div>
    <div class="hm-acc">{faqs}</div>
  </section>
</main>"""


def topic(src, site, cfg, url, crumbs_html, icon_src):
    """Peptide and concern pages: Hims product page layout around the existing content."""
    op = src.select_one(".opening.topic")
    money = src.select_one("section.money")
    if not op:
        return False
    if "art" in (src.body.get("class") or []):
        return article(src, site, cfg, crumbs_html, op, money)
    h1 = op.find("h1").decode_contents()
    ans = op.select_one(".answer")
    quick = src.select_one("section.nqsec")
    acc = ""
    if quick:
        for li in quick.select("li"):
            h3 = li.find("h3")
            body = "".join(str(x) for x in li.find_all(recursive=False) if x is not h3)
            acc += f"<details><summary>{h3.decode_contents()}</summary><div class=\"ans\">{body}</div></details>"
        quick.decompose()
    glance = src.select_one("section.glance")
    glance_h2 = _txt(glance.find("h2")) if glance else ""
    gid = glance.get("id", "glance") if glance else ""
    offer, n_sell = "", 0
    if money:
        ch = money.select_one(".cheapest")
        n_sell = len([r for r in money.find("table").find_all("tr") if len(r.find_all("td")) >= 3 and not r.find("button")])
        n_sell = money.find("table").get("data-total", n_sell)      # an article shows the cheapest as cards and all rows in a table
        all_href = money.find("table").get("data-all", "#where")
        links = ch.find_all("a", href=re.compile("^http")) if ch else []
        if links:
            offer = ('<div class="hm-offer"><p>' + ch.decode_contents() + '</p>'
                     + "".join(f'<a class="hm-btn" href="{l["href"]}" rel="nofollow">{cfg["see"]}{": " + _txt(l).split(" from ")[0] if len(links) > 1 else ""}</a>' for l in links) + '</div>')
    nxt = op.find_next_sibling("section")
    first_btn = (f'<a class="hm-btn" href="#{nxt.get("id")}">{_txt(nxt.find("h2"))}</a>'
                 if not money and nxt is not None and nxt.get("id") and nxt.find("h2") else "")
    # when the first section is the glance table both buttons would say the same, so an article names the second one
    second = glance["data-second"].split("|") if glance is not None and glance.get("data-second") else (f"#{gid}", glance_h2)
    hero = f"""<section class="rs-wrap hm-prod">
  {crumbs_html}
  <div class="hm-split">
    <div class="hm-art"><img src="{icon_src}" alt="" width="400" height="400"></div>
    <div class="hm-info">
      <h1>{h1}</h1>
      <div class="hm-intro">{ans.decode_contents() if ans else ''}</div>
      {offer}
      <div class="hm-cta">{f'<a class="hm-btn hm-ghost" href="{all_href}">All {n_sell} {"plans" if all_href != "#where" else "sellers"} and prices</a>' if money else first_btn}{f'<a class="hm-btn hm-ghost" href="{second[0]}">{second[1]}</a>' if glance else ''}</div>
      <div class="hm-acc">{acc}</div>
    </div>
  </div>
</section>"""
    op.replace_with(BeautifulSoup(hero, "html.parser"))
    if not money:
        return True
    table = money.find("table")
    h2 = money.find("h2").decode_contents()
    cheapest, unit, date = money.select_one(".cheapest"), money.select_one(".unit"), money.select_one(".dateline")
    tip = date.select_one(".tip") if date else None
    date_line = (date.find(string=True).strip() + ". " + _txt(tip)) if date else ""
    extra = "".join(str(x) for x in money.select(".body > p") if x is not cheapest and x is not date and x is not unit)
    groups = cards_from_table(table, cfg["see"])
    new = f"""<section class="rs-wrap hm-sec hm-where" id="where">
  <div class="hm-h"><h2>{h2}</h2></div>
  {str(cheapest) if cheapest else ''}{extra}
  {sellers_html(groups)}
  <p class="hm-small">{_txt(unit) + ' ' if unit else ''}{date_line}</p>
</section>"""
    money.replace_with(BeautifulSoup(new, "html.parser"))
    if glance:
        glance.insert_after(BeautifulSoup(f'<div class="rs-wrap hm-photo"><img src="/img/{site}-hero.jpg" alt="" width="2000" height="1333"></div>', "html.parser"))
    return True


# ---------- articles (29 Dec 2026): the pick in a panel of its own, facts as tiles, a picture for every section ----------

SEC_ICONS = dict(proof="research", works="research", does="research", effect="research", year="price", cost="price", prices="price",
                 extra="price", buy="price", sold="price", form="versus", compare="compare", both="compare", mix="compare",
                 instead="compare", better="compare", side="check", who="check", doctor="check", ask="check", pick="picks",
                 choose="picks", all="picks", rank="picks", use="types", what="types", type="types", types="types", inside="types",
                 status="answers", fda="answers", law="answers", rules="answers", december="answers", risk="check", safety="check")
SPARE = ["research", "check", "compare", "picks", "types", "answers"]


def _icons(site):
    from build_site import ICONS
    return {f.stem.split("-", 1)[1] for f in ICONS.glob(f"{site}-*.webp")}


def article(src, site, cfg, crumbs_html, op, money):
    import json
    h1 = op.find("h1").decode_contents()
    ans = op.select_one(".answer")
    photo = src.body.get("data-photo") or f"{site}-hero"
    del src.body["data-photo"]
    hero = f"""<section class="rs-wrap ar-hero">
  {crumbs_html}
  <div class="ar-top">
    <div class="ar-txt"><h1>{h1}</h1><div class="ar-intro">{ans.decode_contents() if ans else ''}</div></div>
    <div class="ar-photo"><img src="/img/{photo}.jpg" alt="" width="1536" height="1024"></div>
  </div>
</section>"""
    # the cheapest offer, on a panel nobody can miss
    if money:
        table = money.find("table")
        d = json.loads(money.select_one(".ar-pickdata").string)
        n = table.get("data-total") or len([r for r in table.find_all("tr") if len(r.find_all("td")) >= 3])
        all_href = table.get("data-all", "#where")
        facts = "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in d["facts"])
        same = f'<p class="ar-same">The same price: {", ".join(d["same"])}.</p>' if d["same"] else ""
        hero += f"""<section class="rs-wrap ar-pickwrap"><div class="ar-pick">
  <div class="ar-pk-main"><span class="ar-tag">Cheapest today</span><p class="ar-pk-name">{d["name"]}</p><dl style="--n:{len(d["facts"])}">{facts}</dl>{same}</div>
  <div class="ar-pk-buy"><p class="ar-pk-price"><b>{d["big"]}</b> {d["per"]}</p>{f'<p class="ar-pk-sub">{d["sub"]}</p>' if d["sub"] else ''}
    <a class="hm-btn" href="{d["url"]}" rel="nofollow">{cfg["see"]}</a>
    <a class="ar-all" href="{all_href}">All {n} {"plans" if all_href != "#where" else "sellers"} and prices</a></div>
</div></section>"""
    # quick answers: three cards, open
    quick = src.select_one("section.nqsec")
    if quick:
        lis = quick.select("li")
        cards = ""
        for li in lis:
            h3 = li.find("h3")
            body = "".join(str(x) for x in li.find_all(recursive=False) if x is not h3)
            cards += f'<div class="ar-q"><h2>{h3.decode_contents()}</h2>{body}</div>'
        hero += f'<section class="rs-wrap ar-quick" style="--n:{len(lis)}">{cards}</section>'
        quick.decompose()
    op.replace_with(BeautifulSoup(hero, "html.parser"))
    if money:
        h2 = money.find("h2").decode_contents()
        cheapest, unit, date = money.select_one(".cheapest"), money.select_one(".unit"), money.select_one(".dateline")
        extra = "".join(str(x) for x in money.select(".body > p") if x is not cheapest and x is not date and x is not unit)
        rows = "".join(f'<h3 class="hm-grp">{name}</h3>' * bool(name) + f'<div class="hm-row" style="--n:{min(len(cs), 4)}">{"".join(cs)}</div>'
                       for name, cs in cards_from_table(table, cfg["see"]))
        money.replace_with(BeautifulSoup(f"""<section class="rs-wrap hm-sec hm-where ar-where" id="where">
  <div class="hm-h"><h2>{h2}</h2></div>
  {extra}
  {rows}
  <p class="hm-small">{date.find(string=True).strip() if date else ''}</p>
</section>""", "html.parser"))
    # the short facts: tiles in even rows instead of a two-column table with an empty right half
    glance = src.select_one("section.glance")
    if glance:
        trs = [tr.find_all("td") for tr in glance.select("tbody tr")]
        tiles = "".join(f'<div class="ar-fact"><dt>{a.decode_contents()}</dt><dd>{b.decode_contents()}</dd></div>' for a, b in trs)
        glance.replace_with(BeautifulSoup(f"""<section class="rs-wrap hm-sec ar-facts" id="{glance.get("id", "glance")}">
  <div class="hm-h"><h2>{glance.find("h2").decode_contents()}</h2></div>
  <dl data-n="{len(trs)}">{tiles}</dl>
</section>""", "html.parser"))
    # a picture beside every section heading, never the same twice in a row
    have, last = _icons(site), ""
    for i, sec in enumerate(src.select("section.ar-sec")):
        name = SEC_ICONS.get(sec["id"], "")
        if name not in have or name == last:
            name = next(x for x in SPARE[i % len(SPARE):] + SPARE if x in have and x != last)
        last = name
        sec.select_one(".ar-h").insert(0, BeautifulSoup(f'<img src="/img/g-{name}.webp" alt="" width="72" height="72">', "html.parser"))
        if i % 2:
            sec["class"] = sec["class"] + ["ar-alt"]
    return True
