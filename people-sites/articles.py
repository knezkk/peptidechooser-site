"""Articles with a publish date.

One file per article: articles/<site>/<name>.html. It starts with a JSON block (address, title, publish_on, price rows ...)
and holds the text in a few short tags: <answer>, <where>, <quick>, <glance>, <sec>, <faq>, <next>, <about>, <sources>, <log>.
soup() turns it into the same page shape as the hand-written topic pages in src/, so build_site.reshell() treats both alike.

Publish date: "publish_on" is a day in US Eastern time. The launch build (main, PFX_LAUNCH=1) leaves an article out until that
day and until the owner has approved its text ("approved": the date of his approval): no page, no sitemap line, no menu entry, and links to it from other pages become plain text. The daily run of
.github/workflows/people-sites.yml then publishes it by itself. A preview build shows every article. PFX_TODAY=YYYY-MM-DD
sets the day for a test.

Prices are never typed: [[...]] in the text and every table row read data/prices.json (see value()).
"""
import json
import os
import re
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

import prices

HERE = Path(__file__).resolve().parent
DIR = HERE / "articles"
EVIDENCE = ["None", "Early", "Some", "Strong"]


def today():
    return os.environ.get("PFX_TODAY") or datetime.now(ZoneInfo("America/New_York")).date().isoformat()


def load(site):
    """Every article of a site, in publishing order."""
    out = []
    for f in sorted((DIR / site).glob("*.html")):
        head, body = re.fullmatch(r'\s*<script type="application/json">(.*?)</script>(.*)', f.read_text(), re.S).groups()
        a = json.loads(head)
        date.fromisoformat(a["publish_on"])
        if not re.fullmatch(r"/[a-z0-9-]+/[a-z0-9-]+/", a["url"]):
            raise SystemExit(f"{f}: address {a['url']} is not /folder/page/")
        a["body"] = body
        out.append(a)
    return sorted(out, key=lambda a: a["publish_on"])


def split(site):
    """(articles to build now, addresses that must not show yet)"""
    every = load(site)
    if os.environ.get("PFX_LAUNCH") != "1":
        return every, set()
    now = today()
    # "approved": the day the owner approved this article's text. Without it the launch build keeps the article back, whatever its date.
    live = [a for a in every if a["publish_on"] <= now and a.get("approved")]
    return live, {a["url"] for a in every if a not in live}


# ---------- numbers ----------

def monthly(it):
    return it["price"] + it.get("mem", 0)


def months(it, n):
    """What n months cost: plan and membership each month, the first visit once."""
    return monthly(it) * n + it.get("cf", 0)


def value(expr, a, items):
    """[[KEY]] price, [[KEY*12]], [[KEY/30]] per ml, [[all:KEY]] price plus membership, [[m12:KEY]] twelve months with every
    listed fee, [[low:KEY]] price on the longest plan, [[min]] [[max]] [[n]] over the article's rows (or [[min:TAG]] ...),
    [[minm12]] [[maxm12]], [[cheapest]] or [[cheapest:TAG]] the seller names of the lowest price."""
    fn, _, arg = expr.partition(":")
    rows = [r for r in a.get("rows", []) if not arg or arg in r.get("tags", "").split()]
    if fn in ("min", "max", "n", "cheapest", "minm12", "maxm12", "cheapm12"):
        if not rows:
            raise SystemExit(f"{a['url']}: [[{expr}]] matches no price row")
        by = (lambda r: months(items[r["key"]], 12)) if fn.endswith("m12") else (lambda r: rank_value(r, items))
        vals = [by(r) for r in rows]
        if fn == "n":
            return str(len(rows))
        if fn.startswith("cheap"):
            names = list(dict.fromkeys(r["where"] for r in rows if by(r) == min(vals)))
            return " and ".join([", ".join(names[:-1]), names[-1]] if len(names) > 1 else names)
        return cash(max(vals) if fn.startswith("max") else min(vals))
    if fn == "low" and "*" in arg:
        key, n = arg.split("*")
        return cash(items[key]["low"] * float(n))
    if fn == "all":
        return prices.money(monthly(items[arg]))
    if re.fullmatch(r"m\d+", fn):
        return prices.money(months(items[arg], int(fn[1:])))
    return prices.value(expr, items, None)


def cash(v):
    return prices.money(v)


def rank_value(r, items):
    p = items[r["key"]]["price"]
    return p / r["ml"] if r.get("ml") else monthly(items[r["key"]])


def fill(html, a, items):
    return re.sub(r"\[\[([^\]]+)\]\]", lambda m: value(m.group(1), a, items), html)


def dates(a, items):
    """(headline, the list of dates behind it), in the wording of the other pages."""
    seen = {}
    for r in a["rows"]:
        names = seen.setdefault(items[r["key"]]["seen"], [])
        if r["where"] not in names:
            names.append(r["where"])
    days = sorted(seen)
    lo, hi = days[0], days[-1]
    if lo == hi:
        head = f"Prices checked {prices._day(hi, True)}"
    elif lo[:7] == hi[:7]:
        head = f"Prices checked {date.fromisoformat(lo).day} to {prices._day(hi, True)}"
    else:
        head = f"Prices checked {prices._day(lo, lo[:4] != hi[:4])} to {prices._day(hi, True)}"
    tip = "Date we last saw each price on the seller’s page. " + " ".join(
        f"{prices._day(d, lo[:4] != hi[:4], ' ')}: {', '.join(seen[d])}." for d in reversed(days))
    return head, tip


# ---------- page parts ----------

def link(r):
    return f'<a href="{r["url"]}" rel="nofollow">{r["where"]}</a>'


def price_rows(a, items):
    return sorted(a["rows"], key=lambda r: rank_value(r, items))


def money_section(a, items, title, intro):
    """The cheapest rows of each group become seller cards (hims.topic reads this table)."""
    rows, top = price_rows(a, items), a.get("cards", 99)
    groups = a.get("groups") or [["", ""]]
    ml = any(r.get("ml") for r in rows)
    body = ""
    for tag, name in groups:
        g = [r for r in rows if not tag or tag in r["tags"].split()]
        if name:
            body += f'<tr class="grp"><td colspan="5">{name}</td></tr>'
        low = rank_value(g[0], items)
        for r in g[:top]:
            it = items[r["key"]]
            v = rank_value(r, items)
            notes = [r["note"]] if r.get("note") else []
            if it.get("mem"):
                notes.append(f'{cash(it["price"])} plan plus {cash(it["mem"])} a month membership')
            if it.get("cf"):
                notes.append(f'first visit {cash(it["cf"])}')
            low_label = f'<span class="low">Lowest price{" per ml" if ml else ""}</span>' if v == low else ""
            note = f'<span class="when">{"; ".join(notes)}</span>' if notes else ""
            per = f'<td data-label="Per ml">${v:.2f} per ml</td>' if ml else f'<td data-label="Per month">{cash(v)} a month</td>'
            pay = cash(it["price"]) if ml else cash(v)
            body += (f'<tr><td data-label="What you get">{r["name"]}{note}{low_label}</td><td data-label="Where">{link(r)}</td>'
                     f'<td data-label="Pack or plan">{r.get("pack", "")}</td><td data-label="You pay">{pay}</td>{per}</tr>')
    r = rows[0]
    v = rank_value(r, items)
    ties = [x for x in rows if rank_value(x, items) == v]
    unit = f"${v:.2f} per ml" if ml else f"{cash(v)} a month"
    one = f'<a href="{r["url"]}" rel="nofollow">{r["name"]} from {r["where"]}</a>'
    more = f" The same price: {', '.join(dict.fromkeys(x['name'] + ' from ' + x['where'] for x in ties[1:]))}." if len(ties) > 1 else ""
    head, tip = dates(a, items)
    total = f' data-total="{len(rows)}" data-all="#{a["all_id"]}"' if a.get("all_id") else ""
    sticky = (f'<div class="stickybuy" hidden=""><p><b>Cheapest:</b> {unit} at {r["where"]}</p><a class="btn" href="{r["url"]}" rel="nofollow">See offer</a>'
              '<button aria-label="Close" class="x" type="button"></button></div>')
    it = items[r["key"]]
    good = [r["note"]] if r.get("note") else []
    if it.get("mem"):
        good.append(f'{cash(it["price"])} plan plus {cash(it["mem"])} a month membership')
    if it.get("cf"):
        good.append(f'first visit {cash(it["cf"])}')
    if ml:
        big, per, sub = f"${v:.2f}", "per ml", f'{cash(it["price"])} for the {r["ml"]} ml bottle'
        facts = [("Sold by", r["where"]), ("Bottle size", r.get("pack", "")), ("What is in it", "; ".join(good))]
    else:
        big, per = cash(v), "a month"
        sub = f'{cash(it["low"])} a month on the longest plan' if it.get("low") else ""
        facts = [("Clinic", r["where"]), ("Plan", r.get("pack", "")), ("Good to know", "; ".join(good))]
    pick = json.dumps(dict(name=r["name"], url=r["url"], big=big, per=per, sub=sub, facts=[f for f in facts if f[1]],
                           same=[x["name"] + " from " + x["where"] for x in ties[1:]])).replace("</", "<\\/")
    return (f'<section class="money" id="where"><script class="ar-pickdata" type="application/json">{pick}</script><div class="wrap"><div class="grid prose"><div class="rail"><h2>{title}</h2></div><div class="body">{intro}'
            f'<p class="cheapest"><b>Cheapest today:</b> {one}, {unit}.{more}</p><p class="unit">{a["unit"]}</p>'
            f'<table{total}><tbody>{body}</tbody></table><p class="dateline">{head}<span class="tip">{tip}</span></p></div></div></div></section>', sticky)


def full_table(a, items, kind):
    """<pricetable kind="..."> in a section: every row, cheapest first."""
    rows = price_rows(a, items)
    M = lambda s: f'<span class="nb">{s}</span>'
    if kind == "plans":
        cols = [("Plan", 3, lambda r, it: r["name"]), ("Clinic", 4, lambda r, it: link(r)), ("Price a month", 2, lambda r, it: M(cash(monthly(it)))),
                ("Longest plan", 3, lambda r, it: M(cash(it["low"]) + " a month") if it.get("low") else "None listed")]
    elif kind == "year":
        cols = [("Product", 3, lambda r, it: r["name"]), ("Clinic", 3, lambda r, it: link(r)), ("Price a month", 2, lambda r, it: M(cash(it["price"]))),
                ("12 months", 2, lambda r, it: M(cash(it["price"] * 12))),
                ("12 months on the longest plan", 2, lambda r, it: M(cash(it["low"] * 12)) if it.get("low") else "None listed")]
    elif kind == "fees":
        rows = sorted(rows, key=lambda r: months(items[r["key"]], 12))
        fee = lambda it, k: cash(it[k]) if it.get(k) else ("$0" if k in it else "Not listed")
        cols = [("Plan", 3, lambda r, it: r["name"]), ("Clinic", 3, lambda r, it: link(r)), ("Each month, all in", 2, lambda r, it: M(cash(monthly(it)))),
                ("First visit", 2, lambda r, it: M(fee(it, "cf"))), ("First 12 months", 2, lambda r, it: f'<b>{M(cash(months(it, 12)))}</b>')]
    elif kind == "ml":
        cols = [("Serum", 5, lambda r, it: r["name"]), ("Seller", 3, lambda r, it: link(r)), ("Size", 1, lambda r, it: M(f'{r["ml"]} ml')),
                ("Bottle", 1, lambda r, it: M(cash(it["price"]))), ("Per ml", 2, lambda r, it: M(f"${rank_value(r, items):.2f}"))]
    else:
        raise SystemExit(f"unknown price table {kind}")
    return table([c[0] for c in cols], [[c[2](r, items[r["key"]]) for c in cols] for r in rows], [c[1] for c in cols]).replace("tablewrap", "tablewrap ptable")


def table(heads, rows, widths):
    cg = "".join(f'<col style="--n:{n}"/>' for n in widths)
    th = "".join(f"<th>{h}</th>" for h in heads)
    tr = "".join("<tr>" + "".join(f'<td data-label="{BeautifulSoup(h, "html.parser").get_text()}">{c}</td>' for h, c in zip(heads, r)) + "</tr>" for r in rows)
    return (f'<div class="tablewrap g12wrap"><table class="tbl g12"><colgroup>{cg}</colgroup><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>')


def evidence(level):
    n = EVIDENCE.index(level)
    return (f'<span aria-label="Evidence: {level}, step {n + 1} of 4 (none, early, some, strong)" class="meter" data-l="{n}" role="img">'
            f'<span class="seg"><i></i><i></i><i></i><i></i></span><b>{level}</b></span>')


def section(sid, title, inner):
    return (f'<section class="ar-sec" id="{sid}"><div class="rs-wrap"><div class="ar-box"><div class="ar-h"><h2>{title}</h2></div>'
            f'<div class="prose"><div class="body">{inner}</div></div></div></div></section>')


def steps(tag):
    """A list whose every point opens with a bold name: a numbered one becomes a row of numbered cards, a plain one a row of tiles."""
    for lst in tag.find_all(["ol", "ul"]):
        lis = lst.find_all("li", recursive=False)
        if lst.find_parent(["faq", "about", "sources", "log", "q", "li"]) or not 2 <= len(lis) <= 6 or not all(li.contents and getattr(li.contents[0], "name", "") == "b" for li in lis):
            continue
        out = []
        for li in lis:
            name = li.contents[0].get_text().strip().rstrip(".:")
            rest = "".join(str(x) for x in li.contents[1:]).strip()
            out.append((name, rest[:1].upper() + rest[1:]))
        if lst.name == "ol":
            html = "".join(f'<div class="ar-step"><span class="hm-n">{i + 1}</span><h3>{k}</h3><p>{v}</p></div>' for i, (k, v) in enumerate(out))
            html = f'<div class="ar-steps" style="--n:{3 if len(lis) == 6 else len(lis)}">{html}</div>'
        else:
            html = "".join(f'<div class="ar-fact"><dt>{k}</dt><dd>{v}</dd></div>' for k, v in out)
            html = f'<div class="ar-facts"><dl data-n="{len(lis)}">{html}</dl></div>'
        lst.replace_with(BeautifulSoup(html, "html.parser"))


def heading(t):
    """"What it is | and is not" -> the second part takes the tone colour, as on the other pages."""
    first, _, tail = t.partition("|")
    return f"{first.strip()} <em>{tail.strip()}</em>" if tail else first.strip()


def questions(tag, opened=False):
    out = ""
    for i, q in enumerate(tag.find_all("q", recursive=False)):
        out += f'<details{" open" if opened and not i else ""}><summary>{q["t"]}</summary><div class="ans">{q.decode_contents().strip()}</div></details>'
    return out


def _tables(tag, a, items):
    """Plain <table data-n="3,4,5"> and <pricetable kind=""> become the site's table."""
    steps(tag)
    for e in tag.find_all("evidence"):
        e.replace_with(BeautifulSoup(evidence(e["level"]), "html.parser"))
    for p in tag.find_all("pricetable"):
        p.replace_with(BeautifulSoup(full_table(a, items, p["kind"]), "html.parser"))
    for t in tag.find_all("table", attrs={"data-n": True}):
        trs = t.find_all("tr")
        rows = [[c.decode_contents().strip() for c in tr.find_all(["td", "th"])] for tr in trs]
        if len(rows[0]) == 2 and len(rows) <= 7:   # two columns leave the right half empty: even tiles instead
            tiles = "".join(f'<div class="ar-fact"><dt>{k}</dt><dd>{v}</dd></div>' for k, v in rows[1:])
            t.replace_with(BeautifulSoup(f'<div class="ar-facts"><dl data-n="{len(rows) - 1}">{tiles}</dl></div>', "html.parser"))
            continue
        t.replace_with(BeautifulSoup(table(rows[0], rows[1:], t["data-n"].split(",")), "html.parser"))


def soup(site, a, hubs, template, items=None):
    """The article as a page of the same shape as src/<site>/<folder>/<page>/index.html."""
    items = items or prices.load()
    d = BeautifulSoup(fill(a["body"], a, items), "html.parser")
    _tables(d, a, items)
    base, folder = f"https://peptidesfor.{site}", a["url"].split("/")[1]
    title, desc = fill(a["title"], a, items), fill(a["description"], a, items)
    crumb = [("Home", base + "/")] + ([(folder.title(), f"{base}/{folder}/")] if f"/{folder}/" in hubs else []) + [(a["crumb"], base + a["url"])]
    ld = [{"@context": "https://schema.org", "@type": "BreadcrumbList",
           "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(crumb)]},
          {"@context": "https://schema.org", "@type": "Article", "headline": title, "datePublished": a["publish_on"], "dateModified": a.get("changed_on", a["publish_on"]),
           "mainEntityOfPage": base + a["url"], "author": {"@type": "Organization", "name": "Flywheel Solutions editorial team"},
           "publisher": {"@type": "Organization", "name": "Flywheel Solutions LLC"}}]
    esc = lambda s: s.replace("&", "&amp;").replace('"', "&quot;")
    get = lambda name: d.find(name)
    parts, sticky = "", ""
    for tag in d.find_all(recursive=False):
        if tag.name == "where":
            html, sticky = money_section(a, items, heading(tag["t"]), tag.decode_contents())
            parts += html
        elif tag.name == "quick":
            lis = "".join(f'<li><h3>{q["t"]}</h3>{q.decode_contents().strip()}</li>' for q in tag.find_all("q", recursive=False))
            parts += f'<section class="nqsec" id="quick"><div class="wrap"><h2>Quick answers</h2><ul>{lis}</ul></div></section>'
        elif tag.name == "glance":
            rows = [[r["k"], r.decode_contents().strip()] for r in tag.find_all("r", recursive=False)]
            t = table(["Question", "Short answer"], rows, [4, 8]).replace("tablewrap", "scroll evtable")
            second = f' data-second="{tag["second"]}"' if tag.get("second") else ""   # "#id|Button text" when there is no price list
            parts += (f'<section class="glance" id="glance"{second}><div class="wrap"><div class="grid"><div class="rail"><h2>{tag["t"]}</h2></div>'
                      f'<div class="body">{t}</div></div></div></section>')
        elif tag.name == "sec":
            parts += section(tag["id"], heading(tag["t"]), tag.decode_contents())
        elif tag.name == "faq":
            nxt = "".join(f'<a href="{n["href"]}"><b>{n["t"]}</b><span>{n.decode_contents().strip()}</span></a>' for n in d.find_all("next"))
            parts += (f'<section id="faq"><div class="wrap"><div class="grid"><div class="rail"><h2>Questions people ask</h2></div><div class="body">'
                      f'<div class="faq">{questions(tag, True)}</div><aside class="sidenext"><h2>Read next</h2><div class="nextrow">{nxt}</div></aside></div></div></div></section>')
    dated = ""
    if a.get("rows"):
        dated = f'<details><summary>Price dates</summary><div class="ans"><p>{dates(a, items)[1]}</p></div></details>'
    about = (f'<div class="rev"><div><b>Flywheel Solutions editorial team</b><br/>We write this page and check every price, date and FDA status against its source. '
             f'A doctor has not reviewed this page.</div></div><div class="faq abt">{questions(get("about"))}{dated}'
             f'<details><summary>Sources</summary><div class="ans"><ol>{get("sources").decode_contents().strip()}</ol></div></details>'
             f'<details><summary>Update log</summary><div class="ans"><ul>{get("log").decode_contents().strip()}</ul></div></details></div>')
    parts += (f'<section id="about"><div class="wrap"><div class="grid prose"><div class="rail"><h2>About this <em>page</em></h2></div>'
              f'<div class="body">{about}</div></div></div></section>')
    css = template.head.find("style")
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/><meta content="width=device-width,initial-scale=1" name="viewport"/>
<title>{esc(title)}</title>
<meta content="{esc(desc)}" name="description"/>
<link href="{base}{a['url']}" rel="canonical"/>
<meta content="noindex" name="robots"/>
{"".join('<script type="application/ld+json">' + json.dumps(x) + '</script>' + chr(10) for x in ld)}<link href="https://fonts.googleapis.com" rel="preconnect"/><link crossorigin="" href="https://fonts.gstatic.com" rel="preconnect"/>
<link href="https://fonts.googleapis.com/css2?family=Outfit" rel="stylesheet"/>
<link href="/v5.css" rel="stylesheet"/>
<script>document.documentElement.className='js'</script>{css}</head><body class="p8 p9 art" data-photo="{a.get('photo', '')}">
<div class="opening topic"><nav aria-label="Breadcrumb" class="crumbs"><ol><li>Home</li><li>{a['crumb']}</li></ol></nav><h1>{heading(a['h1'])}</h1>
<div class="answer">{get('answer').decode_contents().strip()}</div></div>
{parts}
{sticky}{template.find('footer')}
<script src="/v5.js"></script>
</body></html>"""
    return BeautifulSoup(page, "html.parser")


def unlink(html, hidden):
    """Links to a page that is not published yet: a card goes, a link in a sentence becomes its text."""
    if not any(u in html for u in hidden):
        return html
    s = BeautifulSoup(html, "html.parser")
    for x in s.find_all("a", href=True):
        if x["href"].split("#")[0] in hidden:
            if x.find_parent(class_="nextrow") or "rs-mi" in (x.get("class") or []) or "rs-card" in (x.get("class") or []):
                x.decompose()
            else:
                x.unwrap()
    return str(s)
