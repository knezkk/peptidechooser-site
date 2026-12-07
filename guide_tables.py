"""Clinic price tables for guides, from the database (queue block X8, owner 7 Dec 2026).

tirz_clinic_table is the clinic table of /learn/compounded-tirzepatide-price/ (w3 writes the guide's words; its tirz_table()
calls this). The site's clinic table part (tbl tbl-cards tbl-clinics, design/bundle.css); no new part or text size (D-17).

Columns, from the fields data task 69 found (peptide-data report of 7 Dec 2026): the plan's picture (the part's rule), clinic with its plan under it, per month
(with the intro or sale price and the price after it, a 4-week bill, the commitment, the shortest-plan price and the day
the price was checked under it, S-4), care fee (membership) and FDA letter: four columns, so the table fits the guide's
766 px column without scrolling inside its frame. A commitment the page does not state is not said. Price per dose step has no field yet (data task 70); its column (rule
B-6a, DRAFT) is added in its own block, with the line "The dose is set by your prescriber." next to the table.

Paid sellers first (D-14), then each group cheapest first. No paid link and no Visit button in a guide (site-map rules 4.5):
a clinic name links only to its page on our site.
"""


def _letter(b, r):
    n = r.get("fda_letter_count") or 0
    if n and r.get("last_fda_letter_date"):
        return (f'<a class="chip chip-warn chip-link" href="{b.letter_href(r["seller_slug"])}">'
                f'FDA letter {b.nice_date(str(r["last_fda_letter_date"])[:10])}</a>')
    return '<span class="no-letter">none</span>'


def _price_lines(b, r):
    """The lines under the monthly price: the price kinds of the site (intro or sale with the price after it, a 4-week bill,
    a commitment, a list price; the care fee has its own column), and behind a "from" price the plan length it needs and the
    shortest-plan price (block 54)."""
    out = [x for x in b.price_kind_notes(r) if x != b.MEMBERSHIP_UNKNOWN]
    if r.get("price_standard") is not None and r.get("lowest_commitment_months"):
        out.append(f'on a {int(r["lowest_commitment_months"])}\u2011month plan')
        out.append(f'{b.usd(r["price_standard"])}/mo on the shortest plan')
    return "".join(f'<span class="sub">{b._short_lines(x)}</span>' for x in out)


def tirz_clinic_table(b, rows, N):
    """rows: the guide's compounded tirzepatide plans. A plan without a monthly price is left out (it has nothing to compare)."""
    rows = sorted((r for r in rows if r.get("price_monthly") is not None),
                  key=lambda r: (r["seller_slug"] not in b.PAID_SLUGS, float(r["price_monthly"]),
                                 b.seller_base(r["seller_name"]).lower(), r["plan_slug"]))
    trs, named = [], set()
    for r in rows:
        ref = N(f"plan-{r['seller_slug']}-{r['plan_slug']}")
        trs.append(
            f'<tr><td><span class="cell-pic">{b.parts.plan_picture(r)}<span>{b.clinic_link(r["seller_slug"], b.seller_base(r["seller_name"]))}'
            f'<span class="sub">{b.explain_brand(b.clean(r["plan_name"]), named)}</span></span></span></td>'
            f'<td data-l="Per month"><span class="num">{b.usd(r["price_monthly"])}</span>{ref}{_price_lines(b, r)}'
            f'<span class="sub">checked {b.nice_date(str(r["last_seen"])[:10])}</span></td>'
            f'<td data-l="Care fee">{b.care_note(r)}</td>'
            f'<td data-l="FDA letter">{_letter(b, r)}</td></tr>')
    return ('<div class="tbl-wrap"><table class="tbl tbl-cards tbl-clinics" data-order="paid-first"><thead><tr>'
            '<th scope="col">Clinic and plan</th><th scope="col">Per month</th><th scope="col">Care fee</th>'
            '<th scope="col">FDA letter</th>'
            f'</tr></thead><tbody>{"".join(trs)}</tbody></table></div>')
