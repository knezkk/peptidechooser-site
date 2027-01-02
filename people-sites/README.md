# People sites

The four sites for people: peptidesfor.skin, peptidesfor.hair, peptidesfor.energy and peptidesfor.men.

- `src/<site>/`: the page texts, tables, prices and pictures.
- `build_site.py`, `hims.py`, `restart.css`, `restart.js`: the builder and the shared look.
- `articles/<site>/<page>.html`, `articles.py`: articles with a publish date. A file starts with its address, title,
  `publish_on` (a day in US Eastern time) and price rows; the text follows in short tags. The launch build leaves an
  article out until its day (no page, no sitemap line, no menu entry, links to it become plain text), and the daily run
  publishes it. To move an article, change `publish_on`. Test a day with
  `PFX_LAUNCH=1 PFX_TODAY=2027-01-03 PFX_OUT=out-test python3 build_site.py`. A preview build shows every article.
- `icons/`: the goal pictures.
- `favicons/`: the browser tab icon of each site (`.ico` 16/32/48, 192 px PNG, 180 px for phones).
- `tools/check_links.py`: every internal link of a build must exist.
- `data/prices.json`, `prices.py`, `tools/pull_prices.py`: prices and dates. The pages name each price by its key in the
  peptide-data database (`data-key`, `data-px`); the build fills the numbers in. Each day the workflow reads
  `site.plan_prices` and takes a new price or date on its own unless a rule in `tools/pull_prices.py` holds it back
  (older than our last read, a jump over 25%, changed fees, a changed order). What is held back keeps the committed
  price and date and turns the run red after the deploy. To accept such a change: edit `data/prices.json` and the
  words on the page in one commit. A serum (`p/<product id>`) follows the database once its size is marked there for the daily read (`site.watched_products`, peptide-data spec 0044); an unmarked serum stays a hand read in that file.
- `tools/test_prices.py`: the tests of those rules.

Build: `pip install beautifulsoup4`, then `python3 build_site.py`. The result is in `out/<site>/`.

- A plain build is a preview: every page carries `noindex`.
- `PFX_LAUNCH=1 python3 build_site.py` is the launch build: each page carries its real robots tag and is listed in `sitemap.xml` when Google may index it.
- Links to sellers go through `/out/<seller>/`. `data/paid.json` holds the paid links per site, `paid.py` puts them on the home page and the price hubs (`/clinics/`, `/products/`) with `rel="sponsored"` and "Paid link" under the button. Every other page keeps the plain link (`/out/<seller>/.../plain/`), as the Disclosure page says. A site with no entry keeps the sentence "No link is paid yet".

Deploy: `.github/workflows/people-sites.yml` puts each site on its own Cloudflare Pages project (`peptidesfor-skin`, `-hair`,
`-energy`, `-men`). A branch gets a preview address; only `main` publishes the launch build.

Rules: `rules/README.md` (A-7 for addresses). Prices come only from dated reads; no dose advice. No price is typed into a
page: it goes into `data/prices.json` with its date.

## Approvals

- ODOBRENO DIZAJN - Karlo - 30. 12. 2026 - new article layout on the 28 new articles (topic photo, "Cheapest today" panel, facts as tiles, a picture by every section heading). Written in the project chat as the answer to the request for the article layout. It does not cover the article texts or the pages that were already live.
- ODOBRENO SEO - Karlo - 30. 12. 2026 - texts of the first four articles (31 Dec 2026): /peptides/copper-peptides/ (skin), /treatments/finasteride/ (hair), /treatments/nad-plus/ (energy), /treatments/trt/ (men). Written in the project chat as the answer to the request for those four texts, together with "scheduliraj automatski push da krene": the branch is merged and each approved article goes live by itself on its day. An article carries "approved" in its file once its text is approved; without it the launch build keeps it back.
- ODOBRENO SEO - Karlo - 1. 1. 2027 - texts of the eight articles for 2 and 3 Jan 2027: /products/copper-peptide-serums/ and /peptides/collagen-peptides/ (skin), /concerns/hair-loss-in-men/ and /treatments/minoxidil-for-women/ (hair), /peptides/cjc-1295-ipamorelin/ and /learn/are-peptides-safe/ (energy), /learn/normal-testosterone-levels/ and /treatments/enclomiphene/ (men). Written in the project chat as "odobreno za sliejdeca 3 dana", the answer to the reminder that the texts for 1 and 2 Jan wait. Asked which three days, he tapped "1., 2. i 3. 1." on the card in the project chat, so the four for 1 Jan 2027 are approved too: /compare/peptides-vs-retinol/ (skin), /treatments/minoxidil/ (hair), /peptides/sermorelin/ (energy), /concerns/low-testosterone/ (men). The articles of 4 Jan and later are not covered.
- ODOBRENO SEO - Karlo - 30. 12. 2026 - paid link wording on hair, energy and men: "No link is paid yet" is replaced by "Some buttons on this site are paid links" (intro, footer and Disclosure page), with "Paid link" at every paid button. Tapped on the approval card in the project thread. Skin keeps the old wording. "push" written in the project chat on 30. 12. 2026.
- ODOBRENO SEO - Karlo - 30. 12. 2026 - Strut Health finasteride shown at $16.33 a month ($49 for 90 days; one month is $25), first in the finasteride lists on hair and men with "Lowest 3-month price", and both prices written to the database. Tapped on the decision card in the project thread together with "push" (PR #299).
