# Preview layer: data from the build (queue block D1, 4 Dec 2026)

The release pack (`release-pack-2026-12-04`) runs a layer of scripts over `dist/` after `build.py`. This folder holds the part
that keeps the layer's data fresh on live.

## What is frozen, and what is not

- `assets/pv-table.json` is the layer's only frozen copy of database data: every clinic plan and shop listing of the 34
  substances the goals list, with prices, terms, checks, letters and paid links. The pack's copy is from Nov 21, 2026.
  `peplist.py` and `faq_goals.py` read it.
- `_peps.json`, `_pepdata.json`, `_pairslugs.json`, `_newpairs.json`, `_newpairs_full.json`, `_clinicdata.json` and
  `_clpairslugs.json` are written by the layer itself during its run (`peplist.py`, `pairpage.py`, `newpairs.py`,
  `sellerpage.py`, `clinicpages.py`) from `dist/` and `pv-table.json`. A layer run that starts with none of them writes
  the same files as one that starts with the pack's copies (checked 4 Dec 2026).
- But in the pack's order `newpairs.py`, `dirs.py`, `pairpage.py` and `patch_pages.py` read `_peps.json` before
  `peplist.py` writes it, so they would read the copy of the run before.
- `brand_prices.json` is read by no layer script.
- `newpairs.py` types the brand prices into its own code (Wegovy $149/mo, Zepbound $349/mo, Mounjaro $1,391/mo, clinic
  counts). Those stay as typed until that script reads them from data.

## Use

```bash
python3 build.py
python3 tools/preview_layer/data_snapshots.py <layer dir> <out dir> --base-table <pack's pv-table.json>
cp <out dir>/pv-table.json dist/assets/pv-table.json
cp <out dir>/_*.json <out dir>/brand_prices.json <layer dir>/
# then the layer in the pack's order (js-src/rebuild_site.sh)
```

The script needs `python3.12` (the layer uses 3.12 f-strings; the deploy has 3.12) and stops on any failing layer step or
missing record. Its unit test: `python3 tools/test_data_snapshots.py`.
