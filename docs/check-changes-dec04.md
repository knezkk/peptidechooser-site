# Check changes for the release of 4 Dec 2026 (release/dec04, block R1b)

Owner, 4 Dec 2026 (answers Q6 B, Q7 A, Q8 B): "The 1:1 rule comes first: live = my approved localhost. Do not change the
pages to pass check.py. The book and rules follow the approved picture; change the checks to match the picture, rule by
rule, and list every check you change with the old and new rule." The owner approves this list with ODOBRENO DIZAJN and
ODOBRENO PRAVILA with the release. Every change is marked in `tools/check.py` with its number (CH1 to CH14, A1 to A4).

Two kinds of change:
- **A (same rule, the layer's markup):** the requirement is unchanged; the check also reads the layer's way of writing it.
- **CH (rule changed to the approved picture):** the requirement itself changes; the old and the new rule are below.

| # | check | old rule | new rule |
|---|---|---|---|
| A1 | check-parts, header counts | letters counted from the `letters-table` rows (crashed when there is no table) | the table rows, or the layer's letter cards; no letters at all is an error |
| A2 | check-wave-b, /peptides/ A to Z | the "N in all" equals the table rows | equals the table rows or the layer's list rows (`pl-row`) |
| A3 | check-wave-b, By goal menu | every goal page linked in Home's By goal menu (`nav-l` links) | the same, also read from the layer's menu links (`pv-link`); nav.js sends goal_pick from both |
| A4 | check-parts, peptide status source | `<a ... rel="nofollow">Source</a>` closing the status line | the same, also when the link opens in a new tab with its arrow (`rel="nofollow noopener"`) |
| CH1 | check-parts, seller pages (Q8 B) | every `/sellers/<slug>/` page is a seller page (card, legit list, "<Name> review" H1, of 4/of 5) | a `/sellers/<slug>/` page is a seller page when the data has that seller; `/sellers/online-clinics/` and `/sellers/research-peptide-companies/` are list pages, held to the list rules (CH1b: they show clinics "of 4" and shops "of 5" alike) |
| CH2 | check-parts, author line | goal, seller, peptide, compare, guide and letters pages carry exactly one `<team>. Checked <date>.` line | the same, or (a layer page with no such line) a "Checked <date>" in the page's own meta line or price notes |
| CH3 | check-parts, guides | the short answer is `section.short-answer`; "What to do next" is an `<h2>` | also the layer's "Quick answer" (`lg-answer`) and its `lg-next` section |
| CH3b | check-parts, guides | the short answer's first sentence is under 160 characters, for every guide | under 450 characters for the layer's Quick answer (it opens with a full sentence); the legal status guide, a status table page in the layer, has no Quick answer and no "What to do next" |
| CH4 | check-parts, peptide pages | every peptide page opens with the status line `p.pep-status` and its source link | or the layer's status chips (`p.pp-status`, the status sentence in the chip's tooltip) with the source in the page's Sources |
| CH5 | check-parts, compare pairs | both sides link to their pages from the table head; a substance pair shows two status source links | on the layer's pair cards: each side that has a page links it from its name (Foundayo has no page), and a substance pair has a Sources list |
| CH6 | check-parts, thin peptide pages | the six signals read with build.py's markup | the same six signals, also read off the layer's page (buy box rows, shops section, goal in the eyebrow, a guide or FDA letter link, approved brands) |
| CH6b | check-parts, thin peptide pages | a noindex page that shows 3 of the six fails | not on the layer's page: build.py decides noindex on its own page, the layer adds sections it did not count |
| CH7 | check-parts, goal pages | the H1 is the goal's h1 in data/site.json | or the approved localhost H1 ("Best peptides for ... in 2026", tools/preview_layer/patch_pages.py) |
| CH8 | check-parts, footnotes | footnotes numbered 1 to N in reading order; a footnote after "(Seller)" is that seller's source | links that read "Source" (no number shown) follow the Sources list's numbers; the seller check reads the layer's Sources line after its number |
| CH9 | check-parts, /sellers/ | the lede states the data's counts | or the two-way switch shows them beside its labels |
| CH10 | check-parts, "we do not link" | only Home's legend, a seller page's closing sentence, /how-we-rate/ and /disclosure/ | also twice on a goal page (the legal status note and the sellers note) and (CH10b) once on a peptide page or a list page (the research-use shops note) |
| CH11 | check-parts, Home sections | each Home section has at most one `btn-line` outside its tables | #where may have two (the layer's "See all peptide shops and clinics" and its filter's button) |
| CH12 | check-parts, header nav | a nav link never points at a section of Home | the header may link into Home's quiz (`/#quiz`, `/?goal=<goal>#quiz`), which Home's script builds |
| CH13 | check-parts, /fda-warning-letters/ | the letters are table rows with date, company, subject and the nofollow fda.gov letter; every "Closed by FDA" is a dated chip link | the layer's letter cards carry the same four; a "Closed by FDA" label (not a filter button, not the words quoted in a FAQ answer) carries its date and fda.gov link |
| CH14 | check-parts, /how-we-rate/ | the sentence "a clinic is checked on four facts, not five" | or the layer's "We check every shop on five facts and every online clinic on four" |
| CH1c | check-parts, /sellers/ scripts | a script on /sellers/ names only seller pages that are built | or one of the two list pages (the hub sends `#type=shops` to `/sellers/research-peptide-companies/`) |
| A5 | check_layout.js, top text | (crashed when the first text is not inside `.wrap`) | the walk up stops at the top of the page |
| CH15 | check_layout.js, top text | from 1440px the first text under the H1 fills 90% of the content width, unless a box stands to its right | 90% of its own reading column (the nearest box up to `.wrap` with a max-width: the layer's 760px guide, About and FAQ columns, an 880px section head), and a box on either side counts (the layer's peptide picture stands on the left) |
| CH16 | check_layout.js, header cards | each open category card stays 24px clear of the container's right edge; one width from 1440px up | inside the container; from 1920px the layer's card is 1216px, centred in the window, one width from 1920px up |

Layout fixed on the pages, not in the checks (owner Q2 A), in `tools/preview_layer/release.css` (phones only): every control
at least 44px tall and no text under 13px (one rule per element kind found on all pages at 390px), rows that scrolled sideways
wrap (About and legal side menus, guide contents, /learn/ topics, list views, the sellers switch), the contact card's email
breaks, the swap button 44px. Pack test ctest C6 ("no counts like 56 online clinics" on /sellers/) fails twice on purpose:
the count line is live on main (owner Q3 A) and check-parts asks for it (CH9).

Not changed, and kept on the pages although they differ from the approved localhost (CLAUDE.md rules that never bend,
or live rules the release must not undo):
- rule 6, paid links: a green button that is not an /out/ link becomes `btn-ink` (compare pages, "Get ... at ..." to a
  peptide page); every /out/ link carries its event data and "Paid link" (release_fixes.py, step 6);
- T4 (ODOBRENO SEO - Karlo - 22. 11. 2026 - block 60): comparisons of two sellers stay noindex,follow and out of the sitemap;
- structured data says what the page shows (invisible): FAQPage questions not shown on the page and Article dates on a
  guide with no commit history are left out (release_fixes.py, step 11).
