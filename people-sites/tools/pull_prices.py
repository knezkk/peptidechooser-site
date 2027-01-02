"""Refresh the people sites' prices and dates from the peptide-data database before a build.

Reads site.plan_prices through the read-only role (SITE_DATABASE_URL, the same secret the main site uses) and writes
the file the build reads (PFX_PRICES). The committed data/prices.json is the last state a person looked at; a price
moves away from it on its own only when nothing written around it can become false:

  1. Newest read wins. A database row seen before the date in data/prices.json is older than what we have: kept as is.
  2. A price that moves more than 25% in one go is not taken (a typing error in the database looks like this).
  3. A fee, a commitment or a longer-plan price that changed is not taken: the pages write those out in words.
  4. Order stays. In every table group and every list of three picks, "cheaper than", "same price as" between
     neighbours must stay as it is, because the pages say "Lowest price", "Second lowest", "Same price".
     A plan with "base" in data/prices.json is shown at its longer-plan price (lowest_monthly), with the length and the
     one-month price ("base") written on the page; a changed or missing one of the two is not taken.
  5. A plan that left the database, or has no price there, keeps its last price and date.

Whatever is not taken stays at the committed value with its old date, is listed in --problems, and the workflow turns
red after the deploy, so a person rewrites the page.

Serums ("p/<product id>") come from site.watched_products (peptide-data spec 0044): the product pages a person marked,
read once a day. The same rules apply. A serum that is not in that view (not marked, or the view is not there yet)
keeps its committed price and date without a problem line: it is a hand read.

Usage: python3 tools/pull_prices.py --out build-prices.json --problems price-problems.txt [--rows file]
Without SITE_DATABASE_URL and without --rows it copies the committed file, so a local build needs no database.
"""
import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import prices  # noqa: E402

SITES = ("skin", "hair", "energy", "men")
BIG = 0.25
STALE_DAYS = 30
FEES = ("mem", "cf", "cm", "low")
SQL = """select seller_slug || '/' || plan_slug as k, price_monthly as p, membership_fee_monthly as mem, consult_fee as cf,
                commitment_months as cm, lowest_monthly as low, last_seen as seen
         from site.plan_prices"""
# one marked size per product; a product with several marked sizes has no single price and is left out
SQL_SERUMS = """select 'p/' || product_id as k, min(price_usd) as p, null as mem, null as cf, null as cm, null as low,
                       min(last_seen) as seen
                from site.watched_products group by product_id having count(*) = 1"""


def from_database(url):
    import psycopg  # installed in CI only

    def read(con, sql):
        with con.cursor() as cur:
            cur.execute(sql)
            cols = [d.name for d in cur.description]
            return [dict(zip(cols, r)) for r in cur.fetchall()]

    with psycopg.connect(url, connect_timeout=10, options="-c statement_timeout=5000", autocommit=True) as con:
        rows = read(con, SQL)
        try:
            rows += read(con, SQL_SERUMS)
        except psycopg.errors.UndefinedTable:  # the database has no such view yet: serums stay hand reads
            print("site.watched_products is not there: serums keep the committed prices")
        return rows


def from_file(path):
    """key|price|membership|consult fee|commitment months|longer-plan price|last seen, one plan a line (tests)."""
    out = []
    for line in Path(path).read_text().splitlines():
        if line.strip():
            c = line.split("|")
            out.append(dict(k=c[0], p=c[1] or None, mem=c[2] or None, cf=c[3] or None, cm=c[4] or None, low=c[5] or None, seen=c[6]))
    return out


def num(v):
    return None if v is None else float(v)


def shape(items, site_soups):
    """Per site: the 'cheaper / same / dearer' sign between neighbours of every table group and pick panel."""
    out = {}
    for site, soup in site_soups.items():
        lists = [[r["data-key"] for r in g] for g in prices.rows_of(soup)] + [[p["data-key"] for p in panel] for panel in prices.picks_of(soup)]
        out[site] = [[(items[a]["price"] > items[b]["price"]) - (items[a]["price"] < items[b]["price"]) for a, b in zip(keys, keys[1:])] for keys in lists]
    return out


def keys_of(soup):
    return {t["data-key"] for t in soup.select("[data-key]")}


def merge(snapshot, rows, site_soups, today):
    """-> (items for the build, problems, notices)."""
    db = {r["k"]: r for r in rows}
    used = set(snapshot)  # the pages and the articles: tools/test_prices.py holds the file to exactly those
    items = {k: dict(v) for k, v in snapshot.items()}
    problems, notices = [], []
    for k in sorted(used):
        old = snapshot[k]
        r = db.get(k)
        if r is None and k.startswith("p/"):
            continue  # a serum nobody marked for the daily read
        if r is None or r["p"] is None:
            problems.append(f"{k}: not in the database any more, or it has no price there. Shown: {prices.money(old['price'])}, {old['seen']}.")
            continue
        new, seen = float(r["p"]), str(r["seen"])[:10]
        if "base" in old:
            if seen < old["seen"]:
                continue
            if new != old["base"] or r.get("low") is None:
                problems.append(f"{k}: shown at its longer-plan price, but the one-month price ({prices.money(old['base'])} -> {prices.money(new)}) or the longer plan changed in the database. Kept as shown.")
                continue
            new, r = float(r["low"]), dict(r, low=None)
        if seen < old["seen"]:
            if new != old["price"]:
                notices.append(f"{k}: the database says {prices.money(new)} (seen {seen}); the page keeps {prices.money(old['price'])}, read later ({old['seen']}).")
            continue
        fees = [f for f in FEES if num(r.get(f)) != num(old.get(f))]
        if fees:
            was = ", ".join(f"{f} {old.get(f)} -> {num(r.get(f))}" for f in fees)
            problems.append(f"{k}: fees or terms changed in the database ({was}). The pages write them in words; kept as shown.")
            continue
        if new != old["price"] and abs(new - old["price"]) / old["price"] > BIG:
            problems.append(f"{k}: {prices.money(old['price'])} -> {prices.money(new)} is a jump of more than {int(BIG * 100)}%. Not taken; a person checks the seller's page.")
            continue
        items[k] = dict(old, price=new, seen=seen)
    # the order rule: undo the price changes of a site whose "cheaper than / same as" pattern would change
    want = shape(snapshot, site_soups)
    for _ in range(len(SITES) + 1):
        got = shape(items, site_soups)
        bad = [s for s in site_soups if got[s] != want[s]]
        if not bad:
            break
        for s in bad:
            moved = sorted(k for k in keys_of(site_soups[s]) if items[k]["price"] != snapshot[k]["price"])
            what = ", ".join(f"{k} {prices.money(snapshot[k]['price'])} -> {prices.money(items[k]['price'])}" for k in moved)
            problems.append(f"{s}: a new price changes the order of the table or of the picks ({what}). Not taken; the page's words need a person.")
            for k in moved:
                items[k] = dict(snapshot[k])
    for k in sorted(used):
        age = (today - date.fromisoformat(items[k]["seen"])).days
        if age > STALE_DAYS:
            notices.append(f"{k}: last seen {items[k]['seen']}, {age} days ago.")
    return items, problems, notices


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--problems", required=True)
    ap.add_argument("--rows")
    a = ap.parse_args()
    snapshot = json.loads(prices.SNAPSHOT.read_text())["items"]
    url = os.environ.get("SITE_DATABASE_URL", "")
    if a.rows:
        rows = from_file(a.rows)
    elif url:
        try:
            rows = from_database(url)
        except Exception as e:  # the sites still build, from the committed file, and the run turns red
            Path(a.out).write_text(json.dumps({"items": snapshot}, indent=1) + "\n")
            Path(a.problems).write_text(f"The database could not be read ({type(e).__name__}). The sites keep the committed prices.\n")
            print("database not read:", type(e).__name__)
            return
    else:
        Path(a.out).write_text(json.dumps({"items": snapshot}, indent=1) + "\n")
        Path(a.problems).write_text("")
        print("no SITE_DATABASE_URL: the committed prices are used")
        return
    soups = {s: BeautifulSoup((ROOT / "src" / s / "index.html").read_text(), "html.parser") for s in SITES}
    items, problems, notices = merge(snapshot, rows, soups, date.today())
    Path(a.out).write_text(json.dumps({"items": items}, indent=1) + "\n")
    Path(a.problems).write_text("".join(p + "\n" for p in problems))
    moved = [k for k in items if items[k]["price"] != snapshot[k]["price"]]
    fresh = [k for k in items if items[k]["seen"] != snapshot[k]["seen"]]
    print(f"{len(rows)} prices read; {len(moved)} prices changed, {len(fresh)} dates newer, {len(problems)} problems, {len(notices)} notices")
    for k in moved:
        print(f"  price  {k}: {prices.money(snapshot[k]['price'])} -> {prices.money(items[k]['price'])}")
    for p in problems:
        print("  PROBLEM", p)
    for n in notices:
        print("  note   ", n)


if __name__ == "__main__":
    main()
