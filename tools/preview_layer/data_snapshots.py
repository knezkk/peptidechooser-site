"""The preview layer's database data, made from the build's own data at build time (queue block D1, 4 Dec 2026).

    python3 tools/preview_layer/data_snapshots.py <layer dir> <out dir> [--dist dist] [--base-table FILE]
                                                  [--python python3.12] [--allow-missing]

Run after build.py and before the layer. It reads data/site.json through build.py, so the numbers are the ones the pages
print. <layer dir> is the release pack's layer folder (release-pack-2026-12-04/layer). <out dir> gets the eight files the
layer reads, all fresh:

  pv-table.json      the layer's only frozen copy of database data (assets/pv-table.json; read by peplist.py and
                     faq_goals.py): one row per clinic plan and per shop listing of each substance the goals list. Its goal
                     labels and their order are editorial and come from the pack's copy (--base-table, default
                     <layer dir>/pv-table.json); every row and the date come from the data.
  brand_prices.json  the cheapest clinic plan of Ozempic, Zepbound, Wegovy and Mounjaro (no layer script reads it today).
  _peps, _pepdata, _pairslugs, _newpairs, _newpairs_full, _clinicdata, _clpairslugs
                     the layer writes these itself from dist/ and pv-table.json (peplist.py, pairpage.py, newpairs.py,
                     sellerpage.py, clinicpages.py). This script runs the layer once on a throwaway copy of dist/, with no
                     old copy present and peplist.py first, and keeps what it wrote. Copied into the layer folder before
                     the real run, newpairs.py, dirs.py, pairpage.py and patch_pages.py no longer read a _peps.json from an
                     earlier run (they run before peplist.py in the pack's order).

Nothing is dropped silently: a substance that had rows in the pack's copy and has none now, a new one, a brand with no
plan, or a layer step that fails is printed, and the script exits 1 (--allow-missing: list the missing records, exit 0).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

KIND = {"compounded": "Pharmacy-made", "branded": "Brand", "oral_branded": "Brand pill", "generic": "Generic", "other": "Other"}
GROUP = {"research_use_only": "Research use only", "compounded": "Pharmacy-made", "fda_approved": "FDA approved", "cosmetic": "Cosmetic"}
BRANDS = ("Ozempic", "Zepbound", "Wegovy", "Mounjaro")
MAKER = re.compile(r"NovoCare|LillyDirect|Lilly Direct", re.I)


def money(x):
    """$99, $99.50: whole dollars without cents."""
    x = float(x)
    return f"${x:,.0f}" if x == int(x) else f"${x:,.2f}"


def plan_terms(p):
    """"incl. $99/mo membership, $65 consult, 3-month commitment" from the plan's own fields."""
    out = []
    fee = p.get("membership_fee_monthly")
    if fee is not None and float(fee) > 0:
        out.append(f"incl. ${round(float(fee)):,}/mo membership")  # whole dollars, as the pack's copy
    if p.get("consult_fee") is not None and float(p["consult_fee"]) > 0:
        out.append(f"${round(float(p['consult_fee'])):,} consult")
    if (p.get("commitment_months") or 0) > 1:
        out.append(f"{int(p['commitment_months'])}-month commitment")
    return ", ".join(out)


def plan_desc(b, p):
    """"Pharmacy-made · injection vial", "Brand pill · tablet", "Generic", or the form alone when the kind is not stated."""
    kind = KIND.get(p.get("product_kind") or "", "")
    form = (p.get("dosage_form") or "").replace("_", " ")
    return " · ".join(x for x in (kind, form) if x)


def seller_bits(b, slug):
    """The seller columns every row carries: score, letters, paid link, logo, states not served."""
    r = b.PROFILES.get(slug) or {}
    score = b.score_of(r) if r else None
    return {"fl": len(b.SELLER_LETTERS.get(slug, [])), "o": f"/out/{slug}/" if b.has_paid(slug) else None,
            "sc": [score, b.out_of(r)] if score is not None else None,
            # rule D-18 (block X6, 6 Dec 2026): the real logo of a seller with a paid link, from build.py (its file name may
            # differ from the slug: found-found-health.png); a seller without one gets none and the table draws its monogram
            "lg": ((b.CLINIC_PROFILES.get(slug) or {}).get("logo_path") or (b.TOOL_LOGOS.get(slug) or {}).get("logo_path")
                   if slug in b.PAID_SLUGS else None),
            "x": list(b.CLINIC_STATES.get(slug, {}).get("not_in", []))}


def clinic_rows(b, sub):
    rows = []
    for p in b.PLANS + b.PER_ORDER_PLANS:
        if sub not in b.plan_subs(p):
            continue
        # the standard monthly price with the membership included (the pack's copy), not build.py's "from" rate of a
        # longer plan (block 54), which build.py moved into price_monthly and kept the standard one in price_standard.
        # A plan with no monthly price: p None, "$80 per order" when the data has an order price (the pack's copy, from
        # Nov 21, said "Price on request" for these; their order prices came later), else "Price on request".
        mon = p["price_standard"] if p.get("price_standard") is not None else p.get("price_monthly")
        price = float(mon) if mon is not None else None
        pd = (f"{money(price)}/mo" if price is not None else
              f"{money(p['price_per_order'])} per order" if p.get("price_per_order") is not None else "Price on request")
        rows.append({"sl": p["seller_slug"], "n": b.seller_base(p["seller_name"]), "k": "clinic", "it": p["plan_name"],
                     "d": plan_desc(b, p), "f": plan_terms(p), "p": price,
                     "pd": pd, "rg": p.get("regulatory_group"), "ls": (p.get("last_seen") or p.get("observed_at") or "")[:10],
                     **seller_bits(b, p["seller_slug"]), "u": p.get("pricing_url"),
                     "rgl": GROUP.get(p.get("regulatory_group"), p.get("regulatory_group"))})
    return rows


def shop_rows(b, sub):
    rows = []
    for x in b.DATA.get("products") or []:
        if x.get("substance_slug") != sub or x["seller_slug"] in b.CLINIC_PROFILES:
            continue
        ppm = x.get("price_per_mg")
        lab = "lab report" if x.get("has_coa") else "no lab report"
        rows.append({"sl": x["seller_slug"], "n": b.seller_base(x["seller_name"]), "k": "shop", "it": x["product_name"],
                     "d": ", ".join(y for y in (x.get("form") or "", lab) if y), "f": "", "p": ppm,
                     "pd": f"${float(x['price_usd']):,.2f}" + (f" · ${float(ppm):,.2f}/mg" if ppm is not None else ""),
                     "rg": x.get("regulatory_group"), "ls": (x.get("last_seen") or "")[:10],
                     **seller_bits(b, x["seller_slug"]), "u": None, "o": None, "lg": None, "x": [],
                     "rgl": GROUP.get(x.get("regulatory_group"), x.get("regulatory_group"))})
    return rows


KEYS = ["sl", "n", "k", "it", "d", "f", "p", "pd", "rg", "ls", "fl", "o", "u", "sc", "lg", "x", "rgl"]


def pv_table(b, base):
    names = {x["substance_slug"]: x.get("canonical_name") or x["substance_slug"] for x in b.DATA.get("substances") or []}
    subs = {}
    for g in base["goals"]:
        for s in g["s"]:
            if s in subs:
                continue
            rows = clinic_rows(b, s) + shop_rows(b, s)
            rows.sort(key=lambda r: (r["k"] != "clinic", r["p"] is None, r["p"] or 0, r["n"], r["it"]))
            subs[s] = {"n": names.get(s, s), "r": [{k: r[k] for k in KEYS} for r in rows]}
    return {"checked": b.DATA.get("pulled_at") or b.DATA_CHECKED, "goals": base["goals"], "subs": subs}


def brand_prices(b):
    out = {}
    for name in BRANDS:
        # online clinics only: the maker's own pharmacy (NovoCare, LillyDirect) is not one (the pack's copy left it out)
        plans = [p for p in b.PLANS if p.get("price_monthly") is not None and b.plan_kind(p) == "brand"
                 and b.brand_base(p["plan_name"]) == name and not MAKER.search(p["seller_name"])]
        if not plans:
            print(f"data_snapshots: no plan for {name}")
            continue
        std = lambda p: float(p["price_standard"] if p.get("price_standard") is not None else p["price_monthly"])  # noqa: E731
        low = min(plans, key=lambda p: (std(p), p["seller_name"]))
        out[name] = {"from": std(low), "seller": b.seller_base(low["seller_name"]), "plan": low["plan_name"],
                     "clinics": len({p["seller_slug"] for p in plans})}
    return out


# the pack's run order up to the last writer (js-src/rebuild_site.sh), peplist.py first so _peps.json is fresh for the rest
PREPASS = ["peplist", "newpairs", "dirs", "pairpage", "patch_pages", "faq_goals", "peplist", "presets", "peppage", "customcmp",
           "legalpage", "letterspage", "sellerpage", "sellersplit", "clinicpages"]
WRITTEN = ["_peps.json", "_pepdata.json", "_pairslugs.json", "_newpairs.json", "_newpairs_full.json", "_clinicdata.json",
           "_clpairslugs.json"]


def prepass(layer, dist, table, out, python):
    """Run the layer on a throwaway copy of dist/ and keep the seven files it writes. Any failing step stops it."""
    import shutil  # noqa: PLC0415
    import subprocess  # noqa: PLC0415
    import tempfile  # noqa: PLC0415
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        pv, site = tmp / "pv", tmp / "site"
        shutil.copytree(layer, pv)
        shutil.copytree(dist, site)
        for f in pv.glob("_*.json"):
            f.unlink()  # no old copy: every file below is written by this run
        (site / "assets").mkdir(exist_ok=True)
        (site / "assets" / "pv-table.json").write_text(table, encoding="utf-8")
        patch = pv / "patch.py"  # the pack's patch.py names the assistant's folder; the copy points at its own
        patch.write_text(patch.read_text(encoding="utf-8").replace("/mnt/user-data/outputs/pv", str(pv)), encoding="utf-8")
        for step in PREPASS:
            cmd = [python, str(pv / f"{step}.py"), str(site)] + ([str(patch)] if step == "patch_pages" else [])
            run = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True)
            if run.returncode:
                sys.exit(f"data_snapshots: layer step {step} failed:\n{run.stdout[-800:]}{run.stderr[-1500:]}")
        for f in WRITTEN:
            if not (pv / f).exists():
                sys.exit(f"data_snapshots: the layer run wrote no {f}")
            shutil.copy(pv / f, out / f)


def main(layer, out, allow_missing=False, dist=None, base_table=None, python="python3.12"):
    import build as b  # noqa: PLC0415 (build.py loads data/site.json and prints its own notes)
    layer, out = Path(layer), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    base_table = Path(base_table) if base_table else layer / "pv-table.json"
    if not base_table.exists():
        sys.exit(f"data_snapshots: {base_table} not found (the pack's copy gives the goal labels and their order)")
    base = json.loads(base_table.read_text(encoding="utf-8"))
    table = pv_table(b, base)
    bp = brand_prices(b)
    # a substance the pack's copy had rows for and the data has none for now; one the goals list that the copy did not hold
    missing = [f"pv-table: {s} had {len(base['subs'][s]['r'])} rows, now none" for s, x in table["subs"].items()
               if not x["r"] and base["subs"].get(s, {}).get("r")]
    missing += [f"pv-table: {s} is new (not in the pack's copy)" for s in table["subs"] if s not in base["subs"]]
    old_bp = json.loads((layer / "brand_prices.json").read_text(encoding="utf-8")) if (layer / "brand_prices.json").exists() else {}
    missing += [f"brand_prices: {k} has no plan" for k in old_bp if k not in bp]
    text = json.dumps(table, ensure_ascii=False, separators=(",", ":"))
    (out / "pv-table.json").write_text(text, encoding="utf-8")
    (out / "brand_prices.json").write_text(json.dumps(bp), encoding="utf-8")
    prepass(layer, Path(dist or ROOT / "dist"), text, out, python)
    for m in missing:
        print("data_snapshots:", m)
    print(f"data_snapshots: pv-table {sum(len(x['r']) for x in table['subs'].values())} rows over {len(table['subs'])} substances; "
          f"brand_prices {len(bp)}; layer files {len(WRITTEN)}")
    return 1 if missing and not allow_missing else 0


def cli(argv):
    opts, args, i = {}, [], 0
    while i < len(argv):
        a = argv[i]
        if a == "--allow-missing":
            opts["allow_missing"] = True
        elif a in ("--dist", "--base-table", "--python"):
            opts[a[2:].replace("-", "_")] = argv[i + 1]
            i += 1
        else:
            args.append(a)
        i += 1
    if len(args) != 2:
        sys.exit(__doc__)
    return main(args[0], args[1], **opts)


if __name__ == "__main__":
    sys.exit(cli(sys.argv[1:]))
