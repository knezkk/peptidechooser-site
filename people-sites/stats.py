"""Visit and click counting for the four people sites: the tag, the cookie notice, the Privacy words and the page that
takes a device out of the count. One Google Analytics property per site, because a property links to one Search Console site."""
import re

GA = {"skin": "G-2363DEMFLQ", "hair": "G-79WHWSRQE3", "energy": "G-F89WR07KN2", "men": "G-VL43B7HBCD"}
CHAIN = ["skin", "hair", "energy", "men"]

NOTICE = ('<div class="ck" id="ck" role="region" aria-label="Cookie notice" hidden><p>We use Google Analytics to count visits and clicks. '
          'No ads, no selling of data. <a href="/privacy/">Privacy policy</a></p>'
          '<div><button type="button" data-ck="yes">Accept</button><button type="button" data-ck="no">Reject</button></div></div>')
FOOT = '<button type="button" class="ck-open" data-ck="open">Cookie preferences</button>'

# Privacy page: (old words, new words). Each old text must be on the page, or the build stops.
PRIVACY = [
    ("Our host keeps basic server logs, fonts load from Google, and sellers may set a cookie when you click a paid link.",
     "Our host keeps basic server logs, fonts load from Google, and Google Analytics counts visits only if you accept it. Sellers may set a cookie when you click a paid link."),
    ("<li><b>Paid links.</b>",
     "<li><b>Analytics, only if you accept.</b> We use Google Analytics 4 to count visits and to see which pages and which seller buttons people use. "
     "It runs only after you press “Accept” on the cookie notice, and it then sets its own cookies (named _ga and similar). "
     "If you press “Reject”, no analytics cookie is set and nothing is sent to Google Analytics. Google Analytics keeps this data for 14 months. "
     "We store your choice in your browser. You can change it at any time with “Cookie preferences” at the bottom of every page.</li>\n<li><b>Paid links.</b>"),
]


def add(site, rel, html, ver):
    """Put the counting tag, the notice and the footer button on one page."""
    html = html.replace("</head>", f'<link href="/stats.css?v={ver}" rel="stylesheet"/>\n</head>', 1)
    head, sep, foot = html.rpartition("<footer")
    foot2 = re.sub(r'(<a href="/privacy/">Privacy</a>)', r"\1" + FOOT, foot, count=1)
    if not sep or foot2 == foot:
        raise SystemExit(f"stats: no Privacy link in the footer of {site}/{rel}")
    html = head + sep + foot2
    if rel == "privacy/index.html":
        for old, new in PRIVACY:
            if html.count(old) != 1:
                raise SystemExit(f"stats: Privacy text not found once on {site}: {old[:60]}")
            html = html.replace(old, new)
    tag = f'<script src="/stats.js?v={ver}" data-ga="{GA[site]}" data-site="peptidesfor.{site}"></script>'
    return html.replace("</body>", f"{NOTICE}\n{tag}\n</body>", 1)


def not_counted_page(site):
    """/not-counted/: opening it marks the device with a cookie (set by the server, so Safari keeps it for a year);
    ?all=1 goes on to the next of the four sites; ?undo=1 counts the device again."""
    i = CHAIN.index(site)
    after = f"https://peptidesfor.{CHAIN[i + 1]}/not-counted/?all=1" if i + 1 < len(CHAIN) else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>This device is not counted</title>
<meta name="robots" content="noindex,nofollow"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{{font:18px/1.5 system-ui,sans-serif;max-width:34em;margin:18vh auto;padding:0 24px;color:#1c1c1c}}a{{color:inherit}}</style></head>
<body><h1 id="h">This device is not counted</h1><p id="p">Visits and clicks from this browser stay out of the statistics of peptidesfor.{site}.</p>
<script>
(function () {{
  var q = location.search, next = "{after}";
  if (/[?&]undo=1/.test(q)) {{
    document.cookie = "pfx_skip=;path=/;max-age=0;secure;samesite=lax";
    document.getElementById("h").textContent = "This device is counted again";
    document.getElementById("p").textContent = "The mark is gone from this browser for peptidesfor.{site}.";
    return;
  }}
  if (!/(?:^|; )pfx_skip=1/.test(document.cookie)) document.cookie = "pfx_skip=1;path=/;max-age=34560000;secure;samesite=lax";
  if (!/(?:^|; )pfx_skip=1/.test(document.cookie)) {{
    document.getElementById("h").textContent = "This did not work";
    document.getElementById("p").textContent = "This browser blocks cookies, so it cannot be marked on peptidesfor.{site}.";
    return;
  }}
  document.cookie.split(";").forEach(function (c) {{
    var n = c.split("=")[0].trim();
    if (/^_ga/.test(n)) document.cookie = n + "=;expires=Thu, 01 Jan 1970 00:00:00 GMT;path=/;domain=.peptidesfor.{site}";
  }});
  if (/[?&]all=1/.test(q)) {{
    if (next) location.replace(next);
    else document.getElementById("p").textContent = "Done on all four sites: skin, hair, energy and men.";
  }}
}})();
</script></body></html>
"""


HEADERS = ("/not-counted/*\n  Set-Cookie: pfx_skip=1; Path=/; Max-Age=34560000; Secure; SameSite=Lax\n"
           "  Cache-Control: no-store\n  X-Robots-Tag: noindex\n")
