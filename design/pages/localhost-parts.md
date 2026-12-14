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
- **Panel**: one floating card under the header at the content width (1132px), 12px corners, `shadow-card`; groups in three columns, each with a heading (11.5px, 700, letter-spaced 0.92px, upper case, `#6B7480` from 1180px; in the phone menu under 1180px each group is a white card with its heading in sentence case; live, 6 Dec 2026), items with their 3D icon (36px, no tile behind it), the name (15px 600) and a line under it (price "from $X/mo" or the main substances, 15px `ink-2`). Hover or focus on an item: a 2px `clinic` underline under its name. A side box on the right ("What peptides should you take?", text, `btn-ink` "Find your peptide →", the arrow drawn after the label in white; the one arrow in an action button the live site has, localhost-look.md, The live exceptions).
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
- **Top picks:** a band "Our top 3 picks for <goal>" (`#E3F4EA` → `#E6F1FB`, green `action-text` title, the note in 13px), then three rows with their tag: "Cheapest" (green tint; tags are pills, 11.5px 800), "Recommended" (`clinic` fill, white), "Premium" (`ink` fill, text and border `mark` `#FFE066`; live, 6 Dec 2026).
- **More rows:** a dark band "Same products from other clinics" (`#0F1D2B` → `#12324A`, white 700), then one group per product (its name on the head tint; on phones a 50px bar with 6px corners on the head tint with a 4px `ink-2` line on its left edge; live, 6 Dec 2026), rows, and "Show more <product> options" as a `clinic` link.
- **Cells:** product name 700; the seller's logo or monogram tile (30px) and name; FDA status and legit as 3D icon badges (30px in a 34px circle, meaning on hover and in the label, the label in its status colour: localhost-look.md, The live exceptions); price "$38/mo" (800, "/mo" 13px `ink-2`) with a commitment note under it; the Visit button (156 by 40px, full width on phones).
- **Visit buttons:** paid: the green 3D button "Visit <seller>", white text, through `/out/<seller>/`, `rel="sponsored"`. Not paid: the white 3D tile with an `ink` border and `ink` text, the same size, never green. A long seller name wraps onto two lines inside the button. Shot `visit-paid-and-not-paid-*.png`.
- **Phones:** every row is a card (12px corners): the tag, the product, the seller, the labelled facts in two columns, the price, the full-width Visit button. Footnote under the table: "Prices checked by us. Lab research shops are not linked."
- **Seller tile (rule D-18):** the seller column draws the same tile at 30 px: the logo for a seller with a paid link (pv-table.json "lg"), the monogram for every other seller.

## Filters

From 1180px a column (254px) beside the table: a card, 16px corners, 16px padding; "Filters" and "Clear all" (`clinic` link); groups Goal (radios, the chosen goal named on the right of its heading) and Product (checkboxes, "N chosen"), each folding with a chevron; "More filters ↓" at the bottom. Under the groups the "Show lab research shops" switch: a box `#FDF1F1` with a 1.5px `#E9B4B4` line and 10px corners, its label `#9B1C1C` 700, the note "Sold for lab use only, not for people" `#7A3A3A`, the switch track `#D9B3B3` (live, 6 Dec 2026). Under 1180px it is one bar above the table (46px tall on phones) that opens the same groups. Shot `filters-*.png`.

## Seller page

- **Hero:** the monogram or logo tile (72px, 16px corners), a line "Online clinic · checked <date>", H1 "<Name> review", the badge (a pill, 999px corners, `#E8F0FB` fill, `#1D4F91` 800 text, its 18px 3D icon: shield = No red flags, shield-check = Verified, warning = Caution, fda-letters = FDA letter, not-for-people = Lab only), "N of 4 checks" with four short bars (green when passed), the Trustpilot line (only when we have a Trustpilot score; no "coming soon" placeholder, owner 6 Dec 2026), the intro. On the right a card "PLANS FROM" (upper case, 13px 700, letter-spaced 0.65px, `ink-2`; live, 6 Dec 2026) with the price, the care fee and either the Visit button or "We have no link to this clinic." and "Compare with another clinic". Under it the plans card's "Watch out for" box (`#FFF7F0`, 12px corners, round `#D97706` dots) and the "Compounded" chips (`chip-warn`). Shot `seller-hero-and-badges-*.png`.
- **Fact tiles:** 3 a row from 1100px, 2 a row under it; each a white card (12px corners, 1px `line`, 14px padding), its 3D icon (34px, 28px under 640px), the label, the value in 800, a note in 13px `ink-2`, an info mark with its explanation on hover. Shot `seller-fact-tiles-*.png`.
- **Alternatives:** one card (12px corners) of similar sellers. Shot `seller-alternatives-*.png`.
- **Hero tile (rule D-18):** the seller hero tile (72 px) shows the logo with a paid link, the monogram without.

## About: we do, we do not

Two cards side by side in the 760px column (16px corners): "We do" with the 3D `yes` icon (24px in 26px) on every line, "We do not" with the `no` icon. Shot `about-yes-no-*.png`.

## Compare

- **Two clinics** (/compare/<a>-vs-<b>/): the H1 left aligned; one table card (18px corners): the first column the row names with an info mark and group labels ("Can you trust it?", "Price", "What it treats"; 12px 700, upper case; live, 6 Dec 2026), then one column per clinic and a "Difference" column (its head upper case). The clinic columns: A `#2563EB` on `#F2F6FF`, B violet `#7C3AED` on `#F6F2FF` (live, 6 Dec 2026); between the names a round "vs" chip. Yes and no are the 3D icons (20px); the seller badges ("FDA warning letter" `#B42323` on `#FDECEC`, "Caution" `#A35200` on `#FFF3E0`, "No red flags"); "Read the review" white 3D buttons at the bottom. Shot `compare-clinics-*.png`.
- **Two substances** and the index (/compare/): the same table card; the index lists the pairs in cards. Shot `compare-index-*.png`.

## Peptide pages

- **Substance page:** the product picture left (542 by 579px, 20px corners, `#EAF3FB`, the render covering it), the facts right; under it the facts table card (18px corners). Shot `peptide-page-*.png`.
- **/peptides/:** one table card (18px corners) of every substance. Shot `peptide-list-*.png`.

## Learn

- **/learn/:** cards two a row (560px, 16px corners, 16px 18px padding) grouped by topic; each topic has a coloured dot and label, and each card a 3px strip of its topic colour on its left edge (nine topic colours, localhost-look.md, The live exceptions; live, 6 Dec 2026). Shot `learn-index-*.png`.
- **A guide:** 1180px frame, text at most 760px; the answer and next-step cards and FAQ items are cards (14 to 18px corners). The topic chip and the "QUICK ANSWER" head take the topic colour, the answer card a 4px topic strip on its left edge; "QUICK ANSWER" and "ON THIS PAGE" are upper case. Guides end with a shorter footer, without the "FDA letters, by email" card. Shot `guide-*.png`.
- **A guide, measured (task X10, rule D-20, 7 Dec 2026; ODOBRENO DIZAJN and ODOBRENO SEO - Karlo - 8. 12. 2026):** every block of running text (paragraphs, lists, notes, the author line) is at most 760px and starts on the H1's left line, at every width. From 1180px the guide is two columns: the text column (760px), a 32px gap and a side column to the right, so text + gap + side column end on the frame's right line (1132px of content, the same right line as a full-width table). The side column holds "On this page" (a white card, the section links one under another, sticky 96px from the top while scrolling) and, on a guide with clinic tables, "Key facts" (price range, clinics compared, checked date), worked out at build time from the page's own tables. Under 1180px there is no side column and "On this page" stays as the row of pills under the quick answer. Side column headings: 16px 800, sentence case. A clinic table fits its 760px card: from 900px it takes the card's width with fixed column widths and wrapping cells, and the "Checked" date sits under the price (no Checked column); phones keep the stacked cards. A short two-column table has no minimum width, so it is never cut on a phone. Sources carry no numbers in the text (owner, 8 Dec 2026, "b plus c"; rule D-19, ODOBRENO PRAVILA - Karlo - 8. 12. 2026 - D-19 sources): each paragraph or list with sources is followed by one line "Sources: <name>, <name>" (13.5px, `ink-2`, up to five names, then "and N more" to the full list), each name linking to its entry in the numbered list at the end; in a table the price itself links to its source with a dotted underline. The topic chip centres its text top to bottom. The "Where to buy" part placed in a guide takes the guide frame's full width with ink names (rule D-21): at every width it spans the frame (1132px from 1180px, its right edge on the side column's right line), the side column ends above it and never sits beside it, and the text above and below it stays 760px (task X11, 8 Dec 2026; ODOBRENO DIZAJN - Karlo - 8. 12. 2026 - X11 guide table full width). Its "Price by dose" column (w2, B-6a) makes it eight columns from 1001px. The first button in "What to do next" keeps its own colour (no green border on `btn-ink`; green is only the paid Visit). `tools/check_layout.js` measures every guide at 390, 900, 1180, 1440 and 1920px (text width and left line, tables in their cards, the side column's right line).
- **Chips and buttons, every page:** the text sits in the middle top to bottom (1px allowed): `.chip` centres its content (`inline-flex`), a chip with a tooltip keeps a 1px clear border at the top to match its dotted line at the bottom, the legal ladder's chips are flex again. `tools/check_layout.js` checks every chip, badge and button at 390 and 1440px.
- **FAQ** (every page that has one): each question a card (14px corners, 10px apart), opening in place. Shot `faq-*.png`.

## FDA warning letters

Each letter a card (14px corners, 16px 18px padding) with its tag ("Unapproved drugs" `#8A1C14` on `#FDECEB`, "False claims" `#7A4A06` on `#FDF1E0`) and its date stamp (the month upper case, 11px). Above the cards the bar chart (bars `#C0392B`, the peak line `#A8291E`) and the feed icon (`#C2620A`). Live, 6 Dec 2026. Shot `fda-letter-cards-*.png`.

## Footer

The dark footer with its picture (localhost-look.md, Surfaces). From 900px: left the flat mark and wordmark (white), the one-paragraph description, the "FDA letters, by email" card (a dark card with a 1px light border, an email field and "Get the alerts", a `mark` yellow `#FFE066` button with `ink` text; live, 6 Dec 2026); right four columns Goals, Compare, Learn, Trust (headings 13px 800 white, links `ink-on-dark`). Under them the "Not medical advice" box (dark card, its info mark `mark` yellow; live, 6 Dec 2026) and the bottom row © line, Privacy, Disclosure, Corrections, email. On phones the columns go two a row. Shot `footer-*.png`.

## The open items of 4 Dec 2026, as they stand on 6 Dec 2026

The owner decided the B1 items on 4 Dec 2026 ("može sve", B1 Q2) and w1 fixed them in the layer (R1b); release R1c (5 Dec 2026) took those fixes out again, so the live site shows the approved localhost as it was. On 6 Dec 2026 (20:11) the owner decided that the book follows the live site; the site does not change. The parts above describe the live state.
1. **Yellow**, 2. **orange and red**, 3. **comparison columns**, 4. **upper case**, 5. **the arrow in "Find your peptide"**, 6. **the left line on the phone group row**: kept as live, each named in localhost-look.md, The live exceptions (CLAUDE.md rule 7 ODOBRENO PRAVILA - Karlo - 6. 12. 2026 - PR #267 X3 rules).
7. **Wrong icon** on the seller's "Company" fact (it shows `fda-letters`; the icon map says `building`): a bug, not a rule; task X5 fixes it.
8. **One section rhythm and one H2 size**: H2 is task X4 (rule D-17); one section rhythm stays open (rule D-o1). Measured section starts at 1440, 6 Dec 2026: Home 48px, goal page 48px (82px after the table), seller page 34 to 56px, peptide page 44px, compare pair 56px, guide 36 to 53px; the page ends 72px above the footer on seller, peptide and compare pages.
9. **Search icon** size on a two-line result: not measured on 6 Dec 2026; open.
