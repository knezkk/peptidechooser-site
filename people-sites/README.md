# People sites

The four sites for people: peptidesfor.skin, peptidesfor.hair, peptidesfor.energy and peptidesfor.men.

- `src/<site>/`: the page texts, tables, prices and pictures.
- `build_site.py`, `hims.py`, `restart.css`, `restart.js`: the builder and the shared look.
- `icons/`: the goal pictures.
- `favicons/`: the browser tab icon of each site (`.ico` 16/32/48, 192 px PNG, 180 px for phones).
- `tools/check_links.py`: every internal link of a build must exist.

Build: `pip install beautifulsoup4`, then `python3 build_site.py`. The result is in `out/<site>/`.

- A plain build is a preview: every page carries `noindex`.
- `PFX_LAUNCH=1 python3 build_site.py` is the launch build: each page carries its real robots tag and is listed in `sitemap.xml` when Google may index it.
- Links to sellers go through `/out/<seller>/`. No link is a paid link yet.

Deploy: `.github/workflows/people-sites.yml` puts each site on its own Cloudflare Pages project (`peptidesfor-skin`, `-hair`,
`-energy`, `-men`). A branch gets a preview address; only `main` publishes the launch build.

Rules: `rules/README.md` (A-7 for addresses). Prices come only from dated reads; no dose advice.
