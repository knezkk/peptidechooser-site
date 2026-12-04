# Stand-in for the assistant's /home/claude/rootsrv.py (release R1, 4 Dec 2026): ROOT, async_playwright and `route`,
# which answers every request to https://pv.local/ from the files in ROOT (a folder gets its index.html, a miss 404.html).
import os, mimetypes
from playwright.async_api import async_playwright
ROOT = os.environ["PV_ROOT"]


async def route(r):
    u = r.request.url
    if not u.startswith("https://pv.local"):
        return await r.continue_()
    path = u.split("https://pv.local", 1)[1].split("#")[0].split("?")[0] or "/"
    f = os.path.join(ROOT, path.lstrip("/"))
    if os.path.isdir(f):
        f = os.path.join(f, "index.html")
    if not os.path.isfile(f) and os.path.isfile(f + ".html"):
        f += ".html"
    if not os.path.isfile(f):
        return await r.fulfill(status=404, body=open(os.path.join(ROOT, "404.html"), "rb").read(), content_type="text/html")
    ct = mimetypes.guess_type(f)[0] or "application/octet-stream"
    await r.fulfill(status=200, body=open(f, "rb").read(), content_type=ct)
