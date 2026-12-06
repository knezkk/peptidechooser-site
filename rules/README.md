# The owner's rules for peptidechooser.com

Read this first (every new chat, every agent). State: DRAFT. Translated on 6 Dec 2026 (task X3) from the owner's two Croatian source files, `00-PRAVILA/README.md` (version 1.2, 6 Dec 2026) and `00-PRAVILA/pregled-pravila-nacrt-2026-12-06.md` (version 2, with the owner's answers of 6 Dec 2026). Every rule here comes from those files; nothing is added. The whole set locks with one phrase: `ODOBRENO PRAVILA - Karlo - <date>`. Until then it is a draft and silence is not approval.

Each rule says who checks it: `check.py` (`tools/check.py`), `check_layout.js` (`tools/check_layout.js`), or a person (the agent before it reports, then the owner). Where a check covers only part of a rule, both are named. Reports name the rule they rely on by its number (for example "S-3").

## 0. Three rules above all

- **P-0.1 A rule lives only here.** No rule may start or stay in a chat, a memory, a roadmap, a plan, Claude Docs or a hand-off. A new rule that comes up in a conversation is written here as a DRAFT in the same move, and the owner is told where. Elsewhere only a link to the rule ("see S-3"). Checks: person.
- **P-0.2 A rule counts only with the phrase.** `ODOBRENO PRAVILA / SEO / DIZAJN - Karlo - <date>`; until then it is a DRAFT. Checks: person.
- **P-0.3 When two sources disagree:** the law (FTC, FDA), then ranking protection (S-3), then these rules, then the design book in the repo (`design/`), then working documents. A conflict is reported to the owner at once. Checks: person.

## P. General

- **P-1** A rule lives only in the rules folder; a new rule is written there in the same move. Checks: person.
- **P-2** Only the exact phrase counts: `ODOBRENO PRAVILA / SEO / DIZAJN - Karlo - <date>`. Silence is not approval. Checks: person (`tools/tier1_guard.py` stops a deploy whose Tier 1 words differ from the live page without the phrase).
- **P-3** Nothing goes into an agent's queue until the owner has seen the task and said "može". Nothing goes to the live site until he says "push". Checks: person.
- **P-4** The owner does not read code. Everything is shown in the chat: before and after pictures side by side (1440 and 390 px) and, when something is clicked or changes, a short silent recording that clicks through the change. He is never asked to run localhost himself; code, diffs and logs only when he asks. Checks: person.
- **P-5** Score before sending: rate the work 1 to 100 against the task and these rules, fix it until it is at least 95 with no serious problem, and send with it the score, the proof (what was really checked: file, live page, data, picture), the reason it is not 100. What was not checked is written as not checked. A score without proof does not count. Checks: person.
- **P-6** Going live = the approved localhost, 1:1. Design (look, layout, parts, pictures, CSS, JS) and every word (titles, descriptions, H1, buttons, sentences) go live exactly as on localhost. Only data may change: prices, dates, counts, ratings, plans and rows for sellers and products added or gone in the database. The checks (`check.py`, `check_layout.js`) are adapted to the approved picture, not the page to the checks, and each such check change goes to the owner for approval. Fixes of look or words that are not on localhost go on an "after the release" list and are done separately, through localhost again. Proof before a release: every page compared with the approved copy shows 0 differences in design and words (data aside); after: live = localhost, page by page. An exception only by the owner's explicit decision for that release. Checks: person.
- **P-7** Check before you claim. What was not checked is written as not checked. Checks: person.
- **P-8** Every document goes to the Project and to the Mac in the same move. Nothing is deleted without approval. Checks: person.
- **P-9** Raw data, transcripts and competitor reports never go into the Project, only into Git and onto the Mac. Checks: person.
- **P-10** The old rulebook `pravila-i-faze.md` goes to the archive, marked "not valid", once it is rewritten here. Checks: person.

## B. Brand and words

- **B-1** The name is "Peptide Chooser", the domain peptidechooser.com, the email always hello@peptidechooser.com. Checks: person.
- **B-2** The publisher on the site is Flywheel Solutions LLC. Checks: person.
- **B-3** Tone: we help people choose and lead them to the purchase; we do not frighten. Calm and exact. Checks: person.
- **B-4** The words people really type into Google. No jargon in menus, titles and buttons. Checks: person.
- **B-5** Banned: "We compare, we don't sell" and every variant. Checks: `check.py` (never_sell, built pages and llms.txt); person for the book and docs.
- **B-6** Never doses, injection instructions or a dose calculator. Never "cure", "guaranteed", or "clinically proven" without a study. Checks: `check.py` (words: cure, guaranteed, clinically proven); person (doses).
- **B-7** Peptides first. Non-peptides stand as the proven alternative. Checks: person.
- **B-8** Every research-use peptide shows its legal option where one exists. Checks: person.
- **B-9** Nothing made up: reviews, people, numbers, experiences. Checks: person.
- **B-10** Until there is a paid medical reviewer, the line "Every claim links to its source." stays. The reviewer is on the task list. Checks: person.
- **B-11** Quiz: health answers are never stored with an email; the email is optional and only with consent. Checks: person.

## D. Design (the new design of 4 Dec 2026, live on the site)

The source is `design/` on `main`. Two files come before every older one: `design/pages/localhost-look.md` (the look) and `design/pages/localhost-parts.md` (the parts). The overviews below are a summary built from those files; the numbers are there.

Level 1, foundations:
- **D-1** Colours: dark `ink` for text, `clinic` blue is ours (links, the chosen thing, focus), green only for the paid Visit button. The page is pale blue. Yellow, orange and red only in the places today's live site has them (the list: `design/pages/localhost-look.md`, The live exceptions; task X3); nowhere new. Checks: person.
- **D-2** One font, Public Sans. H1 44 px (32 px under 900 px), the same at 1440, 1920 and 2560. Checks: person.
- **D-3** Content width 1180 px on every screen. Text at most 760 px. No wider frame on large screens. Checks: person; `check_layout.js` (no sideways scroll, top text at least 90% of the content width).
- **D-4** Corners: buttons 6, Visit 8, goal tiles 10, cards 12 to 18, the question card 20 px. Checks: person.
- **D-5** Cards are white, with a 1 px border and a soft blue shadow. Gradients and shadows only as `localhost-look.md` lists them. Checks: person.
- **D-6** Every picture and every icon that means something is 3D clay; one icon, one meaning (the icon map in the book). Control icons (arrow, search, close) stay thin lines. No photos, faces or text in pictures. Addition (6 Dec 2026, 20:12 and 20:14): no icon may be missing and two meanings never share an icon; the book gets one icon page (`design/pages/icons.md`): which icon means what, where it is drawn and at what size (task X5 for w4; w1 writes it into the book, X3b). Checks: person (a `check.py` test comes with X5).
- **D-7** Nothing leaves the margins from 320 to 2560 px. Every control at least 44 px on a phone. Checks: `check_layout.js`.
- **D-8** Banned (rule 7): emoji, stock photos, icons and arrows in action buttons, cards with a left border. Upper case only where the live site already has it ("Plans from", "FAQ"); nowhere new. Checks: person.

Level 2, components:
- **D-9** 3D buttons: green (the paid Visit), dark (our action), white (everything else, and the not-paid Visit with a dark border; never green). Checks: person; `check.py` (paid link parts).
- **D-10** The choice tile (goal, quiz answer), the question card with its progress bar, the "Where to buy" table with the top 3 picks, the filters, the 3D status badges, the FAQ card, the seller fact card. Checks: person.

Level 3, templates:
- **D-11** Header: logo (the 3D mark), By goal, Peptides, Sellers, Learn, search, the "Find your peptide" button. The mega menu is one card at the content width, with 3D icons, no numbers. Checks: person.
- **D-12** Home: H1 "Best Peptides in 2026", the question with 11 goal tiles, the quiz, the "Where to buy" table. No body figure and no notice bar at the top. Checks: person.
- **D-13** The other templates (goal, seller, peptide, compare, guide, FDA letters, footer) as `localhost-parts.md` describes them. Checks: person.
- **D-14** Paid rows and sellers always first. Checks: `check.py` (paid_first).
- **D-15** Every change of the look is written into the book (CHANGELOG) with its phrase. What is not in the book does not exist. Checks: person; `check.py` (book: the book stays split and indexed).
- **D-16** The book stays in `design/`; `rules/` points to it, with three overviews: foundations, components, templates (answer 5a). Checks: person.
- **D-17** (6 Dec 2026, 20:11 and 20:12) A section H2 has one size across the whole site; the same for every kind of text (H1, H2, body, labels): one size per kind, written in the book; a new page or part never brings its own. Guarded by `check_layout.js`. First run: task X4 (H2 28 px from 900 px, through localhost, waits for ODOBRENO DIZAJN). Today H2 is 32, 28 and 26 px. Checks: `check_layout.js` (from X4); person until then.
- **D-18** (6 Dec 2026, 20:13) Every seller with a paid link shows its real logo wherever its tile is drawn. A seller without a paid link has the initials tile, never a logo. Replaces the rule of 4 Nov 2026 (logo only with a brand kit). Task X6 (w2). Checks: person (a `check.py` test comes with X6).

Open in design:
- **D-o1** One space between sections for every page. The book keeps it open (today's measured values per page type: `design/layout.md`, Vertical spacing).
- **D-o2** Old text in the book (body figure, notice bar, wider frame, the "clinic intake" look). Task X3 deletes it.
- **D-o3** The new look lives in a separate layer (`layer/preview.css`), not in the tokens and `bundle.css`. Until it moves (option B), a build without the layer gives the old design.

### Overview 1: foundations (from `design/pages/localhost-look.md` and `design/layout.md`)

- **Colour:** `ink` `#0F1D2B` text; `clinic` `#0B5CAD` ours (deep `#0B4A8B`); paid green `#139160` → `#0E7C4F`; page tint `#EAF3FB` → `#F3F8FD` → `#F1F6FC`; card line `#DCE7F2`; tile line `#CBD9E8`; teal and sky in pictures only; footer `#0B1622`. The live yellow, orange and red places: localhost-look.md, The live exceptions.
- **Type:** Public Sans only. H1 44/1.12/800 (32 under 900); question title 26/1.2/700 (22 under 900); section H2 per page type until X4 (Home 32, goal 28, seller 26); goal tile label 16/600; menu item 15/600; Visit 14/800; breadcrumb 14.
- **Widths:** 1180 px content at every width, 24 px side padding (16 on phones), running text at most 760 px; steps at 600, 640, 900, 1100, 1180 and 1360 px.
- **Corners:** buttons 6, Visit and quiz answers 8, goal tiles 10, menu panel and fact tiles 12, FAQ and letter cards 14, panels and cards 16, tables 18, the question card 20.
- **Shadows:** cards `0 1px 2px rgba(15,29,43,.05), 0 14px 36px rgba(11,92,173,.08)`; the 3D buttons and tiles each have their listed shadow and a 1 or 2 px lift on hover.
- **Icons:** 3D clay icons from the icon map (goals, menu topics, facts, statuses, yes and no); controls stay 1.5 px line icons in `currentColor`.

### Overview 2: components (from `design/pages/localhost-look.md` and `localhost-parts.md`)

- **The 3D buttons:** paid Visit (green, white 800 text, `/out/<seller>/`, `rel="sponsored"`); our action `btn-ink` (`#1B3048` → `#0F1D2B`); white tile and line button; the not-paid Visit is white with an `ink` border and never green.
- **Tiles:** goal tiles 76 px tall (58 under 600), 4, 3, 2 or 1 a row, the last row centred, a 44 px 3D icon; quiz answers 52 px, two a row from 900 px; the chosen tile blue with a `clinic` ring.
- **Cards:** white, 1 px `#DCE7F2`, the card shadow; the question card frosted white with 20 px corners and a 4 px progress bar.
- **Table:** "Where to buy": head row, the top 3 picks band ("Cheapest", "Recommended", "Premium"), the dark band "Same products from other clinics", groups per product, 30 px seller tiles, 3D status badges, price, a 156 by 40 Visit; on phones each row is a card.
- **Filters:** a 254 px column from 1180 px (a bar above the table below it): Goal, Product, "More filters", the "Show lab research shops" switch.
- **Badges:** table status badges (30 px icon in a 34 px circle), seller badges (pill with an 18 px icon), chips (`chip-warn` and the others).

### Overview 3: templates (from `design/pages/localhost-parts.md` and `design/pages/`)

- **Header and mega menu:** 68 px frosted header from 1180 px: mark and wordmark, By goal, Peptides, Sellers, Learn, the search button, "Find your peptide"; the menu is one floating card at 1132 px with groups in three columns and a side box; under 1180 px "Search" and "Menu".
- **Footer:** dark with its picture; the mark and wordmark, one paragraph, the "FDA letters, by email" card; columns Goals, Compare, Learn, Trust; the "Not medical advice" box; the bottom row. Guides end with a shorter footer.
- **Home:** H1 over the hero picture, the goal question card and quiz, "Where to buy" with search, sort, filters and the table (`design/pages/home.md`).
- **Goal page:** the where-to-buy table for the goal, FAQ, "Other goals"; goal topic pages keep option rows (`design/pages/goal.md`, `group.md`).
- **Seller page:** hero with the 72 px tile, H1 "<Name> review", the badge, "N of 4 checks", the "Plans from" card; fact tiles 3 a row; the plans card; alternatives (`design/pages/seller.md`).
- **Peptide page:** the product picture beside the facts, the facts table card, the price table, FAQ (`design/pages/peptide.md`).
- **Compare:** one table card with the row names, a column per side and "Difference"; /compare/ lists the pairs (`design/pages/compare.md`).
- **Guide:** 1180 px frame, text at most 760 px, the answer card, "On this page", FAQ cards (`design/pages/learn.md`).
- **FDA letters:** the chart, then each letter a card with its tag and date (`design/pages/letters.md`).

## S. SEO

- **S-1** One page, one main search. Two pages never target the same search. Checks: person.
- **S-2** Every title and H1 is checked against real demand before it is proposed. Checks: person.
- **S-3** Page protection: two phrases, the second the next day at the earliest. It applies only to pages that really have clicks: 10 or more in 90 days, or a top-10 position for a search with 100 or more impressions. The home page and the goal pages come under protection when they get their first clicks (answer 3a). On a protected page the URL, title, description, H1, headings and their order, the intro, internal links, structured data and template change only with `ODOBRENO SEO - Karlo - <date>` and, the next day at the earliest, `POTVRĐUJEM ZAŠTIĆENU - Karlo - <date>` (CLAUDE.md rule 8). The list: `rules/protected-pages.csv`, filled by the assistant from Search Console. Checks: person; `check.py` (seo: the pages in `data/rule8.json` keep their title and H1); `tools/tier1_guard.py`.
- **S-4** Every health claim has a source. Prices and numbers only from data, with their date. Checks: `check.py` (data, dates, parts); person.
- **S-5** Pace: up to 10 new pages a week (answer 4). Checks: person.
- **S-6** After every release, measure at 7, 14, 28 and 45 days. Roll back if clicks fall more than 30% and the position more than 3 places. Checks: person.
- **S-7** A page that fails its rule gets `noindex`. It is not deleted. Checks: person.
- **S-8** Manufactura: check a finding on the live site, write it into the log, report the spend. Checks: person.

## A. Architecture and addresses

- **A-1** One domain, no subdomains. Checks: person.
- **A-2** 12 page types, each with one address pattern (site map rules, 8 Nov 2026, `docs/site-map-rules-2026-11-08.md`). Checks: `check.py` (addresses); person.
- **A-3** An address is permanent. Lowercase, hyphens, a trailing slash, at most 3 levels, no year and no word that goes stale. Checks: `check.py` (addresses).
- **A-4** A new page type first gets a template in the book. Checks: person.
- **A-5** Every filter changes the address. Only combinations with measured demand go to Google; the others are `noindex` (answer 6a). Replaces site map rule 3.7. Checks: person.
- **A-6** Every page has a breadcrumb and at least one internal link to it. Checks: `check.py` (no orphan pages); person (breadcrumb).

## L. Paid links

- **L-1** Every paid link goes through `/out/`, has `rel="sponsored"` and the paid link label. Checks: `check.py` (paid_plumbing, parts).
- **L-2** Research-use shops get no link. Review on 15 Jan 2027 with click data (answer 7a). Checks: `check.py` (parts: no `btn-action` on a research-use shop).
- **L-3** An FDA letter alone does not block a link. An open letter about "adulterated" drugs with no close-out blocks it. Checks: `check.py` (parts).
- **L-4** The same brand on several networks: take the higher commission. Checks: person.
- **L-5** The site follows only its own rules. We do not ask networks or brands for permission. Checks: person.
- **L-6** Supplement sellers: a link only to cosmetics (review in quarter 2 of 2027). Checks: person.

## W. Working with agents

- **W-1** Areas: w1 the book and CSS, w2 data on the web, w3 words and pages, w4 visuals, data the database. Checks: person.
- **W-2** An agent decides alone, except for title text, addresses, deleting and cost. Checks: person.
- **W-3** An agent's questions go into `.handoff/report.md`. The owner does not read the terminal. Checks: person.
- **W-4** Decisions are put to the owner as click questions. Terminal commands as a block to copy, with the exact place. Checks: person.
- **W-5** "Implement" means: put it on localhost. Checks: person.
- **W-6** Affiliate applications are done in a separate chat. Checks: person.

## Vision 2027

- The main number is monthly affiliate revenue (answer 1a).
- The goal for 31 Dec 2027: at least 10,000 EUR a month (owner, 6 Dec 2026, 15:01).

## Questions (where the sources disagree or are silent)

1. **Two numberings.** The source README numbers the general rules P-0.1 to P-0.6; the review file numbers them P-1 to P-10 (P-0.4 is P-4, P-0.5 is P-5, P-0.6 is P-6). Both are kept above; which numbering is final?
2. **Upper case (D-8).** D-8 names only "Plans from" and "FAQ"; the live site also has upper case in the mega menu group headings, the FAQ group labels, the comparison labels, "Difference" and "vs", a peptide page's price heading and FAQ group heads, a guide's "Quick answer" and "On this page", the month on a letter date and "About us" on the About page. Task X3 lists them all as live; keep them, or remove them in a later task?
3. **Arrow and left strips (D-8).** D-8 bans arrows in action buttons and left-border cards; the live site has "Find your peptide →" in the mega menu and coloured left strips on the /learn/ cards, a guide's answer card, the /compare/clinics/ pair cards and the phone table group row. The owner's decision of 6 Dec 2026 (20:11) covers yellow, red, orange and upper case only.
4. **Other colours.** D-1 speaks of yellow, orange and red; the live site also draws blue and violet comparison columns, nine guide topic colours and coloured About counts, outside the `clinic` blue and `action` green. Allowed as live?
5. **Checks after the picture (P-6) and CLAUDE.md.** P-6 says checks are adapted to the approved picture; CLAUDE.md says "do not lower a check to make it pass; fix the page". Which wins when they meet?
6. **S-3 for Home and goal pages.** The review says they come under protection "when they get their first clicks" (answer 3a); the queue task says "on the same terms" (10 clicks in 90 days, or top 10 for 100 impressions). Are first clicks enough, or the same thresholds?
7. **Who writes this file.** The owner's schedule of 6 Dec 2026 gives `rules/README.md` to w3 (task X7); queue task X3 gives it to w1. Written here by w1; X7 can review it.
8. **P-8 and P-9 for agents.** The Project and the Mac are the owner's places; the sources are silent on what an agent in the repo must do for P-8.
