# Release pack, 4 Dec 2026: localhost preview → live (option A)

Owner decision (Karlo, 4 Dec 2026, chat): ship the localhost preview to peptidechooser.com **1:1** by adding the
preview layer to the build as one step after `build.py` (option A). Moving the layer into the source code
(option B) comes later, one part per week.

## What the localhost preview is

`build.py` output of branch `preview/nov20`, then the **preview layer** in this pack runs over `dist/`.
The finished result the owner approved on his localhost is the folder
`~/Desktop/Calude/Peptidi/development/Claude outputs/homepage-preview-2026-11-25/` (served on :8090).
`target-manifest.sha256` lists every file of that result (sha256, path), made 4 Dec 2026 16:45.

## Contents

- `layer/` : the layer. Python scripts, `preview.css`, `preview.js`, `pv-sources.css`, content JSON, images
  (`gen/` generated icons and backgrounds, `art3d/`, `art3d_new/` product scenes, `photos/`), `_patch.py`.
- `js-src/` : sources of `preview.js` (`preview.js.bak` + `new_quiz.js`, `new_table.js`, `new_sellers.js`,
  `new_goalstep.js`; `build.sh` shows how they are joined), `rebuild_site.sh` (the exact run order),
  `ctest.py` and `pltest.py` (Playwright tests, 329 and 63 checks).
- `tests/` : `linkcheck.py` (every internal link and #anchor), `gst.py` (goal question), `mm5.py` (mega menu),
  `ic.py` (icons, overflow), `gq.py` (goal tiles same size).

## Run order (from `js-src/rebuild_site.sh`, paths are the assistant's; replace with repo paths)

1. build `preview.js` from its sources (`js-src/build.sh`, first block), copy `preview.css`, `preview.js`,
   `pv-sources.css` and the image folders into `dist/assets/`.
2. scripts over `dist/`, in this order: newpairs, dirs, pairpage, patch_pages (with patch.py), faq_goals, peplist,
   presets, peppage, customcmp, legalpage, letterspage, sellerpage, sellersplit, clinicpages, learncopy,
   learnbody, learnpage, learnurls, learnindex, planfilter, legaldocs, aboutpages, goalstep, navfoot, newtab,
   megaicons, iconswap, redirects, linkfix. **linkfix is always last.**
3. delete `assets/art3d/*-320.webp` and `*-160.webp`.

## Known traps

- **Data snapshots.** `_clinicdata.json`, `_pepdata.json`, `_peps.json`, `_newpairs*.json`, `brand_prices.json`,
  `_pairslugs.json`, `_clpairslugs.json` are frozen copies of database data. On live they must be made from the
  build's own `data/site.json` (and `home.json`, `table.json`) at build time, or prices go stale. Content JSON
  (`learncopy.json`, `learnbody.json`, `aboutcopy.json`, `pep_content.json`, `pep_seo.json`, `letter_*.json`,
  `trustpilot.json`) stays as is.
- **Preview banner.** The dark "PREVIEW 29 Nov 2026 — not the live site." bar must not reach live.
- **Silent misses.** Every replace in the layer must fail the build when its target text is not found
  (same idea as `must()` in `_patch.py`). No step may skip silently.
- **Image cache versions.** Image URLs carry `?v=g5`; keep them.
- **The /out/ folder** (paid-link redirects) is not touched by the layer.

## Update 4 Dec 2026, 17:05 (after w3 T1)

- New layer step `layer/redirects.py`, run right before linkfix. It adds server 301s for every live URL the
  release removes: the 8 learn moves from `_redirects_learn.txt`, every old seller-vs-seller compare page
  (meta-refresh) (4 Dec 23:10: NOT the 3 shops aio-peptides, onyx-biolabs, unyx-peptides: owner decision 23 Nov 2026, they keep their archive pages from the build's LIVE_SELLER_ARCHIVE).
  All 19 URLs w3 flagged are covered. `target-manifest.sha256` is refreshed.
- Release check: every URL in the live sitemap must answer 200 or a 301 to a 200 page after the build.
