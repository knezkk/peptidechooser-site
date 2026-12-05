# Parts as localhost shows them (4 Dec 2026)

Index: [`design/pages.md`](../pages.md). The look (colour, surfaces, 3D buttons, type, pictures, icon map, logo) is in [`localhost-look.md`](localhost-look.md); this file is each part, measured on the owner's localhost on 4 Dec 2026. Shots: `design/shots/dec04/<part>-390.png` and `<part>-1440.png`. Where an older page file says otherwise, this file wins (CHANGELOG, 4 Dec 2026).

## Widths and steps (every page)

- **Content width 1180px everywhere** (`main .wrap` and `.lg-wrap`, 24px side padding, 16px on phones), the same at 1440, 1920 and 2560px: the wide steps (1480px from 1600, 2100px from 2200) are gone. Running text inside it is at most 760px (`.lg-wrap > *`). The question card and tables use the full 1132px.
- **Steps:** 1180px (header in one row; below it the "Menu" button; the filter panel goes from the left column to a bar above the table), 1100px (goal tiles 4 → 3 a row; seller fact tiles 3 → 2 a row under 1099px), 900px (H1 44 → 32px, goal tiles 2 a row, question card padding 20px 16px, the menu's panels stack in one column, product picture square), 640px (seller fact icons 28px, the table's rows become cards), 600px (goal tiles one a row as a list row: icon 34px, 58px tall), 1360px (the side chains appear outside the content).
- **At 390 / 820 / 1440:** 390 is one column throughout, table rows as cards with their labels; 820 has the Menu button, 2 goal tiles a row, the filter as a bar over a full-width table (772px), H1 32px; 1440 has the full header, 4 goal tiles a row (last row centred), the filter column (254px) beside the table (868px). Shots `home-top-820.png`, `-1100.png`, `-1360.png`.
- **Breadcrumb:** 16px above, 28px below, nothing else under it (no extra top padding on the first section after it), 14px `ink-2`.
- **Section rhythm (measured, not one scale yet):** a section starts 44 to 56px under the one before (40 to 48px on phones) and the page ends 72px above the footer (48px on phones); H2 26 to 32px with 12 to 16px under it. Setting one rhythm for every page is open.

## Header and mega menu

- **Row** (from 1180px, 68px): the 3D mark and wordmark, the categories By goal, Peptides, Sellers, Learn (15px 600 `ink`, 44px tall, no fill on hover, text turns `clinic-text`), the search button (a field look, "Search peptides, sellers, goals", the ⌘K key), "Find your peptide" (`btn-ink`, 3D). The header is frosted (localhost-look.md, Surfaces).
- **Open category** (v93): its name turns `clinic-text` with a 2px `clinic` underline (2px corners) under the item, no fill, no yellow.
- **Panel**: one floating card under the header at the content width (1132px), 12px corners, `shadow-card`; groups in three columns, each with a heading (12px, 700, letter-spaced, **upper case on localhost: an open item, the book's rule is sentence case**), items with their 3D icon (36px, no tile behind it), the name (15px 600) and a line under it (price "from $X/mo" or the main substances, 15px `ink-2`). Hover or focus on an item: a 2px `clinic` underline under its name. A side box on the right ("What peptides should you take?", text, `btn-ink` "Find your peptide →"; **the arrow in the button is an open item**, the book's rule is no icons or arrows in buttons).
- **Under 1180px**: the logo, "Search" and "Menu" (white 3D tiles); Menu opens a list: By goal (`clinic` when open), Peptides, Sellers, Learn, then About, How we rate, How we make money, Contact, then a full-width "Find your peptide". Under 900px every panel stacks in one column. Shot `mega-menu-390.png` (the phone menu) and `mega-menu-1440.png`.

## Home

Order: header; H1 "Best Peptides in 2026" over the generated hero picture (fading out at its bottom); the goal question card; "Where to buy best peptides in 2026" with the search field, the sort select ("Recommended first"), the filter column and the table; the footer. The body figure, the goal list and the option rows of the old Home flow are not on localhost Home. H1 margin: 96px under it while the goal question shows (72px under 900px), 24px once a goal is chosen; the hero ends 48px under the card.

## Goal question (Question 1)

- The question card (localhost-look.md, Surfaces). On top a 4px progress bar (track `line`, fill `#0B5CAD` → `#14B8A6`, 2px corners); "Question 1" (13px 700 `clinic`); the title 26px 700; one line of lede.
- **11 tiles, all the same size:** 4 a row from 1100px, 3 from 900px, 2 from 600px, one a row under it; gap 16px (12px under 900px); **the last row centred**. A tile: the white 3D tile, 10px corners, 76px tall (58px under 600px), the goal's 3D icon 44px (34px under 600px) with a soft drop shadow, the label 16px 600, left aligned, no price. Shot `goal-question-390.png`, `-1440.png`.

## Quiz answers

The same card after a goal is chosen: the bar shows progress, "Question N of 9 → <goal>" (13px `clinic`), the question 26px 700, the answers two a row from 900px (one under it) as white 3D tiles (8px corners, 52px tall, 16px 600) each with its letter key A, B, C, D in a small square; the chosen answer as in localhost-look.md (Chosen tile). Under the answers a reply box ("Every reply is backed by a source.", the visitor's last answer as an `ink` bubble on the right, a typing mark on the left), then "← Back" and "Skip the questions, show all options". Shot `quiz-answers-*.png`.

## Where to buy table (Home, goal pages, /sellers/)

- **Frame:** a card (18px corners). Head row `#F3F8FD` → `#EDF4FB`, 12px 700 `ink-2` labels: Product, Seller, FDA status, How you take it, Is the seller legit?, Price, and on the right a green dot with "Paid links" and an info mark.
- **Top picks:** a band "Our top 3 picks for <goal>" (`#E3F4EA` → `#E6F1FB`, green `action-text` title, the note in 13px), then three rows with their tag: "Cheapest" (green tint; tags are pills, 11.5px 800), "Recommended" (`clinic` fill, white), "Premium" (`ink` fill, yellow text: open item).
- **More rows:** a dark band "Same products from other clinics" (`#0F1D2B` → `#12324A`, white 700), then one group per product (its name on the head tint; **on phones a 50px bar with 6px corners and a 4px `ink-2` line on its left edge: open item, the rule is no left-border cards**), rows, and "Show more <product> options" as a `clinic` link.
- **Cells:** product name 700; the seller's logo or monogram tile (30px) and name; FDA status and legit as 3D icon badges (30px in a 34px circle, meaning on hover and in the label); price "$38/mo" (800, "/mo" 13px `ink-2`) with a commitment note under it; the Visit button (156 by 40px, full width on phones).
- **Visit buttons:** paid: the green 3D button "Visit <seller>", white text, through `/out/<seller>/`, `rel="sponsored"`. Not paid: the white 3D tile with an `ink` border and `ink` text, the same size, never green. A long seller name wraps onto two lines inside the button. Shot `visit-paid-and-not-paid-*.png`.
- **Phones:** every row is a card (12px corners): the tag, the product, the seller, the labelled facts in two columns, the price, the full-width Visit button. Footnote under the table: "Prices checked by us. Lab research shops are not linked."

## Filters

From 1180px a column (254px) beside the table: a card, 16px corners, 16px padding; "Filters" and "Clear all" (`clinic` link); groups Goal (radios, the chosen goal named on the right of its heading) and Product (checkboxes, "N chosen"), each folding with a chevron; "More filters ↓" at the bottom. Under 1180px it is one bar above the table (46px tall on phones) that opens the same groups. Shot `filters-*.png`.

## Seller page

- **Hero:** the monogram or logo tile (72px, 16px corners), a line "Online clinic · checked <date>", H1 "<Name> review", the badge (a pill, 999px corners, `#E8F0FB` fill, `#1D4F91` 800 text, its 18px 3D icon: shield = No red flags, shield-check = Verified, warning = Caution, fda-letters = FDA letter, not-for-people = Lab only), "N of 4 checks" with four short bars (green when passed), the Trustpilot line, the intro. On the right a card "Plans from" (**upper case: open item**) with the price, the care fee and either the Visit button or "We have no link to this clinic." and "Compare with another clinic". Shot `seller-hero-and-badges-*.png`.
- **Fact tiles:** 3 a row from 1100px, 2 a row under it; each a white card (12px corners, 1px `line`, 14px padding), its 3D icon (34px, 28px under 640px), the label, the value in 800, a note in 13px `ink-2`, an info mark with its explanation on hover. Shot `seller-fact-tiles-*.png`.
- **Alternatives:** one card (12px corners) of similar sellers. Shot `seller-alternatives-*.png`.

## About: we do, we do not

Two cards side by side in the 760px column (16px corners): "We do" with the 3D `yes` icon (24px in 26px) on every line, "We do not" with the `no` icon. Shot `about-yes-no-*.png`.

## Compare

- **Two clinics** (/compare/<a>-vs-<b>/): the H1 left aligned; one table card (18px corners): the first column the row names with an info mark and group labels ("Can you trust it?", "Price", "What it treats"; **upper case 12px on localhost: open item**), then one column per clinic and a "Difference" column. **The clinic columns are coloured on localhost: A `#2563EB` head on `#F2F6FF`, B `#7C3AED` head on `#F6F2FF`; neither is in the palette (open item).** Yes and no are the 3D icons (20px); the verdict chips ("FDA warning letter" red tint: open item; "No red flags"); "Read the review" white 3D buttons at the bottom. Shot `compare-clinics-*.png`.
- **Two substances** and the index (/compare/): the same table card; the index lists the pairs in cards. Shot `compare-index-*.png`.

## Peptide pages

- **Substance page:** the product picture left (542 by 579px, 20px corners, `#EAF3FB`, the render covering it), the facts right; under it the facts table card (18px corners). Shot `peptide-page-*.png`.
- **/peptides/:** one table card (18px corners) of every substance. Shot `peptide-list-*.png`.

## Learn

- **/learn/:** cards two a row (560px, 16px corners, 16px 18px padding) grouped by topic; each topic has a coloured dot and label (**orange and red dots: open item**). Shot `learn-index-*.png`.
- **A guide:** 1180px frame, text at most 760px; the answer and next-step cards and FAQ items are cards (14 to 18px corners). Shot `guide-*.png`.
- **FAQ** (every page that has one): each question a card (14px corners, 10px apart), opening in place. Shot `faq-*.png`.

## FDA warning letters

Each letter a card (14px corners, 16px 18px padding) with its tag (**red and orange tags: open item**). Shot `fda-letter-cards-*.png`.

## Footer

The dark footer with its picture (localhost-look.md, Surfaces). From 900px: left the flat mark and wordmark (white), the one-paragraph description, the "FDA letters, by email" card (a dark card with a 1px light border, an email field and "Get the alerts", **a `mark` yellow button: open item**); right four columns Goals, Compare, Learn, Trust (headings 13px 800 white, links `ink-on-dark`). Under them the "Not medical advice" box (dark card, its info mark yellow: open item) and the bottom row © line, Privacy, Disclosure, Corrections, email. On phones the columns go two a row. Shot `footer-*.png`.

## Open items found on localhost (4 Dec 2026): open, after the release

Each is shown as it is above. Owner rule (5 Dec 2026, B1c): the approved localhost design goes live 1:1 and nothing of it changes in the release; only data may. So every item below is **open, after the release**; none is fixed in the layer (this replaces the "removed or fixed" outcomes of B1b, 4 Dec 2026). After the release the owner decides each one; then the outcome is written here. Until then items 1 to 6 are known exceptions to rule 7 (localhost-look.md, Rule 7).
1. Yellow still on: footer "Get the alerts", the "Premium" tag, the footer mark's right circle, the "Not medical advice" info mark, the text marker. Open, after the release.
2. Orange or red in use (owner rule: none in the palette): list in localhost-look.md, Colour. Open, after the release.
3. The clinic comparison's blue `#2563EB` and violet `#7C3AED` columns. Open, after the release.
4. Upper-case labels (book rule: sentence case): menu group headings, comparison group labels and "Difference", the seller's "Plans from". Open, after the release.
5. An arrow in a button: "Find your peptide →" in the menu. Open, after the release.
6. A left border on the product group row on phones. Open, after the release.
7. A wrong icon: on a seller page the "Company" fact shows the `fda-letters` envelope instead of `building` (the icon is chosen by the text that follows it, and the next tile's "FDA letters" is read first). Open, after the release.
8. One section rhythm and one H2 size for every page. Open, after the release.
9. In the search window on phones, a result that wraps onto two lines shows a smaller search icon than a one-line result (shot `search-390.png`). Open, after the release.
