"""Goal pages (1 Dec 2026): everything below the table goes, except a long FAQ and "Other goals".
The FAQ is built only from what the page already said and sourced (option cards, FDA table,
old FAQ, sources) plus our own table data (seller counts and checks). Nothing new is claimed.
Usage: python3 faq_goals.py <site folder>
"""
import os, re, sys, json, html as H

root = sys.argv[1]
DATA = json.load(open(os.path.join(root, "assets", "pv-table.json")))
GOALS = ["hair", "skin", "weight-loss", "muscle", "recovery", "libido", "longevity", "growth-hormone", "sleep", "energy", "testosterone"]
# the keyword of each page (its H1 without "Best" and the year) and the goal as a short noun
KW = {"hair": "peptides for hair growth", "skin": "peptides for skin", "weight-loss": "peptides for weight loss", "muscle": "peptides for muscle growth",
      "recovery": "peptides for healing and recovery", "libido": "peptides for sex", "longevity": "longevity peptides", "growth-hormone": "HGH peptides",
      "sleep": "peptides for sleep", "energy": "peptides for energy", "testosterone": "peptides for testosterone"}
FOR = {"hair": "hair growth", "skin": "skin", "weight-loss": "weight loss", "muscle": "muscle growth", "recovery": "healing", "libido": "sex drive",
       "longevity": "longevity", "growth-hormone": "growth hormone", "sleep": "sleep", "energy": "energy", "testosterone": "testosterone"}

def block(s, start):
    tag = re.match(r"<([a-z0-9]+)", s[start:]).group(1)
    depth = 0
    for m in re.finditer(r"<(/?)%s\b[^>]*>" % tag, s[start:]):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return start, start + m.end()
    raise SystemExit("unbalanced " + tag)

def sec(s, ident):
    i = s.find('id="%s"' % ident)
    if i < 0: return None
    st = s.rfind("<section", 0, i)
    return block(s, st)

def txt(h):
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", h))).strip()

def one(pat, h, flags=re.S):
    m = re.search(pat, h, flags)
    return m.group(1).strip() if m else ""

def cap(x): return x[:1].upper() + x[1:]

def cards(s):
    a, b = block(s, s.find('<section class="goal-sec goal-opts">'))
    part = s[a:b]
    out = []
    for m in re.finditer(r'<details class="opt-more">', part):
        ds, de = block(part, m.start())
        d = part[ds:de]
        li_end = part.find("</li>", de)
        act = part[de:li_end]
        how = one(r'<p class="opt-how">(.*?)</p>', d)
        how = re.sub(r'\s*<a class="chip chip-warn chip-link" href="([^"]+)">(.*?)</a>', r' (<a href="\1">\2</a>)', how)
        out.append({
            "name": txt(one(r'<span class="name">(.*?)</span>', d)),
            "sub": txt(one(r'<span class="opt-sub">(.*?)</span>', d)),
            "chip": txt(one(r'<span class="opt-two"><span class="chip[^"]*">(.*?)</span>', d)),
            "rx": txt(one(r'<span class="opt-rx">(.*?)</span>', d)),
            "plain": one(r'<p class="opt-plain">(.*?)</p>', d),
            "does": one(r'<p class="opt-does">(.*?)</p>', d),
            "status": one(r'<p class="opt-status">(.*?)</p>', d),
            "how": how,
            "ev": txt(one(r'Evidence in people:\s*<span class="chip[^"]*">(.*?)</span>', d)),
            "act": re.split(r" (?:Our checks|Legal option|FDA status and sources|Any pharmacy)", txt(re.sub(r'<span class="vh">.*?</span>', "", act)))[0],
        })
    return out

def legal(s):
    a, b = sec(s, "legal")
    part = s[a:b]
    lead = one(r'</summary>\s*<p[^>]*>(.*?)</p>', part) or ""
    ts, te = block(part, part.find("<table"))
    table = part[ts:te]
    rows = []
    for r in re.finditer(r"<tr>(.*?)</tr>", table[table.find("<tbody"):], re.S):
        tds = re.findall(r"<td>(.*?)</td>", r.group(1), re.S)
        if len(tds) == 3: rows.append((txt(tds[0]), txt(tds[1]), tds[2]))
    note = one(r'</table>\s*(?:</div>)?\s*<p[^>]*>(.*?)</p>', part[te - 10 + 10:] if False else part[part.find("</table>"):])
    return lead, table, rows, note

def old_faq(s):
    a, b = sec(s, "faq")
    return dict((txt(q), ans) for q, ans in re.findall(r'<details class="faq-item"><summary><h3>(.*?)</h3></summary>(.*?)</details>', s[a:b], re.S))

def sellers(g):
    subs = next(x["s"] for x in DATA["goals"] if x["g"] == g)
    cl, sh = {}, set()
    for sb in subs:
        for r in DATA["subs"].get(sb, {}).get("r", []):
            if r["k"] == "clinic": cl[r["sl"]] = r
            else: sh.add(r["sl"])
    ver = sum(1 for r in cl.values() if r["sc"] and r["sc"][0] >= r["sc"][1] and not r["fl"])
    let = sum(1 for r in cl.values() if r["fl"])
    return len(cl), ver, let, len(sh)

def li(items): return "<ul>" + "".join("<li>%s</li>" % x for x in items) + "</ul>"

def plural(n, w): return "%d %s%s" % (n, w, "" if n == 1 else "s")

# a second phrase people search for each goal (Manufactura keyword data, 1 Dec 2026, US volume per month)
K2 = {"hair": "peptides for hair loss", "skin": "peptides for skin care", "weight-loss": "weight loss peptides", "muscle": "peptides for building muscle",
      "recovery": "healing peptides", "libido": "peptides for sex drive", "longevity": "peptides for longevity", "growth-hormone": "growth hormone peptides",
      "sleep": "sleep peptides", "energy": "energy peptides", "testosterone": "testosterone peptides"}
# how people name a product in search ("copper peptides for hair" 10,333 a month)
ALIAS = {"GHK-Cu": "copper peptides (GHK-Cu)"}
FORMS = [("Pills or capsules", r"\b(pill|pills|tablet|capsule)\b"), ("Shots (injections)", r"\b(shot|shots|injection|injectable|vials?|injected)\b"),
         ("On the skin or scalp", r"\b(serum|cream|spray|foam|liquid|topical|gel)\b"), ("Dissolves in the mouth", r"\b(mouth|troche|sublingual|dissolv)"),
         ("Nasal spray", r"\bnasal\b")]
# "your sleep", "your hair": what the quiz asks about, and the quiz name on the button
ABOUT = {"hair": "hair", "skin": "skin", "weight-loss": "weight", "muscle": "training", "recovery": "injury or joints", "libido": "sex drive", "longevity": "health and age",
         "growth-hormone": "goals", "sleep": "sleep", "energy": "energy", "testosterone": "testosterone"}
QZ = {"hair": "hair", "skin": "skin", "weight-loss": "weight loss", "muscle": "muscle", "recovery": "recovery", "libido": "sex drive", "longevity": "longevity",
      "growth-hormone": "growth hormone", "sleep": "sleep", "energy": "energy", "testosterone": "testosterone"}
GROUPS = [("basics", "The basics"), ("rules", "Rules, prices and where to buy"), ("options", "Each option, one by one"), ("method", "How we choose")]

def money(h):
    v = [(float(x.replace(",", "")), x) for x in re.findall(r"\$([\d,]+(?:\.\d+)?)/mo", txt(h))]
    return min(v) if v else None

def build(s, g):
    C = cards(s)
    lead, table, rows, note = legal(s)
    old = old_faq(s)
    intro = one(r'<p class="intro">(.*?)</p>', s)
    checked = one(r"Checked ([A-Z][a-z]{2} \d{1,2}, \d{4})", s)
    k, k2, f = KW[g], K2[g], FOR[g]
    Q = []
    nm = lambda c: H.escape(c["name"])
    # basics
    Q.append(("basics", "What are the best %s?" % k,
              "<p>%s</p>" % intro + li("<b>%s</b>: %s <span class=\"fq-tag\">%s</span>" % (nm(c), c["plain"], H.escape(cap(c["chip"]) + (" · " + c["rx"] if c["rx"] else ""))) for c in C) +
              "<p>The table at the top of this page ranks every product we price-checked for %s, at every seller, with our three picks first.</p>" % f))
    ev = [c for c in C if c["ev"] or c["does"]]
    strong = [c["name"] for c in C if c["ev"].lower().startswith("strong")]
    lead_w = ("<p><b>%s %s strong evidence from trials in people.</b> The rest have less, or none. Option by option:</p>" % (" and ".join(strong) if len(strong) < 3 else ", ".join(strong[:-1]) + " and " + strong[-1], "has" if len(strong) == 1 else "have")) \
        if strong and all(c["ev"] for c in C if "pharmacy-made" not in c["chip"].lower()) else "<p>It depends on the product. Option by option:</p>"
    Q.append(("basics", "Do %s work?" % k2, lead_w + li("<b>%s</b>: %s%s" % (nm(c), (H.escape(c["ev"]) + ". ") if c["ev"] else "", c["does"]) for c in ev)))
    appr = [n for n, st, m in rows if st.lower() == "fda approved"]
    Q.append(("basics", "Are %s safe?" % k2,
              ("<p><b>Only FDA-approved products have been reviewed by the FDA for a stated use%s.</b> Not approved means no approved product exists, and nobody has checked what is in the vial.</p>" % ((": here, " + ", ".join(appr)) if appr else "; none of the options on this page is")) +
              li("<b>%s</b>: %s" % (nm(c), c["status"]) for c in C) +
              "<p>Talk to a doctor before you start, stop or combine any of them. This page is general information, not medical advice. <a href=\"/disclosure/\">Medical disclosure</a></p>"))
    fm = []
    for lab, rx_ in FORMS:
        hit_ = [c["name"] for c in C if re.search(rx_, (c["sub"] + " " + c["plain"] + " " + c["does"]).lower())]
        if hit_: fm.append("<b>%s</b>: %s" % (lab, H.escape(", ".join(hit_))))
    if any(x.startswith("<b>Pills") or x.startswith("<b>Shots") for x in fm) and len(fm) >= 2:
        Q.append(("basics", "Do %s come as pills or injections?" % k, "<p>The options on this page by how you take them:</p>" + li(fm) +
                  "<p>Use the filter \"How you take it\" in the table to see only one kind.</p>"))
    # rules, prices, buying
    Q.append(("rules", "Are %s FDA approved?" % k,
              ("<p><b>%s %s an FDA-approved product.</b> The table shows what each approval covers.</p>" % (H.escape(", ".join(appr[:-1]) + " and " + appr[-1] if len(appr) > 1 else appr[0]), "has" if len(appr) == 1 else "have") if appr else "<p><b>No substance on this page has an FDA-approved product.</b></p>") +
              ("<p>%s</p>" % lead if lead else "") + '<div class="tbl-scroll">' + table + "</div>" + ("<p class=\"small\">%s</p>" % note if note else "")))
    na = [r for r in rows if r[1].lower() != "fda approved"]
    if na:
        Q.append(("rules", "Is it legal to buy %s online?" % k,
                  "<p><b>FDA-approved medicines are legal with a prescription, from an online clinic or your doctor.</b> For the rest, the status differs by product:</p>" +
                  li("<b>%s</b> — %s: %s" % (H.escape(n), H.escape(st.lower()), m) for n, st, m in na) +
                  "<p>Vials sold for research use are labelled not for people. We list those shops in the table only when you switch them on, and we never link to them.</p>"))
    mn = [(money(c["how"]), c["name"]) for c in C if money(c["how"])]
    cheap = min(mn) if mn else None
    Q.append(("rules", "How much do %s cost?" % k,
              ("<p><b>Prices start at about $%s a month (%s).</b></p>" % (cheap[0][1], H.escape(cheap[1])) if cheap else "") +
              li("<b>%s</b>: %s%s" % (nm(c), c["how"], "" if "$" in c["how"] or "$" not in c["act"] else " " + H.escape(cap(c["act"].split(" at any")[0])) + ".") for c in C) +
              "<p>Prices checked %s. The table shows the monthly price at every seller.</p>" % (checked or "by us")))
    rx = old.get(next((q for q in old if "prescription" in q.lower()), ""), "")
    if rx:
        norx = [c["name"] for c in C if c["rx"].lower() in ("no prescription", "over the counter")]
        lead_rx = ("<p><b>Yes, for %s.</b> The rest need a prescription or are sold for research use only.</p>" % H.escape(", ".join(norx))) if norx else "<p><b>No. Every option on this page needs a prescription, or is sold for research use only.</b></p>"
        Q.append(("rules", "Can I get %s without a prescription?" % k, lead_rx + rx))
    ncl, ver, let, nsh = sellers(g)
    wb = ("<p><b>From online clinics that prescribe and ship.</b> We compare %s for %s. %s all four of our checks (Verified)%s.</p>"
          % (plural(ncl, "online clinic"), f, ("%d of them %s" % (ver, "passes" if ver == 1 else "pass")) if ver else "None of them passes", ("; %s had an FDA warning letter, shown next to %s price" % (plural(let, "clinic"), "its" if let == 1 else "their")) if let else "")) if ncl else \
         "<p><b>No online clinic in our checks sells a product for %s yet.</b></p>" % f
    wb += ("<p>Online clinics are checked on four facts: no FDA warning letter, a company found in a state registry, legal pages on their site, and prices we saw in the last 30 days. "
           "The checks are facts we hold about a seller, not a safety grade. <a href=\"/how-we-rate/\">How we rate sellers</a></p>")
    if nsh: wb += "<p>We also track %s that sell these products for lab research only. They are not for people and we don't link to them.</p>" % plural(nsh, "research-use shop")
    Q.append(("rules", "Where can I buy %s?" % k, wb))
    # one question per option
    for c in C:
        n = c["name"]
        for a_, b_ in ALIAS.items():
            if n == a_: n = b_
        w = n.split()[0]
        if not any(ch.isupper() for ch in w[1:]): n = n[0].lower() + n[1:]
        base = n.split(" (")[0]
        if n.lower().startswith("peptides"): q = "What about %s?" % n
        elif base.endswith("s") or " and " in base: q = ("What are %s for %s?" if n.startswith("copper") else "What about %s for %s?") % (n, f)
        elif f.lower() in n.lower(): q = "What is %s?" % n
        else: q = "What is %s for %s?" % (n, f)
        Q.append(("options", q, "<p>%s</p>" % c["plain"] + li(["<b>What it does</b>: " + c["does"], "<b>FDA status</b>: " + c["status"], "<b>How to get it</b>: " + c["how"]])))
    Q.append(("method", "How do you pick the top 3 for %s?" % f,
              "<p><b>The first three rows of the table are our picks: the cheapest, the best fit for most people, and a premium option.</b> "
              "If you take the quiz on the home page, the picks follow your answers instead. Below them is every product we price-checked, at every seller.</p>"
              "<p>Links marked as paid earn us a commission. Commissions do not affect our ratings, rankings or which products we include, and sellers without a paid link are listed on the same terms. <a href=\"/disclosure/\">How we make money</a></p>"))
    return Q

CHEV = '<span class="fq-ic" aria-hidden="true"><svg width="14" height="14" viewBox="0 0 14 14"><path d="M3 5l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span>'

def faq_html(g, Q, srcs, checked):
    groups, nav = [], []
    i = 0
    for gid, glab in GROUPS:
        qs = [(q, a) for gg, q, a in Q if gg == gid]
        if not qs: continue
        items = ""
        for q, a in qs:
            items += ('<details class="faq-item"%s><summary><h3>%s</h3>%s</summary><div class="fq-a">%s</div></details>'
                      % (" open" if i == 0 else "", H.escape(q), CHEV, a))
            i += 1
        groups.append('<div class="fq-group" id="fq-%s"><p class="fq-glab">%s <span>%d</span></p>%s</div>' % (gid, glab, len(qs), items))
        nav.append('<li><a href="#fq-%s">%s<span>%d</span></a></li>' % (gid, glab, len(qs)))
    src = ('<details class="fq-src" id="pv-src-acc"><summary>Sources (%d)%s</summary>%s</details>' % (srcs.count("<li"), CHEV, srcs)) if srcs else ""
    return ('<section class="section goal-sec pv-faq2" id="faq"><div class="wrap"><div class="fq-grid">'
            '<aside class="fq-side"><p class="fq-eyebrow">FAQ</p><h2 id="faq-h">Frequently asked questions about %s</h2>'
            '<p class="fq-meta"><a href="/about/">Peptide Chooser editorial team</a> · Checked %s · Every answer links to its source.</p>'
            '<ul class="fq-nav">%s</ul>'
            '<button type="button" class="fq-all" aria-pressed="false">Open all answers</button>'
            '<div class="fq-help"><p class="fq-hq">What peptides should you take for %s?</p><p>Answer 8 short questions about your %s. We show the products that fit you, with real prices.</p><a class="btn btn-ink btn-sm" href="/#quiz">Start the %s quiz</a></div>'
            '</aside><div class="fq-main seller-sec faq" aria-labelledby="faq-h">%s%s<div class="fq-help fq-help-m"><p class="fq-hq">What peptides should you take for %s?</p><p>Answer 8 short questions about your %s. We show the products that fit you, with real prices.</p><a class="btn btn-ink btn-sm" href="/#quiz">Start the %s quiz</a></div></div></div></div></section>'
            '<script>(function(){var r=document.getElementById("faq");if(!r)return;var d=document.getElementById("pv-src-acc");'
            'function o(){if(d&&/^#src-/.test(location.hash)){d.open=true;var t=document.getElementById(location.hash.slice(1));if(t)t.scrollIntoView({block:"center"});}}'
            'document.addEventListener("click",function(e){var a=e.target.closest&&e.target.closest(\'a[href^="#src-"]\');if(a&&d){d.open=true;}},true);window.addEventListener("hashchange",o);o();'
            'var b=r.querySelector(".fq-all"),it=[].slice.call(r.querySelectorAll("details.faq-item"));'
            'function sync(){var all=it.every(function(x){return x.open;});b.setAttribute("aria-pressed",all?"true":"false");b.textContent=all?"Close all answers":"Open all answers";}'
            'b.addEventListener("click",function(){var all=it.every(function(x){return x.open;});it.forEach(function(x){x.open=!all;});sync();});'
            'it.forEach(function(x){x.addEventListener("toggle",sync);});sync();})();</script>'
            % (KW[g], checked, "".join(nav), FOR[g], ABOUT[g], QZ[g], "".join(groups), src, FOR[g], ABOUT[g], QZ[g]))

def ld(Q):
    return json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": txt(a)}} for _, q, a in Q]})

done = 0
for g in GOALS:
    p = os.path.join(root, g, "index.html")
    s = open(p, encoding="utf-8").read()
    if "pv-faq2" in s: continue
    s = s.replace("Tadalafil (Adcirca, Alyq, Cialis, Finasteride)", "Tadalafil (Adcirca, Alyq, Cialis)")
    Q = build(s, g)
    checked = one(r"Checked ([A-Z][a-z]{2} \d{1,2}, \d{4})", s)
    a, b = sec(s, "sources"); srcs = one(r"(<ol class=\"small sources.*?</ol>)", s[a:b])
    a, b = sec(s, "next"); og = s[a:b]; o0 = og.find('<div id="other-goals">'); os_, oe = block(og, o0)
    other = '<section class="section goal-sec pv-other" id="other-goals-sec"><div class="wrap">' + og[os_:oe] + "</div></section>"
    new = faq_html(g, Q, srcs, checked) + other
    # cut everything from the old intro to the end of the sources, put the FAQ and other goals there
    st = sec(s, "about-goal")[0]; en = sec(s, "sources")[1]
    s = s[:st] + new + s[en:]
    # every quiz link on a goal page opens the quiz for this goal
    s = s.replace('href="/#quiz"', 'href="/?goal=%s#quiz"' % g)
    # the hidden price windows were opened from the removed cards
    for m in list(re.finditer(r"<dialog\b[^>]*id=\"([^\"]+)\"", s))[::-1]:
        i = m.group(1)
        if ('href="#%s"' % i) not in s and ('data-dlg="%s"' % i) not in s:
            ds, de = block(s, m.start()); s = s[:ds] + s[de:]
    s = re.sub(r'<script type="application/ld\+json">\{"@context": "https://schema.org", "@type": "FAQPage".*?</script>',
               lambda m: '<script type="application/ld+json">' + ld(Q) + "</script>", s, count=1, flags=re.S)
    open(p, "w", encoding="utf-8").write(s)
    done += 1
print("faq pages:", done)
