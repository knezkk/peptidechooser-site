"""Tests of the price rules (tools/pull_prices.py) and of what the pages then show (prices.py).

Run: python3 tools/test_prices.py     (plain asserts, no test runner needed)
The fixture is site.plan_prices as read on 29 Dec 2026 for the plans the four sites show.
One row is newer: Strut finasteride, read again on 30 Dec 2026 ($25 for 30 days, $49 for 90 days = $16.33 a month).
"""
import json
import sys
from datetime import date
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import prices  # noqa: E402
import pull_prices as pp  # noqa: E402

SNAP = json.loads(prices.SNAPSHOT.read_text())["items"]
ROWS = pp.from_file(ROOT / "tools" / "fixtures" / "plans-2026-12-29.txt")
TODAY = date(2026, 12, 29)
NASAL, EDEN, CORE_N, CORE_I = "healthrx/nad-nasal-spray", "eden-eden-health-international-inc/nad-nasal-spray", "coreage-rx/nad-nasal", "coreage-rx/nad-injectable"


def soups():
    return {s: BeautifulSoup((ROOT / "src" / s / "index.html").read_text(), "html.parser") for s in pp.SITES}


def run(change=None, drop=None):
    rows = [dict(r) for r in ROWS if r["k"] != drop]
    for r in rows:
        if change and r["k"] in change:
            r.update(change[r["k"]])
    return pp.merge(SNAP, rows, soups(), TODAY)


def text(site, items):
    return " ".join(prices.apply(site, soups()[site], items).get_text(" ", strip=True).replace("\xa0", " ").split())


# every key on the pages and in the articles is in the committed file, and every plan key was in the database on 29 Dec
used = set().union(*(pp.keys_of(s) for s in soups().values()))
used |= {r["key"] for s in pp.SITES for f in sorted((ROOT / "articles" / s).glob("*.html"))
         for r in json.loads(f.read_text().split("</script>", 1)[0].split(">", 1)[1]).get("rows", [])}
assert used == set(SNAP), used ^ set(SNAP)
assert {k for k in used if not k.startswith("p/")} == {r["k"] for r in ROWS}

# 1. the database as it was: no price moves, dates get newer
items, problems, notices = run()
assert not problems, problems
assert all(items[k]["price"] == SNAP[k]["price"] for k in items)
# Gala Health: $149 per 28 days is stored as $161.42 a month (13 four-week supplies a year); read on the page 29 Dec
assert items["gala-health/nad-injection"] == SNAP["gala-health/nad-injection"] and SNAP["gala-health/nad-injection"]["price"] == 161.42
assert not notices, notices
assert items[CORE_N]["seen"] == "2026-12-29" and items["mydrhank/finasteride"]["seen"] == "2026-12-26"
assert "Prices checked 26 to 29 Dec 2026" in text("energy", items)

# 2. a small change that keeps the order goes through, with its date
items, problems, _ = run({NASAL: dict(p="134.50", seen="2026-12-30")})
assert not problems and items[NASAL] == dict(SNAP[NASAL], price=134.5, seen="2026-12-30")
assert "$134.50" in text("energy", items)

# 3. a change that would make "Second lowest" false is not taken, and says so
items, problems, _ = run({NASAL: dict(p="136", seen="2026-12-30")})
assert items[NASAL] == SNAP[NASAL] and len(problems) == 1 and problems[0].startswith("energy:"), problems

# 4. a jump of more than 25% is not taken
items, problems, _ = run({"rugiet/sermorelin-injection": dict(p="49", seen="2026-12-30")})
assert items["rugiet/sermorelin-injection"] == SNAP["rugiet/sermorelin-injection"] and "jump" in problems[0]

# 5. a changed fee is not taken
items, problems, _ = run({"hone-health/testosterone-cream": dict(mem="35", seen="2026-12-30")})
assert items["hone-health/testosterone-cream"] == SNAP["hone-health/testosterone-cream"] and "fees" in problems[0]

# 6. a plan that left the database keeps its last price and date
items, problems, _ = run(drop="winona/minoxidil-hair-serum")
assert items["winona/minoxidil-hair-serum"] == SNAP["winona/minoxidil-hair-serum"] and "not in the database" in problems[0]

# 7. the lowest price moves: sentences, the "Price from" column and the home page follow
items, problems, _ = run({CORE_N: dict(p="90"), CORE_I: dict(p="90")})
assert not problems, problems
t = text("energy", items)
assert "$90 to $249 a month" in t and "$93" not in t, [t[i - 40:i + 20] for i in range(len(t)) if t.startswith("$93", i)]

# 8. only one of two equal prices moves: "same price" would be false
items, problems, _ = run({CORE_N: dict(p="90")})
assert items[CORE_N]["price"] == 93 and problems

# 9. an older database row never replaces a later read
items, problems, _ = run({"mydrhank/finasteride": dict(p="45", seen="2026-12-05")})
assert items["mydrhank/finasteride"] == SNAP["mydrhank/finasteride"] and not problems

# 9b. a plan shown at its longer-plan price ("base" is the one-month price): the lower price is followed, never the base
STRUT = "strut-health-strut-health-llc/oral-finasteride"
items, problems, _ = run({STRUT: dict(low="16", seen="2026-12-31")})
assert not problems and items[STRUT] == dict(SNAP[STRUT], price=16.0, seen="2026-12-31")
for ch in (dict(p="27"), dict(low=None)):
    items, problems, _ = run({STRUT: dict(ch, seen="2026-12-31")})
    assert items[STRUT] == SNAP[STRUT] and STRUT in problems[0], problems

# 10. with the committed file, apply() leaves no marker behind and changes no price
for s in pp.SITES:
    before = soups()[s]
    after = prices.apply(s, soups()[s], SNAP)
    assert not after.select("[data-key], [data-px]")
    cells = lambda x: [c.get_text(" ", strip=True) for c in x.select('#compare td[data-label="Price"], #picks .price')]
    assert cells(before) == cells(after), s
# serums (site.watched_products): a marked one follows the database, an unmarked one stays a hand read
ARG, COPPER = "p/500553", "p/500555"
serum = lambda k, p, seen: dict(k=k, p=p, mem=None, cf=None, cm=None, low=None, seen=seen)  # noqa: E731
items, problems, _ = pp.merge(SNAP, ROWS + [serum(ARG, "9.70", "2026-12-30")], soups(), TODAY)
assert not problems and items[ARG] == dict(SNAP[ARG], seen="2026-12-30") and items[COPPER] == SNAP[COPPER]
assert "Prices checked 26 to 30 Dec 2026" in text("skin", items)
items, problems, _ = pp.merge(SNAP, ROWS + [serum(ARG, "10.20", "2026-12-30")], soups(), TODAY)
assert not problems and items[ARG]["price"] == 10.2 and "$10.20" in text("skin", items)
items, problems, _ = pp.merge(SNAP, ROWS + [serum(ARG, "19.70", "2026-12-30")], soups(), TODAY)
assert len(problems) == 1 and "jump" in problems[0] and items[ARG] == SNAP[ARG]

print("prices: all tests pass")
