"""Paid links of the people sites. data/paid.json holds the network's tracking link per site and seller page.

Where they go: the home page and the hub pages with prices (PAID_PAGES). Pages that explain a substance or a health
concern, guides and articles keep the plain link, as /disclosure/ says; their links use /out/<seller>/.../plain/.
Every paid link carries rel="sponsored" and the words "Paid link" (rules L-1)."""
import json
import re
from pathlib import Path

DATA = json.loads((Path(__file__).resolve().parent / "data" / "paid.json").read_text())
PAID_PAGES = {"index.html", "clinics/index.html", "products/index.html"}
AFF_ID = {"hair": "14685", "energy": "14686", "men": "14687"}
LABEL = '<span class="paidl">Paid link</span>'


def links(site):
    """{plain address: tracking link}; a link with another site's number stops the build."""
    out = {}
    for r in DATA[site]:
        if f"aff_id={AFF_ID[site]}" not in r["to"].split("?")[1].split("&") or not r["to"].startswith("https://track.revoffers.com/aff_c?"):
            raise SystemExit(f"data/paid.json: {site} {r['seller']}: not this site's tracking link")
        out[r["page"]] = r["to"]
    return out


def label(html, paths):
    """Mark every link to a paid /out/ page: rel="sponsored" and "Paid link" right after it."""
    def one(m):
        tag = re.sub(r'rel="[^"]*"', 'rel="sponsored nofollow noopener"', m.group(1), count=1)
        return tag + m.group(3) + LABEL if m.group(2) in paths else m.group(0)
    return re.sub(r'(<a\b[^>]*\bhref="(/out/[^"]*)"[^>]*>)(.*?</a>)', one, html, flags=re.S)


def out_page(to, name):
    """The redirect page: adds the page the click came from (path only) as sub1, so a sale can be traced to a page."""
    e = to.replace("&", "&amp;")
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Continue to {name}</title>\n'
            '<meta name="robots" content="noindex,nofollow"><meta name="viewport" content="width=device-width,initial-scale=1">\n'
            f'<script>(function(){{var u={json.dumps(to)};try{{var r=new URL(document.referrer);'
            'if(r.host===location.host)u+="&sub1="+encodeURIComponent(r.pathname.slice(0,50))}catch(e){}location.replace(u)})();</script>\n'
            f'<noscript><meta http-equiv="refresh" content="0;url={e}"></noscript></head>\n'
            f'<body><p><a href="{e}" rel="sponsored nofollow noopener">Continue to {name}</a></p></body></html>\n')
