"""Prices and dates of the four people sites come from one file, data/prices.json (or the file PFX_PRICES names).

The source pages carry no price of their own any more: every table row and pick names its price with data-key
("<seller_slug>/<plan_slug>" of site.plan_prices in the peptide-data database, or "p/<product id>" for a serum), and
every price written in a sentence sits in <span data-px="...">. apply() fills them in from the file and takes the
markers out again, so the built page looks exactly as before when no price changed.

data-px: "KEY" the price, "KEY*12" a year of it, "KEY/150" the price per ml of a 150 ml bottle, "low:KEY" the price
on the seller's longest plan, "min:TAG" / "max:TAG" the lowest / highest price among the compare-table rows whose
data-goal has TAG ("all": every row).

tools/pull_prices.py refreshes the file from the database before a build and decides what may change on its own.
"""
import json
import os
import re
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
SNAPSHOT = HERE / "data" / "prices.json"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
_DATA = None


def load():
    global _DATA
    if _DATA is None:
        _DATA = json.loads(Path(os.environ.get("PFX_PRICES") or SNAPSHOT).read_text())["items"]
    return _DATA


def money(v):
    v = round(float(v) + 1e-9, 2)
    return "$" + (f"{v:,.2f}" if v % 1 else f"{int(v):,}")


def plain(v):
    """The number as the tables' data-v writes it: 21, 99.99, 62.5 -> 62.50."""
    return money(v)[1:].replace(",", "")


def rows_of(soup):
    """The compare table as groups of rows: [(tags of the group, [row, ...])], in page order."""
    out = []
    for r in soup.select("#compare table tr"):
        if "grp" in (r.get("class") or []) or not out:
            out.append([])
        if r.get("data-key"):
            out[-1].append(r)
    return [g for g in out if g]


def picks_of(soup):
    """The pick panels: [[pick, ...]], in page order."""
    return [p.select(".pick[data-key]") for p in soup.select("#picks [data-panel]")]


def value(expr, items, soup):
    """The number a data-px expression stands for, as text."""
    if expr.startswith(("min:", "max:")):
        fn, tag = expr.split(":", 1)
        prices = [items[r["data-key"]]["price"] for g in rows_of(soup) for r in g
                  if tag == "all" or tag in (r.get("data-goal") or "").split()]
        return money(min(prices) if fn == "min" else max(prices))
    if expr.startswith("low:"):
        return money(items[expr[4:]]["low"])
    if expr in items:
        return money(items[expr]["price"])
    key, op, n = re.fullmatch(r"(.+)([*/])([\d.]+)", expr).groups()
    p = items[key]["price"]
    if op == "*":
        return money(p * float(n))
    if op == "/":
        return f"${p / float(n):.2f}"
    return money(p)


def _set_price_text(node, new):
    """Replace the first "$number" text inside node (the price itself; a per-ml note comes after it)."""
    for s in node.find_all(string=re.compile(r"\$\d")):
        old = re.search(r"\$\d[\d,]*(?:\.\d+)?", s).group(0)
        if old != new:
            s.replace_with(s.replace(old, new, 1))
        return old != new
    raise ValueError(f"no price text in {str(node)[:120]}")


def _day(iso, year=False, nb="\xa0"):
    """"26 Dec" or "26 Dec 2026"; the headline keeps day and month on one line, as the pages always did."""
    d = date.fromisoformat(iso)
    return f"{d.day}{nb}{MONTHS[d.month - 1]}" + (f" {d.year}" if year else "")


def dateline(soup, items):
    """Rewrite "Prices checked ..." and the list of dates behind it from the dates in the file."""
    line = soup.select_one("#compare .dateline")
    tip = line.select_one(".tip")
    seen = []  # (date, seller, row label) in table order
    for g in rows_of(soup):
        for r in g:
            tds = r.find_all("td")
            sc = r.select_one('td[data-label="Clinic"], td[data-label="Seller"]')
            first = tds[0].get_text(" ", strip=True)
            for junk in r.select(".low"):
                first = first.replace(junk.get_text(" ", strip=True), "").strip()
            seller = sc.get_text(" ", strip=True) if sc else first
            seen.append((items[r["data-key"]]["seen"], seller, re.sub(r",.*", "", first) if sc else ""))
    days = sorted({d for d, _, _ in seen})
    years = {d[:4] for d in days}
    lo, hi = date.fromisoformat(days[0]), date.fromisoformat(days[-1])
    if lo == hi:
        head = f"Prices checked {_day(days[0], True)}"
        tail = " Each price links to that page." if "Each price links to that page" in tip.get_text() else ""
        text = f"Every price here was read on {_day(days[0], True)} on the seller’s own page.{tail}"
    else:
        if lo.year != hi.year:
            head = f"Prices checked {_day(days[0], True)} to {_day(days[-1], True)}"
        elif lo.month != hi.month:
            head = f"Prices checked {_day(days[0])} to {_day(days[-1], True)}"
        else:
            head = f"Prices checked {lo.day} to {_day(days[-1], True)}"
        mixed = {s for s in {x[1] for x in seen} if len({d for d, s2, _ in seen if s2 == s}) > 1}
        parts = []
        for d in reversed(days):
            names = []
            for dd, seller, label in seen:
                n = f"{seller} {label}".strip() if seller in mixed else seller
                if dd == d and n not in names:
                    names.append(n)
            parts.append(f"{_day(d, len(years) > 1, ' ')}: {', '.join(names)}.")
        text = "Date we last saw each price on the seller’s page. " + " ".join(parts)
    line.find(string=re.compile("Prices checked")).replace_with(head)
    tip.string = text


def apply(site, soup, items=None):
    items = items or load()
    changed = set()
    for g in rows_of(soup):
        for r in g:
            it = items[r["data-key"]]
            cell = r.select_one('td[data-label="Price"]')
            if _set_price_text(cell, money(it["price"])):
                changed.add(id(g))
            cell["data-v"] = plain(it["price"])
            if r.get("data-ml"):
                per = it["price"] / float(r["data-ml"])
                for c in r.select('td[data-label="Per ml"], .perml'):
                    _set_price_text(c, f"${per:.2f}")
                    if c.name == "td":
                        c["data-v"] = f"{per:.2f}"
        if id(g) in changed:  # bars are drawn against the dearest row of the group
            cells = [r.select_one('td[data-label="Price"]') for r in g]
            top = max(float(c["data-v"]) for c in cells)
            for c in cells:
                bar = c.select_one(".bar i")
                if bar:
                    bar["style"] = f"width:{float(c['data-v']) / top * 100:.1f}%"
    for panel in picks_of(soup):
        for p in panel:
            it = items[p["data-key"]]
            _set_price_text(p.select_one(".price .cnt"), money(it["price"]))
            if p.get("data-ml"):
                _set_price_text(p.select_one(".price small"), f"${it['price'] / float(p['data-ml']):.2f}")
    for s in soup.select("[data-px]"):
        s.string = value(s["data-px"], items, soup)
    dateline(soup, items)
    for s in soup.select("span[data-px]"):
        s.unwrap()
    for t in soup.select("[data-key]"):
        del t["data-key"]
        if t.get("data-ml"):
            del t["data-ml"]
    soup.smooth()
    return soup
