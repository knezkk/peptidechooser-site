"""Clinic price tables for guides, from the database (queue block X8, owner 7 Dec 2026).

tirz_clinic_table is the clinic table of /learn/compounded-tirzepatide-price/ (w3 writes the guide's words; its tirz_table()
calls this). Look (owner's choice, 7 Dec 2026, 01:30): the "Where to buy" table of Home (design/pages/localhost-parts.md,
Where to buy table), drawn here as static HTML with the layer's own classes (preview.css: pt-table, pt-row, pt-band,
pt-yours, pbadge, pv-lg), so it needs no script and is seen in the live look only through the preview layer (rule D-19).

Columns, as on Home: Product (the plan) · Seller (logo for a seller with a paid link, monogram for the rest, D-18) ·
FDA status · How you take it · Is the seller legit? · Price · our review. Under the price: the intro or sale price and the
price after it, a 4-week bill, the commitment, the shortest-plan price, the care fee (membership) and "Checked <date>" (S-4).
A badge has its word under it, because a guide loads no tooltip script. Instead of the green Visit button each row links
to the seller's page on our site: a guide carries no paid link (site-map rules 4.5). Price per dose step has no field yet
(data task 70): its column (B-6a, DRAFT) waits for its own block.

Top 3 picks, from data only (TOP3_RULE). The other rows follow under "All other clinics we track": paid sellers first
(D-14), then each group cheapest first.
"""
from html import escape

TOP3_RULE = ("Candidates: plans with a monthly price whose seller has a page, no FDA warning letter and its terms, privacy "
             "and refund pages (No red flags or Verified); only sellers with a paid link when 3 such sellers exist (D-14); "
             "one plan per seller. Cheapest = lowest monthly price. Recommended = Verified before No red flags, then "
             "lowest price. Premium = highest monthly price with a known care fee (else highest price).")

# the layer's badge map (js-src/new_table.js BMAP and GI): label -> (icon, colour class)
BADGES = {"Pharmacy-made": ("pharmacy", "b-a"), "FDA warning letter": ("fda-letters", "b-r"), "Caution": ("warning", "b-a"),
          "No red flags": ("shield", "b-b"), "Verified": ("shield-check", "b-g")}
TIERS = ["FDA warning letter", "Caution", "No red flags", "Verified"]
FORMS = [("Dissolves in the mouth", ("odt", "drops", "sublingual", "troche", "lozenge")),
         ("Pill", ("tablet", "capsule", "oral", "pill")), ("Injection", ("inject", "vial", "pen", "syringe"))]


def _key(r):
    return (r["seller_slug"], r["plan_slug"])


def _badge(label):
    icon, cls = BADGES[label]
    return (f'<span class="pbadge pbadge-i {cls}" role="img" aria-label="{escape(label)}"><img class="gi gi-p" '
            f'src="/assets/gen/icon-{icon}.webp?v=g6" alt="" width="26" height="26"></span>')


def _tier(b, r):
    """The Home table's verdict (new_table.js tierOf) for a clinic: 0 letter, 1 caution, 2 no red flags, 3 verified."""
    p = b.PROFILES.get(r["seller_slug"]) or {}
    if (r.get("fda_letter_count") or 0) > 0 or not p.get("score_no_fda_letter"):
        return 0
    if not p.get("score_legal_pages"):
        return 1
    return 3 if p.get("score_registered_company") else 2


def _form(r):
    d = " ".join(str(r.get(k) or "") for k in ("dosage_form", "route", "plan_name")).lower()
    for label, words in FORMS:
        if any(w in d for w in words):
            return label
    return "Ask the clinic"


def _seller(b, r):
    slug, name = r["seller_slug"], b.seller_base(r["seller_name"])
    lg = ((b.CLINIC_PROFILES.get(slug) or {}).get("logo_path") or (b.TOOL_LOGOS.get(slug) or {}).get("logo_path")
          if slug in b.PAID_SLUGS else None)
    mono = "".join(w[0] for w in "".join(c for c in name if c.isalnum() or c == " ").split())[:2].upper()
    tile = (f'<img class="pv-lg" src="/{escape(lg.lstrip("/"))}" alt="" width="32" height="32" loading="lazy">' if lg
            else f'<span class="pv-lg pv-mono" aria-hidden="true">{escape(mono)}</span>')
    link = (f'<a class="pv-sn" href="/sellers/{slug}/">{escape(name)}</a>' if slug in b.PROFILES
            else f'<span class="pv-sn">{escape(name)}</span>')
    return tile + link


def _price(b, r, ref):
    lines = [x for x in b.price_kind_notes(r) if x != b.MEMBERSHIP_UNKNOWN]
    if r.get("price_standard") is not None and r.get("lowest_commitment_months"):
        lines += [f'on a {int(r["lowest_commitment_months"])}‑month plan', f'{b.usd(r["price_standard"])}/mo on the shortest plan']
    lines += [b.care_note(r), f'Checked {b.nice_date(str(r["last_seen"])[:10])}']
    return (f'<span class="pv-pr">{b.usd(r["price_monthly"])}<small>/mo</small>{ref}</span>'
            + "".join(f'<span class="pv-it">{escape(x)}</span>' for x in lines))


def _row(b, r, N, tag=None):
    t = _tier(b, r)
    letter = (f'<span class="pv-it">{b.nice_date(str(r["last_fda_letter_date"])[:10])}</span>'
              if t == 0 and r.get("last_fda_letter_date") else "")
    act = f'<a class="pt-ours" href="/sellers/{r["seller_slug"]}/">Our review</a>' if r["seller_slug"] in b.PROFILES else ""
    pick = f'<span class="pt-yours pt-t-{tag.lower()}">{tag}</span>' if tag else ""
    ref = N(f"plan-{r['seller_slug']}-{r['plan_slug']}")
    return (f'<div class="pt-row{" pt-pick" if tag else ""}" role="row">'
            f'<div class="pt-c pt-prod" role="cell">{pick}<a class="pt-pn" href="/peptides/tirzepatide/">{escape(b.clean(r["plan_name"]))}</a></div>'
            f'<div class="pt-c pt-seller" role="cell">{_seller(b, r)}</div>'
            f'<div class="pt-c pt-type" role="cell" data-l="FDA status">{_badge("Pharmacy-made")}<span class="pv-it">Pharmacy-made</span></div>'
            f'<div class="pt-c pt-form" role="cell" data-l="How you take it"><span class="pt-fv">{_form(r)}</span></div>'
            f'<div class="pt-c pt-score" role="cell" data-l="Is the seller legit?">{_badge(TIERS[t])}<span class="pv-it">{TIERS[t]}</span>{letter}</div>'
            f'<div class="pt-c pt-price" role="cell" data-l="Price">{_price(b, r, ref)}</div>'
            f'<div class="pt-c pt-act" role="cell">{act}</div></div>')


def top3(b, rows):
    """{(seller, plan): tag} for the three picks (TOP3_RULE)."""
    ok = [r for r in rows if r["seller_slug"] in b.PROFILES and _tier(b, r) >= 2]
    paid = [r for r in ok if r["seller_slug"] in b.PAID_SLUGS]
    if len({r["seller_slug"] for r in paid}) >= 3:
        ok = paid
    price = lambda r: float(r["price_monthly"])
    picks, used = {}, set()

    def take(cands, tag):
        cands = [r for r in cands if r["seller_slug"] not in used]
        if cands:
            picks[_key(cands[0])] = tag
            used.add(cands[0]["seller_slug"])
    take(sorted(ok, key=lambda r: (price(r), r["seller_slug"])), "Cheapest")
    take(sorted(ok, key=lambda r: (-_tier(b, r), price(r), r["seller_slug"])), "Recommended")
    known = [r for r in ok if r.get("membership_fee_monthly") is not None and r["seller_slug"] not in used]
    take(sorted(known or ok, key=lambda r: (-price(r), r["seller_slug"])), "Premium")
    return picks


def tirz_clinic_table(b, rows, N):
    """rows: the guide's compounded tirzepatide plans. A plan without a monthly price is left out (nothing to compare)."""
    rows = [r for r in rows if r.get("price_monthly") is not None]
    picks = top3(b, rows)
    order = {"Cheapest": 0, "Recommended": 1, "Premium": 2}
    top = sorted((r for r in rows if _key(r) in picks), key=lambda r: order[picks[_key(r)]])
    rest = sorted((r for r in rows if _key(r) not in picks),
                  key=lambda r: (r["seller_slug"] not in b.PAID_SLUGS, float(r["price_monthly"]),
                                 b.seller_base(r["seller_name"]).lower(), r["plan_slug"]))
    head = ('<div class="pt-row pt-head" role="row">' + "".join(
        f'<div class="pt-c" role="columnheader">{h}</div>' for h in
        ("Product", "Seller", "FDA status", "How you take it", "Is the seller legit?", "Price", "")) + "</div>")
    body = ""
    if top:
        body += (f'<div class="pt-band pt-band-top" role="row"><div role="cell"><strong>Our top {len(top)} picks for compounded '
                 'tirzepatide</strong> <small>(cheapest, best checks and premium, chosen from our data)</small></div></div>'
                 + "".join(_row(b, r, N, picks[_key(r)]) for r in top))
    if rest:
        body += ('<div class="pt-band" role="row"><div role="cell"><strong>All other clinics we track</strong></div></div>'
                 '<div class="pt-gbody">' + "".join(_row(b, r, N) for r in rest) + "</div>")
    return ('<div class="pv-gtable" data-order="paid-first"><div class="pt-table" role="table" '
            'aria-label="Compounded tirzepatide plans at online clinics">' + head + body + "</div></div><!--/pv-gtable-->"
            # the note is running text: a child of the guide's text column, at most its width (D-20), not the table's
            '<p class="pv-tnote">Prices checked by us. A guide carries no paid links: each clinic links to our review of it.</p>')
