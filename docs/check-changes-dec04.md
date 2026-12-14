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


## Release R1c (owner, 5 Dec 2026: "data may change, but we must not touch anything of the design that is on localhost")

R1c replaces every earlier answer that changed the look or the words: the R1b page fixes (release.css, the w4 items, ink for
green buttons, "Paid link" added, the Q1 words, shortened titles and descriptions, rule 8 titles, T4 robots, tool canonicals)
are gone from the release. The checks below now follow the approved picture; the R1b check changes above stay (they read
the layer's markup). Marked in tools/check.py and tools/check_layout.js with their numbers.

| # | check | old rule | new rule |
|---|---|---|---|
| CH17 | check-words, em dash | no em dash anywhere | an em dash standing alone (the approved table mark, the " — " label separator) is allowed; joined words with an em dash are not |
| CH18 | check-words, "coming soon" | banned everywhere | allowed in the approved Trustpilot and side-effects rows ("Coming soon" on compare pages, "Trustpilot rating: coming soon") |
| CH19 | check-words, placeholders | any "[...]" is a placeholder | "[3]" (digits only) is the approved source mark |
| CH20 | check-words, "legit" | only in the allowed seller-page places | also in the approved labels and questions: "Minimum legit score", "Is the seller legit?", "Legit score", "Is <Name> legit?", "How do I know if a peptide company is legit?" |
| CH21 | check-seo, rule 8 | a rule 8 page keeps its live title and H1 | or the approved localhost's (tools/preview_layer/approved_rule8.json: /sellers/, /peptides/bremelanotide/) |
| CH22 | check-seo, title length | 20 to 60 characters | 20 to 75 (the approved titles run to 73) |
| CH23 | check-seo, description length | 110 to 160 characters | 90 to 175 (the approved run from 94 to 172) |
| CH24 | check-seo, canonical | every page points its canonical at itself | the two query-string tools /compare/clinics/vs/ and /compare/peptides/vs/ point it at their hub, as approved |
| CH25 | check-parts, /out/ pages | the Continue link is exactly `rel="sponsored nofollow"` | or the approved one that opens in a new tab (`rel="sponsored nofollow noopener" target="_blank"` and its arrow) |
| CH26 | check-parts, green buttons | every green button is an /out/ link with rel sponsored and "Paid link" right under it | a green /out/ link keeps rel sponsored and "Paid link" under it or a "Paid link" label of the layer's card; a green button to our own page (the approved calls to action) is allowed. the no-label case on seller pages: CH42 |
| CH26b | check-parts, research-use shops | no green button on a research-use shop's page | none that leads to that shop; the approved shop page's green buttons lead to legal options (clinics) |
| CH27 | check-parts, seller pages | card, marks, legit list, note, "Not available in" line, words | the approved seller page (`data-sp`) has its own verdict, background check and plans parts; only the no-link-to-the-seller rule applies to it |
| CH28 | check-parts, "we do not link" | a seller page says it once, in the closing sentence | the approved seller page says it up to twice (research-use note and FAQ) |
| CH29 | check-parts, redirect pages | every meta-refresh page is noindex, has a canonical and a built target | a meta-refresh page that _redirects answers with a 301 is never served and is exempt (the approved compare stubs) |
| CH30 | check-events, green buttons | every green button carries the paid event attributes | every green /out/ button does; green calls to action to our own pages send no paid event |
| A6 | check-events, page type | `<body data-pt=` exactly | the attribute in any order on `<body>` (release_fixes adds it where the approved seller page has none, invisible) |
| CH31 | check-offers | the parent seller page has the clinic's check-nolab line | or the data or the page says it is an online clinic |
| CH32 | check-plan-links | a plan-name paid link needs the seller's green button with "Paid link" | or, on the approved seller page, its "Paid link" label |
| CH33 | check-us-dates | no day-first date anywhere in a page | not inside a script (the approved cookie script's expiry date) |
| CH34 | check-rating | the rating block at the top of every seller page; /how-we-rate/ has #rating | the approved seller page shows its verdict in its own head; the approved /how-we-rate/ has no #rating section |
| CH35 | check-t4 | a comparison of two sellers is noindex,follow | the approved pair pages carry no robots tag; they stay out of the sitemap and llms.txt (release_fixes, invisible) |
| CH35b | check-seo, sitemap | every indexable page is in the sitemap | not a comparison of two sellers (T4) |
| CH36 | check-parts, /sellers/ tables | every seller page has a row | not the archive page of a shop gone from the data (main builds it; the approved tables list the data's sellers) |
| CH36b | check-seo, sitemap | every indexable page is in the sitemap | not such an archive page (no link leads to it) |
| CH37 | check_layout.js, phones | every control 44px tall, no text under 13px | on the layer's pages the approved minimums: 16px controls, 9.7px text (the build's pages keep 44px and 13px) |
| CH38 | check_layout.js, past the edge | only tables, the nav and /sellers/' quick row may run past the edge | also any row inside a sideways scroll box (the approved About and legal menus, guide contents, list views and tabs) |
| CH39 | check_layout.js, overlap and edge | no two controls overlap; nothing past the edge | not inside the approved seller buy box, nor the fixed phone bar on seller pages (`.sp-mbar`), which rides over the page |
| CH40 | check_layout.js, sideways scroll | no page scrolls sideways | the approved /contact/ may run 8px wide at 320px (5px on a Mac, 6px with the deploy's Linux fonts; R2) |
| CH41 | check_layout.js, shops tab | /sellers/#type=shops opens the shops tab | not when the shops have their own page (/sellers/research-peptide-companies/), as approved |
| CH42 | check-parts, green buttons (owner Q1 B, 5 Dec 2026) | a green /out/ button needs "Paid link" in, under or beside it | on the approved seller pages (`data-sp`) the small "Visit <clinic>" /out/ buttons pass without the label when the page links to /disclosure/; they still need rel sponsored. Every other page keeps the label rule (447 buttons on 149 seller pages) |
| CH43 | check-parts, /sellers/ tables (R2) | the tables list exactly the seller pages in the build (archive shops excluded, CH36) | every seller page still needs its row; a row may also lead to the archive page of a shop gone from the data when that page exists (the approved base lists Peptira and Renova Peptides with the deploy's live inputs) |
| CH44 | pack test ctest, C2 (owner Q1 A, R2) | three checks read the live address in the preview line "Preview only: on the live site this view lives at ..." | that line is removed (owner), so the three checks now confirm it stays gone; ctest still 329 of 329 |
| CH45 | pack test gq (R2) | reads the quiz question the moment the network is quiet | waits up to 5 s for it: on the home preview.js now starts after the page has loaded (Lighthouse); on the live site it is there at once |
| CH46 | check_layout.js, every page (owner, ODOBRENO PRAVILA - Karlo - 5. 12. 2026) | each page is measured at the browser's "load" event | each page is measured once the script has drawn it: pv-wait is off and no "Loading ..." line is left in a table, at most 5 s after load. At "load" the layer's goal table could still be empty, which stopped the X1 deploy by chance (/peptides/igf-1-lr3/ at 1440, passed on rerun). Every rule stays the same; only the moment of measuring moves |
| CH47 | preview layer, learnbody (owner Q2 A, ODOBRENO PRAVILA - Karlo - 5. 12. 2026) | an approved learn paragraph that finds no paragraph on the page stops the layer and the deploy | it is listed as MISS in the run log and the page keeps the build's own sentence from data (first case: /learn/copper-peptide-serum/, a third clinic plan on 5 Dec 2026) |
| CH48 | check-parts, footnote after "(<Seller>)" | the seller's name before the footnote and the start of its Sources line are compared as written | both are compared as text people read (HTML entities read out), so "Hims & Hers" and "Hims &amp; Hers" are one name; the rule is unchanged (first case: /weight-loss/, the Hims & Hers Wegovy plan in the data on 5 Dec 2026) |
| CH49 | check-words, "coming soon" (owner 6 Dec 2026, "Yes, fix it") | CH18 let the approved Trustpilot and side-effects rows say "Coming soon" | those rows are gone (no Trustpilot data yet, no FDA-label side effects yet), so the exception is removed and "coming soon" fails the check again everywhere |
| CH50 | check.py (sellers list rows, how-we-rate #rating, T4 robots) and check_layout.js (layer type sizes), "is this a layer page" (task X9, owner Q19 C, ODOBRENO PRAVILA - Karlo - 7. 12. 2026 - CH50) | a page is a layer page when it links /assets/preview.css | the same, or when it links the one stylesheet the layer joins it into (pc.css, pc-src.css): the same pages, read by the new file name |
| CH51 | check_layout.js, first text under the H1 (owner, ODOBRENO PRAVILA - Karlo - 14. 12. 2026 - CH51 date stamp counts as a box beside) | a box beside the text counts only above 80px wide | a box from 60px counts: the FDA letter card's 64px date stamp stands beside its text; on 24 Nov 2026 a "companies on the same day" card (no button beside) came to the top of /fda-warning-letters/ and its text (994px of 1132px) stopped every deploy |
| CH52 | check_layout.js, X12 card checks (owner, ODOBRENO PRAVILA - Karlo - 14. 12. 2026 - CH52 card test waits for the fade) | after the fast scroll the test waited only for running animations | it first waits 1.1s (the reveal starts 550ms after a row enters the view and fades over 420ms), then for running animations; the first X12 deploy (14 Dec 2026) read 11 /bioregulators/ rows at 640px as empty, a rerun passed |
