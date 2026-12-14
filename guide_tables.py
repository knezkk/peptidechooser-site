"""Clinic price tables for guides, from the database (queue blocks X8 and X8d, owner 7 Dec 2026).

tirz_clinic_table is the clinic table of /learn/compounded-tirzepatide-price/ (w3 writes the guide's words; its tirz_table()
calls this). It is the live "Where to buy" part of Home and /weight-loss/ (design/pages/localhost-parts.md, Where to buy
table), unchanged (rule D-21, ODOBRENO PRAVILA - Karlo - 7. 12. 2026 - D-21): the same markup and classes as
tools/preview_layer/js-src/new_table.js rowHtml() draws, the same columns, icon-only badges with the same hover tip (and tap
on phones; the part's tip script comes with the table, TIP_SCRIPT, because a guide loads no preview.js), the price as the
part shows it (the monthly price and the plan's terms line under it, data_snapshots.plan_terms), the same band words.

The only differences the owner allowed for a guide (X8d point 5): "Our review", the part's white button to our seller page,
in place of the green Visit button (a guide carries no paid link, site-map rules 4.5), and no filters, search or sorting.
One more owner-named difference (queue block X8e, ODOBRENO PRAVILA - Karlo - 8. 12. 2026 - B-6a): the "Price by dose" column,
from site.plan_dose_prices (spec 0042, the newest reading per plan): "Same at every dose", the page's dose steps with their
prices ("2.5 mg $299 · 5 mg $399"), "Not stated", or "Not checked yet" while a plan has no reading. The line "The dose is
set by your prescriber." stands under the table (B-6a); no advice on a dose and no schedule (B-6). The extra column needs
w1's grid rule for .pv-dose (to-w1.md). clinic_table() takes the substance, so other guides (sermorelin, w3 X14) use it.

Top 3 picks, from data only (TOP3_RULE); the other rows follow under the part's band "Same products from other clinics"
and its product group row, paid sellers first (D-14), then cheapest first.
"""
from html import escape

TOP3_RULE = ("Candidates: plans with a monthly price whose seller has a page, no FDA warning letter and its terms, privacy "
             "and refund pages (No red flags or Verified); only sellers with a paid link when 3 such sellers exist (D-14); "
             "one plan per seller. Cheapest = lowest monthly price. Recommended = Verified before No red flags, then "
             "lowest price. Premium = highest monthly price with a known care fee (else highest price).")

# the part's badge map and tips (js-src/new_table.js BMAP, GI, TIPS, verdict())
PHARMACY_TIP = ("Pharmacy-made\nMade by a licensed pharmacy on prescription (compounded). Not FDA approved: the FDA does not "
                "check these for safety, effect or quality before sale.")
TIERS = [("FDA warning letter", "fda-letters", "b-r", "The FDA sent this seller a warning letter."),
         ("Caution", "warning", "b-a", "We found a problem."),
         ("No red flags", "shield", "b-b", "No red flags found."),
         ("Verified", "shield-check", "b-g", "All our checks passed.")]
FORMS = [("Dissolves in the mouth", ("odt", "drops", "sublingual", "troche", "lozenge")),
         ("Pill", ("tablet", "capsule", "oral", "pill")), ("Injection", ("inject", "vial", "pen", "syringe"))]

# the part's tip, verbatim from js-src/new_table.js tipsInit(): hover, focus, and tap on phones; once per page
TIP_SCRIPT = """<script>(function(){if(window.pvTips)return;window.pvTips=1;
var box=null,cur=null,at=0,lastTouch=0,byMouse=false;
document.addEventListener("touchstart",function(){lastTouch=Date.now();},{passive:true,capture:true});
function show(el){if(!box){box=document.createElement("div");box.className="pv-tipbox";box.setAttribute("role","tooltip");box.id="pv-tipbox";document.body.appendChild(box);}
cur=el;byMouse=false;at=Date.now();box.textContent=el.getAttribute("data-tip");box.hidden=false;el.setAttribute("aria-describedby","pv-tipbox");
var r=el.getBoundingClientRect();box.style.maxWidth=Math.min(280,innerWidth-24)+"px";
var w=box.offsetWidth,h=box.offsetHeight,left=Math.max(12,Math.min(innerWidth-w-12,r.left+r.width/2-w/2)),top=r.top-h-10;
var below=top<8;box.classList.toggle("below",below);if(below)top=Math.min(r.bottom+10,innerHeight-h-8);
box.style.left=left+"px";box.style.top=top+"px";box.style.setProperty("--ax",Math.round(r.left+r.width/2-left)+"px");}
function hide(){if(box)box.hidden=true;if(cur)cur.removeAttribute("aria-describedby");cur=null;}
document.addEventListener("mouseover",function(e){if(Date.now()-lastTouch<1500)return;var el=e.target.closest&&e.target.closest("[data-tip]");if(el){if(el!==cur){show(el);byMouse=true;}}else if(cur&&byMouse)hide();});
document.addEventListener("focusin",function(e){var el=e.target.closest&&e.target.closest("[data-tip]");if(el)show(el);});
document.addEventListener("focusout",function(e){if(e.target.closest&&e.target.closest("[data-tip]"))hide();});
document.addEventListener("click",function(e){var el=e.target.closest&&e.target.closest("[data-tip]");if(el&&el.hasAttribute("data-tiplink")){hide();return;}if(el){if(el.closest("a"))e.preventDefault();if(cur===el&&box&&!box.hidden&&Date.now()-at>450)hide();else show(el);}else if(cur&&!(e.target.closest&&e.target.closest(".pv-tipbox")))hide();});
document.addEventListener("keydown",function(e){if(e.key==="Escape")hide();});
window.addEventListener("scroll",function(){if(!cur)return;var r=cur.getBoundingClientRect();if(r.bottom<0||r.top>innerHeight||!document.contains(cur))hide();else{var k=cur,m=byMouse;show(k);byMouse=m;}},{passive:true});
})();</script>"""


def _key(r):
    return (r["seller_slug"], r["plan_slug"])


def _badge(label, icon, cls, tip):
    return (f'<span class="pbadge pbadge-i {cls} pv-tip" tabindex="0" role="img" aria-label="{escape(label)}" data-tip="{escape(tip)}">'
            f'<img class="gi gi-p" src="/assets/gen/icon-{icon}.webp?v=g6" alt="" width="26" height="26"></span>')


def _tier(b, r):
    """The part's verdict (new_table.js tierOf) for a clinic: 0 letter, 1 caution, 2 no red flags, 3 verified."""
    p = b.PROFILES.get(r["seller_slug"]) or {}
    if (r.get("fda_letter_count") or 0) > 0 or not p.get("score_no_fda_letter"):
        return 0
    if not p.get("score_legal_pages"):
        return 1
    return 3 if p.get("score_registered_company") else 2


def _verdict(b, r):
    """The legit badge with the part's tip (new_table.js verdict(), the clinic lines)."""
    p, t = b.PROFILES.get(r["seller_slug"]) or {}, _tier(b, r)
    label, icon, cls, head = TIERS[t]
    lines = ["✓ No FDA warning letter" if t else "✗ FDA warning letter on file",
             "✓ Terms, privacy and refund pages" if p.get("score_legal_pages") else "✗ Terms, privacy or refund page missing",
             "✓ Registered company found" if p.get("score_registered_company") else "? Company registration not confirmed yet"]
    return _badge(label, icon, cls, "\n".join([label, head] + lines))


def _form(r):
    d = " ".join(str(r.get(k) or "") for k in ("dosage_form", "route", "plan_name")).lower()
    for label, words in FORMS:
        if any(w in d for w in words):
            return label
    return "Ask the clinic"


def _money(v):
    """The part's price: whole dollars from $100, cents below (new_table.js money())."""
    v = float(v)
    s = f"{round(v):,}" if v >= 100 else (f"{v:.2f}".rstrip("0").rstrip(".") if v != int(v) else f"{int(v)}")
    return f"${s}<small>/mo</small>"


def _terms(r):
    """The line under the price, as the part's data has it (data_snapshots.plan_terms)."""
    out, fee = [], r.get("membership_fee_monthly")
    if fee is not None and float(fee) > 0:
        out.append(f"incl. ${round(float(fee)):,}/mo membership")
    if r.get("consult_fee") is not None and float(r["consult_fee"]) > 0:
        out.append(f"${round(float(r['consult_fee'])):,} consult")
    if (r.get("commitment_months") or 0) > 1:
        out.append(f"{int(r['commitment_months'])}-month commitment")
    return ", ".join(out)


def _price(r):
    """The part's monthly price: the standard price with the membership, not a longer plan's "from" rate (data_snapshots)."""
    return r["price_standard"] if r.get("price_standard") is not None else r["price_monthly"]


DOSE_LINE = "The dose is set by your prescriber."


def _mg(v):
    v = float(v)
    return f"{v:g}"


def _dose(b, r):
    """The "Price by dose" cell from the plan's newest dose reading (data/site.json plan_doses)."""
    rd = [x for x in b.DATA.get("plan_doses") or [] if (x["seller_slug"], x["plan_slug"]) == _key(r)]
    if not rd:
        return '<span class="pv-muted">Not checked yet</span>'
    kind = rd[0]["dose_pricing"]
    if kind == "same_every_dose":
        return '<span class="pt-fv">Same at every dose</span>'
    if kind == "per_dose":
        steps = []
        for x in rd:
            if x.get("dose_mg_from") is None or x.get("price_monthly") is None:
                continue
            mg = (_mg(x["dose_mg_from"]) if float(x["dose_mg_from"]) == float(x["dose_mg_to"])
                  else f'{_mg(x["dose_mg_from"])} to {_mg(x["dose_mg_to"])}')
            steps.append(f'{mg}\u00a0mg {_money(x["price_monthly"]).split("<small>")[0]}')
        if steps:
            return '<span class="pt-fv">' + " \u00b7 ".join(steps) + "</span>"
    return '<span class="pt-fv">Not stated</span>'


def _seller(b, r):
    slug, name = r["seller_slug"], b.seller_base(r["seller_name"])
    lg = ((b.CLINIC_PROFILES.get(slug) or {}).get("logo_path") or (b.TOOL_LOGOS.get(slug) or {}).get("logo_path")
          if slug in b.PAID_SLUGS else None)
    mono = "".join(w[0] for w in "".join(c for c in name if c.isalnum() or c == " ").split())[:2].upper()
    tile = (f'<img class="pv-lg" src="/{escape(lg.lstrip("/"))}" alt="" width="32" height="32" loading="lazy">' if lg
            else f'<span class="pv-lg pv-mono">{escape(mono)}</span>')
    return tile + f'<a class="pv-sn" href="/sellers/{slug}/">{escape(name)}</a>'


def _row(b, r, sub, tag=None):
    terms = _terms(r)
    return (f'<div class="pt-row{" pt-pick" if tag else ""}" role="row" data-it="{escape(b.clean(r["plan_name"]))}">'
            f'<div class="pt-c pt-prod" role="cell">' + (f'<span class="pt-yours pt-t-{tag.lower()}">{tag}</span>' if tag else "")
            + f'<a class="pt-pn" href="/peptides/{sub[0]}/">{escape(sub[1])}</a></div>'
            f'<div class="pt-c pt-seller" role="cell">{_seller(b, r)}</div>'
            f'<div class="pt-c pt-type" role="cell" data-l="FDA status">{_badge("Pharmacy-made", "pharmacy", "b-a", PHARMACY_TIP)}</div>'
            f'<div class="pt-c pt-form" role="cell" data-l="How you take it"><span class="pt-fv">{_form(r)}</span></div>'
            f'<div class="pt-c pt-score" role="cell" data-l="Is the seller legit?">{_verdict(b, r)}</div>'
            f'<div class="pt-c pt-dose" role="cell" data-l="Price by dose">{_dose(b, r)}</div>'
            f'<div class="pt-c pt-price" role="cell" data-l="Price"><span class="pv-pr">{_money(_price(r))}</span>'
            + (f'<span class="pv-it">{escape(terms)}</span>' if terms else "") + "</div>"
            f'<div class="pt-c pt-act" role="cell"><a class="pt-ours" href="/sellers/{r["seller_slug"]}/">Our review</a></div></div>')


def top3(b, rows):
    """{(seller, plan): tag} for the three picks (TOP3_RULE)."""
    ok = [r for r in rows if _tier(b, r) >= 2]
    paid = [r for r in ok if r["seller_slug"] in b.PAID_SLUGS]
    if len({r["seller_slug"] for r in paid}) >= 3:
        ok = paid
    price = lambda r: float(_price(r))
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


def clinic_table(b, rows, sub_slug, sub_name):
    """The "Where to buy" part for one substance's guide: rows are its compounded plans. Only clinics with a page on our
    site (the row's button goes there) and a monthly price; the part shows nothing else."""
    sub = (sub_slug, sub_name)
    rows = [r for r in rows if r.get("price_monthly") is not None and r["seller_slug"] in b.PROFILES]
    picks = top3(b, rows)
    order = {"Cheapest": 0, "Recommended": 1, "Premium": 2}
    top = sorted((r for r in rows if _key(r) in picks), key=lambda r: order[picks[_key(r)]])
    rest = sorted((r for r in rows if _key(r) not in picks),
                  key=lambda r: (r["seller_slug"] not in b.PAID_SLUGS, float(_price(r)),
                                 b.seller_base(r["seller_name"]).lower(), r["plan_slug"]))
    head = ('<div class="pt-row pt-head" role="row">' + "".join(
        f'<div class="pt-c" role="columnheader">{h}</div>' for h in
        ("Product", "Seller", "FDA status", "How you take it", "Is the seller legit?", "Price by dose", "Price", "")) + "</div>")
    body = ""
    if top:
        body += (f'<div class="pt-band pt-band-top" role="row"><div role="cell"><strong>Our top {len(top)} picks for compounded '
                 f'{escape(sub_name.lower())}</strong> <small>(cheapest, best fit and premium)</small></div></div>'
                 + "".join(_row(b, r, sub, picks[_key(r)]) for r in top))
    if rest:
        body += ('<div class="pt-band" role="row"><div role="cell"><strong>Same products from other clinics</strong></div></div>'
                 f'<div class="pt-group pt-pgroup" role="row"><div role="cell"><strong>{escape(sub_name)}</strong></div></div>'
                 '<div class="pt-gbody">' + "".join(_row(b, r, sub) for r in rest) + "</div>")
    return ('<div class="pv-gtable pv-dose" data-order="paid-first"><div class="pt-table" role="table" '
            f'aria-label="Compounded {escape(sub_name.lower())} plans at online clinics">' + head + body + "</div></div><!--/pv-gtable-->"
            + f'<p class="pv-tnote">{DOSE_LINE}</p>' + TIP_SCRIPT)


def tirz_clinic_table(b, rows, N=None):
    """The tirzepatide guide's table (w3's tirz_table() calls this)."""
    return clinic_table(b, rows, "tirzepatide", "Tirzepatide")


def serm_clinic_table(b, rows, N=None):
    """The sermorelin guide's table (/learn/sermorelin-cost/, w3 X14; w3's table call there uses this)."""
    return clinic_table(b, rows, "sermorelin", "Sermorelin")
