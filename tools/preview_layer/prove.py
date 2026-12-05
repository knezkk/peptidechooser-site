"""1:1 proof of a layered build against the owner's approved localhost copy (release R1, 4 Dec 2026).

python3 tools/preview_layer/prove.py <dist> <approved folder> <out.md> [<out.json>]

Same file list, and for every HTML page the same title, description, H1, canonical, robots, links and visible text.
Numbers and dates (prices, counts, check dates) are compared blind: a page whose only differences are numbers and dates
passes and its changed numbers are counted; any other difference is listed with the first differing lines. The
approved copy's PREVIEW banner is not part of the page.
"""
import difflib, glob, html as H, json, os, re, sys

DATE = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2}(?:, \d{4})?"
TOK = re.compile(f"({DATE}|\\d+(?:[.,]\\d+)*)")
BANNER = re.compile(r'<div (?:class="pv-banner" )?style="background:#0f1d2b;color:#ffe066;[^"]*">.*?</div>', re.S)


def files(root):
    out = set()
    for p in glob.glob(os.path.join(root, "**", "*"), recursive=True):
        if os.path.isfile(p):
            out.add(os.path.relpath(p, root))
    return out


def fields(path):
    s = BANNER.sub("", open(path, encoding="utf-8", errors="replace").read())
    g = lambda rx: [H.unescape(x).strip() for x in re.findall(rx, s, re.S | re.I)]
    body = re.sub(r"<(script|style|template|noscript)\b.*?</\1>", " ", s, flags=re.S | re.I)
    body = body[body.find("<body"):] if "<body" in body else body
    text = [t for t in (re.sub(r"\s+", " ", H.unescape(x)).strip() for x in re.split(r"<[^>]+>", body)) if t]
    return {
        "title": g(r"<title>(.*?)</title>"),
        "description": g(r'<meta name="description" content="([^"]*)"'),
        "h1": [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", x)) for x in g(r"<h1[^>]*>(.*?)</h1>")],
        "canonical": g(r'<link rel="canonical" href="([^"]*)"'),
        "robots": g(r'<meta name="robots" content="([^"]*)"'),
        "links": sorted(set(re.findall(r'href="([^"]*)"', body))),
        "text": text,
    }


# Owner Q4 A (4 Dec 2026): the 8 live guides keep their old address; the approved copy moved or merged them. A build link
# to an old address counts as the approved copy's link to its new one.
Q4 = {"/learn/best-peptides-for-muscle-growth/": "/learn/peptides-for-muscle-growth/",
      "/learn/bpc-157-prescription-online/": "/learn/peptide-clinics-online/",
      "/learn/how-to-check-a-peptide-seller/": "/learn/where-to-buy-peptides/",
      "/learn/semaglutide-vs-tirzepatide-price/": "/learn/tirzepatide-and-semaglutide-cost/",
      "/learn/cheapest-bpc-157-per-mg/": "/peptides/bpc-157/",
      "/learn/compounded-vs-brand-glp-1/": "/learn/compounded-semaglutide-price/",
      "/learn/injectable-peptides-for-hair-growth/": "/learn/peptides-for-hair-loss-what-works/",
      "/learn/ozempic-vs-wegovy-price/": "/compare/ozempic-vs-wegovy/"}


def q4(links):
    return sorted({(Q4.get(h.split("#")[0], h.split("#")[0]) + ("#" + h.split("#", 1)[1] if "#" in h and h.split("#")[0] not in Q4 else "")) for h in links})


def blind(x):
    return TOK.sub("#", json.dumps(x, ensure_ascii=False))


def main():
    dist, tgt, out = sys.argv[1:4]
    a, b = files(dist), files(tgt)
    only_t, only_d = sorted(b - a), sorted(a - b)
    same, numbers_only, other, q4pages = 0, [], [], []
    nums = 0
    for rel in sorted(a & b):
        if not rel.endswith(".html"):
            continue
        if "/" + rel[: -len("index.html")] in Q4:
            q4pages.append(rel)  # the guide itself: a page on its old address, the approved copy's redirect stub
            continue
        fd, ft = fields(os.path.join(dist, rel)), fields(os.path.join(tgt, rel))
        fd["links"] = q4(fd["links"]); ft["links"] = q4(ft["links"])
        if fd == ft:
            same += 1
            continue
        bad = [k for k in fd if blind(fd[k]) != blind(ft[k])]
        if not bad:
            n = sum(1 for x, y in zip(TOK.findall(json.dumps(fd)), TOK.findall(json.dumps(ft))) if x != y)
            nums += n
            numbers_only.append((rel, n))
            continue
        det = []
        for k in bad:
            x, y = ft[k] if isinstance(ft[k], list) else [ft[k]], fd[k] if isinstance(fd[k], list) else [fd[k]]
            d = [l for l in difflib.unified_diff([TOK.sub("#", str(i)) for i in x], [TOK.sub("#", str(i)) for i in y], lineterm="", n=0)
                 if l[:1] in "+-" and not l.startswith(("+++", "---"))]
            det.append((k, d[:6], len(d)))
        other.append((rel, det))
    L = [f"# 1:1 proof, {os.path.basename(os.path.normpath(dist))} against {os.path.basename(os.path.normpath(tgt))}", "",
         f"- files: build {len(a)}, approved {len(b)}; only in approved {len(only_t)}; only in build {len(only_d)}",
         f"- HTML pages in both: {sum(1 for r in a & b if r.endswith('.html'))}; identical {same}; numbers and dates only {len(numbers_only)} "
         f"({nums} values); other differences {len(other)}; the 8 live guides on their old address (Q4) {len(q4pages)}", ""]
    L += ["## Only in the approved copy", ""] + [f"- {x}" for x in only_t] + [""]
    L += ["## Only in the build", ""] + [f"- {x}" for x in only_d] + [""]
    L += ["## Other differences (approved = -, build = +; numbers shown as #)", ""]
    for rel, det in other:
        L.append(f"### {rel}")
        for k, d, n in det:
            L.append(f"- {k}: {n} lines")
            L += ["      " + l[:200] for l in d]
        L.append("")
    L += ["## Numbers and dates only", ""] + [f"- {r}: {n}" for r, n in numbers_only]
    open(out, "w", encoding="utf-8").write("\n".join(L) + "\n")
    if len(sys.argv) > 4:
        json.dump({"only_target": only_t, "only_build": only_d, "other": [r for r, _ in other], "numbers_only": numbers_only},
                  open(sys.argv[4], "w"), indent=1)
    print("\n".join(L[2:4]))


if __name__ == "__main__":
    main()
